// N9.71: medidas de carga y navegación de la web (publicada o local). Uso: NODE_PATH=… node tests/e2e/rendimiento.cjs <url> [salida.json]
const { chromium } = require('playwright');
const fs = require('fs');
const URL = process.argv[2], SALIDA = process.argv[3];
const PERFILES = [['movil_medio', 412, 4, 9e6 / 8, 170], ['movil_lento', 412, 6, 1.6e6 / 8, 300], ['escritorio', 1280, 1, 0, 0]];
const OBS = () => { window.__t = {}; window.__lt = 0; window.__cls = 0;
  new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') __t.fcp = e.startTime; }).observe({ type: 'paint', buffered: true });
  new PerformanceObserver(l => { for (const e of l.getEntries()) __t.lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
  new PerformanceObserver(l => { for (const e of l.getEntries()) __lt += Math.max(0, e.duration - 50); }).observe({ type: 'longtask', buffered: true });
  new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) __cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); };
const listo = p => p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 120000 });
(async () => {
  const b = await chromium.launch(); const R = {};
  for (const [nom, w, cpu, bw, rtt] of PERFILES) {
    R[nom] = {};
    const abre = async () => { const ctx = await b.newContext({ viewport: { width: w, height: 900 }, isMobile: w < 768, hasTouch: w < 768, serviceWorkers: 'allow' }); const p = await ctx.newPage(); const c = await ctx.newCDPSession(p); await p.addInitScript(OBS); return { ctx, p, c }; };
    const frena = async c => { if (cpu > 1) await c.send('Emulation.setCPUThrottlingRate', { rate: cpu }); if (bw) await c.send('Network.emulateNetworkConditions', { offline: false, downloadThroughput: bw, uploadThroughput: bw / 3, latency: rtt }); };
    const medir = async (p, c, etiqueta, accion) => { let bytes = 0, n = 0; const f = e => { bytes += e.encodedDataLength; n++; }; await c.send('Network.enable'); c.on('Network.loadingFinished', f);
      const t0 = Date.now(); await accion(); const ms = Date.now() - t0; await p.waitForTimeout(1200); c.off('Network.loadingFinished', f);
      const m = await p.evaluate(() => ({ fcp: __t.fcp, lcp: __t.lcp, lt: Math.round(__lt), cls: +__cls.toFixed(3) }));
      R[nom][etiqueta] = { ms, fcp: Math.round(m.fcp || 0), lcp: Math.round(m.lcp || 0), tareas_largas_ms: m.lt, cls: m.cls, peticiones: n, kb: Math.round(bytes / 1024) }; };
    // carga en frío
    let { ctx, p, c } = await abre(); await frena(c);
    await medir(p, c, 'carga_en_frio', async () => { await p.goto(URL, { waitUntil: 'commit' }); await listo(p); });
    await medir(p, c, 'primer_scroll', async () => { await p.mouse.move(100, 400); await p.mouse.wheel(0, 2500); await p.waitForTimeout(2500); });
    await medir(p, c, 'abrir_ficha', async () => { await p.evaluate(() => scrollTo(0, 0)); await p.click('.tarjeta'); await p.waitForSelector('#ficha[open] .f-cuerpo', { timeout: 60000 }); });
    await medir(p, c, 'abrir_artista', async () => { await p.click('#ficha .enlace-filtro, #ficha a[data-artista], #ficha [data-artista]').catch(() => {}); await p.waitForTimeout(2500); });
    await ctx.close();
    // recarga con caché caliente
    ({ ctx, p, c } = await abre()); await p.goto(URL); await listo(p); await p.waitForTimeout(3000); await frena(c);
    await medir(p, c, 'recarga_en_caliente', async () => { await p.reload({ waitUntil: 'commit' }); await listo(p); });
    await medir(p, c, 'cambiar_filtro', async () => { if (await p.locator('.fechas-sel').isVisible()) await p.selectOption('.fechas-sel', '30'); else await p.click('#rapidos [data-rapido="30"]'); await p.waitForTimeout(1500); });
    await ctx.close();
    // N9.88 (A14): abrir directamente la dirección de un artista (tercer argumento: nombre, por defecto Deerhoof); presupuesto en data/presupuesto_rendimiento.yaml
    ({ ctx, p, c } = await abre()); await frena(c);
    await medir(p, c, 'artista_directo', async () => { await p.goto(URL.replace(/\/?$/, '/') + '?artista=' + encodeURIComponent(process.argv[4] || 'Deerhoof'), { waitUntil: 'commit' }); await p.waitForSelector('.artista-cab', { timeout: 120000 }); });
    await ctx.close();
    // N9.96: un artista que no existe no baja el inicio ni los años (antes 1,8 MB); presupuesto artista_inexistente_kb_max
    ({ ctx, p, c } = await abre()); await frena(c);
    await medir(p, c, 'artista_inexistente', async () => { await p.goto(URL.replace(/\/?$/, '/') + '?artista=' + encodeURIComponent('Artista Que No Existe Zzz'), { waitUntil: 'commit' }); await p.waitForSelector('.artista-cab, .vacio, .estado:not([hidden])', { timeout: 120000 }); });
    await ctx.close();
  }
  await b.close();
  const txt = JSON.stringify(R, null, 1); if (SALIDA) fs.writeFileSync(SALIDA, txt); console.log(txt);
  // N9.95 (B2): aviso (no falla) si abrir ?artista= pesa más que artista_directo_kb_max de data/presupuesto_rendimiento.yaml
  try { const y = fs.readFileSync(require('path').join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8');
    for (const caso of ['artista_directo', 'artista_inexistente']) { const m = y.match(new RegExp('^' + caso + '_kb_max:\\s*(\\d+)', 'm'));
      for (const [nom, v] of Object.entries(R)) if (m && v[caso] && v[caso].kb > +m[1]) console.error(`PRESUPUESTO: ${caso} ${nom} ${v[caso].kb} KB > ${m[1]} KB`); } } catch (e) {}
})();
