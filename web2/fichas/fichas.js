// Maqueta para medir con qué se hacen las fichas: una plantilla fija que no se rehace, y el viaje de la portada de tres maneras (?modo=nada | viaje | transicion).
// «viaje» mueve la propia portada de la ficha con la animación del navegador (Web Animations); «transicion» usa las fotografías de pantalla de View Transitions.
'use strict';
const $ = (s, e = document) => e.querySelector(s), MODO = new URLSearchParams(location.search).get('modo') || 'viaje', POR = new Map(), DATOS = new Map(), FOTOS = new Map(), FOTO_DE = new Map(), MS = 250;
const propia = (c, n) => `https://estebancobo-dot.github.io/portadas-${c.slice(3, 7)}/p/${c.slice(8, 10)}/${c.slice(8)}-${n}.avif`, deezer = (h, n, t = 'cover') => `https://cdn-images.dzcdn.net/images/${t}/${h}/${n}x${n}-000000-80-0-0.webp`;
const foto = (c, n) => !c ? '' : c.startsWith('pa:') ? propia(c, n) : c.startsWith('dz:') ? deezer(c.slice(3), n > 400 ? 1000 : 500) : '';
const pintado = () => new Promise(r => requestAnimationFrame(() => { const m = new MessageChannel(); m.port1.onmessage = r; m.port2.postMessage(0); }));
const clave = n => n.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// Un solo encargado de bajar: nada se pide dos veces
const datos = u => { if (!DATOS.has(u)) DATOS.set(u, fetch(u).then(r => r.json()).catch(e => { DATOS.delete(u); throw e; })); return DATOS.get(u); };
const imagen = (u, prioridad = 'auto') => { if (!u) return Promise.reject(new Error('sin foto')); if (!FOTOS.has(u)) { const i = new Image(), x = { i, lista: false }; i.fetchPriority = prioridad; i.src = u; x.p = i.decode().then(() => { x.lista = true; return u; }); x.p.catch(() => { if (FOTOS.get(u) === x) FOTOS.delete(u); }); FOTOS.set(u, x); } return FOTOS.get(u).p; };
// Lo que se acaba de tocar va primero: lo que venía de camino por si acaso se corta. Sin esto, la maqueta tardaba más que la web actual (ver FICHAS-HERRAMIENTA.md)
const primero = (...us) => { if (CORTAR) for (const [u, x] of FOTOS) if (!x.lista && !us.includes(u)) { FOTOS.delete(u); x.i.src = ''; } }, CORTAR = new URLSearchParams(location.search).get('cortar') !== '0';
const preparar = (id, p) => { const d = POR.get(id); if (d?.portada) imagen(foto(d.portada, 800), p).catch(() => {}); return datos(`/data/d/${encodeURIComponent(id)}.json`).then(x => { if (x.af) { FOTO_DE.set(x.r.artista, x.af); imagen(deezer(x.af, 500, 'artist'), 'low').catch(() => {}); } datos(`/data/artistas/${clave(x.r.artista)}.json`).then(a => imagen(fotoArtista(a) && deezer(fotoArtista(a), 500, 'artist'), 'low')).catch(() => {}); return x; }); };
const fotoArtista = a => { const z = a.artistas.length === 1 && a.artistas[0].dz; return z?.foto || ''; };

// El cambio de pantalla: el único que abre, cierra y mueve la portada. `desde`: la foto que viaja
let EN_MARCHA = null;
function acabar() { const t = EN_MARCHA; EN_MARCHA = null; t?.(); }
function cambio(hacer, desde, hasta) {
  acabar(); const quieto = MODO === 'nada' || matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (quieto || !desde) return hacer();
  if (MODO === 'transicion' && document.startViewTransition) {
    desde.style.viewTransitionName = 'portada';
    const t = document.startViewTransition(() => { desde.style.viewTransitionName = ''; hacer(); hasta.style.viewTransitionName = 'portada'; });
    EN_MARCHA = () => t.skipTransition(); t.finished.finally(() => { hasta.style.viewTransitionName = ''; }); return;
  }
  const a = desde.getBoundingClientRect(); hacer(); const b = hasta.getBoundingClientRect();
  const v = hasta.animate([{ transform: `translate(${a.left - b.left}px, ${a.top - b.top}px) scale(${a.width / b.width}, ${a.height / b.height})` }, { transform: 'none' }], { duration: MS, easing: 'cubic-bezier(.2, 0, 0, 1)' });
  EN_MARCHA = () => v.finish();
}
const F = $('#ficha'), A = $('#artista'), L = $('#lista');
// Lo que queda debajo se aparta del teclado y del lector DESPUÉS de pintar lo nuevo
const apartar = () => pintado().then(() => { L.inert = !!document.querySelector('.ficha.ve'); });
const parte = (caja, n, h) => { const e = $(`[data-parte=${n}]`, caja); if (e.dataset.de !== h) { e.dataset.de = h; e.innerHTML = h; } };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const mini = d => `<a class="mini" data-abrir="${esc(d.id)}"><img src="${foto(d.portada, 400)}" alt="" loading="lazy"><b>${esc(d.titulo)}</b></a>`;
function ponFoto(caja, puesta, grande) {
  const b = $('.base', caja), g = $('.grande', caja); if (puesta) b.src = puesta; else b.removeAttribute('src'); g.removeAttribute('src'); caja.dataset.va = grande;
  if (grande) imagen(grande, 'high').then(u => { if (caja.dataset.va === u) { g.src = u; if (!b.src) b.src = u; } }).catch(() => {});
}
function abrirDisco(id, desde) {
  const d = POR.get(id), nueva = () => { F.dataset.id = id; F.scrollTop = 0; $('h1', F).textContent = d?.titulo || ''; $('.artista', F).textContent = d?.artista || ''; $('.cortos', F).textContent = d ? [d.fecha, d.sello].filter(Boolean).join(' · ') : ''; $('.nota', F).textContent = d?.nota ? `${d.nota} (${d.n_notas})` : '';
    for (const p of F.querySelectorAll('[data-parte]')) { p.textContent = ''; delete p.dataset.de; }
    ponFoto($('.foto', F), desde?.currentSrc || (d ? foto(d.portada, 400) : ''), d ? foto(d.portada, 800) : ''); F.classList.add('ve'); A.classList.remove('ve'); };
  primero(foto(d?.portada, 800)); const listo = preparar(id, 'high'); cambio(nueva, desde, $('.foto', F)); apartar(); F.focus({ preventScroll: true });
  return listo.then(({ r, f, p, m }) => { if (F.dataset.id !== id) return; if (!d) { POR.set(id, r); nueva(); }
    parte(F, 'dicen', (f.dicen || []).map(x => `<p>${esc(x)}</p>`).join('')); parte(F, 'resenas', f.resenas?.length ? '<h2>Crítica</h2>' + f.resenas.slice(0, 6).map(x => `<div class="resena"><b>${esc(x.nombre)}</b> ${esc(x.nota)}<p>${esc(x.frase)}</p></div>`).join('') : '');
    parte(F, 'canciones', f.canciones?.length ? '<h2>Canciones</h2><ol>' + f.canciones.map(x => `<li>${esc(x.t || x.n || x)}</li>`).join('') + '</ol>' : ''); const otros = [...(m || []), ...(p || [])].map(x => x.d || x).filter(x => x?.id); for (const x of otros) if (!POR.has(x.id)) POR.set(x.id, x);
    parte(F, 'parecidos', otros.length ? `<h2>Parecidos</h2><div class="fila">${otros.slice(0, 12).map(mini).join('')}</div>` : ''); parte(F, 'fuentes', `<h2>Fuentes</h2><p>${esc((f.fuentes || []).map(x => x.nombre || x).join(', '))}</p>`); F.dataset.entera = id; });
}
function fotoDeArtista(z) { const c = $('.foto', A), m = z && deezer(z, 500, 'artist'); ponFoto(c, '', ''); if (!z) return; c.dataset.va = z; primero(m); imagen(m, 'high').then(() => { if (c.dataset.va !== z) return; $('.base', c).src = m; return imagen(deezer(z, 1000, 'artist')).then(u => { if (c.dataset.va === z) $('.grande', c).src = u; }); }).catch(() => {}); }
function abrirArtista(nombre, desde) {
  primero(FOTO_DE.has(nombre) ? deezer(FOTO_DE.get(nombre), 500, 'artist') : '');
  const u = `/data/artistas/${clave(nombre)}.json`, nueva = () => { A.dataset.n = nombre; A.scrollTop = 0; $('h1', A).textContent = nombre; for (const p of A.querySelectorAll('[data-parte]')) { p.textContent = ''; delete p.dataset.de; } fotoDeArtista(FOTO_DE.get(nombre)); A.classList.add('ve'); };
  nueva(); apartar(); A.focus({ preventScroll: true });
  return datos(u).then(x => { if (A.dataset.n !== nombre) return; const a = x.artistas[0] || {}; if (!FOTO_DE.has(nombre)) fotoDeArtista(fotoArtista(x)); $('.cortos', A).textContent = [a.ciudad, a.inicio].filter(Boolean).join(' · '); const d = x.artistas.flatMap(y => y.d || []).concat(x.d || []);
    for (const y of d) if (y.id && !POR.has(y.id)) POR.set(y.id, y); parte(A, 'discos', d.length ? `<h2>En la web</h2><div class="fila">${d.filter(y => y.id).map(mini).join('')}</div>` : ''); parte(A, 'bio', a.bio ? `<h2>Sobre</h2><p>${esc(a.bio)}</p>` : ''); parte(A, 'miembros', a.miembros ? `<h2>Miembros</h2><p>${esc(a.miembros.map(y => y.n).join(', '))}</p>` : ''); });
}
function cerrar() {
  if (A.classList.contains('ve')) { acabar(); A.classList.remove('ve'); return apartar(); }
  acabar(); F.classList.remove('ve'); apartar();
}
document.addEventListener('pointerdown', e => { const t = e.target.closest?.('[data-id], [data-abrir]'); acabar(); if (t && !t.matches('.ficha')) preparar(t.dataset.id || t.dataset.abrir, 'high').catch(() => {}); }, true);
document.addEventListener('click', e => {
  const t = e.target.closest?.('[data-volver], [data-ir-artista], [data-paso], [data-abrir], .tarjeta'); if (!t) return;
  if (t.matches('[data-volver]')) return cerrar(); if (t.matches('[data-ir-artista]')) return abrirArtista(t.textContent, null);
  if (t.matches('[data-paso]')) { const i = ORDEN.indexOf(F.dataset.id) + +t.dataset.paso; if (ORDEN[i]) abrirDisco(ORDEN[i], null); return; }
  abrirDisco(t.dataset.abrir || t.dataset.id, $('img', t));
});
let ORDEN = [];
// Con la lista quieta: los datos de lo que se ve y, cuando ya están sus fotos, las grandes
let reloj = 0; const quieta = () => { clearTimeout(reloj); reloj = setTimeout(async () => { const v = [...L.children].filter(e => { const r = e.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; }); await Promise.all(v.map(e => $('img', e).decode().catch(() => {}))); for (const e of v) preparar(e.dataset.id, 'low').catch(() => {}); }, 200); };
addEventListener('scroll', quieta, { passive: true });
if (window.DISCO) { const { r } = window.DISCO; POR.set(r.id, r); DATOS.set(`/data/d/${encodeURIComponent(r.id)}.json`, Promise.resolve(window.DISCO)); $('.foto', F).style.viewTransitionName = 'portada'; abrirDisco(r.id, null); }      // una página por disco
else datos('/data/inicio.json').then(({ discos }) => { const d = discos.filter(x => /^(pa|dz):/.test(x.portada || '') && x.fecha <= new Date().toISOString().slice(0, 10)).slice(0, 160); for (const x of d) POR.set(x.id, x); ORDEN = d.map(x => x.id);
  L.innerHTML = d.map(x => { const h = `<img src="${foto(x.portada, 400)}" alt="" loading="lazy"><b>${esc(x.titulo)}</b><span>${esc(x.artista)}</span><span>${esc(x.fecha)} ${esc(x.sello)}</span>`; return MODO === 'paginas' ? `<a class="tarjeta" data-id="${esc(x.id)}" href="/pagina/${encodeURIComponent(x.id)}.html" onclick="event.stopPropagation(); this.querySelector('img').style.viewTransitionName = 'portada'">${h}</a>` : `<article class="tarjeta" data-id="${esc(x.id)}" tabindex="0">${h}</article>`; }).join(''); quieta(); });
