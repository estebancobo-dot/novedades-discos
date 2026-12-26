// N9.94 (F2): medida de FLUIDEZ de la web (destellos, imágenes recreadas, saltos de maqueta, portadas visibles tras un scroll rápido, LoAF).
// Sin vídeo ni dependencias nuevas: dentro de la página, un muestreo por fotograma (requestAnimationFrame) de lo que se ve + MutationObserver + PerformanceObserver.
// Las portadas externas (Deezer, etc.) se SUSTITUYEN por una imagen mínima servida con un retraso que modela la red (ancho de banda compartido y
// tamaño según el ancho y el formato de la dirección): así la medida es estable en CI y no depende de internet.
// Uso:  node tests/e2e/fluidez.cjs [carpeta_site=site] [--motor chromium|webkit] [--json salida.json] [--url https://…/] [--real] [--veces 3] [--sin-presupuesto]
//   --url   mide una web ya publicada en lugar de servir la carpeta (con --real: portadas reales, sin sustituir)
// Presupuestos: data/presupuesto_rendimiento.yaml (claves fluidez_*). Sale con código 1 si se supera alguno.
const playwright = require('playwright');
const { lanzarMotor, bajar } = require('./fluidez_imagenes.cjs');
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const RAIZ = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : path.join(__dirname, '../../site'));
// N9.328: --motor webkit mide con el motor de Safari (el del iPhone). Sin CDP: no hay CPU ×4 ni red 4G emulada; si WebKit no está instalado se salta con aviso (salida 0).
const MOTOR = opt('--motor', 'chromium'), CDP = MOTOR === 'chromium';
const URL_EXTERNA = opt('--url', null), REAL = !!opt('--real', false), VECES = +opt('--veces', 3), SALIDA = opt('--json', null);
// N9.102-4.2 (W2): hosts de imagen permitidos (data/presupuesto_rendimiento.yaml → imagen_hosts; «.» delante = todo el dominio)
const HOSTS_OK = (() => { const m = fs.readFileSync(path.join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8').match(/^imagen_hosts:\s*\[([^\]]*)\]/m); return m ? m[1].split(',').map(x => x.trim().toLowerCase()).filter(Boolean) : []; })();
const hostOk = u => { try { const h = new URL(u).hostname.toLowerCase(); return HOSTS_OK.some(x => x.startsWith('.') ? h.endsWith(x) : h === x); } catch (e) { return false; } };
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json', '.xml': 'application/xml' };
// perfil de red de las portadas (4G de Lighthouse): 9 Mbit/s y 100 ms de ida y vuelta
const BW = 9e6 / 8, RTT = 100;
// peso medido de una portada de Deezer (KB) según el ancho y el formato (docs/web.md, N9.91 §3.4)
const KB = { jpg: { 120: 8, 250: 24, 350: 39, 500: 68, 600: 90, 1000: 188 }, webp: { 120: 5, 250: 14, 350: 22, 500: 37, 600: 50, 1000: 100 },
  avif: { 250: 16, 400: 16, 800: 43 } };      // nuestras copias por año (N9.503): media de las 7.620 de 2025, medida el 22-dic
// PNG mínimo (8×8 gris, construido aquí con zlib): vale para «pintada» (naturalWidth > 0) sin cargar de verdad la imagen
const PNG = (() => {
  const trozo = (tipo, datos) => { const t = Buffer.concat([Buffer.from(tipo), datos]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(datos.length); c.writeUInt32BE(zlib.crc32(t) >>> 0); return Buffer.concat([l, t, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(8, 0); ihdr.writeUInt32BE(8, 4); ihdr[8] = 8; ihdr[9] = 0;
  const filas = Buffer.concat(Array.from({ length: 8 }, () => Buffer.concat([Buffer.from([0]), Buffer.alloc(8, 90)])));
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), trozo('IHDR', ihdr), trozo('IDAT', zlib.deflateSync(filas)), trozo('IEND', Buffer.alloc(0))]);
})();

// ---- servidor estático (con gzip, como GitHub Pages)
function servir() {
  const s = http.createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html';
    const f = path.join(RAIZ, p);
    if (!f.startsWith(RAIZ) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end(); return; }
    const h = { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600' };
    const buf = fs.readFileSync(f);
    if (/json|html|javascript|css/.test(h['content-type']) && /gzip/.test(req.headers['accept-encoding'] || '')) { h['content-encoding'] = 'gzip'; res.writeHead(200, h); res.end(zlib.gzipSync(buf)); }
    else { res.writeHead(200, h); res.end(buf); }
  });
  return new Promise(r => s.listen(0, () => r(s)));
}

// ---- lo que se instala en la página antes de que corra nada
function INSTRUMENTO() {
  const F = window.__f = { frames: [], rec: 0, loafMax: 0, loaf: [], cls: 0, lcp: 0, fcp: 0, evMax: 0, ficha: null, recK: [], t0: performance.now() };
  F.reset = () => { F.recK = []; F.frames.length = 0; F.rec = 0; F.loafMax = 0; F.loaf.length = 0; F.ficha = null; F.t0 = performance.now(); };
  const VISTAS = new Map();   // clave → último <img> visto: solo es «recreada» si el anterior ya no está en el documento (un disco en dos secciones a la vez son dos imágenes vivas, no una recreada)
  const clave = im => { const c = im.closest('[data-id]'); return c ? c.dataset.id + '|' + (im.getAttribute('src') || '') : null; };
  const nuevas = ns => { for (const n of ns) { if (n.nodeType !== 1) continue; for (const im of (n.tagName === 'IMG' ? [n] : n.querySelectorAll('img'))) {
    if (im.__v) continue; im.__v = 1; const k = clave(im); if (!k) continue; const ant = VISTAS.get(k); if (ant && !ant.isConnected) { F.rec++; (F.recK ||= []).push(k.slice(0, 70)); } VISTAS.set(k, im); } } };
  new MutationObserver(ms => { for (const m of ms) nuevas(m.addedNodes); }).observe(document, { childList: true, subtree: true });
  // diagnóstico del CLS: qué elementos cambian de alto después de pintarse (se imprime solo si hay saltos)
  F.altos = []; const ALT = new Map(); let nobs = 0;
  const RO = new ResizeObserver(es => { for (const e of es) { const h = Math.round(e.contentRect.height), ant = ALT.get(e.target); ALT.set(e.target, h); if (ant != null && Math.abs(h - ant) >= 2 && F.altos.length < 40) F.altos.push({ t: Math.round(performance.now()), el: (e.target.nodeName + '.' + String(e.target.className).slice(0, 40) + '#' + e.target.id).slice(0, 70), de: ant, a: h }); } });
  const VISTOS = new WeakSet(); const tarjetasObs = () => { for (const e of document.querySelectorAll('.rejilla > .tarjeta:nth-child(-n+4), .rejilla > .tarjeta:nth-child(-n+4) .t-img, .rejilla > .tarjeta:nth-child(-n+4) .t-texto, .rejilla > .tarjeta:nth-child(-n+4) .t-texto > *')) if (!VISTOS.has(e)) { VISTOS.add(e); RO.observe(e); } };
  new MutationObserver(() => tarjetasObs()).observe(document, { childList: true, subtree: true });
  new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) { if (n.nodeType !== 1 || nobs > 600) continue; nobs++; RO.observe(n); for (const c of n.children || []) { if (nobs > 600) break; nobs++; RO.observe(c); } } }).observe(document, { childList: true, subtree: true });
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') F.fcp = e.startTime; }).observe({ type: 'paint', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) F.lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { F.cls += e.value; (F.shifts ||= []).push({ v: +e.value.toFixed(4), t: Math.round(e.startTime), n: (e.sources || []).slice(0, 3).map(x => (x.node ? (x.node.nodeName + '.' + (x.node.className || '') + '#' + (x.node.id || '')).slice(0, 60) : '?') + ' ' + JSON.stringify([x.previousRect && Math.round(x.previousRect.y), x.currentRect && Math.round(x.currentRect.y), x.currentRect && Math.round(x.currentRect.height)])) }); } }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) { F.loaf.push(Math.round(e.duration)); F.loafMax = Math.max(F.loafMax, e.duration); } }).observe({ type: 'long-animation-frame', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.interactionId) F.evMax = Math.max(F.evMax, e.duration); }).observe({ type: 'event', durationThreshold: 16, buffered: true }); } catch (e) {}
  // cobertura de portadas: de las tarjetas con portada que se ven, cuántas están pintadas; rotas = imagen que falló (el icono de «imagen rota»)
  // la web, con todas las fotos a la vista ya puestas, adelanta las de más abajo (N9.635: les quita el «lazy»). Desde ese momento no retrasan nada de lo que se ve: no son de la primera pantalla
  { const pro = HTMLImageElement.prototype, l = Object.getOwnPropertyDescriptor(pro, 'loading'); Object.defineProperty(pro, 'loading', { ...l, set(v) { F.reserva ??= Date.now(); l.set.call(this, v); } }); }
  F.cobertura = () => {
    const vh = innerHeight; let vis = 0, pint = 0, rotas = 0, n = 0, top0 = null;
    for (const c of document.querySelectorAll('#contenido .tarjeta')) {
      n++; const r = c.getBoundingClientRect(); if (top0 === null) top0 = Math.round(r.top + scrollY);
      if (r.bottom < 0 || r.top > vh || r.height < 20 || r.left >= innerWidth || r.right <= 0) continue;       // (las secciones fuera de pantalla con content-visibility no tienen caja)
      const im = c.querySelector('.portada img'); if (!im && !c.hasAttribute('data-portada')) continue;
      vis++; if (im && im.complete && im.naturalWidth > 0) pint++; else if (im && im.complete && im.getAttribute('src')) rotas++;
    }
    return { n, vis, pint, rotas, top0, y: Math.round(scrollY) };
  };
  const tick = () => {
    const c = F.cobertura(), u = F.frames[F.frames.length - 1], t = Math.round(performance.now() - F.t0);
    if (!u || u.n !== c.n || u.vis !== c.vis || u.pint !== c.pint || u.rotas !== c.rotas || u.top0 !== c.top0 || u.y !== c.y) F.frames.push({ t, ...c });
    const fp = document.querySelector('#ficha[open] .f-portada img');
    if (fp && F.ficha && F.ficha.pintada == null && fp.complete && fp.naturalWidth > 0) F.ficha.pintada = t;
    if (fp && F.ficha && F.ficha.vacios != null && !(fp.complete && fp.naturalWidth > 0)) F.ficha.vacios++;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

// N9.113: al cerrar la ficha la lista no se mueve (salto de scroll entre fotogramas) ni se rehace (nº de tarjetas que baja)
const saltoY = fr => fr.reduce((m, f, i) => i ? Math.max(m, Math.abs(f.y - fr[i - 1].y)) : m, 0);
const repintados = fr => fr.reduce((c, f, i) => i && fr[i - 1].n > 0 && f.n < fr[i - 1].n ? c + 1 : c, 0);
const mediana = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
// destellos A→B→A: caída de ≥ 3 portadas pintadas a la vista SIN scroll (y sin que cambie el nº de tarjetas visibles a menos) seguida de su recuperación
function analizar(frames) {
  let destellos = 0, rotas = 0, saltoMax = 0, pasos = 0, prev = null;
  for (let i = 0; i < frames.length; i++) {
    const f = frames[i]; rotas = Math.max(rotas, f.rotas);
    if (prev) {
      if (f.y === prev.y && prev.pint >= 3 && f.pint <= prev.pint - 3) { if (frames.slice(i + 1).some(g => g.y === f.y && g.pint >= prev.pint)) destellos++; }
      if (f.y === prev.y && f.top0 != null && prev.top0 != null && f.n > 0 && prev.n > 0) saltoMax = Math.max(saltoMax, Math.abs(f.top0 - prev.top0));
      if (f.n !== prev.n && prev.n > 0) pasos++;
    }
    prev = f;
  }
  return { destellos, rotas, saltoMax, pasos };
}

(async () => {
  const srv = URL_EXTERNA ? null : await servir();
  const BASE = URL_EXTERNA ? URL_EXTERNA.replace(/\/?$/, '/') : `http://localhost:${srv.address().port}/`;
  const lanzado = await lanzarMotor(playwright, MOTOR);
  if (!lanzado.b) { console.log(lanzado.aviso); if (srv) srv.close(); return process.exit(0); }
  const b = lanzado.b;
  const R = { base: BASE, real: REAL, motor: MOTOR, escenarios: {} };
  // F1: la previa escrita en index.html (y su precarga) solo puede llevar direcciones que un navegador entiende; vale para la carpeta y para la web publicada
  { const html = await (URL_EXTERNA ? fetch(BASE).then(r => r.text()) : fs.promises.readFile(path.join(RAIZ, 'index.html'), 'utf8'));
    const previa = (html.match(/<!-- previa:inicio -->[\s\S]*?<!-- previa:fin -->/) || [''])[0] + (html.match(/<!-- precarga:inicio -->[\s\S]*?<!-- precarga:fin -->/) || [''])[0];
    const urls = [...previa.matchAll(/\b(?:src|href)="([^"]*)"/g)].map(m => m[1]).concat([...previa.matchAll(/\b(?:srcset|imagesrcset)="([^"]*)"/g)].flatMap(m => m[1].split(',').map(x => x.trim().split(/\s+/)[0])));
    R.previa_urls = urls.length; R.previa_urls_invalidas = urls.filter(u => !/^(https?:\/\/|img\/|\.\/|\/)/.test(u)).length; }

  async function abrir(red4g) {
    const ctx = await b.newContext({ viewport: { width: 412, height: 780 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block' });
    const cov = { n: 0, kb: 0, lista: [], hostsMalos: new Set(), imgMaxKb: 0, imgMax: '' }, pipe = { libre: 0 };
    // con un desvío (`route`) Playwright apaga la memoria del navegador, y Chrome 161 vuelve a pedir cada foto que ya tiene: aquí se le devuelve al momento y sin contarla, como
    // haría esa memoria. Cada página que se abre empieza de cero. Que una foto no se baje dos veces de verdad lo mira N9.494 (web.mjs), con la memoria encendida
    const tengo = new Set(); ctx.on('request', rq => { if (rq.isNavigationRequest()) tengo.clear(); });
    const pesada = (kb, u) => { if (kb > cov.imgMaxKb) { cov.imgMaxKb = kb; cov.imgMax = u.slice(-60); } };
    if (!REAL) await ctx.route(u => !/^https?:\/\/(localhost|127\.0\.0\.1)/.test(u.href) && !URL_EXTERNA?.startsWith(u.origin), async r => {
      const rq = r.request();
      if (rq.resourceType() !== 'image') return r.abort().catch(() => {});
      if (tengo.has(rq.url())) return r.fulfill({ status: 200, contentType: 'image/png', body: PNG, headers: { 'access-control-allow-origin': '*' } }).catch(() => {});
      const u = rq.url(), ext = (u.match(/\.(webp|avif)/) || [])[1] || 'jpg', w = +((u.match(/\/(\d+)x\1/) || u.match(/front-(\d+)/) || u.match(/-(\d+)\.avif/) || [])[1]) || 250;
      const kb = (KB[ext][w] || KB[ext][250]); cov.n++; cov.kb += kb; cov.lista.push({ t: Date.now(), kb }); pesada(kb, u); if (!URL_EXTERNA && !hostOk(u)) cov.hostsMalos.add(new URL(u).hostname);
      const ahora = Date.now(), fin = Math.max(ahora + RTT, pipe.libre) + kb * 1024 / BW * 1000; pipe.libre = fin;
      await new Promise(x => setTimeout(x, fin - ahora));
      await r.fulfill({ status: 200, contentType: 'image/png', body: PNG, headers: { 'access-control-allow-origin': '*' } }).then(() => tengo.add(u)).catch(() => {});
    });
    else ctx.on('request', rq => { if (rq.resourceType() === 'image' && !rq.url().startsWith(BASE)) { cov.n++; } });
    ctx.on('response', async r => { try { if (r.request().resourceType() !== 'image' || !r.url().startsWith(BASE)) return; const n = +(r.headers()['content-length'] || 0) / 1024 || (await r.body()).length / 1024; pesada(Math.round(n), r.url()); } catch (e) {} });       // imágenes propias (img/…): su tamaño real
    await ctx.addInitScript(INSTRUMENTO);
    
    const p = await ctx.newPage(), c = CDP ? await ctx.newCDPSession(p) : null;
    if (CDP) await c.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    if (CDP && red4g) await c.send('Network.emulateNetworkConditions', { offline: false, downloadThroughput: BW, uploadThroughput: BW / 3, latency: 170 });
    return { ctx, p, c, cov };
  }
  // (la pantalla está entera: ya sale «Ver más». Cuántas tarjetas hay depende del día de la semana y de que cada fila lleva tres: con pocas, la prueba se quedaba esperando)
  const listo = (p, n = 6) => p.waitForFunction(m => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#mas') && document.querySelectorAll('#contenido .tarjeta').length >= m, n, { timeout: 90000 });
  const recoger = async p => { const f = await p.evaluate(() => ({ frames: __f.frames.slice(), rec: __f.rec, recK: __f.recK, loafMax: __f.loafMax, cls: __f.cls, shifts: __f.shifts || [], altos: __f.altos || [], lcp: __f.lcp, fcp: __f.fcp, ev: __f.evMax, ficha: __f.ficha })); return { ...f, ...analizar(f.frames) }; };

  const corridas = { carga_fria: [], recarga: [], navegacion: [], scroll_rapido: [], scroll_normal: [], nodos: [], buscador: [] };
  for (let k = 0; k < VECES; k++) {
    // 1. carga en frío (4G) y 2. recarga
    { const { ctx, p, cov } = await abrir(true); const t0 = Date.now();
      await p.goto(BASE, { waitUntil: 'commit' }); await listo(p); const ms = Date.now() - t0;
      // N9.102-4.1: KB que han bajado hasta ver las primeras tarjetas (documento + recursos de la web; las portadas simuladas, por su peso medido según ancho y formato)
      const redKb = await p.evaluate(() => { let b = performance.getEntriesByType('navigation')[0]?.transferSize || 0; for (const e of performance.getEntriesByType('resource')) if (e.initiatorType !== 'img') b += e.transferSize || 0; return Math.round(b / 1024); });
      const reserva = await p.evaluate(() => __f.reserva ?? Infinity), suyas = REAL ? null : cov.lista.filter(x => x.t < reserva), kbSuyas = suyas ? suyas.reduce((a, x) => a + x.kb, 0) : cov.kb;
      const primera = { red_kb: redKb, portadas_kb: kbSuyas, total_kb: redKb + kbSuyas, fotos: suyas ? suyas.length : cov.n, adelantadas: suyas ? cov.n - suyas.length : 0 };      // (las que se piden después, para que estén al bajar o al cambiar de pestaña, no cuentan: N9.635)
      await p.waitForTimeout(900);
      const r = await recoger(p); corridas.carga_fria.push({ ...r, listo_ms: ms, portadas: cov.n, portadas_kb: cov.kb, primera, hostsMalos: [...cov.hostsMalos], imgMaxKb: cov.imgMaxKb, imgMax: cov.imgMax });
      cov.n = 0; cov.kb = 0; const t1 = Date.now();
      await p.reload({ waitUntil: 'commit' }); await listo(p); const ms2 = Date.now() - t1; await p.waitForTimeout(900);
      const r2 = await recoger(p); corridas.recarga.push({ ...r2, listo_ms: ms2, portadas: cov.n, portadas_kb: cov.kb });
      await ctx.close(); }
    // 3. navegación: lista → ficha → cerrar; lista → artista → atrás
    { const { ctx, p, cov } = await abrir(false); await p.goto(BASE); await listo(p); await p.waitForTimeout(1200);
      const id = await p.evaluate(() => document.querySelector('#contenido .tarjeta[data-portada]')?.dataset.id || document.querySelector('#contenido .tarjeta').dataset.id);
      await p.evaluate(() => { __f.reset(); __f.ficha = { pintada: null, vacios: 0, t: performance.now() - __f.t0 }; });
      await p.evaluate(i => document.querySelector(`#contenido .tarjeta[data-id="${i}"]`).click(), id);
      await p.waitForSelector('#ficha[open] .f-cuerpo', { timeout: 30000 }); await p.waitForTimeout(1500);
      const fich = await p.evaluate(() => __f.ficha); const ant = await recoger(p);
      await p.evaluate(() => { __f.reset(); }); await p.click('#ficha .f-cerrar'); await p.waitForFunction(() => !document.querySelector('#ficha[open]')); await p.waitForTimeout(1200);
      const atras = await recoger(p);
      await p.evaluate(() => { __f.reset(); });
      const nom = await p.evaluate(i => POR_ID[i].artista, id);
      await p.evaluate(n => irArtista(n), nom); await p.waitForSelector('.artista-cab', { timeout: 30000 }); await p.waitForTimeout(1200);
      const alArt = await recoger(p); await p.evaluate(() => { __f.reset(); });
      await p.evaluate(() => history.back()); await listo(p); await p.waitForTimeout(1500);
      const vuelta = await recoger(p);
      corridas.navegacion.push({ ficha_portada_pintada_ms: fich && fich.pintada != null ? Math.round(fich.pintada - fich.t) : 99999, ficha_fotogramas_vacios: fich ? fich.vacios : 0,
        ficha_recreadas: ant.rec, cerrar_recreadas: atras.rec, cerrar_salto_y_px: saltoY(atras.frames), cerrar_repintados: repintados(atras.frames), cerrar_destellos: atras.destellos, cerrar_loaf_ms: Math.round(atras.loafMax), artista_loaf_ms: Math.round(alArt.loafMax),
        volver_recreadas: vuelta.rec, _k: [atras.recK, vuelta.recK], volver_destellos: vuelta.destellos, volver_loaf_ms: Math.round(vuelta.loafMax), volver_rotas: vuelta.rotas, evento_max_ms: Math.round(Math.max(ant.ev, atras.ev, alArt.ev, vuelta.ev)) });
      await ctx.close(); }
    // 4. scroll rápido: 8 deslizamientos de 1.000 px en 0,9 s desde arriba
    { const { ctx, p, cov } = await abrir(false); await p.goto(BASE); await listo(p); await p.waitForTimeout(2500);
      await p.evaluate(() => { scrollTo(0, 0); __f.reset(); }); await p.waitForTimeout(400); cov.n = 0; cov.kb = 0;
      await p.mouse.move(200, 400); for (let i = 0; i < 8; i++) { await bajar(p, MOTOR, 1000); await p.waitForTimeout(110); }
      const cob = {}; const t0 = Date.now();
      for (const ms of [250, 1000, 3000]) { await p.waitForTimeout(Math.max(0, ms - (Date.now() - t0))); const c = await p.evaluate(() => __f.cobertura()); cob[ms] = c.vis ? Math.round(100 * c.pint / c.vis) : 100; cob['vis' + ms] = c.vis; }
      const r = await recoger(p);
      corridas.scroll_rapido.push({ pintadas_250ms_pct: cob[250], pintadas_1s_pct: cob[1000], pintadas_3s_pct: cob[3000], visibles: cob.vis250, portadas: cov.n, portadas_kb: cov.kb, loaf_ms: Math.round(r.loafMax) });
      await ctx.close(); }
    // 5. N9.91: desplazamiento a ritmo NORMAL (1.200 px/s durante 3,3 s, como un dedo que lee). Lo que se ve es la fracción del tiempo con portadas a la vista aún sin pintar
    //    (con el cargador de 40 % y 150 ms de N9.94 salía 15–31 %; con el «lazy» nativo y con el actual, 0) y el tiempo máximo que una portada visible espera.
    { const { ctx, p, c, cov } = await abrir(false); await p.goto(BASE); await listo(p); await p.waitForTimeout(2500);
      await p.evaluate(() => { scrollTo(0, 0); }); await p.waitForTimeout(500); await p.evaluate(() => __f.reset());
      const ini = Date.now(); let ult = ini; while (Date.now() - ini < 3300) { await new Promise(r => setTimeout(r, 16)); const a = Date.now(), dt = (a - ult) / 1000; ult = a; if (c) await c.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 200, y: 400, deltaX: 0, deltaY: 1200 * dt }); else await bajar(p, MOTOR, 1200 * dt); }
      await p.waitForTimeout(1500);
      const r = await recoger(p); let sinT = 0, visT = 0, racha = 0, rachaMax = 0;
      for (let i = 0; i < r.frames.length - 1; i++) { const f = r.frames[i], dt = r.frames[i + 1].t - f.t; sinT += (f.vis - f.pint) * dt; visT += f.vis * dt; if (f.vis > f.pint) { racha += dt; rachaMax = Math.max(rachaMax, racha); } else racha = 0; }
      corridas.scroll_normal.push({ sin_pintar_pct: visT ? Math.round(100 * sinT / visT) : 0, espera_max_ms: Math.round(rachaMax), en_blanco: Math.max(...r.frames.map(f => f.n === 0 ? 1 : 0)) });
      await ctx.close(); }
    // 6. N9.102-4.1: nodos del documento tras 3 desplazamientos de una pantalla, y la mayor imagen y los hosts de imagen de todo el recorrido
    { const { ctx, p, cov } = await abrir(false); await p.goto(BASE); await listo(p); await p.waitForTimeout(1500);
      const ini = await p.evaluate(() => document.getElementsByTagName('*').length);
      for (let i = 0; i < 3; i++) { await p.evaluate(() => scrollBy(0, innerHeight)); await p.waitForTimeout(900); }
      const nodos = await p.evaluate(() => ({ doc: document.getElementsByTagName('*').length, contenido: document.querySelectorAll('#contenido *').length, tarjetas: document.querySelectorAll('#contenido .tarjeta').length }));
      corridas.nodos.push({ ini, ...nodos, hostsMalos: [...cov.hostsMalos], imgMaxKb: cov.imgMaxKb, imgMax: cov.imgMax });
      await ctx.close(); }
    // 7. N9.102-4.1: el buscador con un caso CON resultados. Con el índice ya cargado (como la segunda búsqueda de una visita) se mide desde que se escribe hasta ver sugerencias
    //    y desde Intro hasta ver las tarjetas del resultado; la primera búsqueda (que baja los años enteros) se mide aparte como «fría».
    { const { ctx, p } = await abrir(false); await p.goto(BASE); await listo(p); await p.waitForTimeout(1200);
      const q = await p.evaluate(() => { const c = {}; for (const d of DATOS.discos) c[d.artista] = (c[d.artista] || 0) + 1; return Object.entries(c).filter(([a]) => a.length >= 5 && !/\d/.test(a)).sort((a, b) => b[1] - a[1])[0][0]; });
      const medir = async texto => p.evaluate(async v => {
        const caja = document.querySelector('#q'), t0 = performance.now(); document.querySelector('.cab').classList.add('buscando'); caja.focus(); caja.value = v; caja.dispatchEvent(new Event('input', { bubbles: true }));
        let sug = null; while (performance.now() - t0 < 30000) { await new Promise(r => requestAnimationFrame(r)); if (document.querySelectorAll('#sugerencias li').length) { sug = performance.now() - t0; break; } }
        const t1 = performance.now(); caja.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
        let res = null; while (performance.now() - t1 < 30000) { await new Promise(r => requestAnimationFrame(r)); if (document.querySelectorAll('#contenido .tarjeta, #contenido .discografia li').length && document.querySelector('#contenido .a-nombre, #contenido [data-seccion=resultados]')) { res = performance.now() - t1; break; } }
        return { sugerencias_ms: sug === null ? 99999 : Math.round(sug), resultado_ms: res === null ? 99999 : Math.round(res), n: document.querySelectorAll('#contenido .tarjeta').length };
      }, texto);
      const fria = await medir(q);                   // la primera búsqueda: baja el índice completo
      await p.evaluate(() => { document.querySelector('#q').value = ''; irSeccion('novedades'); }); await p.waitForTimeout(1500);
      const caliente = await medir(q);
      corridas.buscador.push({ q, fria, caliente });
      await ctx.close(); }
  }
  // resumen: mediana en lo que depende del reloj; el peor caso en los contadores
  const M = (xs, c) => mediana(xs.map(x => x[c])), X = (xs, c) => Math.max(...xs.map(x => x[c])), N = (xs, c) => Math.min(...xs.map(x => x[c]));
  const cf = corridas.carga_fria, rc = corridas.recarga, nv = corridas.navegacion, sc = corridas.scroll_rapido;
  const E = R.escenarios;
  for (const [nombre, xs] of [['carga_fria', cf], ['recarga', rc]]) E[nombre] = { lcp_ms: Math.round(M(xs, 'lcp')), listo_ms: M(xs, 'listo_ms'), cls_milli: Math.round(1000 * M(xs, 'cls')), loaf_max_ms: Math.round(M(xs, 'loafMax')),
    rotas_visibles: X(xs, 'rotas'), destellos: X(xs, 'destellos'), salto_primera_tarjeta_px: X(xs, 'saltoMax'), pasos_de_pintado: X(xs, 'pasos'), imagenes_recreadas: X(xs, 'rec'), portadas_pedidas: M(xs, 'portadas'), portadas_kb: M(xs, 'portadas_kb') };
  for (const [nombre, xs] of [['carga_fria', cf], ['recarga', rc]]) if (xs[0] && xs[0].shifts && xs[0].shifts.length) console.error('CLS ' + nombre + ': ' + JSON.stringify(xs[0].shifts) + ' ALTOS ' + JSON.stringify(xs[0].altos));
  E.navegacion = { ficha_portada_pintada_ms: M(nv, 'ficha_portada_pintada_ms'), ficha_fotogramas_vacios: X(nv, 'ficha_fotogramas_vacios'), ficha_recreadas: X(nv, 'ficha_recreadas'),
    cerrar_recreadas: X(nv, 'cerrar_recreadas'), cerrar_destellos: X(nv, 'cerrar_destellos'), cerrar_salto_y_px: X(nv, 'cerrar_salto_y_px'), cerrar_repintados: X(nv, 'cerrar_repintados'), cerrar_loaf_ms: M(nv, 'cerrar_loaf_ms'), artista_loaf_ms: M(nv, 'artista_loaf_ms'),
    volver_recreadas: X(nv, 'volver_recreadas'), volver_destellos: X(nv, 'volver_destellos'), volver_loaf_ms: M(nv, 'volver_loaf_ms'), volver_rotas: X(nv, 'volver_rotas'), evento_max_ms: M(nv, 'evento_max_ms') };
  E.scroll_rapido = { pintadas_250ms_pct: N(sc, 'pintadas_250ms_pct'), pintadas_1s_pct: N(sc, 'pintadas_1s_pct'), pintadas_3s_pct: N(sc, 'pintadas_3s_pct'), visibles: M(sc, 'visibles'),
    portadas_pedidas: M(sc, 'portadas'), portadas_kb: M(sc, 'portadas_kb'), loaf_ms: M(sc, 'loaf_ms') };
  E.scroll_normal = { sin_pintar_pct: X(corridas.scroll_normal, 'sin_pintar_pct'), espera_max_ms: X(corridas.scroll_normal, 'espera_max_ms'), en_blanco: X(corridas.scroll_normal, 'en_blanco') };
  E.primera_pantalla = { kb: M(cf.map(x => x.primera), 'total_kb'), red_kb: M(cf.map(x => x.primera), 'red_kb'), portadas_kb: M(cf.map(x => x.primera), 'portadas_kb'), fotos: M(cf.map(x => x.primera), 'fotos'), adelantadas: M(cf.map(x => x.primera), 'adelantadas') };
  E.dom = { nodos_documento_inicial: M(corridas.nodos, 'ini'), nodos_documento_tras_3_scrolls: X(corridas.nodos, 'doc'), nodos_contenido_tras_3_scrolls: X(corridas.nodos, 'contenido'), tarjetas_tras_3_scrolls: X(corridas.nodos, 'tarjetas') };
  const malos = [...new Set([...cf, ...corridas.nodos].flatMap(x => x.hostsMalos))];
  const pes = [...cf, ...corridas.nodos].sort((a, b) => b.imgMaxKb - a.imgMaxKb)[0];
  E.imagenes = { mayor_kb: pes.imgMaxKb, mayor: pes.imgMax, hosts_no_permitidos: malos };
  E.buscador = { consulta: corridas.buscador[0]?.q, sugerencias_caliente_ms: mediana(corridas.buscador.map(x => x.caliente.sugerencias_ms)), resultado_caliente_ms: mediana(corridas.buscador.map(x => x.caliente.resultado_ms)),
    tarjetas: Math.min(...corridas.buscador.map(x => x.caliente.n)), sugerencias_fria_ms: mediana(corridas.buscador.map(x => x.fria.sugerencias_ms)), resultado_fria_ms: mediana(corridas.buscador.map(x => x.fria.resultado_ms)) };
  R.crudo = corridas;
  await b.close(); if (srv) srv.close();

  // ---- presupuesto
  const pres = Object.fromEntries(fs.readFileSync(path.join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8').split('\n').map(l => l.match(/^(fluidez_\w+):\s*(\d+)/)).filter(Boolean).map(m => [m[1], +m[2]]));
  const T = [ // [clave, valor medido, 'max'|'min', descripción]
    ['fluidez_rotas_max', Math.max(E.carga_fria.rotas_visibles, E.recarga.rotas_visibles, E.navegacion.volver_rotas), 'max', 'portadas rotas a la vista (icono de imagen rota)'],
    ['fluidez_destellos_max', Math.max(E.carga_fria.destellos, E.recarga.destellos, E.navegacion.cerrar_destellos, E.navegacion.volver_destellos), 'max', 'destellos A→B→A'],
    ['fluidez_recreadas_nav_max', Math.max(E.navegacion.cerrar_recreadas, E.navegacion.volver_recreadas, E.navegacion.ficha_recreadas), 'max', 'imágenes recreadas al abrir/cerrar la ficha y al volver de un artista'],
    ['fluidez_cerrar_salto_px_max', E.navegacion.cerrar_salto_y_px, 'max', 'cerrar la ficha: salto del scroll de la lista entre fotogramas (px)'],
    ['fluidez_cerrar_repintados_max', E.navegacion.cerrar_repintados, 'max', 'cerrar la ficha: veces que la lista se rehace con menos tarjetas'],
    ['fluidez_recreadas_carga_max', Math.max(E.carga_fria.imagenes_recreadas, E.recarga.imagenes_recreadas), 'max', 'imágenes recreadas en la carga (un disco en dos secciones a la vez no cuenta: solo la imagen que sustituye a otra ya quitada)'],
    ['fluidez_previa_invalida_max', R.previa_urls_invalidas, 'max', 'direcciones de imagen no válidas en la previa de index.html (dz:, caa:…)'],
    ['fluidez_salto_px_max', Math.max(E.carga_fria.salto_primera_tarjeta_px, E.recarga.salto_primera_tarjeta_px), 'max', 'salto de la primera tarjeta (px)'],
    ['fluidez_cls_milli_max', Math.max(E.carga_fria.cls_milli, E.recarga.cls_milli), 'max', 'CLS ×1000'],
    ['fluidez_lcp_ms_max', E.carga_fria.lcp_ms, 'max', 'LCP en frío, 4G, CPU ×4 (ms)'],
    ['fluidez_pasos_pintado_max', Math.max(E.carga_fria.pasos_de_pintado, E.recarga.pasos_de_pintado), 'max', 'pasos de pintado hasta el listado real'],
    ['fluidez_scroll_250_pct_min', E.scroll_rapido.pintadas_250ms_pct, 'min', '% de portadas visibles pintadas a 250 ms del scroll rápido'],
    ['fluidez_scroll_1s_pct_min', E.scroll_rapido.pintadas_1s_pct, 'min', '% de portadas visibles pintadas a 1 s'],
    ['fluidez_scroll_3s_pct_min', E.scroll_rapido.pintadas_3s_pct, 'min', '% de portadas visibles pintadas a 3 s'],
    ['fluidez_scroll_fotos_max', E.scroll_rapido.portadas_pedidas, 'max', 'portadas pedidas en el scroll rápido'],
    ['fluidez_scroll_normal_sin_pintar_pct_max', E.scroll_normal.sin_pintar_pct, 'max', '% del tiempo con portadas a la vista sin pintar al desplazarse a ritmo normal'],
    ['fluidez_scroll_normal_espera_ms_max', E.scroll_normal.espera_max_ms, 'max', 'tiempo máximo seguido con alguna portada visible sin pintar al desplazarse a ritmo normal (ms)'],
    ['fluidez_en_blanco_max', E.scroll_normal.en_blanco, 'max', 'fotogramas con la lista vacía (en blanco) al desplazarse'],
    ['fluidez_loaf_ms_max', Math.max(E.navegacion.cerrar_loaf_ms, E.navegacion.volver_loaf_ms, E.navegacion.artista_loaf_ms), 'max', 'LoAF máximo por acción (ms)'],
    ['fluidez_ficha_portada_ms_max', E.navegacion.ficha_portada_pintada_ms, 'max', 'ficha: portada pintada tras el toque (ms)'],
    ['fluidez_evento_ms_max', E.navegacion.evento_max_ms, 'max', 'clic más lento (Event Timing, ms)'],
    ['fluidez_primera_pantalla_propio_kb_max', E.primera_pantalla.red_kb, 'max', 'KB de datos, código y estilos hasta la primera pantalla'],
    ['fluidez_primera_pantalla_fotos_max', E.primera_pantalla.fotos, 'max', 'portadas pedidas hasta la primera pantalla'],
    ['fluidez_nodos_3_scrolls_max', E.dom.nodos_documento_tras_3_scrolls, 'max', 'elementos del documento tras 3 desplazamientos'],
    ['fluidez_imagen_kb_max', E.imagenes.mayor_kb, 'max', 'la imagen más pesada del recorrido (KB)'],
    ['fluidez_hosts_imagen_max', E.imagenes.hosts_no_permitidos.length, 'max', 'hosts de imagen fuera de la lista cerrada (imagen_hosts)'],
    ['fluidez_buscador_ms_max', Math.max(E.buscador.sugerencias_caliente_ms, E.buscador.resultado_caliente_ms), 'max', 'buscador con resultados: de escribir a ver sugerencias y de Intro a ver el resultado (índice ya cargado, ms)'],
    ['fluidez_buscador_resultados_min', E.buscador.tarjetas, 'min', 'tarjetas que devuelve la búsqueda de un artista que existe'],
  ];
  // En el motor del iPhone se enseñan, pero no se juzgan, los milisegundos (esa máquina no los da estables: el clic más lento, de 352 a 472) ni lo pedido «hasta la primera pantalla»
  // (su aviso de «pintado principal» llega más tarde que lo que se ve y cuenta fotos de después; pide las mismas que Chrome). Con ellos el paso salía en rojo siempre y tapaba un fallo real
  const seJuzga = k => CDP || !/_ms_max$|^fluidez_primera_pantalla_/.test(k);
  R.presupuesto = T.map(([k, v, tipo, txt]) => { const tope = seJuzga(k) ? pres[k] ?? null : null;
    return { clave: k, medido: v, tope, tipo, texto: txt, ok: tope == null ? null : tipo === 'max' ? v <= tope : v >= tope }; });
  if (!CDP) console.log('AVISO motor ' + MOTOR + ': sin CPU ×4 ni red 4G emulada (solo Chromium las tiene). Los tiempos y lo pedido hasta la primera pantalla se enseñan sin tope; el resto se juzga igual.');
  const txt = JSON.stringify({ ...R, crudo: undefined }, null, 1); if (SALIDA) fs.writeFileSync(SALIDA, JSON.stringify(R, null, 1));
  console.log(txt);
  const fallos = R.presupuesto.filter(x => x.ok === false);
  for (const f of fallos) console.log(`FALLA ${f.clave}: ${f.texto} = ${f.medido} (tope ${f.tipo === 'max' ? '≤' : '≥'} ${f.tope})`);
  if (!args.includes('--sin-presupuesto') && fallos.length) process.exit(1);
})().catch(e => { console.error(e); process.exit(2); });
