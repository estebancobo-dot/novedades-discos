"use strict";
// N9.706: la lista de discos por meses, desde cero, con TanStack Virtual. Hoy, la rejilla de una familia (`?familia=country`); las demás siguen con los trozos y huecos de 02-portadas.js.
// 1. El alto de la página sale de los DATOS: cuántos discos hay en cada mes y cuánto mide una tarjeta. Se sabe entero desde el principio y no cambia al bajar: nada se corrige después.
// 2. En la página solo están las filas que se ven y unas pocas alrededor. Las ya hechas se guardan: al volver a pasar se pone la misma, con sus mismas fotos.
// 3. Una sola cola de fotos: las que se ven, al momento; después las que vienen, hacia donde se va.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/.
const CAJAS_FILAS = $("#contenido").getElementsByClassName("filas"), laLista = () => CAJAS_FILAS[0]?.lista;
const DISCOS_HECHOS = 600;      // de cuántos discos se guardan las filas ya hechas, a la vista o no
const A_LA_VEZ_LISTA = 10;      // fotos de las que vienen, a la vez: con 20 (a 12 Mb/s) cada una tarda el doble y llegan cuando la fila ya ha pasado
const mesesDeGenero = () => { const [k] = clavesGenero(); return k && tengo(urlGenero(k, "reciente"))?.meses; };
// Con filas, si se sabe cuántos discos hay en cada mes que falta por bajar (o no falta ninguno)
const conFilas = () => VISTA === "rejilla" && estado.familia !== "todas" && !estado.subs.size && !estado.sello && !estado.milista && (totalPerezoso() == null || !!mesesDeGenero());

// ------------------------------------------------------------ cuánto mide cada cosa
// Una tarjeta, un disco en grande y un título de mes, con el texto más largo que pueden llevar, puestos en la página sin que se vean. Si cambian (se gira el móvil, otra letra, otro estilo) el navegador avisa
function sondaHTML() {
  const largo = l => l.reduce((a, b) => b.length > a.length ? b : a, ""), d = { id: "", titulo: "Mmmmm ".repeat(40), artista: "M", fecha: "2000-09-30", nota: 8.8, n_notas: 9, n_resenas: 88, interes: 5, familias: [], subgeneros: [] };
  d.subgeneros = [Object.values(DATOS.familias).flatMap(f => f.grupos.flatMap(g => g.subs.map(s => s.id))).reduce((a, b) => estiloDe({ ...d, subgeneros: [b] }).length > estiloDe({ ...d, subgeneros: [a] }).length ? b : a)];
  const mes = largo(Array.from({ length: 12 }, (_, i) => `2000-${String(i + 1).padStart(2, "0")}`).map(m => tituloMes(m, 888, true)));
  return `<div class="sonda" aria-hidden="true" inert>${mes}<div class="rejilla">${enCarril(d)}</div><div class="rejilla">${tarjeta(d)}</div></div>`.replace(/ data-[\w-]+="[^"]*"/g, "");      // sin datos: no es un disco ni lleva a ningún sitio
}
function medirSonda(L) {
  const [mes, conGrande, normal] = L.sonda.children, caja = x => x.getBoundingClientRect(), c = getComputedStyle(normal), g = caja(conGrande.firstElementChild), n = caja(normal.firstElementChild), hueco = parseFloat(c.columnGap) || 0;
  const col = c.gridTemplateColumns.split(" ").length, arriba = caja(L.sonda).top, titulo = caja(conGrande).top - arriba;
  return { col, aire: Math.round(parseFloat(c.rowGap) || 0), carta: Math.ceil(n.height), grande: Math.ceil(g.height), ocupa: Math.min(col, Math.round((g.width + hueco) / (n.width + hueco))), titulo: Math.ceil(titulo), primero: Math.ceil(titulo - parseFloat(getComputedStyle(mes).marginTop)) };
}

// ------------------------------------------------------------ qué lleva cada fila, desde los datos
function filasDeDatos({ col, aire, carta, grande, ocupa, titulo, primero }) {
  const porMes = new Map(); ordenDeLista(porMes)(losQuePasan());
  const medias = necesitaCompleto(), cov = coberturaMeses().slice(0, 7), falta = m => medias && m < cov && !anioListo(m.slice(0, 4)), cuantos = medias && perezosaPosible() && mesesDeGenero() || {};
  const meses = new Map(); for (const [m, ds] of porMes) if (m[0] === "p" || !falta(m)) meses.set(m, { ds, n: ds.length, conGrande: conDiscoGrande(ds) });
  const desde = estado.desde.slice(0, 7), hasta = (estado.hasta || "9999").slice(0, 7);
  for (const [a, l] of Object.entries(cuantos)) l.forEach((n, i) => { const m = `${a}-${String(i + 1).padStart(2, "0")}`; if (n && m >= desde && m <= hasta && falta(m)) meses.set(m, { n: Math.abs(n), conGrande: n < 0 }); });
  const orden = [...meses.keys()].sort((a, b) => a[0] === "p" ? b[0] === "p" ? a.localeCompare(b) : 1 : b[0] === "p" ? -1 : b.localeCompare(a)), filas = []; let de = 1;
  for (const m of orden) {
    const { ds, n, conGrande } = meses.get(m);
    for (let i = 0; i < n;) {
      const esGrande = conGrande && !i, caben = Math.min(n - i, esGrande ? 1 + col - ocupa : col);
      filas.push({ k: `${m} ${i}`, m, n: caben, del: n, de, titulo: !i, primera: !filas.length, grande: esGrande, ds: ds?.slice(i, i + caben),
        h: (i ? 0 : filas.length ? titulo : primero) + (esGrande ? Math.max(grande, caben > 1 ? carta : 0) : carta) + (i + caben < n ? aire : 0) });
      i += caben; de += caben;
    }
  }
  return filas;
}
const SIN_DATOS = '<div class="tarjeta"><div class="t-img"><div class="portada"></div></div></div>';
function marcarGuardados(el) { for (const c of el.querySelectorAll("[data-id]")) { const b = c.querySelector(".lista-badge"); if (!!b === !!MI_LISTA[c.dataset.id]) continue; if (b) b.remove(); else c.querySelector(".t-img").insertAdjacentHTML("beforeend", marcaLista(c.dataset.id)); } }
// La fila hecha: la que ya había o una nueva. Sus fotos llevan apuntado de dónde salen y aún no piden nada
function filaHecha(L, i) {
  const f = L.filas[i], firma = (f.ds ? f.ds.map(d => d.id).join() : f.n) + L.discos; let h = L.hechas.get(f.k); L.hechas.delete(f.k);
  if (h?.firma === firma) { if (!h.el.isConnected) marcarGuardados(h.el); }
  else {
    const dentro = plantilla(`${f.titulo ? tituloMes(f.m, f.del, f.grande) : ""}<div class="rejilla">${f.ds ? f.ds.map((d, j) => f.grande && !j ? enCarril(d) : tarjeta(d)).join("") : SIN_DATOS.repeat(f.n)}</div>`), fotos = [];
    for (const x of dentro.querySelectorAll("img")) {
      x.removeAttribute("loading"); x.decoding = "async"; if (x.complete && x.naturalWidth || FOTOS.enCurso.has(x)) continue;
      x.de = { sizes: x.sizes, srcset: x.getAttribute("srcset"), src: x.getAttribute("src"), k: f.k }; x.removeAttribute("srcset"); x.removeAttribute("src"); fotos.push(x);
    }
    const el = document.createElement("div"); el.className = `renglon${f.primera ? " primera" : ""}`; el.role = "listitem"; el.ariaPosInSet = f.de; el.ariaSetSize = L.discos; el.append(dentro); h = { el, firma, fotos };
  }
  L.hechas.set(f.k, h); return h;
}

// ------------------------------------------------------------ poner y mover
const filasEn = (L, px) => Math.ceil(px / (L.m.carta + L.m.aire));
const haciaArriba = L => L.v.scrollDirection === "backward";
function ponerLista(caja, antes) {      // `antes`: la lista que había, si es la misma (otro estilo, otro idioma): se sigue en el mismo disco
  const L = caja.lista = { caja, url: urlEstado(), filas: [], hechas: new Map(), puestas: [], pidiendo: new Set(), fija: "", quieta: true, y: -1, vel: 0, donde: new Map() };
  caja.innerHTML = sondaHTML(); caja.role = "list"; L.sonda = caja.firstElementChild;
  L.v = new TanStackVirtual.Virtualizer({ count: 0, estimateSize: () => 0, getScrollElement: () => window, scrollToFn() {}, overscan: 0,
    observeElementRect: (v, avisa) => { (L.alto = () => avisa({ width: innerWidth, height: innerHeight }))(); }, observeElementOffset: (v, avisa) => { L.mueve = avisa; } });
  L.v._didMount(); L.v._willUpdate();
  L.ancla = antes?.url === L.url && !NAV.sitio ? antes.ancla : null; rehacer(L, medirSonda(L));
  new ResizeObserver(() => { if (!L.sonda.offsetWidth) return; const m = medirSonda(L); if (JSON.stringify(m) !== JSON.stringify(L.m)) rehacer(L, m); }).observe(L.sonda);
  if (!NAV.sitio?.y) mirarLista(L);      // si se vuelve a un sitio, lo pinta ponerSitio
}
// Otros datos u otras medidas. El disco que se estaba viendo se queda donde estaba
function rehacer(L, m = L.m) {
  const mismas = m === L.m;
  if (L.m && (m.col !== L.m.col || m.ocupa !== L.m.ocupa)) { for (const h of L.hechas.values()) guardarImagenes(h.el); L.hechas.clear(); }
  L.m = m; L.filas = filasDeDatos(m); L.discos = L.filas.reduce((s, f) => s + f.n, 0); L.donde = new Map(L.filas.map((f, i) => [f.k, i]));
  L.v.setOptions({ ...L.v.options, count: L.filas.length, estimateSize: i => L.filas[i].h, getItemKey: i => L.filas[i].k }); L.v.measure(); L.v.getMeasurements();
  L.caja.style.height = `${L.v.getTotalSize()}px`;
  if (L.ancla) {      // (de una fila que asoma a medias, la misma parte)
    const { id, k, top, h, start } = L.ancla; let i = id ? L.filas.findIndex(f => f.ds?.some(d => d.id === id)) : -1; if (i < 0) i = L.filas.findIndex(f => f.k === k);
    if (i >= 0) { const tapa = CAB.alto || 0, sitio = top < tapa ? tapa - (tapa - top) * L.filas[i].h / h : top, nuevo = L.v.measurementsCache[i].start,
      dif = mismas ? nuevo - start : L.caja.getBoundingClientRect().top + nuevo - sitio;      // con las mismas medidas, solo lo que haya crecido por encima: si se acaba de saltar a otro sitio, ahí se queda
      if (Math.abs(dif) > 1) scrollBy({ top: dif, behavior: "instant" }); }
  }
  if (L.y >= 0 || L.ancla) mirarLista(L);
}
function mirarLista(L) {
  if (!L.caja.isConnected) return;
  const y = -L.caja.getBoundingClientRect().top, salto = L.y >= 0 && L.quieta && Math.abs(y - L.y) > innerHeight; L.alto(); L.mueve(y, y !== L.y); if (y !== L.y) { if (L.quieta) L.fallo = false; L.y = y; seguirQuieta(L); }      // lo que no llegó se vuelve a pedir cada vez que se mueve la página (y al volver la conexión)
  ponerFilas(L); const r = L.v.range; if (!r) return;
  const tapa = CAB.alto || 0; let a = r.startIndex; while (a < r.endIndex && L.v.measurementsCache[a].end < y + tapa + L.filas[a].h / 2) a++;      // la primera que se ve más de la mitad
  const ds = L.filas[a].ds; L.ancla = { id: ds?.some(d => d.id === L.ancla?.id) ? L.ancla.id : ds?.[0].id, k: L.filas[a].k, start: L.v.measurementsCache[a].start, top: L.v.measurementsCache[a].start - y, h: L.filas[a].h };
  traerLoQueFalta(L); if (salto) cortarLejos(L); else if (!L.quieta) cortarLejos(L, "pasadas"); fotosDeLista(L);
}
// En la página, lo que se ve y una pantalla a cada lado; en movimiento, de tres a siete hacia donde se va, según lo deprisa (a 9.000 px/s, con el móvil ocupado, entre dos dibujos pasan cuatro). Y la fila que tiene el foco o el disco abierto, esté donde esté
function ponerFilas(L) {
  const r = L.v.calculateRange(); if (!r) return;
  const sube = haciaArriba(L), poco = filasEn(L, innerHeight), mucho = L.quieta ? poco : poco * (3 + Math.min(4, Math.round(L.vel / 2))), de = Math.max(0, r.startIndex - (sube ? mucho : poco)), a = Math.min(L.filas.length - 1, r.endIndex + (sube ? poco : mucho));
  const van = new Set(); for (let i = de; i <= a; i++) van.add(i);
  const foco = L.caja.contains(document.activeElement) && document.activeElement.dataset.id; for (const id of [foco, L.fija]) if (id) { const i = L.filas.findIndex(f => f.ds?.some(d => d.id === id)); if (i >= 0) van.add(i); }
  const puestas = [...van].sort((x, y) => x - y).map(i => [i, filaHecha(L, i).el]), siguen = new Set(puestas.map(x => x[1]));
  for (const el of L.puestas) if (!siguen.has(el)) el.remove();
  let sitio = L.caja.firstChild;      // las filas, en su orden (el del tabulador y el lector de pantalla); la sonda, al final
  for (const [i, el] of puestas) {
    const { start, size } = L.v.measurementsCache[i], top = `${start}px`, alto = `${size}px`; if (el.style.top !== top) el.style.top = top; if (el.style.height !== alto) el.style.height = alto;
    if (el.parentNode !== L.caja) { if (i >= r.startIndex && i <= r.endIndex) for (const x of el.querySelectorAll("img")) x.decoding = "sync"; L.caja.insertBefore(el, sitio); } else sitio = el.nextSibling;
  }
  L.puestas = puestas.map(x => x[1]);
  for (const k of L.hechas.keys()) { if (L.hechas.size * L.m.col <= DISCOS_HECHOS) break; if (!L.hechas.get(k).el.isConnected) L.hechas.delete(k); }
}
// Cuándo se ha quedado quieta la página: menos de 40 px en 150 ms (PARADA). Entre dos golpes de dedo o de rueda hay una décima quieta
function seguirQuieta(L) {
  L.quieta = false; if (L.raf) return; let y = scrollY, t0 = performance.now(), antes = [y, t0], iba = 0;
  const mira = t => {
    const va = Math.abs(scrollY - antes[0]) / Math.max(1, t - antes[1]), iba0 = L.vel; L.vel = Math.max(va, iba); iba = va; antes = [scrollY, t]; if (iba0 && !L.vel) fotosDeLista(L);      // dos dibujos seguidos sin moverse: lo que se ve, ya
    if (Math.abs(scrollY - y) > PARADA[0]) { y = scrollY; t0 = t; } if (t - t0 < PARADA[1]) { L.raf = requestAnimationFrame(mira); return; } L.raf = 0; L.quieta = true; L.vel = 0; if (!L.caja.isConnected) return; ponerFilas(L); cortarLejos(L); fotosDeLista(L); };
  L.raf = requestAnimationFrame(mira);
}
function irADisco(L, id) { L.fija = id; ponerFilas(L); }
const idsDeLista = L => L.filas.flatMap(f => f.ds?.map(d => d.id) || []);

// ------------------------------------------------------------ los años que aún no se han bajado
// Se piden según dónde se está: de un salto al final, el último año y no los de en medio
function traerLoQueFalta(L) {
  const r = L.v.range, n = filasEn(L, porDelante() * (redLenta() ? 1 : 2)), sube = haciaArriba(L), mirar = i => { const f = L.filas[i]; if (f && !f.ds) traerAnio(L, f.m.slice(0, 4)); };
  for (let i = r.startIndex; i <= r.endIndex; i++) mirar(i);
  if (!L.pidiendo.size && ABIERTA) for (let k = 1; k <= n; k++) mirar(sube ? r.startIndex - k : r.endIndex + k);
}
function traerAnio(L, a) {
  if (L.pidiendo.has(a) || L.fallo) return; L.pidiendo.add(a);
  Promise.all(clavesGenero().map(k => pedirDatos(urlGenero(k, a), { alLlegar: ds => mezclarDiscos(ds, true) }))).then(() => { if (L.fallo) L.fallo = false; }, () => { if (!L.fallo) toast(t("aviso.fallo")); L.fallo = true; })
    .then(() => { L.pidiendo.delete(a); if (!L.fallo && L.caja.isConnected) rehacer(L); });
}

// ------------------------------------------------------------ las fotos
function pedirFotosDe(h, seVe) { for (const x of h.fotos.splice(0)) { if (seVe) x.fetchPriority = "high"; for (const a of ["sizes", "srcset", "src"]) if (x.de[a]) x.setAttribute(a, x.de[a]); enCurso(x); } }
// Bajando deprisa, una fila que se habrá ido cuando lleguen sus fotos (lo que están tardando, FOTOS.tarda) no las pide: la conexión es para las que sí se van a ver
const llegaTarde = (L, i) => { const px = L.vel * FOTOS.tarda, { start, end } = L.v.measurementsCache[i]; return px > 1 && (haciaArriba(L) ? start > L.y + innerHeight - px : end < L.y + (CAB.alto || 0) + px); };
const seEsperan = (L, { startIndex, endIndex } = L.v.range) => { for (let i = startIndex; i <= endIndex; i++) for (const x of filaHecha(L, i).el.querySelectorAll("img")) if (FOTOS.enCurso.has(x)) return true; return false; };
function fotosDeLista(L) {
  const r = L.v.range; if (!r || !L.caja.isConnected || document.hidden || $("#ficha").open || performance.now() < FOTOS.pausa) return;
  for (let i = r.startIndex; i <= r.endIndex; i++) if (!llegaTarde(L, i)) pedirFotosDe(filaHecha(L, i), true);
  if (ABIERTA && !document.documentElement.classList.contains("abriendo")) L.tic ||= alVagar(plazo => { L.tic = 0; adelantarFotos(L, plazo); });
}
// Las de alrededor, con el móvil libre: hacia donde se va hasta donde diga `porDelante` y, detrás, media distancia de las quietas. Parada y con alguna a la vista sin llegar, ninguna más
function adelantarFotos(L, plazo) {
  const r = L.v.range; if (!r || !L.caja.isConnected || $("#ficha").open || performance.now() < FOTOS.pausa || L.quieta && seEsperan(L)) return;
  const sube = haciaArriba(L), lejos = filasEn(L, redLenta() ? innerHeight : porDelante()), cerca = Math.min(lejos, filasEn(L, MARGEN_LISTA / 2));
  for (let k = 1; k <= lejos; k++) for (const i of [sube ? r.startIndex - k : r.endIndex + k, ...(k <= cerca ? [sube ? r.endIndex + k : r.startIndex - k] : [])]) {
    const f = L.filas[i]; if (!f?.ds || llegaTarde(L, i)) continue; const h = L.hechas.get(f.k); if (h && !h.fotos.length) continue;
    if (enMarcha() >= A_LA_VEZ_LISTA) return;      // al terminar una se vuelve a mirar (enCurso)
    if (!h && plazo?.timeRemaining?.() < 4 && !plazo.didTimeout) { L.tic ||= alVagar(p => { L.tic = 0; adelantarFotos(L, p); }); return; }
    pedirFotosDe(filaHecha(L, i), false);
  }
}
// Las que se están bajando y no se ven dejan la conexión a las que sí, y se vuelven a pedir después: en marcha, solo las que ya se han pasado; al pararse, todas; al tocar algo (`todas`), también las que se ven
function cortarLejos(L, cuales = "") {
  const r = L.v.range; if (!r || cuales !== "todas" && !seEsperan(L) && !L.pidiendo.size) return; const sube = haciaArriba(L);
  for (const x of [...FOTOS.enCurso]) {
    const i = x.de && L.donde.get(x.de.k); if (i == null || cuales !== "todas" && i >= r.startIndex && i <= r.endIndex || cuales === "pasadas" && (sube ? i < r.startIndex : i > r.endIndex)) continue;
    x.removeAttribute("srcset"); x.removeAttribute("src"); L.hechas.get(x.de.k)?.fotos.push(x); x.acabar(true);
  }
}
addEventListener("resize", () => { const L = laLista(); if (L) mirarLista(L); });
// Al volver la conexión: los años que no llegaron y las filas a las que les faltó alguna foto, otra vez
addEventListener("online", () => {
  const L = laLista(); if (!L) return; L.fallo = false;
  for (const [k, h] of L.hechas) if (h.el.querySelectorAll("img").length < (L.filas[L.donde.get(k)]?.ds || []).filter(d => d.portada).length) L.hechas.delete(k);
  mirarLista(L);
});
// Al cerrar un disco la lista sigue como estaba; si dentro se pasó a otros con las flechas, la fila del último ya está puesta cuando se la busca (alCerrarFicha)
$("#ficha").addEventListener("close", () => { const L = laLista(); if (L) { irADisco(L, FICHA_ABIERTA); fotosDeLista(L); } });
