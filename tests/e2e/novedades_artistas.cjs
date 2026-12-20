// N9.118 + N9.106-C11: aviso de datos antiguos, novedades de tus artistas desde la última visita e importar artistas desde texto.
// Uso: node tests/e2e/novedades_artistas.cjs [carpeta_site=site] [--vivo https://…/]   (sirve site/ y toma data/ e img/ de la web publicada si no están en local)
const { chromium } = require('playwright');
const http = require('http'), https = require('https'), fs = require('fs'), path = require('path');
const args = process.argv.slice(2), RAIZ = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : path.join(__dirname, '../../site'));
const VIVO = (args.includes('--vivo') ? args[args.indexOf('--vivo') + 1] : 'https://estebancobo-dot.github.io/novedades-discos').replace(/\/$/, '');
const T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.webp': 'image/webp' };
const srv = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(RAIZ, u);
  if (/^\/(data|img)\//.test(u) && !fs.existsSync(f)) { https.get(VIVO + u, { headers: { 'accept-encoding': 'identity' } }, x => { r.writeHead(x.statusCode, { 'content-type': x.headers['content-type'] || 'application/octet-stream' }); x.pipe(r); }).on('error', () => { r.writeHead(502); r.end(); }); return; }
  if (fs.existsSync(f) && fs.statSync(f).isFile()) { r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); } else { r.writeHead(404); r.end(); }
});
let fallos = 0; const ok = (c, m) => { console.log((c ? 'OK   ' : 'FALLO ') + m); if (!c) fallos++; };
// inicio.json con aviso_datos_dias (y, si se pide, datos a una fecha); la prueba no depende de la fecha real de la publicación
async function pagina(b, port, { aviso, init, actualizado, lang = "es" }) {
  const ctx = await b.newContext({ viewport: { width: 390, height: 800 }, serviceWorkers: 'block' }), p = await ctx.newPage();
  if (process.env.DBG) { p.on('console', m => console.log('C', m.text())); p.on('pageerror', e => console.log('E', e.message)); p.on('response', r => r.status() >= 400 && console.log('R', r.status(), r.url())); }
  if (init) await p.addInitScript(init);
  await p.route('**/data/inicio.json', async rt => { const r = await rt.fetch(); const j = await r.json(); if (aviso != null) j.aviso_datos_dias = aviso; if (actualizado) j.actualizado = actualizado; await rt.fulfill({ response: r, json: j }); });
  await p.goto(`http://localhost:${port}/?lang=${lang}`); await p.waitForSelector('#contenido .tarjeta, #contenido article, #contenido li', { timeout: 20000 }).catch(() => {});
  await p.waitForTimeout(800); return [ctx, p];
}
(async () => {
  await new Promise(r => srv.listen(0, r)); const port = srv.address().port, b = await chromium.launch();
  // 1) datos antiguos: aviso discreto, fijo, que no mueve el contenido
  let [c1, p] = await pagina(b, port, { aviso: 1, actualizado: '2020-01-10' });
  const av = p.locator('.aviso-datos'); ok(await av.count() === 1, 'aviso de datos antiguos aparece (datos de 2020, límite 1 día)');
  ok(/Datos del .*2020/.test(await av.innerText()), 'texto «Datos del <fecha>»: ' + (await av.innerText()).trim().slice(0, 40));
  ok(await p.evaluate(() => getComputedStyle(document.getElementById('avisosLocales')).position) === 'fixed', 'la capa de avisos es fija (no desplaza contenido)');
  ok(await p.evaluate(() => document.getElementById('avisosLocales').getAttribute('role')) === 'status', 'role=status (lector de pantalla)');
  await p.locator('.aviso-datos .aviso-cerrar').click(); ok(await p.locator('.aviso-datos').count() === 0, 'se puede cerrar');
  await c1.close();
  // 2) sin ajuste en los datos, o con datos al día: sin aviso
  [c1, p] = await pagina(b, port, { aviso: null }); ok(await p.locator('.aviso-datos').count() === 0, 'sin aviso_datos_dias en los datos: no hay aviso'); await c1.close();
  [c1, p] = await pagina(b, port, { aviso: 100000 }); ok(await p.locator('.aviso-datos').count() === 0, 'datos dentro del límite: no hay aviso'); await c1.close();
  // 3) importar artistas desde texto + novedades desde la última visita
  const inicio = await new Promise((res, rej) => https.get(VIVO + '/data/inicio.json', x => { let s = ''; x.on('data', d => s += d); x.on('end', () => res(JSON.parse(s))); }).on('error', rej));
  const disco = inicio.discos.filter(d => d.fecha <= inicio.actualizado).sort((a, z) => z.fecha.localeCompare(a.fecha))[0];
  const antes = new Date(Date.parse(disco.fecha) - 864e5 * 3).toISOString().slice(0, 10);
  [c1, p] = await pagina(b, port, { aviso: 100000, init: `localStorage.setItem('nd:visita', JSON.stringify(${JSON.stringify(antes)}))` });
  ok(await p.locator('.aviso-nuevos').count() === 0, 'sin artistas seguidos no hay aviso de novedades');
  await p.locator('#importarArtistas summary').scrollIntoViewIfNeeded(); await p.locator('#importarArtistas summary').click();
  await p.fill('#importarTexto', `1. ${disco.artista}\n- Artista Inventado Uno; Artista Inventado Dos, ${disco.artista}\n\n`);
  await p.click('#importarBoton'); await p.waitForTimeout(400);
  ok(/3 artistas nuevos.*sigues 3/.test(await p.innerText('#importarEstado')), 'importa 3 artistas distintos (sin repetir): ' + await p.innerText('#importarEstado'));
  ok(await p.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('nd:siguiendo'))).length) === 3, 'guardado en localStorage (sin cuenta)');
  ok(await p.locator('.aviso-nuevos').count() === 1, 'aviso «nuevos de tus artistas desde tu última visita»: ' + (await p.locator('.aviso-nuevos').innerText().catch(() => '')).replace(/\s+/g, ' ').slice(0, 90));
  await p.locator('.aviso-ver').click(); await p.waitForTimeout(500);
  ok(await p.evaluate(() => estado.misArtistas === true && estado.desde > '2000' && estado.orden === 'fecha'), '«Verlos» filtra por mis artistas desde la visita anterior');
  await c1.close();
  // 4) en inglés
  [c1, p] = await pagina(b, port, { aviso: 1, actualizado: '2020-01-10', lang: "en" });
  ok(/Data from /.test(await p.locator('.aviso-datos').innerText()), 'aviso en inglés'); await c1.close();
  await b.close(); srv.close(); console.log(fallos ? `${fallos} fallos` : 'TODO OK'); process.exit(fallos ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
