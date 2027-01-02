"use strict";
// Arranque y base: estado, almacenamiento local y copia de Mi música, secciones, idiomas y utilidades.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// Web estática: lee data/discos.json (generado por scraper/web.py) y lo pinta.
// Todo lo que depende de géneros sale de los datos (taxonomía incluida).

const $ = (s, el = document) => el.querySelector(s);
// Lo que se pinta de una vez (Lighthouse: menos elementos = el móvil responde antes). El resto, con "ver más".
// U6: en la portada, una semana anterior de entrada; las siguientes se pintan solas al acercarse al final
const DISCOS_POR_TANDA = 30, FILAS_POR_TANDA = 100;
const discosPorTanda = () => VISTA === "tabla" && estado.orden !== "mejor" ? FILAS_POR_TANDA : DISCOS_POR_TANDA;      // mensaje 672: la tabla pinta de 100 en 100 y la cuenta de lo que faltaba iba de 30 en 30: se paraba en «Ver más» y ponía los que aún no han salido en medio
let observadorMas = null;
let ALTAS = 0;            // N9.470 (D1): de las portadas eager de la pantalla solo las 2 primeras llevan fetchpriority="high" (la del LCP y su vecina); el resto, eager sin prioridad
let PRIORITARIAS = 0;     // las primeras portadas de la pantalla se piden ya, sin esperar (mejor LCP)
const SERVICIOS = { deezer: "Deezer", spotify: "Spotify", apple: "Apple Music", bandcamp: "Bandcamp", tidal: "Tidal",
  qobuz: "Qobuz", youtube: "YouTube", musicbrainz: "MusicBrainz", discogs: "Discogs", allmusic: "AllMusic" };
const SIN_SUB = "_sin";

let DATOS = null, ALIAS_SUB = {}, SUB = {}, HOY = "", POR_ID = {}, FAMA_CORTES = [];
const estado = { familia: "todas", subs: new Set(), desde: "", hasta: "", sello: "", q: "",
  orden: "fecha", destacados: false, milista: false, tandas: 1, anio: "", notaMin: 0, conResenas: false, misArtistas: false, artista: "", unoPorArtista: false, pais: "", medio: "" };

// ------------------------------------------------------------ almacenamiento local (sin cuentas)
// N9.102-4.3 (W3): vistas que se conservan al cambiar de sección o de artista (ver «ponerHTML»); «ver» sube cada vez que cambia algo que ellas pintan (lo guardado, los datos)
const VISTAS = { ver: 0, nuevos: [], actual: null, pendiente: null, espera: false, parcial: false, guardadas: new Map(), MAX: 6 };
const local = {
  get(k, d) { try { const v = localStorage.getItem("nd:" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { VISTAS.ver++; try { localStorage.setItem("nd:" + k, JSON.stringify(v)); } catch (e) { /* modo privado */ } },
};
let MI_LISTA = local.get("milista", {});      // id → copia mínima (por si el disco sale de la ventana)
// E5: los artistas de los discos de Mi lista (se rehace al cambiar la lista)
let MIS_ARTISTAS = null;
// (también los que sigues, G4)
const misArtistas = () => MIS_ARTISTAS ??= new Set([...Object.values(MI_LISTA).map(x => norm(x.a)), ...Object.keys(local.get("siguiendo", {}))]);
// N4.26: copia de seguridad de Mi música (lo que vive solo en este navegador): se guarda en un archivo y se recupera desde él
const CLAVES_COPIA = ["milista", "siguiendo", "sellos", "servicio", "idioma", "vista", "tema", "estilo"];
function copiaGuardar() {
  const datos = {};
  for (const k of CLAVES_COPIA) { const v = local.get(k, null); if (v !== null) datos[k] = v; }
  const blob = new Blob([JSON.stringify({ app: "novedades-discos", version: 1, fecha: new Date().toISOString(), datos }, null, 1)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = `mi-musica-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  $("#copiaEstado").textContent = t("copia.guardada", { discos: Object.keys(datos.milista || {}).length, artistas: Object.keys(datos.siguiendo || {}).length });
}
function copiaAplicar(texto) {
  let o; try { o = JSON.parse(texto); } catch (e) { o = null; }
  if (!o || o.app !== "novedades-discos" || !o.datos || typeof o.datos !== "object") { $("#copiaEstado").textContent = t("copia.invalida"); return false; }
  for (const k of CLAVES_COPIA) if (k in o.datos) local.set(k, o.datos[k]);
  $("#copiaEstado").textContent = t("copia.recuperada", { discos: Object.keys(o.datos.milista || {}).length, artistas: Object.keys(o.datos.siguiendo || {}).length });
  return true;
}
function iniciarCopia() {
  $("#copiaGuardar").onclick = copiaGuardar;
  $("#copiaRecuperar").onclick = () => $("#copiaArchivo").click();
  $("#copiaArchivo").onchange = async e => {
    const f = e.target.files[0]; e.target.value = "";
    if (f && copiaAplicar(await f.text())) setTimeout(() => location.reload(), 900);
  };
}

// G4: artistas que se siguen (en este navegador): nombre normalizado → nombre
let SIGUIENDO = local.get("siguiendo", {});
const sigue = a => !!SIGUIENDO[norm(a)];
function alternarSeguir(a) {
  if (sigue(a)) delete SIGUIENDO[norm(a)]; else SIGUIENDO[norm(a)] = a;
  local.set("siguiendo", SIGUIENDO); MIS_ARTISTAS = null;
}
const botonSeguir = (a, id = "") => `<button class="b-seguir"${id ? ` id="${id}"` : ""} data-seguir="${esc(a)}" aria-pressed="${sigue(a)}">${t(sigue(a) ? "artista.siguiendo" : "artista.seguir")}</button>`;
// N9.617: los sellos que se siguen. Un sello se reconoce por su nombre sin signos ni finales («Records», «Ltd.»), la misma cuenta que `clave_sello` de
// scraper/web/sellos.py (vectores en tests/vectores_web.json): si mañana se enseña «Nuclear Blast Records», quien sigue a «Nuclear Blast» no lo pierde
let SELLOS_SEGUIDOS = local.get("sellos", {});
const CLAVES_SELLO = new Map();
function claveSello(nombre, finales = DATOS?.sellos_finales || []) {
  let k = CLAVES_SELLO.get(nombre); if (k !== undefined) return k;
  const entera = norm(nombre); k = (entera.match(/[\p{L}\p{N}]+/gu) || []).join(" ");
  for (let f; (f = finales.find(x => k.endsWith(" " + x)));) k = k.slice(0, -f.length - 1);
  k = k.replaceAll(" ", "") || entera; if (DATOS) CLAVES_SELLO.set(nombre, k); return k;
}
const sigueSello = s => !!s && !!SELLOS_SEGUIDOS[claveSello(s)];
function alternarSello(s) {
  const k = claveSello(s); if (SELLOS_SEGUIDOS[k]) delete SELLOS_SEGUIDOS[k]; else SELLOS_SEGUIDOS[k] = s;
  local.set("sellos", SELLOS_SEGUIDOS);
}
const botonSello = s => `<button class="b-seguir" data-seguir-sello="${esc(s)}" aria-pressed="${sigueSello(s)}">${t(sigueSello(s) ? "artista.siguiendo" : "artista.seguir")}</button>`;
const sigoAlgo = () => misArtistas().size > 0 || Object.keys(SELLOS_SEGUIDOS).length > 0;
const esMio = d => misArtistas().has(normArtista(d)) || sigueSello(d.sello);
// N9.484: todos los filtros a cero, en un solo sitio. Antes cada botón borraba su propia lista a mano y a cada uno se le olvidaba alguno (Géneros, país, medio…)
const sinFiltros = () => ({ familia: "todas", subs: new Set(), sello: "", q: "", destacados: false, notaMin: 0, conResenas: false, misArtistas: false, pais: "", medio: "", desde: "", hasta: "",
  generos: false, artista: "", lista: "", listaClase: "", tandas: 1 });
const recientes = () => restarMeses(HOY, 5);      // N9.685 (mensaje 675): sin límite de fechas por defecto; los últimos 5 meses son un rango más
// Novedades sin nada elegido: la portada, por semanas
const enPortada = () => seccionActual() === "novedades" && !estado.artista && estado.orden === "fecha" && !hayBusqueda();
// D1: la página del artista (todos sus discos, sin límite de fechas)
// Las partes de un disco o de un artista (N9.598; N9.639, mensaje 545): pestañas que llevan a cada una (hasta el mensaje 696 se quedaban fijas arriba, encima del texto). No esconden nada: todo sigue
// en la misma página, que se lee de seguido y donde «buscar en la página» lo encuentra
function ponerSaltos(raiz, partes) {
  const nav = $(".saltos", raiz); if (!nav) return;
  const barra = raiz.id === "ficha" ? $(".f-barra", raiz) : EN_MOVIL.matches ? $("#paginaBarra") : $(".cab");
  const medir = () => raiz.style.setProperty("--tope", `${barra?.offsetHeight || 0}px`);      // al tocar y no antes: la ficha se escribe entera sin abrir y ahí todo mide 0
  const hay = partes.filter(([sel]) => $(sel, raiz)?.textContent.trim());      // se busca cada vez: «Parecidos» se vuelve a escribir cuando llega el año entero, y la pestaña se quedaba apuntando a lo de antes
  nav.replaceChildren(...hay.map(([sel, texto]) => { const b = document.createElement("button"); b.textContent = texto;
    b.onclick = () => { const x = $(sel, raiz); if (!x) return; medir(); x.scrollIntoView({ block: "start" }); x.tabIndex = -1; x.focus({ preventScroll: true }); }; return b; }));
  nav.marcar = () => {      // la última que ha pasado del tercio de arriba de la pantalla
    let mejor = -1, alto = -Infinity; hay.forEach(([sel], k) => { const y = $(sel, raiz)?.getBoundingClientRect().top ?? Infinity; if (y < innerHeight * .34 && y > alto) { alto = y; mejor = k; } });
    [...nav.children].forEach((b, k) => { const si = k === mejor; if (si === b.hasAttribute("aria-current")) return;
      if (si) { b.setAttribute("aria-current", "true"); nav.scrollTo({ left: b.offsetLeft - nav.clientWidth / 2 + b.offsetWidth / 2 }); } else { b.removeAttribute("aria-current"); if (mejor < 0) nav.scrollTo({ left: 0 }); } }); };      // de vuelta arriba del todo, otra vez desde la primera
  requestAnimationFrame(() => nav.isConnected && nav.marcar()); PESTANAS.add(nav);      // con el dibujo siguiente: al momento, la página se colocaba entera dos veces antes de enseñar nada (N9.705)
}
const PESTANAS = new Set();      // las que hay puestas (disco y artista): buscarlas por la página en cada fotograma frenaba la bajada de una lista larga
{ let tic = 0; addEventListener("scroll", () => { if (PESTANAS.size) tic ||= requestAnimationFrame(() => { tic = 0; for (const n of PESTANAS) if (n.isConnected) n.marcar(); else PESTANAS.delete(n); }); }, { passive: true, capture: true }); }
let FOCO_NOMBRE = false;
// N9.471 (D7): los títulos, artistas y citas están en inglés; en la web en español se marcan para que el lector de pantalla los pronuncie bien
const LE = () => LANG === "en" ? "" : ' lang="en"';
// N9.471 (D4): al cambiar de sección con los botones de la barra, el foco va al primer encabezado de la pantalla nueva (o al contenido)
let FOCO_SECCION = false;
function focoEncabezado() {
  FOCO_SECCION = false;
  const m = $("#contenido"), h = $("h1, h2", m) || m;
  if (!h.hasAttribute("tabindex")) h.setAttribute("tabindex", "-1");
  h.focus({ preventScroll: true });
}
// ------------------------------------------------------------ navegación (N9.636, mensajes 545 y 546; docs/web.md)
// Una pantalla es el `estado` (qué se ve) y su sitio (por dónde iba). Todo cambio pasa por aquí: `nuevoPaso()`, se cambia `estado` y `mostrar()`.
//  - Hacia dentro (lista → disco → otro disco → artista…): cada nivel es un paso del historial con su número (`history.state.paso`) y su sitio. «←» y la flecha del móvil
//    deshacen uno y dejan la pantalla donde estaba. Antes el sitio iba con el tipo de pantalla, no con el paso: unas pantallas se lo pisaban a otras.
//  - Hacia los lados (el menú): cada sección guarda su lista, con sus filtros y su sitio, y no pasa filtros a las demás. Tocar la sección en la que ya se está vuelve a
//    su lista y, si ya se está en ella, sube arriba; no deja pasos repetidos.
// El cambio lleva la transición del navegador (conTransicion), y lo que hay debajo atiende las pulsaciones desde el principio: sin eso, el menú «no funcionaba» al tocarlo seguido.
history.scrollRestoration = "manual";
const NAV = { paso: history.state?.paso || 0, sec: history.state?.sec || "", ultimo: history.state?.paso || 0, sitios: {}, listas: {}, nuevo: false, busca: false, sitio: null, bajo: null, volviendo: 0, idas: 0 };      // `idas`: veces que la persona ha ido a otro sitio (el aviso de que se cerró un disco no cuenta)
try { const g = JSON.parse(sessionStorage.getItem("nd:nav")); if (g) Object.assign(NAV, { sitios: g.sitios, listas: g.listas, ultimo: Math.max(NAV.ultimo, g.ultimo) }); } catch (e) { /* modo privado: no recuerda al recargar */ }
NAV.paso ||= ++NAV.ultimo;      // se numeran desde el 1
const guardarNav = () => { apuntarSitio(); try { sessionStorage.setItem("nd:nav", JSON.stringify({ sitios: NAV.sitios, listas: NAV.listas, ultimo: NAV.ultimo })); } catch (e) { /* modo privado */ } };
let PASOS = history.state?.app || 0;      // pasos propios por detrás: si no hay ninguno, «←» lleva a la sección en lugar de salir de la web
const estadoPaso = extra => ({ app: PASOS, paso: NAV.paso, sec: NAV.sec, ...extra });

// Por dónde va la pantalla: su altura y el disco que asoma, por si al volver algo de encima mide distinto
function sitioActual() {
  if (NAV.sitio) return NAV.sitio;      // aún se está colocando
  if ($("#ficha").open) return { ...NAV.bajo, ficha: Math.round($("#ficha").scrollTop), lista: vecinosFicha() };
  const s = { y: Math.round(scrollY), tandas: estado.tandas }; if (!s.y) return s;
  // (por su sitio, no preguntando qué hay en un punto: durante una transición el navegador no lo contesta)
  for (const c of aLaVista("[data-id]")) { const r = c.getBoundingClientRect();
    if (r.bottom > 70 && r.top < innerHeight - 80) { const de = c.closest(".trozo")?.dataset.de, sem = c.closest("[data-semana]"); return { ...s, ...(sem ? { semana: sem.dataset.semana, topSemana: Math.round(sem.getBoundingClientRect().top) } : {}), ...(de ? { tandas: Math.ceil((+de + 60) / discosPorTanda()) } : {}), id: c.dataset.id, top: Math.round(c.getBoundingClientRect().top) }; }
  }
  return s;
}
function apuntarSitio() {
  if (NAV.nuevo || !DATOS) return;      // ya se apuntó al salir, o aún no hay nada que apuntar
  const s = NAV.sitios[NAV.paso] = sitioActual(); delete NAV.sitios[NAV.paso - 100];
  if (!paginaActual()) NAV.listas[seccionActual()] = { url: urlEstado(), sitio: { ...s, ficha: 0, lista: undefined } };
}
// Coloca la pantalla recién pintada. Si le faltan datos se queda pendiente y se coloca al llegar, salvo que la persona ya la haya movido
function ponerSitio() {
  const s = NAV.sitio; if (!s) return;
  medirCab(); moverCab(s.y >= CAB.alto ? CAB.alto : 0);      // ya en su sitio, sin deslizarse (mensaje 597)
  if (!s.y) { NAV.sitio = null; scrollTo(0, 0); return; }
  if (Math.abs(scrollY - s.y) > 1) scrollTo(0, s.y);
  if (s.id) escribirDisco(s.id);
  const cs = s.id ? [...document.querySelectorAll(`#contenido [data-id="${CSS.escape(s.id)}"]`)].map(c => c.getBoundingClientRect().top - s.top) : [];
  const sem = !cs.length && s.semana && $(`#contenido [data-semana="${s.semana}"]`);      // su semana aún no ha llegado: se coloca por ella y otra vez al llegar
  const dif = sem ? sem.getBoundingClientRect().top - s.topSemana : cs.sort((a, b) => Math.abs(a) - Math.abs(b))[0] || 0; if (Math.abs(dif) > 1) scrollBy(0, dif);
  if (cs.length || (VISTAS.actual?.ok && !sem?.matches(".semana-falta"))) NAV.sitio = null; rellenar();
}
for (const ev of ["wheel", "touchmove", "keydown"]) addEventListener(ev, () => { if (DATOS) NAV.sitio = null; }, { passive: true, capture: true });
// La única puerta para cambiar de pantalla: arriba del todo si es nueva, en su sitio si se vuelve
function mostrar(sitio) {
  const cambia = () => { NAV.sitio = sitio?.y ? sitio : { y: 0 }; estado.tandas = sitio?.tandas || 1; actualizar(); };
  if (NAV.nuevo && !NAV.busca && document.activeElement !== $("#q")) conTransicion(cambia); else cambia();      // (no mientras se escribe ni en los mandos del panel)
}
// De una pantalla a otra, con la transición del propio navegador (View Transitions): sin ella era un corte seco (mensaje 728). El cambio se hace entre dos fotogramas y no espera a nada;
// si llega otro, el primero se acaba en el acto. Donde no la hay, o con «menos movimiento», el cambio y nada más. `foto`: la portada que está en las dos pantallas pasa de un sitio al otro
const MENOS_MOVIMIENTO = matchMedia("(prefers-reduced-motion: reduce)");
let CAMBIO = null;
function conTransicion(cambia, foto = () => null, atras = false) {
  if (CAMBIO?.dentro) return cambia();      // un cambio dentro de otro (ir a un artista cierra el disco) es uno solo
  acabarCambio();
  if (!document.startViewTransition || MENOS_MOVIMIENTO.matches || document.hidden || document.documentElement.classList.contains("recarga")) return cambia();
  const nombres = []; const nombrar = () => { const f = foto(); if (f) { f.style.viewTransitionName = "portada"; nombres.push(f); } }, quitar = () => { for (const f of nombres.splice(0)) f.style.viewTransitionName = ""; };
  const c = CAMBIO = { atras, hecho: false, dentro: false, hacer() { if (c.hecho) return; c.hecho = c.dentro = true; quitar(); try { cambia(); nombrar(); } finally { c.dentro = false; } } };
  nombrar(); c.t = document.startViewTransition(c.hacer);
  c.t.ready.catch(() => {}); c.t.updateCallbackDone.catch(e => reportError(e));
  c.t.finished.catch(() => {}).then(() => { quitar(); if (CAMBIO === c) CAMBIO = null; });
}
let CAMBIO_TOCADO = -1e9;      // cuándo se cortó el último a medias
function acabarCambio() { const c = CAMBIO; if (!c || c.dentro) return; CAMBIO = null; CAMBIO_TOCADO = performance.now(); c.hacer(); c.t.skipTransition(); }
// Otro «atrás» antes de haber pintado el primero: se va directamente al segundo. Acabar el primero leía ya la dirección del segundo, y la pantalla perdía su sitio
function saltarAtras() { const c = CAMBIO; if (!c?.atras || c.hecho) { acabarCambio(); return false; } CAMBIO = null; c.hecho = true; c.t.skipTransition(); return true; }
// Un toque durante la transición la acaba y llega a lo que hay debajo. Chrome se lo da a la página entera (`html`) aunque la transición no recoja toques, y se perdía
document.addEventListener("pointerdown", acabarCambio, true);
document.addEventListener("click", e => {
  const perdido = e.target === document.documentElement && e.isTrusted && (CAMBIO || performance.now() - CAMBIO_TOCADO < 1000); acabarCambio(); CAMBIO_TOCADO = -1e9;
  if (perdido) document.elementFromPoint(e.clientX, e.clientY)?.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, view: window, clientX: e.clientX, clientY: e.clientY }));
}, true);
// Dónde está la portada de un disco: en su ficha o en la lista, si se ve
function fotoEnPantalla(id) {
  const f = $("#ficha"); if (f.open) return f.dataset.id === id ? $(".f-portada:not(.sin)", f) : null;
  return [...document.querySelectorAll(`#contenido [data-id="${CSS.escape(id)}"] .portada`)].find(x => { const r = x.getBoundingClientRect(); return r.width > 40 && r.bottom > 60 && r.top < innerHeight - 60 && r.left < innerWidth && r.right > 0; }) || null;
}

// Lo que se va escribiendo en el buscador tiene su paso; al elegir una sugerencia, la página elegida ocupa ese mismo paso: «atrás» vuelve a donde se empezó a buscar,
// no a una lista de resultados que nadie abrió (N9.616)
let SUSTITUYE_PASO = false;
function nuevoPaso() { NAV.idas++; apuntarSitio(); clearTimeout(TEMP_Q); ESCRIBIENDO = false; NAV.sitio = null; NAV.nuevo = true; }      // el paso se escribe con su dirección, en escribirURL()
function escribirURL() {
  if (!paginaActual()) NAV.sec = seccionActual(); else NAV.sec ||= estado.lista ? "mejor" : estado.artista || estado.q ? "novedades" : "explorar";      // de qué sección cuelga lo que se ve
  if (VOLVIENDO_CAPA || VOLVIENDO) return;      // se está volviendo: se escribe al llegar (popstate)
  const url = urlEstado(), extra = NAV.busca ? { busca: true } : {}; NAV.busca = false;
  if (!NAV.nuevo) { history.replaceState({ ...history.state, ...estadoPaso(extra) }, "", url + location.hash); return; }
  NAV.nuevo = false;
  const igual = !location.hash && new URL(url, location.href).search === location.search;      // se ha elegido lo que ya había: no es otra pantalla
  if (SUSTITUYE_PASO || igual) { SUSTITUYE_PASO = false; history.replaceState(estadoPaso(extra), "", url); return; }
  PASOS++; NAV.paso = ++NAV.ultimo; history.pushState(estadoPaso(extra), "", url);
}
// «←»: un nivel hacia atrás, y uno solo aunque se toque dos veces seguidas
function atras() {
  if (Date.now() - NAV.volviendo < 400) return;
  NAV.volviendo = Date.now(); history.back();
}
// Una hoja abierta encima (Filtros, la leyenda, la foto ampliada) es una pantalla más: «atrás» la cierra y deja debajo lo que había (N9.616; antes se salía del listado)
let CAPA = null;
function abrirCapa(cerrar) { apuntarSitio(); CAPA = { cerrar, url: location.href }; const { ficha } = history.state || {}; NAV.paso = ++NAV.ultimo; history.pushState(estadoPaso({ ficha, capa: true }), "", location.href); }
// Se cierra con su botón: si dentro no cambió nada, su paso se deshace; si se eligió algún filtro, queda como una pantalla nueva y «atrás» vuelve a la de antes de elegirlo
function dejarCapa() {
  if (!CAPA) return;
  const { url } = CAPA; CAPA = null;
  if (!history.state?.capa) return;
  if (location.href === url) { VOLVIENDO_CAPA = true; history.back(); } else { PASOS++; history.replaceState(estadoPaso(), "", location.href); }
}
let VOLVIENDO_CAPA = false;
const pasoFiltro = () => { if (!CAPA) nuevoPaso(); };      // cada filtro u orden elegido fuera de una hoja es una pantalla: «atrás» lo deshace

// Lo que cambia en `estado` al ir a cada sitio. Lo usan quien navega (irArtista, irSello…) y quien lo prepara antes de tocarlo (07b-destinos.js)
const IR = {
  artista: artista => ({ ...sinFiltros(), milista: false, orden: "fecha", artista, discoTipo: "", discoOrden: "nuevo", discoQ: "", discografiaEntera: "" }),
  sello: sello => ({ ...sinFiltros(), milista: false, orden: "fecha", sello }),
  sub: s => ({ ...sinFiltros(), milista: false, orden: "fecha", subs: new Set([s]) }),
  lista: (lista, anio = estado.anio) => ({ ...sinFiltros(), milista: false, orden: "mejor", periodo: "listas", anio: String(anio), lista }),
  familia: familia => ({ familia, generos: false, subs: familia === "todas" ? estado.subs : new Set([...estado.subs].filter(s => s === SIN_SUB || SUB[s]?.familias?.includes(familia))) }),
  periodo: periodo => ({ ...(periodo === "listas" ? { ...sinFiltros(), familia: estado.familia } : {}), lista: "", periodo }),      // los demás filtros son de discos, no de listas
  fechas: (desde, hasta) => ({ desde, hasta, tandas: 1, orden: estado.orden === "mejor" ? "fecha" : estado.orden }),      // en «Lo mejor» manda el año, no las fechas
  rapido: r => { const [, desde, hasta] = rangosRapidos().find(x => x[0] === r); return { ...IR.fechas(desde, hasta), destacados: false }; },      // también si ya era ese: «Todas» es todo
};
// La página sale en el acto, con lo que se sepa: sus datos y su foto se piden a la vez y entran al llegar (mensaje 711: hasta el 27-dic se esperaba a que llegaran, hasta 0,45 s sin que pasara nada)
function irArtista(nombre) {
  const dlg = $("#ficha"); pedirArtista(nombre);
  conTransicion(() => {
    nuevoPaso();
    if (dlg.open) { FICHA_EN_HISTORIAL = false; dlg.close(); }      // el disco conserva su paso: «atrás» vuelve a él (N9.605)
    Object.assign(estado, IR.artista(nombre));
    FOCO_NOMBRE = true;           // N9.88 (A1): al entrar, el foco va al nombre del artista
    mostrar();
  });
}
const seccionActual = () => estado.generos ? "explorar" : estado.milista ? "mia" : estado.orden === "mejor" ? "mejor" : estado.orden === "calendario" ? "proximos" : "novedades";
const PROPIO = { novedades: {}, mejor: { orden: "mejor" }, proximos: { orden: "calendario" }, mia: { milista: true }, explorar: { generos: "1" } };
// Una sección del menú, como se dejó; con `cambios`, desde cero y con eso puesto
function irSeccion(s, cambios) {
  const dlg = $("#ficha"), enSuLista = !cambios && seccionActual() === s && !paginaActual();
  if (enSuLista && dlg.open) return cerrarFicha();
  if (enSuLista) { NAV.sitio = null; scrollTo(0, 0); return; }
  conTransicion(() => {
    nuevoPaso(); FOCO_SECCION = true;
    if (dlg.open) { FICHA_EN_HISTORIAL = false; dlg.close(); }
    const lista = ponerSeccion(s, cambios); RANGO_PREVIO = null; mostrar(lista?.sitio);
  });
}
function ponerSeccion(s, cambios) {
  const lista = !cambios && NAV.listas[s], lang = estado.lang; leerURL(lista ? lista.url : ""); estado.lang = lang;
  if (!lista) Object.assign(estado, PROPIO[s], cambios);
  if (s === "mejor" && !DATOS.mejores?.[estado.anio]) estado.anio = anioPorDefecto();
  return lista;
}
// N9.643: las listas de fin de año, dentro de «Lo mejor»: la elegida, o las de un año del que solo hay listas
const enListas = () => seccionActual() === "mejor" && !estado.artista && (estado.periodo === "listas" || DATOS.mejores?.[estado.anio]?.tipo === "listas");
// Lo que se abre como una página, con «←» y su nombre en la cabecera: un artista, un género, un sello y, en el móvil, una búsqueda (N9.613, N9.616)
function paginaActual() {
  if (estado.artista) return ["artista", estado.artista];
  if (estado.lista && enListas()) return ["lista", tituloLista()];
  if (estado.generos || estado.milista || estado.orden === "mejor" || estado.orden === "calendario") return null;
  if (estado.q) return EN_MOVIL.matches ? ["q", `«${estado.q}»`] : null;
  if (estado.familia !== "todas") return null;
  if (estado.sello) return ["sello", estado.sello];
  if (estado.subs.size === 1) { const s = [...estado.subs][0]; return ["sub:" + s, s === SIN_SUB ? t("panel.sin_subgenero") : nombreSub(s)]; }
  return null;
}
const tituloPagina = () => paginaActual()?.[1] || "";
function pintarSecciones() {
  const s = seccionActual();
  document.querySelectorAll(".secciones [data-destino]").forEach(b => { if (b.dataset.destino === NAV.sec) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });      // también en un disco o un artista: la sección de la que cuelgan
  // el artista es una página: barra con «←» y su nombre en lugar de familias, fechas y filtros aplicados (X4)
  const pagina = !!estado.artista, titulo = tituloPagina();      // N9.616: los índices y un sello también son páginas, y no tenían «←»
  $("#paginaBarra").hidden = !titulo;
  $("#abrirFiltros").hidden = !!titulo || !!estado.generos || enListas(); $("#filtrosPagina").hidden = pagina || enListas();          // en la página del artista los filtros no hacen nada
  $("#familias").hidden = !!titulo || !!estado.generos || (s === "mia" && !Object.keys(MI_LISTA).length); if (titulo) $("#rapidos").hidden = true;
  if (titulo) $("#tituloPagina").textContent = titulo;
  if (document.activeElement !== $("#q")) $(".cab").classList.remove("buscando");      // mientras se escribe, el campo sigue abierto
  // N9.88 (A4): en la página del artista el nombre grande es el único h1; la marca deja de serlo
  const marca = $(".marca"); if (marca) { if (pagina) marca.setAttribute("role", "presentation"); else marca.removeAttribute("role"); }
  // título de la pestaña: la sección o la página (X8)
  const nombre = titulo || { explorar: t("nav.explorar"), novedades: t("nav.novedades"), mejor: t("nav.mejor"), proximos: t("nav.proximos"), mia: t("nav.mia") }[s];
  document.title = `${nombre} · ${t("marca")}`;
}

// E4 / D2: nombre del país en el idioma de la web (código ISO de MusicBrainz)
const idxMedio = id => (DATOS.medios || []).findIndex(m => m.id === id);
const PAISES = {};      // N9.635: crear uno por fila paraba la web 7 s al ordenar la tabla por país
function nombrePais(c) {
  const k = "pais." + c; if (TEXTOS[k]) return TEXTOS[k];            // códigos que no son un país (XW = mundial, XE = Europa)
  try { return (PAISES[LANG] ??= new Intl.DisplayNames([LANG], { type: "region" })).of(c) || c; } catch (e) { return c; }
}
// E4: filtro por país del artista (con su número de discos, de lo que se ve sin ese filtro)
// N9.685: sin filtros no están bajados todos los discos: se nombra cada opción sin su número, que sería falso
const conCuenta = n => !COMPLETO && enPortada() ? "" : ` (${FMT.num.format(n)})`;
function pintarPaises() {
  const cuenta = {};
  for (const d of DATOS.discos) if (d.pais && pasa(d, "pais")) cuenta[d.pais] = (cuenta[d.pais] || 0) + 1;
  const paises = Object.keys(cuenta).map(c => [c, nombrePais(c)]).sort((a, b) => a[1].localeCompare(b[1], LANG));
  $("#fPais").closest(".linea").hidden = !paises.length && !estado.pais;        // sin datos de país, sin filtro
  $("#fPais").innerHTML = `<option value="">${t("panel.pais_todos")}</option>` + paises.map(([c, n]) =>
    `<option value="${c}"${c === estado.pais ? " selected" : ""}>${esc(n)}${conCuenta(cuenta[c])}</option>`).join("");
}
// N9.62: filtro «Reseñado por» (los medios con más reseñas; la lista viene en DATOS.medios y cada disco lleva los números de los suyos)
function pintarMedios() {
  const cuenta = {};
  for (const d of DATOS.discos) if (d.medios && pasa(d, "medio")) for (const i of d.medios) cuenta[i] = (cuenta[i] || 0) + 1;
  const ms = (DATOS.medios || []).map((m, i) => [m, i]);
  $("#fMedio").closest(".linea").hidden = !ms.length;
  $("#fMedio").innerHTML = `<option value="">${t("panel.medio_todos")}</option>` + ms.map(([m, i]) =>
    `<option value="${m.id}"${m.id === estado.medio ? " selected" : ""}>${esc(m.n)}${conCuenta(cuenta[i] || 0)}</option>`).join("");
}
// C6: cada disco guardado tiene sus estados: escuchar luego, escuchado, favorito (como New Music Tracker)
const ESTADOS = ["luego", "fav", "escuchado"];
for (const x of Object.values(MI_LISTA)) if (!x.e) x.e = { luego: 1 };      // los guardados antes: "escuchar luego"
let VISTA = local.get("vista", "rejilla");

// ------------------------------------------------------------ idiomas (textos en site/i18n/<idioma>.json)
// Los idiomas los pone web.py en <html data-idiomas> (data/config.yaml → web.idiomas). Añadir un idioma =
// un archivo más en site/i18n/ y nombre_xx / descripcion_xx en la taxonomía (si faltan, se usa el principal).
const IDIOMAS = (document.documentElement.dataset.idiomas || "es").split(/\s+/).filter(Boolean);
let LANG = IDIOMAS[0], TEXTOS = {}, FMT = {};
const CACHE_TEXTOS = {};
function idiomaInicial() {
  const p = new URLSearchParams(location.search).get("lang");
  if (IDIOMAS.includes(p)) return p;                                    // enlace con ?lang=en
  const g = local.get("idioma", null);
  if (IDIOMAS.includes(g)) return g;                                    // la elección guardada
  for (const l of navigator.languages || [navigator.language || ""]) {  // el idioma del móvil
    const c = String(l).slice(0, 2).toLowerCase();
    if (IDIOMAS.includes(c)) return c;
  }
  const def = document.documentElement.dataset.defecto;
  return IDIOMAS.includes(def) ? def : IDIOMAS[0];
}
async function cargarIdioma(l) {
  if (!CACHE_TEXTOS[l]) {      // sin textos la web enseñaba sus códigos («inicio.esta_semana»): se pide otra vez y, si tampoco, quien lo pide lo dice y deja reintentar
    const leer = () => fetch(`i18n/${l}.json${document.documentElement.dataset.textos || ""}`).then(r => r.ok ? r.json() : Promise.reject(new Error(r.status)));
    CACHE_TEXTOS[l] = await leer().catch(leer);
  }
  LANG = l; TEXTOS = CACHE_TEXTOS[l];
  const z = { timeZone: "UTC" };
  FMT = {
    larga: new Intl.DateTimeFormat(LANG, { ...z, day: "numeric", month: "short", year: "numeric" }),
    corta: new Intl.DateTimeFormat(LANG, { ...z, day: "numeric", month: "short" }),
    mes: new Intl.DateTimeFormat(LANG, { ...z, month: "short", year: "numeric" }),
    mesLargo: new Intl.DateTimeFormat(LANG, { ...z, month: "long" }),
    mesAnio: new Intl.DateTimeFormat(LANG, { ...z, month: "long", year: "numeric" }),
    diaSemana: new Intl.DateTimeFormat(LANG, { ...z, weekday: "narrow" }),
    diaLargo: new Intl.DateTimeFormat(LANG, { ...z, weekday: "long", day: "numeric", month: "long" }),
    diaCorto: new Intl.DateTimeFormat(LANG, { ...z, weekday: "short", day: "numeric" }),
    nota: new Intl.NumberFormat(LANG, { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
    num: new Intl.NumberFormat(LANG),
    plural: new Intl.PluralRules(LANG),
  };
}
// Texto de la interfaz: t("resenas.n", { n: 3 }) → "3 reseñas" / "3 reviews" (con plural y números del idioma).
function t(clave, v = {}) {
  let s = TEXTOS[clave];
  if (s == null) return clave;
  if (typeof s === "object") s = s[FMT.plural.select(v.n ?? 0)] ?? s.other;
  return s.replace(/\{(\w+)\}/g, (m, k) => k in v ? (typeof v[k] === "number" ? FMT.num.format(v[k]) : String(v[k])) : m);
}
// Nombre de la taxonomía (familia, grupo, subgénero) en el idioma elegido; si no está traducido, el principal.
const tx = (o, campo) => o?.i18n?.[LANG]?.[campo] || o?.[campo] || "";
const nombreSub = id => tx(SUB[id], "nombre") || id;
// Hasta `n` subgéneros; si no se sabe ninguno, la familia (1.286 discos salían sin nada: «Blues», «Country · Americana»)
const estiloDe = (d, n = 2) => (d.subgeneros.length ? d.subgeneros.slice(0, n).map(nombreSub) : (d.familias || []).slice(0, n).map(f => tx(DATOS.familias[f], "nombre"))).filter(Boolean).join(" · ");
const nota1 = n => FMT.nota.format(Math.round(n * 10) / 10);
function aplicarTextos() {
  document.documentElement.lang = LANG;
  document.documentElement.classList.remove("espera-idioma");      // X15: ya hay textos en el idioma de quien entra
  document.title = t("meta.titulo");
  document.querySelector('meta[name="description"]')?.setAttribute("content", t("meta.descripcion"));
  document.querySelectorAll("[data-i18n]").forEach(e => { e.textContent = t(e.dataset.i18n); });
  document.querySelectorAll("[data-i18n-attr]").forEach(e => e.dataset.i18nAttr.split(";").forEach(par => {
    const [a, k] = par.split("="); e.setAttribute(a, t(k));
  }));
  const sel = $("#idioma");
  if (sel) { sel.innerHTML = IDIOMAS.map(l => `<option value="${l}" lang="${l}">${esc(new Intl.DisplayNames([l], { type: "language" }).of(l).replace(/^./, x => x.toUpperCase()))}</option>`).join(""); sel.value = LANG; }
  if (DATOS) {
    $("#actualizado").textContent = t("pie.actualizado", { n: publicados(), fecha: fechaLarga(DATOS.actualizado) });
    // N4.21: las cifras de la base (fuentes y listas anuales), solo si el índice las trae
    pintarPublicada();
    if (DATOS.cifras) $("#actualizado").textContent += " · " + t("pie.cifras", { fuentes: FMT.num.format(DATOS.cifras.fuentes), listas: FMT.num.format(DATOS.cifras.listas) });
  }
}

// ------------------------------------------------------------ utilidades
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// N9.534: los guiones y apóstrofos tipográficos valen lo mismo que los del teclado («Cro‐Mags» y «Cro-Mags» son el mismo grupo); igual que `norma` de scraper/web/buscar.py
const sinTildes = s => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]/g, "-").replace(/[\u2019`]/g, "'").toLowerCase();
const LETRAS = { ø: "o", æ: "ae", œ: "oe", ł: "l", ß: "ss", ð: "d", đ: "d", þ: "th", ı: "i" };      // no son letra y acento: «rory» no encontraba «Røry». La misma tabla que scraper/util.py
const norm = s => sinTildes(s).replace(/[øæœłßðđþı]/g, x => LETRAS[x]);
// igual que scraper.util.normalizar (la clave con la que el servidor guarda los alias de cada subgénero)
const claveEtiqueta = s => sinTildes(s).replace(/[&+]/g, " and ").replace(/['’`]/g, "").replace(/[^a-z0-9]+/g, " ").trim().replace(/^(the|a|an) /, "").replace(/\s+/g, " ").trim();
const enc = encodeURIComponent;
// N9.118: «hoy» es el día del móvil, no el de los datos (sin carga durante días, un disco ya publicado seguía en Próximos). Con un desfase de más de 90 días manda la fecha de los datos: es un reloj mal puesto
let FECHA_DATOS = "";
const fechaMovil = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const hoyWeb = datos => { const real = fechaMovil(), dias = (comoFecha(real) - comoFecha(datos)) / 864e5; return dias > 0 && dias <= 90 ? real : datos; };
const comoFecha = iso => new Date(iso.slice(0, 10) + "T12:00:00Z");
// N9.593: un 1 de enero sin día seguro es que solo se sabe el año: se enseña el año, no «ene»
const fechaAprox = iso => /-(01-01|12-31)$/.test(iso) ? iso.slice(0, 4) : FMT.mes.format(comoFecha(iso));
function fechaLarga(iso, exacta = true) {
  return exacta ? FMT.larga.format(comoFecha(iso)) : t("fecha.aprox", { mes: fechaAprox(iso) });
}
// N9.28: antigüedad relativa respecto a la fecha de los datos («hace 4 d»); la fecha completa se sigue mostrando
function haceCuanto(iso) {
  const dias = Math.round((comoFecha(HOY) - comoFecha(iso)) / 864e5);
  if (!(dias >= 0)) return "";
  return dias < 1 ? t("hace.hoy") : dias < 31 ? t("hace.dias", { n: dias }) : dias < 365 ? t(dias < 60 ? "hace.mes" : "hace.meses", { n: Math.floor(dias / 30) }) : t(dias < 730 ? "hace.anio" : "hace.anios", { n: Math.floor(dias / 365) });
}
const LUNES = new Map();      // miles de discos y unos cientos de días: se calcula una vez por día y no una por disco
function lunes(iso) {
  if (!LUNES.has(iso)) {
    const d = new Date(iso + "T12:00:00Z");
    d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
    LUNES.set(iso, d.toISOString().slice(0, 10));
  }
  return LUNES.get(iso);
}
function restarMeses(iso, n) {
  const d = new Date(iso + "T12:00:00Z"), dia = d.getUTCDate();
  d.setUTCMonth(d.getUTCMonth() - n);
  if (d.getUTCDate() !== dia) d.setUTCDate(0);       // N9.484: el 31 de marzo menos un mes es el 28 de febrero, no el 3 de marzo
  return d.toISOString().slice(0, 10);
}
// Anchos en pantalla de la portada de una tarjeta (rejilla de styles.css). Debe coincidir con scraper/web.py.
// N9.555 (como las listas de éxitos de Rate Your Music): un disco por fila con la portada a todo el ancho. A ese tamaño, 500 px se ven borrosos en un móvil: Deezer da también 800
const TAMANOS_GRANDE = "(min-width: 900px) 380px, (min-width: 560px) 46vw, 92vw";
const TAMANOS = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw";
function portadaHTML(d, grande = false, tamanos = TAMANOS) {
  const url = grande ? (imagenPermitida(d.portada_grande) || d.portada) : d.portada;
  // sin portada: marcador neutro, sin texto. N9.500: con portada, el color medio de la foto (`tono`, scraper/web/portadas.py) mientras llega, en vez de un hueco gris
  const vacia = url && /^[0-9a-f]{6}$/.test(d.tono || "") ? `<div class="vacia tono" style="background:#${d.tono}" aria-hidden="true"></div>` : `<div class="vacia${url ? " tono" : ""}" aria-hidden="true"></div>`;      // el vinilo, solo si no hay foto: mientras llega una parpadeaba (mensaje 597)
  const alt = d.portada_alt ? ` data-alt="${esc(d.portada_alt)}"` : "";
  const juego = grande ? null : juegoPortada(url, tamanos);
  const srcset = juego ? ` srcset="${esc(juego)}" sizes="${tamanos}"` : "";
  const prioritaria = grande || PRIORITARIAS > 0;
  if (!grande && PRIORITARIAS > 0) PRIORITARIAS--;
  const alta = grande || (prioritaria && ALTAS++ < 2);
  const carga = alta ? ' loading="eager" fetchpriority="high"' : prioritaria ? ' loading="eager"' : "";   // la de la ficha nunca es perezosa: es lo primero que se mira
  if (grande && url) {
    // ficha (N9.94, F5): la portada «base» es EXACTAMENTE la que ya se ve en el listado (misma dirección, ya en la caché: sale pintada en el primer
    // fotograma); la grande (600 px) se pide detrás y entra con un fundido cuando está descodificada, no por franjas
    const lista = document.querySelector(`#contenido [data-id="${CSS.escape(d.id)}"] .portada img`);
    const ya = FOTOS.listas.get(urlGrande(url)), vista = ya?.complete && ya.naturalWidth > 0 ? urlGrande(url) : lista && lista.complete && lista.naturalWidth > 0 && lista.currentSrc;      // si la grande ya está bajada (07b-destinos.js), sale ella y no se pide otra
    // y si también está la de 1.200 (masNitida) y es la misma foto, ella sola desde el primer dibujo: nada cambia después a la vista (mensajes 728 y 729)
    const n = ya?.naturalWidth >= 800 && FOTOS.listas.get(urlNitida(d, ya.src)), forma = i => i.naturalWidth / i.naturalHeight;
    if (n?.complete && n.naturalWidth > ya.naturalWidth && Math.abs(forma(n) / forma(ya) - 1) < .02) return `${vacia}<img class="base" src="${esc(n.getAttribute("src"))}"${alt} alt="" decoding="sync" onerror="portadaFallida(this)">`;
    const base = `<img class="base" src="${esc(vista || portadaMediana(d.portada || url))}" alt="" decoding="${vista ? "sync" : "async"}"`;
    // sin foto que enseñar ya (la tabla las tiene de 48 px), la mediana va sola y la grande detrás: a la vez, la grande (188 KB) le quitaba la línea y se veía el hueco 0,3 s
    if (d.portada && url !== d.portada) return `${vacia}${base}${vista ? "" : ' fetchpriority="high" onload="trasLaBase(this)" onerror="trasLaBase(this)"'}><img class="grande" ${vista ? "" : "data-"}src="${esc(urlGrande(url))}"${alt} alt="" decoding="async" fetchpriority="high" onload="portadaLista(this)" onerror="portadaFallida(this)">`;
    if (vista) return `${vacia}${base}${alt} onerror="portadaFallida(this)">`;          // N9.526: el esqueleto aún no sabe la grande: la misma foto del listado, no otra versión
  }
  if (!url) return vacia;
  // N9.94 (F6): las portadas que no están en la primera pantalla no llevan «src»: las pide el cargador (más abajo) solo si se quedan a la vista
  if (!prioritaria) return `${vacia}<img loading="lazy" src="${esc(url)}"${srcset}${alt} alt="" decoding="async" onerror="portadaFallida(this)">`;
  // N9.680: las que se ven al abrir se pintan con su tarjeta. Con «async», el iPhone enseñaba el vinilo gris de 0,8 a 2,4 s con la foto ya descargada (9 de 9 vídeos)
  return `${vacia}<img src="${esc(url)}"${srcset}${alt} alt=""${carga} decoding="sync" onerror="portadaFallida(this)">`;
}
function trasLaBase(base) { const g = base.parentNode?.querySelector("img.grande[data-src]"); if (g) { g.src = g.dataset.src; g.removeAttribute("data-src"); } }
window.trasLaBase = trasLaBase;
// la versión mediana (≥ 350 px) del juego de imágenes de una portada: la que se usa cuando no hay otra ya descargada
function portadaMediana(url) {
  const juego = srcsetPortada(url); if (!juego) return url;
  const c = juego.split(", ").map(x => { const [u, w] = x.split(" "); return [u, parseInt(w)]; }).sort((a, b) => a[1] - b[1]);
  return (c.find(x => x[1] >= 350) || c[c.length - 1])[0];
}
// la portada grande de la ficha entra cuando está descodificada (sin pintarse por franjas)
// N9.577: si Deezer ha retirado una foto, no da error: redirige a su dibujo genérico (el md5 de «nada»), que taparía nuestra portada buena
const VACIA_DZ = "/d41d8cd98f00b204e9800998ecf8427e/";
function portadaLista(img) {
  const esFoto = esDeezer(img.src) ? fetch(img.src, { method: "HEAD" }).then(r => !r.url.includes(VACIA_DZ), () => true) : true;
  Promise.all([esFoto, img.decode().catch(() => {})]).then(([si]) => { if (!si) { img.remove(); return; }
    img.classList.add("lista");
    const d = POR_ID[$("#ficha").dataset.id];      // N9.681: con la ficha quieta, la de 1.200 px entra encima con el mismo fundido. Al pasar de un disco a otro no se pide
    const pedir = () => { if (!img.isConnected) return; const lista = FOTOS.listas.get(urlNitida(d, img.currentSrc || img.src))?.complete;
      if (!lista && FOTOS.enCurso.size) { setTimeout(pedir, 300); return; }      // antes, las demás fotos que se ven
      masNitida(img, d, n => { n.className = "grande"; n.alt = ""; img.after(n); requestAnimationFrame(() => n.classList.add("lista")); }); };
    if (d && FOTOS.listas.get(urlNitida(d, img.currentSrc || img.src))?.complete) pedir(); else if (d) setTimeout(pedir, 400); });      // ya bajada (prepararLoVisto), entra con la ficha
}
// N9.681: nuestra copia mide 800 px y un móvil enseña más (998 en un Pixel 9a). La nuestra se ve al momento y, por detrás, se pide la de 1.200 del original: `poner` la recibe ya
// descodificada. No se pide con mala conexión, si la pantalla no la aprovecha o si la nuestra ya es la original; ni se pone si no es la misma foto (una copia antigua, recortada)
const urlNitida = (d, u) => { const a = deImagen(u); return a?.origen === "propia" && (d.portada_nitida || originalDe(a.id, "nitida")) || null; };
function masNitida(img, d, poner) {
  const forma = i => i.naturalWidth / i.naturalHeight, url = urlNitida(d, img.currentSrc || img.src);
  if (!url || redLenta() || Math.max(img.naturalWidth, img.naturalHeight) < 800 || img.clientWidth * (devicePixelRatio || 1) <= 800) return;
  const ya = FOTOS.listas.get(url), n = ya?.complete && ya.naturalWidth ? ya.cloneNode() : new Image(); if (!n.src) { n.fetchPriority = "low"; n.src = url; }
  n.decode().then(() => { if (img.isConnected && n.naturalWidth > img.naturalWidth && Math.abs(forma(n) / forma(img) - 1) < .02) poner(n); }, () => {});
}
window.portadaLista = portadaLista;
// N9.612: una portada que no es cuadrada se ve entera, con el fondo a los lados, en vez de recortada (perdían hasta la mitad)
const verEntera = i => { if (i.naturalWidth && Math.max(i.naturalWidth / i.naturalHeight, i.naturalHeight / i.naturalWidth) > 1.05) i.classList.add("entera"); };
document.addEventListener("load", e => { if (e.target.tagName === "IMG") verEntera(e.target); }, true);      // en `document`: el «load» de una foto no llega a `window`, y ninguna se enseñaba entera
document.querySelectorAll("img").forEach(verEntera);
// Transforma "viejo" en "nuevo" conservando los nodos que coinciden (U10): la portada que ya venía escrita en la
// página sigue siendo la misma imagen y no se vuelve a pintar ni a descargar.
function fusionar(viejo, nuevo) {
  // (data-previa se queda: marca las que venían en la página)
  for (const a of [...viejo.attributes]) if (!nuevo.hasAttribute(a.name) && a.name !== "data-previa" && !(a.name === "class" && viejo.tagName === "IMG")) viejo.removeAttribute(a.name);
  for (const a of nuevo.attributes) if (viejo.getAttribute(a.name) !== a.value) viejo.setAttribute(a.name, a.value);
  const utiles = x => [...x.childNodes].filter(c => c.nodeType === 1 || c.textContent.trim());
  const v = utiles(viejo), n = utiles(nuevo), guardadas = n.at(-1)?.tagName === "TEMPLATE" ? n.pop() : null;      // N9.633: las de una fila que aún no asoman van al final, aparte
  for (const c of [...viejo.childNodes]) if (!v.includes(c)) c.remove();
  if (n.length && n.every(c => c.dataset?.id)) {
    // N9.587: las tarjetas se reconocen por su disco, no por su puesto. Un disco que sale hoy se cuela entre las que ya estaban escritas (son del día
    // de los datos) y antes corría todas un sitio: se rehacían todas las portadas. Una tarjeta nunca se aprovecha para OTRO disco.
    const quedan = new Set(n.map(c => c.dataset.id)), deId = new Map(v.map(w => [w.dataset?.id, w]));
    for (const w of v) if (!quedan.has(w.dataset?.id)) w.remove();
    let sitio = viejo.firstElementChild;
    for (const c of n) {
      const w = deId.get(c.dataset.id);
      if (!w) { viejo.insertBefore(c, sitio); continue; }
      if (w === sitio) sitio = sitio.nextElementSibling; else viejo.insertBefore(w, sitio);
      fusionar(w, c);
    }
    if (guardadas) viejo.append(guardadas);
    return;
  }
  if (guardadas) n.push(guardadas);
  n.forEach((c, i) => {
    const w = v[i];
    if (!w) viejo.appendChild(c);
    else if (c.nodeType === 1 && w.nodeType === 1 && c.tagName === w.tagName) fusionar(w, c);
    else if (c.nodeType === 3 && w.nodeType === 3) { if (w.data !== c.data) w.data = c.data; }
    else w.replaceWith(c);
  });
  for (const c of v.slice(n.length)) c.remove();
}

const ESPERA_CAA = 4000;
// portada que no carga: primero la versión jpg (si falló la webp), luego la alternativa (Deezer) y, si tampoco, queda el fondo con el nombre
function portadaFallida(img) {
  const actual = img.currentSrc || img.src || "";
  const a = deImagen(actual);                      // N9.503: nuestra copia no llega (o el navegador no abre AVIF): el original
  if (a?.origen === "propia") { img.removeAttribute("srcset"); img.src = originalDe(a.id, "grande") || actual.replace(/-\d+\.avif$/, "-500.jpg"); return; }
  if (a?.origen === "deezer" && a.ext === "webp" && !img.dataset.jpg) {       // N9.94: la webp no está: la jpg de siempre (la grande de la ficha, a su tamaño)
    img.dataset.jpg = "1"; img.removeAttribute("srcset");
    img.src = conLado(actual, img.classList.contains("grande") ? +a.lado : "base", "jpg"); return;
  }
  const alt = img.dataset.alt;
  if (alt && img.src !== alt) { img.removeAttribute("data-alt"); img.removeAttribute("srcset"); img.src = alt; return; }
  // N9.103-6.5: el índice ya no lleva la portada de respaldo; está en el fichero del disco (data/d/<id>.json) y se pide solo cuando la principal falla
  const de = img.closest("[data-id], [data-abrir]"), id = de?.dataset.id || de?.dataset.abrir;      // (en la tabla va en `data-abrir`)
  if (id && !img.dataset.respaldo && typeof datosDisco === "function") {
    img.dataset.respaldo = "1";
    datosDisco(id).then(x => { const r = imagenPermitida(expandirPortada(x?.f?.portada_alt)); if (r && r !== img.src && img.isConnected) { img.removeAttribute("srcset"); img.src = r; } else sinPortada(img); }, () => sinPortada(img));
    return;
  }
  sinPortada(img);
}
// N9.531: Cover Art Archive falla a ratos (la misma portada llega unos segundos después): se pide una vez más antes de dejar el hueco
function sinPortada(img) {
  const dir = img.src;
  if (deImagen(dir)?.origen !== "cover_art_archive" || img.dataset.otra) { const v = img.previousElementSibling; if (v?.matches(".vacia.tono:not([style])")) v.classList.remove("tono"); img.remove(); return; }
  img.dataset.otra = "1"; img.removeAttribute("srcset");
  setTimeout(() => { if (img.isConnected) img.src = dir; }, ESPERA_CAA);
}
window.portadaFallida = portadaFallida;
