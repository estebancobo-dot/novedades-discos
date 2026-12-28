// Combinaciones de filtros al azar: lo que dice la web tiene que ser lo que sale de contar en los datos por separado (mensaje 497).
// Cada fallo enseña su dirección, así que se puede repetir. SEMILLA=n cambia las combinaciones. Solo con la web hecha en local: la publicada no lleva discos.json.
const { test, expect, preparar, abreFiltros } = require('./web.cjs');
const POR_TANDA = 15, TANDAS = 4, SEMILLA = +process.env.SEMILLA || 1;
const azar = s => () => (s = (s * 16807) % 2147483647) / 2147483647;

function combinacion(r, D, medios) {
  // se parte de un disco de verdad para que la mayoría de las combinaciones den algo
  const d = D[Math.floor(r() * D.length)], f = {}, si = p => r() < p;
  if (si(.4) && d.familias.length) f.familia = d.familias[Math.floor(r() * d.familias.length)];
  if (si(.4) && d.subgeneros.length) f.sub = d.subgeneros.slice(0, si(.3) ? 2 : 1).join(',');
  if (si(.3) && d.pais) f.pais = d.pais;
  if (si(.3) && d.medios?.length) f.medio = medios[d.medios[0]].id;
  if (si(.3) && d.nota) f.nmin = String(Math.floor(d.nota));
  if (si(.2) && d.n_resenas) f.resenas = '1';
  if (si(.15) && d.destacado) f.dest = '1';
  if (si(.5)) { f.desde = d.fecha.slice(0, 7) + '-01'; if (si(.6)) f.hasta = d.fecha.slice(0, 7) + '-28'; } else f.desde = '2025-01-01';
  if (Object.keys(f).join() === 'desde') f.hasta = f.desde.slice(0, 4) + '-12-31';      // solo «desde» puede ser justo la portada, que lleva además secciones de otras fechas
  if (si(.3)) f.orden = ['nota', 'resenas', 'fama', 'artista'][Math.floor(r() * 4)];
  return f;
}
// lo que aún no ha salido solo se enseña si se pide una fecha futura (mensaje 694)
const cumple = (d, f, medios, hoy) => (d.fecha <= hoy || f.desde > hoy) && (!f.familia || d.familias.includes(f.familia)) && (!f.sub || f.sub.split(',').some(s => d.subgeneros.includes(s))) && (!f.pais || d.pais === f.pais)
  && (!f.medio || (d.medios || []).some(i => medios[i].id === f.medio)) && (!f.nmin || (d.nota ?? -1) >= +f.nmin) && (!f.resenas || d.n_resenas > 0) && (!f.dest || !!d.destacado)
  && d.fecha >= f.desde && (!f.hasta || d.fecha <= f.hasta);

for (let tanda = 0; tanda < TANDAS; tanda++) test(`combinaciones de filtros al azar, tanda ${tanda + 1}`, async ({ page, request }) => {
  const resp = await request.get('data/discos.json'); test.skip(!resp.ok(), 'la web publicada no lleva discos.json');
  test.setTimeout(150_000);      // el motor del iPhone tarda más en cada paso
  const { discos, medios } = await resp.json(), r = azar(SEMILLA * 1000 + tanda + 1); let vacias = 0;
  await preparar(page); await page.goto('./'); const hoy = await (await page.waitForFunction(() => HOY)).jsonValue();      // sin esperar, en una máquina lenta salía vacía y la prueba contaba también lo que no ha salido (27-dic)
  for (let i = 0; i < POR_TANDA; i++) {
    const f = combinacion(r, discos, medios), url = './?' + new URLSearchParams(f), buenos = new Set(discos.filter(d => cumple(d, f, medios, hoy)).map(d => d.id)), hay = buenos.size; if (!hay) vacias++;
    // una de cada tres se abre de cero; las otras, sin recargar (como al ir atrás y adelante), con lo que la web ya tenía cargado
    if (i % 3 === 0) await page.goto(url); else await page.evaluate(u => { history.pushState(null, '', u); dispatchEvent(new PopStateEvent('popstate')); }, url);
    await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS);
    await abreFiltros(page);
    await expect.soft(page.locator('#aplicar'), url).toHaveText(new RegExp(`(^|\\D)${String(hay).replace(/\B(?=(\d{3})+$)/g, '[.,]?')}(\\D|$)`), { timeout: 8000 });
    await page.keyboard.press('Escape'); await page.waitForFunction(() => !VOLVIENDO_CAPA);      // cerrar Filtros deshace un paso del historial: el cambio de dirección de aquí abajo, hecho antes, se confundía con ese
    if (hay) {
      await expect.soft(page.locator('#contenido [data-id]').first(), url).toBeVisible();
      const vistos = await page.locator('#contenido [data-id]').evaluateAll(l => l.map(x => x.dataset.id)); expect.soft(vistos.filter(x => !buenos.has(x)), url + ': discos que no cumplen el filtro').toEqual([]);
    } else await expect.soft(page.locator('#contenido .vacio-caja'), url).toBeVisible();
  }
  expect(vacias, 'combinaciones sin discos: si son casi todas, la prueba no comprueba nada').toBeLessThan(POR_TANDA / 2);
});

test('discos al azar, buscados por su título y su artista, aparecen', async ({ page, request }) => {
  const resp = await request.get('data/discos.json'); test.skip(!resp.ok(), 'la web publicada no lleva discos.json');
  const { discos } = await resp.json(), r = azar(SEMILLA * 7919);
  await preparar(page); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS);
  for (let i = 0; i < 30; i++) {
    const d = discos[Math.floor(r() * discos.length)], q = i % 2 ? `${d.artista} ${d.titulo}` : `${d.titulo} ${d.artista}`;
    await page.evaluate(u => { history.pushState(null, '', u); dispatchEvent(new PopStateEvent('popstate')); }, './?q=' + encodeURIComponent(q));
    await expect.soft(page.locator(`#contenido [data-id="${d.id}"]`).first(), `buscar «${q}»`).toBeAttached({ timeout: 8000 });
  }
});

test('lo que se llama justo como lo que se busca sale primero', async ({ page }) => {      // N9.607: «TEN – TEN» salía detrás de 30 discos
  await preparar(page);
  for (const [q, id] of [['TEN TEN', 'ten-ten'], ['ten', 'ten-ten'], ['Weezer Weezer', 'weezer-weezer']]) {
    await page.goto('./?q=' + encodeURIComponent(q)); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS);
    await expect.poll(() => page.locator('#contenido [data-id]').evaluateAll(l => l.slice(0, 4).map(x => x.dataset.id)), q).toContain(id);
  }
});
