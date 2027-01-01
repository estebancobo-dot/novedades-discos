// Lo que comparten las pruebas que usan la web entera: servir la carpeta como GitHub Pages, leer las opciones y su configuración.
const { execFileSync } = require('child_process');
const fs = require('fs'), http = require('http'), path = require('path'), zlib = require('zlib');

const RAIZ = path.join(__dirname, '../../..');
const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.avif': 'image/avif', '.xml': 'application/xml', '.ics': 'text/calendar',
  '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json',
};
const opcion = (nombre, sino) => { const i = process.argv.indexOf('--' + nombre); return i > 0 ? process.argv[i + 1] : sino; };
const leerYaml = f => JSON.parse(execFileSync('python3', ['-c', 'import json,sys,yaml; print(json.dumps(yaml.safe_load(open(sys.argv[1], encoding="utf-8"))))', f]));

// Como GitHub Pages: comprimido y con diez minutos de caché
function servir(carpeta) {
  const comprimidos = new Map();
  const servidor = http.createServer((pide, responde) => {
    let f = path.join(carpeta, decodeURIComponent(new URL(pide.url, 'http://x').pathname));
    if (f.endsWith('/')) f += 'index.html';
    fs.readFile(f, (error, contenido) => {
      if (error) { responde.writeHead(404); responde.end(); return; }
      if (!comprimidos.has(f)) comprimidos.set(f, zlib.gzipSync(contenido));
      responde.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600', 'content-encoding': 'gzip' });
      responde.end(comprimidos.get(f));
    });
  });
  return new Promise(listo => servidor.listen(0, () => listo({ base: `http://localhost:${servidor.address().port}/`, cerrar: () => servidor.close() })));
}

module.exports = { RAIZ, opcion, leerYaml, servir };
