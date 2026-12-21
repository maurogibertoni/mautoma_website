# mautoma.com — istruzioni per le modifiche

Sito statico di Mauro Gibertoni (automa/modalità solitario per giochi da tavolo), migrato da Aruba SuperSite.
Lingua del sito: inglese. Lingua con il proprietario: italiano.

## Struttura
- `content/site.json` — dominio, logo, banner, menu, `theme` (tema grafico attivo: `contrast`), testi della home (`tagline`, `hero_title`, `hero_text`).
- `content/posts.json` — post del blog: `id` (numero, univoco), `slug`, `title`, `date` (AAAA-MM-GG), `tags`, `cover` (URL immagine, mostrata intera nel post), `card_cover` (facoltativa: versione ritagliata per le schede di home e blog), `body` (HTML semplice: `<p>`, `<br>`, `<a>`, `<ul>`, `<strong>`).
- `content/pages/<slug>.json` — una pagina per file, pubblicata su `/<slug>/`. Formato: `title` + `sections[]`;
  ogni sezione ha `bg` (colore), `bgimg` (immagine di sfondo, opzionale), `dark` (testo chiaro), `rows[]`;
  ogni riga è una lista di elementi con `w` (larghezza 0–1) e `type`:
  `text` (`html`, `align`, `color`, `size`), `image` (`src`, `href`), `button` (`text`, `href`),
  `gallery` (`srcs`), `video` (`src`), `stack` (`items`: elementi impilati in una colonna).
- `content/media_map.json` — URL originali SuperSite → file locali in `docs/media/`. Tutti i 311 file (164 PDF, 147 immagini) sono stati scaricati il 2026-12-20: il sito non dipende più da SuperSite. Copia degli originali sul PC del proprietario in Documenti\mautoma-backup\files.
- `assets/themes/contrast.css` (+ `_base.css`) — grafica attuale, scelta dal proprietario (tutto il sito in blu notte con intestazione bianca e linee chiare spesse tra le sezioni, accento azzurro, Space Grotesk + Inter). `assets/style.css` è la vecchia grafica SuperSite, non più usata.
- Statistiche di visita: GoatCounter (senza cookie), pannello https://maurogibertoni.goatcounter.com (account del proprietario). Lo script è aggiunto da build.py (variabile STATS) solo nella build senza SITE_BASE.
- `tools/build.py` — genera il sito in `docs/` (servito da GitHub Pages, branch `main`, cartella `/docs`).

## Flusso di lavoro
1. Modifica i file in `content/` (o `assets/`).
2. `python3 tools/build.py` (senza SITE_BASE: il sito è servito su https://www.mautoma.com, dominio personalizzato di GitHub Pages; `docs/CNAME` = www.mautoma.com).
3. Controlla il risultato (es. screenshot con Chrome headless da `python3 -m http.server` in `docs/`).
4. Commit e push su `main`: GitHub Pages pubblica in circa un minuto.

## Convenzioni
- Nuovo post: nuovo `id` = massimo esistente + 1; slug in minuscolo con trattini; data di oggi.
- Gli indirizzi dei post sono `/blog-detail/post/<id>/<slug>/` (come su SuperSite, per non rompere i link già condivisi).
  `404.html` reindirizza le vecchie varianti dello slug.
- Nuova pagina di automa: copia una pagina esistente simile (es. `content/pages/terminus.json`), aggiorna testi,
  immagine e PDF, e aggiungi la copertina con link nella griglia di `content/pages/mauto2.json`.
- I file nuovi (immagini, PDF) vanno in `docs/media/` e si collegano con percorsi tipo `/media/nome-file.pdf`.
  Non cancellare mai `docs/media/` (build.py lo conserva).
