// N9.557: TODAS las pantallas y sus variantes (fechas, género, familia, orden, destacados, nota, país, medio, sello, búsqueda, Mi música, artista…) por las cuatro formas de ver.
// node tests/e2e/matriz_vistas.cjs [site] [--solo a,b] [--fotos carpeta] [--url https://…/] [--trozo 1/2]   Con --url se mira la web publicada (los casos salen igualmente de los datos de [site]).
// N9.564: en español y en inglés, con la letra de un móvil Android (Roboto y Noto Serif): con la del servidor los botones cabían y en el móvil del usuario rompían la portada.
//   Las fotos de fuera se sustituyen por un punto: aquí se mira la página entera, no la red.
// En cada una: los botones de vista están a la vista, la portada mide lo que toca, ningún disco sale sin hueco de foto, ningún disco con foto sale con el disco gris,
// nada se sale a lo ancho y ningún texto se pisa. Sale con código 1 si algo falla.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const args = process.argv.slice(2), opt = n => { const i = args.indexOf(n); return i < 0 ? null : args[i + 1]; };
const RAIZ = path.resolve(args[0] && !args[0].startsWith('--') ? args[0] : path.join(__dirname, '../../site')), SOLO = opt('--solo')?.split(','), FOTOS = opt('--fotos');
const LETRAS = path.join(__dirname, 'letras'), TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png' };
const PUNTO = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
const VISTAS = { rejilla: [150, 190], grande: [370, 390], lista: [80, 90], tabla: [40, 50] };

const LETRA = [['Movil', 'roboto'], ['MovilSerif', 'noto-serif']].flatMap(([n, f]) => [400, 600, 700].map(w => `@font-face{font-family:${n};font-weight:${w};src:url(data:font/woff2;base64,${fs.readFileSync(path.join(LETRAS, `${f}-latin-${w}-normal.woff2`)).toString('base64')})}`)).join('')
  + 'html,body,button,input,select{font-family:Movil!important}:root{--serif:MovilSerif!important}';
// cuánto de la pantalla (sin la barra de abajo ni la del navegador: 412 × 762 en un Pixel 9a) puede ir antes del primer disco; el calendario y el artista llevan otra cosa delante a propósito
const ALTO = 762, TOPE_ANTES = 48, SIN_TOPE = ['calendario', 'calendario_dia', 'artista', 'listas_anio', 'ficha', 'mi_musica', 'esperados'];

const [TROZO, TROZOS] = (opt('--trozo') || '1/1').split('/').map(Number);
(async () => {
  const srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html'; const f = path.join(RAIZ, p);
    if (!f.startsWith(RAIZ) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'text/plain' }); fs.createReadStream(f).pipe(r); });
  await new Promise(o => srv.listen(0, o)); const U = opt('--url') || `http://localhost:${srv.address().port}/`;
  const leer = f => JSON.parse(fs.readFileSync(path.join(RAIZ, 'data', f), 'utf8')), base = leer('base.json'), ini = leer('inicio.json').discos, top = leer('top/2025-todas.json');
  const masDe = f => Object.entries(ini.flatMap(f).filter(Boolean).reduce((m, x) => (m[x] = (m[x] || 0) + 1, m), {})).sort((a, b) => b[1] - a[1])[0]?.[0];
  const hoy = base.actualizado.slice(0, 10), dias = n => new Date(Date.parse(hoy) + n * 864e5).toISOString().slice(0, 10), sub = masDe(d => d.subgeneros), pais = masDe(d => d.pais), sello = masDe(d => d.sello), e = encodeURIComponent;
  const CASOS = { portada: '', semana: `?desde=${dias(-7)}&hasta=${dias(-1)}`, dias30: `?desde=${dias(-30)}&hasta=${hoy}`, todas: '?desde=', anio_viejo: '?desde=2025-01-01&hasta=2025-12-31', anio_actual: `?desde=${hoy.slice(0, 4)}-01-01&hasta=${hoy.slice(0, 4)}-12-31`,
    destacados: '?dest=1', familia: '?familia=' + Object.keys(base.familias)[4], genero: '?sub=' + sub, generos_varios: '?sub=' + Object.keys(base.caras || { [sub]: 1 }).slice(0, 2).join(','), genero_nota: `?sub=${sub}&orden=nota`,
    orden_nota: '?orden=nota', orden_fama: '?orden=fama', orden_artista: '?orden=artista', orden_resenas: '?orden=resenas', nota_min: '?nmin=8', con_resenas: '?resenas=1', pais: '?pais=' + pais, medio: '?medio=' + e(base.medios?.[0]?.id || ''), sello: '?sello=' + e(sello || ''),
    buscar: '?q=love', mejor: '?orden=mejor&anio=2025', mejor_familia: '?orden=mejor&anio=2025&familia=metal', esperados: '?orden=calendario@[data-vista-prox="esperados"]', calendario: '?orden=calendario',
    calendario_dia: '?orden=calendario@.cal-dia:not([disabled])', mi_musica: '?milista=1', listas_anio: '?orden=mejor&anio=2025@L', ficha: '?orden=mejor&anio=2025@F', artista: '?artista=' + e(top[0].artista) };
  const b = await chromium.launch(), cola = Object.entries(CASOS).filter(([k]) => !SOLO || SOLO.includes(k)).flatMap(([k, q]) => Object.keys(VISTAS).flatMap(v => ['es', 'en'].map(l => [k, q, v, l]))).filter((_, i) => i % TROZOS === TROZO - 1), mal = []; let n = 0;
  const trabajar = async () => {
    const ctx = await b.newContext({ viewport: { width: 412, height: ALTO }, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block' });
    if (!FOTOS) await ctx.route(u => u.hostname !== new URL(U).hostname, r => /image/.test(r.request().resourceType()) ? r.fulfill({ body: PUNTO, contentType: 'image/png' }) : r.abort());
    await ctx.addInitScript(l => { const poner = () => { const s = document.createElement('style'); s.textContent = l; document.head.append(s); }; document.head ? poner() : addEventListener('DOMContentLoaded', poner); }, LETRA);
    const p = await ctx.newPage(); let error = ''; p.on('pageerror', x => { error = x.message; });
    for (let c; (c = cola.shift());) {
      const [k, q, v, idi] = c, [url, toque] = q.split('@'); error = '';
      try {
        if (p.url() === 'about:blank') await p.goto(U + 'icono-192.png');
        await p.evaluate(([v, l, idi]) => { localStorage.clear(); localStorage.setItem('nd:idioma', JSON.stringify(idi)); localStorage.setItem('nd:vista', JSON.stringify(v)); localStorage.setItem('nd:milista', JSON.stringify(l)); },
          [v, k === 'mi_musica' ? Object.fromEntries(top.slice(0, 6).map((d, i) => [d.id, { a: d.artista, t: d.titulo, f: d.fecha, guardado: hoy, e: { [['luego', 'fav', 'escuchado'][i % 3]]: 1 } }])) : {}, idi]);
        await p.goto(U + url, { waitUntil: 'domcontentloaded' });
        await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('#esqueletoLista, .a-cargando') && document.querySelector('#contenido [data-id]:not(.previa *), #contenido .cal-dia, #contenido .vacio-caja'), null, { timeout: 15000 });
        if (toque === 'L') { await p.click('#verListas'); await p.locator('.lista-anual summary').first().click(); }      // listas de fin de año: cada disco con su hueco y foto donde la tenemos
        else if (toque === 'F') { await p.evaluate(() => abrirFicha(document.querySelector('#contenido [data-id]').dataset.id)); await p.waitForSelector('#ficha .con-miniatura', { state: 'attached' }); }
        else if (toque) await p.locator(`#contenido ${toque}`).first().click(); await p.waitForTimeout(500);
        if (toque === 'L' || toque === 'F') {
          const m = await p.evaluate(q => { const f = q === 'L' ? [...document.querySelectorAll('.lista-anual[open] li')] : [...document.querySelectorAll('#ficha .con-miniatura, #ficha .mini')], con = f.filter(x => x.querySelector('.portada img')).length;
            const r = []; if (!f.length || f.some(x => !x.querySelector('.portada'))) r.push('hay discos sin sitio para la foto'); if (con < f.length / 3) r.push(`solo ${con} de ${f.length} con foto`);
            if (q === 'F' && Math.abs(document.querySelector('#ficha .f-portada').getBoundingClientRect().width - innerWidth) > 40) r.push('la portada de la ficha no ocupa el ancho');
            if (document.documentElement.scrollWidth > innerWidth) r.push('se sale a lo ancho'); return r; }, toque);
          if (error) m.push('error de la página: ' + error.slice(0, 120)); n++; if (m.length) mal.push(`${k} · ${v} · ${idi}: ${m.join(' · ')}`); if (FOTOS) { await p.waitForTimeout(1200); await p.screenshot({ path: path.join(FOTOS, `mv-${v}-${k}-${idi}.png`) }); } continue;
        }
        const r = await p.evaluate(([min, max, tope]) => {
          const m = document.querySelector('#contenido'), f = [], ve = x => x.offsetParent !== null || x.getClientRects().length, nom = x => (x.className || x.tagName) + '';
          const cosas = [...m.querySelectorAll('.tarjeta, .ranking-disco, .tabla-discos tbody tr, .discografia li, .abre-ficha.fila, .f-lista li:not(:has([data-olvidar]))')].filter(ve);
          if (!cosas.length) f.push('no hay ningún disco');
          const sinHueco = cosas.filter(x => !x.querySelector('.portada')); if (sinHueco.length) f.push(`${sinHueco.length} discos sin sitio para la foto (${nom(sinHueco[0])} en ${sinHueco[0].closest('[data-seccion]')?.dataset.seccion})`);
          const gris = cosas.filter(x => { const i = x.dataset.id || x.querySelector('[data-id]')?.dataset.id; return x.querySelector('.portada') && POR_ID[i]?.portada && !x.querySelector('.portada img'); }); if (gris.length) f.push(`${gris.length} discos con foto que salen en gris`);
          const princ = cosas.filter(x => !x.matches('.fila')); const anchos = [...new Set(princ.map(x => Math.round(x.querySelector('.portada')?.getBoundingClientRect().width || 0)))].filter(w => w && (w < min || w > max)); if (anchos.length) f.push(`portadas de ${anchos.join('/')} px (toca ${min}-${max})`);
          if (cosas.length > 1 && !m.querySelector('[data-vista]')) f.push('sin botones de vista');
          // N9.564: los botones de vista van en la fila del título, no entre las portadas; la fila mide una línea (dos si el título es largo) y nada se le sale
          const bv = m.querySelector('.vistas-lista')?.getBoundingClientRect(), c1 = princ[0]?.getBoundingClientRect(); if (bv && c1 && scrollY === 0 && c1.top >= 0 && princ[0].closest('section') === m.querySelector('.vistas-lista').closest('section') && bv.bottom > c1.top) f.push(`los botones de vista se meten ${Math.round(bv.bottom - c1.top)} px en los discos`);
          const barra = m.querySelector('.barra-lista')?.getBoundingClientRect(); if (barra && barra.height > 52) f.push(`la fila de los botones mide ${Math.round(barra.height)} px`);
          if (barra && [...m.querySelector('.barra-lista').children].some(x => x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).display !== 'inline' && !x.matches('.orden-vista'))) f.push('un texto de la fila de los botones queda cortado');
          const rej = princ[0]?.closest('.rejilla'); if (rej && Math.abs(rej.getBoundingClientRect().width - m.clientWidth + 32) > 2) f.push(`la cuadrícula mide ${Math.round(rej.getBoundingClientRect().width)} px de ${m.clientWidth - 32}`);
          const antes = Math.round((princ[0]?.getBoundingClientRect().top + scrollY) / innerHeight * 100); if (tope && antes > tope) f.push(`el primer disco empieza al ${antes} % de la pantalla (tope ${tope} %)`);
          const total = m.querySelector('.barra-lista > .b-n'), n0 = DATOS.discos.filter(d => pasa(d)).length; if (total && !/\+/.test(total.textContent) && +total.textContent.replace(/\D/g, '') < n0) f.push(`dice «${total.textContent}» y hay ${n0}`);
          const ancho = document.documentElement.scrollWidth - innerWidth; if (ancho > 0) f.push(`se sale ${ancho} px a lo ancho`);
          let pisa = 0, ej = ''; for (const x of cosas.slice(0, 60)) { const t = [...x.querySelectorAll('.t-titulo, .t-artista, .t-meta, .t-estilo, .r-titulo, .r-artista, .r-meta, .c-artista, .c-disco button, .d-titulo, .enlace-filtro, .d-anio, .f-texto b')].filter(ve).map(y => { const g = document.createRange(); g.selectNodeContents(y); return [y, g.getBoundingClientRect(), y.getBoundingClientRect()]; }).filter(z => z[1].width);
            for (let i = 0; i < t.length; i++) for (let j = i + 1; j < t.length; j++) { if (t[i][0].contains(t[j][0]) || t[j][0].contains(t[i][0])) continue; const a = t[i][1], b = t[j][1], w = Math.min(a.right, b.right, t[i][2].right, t[j][2].right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom, t[i][2].bottom, t[j][2].bottom) - Math.max(a.top, b.top, t[i][2].top, t[j][2].top); if (w > 3 && h > 5) { pisa++; ej ||= `${t[i][0].textContent.slice(0, 20)} / ${t[j][0].textContent.slice(0, 20)}`; } } }
          if (pisa) f.push(`${pisa} textos que se pisan (${ej})`); return { f, n: cosas.length }; }, [...VISTAS[v], SIN_TOPE.includes(k) ? 0 : TOPE_ANTES]);
        // al bajar y volver a subir solo queda pegada la fila del buscador
        const tapa = await p.evaluate(async () => { const e = ms => new Promise(o => setTimeout(o, ms)); if (document.documentElement.scrollHeight < innerHeight * 2) return 0; scrollTo(0, 900); await e(120); scrollTo(0, 700); await e(320);
          const t = Math.max(0, ...[...document.querySelectorAll('.cab, .cab > *')].map(x => x.getBoundingClientRect()).filter(q => q.height && q.top < 20 && q.bottom > 0).map(q => q.bottom)); scrollTo(0, 0); return Math.round(t / innerHeight * 100); });
        if (tapa > 12) r.f.push(`al volver a subir la cabecera tapa el ${tapa} % de la pantalla`);
        if (error) r.f.push('error de la página: ' + error.slice(0, 120)); n++; if (r.f.length) mal.push(`${k} · ${v} · ${idi}: ${r.f.join(' · ')}`);
        if (FOTOS) { await p.waitForTimeout(1500); await p.screenshot({ path: path.join(FOTOS, `mv-${v}-${k}-${idi}.png`) }); }
      } catch (x) { mal.push(`${k} · ${v} · ${idi}: ${String(x.message).split('\n')[0].slice(0, 160)}`); n++; }
    } };
  await Promise.all([trabajar(), trabajar(), trabajar(), trabajar()]); await b.close(); srv.close();
  console.log(mal.length ? mal.sort().join('\n') : ''); console.log(`${n} combinaciones de pantalla y vista, ${mal.length} mal`); process.exit(mal.length ? 1 : 0);
})().catch(x => { console.error(x); process.exit(1); });
