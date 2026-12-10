#!/usr/bin/env python3
"""Build the draft Album 1 page (next/album/1/index.html) from the live index.html,
and pull the shared card binder out into next/js/binder.js.

Run from the repo root after any change to index.html, until the new layout goes live:
    python3 tools/build_next_album.py
"""
import re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / "index.html").read_text()
out = src

def sub(pat, rep, s, count=1, flags=0):
    new, n = re.subn(pat, rep, s, count=count, flags=flags)
    if not n:
        sys.exit(f"pattern not found: {pat[:60]}")
    return new

# ---- 1. shared binder script -> next/js/binder.js ----
m = re.search(r'<script>\n(\(\(\) => \{\n  const MANIFEST = "data/manifest\.json";.*?\n\}\)\(\);)\n</script>', out, re.S)
if not m:
    sys.exit("binder script not found")
js = m.group(1)
js = js.replace('const MANIFEST = "data/manifest.json";',
                'const CFG = window.BINDER || {};\n  const MANIFEST = CFG.manifest || "/data/manifest.json";')
js = sub(r'state\.all = \(m\.cards\|\|\[\]\)\.filter\(c => c && c\.front && c\.back && c\.team && c\.position\);',
         'state.all = (m.cards||[]).filter(c => c && c.front && c.back && c.team && c.position && (c.album||1) === (CFG.album||1));', js)
js = re.sub(r'(["\'`(=])data/', r'\1/data/', js)
header = ("// Shared card binder: filters, page-turning binder and card viewer.\n"
          "// Each album page sets window.BINDER = {album: N} before loading this file,\n"
          "// and includes the binder markup (#binder, #viewer, chips) and its styles.\n"
          "// Generated from index.html by tools/build_next_album.py.\n")
(ROOT / "next/js").mkdir(parents=True, exist_ok=True)
(ROOT / "next/js/binder.js").write_text(header + js + "\n")
out = out.replace(m.group(0), '<script>window.BINDER={album:1};</script>\n<script src="/next/js/binder.js"></script>')

# ---- 2. paths: everything absolute, since the page now lives two folders down ----
out = re.sub(r'(["\'`(=])data/', r'\1/data/', out)
out = re.sub(r'(["\'(])fonts/', r'\1/fonts/', out)
out = out.replace('href="/#card-', 'href="#card-')

# ---- 3. head: draft page, not indexed ----
out = re.sub(r'<!--SEO:LD-->.*?<!--/SEO:LD-->\n?', '', out, flags=re.S)
out = sub(r'<title>[^<]*</title>', '<title>The Open Road · Album 1 · Retro Bowl Card Maker (draft)</title>', out)
out = sub(r'<link rel="canonical"[^>]*>', '<meta name="robots" content="noindex, nofollow">', out)

# ---- 4. nav + hero: this is Album 1, home is the shelf ----
out = sub(r'<a class="brand" href="#top">RB CARD MAKER</a>', '<a class="brand" href="/next/">&#9664; ALL ALBUMS</a>', out)
out = sub(r'<div class="title-row"><h1>RETRO BOWL CARD MAKER</h1><span class="pennant" title="Still in progress"><span>PROTOTYPE</span></span></div>',
          '<div class="title-row"><h1>THE OPEN ROAD</h1><span class="pennant" title="Album 1"><span>ALBUM 1</span></span></div>', out)
out = sub(r'(<p class="oneline2">)[^<]*(</p>)',
          r'\1One coach, four seasons with each team, and a card for every team’s best. <a href="rules/" style="color:inherit">Read the house rules &rarr;</a>\2', out)

# hero: just the name and one line; the game -> cards graphic lives on the homepage now
out = sub(r'\n  <div class="intro">.*?\n  </div>', '', out, flags=re.S)
out = sub(r'<p class="oneline">[^<]*</p>', '<p class="oneline">One Coach, Many Teams</p>', out)
out = sub(r'(<p class="oneline2">)One coach, four seasons with each team,', r'\1Four seasons with each team,', out)
out = out.replace('</style>\n</head>', '.hero .oneline{margin-top:14px}.hero .stands{margin-top:70px}\n</style>\n</head>', 1)

# ---- 5. the save: the team-picking rule moves to the House Rules page ----
out = sub(r'<div class="panel pickrule"><h3>HOW THE NEXT TEAM IS PICKED</h3><p>.*?</p></div>',
          '<div class="panel pickrule"><h3>HOUSE RULES</h3><p>How this save is played: picking the next team, who gets a card, and which card. '
          '<a href="rules/" style="color:var(--yellow)">Read the house rules &rarr;</a></p></div>', out, flags=re.S)

dest = ROOT / "next/album/1/index.html"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(out)
print("wrote", dest.relative_to(ROOT), "and next/js/binder.js")
