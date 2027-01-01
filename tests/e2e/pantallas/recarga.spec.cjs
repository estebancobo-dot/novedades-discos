// Mensaje 506: lo que vio el usuario en su móvil y ninguna prueba miraba: la recarga (con el trabajador de la web y las fotos ya guardadas), la nitidez a la
// densidad de su pantalla (2,6; las demás pruebas van a 1), el recuadro al venir del buscador y qué discos del artista son nuestros.
const { test, expect, fotosDeFuera, abreBuscar } = require('./web.cjs');
const buscaYabre = async (page, texto, cual) => { await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'));
  await abreBuscar(page); await page.locator('#q').click(); await page.locator('#q').pressSequentially(texto, { delay: 20 }); await page.locator(cual).first().click(); };

for (const [nombre, ruta, y, volver] of [['la portada', './', 0], ['la lista a media altura', './', 2500], ['un artista', './?artista=Metallica', 0], ['una ficha', 'ficha', 0],
  ['el calendario', './?orden=calendario', 0], ['los géneros', './?generos=1', 900], ['los sellos', './?generos=sellos', 0], ['la lista a media altura', './', 2500, 'volver'], ['un género', './?familia=country', 900, 'volver'], ['una ficha', 'ficha', 0, 'volver']])
  test(`${volver ? 'volver desde otra web a' : 'recargar'} ${nombre}: lo primero que se pinta ya está en su sitio y con sus fotos`, async ({ browser, baseURL, datos }, info) => {
    test.skip(!/movil-es|escritorio/.test(info.project.name), 'ni el idioma ni el ancho cambian la recarga');
    const { viewport, isMobile, hasTouch, userAgent } = info.project.use, c = await browser.newContext({ baseURL, viewport, isMobile, hasTouch, userAgent, locale: 'es-ES', serviceWorkers: 'allow' });
    await fotosDeFuera(c, baseURL);
    const p = await c.newPage(), dir = ruta === 'ficha' ? `./#disco=${datos.inicio.discos.find(d => d.portada && d.n_resenas > 1).id}` : ruta;
    await p.goto(dir); await p.waitForFunction(() => navigator.serviceWorker.controller); await p.waitForLoadState('networkidle');
    await p.evaluate(a => scrollTo(0, a), y); await p.waitForLoadState('networkidle'); await p.waitForTimeout(500);
    // el primer requestAnimationFrame no llega hasta que el navegador puede pintar: es el primer fotograma que se ve
    await p.addInitScript(() => requestAnimationFrame(() => { const f = document.querySelector('#ficha[open]'), v = [...(f || document).querySelectorAll('img')].filter(i => { const r = i.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0 && r.width; });
      window.PRIMERO = { y: Math.round(scrollY), fotos: v.length, sinCargar: v.filter(i => !i.complete).length, rotas: v.filter(i => i.complete && !i.naturalWidth).length, cargando: !!document.querySelector('#estado, .previa, .a-cargando, #contenido [aria-busy=true]') || document.querySelector('#contenido').children.length === 0, ficha: !!f }; }));
    const antes = await p.evaluate(() => scrollY);
    // N9.615: al volver de Spotify o de una reseña la página se monta otra vez (o si el móvil había descartado la pestaña): igual que al recargar
    if (volver) { await p.goto('data:text/html,otra web'); await p.goBack({ waitUntil: 'commit' }); } else await p.reload();
    await p.waitForFunction(() => window.PRIMERO);
    const r = await p.evaluate(() => window.PRIMERO);
    expect(Math.abs(r.y - await p.evaluate(() => scrollY)), JSON.stringify(r)).toBeLessThanOrEqual(1);
    expect(Math.abs(r.y - antes), `${antes} px antes; ${await p.evaluate(() => sessionStorage.getItem('nd:y'))} guardado; el mismo sitio de la lista (el simulador de móvil cambia 8 px el alto de un botón al salir)`).toBeLessThanOrEqual(10);
    expect(r).toMatchObject({ sinCargar: 0, rotas: 0, cargando: false, ficha: ruta === 'ficha' }); if (!/sellos/.test(ruta)) expect(r.fotos).toBeGreaterThan(0);
    await c.close();
  });

// 27-dic: una foto de la fila que se desliza, a 727 px en una pantalla de 390, aún sin guardar en el móvil, retenía la recarga entera 0,9 s
test('al recargar, una foto que queda fuera por el lado no retiene la pantalla', async ({ browser, baseURL }, info) => {
  test.skip(info.project.name !== 'movil-es', 'es el móvil el que las enseña en una fila que se desliza');
  const { isMobile, hasTouch, userAgent } = info.project.use, c = await browser.newContext({ baseURL, viewport: { width: 412, height: 915 }, isMobile, hasTouch, userAgent, locale: 'es-ES', serviceWorkers: 'allow' });
  await fotosDeFuera(c, baseURL);
  const p = await c.newPage(); await p.goto('./?orden=calendario'); await p.waitForFunction(() => navigator.serviceWorker.controller); await p.waitForLoadState('networkidle'); await p.waitForTimeout(500);      // «Muy esperados» siempre se sale de la pantalla; en la portada, una semana de tres discos no
  await p.addInitScript(() => { const { get } = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'complete'), quita = HTMLLinkElement.prototype.remove;
    Object.defineProperty(HTMLImageElement.prototype, 'complete', { get() { const r = this.getBoundingClientRect(); if (r.width && r.left >= innerWidth) return false; return get.call(this); } });
    HTMLLinkElement.prototype.remove = function () { const t = /espera\.css\?(\d+)/.exec(this.href); if (t) window.ESPERO = Date.now() - t[1]; return quita.call(this); }; });
  await p.reload(); await p.waitForFunction(() => window.ESPERO !== undefined);
  const r = await p.evaluate(() => ({ espero: ESPERO, hay: [...document.querySelectorAll('#contenido img')].some(i => { const r = i.getBoundingClientRect(); return r.top < innerHeight && r.left >= innerWidth; }) }));
  expect(r.hay, 'hay fotos fuera por el lado').toBe(true); expect(r.espero, 'ms retenida (a los 900 se rinde)').toBeLessThan(850);
  await c.close();
});

test('las portadas se piden a la resolución de la pantalla', async ({ browser, baseURL }, info) => {
  test.skip(info.project.name !== 'movil-es', 'es la pantalla de 2,6 la que lo necesita');
  const c = await browser.newContext({ baseURL, viewport: { width: 412, height: 915 }, deviceScaleFactor: 2.625, isMobile: true, serviceWorkers: 'block' }), p = await c.newPage();
  await p.goto('./?anio=2025&orden=mejor'); await p.waitForFunction(() => document.querySelectorAll('#contenido .portada img').length > 8 && !document.querySelector('.previa')); await p.waitForTimeout(800);
  const r = await p.evaluate(() => [...document.querySelectorAll('#contenido .portada img')].filter(i => i.currentSrc && i.getBoundingClientRect().top < innerHeight * 2).map(i => {
    const juego = i.srcset.split(', ').map(x => x.split(' ')), hace = i.getBoundingClientRect().width * devicePixelRatio, real = u => +(/-(\d+)\.avif$/.exec(u) || /\/(\d+)x\d+-/.exec(u) || [])[1] || 0;
    return { u: i.currentSrc, da: real(i.currentSrc), mayor: Math.max(0, ...juego.map(x => real(x[0]))), hace: Math.round(hace) }; }).filter(x => x.da));
  expect(r.length, 'portadas con medida conocida').toBeGreaterThan(2);
  expect(r.filter(x => x.da < x.hace * 0.98 && x.mayor > x.da), 'estiradas teniendo una mayor').toEqual([]);
  await c.close();
});

test('al abrir un artista o un disco desde el buscador no queda ningún recuadro', async ({ page, datos }) => {
  const d = datos.inicio.discos.find(x => /^[a-z]{5,}( [a-z]+)*$/i.test(x.artista) && /^[a-z]{4,}( [a-z]+)*$/i.test(x.titulo) && x.portada);
  const recuadro = () => page.evaluate(() => { const a = document.activeElement; return a === document.body ? 'none' : getComputedStyle(a).outlineStyle; });
  await buscaYabre(page, d.artista, '#sugerencias [data-ir-artista], #sugerencias [role=option]:not([data-id])'); await expect(page.locator('.a-nombre')).toBeVisible(); expect(await recuadro()).toBe('none');
  await buscaYabre(page, `${d.titulo} ${d.artista}`, '#sugerencias [data-id]'); await expect(page.locator('#ficha')).toBeVisible(); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy'); expect(await recuadro()).toBe('none');
});

test('en la página del artista, los discos que tenemos van juntos y sin repetirse', async ({ page }) => {
  await page.goto('./?artista=Metallica'); await expect(page.locator('.toda-discografia')).toBeVisible();
  const r = await page.evaluate(() => { const s = document.querySelector('[data-seccion="artista-discos"]'), ids = [...document.querySelectorAll('#contenido .tarjeta')].map(x => x.dataset.id);
    return { titulo: s.querySelector('h2').textContent.trim(), n: s.querySelectorAll('.tarjeta').length, todas: ids.length, distintas: new Set(ids).size }; });
  expect(r.titulo).toMatch(/^(En Cara A|On Side A)/); expect(r.n).toBeGreaterThan(1); expect(r).toMatchObject({ todas: r.n, distintas: r.n });
});

// N9.633: con mala conexión la portada guardada para la recarga perdía un tamaño de más y la foto grande se bajaba otra vez
test('con mala conexión, al recargar las fotos escritas en la página no se piden otra vez', async ({ page }, info) => {
  test.skip(info.project.name !== 'movil-es', 'no depende del idioma ni del ancho');
  await page.addInitScript(() => { Object.defineProperty(navigator, 'connection', { value: { saveData: true, addEventListener() {} } });
    addEventListener('DOMContentLoaded', () => { window.ESCRITAS = [...document.querySelectorAll('.previa .tarjeta img')].map(i => [i, i.srcset]); }); });
  const pintada = () => page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'));
  await page.goto('./'); await pintada(); expect(await page.evaluate(() => ESCRITAS.length)).toBeGreaterThan(0);
  for (const vez of ['primera visita', 'recarga', 'segunda recarga']) { if (vez !== 'primera visita') { await page.reload(); await pintada(); }
    expect(await page.evaluate(() => ESCRITAS.filter(([i, s]) => !i.isConnected || i.srcset !== s).map(([i, s]) => [s, i.srcset])), vez).toEqual([]); }
});

// N9.633: si la letra propia no llega a tiempo, un título pasaba a dos líneas y en la visita siguiente la lista se movía 27 px
test('los títulos de la portada ocupan una línea, con la letra propia y con la del móvil', async ({ browser, baseURL }, info) => {
  test.skip(info.project.name === 'iphone', 'la letra no depende del motor');
  const { viewport, isMobile, hasTouch, locale } = info.project.use, altos = [];
  for (const sin of [false, true]) { const c = await browser.newContext({ baseURL, viewport, isMobile, hasTouch, locale, serviceWorkers: 'block' }); if (sin) await c.route('**/letras/*', r => r.abort());
    const p = await c.newPage(); await p.goto('./'); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'));
    altos.push(...await p.evaluate(() => [...document.querySelectorAll('#contenido > section > h2:not(.barra-lista)')].map(h => [h.innerText, Math.round(h.getBoundingClientRect().height)]))); await c.close(); }
  expect(altos.length).toBeGreaterThan(8); const una = Math.min(...altos.map(a => a[1])); expect(altos.filter(a => a[1] > una + 4)).toEqual([]);
});

// Mensaje 559: en la página del disco, al recargar, desaparecían las flechas si se había abierto desde un artista o una búsqueda (su lista se pinta después que la ficha)
for (const [desde, ruta] of [['un género', './?familia=country'], ['un artista', './?artista=Metallica'], ['una búsqueda', './?q=love'], ['la portada', './']])
  test(`la página de un disco abierto desde ${desde} es la misma al recargar, al volver de otra pantalla y con «atrás» tras recargar`, async ({ page }) => {
    const tarjetas = page.locator('#contenido .tarjeta[data-id]'), abierta = async id => { await expect(page.locator('#ficha[open]:not([aria-busy])')).toBeVisible(); if (id) await expect.poll(disco).toBe(id); };
    const disco = () => page.evaluate(() => FICHA_ABIERTA), flechas = () => page.evaluate(() => [...document.querySelectorAll('#fAnterior, #fSiguiente')].map(b => !b.disabled));
    await page.goto(ruta); await expect(tarjetas.nth(1)).toBeVisible(); await expect(page.locator('.previa')).toHaveCount(0); await page.waitForLoadState('networkidle');
    await tarjetas.nth(0).click(); await abierta(); const uno = await disco(), enUno = await flechas(); expect(enUno).toHaveLength(2); expect(enUno[1]).toBe(true);
    await page.reload(); await abierta(uno); expect(await flechas()).toEqual(enUno);
    await page.locator('#fSiguiente').click(); await expect.poll(disco).not.toBe(uno); await abierta(); const dos = await disco(), enDos = await flechas();
    await page.locator('#fichaArtista').click(); await expect(page.locator('#ficha')).toBeHidden(); await expect(page.locator('.a-nombre')).toBeVisible();
    await page.reload(); await expect(page.locator('.a-nombre')).toBeVisible(); await page[/artista=/.test(ruta) ? 'goForward' : 'goBack'](); await abierta(dos); expect(await flechas()).toEqual(enDos);      // desde su propio artista, tocar el nombre cierra el disco
    await page.locator('#fAnterior').click(); await abierta(uno);
  });
