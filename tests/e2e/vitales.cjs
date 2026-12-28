// N9.470 (D1, D2 de docs/web.md, «Reglas de diseño»): Core Web Vitals (LCP, CLS, INP) de portada y ficha, recuento de
// fetchpriority="high" y precargas de imagen en el DOM real, y axe-core (serious/critical) en portada, ficha y artista.
// Uso: node tests/e2e/vitales.cjs [carpeta_site=site] [--json salida.json] [--sin-axe]
// Informativa: escribe las cifras y SOLO sale con 1 si se pasa un presupuesto laxo de data/presupuesto_rendimiento.yaml (vitales_*) o aparece
// una violación serious/critical de axe que no esté en data/axe_base.yaml. CPU ×4 en Chromium (móvil 412 px). Los servidores externos de portadas se cortan (sin internet).
// Chromium: el de Playwright; si no está instalado, usa CHROME_PATH o google-chrome del sistema.
const playwright = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const RAIZ = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : path.join(__dirname, '../../site'));
const SALIDA = opt('--json', null), SIN_AXE = !!opt('--sin-axe', false);
const yaml = fs.readFileSync(path.join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8');
const pres = k => { const m = yaml.match(new RegExp('^' + k + ':\\s*([\\d.]+)', 'm')); return m ? +m[1] : null; };
const BASE_AXE = (() => { try { return new Set([...fs.readFileSync(path.join(__dirname, '../../data/axe_base.yaml'), 'utf8').matchAll(/^\s*-\s*["']?([a-z]+:[a-z0-9-]+)["']?/gm)].map(m => m[1])); } catch (e) { return new Set(); } })();
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml' };
const servir = () => new Promise(r => { const s = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(RAIZ, p); if (!f.startsWith(RAIZ) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end(); return; }
  const h = { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600' }, buf = fs.readFileSync(f);
  if (/json|html|javascript|css/.test(h['content-type']) && /gzip/.test(req.headers['accept-encoding'] || '')) { h['content-encoding'] = 'gzip'; res.writeHead(200, h); res.end(zlib.gzipSync(buf)); } else { res.writeHead(200, h); res.end(buf); }
}); s.listen(0, () => r(s)); });
const OBS = () => { const W = window.__v = { lcp: 0, cls: 0, inp: 0, evs: new Map() };
  new PerformanceObserver(l => { for (const e of l.getEntries()) W.lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
  new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) W.cls += e.value; }).observe({ type: 'layout-shift', buffered: true });
  // INP: la interacción más lenta (duración del evento hasta el siguiente pintado), agrupada por interactionId
  new PerformanceObserver(l => { for (const e of l.getEntries()) { if (!e.interactionId) continue; W.evs.set(e.interactionId, Math.max(W.evs.get(e.interactionId) || 0, e.duration)); W.inp = Math.max(...W.evs.values()); } }).observe({ type: 'event', buffered: true, durationThreshold: 16 }); };
const PRIORIDAD = () => { const q = s => [...document.querySelectorAll(s)];
  const imgs = q('img[fetchpriority="high"]').map(i => i.currentSrc || i.src), pre = q('link[rel="preload"][as="image"]').map(l => l.href), preAlta = q('link[rel="preload"][as="image"][fetchpriority="high"]').map(l => l.href);
  const abs = u => new URL(u, location.href).href;      // N9.501: la misma portada en otro tamaño (precarga de 250 px e imagen de 500) cuenta como una
  return { elementos_high: q('[fetchpriority="high"]').length, imagenes_high: imgs.length, precargas_imagen: pre.length, precargas_imagen_high: preAlta.length,
    portadas_high_distintas: new Set([...imgs, ...preAlta].map(u => abs(u).replace(/\/\d+x\d+[^/]*$/, '').replace(/(-\d{3,4})?\.(avif|jpg|png|webp)$/, ''))).size, fetch_high: q('link[rel="preload"][as="fetch"][fetchpriority="high"]').length }; };
(async () => {
  const srv = await servir(), URLB = 'http://localhost:' + srv.address().port + '/';
  let navegador;
  try { navegador = await playwright.chromium.launch(); } catch (e) {
    const exe = process.env.CHROME_PATH || '/usr/bin/google-chrome';
    try { navegador = await playwright.chromium.launch({ executablePath: exe, args: ['--no-sandbox'] }); console.log('AVISO: Chromium de Playwright no instalado; uso ' + exe); }
    catch (e2) { console.log('AVISO vitales: no hay navegador (' + String(e2.message).split('\n')[0] + '); se salta.'); srv.close(); return; } }
  const R = { portada: {}, ficha: {}, prioridad: {}, axe: {} }, fallos = [];
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 900 }, isMobile: true, hasTouch: true });
  await ctx.route(u => !/^http:\/\/localhost/.test(u.href) && !/^(data|blob):/.test(u.href), r => r.abort());
  const p = await ctx.newPage(); const c = await ctx.newCDPSession(p); await c.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await p.addInitScript(OBS);
  await p.goto(URLB, { waitUntil: 'commit' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 120000 });
  await p.waitForTimeout(1500);
  R.prioridad = await p.evaluate(PRIORIDAD);
  const vit = () => p.evaluate(() => ({ lcp: Math.round(__v.lcp), cls_milli: Math.round(__v.cls * 1000), inp_ms: Math.round(__v.inp) }));
  R.portada = await vit();
  // axe: portada
  const AXE = (() => { if (SIN_AXE) return null; for (const q of ['axe-core', path.join(__dirname, '../../node_modules/axe-core')]) { try { return require.resolve(q + (q.endsWith('axe-core') ? '/axe.min.js' : '/axe.min.js')); } catch (e) {} } return null; })();
  const axe = async nombre => { if (!AXE) { R.axe[nombre] = 'desactivada: axe-core no instalado (npm i axe-core)'; return; }
    await p.addScriptTag({ path: AXE }); const r = await p.evaluate(() => axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'], resultTypes: ['violations'] }));
    const g = r.violations.filter(v => v.impact === 'serious' || v.impact === 'critical'); R.axe[nombre] = g.map(v => ({ regla: v.id, impacto: v.impact, nodos: v.nodes.length, ejemplo: v.nodes[0].target.join(' ') }));
    for (const v of g) if (!BASE_AXE.has(nombre + ':' + v.id)) fallos.push(`axe ${nombre}: ${v.id} (${v.impact}, ${v.nodes.length}) ${v.nodes[0].target.join(' ')} — nueva; si es aceptada añadirla a data/axe_base.yaml`); };
  await axe('portada');
  // INP: clic real sobre la primera tarjeta y apertura de la ficha
  await p.evaluate(() => { __v.evs.clear(); __v.inp = 0; });
  const t0 = Date.now(); await p.click('.tarjeta'); await p.waitForSelector('#ficha[open] .f-cuerpo', { timeout: 60000 }); const ms_abrir = Date.now() - t0;
  await p.waitForTimeout(1200);
  R.ficha = Object.assign(await vit(), { abrir_ms: ms_abrir }); await axe('ficha');
  // Abrir un disco se mide tres veces, cada una con la web recién abierta, y cuenta la de en medio: con una sola, el mismo código daba de 128 a 208 ms según la máquina (28-dic)
  const veces = [R.ficha.inp_ms];
  for (let i = 0; i < 2; i++) {
    const otro = await navegador.newContext({ viewport: { width: 412, height: 900 }, isMobile: true, hasTouch: true }); await otro.route(u => !/^http:\/\/localhost/.test(u.href) && !/^(data|blob):/.test(u.href), r => r.abort());
    const q = await otro.newPage(); await (await otro.newCDPSession(q)).send('Emulation.setCPUThrottlingRate', { rate: 4 }); await q.addInitScript(OBS); await q.goto(URLB, { waitUntil: 'commit' });
    await q.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 120000 }); await q.waitForTimeout(1500);
    await q.click('.tarjeta'); await q.waitForSelector('#ficha[open] .f-cuerpo', { timeout: 60000 }); await q.waitForTimeout(1200); veces.push(await q.evaluate(() => Math.round(__v.inp))); await otro.close();
  }
  R.ficha.inp_veces = [...veces]; R.ficha.inp_ms = veces.sort((a, b) => a - b)[1];
  // artista (desde la ficha, y si no hay enlace, directo)
  const art = await p.evaluate(() => (document.querySelector('#ficha [data-artista]') || {}).dataset?.artista || (document.querySelector('.tarjeta .t-artista') || {}).textContent || 'Deerhoof');
  await p.goto(URLB + '?artista=' + encodeURIComponent(art), { waitUntil: 'commit' }); await p.waitForSelector('.artista-cab, .pagina-artista, [class*="artista"]', { timeout: 60000 }).catch(() => {}); await p.waitForTimeout(2000);
  R.artista = art; await axe('artista');
  await navegador.close(); srv.close();
  // presupuestos laxos
  const lim = [['vitales_lcp_ms_max', 'portada', 'lcp'], ['vitales_cls_milli_max', 'portada', 'cls_milli'], ['vitales_inp_ms_max', 'ficha', 'inp_ms'], ['vitales_cls_milli_max', 'ficha', 'cls_milli']];
  for (const [k, pant, m] of lim) { const max = pres(k); if (max != null && R[pant][m] > max) fallos.push(`${pant} ${m} ${R[pant][m]} > ${k} ${max}`); }
  const mp = pres('vitales_portadas_high_max'); if (mp != null && R.prioridad.portadas_high_distintas > mp) fallos.push(`portadas con fetchpriority alta ${R.prioridad.portadas_high_distintas} > ${mp}`);
  const txt = JSON.stringify(R, null, 1); if (SALIDA) fs.writeFileSync(SALIDA, txt); console.log(txt);
  if (fallos.length) { console.error('FALLOS vitales:\n - ' + fallos.join('\n - ')); process.exit(1); }
  console.log('vitales: dentro de los presupuestos laxos');
})();
