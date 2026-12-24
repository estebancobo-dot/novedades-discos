// N9.71: medidas de carga y navegación de la web (publicada o local). Uso: node tests/e2e/rendimiento.cjs <url> [salida.json] [artista]
// PERFILES=movil_medio,movil_lento elige cuáles (sin ella, los tres). La lanza publicar.yml tras cada publicación (N9.625): falla si lo nuestro
// (datos, código y estilos; `propio`) pasa de los topes de data/presupuesto_rendimiento.yaml. Las fotos y los tiempos solo se enseñan.
const { chromium } = require('playwright');
const fs = require('fs');
const URL = process.argv[2], SALIDA = process.argv[3];
const PERFILES = [['movil_medio', 412, 4, 9e6 / 8, 170], ['movil_lento', 412, 6, 1.6e6 / 8, 300], ['escritorio', 1280, 1, 0, 0]].filter(p => !process.env.PERFILES || process.env.PERFILES.split(',').includes(p[0]));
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
    const medir = async (p, c, etiqueta, accion) => { let bytes = 0, propio = 0, n = 0; const foto = new Set(), g = e => { if (e.type === 'Image' || /\/data\/(nombres|sellos)\.json/.test(e.request.url)) foto.add(e.requestId); };      // nombres y sellos se piden con la pantalla ya puesta, para la pestaña siguiente (`fotosDeOtrasPestanas`): no son de esta página
      const f = e => { bytes += e.encodedDataLength; n++; if (!foto.has(e.requestId)) propio += e.encodedDataLength; }; await c.send('Network.enable'); c.on('Network.requestWillBeSent', g); c.on('Network.loadingFinished', f);
      const t0 = Date.now(); await accion(); const ms = Date.now() - t0; await p.waitForTimeout(1200); c.off('Network.loadingFinished', f); c.off('Network.requestWillBeSent', g);
      const m = await p.evaluate(() => ({ fcp: __t.fcp, lcp: __t.lcp, lt: Math.round(__lt), cls: +__cls.toFixed(3) }));
      R[nom][etiqueta] = { ms, fcp: Math.round(m.fcp || 0), lcp: Math.round(m.lcp || 0), tareas_largas_ms: m.lt, cls: m.cls, peticiones: n, kb: Math.round(bytes / 1024), propio: Math.round(propio / 1024) }; };
    // carga en frío
    let { ctx, p, c } = await abre(); await frena(c);
    await medir(p, c, 'carga_en_frio', async () => { await p.goto(URL, { waitUntil: 'commit' }); await listo(p); });
    await medir(p, c, 'primer_scroll', async () => { await p.mouse.move(100, 400); await p.mouse.wheel(0, 2500); await p.waitForTimeout(2500); });
    await medir(p, c, 'abrir_ficha', async () => { await p.evaluate(() => scrollTo(0, 0)); await p.click('.tarjeta'); await p.waitForSelector('#ficha[open] .f-cuerpo', { timeout: 60000 }); });
    await medir(p, c, 'abrir_artista', async () => { await p.click('#fichaArtista'); await p.waitForSelector('.artista-cab', { timeout: 60000 }); });
    await ctx.close();
    // recarga con caché caliente
    ({ ctx, p, c } = await abre()); await p.goto(URL); await listo(p); await p.waitForTimeout(3000); await frena(c);
    await medir(p, c, 'recarga_en_caliente', async () => { await p.reload({ waitUntil: 'commit' }); await listo(p); });
    await medir(p, c, 'cambiar_filtro', async () => { await p.evaluate(() => document.querySelector('#rapidosPanel [data-rapido="30"]').click()); await p.waitForTimeout(1500); });
    await ctx.close();
    // N9.88 (A14): abrir directamente la dirección de un artista (tercer argumento: nombre, por defecto Deerhoof)
    ({ ctx, p, c } = await abre()); await frena(c);
    await medir(p, c, 'artista_directo', async () => { await p.goto(URL.replace(/\/?$/, '/') + '?artista=' + encodeURIComponent(process.argv[4] || 'Deerhoof'), { waitUntil: 'commit' }); await p.waitForSelector('.artista-cab', { timeout: 120000 }); });
    await ctx.close();
    // N9.96: un artista que no existe no baja el inicio ni los años (1,8 MB)
    ({ ctx, p, c } = await abre()); await frena(c);
    await medir(p, c, 'artista_inexistente', async () => { await p.goto(URL.replace(/\/?$/, '/') + '?artista=' + encodeURIComponent('Artista Que No Existe Zzz'), { waitUntil: 'commit' }); await p.waitForSelector('.vacio-caja', { timeout: 120000 }); });
    await ctx.close();
  }
  await b.close();
  if (SALIDA) fs.writeFileSync(SALIDA, JSON.stringify(R, null, 1));
  const L = ['| Móvil | Paso | Tarda (ms) | Contenido principal (ms) | KB en total | KB nuestros |', '|---|---|---:|---:|---:|---:|'];
  for (const [nom, v] of Object.entries(R)) for (const [caso, m] of Object.entries(v)) L.push(`| ${nom} | ${caso} | ${m.ms} | ${m.lcp} | ${m.kb} | ${m.propio} |`);
  const y = fs.readFileSync(require('path').join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8'), mal = [];
  for (const caso of ['artista_directo', 'artista_inexistente']) { const tope = +y.match(new RegExp('^' + caso + '_kb_max:\\s*(\\d+)', 'm'))[1];
    for (const [nom, v] of Object.entries(R)) if (!v[caso] || v[caso].propio > tope) mal.push(`${caso} ${nom}: ${v[caso]?.propio ?? 'sin medir'} KB nuestros, tope ${tope}`); }
  console.log(L.join('\n')); if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, '\n### Primera visita y artista directo\n\n' + L.join('\n') + '\n');
  for (const x of mal) console.error('::error::PRESUPUESTO: ' + x); process.exitCode = mal.length || !Object.keys(R).length ? 1 : 0;
})();
