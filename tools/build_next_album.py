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

# ---- 6. album page is only the save: drop How It Works/FAQ and the Game Log, add Card Types ----
CARD_TYPES = """<section class="q" id="halftime" aria-labelledby="ctHead">
  <div class="q-head"><span class="ql">HALFTIME</span><h2 id="ctHead">CARD TYPES</h2><p>Every card in this album is one of these.</p></div>
  <div class="ctypes" id="ctypes"></div>
</section>
<style>
.ctypes{display:grid;gap:22px}
.ctype{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.7fr);gap:26px;align-items:center;padding:22px 26px}
.ctype .ct-title{display:flex;align-items:center;gap:14px}
.ctype .ct-title i{flex:none;width:30px;height:42px;border-radius:4px;box-shadow:0 0 0 3px var(--ink)}
.ctype .ct-title i.std{background:linear-gradient(#5ec8ff 0 55%,#3f9a3a 55%)}
.ctype .ct-title i.gold{background:linear-gradient(135deg,#7a5410,#ffd23f 40%,#fff3b0 50%,#ffd23f 60%,#a8740e)}
.ctype .ct-title i.old{background:#2a2148;box-shadow:0 0 0 3px #c99a00}
.ctype h3{margin:0;font-weight:400;font-size:30px;color:var(--yellow);letter-spacing:1px}
.ctype p{margin:12px 0 0;font-size:20px;line-height:1.25;color:#d9d4f5}
.ctype .ct-n{display:block;margin-top:10px;font-size:17px;color:var(--muted)}
.ct-ex{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.ct-ex a{display:block;transition:transform .15s}
.ct-ex a:hover{transform:translateY(-4px) rotate(-1deg)}
.ct-ex img{display:block;width:100%;height:auto;border-radius:7px;box-shadow:4px 5px 0 rgba(0,0,0,.35)}
@media (max-width:760px){.ctype{grid-template-columns:1fr;padding:18px 16px}.ct-ex{gap:10px}}
</style>
<script>
fetch("/data/manifest.json",{cache:"no-cache"}).then(r=>r.json()).then(m=>{
  const all=(m.cards||[]).filter(c=>c&&c.thumb&&(c.album||1)===1), ORDER=["CHI","PIT","SEA","BUF","WAS","TEN","CAR","DEN","NO","ATL","LAC"];
  const e=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const T=[
   ["std","Standard","Every carded player gets one: his career highlights and stats on the front, and his rings, awards and career line on the back.",c=>c.kind!=="record"&&!(c.records&&c.records.length)],
   ["gold","Record Breaker","Replaces the Standard card for a player who currently holds a league record. The whole card is gold, and his records go across the back.",c=>c.kind!=="record"&&c.records&&c.records.length],
   ["old","League Record Holder","An older design, made for the first few record holders. These stay in the album as they were made.",c=>c.kind==="record"]];
  const pick=L=>{const s=[...L].sort((a,b)=>ORDER.indexOf(a.team)-ORDER.indexOf(b.team)||a.name.localeCompare(b.name)),seen=new Set(),out=[];
    s.forEach(c=>{if(!seen.has(c.team)&&out.length<4){seen.add(c.team);out.push(c)}}); s.forEach(c=>{if(out.length<4&&!out.includes(c))out.push(c)}); return out};
  document.getElementById("ctypes").innerHTML=T.map(([k,name,desc,f])=>{const L=all.filter(f); if(!L.length)return "";
    return `<div class="ctype panel"><div><div class="ct-title"><i class="${k}" aria-hidden="true"></i><h3>${name}</h3></div><p>${desc}</p><span class="ct-n">${L.length} in the album</span></div>
    <div class="ct-ex">${pick(L).map(c=>`<a href="#card-${encodeURIComponent(c.id)}" title="${e(c.name)}, ${e(c.position)}, ${e(c.team)}"><img src="/data/${e(c.thumb)}" alt="${e(c.name)}'s ${name} card" width="480" height="672" loading="lazy"></a>`).join("")}</div></div>`}).join("");
});
</script>"""
out = sub(r'<section class="q" id="halftime".*?</section>', lambda _m: CARD_TYPES, out, flags=re.S)
out = sub(r'<section class="q" id="postgame".*?\n</section>', '', out, flags=re.S)
out = sub(r'<a href="#postgame" data-q="FINAL">POSTGAME</a>', '', out)
out = sub(r',\["postgame","FINAL"\]', '', out)
out = sub(r'\$\("glTeams"\)\.textContent=[^\n]*', '', out)

dest = ROOT / "next/album/1/index.html"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(out)
print("wrote", dest.relative_to(ROOT), "and next/js/binder.js")

# ---- 7. the game log lives on the homepage now: copy it between the LOG markers ----
log = re.search(r'<div class="panel log"><div class="log-wrap">(.*?)\n  </div></div>', src, re.S)
home = ROOT / "next/index.html"
h = home.read_text()
if log and "<!--LOG-->" in h:
    h = re.sub(r'<!--LOG-->.*?<!--/LOG-->', lambda _m: "<!--LOG-->" + log.group(1) + "\n    <!--/LOG-->", h, flags=re.S)
    home.write_text(h)
    print("copied game log to next/index.html")

