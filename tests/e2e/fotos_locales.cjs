// Las webs de fuera (nuestras copias, Deezer, Cover Art Archive…) sustituidas por un servidor de esta misma máquina, para las pruebas de ANTES de publicar.
// El 27-dic el sitio de las portadas rechazó 1.522 fotos de 1.522 a la máquina de GitHub, cuatro veces seguidas, y la subida se quedó en rojo sin que la web tuviera nada mal.
// Un proxy mínimo lo manda todo aquí, con certificado propio: sin interceptar peticiones, que apagaría la caché del navegador. El sitio de verdad se mide ya publicado (publicar.yml y recorrer.yml).
// Uso:  const fotos = await fotosLocales({ espera: 80 }), b = await chromium.launch(fotos.navegador); … fotos.cerrar()
const http2 = require('http2'), http = require('http'), net = require('net'), fs = require('fs'), os = require('os'), path = require('path'), zlib = require('zlib'), { execFileSync } = require('child_process');
const KB = { 120: 8, 200: 12, 250: 24, 350: 39, 400: 45, 500: 68, 600: 90, 1000: 188, 1200: 230 };      // peso de una portada según su ancho (docs/web.md)
const AVIF = { 400: 16, 800: 43 };      // las de «portadas-AAAA»: media de las 7.620 de 2025 (la misma tabla que fluidez.cjs)

function certificado() {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'fotos-'));
  execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=localhost', '-keyout', d + '/k.pem', '-out', d + '/c.pem'], { stdio: 'ignore' });
  const r = { key: fs.readFileSync(d + '/k.pem'), cert: fs.readFileSync(d + '/c.pem') };
  fs.rmSync(d, { recursive: true }); return r;
}
// El ancho que dice la dirección; si no lo dice, 1.000
const DE_BANDCAMP = { 2: 350, 10: 1200, 16: 700, 23: 300, 25: 480 };      // su dirección lleva un número de tamaño, no el ancho
const lado = u => DE_BANDCAMP[(u.match(/bcbits\.com\/.*_(\d+)\.\w+$/) || [])[1]] || +(u.match(/-(\d+)\.avif$/) || u.match(/\/(\d+)x\d+/) || u.match(/front-(\d+)/) || [])[1] || 1000;
const peso = u => 1024 * (/\.avif$/.test(u) && AVIF[lado(u)] || KB[Object.keys(KB).map(Number).find(k => k >= lado(u)) || 1200]);
// Un PNG gris de ese ancho, con relleno detrás del final: el navegador lo pinta y por la red pesa lo que una portada de verdad
const hechos = new Map();
function png(n) {
  if (hechos.has(n)) return hechos.get(n);
  const trozo = (t, d) => { const x = Buffer.concat([Buffer.from(t), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(x) >>> 0); return Buffer.concat([l, x, c]); };
  const h = Buffer.alloc(13); h.writeUInt32BE(n, 0); h.writeUInt32BE(n, 4); h[8] = 8;
  const fila = Buffer.concat([Buffer.alloc(1), Buffer.alloc(n, 90)]);
  hechos.set(n, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), trozo('IHDR', h), trozo('IDAT', zlib.deflateSync(Buffer.concat(Array(n).fill(fila)))), trozo('IEND', Buffer.alloc(0))]));
  return hechos.get(n);
}

async function fotosLocales({ espera = 0 } = {}) {
  const cuenta = { fotos: 0, otras: 0 };
  const s = http2.createSecureServer({ ...certificado(), allowHTTP1: true }, async (q, r) => {
    const fin = (c, h, b) => { try { r.writeHead(c, h); r.end(b); } catch (e) { /* el navegador ya se fue */ } };
    if (q.headers['sec-fetch-dest'] !== 'image' && !/^image\//.test(q.headers.accept || '')) { cuenta.otras++; return fin(404, { 'access-control-allow-origin': '*' }, ''); }
    const u = (q.headers[':authority'] || q.headers.host || '') + q.url; cuenta.fotos++; await new Promise(ok => setTimeout(ok, espera));
    fin(200, { 'content-type': 'image/png', 'cache-control': 'max-age=86400', 'access-control-allow-origin': '*' }, Buffer.concat([png(Math.min(lado(u), 1200)), Buffer.alloc(peso(u))]));
  });
  const px = http.createServer((q, r) => { r.writeHead(502); r.end(); });
  px.on('connect', (q, c) => { const d = net.connect(s.address().port, '127.0.0.1', () => { c.write('HTTP/1.1 200 OK\r\n\r\n'); d.pipe(c); c.pipe(d); }); d.on('error', () => c.destroy()); c.on('error', () => d.destroy()); });
  await new Promise(ok => s.listen(0, '127.0.0.1', () => px.listen(0, '127.0.0.1', ok)));
  return { cuenta, cerrar() { s.close(); px.close(); }, navegador: { proxy: { server: `http://127.0.0.1:${px.address().port}`, bypass: 'localhost' }, args: ['--ignore-certificate-errors'] } };
}
// Lo que no llega bien se cuenta desde que se abre cada ventana; la función que devuelve lo dice y empieza de cero
function loQueNoLlega(b) {
  const mal = new Map(), abrir = b.newContext.bind(b), suma = (u, q) => { const k = `${new URL(u).host} ${q}`; mal.set(k, (mal.get(k) || 0) + 1); };
  b.newContext = async o => { const c = await abrir(o); c.on('response', r => { if (r.status() >= 400) suma(r.url(), r.status()); });
    c.on('requestfailed', r => { const e = r.failure()?.errorText || ''; if (!/ABORTED/.test(e)) suma(r.url(), e); }); return c; };
  return () => { const x = [...mal].map(([k, n]) => `${k} ×${n}`).join(', '); mal.clear(); return x ? ` · no llegó bien: ${x}` : ' · todo lo pedido contestó bien o sigue esperando'; };
}

module.exports = { fotosLocales, certificado, peso, png, loQueNoLlega };
