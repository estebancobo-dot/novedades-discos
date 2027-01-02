// Prueba desechable, no es la web nueva: la misma lista (discos y fotos de verdad) con dos motores.
//   ?motor=nativo     todos los discos en la página; el navegador solo dibuja los trozos cercanos (content-visibility)
//   ?motor=huecos     todos los trozos tienen su sitio exacto desde el principio; se escriben al acercarse y no se quitan (content-visibility + IntersectionObserver)
//   ?motor=tanstack   solo están en la página las filas cercanas (TanStack Virtual)
import { Virtualizer, observeWindowRect, observeWindowOffset, windowScroll } from './vendor/index.js';
const q = new URLSearchParams(location.search), motor = q.get('motor') || 'nativo', COL = 2, POR_TROZO = 6, FOTO_ANTES = +(q.get('antes') || 6000);      // `antes`: píxeles que se adelantan; `libre`: discos que se escriben con el móvil libre; `primero=1`: lo que se ve pide sus fotos antes
document.documentElement.dataset.estilo = q.get('estilo') || 'fanzine';
const main = document.querySelector('#contenido'), esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const discos = await (await fetch(`/lista.json?f=${q.get('f') || 'country'}`)).json();
const carta = (d, i, carga = 'lazy') => { const u = expandirPortada(d.p), j = u && srcsetPortada(u);
  return `<button class="tarjeta" data-id="${esc(d.id)}" aria-setsize="${discos.length}" aria-posinset="${i + 1}"><div class="t-img"><div class="portada"><div class="vacia${u ? ' tono' : ''}"${d.c ? ` style="background:#${d.c}"` : ''}></div>${u ? `<img loading="${carga}" decoding="async" alt="" src="${u}"${j ? ` srcset="${j}" sizes="46vw"` : ''}>` : ''}</div></div>
  <div class="t-texto"><div class="t-titulo">${esc(d.t)}</div><div class="t-artista">${esc(d.a)}</div><div class="t-meta">${esc(d.f)}</div></div></button>`; };
const filas = []; for (let i = 0; i < discos.length; i += COL) filas.push(discos.slice(i, i + COL));
const fila = (l, n, carga) => l.map((d, j) => carta(d, n * COL + j, carga)).join('');
const t0 = performance.now();
if (motor === 'nativo') {
  let h = ''; for (let i = 0; i < filas.length; i += POR_TROZO) { const l = filas.slice(i, i + POR_TROZO); h += `<div class="p-trozo" style="--filas:${l.length}">${l.map((x, j) => `<div class="p-fila">${fila(x, i + j)}</div>`).join('')}</div>`; }
  main.innerHTML = h;
  const cerca = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { cerca.unobserve(e.target); for (const i of e.target.getElementsByTagName('img')) i.loading = 'eager'; } }, { rootMargin: `${FOTO_ANTES}px 0px` });
  for (const x of main.children) cerca.observe(x);
} else if (motor === 'huecos') {
  const MAX_LIBRE = +(q.get('libre') ?? 3000), DE = new WeakMap(); let h = '';
  for (let i = 0; i < filas.length; i += POR_TROZO) h += `<div class="p-trozo" style="--filas:${Math.min(POR_TROZO, filas.length - i)}"></div>`;
  main.innerHTML = h; [...main.children].forEach((e, n) => DE.set(e, n * POR_TROZO));
  const escribir = (e, carga) => { const i = DE.get(e); if (!e.firstChild) e.innerHTML = filas.slice(i, i + POR_TROZO).map((x, j) => `<div class="p-fila">${fila(x, i + j, carga)}</div>`).join(''); else for (const x of e.getElementsByTagName('img')) x.loading = 'eager'; };
  const cerca = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { cerca.unobserve(e.target); escribir(e.target, 'eager'); } }, { rootMargin: `${FOTO_ANTES}px 0px` });
  for (const e of main.children) cerca.observe(e);
  let n = 0; const libre = plazo => { while (n < main.children.length && n * POR_TROZO * COL < MAX_LIBRE && plazo.timeRemaining() > 6) escribir(main.children[n++], 'lazy'); if (n < main.children.length && n * POR_TROZO * COL < MAX_LIBRE) requestIdleCallback(libre); }; requestIdleCallback(libre);
} else {
  const alto = (innerWidth - 32 - 12) / 2 + 90 + 26, caja = document.createElement('div'), puestas = new Map(); caja.className = 'p-virtual'; main.append(caja);
  const pintar = () => { const l = v.getVirtualItems(), quedan = new Set(l.map(x => x.index));
    for (const [i, e] of puestas) if (!quedan.has(i)) { e.remove(); puestas.delete(i); }
    for (const x of l) if (!puestas.has(x.index)) { const e = document.createElement('div'); e.className = 'p-fila'; e.style.top = `${x.start}px`; e.innerHTML = fila(filas[x.index], x.index, q.get('primero') ? 'lazy' : 'eager'); caja.append(e); puestas.set(x.index, e); }
    if (q.get('primero')) { const a = v.scrollOffset ?? 0; for (const [i, e] of puestas) { const y = i * alto; for (const im of e.getElementsByTagName('img')) im.fetchPriority = y > a - alto && y < a + innerHeight ? 'high' : 'low'; } } };
  const v = new Virtualizer({ count: filas.length, getScrollElement: () => window, estimateSize: () => alto, overscan: Math.ceil(FOTO_ANTES / alto), observeElementRect: observeWindowRect, observeElementOffset: observeWindowOffset, scrollToFn: windowScroll, initialRect: { width: innerWidth, height: innerHeight }, onChange: pintar });
  v._didMount(); v._willUpdate(); caja.style.height = `${v.getTotalSize()}px`; pintar();
}
document.body.offsetHeight; window.__montar = Math.round(performance.now() - t0); window.__lista = discos.length;
