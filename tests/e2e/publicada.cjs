// N9.480: medidas de la web PUBLICADA en un móvil (390×844), con los datos y la red de verdad: lo que Pruebas mide en local puede no cumplirse una vez
// publicado. Lo ejecuta publicar.yml después de cada publicación.  node tests/e2e/publicada.cjs <url>   (sale con 1 si algo no cumple; ≈45 s)
const { chromium } = require('playwright');
const U = (process.argv[2] || 'https://estebancobo-dot.github.io/novedades-discos/').replace(/\/?$/, '/');
let fallos = 0;
const filas = [];
const di = (id, ok, t) => { if (!ok) fallos++; filas.push(`| ${ok ? '✓' : '✗'} | ${id} | ${t.replace(/\|/g, '/')} |`); console.log(`${ok ? '✓' : '✗'} ${id}: ${t}`); };
const MAX = { cls: 0.01, lcpRecarga: 600, primerScrollKB: 100, fichaKB: 150, tareaLarga: 200, artistaKB: 260, hover: 150, loMejorKB: 40, preparadoKB: 80, buscarKB: 40, letra: 13, control: 24 };

// sin service worker salvo en la recarga: con él las respuestas salen de su caché con tamaño 0 y los topes de KB no medirían nada
async function abrir(b, movil = true, sw = false) {
  const c = await b.newContext({ serviceWorkers: sw ? 'allow' : 'block', ...(movil ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'es-ES' } : { viewport: { width: 1280, height: 900 }, locale: 'es-ES' }) });
  await c.addInitScript(() => {
    window.__cls = 0; window.__lt = []; window.__lcp = 0;
    const mira = (type, f) => new PerformanceObserver(l => l.getEntries().forEach(f)).observe({ type, buffered: true });
    mira('layout-shift', e => { if (!e.hadRecentInput) window.__cls += e.value; });
    mira('longtask', e => window.__lt.push(Math.round(e.duration)));
    mira('largest-contentful-paint', e => { window.__lcp = Math.round(e.startTime); });
    navigator.share = d => { window.__compartido = d; return Promise.resolve(); };
  });
  const p = await c.newPage(); p.datos = []; p.mal = []; p.js = [];
  p.on('pageerror', e => p.js.push(e.message));
  p.on('response', r => { if (r.url().startsWith(U) && r.status() >= 400) p.mal.push(`${r.status()} ${r.url().slice(U.length)}`); });
  p.on('requestfinished', async r => { try { if (r.resourceType() !== 'image') p.datos.push({ u: r.url(), b: Math.max(0, (await r.sizes()).responseBodySize) }); } catch (e) { /* cerrada */ } });
  return p;
}
const kb = p => Math.round(p.datos.reduce((a, r) => a + r.b, 0) / 1024);
// Lo que la pantalla necesita y lo que deja preparado para lo siguiente que se toque (mensaje 693: site/js/07b-destinos.js; con ahorro de datos, nada) se cuentan aparte, cada cosa con su tope.
// Lo que no se conozca cuenta como necesario
const preparado = (p, u, k) => /\/data\/(d|artistas|sello|listas)\//.test(u) || (/\/data\/top\//.test(u) && p.datos.findIndex(r => /\/data\/top\//.test(r.u)) !== k);
const reparto = p => { const s = [0, 0]; p.datos.forEach((r, k) => { s[+preparado(p, r.u, k)] += r.b; }); return s.map(b => Math.round(b / 1024)); };
const lista = async (p, q = '') => {
  await p.goto(U + q, { waitUntil: 'load', timeout: 45000 });
  await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && document.querySelector('.tarjeta'), null, { timeout: 25000 });
  await p.waitForTimeout(2500);
};
const letraPequena = (p, raiz, min) => p.evaluate(([raiz, min]) => [...new Set([...document.querySelectorAll(raiz + ' *')].filter(e => e.offsetHeight && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
  && parseFloat(getComputedStyle(e).fontSize) < min).map(e => e.className || e.tagName))].slice(0, 6), [raiz, min]);

const PARTES = {
  async inicio(b) {
    const p = await abrir(b); await lista(p);
    const cls = await p.evaluate(() => +window.__cls.toFixed(4));
    di('N9.73', cls <= MAX.cls, `la carga no da saltos (CLS ${cls})`);
    di('N9.103-6.6', !p.datos.some(r => r.u.endsWith('/data/discos.json')), 'no se pide el índice entero (discos.json)');
    // 27-dic: la web pide sola el resto de los discos al acabar las fotos de la pantalla; si tardaban más de 2,5 s, esos 383 KB se contaban como del scroll (rojo una vez sí y otra no)
    const resto = () => p.datos.some(r => r.u.endsWith('/data/inicio_resto.json'));
    for (let k = 0; k < 80 && !resto(); k++) await p.waitForTimeout(250);
    di('N9.75', resto(), 'el resto de los discos llega solo, sin tocar nada');
    p.datos.length = 0;
    for (let k = 0; k < 3; k++) { await p.evaluate(() => scrollBy(0, innerHeight * 2)); await p.waitForTimeout(400); }
    await p.waitForTimeout(4500);       // N9.482: lo que se pedía de más llegaba 1,5 s o más después del scroll; una medida corta no lo veía
    { const [hace, listo] = reparto(p); di('N9.693', listo <= MAX.preparadoKB, `bajar por la lista deja preparados ${listo} KB`); di('N9.75', hace <= MAX.primerScrollKB, `bajar por la lista pide ${hace} KB de datos, más ${listo} preparados: ${p.datos.map(r => r.u.split('/').pop()).join(', ')}`); }
    await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(500);
    const cdp = await p.context().newCDPSession(p); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });      // un móvil modesto
    p.datos.length = 0; await p.evaluate(() => { window.__lt.length = 0; document.querySelector('.tarjeta').click(); });
    await p.waitForFunction(() => document.querySelector('#ficha')?.open, null, { timeout: 10000 }); await p.waitForTimeout(3000);
    const larga = await p.evaluate(() => Math.max(0, ...window.__lt)); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 });
    di('N9.80', p.datos.length > 0 && kb(p) <= MAX.fichaKB && !p.datos.some(r => /\/data\/anio\//.test(r.u)), `abrir una ficha pide ${kb(p)} KB (${p.datos.length} ficheros) y no el año entero ${p.datos.map(r => r.u.split("/data/")[1] + " " + Math.round(r.b / 1024) + " KB").join(", ")}`);
    di('N9.76', larga <= MAX.tareaLarga, `abrir una ficha con el procesador ×4 más lento: tarea más larga ${larga} ms`);
    const letra = await letraPequena(p, '#ficha', MAX.letra);
    // N9.29: de las primeras fichas con reseñas, la primera con datos de escuchas marca una sola canción como la más escuchada
    const pop = await p.evaluate(async () => { for (const d of DATOS.discos.filter(x => x.n_resenas >= 2).slice(0, 25)) { const r = await fetch(`data/d/${d.id}.json`); if (r.ok && /"r":[1-9]/.test(await r.text())) return d.id; } return null; });
    if (pop) { await p.evaluate(i => { location.hash = 'disco=' + i; }, pop); await p.waitForSelector('#ficha .c-popular', { timeout: 10000 }).catch(() => {}); }
    const nPop = await p.locator('#ficha .c-popular').count();
    di('N9.29', !!pop && nPop === 1, `la ficha marca la canción más escuchada (${pop || 'ningún disco trae el dato'}: ${nPop})`);
    if (pop) { await p.goBack(); await p.waitForTimeout(500); }
    di('N9.41', !letra.length, `en la ficha no hay letra menor de ${MAX.letra} px ${letra.join(', ')}`);
    const peq = await p.evaluate(m => [...document.querySelectorAll('#ficha button, #ficha a')].filter(e => e.offsetHeight && e.offsetHeight < m && getComputedStyle(e).display !== 'inline').map(e => `${e.className}:${e.offsetHeight}`).slice(0, 5), MAX.control);
    di('controles', !peq.length, `en la ficha no hay botones de menos de ${MAX.control} px ${peq.join(', ')}`);
    await p.goBack(); await p.waitForTimeout(500);
    await p.evaluate(() => scrollTo(0, 1500)); await p.waitForTimeout(1000);
    const antes = await p.evaluate(() => scrollY); p.datos.length = 0;
    await p.evaluate(() => [...document.querySelectorAll('nav button, nav a')].find(x => /Lo mejor/.test(x.textContent)).click()); await p.waitForTimeout(2500);
    { const [hace, listo] = reparto(p); di('N9.693', listo <= MAX.preparadoKB, `«Lo mejor» deja preparados ${listo} KB`); di('N9.102-4.9', hace <= MAX.loMejorKB, `«Lo mejor» pide ${hace} KB, más ${listo} preparados`); }
    // N9.483 y N9.102-4.9: buscar encuentra lo de hace años y no baja los años enteros
    const p2 = await abrir(b); await lista(p2); await p2.waitForTimeout(2500); p2.datos.length = 0;
    if (!await p2.locator('#q').isVisible()) await p2.click('#abrirBuscar'); await p2.fill('#q', 'deftones'); await p2.locator('#contenido .tarjeta', { hasText: 'Deftones' }).first().waitFor({ timeout: 15000 }).catch(() => {});      // las tarjetas de la portada ya están: se espera a la buscada
    const nw = await p2.locator('#contenido .tarjeta', { hasText: 'Deftones' }).count();       // «Private Music», de agosto de 2025: no está en lo primero que se baja
    di('N9.483', nw > 0, `buscar «deftones» encuentra ${nw} discos suyos`); di('N9.102-4.9 (buscar)', kb(p2) <= MAX.buscarKB, `buscar pide ${kb(p2)} KB ${p2.datos.map(r => r.u.split('/').pop()).join(', ')}`);
    await p2.context().close();
    // N9.494: al bajar por la portada nada se quita ni se descarga dos veces (reintentar una foto que falló está bien, y lo que sale de la copia del móvil no se descarga)
    const p4 = await abrir(b), im4 = {}; p4.on('response', r => { if (r.request().resourceType() === 'image' && r.ok() && !r.fromServiceWorker()) im4[r.url()] = (im4[r.url()] || 0) + 1; }); await lista(p4); await p4.waitForTimeout(2500);
    await p4.evaluate(() => { window.__q = 0; new MutationObserver(l => { for (const x of l) for (const n of x.removedNodes) if (n.nodeType === 1) __q += n.matches('.tarjeta, .t-img') ? 1 : n.querySelectorAll('.tarjeta').length; }).observe(document.querySelector('#contenido'), { childList: true, subtree: true }); });
    for (let i = 0; i < 20; i++) { await p4.evaluate(() => scrollBy(0, innerHeight * 1.5)); await p4.waitForTimeout(200); }
    const q4 = await p4.evaluate(() => __q), r4 = Object.keys(im4).filter(u => im4[u] > 1); di('N9.494', !q4 && !r4.length, `al bajar por la portada se quitan ${q4} tarjetas y ${r4.length} portadas se descargan dos veces ${r4.slice(0, 3).join(' ')}`);
    await p4.context().close();
    // N9.488: géneros y un género en todas las fechas
    const p3 = await abrir(b); await lista(p3); await p3.waitForTimeout(2500); p3.datos.length = 0;
    await p3.evaluate(() => irSeccion('explorar')); await p3.waitForSelector('.genero'); await p3.waitForTimeout(1000);
    const ng = await p3.evaluate(() => +document.querySelector('.genero[data-sub="indie-rock"]').dataset.n); await p3.evaluate(() => document.querySelector('.genero[data-sub="indie-rock"]').click()); await p3.waitForTimeout(2000);
    const nl = await p3.evaluate(() => +(document.querySelector('[data-seccion="resultados"] .b-n')?.textContent.replace(/\D/g, '') || 0));
    di('N9.488', ng > 0 && nl === ng && kb(p3) <= MAX.primerScrollKB, `Géneros e indie rock en todas las fechas (${nl} de ${ng}) piden ${kb(p3)} KB`);
    await p3.context().close();
    await p.goBack(); await p.waitForTimeout(1500);
    const ahora = await p.evaluate(() => scrollY);
    di('N9.102-4.3', antes > 0 && Math.abs(ahora - antes) < 60, `al volver, la lista sigue donde estaba (${antes} → ${ahora})`);
    di('N9.467', !p.mal.length, `ninguna petición propia falla ${p.mal.slice(0, 4).join(', ')}`);
    di('errores', !p.js.length, `sin errores de JavaScript ${p.js.slice(0, 3).join(' | ')}`);
    await p.context().close();
  },
  async recarga(b) {
    const p = await abrir(b, true, true); await lista(p); await p.waitForTimeout(3000);
    await p.reload({ waitUntil: 'load' }); await p.waitForTimeout(2000);
    const m = await p.evaluate(() => ({ lcp: window.__lcp, cls: +window.__cls.toFixed(4) }));
    di('N9.74', m.lcp <= MAX.lcpRecarga && m.cls <= MAX.cls, `la recarga pinta en ${m.lcp} ms y sin saltos (${m.cls})`);
    await p.context().close();
  },
  async filtros(b) {
    const p = await abrir(b); await lista(p);
    const medio = await p.evaluate(() => (DATOS.medios || [])[0]);
    // como lo hace la persona: elegirlo en la lista del panel, con el procesador frenado (móvil modesto)
    await p.evaluate(() => [...document.querySelectorAll('button')].find(x => /^Filtros/.test(x.textContent.trim())).click()); await p.waitForTimeout(800);
    const cdp = await p.context().newCDPSession(p); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    // tres revistas y la de en medio: una sola vez daba de 119 a 185 ms en la misma máquina con el mismo código. La última que se elige es la de `medio`
    const veces = await p.evaluate(async ids => { const l = []; for (const id of ids) { window.__lt.length = 0; const s = document.querySelector('#fMedio'); s.value = id; s.dispatchEvent(new Event('change', { bubbles: true })); await new Promise(r => setTimeout(r, 2500)); l.push(Math.max(0, ...window.__lt)); } return l; }, await p.evaluate(() => (DATOS.medios || []).slice(0, 3).map(m => m.id).reverse()));
    const larga = [...veces].sort((x, y) => x - y)[1] ?? veces[0];
    const m = await p.evaluate(() => ({ n: document.querySelectorAll('.tarjeta').length, t: [...document.querySelectorAll('button')].map(x => x.textContent.trim()).find(x => /^Filtros/.test(x)) || '' }));
    di('N9.62', !!medio && m.n > 0 && p.url().includes('medio=' + medio.id), `filtrar por el medio que reseñó (${medio?.n}) da ${m.n} tarjetas`);
    di('N9.98', /\d/.test(m.t), `el botón de filtros lleva la cuenta («${m.t}»)`);
    di('N9.76 (filtro)', larga <= MAX.tareaLarga, `cambiar un filtro con el procesador ×4 más lento: tarea más larga ${larga} ms (${veces.join(', ')})`);
    await p.context().close();
  },
  async artista(b) {
    // el artista con más discos de los que tienen discografía larga, foto y Deezer: sale de los datos publicados
    const p = await abrir(b); const { a: nombres } = await (await p.request.get(U + 'data/nombres.json')).json();
    const clave = n => n.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    let ficha = null;
    for (const k of ['pretenders', ...nombres.filter(Array.isArray).sort((a, c) => c[1] - a[1]).slice(0, 25).map(x => clave(x[0]))]) {
      const r = await p.request.get(`${U}data/artistas/${k}.json`); if (!r.ok()) continue;
      const f = await r.json(), a = f.artistas.length === 1 && f.artistas[0];
      if (a && a.dz && (a.discografia || []).length > 12) { ficha = { ...f, k }; break; }
    }
    if (!ficha) { di('artista', false, 'ningún artista publicado tiene foto y discografía larga'); return p.context().close(); }
    // 22-dic: Deezer respondió 403 a los ordenadores de GitHub y esta medida dio en rojo una web que se veía bien: si es Deezer quien no contesta, se dice y no cuenta
    let corteDz = 0; p.on('response', r => { if (/(deezer|dzcdn)\./.test(new URL(r.url()).hostname) && [403, 429].includes(r.status())) corteDz = r.status(); });
    p.datos.length = 0; await p.goto(`${U}?artista=${encodeURIComponent(ficha.nombre)}`); await p.waitForSelector('#aCompartir', { timeout: 25000 }); await p.waitForTimeout(3500);
    const m = await p.evaluate(() => { const q = s => document.querySelector(s); return { foto: q('.a-foto img')?.naturalWidth || 0, error: !!q('.avisar-error'), fans: !!q('.a-fans'), escuchar: !!q('#aEscuchar'), boton: !!q('.toda-discografia a') && !q('.discografia li'),
      discos: document.querySelectorAll('#contenido .tarjeta').length, desborde: document.documentElement.scrollWidth - innerWidth }; });
    di('N9.33', m.error, `${ficha.nombre}: botón de avisar de un error`);
    if (!m.foto && corteDz) console.log(`– N9.35: foto sin comprobar, Deezer no atiende a este ordenador (HTTP ${corteDz})`);
    di('N9.35/36/37/39', (m.foto > 0 || corteDz > 0) && m.fans && m.escuchar && m.boton && m.discos > 0, `${ficha.nombre}: ${JSON.stringify(m)}`);
    const aparte = p.datos.filter(r => /\/data\/(nombres|sellos)\.json/.test(r.u)); p.datos.splice(0, p.datos.length, ...p.datos.filter(r => !aparte.includes(r)));      // se piden con el artista ya puesto, para las otras pestañas (`fotosDeOtrasPestanas`)
    di('N9.82-B1', kb(p) <= MAX.artistaKB, `abrir un artista pide ${kb(p)} KB de datos y código`);
    const letra = await letraPequena(p, 'main', MAX.letra);
    di('N9.42', !letra.length && m.desborde <= 0, `en el artista no hay letra menor de ${MAX.letra} px ni desborde ${letra.join(', ')}`);
    await p.evaluate(() => document.querySelector('#aCompartir').click()); await p.waitForTimeout(400);
    const url = await p.evaluate(() => window.__compartido?.url || '');
    di('N9.97', url.endsWith(`/a/${ficha.k}.html`) && (await p.request.get(url)).ok(), `«Compartir» da la página propia del artista (${url})`);
    p.datos.length = 0; await p.goto(`${U}?artista=Zzzz%20Nadie%20Existe`); await p.waitForSelector('[data-seccion="artista-no-encontrado"]', { timeout: 25000 });
    di('N9.96', kb(p) <= MAX.artistaKB, `un artista que no existe pide ${kb(p)} KB`);
    // N9.478: nadie con identificador de MusicBrainz sale como desconocido
    const pend = [], paso = Math.max(1, Math.floor(nombres.length / 200)), muestra = nombres.filter((_, i) => i % paso === 0).map(x => [x].flat()[0]);       // repartidos por todo el índice, de 20 en 20, hasta dar con uno
    for (let i = 0; i < muestra.length && !pend.length; i += 20) await Promise.all(muestra.slice(i, i + 20).map(async n => {
      const r = await p.request.get(`${U}data/artistas/${clave(n)}.json`); if (r.ok() && (await r.json()).artistas.some(a => a.pendiente)) pend.push(n); }));
    if (!pend.length) console.log(`– N9.478: sin comprobar, ningún artista sin ficha recogida entre ${muestra.length} mirados`);
    if (pend.length) { await p.goto(`${U}?artista=${encodeURIComponent(pend[0])}`); await p.waitForSelector('#aCompartir'); await p.waitForTimeout(2500);
      di('N9.478', await p.evaluate(() => !document.querySelector('.a-sin-mb') && !!document.querySelector('[data-seccion=a-sin-disc]')), `«${pend[0]}», sin ficha recogida: el aviso es cierto`); }
    await p.context().close();
  },
  async escritorio(b) {
    const p = await abrir(b, false); await lista(p); await p.locator('.tarjeta').nth(3).hover(); await p.waitForTimeout(1000);
    const ms = await p.evaluate(() => new Promise(r => { const t0 = performance.now(); document.querySelectorAll('.tarjeta')[3].click();
      const f = () => document.querySelector('#ficha')?.open && document.querySelector('#ficha .f-titulo') ? r(Math.round(performance.now() - t0)) : requestAnimationFrame(f); f(); }));
    di('N9.77', ms <= MAX.hover, `la ficha se abre en ${ms} ms tras acercar el ratón`);
    await p.context().close();
  },
  async paginas(b) {
    const p = await abrir(b);
    const mapa = await (await p.request.get(U + 'sitemap.xml')).text(), locs = mapa.match(/<loc>[^<]+/g) || [];
    const d = locs.find(x => x.includes('/d/'))?.slice(5), h = d ? await (await p.request.get(d)).text() : '';
    const im = /property="og:image" content="([^"]+)"/.exec(h);
    di('N9.103-6.1/6.7', locs.length > 1000 && /<h1>/.test(h) && /rel="canonical" href="https:/.test(h) && (!im || im[1].startsWith('https://')), `${locs.length} páginas en el mapa del sitio; las de disco, con título, dirección propia e imagen completa`);
    await p.context().close();
  },
};
(async () => {
  const b = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined });
  await Promise.all(Object.entries(PARTES).map(([k, f]) => f(b).catch(e => di(k, false, 'no se pudo medir: ' + e.message.split('\n')[0]))));
  // N9.505: lo que se ha hecho en la web publicada y cómo ha salido queda en el resumen de la publicación (antes, una lista de palabras buscadas en el código)
  if (process.env.GITHUB_STEP_SUMMARY) require('fs').appendFileSync(process.env.GITHUB_STEP_SUMMARY, `## La web publicada, usada en un móvil\n\n| | Tarea | Qué se ha comprobado |\n|---|---|---|\n${filas.join('\n')}\n`);
  await b.close(); console.log(fallos ? `${fallos} no cumplen` : 'Todo cumple en la web publicada'); process.exit(fallos ? 1 : 0);
})();
