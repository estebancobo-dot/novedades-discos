// La web publicada en un Android de verdad: se abre, se baja deprisa con el dedo grabando la pantalla y se abren un disco y su artista. Mensaje 724: hasta ahora se probaba con un
// navegador de ordenador que imita el tamaño de un móvil. Los huecos se cuentan después en los píxeles del vídeo (android_huecos.py), no en lo que dice la página.
// Al lado, los mismos discos y las mismas fotos en una página sin nada de nuestro código: si los huecos salen en las dos, no los pone el código.
//   node tests/e2e/android.cjs <página> <carpeta de salida> [carpeta de la web nueva: se mide detrás de la publicada, en la misma máquina]
const { _android } = require('playwright'), { execFileSync, execFile, spawn } = require('child_process'), fs = require('fs'), http = require('http'), path = require('path'), zlib = require('zlib');
const [, , PAGINA, SALIDA = '/tmp/android', WEB = ''] = process.argv, adb = (...a) => execFileSync('adb', a, { encoding: 'utf8' }), espera = ms => new Promise(r => setTimeout(r, ms));
// Las `causa-…` son la misma lista sin nuestro código y con las fotos servidas desde esta máquina (carpeta FOTOS, una por formato: android_fotos.py), para saber qué es lo que no da tiempo a
// dibujar: sin fotos, con cada formato y con todas ya descomprimidas antes de bajar
const FOTOS = process.env.FOTOS || '', FORMATOS = FOTOS ? fs.readdirSync(FOTOS).filter(x => fs.statSync(path.join(FOTOS, x)).isDirectory()).sort() : [];
const NUEVA = 'http://localhost:8123/novedades-discos/', VISTAS = [['country', '?familia=country', 'revista'], ['fanzine', '?familia=country', 'fanzine'], ['portada', '', 'fanzine']];
const CASOS = [...VISTAS.flatMap(([n, r, e]) => { const par = [[`web-${n}`, PAGINA + r, e], ...WEB ? [[`nueva-${n}`, NUEVA + r, e]] : []]; return process.env.NUEVA_ANTES ? par.reverse() : par; })      // la que va primero encuentra el móvil más frío: en la mitad de las máquinas, la nueva
  , ['sin-codigo', null, ''], ['sin-codigo-tiras', null, ''],      // la segunda, con tiras horizontales como la portada: cada una es una capa aparte que el móvil dibuja por su cuenta (40 capas y el doble de trozos que una lista)
  ...FORMATOS.length ? [['causa-sin-fotos', 'sin', ''], ...FORMATOS.map(f => [`causa-${f}`, f, '']), ["causa-avif-800-descomprimidas", "avif-800", "", true]].map(([n, f, e, d]) => [n, null, e, { formato: f, ya: d }]) : []];
const UN_DISCO = (x, ya, ancho) => `<div class=tarjeta data-id=1>${x.src ? `<img ${ya ? '' : 'loading=lazy '}decoding=async src="${x.src}"${x.srcset ? ` srcset="${x.srcset}" sizes="${ancho}"` : ''}>` : `<div class=l>${(x.t + ' ').repeat(40).slice(0, 300)}</div>`}<p>${x.t}</p></div>`;
const CABEZA = lista => `<!doctype html><meta name=viewport content="width=device-width"><style>html,body{overscroll-behavior-y:none}body{margin:0;font:14px sans-serif}#contenido{${lista}padding:16px}img,.l{width:100%;aspect-ratio:1;display:block;background:#ffd400;overflow:hidden}p{height:56px;margin:6px 0 0;overflow:hidden}h2{margin:0;height:40px;font-size:18px}.t{display:flex;gap:14px;overflow-x:auto;margin:0 -16px;padding:0 16px;scrollbar-width:none}.t>div{flex:0 0 42vw}.b{height:112px;display:grid;place-items:center}button{height:44px;padding:0 22px;border:2px solid #111}</style><div id=contenido>`;
// al tocar un disco, una ficha a pantalla completa con su foto y su texto: lo que tarda en abrirse sin nuestro código
const FICHA = '<dialog id=ficha style="width:100vw;height:100vh;max-width:none;max-height:none;margin:0;border:0;padding:16px;box-sizing:border-box"></dialog><script>document.querySelector("#contenido").onclick=e=>{const d=e.target.closest(".tarjeta");if(!d)return;const f=document.querySelector("#ficha"),i=d.querySelector("img");f.innerHTML=(i?i.outerHTML:"")+("<p>"+d.textContent+"</p>").repeat(20);f.showModal()}</script>';
const sencilla = (l, ya) => `${CABEZA('display:grid;grid-template-columns:1fr 1fr;gap:16px 12px;')}${l.map(x => UN_DISCO(x, ya, '46vw')).join('')}</div>${FICHA}`;
const conTiras = l => `${CABEZA('')}${Array.from({ length: Math.ceil(l.length / 12) }, (_, i) => `<section><h2>Semana ${i + 1}</h2><div class=t>${l.slice(i * 12, i * 12 + 12).map(x => UN_DISCO({ ...x, t: `${x.t.slice(0, 18)}<br>Nov 16 · 8 reseñas<br>8,0` }, false, '42vw')).join('')}</div><div class=b><button>Ver los ${40 + i} menos conocidos</button></div></section>`).join('')}</div>`;
(async () => {
  fs.mkdirSync(SALIDA, { recursive: true }); const [movil] = await _android.devices(); if (!movil) throw new Error('no hay ningún Android'); movil.setDefaultTimeout(60000);
  let pagina = '', discos = []; const servidor = http.createServer((q, r) => { const web = WEB && q.url.startsWith('/novedades-discos/'), f = web ? path.join(WEB, path.normalize(decodeURIComponent(q.url.split('?')[0].slice(17))) + (/\/(\?|$)/.test(q.url) ? 'index.html' : '')) : path.join(FOTOS, path.normalize(q.url));
    if (web) { const t = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', webmanifest: 'application/json', png: 'image/png', svg: 'image/svg+xml', woff2: 'font/woff2' }[path.extname(f).slice(1)] || 'application/octet-stream', hay = fs.existsSync(f);
      r.writeHead(hay ? 200 : 404, { 'content-type': t, 'cache-control': 'max-age=600', 'content-encoding': 'gzip' }); return r.end(zlib.gzipSync(hay ? fs.readFileSync(f) : '')); }
    if (q.url.length > 1 && FOTOS && fs.existsSync(f)) { r.writeHead(200, { 'content-type': `image/${path.extname(f).slice(1).replace('jpg', 'jpeg')}`, 'cache-control': 'max-age=600' }); return r.end(fs.readFileSync(f)); }
    r.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); r.end(pagina); }).listen(8123); adb('reverse', 'tcp:8123', 'tcp:8123');
  const c = await movil.launchBrowser(), p = await c.newPage(), cdp = await c.newCDPSession(p), todo = [];
  const t = (type, y, x = 200) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
  // gestos del sistema, con su inercia: los que da el navegador arrastran y se paran en seco. Todos en una orden: cada `adb` tarda en arrancar
  // Sin parar este programa: también sirve la web nueva y, esperando al dedo, no contestaba; la lista se quedaba sin sus datos justo al bajar y salía peor que la publicada (2-ene)
  const dedo = (veces, de, a, ms, pausa) => new Promise((ok, mal) => execFile('adb', ['shell', `for i in $(seq ${veces}); do input swipe 707 ${de} 707 ${a} ${ms}; sleep ${pausa}; done`], e => e ? mal(e) : ok()));
  // Cada lista se baja tres veces, alternando la publicada, la nueva y la página sin código: con una sola, la misma web dio de −1 a +22 puntos según la máquina y el momento (2-ene). Las fichas y el ritmo a toda prisa, solo la primera
  // La grabadora del propio Chrome, paso a paso. Si no se puede grabar, lo que se medía se hace igual
  const traza = async (n, hace, mas = []) => {
    const ev = [], junta = e => ev.push(...e.value); let va = true; cdp.on('Tracing.dataCollected', junta);
    await cdp.send('Tracing.start', { transferMode: 'ReportEvents', traceConfig: { includedCategories: ['devtools.timeline', 'devtools.timeline.frame', 'cc', 'benchmark', 'toplevel', 'blink.user_timing', 'loading', ...mas], excludedCategories: ['*'] } }).catch(() => { va = false; });
    const r = await hace();
    if (va) { const fin = new Promise(ok => { cdp.once('Tracing.tracingComplete', ok); setTimeout(ok, 30000); }); await cdp.send('Tracing.end').catch(() => 0); await fin; fs.writeFileSync(path.join(SALIDA, `traza-${n}.json.gz`), zlib.gzipSync(JSON.stringify(ev))); }
    cdp.off('Tracing.dataCollected', junta); console.log(`traza ${n}: ${ev.length} sucesos`); return r;
  };
  const unDisco = () => { const e = [...document.querySelectorAll('#contenido .tarjeta[data-id]')].find(x => { const r = x.getBoundingClientRect(); return r.top > 120 && r.top < innerHeight - 200; }), b = e?.getBoundingClientRect(); return b && [b.left + 50, b.top + 50]; };
  const elegidos = CASOS.filter(([n]) => new RegExp(process.env.SOLO || '').test(n)), VUELTAS = +process.env.VUELTAS || 3;
  for (const [nombre, ruta, estilo, causa, vuelta] of Array.from({ length: VUELTAS }, (_, v) => elegidos.filter(x => !v || !x[3]).map(x => [x[0], x[1], x[2], x[3], v + 1])).flat()) {
    if (causa) { const l = causa.formato === 'sin' ? [] : fs.readdirSync(path.join(FOTOS, causa.formato)).map(f => `/${causa.formato}/${f}`); pagina = sencilla(discos.map((d, i) => ({ t: d.t, src: l[i % l.length] })), causa.ya); }
    else if (ruta === null) pagina = (nombre === 'sin-codigo' ? sencilla : conTiras)(discos);
    const url = ruta === null ? 'http://localhost:8123/' : ruta;
    if (estilo) { await p.goto(ruta.split('?')[0]); await p.evaluate(e => localStorage.setItem('nd:estilo', JSON.stringify(e)), estilo); }
    await p.goto(url); await p.waitForSelector('#contenido > *'); await espera(5000);
    if (causa?.ya) await p.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => 0))));
    if (nombre === 'web-country' && vuelta === 1) discos = await p.evaluate(() => DATOS.discos.filter(d => pasa(d) && !esFuturo(d)).sort((a, b) => b.fecha.localeCompare(a.fecha)).map(d => { const x = document.createElement('template'); x.innerHTML = tarjeta(d); const i = x.content.querySelector('img'); return i && { src: i.src, srcset: i.getAttribute('srcset'), t: d.titulo.replace(/[<&]/g, '') }; }).filter(Boolean));
    // lo que dice la página, para compararlo con el vídeo: fotos a la vista sin llegar y ritmo de dibujo
    await p.evaluate(() => { window.__m = { f: [], v: 0, n: 0, sigue: true, r: {} }; let a = performance.now(); (function f() { const t = performance.now(); __m.f.push(t - a); a = t; for (const i of document.querySelectorAll('#contenido img')) { const r = i.getBoundingClientRect(); if (r.top > 2 * innerHeight) break; if (r.width < 60 || r.bottom < 60 || r.top > innerHeight - 60 || r.left > innerWidth) continue; __m.n++; if (!(i.complete && i.naturalWidth)) __m.v++; } const R = __m.r[__m.ritmo]; if (R) { R[0]++; const h = [...document.querySelectorAll('#contenido :is(.hueco, .semana-falta), #mas')].some(x => { const r = x.getBoundingClientRect(); return r.bottom > 60 && r.top < innerHeight - 60; }); if (h) R[1]++; } if (__m.sigue) requestAnimationFrame(f); })(); });
    // dos ritmos, cada uno en su vídeo: como se mira una lista y a toda prisa, bajando y subiendo
    const graba = async (ritmo, gestos) => { const v = `${nombre}-${ritmo}${vuelta > 1 ? `-${vuelta}` : ''}.mp4`, g = spawn('adb', ['shell', 'screenrecord', '--size', '360x800', '--bit-rate', '4000000', '--time-limit', '60', `/sdcard/${v}`]), fin = new Promise(r => g.on('exit', r)); await espera(1500); await p.evaluate(r => { __m.ritmo = r; __m.r[r] = [0, 0, 0]; }, ritmo);
      await gestos(); const y = await p.evaluate(() => { __m.ritmo = ''; return Math.round(scrollY); }); adb('shell', 'pkill -INT screenrecord || true'); await fin; await espera(600); adb('pull', `/sdcard/${v}`, path.join(SALIDA, v)); return y; };
    const abajo = [await graba('normal', async () => { await dedo(12, 1100, 600, 200, .5); await espera(1000); }), vuelta === 1 && await graba('deprisa', async () => { await dedo(12, 1270, 340, 120, .1); await espera(800); await dedo(8, 400, 1330, 120, .1); await espera(800); })];
    const x = await p.evaluate(() => { __m.sigue = false; __m.f.sort((a, b) => a - b); return { trozo_sin_escribir_pct: Object.fromEntries(Object.entries(__m.r).map(([k, [n, h]]) => [k, +(100 * h / Math.max(1, n)).toFixed(1)])), sin_llegar_pct: +(100 * __m.v / Math.max(1, __m.n)).toFixed(1), dibujo_ms: Math.round(__m.f[__m.f.length >> 1]), dibujo_peor: Math.round(__m.f[Math.floor(__m.f.length * .99)]), dpr: devicePixelRatio, ancho: innerWidth, elementos: document.querySelectorAll('*').length, abrio_sin_querer: !!document.querySelector('#ficha[open]') }; });
    if (x.abrio_sin_querer) { await p.goBack(); await espera(1500); }
    const r = { nombre, vuelta, bajo_px: abajo, ...x };
    if ((estilo || nombre === 'sin-codigo') && vuelta === 1) {      // parar y tocar un disco; después, su artista
      const mira = async (tocar, caja) => { const xy = await p.evaluate(tocar); if (!xy) return null; await p.evaluate(caja => { window.__o = []; const t0 = performance.now(); let u = ''; (function f() { const d = document.querySelector(caja), v = d && [...d.querySelectorAll('img')].filter(i => { const r = i.getBoundingClientRect(); return r.width > 60 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth; }), s = !d ? 'nada' : `${Math.round(d.innerText.length / 50) * 50} letras, ${v.filter(i => i.complete && i.naturalWidth).length}/${v.length} fotos`; if (s !== u) { __o.push([Math.round(performance.now() - t0), s]); u = s; } if (performance.now() - t0 < 6000) requestAnimationFrame(f); })(); }, caja); await t('touchStart', xy[1], xy[0]); await espera(50); await t('touchEnd'); await espera(6300); return p.evaluate(() => __o); };
      // con la página aún en marcha por la inercia, el toque espera a que se dibuje: de 28 toques del 2-ene, los 9 así tardaron de 0,8 a 2,4 s y los 19 con la página parada, menos de 0,6
      r.paro_ms = await p.evaluate(() => new Promise(ok => { const t0 = performance.now(); let y = scrollY, desde = t0; (function f() { const t = performance.now(); if (scrollY !== y) { y = scrollY; desde = t; } t - desde > 1000 || t - t0 > 15000 ? ok(Math.round(desde - t0)) : requestAnimationFrame(f); })(); }));
      r.disco = await traza(`${nombre}-disco`, () => mira(unDisco, '#ficha[open]'));
      await p.screenshot({ path: path.join(SALIDA, `${nombre}-disco.png`) }).catch(() => 0);
      r.artista = await mira(() => { const e = document.querySelector('#fichaArtista'); if (!e) return null; e.scrollIntoView({ block: 'center' }); const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; }, '#contenido');
      await p.screenshot({ path: path.join(SALIDA, `${nombre}-artista.png`) }).catch(() => 0);
    }
    todo.push(r); console.log(JSON.stringify(r));
  }
  // qué hacía el móvil al bajar: de la versión nueva o, si no hay, de la publicada. Aparte, porque grabar también cuesta
  for (const [n, ruta] of [['portada', ''], ['country', '?familia=country']]) { await p.goto((WEB ? NUEVA : PAGINA) + ruta); await p.waitForSelector('#contenido > *'); await espera(5000); await traza(n, () => dedo(12, 1100, 600, 200, .5), ['disabled-by-default-v8.cpu_profiler']); }
  // el contador del propio Chrome de zonas que se vieron sin dibujar
  const h = await cdp.send('Browser.getHistograms', { query: 'heckerboard' }).catch(e => ({ histograms: [], e: e.message })); console.log(h.e || '', h.histograms.filter(x => x.count).map(x => `${x.name}: ${x.count} veces, media ${(x.sum / x.count).toFixed(1)}`).join('\n'));
  fs.writeFileSync(path.join(SALIDA, 'medidas.json'), JSON.stringify(todo, null, 1)); servidor.close(); await c.close(); await movil.close(); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
