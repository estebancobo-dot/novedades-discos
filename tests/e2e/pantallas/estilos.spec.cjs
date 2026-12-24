// Mensaje 530: los estilos, la portada nueva, el camino a los sellos y el aviso de versión nueva.
const { test, expect, preparar, abrir, abreBuscar } = require('./web.cjs');
const AXE = require.resolve('axe-core/axe.min.js'), ESTILOS = ['revista', 'vinilo', 'escenario', 'fanzine'];
const cara = page => page.evaluate(() => { const r = getComputedStyle(document.documentElement), h = getComputedStyle(document.querySelector('.semana h2')); return [r.getPropertyValue('--fondo'), r.getPropertyValue('--acento'), r.getPropertyValue('--radio'), h.fontFamily].map(x => x.trim()).join(' · '); });
const listo = page => page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'));

test('N9.630 · cada estilo cambia colores, letra y forma, y al recargar ya está puesto antes de pintar', async ({ page }) => {
  await preparar(page); await page.goto('./'); await listo(page); await page.locator('#abrirAspecto').click(); await expect(page.locator('#aspecto')).toBeVisible();
  const vistas = new Set();
  for (const e of ESTILOS) { await page.locator(`[data-poner-estilo="${e}"]`).click(); await expect(page.locator('html')).toHaveAttribute('data-estilo', e); await expect(page.locator(`[data-poner-estilo="${e}"]`)).toHaveAttribute('aria-checked', 'true'); vistas.add(await cara(page)); }
  expect(vistas.size, [...vistas].join('\n')).toBe(4);
  await page.keyboard.press('ArrowLeft'); await expect(page.locator('html'), 'con las flechas del teclado').toHaveAttribute('data-estilo', 'escenario');
  // el primer color que tiene la página: hasta que llega la hoja de estilos (que retiene el pintado) el motor del iPhone lo da transparente
  await page.addInitScript(() => requestAnimationFrame(function mirar() { const c = document.body && getComputedStyle(document.body).backgroundColor; if (!c || c === 'rgba(0, 0, 0, 0)') return requestAnimationFrame(mirar);
    window.PRIMERO = [document.documentElement.dataset.estilo, c].join(' '); }));
  await page.reload(); await listo(page); await page.waitForFunction(() => window.PRIMERO); const primero = await page.evaluate(() => PRIMERO), ahora = await page.evaluate(() => [document.documentElement.dataset.estilo, getComputedStyle(document.body).backgroundColor].join(' '));
  expect(primero).toBe(ahora); expect(primero).toContain('escenario');
  expect(await page.evaluate(() => CLAVES_COPIA.includes('estilo')), 'la copia de seguridad lo lleva').toBe(true);
});
for (const estilo of ESTILOS) for (const tema of ['light', 'dark']) test(`N9.630 · ${estilo} en ${tema}: portada, listado, ficha, artista y sellos se leen bien (axe)`, async ({ page, datos }, info) => {
  test.skip(info.project.name !== 'movil-es' || !!process.env.URL, 'los colores no cambian con el idioma ni el tamaño'); test.slow();
  await page.addInitScript(([e, t]) => { localStorage.setItem('nd:estilo', JSON.stringify(e)); localStorage.setItem('nd:tema', JSON.stringify(t)); }, [estilo, tema]); await preparar(page);
  const mira = async donde => { if (!await page.evaluate(() => !!window.axe)) await page.addScriptTag({ path: AXE });
    expect.soft(await page.evaluate(async () => (await axe.run(document, { runOnly: { type: 'rule', values: ['color-contrast', 'target-size'] }, resultTypes: ['violations'] })).violations.flatMap(v => v.nodes.slice(0, 4).map(n => `${n.target.join(' ')} — ${(n.any[0]?.message || '').slice(0, 130)}`))), donde).toEqual([]); };
  for (const caso of ['portada', 'familia', 'mejor', 'artista']) { await abrir(page, caso, datos); await mira(caso); }
  await page.goto('./?generos=sellos'); await page.locator('.sello').first().waitFor(); await mira('sellos');
  await page.goto('./'); await listo(page); await page.goto('./#disco=' + datos.top[0].id); await page.locator('#ficha[open] .f-titulo').waitFor(); await mira('ficha');
  await page.goto('./?milista=1'); await listo(page); await page.locator('#abrirAspecto').click(); await mira('aspecto');
});
test('N9.629 · la portada abre con un disco a todo el ancho y el resto en filas que se deslizan', async ({ page, isMobile }) => {
  await preparar(page); await page.goto('./'); await listo(page);
  const r = await page.evaluate(() => { const h = document.querySelector('.protagonista .tarjeta').getBoundingClientRect(), f = [...document.querySelectorAll('.carril')]; return { ancho: h.width / innerWidth, filas: f.length, deslizan: f.filter(x => x.scrollWidth > x.clientWidth + 40).length, sobra: document.documentElement.scrollWidth - innerWidth }; });
  expect(r.ancho).toBeGreaterThan(0.85); expect(r.filas).toBeGreaterThan(3); expect(r.sobra, 'la página no se mueve de lado').toBeLessThanOrEqual(0); if (isMobile) expect(r.deslizan).toBeGreaterThan(2);
  expect(await page.evaluate(() => [...document.querySelectorAll('.rejilla .t-img .nota-caja')].length), 'la nota no tapa la foto').toBe(0);
});
test('N9.631 · a un sello se llega en dos toques desde la portada, desde la ficha y desde el buscador', async ({ page, datos }) => {
  const enSello = async n => { await expect(page.locator('#tituloPagina')).toHaveText(n); await expect(page.locator('#contenido [data-id]').first()).toBeVisible(); };
  await preparar(page); await page.goto('./'); await listo(page);
  const uno = page.locator('[data-seccion="sellos-inicio"] .sello-ficha').first(), n = await uno.getAttribute('data-ir-sello'); await expect(uno.locator('img').first()).toBeAttached(); await uno.click(); await enSello(n);
  await page.goBack(); await page.locator('[data-seccion="sellos-inicio"] .ver-todo').click(); await expect(page.locator('#sellosLista .sello .mosaico img').first()).toBeAttached();
  expect(await page.locator('#sellosLista .sello').evaluateAll(l => l.slice(0, 20).filter(x => x.querySelector('.mosaico img')).length), 'los primeros, con sus portadas').toBeGreaterThan(17);
  const d = datos.inicio.discos.find(x => x.sello && x.fecha <= datos.inicio.actualizado); await page.goto('./'); await listo(page); await page.goto('./#disco=' + d.id); await page.locator('#fichaSello').click(); await enSello(d.sello);
  await page.goto('./'); await listo(page); await abreBuscar(page); await page.locator('#q').fill('Nuclear Blast'); await page.locator('#sugerencias [data-sello]').first().click(); await enSello('Nuclear Blast');
});
test('N9.632 · dice cuándo se publicó y, si hay otra versión, lo avisa y la pone', async ({ page, baseURL }) => {
  test.skip(!!process.env.URL, 'hace falta cambiar la versión publicada');
  let hay = '2026-12-23T20:00:00Z', pagina = hay; await preparar(page);
  await page.route(u => u.href.split(/[?#]/)[0] === new URL('./', baseURL).href, async r => { const x = await r.fetch(); await r.fulfill({ response: x, body: (await x.text()).replace(/(<meta name="publicada" content=")[^"]*/, '$1' + pagina) }); });
  await page.route('**/version.json*', r => r.fulfill({ json: { publicada: hay } }));
  await page.goto('./'); await listo(page); await expect(page.locator('#publicadaPie')).toContainText('2026'); await expect(page.locator('#publicadaPie')).toContainText(/\d{1,2}:00/);
  await page.locator('#abrirAspecto').click(); await expect(page.locator('#publicada')).toBeVisible(); await page.locator('#buscarVersion').click(); await expect(page.locator('#toast')).toBeVisible(); await page.locator('#cerrarAspecto').click();
  await expect(page.locator('.aviso-version')).toHaveCount(0);
  pagina = hay = '2026-12-24T09:30:00Z'; await page.evaluate(() => { VERSION_WEB.mirada = 0; document.dispatchEvent(new Event('visibilitychange')); });
  await expect(page.locator('.aviso-version')).toBeVisible(); await Promise.all([page.waitForEvent('load'), page.locator('[data-version-nueva]').click()]); await listo(page);
  await expect(page.locator('#publicadaPie')).toContainText('24'); await page.waitForTimeout(1800); await expect(page.locator('.aviso-version')).toHaveCount(0);
});
test('«Mi música» sin nada guardado enseña discos para empezar', async ({ page }) => {
  await preparar(page); await page.goto('./?milista=1'); await expect(page.locator('[data-seccion="para-empezar"] [data-id]').nth(3)).toBeAttached();
});
test('el disco destacado de cada mes: el texto no es más alto que la portada, en los cuatro estilos', async ({ page }) => {
  await preparar(page); await page.goto('./?sello=Nuclear%20Blast'); await listo(page);
  for (const e of ['revista', 'vinilo', 'escenario', 'fanzine']) {
    await page.evaluate(x => ponerEstilo(x), e);
    await expect.poll(() => page.evaluate(() => [...document.querySelectorAll('#contenido .con-grande + .rejilla > .tarjeta:first-child')].map(t => Math.round(t.querySelector('.portada').getBoundingClientRect().top - t.getBoundingClientRect().top)).filter(d => d > 2)), { message: e }).toEqual([]);
  }
});
