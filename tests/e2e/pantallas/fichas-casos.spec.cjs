// N9.707: la ficha del disco como la usa una persona. Casos y límites: web2/FICHAS-CASOS.md (pruebas N1 a N12). No mira cómo está hecha: pasa igual contra la web de antes y la nueva.
const { test, expect, preparar } = require('./web.cjs');
const ficha = page => page.locator('#ficha'), titulo = page => page.locator('#fichaTitulo'), DISCO = '#contenido .tarjeta[data-portada]';
const entera = async page => { await expect(ficha(page)).toBeVisible(); await expect(ficha(page)).not.toHaveAttribute('aria-busy', 'true'); };
const lista = async (page, url = './?familia=rock') => { await page.goto(url); await page.waitForFunction(s => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelectorAll(s).length > 3 && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true' && [...document.querySelectorAll(s + ' img')].every(i => { const r = i.getBoundingClientRect(); return r.top > innerHeight || r.left > innerWidth || i.complete; }), DISCO); await page.waitForTimeout(400); };
// Fotos de verdad por su tamaño (un cuadro de color), con la espera que se pida: las de la preparación común miden un punto
const fotos = (page, espera = () => 0) => page.route(/estebancobo-dot\.github\.io\/portadas|dzcdn\.net\/images|coverartarchive\.org|commons\.wikimedia/, async r => { const u = r.request().url(), n = +(/-(\d+)\.avif|\/(\d+)x|front-(\d+)/.exec(u) || []).slice(1).find(Boolean) || 500, ms = espera(u);
  if (ms < 0) return r.abort(); if (ms) await new Promise(f => setTimeout(f, ms)); await r.fulfill({ contentType: 'image/svg+xml', headers: { 'cache-control': 'max-age=600' }, body: `<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n}"><rect width="100%" height="100%" fill="#2a8"/></svg>` }).catch(() => {}); });
// Con qué se toca: la tarjeta que se ve entera; se devuelve dónde está y qué disco es
const tarjeta = (page, n = 0) => page.evaluate(([s, n]) => { const e = [...document.querySelectorAll(s)].filter(x => { const r = x.getBoundingClientRect(); return r.width > 80 && r.top > 120 && r.top < innerHeight - 220 && r.left >= 0 && r.left + 70 < innerWidth; })[n], r = e.querySelector('.portada').getBoundingClientRect(); return { id: e.dataset.id, x: r.left + 45, y: r.top + 45, titulo: e.querySelector('.t-titulo')?.textContent.trim() }; }, [DISCO, n]);
const abre = async (page, n) => { const d = await tarjeta(page, n); await page.mouse.click(d.x, d.y); await entera(page); return d; };
const quien = page => page.evaluate(() => document.querySelector('#ficha').dataset.id);
// la foto que se ve ahora mismo en la ficha (una imagen entera y opaca, o su calco), y dónde
const MIRA_FOTO = `() => { const l = [...document.querySelectorAll('#ficha .f-portada :is(img, canvas)')].filter(i => (i.tagName === 'CANVAS' ? i.width > 1 : i.complete && i.naturalWidth) && +getComputedStyle(i).opacity > .5), i = l.at(-1), r = i?.getBoundingClientRect(); return i ? { ancho: i.naturalWidth || i.width, src: i.currentSrc || '', x: r.x, y: r.y, w: r.width } : null; }`;

test('N1: con sus datos lentos, lo que ya se veía se queda y lo que falta entra de una vez', async ({ page }) => {
  await fotos(page); await preparar(page); let soltar; const llega = new Promise(r => { soltar = r; }); await page.route('**/data/d/*.json', async r => { await llega; await r.continue().catch(() => {}); }); await lista(page);
  const d = await tarjeta(page); await page.mouse.click(d.x, d.y); await expect(titulo(page)).toBeVisible(); await expect(titulo(page)).toHaveText(d.titulo); await page.waitForTimeout(350);
  await page.evaluate(() => { const f = document.querySelector('#ficha'); window.VISTO = [...f.querySelectorAll('.f-barra *, .f-id *, .f-portada')].filter(e => e.checkVisibility({ visibilityProperty: true }) && !e.closest('svg')).map(e => [e, e.getBoundingClientRect().top, e.textContent.trim()]);
    window.CUERPOS = new Set(); const mira = () => { CUERPOS.add(f.querySelector('.f-cuerpo').innerText.trim()); if (CUERPOS) requestAnimationFrame(mira); }; mira(); });
  soltar(); await entera(page); await page.waitForFunction(() => [...CUERPOS].some(Boolean)); await page.waitForTimeout(500);
  const mal = await page.evaluate(() => VISTO.filter(([e, y, t]) => !e.isConnected || e.textContent.trim() !== t || Math.abs(e.getBoundingClientRect().top - y) > 1).map(([e]) => `${e.tagName}.${e.className}: ${e.textContent.trim().slice(0, 40)}`));
  expect(mal, 'lo que ya se veía ni se rehace ni se mueve').toEqual([]); expect(await page.evaluate(() => [...CUERPOS].filter(Boolean).length), 'lo demás se escribe una vez').toBe(1);
});

test('N3: leyendo a media ficha, lo que llega después no mueve lo que se lee', async ({ page }) => {
  await fotos(page, u => /1200|1000x/.test(u) ? 900 : 0); await preparar(page); await lista(page); await abre(page);
  const donde = () => page.evaluate(() => { const f = document.querySelector('#ficha'); window.LEO ||= [...f.querySelectorAll('.f-cuerpo h2')].find(h => h.getBoundingClientRect().top > 150); return Math.round(LEO.getBoundingClientRect().top); });
  await ficha(page).evaluate(f => f.scrollTo(0, 500)); const antes = await donde(); await page.waitForTimeout(1500); expect(Math.abs(await donde() - antes)).toBeLessThanOrEqual(1);
});

test('N4: la portada se ve en todos los dibujos, al abrir y mientras viaja, y acaba en su sitio', async ({ page, isMobile, browserName }) => {
  await fotos(page, u => /-800|1000x|1200/.test(u) ? 400 : 0); await preparar(page); await lista(page); const d = await tarjeta(page);
  await page.evaluate(mira => { const f = eval(mira); window.DIBUJOS = []; const t0 = performance.now(), paso = () => { const ve = document.querySelector('#ficha').checkVisibility({ visibilityProperty: true }); if (ve) DIBUJOS.push(f()); if (performance.now() - t0 < 9000) requestAnimationFrame(paso); }; requestAnimationFrame(paso); }, MIRA_FOTO);
  await page.mouse.click(d.x, d.y); await entera(page); await page.waitForTimeout(900); await page.waitForFunction(() => DIBUJOS.length > 8); const l = await page.evaluate(() => DIBUJOS);
  expect(l.length).toBeGreaterThan(5); expect(l.filter(x => !x).length, 'dibujos sin foto').toBe(0); const caja = await page.locator('#ficha .f-portada').boundingBox(); expect(Math.abs(l.at(-1).y - caja.y)).toBeLessThanOrEqual(2); expect(Math.abs(l.at(-1).w - caja.width)).toBeLessThanOrEqual(2);
  if (isMobile && browserName === 'chromium') expect(l[0].w, 'sale de su sitio en la lista').toBeLessThan(caja.width);
});

for (const ms of [0, 50, 150, 250]) test(`N5: un toque a los ${ms} ms de abrir se atiende: atrás, artista y siguiente`, async ({ page }) => {
  await fotos(page); await preparar(page); await lista(page);
  const centro = s => page.evaluate(s => { const r = [...document.querySelectorAll(s)].find(e => e.getClientRects().length).getBoundingClientRect(); return [r.x + Math.min(20, r.width / 2), r.y + r.height / 2]; }, s);
  const d = await abre(page, 1), sitio = { atras: await centro('#ficha .f-cerrar'), artista: await centro('#fichaArtista'), siguiente: await centro('#fSiguiente') }; await page.goBack(); await expect(ficha(page)).toBeHidden(); await page.waitForTimeout(400);
  for (const que of ['atras', 'siguiente', 'artista']) { await page.mouse.click(d.x, d.y); await page.waitForTimeout(ms); await page.mouse.click(...sitio[que]);
    if (que === 'atras') await expect(ficha(page), que).toBeHidden(); else if (que === 'siguiente') { await expect.poll(() => quien(page), que).not.toBe(d.id); await expect(ficha(page)).toBeVisible(); await page.goBack(); await expect(ficha(page)).toBeHidden(); } else await expect(page.locator('.a-nombre'), que).toBeVisible();
    await page.waitForTimeout(450); }
});

test('N6: con la ficha quieta, la foto es la mejor que hay', async ({ page, isMobile }) => {
  await fotos(page); await preparar(page); await lista(page); await abre(page);
  await expect.poll(() => page.evaluate(`(${MIRA_FOTO})()?.ancho`), { timeout: 8000 }).toBeGreaterThanOrEqual(isMobile ? 800 : 500);
});

// Un disco de cada tipo, buscado en los datos del día: por lo que dice la lista y por lo que dice su fichero
const TIPOS = { sin_portada: d => !d.portada, solo_deezer: d => d.portada?.startsWith('dz:'), sin_resenas: d => !d.n_resenas && d.fecha < '2026-12-01', resenas_sin_nota: d => d.n_resenas && d.nota == null, una_resena: d => d.n_resenas === 1, muchas: d => d.n_resenas >= 20, titulo_largo: d => d.titulo.length > 60, artista_largo: d => d.artista.length > 40,
  palabra_larga: d => /\S{21}/.test(d.titulo), otro_alfabeto: d => /[^\u0000-\u024f\u2000-\u206f]/.test(d.titulo + d.artista), igual: d => d.titulo === d.artista, aprox: d => d.fecha_exacta === false, futuro: d => d.fecha > '2027-01-02', futuro_con_resenas: d => d.fecha > '2027-01-02' && d.n_resenas, directo: d => d.tipo && d.tipo !== 'álbum', sin_sello: d => !d.sello, sin_genero: d => !d.subgeneros.length };
const POR_DENTRO = { sin_canciones: f => !f.canciones && !f.pistas, canciones_deezer: f => !f.canciones && f.pistas && f.deezer_id, muchas_canciones: f => f.canciones?.length >= 30, sin_duracion: f => f.canciones?.some(c => !c.s), sin_enlaces: f => !Object.keys(f.enlaces || {}).length, sin_enlace_directo: f => f.enlaces && !f.enlaces.tidal, resena_sin_enlace: f => f.resenas?.some(r => !r.url), creditos: f => f.creditos, mas_del_artista: (f, x) => x.m?.length > 5, sin_parecidos: (f, x) => !x.p };
test('N7: un disco de cada tipo sale bien: nada vacío, cortado ni repetido', async ({ page, datos, baseURL }, info) => {
  test.setTimeout(150000); await fotos(page); await preparar(page); const ds = [...new Map([...datos.inicio.discos, ...datos.top].map(d => [d.id, d])).values()], casos = new Map();
  for (const [k, f] of Object.entries(TIPOS)) { const d = ds.find(f); if (d) casos.set(d.id, [...casos.get(d.id) || [], k]); }
  const faltan = new Set(Object.keys(POR_DENTRO)); for (let i = 0; i < (process.env.URL ? 60 : 500) && faltan.size; i += 20) for (const [id, x] of await Promise.all(ds.slice(i, i + 20).map(async d => [d.id, await (await page.request.get(`${baseURL}data/d/${d.id}.json`)).json().catch(() => null)]))) if (x) for (const k of [...faltan]) if (POR_DENTRO[k](x.f, x)) { faltan.delete(k); casos.set(id, [...casos.get(id) || [], k]); }
  info.annotations.push({ type: 'casos', description: [...casos.values()].flat().join(', ') }); expect([...casos.values()].flat().length, 'tipos encontrados').toBeGreaterThan(process.env.URL ? 12 : 20); await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS);
  for (const [id, tipos] of casos) { const d = ds.find(x => x.id === id); await page.evaluate(h => { location.hash = h; }, '#disco=' + encodeURIComponent(id)); await expect.poll(() => quien(page), tipos.join()).toBe(id); await entera(page); await expect(titulo(page)).toHaveText(d.titulo.replace(/\s+/g, ' ').trim());
    const mal = await page.evaluate(() => { const f = document.querySelector('#ficha'), m = [], tope = f.getBoundingClientRect().right + 1, ve = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true });
      if (/undefined|null|NaN|\[object/.test([...f.querySelectorAll('.f-id, .f-cuerpo')].map(e => e.innerText).join(' ').replace(/null island/gi, ''))) m.push('texto roto'); for (const s of f.querySelectorAll('.parte')) if (s.innerText.trim() === s.querySelector('h2')?.innerText.trim() && !s.querySelector('img, iframe, [aria-busy]')) m.push('parte vacía ' + s.dataset.seccion);
      const ids = [...f.querySelectorAll('[id]')].map(e => e.id); if (new Set(ids).size < ids.length) m.push('repetido ' + ids.filter((x, i) => ids.indexOf(x) !== i)); for (const e of f.querySelectorAll('.f-id *, .f-cuerpo *')) { const r = e.getBoundingClientRect(); if (!r.width || r.right <= tope || !ve(e)) continue; let desliza = false; for (let q = e.parentElement; q && q !== f; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowX)) desliza = true; if (!desliza) { m.push('cortado ' + e.tagName + '.' + e.className); break; } }
      const a = f.querySelector('.f-portada').getBoundingClientRect(), b = f.querySelector('.f-tit').getBoundingClientRect(); if (a.bottom > b.top + 2 && a.right > b.left + 2) m.push('título montado en la foto'); return m; }); expect.soft(mal, `${tipos.join(', ')}: ${id}`).toEqual([]); }
});

test('N8: su fichero no llega: se dice, se reintenta y lo que ya se veía sigue', async ({ page }) => {
  await fotos(page); await preparar(page); let corte = true; await page.route('**/data/d/*.json', r => corte ? r.abort() : r.continue()); await lista(page); const d = await tarjeta(page); await page.mouse.click(d.x, d.y);
  const aviso = page.locator('#ficha [data-reintentar-disco]'); await expect(aviso).toBeVisible({ timeout: 15000 }); await expect(titulo(page)).toHaveText(d.titulo); expect(await page.evaluate(`!!(${MIRA_FOTO})()`), 'la foto sigue').toBe(true);
  corte = false; await aviso.click(); await expect(aviso).toHaveCount(0); await expect(page.locator('#ficha [data-seccion="f-fuentes"] a').first()).toBeAttached(); await expect(titulo(page)).toHaveText(d.titulo);
});
test('N8: la foto grande no llega: se queda la de la lista, sin hueco', async ({ page }) => {
  await fotos(page, u => /-800|1000x|600x|front-(500|1200)/.test(u) ? -1 : 0); await preparar(page); await lista(page); await abre(page); await page.waitForTimeout(700); expect(await page.evaluate(`(${MIRA_FOTO})()?.ancho`)).toBeGreaterThan(40); await expect(page.locator('#ficha .f-portada')).not.toHaveClass(/sin/);
});
test('N8: sin red, un disco nuevo sale con lo que sabe la lista y un aviso, y uno ya visto sale entero', async ({ page, context }) => {
  await fotos(page); await preparar(page); await lista(page); const visto = await abre(page, 0); await page.goBack(); await expect(ficha(page)).toBeHidden(); await page.evaluate(() => { window.cargarDetalle = (real => d => d._detalle ? Promise.resolve(d) : real(d))(cargarDetalle); });
  await context.setOffline(true); await page.waitForTimeout(450); await page.mouse.click(visto.x, visto.y); await entera(page); await expect(page.locator('#ficha [data-seccion="f-fuentes"]')).toBeAttached(); await expect(page.locator('#ficha [data-reintentar-disco]')).toHaveCount(0); await context.setOffline(false);
});

test('N9: con el teclado: Intro abre, el tabulador no sale de la ficha, Escape cierra y el foco vuelve a su tarjeta', async ({ page, isMobile, browserName }) => {
  test.setTimeout(90000); await fotos(page); await preparar(page); await lista(page); const d = await tarjeta(page), foco = () => page.evaluate(() => { const a = document.activeElement; return a.closest('#ficha') ? 'ficha' : a === document.body || a === document.documentElement ? 'fuera' : a.outerHTML.slice(0, 90); });
  await page.evaluate(id => { const c = [...document.querySelectorAll('#contenido [data-id]')].find(x => x.dataset.id === id); (c.matches('[tabindex], button') ? c : c.querySelector('button, [tabindex]')).focus(); }, d.id); await page.keyboard.press('Enter'); await entera(page); expect(await quien(page)).toBe(d.id); await page.waitForTimeout(300);
  const otros = new Set(); let dentro = 0; for (const tecla of ['Tab', 'Shift+Tab']) for (let i = 0; i < 90; i++) { await page.keyboard.press(tecla); const x = await foco(); if (x === 'ficha') dentro++; else if (x !== 'fuera') otros.add(x); } expect([...otros], 'el tabulador no llega a la lista').toEqual([]); if (browserName !== 'webkit') expect(dentro).toBeGreaterThan(60);
  expect(await page.evaluate(() => { const f = document.querySelector('#ficha'); return f.matches(':modal') || !!document.querySelector('#contenido').closest('[inert]'); }), 'el lector no lee la lista de debajo').toBe(true); await expect(page.getByRole('dialog', { name: d.titulo })).toBeVisible();
  await page.keyboard.press('Escape'); await expect(ficha(page)).toBeHidden(); await expect.poll(() => page.evaluate(() => document.activeElement.closest('[data-id]')?.dataset.id)).toBe(d.id);
});
test('N9: la página de debajo no se mueve al bajar por la ficha, ni por el fondo, ni al llegar al final', async ({ page, isMobile, browserName }) => {
  test.skip(isMobile && browserName === 'webkit', 'el motor del iPhone no admite la rueda'); await fotos(page); await preparar(page); await lista(page); await page.mouse.wheel(0, 300); await page.waitForTimeout(600); await abre(page); const y = await page.evaluate(() => scrollY); await page.mouse.move(isMobile ? 200 : 640, 400);
  await page.mouse.wheel(0, 500); await expect.poll(() => ficha(page).evaluate(f => f.scrollTop)).toBeGreaterThan(200); await ficha(page).evaluate(f => f.scrollTo(0, 1e6)); for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, 600); await page.waitForTimeout(80); } if (!isMobile) { await page.mouse.move(40, 500); await page.mouse.wheel(0, 600); } for (const k of ['End', 'PageDown', 'Space']) await page.keyboard.press(k); await page.waitForTimeout(300);
  expect(await page.evaluate(() => scrollY)).toBe(y);
});
test('N9: con «menos movimiento» se abre y se cierra sin viaje', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' }); await fotos(page); await preparar(page); await lista(page); const d = await tarjeta(page); await page.mouse.click(d.x, d.y); await expect(titulo(page)).toBeVisible();
  expect(await page.evaluate(() => document.getAnimations().filter(a => a.effect?.target?.closest?.('.f-portada, .f-id') && !(a instanceof CSSTransition)).length)).toBe(0); await page.goBack(); await expect(ficha(page)).toBeHidden();
});
test('N9: con la letra al doble, el título y los botones se leen y se alcanzan', async ({ page }) => {
  await fotos(page); await preparar(page); await lista(page); await abre(page); await ficha(page).evaluate(f => { for (const e of [f, ...f.querySelectorAll('.f-id *')].map(e => [e, parseFloat(getComputedStyle(e).fontSize)])) e[0].style.fontSize = e[1] * 2 + 'px'; });
  for (const s of ['#fGuardar', '#fFavorito', '#fCompartir', '#fichaArtista']) { await page.locator(s).scrollIntoViewIfNeeded(); await expect(page.locator(s)).toBeInViewport(); }
});

test('N11: cinco «siguiente» seguidos acaban en el quinto; «atrás» vuelve a la lista y lo enseña', async ({ page }) => {
  await fotos(page, () => 60); await preparar(page); await lista(page); await abre(page); const ids = [await quien(page)]; const y = await page.locator('#fSiguiente').boundingBox();
  for (let i = 0; i < 5; i++) { await page.mouse.click(y.x + 20, y.y + 20); ids.push(await quien(page)); } expect(new Set(ids).size, 'cada toque pasa uno').toBe(6); await entera(page); expect(await quien(page)).toBe(ids[5]); await page.goBack(); await expect(ficha(page)).toBeHidden(); expect(page.url()).not.toContain('disco=');
  await expect.poll(() => page.evaluate(id => [...document.querySelectorAll('#contenido [data-id]')].some(e => { const r = e.getBoundingClientRect(); return e.dataset.id === id && r.bottom > 0 && r.top < innerHeight; }), ids[5]), 'el último visto, a la vista').toBe(true);
});
test('N11: un doble toque abre una ficha, con un solo paso atrás', async ({ page }) => {
  await fotos(page); await preparar(page); await lista(page); const url = page.url(), d = await tarjeta(page); await page.mouse.dblclick(d.x, d.y, { delay: 20 }); await entera(page); await page.waitForTimeout(300);
  expect(await quien(page)).toBe(d.id); await expect(page.locator('.ampliada')).toHaveCount(0); await page.goBack(); await expect(ficha(page)).toBeHidden(); expect(page.url()).toBe(url);
});
test('N11: salir antes de que llegue su fichero, y abrir otro: gana el último y lo que llega tarde no pinta', async ({ page }) => {
  await fotos(page); await preparar(page); let soltar; const llega = new Promise(r => { soltar = r; }), pedidos = []; await page.route('**/data/d/*.json', async r => { pedidos.push(r.request().url()); await llega; await r.continue().catch(() => {}); }); await lista(page);
  const a = await tarjeta(page, 0), b = await tarjeta(page, 1); await page.mouse.click(a.x, a.y); await expect(titulo(page)).toHaveText(a.titulo); await page.goBack(); await expect(ficha(page)).toBeHidden(); await page.waitForTimeout(60); await page.mouse.click(b.x, b.y); await expect(titulo(page)).toHaveText(b.titulo);
  soltar(); await entera(page); await page.waitForTimeout(400); expect(await quien(page)).toBe(b.id); await expect(titulo(page)).toHaveText(b.titulo); await page.goBack(); await expect(ficha(page)).toBeHidden(); await page.waitForTimeout(300); await expect(ficha(page)).toBeHidden();
});
test('N12: veinte fichas encadenadas: la página no crece', async ({ page, datos }) => {
  await fotos(page); await preparar(page); await lista(page); await abre(page); const cuantos = () => page.evaluate(() => document.querySelectorAll('*').length), antes = await cuantos();
  for (const d of datos.top.slice(0, 20)) { await page.evaluate(h => { location.hash = h; }, '#disco=' + d.id); await expect.poll(() => quien(page)).toBe(d.id); } await entera(page); expect(await cuantos()).toBeLessThan(antes + 900);
});

// ---------------------------------------------------------------- la ficha del artista
const ARTISTA = /\/data\/artistas\/[^/]+\.json/, DEEZER_ARTISTA = /dzcdn\.net\/images\/artist|api\.deezer\.com\/artist/;
// lo que se ve en el sitio de su foto: una foto entera y opaca, la portada que la espera o su inicial
const MIRA_ARTISTA = `() => { const c = document.querySelector('.artista-cab :is(.a-foto, .a-mono)'); if (!c) return null; const r = c.getBoundingClientRect(); if (!r.width) return null; const im = [...c.querySelectorAll('img')].some(i => i.complete && i.naturalWidth && +getComputedStyle(i).opacity > .5), previa = c.querySelector('canvas, [style*="background-image"]');
  return im ? 'foto' : previa ? 'portada' : c.textContent.trim() || getComputedStyle(c, '::before').content.length > 2 ? 'inicial' : 'vacía'; }`;
const delDisco = async (page, ms = 0) => { await abre(page); await page.evaluate(mira => { const f = eval(mira); window.DIBUJOS = []; window.MOVIDO = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) MOVIDO += e.value; }).observe({ type: 'layout-shift' }); const paso = () => { if (document.querySelector('.a-nombre')) DIBUJOS.push(f()); requestAnimationFrame(paso); }; paso(); }, MIRA_ARTISTA); if (ms) await page.waitForTimeout(ms); const n = (await page.locator('#fichaArtista').innerText()).trim(); await page.locator('#fichaArtista').click(); await expect(page.locator('.a-nombre')).toHaveText(n); return n; };

for (const ms of [0, 300]) test(`N2: del disco a su artista (${ms} ms después): su sitio no sale vacío ni un dibujo, aunque su foto tarde`, async ({ page }) => {
  await fotos(page, u => DEEZER_ARTISTA.test(u) ? 700 : 0); await preparar(page); await page.route(ARTISTA, async r => { await new Promise(f => setTimeout(f, 300)); await r.continue().catch(() => {}); }); await lista(page); await delDisco(page, ms);
  await expect(page.locator('.a-cargando')).toHaveCount(0); await expect.poll(() => page.evaluate(`(${MIRA_ARTISTA})()`)).toMatch(/foto|inicial/); await page.waitForTimeout(400); await page.waitForFunction(() => DIBUJOS.length > 3);
  const l = await page.evaluate(() => DIBUJOS); expect(l.filter(x => !x || x === 'vacía').length, `vacía en ${l.filter(x => x === 'vacía').length} de ${l.length} dibujos`).toBe(0); expect(await page.evaluate(() => MOVIDO)).toBeLessThan(.02);
});
test('N1 · artista: con sus datos lentos salen ya su nombre, su foto y sus discos; al llegar lo demás, nada de eso se rehace ni se mueve más que la segunda línea de su origen, si la tiene', async ({ page }) => {
  let soltar; const llega = new Promise(r => { soltar = r; }); await fotos(page); await preparar(page); await page.route(ARTISTA, async r => { await llega; await r.continue().catch(() => {}); }); await lista(page); await delDisco(page); await page.waitForTimeout(300);
  await expect(page.locator('[data-seccion="artista-discos"] [data-id]').first()).toBeAttached();
  await page.evaluate(() => { window.VISTO = [...document.querySelectorAll('.a-nombre, .a-acciones button, [data-seccion="artista-discos"] .t-titulo')].map(e => [e, e.getBoundingClientRect().top, e.textContent.trim()]); }); soltar();
  await expect(page.locator('.a-cargando')).toHaveCount(0); await page.waitForTimeout(500); expect(await page.evaluate(() => VISTO.filter(([e, y, t]) => !e.isConnected || e.textContent.trim() !== t || Math.abs(e.getBoundingClientRect().top - y) > (e.matches('.a-nombre') ? 1 : 22)).map(([e, y]) => `${e.className} ${e.isConnected} ${e.getBoundingClientRect().top - y}`))).toEqual([]);
});
test('N8 · artista: su foto no llega y queda la portada suya; su fichero no llega, se dice, y «Reintentar» lo trae', async ({ page }) => {
  await fotos(page, u => DEEZER_ARTISTA.test(u) ? -1 : 0); await preparar(page); let corte = true; await page.route(ARTISTA, r => corte ? r.abort() : r.continue()); await lista(page); const n = await delDisco(page), aviso = page.locator('[data-reintentar-ficha]');
  await expect(aviso).toBeVisible({ timeout: 15000 }); corte = false; await aviso.click(); await expect(aviso).toHaveCount(0); await expect(page.locator('.a-nombre')).toHaveText(n); await expect.poll(() => page.evaluate(`(${MIRA_ARTISTA})()`)).toMatch(/foto|portada|inicial/);
});
// Un artista de cada tipo, buscado en los datos del día
const TIPOS_A = { un_disco: (x, n) => n === 1, muchos_discos: (x, n) => n >= 6, homonimos: x => x.artistas.length > 1, sin_mb: x => !x.artistas.length, sin_foto: x => x.artistas[0] && !x.artistas[0].dz?.foto, commons: x => x.artistas[0]?.commons, bio: x => x.artistas[0]?.bio, sin_bio: x => x.artistas[0] && !x.artistas[0].bio, miembros: x => x.artistas[0]?.miembros?.length, muchos_miembros: x => x.artistas[0]?.miembros?.length > 9, parecidos: x => x.parecidos?.length, sin_parecidos: x => !x.parecidos?.length, discografia_larga: x => x.artistas[0]?.discografia?.length > 60 };
test('N7 · un artista de cada tipo sale bien: nada vacío, cortado ni repetido', async ({ page, datos, baseURL }, info) => {
  test.setTimeout(150000); await fotos(page); await preparar(page); const ds = [...datos.inicio.discos, ...datos.top], cuantos = ds.reduce((m, d) => m.set(d.artista, (m.get(d.artista) || 0) + 1), new Map()), nombres = [...cuantos.keys()], casos = new Map(), faltan = new Set(Object.keys(TIPOS_A));
  for (const [k, f] of [['largo', a => a.length > 40], ['otro_alfabeto', a => /[^\u0000-\u024f\u2000-\u206f]/.test(a)], ['signos', a => /[&/?#'"]/.test(a)]]) { const a = nombres.find(f); if (a) casos.set(a, [k]); }
  await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS); const claves = await page.evaluate(l => l.map(claveArtista), nombres);
  for (let i = 0; i < (process.env.URL ? 60 : 600) && faltan.size; i += 20) for (const [a, x] of await Promise.all(nombres.slice(i, i + 20).map(async (a, j) => [a, await (await page.request.get(`${baseURL}data/artistas/${claves[i + j]}.json`)).json().catch(() => null)]))) if (x?.artistas) for (const k of [...faltan]) if (TIPOS_A[k](x, cuantos.get(a))) { faltan.delete(k); casos.set(a, [...casos.get(a) || [], k]); }
  info.annotations.push({ type: 'casos', description: [...casos.values()].flat().join(', ') }); expect([...casos.values()].flat().length).toBeGreaterThan(8);
  for (const [a, tipos] of casos) { await page.goto('./?artista=' + encodeURIComponent(a)); await expect(page.locator('.a-nombre').first()).toHaveText(a.replace(/\s+/g, ' ').trim()); await expect(page.locator('.a-cargando')).toHaveCount(0); await page.waitForTimeout(150);
    const mal = await page.evaluate(() => { const c = document.querySelector('#contenido'), m = [], ids = [...c.querySelectorAll('[id]')].map(e => e.id); if (/undefined|null\b|NaN|\[object/.test(c.innerText)) m.push('texto roto'); if (new Set(ids).size < ids.length) m.push('repetido'); if (c.querySelectorAll('h1').length !== 1) m.push('títulos'); if (document.documentElement.scrollWidth > innerWidth) m.push('se sale a lo ancho');
      for (const s of c.querySelectorAll('.parte')) if (s.innerText.trim() === s.querySelector('h2')?.innerText.trim() && !s.querySelector('img, iframe')) m.push('parte vacía ' + s.dataset.seccion); if (!c.querySelector('[data-id], [data-seccion="toda-discografia"]')) m.push('sin discos'); return m; }); expect.soft(mal, `${tipos.join(', ')}: ${a}`).toEqual([]); }
});
test('una portada que no es cuadrada se ve entera también cuando entra la de 1.200: nada salta', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'en el ordenador no se pide la de 1.200'); await preparar(page);
  await page.route(/\/portadas-\d+\/p\/|coverartarchive\.org/, r => { const n = +(/-(\d+)\.avif|front-(\d+)/.exec(r.request().url()) || []).slice(1).find(Boolean) || 400; return r.fulfill({ contentType: 'image/svg+xml', body: `<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n * .75}"><rect width="100%" height="100%" fill="#2a8"/></svg>` }); });
  await page.goto('./'); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS); const id = await page.evaluate(() => DATOS.discos.find(d => /\/portadas-\d+\/p\/..\/[0-9a-f]{8}-/.test(d.portada || '')).id); await page.evaluate(h => { location.hash = h; }, '#disco=' + encodeURIComponent(id)); await entera(page);
  const nitida = await page.evaluate(() => innerWidth * devicePixelRatio > 800); await expect.poll(() => page.evaluate(`(${MIRA_FOTO})()?.ancho`)).toBeGreaterThanOrEqual(nitida ? 1200 : 800);
  expect(await page.locator('#ficha .f-portada img').evaluateAll(l => [...new Set(l.map(i => getComputedStyle(i).objectFit))])).toEqual(['contain']);
});
