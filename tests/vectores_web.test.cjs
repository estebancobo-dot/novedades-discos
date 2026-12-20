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
  addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), IntersectionObserver: function () { return { observe() {}, disconnect() {} }; },
  fetch: () => Promise.reject(1), requestAnimationFrame() {}, setTimeout() { return 0; }, console, Intl, URL, devicePixelRatio: 1,
};
ctx.window = ctx; vm.createContext(ctx);
for (const f of ['01-base.js', '03-listado.js', '05-artista.js', '06-busqueda-datos.js', '07-ficha.js'])
  vm.runInContext(fs.readFileSync(path.join(RAIZ, 'site/js', f), 'utf8'), ctx, { filename: f });
vm.runInContext('FMT = { nota: new Intl.NumberFormat("en", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) }', ctx);
const js = (expr, ...args) => { ctx.__a = args; return vm.runInContext(`(${expr})(...__a)`, ctx); };
// la fórmula de «Mejores notas recientes» está dentro de una función de 03-listado.js: se extrae de la fuente tal cual
const src = fs.readFileSync(path.join(RAIZ, 'site/js/03-listado.js'), 'utf8');
const lineaPond = src.match(/const ponderada = (d => [^;]+);/)[1];
const ponderadaJS = (d, media, peso) => vm.runInContext(`((media, peso) => (${lineaPond}))(${media}, ${peso})`, ctx)(d);

const mostrar = process.argv.includes('--mostrar');
let n = 0, fallos = [];
const cierra = (a, b) => (typeof a === 'number' && typeof b === 'number' ? Math.abs(a - b) < 1e-9 : a === b);
function caso(grupo, entrada, obtenido, v) {
  n++;
  const ok = 'js_difiere' in v ? cierra(obtenido, v.js_difiere) && !cierra(obtenido, v.esperado) : cierra(obtenido, v.esperado);
  if (mostrar && obtenido !== v.esperado && !cierra(obtenido, v.esperado)) console.log(`${grupo}: ${JSON.stringify(entrada)}  python=${JSON.stringify(v.esperado)}  js=${JSON.stringify(obtenido)}${'js_difiere' in v ? '  (documentada)' : ''}`);
  if (!ok) fallos.push(`${grupo}: ${JSON.stringify(entrada)} esperado ${JSON.stringify('js_difiere' in v ? v.js_difiere : v.esperado)} (python ${JSON.stringify(v.esperado)}), JS da ${JSON.stringify(obtenido)}`);
}
for (const v of V.clave_archivo) caso('clave_archivo', v.entrada, js('claveArtista', v.entrada), v);
for (const v of V.clave_respaldo) caso('clave_respaldo', v.entrada, js('claveRespaldo', v.entrada), v);
for (const v of V.clave_etiqueta) caso('clave_etiqueta', v.entrada, js('claveEtiqueta', v.entrada), v);
for (const v of V.semana_lunes) caso('semana_lunes', v.entrada, js('lunes', v.entrada), v);
for (const v of V.redondeo_nota) caso('redondeo_nota', v.entrada, Number(js('nota1', v.entrada)), v);
for (const v of V.nota_texto) caso('nota_texto', v.entrada, js('notaDe', { nota: v.entrada }), v);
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
if (fallos.length) { console.error(fallos.join('\n')); process.exit(1); }
console.log(`ok: ${n} vectores coinciden Python ↔ JS`);
