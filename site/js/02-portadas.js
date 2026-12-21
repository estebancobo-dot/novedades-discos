"use strict";
// Cargador de portadas (N9.94 F6), DOM estable entre pantallas (F4), vistas guardadas, avisos y compartir.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// ------------------------------------------------------------ N9.94 (F6): cargador de portadas
// Antes cada portada era «loading=lazy» del navegador: al lanzar el dedo se pedían todas las que se pasaban a toda velocidad (el 83–87 % acababa fuera de
// pantalla) y las que se quedaban a la vista hacían cola detrás. Ahora la imagen no lleva «src» (solo «data-src»): se pide cuando lleva ESPERA_PORTADA ms
// dentro de una banda del 200 % de la pantalla (≈ 1.500 px, como el «lazy» nativo de Chrome) alrededor de lo visible y, si sale de la banda a medio bajar, se cancela.
// N9.91 (medido con fotogramas): con 40 % y 150 ms las portadas llegaban TARDE al desplazarse a ritmo normal (mediana 133 ms y 31 % del tiempo sin pintar con 400 ms de latencia; antes 0): la banda ha de ser ancha y sin espera.
const ESPERA_PORTADA = 0;
const ESPERANDO = new Map();        // img → temporizador
// N9.114: dirección del scroll (+1 baja, −1 sube). Hacia donde se va se precarga más lejos; hacia atrás, menos.
let DIR_SCROLL = 1, ULTIMO_Y = scrollY, T_PARADA = 0, T_REPOSO = 0;
const EN_VUELO = new Set();         // imágenes pedidas y aún sin llegar
const DIFERIDAS = new Set();        // recortadas al parar el scroll (estaban lejos): se piden de nuevo cuando la pantalla se queda quieta
// N9.114/N9.120: mientras llega la imagen se ve un tono liso (el del hueco de la portada), no el disco de «sin portada» ni un blanco; se quita al llegar o fallar
const ponerMarcador = im => { if (!im.complete) im.style.background = "var(--linea)"; };
const quitarMarcador = im => { im.style.background = ""; };
function pedirPortada(im) {
  if (!im.isConnected || im.dataset.src === undefined) return;
  const r = im.getBoundingClientRect(), vh = innerHeight, delante = DIR_SCROLL > 0 ? r.top : -r.bottom + vh, detras = DIR_SCROLL > 0 ? -r.bottom : r.top - vh;
  const visible = r.bottom > 0 && r.top < vh;
  im.fetchPriority = visible ? "high" : (delante > vh * 2.5 || detras > vh * 0.5) ? "low" : "auto";           // lo que ya se ve, primero; lo lejano (N9.111), el último; hacia atrás, antes que hacia delante
  if (im.dataset.srcset) im.srcset = im.dataset.srcset;
  im.src = im.dataset.src;
  im.dataset.cargando = "1"; DIFERIDAS.delete(im); EN_VUELO.add(im); ponerMarcador(im);
  const fin = () => { EN_VUELO.delete(im); quitarMarcador(im); im.removeAttribute("fetchpriority"); };
  im.addEventListener("load", () => { im.removeAttribute("fetchpriority"); delete im.dataset.cargando; delete im.dataset.src; delete im.dataset.srcset; fin(); OBSERVADOR_PORTADAS?.unobserve(im); }, { once: true });
  im.addEventListener("error", fin, { once: true });
}
function soltarPortada(im) {        // salió de la banda a medio bajar: se cancela (quitar src aborta la petición)
  DIFERIDAS.delete(im);
  if (im.dataset.cargando && !im.complete) { delete im.dataset.cargando; EN_VUELO.delete(im); quitarMarcador(im); im.removeAttribute("srcset"); im.removeAttribute("src"); }
}
// N9.114: al parar el scroll, lo que se pidió por el camino y quedó lejos (más de 2,5 pantallas por delante o 0,75 por detrás) se cancela para que lo que se ve use TODA la red
// (con 4G, una lluvia de peticiones de baja prioridad retrasaba 1–3 s las portadas visibles); lo que sigue en vuelo y ya está a la vista pasa a prioridad alta. Las canceladas se
// vuelven a pedir 700 ms después de quedarse quieta la pantalla (o antes, si el usuario se acerca a ellas).
function alPararScroll() {
  const vh = innerHeight, [atras, delante] = DIR_SCROLL > 0 ? [0.75, 2.5] : [2.5, 0.75];        // pantallas que se conservan detrás y delante
  const lejos = [], visibles = [];
  for (const im of EN_VUELO) {
    if (!im.isConnected || im.complete) { EN_VUELO.delete(im); continue; }
    const r = im.getBoundingClientRect();
    if (r.bottom < -vh * atras || r.top > vh * (1 + delante)) lejos.push(im);
    else if (r.bottom > 0 && r.top < vh && im.fetchPriority !== "high") visibles.push(im);
  }
  for (const im of lejos) { soltarPortada(im); DIFERIDAS.add(im); }
  for (const im of visibles) { im.removeAttribute("src"); im.removeAttribute("srcset"); im.fetchPriority = "high"; if (im.dataset.srcset) im.srcset = im.dataset.srcset; im.src = im.dataset.src; }
  clearTimeout(T_REPOSO); if (DIFERIDAS.size) T_REPOSO = setTimeout(() => { for (const im of [...DIFERIDAS]) { DIFERIDAS.delete(im); if (im.isConnected && im.dataset.src !== undefined && !im.dataset.cargando) pedirPortada(im); } }, 700);
}
addEventListener("scroll", () => {
  const y = scrollY; if (y !== ULTIMO_Y) { DIR_SCROLL = y > ULTIMO_Y ? 1 : -1; ULTIMO_Y = y; }
  clearTimeout(T_PARADA); T_PARADA = setTimeout(alPararScroll, 120);
}, { passive: true });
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
// ------------------------------------------------------------ N9.102-4.7: ventana de tarjetas del listado
// Las tarjetas a más de ~2 pantallas de lo que se ve se VACÍAN (sus nodos se guardan sin tocar en `__nodos`, así las imágenes no se recrean) y conservan la altura
// medida: el listado largo pasa de ~19 elementos por tarjeta a ~1 fuera de la ventana y el scroll no salta. Al acercarse vuelven a su sitio.
// Se activa siempre salvo bajo automatización (las pruebas recorren TODAS las tarjetas del DOM; fluidez.cjs lo activa con window.__VENTANA).
const VENTANA = "IntersectionObserver" in window && (!navigator.webdriver || !!window.__VENTANA);
function ventanaSoltar(c) {
  if (!c.dataset.lejos) return;
  c.replaceChildren(...c.__nodos); c.__nodos = null; c.style.height = ""; delete c.dataset.lejos;
}
const OBSERVADOR_VENTANA = VENTANA ? new IntersectionObserver(es => {
  for (const e of es) {
    const c = e.target;
    if (e.isIntersecting) { ventanaSoltar(c); continue; }
    if (c.dataset.lejos || !c.isConnected || !c.firstChild || c.contains(document.activeElement) || c.closest(".previa")) continue;
    const h = Math.round(e.boundingClientRect.height); if (h < 20) continue;        // sin caja (sección plegada, content-visibility…): no se toca
    c.__nodos = [...c.childNodes]; c.style.height = h + "px"; c.dataset.lejos = "1"; c.replaceChildren();
  }
}, { rootMargin: "200% 0px" }) : null;
function ventanaObservar(raiz) {
  if (!OBSERVADOR_VENTANA) return;
  const cs = raiz.matches?.("#contenido .tarjeta") ? [raiz] : raiz.querySelectorAll ? raiz.querySelectorAll(".tarjeta") : [];
  for (const c of cs) if (c.closest("#contenido")) OBSERVADOR_VENTANA.observe(c);
}
function ventanaRestaurarTodo(raiz) { raiz.querySelectorAll(".tarjeta[data-lejos]").forEach(ventanaSoltar); }
if (VENTANA) {        // al cambiar el ancho las alturas guardadas dejan de valer: se vuelve a medir todo
  let t0; addEventListener("resize", () => { clearTimeout(t0); t0 = setTimeout(() => {
    const cs = [...document.querySelectorAll("#contenido .tarjeta")]; cs.forEach(c => { ventanaSoltar(c); OBSERVADOR_VENTANA.unobserve(c); });
    cs.forEach(c => OBSERVADOR_VENTANA.observe(c)); }, 250); });
}
function registrarPortadas(raiz) {
  ventanaObservar(raiz);
  const ims = raiz.matches?.("img[data-src]") ? [raiz] : raiz.querySelectorAll ? raiz.querySelectorAll("img[data-src]") : [];
  for (const im of ims) { if (OBSERVADOR_PORTADAS) OBSERVADOR_PORTADAS.observe(im); else pedirPortada(im); }
  const directas = raiz.querySelectorAll ? raiz.querySelectorAll(".portada img[src]") : [];          // las primeras llevan «src» desde el principio: también tienen marcador mientras llegan
  for (const im of directas) if (!im.complete && !EN_VUELO.has(im)) { ponerMarcador(im); const f = () => quitarMarcador(im); im.addEventListener("load", f, { once: true }); im.addEventListener("error", f, { once: true }); }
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
  VISTAS.guardadas.set(a.k, { ...a, nodos, clases: main.className, scroll: Math.round(VISTAS.yPrevio ?? scrollY), aviso: ULTIMO_AVISO });
  while (VISTAS.guardadas.size > VISTAS.MAX) VISTAS.guardadas.delete(VISTAS.guardadas.keys().next().value);
  VISTAS.yPrevio = null;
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
  anunciar(v.aviso); pintarMeses(); conectarMas(); seguirPerezosa();
  VISTAS.volverY = v.scroll; scrollTo(0, v.scroll);      // (volverY: el «ir arriba» de irSeccion/irArtista, que va justo después, no lo deshace)
  return true;
}
function ponerHTML(main, html) { if (!guardarVista(main)) { ventanaRestaurarTodo(main); guardarImagenes(main); } main.replaceChildren(plantilla(html)); }
// lo que se añade al final de una pantalla (el resto de la portada, tras las primeras tarjetas) reutiliza igual las imágenes
function anadirHTML(main, html) { main.append(plantilla(html)); }
{       // todas las pantallas escriben «main.innerHTML = …»: pasan por ponerHTML (sin tocar los ~15 sitios que lo hacen)
  const main = $("#contenido"), desc = Object.getOwnPropertyDescriptor(Element.prototype, "innerHTML");
  Object.defineProperty(main, "innerHTML", { configurable: true, get() { return desc.get.call(this); }, set(v) { ponerHTML(this, String(v)); } });
}
// N9.115: «Todas», un año… piden datos que aún no están (1–6 s con 4G): main queda con aria-busy y la lista vieja a media opacidad, sin ninguna señal de que algo pasa.
// A los 150 ms se pone encima un esqueleto de tarjetas (un elemento aparte: main no se toca porque guarda las pantallas) y se quita cuando llega la lista.
{ const main = $("#contenido"); let espera = 0, caja = null;
  const quitar = () => { clearTimeout(espera); espera = 0; caja?.remove(); caja = null; };
  new MutationObserver(() => {
    if (main.getAttribute("aria-busy") !== "true") { quitar(); return; }
    if (espera || caja || estado.artista) return;
    espera = setTimeout(() => {
      espera = 0; if (main.getAttribute("aria-busy") !== "true" || estado.artista) return;
      const r = main.getBoundingClientRect(), gris = "background:var(--linea);border-radius:";
      caja = document.createElement("div"); caja.id = "esqueletoLista"; caja.setAttribute("aria-hidden", "true");
      caja.style.cssText = `position:absolute;z-index:1;box-sizing:border-box;left:${r.left + scrollX}px;top:${r.top + scrollY}px;width:${r.width}px;height:${Math.min(r.height, innerHeight * 1.5)}px;overflow:hidden;background:var(--fondo)`;
      const cuadricula = document.createElement("div");          // (lo que late es la cuadrícula; el fondo de la caja es opaco para tapar la lista vieja)
      cuadricula.style.cssText = "padding:16px var(--gutter);display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:18px 16px;align-content:start";
      cuadricula.innerHTML = Array.from({ length: 12 }, () => `<div><div style="aspect-ratio:1;${gris}var(--radio)"></div><div style="height:13px;width:80%;margin-top:10px;${gris}6px"></div><div style="height:11px;width:55%;margin-top:7px;${gris}6px"></div></div>`).join("");
      caja.append(cuadricula); document.body.append(caja);
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches) cuadricula.animate([{ opacity: 1 }, { opacity: .55 }, { opacity: 1 }], { duration: 1400, iterations: Infinity });
    }, 150);
  }).observe(main, { attributes: true, attributeFilter: ["aria-busy"] });
}
function toast(texto) {
  const t = $("#toast"); t.textContent = texto; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 2200);
}
async function compartir(titulo, texto, url) {
  try { if (navigator.share) { await navigator.share({ title: titulo, text: texto, url }); return; } } catch (e) { return; }
  try { await navigator.clipboard.writeText(url); toast(t("comun.enlace_copiado")); } catch (e) { prompt(t("comun.copia_enlace"), url); }
}
