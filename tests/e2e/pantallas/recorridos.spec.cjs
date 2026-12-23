// N9.605 (mensaje 512): los caminos enteros, tocando la pantalla como una persona. Cada uno dice cuántos toques pide; si sube, falla.
const { test, expect, preparar } = require('./web.cjs');
const listo = page => page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('#esqueletoLista, .a-cargando, .previa'));
const abrir = async (page, url = './') => { await preparar(page); await page.goto(url); await listo(page); let n = 0; return { toca: async (l) => { n++; await l.click(); }, toques: () => n }; };
const enPantalla = l => l.evaluate(e => { const r = e.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; });

test('encontrar un disco por su nombre: 2 toques, y al volver sigue la búsqueda', async ({ page }) => {
  const { toca, toques } = await abrir(page);
  await toca(page.locator('#q')); await page.keyboard.type('never enough turnstile', { delay: 30 });
  await toca(page.locator('#sugerencias li').filter({ hasText: /never enough/i }).first());
  await expect(page.locator('#fichaTitulo')).toHaveText(/never enough/i); expect(toques()).toBe(2);
  await page.goBack(); await expect(page.locator('#ficha')).toBeHidden(); await expect(page.locator('#contenido [data-id]').first()).toBeVisible();
});

test('filtrar por género y nota, abrir un disco y volver: mismos filtros y mismo sitio', async ({ page }) => {
  const { toca, toques } = await abrir(page);
  await toca(page.locator('#familias button').filter({ hasText: /^Metal$/ })); await toca(page.locator('#abrirFiltros'));
  await toca(page.locator('#panel button').filter({ hasText: /^8\+$/ })); await toca(page.locator('#aplicar')); await expect(page.locator('#panel')).toBeHidden();
  const activos = page.locator('#activos'); await expect(activos).toContainText('8'); expect(toques()).toBe(4);
  const t = page.locator('#contenido [data-id]').nth(5); await t.scrollIntoViewIfNeeded(); const id = await t.getAttribute('data-id'), alto = await page.evaluate(() => scrollY);
  await t.click(); await expect(page.locator('#fichaTitulo')).toBeVisible(); await page.goBack(); await expect(page.locator('#ficha')).toBeHidden();
  await expect(activos).toContainText('8'); await expect.poll(async () => Math.abs(await page.evaluate(() => scrollY) - alto)).toBeLessThan(4);
  await expect.poll(() => enPantalla(page.locator(`#contenido [data-id="${id}"]`).first())).toBe(true);
});

test('guardar un disco, encontrarlo en Mi música y quitarlo', async ({ page }) => {
  const { toca, toques } = await abrir(page);
  const t = page.locator('#contenido [data-id]').first(), id = await t.getAttribute('data-id');
  await toca(t); await toca(page.locator('#ficha .f-acciones button').first()); await toca(page.locator('#ficha .f-cerrar')); await expect(page.locator('#ficha')).toBeHidden();
  await toca(page.locator('#secciones button').last()); expect(toques()).toBe(4);
  const guardado = page.locator(`#contenido [data-id="${id}"]`).first(); await expect(guardado).toBeVisible(); await expect.poll(() => enPantalla(guardado)).toBe(true);
  await page.reload(); await listo(page); await expect(guardado).toBeVisible();
  await guardado.click(); await page.locator('#ficha .f-acciones button').first().click(); await page.locator('#ficha .f-cerrar').click();
  await expect(page.locator(`#contenido [data-seccion^="lista"] [data-id="${id}"]`)).toHaveCount(0);
});

test('seguir a un artista desde un disco y verlo en Mi música', async ({ page }) => {
  const { toca, toques } = await abrir(page, './?orden=mejor');
  await toca(page.locator('#contenido [data-id]').first()); const seguir = page.locator('#ficha .f-id button').filter({ hasText: /^(Seguir|Follow)$/ });
  const artista = (await page.locator('#ficha .f-id [data-ir-artista], #ficha .de-artista a, #ficha .de-artista button').first().innerText()).trim();
  await toca(seguir); await toca(page.locator('#ficha .f-cerrar')); await toca(page.locator('#secciones button').last());
  await expect(page.locator('#contenido')).toContainText(artista); expect(toques()).toBe(4);
});

test('de un disco a su artista, a otro disco suyo, y volver paso a paso hasta la lista', async ({ page }) => {
  const { toca } = await abrir(page, './?orden=mejor&anio=2025');
  const primero = page.locator('#contenido [data-id]').nth(2); await primero.scrollIntoViewIfNeeded(); const alto = await page.evaluate(() => scrollY); await toca(primero);
  const titulo = await page.locator('#fichaTitulo').innerText();
  await toca(page.locator('#ficha .de-artista a, #ficha .de-artista button').first()); await expect(page.locator('.a-nombre')).toBeVisible(); await listo(page);
  await toca(page.locator('#contenido [data-id]').first()); await expect(page.locator('#fichaTitulo')).toBeVisible();
  await page.goBack(); await expect(page.locator('.a-nombre')).toBeVisible(); await expect(page.locator('#ficha')).toBeHidden();
  await page.goBack(); await expect(page.locator('#ficha')).toBeVisible(); await expect(page.locator('#fichaTitulo')).toHaveText(titulo);
  await page.goBack(); await expect(page.locator('#ficha')).toBeHidden(); await expect(page).toHaveURL(/orden=mejor/); await expect.poll(async () => Math.abs(await page.evaluate(() => scrollY) - alto)).toBeLessThan(4);
});

test('un disco sin críticas no ofrece el acceso «Crítica», y uno con críticas sí', async ({ page, datos }) => {
  for (const [d, hay] of [[datos.inicio.discos.find(x => !x.n_resenas), 0], [datos.top.find(x => x.n_resenas > 2), 1]]) {
    await page.goto('./?q=' + encodeURIComponent(d.titulo) + '#disco=' + d.id); await expect(page.locator('#ficha .f-cuerpo #fCritica')).toBeAttached();
    await expect(page.locator('#ficha .saltos button').filter({ hasText: /^(Crítica|Reviews)$/ })).toHaveCount(hay); await page.waitForLoadState('networkidle');
  }
});

test('con la letra del teléfono al doble, el menú de abajo y los botones siguen en la pantalla', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'solo el móvil agranda la letra por su cuenta'); await abrir(page);
  await page.addStyleTag({ content: 'body{-webkit-text-size-adjust:200%;text-size-adjust:200%}' });
  expect(await page.evaluate(() => [...document.querySelectorAll('#secciones button, #abrirFiltros, #q, .barra-lista button, .barra-lista .vista-sel')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1); }).map(e => e.id || e.className))).toEqual([]);
  expect((await page.locator('#q').boundingBox()).width, 'el buscador se queda sin sitio').toBeGreaterThan(110);
});

test('cambiar el idioma y el tema desde Filtros: un toque lleva hasta ellos', async ({ page }) => {
  const { toca, toques } = await abrir(page);
  await toca(page.locator('#abrirFiltros')); await toca(page.locator('#irAjustes')); expect(toques()).toBe(2);
  for (const s of ['#idioma', '#tema']) await expect(page.locator(s)).toBeInViewport({ ratio: 0.95 });
  await page.locator('#tema').selectOption('dark'); await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  const otro = (await page.evaluate(() => document.documentElement.lang)) === 'es' ? 'en' : 'es';
  await page.locator('#idioma').selectOption(otro); await expect(page.locator('html')).toHaveAttribute('lang', otro);
});

test('un disco que aún no ha salido no se puede marcar como escuchado ni busca su nota; uno ya salido sí', async ({ page, datos }) => {
  await abrir(page);
  const ids = await page.evaluate(async () => { const m = Object.keys((await (await fetch('data/inicio.json')).json()).meses).sort(), l = [];
    for (const k of m.slice(-3)) l.push(...(await (await fetch(`data/mes/${k}.json`)).json()).discos); return { no: l.find(d => d?.fecha > HOY && !d.n_resenas)?.id, si: DATOS.discos.find(d => d.fecha < HOY)?.id }; });
  expect(ids.no && ids.si).toBeTruthy();
  for (const [id, sale] of [[ids.si, true], [ids.no, false]]) {
    await page.goto('./#disco=' + id); await expect(page.locator('#fichaTitulo')).toBeVisible(); await expect(page.locator('#fGuardar')).toBeVisible();
    await expect(page.locator('#fEscuchado')).toHaveCount(sale ? 1 : 0);
  }
});

// N9.616 (mensaje 520): la flecha de la web y la del móvil llevaban a sitios distintos (tras volver una vez o recargar, la de la web iba a Novedades), y en un sello no había flecha
test('la flecha de la web y la del móvil vuelven a los mismos sitios', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'en el ordenador la vuelta es la del navegador');
  const disco = () => page.locator('#contenido .tarjeta[data-id], #contenido .ranking-disco').filter({ visible: true }).first(), ficha = page.locator('#ficha');
  const abrirDisco = async () => { await disco().click(); await expect(ficha).toBeVisible(); await expect(ficha).not.toHaveAttribute('aria-busy', 'true'); };
  const donde = () => page.evaluate(() => decodeURIComponent(location.search + location.hash));
  const idas = {
    'disco, artista, disco': async () => { await abrir(page, './?orden=mejor&anio=2025'); await abrirDisco(); await page.locator('#fichaArtista').click(); await expect(page.locator('#volver')).toBeVisible(); await abrirDisco(); },
    'género, disco, artista y recargar': async () => { await abrir(page, './?familia=country'); await abrirDisco(); await page.locator('#fichaArtista').click(); await expect(page.locator('#volver')).toBeVisible(); await page.reload(); await expect(page.locator('#volver')).toBeVisible(); },
    'buscar, artista, disco': async () => { await abrir(page, './?familia=country'); await page.locator('#q').click(); await page.keyboard.type('gee', { delay: 60 }); await expect.poll(donde).toContain('q=gee'); await page.locator('#sugerencias [data-artista]').first().click(); await expect(page.locator('#volver')).toBeVisible(); await abrirDisco(); },
    'disco, sello, disco': async () => { await abrir(page, './?orden=mejor&anio=2025'); await abrirDisco(); await page.locator('#fichaSello').click(); await expect(page.locator('#volver')).toBeVisible(); await abrirDisco(); },
  };
  for (const [nombre, ida] of Object.entries(idas)) await test.step(nombre, async () => {
    const vueltas = { web: [], movil: [] };
    for (const con of ['movil', 'web']) {
      await ida(); const paradas = con === 'movil' ? 3 : vueltas.movil.length;
      for (let i = 0; i < paradas; i++) {
        const antes = await donde(); if (con === 'movil' && /^\?(orden=mejor|familia)[^#]*$/.test(antes)) break;
        if (con === 'movil') await page.goBack(); else await ((await ficha.isVisible()) ? page.locator('#ficha .f-cerrar') : page.locator('#volver')).click();
        await expect.poll(donde).not.toBe(antes); await page.waitForTimeout(400); vueltas[con].push(await donde());
      }
    }
    expect(vueltas.movil.length).toBeGreaterThan(1); expect(vueltas.movil.join(' '), 'ninguna vuelta pasa por una pantalla que no se abrió').not.toContain('q=gee'); expect(vueltas.web, nombre).toEqual(vueltas.movil);
  });
});
