// Revisión REAL pantalla a pantalla de la web (publicada o local): recorre todas las pantallas y estados, guarda una captura de cada una
// y mide lo que ve el usuario: cuánto tarda la imagen principal, cuántas imágenes visibles siguen sin pintar a los 0,3 / 1 / 3 s,
// borrosidad (ancho natural frente al mostrado × DPR), miniaturas pequeñas, saltos de diseño, destellos (imagen que se pinta y se vuelve a vaciar o recrear),
// peticiones lentas (> 1 s), fotogramas largos al hacer scroll y defectos de usabilidad medibles (texto pequeño, zonas de toque < 44 px, texto cortado, desborde).
// Perfil móvil: 412×860, DPR 2,6, CPU ×4 (CDP) y red 4G (9 Mbit/s, 100 ms). Perfil escritorio: 1280×800, DPR 1, mismo 4G, CPU ×1.
// Uso:  node tests/e2e/revision_pantallas.cjs [--url https://…/] [--out carpeta] [--perfil movil|escritorio|ambos] [--json informe.json] [--solo texto,texto]
// Por defecto: la web publicada y /tmp/claude-0/s/053082893942/scratchpad/rev2/. No arregla nada: solo mide y captura.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const BASE = (opt('--url', 'https://estebancobo-dot.github.io/novedades-discos/') + '').replace(/\/?$/, '/');
const OUT = (opt('--out', '/tmp/claude-0/s/053082893942/scratchpad/rev2/') + '').replace(/\/?$/, '/');
const PERFIL = opt('--perfil', 'ambos'), SALIDA = opt('--json', OUT + 'revision.json'), SOLO = (opt('--solo', '') + '').split(',').filter(Boolean);
fs.mkdirSync(OUT, { recursive: true });

const PERFILES = {
  movil: { ctx: { viewport: { width: 412, height: 860 }, deviceScaleFactor: 2.6, isMobile: true, hasTouch: true }, cpu: 4 },
  escritorio: { ctx: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 }, cpu: 1 },
};
const RED = { offline: false, latency: 100, downloadThroughput: 9e6 / 8, uploadThroughput: 9e6 / 8 };
const dormir = ms => new Promise(r => setTimeout(r, ms));

// ---------- instrumento dentro de la página (antes de que corra nada)
function INSTRUMENTO() {
  const M = window.__m = { cls: 0, shifts: [], lcp: 0, frames: [], rec: 0, destellos: 0, t0: performance.now(), muestras: [], largas: 0, serie: [], tPtr: 0, ultMut: 0, evMax: 0 };
  M.reset = () => { M.cls = 0; M.shifts = []; M.frames = []; M.rec = 0; M.destellos = 0; M.muestras = []; M.t0 = performance.now(); M.largas = 0; M.serie = []; M.tPtr = 0; M.ultMut = 0; M.evMax = 0; };
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { M.cls += e.value; M.shifts.push({ v: +e.value.toFixed(4), n: (e.sources || []).slice(0, 2).map(x => x.node ? (x.node.nodeName + '.' + String(x.node.className || '').slice(0, 30)) : '?').join(',') }); } }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) M.lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) M.largas++; }).observe({ type: 'long-animation-frame', buffered: true }); } catch (e) {}
  // destello = imagen ya pintada que se vacía (cambia src / se recrea) mientras sigue en pantalla
  const pintadas = new WeakMap(), vistas = new Map();
  const clave = im => { const c = im.closest('[data-id]'); return c ? c.dataset.id + '|' + (im.currentSrc || im.getAttribute('src') || '') : null; };
  new MutationObserver(ms => {
    for (const m of ms) {
      if (m.type === 'attributes' && m.target.tagName === 'IMG' && pintadas.get(m.target)) { M.destellos++; pintadas.set(m.target, false); }
      for (const n of m.addedNodes) { if (n.nodeType !== 1) continue; for (const im of (n.tagName === 'IMG' ? [n] : n.querySelectorAll('img'))) { const k = clave(im); if (!k) continue; const a = vistas.get(k); if (a && !a.isConnected) M.rec++; vistas.set(k, im); } }
    }
  }).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ['src', 'srcset'] });
  // latencia de interacción: desde el toque hasta el último cambio del documento (con 250 ms de calma) y la peor duración de evento (tipo INP)
  M.tPtr = 0; M.ultMut = 0; M.evMax = 0;
  document.addEventListener('pointerdown', () => { M.tPtr = performance.now(); M.ultMut = 0; }, true);
  new MutationObserver(() => { if (M.tPtr) M.ultMut = performance.now(); }).observe(document, { childList: true, subtree: true, attributes: true });
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (e.interactionId) M.evMax = Math.max(M.evMax, e.duration); }).observe({ type: 'event', durationThreshold: 16, buffered: true }); } catch (e) {}
  document.addEventListener('load', e => { if (e.target.tagName === 'IMG') pintadas.set(e.target, true); }, true);
  // imágenes visibles en este instante (dentro del viewport o del cuadro abierto)
  // N9.119: con srcset de anchos («w»), naturalWidth no son los píxeles del fichero sino los píxeles CSS (descriptor ÷ sizes): la medida de borrosidad salía falsa. Se carga la dirección elegida
  // (currentSrc) en un Image suelto, que sí da el tamaño real; hasta que llega se usa naturalWidth.
  const REAL = new Map();
  const pxReales = im => {
    if (!im.srcset || !im.currentSrc) return im.naturalWidth;
    const u = im.currentSrc;
    if (!REAL.has(u)) { REAL.set(u, 0); const x = new Image(); x.onload = () => REAL.set(u, x.naturalWidth); x.src = u; }
    return REAL.get(u) || im.naturalWidth;
  };
  M.imgs = () => {
    const vh = innerHeight, vw = innerWidth, dpr = devicePixelRatio, out = [];
    const raiz = document.querySelector('dialog[open]') || document;
    for (const im of raiz.querySelectorAll('img')) {
      const r = im.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
      if (r.bottom < 0 || r.top > vh || r.right < 0 || r.left > vw) continue;
      const cs = getComputedStyle(im); if (cs.visibility === 'hidden' || cs.display === 'none') continue;
      const pintada = im.complete && im.naturalWidth > 0;
      out.push({ s: (im.currentSrc || im.src || '').slice(-40), ok: pintada, rota: im.complete && !im.naturalWidth && !!im.getAttribute('src'), nw: pxReales(im), w: Math.round(r.width), h: Math.round(r.height), dpr,
        cl: (im.closest('[class]') ? String(im.closest('[class]').className).split(' ')[0] : '').slice(0, 20), op: +cs.opacity, lazy: im.loading || '' });
    }
    return out;
  };
  // fotogramas: tiempos entre rAF
  let ult = performance.now();
  const tick = t => { M.frames.push(Math.round(t - ult)); if (M.frames.length > 4000) M.frames.shift(); ult = t;
    if (M.serie.length < 3000) { const im = M.imgs(); M.serie.push([Math.round(t - M.t0), im.length, im.filter(i => !i.ok).length]); } requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
}

// ---------- defectos de usabilidad medibles de lo que se ve ahora
function USABILIDAD() {
  const raiz = document.querySelector('dialog[open]') || document.body;
  const vh = innerHeight, vw = innerWidth;
  const visible = e => { const r = e.getBoundingClientRect(); const k = getComputedStyle(e); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < vh && r.right > 0 && r.left < vw && k.visibility !== 'hidden' && k.display !== 'none' && +k.opacity > 0.05; };
  const nom = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + '.' + (String(e.className).split(' ')[0] || '') + ' «' + ((e.getAttribute('aria-label') || e.textContent || e.value || '').trim().replace(/\s+/g, ' ').slice(0, 18)) + '»';
  const uniq = a => [...new Set(a)];
  const conTexto = [...raiz.querySelectorAll('*')].filter(e => visible(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
  const pequeno = conTexto.filter(e => parseFloat(getComputedStyle(e).fontSize) < 12).map(e => nom(e) + ' ' + getComputedStyle(e).fontSize);
  const dianas = [...raiz.querySelectorAll('button,a[href],input:not([type=hidden]),select,summary,[role=tab],[role=button]')].filter(e => visible(e) && getComputedStyle(e).display !== 'inline');
  const chicas = dianas.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).map(e => { const r = e.getBoundingClientRect(); return nom(e) + ' ' + Math.round(r.width) + '×' + Math.round(r.height); });
  const cortado = conTexto.filter(e => { const k = getComputedStyle(e); return (k.textOverflow === 'ellipsis' || k.overflow === 'hidden') && e.scrollWidth > e.clientWidth + 2 && e.clientWidth > 0; }).map(nom);
  const rgb = s => { const m = (s.match(/[\d.]+/g) || [0, 0, 0]).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
  const fondo = e => { for (let n = e; n; n = n.parentElement) { const c = rgb(getComputedStyle(n).backgroundColor); if (c.a > .9) return c; if (c.a > .01 && n.tagName !== 'HTML') return null; } return { r: 255, g: 255, b: 255, a: 1 }; };
  const contraste = uniq(conTexto.map(e => { const g = fondo(e); if (!g) return null; const k = getComputedStyle(e), f = rgb(k.color), a = lum(f), b = lum(g); const cr = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    const grande = parseFloat(k.fontSize) >= 24 || (parseFloat(k.fontSize) >= 18.66 && +k.fontWeight >= 700); return cr < (grande ? 3 : 4.5) ? nom(e) + ' ' + cr.toFixed(2) : null; }).filter(Boolean));
  // zonas de toque que se tocan entre sí (< 8 px de separación entre dianas pequeñas vecinas)
  const juntas = []; const ch = dianas.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; });
  for (let i = 0; i < ch.length && juntas.length < 6; i++) for (let j = i + 1; j < ch.length; j++) { const a = ch[i].getBoundingClientRect(), b = ch[j].getBoundingClientRect(); if (ch[i].contains(ch[j]) || ch[j].contains(ch[i])) continue;
    const dx = Math.max(0, Math.max(a.left, b.left) - Math.min(a.right, b.right)), dy = Math.max(0, Math.max(a.top, b.top) - Math.min(a.bottom, b.bottom)); if (dx < 8 && dy < 8) { juntas.push(nom(ch[i]) + ' ~ ' + nom(ch[j])); break; } }
  return { textoPequeno: uniq(pequeno).slice(0, 8), nPequeno: pequeno.length, dianasChicas: uniq(chicas).slice(0, 10), nChicas: chicas.length, nDianas: dianas.length, textoCortado: uniq(cortado).slice(0, 6), contraste: contraste.slice(0, 6), dianasJuntas: juntas,
    desbordeX: document.documentElement.scrollWidth - innerWidth, titulos: raiz.querySelectorAll('h1,h2,h3').length, vacio: (document.querySelector('#contenido') || {}).innerText ? (document.querySelector('#contenido').innerText.trim().length < 30) : null };
}

(async () => {
  const navegador = await chromium.launch();
  const informe = { base: BASE, fecha: new Date().toISOString(), perfiles: {} };
  for (const [pn, pf] of Object.entries(PERFILES)) {
    if (PERFIL !== 'ambos' && PERFIL !== pn) continue;
    let ctx, p, cdp;
    const abrir = async () => { ctx = await navegador.newContext({ ...pf.ctx, ignoreHTTPSErrors: true, locale: 'es-ES', serviceWorkers: 'block' }); await ctx.addInitScript(INSTRUMENTO); p = await ctx.newPage(); cdp = await ctx.newCDPSession(p);
      await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', RED); await cdp.send('Emulation.setCPUThrottlingRate', { rate: pf.cpu });
      p.on('pageerror', e => errores.push(String(e).slice(0, 120))); p.on('console', m => { if (m.type() === 'error') errores.push(('consola: ' + m.text()).slice(0, 120)); });
      p.on('requestfinished', async r => { try { const t = r.timing(); if (t && t.responseEnd > 0) peticiones.push({ u: r.url().replace(BASE, '/').slice(-70), ms: Math.round(t.responseEnd), tipo: r.resourceType() }); } catch (e) {} });
      p.on('requestfailed', r => peticiones.push({ u: r.url().replace(BASE, '/').slice(-70), ms: -1, tipo: r.resourceType(), fallo: (r.failure() || {}).errorText })); };
    const errores = []; let peticiones = [];
    await abrir();
    const pantallas = [];

    // mide una pantalla: ejecuta `accion` (marca t0 justo antes) y muestrea las imágenes visibles durante `ventana` ms
    async function pantalla(nombre, accion, { ventana = 3500, captura = true, usab = true, desplazar = null } = {}) {
      if (SOLO.length && !SOLO.some(s => nombre.includes(s))) return;
      const r = { nombre };
      try {
        peticiones = [];
        await p.evaluate(() => window.__m && window.__m.reset());
        const t0 = Date.now();
        await p.evaluate(() => { window.__t0 = performance.now(); });
        await accion();
        const tAccion = Date.now() - t0;
        // la serie se toma dentro de la página, fotograma a fotograma, desde el reset (t = ms desde justo antes de la acción o desde el inicio de la navegación)
        await dormir(ventana);
        const serie = await p.evaluate(() => window.__m.serie);
        const en = ms => { const m = serie.filter(x => x[0] <= ms).pop(); return m ? { vis: m[1], sinPintar: m[2] } : { vis: 0, sinPintar: 0 }; };
        const primera = serie.find(m => m[1] > 0 && m[2] === 0);        // primer fotograma con imágenes visibles y todas pintadas
        const algunaPintada = serie.find(m => m[1] > m[2]);
        const algunaVista = serie.find(m => m[1] > 0);
        const maxSinSerie = Math.max(0, ...serie.map(m => m[2]));
        const lista = await p.evaluate(() => window.__m.imgs());
        const borrosas = lista.filter(i => i.ok && i.nw < i.w * i.dpr * 0.75), enormes = lista.filter(i => i.ok && i.nw > i.w * i.dpr * 2.5);
        const w = lista.filter(i => i.ok).map(i => i.w);
        const inter = await p.evaluate(() => window.__m.tPtr && window.__m.ultMut ? { ms_toque_a_ultimo_cambio: Math.round(window.__m.ultMut - window.__m.tPtr), peor_evento_ms: Math.round(window.__m.evMax) } : { peor_evento_ms: Math.round(window.__m.evMax) });
        const mm = await p.evaluate(() => ({ cls: +window.__m.cls.toFixed(4), shifts: window.__m.shifts.slice(0, 4), rec: window.__m.rec, destellos: window.__m.destellos, lcp: Math.round(window.__m.lcp), largas: window.__m.largas,
          frames: (() => { const f = window.__m.frames; return { n: f.length, max: Math.max(0, ...f), largos: f.filter(x => x > 50).length, p95: f.slice().sort((a, b) => a - b)[Math.floor(f.length * .95)] || 0 }; })() }));
        Object.assign(r, { interaccion: inter, ms_guion_prueba: tAccion, imgs_visibles: lista.length, sin_pintar: { a300: en(300), a1000: en(1000), a3000: en(3000) }, ms_primera_pintada: algunaPintada ? algunaPintada[0] : null, ms_todas_pintadas: primera ? primera[0] : null, ms_imagen_visible_en_dom: algunaVista ? algunaVista[0] : null, max_sin_pintar: maxSinSerie,
          rotas: lista.filter(i => i.rota).length, borrosas: borrosas.length, ej_borrosa: borrosas.slice(0, 2).map(i => `${i.cl} nat ${i.nw} vs ${Math.round(i.w * i.dpr)}`), enormes: enormes.length,
          ancho_img_min: w.length ? Math.min(...w) : null, ancho_img_mediana: w.length ? w.sort((a, b) => a - b)[w.length >> 1] : null, cls: mm.cls, shifts: mm.shifts, recreadas: mm.rec, destellos: mm.destellos, lcp: mm.lcp, loaf: mm.largas, frames: mm.frames, errores: errores.slice(-2) });
        r.lentas = peticiones.filter(x => x.ms > 1000 || x.ms < 0).sort((a, b) => b.ms - a.ms).slice(0, 5); r.n_peticiones = peticiones.length;
        if (usab) r.usab = await p.evaluate(USABILIDAD);
        if (desplazar) Object.assign(r, await desplazar());
        if (captura) { r.captura = `${pn}-${nombre}.png`; await p.screenshot({ path: OUT + r.captura }); }
      } catch (e) { r.error = String(e).slice(0, 200); try { await p.screenshot({ path: OUT + `${pn}-${nombre}-ERROR.png` }); } catch (e2) {} }
      pantallas.push(r); console.log(pn, nombre, r.error ? 'ERROR ' + r.error : `vis ${r.imgs_visibles} sin@0.3/1/3s ${r.sin_pintar.a300.sinPintar}/${r.sin_pintar.a1000.sinPintar}/${r.sin_pintar.a3000.sinPintar} 1.ª ${r.ms_primera_pintada}ms todas ${r.ms_todas_pintadas} cls ${r.cls}`);
    }
    // scroll: lento (arrastre) o rápido (saltos); mide imágenes sin pintar durante y después, y fotogramas largos
    const scroll = (modo, pasos) => async () => {
      await p.evaluate(() => { window.__m.frames.length = 0; });
      const maxSin = []; const alto = await p.evaluate(() => document.documentElement.scrollHeight);
      for (let i = 0; i < pasos; i++) {
        const dy = modo === 'lento' ? 140 : 1400;
        await p.evaluate(d => window.scrollBy({ top: d, behavior: 'instant' }), dy);
        await dormir(modo === 'lento' ? 90 : 35);
        const im = await p.evaluate(() => window.__m.imgs()); maxSin.push(im.filter(x => !x.ok).length);
      }
      const trasFin = [];
      for (const ms of [0, 300, 1000, 3000]) { if (ms) await dormir(ms - (trasFin.length ? trasFin[trasFin.length - 1].t : 0)); const im = await p.evaluate(() => window.__m.imgs()); trasFin.push({ t: ms, vis: im.length, sin: im.filter(x => !x.ok).length }); }
      const fr = await p.evaluate(() => { const f = window.__m.frames; return { n: f.length, max: Math.max(0, ...f), largos: f.filter(x => x > 50).length, mediana: f.slice().sort((a, b) => a - b)[f.length >> 1] || 0 }; });
      const y = await p.evaluate(() => Math.round(scrollY));
      return { scroll: { modo, pasos, y, altoPagina: alto, maxSinPintarDurante: Math.max(0, ...maxSin), mediaSinPintarDurante: +(maxSin.reduce((a, b) => a + b, 0) / (maxSin.length || 1)).toFixed(1), trasFin, fotogramas: fr } };
    };
    const esperarListo = async () => { await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && document.querySelector('#contenido') && !document.querySelector('.previa'), null, { timeout: 60000 }).catch(() => {}); };
    const ir = async (q = '') => { await p.goto(BASE + q, { waitUntil: 'commit' }); await esperarListo(); };
    const tab = async d => { await p.click(`#secciones [data-destino="${d}"]`); };
    const chip = async n => { await p.locator('#rapidos .chip').nth(n).click(); };
    const arriba = async () => { await p.evaluate(() => window.scrollTo(0, 0)); await dormir(300); };
    const limpiarEstado = async () => { await p.goto(BASE, { waitUntil: 'commit' }); await p.evaluate(() => { try { localStorage.clear(); sessionStorage.clear(); } catch (e) {} }); };

    // ===== 1. Inicio en frío (caché vacía) y los seis rangos
    await pantalla('01-inicio-carga-fria', async () => { await ir(''); }, { ventana: 6000 });      // contexto nuevo = caché vacía; t = ms desde el inicio de la navegación
    await pantalla('01-inicio-carga-fria-scroll-rapido', async () => {}, { ventana: 300, captura: false, usab: false, desplazar: scroll('rapido', 8) });   // a los 6 s de la carga fría
    await ctx.close(); await abrir(); await limpiarEstado();
    await pantalla('01b-inicio-carga-caliente', async () => { await ir(''); }, { ventana: 3000 });
    const rangos = ['recientes', 'semana', '30dias', 'anio', 'todas', 'destacados'];
    for (let i = 0; i < rangos.length; i++) {
      await pantalla('02-rango-' + rangos[i], async () => { await arriba(); await chip(i); await dormir(200); });
      await pantalla('02-rango-' + rangos[i] + '-scroll-lento', async () => { await arriba(); }, { ventana: 800, captura: false, usab: false, desplazar: scroll('lento', 22) });
      await p.screenshot({ path: OUT + `${pn}-02-rango-${rangos[i]}-tras-scroll-lento.png` });
      await pantalla('02-rango-' + rangos[i] + '-scroll-rapido', async () => { await arriba(); }, { ventana: 500, captura: false, usab: false, desplazar: scroll('rapido', 14) });
      await p.screenshot({ path: OUT + `${pn}-02-rango-${rangos[i]}-tras-scroll-rapido.png` });
    }
    // «Destacados» se queda puesto al elegir otro rango y al cambiar de pestaña (se ve en Próximos / Mi música): se captura y luego se quitan los filtros
    await pantalla('02z-destacados-persiste-al-cambiar-pestana', async () => { await arriba(); await chip(0); await dormir(300); await tab('proximos'); await dormir(500); });
    await tab('novedades'); await dormir(300); await p.locator('#activos button:has-text("Quitar filtros")').first().click().catch(() => {}); await dormir(400); await arriba(); await chip(0); await dormir(500);

    // ===== 2. Pestañas
    await pantalla('03-pestana-lo-mejor', async () => { await tab('mejor'); });
    await pantalla('03-lo-mejor-scroll-lento', async () => { await arriba(); }, { ventana: 500, captura: false, usab: false, desplazar: scroll('lento', 18) });
    await pantalla('03-lo-mejor-scroll-rapido', async () => { await arriba(); }, { ventana: 300, captura: false, usab: false, desplazar: scroll('rapido', 10) });
    await pantalla('03b-lo-mejor-mes', async () => { await arriba(); await p.locator('button:has-text("Mes")').first().click(); });
    await pantalla('04-pestana-proximos-calendario', async () => { await tab('proximos'); });
    await pantalla('04b-proximos-dia-con-discos', async () => { await p.locator('.cal-dia[data-dia], button.cal-dia').filter({ hasText: /\d{2,}/ }).first().click(); await dormir(500); });
    await pantalla('04c-proximos-muy-esperados', async () => { await tab('proximos'); await p.locator('button:has-text("Muy esperados")').click(); });
    await pantalla('04c-proximos-esperados-scroll-lento', async () => { await arriba(); }, { ventana: 500, captura: false, usab: false, desplazar: scroll('lento', 14) });
    await pantalla('05-mi-musica-vacia', async () => { await tab('mia'); });
    // «Mi música» con datos: se siembra la lista del navegador con 12 discos reales
    await pantalla('05b-mi-musica-con-datos', async () => {
      await p.evaluate(() => { const l = {}; DATOS.discos.slice(0, 12).forEach((d, i) => { l[d.id] = { a: d.artista, t: d.titulo, f: d.fecha, guardado: d.fecha, e: { [['luego', 'fav', 'escuchado'][i % 3]]: d.fecha } }; }); localStorage.setItem('nd:milista', JSON.stringify(l)); });
      await ir('?milista=1');
    });
    await tab('novedades'); await dormir(600);

    // ===== 3. Vistas, filtros, géneros
    const abrirFiltros = async () => { await p.click('#abrirFiltros'); await dormir(500); };
    const cerrarFiltros = async () => { await p.keyboard.press('Escape'); await dormir(300); };
    await ir('');
    await pantalla('06-filtros-panel', async () => { await abrirFiltros(); });
    await pantalla('06b-filtros-panel-abajo', async () => { await p.evaluate(() => { const c = document.querySelector('#panel .panel-cuerpo, #panel > div'); (c || document.querySelector('#panel')).scrollTo(0, 99999); }); await dormir(300); });
    await pantalla('07-vista-lista', async () => { await p.click('#vLista'); await cerrarFiltros(); await dormir(300); });
    await pantalla('07-vista-lista-scroll-rapido', async () => { await arriba(); }, { ventana: 300, captura: false, usab: false, desplazar: scroll('rapido', 10) });
    await pantalla('08-vista-tabla', async () => { await arriba(); await abrirFiltros(); await p.click('#vTabla'); await cerrarFiltros(); await dormir(300); });
    await pantalla('08-vista-tabla-scroll-lento', async () => { await arriba(); }, { ventana: 300, captura: false, usab: false, desplazar: scroll('lento', 14) });
    await pantalla('09-vuelta-cuadricula', async () => { await arriba(); await abrirFiltros(); await p.click('#vRejilla'); await cerrarFiltros(); });
    await pantalla('10-familia-country', async () => { await arriba(); await p.locator('#familias button').nth(1).click(); await dormir(300); });
    await pantalla('10b-familia-scroll-rapido', async () => { await arriba(); }, { ventana: 300, captura: false, usab: false, desplazar: scroll('rapido', 10) });
    await pantalla('11-filtro-subgenero-y-nota', async () => { await arriba(); await abrirFiltros(); await p.locator('#subgeneros button, #subgeneros label').first().click().catch(() => {}); await p.fill('#notaMin', '7').catch(() => {}); await dormir(300); });
    await pantalla('11b-filtro-aplicado', async () => { await p.click('#aplicar').catch(() => {}); await dormir(600); });
    await pantalla('12-orden-mejor-valorados', async () => { await arriba(); await abrirFiltros(); await p.selectOption('#orden', 'nota'); await p.click('#aplicar').catch(() => cerrarFiltros()); await dormir(500); });
    await ir('');

    // ===== 4. Búsqueda
    await pantalla('13-busqueda-sugerencias', async () => { await p.fill('#q', 'wil'); await dormir(700); });
    await pantalla('13b-busqueda-resultados', async () => { await p.keyboard.press('Enter'); await dormir(500); });
    await pantalla('13c-busqueda-sin-resultados', async () => { await ir('?q=zzzqqqxx'); });
    await ir('');

    // ===== 5. Ficha de disco
    const cartaN = n => p.locator('#contenido .tarjeta').nth(n);
    let urlAntes = '';
    await pantalla('14-ficha-arriba', async () => { await ir(''); await dormir(800); await p.evaluate(() => window.scrollTo(0, 2600)); await dormir(1500); informe.yAntesFicha = await p.evaluate(() => Math.round(scrollY)); const idx = await p.locator('#contenido .tarjeta').evaluateAll(els => Math.max(0, els.findIndex(x => { const r = x.getBoundingClientRect(); return r.top > 80 && r.bottom < innerHeight - 90; }))); await cartaN(idx).click(); await p.waitForSelector('dialog[open] .f-portada', { timeout: 10000 }); });
    const fichaScroll = async y => p.evaluate(v => { const d = document.querySelector('dialog[open]'); const s = [d, d && d.querySelector('.f-cuerpo'), document.scrollingElement].find(x => x && x.scrollHeight > x.clientHeight + 5) || d; s.scrollTo(0, v === 'fin' ? 99999 : v); return Math.round(s.scrollTop); }, y);
    await pantalla('14b-ficha-medio', async () => { await fichaScroll(900); await dormir(300); });
    await pantalla('14c-ficha-parecidos-y-mas-del-artista', async () => { await fichaScroll('fin'); await dormir(300); });
    await pantalla('14d-ficha-siguiente', async () => { await fichaScroll(0); await p.click('#fSiguiente').catch(() => {}); await dormir(300); });
    await pantalla('14e-ficha-volver-atras', async () => { await p.click('dialog[open] .f-cerrar').catch(() => p.goBack()); await dormir(700); });
    informe.restauraScroll = { antes: informe.yAntesFicha, despues: await p.evaluate(() => Math.round(scrollY)) };

    // ===== 6. Artista
    await pantalla('15-artista-arriba', async () => { await arriba(); await cartaN(0).click(); await p.waitForSelector('dialog[open] #fichaArtista', { timeout: 10000 }); await p.click('dialog[open] #fichaArtista'); await p.waitForSelector('.a-ficha, .a-foto, .a-resumen', { timeout: 10000 }).catch(() => {}); await dormir(500); });
    await pantalla('15b-artista-discografia-scroll', async () => { await p.evaluate(() => window.scrollTo(0, 700)); await dormir(300); });
    await pantalla('15c-artista-parecidos-abajo', async () => { await p.evaluate(() => window.scrollTo(0, 99999)); await dormir(300); });
    await pantalla('15d-artista-volver', async () => { await p.click('#volver').catch(() => p.goBack()); await dormir(700); });

    // ===== 7. Idioma
    await pantalla('16-idioma-ingles', async () => { await abrirFiltros(); await p.selectOption('#idioma', 'en'); await dormir(600); await cerrarFiltros(); });
    await pantalla('16b-idioma-vuelta-es', async () => { await abrirFiltros(); await p.selectOption('#idioma', 'es'); await dormir(600); await cerrarFiltros(); });

    // ===== 8. Pie y leyenda
    await pantalla('17-pie-de-pagina', async () => { await p.evaluate(() => window.scrollTo(0, 99999)); await dormir(600); });

    informe.perfiles[pn] = { pantallas, erroresPagina: [...new Set(errores)].slice(0, 6) };
    await ctx.close();
  }
  await navegador.close();
  fs.writeFileSync(SALIDA, JSON.stringify(informe, null, 1));
  // tabla resumen
  console.log('\npantalla | vis | sin@0.3/1/3 s | 1.ª pintada ms | todas ms | borrosas | enormes | CLS | destellos | recreadas | lentas>1s');
  for (const [pn, pf] of Object.entries(informe.perfiles)) for (const r of pf.pantallas) if (!r.error) console.log(`${pn}:${r.nombre} | ${r.imgs_visibles} | ${r.sin_pintar.a300.sinPintar}/${r.sin_pintar.a1000.sinPintar}/${r.sin_pintar.a3000.sinPintar} | ${r.ms_primera_pintada} | ${r.ms_todas_pintadas} | ${r.borrosas} | ${r.enormes} | ${r.cls} | ${r.destellos} | ${r.recreadas} | ${r.lentas.length}`);
  console.log('\nJSON:', SALIDA);
})().catch(e => { console.error(e); process.exit(1); });
