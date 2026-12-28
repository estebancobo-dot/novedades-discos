// N9.103-6.8: el JS de site/js/ calcula lo mismo que Python (vectores en tests/vectores_web.json, generados por tests/test_vectores_web.py).
// Los scripts son clásicos con ámbito global compartido: se cargan en un contexto vm con un DOM de mentira (sin navegador).
// Uso: node tests/vectores_web.test.cjs [--mostrar]   (--mostrar: lista las diferencias en vez de fallar)
const vm = require('vm'), fs = require('fs'), path = require('path');
const RAIZ = path.resolve(__dirname, '..');
const V = JSON.parse(fs.readFileSync(path.join(__dirname, 'vectores_web.json'), 'utf8'));
const h = () => new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => '' : h()), apply: () => h(), construct: () => h(), set: () => true });
const ctx = {
  document: { documentElement: { dataset: {} }, querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, getElementById: () => null, createElement: () => h(), body: h() },
  localStorage: { getItem: () => null, setItem() {} }, location: { pathname: '/', search: '', origin: 'http://x' }, history: {}, navigator: { language: 'es' },
  addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), IntersectionObserver: function () { return { observe() {}, disconnect() {} }; }, MutationObserver: function () { return { observe() {}, disconnect() {} }; },
  fetch: () => Promise.reject(1), requestAnimationFrame() {}, setTimeout() { return 0; }, console, Intl, URL, devicePixelRatio: 1,
};
ctx.window = ctx; vm.createContext(ctx);
for (const f of ['00-tanstack-query.js', '00b-imagenes.js', '01-base.js', '03-listado.js', '05-artista.js', '06-busqueda-datos.js', '07-ficha.js'])
  vm.runInContext(fs.readFileSync(path.join(RAIZ, 'site/js', f), 'utf8'), ctx, { filename: f });
vm.runInContext('FMT = { nota: new Intl.NumberFormat("en", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) }', ctx);
const js = (expr, ...args) => { ctx.__a = args; return vm.runInContext(`(${expr})(...__a)`, ctx); };
// N9.484: `ponderada` ya es una función de 03-listado.js (portada y «Mejor valorados»): se llama a la de verdad con la ponderación de cada vector
const ponderadaJS = (d, media, peso) => vm.runInContext(`DATOS = { ponderacion: { media: ${media}, peso: ${peso} } }; ponderada`, ctx)(d);

const mostrar = process.argv.includes('--mostrar');
let n = 0, fallos = [];
const cierra = (a, b) => (typeof a === 'number' && typeof b === 'number' ? Math.abs(a - b) < 1e-9 : a === b);
function caso(grupo, entrada, obtenido, v) {
  n++;
  const ok = cierra(obtenido, v.esperado);
  if (mostrar && obtenido !== v.esperado && !cierra(obtenido, v.esperado)) console.log(`${grupo}: ${JSON.stringify(entrada)}  python=${JSON.stringify(v.esperado)}  js=${JSON.stringify(obtenido)}`);
  if (!ok) fallos.push(`${grupo}: ${JSON.stringify(entrada)} esperado ${JSON.stringify(v.esperado)}, JS da ${JSON.stringify(obtenido)}`);
}
for (const v of V.clave_archivo) caso('clave_archivo', v.entrada, js('claveArtista', v.entrada), v);
for (const v of V.clave_respaldo) caso('clave_respaldo', v.entrada, js('claveRespaldo', v.entrada), v);
for (const v of V.clave_etiqueta) caso('clave_etiqueta', v.entrada, js('claveEtiqueta', v.entrada), v);
for (const v of V.disco_corto) { const d = js('d => completar([{ ...d }])[0]', v.entrada); d.portada ??= null; caso('disco_corto', v.entrada, JSON.stringify(d, Object.keys(d).sort()), { esperado: JSON.stringify(JSON.parse(v.esperado)) }); }
for (const v of V.norma) caso('norma', v.entrada, js('norm', v.entrada), v);
for (const v of V.trozo_sello) caso('trozo_sello', v.entrada, js('trozoSello', v.entrada), v);
for (const v of V.clave_sello) caso('clave_sello', v.entrada, js('claveSello', v.entrada, v.finales), v);
for (const v of V.semana_lunes) caso('semana_lunes', v.entrada, js('lunes', v.entrada), v);
for (const v of V.nota_en_pantalla) caso('nota_en_pantalla', v.entrada, Number(js('nota1', v.entrada)), v);
for (const [grupo, f] of Object.entries({ foto_corta: 'expandirPortada', foto_tamanos: 'u => srcsetPortada(u, false)', foto_a_todo_el_ancho: 'u => juegoPortada(u, TAMANOS_HEROE, false)',
  foto_grande: 'u => conLado(u, "grande")', foto_permitida: 'imagenPermitida', foto_ligera: 'esLigera' })) for (const v of V[grupo]) caso(grupo, v.entrada, js(f, v.entrada), v);
for (const v of V.ponderada) {
  // principal.py escribe d.nota = media redondeada a 1 decimal; el JS pondera ESA nota, no las notas sueltas
  const d = { nota: v.nota_redondeada, n_notas: v.n };
  const got = ponderadaJS(d, v.media, v.peso);
  n++;
  const gap = Math.abs(got - v.esperado);
  if (mostrar && gap > 1e-9) console.log(`ponderada: ${JSON.stringify(v.notas)} media=${v.media} peso=${v.peso}  python=${v.esperado}  js=${got}  (hueco ${gap.toFixed(4)})`);
  if (gap > 0.05) fallos.push(`ponderada: ${JSON.stringify(v.notas)}: python ${v.esperado}, JS ${got}`);
}
if (mostrar) process.exit(0);
// Con mala conexión, index.html quita el tamaño grande a las tarjetas ya escritas y juegoPortada a las que pinta: si no quitan lo mismo, la foto se baja dos veces
// (25-dic: pasaba con las de Cover Art Archive en la web publicada; las pruebas fijas solo tenían de las demás en la primera pantalla)
const html = fs.readFileSync(path.join(RAIZ, 'site/index.html'), 'utf8'), REGLA = String.raw`if(/-800\.avif/.test(j))i.removeAttribute(k);else i.setAttribute(k,j.replace(/, \S+ (800w|500w)$/,""))`;
if (!html.includes(REGLA)) fallos.push('red lenta: la regla de index.html ha cambiado: ponerla también aquí y en juegoPortada (00b-imagenes.js)');
const enPagina = j => !j ? null : /-800\.avif/.test(j) ? null : j.replace(/, \S+ (800w|500w)$/, '');
const pa = vm.runInContext('expandirPortada', ctx)('pa:2026/00000000-0000-0000-0000-000000000000');
for (const u of [pa, vm.runInContext('expandirPortada', ctx)('pa:2026/0123456789abcdef'), 'https://coverartarchive.org/release-group/x/front-250', 'https://cdn-images.dzcdn.net/images/cover/x/250x250-000000-80-0-0.jpg',
  'https://f4.bcbits.com/img/a1_2.jpg'])
  for (const tam of ['TAMANOS', 'TAMANOS_GRANDE', 'TAMANOS_HEROE']) {
    const j = lenta => js(`u => juegoPortada(u, ${tam}, ${lenta})`, u);
    if (!j(false)) fallos.push(`red lenta: ${u} sin tamaños`);
    if (tam === 'TAMANOS_GRANDE') { if (/ (800|1000)w/.test(j(true) || '')) fallos.push(`red lenta: «Portadas grandes» pide la foto más pesada: ${j(true)}`); continue; }      // index.html no la escribe
    caso('red_lenta', [u, tam], j(true), { esperado: enPagina(j(false)) });
  }

if (fallos.length) { console.error(fallos.join('\n')); process.exit(1); }
console.log(`ok: ${n} vectores coinciden Python ↔ JS`);
