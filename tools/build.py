#!/usr/bin/env python3
"""Genera il sito statico di mautoma.com in docs/ a partire da content/.

Uso:  python3 tools/build.py
Variabili d'ambiente (facoltative):
  SITE_BASE=/mautoma_website   prefisso degli indirizzi (anteprima su github.io)
  SITE_THEME=studio            tema grafico (assets/themes/<nome>.css); vuoto = grafica originale SuperSite
  SITE_OUT=docs/proposte/x     cartella di uscita (default docs/)

- content/posts.json        post del blog (id, slug, title, date, tags, cover, body HTML)
- content/pages/<slug>.json pagine (sezioni con righe di elementi: testo, immagini, bottoni...)
- content/media_map.json    mappa URL remoti SuperSite -> file locali in docs/media/ (se scaricati)
"""
import html, json, os, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / os.environ.get("SITE_OUT", "docs")
DOCS = ROOT / "docs"
SITE = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))
BASE = os.environ.get("SITE_BASE", "").rstrip("/")
# Statistiche di visita (GoatCounter, senza cookie): solo nella versione pubblicata sul dominio
STATS = "" if BASE else '<script data-goatcounter="https://maurogibertoni.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n'
THEME = os.environ.get("SITE_THEME", SITE.get("theme", "")).strip()
CLEAN = bool(THEME)  # i temi nuovi usano il layout "pulito" (niente sfondi dietro i testi)

THEME_FONTS = {
    "": "family=Open+Sans:ital,wght@0,400;0,700;1,400&family=Roboto:wght@400;700",
    "studio": "family=Inter:wght@300;400;500;600;700",
    "editorial": "family=Fraunces:opsz,wght@9..144,400;9..144,600&family=Inter:wght@400;500;600",
    "contrast": "family=Space+Grotesk:wght@400;500;700&family=Inter:wght@400;500",
}

try:
    MEDIA = json.loads((CONTENT / "media_map.json").read_text(encoding="utf-8"))
except FileNotFoundError:
    MEDIA = {}

PAGES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((CONTENT / "pages").glob("*.json"))}


def media(url):
    """URL locale se il file è stato scaricato, altrimenti quello remoto."""
    if not url:
        return url
    if url.startswith("//"):
        url = "https:" + url
    local = MEDIA.get(url) or MEDIA.get(re.sub(r"/v1/[^/]+/", "/v1/w_0,h_0/", url))
    if not local:  # stesso file con un suffisso diverso nell'indirizzo (es. /o/nome file.pdf)
        h = re.search(r"/media/\d+_([0-9a-f]{40})\.", url)
        if h:
            local = next((v for v in MEDIA.values() if h.group(1) in v), None)
    if local and (DOCS / local.lstrip("/")).exists():
        return local
    return url


def fix_links(h):
    return re.sub(r'(href|src)="(https://files\.supersite\.aruba\.it/[^"]+)"',
                  lambda m: f'{m.group(1)}="{media(m.group(2))}"', h)


def esc(s):
    return html.escape(s or "", quote=True)


def strip_tags(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h or "")).strip()


def layout(title, body, description="", active="", body_class=""):
    menu = "".join(
        f'<li><a href="{m["href"]}"{" class=\"active\"" if m["href"] == active else ""}>{esc(m["label"])}</a></li>'
        for m in SITE["menu"])
    full_title = f"{title} - mautoma" if title and title.lower() not in ("mautoma", "home") else "Mautoma — " + SITE.get("tagline", "")
    desc = description or SITE["description"]
    fonts = THEME_FONTS.get(THEME, THEME_FONTS[""])
    css = f"/assets/themes/{THEME}.css" if THEME else "/assets/style.css"
    if CLEAN:
        footer = f"""<footer class="site-footer">
  <div class="wrap footer-inner">
    <div class="footer-brand"><strong>Mautoma</strong><span>{esc(SITE.get('tagline', ''))}</span></div>
    <ul class="footer-links">
      <li><a href="/mauto2">Mautomas</a></li><li><a href="/blog">Blog</a></li>
      <li><a href="mailto:{SITE['email']}">{SITE['email']}</a></li>
    </ul>
    <div class="footer-copy">© 2020–2026 Mautoma · Made in Italy</div>
  </div>
</footer>"""
    else:
        footer = '<footer class="site-footer"><div class="wrap">MAUTOMA.COM &nbsp; © 2020</div></footer>'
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
<link href="https://fonts.googleapis.com/css2?{fonts}&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{css}">
</head>
<body class="{body_class}{" dark-page" if THEME == "contrast" and "dark-page" not in body_class else ""}">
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
{footer}
{STATS}</body>
</html>
"""


# ---------- pagine a sezioni ----------

def nice_case(t, sentence=False):
    """TESTI TUTTI MAIUSCOLI -> 'Title Case' (o 'Sentence case' per i titoletti)."""
    if t.isupper() and len(t) > 4:
        t = t.capitalize() if sentence else re.sub(r"'S\b", "'s", t.title())
        if not sentence:
            t = re.sub(r"(?<=\s)(Of|The|And|A|In|For|With)(?=\s)", lambda m: m.group(1).lower(), t)
    return t


def is_headline(h):
    return bool(re.fullmatch(r"<p><strong>[^<]{1,60}</strong></p>", h) or (
        re.fullmatch(r"<p>[^<]{1,40}</p>", h) and strip_tags(h).isupper()))


def render_item(it, ctx):
    t = it["type"]
    if t == "stack":
        return "".join(render_item(x, ctx) for x in it["items"])
    if t == "text":
        h = fix_links(it["html"])
        if CLEAN:
            # niente colori/dimensioni originali; il primo testo della pagina diventa il titolo
            h = re.sub(r' style="color:[^"]*"', "", h)
            if not ctx["title_done"]:
                ctx["title_done"] = True
                m = re.match(r"\s*<(p|h\d)>(.*?)</\1>(.*)$", h, re.S)
                if m and strip_tags(m.group(3)):
                    return f'<h1 class="page-title">{esc(nice_case(strip_tags(m.group(2))))}</h1><div class="text">{m.group(3)}</div>'
                return f'<h1 class="page-title">{esc(nice_case(strip_tags(h)))}</h1>'
            if is_headline(h) or re.fullmatch(r"<h[1-3]>.*</h[1-3]>", h):
                return f'<h2 class="section-title">{esc(nice_case(strip_tags(h), sentence=True))}</h2>'
            return f'<div class="text">{h}</div>'
        cls = "text headline" if is_headline(h) else "text"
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
        href = it.get("href")
        if CLEAN and href and href.startswith("/") and href.strip("/") in PAGES:
            name = nice_case(PAGES[href.strip("/")].get("title", ""))
            return (f'<a class="game-card" href="{esc(href)}"><span class="game-cover">{img}</span>'
                    f'<span class="game-name">{esc(name)}</span></a>')
        if href:
            img = f'<a href="{esc(media(href))}">{img}</a>'
        return f'<div class="image">{img}</div>'
    if t == "button":
        href = media(it["href"])
        ext = href.startswith("http") or href.endswith(".pdf")
        target = ' target="_blank" rel="noopener"' if ext else ""
        icon = '<span class="dl-icon" aria-hidden="true">↓</span>' if CLEAN and href.lower().endswith(".pdf") else ""
        return f'<a class="button" href="{esc(href)}"{target}>{icon}<span>{esc(it["text"])}</span></a>'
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
        same = prev and not s.get("bgimg") and not prev.get("bgimg") and \
            (s.get("bg") or "#FFFFFF").upper() == (prev.get("bg") or "#FFFFFF").upper() and s.get("dark") == prev.get("dark")
        if prev and (same or (CLEAN and not s["rows"][0][0]["type"] == "text" and prev is not out[0])):
            prev["rows"] = prev["rows"] + s["rows"]
        else:
            out.append(dict(s, rows=list(s["rows"])))
    return out


def render_sections(sections, kind="page"):
    ctx = {"title_done": not CLEAN or kind == "plain"}
    out = []
    for n, s in enumerate(merge_plain(sections)):
        style, cls = [], "section"
        if not CLEAN:
            if s.get("bg"):
                style.append(f"background-color:{s['bg']}")
            if s.get("bgimg"):
                wash = "rgba(0,0,0,.55)" if s.get("dark") else "rgba(120,120,120,.6)"
                style.append(f"background-image:linear-gradient({wash},{wash}),url('{media(s['bgimg'])}')")
            if s.get("dark"):
                cls += " dark"
        else:
            items = [i for r in s["rows"] for i in r]
            flat = [x for i in items for x in (i["items"] if i["type"] == "stack" else [i])]
            if n == 0 and kind == "page":
                cls += " hero"
                left = [x for x in flat if x["type"] == "text"]
                right = [x for x in flat if x["type"] == "image"][:1]
                rest = [x for x in flat if x not in left and x not in right]
                if left and right:
                    s = dict(s, rows=[[dict(type="stack", w=0.52, items=left), dict(type="stack", w=0.44, items=right)]] + ([rest] if rest else []))
            if all(i["type"] == "button" for i in items):
                cls += " downloads"
            if all(i["type"] == "image" for i in items):
                cls += " covers"
        rows = []
        for r in s["rows"]:
            total = sum(i["w"] for i in r) or 1
            cells = []
            for it in r:
                w = it["w"] / total if total > 1 else it["w"]
                if len(r) > 1:
                    basis = f"{w * 100:.1f}%"
                else:
                    basis = "100%" if it["type"] in ("text", "gallery", "video") else f"{w * 100:.1f}%"
                cells.append(f'<div class="cell cell-{it["type"]}" style="flex-basis:{basis}">{render_item(it, ctx)}</div>')
            justify = " center" if len(r) == 1 and r[0]["type"] in ("image", "button") else ""
            rows.append(f'<div class="row{justify}">{"".join(cells)}</div>')
        st = f' style="{";".join(style)}"' if style else ""
        out.append(f'<section class="{cls}"{st}><div class="wrap">{"".join(rows)}</div></section>')
    return "\n".join(out)


# ---------- blog ----------

def post_url(p):
    return f"/blog-detail/post/{p['id']}/{p['slug']}/"


def post_cards(posts):
    cards = []
    for p in posts:
        excerpt = f'<p class="excerpt">{esc(strip_tags(p["body"])[:120].rsplit(" ", 1)[0])}…</p>' if CLEAN else ""
        cards.append(f"""<a class="card" href="{post_url(p)}">
  <div class="card-img" style="background-image:url('{media(p.get('card_cover') or p.get('cover'))}')"></div>
  <div class="card-body">
    <div class="meta">{p['date']}</div>
    <h3>{esc(p['title'])}</h3>
    {excerpt}
  </div>
</a>""")
    return f'<div class="cards">{"".join(cards)}</div>'


def render_post(p):
    tags = ""
    if p.get("tags") and not CLEAN:
        tags = '<div class="tags">' + ", ".join(esc(t) for t in p["tags"]) + "</div>"
    cover = f'<img class="post-cover" src="{media(p["cover"])}" alt="">' if p.get("cover") else ""
    body = f"""<article class="post wrap">
  <p class="back"><a href="/blog">← Blog</a></p>
  <div class="meta">{p['date']}</div>
  <h1>{esc(p['title'])}</h1>
  {tags}
  {cover}
  <div class="post-body">{fix_links(p['body'])}</div>
</article>"""
    if not CLEAN:
        body = f"""<article class="post wrap">
  <h1>{esc(p['title'])}</h1>
  {tags}
  <div class="meta">{p['date']}</div>
  {cover}
  <div class="post-body">{fix_links(p['body'])}</div>
  <p class="back"><a href="/blog">← Blog</a></p>
</article>"""
    return layout(p["title"], body, strip_tags(p["body"])[:155], "/blog", "page-post")


def render_home(posts):
    if not CLEAN:
        banner = f'<div class="banner" style="background-image:url(\'{media(SITE["banner"])}\')"></div>'
        return banner + f'<section class="section"><div class="wrap">{post_cards(posts)}</div></section>'
    official = [i for s in PAGES["mauto2"]["sections"] for r in s["rows"] for i in r if i["type"] == "image" and i.get("href")][:4]
    feat = "".join(render_item(i, {"title_done": True}) for i in official)
    return f"""<section class="home-hero">
  <div class="wrap">
    <p class="eyebrow">Mautoma · Automa design studio</p>
    <h1>{esc(SITE['hero_title'])}</h1>
    <p class="lead">{esc(SITE['hero_text'])}</p>
    <div class="hero-actions"><a class="button primary" href="/mauto2">Explore the Mautomas</a></div>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="section-head"><h2 class="section-title">Latest news</h2><a class="more" href="/blog">All posts →</a></div>
    {post_cards(posts[:3])}
  </div>
</section>
<section class="section alt">
  <div class="wrap">
    <div class="section-head"><h2 class="section-title">Official solo modes</h2><a class="more" href="/mauto2">All Mautomas →</a></div>
    <div class="covers-grid">{feat}</div>
  </div>
</section>"""


# ---------- build ----------

def with_base(text):
    if not BASE:
        return text
    text = re.sub(r'((?:href|src)=")/(?!/)', rf"\1{BASE}/", text)
    text = re.sub(r"(url\(')/(?!/)", rf"\1{BASE}/", text)
    return text.replace('location.replace(map[m[1]])', f'location.replace("{BASE}"+map[m[1]])')


def write(path, text):
    text = with_base(text) if path.endswith((".html", "/")) else text
    f = OUT / path.lstrip("/")
    if path.endswith("/"):
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def main():
    # pulizia: tutto tranne media/ e (se si costruisce il sito principale) le proposte
    keep = {"media", "proposte"}
    if OUT.exists():
        for child in OUT.iterdir():
            if child.name in keep:
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if not BASE and OUT == DOCS:
        (OUT / "CNAME").write_text(SITE["domain"] + "\n")
    (OUT / ".nojekyll").write_text("")

    posts = sorted(json.loads((CONTENT / "posts.json").read_text(encoding="utf-8")),
                   key=lambda p: p["date"], reverse=True)
    write("/", layout("home", render_home(posts), active="/", body_class="page-home dark-page"))
    blog_head = '<section class="page-head"><div class="wrap"><h1 class="page-title">Blog</h1><p class="lead">News, new Mautomas and design notes.</p></div></section>' if CLEAN else ""
    write("/blog/", layout("blog", blog_head + f'<section class="section"><div class="wrap">{post_cards(posts)}</div></section>', active="/blog", body_class="page-blog dark-page"))
    for p in posts:
        write(post_url(p), render_post(p))

    for slug, page in PAGES.items():
        title = page.get("title") or slug
        kind = "page"
        body = render_sections(page["sections"], kind)
        if CLEAN and slug == "mauto2":
            body = '<section class="page-head"><div class="wrap"><h1 class="page-title">Mautomas</h1><p class="lead">Every automa we designed: official solo modes published with the games, and free unofficial ones to download.</p></div></section>' + render_sections(page["sections"], "plain")
        menu_hrefs = [m["href"] for m in SITE["menu"]]
        write(f"/{slug}/", layout(title, body, page.get("description", ""),
                                 "/" + slug if "/" + slug in menu_hrefs else "", f"page-{slug} page-sections"))

    slugs = {p["id"]: post_url(p) for p in posts}
    redirect_js = f"""<script>
(function(){{
  var m = location.pathname.match(/\\/blog-detail\\/post\\/(\\d+)/);
  var map = {json.dumps(slugs)};
  if (m && map[m[1]] && location.pathname.indexOf(map[m[1]]) < 0) {{ location.replace(map[m[1]]); return; }}
  // Vecchi indirizzi SuperSite con un prefisso (es. /mautomas/brass-lancashire) o con maiuscole: porta alla pagina con lo stesso nome
  var pages = {json.dumps(sorted(PAGES))};
  var parts = location.pathname.toLowerCase().replace(/\\.html?$/, "").split("/").filter(Boolean);
  if (parts.length >= 1 && parts[0] !== "blog-detail") {{
    for (var i = parts.length - 1; i >= 0; i--) {{
      if (pages.indexOf(parts[i]) >= 0) {{ location.replace("{BASE}/" + parts[i] + "/"); return; }}
    }}
  }}
  if (parts.length === 1 && parts[0] === "mautomas") {{ location.replace("{BASE}/mauto2/"); return; }}
}})();
</script>"""
    write("/404.html", layout("Page not found",
                              redirect_js + '<section class="section"><div class="wrap"><h1>Page not found</h1>'
                              '<p><a href="/">Go to the home page</a> or browse the <a href="/mauto2">Mautomas</a>.</p></div></section>'))

    urls = ["/", "/blog/"] + [post_url(p) for p in posts] + [f"/{s}/" for s in PAGES]
    sm = "".join(f"<url><loc>https://{SITE['domain']}{u}</loc></url>" for u in urls)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: https://{SITE['domain']}/sitemap.xml\n")
    print(f"OK [{THEME or 'originale'}]: {len(posts)} post, {len(PAGES)} pagine -> {OUT}")


if __name__ == "__main__":
    main()
