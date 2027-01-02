// Cada pantalla con discos, en las cuatro formas de ver: cómo queda, no solo que esté. Cada proyecto (idioma y tamaño) lo repite entero.
const { test, expect, CASOS, preparar, abrir, abreLinea, siguio } = require('./web.cjs');
const VISTAS = ['rejilla', 'grande', 'lista', 'tabla'];

for (const caso of Object.keys(CASOS)) test(`${caso}: se ve bien en las cuatro vistas`, async ({ page, datos, isMobile }, info) => {
  const guardados = caso === 'mi_musica' ? Object.fromEntries(datos.top.slice(0, 6).map((d, i) => [d.id, { a: d.artista, t: d.titulo, f: d.fecha, guardado: '2026-12-01', e: { [['luego', 'fav', 'escuchado'][i % 3]]: 1 } }])) : null;
  await preparar(page, { guardados }); await abrir(page, caso, datos);
  const contenido = page.locator('#contenido'), ancho = await contenido.evaluate(m => m.clientWidth - parseFloat(getComputedStyle(m).paddingLeft) * 2);
  for (const vista of VISTAS) await test.step(vista, async () => {
    const lista = page.locator(':is(#contenido, #mandos) [data-vista-sel]:visible').first(), movil = await page.evaluate(() => innerWidth < 760);      // N9.597: en el móvil, un botón con la lista del teléfono
    const boton = movil ? page.locator(':is(#contenido, #mandos) .vista-sel:not(.orden-sel):visible').first() : contenido.locator(`[data-vista="${vista}"]`).first();
    if (await contenido.locator('[data-id]').count() > 1) await expect.soft(boton, `${vista}: hay botones de vista`).toBeVisible();
    if (!await boton.isVisible()) return;
    if (movil) { await lista.selectOption(vista); await expect(lista).toHaveValue(vista); } else { await boton.click(); await expect(boton).toHaveAttribute('aria-pressed', 'true'); }
    await page.evaluate(() => scrollTo(0, 0));
    const m = await page.evaluate(() => {
      const c = document.querySelector('#contenido'), r = x => x.getBoundingClientRect(), ve = x => x.getClientRects().length;
      const discos = [...c.querySelectorAll('.tarjeta, .ranking-disco, .tabla-discos tbody tr, .discografia li')].filter(ve), barra = c.querySelector('.barra-lista'), botones = [...document.querySelectorAll(':is(#contenido, #mandos) :is(.vista-sel, .vistas-lista)')].find(ve);
      const n = c.querySelector('.barra-lista > .b-n'), reales = DATOS.discos.filter(d => pasa(d)).length;
      const primero = discos.find(d => d.closest('section') === botones.closest('section')), arriba = discos[0];      // N9.629: lo primero que se ve de un género o un sello son sus mejores discos; la lista entera va debajo
      return { discos: discos.length, fotos: [...new Set(discos.filter(d => !d.closest('.carril, .protagonista') && !d.matches('.ranking-lista > li:first-child *, .con-grande + .rejilla > :first-child')).map(d => Math.round(d.querySelector('.portada')?.getBoundingClientRect().width || 0)))], ancho: scrollX + document.documentElement.scrollWidth - innerWidth,
        barra: barra ? Math.round(r(barra).height) : 0, cortado: barra ? [...barra.children].filter(x => !x.matches('.orden-vista, .vista-sel') && x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).display !== 'inline').length : 0,
        invade: primero ? Math.max(0, Math.round(r(botones).bottom - r(primero).top)) : 0, antes: arriba ? Math.round(r(arriba).top / Math.max(innerHeight, innerWidth < 760 && /iPhone/.test(navigator.userAgent) ? 762 : 0) * 100) : 0,
        dice: n && !n.textContent.includes('+') ? +n.textContent.replace(/\D/g, '') : null, reales,
        grises: discos.filter(d => { const i = d.dataset.id || d.querySelector('[data-id]')?.dataset.id; return POR_ID[i]?.portada && d.querySelector('.portada') && !d.querySelector('.portada img'); }).length };
    });      // «antes»: sobre los 762 px del Pixel; Safari enseña 664 del iPhone con sus barras y los recupera al bajar
    expect.soft(m.discos, `${vista}: hay discos`).toBeGreaterThan(0);
    expect.soft(m.ancho, `${vista}: nada se sale a lo ancho`).toBeLessThanOrEqual(0);
    expect.soft(m.grises, `${vista}: discos con foto que salen en gris`).toBe(0);
    expect.soft(m.invade, `${vista}: los botones se meten en los discos (px)`).toBe(0);
    expect.soft(m.cortado, `${vista}: textos cortados en la fila de los botones`).toBe(0);
    if (m.dice !== null) expect.soft(m.dice, `${vista}: el número de discos que dice`).toBeGreaterThanOrEqual(m.reales);
    if (isMobile) {
      // N9.629: los destacados (a todo el ancho, el del mes) y los de las filas que se deslizan tienen su propio tamaño: estilos.spec.cjs
      const toca = { rejilla: (ancho - 12) / 2, grande: ancho, lista: 88, tabla: 44 }[vista];
      for (const w of m.fotos) expect.soft(Math.abs(w - toca), `${vista}: la foto mide ${w} px y toca ${Math.round(toca)}`).toBeLessThanOrEqual(3);
      expect.soft(m.barra, `${vista}: alto de la fila de los botones`).toBeLessThanOrEqual(56);
      if (CASOS[caso][2] !== false && info.project.name !== 'movil-estrecho') expect.soft(m.antes, `${vista}: % de pantalla antes del primer disco`).toBeLessThanOrEqual(CASOS[caso][2] || 48);
    }
  });
});

// N9.645 (mensaje 547): qué enseña cada vista (docs/web.md), en todas las pantallas con listado; y que se lea: el n.º 1 de «Lo mejor» era oscuro sobre oscuro en Grande y Lista
for (const caso of ['portada', 'familia', 'mejor', 'buscar', 'artista']) test(`N9.645 · ${caso}: cada vista enseña lo suyo y se lee`, async ({ page, datos }) => {
  await preparar(page); await abrir(page, caso, datos);
  for (const vista of VISTAS) await test.step(vista, async () => {
    await page.evaluate(v => ponerVista(v), vista); await expect.poll(() => page.evaluate(() => VISTA)).toBe(vista); await page.evaluate(() => scrollTo(0, 0));
    const r = await page.evaluate(v => { const ve = (x, s) => [...x.querySelectorAll(s)].some(e => e.getClientRects().length && e.textContent.trim()), mal = [], di = (d, x) => mal.push(`${d.artista} – ${d.titulo}: ${x}`); let n = 0;
      for (const x of document.querySelectorAll('#contenido .tarjeta, #contenido .ranking-disco, #contenido .tabla-discos tbody tr')) { const d = POR_ID[x.dataset.id || x.querySelector('[data-id]')?.dataset.id]; if (!d || !x.getClientRects().length) continue; n++;
        if (!ve(x, '.t-titulo, .r-titulo, .c-disco') || !estado.artista && !ve(x, '.t-artista, .r-artista, .c-artista')) di(d, 'sin título o artista');
        if (d.nota != null && !ve(x, '.nota-caja')) di(d, 'sin su nota');
        if (x.matches('tr')) { if (innerWidth > 1000) { if (d.sello && !ve(x, '.c-sello')) di(d, 'sin sello'); if (d.pais && !ve(x, '.c-pais')) di(d, 'sin país'); if (d.n_resenas && !ve(x, '.c-resenas')) di(d, 'sin reseñas'); } continue; }
        if (v === 'tabla') continue;
        const mas = ve(x, '.t-sello, .t-estilo, .t-cita:not(.h-cita)');
        if (v === 'rejilla') { if (mas) di(d, 'enseña de más'); continue; }
        if ((d.sello || d.pais) && !ve(x, '.t-sello')) di(d, 'sin sello ni país'); if (d.cita?.f && !ve(x, '.t-cita')) di(d, 'sin la frase');
        const l = [...x.querySelectorAll('.t-texto > *, .r-texto > *')].map(e => e.getBoundingClientRect()).filter(q => q.height); for (let i = 1; i < l.length; i++) if (l[i].top - l[i - 1].bottom > 12) di(d, `hueco de ${Math.round(l[i].top - l[i - 1].bottom)} px`); }
      return { n, mal: mal.slice(0, 6), sobra: document.documentElement.scrollWidth - innerWidth }; }, vista);
    expect.soft(r.n, `${vista}: hay discos`).toBeGreaterThan(0); expect.soft(r.mal, vista).toEqual([]); expect.soft(r.sobra, `${vista}: nada se sale`).toBeLessThanOrEqual(0);
    if (!await page.evaluate(() => !!window.axe)) await page.addScriptTag({ path: require.resolve('axe-core/axe.min.js') });
    expect.soft(await page.evaluate(async () => (await axe.run('#contenido', { runOnly: ['color-contrast'], resultTypes: ['violations'] })).violations.flatMap(v => v.nodes.slice(0, 4).map(n => n.target.join(' ')))), `${vista}: se lee`).toEqual([]);
  });
});
test('N9.645 · la tabla de «Lo mejor» se ordena por cualquier columna y vuelve a su orden', async ({ page, datos }) => {
  await preparar(page); await abrir(page, 'mejor', datos); await page.evaluate(() => ponerVista('tabla'));
  const puestos = () => page.locator('.c-puesto:is(td)').allTextContents().then(l => l.slice(0, 20).map(Number)), uno = Array.from({ length: 20 }, (_, i) => i + 1);
  await expect.poll(puestos).toEqual(uno); await page.locator('th [data-col="nota"]').click(); await expect(page.locator('th.c-nota')).toHaveAttribute('aria-sort', 'descending');
  const notas = (await page.locator('td.c-nota').allTextContents()).slice(0, 20).map(x => parseFloat(x.replace(',', '.'))); expect(notas).toEqual([...notas].sort((a, b) => b - a));
  await page.locator('th [data-col="puesto"]').click(); await expect.poll(puestos).toEqual(uno);
});

// mensaje 672: N9.564 dejaba solo la fila del buscador; desde el fondo de una lista de años no se podía cambiar de género ni quitar un filtro
// mensaje 680: volvía de golpe (97 px con subir 8). Mensaje 696: la fila que se dejaba fija también se esconde; al bajar no queda nada tapando la lista, en ningún tamaño
test('al bajar se esconde la cabecera entera y, al subir, vuelve pegada al dedo', async ({ page, datos, isMobile }) => {
  await preparar(page);
  for (const caso of ['portada', 'familia', 'mejor']) await test.step(caso, async () => {
    await abrir(page, caso, datos); const fila = page.locator('.cab-fila');
    await page.evaluate(() => scrollTo(0, 900)); await expect(fila, `${caso}: al bajar se esconde`).not.toBeInViewport();
    expect(await page.evaluate(() => Math.round(document.querySelector('.cab').getBoundingClientRect().bottom)), `${caso}: no queda nada fijo`).toBeLessThanOrEqual(0);
    const pasos = await page.evaluate(async () => { const c = document.querySelector('.cab'), o = [], cuadro = () => new Promise(requestAnimationFrame); dispatchEvent(new Event('touchstart')); await cuadro(); let a = c.getBoundingClientRect().bottom; for (let i = 0; i < 6; i++) { scrollBy(0, -4); await cuadro(); await cuadro(); const b = c.getBoundingClientRect().bottom; o.push(Math.round(b - a)); a = b; } dispatchEvent(new Event('touchend')); return o; });
    expect(Math.max(...pasos), `${caso}: baja lo que el dedo (${pasos})`).toBeLessThanOrEqual(9); expect(pasos.reduce((x, y) => x + y), `${caso}: y no se queda atrás (${pasos})`).toBeGreaterThanOrEqual(20);
    await page.evaluate(async () => { for (let i = 1; i <= 40; i++) { scrollBy(0, -3); await new Promise(r => requestAnimationFrame(r)); } }); await expect(fila, `${caso}: al subir despacio vuelve`).toBeInViewport({ ratio: 1 });
    await expect(page.locator('#familias'), `${caso}: con los géneros`).toBeInViewport(); if (isMobile) await expect(page.locator('#mandos .vista-sel:not(.orden-sel)'), `${caso}: y la vista, a mano`).toBeInViewport();
    if (isMobile) expect((await page.locator('.cab').boundingBox()).height, `${caso}: sin tapar más de la quinta parte`).toBeLessThanOrEqual(96);
  });
});

// N9.597 (mensaje 507): la cabecera era un tercio de la pantalla y tenía 26 cosas que tocar
test('en el móvil, la cabecera son dos filas y el primer disco empieza arriba', async ({ page, datos, isMobile }, info) => {
  test.skip(!isMobile, 'solo el móvil');
  await preparar(page);
  for (const [caso, tope] of [['portada', 165], ['familia', 155], ['todas', 200], ['genero', 330], ['mejor', 215]]) await test.step(caso, async () => {
    await abrir(page, caso, datos); await page.evaluate(() => scrollTo(0, 0));
    const r = await page.evaluate(() => { const ve = x => { const q = x.getBoundingClientRect(); return q.width > 1 && q.height > 1 && q.top < innerHeight && q.bottom > 0 && q.left < innerWidth && q.right > 0; }, primero = [...document.querySelectorAll('#contenido [data-id] .portada')].find(ve).getBoundingClientRect().top;
      return { primero: Math.round(primero), mandos: [...document.querySelectorAll('.cab button, .cab a, .cab select, .cab input, #contenido button, #contenido select, #contenido input')].filter(x => ve(x) && !x.closest('[data-id]') && x.getBoundingClientRect().bottom <= primero).length }; });
    expect.soft(r.primero, `${caso}: altura del primer disco`).toBeLessThanOrEqual(tope); expect.soft(r.mandos, `${caso}: cosas que tocar encima de los discos`).toBeLessThanOrEqual(caso === 'mejor' ? 15 : 14);      // (Lo mejor: también las listas del año, N9.643)
  });
  await abrir(page, 'portada', datos); await page.locator('#abrirFiltros').click(); await abreLinea(page, '#rapidosPanel'); await page.locator('#rapidosPanel [data-rapido="30"]').click(); await page.locator('#aplicar').click();
  await expect.poll(() => page.evaluate(() => [estado.desde, estado.hasta].join())).toBe(await page.evaluate(() => rangosRapidos().find(r => r[0] === '30').slice(1).join())); await expect(page.locator('.periodo .semana-txt')).toContainText('30');
});

test('al llegar los datos, la portada ya escrita en la página no se mueve', async ({ page }) => {
  let soltar; const espera = new Promise(r => { soltar = r; });
  await page.route('**/data/inicio.json*', async r => { await espera; await r.fallback(); });
  await page.goto('./');
  const primera = async s => page.locator(s).first().evaluate(async t => { await document.fonts.ready; const r = t.getBoundingClientRect(); return { y: r.top, ancho: r.width }; });
  const antes = await primera('.previa .tarjeta'); soltar();
  await page.waitForFunction(() => !document.querySelector('.previa') && document.querySelector('#contenido .tarjeta'));
  const luego = await primera('#contenido .tarjeta');
  expect(Math.abs(luego.y - antes.y), `de ${antes.y} a ${luego.y}`).toBeLessThanOrEqual(4); expect(luego.ancho).toBeCloseTo(antes.ancho, 0);
});

// N9.587: la página se escribe el día de los datos y se abre cualquier otro. Al día siguiente sale un disco, se cuela en la semana y antes se rehacían todas las fotos
test('abierta días después de los datos, la portada escrita ya es la de ese día y ninguna foto se vuelve a crear', async ({ page }) => {
  const hoy = (await (await page.request.get('data/inicio.json')).json()).actualizado;
  for (const mas of [0, 1, 2, 3, 6]) await test.step(`${mas} días después`, async () => {
    const dia = new Date(`${hoy}T12:00:00`); dia.setDate(dia.getDate() + mas); await page.clock.setFixedTime(dia);
    let soltar; const espera = new Promise(r => { soltar = r; });
    await page.unrouteAll({ behavior: 'ignoreErrors' }); await page.route('**/data/inicio.json*', async r => { await espera; await r.fallback(); });
    await page.goto('./'); await page.evaluate(() => localStorage.clear()); await page.goto('about:blank'); await page.goto('./');
    const ids = await page.evaluate(() => [...document.querySelectorAll('.previa .tarjeta')].map(t => { const i = t.querySelector('img'); if (i) i.deAntes = true; return t.dataset.id; }));
    const sinFoto = await page.evaluate(() => [...document.querySelectorAll('.previa .tarjeta')].filter(t => !t.querySelector('img')).map(t => t.dataset.id));
    expect(ids.length).toBeGreaterThan(0); soltar();
    await page.waitForFunction(() => !document.querySelector('.previa') && document.querySelector('#contenido .tarjeta'));
    const luego = await page.evaluate(n => [...document.querySelectorAll('#contenido [data-seccion="semana"] .tarjeta')].slice(0, n).map(t => ({ id: t.dataset.id, misma: t.querySelector('img')?.deAntes ?? null })), ids.length);
    expect(luego.map(x => x.id)).toEqual(ids); expect(luego.filter(x => !x.misma).map(x => x.id), 'fotos creadas otra vez').toEqual(sinFoto);
  });
});

test('la leyenda enseña cada marca junto a su explicación', async ({ page }) => {
  await preparar(page); await page.goto('./'); await page.locator('.abre-leyenda').first().click();
  const fuera = await page.locator('#leyenda dt').evaluateAll(l => l.flatMap(dt => { const c = dt.getBoundingClientRect(); return [...dt.children].filter(e => { const r = e.getBoundingClientRect(); return r.width < 8 || r.height < 6 || r.top < c.top - 1 || r.bottom > c.bottom + 1 || r.left < c.left - 1 || r.right > c.right + 1; }).map(e => e.className); }));
  expect(fuera).toEqual([]);
});

test('al recargar, una foto que falla antes de que llegue el código no da error y se vuelve a pedir', async ({ page }) => {
  await page.goto('./'); await expect(page.locator('#contenido [data-seccion="semana"] img').first()).toBeAttached();
  await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa')); await page.evaluate(() => guardarFoto());
  let sueltos = false; const pedidas = {};
  await page.route(/\.(webp|jpg|avif)(\?|$)/, r => { const u = r.request().url(); pedidas[u] = (pedidas[u] || 0) + 1; return sueltos ? r.fallback() : r.abort(); });
  await page.route(/js\/01-base\.js/, async r => { await new Promise(s => setTimeout(s, 700)); sueltos = true; await r.fallback(); });
  await page.reload(); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'));
  await expect.poll(() => page.locator('#contenido [data-seccion="semana"] img').evaluateAll(l => l.length > 0 && l.every(i => i.getAttribute('onerror')))).toBe(true);
  expect(Object.keys(pedidas).length, 'se pidió alguna foto antes del código').toBeGreaterThan(0);
});

// N9.611 (mensaje 517): «Favorito» y «Un disco por artista» salían cortados por el borde, el texto del buscador también, y la portada de la ficha recortada. Las
// únicas filas que se deslizan a propósito son los géneros (se difuminan), los accesos directos, las fotos de artistas parecidos y, desde N9.629, las filas de la portada (enseñan un trozo de la siguiente para que se vea que siguen).
const cortados = page => page.evaluate(() => {
  const raiz = document.querySelector('dialog[open]') || document, malos = [];
  for (const e of raiz.querySelectorAll('button, a, select, label, input')) {
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2 || r.left >= innerWidth || r.right <= 0 || !e.checkVisibility() || e.closest('.familias, .saltos, .a-pares, .carril, .lista-notas, .mini-tarjetas, .resenas, .g-saltos')) continue;
    if (r.right > innerWidth + 1 || r.left < -1) malos.push(`${(e.textContent || e.id).trim().slice(0, 30)} (${Math.round(r.left)} a ${Math.round(r.right)} de ${innerWidth})`);
  }
  const c = document.createElement('canvas').getContext('2d'), noCabe = (e, texto) => { const s = getComputedStyle(e); c.font = s.font; return c.measureText(texto).width > e.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight); };
  const q = document.querySelector('#q');
  if (q.checkVisibility() && noCabe(q, q.placeholder)) malos.push('el texto del buscador');
  for (const e of raiz.querySelectorAll('select')) if (e.checkVisibility() && getComputedStyle(e).opacity !== '0' && noCabe(e, e.selectedOptions[0]?.textContent || '')) malos.push('desplegable: ' + e.selectedOptions[0].textContent);
  return malos;
});
test('ningún botón ni texto de ayuda sale cortado por el borde', async ({ page, datos }) => {
  await preparar(page);
  for (const caso of ['portada', 'familia', 'genero', 'mejor', 'calendario', 'mi_musica', 'artista']) await test.step(caso, async () => { await abrir(page, caso, datos); expect.soft(await cortados(page), caso).toEqual([]); });
  await abrir(page, 'mejor', datos); await page.locator('[data-periodo="mes"]').click(); expect.soft(await cortados(page), 'lo mejor del mes').toEqual([]);
  await page.locator('#contenido [data-id]').first().click(); const foto = page.locator('#ficha .f-portada'); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true');
  expect.soft(await cortados(page), 'ficha').toEqual([]);
  const { width, height } = await foto.boundingBox(); expect.soft(Math.abs(width - height), 'la portada de la ficha es cuadrada: se ve entera').toBeLessThanOrEqual(2);
});
test('el número de discos de un título no toca el botón de al lado', async ({ page, datos }) => {
  await preparar(page);
  for (const caso of ['familia', 'genero', 'calendario', 'artista']) await test.step(caso, async () => { await abrir(page, caso, datos);
    const pegados = await page.evaluate(() => [...document.querySelectorAll('main h2.barra-lista')].flatMap(h => { const v = [...h.children].filter(x => x.checkVisibility()).map(x => [x.textContent.trim(), x.getBoundingClientRect()]);
      return v.slice(1).filter(([, r], i) => /^\d+$/.test(v[i][0]) && Math.abs(r.top - v[i][1].top) < 20 && r.left - v[i][1].right < 6).map(() => h.textContent.trim().slice(0, 20)); }));
    expect.soft(pegados, caso).toEqual([]); });
});

// N9.635 (mensaje 536): cada tanda volvía a escribir la lista entera para quedarse con lo nuevo; con la portada, 10 parones de 300 ms en una bajada
for (const [nombre, ruta, vista] of [['la portada', './'], ['todas las fechas', './?desde=2025-01-01'], ['un subgénero', './?sub=indie-rock'], ['por nota', './?orden=nota'], ['un mes por días', './?desde=2026-11-01&hasta=2026-11-30'], ['la tabla', './?desde=2026-01-01', 'tabla']])
  test(`al bajar por ${nombre} solo se escribe lo que se añade`, async ({ page }, info) => {
    test.skip(!/^(movil-es|escritorio)$/.test(info.project.name), 'ni el idioma ni el motor cambian lo que se escribe');
    if (vista) await page.addInitScript(v => localStorage.setItem('nd:vista', JSON.stringify(v)), vista);
    await page.goto(ruta); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#mas, .hueco')); await page.waitForLoadState('networkidle');
    const r = await page.evaluate(async () => {
      const ids = () => { const l = [], ver = n => { for (const e of n.querySelectorAll('img, .vacia')) if (e.tagName === 'IMG' || !e.parentNode.querySelector('img')) l.push(e.closest('[data-id], tr')); for (const t of n.querySelectorAll('template')) ver(t.content); }; ver(document.querySelector('#contenido')); return l; };
      observadorMas?.disconnect(); await cargarResto(true); await avanzarPerezosa(6); const original = portadaHTML, pasos = [];
      for (let i = 0; i < 5 && (SIN_ESCRIBIR.length || document.querySelector('#mas')); i++) { if (!SIN_ESCRIBIR.length) { pintarMas(); observadorMas?.disconnect(); } const antes = new Set(ids()); let escritas = 0; window.portadaHTML = (...a) => { escritas++; return original(...a); };
        if (SIN_ESCRIBIR.length) escribirHueco(0, false); else pintarMas(); observadorMas?.disconnect(); window.portadaHTML = original; const ahora = ids(), quedan = new Set(ahora); pasos.push({ escritas, nuevas: ahora.filter(e => !antes.has(e)).length, quitadas: [...antes].filter(e => !quedan.has(e)).length }); }
      const todos = [...document.querySelectorAll('#contenido [data-seccion="resultados"] .tarjeta, #contenido [data-seccion="orden"] .tarjeta, #contenido [data-seccion="dia"] .tarjeta, #contenido tbody button[data-id]')].map(e => e.dataset.id);
      return { pasos, repetidos: todos.length - new Set(todos).size }; });
    expect(r.pasos.length).toBeGreaterThan(1); expect(r.repetidos).toBe(0);
    for (const p of r.pasos) { expect(p.nuevas, JSON.stringify(r)).toBeGreaterThan(0); expect(p.escritas, JSON.stringify(r)).toBe(p.nuevas); expect(p.quitadas, JSON.stringify(r)).toBe(0); }
  });

// 2-ene: al escribirse el último trozo que quedaba por encima de lo que se mira, el disco que se veía se iba 281 px; al escribirse el último de abajo, 509. Sin la sujeción del navegador (`overflow-anchor`): no siempre
// actúa y algunos iPhone no la tienen
for (const [nombre, ruta] of [['un subgénero', './?sub=indie-rock'], ['otro subgénero', './?sub=indie-folk']]) for (const lado of ['encima', 'debajo'])
  test(`${nombre}: lo que se escribe por ${lado} no mueve lo que se está viendo`, async ({ page }) => {
    await page.route(/data\/genero\/.*-20\d\d\.json/, () => {}); await preparar(page, { vista: 'rejilla' }); await page.goto(ruta); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && SIN_ESCRIBIR.length > 5);
    await page.addStyleTag({ content: '* { overflow-anchor: none !important; }' });
    const r = await page.evaluate(async encima => {
      const dibujo = () => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok))); window.alVagar = () => 0; await dibujo();
      scrollTo({ top: scrollY + SIN_ESCRIBIR[SIN_ESCRIBIR.length - (encima ? 1 : 5)].getBoundingClientRect().top - 300, behavior: 'instant' }); rellenar(); await dibujo();
      const e = [...document.querySelectorAll('#contenido .tarjeta')].find(x => { const q = x.getBoundingClientRect(); return q.top >= 0 && q.height; }), donde = () => e.getBoundingClientRect().top, y = donde(), pasos = [];
      while (encima ? primerHueco(0) > 0 : SIN_ESCRIBIR[primerHueco(0)]) { const i = primerHueco(0); escribirHueco(encima ? i - 1 : i, encima); await dibujo(); pasos.push(Math.round(donde() - y)); } return pasos; }, lado === 'encima');
    expect(r.length, 'había trozos por ese lado').toBeGreaterThan(1); expect(Math.max(...r.map(Math.abs)), `px que se mueve, trozo a trozo: ${r}`).toBeLessThanOrEqual(2);
  });

// Todas las listas en las cuatro vistas: se mira la mitad, el final y el principio, y se escribe lo de encima y lo de debajo. El 2-ene se movían 41 de 158, hasta 1.590 px. Un estilo distinto en cada una
['', '?desde=2025-01-01', '?desde=2026-11-01&hasta=2026-11-30', '?familia=metal', '?familia=blues', '?sub=doom-metal', '?orden=nota', '?q=live', '?orden=mejor&anio=2025', '?orden=calendario', '?familia=rock&desde=2026-06-15'].forEach((ruta, n) => ['rejilla', 'lista', 'grande', 'tabla'].forEach((vista, k) =>
  test(`nada mueve lo que se está viendo: ${ruta || 'portada'}, ${vista}`, async ({ page }, info) => {
    test.skip(!/^(movil-es|escritorio)$/.test(info.project.name), 'ni el idioma ni el motor cambian dónde se escribe');
    await page.addInitScript(e => localStorage.setItem('nd:estilo', JSON.stringify(e)), ['revista', 'vinilo', 'escenario', 'fanzine'][(n + k) % 4]); await preparar(page, { vista }); await page.goto('./' + ruta);
    await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido').children.length && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true'); await page.waitForLoadState('networkidle');
    await page.addStyleTag({ content: '* { overflow-anchor: none !important; }' });
    const r = await page.evaluate(async () => {
      const dibujo = () => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok))), pasos = []; window.alVagar = () => 0;
      for (const f of [.5, .95, .2]) { if (!SIN_ESCRIBIR.length) break;
        scrollTo({ top: scrollY + SIN_ESCRIBIR[Math.floor((SIN_ESCRIBIR.length - 1) * f)].getBoundingClientRect().top - 200, behavior: 'instant' }); for (let i = 0; i < 2; i++) { rellenar(); await dibujo(); }
        const e = [...document.querySelectorAll('#contenido [data-id]')].find(x => { const q = x.getBoundingClientRect(); return q.top >= 0 && q.top < innerHeight && q.height; }); if (!e) continue; const y = e.getBoundingClientRect().top;
        for (let i = 0; i < 14 && SIN_ESCRIBIR.length; i++) { const j = primerHueco(0), encima = j > 0 && (i % 2 > 0 || !SIN_ESCRIBIR[j]); escribirHueco(encima ? j - 1 : j, encima); await dibujo(); if (!e.isConnected) break; pasos.push(`${encima ? 'encima' : 'debajo'} ${Math.round(e.getBoundingClientRect().top - y)}`); } }
      return pasos; });
    expect(r.filter(x => Math.abs(+x.split(' ')[1]) > 3), 'px que se mueve').toEqual([]);
  })));

// 2-ene: en «Lo mejor» los huecos iban de dos en dos y la página, de 15.800 px, crecía hasta 18.950 mientras se bajaba
test('«Lo mejor» reserva desde el principio el sitio de sus cien discos y al escribirlos nada se mueve', async ({ page }) => {
  await preparar(page, { vista: 'rejilla' }); await page.goto('./?orden=mejor&anio=2025'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && SIN_ESCRIBIR.length); await page.waitForLoadState('networkidle');
  const r = await page.evaluate(async () => {
    const dibujo = () => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok))), alto = () => document.documentElement.scrollHeight, antes = alto(), lado = () => [...document.querySelectorAll('.ranking-lista > li:not(.hueco)')].map(x => Math.round(x.getBoundingClientRect().left)); window.alVagar = () => 0; await dibujo();
    const x0 = lado(); while (SIN_ESCRIBIR.length) { escribirHueco(0, false); await dibujo(); } const x1 = lado(); return { crece: Math.abs(alto() - antes) / antes, deLado: x0.filter((x, i) => x !== x1[i]).length, discos: x1.length }; });
  expect(r.discos).toBe(100); expect(r.deLado, 'discos que cambian de columna').toBe(0); expect(r.crece, 'lo que cambia el alto de la página').toBeLessThan(.05);
});

// Mensaje 719: al parar tras bajar muy deprisa, lo que se ve no espera detrás de las 48-65 portadas que se pasaron
for (const ruta of ['?familia=metal', '?sub=doom-metal']) test(`${ruta}: al frenar solo bajan las portadas que se ven; después siguen las demás y ninguna se queda sin la suya`, async ({ page }) => {
  await preparar(page); const retenidas = new Map(); let abierto = true;
  await page.route(u => /\.(avif|webp|jpe?g|png)(\?|$)/.test(u.pathname), r => { if (abierto) return r.fallback(); retenidas.set(r.request(), r); }); page.on('requestfailed', r => retenidas.delete(r));
  await page.goto('./' + ruta); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && SIN_ESCRIBIR.length && ABIERTA); await page.waitForLoadState('networkidle');
  abierto = false; await page.evaluate(() => new Promise(ok => { const y0 = scrollY, t0 = performance.now(), f = t => { scrollTo({ top: y0 + 9 * (t - t0), behavior: 'instant' }); if (t - t0 < 1000) requestAnimationFrame(f); else ok(); }; requestAnimationFrame(f); }));
  const mira = () => page.evaluate(() => { const l = [...document.querySelectorAll('#contenido [data-id] .portada img')], r = x => x.getBoundingClientRect(); return { cortadas: CORTADAS?.fotos.length || 0, seVen: l.filter(i => r(i).bottom > 0 && r(i).top < innerHeight).length, sin: l.filter(i => !i.getAttribute('src')).length, lejos: l.filter(i => i.getAttribute('src') && i.loading === 'eager' && !i.complete && (r(i).bottom < -innerHeight / 2 || r(i).top > innerHeight * 1.5)).length }; });
  await expect.poll(async () => (await mira()).cortadas).toBeGreaterThan(5); const m = await mira(); expect(m.seVen).toBeGreaterThan(0); expect(m.lejos, 'portadas lejanas que siguen bajando').toBe(0);
  abierto = true; for (const r of retenidas.values()) await r.fallback().catch(() => 0);
  await expect.poll(mira, { timeout: 8000 }).toMatchObject({ cortadas: 0, sin: 0 });
  await page.evaluate(() => scrollBy({ top: -1500, behavior: 'instant' }));      // vuelta atrás: las que se cortaron están
  await expect.poll(() => page.evaluate(() => [...document.querySelectorAll('#contenido [data-id] .portada img')].filter(i => { const r = i.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight && !(i.complete && i.getAttribute('src')); }).length)).toBe(0);
});

// 2-ene: los menos conocidos de cada día van plegados y no miden nada; al medir contra ellos, saltar a un día acababa 2.300 px más allá
test('un mes por días: al tocar un día de la línea de tiempo, la página se queda en él', async ({ page, datos }) => {
  const mes = Object.keys(datos.base.meses).filter(m => m < datos.base.desde_primera.slice(0, 7)).sort().at(-1), fin = new Date(Date.UTC(+mes.slice(0, 4), +mes.slice(5), 0)).toISOString().slice(0, 10);
  await preparar(page); await page.goto(`./?desde=${mes}-01&hasta=${fin}`); const dias = page.locator('.linea-tiempo button[data-dia]:not([data-dia="sin"])'); await dias.first().waitFor(); const n = await dias.count(); expect(n).toBeGreaterThan(20);
  for (const i of [n - 1, n >> 1, 3]) {
    const donde = await dias.nth(i).evaluate(async b => { b.click(); const s = () => Math.round(document.getElementById('dia-' + b.dataset.dia).getBoundingClientRect().top), y = s(); await new Promise(ok => setTimeout(ok, 900)); return [y, s()]; });
    expect(Math.abs(donde[1] - donde[0]), `día ${i + 1} de ${n}: ${donde}`).toBeLessThanOrEqual(3);
  }
});

// N9.668: al llegar el resto de los discos, la reserva de fotos seguía con la lista vieja y se quedaba sin nada que pedir hasta que se escribía otro trozo: bajando deprisa faltaba el 9 % de las fotos
test('la reserva de fotos sigue con los discos que llegan después', async ({ page, datos }) => {
  let soltar; const espera = new Promise(r => { soltar = r; });
  await page.route(u => u.pathname.endsWith('/data/inicio_resto.json'), async r => { await espera; await r.continue().catch(() => {}); });
  await preparar(page, {}); await page.goto('?familia=country');
  await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && (VISTAS.actual?.lista || document.querySelector('.renglon')));
  const mira = () => page.evaluate(() => ({ hay: idsLista().length, tocan: aSalvo(DATOS.discos.filter(d => pasa(d))).length, pendiente: RESTO_PENDIENTE }));
  const antes = await mira(); expect(antes.pendiente).toBe(true); expect(antes.hay).toBe(antes.tocan); soltar(); await page.waitForFunction(() => !RESTO_PENDIENTE); await page.evaluate(() => scrollBy(0, 3000));
  await expect.poll(async () => { const d = await mira(); return d.hay === d.tocan && d.hay > antes.hay; }).toBe(true);
});

test('con los datos llegando despacio, la vista cambia al tocarla y la lista se completa después', async ({ page }) => {
  let suelta; const llega = new Promise(f => { suelta = f; });
  await preparar(page); await page.route(/data\/(genero\/.*-20|anio|mes|inicio_resto)/, async r => { await llega; await r.continue(); });
  await page.goto('./?familia=country'); await expect(page.locator('#contenido .tarjeta').first()).toBeVisible();
  const lista = page.locator(':is(#contenido, #mandos) [data-vista-sel]:visible').first();
  if (await lista.count()) await lista.selectOption('tabla'); else await page.locator('#contenido [data-vista="tabla"]:visible').first().click();
  await expect(page.locator('#contenido .tabla-discos tbody tr').first()).toBeVisible({ timeout: 1000 }); await expect(page.locator('#contenido .barra-lista')).not.toContainText(/\+.*\+/);
  suelta(); await expect.poll(() => page.locator('#contenido .tabla-discos tbody tr').count()).toBeGreaterThanOrEqual(100);
  await expect(page.locator('#contenido')).not.toHaveAttribute('aria-busy', 'true');
});

// Mensaje 710: cada trozo que se añadía hacía que el navegador volviera a mirar los estilos de TODOS los discos ya escritos (1.743 elementos en el trozo 40, creciendo), por unas reglas «título + lo que venga».
// Se cuentan elementos y no milésimas: da lo mismo en cualquier máquina
for (const estilo of ['revista', 'vinilo', 'escenario', 'fanzine']) test(`${estilo}: escribir más lista no obliga a repasar lo que ya está escrito`, async ({ page, browser, browserName }, info) => {
  test.skip(browserName !== 'chromium' || info.project.name !== 'movil-es', 'la cuenta la da Chromium');
  await page.addInitScript(e => localStorage.setItem('nd:estilo', JSON.stringify(e)), estilo);
  await preparar(page); await page.goto('./?desde=2025-01-01'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && SIN_ESCRIBIR.length > 40);
  expect(await page.evaluate(() => document.documentElement.dataset.estilo || 'revista')).toBe(estilo);
  const discos = await page.evaluate(() => { for (let i = 0; i < 25; i++) escribirHueco(0, false); return document.body.offsetHeight && document.querySelectorAll('#contenido .tarjeta').length; }); expect(discos).toBeGreaterThan(200);
  await page.waitForLoadState('networkidle'); await browser.startTracing(page, { categories: ['devtools.timeline'] });
  await page.evaluate(() => { document.body.offsetHeight; const h = document.querySelector('.hueco'), n = h.cloneNode(); h.replaceWith(n); document.body.offsetHeight; });
  const n = Math.max(...JSON.parse((await browser.stopTracing()).toString()).traceEvents.filter(e => e.name === 'UpdateLayoutTree').map(e => e.args.elementCount || 0));
  expect(n, `con ${discos} discos escritos`).toBeLessThan(400);
});

// Mensajes 710 y 713: la portada bajaba los meses en fila, del más nuevo al más viejo; de un salto al final se veía más de 4 s un círculo sobre el fondo. Ahora cada semana tiene su sitio y pide solo lo suyo
test('portada: de un salto al final, a la mitad y al principio, en el dibujo siguiente ya hay semanas y solo se pide lo de ese sitio', async ({ page }) => {
  const pedidos = []; page.on('request', r => { const m = /\/data\/((?:mes|anio|semanas)\/[\d-]+)\.json/.exec(r.url()); if (m) pedidos.push(m[1]); });
  await preparar(page); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('[data-seccion="recientes"]') && !RESTO_PENDIENTE);
  const alto = () => page.evaluate(() => document.documentElement.scrollHeight), alAbrir = await alto();
  for (const [sitio, f] of [['final', 1], ['mitad', .5], ['cuarto', .25], ['principio', 0]]) {
    pedidos.length = 0;
    const r = await page.evaluate(async f => { const h = document.documentElement; scrollTo(0, f * (h.scrollHeight - innerHeight)); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const a = innerHeight, donde = t => [...document.querySelectorAll('#contenido section')].filter(x => { const r = x.getBoundingClientRect(), n = x.dataset.titulo || x.querySelector('h2')?.textContent.trim(); return n && (t ? n.includes(t) || t.includes(n) : r.bottom > a * .1 && r.top < a); }).map(x => [x.dataset.titulo || x.querySelector('h2').textContent.trim(), x.getBoundingClientRect().top, x.getBoundingClientRect().bottom])[0];
      const antes = donde(), enSitio = [.3, .5, .7].map(p => !!document.elementFromPoint(innerWidth / 3, a * p)?.closest('#contenido section, footer')).filter(Boolean).length > 1;      // (uno puede caer en el margen entre dos semanas)
      const titulos = [...document.querySelectorAll('#contenido section h2, #contenido section[data-titulo]')].filter(x => { const r = x.getBoundingClientRect(); return r.bottom > 0 && r.top < a; }).length;
      const vistas = () => [...document.querySelectorAll('.semana-falta, .semana.hueco')].filter(x => { const r = x.getBoundingClientRect(); return r.bottom > 0 && r.top < a; }).length;
      const t0 = performance.now(); while (vistas() && performance.now() - t0 < 5000) await new Promise(r => requestAnimationFrame(r)); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));      // ya pintado
      return { enSitio, titulos, faltan: vistas(), movida: antes ? Math.min(...[1, 2].map(b => Math.abs((donde(antes[0]) || [0, 1e6, 1e6])[b] - antes[b]))) > 3 : 'no hay semana' }; }, f);      // al escribirse en su hueco, un borde de la semana se queda quieto y el otro cede lo que no coincida. Se mira en la pantalla: el contador de desplazamiento cambia al corregir la posición
    expect(r, sitio).toEqual({ enSitio: true, titulos: expect.any(Number), faltan: 0, movida: false }); if (f && f < 1) expect(r.titulos, sitio).toBeGreaterThan(0);
    if (f === 1) { await expect(page.locator('footer')).toBeVisible(); expect(pedidos).toEqual([await page.evaluate(() => 'semanas/' + Object.keys(DATOS.semanas).sort()[0])]); }
    expect(pedidos.length, `${sitio}: ${pedidos}`).toBeLessThan(3); expect(pedidos.filter(x => !x.startsWith('semanas/')), 'ningún mes entero').toEqual([]);
  }
  expect(Math.abs(await alto() - alAbrir) / alAbrir).toBeLessThan(.05);
});

// El fichero de cada semana (scraper/web/semanas.py) elige los discos con las mismas reglas que la web: se comparan todas las semanas de todos los años con lo que saldría de los datos enteros
test('portada: las semanas antiguas enseñan justo los discos que tocan, y al desplegar salen los demás', async ({ page }, info) => {
  await preparar(page); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('[data-seccion="recientes"]') && !RESTO_PENDIENTE);
  await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight)); const boton = page.locator('.semana .menos-conocidos').last(); await expect(boton).toBeVisible(); await expect.poll(() => page.evaluate(() => SEM_FALTAN.length === 0 || SEM_TOP.size > 0)).toBe(true);
  const dice = +(await boton.innerText()).replace(/\D/g, ''), seccion = page.locator('.semana', { has: page.locator('.menos-conocidos') }).last(), k = await seccion.getAttribute('data-semana'), rejilla = seccion.locator('.rejilla[data-de-semana]');
  await boton.click(); await expect(boton).toHaveAttribute('aria-expanded', 'true'); await expect(rejilla).toBeVisible(); expect(await rejilla.locator('.tarjeta').count(), k).toBe(dice);
  expect(await seccion.locator('[data-id]').evaluateAll(l => new Set(l.map(x => x.dataset.id)).size === l.length)).toBe(true); await boton.click(); await expect(rejilla).toBeHidden();
  if (info.project.name !== 'movil-es') return;
  const mal = await page.evaluate(async () => { await Promise.all(Object.keys(DATOS.semanas).map(cargarSemanas)); await cargarCompleto(); const mal = [];
    for (const [k, { n, ds }] of SEM_TOP) { const todos = discosDeSemana(k), v = repartirFama(todos).vis.slice(0, MAX_CARRIL).map(d => d.id); if (n !== todos.length || v.join() !== ds.map(d => d.id).join()) mal.push([k, n, todos.length, v.join(), ds.map(d => d.id).join()]); }
    return { mal: mal.slice(0, 3), n: SEM_TOP.size }; });
  expect(mal.mal).toEqual([]); expect(mal.n).toBeGreaterThan(80);
});

// Con el sitio guardado en una semana que aún no ha llegado: al recargar se vuelve a ella y no a otra
test('portada: al recargar abajo del todo se vuelve al mismo disco', async ({ page }) => {
  await preparar(page); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('[data-seccion="recientes"]') && !RESTO_PENDIENTE);
  const visto = () => page.evaluate(() => { const s = sitioActual(); return { id: s.id, top: s.top }; });
  await page.evaluate(() => scrollTo(0, (document.documentElement.scrollHeight - innerHeight) * .6)); await expect.poll(async () => (await visto()).id).toBeTruthy(); await page.waitForLoadState('networkidle'); const antes = await visto();
  await page.reload(); await expect.poll(async () => (await visto()).id, { timeout: 8000 }).toBe(antes.id); expect(Math.abs((await visto()).top - antes.top)).toBeLessThan(3);
});

// 27-dic, encontrado por la prueba que toca todo (N9.699): la página daba error y se quedaba la lista de antes
test('«Lo mejor» del mes, con un país cuyos discos no tienen ninguna reseña: lo dice y deja quitar el filtro', async ({ page, request }) => {
  const resp = await request.get('data/discos.json'); test.skip(!resp.ok(), 'la web publicada no lleva discos.json');
  const { discos, actualizado } = await resp.json(), anio = actualizado.slice(0, 4), de = discos.filter(d => d.pais && d.fecha.startsWith(anio) && d.fecha <= actualizado.slice(0, 10)), con = new Set(de.filter(d => d.n_resenas || d.listas?.length).map(d => d.pais)), pais = de.find(d => !con.has(d.pais))?.pais; test.skip(!pais, 'todos los países tienen alguna reseña este año');
  await preparar(page); await page.goto(`./?orden=mejor&anio=${anio}&periodo=mes&pais=${pais}`);
  await expect(page.locator('#contenido [data-seccion="ranking"] .estado')).toBeVisible(); await expect(page.locator('#mesRanking option')).toHaveCount(1);
  await page.locator('#activos [data-quitar="pais"]').click(); await expect(page.locator('#contenido .ranking-disco, #contenido .tabla-discos').first()).toBeVisible();
});

test('al cambiar de lista, lo que cae fuera de la pantalla se coloca después o al bajar, y nada cambia de sitio', async ({ page }, info) => {
  test.skip(!/movil/.test(info.project.name), 'solo con una pantalla estrecha'); await preparar(page, { vista: 'lista' }); await page.goto('./'); await siguio(page);
  const r = await page.evaluate(async () => {
    const cambia = f => document.querySelector(`#familias [data-f="${f}"]`).click(), hay = () => document.querySelectorAll('#contenido .tarjeta').length;
    cambia('metal'); const alTocar = { sin: NUEVOS.length, discos: hay() }, alto = document.body.scrollHeight;
    await new Promise(r => { const mira = () => NUEVOS.length ? setTimeout(mira, 20) : r(); mira(); });
    const quieta = document.body.scrollHeight; cambia('country'); const otra = NUEVOS.length; scrollTo(0, 900); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const vacias = [...document.querySelectorAll('#contenido .trozo')].filter(x => { const q = x.getBoundingClientRect(); return q.top < innerHeight && q.bottom > 0 && x.matches('.nuevo'); }).length;
    return { alTocar, movido: Math.abs(quieta - alto) / alto, otra, vacias };
  });
  expect(r.alTocar.sin).toBeGreaterThan(0); expect(r.alTocar.discos).toBeGreaterThan(20); expect(r.movido).toBeLessThan(.05); expect(r.otra).toBeGreaterThan(0); expect(r.vacias).toBe(0);
});

// N9.705: al bajar, los trozos que vienen se preparan fuera de la página y se ponen ya hechos. Si entre tanto se guarda uno de sus discos, tiene que salir con su marca
test('un trozo preparado por adelantado sale con lo que se haya guardado entre tanto', async ({ page }) => {
  await preparar(page); await page.goto('./?sub=indie-rock'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && SIN_ESCRIBIR.length > 5);
  await page.evaluate(() => scrollBy(0, 300)); await page.waitForFunction(() => [...SIN_ESCRIBIR].filter(x => deHueco(x)?.hecho).length > 0);
  const id = await page.evaluate(() => { GUARDADOS_AL_ABRIR = guardadosAhora(); const d = deHueco([...SIN_ESCRIBIR].findLast(x => deHueco(x).hecho)).ds[0]; MI_LISTA[d.id] = { a: d.artista, t: d.titulo, e: {} }; ponerMarcas(); escribirDisco(d.id); return d.id; });
  await expect(page.locator(`#contenido .tarjeta[data-id="${id}"] .lista-badge`)).toHaveCount(1);
});
