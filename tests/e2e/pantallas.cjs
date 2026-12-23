// N9.525: una medida por PANTALLA con fotos lentas. Hasta ahora las pruebas servían las fotos al instante y solo miraban la portada: por eso las fotos se «arreglaban»
// sin arreglarse en el resto. Aquí toda foto, de la web o de fuera, tarda 300 ms y comparte 1,6 Mbit/s con los datos; móvil de 412 px y procesador 4 veces más lento.
// Las webs de fuera se sustituyen por este mismo servidor (un proxy mínimo lo manda todo aquí, con certificado propio): sin interceptar peticiones, que apagaría la caché del navegador.
// Por pantalla: ms hasta el contenido, ms hasta TODAS las fotos a la vista, y fotos que se vacían (se veían y dejan de verse sin moverse la página).
// Uso:  node tests/e2e/pantallas.cjs [carpeta=site] [--solo portada,ficha] [--veces 1] [--json salida.json] [--sin-tope]
// Topes: data/presupuesto_rendimiento.yaml, claves pantalla_<nombre>_{contenido_ms,fotos_ms}_max. Sale con código 1 si se supera alguno.
const { chromium } = require('playwright');
const http2 = require('http2'), http = require('http'), net = require('net'), fs = require('fs'), os = require('os'), path = require('path'), zlib = require('zlib'), { execFileSync } = require('child_process');
const args = process.argv.slice(2), opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const RAIZ = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : path.join(__dirname, '../../site'));
const SOLO = String(opt('--solo', '')).split(',').filter(Boolean), VECES = +opt('--veces', 1), SALIDA = opt('--json', null), SIN_TOPE = !!opt('--sin-tope', false);
const ESPERA_FOTO = 300, BW = 1.6e6 / 8, RTT = 150, CPU = 4, VENTANA = 6000;
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json' };
const KB = { 120: 8, 200: 12, 250: 24, 350: 39, 400: 45, 500: 68, 600: 90, 1000: 188, 1200: 230 };      // peso de una portada según su ancho (docs/web.md)
const dormir = ms => new Promise(r => setTimeout(r, ms));

function certificado() {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'pantallas-'));
  execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=localhost', '-keyout', d + '/k.pem', '-out', d + '/c.pem'], { stdio: 'ignore' });
  const r = { key: fs.readFileSync(d + '/k.pem'), cert: fs.readFileSync(d + '/c.pem') };
  fs.rmSync(d, { recursive: true }); return r;
}
// un PNG de 128×128 (con 8, la versión de 700 en una casilla de 64 px daba un ancho de 0 y parecía que la foto no llegaba) con relleno detrás del final: el navegador lo pinta y por la red pesa lo que una portada de verdad
const PNG = (() => {
  const trozo = (t, d) => { const x = Buffer.concat([Buffer.from(t), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(x) >>> 0); return Buffer.concat([l, x, c]); };
  const h = Buffer.alloc(13); h.writeUInt32BE(128, 0); h.writeUInt32BE(128, 4); h[8] = 8;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), trozo('IHDR', h), trozo('IDAT', zlib.deflateSync(Buffer.alloc(128 * 129, Buffer.concat([Buffer.alloc(1), Buffer.alloc(128, 90)])))), trozo('IEND', Buffer.alloc(0))]);
})();
const AVIF = { 400: 16, 800: 43 };      // las de «portadas-AAAA»: media de las 7.620 de 2025 (la misma tabla que fluidez.cjs)
const pesoFuera = u => { const v = u.match(/-(\d+)\.avif$/); if (v) return AVIF[v[1]] * 1024; const w = +((u.match(/\/(\d+)x\d+/) || u.match(/front-(\d+)/) || [])[1]) || 500; return KB[Object.keys(KB).map(Number).find(k => k >= w) || 1200] * 1024; };
function servir() {
  const gz = new Map(), cuenta = { fuera: 0 };
  const s = http2.createSecureServer({ ...certificado(), allowHTTP1: true }, async (q, r) => {
    const fin = (c, h, b) => { try { r.writeHead(c, h); r.end(b); } catch (e) { /* el navegador ya se fue */ } };
    if (!/^localhost/.test(q.headers[':authority'] || q.headers.host || '')) {
      cuenta.fuera++; await dormir(ESPERA_FOTO);
      return fin(200, { 'content-type': 'image/png', 'cache-control': 'max-age=86400', 'access-control-allow-origin': '*' }, Buffer.concat([PNG, Buffer.alloc(pesoFuera(q.url))]));
    }
    let p = decodeURIComponent(new URL(q.url, 'https://x').pathname); if (p.endsWith('/')) p += 'index.html';
    const f = path.join(RAIZ, p), foto = /\.(jpg|webp|png)$/.test(p); if (foto) await dormir(ESPERA_FOTO);
    if (!f.startsWith(RAIZ) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return fin(404, {}, '');
    const h = { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600' };
    if (foto) return fin(200, h, fs.readFileSync(f));
    if (!gz.has(f)) gz.set(f, zlib.gzipSync(fs.readFileSync(f)));
    fin(200, { ...h, 'content-encoding': 'gzip' }, gz.get(f));
  });
  const px = http.createServer((q, r) => { r.writeHead(502); r.end(); });
  px.on('connect', (q, c) => { const d = net.connect(s.address().port, '127.0.0.1', () => { c.write('HTTP/1.1 200 OK\r\n\r\n'); d.pipe(c); c.pipe(d); }); d.on('error', () => c.destroy()); c.on('error', () => d.destroy()); });
  return new Promise(ok => s.listen(0, () => px.listen(0, () => ok({ puerto: s.address().port, proxy: px.address().port, cuenta }))));
}

// dentro de la página, fotograma a fotograma: qué fotos se ven y cuáles están pintadas
function INSTRUMENTO() {
  const M = window.__p = { t0: 0, sel: '#contenido [data-id]', caja: '#contenido', serie: [], vacias: 0 }; let antes = new Map(), y = 0;
  M.empezar = (sel, caja) => { Object.assign(M, { t0: performance.now(), serie: [], vacias: 0 }); if (sel) M.sel = sel; if (caja) M.caja = caja; antes = new Map(); };
  const ve = r => r.width > 20 && r.height > 20 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0;
  const tick = () => {
    const raiz = document.querySelector(M.caja), t = Math.round(performance.now() - M.t0);
    if (raiz) {
      const ims = [...raiz.querySelectorAll('img')].filter(i => ve(i.getBoundingClientRect())), ahora = new Map(); let sin = 0;
      for (const i of ims) { const ok = i.complete && i.naturalWidth > 0, c = i.closest('[data-id]'), hueco = i.closest('.f-portada, .a-foto'); if (!ok) sin++;
        const k = hueco ? hueco.className : c && c !== raiz ? c.dataset.id + (i.closest('[data-seccion]')?.dataset.seccion || '') : i; ahora.set(k, ahora.get(k) || ok); }      // la ficha pone la foto grande encima de la pequeña: el hueco está lleno si se ve una
      if (scrollY === y) for (const [k, ok] of ahora) if (antes.get(k) && !ok) M.vacias++;
      antes = ahora; y = scrollY;
      const cargando = raiz.getAttribute('aria-busy') === 'true' || !!document.querySelector('#esqueletoLista');
      const cont = cargando ? 0 : [...raiz.querySelectorAll(M.sel)].filter(e => ve(e.getBoundingClientRect())).length, u = M.serie[M.serie.length - 1];
      if (!u || u[1] !== cont || u[2] !== ims.length || u[3] !== sin) M.serie.push([t, cont, ims.length, sin]);
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
// de la serie: primer momento con contenido, y primer momento desde el que ya no falta ninguna foto hasta el final de la ventana
function resumir(serie, vacias) {
  const c = serie.find(x => x[1] > 0), u = serie[serie.length - 1] || [0, 0, 0, 0]; let f = null;
  for (let i = serie.length - 1; i >= 0 && serie[i][1] > 0 && serie[i][3] === 0; i--) f = serie[i][0];
  const en = ms => (serie.filter(x => x[0] <= ms).pop() || u)[3];
  return { contenido_ms: c ? c[0] : null, fotos_ms: f, fotos: u[2], sin_300: en(300), sin_1000: en(1000), vacias };
}

(async () => {
  const srv = await servir(), BASE = `https://localhost:${srv.puerto}/`;
  const b = await chromium.launch({ proxy: { server: `http://127.0.0.1:${srv.proxy}`, bypass: 'localhost' }, args: ['--ignore-certificate-errors'] });
  const leer = f => JSON.parse(fs.readFileSync(path.join(RAIZ, 'data', f), 'utf8'));
  const mejores = leer('top/2025-todas.json').slice(0, 12), ini = leer('inicio.json');
  const sub = Object.entries(ini.cuentas).filter(([k]) => k.startsWith('s-')).sort((x, y) => (y[1]['2025'] || 0) - (x[1]['2025'] || 0))[0][0].slice(2);
  async function abrir(previo) {
    const ctx = await b.newContext({ viewport: { width: 412, height: 780 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', ignoreHTTPSErrors: true });
    await ctx.addInitScript(INSTRUMENTO);
    if (previo) await ctx.addInitScript(previo.f, previo.x);
    const p = await ctx.newPage(), c = await ctx.newCDPSession(p);
    await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: RTT, downloadThroughput: BW, uploadThroughput: BW / 3 });
    await c.send('Emulation.setCPUThrottlingRate', { rate: CPU });
    return p;
  }
  const medir = async (p, ms = VENTANA) => { await dormir(ms); return resumir(...await p.evaluate(() => [__p.serie, __p.vacias])); };
  const directo = (q, sel) => async () => { const p = await abrir({ f: s => { if (s) window.__p.sel = s; }, x: sel }); await p.goto(BASE + q, { waitUntil: 'commit' }); return [p, await medir(p)]; };
  const enPortada = async () => { const p = await abrir(); await p.goto(BASE, { waitUntil: 'commit' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelectorAll('#contenido .tarjeta').length > 10, null, { timeout: 60000 }); await dormir(5000); return p; };
  const bajar = async (p, n) => { for (let i = 0; i < n; i++) { await p.evaluate(() => scrollBy({ top: 900, behavior: 'instant' })); await dormir(110); } await p.evaluate(() => __p.empezar()); };
  // (se toca por evaluate: la espera de Playwright no cuenta en la medida)
  const tocar = (p, sel, s, caja) => p.evaluate(([a, s, c]) => { const e = document.querySelector(a); if (!e) throw new Error('no está ' + a); __p.empezar(s, c); e.click(); }, [sel, s, caja]);
  const P = {
    portada: directo(''),
    recarga: async () => { const p = await enPortada(); await p.reload({ waitUntil: 'commit' }); return [p, await medir(p)]; },
    bajar_rapido: async () => { const p = await enPortada(); await bajar(p, 8); return [p, await medir(p, 5000)]; },
    genero: directo('?sub=' + sub), genero_tocando: async () => { const p = await enPortada(); await p.evaluate(s => { __p.empezar(); estado.subs = new Set([s]); estado.desde = ''; actualizar(); }, sub); return [p, await medir(p)]; },
    anio: directo('?desde=2025-01-01&hasta=2025-12-31'), mejor: directo('?orden=mejor&anio=2025'),
    calendario: async () => { const p = await enPortada(); await tocar(p, '#secciones [data-destino="proximos"]', '#contenido .cal-dia, #contenido [data-id]'); return [p, await medir(p)]; },
    mi_musica: async () => { const p = await abrir({ f: l => { const o = {}; for (const d of l) o[d.id] = { a: d.artista, t: d.titulo, f: d.fecha, guardado: '2026-12-20', e: { quiero: 1 } }; localStorage.setItem('nd:milista', JSON.stringify(o)); }, x: mejores }); await p.goto(BASE + '?milista=1', { waitUntil: 'commit' }); return [p, await medir(p)]; },
    artista: directo('?artista=' + encodeURIComponent(mejores[0].artista), '.a-foto img, .a-mono, [data-id]'),      // la foto llena la primera pantalla: el contenido es ella
    ficha: async () => { const p = await enPortada(); await tocar(p, '#contenido .tarjeta .portada', '.f-portada img', '#ficha'); return [p, await medir(p)]; },
    atras: async () => { const p = await enPortada(); await bajar(p, 3); await dormir(3000); await p.evaluate(a => irArtista(a), mejores[0].artista); await dormir(4000); await p.evaluate(() => { __p.empezar(); history.back(); }); return [p, await medir(p, 4000)]; },
  };
  const R = {}, cola = Object.keys(P).filter(k => !SOLO.length || SOLO.includes(k)).flatMap(k => Array.from({ length: VECES }, () => k));
  const trabajar = async () => { for (let k; (k = cola.shift());) { let p; try { let r; [p, r] = await P[k](); (R[k] ||= []).push(r); } catch (e) { (R[k] ||= []).push({ error: String(e).slice(0, 160) }); } finally { await p?.context().close(); } } };
  await Promise.all([trabajar(), trabajar()]);      // dos a la vez: con más, el procesador falsea los tiempos
  const yaml = fs.readFileSync(path.join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8'), tope = k => { const m = yaml.match(new RegExp('^' + k + ':\\s*(\\d+)', 'm')); return m ? +m[1] : null; };
  const med = a => a.sort((x, y) => x - y)[a.length >> 1], fallos = [], res = {};
  // la que se pasa se mide dos veces más y cuenta la mediana: un pico de la máquina no es un fallo, y un fallo de verdad se repite
  const pasa = k => R[k].some(x => x.error || ['contenido_ms', 'fotos_ms'].some(c => (x[c] ?? 99999) > (tope(`pantalla_${k}_${c}_max`) ?? 0)));
  if (!SIN_TOPE && VECES === 1) { const malas = Object.keys(R).filter(pasa); for (const k of malas) { if (R[k][0].error) R[k] = []; cola.push(k, k); } await Promise.all([trabajar(), trabajar()]); }
  await b.close();
  for (const k of Object.keys(P)) { const v = R[k]; if (!v) continue;
    const err = v.find(x => x.error); if (err) { fallos.push(`${k}: ${err.error}`); console.log(k.padEnd(15), err.error); continue; }
    const m = c => med(v.map(x => x[c] ?? 99999)), r = res[k] = { contenido_ms: m('contenido_ms'), fotos_ms: m('fotos_ms'), fotos: m('fotos'), sin_300: m('sin_300'), sin_1000: m('sin_1000'), vacias: Math.max(...v.map(x => x.vacias)) };
    for (const c of ['contenido_ms', 'fotos_ms']) { const t = tope(`pantalla_${k}_${c}_max`); if (t == null) fallos.push(`${k}: falta el tope de ${c}`); else if (r[c] > t) fallos.push(`${k}: ${c} ${r[c]} > ${t}`); }
    if (r.vacias > 0) fallos.push(`${k}: ${r.vacias} fotos que se vacían`);
    console.log(k.padEnd(15), `contenido ${r.contenido_ms} ms · todas las fotos ${r.fotos_ms} ms (${r.fotos} a la vista) · sin pintar a 0,3 s ${r.sin_300} y a 1 s ${r.sin_1000} · vaciadas ${r.vacias}`); }
  if (SALIDA) fs.writeFileSync(SALIDA, JSON.stringify({ pantallas: res, fallos, fotos_fuera: srv.cuenta.fuera }, null, 1));
  console.log(fallos.length ? 'NO CUMPLE\n  ' + fallos.join('\n  ') : 'Todas las pantallas dentro de su tope'); process.exit(fallos.length && !SIN_TOPE ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
