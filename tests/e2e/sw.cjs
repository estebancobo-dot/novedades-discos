// N9.74: el service worker sirve data/*.json «stale-while-revalidate» (guardado al instante, actualización detrás). Servidor local propio, sin red externa.
// Uso: node tests/e2e/sw.cjs [carpeta_site=site]   (sale con código 1 si falla algo)
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const { chromium } = require('playwright');
const root = path.resolve(process.argv[2] || 'site');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sw-')); fs.cpSync(root, tmp, { recursive: true });   // copia: el test cambia los datos
fs.mkdirSync(path.join(tmp, 'data'), { recursive: true }); fs.writeFileSync(path.join(tmp, 'data/inicio.json'), '{"v":1}'); fs.writeFileSync(path.join(tmp, 'data/otro.json'), '{"o":1}');
const hits = {}; let fallos = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FALLA ') + m); if (!c) fallos++; };
const tipos = { json: 'application/json', js: 'text/javascript', html: 'text/html', css: 'text/css' };
const srv = http.createServer((q, r) => {
  const u = q.url.split('?')[0]; hits[u] = (hits[u] || 0) + 1;
  if (u === '/data/parcial.json') { r.statusCode = 206; r.setHeader('content-range', 'bytes 0-1/3'); return r.end('{}'); }
  const f = path.join(tmp, u === '/' ? 'index.html' : u);
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end('no'); }
  r.setHeader('content-type', tipos[f.split('.').pop()] || 'application/octet-stream'); r.setHeader('cache-control', 'max-age=600');
  r.end(fs.readFileSync(f));
}).listen(0, async () => {
  const base = 'http://127.0.0.1:' + srv.address().port + '/';
  const b = await chromium.launch(); const ctx = await b.newContext(); const p = await ctx.newPage();
  const get = (u = 'data/inicio.json', k = 'v') => p.evaluate(async ([u, k]) => { const r = await fetch(u); return r.status === 200 ? (await r.json())[k] : r.status; }, [u, k]);
  // primera visita: sin SW la lectura va a la red, sin pasar por ninguna caché nuestra
  await p.goto(base); ok(await get() === 1, 'primera visita (sin SW): lee la red'); const antes = hits['/data/inicio.json'];
  await p.evaluate(() => navigator.serviceWorker.register('sw.js')); await p.evaluate(() => navigator.serviceWorker.ready); await p.waitForTimeout(1500);
  await p.reload(); await p.waitForTimeout(500);
  ok(await p.evaluate(() => !!navigator.serviceWorker.controller), 'la página está controlada por el SW');
  const caches0 = await p.evaluate(() => caches.keys()); ok(caches0.includes('v17'), 'caché de la versión v17 creada: ' + caches0.join(','));
  const h0 = () => hits['/data/inicio.json'] || 0;
  let n = h0(); ok(await get() === 1, '1ª lectura con SW (nada guardado): red'); ok(h0() === n + 1, '  → fue a la red una vez');
  fs.writeFileSync(path.join(tmp, 'data/inicio.json'), '{"v":2}'); n = h0();
  ok(await get() === 1, '2ª lectura tras cambiar el servidor: sirve lo guardado (1)'); await p.waitForTimeout(800); ok(h0() === n + 1, '  → y revalidó detrás (1 petición)');
  ok(await get() === 2, '3ª lectura: ya es lo nuevo (2)'); await p.waitForTimeout(500);
  // con ?v= (una clave distinta por versión) no rompe y no acumula claves viejas
  ok(await get('data/inicio.json?v=aaa') === 2, 'inicio.json?v=aaa funciona'); await p.waitForTimeout(500); ok(await get('data/inicio.json?v=bbb') === 2, 'inicio.json?v=bbb funciona'); await p.waitForTimeout(500);
  const conV = await p.evaluate(async () => (await (await caches.open('v17')).keys()).filter(k => k.url.includes('/data/inicio.json')).map(k => new URL(k.url).search));
  ok(conV.length === 1, 'solo queda una clave de inicio.json en la caché: ' + JSON.stringify(conV));
  // cabeceras del navegador (Range / If-None-Match) no rompen: un fetch con cabecera propia pasa igual
  ok(await p.evaluate(async () => (await (await fetch('data/inicio.json', { headers: { 'x-prueba': '1' } })).json()).v) === 2, 'fetch con cabecera propia funciona');
  // 404 y 206 no se guardan
  ok(await get('data/noexiste.json') === 404, '404 se devuelve tal cual'); await p.waitForTimeout(300);
  ok(await get('data/parcial.json') === 206, '206 se devuelve tal cual'); await p.waitForTimeout(300);
  const urls = await p.evaluate(async () => (await (await caches.open('v17')).keys()).map(k => new URL(k.url).pathname));
  ok(!urls.includes('/data/noexiste.json') && !urls.includes('/data/parcial.json'), '404 y 206 no están en la caché');
  // offline: lo guardado se sirve
  await ctx.setOffline(true); ok(await get() === 2, 'offline: sirve lo guardado (2)'); await ctx.setOffline(false);
  // cachés viejas: se borran al activar la nueva versión
  await p.evaluate(async () => { await caches.open('v15'); await caches.open('v9'); });
  const ctx2 = await b.newContext(); const q = await ctx2.newPage(); await q.goto(base);
  await q.evaluate(async () => { await caches.open('v15'); await caches.open('v9'); });
  await q.evaluate(() => navigator.serviceWorker.register('sw.js')); await q.evaluate(() => navigator.serviceWorker.ready); await q.waitForTimeout(1500);
  const ks = await q.evaluate(() => caches.keys()); ok(!ks.includes('v15') && !ks.includes('v9'), 'cachés viejas limpiadas: ' + ks.join(','));
  await b.close(); srv.close(); fs.rmSync(tmp, { recursive: true, force: true });
  console.log(fallos ? fallos + ' fallo(s)' : 'sw.cjs: todo bien'); process.exit(fallos ? 1 : 0);
});
