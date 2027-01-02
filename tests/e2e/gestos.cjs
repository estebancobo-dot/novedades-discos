// Mensajes 667 a 672: lo que se nota con el dedo y las demás pruebas no veían, porque movían la página por programa y solo miraban si cada foto había llegado.
//   entrada: la primera pantalla sale entera (cabecera, pestañas, título, textos) en el primer dibujo y nada se mueve después · tira: no crece mientras se arrastra y se para donde la deja el dedo
//   final: el final de una lista es el de verdad (mensaje 678)
//   deprisa: bajando y subiendo de golpe por country de todos los años, la página no cambia de alto ni se queda en blanco · fotos: una foto sin guardar no espera al programa de guardado (sw.js)
// Uso:  node tests/e2e/gestos.cjs [carpeta=site | https://la-web-publicada/]      Topes: data/presupuesto_rendimiento.yaml, claves gestos_*
const { chromium } = require('playwright');
const { loQueNoLlega } = require('./fotos_locales.cjs');
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const PUBLICADA = /^https?:/.test(process.argv[2] || '') && process.argv[2].replace(/\/?$/, '/'), raiz = path.resolve(!PUBLICADA && process.argv[2] || path.join(__dirname, '../../site'));
const yaml = fs.readFileSync(path.join(__dirname, '../../data/presupuesto_rendimiento.yaml'), 'utf8'), tope = k => +yaml.match(new RegExp(`^${k}:\\s*([\\d.]+)`, 'm'))[1];
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.avif': 'image/avif', '.woff2': 'font/woff2' };
const servidor = http.createServer((q, r) => { let f = path.join(raiz, decodeURIComponent(new URL(q.url, 'http://x').pathname)); if (f.endsWith('/')) f += 'index.html';
  fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600', ...(e ? {} : { 'content-encoding': 'gzip' }) }); r.end(e ? '' : zlib.gzipSync(b, { level: 1 })); }); });
let queLlego = () => '';
const fallos = [], comprobar = (ok, texto) => { console.log(`${ok ? '  bien ' : '  FALLA'} ${texto}${ok ? '' : queLlego()}`); if (!ok) fallos.push(texto); };
const espera = ms => new Promise(ok => setTimeout(ok, ms));
// un dedo de verdad: baja, se mueve en `pasos` toques y se levanta; así la página sigue sola con su inercia
async function dedo(c, x0, y0, x1, y1, pasos = 6) {
  const t = (type, x, y) => c.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
  await t('touchStart', x0, y0);
  for (let i = 1; i <= pasos; i++) { await t('touchMove', x0 + (x1 - x0) * i / pasos, y0 + (y1 - y0) * i / pasos); await espera(12); }
  await t('touchEnd');
}
const MIRAR = () => {
  window.__saltos = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) __saltos += e.value; }).observe({ type: 'layout-shift', buffered: true });
  // cómo está la página la primera vez que se dibuja: lo que falte ahí es lo que aparece «a cachos»
  const foto = () => { const s = q => (document.querySelector(q)?.textContent || '').replace(/\s/g, ''), v = document.querySelector('.previa .tarjeta[data-dias] , #contenido .tarjeta');
    window.__entrada = { pestanas: document.querySelectorAll('#familias button').length, titulo: s('#contenido h2 > span').length, disco: s('#contenido .t-titulo').length, fecha: s('#contenido .t-fecha-res').length,
      vinilo: !!v && !!v.querySelector('img') && !!v.querySelector('.vacia:not(.tono)'), barra: !!document.querySelector('.secciones') }; };
  requestAnimationFrame(function f() { document.body && getComputedStyle(document.body).display !== 'none' && document.querySelector('.secciones') ? foto() : requestAnimationFrame(f); });
};
(async () => {
  await new Promise(ok => servidor.listen(0, ok)); const URL_BASE = PUBLICADA || `http://localhost:${servidor.address().port}/`, b = await chromium.launch(); queLlego = loQueNoLlega(b);
  const PUNTO = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
  const nueva = async (ls = {}, idioma = 'es-ES', sinFotos = false) => {
    const ctx = await b.newContext({ viewport: { width: 412, height: 830 }, deviceScaleFactor: 1.5, isMobile: true, hasTouch: true, locale: idioma, ignoreHTTPSErrors: true, ...(sinFotos ? { serviceWorkers: 'block' } : {}) });
    // estos recorridos no miran las fotos (las mira huecos.cjs): eran miles de peticiones y GitHub Pages dejaba de contestar a la máquina (429; 27 y 28-dic)
    if (sinFotos) await ctx.route('**/*', r => r.request().resourceType() === 'image' ? r.fulfill({ body: PUNTO, contentType: 'image/png' }) : r.fallback());
    await ctx.addInitScript(MIRAR); await ctx.addInitScript(o => { for (const [k, v] of Object.entries(o)) localStorage.setItem(k, JSON.stringify(v)); }, ls);
    const p = await ctx.newPage(); return { ctx, p, c: await ctx.newCDPSession(p) };
  };
  const lista = p => p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido .tarjeta, #contenido tbody tr'), null, { timeout: 30000 });
  try {
    for (const idioma of ['es-ES', 'en-US']) {
      const { ctx, p, c } = await nueva({}, idioma); console.log(`entrada (${idioma})`); await c.send('Emulation.setCPUThrottlingRate', { rate: 4 });
      await p.goto(URL_BASE, { waitUntil: 'commit' }); await lista(p); await p.waitForTimeout(1500);
      const { e, s } = await p.evaluate(() => ({ e: __entrada, s: __saltos }));
      comprobar(e.pestanas > 3 && e.titulo > 3 && e.disco && e.fecha && e.barra, `al primer dibujo están las pestañas, el título, el disco y su fecha (${JSON.stringify(e)})`);
      comprobar(!e.vinilo, 'el hueco de una foto que está de camino no es un vinilo'); comprobar(s <= tope('gestos_salto_entrada_max'), `nada se mueve al completarse (${s.toFixed(4)})`);
      await ctx.close();
    }
    { const { ctx, p, c } = await nueva(); console.log('tira horizontal'); await p.goto(URL_BASE); await lista(p);
      // una semana de tres discos cabe entera y no hay nada que arrastrar (1-ene): la primera tira de discos que se sale de la pantalla
      await p.evaluate(() => [...document.querySelectorAll('#contenido .carril:not(.sellos-carril)')].find(x => x.scrollWidth - x.clientWidth > 130)?.setAttribute('data-tira', ''));
      comprobar(await p.$('[data-tira]'), 'hay una tira de discos que se puede arrastrar');
      for (const q of ['[data-tira]', '.sellos-carril']) {
        if (!await p.$(q)) continue;
        await p.evaluate(q => document.querySelector(q).scrollIntoView({ block: 'center', behavior: 'instant' }), q); await p.waitForTimeout(1100);
        const m = () => p.evaluate(q => { const x = document.querySelector(q), r = x.getBoundingClientRect(); return { ancho: x.scrollWidth, x: x.scrollLeft, y: r.top + r.height / 2 }; }, q), a = await m();
        // despacio y parando antes de levantar el dedo: sin inercia, la tira se queda donde está el dedo; con «imán» se iba sola al borde del disco siguiente
        const t = (type, x) => c.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y: a.y }] });
        await t('touchStart', 300); for (let i = 1; i <= 12; i++) { await t('touchMove', 300 - 10 * i); await espera(16); } await espera(250); const conDedo = (await m()).x; await t('touchEnd'); await p.waitForTimeout(700);
        const d = await m(); comprobar(d.ancho === a.ancho, `${q}: no crece mientras se arrastra (${a.ancho} → ${d.ancho})`); comprobar(d.x > 60 && Math.abs(d.x - conDedo) <= 3, `${q}: se queda donde la deja el dedo (${conDedo} → ${d.x})`);
      }
      await ctx.close(); }
    // dónde empiezan los discos que aún no se han bajado y cuántos son: en la lista por filas (N9.706) lo dicen sus filas sin datos; en las demás, el final de lo escrito (#mas)
    const FALTA = () => { const L = typeof laLista === 'function' && laLista();
      window.__falta = () => { const i = L ? L.filas.findIndex(f => !f.ds) : -1, m = document.querySelector('#mas'); return L ? (i < 0 ? NaN : L.caja.getBoundingClientRect().top + L.v.measurementsCache[i].start) : m ? m.getBoundingClientRect().top : NaN; };
      window.__faltan = () => L ? L.filas.reduce((s, f) => s + (f.ds ? 0 : f.n), 0) : +(document.querySelector('#mas')?.dataset.faltan || 0);
      // lo que se ve de la lista por filas sin ninguna fila puesta
      window.__vacio = () => { if (!L) return false; const c = L.caja.getBoundingClientRect(); let y = Math.max(0, c.top); const fin = Math.min(innerHeight, c.bottom); for (const f of document.querySelectorAll('.renglon')) { const q = f.getBoundingClientRect(); if (q.bottom <= y) continue; if (q.top > y + 30) break; y = q.bottom; } return y < fin - 30; }; };
    for (const [estilo, tema, vista] of [['revista', 'light', 'grande'], ['vinilo', 'dark', 'rejilla'], ['escenario', 'dark', 'lista'], ['fanzine', 'light', 'tabla']]) {
      const { ctx, p, c } = await nueva({ 'nd:estilo': estilo, 'nd:tema': tema, 'nd:vista': vista }, 'es-ES', estilo !== 'revista'); console.log(`country, todos los años, deprisa (${estilo}, ${tema}, ${vista})`);
      // los discos de otro año llegan siempre con el dedo en marcha: con ellos entran los títulos de sus meses y la página cambiaba 1.100 px de golpe; sin forzarlo salía una vez de cada muchas (28-dic)
      let soltar, pedidos = 0; const orden = new Promise(ok => { soltar = ok; }); await ctx.route(/data\/genero\/.*-20\d\d\.json/, async r => { pedidos++; await orden; await r.continue().catch(() => 0); });
      await p.goto(URL_BASE + '?familia=country&desde='); await lista(p); await c.send('Emulation.setCPUThrottlingRate', { rate: 3 });
      for (let i = 0; i < 6; i++) { await dedo(c, 200, 700, 200, 150); await p.waitForTimeout(260); } await p.waitForTimeout(1500); await p.evaluate(FALTA);
      // cerca de donde se piden. La lista sale con lo primero que llega y crece al acercarse al final: hay que acercarse otra vez hasta que el final sea ya el de los años que faltan (2-ene). Si la inercia la ha pasado de largo, se vuelve: llenarse el sitio vacío no es que los discos salten
      for (let i = 0; i < 6 && await p.evaluate(() => Math.abs(__falta() - 4500) > 1500); i++) { await p.evaluate(() => scrollTo({ top: scrollY + __falta() - 5000, behavior: 'instant' })); await p.waitForTimeout(1500); }
      await p.evaluate(() => { __saltos = 0; const d = document.scrollingElement; let antes = d.scrollHeight; window.__encoge = 0; window.__blanco = 0; window.__cuadros = 0; window.__sigue = true;
        requestAnimationFrame(function f() { const h = d.scrollHeight; if (Math.abs(h - antes) > 1) __encoge++; antes = h; __cuadros++;
          // trozos a menos de tres pantallas que el navegador puede soltar: vuelve a dibujarlos cuando ya se ven y la pantalla se queda en blanco (hasta el 90 % de un fotograma, medido grabándola)
          if ([...document.querySelectorAll('.trozo')].some(x => { const r = x.getBoundingClientRect(); return r.bottom > -3 * innerHeight && r.top < 4 * innerHeight && getComputedStyle(x).contentVisibility === 'auto'; }) || window.__vacio?.()) __blanco++;
          if (__sigue) requestAnimationFrame(f); }); });
      const faltan = () => p.evaluate(() => __faltan()), antes = await faltan(); soltar();
      for (let i = 0; i < 4; i++) { await dedo(c, 200, 150, 200, 750, 4); await p.waitForTimeout(200); } for (let i = 0; i < 4; i++) { await dedo(c, 200, 700, 200, 120, 4); await p.waitForTimeout(200); }
      for (let i = 0; i < 20 && await faltan() === antes; i++) { await dedo(c, 200, i % 2 ? 700 : 150, 200, i % 2 ? 150 : 700, 4); await p.waitForTimeout(700); } await p.waitForTimeout(500);
      comprobar(pedidos > 0 && await faltan() < antes, `llegan discos de otro año mientras se mueve (faltaban ${antes}, ahora ${await faltan()})`);
      const r = await p.evaluate(() => { __sigue = false; return { encoge: __encoge, blanco: Math.round(100 * __blanco / __cuadros), saltos: __saltos, medidos: document.querySelectorAll('.trozo.medido').length }; });
      comprobar(r.encoge <= tope('gestos_encoge_max'), `la página no cambia de alto mientras se mueve (${r.encoge} veces)`); comprobar(r.blanco <= tope('gestos_blanco_pct_max'), `lo que se va a ver ya está dibujado (${r.blanco} % de los fotogramas con algo por dibujar cerca)`);
      comprobar(r.saltos <= tope('gestos_salto_scroll_max'), `los discos no saltan de sitio (${r.saltos.toFixed(3)})`); await ctx.close();
    }
    // mensaje 672: la tabla y la lista siguen solas hasta el final, en orden y sin enseñar un botón; el panel no da un número de discos que no es
    await Promise.all(['tabla', 'lista'].map(async vista => { const { ctx, p } = await nueva({ 'nd:vista': vista, 'nd:estilo': 'fanzine' }, 'es-ES', true); await p.goto(URL_BASE + '?familia=country&desde='); await lista(p); await p.waitForTimeout(800);
      const r = await p.evaluate(async () => { const fila = document.querySelector('#contenido .tarjeta, #contenido tbody tr'), foto = fila.querySelector('img, .vacia').getBoundingClientRect(), aire = fila.getBoundingClientRect().height - foto.height, boton = document.querySelector('#mas'), color = boton && getComputedStyle(boton).color;
        // de golpe a la mitad: se queda ahí; lo que entra por encima de la rueda no arrastra la página
        scrollTo(0, 9000); await new Promise(ok => setTimeout(ok, 500)); scrollTo(0, 9000); await new Promise(ok => setTimeout(ok, 900)); const arrastra = Math.abs(scrollY - 9000);
        for (let i = 0; i < 160 && document.querySelector('#mas'); i++) { scrollTo(0, 1e7); await new Promise(ok => setTimeout(ok, 120)); }
        const ids = idsLista(), f = ids.map(i => POR_ID[i].fecha.slice(0, 7)).filter((_, i) => POR_ID[ids[i]].fecha <= HOY);
        return { aire, color, arrastra, n: ids.length, total: +document.querySelector('.b-n').textContent.replace(/\D/g, ''), orden: f.every((x, i) => !i || x <= f[i - 1]) }; });
      comprobar(!r.color || r.color === 'rgba(0, 0, 0, 0)', `${vista}: mientras llega lo siguiente no hay botón a la vista`); comprobar(r.n === r.total && r.n > 1000 && r.orden, `${vista}: llega sola hasta el último disco, en orden (${r.n} de ${r.total})`);
      comprobar(r.arrastra < 30, `${vista}: al cargar más, la página no se mueve sola (${r.arrastra} px)`); comprobar(r.aire >= 14, `${vista}: las filas no van pegadas (${Math.round(r.aire)} px de aire)`); await ctx.close(); }));
    // mensaje 678: el final de una lista es el final. En los 4 estilos y las 4 vistas: mide lo suyo desde que se abre, el pie solo sale debajo del último disco, están todos y de un salto nunca se ve en blanco
    { console.log('el final es el final (4 estilos × 4 vistas)'); const casos = ['revista', 'vinilo', 'escenario', 'fanzine'].flatMap(e => ['rejilla', 'lista', 'tabla', 'grande'].map(v => [e, v]));
      const uno = async () => { for (let x; (x = casos.shift());) { const [estilo, vista] = x, { ctx, p } = await nueva({ 'nd:estilo': estilo, 'nd:vista': vista }, 'es-ES', true); await p.goto(URL_BASE + '?familia=country'); await lista(p); await p.waitForTimeout(600); await p.evaluate(FALTA);
        const r = await p.evaluate(async () => { const quedan = () => document.querySelector('#mas') || typeof laLista === 'function' && laLista() && !laLista().filas.at(-1).ds, h = document.documentElement, pie = document.querySelector('footer'), cuadro = () => new Promise(requestAnimationFrame), t0 = performance.now(), o = { abre: h.scrollHeight, falso: 0, blanco: 0 };
          const seVe = () => { const r = pie.getBoundingClientRect(); return getComputedStyle(pie).visibility === 'visible' && r.top < innerHeight && r.bottom > 0; };
          for (;;) { scrollTo(0, 1e9); await cuadro(); if (seVe() && document.querySelector('#mas')) o.falso++; if (!quedan() && scrollY + innerHeight >= h.scrollHeight - 2) break; if (performance.now() - t0 > 20000) { o.sinFin = true; break; } }
          o.fin = h.scrollHeight; o.ms = Math.round(performance.now() - t0); const ids = idsLista(), ult = ids.at(-1), c = [...document.querySelectorAll('#contenido [data-id]')].filter(x => x.dataset.id === ult).at(-1); o.n = ids.length; o.total = DATOS.discos.filter(d => pasa(d)).length;
          o.junto = !!c && pie.getBoundingClientRect().top - c.getBoundingClientRect().bottom < 160;
          for (const s of [-1, 1]) for (let i = 1; i < 40; i++) { scrollTo(0, (s < 0 ? 40 - i : i) / 40 * (h.scrollHeight - innerHeight)); await cuadro(); if (![200, 400, 600].some(y => document.elementFromPoint(innerWidth / 4, y)?.closest('[data-id], tr, h2, h3, .renglon .tarjeta')) || __vacio()) o.blanco++; }
          // por filas, de un salto al final solo se baja el último año: después de pasar por toda la lista están los discos de todos
          const L = typeof laLista === 'function' && laLista(); if (L) { for (const t = performance.now(); L.filas.some(f => !f.ds) && performance.now() - t < 15000;) { scrollBy(0, __falta() - 300); await new Promise(ok => setTimeout(ok, 100)); } o.n = idsLista().length; o.total = L.discos; if (o.total !== +document.querySelector('.b-n')?.textContent.replace(/\D/g, '')) o.falso++; }
          return o; });
        const dif = Math.round(100 * Math.abs(r.fin - r.abre) / r.fin);
        comprobar(!r.sinFin && !r.falso && r.n === r.total && r.n > 1000 && r.junto && !r.blanco && dif <= 15, `${estilo}, ${vista}: ${r.n} de ${r.total} discos, al final en ${r.ms} ms, ${r.falso} finales falsos, ${r.blanco} saltos en blanco, el alto al abrir difiere un ${dif} %`); await ctx.close(); } };
      await Promise.all([uno(), uno(), uno(), uno()]); }
    // mensaje 675: sin límite de fechas: la portada sigue sola, semana a semana y enteras, hasta el primer disco; también después de abrir un género (que trae años a medias)
    { const { ctx, p } = await nueva(); console.log('portada, hasta el fondo'); await p.goto(URL_BASE + '?familia=country'); await lista(p); await p.evaluate(() => irSeccion('novedades', {})); await p.waitForTimeout(800);
      const r = await p.evaluate(async () => { const t0 = performance.now(); while (performance.now() - t0 < 60000) { const s = document.querySelector('.semana-falta, .semana.hueco'); if (!s) break; s.scrollIntoView(); await new Promise(ok => setTimeout(ok, 50)); }
        // de una semana antigua solo llegan los discos que se ven (data/semanas); los demás los cuenta su botón. Se compara con los datos enteros, que se bajan después
        const semanas = [...document.querySelectorAll('[data-seccion="recientes"] > .semana')].map(s => { const n = new Set([...s.querySelectorAll('[data-id]')].map(x => x.dataset.id)); for (const c of s.querySelectorAll('template')) for (const x of c.content.querySelectorAll('[data-id]')) n.add(x.dataset.id);
          return { k: JSON.parse(s.querySelector('.ver-todo').dataset.ver).desde, n: n.size + +(s.querySelector('.menos-conocidos')?.textContent.replace(/\D/g, '') || 0) }; });
        await cargarCompleto(); const porSemana = new Map(); for (const d of DATOS.discos) { const k = lunes(d.fecha); if (d.fecha <= HOY) porSemana.set(k, (porSemana.get(k) || 0) + 1); }
        return { n: semanas.length, orden: semanas.every((x, i) => !i || x.k < semanas[i - 1].k), ultima: semanas.at(-1).k, primera: [...porSemana.keys()].sort()[0], mal: semanas.filter(x => x.n !== porSemana.get(x.k)).length, faltan: [...porSemana.keys()].filter(k => k < semanas[0].k && !semanas.some(x => x.k === k)).length, todos: DATOS.discos.length === DATOS.total }; });
      comprobar(r.n > 90 && r.orden && r.ultima === r.primera && r.todos && !r.faltan, `la portada llega sola a la primera semana (${r.n} semanas, hasta ${r.ultima}; la primera es ${r.primera})`); comprobar(!r.mal, `cada semana dice cuántos discos tiene y son los que son (${r.mal} mal)`); await ctx.close(); }
    { const { ctx, p } = await nueva(); console.log('panel de filtros'); await p.route('**/data/{anio,mes,genero}/*', async r => { await espera(1500); await r.continue(); }); await p.goto(URL_BASE + '?familia=country&desde='); await lista(p);
      const r = await p.evaluate(async () => { const n = () => document.querySelector('#numResultados')?.textContent; document.querySelector('#abrirFiltros').click(); const vistos = new Set(); const t0 = performance.now(); while (performance.now() - t0 < 9000) { vistos.add(n()); if (/\d/.test(n()) && !necesitaCompleto()) break; await new Promise(ok => setTimeout(ok, 50)); }
        return { vistos: [...vistos], real: FMT.num.format(DATOS.discos.filter(d => pasa(d)).length) }; });
      comprobar(r.vistos.filter(x => /\d/.test(x)).every(x => x === r.real) && r.vistos.includes(r.real), `el botón solo enseña el número bueno (${r.vistos.join(' → ')}; hay ${r.real})`); await ctx.close(); }
    { const { ctx, p } = await nueva(); console.log('fotos, con el guardado puesto'); await p.goto(URL_BASE); await lista(p);
      const puesto = await p.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 15000 }).then(() => true, () => false); comprobar(puesto, 'el programa de guardado se pone solo antes de 15 s');
      const ruta = await p.evaluate(async () => { const x = await caches.open('portadas-v1'), u = location.origin + '/portadas-2026/prueba.png';
        const b = await (await fetch('icono-192.png')).blob(); await x.put(u, new Response(b, { headers: { 'content-type': 'image/png' } }));
        const img = u => new Promise(ok => { const i = new Image(); i.onload = () => ok(true); i.onerror = () => ok(false); i.src = u; });
        return { guardada: await img(u), sin: (await img(location.origin + '/portadas-2026/no-esta.png'), performance.getEntriesByName(location.origin + '/portadas-2026/no-esta.png')[0]?.workerFinalRouterSource ?? null, performance.getEntriesByName(u)[0]?.workerFinalRouterSource ?? null) }; });
      comprobar(ruta.guardada, 'una foto guardada sale de lo guardado sin pedirla a la red'); console.log(`    camino de la foto guardada: ${ruta.sin}`); await ctx.close(); }
  } finally { await b.close(); servidor.close(); }
  console.log(fallos.length ? `\n${fallos.length} fallos` : '\nTodo bien'); process.exit(fallos.length ? 1 : 0);
})().catch(e => { console.error(e, queLlego()); process.exit(2); });
