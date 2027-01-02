// N9.636 (mensajes 545 y 546): pasear un rato largo como una persona. Cada paseo toca al azar, siempre igual con la misma semilla: el menú, los géneros, el orden, discos, discos
// parecidos, artistas, bajar, subir, «←», atrás y adelante; y lleva su propia lista de por dónde ha pasado. Al volver tiene que estar lo mismo: la dirección, la ficha, los
// filtros, la sección marcada y el mismo disco a la misma altura. Con el código de antes fallaban 18 de 71 vueltas.
const { test, expect, preparar, siguio } = require('./web.cjs');
const lista = page => page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && (!CAMBIO || CAMBIO.hecho) && !document.querySelector('.previa') && document.querySelector('#contenido').children.length && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true');
const firma = page => page.evaluate(() => {
  const f = document.querySelector('#ficha'), tope = 140, cs = [...document.querySelectorAll('#contenido [data-id]')].map(e => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width && r.bottom > tope);
  cs.sort((a, b) => a[1].top - b[1].top || a[1].left - b[1].left); const [c, r] = cs[0] || [];
  return { url: location.search + location.hash, ficha: f.open, leido: f.open ? Math.round(f.scrollTop) : 0, id: f.open || !c ? '' : c.dataset.id, top: f.open || !c ? 0 : Math.round(r.top),
    seccion: document.querySelector('#secciones [aria-current]')?.dataset.destino || '', filtros: document.querySelector('#activos').textContent.trim() }; });
const igual = (a, b) => ['url', 'ficha', 'id', 'seccion', 'filtros'].every(k => a[k] === b[k]) && Math.abs(a.top - b.top) <= 12 && Math.abs(a.leido - b.leido) <= 12;

for (const semilla of [1, 2, 3, 4]) test(`un paseo largo: cada vuelta deja la pantalla como estaba (${semilla})`, async ({ page }, info) => {
  test.skip(!/movil-es|iphone|escritorio/.test(info.project.name), 'ni el idioma ni un ancho parecido cambian la navegación'); test.setTimeout(120000);
  let x = semilla * 7919 + 17; const az = n => { x = (x * 1103515245 + 12345) & 0x7fffffff; return (x >> 8) % n; };
  await preparar(page); await page.goto('./'); await lista(page);
  const quieto = async () => { await lista(page); await siguio(page); await page.waitForTimeout(350); };
  // solo se toca lo que está a la vista y sin nada encima, como con el dedo
  const tocar = (sel, cual) => page.evaluate(([sel, cual]) => { const l = [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(); if (r.width < 2 || r.top < 0 || r.bottom > innerHeight || r.left < 0 || r.right > innerWidth) return false; const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e === t || e.contains(t); });
    const e = l[cual % (l.length || 1)]; e?.click(); return !!e; }, [sel, cual]);
  const rueda = async y => { await page.evaluate(y => { const c = document.querySelector('#ficha[open]') || document.scrollingElement; dispatchEvent(new WheelEvent('wheel', { deltaY: y })); c.scrollBy(0, y); }, y); return true; };
  const HECHO = { menu: () => tocar('#ficha[open] [data-destino], #secciones [data-destino]', az(9)), genero: () => tocar('#familias button', az(9)), disco: () => tocar('#contenido .tarjeta[data-id]', az(9)), artista: () => page.evaluate(() => { const b = document.querySelector('#ficha[open] #fichaArtista'); b?.click(); return !!b; }),
    parecido: () => page.evaluate(n => { const l = document.querySelectorAll('#ficha[open] [data-abrir]'); l[n % (l.length || 1)]?.click(); return l.length > 0; }, az(9)), todo: () => tocar('#contenido .ver-todo', az(9)),
    orden: () => page.evaluate(n => { const s = document.querySelector('#ficha[open]') ? null : [...document.querySelectorAll('select[data-orden-vista]')].find(x => x.checkVisibility()); if (!s) return false; s.selectedIndex = n % s.options.length; s.dispatchEvent(new Event('change', { bubbles: true })); return true; }, az(5)) };
  const QUE = ['menu', 'menu', 'menu', 'genero', 'disco', 'disco', 'disco', 'artista', 'artista', 'parecido', 'orden', 'todo', 'bajar', 'bajar', 'bajar', 'subir', 'flecha', 'atras', 'atras', 'atras', 'atras', 'adelante'];
  let pila = [await firma(page)], i = 0; const hecho = []; let vueltas = 0;
  for (let k = 0, giros = 0; k < 40 && giros < 400; giros++) {
    const que = QUE[az(QUE.length)], antes = await firma(page), pasos = await page.evaluate(() => NAV.paso);
    if (que === 'bajar' || que === 'subir') { await rueda(que === 'bajar' ? 500 + az(2500) : -160); await quieto(); pila[i] = await firma(page); hecho.push(que); k++; continue; }
    const atras = que === 'atras' || que === 'flecha';
    if (atras || que === 'adelante') {
      if (atras ? i === 0 : i >= pila.length - 1) continue;
      if (que === 'flecha') { if (!await tocar('#ficha[open] .f-cerrar, #paginaBarra .volver', 0)) continue; } else if (atras) await page.goBack(); else await page.goForward();
      pila[i] = antes; i += atras ? -1 : 1; await quieto(); hecho.push(que); k++; vueltas++;
      await expect.poll(async () => igual(pila[i], await firma(page)), { message: `tras ${hecho.slice(-8).join(', ')} debía verse ${JSON.stringify(pila[i])} y se ve ${JSON.stringify(await firma(page))}`, timeout: 2500 }).toBe(true); continue;
    }
    if (!await HECHO[que]()) continue;
    await quieto(); const ahora = await firma(page), paso = await page.evaluate(() => NAV.paso); hecho.push(que); k++;
    if (paso === pasos) { pila[i] = ahora; continue; }      // ya se estaba ahí: no es otra pantalla
    if (paso < pasos) { i--; continue; }      // el menú, dentro de un disco, sobre su propia lista: la cierra
    expect(ahora.url, `${que} deja un paso repetido`).not.toBe(antes.url); pila = [...pila.slice(0, i), antes, ahora]; i++;
  }
  expect(vueltas).toBeGreaterThan(5);
});

test('el menú de abajo, tocado muchas veces seguidas: acaba en la última, y «atrás» deshace cada una', async ({ page }) => {
  await preparar(page); await page.goto('./'); await lista(page);
  const r = await page.evaluate(async () => { const v = ['mejor', 'explorar', 'proximos', 'mia', 'novedades', 'mejor', 'mejor', 'mejor', 'proximos', 'explorar'], n0 = history.length;
    for (const d of v) { document.querySelector(`#secciones [data-destino=${d}]`).click(); await new Promise(r => setTimeout(r, 40)); } return { sec: seccionActual(), marcada: document.querySelector('#secciones [aria-current]').dataset.destino, pasos: history.length - n0 }; });
  expect(r).toEqual({ sec: 'explorar', marcada: 'explorar', pasos: 8 });      // tres toques en la misma son uno
  for (const s of ['proximos', 'mejor', 'novedades']) { await page.goBack(); await expect.poll(() => page.evaluate(() => seccionActual())).toBe(s); }
});

test('cada sección recuerda sus filtros y su sitio, y no se los pasa a las demás', async ({ page }) => {
  await preparar(page); await page.goto('./'); await lista(page); const ir = async s => { await page.evaluate(s => document.querySelector(`#secciones [data-destino=${s}]`).click(), s); await lista(page); await page.waitForTimeout(300); };
  await page.locator('#familias button[data-f=country]').click(); await lista(page); await page.evaluate(() => scrollTo(0, 2400)); await page.waitForTimeout(400); const country = await firma(page);
  await ir('mejor'); expect(await page.evaluate(() => [estado.familia, scrollY])).toEqual(['todas', 0]);
  await page.locator('#familias button[data-f=metal]').click(); await lista(page);
  await ir('novedades'); expect(igual(country, await firma(page)), JSON.stringify([country, await firma(page)])).toBe(true);
  await ir('mejor'); expect(await page.evaluate(() => estado.familia)).toBe('metal');
  await ir('novedades'); await ir('novedades'); expect(await page.evaluate(() => [scrollY, estado.familia])).toEqual([0, 'country']);      // en su lista ya: sube arriba y no quita el filtro
});

test('tras elegir en un desplegable con el dedo no se queda el recuadro; con el teclado sí sale', async ({ page }) => {
  await preparar(page); await page.goto('./?familia=country'); await lista(page); const s = page.locator('select[data-orden-vista]:visible'), borde = () => s.evaluate(e => getComputedStyle(e).outlineStyle);
  await s.click(); await s.focus(); expect(await borde()).toBe('none');
  await page.reload(); await lista(page); await page.keyboard.press('Shift'); await s.focus(); expect(await borde()).not.toBe('none'); expect(await page.evaluate(() => document.documentElement.classList.contains('con-teclado'))).toBe(true);
});

test('el botón de escuchar va a Tidal, y al servicio que se elija después', async ({ page, datos }) => {
  await preparar(page); await page.goto('./#disco=' + datos.inicio.discos.find(d => d.fecha < '2026-12-01').id); const b = page.locator('#fPrincipalEnlace'); await expect(b).toHaveText(/Tidal/);
  await page.locator('#fServicio').selectOption('spotify'); await expect(b).toHaveText(/Spotify/);
});

// 27-dic: al esperar un instante para que salgan enteros, volver deprisa no abría el disco (2 de cada 12 veces) y un toque en un artista se perdía si justo entraban datos
test('ir al artista y volver, deprisa y muchas veces, siempre lleva a donde toca', async ({ page, datos }) => {
  await preparar(page); await page.goto('./?orden=mejor&anio=2025'); await page.locator('#contenido [data-id]').first().waitFor();
  const [a, b] = datos.top.slice(0, 2).map(d => d.id), ficha = page.locator('#ficha');
  for (let i = 0; i < 6; i++) {
    await page.evaluate(id => abrirFicha(id), a); await expect(ficha).toBeVisible();
    await page.evaluate(() => { irArtista(POR_ID[FICHA_ABIERTA].artista); TURNO_CARGA++; }); await expect(page.locator('.a-nombre')).toBeVisible(); await expect(ficha).toBeHidden();
    await page.evaluate(id => abrirFicha(id), b); await expect(ficha).toBeVisible();
    await page.goBack(); await expect(ficha).toBeHidden(); await page.goBack(); await expect(ficha, `vuelta ${i + 1}`).toBeVisible(); await expect.poll(() => page.evaluate(() => FICHA_ABIERTA)).toBe(a);
    await page.goBack(); await expect(ficha).toBeHidden(); await expect(page).toHaveURL(/orden=mejor/);
  }
});

test('cerrar un disco y tocar enseguida otro, o un artista, no pierde el toque', async ({ page, datos }) => {
  await preparar(page); await page.goto('./?orden=mejor&anio=2025'); await page.locator('#contenido [data-id]').first().waitFor();
  const [a, b] = datos.top.slice(0, 2), ficha = page.locator('#ficha'), abierta = () => page.evaluate(() => document.querySelector('#ficha').open && FICHA_ABIERTA);
  // se cierra como una persona (con «←» o con Escape) y se toca en cuanto la lista está a la vista
  const cerrarYTocar = (tecla, ms, disco, artista) => page.evaluate(async ([tecla, ms, disco, artista]) => {
    const dlg = document.querySelector('#ficha'), cerrada = new Promise(ok => { const mira = () => dlg.open ? requestAnimationFrame(mira) : ok(); requestAnimationFrame(mira); });
    if (tecla) dlg.requestClose ? dlg.requestClose() : dlg.close(); else dlg.querySelector('.f-cerrar').click();
    await cerrada; if (ms) await new Promise(ok => setTimeout(ok, ms));
    if (disco) abrirFicha(disco); else irArtista(artista);
  }, [tecla, ms, disco, artista]);
  for (const tecla of [false, true]) for (const ms of [0, 20, 60, 120]) {
    const caso = `${tecla ? 'Escape' : '«←»'}, ${ms} ms`;
    await page.evaluate(id => abrirFicha(id), a.id); await expect.poll(abierta).toBe(a.id); await page.waitForTimeout(450);      // quien cierra ha mirado el disco un momento
    await cerrarYTocar(tecla, ms, b.id); await expect.poll(abierta, `otro disco: ${caso}`).toBe(b.id); await page.waitForTimeout(450); expect(await abierta()).toBe(b.id);
    await cerrarYTocar(tecla, ms, null, a.artista); await expect(page.locator('.a-nombre'), `el artista: ${caso}`).toBeVisible(); await expect(ficha).toBeHidden(); await page.waitForTimeout(450);
    await page.goBack(); await expect(page).toHaveURL(/orden=mejor/); await expect(page.locator('.a-nombre')).toBeHidden(); await expect(ficha, `atrás: ${caso}`).toBeHidden();
  }
});

// mensaje 696: las pestañas se quedaban fijas debajo de la barra «←», otra fila encima del texto. Ahora se van con la página y solo queda la barra
test('las partes de un disco llevan a cada una, marcan en cuál se está y no tapan lo que se lee', async ({ page, datos }) => {
  await preparar(page); await page.goto('./#disco=' + datos.top[0].id); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); const nav = page.locator('#ficha .saltos');
  for (const b of await nav.locator('button').all()) { await b.click();
    await expect.poll(() => page.evaluate(() => Math.round(document.activeElement.getBoundingClientRect().top - document.querySelector('#ficha .f-barra').getBoundingClientRect().bottom)), 'el título, debajo de la barra').toBeGreaterThanOrEqual(0);
    const abajo = await page.evaluate(() => { const f = document.querySelector('#ficha'); return f.scrollTop + f.clientHeight >= f.scrollHeight - 2; }); if (!abajo) await expect(b).toHaveAttribute('aria-current', 'true');
    expect(await nav.evaluate(x => getComputedStyle(x).position), 'no es otra fila fija').toBe('static'); }
});
