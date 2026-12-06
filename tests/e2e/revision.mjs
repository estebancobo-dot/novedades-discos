// N2.4: capturas de las 6 pantallas × 3 contextos (móvil, escritorio, móvil en inglés) para revisar a ojo y comparar con la semana anterior.
//   node tests/e2e/revision.mjs site        → docs/capturas/revision/*.jpg y manifiesto.json
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module';
const require = createRequire(import.meta.url);
let chromium; try { chromium = require('playwright').chromium; } catch { chromium = require('/opt/node-tools/node_modules/playwright').chromium; }
const RAIZ = path.resolve(process.argv[2] || 'site'), SALIDA = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../docs/capturas/revision');
fs.mkdirSync(SALIDA, { recursive: true });
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json' };
const srv = http.createServer((q, r) => { let f = path.join(RAIZ, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html';
  fs.readFile(f, (e, b) => { if (e) { r.statusCode = 404; r.end(); return; } r.setHeader('Content-Type', MIME[path.extname(f)] || 'application/octet-stream'); r.end(b); }); }).listen(0);
await new Promise(r => srv.on('listening', r));
const BASE = `http://localhost:${srv.address().port}/`;
const CONTEXTOS = { movil: { viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES' },
  escritorio: { viewport: { width: 1280, height: 900 }, locale: 'es-ES' }, 'movil-en': { viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'en-US' } };
const PANTALLAS = ['novedades', 'mejor', 'proximos', 'mia', 'ficha', 'artista'];
const previo = fs.existsSync(path.join(SALIDA, 'manifiesto.json')) ? JSON.parse(fs.readFileSync(path.join(SALIDA, 'manifiesto.json'), 'utf8')) : { capturas: {} };
const manifiesto = { generado: new Date().toISOString().slice(0, 10), capturas: {} };
const navegador = await chromium.launch();
for (const [nombreCtx, opts] of Object.entries(CONTEXTOS)) {
  const ctx = await navegador.newContext({ ...opts, deviceScaleFactor: 1, serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  for (const pantalla of PANTALLAS) {
    await p.goto(BASE, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
    if (['mejor', 'proximos', 'mia'].includes(pantalla)) await p.evaluate(s => irSeccion(s), pantalla);
    if (pantalla === 'ficha') await p.evaluate(() => abrirFicha(DATOS.discos.find(d => d.nota != null && d.n_resenas >= 2).id));
    if (pantalla === 'artista') { const a = await p.evaluate(() => DATOS.discos.find(d => d.nota != null).artista); await p.goto(BASE + '?artista=' + encodeURIComponent(a), { waitUntil: 'domcontentloaded' });
      await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 }); }
    await p.waitForTimeout(1200);
    const nombre = `${pantalla}-${nombreCtx}.jpg`, destino = path.join(SALIDA, nombre);
    await p.screenshot({ path: destino, type: 'jpeg', quality: 50 });
    const bytes = fs.statSync(destino).size, antes = previo.capturas?.[nombre]?.bytes;
    manifiesto.capturas[nombre] = { bytes, antes: antes ?? null, cambio_pct: antes ? Math.round(100 * (bytes - antes) / antes) : null };
  }
  await ctx.close();
}
await navegador.close(); srv.close();
fs.writeFileSync(path.join(SALIDA, 'manifiesto.json'), JSON.stringify(manifiesto, null, 1));
const grandes = Object.entries(manifiesto.capturas).filter(([, c]) => c.cambio_pct != null && Math.abs(c.cambio_pct) > 40).map(([n, c]) => `${n} (${c.cambio_pct} %)`);
console.log(`${Object.keys(manifiesto.capturas).length} capturas en docs/capturas/revision/` + (grandes.length ? `; cambian mucho respecto a la anterior: ${grandes.join(', ')}` : ''));
