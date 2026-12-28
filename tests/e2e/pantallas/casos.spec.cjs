// Casos de uso de data/modelo.yaml que no tenían camino propio (mensaje 524): cada uno se hace como una persona, desde la portada y sin pasar de sus toques.
const { test, expect, preparar } = require('./web.cjs'), fs = require('fs'), path = require('path');
const MODELO = fs.readFileSync(path.join(__dirname, '../../../data/modelo.yaml'), 'utf8');
const TOPE = id => +new RegExp(`^  ${id}: .*?toques: (\\d+)`, 'm').exec(MODELO)[1];
const desdePortada = async page => { await preparar(page); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa')); let n = 0; return { toca: async l => { n++; await l.click(); }, toques: () => n }; };
const enDisco = async page => { await expect(page.locator('#ficha')).toBeVisible(); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true'); await expect(page.locator('#fichaTitulo')).not.toBeEmpty(); };
const disco = page => page.locator('#contenido [data-id]').filter({ visible: true }).first();

test('C1 · ver lo que ha salido esta semana', async ({ page }) => {
  const { toca, toques } = await desdePortada(page), semana = page.locator('[data-seccion="semana"]');
  await expect(semana.locator('h2')).toBeInViewport(); await toca(semana.locator('[data-id]').first()); await enDisco(page); expect(toques()).toBeLessThanOrEqual(TOPE('C1'));
});
test('C3 · descubrir por género', async ({ page }) => {
  const { toca, toques } = await desdePortada(page); await toca(page.locator('#secExplorar'));
  const genero = page.locator('.genero[data-sub]').first(), sub = await genero.getAttribute('data-sub'); await toca(genero);
  await expect(page.locator('#paginaBarra')).toBeVisible(); await expect(page.locator('#tituloPagina')).not.toBeEmpty(); await expect(disco(page)).toBeVisible();
  expect(await page.evaluate(s => [...document.querySelectorAll('#contenido [data-id]')].every(e => POR_ID[e.dataset.id].subgeneros.includes(s)), sub)).toBe(true);
  await toca(disco(page)); await enDisco(page); expect(toques()).toBeLessThanOrEqual(TOPE('C3'));
});
test('C4 · descubrir por sello', async ({ page }) => {
  const { toca, toques } = await desdePortada(page); await toca(page.locator('#secExplorar')); await toca(page.locator('[data-indice="sellos"]'));
  const sello = page.locator('#sellosLista .sello-ficha').first(), nombre = await sello.getAttribute('data-ir-sello'); await toca(sello);
  await expect(page.locator('#tituloPagina')).toHaveText(nombre); await toca(disco(page)); await enDisco(page); await expect(page.locator('#ficha')).toContainText(nombre); expect(toques()).toBeLessThanOrEqual(TOPE('C4'));
});
test('C4 · los géneros de un sello, aunque ocupen dos líneas: tocar uno abre ese y no el de al lado', async ({ page }) => {
  for (const sello of ['Napalm Records', 'Season of Mist']) {
    await page.goto('./?sello=' + encodeURIComponent(sello)); await page.waitForSelector('.p-texto [data-sub-pagina]');
    expect(await page.evaluate(() => [...document.querySelectorAll('.p-texto [data-sub-pagina]')].filter(e => { const r = e.getBoundingClientRect(); return [.2, .5, .8].some(y => document.elementFromPoint(r.left + r.width / 2, r.top + r.height * y) !== e); }).map(e => e.innerText))).toEqual([]);
  }
});
test('C7 · de un disco de 2025 a una lista de 2026 en la que sale: se abre la de 2026', async ({ page }) => {
  await page.goto('./'); const { id, i, anio } = await page.evaluate(async () => { const d = completar((await (await fetch('data/anio/2025.json')).json()).discos).find(d => d.listas_anio), [i, anio] = Object.entries(d.listas_anio)[0]; return { id: d.id, i, anio }; });
  await page.goto('about:blank'); await page.goto('./#disco=' + id); const lista = page.locator('#ficha .listas-anio [data-ir-lista]').nth(+i); await lista.waitFor({ state: 'attached' });
  await page.evaluate(() => document.querySelector('#verListas')?.click()); await lista.click();
  await page.waitForFunction(id => listaDe(`${estado.anio}-${estado.lista}`)?.d.some(x => x[2] === id), id); await expect(page.locator('#contenido .pag-cab')).toBeVisible();
  expect(new URL(page.url()).searchParams.get('anio')).toBe(anio); expect(await page.evaluate(() => [...FALLOS])).toEqual([]);
});
test('C10 · tocar una lista y, mientras llega, cambiar de año: se ven las listas del otro año y no un error', async ({ page }) => {
  await page.goto('./?orden=mejor&periodo=listas&anio=2025'); await page.locator('[data-ir-lista]').first().waitFor(); await page.locator('#anio').waitFor();
  let soltar; const orden = new Promise(ok => { soltar = ok; }); await page.route(/data\/listas\/2025-/, async r => { await orden; await r.continue().catch(() => 0); });
  await page.evaluate(() => { [...document.querySelectorAll('[data-ir-lista]')].find(b => !listaDe('2025-' + b.dataset.irLista)).click(); const s = document.querySelector('#anio'); s.value = '2026'; s.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.waitForFunction(() => !!listaDe('2026') && !document.querySelector('#contenido .estado')); soltar(); await expect(page.locator('#anio')).toHaveValue('2026');
  expect(await page.evaluate(() => [estado.lista, ...FALLOS])).toEqual(['']);
});
test('C10 · cambiar de año y, antes de que lleguen sus listas, tocar una de las que aún se ven: se abre esa', async ({ page }) => {
  await page.goto('./?orden=mejor&periodo=listas&anio=2025'); await page.locator('[data-ir-lista]').first().waitFor();
  let soltar; const orden = new Promise(ok => { soltar = ok; }); await page.route(/data\/listas\/2026\.json/, async r => { await orden; await r.continue().catch(() => 0); });
  await page.locator('#anio').selectOption('2026');
  const k = await page.evaluate(async () => { for (const b of document.querySelectorAll('[data-ir-lista], .ver-todo[data-ver*=suma]')) await preparar(b); const b = document.querySelector('[data-ir-lista]'); b.click(); return b.dataset.irLista; });
  await expect(page.locator('[data-seccion="lista"]')).toBeVisible(); soltar();
  expect(await page.evaluate(() => [estado.lista, estado.anio, ...FALLOS])).toEqual([k, '2025']);
});
test('C14 · seguir a un sello', async ({ page, datos }) => {
  const d = datos.inicio.discos.find(x => x.sello && x.fecha <= datos.inicio.actualizado); await preparar(page); await page.goto('./#disco=' + d.id); await enDisco(page);
  await page.locator('#fichaSello').click(); await expect(page.locator('#tituloPagina')).toHaveText(d.sello);
  await expect(page.locator('.pag-cab')).toContainText(/(Artistas|Artists)\s*\d+/); await expect(page.locator('#secciones [data-destino="novedades"]'), 'se ha llegado desde un disco: sigue colgando de esa sección (N9.636)').toHaveAttribute('aria-current', 'page');
  const seguir = page.locator('[data-seguir-sello]'); await seguir.click(); await expect(seguir).toHaveAttribute('aria-pressed', 'true');
  await page.locator('#secciones [data-destino="mia"]').click(); await expect(page.locator('[data-seccion="sellos-seguidos"] .chip')).toHaveText([d.sello]);
  await expect(page.locator(`[data-seccion="de-tus-sellos"] [data-id="${d.id}"]`), 'sus novedades salen en Mi música').toHaveCount(1);
  await page.reload(); await expect(page.locator(`[data-seccion="de-tus-sellos"] [data-id="${d.id}"]`), 'y al volver a entrar por Mi música').toHaveCount(1);
  expect(await page.evaluate(() => CLAVES_COPIA.includes('sellos')), 'la copia de seguridad los lleva').toBe(true);
  await page.locator('[data-seccion="sellos-seguidos"] .chip').click(); await page.locator('[data-seguir-sello]').click(); await expect(page.locator('[data-seguir-sello]')).toHaveAttribute('aria-pressed', 'false');
});
test('C6 · decidir y escuchar', async ({ page, datos }) => {
  const d = datos.top.find(x => x.n_resenas > 2); await preparar(page); await page.goto('./#disco=' + d.id); await enDisco(page);
  await expect(page.locator('#fPrincipalEnlace')).toBeInViewport(); await expect(page.locator('#fPrincipalEnlace')).toHaveAttribute('href', /^https:/);
  await expect(page.locator('#fCritica')).toBeAttached();
});
test('C9 · ver lo que va a salir', async ({ page }) => {
  const { toca, toques } = await desdePortada(page); await toca(page.locator('#secciones [data-destino="proximos"]'));
  const dia = await page.evaluate(() => DATOS.discos.filter(d => d.fecha > HOY && d.fecha_exacta !== false && d.fecha.slice(0, 7) === HOY.slice(0, 7)).map(d => +d.fecha.slice(8))[0]);
  if (dia) await toca(page.locator('#contenido button.cal-dia').filter({ has: page.locator('.n', { hasText: new RegExp(`^${dia}$`) }) }));
  await toca(disco(page)); await enDisco(page); expect(toques()).toBeLessThanOrEqual(TOPE('C9'));
});
test('C10 · ver lo mejor del año', async ({ page }) => {
  const { toca, toques } = await desdePortada(page); await toca(page.locator('#secciones [data-destino="mejor"]')); await expect(page.locator('.ranking-disco').first()).toBeVisible();
  await toca(page.locator('.ranking-disco').first()); await enDisco(page); expect(toques()).toBeLessThanOrEqual(TOPE('C10'));
});
test('la ficha copia «Artista – Álbum» de un toque y el aviso se ve encima', async ({ page }) => {
  await page.addInitScript(() => { Object.defineProperty(navigator, 'clipboard', { value: { writeText: async x => { window.copiado = x; } } }); });      // WebKit no deja leer el portapapeles en una prueba
  const { toca } = await desdePortada(page); await toca(disco(page)); await enDisco(page); await toca(page.locator('#fCopiar'));
  const esperado = await page.evaluate(() => { const d = POR_ID[document.querySelector('#ficha').dataset.id]; return `${d.artista} – ${d.titulo}`; });
  await expect(page.locator('#toast')).toContainText(esperado); expect(await page.evaluate(() => window.copiado)).toBe(esperado);
  expect(await page.evaluate(() => { const t = document.querySelector('#toast'), r = t.getBoundingClientRect(); return t.matches(':popover-open') && r.x >= 0 && r.y >= 0 && r.bottom <= innerHeight && r.right <= innerWidth; }), 'el aviso no lo tapa la ficha').toBe(true);
});
test('C12 · compartir un disco', async ({ page }) => {
  await page.addInitScript(() => { navigator.share = async x => { window.compartido = x; }; });
  const { toca, toques } = await desdePortada(page); await toca(disco(page)); await enDisco(page); await toca(page.locator('#fCompartir'));
  await expect.poll(() => page.evaluate(() => window.compartido?.url || '')).toMatch(/^http/); expect(toques()).toBeLessThanOrEqual(TOPE('C12'));
});
