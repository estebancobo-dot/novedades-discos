// Funciones que ninguna otra prueba usa como una persona (N9.545): el aviso de datos antiguos, importar artistas y sus novedades, y el motivo de cada parecido.
const { test, expect, preparar, abrir } = require('./web.cjs');
const conInicio = (page, cambia) => page.route('**/data/inicio.json*', async r => { const resp = await r.fetch(), j = await resp.json(); Object.assign(j, cambia); await r.fulfill({ response: resp, json: j }); });

test('avisa si los datos son antiguos, y solo entonces', async ({ page, datos }, info) => {
  await conInicio(page, { aviso_datos_dias: 1, actualizado: '2020-01-10' }); await page.goto('./');
  const aviso = page.locator('.aviso-datos'); await expect(aviso).toContainText('2020');
  await expect(aviso).toContainText(info.project.name === 'movil-en' ? /Data from/ : /Datos del/);
  await expect(page.locator('#avisosLocales')).toHaveAttribute('role', 'status'); await expect(page.locator('#avisosLocales')).toHaveCSS('position', 'fixed');
  await aviso.locator('.aviso-cerrar').click(); await expect(aviso).toHaveCount(0);
  await page.unroute('**/data/inicio.json*'); await conInicio(page, { aviso_datos_dias: 100000 }); await page.reload();
  await expect(page.locator('#contenido [data-id]').first()).toBeVisible(); await expect(aviso).toHaveCount(0);
});

test('importar artistas escritos a mano, sin repetir, y ver sus discos nuevos', async ({ page, datos }) => {
  const disco = datos.inicio.discos.filter(d => d.fecha <= datos.inicio.actualizado).sort((a, b) => b.fecha.localeCompare(a.fecha))[0], antes = new Date(Date.parse(disco.fecha) - 3 * 864e5).toISOString().slice(0, 10);
  await conInicio(page, { aviso_datos_dias: 100000 });
  await page.addInitScript(d => localStorage.getItem('nd:visita') || localStorage.setItem('nd:visita', JSON.stringify(d)), antes);
  await preparar(page); await page.goto('./?milista=1');
  await page.locator('#importarArtistas summary').click();
  await page.locator('#importarTexto').fill(`1. ${disco.artista}\n- Artista Inventado Uno; Artista Inventado Dos, ${disco.artista}\n`); await page.locator('#importarBoton').click();
  await expect(page.locator('#importarEstado')).toContainText('3');
  expect(await page.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('nd:siguiendo'))).length)).toBe(3);
  await expect(page.locator('[data-seccion="siguiendo"] .chip'), 'los artistas que sigues salen aunque no haya discos guardados').toHaveCount(3);
  await page.locator('.aviso-nuevos .aviso-ver').click();
  await expect(page.locator('#contenido [data-id]').first()).toContainText(disco.artista);
});

test('cada disco parecido dice por qué se parece', async ({ page, datos }) => {
  await preparar(page); await abrir(page, 'mejor', datos); await page.locator('#contenido [data-id]').first().click();
  const filas = page.locator('#fRelacionados .f-lista li'); await expect(filas.first()).toBeAttached();
  expect(await filas.evaluateAll(f => f.filter(x => !x.querySelector('.motivo')?.textContent.trim()).length), 'parecidos sin motivo').toBe(0);
});
