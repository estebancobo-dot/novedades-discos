// N9.635 (mensajes 534 y 542): en TODAS las pantallas, al abrir y al bajar despacio, normal y muy deprisa (1.000, 3.000 y 9.000 px/s), qué parte de las fotos nuestras que están a la vista
// falta por pintar. Móvil de 412 px, procesador 3 veces más lento, 20 Mbit/s. Las fotos son las de verdad (portadas-AAAA, en GitHub Pages), con la red de verdad.
// Uso:  node tests/e2e/huecos.cjs [carpeta=site | https://…] [--solo portada,sellos]      Topes: data/presupuesto_rendimiento.yaml, claves huecos_*. La pantalla que se pasa se repite una vez.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const args = process.argv.slice(2), donde = args[0] && !args[0].startsWith('--') ? args[0] : path.join(__dirname, '../../site'), i = args.indexOf('--solo'), SOLO = i < 0 ? [] : args[i + 1].split(',');
const yaml = fs.readFileSync(path.join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8'), tope = k => +yaml.match(new RegExp(`^${k}:\\s*(\\d+)`, 'm'))[1];
const VELOCIDADES = [1000, 3000, 9000], TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2' };
// comprimido, como GitHub Pages: sin eso los datos pesaban cinco veces más y le quitaban la red a las fotos
const GZ = new Map(), gz = (f, b) => { if (!GZ.has(f)) GZ.set(f, zlib.gzipSync(b)); return GZ.get(f); };
const servir = raiz => new Promise(ok => { const s = http.createServer((q, r) => { let f = path.join(raiz, decodeURIComponent(new URL(q.url, 'http://x').pathname)); if (f.endsWith('/')) f += 'index.html';
  fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600', ...(e ? {} : { 'content-encoding': 'gzip' }) }); r.end(e ? '' : gz(f, b)); }); }).listen(0, () => ok(`http://localhost:${s.address().port}/`)); });
const PANTALLAS = { portada: '', semana: d => `?desde=${d.semana}&hasta=${d.fin}`, mes: d => `?desde=${d.mes}-01&hasta=${d.mes}-30`, 'todas las fechas': '?desde=2025-01-01', familia: '?familia=country', 'un género': '?sub=doom-metal',
  'lo mejor del año': '?orden=mejor&anio=2025', 'lo mejor del mes': d => `?orden=mejor&anio=${d.mes.slice(0, 4)}&periodo=mes`, próximos: '?orden=calendario', géneros: '?generos=1', sellos: '?generos=sellos', 'un sello': '?sello=Nuclear%20Blast',
  artista: '?artista=Metallica', búsqueda: '?q=love', 'por nota': '?orden=nota', 'mi música': '?milista=1', tabla: '?desde=2026-01-01', ficha: '' };
// dentro de la página: en cada fotograma, cuántas fotos nuestras se ven y cuántas de ellas aún no están (las portadas antiguas de coverartarchive.org dependen de esa web)
function INSTRUMENTO() {
  window.__m = { on: false, vistas: 0, faltan: 0 };
  window.__fotos = () => [...document.querySelectorAll('#ficha[open] img, #contenido img')].filter(i => { const r = i.getBoundingClientRect(); return r.width > 20 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0 && (i.currentSrc || i.src).includes('/portadas-'); });
  window.__hecha = i => i.complete && i.naturalWidth > 0;
  const paso = () => { if (__m.on) { const v = __fotos(); __m.vistas += v.length; __m.faltan += v.filter(x => !__hecha(x)).length; } requestAnimationFrame(paso); }; requestAnimationFrame(paso);
}
(async () => {
  const URL_BASE = /^https?:/.test(donde) ? donde.replace(/\/?$/, '/') : await servir(path.resolve(donde)), b = await chromium.launch();
  async function medir(nombre, d) {
    const ctx = await b.newContext({ viewport: { width: 412, height: 830 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', ignoreHTTPSErrors: true });
    try {
      await ctx.addInitScript(INSTRUMENTO);
      if (nombre === 'tabla') await ctx.addInitScript(() => localStorage.setItem('nd:vista', '"tabla"'));
      if (nombre === 'mi música') await ctx.addInitScript(l => localStorage.setItem('nd:milista', JSON.stringify(Object.fromEntries(l.map(x => [x.id, { a: x.artista, t: x.titulo, f: x.fecha, guardado: '2026-12-20', e: { quiero: 1 } }])))), d.discos);
      const p = await ctx.newPage(), c = await ctx.newCDPSession(p);
      await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 2.5e6, uploadThroughput: 5e5 }); await c.send('Emulation.setCPUThrottlingRate', { rate: 3 });
      const q = PANTALLAS[nombre]; await p.goto(URL_BASE + (typeof q === 'function' ? q(d) : q), { waitUntil: 'commit' });
      await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido').children.length && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true', null, { timeout: 30000 });
      if (nombre === 'ficha') { await p.waitForTimeout(1500); await p.evaluate(() => document.querySelector('#contenido .tarjeta').click()); }
      const abrir = await p.evaluate(() => new Promise(ok => { const t0 = performance.now(), f = () => { const t = performance.now() - t0; if (t > 6000 || t > 50 && __fotos().every(__hecha)) ok(Math.round(t)); else requestAnimationFrame(f); }; f(); }));
      await p.waitForTimeout(1500); const pct = [];
      for (const v of VELOCIDADES) pct.push(await p.evaluate(v => new Promise(ok => { Object.assign(__m, { on: true, vistas: 0, faltan: 0 }); const c = document.querySelector('#ficha[open]') || document.scrollingElement, y0 = c.scrollTop, t0 = performance.now(), tramo = Math.min(v * 1.6, 5000 + v);
        const f = () => { const t = performance.now() - t0, y = Math.min(tramo, t / 1000 * v); c.scrollTop = y0 + y; if (y < tramo && !(t > 400 && c.scrollTop + c.clientHeight >= c.scrollHeight - 2)) requestAnimationFrame(f); else { __m.on = false; ok([__m.vistas, __m.faltan]); } }; f(); }), v));
      if (!pct.some(x => x[0])) return { error: 'no se ve ninguna foto: no se ha podido medir' };
      return { abrir, pct: pct.map(([vistas, faltan]) => vistas ? Math.round(100 * faltan / vistas) : 0) };
    } finally { await ctx.close(); }
  }
  const ini = await (await fetch(URL_BASE + 'data/inicio.json')).json(), lunes = new Date(Date.parse(ini.actualizado)); lunes.setUTCDate(lunes.getUTCDate() - (lunes.getUTCDay() + 6) % 7 - 7);
  const mas = (f, n) => new Date(+f + n * 864e5).toISOString().slice(0, 10), pasado = new Date(ini.actualizado); pasado.setUTCDate(0);
  const datos = { semana: mas(lunes, 0), fin: mas(lunes, 6), mes: pasado.toISOString().slice(0, 7), discos: ini.discos.filter(d => d.portada).slice(0, 30) };
  const limite = [tope('huecos_despacio_pct_max'), tope('huecos_normal_pct_max'), tope('huecos_deprisa_pct_max')], abrirMax = tope('huecos_fotos_al_abrir_ms_max'), res = {};
  const mal = r => r.error || r.abrir > abrirMax || r.pct.some((x, i) => x > limite[i]), una = async k => { try { return await medir(k, datos); } catch (e) { return { error: String(e).split('\n')[0].slice(0, 160) }; } };
  const cola = Object.keys(PANTALLAS).filter(k => !SOLO.length || SOLO.includes(k)), trabajar = async () => { for (let k; (k = cola.shift());) res[k] = await una(k); };
  await Promise.all([trabajar(), trabajar()]);      // dos a la vez: con más, el procesador falsea la medida
  const fallos = [];
  for (const k of Object.keys(PANTALLAS)) { let r = res[k]; if (!r) continue; if (mal(r)) r = await una(k);      // un pico de la máquina no se repite; un fallo de verdad, sí
    console.log(k.padEnd(17), r.error || `fotos al abrir ${String(r.abrir).padStart(4)} ms · sin pintar al bajar: ${r.pct.map((x, i) => `${x} % a ${VELOCIDADES[i]} px/s`).join(' · ')}`); if (mal(r)) fallos.push(k); }
  await b.close(); console.log(fallos.length ? `NO CUMPLE: ${fallos.join(', ')} (topes ${limite.join(', ')} % y ${abrirMax} ms)` : 'Ninguna pantalla enseña huecos'); process.exit(fallos.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
