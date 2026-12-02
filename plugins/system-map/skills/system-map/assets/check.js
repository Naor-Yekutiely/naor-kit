// Waits for web fonts so text widths are the real ones.
document.fonts.ready.then(() => { const out = new Set(); try {
  const VBW = svg.viewBox.baseVal.width, VBH = svg.viewBox.baseVal.height;
  const hit = (a, b, m = 0) => a.x + m < b.x + b.width && b.x + m < a.x + a.width && a.y + m < b.y + b.height && b.y + m < a.y + a.height;
  const shown = el => el.getAttribute('hidden') === null && getComputedStyle(el).display !== 'none';
  for (const g of svg.querySelectorAll('.node')) { const r = g.querySelector('rect.box').getBBox();
    for (const t of g.querySelectorAll('text')) { const b = t.getBBox(); if (b.x + b.width > r.x + r.width - 6) out.add(`CLIP ${g.getAttribute('aria-label')}: "${t.textContent}"`); } }
  function audit(state) {
    const nodes = [...svg.querySelectorAll('.node')].filter(shown).map(g => ({n:g.getAttribute('aria-label'), b:g.querySelector('rect.box').getBBox()}));
    const labs = [...svg.querySelectorAll('text.elabel')].filter(t => t.textContent && shown(t)).map(t => ({n:t.textContent, b:t.getBBox()}));
    const ext = [...extLayer.querySelectorAll('rect.ext-box')].map(r => ({n:'popout', b:r.getBBox()}));
    const extT = [...extLayer.querySelectorAll('.ext-eyebrow')].map(t => ({n:'OUTSIDE VRM', b:t.getBBox()}));
    const bandT = [...svg.querySelectorAll('.band-label,.band-sub')].map(t => ({n:'band title', b:t.getBBox()}));
    for (const e of [...ext, ...extT, ...labs]) for (const t of bandT) if (hit(e.b, t.b)) out.add(`${state}: "${e.n}" on a band title`);
    const pad = o => ({n:o.n, b:{x:o.b.x - 4, y:o.b.y - 3, width:o.b.width + 8, height:o.b.height + 6}});
    for (const l of labs.map(pad)) for (const u of labs) if (u.n !== l.n && hit(l.b, u.b)) out.add(`${state}: labels too close "${l.n}" / "${u.n}"`);
    for (const p of [...svg.querySelectorAll('path.edge.on')].filter(shown)) if (p.getTotalLength() < 28) out.add(`${state}: short arrow (${Math.round(p.getTotalLength())}px) ${p.parentNode === extLayer ? 'pop-out' : ''}`);
    for (const l of labs) {
      for (const r of nodes) if (hit(l.b, r.b)) out.add(`${state}: label "${l.n}" on box ${r.n}`);
      for (const r of [...ext, ...extT]) if (hit(l.b, r.b, -2)) out.add(`${state}: label "${l.n}" on a pop-out`);
      for (const u of labs) if (u !== l && u.n < l.n && hit(l.b, u.b)) out.add(`${state}: label "${l.n}" on label "${u.n}"`);
      if (l.b.x < 0 || l.b.x + l.b.width > VBW || l.b.y + l.b.height > VBH) out.add(`${state}: label "${l.n}" off the map`);
    }
    for (const g of extLayer.querySelectorAll('g.ext')) { const r = g.querySelector('rect.ext-box').getBBox(); for (const t of g.querySelectorAll('.ext-t1,.ext-t2')) { const b = t.getBBox(); if (b.x + b.width > r.x + r.width - 6) out.add(`${state}: pop-out text clipped "${t.textContent}"`); } }
    for (const c of extLayer.querySelectorAll('.ext-chip')) { const r = c.querySelector('rect').getBBox(), t = c.querySelector('text').getBBox(); if (t.width > r.width - 6) out.add(`${state}: chip text clipped "${c.textContent}"`); }
    for (const e of [...ext, ...extT]) { for (const r of nodes) if (hit(e.b, r.b)) out.add(`${state}: ${e.n} on box ${r.n}`);
      if (e.b.x + e.b.width > VBW || e.b.y + e.b.height > VBH) out.add(`${state}: pop-out off the map`); }
    // active arrows must not run underneath a box (other than their own ends)
    const lit = [...Object.values(EDGES).filter(e => e.p.classList.contains('on') && shown(e.p)).map(e => ({p:e.p, skip:[byId[e.f], byId[e.t]].map(n => n.t), n:e.id})),
                 ...[...extLayer.querySelectorAll('path')].map(p => ({p, skip:null, n:'pop-out arrow'}))];
    // no lit arrow, its own included, may run through or brush a label
    for (const t of [...svg.querySelectorAll('text.elabel')].filter(t => t.textContent && shown(t))) { const b = t.getBBox();
      for (const {p, n} of lit) {
        const L = p.getTotalLength(); let k = 0; for (let i = 0; i <= 200; i++) { const q = p.getPointAtLength(L * i / 200); if (q.x > b.x - 3 && q.x < b.x + b.width + 3 && q.y > b.y - 2 && q.y < b.y + b.height + 2) k++; }
        if (k) out.add(`${state}: arrow ${n} crosses or touches label "${t.textContent}"`); } }
    // no arrow may run through or brush a band title (every drawn arrow, lit or not: they are always visible)
    for (const e of Object.values(EDGES).filter(e => shown(e.p))) { const L = e.p.getTotalLength();
      for (const t of bandT) { const b = t.b; let k = 0;
        for (let i = 0; i <= 300; i++) { const q = e.p.getPointAtLength(L * i / 300); if (q.x > b.x - 8 && q.x < b.x + b.width + 8 && q.y > b.y - 6 && q.y < b.y + b.height + 6) k++; }
        if (k) out.add(`arrow ${e.id} runs through or next to a band title (${detail ? "full detail" : "high level"})`); } }
    // an arrow must land well inside its target box: not at a corner, and not sliding in at a shallow angle
    for (const {p, skip, n} of lit) { if (!skip) continue; const e = Object.values(EDGES).find(x => x.p === p); const r = byId[e.t];
      const L = p.getTotalLength(), end = p.getPointAtLength(L), pre = p.getPointAtLength(Math.max(0, L - 12));
      const onTopOrBottom = Math.abs(end.y - r.y) < 2 || Math.abs(end.y - (r.y + r.h)) < 2;
      const inX = Math.min(end.x - r.x, r.x + r.w - end.x), insetY = Math.min(end.y - r.y, r.y + r.h - end.y);
      if (onTopOrBottom ? inX < Math.max(10, Math.min(30, r.w / 4)) - 0.5 : insetY < Math.min(12, r.h / 4)) out.add(`${state}: arrow ${n} lands at a corner of ${r.t}`);
      const dx = Math.abs(end.x - pre.x), dy = Math.abs(end.y - pre.y);
      if (onTopOrBottom ? dx > dy : dy > dx) out.add(`${state}: arrow ${n} enters ${r.t} at a shallow angle`); }
    for (const {p, skip, n} of lit) { const L = p.getTotalLength();
      for (const r of [...nodes, ...ext]) { if (skip && skip.includes(r.n)) continue;
        let inside = 0; for (let k = 4; k < 97; k++) { const q = p.getPointAtLength(L * k / 100); if (q.x > r.b.x + 3 && q.x < r.b.x + r.b.width - 3 && q.y > r.b.y + 3 && q.y < r.b.y + r.b.height - 3) inside++; }
        if (inside > 3 && !(skip === null && r.n !== 'popout' && inside < 8)) out.add(`${state}: arrow ${n} runs under ${r.n}`); } }
  }
  for (const d of [false, true]) { setDetail(d); mode = 'map';
    audit(d ? 'full/overview' : 'high/overview');
    applyFilter('live'); audit(d ? 'full/everything live' : 'high/everything live');
    for (const f of [...document.querySelectorAll('#filters .chip')].map(b => b.dataset.f).filter(f => f !== 'all' && f !== 'live')) { applyFilter(f); audit(`${d ? 'full' : 'high'}/level ${f}`); }
    for (const n of N) { if (!d && DEEP.has(n.id)) continue; nodePanel(n.id); audit(`${d ? 'full' : 'high'}/click ${n.t}`); } }
  setDetail(true); mode = 'flows';
  for (fi = 0; fi < FLOWS.length; fi++) for (si = 0; si < FLOWS[fi].steps.length; si++) { flowPanel(); audit(`flow ${fi + 1} step ${si + 1}`); }
  if (TABS.includes('deploy')) { setView('deploy');
    for (di = 0; di < DEPLOYS.length; di++) for (dsi = 0; dsi < DEPLOYS[di].steps.length; dsi++) { dpDraw();
      const s = DEPLOYS[di].steps[dsi], st = `release story ${di + 1} step ${dsi + 1}`;
      if (!DEPLOYS[di].stages.some(([k]) => k === s.at)) out.add(`${st}: stage "${s.at}" is not in the story's stages`);
      if (s.front.length > 4 || (s.back || []).length > 2) out.add(`${st}: too many copies (front up to 4, back up to 2)`);
      if (!s.h || !s.c) out.add(`${st}: missing a title (h) or caption (c)`);
      for (const g of dpSvg.querySelectorAll('g')) { const r = g.querySelector(':scope > rect'); if (!r || !g.getBBox().width) continue; const rb = r.getBBox();
        for (const t of g.querySelectorAll(':scope > text')) { if (!t.textContent) continue; const b = t.getBBox(); if (b.x < rb.x || b.x + b.width > rb.x + rb.width - 6) out.add(`${st}: text clipped "${t.textContent}"`); } }
      for (const c of dpSvg.querySelectorAll('.copy:not(.empty)')) { const n = c.querySelector('.t1').getBBox(), v = c.querySelector('.ver').getBBox(); if (n.x + n.width + 8 > v.x) out.add(`${st}: a copy's name runs into its version`); } }
    di = 0; dsi = 0; setView('map'); }
} catch (e) { out.add('ERR ' + e.stack); }
const pre = document.createElement('pre'); pre.id = 'chk'; pre.textContent = 'CHECK\n' + [...out].join('\n'); document.body.appendChild(pre); });
