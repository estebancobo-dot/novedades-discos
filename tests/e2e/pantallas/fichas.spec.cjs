// La ficha de un disco y las listas de fin de año: cada disco con su hueco para la foto, y nada fuera de la pantalla.
const { test, expect, preparar, abrir } = require('./web.cjs');
const sinDesborde = page => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

test('ficha: portada a todo el ancho y fotos en los otros discos', async ({ page, datos, isMobile }) => {
  await preparar(page); await abrir(page, 'mejor', datos);
  await page.locator('#contenido [data-id]').first().click();
  const ficha = page.locator('#ficha'), otros = ficha.locator('.con-miniatura, .mini');
  await expect(ficha).toBeVisible(); await expect(ficha).not.toHaveAttribute('aria-busy', 'true'); await expect(otros.first()).toBeAttached();
  if (isMobile) expect.soft((await ficha.locator('.f-portada').boundingBox()).width, 'ancho de la portada').toBeGreaterThanOrEqual(page.viewportSize().width - 40);
  const m = await otros.evaluateAll(f => ({ n: f.length, hueco: f.filter(x => x.querySelector('.portada')).length, foto: f.filter(x => x.querySelector('.portada img')).length }));
  expect.soft(m.hueco, 'discos con sitio para la foto').toBe(m.n);
  expect.soft(m.foto, `con foto, de ${m.n}`).toBeGreaterThanOrEqual(m.n / 3);
  expect.soft(await sinDesborde(page), 'nada se sale a lo ancho').toBeLessThanOrEqual(0);
});

test('listas del año: cada disco con su hueco para la foto', async ({ page, datos }) => {
  await preparar(page); await abrir(page, 'mejor', datos);
  await page.locator('#verListas').click(); await page.locator('.lista-anual summary').first().click();
  const filas = page.locator('.lista-anual[open] li'); await expect(filas.first()).toBeVisible();
  const m = await filas.evaluateAll(f => ({ n: f.length, hueco: f.filter(x => x.querySelector('.portada')).length, foto: f.filter(x => x.querySelector('.portada img')).length }));
  expect.soft(m.hueco, 'discos con sitio para la foto').toBe(m.n);
  expect.soft(m.foto, `con foto, de ${m.n}`).toBeGreaterThanOrEqual(m.n / 3);
  expect.soft(await sinDesborde(page), 'nada se sale a lo ancho').toBeLessThanOrEqual(0);
});
