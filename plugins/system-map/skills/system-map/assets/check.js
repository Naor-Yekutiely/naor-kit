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
    // a label must not have another lit arrow running through its text
    for (const t of [...svg.querySelectorAll('text.elabel')].filter(t => t.textContent && shown(t))) { const b = t.getBBox();
      for (const {p, n} of lit) { const e = Object.values(EDGES).find(x => x.p === p); if (e && e.lab === t) continue;
        const L = p.getTotalLength(); let k = 0; for (let i = 0; i <= 200; i++) { const q = p.getPointAtLength(L * i / 200); if (q.x > b.x + 1 && q.x < b.x + b.width - 1 && q.y > b.y + 1 && q.y < b.y + b.height - 1) k++; }
        if (k) out.add(`${state}: arrow ${n} crosses label "${t.textContent}"`); } }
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
} catch (e) { out.add('ERR ' + e.stack); }
const pre = document.createElement('pre'); pre.id = 'chk'; pre.textContent = 'CHECK\n' + [...out].join('\n'); document.body.appendChild(pre); });
