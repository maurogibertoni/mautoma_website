#!/usr/bin/env python3
"""Genera il sito statico di mautoma.com in docs/ a partire da content/.

Uso:  python3 tools/build.py

- content/posts.json        post del blog (id, slug, title, date, tags, cover, body HTML)
- content/pages/<slug>.json pagine (sezioni con righe di elementi: testo, immagini, bottoni...)
- content/media_map.json    mappa URL remoti SuperSite -> file locali in docs/media/ (se scaricati)
"""
import html, json, os, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
SITE = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))

try:
    MEDIA = json.loads((CONTENT / "media_map.json").read_text(encoding="utf-8"))
except FileNotFoundError:
    MEDIA = {}


def media(url):
    """URL locale se il file è stato scaricato, altrimenti quello remoto."""
    if not url:
        return url
    if url.startswith("//"):
        url = "https:" + url
    local = MEDIA.get(url) or MEDIA.get(re.sub(r"/v1/[^/]+/", "/v1/w_0,h_0/", url))
    if local and (OUT / local.lstrip("/")).exists():
        return local
    return url


def fix_links(h):
    h = re.sub(r'(href|src)="(https://files\.supersite\.aruba\.it/[^"]+)"',
               lambda m: f'{m.group(1)}="{media(m.group(2))}"', h)
    return h


def esc(s):
    return html.escape(s or "", quote=True)


def layout(title, body, description="", active=""):
    menu = "".join(
        f'<li><a href="{m["href"]}"{" class=\"active\"" if m["href"] == active else ""}>{esc(m["label"])}</a></li>'
        for m in SITE["menu"])
    full_title = f"{title} - mautoma" if title and title.lower() != "mautoma" else "mautoma"
    desc = description or SITE["description"]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="icon" href="{media(SITE['logo'])}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Open+Sans:ital,wght@0,400;0,700;1,400&family=Roboto:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="logo" href="/"><img src="{media(SITE['logo'])}" alt="MAUTOMA" width="338" height="75"></a>
    <input type="checkbox" id="nav-toggle" class="nav-toggle" aria-label="Menu">
    <label for="nav-toggle" class="nav-burger" aria-hidden="true"><span></span><span></span><span></span></label>
    <nav><ul class="menu">{menu}</ul></nav>
  </div>
</header>
<main>
{body}
</main>
<footer class="site-footer"><div class="wrap">MAUTOMA.COM &nbsp; © 2020</div></footer>
</body>
</html>
"""


# ---------- pagine a sezioni ----------

def render_item(it, dark):
    t = it["type"]
    if t == "stack":
        return "".join(render_item(x, dark) for x in it["items"])
    if t == "text":
        h = fix_links(it["html"])
        plain = re.sub(r"<[^>]+>", "", h).strip()
        cls = "text"
        if re.fullmatch(r"<p><strong>[^<]{1,60}</strong></p>", h) or (
                re.fullmatch(r"<p>[^<]{1,40}</p>", h) and plain.isupper()):
            cls = "text headline"
        st = []
        if it.get("align") == "center":
            st.append("text-align:center")
        if it.get("color"):
            st.append(f"color:{it['color']}")
        if it.get("size") and cls == "text":
            st.append(f"font-size:{min(it['size'], 48)}px")
            if it["size"] >= 30:
                cls += " big"
        style = f' style="{";".join(st)}"' if st else ""
        return f'<div class="{cls}"{style}>{h}</div>'
    if t == "image":
        img = f'<img src="{media(it["src"])}" alt="" loading="lazy">'
        if it.get("href"):
            img = f'<a href="{esc(media(it["href"]))}">{img}</a>'
        return f'<div class="image">{img}</div>'
    if t == "button":
        href = media(it["href"])
        ext = href.startswith("http") or href.endswith(".pdf")
        target = ' target="_blank" rel="noopener"' if ext else ""
        return f'<a class="button" href="{esc(href)}"{target}>{esc(it["text"])}</a>'
    if t == "gallery":
        imgs = "".join(f'<a href="{media(s)}" target="_blank"><img src="{media(s)}" alt="" loading="lazy"></a>'
                       for s in it["srcs"])
        return f'<div class="gallery">{imgs}</div>'
    if t == "video":
        return f'<div class="video"><iframe src="{esc(it["src"])}" allowfullscreen loading="lazy"></iframe></div>'
    return ""


def merge_plain(sections):
    """Unisce sezioni consecutive con lo stesso sfondo semplice (evita spazi vuoti)."""
    out = []
    for s in sections:
        prev = out[-1] if out else None
        if prev and not s.get("bgimg") and not prev.get("bgimg") and (s.get("bg") or "#FFFFFF").upper() == (prev.get("bg") or "#FFFFFF").upper() \
                and s.get("dark") == prev.get("dark"):
            prev["rows"] = prev["rows"] + s["rows"]
        else:
            out.append(dict(s, rows=list(s["rows"])))
    return out


def render_sections(sections):
    out = []
    for s in merge_plain(sections):
        style = []
        if s.get("bg"):
            style.append(f"background-color:{s['bg']}")
        if s.get("bgimg"):
            wash = "rgba(0,0,0,.55)" if s.get("dark") else "rgba(120,120,120,.6)"
            style.append(f"background-image:linear-gradient({wash},{wash}),url('{media(s['bgimg'])}')")
        cls = "section dark" if s.get("dark") else "section"
        rows = []
        for r in s["rows"]:
            total = sum(i["w"] for i in r) or 1
            cells = []
            for it in r:
                w = it["w"] / total if total > 1 else it["w"]
                basis = f"{w * 100:.1f}%" if len(r) > 1 else ("100%" if it["type"] in ("text", "gallery", "video") else f"{w * 100:.1f}%")
                cells.append(f'<div class="cell cell-{it["type"]}" style="flex-basis:{basis}">{render_item(it, s.get("dark"))}</div>')
            justify = " center" if len(r) == 1 and r[0]["type"] in ("image", "button") else ""
            rows.append(f'<div class="row{justify}">{"".join(cells)}</div>')
        out.append(f'<section class="{cls}" style="{";".join(style)}"><div class="wrap">{"".join(rows)}</div></section>')
    return "\n".join(out)


# ---------- blog ----------

def post_url(p):
    return f"/blog-detail/post/{p['id']}/{p['slug']}/"


def post_cards(posts):
    cards = []
    for p in posts:
        cards.append(f"""<a class="card" href="{post_url(p)}">
  <div class="card-img" style="background-image:url('{media(p.get('cover'))}')"></div>
  <h3>{esc(p['title'])}</h3>
  <div class="meta">{p['date']}</div>
</a>""")
    return f'<div class="cards">{"".join(cards)}</div>'


def render_post(p):
    tags = ""
    if p.get("tags"):
        tags = '<div class="tags">' + ", ".join(esc(t) for t in p["tags"]) + "</div>"
    cover = f'<img class="post-cover" src="{media(p["cover"])}" alt="">' if p.get("cover") else ""
    body = f"""<article class="post wrap">
  <h1>{esc(p['title'])}</h1>
  {tags}
  <div class="meta">{p['date']}</div>
  {cover}
  <div class="post-body">{fix_links(p['body'])}</div>
  <p class="back"><a href="/blog">← Blog</a></p>
</article>"""
    desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p["body"])).strip()[:155]
    return layout(p["title"], body, desc, "/blog")


# ---------- build ----------

BASE = os.environ.get("SITE_BASE", "").rstrip("/")  # es. /mautoma_website per l'anteprima su github.io


def with_base(text):
    if not BASE:
        return text
    text = re.sub(r'((?:href|src)=")/(?!/)', rf"\1{BASE}/", text)
    text = re.sub(r"(url\(')/(?!/)", rf"\1{BASE}/", text)
    text = text.replace('location.replace(map[m[1]])', f'location.replace("{BASE}"+map[m[1]])')
    return text


def write(path, text):
    text = with_base(text) if path.endswith((".html", "/")) else text
    f = OUT / path.lstrip("/")
    if path.endswith("/"):
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def main():
    # pulizia: tutto tranne media/
    if OUT.exists():
        for child in OUT.iterdir():
            if child.name == "media":
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    OUT.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if not BASE:
        (OUT / "CNAME").write_text(SITE["domain"] + "\n")
    (OUT / ".nojekyll").write_text("")

    posts = sorted(json.loads((CONTENT / "posts.json").read_text(encoding="utf-8")),
                   key=lambda p: p["date"], reverse=True)

    # home
    banner = f'<div class="banner" style="background-image:url(\'{media(SITE["banner"])}\')"></div>'
    write("/", layout("home", banner + f'<section class="section"><div class="wrap">{post_cards(posts)}</div></section>', active="/"))
    # blog
    write("/blog/", layout("blog", f'<section class="section"><div class="wrap">{post_cards(posts)}</div></section>', active="/blog"))
    # post
    for p in posts:
        write(post_url(p), render_post(p))

    # pagine
    for f in sorted((CONTENT / "pages").glob("*.json")):
        page = json.loads(f.read_text(encoding="utf-8"))
        slug = f.stem
        title = page.get("title") or slug
        write(f"/{slug}/", layout(title, render_sections(page["sections"]), page.get("description", ""),
                                 "/" + slug if "/" + slug in [m["href"] for m in SITE["menu"]] else ""))

    # 404 con reindirizzamento dei vecchi indirizzi dei post (slug diversi, maiuscole, ecc.)
    slugs = {p["id"]: post_url(p) for p in posts}
    redirect_js = f"""<script>
(function(){{
  var m = location.pathname.match(/\\/blog-detail\\/post\\/(\\d+)/);
  var map = {json.dumps(slugs)};
  if (m && map[m[1]] && location.pathname !== map[m[1]]) {{ location.replace(map[m[1]]); return; }}
  var p = location.pathname.replace(/\\/+$/, '').toLowerCase();
  if (p !== location.pathname.replace(/\\/+$/, '')) {{ location.replace(p + '/'); }}
}})();
</script>"""
    write("/404.html", layout("Page not found",
                              redirect_js + '<section class="section"><div class="wrap"><h1>Page not found</h1>'
                              '<p><a href="/">Go to the home page</a> or browse the <a href="/mauto2">Mautomas</a>.</p></div></section>'))

    # sitemap
    urls = ["/", "/blog/"] + [post_url(p) for p in posts] + [f"/{f.stem}/" for f in (CONTENT / "pages").glob("*.json")]
    sm = "".join(f"<url><loc>https://{SITE['domain']}{u}</loc></url>" for u in urls)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: https://{SITE['domain']}/sitemap.xml\n")
    print(f"OK: {len(posts)} post, {len(list((CONTENT / 'pages').glob('*.json')))} pagine -> {OUT}")


if __name__ == "__main__":
    main()
