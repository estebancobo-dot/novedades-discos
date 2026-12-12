const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const base = process.argv[2] || 'http://localhost:8765/';
  const out = '/home/user/novedades-discos/docs/capturas/n9/';
  const vistas = [
    ['1-novedades', ''],
    ['2-lo-mejor', '?orden=mejor'],
    ['3-proximos', '?orden=calendario'],
    ['4-mi-musica', '?milista=1'],
    ['5-generos', '?generos=1'],
    ['6-artista', '?artista=Ella%20Langley'],
    ['7-busqueda', '?q=wilco'],
    ['8-sin-resultados', '?q=zzzzqqq'],
  ];
  const disp = { movil: { viewport: { width: 412, height: 923 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, escritorio: { viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 } };
  const medidas = {};
  for (const [dn, o] of Object.entries(disp)) {
    const ctx = await b.newContext(o); const p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(String(e)));
    for (const [n, q] of vistas) {
      await p.goto(base + q); await p.waitForTimeout(2500);
      await p.screenshot({ path: `${out}${n}-${dn}.jpg`, type: 'jpeg', quality: 70 });
      if (dn === 'movil') medidas[n] = await p.evaluate(() => {
        const bs = [...document.querySelectorAll('button,a,input,select,[role=tab]')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 0);
        const peq = bs.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).map(e => (e.id || e.className || e.tagName) + ':' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height));
        const cont = document.querySelector('#contenido h2, #contenido .tarjeta, #contenido .disco');
        const vis = bs.filter(e => e.getBoundingClientRect().top < innerHeight).length;
        return { controlesVisibles: vis, menores44: peq.length, ejemplos: peq.slice(0, 8), primerContenidoY: cont ? Math.round(cont.getBoundingClientRect().top) : null, h1: document.querySelectorAll('h1').length, scrollW: document.documentElement.scrollWidth };
      });
    }
    // ficha, filtros, leyenda
    await p.goto(base); await p.waitForTimeout(2500);
    const t = p.locator('#contenido .tarjeta, #contenido [data-id]').first();
    await t.click({ timeout: 5000 }).catch(e => errs.push('ficha ' + e.message.slice(0, 80)));
    await p.waitForTimeout(1500);
    await p.screenshot({ path: `${out}9-ficha-${dn}.jpg`, type: 'jpeg', quality: 70 });
    if (dn === 'movil') medidas['ficha'] = await p.evaluate(() => { const f = document.querySelector('#ficha'); const bs = [...f.querySelectorAll('button,a')].filter(e => e.offsetParent); return { abierta: f.open, controles: bs.length, menores44: bs.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).length, h: f.scrollHeight, secciones: [...f.querySelectorAll('h2,h3')].map(h => h.textContent.trim()).slice(0, 14) }; });
    await p.keyboard.press('Escape'); await p.waitForTimeout(500);
    await p.goto(base); await p.waitForTimeout(2000);
    await p.click('#abrirFiltros'); await p.waitForTimeout(1000);
    await p.screenshot({ path: `${out}10-filtros-${dn}.jpg`, type: 'jpeg', quality: 70 });
    if (dn === 'movil') medidas['filtros'] = await p.evaluate(() => { const pn = document.querySelector('#panel'); const bs = [...pn.querySelectorAll('button,input,select,summary')].filter(e => e.offsetParent); return { controles: bs.length, menores44: bs.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).length, alto: pn.scrollHeight, titulos: [...pn.querySelectorAll('h2,h3,summary,legend')].map(h => h.textContent.trim().slice(0, 30)).slice(0, 20) }; });
    await p.keyboard.press('Escape');
    console.log(dn, errs);
    await ctx.close();
  }
  require('fs').writeFileSync(out + 'medidas-movil.json', JSON.stringify(medidas, null, 1));
  console.log(JSON.stringify(medidas, null, 1));
  await b.close();
})();
