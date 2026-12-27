// Mensaje 693: en cualquier pantalla, lo que se puede tocar se sabe adónde lleva y está preparado antes de tocarlo; y lo que ya se ha bajado no se vuelve a pedir.
const { test, expect, preparar, siguio } = require('./web.cjs');
const lista = page => page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido').childElementCount && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true');
const lista2 = async page => { await lista(page); await siguio(page); await page.waitForFunction(() => (!RESTO_PENDIENTE || INICIO_PENDIENTE) && LISTO_LO_VISTO && !FOTOS.previas.length && !FOTOS.grandes.length && !FOTOS.enCurso.size, null, { timeout: 15000 }); };
const PANTALLAS = { portada: '', género: '?familia=metal', subgénero: '?sub=thrash', sello: '?sello=Nuclear Blast', artista: '?artista=Metallica', 'lo mejor': '?orden=mejor', listas: '?orden=mejor&periodo=listas', próximos: '?orden=calendario',
  esperados: '?orden=calendario&prox=esperados', géneros: '?generos=1', sellos: '?generos=sellos', búsqueda: '?q=opeth' };

for (const [nombre, ruta] of Object.entries(PANTALLAS)) test(`${nombre}: todo lo que lleva a otro sitio está en la tabla de destinos`, async ({ page }) => {
  await preparar(page); await page.goto('./' + ruta); await lista(page); await siguio(page);
  // lo que se toca y no cambia de pantalla: guardar, compartir, plegar, saltar dentro de la página, elegir la vista o el orden…
  const fuera = ['data-vista', 'data-salto', 'data-col', 'data-olvidar', 'data-vacio-salida', 'data-disco-tipo', 'data-discografia', 'data-disco-limpiar', 'data-reintentar', 'data-compartir', 'data-seguir', 'data-dest-barra', 'data-clase', 'data-estado', 'data-faltan', 'data-ir'];
  const mirar = () => page.evaluate(fuera => { const mal = new Set(), clases = new Set(); for (const b of document.querySelectorAll('#contenido button, #ficha button, #familias button, #secciones button, #rapidos button')) {
    const s = [...b.attributes].map(a => a.name).filter(a => a.startsWith('data-') && a !== 'data-inicial' && a !== 'data-n' && a !== 'data-portada'); if (!s.length || b.disabled || s.some(x => fuera.some(f => f === 'data-ir' ? x === f : x.startsWith(f)))) continue;
    if (destinoDe(b)) clases.add(s[0]); else if (!b.closest('.linea-tiempo')) mal.add(s.join(' ') + ' ' + b.className); } return { mal: [...mal], clases: clases.size }; }, fuera);
  const r = await mirar(); expect(r.mal).toEqual([]); expect(r.clases).toBeGreaterThan(1);
  if (await page.evaluate(() => !!document.querySelector('#contenido .tarjeta[data-id]'))) { await page.evaluate(() => abrirFicha(document.querySelector('#contenido .tarjeta[data-id]').dataset.id)); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); expect((await mirar()).mal).toEqual([]); }
});

// Se toca lo primero que se ve de cada clase: ni un dato más que pedir y sus fotos, ya pedidas de antes
const TOQUES = [['', '#contenido .tarjeta[data-id]'], ['', '#familias button:nth-of-type(2)'], ['', '#secMejor'], ['', '#secExplorar'], ['?familia=metal', '#contenido .tarjeta[data-id]'], ['?sello=Nuclear Blast', '#contenido .tarjeta[data-id]'],
  ['?orden=mejor', '[data-periodo=listas]'], ['?orden=mejor', '#contenido [data-id]'], ['?generos=1', '#contenido .genero[data-sub]'], ['?generos=sellos', '#sellosLista [data-ir-sello]'], ['disco', '#fichaArtista'], ['disco', '#fichaSello'], ['disco', '#fSiguiente']];
test('lo que se ve en una pantalla quieta se abre sin pedir nada: sus datos y sus fotos ya están', async ({ page }) => {
  test.setTimeout(120000); await page.addInitScript(() => performance.setResourceTimingBufferSize(5000)); await preparar(page); const mal = [];
  for (const [ruta, que] of TOQUES) {
    await page.goto(ruta === 'disco' ? './' : './' + ruta); await lista2(page);
    if (ruta === 'disco') { await page.evaluate(() => abrirFicha(DATOS.discos.filter(d => d.portada && d.sello && claveBuscar(d.sello) && d.fecha <= HOY && idsLista().includes(d.id))[1].id)); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); await siguio(page); await page.waitForFunction(() => (!RESTO_PENDIENTE || INICIO_PENDIENTE) && LISTO_LO_VISTO && !FOTOS.previas.length && !FOTOS.grandes.length && !FOTOS.enCurso.size); }
    const cuantas = await page.evaluate(() => FOTOS.listas.size); if (cuantas > 400) mal.push(`${ruta}: ${cuantas} fotos preparadas sin tocar nada`);      // las que vienen al bajar y ocho por cada sitio adonde se puede ir; antes de preparar nada, Metal ya bajaba 410 (27-dic)
    const pedidos = [], ver = r => { if (/\/data\//.test(r.url())) pedidos.push(r.url().split('/data/')[1]); }; page.on('request', ver);
    const r = await page.evaluate(async que => { const e = [...document.querySelectorAll(que)].find(x => { const r = x.getBoundingClientRect(); return r.width && r.top >= 0 && r.top < innerHeight * 1.5 && r.left < innerWidth; }); if (!e) return { falta: true };
      const url = location.href, ya = new Set(performance.getEntriesByType('resource').map(x => x.name)), $f = document.querySelector('#ficha'), id = FICHA_ABIERTA;
      prepararLoVisto = async () => {};      // lo que se prepara después desde la pantalla nueva no es de este toque
      e.click(); for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
      const caja = $f.open ? $f : document.querySelector('#contenido'), vistas = [...caja.querySelectorAll('img')].filter(i => { const r = i.getBoundingClientRect(); return r.width > 60 && r.top < innerHeight / 2 && r.left < innerWidth && r.bottom > 0; });
      return { ficha: $f.open && FICHA_ABIERTA, va: location.href !== url || FICHA_ABIERTA !== id, espera: caja.getAttribute('aria-busy') === 'true' || !!caja.querySelector('.a-foto-espera'), sin: vistas.slice(0, 2).map(i => i.currentSrc || i.src).filter(u => !ya.has(u)) }; }, que);
    const enseguida = pedidos.filter(u => !r.ficha || !u.startsWith('d/') || u === `d/${r.ficha}.json`);      // el disco de después también se adelanta: no es de este toque
    page.off('request', ver);
    if (r.falta || !r.va || r.espera || r.sin?.length || enseguida.length) mal.push(JSON.stringify({ ruta, que, ...r, enseguida }));
  }
  expect(mal).toEqual([]);
});

test('un sello escrito en otro alfabeto sale de su fichero, sin bajar los años enteros', async ({ page }) => {
  await preparar(page); const pedidos = []; page.on('request', r => { const m = /\/data\/((?:anio|mes|buscar)\/.*)/.exec(r.url()); if (m) pedidos.push(m[1]); });
  await page.goto('./?generos=sellos'); await siguio(page); const sello = await page.evaluate(async () => { await cargarNombres(); return NOMBRES.s.map(x => x.nombre).find(n => !/[a-z0-9]/i.test(n)); }); test.skip(!sello, 'ningún sello en otro alfabeto');
  pedidos.length = 0; await page.goto('./?sello=' + encodeURIComponent(sello)); await expect(page.locator('#contenido .tarjeta[data-id]').first()).toBeVisible(); await expect(page.locator('#contenido')).not.toHaveAttribute('aria-busy', 'true');
  expect(pedidos.filter(x => !x.startsWith('buscar/')), sello).toEqual([]); expect(pedidos).toContain('buscar/_.json');
  expect(await page.evaluate(() => losQuePasan().length)).toBe(await page.evaluate(async s => (await (await fetch('data/discos.json')).json()).discos.filter(d => d.sello && claveSello(d.sello) === claveSello(s)).length, sello));
});
test('lo que ya se ha bajado no se vuelve a pedir, por muchas vueltas que se den', async ({ page }) => {
  test.setTimeout(90000); await preparar(page); const n = {}; await page.goto('./'); await lista(page);      // el iPhone cuenta dos veces lo que index.html adelanta: se cuenta desde aquí, con lo ya bajado puesto a uno
  for (const u of await page.evaluate(() => performance.getEntriesByType('resource').map(x => x.name))) { const m = /\/data\/(.+)$/.exec(u); if (m) n[m[1]] = 1; }
  page.on('request', r => { const m = /\/data\/(.+)$/.exec(r.url()); if (m) n[m[1]] = (n[m[1]] || 0) + 1; });
  const pasos = ["irSeccion('mejor')", "irSeccion('explorar')", "irSeccion('proximos')", "irArtista('Metallica')", "irSello('Nuclear Blast')", "irSeccion('mejor', { periodo: 'listas' })", "irSeccion('novedades', { familia: 'metal' })", "irSeccion('explorar', { generos: 'sellos' })", 'abrirFicha(DATOS.discos.find(d => d.portada).id)'];
  for (const vuelta of [1, 2]) for (const x of pasos) { await page.evaluate(x); await page.waitForTimeout(vuelta === 1 ? 900 : 300); }
  expect(Object.entries(n).filter(([, v]) => v > 1)).toEqual([]);
});

test('con ahorro de datos no se prepara nada hasta tocarlo', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'connection', { get: () => ({ saveData: true, effectiveType: '4g', addEventListener() {} }) }));
  await preparar(page); await page.goto('./'); await lista(page); await page.waitForTimeout(1500); expect(await page.evaluate(() => PREPARADOS.size)).toBe(0);
  await page.locator('#familias button').nth(1).dispatchEvent('pointerdown', { pointerType: 'touch', bubbles: true }); await expect.poll(() => page.evaluate(() => PREPARADOS.size)).toBe(1);
});

// mensaje 699: con una conexión normal, el disco tocado estaba 1,1 s sin su foto detrás de las que se bajaban por si acaso
test('lo que se baja por si acaso deja sitio a lo que se toca', async ({ page }) => {
  await preparar(page); await page.goto('./?orden=mejor&anio=2025'); await lista(page);
  const r = await page.evaluate(async () => {
    const lentas = [...Array(6)].map((_, n) => ({ src: `./img/no-llega.png?${n}`, k: `disco prueba-${n}` })), enCamino = () => [...FOTOS.enCurso].filter(i => i.foto?.src.includes('no-llega'));
    FOTOS.grandes.push(...lentas); pedirGrandes(); const aLaVez = enCamino().length;
    prepararFoto({ src: './img/no-llega.png?lista' }); dejarPaso(lentas[0].src);
    return { aLaVez, siguen: enCamino().map(i => i.foto.src), vuelven: FOTOS.cola.some(f => f.src.endsWith('?lista')), sinPedir: FOTOS.grandes.length };
  });
  expect(r.aLaVez).toBeLessThanOrEqual(2); expect(r.siguen).toEqual(['./img/no-llega.png?0']); expect(r.vuelven).toBe(true); expect(r.sinPedir).toBe(5);
});
