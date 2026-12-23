"use strict";
// Arranque y base: estado, almacenamiento local y copia de Mi música, secciones, idiomas y utilidades.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// Web estática: lee data/discos.json (generado por scraper/web.py) y lo pinta.
// Todo lo que depende de géneros sale de los datos (taxonomía incluida).

const $ = (s, el = document) => el.querySelector(s);
// Lo que se pinta de una vez (Lighthouse: menos elementos = el móvil responde antes). El resto, con "ver más".
// U6: en la portada, una semana anterior de entrada; las siguientes se pintan solas al acercarse al final
const SEMANAS_POR_TANDA = 1, DISCOS_POR_TANDA = 30, PROXIMOS_VISIBLES = 12;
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
const VISTAS = { ver: 0, nuevos: [], actual: null, pendiente: null, espera: false, parcial: false, guardadas: new Map(), MAX: 4, yPrevio: null, volverY: null };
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
const sinFiltros = () => ({ familia: "todas", subs: new Set(), sello: "", q: "", destacados: false, notaMin: 0, conResenas: false, misArtistas: false, pais: "", medio: "",
  generos: false, artista: "", tandas: 1 });
const fechasRecientes = () => ({ desde: restarMeses(HOY, 5), hasta: "" });
// D1: la página del artista (todos sus discos, sin límite de fechas)
// N9.598 (mensaje 507): accesos directos, iguales en el disco y en el artista: un botón por cada parte que tiene la página; lleva a ella
function ponerSaltos(raiz, partes) {
  const nav = $(".saltos", raiz); if (!nav) return;
  const hay = partes.map(([sel, texto]) => [$(sel, raiz), texto]).filter(([x]) => x && x.textContent.trim());
  nav.replaceChildren(...hay.map(([x, texto]) => { const b = document.createElement("button"); b.className = "chip chip-sm"; b.textContent = texto;
    b.onclick = () => { x.scrollIntoView({ block: "start" }); x.tabIndex = -1; x.focus({ preventScroll: true }); }; return b; }));
}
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
// N9.94 (F7): el cambio de pantalla (sección, artista, «atrás») es un fundido de 140 ms en lugar de un corte; sin navegador compatible, con «menos movimiento» o
// se hace al instante.
function conTransicion(fn) {
  const ok = document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!ok) { fn(); return; }
  try { document.startViewTransition(fn).ready.catch(() => {}); }      // si otra la adelanta, el navegador la salta y avisa con un rechazo: no es un error
  catch (e) { fn(); }
}
function irArtista(nombre) {
  nuevoPaso();
  Object.assign(estado, sinFiltros(), { desde: "", hasta: "", milista: false, orden: "fecha", artista: nombre,
    discoTipo: "", discoOrden: "nuevo", discoQ: "", discografiaEntera: "" });
  FOCO_NOMBRE = true;           // N9.88 (A1): al entrar, el foco va al nombre del artista
  conTransicion(() => { VISTAS.yPrevio = scrollY; VISTAS.volverY = null; actualizar(); window.scrollTo({ top: VISTAS.volverY ?? 0 }); });   // N9.102-4.3: actualizar() puede pintar después (datos por años): la pantalla que se guarda recuerda el scroll de antes de subir
}
// ------------------------------------------------------------ W9: secciones y páginas (docs/web.md)
// Novedades · Lo mejor · Próximos · Mi música, en una barra siempre a la vista (X1); cada cambio de sección o de
// página deja un paso en el historial, para que «Atrás» vuelva a donde se estaba (X6).
const seccionActual = () => estado.generos ? "explorar" : estado.milista ? "mia" : estado.orden === "mejor" ? "mejor" : estado.orden === "calendario" ? "proximos" : "novedades";
// Pasos propios en el historial: «←» vuelve a donde vuelve la flecha del móvil, y a Novedades solo si no hay a dónde volver. Van guardados en cada paso: antes
// escribirURL los borraba, y tras volver una vez o recargar «←» llevaba a Novedades y la del móvil a la pantalla anterior (mensaje 520, N9.616)
let PASOS = history.state?.app || 0;
// Lo que se va escribiendo en el buscador tiene su paso; al elegir una sugerencia, la página elegida ocupa ese mismo paso: «atrás» vuelve a donde se empezó a buscar,
// no a una lista de resultados que nadie abrió (N9.616)
let SUSTITUYE_PASO = false;
function nuevoPaso() { clearTimeout(TEMP_Q); ESCRIBIENDO = false;
  if (SUSTITUYE_PASO) { SUSTITUYE_PASO = false; history.replaceState({ app: PASOS }, "", location.pathname + location.search); return; }
  history.pushState({ app: ++PASOS }, "", location.pathname + location.search); }
// Una hoja abierta encima (Filtros, la leyenda, la foto ampliada) es una pantalla más: «atrás» la cierra y deja debajo lo que había (N9.616; antes se salía del listado)
let CAPA = null;
function abrirCapa(cerrar) { CAPA = { cerrar, url: location.href }; history.pushState({ ...history.state, app: PASOS, capa: true }, "", location.href); }
// Se cierra con su botón: si dentro no cambió nada, su paso se deshace; si se eligió algún filtro, queda como una pantalla nueva y «atrás» vuelve a la de antes de elegirlo
function dejarCapa() {
  if (!CAPA) return;
  const { url } = CAPA; CAPA = null;
  if (!history.state?.capa) return;
  if (location.href === url) { VOLVIENDO_CAPA = true; history.back(); } else history.replaceState({ app: ++PASOS }, "", location.href);
}
let VOLVIENDO_CAPA = false;
const pasoFiltro = () => { if (!CAPA) nuevoPaso(); };      // cada filtro u orden elegido fuera de una hoja es una pantalla: «atrás» lo deshace
function irSeccion(s) {
  if ($("#ficha").open) { FICHA_EN_HISTORIAL = false; $("#ficha").close(); }
  nuevoPaso(); FOCO_SECCION = true;
  // N9.484: Mi música se abre entera (un filtro de otra pantalla la dejaba en «Aún no has guardado discos») y Próximos sin el rango de fechas («30 días» lo dejaba vacío)
  Object.assign(estado, s === "mia" ? sinFiltros() : { artista: "", q: "", generos: false, tandas: 1, destacados: false }, { milista: s === "mia" }, s === "proximos" || s === "mia" ? fechasRecientes() : {});      // N9.116
  if (s === "explorar") Object.assign(estado, sinFiltros(), { generos: "1", orden: "fecha" });
  if (s === "mejor") { estado.orden = "mejor"; if (!estado.anio) estado.anio = anioPorDefecto(); }
  else if (s === "proximos") estado.orden = "calendario";
  else if (estado.orden === "mejor" || estado.orden === "calendario") estado.orden = "fecha";
  if (s === "novedades" && !estado.desde) estado.desde = restarMeses(HOY, 5);
  conTransicion(() => { VISTAS.yPrevio = scrollY; VISTAS.volverY = null; actualizar(); window.scrollTo({ top: VISTAS.volverY ?? 0 }); });   // N9.102-4.3: actualizar() puede pintar después (datos por años): la pantalla que se guarda recuerda el scroll de antes de subir
}
// Lo que se abre como una página, con «←» y su nombre en la cabecera: un artista, un género, un sello y, en el móvil, una búsqueda (N9.613, N9.616)
function paginaActual() {
  if (estado.artista) return ["artista", estado.artista];
  if (estado.generos || estado.milista || estado.orden === "mejor" || estado.orden === "calendario") return null;
  if (estado.q) return EN_MOVIL.matches ? ["q", `«${estado.q}»`] : null;
  if (estado.familia !== "todas") return null;
  if (estado.sello) return ["sello", estado.sello];
  if (estado.subs.size === 1) { const s = [...estado.subs][0]; return ["sub:" + s, s === SIN_SUB ? t("panel.sin_subgenero") : nombreSub(s)]; }
  return null;
}
const tituloPagina = () => paginaActual()?.[1] || "";
function pintarSecciones() {
  const s = seccionActual(), marcada = /^(sello|sub:)/.test(paginaActual()?.[0] || "") ? "explorar" : s;      // un género y un sello cuelgan de Explorar
  document.querySelectorAll("#secciones [data-destino]").forEach(b => {
    if (b.dataset.destino === marcada && !estado.artista) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
  // el artista es una página: barra con «←» y su nombre en lugar de familias, fechas y filtros aplicados (X4)
  const pagina = !!estado.artista, titulo = tituloPagina();      // N9.616: los índices y un sello también son páginas, y no tenían «←»
  $("#paginaBarra").hidden = !titulo;
  $("#abrirFiltros").hidden = !!titulo || !!estado.generos; $("#filtrosPagina").hidden = pagina;          // en la página del artista los filtros no hacen nada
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
function nombrePais(c) {
  const k = "pais." + c; if (TEXTOS[k]) return TEXTOS[k];            // códigos que no son un país (XW = mundial, XE = Europa)
  try { return new Intl.DisplayNames([LANG], { type: "region" }).of(c) || c; } catch (e) { return c; }
}
// E4: filtro por país del artista (con su número de discos, de lo que se ve sin ese filtro)
function pintarPaises() {
  const cuenta = {};
  for (const d of DATOS.discos) if (d.pais && pasa(d, "pais")) cuenta[d.pais] = (cuenta[d.pais] || 0) + 1;
  const paises = Object.keys(cuenta).map(c => [c, nombrePais(c)]).sort((a, b) => a[1].localeCompare(b[1], LANG));
  $("#fPais").closest(".linea").hidden = !paises.length && !estado.pais;        // sin datos de país, sin filtro
  $("#fPais").innerHTML = `<option value="">${t("panel.pais_todos")}</option>` + paises.map(([c, n]) =>
    `<option value="${c}"${c === estado.pais ? " selected" : ""}>${esc(n)} (${FMT.num.format(cuenta[c])})</option>`).join("");
}
// N9.62: filtro «Reseñado por» (los medios con más reseñas; la lista viene en DATOS.medios y cada disco lleva los números de los suyos)
function pintarMedios() {
  const cuenta = {};
  for (const d of DATOS.discos) if (d.medios && pasa(d, "medio")) for (const i of d.medios) cuenta[i] = (cuenta[i] || 0) + 1;
  const ms = (DATOS.medios || []).map((m, i) => [m, i]);
  $("#fMedio").closest(".linea").hidden = !ms.length;
  $("#fMedio").innerHTML = `<option value="">${t("panel.medio_todos")}</option>` + ms.map(([m, i]) =>
    `<option value="${m.id}"${m.id === estado.medio ? " selected" : ""}>${esc(m.n)} (${FMT.num.format(cuenta[i] || 0)})</option>`).join("");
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
  if (!CACHE_TEXTOS[l]) CACHE_TEXTOS[l] = await fetch(`i18n/${l}.json`).then(r => r.ok ? r.json() : null).catch(() => null);
  if (!CACHE_TEXTOS[l]) { delete CACHE_TEXTOS[l]; if (l !== IDIOMAS[0]) return cargarIdioma(IDIOMAS[0]); }
  LANG = l; TEXTOS = CACHE_TEXTOS[l] || {};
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
    $("#actualizado").textContent = t("pie.actualizado", { n: DATOS.total ?? DATOS.discos.length, fecha: fechaLarga(DATOS.actualizado) });
    // N4.21: las cifras de la base (fuentes y listas anuales), solo si el índice las trae
    pintarPublicada();
    if (DATOS.cifras) $("#actualizado").textContent += " · " + t("pie.cifras", { fuentes: FMT.num.format(DATOS.cifras.fuentes), listas: FMT.num.format(DATOS.cifras.listas) });
  }
}

// ------------------------------------------------------------ utilidades
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// N9.534: los guiones y apóstrofos tipográficos valen lo mismo que los del teclado («Cro‐Mags» y «Cro-Mags» son el mismo grupo); igual que `norma` de scraper/web/buscar.py
const norm = s => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]/g, "-").replace(/[\u2019`]/g, "'").toLowerCase();
// igual que scraper.util.normalizar (la clave con la que el servidor guarda los alias de cada subgénero)
const claveEtiqueta = s => norm(s).replace(/[&+]/g, " and ").replace(/['’`]/g, "").replace(/[^a-z0-9]+/g, " ").trim().replace(/^(the|a|an) /, "").replace(/\s+/g, " ").trim();
const enc = encodeURIComponent;
// N9.118: «hoy» es el día del móvil, no el de los datos (sin carga durante días, un disco ya publicado seguía en Próximos). Con un desfase de más de 90 días manda la fecha de los datos: es un reloj mal puesto
let FECHA_DATOS = "";
const fechaMovil = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const hoyWeb = datos => { const real = fechaMovil(), dias = (comoFecha(real) - comoFecha(datos)) / 864e5; return dias > 0 && dias <= 90 ? real : datos; };
const comoFecha = iso => new Date(iso.slice(0, 10) + "T12:00:00Z");
// N9.593: un 1 de enero sin día seguro es que solo se sabe el año: se enseña el año, no «ene»
const fechaAprox = iso => iso.endsWith("-01-01") ? iso.slice(0, 4) : FMT.mes.format(comoFecha(iso));
function fechaLarga(iso, exacta = true) {
  return exacta ? FMT.larga.format(comoFecha(iso)) : t("fecha.aprox", { mes: fechaAprox(iso) });
}
// N9.28: antigüedad relativa respecto a la fecha de los datos («hace 4 d»); la fecha completa se sigue mostrando
function haceCuanto(iso) {
  const dias = Math.round((comoFecha(HOY) - comoFecha(iso)) / 864e5);
  if (!(dias >= 0)) return "";
  return dias < 1 ? t("hace.hoy") : dias < 31 ? t("hace.dias", { n: dias }) : dias < 365 ? t(dias < 60 ? "hace.mes" : "hace.meses", { n: Math.floor(dias / 30) }) : t(dias < 730 ? "hace.anio" : "hace.anios", { n: Math.floor(dias / 365) });
}
function lunes(iso) {
  const d = new Date(iso + "T12:00:00Z");
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
}
function restarMeses(iso, n) {
  const d = new Date(iso + "T12:00:00Z"), dia = d.getUTCDate();
  d.setUTCMonth(d.getUTCMonth() - n);
  if (d.getUTCDate() !== dia) d.setUTCDate(0);       // N9.484: el 31 de marzo menos un mes es el 28 de febrero, no el 3 de marzo
  return d.toISOString().slice(0, 10);
}
function color(texto) {
  let h = 0;
  for (const c of texto) h = (h * 31 + c.charCodeAt(0)) % 360;
  return `linear-gradient(135deg, hsl(${h} 45% 38%), hsl(${(h + 40) % 360} 50% 26%))`;
}
// Anchos en pantalla de la portada de una tarjeta (rejilla de styles.css). Debe coincidir con scraper/web.py.
// N9.555 (como las listas de éxitos de Rate Your Music): un disco por fila con la portada a todo el ancho. A ese tamaño, 500 px se ven borrosos en un móvil: Deezer da también 800
const TAMANOS_GRANDE = "(min-width: 900px) 380px, (min-width: 560px) 46vw, 92vw";
const TAMANOS = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw";
// N9.95: la portada grande de la ficha (600 px) en webp cuando el servicio la sirve (Deezer: 47 KB frente a 86 KB en jpg, medido); si falla, vuelve a la jpg (portadaFallida)
// 19-dic: en pantallas de alta densidad (móviles: 412 px × 2,6 = 1.070 px) 600 px se ve borroso; allí se pide la de 1.000 px (también webp)
const urlGrande = u => { const lado = (window.devicePixelRatio || 1) >= 2 ? "1000" : "600";
  return (u || "").replace("/1000x1000-", `/${lado}x${lado}-`).replace(new RegExp(`(dzcdn\\.net/.*/${lado}x${lado}-[^/]*)\\.jpg$`), "$1.webp"); };
// Los tamaños que puede pedir el navegador. Con mala conexión, uno menos de cada foto (index.html hace lo mismo con las tarjetas ya escritas)
function juegoPortada(url, tamanos, lenta = redLenta()) {
  const juego = srcsetPortada(url, lenta), enGrande = tamanos === TAMANOS_GRANDE || tamanos === TAMANOS_HEROE;
  if (!juego || !url.includes("dzcdn.net") || (enGrande && lenta)) return juego;
  return enGrande ? juego + `, ${url.replace("/250x250-", "/800x800-").replace(/\.jpg$/, ".webp")} 800w` : lenta ? juego.replace(/, \S+ 500w$/, "") : juego;
}
function portadaHTML(d, grande = false, tamanos = TAMANOS) {
  const url = grande ? (imagenPermitida(d.portada_grande) || d.portada) : d.portada;
  // sin portada: marcador neutro, sin texto. N9.500: con portada, el color medio de la foto (`tono`, scraper/web/portadas.py) mientras llega, en vez de un hueco gris
  const vacia = url && /^[0-9a-f]{6}$/.test(d.tono || "") ? `<div class="vacia tono" style="background:#${d.tono}" aria-hidden="true"></div>` : `<div class="vacia" aria-hidden="true"></div>`;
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
    const vista = lista && lista.complete && lista.naturalWidth > 0 && lista.currentSrc;
    const base = `<img class="base" src="${esc(vista || portadaMediana(d.portada || url))}" alt="" decoding="${vista ? "sync" : "async"}"`;
    if (d.portada && url !== d.portada) return `${vacia}${base}><img class="grande" src="${esc(urlGrande(url))}"${alt} alt="" decoding="async" fetchpriority="high" onload="portadaLista(this)" onerror="portadaFallida(this)">`;
    if (vista) return `${vacia}${base}${alt} onerror="portadaFallida(this)">`;          // N9.526: el esqueleto aún no sabe la grande: la misma foto del listado, no otra versión
  }
  if (!url) return vacia;
  // N9.94 (F6): las portadas que no están en la primera pantalla no llevan «src»: las pide el cargador (más abajo) solo si se quedan a la vista
  if (!prioritaria) return `${vacia}<img loading="lazy" src="${esc(url)}"${srcset}${alt} alt="" decoding="async" onerror="portadaFallida(this)">`;
  return `${vacia}<img src="${esc(url)}"${srcset}${alt} alt=""${carga} decoding="async" onerror="portadaFallida(this)">`;
}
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
  const esFoto = img.src.includes("dzcdn.net/") ? fetch(img.src, { method: "HEAD" }).then(r => !r.url.includes(VACIA_DZ), () => true) : true;
  Promise.all([esFoto, img.decode().catch(() => {})]).then(([si]) => si ? img.classList.add("lista") : img.remove());
}
window.portadaLista = portadaLista;
// N9.612: una portada que no es cuadrada se ve entera, con el fondo a los lados, en vez de recortada (perdían hasta la mitad)
const verEntera = i => { if (i.naturalWidth && Math.max(i.naturalWidth / i.naturalHeight, i.naturalHeight / i.naturalWidth) > 1.05) i.classList.add("entera"); };
document.addEventListener("load", e => { if (e.target.tagName === "IMG") verEntera(e.target); }, true);      // en `document`: el «load» de una foto no llega a `window`, y ninguna se enseñaba entera
document.querySelectorAll("img").forEach(verEntera);
// N9.102-4.2 (W2): solo se piden portadas de una lista cerrada de hosts (data/presupuesto_rendimiento.yaml → imagen_hosts; scraper/web.py la escribe en el índice como
// `hosts_imagen`) o copias propias (img/…). Una portada de revista sin copia (americana-uk.com llegó a pesar 836 KB) no se pide: el disco sale con el marcador neutro.
// El respaldo es solo para un índice antiguo sin la lista; tests/test_hosts_imagen.py comprueba que coincide con el yaml.
const HOSTS_IMAGEN_RESPALDO = ["cdn-images.dzcdn.net", "coverartarchive.org", ".bcbits.com", ".mzstatic.com", "estebancobo-dot.github.io"];
function imagenPermitida(u) {
  if (!u || !/^https?:\/\//i.test(u)) return u || null;
  let h = ""; try { h = new URL(u).hostname.toLowerCase(); } catch (e) { return null; }
  return (DATOS?.hosts_imagen || HOSTS_IMAGEN_RESPALDO).some(x => x.startsWith(".") ? h.endsWith(x) : h === x) ? u : null;
}
// Portada abreviada en el índice ("caa:<id>", "dz:<id>"): debe coincidir con compactar_portada() de scraper/web.py.
// N9.503: nuestras copias en AVIF (400 y 800 px), en el repositorio de su año: "pa:<año>/<id>". Debe coincidir con data/config.yaml → portadas_anio.base
const PORTADAS_ANIO = "https://estebancobo-dot.github.io/portadas-", RX_ANIO = /\/portadas-\d+\/p\/..\/([0-9a-f-]{36})-\d+\.avif$/;
function expandirPortada(u) {
  if (!u) return u;
  if (u.startsWith("pa:")) return `${PORTADAS_ANIO}${u.slice(3, 7)}/p/${u.slice(8, 10)}/${u.slice(8)}-400.avif`;
  if (u.startsWith("caa:")) return `https://coverartarchive.org/release-group/${u.slice(4)}/front-250`;
  if (u.startsWith("dz:")) return `https://cdn-images.dzcdn.net/images/cover/${u.slice(3)}/250x250-000000-80-0-0.jpg`;
  return u;
}
// La misma portada al doble de tamaño (pantallas de alta densidad), según el servicio que la sirve.
// Las versiones de la portada con su ancho (el navegador elige la que necesita). Debe coincidir con srcset_portada().
// N9.119: copias propias (img/p/<hash>.webp, 400 px): la variante pequeña de 200 px (<hash>-200.webp) sirve a las miniaturas (56–112 px) y la de 400 a las tarjetas. Debe coincidir con LADO_PEQUENO/LADO_BASE de scraper/web/portadas.py.
// Si la variante aún no existe (404) portadaFallida vuelve a la de 400 px y, desde entonces, ya no se piden más variantes en esta visita.
const COPIA_PEQUENA = 200, COPIA_BASE = 400, RX_COPIA_PROPIA = /^img\/p\/([0-9a-f]{16})\.webp$/, RX_VARIANTE_PROPIA = /\/img\/p\/([0-9a-f]{16})-\d+\.webp$/;
let SIN_VARIANTES = false;
// Mensaje 506: la foto nítida pesa el triple. Con mala conexión (lo dice el navegador) o con ahorro de datos, la de 400 px: medido a 1,6 Mb/s bajando deprisa, 1,9 s en lugar de 2,8
const redLenta = () => document.documentElement.classList.contains("red-lenta");      // se decide en index.html, una vez
function srcsetPortada(url, lenta = redLenta()) {
  if (!url) return null;
  if (RX_COPIA_PROPIA.test(url)) return SIN_VARIANTES ? null : `${url.replace(/\.webp$/, `-${COPIA_PEQUENA}.webp`)} ${COPIA_PEQUENA}w, ${url} ${COPIA_BASE}w`;
  // Cada copia con su ancho de verdad (mensaje 506): la de 400 se anunciaba como 500 para ahorrar 27 KB y en un Pixel 9a (tarjeta de 483 px reales) se veía borrosa
  if (RX_ANIO.test(url)) return lenta ? null : `${url} 400w, ${url.replace("-400.avif", "-800.avif")} 800w`;
  if (url.includes("coverartarchive.org") && url.endsWith("front-250")) return `${url} 250w, ${url.slice(0, -3)}500 500w`;
  if (url.includes("dzcdn.net") && url.includes("/250x250-")) return [250, 350, 500].map(n => `${url.replace("/250x250-", `/${n}x${n}-`).replace(/\.jpg$/, ".webp")} ${n}w`).join(", ");   // N9.94 (F6): webp, −46 % de bytes
  if (url.includes("mzstatic.com") && url.includes("/250x250bb")) return [250, 350, 500].map(n => `${url.replace("/250x250bb", `/${n}x${n}bb`)} ${n}w`).join(", ");
  if (/bcbits\.com\/img\/.*_2\.(jpg|png)$/.test(url)) return `${url} 350w, ${url.replace(/_2\.(jpg|png)$/, "_16.$1")} 700w`;
  return null;
}
// Transforma "viejo" en "nuevo" conservando los nodos que coinciden (U10): la portada que ya venía escrita en la
// página sigue siendo la misma imagen y no se vuelve a pintar ni a descargar.
function fusionar(viejo, nuevo) {
  // N9.94 (F6): una imagen de la previa que ya lleva su «src» y que la pantalla final deja para el cargador (data-src igual) se queda tal cual: no vuelve a gris
  if (viejo.tagName === "IMG" && nuevo.dataset?.src && viejo.getAttribute("src") === nuevo.dataset.src) {
    for (const a of ["onerror", "data-alt", "sizes"]) if (nuevo.hasAttribute(a) && !viejo.hasAttribute(a)) viejo.setAttribute(a, nuevo.getAttribute(a));
    viejo.removeAttribute("loading"); return;
  }
  // (data-previa se queda: marca las que venían en la página)
  for (const a of [...viejo.attributes]) if (!nuevo.hasAttribute(a.name) && a.name !== "data-previa") viejo.removeAttribute(a.name);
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
  const v = RX_VARIANTE_PROPIA.exec(actual);      // N9.119: la variante (200 o 1000) aún no existe: la copia de 400 px de siempre
  if (v && !img.dataset.base) { SIN_VARIANTES = SIN_VARIANTES || actual.includes(`-${COPIA_PEQUENA}.webp`); img.dataset.base = "1"; img.removeAttribute("srcset"); img.src = `img/p/${v[1]}.webp`; return; }
  const a = RX_ANIO.exec(actual);                  // N9.503: nuestra copia no llega (o el navegador no abre AVIF): el original
  if (a) { img.removeAttribute("srcset"); img.src = `https://coverartarchive.org/release-group/${a[1]}/front-500`; return; }
  if (/\/\d+x\d+-000000-80-0-0\.webp$/.test(actual) && !img.dataset.jpg) {       // N9.94: la webp no está: la jpg de siempre (la grande de la ficha, a su tamaño)
    img.dataset.jpg = "1"; img.removeAttribute("srcset");
    img.src = img.classList.contains("grande") ? actual.replace(/\.webp$/, ".jpg") : actual.replace(/\/\d+x\d+-000000-80-0-0\.webp$/, "/250x250-000000-80-0-0.jpg"); return;
  }
  const alt = img.dataset.alt;
  if (alt && img.src !== alt) { img.removeAttribute("data-alt"); img.removeAttribute("srcset"); img.src = alt; return; }
  // N9.103-6.5: el índice ya no lleva la portada de respaldo; está en el fichero del disco (data/d/<id>.json) y se pide solo cuando la principal falla
  const id = img.closest("[data-id]")?.dataset.id;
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
  if (!dir.includes("coverartarchive.org") || img.dataset.otra) { img.remove(); return; }
  img.dataset.otra = "1"; img.removeAttribute("srcset");
  setTimeout(() => { if (img.isConnected) img.src = dir; }, ESPERA_CAA);
}
window.portadaFallida = portadaFallida;
