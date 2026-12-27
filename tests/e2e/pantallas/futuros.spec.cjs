// Mensaje 694: un disco que aún no ha salido no está en los listados ni en sus números; su sitio es «Próximos» y, señalado, la página del artista, la del sello, el buscador y lo guardado.
// La cuenta se hace aparte, con los ficheros de datos
const { test, expect, preparar } = require('./web.cjs');
const lista = async (page, url) => { await page.goto(url); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa, #esqueletoLista') && document.querySelector('#contenido [data-id], #contenido .cal-dia')); };
const fechas = page => page.evaluate(() => [...document.querySelectorAll('#contenido [data-id]')].map(e => POR_ID[e.dataset.id]?.fecha).filter(f => f > HOY));
const suman = (anios, hoy, fut, k) => Object.values(anios).reduce((s, n) => s + n, 0) - Object.entries(fut).reduce((s, [f, x]) => s + (f > hoy ? x[k] || 0 : 0), 0);

for (const vista of ['rejilla', 'tabla']) test(`ningún listado enseña ni cuenta lo que no ha salido (${vista})`, async ({ page, datos }) => {
  await preparar(page, { vista }); const { base } = datos;
  for (const url of ['./?familia=metal', './?familia=metal&orden=nota', './?familia=metal&orden=artista', './?sub=thrash']) {
    await lista(page, url); const hoy = await page.evaluate(() => HOY), k = url.includes('sub=') ? 's-thrash' : 'f-metal';
    const dice = +(await page.locator('#contenido .barra-lista > .b-n').first().textContent()).replace(/\D/g, '');
    expect(dice, `${url}: el número no lleva lo anunciado`).toBe(suman(base.cuentas[k], hoy, base.futuros, k));
    for (let i = 0; i < 4; i++) { await page.evaluate(() => scrollTo(0, 1e7)); await page.waitForTimeout(150); }
    expect(await fechas(page), url).toEqual([]);
  }
});
test('la portada, Géneros y los filtros no los cuentan; la fila «Próximos» sí los lleva', async ({ page, datos }) => {
  await preparar(page); const { base } = datos; await lista(page, './'); const hoy = await page.evaluate(() => HOY), total = suman(base.anios, hoy, base.futuros, '');
  expect(await page.evaluate(() => [...document.querySelectorAll('#contenido [data-seccion]:not([data-seccion="proximos"]) [data-id]')].map(e => POR_ID[e.dataset.id].fecha).filter(f => f > HOY))).toEqual([]);
  if (Object.keys(base.futuros).some(f => f > hoy)) expect((await fechas(page)).length).toBeGreaterThan(0);
  expect(+(await page.locator('#actualizado').textContent()).match(/\d[\d.,]*/)[0].replace(/\D/g, '')).toBe(total);
  await page.locator('#abrirFiltros').click();
  const enMeses = await page.evaluate(() => [...document.querySelectorAll('#meses [data-desde]')].map(b => [b.dataset.desde, HOY]));
  expect(enMeses.length).toBeGreaterThan(12); expect(enMeses.filter(([d, h]) => d > h)).toEqual([]); await page.locator('#cerrarFiltros').click();
  await page.goto('./?generos=1'); await page.waitForSelector('.genero'); expect(+(await page.locator('[data-seccion="generos"] h2 span').last().textContent()).replace(/\D/g, '')).toBe(total);
  expect(+await page.locator('.genero[data-sub="thrash"]').getAttribute('data-n')).toBe(suman(base.cuentas['s-thrash'], hoy, base.futuros, 's-thrash'));
});
test('un disco anunciado se encuentra por su artista, su sello y el buscador, y se ve que aún no ha salido', async ({ page, datos }) => {
  await preparar(page); await lista(page, './'); const hoy = await page.evaluate(() => HOY), d = datos.inicio.discos.find(x => x.fecha > hoy && x.sello && x.titulo.length > 6); test.skip(!d, 'hoy no hay discos anunciados con sello');
  const e = encodeURIComponent, suyo = page.locator(`#contenido .tarjeta[data-id="${d.id}"]`).first();
  for (const url of [`./?artista=${e(d.artista)}`, `./?sello=${e(d.sello)}`, `./?q=${e(d.artista + ' ' + d.titulo)}`]) { await lista(page, url); await expect(suyo, url).toBeAttached(); await expect(suyo.locator('.t-futuro'), url).toHaveText(/^(Próximo|Upcoming)$/i); }
  await lista(page, './?orden=calendario'); await expect(page.locator('#contenido .t-futuro'), 'en «Próximos» lo son todos: no hace falta decirlo').toHaveCount(0);
});
test('el día que sale, entra solo en los listados', async ({ page, datos }) => {
  const hoy = datos.inicio.actualizado, d = datos.inicio.discos.find(x => x.fecha > hoy && x.subgeneros.length && x.fecha_exacta !== false); test.skip(!d, 'hoy no hay discos anunciados con género');
  await page.clock.setFixedTime(new Date(d.fecha + 'T10:00:00Z')); await preparar(page); await lista(page, `./?sub=${d.subgeneros[0]}`);
  expect(await page.evaluate(() => HOY)).toBe(d.fecha); await expect(page.locator(`#contenido [data-id="${d.id}"]`).first()).toBeAttached(); expect(await fechas(page)).toEqual([]);
});
