// N9.74: el service worker sirve data/*.json «stale-while-revalidate» (guardado al instante, actualización detrás). Servidor local propio, sin red externa.
// Uso: node tests/e2e/sw.cjs [carpeta_site=site]   (sale con código 1 si falla algo)
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const { chromium } = require('playwright');
const root = path.resolve(process.argv[2] || 'site');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sw-')); for (const x of fs.readdirSync(root)) if (!['data', 'img', 'd', 'a'].includes(x)) fs.cpSync(path.join(root, x), path.join(tmp, x), { recursive: true });   // copia: el test cambia los datos
const VERSION = /const VERSION\s*=\s*"(v\d+)"/.exec(fs.readFileSync(path.join(root, 'sw.js'), 'utf8'))[1];
// N9.503: una portada propia y una de «portadas-<año>» (otro repositorio, mismo dominio)
const RG = '01234567-89ab-cdef-0123-456789abcdef', FOTOS = ['/img/p/0123456789abcdef.webp', `/portadas-2025/p/01/${RG}-400.avif`];
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
fs.mkdirSync(path.join(tmp, 'data'), { recursive: true }); fs.writeFileSync(path.join(tmp, 'data/inicio.json'), '{"v":1}'); for (const n of ['primera', 'prueba']) fs.writeFileSync(path.join(tmp, `data/${n}.json`), '{"v":1}'); fs.writeFileSync(path.join(tmp, 'data/reciente.json'), '{"v":1}');      // la página pide inicio.json por su cuenta, a veces dos veces: se cuenta uno que solo pide la prueba
const hits = {}; let fallos = 0, vieja = true;      // `vieja`: lo que sirve tiene una hora; lo de hace menos de diez minutos no se vuelve a preguntar (mensaje 693)
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FALLA ') + m); if (!c) fallos++; };
const tipos = { json: 'application/json', js: 'text/javascript', html: 'text/html', css: 'text/css' };
const srv = http.createServer((q, r) => {
  const u = q.url.split('?')[0]; hits[u] = (hits[u] || 0) + 1;
  if (FOTOS.includes(u)) { r.setHeader('content-type', 'image/png'); r.setHeader('cache-control', 'no-store'); return r.end(PNG); }
  if (u === '/data/parcial.json') { r.statusCode = 206; r.setHeader('content-range', 'bytes 0-1/3'); return r.end('{}'); }
  const f = path.join(tmp, u === '/' ? 'index.html' : u);
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end('no'); }
  r.setHeader('content-type', tipos[f.split('.').pop()] || 'application/octet-stream'); r.setHeader('cache-control', 'max-age=600'); if (vieja) r.setHeader('date', new Date(Date.now() - 36e5).toUTCString());
  r.end(fs.readFileSync(f));
}).listen(0, async () => {
  const base = 'http://127.0.0.1:' + srv.address().port + '/';
  const b = await chromium.launch(); const ctx = await b.newContext(); const p = await ctx.newPage();
  const get = (u = 'data/prueba.json', k = 'v') => p.evaluate(async ([u, k]) => { const r = await fetch(u); return r.status === 200 ? (await r.json())[k] : r.status; }, [u, k]);
  // primera visita: sin SW la lectura va a la red, sin pasar por ninguna caché nuestra
  await p.goto(base); ok(await get('data/primera.json') === 1, 'primera visita (sin SW): lee la red');      // otro fichero que los de abajo: la página manda guardar lo que ya se ha bajado, a veces antes de la «1ª lectura»
  await p.evaluate(() => navigator.serviceWorker.register('sw.js')); await p.evaluate(() => navigator.serviceWorker.ready); await p.waitForTimeout(1500);
  await p.reload(); await p.waitForTimeout(500);
  ok(await p.evaluate(() => !!navigator.serviceWorker.controller), 'la página está controlada por el SW');
  const caches0 = await p.evaluate(() => caches.keys()); ok(caches0.includes(VERSION), `caché de la versión ${VERSION} creada: ` + caches0.join(','));
  const h0 = () => hits['/data/prueba.json'] || 0;
  let n = h0(); ok(await get() === 1, '1ª lectura con SW (nada guardado): red'); ok(h0() === n + 1, '  → fue a la red una vez');
  fs.writeFileSync(path.join(tmp, 'data/prueba.json'), '{"v":2}'); n = h0();
  ok(await get() === 1, '2ª lectura tras cambiar el servidor: sirve lo guardado (1)'); await p.waitForTimeout(800); ok(h0() === n + 1, '  → y revalidó detrás (1 petición)');
  ok(await get() === 2, '3ª lectura: ya es lo nuevo (2)'); await p.waitForTimeout(500);
  vieja = false; await get('data/reciente.json'); await p.waitForTimeout(500); const r0 = hits['/data/reciente.json']; ok(await get('data/reciente.json') === 1, 'recién bajado: sale lo guardado'); await p.waitForTimeout(800);
  ok(hits['/data/reciente.json'] === r0, '  → sin preguntar a la red'); vieja = true;
  // con ?v= (una clave distinta por versión) no rompe y no acumula claves viejas
  ok(await get('data/prueba.json?v=aaa') === 2, 'prueba.json?v=aaa funciona'); await p.waitForTimeout(500); ok(await get('data/prueba.json?v=bbb') === 2, 'prueba.json?v=bbb funciona'); await p.waitForTimeout(500);
  const conV = await p.evaluate(async v => (await (await caches.open(v)).keys()).filter(k => k.url.includes('/data/prueba.json')).map(k => new URL(k.url).search), VERSION);
  ok(conV.length === 1, 'solo queda una clave de prueba.json en la caché: ' + JSON.stringify(conV));
  // cabeceras del navegador (Range / If-None-Match) no rompen: un fetch con cabecera propia pasa igual
  ok(await p.evaluate(async () => (await (await fetch('data/prueba.json', { headers: { 'x-prueba': '1' } })).json()).v) === 2, 'fetch con cabecera propia funciona');
  // 404 y 206 no se guardan
  ok(await get('data/noexiste.json') === 404, '404 se devuelve tal cual'); await p.waitForTimeout(300);
  ok(await get('data/parcial.json') === 206, '206 se devuelve tal cual'); await p.waitForTimeout(300);
  const urls = await p.evaluate(async v => (await (await caches.open(v)).keys()).map(k => new URL(k.url).pathname), VERSION);
  ok(!urls.includes('/data/noexiste.json') && !urls.includes('/data/parcial.json'), '404 y 206 no están en la caché');
  // offline: lo guardado se sirve
  const foto = u => p.evaluate(u => new Promise(res => { const i = new Image(); i.onload = () => res(i.naturalWidth); i.onerror = () => res(0); i.src = u; }), u);
  for (const u of FOTOS) { await foto(u); await p.waitForTimeout(300); await foto(u + '#2'); ok(hits[u] === 1, `portada ${u.slice(0, 16)}…: la segunda vez sale del móvil (${hits[u]} petición)`); }
  // las de Cover Art Archive, también: al recargar, la pantalla entera esperaba a que ese servicio contestara otra vez (25-dic). Su última máquina a veces no da permiso (CORS): entonces, como siempre
  const CAA = 'https://coverartarchive.org/release-group/' + RG + '/front-'; let caa = [];
  await ctx.route('https://coverartarchive.org/**', r => { const con = r.request().url().endsWith('250'); caa.push(r.request().url()); return r.fulfill({ status: 200, contentType: 'image/png', body: PNG, headers: con ? { 'access-control-allow-origin': '*', 'cache-control': 'no-store' } : { 'cache-control': 'no-store' } }); });
  for (const v of [1, 2]) { ok(await foto(`${CAA}250#${v}`) === 1, `Cover Art Archive: se ve (${v})`); await p.waitForTimeout(300); }
  ok(caa.length === 1, `Cover Art Archive: la segunda vez sale del móvil (${caa.length} petición)`);
  ok(await foto(CAA + '500') === 1, 'Cover Art Archive sin permiso para guardar: la foto se ve igual');
  await p.waitForTimeout(3000);      // las portadas-AAAA se guardan un momento después de verse (mensaje 668)
  // se publica otra versión: se guarda la página nueva con sus textos, aunque se abra por primera vez ya sin conexión
  const pagina = path.join(tmp, 'index.html'), html = fs.readFileSync(pagina, 'utf8'); ok(/data-textos="/.test(html), 'la página dice la versión de sus textos');
  fs.writeFileSync(pagina, html.replace(/data-textos="[^"]*"/, 'data-textos="?v=0123abcd"')); await p.reload(); await p.waitForTimeout(2500);
  await ctx.setOffline(true); ok(await get() === 2, 'offline: sirve lo guardado (2)');
  ok(await p.evaluate(() => fetch('i18n/es.json?v=0123abcd').then(r => r.status, () => 0)) === 200, 'sin conexión tras publicar: están los textos de la versión nueva');
  for (const u of FOTOS) ok(await foto(u + '#3') === 1, `sin conexión: se ve la portada ${u.slice(0, 16)}…`); await ctx.setOffline(false);
  // cachés viejas: se borran al activar la nueva versión
  await p.evaluate(async () => { await caches.open('v15'); await caches.open('v9'); });
  const ctx2 = await b.newContext(); const q = await ctx2.newPage(); await q.goto(base);
  await q.evaluate(async () => { await caches.open('v15'); await caches.open('v9'); });
  await q.evaluate(() => navigator.serviceWorker.register('sw.js')); await q.evaluate(() => navigator.serviceWorker.ready); await q.waitForTimeout(1500);
  const ks = await q.evaluate(() => caches.keys()); ok(!ks.includes('v15') && !ks.includes('v9'), 'cachés viejas limpiadas: ' + ks.join(','));
  await b.close(); srv.close(); fs.rmSync(tmp, { recursive: true, force: true });
  console.log(fallos ? fallos + ' fallo(s)' : 'sw.cjs: todo bien'); process.exit(fallos ? 1 : 0);
});
