// N9.127: al entrar en la página de un artista con su ficha aún por llegar, la cabecera pasa a un esqueleto con el nombre real y
// al llegar la ficha el CLS de ese momento debe ser ~0 (antes 0,01–0,08: el contenido anterior se cambiaba entero).
// Uso: NODE_PATH=/opt/node-tools/node_modules node tests/e2e/cls_artista.cjs <url> [artista] [movil=1]
const { chromium } = require('playwright');
(async () => {
  const [, , url, art = 'Foo Fighters', movil = '1'] = process.argv; const b = await chromium.launch();
  const ctx = await b.newContext(movil === '1' ? { viewport: { width: 412, height: 860 }, isMobile: true, serviceWorkers: 'block' } : { viewport: { width: 1280, height: 800 }, serviceWorkers: 'block' });
  const p = await ctx.newPage(); const c = await ctx.newCDPSession(p); await c.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await p.route(/data\/artistas\//, async r => { await new Promise(s => setTimeout(s, 2500)); r.continue(); });
  await p.addInitScript(() => { window.__ls = []; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__ls.push({ v: e.value, t: e.startTime }); }).observe({ type: 'layout-shift', buffered: true }); });
  await p.goto(url); await p.waitForTimeout(3000);
  const t0 = await p.evaluate(a => { const t = performance.now(); irArtista(a); return t; }, art);
  await p.waitForSelector('.a-esqueleto', { timeout: 3000 }); const nom = await p.$eval('.a-esqueleto .a-nombre', e => e.textContent);
  await p.waitForFunction(() => !document.querySelector('.a-esqueleto') && document.querySelector('.a-resumen, .a-origen:not(.a-cargando)'), null, { timeout: 15000 });
  await p.waitForTimeout(1500);
  const ls = await p.evaluate(() => window.__ls), llegada = ls.filter(x => x.t > t0 + 1500).reduce((a, x) => a + x.v, 0);
  console.log(JSON.stringify({ esqueleto_nombre: nom, cls_llegada_ficha: +llegada.toFixed(4), cls_total: +ls.reduce((a, x) => a + x.v, 0).toFixed(4) }));
  await b.close(); if (nom !== art || llegada > 0.001) { console.error('FALLO: el nombre no coincide o la ficha mueve el diseño'); process.exit(1); }
})();
