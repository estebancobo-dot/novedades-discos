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
  await page.goto('./?generos=sellos'); await page.locator('#sellosLista .sello-ficha').first().waitFor(); await mira('sellos');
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
  await page.goBack(); await page.locator('[data-seccion="sellos-inicio"] .ver-todo').click(); await expect(page.locator('#sellosLista .sello-ficha .mosaico img').first()).toBeAttached();
  expect(await page.locator('#sellosLista .sello-ficha').evaluateAll(l => l.slice(0, 20).filter(x => x.querySelector(':is(.mosaico, .logo-sello) img')).length), 'los primeros, con sus portadas').toBeGreaterThan(17);
  const d = datos.inicio.discos.find(x => x.sello && x.fecha <= datos.inicio.actualizado); await page.goto('./'); await listo(page); await page.goto('./#disco=' + d.id); await page.locator('#fichaSello').click(); await enSello(d.sello);
  await page.goto('./'); await listo(page); await abreBuscar(page); await page.locator('#q').fill('Nuclear Blast'); await page.locator('#sugerencias [data-sello]').first().click(); await enSello('Nuclear Blast');
});
test('N9.644 · la página de un sello: con ficha enseña sus datos y su logotipo; sin ella, o si el logotipo no llega, no deja huecos', async ({ page }) => {
  await preparar(page); await page.goto('./'); await listo(page); let ficha = null, logo = 200;
  const n = await page.locator('[data-seccion="sellos-inicio"] .sello-ficha').first().getAttribute('data-ir-sello'), clave = await page.evaluate(x => claveSello(x), n);
  await page.route('**/data/sello/*.json', r => r.fulfill({ json: ficha ? { [clave]: ficha, otro: { id: 'x', l: 'img/sellos/otro.png' } } : { otro: { id: 'x', l: 'img/sellos/otro.png', f: ['Otra persona'] } } }));
  await page.route('**/img/sellos/*', r => logo === 200 ? r.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="330" height="90"><rect width="330" height="90"/></svg>' }) : r.fulfill({ status: logo }));
  const ver = async () => { await page.goto('./'); await listo(page); await page.goto('./?sello=' + encodeURIComponent(n)); await expect(page.locator('#contenido [data-id]').first()).toBeVisible();
    return page.evaluate(() => { const c = document.querySelector('[data-seccion="sello"]'), i = c.querySelector('.p-foto'), s = document.querySelector('[data-seccion="sello-sobre"]');
      return { texto: c.textContent + (s?.textContent || ''), logo: !!i.querySelector('.logo-sello'), fotos: i.querySelectorAll('.mosaico').length, alto: i.getBoundingClientRect().height, sobra: document.documentElement.scrollWidth - innerWidth,
        vacias: [...document.querySelectorAll('#contenido dd, #contenido .parte, #contenido .semana')].filter(x => !x.textContent.trim()).length, pestanas: document.querySelectorAll('.saltos button').length }; }); };
  let r = await ver(); expect(r.logo, 'sin ficha, sus portadas').toBe(false); expect(r.fotos).toBe(1); expect(r.texto, 'nada de otro sello').not.toContain('Otra persona'); expect([r.sobra > 0, r.vacias]).toEqual([false, 0]); const alto = r.alto;
  ficha = { id: '4189cc4f-fb38-4d62-8271-dbd247585117', p: 'US', a: '1990', f: ['Ana Ejemplo'], d: 'Grupo Mundo', w: 'https://sello.example/', r: { bandcamp: 'https://sello.bandcamp.com/' }, l: 'img/sellos/uno.svg', c: 'Uno.svg', t: 'A record label.', u: 'https://en.wikipedia.org/wiki/X' };
  r = await ver(); expect(r.logo).toBe(true); for (const x of ['1990', 'Ana Ejemplo', 'Grupo Mundo', 'A record label.', 'Wikimedia Commons', 'Wikipedia']) expect(r.texto).toContain(x);
  expect(r.alto, 'el logotipo ocupa lo mismo que las portadas').toBeCloseTo(alto, 0); expect([r.sobra > 0, r.vacias]).toEqual([false, 0]); expect(r.pestanas).toBeGreaterThan(2);
  const pest = page.locator('.saltos button').nth(-2); await pest.click(); await expect(pest).toHaveAttribute('aria-current', 'true');
  await expect.poll(() => page.evaluate(() => Math.round(document.querySelector('[data-seccion="sello-sobre"] h2').getBoundingClientRect().top - document.querySelector('.saltos').getBoundingClientRect().bottom)), { message: 'la pestaña no tapa el título' }).toBeGreaterThanOrEqual(0);
  logo = 404; r = await ver(); await expect(page.locator('[data-seccion="sello"] .p-foto .mosaico'), 'si no llega, sus portadas').toBeVisible(); await expect(page.locator('[data-seccion="sello"] .logo-sello')).toHaveCount(0);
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
test('mensaje 553 · con la vista Tabla, «Muy esperados» sale en lista, con el título entero a la vista y no aplastado en columnas de 170 px', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'en el ordenador no se deslizan'); await page.addInitScript(() => localStorage.setItem('nd:vista', '"tabla"')); await preparar(page);
  await page.goto('./?orden=calendario'); await listo(page); const una = page.locator('main .rejilla.carril .tarjeta').first(); await una.waitFor();
  expect((await una.boundingBox()).width).toBeGreaterThan(page.viewportSize().width - 60);
});

// 24-dic: en Fanzine (portadas pequeñas) la lista pedía la segunda tanda antes de que llegaran todos los datos y el total se quedaba en «168+ discos» para siempre; en los demás, al bajar deprisa.
// El de un género entero sale del recuento y es el bueno desde el principio; con las fechas a mitad de mes hay que contar, y se corrige al llegar los datos.
for (const estilo of ['revista', 'vinilo', 'escenario', 'fanzine']) test(`${estilo}: el total de un género es el bueno cuando llegan todos los datos, aunque se baje antes`, async ({ page }) => {
  await page.addInitScript(e => localStorage.setItem('nd:estilo', JSON.stringify(e)), estilo); await preparar(page);
  let suelta; const espera = new Promise(r => { suelta = r; }), total = page.locator('#contenido .barra-lista > .b-n').first(), dice = async () => +(await total.textContent()).replace(/\D/g, '');
  await page.route(/data\/(inicio_resto|genero\/f-country-2025)\.json/, async r => { await espera; await r.continue(); });
  await page.goto('./?familia=country'); await expect(total).toBeAttached();
  const recuento = await page.evaluate(() => Object.values(DATOS.cuentas['f-country']).reduce((s, n) => s + n, 0)); expect(await dice()).toBe(recuento);
  const mitad = await page.evaluate(() => { const d = new Date(DATOS.desde_inicio + 'T00:00Z'); d.setUTCDate(d.getUTCDate() + 3); return d.toISOString().slice(0, 10); });
  await page.goto(`./?familia=country&desde=${mitad}`); await expect(total).toContainText('+'); await page.evaluate(() => scrollTo(0, document.body.scrollHeight)); await page.waitForTimeout(400); suelta();
  await expect(total).not.toContainText('+'); expect(await dice()).toBe(await page.evaluate(() => DATOS.discos.filter(d => pasa(d)).length));
});
