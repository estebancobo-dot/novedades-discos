// Lo que comparten las pruebas de pantallas: la letra del móvil, los casos y cómo se abre cada uno.
const base = require('playwright/test'), fs = require('fs'), path = require('path');
const LETRAS = path.join(__dirname, '../letras');
const ESTILO = [['Movil', 'roboto'], ['MovilSerif', 'noto-serif']].flatMap(([n, f]) => [400, 600, 700].map(w =>
  `@font-face{font-family:${n};font-weight:${w};src:url(data:font/woff2;base64,${fs.readFileSync(path.join(LETRAS, `${f}-latin-${w}-normal.woff2`)).toString('base64')})}`)).join('')
  + ':root{--letra:Movil!important}:root[data-estilo="revista"]{--cita:MovilSerif!important}html,body,button,input,select{font-family:Movil!important}';
const PUNTO = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
// Las fotos de fuera, cambiadas por un cuadro vacío. Las que pide el trabajador de la web (sw.js, para guardarlas) no llegan como «image» sino como «fetch»: cortarlas las daba por rotas,
// la web buscaba la de repuesto y, según el momento, el primer fotograma salía sin foto (26-dic: tres rojos en la web publicada que no eran de la web)
const fotosDeFuera = (c, baseURL) => c.route(u => u.hostname !== new URL(baseURL).hostname, r => r.request().resourceType() === 'image' || r.request().serviceWorker()
  ? r.fulfill({ body: '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="500"/>', contentType: 'image/svg+xml', headers: { 'cache-control': 'max-age=600' } }) : r.abort());      // de 500 px: un punto de 1, encogido, mide 0 y parece una foto rota

// Contra la web publicada, cada fichero se pide una vez y se guarda, como haría un navegador: sin esto eran más de mil peticiones en 40 s y
// GitHub Pages cortaba («Rate limit exceeded», 429; el límite existe pero no publica la cifra). Si corta, se dice: no es un fallo de la web.
const GUARDADO = new Map(), CORTE = 'GitHub Pages ha cortado por exceso de peticiones (429): no es un fallo de la web, hay que esperar unos minutos';
async function servirGuardado(ruta) {
  const u = ruta.request().url();
  if (!GUARDADO.has(u)) GUARDADO.set(u, ruta.fetch().then(async r => ({ status: r.status(), headers: r.headers(), body: await r.body() })));
  try { await ruta.fulfill(await GUARDADO.get(u)); } catch { GUARDADO.delete(u); await ruta.abort().catch(() => {}); }
}
const cortado = async () => { for (const p of GUARDADO.values()) if ((await p.catch(() => null))?.status === 429) return true; return false; };

const test = base.test.extend({
  // Los datos de la web que se mira: de ahí salen el género, el país, el sello… con más discos
  datos: [async ({ playwright }, usar, info) => {
    const pide = await playwright.request.newContext({ baseURL: info.project.use.baseURL }), leer = async f => { const r = await pide.get('data/' + f); if (r.status() === 429) throw new Error(CORTE); return r.json(); };
    const inicio = await leer('inicio.json'); await usar({ inicio, base: await leer('base.json'), top: await leer('top/2025-todas.json') }); await pide.dispose();
  }, { scope: 'worker' }],
  page: async ({ page, baseURL }, usar) => {
    const errores = [];
    // iPhone (WebKit) avisa así de una descarga de la propia web cortada al cambiar de página; el código ya la recoge (cargarResto)
    const cortada = m => m.endsWith('due to access control checks.') && m.includes(new URL(baseURL).host + '/');
    // el marco aislado que pide las canciones a Deezer no puede guardar nada: ahí fallan los guiones que mete la propia prueba (localStorage, serviceWorker), no la web
    page.on('pageerror', e => { if (!cortada(e.message) && !/lacks the 'allow-same-origin' flag/.test(e.message)) errores.push(e.message); });
    // las fotos de fuera se cambian por un punto: aquí se mira la página, no la red
    await page.route(u => u.hostname !== new URL(baseURL).hostname, r => r.request().resourceType() === 'image' ? r.fulfill({ body: PUNTO, contentType: 'image/png' }) : r.abort());
    await page.addInitScript(css => { const poner = () => { const s = document.createElement('style'); s.textContent = css; document.head.append(s); }; document.head ? poner() : addEventListener('DOMContentLoaded', poner); }, ESTILO);
    if (process.env.DIA) await page.clock.setFixedTime(new Date(process.env.DIA + 'T10:00:00Z'));      // DIA=2027-01-01: cómo se verá ese día con los datos de hoy
    if (process.env.URL) await page.route(u => u.hostname === new URL(baseURL).hostname, servirGuardado);
    await usar(page);
    await page.unrouteAll({ behavior: 'ignoreErrors' });      // una petición aún en el aire al terminar no es un fallo (22-dic: puso en rojo una publicación buena)
    if (process.env.URL && await cortado()) throw new Error(CORTE);
    base.expect(errores, 'errores de JavaScript').toEqual([]);
  },
});

const e = encodeURIComponent, masDe = (discos, f) => Object.entries(discos.flatMap(f).filter(Boolean).reduce((m, x) => (m[x] = (m[x] || 0) + 1, m), {})).sort((a, b) => b[1] - a[1])[0]?.[0] || '';
// nombre: [dirección (con los datos), qué tocar después, tiene tope de altura antes del primer disco]
const CASOS = {
  portada: [() => ''], semana: [() => '', '[data-rapido="semana"]'], dias30: [() => '', '[data-rapido="30"]'], todas: [() => '?desde='],
  anio_anterior: [() => '?desde=2025-01-01&hasta=2025-12-31'], destacados: [() => '?dest=1'], familia: [() => '?familia=country'],
  genero: [d => '?sub=' + masDe(d.inicio.discos, x => x.subgeneros), null, 53], dos_generos: [d => '?sub=' + Object.keys(d.base.caras || {}).slice(0, 2).join(',')],
  genero_por_nota: [d => `?sub=${masDe(d.inicio.discos, x => x.subgeneros)}&orden=nota`, null, 53], orden_nota: [() => '?orden=nota'], orden_fama: [() => '?orden=fama'], orden_artista: [() => '?orden=artista'], orden_resenas: [() => '?orden=resenas'],
  nota_minima: [() => '?nmin=8'], con_resenas: [() => '?resenas=1'], pais: [d => '?pais=' + masDe(d.inicio.discos, x => x.pais)], medio: [d => '?medio=' + e(d.base.medios?.[0]?.id || '')], sello: [d => '?sello=' + e(masDe(d.inicio.discos, x => x.sello)), null, 60],
  familia_nota_pais: [d => `?familia=rock&nmin=7&pais=${masDe(d.inicio.discos, x => x.pais)}`], buscar: [() => '?q=love'], mejor: [() => '?orden=mejor&anio=2025'], mejor_familia: [() => '?orden=mejor&anio=2025&familia=metal'],
  listas: [() => '?orden=mejor&periodo=listas&anio=2025', null, false], lista: [() => '?orden=mejor&periodo=listas&anio=2025&lista=suma', null, 60],      // N9.643
  esperados: [() => '?orden=calendario', '[data-vista-prox="esperados"]', false], calendario: [() => '?orden=calendario', null, false], calendario_dia: [() => '?orden=calendario', '#contenido .cal-dia:not([disabled])', false],
  mi_musica: [() => '?milista=1', null, false], artista: [d => '?artista=' + e(d.top[0].artista), null, 105],      // N9.612: con la foto entera (cuadrada), los discos empiezan al borde de la primera pantalla
 
};
// N9.629: un género y un sello abren con su foto, su nombre y sus datos: sus discos empiezan a media pantalla (53 %; el sello, con sus botones de seguir y compartir, 60 %), no al 48 % de un listado
async function preparar(page, { vista = 'rejilla', guardados = null } = {}) {
  await page.addInitScript(([v, g]) => { if (!localStorage.getItem('nd:vista')) localStorage.setItem('nd:vista', JSON.stringify(v)); if (g) localStorage.setItem('nd:milista', JSON.stringify(g)); }, [vista, guardados]);
}
async function abrir(page, caso, datos) {
  const [url, toque] = CASOS[caso]; await page.goto(url(datos) || './');
  await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('#esqueletoLista, .a-cargando, .previa') && document.querySelector('#contenido [data-id], #contenido .cal-dia, #contenido .vacio-caja'));
  const fecha = /data-rapido="(\w+)"/.exec(toque || '')?.[1];      // N9.613: en el móvil las fechas están en Filtros
  if (fecha && !await page.locator('#rapidos').isVisible()) { await page.locator('#abrirFiltros').click(); await abreLinea(page, '#rapidosPanel'); await page.locator(`#rapidosPanel [data-rapido="${fecha}"]`).click(); await page.locator('#aplicar').click(); }
  else if (toque) await page.locator(toque).first().click();
  await page.waitForFunction(() => document.querySelector('#contenido').getAttribute('aria-busy') !== 'true');
}
// Al llegar de golpe al final de una lista se ve «Ver más» un momento, hasta que llega el trozo siguiente (0,3 s aquí, más en una máquina lenta). Lo que se compara es la pantalla
// cuando la lista ya ha seguido: si no siguiera nunca, esto falla.
const siguio = page => page.waitForFunction(() => { const m = document.querySelector('#mas'); return document.querySelector('#ficha[open]') || !m || m.getBoundingClientRect().top > innerHeight; });
const abreBuscar = async page => { if (!await page.locator('#q').isVisible()) await page.locator('#abrirBuscar:visible, #buscarPagina:visible').first().click(); };
const abreLinea = async (page, sel) => { const l = page.locator('#panel .linea', { has: page.locator(sel) }); if (!await l.evaluate(e => e.open)) await l.locator('summary').first().click(); };
// en una página con «←», el botón es el suyo; se vuelve a elegir si la cabecera cambia justo entonces
const abreFiltros = page => base.expect(async () => { if (!await page.locator('#panel').isVisible()) await page.locator('#abrirFiltros:visible, #filtrosPagina:visible').first().click({ timeout: 6000 }); }).toPass({ timeout: 20000 });
// El primero de la lista que tiene discos parecidos: se buscan por género, y uno de las listas del año puede no tener ninguno de los nuestros
async function abrirConParecidos(page) {
  const id = await page.locator('#contenido [data-id]').evaluateAll(async l => { for (const x of l) if ((await (await fetch(`data/d/${x.dataset.id}.json`)).json()).p) return x.dataset.id; });
  await page.locator(`#contenido [data-id="${id}"]`).first().click();
}
module.exports = { abrirConParecidos, abreFiltros, abreBuscar, abreLinea, test, expect: base.expect, PUNTO, fotosDeFuera, CASOS, preparar, abrir, siguio };
