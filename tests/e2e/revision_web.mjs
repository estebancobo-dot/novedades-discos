// N8.2 (7-dic): revisión pantalla por pantalla. Visita cada pantalla en móvil y escritorio, hace una captura y mide fallos
// que se ven a simple vista: errores de JavaScript, imágenes rotas, desbordes horizontales, textos sin traducir ({{…}}, claves
// i18n), pantallas vacías. Escribe data/revision_web.json (una entrada por pantalla y tamaño) y deja las capturas en la
// carpeta que se pase (por defecto /tmp/revision_web).   Uso: node tests/e2e/revision_web.mjs [site] [carpeta_capturas]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const RAIZ = path.resolve(process.argv[2] || 'site');
const SALIDA = path.resolve(process.argv[3] || '/tmp/revision_web');
fs.mkdirSync(SALIDA, { recursive: true });
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json' };
const servidor = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(RAIZ, p);
  if (!f.startsWith(RAIZ) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});
await new Promise(r => servidor.listen(0, r));
const BASE = `http://localhost:${servidor.address().port}/`;
const navegador = await chromium.launch();

// pantallas: [clave, descripción, ruta, idioma, acción previa (opcional)]
const PANTALLAS = [
  ['inicio', 'Portada: esta semana', '', 'es'],
  ['todo', 'Lista de todos los discos (todas las fechas)', '?desde=2000-01-01', 'es'],
  ['anio', 'Lista del año 2025', '?desde=2025-01-01&hasta=2025-12-31', 'es'],
  ['genero', 'Un género (country) en todas las fechas', '?familia=country&desde=2000-01-01', 'es'],
  ['filtros', 'Hoja de filtros abierta', '', 'es', async p => { await p.click('#abrirFiltros'); await p.waitForTimeout(500); }],
  ['mejores', 'Lo mejor del año', '?orden=mejor&anio=2025', 'es'],
  ['proximos', 'Calendario / próximos', '?orden=calendario', 'es'],
  ['generos', 'Pantalla de géneros', '?generos=1', 'es'],
  ['buscar', 'Búsqueda de un artista', '?q=Fontaines', 'es'],
  ['ficha', 'Ficha de un disco', '#disco=fontaines-d-c-dopamine-chamber', 'es', async p => { await p.waitForSelector('dialog#ficha[open]', { timeout: 8000 }); await p.waitForTimeout(600); }],
  ['artista', 'Página de un artista', '?artista=Fontaines%20D.C.', 'es'],
  ['milista', 'Mi lista (vacía)', '?milista=1', 'es'],
  ['inicio_en', 'Portada en inglés', '?lang=en', 'en'],
  ['ficha_en', 'Ficha en inglés', '?lang=en#disco=fontaines-d-c-dopamine-chamber', 'en', async p => { await p.waitForSelector('dialog#ficha[open]', { timeout: 8000 }); await p.waitForTimeout(600); }],
];
const TAMANOS = { movil: { width: 412, height: 923, isMobile: true, hasTouch: true }, escritorio: { width: 1280, height: 900 } };
const resultados = [];
for (const [tam, vp] of Object.entries(TAMANOS)) {
  const ctx = await navegador.newContext({ viewport: { width: vp.width, height: vp.height }, isMobile: !!vp.isMobile, hasTouch: !!vp.hasTouch,
    deviceScaleFactor: 1, locale: 'es-ES' });
  for (const [clave, desc, ruta, lang, previa] of PANTALLAS) {
    const p = await ctx.newPage(); const errores = [];
    p.on('pageerror', e => errores.push(String(e.message).slice(0, 120)));
    p.on('console', m => { if (m.type() === 'error' && !/favicon|Failed to load resource/.test(m.text())) errores.push(m.text().slice(0, 120)); });
    let ok = true, nota = '';
    try {
      await p.goto(BASE + ruta, { waitUntil: 'domcontentloaded' });
      await p.waitForFunction(() => typeof DATOS !== 'undefined' ? (DATOS && !document.querySelector('.previa')) : true, null, { timeout: 25000 });
      await p.waitForTimeout(1200);
      if (previa) await previa(p);
    } catch (e) { ok = false; nota = 'no cargó: ' + String(e.message).slice(0, 80); }
    const m = await p.evaluate(() => {
      const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
      const img = [...document.querySelectorAll('img')].filter(i => vis(i));
      const rotas = img.filter(i => i.complete && i.naturalWidth === 0 && !!i.currentSrc).length;
      const txt = document.body.innerText || '';
      return { tarjetas: document.querySelectorAll('.tarjeta').length, imagenes: img.length, rotas,
        desborde: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        sinTraducir: (txt.match(/\{\{|\bi18n\b|undefined|NaN|\[object/g) || []).length,
        h1: document.querySelectorAll('h1').length, alto: document.documentElement.scrollHeight, titulo: document.title };
    });
    const fallos = [];
    if (!ok) fallos.push(nota);
    if (errores.length) fallos.push('errores JS: ' + errores.join(' | '));
    if (m.rotas) fallos.push(`${m.rotas} imágenes rotas`);
    if (m.desborde > 2) fallos.push(`desborde horizontal de ${m.desborde}px`);
    if (m.sinTraducir) fallos.push(`${m.sinTraducir} textos sin traducir o rotos`);
    await p.screenshot({ path: path.join(SALIDA, `${clave}-${tam}.png`), fullPage: false });
    resultados.push({ pantalla: clave, descripcion: desc, tamano: tam, ...m, fallos });
    await p.close();
  }
  await ctx.close();
}
await navegador.close(); servidor.close();
const out = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../data/revision_web.json');
fs.writeFileSync(out, JSON.stringify(resultados, null, 1));
for (const r of resultados) console.log(`${r.fallos.length ? '✗' : '✓'} ${r.pantalla} [${r.tamano}] tarjetas ${r.tarjetas}, imágenes ${r.imagenes}${r.fallos.length ? ' → ' + r.fallos.join('; ') : ''}`);
process.exit(0);
