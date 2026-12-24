// N9.635 (mensaje 542): cambiar de pantalla y volver, revisado línea a línea el 23-dic. Cada prueba es un fallo que tenía la web publicada.
const { test, expect, PUNTO, preparar, siguio } = require('./web.cjs');
const lista = page => page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido [data-id]') && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true');
const quieto = page => page.waitForLoadState('networkidle');
// el primer disco que asoma y a qué altura
const sitio = page => page.evaluate(() => { const c = [...document.querySelectorAll('#contenido [data-id]')].find(e => e.getBoundingClientRect().top > 120); return { id: c?.dataset.id, top: Math.round(c?.getBoundingClientRect().top), n: document.querySelectorAll('#contenido [data-id]').length }; });
const bajar = async (page, y) => { for (let i = 0; i < 12 && await page.evaluate(() => scrollY) < y - 5; i++) { await page.evaluate(a => scrollTo(0, a), y); await siguio(page); await page.waitForTimeout(150); } await quieto(page); };
const abrirDisco = async page => { await page.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta[data-id]')].find(e => { const r = e.getBoundingClientRect(); return r.top > 130 && r.bottom < innerHeight; } )?.click() ?? [...document.querySelectorAll('#contenido .tarjeta[data-id]')].find(e => e.getBoundingClientRect().top > 130).click());
  await expect(page.locator('#ficha')).toBeVisible(); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); };
const volver = async page => { const antes = page.url(); await page.goBack(); await expect.poll(() => page.url()).not.toBe(antes); };

for (const seguir of [false, true]) test(`volver a una lista larga desde la ficha y el artista${seguir ? ', después de seguirlo,' : ''} deja el mismo disco en el mismo sitio`, async ({ page }) => {
  await preparar(page); await page.goto('./?familia=country'); await lista(page); await bajar(page, 9000);
  await abrirDisco(page); await page.locator('#ficha .f-cerrar').click(); await expect(page.locator('#ficha')).toBeHidden(); await page.waitForTimeout(400); const antes = await sitio(page);
  await abrirDisco(page); await page.locator('#fichaArtista').click(); await expect(page.locator('.a-nombre')).toBeVisible(); await expect(page.locator('.a-cargando')).toHaveCount(0);
  if (seguir) await page.locator('#seguirArtista').click();
  await volver(page); await expect(page.locator('#ficha')).toBeVisible(); await volver(page); await expect(page.locator('#ficha')).toBeHidden(); await page.waitForTimeout(500);
  const despues = await sitio(page); expect(despues.id).toBe(antes.id); expect(Math.abs(despues.top - antes.top), JSON.stringify({ antes, despues })).toBeLessThanOrEqual(seguir ? 60 : 2);
});

test('de la portada a «Ver todo» y volver: el mismo sitio, sin rehacer la pantalla', async ({ page }) => {
  await preparar(page); await page.goto('./'); await lista(page); await bajar(page, 3500); const antes = await sitio(page);
  await page.evaluate(() => { window.VIEJA = document.querySelector('#contenido .tarjeta'); [...document.querySelectorAll('#contenido .ver-todo')].at(-1).click(); }); await lista(page);
  await volver(page); await page.waitForTimeout(500); const despues = await sitio(page);
  expect(await page.evaluate(() => VIEJA.isConnected)).toBe(true); expect(despues.id).toBe(antes.id); expect(Math.abs(despues.top - antes.top)).toBeLessThanOrEqual(2);
});

test('ir a otra pantalla mientras una lista espera sus datos: la nueva no queda tapada ni se rehace', async ({ page }) => {
  await page.route('**/data/**', async r => { if (/\/(genero|discos|mes|anio)[/-]|\/d\d{4}|\/20\d\d/.test(r.request().url())) await new Promise(ok => setTimeout(ok, 2500)); await r.continue().catch(() => {}); });
  await preparar(page); await page.goto('./'); await lista(page);
  await page.evaluate(() => { Object.assign(estado, { orden: 'nota', desde: '', hasta: '' }); nuevoPaso(); actualizar(); }); await expect(page.locator('#contenido')).toHaveAttribute('aria-busy', 'true');
  await page.evaluate(() => irSeccion('explorar')); await expect(page.locator('#contenido .genero').first()).toBeVisible();
  await expect(page.locator('#contenido')).not.toHaveAttribute('aria-busy', 'true'); await page.evaluate(() => { window.VIEJA = document.querySelector('#contenido .genero'); });
  await page.waitForTimeout(3200); await expect(page.locator('#esqueletoLista')).toHaveCount(0); expect(await page.evaluate(() => VIEJA.isConnected)).toBe(true);
});

test('pulsar «Seguir» no rehace las fotos del artista, y un día del calendario tampoco', async ({ page, datos, baseURL }) => {
  // (de tamaño real: la de un píxel cuenta como rota, y las rotas no se reutilizan)
  await page.route(u => u.hostname !== new URL(baseURL).hostname, r => r.request().resourceType() === 'image' ? r.fulfill({ body: '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="500"/>', contentType: 'image/svg+xml' }) : r.abort());
  const nuevas = async hacer => { await page.evaluate(() => { window.DE_ANTES = new Set(document.querySelectorAll('#contenido img')); }); await hacer(); await page.waitForTimeout(400); return page.evaluate(() => [...document.querySelectorAll('#contenido img')].filter(i => !DE_ANTES.has(i) && i.getBoundingClientRect().top < innerHeight && !i.closest('.semana:not(.calendario)')).length); };
  await preparar(page); await page.goto('./?artista=' + encodeURIComponent(datos.top[0].artista)); await expect(page.locator('.a-cargando')).toHaveCount(0); await quieto(page);
  expect(await nuevas(() => page.locator('#seguirArtista').click())).toBe(0);
  await page.goto('./?orden=calendario'); await page.locator('.cal-dia[data-dia]').first().waitFor(); await quieto(page); const url = page.url();
  expect(await nuevas(() => page.locator('.cal-dia[data-dia]').first().click())).toBe(0); expect(page.url()).toContain('dia='); await volver(page); expect(page.url()).toBe(url);
});

test('un favorito puesto desde Mi música sale en Favoritos al cerrar la ficha', async ({ page, datos }) => {
  const d = datos.inicio.discos.find(x => x.portada && x.n_resenas); await preparar(page, { guardados: { [d.id]: { a: d.artista, t: d.titulo, f: d.fecha, guardado: '2026-12-01', e: { luego: 1 } } } });
  await page.goto('./?milista=1'); await lista(page); await expect(page.locator('[data-seccion="lista-fav"]')).toHaveCount(0);
  await page.locator('[data-seccion="lista-luego"] [data-id]').first().click(); await page.locator('#ficha [data-estado="fav"], #fFavorito').first().click(); await page.locator('#ficha .f-cerrar').click();
  await expect(page.locator('[data-seccion="lista-fav"]')).toBeVisible();
});

test('el título de la pestaña dice qué pantalla es, también al entrar por un enlace y al ir de una ficha al artista', async ({ page, datos }) => {
  const a = datos.top[0].artista; await preparar(page); await page.goto('./?artista=' + encodeURIComponent(a)); await expect(page.locator('.a-cargando')).toHaveCount(0); await quieto(page); await expect(page).toHaveTitle(new RegExp(a.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
  await page.goto('./?familia=country'); await lista(page); await abrirDisco(page); const quien = await page.locator('#fichaArtista').innerText(); await page.locator('#fichaArtista').click(); await expect(page.locator('.a-cargando')).toHaveCount(0); await page.waitForTimeout(400);
  expect(await page.title()).toContain(quien.trim());
});

test('la tabla se ordena por cualquier columna sin parar la web', async ({ page }) => {
  await preparar(page, { vista: 'tabla' }); await page.goto('./?desde='); await lista(page);
  const ms = await page.evaluate(async () => { await cargarCompleto(); const r = {}; for (const [c, clave] of COLUMNAS) { const t0 = performance.now(); porClave([...DATOS.discos], clave, (x, y) => x < y ? -1 : x > y ? 1 : 0); r[c] = Math.round(performance.now() - t0); } return r; });
  for (const [c, x] of Object.entries(ms)) expect(x, JSON.stringify(ms)).toBeLessThan(700);
});

// El trabajador (sw.js), con la red cortada y al publicar
const conTrabajador = async (browser, baseURL, use) => { const { viewport, isMobile, hasTouch, userAgent } = use, c = await browser.newContext({ baseURL, viewport, isMobile, hasTouch, userAgent, locale: 'es-ES', serviceWorkers: 'allow' });
  await c.route(u => u.hostname !== new URL(baseURL).hostname, r => r.request().resourceType() === 'image' ? r.fulfill({ body: PUNTO, contentType: 'image/png', headers: { 'cache-control': 'max-age=600' } }) : r.abort()); return c; };
test('sin conexión: tras una sola visita, y después de haber abierto un filtro, la web se abre con sus discos', async ({ browser, baseURL }, info) => {
  test.skip(!/movil-es|iphone/.test(info.project.name), 'ni el idioma ni el ancho cambian el trabajador'); test.skip(info.project.name === 'iphone', 'Playwright no corta la red del trabajador en el motor del iPhone');
  const c = await conTrabajador(browser, baseURL, info.project.use), p = await c.newPage(); await p.goto('./'); await p.waitForFunction(() => navigator.serviceWorker.controller); await quieto(p); await p.waitForTimeout(1000);
  await c.setOffline(true); await p.goto('./'); await lista(p); await c.setOffline(false);
  await p.goto('./?familia=country'); await lista(p); await quieto(p); await p.waitForTimeout(500);
  await c.setOffline(true); await p.goto('./'); await lista(p); expect(await p.locator('#contenido .tarjeta').count()).toBeGreaterThan(5); await c.close();
});
test('al salir de la portada no se vuelve a pedir ninguna foto', async ({ page }) => {
  let pedidas = [], ultima = Date.now(); page.on('request', r => { if (r.resourceType() === 'image') { pedidas.push(r.url()); ultima = Date.now(); } });
  await preparar(page); await page.goto('./'); await lista(page); await quieto(page); await expect.poll(() => Date.now() - ultima, { timeout: 30000 }).toBeGreaterThan(1500);      // las de la página, ya bajadas: en una máquina lenta aún llegaban
  expect(pedidas.length).toBeGreaterThan(5); pedidas = [];
  // las fotos de mentira de la prueba se quedan en memoria y copiarlas no pide nada: se mira también que la copia no se haga en este documento, que es lo que las pedía
  expect(await page.evaluate(() => { let n = 0; const c = Node.prototype.cloneNode; Node.prototype.cloneNode = function (...a) { const x = c.apply(this, a); if (x.ownerDocument === document && x.querySelector?.('img')) n++; return x; }; guardarFoto(); Node.prototype.cloneNode = c; return n; })).toBe(0); await page.waitForTimeout(500);
  expect(pedidas).toEqual([]); expect(await page.evaluate(() => localStorage.getItem('nd:foto')?.length)).toBeGreaterThan(1000);
});

test('una lista larga no se rehace al guardar un disco: solo sale su marca: ni una tarjeta se rehace, y al quitarlo desaparece', async ({ page }) => {
  await preparar(page); await page.goto('./?familia=country'); await lista(page); await bajar(page, 4000); const antes = await sitio(page);
  await page.evaluate(() => { window.VIEJAS = [...document.querySelectorAll('#contenido .tarjeta')]; }); const marcas = page.locator('#contenido .lista-badge');
  for (const cuantas of [1, 0]) {
    await abrirDisco(page); await page.locator('#fGuardar').click(); await page.locator('#ficha .f-cerrar').click(); await expect(page.locator('#ficha')).toBeHidden(); await expect(marcas).toHaveCount(cuantas);
    expect(await page.evaluate(() => VIEJAS.every(x => x.isConnected))).toBe(true); expect((await sitio(page)).id).toBe(antes.id);
  }
  await page.evaluate(() => document.querySelector('#mas').click()); await expect.poll(() => page.evaluate(() => document.querySelectorAll('#contenido .tarjeta').length > VIEJAS.length)).toBe(true); expect(await page.evaluate(() => VIEJAS.every(x => x.isConnected))).toBe(true);
});

test('dos «atrás» seguidos, sin esperar a que se cierre la ficha: ninguno se pierde', async ({ page }) => {
  await preparar(page); await page.goto('./?orden=mejor&anio=2025'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido .ranking-disco, #contenido .tarjeta'));
  const abre = async () => { await page.locator('#contenido .tarjeta[data-id], #contenido .ranking-disco').filter({ visible: true }).first().click(); await expect(page.locator('#ficha')).toBeVisible(); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); };
  await abre(); const disco = page.url(); await page.locator('#fichaArtista').click(); await expect(page.locator('.a-nombre')).toBeVisible(); await expect(page.locator('.a-cargando')).toHaveCount(0); await abre();
  await page.evaluate(() => { addEventListener('popstate', () => history.back(), { once: true }); history.back(); });
  await expect.poll(() => page.url()).toBe(disco); await page.waitForTimeout(700); expect(page.url()).toBe(disco); await expect(page.locator('#ficha')).toBeVisible();
  await page.goBack(); await expect(page.locator('#ficha')).toBeHidden(); expect(page.url()).not.toContain('#disco');
});

test('un disco que no llegó por la red se vuelve a pedir al tocarlo otra vez', async ({ page }) => {
  await preparar(page); await page.goto('./?familia=country'); await lista(page); let corte = true, pedidos = 0;
  const id = await page.evaluate(() => DATOS.discos.find(d => d.n_resenas > 3).id);
  await page.route(`**/data/d/${id}.json`, r => { pedidos++; return corte ? r.abort() : r.continue(); });
  const pide = () => page.evaluate(i => datosDisco(i).then(x => !!x), id);
  expect(await pide()).toBe(false); corte = false; expect(await pide()).toBe(true); expect(await pide()).toBe(true); expect(pedidos).toBe(2);
});
