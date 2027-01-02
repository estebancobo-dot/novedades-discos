// Mide con la MISMA vara la web actual y los dos motores de prueba: dedo de verdad (el navegador desliza solo), procesador 4 veces más lento, 20 Mbit/s.
// Uso: node web2/prototipo/medir.cjs <actual|nativo|tanstack> DATOS FOTOS [vueltas]     DATOS: carpeta site/data · FOTOS: carpeta con portadas de verdad (<id>-400.avif, <id>-800.avif)
const { chromium } = require('playwright'), http = require('http'), http2 = require('http2'), net = require('net'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const RAIZ = path.join(__dirname, '../..'), [motor, DATOS, FOTOS, vueltas = 1, familia = 'country'] = process.argv.slice(2), SALIDA = process.env.SALIDA;
const { certificado, png, peso } = require(path.join(RAIZ, 'tests/e2e/fotos_locales.cjs')), espera = ms => new Promise(r => setTimeout(r, ms));
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.png': 'image/png' };
const todos = JSON.parse(fs.readFileSync(path.join(DATOS, 'discos.json'))).discos, hoy = '2026-12-27';
const lista = f => todos.filter(d => (f === 'todas' || d.familias.includes(f)) && d.fecha <= hoy).sort((a, b) => b.fecha.slice(0, 7).localeCompare(a.fecha.slice(0, 7)) || b.fama - a.fama).map(d => ({ id: d.id, t: d.titulo, a: d.artista, f: d.fecha, p: d.portada }));
const gz = new Map();
const web = http.createServer((q, r) => { const u = new URL(q.url, 'http://x'), p = decodeURIComponent(u.pathname); let b, e = path.extname(p) || '.html';
  try { if (p === '/lista.json') { b = Buffer.from(JSON.stringify(lista(u.searchParams.get('f')))); e = '.json'; }
    else { let f = p.startsWith('/data/') ? path.join(DATOS, p.slice(6)) : p.startsWith('/web2/') ? path.join(RAIZ, p) : path.join(RAIZ, 'site', p); if (f.endsWith('/')) f += 'index.html'; b = fs.readFileSync(f); } } catch { r.writeHead(404); return r.end(); }
  if (!gz.has(q.url)) gz.set(q.url, zlib.gzipSync(b)); r.writeHead(200, { 'content-type': TIPOS[e] || 'application/octet-stream', 'content-encoding': 'gzip', 'cache-control': 'max-age=600' }); r.end(gz.get(q.url)); });
const avif = [...new Set(fs.readdirSync(FOTOS).map(f => f.replace(/-\d+\.avif$/, '')))].filter(i => [400, 800].every(l => fs.existsSync(path.join(FOTOS, `${i}-${l}.avif`))));
const suma = s => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
(async () => {
  const fotos = http2.createSecureServer({ ...certificado(), allowHTTP1: true }, async (q, r) => { const u = q.url, m = u.match(/\/([\w-]+)-(400|800)\.avif$/), dz = u.match(/\/([0-9a-f]{32})\/(\d+)x/); await espera(40);
    const b = m ? fs.readFileSync(path.join(FOTOS, `${avif[suma(m[1]) % avif.length]}-${m[2]}.avif`)) : dz ? Buffer.concat([png(+dz[2]), Buffer.alloc(peso(u))]) : null;
    try { r.writeHead(b ? 200 : 404, { 'content-type': m ? 'image/avif' : 'image/png', 'cache-control': 'max-age=86400', 'access-control-allow-origin': '*' }); r.end(b || ''); } catch { /* cerrada */ } });
  const px = http.createServer((q, r) => { r.writeHead(502); r.end(); }); px.on('connect', (q, c) => { const d = net.connect(fotos.address().port, '127.0.0.1', () => { c.write('HTTP/1.1 200 OK\r\n\r\n'); d.pipe(c); c.pipe(d); }); d.on('error', () => c.destroy()); c.on('error', () => d.destroy()); });
  await new Promise(k => fotos.listen(0, '127.0.0.1', () => px.listen(0, '127.0.0.1', () => web.listen(0, '127.0.0.1', k))));
  const BASE = `http://localhost:${web.address().port}/`, b = await chromium.launch({ proxy: { server: `http://127.0.0.1:${px.address().port}`, bypass: 'localhost' }, args: ['--ignore-certificate-errors'] });
  for (let vuelta = 0; vuelta < +vueltas; vuelta++) {
    const ctx = await b.newContext({ viewport: { width: 412, height: 830 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', ignoreHTTPSErrors: true });
    await ctx.addInitScript(() => { for (const [k, v] of [['estilo', 'fanzine'], ['tema', 'light'], ['vista', 'rejilla']]) localStorage.setItem('nd:' + k, JSON.stringify(v)); window.__l = []; new PerformanceObserver(l => __l.push(...l.getEntries().map(e => e.duration))).observe({ type: 'longtask', buffered: true }); });
    const p = await ctx.newPage(), c = await ctx.newCDPSession(p); await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 2.5e6, uploadThroughput: 5e5 }); await c.send('Emulation.setCPUThrottlingRate', { rate: +(process.env.CPU || 4) });
    const fallos = []; p.on('pageerror', e => fallos.push(e.message.slice(0, 120)));
    const t0 = Date.now(); await p.goto(BASE + (motor === 'actual' ? `?familia=${familia}&desde=` : `web2/prototipo/?motor=${motor}&f=${familia}${process.env.EXTRA || ''}`), { waitUntil: 'commit' });
    await p.waitForFunction(() => document.querySelector('#contenido .tarjeta img') && !document.querySelector('.previa') && (window.__lista || typeof DATOS !== 'undefined' && DATOS), null, { timeout: 45000 }); const abre = Date.now() - t0; await espera(3000);
    const r = { motor, familia, vuelta, abre, ...await p.evaluate(() => ({ montar: window.__montar, elementos: document.querySelectorAll('*').length, discosEnPagina: document.querySelectorAll('#contenido [data-id]').length, alto: document.documentElement.scrollHeight })) };
    await p.evaluate(() => { __l.length = 0; window.__m = { n: 0, sitios: 0, sinDisco: 0, sinFoto: 0, t: [], px: 0, ms: 0, sigue: true }; let a = performance.now(), y = scrollY;      // seis puntos de la pantalla: qué hay en cada uno y si su foto está
      const mira = t => { const m = __m; if (!m.sigue) return; m.t.push(t - a); a = t; if (Math.abs(scrollY - y) > 1) { m.n++; m.px += Math.abs(scrollY - y); m.ms += m.t.at(-1); for (const fx of [.28, .72]) for (const fy of [.2, .5, .8]) { const e = document.elementFromPoint(innerWidth * fx, innerHeight * fy); m.sitios++; const d = e?.closest('.tarjeta'); if (!d) { if (!e || e.matches('.hueco, .semana-falta, .p-virtual, #contenido, body, html') || e.closest('.hueco, .semana-falta')) m.sinDisco++; } else { const i = d.querySelector('img'); if (i && !(i.complete && i.naturalWidth)) m.sinFoto++; } } } y = scrollY; requestAnimationFrame(mira); }; requestAnimationFrame(mira); });
    const cuadros = []; c.on('Page.screencastFrame', f => { cuadros.push(f.data); c.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); }); await c.send('Page.startScreencast', { format: 'jpeg', quality: 60, maxWidth: 206, maxHeight: 415 });
    // el propio navegador desliza (rueda del ratón sintética: en esta máquina el gesto táctil sintético solo se movía la primera vez), a 9.000 px/s: cuatro bajadas y tres subidas de 9.000 px
    const desliza = px => c.send('Input.synthesizeScrollGesture', { x: 206, y: 420, yDistance: px, speed: 9000, gestureSourceType: 'mouse' });
    for (let i = 0; i < 4; i++) { await desliza(-9000); await espera(350); } const bajo = await p.evaluate(() => Math.round(scrollY)); for (let i = 0; i < 3; i++) { await desliza(9000); await espera(350); } await espera(400);
    await c.send('Page.stopScreencast');
    const m = await p.evaluate(() => { __m.sigue = false; const t = __m.t.sort((a, b) => a - b); return { bajo: 0, sinDisco: +(100 * __m.sinDisco / __m.sitios).toFixed(1), sinFoto: +(100 * __m.sinFoto / __m.sitios).toFixed(1), cuadroMediano: Math.round(t[t.length >> 1]), velocidad: Math.round(__m.px / (__m.ms / 1000)), cuadro95: Math.round(t[Math.floor(t.length * .95)]), pausas: Math.round(__l.reduce((a, x) => a + x, 0)), peorPausa: Math.round(Math.max(0, ...__l)), elementosFin: document.querySelectorAll('*').length, discosFin: document.querySelectorAll('#contenido [data-id]').length }; }); m.bajo = bajo;
    const memoria = Math.round((await c.send('Performance.enable').then(() => c.send('Performance.getMetrics'))).metrics.find(x => x.name === 'JSHeapUsedSize').value / 1e6);
    // de un salto al final: cuánto tarda en haber discos con su foto
    const final = await p.evaluate(() => new Promise(ok => { const t0 = performance.now(); scrollTo(0, 1e9); const f = () => { const t = performance.now() - t0, l = [.2, .35, .5, .65].map(y => document.elementFromPoint(innerWidth * .28, innerHeight * y)?.closest('.tarjeta')).filter(Boolean); if (l.length && l.every(e => { const i = e.querySelector('img'); return !i || i.complete && i.naturalWidth; }) || t > 8000) ok(Math.round(t)); else requestAnimationFrame(f); }; requestAnimationFrame(f); }));
    Object.assign(r, m, { memoria, final, cuadros: cuadros.length, fallos }); if (SALIDA) { const d = path.join(SALIDA, `${motor}-${familia}-${vuelta}`); fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d, { recursive: true }); cuadros.forEach((x, i) => fs.writeFileSync(path.join(d, String(i).padStart(4, '0') + '.jpg'), Buffer.from(x, 'base64'))); }
    console.log(JSON.stringify(r)); await ctx.close();
  }
  await b.close(); web.close(); fotos.close(); px.close(); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
