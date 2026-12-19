"use strict";
// Web estática: lee data/discos.json (generado por scraper/web.py) y lo pinta.
// Todo lo que depende de géneros sale de los datos (taxonomía incluida).

const $ = (s, el = document) => el.querySelector(s);
// Lo que se pinta de una vez (Lighthouse: menos elementos = el móvil responde antes). El resto, con "ver más".
// U6: en la portada, una semana anterior de entrada; las siguientes se pintan solas al acercarse al final
const SEMANAS_POR_TANDA = 1, DISCOS_POR_TANDA = 30, PROXIMOS_VISIBLES = 12;
let observadorMas = null;
let PRIORITARIAS = 0;     // las primeras portadas de la pantalla se piden ya, sin esperar (mejor LCP)
const SERVICIOS = { deezer: "Deezer", spotify: "Spotify", apple: "Apple Music", bandcamp: "Bandcamp", tidal: "Tidal",
  qobuz: "Qobuz", youtube: "YouTube", musicbrainz: "MusicBrainz", discogs: "Discogs", allmusic: "AllMusic" };
const SIN_SUB = "_sin";

let DATOS = null, ALIAS_SUB = {}, SUB = {}, HOY = "", POR_ID = {}, FAMA_CORTES = [];
const estado = { familia: "todas", subs: new Set(), desde: "", hasta: "", sello: "", q: "",
  orden: "fecha", destacados: false, milista: false, tandas: 1, anio: "", notaMin: 0, conResenas: false, misArtistas: false, artista: "", unoPorArtista: false, pais: "", medio: "" };

// ------------------------------------------------------------ almacenamiento local (sin cuentas)
// N9.102-4.3 (W3): vistas que se conservan al cambiar de sección o de artista (ver «ponerHTML»); «ver» sube cada vez que cambia algo que ellas pintan (lo guardado, los datos)
const VISTAS = { ver: 0, nuevos: [], actual: null, pendiente: null, espera: false, parcial: false, guardadas: new Map(), MAX: 4 };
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
const CLAVES_COPIA = ["milista", "siguiendo", "servicio", "idioma", "vista"];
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
// D1: la página del artista (todos sus discos, sin límite de fechas)
let FOCO_NOMBRE = false;
// N9.94 (F7): el cambio de pantalla (sección, artista, «atrás») es un fundido de 140 ms en lugar de un corte; sin navegador compatible, con «menos movimiento» o
// bajo automatización (donde el repintado asíncrono estorba a las pruebas; una prueba concreta lo activa con window.__VT) se hace al instante, como siempre.
function conTransicion(fn) {
  const ok = document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches && (!navigator.webdriver || window.__VT);
  if (!ok) { fn(); return; }
  try { document.startViewTransition(fn); } catch (e) { fn(); }
}
function irArtista(nombre) {
  nuevoPaso();
  Object.assign(estado, { familia: "todas", subs: new Set(), desde: "", hasta: "", q: "", sello: "", milista: false, destacados: false,
    orden: "fecha", tandas: 1, artista: nombre, notaMin: 0, conResenas: false, misArtistas: false,
    discoTipo: "todos", discoOrden: "nuevo", discoQ: "", discografiaEntera: "" });
  FOCO_NOMBRE = true;           // N9.88 (A1): al entrar, el foco va al nombre del artista
  conTransicion(() => { actualizar(); window.scrollTo({ top: 0 }); });
}
// ------------------------------------------------------------ W9: secciones y páginas (docs/ux-navegacion.md)
// Novedades · Lo mejor · Próximos · Mi música, en una barra siempre a la vista (X1); cada cambio de sección o de
// página deja un paso en el historial, para que «Atrás» vuelva a donde se estaba (X6).
const seccionActual = () => estado.milista ? "mia" : estado.orden === "mejor" ? "mejor" : estado.orden === "calendario" ? "proximos" : "novedades";
let PASOS = 0;                  // pasos propios en el historial (para saber si «←» puede volver atrás)
function nuevoPaso() { history.pushState({ app: ++PASOS }, "", location.pathname + location.search); }
function irSeccion(s) {
  if ($("#ficha").open) { FICHA_EN_HISTORIAL = false; $("#ficha").close(); }
  nuevoPaso();
  Object.assign(estado, { artista: "", q: "", milista: s === "mia", tandas: 1 });
  $("#q").value = "";
  if (s === "mejor") { estado.orden = "mejor"; if (!estado.anio) estado.anio = anioPorDefecto(); }
  else if (s === "proximos") estado.orden = "calendario";
  else if (estado.orden === "mejor" || estado.orden === "calendario") estado.orden = "fecha";
  if (s === "novedades" && !estado.desde) estado.desde = restarMeses(HOY, 5);
  conTransicion(() => { actualizar(); window.scrollTo({ top: 0 }); });
}
function pintarSecciones() {
  const s = seccionActual();
  document.querySelectorAll("#secciones [data-destino]").forEach(b => {
    if (b.dataset.destino === s && !estado.artista && !estado.generos) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
  // el artista es una página: barra con «←» y su nombre en lugar de familias, fechas y filtros aplicados (X4)
  const pagina = !!estado.artista;
  $("#paginaBarra").hidden = !pagina;
  $("#abrirFiltros").hidden = pagina;          // en la página del artista los filtros no hacen nada
  $("#familias").hidden = pagina;
  if (pagina) $("#tituloPagina").textContent = estado.artista;
  // N9.88 (A4): en la página del artista el nombre grande es el único h1; la marca deja de serlo
  const marca = $(".marca"); if (marca) { if (pagina) marca.setAttribute("role", "presentation"); else marca.removeAttribute("role"); }
  // título de la pestaña: la sección o la página (X8)
  const nombre = pagina ? estado.artista : { novedades: t("nav.novedades"), mejor: t("nav.mejor"), proximos: t("nav.proximos"), mia: t("nav.mia") }[s];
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
  $("#fPais").closest("section").hidden = !paises.length && !estado.pais;        // sin datos de país, sin filtro
  $("#fPais").innerHTML = `<option value="">${t("panel.pais_todos")}</option>` + paises.map(([c, n]) =>
    `<option value="${c}"${c === estado.pais ? " selected" : ""}>${esc(n)} (${FMT.num.format(cuenta[c])})</option>`).join("");
}
// N9.62: filtro «Reseñado por» (los medios con más reseñas; la lista viene en DATOS.medios y cada disco lleva los números de los suyos)
function pintarMedios() {
  const cuenta = {};
  for (const d of DATOS.discos) if (d.medios && pasa(d, "medio")) for (const i of d.medios) cuenta[i] = (cuenta[i] || 0) + 1;
  const ms = (DATOS.medios || []).map((m, i) => [m, i]);
  $("#fMedio").closest("section").hidden = !ms.length;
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
  if (sel) { sel.innerHTML = IDIOMAS.map(l => `<option value="${l}" lang="${l}">${l.toUpperCase()}</option>`).join(""); sel.value = LANG; }
  if (DATOS) {
    $("#actualizado").textContent = t("pie.actualizado", { n: DATOS.total ?? DATOS.discos.length, fecha: fechaLarga(DATOS.actualizado) });
    // N4.21: las cifras de la base (fuentes y listas anuales), solo si el índice las trae
    if (DATOS.cifras) $("#actualizado").textContent += " · " + t("pie.cifras", { fuentes: FMT.num.format(DATOS.cifras.fuentes), listas: FMT.num.format(DATOS.cifras.listas) });
  }
}

// ------------------------------------------------------------ utilidades
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const norm = s => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
// igual que scraper.util.normalizar (la clave con la que el servidor guarda los alias de cada subgénero)
const claveEtiqueta = s => norm(s).replace(/[&+]/g, " and ").replace(/['’`]/g, "").replace(/[^a-z0-9]+/g, " ").trim().replace(/^(the|a|an) /, "").replace(/\s+/g, " ").trim();
const enc = encodeURIComponent;
const comoFecha = iso => new Date(iso.slice(0, 10) + "T12:00:00Z");
function fechaLarga(iso, exacta = true) {
  return exacta ? FMT.larga.format(comoFecha(iso)) : t("fecha.aprox", { mes: FMT.mes.format(comoFecha(iso)) });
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
  const d = new Date(iso + "T12:00:00Z");
  d.setUTCMonth(d.getUTCMonth() - n);
  return d.toISOString().slice(0, 10);
}
function color(texto) {
  let h = 0;
  for (const c of texto) h = (h * 31 + c.charCodeAt(0)) % 360;
  return `linear-gradient(135deg, hsl(${h} 45% 38%), hsl(${(h + 40) % 360} 50% 26%))`;
}
// Anchos en pantalla de la portada de una tarjeta (rejilla de styles.css). Debe coincidir con scraper/web.py.
const TAMANOS = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw";
// N9.95: la portada grande de la ficha (600 px) en webp cuando el servicio la sirve (Deezer: 47 KB frente a 86 KB en jpg, medido); si falla, vuelve a la jpg (portadaFallida)
// 19-dic: en pantallas de alta densidad (móviles: 412 px × 2,6 = 1.070 px) 600 px se ve borroso; allí se pide la de 1.000 px (también webp)
const urlGrande = u => { const lado = (window.devicePixelRatio || 1) >= 2 ? "1000" : "600";
  return (u || "").replace("/1000x1000-", `/${lado}x${lado}-`).replace(new RegExp(`(dzcdn\\.net/.*/${lado}x${lado}-[^/]*)\\.jpg$`), "$1.webp"); };
function portadaHTML(d, grande = false, tamanos = TAMANOS) {
  const vacia = `<div class="vacia" aria-hidden="true"></div>`;     // sin portada: marcador neutro, sin texto
  const url = grande ? (imagenPermitida(d.portada_grande) || d.portada) : d.portada;
  const alt = d.portada_alt ? ` data-alt="${esc(d.portada_alt)}"` : "";
  const juego = grande ? null : srcsetPortada(url);
  const srcset = juego ? ` srcset="${esc(juego)}" sizes="${tamanos}"` : "";
  const prioritaria = grande || PRIORITARIAS > 0;
  if (!grande && PRIORITARIAS > 0) PRIORITARIAS--;
  const carga = prioritaria ? ' loading="eager" fetchpriority="high"' : "";   // la de la ficha nunca es perezosa: es lo primero que se mira
  if (grande && url && d.portada && url !== d.portada) {
    // ficha (N9.94, F5): la portada «base» es EXACTAMENTE la que ya se ve en el listado (misma dirección, ya en la caché: sale pintada en el primer
    // fotograma); la grande (600 px) se pide detrás y entra con un fundido cuando está descodificada, no por franjas
    const g = urlGrande(url);
    const lista = document.querySelector(`#contenido [data-id="${CSS.escape(d.id)}"] .portada img`);
    const base = lista && lista.complete && lista.naturalWidth > 0 && lista.currentSrc ? lista.currentSrc : portadaMediana(d.portada);
    return `${vacia}<img class="base" src="${esc(base)}" alt="" decoding="${base === lista?.currentSrc ? "sync" : "async"}"><img class="grande" src="${esc(g)}"${alt} alt="" decoding="async" fetchpriority="high" onload="portadaLista(this)" onerror="portadaFallida(this)">`;
  }
  if (!url) return vacia;
  // N9.94 (F6): las portadas que no están en la primera pantalla no llevan «src»: las pide el cargador (más abajo) solo si se quedan a la vista
  if (!prioritaria) return `${vacia}<img data-src="${esc(url)}"${juego ? ` data-srcset="${esc(juego)}" sizes="${tamanos}"` : ""}${alt} alt="" decoding="async" onerror="portadaFallida(this)">`;
  return `${vacia}<img src="${esc(url)}"${srcset}${alt} alt=""${carga} decoding="async" onerror="portadaFallida(this)">`;
}
// la versión mediana (≥ 350 px) del juego de imágenes de una portada: la que se usa cuando no hay otra ya descargada
function portadaMediana(url) {
  const juego = srcsetPortada(url); if (!juego) return url;
  const c = juego.split(", ").map(x => { const [u, w] = x.split(" "); return [u, parseInt(w)]; }).sort((a, b) => a[1] - b[1]);
  return (c.find(x => x[1] >= 350) || c[c.length - 1])[0];
}
// la portada grande de la ficha entra cuando está descodificada (sin pintarse por franjas)
function portadaLista(img) { img.decode().then(() => img.classList.add("lista"), () => img.classList.add("lista")); }
window.portadaLista = portadaLista;
// N9.102-4.2 (W2): solo se piden portadas de una lista cerrada de hosts (data/presupuesto_rendimiento.yaml → imagen_hosts; scraper/web.py la escribe en el índice como
// `hosts_imagen`) o copias propias (img/…). Una portada de revista sin copia (americana-uk.com llegó a pesar 836 KB) no se pide: el disco sale con el marcador neutro.
// El respaldo es solo para un índice antiguo sin la lista; tests/test_hosts_imagen.py comprueba que coincide con el yaml.
const HOSTS_IMAGEN_RESPALDO = ["cdn-images.dzcdn.net", "coverartarchive.org", ".bcbits.com", ".mzstatic.com"];
function imagenPermitida(u) {
  if (!u || !/^https?:\/\//i.test(u)) return u || null;
  let h = ""; try { h = new URL(u).hostname.toLowerCase(); } catch (e) { return null; }
  return (DATOS?.hosts_imagen || HOSTS_IMAGEN_RESPALDO).some(x => x.startsWith(".") ? h.endsWith(x) : h === x) ? u : null;
}
// Portada abreviada en el índice ("caa:<id>", "dz:<id>"): debe coincidir con compactar_portada() de scraper/web.py.
function expandirPortada(u) {
  if (!u) return u;
  if (u.startsWith("caa:")) return `https://coverartarchive.org/release-group/${u.slice(4)}/front-250`;
  if (u.startsWith("dz:")) return `https://cdn-images.dzcdn.net/images/cover/${u.slice(3)}/250x250-000000-80-0-0.jpg`;
  return u;
}
// La misma portada al doble de tamaño (pantallas de alta densidad), según el servicio que la sirve.
// Las versiones de la portada con su ancho (el navegador elige la que necesita). Debe coincidir con srcset_portada().
function srcsetPortada(url) {
  if (!url) return null;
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
  const v = utiles(viejo), n = utiles(nuevo);
  for (const c of [...viejo.childNodes]) if (!v.includes(c)) c.remove();
  n.forEach((c, i) => {
    const w = v[i];
    if (!w) viejo.appendChild(c);
    else if (c.nodeType === 1 && w.nodeType === 1 && c.tagName === w.tagName) {
      // una tarjeta de OTRO disco no se aprovecha: la portada vieja se vería con el título nuevo hasta cargar la nueva
      if (c.dataset?.id && w.dataset?.id && c.dataset.id !== w.dataset.id) w.replaceWith(c); else fusionar(w, c);
    }
    else if (c.nodeType === 3 && w.nodeType === 3) { if (w.data !== c.data) w.data = c.data; }
    else w.replaceWith(c);
  });
  for (const c of v.slice(n.length)) c.remove();
}

// portada que no carga: primero la versión jpg (si falló la webp), luego la alternativa (Deezer) y, si tampoco, queda el fondo con el nombre
function portadaFallida(img) {
  const actual = img.currentSrc || img.src || "";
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
    datosDisco(id).then(x => { const r = imagenPermitida(expandirPortada(x?.f?.portada_alt)); if (r && r !== img.src && img.isConnected) { img.removeAttribute("srcset"); img.src = r; } else img.remove(); }, () => img.remove());
    return;
  }
  img.remove();
}
window.portadaFallida = portadaFallida;

// ------------------------------------------------------------ N9.94 (F6): cargador de portadas
// Antes cada portada era «loading=lazy» del navegador: al lanzar el dedo se pedían todas las que se pasaban a toda velocidad (el 83–87 % acababa fuera de
// pantalla) y las que se quedaban a la vista hacían cola detrás. Ahora la imagen no lleva «src» (solo «data-src»): se pide cuando lleva ESPERA_PORTADA ms
// dentro de una banda del 200 % de la pantalla (≈ 1.500 px, como el «lazy» nativo de Chrome) alrededor de lo visible y, si sale de la banda a medio bajar, se cancela.
// N9.91 (medido con fotogramas): con 40 % y 150 ms las portadas llegaban TARDE al desplazarse a ritmo normal (mediana 133 ms y 31 % del tiempo sin pintar con 400 ms de latencia; antes 0): la banda ha de ser ancha y sin espera.
const ESPERA_PORTADA = 0;
const ESPERANDO = new Map();        // img → temporizador
function pedirPortada(im) {
  if (!im.isConnected || im.dataset.src === undefined) return;
  const r = im.getBoundingClientRect();
  im.fetchPriority = r.bottom > 0 && r.top < innerHeight ? "high" : (r.top > innerHeight * 1.5 || r.bottom < -innerHeight * 0.5) ? "low" : "auto";           // lo que ya se ve, primero; lo lejano (N9.111), el último
  if (im.dataset.srcset) im.srcset = im.dataset.srcset;
  im.src = im.dataset.src;
  im.dataset.cargando = "1";
  im.addEventListener("load", () => { delete im.dataset.cargando; delete im.dataset.src; delete im.dataset.srcset; OBSERVADOR_PORTADAS?.unobserve(im); }, { once: true });
}
function soltarPortada(im) {        // salió de la banda a medio bajar: se cancela (quitar src aborta la petición)
  if (im.dataset.cargando && !im.complete) { delete im.dataset.cargando; im.removeAttribute("srcset"); im.removeAttribute("src"); }
}
const crearObservadorPortadas = margen => new IntersectionObserver(es => {
  for (const e of es) {
    const im = e.target;
    if (e.isIntersecting) { if (im.dataset.src !== undefined && !ESPERANDO.has(im) && !(im.dataset.cargando)) ESPERANDO.set(im, setTimeout(() => { ESPERANDO.delete(im); pedirPortada(im); }, ESPERA_PORTADA)); }
    else { clearTimeout(ESPERANDO.get(im)); ESPERANDO.delete(im); soltarPortada(im); }
  }
}, { rootMargin: margen });
// N9.109: en la carga solo se piden las portadas de lo que se ve (banda del 30 %: la primera pantalla pesaba 1.025 KB con la banda ancha); cuando la página ha terminado
// de cargar y pasa un segundo se amplía a la banda ancha del 200 % (N9.91) para que el desplazamiento siga encontrando las portadas ya pedidas
let OBSERVADOR_PORTADAS = "IntersectionObserver" in window ? crearObservadorPortadas("30% 0px") : null;
if (OBSERVADOR_PORTADAS) addEventListener("load", () => setTimeout(() => {
  const viejo = OBSERVADOR_PORTADAS; OBSERVADOR_PORTADAS = crearObservadorPortadas("400% 0px");   // N9.111: 200 → 400 % (medido en móvil 4G, scroll rápido: 22 % → 48 % pintadas a 250 ms con prioridad baja a las lejanas) viejo.disconnect();
  document.querySelectorAll("img[data-src]").forEach(im => OBSERVADOR_PORTADAS.observe(im));
}, 1000), { once: true });
function registrarPortadas(raiz) {
  const ims = raiz.matches?.("img[data-src]") ? [raiz] : raiz.querySelectorAll ? raiz.querySelectorAll("img[data-src]") : [];
  for (const im of ims) { if (OBSERVADOR_PORTADAS) OBSERVADOR_PORTADAS.observe(im); else pedirPortada(im); }
}
new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) registrarPortadas(n); }).observe(document.body, { childList: true, subtree: true });

// ------------------------------------------------------------ N9.94 (F4): DOM estable entre pantallas
// Cada pantalla se hace con «main.innerHTML = …»: antes quitaba las ~150 imágenes ya descargadas y creaba otras 150 (al volver de una ficha o de un artista).
// Ahora las imágenes de las tarjetas que siguen (mismo disco y misma portada) se REUTILIZAN: se guardan al quitar la pantalla vieja y se colocan en la nueva.
const PISCINA_IMG = new Map();      // «id|portada» → [<img> ya creadas] (las más recientes; tope para no crecer sin fin)
const claveImg = im => { const c = im.closest("[data-id]"); const u = im.dataset.src ?? im.dataset.srcOriginal ?? im.getAttribute("src"); return c && u ? `${c.dataset.id}|${u}` : null; };
function guardarImagenes(main) {
  for (const im of main.querySelectorAll("[data-id] img")) {
    if (!im.dataset.srcOriginal) im.dataset.srcOriginal = im.dataset.src ?? im.getAttribute("src") ?? "";
    const k = claveImg(im); if (!k || (im.complete && im.getAttribute("src") && !im.naturalWidth)) continue;     // las rotas no se guardan
    const l = PISCINA_IMG.get(k) || []; l.push(im); PISCINA_IMG.delete(k); PISCINA_IMG.set(k, l);      // (un disco puede salir en varias secciones: una imagen por sitio)
  }
  for (let n = [...PISCINA_IMG.values()].reduce((a, l) => a + l.length, 0); n > 400; n--) { const [k, l] = PISCINA_IMG.entries().next().value; l.shift(); if (!l.length) PISCINA_IMG.delete(k); }
}
function plantilla(html) {       // el HTML ya hecho nodos, con las imágenes de la piscina en lugar de las nuevas
  const tpl = document.createElement("template"); tpl.innerHTML = html;
  for (const nueva of tpl.content.querySelectorAll("[data-id] img")) {
    const origen = nueva.dataset.src ?? nueva.getAttribute("src") ?? "";
    const c = nueva.closest("[data-id]"), k = `${c.dataset.id}|${origen}`, l = PISCINA_IMG.get(k), vieja = l?.shift();
    if (!vieja) continue;
    if (!l.length) PISCINA_IMG.delete(k);
    vieja.dataset.srcOriginal = origen;
    for (const a of ["sizes", "alt", "onerror", "data-alt"]) if (nueva.hasAttribute(a)) vieja.setAttribute(a, nueva.getAttribute(a)); else vieja.removeAttribute(a);
    nueva.replaceWith(vieja);
  }
  return tpl.content;
}
// N9.102-4.3 (W3): al pasar de una pantalla a otra de distinta familia (Novedades → artista, → Lo mejor, → Próximos…), la pantalla vieja NO se destruye: sus nodos se
// guardan sin tocar (imágenes, manejadores, estado) y «Atrás» o volver a la sección los pone de nuevo sin rehacer HTML (sin parpadeo y con el desplazamiento de antes).
// Se guarda solo una pantalla completa (no «cargando» ni a medias) y se descarta si cambió algo guardado o los datos (VISTAS.ver). Dentro de una misma familia
// (filtrar, ordenar, buscar) se sigue reutilizando la piscina de imágenes de arriba.
const familiaVista = () => estado.generos ? null : estado.artista ? "artista" : seccionActual();
const nodosVista = n => { let c = 0; for (const x of n) c += 1 + (x.querySelectorAll ? x.querySelectorAll("*").length : 0); return c; };
function claveVista() {
  if (estado.generos) return null;
  // (cada campo con su valor por defecto igual al que deja leerURL(): al volver con «Atrás» la clave debe salir idéntica; «tandas» no entra, se guarda aparte)
  const camp = ["familia", "subs", "desde", "hasta", "sello", "q", "orden", "destacados", "milista", "notaMin", "conResenas", "misArtistas", "artista", "unoPorArtista", "pais", "medio", "anio",
    "discoTipo", "discoOrden", "discoQ", "periodo", "mesRanking", "artistaOrden", "discografiaEntera", "verProximos"];
  const neutro = { familia: "todas", discoTipo: "todos", discoOrden: "nuevo", periodo: "anio", orden: "fecha", artistaOrden: "fecha" };
  return JSON.stringify([LANG, VISTA, camp.map(c => { const v = ["anio", "periodo", "mesRanking"].includes(c) && estado.orden !== "mejor" ? "" : estado[c]; return v instanceof Set ? [...v].sort().join(",") : (v === neutro[c] ? "" : v) || ""; })]);
}
const depVista = () => estado.artista ? ARTISTAS.get(claveArtista(estado.artista)) : null;
function guardarVista(main) {
  const a = VISTAS.actual;
  if (!a || !a.ok || !a.k || a.k === VISTAS.pendiente || a.f === VISTAS.familia || !main.childNodes.length) return false;
  const nodos = [...main.childNodes];
  VISTAS.guardadas.delete(a.k);
  VISTAS.guardadas.set(a.k, { ...a, nodos, clases: main.className, scroll: Math.round(scrollY), aviso: ULTIMO_AVISO });
  while (VISTAS.guardadas.size > VISTAS.MAX) VISTAS.guardadas.delete(VISTAS.guardadas.keys().next().value);
  main.replaceChildren();      // los nodos siguen vivos en la lista (no se destruyen)
  return true;
}
function restaurarVista(k) {
  const v = k && VISTAS.guardadas.get(k); if (!v) return false;
  VISTAS.guardadas.delete(k);
  // vale si no cambió lo guardado, ni los datos del artista, ni llegó (desde que se guardó) algún disco que cumpla el filtro de la pantalla
  if (v.ver !== VISTAS.ver || v.dep !== depVista() || VISTAS.nuevos.slice(v.seq).some(d => pasa(d))) return false;
  const main = $("#contenido");
  VISTAS.pendiente = k; VISTAS.familia = v.f;
  guardarVista(main);      // (la que se ve ahora, si es de otra familia, también queda guardada)
  main.className = v.clases; main.replaceChildren(...v.nodos);
  estado.tandas = v.tandas;
  VISTAS.actual = { k, f: v.f, ver: v.ver, ok: true, tandas: v.tandas, dep: v.dep, seq: v.seq };
  anunciar(v.aviso); pintarMeses(); conectarMas();
  scrollTo(0, v.scroll);
  return true;
}
function ponerHTML(main, html) { if (!guardarVista(main)) guardarImagenes(main); main.replaceChildren(plantilla(html)); }
// lo que se añade al final de una pantalla (el resto de la portada, tras las primeras tarjetas) reutiliza igual las imágenes
function anadirHTML(main, html) { main.append(plantilla(html)); }
{       // todas las pantallas escriben «main.innerHTML = …»: pasan por ponerHTML (sin tocar los ~15 sitios que lo hacen)
  const main = $("#contenido"), desc = Object.getOwnPropertyDescriptor(Element.prototype, "innerHTML");
  Object.defineProperty(main, "innerHTML", { configurable: true, get() { return desc.get.call(this); }, set(v) { ponerHTML(this, String(v)); } });
}
function toast(texto) {
  const t = $("#toast"); t.textContent = texto; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 2200);
}
async function compartir(titulo, texto, url) {
  try { if (navigator.share) { await navigator.share({ title: titulo, text: texto, url }); return; } } catch (e) { return; }
  try { await navigator.clipboard.writeText(url); toast(t("comun.enlace_copiado")); } catch (e) { prompt(t("comun.copia_enlace"), url); }
}

// ------------------------------------------------------------ estado <-> URL
function leerURL() {
  const p = new URLSearchParams(location.search);
  estado.familia = p.get("familia") || "todas";
  estado.subs = new Set((p.get("sub") || p.get("genero") || "").split(",").filter(Boolean));       // N5.2: «?genero=» es un alias de «?sub=»
  estado.desde = p.get("desde") ?? restarMeses(HOY, 5);
  estado.hasta = p.get("hasta") || "";
  estado.sello = p.get("sello") || "";
  estado.q = p.get("q") || "";
  estado.orden = p.get("orden") || "fecha";
  estado.destacados = p.get("dest") === "1";
  estado.milista = p.get("milista") === "1";
  estado.notaMin = +p.get("nmin") || 0;
  estado.conResenas = p.get("resenas") === "1";
  estado.misArtistas = p.get("mis") === "1";
  estado.artista = p.get("artista") || "";
  estado.pais = p.get("pais") || "";
  estado.medio = p.get("medio") || "";
  if (estado.artista) estado.desde = p.get("desde") || "";       // la página del artista no tiene fechas
  estado.anio = p.get("anio") || "";
  // N9.88 (A11): tipo, orden y búsqueda de la discografía del artista viven en la dirección
  estado.discoTipo = TIPOS_DISCO.includes(p.get("dtipo")) ? p.get("dtipo") : "todos";
  estado.discoOrden = ["antiguo", "nota", "popular"].includes(p.get("dorden")) ? p.get("dorden") : "nuevo";
  estado.discoQ = p.get("dq") || "";
  estado.periodo = ["mes", "semana"].includes(p.get("periodo")) ? p.get("periodo") : "anio";
  estado.mesRanking = p.get("mes") || "";
  estado.unoPorArtista = p.get("uno") === "1";
  estado.lang = IDIOMAS.includes(p.get("lang")) ? p.get("lang") : "";
  estado.generos = p.get("generos") === "1";
}
function urlEstado() {
  const p = new URLSearchParams();
  if (estado.familia !== "todas") p.set("familia", estado.familia);
  if (estado.subs.size) p.set("sub", [...estado.subs].join(","));
  if (estado.desde !== restarMeses(HOY, 5) && !(estado.artista && !estado.desde)) p.set("desde", estado.desde);      // N9.88 (A11): en el artista, «desde=» vacío sobraba
  if (estado.hasta) p.set("hasta", estado.hasta);
  if (estado.sello) p.set("sello", estado.sello);
  if (estado.q) p.set("q", estado.q);
  if (estado.orden !== "fecha") p.set("orden", estado.orden);
  if (estado.destacados) p.set("dest", "1");
  if (estado.milista) p.set("milista", "1");
  if (estado.notaMin) p.set("nmin", estado.notaMin);
  if (estado.conResenas) p.set("resenas", "1");
  if (estado.misArtistas) p.set("mis", "1");
  if (estado.artista) {
    p.set("artista", estado.artista);
    if (estado.discoTipo && estado.discoTipo !== "todos") p.set("dtipo", estado.discoTipo);
    if (estado.discoOrden && estado.discoOrden !== "nuevo") p.set("dorden", estado.discoOrden);
    if (estado.discoQ) p.set("dq", estado.discoQ);
  }
  if (estado.pais) p.set("pais", estado.pais);
  if (estado.medio) p.set("medio", estado.medio);
  if (estado.orden === "mejor" && estado.anio) p.set("anio", estado.anio);
  if (estado.orden === "mejor" && estado.periodo !== "anio") p.set("periodo", estado.periodo);
  if (estado.orden === "mejor" && estado.periodo === "mes" && estado.mesRanking) p.set("mes", estado.mesRanking);
  if (estado.orden === "mejor" && estado.unoPorArtista) p.set("uno", "1");
  if (estado.generos) p.set("generos", "1");
  if (estado.lang) p.set("lang", LANG);           // el enlace con idioma lo conserva
  const qs = p.toString();
  return qs ? "?" + qs : location.pathname;
}
function escribirURL() { history.replaceState(null, "", urlEstado() + location.hash); }

// ------------------------------------------------------------ filtrado
// N9.102-4.1: el texto normalizado del disco y de lo buscado se calculan una vez (antes, norm() por disco y por consulta: 213 ms de Intro a resultado con 13.000 discos y CPU ×4)
const ESPERA_BUSQUEDA_MS = 110;      // pausa tras la última letra antes de buscar (con todos los años ya cargados)
const NORMA = { q: null, palabras: [], artista: null, artistaN: "" };
const normArtista = d => d._na ??= norm(d.artista);
function pasa(d, ignorar = "") {
  if (estado.artista) { if (NORMA.artista !== estado.artista) { NORMA.artista = estado.artista; NORMA.artistaN = norm(estado.artista); } return normArtista(d) === NORMA.artistaN; }      // D1: página del artista (todos sus discos)
  if (estado.orden === "mejor") {             // en "lo mejor del año" manda el año, no el rango de fechas
    if (!d.fecha.startsWith(estado.anio)) return false;
    return pasaSinFechas(d, ignorar);
  }
  return pasaSinFechas(d, ignorar, true);
}
function pasaSinFechas(d, ignorar = "", conFechas = false) {
  if (estado.milista && !MI_LISTA[d.id]) return false;
  if (estado.notaMin && (d.nota == null || d.nota < estado.notaMin)) return false;      // U3
  if (estado.conResenas && !d.n_resenas) return false;
  if (estado.misArtistas && !misArtistas().has(normArtista(d))) return false;        // E5
  if (estado.pais && ignorar !== "pais" && d.pais !== estado.pais) return false;        // E4
  if (estado.medio && ignorar !== "medio" && !(d.medios || []).includes(idxMedio(estado.medio))) return false;        // N9.62
  if (estado.familia !== "todas" && !d.familias.includes(estado.familia)) return false;
  if (ignorar !== "subs" && estado.subs.size) {
    const ok = d.subgeneros.some(s => estado.subs.has(s)) || (estado.subs.has(SIN_SUB) && !d.subgeneros.length);
    if (!ok) return false;
  }
  if (estado.destacados && !d.destacado) return false;
  if (conFechas && !estado.milista) {
    if (estado.desde && d.fecha < estado.desde) return false;
    if (estado.hasta && d.fecha > estado.hasta) return false;
  }
  if (estado.sello && norm(d.sello) !== norm(estado.sello)) return false;
  if (estado.q) {               // todas las palabras, en cualquier orden ("price margo" → Margo Price)
    if (NORMA.q !== estado.q) { NORMA.q = estado.q; NORMA.palabras = norm(estado.q).split(/\s+/).filter(Boolean); }
    const texto = d._tx ??= norm(`${d.artista} ${d.titulo} ${d.sello || ""}`);
    if (!NORMA.palabras.every(p => texto.includes(p))) return false;
  }
  return true;
}

// ------------------------------------------------------------ pintar
function pintarFamilias() {
  const nav = $("#familias");
  const opciones = [["todas", t("cab.todo")], ...Object.entries(DATOS.familias).map(([k, f]) => [k, tx(f, "corto") || tx(f, "nombre")])];
  nav.innerHTML = opciones.map(([k, n]) =>
    `<button role="tab" data-f="${k}" aria-selected="${estado.familia === k && !estado.generos}">${esc(n)}</button>`).join("")
    + `<button role="tab" class="f-generos" data-generos="1" aria-selected="${!!estado.generos}">${esc(t("generos.boton"))}</button>`;
  nav.onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.generos) { nuevoPaso(); Object.assign(estado, { generos: !estado.generos, artista: "", q: "", tandas: 1 }); actualizar(); window.scrollTo({ top: 0 }); return; }
    estado.generos = false;
    estado.familia = b.dataset.f;
    if (estado.familia !== "todas") estado.subs = new Set([...estado.subs].filter(s => s === SIN_SUB || SUB[s]?.familias?.includes(estado.familia)));
    estado.tandas = 1; actualizar();
  };
  // N9.3: la pestaña activa siempre se ve y un degradado avisa de que hay más a los lados (Géneros es la última)
  const avisar = () => {
    const mas = [nav.scrollLeft > 4 ? "izq" : "", nav.scrollLeft + nav.clientWidth < nav.scrollWidth - 4 ? "der" : ""].filter(Boolean).join(" ");
    if (nav.dataset.mas !== mas) nav.dataset.mas = mas;
  };
  const activa = nav.querySelector('[aria-selected="true"]');
  if (activa && nav.scrollWidth > nav.clientWidth) {
    const a = activa.getBoundingClientRect(), n = nav.getBoundingClientRect();
    if (a.left < n.left || a.right > n.right) nav.scrollLeft += (a.left + a.width / 2) - (n.left + n.width / 2);
  }
  nav.onscroll = avisar; avisar();
}

// Nota en cuadro de color, como Metacritic: verde ≥ 8, amarillo 6–7,9, rojo < 6.
function claseNota(n) { return n >= 8 ? "verde" : n >= 6 ? "amarillo" : "rojo"; }
function cajaNota(d, extra = "") {
  return d.nota != null ? `<span class="nota-caja ${claseNota(d.nota)}${extra}" title="${esc(t("nota.media_de", { n: d.n_notas }))}">${nota1(d.nota)}</span>` : "";
}
function fechaCorta(iso) { return FMT.corta.format(comoFecha(iso)); }

function tarjeta(d) {
  const estilo = d.subgeneros.slice(0, 2).map(nombreSub).join(" · ");
  const resenas = d.n_resenas ? ` · ${t("resenas.n", { n: d.n_resenas })}` : "";
  return `<button class="tarjeta" data-id="${esc(d.id)}"${d.nota != null ? ` data-nota="${d.nota}"` : ""}${d.portada ? " data-portada" : ""}>
    <div class="t-img"><div class="portada">${portadaHTML(d)}</div>${cajaNota(d)}${marcaTipo(d)}${d.destacado ? `<span class="t-dest" role="img" aria-label="${esc(t("tarjeta.destacado"))}" title="${esc(t("tarjeta.destacado"))}">★<span class="txt"> ${t("tarjeta.destacado")}</span></span>` : ""}
      ${MI_LISTA[d.id] ? `<span class="lista-badge" role="img" title="${t("lista.en_mi_lista")}" aria-label="${t("lista.en_mi_lista")}"></span>` : ""}</div>
    <div class="t-texto"><div class="t-titulo">${esc(d.titulo)}</div>
    <div class="t-artista">${esc(d.artista)}</div>
    <div class="t-meta">${puntosInteres(d)}${fechaCorta(d.fecha)}${resenas}</div>${estilo ? `<div class="t-estilo">${esc(estilo)}</div>` : ""}${VISTA === "lista" ? extraLista(d) : ""}</div>
  </button>`;
}

// N9.101: la vista de lista tiene sitio de sobra: sello y país (AllMusic) y la frase de la mejor reseña con su medio (AllMusic, AOTY)
function extraLista(d) {
  const donde = [d.sello, d.pais && nombrePais(d.pais)].filter(Boolean).join(" · "), c = d.cita, frase = c?.f ? c.f.replace(SOLO_IMPRESA, "").trim() : "";
  return (donde ? `<div class="t-sello">${esc(donde)}</div>` : "") + (frase ? `<div class="t-cita"><q>${esc(frase)}</q> <span class="t-cita-medio">${esc(c.m || "")}${c.n != null ? ` · ${nota1(c.n)}` : ""}</span></div>` : "");
}
// B6: marca cuando no es un disco de estudio (en directo, recopilatorio…), como New Music Tracker
function marcaTipo(d) {
  if (!d.tipo || d.tipo === "álbum") return "";
  const k = /directo/.test(d.tipo) ? "tipo.directo" : /recopilatorio/.test(d.tipo) ? "tipo.recopilatorio" : null;
  return `<span class="t-tipo">${k ? t(k) : esc(d.tipo)}</span>`;
}
// Interés de 1 a 5 en puntos (B5, como la popularidad de New Music Tracker): fuentes, reseñas y listas.
function puntosInteres(d) {
  if (!d.interes) return "";
  return `<span class="interes" role="img" aria-label="${t("tarjeta.interes", { n: d.interes })}" title="${t("tarjeta.interes", { n: d.interes })}">${
    [1, 2, 3, 4, 5].map(i => `<i${i <= d.interes ? ' class="si"' : ""}></i>`).join("")}</span>`;
}
// "Discos a seguir" (A10, como AnyDecentMusic): portada y la frase de su mejor reseña, con nota y medio.
function filaCita(d) {
  const c = d.cita;
  return `<li><button class="abre-ficha seguir" data-id="${esc(d.id)}"><div class="portada">${portadaHTML(d, false, "88px")}</div>
    <span class="s-texto"><b class="s-titulo">${esc(d.titulo)}</b> <span class="s-artista">${esc(d.artista)}</span>
    <q class="frase">${esc(c.f)}</q>
    <span class="s-medio">${c.n != null ? `<span class="nota-caja ${claseNota(c.n)}">${nota1(c.n)}</span>` : ""}<span class="medio">${esc(c.m)}</span></span></span></button></li>`;
}
// "Ver todo ›" de cada sección (A3): enlace real (se puede abrir aparte) que aquí cambia la vista sin recargar.
function verTodo(cambio) {
  const prev = { ...estado, subs: new Set(estado.subs) };
  Object.assign(estado, cambio);
  const url = urlEstado();
  Object.assign(estado, prev);
  return `<a class="ver-todo" href="${esc(url)}" data-ver='${esc(JSON.stringify(cambio))}'>${t("inicio.ver_todo")}</a>`;
}
// N9.102: «Ordenar» a la vista en el encabezado de los resultados (AOTY: Release / Critic / Popularity), sincronizado con el del panel
function selectorOrdenVista() {
  return `<label class="orden-vista"><span>${t("orden.etiqueta")}</span><select data-orden-vista>${$("#orden").innerHTML.replace(` value="${estado.orden}"`, ` value="${estado.orden}" selected`)}</select></label>`;
}
const finSemana = k => { const x = comoFecha(k); x.setUTCDate(x.getUTCDate() + 6); return x.toISOString().slice(0, 10); };

// Fila compacta (próximos y mejores notas): abre la ficha igual que una tarjeta.
function filaCompacta(d, conNota = false) {
  return `<li><button class="abre-ficha fila" data-id="${esc(d.id)}">
    ${conNota ? cajaNota(d) : `<span class="f-fecha">${fechaCorta(d.fecha)}</span>`}
    <span class="f-texto"><b>${esc(d.titulo)}</b> <span>${esc(d.artista)}</span></span>
    ${conNota ? `<span class="f-extra">${t("resenas.n", { n: d.n_notas })}</span>` : ""}</button></li>`;
}

// E11: todos los años y meses con discos (de todos los datos, no solo de lo que se ve), con su número de discos.
// Tocar un año o un mes filtra a ese periodo.
const finMes = m => { const [a, b] = m.split("-").map(Number); return new Date(Date.UTC(a, b, 0)).toISOString().slice(0, 10); };
function pintarMeses() {
  const nav = $("#meses");
  // los recuentos de todos los meses vienen en el índice de inicio (sin tener que cargar todos los años)
  const porMes = { ...(DATOS.meses || {}) };
  if (!DATOS.meses) for (const d of DATOS.discos) porMes[d.fecha.slice(0, 7)] = (porMes[d.fecha.slice(0, 7)] || 0) + 1;
  const anios = [...new Set(Object.keys(porMes).map(m => m.slice(0, 4)))].sort().reverse();
  const boton = (desde, hasta, texto, n, clase) => `<button class="chip ${clase}" data-desde="${desde}" data-hasta="${hasta}"
    aria-pressed="${estado.desde === desde && estado.hasta === hasta}">${texto}<small>${FMT.num.format(n)}</small></button>`;
  nav.innerHTML = anios.map(a => { const meses = Object.keys(porMes).filter(m => m.startsWith(a)).sort();
    return `<div class="anio-meses">${boton(a + "-01-01", a + "-12-31", a, meses.reduce((s, m) => s + porMes[m], 0), "anio")}
      <div class="chips">${meses.map(m => boton(m + "-01", finMes(m), FMT.mesLargo.format(comoFecha(m + "-01")), porMes[m], "chip-sm")).join("")}</div></div>`; }).join("");
  nav.onclick = e => {
    const b = e.target.closest("button[data-desde]"); if (!b) return;
    Object.assign(estado, { desde: b.dataset.desde, hasta: b.dataset.hasta, tandas: 1 });
    if (estado.orden === "mejor") estado.orden = "fecha";          // en "lo mejor" manda el año, no las fechas
    if (!$("#panel").hidden) $("#cerrarFiltros").click();
    actualizar(); window.scrollTo({ top: 0 });
  };
}

// E12: filtros rápidos de fecha a la vista, sin abrir "Filtros" (y E1: semana, 30 y 90 días, año)
function rangosRapidos() {
  const dias = n => { const x = comoFecha(HOY); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  const mes = HOY.slice(0, 7), anio = HOY.slice(0, 4);
  return [["recientes", restarMeses(HOY, 5), ""], ["semana", lunes(HOY), finSemana(lunes(HOY))], ["30", dias(-30), HOY],
    ["90", dias(-90), HOY], ["mes", mes + "-01", finMes(mes)], ["anio", anio + "-01-01", anio + "-12-31"],
    ["proximos", dias(1), ""], ["todo", "", ""]];
}
// 4-dic (Q064, menos confuso): arriba solo 5; todos, en Filtros → Fechas. «Próximos» ya es una sección de la barra.
const RAPIDOS_ARRIBA = ["recientes", "semana", "30", "anio", "todo"];
function pintarRapidos() {
  // W9: las fechas rápidas, solo en Novedades (en Lo mejor, Próximos, Mi música y el artista no hacen nada)
  $("#rapidos").hidden = seccionActual() !== "novedades" || !!estado.artista || estado.generos || !!estado.q;      // N9.4: al buscar se mira en todos los años, los chips de fechas engañan
  // arriba, nombres cortos (X27: así caben enteros en una fila en el móvil); en Filtros, los largos
  const chip = corto => ([k, d, h]) => `<button class="chip chip-sm" data-rapido="${k}"
    aria-pressed="${estado.desde === d && estado.hasta === h}">${t(corto && ["semana", "anio", "todo"].includes(k) ? "rapidoc." + k : "rapido." + k)}</button>`;
  $("#rapidos").innerHTML = rangosRapidos().filter(r => RAPIDOS_ARRIBA.includes(r[0])).map(chip(true)).join("")
    + `<button class="chip chip-sm" data-dest-barra aria-pressed="${estado.destacados}">★ ${t("cab.destacados")}</button>` + htmlFlechasSemana();
  $("#rapidosPanel").innerHTML = rangosRapidos().map(chip(true)).join("");      // N9.60: mismas etiquetas que arriba
}

// N4.10 (como AllMusic): con una semana entera elegida, flechas para ir a la anterior y a la siguiente
function htmlFlechasSemana() {
  const { desde, hasta } = estado;
  if (!desde || !hasta || lunes(desde) !== desde || finSemana(desde) !== hasta) return "";
  const suma = n => { const x = comoFecha(desde); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  const ant = suma(-7), sig = suma(7);
  const hayAnt = DATOS.discos.some(d => d.fecha < desde), haySig = sig <= HOY;
  return `<span class="flechas-semana" role="group" aria-label="${esc(t("semana.nav"))}">
    <button class="chip chip-sm" data-semana="${ant}" ${hayAnt ? "" : "disabled"} aria-label="${esc(t("semana.anterior"))}">‹</button>
    <b class="semana-txt">${esc(t("semana.de", { fecha: fechaLarga(desde) }))}</b>
    <button class="chip chip-sm" data-semana="${sig}" ${haySig ? "" : "disabled"} aria-label="${esc(t("semana.siguiente"))}">›</button></span>`;
}

let TURNO_PINTADO = 0;
// N5.1: pantalla de géneros: cada subgénero de nuestra clasificación con su número real de discos; al tocarlo, esos discos
function pintarGeneros() {
  const cuenta = {};
  for (const d of DATOS.discos) { for (const s of d.subgeneros) cuenta[s] = (cuenta[s] || 0) + 1; if (!d.subgeneros.length) cuenta[SIN_SUB] = (cuenta[SIN_SUB] || 0) + 1; }
  const fila = (id, nombre, desc) => `<button class="genero" data-sub="${id}" data-n="${cuenta[id] || 0}"><span class="g-nombre">${esc(nombre)}</span>
    <span class="g-n">${FMT.num.format(cuenta[id] || 0)}</span>${desc ? `<span class="g-desc">${esc(desc)}</span>` : ""}</button>`;
  let html = `<section class="semana" data-seccion="generos"><h2><span>${esc(t("generos.titulo"))}</span><span>${t("discos.n", { n: DATOS.discos.length })}</span></h2><p class="g-intro">${esc(t("generos.intro"))}</p>
    <nav class="g-saltos" aria-label="${esc(t("generos.saltos"))}">${Object.entries(DATOS.familias).map(([fk, fam]) => `<button class="chip chip-sm" data-salto="${fk}">${esc(tx(fam, "corto") || tx(fam, "nombre"))}</button>`).join("")}</nav>`;      // N9.10: saltar a cada familia
  for (const [fk, fam] of Object.entries(DATOS.familias)) {
    html += `<h3 class="fam-titulo fam-${fk}" id="fam-${fk}">${esc(tx(fam, "nombre"))}</h3>`;
    for (const g of fam.grupos) {
      if (g.otras) continue;
      html += `<div class="grupo"><h4>${esc(tx(g, "nombre"))}</h4><div class="generos">${g.subs.map(s => fila(s.id, tx(s, "nombre"), tx(s, "descripcion"))).join("")}</div></div>`;
    }
  }
  html += `<div class="grupo"><h4>${esc(t("panel.otros"))}</h4><div class="generos">${fila(SIN_SUB, t("panel.sin_subgenero"), "")}</div></div></section>`;
  const main = $("#contenido");
  main.classList.remove("lista", "tabla");
  main.innerHTML = html;
  main.onclick = e => {
    const salto = e.target.closest("[data-salto]");
    if (salto) { document.getElementById("fam-" + salto.dataset.salto)?.scrollIntoView({ behavior: "auto", block: "start" }); return; }
    const b = e.target.closest(".genero"); if (!b) return;
    nuevoPaso();
    Object.assign(estado, { generos: false, familia: "todas", subs: new Set([b.dataset.sub]), desde: "", hasta: "", q: "", sello: "", notaMin: 0,
      conResenas: false, misArtistas: false, pais: "", destacados: false, milista: false, artista: "", orden: "fecha", tandas: 1 });
    actualizar(); window.scrollTo({ top: 0 });
  };
}

function pintar() {
  const k = claveVista(), f = familiaVista();
  if (restaurarVista(k)) { TURNO_PINTADO++; return; }
  VISTAS.pendiente = k; VISTAS.familia = f; VISTAS.espera = false; VISTAS.parcial = false;
  pintarVista();
  VISTAS.actual = { k, f, ver: VISTAS.ver, ok: !VISTAS.espera && !VISTAS.parcial, tandas: estado.tandas, dep: depVista(), seq: VISTAS.seq };
}
function pintarVista() {
  TURNO_PINTADO++;
  PRIORITARIAS = 4;
  if (estado.generos) return pintarGeneros();
  const lista = DATOS.discos.filter(d => pasa(d)); VISTAS.seq = VISTAS.nuevos.length;
  const main = $("#contenido");
  main.classList.toggle("lista", VISTA === "lista");
  main.classList.toggle("tabla", VISTA === "tabla");
  main.classList.toggle("pagina-artista", !!estado.artista); document.documentElement.classList.remove("carga-artista");   // N9.88: desde aquí lo mantiene la clase de main
  anunciar(t("discos.n", { n: lista.length }));
  const info = estado.orden === "mejor" ? DATOS.mejores?.[estado.anio] : null;
  if (!lista.length && estado.artista) {        // N9.88 (A3): un artista que no existe no es «filtros sin resultados»
    main.innerHTML = `<div class="estado vacio-caja" data-seccion="artista-no-encontrado"><h1 class="a-nombre" tabindex="-1">${esc(estado.artista)}</h1>
      <p>${t("artista.no_encontrado", { nombre: estado.artista })}</p><button class="chip vacio-salida" data-vacio-salida="novedades">${t("estado.ver_novedades")}</button></div>`;
    anunciar(t("artista.no_encontrado", { nombre: estado.artista })); pintarMeses();
    if (FOCO_NOMBRE) { FOCO_NOMBRE = false; $(".a-nombre", main).focus({ preventScroll: true }); }
    return;
  }
  if (!lista.length && !(info && info.tipo === "listas")) {
    // una búsqueda sin resultados (p. ej. con una errata: «Intesifier»): los artistas y discos de nombre más parecido
    const parecidos = estado.q && !estado.milista ? parecidosA(estado.q) : [];
    // N9.4: el vacío ofrece una salida dentro del propio contenido (nada de texto seco): ver novedades o quitar filtros
    const salida = estado.milista && !Object.keys(MI_LISTA).length
      ? `<button class="chip vacio-salida" data-vacio-salida="novedades">${t("estado.ver_novedades")}</button>`
      : `<button class="chip vacio-salida" data-vacio-salida="limpiar">${t("filtros.quitar_todo")}</button>`;
    main.innerHTML = `<div class="estado vacio-caja"><p>${estado.milista ? t("estado.lista_vacia") : estado.q ? t("estado.nada_para", { q: estado.q }) : t("estado.sin_resultados")}</p>`
      + (estado.q && !estado.milista ? `<p class="vacio-nota">${t("busqueda.todos_los_anios")}</p>` : "") + salida + `</div>`
      + (parecidos.length ? `<section class="bloque" data-seccion="quisiste"><h2><span>${t("busqueda.quisiste")}</span></h2><ul class="quisiste">${parecidos.map(x =>
        x.d ? `<li><button class="abre-ficha fila" data-id="${esc(x.d.id)}"><span class="s-tipo">${t("sug.disco")}</span> <b>${esc(x.d.titulo)}</b> <span>${esc(x.d.artista)}</span></button></li>`
            : `<li><button class="enlace-filtro" data-ir-artista="${esc(x.a)}"><span class="s-tipo">${t("sug.artista")}</span> <b>${esc(x.a)}</b></button></li>`).join("")}</ul></section>` : "");
    pintarMeses(); return;
  }
  let html = "";
  if (estado.artista) { pintarArtista(lista, main); return; }
  if (estado.orden === "mejor") { pintarMejores(lista, main); return; }
  if (estado.orden === "calendario") { pintarCalendario(lista, main); return; }
  if (VISTA === "tabla" && !estado.milista) { pintarTabla(lista, main); return; }
  if (estado.orden === "fecha" && !estado.milista && porDias()) { pintarPorDias(lista, main); return; }
  if (estado.milista) {      // discos de los artistas que has guardado y que aún no están en tu lista
    const tuyos = new Set(Object.values(MI_LISTA).map(x => norm(x.a)));
    const nuevos = DATOS.discos.filter(d => !MI_LISTA[d.id] && tuyos.has(norm(d.artista)))
      .sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, 24);
    if (nuevos.length) html += `<section class="semana prox"><h2><span>${t("lista.de_tus_artistas")}</span><span>${nuevos.length}</span></h2>
      <p class="aviso">${t("lista.de_tus_artistas_aviso")}</p>
      <div class="rejilla">${nuevos.map(tarjeta).join("")}</div></section>`;
  }
  if (estado.milista && Object.keys(SIGUIENDO).length) {     // G4: los artistas que sigues, para ir a su página
    html += `<section class="bloque" data-seccion="siguiendo"><h2><span>${t("artista.que_sigues")}</span><span>${Object.keys(SIGUIENDO).length}</span></h2>
      <div class="chips">${Object.values(SIGUIENDO).sort((a, b) => a.localeCompare(b)).map(a => `<button class="chip" data-ir-artista="${esc(a)}">${esc(a)}</button>`).join("")}</div></section>`;
  }
  if (estado.milista && estado.orden === "fecha") {     // Mi lista: para escuchar, favoritos y escuchados
    for (const st of ESTADOS) {
      const ds = lista.filter(d => MI_LISTA[d.id]?.e?.[st]).sort((a, b) => b.fecha.localeCompare(a.fecha));
      if (ds.length) html += `<section class="semana" data-seccion="lista-${st}"><h2><span>${t("lista.sec_" + st)}</span><span>${ds.length}</span></h2>
        <div class="rejilla">${ds.map(tarjeta).join("")}</div></section>`;
    }
    main.innerHTML = html; pintarMeses(); return;
  }
  if (estado.orden !== "fecha") {
    const clave = estado.orden === "nota" ? (d => (d.nota ?? -1) * 100 + d.n_notas) : estado.orden === "fama" ? (d => d.fama || 0) : (d => d.n_resenas * 100 + (d.nota ?? 0));
    const orden = [...lista].sort(estado.orden === "artista"
      ? ((a, b) => norm(a.artista).localeCompare(norm(b.artista)) || b.fecha.localeCompare(a.fecha))
      : ((a, b) => clave(b) - clave(a) || b.fecha.localeCompare(a.fecha)));
    const vis = orden.slice(0, estado.tandas * DISCOS_POR_TANDA);
    const titulo = t("orden." + (["nota", "fama", "artista"].includes(estado.orden) ? estado.orden : "resenas"));
    html += `<section class="semana"><h2><span>${titulo}</span><span>${selectorOrdenVista()} ${orden.length}</span></h2>
      <div class="rejilla">${vis.map(tarjeta).join("")}</div></section>`;
    if (orden.length > vis.length) html += `<button class="mas" id="mas">${t("comun.ver_mas")}</button>`;
    main.innerHTML = html; pintarMeses();
  } else if (hayBusqueda() && !porDias()) {
    // Con un filtro o una búsqueda: una sola lista de resultados, los más conocidos primero (no agrupada por semanas,
    // que enseñaba «La semana pasada · 2 discos» aunque el botón dijera «Ver 187»)
    // N8.1 (7-dic): sin texto de búsqueda y ordenado por fecha (un año, «Todas las fechas», un género…): los meses van de
    // más reciente a más antiguo (lo que aún no ha salido, al final), cada uno con su cabecera, y dentro de cada mes los más conocidos primero. Con texto
    // de búsqueda manda lo que más se parece (los más conocidos primero), como antes.
    // (ya salidos: del más reciente al más antiguo; los próximos, al final y por orden de salida)
    const porMeses = !estado.q && estado.orden === "fecha";
    const orden = porMeses ? [...lista].sort((a, b) => ((a.fecha > HOY) - (b.fecha > HOY)) || (a.fecha > HOY ? a.fecha.localeCompare(b.fecha) : b.fecha.localeCompare(a.fecha))) : ordenFama([...lista]);
    const vis = orden.slice(0, estado.tandas * DISCOS_POR_TANDA);
    let cuerpo;
    if (porMeses) {
      const grupos = new Map();
      for (const d of vis) { const m = d.fecha.slice(0, 7); if (!grupos.has(m)) grupos.set(m, []); grupos.get(m).push(d); }
      const totales = {}; for (const d of orden) { const m = d.fecha.slice(0, 7); totales[m] = (totales[m] || 0) + 1; }
      cuerpo = [...grupos].map(([m, ds]) => `<h3 class="mes-grupo" data-mes="${m}"><span>${esc(FMT.mesAnio.format(comoFecha(m + "-01")))}${m > HOY.slice(0, 7) ? ` · ${t("ficha.proximamente")}` : ""}</span><span>${t("discos.n", { n: totales[m] })}</span></h3>
        <div class="rejilla">${ordenFama(ds).map(tarjeta).join("")}</div>`).join("");
    } else cuerpo = `<div class="rejilla">${vis.map(tarjeta).join("")}</div>`;
    html += `<section class="semana" data-seccion="resultados"><h2><span>${t("resultados.titulo")}</span><span>${selectorOrdenVista()} ${t("discos.n", { n: orden.length })}</span></h2>
      ${cuerpo}</section>`;
    if (orden.length > vis.length) html += `<button class="mas" id="mas">${t("comun.ver_mas")}</button>`;
    main.innerHTML = html; pintarMeses();
  } else {
    const prox = lista.filter(d => d.fecha > HOY).sort((a, b) => a.fecha.localeCompare(b.fecha));
    const publ = lista.filter(d => d.fecha <= HOY);
    const semanas = new Map();
    for (const d of publ) { const k = lunes(d.fecha); if (!semanas.has(k)) semanas.set(k, []); semanas.get(k).push(d); }
    const claves = [...semanas.keys()].sort().reverse();
    // primero lo que ya ha salido con portada; los que no tienen, al final
    // con portada primero y, entre ellos, las de tamaño de tarjeta (Deezer, Cover Art Archive, Bandcamp) antes que las
    // grandes de las revistas: la primera imagen llega antes (U10). Debe coincidir con scraper/web.py (_orden_semana).
    const ordenSemana = ordenFama;
    // 0. D4: novedades de los artistas que sigues, arriba (los dos últimos meses y lo próximo)
    if (Object.keys(SIGUIENDO).length) {
      const desdeSeg = restarMeses(HOY, 2);
      const deSeguidos = lista.filter(d => sigue(d.artista) && d.fecha >= desdeSeg).sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, 12);
      if (deSeguidos.length) html += `<section class="semana" data-seccion="tus-artistas"><h2><span>${t("inicio.de_tus_artistas")}</span><span>${deSeguidos.length}</span></h2>
        <div class="rejilla">${deSeguidos.map(tarjeta).join("")}</div></section>`;
    }
    // 1. Esta semana (la última semana con discos publicados)
    if (claves.length) {
      const k0 = claves[0], ds = ordenSemana(semanas.get(k0));
      html += `<section class="semana" data-seccion="semana" data-mes="${k0.slice(0, 7)}"><h2><span>${tituloSemana(k0)}</span><span>${ds.length} ${verTodo({ desde: k0, hasta: finSemana(k0), orden: "fecha" })}</span></h2>
        <p class="sub-semana">${t("inicio.semana_del", { fecha: fechaLarga(k0) })} · ${t("discos.n", { n: ds.length })}
          <button class="abre-leyenda" aria-haspopup="dialog">${t("leyenda.abrir")}</button></p>
        ${rejillaFama(ds)}</section>`;
    }
    // 2. Mejores notas recientes (último mes), como AnyDecentMusic
    const haceUnMes = restarMeses(HOY, 1);
    // ordenadas con la nota ponderada por el número de reseñas (como AOTY y "Lo mejor"): una sola reseña de 10 no gana
    const { media = 7, peso = 2 } = DATOS.ponderacion || {};
    const ponderada = d => (d.nota * d.n_notas + media * peso) / (d.n_notas + peso);
    const conNota = publ.filter(d => d.nota != null && d.fecha >= haceUnMes).sort((a, b) => ponderada(b) - ponderada(a) || b.n_notas - a.n_notas).slice(0, 8);
    if (conNota.length) html += `<section class="bloque" data-seccion="mejores-notas"><h2><span>${t("inicio.mejores_notas")}</span>${verTodo({ orden: "nota" })}</h2>
      <ol class="lista-notas">${conNota.map(d => filaCompacta(d, true)).join("")}</ol></section>`;
    const corte = html.length;        // U10: "Esta semana" se pinta primero; el resto, en la tarea siguiente
    // 1 bis. Imprescindibles del mes (F7): nota alta con un mínimo de reseñas; si este mes aún no hay, los del anterior
    const mesActual = HOY.slice(0, 7), mesAnterior = restarMeses(HOY, 1).slice(0, 7);
    let mesImp = mesActual, imp = publ.filter(d => d.fecha.startsWith(mesActual) && imprescindible(d));
    if (!imp.length) { mesImp = mesAnterior; imp = publ.filter(d => d.fecha.startsWith(mesAnterior) && imprescindible(d)); }
    imp = imp.sort((a, b) => b.puntos - a.puntos).slice(0, 8);
    if (imp.length) html += `<section class="semana" data-seccion="imprescindibles"><h2><span>${esc(t("inicio.imprescindibles", { mes: FMT.mesLargo.format(comoFecha(mesImp + "-01")) }))}</span><span>${imp.length} ${verTodo({ orden: "mejor", anio: mesImp.slice(0, 4), periodo: "mes", mesRanking: mesImp })}</span></h2>
      <div class="rejilla">${imp.map(tarjeta).join("")}</div></section>`;
    // 1 ter. Under the radar (N5.3): bien reseñados por los medios y poco conocidos (criterio en data/config.yaml)
    const ur = DATOS.under_radar || { resenas: 2, fama_max: 31, max: 8 };
    const cumple = d => d.n_resenas >= ur.resenas && (d.fama ?? 0) < ur.fama_max;
    const radar = [...publ.filter(d => enVentana(d) && cumple(d)), ...RADAR_EXTRA.filter(d => d.fecha <= HOY && cumple(d))].sort((a, b) => b.puntos - a.puntos).slice(0, ur.max);
    if (radar.length) html += `<section class="semana" data-seccion="under-radar"><h2><span>${esc(t("inicio.under_radar"))}</span><span>${radar.length} ${verTodo({ orden: "resenas" })}</span></h2>
      <p class="g-intro">${esc(t("inicio.under_radar_desc", { n: ur.resenas }))}</p><div class="rejilla">${radar.map(tarjeta).join("")}</div></section>`;
    // 2 bis. Discos a seguir: la frase de su mejor reseña
    const aSeguir = publ.filter(d => d.cita && d.fecha >= haceUnMes)
      .sort((a, b) => (b.cita.n ?? 0) - (a.cita.n ?? 0) || b.puntos - a.puntos).slice(0, 4);
    if (aSeguir.length) html += `<section class="bloque" data-seccion="a-seguir"><h2><span>${t("inicio.a_seguir")}</span>${verTodo({ orden: "resenas" })}</h2>
      <ul class="a-seguir">${aSeguir.map(filaCita).join("")}</ul></section>`;
    // 3. Destacados de las últimas semanas (más reseñas y mejor nota)
    const haceSeis = restarMeses(HOY, 2);
    const dest = publ.filter(d => enVentana(d) && d.destacado && d.fecha >= haceSeis && !(claves.length && lunes(d.fecha) === claves[0]))
      .sort((a, b) => b.puntos - a.puntos).slice(0, 8);
    if (dest.length) html += `<section class="semana" data-seccion="destacados"><h2><span>${t("cab.destacados")}</span><span>${dest.length} ${verTodo({ destacados: true })}</span></h2>
      <div class="rejilla">${dest.map(tarjeta).join("")}</div></section>`;
    // 4. Próximos lanzamientos: lista compacta por fecha
    const nProx = estado.verProximos ? prox.length : 15;
    if (prox.length) html += `<section class="bloque" data-seccion="proximos"><h2><span>${t("inicio.proximos")}</span><span>${prox.length} ${verTodo({ orden: "calendario" })}</span></h2>
      <ol class="lista-compacta">${prox.slice(0, nProx).map(d => filaCompacta(d)).join("")}</ol>
      ${prox.length > nProx ? `<button class="mas" id="masProx">${t("inicio.ver_proximos", { n: prox.length })}</button>` : ""}</section>`;
    // 5. Recientes: las semanas anteriores
    const anteriores = claves.slice(1, 1 + estado.tandas * SEMANAS_POR_TANDA);
    if (anteriores.length) {
      html += `<div data-seccion="recientes">`;
      for (const k of anteriores) {
        const ds = ordenSemana(semanas.get(k));
        const mes = ds.reduce((m, d) => d.fecha.slice(0, 7) > m ? d.fecha.slice(0, 7) : m, "");
        html += `<section class="semana" data-mes="${mes}"><h2><span>${t("inicio.semana_del", { fecha: fechaLarga(k) })}</span><span>${ds.length} ${verTodo({ desde: k, hasta: finSemana(k), orden: "fecha" })}</span></h2>
          ${rejillaFama(ds)}</section>`;
      }
      html += `</div>`;
    }
    const visibles = [claves[0], ...anteriores];
    if (claves.length > visibles.length || RESTO_PENDIENTE) html += `<button class="mas" id="mas"${RESTO_PENDIENTE ? " data-resto" : ""}>${t("inicio.semanas_anteriores")}</button>`;
    const resto = html.slice(corte), turno = TURNO_PINTADO;
    // U10: las tarjetas que ya venían escritas en la página se transforman en las de verdad sin quitarlas: la primera
    // portada que se ve no depende de descargar los datos y no se vuelve a pintar
    const previa = main.querySelector("section.previa");
    const tpl = document.createElement("template"); tpl.innerHTML = html.slice(0, corte);
    const nueva = tpl.content.querySelector('[data-seccion="semana"]');
    if (previa && nueva?.parentNode === tpl.content) {
      const nodos = [...tpl.content.childNodes], i = nodos.indexOf(nueva);
      for (const c of [...main.childNodes]) if (c !== previa) c.remove();
      previa.before(...nodos.slice(0, i)); previa.after(...nodos.slice(i + 1));
      fusionar(previa, nueva);
    } else main.innerHTML = html.slice(0, corte);
    pintarMeses();
    if (resto) {       // así el navegador enseña antes lo primero y no se bloquea pintando toda la portada de golpe
      VISTAS.parcial = true;      // hasta que llegue el resto no se guarda esta pantalla (W3)
      setTimeout(() => { if (turno !== TURNO_PINTADO) return; anadirHTML(main, resto); conectarMas(); if (VISTAS.actual) VISTAS.actual.ok = !VISTAS.espera; }, 0);
      return;
    }
  }
  conectarMas();
}

// E10 (como ListenBrainz): un periodo corto (una semana, un mes, 30 días) se agrupa por día, con una línea de tiempo
// arriba para saltar a una fecha. Los días se pintan por tandas, como las semanas de la portada (U6).
const DIAS_POR_TANDA = 7;
function porDias() {
  if (!estado.desde || !estado.hasta) return false;
  return (Date.parse(estado.hasta) - Date.parse(estado.desde)) / 864e5 <= 31;
}
function pintarPorDias(lista, main) {
  const exactos = lista.filter(d => d.fecha_exacta), sinDia = lista.filter(d => !d.fecha_exacta);
  const dias = new Map();
  for (const d of exactos) { if (!dias.has(d.fecha)) dias.set(d.fecha, []); dias.get(d.fecha).push(d); }
  const claves = [...dias.keys()].sort().reverse();
  const visibles = claves.slice(0, estado.tandas * DIAS_POR_TANDA);
  const orden = ordenFama;
  let html = `<nav class="linea-tiempo" aria-label="${t("dias.saltar")}">${claves.map(k =>
    `<button class="chip chip-sm" data-dia="${k}"${k === HOY ? ' aria-current="date"' : ""}>${esc(FMT.diaCorto.format(comoFecha(k)))}<small>${FMT.num.format(dias.get(k).length)}</small></button>`).join("")}
    ${sinDia.length ? `<button class="chip chip-sm" data-dia="sin">${t("dias.sin_dia")}<small>${FMT.num.format(sinDia.length)}</small></button>` : ""}</nav>`;
  for (const k of visibles) {
    const ds = orden(dias.get(k));
    html += `<section class="semana dia" id="dia-${k}" data-seccion="dia"><h2><span>${esc(FMT.diaLargo.format(comoFecha(k)))}${k > HOY ? ` · ${t("ficha.proximamente")}` : ""}</span><span>${t("discos.n", { n: ds.length })}</span></h2>
      ${rejillaFama(ds)}</section>`;
  }
  const todos = visibles.length === claves.length;
  if (!todos) html += `<button class="mas" id="mas">${t("comun.ver_mas")}</button>`;
  else if (sinDia.length) html += `<section class="semana dia" id="dia-sin" data-seccion="dia"><h2><span>${t("dias.sin_dia")}</span><span>${t("discos.n", { n: sinDia.length })}</span></h2>
      <div class="rejilla">${orden(sinDia).map(tarjeta).join("")}</div></section>`;
  main.innerHTML = html; pintarMeses(); conectarMas();
  $(".linea-tiempo", main).onclick = e => {
    const b = e.target.closest("button[data-dia]"); if (!b) return;
    const i = b.dataset.dia === "sin" ? claves.length : claves.indexOf(b.dataset.dia);
    if (i >= estado.tandas * DIAS_POR_TANDA) { estado.tandas = Math.ceil((i + 1) / DIAS_POR_TANDA) + (b.dataset.dia === "sin" ? 1 : 0); pintar(); }
    const sec = document.getElementById("dia-" + b.dataset.dia);
    if (sec) { sec.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); sec.querySelector(".tarjeta")?.focus({ preventScroll: true }); }
  };
}

// D1–D3 (W7): origen y discografía de cada artista (site/data/artistas/<clave>.json, de MusicBrainz). Si hay varios
// artistas con el mismo nombre, cada uno va por separado con su origen y sus discos.
const ARTISTAS = new Map();
// Nombres sin letras latinas (japonés, cirílico…): clave de respaldo «u-» + dos sumas del nombre = clave_respaldo() de web.py
function claveRespaldo(n) {
  const t = String(n || "").normalize("NFC").trim().toLowerCase(); if (!t) return "";
  let a = 0x811C9DC5, b = 5381;
  for (let i = 0; i < t.length; i++) { const c = t.charCodeAt(i); a = Math.imul(a ^ c, 0x01000193) >>> 0; b = (Math.imul(b, 33) + c) >>> 0; }
  return "u-" + a.toString(16).padStart(8, "0") + b.toString(16).padStart(8, "0");
}
const claveArtista = n => norm(n).replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || claveRespaldo(n);     // = clave_archivo() de web.py
function datosArtista(nombre) {
  const k = claveArtista(nombre);
  if (!k) { ARTISTAS.set(k, null); return Promise.resolve(null); }      // sin letras latinas (p. ej. «@»): sin fichero; null (no «undefined») para que pintarArtista no repinte sin fin
  if (!ARTISTAS.has(k)) ARTISTAS.set(k, fetch(`data/artistas/${k}.json`).then(r => r.ok ? r.json() : r.status === 404 ? { artistas: [], d: [] } : null)       // 404 = sin ficha (no es un fallo); otro error o sin red = null → aviso con «Reintentar»
    .catch(() => null)
    .then(x => { ARTISTAS.set(k, x); return x; }));
  const v = ARTISTAS.get(k);
  return v instanceof Promise ? v : Promise.resolve(v);
}
// N9.97: la dirección para compartir un artista es su página estática (a/<clave>.html, con og:* y canonical), no la de la web con ?artista=
const urlArtistaEstatica = nombre => { const k = claveArtista(nombre); return location.origin + location.pathname.replace(/[^/]*$/, "") + (k ? "a/" + k + ".html" : "?artista=" + enc(nombre)); };
const lugarArtista = a => [a.ciudad, a.pais && nombrePais(a.pais)].filter(Boolean).join(", ");
// N9.99 (W25): año de inicio según el tipo (grupo: formado; persona: nacimiento; otro tipo o sin tipo, MusicBrainz no aclara qué significa: no se dice)
function lineaOrigen(a, conAviso = false) {
  const partes = [], lug = lugarArtista(a);
  if (lug) {      // con ciudad, el lugar es un enlace a su búsqueda en OpenStreetMap (MusicBrainz no trae coordenadas: no se inventa un mapa)
    const txt = esc(t("artista.de", { lugar: lug }));
    partes.push(a.ciudad ? txt.replace(esc(lug), `<a class="a-enl a-lugar" data-enlace="mapa" href="https://www.openstreetmap.org/search?query=${enc(lug)}" target="_blank" rel="noopener" title="${esc(t("artista.mapa_tip"))}">${esc(lug)}</a>`) : txt);
  }
  if (a.inicio) {
    if (["Group", "Orchestra", "Choir"].includes(a.tipo)) partes.push(esc(t("artista.formado", { anio: a.inicio })));
    else if (a.tipo === "Person") partes.push(esc(t("artista.nacimiento", { anio: a.inicio })));
  }
  // N9.103-5.1: el final de la trayectoria (MusicBrainz): el año si lo hay; si solo dice que terminó, sin año
  const grupo = ["Group", "Orchestra", "Choir"].includes(a.tipo);
  if (a.fin) partes.push(esc(t(grupo ? "artista.fin_grupo" : a.tipo === "Person" ? "artista.fin_persona" : "artista.fin_otro", { anio: a.fin })));
  else if (a.disuelto) partes.push(esc(t(grupo ? "artista.fin_grupo_sin" : a.tipo === "Person" ? "artista.fin_persona_sin" : "artista.fin_otro_sin")));
  if (!partes.length && conAviso) return `<p class="a-origen a-sin-dato" data-seccion="a-sin-origen">${t("artista.sin_origen_dato")}</p>`;      // estado claro, no silencio
  return partes.length ? `<p class="a-origen">${partes.join(" · ")}</p>` : "";
}
// años de la discografía conocida: «1994–2026 · 48 lanzamientos» (lo que AllMusic llama años activos, sin inventar el final: MusicBrainz no lo trae)
const aniosDe = ds => ds.map(x => parseInt(x.a, 10)).filter(n => n > 1900 && n < 2200);
function lineaActividad(a) {
  const an = aniosDe(a.discografia || []);
  if (!an.length) return "";
  const d = Math.min(...an), h = Math.max(...an);
  return `<p class="a-activo" data-seccion="a-activo">${esc(t("artista.activo", { n: (a.discografia || []).length, rango: d === h ? String(d) : `${d}–${h}` }))}</p>`;
}
// N9.103-5.1: lo que el código ya recoge de cada artista y la página no enseñaba. Cada bloque sale solo si hay dato (nunca un título vacío ni «sin datos»).
const anosRel = x => x.d && x.h ? `${x.d}–${x.h}` : x.d ? `${x.d}–` : x.h ? `–${x.h}` : "";
function listaRel(clave, lista) {
  if (!Array.isArray(lista) || !lista.length) return "";
  return `<div class="a-rel" data-seccion="a-${clave}"><h3>${esc(t("artista." + clave))}</h3><ul class="a-gente">${lista.filter(x => x && x.n).map(x =>
    `<li>${x.m ? `<a class="a-enl" href="https://musicbrainz.org/artist/${enc(x.m)}" target="_blank" rel="noopener">${esc(x.n)}</a>` : esc(x.n)}${anosRel(x) ? ` <small>${esc(anosRel(x))}</small>` : ""}</li>`).join("")}</ul></div>`;
}
const oyentesArtista = a => a && a.lb > 0 ? ` · <span class="a-oyentes" title="${esc(t("artista.oyentes_tip"))}">${esc(t("artista.oyentes", { n: FMT.num.format(a.lb) }))}</span>` : "";
function fichaArtista(a) {
  if (!a) return "";
  const gen = (Array.isArray(a.genero) ? a.genero : []).filter(g => SUB[g]);
  const alias = (Array.isArray(a.alias) ? a.alias : []).filter(Boolean);
  const bio = typeof a.bio === "string" && a.bio.trim() ? a.bio.trim() : "";
  const url = typeof a.bio_url === "string" && /^https:\/\/[a-z-]+\.wikipedia\.org\//.test(a.bio_url) ? a.bio_url : "";
  const h = [
    bio ? `<div class="a-bio" data-seccion="a-bio"><p>${esc(bio)}</p><p class="aviso">${esc(t("artista.bio_fuente"))}${url ? ` <a href="${esc(url)}" target="_blank" rel="noopener">Wikipedia</a>` : " Wikipedia"} · CC BY-SA 4.0</p></div>` : "",
    gen.length ? `<div class="a-rel" data-seccion="a-genero"><h3>${esc(t("artista.genero"))}</h3><div class="chips">${gen.map(g => `<button class="chip chip-sm" data-filtro-sub="${esc(g)}">${esc(nombreSub(g))}</button>`).join("")}</div></div>` : "",
    listaRel("miembros", a.miembros), listaRel("miembro_de", a.miembro_de), listaRel("colaboraciones", a.colaboraciones),
    alias.length ? `<p class="a-alias" data-seccion="a-alias">${esc(t("artista.alias", { nombres: alias.join(", ") }))}</p>` : ""].join("");
  return h ? `<div class="a-ficha" data-seccion="a-ficha">${h}${a.miembros || a.miembro_de || a.colaboraciones ? `<p class="aviso">${esc(t("artista.rel_fuente"))}</p>` : ""}</div>` : "";
}
function tipoDisco(x) {
  const sec = x.sec || [];
  return sec.includes("Live") ? t("tipo.directo") : sec.includes("Compilation") ? t("tipo.recopilatorio")
    : x.tipo === "EP" ? "EP" : sec.length ? esc(sec[0]) : t("ficha.album");
}
// X31–X33: la discografía se filtra por tipo y se ordena. En los datos de MusicBrainz solo hay Álbum y EP (los singles no se piden),
// con «Live», «Compilation»… como secundarios; por eso no hay filtro de singles.
function claseDisco(x) {
  const sec = x.sec || [];
  return sec.includes("Live") ? "directo" : sec.includes("Compilation") ? "recopilatorio" : x.tipo === "EP" ? "ep" : sec.length ? "otro" : "album";
}
const TIPOS_DISCO = ["todos", "album", "ep", "directo", "recopilatorio"];
function ordenarDiscografia(ds, orden) {
  const nota = x => { const d = x.id ? POR_ID[x.id] : null; return d && d.nota != null ? d.nota : -1; };
  const anio = x => parseInt(x.a, 10) || 0;
  const fama = x => { const d = x.id ? POR_ID[x.id] : null; return d ? (d.fama || 0) + (d.listas?.length || 0) : -1; };
  const r = [...ds];
  if (orden === "antiguo") r.sort((a, b) => anio(a) - anio(b));
  else if (orden === "nota") r.sort((a, b) => nota(b) - nota(a) || anio(b) - anio(a));
  else if (orden === "popular") r.sort((a, b) => fama(b) - fama(a) || nota(b) - nota(a) || anio(b) - anio(a));   // N4.17: los que conocemos, por fama; el resto, por año
  else r.sort((a, b) => anio(b) - anio(a));
  return r;
}
// N9.99 (W25): lanzamientos por año (la «línea de tiempo» de AllMusic), con lo que ya trae la discografía de MusicBrainz; en acento los años con algún disco de Cara A
function lineaTiempo(a) {
  const ds = (a.discografia || []).filter(x => parseInt(x.a, 10) > 1900), an = aniosDe(ds);
  if (an.length < 5 || Math.max(...an) - Math.min(...an) < 2) return "";
  const d = Math.min(...an), h = Math.max(...an), n = {}, nuestro = {};
  for (const x of ds) { const y = parseInt(x.a, 10); n[y] = (n[y] || 0) + 1; if (x.id) nuestro[y] = true; }
  const max = Math.max(...Object.values(n)), pico = Object.keys(n).find(y => n[y] === max);
  const barras = []; for (let y = d; y <= h; y++) barras.push(`<i class="${nuestro[y] ? "nuestro" : ""}${n[y] ? "" : " vacio"}" style="height:${n[y] ? Math.max(8, Math.round(n[y] / max * 100)) : 0}%" title="${esc(t("artista.linea_barra", { anio: y, n: n[y] || 0 }))}"></i>`);
  return `<figure class="a-linea" data-seccion="a-linea"><figcaption>${t("artista.linea")}</figcaption>
    <div class="a-barras" role="img" aria-label="${esc(t("artista.linea_alt", { desde: d, hasta: h, n: max, anio: pico }))}">${barras.join("")}</div></figure>`;
}
const TOPE_MB = 100;      // MusicBrainz entrega como mucho 100 discos por artista
function htmlDiscografia(a, id, ocultar = new Set()) {
  const todos = (a.discografia || []).filter(x => !x.id || !ocultar.has(x.id));      // N9.88 (A7): los que ya salen como tarjeta no se repiten
  if (!todos.length) return "";
  const tipo = TIPOS_DISCO.includes(estado.discoTipo) ? estado.discoTipo : "todos", orden = estado.discoOrden || "nuevo";
  const hay = new Set(todos.map(claseDisco));
  const q = norm(estado.discoQ || "");           // N9.37: buscador dentro de la discografía (solo si hay más de 12 discos)
  const ds = ordenarDiscografia((tipo === "todos" ? todos : todos.filter(x => claseDisco(x) === tipo)).filter(x => !q || norm(x.t).includes(q)), orden);
  const n = estado.discografiaEntera === id ? ds.length : 12;
  const filas = ds.filter((x, k) => k < n || x.id);          // los discos de Cara A siempre se ven, aunque pasen del 12
  const controles = hay.size > 1 || todos.length > 1 ? `<div class="d-controles">
    <div class="chips" role="group" aria-label="${esc(t("artista.tipo_disco"))}">${TIPOS_DISCO.filter(k => k === "todos" || hay.has(k)).map(k =>
      `<button class="chip chip-sm${k === tipo ? " activo" : ""}" data-disco-tipo="${k}" aria-pressed="${k === tipo}">${t("dtipo." + k)} <span class="d-cuenta">${k === "todos" ? todos.length : todos.filter(x => claseDisco(x) === k).length}</span></button>`).join("")}</div>
    ${todos.length > 12 ? `<input type="search" class="d-buscar" data-disco-q placeholder="${esc(t("artista.buscar_disco"))}" aria-label="${esc(t("artista.buscar_disco"))}" value="${esc(estado.discoQ || "")}">` : ""}
    <label class="d-orden">${t("dorden.discografia")} <select data-disco-orden>${["nuevo", "antiguo", "nota", "popular"].map(k =>
      `<option value="${k}"${k === orden ? " selected" : ""}>${t("dorden." + k)}</option>`).join("")}</select></label></div>` : "";
  const vacio = !ds.length ? `<p class="vacio-disco" role="status">${t("artista.disco_nada", { q: estado.discoQ || t("dtipo." + tipo) })} <button class="chip chip-sm" data-disco-limpiar>${t("filtros.quitar_todo")}</button></p>` : "";
  return `<section class="bloque" data-seccion="discografia"><h2><span>${t("artista.discografia")}</span><span data-disco-n>${ds.length}</span></h2>
    ${lineaActividad(a)}${lineaTiempo(a)}${controles}${vacio}
    <ol class="discografia">${filas.map(x => { const d = x.id ? POR_ID[x.id] : null;       // N4.5: portada, año, reseñas y nota (solo de los discos que tenemos)
      return `<li${x.id ? ' class="nuestro"' : ""} data-clase="${claseDisco(x)}"${x.id ? ` data-id="${esc(x.id)}"` : ""}><span class="portada d-port">${d ? portadaHTML(d, false, "64px") : '<div class="vacia" aria-hidden="true"></div>'}</span><span class="d-anio">${x.a || "—"}</span>
      <span class="d-cuerpo">${x.id ? `<button class="enlace-filtro abre-ficha" data-id="${esc(x.id)}">${esc(x.t)}</button>` : x.rg ? `<a class="d-titulo d-ext" href="https://musicbrainz.org/release-group/${enc(x.rg)}" target="_blank" rel="noopener" aria-label="${esc(t("artista.ext_mb", { titulo: x.t }))}">${esc(x.t)}</a>` : `<span class="d-titulo">${esc(x.t)}</span>`}
      ${d && d.n_resenas ? `<small class="d-resenas">${t("resenas.n", { n: d.n_resenas })}</small>` : ""}
      ${d && d.listas?.length ? `<small class="d-listas">${t("d.en_listas", { n: d.listas.length })}</small>` : ""}</span>
      <span class="d-tipo">${tipoDisco(x)}</span><span class="d-nota">${d ? cajaNota(d) : ""}</span></li>`; }).join("")}</ol>
    ${ds.length > filas.length ? `<button class="mas" data-discografia="${esc(id)}">${t("artista.discografia_entera", { n: ds.length })}</button>` : ""}
    ${(a.discografia || []).length >= TOPE_MB && a.mbid ? `<p class="aviso d-tope">${t("artista.tope_mb", { n: TOPE_MB })} <a href="https://musicbrainz.org/artist/${enc(a.mbid)}" target="_blank" rel="noopener">${t("artista.tope_ver")}</a></p>` : ""}
    <p class="aviso">${t("artista.fuente_mb")}${filas.some(x => x.id) ? " " + t("artista.leyenda_punto") : ""}</p></section>`;
}
// N9-aparte (7-dic, mensaje 197): resumen de la ficha del artista con lo que ya tenemos (sin tocar la recogida)
// orden de los discos de un artista: más recientes (por defecto), mejor nota, o destacados primero
function ordenDiscosArtista(a, b) {
  const o = estado.artistaOrden || "fecha", f = b.fecha.localeCompare(a.fecha);
  if (o === "nota") return (b.nota ?? -1) - (a.nota ?? -1) || f;
  if (o === "destacados") return (!!b.destacado - !!a.destacado) || f;
  return f;
}
function resumenArtista(ds, homonimos) {
  const publ = ds.filter(d => d.fecha <= HOY), ultimo = [...publ].sort((a, b) => b.fecha.localeCompare(a.fecha))[0];
  const conNota = ds.filter(d => d.nota != null), mejor = [...conNota].sort((a, b) => b.nota - a.nota || (b.n_notas || 0) - (a.n_notas || 0))[0];
  const resenas = ds.reduce((x, d) => x + (d.n_resenas || 0), 0), enListas = ds.filter(d => d.listas?.length).length;
  const casilla = (k, v) => `<div><dt>${t("artista.res." + k)}</dt><dd>${v}</dd></div>`;
  const proximo = ds.filter(d => d.fecha > HOY).sort((a, b) => a.fecha.localeCompare(b.fecha))[0];      // N9.99: lo anunciado, a la vista arriba
  const abre = d => `<button class="enlace-filtro abre-ficha" data-id="${esc(d.id)}">${esc(d.titulo)}</button>`;
  const mismo = ultimo && mejor && ultimo.id === mejor.id;      // N9.11: si el último es también el mejor, una sola casilla (antes salía dos veces)
  const c = [mismo ? casilla("ultimo_mejor", `${abre(ultimo)}<small>${fechaLarga(ultimo.fecha, ultimo.fecha_exacta)} · ${t("artista.res.nota", { n: nota1(mejor.nota), r: mejor.n_notas || 0 })}</small>`)
    : ultimo && casilla("ultimo", `${abre(ultimo)}<small>${fechaLarga(ultimo.fecha, ultimo.fecha_exacta)}</small>`),
    !mismo && mejor && casilla("mejor", `${abre(mejor)}<small>${t("artista.res.nota", { n: nota1(mejor.nota), r: mejor.n_notas || 0 })}</small>`),
    proximo && casilla("proximo", `${abre(proximo)}<small>${fechaLarga(proximo.fecha, proximo.fecha_exacta)}</small>`),
    resenas && casilla("resenas", FMT.num.format(resenas)), enListas && casilla("listas", FMT.num.format(enListas))].filter(Boolean);      // N9.88 (A6): sin «Primer disco conocido» (la lista ordenada ya lo enseña)
  return c.length ? `<dl class="a-resumen">${c.join("")}</dl>` : "";
}
// N9.88 (A16): un solo aviso para lectores de pantalla (antes <main> entero era aria-live y anunciaba la página al repintar)
let ULTIMO_AVISO = "";
function anunciar(txt) { const e = $("#vivo"); if (!e || txt === ULTIMO_AVISO) return; ULTIMO_AVISO = txt; e.textContent = txt; }
// N9.88 (A1): repintar sin perder el foco: se recuerda el control (o el encabezado) y se devuelve tras pintar
const CONTROLES_FOCO = ["data-disco-tipo", "data-disco-orden", "data-artista-orden", "data-discografia", "data-disco-limpiar"];
function conFoco(fn) {
  const main = $("#contenido"), a = document.activeElement;
  let sel = null, i = 0, sec = -1;
  if (a && a !== document.body && main.contains(a)) {
    const k = CONTROLES_FOCO.find(c => a.hasAttribute(c));
    if (k) { const v = a.getAttribute(k); sel = v ? `[${k}="${CSS.escape(v)}"]` : `[${k}]`; i = [...main.querySelectorAll(sel)].indexOf(a); }
    else if (a.classList.contains("a-nombre")) sel = ".a-nombre";
    sec = a.closest("[data-seccion=discografia]") ? [...main.querySelectorAll("[data-seccion=discografia]")].indexOf(a.closest("[data-seccion=discografia]")) : -1;
  }
  fn();
  if (!sel) return;
  let el = [...main.querySelectorAll(sel)][Math.max(i, 0)];
  if (!el && sec >= 0) { el = main.querySelectorAll("[data-seccion=discografia] h2")[sec]; if (el) el.tabIndex = -1; }       // el control desapareció («ver todo»): al encabezado
  if (el) el.focus({ preventScroll: true });
}
// N9.88 (A9/A10): foto, fans y enlaces externos por artista (también con homónimos)
const inicialArtista = n => ([...String(n).trim().replace(/^the\s+/i, "")][0] || "?").toUpperCase();
const monogramaArtista = nombre => `<span class="a-mono" aria-hidden="true">${esc(inicialArtista(nombre))}</span>`;       // N9.99: sin foto (11 % de los artistas) o si no carga, la inicial en un círculo, nunca un hueco
const fotoArtista = (dz, nombre) => dz ? `<a class="a-foto" href="https://www.deezer.com/artist/${enc(dz.id)}" target="_blank" rel="noopener" title="${esc(t("artista.foto_tip"))}"><img src="https://api.deezer.com/artist/${enc(dz.id)}/image?size=big" alt="${esc(t("artista.foto_alt", { nombre }))}" width="144" height="144" referrerpolicy="no-referrer" data-ini="${esc(inicialArtista(nombre))}" onerror="const q=this.parentElement;q.removeAttribute('href');q.removeAttribute('title');q.className='a-mono';q.setAttribute('aria-hidden','true');q.textContent=this.dataset.ini"></a>` : monogramaArtista(nombre);
const fansArtista = dz => dz && dz.fans > 0 ? ` · <span class="a-fans" title="${esc(t("artista.fans_tip"))}">${t("artista.fans", { n: FMT.num.format(dz.fans) })}</span>` : "";
// N9.99: enlaces del artista: MusicBrainz, Bandcamp (si el dato llega), Deezer y el lugar en el mapa (búsqueda en OpenStreetMap: no hay coordenadas), más búsquedas en otras webs que abre la persona
function enlacesArtista(a, extra = "", nombre = "") {
  const l = [], ab = (k, href, txt, tip) => l.push(`<a class="a-enl" data-enlace="${k}" href="${esc(href)}" target="_blank" rel="noopener"${tip ? ` title="${esc(tip)}"` : ""}>${txt}</a>`);
  if (a && a.mbid) ab("musicbrainz", `https://musicbrainz.org/artist/${enc(a.mbid)}`, t("artista.en_mb"));
  if (a && typeof a.bandcamp === "string" && /^https:\/\/[^/]*bandcamp\.com/.test(a.bandcamp)) ab("bandcamp", a.bandcamp, t("artista.en_bc"));
  return l.length || extra ? `<p class="a-enlaces">${l.join("")}${extra}</p>` : "";
}
const OTRAS_WEBS = [["AllMusic", q => `https://www.allmusic.com/search/artists/${enc(q)}`], ["Rate Your Music", q => `https://rateyourmusic.com/search?searchterm=${enc(q)}&searchtype=a`],
  ["Album of the Year", q => `https://www.albumoftheyear.org/search/artists/?q=${enc(q)}`], ["Last.fm", q => `https://www.last.fm/search/artists?q=${enc(q)}`]];
const otrasWebs = (nombre, dz) => `<details class="a-otras" data-seccion="a-otras"><summary>${t("artista.otras_webs")}</summary><p class="aviso">${t("artista.otras_tip")}</p>
  <p class="a-enlaces">${dz && dz.id ? `<a class="a-enl" data-enlace="deezer" href="https://www.deezer.com/artist/${enc(dz.id)}" target="_blank" rel="noopener">${t("artista.en_deezer")}</a>` : ""}${OTRAS_WEBS.map(([n, f]) => `<a class="a-enl a-busca" data-enlace="${esc(n)}" href="${esc(f(nombre))}" target="_blank" rel="noopener">${esc(n)}</a>`).join("")}</p></details>`;
function pintarArtista(lista, main) {
  const ds = [...lista].sort((a, b) => b.fecha.localeCompare(a.fecha));
  const nombre = ds[0]?.artista || estado.artista;
  const info = ARTISTAS.get(claveArtista(nombre));
  if (info === undefined || info instanceof Promise) {          // se pinta ya y se completa al llegar sus datos
    VISTAS.espera = true; const turno = TURNO_PINTADO;
    datosArtista(nombre).then(() => { if (turno === TURNO_PINTADO && estado.artista) conFoco(pintar); });
  }
  const cargada = info !== undefined && !(info instanceof Promise);
  const homonimos = cargada && info ? info.artistas || [] : [];
  const cuenta = {};
  for (const d of ds) for (const s of d.subgeneros) cuenta[s] = (cuenta[s] || 0) + 1;
  const subs = Object.keys(cuenta).sort((a, b) => cuenta[b] - cuenta[a]).slice(0, 5);
  const notas = ds.filter(d => d.nota != null), media = notas.length ? notas.reduce((x, d) => x + d.nota, 0) / notas.length : null;
  const sellos = [...new Set(ds.map(d => d.sello).filter(Boolean))].slice(0, 3);
  const dzA = homonimos.length === 1 ? homonimos[0].dz : null;       // N9.35: artista de Deezer (seguidores y reproductor)
  const unico = homonimos.length === 1 ? homonimos[0] : null;
  const falloFicha = cargada && info === null;       // N9.99: el fichero no llegó (sin red): no es «sin MusicBrainz»
  const sinMbid = cargada && !falloFicha && !homonimos.some(a => (a.discografia || []).length);      // N9.88 (A3): artista sin ficha en MusicBrainz
  const avisar = `<a class="avisar-error" href="${esc(urlAvisoArtista(nombre))}" target="_blank" rel="noopener">${t("artista.avisar_error")}</a>`;
  let html = `<section class="artista-cab" data-seccion="artista"><div class="a-izq">${homonimos.length > 1 ? "" : fotoArtista(dzA, nombre)}
    <h1 class="a-nombre" tabindex="-1">${esc(nombre)}</h1>
    ${!cargada ? `<p class="a-origen a-cargando" aria-busy="true"><span class="sr">${t("artista.cargando_ficha")}</span></p>`
      : unico ? lineaOrigen(unico, true) : homonimos.length > 1 ? `<p class="a-origen">${t("artista.homonimos", { n: homonimos.length })}</p>` : ""}
    <p class="a-datos">${t("artista.n_cara_a", { n: ds.length })}${media != null ? ` · ${t("artista.nota_media", { n: nota1(media) })}` : ""}${sellos.length ? `<span class="a-sello"> · ${esc(sellos.join(", "))}</span>` : ""}${fansArtista(dzA)}${oyentesArtista(unico)}</p>
    ${subs.length ? `<div class="chips">${subs.map(s => `<button class="chip chip-sm" data-filtro-sub="${esc(s)}">${esc(nombreSub(s))}</button>`).join("")}</div>` : ""}
    <div class="a-acciones">${botonSeguir(nombre, "seguirArtista")}
      <button class="b-seguir b-compartir" id="aCompartir">${t("ficha.compartir")}</button></div>
    ${enlacesArtista(unico, avisar)}</div>
    <div class="a-der">${fichaArtista(unico)}${resumenArtista(ds, homonimos)}
    ${dzA ? `<div class="reproductor"><button class="b-escuchar" id="aEscuchar">${t("artista.escuchar_aqui")}</button></div>` : ""}</div></section>
    ${cargada && info && info.parecidos?.length ? `<div class="a-parecidos" data-seccion="a-parecidos"><p class="aviso">${t("artista.parecidos")}</p>
      <div class="chips">${info.parecidos.map(x => `<button class="chip chip-sm" data-ir-artista="${esc(x.n)}">${esc(x.n)}</button>`).join("")}</div>
      <p class="aviso">${t("artista.parecidos_fuente")}</p></div>` : ""}
    ${sinMbid ? `<p class="aviso a-sin-mb" data-seccion="a-sin-mb">${t("artista.sin_mbid")} <a href="https://musicbrainz.org/search?type=artist&query=${enc(nombre)}" target="_blank" rel="noopener">${t("artista.buscar_mb")}</a></p>` : ""}
    ${falloFicha ? `<p class="aviso a-sin-mb" data-seccion="a-ficha-error" role="status">${t("artista.ficha_error")} <button class="chip chip-sm" data-reintentar-ficha>${t("estado.reintentar")}</button></p>` : ""}`;
  const bloque = (titulo, lista2, clave, omitir = new Set()) => {
    const prox = lista2.filter(d => d.fecha > HOY), publ = lista2.filter(d => d.fecha <= HOY && !omitir.has(d.id));      // N9.88 (A7): los de la discografía no se repiten
    let h = "";
    if (prox.length) h += `<section class="semana" data-seccion="${clave}-proximos"><h2><span>${titulo ? esc(titulo) + " · " : ""}${t("inicio.proximos")}</span><span>${prox.length}</span></h2>
      <div class="rejilla">${prox.reverse().map(tarjeta).join("")}</div></section>`;
    if (publ.length) publ.sort(ordenDiscosArtista);
    if (publ.length) h += `<section class="semana" data-seccion="${clave}-discos"><h2><span>${titulo ? esc(titulo) + " · " : ""}${t("artista.discos")}</span><span>${publ.length}</span></h2>
      ${publ.length >= 3 ? `<label class="d-orden a-orden">${t("dorden.cara_a")} <select data-artista-orden>${["fecha", "nota", "destacados"].map(k =>
        `<option value="${k}"${k === (estado.artistaOrden || "fecha") ? " selected" : ""}>${t("aorden." + k)}</option>`).join("")}</select></label>` : ""}
      <div class="rejilla">${publ.map(tarjeta).join("")}</div></section>`;
    return h;
  };
  const idsProx = lista2 => new Set(lista2.filter(d => d.fecha > HOY).map(d => d.id));
  const idsDisc = a => new Set((a.discografia || []).filter(x => x.id).map(x => x.id));
  if (homonimos.length > 1) {        // cada homónimo con su origen, su foto, sus discos y su discografía
    const usados = new Set();
    homonimos.forEach((a, i) => {
      const suyos = ds.filter(d => a.discos.includes(d.id)); suyos.forEach(d => usados.add(d.id));
      html += `<div class="homonimo" data-seccion="homonimo">${fotoArtista(a.dz, nombre)}<h2 class="h-nombre">${esc(nombre)} <small>${esc(lugarArtista(a) || t("artista.sin_origen"))}</small></h2>
        ${lineaOrigen(a, true)}${a.dz && a.dz.fans > 0 || a.lb > 0 ? `<p class="a-datos">${(fansArtista(a.dz) + oyentesArtista(a)).replace(/^ · /, "")}</p>` : ""}${fichaArtista(a)}${enlacesArtista(a)}${bloque("", suyos, "artista", idsDisc(a))}${htmlDiscografia(a, a.mbid, idsProx(suyos))}</div>`;
    });
    const otros = ds.filter(d => !usados.has(d.id));
    if (otros.length) html += `<div class="homonimo"><h2 class="h-nombre">${t("artista.otros_mismo_nombre")}</h2>${bloque("", otros, "artista")}</div>`;
  } else {
    html += bloque("", ds, "artista", unico ? idsDisc(unico) : new Set());
    if (unico) html += htmlDiscografia(unico, unico.mbid, idsProx(ds));
  }
  html += otrasWebs(nombre, dzA);      // N9.99: al final de la página (en la cabecera del móvil no cabe)
  main.innerHTML = html; pintarMeses();
  anunciar(main.querySelector(".vacio-disco") ? main.querySelector(".vacio-disco").textContent.trim() : t("artista.n_cara_a", { n: ds.length }) + (estado.discoQ || estado.discoTipo !== "todos" ? " · " + [...main.querySelectorAll("[data-disco-n]")].map(e => e.textContent).join(" + ") : ""));
  if (FOCO_NOMBRE) { FOCO_NOMBRE = false; const h = $(".a-nombre", main); if (h) h.focus({ preventScroll: true }); }
  const aEsc = $("#aEscuchar", main);       // N9.36: reproductor de Deezer con las canciones más escuchadas del artista (se carga al pulsar)
  if (aEsc) aEsc.onclick = () => { aEsc.outerHTML = `<iframe title="${esc(t("artista.reproductor"))}" src="https://widget.deezer.com/widget/auto/artist/${enc(dzA.id)}/top_tracks" allow="encrypted-media; clipboard-write"></iframe>`; };
  $("#aCompartir", main).onclick = () => compartir(nombre, nombre, urlArtistaEstatica(nombre));   // N9.33 / N9.97: la página estática a/<clave>.html (título y vista previa propios; ella pasa a ?artista=)
  main.querySelectorAll("[data-reintentar-ficha]").forEach(b => { b.onclick = () => { ARTISTAS.delete(claveArtista(nombre)); conFoco(pintar); }; });
  main.querySelectorAll("[data-ir-artista]").forEach(b => { b.onclick = () => { irArtista(b.dataset.irArtista); window.scrollTo({ top: 0 }); }; });
  main.querySelectorAll("[data-artista-orden]").forEach(x => { x.onchange = () => { estado.artistaOrden = x.value; conFoco(pintar); }; });
  main.querySelectorAll(".artista-cab [data-filtro-sub]").forEach(b => { b.onclick = () => {
    Object.assign(estado, { artista: "", subs: new Set([b.dataset.filtroSub]), desde: "", tandas: 1 }); actualizar(); window.scrollTo({ top: 0 }); }; });
  const repintar = () => { escribirURL(); conFoco(pintar); };      // N9.88 (A1/A11): el foco vuelve al control y la dirección guarda el filtro
  main.querySelectorAll("[data-disco-tipo]").forEach(b => { b.onclick = () => { estado.discoTipo = b.dataset.discoTipo; repintar(); }; });
  main.querySelectorAll("[data-disco-q]").forEach(i => { i.oninput = () => { estado.discoQ = i.value; escribirURL(); pintar();
    const n = main.querySelector("[data-disco-q]"); if (n) { n.focus(); n.setSelectionRange(n.value.length, n.value.length); } }; });
  main.querySelectorAll("[data-disco-orden]").forEach(s => { s.onchange = () => { estado.discoOrden = s.value; repintar(); }; });
  main.querySelectorAll("[data-discografia]").forEach(b => { b.onclick = () => { estado.discografiaEntera = b.dataset.discografia; repintar(); }; });
  main.querySelectorAll("[data-disco-limpiar]").forEach(b => { b.onclick = () => { estado.discoQ = ""; estado.discoTipo = "todos"; escribirURL(); pintar(); const c = $("[data-disco-tipo=todos]", main); if (c) c.focus({ preventScroll: true }); }; });
}

// X14: «Esta semana» solo si de verdad es la semana de hoy (con el reloj del móvil, no con la fecha de los datos:
// los datos se recogen los sábados y el viernes siguiente esa semana ya es «la pasada»).
function tituloSemana(k) {
  const hoyReal = new Date().toISOString().slice(0, 10), estaSemana = lunes(hoyReal);
  const pasada = comoFecha(estaSemana); pasada.setUTCDate(pasada.getUTCDate() - 7);
  return k === estaSemana ? t("inicio.esta_semana") : k === pasada.toISOString().slice(0, 10) ? t("inicio.semana_pasada")
    : t("inicio.semana_del", { fecha: fechaLarga(k) });
}
// R42 (4-dic): los discos más conocidos primero. Por puntos (la fama en quintiles: seguidores y oyentes del artista,
// reseñas, listas, Wikipedia); dentro de cada nivel, con portada antes y por fama. Debe coincidir con
// scraper/web.py (_orden_semana): las primeras tarjetas ya vienen escritas en la página.
const LIGERA = /^img\/|dzcdn\.net|coverartarchive\.org|bcbits\.com|mzstatic\.com/;
function ordenFama(ds) {
  return ds.sort((a, b) => (b.interes || 0) - (a.interes || 0) || (!!b.portada - !!a.portada) || (b.fama || 0) - (a.fama || 0)
    || (LIGERA.test(b.portada || "") - LIGERA.test(a.portada || "")) || b.n_resenas - a.n_resenas || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));   // el id desempata igual que en scraper/web.py (_orden_semana)
}
// Rejilla de una semana o un día: los conocidos a la vista y los poco conocidos (1–2 puntos) plegados detrás de un
// botón, para que no tapen a los importantes. Si casi todos son poco conocidos, se enseñan al menos MIN_VISIBLES.
const MIN_VISIBLES = 8;
function rejillaFama(ds) {
  const n = Math.max(MIN_VISIBLES, ds.filter(d => (d.interes || 0) >= 3).length);
  const vis = ds.slice(0, n), resto = ds.slice(n);
  return `<div class="rejilla">${vis.map(tarjeta).join("")}</div>` + (resto.length
    ? `<button class="mas menos-conocidos" aria-expanded="false">${t("inicio.menos_conocidos", { n: resto.length })}</button>
       <div class="rejilla" hidden><template>${resto.map(tarjeta).join("")}</template></div>` : "");
}

function conectarMas() {
  const mas = $("#mas");
  if (mas) mas.onclick = () => { estado.tandas++; if (mas.hasAttribute("data-resto") && RESTO_PENDIENTE) cargarResto().then(() => pintar()); else pintar(); };      // portada: las semanas anteriores esperan al resto (N9.102-4.9)
  // carga continua: al acercarse el botón "Ver más", se pinta la tanda siguiente (el botón sigue para teclado)
  observadorMas?.disconnect();
  if (mas && "IntersectionObserver" in window) {
    observadorMas = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { observadorMas.disconnect(); mas.click(); } },
      { rootMargin: "600px 0px" });
    observadorMas.observe(mas);
  }
  const masProx = $("#masProx");
  if (masProx) masProx.onclick = () => { estado.verProximos = true; pintar(); };
}

// Tabla de todos los lanzamientos (E9, como AllMusic): ordenable por fecha, artista, disco, sello, género y nota.
const COLUMNAS = [["fecha", d => d.fecha], ["artista", d => norm(d.artista)], ["disco", d => norm(d.titulo)],
  ["sello", d => norm(d.sello || "")], ["genero", d => norm(d.subgeneros.length ? nombreSub(d.subgeneros[0]) : "")], ["nota", d => d.nota ?? -1],
  ["resenas", d => d.n_resenas || 0], ["pais", d => norm(d.pais ? nombrePais(d.pais) : "")]];
function pintarTabla(lista, main) {
  const { campo = "fecha", dir = "desc" } = estado.tabla || {};
  const clave = Object.fromEntries(COLUMNAS)[campo];
  const orden = [...lista].sort((a, b) => { const x = clave(a), y = clave(b);
    if (campo === "fecha" && dir === "desc" && (a.fecha > HOY) !== (b.fecha > HOY)) return a.fecha > HOY ? 1 : -1;      // N9.56: lo anunciado, después de lo publicado
    if (campo === "fecha" && dir === "desc" && a.fecha > HOY) return a.fecha < b.fecha ? -1 : 1;
    return (x < y ? -1 : x > y ? 1 : 0) * (dir === "asc" ? 1 : -1) || b.fecha.localeCompare(a.fecha); });
  const vis = orden.slice(0, estado.tandas * 100);
  const cab = COLUMNAS.map(([c]) => `<th scope="col" aria-sort="${c === campo ? (dir === "asc" ? "ascending" : "descending") : "none"}">
      <button data-col="${c}">${t("tabla." + c)}${c === campo ? (dir === "asc" ? " ▲" : " ▼") : ""}</button></th>`).join("");
  const filas = vis.map(d => `<tr><td class="t-fecha">${d.fecha.startsWith(HOY.slice(0, 4)) ? fechaCorta(d.fecha) : fechaLarga(d.fecha)}</td><td title="${esc(d.artista)}">${esc(d.artista)}</td>
      <td><button class="abre-ficha enlace-filtro" data-id="${esc(d.id)}" title="${esc(d.titulo)}">${esc(d.titulo)}</button></td>
      <td title="${esc(d.sello || "")}">${esc(d.sello || "")}</td><td>${esc(d.subgeneros.length ? nombreSub(d.subgeneros[0]) : "")}</td>
      <td>${cajaNota(d)}</td><td class="t-num">${d.n_resenas || ""}</td><td>${esc(d.pais ? nombrePais(d.pais) : "")}</td></tr>`).join("");
  main.innerHTML = `<section class="semana" data-seccion="tabla"><h2><span>${t("vista.tabla")}</span><span>${t("discos.n", { n: orden.length })}</span></h2>
    <div class="tabla-caja"><table class="tabla-discos"><thead><tr>${cab}</tr></thead><tbody>${filas}</tbody></table></div>
    ${orden.length > vis.length ? `<button class="mas" id="mas">${t("comun.ver_mas")}</button>` : ""}</section>`;
  main.querySelector("thead").onclick = e => {
    const b = e.target.closest("button[data-col]"); if (!b) return;
    const c = b.dataset.col;
    estado.tabla = { campo: c, dir: c === campo ? (dir === "asc" ? "desc" : "asc") : (["fecha", "nota", "resenas"].includes(c) ? "desc" : "asc") };
    estado.tandas = 1; pintar();
  };
  const mas = $("#mas"); if (mas) mas.onclick = () => { estado.tandas++; pintar(); };
  pintarMeses();
}

// Calendario de salidas: un mes por bloque (lunes a domingo); cada día con su número de discos y
// una portada. Al tocar un día se muestran sus discos debajo. Por defecto, el mes en curso.
function pintarCalendario(lista, main) {
  // N4.23: pestañas «Calendario» y «Muy esperados» (los próximos lanzamientos más conocidos, de más a menos fama)
  const vista = estado.vistaProx === "esperados" ? "esperados" : "calendario";
  const pestanas = `<div class="pestanas-listas pestanas-prox" role="tablist" aria-label="${t("prox.vistas")}">${["calendario", "esperados"].map(k =>
    `<button role="tab" data-vista-prox="${k}" aria-selected="${k === vista}">${t(k === "esperados" ? "prox.esperados_corto" : "prox.calendario")}</button>`).join("")}</div>`;
  if (vista === "esperados") {
    const prox = ordenFama(lista.filter(d => d.fecha > HOY)).slice(0, 30);
    main.innerHTML = `${pestanas}<section class="semana" data-seccion="esperados"><h2><span>${t("prox.esperados")}</span><span>${prox.length}</span></h2>
      ${prox.length ? `<div class="rejilla">${prox.map(tarjeta).join("")}</div>` : `<p class="estado">${t("estado.sin_resultados")}</p>`}</section>`;
    main.querySelectorAll("[data-vista-prox]").forEach(b => { b.onclick = () => { estado.vistaProx = b.dataset.vistaProx; pintar(); }; });
    return;
  }
  const porDia = new Map();
  for (const d of lista) { if (!porDia.has(d.fecha)) porDia.set(d.fecha, []); porDia.get(d.fecha).push(d); }
  const meses = [...new Set(lista.map(d => d.fecha.slice(0, 7)))].sort();
  if (!estado.mesCal || !meses.includes(estado.mesCal)) estado.mesCal = meses.includes(HOY.slice(0, 7)) ? HOY.slice(0, 7) : meses[meses.length - 1];
  const mes = estado.mesCal, [y, m] = mes.split("-").map(Number);
  const primero = new Date(Date.UTC(y, m - 1, 1)), dias = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const hueco = (primero.getUTCDay() + 6) % 7;                 // lunes = 0
  const i = meses.indexOf(mes);
  let celdas = "";
  for (let k = 0; k < hueco; k++) celdas += `<div class="cal-dia vacio" aria-hidden="true"></div>`;
  for (let dia = 1; dia <= dias; dia++) {
    const f = `${mes}-${String(dia).padStart(2, "0")}`, ds = porDia.get(f) || [];
    const portada = ds.find(d => d.portada)?.portada;
    celdas += ds.length
      ? `<button class="cal-dia${f === HOY ? " hoy" : ""}${f === estado.diaCal ? " activo" : ""}" data-dia="${f}" aria-label="${esc(t("cal.dia", { dia, n: ds.length }))}">
          ${portada ? `<img src="${esc(portada)}" alt="" loading="lazy" onerror="this.remove()">` : ""}<span class="n">${dia}</span><b>${ds.length}</b></button>`
      : `<div class="cal-dia${f === HOY ? " hoy" : ""}"><span class="n">${dia}</span></div>`;
  }
  const delDia = estado.diaCal?.startsWith(mes) ? (porDia.get(estado.diaCal) || []) : [];
  main.innerHTML = `${pestanas}<section class="semana calendario"><h2>
      <button class="cal-nav" id="calAnt" ${i <= 0 ? "disabled" : ""} aria-label="${t("cal.anterior")}">‹</button>
      <span>${FMT.mesAnio.format(comoFecha(mes + "-01"))}</span>
      <button class="cal-nav" id="calSig" ${i >= meses.length - 1 ? "disabled" : ""} aria-label="${t("cal.siguiente")}">›</button></h2>
      <div class="cal-cab">${[1, 2, 3, 4, 5, 6, 7].map(k => `<span>${FMT.diaSemana.format(new Date(Date.UTC(2024, 0, k)))}</span>`).join("")}</div>
      <div class="cal-rejilla">${celdas}</div></section>
    ${delDia.length ? `<section class="semana"><h2><span>${fechaLarga(estado.diaCal)}</span><span>${delDia.length}</span></h2>
      <div class="rejilla">${delDia.map(tarjeta).join("")}</div></section>` : `<p class="aviso">${t("cal.toca_dia")}</p>`}`;
  main.querySelectorAll("[data-vista-prox]").forEach(b => { b.onclick = () => { estado.vistaProx = b.dataset.vistaProx; pintar(); }; });
  $("#calAnt").onclick = () => { estado.mesCal = meses[i - 1]; pintar(); };
  $("#calSig").onclick = () => { estado.mesCal = meses[i + 1]; pintar(); };
  main.querySelectorAll("[data-dia]").forEach(b => { b.onclick = () => { estado.diaCal = b.dataset.dia; pintar(); }; });
  pintarMeses();
}

// Año de "Lo mejor" por defecto: el año en curso (no el que viene, que aún no tiene reseñas).
function anioPorDefecto() {
  return DATOS.mejores?.[HOY.slice(0, 4)] ? HOY.slice(0, 4) : Object.keys(DATOS.mejores || {}).sort().reverse()[0] || HOY.slice(0, 4);
}

// "Imprescindible" (F7, como los must-hear de AOTY): nota media alta con un mínimo de reseñas (data/config.yaml).
function imprescindible(d) {
  const r = DATOS.imprescindible || { nota: 8, resenas: 3 };
  return d.nota != null && d.nota >= r.nota && d.n_notas >= r.resenas;
}
const ETIQUETA_IMPRESCINDIBLE = () => `<span class="imprescindible">${t("mejores.imprescindible")}</span>`;

// N4.6 (como el «#69 de 2026» de RYM): el puesto del disco en «Lo mejor» de su año, con el mismo orden que esa lista.
function puestoAnio(d) {
  if (d._detalle && "puesto_anio" in d) return d.puesto_anio;      // N9.80: el puesto ya viene en el detalle del disco (scraper.web.puestos_del_anio)
  if (d._detalle && DATOS.puesto_en_detalle) return 0;                // y si no viene, es que no está entre los primeros del año
  const anio = d.fecha.slice(0, 4), max = (DATOS.ranking_max || { anio: 100 }).anio;
  if (!(d.puntos > 0) || !anioCargado(anio)) return 0;
  const orden = DATOS.discos.filter(x => x.fecha.startsWith(anio)).sort((a, b) => b.puntos - a.puntos || b.fecha.localeCompare(a.fecha));
  const i = orden.findIndex(x => x.id === d.id);
  return i >= 0 && i < max ? i + 1 : 0;
}

// Fila del ranking (F1, estilo AOTY): puesto, portada, título y artista, fecha y estilo, nota y nº de reseñas.
function filaRanking(d, i) {
  const estilo = d.subgeneros.slice(0, 2).map(nombreSub).join(" · ");
  return `<li><button class="abre-ficha ranking-disco" data-id="${esc(d.id)}">
    <span class="puesto">${i + 1}</span><div class="portada">${portadaHTML(d, false, "(min-width: 760px) 80px, 64px")}</div>
    <span class="r-texto"><b class="r-titulo">${esc(d.titulo)}</b><span class="r-artista">${esc(d.artista)}</span>
      <span class="r-meta">${fechaCorta(d.fecha)}${estilo ? " · " + esc(estilo) : ""}</span>
      ${imprescindible(d) ? ETIQUETA_IMPRESCINDIBLE() : ""}</span>
    <span class="r-nota">${cajaNota(d)}<small>${d.n_notas ? t("resenas.n", { n: d.n_notas }) : t("resenas.n", { n: d.n_resenas })}</small>
      ${d.listas?.length ? `<small>${t("mejores.en_listas", { n: d.listas.length })}</small>` : ""}</span>
  </button></li>`;
}

// Lo mejor del año, de un mes o de la semana (F1, F3): por puntos (nota ponderada, listas, reseñas, fuentes).
function pintarRanking(lista, main) {
  const max = DATOS.ranking_max || { anio: 100, mes: 50, semana: 20 };
  const meses = [...new Set(lista.filter(d => d.fecha <= HOY).map(d => d.fecha.slice(0, 7)))].sort();
  if (estado.periodo === "mes" && !meses.includes(estado.mesRanking))
    estado.mesRanking = meses.includes(HOY.slice(0, 7)) ? HOY.slice(0, 7) : meses[meses.length - 1] || "";
  const semana = lunes([...lista].filter(d => d.fecha <= HOY).map(d => d.fecha).sort().pop() || HOY);
  let ds = lista, titulo = t("mejores.titulo", { anio: String(estado.anio) });
  if (estado.periodo === "mes") {
    ds = lista.filter(d => d.fecha.startsWith(estado.mesRanking));
    titulo = t("mejores.titulo_mes", { mes: FMT.mesAnio.format(comoFecha(estado.mesRanking + "-01")) });
  } else if (estado.periodo === "semana") {
    ds = lista.filter(d => d.fecha >= semana && d.fecha <= finSemana(semana));
    titulo = t("mejores.titulo_semana", { fecha: fechaLarga(semana) });
  }
  // en un periodo corto solo cuentan los discos con alguna reseña o lista (si no, el orden no dice nada)
  let orden = ds.filter(d => estado.periodo === "anio" || d.n_resenas || d.listas?.length)
    .sort((a, b) => b.puntos - a.puntos || b.fecha.localeCompare(a.fecha));
  if (estado.unoPorArtista) {          // F6 (como RYM): solo el mejor disco de cada artista
    const vistos = new Set(); orden = orden.filter(d => { const k = norm(d.artista); if (vistos.has(k)) return false; vistos.add(k); return true; });
  }
  orden = orden.slice(0, max[estado.periodo] || 50);
  const r = DATOS.imprescindible || { nota: 8, resenas: 3 };
  const boton = (p, txt) => `<button data-periodo="${p}" aria-pressed="${estado.periodo === p}">${txt}</button>`;
  const selAnio = selectorAnio();
  main.innerHTML = `<section class="semana" data-seccion="ranking"><h2><span>${esc(titulo)}</span><span>${t("mejores.top", { n: orden.length })}</span></h2>
    <div class="periodos" role="group" aria-label="${t("mejores.periodo")}">
      ${selAnio}${boton("anio", t("mejores.anio"))}${boton("mes", t("mejores.mes"))}${boton("semana", t("mejores.semana"))}
      ${estado.periodo === "mes" ? `<label class="orden"><span class="sr">${t("mejores.mes")}</span><select id="mesRanking">${meses.slice().reverse().map(m =>
        `<option value="${m}"${m === estado.mesRanking ? " selected" : ""}>${esc(FMT.mesAnio.format(comoFecha(m + "-01")))}</option>`).join("")}</select></label>` : ""}
    </div>
    <label class="con-resenas"><input type="checkbox" id="unoPorArtista"${estado.unoPorArtista ? " checked" : ""}> <span>${t("mejores.uno_por_artista")}</span></label>
    <p class="aviso">${t("mejores.orden")} ${t("mejores.imprescindible_def", { nota: nota1(r.nota), n: r.resenas })}</p>
    ${orden.length ? `<ol class="ranking-lista">${orden.map(filaRanking).join("")}</ol>` : `<p class="estado">${t("mejores.sin_discos")}</p>`}</section>`;
  main.insertAdjacentHTML("beforeend", seccionListasAnuales());
  main.insertAdjacentHTML("beforeend", seccionTalDia());
  main.querySelector(".periodos").onclick = e => {
    const b = e.target.closest("button[data-periodo]"); if (!b) return;
    estado.periodo = b.dataset.periodo; actualizar();
  };
  const sel = main.querySelector("#mesRanking");
  if (sel) sel.onchange = () => { estado.mesRanking = sel.value; actualizar(); };
  main.querySelector("#unoPorArtista").onchange = e => { estado.unoPorArtista = e.target.checked; actualizar(); };
}

// F8 «Tal día como hoy»: discos de años anteriores publicados el mismo día y mes que hoy (los mejor puntuados primero)
function discosDeHoy(discos, hoy, max = 8) {
  const md = hoy.slice(5), anio = hoy.slice(0, 4);
  return discos.filter(d => d.fecha.slice(5) === md && d.fecha.slice(0, 4) < anio && d.fecha_exacta !== false)
    .sort((a, b) => b.puntos - a.puntos || b.fecha.localeCompare(a.fecha)).slice(0, max);
}
function seccionTalDia() {
  const l = discosDeHoy(DATOS.discos, HOY);
  if (!l.length) return "";
  return `<section class="semana" data-seccion="tal-dia"><h2><span>${t("hoy.titulo")}</span><span>${l.length}</span></h2>
    <ul class="mini-tarjetas">${l.map(x => `<li><button class="mini" data-abrir="${esc(x.id)}">
      <div class="portada">${portadaHTML(x, false, "112px")}</div><span class="m-titulo">${esc(x.artista)} – ${esc(x.titulo)}</span><span class="m-fecha">${fechaLarga(x.fecha, x.fecha_exacta)}</span></button></li>`).join("")}</ul></section>`;
}

// X28: las listas de fin de año completas (una por medio, con sus discos) en «Lo mejor», para cualquier año
// N4.20: «logo» de cada medio sin descargar nada: un monograma con su inicial y un color fijo sacado de su nombre
function medioDeLista(nombre) { return String(nombre).split(/\s+[–-]\s+|:\s/)[0].trim(); }
function logoMedio(nombre) {
  const m = medioDeLista(nombre); let h = 0; for (const c of m) h = (h * 31 + c.codePointAt(0)) % 360;
  const letras = (m.match(/[\p{L}\p{N}]+/gu) || [m]).slice(0, 2).map(w => w[0]).join("").toUpperCase();
  return `<span class="logo-medio" style="--h:${h}" aria-hidden="true">${esc(letras)}</span>`;
}
function seccionListasAnuales() {
  const n = DATOS.mejores?.[estado.anio]?.n_listas;
  if (!n) return "";
  // N4.19: pestañas con cada año que tiene listas; cambiar de pestaña cambia las listas que se enseñan
  const anios = Object.entries(DATOS.mejores || {}).filter(([, v]) => v.n_listas).map(([a]) => a).sort().reverse();
  const pestanas = anios.length > 1 ? `<div class="pestanas-listas" role="tablist" aria-label="${t("listas.anios")}">${anios.map(a =>
    `<button role="tab" data-anio-listas="${a}" aria-selected="${a === String(estado.anio)}">${a}</button>`).join("")}</div>` : "";
  return `<section class="bloque" data-seccion="listas-anuales"><h2><span class="lista-titulo">${t("listas.titulo", { anio: String(estado.anio) })}</span><span class="lista-n">${n}</span></h2>
    ${pestanas}<p class="aviso">${t("listas.aviso")}</p>
    <button class="mas" id="verListas" data-anio="${esc(estado.anio)}">${t("listas.ver", { n })}</button><div id="listasAnuales"></div></section>`;
}
async function mostrarListasAnuales(anio) {
  const caja = $("#listasAnuales"); if (!caja) return;
  const sec = caja.closest("section"), n = DATOS.mejores?.[anio]?.n_listas || "";
  $("#verListas").hidden = true; caja.innerHTML = `<p class="estado">${t("estado.cargando")}</p>`;
  sec.querySelectorAll("[data-anio-listas]").forEach(b => b.setAttribute("aria-selected", String(b.dataset.anioListas === String(anio))));
  $(".lista-titulo", sec).textContent = t("listas.titulo", { anio: String(anio) }); $(".lista-n", sec).textContent = n;
  sec.dataset.anioMostrado = anio;
  const ls = await fetch(`data/listas/${anio}.json`).then(r => r.ok ? r.json() : []).catch(() => []);
  if (sec.dataset.anioMostrado !== String(anio)) return;       // se pulsó otro año mientras llegaba este
  caja.innerHTML = ls.map(l => `<details class="lista-anual"><summary>${logoMedio(l.n)}<b>${esc(l.n)}</b> <span>${t("discos.n", { n: l.d.length })}</span></summary>
    <${l.o ? "ol" : "ul class=\"sin-numero\""}>${l.d.map(([a, ti]) => `<li><button class="enlace-filtro" data-buscar="${esc(a + " " + ti)}">${esc(a)}</button> – ${esc(ti)}</li>`).join("")}</${l.o ? "ol" : "ul"}></details>`).join("")
    || `<p class="estado">${t("estado.sin_resultados")}</p>`;
}

// W9: el año de «Lo mejor», en su propia cabecera (antes en la de la web, junto al orden)
function selectorAnio() {
  const anios = Object.keys(DATOS.mejores || {}).sort().reverse();
  return `<label class="orden anio-mejor"><span class="sr">${t("orden.anio")}</span><select id="anio">${anios.map(a =>
    `<option${a === String(estado.anio) ? " selected" : ""}>${a}</option>`).join("")}</select></label>`;
}
function pintarMejores(lista, main) {
  const info = DATOS.mejores?.[estado.anio] || {};
  pintarMeses();
  if (info.tipo === "discos") { pintarRanking(lista, main); return; }
  if (info.tipo === "listas" && !info.lista) {
    main.innerHTML = `<p class="estado">${t("estado.cargando")}</p>`; VISTAS.espera = true;
    fetch(`data/mejores/${estado.anio}.json`).then(r => r.ok ? r.json() : []).catch(() => [])
      .then(l => { info.lista = l; if (estado.orden === "mejor") pintar(); });
    return;
  }
  const filas = (info.lista || []).filter(e => estado.familia === "todas" || (e.familias || []).includes(estado.familia))
    .filter(e => !estado.q || norm(`${e.artista} ${e.titulo}`).includes(norm(estado.q)));
  main.innerHTML = `<section class="semana"><h2><span>${t("mejores.titulo", { anio: String(estado.anio) })}</span><span>${filas.length}</span></h2>
    <div class="periodos">${selectorAnio()}</div>
    <p class="aviso">${t("mejores.listas")}</p>
    <ol class="ranking">${filas.map(e => `<li><b>${esc(e.artista)}</b> – ${esc(e.titulo)}
      <span class="aviso">${esc(e.listas.join(" · "))}</span>
      <a class="busqueda" href="https://www.albumoftheyear.org/search/albums/?q=${enc(e.artista + " " + e.titulo)}" target="_blank" rel="noopener">AOTY ${ICO_BUSCAR}</a></li>`).join("")}</ol></section>`;
  main.insertAdjacentHTML("beforeend", seccionListasAnuales());
}

// U4: buscar un subgénero por su nombre (o su clave) dentro del panel: se ocultan los demás y los grupos vacíos
function filtrarSubs() {
  const q = norm($("#buscaSub").value.trim()), caja = $("#subgeneros");
  caja.querySelectorAll(".chip-grupo").forEach(c => { const b = c.querySelector("[data-s]");
    c.hidden = !!q && !norm(b.textContent).includes(q) && !norm(b.dataset.s).includes(q); });
  caja.querySelectorAll(".grupo").forEach(g => { g.hidden = !!q && !g.querySelector(".chip-grupo:not([hidden])"); });
  caja.querySelectorAll(".fam-titulo").forEach(f => { let x = f.nextElementSibling, alguno = false;
    while (x && !x.classList.contains("fam-titulo")) { if (x.classList.contains("grupo") && !x.hidden) alguno = true; x = x.nextElementSibling; }
    f.hidden = !!q && !alguno; });
  $("#subNada").hidden = !q || !!caja.querySelector(".chip-grupo:not([hidden])");
}

// U9: sugerencias de artistas y discos mientras se escribe en el buscador (teclado: flechas, Intro y Esc)
function sugerir(texto) {
  const ul = $("#sugerencias"), q = norm(texto.trim());
  if (q.length < 2) { cerrarSugerencias(); return; }
  const primero = x => norm(x).startsWith(q) || norm(x).includes(" " + q) ? 0 : 1;
  const artistas = new Map();
  for (const d of DATOS.discos) if (normArtista(d).includes(q)) artistas.set(d.artista, (artistas.get(d.artista) || 0) + 1);
  const arts = [...artistas].sort((a, b) => primero(a[0]) - primero(b[0]) || b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 4);
  const discos = DATOS.discos.filter(d => (d._nt ??= norm(d.titulo)).includes(q))
    .sort((a, b) => primero(a.titulo) - primero(b.titulo) || b.puntos - a.puntos).slice(0, 8 - arts.length);
  if (!arts.length && !discos.length) {          // nada lo contiene: lo más parecido (erratas)
    const p = q.length >= 4 ? parecidosA(texto, 6) : [];
    for (const x of p) if (x.d) discos.push(x.d); else arts.push([x.a, DATOS.discos.filter(d => norm(d.artista) === norm(x.a)).length]);
    if (!arts.length && !discos.length) { cerrarSugerencias(); return; }
  }
  ul.innerHTML = arts.map(([a, n], i) => `<li role="option" id="sug${i}" aria-selected="false" data-artista="${esc(a)}"><span class="s-tipo">${t("sug.artista")}</span><span class="s-nombre">${esc(a)}</span><small>${t("discos.n", { n })}</small></li>`).join("")
    + discos.map((d, i) => `<li role="option" id="sug${arts.length + i}" aria-selected="false" data-id="${esc(d.id)}"><span class="s-tipo">${t("sug.disco")}</span><span class="s-nombre">${esc(d.titulo)}</span><small>${esc(d.artista)}</small></li>`).join("");
  ul.hidden = false; $("#q").setAttribute("aria-expanded", "true"); $("#q").removeAttribute("aria-activedescendant");
}
// Parecido entre dos textos (coeficiente de Dice con pares de letras): aguanta erratas y letras de más o de menos
function pares(x) { const n = norm(x).replace(/[^a-z0-9]+/g, " ").trim(), r = new Map();
  for (let i = 0; i < n.length - 1; i++) { const p = n.slice(i, i + 2); r.set(p, (r.get(p) || 0) + 1); } return r; }
function parecido(a, b) {
  const x = pares(a), y = pares(b); let comun = 0, tx = 0, ty = 0;
  for (const v of x.values()) tx += v; for (const v of y.values()) ty += v;
  for (const [p, v] of x) comun += Math.min(v, y.get(p) || 0);
  return tx + ty ? 2 * comun / (tx + ty) : 0;
}
// los 6 artistas o discos de nombre más parecido a lo buscado (sin contar los que no se parecen nada)
function parecidosA(q, maximo = 6, minimo = 0.6) {
  const vistos = new Set(), res = [];
  for (const d of DATOS.discos) {
    const sa = parecido(q, d.artista), st = parecido(q, d.titulo);
    if (sa >= minimo && !vistos.has("a:" + norm(d.artista))) { vistos.add("a:" + norm(d.artista)); res.push({ a: d.artista, p: sa }); }
    if (st >= minimo) res.push({ d, p: st });
  }
  return res.sort((x, y) => y.p - x.p).slice(0, maximo);
}
function cerrarSugerencias() {
  $("#sugerencias").hidden = true; $("#q").setAttribute("aria-expanded", "false"); $("#q").removeAttribute("aria-activedescendant");
}
let TEMP_Q = null;           // la búsqueda se lanza 200 ms después de dejar de escribir
function elegirSugerencia(li) {
  clearTimeout(TEMP_Q);        // elegir una sugerencia anula la búsqueda que estaba por lanzarse
  cerrarSugerencias();
  if (li.dataset.id) { abrirFicha(li.dataset.id); return; }
  // un artista: su página, con todos sus discos (D1)
  $("#q").value = ""; irArtista(li.dataset.artista);
}

function pintarPanel() {
  const base = DATOS.discos.filter(d => pasa(d, "subs"));
  const cuenta = {};
  for (const d of base) { for (const s of d.subgeneros) cuenta[s] = (cuenta[s] || 0) + 1; if (!d.subgeneros.length) cuenta[SIN_SUB] = (cuenta[SIN_SUB] || 0) + 1; }
  const chip = (id, nombre, desc) => `<span class="chip-grupo"><button class="chip" data-s="${id}" data-vacio="${cuenta[id] ? 0 : 1}" aria-pressed="${estado.subs.has(id)}">
      ${esc(nombre)}<small>${cuenta[id] || 0}</small></button>${desc ? `<button class="info" data-info="${id}" aria-label="${esc(t("panel.que_es", { nombre }))}">ⓘ</button>` : ""}</span>`;
  let html = `<p class="sub-desc nota-info" id="subInfo" hidden></p>`;
  for (const [fk, fam] of Object.entries(DATOS.familias)) {
    if (estado.familia !== "todas" && estado.familia !== fk) continue;
    if (estado.familia === "todas") html += `<p class="fam-titulo fam-${fk}">${esc(tx(fam, "nombre"))}</p>`;
    for (const g of fam.grupos) {
      if (estado.familia === "todas" && g.otras) continue;
      html += `<div class="grupo"><h4>${esc(g.otras ? t("panel.de_otras_familias") : tx(g, "nombre"))}</h4><div class="chips">${g.subs.map(s => chip(s.id, tx(s, "nombre"), tx(s, "descripcion"))).join("")}</div></div>`;
    }
  }
  html += `<div class="grupo"><h4>${t("panel.otros")}</h4><div class="chips">${chip(SIN_SUB, t("panel.sin_subgenero"), "")}</div></div>`;
  $("#subgeneros").innerHTML = html;
  filtrarSubs();
  $("#fDesde").value = estado.desde; $("#fHasta").value = estado.hasta; $("#fSello").value = estado.sello;
  document.querySelectorAll("#notaMin button").forEach(b => b.setAttribute("aria-pressed", (+b.dataset.nmin || 0) === estado.notaMin));
  $("#conResenas").checked = estado.conResenas;
  $("#misArtistas").checked = estado.misArtistas;
  pintarPaises(); pintarMedios();
  const nRes = DATOS.discos.filter(d => pasa(d)).length;
  $("#aplicar").innerHTML = esc(t("panel.ver", { n: nRes })).replace(FMT.num.format(nRes), m => `<span id="numResultados">${m}</span>`);
  // suscripciones: la familia elegida (o todo) y, si hay un solo subgénero, el suyo
  const fam = estado.familia === "todas" ? "todo" : estado.familia;
  const nombreFam = fam === "todo" ? t("panel.todas_novedades") : tx(DATOS.familias[fam], "nombre");
  const base_url = new URL(".", location.href).href;
  let sus = `<a href="rss/${fam}.xml">RSS · ${esc(nombreFam)}</a>
    <a href="${esc(base_url.replace(/^https?:/, "webcal:"))}cal/${fam}.ics">${esc(t("panel.proximos", { nombre: nombreFam }))}</a>`;
  const subsReales = [...estado.subs].filter(s => s !== SIN_SUB);
  if (subsReales.length === 1) sus += `<a href="rss/${subsReales[0]}.xml">RSS · ${esc(nombreSub(subsReales[0]))}</a>`;
  $("#suscribir").innerHTML = sus;
}

// ¿Hay algo que acote lo que se ve (búsqueda, familia, subgénero, sello, nota, país…)? Entonces se enseña una lista plana
function hayBusqueda() {
  return !!(estado.q || estado.familia !== "todas" || estado.subs.size || estado.sello || estado.notaMin || estado.conResenas
    || estado.misArtistas || estado.pais || estado.medio || estado.destacados
    || estado.hasta || estado.desde !== restarMeses(HOY, 5));      // X23: también un rango de fechas («Este año», «Todas las fechas»)
}

function contarFiltros() {
  const n = estado.subs.size + (estado.sello ? 1 : 0) + (estado.hasta ? 1 : 0) + (estado.desde !== restarMeses(HOY, 5) ? 1 : 0)
    + (estado.notaMin ? 1 : 0) + (estado.conResenas ? 1 : 0) + (estado.misArtistas ? 1 : 0) + (estado.pais ? 1 : 0) + (estado.medio ? 1 : 0);
  const el = $("#numFiltros"); el.hidden = !n; el.textContent = n ? "· " + n : "";      // N9.98: «Filtros · 2»
  const nl = Object.keys(MI_LISTA).length; $("#numLista").textContent = nl || ""; $("#numLista").hidden = !nl;
  $("#btnDest").setAttribute("aria-pressed", estado.destacados);
  if (["fecha", "nota", "resenas", "fama", "artista"].includes(estado.orden)) $("#orden").value = estado.orden;
  $("#vRejilla").setAttribute("aria-pressed", VISTA === "rejilla");
  $("#vLista").setAttribute("aria-pressed", VISTA === "lista");
  $("#vTabla").setAttribute("aria-pressed", VISTA === "tabla");
}

// U2: los filtros activos a la vista, como etiquetas con × (y "Quitar todo")
function pintarActivos() {
  const et = [];
  const etiqueta = (quitar, texto) => et.push(`<button class="chip chip-sm activo" data-quitar="${esc(quitar)}" aria-label="${esc(t("filtros.quitar", { nombre: texto }))}">${esc(texto)} <span aria-hidden="true">×</span></button>`);
  if (estado.artista) { const caja = $("#activos"); caja.innerHTML = ""; caja.hidden = true; return; }
  if (estado.q) etiqueta("q", `«${estado.q}»`);
  if (estado.familia !== "todas") etiqueta("familia", tx(DATOS.familias[estado.familia], "corto") || estado.familia);
  for (const s of estado.subs) etiqueta("sub:" + s, s === SIN_SUB ? t("panel.sin_subgenero") : nombreSub(s));
  if (estado.sello) etiqueta("sello", estado.sello);
  if (estado.notaMin) etiqueta("notaMin", t("filtros.nota", { n: estado.notaMin }));
  if (estado.conResenas) etiqueta("conResenas", t("panel.con_resenas"));
  if (estado.misArtistas) etiqueta("misArtistas", t("panel.mis_artistas"));
  if (estado.pais) etiqueta("pais", nombrePais(estado.pais));
  if (estado.medio) etiqueta("medio", t("filtros.medio", { n: (DATOS.medios || []).find(m => m.id === estado.medio)?.n || estado.medio }));
  if (estado.destacados) etiqueta("destacados", t("cab.destacados"));
  const rapido = rangosRapidos().find(([, d, h]) => estado.desde === d && estado.hasta === h);
  if (!rapido) etiqueta("fechas", `${estado.desde ? fechaLarga(estado.desde) : "…"} – ${estado.hasta ? fechaLarga(estado.hasta) : "…"}`);
  else if (rapido[0] !== "recientes") etiqueta("fechas", t("rapido." + rapido[0]));
  // X11: «Quitar filtros» en cuanto hay alguno, el primero (a la vista sin desplazar la fila)
  if (et.length) et.unshift(`<button class="chip chip-sm quitar-todo" data-quitar="todo">${t("filtros.quitar_todo")}</button>`);
  // N5.2: migas: con un solo género elegido, «‹ Géneros» vuelve a la pantalla de géneros
  if (estado.subs.size === 1 && et.length && !estado.generos) et.unshift(`<button class="chip chip-sm miga-generos" data-miga="generos">‹ ${esc(t("generos.boton"))}</button>`);
  const caja = $("#activos"); caja.innerHTML = et.join(""); caja.hidden = !et.length;
}

// ------------------------------------------------------------ índice por años (U10, P1)
// La portada usa el índice de inicio (data/inicio.json). Los demás discos están en un archivo por año
// (data/anio/AAAA.json) y se piden solo los años que necesita lo que se ve: así cargar otro año no hace la web
// más pesada para quien solo mira lo reciente.
let COMPLETO = false, FALLO_COMPLETO = false;
const ANIOS = new Map();                 // año → promesa de su archivo (o true si ya está)
function normalizar(ds) {          // índice ligero (U6): portadas abreviadas y valores por defecto omitidos
  for (const d of ds) {
    d.portada = imagenPermitida(expandirPortada(d.portada)); d.portada_alt = imagenPermitida(expandirPortada(d.portada_alt));
    if (!d.portada && d.portada_alt) { d.portada = d.portada_alt; d.portada_alt = null; }       // la principal era de un host no permitido: la alternativa pasa a principal
    d.fecha_exacta ??= true; d.destacado ??= false; d.tipo ??= "álbum"; d.listas ??= []; d.nota ??= null; d.sello ??= null;
    d.fama ??= 0; d.interes = 1 + FAMA_CORTES.filter(c => d.fama >= c).length;     // puntos de 1 a 5 (R42)
  }
}
const todosLosAnios = () => Object.keys(DATOS.anios || {}).sort();
const anioCargado = a => ANIOS.get(a) === true;
// N9.96 (f): el JSON de un año (2,3–2,6 MB) se leía con r.json() en el hilo principal: 54–90 ms de una sola tarea. Ahora lo lee y analiza un Worker (otro hilo)
// y devuelve los discos en trozos de 250; cada trozo es una tarea corta del hilo principal. Sin Worker (o si falla) se lee como antes.
const TRABAJO_ANIO = "onmessage=async e=>{try{const r=await fetch(e.data,{priority:'low'});if(!r.ok)throw new Error(r.status);const ds=(await r.json()).discos;for(let i=0;i<ds.length;i+=250)postMessage({d:ds.slice(i,i+250)});postMessage({fin:1})}catch(x){postMessage({err:String(x&&x.message||x)})}}";
let URL_TRABAJO = null;
function leerAnio(a, alLlegar) {
  const u = `data/anio/${a}.json`;
  const directo = () => fetch(u, { priority: "low" }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(x => alLlegar(x.discos));
  if (typeof Worker === "undefined" || typeof Blob === "undefined") return directo();
  return new Promise((ok, mal) => {
    let w, hecho = false;
    try { URL_TRABAJO ??= URL.createObjectURL(new Blob([TRABAJO_ANIO], { type: "text/javascript" })); w = new Worker(URL_TRABAJO); } catch (e) { return directo().then(ok, mal); }
    const acabar = f => { if (hecho) return; hecho = true; w.terminate(); f(); };
    w.onmessage = e => { try { if (e.data.err) acabar(() => directo().then(ok, mal)); else if (e.data.fin) acabar(ok); else alLlegar(e.data.d); } catch (x) { acabar(() => mal(x)); } };
    w.onerror = () => acabar(() => directo().then(ok, mal));
    w.postMessage(new URL(u, location.href).href);
  });
}
function cargarAnios(anios) {
  const faltan = anios.filter(a => !anioCargado(a));
  for (const a of faltan) if (!ANIOS.has(a)) ANIOS.set(a, leerAnio(a, ds => {
      normalizar(ds.filter(d => !POR_ID[d.id]));
      for (const d of ds) sumarDisco(d);   // se conservan los ya cargados
    }).then(() => {
      ANIOS.set(a, true);
      COMPLETO = todosLosAnios().every(anioCargado);
      if (COMPLETO) INICIO_PENDIENTE = RESTO_PENDIENTE = false;          // los años ya traen todos los discos del índice de inicio
    }).catch(() => { ANIOS.delete(a); FALLO_COMPLETO = true; }));         // sin él, se sigue con lo que hay
  return Promise.all(faltan.map(a => ANIOS.get(a)));
}
const cargarCompleto = () => COMPLETO ? Promise.resolve() : Promise.all([cargarInicio(), cargarAnios(todosLosAnios())]);
// lo reciente: este año y los siguientes (próximos); lo que suele hacer falta al empezar a usar la página
// N9.75: con conexión lenta (3G o menos) o ahorro de datos no se bajan años enteros (722 KB) «por si acaso»: se pide solo lo que lo visible necesita
const conexionRapida = () => { const c = navigator.connection; return !c || (!c.saveData && !/^(slow-2g|2g|3g)$/.test(c.effectiveType || "")); };
const cargarRecientes = () => cargarAnios(todosLosAnios().filter(a => a >= HOY.slice(0, 4)));
// años que necesita lo que se ve (además del índice de inicio)
function aniosNecesarios() {
  const todos = todosLosAnios();
  if (estado.generos || estado.artista || estado.q || estado.sello || estado.milista) return todos;          // buscar: en todos los años
  if (estado.orden === "mejor") return todos.filter(a => a === String(estado.anio));
  if (estado.desde && estado.desde >= DATOS.desde_inicio) return [];
  const desde = (estado.desde || "0000").slice(0, 4), hasta = (estado.hasta || "9999").slice(0, 4);
  return todos.filter(a => a >= desde && a <= hasta);
}
// N9.95 (B2): un artista se abre con su propio fichero (data/artistas/<clave>.json lleva `d`, sus discos en el formato del índice): ni el índice de
// inicio ni los años enteros de discos. `inicio.json` se pide después (INICIO_PENDIENTE), solo cuando se sale de la página del artista.
const ARTISTA_PROBADO = new Set(), ARTISTA_LISTO = new Set();
let INICIO_PENDIENTE = false, INICIO_PROMESA = null;
// N9.102-4.9: `inicio.json` lleva solo las últimas semanas y lo próximo (primera pantalla ≤ 150 KB); el resto de la ventana de inicio está en `inicio_resto.json`
let RESTO_PENDIENTE = false, RESTO_PROMESA = null;
const enVentana = d => !DATOS.desde_primera || d.fecha >= DATOS.desde_primera;      // lo que la portada calcula (destacados, under the radar) no cambia cuando llega el resto
function cargarResto() {
  if (!RESTO_PENDIENTE) return Promise.resolve();
  RESTO_PROMESA ??= fetch("data/inicio_resto.json").then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(x => { mezclarDiscos(x.discos, true); RESTO_PENDIENTE = false; })
    .catch(() => { RESTO_PENDIENTE = false; FALLO_COMPLETO = true; });         // sin él, se sigue con lo que hay
  return RESTO_PROMESA;
}
// ¿lo que se abre necesita el resto de la ventana de inicio? La portada y las listas que ya caen dentro de la primera parte, no (el resto llega después y en silencio)
function pideResto() {
  if (estado.artista || estado.orden === "mejor") return false;
  if (estado.desde && estado.desde >= DATOS.desde_primera) return false;
  return !!(estado.generos || estado.milista || estado.orden !== "fecha" || hayBusqueda());
}
const artistaLocal = () => !!estado.artista && (ARTISTA_LISTO.has(claveArtista(estado.artista)));
// `resto`: los discos de `inicio_resto.json` no invalidan las pantallas guardadas: lo que se pintó sin ellos no los necesitaba (si hubiera hecho falta, se habría esperado a que llegaran)
// `RADAR_EXTRA`: discos de «Under the radar» que caen en la parte de `inicio_resto.json` (van en `inicio.json` como `radar_discos`); ya están en POR_ID, pero no en DATOS.discos
// hasta que llega su parte: entonces se reutiliza ese mismo objeto (`RADAR_PEND`)
const RADAR_EXTRA = [], RADAR_PEND = new Set();
function sumarDisco(d0, resto = false) {
  const v = POR_ID[d0.id]; if (v && !RADAR_PEND.has(v)) return;
  const d = v || d0; RADAR_PEND.delete(d); POR_ID[d.id] = d; DATOS.discos.push(d); if (!resto) VISTAS.nuevos.push(d);
}
function mezclarDiscos(ds, resto = false) {
  normalizar(ds.filter(d => !POR_ID[d.id]));
  for (const d of ds) sumarDisco(d, resto);
}
function cargarInicio() {
  if (!INICIO_PENDIENTE) return cargarResto();
  INICIO_PROMESA ??= fetch("data/inicio.json").then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(x => { mezclarDiscos(x.discos); INICIO_PENDIENTE = false; })
    .catch(() => { INICIO_PENDIENTE = false; FALLO_COMPLETO = true; })         // sin él, se sigue con lo que hay
    .then(cargarResto);
  return INICIO_PROMESA;
}
function cargarDiscosArtista(nombre) {
  const k = claveArtista(nombre);
  return datosArtista(nombre).then(info => { ARTISTA_PROBADO.add(k); if (info && info.d) { mezclarDiscos(info.d); ARTISTA_LISTO.add(k); } });
}
function necesitaCompleto() {
  if (artistaLocal()) return false;
  if (INICIO_PENDIENTE) return true;
  if (RESTO_PENDIENTE && pideResto()) return true;
  return !COMPLETO && !FALLO_COMPLETO && aniosNecesarios().some(a => !anioCargado(a));
}

function actualizar() {
  if (estado.artista && !COMPLETO && !ARTISTA_PROBADO.has(claveArtista(estado.artista))) {          // N9.95 (B2): solo el fichero del artista
    escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); contarFiltros();
    const main = $("#contenido"); main.setAttribute("aria-busy", "true");
    cargarDiscosArtista(estado.artista).then(() => { main.removeAttribute("aria-busy"); actualizar(); });
    return;
  }
  if (necesitaCompleto()) {          // lo pedido está fuera del índice de inicio: se pinta cuando llega el completo (U10)
    escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); contarFiltros();
    const main = $("#contenido"); main.setAttribute("aria-busy", "true");
    Promise.all([cargarInicio(), cargarAnios(aniosNecesarios())]).then(() => { main.removeAttribute("aria-busy"); actualizar(); });
    return;
  }
  escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); pintar(); contarFiltros();
  if (!$("#panel").hidden) pintarPanel();
}

// ------------------------------------------------------------ ficha
// C9: Bandcamp y Qobuz van en «Comprar»; el resto, en «Escuchar» (enlace directo si lo hay; si no, búsqueda)
const COMPRA = new Set(["bandcamp", "qobuz"]);
// N6: «Mi servicio de escucha»: se guarda en el navegador; el botón principal de la ficha y los enlaces de canción van a él
const SERVICIOS_ESC = { spotify: "Spotify", apple: "Apple Music", tidal: "Tidal", deezer: "Deezer", youtube: "YouTube Music", bandcamp: "Bandcamp" };
let SERVICIO_ESC = local.get("servicio", ""); if (!SERVICIOS_ESC[SERVICIO_ESC]) SERVICIO_ESC = "";
// 11-dic (N0.17, prueba del usuario en el móvil): tidal.com/search y listen.tidal.com/search NO abren el disco; sí abren el
// enlace directo, tidal://search/… (app) y song.link con el enlace de Deezer. Sin enlace directo: song.link si hay disco en
// Deezer (vale en cualquier dispositivo); en pantalla táctil, el esquema de la app; en el resto, la búsqueda web (sin verificar).
function urlTidalBusqueda(d, q, extra = "") {
  if (!extra && d.deezer_id) return `https://song.link/https://www.deezer.com/album/${d.deezer_id}`;
  if (window.matchMedia?.("(pointer: coarse)").matches) return `tidal://search/${q}`;
  return `https://tidal.com/search?q=${q}`;
}
function urlServicio(d, k, extra = "") {
  const directo = !extra && d.enlaces?.[k];
  if (directo) return { url: directo, directo: true };
  const q = enc(`${d.artista} ${extra || d.titulo}`);
  const url = { spotify: `https://open.spotify.com/search/${q}`, apple: `https://music.apple.com/search?term=${q}`, tidal: urlTidalBusqueda(d, q, extra),
    deezer: `https://www.deezer.com/search/${q}`, youtube: `https://music.youtube.com/search?q=${q}`, bandcamp: `https://bandcamp.com/search?q=${q}&item_type=${extra ? "t" : "a"}` }[k];
  return { url, directo: false };
}
function htmlPrincipal(d) {
  if (!SERVICIO_ESC) return "";
  const { url, directo } = urlServicio(d, SERVICIO_ESC);
  return `<a class="b-escuchar principal" id="fPrincipalEnlace" href="${esc(url)}" target="_blank" rel="noopener">${esc(t("ficha.escuchar_en", { servicio: SERVICIOS_ESC[SERVICIO_ESC] }))}${directo ? "" : " " + ICO_BUSCAR}</a>`;
}
function elegirServicio(d, k) {
  SERVICIO_ESC = SERVICIOS_ESC[k] ? k : ""; local.set("servicio", SERVICIO_ESC);
  $("#fPrincipal").innerHTML = htmlPrincipal(d);
  const ol = document.querySelector("#ficha .canciones");
  if (ol && d.canciones?.length) ol.outerHTML = htmlCanciones(d.canciones, d).match(/<ol class="canciones">[\s\S]*?<\/ol>/)[0];
}
// N9.27: incidencia de GitHub ya escrita (disco, id y fuentes); no lleva datos del usuario
function urlAvisoError(d) {
  const fuentes = (d.fuentes || []).map(f => f.nombre || f.fuente || "").filter(Boolean).join(", ");
  const cuerpo = `Disco: ${d.artista} – ${d.titulo}\nId: ${d.id}\nFecha: ${d.fecha}\nFuentes: ${fuentes || "—"}\n\n¿Qué está mal?\n`;
  return `https://github.com/estebancobo-dot/novedades-discos/issues/new?title=${enc("Error en: " + d.artista + " – " + d.titulo)}&body=${enc(cuerpo)}`;
}
// N9.33: lo mismo que urlAvisoError, para la página del artista
function urlAvisoArtista(nombre) {
  return `https://github.com/estebancobo-dot/novedades-discos/issues/new?title=${enc("Error en el artista: " + nombre)}&body=${enc("Artista: " + nombre + "\n\n¿Qué está mal?\n")}`;
}
// N9.26: monograma de color (inicial del servicio, tono fijo por nombre); sin logotipos de marca
function monoServicio(nombre) {
  let h = 0; for (const c of nombre) h = (h * 31 + c.charCodeAt(0)) % 360;
  return `<span class="logo-serv" style="--h:${h}" aria-hidden="true">${esc(nombre.trim()[0].toUpperCase())}</span>`;
}
function enlacesEscucha(d, para = "escuchar") {
  const q = enc(`${d.artista} ${d.titulo}`);
  const es = k => (para === "comprar") === COMPRA.has(k);
  const directos = Object.entries(d.enlaces || {}).filter(([k]) => SERVICIOS[k] && k !== "musicbrainz" && k !== "discogs" && k !== "allmusic" && es(k));
  const tiene = new Set(directos.map(([k]) => k));
  const busquedas = [
    ["spotify", "Spotify", `https://open.spotify.com/search/${q}`],
    ["youtube", "YouTube Music", `https://music.youtube.com/search?q=${q}`],
    ["bandcamp", "Bandcamp", `https://bandcamp.com/search?q=${q}&item_type=a`],
    ["apple", "Apple Music", `https://music.apple.com/search?term=${q}`],
    ["tidal", "Tidal", urlTidalBusqueda(d, q)],
    ["qobuz", "Qobuz", `https://www.qobuz.com/search?q=${q}`],
  ].filter(([k]) => !tiene.has(k) && es(k));
  return directos.map(([k, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${monoServicio(SERVICIOS[k])}${SERVICIOS[k]}</a>`).join("") +
    busquedas.map(([, n, u]) => `<a class="busqueda" href="${u}" target="_blank" rel="noopener" title="${t("comun.busqueda")}">${monoServicio(n)}${n} ${ICO_BUSCAR}</a>`).join("") +
    (busquedas.length ? `<p class="aviso nota-busqueda">${t("ficha.nota_busqueda")}</p>` : "");   // X26: se dice qué botones son solo búsquedas
}

function icsDisco(d) {
  const dia = d.fecha.replace(/-/g, "");
  const fin = new Date(d.fecha + "T12:00:00Z"); fin.setUTCDate(fin.getUTCDate() + 1);
  const txt = s => String(s || "").replace(/[\\;,]/g, m => "\\" + m);
  const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//novedades-discos//ES", "BEGIN:VEVENT",
    `UID:${d.id}@novedades-discos`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").slice(0, 15)}Z`,
    `DTSTART;VALUE=DATE:${dia}`, `DTEND;VALUE=DATE:${fin.toISOString().slice(0, 10).replace(/-/g, "")}`,
    `SUMMARY:${txt(d.artista + " – " + d.titulo)}`, `DESCRIPTION:${txt(d.sello)}`, "END:VEVENT", "END:VCALENDAR"].join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
  a.download = `${norm(d.artista + "-" + d.titulo).replace(/[^a-z0-9]+/g, "-").slice(0, 50)}.ics`;
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

function alternarEstado(d, st) {
  const x = MI_LISTA[d.id] || { a: d.artista, t: d.titulo, f: d.fecha, guardado: HOY, e: {} };
  if (x.e[st]) delete x.e[st]; else x.e[st] = 1;
  if (Object.keys(x.e).length) MI_LISTA[d.id] = x; else delete MI_LISTA[d.id];
  local.set("milista", MI_LISTA); MIS_ARTISTAS = null;
  toast(x.e[st] ? t("lista.guardado") : t("lista.quitado"));
}

// Detalles de la ficha (enlaces, fuentes, reseñas…): un archivo por mes, que se pide al abrir un disco.
const FICHAS = new Map();
// N3.2: el detalle está repartido en 32 archivos pequeños por mes (debe coincidir con trozo_ficha() de scraper/web.py)
function trozoFicha(id) {
  let h = 0x811c9dc5;
  for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h % 32;
}
// N9.102-4.5: lo que pide una ficha es UN fichero (data/d/<id>.json, ~2 KB): el registro del disco, su detalle y sus «Parecidos» y «Más de este artista»
// ya elegidos y con portada. undefined = esta publicación aún no los tiene (404: se usa el camino de siempre); null = sin red.
const DISCOS_D = new Map();
function datosDisco(id) {
  if (!DISCOS_D.has(id)) DISCOS_D.set(id, fetch(`data/d/${enc(id)}.json`).then(r => r.ok ? r.json() : r.status === 404 ? undefined : null).catch(() => null));
  return DISCOS_D.get(id);
}
const relacionado = r => POR_ID[r.id] || (normalizar([r]), r);
function cargarDetalle(d) {
  return datosDisco(d.id).then(x => {
    if (x === undefined) return cargarDetalleViejo(d);
    if (x === null) DISCOS_D.delete(d.id);            // sin red: se volverá a intentar
    Object.assign(d, { resenas: [], fuentes: [], enlaces: {}, dicen: [] }, x?.f || {}, { _detalle: !!x });
    if (d.portada_alt) d.portada_alt = imagenPermitida(expandirPortada(d.portada_alt));
    if (x) d._rel = { p: (x.p || []).map(relacionado), m: (x.m || []).map(relacionado) };
    return d;
  });
}
function cargarDetalleViejo(d) {
  const mes = `${d.fecha.slice(0, 7)}-${String(trozoFicha(d.id)).padStart(2, "0")}`;
  if (!FICHAS.has(mes)) FICHAS.set(mes, fetch(`data/fichas/${mes}.json`).then(r => r.ok ? r.json() : {}).catch(() => null));
  return FICHAS.get(mes).then(dets => {
    if (dets === null) FICHAS.delete(mes);            // sin red: se volverá a intentar
    Object.assign(d, { resenas: [], fuentes: [], enlaces: {}, dicen: [] }, (dets || {})[d.id] || {}, { _detalle: !!dets });
    return d;
  });
}

// Nota con palabra y reseñas positivas / mixtas / negativas, como Metacritic (escala de 10).
function palabraNota(n) { return t(n >= 8.1 ? "nota.muy_favorable" : n >= 6.1 ? "nota.favorable" : n >= 4 ? "nota.dividida" : "nota.desfavorable"); }
function notaDe(r) { const m = String(r.nota || "").replace(",", ".").match(/([\d.]+)\s*\/\s*(\d+)/); return m ? +m[1] * 10 / +m[2] : null; }
const ICO_BUSCAR = '<svg class="ico ico-sm" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
const ICO_GUARDAR = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';
const ICO_GUARDADO = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z" fill="currentColor"/></svg>';
const ICO_ENLACE = '<svg class="ico ico-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const ICO_ESCUCHADO = on => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2"/><path d="M8 12.5l2.7 2.7L16 10" fill="none" stroke="${on ? "var(--acento)" : "currentColor"}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICO_FAV = on => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>`;
const ICONO_ESTADO = { luego: on => on ? ICO_GUARDADO : ICO_GUARDAR, escuchado: ICO_ESCUCHADO, fav: ICO_FAV };
function botonEstado(d, st, id) {
  const on = !!MI_LISTA[d.id]?.e?.[st];
  return `<button id="${id}" data-estado="${st}" aria-pressed="${on}">${ICONO_ESTADO[st](on)} ${t("lista." + st)}</button>`;
}

function htmlCritica(d) {
  const clase = n => n == null ? "sin" : n >= 7 ? "pos" : n >= 5 ? "mix" : "neg";
  const lista = d.resenas.map(r => ({ ...r, n: notaDe(r) })).sort((a, b) => (b.n ?? -1) - (a.n ?? -1));
  if (!lista.length) return `<p class="aviso">${t("ficha.sin_resenas")}</p>`;
  const cuenta = c => lista.filter(r => clase(r.n) === c).length;
  const filtro = lista.filter(r => r.n != null).length >= 3 ? `<div class="filtro-resenas" role="group" aria-label="${t("ficha.filtrar_resenas")}">
      <button data-clase="todas" aria-pressed="true">${t("ficha.f_todas", { n: lista.length })}</button>
      ${["pos", "mix", "neg", "sin"].filter(c => c !== "sin" || cuenta("sin")).map(c => `<button data-clase="${c}" aria-pressed="false"${cuenta(c) ? "" : " disabled"}>${t("ficha.f_" + c, { n: cuenta(c) })}</button>`).join("")}
    </div>` : "";
  const buscar = r => `https://duckduckgo.com/?q=${enc(`${d.artista} ${d.titulo} ${r.nombre} review`)}`;
  // U5: con muchas reseñas se ven las primeras (data/config.yaml → web.resenas_visibles) y «Ver las N reseñas»
  const vis = DATOS.resenas_visibles || 6, plegar = lista.length > vis + 1;
  return `${filtro}<ol class="resenas">${lista.map((r, i) => `<li class="resena-tarjeta" data-clase="${clase(r.n)}"${plegar && i >= vis ? " data-plegada hidden" : ""}>
      ${r.n != null ? `<span class="nota-caja ${claseNota(r.n)}">${nota1(r.n)}</span>` : '<span class="nota-caja sin">—</span>'}
      <div class="r-cuerpo"><p class="r-cab"><span class="medio">${esc(r.nombre)}</span>${r.autor ? `<span class="r-autor">${esc(r.autor)}</span>` : ""}${r.fecha ? `<span class="r-fecha" title="${esc(fechaLarga(r.fecha))}">${fechaLarga(r.fecha)}${haceCuanto(r.fecha) ? ` · <span class="r-hace">${haceCuanto(r.fecha)}</span>` : ""}</span>` : ""}</p>
        ${r.frase ? `<p class="frase">${esc(r.frase.replace(SOLO_IMPRESA, "").trim())}${SOLO_IMPRESA.test(r.frase) ? ` <span class="solo-impresa" title="${esc(t("ficha.solo_impresa_tip"))}">${t("ficha.solo_impresa")}</span>` : ""}</p>` : ""}
        <a href="${esc(r.url || buscar(r))}" target="_blank" rel="noopener">${r.url ? t("ficha.leer_resena") : t("ficha.buscar_resena")} ${ICO_ENLACE}</a></div>
    </li>`).join("")}</ol>${plegar ? `<button class="mas" id="verResenas">${t("ficha.ver_todas_resenas", { n: lista.length })}</button>` : ""}`;
}

function htmlNotaGrande(d) {
  const notas = d.resenas.map(notaDe).filter(n => n != null);
  if (d.nota == null || !notas.length) return d.resenas.length
    ? `<p class="f-sin-nota">${t("nota.sin_numero", { n: d.resenas.length })}</p>` : "";
  const pos = notas.filter(n => n >= 7).length, mix = notas.filter(n => n >= 5 && n < 7).length, neg = notas.length - pos - mix;
  const pct = x => Math.round(100 * x / notas.length);
  return `<div class="f-nota-bloque">
      <span class="nota-grande nota-caja ${claseNota(d.nota)}">${nota1(d.nota)}</span>
      <div><b class="f-palabra">${palabraNota(d.nota)}</b><span class="f-segun">${t("nota.segun", { n: notas.length })}</span></div>
    </div>
    ${notas.length >= 3 ? `<div class="barra-resenas" role="img" aria-label="${t("nota.barra", { pos, mix, neg })}">
      <span class="verde" style="flex:${pos}"></span><span class="amarillo" style="flex:${mix}"></span><span class="rojo" style="flex:${neg}"></span>
    </div>
    <p class="leyenda-barra"><span>${t("nota.positivas", { pct: pct(pos), n: pos })}</span><span>${t("nota.mixtas", { pct: pct(mix), n: mix })}</span><span>${t("nota.negativas", { pct: pct(neg), n: neg })}</span></p>` : ""}`;
}

// N9.103: insignias bajo el título («Destacado» como el Editors' Choice de AllMusic; nº de listas de fin de año como AOTY «Lists») y la frase de la mejor reseña junto a la nota
function insigniasFicha(d) {
  const lis = [d.destacado ? `<li class="f-ins destacado" title="${esc(t("tarjeta.destacado"))}">★ ${t("tarjeta.destacado")}</li>` : "",
    d.listas?.length ? `<li><button class="f-ins" data-ir="fListas">${t("ficha.en_listas", { n: d.listas.length })}</button></li>` : "",
    ""].filter(Boolean);
  return lis.length ? `<ul class="f-insignias">${lis.join("")}</ul>` : "";
}
function citaFicha(d) {
  const c = d.cita, frase = c?.f ? c.f.replace(SOLO_IMPRESA, "").trim() : "";
  return frase ? `<figure class="f-cita"><blockquote>${esc(frase)}</blockquote><figcaption>${esc(c.m || "")}${c.n != null ? ` <span class="nota-caja ${claseNota(c.n)}">${nota1(c.n)}</span>` : ""}</figcaption></figure>` : "";
}

let LISTA_AL_ABRIR = "", FICHA_ABIERTA = null, FICHA_EN_HISTORIAL = false, NAV_FICHA = [];
// Canciones con su duración (C10, como New Music Tracker), y el total.
const duracion = s => s ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "";
// N9.32: AnyDecentMusic marca con «Print edition only» las críticas que solo salen en la edición impresa (no hay texto en la web del medio)
const SOLO_IMPRESA = /\s*Print edition only\.?\s*$/i;
function htmlCanciones(cs, d) {
  const total = cs.reduce((a, c) => a + (c.s || 0), 0);
  // cada canción enlaza a su página en Deezer (enlace fijo, del mismo disco de Deezer)
  const titulo = c => SERVICIO_ESC && d ? `<a class="c-titulo" data-cancion="${esc(c.t)}" href="${esc(urlServicio(d, SERVICIO_ESC, c.t).url)}" target="_blank" rel="noopener"
    title="${esc(t("ficha.cancion_en", { titulo: c.t, servicio: SERVICIOS_ESC[SERVICIO_ESC] }))}">${esc(c.t)}</a>`
    : c.i ? `<a class="c-titulo" href="https://www.deezer.com/track/${encodeURIComponent(c.i)}" target="_blank" rel="noopener"
    title="${esc(t("ficha.cancion_deezer", { titulo: c.t }))}">${esc(c.t)}</a>` : `<span class="c-titulo">${esc(c.t)}</span>`;
  // N9.29: la canción con más «rank» en Deezer se marca como «Más escuchada» (solo si hay ≥ 4 canciones con dato)
  const conRank = cs.filter(c => c.r > 0), top = conRank.length >= 4 ? conRank.reduce((m, c) => c.r > m.r ? c : m) : null;
  return `<h3>${t("ficha.canciones")}</h3><ol class="canciones">${cs.map(c => `<li${c === top ? ' class="c-top"' : ""}>${titulo(c)}${c === top ? `<span class="c-popular" title="${esc(t("ficha.popular_tip"))}">${t("ficha.popular")}</span>` : ""}<span class="c-dur">${duracion(c.s)}</span></li>`).join("")}</ol>
    <p class="aviso">${t("ficha.duracion", { n: cs.length, min: Math.round(total / 60) })}</p>`;
}

// «Parecidos» y «Más de este artista»: necesitan el índice completo del año; la ficha sale sin esperarlo y esto se rellena al llegar (N3.2)
function htmlRelacionados(d) {
  if (d._rel) return htmlRelacionadosDe(d._rel.p, d._rel.m);          // N9.102-4.5: ya vienen elegidas en el fichero del disco
  const mismos = DATOS.discos.filter(x => x.id !== d.id && norm(x.artista) === norm(d.artista)).sort((a, b) => b.fecha.localeCompare(a.fecha));
  // parecidos: comparten algún subgénero, de otro artista, ordenados por subgéneros en común y cercanía de fecha
  const subsD = new Set(d.subgeneros), tD = Date.parse(d.fecha);
  const parecidos = subsD.size ? DATOS.discos
    .filter(x => x.id !== d.id && norm(x.artista) !== norm(d.artista) && x.subgeneros.some(s => subsD.has(s)))
    .map(x => [x, x.subgeneros.filter(s => subsD.has(s)).length, Math.abs(Date.parse(x.fecha) - tD)])
    .sort((a, b) => b[1] - a[1] || a[2] - b[2]).slice(0, 6).map(([x]) => x) : [];
  return htmlRelacionadosDe(parecidos, mismos);
}
function htmlRelacionadosDe(parecidos, mismos) {
  // N9.112: las primeras filas de «Parecidos» y «Más de este artista» van con «src» (no esperan al cargador: dentro del diálogo llegaban tarde); el resto, perezosas
  const previas = PRIORITARIAS; let n = 0; const prio = () => { PRIORITARIAS = n++ < 4 ? 1 : 0; };
  const pa = parecidos.map(x => { prio(); return portadaHTML(x, false, "112px"); });
  n = 0; const mi = mismos.map(x => { prio(); return portadaHTML(x, false, "160px"); });
  PRIORITARIAS = previas;
  return `
      ${parecidos.length ? `<h3>${t("ficha.parecidos")}</h3><ul class="f-lista">${parecidos.map((x, i) => `<li class="con-miniatura"><div class="portada">${pa[i]}</div><button class="enlace-filtro" data-abrir="${esc(x.id)}">${esc(x.artista)} – ${esc(x.titulo)}</button>
        <span class="aviso">${fechaLarga(x.fecha, x.fecha_exacta)}</span></li>`).join("")}</ul>` : ""}
      ${mismos.length ? `<h3>${t("ficha.mismo_artista")}</h3><ul class="mini-tarjetas">${mismos.map((x, i) => `<li><button class="mini" data-abrir="${esc(x.id)}">
        <div class="portada">${mi[i]}</div><span class="m-titulo">${esc(x.titulo)}</span><span class="m-fecha">${fechaLarga(x.fecha, x.fecha_exacta)}</span></button></li>`).join("")}</ul>` : ""}
`;
}

let FOCO_ORIGEN = false;
let FIRMA_AL_ABRIR = "";
const firmaLista = () => [urlEstado(), Object.keys(MI_LISTA).join(), Object.keys(SIGUIENDO).join(), DATOS?.discos.length, LANG, VISTA].join("|");
async function abrirFicha(id) {
  if (!POR_ID[id]) {          // N9.102-4.5: un enlace a un disco se abre con su fichero (2 KB), sin bajar los años enteros; solo si la publicación no lo tiene se baja lo de siempre
    const x = await datosDisco(id);
    if (x?.r) mezclarDiscos([x.r]); else await cargarCompleto();
  }
  const d = POR_ID[id]; if (!d) return;
  if (!$("#ficha").open) FOCO_ORIGEN = !!document.activeElement?.closest?.("[data-id]");          // N9.22: si la ficha se abrió desde una tarjeta o fila, al cerrarla el foco vuelve a ella
  FICHA_ABIERTA = id;
  await (d._detalle || cargarDetalle(d));          // N3.2: la ficha sale con su detalle; el índice del año (0,5 MB) solo completa «Parecidos» y «Más del artista»
  const subs = d.subgeneros.map(s => `<button class="chip" data-filtro-sub="${esc(s)}" title="${esc(t("ficha.ver_sub", { nombre: nombreSub(s) }))}">${esc(nombreSub(s))}</button>`).join(" ");
  const descs = d.subgeneros.filter(s => tx(SUB[s], "descripcion")).map(s => `<p class="sub-desc"><b>${esc(nombreSub(s))}:</b> ${esc(tx(SUB[s], "descripcion"))}</p>`).join("");
  const fuentes = d.fuentes.map(f => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.nombre)}</a>
      <span class="aviso">${f.fecha ? fechaLarga(f.fecha) : ""}${f.coincide === false ? " · " + t("ficha.fecha_distinta") : ""}</span></li>`).join("");
  const q = enc(`${d.artista} ${d.titulo}`);
  const otras = `<a class="busqueda" href="https://www.albumoftheyear.org/search/albums/?q=${q}" target="_blank" rel="noopener">${monoServicio("Album of the Year")}Album of the Year</a>
    <a class="busqueda" href="https://www.metacritic.com/search/${enc(d.titulo)}/" target="_blank" rel="noopener">${monoServicio("Metacritic")}Metacritic</a>
    <a class="busqueda" href="https://rateyourmusic.com/search?searchterm=${q}&searchtype=l" target="_blank" rel="noopener">${monoServicio("Rate Your Music")}Rate Your Music</a>`;
  const proximo = d.fecha > HOY;
  const tipo = !d.tipo || d.tipo === "álbum" ? t("ficha.album") : TEXTOS["ficha.tipo." + d.tipo] ? t("ficha.tipo." + d.tipo) : esc(d.tipo);
  // N9.25: datos etiqueta → valor (como AllMusic, RYM y New Music Tracker); el puesto del año se rellena al llegar (ponerPuesto)
  const fila = (k, v) => v ? `<div><dt>${t("ficha.dato." + k)}</dt><dd>${v}</dd></div>` : "";
  const totalSeg = (d.canciones || []).reduce((a, c) => a + (c.s || 0), 0);
  const datos = `<dl class="f-datos">${fila("tipo", tipo)}${fila("fecha", fechaLarga(d.fecha, d.fecha_exacta) + (proximo ? ` · ${t("ficha.proximamente")}` : ""))}
    ${fila("sello", d.sello ? `<button class="enlace-filtro" id="fichaSello" title="${t("ficha.ver_sello")}">${esc(d.sello)}</button>` : "")}
    ${fila("duracion", d.canciones?.length && totalSeg ? t("ficha.duracion", { n: d.canciones.length, min: Math.max(1, Math.round(totalSeg / 60)) }) : "")}
    ${fila("pais", d.pais ? esc(nombrePais(d.pais)) : "")}
    ${fila("oyentes", d.oyentes ? `<span class="oyentes" title="${t("ficha.oyentes_fuente")}">${t("ficha.oyentes_dd", { n: FMT.num.format(d.oyentes) })}</span>` : "")}
    <div class="f-puesto" hidden></div></dl>`;
  const dlg = $("#ficha");
  // U8: al abrir desde un listado, se puede pasar al disco anterior o siguiente de lo que se ve, sin cerrar la ficha
  if (!dlg.open) { LISTA_AL_ABRIR = urlEstado(); FIRMA_AL_ABRIR = firmaLista(); }
  if (!dlg.open) NAV_FICHA = [...new Set([...document.querySelectorAll("#contenido [data-id]")].map(x => x.dataset.id))];
  const pos = NAV_FICHA.indexOf(d.id);
  // W9 (X4): el disco es una página: barra superior con «←», el título y anterior / siguiente
  dlg.innerHTML = `<div class="f-barra">
      <button class="f-cerrar volver" aria-label="${t("nav.atras")}"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H5M11 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <span class="f-barra-titulo">${esc(d.titulo)}</span>
      ${pos >= 0 ? `<div class="f-nav"><button id="fAnterior" aria-label="${t("ficha.anterior")}" title="${t("ficha.anterior")}"${pos > 0 ? "" : " disabled"}>‹</button><button id="fSiguiente" aria-label="${t("ficha.siguiente")}" title="${t("ficha.siguiente")}"${pos < NAV_FICHA.length - 1 ? "" : " disabled"}>›</button></div>` : ""}
    </div>
    <div class="f-cab">
      <div class="f-portada${d.portada ? "" : " sin"}">${portadaHTML(d, true)}</div>
      <div class="f-id">
        <nav class="migas" aria-label="${t("ficha.migas")}"><button class="enlace-filtro" data-migas-artista>${esc(d.artista)}</button><span aria-hidden="true">/</span><span>${esc(d.titulo)}</span></nav>
        <h1 id="fichaTitulo" class="f-titulo">${esc(d.titulo)}</h1>
        <p class="de-artista">${t("ficha.de")} <button class="enlace-filtro" id="fichaArtista" title="${t("ficha.ver_artista")}">${esc(d.artista)}</button> ${botonSeguir(d.artista, "fSeguir")}</p>
        ${htmlNotaGrande(d)}
        ${datos}
        <div class="f-acciones">
          ${botonEstado(d, "luego", "fGuardar")}${botonEstado(d, "escuchado", "fEscuchado")}${botonEstado(d, "fav", "fFavorito")}
          <button id="fCompartir">${t("ficha.compartir")}</button>
          ${proximo ? `<button id="fCal">${t("ficha.calendario")}</button>` : ""}
        </div>
        ${insigniasFicha(d)}
        ${citaFicha(d)}
      </div>
    </div>
    <div class="f-cuerpo">
      <div class="chips">${subs || `<span class="aviso">${t("ficha.sin_subgenero")}</span>`}</div>${descs}
      ${d.dicen?.length ? `<h3>${t("ficha.resumen")}</h3><ul class="dicen">${d.dicen.map(t => `<li>${esc(t)}</li>`).join("")}</ul>` : ""}
      <h3>${t("ficha.escuchar")}</h3>
      <div class="mi-servicio"><label>${t("ficha.mi_servicio")} <select id="fServicio"><option value="">${t("ficha.sin_servicio")}</option>${Object.entries(SERVICIOS_ESC).map(([k, n]) => `<option value="${k}"${k === SERVICIO_ESC ? " selected" : ""}>${esc(n)}</option>`).join("")}</select></label></div>
      <div id="fPrincipal">${htmlPrincipal(d)}</div>
      ${d.deezer_id ? `<div class="reproductor"><button class="b-escuchar" id="fEscuchar">${t("ficha.escuchar_aqui")}</button></div>` : ""}
      <div class="enlaces" style="margin-top:8px">${enlacesEscucha(d)}</div>
      <h3>${t("ficha.comprar")}</h3><div class="enlaces">${enlacesEscucha(d, "comprar")}</div>
      <h2 id="fCritica" class="f-seccion${d.resenas.length ? "" : " vacia"}">${t("ficha.critica")}</h2>
      ${htmlCritica(d)}
      ${d.listas?.length ? `<h3 id="fListas">${t("ficha.listas")}</h3><ul class="f-lista listas-anio">${d.listas.map((l, i) => `<li${i >= 5 && d.listas.length > 6 ? " data-plegada-lista hidden" : ""}>${esc(l)}</li>`).join("")}</ul>${d.listas.length > 6 ? `<button class="mas" id="verListas">${t("ficha.ver_todas_listas", { n: d.listas.length })}</button>` : ""}` : ""}
      ${d.canciones?.length ? htmlCanciones(d.canciones, d) : ""}
      
      ${d.etiquetas?.length ? `<h3>${t("ficha.etiquetas")}</h3><p class="etiquetas">${d.etiquetas.map(e => { const sb = ALIAS_SUB[claveEtiqueta(e)];
        return sb ? `<button class="etiqueta-enlace" data-filtro-sub="${esc(sb)}" title="${esc(t("ficha.ver_sub", { nombre: nombreSub(sb) }))}">${esc(e)}</button>` : `<span>${esc(e)}</span>`; }).join("")}</p>` : ""}
      <div id="fRelacionados">${htmlRelacionados(d)}</div>
      <h3>${t("ficha.ver_nota_en")}</h3><div class="enlaces">${otras}</div>
      <h3>${t("ficha.aparece_en")}</h3><ul class="f-lista">${fuentes}</ul>
      ${d.confianza ? `<p class="aviso confianza" data-confianza="${esc(d.confianza)}">${t("ficha.confianza." + d.confianza, { n: d.confianza_n })}</p>` : ""}
      ${d.enlaces?.musicbrainz ? `<p class="aviso"><a href="${esc(d.enlaces.musicbrainz)}" target="_blank" rel="noopener">${t("ficha.musicbrainz")}</a></p>` : ""}
      ${d.idioma ? "" : `<p class="aviso">${t("ficha.idioma_sin_verificar")}</p>`}
      <p class="aviso"><a class="avisar-error" href="${esc(urlAvisoError(d))}" target="_blank" rel="noopener">${t("ficha.avisar_error")}</a></p>
    </div>`;
  dlg.dataset.id = d.id;              // qué disco muestra la ficha (lo usan las pruebas al saltar de una a otra)
  $(".f-cerrar", dlg).onclick = () => dlg.close();
  const alPulsarEstado = e => {
    const b = e.currentTarget, id = b.id;
    alternarEstado(d, b.dataset.estado); b.outerHTML = botonEstado(d, b.dataset.estado, id);
    $("#" + id, dlg).onclick = alPulsarEstado; contarFiltros();
  };
  dlg.querySelectorAll("[data-estado]").forEach(b => { b.onclick = alPulsarEstado; });
  $("#fCompartir", dlg).onclick = () => compartir(`${d.artista} – ${d.titulo}`, `${d.artista} – ${d.titulo}`,
    new URL(`d/${enc(d.id)}.html`, location.origin + location.pathname).href);
  if (proximo) $("#fCal", dlg).onclick = () => icsDisco(d);
  // artista y sello: cierran la ficha y filtran todos sus discos (sin límite de fechas)
  const filtrarPor = (campo, valor) => {
    Object.assign(estado, { familia: "todas", subs: new Set(), desde: "", hasta: "", q: "", sello: "", milista: false, destacados: false, orden: "fecha", tandas: 1,
      artista: "", notaMin: 0, conResenas: false, misArtistas: false });
    if (campo === "sub") estado.subs = new Set([valor]); else estado[campo] = valor;
    $("#q").value = estado.q;
    FICHA_EN_HISTORIAL = false;          // el paso de la ficha pasa a ser el del listado filtrado (sin volver atrás)
    dlg.close(); actualizar(); window.scrollTo({ top: 0 });
    if (campo !== "artista") toast(t(campo === "q" ? "ficha.discos_de" : campo === "sub" ? "ficha.discos_sub" : "ficha.discos_sello",
      { nombre: campo === "sub" ? nombreSub(valor) : valor }));
  };
  dlg.querySelectorAll("[data-filtro-sub]").forEach(b => { b.onclick = () => filtrarPor("sub", b.dataset.filtroSub); });
  // filtrar las reseñas (C17): todas, positivas, mixtas, negativas
  dlg.querySelector(".filtro-resenas")?.addEventListener("click", e => {
    const b = e.target.closest("button[data-clase]"); if (!b) return;
    dlg.querySelectorAll("[data-plegada]").forEach(li => li.removeAttribute("data-plegada")); $("#verResenas", dlg)?.remove();
    dlg.querySelectorAll(".filtro-resenas button").forEach(x => x.setAttribute("aria-pressed", x === b));
    dlg.querySelectorAll(".resena-tarjeta").forEach(li => { li.hidden = b.dataset.clase !== "todas" && li.dataset.clase !== b.dataset.clase; });
  });
  dlg.querySelectorAll("[data-ir]").forEach(b => { b.onclick = () => { const x = $("#" + b.dataset.ir, dlg); if (x) { dlg.querySelectorAll("[data-plegada-lista]").forEach(li => { li.hidden = false; li.removeAttribute("data-plegada-lista"); }); $("#verListas", dlg)?.remove(); x.scrollIntoView({ block: "start" }); } }; });
  $("#fichaArtista", dlg).onclick = () => filtrarPor("artista", d.artista);           // D1: su página
  $("[data-migas-artista]", dlg).onclick = () => filtrarPor("artista", d.artista);
  // el puesto del año se añade en cuanto está cargado el año (sin hacer esperar a la ficha)
  const ponerPuesto = () => { const n = puestoAnio(d), p = $(".f-puesto", dlg); if (!n || !p || FICHA_ABIERTA !== d.id) return; const a = d.fecha.slice(0, 4);
    p.innerHTML = `<dt>${t("ficha.dato.puesto")}</dt><dd><button class="enlace-filtro" data-puesto-anio="${esc(a)}">${t("ficha.puesto_dd", { n, anio: a })}</button></dd>`; p.hidden = false;
    p.querySelector("button").onclick = () => { estado.anio = a; irSeccion("mejor"); }; };
  ponerPuesto(); if (!puestoAnio(d) && !DATOS.puesto_en_detalle && conexionRapida()) cargarAnios([d.fecha.slice(0, 4)]).then(ponerPuesto);
  if (d.sello) $("#fichaSello", dlg).onclick = () => filtrarPor("sello", d.sello);
  dlg.querySelectorAll("[data-abrir]").forEach(b => { b.onclick = () => abrirFicha(b.dataset.abrir); });
  dlg.querySelectorAll(".f-cuerpo > h3").forEach(h => h.setAttribute("aria-level", "2"));      // N9.64: «Escuchar», «Canciones»… son secciones del mismo nivel que «Qué dice la crítica»
  const verListas = $("#verListas", dlg);
  if (verListas) verListas.onclick = () => { dlg.querySelectorAll("[data-plegada-lista]").forEach(li => { li.hidden = false; li.removeAttribute("data-plegada-lista"); }); verListas.remove(); };
  // U5: «Ver las N reseñas»
  const verResenas = $("#verResenas", dlg);
  if (verResenas) verResenas.onclick = () => { dlg.querySelectorAll("[data-plegada]").forEach(li => { li.hidden = false; li.removeAttribute("data-plegada"); }); verResenas.remove(); };
  // N9.75: «Parecidos» y «Más del artista» salen al momento con lo que ya hay cargado; el año entero (722 KB) solo se baja cuando esa zona está a punto de verse
  const pintarRelacionados = () => { const caja = $("#fRelacionados", dlg); if (!caja || FICHA_ABIERTA !== d.id) return;
    caja.innerHTML = htmlRelacionados(d); caja.querySelectorAll("[data-abrir]").forEach(b => { b.onclick = () => abrirFicha(b.dataset.abrir); }); };
  pintarRelacionados();
  const cajaRel = $("#fRelacionados", dlg);
  if (cajaRel && !d._rel && !COMPLETO && conexionRapida()) new IntersectionObserver((es, ob) => { if (!es.some(e => e.isIntersecting)) return; ob.disconnect(); cargarRecientes().then(pintarRelacionados).catch(() => {}); }, { rootMargin: "400px" }).observe(cajaRel);
  // N4.15: tocar la portada la amplía a pantalla completa (se cierra con la X, tocando o con Esc)
  const caja = $(".f-portada:not(.sin)", dlg);
  if (caja) { caja.classList.add("amplificable"); caja.tabIndex = 0; caja.setAttribute("role", "button"); caja.setAttribute("aria-label", t("ficha.ampliar"));
    const abrir = () => ampliarPortada(dlg, d); caja.onclick = abrir; caja.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); abrir(); } }; }
  const selServicio = $("#fServicio", dlg); if (selServicio) selServicio.onchange = () => elegirServicio(d, selServicio.value);
  // U7: el reproductor de Deezer se carga solo al pulsar (antes, con cada ficha)
  const escuchar = $("#fEscuchar", dlg);
  if (escuchar) escuchar.onclick = () => {
    escuchar.outerHTML = `<iframe title="${t("ficha.reproductor")}" src="https://widget.deezer.com/widget/auto/album/${enc(d.deezer_id)}?tracklist=true" allow="encrypted-media; clipboard-write"></iframe>`;
    $(".reproductor iframe", dlg)?.focus();
  };
  // U8: anterior / siguiente (botones y flechas del teclado)
  // (el foco se queda en el botón pulsado aunque la ficha se vuelva a pintar; las flechas, en eventos())
  const ir = (paso, boton) => { const otro = NAV_FICHA[pos + paso];
    if (otro) abrirFicha(otro).then(() => { const b = $(boton, dlg); (b && !b.disabled ? b : $(".f-nav button:not(:disabled)", dlg))?.focus(); }); };
  // N3.8: los vecinos (anterior y siguiente) se preparan ya: su detalle y su portada grande, para que pasar de uno a otro sea inmediato
  if (pos >= 0) setTimeout(() => { for (const i of [pos + 1, pos - 1, pos + 2]) { const v = POR_ID[NAV_FICHA[i]]; if (!v) continue;
    (v._detalle || cargarDetalle(v)).catch?.(() => {}); const u = urlGrande(v.portada_grande); if (u) new Image().src = u; } }, 250);
  if (pos >= 0) { $("#fAnterior", dlg).onclick = () => ir(-1, "#fAnterior"); $("#fSiguiente", dlg).onclick = () => ir(1, "#fSiguiente"); }
  // U1: la ficha deja un paso en el historial: "atrás" (el botón del móvil) la cierra sin salir de la web
  dlg.onclose = () => {
    if (FICHA_EN_HISTORIAL) { FICHA_EN_HISTORIAL = false; if (location.hash.includes("disco=")) history.back(); }
    else if (location.hash) history.replaceState(null, "", location.pathname + location.search);
    // N9.94 (F4): si desde la ficha no cambió nada de lo que enseña la lista (ni Mi lista, ni a quién sigues, ni la dirección) no se repinta: «Atrás» deja la lista tal cual
    if (!(FIRMA_AL_ABRIR && FIRMA_AL_ABRIR === firmaLista() && $("#contenido .tarjeta, #contenido [data-id]"))) pintar();
    // N8.5: la lista vuelve al ÚLTIMO disco visto (el navegador devolvía el foco, y con él la pantalla, al primero que se abrió;
    // y «atrás» restaura el scroll de antes de abrir): se recoloca ya y otra vez cuando el navegador ha terminado
    const vistoId = FICHA_ABIERTA;
    let tocado = false; const marca = () => { tocado = true; };
    for (const ev of ["pointerdown", "keydown", "wheel", "touchstart"]) addEventListener(ev, marca, { once: true, passive: true, capture: true });
    // (si se cerró para ir a otra lista o a un artista, esa pantalla empieza arriba)
    const alUltimo = () => { if (tocado || $("#ficha").open || urlEstado() !== LISTA_AL_ABRIR) return;
      const c = [...document.querySelectorAll("#contenido [data-id]")].find(x => x.dataset.id === vistoId);
      // N9.113: solo se recoloca si el disco quedó fuera de la pantalla; si ya se ve (aunque sea en parte: lo tocaron ahí), la lista no se mueve (antes saltaba hasta 355 px al cerrar)
      if (c) { const r = c.getBoundingClientRect(), tope = document.querySelector(".cab")?.getBoundingClientRect().bottom || 0;
        if (r.bottom < Math.max(0, tope) + 40 || r.top > innerHeight - 40) c.scrollIntoView({ block: "center" }); } };
    alUltimo(); for (const ms of [60, 250]) setTimeout(alUltimo, ms);
    if (FOCO_ORIGEN) { FOCO_ORIGEN = false;          // N9.22: el foco vuelve a la tarjeta o fila que abrió la ficha (el listado se repinta al cerrar, el navegador no sabe a cuál)
      const enfocar = () => { if ($("#ficha").open) return; const c = [...document.querySelectorAll("#contenido [data-id]")].find(x => x.dataset.id === vistoId);
        if (c && (!document.activeElement || document.activeElement === document.body)) c.focus({ preventScroll: true }); };
      enfocar(); for (const ms of [0, 60, 250]) setTimeout(enfocar, ms); }
  };
  dlg.onclick = e => { if (e.target === dlg) dlg.close(); };
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = 0; dlg.querySelectorAll(".f-cuerpo, .f-scroll").forEach(x => { x.scrollTop = 0; });   // N8.5: cada disco empieza arriba (antes heredaba el scroll del anterior)
  const conFicha = location.pathname + location.search + "#disco=" + enc(id);
  if (FICHA_EN_HISTORIAL) history.replaceState({ ficha: true }, "", conFicha);      // de una ficha a otra: el mismo paso
  else { history.pushState({ ficha: true }, "", conFicha); FICHA_EN_HISTORIAL = true; }
}

function ampliarPortada(dlg, d) {
  $(".ampliada", dlg)?.remove();
  const img = $(".f-portada img.grande", dlg) || $(".f-portada img:not(.base)", dlg) || $(".f-portada img", dlg);
  const url = (img?.currentSrc || img?.src || d.portada_grande || d.portada || "").replace("/600x600-", "/1000x1000-");
  if (!url) return;
  const v = document.createElement("div");
  v.className = "ampliada"; v.setAttribute("role", "dialog"); v.setAttribute("aria-modal", "true"); v.setAttribute("aria-label", t("ficha.ampliar"));
  v.innerHTML = `<button class="amp-x" aria-label="${t("ficha.cerrar_portada")}">×</button><img src="${esc(url)}" alt="${esc(d.artista + " – " + d.titulo)}">`;
  const cerrar = () => { v.remove(); document.removeEventListener("keydown", tecla, true); $(".f-portada", dlg)?.focus({ preventScroll: true }); };
  const tecla = e => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); cerrar(); } };
  document.addEventListener("keydown", tecla, true);
  v.onclick = cerrar;
  dlg.appendChild(v); $(".amp-x", v).focus();
}

// ------------------------------------------------------------ eventos
function eventos() {
  // N3.6: al apoyar el dedo (o pasar el ratón) sobre un disco ya se piden su detalle y su portada grande, antes de abrirlo
  const precargarFicha = e => { const b = e.target.closest?.("[data-id]"); const d = b && POR_ID[b.dataset.id]; if (!d || d._precargado) return; d._precargado = true;
    if (!d._detalle) cargarDetalle(d).catch(() => {}); const u = urlGrande(d.portada_grande); if (u) new Image().src = u; };
  $("#contenido").addEventListener("pointerdown", precargarFicha, { passive: true });
  $("#contenido").addEventListener("mouseover", precargarFicha, { passive: true });
  $("#contenido").addEventListener("touchstart", precargarFicha, { passive: true });
  // N9.77: lo mismo con el artista: al acercarse a su nombre (ficha, chips de «parecidos», sugerencias) ya se pide su fichero data/artistas/<clave>.json
  const precargarArtista = e => { const b = e.target.closest?.("[data-ir-artista],#fichaArtista,[data-migas-artista],[data-artista]"); if (!b) return;
    const n = b.dataset.irArtista || b.dataset.artista || (b.id === "fichaArtista" || b.hasAttribute("data-migas-artista") ? POR_ID[FICHA_ABIERTA]?.artista : ""); if (n) datosArtista(n); };
  for (const ev of ["pointerdown", "mouseover", "touchstart"]) { $("#contenido").addEventListener(ev, precargarArtista, { passive: true }); $("#ficha")?.addEventListener(ev, precargarArtista, { passive: true }); }
  $("#contenido").addEventListener("click", e => {
    const mc = e.target.closest(".menos-conocidos");
    if (mc) { const r = mc.nextElementSibling; const tp = r.querySelector(":scope > template"); if (tp) { r.innerHTML = tp.innerHTML; } r.hidden = !r.hidden; mc.setAttribute("aria-expanded", String(!r.hidden)); return; }
    const v = e.target.closest(".ver-todo");
    if (v) { e.preventDefault(); Object.assign(estado, JSON.parse(v.dataset.ver), { tandas: 1 }); actualizar(); window.scrollTo({ top: 0 }); return; }
    const ir = e.target.closest("[data-ir-artista]"); if (ir) { irArtista(ir.dataset.irArtista); return; }
    const x = e.target.closest(".tarjeta, .abre-ficha"); if (x) abrirFicha(x.dataset.id);
  });
  $("#q").value = estado.q;
  $("#q").addEventListener("input", e => {
    const v = e.target.value;
    cargarCompleto().then(() => { if ($("#q").value === v) sugerir(v); });
    clearTimeout(TEMP_Q);
    TEMP_Q = setTimeout(() => {           // escribir una búsqueda sale de la página del artista (antes la ignoraba)
      if (estado.artista) { estado.artista = ""; estado.desde = ""; }
      estado.q = e.target.value.trim(); estado.tandas = 1; actualizar(); }, COMPLETO ? ESPERA_BUSQUEDA_MS : 200);      // N9.102-4.1: con el índice entero ya cargado la búsqueda tarda ~40 ms: se espera menos (medido: 216 → ~140 ms hasta el resultado)
  });
  $("#q").addEventListener("keydown", e => {
    const ul = $("#sugerencias"), ops = [...ul.querySelectorAll("[role=option]")];
    if (e.key === "Tab") { cerrarSugerencias(); return; }   // N9.24 (WCAG 2.4.11): la lista no tapa lo que recibe el foco al tabular
    if (ul.hidden || !ops.length) return;
    const i = ops.findIndex(o => o.getAttribute("aria-selected") === "true");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const j = e.key === "ArrowDown" ? (i + 1) % ops.length : (i <= 0 ? ops.length - 1 : i - 1);
      ops.forEach((o, k) => o.setAttribute("aria-selected", k === j)); $("#q").setAttribute("aria-activedescendant", ops[j].id);
      ops[j].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && i >= 0) { e.preventDefault(); elegirSugerencia(ops[i]); }
    else if (e.key === "Escape") { e.preventDefault(); cerrarSugerencias(); }
  });
  // pulsar una sugerencia sin que el buscador pierda antes el foco (se cerraría la lista)
  $("#sugerencias").addEventListener("mousedown", e => e.preventDefault());
  $("#sugerencias").addEventListener("click", e => { const li = e.target.closest("[role=option]"); if (li) elegirSugerencia(li); });
  $("#q").addEventListener("blur", () => setTimeout(cerrarSugerencias, 150));
  $("#buscaSub").addEventListener("input", filtrarSubs);
  const panel = $("#panel");
  // con el panel abierto la página de detrás no se desplaza (en el móvil, deslizar dentro del panel
  // movía la lista de fondo y el panel se descolocaba respecto al dedo)
  // N9.24 (WCAG 2.4.11 y APG): con el panel abierto lo de detrás no recibe el foco (inert) y al cerrar el foco vuelve al botón que lo abrió
  const detras = () => [...document.body.children].filter(n => n !== panel && !/^(SCRIPT|DIALOG)$/.test(n.tagName) && !n.contains(panel));
  const abrir = () => { panel.hidden = false; document.documentElement.classList.add("con-panel");
    detras().forEach(n => n.inert = true);
    $("#abrirFiltros").setAttribute("aria-expanded", "true"); pintarPanel();
    if (INICIO_PENDIENTE) cargarInicio().then(() => { if (!$("#panel").hidden) pintarPanel(); });      // N9.95: las cuentas del panel necesitan el inicio
    $("#cerrarFiltros").focus({ preventScroll: true });
  };
  const cerrar = () => { const abierto = !panel.hidden; panel.hidden = true; document.documentElement.classList.remove("con-panel");
    detras().forEach(n => n.inert = false);
    $("#abrirFiltros").setAttribute("aria-expanded", "false"); if (abierto && !$("#abrirFiltros").hidden) $("#abrirFiltros").focus({ preventScroll: true }); };
  $("#abrirFiltros").onclick = abrir;
  $("#cerrarFiltros").onclick = cerrar;
  $("#aplicar").onclick = cerrar;
  panel.addEventListener("click", e => { if (e.target === panel) cerrar(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !panel.hidden) cerrar(); });
  // G4: seguir / dejar de seguir a un artista (en la ficha y en su página); se actualizan todos sus botones
  document.addEventListener("click", e => {
    const b = e.target.closest("button[data-seguir]"); if (!b) return;
    const a = b.dataset.seguir; alternarSeguir(a);
    document.querySelectorAll("button[data-seguir]").forEach(x => { if (norm(x.dataset.seguir) !== norm(a)) return;
      x.setAttribute("aria-pressed", sigue(a)); x.textContent = t(sigue(a) ? "artista.siguiendo" : "artista.seguir"); });
    toast(t(sigue(a) ? "artista.aviso_seguir" : "artista.aviso_dejar", { nombre: a }));
    if (!$("#ficha").open) pintar();
  });
  // U8: con la ficha abierta, las flechas del teclado pasan al disco anterior o siguiente
  document.addEventListener("keydown", e => {
    const dlg = $("#ficha");
    if (!dlg.open || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.target.closest?.("input, textarea, select")) return;
    const b = e.key === "ArrowLeft" ? $("#fAnterior", dlg) : e.key === "ArrowRight" ? $("#fSiguiente", dlg) : null;
    if (b && !b.disabled) { e.preventDefault(); b.click(); }
  });
  $("#subgeneros").addEventListener("click", e => {
    const i = e.target.closest(".info");
    if (i) { const s = SUB[i.dataset.info]; const p = $("#subInfo"); p.hidden = false;
      p.innerHTML = `<b>${esc(tx(s, "nombre"))}:</b> ${esc(tx(s, "descripcion"))}`; return; }
    const c = e.target.closest(".chip"); if (!c) return;
    const s = c.dataset.s;
    estado.subs.has(s) ? estado.subs.delete(s) : estado.subs.add(s);
    estado.tandas = 1; actualizar();
  });
  $("#fDesde").onchange = e => { estado.desde = e.target.value; actualizar(); };
  $("#fHasta").onchange = e => { estado.hasta = e.target.value; actualizar(); };
  $("#fSello").onchange = e => { estado.sello = e.target.value.trim(); actualizar(); };
  $("#limpiar").onclick = () => { estado.subs.clear(); estado.sello = ""; estado.hasta = ""; estado.desde = restarMeses(HOY, 5);
    estado.notaMin = 0; estado.conResenas = false; estado.misArtistas = false; estado.pais = ""; estado.medio = "";
    estado.orden = "fecha"; estado.destacados = false; estado.tandas = 1;
    // «Limpiar» deja la página como al entrar: también la búsqueda, el género de arriba y el artista (antes seguían puestos)
    estado.q = ""; $("#q").value = ""; estado.familia = "todas"; estado.artista = ""; actualizar(); };
  // U3: nota mínima y solo con reseñas
  $("#notaMin").onclick = e => { const b = e.target.closest("button[data-nmin]"); if (!b) return;
    estado.notaMin = +b.dataset.nmin || 0; estado.tandas = 1; actualizar(); };
  $("#conResenas").onchange = e => { estado.conResenas = e.target.checked; estado.tandas = 1; actualizar(); };
  $("#misArtistas").onchange = e => { estado.misArtistas = e.target.checked; estado.tandas = 1; actualizar(); };
  $("#fPais").onchange = e => { estado.pais = e.target.value; estado.tandas = 1; actualizar(); };
  $("#fMedio").onchange = e => { estado.medio = e.target.value; estado.tandas = 1; actualizar(); };
  // U2: quitar un filtro activo desde su etiqueta
  $("#activos").onclick = e => {
    const m = e.target.closest("button[data-miga]");
    if (m) { nuevoPaso(); Object.assign(estado, { generos: true, subs: new Set(), tandas: 1 }); actualizar(); window.scrollTo({ top: 0 }); return; }
    const b = e.target.closest("button[data-quitar]"); if (!b) return;
    const [tipo, valor] = b.dataset.quitar.split(":");
    if (tipo === "sub") estado.subs.delete(valor);
    else if (tipo === "fechas") { estado.desde = restarMeses(HOY, 5); estado.hasta = ""; }
    else if (tipo === "todo") Object.assign(estado, { familia: "todas", subs: new Set(), sello: "", q: "", destacados: false,
      notaMin: 0, conResenas: false, misArtistas: false, pais: "", medio: "", desde: restarMeses(HOY, 5), hasta: "" });
    else if (tipo === "q") { estado.q = ""; $("#q").value = ""; }
    else if (tipo === "artista") { estado.artista = ""; estado.desde = restarMeses(HOY, 5); }
    else if (tipo === "familia") estado.familia = "todas";
    else estado[tipo] = tipo === "notaMin" ? 0 : tipo === "sello" || tipo === "pais" || tipo === "medio" ? "" : false;
    estado.tandas = 1; actualizar();
  };
  $("#contenido").addEventListener("change", e => { const o = e.target.closest?.("[data-orden-vista]"); if (!o) return; estado.orden = o.value; estado.tandas = 1; actualizar(); });
  $("#orden").onchange = e => { estado.orden = e.target.value; estado.tandas = 1; actualizar(); };
  // el año de «Lo mejor» está en su propia cabecera (W9)
  $("#contenido").addEventListener("click", e => {          // X28: desplegar las listas de fin de año
    const b = e.target.closest("#verListas"); if (b) mostrarListasAnuales(b.dataset.anio);
    const tp = e.target.closest("[data-anio-listas]"); if (tp) mostrarListasAnuales(tp.dataset.anioListas);
    const q = e.target.closest("[data-buscar]"); if (q) { estado.q = q.dataset.buscar; $("#q").value = estado.q; estado.orden = "fecha"; estado.desde = ""; estado.hasta = ""; estado.tandas = 1; actualizar(); }
  });
  $("#contenido").addEventListener("change", e => { if (e.target.id === "anio") { estado.anio = e.target.value; actualizar(); } });
  $("#contenido").addEventListener("click", e => {       // N9.4: salida del estado vacío
    const b = e.target.closest("[data-vacio-salida]"); if (!b) return;
    if (b.dataset.vacioSalida === "novedades") irSeccion("novedades"); else $("#limpiar").click();
  });
  // N9.12: en escritorio (≥ 900 px) los 4 destinos van en la misma fila que la marca y el buscador (una sola barra); en móvil siguen abajo
  const mq900 = matchMedia("(min-width: 900px)"), navSec = $("#secciones");
  const colocarSecciones = () => { if (mq900.matches) { if (navSec.parentNode !== $(".cab-fila")) $(".marca").after(navSec); }
    else if (navSec.parentNode !== document.body) document.body.prepend(navSec); };
  colocarSecciones(); mq900.addEventListener("change", colocarSecciones);
  // N9.22 (APG): las pestañas responden a las flechas (y Inicio/Fin); el foco se queda en la pestaña activada aunque se repinte
  document.addEventListener("keydown", e => {
    const tab = e.target.closest?.('[role="tab"]'); if (!tab || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const lista = tab.closest('[role="tablist"]'); if (!lista) return;
    const tabs = [...lista.querySelectorAll('[role="tab"]')].filter(x => x.offsetParent); const i = tabs.indexOf(tab);
    const j = e.key === "ArrowRight" ? (i + 1) % tabs.length : e.key === "ArrowLeft" ? (i - 1 + tabs.length) % tabs.length : e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : -1;
    if (j < 0) return; e.preventDefault(); const sel = lista.id ? "#" + lista.id : null, destino = tabs[j]; destino.focus(); destino.click();
    setTimeout(() => { const l2 = (sel && document.querySelector(sel)) || document.querySelector('[role="tablist"]:has([aria-selected="true"]:focus)') || lista;
      const t2 = [...l2.querySelectorAll('[role="tab"]')].filter(x => x.offsetParent)[j]; if (t2 && document.activeElement !== t2) t2.focus(); }, 0);
  });
  $("#secciones").onclick = e => { const b = e.target.closest("[data-destino]"); if (b) irSeccion(b.dataset.destino); };
  $("#volver").onclick = () => { if (PASOS > 0) history.back(); else irSeccion("novedades"); };
  $("#btnDest").onclick = () => { estado.destacados = !estado.destacados; estado.tandas = 1; actualizar(); };

  iniciarCopia();
  $("#vRejilla").onclick = () => { VISTA = "rejilla"; local.set("vista", VISTA); actualizar(); };
  $("#vLista").onclick = () => { VISTA = "lista"; local.set("vista", VISTA); actualizar(); };
  $("#vTabla").onclick = () => { VISTA = "tabla"; local.set("vista", VISTA); estado.tandas = 1; actualizar(); };
  $("#rapidos").onclick = $("#rapidosPanel").onclick = e => {
    const f = e.target.closest("button[data-semana]");
    if (f && !f.disabled) { nuevoPaso(); Object.assign(estado, { desde: f.dataset.semana, hasta: finSemana(f.dataset.semana), tandas: 1 }); actualizar(); return; }
    if (e.target.closest("button[data-dest-barra]")) { estado.destacados = !estado.destacados; estado.tandas = 1; actualizar(); return; }
    const b = e.target.closest("button[data-rapido]"); if (!b) return;
    const [, desde, hasta] = rangosRapidos().find(r => r[0] === b.dataset.rapido);
    Object.assign(estado, { desde, hasta, tandas: 1 });
    if (estado.orden === "mejor") estado.orden = "fecha";
    actualizar();
  };
  // X10: el logo vuelve al inicio (Novedades, sin filtros)
  $("#irInicio").onclick = e => {
    e.preventDefault();
    Object.assign(estado, { familia: "todas", subs: new Set(), sello: "", destacados: false, notaMin: 0, conResenas: false,
      misArtistas: false, pais: "", desde: restarMeses(HOY, 5), hasta: "", orden: "fecha" });
    irSeccion("novedades");
  };
  // X12: leyenda de las marcas
  $("#contenido").addEventListener("click", e => { if (e.target.closest(".abre-leyenda")) $("#leyenda").showModal(); });
  $("#cerrarLeyenda").onclick = () => $("#leyenda").close();
  $("#leyenda").addEventListener("click", e => { if (e.target === $("#leyenda")) $("#leyenda").close(); });
  // idioma: se guarda la elección; con el panel o una ficha abiertos, se repintan en el idioma nuevo
  $("#idioma").onchange = async e => {
    const l = e.target.value; local.set("idioma", l);
    if (estado.lang) estado.lang = l;
    await cargarIdioma(l); aplicarTextos(); actualizar();
    if ($("#ficha").open && FICHA_ABIERTA) abrirFicha(FICHA_ABIERTA);
  };
}

// ------------------------------------------------------------ inicio
// U10: primero el índice de inicio (lo que enseña la portada); el completo, después y solo cuando hace falta.
// N9.94 (F3): se pide ya (index.html lo precarga en <head>): antes esperaba hasta 600 ms a las primeras portadas y la cadena HTML → app.js → datos iba en serie.
const IDIOMA_LISTO = cargarIdioma(idiomaInicial()).then(() => aplicarTextos());   // los textos fijos ya en su idioma, sin esperar a los datos
// N9.95 (B2): con `?artista=` (y sin ficha en la dirección) se piden solo base.json (el inicio sin discos, 7 KB) y el fichero del artista (que lleva sus discos);
// si alguno falta (publicación antigua, artista sin fichero) se vuelve al camino de siempre: inicio.json.
const pedirJSON = u => fetch(u).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
const ARTISTA_DIRECTO = new URLSearchParams(location.search).get("artista") && !/disco=/.test(location.hash) ? new URLSearchParams(location.search).get("artista") : "";
const ARRANQUE = (ARTISTA_DIRECTO ? Promise.all([pedirJSON("data/base.json"), datosArtista(ARTISTA_DIRECTO)]).then(([base, art]) => {
  // N9.96: sin fichero de ese artista (y con base.json en la publicación) el artista no existe: se enseña vacío con solo base.json, sin bajar el inicio ni los años (1,8 MB)
  if (!art || !art.d) throw new Error("sin discos en el fichero del artista");      // N9.99: sin red (null) o publicación antigua → camino de siempre; un 404 ya es {d: []} (no existe)
  INICIO_PENDIENTE = true; const k = claveArtista(ARTISTA_DIRECTO); ARTISTA_PROBADO.add(k); ARTISTA_LISTO.add(k);
  return { ...base, discos: art ? art.d : [] };
}).catch(() => { INICIO_PENDIENTE = false; ARTISTA_PROBADO.clear(); ARTISTA_LISTO.clear(); return pedirJSON("data/inicio.json"); }) : pedirJSON("data/inicio.json"));
Promise.all([ARRANQUE, IDIOMA_LISTO])
  .then(([datos]) => {
    DATOS = datos;
    HOY = datos.actualizado;
    FAMA_CORTES = datos.fama_cortes || [];
    COMPLETO = !datos.desde_inicio || !datos.anios;            // sin índice de inicio por años: ya está todo
    RESTO_PENDIENTE = !COMPLETO && !!datos.desde_primera;      // N9.102-4.9
    normalizar(datos.discos);
    if (RESTO_PENDIENTE && datos.radar_discos) { normalizar(datos.radar_discos); for (const d of datos.radar_discos) if (!POR_ID[d.id]) { POR_ID[d.id] = d; RADAR_EXTRA.push(d); RADAR_PEND.add(d); } }
    for (const [fk, f] of Object.entries(datos.familias))
      for (const g of f.grupos) for (const s of g.subs) {
        const prev = SUB[s.id];
        SUB[s.id] = { ...(prev || s), familias: [...new Set([...(prev?.familias || []), fk])] };
      }
    for (const f of Object.values(datos.familias)) for (const g of f.grupos) for (const sb of g.subs)      // N4.18: etiqueta → subgénero (por alias de la taxonomía)
      for (const al of [...(sb.alias || []), claveEtiqueta(sb.nombre || "")]) if (al && !(al in ALIAS_SUB)) ALIAS_SUB[al] = sb.id;
    for (const d of datos.discos) POR_ID[d.id] = d;
    // las sugerencias de sello (~1.400) se crean al tocar el campo, no al abrir la web (eran el 40 % de la página; U10)
    $("#fSello").addEventListener("focus", async () => {
      if ($("#sellos").childElementCount) return;
      await cargarCompleto();
      const sellos = [...new Set(DATOS.discos.map(d => d.sello).filter(Boolean))].sort((a, b) => a.localeCompare(b));
      $("#sellos").innerHTML = sellos.map(s => `<option value="${esc(s)}">`).join("");
    });
    aplicarTextos();

    leerURL();
    if (estado.orden === "mejor" && !DATOS.mejores?.[estado.anio]) estado.anio = anioPorDefecto();   // enlace sin año (o con uno sin datos)

    eventos(); actualizar();
    // el completo se pide en cuanto se usa la página (bajar, tocar, teclado); quien solo mira la portada no lo descarga
    // N9.75: solo bajar (scroll) lo adelanta; tocar un disco (abrir su ficha) o escribir no bajan el año entero: la ficha lleva lo suyo en data/d/<id>.json
    const USO = ["scroll"];
    // N9.75: con conexión lenta o ahorro de datos no se baja el año (722 KB) por tocar la pantalla: se pide cuando lo necesita lo que se hace
    const rapida = conexionRapida();
    const alUsar = () => { for (const ev of USO) removeEventListener(ev, alUsar, true); if (rapida && !estado.artista) setTimeout(() => (window.requestIdleCallback || (f => setTimeout(f, 0)))(() => { if (!FICHA_ABIERTA) cargarRecientes(); }, { timeout: 8000 }), 1500); };      // N9.95: en un hueco, no en pleno gesto
    for (const ev of USO) addEventListener(ev, alUsar, { capture: true, passive: true });
    if (RESTO_PENDIENTE && !INICIO_PENDIENTE && conexionRapida()) setTimeout(() => (window.requestIdleCallback || (f => setTimeout(f, 0)))(cargarResto, { timeout: 3000 }), 800);      // N9.102-4.9: la portada ya está pintada; el resto de la ventana, a mano sin que nadie espere
    if (INICIO_PENDIENTE && conexionRapida()) setTimeout(() => { if (INICIO_PENDIENTE) cargarInicio(); }, 10000);      // N9.95: el inicio, ya a mano por si se sale del artista
    const m = location.hash.match(/disco=([^&]+)/);
    if (m) {            // enlace a un disco: debajo queda la portada, para que "atrás" cierre la ficha y no la web
      history.replaceState(null, "", location.pathname + location.search);
      abrirFicha(decodeURIComponent(m[1]));
    }
    addEventListener("popstate", e => {
      if ($("#ficha").open && !location.hash.includes("disco=")) { FICHA_EN_HISTORIAL = false; $("#ficha").close(); return; }
      // X6: «Atrás» vuelve a la sección o página anterior (y reabre la ficha si se venía de ella)
      PASOS = Math.max(0, (e.state && e.state.app) || 0);
      // N9.113: «atrás» que solo cierra la ficha (la dirección de la lista no cambió) NO repinta: antes se tiraba la lista entera y se rehacía con la primera tanda
      // (99 → 30 tarjetas, scroll a 0 y otra vez abajo: un destello de ~400 ms al cerrar con el botón o el gesto de atrás)
      const antes = urlEstado(); leerURL();
      const igual = urlEstado() === antes && $("#contenido").childElementCount && !$("#contenido[aria-busy]") && VISTAS.actual?.ok;
      $("#q").value = estado.q; if (!igual) conTransicion(actualizar);
      const h = location.hash.match(/disco=([^&]+)/);
      if (h && !$("#ficha").open) { FICHA_EN_HISTORIAL = true; abrirFicha(decodeURIComponent(h[1])); }
    });
    // un enlace a otro disco abierto con la web ya cargada (misma pestaña) también abre su ficha
    addEventListener("hashchange", () => {
      const h = location.hash.match(/disco=([^&]+)/);
      // otro disco aunque haya una ficha abierta (antes se quedaba la anterior)
      if (h && !($("#ficha").open && decodeURIComponent(h[1]) === FICHA_ABIERTA)) abrirFicha(decodeURIComponent(h[1]));
    });
  })
  .catch(err => { const es = $("#estado"); es.hidden = false;
    es.removeAttribute("data-i18n");      // si no, aplicarTextos() lo vuelve a poner en «Cargando discos…» cuando llega el idioma
    document.querySelectorAll(".previa").forEach(e => e.remove());      // N9.61: con la previa estática delante el aviso quedaba oculto (#contenido:has(.previa) #estado)
    es.innerHTML = `${esc(TEXTOS["estado.error"] ? t("estado.error", { error: err.message }) : "No se pudieron cargar los datos.")} <button class="chip reintentar" id="reintentar">${esc(TEXTOS["estado.reintentar"] ? t("estado.reintentar") : "Reintentar")}</button>`;
    $("#reintentar").onclick = () => location.reload(); });

if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));

// cabecera que se esconde al bajar y reaparece al subir (solo pantallas estrechas)
(() => {
  const cab = document.querySelector(".cab");
  if (!cab) return;
  let ultima = window.scrollY, pendiente = false;
  window.addEventListener("scroll", () => {
    if (pendiente) return;
    pendiente = true;
    requestAnimationFrame(() => {
      const y = window.scrollY, estrecha = window.innerWidth < 760;
      const abierto = document.querySelector("dialog[open]") || !document.querySelector("#panel")?.hidden;
      if (!estrecha || y < 160 || abierto) cab.classList.remove("oculta");
      else if (y > ultima + 6) cab.classList.add("oculta");
      else if (y < ultima - 6) cab.classList.remove("oculta");
      ultima = y; pendiente = false;
    });
  }, { passive: true });
  cab.addEventListener("focusin", () => cab.classList.remove("oculta"));
})();
