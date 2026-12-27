// Funciones que ninguna otra prueba usa como una persona (N9.545): el aviso de datos antiguos, importar artistas y sus novedades, y el motivo de cada parecido.
const { abrirConParecidos, test, expect, preparar, abrir } = require('./web.cjs');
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
  await preparar(page); await abrir(page, 'mejor', datos); await abrirConParecidos(page);
  const filas = page.locator('#fRelacionados .mini-tarjetas li:has(.m-artista)'); await expect(filas.first()).toBeAttached();
  expect(await filas.evaluateAll(f => f.filter(x => !x.querySelector('.motivo')?.textContent.trim()).length), 'parecidos sin motivo').toBe(0);
});

test('una semana, un mes o un día se ven sin bajar el año entero, y no falta ni sobra ninguno', async ({ page, datos }) => {
  const pedidos = []; page.on('request', r => pedidos.push(r.url()));
  await page.goto('./'); const base = await page.evaluate(() => fetch('data/base.json').then(r => r.json())), ini = base.desde_inicio, ms = Object.keys(base.meses).filter(m => m < ini.slice(0, 7)).sort();
  // un mes entero, unos días entre dos meses y el mes que está a medias en los datos de inicio
  for (const [desde, hasta] of [[ms.at(-3) + '-01', ms.at(-3) + '-28'], [ms.at(-5) + '-25', ms.at(-4) + '-05'], [ini.slice(0, 7) + '-01', ini.slice(0, 7) + '-28']]) {
    const hay = await page.evaluate(async ([d, h]) => (await Promise.all([...new Set([d.slice(0, 7), h.slice(0, 7)])].map(m => fetch(`data/mes/${m}.json`).then(r => r.json())))).flatMap(x => x.discos).filter(x => x.fecha >= d && x.fecha <= h).length, [desde, hasta]);
    pedidos.length = 0; await page.goto(`./?desde=${desde}&hasta=${hasta}`);
    await expect(page.locator('#contenido [data-id]').first()).toBeVisible();
    await expect.poll(async () => (await page.locator('.linea-tiempo small').allTextContents()).reduce((s, x) => s + +x, 0), `${desde} a ${hasta}`).toBe(hay);
    expect(pedidos.filter(u => /data\/anio\//.test(u)), `${desde} a ${hasta}: ha bajado el año entero`).toEqual([]);
  }
});

test('los meses se leen «Diciembre de 2026» y las fotos no son sellos', async ({ page, datos }) => {
  await page.goto('./?desde=2000-01-01'); const mes = page.locator('.mes-grupo span').first(); await expect(mes).toBeVisible();
  await expect(mes, '«Diciembre De 2026» (N8.3)').toHaveCSS('text-transform', 'none'); await expect(mes).not.toContainText(/ De /);
  // N9.112: el usuario las vio «demasiado pequeñas»; medidas mínimas de lo que se ve hoy
  await preparar(page); await abrir(page, 'mejor', datos); await abrirConParecidos(page);
  const parecido = page.locator('#fRelacionados .mini-tarjetas img').first(); await expect(parecido).toBeAttached();
  expect(await parecido.evaluate(i => i.getBoundingClientRect().width), 'portada de un parecido').toBeGreaterThanOrEqual(88);
});

test('al volver atrás, «Destacados» sigue puesto aunque cambien las fechas', async ({ page }) => {
  await page.goto('./?dest=1&desde=2025-03-01&hasta=2025-03-28'); await expect(page.locator('#contenido [data-id]').first()).toBeVisible();
  const ids = () => page.locator('#contenido [data-id]').evaluateAll(l => l.map(x => x.dataset.id).slice(0, 12).join()), antes = await ids();
  await page.evaluate(() => { Object.assign(estado, sinFiltros(), { desde: '2025-06-01', hasta: '2025-06-28' }); nuevoPaso(); actualizar(); });
  await expect.poll(ids).not.toBe(antes);
  await page.goBack(); await expect.poll(ids).toBe(antes); expect(new URL(page.url()).searchParams.get('dest')).toBe('1');
});

test('en enero, «Lo mejor» abre el año anterior hasta que el nuevo tiene discos', async ({ page }) => {
  await page.goto('./'); await page.locator('#secMejor').click(); await expect(page.locator('#anio')).toHaveValue(/202[6-9]/); expect(await page.evaluate(() => Object.entries(DATOS.mejores).filter(([a, m]) => m.corto && a < '2027').length)).toBe(0);
  await page.clock.setFixedTime(new Date('2027-01-01T10:00:00Z')); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS?.mejores);
  await page.evaluate(() => { DATOS.mejores['2027'] = { ...DATOS.mejores['2027'], corto: true }; }); await page.locator('#secMejor').click();      // en enero de 2027 los datos ya dirán que no es corto
  await expect(page.locator('#anio')).toHaveValue('2026'); await page.locator('#anio').selectOption('2027'); await expect(page.locator('#contenido [data-id]').first()).toBeVisible();
});
