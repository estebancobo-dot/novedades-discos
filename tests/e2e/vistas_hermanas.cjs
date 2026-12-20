// N9.102-4.3: las vistas hermanas no se destruyen. Novedades → scroll → Lo mejor → volver a Novedades (y «Atrás»): 0 imágenes nuevas, mismos nodos y mismo scroll.
// Uso: node tests/e2e/vistas_hermanas.cjs [--url http://localhost:8793/]   (por defecto la web publicada). Sale con código 1 si falla.
const { chromium } = require('playwright');
const i = process.argv.indexOf('--url');
const BASE = (i > 0 ? process.argv[i + 1] : 'https://estebancobo-dot.github.io/novedades-discos/').replace(/\/?$/, '/');
const dormir = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 412, height: 860 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, ignoreHTTPSErrors: true, serviceWorkers: 'block' });
  const p = await ctx.newPage();
  await p.addInitScript(() => { window.__nuevas = 0; const vistas = new WeakSet(); new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) for (const im of (n.tagName === 'IMG' ? [n] : n.querySelectorAll('img'))) if (!vistas.has(im)) { vistas.add(im); window.__nuevas++; } }).observe(document, { childList: true, subtree: true }); });
  await p.goto(BASE); await p.waitForSelector('#contenido .tarjeta', { timeout: 30000 }); await dormir(2500);
  await p.evaluate(() => scrollTo(0, 1800)); await dormir(1200);
  const foto = () => p.evaluate(() => ({ y: Math.round(scrollY), n: document.querySelectorAll('#contenido .tarjeta').length, primera: document.querySelector('#contenido .tarjeta')?.dataset.id, imgs: window.__nuevas, nodo: !!document.querySelector('#contenido').firstElementChild && (window.__ref ??= document.querySelector('#contenido .tarjeta')) === document.querySelector('#contenido .tarjeta') }));
  const a = await foto();
  await p.evaluate(() => document.querySelector('#secciones [data-destino="mejor"]').click()); await p.waitForSelector('#contenido .fila, #contenido .tarjeta, #contenido li', { timeout: 15000 }); await dormir(1500);
  const mid = await foto();
  const antes = await p.evaluate(() => window.__nuevas);
  await p.evaluate(() => document.querySelector('#secciones [data-destino="novedades"]').click()); await dormir(1200);
  const v = await foto(), nuevasVolver = v.imgs - antes;
  await p.goBack(); await dormir(800); await p.goForward(); await dormir(800);
  const w = await foto();
  const res = { antes: a, enMejor: mid.primera, alVolver: v, imagenesNuevasAlVolver: nuevasVolver, trasAtrasAdelante: w };
  console.log(JSON.stringify(res));
  const ok = nuevasVolver === 0 && Math.abs(v.y - a.y) <= 2 && v.n === a.n && v.nodo;
  console.log(ok ? 'OK: volver restaura lista y scroll sin imágenes nuevas' : 'FALLA'); await b.close(); process.exit(ok ? 0 : 1);
})();
