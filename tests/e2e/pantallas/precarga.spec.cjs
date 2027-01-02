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
      prepararLoVisto = async () => {}; if (que !== '#fichaArtista') adelantarArtista = () => {};      // lo que se prepara después desde la pantalla nueva no es de este toque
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
  await page.goto('./?generos=sellos'); await siguio(page); const [sello, cuantos] = await page.evaluate(async () => { await cargarNombres(); const x = NOMBRES.s.find(x => !/[a-z0-9]/i.test(x.nombre)); return [x?.nombre, x?.n]; }); test.skip(!sello, 'ningún sello en otro alfabeto');
  pedidos.length = 0; await page.goto('./?sello=' + encodeURIComponent(sello)); await expect(page.locator('#contenido .tarjeta[data-id]').first()).toBeVisible(); await expect(page.locator('#contenido')).not.toHaveAttribute('aria-busy', 'true');
  expect(pedidos.filter(x => !x.startsWith('buscar/')), sello).toEqual([]); expect(pedidos).toContain('buscar/_.json');
  expect(cuantos).toBeGreaterThan(0); expect(await page.evaluate(() => losQuePasan().length)).toBe(cuantos);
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

// N9.633: con mala conexión, un género tardaba 4 s en enseñar sus primeras fotos: esperaba al año entero (1.148 discos en indie rock) y a las fotos de tres pantallas más abajo
const masGrande = base => Object.keys(base.cuentas).filter(k => k.startsWith('s-') && k !== 's-_sin').sort((a, b) => Object.values(base.cuentas[b]).reduce((x, y) => x + y) - Object.values(base.cuentas[a]).reduce((x, y) => x + y))[0];
test('un género se abre con sus últimos meses; el año llega al bajar y no cambia nada de lo que ya se veía', async ({ page, datos }) => {
  const k = masGrande(datos.base), pide = []; page.on('request', r => { const m = /data\/genero\/(.*)\.json/.exec(r.url()); if (m) pide.push(m[1]); });
  await preparar(page); await page.goto('./?sub=' + k.slice(2)); await lista(page); await siguio(page);
  expect([...new Set(pide)]).toEqual([k + '-reciente']);
  const ve = () => page.evaluate(() => ({ mejores: [...document.querySelectorAll('[data-seccion=lo-mejor-de] [data-id]')].map(x => x.dataset.id), lista: [...document.querySelectorAll('[data-seccion=resultados] [data-id]')].slice(0, 30).map(x => x.dataset.id), n: document.querySelector('.barra-lista > .b-n')?.textContent }));
  const antes = await ve(); expect(antes.lista.length).toBe(30);
  await page.evaluate(async k => { for (let i = 0; i < 60 && !Object.keys(DATOS.cuentas[k]).some(a => tengo(urlGenero(k, a))); i++) { scrollBy(0, 1500); await new Promise(r => setTimeout(r, 50)); } }, k);
  expect(await page.evaluate(k => Object.keys(DATOS.cuentas[k]).some(a => tengo(urlGenero(k, a))), k), 'al bajar llega el año').toBe(true);
  // la pantalla hecha de nuevo con todo lo bajado es la misma
  await page.evaluate(() => { scrollTo(0, 0); VISTAS.guardadas.clear(); if (VISTAS.actual) VISTAS.actual.ok = false; pintar(); });
  expect(await ve()).toEqual(antes);
});
// 2-ene-2027: desde el 1 de enero, entrar en un género por Explorar bajaba sus años enteros sin tocar nada: se tenían por pequeños los que llevaban pocos discos «este año»
test('entrar en un género grande desde Explorar no baja sus años enteros mientras no se baje por la lista', async ({ page, datos }) => {
  const k = masGrande(datos.base), pide = []; page.on('request', r => { const m = /data\/genero\/(.*)\.json/.exec(r.url()); if (m) pide.push(m[1]); });
  await preparar(page); await page.goto('./?generos=1'); await lista(page); await siguio(page);
  await page.evaluate(k => document.querySelector(`#contenido .genero[data-sub="${k.slice(2)}"]`).click(), k); await expect(page.locator('#contenido .tarjeta[data-id]').first()).toBeVisible(); await lista2(page);
  expect(pide).toContain(k + '-reciente'); expect(pide.filter(x => x.startsWith(k + '-20'))).toEqual([]);
});
for (const [que, ruta] of [['un subgénero', b => '?sub=' + masGrande(b).slice(2)], ['un género grande', b => '?familia=' + Object.keys(b.familias).at(-1)]])
test(`con mala conexión, al abrir ${que} solo se bajan su fichero y las fotos que se ven; las demás, después`, async ({ page, datos }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'connection', { configurable: true, value: { effectiveType: '3g', downlink: 1.5, saveData: false, addEventListener() {} } }));
  const pide = [], espera = []; let suelta = false; const json = []; page.on('request', r => { const m = r.url().match(/data\/(.+)\.json/); if (m) json.push(m[1]); });
  await page.route(u => /^https:/.test(u.href) && /\.(avif|webp|jpe?g|png)(\?|$)/.test(u.pathname), r => { pide.push(r.request().url()); if (suelta) return r.fallback(); espera.push(r); });
  await preparar(page); await page.goto('./' + ruta(datos.base), { waitUntil: 'commit' }); await lista(page); await expect.poll(() => pide.length).toBeGreaterThan(2);
  const de = () => page.evaluate(() => { const l = [...document.querySelectorAll('#contenido img')], ve = i => { const r = i.parentNode.getBoundingClientRect(); return r.top < innerHeight && r.left < innerWidth; }; return { ven: l.filter(ve).map(i => i.currentSrc || i.src), abajo: typeof laLista === 'function' && laLista() ? laLista().filas.slice(laLista().v.range.endIndex + 2, laLista().v.range.endIndex + 12).flatMap(f => f.ds || []).filter(d => d.portada).map(d => fotosDe(portadaHTML(d))[0]).flatMap(f => f.srcset ? f.srcset.split(', ').map(x => x.split(' ')[0]) : [f.src]) : l.filter(i => !ve(i)).map(i => i.currentSrc || i.src) }; });      // N9.706: las filas que aún no están en la página, por sus datos
  const { ven, abajo } = await de(); expect(ven.length).toBeGreaterThan(2); expect(abajo.length).toBeGreaterThan(10);
  expect(pide.filter(u => abajo.includes(u) && !ven.includes(u)), 'ninguna de más abajo mientras faltan las que se ven').toEqual([]);
  expect(json.filter(x => /^inicio|-20\d\d$/.test(x)), 'ni el inicio (150 KB) ni años enteros').toEqual([]);
  suelta = true; for (const r of espera) await r.fallback();
  await expect(page.locator('html')).not.toHaveClass(/abriendo/); await page.evaluate(() => scrollBy(0, innerHeight));      // el iPhone adelanta menos fotos que los demás: se baja una pantalla
  await expect.poll(() => pide.filter(u => abajo.includes(u)).length, 'y luego llegan').toBeGreaterThan(5);
});
test('si varios artistas se llaman igual, sus fotos también están preparadas al mirar el disco', async ({ page }) => {
  const fotos = new Set(); page.on('request', r => { if (r.resourceType() === 'image') fotos.add(r.url()); });
  await preparar(page); await page.goto('./#disco=king-gizzard-and-the-lizard-wizard-live-in-new-york-city-26'); await page.locator('#fichaArtista').waitFor(); await page.waitForFunction(() => LISTO_LO_VISTO && !FOTOS.grandes.length && !FOTOS.enCurso.size, null, { timeout: 15000 });
  const antes = new Set(fotos); await page.locator('#fichaArtista').click(); const foto = page.locator('.homonimo img').first(); await foto.waitFor();
  expect(await page.locator('.homonimo').count()).toBeGreaterThan(1); expect(antes.has(await foto.evaluate(i => i.currentSrc || i.src))).toBe(true);
});
test('un disco abierto sin foto que enseñar pide primero la mediana y, cuando llega, la grande', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('nd:vista', JSON.stringify('tabla'))); await preparar(page); await page.goto('./?familia=metal'); await lista(page);
  const r = await page.evaluate(async () => {
    let d; for (const x of DATOS.discos.filter(d => d.portada && !document.querySelector(`#contenido [data-id="${CSS.escape(d.id)}"]`)).slice(0, 20)) { const y = x._detalle ? x : await cargarDetalle(x); if (y?.portada_grande && y.portada_grande !== y.portada) { d = y; break; } }
    if (!d) return null;
    const caja = document.createElement('div'); caja.innerHTML = portadaHTML(d, true); const base = caja.querySelector('img.base'), g = caja.querySelector('img.grande');
    if (!base || !g) return null; const antes = g.getAttribute('src'), espera = g.dataset.src; trasLaBase(base); return { antes, espera, luego: g.getAttribute('src'), queda: g.dataset.src };
  });
  test.skip(!r, 'ningún disco con dos tamaños de foto'); expect(r.antes).toBeNull(); expect(r.espera).toBeTruthy(); expect(r.luego).toBe(r.espera); expect(r.queda).toBeUndefined();
  // y de verdad, tocando un disco: acaba con la grande puesta
  await page.locator('#contenido [data-id]').first().click(); await page.waitForFunction(() => { const f = document.querySelector('#ficha'); return f.open && f.getAttribute('aria-busy') !== 'true' && !f.querySelector('.f-portada img[data-src]'); });
});
test('con mala conexión, los datos que nadie ha pedido no quitan sitio a las fotos; al filtrar, llegan', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'connection', { configurable: true, value: { effectiveType: '4g', downlink: 1.6, rtt: 150, saveData: false, addEventListener() {} } }));
  let resto = 0; page.on('request', r => { if (r.url().includes('/data/inicio_resto.json')) resto++; });
  await preparar(page); await page.goto('./'); await lista(page); await expect(page.locator('html')).toHaveClass(/red-lenta/);
  await page.evaluate(async () => { for (let i = 0; i < 90; i++) { scrollBy(0, 40); await new Promise(requestAnimationFrame); } });
  await page.waitForFunction(() => scrollY > 2000 && !FOTOS.enCurso.size, null, { timeout: 15000 }); expect(resto, 'al bajar por la portada').toBe(0);
  await page.goto('./?familia=metal'); await lista(page); await page.evaluate(() => cargarInicio()); expect(await page.evaluate(() => RESTO_PENDIENTE)).toBe(false); expect(resto, 'cuando hace falta').toBeGreaterThan(0);
});
// N9.705: si se tocaba el artista antes de que llegara lo suyo, la página salía por partes: un dato cambiaba por otro y se movía todo, y la foto entraba por franjas
const conArtista = () => DATOS.discos.find(d => d.portada && d.fecha <= HOY && d.sello && d._detalle !== null && d.nota != null && claveArtista(d.artista) && /^[a-z ]+$/i.test(d.artista)).id;
test('al abrir un disco se pide ya lo de su artista, sin tocarlo', async ({ page }) => {
  const pedido = []; page.on('request', r => { if (r.url().includes('/data/artistas/')) pedido.push(r.url()); });
  await preparar(page); await page.goto('./'); await lista(page); await page.evaluate(() => { prepararLoVisto = async () => {}; }); pedido.length = 0;      // sin lo que se prepara con la pantalla quieta
  await page.evaluate(f => abrirFicha(new Function('return (' + f + ')()')()), conArtista.toString()); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true');
  await expect.poll(() => pedido.length).toBe(1);
});
test('el artista que aún no ha llegado deja el sitio de lo que falta y no enseña otra cosa; su foto, solo entera', async ({ page }) => {
  let suelta; const espera = new Promise(r => { suelta = r; }); await page.route('**/data/artistas/*.json', async r => { await espera; await r.continue(); });
  await preparar(page); await page.goto('./'); await lista(page); const id = await page.evaluate(f => new Function('return (' + f + ')()')(), conArtista.toString());
  await page.evaluate(id => irArtista(POR_ID[id].artista), id); const datos = page.locator('.artista-cab .f-datos dt'); await expect(datos).toHaveCount(3);
  const antes = (await datos.allTextContents()).map(x => x.trim()), alto = (await page.locator('.artista-cab .f-datos').boundingBox()).height; expect(antes[2]).toBe('');
  suelta(); await expect(page.locator('.a-cargando')).toHaveCount(0); const luego = (await datos.allTextContents()).map(x => x.trim()); expect(luego.slice(0, 2)).toEqual(antes.slice(0, 2)); expect((await page.locator('.artista-cab .f-datos').boundingBox()).height).toBeCloseTo(alto, 0);
  const foto = await page.evaluate(async () => { const c = document.createElement('div'); c.innerHTML = '<img src="./img/no-ha-llegado.png?1">'; const i = c.firstChild; entraEntera(i); const antes = i.style.opacity; await i.decode().catch(() => {}); await new Promise(r => setTimeout(r)); return [antes, i.style.opacity]; });
  expect(foto).toEqual(['0', '']);
});

// Mensajes 728 y 729: la ficha salía a saltos. La foto se cambiaba por otra más nítida con la ficha ya abierta, el fondo cambiaba de color después y de una pantalla a otra había un corte seco
for (const quieto of [false, true]) test(`al tocar un disco ya mirado${quieto ? ', con «menos movimiento»,' : ''} su ficha sale con su foto definitiva y nada cambia después a la vista`, async ({ page }) => {
  if (quieto) await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.route(/\/portadas-\d+\/|coverartarchive\.org/, r => { const n = +(r.request().url().match(/-(\d+)\.avif|front-(\d+)/) || []).slice(1).find(Boolean) || 1200; return r.fulfill({ body: `<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n}"/>`, contentType: 'image/svg+xml', headers: { 'cache-control': 'max-age=600' } }); });
  await preparar(page); await page.goto('./?familia=country'); await lista2(page);
  await page.evaluate(() => document.querySelector('#contenido .tarjeta[data-id]').scrollIntoView({ block: 'center' })); await page.waitForTimeout(300); await lista2(page);
  const r = await page.evaluate(() => new Promise(ok => {
    const nitida = innerWidth * devicePixelRatio > 800 && EN_MOVIL.matches, t = [...document.querySelectorAll('#contenido .tarjeta[data-id]')].find(x => { const q = x.getBoundingClientRect(), d = POR_ID[x.dataset.id]; return q.top > 0 && q.top < innerHeight - 150 && x.querySelector('.portada img')?.naturalWidth && FOTOS.listas.get(urlGrande(d.portada_grande || ''))?.complete && (!nitida || FOTOS.listas.get(urlNitida(d, urlGrande(d.portada_grande)))?.complete); });
    if (!t) return ok('ningún disco a la vista tiene su foto preparada');
    const fotos = new Set(), fondos = new Set(), pasan = new Set(), t0 = performance.now(), ficha = document.querySelector('#ficha'); t.click();
    const mira = () => { for (const a of document.getAnimations()) for (const c of ['.f-portada', '.f-id']) if (a.effect?.target?.matches(c)) pasan.add(c);
      if (ficha.open) { fotos.add([...ficha.querySelectorAll('.f-portada img')].filter(i => i.complete && i.naturalWidth && +getComputedStyle(i).opacity > .5).at(-1)?.naturalWidth || 0); fondos.add(ficha.querySelector('.f-cab').style.getPropertyValue('--amb')); }
      if (performance.now() - t0 < 1500) requestAnimationFrame(mira); else ok({ nitida, fotos: [...fotos], fondos: [...fondos], movil: EN_MOVIL.matches, portada: pasan.has('.f-portada'), texto: pasan.has('.f-id') }); };
    requestAnimationFrame(mira); }));
  expect(typeof r, String(r)).toBe('object'); expect(r.fotos, JSON.stringify(r)).toEqual([r.nitida ? 1200 : 800]); expect(r.fondos.length, JSON.stringify(r)).toBe(1);
  expect([r.portada, r.texto], 'la portada va de la lista a la ficha y el texto aparece').toEqual([!quieto && r.movil, !quieto]);
});
