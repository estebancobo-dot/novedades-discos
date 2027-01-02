// N9.635 (mensaje 542): cambiar de pantalla y volver, revisado línea a línea el 23-dic. Cada prueba es un fallo que tenía la web publicada.
const { test, expect, fotosDeFuera, preparar, siguio } = require('./web.cjs'), { fotosLocales } = require('../fotos_locales.cjs');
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

// Mensaje 711: hasta el 27-dic se esperaba a los datos y a la foto antes de abrir (0,25 s el disco y 0,45 s el artista) y el toque parecía no hacer nada
test('al tocar un disco y su artista, su ficha está en el dibujo siguiente aunque la red no conteste', async ({ page: deSerie, baseURL, browserName, playwright }, info) => {
  // Cortar la red desde Playwright apaga la memoria del navegador, y con Chrome 161 la foto que ya se veía en la lista se volvía a pedir. En Chrome las fotos las da esta máquina (fotos_locales.cjs; en la web publicada, las suyas) y los datos
  // se paran dentro de la página: así la memoria funciona como en un móvil de verdad
  const deVerdad = browserName === 'chromium', aqui = /^http:/.test(baseURL), fotos = deVerdad && aqui && await fotosLocales({ espera: 40 }), suyo = deVerdad && await playwright.chromium.launch({ ...info.project.use.launchOptions, ...(fotos || {}).navegador });
  const { viewport, isMobile, hasTouch, userAgent, deviceScaleFactor, locale, colorScheme } = info.project.use, page = deVerdad ? await suyo.newPage({ baseURL, viewport, isMobile, hasTouch, userAgent, deviceScaleFactor, locale, colorScheme }) : deSerie;
  try {
  if (deVerdad) await page.addInitScript(() => { const pide = window.fetch; let abre; const cerrada = new Promise(r => { abre = r; }); window.CORTAR = () => { window.CORTADA = true; }; window.SOLTAR = () => { window.CORTADA = false; abre(); };
    window.fetch = async (...a) => { if (window.CORTADA && /\/data\//.test(String(a[0]?.url || a[0]))) await cerrada; return pide(...a); }; });
  else await fotosDeFuera(page, baseURL);
  await page.addInitScript(() => Object.defineProperty(navigator, 'connection', { value: { saveData: true, addEventListener() {} } }));      // con ahorro de datos no se prepara nada antes de tocar
  await preparar(page); await page.goto('./?familia=country'); await lista(page); await quieto(page);
  const sin = () => page.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta[data-portada] img')].filter(i => { const r = i.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight && !(i.complete && i.naturalWidth); }).map(i => i.currentSrc || i.src));
  await expect.poll(sin, 'las fotos de la lista, antes de cortar la red').toEqual([]);
  let soltar = () => page.evaluate(() => SOLTAR()); if (deVerdad) await page.evaluate(() => CORTAR()); else { const espera = new Promise(r => { soltar = r; }); await page.route(/\/data\/|deezer|\/portadas-/, async r => { await espera; await r.continue().catch(() => {}); }); }
  const tocar = (donde, que) => page.evaluate(async ([s, q]) => { const e = [...document.querySelectorAll(s)].find(x => { const r = x.getBoundingClientRect(); return r.width && r.top > 90 && r.bottom < innerHeight; }) || document.querySelector(s), t0 = performance.now(); e.click();
    const enseguida = !!document.querySelector(q)?.getClientRects().length; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const f = document.querySelector('#ficha'), foto = f.open && [...f.querySelectorAll('.f-portada img')].some(i => i.complete && i.naturalWidth); return { enseguida, foto, fotos: [...f.querySelectorAll('.f-portada img')].map(i => [i.className, i.src, i.complete, i.naturalWidth]), titulo: document.querySelector(q)?.textContent.trim(), artista: f.open && document.querySelector('#fichaArtista')?.textContent.trim() }; }, [donde, que]);
  const d = await tocar('#contenido .tarjeta[data-portada]', '#ficha[open] .f-titulo'); expect(d.enseguida, JSON.stringify(d)).toBe(true); expect(d.foto, `la portada de la lista ya está en la ficha: ${JSON.stringify(d.fotos)}`).toBe(true); expect(d.titulo && d.artista).toBeTruthy();
  const antes = await page.evaluate(() => { const h = document.querySelector('.f-titulo').getBoundingClientRect(); window.TITULO = [h.top, h.left]; return TITULO; });
  const a = await tocar('#fichaArtista', '#contenido .a-nombre'); expect(a.enseguida, JSON.stringify(a)).toBe(true); expect(a.titulo).toBe(d.artista);
  await volver(page); await expect(page.locator('#ficha')).toBeVisible(); await soltar();
  await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); await expect(page.locator('#ficha .f-cuerpo .parte').first()).toBeAttached();
  const despues = await page.evaluate(() => { const h = document.querySelector('.f-titulo').getBoundingClientRect(); return [h.top, h.left]; }); expect(Math.abs(despues[0] - antes[0]), 'el título no se mueve al llegar los datos').toBeLessThanOrEqual(1);
  } finally { await suyo?.close?.(); fotos?.cerrar?.(); }
});

// 27-dic: a los 1,2 s el dibujo de carga se ponía encima de los discos que ya se veían, y no se podían tocar hasta que llegaba el resto
test('al pasar a la tabla con los datos lentos, los discos que ya salen se pueden tocar', async ({ page, datos }) => {
  const total = f => Object.values(datos.base.cuentas['f-' + f] || {}).reduce((x, y) => x + y, 0), menor = Object.keys(datos.base.familias).sort((a, b) => total(a) - total(b))[0];      // los demás ya tienen sus cien filas y no esperan nada
  await page.addInitScript(() => Object.defineProperty(navigator, 'connection', { value: { saveData: true, addEventListener() {} } }));      // con ahorro de datos no llega nada por adelantado
  await preparar(page); await page.goto('./?familia=' + menor); await lista(page); await quieto(page);
  let soltar; const espera = new Promise(r => { soltar = r; }); await page.route(/\/data\/(?!d\/).*\.json/, async r => { await espera; await r.continue().catch(() => {}); });
  await page.evaluate(() => ponerVista('tabla'));
  await page.waitForTimeout(1800);
  const r = await page.evaluate(() => { const e = document.querySelector('#contenido .abre-ficha'), q = e?.getBoundingClientRect(), a = q && document.elementFromPoint(q.x + 20, q.y + q.height / 2);
    return { esperando: document.querySelector('#contenido').getAttribute('aria-busy') === 'true', tabla: !!document.querySelector('#contenido table'), tapa: a && (e.contains(a) || a.contains(e)) ? '' : a?.outerHTML.slice(0, 120) || 'nada' }; });
  soltar();
  expect(r).toEqual({ esperando: true, tabla: true, tapa: '' });
});

test('la tabla se ordena por cualquier columna sin parar la web', async ({ page }) => {
  await preparar(page, { vista: 'tabla' }); await page.goto('./?desde='); await lista(page);
  const ms = await page.evaluate(async () => { await cargarCompleto(); const r = {}; for (const [c, clave] of COLUMNAS) { const t0 = performance.now(); porClave([...DATOS.discos], clave, (x, y) => x < y ? -1 : x > y ? 1 : 0); r[c] = Math.round(performance.now() - t0); } return r; });
  for (const [c, x] of Object.entries(ms)) expect(x, JSON.stringify(ms)).toBeLessThan(700);
});

// El trabajador (sw.js), con la red cortada y al publicar
const conTrabajador = async (browser, baseURL, use) => { const { viewport, isMobile, hasTouch, userAgent } = use, c = await browser.newContext({ baseURL, viewport, isMobile, hasTouch, userAgent, locale: 'es-ES', serviceWorkers: 'allow' });
  await fotosDeFuera(c, baseURL); return c; };
test('sin conexión: tras una sola visita, y después de haber abierto un filtro, la web se abre con sus discos', async ({ browser, baseURL }, info) => {
  test.skip(!/movil-es|iphone/.test(info.project.name), 'ni el idioma ni el ancho cambian el trabajador'); test.skip(info.project.name === 'iphone', 'Playwright no corta la red del trabajador en el motor del iPhone');
  const c = await conTrabajador(browser, baseURL, info.project.use), p = await c.newPage(); await p.goto('./'); await p.waitForFunction(() => navigator.serviceWorker.controller); await quieto(p); await p.waitForTimeout(1000);
  await c.setOffline(true); await p.goto('./'); await lista(p); await c.setOffline(false);
  await p.goto('./?familia=country'); await lista(p); await quieto(p); await p.waitForTimeout(500);
  await c.setOffline(true); await p.goto('./'); await lista(p); expect(await p.locator('#contenido .tarjeta').count()).toBeGreaterThan(5); await c.close();
});
test('al salir de la portada no se vuelve a pedir ninguna foto', async ({ page }) => {
  let pedidas = [], ultima = Date.now(); page.on('request', r => { if (r.resourceType() === 'image') { pedidas.push(r.url()); ultima = Date.now(); } });
  await preparar(page); await page.goto('./'); await lista(page); await quieto(page); await page.waitForFunction(() => !RESTO_PENDIENTE); await expect.poll(() => Date.now() - ultima, { timeout: 30000 }).toBeGreaterThan(1500);      // las de la página, ya bajadas: en una máquina lenta aún llegaban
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
  // N9.706: en la lista por filas solo está en la página lo que se ve y su alrededor: al bajar y volver son las mismas tarjetas, no otras iguales
  await page.evaluate(() => scrollBy(0, 9000)); await expect.poll(() => page.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta[data-id]')].filter(x => !VIEJAS.includes(x)).length)).toBeGreaterThan(3);
  await page.evaluate(() => scrollBy(0, -9000)); await expect.poll(async () => (await sitio(page)).id).toBe(antes.id);
  expect(await page.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta[data-id]')].filter(x => { const r = x.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight && !VIEJAS.includes(x); }).length)).toBe(0);
});

test('mientras entra una ficha, lo que se toca funciona', async ({ page, isMobile }) => {      // en el móvil, el menú de abajo; en el ordenador queda tapado: el botón de guardar
  await preparar(page); await page.goto('./'); await lista(page);
  const [x, y, id] = await page.evaluate(movil => { const id = document.querySelector('#contenido .tarjeta[data-id]').dataset.id; abrirFicha(id);
    const q = [...document.querySelectorAll(movil ? '#ficha [data-destino="explorar"]' : '#fGuardar')].find(e => e.getClientRects().length).getBoundingClientRect(); return [q.x + q.width / 2, q.y + q.height / 2, id]; }, isMobile);
  await page.mouse.click(x, y); if (isMobile) await expect(page.locator('#contenido .genero').first()).toBeVisible(); else await expect.poll(() => page.evaluate(i => !!MI_LISTA[i], id)).toBe(true);
});

test('si los datos del disco llegan entre apretar y soltar, el toque no se pierde', async ({ page, isMobile }) => {      // en el iPhone se perdía: la ficha se escribía otra vez y el botón tocado ya no estaba
  await preparar(page); await page.goto('./'); await lista(page);
  const [x, y] = await page.evaluate(async movil => { const d = DATOS.discos.find(d => !d._detalle && d.portada && document.querySelector(`#contenido [data-id="${CSS.escape(d.id)}"]`)) || DATOS.discos.find(d => !d._detalle); const real = cargarDetalle;
    window.cargarDetalle = x => x === d ? new Promise(si => { window.LLEGA = () => real(x).then(si); }) : real(x); abrirFicha(d.id); await new Promise(si => setTimeout(si, 300));
    const q = [...document.querySelectorAll(movil ? '#ficha [data-destino="explorar"]' : '#fichaArtista')].find(e => e.getClientRects().length).getBoundingClientRect(); return [q.x + q.width / 2, q.y + q.height / 2]; }, isMobile);
  await page.mouse.move(x, y); await page.mouse.down(); await page.evaluate(() => LLEGA()); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); await page.mouse.up();
  await expect(page.locator(isMobile ? '#contenido .genero' : '.a-nombre').first()).toBeVisible();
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
  expect(await pide()).toBe(false); expect(pedidos).toBe(2); corte = false; expect(await pide()).toBe(true); expect(await pide()).toBe(true); expect(pedidos).toBe(3);      // cada vez que falla la conexión, un segundo intento solo
});

test('«Lo mejor»: cambiar de género, de año o a las listas cambia la pantalla una sola vez, sin cuadros grises por medio', async ({ page }) => {      // mensaje 597
  await page.route('**/data/**', async r => { await new Promise(ok => setTimeout(ok, 250)); await r.continue().catch(() => {}); });
  await preparar(page); await page.goto('./?orden=mejor'); await lista(page); await quieto(page);
  await page.evaluate(() => { window.CAMBIOS = []; const m = document.querySelector('#contenido');
    new MutationObserver(l => { if (l.some(x => x.target === m && x.addedNodes.length)) CAMBIOS.push(m.innerText.slice(0, 60)); }).observe(m, { childList: true });
    new MutationObserver(() => { if (document.querySelector('#esqueletoLista')) CAMBIOS.push('esqueleto'); }).observe(document.body, { childList: true }); });
  const anio = await page.evaluate(() => Object.keys(DATOS.mejores).filter(a => DATOS.mejores[a].n_listas && DATOS.mejores[a].tipo !== 'listas').sort().at(-1));
  for (const [que, hacer] of [['un género', () => page.locator('#familias [data-f="country"]').click()], ['otro género', () => page.locator('#familias button').nth(4).click()], ['todos', () => page.locator('#familias button').first().click()],
    ['un año', async () => { if (await page.locator('#anio').inputValue() !== anio) await page.locator('#anio').selectOption(anio); else await page.locator('#familias [data-f="country"]').click(); }],
    ['listas', () => page.locator('[data-periodo="listas"]').click()], ['listas de un género', () => page.locator('#familias button').nth(3).click()], ['todas las listas', () => page.locator('#familias button').first().click()], ['una lista', () => page.locator('[data-ir-lista]').first().click()]]) {
    await page.evaluate(() => { CAMBIOS.length = 0; }); await hacer(); await expect.poll(() => page.evaluate(() => CAMBIOS.length), que).toBeGreaterThan(0); await quieto(page); await page.waitForTimeout(400);
    expect(await page.evaluate(() => CAMBIOS), que).toHaveLength(1);
  }
});

test('el género elegido queda en el centro de su fila, se vea entero o no antes de tocarlo', async ({ page }) => {      // mensaje 597
  for (const de of ['./', './?orden=mejor', './?orden=calendario']) {
    await preparar(page); await page.goto(de); await lista(page);
    for (const i of [2, 5, 4, 0]) {
      await page.locator('#familias button').nth(i).click();
      await expect.poll(() => page.evaluate(() => { const n = document.querySelector('#familias'), b = n.querySelector('[aria-selected="true"]').getBoundingClientRect(), c = n.getBoundingClientRect(), max = n.scrollWidth - n.clientWidth;
        const fuera = Math.abs(b.left + b.width / 2 - c.left - c.width / 2); return fuera <= 2 || max <= 0 || (n.scrollLeft <= 1 && b.left + b.width / 2 < c.left + c.width / 2) || (n.scrollLeft >= max - 1 && b.left + b.width / 2 > c.left + c.width / 2); }), `${de} ${i}`).toBe(true);
    }
  }
});

test('el icono de copiar va siempre detrás de la última palabra del título, también si ocupa varias líneas', async ({ page, datos }) => {      // mensaje 597
  const l = datos.inicio.discos.filter(d => d.portada).sort((a, b) => a.titulo.length - b.titulo.length); await preparar(page);
  for (const d of [l[0], l[l.length >> 1], l.at(-1)]) {
    await page.goto('./?x=' + l.indexOf(d) + '#disco=' + encodeURIComponent(d.id)); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); await expect(page.locator('#fCopiar')).toBeVisible();
    const r = await page.evaluate(() => { const h = document.querySelector('#fichaTitulo'), t = document.createRange(); t.selectNodeContents(h); const fin = [...t.getClientRects()].at(-1), s = document.querySelector('#fCopiar svg').getBoundingClientRect();
      return { hueco: s.left - fin.right, dentro: s.top >= fin.top && s.bottom <= fin.bottom, cabe: s.right <= innerWidth }; });
    expect(r.hueco, d.titulo).toBeGreaterThan(4); expect(r.hueco, d.titulo).toBeLessThan(16); expect([r.dentro, r.cabe], d.titulo).toEqual([true, true]);
  }
});
