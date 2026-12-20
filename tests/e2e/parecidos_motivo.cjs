// N9.106-C12: cada fila de «Parecidos» enseña el motivo (subgénero / sello / país en común) calculado solo con datos del propio disco; sin saltos (CLS 0).
// Uso: node tests/e2e/parecidos_motivo.cjs <url_de_la_web>   (p. ej. una web servida con data/ real)
const { chromium, devices } = require('playwright');
const url = process.argv[2] || 'http://localhost:8080/';
(async () => {
  const b = await chromium.launch(), ctx = await b.newContext({ ...devices['Pixel 7'], viewport: { width: 412, height: 800 } }), p = await ctx.newPage();
  await p.goto(url); await p.waitForFunction(() => typeof DATOS !== "undefined" && DATOS && DATOS.discos && DATOS.discos.length);
  const r = await p.evaluate(async () => {
    let cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; }).observe({ type: 'layout-shift' });
    const d = DATOS.discos.find(x => x.subgeneros && x.subgeneros.length); await abrirFicha(d.id);
    for (let i = 0; i < 300 && !document.querySelector('#fRelacionados .f-lista li'); i++) await new Promise(r => setTimeout(r, 30));
    await new Promise(r => setTimeout(r, 500));
    const filas = [...document.querySelectorAll('#fRelacionados .f-lista li')];
    return { filas: filas.length, conMotivo: filas.filter(l => l.querySelector('.motivo')?.textContent.trim()).length, ext: [...document.querySelectorAll('#fRelacionados img')].filter(i => /^https?:/.test(i.getAttribute('src') || '') && !i.src.startsWith(location.origin)).length, cls };
  });
  console.log(JSON.stringify(r));
  const ok = r.filas > 0 && r.conMotivo === r.filas && r.cls < 0.01;
  console.log(ok ? 'OK' : 'FALLA'); await b.close(); process.exit(ok ? 0 : 1);
})();
