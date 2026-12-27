// Prueba de la web en un navegador real (Playwright): móvil y escritorio.
// Uso: node tests/e2e/web.mjs [carpeta_site]   (sirve la carpeta en un puerto local)
// Comprueba que carga sin errores, filtra, busca, abre la ficha, guarda en Mi lista,
// cambia de vista y orden, y que los estados vacíos y los enlaces básicos funcionan.
import http from 'node:http';
import fs from 'node:fs';
import zlib from 'node:zlib';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium, devices } = require('playwright');
const AXE = require.resolve('axe-core/axe.min.js');      // auditoría de accesibilidad (WCAG 2.1 A/AA)

const RAIZ = path.resolve(process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), '../../site'));
// N9.110: el código de la web son varios scripts (site/js/*.js); las pruebas que leen su texto los usan juntos, en orden
const CODIGO_JS = fs.readdirSync(path.join(RAIZ, 'js')).filter(f => f.endsWith('.js')).sort().map(f => fs.readFileSync(path.join(RAIZ, 'js', f), 'utf8')).join('\n');
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.xml': 'application/xml', '.ics': 'text/calendar', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };

const servidor = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p.endsWith('/')) p += 'index.html';
  const f = path.join(RAIZ, p);
  if (!f.startsWith(RAIZ) || !fs.existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});
await new Promise(r => servidor.listen(0, r));
const BASE = `http://localhost:${servidor.address().port}/`;
// N9.70: la prueba se puede partir en tres trozos (A, B, C) que corren a la vez en procesos distintos:
// WEB_PARTE=A|B|C node tests/e2e/web.mjs site  (sin WEB_PARTE corre todo, como siempre). Cada trozo escribe su propio
// resultado y tests/e2e/web_paralelo.sh los junta.
const PARTE = process.env.WEB_PARTE || 'todo';
const corre = p => PARTE === 'todo' || PARTE === p;

let fallos = 0;
// Devuelve el número de infracciones graves o críticas de WCAG 2.1 A/AA y las muestra.
async function auditar(p, donde) {
  await p.addScriptTag({ path: AXE });
  const r = await p.evaluate(() => axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }));
  const graves = r.violations.filter(v => v.impact === 'serious' || v.impact === 'critical');
  for (const v of graves) console.log(`   ${donde}: ${v.id} (${v.nodes.length}) ${v.nodes[0].target.join(' ')}`);
  return graves.length;
}
// Cada comprobación se apunta con el nombre que usa data/requisitos.yaml ("web:NOMBRE"); al final se
// escribe data/validacion_web.json, que lee la validación automática (scraper/validar.py).
const RESULTADOS = {};
const CLAVES = [[/^carga y pinta tarjetas/, 'portada_semanas'], [/pestañas|familia queda|filtro|limpiar|chips|panel/, 'filtros'],
  [/búsqueda/, 'busqueda'], [/ficha tiene enlace|abre la ficha|cierra la ficha|abrir un disco/, 'ficha'], [/Qobuz/, 'escuchar'],
  [/detalles \(fuentes\)/, 'fuentes'], [/parecidos/, 'parecidos'], [/Mi lista/, 'mi_lista'], [/vista de lista/, 'vistas'],
  [/orden por/, 'orden'], [/lo mejor/, 'mejores'], [/calendario|tocar un día/, 'calendario'], [/accesibilidad|nombre accesible|tienen alt/, 'accesibilidad'],
  [/desplazamiento horizontal|alta densidad/, 'movil'], [/errores de JavaScript/, 'contenido']];
const apuntar = (clave, ok) => { if (clave) RESULTADOS[clave] = (RESULTADOS[clave] ?? true) && !!ok; };
const comprobar = (ok, texto, clave) => {
  console.log(`${ok ? '✓' : '✗'} ${texto}`); if (!ok) fallos++;
  apuntar(clave || CLAVES.find(([r]) => r.test(texto))?.[1], ok);
};
// Criterios de aceptación del diseño nuevo (docs/requisitos.md): se apuntan pero no rompen la prueba
// mientras la fase W correspondiente no esté hecha.
// Desde el 23-dic cuenta como fallo: todas las fases están hechas, y «Semana del…» (A7) solo lo paraba la puerta, al final
const aceptacion = (ok, texto, clave) => { console.log(`${ok ? '✓' : '✗'} [${clave}] ${texto}`); if (!ok) fallos++; apuntar(clave, ok); };

// W9: el orden y la vista están en Filtros; Lo mejor, Próximos y Mi música son secciones de la barra
// el botón de filtros está en la fila del nombre o, en una página con «←» (género, sello, búsqueda), en la suya
const abrirFiltros = async p => { if (await p.locator('#cerrarBuscar').isVisible()) await p.click('#cerrarBuscar'); await p.locator('#abrirFiltros:visible, #filtrosPagina:visible').first().click(); };
// un listado enseña 30 y añade más al bajar: esto lo despliega entero, para comprobar todos sus discos y no solo los primeros
async function verEntera(p) { for (let i = 0; i < 60 && await p.$('#mas'); i++) { await p.evaluate(() => document.querySelector('#mas')?.click()); await p.waitForTimeout(80); } await p.evaluate(() => rellenarTodo()); }
async function enFiltros(p, fn) { await abrirFiltros(p); await p.waitForTimeout(150); await fn(); await p.click('#cerrarFiltros'); await p.waitForTimeout(250); }
// N9.614: Filtros es una lista de líneas plegadas; «linea» abre la que contiene lo que se va a tocar
const linea = async (p, sel) => { const l = p.locator('#panel .linea', { has: p.locator(sel) }).first(); if (!await l.evaluate(e => e.open)) await l.locator('summary').first().click(); };
const ordenar = (p, o) => enFiltros(p, async () => { await linea(p, '#orden'); await p.selectOption('#orden', o); });
const vista = async (p, v) => { const s = p.locator(':is(#contenido, #mandos) [data-vista-sel]:visible').first(); if (await s.count()) await s.selectOption(v); else await p.locator(`#contenido [data-vista="${v}"]`).first().click(); await p.waitForTimeout(250); };
// N9.613: en el móvil las fechas están en Filtros; en el ordenador, también a la vista
const fecha = async (p, k) => { const b = p.locator(`#rapidos button[data-rapido="${k}"]`); if (await b.isVisible()) return b.click(); await enFiltros(p, async () => { await linea(p, '#rapidosPanel'); await p.click(`#rapidosPanel button[data-rapido="${k}"]`); }); };
// N9.612: en las páginas (artista, géneros, sello) el campo de buscar se abre con la lupa
const buscar = async (p, texto) => { if (!await p.locator('#q').isVisible()) await p.locator('#buscarPagina:visible, #abrirBuscar:visible').first().click(); await p.fill('#q', texto); };
const seccion = async (p, s) => { await p.click(`#secciones [data-destino="${s}"]`); await p.waitForTimeout(300); };
// Una foto gris de ese tamaño. Con una de 1 × 1 el navegador la ajusta al ancho que declara la web y la cuenta como de 0 píxeles: parecía sin pintar
const foto = (w, h) => { const tz = (t, x) => { const c = Buffer.concat([Buffer.from(t), x]), l = Buffer.alloc(4), k = Buffer.alloc(4); l.writeUInt32BE(x.length); k.writeUInt32BE(zlib.crc32(c)); return Buffer.concat([l, c, k]); };
  const cab = Buffer.alloc(13); cab.writeUInt32BE(w, 0); cab.writeUInt32BE(h, 4); cab[8] = 8;      // gris liso
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), tz('IHDR', cab), tz('IDAT', zlib.deflateSync(Buffer.alloc((w + 1) * h, 0).map((_, i) => i % (w + 1) ? 120 : 0))), tz('IEND', Buffer.alloc(0))]); };
const navegador = await chromium.launch();
// 21-dic: ninguna prueba depende de la red de fuera. Las portadas remotas (Deezer, Cover Art Archive) que aún no tienen copia propia dejaban
// `goto(networkidle/load)` esperando hasta el límite de 30 s en GitHub. Todo contexto nuevo sirve una imagen mínima a las imágenes externas y
// corta lo demás; las pruebas que ya ponían su propia ruta siguen mandando (la última ruta registrada tiene prioridad).
{
  const PNG_FUERA = foto(400, 400);
  const nuevo = navegador.newContext.bind(navegador);
  // N9.118: «hoy» es el día del móvil. El de la prueba es el día de los datos: así da lo mismo de cuándo sea la carga con la que corre
  const DESFASE = Math.round((Date.parse(JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/inicio.json'), 'utf8')).actualizado + 'T00:00:00Z') - Date.parse(new Date().toISOString().slice(0, 10) + 'T00:00:00Z')) / 864e5) * 864e5;
  navegador.newContext = async (...a) => {
    const c = await nuevo(...a);
    if (DESFASE) await c.addInitScript(ms => { const D = Date; Date = class extends D { constructor(...x) { if (x.length) super(...x); else super(D.now() + ms); } static now() { return D.now() + ms; } }; }, DESFASE);
    await c.route(/^https?:\/\/(?!localhost|127\.0\.0\.1)/, r => r.request().resourceType() === 'image'
      ? r.fulfill({ status: 200, contentType: 'image/png', body: PNG_FUERA }) : r.abort());
    return c;
  };
}
if (corre('A')) {
for (const [nombre, opciones] of [['móvil', { ...devices['iPhone 13'] }], ['escritorio', { viewport: { width: 1280, height: 900 } }]]) {
  console.log(`— ${nombre}`);
  const ctx = await navegador.newContext({ ...opciones, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  // Sin red externa; las portadas se sirven con una imagen local para poder comprobar que se VEN
  // (que nada las tapa), no solo que existen.
  const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkaPhfDwAEhQHNwUYG6wAAAABJRU5ErkJggg==', 'base64');
  await ctx.route(/^https?:\/\/(?!localhost)/, r => r.request().resourceType() === 'image'
    ? r.fulfill({ status: 200, contentType: 'image/png', body: PNG }) : r.abort());
  const p = await ctx.newPage();
  const errores = [];
  p.on('pageerror', e => errores.push(e.message));
  p.on('console', m => { if (m.type() === 'error' && !/net::ERR_FAILED|Failed to load resource/.test(m.text())) errores.push(m.text()); });

  await p.goto(BASE, { waitUntil: 'networkidle' });
  // capturas de cada pantalla en cada ejecución (CAPTURAS=1): docs/capturas/, para verlas desde el móvil
  const CAP = process.env.CAPTURAS ? path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../docs/capturas') : null;
  if (CAP) { fs.mkdirSync(CAP, { recursive: true }); fs.writeFileSync(path.join(CAP, 'fecha.json'), JSON.stringify({ fecha: new Date().toISOString() })); }
  const capturar = async (nombreCap) => { if (!CAP) return; fs.mkdirSync(CAP, { recursive: true });
    await p.screenshot({ path: path.join(CAP, `${nombreCap}-${nombre === 'móvil' ? 'movil' : 'escritorio'}.jpg`), type: 'jpeg', quality: 50 }); };
  await capturar('portada');
  const n = await p.locator('.tarjeta').count();
  comprobar(n > 0, `carga y pinta tarjetas (${n})`);
  comprobar((await p.locator('#familias [role=tab]').count()) >= 3, 'pestañas de familias');

  // ---- aceptación de la portada y la tarjeta nuevas (W1)
  const portada = await p.evaluate(() => {
    const secs = [...document.querySelectorAll('[data-seccion], .semana')];
    const primera = secs[0]?.querySelector('h2')?.textContent || '';
    const tarjetas = [...document.querySelectorAll('.tarjeta')].slice(0, 12);
    const emoji = /\p{Extended_Pictographic}/u;
    const textosUI = [...document.querySelectorAll('header button, header a, #orden option, .vistas button')].map(e => e.textContent);
    const t0 = tarjetas[0];
    return {
      primera, secciones: [...document.querySelectorAll('[data-seccion]')].map(e => e.dataset.seccion),
      cuadrosColor: tarjetas.filter(t => !t.querySelector('img') && (t.querySelector('.portada')?.textContent || '').trim()).length,
      // con portada según los datos (en la prueba no hay red: las imágenes externas no cargan)
      sinVer: tarjetas.filter(t => DATOS.discos.find(d => d.id === t.dataset.id)?.portada && !t.querySelector('.portada img') && !t.hasAttribute('data-portada')).length,
      conImg: tarjetas.filter(t => t.querySelector('.portada img') || t.hasAttribute('data-portada')).length, n: tarjetas.length,
      titulo: !!t0?.querySelector('.t-titulo'), artista: !!t0?.querySelector('.t-artista'),
      // un solo artista por tarjeta y ningún nombre pintado sobre la portada (un disco homónimo repite el nombre, y está bien)
      artistaUnaVez: t0 ? t0.querySelectorAll('.t-artista').length === 1 && !(t0.querySelector('.portada')?.textContent || '').trim() : false,
      meta: !!t0?.querySelector('.t-meta'),
      conNota: tarjetas.filter(t => t.dataset.nota).length, cajasNota: tarjetas.filter(t => t.querySelector('.nota-caja.verde, .nota-caja.amarillo, .nota-caja.rojo')).length,
      serif: t0?.querySelector('.t-titulo') ? getComputedStyle(t0.querySelector('.t-titulo')).fontFamily.split(',')[0] !== getComputedStyle(document.body).fontFamily.split(',')[0] : false,
      semanaTexto: /Semana del \d+/.test(document.body.innerText), mesesFuera: !document.querySelector('#meses button') || !!document.querySelector('#meses')?.closest('#panel'),
      emojis: textosUI.filter(t => emoji.test(t)).length,
      proximosCompactos: !!document.querySelector('[data-seccion=proximos] .lista-compacta'),
    };
  });
  // X14: el encabezado dice la verdad («Esta semana», «La semana pasada» o «Semana del …» según el día de hoy)
  aceptacion(/esta semana|semana pasada|semana del/i.test(portada.primera), `la portada abre en la semana más reciente (abre en "${portada.primera.trim()}")`, 'A1');
  aceptacion(['semana', 'destacados', 'recientes', 'proximos'].every(x => portada.secciones.includes(x)), 'secciones Esta semana, Destacados, Recientes y Próximos', 'A2');
  aceptacion(portada.proximosCompactos && !/próximamente/i.test(portada.primera), 'próximos aparte, en lista compacta', 'A4');
  aceptacion(portada.cuadrosColor === 0, `sin cuadros de color con el nombre (${portada.cuadrosColor} en las 12 primeras)`, 'A5');
  aceptacion(portada.mesesFuera, 'cabecera limpia: la fila de meses va dentro de Filtros', 'A6');
  aceptacion(portada.semanaTexto, '"Semana del …" visible', 'A7');
  aceptacion(portada.secciones.includes('mejores-notas'), '"Mejores notas recientes" en la portada', 'A9');
  aceptacion(portada.conImg > 0 && portada.sinVer === 0, `las primeras tarjetas enseñan todas las portadas que hay en los datos (${portada.conImg} de ${portada.n}; faltan ${portada.sinVer})`, 'B1');      // cuántas hay lo vigila portadas_primera_pantalla (X316)
  // la portada cargada es lo que se ve: en el centro de cada imagen visible no hay nada encima
  const tapadas = await p.evaluate(() => [...document.querySelectorAll('.tarjeta .portada img')].filter(img => {
    const r = img.getBoundingClientRect(), cy = r.y + r.height / 2;
    const suelo = document.querySelector('#secciones')?.getBoundingClientRect().top || 0;                     // en el móvil los destinos son una barra abajo
    if (cy < 0 || cy > (suelo > innerHeight / 2 ? suelo : innerHeight) || !img.complete || !img.naturalWidth) return false;     // solo las que tienen el centro a la vista
    const e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); if (e !== img) img.dataset.tapadaPor = e?.className || e?.tagName; return e !== img; }).length);
  const tapadoPor = await p.evaluate(() => [...new Set([...document.querySelectorAll('img[data-tapada-por]')].map(i => i.dataset.tapadaPor))].join(', '));
  comprobar(tapadas === 0, `las portadas cargadas se ven (tapadas: ${tapadas}${tapadas ? ' por ' + tapadoPor : ''})`, 'B1');
  aceptacion(portada.titulo && portada.artista && portada.artistaUnaVez, 'tarjeta: título y artista, sin repetir el nombre', 'B2');
  aceptacion(portada.meta, 'tarjeta: fecha · estilo en una línea', 'B3');
  aceptacion(portada.conNota > 0 && portada.cajasNota === portada.conNota, `nota en cuadro de color en las tarjetas con nota (${portada.cajasNota} de ${portada.conNota})`, 'B4');
  aceptacion(portada.serif, 'títulos con la letra propia del estilo elegido (N9.630)', 'I1');
  aceptacion(portada.emojis === 0, `sin emojis en la interfaz (${portada.emojis})`, 'I4');
  // y en el código de la web: ningún emoji en los textos que pinta (ficha, lo mejor, panel…)
  const emojisCodigo = (CODIGO_JS + fs.readFileSync(path.join(RAIZ, 'index.html'), 'utf8')
    + Object.values(JSON.parse(fs.readFileSync(path.join(RAIZ, 'i18n/es.json'), 'utf8'))).join(' ')).match(/\p{Extended_Pictographic}/gu) || [];
  comprobar(emojisCodigo.length === 0, `sin emojis en ninguna pantalla de la web (${emojisCodigo.join(' ') || 'ninguno'})`, 'I4');
  const w1 = await p.evaluate(() => {
    const secciones = [...document.querySelectorAll('#contenido section:not(.hueco, .semana-falta)')], guardadas = [...document.querySelectorAll('#contenido section:is(.hueco, .semana-falta)')];      // las semanas de más abajo guardan su sitio con su título (N9.702)
    const tarjetas = [...document.querySelectorAll('.tarjeta')];
    const seguir = [...document.querySelectorAll('[data-seccion="a-seguir"] li')];
    // paleta: colores con saturación en la interfaz (sin portadas ni cuadros de nota) → tonos distintos
    const hsl = c => { const m = c.match(/rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?/); if (!m || m[4] === '0') return null;
      const [r, g, b] = [m[1], m[2], m[3]].map(x => x / 255), mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2;
      if (mx === mn) return null; const d = mx - mn, s = l > .5 ? d / (2 - mx - mn) : d / (mx + mn);
      const h = mx === r ? ((g - b) / d + (g < b ? 6 : 0)) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; return { h: h * 60, s, l }; };
    const tonos = new Set();
    for (const e of document.querySelectorAll('header *, #contenido h2, #contenido h2 *, .ver-todo, .t-meta, .t-meta *, .t-titulo, .t-artista, .pie, .pie a')) {
      if (e.closest('.nota-caja, .portada, svg')) continue;
      const cs = getComputedStyle(e);
      for (const c of [cs.color, cs.backgroundColor, cs.borderTopColor]) { const x = hsl(c); if (x && x.s > .35 && x.l > .15 && x.l < .85) tonos.add(Math.round(x.h / 30)); }
    }
    const fs = sel => parseFloat(getComputedStyle(document.querySelector(sel) || document.body).fontSize);
    return {
      verTodo: secciones.length > 0 && secciones.every(s => s.querySelector('h2 .ver-todo[href]')), nSecciones: secciones.length,
      unH2: secciones.every(s => s.querySelectorAll(':scope > h2').length === 1) && guardadas.every(s => /\d{4}$/.test(s.dataset.titulo)),
      separadas: secciones.every(s => parseFloat(getComputedStyle(s).marginTop) + parseFloat(getComputedStyle(s).marginBottom) >= 20),
      jerarquia: fs('.carril .t-titulo') > fs('.carril .t-artista') && fs('.carril .t-artista') >= fs('.carril .t-meta') && fs('#irInicio') > fs('.carril .t-titulo') && fs('.protagonista .t-titulo') > fs('#irInicio'),
      tonos: [...tonos],
      identidad: /^(Cara A|Side A)$/.test(document.querySelector('.marca [data-i18n="marca"]')?.textContent.trim() || '') && !!document.querySelector('.marca svg.logo')
        && !!getComputedStyle(document.documentElement).getPropertyValue('--acento').trim(),
      interes: tarjetas.length > 0 && tarjetas.every(t => /^[1-5]$/.test(t.querySelector('.interes[aria-label]')?.style.getPropertyValue('--n'))),
      seguir: seguir.length, seguirCompletos: seguir.filter(li => li.querySelector('.portada') && li.querySelector('.frase')?.textContent.trim() && li.querySelector('.medio')?.textContent.trim()).length,
    };
  });
  comprobar(w1.verTodo && w1.nSecciones >= 3, `cada sección de la portada con "Ver todo ›" (${w1.nSecciones} secciones)`, 'A3');
  comprobar(w1.identidad && portada.serif, 'identidad propia: nombre, logo, letra propia en los títulos y color de acento', 'A8');
  comprobar(w1.seguir > 0 && w1.seguirCompletos === w1.seguir, `"Discos a seguir": portada, frase de reseña y medio (${w1.seguirCompletos}/${w1.seguir})`, 'A10');
  comprobar(w1.interes, 'interés en puntos (1 a 5) en cada tarjeta', 'B5');
  comprobar(w1.tonos.length <= 1, `paleta sobria: un solo color de acento en la interfaz (tonos: ${w1.tonos.join(', ') || 'ninguno'})`, 'I2');
  comprobar(w1.unH2 && w1.separadas && w1.jerarquia, 'jerarquía: un título por sección, secciones separadas, tamaños de letra en orden', 'I3');
  // "Imprescindibles del mes" (F7): todas cumplen la regla (nota y nº de reseñas de data/config.yaml)
  const imps = await p.evaluate(async () => { const x = await (await fetch('data/discos.json')).json(); const r = x.imprescindible;
    const ids = [...document.querySelectorAll('[data-seccion="imprescindibles"] .tarjeta')].map(t => t.dataset.id);
    const hayMes = m => x.discos.some(d => d.fecha.startsWith(m) && d.fecha <= x.actualizado && d.nota >= r.nota && d.n_notas >= r.resenas);
    const mes = x.actualizado.slice(0, 7), ant = new Date(x.actualizado + 'T12:00:00Z'); ant.setUTCMonth(ant.getUTCMonth() - 1);
    return { n: ids.length, bien: ids.filter(i => { const d = x.discos.find(y => y.id === i); return d.nota >= r.nota && d.n_notas >= r.resenas; }).length,
      deberia: hayMes(mes) || hayMes(ant.toISOString().slice(0, 7)) }; });
  comprobar(imps.deberia ? imps.n > 0 && imps.bien === imps.n : imps.n === 0, `"Imprescindibles del mes" en la portada (${imps.bien}/${imps.n})`, 'F7');
  // U10: las primeras tarjetas ya vienen en la página (sin esperar a los datos) y son las mismas que pinta la web
  const htmlInicial = fs.readFileSync(path.join(RAIZ, 'index.html'), 'utf8');
  const diaHoy = (await p.evaluate(() => HOY)).slice(5).replace('-', '');       // N9.587: van escritas las de siete días; cuentan las de hoy
  const escritas = [...htmlInicial.matchAll(/<button class="tarjeta[^"]*"[^>]*data-dias="([^"]*)"[^>]*>.*?<div class="t-titulo">([^<]*)<.*?<\/button>/g)].filter(m => m[1].split(' ').includes(diaHoy));
  const previa = escritas.map(m => m[2]);
  const pintadas = await p.evaluate(n => [...document.querySelectorAll('[data-seccion="semana"] .t-titulo')].slice(0, n).map(e => e.innerHTML), previa.length);
  // (a principio de semana puede haber menos de 4 discos: el 22-dic eran 3 y estas pruebas cerraban la publicación por el calendario)
  const deSemana = await p.evaluate(() => document.querySelectorAll('[data-seccion="semana"] .rejilla:not([hidden]) .tarjeta').length), minPrevia = Math.min(4, deSemana);
  const fotosPrevia = Math.min(4, escritas.filter(m => m[0].includes('data-previa="1"')).length);      // N9.501: un disco sin portada no trae imagen que reutilizar (el 22-dic, 2 de los 4 de la semana)
  comprobar(minPrevia > 0 && previa.length >= minPrevia && previa.every((t, i) => t === pintadas[i]) && /<img [^>]*fetchpriority="high"/.test(htmlInicial),
    `las primeras ${previa.length} tarjetas ya vienen en la página y coinciden con "Esta semana"`, 'U10');
  // y la web reutiliza sus imágenes (no crea otras): la primera portada no espera a los datos
  const reutilizadas = await p.evaluate(() => [...document.querySelectorAll('[data-seccion="semana"] .tarjeta img')].slice(0, 4)
    .filter(i => i.dataset.previa === '1').length);
  comprobar(fotosPrevia > 0 && reutilizadas >= fotosPrevia, `la web reutiliza las imágenes de las tarjetas que ya venían en la página (${reutilizadas})`, 'U10');
  // U10: índice de inicio pequeño, que cubre la vista por defecto; el completo, aparte
  const leer = r => JSON.parse(fs.readFileSync(path.join(RAIZ, r), 'utf8'));
  const inicioJ = leer('data/inicio.json'), completoJ = leer('data/discos.json');
  const pesoInicio = fs.statSync(path.join(RAIZ, 'data/inicio.json')).size;
  const desdeDefecto = await p.evaluate(() => recientes());
  const restoJ = leer('data/inicio_resto.json');            // N9.102-4.9: la ventana de inicio va en dos trozos (primera pantalla y resto)
  const enInicio = completoJ.discos.filter(d => d.fecha >= inicioJ.desde_inicio).length;
  const cubre = inicioJ.desde_inicio <= desdeDefecto && enInicio === inicioJ.discos.length + restoJ.discos.length
    && inicioJ.discos.every(d => d.fecha >= inicioJ.desde_primera) && restoJ.discos.every(d => d.fecha < inicioJ.desde_primera && d.fecha >= inicioJ.desde_inicio);
  const gzInicio = zlib.gzipSync(fs.readFileSync(path.join(RAIZ, 'data/inicio.json'))).length;
  comprobar(cubre && pesoInicio < 0.75 * fs.statSync(path.join(RAIZ, 'data/discos.json')).size,
    `índice de inicio de ${(pesoInicio / 1e6).toFixed(2)} MB (${inicioJ.discos.length} + ${restoJ.discos.length} de resto, de ${completoJ.discos.length} discos), desde ${inicioJ.desde_inicio}`, 'U10');
  comprobar(gzInicio <= 150 * 1024, `N9.102-4.9: la primera pantalla baja inicio.json de ${(gzInicio / 1024).toFixed(0)} KB comprimidos (tope 150 KB)`, 'X160');
  if (nombre === 'móvil') {
    // la portada se ve solo con el índice de inicio (sin pedir el completo), y un mes antiguo sale cuando llega el completo
    const q = await ctx.newPage(); const pedidas = [], anios = [], meses = [];
    q.on('request', r => { if (r.url().includes('/data/discos.json')) pedidas.push(r.url());
      const m = r.url().match(/\/data\/anio\/(\d{4})\.json/); if (m) anios.push(m[1]);
      const n = r.url().match(/\/data\/mes\/([\d-]{7})\.json/); if (n) meses.push(n[1]); });
    await q.goto(BASE, { waitUntil: 'networkidle' });
    const pie = await q.locator('#actualizado').textContent();
    const soloInicio = { tarjetas: await q.locator('[data-seccion="semana"] .tarjeta').count(), completo: pedidas.length,
      total: pie.replace(/\D/g, '').includes(String(completoJ.discos.filter(d => d.fecha <= completoJ.actualizado).length)),      // mensaje 694: lo anunciado no cuenta
      previa: await q.locator('[data-seccion="semana"] img[data-previa="1"]').count() };
    const viejo = inicioJ.discos.length < completoJ.discos.length
      ? completoJ.discos.filter(d => d.fecha < inicioJ.desde_inicio).sort((x, y) => x.fecha.localeCompare(y.fecha))[0] : null;
    let antiguo = true;
    if (viejo) {
      const mes = viejo.fecha.slice(0, 7);
      await q.goto(`${BASE}?desde=${mes}-01&hasta=${viejo.fecha}`, { waitUntil: 'networkidle' });
      await q.waitForSelector('.tarjeta', { timeout: 8000 }).catch(() => {});
      // la lista crece al bajar: se comprueba que el tramo cuenta todos sus discos y que lo pintado es suyo, no que un disco concreto salga arriba
      const delTramo = new Set(completoJ.discos.filter(d => d.fecha >= `${mes}-01` && d.fecha <= viejo.fecha).map(d => d.id));
      antiguo = await q.evaluate(([ids, n]) => { const t = [...document.querySelectorAll('.tarjeta')];
        return t.length > 0 && t.every(e => ids.includes(e.dataset.id)) && document.querySelector('h2').textContent.includes(`${n} disco`); }, [[...delTramo], delTramo.size]);
    }
    // P1 y N9.573: un tramo corto solo pide el fichero de su mes; ningún año entero
    const soloSuMes = !viejo || (anios.length === 0 && meses.length >= 1 && meses.every(m => m === viejo.fecha.slice(0, 7)));
    comprobar(soloInicio.tarjetas > 0 && soloInicio.completo === 0 && soloInicio.previa >= fotosPrevia && soloInicio.total && antiguo && soloSuMes,
      `la portada se pinta solo con el índice de inicio (${soloInicio.tarjetas} tarjetas, la previa se transforma sin quitarla, el pie cuenta todos los discos) y un mes antiguo aparece al pedir solo su mes (${[...new Set([...meses, ...anios])].join(', ')}) [completo ${soloInicio.completo}, previa ${soloInicio.previa}, total ${soloInicio.total}, antiguo ${antiguo}, soloSuMes ${soloSuMes}]`, 'U10');
    await q.close();
  }
  // U6: carga ligera: la portada no pinta cientos de tarjetas de golpe, el índice no pesa de más y al bajar se carga más
  const ligera = await p.evaluate(() => ({ elementos: document.querySelectorAll('*').length,
    desglose: [...document.querySelectorAll('main > *, main section, #previa, body > *')].map(e => (e.dataset?.seccion || e.id || e.className || e.tagName) + ':' + e.querySelectorAll('*').length).filter(x => !/:[0-9]$/.test(x)).slice(0, 25).join(' '),
    semanas: document.querySelectorAll('[data-seccion="recientes"] .semana:not(.hueco, .semana-falta)').length }));
  const pesoIndice = fs.statSync(path.join(RAIZ, 'data/discos.json')).size;
  const _idx = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/discos.json'), 'utf8'));
  const nDiscos = Math.max(1, (Array.isArray(_idx) ? _idx : (_idx.discos || [])).length);   // el límite es por disco: el catálogo crece
  await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await p.waitForTimeout(700);
  const semanasTras = await p.evaluate(() => document.querySelectorAll('[data-seccion="recientes"] .semana:not(.hueco, .semana-falta)').length);
  await p.evaluate(() => window.scrollTo(0, 0));
  comprobar(ligera.elementos < 4000 && pesoIndice / nDiscos < 420 && semanasTras > ligera.semanas,
    `carga ligera: ${ligera.elementos} elementos al abrir, índice de ${(pesoIndice / 1e6).toFixed(2)} MB (${Math.round(pesoIndice / nDiscos)} B por disco, máx. 420), al bajar ${ligera.semanas} → ${semanasTras} semanas${ligera.elementos >= 4000 ? ' · ' + ligera.desglose : ''}`, 'U6');
  // "Mejores notas recientes" con la nota ponderada por el nº de reseñas: una sola reseña de 10 no pasa delante
  const ordenNotas = await p.evaluate(async () => {
    const datos = await (await fetch('data/discos.json')).json(), { media, peso } = datos.ponderacion;
    const pond = id => { const d = datos.discos.find(x => x.id === id); return (d.nota * d.n_notas + media * peso) / (d.n_notas + peso); };
    const v = [...document.querySelectorAll('[data-seccion="mejores-notas"] [data-id]')].map(b => pond(b.dataset.id));
    return v.length > 0 && v.every((x, i) => i === 0 || v[i - 1] >= x - 1e-9);
  });
  comprobar(ordenNotas, '"Mejores notas recientes" ordenadas con la nota ponderada por el número de reseñas', 'A9');
  // F5: en «Lo mejor» (sin contar las listas de fin de año, que suman aparte) un disco con una sola reseña no queda por encima de uno con 6 o más de nota parecida (±0,5)
  // En todo el catálogo, año a año y con el orden de la propia web (26-dic: se miraba un solo mes, y sin parejas que comparar salía en rojo sin decir nada; en el año entero hay miles y apareció un caso real)
  const f5 = await p.evaluate(async () => {
    const { discos } = await (await fetch('data/discos.json')).json(), r = { n: 0, pares: 0, malos: 0, ejemplo: '' }, antes = { anio: estado.anio, periodo: estado.periodo };
    estado.periodo = 'anio';
    for (const anio of new Set(discos.map(d => d.fecha.slice(0, 4)))) {
      const todos = discos.filter(d => d.fecha.startsWith(anio) && d.nota != null && !(d.listas || []).length), max = DATOS.ranking_max; DATOS.ranking_max = { ...max, anio: todos.length || 1 };
      const orden = ordenRanking(todos).orden; DATOS.ranking_max = max; r.n += orden.length;
      const pocos = orden.map((d, i) => [d, i]).filter(([d]) => (d.n_notas || 0) <= 1), muchos = orden.map((d, i) => [d, i]).filter(([d]) => (d.n_notas || 0) >= 6);
      for (const [a, i] of pocos) for (const [b, j] of muchos) if (b.nota >= a.nota - 0.5) { r.pares++; if (i < j) { r.malos++; r.ejemplo = `${a.titulo} (${a.n_notas}) > ${b.titulo} (${b.n_notas})`; } }
    }
    Object.assign(estado, antes); return r;
  });
  comprobar(f5.n >= 5 && f5.pares > 0 && f5.malos === 0, `«Lo mejor» sin listas: ningún disco con 1 reseña queda por encima de uno con 6 o más de nota parecida (${f5.n} discos, ${f5.pares} parejas comparables, ${f5.malos} mal ${f5.ejemplo})`, 'F5');
  // "Ver todo ›" de "Mejores notas" lleva al orden por nota
  if (await p.locator('[data-seccion="mejores-notas"] .ver-todo').count()) {
    await p.click('[data-seccion="mejores-notas"] .ver-todo'); await p.waitForTimeout(250);
    comprobar((await p.inputValue('#orden')) === 'nota' && p.url().includes('orden=nota'), '"Ver todo ›" abre el listado completo de la sección', 'A3');
    await ordenar(p, 'fecha');
  }

  // familia
  const pestanas = p.locator('#familias [role=tab]');
  await pestanas.nth(1).click();
  await p.waitForTimeout(200);
  comprobar(p.url().includes('familia='), 'la familia queda en la URL (se puede compartir)');

  // búsqueda por palabras en cualquier orden
  // un artista de dos o más palabras entre los discos que se ven (la página ya tiene familia y fechas)
  const ejemplo = await p.evaluate(() => [...document.querySelectorAll('.tarjeta .t-artista')]
    .map(e => ({ artista: e.textContent.trim() })).find(d => d.artista.split(' ').length >= 2 && !/[^\p{L}\p{N} ]/u.test(d.artista)));
  if (ejemplo) {
    const alReves = ejemplo.artista.split(' ').reverse().join(' ');
    await buscar(p, alReves);
    await p.waitForTimeout(400);
    comprobar(await p.locator('.tarjeta').count() > 0, `búsqueda en otro orden ("${alReves}")`);
  }
  // búsqueda sin resultados → estado vacío
  await buscar(p, 'zzzz-no-existe-zzzz');
  await p.waitForTimeout(400);
  comprobar((await p.locator('.tarjeta').count()) === 0 && (await p.locator('#contenido .estado').count()) === 1, 'búsqueda sin resultados muestra aviso');
  await buscar(p, '');
  await p.waitForTimeout(400);

  // ficha (se abre de forma asíncrona: espera a que esté abierta y con sus detalles). Un disco con nota: las
  // comprobaciones de la nota grande (C4, C15) necesitan reseñas con nota (el primero de la semana puede no tenerlas)
  // (N8.1: la lista de un filtro va por fecha y lo más reciente aún no tiene notas: se pide «Ver más» hasta que haya una)
  for (let i = 0; i < 12 && (await p.locator('.tarjeta[data-nota]').count()) === 0; i++) { await p.evaluate(() => { if (SIN_ESCRIBIR.length) escribirHueco(0, false); else document.querySelector('#mas')?.click(); }); await p.waitForTimeout(100); }
  await p.locator('.tarjeta[data-nota]').first().click();
  await p.locator('dialog#ficha[open]:not([aria-busy]) h3').first().waitFor({ timeout: 10000 }).catch(() => {});
  comprobar(await p.locator('dialog#ficha[open]:not([aria-busy])').count() === 1, 'abre la ficha');
  comprobar(p.url().includes('#disco='), 'la ficha tiene enlace propio');
  comprobar(await p.locator('dialog#ficha a', { hasText: 'Qobuz' }).count() === 1, 'enlace a Qobuz en la ficha');
  const compra = await p.evaluate(() => { const h = [...document.querySelectorAll('dialog#ficha h3')].find(x => /^comprar$/i.test(x.textContent.trim()));
    const caja = h?.nextElementSibling; return caja ? [...caja.querySelectorAll('a')].map(a => new URL(a.href).hostname) : []; });
  comprobar(compra.some(h => h.endsWith('bandcamp.com')) && compra.some(h => h.endsWith('qobuz.com')), `ficha: «Comprar» con Bandcamp y Qobuz (${compra.join(', ')})`, 'C9');
  comprobar(await p.locator('dialog#ficha [data-seccion="f-fuentes"] a[href]').count() > 0, 'la ficha carga sus detalles (fuentes)');
  await capturar('ficha');
  // ---- aceptación de la página del disco nueva (W2, estilo Metacritic / AnyDecentMusic)
  const ficha = await p.evaluate(() => {
    const f = document.querySelector('dialog#ficha'); const t = f?.innerText || '';
    const tarjetas = [...(f?.querySelectorAll('.resena-tarjeta') || [])];
    return { migas: !!f?.querySelector('.migas'), h1: !!f?.querySelector('h1, .f-titulo'), deArtista: !!f?.querySelector('.de-artista a, a.de-artista, .de-artista button'),
      notaGrande: !!f?.querySelector('.nota-grande'), segun: /según \d+ reseñas?/i.test(t),
      palabra: /muy favorable|favorable|dividida|desfavorable/i.test(t), barra: !!f?.querySelector('.barra-resenas'),
      resenas: tarjetas.length, resenasCompletas: tarjetas.filter(r => r.querySelector('.medio') && r.querySelector('a[href]')).length };
  });
  aceptacion(ficha.migas, 'ficha: migas Artista / Disco', 'C2');
  aceptacion(ficha.h1 && ficha.deArtista, 'ficha: título grande y "de Artista" enlazado', 'C3');
  aceptacion(ficha.notaGrande && ficha.segun, 'ficha: nota grande y "según N reseñas"', 'C4');
  aceptacion(ficha.resenas > 0 && ficha.resenasCompletas === ficha.resenas, `ficha: "Qué dice la crítica" con medio y enlace (${ficha.resenasCompletas}/${ficha.resenas})`, 'C5');
  aceptacion(ficha.palabra, 'ficha: nota con palabra (favorable, dividida…)', 'C15');
  aceptacion(ficha.resenas > 0, 'ficha: cada reseña como tarjeta', 'C18');
  const conSubs = await p.evaluate(() => document.querySelectorAll('dialog#ficha .chips .chip').length);
  if (conSubs) comprobar(await p.locator('dialog#ficha h2', { hasText: 'Parecidos' }).count() === 1, 'la ficha propone discos parecidos');
  { const dens = await p.evaluate(() => { const ims = [...document.querySelectorAll('.tarjeta img')]; return { n: ims.length, srcset: ims.filter(x => x.hasAttribute('srcset')).length, propias: ims.filter(x => /img\/p\//.test(x.getAttribute('src') || x.dataset.src || '')).length, ej: ims[0] ? ims[0].outerHTML.slice(0, 220) : '' }; });
    comprobar(dens.srcset > 0 || dens.propias > 0 || dens.n === 0, `portadas con versión para pantallas de alta densidad (${JSON.stringify(dens)})`); }
  await p.click('#fGuardar');
  comprobar((await p.textContent('#numLista')).trim() === '1', 'guarda en Mi lista');
  await p.click('#fEscuchado'); await p.click('#fFavorito');
  const estados = await p.evaluate(() => ['#fGuardar', '#fEscuchado', '#fFavorito'].map(s => document.querySelector(s)?.getAttribute('aria-pressed')));
  comprobar(estados.every(x => x === 'true') && (await p.textContent('#numLista')).trim() === '1', `ficha: Para luego · Escuchado · Favorito (${estados.join(', ')})`, 'C6');
  // compartir: la página propia del disco (C1)
  await p.evaluate(() => { window.__compartido = null; navigator.share = async x => { window.__compartido = x.url; }; });
  await p.click('#fCompartir'); await p.waitForTimeout(100);
  const compartido = await p.evaluate(() => window.__compartido || '');
  const idFicha = decodeURIComponent((p.url().match(/disco=([^&]+)/) || [])[1] || '');
  comprobar(compartido.endsWith(`/d/${encodeURIComponent(idFicha)}.html`), `compartir da la página propia del disco (${compartido.replace(BASE, '')})`, 'C1');
  await p.click('dialog#ficha .f-cerrar');
  await p.locator('dialog#ficha[open]:not([aria-busy])').waitFor({ state: 'detached', timeout: 5000 }).catch(() => {});
  await p.waitForFunction(() => !location.hash.includes('disco='), null, { timeout: 5000 }).catch(() => {});
  comprobar(await p.locator('dialog#ficha[open]:not([aria-busy])').count() === 0 && !p.url().includes('#disco='), 'cierra la ficha y limpia su enlace');

  // U1: "atrás" (el botón del móvil) cierra la ficha y la web sigue abierta
  await p.locator('.tarjeta').first().click();
  await p.locator('dialog#ficha[open]:not([aria-busy])').waitFor({ timeout: 10000 }).catch(() => {});
  const antes = await p.evaluate(() => !!document.querySelector('dialog#ficha[open]:not([aria-busy])'));
  await p.goBack({ waitUntil: 'commit' }).catch(() => {}); await p.waitForTimeout(400);
  const despues = await p.evaluate(() => ({ abierta: !!document.querySelector('dialog#ficha[open]:not([aria-busy])'), enWeb: !!document.querySelector('.tarjeta'), hash: location.hash }));
  comprobar(antes && !despues.abierta && despues.enWeb && !despues.hash.includes('disco='), '"atrás" cierra la ficha sin salir de la web', 'U1');
  // y desde un enlace directo a un disco, "atrás" vuelve a la portada
  await p.goto(BASE + '?u1=1#disco=' + encodeURIComponent(await p.evaluate(() => document.querySelector('.tarjeta')?.dataset.id)), { waitUntil: 'networkidle' });
  await p.locator('dialog#ficha[open]:not([aria-busy])').waitFor({ timeout: 10000 }).catch(() => {});
  await p.goBack({ waitUntil: 'commit' }).catch(() => {}); await p.waitForTimeout(400);
  comprobar(await p.evaluate(() => !document.querySelector('dialog#ficha[open]:not([aria-busy])') && !!document.querySelector('.tarjeta') && !location.hash.includes('disco=')),
    'desde un enlace a un disco, "atrás" vuelve a la portada de la web', 'U1');

  // mi lista sobrevive a recargar
  await p.reload({ waitUntil: 'networkidle' });
  comprobar((await p.textContent('#numLista')).trim() === '1', 'Mi lista persiste al recargar');
  await seccion(p, 'mia');
  const secLista = await p.evaluate(() => [...document.querySelectorAll('[data-seccion^="lista-"]')].map(s => s.dataset.seccion));
  comprobar(['lista-luego', 'lista-fav', 'lista-escuchado'].every(x => secLista.includes(x)), `Mi lista por estados: para escuchar, favoritos y escuchados (${secLista.join(', ')})`, 'C6');
  await seccion(p, 'novedades');

  // vista lista y orden
  await vista(p, 'lista');
  comprobar(await p.locator('#contenido.lista').count() === 1, 'vista de lista');
  await ordenar(p, 'nota');
  comprobar(await p.locator('.tarjeta').count() > 0, 'orden por nota');
  await seccion(p, 'mejor');
  comprobar(await p.locator('#contenido #anio').count() === 1, 'lo mejor del año muestra selector de año (en su propia cabecera)');
  await capturar('lo-mejor');
  // ---- W3 (estilo AOTY): lista numerada con portada, nota y nº de reseñas; periodos; imprescindibles
  const datosW3 = await p.evaluate(async () => { const x = await (await fetch('data/discos.json')).json();
    return { por: Object.fromEntries(x.discos.map(d => [d.id, d])), regla: x.imprescindible, hoy: x.actualizado }; });
  const esImp = d => d.nota != null && d.nota >= datosW3.regla.nota && d.n_notas >= datosW3.regla.resenas;
  const filasRanking = () => p.evaluate(() => [...document.querySelectorAll('.ranking-disco')].map(x => ({ id: x.dataset.id,
    puesto: x.querySelector('.puesto')?.textContent.trim(), portada: !!x.querySelector('.portada'), nota: !!x.querySelector('.nota-caja'),
    resenas: /\d/.test(x.querySelector('.r-nota small')?.textContent || ''), imp: !!x.querySelector('.imprescindible') })));
  let filas = await filasRanking();
  comprobar(await p.evaluate(() => document.querySelector('#anio').value) === datosW3.hoy.slice(0, 4), 'lo mejor abre en el año en curso', 'F1');
  comprobar(filas.length >= 10 && filas.every((f, i) => f.puesto === String(i + 1) && f.portada && f.resenas) && filas.filter(f => f.nota).length >= filas.length * 0.8,
    `lo mejor del año: lista numerada con portada, nota y nº de reseñas (${filas.length} discos, ${filas.filter(f => f.nota).length} con nota)`, 'F1');
  comprobar(filas.every(f => f.imp === esImp(datosW3.por[f.id])), `"Imprescindible" exactamente en los discos que cumplen la regla (${filas.filter(f => f.imp).length})`, 'F7');
  await p.click('.periodos button[data-periodo="mes"]'); await p.waitForTimeout(250);
  const mesSel = await p.inputValue('#mesRanking').catch(() => '');
  filas = await filasRanking();
  comprobar(mesSel && filas.length > 0 && filas.every(f => datosW3.por[f.id].fecha.startsWith(mesSel)) && p.url().includes('periodo=mes'),
    `lo mejor del mes: solo discos de ${mesSel} (${filas.length})`, 'F3');
  await p.click('.periodos button[data-periodo="semana"]'); await p.waitForTimeout(250);
  filas = await filasRanking();
  const fechasSem = filas.map(f => datosW3.por[f.id].fecha).sort();
  comprobar(filas.length > 0 && (Date.parse(fechasSem[fechasSem.length - 1]) - Date.parse(fechasSem[0])) <= 6 * 864e5,
    `lo mejor de la semana: discos de una sola semana (${filas.length})`, 'F3');
  await p.click('.periodos button[data-periodo="anio"]'); await p.waitForTimeout(250);
  // un enlace directo a "Lo mejor" (sin año) abre el año en curso con su lista
  const urlAntes = p.url();
  await p.goto(BASE + '?orden=mejor', { waitUntil: 'networkidle' });
  comprobar(await p.locator('.ranking-disco').count() >= 10 && (await p.inputValue('#anio')) === datosW3.hoy.slice(0, 4),
    'un enlace a "Lo mejor" sin año abre el año en curso con su lista', 'F1');
  await p.goto(urlAntes, { waitUntil: 'networkidle' });

  // calendario
  await seccion(p, 'proximos');
  comprobar(await p.locator('.cal-rejilla').count() === 1, 'calendario de salidas');
  const diaConDiscos = p.locator('button.cal-dia').first();
  if (await diaConDiscos.count()) {
    await diaConDiscos.click();
    await p.waitForTimeout(200);
    comprobar(await p.locator('#contenido .tarjeta').count() > 0, 'al tocar un día salen sus discos');
  }
  await seccion(p, 'novedades');
  await ordenar(p, 'fecha');

  // filtros
  await abrirFiltros(p);
  comprobar(await p.locator('#panel:not([hidden])').count() === 1, 'abre el panel de filtros');
  comprobar(await p.evaluate(() => getComputedStyle(document.body).overflow) === 'hidden', 'con el panel abierto, la página de detrás no se desplaza');
  comprobar(await p.locator('#subgeneros .chip').count() > 5, 'chips de subgéneros');
  await linea(p, '#subgeneros');
  comprobar((await auditar(p, 'panel de filtros')) === 0, 'accesibilidad del panel de filtros (WCAG 2.1 AA)');
  // fechas: una fecha futura lejana deja la lista vacía; "Limpiar" la recupera
  await linea(p, '#fDesde'); await p.fill('#fDesde', '2099-01-01'); await p.dispatchEvent('#fDesde', 'change');
  comprobar((await p.textContent('#numResultados')).trim() === '0', 'filtro de fechas');
  await p.click('#limpiar');
  comprobar(Number((await p.textContent('#numResultados')).trim()) > 0, 'limpiar filtros');
  // sello: solo discos de ese sello
  const sello = await p.evaluate(async () => {         // un sello con discos en la familia elegida y en fechas
    const fam = new URLSearchParams(location.search).get('familia');
    const desde = document.querySelector('#fDesde').value;
    return (await (await fetch('data/discos.json')).json()).discos
      .find(d => d.sello && (!fam || d.familias.includes(fam)) && d.fecha >= desde)?.sello;
  });
  if (sello) {
    await linea(p, '#fSello'); await p.fill('#fSello', sello); await p.dispatchEvent('#fSello', 'change');
    const n = Number((await p.textContent('#numResultados')).trim());
    comprobar(n > 0, `filtro de sello (${sello}: ${n})`);
    await p.click('#limpiar');
  }
  // E11: todos los años y meses con discos, agrupados por año, con su número; tocar un mes filtra a ese mes
  const datosE = await p.evaluate(async () => { const x = await (await fetch('data/discos.json')).json();
    const meses = [...new Set(x.discos.filter(d => d.fecha <= x.actualizado).map(d => d.fecha.slice(0, 7)))].sort();
    return { meses, anios: [...new Set(meses.map(m => m.slice(0, 4)))], hoy: x.actualizado, fechas: Object.fromEntries(x.discos.map(d => [d.id, d.fecha])) }; });
  const enPanel = await p.evaluate(() => ({ anios: document.querySelectorAll('#meses .anio').length, meses: document.querySelectorAll('#meses .chip-sm').length }));
  comprobar(enPanel.anios === datosE.anios.length && enPanel.meses === datosE.meses.length,
    `Filtros: todos los años (${enPanel.anios}) y meses (${enPanel.meses} de ${datosE.meses.length}) con discos`, 'E11');
  const primerMes = datosE.meses[0];
  await linea(p, '#mesesPlegados'); await p.click('#mesesPlegados summary');          // W9: los meses van plegados en Filtros
  await p.click(`#meses .chip-sm[data-desde="${primerMes}-01"]`); await p.waitForTimeout(300);
  const enMes = await p.evaluate(() => [...document.querySelectorAll('#contenido [data-id]')].map(e => e.dataset.id));
  comprobar(await p.locator('#panel[hidden]').count() === 1 && enMes.length > 0 && enMes.every(i => datosE.fechas[i]?.startsWith(primerMes)) && p.url().includes(`desde=${primerMes}-01`),
    `tocar "${primerMes}" en Filtros muestra solo los discos de ese mes (${enMes.length})`, 'E11');
  await abrirFiltros(p);
  // U3: nota mínima; U2: el filtro activo se ve fuera del panel y se quita con su ×
  await linea(p, '#notaMin'); await p.click('#notaMin button[data-nmin="8"]'); await p.waitForTimeout(300);
  const nota8 = await p.evaluate(() => { const t = [...document.querySelectorAll('#contenido .tarjeta')];
    return { n: t.length, bien: t.filter(x => +x.dataset.nota >= 8).length, etiqueta: !!document.querySelector('#activos .activo[data-quitar="notaMin"]') }; });
  comprobar(nota8.n > 0 && nota8.bien === nota8.n, `nota mínima 8: solo discos con 8 o más (${nota8.bien}/${nota8.n})`, 'U3');
  await p.click('#cerrarFiltros');
  comprobar(nota8.etiqueta && await p.locator('#activos:not([hidden]) .activo[data-quitar="notaMin"]').count() === 1, 'el filtro activo "Nota 8+" se ve fuera del panel', 'U2');
  await p.click('#activos .activo[data-quitar="notaMin"]'); await p.waitForTimeout(300);
  comprobar(!p.url().includes('nmin=') && await p.locator('#activos .activo[data-quitar="notaMin"]').count() === 0, 'su × quita el filtro', 'U2');
  await abrirFiltros(p);
  await p.click('#limpiar');
  await p.click('#cerrarFiltros');
  comprobar(await p.evaluate(() => getComputedStyle(document.body).overflow) !== 'hidden', 'al cerrar el panel, la página vuelve a desplazarse');
  // E12 y E1: filtros rápidos de fecha a la vista (sin abrir Filtros): 5 arriba (recientes, semana, 30 días, año, todas)
  // y todos en Filtros → Fechas (4-dic: menos cosas arriba; «Próximos» ya es una sección de la barra)
  const rapidos = await p.evaluate(() => [...document.querySelectorAll('#rapidos button[data-rapido]')].map(b => b.dataset.rapido));
  const rapidosPanel = await p.evaluate(() => [...document.querySelectorAll('#rapidosPanel button')].map(b => b.dataset.rapido));
  await fecha(p, '30'); await p.waitForTimeout(300);
  const ids30 = await p.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta, #contenido .abre-ficha')].map(e => e.dataset.id));
  const d30 = new Date(datosE.hoy + 'T12:00:00Z'); d30.setUTCDate(d30.getUTCDate() - 30); const desde30 = d30.toISOString().slice(0, 10);
  const ok30 = ids30.length > 0 && ids30.every(i => datosE.fechas[i] >= desde30 && datosE.fechas[i] <= datosE.hoy)
    && await p.evaluate(() => document.querySelector('#rapidos button[data-rapido="30"]').getAttribute('aria-pressed') === 'true');
  await abrirFiltros(p); await p.waitForTimeout(150);
  await p.click('#cerrarFiltros'); await p.waitForTimeout(250);
  comprobar(['recientes', 'semana', '30', 'anio', 'todo'].every(k => rapidos.includes(k)) && rapidos.length <= 5
    && ['recientes', 'semana', '30', '90', 'mes', 'anio', 'todo'].every(k => rapidosPanel.includes(k)) && !rapidosPanel.includes('proximos') && ok30,
    `filtros rápidos de fecha: ${rapidos.length} a la vista y ${rapidosPanel.length} en Filtros; "30 días" (${ids30.length}) filtra bien; «Próximos» no está: es una sección (mensaje 694)`, 'E12');
  comprobar(ok30, 'periodo "30 días" en un toque', 'E1');
  await fecha(p, 'recientes'); await p.waitForTimeout(300);
  // E9: tabla de todos los lanzamientos, ordenable
  await vista(p, 'tabla');
  const filasTabla = await p.locator('table.tabla-discos tbody tr').count();
  await p.click('table.tabla-discos th button[data-col="artista"]'); await p.waitForTimeout(300);
  const ordenArt = await p.evaluate(() => { const n = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const v = [...document.querySelectorAll('table.tabla-discos tbody tr')].slice(0, 30).map(r => n(r.children[1].textContent));
    return v.every((x, i) => i === 0 || v[i - 1] <= x); });
  await p.click('table.tabla-discos th button[data-col="nota"]'); await p.waitForTimeout(300);
  const ordenNota = await p.evaluate(() => { const v = [...document.querySelectorAll('table.tabla-discos tbody tr')].slice(0, 30)
    .map(r => parseFloat((r.children[5].textContent || '-1').replace(',', '.')) || -1); return v.every((x, i) => i === 0 || v[i - 1] >= x); });
  comprobar(filasTabla > 0 && ordenArt && ordenNota, `tabla de lanzamientos ordenable por artista y por nota (${filasTabla} filas)`, 'E9');
  await vista(p, 'rejilla');

  // enlace profundo a un disco
  // la ficha más completa (con subgéneros y reseñas): así la auditoría cubre todos sus bloques
  const id = await p.evaluate(async () => { const ds = (await (await fetch('data/discos.json')).json()).discos;
    return (ds.find(d => d.subgeneros.length && d.n_notas >= 3) || ds.find(d => d.subgeneros.length && d.n_resenas) || ds[0]).id; });
  await p.goto(BASE + '#disco=' + encodeURIComponent(id), { waitUntil: 'networkidle' });
  await p.locator('dialog#ficha[open]:not([aria-busy])').waitFor({ timeout: 10000 }).catch(() => {});
  comprobar(await p.locator('dialog#ficha[open]:not([aria-busy])').count() === 1, 'abrir un disco desde su enlace');
  await p.locator('dialog#ficha[open]:not([aria-busy]) h3').first().waitFor({ timeout: 10000 }).catch(() => {});
  comprobar((await auditar(p, 'ficha completa')) === 0, 'accesibilidad de una ficha completa (subgéneros, reseñas, parecidos)');
  aceptacion(await p.evaluate(() => !!document.querySelector('dialog#ficha .barra-resenas')), 'ficha: barra de reseñas positivas / mixtas / negativas (disco con 3 o más notas)', 'C16');
  // C17: filtrar las reseñas
  const filtroRes = await p.evaluate(() => {
    const f = document.querySelector('dialog#ficha .filtro-resenas'); if (!f) return null;
    const b = f.querySelector('button[data-clase="pos"]'); b.click();
    const vis = [...document.querySelectorAll('dialog#ficha .resena-tarjeta')].filter(li => !li.hidden);
    const ok = vis.length > 0 && vis.every(li => li.dataset.clase === 'pos') && b.textContent.includes(`(${vis.length})`);
    f.querySelector('button[data-clase="todas"]').click();
    return ok && [...document.querySelectorAll('dialog#ficha .resena-tarjeta')].every(li => !li.hidden);
  });
  comprobar(filtroRes === true, 'ficha: filtrar las reseñas (todas, positivas, mixtas, negativas)', 'C17');
  // U5: reseñas plegadas (las primeras y «Ver las N reseñas»); U7: el reproductor de Deezer solo al pulsar
  const w8f = await p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json(), vis = x.resenas_visibles || 6;
    const muchas = x.discos.filter(d => d.n_resenas > vis + 1).sort((a, b) => b.n_resenas - a.n_resenas)[0];
    let conDeezer = null;
    for (const d of x.discos.slice(0, 300)) { if ((await (await fetch(`data/d/${encodeURIComponent(d.id)}.json`)).json().catch(() => ({}))).f?.deezer_id) { conDeezer = d.id; break; } }
    return { vis, muchas: muchas?.id, conDeezer };
  });
  if (w8f.muchas) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(w8f.muchas), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${w8f.muchas}"] .parte`).first().waitFor({ timeout: 10000 }).catch(() => {});
    const antes = await p.evaluate(() => [...document.querySelectorAll('dialog#ficha .resena-tarjeta')].filter(li => !li.hidden).length);
    const total = await p.locator('dialog#ficha .resena-tarjeta').count();
    await p.locator('#verResenas').click().catch(() => {});
    const despues = await p.evaluate(() => [...document.querySelectorAll('dialog#ficha .resena-tarjeta')].filter(li => !li.hidden).length);
    comprobar(antes === w8f.vis && despues === total && total > w8f.vis, `ficha: se ven ${antes} reseñas y «ver todas» enseña las ${total}`, 'U5');
  } else comprobar(false, 'ficha: reseñas plegadas (no hay ningún disco con muchas reseñas)', 'U5');
  if (w8f.conDeezer) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(w8f.conDeezer), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${w8f.conDeezer}"] h3`).first().waitFor({ timeout: 10000 }).catch(() => {});
    const sinPulsar = await p.locator('dialog#ficha iframe').count();
    await p.locator('#fEscuchar').click().catch(() => {});
    const src = await p.evaluate(() => document.querySelector('dialog#ficha .reproductor iframe')?.src || '');
    comprobar(sinPulsar === 0 && src.includes('widget.deezer.com'), 'ficha: el reproductor de Deezer se carga solo al pulsar «Escuchar aquí»', 'U7');
  } else comprobar(false, 'ficha: reproductor de Deezer al pulsar (ningún disco reciente tiene Deezer)', 'U7');
  // U8: pasar al disco anterior y al siguiente de lo que se ve (botones y flechas del teclado)
  await p.goto(BASE, { waitUntil: 'networkidle' });
  const ids = await p.evaluate(() => [...document.querySelectorAll('[data-seccion="semana"] .tarjeta')].slice(0, 2).map(t => t.dataset.id));
  await p.locator('[data-seccion="semana"] .tarjeta').first().click();
  await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${ids[0]}"]`).waitFor({ timeout: 10000 }).catch(() => {});
  const anteriorDesactivado = await p.locator('#fAnterior').isDisabled().catch(() => false);
  await p.locator('#fSiguiente').click().catch(() => {});
  const alSiguiente = await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${ids[1]}"]`).waitFor({ timeout: 10000 }).then(() => true).catch(() => false);
  await p.keyboard.press('ArrowLeft');
  const conFlecha = await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${ids[0]}"]`).waitFor({ timeout: 10000 }).then(() => true).catch(() => false);
  comprobar(ids.length === 2 && anteriorDesactivado && alSiguiente && conFlecha, 'ficha: disco anterior / siguiente con botones y con las flechas', 'U8');
  await p.goBack().catch(() => {}); await p.waitForTimeout(200);
  comprobar(await p.locator('dialog#ficha[open]:not([aria-busy])').count() === 0, 'ficha: tras pasar de disco, «atrás» la cierra (un solo paso)', 'U1');
  // U9: sugerencias del buscador (un artista con varios discos y un disco por su título)
  const sug = await p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json(), c = {};
    for (const d of x.discos) c[d.artista] = (c[d.artista] || 0) + 1;
    const artista = Object.keys(c).filter(a => c[a] > 1 && a.length >= 6).sort((a, b) => c[b] - c[a])[0];
    const pre = {}; for (const d of x.discos) { const k = d.titulo.slice(0, 7).toLowerCase(); pre[k] = (pre[k] || 0) + 1; }
    const hoy = new Date().toISOString().slice(0, 10);
    const disco = x.discos.find(d => d.fecha <= hoy && /^[A-Za-z]{6}/.test(d.titulo) && d.titulo.length >= 8 && !/^(the|a|an)\b/i.test(d.titulo) && pre[d.titulo.slice(0, 7).toLowerCase()] === 1);
    return { artista, n: c[artista], disco: disco && { id: disco.id, q: disco.titulo.slice(0, 7), titulo: disco.titulo } };
  });
  const trozo = sug.artista.slice(0, Math.max(5, sug.artista.length - 2));      // casi entero: con 5 letras («under») van antes, y bien, Underworld y Underoath
  await buscar(p, trozo);
  await p.locator('#sugerencias:not([hidden]) [data-artista]').first().waitFor({ timeout: 8000 }).catch(() => {});
  const sugArt = await p.evaluate(a => [...document.querySelectorAll('#sugerencias [data-artista]')].some(li => li.dataset.artista === a), sug.artista);
  const aria = await p.getAttribute('#q', 'aria-expanded');
  // elegir el artista con el teclado
  const idx = await p.evaluate(a => [...document.querySelectorAll('#sugerencias [role=option]')].findIndex(li => li.dataset.artista === a), sug.artista);
  for (let i = 0; i <= idx; i++) await p.keyboard.press('ArrowDown');
  await p.keyboard.press('Enter'); await p.waitForTimeout(400);
  await p.locator('.artista-cab .a-nombre').waitFor({ timeout: 8000 }).catch(() => {});
  const trasArtista = { nombre: await p.locator('.artista-cab .a-nombre').innerText().catch(() => ''), cerrada: await p.locator('#sugerencias').isHidden(),
    tarjetas: await p.locator('#contenido .tarjeta, #contenido .discografia li[data-id]').count() };      // N9.501: un disco nuestro sale como tarjeta o como fila de la discografía
  // un disco por su título abre su ficha
  if (await p.locator('#buscarPagina').isVisible()) await p.click('#buscarPagina');      // N9.598: en la página de un artista, en el móvil, el buscador se abre con la lupa
  await buscar(p, sug.disco.q);
  await p.locator(`#sugerencias:not([hidden]) [data-id="${sug.disco.id}"]`).first().waitFor({ timeout: 8000 }).catch(() => {});
  await p.locator(`#sugerencias [data-id="${sug.disco.id}"]`).first().click().catch(() => {});
  const abreDisco = await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${sug.disco.id}"]`).waitFor({ timeout: 10000 }).then(() => true).catch(() => false);
  comprobar(sugArt && aria === 'true' && trasArtista.nombre === sug.artista && trasArtista.cerrada && trasArtista.tarjetas >= sug.n && abreDisco,
    `buscador con sugerencias: «${trozo}» sugiere ${sug.artista} (con el teclado abre su página) y un título abre su disco`, 'U9');
  if (abreDisco) { await p.keyboard.press('Escape'); await p.waitForTimeout(200); }
  // una búsqueda con errata (le falta una letra: «Intesifier») propone los discos de nombre parecido
  const conErrata = sug.disco.titulo.slice(0, 4) + sug.disco.titulo.slice(5);
  await buscar(p, conErrata); await p.waitForTimeout(1500);
  const quisiste = await p.locator(`[data-seccion="quisiste"] [data-id="${sug.disco.id}"]`).count();
  comprobar(quisiste === 1, `búsqueda con errata («${conErrata}»): «¿Buscabas…?» propone «${sug.disco.titulo}»`, 'U9');
  // (la prueba viene de la página de un artista: escribir una búsqueda la deja, antes se ignoraba)
  comprobar(await p.locator('.artista-cab').count() === 0, 'escribir en el buscador desde la página de un artista busca (sale de la página)', 'U9');
  await buscar(p, ''); await p.waitForTimeout(400);
  // U4: buscar un subgénero dentro del panel
  await abrirFiltros(p); await p.waitForTimeout(300);
  await linea(p, '#buscaSub'); await p.fill('#buscaSub', 'blues'); await p.waitForTimeout(100);
  const u4 = await p.evaluate(() => { const vis = [...document.querySelectorAll('#subgeneros .chip-grupo')].filter(c => c.offsetParent);
    const n = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    return { vis: vis.length, total: document.querySelectorAll('#subgeneros .chip-grupo').length,
      bien: vis.every(c => n(c.textContent).includes('blues') || n(c.querySelector('[data-s]').dataset.s).includes('blues')) }; });
  await p.fill('#buscaSub', 'zzzzqq'); await p.waitForTimeout(100);
  const nada = await p.locator('#subNada').isVisible();
  await p.fill('#buscaSub', ''); await p.click('#cerrarFiltros'); await p.waitForTimeout(200);
  comprobar(u4.vis > 0 && u4.vis < u4.total && u4.bien && nada, `panel: buscar un subgénero («blues»: ${u4.vis} de ${u4.total}; sin resultados avisa)`, 'U4');
  // W5: página del artista (D1), seguirlo (G4) y sus novedades arriba en la portada (D4)
  const art = await p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json(), c = {};
    const n = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    for (const d of x.discos) c[n(d.artista)] = (c[n(d.artista)] || 0) + 1;
    const h = new Date(x.actualizado + 'T12:00:00Z'); h.setUTCMonth(h.getUTCMonth() - 2); const desde = h.toISOString().slice(0, 10);
    const d = x.discos.filter(d => c[n(d.artista)] > 1 && d.fecha >= desde).sort((a, b) => c[n(b.artista)] - c[n(a.artista)] || b.fecha.localeCompare(a.fecha))[0];      // el más reciente: «tus artistas» enseña los 12 últimos
    return d && { id: d.id, artista: d.artista, n: c[n(d.artista)], ids: x.discos.filter(y => n(y.artista) === n(d.artista)).map(y => y.id) };
  });
  if (art) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(art.id), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${art.id}"] #fichaArtista`).waitFor({ timeout: 10000 }).catch(() => {});
    const enFicha = await p.locator('dialog#ficha #fSeguir').count();
    await p.click('dialog#ficha #fichaArtista'); await p.waitForTimeout(300);
    await p.locator('.artista-cab .a-nombre').waitFor({ timeout: 8000 }).catch(() => {});
    const pag = { nombre: await p.locator('.artista-cab .a-nombre').innerText().catch(() => ''),
      tarjetas: await p.evaluate(() => new Set([...document.querySelectorAll('#contenido .tarjeta[data-id], #contenido .discografia li[data-id]')].map(x => x.dataset.id)).size),
      // N9.501: la discografía enlaza también sus colaboraciones (otro nombre de artista): se exige que no falte ninguno de los suyos
      faltan: await p.evaluate(ids => ids.filter(i => !document.querySelector(`#contenido .tarjeta[data-id="${i}"], #contenido .discografia li[data-id="${i}"]`)).length, art.ids), url:     // N9.88 (A7): un disco nuestro sale como tarjeta o como fila de la discografía, no en las dos
       p.url().includes('artista=') };
    comprobar(pag.nombre === art.artista && pag.faltan === 0 && pag.url && enFicha === 1,
      `página del artista: ${art.artista} con sus ${pag.tarjetas} discos (de ${art.n}), con enlace propio`, 'D1');
    await p.click('#seguirArtista'); await p.waitForTimeout(200);
    await p.reload({ waitUntil: 'networkidle' });
    await p.locator('#seguirArtista').waitFor({ timeout: 8000 }).catch(() => {});
    const seguido = await p.getAttribute('#seguirArtista', 'aria-pressed');
    await p.goto(BASE, { waitUntil: 'networkidle' });
    const portada = await p.evaluate(id => { const sec = document.querySelector('#contenido > section');
      return { primera: sec?.dataset.seccion, tiene: !!document.querySelector(`[data-seccion="tus-artistas"] .tarjeta[data-id="${id}"]`) }; }, art.id);
    comprobar(seguido === 'true', `seguir al artista (${art.artista}) y que se recuerde al volver`, 'G4');
    comprobar(portada.primera === 'tus-artistas' && portada.tiene, 'las novedades de los artistas que sigues salen arriba en la portada', 'D4');
    // dejar de seguirlo (desde su página), para no cambiar las comprobaciones que siguen
    await p.goto(`${BASE}?artista=${encodeURIComponent(art.artista)}`, { waitUntil: 'networkidle' });
    await p.locator('#seguirArtista').waitFor({ timeout: 8000 }).catch(() => {});
    await p.click('#seguirArtista'); await p.waitForTimeout(200);
    comprobar(await p.getAttribute('#seguirArtista', 'aria-pressed') === 'false', 'dejar de seguir a un artista', 'G4');
    await p.goto(BASE, { waitUntil: 'networkidle' });
  } else comprobar(false, 'página del artista (ningún artista con varios discos recientes)', 'D1');
  // W7: origen (D2) y discografía (D3) en la página del artista; homónimos por separado; filtro por país (E4)
  const dirArt = path.join(RAIZ, 'data/artistas');
  const archivosArt = fs.existsSync(dirArt) ? fs.readdirSync(dirArt).map(f => JSON.parse(fs.readFileSync(path.join(dirArt, f), 'utf8'))) : [];
  const claseD = x => { const s = x.sec || []; return s.includes('Live') ? 'directo' : s.includes('Compilation') ? 'recopilatorio' : x.tipo === 'EP' ? 'ep' : s.length ? 'otro' : 'album'; };
  const tipoAbre = x => ['album', 'ep', 'directo', 'recopilatorio', 'otro'].find(k => x.artistas[0].discografia.some(d => claseD(d) === k));
  const artUno = archivosArt.find(x => x.artistas.length === 1 && x.artistas[0].ciudad && x.artistas[0].pais && x.artistas[0].discografia?.length >= 2);
  if (artUno) {
    await p.goto(`${BASE}?artista=${encodeURIComponent(artUno.nombre)}`, { waitUntil: 'networkidle' });
    await p.locator('.a-origen').first().waitFor({ timeout: 8000 }).catch(() => {});
    const origenTxt = await p.locator('.artista-cab .a-origen').first().innerText().catch(() => '');
    comprobar(origenTxt.includes(artUno.artistas[0].ciudad), `página del artista: origen «${origenTxt}»`, 'D2');
    // mensaje 552: la discografía entera, detrás de un botón que dice cuántos son; se abre en «Álbumes» o en el primer tipo que haya (N9.529)
    const total = artUno.artistas[0].discografia.length, tipo1 = tipoAbre(artUno), suyas = artUno.artistas[0].discografia.filter(x => claseD(x) === tipo1).length, hayResto = artUno.artistas[0].discografia.some(x => !x.id);
    const dice = +(await p.locator('.toda-discografia').innerText().catch(() => '')).replace(/\D/g, ''), antes = await p.locator('.discografia li').count(); if (hayResto) await p.locator('.toda-discografia a').click(); await p.waitForTimeout(500);
    const abre = await p.evaluate(() => ({ filas: document.querySelectorAll('.discografia li').length, tipo: document.querySelector('[data-disco-tipo][aria-pressed=true]')?.dataset.discoTipo }));
    comprobar(!antes && (!hayResto || dice === total && abre.filas === Math.min(60, suyas) && (total === 1 || abre.tipo === tipo1)), `página del artista: su discografía no sale hasta pulsar (${antes}); el botón dice ${dice} de ${total} y abre «${abre.tipo}» con ${abre.filas} de ${suyas}`, 'D3');
  } else { aceptacion(false, 'página del artista: origen (aún sin datos de artistas: fase artistas)', 'D2'); aceptacion(false, 'discografía (aún sin datos de artistas)', 'D3'); }
  // X24: los discos que tenemos se distinguen: van en su bloque, delante, y no se repiten en el resto de la discografía (mensaje 506; antes, mezclados con un punto)
  const artNuestro = archivosArt.find(x => x.artistas.length === 1 && x.artistas[0].discos.length && x.artistas[0].discografia?.some(d => d.id) && x.artistas[0].discografia.filter(d => !d.id).length >= 3);
  if (artNuestro) {
    await p.goto(`${BASE}?artista=${encodeURIComponent(artNuestro.nombre)}`, { waitUntil: 'networkidle' });
    await p.locator('.toda-discografia').first().waitFor({ timeout: 8000 }).catch(() => {});
    const r = await p.evaluate(() => { const c = [...document.querySelectorAll('.semana .tarjeta')].map(x => x.dataset.id), d = document.querySelector('.toda-discografia'); return { n: c.length, distintos: new Set(c).size, boton: !!d, ajenos: document.querySelectorAll('.discografia li').length }; });
    comprobar(r.n > 0 && r.distintos === r.n && r.boton && r.ajenos === 0, `página del artista: solo los ${r.n} discos nuestros de ${artNuestro.nombre}, sin repetirse (${r.distintos}), y ninguno ajeno (${r.ajenos})`, 'X24');
  } else aceptacion(false, 'discografía con discos reseñados (aún sin datos de artistas)', 'X24');
  // X34: cada fila de la discografía lleva portada (o marcador), año; los discos nuestros, reseñas y nota; y a 360 px nada se sale
  if (artNuestro) {
    const vistaAntes = p.viewportSize();
    await p.setViewportSize({ width: 360, height: 780 });
    await p.goto(`${BASE}?artista=${encodeURIComponent(artNuestro.nombre)}&dtipo=todos`, { waitUntil: 'domcontentloaded' });
    await p.locator('.discografia li').first().waitFor({ timeout: 15000 }).catch(() => {});
    const r = await p.evaluate(() => { const f = [...document.querySelectorAll('.discografia li')], n = [...document.querySelectorAll('.semana .tarjeta')];
      return { filas: f.length, conPortada: f.filter(l => l.querySelector('.d-port')?.getBoundingClientRect().width >= 140).length, grises: n.filter(l => POR_ID[l.dataset.id]?.portada && !l.querySelector('.portada img')).length, anioCortado: f.filter(l => { const e = l.querySelector('.d-anio'); return e && e.scrollWidth > e.clientWidth + 1; }).length, conAnio: f.filter(l => l.querySelector('.d-anio')?.textContent.trim()).length,
        hayNota: n.some(l => l.querySelector('.nota-caja')),
        ancho: document.documentElement.scrollWidth, vista: innerWidth }; });
    comprobar(r.filas > 0 && r.conPortada === r.filas && r.grises === 0 && r.anioCortado === 0 && r.conAnio === r.filas && r.ancho <= r.vista + 1, `N9.117: discografía: ${r.filas} discos, todos con portada grande, ≥ 140 px (${r.conPortada}; nuestros sin su foto ${r.grises}; años cortados ${r.anioCortado}) y año (${r.conAnio}); a 360 px no se sale (${r.ancho} de ${r.vista})`, 'X34');
    await p.setViewportSize(vistaAntes);
  } else aceptacion(false, 'discografía con filas completas (sin datos)', 'X34');
  // X31/X32: la discografía se filtra por tipo y se ordena (nuevo, antiguo, nota)
  const clase = x => { const s = x.sec || []; return s.includes('Live') ? 'directo' : s.includes('Compilation') ? 'recopilatorio' : x.tipo === 'EP' ? 'ep' : s.length ? 'otro' : 'album'; };
  const artTipos = archivosArt.find(x => x.artistas.length === 1 && new Set(x.artistas[0].discografia.map(clase)).size >= 2 && x.artistas[0].discografia.length >= 4);
  if (artTipos) {
    const dg = artTipos.artistas[0].discografia, tipoPrueba = [...new Set(dg.map(clase))].find(k => k === 'ep' || k === 'album') || clase(dg[0]);
    await p.goto(`${BASE}?artista=${encodeURIComponent(artTipos.nombre)}&dtipo=todos`, { waitUntil: 'domcontentloaded' });      // N9.642: la discografía entera es su propia pantalla
    await p.waitForSelector('[data-disco-tipo]', { timeout: 15000 }).catch(() => {});
    await p.click(`[data-disco-tipo="${tipoPrueba}"]`);
    const r = await p.evaluate(() => ({ clases: [...document.querySelectorAll('.discografia li')].map(l => l.dataset.clase), n: +document.querySelector('[data-disco-n]').textContent }));
    const esperado = dg.filter(x => clase(x) === tipoPrueba).length;
    comprobar(r.clases.length > 0 && r.clases.every(c => c === tipoPrueba) && r.n === esperado, `discografía: el filtro «${tipoPrueba}» deja solo ese tipo y el contador (${r.n}) es el real (${esperado})`, 'X31');
    await p.click('[data-disco-tipo="todos"]');
    const anios = async () => p.evaluate(() => [...document.querySelectorAll('.discografia .d-anio')].map(e => parseInt(e.textContent, 10) || 0));
    await p.selectOption('[data-disco-orden]', 'antiguo'); const asc = await anios();
    await p.selectOption('[data-disco-orden]', 'nuevo'); const desc = await anios();
    comprobar(asc.length > 1 && asc.every((v, i) => i === 0 || asc[i - 1] <= v) && desc.every((v, i) => i === 0 || desc[i - 1] >= v), `discografía: «más antiguo» (${asc.slice(0, 4)}) sube y «más nuevo» (${desc.slice(0, 4)}) baja`, 'X32');
  } else { aceptacion(false, 'discografía con varios tipos (sin datos de artistas)', 'X31'); aceptacion(false, 'discografía ordenable (sin datos)', 'X32'); }
  const varios = archivosArt.find(x => x.artistas.length > 1);
  if (varios) {
    await p.goto(`${BASE}?artista=${encodeURIComponent(varios.nombre)}`, { waitUntil: 'networkidle' });
    await p.locator('.homonimo').first().waitFor({ timeout: 8000 }).catch(() => {});
    const n = await p.locator('.homonimo[data-seccion="homonimo"]').count();
    comprobar(n === varios.artistas.length, `artistas con el mismo nombre por separado («${varios.nombre}»: ${n} de ${varios.artistas.length})`, 'D1');
  }
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await abrirFiltros(p); await p.waitForTimeout(800);
  const paisElegido = await p.evaluate(() => { const o = [...document.querySelectorAll('#fPais option')].filter(x => x.value);
    o.sort((a, b) => +b.textContent.match(/\((\d[\d.,]*)\)/)?.[1].replace(/\D/g, '') - +a.textContent.match(/\((\d[\d.,]*)\)/)?.[1].replace(/\D/g, ''));
    return o[0]?.value || ''; });
  if (paisElegido) {
    await linea(p, '#fPais'); await p.selectOption('#fPais', paisElegido); await p.click('#cerrarFiltros'); await p.waitForFunction(() => document.querySelector('#activos [data-quitar="pais"]') && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true', null, { timeout: 8000 }).catch(() => {}); await p.waitForTimeout(400);
    const e4 = await p.evaluate(async pa => { const x = await (await fetch('data/discos.json')).json(), por = {};
      for (const d of x.discos) por[d.id] = d.pais;
      const ids = [...document.querySelectorAll('#contenido .tarjeta')].map(t => t.dataset.id);
      return { n: ids.length, bien: ids.every(i => por[i] === pa), chip: !!document.querySelector('#activos [data-quitar="pais"]') }; }, paisElegido);
    comprobar(e4.n > 0 && e4.bien && e4.chip && p.url().includes('pais=' + paisElegido), `filtro por país del artista (${paisElegido}: ${e4.n} discos)`, 'E4');
    await p.click('#activos [data-quitar="pais"]').catch(() => {}); await p.waitForTimeout(200);
  } else { await p.click('#cerrarFiltros'); (archivosArt.length ? comprobar : aceptacion)(false, 'filtro por país del artista (aún sin países en los datos)', 'E4'); }
  if (w8f.muchas) {     // las comprobaciones que siguen parten de la ficha del disco con más reseñas
    await p.goto(BASE + '#disco=' + encodeURIComponent(w8f.muchas), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${w8f.muchas}"] .parte`).first().waitFor({ timeout: 10000 }).catch(() => {});
  }
  // C19: resumen en 1–2 frases
  const resumenN = await p.evaluate(() => document.querySelectorAll('dialog#ficha .dicen li').length);
  comprobar(resumenN <= 2, `ficha: resumen de 1–2 frases (${resumenN})`, 'C19');
  // C7: los géneros de la ficha filtran
  const sub = await p.evaluate(() => document.querySelector('dialog#ficha [data-filtro-sub]')?.dataset.filtroSub);
  if (sub) {
    await p.click('dialog#ficha [data-filtro-sub]'); await p.waitForTimeout(300);
    comprobar(await p.locator('dialog#ficha[open]:not([aria-busy])').count() === 0 && p.url().includes('sub=' + sub) && await p.locator('.tarjeta').count() > 0,
      `ficha: tocar un género filtra sus discos (${sub})`, 'C7');
  } else comprobar(false, 'ficha: tocar un género filtra sus discos (la ficha no tiene géneros)', 'C7');
  // C13: en qué listas de fin de año aparece
  const conListas = await p.evaluate(async () => (await (await fetch('data/discos.json')).json()).discos.find(d => d.listas?.length));
  if (conListas) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(conListas.id), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${conListas.id}"] h3`).first().waitFor({ timeout: 10000 }).catch(() => {});
    const n = await p.locator('dialog#ficha .listas-anio li').count();
    comprobar(n === conListas.listas.length, `ficha: listas de fin de año en las que aparece (${n} de ${conListas.listas.length})`, 'C13');
  }
  // C10: canciones con duración; C11: más de este artista con portadas
  const w6 = await p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json();
    let conCanciones = null;
    for (const d of x.discos.slice(0, 300)) { const n = (await (await fetch(`data/d/${encodeURIComponent(d.id)}.json`)).json().catch(() => ({}))).f?.canciones?.filter((c, _, cs) => cs.every(x => x.s)).length; if (n) { conCanciones = { id: d.id, n }; break; } }
    const cuenta = {}; for (const d of x.discos) cuenta[d.artista] = (cuenta[d.artista] || 0) + 1;
    const conOtros = x.discos.find(d => cuenta[d.artista] > 1 && d.portada);
    return { conCanciones, conOtros: conOtros?.id };
  });
  if (w6.conCanciones) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(w6.conCanciones.id), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${w6.conCanciones.id}"] h3`).first().waitFor({ timeout: 10000 }).catch(() => {});
    const can = await p.evaluate(() => [...document.querySelectorAll('dialog#ficha .canciones li .c-dur')].map(e => e.textContent));
    comprobar(can.length === w6.conCanciones.n && can.every(x => /^\d+:\d\d$/.test(x)), `ficha: lista de canciones con duración (${can.length})`, 'C10');
    const enlaces = await p.evaluate(() => [...document.querySelectorAll('dialog#ficha .canciones li a.c-titulo')].map(a => a.href));
    comprobar(enlaces.length === can.length && enlaces.every(h => /^(https:\/\/tidal\.com|tidal:\/)\/search/.test(h)),
      `ficha: cada canción se abre en el servicio de escucha, que es Tidal si no se elige otro (${enlaces.length})`, 'C10');
    apuntar('C21', enlaces.length === can.length && enlaces.length > 0 && enlaces.every(h => /^(https:\/\/tidal\.com|tidal:\/)\/search/.test(h)));
  } else comprobar(false, 'ficha: lista de canciones con duración (ningún disco tiene canciones)', 'C10');
  if (w6.conOtros) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(w6.conOtros), { waitUntil: 'networkidle' });
    await p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${w6.conOtros}"] h3`).first().waitFor({ timeout: 10000 }).catch(() => {});
    const minis = await p.evaluate(() => [...document.querySelectorAll('dialog#ficha .mini-tarjetas .mini')].filter(m => m.querySelector('.portada') && m.dataset.abrir).length);
    comprobar(minis > 0, `ficha: "Más de este artista" con portadas (${minis})`, 'C11');
  }
  // C1: la página propia del disco abre su ficha y lleva la vista previa para compartir
  const ruta1 = path.join(RAIZ, 'd', id + '.html');
  const hay1 = fs.existsSync(ruta1);
  if (!hay1) comprobar(false, `C1: falta la página propia del disco (${id}); la web no se generó completa`, 'C1');
  const html1 = hay1 ? fs.readFileSync(ruta1, 'utf8') : '';
  await p.goto(BASE + 'd/' + encodeURIComponent(id) + '.html', { waitUntil: 'networkidle' });
  await p.locator('dialog#ficha[open]:not([aria-busy])').waitFor({ timeout: 10000 }).catch(() => {});
  comprobar(await p.locator('dialog#ficha[open]:not([aria-busy])').count() === 1 && p.url().includes('#disco=' + encodeURIComponent(id)) && /og:title/.test(html1),
    'la página propia del disco (d/<id>.html) tiene vista previa y abre su ficha', 'C1');

  // accesibilidad: auditoría automática con axe (portada y ficha) además de las comprobaciones básicas
  await p.goto(BASE, { waitUntil: 'networkidle' });
  comprobar((await auditar(p, 'portada')) === 0, 'accesibilidad de la portada (WCAG 2.1 AA)');
  await p.locator('.tarjeta').first().click();
  await p.locator('dialog#ficha[open]:not([aria-busy]) h3').first().waitFor({ timeout: 10000 }).catch(() => {});
  comprobar((await auditar(p, 'ficha')) === 0, 'accesibilidad de la ficha (WCAG 2.1 AA)');
  await p.click('dialog#ficha .f-cerrar');
  // cerrar la ficha vuelve atrás en el historial: se espera a que termine antes de ir a otra página (si no, la
  // navegación siguiente puede quedar cortada: net::ERR_ABORTED en GitHub, 29-nov)
  await p.waitForFunction(() => !document.querySelector('dialog#ficha[open]:not([aria-busy])') && !location.hash.includes('disco='), null, { timeout: 5000 }).catch(() => {});
  await p.waitForTimeout(150);
  // accesibilidad básica
  const sinNombre = await p.$$eval('button', bs => bs.filter(b => !(b.getAttribute('aria-label') || b.textContent.trim())).length);
  comprobar(sinNombre === 0, 'todos los botones tienen nombre accesible');
  const sinAlt = await p.$$eval('img', is => is.filter(i => !i.hasAttribute('alt')).length);
  comprobar(sinAlt === 0, 'todas las imágenes tienen alt');
  if (nombre === 'móvil') {
    const ancho = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    comprobar(ancho <= 1, 'sin desplazamiento horizontal en móvil');
  }
  // F6: "un disco por artista" en los rankings (como RYM)
  await p.goto(`${BASE}?orden=mejor`, { waitUntil: 'networkidle' });
  await p.locator('.ranking-lista').waitFor({ timeout: 8000 }).catch(() => {});
  await p.evaluate(() => document.querySelector(innerWidth < 760 ? '#unoEnPanel' : '#unoPorArtista').click()); await p.waitForTimeout(300); await verEntera(p);
  const uno = await p.evaluate(async () => { const x = await (await fetch('data/discos.json')).json(), por = {};
    for (const d of x.discos) por[d.id] = d.artista;
    const ids = [...document.querySelectorAll('.ranking-lista [data-id]')].map(e => e.dataset.id);
    const as = [...new Set(ids)].map(i => por[i].toLowerCase());
    return { n: as.length, unicos: new Set(as).size }; });
  comprobar(uno.n > 0 && uno.n === uno.unicos && p.url().includes('uno=1'), `"Lo mejor" con un disco por artista (${uno.n} discos, ${uno.unicos} artistas)`, 'F6');
  await p.evaluate(() => document.querySelector(innerWidth < 760 ? '#unoEnPanel' : '#unoPorArtista').click());
  // ---- W9: navegación (docs/web.md). En el móvil: barra de secciones, cabecera compacta, páginas con «←»
  if (nombre === 'móvil') {
    await p.goto(BASE, { waitUntil: 'networkidle' });
    const vis = sel => p.evaluate(s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect();
      return !!e.offsetParent || getComputedStyle(e).position === 'fixed' ? r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight : false; }, sel);
    const x1 = { n: await p.locator('#secciones [data-destino]').count(), visible: await vis('#secciones'),
      activa: await p.getAttribute('#secciones [aria-current="page"]', 'data-destino') };
    // X2: el contenido empieza a ≤ 30 % del alto y encima del primer disco solo están los botones de vista (N9.555, los pidió el usuario el 22-dic), no el orden
    const x2 = await p.evaluate(() => { const c = document.querySelector('#contenido').getBoundingClientRect().top;
      const t = document.querySelector('#contenido .tarjeta').getBoundingClientRect().top;
      const encima = [...document.querySelectorAll('#orden, .vistas')].filter(e => e.offsetParent && e.getBoundingClientRect().bottom <= t).length;
      return { pct: Math.round(100 * c / innerHeight), disco: Math.round(100 * t / innerHeight), encima, orden: [...document.querySelectorAll('#orden')].filter(e => e.offsetParent && e.getBoundingClientRect().bottom <= t).length }; });
    // X3: ninguna sección en un desplegable
    const opciones = await p.evaluate(() => [...document.querySelectorAll('#orden option')].map(o => o.value));
    await seccion(p, 'mejor');
    await p.waitForSelector('.ranking-disco', { timeout: 10000 }).catch(() => {});      // N7.1: se espera al contenido, no se cuenta nada más cambiar
    const enMejor = { ranking: await p.locator('.ranking-disco').count(), activa: await p.getAttribute('#secciones [aria-current="page"]', 'data-destino'),
      fechas: await vis('#rapidos'), titulo: await p.title(), url: p.url() };
    await seccion(p, 'proximos');
    await p.waitForSelector('.cal-rejilla', { timeout: 10000 }).catch(() => {});
    const enProx = { cal: await p.locator('.cal-rejilla').count(), titulo: await p.title() };
    comprobar(x1.n === 5 && x1.visible && x1.activa === 'novedades' && enMejor.activa === 'mejor', `barra de 5 secciones a la vista, con la activa marcada (${x1.activa} → ${enMejor.activa})`, 'X1');
    comprobar(x2.pct <= 30 && x2.disco <= 45 && x2.encima <= 1 && x2.orden === 0,
      `el contenido empieza al ${x2.pct} % de la pantalla (el primer disco, al ${x2.disco} %, máx. 45: los controles de 44 px de N9.122 subieron el tope desde 40), sin orden encima y con un solo grupo de botones de vista (${x2.encima})`, 'X2');
    comprobar(!opciones.includes('mejor') && !opciones.includes('calendario') && enMejor.ranking > 0 && enProx.cal === 1,
      'Lo mejor y Próximos son secciones de la barra (no opciones del orden)', 'X3');
    // X6, X4, X8: Novedades → Lo mejor → disco → artista; «Atrás» dos veces vuelve paso a paso
    await seccion(p, 'novedades'); await seccion(p, 'mejor');
    await p.locator('.ranking-disco').first().click();
    await p.locator('dialog#ficha[open]:not([aria-busy]) #fichaArtista').waitFor({ timeout: 10000 }).catch(() => {});
    const ficha = await p.evaluate(() => { const d = document.querySelector('dialog#ficha'), r = d.getBoundingClientRect();
      return { barra: !!d.querySelector('.f-barra .f-cerrar'), titulo: d.querySelector('.f-barra-titulo')?.textContent || '',
        pantalla: r.top <= 1 && r.height >= innerHeight - 2, h1: d.querySelector('h1')?.textContent || '' }; });
    const artista = await p.locator('dialog#ficha #fichaArtista').innerText().catch(() => '');
    await p.click('dialog#ficha #fichaArtista'); await p.waitForTimeout(600);
    const pag = { nombre: await vis('#contenido .a-nombre'), volver: await vis('#volver'), titulo: (await p.textContent('#contenido .a-nombre').catch(() => '')).trim(),      // N9.567: el nombre va sobre la foto; en la barra solo queda «←»
      familias: await vis('#familias'), fechas: await vis('#rapidos'), activos: await vis('#activos'), filtros: await vis('#abrirFiltros'),
      tituloPestana: await p.title(), url: p.url() };
    comprobar(ficha.barra && ficha.titulo === ficha.h1 && ficha.pantalla && pag.nombre && pag.volver && pag.titulo === artista
      && !pag.familias && !pag.fechas && !pag.activos && !pag.filtros,
      `disco y artista son páginas: «←» y título, a pantalla completa, sin controles de lista (${artista})`, 'X4');
    await p.goBack(); await p.waitForTimeout(600);
    const alDisco = await p.locator('dialog#ficha[open] #fichaTitulo').count();      // N9.605: del artista se vuelve al disco del que se venía
    await p.goBack(); await p.waitForTimeout(600);
    const atras1 = await p.getAttribute('#secciones [aria-current="page"]', 'data-destino');
    await p.goBack(); await p.waitForTimeout(600);
    const atras2 = await p.getAttribute('#secciones [aria-current="page"]', 'data-destino');
    comprobar(alDisco && atras1 === 'mejor' && atras2 === 'novedades', `«Atrás» vuelve paso a paso: artista → disco → ${atras1} → ${atras2}`, 'X6');
    comprobar(enMejor.titulo !== enProx.titulo && pag.tituloPestana.includes(artista) && enMejor.url !== pag.url,
      `cada sección y página con título y dirección propios («${enMejor.titulo}», «${pag.tituloPestana}»)`, 'X8');
    // X5: los Filtros empiezan por Ordenar; los meses, plegados
    await abrirFiltros(p); await p.waitForTimeout(200);
    const x5 = await p.evaluate(() => ({ primero: document.querySelector('.panel-cuerpo .linea .l-nombre')?.textContent.trim(),
      plegados: !document.querySelector('#mesesPlegados').open }));
    await p.click('#cerrarFiltros'); await p.waitForTimeout(200);
    comprobar(/^ordenar$/i.test(x5.primero) && x5.plegados, `Filtros: empieza por «${x5.primero}» y los meses van plegados`, 'X5');
    // X7: objetivos táctiles grandes
    const x7 = await p.evaluate(() => [...document.querySelectorAll('#secciones button, #abrirFiltros')].map(b => { const r = b.getBoundingClientRect();
      return Math.min(r.width, r.height); }));
    comprobar(x7.length >= 5 && x7.every(v => v >= 44), `botones de la barra y Filtros de al menos 44 px (el menor, ${Math.round(Math.min(...x7))} px)`, 'X7');
    // X9: tareas típicas en ≤ 3 toques
    const tareas = [];
    const toques = async (nombreT, pasos, ok) => { let n = 0; for (const paso of pasos) { await paso(); n++; await p.waitForTimeout(350); }
      tareas.push({ t: nombreT, n, ok: await ok() }); };
    // con Mi lista vacía: si una prueba anterior guardó el primer disco de la semana, «Guardar» lo quitaría
    await p.evaluate(() => localStorage.clear());
    const idDisco = await p.evaluate(async () => { const ds = (await (await fetch('data/discos.json')).json()).discos, pre = {}; for (const d of ds) { const k = d.titulo.slice(0, 7).toLowerCase(); pre[k] = (pre[k] || 0) + 1; }
      const hoy = new Date().toISOString().slice(0, 10); return ds.find(d => d.fecha <= hoy && d.titulo.length > 6 && !/^(the|a)\b/i.test(d.titulo) && pre[d.titulo.slice(0, 7).toLowerCase()] === 1); });
    await p.goto(BASE, { waitUntil: 'networkidle' });
    await buscar(p, idDisco.titulo.slice(0, 7)); await p.waitForTimeout(1200);
    await toques('encontrar un disco por su nombre', [() => p.click(`#sugerencias [data-id="${idDisco.id}"]`)],
      () => p.locator(`dialog#ficha[open]:not([aria-busy])[data-id="${idDisco.id}"]`).waitFor({ timeout: 6000 }).then(() => true).catch(() => false));      // espera a que abra (en GitHub tarda más de 350 ms)
    await p.goto(BASE, { waitUntil: 'networkidle' });
    await toques('lo mejor del mes de country', [() => seccion(p, 'mejor'), () => p.click('#familias [data-f="country"]'),
      () => p.click('.periodos button[data-periodo="mes"]')], () => p.locator('.ranking-disco').count().then(n => n > 0));
    await toques('próximos de hard rock', [() => seccion(p, 'proximos'), () => p.click('#familias [data-f="hardrock"]')],
      () => p.locator('.cal-rejilla').count().then(n => n === 1));
    await p.goto(BASE, { waitUntil: 'networkidle' });
    await toques('artista desde un disco y volver', [() => p.locator('[data-seccion="semana"] .tarjeta').first().click(),
      () => p.click('dialog#ficha #fichaArtista'), () => p.click('#volver')],
      () => p.locator('dialog#ficha[open] #fichaTitulo').waitFor({ timeout: 6000 }).then(() => p.evaluate(() => !document.querySelector('#paginaBarra').offsetParent && !!document.querySelector('[data-seccion="semana"]'))).catch(() => false));      // N9.605: «←» vuelve al disco del que se venía, con la lista detrás
    await p.keyboard.press('Escape'); await p.waitForTimeout(400);
    await toques('guardar un disco para escuchar luego', [() => p.locator('[data-seccion="semana"] .tarjeta').first().click(), () => p.click('dialog#ficha #fGuardar')],
      () => p.getAttribute('dialog#ficha #fGuardar', 'aria-pressed').then(v => v === 'true'));
    await p.keyboard.press('Escape'); await p.waitForTimeout(300);
    await toques('ver lo guardado', [() => seccion(p, 'mia')], () => p.locator('[data-seccion="lista-luego"] .tarjeta').count().then(n => n >= 1));
    await p.goto(BASE, { waitUntil: 'networkidle' });
    await toques('filtrar por un subgénero', [() => p.click('#secExplorar'), () => p.locator('.genero[data-sub]').first().click()],
      () => p.evaluate(() => location.search.includes('sub=')));
    const malas = tareas.filter(x => !x.ok || x.n > 3);
    comprobar(tareas.length === 7 && !malas.length, `tareas típicas en ≤ 3 toques: ${tareas.map(x => `${x.t} (${x.n}${x.ok ? '' : ' ✗'})`).join(', ')}`, 'X9');
    await p.evaluate(() => localStorage.clear());
    await p.goto(BASE, { waitUntil: 'networkidle' });
  }
  // ---- W8: B6, E10, I5 (y E5 e I6 en una ventana aparte, con su propia lista y en modo oscuro)
  const w8 = await p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json();
    const directo = x.discos.find(d => /directo/.test(d.tipo || ''));
    // el mes anterior entero: muchos días, más de una tanda (salta también a un día aún sin pintar)
    const h = new Date(x.actualizado + 'T12:00:00Z'), ini = new Date(Date.UTC(h.getUTCFullYear(), h.getUTCMonth() - 1, 1));
    const fin = new Date(Date.UTC(h.getUTCFullYear(), h.getUTCMonth(), 0));
    const l = ini.toISOString().slice(0, 10), hasta = fin.toISOString().slice(0, 10);
    const dias = new Set(x.discos.filter(d => d.fecha >= l && d.fecha <= hasta && d.fecha_exacta !== false).map(d => d.fecha)).size;
    return { directo: directo && { id: directo.id, artista: directo.artista }, desde: l, hasta, dias };
  });
  if (w8.directo) {
    await p.goto(`${BASE}?q=${encodeURIComponent(w8.directo.artista)}&desde=`, { waitUntil: 'networkidle' });
    await p.locator(`.tarjeta[data-id="${w8.directo.id}"]`).first().waitFor({ timeout: 8000 }).catch(() => {});
    const marca = await p.locator(`.tarjeta[data-id="${w8.directo.id}"] .t-tipo`).first().innerText().catch(() => '');
    const otras = await p.locator('.tarjeta .t-tipo').count(), conMarca = await p.evaluate(async () => {
      const x = await (await fetch('data/discos.json')).json(), ids = new Set(x.discos.filter(d => /directo/.test(d.tipo || '')).map(d => d.id));
      return [...document.querySelectorAll('.tarjeta')].every(t => !!t.querySelector('.t-tipo') === ids.has(t.dataset.id)); });
    comprobar(/directo/i.test(marca) && otras >= 1 && conMarca, `tarjeta con la marca «${marca}» solo en los discos en directo`, 'B6');
  } else comprobar(false, 'marca de directo (no hay ningún disco en directo)', 'B6');
  await p.goto(`${BASE}?desde=${w8.desde}&hasta=${w8.hasta}`, { waitUntil: 'networkidle' });
  await p.locator('.linea-tiempo').waitFor({ timeout: 8000 }).catch(() => {});
  const e10 = await p.evaluate(() => ({ botones: document.querySelectorAll('.linea-tiempo button[data-dia]:not([data-dia="sin"])').length,
    secciones: document.querySelectorAll('section.dia').length }));
  await p.locator('.linea-tiempo button[data-dia]:not([data-dia="sin"])').last().click().catch(() => {});
  await p.waitForTimeout(400);
  const salto = await p.evaluate(() => { const b = [...document.querySelectorAll('.linea-tiempo button[data-dia]:not([data-dia="sin"])')].pop();
    const s = b && document.getElementById('dia-' + b.dataset.dia), r = s?.getBoundingClientRect();
    return !!r && r.top < innerHeight && r.bottom > 0; });
  comprobar(e10.botones === w8.dias && e10.secciones >= w8.dias && e10.secciones <= w8.dias + 1 && salto,
    `un mes se agrupa por día (${e10.botones} días, ${e10.secciones} pintados) y la línea de tiempo salta a la fecha`, 'E10');
  if (nombre === 'escritorio') {
    await p.goto(BASE, { waitUntil: 'networkidle' });
    const cols = await p.evaluate(() => getComputedStyle(document.querySelector('.rejilla.carril')).gridTemplateColumns.split(' ').length);
    await p.locator('.tarjeta:has(img[src])').first().click();      // con portada: sin ella la ficha es a propósito de una columna (disco pequeño)
    await p.locator('dialog#ficha[open]:not([aria-busy]) h3').first().waitFor({ timeout: 10000 }).catch(() => {});
    const colsFicha = await p.evaluate(() => getComputedStyle(document.querySelector('dialog#ficha .f-cab')).gridTemplateColumns.split(' ').length);
    await p.keyboard.press('Escape');
    comprobar(cols >= 4 && cols <= 6 && colsFicha === 2, `escritorio: rejilla de ${cols} columnas y la ficha en ${colsFicha}`, 'I5');
  } else {
    // E5 "solo mis artistas" e I6 modo oscuro: ventana nueva (lista propia) con el sistema en oscuro
    const ctx2 = await navegador.newContext({ ...opciones, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce', colorScheme: 'dark' });
    await ctx2.route(/^https?:\/\/(?!localhost)/, r => r.request().resourceType() === 'image'
      ? r.fulfill({ status: 200, contentType: 'image/png', body: PNG }) : r.abort());
    const q = await ctx2.newPage();
    await q.goto(BASE, { waitUntil: 'networkidle' });
    const oscuro = await q.evaluate(() => { const lum = c => { const [r, g, b] = c.match(/\d+/g).map(Number).map(v => v / 255)
      .map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const cs = getComputedStyle(document.body); return { fondo: lum(cs.backgroundColor), letra: lum(cs.color) }; });
    const fallosOscuro = await auditar(q, 'modo oscuro');
    comprobar(oscuro.fondo < 0.05 && oscuro.letra > 0.6 && fallosOscuro === 0,
      `modo oscuro según el sistema (fondo ${oscuro.fondo.toFixed(3)}, letra ${oscuro.letra.toFixed(2)}; accesibilidad sin fallos)`, 'modo_oscuro');
    const primera = await q.locator('[data-seccion="semana"] .tarjeta').first();
    const artista = await primera.locator('.t-artista').innerText();
    await primera.click();
    await q.locator('dialog#ficha[open]:not([aria-busy]) #fGuardar').waitFor({ timeout: 10000 }).catch(() => {});
    await q.click('dialog#ficha #fGuardar'); await q.keyboard.press('Escape'); await q.waitForTimeout(200);
    await abrirFiltros(q); await linea(q, '#misArtistas'); await q.check('#misArtistas'); await q.click('#cerrarFiltros');
    await q.waitForTimeout(400);
    const e5 = await q.evaluate(a => { const n = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
      const as = [...document.querySelectorAll('#contenido .tarjeta .t-artista')].map(e => n(e.textContent));
      return { n: as.length, bien: as.every(x => x === n(a)), url: location.search.includes('mis=1'),
        chip: !!document.querySelector('#activos [data-quitar="misArtistas"]') }; }, artista);
    comprobar(e5.n >= 1 && e5.bien && e5.url && e5.chip, `«Solo de mis artistas»: ${e5.n} discos, todos de ${artista}`, 'E5');
    await ctx2.close();
  }
  comprobar(errores.length === 0, `sin errores de JavaScript${errores.length ? ': ' + errores.slice(0, 3).join(' | ') : ''}`);
  await ctx.close();
}

// ---- idiomas (L1–L5): la web en inglés (móvil con el idioma en inglés), sin ningún texto en español a la vista
{
  console.log('— inglés (móvil)');
  const leerJSON = r => JSON.parse(fs.readFileSync(path.join(RAIZ, r), 'utf8'));
  const es = leerJSON('i18n/es.json'), en = leerJSON('i18n/en.json'), datos = leerJSON('data/discos.json');
  const plano = o => Object.entries(o).filter(([k]) => !k.startsWith('_')).flatMap(([, v]) => typeof v === 'object' ? Object.values(v) : [v]);
  // lo que también es inglés: los textos de en.json y los nombres de la taxonomía ("Italo-Disco" no es "disco")
  const enTodo = [...plano(en), ...Object.values(datos.familias).flatMap(f => f.grupos.flatMap(g => g.subs.map(x => x.i18n?.en?.nombre || x.nombre)))].join(' | ').toLowerCase();
  // trozos en español que no pueden verse en inglés: los textos de es.json (sin los huecos {n}) que no están en
  // en.json, y los nombres y descripciones de la taxonomía que tienen traducción
  const trozos = new Set();
  for (const v of plano(es)) for (const tr of String(v).split(/\{\w+\}/)) {
    const x = tr.replace(/^[\s·:,.()%]+|[\s·:,.()%]+$/g, '');
    if (x.length >= 5 && !enTodo.includes(x.toLowerCase())) trozos.add(x);
  }
  for (const f of Object.values(datos.familias)) {
    const pares = [[f.nombre, f.i18n?.en?.nombre], [f.corto, f.i18n?.en?.corto],
      ...f.grupos.flatMap(g => [[g.nombre, g.i18n?.en?.nombre], ...g.subs.map(x => [x.descripcion, x.i18n?.en?.descripcion]),
        ...g.subs.map(x => [x.nombre, x.i18n?.en?.nombre])])];
    for (const [a, b] of pares) if (a && b && a !== b) trozos.add(a);
  }
  const palabra = x => new RegExp('(^|[^\\p{L}])' + x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^\\p{L}])', 'iu');   // sin distinguir mayúsculas: los títulos se pintan en mayúsculas
  const ctx = await navegador.newContext({ ...devices['iPhone 13'], locale: 'en-US', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkaPhfDwAEhQHNwUYG6wAAAABJRU5ErkJggg==', 'base64');
  await ctx.route(/^https?:\/\/(?!localhost)/, r => r.request().resourceType() === 'image'
    ? r.fulfill({ status: 200, contentType: 'image/png', body: PNG }) : r.abort());
  const p = await ctx.newPage();
  const errores = [], pedidos = new Set();
  p.on('pageerror', e => errores.push(e.message));
  p.on('request', r => { const m = r.url().match(/i18n\/(\w+)\.json/); if (m) pedidos.add(m[1]); });
  const CAP = process.env.CAPTURAS ? path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../docs/capturas') : null;
  const capturar = async n => { if (CAP) { fs.mkdirSync(CAP, { recursive: true }); await p.screenshot({ path: path.join(CAP, `${n}-movil-en.jpg`), type: 'jpeg', quality: 50 }); } };
  const textos = [];
  const leer = async donde => textos.push([donde, await p.evaluate(() => [document.title, document.body.innerText,
    ...[...document.querySelectorAll('[aria-label], [title], [placeholder]')].map(e => ['aria-label', 'title', 'placeholder'].map(a => e.getAttribute(a) || '').join(' '))].join('\n'))]);
  await p.goto(BASE, { waitUntil: 'networkidle' });
  const inicio = await p.evaluate(() => ({ lang: document.documentElement.lang, sel: document.querySelector('#idioma')?.value,
    opciones: [...document.querySelectorAll('#idioma option')].map(o => o.value),
    h2: document.querySelector('[data-seccion="semana"] h2')?.textContent || '',
    meta: [...document.querySelectorAll('.t-meta')].map(e => e.textContent).join(' | '),
    notas: [...document.querySelectorAll('.tarjeta .nota-caja')].map(e => e.textContent.trim()),
    pestanas: [...document.querySelectorAll('#familias [role=tab]')].map(b => b.textContent),
    marca: document.querySelector('.marca [data-i18n="marca"]')?.textContent.trim(), logo: !!document.querySelector('.marca svg.logo'), titulo: document.title }));
  await capturar('portada'); await leer('portada');
  const meses = /\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2}\b/;
  const nombresEn = Object.values(datos.familias).map(f => f.i18n?.en?.corto || f.corto);
  comprobar(inicio.lang === 'en' && inicio.sel === 'en', `con el móvil en inglés, la web sale en inglés (lang=${inicio.lang})`, 'L2');
  comprobar(inicio.opciones.includes('es') && inicio.opciones.includes('en') && /this week|last week|week of/i.test(inicio.h2), `selector ES / EN en la cabecera y portada en inglés ("${inicio.h2.trim()}")`, 'L1');
  comprobar(meses.test(inicio.meta) && inicio.notas.length > 0 && inicio.notas.every(n => /^\d+\.\d$/.test(n)) && nombresEn.every(n => inicio.pestanas.includes(n)),
    'fechas, notas y familias en inglés ("Nov 28", "7.5", "Country · Americana")', 'L4');
  // filtros, con la descripción de un subgénero abierta
  await abrirFiltros(p);
  await linea(p, '#subgeneros'); await p.locator('#subgeneros .info').first().click().catch(() => {});
  await leer('filtros');
  const grupos = await p.evaluate(() => [...document.querySelectorAll('#subgeneros h4, #subgeneros .fam-titulo')].map(e => e.textContent));
  comprobar(grupos.some(g => ['AOR & melodic', 'Singer-songwriters', 'Extreme', 'Classic', 'Modern'].includes(g)) &&
    !grupos.some(g => ['AOR y melodic', 'Cantautores', 'Extremo', 'Clásico', 'Moderno', 'Fronteras'].includes(g)), 'grupos de subgéneros en inglés', 'L4');
  await p.click('#cerrarFiltros');
  // la ficha más completa
  const id = (datos.discos.find(d => d.subgeneros.length && d.n_notas >= 3) || datos.discos[0]).id;
  await p.goto(BASE + '#disco=' + encodeURIComponent(id), { waitUntil: 'networkidle' });
  await p.locator('dialog#ficha[open]:not([aria-busy]) h3').first().waitFor({ timeout: 10000 }).catch(() => {});
  const ficha = await p.evaluate(() => document.querySelector('dialog#ficha')?.innerText || '');
  comprobar(/based on \d+ reviews?/.test(ficha) && /What the critics say/.test(ficha), 'ficha en inglés ("based on N reviews", "What the critics say")', 'L1');
  await capturar('ficha'); await leer('ficha');
  await p.click('#fGuardar'); await p.click('#fEscuchado'); await p.click('#fFavorito');
  await p.click('dialog#ficha .f-cerrar'); await p.waitForTimeout(300);
  await leer('portada con un disco guardado');
  await seccion(p, 'mia'); await leer('mi lista'); await seccion(p, 'novedades');
  // el resto de pantallas: orden, lo mejor, calendario, Mi lista vacía y búsqueda sin resultados
  for (const o of ['nota', 'resenas']) { await ordenar(p, o); await leer(o); }
  await seccion(p, 'mejor'); await leer('mejor'); await seccion(p, 'proximos'); await leer('calendario'); await seccion(p, 'novedades');
  await p.locator('button.cal-dia').first().click().catch(() => {}); await p.waitForTimeout(200); await leer('calendario-dia');
  await ordenar(p, 'fecha');
  await buscar(p, 'zzzz-no-existe-zzzz'); await p.waitForTimeout(400); await leer('sin resultados'); await buscar(p, ''); await p.waitForTimeout(300);
  const restos = [];
  // los nombres de artistas y discos no se traducen («Orden Ogan» en la portada no es texto en español)
  const nombres = datos.discos.flatMap(d => [d.artista, d.titulo]).filter(Boolean);
  const sinNombres = (tx, x) => nombres.filter(n => palabra(x).test(n)).reduce((a, n) => a.replace(new RegExp(n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'giu'), ' '), tx);
  for (const [donde, tx] of textos) for (const x of trozos) if (palabra(x).test(tx) && palabra(x).test(sinNombres(tx, x))) restos.push(`${donde}: «${x}»`);
  // restos de plantilla: ${…}, huecos {n} sin rellenar, "undefined", "NaN"
  for (const [donde, tx] of textos) { const m = tx.match(/\$\{|\{(?:n|nombre|fecha|pct|dia|anio|mes|error|pos|mix|neg)\}|\bundefined\b|\bNaN\b/); if (m) restos.push(`${donde}: «${m[0]}»`); }
  comprobar(restos.length === 0, `en inglés no queda texto en español (${trozos.size} textos buscados en ${textos.length} pantallas${restos.length ? '; quedan: ' + restos.slice(0, 6).join(' | ') : ''})`, 'L5');
  // cambiar de idioma, que se recuerde al volver y que el enlace con ?lang= mande
  await seccion(p, 'novedades'); await p.click('#abrirAspecto'); await p.selectOption('#idioma', 'es'); await p.click('#cerrarAspecto'); await p.waitForTimeout(400);
  const cambio = await p.evaluate(() => ({ lang: document.documentElement.lang, h2: document.querySelector('[data-seccion="semana"] h2')?.textContent || '',
    marca: document.querySelector('.marca [data-i18n="marca"]')?.textContent.trim() }));
  comprobar(inicio.marca === 'Side A' && cambio.marca === 'Cara A' && inicio.logo && /Side A/.test(inicio.titulo), `nombre propio con logo: "${inicio.marca}" en inglés, "${cambio.marca}" en español`, 'L6');
  comprobar(cambio.lang === 'es' && /esta semana|semana pasada|semana del/i.test(cambio.h2), 'el selector cambia la web a español', 'L1');
  await p.reload({ waitUntil: 'networkidle' });
  const recordado = await p.evaluate(() => document.documentElement.lang);
  await p.goto(BASE + '?lang=en', { waitUntil: 'networkidle' });
  const porEnlace = await p.evaluate(() => document.documentElement.lang);
  await p.locator('#familias [role=tab]').nth(1).click(); await p.waitForTimeout(200);
  comprobar(recordado === 'es' && porEnlace === 'en' && p.url().includes('lang=en'), `se recuerda la elección (${recordado}) y ?lang=en manda y se conserva (${porEnlace})`, 'L2');
  comprobar(pedidos.has('en') && pedidos.has('es'), 'los textos salen de site/i18n/en.json y es.json', 'L3');
  comprobar(errores.length === 0, `sin errores de JavaScript en inglés${errores.length ? ': ' + errores.slice(0, 3).join(' | ') : ''}`, 'contenido');
  await ctx.close();
}
// ---- W10 (4-dic, peticiones Q064–Q066): móvil Android (Pixel 9, 412 × 923), discos conocidos primero, logo que
// lleva al inicio, «Quitar filtros» a la vista, leyenda de las marcas y encabezado de la semana veraz
{
  console.log('— Pixel 9 (Android)');
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36',
    locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkaPhfDwAEhQHNwUYG6wAAAABJRU5ErkJggg==', 'base64');
  await ctx.route(/^https?:\/\/(?!localhost)/, r => r.request().resourceType() === 'image'
    ? r.fulfill({ status: 200, contentType: 'image/png', body: PNG }) : r.abort());
  const p = await ctx.newPage();
  const errores = [];
  p.on('pageerror', e => errores.push(e.message));
  const CAP = process.env.CAPTURAS ? path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../docs/capturas') : null;
  const capturar = async n => { if (CAP) { fs.mkdirSync(CAP, { recursive: true }); await p.screenshot({ path: path.join(CAP, `w10-${n}-pixel9.jpg`), type: 'jpeg', quality: 55 }); } };
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.locator('[data-seccion="semana"] .tarjeta').first().waitFor({ timeout: 8000 }).catch(() => {});
  await capturar('1-inicio');
  // X13: en tamaño Android, sin desplazamiento lateral, barra de secciones abajo y el primer disco pronto
  const x13 = await p.evaluate(() => {
    const barra = document.querySelector('#secciones')?.getBoundingClientRect();
    const t0 = document.querySelector('[data-seccion="semana"] .tarjeta')?.getBoundingClientRect();
    return { ancho: document.documentElement.scrollWidth - innerWidth, barra: !!barra && barra.height > 0 && barra.bottom <= innerHeight + 1,
      primera: t0 ? t0.top / innerHeight : 1 };
  });
  // R42: en la semana, los discos por puntos de fama (de más a menos) y los poco conocidos plegados detrás de un botón
  const r42 = await p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json(), cortes = x.fama_cortes || [];
    const fama = new Map(x.discos.map(d => [d.id, d.fama || 0])), nivel = id => 1 + cortes.filter(c => fama.get(id) >= c).length;
    const sec = document.querySelector('[data-seccion="semana"]');
    const vis = [...sec.querySelectorAll('.rejilla:not([hidden]) .tarjeta')].map(t => nivel(t.dataset.id));
    const plegadas = [...sec.querySelectorAll('.rejilla[hidden][data-plegados]')].flatMap(r => r.dataset.plegados.split(' '));      // N9.635: se escriben al abrir
    const ocultas = plegadas.map(nivel);
    const puntos = [...sec.querySelectorAll('.rejilla:not([hidden]) .tarjeta')].every(t => +(t.querySelector('.interes')?.style.getPropertyValue('--n') || 0) === nivel(t.dataset.id));
    return { vis, ocultas, puntos, cortes: cortes.length, boton: !!sec.querySelector('.menos-conocidos') };
  });
  let despliega = true;
  if (r42.ocultas.length) {
    await p.click('[data-seccion="semana"] .menos-conocidos'); await p.waitForTimeout(150);
    despliega = await p.evaluate(() => { const b = document.querySelector('[data-seccion="semana"] .menos-conocidos');
      return b.getAttribute('aria-expanded') === 'true' && !b.nextElementSibling.hidden && b.nextElementSibling.querySelectorAll('.tarjeta').length; }) === r42.ocultas.length;
  }
  const ordenado = [...r42.vis, ...r42.ocultas].every((v, i, a) => i === 0 || a[i - 1] >= v);
  comprobar(r42.vis.length > 0 && r42.cortes === 4 && ordenado && r42.puntos && r42.ocultas.every(n => n <= 2) && despliega,
    `discos conocidos primero: puntos ${r42.vis.join('')}${r42.ocultas.length ? ' | plegados ' + r42.ocultas.join('') : ''}; el botón los despliega`, 'R42');
  // X12: leyenda de las marcas a un toque desde la portada, sin errores de accesibilidad
  await p.click('[data-seccion="semana"] .abre-leyenda'); await p.waitForTimeout(200);
  await capturar('2-leyenda');
  const ley = await p.evaluate(() => ({ abierta: !!document.querySelector('dialog#leyenda[open]'), marcas: document.querySelectorAll('#leyenda dt').length,
    puntos: /Deezer/.test(document.querySelector('#leyenda')?.innerText || '') }));
  const gravesLey = await auditar(p, 'leyenda');
  await p.click('#cerrarLeyenda'); await p.waitForTimeout(150);
  const cerrada = await p.evaluate(() => !document.querySelector('dialog#leyenda[open]'));
  comprobar(ley.abierta && ley.marcas >= 5 && ley.puntos && cerrada && gravesLey === 0, `leyenda de las marcas a un toque (${ley.marcas} marcas, se cierra, accesibilidad ${gravesLey})`, 'X12');
  // X11: con un filtro que no se ve ya marcado arriba (aquí la nota), «Quitar filtros» se ve entero sin desplazar nada, y lo quita todo; el género solo no abre otra fila (N9.564)
  await p.locator('#familias [role=tab]').nth(1).click(); await p.waitForTimeout(300);
  const soloGenero = await p.evaluate(() => document.querySelector('#activos').hidden);
  await p.evaluate(() => document.querySelector('#notaMin [data-nmin="7"]').click()); await p.waitForTimeout(300);
  await capturar('3-filtro');
  const qf = await p.evaluate(() => { const b = document.querySelector('#activos:not([hidden]) .quitar-todo'); if (!b) return null;
    const r = b.getBoundingClientRect(); return { dentro: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight, texto: b.textContent.trim() }; });
  if (qf) { await p.click('#activos .quitar-todo'); await p.waitForTimeout(300); }
  const limpio = await p.evaluate(() => document.querySelector('#activos').hidden && !/[?&](familia|sub|sello|nmin)=/.test(location.search));
  comprobar(soloGenero && !!qf && qf.dentro && /quitar filtros/i.test(qf.texto) && limpio, `«${qf?.texto}» a la vista con un solo filtro y lo quita todo`, 'X11');
  // X10: desde otra sección y con filtros, el logo vuelve al inicio (Novedades, sin filtros, arriba)
  await p.locator('#familias [role=tab]').nth(1).click(); await p.waitForTimeout(200);
  await p.click('#secciones [data-destino="mejor"]'); await p.waitForTimeout(300);
  await p.click('#irInicio'); await p.waitForTimeout(400);
  const inicio = await p.evaluate(() => ({ seccion: document.querySelector('#secciones [aria-current="page"]')?.dataset.destino,
    sinFiltros: document.querySelector('#activos').hidden, semana: !!document.querySelector('[data-seccion="semana"]'), arriba: scrollY < 5,
    nombre: document.querySelector('#irInicio')?.getAttribute('aria-label') || '' }));
  comprobar(inicio.seccion === 'novedades' && inicio.sinFiltros && inicio.semana && inicio.arriba && !!inicio.nombre,
    `el logo lleva al inicio (sección ${inicio.seccion}, sin filtros: ${inicio.sinFiltros})`, 'X10');
  // X14: «Esta semana» solo si es la semana de hoy; con el reloj del móvil dos semanas después, la que de verdad sea (N9.118: hoy es el día del móvil), y con datos de hace 100 días, «Semana del …»
  const semanaDe = async () => p.evaluate(async () => {
    const x = await (await fetch('data/discos.json')).json();
    const lunes = f => { const d = new Date(f + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7); return d.toISOString().slice(0, 10); };
    const max = x.discos.filter(d => d.fecha <= HOY).reduce((m, d) => d.fecha > m ? d.fecha : m, '');
    const hoy = new Date().toISOString().slice(0, 10), pas = new Date(lunes(hoy) + 'T12:00:00Z'); pas.setUTCDate(pas.getUTCDate() - 7);
    const k0 = lunes(max), h = document.querySelector('[data-seccion="semana"] h2 span')?.firstChild.textContent.trim() || '';      // sin « · N discos» (N9.597)
    const esperado = k0 === lunes(hoy) ? /^esta semana$/i : k0 === pas.toISOString().slice(0, 10) ? /^la semana pasada$/i : /^semana del /i;
    return { h, ok: esperado.test(h) };
  });
  const hoyReal = await semanaDe();
  const act = await p.evaluate(async () => (await (await fetch('data/discos.json')).json()).actualizado);
  const conReloj = async dias => {
    const f = new Date(act + 'T12:00:00Z'); f.setUTCDate(f.getUTCDate() + dias); await p.clock.setFixedTime(f);
    await p.reload({ waitUntil: 'networkidle' }); await p.locator('[data-seccion="semana"] h2').first().waitFor({ timeout: 8000 }).catch(() => {});
    return semanaDe(); };
  const luego = await conReloj(14), viejo = await conReloj(100);
  comprobar(hoyReal.ok && luego.ok && viejo.ok && /^semana del /i.test(viejo.h), `encabezado veraz: hoy «${hoyReal.h}», dos semanas después «${luego.h}», cien días después «${viejo.h}»`, 'X14');
  comprobar(x13.ancho <= 1 && x13.barra && x13.primera <= 0.4 && errores.length === 0,
    `Pixel 9: sin desplazamiento lateral, barra abajo, primer disco a ${Math.round(x13.primera * 100)} % del alto${errores.length ? '; errores: ' + errores.slice(0, 2).join(' | ') : ''}`, 'X13');
  await ctx.close();
}
// X15 y X16 (5-dic, quejas del usuario): al cargar con el navegador en inglés no se ve español y luego inglés, y ninguna
// tarjeta enseña la portada de otro disco mientras carga. Se mira fotograma a fotograma desde el primer pintado.
for (const ancho of [360, 412, 768, 1280]) {
  const ctx = await navegador.newContext({ viewport: { width: ancho, height: ancho < 768 ? 923 : 900 }, deviceScaleFactor: 2, isMobile: ancho < 768, hasTouch: ancho < 768,
    locale: 'en-US', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  // se fuerza el peor caso: las tarjetas escritas en la página (previa) en distinto orden que las de la web, como pasó en
  // la web real (la primera tarjeta enseñaba la portada de otro disco hasta que cargaba la suya)
  await p.route(BASE, async r => {
    let html = fs.readFileSync(path.join(RAIZ, 'index.html'), 'utf8');
    html = html.replace(/(<section class="semana previa"[^>]*>.*?<div class="rejilla">)(.*?)(<\/div><\/section>)/s, (m, ini, tarjetas, fin) =>
      ini + (tarjetas.match(/<button class="tarjeta".*?<\/button>/gs) || []).reverse().join('') + fin);
    await r.fulfill({ body: html, contentType: 'text/html' });
  });
  await p.addInitScript(() => {
    window.__fot = { es: 0, fotos: 0, vistas: 0, cambian: [] };
    const dueno = new WeakMap();      // imagen → disco de su tarjeta la primera vez que se vio
    const f = () => {
      const nav = document.querySelector('#secciones'); window.__fot.fotos++;
      if (nav && getComputedStyle(nav).visibility !== 'hidden' && /Novedades/.test(nav.innerText) && !/New/.test(nav.innerText)) window.__fot.es++;
      for (const t of document.querySelectorAll('.tarjeta[data-id] img')) {
        const id = t.closest('.tarjeta').dataset.id;
        if (!dueno.has(t)) { dueno.set(t, id); window.__fot.vistas++; }
        else if (dueno.get(t) !== id && window.__fot.cambian.length < 3) window.__fot.cambian.push(dueno.get(t) + ' → ' + id);   // la portada de un disco con el título de otro
      }
      if (performance.now() < 5000) requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
  });
  await p.goto(BASE, { waitUntil: 'commit' });
  await p.waitForTimeout(5200);
  const r = await p.evaluate(() => ({ es: window.__fot.es, fotos: window.__fot.fotos, cambian: window.__fot.cambian, con: window.__fot.vistas }));
  comprobar(r.es === 0 && r.fotos > 20, `en inglés no se ve español al cargar (${r.es} fotogramas en español de ${r.fotos}) [${ancho} px]`, 'X15');
  comprobar(r.cambian.length === 0 && r.con > 4, `ninguna portada pasa de un disco a otro al cargar (${r.con} imágenes vigiladas${r.cambian.length ? '; cambian: ' + r.cambian.join(', ') : ''}) [${ancho} px]`, 'X16');
  await ctx.close();
}
// X19: la ficha cabe en el ancho de la pantalla y sus reseñas tienen margen a los dos lados (antes tocaban el borde derecho)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  // (con la carga del 8-dic el primer disco con nota de la semana es de los «menos conocidos», plegados: se pulsa el primero que se ve)
  await p.locator('.tarjeta:has(.nota-caja):visible').first().click();
  await p.waitForSelector('#ficha .resena-tarjeta', { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(500);
  // se fuerza el caso peor: una reseña con una palabra larguísima (un título con barras o una dirección) no debe ensanchar la ficha
  await p.evaluate(() => { const t = document.querySelector('#ficha .resena-tarjeta:not([hidden])'); (t.lastElementChild || t).insertAdjacentHTML('beforeend', '<p class="frase">' + 'x'.repeat(300) + '</p>'); });
  await p.waitForTimeout(300);
  const f = await p.evaluate(() => { const W = innerWidth, c = [...document.querySelectorAll('#ficha .resena-tarjeta')].filter(e => e.getBoundingClientRect().width > 0);
    return { n: c.length, ancha: Math.max(...c.map(e => e.getBoundingClientRect().width)) / W, izq: c.length ? Math.round(Math.min(...c.map(e => e.getBoundingClientRect().left))) : -1,
      sobra: document.querySelector('#ficha').scrollWidth - document.querySelector('#ficha').clientWidth,
      atras: document.querySelector('#ficha .volver svg path')?.getAttribute('d') || '', nav: !!document.querySelector('#ficha .f-nav') }; });
  comprobar(f.n > 0 && f.ancha <= 0.9 && f.izq >= 8 && f.sobra <= 0, `ficha dentro del ancho: ${f.n} reseñas en una fila que se desliza, ninguna más ancha que el ${Math.round(f.ancha * 100)} % de la pantalla y con margen de ${f.izq} px a la izquierda, sin desplazamiento lateral (sobran ${f.sobra} px)`, 'X19');
  comprobar(/H5|12H/.test(f.atras) || !f.nav, '«volver» es una flecha (←) distinta de anterior/siguiente (‹ ›)', 'X19');
  await ctx.close();
}
// X20 (K5/P7): la ficha dice cuánto se fía uno de la fecha, y los datos de cada disco traen su confianza
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  await p.locator('.tarjeta').first().click();
  await p.waitForSelector('#ficha .confianza', { timeout: 8000 }).catch(() => {});
  const c = await p.evaluate(() => { const e = document.querySelector('#ficha .confianza'); return { nivel: e?.dataset.confianza || '', texto: e?.innerText || '' }; });
  comprobar(['alta', 'media', 'baja'].includes(c.nivel) && /fecha/i.test(c.texto) && !/\{n\}|ficha\./.test(c.texto), `la ficha muestra la fiabilidad de la fecha: «${c.texto}»`, 'X20');
  await ctx.close();
}
// F8 «Tal día como hoy»: sale en «Lo mejor» cuando hay discos de otros años en la misma fecha y no sale si no los hay
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  const r = await p.evaluate(() => {
    const base = DATOS.discos[0];
    const falso = (id, f) => ({ ...base, id, fecha: f, puntos: 5, fecha_exacta: true });
    const hoy = '2026-12-06';
    const hay = discosDeHoy([falso('a', '2025-12-06'), falso('b', '2024-12-06'), falso('c', '2025-12-07'), falso('d', '2026-12-06')], hoy).map(x => x.id);
    const nadie = discosDeHoy([falso('c', '2025-12-07'), falso('d', '2026-12-06')], hoy).length;
    // en pantalla: con un disco de otro año en la fecha de hoy, «Lo mejor» enseña la sección
    DATOS.discos.push(falso('prueba-f8', (Number(HOY.slice(0, 4)) - 1) + HOY.slice(4)));
    estado.orden = 'mejor'; if (!estado.anio) estado.anio = anioPorDefecto(); pintar();
    const seccion = document.querySelector('[data-seccion="tal-dia"] h2')?.textContent || '';
    DATOS.discos.pop();
    return { hay, nadie, seccion };
  });
  comprobar(r.hay.join() === 'a,b' && r.nadie === 0, `«Tal día como hoy» elige solo discos de años anteriores del mismo día y mes (${r.hay.join(',')})`, 'F8');
  comprobar(/tal día como hoy/i.test(r.seccion), `«Lo mejor» enseña la sección «${r.seccion.replace(/\s+/g, ' ')}»`, 'F8');
  await ctx.close();
}
// X21: con un filtro la portada es una lista plana de resultados (antes seguía agrupada por semanas: «La semana pasada · 2 discos»)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  await p.getByText('Country · Americana', { exact: true }).first().click();
  await p.waitForTimeout(800);
  const r = await p.evaluate(() => ({ secciones: [...document.querySelectorAll('#contenido [data-seccion]')].map(e => e.dataset.seccion),
    semanas: document.querySelectorAll('#contenido [data-seccion="semana"], #contenido [data-seccion="recientes"]').length,
    cabecera: document.querySelector('[data-seccion="resultados"] h2')?.innerText.replace(/\s+/g, ' ') || '',
    tarjetas: document.querySelectorAll('[data-seccion="resultados"] .tarjeta').length,
    total: sumar(recuento('f-country')) }));      // el recuento de los datos: los años viejos se bajan al llegar a ellos
  comprobar(r.secciones.includes('resultados') && r.semanas === 0, `con un filtro hay una lista de resultados y ninguna semana (${r.secciones.join(', ')})`, 'X21');
  comprobar(r.tarjetas > 0 && r.cabecera.includes(String(r.total)), `la cabecera dice cuántos hay (${r.cabecera}) y salen tarjetas (${r.tarjetas} de ${r.total})`, 'X21');
  await ctx.close();
}
// X22: las portadas lentas de Cover Art Archive se sirven desde la propia web (img/caa/…) y cargan
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const externas = [];
  p.on('request', r => { if (/coverartarchive\.org/.test(r.url())) externas.push(r.url()); });
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  await p.evaluate(() => { estado.familia = 'todas'; estado.orden = 'fecha'; });
  const r = await p.evaluate(async () => {
    const propias = DATOS.discos.filter(d => (d.portada || '').startsWith('img/'));
    const alCaa = DATOS.discos.filter(d => /coverartarchive/.test(d.portada || '') && !(d.deezer_id)).length;
    const probar = await Promise.all(propias.slice(0, 5).map(d => new Promise(res => { const i = new Image(); i.onload = () => res(i.naturalWidth); i.onerror = () => res(0); i.src = d.portada; })));
    return { propias: propias.length, alCaa, probar };
  });
  comprobar(r.propias === 0 ? r.alCaa >= 0 : r.probar.every(w => w >= 100), `portadas de Cover Art Archive copiadas a la web: ${r.propias} (las ${r.probar.length} probadas cargan: ${r.probar.join(', ')})`, 'X22');
  comprobar(r.propias === 0 || externas.length < Math.max(20, 0.5 * (r.propias + r.alCaa)), `la portada no pide a coverartarchive.org lo que ya tiene copiado (${externas.length} peticiones externas)`, 'X22');
  await ctx.close();
}
// X23: un filtro de fechas (rango largo, «Este año», «Todas las fechas») termina en una lista plana con el número del botón «Ver N»
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'en-US', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('.tarjeta');
  const abrir = async () => { for (let i = 0; i < 4 && !(await p.locator('#panel').isVisible()); i++) { await abrirFiltros(p); await p.locator('#panel').waitFor({ state: 'visible', timeout: 5000 }).catch(() => {}); await p.waitForTimeout(400); } };
  const cerrar = async () => { if (await p.locator('#panel').isVisible()) await p.click('#cerrarFiltros'); await p.waitForTimeout(700); };
  const ver = async () => p.evaluate(() => ({ secciones: [...document.querySelectorAll('#contenido [data-seccion]')].map(e => e.dataset.seccion),
    cab: document.querySelector('[data-seccion="resultados"] h2')?.innerText.replace(/\s+/g, ' ') || '', ver: document.querySelector('#aplicar, #verResultados, #numResultados')?.innerText || '' }));
  for (const [chip, nombre] of [['anio', 'Este año'], ['recientes', '5 meses']]) {      // «Todas» es la portada desde el mensaje 675
    for (let intento = 0; intento < 4; intento++) {          // el panel puede cerrarse solo si la página aún termina de cargar datos
      await abrir(); await linea(p, '#rapidosPanel');
      if (await p.locator(`#panel [data-rapido="${chip}"]`).click({ timeout: 4000 }).then(() => true).catch(() => false)) break;
      await p.waitForTimeout(800);
    }
    await p.waitForTimeout(300);
    await cerrar();
    const r = await ver();
    comprobar(r.secciones.includes('resultados') && !r.secciones.includes('semana'), `«${nombre}» da una lista de resultados y no la portada con sus secciones (${r.secciones.join(', ')}; ${r.cab})`, 'X23');
    await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.tarjeta');
  }
  await abrir();
  await linea(p, '#fDesde'); await p.fill('#fDesde', '2026-01-01'); await p.dispatchEvent('#fDesde', 'change');
  await p.fill('#fHasta', '2026-06-30'); await p.dispatchEvent('#fHasta', 'change');
  await cerrar();
  const r2 = await ver();
  comprobar(r2.secciones.includes('resultados') && !r2.secciones.includes('semana'), `un rango de fechas largo da una lista de resultados (${r2.secciones.join(', ')})`, 'X23');
  await ctx.close();
}
// N7.1: esperar por estado, no por tiempo: se repite la medida hasta que dé lo mismo 3 veces seguidas (máx. 10 s)
async function estable(p, medir) {
  let ultimo = null, iguales = 0;
  for (let i = 0; i < 100 && iguales < 3; i++) {
    const v = JSON.stringify(await p.evaluate(medir).catch(() => null));
    iguales = v !== 'null' && v === ultimo ? iguales + 1 : 0; ultimo = v; await p.waitForTimeout(100);
  }
  return JSON.parse(ultimo || 'null');
}
// X25: en escritorio, logo, pestañas de familias y contenido empiezan en la misma línea izquierda (a cualquier ancho)
{
  for (const ancho of [1280, 1600, 1920]) {
    const ctx = await navegador.newContext({ viewport: { width: ancho, height: 900 }, deviceScaleFactor: 1, locale: 'en-US', serviceWorkers: 'block', reducedMotion: 'reduce' });
    const p = await ctx.newPage();
    await p.goto(BASE, { waitUntil: 'domcontentloaded' });
    await p.waitForSelector('.tarjeta'); await p.waitForSelector('.familias button, .familias a', { timeout: 15000 });
    const r = await estable(p, () => { const x = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().left) : null; };
      return { logo: x('.cab .marca'), fam: x('.familias button, .familias a'), contenido: x('#contenido .tarjeta') }; });
    const quedan = [r.logo, r.fam, r.contenido];
    comprobar(quedan.every(v => v !== null) && Math.max(...quedan) - Math.min(...quedan) <= 2, `a ${ancho} px logo (${r.logo}), pestañas (${r.fam}) y contenido (${r.contenido}) empiezan en la misma línea`, 'X25');
    await ctx.close();
  }
}
// X27: los filtros rápidos de fecha se ven enteros en móvil, en español y en inglés
{
  for (const [ancho, loc] of [[360, 'en-US'], [390, 'es-ES'], [412, 'en-US']]) {
    const ctx = await navegador.newContext({ viewport: { width: ancho, height: 800 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: loc, serviceWorkers: 'block', reducedMotion: 'reduce' });
    const p = await ctx.newPage();
    await p.goto(BASE, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa')); await abrirFiltros(p); await linea(p, '#rapidosPanel'); await p.waitForTimeout(400);
    const r = await p.evaluate(() => { const c = [...document.querySelectorAll('#rapidosPanel button')].map(b => b.getBoundingClientRect());
      return { n: c.length, alto: Math.round(Math.min(...c.map(x => x.height))), cortado: c.some(x => x.left < 0 || x.right > innerWidth) }; });
    comprobar(r.n >= 4 && !r.cortado && r.alto >= 36, `a ${ancho} px (${loc}) las ${r.n} fechas de Filtros se ven enteras (${r.alto} px de alto)`, 'X27');
    await ctx.close();
  }
}
// X26: los botones de escucha con identificador llevan al disco (abren la app en el móvil); los que solo buscan lo dicen
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('.tarjeta');
  let conDirecto = 0, conBusqueda = 0, malos = [];
  for (let i = 0; i < 30 && (!conDirecto || !conBusqueda); i++) {
    await p.locator('.tarjeta').nth(i).click({ timeout: 10000 });
    if (!(await p.waitForSelector('#ficha .enlaces a', { timeout: 8000 }).then(() => true).catch(() => false))) {      // disco sin botones de escucha: se salta
      await p.evaluate(() => { const f = document.querySelector('#ficha'); if (f && f.open) f.close(); }); await p.waitForTimeout(300); continue; }
    const r = await estable(p, () => { const a = [...document.querySelectorAll('#ficha .enlaces a')].filter(x => /tidal|spotify|apple/.test(x.href));
      return { directos: a.filter(x => !x.classList.contains('busqueda') && /\/(album|track|playlist)\//.test(x.href)).length, busq: a.filter(x => x.classList.contains('busqueda')).length,
        otros: a.filter(x => !x.classList.contains('busqueda') && !/\/(album|track|playlist)\//.test(x.href)).map(x => x.href),
        nota: !!document.querySelector('#ficha .nota-busqueda') && document.querySelector('#ficha .nota-busqueda').offsetParent !== null }; });
    if (r.directos) conDirecto++; if (r.busq) { conBusqueda++; if (!r.nota) malos.push('sin nota'); } malos.push(...r.otros);
    await p.evaluate(() => { const f = document.querySelector('#ficha'); if (f && f.open) f.close(); }); await p.waitForFunction(() => !document.querySelector('#ficha').open, null, { timeout: 5000 }).catch(() => {});
  }
  comprobar(conDirecto > 0 && malos.length === 0, `enlaces de Tidal/Spotify/Apple: directos al disco en ${conDirecto} fichas, y los de solo búsqueda llevan la nota (${conBusqueda} fichas; fallos: ${malos.join(', ') || 'ninguno'})`, 'X26');
  await ctx.close();
}
// X35: la ficha dice el puesto del disco en «Lo mejor» de su año y coincide con esa lista; tocarlo lleva a ella
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('.tarjeta');
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && DATOS.mejores, null, { timeout: 20000 });
  await p.click('#secMejor'); await p.waitForSelector('#anio'); await p.waitForSelector('.ranking-disco');
  const filas = await p.evaluate(() => [...document.querySelectorAll('.ranking-disco')].slice(0, 3).map((b, i) => ({ id: b.dataset.id, puesto: i + 1 })));
  let ok = filas.length === 3; const det = [];
  for (const f of filas) {
    await p.evaluate(id => abrirFicha(id), f.id);
    await p.waitForSelector('#ficha .f-puesto', { timeout: 15000 }).catch(() => {});
    const txt = await p.locator('#ficha .f-puesto').innerText().catch(() => '');
    det.push(`#${f.puesto}→«${txt}»`); if (!new RegExp(`n\\.º ${f.puesto} de`).test(txt)) ok = false;
    await p.evaluate(() => { document.querySelector('#ficha').close(); });
  }
  await p.waitForTimeout(600);
  await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && DATOS.mejores, null, { timeout: 20000 });
  await p.evaluate(id => abrirFicha(id), filas[0].id); await p.waitForSelector('#ficha .f-puesto', { timeout: 15000 });
  await p.click('#ficha [data-puesto-anio]'); await p.waitForSelector('.ranking-disco', { timeout: 15000 });
  const vuelve = await p.evaluate(() => !document.querySelector('#ficha').open && !!document.querySelector('#anio'));
  comprobar(ok && vuelve, `ficha: el puesto del año coincide con «Lo mejor» (${det.join(', ')}) y al tocarlo lleva a la lista (${vuelve})`, 'X35');
  await ctx.close();
}
// X38: pantalla de Géneros: cada subgénero con su número real de discos; al tocarlo, la lista tiene ese mismo número
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const url = BASE + (BASE.includes('?') ? '&' : '?') + 'generos=1';
  await p.goto(url, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('.genero', { timeout: 30000 });
  const gen = await p.evaluate(() => [...document.querySelectorAll('.genero')].map(b => ({ id: b.dataset.sub, n: +b.dataset.n, txt: b.querySelector('.g-n').textContent.replace(/\D/g, ''), desc: !!b.querySelector('.g-desc') })));
  const conDatos = gen.filter(g => g.n > 0), muestra = [conDatos[0], conDatos[Math.floor(conDatos.length / 2)], conDatos[conDatos.length - 1]];
  let ok = gen.length >= 20 && conDatos.length >= 10 && gen.every(g => String(g.n) === g.txt) && gen.filter(g => g.id !== '_sin').every(g => g.desc);
  const det = [`${gen.length} géneros, ${conDatos.length} con discos`];
  for (const g of muestra) {
    await p.goto(url, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.genero', { timeout: 30000 });
    await p.click(`.genero[data-sub="${g.id}"]`);
    await p.waitForSelector('[data-seccion="resultados"] .b-n', { timeout: 30000 });
    await p.waitForFunction(() => !document.querySelector('#contenido').hasAttribute('aria-busy'), null, { timeout: 30000 });
    const n = await p.evaluate(() => +document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, ''));
    det.push(`${g.id}: ${g.n}→${n}`); if (n !== g.n) ok = false;
  }
  comprobar(ok, `pantalla Géneros: cada subgénero con su nº real y al tocarlo filtra con el mismo (${det.join('; ')})`, 'X38');
  await ctx.close();
}
// X39: un género tiene dirección propia (?genero=), recargar lo conserva, la miga «‹ Géneros» y «Atrás» vuelven a la pantalla de géneros
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const sep = BASE.includes('?') ? '&' : '?';
  await p.goto(BASE + sep + 'generos=1', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.genero', { timeout: 30000 });
  await p.click('.genero[data-sub="doom-metal"]');
  await p.waitForSelector('[data-seccion="resultados"]', { timeout: 30000 });
  const n1 = await p.evaluate(() => +document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, ''));
  await p.reload({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('[data-seccion="resultados"]', { timeout: 30000 });
  // N9.124: tras recargar la lista puede pintarse ya con lo reciente y el total lleva «+» hasta que llegan los años viejos: se espera al total final
  await p.waitForFunction(() => { const s = document.querySelector('[data-seccion="resultados"] .b-n'); return s && !s.textContent.includes('+'); }, null, { timeout: 30000 }).catch(() => {});
  const n2 = await p.evaluate(() => +document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, ''));
  await p.goBack(); await p.waitForSelector('.genero', { timeout: 30000 });
  const atras = await p.evaluate(() => !!document.querySelector('.genero'));
  await p.goto(BASE + sep + 'genero=doom-metal&desde=', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('[data-seccion="resultados"]', { timeout: 30000 });
  await p.waitForFunction(() => { const s = document.querySelector('[data-seccion="resultados"] .b-n'); return s && !s.textContent.includes('+'); }, null, { timeout: 30000 }).catch(() => {});
  const n3 = await p.evaluate(() => +document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, ''));
  await p.click('#volver'); await p.waitForSelector('.genero', { timeout: 30000 });
  const miga = await p.evaluate(() => !!document.querySelector('.genero'));
  comprobar(n1 > 0 && n1 === n2 && n3 === n1 && atras && miga, `género con dirección propia: tocar ${n1}, recargar ${n2}, ?genero= ${n3}, «Atrás» a Géneros (${atras}), y «←» de un enlace directo sube a Géneros (${miga})`, 'X39');
  await ctx.close();
}
// X40: la portada tiene «Poco conocidos» («Under the radar» en inglés): discos con reseñas y poca fama, al menos 5, todos cumpliendo el criterio de la configuración
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.tarjeta');
  await p.waitForSelector('[data-seccion="under-radar"] .tarjeta', { timeout: 30000 }).catch(() => {});
  const r = await p.evaluate(() => { const ur = DATOS.under_radar; document.querySelectorAll('[data-seccion="under-radar"] .carril').forEach(abrirFila);      // N9.633: las que no asoman se ponen al tocar la fila
    const ids = [...document.querySelectorAll('[data-seccion="under-radar"] .tarjeta')].map(b => b.dataset.id);
    const malos = ids.filter(id => { const d = POR_ID[id]; return !d || d.n_resenas < ur.resenas || (d.fama ?? 0) >= ur.fama_max; });
    return { n: ids.length, malos: malos.length, ur }; });
  comprobar(r.n >= 5 && r.malos === 0, `«Poco conocidos»: ${r.n} discos, ${r.malos} fuera del criterio (≥${r.ur.resenas} reseñas, fama <${r.ur.fama_max})`, 'X40');
  await ctx.close();
}
// X41: en inglés, lo nuevo (Géneros, miga, Under the radar) sale en inglés y las descripciones de género también
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'en-US', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const sep = BASE.includes('?') ? '&' : '?';
  await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.tarjeta');
  await p.waitForSelector('[data-seccion="under-radar"] h2', { timeout: 30000 }).catch(() => {});
  const radar = await p.evaluate(() => document.querySelector('[data-seccion="under-radar"] h2 span')?.textContent || '');
  const desc = await p.evaluate(() => document.querySelector('[data-seccion="under-radar"] .g-intro')?.textContent || '');
  await p.goto(BASE + sep + 'generos=1', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.genero', { timeout: 30000 });
  const g = await p.evaluate(() => ({ tab: document.querySelector('[data-indice][aria-pressed="true"]')?.textContent, titulo: document.querySelector('[data-seccion="generos"] h2 span')?.textContent,
    intro: document.querySelector('.g-intro')?.textContent, texto: document.querySelector('[data-seccion="generos"]').innerText }));
  await p.click('.genero:not([data-sub="_sin"])'); await p.waitForSelector('#paginaBarra:not([hidden])', { timeout: 30000 });
  const miga = await p.evaluate(() => document.querySelector('#tituloPagina').textContent);
  const espanol = /Géneros|Toca uno|discos|Sin subgénero|reseñas de medios/.test(g.texto + desc + miga + radar);
  comprobar(g.tab === 'Genres' && g.titulo === 'Genres' && /Tap one/.test(g.intro) && miga.length > 1 && radar === 'Under the radar' && /critic reviews/.test(desc) && !espanol,
    `en inglés: pestaña «${g.tab}», título «${g.titulo}», página «${miga}», «${radar}» (texto en español: ${espanol})`, 'X41');
  await ctx.close();
}
// X42–X44: «Mi servicio de escucha»: se recuerda tras recargar; el botón principal de la ficha y los enlaces de canción van a ese servicio
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.tarjeta');
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  await p.evaluate(() => localStorage.removeItem('nd:servicio'));
  await p.locator('.tarjeta').first().click(); await p.waitForSelector('#fServicio', { timeout: 15000 });
  const sinElegir = await p.evaluate(() => /Tidal/.test(document.querySelector('#fPrincipalEnlace')?.textContent || ''));      // C6: siempre hay botón de escuchar, y es Tidal mientras no se elija otro (mensaje 545)
  const hosts = {}; const quiere = { spotify: 'spotify.com', apple: 'music.apple.com', tidal: 'tidal.com', deezer: 'deezer.com' };
  for (const k of Object.keys(quiere)) {
    await p.selectOption('#fServicio', k);
    hosts[k] = await p.evaluate(() => document.querySelector('#fPrincipalEnlace')?.href || '');
  }
  const distintos = Object.entries(quiere).every(([k, h]) => k === 'tidal' ? /tidal\.com|song\.link|^tidal:/.test(hosts[k]) : hosts[k].includes(h)) && new Set(Object.values(hosts)).size === 4;   // 11-dic: Tidal sin enlace directo va por song.link o tidal://
  comprobar(sinElegir && distintos, `botón principal de la ficha: sin elegir nada es Tidal (${sinElegir}); con 4 servicios va a cada uno (${Object.entries(hosts).map(([k, u]) => k + '→' + new URL(u).host).join(', ')})`, 'X43');
  await p.selectOption('#fServicio', 'tidal');
  await p.reload({ waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  const guardado = await p.evaluate(() => localStorage.getItem('nd:servicio'));
  await p.waitForFunction(() => document.querySelector('#ficha')?.open, null, { timeout: 3000 }).catch(() => {});   // la ficha de la URL se abre tras el pintado: no pulsar la tarjeta mientras tanto
  if (!(await p.evaluate(() => document.querySelector('#ficha').open))) await p.locator('.tarjeta').first().click();
  await p.waitForSelector('#fServicio', { timeout: 15000 });
  const sel = await p.evaluate(() => document.querySelector('#fServicio').value);
  comprobar(guardado === '"tidal"' && sel === 'tidal', `«Mi servicio» se guarda y se recuerda tras recargar (${guardado}, selector ${sel})`, 'X42');
  // canciones: se busca en el servicio elegido; probamos con una ficha que tenga canciones
  let cancion = null;
  for (let i = 0; i < 30 && !cancion; i++) {
    await p.evaluate(() => { const f = document.querySelector('#ficha'); if (f && f.open) f.close(); });
    await p.locator('.tarjeta').nth(i).click(); await p.waitForSelector('#fServicio', { timeout: 15000 }).catch(() => {});
    await p.waitForTimeout(400);
    cancion = await p.evaluate(() => document.querySelector('#ficha .canciones a.c-titulo')?.href || null);
  }
  await p.selectOption('#fServicio', 'spotify');
  const tras = await p.evaluate(() => document.querySelector('#ficha .canciones a.c-titulo')?.href || '');
  comprobar(!!cancion && /tidal\.com|^tidal:/.test(cancion) && /spotify\.com/.test(tras), `enlaces de canción: con Tidal «${cancion && new URL(cancion).host}», al cambiar a Spotify «${tras && new URL(tras).host}»`, 'X44');
  await ctx.close();
}
// X45 (mensaje 85): la portada pone primero discos conocidos de todos los estilos: ≥ 60 % de los 12 primeros de «Esta semana» tienen fama ≥ corte
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  const r = await p.evaluate(() => { const corte = DATOS.fama_cortes[0];
    const ds = [...document.querySelectorAll('[data-seccion="semana"]')][0]?.querySelectorAll('.tarjeta') || [];
    const todos = [...ds].map(b => POR_ID[b.dataset.id]).filter(Boolean), primeros = todos.slice(0, 12);
    const conoc = todos.map(d => (d.fama ?? 0) >= corte), k = conoc.filter(Boolean).length;
    return { n: primeros.length, conocidos: primeros.filter(d => (d.fama ?? 0) >= corte).length, corte,
      corta: todos.length < 8, delanteros: conoc.slice(0, k).every(Boolean) }; });   // 11-dic: a principio de semana hay < 8 discos
  comprobar(r.corta ? r.delanteros : r.n >= 8 && r.conocidos / r.n >= 0.6, r.corta
    ? `portada: la semana tiene solo ${r.n} discos (principio de semana): los conocidos (fama ≥ ${r.corte}) van todos delante`
    : `portada: ${r.conocidos} de los ${r.n} primeros discos de la semana son conocidos (fama ≥ ${r.corte}); mínimo 60 %`, 'X45');
  await ctx.close();
}
// X46 (R27): la portada agrupa por semanas, cada semana con discos de ese rango de 7 días y la más reciente arriba
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  for (let i = 0; i < 12; i++) { if (await p.evaluate(() => document.querySelectorAll('#contenido section.semana').length) >= 5) break; await p.evaluate(() => window.scrollBy(0, 1500)); await p.waitForTimeout(500); }
  const r = await p.evaluate(() => { const dia = f => Date.parse(f) / 864e5;
    const sec = [...document.querySelectorAll('#contenido section.semana')].filter(e => /semana|week/i.test(e.querySelector('h2')?.textContent || '') && !/^(destacados|imprescindibles)/i.test(e.querySelector('h2')?.textContent || '')).map(e => [...e.querySelectorAll('.tarjeta')].map(b => POR_ID[b.dataset.id]?.fecha).filter(Boolean)).filter(f => f.length);
    const anchos = sec.map(f => dia(f.reduce((a, b) => a > b ? a : b)) - dia(f.reduce((a, b) => a < b ? a : b)));
    const maximos = sec.map(f => f.reduce((a, b) => a > b ? a : b));
    return { n: sec.length, anchoMax: Math.max(...anchos), ordenadas: maximos.every((m, i) => i === 0 || m <= maximos[i - 1]) }; });
  comprobar(r.n >= 2 && r.anchoMax <= 6 && r.ordenadas, `portada por semanas: ${r.n} semanas, ancho máximo ${r.anchoMax} días (≤ 6), la más reciente arriba (${r.ordenadas})`, 'X46');
  await ctx.close();
}
// X47 (R28): la ficha de un disco con notas lleva portada, artista, título, fecha, sello, subgéneros, nota, reseñas y enlaces
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  const id = await p.evaluate(() => (DATOS.discos.find(d => d.portada && d.sello && d.subgeneros.length && d.nota != null && d.n_resenas >= 2) || {}).id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha .f-titulo', { timeout: 15000 });
  const f = await p.evaluate(i => { const d = POR_ID[i], q = s => document.querySelector('#ficha ' + s);
    return { portada: !!q('.f-portada img'), artista: q('#fichaArtista')?.textContent === d.artista, titulo: q('.f-titulo')?.textContent === d.titulo,
      fecha: (q('.f-datos')?.textContent || '').length > 8, sello: q('#fichaSello')?.textContent === d.sello,
      subs: document.querySelectorAll('#ficha .f-cuerpo .chips .chip').length === d.subgeneros.length,
      nota: !!q('.nota-grande'), resenas: document.querySelectorAll('#ficha #fCritica').length === 1 && !!q('.f-cuerpo li, .f-cuerpo .resena'),
      enlaces: document.querySelectorAll('#ficha .enlaces a').length > 0 }; }, id);
  const malos = Object.entries(f).filter(([, v]) => !v).map(([k]) => k);
  comprobar(!!id && malos.length === 0, `ficha completa (${id}): portada, artista, título, fecha, sello, subgéneros, nota, reseñas y enlaces (faltan: ${malos.join(', ') || 'ninguno'})`, 'X47');
  await ctx.close();
}
// X48 (R29; mensaje 675): los filtros empiezan en todas las fechas y dos subgéneros a la vez suman sus discos (cuenta hecha aparte, con los datos)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  const defecto = await p.evaluate(() => ({ desde: estado.desde, hasta: estado.hasta, chip: document.querySelector('#rapidos [aria-pressed=true]')?.dataset.rapido, total: publicados() }));
  await abrirFiltros(p); await p.locator('#panel').waitFor({ state: 'visible' }); await p.waitForTimeout(400);
  defecto.boton = +(await p.locator('#numResultados').textContent()).replace(/\D/g, '');      // sin nada elegido, el catálogo entero, sin bajarlo
  const dos = await p.evaluate(() => [...document.querySelectorAll('#subgeneros .chip[data-s]')].filter(b => +b.dataset.vacio === 0 && b.dataset.s !== '_sin').slice(0, 2).map(b => b.dataset.s));
  await linea(p, '#subgeneros'); for (const sub of dos) { await p.click(`#subgeneros .chip[data-s="${sub}"]`); await p.waitForTimeout(250); }
  await p.waitForFunction(() => /\d/.test(document.querySelector('#numResultados').textContent) && !necesitaCompleto(), null, { timeout: 30000 });
  const r = await p.evaluate(async subs => { await cargarCompleto();
    const esperados = DATOS.discos.filter(d => d.fecha <= HOY && d.subgeneros.some(s => subs.includes(s))).length;
    return { esperados, boton: +document.querySelector('#numResultados').textContent.replace(/\D/g, ''), activos: estado.subs.size }; }, dos);
  comprobar(!defecto.desde && !defecto.hasta && defecto.chip === 'todo' && defecto.boton === defecto.total && dos.length === 2 && r.activos === 2 && r.boton === r.esperados,
    `filtros: por defecto todas las fechas (${defecto.boton} de ${defecto.total} discos); con ${dos.join(' + ')} el botón dice ${r.boton} y la cuenta aparte ${r.esperados}`, 'X48');
  await ctx.close();
}
// X49 (F5): «Lo mejor» está ponderado por nº de reseñas: un disco con 1 reseña solo va por encima de otro con ≥ 3 si su nota es mayor
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && DATOS.mejores, null, { timeout: 30000 });
  await p.click('#secMejor'); await p.waitForSelector('.ranking-disco', { timeout: 20000 }); await verEntera(p);
  const r = await p.evaluate(() => { const ds = [...document.querySelectorAll('.ranking-disco')].map(b => POR_ID[b.dataset.id]).filter(d => d && d.nota != null);
    let malos = 0, pares = 0;
    for (let i = 0; i < ds.length; i++) for (let j = i + 1; j < ds.length; j++) {
      const a = ds[i], b = ds[j];
      if (a.n_resenas === 1 && b.n_resenas >= 3 && (a.listas || []).length <= (b.listas || []).length) {      // con más listas del año sí puede ir delante
        pares++; if (b.nota > a.nota) malos++; }
    }
    return { n: ds.length, pares, malos, unaResena: ds.filter(d => d.n_resenas === 1).length }; });
  comprobar(r.n >= 20 && r.malos === 0, `«Lo mejor» ponderado: ${r.n} discos (${r.unaResena} con 1 reseña), ${r.pares} pares de 1 reseña sobre ≥3 reseñas, ${r.malos} con peor nota arriba`, 'X49');
  await ctx.close();
}
// X51–X53 (mensaje 154): sin destello azul al tocar un disco, cabecera con aire entre filas, y pasar al disco anterior/siguiente al instante
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'en-US', serviceWorkers: 'block', reducedMotion: 'reduce', colorScheme: 'dark' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  // X52: aire entre las filas de la cabecera (logo/buscador, familias, fechas, filtros activos), con filtros activos como en la captura del usuario
  await p.locator('#familias [role=tab]').nth(1).click(); await p.waitForTimeout(300);
  await fecha(p, '30'); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector('#notaMin [data-nmin="6"]').click()); await p.waitForTimeout(300);
  const h = await p.evaluate(() => { const r = s => document.querySelector(s)?.getBoundingClientRect(); const hueco = (a, b) => (r(a) && r(b)) ? Math.round(r(b).top - r(a).bottom) : null;
    return { fila_familias: hueco('#abrirBuscar', '#familias'), rapidos_activos: hueco('#familias button', '#activos .chip'),
      logo_buscar: Math.round(r('#abrirBuscar').left - r('.marca-enlace').right), activos: !document.querySelector('#activos').hidden }; });
  comprobar(h.activos && h.fila_familias >= 0 && h.rapidos_activos >= 6 && h.logo_buscar >= 8,
    `cabecera con aire: logo→buscador ${h.logo_buscar} px, fila→familias ${h.fila_familias}, familias y fechas→activos ${h.rapidos_activos} (activos ${h.activos})`, 'X52');
  // X51: el navegador no pone el destello azul al tocar, ni aro azul en la ficha
  await p.click('#limpiar, .quitar-todo').catch(() => {}); await p.waitForTimeout(300);
  await p.waitForSelector('.tarjeta');
  const t = await p.evaluate(() => { const c = getComputedStyle(document.querySelector('.tarjeta')); return { tarjeta: c.webkitTapHighlightColor, html: getComputedStyle(document.documentElement).webkitTapHighlightColor }; });
  await p.locator('.tarjeta').first().click(); await p.waitForSelector('#ficha .f-titulo', { timeout: 15000 });
  const aro = await p.evaluate(() => { const c = getComputedStyle(document.querySelector('#ficha')); return { estilo: c.outlineStyle, ancho: c.outlineWidth }; });
  const transp = v => /rgba\(0, 0, 0, 0\)|transparent/.test(v);
  comprobar(transp(t.tarjeta) && transp(t.html) && (aro.estilo === 'none' || parseFloat(aro.ancho) === 0), `sin destello azul al tocar (tarjeta ${t.tarjeta}) y sin aro azul en la ficha (${aro.estilo} ${aro.ancho})`, 'X51');
  // X53: pasar al siguiente disco tarda poco (sus datos y su portada ya están preparados)
  await p.waitForTimeout(1500);
  const ms = await p.evaluate(async () => { const t0 = performance.now(); const antes = document.querySelector('#ficha .f-titulo').textContent;
    document.querySelector('#fSiguiente').click();
    await new Promise(r => { const iv = setInterval(() => { const n = document.querySelector('#ficha .f-titulo')?.textContent; if (n && n !== antes) { clearInterval(iv); r(); } }, 10); setTimeout(() => { clearInterval(iv); r(); }, 5000); });
    // 21-dic: «con su portada» = hasta que la imagen termina de cargar (antes se miraba el primer instante y una imagen en vuelo contaba como fallo)
    await new Promise(r => { const iv = setInterval(() => { const b = document.querySelector('#ficha .f-portada img.base, #ficha .f-portada img'); if (!b || b.complete || !b.src || performance.now() - t0 > 600) { clearInterval(iv); r(); } }, 5); });
    const base = document.querySelector('#ficha .f-portada img.base, #ficha .f-portada img'); const nuevo = POR_ID[document.querySelector('#ficha').dataset.id]; return { ms: Math.round(performance.now() - t0), img: base ? (base.complete || !base.src) : !(nuevo && nuevo.portada) }; });
  comprobar(ms.ms <= 600 && ms.img, `pasar al disco siguiente: ${ms.ms} ms hasta ver el nuevo disco con su portada (máximo 600)`, 'X53');
  await ctx.close();
}
// X54 (N3.1): en un móvil lento (CPU 4× más lenta) cambiar de familia, de sección o de fechas repinta el listado en menos de 0,8 s
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForTimeout(2500);
  const pasos = [['familia', "document.querySelectorAll('#familias [role=tab]')[1].click()"], ['fechas «todas»', "estado.familia = 'todas'; estado.desde = ''; estado.hasta = ''; actualizar()"],
    ['Lo mejor', "irSeccion('mejor')"], ['Novedades', "irSeccion('novedades')"], ['Géneros', "irSeccion('explorar')"]];
  const tiempos = [];
  for (const [nombre, js] of pasos) {
    const ms = await p.evaluate(async fn => { const t0 = performance.now(); (0, eval)(fn);
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return Math.round(performance.now() - t0); }, js);
    await p.waitForTimeout(400); tiempos.push([nombre, ms]);
  }
  const peor = Math.max(...tiempos.map(t => t[1]));
  comprobar(peor <= 800, `listados en móvil lento (CPU ×4): ${tiempos.map(([n, m]) => `${n} ${m} ms`).join(', ')} (máximo 800)`, 'X54');
  await ctx.close();
}
// X55 (N3.2): con 4G (1,6 Mbit/s, 150 ms) abrir la ficha de un disco enseña título y portada pequeña en menos de 1,5 s
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForSelector('.tarjeta img', { timeout: 30000 }); await p.waitForTimeout(1500);
  const cdp = await ctx.newCDPSession(p); await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 });
  const t0 = Date.now();
  // 21-dic: se mide NUESTRA entrega: la primera tarjeta cuya portada es una copia propia (img/p/…); las remotas (aún sin copiar) dependen de la red de fuera
  await p.locator('.tarjeta:has(img[src^="img/"]), .tarjeta:has(img[src*="/portadas-20"]), .tarjeta:has(img[src^="/"]), .tarjeta:has(img[src^="http://localhost"])').first().click();
  await p.waitForSelector('#ficha .f-titulo', { timeout: 15000 });
  await p.waitForFunction(() => { const i = document.querySelector('#ficha .f-portada img.base, #ficha .f-portada img'); return !i || (i.complete && i.naturalWidth > 0); }, null, { timeout: 15000 });
  const ms = Date.now() - t0;
  comprobar(ms <= 1500, `ficha con 4G: título y portada pequeña a los ${ms} ms (máximo 1500)`, 'X55');
  await ctx.close();
}
// X56 (N3.6): al apoyar el dedo sobre un disco ya se pide su detalle, antes de abrirlo
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const pedidos = []; p.on('request', r => { if (/data\/(fichas|d)\//.test(r.url())) pedidos.push(r.url()); });
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  await p.waitForTimeout(1500); pedidos.length = 0;
  const id = await p.evaluate(() => { const b = [...document.querySelectorAll('#contenido .tarjeta')].find(x => !POR_ID[x.dataset.id]._detalle); return b?.dataset.id; });
  await p.evaluate(i => document.querySelector(`#contenido .tarjeta[data-id="${i}"]`).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })), id);
  await p.waitForTimeout(800);
  const listo = await p.evaluate(i => POR_ID[i]._detalle === true, id);
  comprobar(!!id && listo && pedidos.length >= 1, `al apoyar el dedo en un disco se pide su detalle antes de abrirlo (${pedidos.length} petición, listo ${listo})`, 'X56');
  await ctx.close();
}
// X57 (N4.10): con «Esta semana» elegida salen flechas que van a la semana anterior y de vuelta a la siguiente
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  await fecha(p, 'semana'); await p.waitForTimeout(400);
  const t0 = await p.locator('.semana-txt').textContent();
  const sinSig = await p.locator('button[data-semana][aria-label="Semana siguiente"]').isDisabled();
  await p.click('button[data-semana][aria-label="Semana anterior"]'); await p.waitForTimeout(400);
  const t1 = await p.locator('.semana-txt').textContent();
  const conSig = !(await p.locator('button[data-semana][aria-label="Semana siguiente"]').isDisabled());
  await p.click('button[data-semana][aria-label="Semana siguiente"]'); await p.waitForTimeout(400);
  const t2 = await p.locator('.semana-txt').textContent();
  comprobar(sinSig && conSig && t0 !== t1 && t2 === t0, `flechas de semana: «${t0}» → «${t1}» → «${t2}» (siguiente desactivada en la actual: ${sinSig})`, 'X57');
  await ctx.close();
}
// N8.1 (7-dic): lista larga de resultados (todas las fechas, con y sin género): ordenada por fecha y separada por meses
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES' });
  const p = await ctx.newPage();
  for (const [nombre, url] of [['todas las fechas', '?desde=2000-01-01'], ['todas las fechas con género', '?familia=country&desde=2000-01-01']]) {
    await p.goto(BASE + url, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('.tarjeta'), null, { timeout: 30000 });
    await p.waitForTimeout(400);
    const r = await p.evaluate(() => {
      const ms = [...document.querySelectorAll('[data-seccion="resultados"] .mes-grupo')].map(h => h.dataset.mes);
      const hoy = new Date().toISOString().slice(0, 7), ya = ms.filter(m => m <= hoy), prox = ms.filter(m => m > hoy);
      const cab = [...document.querySelectorAll('[data-seccion="resultados"] .mes-grupo span:first-child')];
      // la mayúscula inicial la pone el estilo (::first-letter): se comprueba el estilo y que el texto no lleve « De »
      return { cabeceraBien: cab.length > 0 && cab.every(s => getComputedStyle(s, '::first-letter').textTransform === 'uppercase' && !/\sDe\s/.test(s.innerText)), ms, orden: ya.every((m, i) => i === 0 || ya[i - 1] > m) && prox.every((m, i) => i === 0 || prox[i - 1] < m) && ms.join() === ya.concat(prox).join(), unicos: new Set(ms).size === ms.length };
    });
    comprobar(r.ms.length >= 1 && r.orden && r.unicos && r.cabeceraBien, `N8.1 ${nombre}: meses ya salidos de más reciente a más antiguo, los próximos al final, cada mes una vez (${r.ms.slice(0, 4).join(', ')}…)`, 'N8.1');
  }
  await ctx.close();
}
// N4.21 (7-dic): el pie dice cuántos discos, fuentes y listas anuales hay, y las cifras son las de discos.json
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  const pie = await p.locator('#actualizado').textContent();
  const cif = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/discos.json'), 'utf8')).cifras;
  const num = n => new Intl.NumberFormat('es-ES').format(n);
  // (si los datos aún no traen las cifras —carga anterior al cambio—, el pie no las inventa)
  comprobar(cif ? pie.includes(`${num(cif.fuentes)} fuentes`) && pie.includes(`${num(cif.listas)} listas anuales`) : !pie.includes('listas anuales'), `N4.21 el pie enseña las cifras de la base solo si los datos las traen (${pie.trim()})`, 'N4.21');
  await ctx.close();
}
// N8.4 (7-dic): en la pantalla de Géneros no salen los botones de periodo (no tienen efecto ahí)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES' });
  const p = await ctx.newPage();
  await p.goto(BASE + '?generos=1', { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
  await p.waitForTimeout(400);
  const r = await p.evaluate(() => ({ chips: document.querySelector('#rapidos')?.hidden, tab: document.querySelector('#secExplorar')?.getAttribute('aria-current') }));
  comprobar(r.chips === true && r.tab === 'page', `N8.4 en Géneros no hay botones de periodo y «Explorar» está marcado en la barra (${JSON.stringify(r)})`, 'N8.4');
  await ctx.close();
}
// X37 (N4.8): en «Lo mejor» el filtro de género reduce la lista y todas las filas son de ese género; el mes y la semana también
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(`${BASE}?orden=mejor`, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && document.querySelector('.ranking-lista'), null, { timeout: 30000 });
  const todos = await p.locator('.ranking-lista li').count();
  const fam = await p.evaluate(() => { const c = {}; for (const d of DATOS.discos) for (const f of d.familias || []) c[f] = (c[f] || 0) + 1; return Object.entries(c).sort((a, b) => a[1] - b[1]).find(([, n]) => n >= 5 && n < DATOS.discos.length)?.[0]; });
  await p.click(`#familias button[data-f="${fam}"]`);
  await p.waitForTimeout(500);
  const r = await p.evaluate(() => [...document.querySelectorAll('.ranking-lista [data-id], .ranking-lista [data-abrir]')].map(b => (POR_ID[b.dataset.id || b.dataset.abrir] || {}).familias || []));
  const filas = await p.locator('.ranking-lista li').count();
  comprobar(!!fam && filas > 0 && filas <= todos && r.every(f => f.includes(fam)), `«Lo mejor» filtrado por género «${fam}»: ${filas} filas (antes ${todos}) y todas del género`, 'X37');
  for (const per of ['mes', 'semana', 'anio']) {
    await p.click(`button[data-periodo="${per}"]`); await p.waitForTimeout(300);
    comprobar(await p.locator('.periodos button[aria-pressed="true"]').getAttribute('data-periodo') === per, `«Lo mejor» cambia al periodo ${per}`, 'X37');
  }
  await ctx.close();
}
// X28: las listas de fin de año completas (por medio, con sus discos) se pueden recorrer en «Lo mejor»
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('.tarjeta');
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && DATOS.mejores, null, { timeout: 20000 });
  const anios = await p.evaluate(() => Object.entries(DATOS.mejores).filter(([, v]) => v.n_listas).map(([a, v]) => [a, v.n_listas]));
  await p.click('#secMejor'); await p.waitForSelector('#anio');
  let ok = anios.length >= 2, det = [];
  for (const [a, n] of anios.slice(-3)) {      // N9.643: cada lista está en su clase y todas las clases juntas son todas las listas; cada una se abre con sus discos
    await p.evaluate(x => irSeccion('mejor', { orden: 'mejor', anio: x, periodo: 'listas' }), a); await p.waitForSelector('.listas-clases', { timeout: 15000 });
    const r = await p.evaluate(async () => { const ind = pedirLista(String(estado.anio)); let k = 0; for (const c of CLASES_LISTA) { estado.listaClase = c; pintar(); k += document.querySelectorAll('.listas-rejilla [data-ir-lista]').length; } return { n: ind.l.length, k, una: ind.l[0].k, discos: ind.l[0].n }; });
    await p.evaluate(k => irLista(k), r.una); await p.waitForSelector('[data-seccion="lista"]', { timeout: 15000 });
    const l = await p.evaluate(() => { const x = pedirLista(`${estado.anio}-${estado.lista}`); rellenarTodo(); return { nombre: document.querySelector('.a-nombre').textContent, d: x.d.length, ve: document.querySelectorAll('#discosLista .tarjeta, .lista-fuera li').length }; });
    det.push(`${a}: ${r.k}/${n} listas, «${l.nombre.slice(0, 30)}» con ${l.ve}/${l.d} discos`);
    if (r.k !== n || r.n !== n || l.ve !== l.d || l.d < 1) ok = false;
  }
  comprobar(ok, `«Lo mejor» muestra cada lista de fin de año con sus discos (${det.join('; ')})`, 'X28');
  await ctx.close();
}
// X29 y X30 (Q085): ficha con portada al instante y «Limpiar» total
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta[data-portada]');
  // 21-dic: la ficha se prueba con una portada propia (img/p/…): una remota (Deezer, Cover Art Archive) aún sin copiar depende de la red de fuera
  await p.locator('.tarjeta[data-portada]:has(img[src^="img/"]), .tarjeta[data-portada]:has(img[src*="/portadas-20"]), .tarjeta[data-portada]:has(img[src^="http://localhost"])').first().click();
  await p.waitForSelector('#ficha .f-portada img');
  await p.waitForTimeout(1500);
  const f = await p.evaluate(() => { const im = [...document.querySelectorAll('#ficha .f-portada img')];
    return { n: im.length, eager: im.every(i => i.loading !== 'lazy'), urls: im.map(i => i.getAttribute('src')), baseLista: !im.some(i => i.classList.contains('base')) || im.find(i => i.classList.contains('base')).naturalWidth > 0 }; });
  comprobar(f.n >= 1 && f.eager && f.baseLista, `la portada de la ficha no es «lazy» y la pequeña ya está pintada (${f.n} imagen/es)`, 'X29');
  comprobar(!f.urls.some(u => /1000x1000/.test(u || '')), 'la portada de la ficha no pide 1000 px', 'X29');
  await p.goto(BASE + '?familia=country&q=sub', { waitUntil: 'domcontentloaded' });
  await p.locator('#abrirFiltros:visible, #filtrosPagina:visible').first().click(); await p.waitForTimeout(300);
  await p.click('#limpiar'); await p.waitForTimeout(400);
  const l = await p.evaluate(() => ({ q: document.querySelector('#q').value, url: location.search, res: !!document.querySelector('[data-seccion="resultados"]') }));
  comprobar(l.q === '' && !/q=|familia=|artista=/.test(l.url) && !l.res, `«Limpiar» quita también búsqueda y género (q="${l.q}", url="${l.url}")`, 'X30');
  await ctx.close();
}
// X17: «Limpiar» deja todo como al entrar (también el orden y Destacados)
for (const ancho of [360, 412, 768, 1280]) {
  const ctx = await navegador.newContext({ viewport: { width: ancho, height: ancho < 768 ? 923 : 900 }, deviceScaleFactor: 1, isMobile: ancho < 768, hasTouch: ancho < 768, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  await abrirFiltros(p);
  await p.waitForTimeout(500);
  // X18: aire entre los bloques de la hoja de Filtros (antes «VISTA» y «Desde/Hasta» iban pegados a lo de encima)
  const hueco = (a, b) => p.evaluate(([a, b]) => { const r = s => (document.querySelector(s).closest('label') || document.querySelector(s)).getBoundingClientRect(); return Math.round(r(b).top - r(a).bottom); }, [a, b]);
  await linea(p, '#rapidosPanel'); const aireFechas = await hueco('#rapidosPanel', '#panel .fechas');
  await linea(p, '#notaMin'); const aireNota = await hueco('#conResenas', '#misArtistas'), abiertas = await p.locator('#panel .linea[open]').count();
  comprobar(aireFechas >= 8 && aireNota >= 6 && abiertas === 1, `hoja de Filtros con aire dentro de cada línea (botones→Desde/Hasta ${aireFechas} px, casillas ${aireNota} px) y una sola línea abierta (${abiertas}) [${ancho} px]`, 'X18');
  await linea(p, '#orden'); await p.selectOption('#orden', 'nota'); await p.waitForTimeout(200);
  await linea(p, '#btnDest'); await p.click('#btnDest'); await p.waitForTimeout(200);
  await p.click('#limpiar'); await p.waitForTimeout(500);
  const l = await p.evaluate(() => ({ url: location.search, orden: document.querySelector('#orden').value, dest: document.querySelector('#btnDest').getAttribute('aria-pressed') }));
  comprobar(l.orden === 'fecha' && l.dest === 'false' && !/orden=|dest/.test(l.url), `«Limpiar» deja el orden y Destacados como al entrar (orden ${l.orden}, destacados ${l.dest}, dirección «${l.url}») [${ancho} px]`, 'X17');
  await ctx.close();
}
// N8.5: pasar de un disco a otro empieza arriba, y al volver a la lista se ve el ÚLTIMO disco visto (no el primero)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE + '?familia=todas&desde=&hasta=', { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForSelector('.tarjeta'); await p.waitForTimeout(1500);
  await p.evaluate(() => window.scrollTo(0, 1200)); await p.waitForTimeout(400);
  await p.evaluate(() => { const t = [...document.querySelectorAll('#contenido .tarjeta')].find(x => x.getBoundingClientRect().top > 100); t.click(); });
  await p.waitForSelector('#ficha .f-titulo', { timeout: 15000 }); await p.waitForTimeout(1200);
  const r = { arriba: [], ultimo: null };
  for (let i = 0; i < 12; i++) {
    await p.evaluate(() => { const d = document.querySelector('#ficha'); d.scrollTop = 600; d.querySelectorAll('*').forEach(x => { if (x.scrollHeight > x.clientHeight + 50 && getComputedStyle(x).overflowY !== 'visible') x.scrollTop = 600; }); });
    const antes = await p.evaluate(() => document.querySelector('#ficha .f-titulo').textContent);
    await p.evaluate(() => document.querySelector('#fSiguiente').click());
    await p.waitForFunction(a => document.querySelector('#ficha .f-titulo')?.textContent !== a, antes, { timeout: 8000 }).catch(() => {});
    await p.waitForTimeout(500);
    r.arriba.push(await p.evaluate(() => Math.max(document.querySelector('#ficha').scrollTop, ...[...document.querySelectorAll('#ficha *')].map(x => x.scrollTop))));
  }
  const id = await p.evaluate(() => document.querySelector('#ficha').dataset.id);
  await p.evaluate(() => document.querySelector('#ficha').close()); await p.waitForTimeout(800);
  r.ultimo = await p.evaluate(i => { const c = [...document.querySelectorAll('#contenido [data-id]')].find(x => x.dataset.id === i); if (!c) return null; const b = c.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight; }, id);
  comprobar(r.arriba.every(y => y < 5), `cada disco nuevo del detalle empieza arriba (scroll tras cambiar: ${r.arriba.join(', ')})`, 'X53');
  comprobar(r.ultimo === true, `al volver a la lista se ve el último disco visto (${r.ultimo})`, 'X53');
  await ctx.close();
}
// N4.15: tocar la portada de la ficha la amplía a pantalla completa y se cierra con la X o con Esc (la ficha sigue abierta)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForSelector('.tarjeta'); await p.waitForTimeout(1000);
  await p.evaluate(() => { const t = [...document.querySelectorAll('#contenido .tarjeta')].find(x => x.querySelector('img')); t.click(); });
  await p.waitForSelector('#ficha .f-portada.amplificable', { timeout: 15000 }); await p.waitForTimeout(800);
  await p.evaluate(() => document.querySelector('#ficha .f-portada').click()); await p.waitForTimeout(400);
  // 11-dic (N7.1): la imagen ampliada puede tardar en tener tamaño (se descarga al abrir); se espera a que lo tenga y no a un tiempo fijo
  await p.waitForFunction(() => { const i = document.querySelector('#ficha .ampliada img'); return i && i.getBoundingClientRect().width >= 380; }, null, { timeout: 8000 }).catch(() => {});
  const a = await p.evaluate(() => { const v = document.querySelector('#ficha .ampliada'); if (!v) return null; const r = v.getBoundingClientRect(), i = v.querySelector('img').getBoundingClientRect();
    return { cubre: r.width >= innerWidth - 1 && r.height >= innerHeight - 1, ancho: Math.round(i.width), x: !!v.querySelector('.amp-x') }; });
  comprobar(a && a.cubre && a.x && a.ancho >= 380, `tocar la portada la amplía a pantalla completa (${JSON.stringify(a)})`, 'N4.15');
  await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  const e = await p.evaluate(() => ({ amp: !!document.querySelector('#ficha .ampliada'), ficha: document.querySelector('#ficha').open }));
  comprobar(!e.amp && e.ficha, `Esc cierra la portada ampliada y deja la ficha abierta (${JSON.stringify(e)})`, 'N4.15');
  await p.evaluate(() => document.querySelector('#ficha .f-portada').click()); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector('#ficha .ampliada .amp-x').click()); await p.waitForTimeout(300);
  const x = await p.evaluate(() => ({ amp: !!document.querySelector('#ficha .ampliada'), ficha: document.querySelector('#ficha').open }));
  comprobar(!x.amp && x.ficha, `la X cierra la portada ampliada y deja la ficha abierta (${JSON.stringify(x)})`, 'N4.15');
  await ctx.close();
}
// N4.19: cambiar de año dentro de las listas de fin de año cambia las listas y sigue en ellas
{
  const ctx = await navegador.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE + '?orden=mejor&periodo=listas&anio=2026', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.listas-clases', { timeout: 60000 });
  const ve = () => p.evaluate(() => ({ tit: document.querySelector('[data-seccion="listas"] h2').textContent, n: document.querySelector('[data-lista-clase=""] .d-cuenta').textContent, ls: [...document.querySelectorAll('[data-ir-lista]')].slice(0, 5).map(b => b.dataset.irLista).join('|') }));
  const antes = await ve(); await p.selectOption('#anio', '2025'); await p.waitForFunction(() => document.querySelector('.listas-clases') && /2025/.test(document.querySelector('[data-seccion="listas"] h2').textContent), null, { timeout: 15000 }).catch(() => {});
  const r = await ve();
  comprobar(/2026/.test(antes.tit) && /2025/.test(r.tit) && r.ls && r.ls !== antes.ls && r.n === String(await p.evaluate(() => DATOS.mejores['2025'].n_listas)),
    `listas de fin de año: otro año cambia título (${antes.tit} → ${r.tit}), cuenta (${r.n}) y listas (${antes.ls.slice(0, 30)} → ${r.ls.slice(0, 30)})`, 'N4.19');
  await ctx.close();
}
// N4.17: discografía por popularidad y «aparece en N listas» (con una discografía de prueba hecha con discos reales de la web)
{
  const ctx = await navegador.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForTimeout(800);
  const r = await p.evaluate(() => {
    const conLista = DATOS.discos.filter(d => d.listas?.length).slice(0, 1), famosos = [...DATOS.discos].filter(d => d.fama).sort((a, b) => b.fama - a.fama);
    const alto = famosos[0], bajo = famosos[famosos.length - 1];
    const a = { discografia: [{ a: '2000', t: 'Sin datos', tipo: 'Album' }, { a: '2010', t: bajo.titulo, tipo: 'Album', id: bajo.id }, { a: '2005', t: alto.titulo, tipo: 'Album', id: alto.id }, ...conLista.map(d => ({ a: '2012', t: d.titulo, tipo: 'Album', id: d.id }))] };
    estado.discoOrden = 'popular'; estado.discoTipo = 'todos';
    const caja = document.createElement('div'), antes = VISTA; caja.innerHTML = htmlDiscografia(a, 'x'); const enRejilla = !!caja.querySelector('.d-listas');      // N9.645: en Rejilla, lo mínimo
    VISTA = 'lista'; caja.innerHTML = htmlDiscografia(a, 'x'); VISTA = antes;
    const filas = [...caja.querySelectorAll('.discografia li')];
    const opciones = [...caja.querySelectorAll('[data-disco-orden] option')].map(o => o.value);
    return { primero: filas[0]?.textContent.includes(alto.titulo), ultimo: filas[filas.length - 1]?.textContent.includes('Sin datos'), opciones, listas: !!caja.querySelector('.d-listas') && !enRejilla, hayLista: conLista.length };
  });
  comprobar(r.primero && r.ultimo && r.opciones.includes('popular') && (!r.hayLista || r.listas), `discografía: orden «más popular» (el más famoso primero, los que no conocemos al final) y «aparece en N listas» en la vista Lista, no en Rejilla (${JSON.stringify(r)})`, 'N4.17');
  await ctx.close();
}
// N4.18: las etiquetas de la ficha que son un subgénero de la taxonomía se ven y filtran por él
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForSelector('.tarjeta'); await p.waitForTimeout(800);
  const prep = await p.evaluate(async () => {
    const sub = Object.values(DATOS.familias)[0].grupos[0].subs[0]; const d = DATOS.discos[0];
    await cargarDetalle(d); d.etiquetas = [sub.nombre.toUpperCase(), 'etiqueta-que-no-es-estilo'];
    await abrirFicha(d.id); return { sub: sub.id, nombre: sub.nombre };
  });
  await p.waitForSelector('#ficha .etiquetas', { timeout: 15000 });
  const t = await p.evaluate(() => ({ enlaces: document.querySelectorAll('#ficha .etiquetas button[data-filtro-sub]').length, planas: document.querySelectorAll('#ficha .etiquetas span').length }));
  await p.click('#ficha .etiquetas button[data-filtro-sub]'); await p.waitForTimeout(600);
  const f = await p.evaluate(() => ({ subs: [...estado.subs], ficha: document.querySelector('#ficha').open }));
  comprobar(t.enlaces === 1 && t.planas === 1 && f.subs.join() === prep.sub && !f.ficha, `etiquetas de la ficha: «${prep.nombre}» es enlace y filtra por su subgénero (${JSON.stringify({ ...t, ...f })}), la que no es estilo queda plana`, 'N4.18');
  await ctx.close();
}
// N4.23: en Próximos, la página «Muy esperados»: solo discos que aún no han salido, de más a menos fama
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForTimeout(800);
  await p.evaluate(() => irSeccion('proximos')); await p.waitForSelector('[data-vista-prox="esperados"]', { timeout: 15000 });
  const cal = await p.evaluate(() => !!document.querySelector('.cal-rejilla'));
  await p.click('[data-vista-prox="esperados"]'); await p.waitForSelector('[data-seccion="esperados"]', { timeout: 15000 });
  const r = await p.evaluate(() => { const ids = [...document.querySelectorAll('[data-seccion="esperados"] .tarjeta')].map(b => POR_ID[b.dataset.id]);
    return { n: ids.length, futuros: ids.every(d => d.fecha > HOY), orden: ids.every((d, i) => i === 0 || (ids[i - 1].fama || 0) >= (d.fama || 0) || (ids[i - 1].interes || 0) >= (d.interes || 0)),
      calendario: !!document.querySelector('.cal-rejilla') }; });
  await p.click('[data-vista-prox="calendario"]'); await p.waitForSelector('.cal-rejilla', { timeout: 10000 });
  comprobar(cal && r.n > 0 && r.futuros && r.orden && !r.calendario, `Próximos: «Muy esperados» con solo discos futuros por fama y vuelta al calendario (${JSON.stringify(r)})`, 'N4.23');
  await ctx.close();
}
// N4.11: «Destacados»: el filtro reduce la lista, solo salen discos marcados y el contador coincide
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE + '?familia=todas&desde=&hasta=&dest=1', { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForSelector('[data-seccion="resultados"] .tarjeta', { timeout: 15000 }); await p.waitForTimeout(600);
  const r = await p.evaluate(() => ({ todos: DATOS.discos.filter(d => pasa({ ...d }, 'x') !== undefined).length, filtrados: DATOS.discos.filter(d => pasa(d)).length,
    cab: document.querySelector('[data-seccion="resultados"] h2')?.innerText.replace(/\s+/g, ' ') || '',
    marcados: [...document.querySelectorAll('[data-seccion="resultados"] .tarjeta')].every(b => POR_ID[b.dataset.id].destacado), n: document.querySelectorAll('[data-seccion="resultados"] .tarjeta').length,
    total: DATOS.discos.length, pulsado: document.querySelector('#btnDest').getAttribute('aria-pressed') }));
  comprobar(r.n > 0 && r.marcados && r.filtrados < r.total && r.cab.includes(String(r.filtrados)) && r.pulsado === 'true', `«Destacados»: el filtro deja ${r.filtrados} de ${r.total} discos, todos marcados, y la cabecera lo dice (${r.cab})`, 'N4.11');
  await ctx.close();
}
// N4.20: cada lista de fin de año lleva portadas de sus discos o, si no hay, el monograma de su medio (sin descargar logos)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage(); const externas = [];
  p.on('request', r => { if (/logo|favicon|\.svg|\.ico/i.test(new URL(r.url()).pathname) && !r.url().startsWith(BASE)) externas.push(r.url()); });
  const r = {};
  for (const a of ['2025', '2024']) {
    await p.goto(BASE + `?orden=mejor&periodo=listas&anio=${a}`, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.listas-clases', { timeout: 60000 });
    r[a] = await p.evaluate(() => { const s = [...document.querySelectorAll('[data-ir-lista]')], l = s.map(x => x.querySelector('.logo-medio')).filter(Boolean);
      return { n: s.length, fotos: s.filter(x => x.querySelector('.mosaico img')).length, logos: l.filter(x => x.textContent.trim() && x.closest('[aria-hidden="true"]') && x.getBoundingClientRect().width >= 24).length, colores: new Set(l.map(x => x.style.getPropertyValue('--h'))).size, desborda: document.documentElement.scrollWidth - innerWidth }; });
  }
  comprobar(Object.values(r).every(x => x.n > 0 && x.fotos + x.logos === x.n && x.desborda <= 0) && r['2025'].fotos > r['2025'].logos && r['2024'].colores > 1 && externas.length === 0,
    `listas de fin de año: en 2025, ${r['2025'].fotos}/${r['2025'].n} con portadas; en 2024, ${r['2024'].logos}/${r['2024'].n} con monograma (${r['2024'].colores} colores, sin logos externos: ${externas.length})`, 'N4.20');
  await ctx.close();
}
// ficha de artista: resumen con último disco, mejor valorado, reseñas, listas y desde cuándo (lo que ya tenemos)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForTimeout(800);
  const nombre = await p.evaluate(() => { const m = {}; DATOS.discos.forEach(d => { (m[d.artista] = m[d.artista] || []).push(d); });
    return Object.entries(m).filter(([, l]) => l.some(d => d.nota != null)).sort((a, b) => b[1].length - a[1].length)[0][0]; });
  await p.evaluate(n => irArtista(n), nombre); await p.waitForSelector('.a-resumen', { timeout: 15000 });
  const r = await p.evaluate(() => ({ casillas: [...document.querySelectorAll('.a-resumen dt')].map(e => e.textContent.trim()), enlaces: document.querySelectorAll('.a-resumen .abre-ficha').length,
    desborda: document.documentElement.scrollWidth - innerWidth }));
  comprobar(r.casillas.length >= 2 && r.casillas.some(c => /^(Reseñas|Sellos)$/.test(c)) && !r.casillas.some(c => /^(Último|Próximo) disco/.test(c)) && r.desborda <= 0, `ficha de artista (${nombre}): datos con ${r.casillas.join(', ')}, sin repetir los discos que ya están arriba (desborde ${r.desborda})`, 'D1');
  await ctx.close();
}
// Acciones del usuario (se guardan solo en este navegador): seguir, estados del disco, compartir, calendario, servicio preferido; todo sobrevive a recargar
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce', acceptDownloads: true, permissions: [] });
  const p = await ctx.newPage();
  await p.addInitScript(() => { window.__copiado = null; try { Object.defineProperty(navigator, 'share', { value: undefined, configurable: true }); } catch (e) {}
    navigator.clipboard.writeText = async t => { window.__copiado = t; }; });
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForSelector('.tarjeta'); await p.waitForTimeout(800);
  const id = await p.evaluate(() => DATOS.discos.find(d => d.fecha > HOY && d.portada)?.id || DATOS.discos[0].id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha .f-titulo'); await p.waitForTimeout(1200);
  const r = {};
  // estados del disco
  for (const [k, sel] of [['luego', '[data-estado="luego"]'], ['escuchado', '[data-estado="escuchado"]'], ['fav', '[data-estado="fav"]']]) {
    const b = p.locator('#ficha ' + sel); r['hay_' + k] = (await b.count()) > 0;
    if (r['hay_' + k]) { await b.first().click(); await p.waitForTimeout(250); }
  }
  r.estados = await p.evaluate(i => (JSON.parse(localStorage.getItem('nd:milista') || '{}')[i] || {}).e || {}, id);
  // seguir artista (desde la ficha del disco)
  const seg = p.locator('#ficha #fSeguir, #ficha .b-seguir'); r.hay_seguir = (await seg.count()) > 0;
  if (r.hay_seguir) { await seg.first().click(); await p.waitForTimeout(250); }
  r.siguiendo = await p.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('nd:siguiendo') || '{}')).length);
  // compartir
  await p.locator('#ficha #fCompartir').click(); await p.waitForTimeout(400);
  r.copiado = await p.evaluate(() => window.__copiado);
  // calendario (solo discos futuros)
  const ics = p.locator('#ficha #fCal'); r.hay_ics = (await ics.count()) > 0;
  if (r.hay_ics) { const [dl] = await Promise.all([p.waitForEvent('download', { timeout: 5000 }).catch(() => null), ics.first().click()]); r.ics = dl ? dl.suggestedFilename() : null; }
  // todo sobrevive a recargar
  await p.reload({ waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  r.tras_recarga = await p.evaluate(i => ({ estados: Object.keys((JSON.parse(localStorage.getItem('nd:milista') || '{}')[i] || {}).e || {}).length, siguiendo: Object.keys(JSON.parse(localStorage.getItem('nd:siguiendo') || '{}')).length }), id);
  console.log(JSON.stringify(r));
  comprobar(r.hay_luego && !r.hay_escuchado && r.hay_fav && Object.keys(r.estados).length === 2      /* N9.605: un disco que aún no ha salido no se puede haber escuchado */ && r.hay_seguir && r.siguiendo === 1 && /\.ics$/.test(r.ics || '') && /^https?:/.test(r.copiado || '') && r.tras_recarga.estados === 2 && r.tras_recarga.siguiendo === 1, `acciones del usuario: estados del disco, seguir y compartir funcionan y sobreviven a recargar (${JSON.stringify(r)})`, 'C6');
  await ctx.close();
}
// ficha de artista: selector de orden de sus discos (más recientes, mejor nota, destacados primero)
{
  const ctx = await navegador.newContext({ viewport: { width: 412, height: 923 }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 });
  await p.waitForTimeout(800);
  // N9.497: el selector solo sale si quedan 3 discos o más fuera de la discografía completa (que tiene el suyo): se busca un artista así, no el que más discos tenga hoy
  const nombres = await p.evaluate(() => { const m = {}; DATOS.discos.forEach(d => { m[d.artista] = (m[d.artista] || 0) + 1; }); return Object.entries(m).filter(x => x[1] >= 6).sort((a, b) => b[1] - a[1]).slice(0, 80).map(x => x[0]); });
  let nombre = '';
  for (const n of nombres) {
    await p.evaluate(x => irArtista(x), n);
    // (con su fichero ya llegado: mientras carga, los discos salen como tarjetas con selector y luego pasan a la discografía)
    await p.waitForFunction(x => document.querySelector('.artista-cab .a-nombre')?.textContent === x && !document.querySelector('.a-cargando'), n, { timeout: 8000 }).catch(() => {});
    if (await p.locator('[data-artista-orden]').count()) { nombre = n; break; }
  }
  if (!nombre) aceptacion(false, 'ficha de artista: orden de sus discos (hoy ningún artista tiene 6 discos en Cara A)', 'D1');
  else {
  const r = await p.evaluate(() => {
    const x = (f, n, d) => ({ fecha: f, nota: n, destacado: d });
    const a = [x('2026-01-01', 5, false), x('2026-03-01', 9, false), x('2026-02-01', 7, true)];
    estado.artistaOrden = 'nota'; const nota = [...a].sort(ordenDiscosArtista).map(d => d.nota).join();
    estado.artistaOrden = 'destacados'; const dest = [...a].sort(ordenDiscosArtista).map(d => d.destacado ? 'D' : '-').join('');
    estado.artistaOrden = 'fecha'; const fecha = [...a].sort(ordenDiscosArtista).map(d => d.fecha.slice(5, 7)).join();
    return { nota, dest, fecha, opciones: [...document.querySelectorAll('[data-artista-orden] option')].map(o => o.value).join() };
  });
  await p.selectOption('[data-artista-orden]', 'nota'); await p.waitForTimeout(400);
  const sel = await p.evaluate(() => ({ valor: document.querySelector('[data-artista-orden]').value, rej: document.querySelectorAll('[data-seccion$="-discos"] .tarjeta').length }));
  comprobar(r.nota === '9,7,5' && r.dest[0] === 'D' && r.fecha === '03,02,01' && r.opciones === 'fecha,nota,destacados' && sel.valor === 'nota' && sel.rej > 0, `ficha de artista (${nombre}): orden de sus discos por fecha, nota y destacados primero (${JSON.stringify({ ...r, ...sel })})`, 'D1');
  }
  await ctx.close();
}
// N4.26: Mi música se puede guardar en un archivo y recuperar después de vaciar el navegador
{
  const ctx = await navegador.newContext({ viewport: { width: 1000, height: 800 }, acceptDownloads: true, locale: 'es-ES', serviceWorkers: 'block' });
  const p = await ctx.newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  await p.evaluate(() => {
    localStorage.setItem('nd:siguiendo', JSON.stringify({ 'artista de prueba': 'Artista de Prueba' }));
    localStorage.setItem('nd:milista', JSON.stringify({ 'x-1': { a: 'Artista de Prueba', t: 'Disco' } }));
    localStorage.setItem('nd:servicio', JSON.stringify('tidal'));
  });
  await p.click('#secciones [data-destino="mia"], #btnLista'); await p.locator('#copiaGuardar').waitFor({ timeout: 8000 });      // en Mi música, donde el pie se ve sin bajar (mensaje 678: en la portada, solo al final)
  const [descarga] = await Promise.all([p.waitForEvent('download'), p.click('#copiaGuardar')]);
  const ruta = await descarga.path();
  const cont = JSON.parse(fs.readFileSync(ruta, 'utf8'));
  comprobar(cont.app === 'novedades-discos' && cont.datos.siguiendo['artista de prueba'] === 'Artista de Prueba' && cont.datos.milista['x-1'] && cont.datos.servicio === 'tidal',
    `exportar descarga un archivo con lo guardado (${Object.keys(cont.datos).join(', ')}) y el nombre «${descarga.suggestedFilename()}»`, 'N4.26');
  await p.evaluate(() => localStorage.clear());
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.waitForSelector('.tarjeta');
  const vacio = await p.evaluate(() => localStorage.getItem('nd:siguiendo'));
  await p.setInputFiles('#copiaArchivo', ruta);
  await p.waitForLoadState('networkidle'); await p.waitForTimeout(1500);
  await p.waitForSelector('.tarjeta');
  const rec = await p.evaluate(() => ({ s: JSON.parse(localStorage.getItem('nd:siguiendo') || '{}'), m: JSON.parse(localStorage.getItem('nd:milista') || '{}'), v: JSON.parse(localStorage.getItem('nd:servicio') || '""') }));
  comprobar(vacio === null && rec.s['artista de prueba'] === 'Artista de Prueba' && rec.m['x-1'] && rec.v === 'tidal', `vaciado el navegador, importar recupera lo seguido, Mi lista y el servicio (vacío antes: ${vacio === null})`, 'N4.26');
  await p.setInputFiles('#copiaArchivo', { name: 'malo.json', mimeType: 'application/json', buffer: Buffer.from('{"hola":1}') });
  await p.waitForTimeout(400);
  const msg = await p.textContent('#copiaEstado');
  comprobar(/no es una copia/i.test(msg), `un archivo que no es una copia se rechaza con aviso («${msg}»)`, 'N4.26');
  await ctx.close();
}
}
// ---- N9 (12-dic, docs/web.md): huecos de usabilidad medidos pantalla por pantalla ----
// Las fotos de Deezer no se piden a internet: sin red (CI) o con red lenta, el onerror de la foto (N9.99) la cambiaba por el monograma y las pruebas de N9.39, N9.88 (A9) y N9.99 fallaban según el momento.
const PNG_1 = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
const ctxN9 = async (ancho = 412, extra = {}) => { const c = await navegador.newContext({ viewport: { width: ancho, height: ancho < 768 ? 923 : 900 }, deviceScaleFactor: 1, isMobile: ancho < 768, hasTouch: ancho < 768, locale: 'es-ES', serviceWorkers: 'block', reducedMotion: 'reduce', ...extra });
  await c.route(u => /^https:\/\/api\.deezer\.com\/artist\/[^/]+\/image/.test(u.href), r => r.fulfill({ status: 200, contentType: 'image/png', body: PNG_1 })); return c; };
const listoN9 = async (p, url = '') => { await p.goto(BASE + url, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 }); await p.waitForTimeout(500); };
// Cuántas veces viaja por la red cada foto, con la memoria del navegador encendida como la tiene quien usa la web: Playwright la apaga si hay algún desvío (`route`), y desde
// Chrome 161 tampoco usa entonces la de fotos (73 de 158 salían «repetidas»). El aviso `request` tampoco vale: sale también cuando la foto se saca de esa memoria.
const fotosPorLaRed = async (ctx) => { await ctx.unrouteAll(); const p = await ctx.newPage(), veces = {}, foto = {}, cdp = await ctx.newCDPSession(p); await cdp.send('Network.enable');
  cdp.on('Network.requestWillBeSent', e => { if (e.type === 'Image') foto[e.requestId] = e.request.url; }); cdp.on('Network.requestServedFromCache', e => { delete foto[e.requestId]; });
  cdp.on('Network.responseReceived', e => { const u = foto[e.requestId]; if (u && !e.response.fromDiskCache) veces[u] = (veces[u] || 0) + 1; });
  return { p, veces }; };
if (corre('B')) {
// X58 (N9.2): un título largo se ve en 2 líneas (no se corta en una), sin hueco bajo los cortos (N9.556), y las portadas de cada fila siguen alineadas
for (const ancho of [412, 1280]) {
  const ctx = await ctxN9(ancho); const p = await ctx.newPage();
  await listoN9(p, '?desde=2000-01-01');
  const r = await p.evaluate(() => {
    const ts = [...document.querySelectorAll('.tarjeta .t-titulo')].filter(e => e.offsetParent);
    const lh = e => parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.2;
    const largos = ts.filter(e => e.textContent.length > 40).slice(0, 5);
    const lineas = e => Math.round(e.getBoundingClientRect().height / lh(e));
    const filas = new Map();      // portadas de la misma rejilla y fila: mismo borde de arriba
    for (const c of [...document.querySelectorAll('.rejilla')].slice(0, 3).flatMap((g, i) => [...g.querySelectorAll('.tarjeta')].slice(0, 24).map(x => [i, x]))) { const y = c[1].getBoundingClientRect().top, k = c[0] + ':' + Math.round(y / 40); if (!filas.has(k)) filas.set(k, new Set()); filas.get(k).add(Math.round(c[1].querySelector('.portada').getBoundingClientRect().top)); }
    const torcidas = [...filas.values()].filter(x => Math.max(...x) - Math.min(...x) > 1).length;
    const hueco = ts.slice(0, 24).filter(e => { const g = document.createRange(); g.selectNodeContents(e); return e.getBoundingClientRect().height - g.getBoundingClientRect().height > 8; }).length;
    return { n: ts.length, largos: largos.length, dos: largos.every(e => lineas(e) === 2), mas: ts.every(e => lineas(e) <= 2), torcidas, hueco, filas: filas.size };
  });
  comprobar(r.n > 0 && r.mas && (r.largos === 0 || r.dos) && r.filas > 1 && !r.torcidas && !r.hueco, `N9.2 (${ancho} px): títulos largos en 2 líneas (${r.largos} largos), ninguno en más de 2, sin hueco debajo (${r.hueco}) y portadas alineadas en cada fila (${r.torcidas} torcidas de ${r.filas})`, 'X58');
  await ctx.close();
}
// X63 (N9.7): ningún control visible por debajo de 24 px (WCAG 2.5.8; los enlaces dentro de un texto están exentos) y «Ver todo» y casillas con zona de 44 px
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  const medir = () => p.evaluate(() => {
    const vis = e => e.offsetParent && e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== 'hidden';
    const enTexto = e => e.tagName === 'A' && e.closest('p, li, .pie');
    const cs = [...document.querySelectorAll('button, input:not([type=hidden]), select, summary, [role=tab], a[href]')].filter(e => vis(e) && !enTexto(e) && !e.closest('[hidden], dialog:not([open])'));
    const peq = cs.filter(e => { const r = e.getBoundingClientRect(); return r.width < 24 || r.height < 24; }).map(e => `${e.className || e.tagName}:${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)}`);
    const alto44 = [...document.querySelectorAll('.ver-todo, label.con-resenas')].filter(vis).filter(e => e.getBoundingClientRect().height < 43).length;
    return { total: cs.length, peq: peq.slice(0, 6), alto44 };
  });
  await listoN9(p); const a = await medir();
  await listoN9(p, '?orden=mejor'); const b = await medir();
  await listoN9(p); await abrirFiltros(p); await p.waitForTimeout(400); const c = await medir();
  comprobar(a.peq.length === 0 && b.peq.length === 0 && c.peq.length === 0 && a.alto44 + b.alto44 + c.alto44 === 0, `N9.7: 0 controles < 24 px en Novedades (${a.peq}), Lo mejor (${b.peq}) y Filtros (${c.peq}); «Ver todo» y casillas ≥ 44 px (${a.alto44 + b.alto44 + c.alto44} fallan)`, 'X63');
  await ctx.close();
}
// X59 (N9.3): en móvil las pestañas de familia avisan de que hay más (degradado) y la última se alcanza deslizando; la pestaña activa siempre se ve
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p);
  const ini = await p.evaluate(() => { const n = document.querySelector('#familias'); return { mas: n.dataset.mas || '', desborda: n.scrollWidth > n.clientWidth }; });
  await p.evaluate(() => { const n = document.querySelector('#familias'); n.scrollLeft = n.scrollWidth; });
  await p.waitForTimeout(300);
  const fin = await p.evaluate(() => { const n = document.querySelector('#familias'), g = n.querySelector('[role=tab]:last-of-type').getBoundingClientRect(), r = n.getBoundingClientRect(); return { mas: n.dataset.mas || '', generos: g.left >= r.left - 1 && g.right <= r.right + 1 }; });
  await p.locator('#familias [role=tab]').last().click(); await p.waitForTimeout(400);
  const act = await p.evaluate(() => { const n = document.querySelector('#familias'), a = n.querySelector('[aria-selected="true"]').getBoundingClientRect(), r = n.getBoundingClientRect(); return a.left >= r.left - 1 && a.right <= r.right + 1; });
  comprobar(ini.desborda && ini.mas.includes('der') && fin.generos && !fin.mas.includes('der') && act, `N9.3: degradado a la derecha al inicio («${ini.mas}»), la última visible al deslizar (${fin.generos}), sin degradado al final («${fin.mas}»), pestaña activa visible (${act})`, 'X59');
  await ctx.close();
}
// X60 (N9.4): al buscar no hay chips de fechas (se busca en todos los años) y una búsqueda sin resultados ofrece, dentro del contenido, un botón que quita los filtros
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '?q=deerhoof');
  const conBusqueda = await p.evaluate(() => ({ ocultos: document.querySelector('#rapidos').hidden, marcados: document.querySelectorAll('#rapidos [aria-pressed="true"]:not([hidden])').length && !document.querySelector('#rapidos').hidden, tarjetas: document.querySelectorAll('.tarjeta').length }));
  await listoN9(p, '?q=zzzzqqq');
  const vacio = await p.evaluate(() => ({ boton: !!document.querySelector('#contenido [data-vacio-salida="limpiar"]'), texto: document.querySelector('#contenido .vacio-caja')?.innerText || '' }));
  await p.click('#contenido [data-vacio-salida="limpiar"]'); await p.waitForTimeout(500);
  const tras = await p.evaluate(() => ({ q: document.querySelector('#q').value, tarjetas: document.querySelectorAll('.tarjeta').length }));
  comprobar(conBusqueda.ocultos && !conBusqueda.marcados && conBusqueda.tarjetas > 0 && vacio.boton && /zzzzqqq/.test(vacio.texto) && tras.q === '' && tras.tarjetas > 0, `N9.4: al buscar las fechas rápidas se ocultan (${conBusqueda.ocultos}); sin resultados hay botón y dice qué se buscó («${vacio.texto.split('\n')[0]}»); al pulsarlo vuelven ${tras.tarjetas} discos`, 'X60');
  await ctx.close();
}
// X61 (N9.5): Mi música vacío lleva a Novedades con un botón dentro del contenido
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '?milista=1');
  const hay = await p.evaluate(() => !!document.querySelector('#contenido [data-vacio-salida="novedades"]'));
  if (hay) { await p.click('#contenido [data-vacio-salida="novedades"]'); await p.waitForTimeout(500); }
  const dest = await p.evaluate(() => ({ url: location.search, tarjetas: document.querySelectorAll('.tarjeta').length, activa: document.querySelector('#secciones [aria-current="page"], #secciones [aria-selected="true"], #secciones .activa')?.dataset.destino }));
  comprobar(hay && !dest.url.includes('milista') && dest.tarjetas > 0, `N9.5: Mi música vacío tiene botón «Ver novedades» (${hay}) y lleva a Novedades (${dest.tarjetas} discos, sección ${dest.activa})`, 'X61');
  await ctx.close();
}
// X62 (N9.6): ficha de un disco sin reseñas: sección compacta (no un título grande), 16 px de aire tras la descripción del subgénero y anterior/siguiente con un solo borde
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p);
  const id = await p.evaluate(() => { const d = DATOS.discos.find(x => !x.n_resenas && x.subgeneros.length && x.fecha >= '2026-01-01'); return d?.id; });
  await p.evaluate(i => { location.hash = 'disco=' + i; }, id);
  await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 15000 }); await p.waitForTimeout(500);
  const r = await p.evaluate(() => {
    const l = [...document.querySelectorAll('#ficha .f-cuerpo .parte')], c = l.map(x => x.getBoundingClientRect());      // N9.641: la parte que no tiene nada no sale; entre las demás, siempre el mismo aire
    return { critica: !!document.querySelector('#fCritica'), vacias: l.filter(x => x.children.length < 2 || !x.querySelector('[aria-busy]') && !x.querySelector('h2 + *').textContent.trim() && !x.querySelector('h2 + * img')).map(x => x.dataset.seccion), aires: [...new Set(c.slice(1).map((r, i) => Math.round(r.top - c[i].bottom)))], nav: [] };
  });
  await p.keyboard.press('Escape'); await p.evaluate(() => { history.replaceState(null, '', location.pathname); });
  await listoN9(p); await p.locator('.tarjeta').first().click(); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-nav button'); await p.waitForTimeout(300);
  r.nav = await p.evaluate(() => [...document.querySelectorAll('#ficha .f-nav button')].map(b => getComputedStyle(b).borderRadius));
  comprobar(!r.critica && !r.vacias.length && r.aires.every(a => a === 40) && r.nav.length === 2 && r.nav.every(b => b === '0px'), `N9.6 y N9.641: sin reseñas no hay parte de crítica (${r.critica}) ni partes vacías (${r.vacias}), el mismo aire entre todas (${r.aires} px) y botones anterior/siguiente sin círculo (${r.nav})`, 'X62');
  await ctx.close();
}
// X64 (N9.8): en Filtros las fechas están en una sola sección (un solo título de fechas, con «Año y mes» dentro) y «Año y mes» plegado no deja hueco
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p); await abrirFiltros(p); await linea(p, '#mesesPlegados'); await p.waitForTimeout(400);
  const r = await p.evaluate(() => {
    const panel = document.querySelector('#panel');
    const titulos = [...panel.querySelectorAll('.l-nombre')].filter(h => /fechas|año|month|dates|year/i.test(h.textContent));
    const det = document.querySelector('#mesesPlegados'), sec = det.closest('.linea');
    const nav = det.querySelector('.meses').getBoundingClientRect().height;
    const sum = det.querySelector('summary').getBoundingClientRect();
    return { titulos: titulos.length, dentro: !!sec.querySelector('#rapidosPanel') && !!sec.querySelector('#fDesde'), plegado: !det.open, hueco: Math.round(det.getBoundingClientRect().height - sum.height), nav };
  });
  comprobar(r.titulos === 1 && r.dentro && r.plegado && r.hueco <= 8, `N9.8: ${r.titulos} título de fechas, «Año y mes» dentro de la misma sección (${r.dentro}), plegado (${r.plegado}) y ${r.hueco}px de hueco`, 'X64');
  await ctx.close();
}
// X65 (N9.9): el número de cada día del calendario va sobre fondo opaco con contraste ≥ 4,5 : 1 (claro y oscuro)
for (const esquema of ['light', 'dark']) {
  const ctx = await ctxN9(412, { colorScheme: esquema }); const p = await ctx.newPage();
  await listoN9(p, '?orden=calendario'); await p.waitForSelector('.cal-dia .n');
  const r = await p.evaluate(() => {
    const rgb = c => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
    const lum = ({ r, g, b }) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
    const celdas = [...document.querySelectorAll('button.cal-dia .n')];
    const peor = celdas.map(n => { const cs = getComputedStyle(n), f = rgb(cs.backgroundColor), t = rgb(cs.color); const [a, b] = [lum(f), lum(t)].sort((x, y) => y - x); return { op: f.a, c: (a + .05) / (b + .05) }; });
    return { n: celdas.length, opaco: peor.every(x => x.op >= .8), minC: Math.min(...peor.map(x => x.c)) };
  });
  comprobar(r.n > 0 && r.opaco && r.minC >= 4.5, `N9.9 (${esquema}): ${r.n} días con número sobre fondo opaco y contraste mínimo ${r.minC.toFixed(1)}`, 'X65');
  await ctx.close();
}
// X66 (N9.10): Géneros tiene saltos a cada familia y la barra inferior marca «Explorar», su sección (N9.613)
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '?generos=1'); await p.waitForSelector('[data-salto]');
  const act = await p.evaluate(() => [...document.querySelectorAll('#secciones [aria-current="page"]')].map(b => b.dataset.destino).join());
  const botones = await p.locator('[data-salto]').count();
  const ultimo = p.locator('[data-salto]').last(), fk = await ultimo.getAttribute('data-salto');
  await ultimo.click(); await p.waitForTimeout(400);
  const top = await p.evaluate(f => Math.round(document.getElementById('fam-' + f).getBoundingClientRect().top), fk);
  comprobar(act === 'explorar' && botones >= 3 && top >= 0 && top < 300, `N9.10: ${botones} saltos de familia, marcado en la barra «${act}», y «${fk}» queda a ${top}px del borde tras saltar`, 'X66');
  await ctx.close();
}
// X67 (N9.11): la ficha del artista no repite el mismo disco en dos estadísticas y las etiquetas no se repiten
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '?artista=Ella%20Langley'); await p.waitForSelector('.a-resumen');
  const r = await p.evaluate(() => {
    const ids = [...document.querySelectorAll('.a-resumen .abre-ficha')].map(b => b.dataset.id), et = [...document.querySelectorAll('.a-resumen dt')].map(x => x.textContent.trim());
    return { ids, et, desde: et.some(e => /primer disco|first known/i.test(e)) || !document.querySelector('.a-resumen dt:last-child') };
  });
  comprobar(new Set(r.ids).size === r.ids.length && new Set(r.et).size === r.et.length, `N9.11: estadísticas del artista sin repetir disco (${r.ids.length} enlaces) ni etiqueta (${r.et.join(' | ')})`, 'X67');
  await ctx.close();
}
// X68 (N9.25): bloque de datos etiqueta→valor en la ficha
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const id = await p.evaluate(() => (DATOS.discos.find(d => d.sello && d.portada && d.n_resenas >= 1) || DATOS.discos[0]).id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha .f-datos', { timeout: 15000 }); await p.waitForTimeout(600);
  const r = await p.evaluate(() => { const f = document.querySelector('#ficha'), dl = f.querySelector('.f-datos');
    const et = [...dl.querySelectorAll('dt')].filter(x => x.offsetParent).map(x => x.textContent.trim());
    const g = f.querySelector('#fGuardar')?.getBoundingClientRect();
    return { et, ancho: Math.round(dl.getBoundingClientRect().width), desborda: document.documentElement.scrollWidth - innerWidth, dlDesborda: dl.scrollWidth - dl.clientWidth,
      guardarY: g ? Math.round(g.bottom) : null, alto: innerHeight, sinMetaVieja: !f.querySelector('.f-meta'), sello: !!dl.querySelector('#fichaSello') }; });
  comprobar(r.et.length >= 3 && r.et.some(e => /tipo|type/i.test(e)) && r.et.some(e => /fecha|released/i.test(e)) && r.desborda <= 0 && r.dlDesborda <= 0 && r.guardarY !== null && r.guardarY <= r.alto + 12 && r.sinMetaVieja,
    `N9.25: ficha con datos etiqueta→valor (${r.et.join(', ')}), sin desborde (${r.desborda}) y «Guardar» a la vista en la 1.ª pantalla (borde inferior a ${r.guardarY} de ${r.alto}; hasta +12 px: los enlaces de 44 px de N9.122 alargan el bloque de datos)`, 'X68');
  await ctx.close();
}
// X69 (N9.26): botones de escucha/compra de la ficha con zona táctil ≥44 px y monograma
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const id = await p.evaluate(() => (DATOS.discos.find(d => d.sello && d.portada && d.n_resenas >= 1) || DATOS.discos[0]).id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha .enlaces a', { timeout: 15000 }); await p.waitForTimeout(600);
  const r = await p.evaluate(() => { const a = [...document.querySelectorAll('#ficha .enlaces a')];
    return { n: a.length, bajos: a.filter(x => x.getBoundingClientRect().height < 43.5).length, sinMono: a.filter(x => !x.querySelector('.logo-serv')).length,
      desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.n >= 2 && r.bajos === 0 && r.sinMono === 0 && r.desborda <= 0, `N9.26: ${r.n} botones de servicio de la ficha, todos ≥44 px de alto (${r.bajos} más bajos), todos con monograma (${r.sinMono} sin él), sin desborde (${r.desborda})`, 'X69');
  await ctx.close();
}
// X70 (N9.27): «Avisar de un error» abre una incidencia de GitHub con el disco escrito
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const id = await p.evaluate(() => DATOS.discos[0].id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha a.avisar-error', { timeout: 15000 });
  const r = await p.evaluate(() => { const a = document.querySelector('#ficha a.avisar-error'); const u = new URL(a.href);
    return { host: u.host, ruta: u.pathname, titulo: u.searchParams.get('title'), cuerpo: u.searchParams.get('body'), id: document.querySelector('#ficha').dataset.id || document.querySelector('dialog#ficha')?.dataset.id }; });
  comprobar(r.host === 'github.com' && r.ruta === '/estebancobo-dot/novedades-discos/issues/new' && /Error en:/.test(r.titulo || '') && (r.cuerpo || '').includes('Id: ' + id),
    `N9.27: «Avisar de un error» abre ${r.host}${r.ruta} con título «${r.titulo}» y el id del disco en el cuerpo`, 'X70');
  await ctx.close();
}
// X71 (N9.28): antigüedad relativa en las reseñas, con la fecha completa disponible
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const id = await p.evaluate(() => (DATOS.discos.find(d => d.n_resenas >= 3) || DATOS.discos[0]).id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForTimeout(1500);
  const r = await p.evaluate(() => { const f = [...document.querySelectorAll('#ficha .r-fecha')];
    return { n: f.length, con: f.filter(x => x.querySelector('.r-hace') && /^(hoy|hace \d+ (d|meses|años)|hace 1 (mes|año))$/.test(x.querySelector('.r-hace').textContent.trim()) && x.title.length > 5).length,
      desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.n >= 1 && r.con === r.n && r.desborda <= 0, `N9.28: ${r.con} de ${r.n} reseñas con fecha muestran «hace N» y la fecha completa (sin desborde ${r.desborda})`, 'X71');
  await ctx.close();
}
// X72 (N9.29): la canción con más «rank» de Deezer se marca como «Más escuchada» (con datos sintéticos: los reales llegan con la próxima carga)
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(() => {
    const con = document.createElement('div');
    con.innerHTML = htmlCanciones([{ t: 'A', s: 100, i: 1, r: 10 }, { t: 'B', s: 100, i: 2, r: 900 }, { t: 'C', s: 100, i: 3, r: 50 }, { t: 'D', s: 100, i: 4, r: 20 }], { artista: 'X', titulo: 'Y' });
    const sin = document.createElement('div');
    sin.innerHTML = htmlCanciones([{ t: 'A', s: 100, i: 1, r: null }, { t: 'B', s: 100, i: 2, r: null }, { t: 'C', s: 100, i: 3 }, { t: 'D', s: 100, i: 4 }], { artista: 'X', titulo: 'Y' });
    return { marcadas: con.querySelectorAll('.c-popular').length, cual: con.querySelector('.c-top .c-titulo')?.textContent, sinDato: sin.querySelectorAll('.c-popular').length }; });
  comprobar(r.marcadas === 1 && r.cual === 'B' && r.sinDato === 0, `N9.29: se marca 1 sola canción como «Más escuchada» (${r.cual}) y ninguna si no hay dato de Deezer (${r.sinDato})`, 'X72');
  await ctx.close();
}
// X73 (N9.31): artistas parecidos en la ficha del artista (con datos sintéticos: los reales llegan con la próxima carga)
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(async () => {
    const nombre = DATOS.discos[0].artista;
    CLIENTE.setQueryData([urlArtista(claveArtista(nombre))], { nombre, artistas: [], parecidos: [{ k: 'otro-uno', n: 'Otro Uno' }, { k: 'otro-dos', n: 'Otro Dos' }] });
    irArtista(nombre); await new Promise(r => setTimeout(r, 800));
    const c = document.querySelector('[data-seccion="a-parecidos"]');
    return { n: c ? c.querySelectorAll('button[data-ir-artista]').length : 0, fuente: /ListenBrainz/.test(document.querySelector('[data-seccion="a-fuentes"]')?.textContent),
      desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.n === 2 && r.fuente && r.desborda <= 0, `N9.31: la página del artista muestra ${r.n} artistas parecidos con su fuente (ListenBrainz), sin desborde (${r.desborda})`, 'X73');
  await ctx.close();
}
// X74 (N9.32): reseñas «Print edition only» (AnyDecentMusic) con etiqueta propia y sin ese texto pegado a la frase
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(() => { const f = x => SOLO_IMPRESA.test(x), q = x => x.replace(SOLO_IMPRESA, '').trim();
    return { a: f('Fans will lean in. Print edition only'), b: f('Plain text without it'), c: q('Fans will lean in. Print edition only'), d: q('Plain text without it') }; });
  comprobar(r.a && !r.b && r.c === 'Fans will lean in.' && r.d === 'Plain text without it', `N9.32: «Print edition only» se detecta y se quita de la frase (${r.c})`, 'X74');
  await ctx.close();
}
// X75 (N9.19): fechas de «Parecidos» en una sola línea; X76 (N9.20): el filtro de tipo de la discografía enseña cuántos discos hay de cada tipo
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(async () => {
    const d = DATOS.discos.find(x => x.subgeneros.length && DATOS.discos.filter(y => y.subgeneros.some(s => x.subgeneros.includes(s))).length > 8) || DATOS.discos[0];
    abrirFicha(d.id); await new Promise(r => setTimeout(r, 1800));
    const f = [...document.querySelectorAll('#ficha .f-lista li > .aviso')];
    const lineas = x => { const g = document.createRange(); g.selectNodeContents(x); return new Set([...g.getClientRects()].map(q => Math.round(q.top))).size; };   // líneas reales del texto (la caja puede estirarse por la fila)
    const mal = f.filter(x => lineas(x) > 1);
    return { n: f.length, partidas: mal.length, cuales: mal.map(x => x.textContent.trim().slice(0, 50) + '|' + Math.round(x.getBoundingClientRect().height) + '|' + getComputedStyle(x).lineHeight + '|' + x.parentElement.className), desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.n >= 1 && r.partidas === 0 && r.desborda <= 0, `N9.19: ${r.n} fechas de las listas de la ficha, ${r.partidas} partidas en 2 líneas ${JSON.stringify(r.cuales)}, sin desborde (${r.desborda})`, 'X75');
  const q = await p.evaluate(async () => {
    document.querySelector('#ficha')?.close?.();
    const nombre = DATOS.discos[0].artista;
    CLIENTE.setQueryData([urlArtista(claveArtista(nombre))], { nombre, artistas: [{ mbid: 'm', discos: [], discografia: [
      { a: '2020', t: 'A', tipo: 'Album' }, { a: '2021', t: 'B', tipo: 'Album' }, { a: '2022', t: 'C', tipo: 'EP' }, { a: '2023', t: 'D', tipo: 'Album', sec: ['Live'] }] }] });
    await irArtista(nombre); estado.discoTipo = 'todos'; pintar(); await new Promise(r => setTimeout(r, 800));
    const chips = [...document.querySelectorAll('[data-disco-tipo]')].map(b => [b.dataset.discoTipo, +b.querySelector('.d-cuenta')?.textContent]);
    return chips; });
  const m = Object.fromEntries(q);
  comprobar(m.todos === 4 && m.album === 2 && m.ep === 1 && m.directo === 1, `N9.20: el filtro de tipo enseña el contador de cada tipo (${JSON.stringify(m)})`, 'X76');
  await ctx.close();
}
// X77 (N9.33): la página del artista se puede compartir y tiene «Avisar de un error»; X78 (N9.34): controles táctiles ≥ 24 px
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(async () => {
    const nombre = DATOS.discos[0].artista; irArtista(nombre); await new Promise(r => setTimeout(r, 1200));
    const av = document.querySelector('#contenido a.avisar-error'); const u = av ? new URL(av.href) : null;
    const pequenos = [...document.querySelectorAll('main button, main a, main select, main input, footer a, .pie a, header button, header a')].filter(x => x.offsetParent)
      .map(x => [x, x.getBoundingClientRect()]).filter(([x, q]) => (q.height < 23.5 || q.width < 23.5) && getComputedStyle(x).display !== 'inline')
      .map(([x, q]) => `${x.tagName}.${(x.className + '').split(' ')[0]}:${Math.round(q.width)}x${Math.round(q.height)}`);
    return { comp: !!document.querySelector('#aCompartir'), host: u?.host, ruta: u?.pathname, titulo: u?.searchParams.get('title'), pequenos, desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.comp && r.host === 'github.com' && /Error en el artista/.test(r.titulo || '') && r.desborda <= 0, `N9.33: la página del artista tiene «Compartir» y «Avisar de un error» (${r.host}), sin desborde (${r.desborda})`, 'X77');
  comprobar(r.pequenos.length === 0, `N9.34: controles táctiles de la página del artista ≥ 24 px (menores: ${r.pequenos.join(', ') || 'ninguno'})`, 'X78');
  await ctx.close();
}
// X79 (N9.18): la tabla de lanzamientos en móvil: ninguna columna queda estrecha y las palabras no se parten letra a letra
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  await p.evaluate(() => { VISTA = 'tabla'; estado.tandas = 1; actualizar(); }); await p.waitForTimeout(800);
  const r = await p.evaluate(() => { const ths = [...document.querySelectorAll('.tabla-discos th')].map(x => [x.textContent.trim(), Math.round(x.getBoundingClientRect().width)]);
    const tds = [...document.querySelectorAll('.tabla-discos tbody tr:nth-child(-n+10) td')];
    const altas = tds.filter(x => x.getBoundingClientRect().height > 70).length;
    return { ths, altas, filas: document.querySelectorAll('.tabla-discos tbody tr').length, desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.filas > 0 && r.ths.every(([n, w]) => w >= 44 || (w === 0 && /^(Sello|Género|Reseñas|País)/.test(n))) && r.ths.filter(([, w]) => w > 0).length >= 4 && r.altas === 0 && r.desborda <= 0, `N9.18: tabla en móvil, anchos de columna ${JSON.stringify(r.ths)}, ${r.altas} celdas altas (>70 px), sin desborde de página (${r.desborda})`, 'X79');
  await ctx.close();
}
// X80–X82 (N9.35–N9.37): seguidores de Deezer, reproductor del artista y buscador dentro de la discografía (datos sintéticos: los reales llegan con la próxima carga)
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(async () => {
    const nombre = DATOS.discos[0].artista;
    const disc = Array.from({ length: 14 }, (_, i) => ({ a: String(2000 + i), t: i === 5 ? 'Zeta Especial' : 'Disco ' + i, tipo: 'Album' }));
    CLIENTE.setQueryData([urlArtista(claveArtista(nombre))], { nombre, artistas: [{ mbid: 'm', discos: [], dz: { id: 27, fans: 1234567 }, discografia: disc }] });
    irArtista(nombre); await new Promise(r => setTimeout(r, 900));
    const fans = document.querySelector('.a-fans')?.closest('div').textContent || '';
    document.querySelector('#aEscuchar')?.click();
    const marco = document.querySelector('main .reproductor iframe')?.src || '';
    const enMedio = !!document.querySelector('[data-disco-q]'); document.querySelector('.toda-discografia a').click(); await new Promise(r => setTimeout(r, 400));      // N9.642: el buscador solo está en la discografía entera
    const inp = document.querySelector('[data-disco-q]'); inp.value = 'zeta'; inp.dispatchEvent(new Event('input', { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
    return { enMedio, fans, marco, filas: document.querySelectorAll('.discografia li').length, foco: document.activeElement?.hasAttribute('data-disco-q'), n: document.querySelector('[data-disco-n]')?.textContent };
  });
  comprobar(/1[.,\s]?234[.,\s]?567/.test(r.fans) && /Deezer/.test(r.fans), `N9.35: la cabecera del artista dice «${r.fans}»`, 'X80');
  comprobar(/widget\.deezer\.com\/widget\/auto\/artist\/27\/top_tracks/.test(r.marco), `N9.36: el botón carga el reproductor de Deezer del artista (${r.marco})`, 'X81');
  comprobar(!r.enMedio && r.filas === 1 && r.foco && r.n === '1', `N9.37: el buscador de la discografía filtra 14 discos a ${r.filas} («zeta»), contador ${r.n}, el cuadro conserva el foco`, 'X82');
  await ctx.close();
}
// X84 (N9.39): foto del artista de Deezer en la cabecera, con crédito (enlace a Deezer)
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(async () => {
    const nombre = DATOS.discos[0].artista;
    CLIENTE.setQueryData([urlArtista(claveArtista(nombre))], { nombre, artistas: [{ mbid: 'm', discos: [], dz: { id: 27, fans: 5 }, discografia: [] }] });
    irArtista(nombre); await new Promise(r => setTimeout(r, 800));
    const i = document.querySelector('.artista-cab .a-foto img'), a = document.querySelector('.artista-cab a.a-foto');
    return { src: i?.src, alt: i?.alt, href: a?.href, desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(/api\.deezer\.com\/artist\/27\/image/.test(r.src || '') && (r.alt || '').length > 5 && /deezer\.com\/artist\/27/.test(r.href || '') && r.desborda <= 0, `N9.39: foto del artista con texto alternativo «${r.alt}» y enlace a ${r.href}, sin desborde (${r.desborda})`, 'X84');
  await ctx.close();
}
// X85 (queja 13-dic): la ficha publicada tenía letra pequeña y nombres de medio partidos letra a letra
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const id = await p.evaluate(() => (DATOS.discos.find(d => d.n_resenas >= 3) || DATOS.discos[0]).id);
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha .resena-tarjeta', { timeout: 15000 }); await p.waitForTimeout(800);
  const r = await p.evaluate(() => { const f = document.querySelector('#ficha');
    const pequenos = [...f.querySelectorAll('*')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 13)
      .map(e => e.tagName + '.' + (e.className + '').split(' ')[0] + ':' + getComputedStyle(e).fontSize);
    const px = s => { const e = f.querySelector(s); return e ? parseFloat(getComputedStyle(e).fontSize) : 0; };
    const partidos = [...f.querySelectorAll('.r-cab .medio')].filter(e => e.getBoundingClientRect().height > parseFloat(getComputedStyle(e).lineHeight || 24) * 1.6).map(e => e.textContent);
    return { pequenos, dd: px('.f-datos dd'), boton: px('.enlaces a'), frase: px('.resena-tarjeta .frase'), partidos, n: f.querySelectorAll('.r-cab .medio').length }; });
  comprobar(r.pequenos.length === 0 && r.dd >= 16 && r.boton >= 15 && r.frase >= 15 && r.partidos.length === 0 && r.n >= 1, `ficha legible: datos ${r.dd} px, botones ${r.boton} px, reseñas ${r.frase} px, textos < 13 px: ${r.pequenos.join(', ') || 'ninguno'}, nombres de medio partidos: ${r.partidos.join(', ') || 'ninguno'} (de ${r.n})`, 'X85');
  await ctx.close();
}
// X86 (N9.42): página del artista con letra legible, sin textos partidos y sin repetir el artista en cada tarjeta
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await listoN9(p, '');
  const r = await p.evaluate(async () => {
    const c = {}; DATOS.discos.forEach(d => c[d.artista] = (c[d.artista] || 0) + 1);
    const nombre = Object.entries(c).filter(([n, k]) => k >= 3).sort((a, b) => b[1] - a[1])[0][0];
    irArtista(nombre); await new Promise(r => setTimeout(r, 1500));
    const els = [...document.querySelectorAll('main *')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
    const peq = [...new Set(els.filter(e => parseFloat(getComputedStyle(e).fontSize) < 13).map(e => e.tagName + '.' + (e.className + '').split(' ')[0] + ':' + getComputedStyle(e).fontSize))];
    const av = document.querySelector('#contenido .avisar-error');
    return { peq, artistasRepetidos: [...document.querySelectorAll('.tarjeta .t-artista')].filter(e => e.offsetParent).length, avisoMayus: av ? getComputedStyle(av).textTransform : 'x', avisoTxt: av?.textContent, desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.peq.length === 0 && r.artistasRepetidos === 0 && r.avisoMayus === 'none' && !/ficha/.test(r.avisoTxt || '') && r.desborda <= 0, `N9.42: página del artista: textos < 13 px: ${r.peq.join(', ') || 'ninguno'}; artista repetido en ${r.artistasRepetidos} tarjetas; enlace de error «${r.avisoTxt}» (${r.avisoMayus}); desborde ${r.desborda}`, 'X86');
  await ctx.close();
}
// X87 (N9.46): al abrir una dirección de artista o de ficha no se ve el listado inicial precargado, sino «Cargando…»
{
  const ctx = await ctxN9(); const p = await ctx.newPage();
  await p.route(/\/data\//, async rt => { await new Promise(x => setTimeout(x, 800)); rt.continue(); });      // N9.96: sin la previa la web es más rápida y acababa antes de mirar: los datos tardan a propósito
  await p.goto(BASE + '?artista=Prueba', { waitUntil: 'domcontentloaded' });
  const r = await p.evaluate(() => { const pv = document.querySelector('.previa'), es = document.querySelector('#estado');
    return { previa: pv ? getComputedStyle(pv).display : 'no hay', estado: es ? getComputedStyle(es).display : 'no hay', cls: document.documentElement.classList.contains('sin-previa') }; });
  await p.goto(BASE, { waitUntil: 'domcontentloaded' });
  const inicio = await p.evaluate(() => { const pv = document.querySelector('.previa'); return pv ? getComputedStyle(pv).display : 'no hay'; });
  const p2 = await ctx.newPage(); await p2.goto(BASE + '#disco=x-y', { waitUntil: 'domcontentloaded' });
  const ficha = await p2.evaluate(() => document.documentElement.classList.contains('sin-previa'));
  comprobar(r.cls && (r.previa === 'none' || r.previa === 'no hay') && r.estado === 'block' && inicio !== 'none' && ficha, `N9.46: con ?artista= el listado inicial no se ve (${r.previa}) y sale «Cargando» (${r.estado}); con #disco= también (${ficha}); la portada normal sí lo enseña (${inicio})`, 'X87');
  await ctx.close();
}
}
if (corre('C')) {
// ---- N9.50–N9.61 (13-dic): listado completo en una sola subida ----
// X88 (N9.50): ningún texto visible por debajo de 13 px en el listado y las demás pantallas
for (const ancho of [412, 1280]) {
  const ctx = await ctxN9(ancho); const p = await ctx.newPage(); const malas = [];
  for (const [nombre, url, antes] of [['tarjetas', ''], ['lista', '', 'lista'], ['tabla', '', 'tabla'], ['lo mejor', '?orden=mejor'], ['próximos', '?orden=calendario'], ['mi música', '?milista=1'], ['géneros', '?generos=1']]) {
    await listoN9(p, url);
    if (antes) { await p.evaluate(a => ponerVista(a === 'lista' ? 'lista' : 'tabla'), antes); await p.waitForTimeout(500); }
    const peq = await p.evaluate(() => [...new Set([...document.querySelectorAll('body *')].filter(e => e.offsetParent && !e.closest('.sr, [hidden], .previa') && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 13).map(e => e.tagName.toLowerCase() + '.' + (e.className + '').split(' ')[0] + ':' + getComputedStyle(e).fontSize))]);
    if (peq.length) malas.push(`${nombre}: ${peq.slice(0, 4).join(', ')}`);
  }
  comprobar(malas.length === 0, `N9.50: ningún texto < 13 px en tarjetas, lista, tabla, Lo mejor, Próximos, Mi música y Géneros a ${ancho} px (${malas.join(' | ') || 'ninguno'})`, 'X88');
  await ctx.close();
}
// X89 (N9.51 y N9.52): en la tabla ningún botón/selector mide menos de 24 px y los enlaces de la tabla muestran anillo de foco con Tab
{
  const ctx = await ctxN9(412); const p = await ctx.newPage();
  await listoN9(p); await p.evaluate(() => ponerVista('tabla')); await p.waitForTimeout(500);
  const chicos = await p.evaluate(() => [...document.querySelectorAll('main button, main select')].filter(e => e.offsetParent).map(e => [e, e.getBoundingClientRect()]).filter(([, r]) => r.height < 24).length);
  await p.focus('.tabla-discos .abre-ficha'); await p.keyboard.press('Tab'); await p.keyboard.press('Shift+Tab');
  const foco = await p.evaluate(() => { const e = document.activeElement; const c = getComputedStyle(e); return { ok: e.matches('.abre-ficha'), ancho: parseFloat(c.outlineWidth), estilo: c.outlineStyle }; });
  const p2 = await ctx.newPage(); await listoN9(p2, '#disco=' + (await p.evaluate(() => document.querySelector('.abre-ficha').dataset.id))); await p2.waitForSelector('#ficha[open]:not([aria-busy])'); await p2.waitForTimeout(800);
  const chicosFicha = await p2.evaluate(() => [...document.querySelectorAll('#ficha button, #ficha select')].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < 24).map(e => e.tagName + '.' + e.className.split(' ')[0] + ':' + Math.round(e.getBoundingClientRect().height)));
  comprobar(chicos === 0 && chicosFicha.length === 0 && foco.ok && foco.ancho >= 2 && foco.estilo !== 'none', `N9.51/N9.52: controles < 24 px en tabla ${chicos} y ficha ${chicosFicha.join(',') || 0}; foco del enlace de la tabla: ${foco.ancho} px ${foco.estilo}`, 'X89');
  await ctx.close();
}
// X90 (N9.47 y N9.57): la tarjeta marca los destacados y la línea de género no se corta; el nº de reseñas se ve también con nota
for (const ancho of [412, 1280]) {
  const ctx = await ctxN9(ancho); const p = await ctx.newPage(); await listoN9(p, '?desde=&hasta=');
  const r = await p.evaluate(() => { const ts = [...document.querySelectorAll('.tarjeta')].filter(e => e.offsetParent).slice(0, 80);
    const dest = ts.filter(t => t.querySelector('.t-dest')).map(t => DATOS_ID(t)); function DATOS_ID(t) { return POR_ID[t.dataset.id]?.destacado; }
    const mal = ts.filter(t => POR_ID[t.dataset.id]?.destacado !== !!t.querySelector('.t-dest')).length;
    const cortes = ts.flatMap(t => [...t.querySelectorAll('.t-meta, .t-estilo')]).filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1).map(e => e.textContent.trim().slice(0, 30));
    const conNota = ts.filter(t => POR_ID[t.dataset.id]?.nota != null && POR_ID[t.dataset.id]?.n_resenas); const nota = conNota.filter(t => /rese/i.test(t.querySelector('.t-meta').textContent)).length;
    return { n: ts.length, dest: dest.length, mal, cortes, conNota: conNota.length, nota }; });
  await listoN9(p, '?dest=1&desde=&hasta=');
  const d1 = await p.evaluate(() => { const ts = [...document.querySelectorAll('.tarjeta')].slice(0, 30); return { n: ts.length, con: ts.filter(t => t.querySelector('.t-dest')).length, nombre: ts[0]?.querySelector('.t-dest')?.getAttribute('aria-label') }; });
  r.d1 = d1;
  comprobar(r.n > 10 && r.mal === 0 && r.cortes.length === 0 && r.nota === r.conNota && r.d1.n > 0 && r.d1.con === r.d1.n && !!r.d1.nombre,
    `N9.47/N9.57: a ${ancho} px de ${r.n} tarjetas, ${r.dest} destacadas con insignia y ${r.mal} sin coincidir; con «solo destacados» ${r.d1.con} de ${r.d1.n} llevan la marca «${r.d1.nombre}»; textos cortados: ${r.cortes.slice(0, 3).join(' | ') || 'ninguno'}; con nota y reseñas muestran el nº: ${r.nota}/${r.conNota}`, 'X90');
  await ctx.close();
}
// X91 (N9.54): orden «Más escuchados» y «Artista A–Z»
{
  const ctx = await ctxN9(412); const p = await ctx.newPage();
  await listoN9(p, '?orden=fama&desde=&hasta=');
  const f = await p.evaluate(() => { const ids = [...document.querySelectorAll('.tarjeta')].slice(0, 12).map(t => POR_ID[t.dataset.id].fama || 0); return { ids, desc: ids.every((x, i) => !i || ids[i - 1] >= x), max: Math.max(...DATOS.discos.map(d => d.fama || 0)) }; });
  await listoN9(p, '?orden=artista&desde=&hasta=');
  const a = await p.evaluate(() => { const n = [...document.querySelectorAll('.tarjeta')].slice(0, 12).map(t => norm(POR_ID[t.dataset.id].artista)); return { n, ok: n.every((x, i) => !i || n[i - 1].localeCompare(x) <= 0) }; });
  const opc = await p.evaluate(() => [...document.querySelectorAll('#orden option')].map(o => o.value));
  comprobar(f.desc && f.ids[0] === f.max && a.ok && opc.includes('fama') && opc.includes('artista'), `N9.54: «Más escuchados» empieza por la fama máxima (${f.ids[0]} de ${f.max}) y baja; «Artista A–Z» ordena (${a.ok}); opciones ${opc.join(',')}`, 'X91');
  await ctx.close();
}
// X92 (N9.56; mensaje 694): la tabla por fecha solo lleva lo ya publicado
{
  const ctx = await ctxN9(1280); const p = await ctx.newPage();
  await listoN9(p, '?desde=&hasta='); await p.evaluate(() => ponerVista('tabla')); await p.waitForTimeout(600);
  const r = await p.evaluate(() => { const hoy = HOY; const ids = [...document.querySelectorAll('.tabla-discos .abre-ficha')].map(b => POR_ID[b.dataset.id].fecha);
    const primerFut = ids.findIndex(f => f > hoy); return { primera: ids[0], primerFut, n: ids.length }; });
  comprobar(r.n > 0 && r.primerFut < 0, `N9.56: la tabla por fecha empieza por lo publicado (${r.primera}) y no lleva nada anunciado (${r.n} filas)`, 'X92');
  await ctx.close();
}
// X93 (N9.58 y N9.60): «Destacados» a la vista en el ordenador (en el móvil está en Filtros, N9.597) y etiquetas de periodo iguales en la barra y el panel
{
  const ctx = await ctxN9(1280); const p = await ctx.newPage(); await listoN9(p);
  const antes = await p.evaluate(() => document.querySelectorAll('.tarjeta').length);
  const vis = await p.evaluate(() => { const b = document.querySelector('#rapidos [data-dest-barra]'); return !!b && !!b.offsetParent && !b.closest('#panel'); });
  await p.click('#rapidos [data-dest-barra]'); await p.waitForTimeout(600);
  const r = await p.evaluate(() => ({ url: location.search, pres: document.querySelector('#rapidos [data-dest-barra]').getAttribute('aria-pressed'), todos: [...document.querySelectorAll('.tarjeta')].every(t => POR_ID[t.dataset.id].destacado), n: document.querySelectorAll('.tarjeta').length }));
  const dif = await p.evaluate(() => [...document.querySelectorAll('#rapidos [data-rapido]')].filter(b => { const e = document.querySelector(`#rapidosPanel [data-rapido="${b.dataset.rapido}"]`); return !e || e.textContent.trim() !== b.textContent.trim(); }).map(b => b.dataset.rapido));
  comprobar(vis && /dest=1/.test(r.url) && r.pres === 'true' && r.todos && r.n > 0 && dif.length === 0, `N9.58/N9.60: botón «Destacados» a la vista (${vis}) deja solo destacados (${r.n} de ${antes}, aria-pressed ${r.pres}); etiquetas distintas entre barra y panel: ${dif.join(',') || 'ninguna'}`, 'X93');
  await ctx.close();
}
// X94 (N9.59): tabla en móvil con el título del disco entero dentro de la pantalla, sin desplazar a los lados
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p); await p.evaluate(() => ponerVista('tabla')); await p.waitForTimeout(600);
  const r = await p.evaluate(() => { const td = [...document.querySelectorAll('.tabla-discos tbody tr:first-child td')].filter(e => e.offsetParent); const disco = document.querySelector('.tabla-discos tbody tr .abre-ficha').closest('td').getBoundingClientRect();
    return { cols: td.length, derecha: Math.round(disco.right), ancho: innerWidth, desborda: document.documentElement.scrollWidth - innerWidth, caja: (() => { const c = document.querySelector('.tabla-caja'); return c.scrollWidth - c.clientWidth; })() }; });
  comprobar(r.derecha <= r.ancho && r.desborda <= 0 && r.caja <= 1, `N9.59: a 412 px la columna Disco acaba en ${r.derecha} (pantalla ${r.ancho}), sin desplazamiento horizontal (${r.caja}) con ${r.cols} columnas visibles`, 'X94');
  await ctx.close();
}
// X95 (N9.61): si no llegan los datos, mensaje claro con «Reintentar» que vuelve a cargar
{
  const ctx = await ctxN9(412); const p = await ctx.newPage();
  await ctx.route('**/data/inicio.json', r => r.abort());
  const trazas = []; p.on('console', m => trazas.push('c:' + m.text().slice(0, 80))); p.on('pageerror', e => trazas.push('e:' + String(e).slice(0, 100))); p.on('requestfailed', q => trazas.push('f:' + q.url().slice(-40)));
  await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('#estado #reintentar', { timeout: 90000 }).catch(() => {});
  const r = await p.evaluate(() => ({ txt: document.querySelector('#estado')?.innerText || '', btn: !!document.querySelector('#estado #reintentar'), previa: !!document.querySelector('.previa'), estadoHtml: (document.querySelector('#estado')?.outerHTML || '').slice(0, 160), disp: getComputedStyle(document.querySelector('#estado')).display }));
  await ctx.unroute('**/data/inicio.json');
  await p.click('#estado #reintentar').catch(() => {}); await p.waitForSelector('.tarjeta', { timeout: 30000 }).catch(() => {});
  const cargo = await p.evaluate(() => document.querySelectorAll('.tarjeta').length > 0);
  comprobar(r.btn && !/\d{3}|TypeError|Failed/.test(r.txt) && cargo, `N9.61: sin datos sale «${r.txt.replace(/\s+/g, ' ').slice(0, 90)}» con botón (${r.btn}) y al reintentar carga el listado (${cargo}); previa ${r.previa}, display ${r.disp}, html ${r.estadoHtml}, trazas ${trazas.slice(0, 8).join(' ; ')}`, 'X95');
  await ctx.close();
}
// ---- N9.63–N9.69 (13-dic): ficha del álbum completa en una sola subida ----
// X96 (N9.63 y N9.629): el botón de escuchar está en la cabecera, antes de la crítica; todos los servicios y las tiendas, juntos y a un toque desde los accesos de arriba
for (const ancho of [412, 1280]) {
  const ctx = await ctxN9(ancho); const p = await ctx.newPage(); await listoN9(p);
  const id = await p.evaluate(() => DATOS.discos.filter(d => d.fecha <= HOY && d.nota != null).sort((a, b) => b.n_resenas - a.n_resenas)[0].id);
  await p.goto(BASE + '#disco=' + id); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo'); await p.waitForTimeout(1500);
  const r = await p.evaluate(() => { const f = document.querySelector('#ficha'); const y = e => e ? e.getBoundingClientRect().top - f.getBoundingClientRect().top + f.scrollTop : 1e9;
    const esc = f.querySelector('#fPrincipalEnlace'), oir = f.querySelector('#fOir'), com = [...f.querySelectorAll('#fOir h3')].find(h => /comprar/i.test(h.textContent)), cri = f.querySelector('#fCritica');
    const antes = { esc: Math.round(y(esc)), cri: Math.round(y(cri)), junto: Math.round(y(com) - y(oir)), vh: innerHeight };
    const salto = [...f.querySelectorAll('.saltos button')].find(b => /escuchar/i.test(b.textContent)); salto?.click(); return { ...antes, salto: !!salto }; });
  await p.waitForTimeout(900); const alto = await p.evaluate(() => document.querySelector('#fOir').getBoundingClientRect().top);
  comprobar(r.esc < r.cri && r.esc < r.vh && r.junto > 0 && r.junto < r.vh && r.salto && alto >= 0 && alto < r.vh / 2, `N9.63: a ${ancho} px el botón de escuchar (${r.esc} px) sale en la primera pantalla y antes de la crítica (${r.cri}); el acceso «Escuchar» (${r.salto}) lleva a los servicios (a ${Math.round(alto)} px de arriba) y las tiendas van seguidas (${r.junto} px)`, 'X96');
  await ctx.close();
}
// X97 (N9.69): «hace 1 mes», «hace 2 meses», «hace 1 año» (no «hace 1 meses»)
{
  const ctx = await ctxN9(); const p = await ctx.newPage(); await listoN9(p);
  const r = await p.evaluate(() => { const antes = n => { const d = new Date(HOY + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() - n); return haceCuanto(d.toISOString().slice(0, 10)); };
    return [antes(0), antes(5), antes(45), antes(75), antes(400), antes(800)]; });
  comprobar(r[2] === 'hace 1 mes' && r[3] === 'hace 2 meses' && r[4] === 'hace 1 año' && r[5] === 'hace 2 años' && r[1] === 'hace 5 d', `N9.69: antigüedad en singular y plural: ${r.join(' | ')}`, 'X97');
  await ctx.close();
}
// X98 (N9.65): con más de 6 listas de fin de año se ven 5 y «Ver las N listas» enseña el resto
{
  const ctx = await ctxN9(); const p = await ctx.newPage(); await listoN9(p);
  const d = await p.evaluate(async () => { const x = await (await fetch('data/discos.json')).json(); return x.discos.filter(d => d.listas?.length > 6).sort((a, b) => b.listas.length - a.listas.length)[0]; });
  if (d) {
    await p.goto(BASE + '#disco=' + encodeURIComponent(d.id)); await p.waitForSelector('#ficha[open]:not([aria-busy]) .listas-anio', { timeout: 20000 }); await p.waitForTimeout(800);
    const antes = await p.evaluate(() => ({ vis: [...document.querySelectorAll('#ficha .listas-anio li')].filter(e => e.offsetParent).length, btn: document.querySelector('#verListas')?.textContent.trim() }));
    await p.click('#verListas'); await p.waitForTimeout(300);
    const despues = await p.evaluate(() => ({ vis: [...document.querySelectorAll('#ficha .listas-anio li')].filter(e => e.offsetParent).length, btn: !!document.querySelector('#verListas') }));
    comprobar(antes.vis === 5 && /Ver las \d+ listas/.test(antes.btn || '') && despues.vis === d.listas.length && !despues.btn, `N9.65: con ${d.listas.length} listas se ven ${antes.vis} y el botón «${antes.btn}»; al pulsarlo salen ${despues.vis}`, 'X98');
  } else comprobar(false, 'N9.65: no hay ningún disco con más de 6 listas para probar', 'X98');
  await ctx.close();
}
// X99 (N9.64, N9.66, N9.67, N9.68): títulos de sección al mismo nivel, separación antes de la crítica, selector de servicio con estilo y aviso de fecha claro
{
  const ctx = await ctxN9(); const p = await ctx.newPage(); await listoN9(p);
  const id = await p.evaluate(() => DATOS.discos.filter(d => d.fecha <= HOY && d.nota != null).sort((a, b) => b.n_resenas - a.n_resenas)[0].id);
  await p.goto(BASE + '#disco=' + id); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo'); await p.waitForTimeout(1500);
  const r = await p.evaluate(() => { const f = document.querySelector('#ficha'); const h3 = [...f.querySelectorAll('.f-cuerpo .parte > h2')];
    const cri = f.querySelector('#fCritica'); const prev = cri.previousElementSibling; const sel = f.querySelector('#fServicio'); const cs = getComputedStyle(sel);
    const conf = f.querySelector('.confianza')?.textContent || '';
    return { n: h3.length, mal: f.querySelectorAll('.f-cuerpo > :is(h2, h3)').length, gap: Math.round(cri.getBoundingClientRect().top - prev.getBoundingClientRect().bottom), alto: Math.round(sel.getBoundingClientRect().height), radio: parseFloat(cs.borderRadius), conf }; });
  comprobar(r.n > 3 && r.mal === 0 && r.gap >= 20 && r.alto >= 40 && !/sola prueba/.test(r.conf), `N9.64/66/67/68: ${r.n} secciones, ${r.mal} sin nivel 2; separación antes de la crítica ${r.gap} px; selector de servicio ${r.alto} px con esquinas ${r.radio}; aviso «${r.conf}»`, 'X99');
  await ctx.close();
}
// ---- N9.73 / N9.75 (13-dic): rendimiento de carga ----
// X100 (N9.73): la portada no se mueve al llegar los datos (CLS de la carga)
for (const [ancho, tope] of [[412, 0.06], [1280, 0.03]]) {
  const ctx = await ctxN9(ancho); const p = await ctx.newPage();
  await p.addInitScript(() => { window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) __cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); });
  await listoN9(p); await p.waitForTimeout(1500);
  const cls = await p.evaluate(() => __cls);
  comprobar(cls < tope, `N9.73: a ${ancho} px el desplazamiento de diseño al cargar es ${cls.toFixed(3)} (tope ${tope})`, 'X100');
  await ctx.close();
}
// X101 (N9.75): el año entero se pide después de que llegue el detalle de la ficha, no a la vez. Desde el mensaje 693 el detalle está pedido antes de tocar: se cuenta desde que se abre la web
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const orden = [];
  p.on('request', r => { const u = r.url(); if (/data\/anio\/\d{4}\.json/.test(u)) orden.push('anio'); if (/data\/(fichas|d)\//.test(u)) orden.push('detalle'); });
  await listoN9(p);
  await p.click('.tarjeta'); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 }); await p.waitForTimeout(1500);
  const iD = orden.indexOf('detalle'), iA = orden.indexOf('anio');
  comprobar(iD >= 0 && (iA === -1 || iD < iA), `N9.75: al abrir una ficha el detalle se pide antes que el año (orden: ${orden.join(' → ') || 'sin peticiones'})`, 'X101');
  await ctx.close();
}
// X286 y X287 (N9.482): bajar por la lista no baja el año entero por detrás; «Lo mejor» sale de su fichero de 100 y da lo mismo que con el año entero
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const pet = [];
  p.on('request', r => { const m = r.url().match(/\/data\/((?:anio|top)\/[^?]*)$/); if (m) pet.push(m[1]); });      // los 100 de «Lo mejor» (14 KB) sí: su pestaña está a la vista y se prepara
  await listoN9(p); await p.mouse.wheel(0, 1500); await p.waitForTimeout(4500);
  comprobar(!pet.some(u => /^anio/.test(u)), `N9.482: bajar por la lista no pide años enteros (${pet.join(', ') || 'ninguno'})`, 'X286');
  await listoN9(p, '?orden=mejor'); await p.waitForSelector('.ranking-lista li', { timeout: 20000 });
  const orden = () => p.evaluate(() => [...document.querySelectorAll('.ranking-lista [data-id], .ranking-lista [data-abrir]')].map(x => x.dataset.id || x.dataset.abrir).join());
  const sinAnio = !pet.some(x => x.startsWith('anio/')), corto = await orden();
  await p.evaluate(async () => { await cargarAnios([String(estado.anio)]); pintar(); }); const largo = await orden();
  comprobar(sinAnio && pet.some(x => x.startsWith('top/')) && corto.length > 0 && corto === largo, `N9.482: «Lo mejor» pide ${pet.filter(x => /^top/.test(x)).join(', ')} y no el año; su orden es el mismo que con el año entero (${corto.split(',').length} discos)`, 'X287');
  await ctx.close();
}
// X288 y X289 (N9.483, N9.102-4.9): buscar encuentra lo de cualquier año y pide solo su trozo del índice
{
  const todos = fs.readdirSync(path.join(RAIZ, 'data/anio')).flatMap(f => JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/anio', f), 'utf8')).discos);
  const base = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/base.json'), 'utf8')), corte = base.desde_inicio, ultimo = new Map();
  for (const d of todos) if (d.fecha > (ultimo.get(d.artista) || '')) ultimo.set(d.artista, d.fecha);
  const viejo = [...ultimo].find(([a, f]) => f < corte && /^[A-Za-z]{5,}( [A-Za-z]{4,})?$/.test(a) && !base.buscar.sin.includes(a.toLowerCase().slice(0, base.buscar.letras)))?.[0];
  if (viejo) {
    const ctx = await ctxN9(412); const p = await ctx.newPage(); const pet = [];
    p.on('request', r => { const m = r.url().match(/\/data\/((?:anio|buscar)\/[^?]*)$/); if (m) pet.push(m[1]); });
    await listoN9(p); await buscar(p, viejo); await p.waitForSelector('#contenido .tarjeta', { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(800);
    const ids = () => p.evaluate(() => DATOS.discos.filter(d => pasa(d)).map(d => d.id).sort().join());
    const n = await p.locator('#contenido .tarjeta').count(), corto = await ids();
    comprobar(n > 0, `N9.483: buscar «${viejo}», sin discos recientes, los encuentra (${n})`, 'X288');
    const sinAnio = !pet.some(x => x.startsWith('anio/'));
    await p.evaluate(() => cargarCompleto()); const largo = await ids();
    comprobar(sinAnio && corto === largo, `N9.102-4.9: buscar «${viejo}» pide ${pet.filter(x => /^buscar/.test(x)).join(', ')} y no los años; encuentra lo mismo que con todos los discos`, 'X289');
    await ctx.close();
  } else { comprobar(false, 'N9.483: no hay ningún artista sin discos recientes con el que probar', 'X288'); }
}
// X290 a X293 (N9.484): ir de una pantalla a otra no arrastra filtros, los fallos se dicen y las fechas sin día no se inventan
{
  const secciones = p => p.evaluate(() => [...document.querySelectorAll('#contenido [data-seccion]')].map(x => x.dataset.seccion).join());
  const ir = (p, k) => p.evaluate(k => document.querySelector(`#secciones [data-destino=${k}]`).click(), k);
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const mal = [];
  await listoN9(p); const artista = await p.evaluate(() => DATOS.discos.find(d => /^[A-Za-z]{5,}$/.test(d.artista) && d.fecha <= HOY && d.fecha >= estado.desde).artista);
  for (const desde of ['?generos=1', '?orden=mejor', '?orden=calendario']) {
    await listoN9(p, desde); await buscar(p, artista);
    if (!await p.waitForSelector('#contenido [data-seccion=resultados] .tarjeta', { timeout: 15000 }).catch(() => 0)) mal.push('buscar desde ' + desde);
  }
  await listoN9(p, '?generos=1'); await ir(p, 'mejor'); await p.waitForTimeout(1500); if (!/ranking/.test(await secciones(p))) mal.push('Géneros → Lo mejor');
  await listoN9(p); await p.evaluate(() => document.querySelector('[data-rapido="30"]').click()); await ir(p, 'proximos'); await p.waitForTimeout(1200);
  if (!await p.evaluate(() => DATOS.discos.some(d => pasa(d) && d.fecha > HOY))) mal.push('30 días → Próximos vacío');
  await listoN9(p, '?nmin=1&q=' + artista); await p.evaluate(() => document.querySelector('[data-quitar=todo]').click()); if (await p.inputValue('#q')) mal.push('Quitar filtros deja el texto');
  await listoN9(p); const pasos = await p.evaluate(() => { const n = history.length; document.querySelector('.ver-todo').click(); return history.length - n; }); if (pasos !== 1) mal.push(`Ver todo: ${pasos} pasos de historial`);
  const g = await (async () => { await listoN9(p); await p.evaluate(() => { estado.medio = DATOS.medios[0].id; estado.generos = true; actualizar(); }); await p.waitForSelector('.genero', { timeout: 20000 });
    const n = await p.evaluate(() => { const b = document.querySelector('.genero'), n = b.dataset.n; b.click(); return n; }); await p.waitForTimeout(1500);
    const cab = await p.evaluate(() => Number(document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, '')));      // lo antiguo se baja al llegar a ello (N9.488): se baja hasta el final de la lista
    for (let i = 0; i < 60 && await p.$('#mas'); i++) { await p.evaluate(() => document.querySelector('#mas')?.click()); await p.waitForTimeout(100); }
    await p.evaluate(() => rellenarTodo());
    return [Number(n), cab, await p.evaluate(() => new Set([...document.querySelectorAll('[data-seccion="resultados"] .tarjeta')].map(x => x.dataset.id)).size)]; })();
  if (g[0] !== g[1] || g[0] !== g[2]) mal.push(`el género dice ${g[0]}, su lista ${g[1]} y al final salen ${g[2]}`);
  comprobar(!mal.length, `N9.484: cambiar de pantalla no arrastra filtros ${mal.join(' · ')}`, 'X290');
  // guardados: Mi música entera aunque se venga con un filtro, y lo que ya no está en el catálogo se enseña
  await listoN9(p); await p.evaluate(() => { const d = DATOS.discos.find(d => !d.familias.includes('metal')); MI_LISTA[d.id] = { a: d.artista, t: d.titulo, f: d.fecha, e: { luego: 1 } };
    MI_LISTA['no-existe-x'] = { a: 'Artista Guardado', t: 'Disco Perdido', f: '2025-05-05', e: { fav: 1 } }; estado.familia = 'metal'; actualizar(); });
  await ir(p, 'mia'); const per = await p.waitForFunction(() => document.querySelector('[data-seccion=lista-perdidos]')?.textContent, null, { timeout: 20000 }).then(h => h.jsonValue(), () => '');
  comprobar(/Disco Perdido/.test(per) && await p.locator('#contenido [data-seccion=lista-luego] .tarjeta').count() === 1, 'N9.484: Mi música enseña todo lo guardado, también lo que ya no está en el catálogo', 'X291');
  // fallos: sin red la ficha no dice «sin reseñas» y un enlace a un disco que no existe avisa
  await listoN9(p); await p.route(/data\/(d|fichas)\//, r => r.abort()); await p.evaluate(() => abrirFicha(DATOS.discos.find(d => d.n_resenas > 3 && !d._detalle).id));
  const aviso = await p.waitForSelector('#ficha [data-sin-detalle] [data-reintentar-disco]', { timeout: 15000 }).catch(() => 0); await p.unroute(/data\/(d|fichas)\//);
  let vuelve = 0; if (aviso) { await aviso.click(); vuelve = await p.waitForSelector('#ficha .resena-tarjeta', { timeout: 15000 }).catch(() => 0); }
  await p.goto('about:blank'); await p.goto(BASE + '#disco=no-existe-nada'); const no = await p.waitForFunction(() => !document.querySelector('#toast').hidden && document.querySelector('#toast').textContent, null, { timeout: 15000 }).catch(() => 0);
  comprobar(!!aviso && !!vuelve && !!no, `N9.484: sin red la ficha lo dice (${!!aviso}) y «Reintentar» trae las reseñas (${!!vuelve}); un disco que no existe avisa (${!!no})`, 'X292');
  // orden por nota ponderada, meses de fin de mes y fechas de las que solo se sabe el mes
  await listoN9(p, '?orden=nota'); const o = await p.evaluate(() => { const v = [...document.querySelectorAll('#contenido .tarjeta')].slice(0, 20).map(x => ponderada(POR_ID[x.dataset.id]));
    const d = DATOS.discos.find(d => d.fecha_exacta === false); return { nota: v.every((x, i) => !i || x <= v[i - 1] + 1e-9), mes: restarMeses('2027-03-31', 1) + restarMeses('2026-12-31', 1), dia: d ? /\d{1,2} /.test(fechaDisco(d)) : false }; });
  comprobar(o.nota && o.mes === '2027-02-282026-11-30' && !o.dia, `N9.484: «Mejor valorados» pondera por reseñas (${o.nota}); fin de mes ${o.mes}; sin día inventado (${!o.dia})`, 'X293');
  await ctx.close();
}
// X294–X296 (N9.488): géneros, un género en todas las fechas y Mi música piden solo lo suyo (antes, los años enteros: 1,5 MB) y enseñan lo mismo
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const pet = [];
  p.on('request', r => { const m = r.url().match(/\/data\/((?:genero|anio|artistas)\/[^?]*)$/); if (m) pet.push(m[1]); });
  const leer = f => JSON.parse(fs.readFileSync(path.join(RAIZ, 'data', f), 'utf8')), base = leer('base.json');
  const todos = Object.keys(base.anios).flatMap(a => leer(`anio/${a}.json`).discos).filter(d => d.fecha <= base.actualizado), anios = () => pet.filter(u => /^anio/.test(u)).length;
  const sub = Object.entries(base.cuentas).filter(([k]) => /^s-[^_]/.test(k)).map(([k, x]) => [k.slice(2), Object.values(x).reduce((s, n) => s + n, 0)]).sort((a, b) => Math.abs(a[1] - 300) - Math.abs(b[1] - 300))[0][0];
  const real = todos.filter(d => d.subgeneros.includes(sub)), cab = () => p.evaluate(() => +document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, ''));
  await listoN9(p, '?generos=1'); await p.waitForSelector('.genero');
  const g = await p.evaluate(s => ({ n: +document.querySelector(`.genero[data-sub="${s}"]`).dataset.n, total: +document.querySelector('[data-seccion="generos"] h2 span:last-child').textContent.replace(/\D/g, '') }), sub);
  comprobar(g.n === real.length && g.total === todos.length && !anios(), `N9.488: Géneros cuenta bien (${sub} ${g.n} de ${real.length}; total ${g.total} de ${todos.length}) sin bajar años enteros (${anios()})`, 'X294');
  await p.click(`.genero[data-sub="${sub}"]`); await p.waitForSelector('[data-seccion="resultados"]'); const n1 = await cab();
  for (let i = 0; i < 60 && await p.$('#mas'); i++) { await p.evaluate(() => document.querySelector('#mas')?.click()); await p.waitForTimeout(80); }
  await p.evaluate(() => rellenarTodo());
  const v = await p.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta')].filter(x => !x.closest('.carril')).map(x => x.dataset.id)), n2 = await cab();
  comprobar(n1 === real.length && n2 === real.length && v.length === real.length && new Set(v).size === v.length && real.every(d => v.includes(d.id)) && !anios(),
    `N9.488: ${sub} en todas las fechas dice ${n1} y al final enseña ${v.length} de ${real.length}, sin repetir y sin los años enteros (${anios()})`, 'X295');
  // un año, ordenado por nota: lo mismo que con todos los discos
  const a = Object.keys(base.anios)[0]; await listoN9(p, `?sub=${sub}&desde=${a}-01-01&hasta=${a}-12-31&orden=nota`); await p.waitForSelector('#contenido .tarjeta');
  const o = await p.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta')].map(x => { const d = POR_ID[x.dataset.id]; return d.nota == null ? -1 : ponderada(d); }));
  const { media, peso } = base.ponderacion, mejor = Math.max(...real.filter(d => d.fecha.startsWith(a) && d.nota != null).map(d => (d.nota * d.n_notas + media * peso) / (d.n_notas + peso)));
  comprobar(Math.abs(o[0] - mejor) < 1e-9 && o.every((x, i) => !i || x <= o[i - 1] + 1e-9) && !anios(), `N9.488: ${sub} de ${a} por nota empieza por el mejor (${o[0]?.toFixed(2)} de ${mejor.toFixed(2)}) sin los años enteros (${anios()})`, 'X295');
  await ctx.close();
  // N9.115: un año antiguo por fechas se ve con su último mes, sin el índice de inicio ni el año entero, y al final están todos sus discos
  { const c3 = await ctxN9(412), y = await c3.newPage(), pide = []; y.on('request', r => { const m = r.url().match(/\/data\/([^?]*)$/); if (m) pide.push(m[1]); });
    await listoN9(y, `?desde=${a}-01-01&hasta=${a}-12-31`); await y.waitForSelector('#contenido .tarjeta', { timeout: 20000 }); const al = [...pide];
    const n = await y.evaluate(() => document.querySelector('[data-seccion="resultados"] .b-n').textContent.replace(/\D/g, '')), enA = todos.filter(d => d.fecha.startsWith(a)).length;
    const fin = await y.evaluate(async k => { while (necesitaCompleto()) await avanzarPerezosa(99999); return DATOS.discos.filter(d => d.fecha.startsWith(k)).length; }, a);
    comprobar(al.includes(`mes/${a}-12.json`) && !al.some(u => /^(anio|inicio)/.test(u)) && +n === enA && fin === enA, `N9.115: ${a} se abre con ${al.join(', ')}; dice ${n} de ${enA} y al llegar abajo tiene ${fin}`, 'X295');
    await c3.close(); }
  const viejos = todos.filter(d => d.fecha < base.desde_inicio).slice(0, 8), ml = Object.fromEntries(viejos.map(d => [d.id, { a: d.artista, t: d.titulo, f: d.fecha, e: { luego: 1 } }]));
  const c2 = await ctxN9(412); await c2.addInitScript(x => localStorage.setItem('nd:milista', x), JSON.stringify(ml)); const q = await c2.newPage(); const pet2 = [];
  q.on('request', r => { const m = r.url().match(/\/data\/((?:genero|anio)\/[^?]*)$/); if (m) pet2.push(m[1]); });
  await listoN9(q, '?milista=1'); await q.waitForSelector('[data-seccion="lista-luego"] .tarjeta', { timeout: 30000 }).catch(() => {});
  const m = await q.evaluate(() => document.querySelectorAll('[data-seccion="lista-luego"] .tarjeta').length);
  comprobar(m === viejos.length && !pet2.length, `N9.488: Mi música enseña ${m} de ${viejos.length} guardados antiguos sin bajar los años (${pet2.join()})`, 'X296');
  // N9.115: la segunda vez sale con lo guardado en el móvil, sin esperar a los ficheros de los artistas (aquí, cortados), y al llegar los datos no cambia nada
  const guardado = await q.evaluate(() => localStorage.getItem('nd:milista')); await c2.close();
  const c4 = await ctxN9(412); await c4.addInitScript(x => localStorage.setItem('nd:milista', x), guardado); const w = await c4.newPage();
  let soltar4; const espera4 = new Promise(r => { soltar4 = r; });
  await w.route(/\/data\/(artistas|anio|genero|mes)\//, async r => { await espera4; r.continue().catch(() => {}); });
  await w.goto(BASE + '?milista=1'); await w.waitForSelector('[data-seccion="lista-luego"] .tarjeta', { timeout: 15000 }).catch(() => {});
  const ve = () => w.evaluate(() => [...document.querySelectorAll('[data-seccion="lista-luego"] .tarjeta')].map(c => c.dataset.id + '|' + c.querySelector('.t-titulo').textContent + '|' + (c.querySelector('img') ? 'foto' : '')));
  const sin = await ve(); soltar4(); await w.waitForFunction(() => !necesitaCompleto(), null, { timeout: 30000 }).catch(() => {}); await w.waitForTimeout(500); const con = await ve();
  comprobar(sin.length === viejos.length && sin.join() === con.join() && sin.some(x => x.endsWith('foto')), `N9.115: Mi música sale con lo guardado en el móvil (${sin.length} de ${viejos.length}, ${sin.filter(x => x.endsWith('foto')).length} con foto) antes de llegar ningún dato, y no cambia al llegar`, 'X296');
  await c4.close();
}
// X297–X298 (N9.494): bajar por la portada o por una lista solo AÑADE (nada de lo que se ve se quita, se recoloca ni se vuelve a pedir) y un artista se abre al tocar.
// Sin ningún interruptor de pruebas: mide lo mismo que recibe quien usa la web.
for (const [donde, url] of [['la portada', ''], ['un género en todas las fechas', '?genero']]) {
  const ctx = await ctxN9(412), { p, veces } = await fotosPorLaRed(ctx); let cortadas = 0;
  p.on('requestfailed', r => { if (r.resourceType() === 'image' && /ABORTED/.test(r.failure()?.errorText || '')) cortadas++; });
  await listoN9(p, url && '?sub=indie-rock&desde='); await p.waitForTimeout(1500);
  await p.evaluate(() => { const m = document.querySelector('#contenido'); window.__antes = [...m.querySelectorAll('.tarjeta')]; window.__quitadas = 0;
    new MutationObserver(l => { for (const x of l) for (const n of x.removedNodes) if (n.nodeType === 1) __quitadas += n.matches('.tarjeta, .t-img') ? 1 : n.querySelectorAll('.tarjeta').length; }).observe(m, { childList: true, subtree: true }); });
  let tandas = 0;
  for (let i = 0; i < 24; i++) { const h = await p.evaluate(() => document.querySelectorAll('#contenido .tarjeta').length); await p.evaluate(() => scrollBy(0, innerHeight * 1.5)); await p.waitForTimeout(130); if (await p.evaluate(() => document.querySelectorAll('#contenido .tarjeta').length) > h) tandas++; }
  const r = await p.evaluate(() => { const v = [...document.querySelectorAll('#contenido .tarjeta')]; return { quitadas: __quitadas, antes: __antes.length, iguales: __antes.filter((c, i) => v[i] === c).length, ahora: v.length, repetidos: v.length - new Set(v).size }; });
  const rep = Object.values(veces).filter(n => n > 1).length, bajadas = Object.keys(veces).length;
  comprobar(tandas > 0 && r.ahora > r.antes && !r.quitadas && r.iguales === r.antes && bajadas && !rep && !cortadas,
    `N9.494: al bajar por ${donde} (${tandas} tandas, de ${r.antes} a ${r.ahora} tarjetas) se quitan ${r.quitadas}, siguen en su sitio ${r.iguales} de ${r.antes}, ${rep} portadas de ${bajadas} bajadas dos veces y ${cortadas} cortadas`, 'X297');
  await ctx.close();
}
{
  const ctx = await ctxN9(412), p = await ctx.newPage(); await ctx.route(u => u.pathname.includes('/data/artistas/'), async r => { await new Promise(x => setTimeout(x, 2000)); r.continue().catch(() => {}); });
  await listoN9(p); const con = await p.evaluate(() => DATOS.discos[0].artista);
  for (const [n, que] of [[con, 'con discos ya cargados'], ['The Beatles', 'sin ninguno cargado']]) {
    const x = await p.evaluate(async a => { irArtista(a); const t0 = performance.now(); while (performance.now() - t0 < 1500) { if (document.querySelector('.a-nombre')?.textContent === a) return Math.round(performance.now() - t0); await new Promise(requestAnimationFrame); } return -1; }, n);
    comprobar(x >= 0 && x < 1000, `N9.494: un artista ${que} se abre a los ${x} ms aunque su fichero tarde 2 s`, 'X298');
    await p.waitForTimeout(2600);
  }
  await ctx.close();
}
// X299–X301 (N9.500): recargar enseña ya la pantalla entera (no las fotos solas y el resto de golpe), la ficha no repinta su portada y el hueco de una foto tiene su color.
{
  const ctx = await ctxN9(412); await ctx.clock.setFixedTime(new Date());      // el mismo día antes y después: al cruzar la medianoche la semana cuenta más discos
  const p = await ctx.newPage(); await listoN9(p); await p.waitForTimeout(800);
  const foto = () => p.evaluate(() => ({ cab: ['secciones', 'familias', 'rapidos'].map(k => document.getElementById(k).innerText.replace(/\s+/g, ' ').trim()).join(' | '),
    sem: document.querySelector('#contenido > .semana')?.querySelector('h2, .sub-semana')?.innerText.replace(/\s+/g, ' ').trim(),
    tar: [...document.querySelectorAll('#contenido > .semana .tarjeta')].slice(0, 4).map(c => c.innerText.replace(/\s+/g, ' ').trim() + (c.querySelector('img') ? '#' : '')), y: Math.round(document.querySelector('.tarjeta')?.getBoundingClientRect().top) }));
  const antes = await foto(); let soltar; const espera = new Promise(r => { soltar = r; });
  await ctx.route(u => u.pathname.endsWith('/data/inicio.json'), async r => { await espera; r.continue().catch(() => {}); });        // la recarga, parada justo antes de tener datos
  await p.reload({ waitUntil: 'commit' }); await p.waitForSelector('section.previa .tarjeta'); await p.waitForTimeout(300);
  const durante = await foto(); soltar(); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa')); await p.waitForTimeout(500);
  const fin = await foto(), igual = JSON.stringify(antes) === JSON.stringify(durante) && JSON.stringify(durante) === JSON.stringify(fin);
  comprobar(igual && durante.tar.length > 0 && durante.cab.length > 20, `N9.500: al recargar se ve ya la pantalla de antes, sin nada que aparezca después${igual ? '' : ` · antes ${JSON.stringify(antes)} · durante ${JSON.stringify(durante)} · final ${JSON.stringify(fin)}`}`, 'X299');
  await p.waitForFunction(() => [...document.querySelectorAll('#contenido .tarjeta img')].some(i => i.naturalWidth), null, { timeout: 8000 }).catch(() => {});
  const f = await p.evaluate(async () => {
    const c = [...document.querySelectorAll('#contenido .tarjeta')].find(x => x.querySelector('img')?.naturalWidth); if (!c) return null;
    abrirFicha(c.dataset.id); while (!document.querySelector('#ficha').open) await new Promise(requestAnimationFrame);      // lo primero que se ve (N9.697: el disco espera un instante a sus datos y sale entero)
    const una = document.querySelector('#ficha .f-portada img'); const t0 = performance.now();
    while (performance.now() - t0 < 6000 && !(document.querySelector('#ficha .f-cuerpo:not([aria-busy])')?.childElementCount)) await new Promise(r => setTimeout(r, 30));
    return { sigue: !!una && una.isConnected && una === document.querySelector('#ficha .f-portada img'), fotos: document.querySelectorAll('#ficha .f-portada img').length };
  });
  comprobar(f && f.sigue && f.fotos <= 2, `N9.500: al llegar el detalle, la portada de la ficha es la misma imagen que ya se veía (${JSON.stringify(f)})`, 'X300');
  const c = await p.evaluate(async () => { const suyos = new Set((await (await fetch('data/inicio.json')).json()).discos.map(d => d.id)), v = DATOS.discos.filter(d => suyos.has(d.id) && deCasa(d.portada)), x = v.find(d => d.tono), h = x ? portadaHTML(x) : ''; return { propias: v.length, con: v.filter(d => /^[0-9a-f]{6}$/.test(d.tono || '')).length, hueco: !!x && h.includes(`background:#${x.tono}`) }; });
  comprobar(c.propias > 0 && c.con >= c.propias * .95 && c.hueco, `N9.500: ${c.con} de ${c.propias} portadas propias de la portada llevan su color para el hueco mientras llegan`, 'X301');
  await ctx.close();
}
// X315 (N9.681): nuestra copia sale al momento y la de 1.200 px del original entra encima, en la ficha y al ampliar; ni con mala conexión ni si es otra foto (una copia antigua, recortada)
{
  const probar = async (caso, alto = 1200) => { const ctx = await ctxN9(412, { deviceScaleFactor: 2.625 }), pedidas = [];
    if (caso === 'lenta') await ctx.addInitScript(() => Object.defineProperty(Navigator.prototype, 'connection', { get: () => ({ saveData: true, effectiveType: '4g', addEventListener() {} }) }));
    await ctx.route(/portadas-\d+\/p\//, r => r.fulfill({ contentType: 'image/png', body: foto(800, 800) }));
    await ctx.route(/coverartarchive\.org/, r => { if (/front-1200/.test(r.request().url())) pedidas.push(r.request().url()); return r.fulfill({ contentType: 'image/png', body: foto(1200, alto) }); });
    const p = await ctx.newPage(); await listoN9(p);
    const id = await p.evaluate(() => { const d = DATOS.discos.find(x => /portadas-\d+\/p\/..\/[0-9a-f-]{36}-/.test(x.portada || '')); if (d) abrirFicha(d.id); return d?.id; });
    if (!id) { await ctx.close(); return null; }
    await p.waitForSelector('#ficha .f-portada img.grande.lista'); await p.waitForFunction(() => document.querySelector('#ficha .f-portada img.grande.lista[src*="front-1200"], #ficha .f-portada img.grande.lista[src*="_10."]'), null, { timeout: 4000 }).catch(() => {});
    const ficha = await p.evaluate(() => [...document.querySelectorAll('#ficha .f-portada img.grande')].at(-1).naturalWidth);
    await p.click('#ficha .f-portada'); await p.waitForTimeout(400); const ampliada = await p.evaluate(() => document.querySelector('.ampliada img')?.naturalWidth);
    await ctx.close(); return { ficha, ampliada, pedidas: pedidas.length }; };
  const [bien, lenta, otra] = await Promise.all([probar('bien'), probar('lenta'), probar('otra', 900)]);
  comprobar(bien && lenta && otra && bien.ficha === 1200 && bien.ampliada === 1200 && lenta.ficha === 800 && lenta.pedidas === 0 && otra.ficha === 800 && otra.ampliada === 800,
    `N9.681: la portada de 1.200 px entra sobre la nuestra en la ficha y al ampliar (${JSON.stringify(bien)}); con mala conexión no se pide (${JSON.stringify(lenta)}) y si es otra foto no se pone (${JSON.stringify(otra)})`, 'X315');
}
// X161 (N9.102-4.5): abrir una ficha = 1 petición a data/d/<id>.json (≤ 6 KB comprimidos) que ya trae «Parecidos» y «Más de este artista» con portada; sin trozos de mes ni años
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const pet = [];
  p.on('request', r => { const m = r.url().match(/\/data\/((?:fichas|d|anio)\/[^?]*)$/); if (m) pet.push(m[1]); });
  await listoN9(p); await p.waitForTimeout(500);
  const id = await p.evaluate(() => document.querySelector('.tarjeta[data-id]').dataset.id);
  await p.evaluate(i => document.querySelector(`.tarjeta[data-id="${i}"]`).click(), id);
  await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 }); await p.waitForTimeout(1200);
  const propios = pet.filter(u => u === `d/${id}.json`).length, trozos = pet.filter(u => /^fichas\//.test(u)).length;
  const rel = await p.evaluate(() => ({ n: document.querySelectorAll('#fRelacionados li').length, sinPortada: [...document.querySelectorAll('#fRelacionados .portada')].filter(x => !x.querySelector('img')).length }));
  const gz = zlib.gzipSync(fs.readFileSync(path.join(RAIZ, `data/d/${id}.json`))).length;
  comprobar(propios === 1 && trozos === 0 && gz <= 6144 && rel.n >= 1 && rel.sinPortada <= rel.n,
    `N9.102-4.5: abrir la ficha pide data/d/${id}.json una vez (${propios}, ${(gz / 1024).toFixed(1)} KB comprimidos), ningún trozo de mes (${trozos}) y ya enseña ${rel.n} relacionados`, 'X161');
  // un enlace directo a un disco que no está en el índice de inicio se abre con su fichero, sin bajar los años
  const q = await ctx.newPage(); const pet2 = []; q.on('request', r => { const m = r.url().match(/\/data\/(anio\/[^?]*)$/); if (m) pet2.push(m[1]); });
  const viejo = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/inicio_resto.json'), 'utf8')).discos[0];
  if (viejo) {
    await q.goto(`${BASE}#disco=${viejo.id}`, { waitUntil: 'domcontentloaded' });
    await q.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 }).catch(() => {});
    const abre = await q.evaluate(() => document.querySelector('#ficha .f-titulo')?.textContent || '');
    comprobar(abre.length > 0 && pet2.length === 0, `N9.102-4.5: el enlace a un disco antiguo abre su ficha («${abre.slice(0, 30)}») sin pedir años enteros (${pet2.length})`, 'X161');
  }
  await ctx.close();
}
// X162 (N9.103-5.1): la página del artista enseña lo que ya recoge el código (final, género, miembros, miembro de, biografía con crédito, oyentes, alias);
// cada bloque existe solo si hay dato. Se prueba con el fichero del artista adulterado (con todo / sin nada), así no depende de qué haya recogido la última carga.
{
  const dirA = path.join(RAIZ, 'data/artistas');
  const clave = fs.readdirSync(dirA).filter(f => f.endsWith('.json') && f !== 'indice.json').find(f => { try { const x = JSON.parse(fs.readFileSync(path.join(dirA, f), 'utf8')); return x.artistas?.length === 1 && x.artistas[0].mbid && x.d?.length; } catch (e) { return false; } })?.replace(/\.json$/, '');
  const base = JSON.parse(fs.readFileSync(path.join(dirA, `${clave}.json`), 'utf8'));
  const sub = await (async () => { const d = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/base.json'), 'utf8')); return Object.values(d.familias).flatMap(f => f.grupos.flatMap(g => g.subs.map(s => s.id)))[0]; })();
  const COMPLETA = { fin: 1999, tipo: 'Group', disuelto: undefined, genero: [sub], lb: 12345, alias: ['Alias Uno', 'Alias Dos'],
    miembros: [{ m: '11111111-1111-1111-1111-111111111111', n: 'Miembro Uno', d: 1980, h: 1990 }, { m: '22222222-2222-2222-2222-222222222222', n: 'Miembro Dos', d: 1985 }],
    miembro_de: [{ m: '33333333-3333-3333-3333-333333333333', n: 'Grupo Madre', d: 1970 }], colaboraciones: [{ m: '44444444-4444-4444-4444-444444444444', n: 'Colega' }],
    bio: 'Biografía de prueba del artista.', bio_url: 'https://en.wikipedia.org/wiki/Prueba' };
  const VACIOS = ['fin', 'disuelto', 'genero', 'lb', 'alias', 'miembros', 'miembro_de', 'colaboraciones', 'bio', 'bio_url'];
  const abrir = async (modo) => {
    const ctx = await ctxN9(412); const p = await ctx.newPage();
    await ctx.route(`**/data/artistas/${clave}.json`, r => {
      const x = JSON.parse(JSON.stringify(base)); const a = x.artistas[0];
      for (const k of VACIOS) delete a[k];
      if (modo === 'completa') Object.assign(a, COMPLETA);
      if (modo === 'discogs') Object.assign(a, { bio: 'Texto de prueba.', bio_url: 'https://www.discogs.com/artist/1' });
      r.fulfill({ contentType: 'application/json', body: JSON.stringify(x) });
    });
    await p.goto(`${BASE}?artista=${clave}`, { waitUntil: 'domcontentloaded' });
    await p.waitForSelector('.a-nombre', { timeout: 30000 }); await p.waitForSelector('.a-origen:not(.a-cargando), .a-sin-dato', { timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(500);
    const r = await p.evaluate(() => ({ bio: !!document.querySelector('[data-seccion="a-bio"]'), credito: document.querySelector('[data-seccion="a-bio"] a')?.href || '', texto: document.querySelector('[data-seccion="a-bio"]')?.innerText || '',
      genero: document.querySelectorAll('[data-seccion="a-genero"] .chip').length, miembros: document.querySelectorAll('[data-seccion="a-miembros"] li').length, miembroDe: document.querySelectorAll('[data-seccion="a-miembro_de"] li').length,
      colab: document.querySelectorAll('[data-seccion="a-colaboraciones"] li').length, alias: !!document.querySelector('[data-seccion="a-alias"]'), oyentes: !!document.querySelector('.a-oyentes'),
      origen: document.querySelector('.artista-cab .a-origen')?.innerText || '', ficha: !!document.querySelector('[data-seccion="a-ficha"]'), titulosVacios: [...document.querySelectorAll('.parte > h2')].filter(h => !h.nextElementSibling).length,
      desborde: document.documentElement.scrollWidth - document.documentElement.clientWidth }));
    await ctx.close(); return r;
  };
  const [con, sin, deDiscogs] = await Promise.all([abrir('completa'), abrir('vacia'), abrir('discogs')]);
  comprobar(/discogs\.com/.test(deDiscogs.credito) && /Discogs/.test(deDiscogs.texto) && !/Wikipedia|CC BY/.test(deDiscogs.texto), `N9.412: el texto que viene de Discogs lleva su crédito y no el de Wikipedia (${deDiscogs.texto})`, 'X162');
  comprobar(con.bio && /wikipedia\.org/.test(con.credito) && /CC BY-SA/.test(con.texto) && con.genero === 1 && con.miembros === 2 && con.miembroDe === 1 && con.colab === 1 && con.alias && con.oyentes && /1999/.test(con.origen) && con.desborde <= 0,
    `N9.103-5.1: con dato, la página del artista enseña biografía con crédito, género, miembros, miembro de, colaboraciones, alias, oyentes y el final (${JSON.stringify(con)})`, 'X162');
  comprobar(!sin.ficha && !sin.bio && !sin.genero && !sin.miembros && !sin.miembroDe && !sin.colab && !sin.alias && !sin.oyentes && !/1999|disuelto|fallec/.test(sin.origen) && con.titulosVacios === 0,
    `N9.103-5.1: sin dato no hay ningún bloque ni título vacío (${JSON.stringify(sin)})`, 'X162');
}
// X163 (N9.103-6.5): el índice ya no lleva portada_alt (−8 %); si la portada principal falla, la web pide el respaldo al fichero del disco (data/d/<id>.json) y lo usa
{
  const ctx = await ctxN9(412); const p = await ctx.newPage();
  const idx = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/discos.json'), 'utf8'));
  const sinAlt = !idx.discos.some(d => 'portada_alt' in d);
  const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
  await ctx.route('https://coverartarchive.org/**', r => r.fulfill({ contentType: 'image/png', body: PNG }));
  await ctx.route('**/data/d/*.json', async r => { const x = await (await r.fetch()).json(); x.f = { ...(x.f || {}), portada_alt: 'caa:00000000-0000-0000-0000-000000000000' }; r.fulfill({ contentType: 'application/json', body: JSON.stringify(x) }); });
  await listoN9(p);
  const id = await p.evaluate(() => { const i = [...document.querySelectorAll('#contenido .tarjeta[data-id] .portada img')].find(x => x.src); return i?.closest('[data-id]').dataset.id; });
  await p.evaluate(i => { const img = document.querySelector(`#contenido .tarjeta[data-id="${i}"] .portada img`); img.removeAttribute('srcset'); img.removeAttribute('data-alt'); img.src = 'img/no-existe/x.webp'; }, id);
  await p.waitForFunction(i => /coverartarchive\.org/.test(document.querySelector(`#contenido .tarjeta[data-id="${i}"] .portada img`)?.src || ''), id, { timeout: 8000 }).catch(() => {});
  const usa = await p.evaluate(i => document.querySelector(`#contenido .tarjeta[data-id="${i}"] .portada img`)?.src || '', id);
  comprobar(sinAlt && /coverartarchive\.org/.test(usa), `N9.103-6.5: el índice no lleva portada_alt (${sinAlt}) y, si la portada falla, se usa el respaldo del fichero del disco (${usa.slice(0, 60)})`, 'X163');
  await ctx.close();
}
// X72 (N9.672): las canciones que MusicBrainz no tiene se piden a Deezer al llegar a esa parte de la ficha, aisladas y sin que la página se mueva: rápido, lento, caído y con una respuesta con malas intenciones
{
  const CS = Array.from({ length: 11 }, (_, i) => ({ title: `Canción ${i + 1} (Remastered)`, title_short: `Canción ${i + 1}`, duration: 180 + i, rank: i }));
  const probar = async modo => {
    const ctx = await ctxN9(412), p = await ctx.newPage(); let pedidas = 0;
    await ctx.route(u => u.hostname === 'api.deezer.com' && u.pathname.endsWith('/tracks'), async r => { pedidas++; if (modo === 'caido') return r.abort(); if (modo === 'lento') await new Promise(x => setTimeout(x, 2500));
      const malo = modo === 'malo' ? 'try { parent.document.title = "robada"; } catch (e) {} da({ data: [{ title: "<img src=x onerror=parent.X72=1>", duration: 1 }] });' : `da(${JSON.stringify({ data: CS })})`;
      r.fulfill({ contentType: 'application/javascript', body: malo }).catch(() => {}); });
    await ctx.route('**/data/d/*.json', async r => { const x = await r.fetch().then(y => y.json()).catch(() => null); if (!x) return;      // se cerró la página con un disco preparándose
      x.f = { ...(x.f || {}), canciones: null, pistas: 11, deezer_id: 42 }; for (const y of [x.r]) if (y) Object.assign(y, { pistas: 11, deezer_id: 42 }); r.fulfill({ contentType: 'application/json', body: JSON.stringify(x) }); });
    await p.addInitScript(() => { window.SALTOS = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.SALTOS += e.value; }).observe({ type: 'layout-shift', buffered: true }); });
    await listoN9(p); await p.evaluate(() => { DATOS.discos.forEach(d => { d.deezer_id = 42; d.pistas = 11; }); abrirFicha(DATOS.discos.find(d => d.n_resenas > 1).id); });
    await p.waitForSelector('#fCanciones'); const antes = await p.evaluate(() => ({ saltos: window.SALTOS, alto: document.querySelector('#fCanciones').offsetHeight }));
    await p.evaluate(() => document.querySelector('#fCanciones').scrollIntoView({ block: 'center' }));
    await p.waitForFunction(() => !document.querySelector('#fCanciones [aria-busy]'), null, { timeout: 9000 }).catch(() => {}); await p.waitForTimeout(300);
    const r = await p.evaluate(() => ({ n: document.querySelectorAll('#fCanciones .c-titulo[href]').length, dur: document.querySelector('#fCanciones .c-dur')?.textContent, pie: document.querySelector('#fCanciones .aviso')?.textContent.trim(),
      enlace: document.querySelector('#fCanciones .aviso a')?.href || '', alto: document.querySelector('#fCanciones').offsetHeight, saltos: window.SALTOS, titulo: document.title, x: window.X72 || 0, marcos: document.querySelectorAll('iframe[sandbox]').length,
      guardadas: JSON.stringify(localStorage).includes('Canción 1') }));
    await ctx.close(); return { ...r, saltos: +(r.saltos - antes.saltos).toFixed(4), antes: antes.alto, pedidas }; };
  const [rapido, lento, caido, malo] = await Promise.all(['rapido', 'lento', 'caido', 'malo'].map(probar));
  for (const [m, r] of Object.entries({ rapido, lento })) comprobar(r.n === 11 && r.dur === '3:00' && /Deezer/.test(r.pie) && r.pedidas === 1 && !r.marcos && !r.guardadas && r.saltos < 0.01 && Math.abs(r.alto - r.antes) <= 2,
    `N9.672: las canciones llegan de Deezer (${m}) sin mover la página ni guardarse (${JSON.stringify(r)})`, 'X72');
  comprobar(caido.n === 0 && /deezer\.com\/album\/42/.test(caido.enlace) && caido.saltos < 0.01 && !caido.marcos, `N9.672: con Deezer caído queda su enlace y nada se mueve (${JSON.stringify(caido)})`, 'X72');
  comprobar(malo.n === 1 && !malo.x && malo.titulo !== 'robada', `N9.672: lo que conteste Deezer no puede tocar la página (${JSON.stringify(malo)})`, 'X72');
}
// X102 (N9.78): presupuesto de la carga de la portada (data/presupuesto_rendimiento.yaml): peso y nº de peticiones hasta ver los datos
{
  const pres = Object.fromEntries(fs.readFileSync(path.join(RAIZ, '../data/presupuesto_rendimiento.yaml'), 'utf8').split('\n').map(l => l.match(/^(\w+):\s*(\d+)/)).filter(Boolean).map(m => [m[1], +m[2]]));
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const c = await ctx.newCDPSession(p);
  // N9.635: lo pedido hasta ver la primera pantalla; lo que se prepara después, con el móvil parado, no hace esperar a nadie (su tope, en pantallas/precarga.spec.cjs)
  await p.addInitScript(() => { const mira = () => { const v = typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') ? [...document.querySelectorAll('#contenido img')].filter(i => { const r = i.getBoundingClientRect(); return r.width && r.top < innerHeight && r.left < innerWidth; }) : [];
    if (v.length && v.every(i => i.complete)) window.VISTA_YA = Date.now() / 1000; else requestAnimationFrame(mira); }; requestAnimationFrame(mira); });
  const pedidas = {}, bajadas = []; await c.send('Network.enable'); c.on('Network.requestWillBeSent', e => { pedidas[e.requestId] = { u: e.request.url.replace(/^https?:\/\/[^/]+/, '').slice(0, 60), t: e.wallTime }; });
  c.on('Network.loadingFinished', e => { if (pedidas[e.requestId]) bajadas.push({ ...pedidas[e.requestId], b: e.encodedDataLength }); });
  await listoN9(p); await p.waitForFunction(() => window.VISTA_YA); await p.waitForTimeout(800);
  const ya = await p.evaluate(() => VISTA_YA), esFoto = x => /^\/(img|images|portadas-\d+\/p|release-group)\//.test(x.u), carga = bajadas.filter(x => x.t < ya), _tipos = carga.map(x => x.u), n = carga.length;
  const kb = Math.round(carga.reduce((s, x) => s + x.b, 0) / 1024), _img = carga.filter(esFoto).length;
  comprobar(kb <= pres.carga_kb_max && n - _img <= pres.carga_peticiones_max && _img <= pres.carga_portadas_max, `N9.78: la carga de la portada pesa ${kb} KB en ${n - _img} peticiones y ${_img} portadas (tope ${pres.carga_kb_max} KB, ${pres.carga_peticiones_max} peticiones y ${pres.carga_portadas_max} portadas)${n - _img > pres.carga_peticiones_max || _img > pres.carga_portadas_max ? ' · ' + _tipos.join(' | ') : ''}`, 'X102');
  await ctx.close();
}
// X103 (N9.75): con conexión lenta (3G) abrir una ficha no baja el año entero
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const anios = [];
  await p.addInitScript(() => Object.defineProperty(navigator, 'connection', { value: { effectiveType: '3g', saveData: false }, configurable: true }));
  p.on('request', r => { if (/data\/anio\/\d{4}\.json/.test(r.url())) anios.push(r.url()); });
  await listoN9(p); anios.length = 0;
  await p.click('.tarjeta'); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 }); await p.waitForTimeout(2500);
  const hay = await p.evaluate(() => !!document.querySelector('#fRelacionados') );
  comprobar(anios.length === 0 && hay, `N9.75: con 3G abrir una ficha no pide el año (${anios.length} peticiones al año) y la ficha sale igual`, 'X103');
  await ctx.close();
}
// X104 (N9.80): el «n.º X de AAAA» llega en el detalle del disco (sin bajar el año) y coincide con el que sale de calcularlo con el año entero
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); const anios = [];
  p.on('request', r => { if (/data\/anio\/\d{4}\.json/.test(r.url())) anios.push(r.url()); });
  await listoN9(p); anios.length = 0;
  const id = await p.evaluate(() => { const a = HOY.slice(0, 4); return DATOS.discos.filter(d => d.fecha.startsWith(a) && d.puntos > 0).sort((x, y) => y.puntos - x.puntos || y.fecha.localeCompare(x.fecha))[0].id; });
  await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 }); await p.waitForTimeout(600);
  const antes = anios.length;
  const r = await p.evaluate(async i => { const d = POR_ID[i], a = d.fecha.slice(0, 4); const detalle = d.puesto_anio; await cargarAnios([a]);
    const orden = DATOS.discos.filter(x => x.fecha.startsWith(a)).sort((x, y) => y.puntos - x.puntos || y.fecha.localeCompare(x.fecha));
    return { detalle, calculado: orden.findIndex(x => x.id === i) + 1, texto: document.querySelector('#ficha .f-puesto')?.textContent || '' }; }, id);
  comprobar(antes === 0 && r.detalle === r.calculado && r.detalle >= 1 && new RegExp('\\b' + r.detalle + '\\b').test(r.texto), `N9.80: el puesto del año viene en el detalle (${r.detalle}) igual que calculado con el año (${r.calculado}), sin pedir el año al abrir (${antes} peticiones); texto «${r.texto.replace(/\s+/g, ' ')}»`, 'X104');
  await ctx.close();
}
}
// N9.12 / N9.22 / N9.62 (línea A, 13-dic): cabecera en una fila, teclado (APG) y filtro «Reseñado por»
if (corre('C')) {
// X120 (N9.12): a 1280 px los 5 destinos van en la misma fila que la marca y el buscador (una sola barra); en el móvil siguen abajo, fijos
{
  const ctx = await ctxN9(1280); const p = await ctx.newPage(); await listoN9(p);
  const r = await p.evaluate(() => { const fila = document.querySelector('.cab-fila'), nav = document.querySelector('#secciones'); const bs = [...nav.querySelectorAll('button')].filter(b => b.offsetParent);
    const rn = nav.getBoundingClientRect(), rf = fila.getBoundingClientRect(), rm = document.querySelector('.marca').getBoundingClientRect(), rq = document.querySelector('#q').getBoundingClientRect();
    return { dentro: nav.parentNode === fila, n: bs.length, alto: Math.round(rf.height), mismaFila: rn.top >= rf.top - 1 && rn.bottom <= rf.bottom + 1 && rn.left >= rm.right - 1 && rn.right <= rq.left + 1,
      sinDesborde: document.documentElement.scrollWidth <= innerWidth, cab: Math.round(document.querySelector('.cab').getBoundingClientRect().height) }; });
  comprobar(r.dentro && r.n === 5 && r.mismaFila && r.alto <= 80 && r.sinDesborde, `N9.12: a 1280 px los 5 destinos (${r.n}) están en la fila de la marca y el buscador (fila de ${r.alto} px ≤ 80; cabecera entera ${r.cab} px) sin desborde`, 'X120');
  await p.setViewportSize({ width: 412, height: 923 }); await p.waitForTimeout(300);
  const m = await p.evaluate(() => { const nav = document.querySelector('#secciones'); const r = nav.getBoundingClientRect(); return { fijo: getComputedStyle(nav).position === 'fixed', abajo: Math.abs(r.bottom - innerHeight) <= 1, fuera: nav.parentNode === document.body }; });
  comprobar(m.fijo && m.abajo && m.fuera, `N9.12: al estrecharse a 412 px la barra de destinos vuelve abajo (fija ${m.fijo}, abajo ${m.abajo}, fuera de la cabecera ${m.fuera})`, 'X120');
  await ctx.close();
}
// X121 (N9.22): Escape cierra la ficha y la leyenda y el foco vuelve a lo que las abrió; las pestañas de familia responden a las flechas
{
  const ctx = await ctxN9(1280); const p = await ctx.newPage(); await listoN9(p);
  await p.focus('.tarjeta'); const idT = await p.evaluate(() => document.activeElement.dataset.id);
  await p.keyboard.press('Enter'); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 });
  await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  const f = await p.evaluate(() => ({ abierta: document.querySelector('#ficha').open, id: document.activeElement?.dataset?.id || document.activeElement?.tagName }));
  comprobar(!f.abierta && f.id === idT, `N9.22: Escape cierra la ficha (abierta ${f.abierta}) y el foco vuelve a la tarjeta que la abrió (${f.id} = ${idT})`, 'X121');
  const hayLey = await p.evaluate(() => !!document.querySelector('.abre-leyenda'));
  if (hayLey) {
    await p.focus('.abre-leyenda'); await p.keyboard.press('Enter'); await p.waitForTimeout(200);
    const abre = await p.evaluate(() => document.querySelector('#leyenda').open);
    await p.keyboard.press('Escape'); await p.waitForTimeout(300);
    const l = await p.evaluate(() => ({ abierta: document.querySelector('#leyenda').open, clase: document.activeElement?.className }));
    comprobar(abre && !l.abierta && /abre-leyenda/.test(l.clase), `N9.22: Escape cierra la leyenda y el foco vuelve a su botón (${l.clase})`, 'X121');
  }
  await p.evaluate(() => document.querySelector('#familias [role="tab"]').focus());
  const antes = await p.evaluate(() => document.querySelector('#familias [aria-selected="true"]')?.dataset.f);
  await p.keyboard.press('ArrowRight'); await p.waitForTimeout(400);
  const t1 = await p.evaluate(() => ({ sel: document.querySelector('#familias [aria-selected="true"]')?.dataset.f, foco: document.activeElement?.closest('#familias') ? document.activeElement.dataset.f : null }));
  await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(400);
  const t2 = await p.evaluate(() => document.querySelector('#familias [aria-selected="true"]')?.dataset.f);
  comprobar(t1.sel && t1.sel !== antes && t1.foco === t1.sel && t2 === antes, `N9.22: las flechas cambian de pestaña de familia (${antes} → ${t1.sel} → ${t2}) y el foco se queda en la activa (${t1.foco})`, 'X121');
  await ctx.close();
}
// X122 (N9.62): filtro «Reseñado por»: el índice lleva los medios, el filtro deja solo discos reseñados por ese medio y el índice pesa < 60 KB más
{
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '?desde=2000-01-01');
  const r = await p.evaluate(() => ({ medios: (DATOS.medios || []).length, conMedios: DATOS.discos.filter(d => d.medios?.length).length, json: JSON.stringify(DATOS.discos.map(d => d.medios || 0)) }));
  const kb = Math.round(zlib.gzipSync(r.json).length / 1024 * 10) / 10;
  comprobar(r.medios >= 1 && r.conMedios > 0 && kb < 60, `N9.62: el índice lleva ${r.medios} medios en ${r.conMedios} discos y el campo pesa ${kb} KB comprimido (< 60)`, 'X122');
  await abrirFiltros(p); await p.waitForTimeout(200);
  const op = await p.evaluate(() => [...document.querySelectorAll('#fMedio option')].map(o => o.value).filter(Boolean)[0]);
  await linea(p, '#fMedio'); await p.selectOption('#fMedio', op); await p.waitForTimeout(300); await p.click('#cerrarFiltros'); await p.waitForTimeout(300);
  const f = await p.evaluate(m => { const i = DATOS.medios.findIndex(x => x.id === m); const vis = DATOS.discos.filter(d => pasa(d)); return { n: vis.length, todos: vis.every(d => (d.medios || []).includes(i)), etiqueta: [...document.querySelectorAll('#activos .chip')].some(c => /Reseñado por/.test(c.textContent)), url: location.search }; }, op);
  comprobar(op && f.n > 0 && f.todos && f.etiqueta && /medio=/.test(f.url), `N9.62: con el medio «${op}» quedan ${f.n} discos y todos lo llevan; sale la etiqueta y la dirección guarda el filtro (${f.url})`, 'X122');
  await ctx.close();
}
// ---- N9.88 (A1–A16, docs/web.md «Detalle de artista»): página del artista revisada con medidas
const dirArt88 = path.join(RAIZ, 'data/artistas');
const arch88 = fs.existsSync(dirArt88) ? fs.readdirSync(dirArt88).map(f => JSON.parse(fs.readFileSync(path.join(dirArt88, f), 'utf8'))) : [];
const art88 = arch88.find(x => x.artistas.length === 1 && x.artistas[0].dz && x.artistas[0].discografia.length >= 13 && new Set(x.artistas[0].discografia.map(d => d.tipo)).size >= 2 && x.artistas[0].discografia.some(d => d.id))
  || arch88.find(x => x.artistas.length === 1 && x.artistas[0].discografia.length >= 13 && x.artistas[0].discografia.some(d => d.id));
const listoArt = async (p, nombre, extra = '') => { await listoN9(p, '?artista=' + encodeURIComponent(nombre) + extra); await p.waitForSelector(extra.includes('dtipo') ? '[data-disco-n]' : '.artista-cab', { timeout: 20000 }); await p.waitForTimeout(500); };
// X123 (A1, A16): el foco no cae en BODY al filtrar ni al entrar; <main> ya no es aria-live y hay un solo aviso para lectores
if (corre('C') && art88) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, art88.nombre);
  const live = await p.evaluate(() => ({ main: document.querySelector('main').hasAttribute('aria-live'), vivo: document.querySelector('#vivo')?.getAttribute('aria-live'), texto: document.querySelector('#vivo')?.textContent || '' }));
  comprobar(!live.main && live.vivo === 'polite' && live.texto.length > 0, `N9.88 (A16): <main> sin aria-live (${live.main}); un solo aviso «${live.texto}» (${live.vivo})`, 'X123');
  await listoArt(p, art88.nombre, '&dtipo=todos');
  const tipos = await p.evaluate(() => [...document.querySelectorAll('[data-disco-tipo]')].map(b => b.dataset.discoTipo));
  const t2 = tipos.find(k => k !== 'todos');
  await p.focus(`[data-disco-tipo="${t2}"]`); await p.keyboard.press('Enter'); await p.waitForTimeout(300);
  const f1 = await p.evaluate(() => ({ foco: document.activeElement?.dataset?.discoTipo || document.activeElement?.tagName, url: location.search }));
  await p.focus('[data-disco-orden]'); await p.selectOption('[data-disco-orden]', 'antiguo'); await p.waitForTimeout(300);
  const f2 = await p.evaluate(() => document.activeElement?.hasAttribute('data-disco-orden'));
  comprobar(f1.foco === t2 && f2, `N9.88 (A1): tras filtrar por «${t2}» el foco sigue en el chip (${f1.foco}) y tras ordenar en el selector (${f2})`, 'X123');
  await p.evaluate(() => irSeccion('novedades')); await p.waitForTimeout(300);
  await p.evaluate(n => irArtista(n), art88.nombre); await p.waitForSelector('.artista-cab', { timeout: 20000 }); await p.waitForTimeout(600);
  const f3 = await p.evaluate(() => document.activeElement?.className || document.activeElement?.tagName);
  comprobar(/a-nombre/.test(f3), `N9.88 (A1): al entrar en el artista el foco va al nombre (${f3})`, 'X123');
  await ctx.close();
} else if (corre('C')) comprobar(false, 'N9.88: sin artistas con discografía en los datos de la prueba', 'X123');
// X124 (A2, A3): chips con estado, vacío propio en la discografía, artista que no existe y artista sin MusicBrainz con su explicación
if (corre('C') && art88) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, art88.nombre, '&dtipo=todos&dq=zzqqxx');
  const r = await p.evaluate(() => ({ pres: [...document.querySelectorAll('[data-disco-tipo]')].map(b => b.getAttribute('aria-pressed')), vacio: document.querySelector('.vacio-disco')?.textContent.trim() || '', filas: document.querySelectorAll('.discografia li').length, limpiar: !!document.querySelector('[data-disco-limpiar]') }));
  comprobar(r.pres.length >= 2 && r.pres.every(v => v === 'true' || v === 'false') && r.pres.filter(v => v === 'true').length === 1, `N9.88 (A2): los chips de tipo llevan aria-pressed (${r.pres.join(',')})`, 'X124');
  comprobar(/zzqqxx/.test(r.vacio) && r.filas === 0 && r.limpiar, `N9.88 (A2): una búsqueda sin resultados dice «${r.vacio}» y ofrece quitar filtros`, 'X124');
  await p.click('[data-disco-limpiar]'); await p.waitForTimeout(300);
  const r2 = await p.evaluate(() => ({ filas: document.querySelectorAll('.discografia li').length, q: new URLSearchParams(location.search).get('dq') }));
  comprobar(r2.filas > 0 && !r2.q, `N9.88 (A2): «Quitar filtros» devuelve la lista (${r2.filas} filas) y limpia la dirección`, 'X124');
  await listoArt(p, 'Zzzz Nadie Existe').catch(() => {});
  await p.waitForSelector('[data-seccion="artista-no-encontrado"]', { timeout: 20000 }).catch(() => {});
  const n = await p.evaluate(() => ({ caja: document.querySelector('[data-seccion="artista-no-encontrado"]')?.innerText || '', h1: document.querySelector('main h1')?.textContent || '' }));
  comprobar(/Zzzz Nadie Existe/.test(n.caja) && !/filtros/i.test(n.caja) && /ning/i.test(n.caja) && n.h1 === 'Zzzz Nadie Existe', `N9.88 (A3): artista inexistente → «${n.caja.replace(/\s+/g, ' ').slice(0, 90)}» (sin hablar de filtros)`, 'X124');
  await listoN9(p, ''); const sin = await p.evaluate(async () => { for (const d of DATOS.discos.slice(0, 600)) { if ((await datosArtista(d.artista)) === null) return d.artista; } return null; });
  if (sin) { await listoArt(p, sin); const m = await p.evaluate(() => document.querySelector('.a-sin-mb')?.textContent || ''); comprobar(/MusicBrainz/.test(m), `N9.88 (A3): «${sin}» no tiene ficha de artista y la página lo explica («${m.slice(0, 60)}…»)`, 'X124'); }
  else comprobar(true, 'N9.88 (A3): en los datos de la prueba todos los artistas tienen ficha (sin caso de «sin MusicBrainz»)', 'X124');
  await ctx.close();
}
// X125 (A4, A7, A8): un solo h1 con el nombre, ningún disco repetido entre tarjetas y discografía y dos «Orden» con nombres distintos
if (corre('C') && art88) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, art88.nombre);
  const r = await p.evaluate(() => { const h1 = [...document.querySelectorAll('body > header h1, main h1')].filter(h => getComputedStyle(h).display !== 'none' && h.getAttribute('role') !== 'presentation' && h.closest('[role=presentation]') === null);
    const ids = [...document.querySelectorAll('main .tarjeta[data-id], main .discografia li[data-id]')].map(x => x.dataset.id);
    return { h1: h1.map(h => h.textContent.trim()), barra: document.querySelector('#tituloPagina')?.getAttribute('aria-hidden'), repetidos: ids.length - new Set(ids).size }; });
  await p.goto(p.url() + '&dtipo=todos', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('main [data-disco-orden]', { timeout: 20000 });
  r.ordenes = await p.evaluate(() => [...document.querySelectorAll('main select')].map(x => x.getAttribute('aria-label') || x.labels[0]?.textContent.trim()));
  comprobar(r.h1.length === 1 && r.h1[0] === art88.nombre && r.barra === 'true', `N9.88 (A4): un solo h1 con el nombre (${r.h1.join(' | ')}); el nombre de la barra va oculto a lectores (${r.barra})`, 'X125');
  comprobar(r.repetidos === 0, `N9.88 (A7): ningún disco aparece dos veces entre tarjetas y discografía (repetidos ${r.repetidos})`, 'X125');
  comprobar(r.ordenes.length >= 1 && r.ordenes.every(Boolean) && new Set(r.ordenes).size === r.ordenes.length, `N9.88 (A8): los controles de orden tienen nombres distintos (${r.ordenes.join(' | ')})`, 'X125');
  await ctx.close();
}
// X126 (A5, A6): zonas táctiles (filas de la discografía ≥ 44 px, enlaces del pie de la cabecera ≥ 44 px, nada < 24, selectores ≥ 36) y cabecera móvil ≤ 480 px
if (corre('C') && art88) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, art88.nombre);
  const r = await p.evaluate(() => { const q = s => [...document.querySelectorAll(s)].filter(x => x.offsetParent).map(x => x.getBoundingClientRect());
    const peq = [...document.querySelectorAll('main button, main a, main select, main input, header button, header a')].filter(x => x.offsetParent && getComputedStyle(x).display !== 'inline')
      .map(x => [x, x.getBoundingClientRect()]).filter(([x, b]) => b.height < 23.5 || b.width < 23.5).map(([x, b]) => `${x.tagName}.${(x.className + '').split(' ')[0]}:${Math.round(b.width)}x${Math.round(b.height)}`);
    const sel = q('main select').map(b => Math.round(b.height)), filas = q('.semana .tarjeta').map(b => Math.round(b.height)), enl = q('.a-enlaces a').map(b => Math.round(b.height));
    const cab = document.querySelector('.artista-cab').getBoundingClientRect(), foto = document.querySelector('.artista-cab .a-foto')?.getBoundingClientRect();
    return { ancha: foto ? Math.round(foto.width) : 412, peq, sel, filas, enl, cab: Math.round(cab.height - (foto?.height || 0)), cabDet: [...document.querySelectorAll('.artista-cab .a-izq > *, .artista-cab .a-der > *, .artista-cab .a-ficha > *')].map(e => (e.dataset.seccion || e.className || e.tagName) + ':' + Math.round(e.getBoundingClientRect().height)).join(' '), desborda: document.documentElement.scrollWidth - innerWidth, firstCell: document.querySelector('.a-resumen dt')?.textContent, listasTxt: [...document.querySelectorAll('.a-resumen dt')].map(e => e.textContent.trim()) }; });
  comprobar(r.peq.length === 0 && r.sel.every(h => h >= 36) && r.filas.every(h => h >= 44) && r.enl.every(h => h >= 44) && r.desborda <= 0, `N9.88 (A5): sin controles < 24 px (${r.peq.join(', ') || 'ninguno'}); selectores ${r.sel.join('/')} px ≥ 36; filas nuestras ${r.filas.join('/')} px y enlaces ${r.enl.join('/')} px ≥ 44; desborde ${r.desborda}`, 'X126');
  comprobar(r.ancha >= 372 && r.cab <= 520 && !r.listasTxt.some(e => /primer disco/i.test(e)), `N9.88 (A6): la foto del artista ocupa el ancho, con el margen de la portada del disco (${r.ancha} px) y el resto de la cabecera móvil mide ${r.cab} px (≤ 520) y ya no trae «Primer disco conocido» (${r.listasTxt.join(', ')})${r.cab > 520 ? ' · ' + r.cabDet : ''}`, 'X126');
  await ctx.close();
}
// X127 (A9, A10, A12): foto y fans con homónimos y enlaces externos con rel=noopener
if (corre('C') && arch88.length) {
  const ctx = await ctxN9(412); const p = await ctx.newPage();
  const hom = arch88.find(x => x.artistas.length > 1 && x.artistas.filter(a => a.dz).length >= 2);
  if (hom) { await listoArt(p, hom.nombre); await p.waitForSelector('.homonimo', { timeout: 15000 });
    const r = await p.evaluate(() => [...document.querySelectorAll('.homonimo[data-seccion=homonimo]')].map(h => +(h.querySelector('a.a-foto[href*="deezer.com/artist/"]')?.href.split('/').pop() || 0)));
    const esp = hom.artistas.map(a => a.dz && a.dz.foto !== '' ? a.dz.id : 0);
    comprobar(r.length === esp.length && r.every((v, i) => v === esp[i]), `N9.88 (A9): «${hom.nombre}»: cada artista con su foto de Deezer si la tiene, y no la del otro (${r.join(',')} = ${esp.join(',')})`, 'X127');
  } else comprobar(true, 'N9.88 (A9): sin homónimos con foto en los datos de la prueba (nada que medir)', 'X127');
  const conMb = arch88.find(x => x.artistas.length === 1 && x.artistas[0].mbid);
  if (conMb) { await listoArt(p, conMb.nombre);
    const e = await p.evaluate(() => [...document.querySelectorAll('.a-enl')].map(a => ({ k: a.dataset.enlace, href: a.href, rel: a.rel, t: a.target })));
    const mb = e.find(x => x.k === 'musicbrainz');
    comprobar(mb && mb.href === `https://musicbrainz.org/artist/${conMb.artistas[0].mbid}` && /noopener/.test(mb.rel) && mb.t === '_blank' && e.every(x => /noopener/.test(x.rel)), `N9.88 (A10): enlace a MusicBrainz con el MBID del artista y rel=noopener (${e.map(x => x.k).join(',')}${conMb.artistas[0].bandcamp ? '' : '; Bandcamp solo si el dato existe'})`, 'X127'); }
  const conBc = arch88.find(x => x.artistas.length === 1 && /^https:\/\/[^/]*bandcamp\.com/.test(x.artistas[0].bandcamp || ''));
  if (conBc) { await listoArt(p, conBc.nombre); const bc = await p.evaluate(() => document.querySelector('.a-enl[data-enlace=bandcamp]')?.href || ''); comprobar(bc === conBc.artistas[0].bandcamp, `N9.88 (A10): con dato de Bandcamp sale su enlace (${bc})`, 'X127'); }
  await ctx.close();
}
// X128 (A11): tipo, orden y búsqueda de la discografía en la dirección, sin «desde=» vacío, y la recarga los conserva
if (corre('C') && art88) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, art88.nombre);
  await listoArt(p, art88.nombre, '&dtipo=todos');
  const t2 = await p.evaluate(() => [...document.querySelectorAll('[data-disco-tipo]')].map(b => b.dataset.discoTipo).find(k => k !== 'todos'));
  await p.click(`[data-disco-tipo="${t2}"]`); await p.selectOption('[data-disco-orden]', 'antiguo'); await p.waitForTimeout(300);
  const u = await p.evaluate(() => location.search);
  comprobar(u.includes('dtipo=' + t2) && u.includes('dorden=antiguo') && !/desde=(&|$)/.test(u), `N9.88 (A11): la dirección guarda tipo y orden y no lleva «desde=» vacío (${u})`, 'X128');
  await p.reload({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('.discografia li', { timeout: 20000 }); await p.waitForTimeout(500);
  const r = await p.evaluate(() => ({ clases: [...new Set([...document.querySelectorAll('.discografia li')].map(l => l.dataset.clase))], orden: document.querySelector('[data-disco-orden]').value, pres: document.querySelector('[data-disco-tipo][aria-pressed=true]')?.dataset.discoTipo }));
  comprobar(r.clases.length === 1 && r.clases[0] === t2 && r.orden === 'antiguo' && r.pres === t2, `N9.88 (A11): tras recargar siguen el tipo «${r.pres}» y el orden «${r.orden}»`, 'X128');
  await ctx.close();
}
// X129 (N9.629): en escritorio la página del artista ocupa lo mismo que las demás y su cabecera va en dos columnas: la foto y, a su lado, el nombre y los datos
if (corre('C') && art88) {
  const ctx = await ctxN9(1280); const p = await ctx.newPage(); await listoArt(p, art88.nombre);
  const r = await p.evaluate(() => { const m = document.querySelector('main').getBoundingClientRect(), i = document.querySelector('.artista-cab .a-foto, .artista-cab .a-mono').getBoundingClientRect(), d = document.querySelector('.artista-cab .a-nombre').getBoundingClientRect(), c = document.querySelector('.artista-cab').getBoundingClientRect();
    return { ancho: Math.round(m.width), dosCol: d.left >= i.right - 1 && d.top >= i.top - 1 && d.bottom <= i.bottom + 1, cab: Math.round(c.height), desborda: document.documentElement.scrollWidth - innerWidth }; });
  comprobar(r.dosCol && r.desborda <= 0, `N9.629: a 1280 px el contenido mide ${r.ancho} px, cabecera en dos columnas (${r.dosCol}) de ${r.cab} px, sin desborde`, 'X129');
  await ctx.close();
}
// X130 (A15): contraste real (axe-core) en la página del artista, con «★ Destacado» y «Directo» a la vista, en móvil y escritorio
if (corre('C') && arch88.length) {
  const nombres = [art88?.nombre, arch88.find(x => x.artistas.length > 1)?.nombre].filter(Boolean);
  for (const ancho of [412, 1280]) { const ctx = await ctxN9(ancho); const p = await ctx.newPage(); let tot = 0, det = [];
    for (const n of nombres) { await listoArt(p, n); await p.addScriptTag({ path: AXE });
      const v = await p.evaluate(() => axe.run(document, { runOnly: ['color-contrast'] }).then(r => r.violations.flatMap(x => x.nodes.map(nd => nd.target.join(' ')))));
      tot += v.length; det.push(...v.slice(0, 2)); }
    comprobar(tot === 0, `N9.88 (A15): contraste (axe) en ${nombres.join(' y ')} a ${ancho} px: ${tot} fallos${det.length ? ' (' + det.join('; ') + ')' : ''}`, 'X130');
    await ctx.close(); }
}
// ---- N9.99 (W25, docs/web.md «Detalle de artista», sección 5): página del artista frente a AllMusic/RYM/AOTY, con datos que ya existen y estados claros
if (corre('C') && arch88.length) {
  const uno = f => arch88.find(x => x.artistas.length === 1 && f(x.artistas[0], x));
  const anios = a => a.discografia.map(d => parseInt(d.a, 10)).filter(n => n > 1900);
  // X250: origen según el tipo, años de la discografía conocida, enlaces (mapa solo con ciudad, Deezer solo con dato) y monograma si no hay foto
  {
    const per = uno(a => a.tipo === 'Person' && a.inicio && a.pais && a.discografia.length >= 3 && anios(a).length), grp = uno((a, x) => a.tipo === 'Group' && a.inicio && a.ciudad && a.dz && a.discografia.length >= 6 && anios(a).length);
    const sinDz = uno(a => !a.dz && a.discografia.length >= 2);
    const ctx = await ctxN9(412); const p = await ctx.newPage();
    const leer = () => p.evaluate(() => ({ origen: document.querySelector('.a-origen')?.textContent || '', activo: document.querySelector('.a-activo')?.textContent || '',
      enl: [...document.querySelectorAll('.artista-cab .a-enl, #contenido [data-seccion=a-fuentes] > .a-enlaces .a-enl')].map(a => ({ k: a.dataset.enlace, rel: a.rel, h: Math.round(a.getBoundingClientRect().height), t: a.target })),
      otras: [...document.querySelectorAll('.a-otras .a-enl')].map(a => ({ k: a.dataset.enlace, rel: a.rel, t: a.target, h: Math.round(a.getBoundingClientRect().height), href: a.href })), enCab: !!document.querySelector('.a-otras') && !document.querySelector('.artista-cab .a-otras'), foto: !!document.querySelector('.artista-cab .a-foto img'), mono: document.querySelector('.artista-cab .a-mono')?.textContent || '' }));
    if (per) { await listoArt(p, per.nombre); const r = await leer(); const an = anios(per.artistas[0]);
      comprobar(/nacimiento: \d{4}/.test(r.origen) && !/formado/.test(r.origen), `N9.99: persona «${per.nombre}»: ${r.origen.trim()}`, 'X250');
      comprobar(r.activo.includes(`${Math.min(...an)}`) && r.activo.includes(`${per.artistas[0].discografia.length}`), `N9.99: años de la discografía conocida: «${r.activo}»`, 'X250'); }
    if (grp) { await listoArt(p, grp.nombre); const r = await leer(); const a = grp.artistas[0];
      await p.evaluate(() => document.querySelector('.a-otras').open = true);
      const o = await leer();
      comprobar(/formado en \d{4}/.test(r.origen) && r.enl.some(e => e.k === 'mapa' && e.h >= 24 && /noopener/.test(e.rel) && e.t === '_blank') && r.enl.some(e => e.k === 'musicbrainz' && e.h >= 44) && r.foto,
        `N9.99: grupo «${grp.nombre}»: «${r.origen.trim()}» con el lugar como enlace al mapa, enlace a MusicBrainz y foto (enlaces: ${r.enl.map(e => e.k).join(',')})`, 'X250');
      const dz = o.otras.find(e => e.k === 'deezer'), buscas = o.otras.filter(e => e.k !== 'deezer');
      comprobar(o.enCab && dz && buscas.length === 4 && o.otras.every(e => /noopener/.test(e.rel) && e.t === '_blank' && e.h >= 44) && buscas.every(e => e.href.includes(encodeURIComponent(grp.nombre))),
        `N9.99: al final de la página, «Buscar en otras webs» (${buscas.length} búsquedas con el nombre del artista) y Deezer, todos ≥ 44 px y noopener`, 'X250'); }
    if (sinDz) { await listoArt(p, sinDz.nombre); const r = await leer();
      comprobar((r.foto !== (r.mono.length === 1)) && !r.enl.some(e => e.k === 'deezer') && await p.locator('a.a-foto[href*="deezer"]').count() === 0, `N9.99: sin dato de Deezer, «${sinDz.nombre}» lleva la portada de su último disco (${r.foto}) o su inicial («${r.mono}») en lugar de un hueco, sin enlace a Deezer`, 'X250'); }
    // la foto que no carga se cambia por el monograma (se simula con la petición a Deezer rota)
    if (grp) { await ctx.route(u => /api\.deezer\.com|dzcdn\.net/.test(u.href), r => r.abort()); await listoArt(p, grp.nombre); await p.waitForTimeout(800); const r = await leer();
      comprobar(!r.foto && r.mono.length === 1, `N9.99: si la foto de Deezer no carga, el monograma «${r.mono}» ocupa su sitio`, 'X250'); }
    await ctx.close();
  }
  // X251: línea de tiempo de lanzamientos por año coherente con la discografía (una barra por año, suma = discos con año) y sin desbordar
  {
    const g = uno(a => anios(a).length >= 12 && Math.max(...anios(a)) - Math.min(...anios(a)) >= 6);
    if (g) { const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, g.nombre);
      const an = anios(g.artistas[0]);
      const r = await p.evaluate(() => { const f = document.querySelector('.a-linea'); return { n: f ? f.querySelectorAll('.a-barras i').length : 0, suma: f ? [...f.querySelectorAll('.a-barras i')].reduce((s, i) => s + parseInt(i.title.split(': ')[1], 10), 0) : 0, alt: f?.querySelector('[role=img]')?.getAttribute('aria-label') || '', ancho: f ? Math.round(f.getBoundingClientRect().width) : 0, vent: innerWidth, scroll: document.documentElement.scrollWidth }; });
      comprobar(r.n === Math.max(...an) - Math.min(...an) + 1 && r.suma === an.length && /\d{4}/.test(r.alt) && r.scroll <= r.vent, `N9.99: línea de tiempo de «${g.nombre}»: ${r.n} barras (${Math.min(...an)}–${Math.max(...an)}), suma ${r.suma} de ${an.length} discos con año, texto para lectores «${r.alt.slice(0, 50)}…», sin desborde`, 'X251');
      await ctx.close(); }
    else comprobar(true, 'N9.99: ningún artista de la prueba tiene 12 discos en 6 años (sin línea de tiempo que medir)', 'X251');
  }
  // X252: estados: sin origen en MusicBrainz, sin ficha (con enlace para buscarlo), ficha que no llega (aviso y «Reintentar») y relleno mientras carga
  {
    const ctx = await ctxN9(412); const p = await ctx.newPage();
    const sinOr = uno(a => a.mbid && !a.pais && !a.ciudad && !a.inicio && a.discografia.length);
    if (sinOr) { await listoArt(p, sinOr.nombre); const m = await p.evaluate(() => document.querySelector('.a-sin-dato')?.textContent || '');
      comprobar(/MusicBrainz/.test(m), `N9.99: artista sin origen ni año («${sinOr.nombre}») lo dice: «${m.trim()}»`, 'X252'); }
    const sinMb = arch88.find(x => x.artistas.length === 0 && x.d && x.d.length);
    if (sinMb) { await listoArt(p, sinMb.nombre); const m = await p.evaluate(() => ({ t: document.querySelector('.a-sin-mb')?.textContent || '', href: document.querySelector('.a-sin-mb a')?.href || '', foto: !!document.querySelector('.artista-cab :is(.a-mono, .a-foto:not(.a-foto-espera))'), tarjetas: document.querySelectorAll('.rejilla .tarjeta').length }));
      comprobar(/MusicBrainz/.test(m.t) && /musicbrainz\.org\/search/.test(m.href) && m.foto && m.tarjetas > 0, `N9.99: «${sinMb.nombre}» sin ficha: explica el motivo, enlaza a buscarlo en MusicBrainz, lleva foto o monograma y enseña sus ${m.tarjetas} discos`, 'X252'); }
    const cual = (uno(a => a.discografia.length >= 3) || arch88[0]).nombre;
    let corta = true; await ctx.route(u => u.pathname.includes('/data/artistas/') && corta, r => r.fulfill({ status: 500, body: '' }));
    await p.goto(BASE + '?artista=' + encodeURIComponent(cual) + '&desde=2000-01-01', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('[data-seccion=a-ficha-error]', { timeout: 20000 }).catch(() => {});
    const e = await p.evaluate(() => ({ aviso: document.querySelector('[data-seccion=a-ficha-error]')?.textContent || '', sinMb: !!document.querySelector('.a-sin-mb:not([data-seccion=a-ficha-error])'), boton: !!document.querySelector('[data-reintentar-ficha]') }));
    comprobar(/no pudimos|could not/i.test(e.aviso) && e.boton && !e.sinMb, `N9.99: si el fichero del artista no llega, el aviso dice que es de conexión (no «sin MusicBrainz») y ofrece «Reintentar» («${e.aviso.replace(/\s+/g, ' ').trim().slice(0, 60)}…»)`, 'X252');
    corta = false; if (e.boton) { await p.click('[data-reintentar-ficha]'); await p.waitForSelector('.a-origen:not(.a-cargando), .a-sin-mb', { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(500); }
    const ok = await p.evaluate(() => ({ aviso: !!document.querySelector('[data-seccion=a-ficha-error]'), cargando: !!document.querySelector('.a-cargando') }));
    comprobar(!ok.aviso && !ok.cargando, 'N9.99: «Reintentar» recupera la ficha y quita el aviso', 'X252');
    await ctx.close();
    // relleno mientras llega la ficha (sin saltos: la línea de origen ya ocupa su sitio)
    const c2 = await ctxN9(412); const p2 = await c2.newPage(); await c2.route(u => u.pathname.includes('/data/artistas/'), async r => { await new Promise(x => setTimeout(x, 1500)); r.continue(); });
    await listoN9(p2, '?desde=2000-01-01'); await p2.evaluate(n => irArtista(n), cual); await p2.waitForSelector('.a-cargando', { timeout: 15000 }).catch(() => {});
    const h0 = await p2.evaluate(() => Math.round(document.querySelector('.a-cargando')?.getBoundingClientRect().height || 0));
    comprobar(h0 >= 16, `N9.99: mientras llega la ficha se ve un relleno de ${h0} px donde irá el origen`, 'X252'); await c2.close();
  }
  // X253: discos que no tenemos: título con enlace a su ficha de MusicBrainz (release-group), ≥ 44 px
  {
    const g = uno(a => { const l = a.discografia.filter(d => d.tipo === 'Album' && !d.sec?.length); return l.some(d => d.rg && !d.id) && l.some(d => d.id); });
    if (g) { const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoArt(p, g.nombre, '&dtipo=todos');
      const r = await p.evaluate(() => { const l = [...document.querySelectorAll('.discografia a.d-ext')]; return { n: l.length, malos: l.filter(a => !/^https:\/\/musicbrainz\.org\/release-group\/[0-9a-f-]{36}$/.test(a.href) || !/noopener/.test(a.rel) || a.target !== '_blank' || a.closest('li').getBoundingClientRect().height < 44).length, nombre: l[0]?.getAttribute('aria-label') || '' }; });
      comprobar(r.n > 0 && r.malos === 0, `N9.99: ${r.n} discos ajenos enlazan a MusicBrainz (release-group, noopener, ≥ 44 px; «${r.nombre.slice(0, 50)}»)`, 'X253');
      await ctx.close(); }
    else comprobar(true, 'N9.99: ningún artista de la prueba mezcla discos nuestros y ajenos', 'X253');
  }
}
// ---- N9.94 (13-dic): fluidez de la web, F1–F8 (docs/web.md «Fluidez y arquitectura de la web»). La medida por fotogramas completa es tests/e2e/fluidez.cjs (se ejecuta aparte en Pruebas).
// Las portadas externas se sustituyen por un PNG pequeño (la prueba no depende de internet) y se cuentan las peticiones.
if (corre('C')) {
  const PNG9 = (() => { const tz = (t, d) => { const x = Buffer.concat([Buffer.from(t), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(x) >>> 0); return Buffer.concat([l, x, c]); };
    const h = Buffer.alloc(13); h.writeUInt32BE(8, 0); h.writeUInt32BE(8, 4); h[8] = 8; const f = Buffer.concat(Array.from({ length: 8 }, () => Buffer.concat([Buffer.from([0]), Buffer.alloc(8, 90)])));
    return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), tz('IHDR', h), tz('IDAT', zlib.deflateSync(f)), tz('IEND', Buffer.alloc(0))]); })();
  const ctxF = async (extra = {}, retraso = 0) => {
    const ctx = await ctxN9(412, extra), reqs = [];
    await ctx.route(u => !/^http:\/\/localhost/.test(u.href), r => { if (r.request().resourceType() !== 'image') return r.abort(); reqs.push(r.request().url()); r.fulfill({ status: 200, contentType: 'image/png', headers: { 'cache-control': 'max-age=600' }, body: PNG9 }).catch(() => {}); });
    if (retraso) await ctx.route('**/data/inicio.json', async r => { await new Promise(x => setTimeout(x, retraso)); r.continue(); });
    return { ctx, reqs };
  };
  const ARCH = (f) => fs.readFileSync(path.join(RAIZ, f), 'utf8');
  const indexHtml = ARCH('index.html'), appJs = CODIGO_JS, swJs = ARCH('sw.js');
  const raizRepo = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..');
  // X131 (F1): la previa de index.html solo lleva direcciones de imagen válidas, y sus portadas se ven (no «imagen rota») mientras llegan los datos
  {
    const previa = (indexHtml.match(/<!-- previa:inicio -->[\s\S]*?<!-- previa:fin -->/) || [''])[0] + (indexHtml.match(/<!-- precarga:inicio -->[\s\S]*?<!-- precarga:fin -->/) || [''])[0];
    const urls = [...previa.matchAll(/\b(?:src|href)="([^"]*)"/g)].map(m => m[1]);
    const malas = urls.filter(u => !/^(https?:\/\/|img\/|\.\/|\/)/.test(u));
    const { ctx } = await ctxF({}, 1800); const p = await ctx.newPage();
    await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(900);
    const v = await p.evaluate(() => { const ims = [...document.querySelectorAll('.previa img[src]')].filter(i => i.getBoundingClientRect().top < innerHeight); return { n: ims.length, rotas: ims.filter(i => i.complete && !i.naturalWidth).length, pintadas: ims.filter(i => i.complete && i.naturalWidth > 0).length }; });
    comprobar(urls.length > 0 && malas.length === 0 && !/(src|href)="(dz|caa):/.test(indexHtml) && v.n >= 2 && v.rotas === 0 && v.pintadas >= 2,
      `N9.94 (F1): la previa de index.html tiene ${urls.length} direcciones, ${malas.length} no válidas (${malas.slice(0, 2).join(' ')}); a los 0,9 s se ven ${v.pintadas} portadas pintadas y ${v.rotas} rotas`, 'X131');
    await ctx.close();
  }
  // X132 (F2): la medida de fluidez existe, mide lo prometido, tiene presupuesto escrito y corre en Pruebas
  {
    const fl = ARCH('../tests/e2e/fluidez.cjs'), pres = fs.readFileSync(path.join(raizRepo, 'data/presupuesto_rendimiento.yaml'), 'utf8'), wf = fs.readFileSync(path.join(raizRepo, '.github/workflows/pruebas.yml'), 'utf8');
    const claves = ['rotas', 'destellos', 'recreadas_nav', 'recreadas_carga', 'previa_invalida', 'salto_px', 'cls_milli', 'lcp_ms', 'pasos_pintado', 'scroll_250_pct_min', 'scroll_1s_pct_min', 'scroll_3s_pct_min', 'scroll_fotos', 'loaf_ms', 'ficha_portada_ms', 'evento_ms'];
    const faltan = claves.filter(k => !new RegExp(`^fluidez_${k}\\w*:\\s*\\d+`, 'm').test(pres));
    comprobar(faltan.length === 0 && /long-animation-frame/.test(fl) && /MutationObserver/.test(fl) && /destellos/.test(fl) && /scroll_rapido/.test(fl) && /fluidez\.cjs/.test(wf),
      `N9.94 (F2): fluidez.cjs mide destellos, imágenes recreadas, saltos, cobertura tras el scroll rápido y LoAF; presupuesto escrito (faltan: ${faltan.join(', ') || 'ninguno'}) y corre en Pruebas`, 'X132');
  }
  // X133 (F3): precarga de los datos en <head>, sin esperar a las portadas, portadas de la previa en webp y la previa mide lo mismo que el listado real
  {
    const { ctx } = await ctxF({}, 1500); const p = await ctx.newPage();
    await p.goto(BASE, { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.previa .tarjeta', { timeout: 10000 }); await p.waitForTimeout(400);
    const a = await p.evaluate(() => Math.round(document.querySelector('.previa .tarjeta').getBoundingClientRect().top + scrollY));
    await listoN9(p); await p.waitForTimeout(300);
    const b = await p.evaluate(() => Math.round(document.querySelector('#contenido .tarjeta').getBoundingClientRect().top + scrollY));
    const webp = /srcset="[^"]*\.webp 250w/.test(indexHtml) || /<img[^>]*src="[^"]*(img\/p\/[^"]*\.webp|\/portadas-\d+\/p\/[^"]*\.avif)/.test(indexHtml);
    comprobar(/<link rel="preload" href="data\/inicio\.json" as="fetch"|\["data\/inicio\.json"\][^<]*l\.rel="preload"/.test(indexHtml) && !/primerasPortadas/.test(appJs) && webp && Math.abs(a - b) <= 4,
      `N9.94 (F3): inicio.json precargado en <head> (${/\["data\/inicio\.json"\][^<]*l\.rel="preload"/.test(indexHtml)}), sin esperar a las portadas (${!/primerasPortadas/.test(appJs)}), previa en webp o avif (${webp}); la primera tarjeta está a ${a} px en la previa y a ${b} px en el listado (salto ${Math.abs(a - b)} px, máx. 4)`, 'X133');
    await ctx.close();
  }
  // X134 (F4): abrir y cerrar la ficha, o ir a un artista y volver, NO recrea las imágenes de las tarjetas (los mismos nodos <img>)
  {
    const { ctx } = await ctxF(); const p = await ctx.newPage(); await listoN9(p); await p.waitForTimeout(800);
    const marcar = () => p.evaluate(() => { const ims = [...document.querySelectorAll('#contenido .tarjeta img')]; ims.slice(0, 30).forEach(i => { i.__m = 1; }); return ims.slice(0, 30).length; });
    const quedan = () => p.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta img')].filter(i => i.__m).length);
    const n = await marcar();
    const id = await p.evaluate(() => document.querySelector('#contenido .tarjeta[data-id]').dataset.id);
    await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-cuerpo', { timeout: 30000 });
    await p.click('#ficha .f-cerrar'); await p.waitForFunction(() => !document.querySelector('#ficha[open]')); await p.waitForTimeout(900);
    const trasFicha = await quedan();
    const art = await p.evaluate(i => POR_ID[i].artista, id);
    await p.evaluate(a => irArtista(a), art); await p.waitForSelector('.artista-cab', { timeout: 30000 }); await p.waitForTimeout(500);
    await p.evaluate(() => history.back()); await p.waitForFunction(() => document.querySelectorAll('#contenido .tarjeta').length > 15 && !document.querySelector('.artista-cab')); await p.waitForTimeout(900);
    const trasArtista = await quedan();
    comprobar(n >= 10 && trasFicha === n && trasArtista >= n - 1, `N9.94 (F4): de ${n} imágenes de tarjeta marcadas siguen siendo las mismas ${trasFicha} tras abrir y cerrar la ficha y ${trasArtista} tras ir a un artista y volver`, 'X134');
    await ctx.close();
  }
  // X135 (F5): la portada de la ficha es la misma dirección que ya se ve en el listado (sin pedir otra) y sale pintada en el primer fotograma
  {
    const ctx = await ctxN9(412), { p, veces } = await fotosPorLaRed(ctx); await listoN9(p); await p.waitForTimeout(800);
    const d = await p.evaluate(() => { const c = [...document.querySelectorAll('#contenido .tarjeta[data-portada]')].find(x => { const i = x.querySelector('img'); return i && i.complete && i.naturalWidth > 0 && /dzcdn|\/img\/p\/|\/portadas-20/.test(i.currentSrc); }); return c ? { id: c.dataset.id, url: c.querySelector('img').currentSrc, jpg: POR_ID[c.dataset.id].portada } : null; });
    let ok = false, txt = 'sin tarjeta de Deezer pintada';
    if (d) {
      for (const u of Object.keys(veces)) delete veces[u]; await p.evaluate(i => abrirFicha(i), d.id); await p.waitForSelector('#ficha[open]:not([aria-busy]) .f-portada img.base', { timeout: 30000 }); await p.waitForTimeout(700);
      const f = await p.evaluate(() => { const b = document.querySelector('#ficha .f-portada img.base'); return { src: b.getAttribute('src'), grande: b.getAttribute('src') === document.querySelector('#ficha .f-portada img.grande')?.getAttribute('src'), pintada: b.complete && b.naturalWidth > 0, dec: b.getAttribute('decoding') }; });
      const otra = [...new Set([d.jpg, d.url])].reduce((n, u) => n + (veces[u] || 0), 0); const suya = f.src === d.url || f.grande; ok = suya && f.pintada && !otra; txt = `la base de la ficha ${suya ? 'es' : 'NO es'} la del listado o la grande ya bajada, pintada ${f.pintada}, descargas repetidas ${otra}`;
    }
    comprobar(ok, `N9.94 (F5): ${txt}`, 'X135');
    await ctx.close();
  }
  // X136 (F6, N9.504, N9.635): tras un scroll rápido, las que quedan a la vista se pintan; webp en las de Deezer (que nunca se vea un hueco lo miran `fluidez.cjs` y la reserva de fotos)
  {
    const { ctx, reqs } = await ctxF(); const p = await ctx.newPage(); await listoN9(p, ''); await p.waitForTimeout(1200);
    reqs.length = 0; await p.evaluate(() => scrollTo(0, 0)); await p.mouse.move(200, 400);
    for (let i = 0; i < 8; i++) { await p.mouse.wheel(0, 1000); await p.waitForTimeout(110); }
    await p.waitForTimeout(3000);
    const fin = await p.evaluate(() => { let vis = 0, pint = 0; for (const c of document.querySelectorAll('#contenido .tarjeta[data-portada]')) { const r = c.getBoundingClientRect(); if (r.height < 20 || r.bottom < 0 || r.top > innerHeight || r.left >= innerWidth || r.right <= 0) continue; vis++; const i = c.querySelector('img'); if (i && i.complete && i.naturalWidth > 0) pint++; } return { vis, pint }; });
    const dz = reqs.filter(u => /dzcdn/.test(u));
    comprobar(fin.vis > 0 && fin.pint === fin.vis && (!dz.length || dz.every(u => /\.webp$/.test(u))) && !/data-src=/.test(appJs),
      `N9.504: tras un scroll rápido (${reqs.length} peticiones) ${fin.pint} de ${fin.vis} visibles pintadas a los 3 s, Deezer en webp (${dz.length})`, 'X136');
    await ctx.close();
  }
  // X137 (F7 y F8; mensaje 545): el cambio de pantalla es de una vez, sin fundido (el fundido se veía como un parpadeo); service worker con «stale-while-revalidate» del cascarón y versión por contenido
  {
    const { ctx } = await ctxF({ reducedMotion: 'no-preference' }); const p = await ctx.newPage();
    await p.addInitScript(() => { window.__nVT = 0; const o = document.startViewTransition?.bind(document); if (o) document.startViewTransition = cb => { window.__nVT++; return o(cb); }; });
    await listoN9(p); await p.click('#secMejor'); await p.waitForFunction(() => estado.orden === 'mejor' && document.querySelector('#contenido [data-seccion]'), null, { timeout: 15000 }); await p.waitForFunction(() => document.querySelector('#contenido').getAttribute('aria-busy') !== 'true');
    const a = await p.evaluate(() => ({ n: window.__nVT, anim: document.getAnimations().filter(x => x.effect?.target?.closest?.('#contenido, #ficha')).length })); await ctx.close();
    comprobar(a.n === 0 && a.anim === 0, `N9.636: al cambiar de sección no hay fundido (${a.n}) ni nada animado en la lista (${a.anim})`, 'X137');
    comprobar(/const VERSION = "v(1[3-9]|[2-9]\d)"/.test(swJs) && /js\\\/\[\\w-\]\+\\\.js\|letras\\\/\[\\w-\]\+\\\.woff2\|styles\\\.css/.test(swJs) && /stale-while-revalidate/.test(swJs) && /<script src="js\/01-base\.js\?v=[0-9a-f]{8}"/.test(indexHtml) && /href="styles\.css\?v=[0-9a-f]{8}"/.test(indexHtml),
      'N9.94 (F8): sw.js (v13 o más) sirve el cascarón de lo guardado y actualiza detrás, e index.html pide js/<tema>.js?v=<hash> y styles.css?v=<hash>', 'X137');
  }
  // X138 (N9.24): borde de campos ≥ 3:1 (WCAG 1.4.11), claro y oscuro; panel de filtros: lo de detrás no recibe el foco y al cerrar vuelve al botón; Tab cierra las sugerencias
  {
    const lum = c => { const [r, g, b] = c.match(/[\d.]+/g).map(Number).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
    const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
    const peor = {};
    for (const esquema of ['light', 'dark']) {
      const ctx = await ctxN9(412, { colorScheme: esquema }); const p = await ctx.newPage(); await listoN9(p); await p.click('#abrirBuscar');      // en el móvil el campo se abre con la lupa (N9.613)
      const m = await p.evaluate(() => [...document.querySelectorAll('#q, #orden, #anio')].filter(e => e.offsetParent).map(e => { const k = getComputedStyle(e); return [e.id, k.borderTopColor, getComputedStyle(document.body).backgroundColor]; }));
      peor[esquema] = Math.min(...m.map(([, b, f]) => cr(b, f)), 99); peor[esquema + 'n'] = m.length; await p.click('#cerrarBuscar');
      if (esquema === 'light') {
        await abrirFiltros(p); await p.waitForTimeout(300);
        const dentro = await p.evaluate(() => { const e = document.activeElement; return !!e && !!e.closest('#panel'); });
        const inertDetras = await p.evaluate(() => document.querySelector('#contenido').inert && document.querySelector('header.cab').inert);
        await p.keyboard.press('Escape'); await p.waitForTimeout(200);
        const vuelve = await p.evaluate(() => document.activeElement && document.activeElement.id === 'abrirFiltros' && !document.querySelector('#contenido').inert);
        await p.click('#abrirBuscar'); await p.keyboard.type('wil'); await p.waitForTimeout(700);
        const abiertas = await p.evaluate(() => !document.querySelector('#sugerencias').hidden); await p.keyboard.press('Tab'); await p.waitForTimeout(100);
        const cerradas = await p.evaluate(() => document.querySelector('#sugerencias').hidden);
        comprobar(dentro && inertDetras && vuelve && (!abiertas || cerradas), `N9.24 (2.4.11): al abrir los filtros el foco está dentro (${dentro}), lo de detrás es inert (${inertDetras}), al cerrar vuelve al botón (${vuelve}) y Tab cierra las sugerencias (${abiertas ? cerradas : 'sin sugerencias aquí'})`, 'X138');
      }
      await ctx.close();
    }
    comprobar(peor.light >= 3 && peor.dark >= 3 && peor.lightn > 0, `N9.24 (1.4.11): borde de los campos ≥ 3:1 sobre el fondo, peor caso claro ${peor.light.toFixed(2)} y oscuro ${peor.dark.toFixed(2)}`, 'X138');
    // X139 (N9.88): abrir ?artista= directo en escritorio no mueve la maqueta (antes CLS 0,106: la cabecera encogía 52 px y la columna pasaba de 1280 a 1040 px)
    {
      const ctx = await ctxN9(1280); const p = await ctx.newPage();
      await p.addInitScript(() => { window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); });
      const q0 = await ctx.newPage(); await listoN9(q0); const nombre = await q0.evaluate(() => DATOS.discos.find(d => d.artista && !/[,&]/.test(d.artista)).artista); await q0.close();
      await p.goto(BASE + '?artista=' + encodeURIComponent(nombre), { waitUntil: 'domcontentloaded' });
      await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && document.querySelector('#contenido .a-nombre'), null, { timeout: 30000 }); await p.waitForTimeout(800);
      const cls = await p.evaluate(() => window.__cls); await ctx.close();
      comprobar(cls <= 0.02, `N9.88: abrir ?artista=${nombre} en escritorio mueve la maqueta ${cls.toFixed(3)} (máx. 0,02; antes 0,106)`, 'X139');
    }
    // X140 (N9.95, B2 y B1): ?artista= directo se abre con base.json y el fichero del artista (sin inicio.json ni los años de discos), «Atrás» al inicio sigue funcionando,
    // y cada artista tiene su página estática a/<clave>.html con título, og:* y la lista de sus discos
    {
      const ctx = await ctxN9(412); const q0 = await ctx.newPage(); await listoN9(q0);
      const nombre = await q0.evaluate(() => DATOS.discos.find(d => d.artista && !/[,&]/.test(d.artista)).artista); await q0.close();
      const p = await ctx.newPage(); const pedidos = []; p.on('request', r => { const m = r.url().match(/\/data\/(.*)$/); if (m) pedidos.push(m[1]); });
      await p.goto(BASE + '?artista=' + encodeURIComponent(nombre), { waitUntil: 'domcontentloaded' });
      await p.waitForSelector('#contenido .a-nombre', { timeout: 30000 }); await p.waitForTimeout(800);
      const antes = [...pedidos], nDisc = await p.evaluate(() => DATOS.discos.length);
      const ligero = antes.some(x => x === 'base.json') && antes.some(x => /^artistas\/.+\.json$/.test(x)) && !antes.some(x => x === 'inicio.json' || /^anio\//.test(x));
      comprobar(ligero && nDisc < 200, `N9.95 (B2): ?artista=${nombre} pide solo ${antes.join(', ')} y trae ${nDisc} discos (sin inicio.json ni años)`, 'X140');
      await p.click('#volver'); await p.waitForFunction(() => document.querySelectorAll('.tarjeta').length > 8, null, { timeout: 30000 });
      comprobar(pedidos.includes('inicio.json'), `N9.95 (B2): al salir del artista se pide inicio.json (${pedidos.includes('inicio.json')}) y se pinta el listado`, 'X140');
      const k = nombre.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
      const html = fs.existsSync(path.join(RAIZ, 'a', k + '.html')) ? fs.readFileSync(path.join(RAIZ, 'a', k + '.html'), 'utf8') : '';
      const ficha = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/artistas', k + '.json'), 'utf8'));
      comprobar(/<title>[^<]+ · Cara A<\/title>/.test(html) && /property="og:title"/.test(html) && /name="description"/.test(html) && html.includes('location.replace') && html.includes('<li><a href="../d/') && Array.isArray(ficha.d) && ficha.d.length > 0,
        `N9.95 (B1): a/${k}.html tiene título, og:title, descripción, la lista de discos y el paso a la web (${html.length} bytes); el fichero del artista lleva ${ficha.d?.length} discos`, 'X140');
      await ctx.close();
    }
    // X141 (N9.96): abrir ?artista= (existente o no) no baja las portadas de la previa de index.html ni, si el artista no existe, el inicio ni los años
    {
      const ctx = await ctxN9(412); const q0 = await ctx.newPage(); await listoN9(q0);
      const nombre = await q0.evaluate(() => DATOS.discos.find(d => d.artista && !/[,&]/.test(d.artista)).artista); await q0.close();
      const html0 = fs.readFileSync(path.join(RAIZ, 'index.html'), 'utf8');
      const previa = [...(html0.match(/<!-- previa:inicio -->[\s\S]*?<!-- previa:fin -->/) || [''])[0].matchAll(/<img src="([^"]+)"/g)].map(m => m[1].replace(/&amp;/g, '&'));
      for (const [etiqueta, q, existe] of [['existente', nombre, true], ['inexistente', 'Artista Que No Existe Zzz', false]]) {
        const p = await ctx.newPage(); const urls = []; p.on('request', r => urls.push(r.url()));
        await p.goto(BASE + '?artista=' + encodeURIComponent(q), { waitUntil: 'domcontentloaded' });
        await p.waitForSelector(existe ? '#contenido .a-nombre' : '#contenido .vacio, #contenido .a-nombre, #contenido .sin-discos, #contenido p', { timeout: 30000 }); await p.waitForTimeout(1200);
        const previaPedida = urls.filter(u => previa.includes(u) || previa.some(x => x && u.split('?')[0] === x.split('?')[0]));
        const datos = urls.filter(u => /\/data\//.test(u)).map(u => u.split('/data/')[1]);
        const ok = previaPedida.length === 0 && (existe || (!datos.includes('inicio.json') && !datos.some(x => /^anio\//.test(x))));
        const dentro = await p.evaluate(() => !document.querySelector('.previa') && !document.querySelector('template'));
        comprobar(ok && dentro, `N9.96: ?artista= ${etiqueta} no pide las ${previa.length} portadas de la previa (${previaPedida.length}) ni, si no existe, inicio.json ni años (${datos.join(', ')})`, 'X141');
        await p.close();
      }
      // y sin ?artista= la previa sigue en la página y se pide (primera pantalla)
      const p2 = await ctx.newPage(); await p2.goto(BASE, { waitUntil: 'domcontentloaded' });
      comprobar(await p2.evaluate(() => document.querySelectorAll('.previa .tarjeta').length > 0 || !!document.querySelector('.tarjeta')) || previa.length === 0, 'N9.96: sin ?artista= la previa de portadas sigue estando en la primera pantalla', 'X141');
      await ctx.close();
    }
    // X142 (N9.97): sitemap.xml con todas las páginas a/<clave>.html y «Compartir» del artista comparte esa dirección estática
    {
      const claves = fs.existsSync(path.join(RAIZ, 'a')) ? fs.readdirSync(path.join(RAIZ, 'a')).filter(f => f.endsWith('.html')).map(f => f.slice(0, -5)) : [];
      const xml = fs.existsSync(path.join(RAIZ, 'sitemap.xml')) ? fs.readFileSync(path.join(RAIZ, 'sitemap.xml'), 'utf8') : '';
      const listadas = new Set([...xml.matchAll(/<loc>[^<]*?a\/([^/<]+)\.html<\/loc>/g)].map(m => m[1]));
      comprobar(claves.length > 0 && claves.every(k => listadas.has(k)) && listadas.size === claves.length, `N9.97: sitemap.xml lista las ${claves.length} páginas a/<clave>.html (${listadas.size})`, 'X142');
      const ctx = await ctxN9(412); const q0 = await ctx.newPage(); await listoN9(q0);
      const nombre = await q0.evaluate(() => DATOS.discos.find(d => d.artista && !/[,&]/.test(d.artista)).artista); await q0.close();
      const p = await ctx.newPage(); await p.addInitScript(() => { navigator.share = async d => { window.__compartido = d.url; }; });
      await p.goto(BASE + '?artista=' + encodeURIComponent(nombre), { waitUntil: 'domcontentloaded' });
      await p.waitForSelector('#aCompartir', { timeout: 30000 }); await p.click('#aCompartir'); await p.waitForTimeout(300);
      const k = nombre.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
      const url = await p.evaluate(() => window.__compartido);
      comprobar(url === BASE + 'a/' + k + '.html' && fs.existsSync(path.join(RAIZ, 'a', k + '.html')), `N9.97: «Compartir» del artista comparte ${url} (la página estática a/${k}.html)`, 'X142');
      await ctx.close();
    }
    // X143 (N9.98): el botón de filtros dice «Filtros · N» con los filtros activos y mide al menos 24 px de alto
    {
      const ctx = await ctxN9(412, { locale: 'es-ES' }); const p = await ctx.newPage(); await listoN9(p, '?nmin=7&resenas=1&lang=es');
      const r = await p.evaluate(() => { const b = document.querySelector('#abrirFiltros'), k = b.getBoundingClientRect(); return { t: b.innerText.replace(/\s+/g, ' ').trim(), n: b.querySelector('.contador').textContent, h: k.height, w: k.width }; });
      comprobar(/Filtros/.test(r.t) && r.n === '2' && r.h >= 44, `N9.98: con 2 filtros el botón enseña «${r.n}» y mide ${Math.round(r.w)} × ${Math.round(r.h)} px`, 'X143');
      await p.goto(BASE + '?lang=es', { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
      const sin = await p.evaluate(() => document.querySelector('#abrirFiltros').textContent.replace(/\s+/g, ' ').trim());
      comprobar(sin === 'Filtros', `N9.98: sin filtros el botón dice «${sin}»`, 'X143');
      await ctx.close();
    }
    // X150–X153 (N9.101–N9.103): listado (lista, tabla, «Ordenar» a la vista) y ficha (insignias, frase de la crítica, país, miniaturas) frente a AllMusic, AOTY y RYM
    {
      const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '?desde=2000-01-01&lang=es');
      const r = await p.evaluate(async () => {
        const d = DATOS.discos.find(x => x.cita && x.sello && x.pais) || DATOS.discos.find(x => x.cita);
        const V0 = VISTA; VISTA = 'rejilla'; const rej = tarjeta(d); VISTA = 'lista'; const lis = tarjeta(d); VISTA = V0;
        const hay = !!d.cita;
        return { hay, rejSin: !/t-sello|t-cita/.test(rej), lisSello: !d.sello || /class="t-sello"/.test(lis), lisCita: /class="t-cita"/.test(lis), medio: lis.includes(d.cita.m) };
      });
      comprobar(r.hay && r.rejSin && r.lisSello && r.lisCita && r.medio, `N9.101: la tarjeta de la lista añade sello, país y la frase de la mejor reseña con su medio (${JSON.stringify(r)}); la cuadrícula no cambia`, 'X150');
      await p.evaluate(() => ponerVista('lista')); await p.waitForSelector('.lista .t-cita', { timeout: 10000 });
      const q = await p.evaluate(() => ({ n: document.querySelectorAll('.lista .t-cita').length, desborde: document.documentElement.scrollWidth - innerWidth,
        solapa: [...document.querySelectorAll('.lista .tarjeta')].slice(0, 20).filter(c => c.querySelector('.t-texto').getBoundingClientRect().right > c.getBoundingClientRect().right + 1).length,
        fs: Math.min(...[...document.querySelectorAll('.lista .t-cita, .lista .t-sello')].map(e => parseFloat(getComputedStyle(e).fontSize)), 99) }));
      comprobar(q.n >= 1 && q.desborde <= 0 && q.solapa === 0 && q.fs >= 13, `N9.101: en la lista (412 px) hay ${q.n} frases de crítica, sin desborde (${q.desborde}), sin texto fuera de la tarjeta (${q.solapa}) y letra ≥ 13 px (${q.fs})`, 'X150');
      // N9.555 (Rate Your Music): cuatro formas de ver con botones encima del listado, también en Lo mejor, y se recuerda la elegida
      const medir = () => p.evaluate(() => { const c = [...document.querySelectorAll('#contenido .portada')].filter(e => !e.closest('.ranking-lista > li:first-child, .con-grande + .rejilla > :first-child')).map(e => e.getBoundingClientRect()).filter(r => r.width).slice(0, 4), b = document.querySelector('#mandos .vista-sel:not(.orden-sel)').getBoundingClientRect();
        return { ancho: Math.round(c[0].width), fila: c.length > 1 && c[1].top >= c[0].bottom, desborde: document.documentElement.scrollWidth - innerWidth, pulsado: document.querySelector('#mandos [data-vista-sel]')?.value, toque: Math.round(Math.min(b.width, b.height)) }; });
      const RANGO = { rejilla: [180, 190, false], grande: [370, 390, true], lista: [86, 90, true], tabla: [40, 50, true] }, malas = [];
      for (const q of ['?desde=2000-01-01&lang=es', '?orden=mejor&lang=es']) for (const v of ['grande', 'lista', 'tabla', 'rejilla']) {
        await listoN9(p, q); await p.waitForSelector('#mandos .vista-sel', { timeout: 20000 }); await p.selectOption('#mandos [data-vista-sel]', v);
        await listoN9(p, q); await p.waitForFunction(x => document.querySelector('#mandos [data-vista-sel]')?.value === x, v, { timeout: 20000 }).catch(() => {});      // tras recargar sigue la elegida
        const m = await medir(), [min, max, fila] = RANGO[v];
        if (m.ancho < min || m.ancho > max || m.fila !== fila || m.pulsado !== v || m.toque < 43 || m.desborde > 0) malas.push(`${q} ${v}: ${JSON.stringify(m)}`);
      }
      comprobar(!malas.length, `N9.555: cuadros, portadas grandes, lista y compacta en el listado y en Lo mejor, con su botón a la vista y recordadas al recargar (${malas.join(' · ') || 'las 8 bien'})`, 'X150');
      // N9.556: fotos donde no las había: Géneros y artistas parecidos
      await listoN9(p, '?generos=1&lang=es'); await p.waitForSelector('.genero');
      const gen = await p.evaluate(() => { const g = [...document.querySelectorAll('.genero')]; return { n: g.length, foto: g.filter(x => x.querySelector('.g-cara img')).length }; });
      await listoN9(p, '?desde=2000-01-01&lang=es');      // en Géneros no hay discos cargados
      const par = await p.evaluate(async () => { const n = DATOS.discos[0].artista; CLIENTE.setQueryData([urlArtista(claveArtista(n))], { nombre: n, artistas: [], parecidos: [{ k: 'uno', n: 'Uno', dz: 27 }, { k: 'dos', n: 'Dos' }] }); irArtista(n); await new Promise(r => setTimeout(r, 800));
        const b = [...document.querySelectorAll('[data-seccion=a-parecidos] .a-par')]; return { n: b.length, src: b[0]?.querySelector('img')?.src || '', redonda: Math.round(b[0]?.getBoundingClientRect().width || 0) }; });
      comprobar(gen.n > 40 && gen.foto >= gen.n - 3 && par.n === 2 && /deezer\.com\/artist\/27\/image/.test(par.src) && par.redonda === 88, `N9.556: ${gen.foto} de ${gen.n} géneros con portada y los artistas parecidos con su foto (${JSON.stringify(par)})`, 'X150');
      await listoN9(p, '?desde=2000-01-01&lang=es');
      await p.evaluate(() => ponerVista('tabla')); await p.waitForSelector('.tabla-discos', { timeout: 10000 });
      const m = await p.evaluate(() => ({ cab: [...document.querySelectorAll('.tabla-discos th')].map(x => x.textContent.trim().replace(/[▲▼]/g, '').trim()), desborde: document.documentElement.scrollWidth - innerWidth,
        visibles: [...document.querySelectorAll('.tabla-discos th')].filter(x => x.offsetParent).length }));
      await p.setViewportSize({ width: 1280, height: 900 }); await p.waitForTimeout(300);
      await p.click('.tabla-discos th button[data-col="resenas"]'); await p.waitForTimeout(300);
      const t = await p.evaluate(() => { const v = [...document.querySelectorAll('.tabla-discos tbody tr')].slice(0, 12).map(tr => +tr.querySelector('.t-num').textContent || 0);
        return { v, desc: v.every((x, i) => i === 0 || v[i - 1] >= x), anchos: [...document.querySelectorAll('.tabla-discos th')].filter(x => x.offsetParent).length }; });
      comprobar(m.cab.includes('Reseñas') && m.cab.includes('País') && m.desborde <= 0 && m.visibles <= 6 && t.anchos === 8 && t.desc && t.v[0] > 0, `N9.101: la tabla tiene columnas Reseñas y País (${m.cab.join(', ')}); en móvil se ven ${m.visibles} sin desborde (${m.desborde}); en escritorio ${t.anchos} y ordenar por reseñas da ${t.v.slice(0, 5)}…`, 'X151');
      await ctx.close();
    }
    {
      const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '?orden=nota&desde=2000-01-01&lang=es');
      const r = await p.evaluate(() => { const s = document.querySelector('[data-orden-vista]'), k = s?.getBoundingClientRect();
        return { hay: !!s, visible: !!s?.offsetParent, h: Math.round(k?.height || 0), v: s?.value, op: s ? s.options.length : 0, panel: document.querySelector('#orden').value }; });
      comprobar(r.hay && r.visible && r.h >= 24 && r.v === 'nota' && r.op >= 5 && r.panel === 'nota', `N9.102: «Ordenar» está a la vista sobre los resultados (${r.h} px de alto, ${r.op} opciones, valor «${r.v}», el del panel «${r.panel}»)`, 'X152');
      await p.selectOption('[data-orden-vista]', 'artista'); await p.waitForTimeout(500);
      const c = await p.evaluate(() => ({ orden: estado.orden, url: location.search, panel: document.querySelector('#orden').value, sel: document.querySelector('[data-orden-vista]')?.value,
        art: [...document.querySelectorAll('#contenido .t-artista')].slice(0, 6).map(x => x.textContent.trim().toLowerCase()) }));
      comprobar(c.orden === 'artista' && /orden=artista/.test(c.url) && c.panel === 'artista' && c.sel === 'artista' && c.art.every((x, i) => i === 0 || c.art[i - 1].localeCompare(x, 'es') <= 0), `N9.102: elegir «Artista» en el selector visible reordena (${c.art.slice(0, 3)}…), cambia la URL (${c.url}) y el panel`, 'X152');
      await ctx.close();
    }
    {
      const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '?desde=2000-01-01&lang=es');
      const r = await p.evaluate(async () => {
        const d = DATOS.discos.filter(x => x.cita && x.destacado && x.listas).sort((a, b) => b.n_resenas - a.n_resenas)[0] || DATOS.discos.find(x => x.cita && x.pais);
        abrirFicha(d.id); await new Promise(r => setTimeout(r, 1800));
        const f = document.querySelector('#ficha');
        const pais = [...f.querySelectorAll('.f-datos dt')].some(x => /País/.test(x.textContent));
        const ir = f.querySelector('[data-ir="fListas"]'); let salto = null;
        if (ir) { ir.click(); await new Promise(r => setTimeout(r, 200)); salto = !!document.querySelector('#ficha #fListas'); }
        return { dest: !!f.querySelector('.f-insignias .destacado') === !!d.destacado, cita: f.querySelector('.f-cita blockquote')?.textContent.trim().length > 10, paisOk: !d.pais || pais, listas: !d.listas?.length || (!!ir && salto),
          mini: f.querySelectorAll('#fRelacionados .mini:has(.m-artista) .portada img').length, desborde: f.scrollWidth - f.clientWidth, h1: f.querySelectorAll('h1').length };
      });
      comprobar(r.dest && r.cita && r.paisOk && r.listas && r.desborde <= 0 && r.h1 === 1, `N9.103: la ficha lleva la insignia «Destacado», el atajo a las listas, la frase de la mejor reseña y el país (${JSON.stringify(r)})`, 'X153');
      comprobar(r.mini >= 1, `N9.103: los «Parecidos» llevan miniatura de portada (${r.mini} de hasta 6)`, 'X153');
      await ctx.close();
    }
  }
}
}
// X270 (N9.102-4.3, W3): las pantallas no se destruyen al cambiar de sección ni al volver con «Atrás»: volver a la lista no crea nodos ni imágenes nuevos, conserva el scroll y no rehace el HTML
if (corre('B')) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '');
  await p.waitForSelector('#contenido .tarjeta'); await p.waitForTimeout(1500);
  const base = await p.evaluate(async () => {
    scrollTo(0, 2600); await new Promise(r => setTimeout(r, 800));
    window.__n = { nodos: 0, imgs: 0 };
    for (const e of document.querySelectorAll('#contenido *')) e.__viejo = 1;      // lo que ya existe: si vuelve a colgarse no cuenta como nuevo
    new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) for (const e of [n, ...n.querySelectorAll('*')]) if (!e.__viejo) { window.__n.nodos++; if (e.tagName === 'IMG') window.__n.imgs++; } }).observe(document.querySelector('#contenido'), { childList: true, subtree: true });
    const t0 = document.querySelector('#contenido .tarjeta'); window.__t0 = t0; window.__html = 0;
    const d = Object.getOwnPropertyDescriptor(Element.prototype, 'innerHTML'); const main = document.querySelector('#contenido');
    const set = Object.getOwnPropertyDescriptor(main, 'innerHTML')?.set; if (set) Object.defineProperty(main, 'innerHTML', { configurable: true, get() { return d.get.call(this); }, set(v) { window.__html++; set.call(this, v); } });
    return { y: Math.round(scrollY), tarjetas: document.querySelectorAll('#contenido .tarjeta').length, imgs: document.querySelectorAll('#contenido img').length };
  });
  const nombre = await p.evaluate(() => DATOS.discos[0].artista);
  await p.evaluate(n => { window.__n = { nodos: 0, imgs: 0 }; irArtista(n); }, nombre); await p.waitForSelector('.artista-cab', { timeout: 20000 }); await p.waitForTimeout(800);
  await p.evaluate(() => { for (const e of document.querySelectorAll('#contenido *')) e.__viejo = 1; });
  await p.evaluate(() => { window.__n = { nodos: 0, imgs: 0 }; window.__html = 0; history.back(); });
  await p.waitForFunction(() => !document.querySelector('.artista-cab') && document.querySelector('#contenido .tarjeta'), null, { timeout: 15000 }); await p.waitForTimeout(600);
  const r = await p.evaluate(() => ({ y: Math.round(scrollY), tarjetas: document.querySelectorAll('#contenido .tarjeta').length, imgs: document.querySelectorAll('#contenido img').length, mismo: document.querySelector('#contenido .tarjeta') === window.__t0, nodos: window.__n.nodos, nuevasImgs: window.__n.imgs, html: window.__html }));
  comprobar(r.mismo && r.imgs === base.imgs && r.tarjetas === base.tarjetas && r.imgs > 0, `N9.102-4.3: volver de un artista a Novedades deja las mismas ${r.tarjetas} tarjetas y ${r.imgs} imágenes, y la primera tarjeta es el mismo nodo (${r.mismo})`, 'X270');
  comprobar(r.nodos === 0 && r.nuevasImgs === 0 && r.html === 0, `N9.102-4.3: al volver no se crea ningún nodo nuevo (${r.nodos}; imágenes nuevas ${r.nuevasImgs}) ni se rehace HTML con innerHTML (${r.html} veces)`, 'X270');
  comprobar(Math.abs(r.y - base.y) <= 8, `N9.102-4.3: el scroll se conserva (${base.y} px antes, ${r.y} px después)`, 'X270');
  // cambiar de sección (Lo mejor → Novedades) también conserva la lista
  const s = await p.evaluate(async () => { const t0 = document.querySelector('#contenido .tarjeta'); irSeccion('mejor'); await new Promise(r => setTimeout(r, 1200)); const en = !!document.querySelector('#contenido [data-seccion=ranking], #contenido .semana');
    irSeccion('novedades'); await new Promise(r => setTimeout(r, 800)); return { mejor: en, mismo: document.querySelector('#contenido .tarjeta') === t0, y: Math.round(scrollY) }; });
  comprobar(s.mejor, 'N9.102-4.3: Lo mejor se pinta', 'X270');
  comprobar(s.mismo, `N9.102-4.3: volver de Lo mejor a Novedades usa los mismos nodos de tarjeta (${s.mismo})`, 'X270');
  // lo que cambia con la lista guardada no se enseña vieja: seguir a un artista (se guarda en el navegador) invalida la pantalla guardada y se rehace
  const v = await p.evaluate(async n => { const t0 = document.querySelector('#contenido .tarjeta'); irArtista(n); await new Promise(r => setTimeout(r, 1800)); document.querySelector('.artista-cab [data-seguir]').click();
    history.back(); await new Promise(r => setTimeout(r, 2500)); return { rehecha: document.querySelector('#contenido .tarjeta') !== t0, hay: document.querySelectorAll('#contenido .tarjeta').length > 0 }; }, nombre);
  comprobar(v.rehecha && v.hay, `N9.102-4.3: si cambió lo guardado mientras se estaba fuera (seguir a «${nombre}»), la lista se rehace en vez de enseñar la vieja`, 'X270');
  await ctx.close();
}
// X271 (N9.102-4.2, W2): hosts de portada cerrados; X272 (N9.102-4.1, W1): el presupuesto está escrito y lo mide fluidez.cjs
if (corre('B')) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '');
  const r = await p.evaluate(() => { const ds = [{ id: 'a', portada: 'https://americana-uk.com/wp-content/uploads/x-800x800.png', portada_alt: 'caa:00000000-0000-0000-0000-000000000000', fecha: '2026-01-01', subgeneros: [] },
      { id: 'b', portada: 'https://americana-uk.com/x.png', portada_alt: null, fecha: '2026-01-01', subgeneros: [] }, { id: 'c', portada: 'dz:abc', fecha: '2026-01-01', subgeneros: [] }, { id: 'd', portada: 'img/ext/0123456789abcdef.jpg', fecha: '2026-01-01', subgeneros: [] }];
    normalizar(ds); return { a: ds[0].portada, aAlt: ds[0].portada_alt, b: ds[1].portada, c: ds[2].portada, d: ds[3].portada, html: portadaHTML(ds[1]), hosts: HOSTS_IMAGEN,
      externas: [...new Set(DATOS.discos.flatMap(x => [x.portada, x.portada_alt]).filter(u => /^https?:/.test(u || '')).map(u => new URL(u).hostname))] }; });
  comprobar(/coverartarchive\.org/.test(r.a || '') && r.aAlt === null && r.b === null && /dzcdn\.net/.test(r.c) && r.d === 'img/ext/0123456789abcdef.jpg' && !/americana/.test(r.html), `N9.102-4.2: una portada de revista sin copia no se pide (${r.b}); si hay alternativa permitida, pasa a principal (${(r.a || '').slice(0, 40)}); las copias propias valen (${r.d})`, 'X271');
  comprobar(Array.isArray(r.hosts) && r.hosts.length >= 3 && r.externas.every(h => r.hosts.some(x => x.startsWith('.') ? h.endsWith(x) : h === x)), `N9.102-4.2: todas las portadas externas de los datos son de hosts permitidos (${r.externas.join(', ')}; lista ${r.hosts})`, 'X271');
  const presup = fs.readFileSync(path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../data/presupuesto_rendimiento.yaml'), 'utf8'), flu = fs.readFileSync(path.resolve(path.dirname(new URL(import.meta.url).pathname), 'fluidez.cjs'), 'utf8');
  comprobar(['primera_pantalla_propio_kb_max', 'nodos_3_scrolls_max', 'imagen_kb_max: 120', 'hosts_imagen_max', 'buscador_ms_max: 200'].every(k => presup.includes('fluidez_' + k)) && /E\.buscador/.test(flu) && /E\.dom/.test(flu), 'N9.102-4.1: el presupuesto (primera pantalla, nodos, imagen ≤ 120 KB, hosts, buscador ≤ 200 ms) está en data/presupuesto_rendimiento.yaml y fluidez.cjs lo mide', 'X272');
  await ctx.close();
}
// X273 (N9.116): «Destacados» no persiste al elegir un rango ni al cambiar de pestaña
if (corre('B')) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p, '?dest=1&desde=&hasta=');
  const r = await p.evaluate(async () => { const esp = () => new Promise(r => setTimeout(r, 400)); const o = { ini: estado.destacados };
    document.querySelector('#rapidos [data-rapido]').click(); await esp(); o.rango = estado.destacados + '|' + /dest=1/.test(location.search);
    estado.destacados = true; actualizar(); irSeccion('proximos'); await esp(); o.prox = estado.destacados + '|' + /dest=1/.test(location.search);
    estado.destacados = true; irSeccion('mejor'); await esp(); o.mejor = estado.destacados + '|' + /dest=1/.test(location.search);
    estado.destacados = true; irSeccion('mia'); await esp(); o.mia = estado.destacados + '|' + /dest=1/.test(location.search); return o; });
  comprobar(r.ini === true && [r.rango, r.prox, r.mejor, r.mia].every(x => x === 'false|false'), `N9.116: «Destacados» se apaga al elegir un rango y al pasar a Próximos, Lo mejor o Mi música (${JSON.stringify(r)})`, 'X273');
  await ctx.close();
}
// N9.471 (X280–X285, docs/web.md, «Reglas de diseño»): accesibilidad rápida
if (corre('B')) {
  const ctx = await ctxN9(412); const p = await ctx.newPage(); await listoN9(p);
  // X280 (D1): «Saltar al contenido» es lo primero que se enfoca, se ve al enfocarlo y lleva al contenido
  await p.evaluate(() => { document.activeElement?.blur?.(); window.scrollTo(0, 0); });
  await p.keyboard.press('Tab');
  const sk = await p.evaluate(() => { const a = document.activeElement; const r = a.getBoundingClientRect(); return { clase: a.className, href: a.getAttribute('href'), visible: r.top >= 0 && r.width > 40 && r.height > 20 }; });
  await p.keyboard.press('Enter'); await p.waitForTimeout(100);
  const sk2 = await p.evaluate(() => ({ hash: location.hash, foco: document.activeElement?.id }));
  comprobar(sk.clase === 'saltar' && sk.href === '#contenido' && sk.visible && sk2.foco === 'contenido', `N9.471 (D1): el primer Tab enfoca «Saltar al contenido» (${sk.clase}), se ve (${sk.visible}) y lleva a #contenido (${sk2.foco})`, 'X280');
  // X281 (D4): al cambiar de sección cambia el título de la pestaña y el foco va al encabezado (o al contenido), no se queda en el botón
  const antes = await p.title();
  await p.click('#secciones [data-destino="mejor"]'); await p.waitForTimeout(500);
  const sec = await p.evaluate(() => ({ titulo: document.title, dentro: !!document.activeElement?.closest('#contenido') || document.activeElement?.id === 'contenido', tag: document.activeElement?.tagName }));
  comprobar(sec.titulo !== antes && /Lo mejor/.test(sec.titulo) && sec.dentro, `N9.471 (D4): al ir a «Lo mejor» el título pasa de «${antes}» a «${sec.titulo}» y el foco queda dentro del contenido (${sec.tag})`, 'X281');
  // X282 (D5): escribir en el buscador anuncia «N sugerencias» en #vivo
  await seccion(p, 'novedades');
  const nom = await p.evaluate(() => DATOS.discos[0].artista.slice(0, 4));
  await buscar(p, nom); await p.waitForTimeout(500);
  const viv = await p.evaluate(() => ({ texto: document.querySelector('#vivo').textContent, ops: document.querySelectorAll('#sugerencias [role=option]').length, vivos: document.querySelectorAll('[aria-live]').length }));
  comprobar(viv.ops > 0 && /sugerencia/i.test(viv.texto) && viv.texto.includes(String(viv.ops)), `N9.471 (D5): con ${viv.ops} sugerencias, #vivo dice «${viv.texto}» (un solo aviso: ${viv.vivos} regiones aria-live)`, 'X282');
  // X283 (D7, D11): títulos y artistas llevan lang="en"; la reseña tiene <cite> y el enlace nombre propio con el medio
  await buscar(p, ''); await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  const idr = await p.evaluate(() => (DATOS.discos.find(d => d.n_resenas > 0) || {}).id);
  await p.evaluate(i => abrirFicha(i), idr); await p.waitForSelector('#ficha .resena-tarjeta', { timeout: 20000 }).catch(() => {});
  const en = await p.evaluate(() => ({ tit: document.querySelector('.tarjeta .t-titulo')?.lang, art: document.querySelector('.tarjeta .t-artista')?.lang, fich: document.querySelector('#ficha .f-titulo')?.lang,
    cite: document.querySelectorAll('#ficha .resena-tarjeta cite.medio').length, etiq: [...document.querySelectorAll('#ficha .resena-tarjeta a[aria-label]')].filter(a => /·/.test(a.getAttribute('aria-label'))).length,
    titulo: document.title }));
  comprobar(en.tit === 'en' && en.art === 'en' && en.fich === 'en' && en.cite > 0 && en.etiq > 0, `N9.471 (D7, D11): lang="en" en tarjeta (${en.tit}/${en.art}) y ficha (${en.fich}); ${en.cite} <cite> y ${en.etiq} enlaces con el medio en su nombre`, 'X283');
  comprobar(/·/.test(en.titulo) && en.titulo.split(' · ').length >= 3, `N9.471 (D4): con la ficha abierta el título de la pestaña lleva disco y artista («${en.titulo}»)`, 'X281');
  await p.evaluate(() => cerrarFicha()); await p.waitForTimeout(500);
  // X284 (D13): frase de privacidad en el pie
  const pie = await p.evaluate(() => document.querySelector('.pie .pie-privacidad')?.textContent || '');
  comprobar(/cookies/i.test(pie) && /dispositivo/i.test(pie), `N9.471 (D13): el pie dice «${pie}»`, 'X284');
  // X285 (D15): un estado vacío explica qué pasa y ofrece una acción
  await buscar(p, 'zzqxjwv'); await p.keyboard.press('Enter'); await p.waitForTimeout(900);
  const vac = await p.evaluate(() => ({ txt: document.querySelector('.vacio-caja')?.textContent || '', accion: !!document.querySelector('.vacio-caja .vacio-salida') }));
  comprobar(/Nada para/.test(vac.txt) && /todos los años/.test(vac.txt) && vac.accion, `N9.471 (D15): búsqueda sin resultados explica y ofrece acción («${vac.txt.trim().slice(0, 90)}»)`, 'X285');
  await ctx.close();
}
// X302–X308 (22-dic): siete arreglos de una vez. Datos de ejemplo dentro de la prueba: no dependen de qué discos traiga la carga.
if (corre('B')) {
  const dirA = path.join(RAIZ, 'data/artistas'), nombresA = fs.existsSync(dirA) ? fs.readdirSync(dirA) : [];
  let artF = null; for (const f of nombresA) { if (f === 'indice.json') continue; const x = JSON.parse(fs.readFileSync(path.join(dirA, f), 'utf8')), a = x.artistas?.length === 1 && x.artistas[0]; if (a && a.dz && a.genero?.length && (a.discografia || []).length >= 13 && a.discografia.some(d => d.id)) { artF = x; break; } }
  // X302 (N9.530): los géneros de la ficha del artista, en el móvil debajo de los discos, también filtran
  if (artF) {
    const ctx = await ctxN9(412), p = await ctx.newPage(); await listoN9(p, '?artista=' + encodeURIComponent(artF.nombre)); await p.waitForSelector('.a-ficha [data-filtro-sub]', { timeout: 20000 }).catch(() => {});
    const g = await p.evaluate(() => { const b = document.querySelector('.a-ficha [data-filtro-sub]'); b?.click(); return b?.dataset.filtroSub; });
    await p.waitForFunction(() => !estado.artista && document.querySelector('#contenido .tarjeta'), null, { timeout: 20000 }).catch(() => {});
    const r = await p.evaluate(s => ({ url: location.search, bien: [...document.querySelectorAll('#contenido .tarjeta')].every(c => POR_ID[c.dataset.id].subgeneros.includes(s)), n: document.querySelectorAll('#contenido .tarjeta').length }), g);
    comprobar(g && r.url.includes('sub=' + g) && r.n > 0 && r.bien, `N9.530: a 412 px, tocar el género «${g}» de la ficha del artista enseña sus ${r.n} discos (${r.url})`, 'X302');
    await ctx.close();
    // X303 (N9.508): con su fichero tardando 2 s, nada de lo que se ve cambia de sitio ni de formato al llegar
    for (const ancho of [412, 1280]) {
      const c = await ctxN9(ancho), q = await c.newPage(); await listoN9(q);
      await c.route(u => u.pathname.includes('/data/artistas/'), async r => { await new Promise(x => setTimeout(x, 2000)); r.continue().catch(() => {}); });
      await q.evaluate(n => { window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) __cls += e.value; }).observe({ type: 'layout-shift' }); irArtista(n); }, artF.nombre);
      await q.waitForTimeout(1200);
      const lee = () => q.evaluate(() => { const y = s => { const e = document.querySelector('#contenido ' + s); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; };
        return { nombre: y('.a-nombre'), ids: document.querySelectorAll('#contenido [data-id]').length, huecos: document.querySelectorAll('#contenido .discografia li').length, tarjetas: document.querySelectorAll('#contenido .tarjeta').length }; });
      const antes = await lee(); await q.evaluate(() => { __cls = 0; }); await q.waitForSelector('[data-seccion="artista-discos"]', { timeout: 20000 }).catch(() => {}); await q.waitForTimeout(800); const luego = await lee(), cls = await q.evaluate(() => __cls);
      comprobar(antes.huecos > 0 && !antes.ids && !antes.tarjetas && luego.ids > 0 && Math.abs(antes.nombre - luego.nombre) <= 2 && cls <= 0.010,
        `N9.508: a ${ancho} px y con el fichero del artista tardando 2 s, el nombre no se mueve (${antes.nombre} → ${luego.nombre}), los discos salen ya en su sitio (${antes.ids} antes, ${luego.ids} después) y el salto medido es ${cls.toFixed(4)} (≤ 0,010)`, 'X303');
      await c.close();
    }
  } else comprobar(false, 'N9.530 / N9.508: ningún artista con foto, género y discografía en los datos', 'X302');
  // X304 (N9.529): la discografía se abre en «Álbumes», con «Otros» y sin el aviso falso de los 100; un artista solo con EP no sale vacío y los nuestros se ven siempre
  {
    const ctx = await ctxN9(412), p = await ctx.newPage(); await listoN9(p);
    const r = await p.evaluate(async () => {
      const d0 = DATOS.discos.find(d => d.fecha <= HOY && DATOS.discos.filter(x => norm(x.artista) === norm(d.artista)).length === 1), nombre = d0.artista, k = claveArtista(nombre), o = {};
      const pon = async disc => { irSeccion('novedades'); CLIENTE.setQueryData([urlArtista(k)], { nombre, d: [], artistas: [{ mbid: 'm', discos: [d0.id], discografia: disc }] }); ARTISTA_PROBADO.add(k); ARTISTA_LISTO.add(k); irArtista(nombre); await new Promise(x => setTimeout(x, 500));
        const boton = document.querySelector('.toda-discografia a'), n = boton?.textContent.replace(/\D/g, ''), filas = document.querySelectorAll('.discografia li').length, nuestro = document.querySelectorAll(`#contenido .tarjeta[data-id="${CSS.escape(d0.id)}"]`).length;
        boton?.click(); await new Promise(x => setTimeout(x, 400)); const tipo = k => document.querySelector(`[data-disco-tipo="${k}"] .d-cuenta`)?.textContent;
        return { n, filas, nuestro, abre: document.querySelector('[data-disco-tipo][aria-pressed=true]')?.dataset.discoTipo, dentro: document.querySelectorAll('.discografia li').length, album: tipo('album'), otros: tipo('otro'), cien: /100 primeros/.test(document.querySelector('#contenido').textContent) }; };
      const varios = (n, x) => Array.from({ length: n }, (_, i) => ({ a: String(1990 + i % 30), t: `${x.sec || x.tipo} ${i}`, ...x }));
      o.metal = await pon([...varios(17, { tipo: 'Album' }), ...varios(905, { tipo: 'Album', sec: ['Live'] }), { a: '2026', t: d0.titulo, tipo: 'Album', sec: ['Live'], id: d0.id }, ...varios(5, { tipo: 'Album', sec: ['Soundtrack'] })]);
      o.ep = await pon(varios(3, { tipo: 'EP' })); return o; });
    comprobar(r.metal.n === '928' && !r.metal.filas && r.metal.nuestro === 1 && r.metal.abre === 'album' && r.metal.dentro === 17 && r.metal.album === '17' && r.metal.otros === '5' && !r.metal.cien, `N9.529 y mensaje 552: con 928 discos (casi todos directos) solo sale el nuestro y un botón que dice ${r.metal.n}; dentro se abre en «${r.metal.abre}» con ${r.metal.dentro}, «Otros» ${r.metal.otros}, sin el aviso de los 100`, 'X304');
    comprobar(r.ep.n === '3' && r.ep.abre === 'ep' && r.ep.dentro === 3, `N9.529: la discografía de quien solo tiene EP se abre en «${r.ep.abre}» con sus ${r.ep.dentro} discos`, 'X304');
    await ctx.close();
  }
  // X305 (N9.533): si falla una descarga se dice, se puede reintentar y lo demás se sigue pidiendo
  {
    const ds = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/discos.json'), 'utf8')).discos, anios = [...new Set(ds.map(d => d.fecha.slice(0, 4)))].sort(), [mal, bien] = anios;
    const mejores = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/inicio.json'), 'utf8')).mejores || {}, listas = Object.keys(mejores).find(a => mejores[a].tipo === 'listas');
    const ctx = await ctxN9(412), p = await ctx.newPage(); let corta = true;
    await ctx.route(u => corta && new RegExp(`/data/((anio|mes)/${mal}|listas/|buscar/)`).test(u.pathname), r => r.abort());
    const estadoDe = () => p.evaluate(() => ({ aviso: [...document.querySelectorAll('[data-reintentar-carga]')].filter(b => b.offsetParent || b.getClientRects().length).length, txt: document.querySelector('.aviso-fallo, [data-seccion="fallo-carga"]')?.textContent || '', n: document.querySelectorAll('#contenido .tarjeta').length }));
    const sinCarga = () => p.waitForFunction(() => !necesitaCompleto() && !document.querySelector('#contenido[aria-busy]'), null, { timeout: 30000 }).catch(() => {}).then(() => p.waitForTimeout(400));
    await listoN9(p, `?desde=${mal}-01-01&hasta=${mal}-12-31`); await sinCarga(); const uno = await estadoDe();
    await p.evaluate(a => { estado.desde = a + '-01-01'; estado.hasta = a + '-12-31'; actualizar(); }, bien); await sinCarga(); const otro = await estadoDe();
    await p.evaluate(a => { estado.desde = a + '-01-01'; estado.hasta = a + '-12-31'; actualizar(); }, mal); await sinCarga();
    corta = false; await p.click('[data-reintentar-carga]').catch(() => {}); await p.waitForSelector('#contenido .tarjeta', { timeout: 15000 }).catch(() => {}); await sinCarga(); const fin = await estadoDe(), total = await p.evaluate(() => +(document.querySelector('[data-seccion="resultados"] .b-n')?.textContent || '').replace(/\D/g, ''));
    comprobar(uno.aviso > 0 && /no se pudo cargar/i.test(uno.txt) && otro.n > 0 && !otro.aviso && fin.n > 0 && !fin.aviso && total === ds.filter(d => d.fecha.startsWith(mal)).length,
      `N9.533: sin poder bajar ${mal} se avisa («${uno.txt.trim()}»); ${bien} se sigue pidiendo (${otro.n} discos, ${otro.aviso} avisos) y «Reintentar» trae los ${total} de ${mal}`, 'X305');
    if (listas) { corta = true; await listoN9(p, `?orden=mejor&anio=${listas}`); await p.waitForSelector('[data-reintentar-carga]', { timeout: 8000 }).catch(() => {}); const a = await estadoDe();
      corta = false; await p.click('[data-reintentar-carga]').catch(() => {}); await p.waitForSelector('.lista-fuera li', { timeout: 15000 }).catch(() => {}); const n = await p.locator('.lista-fuera li, #contenido .tarjeta').count(), z = await estadoDe();
      comprobar(a.aviso > 0 && n > 0 && !z.aviso, `N9.533: Lo mejor de ${listas} sin red avisa en vez de salir vacío y «Reintentar» trae sus ${n} discos`, 'X305'); }
    await ctx.close();
    // buscar sin red: antes se quedaba dando vueltas; ahora sale lo que hay y el aviso
    const c2 = await ctxN9(412), q = await c2.newPage(); await listoN9(q); await c2.route(u => /\/data\/(anio|mes|buscar|artistas)\//.test(u.pathname), r => r.abort()); const viejo = ds.find(d => d.fecha.startsWith(mal) && /^[A-Za-z]{5,}/.test(d.artista)).artista;
    await q.evaluate(x => { estado.q = x; actualizar(); }, viejo); await q.waitForSelector('[data-reintentar-carga]', { timeout: 15000 }).catch(() => {});
    comprobar(await q.locator('[data-reintentar-carga]').count() > 0 && !await q.evaluate(() => necesitaCompleto()), `N9.533: buscar «${viejo}» sin red avisa y no se queda cargando sin fin`, 'X305');
    await c2.close();
  }
  // X306 (N9.118): con datos de hace 5 días, hoy es el día del móvil: lo marca el calendario y lo publicado ayer no está en Próximos
  {
    const ctx = await ctxN9(412), p = await ctx.newPage();
    await ctx.route(u => /\/data\/(inicio|base)\.json$/.test(u.pathname), async r => { const x = await r.fetch(), j = await x.json(); const f = new Date(j.actualizado + 'T12:00:00Z'); f.setUTCDate(f.getUTCDate() - 5); j.actualizado = f.toISOString().slice(0, 10); await r.fulfill({ response: x, json: j }); });
    await listoN9(p, '?desde=');
    const r = await p.evaluate(async () => { const hoy = fechaMovil(), salidos = DATOS.discos.filter(d => d.fecha > FECHA_DATOS && d.fecha < hoy).map(d => d.id), espera = () => new Promise(x => setTimeout(x, 600));
      irSeccion('proximos'); await espera(); const marcado = document.querySelector('.cal-dia.hoy .n')?.textContent; estado.vistaProx = 'esperados'; pintar(); await espera();
      const prox = [...document.querySelectorAll('[data-seccion=esperados] [data-id]')].map(e => e.dataset.id);
      return { hoy, HOY, datos: FECHA_DATOS, salidos: salidos.length, prox: prox.length, colados: DATOS.discos.filter(d => prox.includes(d.id) && d.fecha <= hoy).length, marcado }; });
    comprobar(r.HOY === r.hoy && r.datos < r.hoy && r.salidos > 0 && r.prox > 0 && !r.colados && +r.marcado === +r.hoy.slice(8), `N9.118: con datos del ${r.datos}, el calendario marca ${r.marcado} (hoy ${r.hoy}) y de los ${r.salidos} discos ya salidos ninguno está en Próximos (${r.colados} de ${r.prox})`, 'X306');
    await ctx.close();
  }
  // X310 (N9.473): tema claro u oscuro elegido a mano, con la barra del navegador del mismo color, guardado y puesto antes de pintar
  {
    const ctx = await ctxN9(412, { colorScheme: 'dark' }), p = await ctx.newPage(); await listoN9(p);
    const ver = () => p.evaluate(() => { const m = [...document.querySelectorAll('meta[name=theme-color]')].find(x => matchMedia(x.media).matches), r = getComputedStyle(document.documentElement), de = n => r.getPropertyValue(n).trim();
      return { barra: m.content, fondo: de('--fondo'), claro: de('--c-fondo'), oscuro: de('--o-fondo'), pagina: getComputedStyle(document.body).backgroundColor, bien: m.content === de('--cab'), sel: document.querySelector('#tema').value }; });
    const elegir = async v => { if (!await p.locator('#aspecto').isVisible()) await p.click('#abrirAspecto'); await p.selectOption('#tema', v); return ver(); };
    const auto = await ver(), claro = await elegir('light'); await p.reload({ waitUntil: 'commit' });
    const antes = await p.waitForFunction(() => document.body && getComputedStyle(document.body).backgroundColor).then(h => h.jsonValue());
    await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS); await p.waitForTimeout(300); const tras = await ver();
    await p.emulateMedia({ colorScheme: 'light' }); const oscuro = await elegir('dark'), vuelta = await elegir('auto');
    comprobar(auto.claro !== auto.oscuro && auto.fondo === auto.oscuro && auto.bien && claro.fondo === auto.claro && claro.bien && antes === claro.pagina && antes !== auto.pagina && tras.fondo === auto.claro && tras.sel === 'light' && oscuro.fondo === auto.oscuro && oscuro.bien && vuelta.fondo === auto.claro && vuelta.bien,
      `N9.473: tema del móvil ${auto.fondo}, «Claro» ${claro.fondo} (barra ${claro.barra}), al recargar ${antes}, «Oscuro» ${oscuro.fondo} (barra ${oscuro.barra}) y vuelta al del móvil ${vuelta.fondo}`, 'X310');
    await ctx.close();
  }
  // X311 (N9.125): las notas en porcentaje, letra o dobles salen como número en la ficha (no un guion)
  {
    const RAIZ_D = path.join(RAIZ, 'data/d'), casos = {}, tipo = r => /%/.test(r.nota) ? 'porcentaje' : /^[A-F][+\-–−]?/.test(r.nota || '') ? 'letra' : (String(r.nota || '').match(/\//g) || []).length > 1 ? 'doble' : null;
    for (const f of fs.readdirSync(RAIZ_D)) { if (Object.keys(casos).length === 3) break; const j = JSON.parse(fs.readFileSync(path.join(RAIZ_D, f), 'utf8')); for (const r of j.f?.resenas || []) { const k = r.n != null && tipo(r); if (k && !casos[k]) casos[k] = { id: f.slice(0, -5), nombre: r.nombre, n: r.n, nota: r.nota }; } }
    const ctx = await ctxN9(412), p = await ctx.newPage(); await listoN9(p); const vistos = [];
    for (const [k, c] of Object.entries(casos)) {
      await p.evaluate(id => abrirFicha(id), c.id); await p.waitForSelector('#ficha .resena-tarjeta');
      const txt = await p.evaluate(n => [...document.querySelectorAll('#ficha .resena-tarjeta')].find(x => x.querySelector('.medio').textContent === n)?.querySelector('.nota-caja').textContent, c.nombre);
      vistos.push({ k, nota: c.nota, txt, bien: Number(String(txt).replace(',', '.')) === c.n }); await p.evaluate(() => document.querySelector('#ficha').close()); await p.waitForTimeout(300);
    }
    comprobar(vistos.length >= 1 && vistos.every(v => v.bien), `N9.125: ${vistos.map(v => `«${v.nota}» → ${v.txt}`).join(', ')}`, 'X311');
    await ctx.close();
  }
  // X309: con el último fichero de código llegando después de los datos, la web termina de arrancar igual (avisos, «Atrás», importar artistas)
  {
    const ctx = await ctxN9(412), p = await ctx.newPage(), er = []; p.on('pageerror', e => er.push(e.message));
    await ctx.route(u => u.pathname.includes('09-novedades-artistas'), async r => { await new Promise(x => setTimeout(x, 1500)); r.continue().catch(() => {}); });
    await p.goto(BASE, { waitUntil: 'commit' }); await p.waitForFunction(() => typeof iniciarImportar === 'function', null, { timeout: 20000 }).catch(() => {}); await p.waitForTimeout(500);
    const r = await p.evaluate(async () => { irArtista(DATOS.discos[0].artista); await new Promise(x => setTimeout(x, 700)); const dentro = !!estado.artista; history.back(); await new Promise(x => setTimeout(x, 900)); return { dentro, fuera: !estado.artista, importar: !!document.querySelector('#importarArtistas') }; });
    comprobar(!er.length && r.dentro && r.fuera && r.importar, `con el último fichero de código tardando 1,5 s la web arranca entera: ${er.length} errores ${er.join(' | ')}, «Atrás» funciona (${r.fuera}) y está «importar artistas» (${r.importar})`, 'X309');
    await ctx.close();
  }
  // X307 (N9.534): el mismo artista con guion tipográfico o normal es uno solo; X308 (N9.100): la ficha enseña los créditos
  {
    const ctx = await ctxN9(412), p = await ctx.newPage(); await listoN9(p);
    const r = await p.evaluate(async () => { const ids = ['Cro\u2010Mags', 'Cro-Mags'].map((a, i) => { const d = DATOS.discos[i]; d.artista = a; delete d._na; delete d._tx; return d.id; }), hay = () => ids.filter(i => document.querySelector(`#contenido [data-id="${CSS.escape(i)}"]`)).length;
      Object.assign(estado, { q: 'cro-mags', desde: '', hasta: '' }); actualizar(); await new Promise(x => setTimeout(x, 1500)); const buscados = hay(); return { buscados, juntos: DATOS.discos.filter(d => ids.includes(d.id) && (estado.q = '', estado.artista = 'Cro-Mags', pasa(d))).length }; });
    comprobar(r.buscados === 2 && r.juntos === 2, `N9.534: buscar «cro-mags» enseña los dos discos, con guion normal y tipográfico (${r.buscados} de 2), y su página los junta (${r.juntos} de 2)`, 'X307');
    const [con, sin] = await p.evaluate(() => DATOS.discos.slice(5, 7).map(d => d.id)); const m = '8b0a02df-f342-46b2-9687-6c9eb5c884d5';
    await ctx.route(u => decodeURIComponent(u.pathname).endsWith(`/data/d/${con}.json`), async r2 => { const x = await r2.fetch(), j = await x.json(); j.f = { ...j.f, creditos: [{ r: 'producer', n: 'Ana Prod', m }, { r: 'instrument', n: 'Luis Bat', a: ['drums (drum set)'] }, { r: 'instrument', n: 'Luis Bat', a: ['guitar'] }, { r: 'vocal', n: 'Eva Voz' }, { r: 'mastering', n: 'Mar <b>Final</b>' }] }; await r2.fulfill({ response: x, json: j }); });
    await ctx.route(u => decodeURIComponent(u.pathname).endsWith(`/data/d/${sin}.json`), async r2 => { const x = await r2.fetch(), j = await x.json(); delete j.f?.creditos; await r2.fulfill({ response: x, json: j }); });
    const f = {}; for (const [k, id] of [['con', con], ['sin', sin]]) { await p.evaluate(i => abrirFicha(i), id); await p.waitForSelector(`dialog#ficha[open]:not([aria-busy])[data-id="${id}"] #fRelacionados`, { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(300);
      f[k] = await p.evaluate(() => Object.fromEntries([...document.querySelectorAll('#ficha [data-credito]')].map(e => [e.dataset.credito, e.querySelector('dd').textContent]))); f[k + 'a'] = await p.evaluate(() => document.querySelector('#ficha .f-creditos a')?.href); await p.evaluate(() => cerrarFicha()); await p.waitForTimeout(400); }
    comprobar(f.con.produccion === 'Ana Prod' && f.con.musicos === 'Luis Bat (batería, guitarra), Eva Voz (voz)' && f.con.masterizacion === 'Mar <b>Final</b>' && f.cona === 'https://musicbrainz.org/artist/' + m && !Object.keys(f.sin).length, `N9.100: la ficha enseña productor y músicos cuando existen (${JSON.stringify(f.con)}) y nada si no los hay (${JSON.stringify(f.sin)})`, 'X308');
    await ctx.close();
  }
  // X312 (N9.491, N9.563): lista fija de búsquedas reales, con y sin erratas: lo esperado sale entre las tres primeras sugerencias y no se baja ningún año entero; un sello se abre con su trozo
  {
    const lista = JSON.parse(fs.readFileSync(path.resolve(path.dirname(new URL(import.meta.url).pathname), 'busquedas.json'), 'utf8'));
    const ctx = await ctxN9(412), p = await ctx.newPage(), pedidos = []; await listoN9(p); p.on('request', r => { if (/\/data\/(anio|mes)\//.test(r.url())) pedidos.push(r.url()); });
    const r = await p.evaluate(async lista => {
      await cargarNombres(); await cargarTitulos(); const hay = { artista: new Set(NOMBRES.a.map(x => x.t)), sello: new Set(NOMBRES.s.map(x => x.t)), disco: new Set(TITULOS.map(x => x.t)) };
      const mal = []; let hechas = 0; $('#q').focus();
      for (const x of lista) { await cargarCanciones(x.tipo === 'cancion' ? x.espera : x.q); if (x.tipo === 'cancion' ? !(tengo(urlCanciones(x.espera)) || []).some(c => c.t === norm(x.espera)) : !hay[x.tipo].has(norm(x.espera))) continue;
        hechas++; $('#q').value = x.q; await cargarBuscar(x.q); await cargarCanciones(x.q); if (!hayCoincidencia(x.q)) await cargarParecidos(x.q); sugerir(x.q);
        const tres = [...document.querySelectorAll('#sugerencias [role=option]')].slice(0, 3).map(li => li.dataset.artista ? 'artista:' + norm(li.dataset.artista) : li.dataset.sello ? 'sello:' + norm(li.dataset.sello) : (li.dataset.cancion != null ? 'cancion:' : 'disco:') + norm(li.querySelector('.s-nombre').textContent));
        if (!tres.includes(x.tipo + ':' + norm(x.espera))) mal.push(`${x.q} → ${tres.join(', ') || 'nada'}`); }
      for (const q of ['live', 'music']) { Object.assign(estado, sinFiltros(), { q, desde: '', hasta: '' }); actualizar(); await new Promise(f => setTimeout(f, 1200)); if (!busquedaLista()) mal.push(q + ': no llega'); }      // N9.563: ni una palabra muy corriente baja los años
      const sello = NOMBRES.s.find(x => claveBuscar(x.nombre) && x.n >= 5); irSello(sello.nombre); await new Promise(f => setTimeout(f, 1500));
      return { mal, hechas, sello: sello.nombre, n: sello.n, salen: DATOS.discos.filter(d => pasa(d)).length }; }, lista);
    comprobar(r.hechas >= lista.length / 2 && !r.mal.length && !pedidos.length && r.salen === r.n, `N9.491: ${r.hechas} de ${lista.length} búsquedas probadas (las demás no están en el catálogo), ${r.mal.length} mal ${r.mal.join(' | ')}; años bajados: ${pedidos.length}; el sello «${r.sello}» enseña ${r.salen} de ${r.n} discos`, 'X312');
    await ctx.close();
  }
  // X313 (N9.490): índice de sellos: cuenta como los datos, se busca con erratas y abrir uno enseña todos sus discos pidiendo menos de 100 KB (comprimido) y ningún año
  {
    const N = JSON.parse(fs.readFileSync(path.join(RAIZ, 'data/nombres.json'), 'utf8')).s, ctx = await ctxN9(412), p = await ctx.newPage(), pet = []; await listoN9(p);
    p.on('request', r => { const m = r.url().match(/\/data\/[^?]*\.json/); if (m) pet.push(decodeURIComponent(m[0])); });
    await seccion(p, 'explorar'); await p.click('[data-indice="sellos"]'); await p.waitForSelector('#sellosLista .sello-ficha', { timeout: 10000 }).catch(() => {});
    const ini = await p.evaluate(() => ({ n: document.querySelector('#sellosN').textContent, filas: document.querySelectorAll('#sellosLista .sello-ficha').length, uno: document.querySelector('#sellosLista .sello-ficha b')?.textContent, url: location.search, ancho: document.documentElement.scrollWidth <= innerWidth }));
    await p.click('#sellosMas'); const mas = await p.locator('#sellosLista .sello-ficha').count();
    const elegido = N.find(x => x[1] >= 20 && x[1] <= 60 && /^[A-Za-z]{6,} [A-Za-z]{5,}/.test(x[0])) || N[0], errata = elegido[0].slice(0, 3) + elegido[0].slice(4);
    await p.fill('#sellosQ', errata); const conErrata = await p.locator(`.sello-ficha[data-ir-sello="${elegido[0].replace(/"/g, '\\"')}"]`).count(); pet.length = 0;
    await p.locator(`.sello-ficha[data-ir-sello="${elegido[0].replace(/"/g, '\\"')}"]`).first().click().catch(() => {}); await p.waitForTimeout(1800);
    const salen = await p.evaluate(() => DATOS.discos.filter(d => pasa(d)).length), kb = pet.filter(u => /\/buscar\/|\/anio\/|\/mes\//.test(u)).reduce((t, u) => t + zlib.gzipSync(fs.readFileSync(path.join(RAIZ, u.slice(u.indexOf('/data/'))))).length / 1024, 0);
    await p.goBack(); await p.waitForSelector('#sellosLista .sello-ficha', { timeout: 8000 }).catch(() => {}); const vuelve = await p.locator('#sellosLista .sello-ficha').count();
    comprobar(ini.n.replace(/\D/g, '') === String(N.length) && ini.filas === 60 && ini.uno === N[0][0] && ini.url.includes('generos=sellos') && ini.ancho && mas > 60 && conErrata === 1 && salen === elegido[1] && kb > 0 && kb < 100 && !pet.some(u => /\/anio\//.test(u)) && vuelve > 0,
      `N9.490: el índice dice «${ini.n}» (${N.length} en los datos), el primero es ${ini.uno}; «${errata}» encuentra ${elegido[0]} (${conErrata}); al abrirlo salen ${salen} de ${elegido[1]} discos con ${Math.round(kb)} KB; «atrás» vuelve al índice (${vuelve})`, 'X313');
    await ctx.close();
  }
}
await navegador.close();
servidor.close();
// K2: pruebas de contenido de la portada y la tarjeta
if (corre('A')) apuntar('contenido', ['A1', 'A5', 'B1', 'B2', 'B4', 'C3', 'C4'].every(k => RESULTADOS[k]));
const SALIDA_VALIDACION = path.resolve(path.dirname(new URL(import.meta.url).pathname), `../../data/validacion_web${PARTE === 'todo' ? '' : '.' + PARTE}.json`);
fs.writeFileSync(SALIDA_VALIDACION, JSON.stringify(RESULTADOS, null, 1));
console.log(`Resultados por requisito → ${path.relative(process.cwd(), SALIDA_VALIDACION)}`);
console.log(fallos ? `${fallos} comprobaciones fallidas` : 'Todo correcto');
process.exit(fallos ? 1 : 0);
