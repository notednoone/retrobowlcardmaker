// Shared card binder: filters, page-turning binder and card viewer.
// Each album page sets window.BINDER = {album: N} before loading this file,
// and includes the binder markup (#binder, #viewer, chips) and its styles.
// Generated from index.html by tools/build_next_album.py.
(() => {
  const CFG = window.BINDER || {};
  const MANIFEST = CFG.manifest || "/data/manifest.json";
  const POS_ORDER = ["QB","RB","WR","TE","OL","DL","LB","DB","CB","S","K","P"];
  const SORTS = {newest:"Newest", name:"Name", team:"Team"};
  const state = {all:[], team:"ALL", pos:"ALL", sort:"name", view:[], idx:0};
  const dlg = document.getElementById("viewer");
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

  function perPage(){ return matchMedia("(max-width:719px)").matches ? 6 : 9; }

  function chip(label, value, group, count, extra=""){
    const on = state[group] === value;
    return `<button type="button" class="chip ${extra}" data-g="${group}" data-v="${esc(value)}" aria-pressed="${on}">${esc(label)}${count!=null?`<small>${count}</small>`:""}</button>`;
  }

  function renderControls(){
    // counts reflect the other filter, so you can see what a click would give you
    const byPos = state.all.filter(c => state.pos==="ALL" || c.position===state.pos);
    const byTeam = state.all.filter(c => state.team==="ALL" || c.team===state.team);
    const teams = [...new Set(state.all.map(c=>c.team))].sort();
    const posMap = new Map(); state.all.forEach(c => posMap.set(c.position, c.position_name));
    const poss = [...posMap.keys()].sort((a,b)=>{const ia=POS_ORDER.indexOf(a),ib=POS_ORDER.indexOf(b);return (ia<0?99:ia)-(ib<0?99:ib)||a.localeCompare(b)});

    $("teamChips").innerHTML = chip("ALL","ALL","team",byPos.length) +
      teams.map(t => chip(t,t,"team",byPos.filter(c=>c.team===t).length,"team")).join("");
    $("posChips").innerHTML = chip("ALL","ALL","pos",byTeam.length) +
      poss.map(p => `<span title="${esc(posMap.get(p))}">${chip(p,p,"pos",byTeam.filter(c=>c.position===p).length)}</span>`).join("");
    $("sortChips").innerHTML = Object.entries(SORTS).map(([k,v]) => chip(v,k,"sort",null)).join("");
  }

  function applyFilters(){
    let v = state.all.filter(c => (state.team==="ALL"||c.team===state.team) && (state.pos==="ALL"||c.position===state.pos));
    const by = {
      newest:(a,b)=> (b.added||"").localeCompare(a.added||"") || a.name.localeCompare(b.name),
      name:(a,b)=> a.name.localeCompare(b.name) || (a.kind==="record")-(b.kind==="record"),
      team:(a,b)=> a.team.localeCompare(b.team) || a.name.localeCompare(b.name)
    }[state.sort];
    state.view = v.sort(by);
  }

  // ---- binder: one page (narrow) or a two-page spread (wide), turned with arrows ----
  const isSpread = () => matchMedia("(min-width:1240px)").matches;
  const step = () => isSpread() ? 2 : 1;
  const pageCount = () => Math.max(1, Math.ceil(state.view.length / perPage()));
  const lastStart = () => { const n = pageCount(), s = step(); return s===2 ? (Math.ceil(n/2)-1)*2 : n-1; };
  state.page = 0;
  let busy = false;

  function sheetHTML(p){
    const v = state.view, n = perPage(), real = p < pageCount();
    let h = `<section class="sheet${p%2===0?" odd":""}" aria-label="Binder page ${p+1}"><div class="sheet-head"><span>PAGE ${p+1}</span><span>${real && v.length ? `${p*n+1}-${Math.min((p+1)*n, v.length)}` : ""}</span></div><div class="pockets">`;
    for (let i=0; i<n; i++){
      const k = p*n+i, c = v[k];
      if (!c){ h += `<div class="pocket empty" aria-hidden="true">EMPTY</div>`; continue; }
      h += `<div class="pocket"><button type="button" class="card-btn" data-i="${k}" aria-label="${esc(c.name)}${c.kind==="record"?", League Record card":""}, ${esc(c.position_name)}, ${esc(c.team)}. Open card">
        <img src="/data/${esc(c.thumb||c.front)}" alt="" loading="lazy" width="480" height="672">
        <span class="peek">${esc(c.name)}</span></button></div>`;
    }
    return h + `</div></section>`;
  }
  const backHTML = () => `<section class="sheet sheet-back" aria-hidden="true"></section>`;
  const spreadHTML = (l, r) => `<div class="spread${r==null?" single":""}">${sheetHTML(l)}${r==null?"":sheetHTML(r)}</div>`;

  function updateNav(){
    const n = pageCount(), p = state.page, s = step();
    const last = Math.min(p + s, n);
    $("pageInfo").textContent = s===2 && last > p+1 ? `PAGES ${p+1}-${last} OF ${n}` : `PAGE ${p+1} OF ${n}`;
    const atStart = p <= 0, atEnd = p >= lastStart();
    ["barPrev","sidePrev"].forEach(id => $(id).disabled = atStart);
    ["barNext","sideNext"].forEach(id => $(id).disabled = atEnd);
    $("album").classList.toggle("nav-off", n <= s);
  }

  function renderBinder(){
    const v = state.view, b = $("binder");
    const filtered = state.team!=="ALL" || state.pos!=="ALL";
    $("showing").textContent = filtered
      ? `Showing ${v.length} of ${state.all.length} cards`
      : `${state.all.length} card${state.all.length===1?"":"s"} in the binder`;
    $("reset").hidden = !filtered;
    if (!v.length){
      b.innerHTML = `<div class="empty-state"><strong>NO CARDS HERE YET</strong>${state.all.length?"Nothing matches that team and position.":"The binder is empty. The first cards are on their way."}</div>`;
      $("pageInfo").textContent = ""; $("album").classList.add("nav-off");
      return;
    }
    const s = step();
    state.page = Math.max(0, Math.min(state.page - state.page % s, lastStart()));
    b.innerHTML = s===2 ? spreadHTML(state.page, state.page+1) : spreadHTML(state.page, null);
    updateNav();
  }

  const reduceMotion = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
  const DUR = 1150;
  const ease = t => t<.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2;   // slow corner lift, quick sweep, soft landing

  // clip a polygon to the half-plane where f(point) >= 0
  function clipPoly(pts, f){
    const out = [];
    for (let i=0; i<pts.length; i++){
      const a = pts[i], b = pts[(i+1)%pts.length], fa = f(a), fb = f(b);
      if (fa >= 0) out.push(a);
      if ((fa >= 0) !== (fb >= 0)){ const t = fa/(fa-fb); out.push([a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t]); }
    }
    return out;
  }
  const polyCSS = pts => pts.length < 3 ? "polygon(0 0,0 0,0 0)" : "polygon(" + pts.map(p => p[0].toFixed(1)+"px "+p[1].toFixed(1)+"px").join(",") + ")";

  // Page turn as a corner peel. Geometry is always "turn the right-hand page to the left";
  // turning back plays the same turn in reverse.
  function turn(dir){
    if (busy || !state.view.length) return;
    const s = step(), from = state.page, to = from + dir*s;
    if (to < 0 || to > lastStart()) return;
    if (reduceMotion()){ state.page = to; renderBinder(); return; }
    busy = true;
    const book = $("binder"), spread = s === 2;
    const base = dir > 0 ? from : to;                     // spread the forward turn starts from
    let frontHTML, backSheet;
    if (spread){
      book.innerHTML = spreadHTML(base, base+3);          // left page of base, right page after the turn
      frontHTML = sheetHTML(base+1); backSheet = sheetHTML(base+2);
    } else {
      book.innerHTML = spreadHTML(dir > 0 ? to : from, null);
      frontHTML = sheetHTML(dir > 0 ? from : to); backSheet = backHTML();
    }
    const sheets = book.querySelectorAll(".spread > .sheet");
    const pageEl = spread ? sheets[1] : sheets[0];
    const br = book.getBoundingClientRect(), pr = pageEl.getBoundingClientRect();
    const w = pr.width, h = pr.height, ox = spread ? w : 0;   // ox = spine (rings) x inside the layer box
    const pc = document.createElement("div");
    pc.className = "pc";
    pc.style.cssText = `left:${pr.left-br.left-ox}px;top:${pr.top-br.top}px;width:${spread?2*w:w}px;height:${h}px;overflow:${spread?"visible":"hidden"}`;
    pc.innerHTML = `<div class="pc-layer pc-shadow"><i class="stripe"></i></div>
      <div class="pc-layer pc-front">${frontHTML}</div>
      <div class="pc-layer pc-backwrap"><div class="pc-layer pc-backclip"><div class="pc-back" style="width:${w}px;height:${h}px">${backSheet}</div></div></div>
      <div class="pc-layer pc-flapshade"><i class="stripe"></i></div>`;
    book.appendChild(pc);
    const front = pc.querySelector(".pc-front"), fs = front.firstElementChild;
    fs.style.cssText = `left:${ox}px;width:${w}px;height:${h}px`;
    const shadow = pc.querySelector(".pc-shadow"), shStripe = shadow.firstElementChild;
    const backwrap = pc.querySelector(".pc-backwrap"), backclip = pc.querySelector(".pc-backclip"), back = pc.querySelector(".pc-back");
    const flapshade = pc.querySelector(".pc-flapshade"), flStripe = flapshade.firstElementChild;
    const rect = [[ox,0],[ox+w,0],[ox+w,h],[ox,h]];
    const finalLeft = ox - w, B = 0.6*w;

    function frame(e){
      const th = Math.PI*e;
      const O = [ox+w, 0], C = [ox + w - 2*w*e, B*Math.sin(th)];
      let nx = O[0]-C[0], ny = O[1]-C[1]; const len = Math.hypot(nx, ny);
      if (len < 0.5){                                       // flat: nothing folded yet
        front.style.clipPath = "none"; backclip.style.clipPath = shadow.style.clipPath = flapshade.style.clipPath = polyCSS([]);
        return;
      }
      nx /= len; ny /= len;
      const M = [(O[0]+C[0])/2, (O[1]+C[1])/2];
      const side = p => (p[0]-M[0])*nx + (p[1]-M[1])*ny;    // > 0: the part being lifted
      const lifted = clipPoly(rect, side), flat = clipPoly(rect, p => -side(p));
      const refl = p => { const d = 2*side(p); return [p[0]-d*nx, p[1]-d*ny]; };
      const flap = lifted.map(refl);
      front.style.clipPath = polyCSS(flat);
      shadow.style.clipPath = polyCSS(lifted);
      backclip.style.clipPath = flapshade.style.clipPath = polyCSS(flap);
      // back of the sheet: mirror across the rings, then across the fold (a rotation, so it reads correctly)
      const T = (px, py) => refl([2*ox - (finalLeft+px), py]);
      const p0 = T(0,0), p1 = T(1,0), p2 = T(0,1);
      back.style.transform = `matrix(${p1[0]-p0[0]},${p1[1]-p0[1]},${p2[0]-p0[0]},${p2[1]-p0[1]},${p0[0]},${p0[1]})`;
      const ang = Math.atan2(ny, nx), bend = Math.sin(th);
      shStripe.style.width = (24 + 150*bend) + "px";
      shStripe.style.transform = `translate(${M[0]}px,${M[1]}px) rotate(${ang}rad) translateY(-3000px)`;
      flStripe.style.width = Math.max(40, 0.55*len) + "px";
      flStripe.style.transform = `translate(${M[0]}px,${M[1]}px) rotate(${ang+Math.PI}rad) translateY(-3000px)`;
      backwrap.style.filter = `drop-shadow(${(-nx*9).toFixed(1)}px ${(-ny*9).toFixed(1)}px 10px rgba(0,0,0,.5))`;
    }
    const forward = dir > 0, t0 = performance.now();
    frame(forward ? 0 : 1);
    function tick(now){
      const t = Math.min(1, (now - t0)/DUR), e = forward ? ease(t) : 1 - ease(t);
      frame(e);
      if (t < 1) requestAnimationFrame(tick);
      else { state.page = to; busy = false; renderBinder(); }
    }
    requestAnimationFrame(tick);
  }
  ["barPrev","sidePrev"].forEach(id => $(id).addEventListener("click", () => turn(-1)));
  ["barNext","sideNext"].forEach(id => $(id).addEventListener("click", () => turn(1)));
  document.addEventListener("keydown", e => {
    if (dlg.open || e.altKey || e.ctrlKey || e.metaKey || /input|textarea|select/i.test(e.target.tagName)) return;
    if (e.key==="ArrowRight") turn(1); else if (e.key==="ArrowLeft") turn(-1);
  });
  let bx = null, by = null;
  $("binder").addEventListener("touchstart", e => { bx = e.touches[0].clientX; by = e.touches[0].clientY; }, {passive:true});
  $("binder").addEventListener("touchend", e => {
    if (bx==null) return; const dx = e.changedTouches[0].clientX - bx, dy = e.changedTouches[0].clientY - by; bx = null;
    if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy)*1.5) turn(dx<0 ? 1 : -1);
  });

  function renderAll(){ renderControls(); applyFilters(); renderBinder(); }

  // ---- viewer ----
  const flipper = $("flipper");
  let lastFocus = null;
  function show(i, dir){
    const c = state.view[i]; if (!c) return;
    state.idx = i;
    // whichever side is facing up stays up on the next card
    if (dir && !matchMedia("(prefers-reduced-motion:reduce)").matches)
      $("stage").animate([{transform:`translateX(${dir*60}px) rotate(${dir*3}deg)`,opacity:0},{transform:"none",opacity:1}], {duration:260, easing:"cubic-bezier(.2,.8,.3,1)"});
    $("vFront").src = "/data/" + c.front; $("vFront").alt = `${c.name} card, front`;
    $("vBack").src = "/data/" + c.back;  $("vBack").alt = `${c.name} card, back`;
    $("vName").textContent = c.name;
    $("vMeta").textContent = `${c.kind==="record"?"League Record · ":c.records?"Record Breaker · ":""}${c.position_name} · ${c.team}`;
    $("vPrev").disabled = i === 0;
    $("vNext").disabled = i === state.view.length - 1;
    // preload neighbours
    [i-1,i+1].forEach(j => { const n = state.view[j]; if (n){ new Image().src="/data/"+n.front; new Image().src="/data/"+n.back; }});
  }
  function open(i){ lastFocus = document.activeElement; flipper.classList.remove("flipped"); show(i); dlg.showModal(); $("vFlip").focus(); document.body.style.overflow="hidden"; }
  function flip(){ flipper.classList.toggle("flipped"); }
  dlg.addEventListener("close", () => { document.body.style.overflow=""; lastFocus && lastFocus.focus();
    if (location.hash.startsWith("#card-")) history.replaceState(null, "", location.pathname + location.search); });
  // A link like /#card-<id> (from the leaderboards) opens that card in the viewer
  function openFromHash(e){
    if (!location.hash.startsWith("#card-") || !state.all.length) return;
    const id = decodeURIComponent(location.hash.slice(6));
    if (!state.all.some(c => c.id === id)) return;
    if (!state.view.some(c => c.id === id)){ state.team="ALL"; state.pos="ALL"; renderAll(); }
    const i = state.view.findIndex(c => c.id === id);
    if (i >= 0 && !dlg.open){ if (!e) $("album").scrollIntoView({block:"start"}); open(i); }   // a click on the page keeps you where you are; only a shared link jumps to the album
  }
  addEventListener("hashchange", openFromHash);
  dlg.addEventListener("click", e => { if (e.target.classList.contains("viewer") || e.target.classList.contains("stage-row")) dlg.close(); });
  flipper.addEventListener("click", flip);
  $("vFlip").addEventListener("click", flip);
  $("vClose").addEventListener("click", () => dlg.close());
  const step2 = d => { const j = state.idx + d; if (j >= 0 && j < state.view.length) show(j, d); };
  $("vPrev").addEventListener("click", () => step2(-1));
  $("vNext").addEventListener("click", () => step2(1));
  // tilt: the spot under the mouse is pressed down, like pushing on a real card
  const tilt = $("tilt"), MAXT = 12;
  tilt.addEventListener("pointermove", e => {
    if (e.pointerType !== "mouse" || matchMedia("(prefers-reduced-motion:reduce)").matches) return;
    const r = tilt.getBoundingClientRect(), px = (e.clientX - r.left)/r.width, py = (e.clientY - r.top)/r.height;
    const ry = (px - 0.5) * 2 * MAXT, rx = (0.5 - py) * 2 * MAXT;
    tilt.classList.add("live");
    tilt.style.transform = `perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`;
    tilt.style.setProperty("--gx", (px*100).toFixed(1)+"%"); tilt.style.setProperty("--gy", (py*100).toFixed(1)+"%");
  });
  tilt.addEventListener("pointerleave", () => { tilt.classList.remove("live"); tilt.style.transform = ""; });
  dlg.addEventListener("keydown", e => {
    if (e.key==="ArrowLeft") { step2(-1); e.preventDefault(); }
    else if (e.key==="ArrowRight") { step2(1); e.preventDefault(); }
    else if (e.key==="f"||e.key==="F") flip();
  });
  let tx = null;
  dlg.addEventListener("touchstart", e => tx = e.touches[0].clientX, {passive:true});
  dlg.addEventListener("touchend", e => {
    if (tx==null) return; const dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 60) step2(dx<0 ? 1 : -1);
  });

  // ---- events ----
  document.addEventListener("click", e => {
    const ch = e.target.closest(".chip");
    if (ch){ if (busy) return; state[ch.dataset.g] = ch.dataset.v; state.page = 0; renderAll(); document.querySelector(`.chip[data-g="${ch.dataset.g}"][data-v="${CSS.escape(ch.dataset.v)}"]`)?.focus(); return; }
    const cb = e.target.closest(".card-btn");
    if (cb) open(+cb.dataset.i);
  });
  $("reset").addEventListener("click", () => { if (busy) return; state.team="ALL"; state.pos="ALL"; state.page = 0; renderAll(); });
  let lastN = perPage(), lastS = step();
  addEventListener("resize", () => { if (!busy && (perPage()!==lastN || step()!==lastS)){ lastN=perPage(); lastS=step(); renderBinder(); }});

  // ---- share ----
  const SHARE_URL = "https://retrobowlcardmaker.com/";
  const SHARE_TEXT = "Retro Bowl Card Maker: from game to cards";
  const enc = encodeURIComponent;
  const shareLinks = {
    facebook: `https://www.facebook.com/sharer/sharer.php?u=${enc(SHARE_URL)}`,
    x: `https://twitter.com/intent/tweet?url=${enc(SHARE_URL)}&text=${enc(SHARE_TEXT)}`,
    reddit: `https://www.reddit.com/submit?url=${enc(SHARE_URL)}&title=${enc(SHARE_TEXT)}`,
    bluesky: `https://bsky.app/intent/compose?text=${enc(SHARE_TEXT + " " + SHARE_URL)}`,
    email: `mailto:?subject=${enc(SHARE_TEXT)}&body=${enc("Check this out: " + SHARE_URL)}`
  };
  document.querySelectorAll("[data-share]").forEach(a => a.href = shareLinks[a.dataset.share]);
  const shareBtn = $("shareBtn"), sharePop = $("sharePop");
  const setPop = open => { sharePop.hidden = !open; shareBtn.setAttribute("aria-expanded", String(open)); };
  shareBtn.addEventListener("click", async () => {
    // phones and tablets: use the device's own share sheet
    if (navigator.share && matchMedia("(pointer:coarse)").matches){
      try { await navigator.share({title: document.title, text: SHARE_TEXT, url: SHARE_URL}); return; }
      catch (e) { if (e && e.name === "AbortError") return; }
    }
    setPop(sharePop.hidden);
  });
  document.addEventListener("click", e => { if (!sharePop.hidden && !e.target.closest(".share-wrap")) setPop(false); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !sharePop.hidden){ setPop(false); shareBtn.focus(); } });
  sharePop.addEventListener("click", e => { if (e.target.closest("a[data-share]")) setPop(false); });
  $("copyLink").addEventListener("click", async () => {
    const btn = $("copyLink"), lbl = btn.querySelector(".lbl");
    let ok = false;
    try { await navigator.clipboard.writeText(SHARE_URL); ok = true; }
    catch (e) {
      const t = document.createElement("textarea"); t.value = SHARE_URL; t.style.cssText = "position:fixed;opacity:0";
      document.body.appendChild(t); t.select(); try { ok = document.execCommand("copy"); } catch (_) {} t.remove();
    }
    lbl.textContent = ok ? "Link copied!" : SHARE_URL;
    btn.classList.toggle("copied", ok);
    setTimeout(() => { lbl.textContent = "Copy link"; btn.classList.remove("copied"); }, 2000);
  });

  // ---- load ----
  fetch(MANIFEST, {cache:"no-cache"}).then(r => r.json()).then(m => {
    state.all = (m.cards||[]).filter(c => c && c.front && c.back && c.team && c.position && (c.album||1) === (CFG.album||1));
    renderAll(); openFromHash();
  }).catch(() => {
    $("binder").innerHTML = `<div class="empty-state"><strong>CAN'T FIND THE CARDS</strong>The card list didn't load. Try refreshing the page.</div>`;
  });
})();
