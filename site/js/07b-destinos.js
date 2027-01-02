"use strict";
// Adónde lleva cada cosa que se toca, en cualquier pantalla, y cómo se deja preparada antes de tocarla (mensaje 693).
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// UNA tabla: qué se toca → { disco } o { cambia }, lo que cambia en `estado` al ir allí. Las mismas funciones (IR) las usa quien navega (irArtista, irSello…), así que lo que se prepara es lo que se abre.
// Un enlace nuevo que no esté aquí lo descubre tests/e2e/pantallas/precarga.spec.cjs
const DESTINOS = [
  ["#fAnterior, #fSiguiente", e => ({ disco: NAV_FICHA[NAV_FICHA.indexOf(FICHA_ABIERTA) + (e.id === "fSiguiente" ? 1 : -1)] })],
  ["[data-ir-artista]", e => IR.artista(e.dataset.irArtista)], ["#sugerencias [data-artista]", e => IR.artista(e.dataset.artista)],
  ["#fichaArtista, [data-migas-artista]", () => IR.artista(POR_ID[FICHA_ABIERTA]?.artista)],
  ["[data-ir-sello]", e => IR.sello(e.dataset.irSello)], ["#sugerencias [data-sello]", e => IR.sello(e.dataset.sello)], ["#fichaSello", () => IR.sello(POR_ID[FICHA_ABIERTA]?.sello)],
  ["[data-sub-pagina]", e => IR.sub(e.dataset.subPagina)], ["[data-filtro-sub]", e => IR.sub(e.dataset.filtroSub)], [".genero[data-sub]", e => IR.sub(e.dataset.sub)],
  ["[data-ir-lista]", e => IR.lista(e.dataset.irLista, e.dataset.anio)],
  [".ver-todo[data-ver]", e => JSON.parse(e.dataset.ver)], ["button[data-semana]", e => ({ desde: e.dataset.semana, hasta: e.dataset.hasta })],
  ["#familias [data-f]", e => IR.familia(e.dataset.f)], ["[data-rapido]", e => IR.rapido(e.dataset.rapido)], ["button[data-desde]", e => IR.fechas(e.dataset.desde, e.dataset.hasta)],
  ["[data-lista-clase]", e => ({ listaClase: e.dataset.listaClase })], [".periodos [data-periodo]", e => IR.periodo(e.dataset.periodo)], ["[data-puesto-anio]", e => () => ponerSeccion("mejor", { anio: e.dataset.puestoAnio })],
  ["[data-indice]", e => ({ generos: e.dataset.indice })], [".cal-dia[data-dia]", e => ({ diaCal: e.dataset.dia })], ["[data-vista-prox]", e => ({ vistaProx: e.dataset.vistaProx === "esperados" ? "esperados" : "" })],
  ["#calAnt, #calSig", e => ({ mesCal: e.dataset.mes })], ["[data-buscar]", e => ({ ...sinFiltros(), q: e.dataset.buscar, orden: "fecha" })],
  ["[data-destino]", e => () => ponerSeccion(e.dataset.destino)],
  [".tarjeta[data-id], .abre-ficha[data-id], #sugerencias [data-id]", e => ({ disco: e.dataset.id })], ["[data-abrir]", e => ({ disco: e.dataset.abrir })],
];
const QUE_SE_TOCA = DESTINOS.map(([s]) => s).join(",");
function destinoDe(donde) {
  const e = donde?.closest?.(QUE_SE_TOCA); if (!e || e.disabled) return null;
  const x = DESTINOS.find(([s]) => e.matches(s))[1](e); if ("disco" in x) return x.disco ? x : null;
  return { cambia: typeof x === "function" ? x : () => Object.assign(estado, x) };
}
// `f` como si ya se estuviera allí. Todo en el acto: al volver, `estado` es el de la pantalla que se ve
function comoSi({ cambia }, f) {
  const antes = { ...estado, subs: new Set(estado.subs) };
  try { estado.tandas = 1; cambia(); return f(); } finally { for (const k in estado) if (!(k in antes)) delete estado[k]; Object.assign(estado, antes); }
}
// Lo siguiente que hay que bajar para pintar la pantalla (una promesa), o null si ya está todo
function loQueFalta() {
  if (estado.artista) return artistaDe(estado.artista) === undefined ? datosArtista(estado.artista) : null;
  if (enListas()) return faltanListas();
  if (estado.generos === "sellos") return NOMBRES && SELLOS.fotos ? null : Promise.all([cargarNombres(), cargarFotosSellos()]);
  if (!necesitaCompleto()) return null;
  if (!perezosaPosible()) return Promise.all([sobraInicio() ? null : cargarInicio(), cargarNecesario()]);
  return pasoPerezosa(0);
}
// ¿se puede preparar sin que nadie lo haya tocado? Lo que ya está bajado (solo faltan sus fotos) y lo que pesa unos pocos KB. Un género grande o un mes entero, solo al acercar el dedo
function esLigero() {
  if (estado.artista || estado.generos || enListas() || !necesitaCompleto()) return true;
  if (INICIO_PENDIENTE && !sobraInicio()) return false;
  if (bastaTop() || (estado.sello && bastaBuscar()) || (perezosaPosible() && listaParcialValida())) return true;
  // los discos que se bajarían de verdad. Se contaban solo los de este año: el 1 de enero todos los géneros parecían pequeños y se bajaban sus años enteros (217 KB en indie rock)
  const k = clavesGenero(); if (k.length !== 1 || !soloGeneros()) return false;
  const anios = perezosaPosible() && !RECIENTE_FALLA && !tengo(urlGenero(k[0], "reciente")) ? [] : aniosNecesarios().filter(a => !anioListo(a));
  return anios.reduce((n, a) => n + (DATOS.cuentas[k[0]]?.[a] || 0), 0) <= DISCOS_LIGEROS;
}
const DISCOS_LIGEROS = 300;      // unos 15 KB
// El HTML de lo primero que se verá, hecho con las mismas piezas que la pantalla: de ahí salen sus fotos, con el mismo tamaño que se va a enseñar
function loPrimero(n) {
  if (estado.generos === "sellos") return NOMBRES ? NOMBRES.s.slice(0, n).map(x => caraSello(x.nombre)).join("") : "";
  if (estado.generos) return Object.values(DATOS.familias)[0].grupos.flatMap(g => g.subs).slice(0, n).map(x => caraGenero(x.id)).join("");
  if (enListas() && !estado.lista) return (listaDe(estado.anio)?.l || []).slice(0, n / 2).map(caraLista).join("") + primerasDeMejor().map(([d, x]) => portadaHTML(d, false, x)).join("");
  if (enListas()) { const l = listaDe(`${estado.anio}-${estado.lista}`); if (!l) return ""; const { ds, caras } = discosDeLista(l, /^suma(-|$)/.test(estado.lista)); return mosaico(caras, TAMANOS_MOSAICO) + ds.slice(0, n).map(d => tarjeta(d)).join(""); }
  if (estado.orden === "mejor") return primerasDeMejor().map(([d, x]) => portadaHTML(d, false, x)).join("");
  const lista = losQuePasan();
  if (estado.artista) { return fotosArtista(quienEs(estado.artista, artistaDe(estado.artista)), estado.artista, [...lista, ...artistaDe(estado.artista)?.d || []].map(d => { if (POR_ID[d.id]) return POR_ID[d.id]; const c = { ...d }; normalizar([c]); return c; }).sort((a, b) => b.fecha.localeCompare(a.fecha))); }
  if (estado.orden === "calendario") {
    if (estado.vistaProx === "esperados") return ordenFama(lista.filter(d => d.fecha > HOY)).slice(0, n).map((d, i) => i ? tarjeta(d) : heroe(d)).join("");
    if (estado.diaCal) return lista.filter(d => d.fecha === estado.diaCal && d.fecha_exacta !== false).slice(0, n).map(d => tarjeta(d)).join("");
    const mes = estado.mesCal || HOY.slice(0, 7), dias = new Map(); for (const d of lista) if (d.fecha.startsWith(mes) && d.fecha_exacta !== false) { if (!dias.has(d.fecha)) dias.set(d.fecha, []); dias.get(d.fecha).push(d); }
    return [...dias.values()].map(caraDia).join("") + masEsperados(lista).slice(0, n).map(d => tarjeta(d)).join("");
  }
  if (VISTA === "tabla") return tablaDiscos(lista, estado.tabla || { campo: "fecha", dir: "desc" }).orden.slice(0, 3 * n).map(d => portadaHTML(d, false, "48px")).join("");
  if (enPortada()) { const s = lista.filter(d => d.fecha <= HOY), k = s.reduce((x, d) => d.fecha > x ? d.fecha : x, ""); return k ? rejillaFama(ordenFama(s.filter(d => d.fecha >= lunes(k))), MIN_ESTA_SEMANA, true) : ""; }
  return cabeceraActual() + ordenDeLista()(lista).slice(0, n).map(d => tarjeta(d)).join("");
}
const PESTANAS_DE_IR = "[data-destino], [data-periodo], [data-indice], [data-vista-prox], #familias [data-f]";
const PREPARADOS = new Set();      // lo que ya se ha preparado no se vuelve a mirar
async function preparar(donde, visto = false) {
  const a = destinoDe(donde); if (!a || !DATOS || !navigator.onLine) return;
  const k = a.disco ? "disco " + a.disco : VISTA + comoSi(a, urlEstado); if (PREPARADOS.has(k) || (visto && !a.disco && !comoSi(a, esLigero))) return;
  PREPARADOS.add(k); if (a.disco) return adelantarFicha(a.disco, visto);
  for (let i = 0, p; i < 6 && (p = comoSi(a, loQueFalta)); i++) await p;
  await new Promise(alVagar);
  const n = EN_MOVIL.matches ? 6 : 12, l = fotosDe(comoSi(a, () => loPrimero(n)), n / 2);
  // quieta, solo lo que se vería al abrir (ocho, y las de menos de 120 px cuentan la cuarta parte): con 48 por página, la de sellos bajaba 8 MB de fotos sin tocar nada (27-dic)
  // Las pestañas del menú y las de arriba son pocas y es lo que más se toca: todo lo que se verá (el calendario de Próximos son 30 miniaturas y sus dos primeros discos)
  let caben = !visto ? 8 * n : donde.closest(PESTANAS_DE_IR) ? 12 : FOTOS.movida ? 1 : 8;      // quien ya va bajando, las fotos de «Ver todo» al apoyar el dedo: por cada semana que pasaba se bajaban ocho que casi nadie ve
  l.splice(l.findIndex(f => (caben -= parseInt(f.sizes) < 120 && f.sizes.endsWith("px") ? .25 : 1) < 0) >>> 0);
  // la foto de un artista o de una discográfica es grande: a la cola de dos en dos. De ocho en ocho, las de la lista esperaban detrás al bajar
  if (visto && l.length && comoSi(a, () => estado.artista || estado.sello)) { FOTOS.grandes.push({ ...l.shift(), k }); pedirGrandes(); }
  if (visto) { FOTOS.previas.push(...l.map(f => ({ ...f, k }))); revisarFotos(); } else l.forEach(prepararFoto);
}
// Al apoyar el dedo, al pasar el ratón o al llegar con el teclado. Lo que pesa espera un momento: quien apoya el dedo para bajar no lo pide (el navegador avisa con `pointercancel`)
let esperaToque = 0;
const alAcercarse = e => { const a = DATOS && destinoDe(e.target); clearTimeout(esperaToque); if (!a) return;
  if (e.type === "pointerdown" && e.pointerType !== "mouse" && (a.disco || comoSi(a, esLigero))) preparar(e.target); else esperaToque = setTimeout(() => preparar(e.target), 60); };
for (const ev of ["pointerdown", "mouseover", "focusin"]) document.addEventListener(ev, alAcercarse, { passive: true });
document.addEventListener("pointercancel", () => clearTimeout(esperaToque), { passive: true });
// Con la pantalla quieta, lo que se ve: el detalle de los discos, los datos y la foto de los artistas, las primeras fotos de cada pestaña… sin quitar sitio a las fotos de la pantalla.
// Con mala conexión o ahorro de datos, nada: solo al tocar
// Los nombres de artistas y sellos, sin tildes ni signos, para encontrar los discos de uno: una vez por disco y con el móvil libre. Se hacía al tocar un artista, con los 7.000 discos, antes de enseñar nada
let CON_NOMBRES = 0;
function adelantarNombres(plazo) {
  const l = DATOS.discos; if (CON_NOMBRES > l.length) CON_NOMBRES = 0;
  do { for (const fin = Math.min(l.length, CON_NOMBRES + 50); CON_NOMBRES < fin; CON_NOMBRES++) { const d = l[CON_NOMBRES]; normArtista(d); if (d.sello) claveSello(d.sello); } } while (CON_NOMBRES < l.length && plazo?.timeRemaining?.() > 8);
  if (CON_NOMBRES < l.length) alVagar(adelantarNombres);
}
const A_LA_VISTA = 24;      // como mucho en cada parada
const NITIDAS_A_LA_VISTA = 6;      // la de 1.200 px, solo con la pantalla quieta de verdad: viene de un servidor de fuera y tarda de 2 a 4 segundos
let QUIETA = 0, VUELTA = 0;
const alQuedarQuieta = () => { VUELTA++; for (const f of [...FOTOS.previas, ...FOTOS.grandes]) PREPARADOS.delete(f.k); FOTOS.previas = []; FOTOS.grandes = [];      // se ha movido o ha cambiado de pantalla: lo que no dio tiempo ya no va delante
  LISTO_LO_VISTO = false; clearTimeout(QUIETA); QUIETA = setTimeout(prepararLoVisto, 200); };
async function prepararLoVisto() {
  if (!DATOS || document.hidden || !conexionRapida() || redLenta()) return;
  // los datos de los discos que se ven (4 KB cada uno), sin esperar a las fotos: quien para y toca encontraba la ficha a medias, 427 letras y el resto 260 ms después (mensaje 719)
  if (!$("#ficha").open) for (const e of aLaVista(".tarjeta[data-id], .abre-ficha[data-id]")) { const d = POR_ID[e.dataset.id]; if (d && !d._detalle) cargarDetalle(d).catch(() => {}); }
  // lo demás (pestañas, géneros, sellos…) hace falta calcularlo: solo con la pantalla quieta de verdad. En cada pausa del dedo paraba la página de 70 a 240 ms y debajo no daba tiempo a dibujar (N9.705)
  const v = VUELTA; await fotosVistas(false); if (v !== VUELTA) return;
  // en cuanto están las de la lista, las de sus fichas: quien bajaba y tocaba nada más parar encontraba la foto sin bajar (mensajes 728 y 729)
  const discos = $("#ficha").open ? [] : aLaVista(".tarjeta[data-id], .abre-ficha[data-id]").slice(0, A_LA_VISTA); for (const e of discos) preparar(e, true).catch(() => {});
  await new Promise(r => setTimeout(r, FOTOS.movida ? 1000 : 0)); await new Promise(alVagar); if (v !== VUELTA) return;
  // primero lo que se ve y luego lo que asoma en la media pantalla siguiente: de cuatro en cuatro al abrir y, si se está bajando, de una en una
  const l = []; for (const e of aLaVista(QUE_SE_TOCA, $("#ficha").open ? $("#ficha") : document.body, innerHeight / 2)) l.push([e.getBoundingClientRect().top > innerHeight ? 1 : 0, e]);
  l.sort((a, b) => a[0] - b[0]); const tope = PREPARADOS.size + A_LA_VISTA;
  while (l.length && PREPARADOS.size < tope) { await Promise.all(l.splice(0, FOTOS.movida ? 1 : 4).map(([, e]) => preparar(e, true).catch(() => {}))); await new Promise(alVagar); if (v !== VUELTA) return; }
  for (const e of discos.slice(0, NITIDAS_A_LA_VISTA)) { const d = POR_ID[e.dataset.id], u = d?._detalle && innerWidth * (devicePixelRatio || 1) > 800 && EN_MOVIL.matches && urlNitida(d, urlGrande(d.portada_grande)); if (u && !FOTOS.listas.has(u)) FOTOS.grandes.push({ src: u, k: "nitida " + d.id }); }
  pedirGrandes(); LISTO_LO_VISTO = true; revisarFotos(); seguirLista(); alVagar(adelantarNombres);
}
addEventListener("scroll", alQuedarQuieta, { passive: true, capture: true });
for (const caja of ["#contenido", "#ficha", "#sugerencias"]) new MutationObserver(alQuedarQuieta).observe($(caja), { childList: true });
