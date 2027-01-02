// N9.706: la lista por filas (02b-lista.js), por lo que ve la persona: todo en su sitio, entero, sin moverse y con sus fotos.
const { test, expect, preparar, fotosDeFuera } = require('./web.cjs');
const FAMILIA = './?familia=country';
test.beforeEach(({ page, baseURL }) => fotosDeFuera(page, baseURL));
// Lo que se ve ahora: los discos (con su sitio), cuántos siguen sin foto o sin datos, y si la lista deja algún trozo sin nada
const ver = page => page.evaluate(() => {
  const r = x => x.getBoundingClientRect(), seve = x => { const q = r(x); return q.width && q.bottom > 0 && q.top < innerHeight; }, caja = document.querySelector('.filas'), cartas = [...caja.querySelectorAll('.renglon .tarjeta')].filter(seve);
  let y = Math.max(0, r(caja).top), hueco = 0; const fin = Math.min(innerHeight, r(caja).bottom);
  for (const f of caja.querySelectorAll('.renglon')) { const q = r(f); if (q.bottom <= y || q.top >= fin) continue; hueco = Math.max(hueco, q.top - y); y = q.bottom; }
  return { ids: cartas.map(c => c.dataset.id).filter(Boolean), tops: Object.fromEntries(cartas.filter(c => c.dataset.id).map(c => [c.dataset.id, Math.round(r(c).top)])), sinDatos: cartas.filter(c => !c.dataset.id).length,
    sinFoto: cartas.filter(c => c.hasAttribute('data-portada') && !(i => i?.complete && i.naturalWidth)(c.querySelector('img'))).length, hueco: Math.max(hueco, fin - y), alto: document.documentElement.scrollHeight };
});
const listo = page => expect.poll(async () => { const v = await ver(page); return v.ids.length && !v.sinDatos && !v.sinFoto && v.hueco < 2; }, { timeout: 15000 }).toBeTruthy();
const abrir = async (page, url = FAMILIA) => { await preparar(page); await page.goto(url); await page.waitForFunction(() => document.querySelector('.filas .renglon [data-id]')); await listo(page); };
const aMitad = async (page, parte = .5) => { await page.evaluate(p => scrollTo(0, document.documentElement.scrollHeight * p), parte); await listo(page); await page.waitForFunction(() => laLista().quieta); };
// El primer disco que se ve entero, y a qué altura
const primero = page => page.evaluate(() => { const c = [...document.querySelectorAll('.renglon [data-id]')].find(c => c.getBoundingClientRect().top > 100); return { id: c.dataset.id, top: Math.round(c.getBoundingClientRect().top) }; });
const donde = (page, id) => page.evaluate(id => { const c = document.querySelector(`.renglon [data-id="${CSS.escape(id)}"]`); return c && Math.round(c.getBoundingClientRect().top); }, id);

test('la lista mide lo mismo desde el principio, al saltar al final y al volver, y acaba en el disco más antiguo', async ({ page }) => {
  await abrir(page); const { alto } = await ver(page), pedidos = []; page.on('request', r => { const m = /f-country-(\w+)\.json/.exec(r.url()); if (m) pedidos.push(m[1]); });
  await page.evaluate(() => scrollTo(0, 1e7)); await page.evaluate(() => { const c = document.querySelector('.filas'); scrollBy(0, c.getBoundingClientRect().bottom - innerHeight); }); await listo(page);
  expect(pedidos[0], 'al saltar al final se pide primero lo del final').toBe('2025');
  const v = await ver(page), ultimo = await page.evaluate(() => { const o = DATOS.discos.filter(d => pasa(d) && d.fecha.startsWith('2025-01')); return ordenFama(o).at(-1).id; });
  expect(v.ids.at(-1)).toBe(ultimo); expect(v.alto).toBe(alto);
  await aMitad(page, .3); expect((await ver(page)).alto).toBe(alto); await page.evaluate(() => scrollTo(0, 0)); await listo(page); expect((await ver(page)).alto).toBe(alto);
});
test('todos los discos están, una vez cada uno, en su orden y con su número', async ({ page }) => {
  test.slow();
  await abrir(page); const sale = await page.evaluate(async () => {
    const ids = [], pausa = () => new Promise(r => requestAnimationFrame(() => r())), puestos = new Map();
    for (let y = 0; ; y += innerHeight * 1.8) { scrollTo(0, y); await pausa(); for (let i = 0; i < 200 && document.querySelector('.renglon .tarjeta:not([data-id])'); i++) await new Promise(r => setTimeout(r, 20));
      for (const f of document.querySelectorAll('.renglon')) { const l = [...f.querySelectorAll('[data-id]')].map(c => c.dataset.id); if (l.length) puestos.set(+f.ariaPosInSet, l); } if (y > document.documentElement.scrollHeight) break; }
    for (const [p, l] of [...puestos].sort((a, b) => a[0] - b[0])) { if (p !== ids.length + 1) return { roto: p, van: ids.length }; ids.push(...l); }
    const tocan = []; const m = new Map(); for (const d of DATOS.discos.filter(d => pasa(d))) { const k = d.fecha.slice(0, 7); m.has(k) || m.set(k, []); m.get(k).push(d); } for (const k of [...m.keys()].sort().reverse()) tocan.push(...ordenFama(m.get(k)).map(d => d.id));
    return { iguales: JSON.stringify(ids) === JSON.stringify(tocan), ids: ids.length, tocan: tocan.length, dice: +document.querySelector('.renglon').ariaSetSize, flechas: JSON.stringify(idsLista()) === JSON.stringify(ids) };
  });
  expect(sale).toEqual({ iguales: true, ids: sale.tocan, tocan: sale.tocan, dice: sale.tocan, flechas: true });
});
for (const lang of ['es', 'en']) test(`ningún texto se corta ni se pisa, en los cuatro estilos y con la letra normal y grande (${lang})`, async ({ page }, info) => {
  test.slow();  test.skip(info.project.name.startsWith('movil-e') && info.project.name !== `movil-${lang}` && info.project.name !== 'movil-estrecho', 'ya lo mira el otro idioma'); await abrir(page, `${FAMILIA}&lang=${lang}`);
  for (const estilo of ['revista', 'vinilo', 'escenario', 'fanzine']) for (const letra of ['100%', '130%']) {
    await page.evaluate(([e, l]) => { ponerEstilo(e); document.documentElement.style.textSizeAdjust = l; pintar(); }, [estilo, letra]);
    for (const parte of [0, .22, .6, .95]) {
      await aMitad(page, parte); const mal = await page.evaluate(() => {
        const r = x => x.getBoundingClientRect(), l = [...document.querySelectorAll('.renglon')], mal = [];
        l.forEach((f, i) => { const abajo = Math.max(...[...f.querySelectorAll('.tarjeta')].map(c => r(c).bottom)); if (abajo > r(f).bottom + 1) mal.push(['se sale', Math.round(abajo - r(f).bottom), f.textContent.slice(0, 60)]); if (l[i + 1] && r(l[i + 1]).top < r(f).bottom - 1) mal.push(['se pisan', f.textContent.slice(0, 60)]); });
        return mal; });
      expect.soft(mal, `${estilo} ${letra} ${parte}`).toEqual([]);
    }
  }
});
test('abrir un disco y volver deja la lista igual: mismos elementos, mismo sitio', async ({ page }) => {
  await abrir(page); await aMitad(page, .4); const a = await primero(page);
  await page.evaluate(() => { window.__antes = [...document.querySelectorAll('.renglon')]; }); await page.locator(`.renglon [data-id="${a.id}"]`).click(); await expect(page.locator('#ficha')).toHaveJSProperty('open', true); await page.waitForTimeout(400);
  await page.goBack(); await expect(page.locator('#ficha')).toHaveJSProperty('open', false); await page.waitForTimeout(400);
  expect(await donde(page, a.id)).toBe(a.top); expect(await page.evaluate(() => __antes.every(x => x.isConnected))).toBe(true); await listo(page);
});
test('pasar treinta discos con las flechas y cerrar: se ve el último', async ({ page }) => {
  await abrir(page); await aMitad(page, .1); const a = await primero(page); await page.locator(`.renglon [data-id="${a.id}"]`).click(); await expect(page.locator('#fSiguiente')).toBeVisible();
  const toca = await page.evaluate(id => idsLista()[idsLista().indexOf(id) + 30], a.id);
  for (let i = 0; i < 30; i++) { const antes = await page.evaluate(() => FICHA_ABIERTA); await page.keyboard.press('ArrowRight'); await page.waitForFunction(x => FICHA_ABIERTA !== x, antes); }
  expect(await page.evaluate(() => FICHA_ABIERTA)).toBe(toca); await page.goBack(); await expect(page.locator('#ficha')).toHaveJSProperty('open', false); await page.waitForTimeout(500);
  const top = await donde(page, toca); expect(top).toBeGreaterThan(0); expect(top).toBeLessThan(page.viewportSize().height - 40); await listo(page);
});
test('ir a un artista y volver: el mismo disco en el mismo sitio, con su foto desde el primer momento', async ({ page }) => {
  await abrir(page); await aMitad(page, .4); const a = await primero(page);
  await page.evaluate(() => irArtista(POR_ID[document.querySelector('.renglon [data-id]').dataset.id].artista)); await expect(page.locator('.a-nombre')).toBeVisible(); await page.goBack();
  await expect.poll(() => donde(page, a.id)).toBe(a.top); const v = await ver(page); expect([v.sinFoto, v.sinDatos]).toEqual([0, 0]);
});
test('recargar a mitad vuelve al mismo sitio', async ({ page }) => {
  await abrir(page); await aMitad(page, .6); const a = await primero(page); await page.waitForTimeout(300); await page.reload(); await page.waitForFunction(() => document.querySelector('.filas .renglon')); await listo(page); expect(Math.abs(await donde(page, a.id) - a.top)).toBeLessThanOrEqual(2);
});
test('girar, cambiar de estilo o agrandar la letra: el disco que se miraba sigue a la vista', async ({ page }) => {
  await abrir(page); await aMitad(page, .5); const t = page.viewportSize(), alPrincipio = () => page.evaluate(() => laLista().ancla.id), seVe = async id => { const y = await donde(page, id); return y != null && y > -page.viewportSize().height / 2 && y < page.viewportSize().height; };
  let id = await alPrincipio(); await page.setViewportSize({ width: t.height, height: t.width }); await listo(page); expect(await seVe(id), 'al girar').toBe(true); expect(await alPrincipio()).toBe(id);
  await page.setViewportSize(t); await listo(page); expect(await alPrincipio(), 'al volver a girar').toBe(id);
  for (const e of ['escenario', 'fanzine', 'vinilo', 'revista']) { await page.evaluate(e => { ponerEstilo(e); pintar(); }, e); await listo(page); expect(await seVe(id), e).toBe(true); }
  id = await alPrincipio(); await page.addStyleTag({ content: '.t-titulo, .t-artista, .t-meta { font-size: 24px !important }' }); await listo(page); expect(await seVe(id), 'letra').toBe(true);
});
test('una foto que ya se vio no vuelve a salir vacía al volver a pasar', async ({ page }) => {
  await abrir(page); const antes = await page.evaluate(() => { window.__fotos = new Map([...document.querySelectorAll('.renglon [data-id][data-portada]')].slice(0, 6).map(c => [c.dataset.id, c.querySelector('img')])); return __fotos.size; }); expect(antes).toBeGreaterThan(0);
  const vacias = await page.evaluate(async () => { const pausa = () => new Promise(r => requestAnimationFrame(() => r())); for (let y = 0; y < 15000; y += 400) { scrollTo(0, y); await pausa(); } let mal = 0;
    for (let y = 15000; y >= 0; y -= 400) { scrollTo(0, y); await pausa(); for (const [id, img] of __fotos) { const c = document.querySelector(`.renglon [data-id="${CSS.escape(id)}"]`); if (c && (c.querySelector('img') !== img || !img.complete || !img.naturalWidth)) mal++; } } return mal; });
  expect(vacias).toBe(0);
});
test('con el teclado: Fin, Inicio, página arriba y el tabulador de un disco al siguiente', async ({ page, isMobile }, info) => {
  test.skip(isMobile || info.project.name === 'iphone', 'con teclado'); await abrir(page); await page.locator('.renglon [data-id]').first().focus();
  const orden = []; for (let i = 0; i < 25; i++) { orden.push(await page.evaluate(() => document.activeElement.dataset.id)); await page.keyboard.press('Tab'); }
  expect(orden).toEqual(await page.evaluate(() => idsLista().slice(0, 25)));
  await page.keyboard.press('End'); await expect.poll(() => page.evaluate(() => document.documentElement.scrollHeight - innerHeight - scrollY)).toBeLessThan(5); expect(await page.evaluate(() => !!document.activeElement.dataset.id), 'el foco no se pierde').toBe(true);
  await page.keyboard.press('PageUp'); await page.keyboard.press('PageUp'); await listo(page); await page.keyboard.press('Home'); await expect.poll(() => page.evaluate(() => scrollY)).toBe(0); await listo(page);
});
test('sin conexión a mitad: los discos que faltan guardan su sitio y llegan al volver la conexión', async ({ page }) => {
  await abrir(page); const { alto } = await ver(page); let cortada = true; await page.route(/data\/genero\//, r => cortada ? r.abort() : r.continue());
  await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight * .7)); await expect(page.locator('#toast')).toBeVisible(); const v = await ver(page); expect(v.sinDatos).toBeGreaterThan(0); expect(v.hueco).toBeLessThan(2); expect(v.alto).toBe(alto);
  cortada = false; await page.evaluate(() => dispatchEvent(new Event('online'))); await listo(page); expect((await ver(page)).alto).toBe(alto);
});
test('lo que se guarda en Mi música se marca también en los discos que no estaban a la vista', async ({ page }) => {
  await abrir(page); const id = await page.evaluate(() => document.querySelector('.renglon [data-id]').dataset.id); await page.evaluate(() => scrollTo(0, 9000)); await listo(page);
  await page.evaluate(id => { GUARDADOS_AL_ABRIR = guardadosAhora(); const d = POR_ID[id]; MI_LISTA[id] = { a: d.artista, t: d.titulo, e: {} }; ponerMarcas(); }, id);
  await page.evaluate(() => scrollTo(0, 0)); await expect(page.locator(`.renglon [data-id="${id}"] .lista-badge`)).toBeVisible();
});
test('por mucho que se baje, la página no se llena: menos de 800 elementos parada en el móvil y 1.200 en el ordenador', async ({ page, isMobile }) => {
  await abrir(page); for (const p of [.2, .5, .9]) await aMitad(page, p); await page.waitForTimeout(400); expect(await page.evaluate(() => document.querySelectorAll('*').length)).toBeLessThan(isMobile ? 800 : 1200);
});
test('las demás familias también, y un año suelto', async ({ page }) => {
  await preparar(page); for (const q of ['metal', 'rock', 'blues', 'folk&desde=2025-01-01&hasta=2025-12-31', 'country&nmin=8']) { await page.goto('./?familia=' + q); await page.waitForFunction(() => document.querySelector('.filas .renglon [data-id]')); await listo(page); await aMitad(page, .5); await aMitad(page, 1e-9); }
});
test('al cambiar de familia la lista sale en el acto, con todo su alto, y bajar no enseña nada vacío', async ({ page }) => {
  await abrir(page); await page.evaluate(() => scrollTo(0, 0)); await page.locator('#familias [data-f="metal"]').click(); await listo(page); const { alto } = await ver(page); await page.locator('#familias [data-f="country"]').click(); await listo(page); await page.locator('#familias [data-f="metal"]').click();
  const r = await page.evaluate(async () => { const dibujo = () => new Promise(r => requestAnimationFrame(() => r())); await dibujo(); const hay = document.querySelectorAll('.renglon [data-id]').length; scrollTo(0, 900); await dibujo(); await dibujo(); return { hay, puestas: [...document.querySelectorAll('.renglon')].at(-1).getBoundingClientRect().bottom > innerHeight }; });
  expect(r.hay).toBeGreaterThan(3); expect(r.puestas).toBe(true); expect((await ver(page)).alto).toBe(alto);
});
test('al llegar los discos de un año, lo que se está viendo no se mueve y cada disco se escribe una sola vez', async ({ page }) => {
  let suelta; const llega = new Promise(f => { suelta = f; }); await page.route(/f-country-20\d\d\.json/, async r => { await llega; await r.continue(); }); await abrir(page);
  await page.evaluate(() => { const f = laLista().filas, i = f.findIndex(x => !x.ds); scrollTo(0, scrollY + document.querySelector('.filas').getBoundingClientRect().top + laLista().v.measurementsCache[i].start - 500); window.__veces = {}; const o = tarjeta; window.tarjeta = (d, ...a) => { __veces[d.id] = (__veces[d.id] || 0) + 1; return o(d, ...a); }; });
  await expect.poll(async () => (await ver(page)).sinDatos).toBeGreaterThan(0); const antes = await ver(page); suelta(); await listo(page); const d = await ver(page);
  for (const id in antes.tops) expect(d.tops[id], id).toBe(antes.tops[id]); expect(d.alto).toBe(antes.alto);
  for (let i = 0; i < 20; i++) { await page.evaluate(() => scrollBy(0, innerHeight * .8)); await page.waitForTimeout(40); } expect(Math.max(...Object.values(await page.evaluate(() => __veces)))).toBe(1);
});
// Mensaje 719: al parar tras bajar muy deprisa, lo que se ve no espera detrás de las portadas que se pasaron
test('al frenar solo bajan las portadas que se ven; después siguen las demás y ninguna se queda sin la suya', async ({ page }) => {
  await abrir(page, './?familia=metal'); const retenidas = new Set(); let abierto = false; page.on('requestfailed', r => retenidas.forEach(x => x.request() === r && retenidas.delete(x)));
  await page.route(u => /\.(avif|webp|jpe?g|png)(\?|$)/.test(u.pathname), r => { if (abierto) return r.fallback(); retenidas.add(r); });
  await page.evaluate(() => new Promise(ok => { const y0 = scrollY, t0 = performance.now(), f = t => { scrollTo({ top: y0 + 9 * (t - t0), behavior: 'instant' }); if (t - t0 < 1000) requestAnimationFrame(f); else ok(); }; requestAnimationFrame(f); }));
  const bajando = () => page.evaluate(() => { const l = [...FOTOS.enCurso].filter(i => i.de).map(i => { const r = (i.closest('.renglon') || i).getBoundingClientRect(); return i.isConnected && r.bottom > 0 && r.top < innerHeight; }); return { seVen: l.filter(x => x).length > 0, lejos: l.filter(x => !x).length }; });
  await expect.poll(bajando).toEqual({ seVen: true, lejos: 0 }); abierto = true; for (const r of retenidas) await r.fallback().catch(() => 0); await listo(page);
  await expect.poll(() => page.evaluate(() => { const L = laLista(), r = L.v.range; return L.filas.slice(r.endIndex + 1, r.endIndex + 6).every(f => L.hechas.get(f.k) && [...L.hechas.get(f.k).el.querySelectorAll('img')].every(i => i.complete && i.naturalWidth)); }), 'las que vienen').toBe(true);
  await page.evaluate(() => scrollBy({ top: -1500, behavior: 'instant' })); await listo(page);      // vuelta atrás: las que se cortaron están
});
test('si llegan discos justo cuando se acaba de saltar a otro sitio, la página se queda donde la ha dejado la persona', async ({ page }) => {
  await abrir(page); await aMitad(page, .3); const y = await page.evaluate(async () => { scrollTo(0, 0); rehacer(laLista()); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return scrollY; }); expect(y).toBe(0); await listo(page);
});
test('un año que no llega se vuelve a pedir al mover la página, sin esperar a que el navegador diga que hay conexión', async ({ page }) => {
  await abrir(page); let cortada = true; await page.route(/data\/genero\//, r => cortada ? r.fulfill({ status: 503 }) : r.continue());
  await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight * .7)); await expect(page.locator('#toast')).toBeVisible(); await page.waitForFunction(() => laLista().quieta && laLista().fallo); expect((await ver(page)).sinDatos).toBeGreaterThan(0);
  cortada = false; await page.evaluate(() => scrollBy(0, 60)); await listo(page);
});
test('las fotos que no llegaron por un corte salen al volver la conexión', async ({ page }) => {
  await abrir(page); let cortada = true; await page.route(u => /\.(avif|webp|jpe?g|png)(\?|$)/.test(u.pathname) || /data\/d\//.test(u.pathname), r => cortada ? r.abort() : r.fallback());
  const fotos = () => page.evaluate(() => [...document.querySelectorAll('.renglon .tarjeta[data-id]')].filter(x => { const r = x.getBoundingClientRect(); return r.bottom > 200 && r.top < innerHeight && POR_ID[x.dataset.id].portada; }).map(x => !!x.querySelector('img')?.naturalWidth));
  await page.evaluate(() => scrollTo(0, 30000)); await expect.poll(async () => (await fotos()).some(x => !x)).toBe(true); await page.waitForTimeout(800); cortada = false; await page.evaluate(() => dispatchEvent(new Event('online')));
  await expect.poll(async () => { const l = await fotos(); return l.length > 1 && l.every(x => x); }).toBe(true);
});
