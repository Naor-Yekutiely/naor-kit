(() => { const h = location.hash.slice(1);
  if (h === 'high') { setDetail(false); applyFilter('all'); introPanel(); }
  if (h === 'full') { setDetail(true); applyFilter('all'); introPanel(); }
  if (h === 'live') { setDetail(true); applyFilter('live'); }
  if (h === 'node') { setDetail(true); const n = N.find(n => EXT[n.id]) || N[0]; nodePanel(n.id); }
  if (h === 'flow' && TABS.includes('flows') && FLOWS.length) { setView('flows'); fi = 0; si = Math.min(2, FLOWS[0].steps.length - 1); flowPanel(); }
  if (h === 'deploy' && TABS.includes('deploy') && DEPLOYS.length) { di = 0; dsi = Math.min(9, DEPLOYS[0].steps.length - 1); setView('deploy'); }
  document.querySelectorAll('.ext,.ext-chip').forEach(e => e.style.animation = 'none');
})();
