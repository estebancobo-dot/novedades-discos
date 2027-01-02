// N9.635 (mensajes 534 y 542): en TODAS las pantallas, al abrir y al bajar despacio, normal y muy deprisa (1.000, 3.000 y 9.000 px/s), qué parte de las fotos nuestras que están a la vista
// falta por pintar. Móvil de 412 px, procesador 3 veces más lento, 20 Mbit/s. Las fotos son las de verdad (portadas-AAAA, en GitHub Pages), con la red de verdad.
// Uso:  node tests/e2e/huecos.cjs [carpeta=site | https://…] [--solo portada,sellos,seguido]      Topes: data/presupuesto_rendimiento.yaml, claves huecos_*. La pantalla que se pasa se repite una vez.
const { chromium } = require('playwright');
const { fotosLocales, loQueNoLlega } = require('./fotos_locales.cjs');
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
  window.__m = { on: false, vistas: 0, faltan: 0, tarde: {} }; performance.setResourceTimingBufferSize(3000);
  window.__fotos = () => [...document.querySelectorAll('#ficha[open] img, #contenido img')].filter(i => { const r = i.getBoundingClientRect(); return r.width > 20 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0 && __de(i).includes('/portadas-'); });
  window.__de = i => i.currentSrc || i.src || i.de?.src || '';      // N9.706: en la lista por filas, la que aún no se ha pedido no lleva dirección: también cuenta como que falta
  window.__hecha = i => i.complete && i.naturalWidth > 0;
  // lo que se ve sin nada escrito: un trozo por poner, una semana por llegar o la rueda del final. Solo se contaban fotos, y una pantalla vacía no tiene ninguna (mensaje 710; visto en el Android el 2-ene)
  window.__vacio = () => { let a = 0; if (document.querySelector('#ficha[open]')) return 0; for (const x of document.querySelectorAll('#contenido :is(.hueco, .semana-falta), #mas')) { const r = x.getBoundingClientRect(); a += Math.max(0, Math.min(r.bottom, innerHeight - 60) - Math.max(r.top, 60)); }
    // en la lista por filas: lo que aún no tiene sus datos y lo que queda sin ninguna fila puesta
    const caja = document.querySelector('.filas'); if (caja) { const c = caja.getBoundingClientRect(), fin = Math.min(c.bottom, innerHeight - 60); let y = Math.max(c.top, 60); for (const f of caja.querySelectorAll('.renglon')) { const r = f.getBoundingClientRect(); if (r.bottom <= y || r.top >= fin) continue; a += Math.max(0, r.top - y); if (f.querySelector('.tarjeta:not([data-id])')) a += Math.min(r.bottom, fin) - Math.max(r.top, y); y = r.bottom; } a += Math.max(0, fin - y); }
    return a / (innerHeight - 120); };
  const paso = () => { if (__m.on) { __m.n++; if (__vacio() > .25) __m.sin++; const v = __fotos(); __m.vistas += v.length; for (const x of v) if (!__hecha(x)) { __m.faltan++; const u = x.currentSrc || x.src; __m.tarde[u] = (__m.tarde[u] || 0) + 1; } } requestAnimationFrame(paso); }; requestAnimationFrame(paso);
}
(async () => {
  const URL_BASE = /^https?:/.test(donde) ? donde.replace(/\/?$/, '/') : await servir(path.resolve(donde));
  // antes de publicar, las fotos las da esta máquina, con la espera de siempre de su sitio; ya publicada, su sitio de verdad
  const fotos = /^https?:/.test(donde) ? null : await fotosLocales({ espera: 40 }), b = await chromium.launch(fotos?.navegador);
  // 28-dic: la web publicada dejó de contestar 3 minutos a la máquina de la prueba y solo decía «tiempo agotado»: lo que no llega bien se cuenta y sale con el error
  const queLlego = loQueNoLlega(b);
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
      for (const v of VELOCIDADES) pct.push(await p.evaluate(v => new Promise(ok => { Object.assign(__m, { on: true, vistas: 0, faltan: 0, n: 0, sin: 0 }); const c = document.querySelector('#ficha[open]') || document.scrollingElement, y0 = c.scrollTop, t0 = performance.now(), tramo = Math.min(v * 1.6, 5000 + v);
        const f = () => { const t = performance.now() - t0, y = Math.min(tramo, t / 1000 * v); c.scrollTop = y0 + y; if (y < tramo && !(t > 400 && c.scrollTop + c.clientHeight >= c.scrollHeight - 2)) requestAnimationFrame(f); else { __m.on = false; ok([__m.vistas, __m.faltan, Math.round(100 * __m.sin / Math.max(1, __m.n))]); } }; f(); }), v));
      // cuáles llegan tarde y qué pasó con cada una: pedida, contestada y terminada (ms desde que se abrió la página), para no tener que adivinarlo
      const tarde = await p.evaluate(() => { const t = Object.fromEntries(performance.getEntriesByType('resource').map(e => [e.name, e]));
        return Object.entries(__m.tarde).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([u, n]) => { const e = t[u], g = e && (x => Math.round(e[x])); return `${u.split('/portadas-')[1]} ${n} fotogramas: ${e ? `pedida ${g('startTime')}, enviada ${g('requestStart')}, contesta ${g('responseStart')}, llega ${g('responseEnd')}` : 'sin terminar de llegar'}`; }); });
      if (!pct.some(x => x[0])) return { error: 'no se ve ninguna foto: no se ha podido medir' };
      return { abrir, tarde, pct: pct.map(([vistas, faltan]) => vistas ? Math.round(100 * faltan / vistas) : 0), vacia: pct.map(x => x[2]) };
    } finally { await ctx.close(); }
  }
  // la misma lista con 1.500 discos ya recorridos: bajar por ella, irse a otra pestaña y volver donde se estaba (una lista de 120 discos no enseñaba que con miles iba a 10 fotogramas por segundo)
  async function larga(vista, ancho) {
    const ctx = await b.newContext({ viewport: { width: ancho, height: 830 }, locale: 'es-ES', ignoreHTTPSErrors: true, ...(ancho < 760 ? { isMobile: true, hasTouch: true, deviceScaleFactor: 2.625 } : {}) });
    try {
      await ctx.addInitScript(v => localStorage.setItem('nd:vista', JSON.stringify(v)), vista);
      const p = await ctx.newPage(), c = await ctx.newCDPSession(p), DISCO = '#contenido :is(.tarjeta, tbody tr)'; await p.goto(URL_BASE + '?desde=2025-01-01', { waitUntil: 'commit' });
      await p.waitForFunction(s => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector(s), DISCO, { timeout: 30000 }); await p.waitForTimeout(1000);
      const n = await p.evaluate(async s => { const cuantos = () => document.querySelectorAll(s).length; for (let i = 0; i < 300 && cuantos() < 1500 && (SIN_ESCRIBIR.length || document.querySelector('#mas')); i++) { if (SIN_ESCRIBIR.length) escribirHueco(0, false); else { document.querySelector('#mas').click(); await new Promise(r => setTimeout(r, 30)); } } return cuantos(); }, DISCO);
      if (n < 1500) return { error: `solo salen ${n} discos` };
      await p.waitForTimeout(1500); await c.send('Emulation.setCPUThrottlingRate', { rate: 3 }); await p.evaluate(() => scrollTo(0, document.documentElement.scrollHeight * .4)); await p.waitForTimeout(1200);
      const fps = await p.evaluate(() => new Promise(ok => { const y0 = scrollY, t0 = performance.now(); let n = 0; const f = () => { const t = performance.now() - t0; n++; scrollTo({ top: y0 + 3 * t, behavior: 'instant' }); if (t < 3000) requestAnimationFrame(f); else ok(Math.round(n / t * 1000)); }; requestAnimationFrame(f); }));
      // en el ordenador el menú va en la cabecera, que al bajar se esconde: se sube un poco, como haría una persona (si no, Playwright movía la página 880 px para llegar al botón)
      await p.waitForTimeout(600); if (ancho >= 760) { await p.mouse.move(ancho / 2, 400); await p.mouse.wheel(0, -200); await p.waitForTimeout(600); }
      const y = await p.evaluate(() => scrollY); await p.click('#secciones [data-destino="mejor"]'); await p.waitForSelector(':is(.ranking-disco, .tabla-discos.con-puesto)'); await p.waitForTimeout(800);
      const volver = await p.evaluate(s => new Promise(ok => { const t = performance.now(); history.back(); const f = () => { if (document.querySelectorAll(s).length > 1000 || performance.now() - t > 9000) requestAnimationFrame(() => ok(Math.round(performance.now() - t))); else requestAnimationFrame(f); }; requestAnimationFrame(f); }), DISCO);
      await p.waitForTimeout(500); return { fps, volver, salto: Math.round(Math.abs(await p.evaluate(() => scrollY) - y)) };
    } finally { await ctx.close(); }
  }
  const ini = await (await fetch(URL_BASE + 'data/inicio.json')).json(), lunes = new Date(Date.parse(ini.actualizado)); lunes.setUTCDate(lunes.getUTCDate() - (lunes.getUTCDay() + 6) % 7 - 7);
  const mas = (f, n) => new Date(+f + n * 864e5).toISOString().slice(0, 10), pasado = new Date(ini.actualizado); pasado.setUTCDate(0);
  const datos = { semana: mas(lunes, 0), fin: mas(lunes, 6), mes: pasado.toISOString().slice(0, 7), discos: ini.discos.filter(d => d.portada).slice(0, 30) };
  const limite = [tope('huecos_despacio_pct_max'), tope('huecos_normal_pct_max'), tope('huecos_deprisa_pct_max')], abrirMax = tope('huecos_fotos_al_abrir_ms_max'), res = {};
  const mal = r => r.error || r.abrir > abrirMax || r.pct.some((x, i) => x > limite[i]) || r.vacia.some((x, i) => x > limite[i]), una = async k => { try { return await medir(k, datos); } catch (e) { return { error: String(e).split('\n')[0].slice(0, 160) + queLlego() }; } };
  const cola = Object.keys(PANTALLAS).filter(k => !SOLO.length || SOLO.includes('pantallas') || SOLO.includes(k)), trabajar = async () => { for (let k; (k = cola.shift());) res[k] = await una(k); };
  await Promise.all([trabajar(), trabajar()]);      // dos a la vez: con más, el procesador falsea la medida
  const fallos = [];
  for (const k of Object.keys(PANTALLAS)) { let r = res[k]; if (!r) continue; if (mal(r)) r = await una(k);      // un pico de la máquina no se repite; un fallo de verdad, sí
    console.log(k.padEnd(17), r.error || `fotos al abrir ${String(r.abrir).padStart(4)} ms · sin pintar al bajar: ${r.pct.map((x, i) => `${x} % a ${VELOCIDADES[i]} px/s`).join(' · ')} · pantalla vacía ${r.vacia.join(' · ')} %`); if (mal(r)) { fallos.push(k); (r.tarde || []).forEach(x => console.log('    tarde:', x)); } }
  // La potencia de la máquina, con la misma cuenta que hace Lighthouse (unir textos durante medio segundo): con el mismo código las cuatro listas largas dieron de 19 a 51 fotogramas/s
  // según la que tocó (27 y 28-dic). Solo se escribe, para saber si un rojo es de la web o de la máquina; no cambia ningún tope
  if (!SOLO.length || SOLO.includes('larga')) { const p = await b.newPage(); console.log('potencia de la máquina', await p.evaluate(() => { const t = performance.now(); let n = 0; while (performance.now() - t < 500) { let s = ''; for (let i = 0; i < 1e4; i++) s += 'a'; n += s.length === 1 ? 0 : 1; } return Math.round(n / ((performance.now() - t) / 1000)); })); await p.close(); }
  if (!SOLO.length || SOLO.includes('larga')) for (const [vista, ancho] of [['rejilla', 412], ['tabla', 412], ['rejilla', 1280], ['tabla', 1280]]) {
    const una = async () => { try { return await larga(vista, ancho); } catch (e) { return { error: String(e).split('\n')[0].slice(0, 160) + queLlego() }; } }, mal = r => r.error || r.fps < tope('lista_larga_fps_min') || r.volver > tope('lista_larga_volver_ms_max') || r.salto > 4;
    // hasta tres veces: aquí dos tercios del tiempo son dibujar sin tarjeta gráfica, y la máquina que toca cada noche va un cuarto más deprisa o más despacio (28 y 38 con la misma web; 27-dic). El mínimo no cambia
    let r = await una(); for (let i = 0; i < 2 && mal(r); i++) r = await una(); const k = `1.500 discos, ${vista} a ${ancho} px`;
    console.log(k, r.error || `${r.fps} fotogramas/s al bajar · volver a la lista ${r.volver} ms · se mueve ${r.salto} px`); if (mal(r)) fallos.push(k);
  }
  // N9.637 (mensaje 546): bajar 20 s seguidos con el dedo por una familia entera, contando TODAS las portadas, también las que están en Deezer. Los tramos cortos de arriba no lo veían: a partir de los 8 s faltaban 4–7 de cada 10
  if (!SOLO.length || SOLO.includes('seguido')) {
    const seguido = async lento => { const ctx = await b.newContext({ viewport: { width: 412, height: 830 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', ignoreHTTPSErrors: true });
      try { await ctx.addInitScript(INSTRUMENTO); const p = await ctx.newPage(), c = await ctx.newCDPSession(p); await c.send('Network.enable');
        // solo se retienen las de Deezer. Con `ctx.route` Playwright apaga la caché de todo: las nuestras, ya preparadas, se bajaban otra vez al enseñarlas (1.333 pedidas en lugar de 834; 27-dic)
        if (lento) { c.on('Fetch.requestPaused', e => setTimeout(() => c.send('Fetch.continueRequest', { requestId: e.requestId }).catch(() => {}), lento)); await c.send('Fetch.enable', { patterns: [{ urlPattern: '*dzcdn.net/*' }, { urlPattern: '*deezer.com/*' }] }); }
        const suyas = new Map(), dice = { pedidas: 0, llegadas: 0 }; c.on('Network.requestWillBeSent', e => { if (/\/portadas-\d{4}\//.test(e.request.url)) { suyas.set(e.requestId, 1); dice.pedidas++; } });      // qué contesta el sitio de nuestras portadas: si se calla, no es la web
        c.on('Network.responseReceived', e => { if (suyas.has(e.requestId)) dice[e.response.status] = (dice[e.response.status] || 0) + 1; }); c.on('Network.loadingFinished', e => { if (suyas.has(e.requestId)) dice.llegadas++; }); c.on('Network.loadingFailed', e => { if (suyas.has(e.requestId)) dice[e.errorText || 'cortada'] = (dice[e.errorText || 'cortada'] || 0) + 1; });
        await c.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 5e6, uploadThroughput: 5e5 }); await c.send('Emulation.setCPUThrottlingRate', { rate: 3 });
        await p.goto(URL_BASE + '?familia=country&desde=', { waitUntil: 'commit' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido .tarjeta'), null, { timeout: 30000 }); await p.waitForTimeout(1500);
        const res = await p.evaluate(nuestras => new Promise(ok => { const t0 = performance.now(), tramos = [], vacia = []; const porque = { 'sin pedir': 0, 'sin llegar': 0, 'sin pintar': 0 }; let v = 0, ult = t0, sig = 0, ts = t0, vistas = 0, faltan = 0, n = 0, sin = 0;
          const paso = now => { const dt = Math.min(100, now - ult); ult = now; if (now > sig) { v = Math.min(v + 7000, 11000); sig = now + 700; } v *= Math.exp(-dt / 900); scrollTo({ top: scrollY + v * dt / 1000, behavior: 'instant' });      // un empujón del dedo cada 0,7 s, que se va frenando
            const f = [...document.querySelectorAll('#contenido img')].slice(-900).filter(i => { const r = i.getBoundingClientRect(); return r.width > 20 && r.top < innerHeight && r.bottom > 0 && !(nuestras && /dzcdn|deezer/.test(__de(i))); }); vistas += f.length; n++; if (__vacio() > .25) sin++; const no = f.filter(i => !__hecha(i)); faltan += no.length; for (const i of no) porque[i.loading === 'lazy' || !i.src ? 'sin pedir' : i.complete ? 'sin pintar' : 'sin llegar']++;
            if (now - ts > 4000) { tramos.push(Math.round(100 * faltan / (vistas || 1))); vacia.push(Math.round(100 * sin / n)); vistas = faltan = n = sin = 0; ts = now; } if (now - t0 < 20100) requestAnimationFrame(paso); else ok({ tramos, vacia, porque, discos: Math.max(document.querySelectorAll('#contenido .tarjeta').length, +document.querySelector('.renglon')?.ariaSetSize || 0) }); }; requestAnimationFrame(paso); }), !!lento); return { ...res, dice };
      } catch (e) { return { error: String(e).split('\n')[0].slice(0, 160) + queLlego() }; } finally { await ctx.close(); } };
    const mal = r => r.error || r.discos < 500 || [...r.tramos, ...r.vacia].some(x => x > tope('huecos_seguido_pct_max')); 
    // El sitio de las portadas (GitHub Pages) deja a veces de contestar a la máquina de las pruebas tras miles de fotos: pedidas y ninguna llega (27-dic, dos ejecuciones de doce, una con la web de antes).
    // Entonces se dice, se espera un minuto y se repite; el tope es el mismo y, si sigue faltando, falla
    const repetir = async lento => { let r = await seguido(lento); for (let n = 0; n < 3 && mal(r); n++) { const sin = r.dice ? r.dice.pedidas - r.dice.llegadas : 0; if (n && sin <= 100) break;
      if (sin > 100) { console.log(`    ${r.dice.pedidas} portadas pedidas y ${r.dice.llegadas} llegadas: su sitio no contesta; se repite en un minuto (${JSON.stringify(r.tramos)})`); await new Promise(ok => setTimeout(ok, 60000)); } r = await seguido(lento); } return r; };
    let r = await repetir();
    console.log('20 s seguidos    ', r.error || `Country, todas las fechas (${r.discos} discos): sin pintar cada 4 s ${r.tramos.join(' · ')} %, pantalla vacía ${r.vacia.join(' · ')} % (${JSON.stringify({ ...r.porque, ...r.dice })})`); if (mal(r)) fallos.push('20 s seguidos');
    // Deezer tarda 1,5 s por foto: las suyas pueden faltar, las nuestras no. Compartían los huecos de descarga y faltaba hasta el 30 % (27-dic)
    r = await repetir(1500); console.log('Deezer lento     ', r.error || `Country, solo las nuestras: sin pintar cada 4 s ${r.tramos.join(' · ')} %, pantalla vacía ${r.vacia.join(' · ')} % (${JSON.stringify({ ...r.porque, ...r.dice })})`); if (mal(r)) fallos.push('Deezer lento');
  }
  // Mensaje 719, 2-ene: bajar tres segundos a 9.000 px/s y parar. Las cuentas de arriba solo miran mientras se mueve; al parar, las portadas de delante esperaban detrás de todas las que se habían pasado (1,3-2,8 s)
  if (!SOLO.length || SOLO.includes('parar')) for (const [nombre, ruta] of [['portada', ''], ['familia', '?familia=country'], ['un género', '?sub=doom-metal']]) {
    const parar = async () => { const ctx = await b.newContext({ viewport: { width: 412, height: 830 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', ignoreHTTPSErrors: true });
      try { await ctx.addInitScript(INSTRUMENTO); const p = await ctx.newPage(), c = await ctx.newCDPSession(p); await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 2.5e6, uploadThroughput: 5e5 }); await c.send('Emulation.setCPUThrottlingRate', { rate: 3 });
        await p.goto(URL_BASE + ruta, { waitUntil: 'commit' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido .tarjeta'), null, { timeout: 30000 }); await p.waitForTimeout(3000);
        return await p.evaluate(() => new Promise(ok => { const y0 = scrollY, t0 = performance.now(); let t1 = 0; const f = () => { const t = performance.now() - t0; if (t < 3000) scrollTo({ top: y0 + 9 * t, behavior: 'instant' }); else { t1 ||= performance.now(); const v = __fotos(), ms = Math.round(performance.now() - t1); if (v.length && v.every(__hecha) || ms > 9000) return ok({ ms, fotos: v.length, bajo: Math.round(scrollY - y0) }); } requestAnimationFrame(f); }; f(); }));
      } catch (e) { return { error: String(e).split('\n')[0].slice(0, 160) + queLlego() }; } finally { await ctx.close(); } };
    const mal = r => r.error || r.bajo < 15000 || r.ms > tope('huecos_al_parar_ms_max'); let r = await parar(); for (let i = 0; i < 2 && mal(r); i++) { const o = await parar(); if (r.error || o.ms < r.ms) r = o; }
    console.log(`al parar          ${nombre.padEnd(9)}`, r.error || `las ${r.fotos} portadas que se ven, en ${r.ms} ms tras bajar ${r.bajo} px a 9.000 px/s`); if (mal(r)) fallos.push('al parar: ' + nombre);
  }
  // N9.705 (mensaje 719): cuánto se para el móvil mientras se baja con el dedo. Las fotos habían llegado y las cuentas de arriba daban 0 %, pero en un Android de verdad no daba tiempo a dibujarlas: nuestro
  // código ocupaba el procesador. Se suman las pausas de más de 50 ms (Long Tasks, la medida del navegador) en doce pasadas del dedo, con el procesador 6 veces más lento. Mejor de tres: un pico es de la máquina
  if (!SOLO.length || SOLO.includes('pausas')) for (const [nombre, ruta] of [['portada', ''], ['familia', '?familia=country'], ['tabla', '?desde=2026-01-01']]) {
    const pausas = async () => { const ctx = await b.newContext({ viewport: { width: 412, height: 830 }, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true, locale: 'es-ES', ignoreHTTPSErrors: true });
      try { await ctx.addInitScript(t => { localStorage.setItem('nd:estilo', '"fanzine"'); if (t) localStorage.setItem('nd:vista', '"tabla"'); }, nombre === 'tabla');
        const p = await ctx.newPage(), c = await ctx.newCDPSession(p), toca = (type, y) => c.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: 404, y }] }); await p.goto(URL_BASE + ruta, { waitUntil: 'commit' });
        await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido [data-id]'), null, { timeout: 30000 }); await p.waitForTimeout(3000);
        await c.send('Emulation.setCPUThrottlingRate', { rate: 6 }); await p.evaluate(() => { window.__l = []; new PerformanceObserver(l => __l.push(...l.getEntries().map(e => e.duration))).observe({ type: 'longtask' }); });
        for (let i = 0; i < 12; i++) { await toca('touchStart', 640); for (let k = 1; k <= 8; k++) { await toca('touchMove', 640 - 36 * k); await new Promise(r => setTimeout(r, 16)); } await toca('touchEnd'); await p.waitForTimeout(450); }
        return await p.evaluate(() => ({ suma: Math.round(__l.reduce((a, x) => a + x, 0)), peor: Math.round(Math.max(0, ...__l)), bajo: Math.round(scrollY) }));
      } catch (e) { return { error: String(e).split('\n')[0].slice(0, 160) + queLlego() }; } finally { await ctx.close(); } };
    const mal = r => r.error || r.bajo < 2000 || r.suma > tope('pausas_al_bajar_ms_max'); let r = await pausas(); for (let i = 0; i < 2 && mal(r); i++) { const o = await pausas(); if (r.error || o.suma < r.suma) r = o; }
    console.log(`pausas al bajar   ${nombre.padEnd(8)}`, r.error || `${r.suma} ms parada en doce pasadas del dedo (la más larga, ${r.peor}) · bajó ${r.bajo} px`); if (mal(r)) fallos.push('pausas al bajar: ' + nombre);
  }
  await b.close(); console.log(fallos.length ? `NO CUMPLE: ${fallos.join(', ')} (topes en data/presupuesto_rendimiento.yaml)` : 'Ninguna pantalla enseña huecos'); process.exit(fallos.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
