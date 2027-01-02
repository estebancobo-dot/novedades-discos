// La ficha de un disco y las listas de fin de año: cada disco con su hueco para la foto, y nada fuera de la pantalla.
const { abrirConParecidos, test, expect, preparar, abrir } = require('./web.cjs');
const sinDesborde = page => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

test('ficha: portada a todo el ancho y fotos en los otros discos', async ({ page, datos, isMobile }) => {
  await preparar(page); await abrir(page, 'mejor', datos);
  await abrirConParecidos(page);
  const ficha = page.locator('#ficha'), otros = ficha.locator('.mini');
  await expect(ficha).toBeVisible(); await expect(ficha).not.toHaveAttribute('aria-busy', 'true'); await expect(otros.first()).toBeAttached(); await expect(ficha).not.toHaveClass(/entrando/);      // (la portada llega a su sitio en 0,2 s)
  if (isMobile) expect.soft((await ficha.locator('.f-portada').boundingBox()).width, 'ancho de la portada').toBeGreaterThanOrEqual(page.viewportSize().width - 40);
  if (isMobile && page.viewportSize().height > 700) {      // N9.569: guardar, sin bajar
    const b = await ficha.locator('#fGuardar').boundingBox(); expect.soft(b.y + b.height, 'los botones de guardar caben en la primera pantalla').toBeLessThanOrEqual(page.viewportSize().height);
  }
  const m = await otros.evaluateAll(f => ({ n: f.length, hueco: f.filter(x => x.querySelector('.portada')).length, foto: f.filter(x => x.querySelector('.portada img')).length }));
  expect.soft(m.hueco, 'discos con sitio para la foto').toBe(m.n);
  expect.soft(m.foto, `con foto, de ${m.n}`).toBeGreaterThanOrEqual(m.n / 3);
  expect.soft(await sinDesborde(page), 'nada se sale a lo ancho').toBeLessThanOrEqual(0);
});

// N9.598 (mensaje 507): el disco y el artista eran dos diseños distintos
test('el disco y el artista tienen el mismo esquema y accesos directos a cada parte', async ({ page, datos, isMobile }) => {
  const mide = raiz => page.evaluate(s => { const q = document.querySelector(s), e = x => { const c = getComputedStyle(q.querySelector(x) || document.querySelector(x)); return [c.fontFamily, c.fontWeight, c.color].join('|'); }, y = x => (q.querySelector(x) || document.querySelector(x)).getBoundingClientRect().top;
    const disco = s === '#ficha', partes = disco ? ['.f-barra', '.f-portada', '.f-titulo', '.f-acciones', '.saltos'] : ['.pagina-barra', '.a-foto', '.a-nombre', '.f-acciones', '.saltos'];
    return { nombre: e(partes[2]), boton: e('.f-acciones button:not(.b-seguir)'), seguir: e('.b-seguir'), flecha: (disco ? q.querySelector('.f-cerrar') : document.querySelector('#volver')).innerHTML.replace(/\s+/g, ' ').trim(), fondo: getComputedStyle(disco ? q : document.body).backgroundColor, orden: partes.map(y).every((v, i, l) => !i || v > l[i - 1]) }; }, raiz);
  const salta = async raiz => { const n = await page.locator(`${raiz} .saltos button`).count(); expect(n).toBeGreaterThan(1);
    for (let i = 0; i < n; i++) { const b = page.locator(`${raiz} .saltos button`).nth(i); await b.click(); await expect.poll(() => page.evaluate(() => { const r = document.activeElement.getBoundingClientRect(); return r.top >= 40 && r.top < innerHeight * .9; }), `${raiz}: ${await b.innerText()}`).toBe(true); await page.evaluate(s => (s === '#ficha' ? document.querySelector('#ficha') : window).scrollTo(0, 0), raiz); } };
  const d = datos.top.find(x => x.portada && x.n_resenas > 3);
  await page.goto('./#disco=' + d.id); await page.locator('#ficha .f-cuerpo:not([aria-busy]) #fOir').waitFor(); const disco = await mide('#ficha'); await salta('#ficha');
  await page.goto('about:blank'); await page.goto('./?artista=Metallica'); await page.locator('.toda-discografia').waitFor(); const artista = await mide('#contenido'); await salta('#contenido');
  expect(disco.orden || !isMobile).toBe(true); expect(artista.orden).toBe(true);
  for (const k of ['nombre', 'boton', 'seguir', 'flecha', ...(isMobile ? ['fondo'] : [])]) expect.soft(artista[k], k).toBe(disco[k]);
  if (isMobile) { await expect(page.locator('.cab-fila')).toBeHidden(); expect((await page.locator('.pagina-barra').boundingBox()).height).toBeLessThanOrEqual(56); await page.locator('#buscarPagina').click(); await expect(page.locator('#q')).toBeFocused(); }
});

test('una foto que Deezer ha retirado no tapa la portada de la ficha', async ({ page, datos }) => {
  // N9.577: Deezer no da error: redirige a un dibujo genérico. Se simula la dirección final, que es lo que mira la web
  await page.addInitScript(() => { const pedir = window.fetch; window.fetch = (u, o) => o?.method === 'HEAD' && String(u).includes('dzcdn.net/')
    ? Promise.resolve({ url: 'https://cdn-images.dzcdn.net/images/cover/d41d8cd98f00b204e9800998ecf8427e/1000x1000-000000-80-0-0.webp' }) : pedir(u, o); });
  const ds = datos.top.filter(d => d.portada?.startsWith('pa:')).slice(0, 2), deezer = 'https://cdn-images.dzcdn.net/images/cover/0a/1000x1000-000000-80-0-0.jpg';
  await page.route('**/data/d/*.json', async r => { const x = await (await r.fetch()).json(); x.f.portada_grande = deezer; await r.fulfill({ json: x }); });
  const pedidas = []; page.on('request', r => { if (r.url() === deezer) pedidas.push(r.url()); }); await preparar(page);
  // lo que se ve, con la ficha ya entera: nuestra portada, y grande
  const seVe = () => page.locator('#ficha .f-portada img').evaluateAll(l => l.filter(i => i.complete && +getComputedStyle(i).opacity > .5).at(-1)?.src || '');
  for (const d of ds) { await page.goto('./?x=' + ds.indexOf(d) + '#disco=' + d.id); await expect(page.locator('#ficha')).toBeVisible(); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true');
    await expect.poll(seVe).toMatch(/portadas-\d+/); await page.waitForTimeout(600); expect(await seVe()).not.toContain('dzcdn'); }
  expect(pedidas, 'con una foto nuestra, la de Deezer ni se pide').toEqual([]);
});

test('una lista del año: sus discos con foto y, aparte, los que no están en la web', async ({ page, datos }) => {
  await preparar(page); await abrir(page, 'lista', datos);
  const m = await page.evaluate(() => { const l = pedirLista(`${estado.anio}-${estado.lista}`), c = [...document.querySelectorAll('#discosLista .tarjeta')]; return { n: c.length, foto: c.filter(x => x.querySelector('.portada img')).length, fuera: document.querySelectorAll('.lista-fuera li').length, son: l.d.length - l.h }; });
  expect.soft(m.foto, `con foto, de ${m.n}`).toBeGreaterThanOrEqual(m.n * .9); expect.soft(m.fuera, 'los que no están, en su parte').toBe(m.son);
  expect.soft(await sinDesborde(page), 'nada se sale a lo ancho').toBeLessThanOrEqual(0);
});

test('Mi música: lo guardado va primero', async ({ page, datos }) => {
  // dos discos de artistas que tienen más: así también hay «De tus artistas»
  const veces = datos.top.reduce((m, d) => m.set(d.artista, (m.get(d.artista) || 0) + 1), new Map()), dos = [...datos.top].sort((a, b) => veces.get(b.artista) - veces.get(a.artista)).filter((d, i, l) => l.findIndex(x => x.artista === d.artista) === i).slice(0, 2);
  await preparar(page, { guardados: Object.fromEntries(dos.map(d => [d.id, { t: d.titulo, a: d.artista, e: { luego: 1 } }])) });
  await page.goto('./?milista=1');
  await expect(page.locator('#contenido [data-seccion="lista-luego"] [data-id]')).toHaveCount(2);
  const ids = await page.locator('#contenido [data-id]').evaluateAll(f => f.map(x => x.dataset.id));
  expect(ids.slice(0, 2).sort()).toEqual(dos.map(d => d.id).sort());
});

test('la foto del artista se pide directa; sin ella, la portada de su último disco, y sin nada su inicial', async ({ page }) => {
  const H = '63ee5c28add70150aaff4f33371ab5a5'; let foto = H;
  await page.route('**/data/artistas/turnstile.json*', async r => { const x = await (await r.fetch()).json(); x.artistas[0].dz = { id: 1, fans: 9, foto }; x.parecidos = [{ k: 'a', n: 'A', dz: 2, foto: H }, { k: 'b', n: '(Black Sabbath)' }, { k: 'c', n: 'C', dz: 3, foto: '' }]; await r.fulfill({ json: x }); });
  await page.goto('./?artista=Turnstile');
  await expect(page.locator('.a-foto img')).toHaveAttribute('src', `https://cdn-images.dzcdn.net/images/artist/${H}/500x500-000000-80-0-0.jpg`);
  await expect(page.locator('.a-par img')).toHaveCount(1); await expect(page.locator('.a-par img')).toHaveAttribute('src', new RegExp(`${H}/120x120`));
  expect(await page.locator('.a-par:not(:has(img))').evaluateAll(l => l.map(b => getComputedStyle(b, '::before').content))).toEqual(['"B"', '"C"']);
  foto = ''; await page.reload();
  await expect(page.locator('.a-foto-disco img')).toHaveAttribute('alt', /^Portada de |cover$/); await expect(page.locator('a.a-foto')).toHaveCount(0);      // sin foto, la portada de su último disco
  const [volver, nombre] = await Promise.all(['.pagina-barra .volver', '.a-nombre'].map(s => page.locator(s).first().boundingBox()));
  if (volver && nombre) expect(nombre.y >= volver.y + volver.height || nombre.x >= volver.x + volver.width, `«←» pisa el nombre: ${JSON.stringify([volver, nombre])}`).toBe(true);
});

test('mensaje 667 · la página del artista enseña su web y sus perfiles, y la del disco su artículo de Wikipedia', async ({ page, datos }) => {
  await page.route('**/data/artistas/turnstile.json*', async r => { const x = await (await r.fetch()).json(); x.artistas[0].enlaces = { web: 'https://grupo.test/', spotify: 'https://open.spotify.com/artist/1', instagram: 'https://www.instagram.com/x', otro: 'https://otro.test/', tidal: 'javascript:alert(1)' }; await r.fulfill({ json: x }); });
  await page.goto('./?artista=Turnstile'); const red = page.locator('[data-seccion="a-red"] a'); await expect(red.first()).toBeVisible();
  expect(await red.evaluateAll(l => l.map(a => [a.dataset.enlace, a.href]))).toEqual([['web', 'https://grupo.test/'], ['spotify', 'https://open.spotify.com/artist/1'], ['instagram', 'https://www.instagram.com/x']]);
  const id = datos.top[0].id, articulo = 'https://en.wikipedia.org/wiki/Uno'; await page.route(`**/data/d/${id}.json*`, async r => { const x = await (await r.fetch()).json(); (x.f || x).enlaces = { ...(x.f || x).enlaces, wikipedia: articulo }; await r.fulfill({ json: x }); });
  await page.goto(`./?orden=mejor#disco=${id}`); await expect(page.locator('#ficha [data-enlace="wikipedia"]')).toHaveAttribute('href', articulo);
});

test('mensaje 669 · quien no está en MusicBrainz lleva la foto que ya tenemos, y quien no tiene en Deezer la libre de Wikimedia Commons con su autoría', async ({ page }) => {
  let cambia = x => { x.dz = { id: 7, fans: 9, foto: '63ee5c28add70150aaff4f33371ab5a5' }; x.artistas = []; };
  await page.route('**/data/artistas/turnstile.json*', async r => { const x = await (await r.fetch()).json(); cambia(x); await r.fulfill({ json: x }); });
  await page.route('https://commons.wikimedia.org/**', r => r.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>' }));
  await page.goto('./?artista=Turnstile'); await expect(page.locator('a.a-foto')).toHaveAttribute('href', 'https://www.deezer.com/artist/7');
  cambia = x => { x.artistas[0].dz = { id: 1, fans: 9, foto: '' }; x.artistas[0].commons = 'Uno & dos.jpg'; }; await page.reload();
  await expect(page.locator('.a-foto img')).toHaveAttribute('src', 'https://commons.wikimedia.org/wiki/Special:FilePath/Uno%20%26%20dos.jpg?width=500');
  await expect(page.locator('[data-seccion="a-fuentes"] a[href="https://commons.wikimedia.org/wiki/File:Uno%20%26%20dos.jpg"]')).toHaveText('Wikimedia Commons');
  expect(await page.evaluate(() => fotoArtista({}, 'The Uno', [{ portada: null }]))).toContain('>U</span>');
});

test('nada se corta por la derecha, del móvil estrecho a la tableta y el ordenador', async ({ page, datos }, info) => {
  test.skip(info.project.name !== 'movil-es', 'cambia el ancho ella misma: una vez basta'); test.setTimeout(120000);
  const cortados = () => page.evaluate(() => {
    const raiz = document.querySelector('#ficha[open], dialog[open]') || document.body, tope = Math.min(innerWidth, raiz.getBoundingClientRect().right) + 1, mal = [];
    for (const e of raiz.querySelectorAll('*')) {
      const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.right <= tope || getComputedStyle(e).position === 'fixed' || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      // lo que se desliza con el dedo (géneros, botones de la ficha) no está cortado; lo que solo se esconde (overflow: hidden), sí
      let desliza = false; for (let q = e.parentElement; q && q !== raiz; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowX) && q.getBoundingClientRect().right <= tope) desliza = true;
      if (!desliza) mal.push(`${e.tagName}.${String(e.className).slice(0, 30)}`);
    }
    return [...new Set(mal)].slice(0, 6);
  });
  const d = datos.top[0], V = ['./', './?orden=mejor', './?orden=calendario', './?milista=1', './?artista=' + encodeURIComponent(d.artista), './#disco=' + d.id];
  for (const [w, h] of [[320, 640], [412, 839], [600, 960], [768, 1024], [863, 360], [1280, 800]]) {
    await page.setViewportSize({ width: w, height: h });
    for (const u of V) { await page.goto('about:blank'); await page.goto(u); await page.locator(u.includes('#') ? '#ficha[open] .f-titulo' : '#contenido:not([aria-busy]) *').first().waitFor(); await page.waitForTimeout(300); expect.soft(await cortados(), `${u} a ${w} px`).toEqual([]); }
  }
});

test('ficha entera: ningún título pegado a lo de debajo y ninguna explicación repetida', async ({ page, datos }) => {      // 23-dic: la nota de la lupa salía dos veces y «Qué dice la crítica» tocaba la reseña
  for (const d of [datos.top[0], ...datos.inicio.discos.slice(0, 2)]) {
    await page.goto('about:blank'); await page.goto('./#disco=' + d.id); await page.locator('#ficha[open] .f-titulo').waitFor(); await expect(page.locator('#ficha')).not.toHaveAttribute('aria-busy', 'true');
    const mal = await page.locator('#ficha').evaluate(f => { const pegados = [...f.querySelectorAll('.f-cuerpo h2, .f-cuerpo h3')].filter(h => { const n = h.nextElementSibling; return n?.getBoundingClientRect().height && h.offsetHeight && n.getBoundingClientRect().top - h.getBoundingClientRect().bottom < 3; }).map(h => h.textContent);
      const frases = [...f.querySelectorAll('p.aviso')].map(p => p.textContent.trim()).filter(x => x.length > 40); return { pegados, repetidas: frases.filter((x, i) => frases.indexOf(x) !== i) }; });
    expect.soft(mal, d.id).toEqual({ pegados: [], repetidas: [] });
  }
});

// N9.641 y N9.642 (mensaje 547): secciones distintas en cada página, un buscador en medio y partes sin nada
test('disco y artista: las mismas partes, el mismo aire, ninguna vacía y sin buscador en medio', async ({ page, datos }) => {
  const mide = () => page.evaluate(() => { const l = [...document.querySelectorAll('.parte, [data-seccion=artista-discos]')].filter(x => x.offsetParent), c = l.map(x => x.getBoundingClientRect());
    return { n: l.length, sinTitulo: l.filter(x => x.firstElementChild.tagName !== 'H2').length, vacias: l.filter(x => x.children.length < 2 || x.offsetHeight - x.children[0].offsetHeight < 30).map(x => x.dataset.seccion),
      aires: [...new Set(c.slice(1).map((r, i) => Math.round(r.top - c[i].bottom)))], letra: [...new Set(l.map(x => { const e = getComputedStyle(x.querySelector('h2')); return e.fontFamily + e.fontSize; }))], buscador: !!document.querySelector('#contenido [data-disco-q]') }; });
  await page.goto('./#disco=' + datos.top.find(x => x.portada && x.n_resenas > 3).id); await page.locator('#ficha .f-cuerpo:not([aria-busy]) #fOir').waitFor(); await page.waitForLoadState('networkidle'); const disco = await mide();
  await page.goto('about:blank'); await page.goto('./?artista=Metallica'); await page.locator('.toda-discografia').waitFor(); await page.waitForLoadState('networkidle'); const artista = await mide();
  expect(disco.n).toBeGreaterThan(4); expect(artista.n).toBeGreaterThan(4);
  for (const m of [disco, artista]) expect.soft(m).toMatchObject({ sinTitulo: 0, vacias: [], buscador: false, aires: [40] });
  expect(artista.letra).toEqual(disco.letra); expect(disco.letra).toHaveLength(1);
});

test('la discografía entera es otra pantalla y «atrás» vuelve al mismo sitio del artista', async ({ page }) => {
  await page.goto('./?artista=Metallica'); const ver = page.locator('.toda-discografia a'); await ver.scrollIntoViewIfNeeded(); await page.waitForLoadState('networkidle');
  const alto = await page.evaluate(() => scrollY); await ver.click(); await expect(page.locator('[data-disco-q]')).toBeVisible(); await expect(page.locator('.artista-cab')).toHaveCount(0); await expect(page).toHaveURL(/dtipo=album/);
  expect(await page.evaluate(() => scrollY)).toBe(0); await page.locator('[data-disco-tipo="directo"]').click(); await expect(page.locator('.discografia li')).toHaveCount(60);
  await page.reload(); await expect(page.locator('[data-disco-tipo="directo"]')).toHaveAttribute('aria-pressed', 'true');
  await page.goBack(); await expect(page.locator('.artista-cab')).toBeVisible(); await expect.poll(async () => Math.abs(await page.evaluate(() => scrollY) - alto)).toBeLessThan(4);
});

test('un disco que aún no ha salido no ofrece buscarlo en los servicios ni comprarlo', async ({ page }) => {
  await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'));
  const id = await page.evaluate(() => DATOS.discos.find(d => d.fecha > HOY && !d.n_resenas)?.id); test.skip(!id, 'hoy no hay ninguno en la portada');
  await page.goto('./#disco=' + id); await page.locator('#ficha[open]:not([aria-busy]) .f-cuerpo').waitFor(); await page.waitForLoadState('networkidle');
  await expect(page.locator('#ficha .enlaces a.busqueda')).toHaveCount(0); await expect(page.locator('#fCritica')).toHaveCount(0); await expect(page.locator('#ficha .f-sin-nota')).toHaveCount(0);
});

test('mensaje 552 · en la página del artista solo están los discos que tenemos; el resto no sale ni pide sus portadas hasta pulsar el botón', async ({ page }) => {
  const pedidas = []; page.on('request', r => { if (/coverartarchive\.org/.test(r.url())) pedidas.push(r.url()); });
  await page.goto('./?artista=Metallica'); const boton = page.locator('.toda-discografia a'); await boton.scrollIntoViewIfNeeded(); await page.waitForLoadState('networkidle');
  await expect(page.locator('.discografia li')).toHaveCount(0); expect(pedidas).toEqual([]);
  expect(await page.evaluate(() => [...document.querySelectorAll('#contenido .tarjeta')].every(x => POR_ID[x.dataset.id]))).toBe(true); expect((await boton.boundingBox()).height).toBeGreaterThanOrEqual(44);
  await boton.click(); await expect(page.locator('.discografia li').first()).toBeVisible(); await expect.poll(() => pedidas.length).toBeGreaterThan(0);
});
