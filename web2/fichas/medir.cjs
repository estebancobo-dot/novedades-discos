// La misma medida para la web actual y para la maqueta: se toca con el dedo un disco de la lista, luego su artista, y se mira lo que se ve. Cada pasada, un navegador recién abierto (primera visita).
//   NODE_PATH=$(npm root -g) node web2/fichas/medir.cjs --web actual|nada|viaje|transicion|paginas [--datos carpeta-con-site] [--veces 5] [--cpu 4] [--espera 2500] [--mirar 1500] [--foto_en_disco 1] [--cortar 0]
//   espera: lo que se mira la lista antes de tocar; mirar: lo que se mira el disco antes de tocar al artista; foto_en_disco: el fichero del disco lleva ya la foto de su artista
// Las fotos las sirve esta máquina, con el peso y la espera de las de verdad (tests/e2e/fotos_locales.cjs): aquí no se mide el servidor de fuera.
const fs = require('fs'), http = require('http'), path = require('path'), zlib = require('zlib'), { chromium } = require('playwright');
const { RAIZ, opcion } = require('../../tests/e2e/recorrer/comun.cjs'), { fotosLocales } = require('../../tests/e2e/fotos_locales.cjs');
const WEB = opcion('web', 'viaje'), DATOS = opcion('datos', path.join(RAIZ, 'site')), VECES = +opcion('veces', 5), CPU = +opcion('cpu', 4), ESPERA = +opcion('espera', 2500), MIRAR = +opcion('mirar', 1500), FOTO_EN_DISCO = +opcion('foto_en_disco', 0);
const MAQUETA = { lista: '#lista .tarjeta', titulo: '#ficha.ve h1', foto: '#ficha.ve .foto img', artista: '#ficha.ve .artista', aTitulo: '#artista.ve h1', aFoto: '#artista.ve .foto img', atras: '#ficha.ve [data-volver]' };
const QUE = WEB === 'actual' ? { lista: '#contenido .tarjeta[data-id]', titulo: '#ficha[open] .f-titulo', foto: '#ficha[open] .f-portada img', artista: '#ficha[open] #fichaArtista', aTitulo: '.artista-cab h1', aFoto: '.artista-cab .a-foto img', atras: '#ficha[open] .f-cerrar' } : MAQUETA;
const clave = n => n.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const TIPO = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.png': 'image/png' };
const servidor = http.createServer((q, r) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html'), fin = (f, b) => { r.writeHead(200, { 'content-type': TIPO[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600', 'content-encoding': 'gzip' }); r.end(zlib.gzipSync(b)); };
  const pag = u.match(/^\/pagina\/([^/]+)\.html$/);
  if (pag) { const d = fs.readFileSync(path.join(DATOS, 'data/d', pag[1] + '.json'), 'utf8').replace(/</g, '\\u003c'), h = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8').replace('<main id="lista" class="rejilla" aria-label="Discos"></main>', '').replace('<script src', `<script>window.DISCO = ${d}</script><script src`); return fin('x.html', h); }
  const ficha = FOTO_EN_DISCO && u.match(/^\/data\/d\/(.+)\.json$/);
  if (ficha) { const d = JSON.parse(fs.readFileSync(path.join(DATOS, u))), f = path.join(DATOS, 'data/artistas', clave(d.r.artista) + '.json'), a = fs.existsSync(f) && JSON.parse(fs.readFileSync(f)).artistas; if (a?.length === 1 && a[0].dz?.foto) d.af = a[0].dz.foto; return fin(u, JSON.stringify(d)); }
  for (const f of u.startsWith('/web2/') ? [path.join(RAIZ, u)] : [path.join(RAIZ, 'site', u), path.join(DATOS, u)]) if (path.resolve(f) === f && fs.existsSync(f)) return fin(f, fs.readFileSync(f));
  r.writeHead(404); r.end();
});
// Dentro de la página: cuándo se toca, qué se ve en cada fotograma
const SONDA = QUE => {
  const ahora = () => performance.timeOrigin + performance.now(), g = k => JSON.parse(sessionStorage.getItem('m:' + k) || 'null'), s = (k, v) => sessionStorage.setItem('m:' + k, JSON.stringify(v));
  addEventListener('pointerup', e => { s('toque', performance.timeOrigin + e.timeStamp); s('hecho', {}); s('largos', []); s('evento', 0); }, true);
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (/^(pointer|click)/.test(e.name)) s('evento', Math.max(g('evento') || 0, e.duration)); }).observe({ type: 'event', durationThreshold: 16 }); } catch (e) { /* no lo hay */ }
  let antes = 0; const ve = e => e && e.getClientRects().length && getComputedStyle(e).visibility === 'visible';
  const mira = () => { const t = ahora(), q = g('toque'), h = g('hecho'); if (q && h) { if (antes > q - 20 && t - q < 900 && t - antes > 50) s('largos', [...g('largos') || [], Math.round(t - antes)]);
    const T = document.querySelector(QUE.titulo), A = document.querySelector(QUE.aTitulo), fotos = c => [...document.querySelectorAll(c)].some(i => ve(i) && i.complete && i.naturalWidth);
    const c = { titulo: ve(T) && T.textContent.trim(), foto: ve(T) && fotos(QUE.foto), aTitulo: ve(A) && A.textContent.trim(), aFoto: ve(A) && fotos(QUE.aFoto) }, falta = Object.keys(c).filter(k => c[k] && !h[k]);
    if (falta.length) { const m = new MessageChannel(); m.port1.onmessage = () => { const h2 = g('hecho'); if (g('toque') !== q) return; for (const k of falta) h2[k] ||= Math.round(ahora() - q); s('hecho', h2); }; m.port2.postMessage(0); } }
    antes = t; requestAnimationFrame(mira); }; requestAnimationFrame(mira);
};
const CORTAR = opcion('cortar', '1');
const med = l => { const x = l.filter(v => v != null).sort((a, b) => a - b); return x.length ? `${x[x.length >> 1]} (${x[0]}-${x.at(-1)})${x.length < l.length ? ` y ${l.length - x.length} sin llegar` : ''}` : 'nunca'; };
(async () => {
  await new Promise(r => servidor.listen(0, r)); const base = `http://localhost:${servidor.address().port}/`, fotos = await fotosLocales({ espera: 80 }), R = [];
  for (let n = 0; n < VECES; n++) {
    const b = await chromium.launch(fotos.navegador);
    try {
      let p; const entrar = async () => {
      const c = await b.newContext({ viewport: { width: 412, height: 839 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block' }); p = await c.newPage(); const cdp = await c.newCDPSession(p);
      await p.addInitScript(SONDA, QUE); await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 1.5e6, uploadThroughput: 1e6 }); await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU });
      await p.goto(base + (WEB === 'actual' ? '' : `web2/fichas/index.html?modo=${WEB}&cortar=${CORTAR}`)); await p.waitForFunction(q => document.querySelectorAll(q).length > 4 && !document.querySelector('.previa'), QUE.lista); await p.waitForTimeout(ESPERA);
      };
      await entrar();
      const nodos = await p.evaluate(() => document.querySelectorAll('*').length), donde = (sel, i) => p.evaluate(([s, i]) => { const pt = e => { const r = e.getBoundingClientRect(), x = r.left + Math.min(40, r.width / 2), y = r.top + Math.min(40, r.height / 2); return r.width && e.contains(document.elementFromPoint(x, y)) && [x, y]; };
        const l = [...document.querySelectorAll(s)].filter(e => !e.matches('.tarjeta') || e.querySelector('img')); let v = l.map(pt).filter(Boolean); if (!v.length) { l[0]?.scrollIntoView({ block: 'center' }); v = l.map(pt).filter(Boolean); } return v[i % (v.length || 1)]; }, [sel, i]);
      const leer = () => p.evaluate(() => ({ h: JSON.parse(sessionStorage.getItem('m:hecho')), l: JSON.parse(sessionStorage.getItem('m:largos')), e: JSON.parse(sessionStorage.getItem('m:evento')) })), dedo = async (sel, i = 0) => { const d = await donde(sel, i); if (!d) throw new Error('no se ve ' + sel); await p.touchscreen.tap(...d); };
      await dedo(QUE.lista, n); await p.waitForTimeout(MIRAR); const disco = await leer();
      await dedo(QUE.artista); await p.waitForTimeout(2500); const artista = await leer();
      // un toque en «atrás» a mitad del viaje
      let atendido = null; if (WEB !== 'paginas') { await entrar(); await dedo(QUE.lista, n + 1); await p.waitForFunction(q => document.querySelector(q)?.textContent.trim(), QUE.titulo); await p.waitForTimeout(60); await p.touchscreen.tap(WEB === 'actual' ? 28 : 30, WEB === 'actual' ? 28 : 26); await p.waitForTimeout(900); atendido = await p.evaluate(q => !document.querySelector(q), QUE.titulo); }
      R.push({ nodos, titulo: disco.h?.titulo, foto: disco.h?.foto, peor: Math.max(0, ...disco.l || []), evento: disco.e, aTitulo: artista.h?.aTitulo, aFoto: artista.h?.aFoto, aEvento: artista.e, atendido });
    } catch (e) { console.log('pasada', n, String(e.message).split('\n')[0]); } finally { await b.close(); }
  }
  const col = k => R.map(x => x[k]);
  console.log(`${WEB} · procesador ×${CPU} · 60 ms y 1,5 MB/s · mirando la lista ${ESPERA} ms y el disco ${MIRAR} ms${FOTO_EN_DISCO ? ' · foto del artista en el fichero del disco' : ''}${CORTAR === '0' ? ' · sin cortar lo que venía de camino' : ''} · ${R.length} pasadas · ${med(col('nodos'))} elementos en la página\n  disco: título ${med(col('titulo'))} · foto ${med(col('foto'))} · fotograma más largo ${med(col('peor'))} · respuesta al toque ${med(col('evento'))}\n  artista: nombre ${med(col('aTitulo'))} · foto ${med(col('aFoto'))} · respuesta ${med(col('aEvento'))}\n  «atrás» a mitad del viaje, atendido: ${R.filter(x => x.atendido).length} de ${R.filter(x => x.atendido !== null).length}`);
  fotos.cerrar(); servidor.close(); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
