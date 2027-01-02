"use strict";
// Cargador de portadas (N9.94 F6), DOM estable entre pantallas (F4), vistas guardadas, avisos y compartir.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// ------------------------------------------------------------ N9.94 (F4): DOM estable entre pantallas
// Cada pantalla se hace con «main.innerHTML = …»: antes quitaba las ~150 imágenes ya descargadas y creaba otras 150 (al volver de una ficha o de un artista).
// Ahora las imágenes de las tarjetas que siguen (mismo disco y misma portada) se REUTILIZAN: se guardan al quitar la pantalla vieja y se colocan en la nueva.
const PISCINA_IMG = new Map();      // «id|portada» → [<img> ya creadas] (las más recientes; tope para no crecer sin fin)
const claveImg = im => im.dataset.srcOriginal || im.getAttribute("src") || null;
function guardarImagenes(main) {
  for (const im of main.querySelectorAll("img")) {
    if (!im.dataset.srcOriginal) im.dataset.srcOriginal = im.getAttribute("src") ?? "";
    const k = claveImg(im); if (!k || (im.complete && im.getAttribute("src") && !im.naturalWidth)) continue;     // las rotas no se guardan
    const l = PISCINA_IMG.get(k) || []; l.push(im); PISCINA_IMG.delete(k); PISCINA_IMG.set(k, l);      // (un disco puede salir en varias secciones: una imagen por sitio)
  }
  for (let n = [...PISCINA_IMG.values()].reduce((a, l) => a + l.length, 0); n > 400; n--) { const [k, l] = PISCINA_IMG.entries().next().value; l.shift(); if (!l.length) PISCINA_IMG.delete(k); }
}
// La foto que ya está bajada (prepararFoto) se pone ella misma. Otra igual recién escrita salía vacía en el primer dibujo, aunque estuviera en la caché: así lo hace Chrome 161 (el 158 no; 2-ene).
// Si ya está puesta en otra pantalla no se le quita; a una ficha anterior, sí
function ponerLaBajada(img, ficha = false) {
  const ya = img && FOTOS.listas.get(claveFoto({ src: img.getAttribute("src"), srcset: img.getAttribute("srcset") || "", sizes: img.sizes })); if (!ya?.complete || !ya.naturalWidth || ya.parentNode && !(ficha && ya.closest(".f-portada"))) return;
  for (const { name, value } of [...img.attributes]) if (!/^(src|srcset|sizes)$/.test(name)) ya.setAttribute(name, value);
  img.replaceWith(ya); verEntera(ya);
}
function plantilla(html) {       // el HTML ya hecho nodos, con las imágenes de la piscina en lugar de las nuevas
  const tpl = document.createElement("template"); tpl.innerHTML = html;
  for (const nueva of tpl.content.querySelectorAll("img")) {
    const origen = nueva.getAttribute("src") ?? "";
    const k = origen, l = PISCINA_IMG.get(k), vieja = l?.shift();
    if (!vieja) { ponerLaBajada(nueva); continue; }
    if (!l.length) PISCINA_IMG.delete(k);
    vieja.dataset.srcOriginal = origen;
    for (const a of ["sizes", "alt", "onerror", "data-alt"]) if (nueva.hasAttribute(a)) vieja.setAttribute(a, nueva.getAttribute(a)); else vieja.removeAttribute(a);
    if (vieja.hasAttribute("srcset") && nueva.hasAttribute("srcset") && vieja.getAttribute("srcset") !== nueva.getAttribute("srcset")) vieja.setAttribute("srcset", nueva.getAttribute("srcset")); nueva.replaceWith(vieja);
  }
  return tpl.content;
}
// N9.102-4.3 (W3): al pasar de una pantalla a otra de distinta familia (Novedades → artista, → Lo mejor, → Próximos…), la pantalla vieja NO se destruye: sus nodos se
// guardan sin tocar (imágenes, manejadores, estado) y «Atrás» o volver a la sección los pone de nuevo sin rehacer HTML (sin parpadeo y con el desplazamiento de antes).
// Se guarda solo una pantalla completa (no «cargando» ni a medias) y se descarta si cambió algo guardado o los datos (VISTAS.ver). Dentro de una misma familia
// (filtrar, ordenar, buscar) se sigue reutilizando la piscina de imágenes de arriba.
const familiaVista = () => { if (estado.generos) return null; const p = paginaActual(); return p ? (p[0] === "q" ? "q" : p.join(" ")) : enPortada() ? "portada" : seccionActual(); };
function claveVista() {
  if (estado.generos) return null;
  // (cada campo con su valor por defecto igual al que deja leerURL(): al volver con «Atrás» la clave debe salir idéntica; «tandas» no entra, se guarda aparte)
  const camp = ["familia", "subs", "desde", "hasta", "sello", "q", "orden", "destacados", "milista", "notaMin", "conResenas", "misArtistas", "artista", "unoPorArtista", "pais", "medio", "anio",
    "vistaProx", "mesCal", "diaCal", "discoTipo", "discoOrden", "discoQ", "periodo", "mesRanking", "artistaOrden", "discografiaEntera", "verProximos", "lista", "listaClase"];
  const neutro = { familia: "todas", discoOrden: "nuevo", periodo: "anio", orden: "fecha", artistaOrden: "fecha" };
  return JSON.stringify([LANG, VISTA, camp.map(c => { const v = ["anio", "periodo", "mesRanking", "lista", "listaClase"].includes(c) && estado.orden !== "mejor" ? "" : estado[c]; return v instanceof Set ? [...v].sort().join(",") : (v === neutro[c] ? "" : v) || ""; })]);
}
const depVista = () => estado.artista ? artistaDe(estado.artista) : null;
function guardarVista(main) {
  const a = VISTAS.actual;
  if (!a || !a.ok || !a.k || a.k === VISTAS.pendiente || a.f === VISTAS.familia || !main.childNodes.length) return false;
  const nodos = [...main.childNodes];
  VISTAS.guardadas.delete(a.k);
  VISTAS.guardadas.set(a.k, { ...a, nodos, aviso: ULTIMO_AVISO });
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
  main.className = v.clases; main.replaceChildren(...v.nodos);      // (las clases, las de cuando se pintó: al guardarla ya son las de la pantalla siguiente, y volvía con la maquetación del artista)
  estado.tandas = v.tandas; olvidarHuecos(); FILA = null;
  const { nodos, aviso, ...actual } = v; VISTAS.actual = actual;
  anunciar(v.aviso); conectarMas(); seguirPerezosa(); ponerMandos();
  for (const n of main.querySelectorAll(".saltos")) if (n.marcar) PESTANAS.add(n);
  return true;
}
function ponerHTML(main, html) {
  html = CABECERA + html; CABECERA = ""; const saltos = () => estado.sello && saltosSello(main);
  if (!guardarVista(main)) guardarImagenes(main);
  main.replaceChildren(plantilla(html)); saltos(); soloLoQueSeVe(main);
}
// N9.633: con mala conexión, al abrir solo se bajan las fotos que se ven (styles.css, `.abriendo`); las demás, cuando ya están o en cuanto se baja. El navegador pedía a la vez
// tres pantallas y las de la primera tardaban un segundo más
function soloLoQueSeVe(main) {
  if (!document.documentElement.classList.contains("abriendo")) return;
  for (const i of main.getElementsByTagName("img")) { const r = i.parentNode.getBoundingClientRect(); if (r.top >= innerHeight) return; if (r.left < innerWidth) i.loading = "eager"; }
}
// N9.635: una lista larga va en trozos de filas enteras. En cuanto un trozo se ha colocado una vez se apunta su alto y el navegador deja de colocarlo y pintarlo mientras está lejos
// (content-visibility, styles.css; sigue en la página: «buscar en la página» lo encuentra). Con 3.000 discos recorridos bajaba a 14 fotogramas por segundo y volver a la pestaña tardaba 1,6 s.
const ANCHA = matchMedia("(min-width: 900px)"), ESTRECHA = matchMedia("(max-width: 559px)");
function enTrozos(ds, grande = false, una = d => tarjeta(d)) {      // 12 y 60 dan filas enteras con cualquier número de columnas; el disco grande ocupa dos sitios o, si va a todo el ancho, su propio trozo
  const max = ANCHA.matches ? 60 : 12, solo = grande && VISTA === "rejilla" && (ESTRECHA.matches || document.documentElement.dataset.estilo === "escenario");
  let h = ""; for (let i = 0, n = solo ? 1 : grande && VISTA === "rejilla" ? max - 1 : max; i < ds.length; i += n, n = max) { const de = ESCRITOS, l = ds.slice(i, i + n); h += trozo(l, () => `<div class="rejilla trozo${de > 1 && de < DISCOS_POR_TANDA && ESTRECHA.matches ? " nuevo" : ""}" data-de="${de}">${l.map((d, j) => grande && !i && !j ? enCarril(d) : una(d)).join("")}</div>`); }
  return h;
}
// Mensaje 678: una lista mide desde el principio lo que ocupan TODOS sus discos. Antes solo contaban los ya escritos: se llegaba a un final falso, con el pie de la página, y salían más.
// Los primeros se escriben; los demás dejan un hueco con su alto, que se escribe al acercarse. La diferencia entre el alto calculado y el de verdad la absorbe el hueco vecino: nada se mueve
const HUECOS = new Map(), SIN_ESCRIBIR = $("#contenido").getElementsByClassName("hueco"), LEJANOS = $("#contenido").getElementsByClassName("lejos"),
  NUEVOS = $("#contenido").getElementsByClassName("nuevo");      // al cambiar de lista, lo que cae fuera de la pantalla se coloca con el móvil libre (medirTrozos) o al bajar: colocarlo todo era la mitad de lo que tardaba un filtro
let N_HUECO = 0, ESCRITOS = 0, RELLENO = 0, FILA = null;
function trozo(ds, html, tag = "div", n = ds.length) {      // `n`: los que se ven (en un día, los menos conocidos van plegados)
  const de = ESCRITOS; ESCRITOS += ds.length; if (de < discosPorTanda()) return html();
  HUECOS.set(++N_HUECO, { ds, html, n }); return `<${tag} class="hueco" data-hueco="${N_HUECO}"></${tag}>`;
}
const deHueco = el => HUECOS.get(+el.dataset.hueco);
function olvidarHuecos() {      // los de pantallas que ya no existen
  if (HUECOS.size < 6000) return; const vivos = new Set();
  for (const n of [$("#contenido"), ...[...VISTAS.guardadas.values()].flatMap(v => v.nodos)]) n.querySelectorAll?.(".hueco").forEach(x => vivos.add(+x.dataset.hueco));
  for (const k of HUECOS.keys()) if (!vivos.has(k)) HUECOS.delete(k);
}
// Cuánto mide cada fila, según las que ya están escritas: de ahí sale el alto de cada hueco y el de lo que aún no se ha bajado (`#mas`)
function reservar() {
  const main = $("#contenido"), mas = $("#mas"); if (!SIN_ESCRIBIR.length && !mas && !SEM_FALTAN.length) return;
  const semanas = [...main.querySelectorAll('[data-seccion="recientes"] > .semana')], escritas = semanas.filter(x => !x.matches(".hueco, .semana-falta"));
  if (semanas.length) { const alto = FILA?.semana || escritas.reduce((s, x) => s + x.getBoundingClientRect().height, 0) / escritas.length; if (alto) { FILA = { semana: alto }; for (const x of semanas) if (x.matches(".hueco, .semana-falta") && !x.style.height) x.style.height = `${Math.round(alto)}px`; } return; }
  if (!FILA) {      // se mide una vez por pantalla: si cambiara al llegar datos, la página cambiaría de alto con el dedo puesto
    const todas = [...main.querySelectorAll(".trozo, .dia > .rejilla:not([hidden]), .ranking-lista")], l = todas.filter(x => !x.matches(".nuevo") && !x.previousElementSibling?.matches(".con-grande")).slice(0, 8);
    let alto = 0, filas = 0, aire = 0, col = 1;
    for (const x of l.length ? l : todas) {
      const c = getComputedStyle(x), n = [...x.children].filter(h => !h.matches(".hueco")); if (!n.length) continue;
      col = c.display === "grid" ? c.gridTemplateColumns.split(" ").length : 1; aire = c.display === "grid" && parseFloat(c.rowGap) || 0;
      alto += n.at(-1).getBoundingClientRect().bottom - n[0].getBoundingClientRect().top + aire; filas += Math.ceil(n.length / col);
    }
    if (!alto) return; FILA = { alto: alto / filas, aire, col };
  }
  const mide = n => Math.max(0, Math.ceil(n / FILA.col) * FILA.alto - FILA.aire);
  for (const x of NUEVOS) x.style.containIntrinsicHeight ||= `${mide(x.childElementCount)}px`;
  for (const x of SIN_ESCRIBIR) if (!x.style.height) x.style.height = `${mide(deHueco(x)?.n || 0)}px`;
  if (mas) mas.style.setProperty("--falta", `${Math.max(0, mide(+mas.dataset.faltan || 0) + FILA.aire - (FILA.cedido || 0))}px`);      // con la separación de la última fila escrita; el botón no añade la suya (la tabla encogía 20 px al llegar lo último)
}
const primerHueco = (y, l = SIN_ESCRIBIR) => { let a = 0, b = l.length; while (a < b) { const m = (a + b) >> 1; if (l[m].getBoundingClientRect().bottom > y) b = m; else a = m + 1; } return a; };
// Lo que no mide lo calculado se lo queda un hueco o, si no hay, lo que falta por bajar (`#mas`): la página no cambia de alto
// Si el hueco es más pequeño que la diferencia, el resto pasa al siguiente en la misma dirección: antes se perdía y la página crecía de golpe (country, 1-ene) Nunca a cero: un bloque sin alto junta sus dos márgenes y la página encogía 14 px
function cederAlto(vecino, dif, paso = 1) {
  for (let v = vecino, i = -1; v && Math.abs(dif) > .05; v = SIN_ESCRIBIR[i]) {
    const h = parseFloat(v.style.height) || 0, queda = Math.max(1, h - dif); v.style.height = `${queda}px`; dif -= h - queda;
    if (Math.abs(dif) <= .05) return;
    if (i < 0) { i = [...SIN_ESCRIBIR].indexOf(v); if (i < 0) break; }
    i += paso;
  }
  if (Math.abs(dif) <= .05) return;
  if (FILA && $("#mas")) { FILA.cedido = (FILA.cedido || 0) + dif; reservar(); }
}
// El hueco que absorbe la diferencia de alto: el de al lado o, en la portada, la semana que aún no ha llegado
function vecinoDe(els, i, arriba) {      // `i`: el primero de `els` en SIN_ESCRIBIR. Si por su lado ya no queda ninguno (el final de la portada), el del otro: sin él la página encogía
  const de = arriba => {
    let v = SIN_ESCRIBIR[arriba ? i - 1 : i + els.length]; const el = arriba ? els[0] : els.at(-1); if (v || !el.dataset.semana) return v;
    for (v = el; (v = arriba ? v.previousElementSibling : v.nextElementSibling);) if (v.matches(".semana-falta")) return v;
  };
  return de(arriba) || (arriba || !$("#mas") ? de(!arriba) : null);      // por debajo, antes lo que falta por bajar (`#mas`) que un hueco de arriba: movía lo que se está viendo
}
const primerHuecoDe = el => { const y = el.getBoundingClientRect().bottom; let i = primerHueco(y - .5); while (SIN_ESCRIBIR[i] && SIN_ESCRIBIR[i] !== el) i++; return i; };
function nodosDeHueco(el) { const h = deHueco(el), nuevo = h && (h.hecho || plantilla(h.html())); HUECOS.delete(+el.dataset.hueco); return nuevo ? [...nuevo.children] : []; }
// Escribir un trozo no mueve lo que se está viendo. Si por su lado ya no queda ningún hueco que se quede la diferencia, la absorbe uno del otro y el disco que se miraba se iba 281 px hacia abajo o 509 hacia arriba
// (2-ene); el navegador no siempre lo sujeta. `y`: dónde estaba el borde que toca con lo que se ve: el de abajo si se escribe por encima, el de arriba si es por debajo
const seVen = n => n.filter(x => x.getClientRects().length);      // los menos conocidos de un día van plegados: no ocupan sitio y no sirven para medir
function sujetar(y, n, arriba) {
  if (!n.length || arriba && y > innerHeight / 2) return;
  const d = (arriba ? n.at(-1).getBoundingClientRect().bottom : n[0].getBoundingClientRect().top) - y; if (Math.abs(d) <= 1) return;
  const s = scrollY; scrollBy({ top: d, behavior: "instant" }); PASO[1] += scrollY - s;      // no es que se haya bajado deprisa
}
function escribirHueco(i, arriba) {
  const el = SIN_ESCRIBIR[i], vecino = vecinoDe([el], i, arriba), { height: antes, top, bottom } = el.getBoundingClientRect(), nodos = nodosDeHueco(el); el.replaceWith(...nodos);
  const n = seVen(nodos), dif = n.length ? n.at(-1).getBoundingClientRect().bottom - n[0].getBoundingClientRect().top - antes : -antes;
  cederAlto(vecino, dif, arriba ? -1 : 1); sujetar(arriba ? bottom : top, n, arriba);
}
// Varios huecos seguidos de una vez: se miden todos, se escriben todos y se mide el resultado una sola vez. De uno en uno, el navegador recalculaba la página cinco veces por trozo y bajando
// deprisa cada imagen de la pantalla tardaba 67 ms en vez de 17: no llegaba y se veía el fondo (mensaje 710)
function escribirHuecos(els, arriba) {
  if (els.length === 1) return escribirHueco(primerHuecoDe(els[0]), arriba);
  const i = primerHuecoDe(els[0]), vecino = vecinoDe(els, i, arriba), top = els[0].getBoundingClientRect().top, bottom = els.at(-1).getBoundingClientRect().bottom, antes = bottom - top, puestos = [];
  for (const el of els) { const n = nodosDeHueco(el); el.replaceWith(...n); puestos.push(...n); }
  const n = seVen(puestos), dif = n.length ? n.at(-1).getBoundingClientRect().bottom - n[0].getBoundingClientRect().top - antes : -antes;
  cederAlto(vecino, dif, arriba ? -1 : 1); sujetar(arriba ? bottom : top, n, arriba);
}
function rellenar() {      // lo que se ve, ya; lo que viene, con el móvil libre y empezando por lo más cercano
  const L = laLista(); if (L) return mirarLista(L);      // N9.706: la lista por filas (02b-lista.js) lleva lo suyo
  const alto = innerHeight, deprisa = FOTOS.ritmo > DEPRISA, abajo = alto * (deprisa ? 4 : 1.5), quitar = [];
  if (SEM_FALTAN.length) pedirSemanas(alto);
  if (scrollY) colocarNuevos();
  for (let i = primerHueco(-alto, LEJANOS), el; (el = LEJANOS[i]) && el.getBoundingClientRect().top < alto * 2; i++) quitar.push(el);      // de un salto, el aviso de `LEJOS` llega un fotograma tarde: en blanco
  for (let vuelta = 0; vuelta < 5; vuelta++) {      // (si lo escrito mide menos que su hueco, entra otro)
    const l = []; for (let i = primerHueco(-alto / 2), el; (el = SIN_ESCRIBIR[i]) && el.getBoundingClientRect().top < abajo; i++) l.push(el);
    if (!l.length) break;
    const encima = l.filter(el => el.getBoundingClientRect().bottom < alto / 2), debajo = l.slice(encima.length);
    if (debajo.length) escribirHuecos(debajo, false); if (encima.length) escribirHuecos(encima, true);
  }
  for (const el of quitar) el.classList.remove("lejos");
  if (SIN_ESCRIBIR.length) RELLENO ||= alVagar(seguirRellenando);
}
function seguirRellenando(plazo) {
  RELLENO = 0; let hecho = 0; if (FOTOS.ritmo > DEPRISA) return mirarFrenada();      // en marcha, solo lo que se va a ver (`rellenar`); al frenar se sigue
  do {
    const i = primerHueco(0), abajo = SIN_ESCRIBIR[i], encima = SIN_ESCRIBIR[i - 1], hasta = (abajo || encima)?.dataset.semana ? innerHeight * 3 : MARGEN_LISTA;
    if (abajo && abajo.getBoundingClientRect().top < innerHeight + hasta) escribirHueco(i, false); else if (encima && encima.getBoundingClientRect().bottom > -hasta) escribirHueco(i - 1, true); else { if (hecho) alVagar(medirTrozos); return; }
    hecho++;
  } while (plazo?.timeRemaining?.() > 8);
  RELLENO = alVagar(seguirRellenando); alVagar(medirTrozos);
}
// La portada tiene desde el principio el sitio y el título de TODAS sus semanas; cada una pide solo lo suyo al acercarse. Antes se bajaban en fila, de un mes en un mes, y al llegar
// al final se veía más de 4 s un círculo sobre el fondo (mensajes 710 y 713; N9.702)
const SEM_FALTAN = $("#contenido").getElementsByClassName("semana-falta"), SEM_EN_CAMINO = new Set(), SEMANAS = { mirados: 0, de: new Map() };
function discosDeSemana(k) {      // solo se miran los discos que han llegado desde la última vez
  const l = DATOS.discos; if (SEMANAS.mirados > l.length) Object.assign(SEMANAS, { mirados: 0, de: new Map() });
  for (; SEMANAS.mirados < l.length; SEMANAS.mirados++) { const d = l[SEMANAS.mirados]; if (esFuturo(d)) continue; const s = lunes(d.fecha); if (!SEMANAS.de.has(s)) SEMANAS.de.set(s, []); SEMANAS.de.get(s).push(d); }
  return ordenFama([...(SEMANAS.de.get(k) || [])]);
}
const huecoDeSemana = k => { HUECOS.set(++N_HUECO, { ds: SEM_TOP.get(k)?.ds || discosDeSemana(k), html: () => semanaHTML(k), n: 0, semana: k }); return N_HUECO; };
// Al ir bajando, los discos de una semana se piden a tres márgenes y sus fotos a dos y medio (dos tercios de segundo a 9000 px/s): pedir los datos ya cerca era pedir las fotos cuando ya se veían (24-41 % sin pintar a 9000 px/s). Con tope
// por distancia: contar «las 12 siguientes» acababa bajando la web entera
function pedirSemanas(alto) {
  const m = FOTOS.movida && !redLenta() ? MARGEN_LISTA : 0, antes = m * 3 || alto, cerca = []; let urge = false;
  for (let i = primerHueco(-antes, SEM_FALTAN), el; el = SEM_FALTAN[i]; i++) { const r = el.getBoundingClientRect(); if (r.top >= alto + antes) break; cerca.push([el, r.top > alto ? r.top - alto : -r.bottom]); }      // a cuánto de lo que se ve; negativo: se ve
  for (const [el, lejos] of cerca.sort((a, b) => a[1] - b[1])) {
    const pide = lejos < (m * 2.5 || alto) ? ponerSemana(el) : faltaDeSemana(el.dataset.semana); if (!pide.length) continue;
    if (lejos <= 0) urge = true; if (lejos <= 0 || !urge && (lejos < m || !SEM_EN_CAMINO.size)) traerSemana(el.dataset.semana, pide);      // lo que se ve, lo primero y sin compartir la conexión; lo lejano, de una en una
  }
}
function ponerSemana(el) {      // con sus discos ya bajados deja de faltar; si no, devuelve lo que hay que pedir
  const k = el.dataset.semana, pide = faltaDeSemana(k); if (pide.length) return pide;
  if (!anioTraido(k.slice(0, 4)) && FALLOS.has(k.slice(0, 4)) && !SEM_TOP.has(k) && !discosDeSemana(k).length) return pide;      // no se pudo bajar: se queda su sitio y el aviso ofrece reintentar
  el.dataset.hueco = huecoDeSemana(k); el.classList.replace("semana-falta", "hueco"); return pide;
}
function traerSemana(k, pide) {
  if (SEM_EN_CAMINO.has(k)) return; SEM_EN_CAMINO.add(k);
  Promise.all(pide.map(f => f())).then(() => { SEM_EN_CAMINO.delete(k); if (!SEM_FALTAN.length) return; if (NAV.sitio) ponerSitio(); else rellenar(); revisarFotos(); });
}
function rellenarTodo() { while (SIN_ESCRIBIR.length) escribirHueco(0, false); }      // para las pruebas que cuentan todos los discos
function escribirDisco(id) { const L = laLista(); if (L) return irADisco(L, id); const i = [...SIN_ESCRIBIR].findIndex(x => deHueco(x)?.ds.some(d => d.id === id)); if (i >= 0) escribirHueco(i, true); }
const idsLista = () => laLista() ? idsDeLista(laLista()) : [...new Set([...document.querySelectorAll("#contenido :is([data-id], .hueco)")].flatMap(x => x.dataset.id || (deHueco(x)?.ds || []).map(d => d.id)))];
// Una lista larga: todo lo que ya se tiene (`aSalvo`), y lo demás se añade cuando se baja. Devuelve si falta algo por bajar; `null` si cambia algo de lo ya puesto: se pinta entera
function listaLarga(orden, ordenar, anadir) {
  let puestos = aSalvo(orden); const contar = () => { estado.tandas = Math.max(1, Math.ceil(puestos.length / discosPorTanda()) - 1); };
  contar();
  VISTAS.lista = () => {
    const otra = aSalvo(ordenar(losQuePasan())); if (otra.length < puestos.length || puestos.some((d, i) => d !== otra[i])) return null;
    ESCRITOS = Math.max(puestos.length, discosPorTanda()); const mas = otra.slice(puestos.length); if (!mas.length && aMedias()) return true;      // ya se añadieron en el aviso anterior: antes se repintaba la lista entera con el dedo encima (28-dic)
    if (mas.length) anadir(mas); puestos = otra; contar(); const m = $("#mas"); if (m) m.dataset.faltan = Math.max(0, (totalPerezoso() ?? puestos.length) - puestos.length);
    return aMedias();
  };
}
const botonMas = (puestos, total) => aMedias() ? `<button class="mas" id="mas" data-faltan="${Math.max(0, (total ?? 0) - puestos)}">${t("comun.ver_mas")}</button>` : "";
function colocarNuevos() { while (NUEVOS.length) { NUEVOS[0].style.containIntrinsicHeight = ""; NUEVOS[0].classList.remove("nuevo"); } }
function medirTrozos() {
  if (FOTOS.ritmo > DEPRISA) return mirarFrenada();
  colocarNuevos(); const l = [...document.querySelectorAll("#contenido .trozo:not(.medido)")];
  l.map(x => [x, x.getBoundingClientRect().height]).forEach(([x, alto]) => { if (alto) { x.style.containIntrinsicHeight = `auto ${alto}px`; x.classList.add("medido"); LEJOS.observe(x); } });
}
// Mensaje 667: el navegador vuelve a dibujar un trozo cuando ya casi se ve y, bajando o subiendo deprisa, la pantalla se quedaba en blanco. Se decide aquí, con mucho más margen
const LEJOS = new IntersectionObserver(es => { for (const e of es) e.target.classList.toggle("lejos", !e.isIntersecting); }, { rootMargin: "8000px 0px" });
let ANCHO_TROZOS = innerWidth;
addEventListener("resize", () => {      // girar el móvil cambia el alto de todos, también en las pantallas guardadas
  if (innerWidth === ANCHO_TROZOS) return; ANCHO_TROZOS = innerWidth;
  for (const n of [$("#contenido"), ...[...VISTAS.guardadas.values()].flatMap(v => v.nodos)]) n.querySelectorAll?.(".trozo.medido").forEach(x => { LEJOS.unobserve(x); x.classList.remove("medido", "lejos"); x.style.containIntrinsicHeight = ""; });
  for (const x of [...SIN_ESCRIBIR, ...SEM_FALTAN]) x.style.height = ""; FILA = null; reservar(); rellenar();
  alVagar(medirTrozos);
});
for (const m of [ANCHA, ESTRECHA]) m.addEventListener("change", () => { if (DATOS && $("#contenido .trozo")) pintar(); });      // otras columnas: otros trozos
function pintarMas() {
  const a = VISTAS.actual, main = $("#contenido"), alto = () => main.getBoundingClientRect().height, antes = alto(), quedan = a?.lista && a.ver === VISTAS.ver ? a.lista() : null;
  if (quedan === null) { NAV.sitio = sitioActual(); pintar(); return; }
  const sinBajar = +$("#mas")?.dataset.faltan;      // un año que no se pudo bajar: su sitio sobra
  a.tandas = estado.tandas; if (!quedan) { observadorMas?.disconnect(); $("#mas")?.remove(); }
  // con los discos de otro año entran los títulos de sus meses, que lo reservado no cuenta: country cambiaba 1.100 px de golpe con el dedo puesto (28-dic)
  reservar(); if (quedan || !sinBajar) cederAlto(quedan ? null : SIN_ESCRIBIR[SIN_ESCRIBIR.length - 1], alto() - antes, -1);
  if (quedan) conectarMas(); else { rellenar(); alVagar(medirTrozos); }
}
// lo que se añade al final de una pantalla (el resto de la portada, tras las primeras tarjetas) reutiliza igual las imágenes
function anadirHTML(main, html) { main.append(plantilla(html)); }
{       // todas las pantallas escriben «main.innerHTML = …»: pasan por ponerHTML (sin tocar los ~15 sitios que lo hacen)
  const main = $("#contenido"), desc = Object.getOwnPropertyDescriptor(Element.prototype, "innerHTML");
  Object.defineProperty(main, "innerHTML", { configurable: true, get() { return desc.get.call(this); }, set(v) { ponerHTML(this, String(v)); } });
}
// N9.115: «Todas», un año… piden datos que aún no están (1–6 s con 4G): main queda con aria-busy y la lista vieja a media opacidad, sin ninguna señal de que algo pasa.
// Lo normal son 0,1–0,3 s: la pantalla de antes se queda quieta y se cambia una sola vez (mensaje 597: el esqueleto a los 0,15 s salía y se iba en cada toque, un parpadeo gris).
// Si pasa de 1,2 s se pone encima un esqueleto de tarjetas (un elemento aparte: main no se toca porque guarda las pantallas) y se quita cuando llega la lista.
{ const main = $("#contenido"); let espera = 0, caja = null;
  const quitar = () => { clearTimeout(espera); espera = 0; caja?.remove(); caja = null; };
  new MutationObserver(() => {
    if (main.getAttribute("aria-busy") !== "true") { quitar(); return; }
    if (espera || caja || estado.artista) return;
    espera = setTimeout(() => {
      espera = 0; if (main.getAttribute("aria-busy") !== "true" || "amedias" in main.dataset || estado.artista) return;      // `amedias`: lo que se ve ya es lo nuevo y solo se completa; no se tapa
      const r = main.getBoundingClientRect(), gris = "background:var(--linea);border-radius:";
      caja = document.createElement("div"); caja.id = "esqueletoLista"; caja.setAttribute("aria-hidden", "true");
      caja.style.cssText = `position:absolute;z-index:1;box-sizing:border-box;left:${r.left + scrollX}px;top:${r.top + scrollY}px;width:${r.width}px;height:${Math.min(r.height, innerHeight * 1.5)}px;overflow:hidden;background:var(--fondo)`;
      const cuadricula = document.createElement("div");          // (lo que late es la cuadrícula; el fondo de la caja es opaco para tapar la lista vieja)
      cuadricula.style.cssText = "padding:16px var(--gutter);display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:18px 16px;align-content:start";
      cuadricula.innerHTML = Array.from({ length: 12 }, () => `<div><div style="aspect-ratio:1;${gris}var(--radio)"></div><div style="height:13px;width:80%;margin-top:10px;${gris}6px"></div><div style="height:11px;width:55%;margin-top:7px;${gris}6px"></div></div>`).join("");
      caja.append(cuadricula); document.body.append(caja);
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches) cuadricula.animate([{ opacity: 1 }, { opacity: .55 }, { opacity: 1 }], { duration: 1400, iterations: Infinity });
    }, 1200);
  }).observe(main, { attributes: true, attributeFilter: ["aria-busy"] });
}
// N9.635, N9.705: cada foto de la lista se pide al acercarse, unas tres pantallas antes. Lo avisa el navegador (IntersectionObserver), que no ocupa el procesador; en qué orden bajan lo decide
// también él: primero las que se ven. Hasta el 1-ene se recorría la página entera con cada foto que llegaba y se pedían hasta 360 por delante: en un Android de verdad eso paraba la página y,
// al bajar a ritmo normal, la portada se quedaba del color del fondo el 30 % del tiempo (mensajes 719 y 720). Con mala conexión, lo que haga el navegador por su cuenta.
const MARGEN_LISTA = 3000;      // cuánto antes se piden las fotos y se escribe el trozo siguiente de una lista
// Se vigila cada bloque (un trozo, una tira…) y no cada foto: vigilar mil fotos costaba más que pedirlas. De una tira, primero las que caben; el resto, cuando la tira ya se ve
// Mientras bajan solas las que se ven tras frenar (primeroLoQueSeVe), las demás no: su bloque se apunta y se vuelve a mirar después. Portada a portada, porque un bloque que se ve puede medir varias pantallas
const pedirDe = (bloque, hasta) => {
  for (const i of bloque.getElementsByTagName("img")) {
    if (i.loading !== "lazy") continue; const r = (CORTADAS || hasta !== Infinity) && i.getBoundingClientRect();
    if (CORTADAS && (r.bottom < 0 || r.top > innerHeight)) CORTADAS.bloques.add(bloque); else if (!r || r.left < hasta) i.loading = "eager";
  }
};
const CERCA = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { CERCA.unobserve(e.target); const tira = e.target.matches(".carril"); pedirDe(e.target, tira ? innerWidth : Infinity); if (tira) A_LA_VISTA_TIRA.observe(e.target); } }, { rootMargin: `${MARGEN_LISTA}px 0px` });
const A_LA_VISTA_TIRA = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { A_LA_VISTA_TIRA.unobserve(e.target); pedirDe(e.target, Infinity); } });
const CERCA_FILA = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { CERCA_FILA.unobserve(e.target); pedirDe(e.target, Infinity); } }, { rootMargin: `${MARGEN_LISTA * 2 / 3}px 0px` });      // en la tabla caben el triple de discos en el mismo sitio: con el margen de las tarjetas, las que se ven esperaban detrás de otras cien
const BLOQUES = ".carril, .rejilla, tr, .ranking-lista > li, .portada";
function vigilarFotos(nodo) {
  if (!ABIERTA || redLenta() || document.documentElement.classList.contains("abriendo") || !nodo.querySelectorAll || nodo.closest(".filas")) return;
  for (const x of [...nodo.matches(BLOQUES) ? [nodo] : [], ...nodo.querySelectorAll(BLOQUES)]) if (!x.parentElement?.closest(`${BLOQUES}, .filas`)) (x.matches("tr") ? CERCA_FILA : CERCA).observe(x);
}
// Lo que se ve y casa con `sel`. Se baja por la página solo por donde se ve: preguntar el sitio de todos los elementos obligaba a colocar también lo que está lejos
function aLaVista(sel, raiz = $("#contenido"), debajo = 0, l = []) {
  for (const x of raiz.children) {
    const r = x.getBoundingClientRect(); if ((r.width || r.height) && (r.bottom <= 0 || r.top >= innerHeight + debajo || r.right <= 0 || r.left >= innerWidth)) continue;
    if (x.matches(sel)) l.push(x); aLaVista(sel, x, debajo, l);
  }
  return l;
}
// Las demás (las de las pantallas a las que se puede ir, 07b-destinos.js) se bajan aparte y pocas a la vez, para no quitar sitio a las de la lista
const POR_SI_ACASO = 6;
// Al bajar: hasta dónde se adelantan las fotos de los trozos que aún no están puestos y cuántas a la vez. En movimiento, 15.000 px: con 7.000, un mes a 9.000 px/s dejaba el 30 % sin llegar. Entre dos
// pasadas del dedo (medio segundo, cuando el móvil está libre) solo lo cercano; al segundo y medio de parar, nada: quien se ha quedado mirando no gasta datos en lo que quizá no vea
const A_LA_VEZ = 20, PAUSA_DEDO = 300, PARADO = 1500;      // 20 a la vez dan los mismos 0 huecos que 40 y piden una quinta parte menos (78 fotos y no 94 en el recorrido de fluidez.cjs)
// Las de Deezer no cuentan: con su web atascada (1,5 s por foto), las suyas ocupaban los sitios y a las nuestras les faltaba hasta el 5 %
const enMarcha = () => { let n = 0; for (const im of FOTOS.enCurso) if (!esDeezer(im.src)) n++; return n; };
const porDelante = () => performance.now() - PASO[0] > PAUSA_DEDO ? MARGEN_LISTA : MARGEN_LISTA * 5;
let ABIERTA = false, LISTO_LO_VISTO = false;      // LISTO_LO_VISTO: hasta que se ha preparado lo que se ve (07b-destinos.js), de la lista solo las fotos que vienen justo detrás
const FOTOS = { ritmo: 0, tarda: 300, previas: [], grandes: [], pausa: 0, listas: new Map(), enCurso: new Set(), cola: [], tic: 0, movida: false };
const alVagar = window.requestIdleCallback ? f => requestIdleCallback(f, { timeout: 150 }) : f => setTimeout(f, 30);
const revisarFotos = () => { if (FOTOS.cola.length || FOTOS.previas.length || document.documentElement.classList.contains("abriendo")) FOTOS.tic ||= alVagar(() => { FOTOS.tic = 0; pedirFotos(); }); };
function enCurso(img) {
  if (img.complete || FOTOS.enCurso.has(img)) return;
  const t0 = performance.now(), fin = img.acabar = cortada => { if (cortada !== true) FOTOS.tarda += (performance.now() - t0 - FOTOS.tarda) / 8; clearTimeout(plazo); FOTOS.enCurso.delete(img); pedirGrandes(); revisarFotos(); seguirAdelantando(); }, plazo = setTimeout(fin, 8000);      // una que no contesta no ocupa el sitio para siempre
  FOTOS.enCurso.add(img); img.addEventListener("load", fin, { once: true }); img.addEventListener("error", fin, { once: true });
}
const claveFoto = ({ src, srcset, sizes }) => srcset ? `${srcset}|${sizes}` : src;      // con su medida: la misma portada en el calendario y en su tarjeta son dos ficheros
function prepararFoto({ src, srcset = "", sizes = "" }) {
  const k = claveFoto({ src, srcset, sizes }); if (!src || FOTOS.listas.has(k)) return;
  const im = new Image(); if (srcset) { im.sizes = sizes; im.srcset = srcset; } im.src = src;
  FOTOS.listas.set(k, im); if (FOTOS.listas.size > 800) FOTOS.listas.delete(FOTOS.listas.keys().next().value);
  im.foto = { src, srcset, sizes }; enCurso(im); return im;
}
// Las fotos grandes de los discos que se ven, por si se toca uno: de dos en dos. Eran hasta 24 a la vez (190 KB cada una) y, con una conexión normal, la del disco tocado esperaba 1,1 s detrás de las demás (mensaje 699)
const GRANDES_A_LA_VEZ = 2;
function pedirGrandes() {
  let caben = GRANDES_A_LA_VEZ; for (const im of FOTOS.enCurso) if (im.esGrande) caben--;
  while (caben > 0 && FOTOS.grandes.length && performance.now() >= FOTOS.pausa) { const im = prepararFoto(FOTOS.grandes.shift()); if (im) { im.esGrande = true; caben--; } }
}
// Se ha tocado algo: lo que se estaba bajando por si acaso se corta y deja sitio a la foto que se va a ver (`claves`). Lo de la lista se pide de nuevo después
function dejarPaso(...claves) {
  FOTOS.pausa = performance.now() + 600; setTimeout(() => { pedirGrandes(); revisarFotos(); seguirAdelantando(); }, 610); if (laLista()) cortarLejos(laLista(), "todas");
  for (const im of [...FOTOS.enCurso]) {
    const k = im.foto && claveFoto(im.foto); if (!k || claves.includes(k)) continue;
    FOTOS.listas.delete(k); if (im.esGrande) FOTOS.grandes.push(im.foto); else FOTOS.cola.unshift(im.foto);
    im.removeAttribute("srcset"); im.src = ""; im.acabar();
  }
}
// Al frenar: las portadas que se quedaron a medio bajar al pasar por ellas se cortan, las que han quedado delante bajan solas y después se sigue con las demás. A 9.000 px/s había de 48 a 65
// a medias y, con 20 Mbit/s, lo que se estaba viendo tardaba 2,3 s y ahora 0,7 (2-ene). Se corta una sola vez, al frenar: cortar mientras se baja dejaba huecos (23-dic)
let CORTADAS = null;
function primeroLoQueSeVe() {
  const alto = innerHeight, delante = [], lejos = []; if (CORTADAS || $("#ficha").open || laLista()) return;
  for (const i of $("#contenido").getElementsByTagName("img")) {
    if (i.complete) continue;
    const r = i.getBoundingClientRect(); if (r.bottom < -alto / 2 || r.top > alto * 1.5) { if (i.loading === "eager" || redLenta()) lejos.push(i); } else if (r.bottom > 0 && r.top < alto && r.left < innerWidth && r.right > 0) delante.push(i);      // las que se ven cuentan todas: también las «lazy», que las pide el navegador
  }
  const seVe = e => { const r = e?.getBoundingClientRect(); return r && r.bottom > 0 && r.top < alto; };
  if (!delante.length && ![...SEM_FALTAN, $("#mas")].some(seVe)) return;      // ni falta una foto ni se esperan los datos de los discos que tocan aquí
  const ven = new Set(delante.map(i => claveFoto({ src: i.getAttribute("src"), srcset: i.getAttribute("srcset"), sizes: i.sizes })));
  for (const im of [...FOTOS.enCurso]) if (im.foto && !ven.has(claveFoto(im.foto))) { FOTOS.listas.delete(claveFoto(im.foto)); im.removeAttribute("srcset"); im.src = ""; im.acabar(); }
  const y = scrollY; CORTADAS = { bloques: new Set(), fotos: lejos.map(i => { const de = { srcset: i.getAttribute("srcset"), src: i.getAttribute("src") }; i.loading = "lazy"; for (const k in de) i.removeAttribute(k); return [i, de]; }) };
  const sigue = () => {
    if (!CORTADAS) return; const { fotos, bloques } = CORTADAS; CORTADAS = null; clearTimeout(plazo); removeEventListener("scroll", mueve);
    for (const [i, de] of fotos) { for (const k in de) if (de[k]) i.setAttribute(k, de[k]); const b = i.closest(".carril") || i.closest(BLOQUES); if (b) bloques.add(b); }
    if (!redLenta()) for (const b of bloques) { const o = b.matches("tr") ? CERCA_FILA : CERCA; o.unobserve(b); o.observe(b); }
    revisarFotos(); seguirAdelantando();
  }, mueve = () => { if (Math.abs(scrollY - y) > alto) sigue(); }, plazo = setTimeout(sigue, 3000);      // se ha vuelto a mover; y una que no contesta no para a las demás
  addEventListener("scroll", mueve, { passive: true });
  let faltan = delante.length; for (const i of delante) { const ya = () => { if (!--faltan) sigue(); }; i.addEventListener("load", ya, { once: true }); i.addEventListener("error", () => ya(), { once: true }); }
}
// Las fotos que se verán primero en la pantalla que viene se piden antes de pintarla. No se las espera: la pantalla cambia ya (mensaje 714)
const fotosAntes = pares => { for (const [d, tamanos] of pares) if (d?.portada) prepararFoto(fotosDe(portadaHTML(d, false, tamanos))[0]); };
const fotosDe = (html, enTira = 1e3) => { const x = document.createElement("template"); x.innerHTML = html; for (const e of x.content.querySelectorAll(`.carril > :nth-child(n + ${enTira + 1})`)) e.remove(); return [...x.content.querySelectorAll("img")].map(i => ({ src: i.getAttribute("src"), srcset: i.getAttribute("srcset") || "", sizes: i.sizes })); };
function pedirFotos() {
  if (document.hidden || typeof DATOS === "undefined" || !DATOS || !ABIERTA || performance.now() < FOTOS.pausa) return;
  const raiz = document.documentElement.classList;
  if (raiz.contains("abriendo")) { const imgs = ($("#ficha")?.open ? $("#ficha") : $("#contenido")).getElementsByTagName("img"); if (!imgs.length || [...imgs].some(i => i.loading === "eager" && !i.complete)) return; abierto(); }      // las que se ven, primero (soloLoQueSeVe)
  if (!redLenta()) for (const l of [FOTOS.cola, FOTOS.previas]) while (l.length && FOTOS.enCurso.size < POR_SI_ACASO) prepararFoto(l.shift());      // `cola`: las que se cortaron al tocar algo (dejarPaso)
}
// Mientras se baja, los trozos que vienen se preparan fuera de la página, uno cada vez que el móvil está libre, y se piden sus fotos. Al llegar se pone ese mismo trozo, ya hecho: nada se
// calcula dos veces. Con 20 Mbit/s y a 9.000 px/s, pedirlas solo a tres pantallas dejaba la mitad sin llegar
function adelantar() {
  FOTOS.turno = 0; if (CORTADAS || !FOTOS.movida || !ABIERTA || document.hidden || $("#ficha").open || performance.now() < FOTOS.pausa || performance.now() - PASO[0] > PARADO || redLenta()) return;      // parado, basta con lo que ya hay a tres pantallas
  for (let i = primerHueco(0), el; el = SIN_ESCRIBIR[i]; i++) {
    const h = deHueco(el); if (!h || h.hecho) continue; if (enMarcha() >= A_LA_VEZ || el.getBoundingClientRect().top > innerHeight + porDelante()) return;
    h.hecho = plantilla(h.html()); const caben = Math.ceil(innerWidth / 130);      // de una tira, las que se verán al llegar; las demás, cuando se vea (A_LA_VISTA_TIRA)
    for (const x of h.hecho.querySelectorAll("img")) { const e = x.closest(".carril > *"); if (!e || [...e.parentElement.children].indexOf(e) < caben) prepararFoto({ src: x.getAttribute("src"), srcset: x.getAttribute("srcset") || "", sizes: x.sizes }); }
    FOTOS.turno = alVagar(adelantar); return;
  }
  seguirLista();
}
// Se acaba lo que ya está en la lista: la tanda siguiente se añade antes de llegar. Sin haber bajado, solo si sus datos ya están aquí
function seguirLista() {
  const mas = $("#mas"); if (ABIERTA && mas?.onclick && !$("#ficha").open && !redLenta() && performance.now() >= FOTOS.pausa && (FOTOS.movida || listaParcialValida(estado.tandas + 1))) mas.onclick();
}
const seguirAdelantando = () => { if (laLista()) return fotosDeLista(laLista()); if (FOTOS.movida && (SIN_ESCRIBIR.length || $("#mas"))) FOTOS.turno ||= alVagar(adelantar); };
function abierto() { document.documentElement.classList.remove("abriendo"); vigilarFotos($("#contenido")); seguirAdelantando(); }
// Mensaje 710: mientras se va deprisa solo se escribe lo que se va a ver (`rellenar`); medir trozos y adelantar trabajo, al frenar. Con todo a la vez el navegador no llegaba a dibujar y se
// veía el fondo (en fanzine, todo amarillo)
const DEPRISA = 4;      // px por milisegundo: unas cinco pantallas por segundo
const PARADA = [40, 150];      // ni 40 px en 150 ms: lo que se ve ya es lo que se va a quedar viendo. Entre dos golpes de rueda o de dedo hay una décima quieta, y cortar en cada una dejaba sin pintar lo de delante
let FRENADA = 0;
// frenar es que entre dos dibujos de la pantalla se haya movido poco, también si el dedo la para en seco (ahí no llega ningún aviso más)
function mirarFrenada() {
  if (FRENADA) return;
  let y = scrollY, t0 = performance.now(), frenando = false, quieta = [y, t0]; const mirar = t => {
    const v = Math.abs(scrollY - y) / Math.max(1, t - t0); y = scrollY; t0 = t; if (Math.abs(y - quieta[0]) > PARADA[0]) quieta = [y, t];
    if (v > DEPRISA) { frenando = false; FRENADA = requestAnimationFrame(mirar); return; }
    if (!frenando) { frenando = true; FOTOS.ritmo = v; rellenar(); revisarFotos(); alVagar(medirTrozos); }
    if (t - quieta[1] < PARADA[1]) { FRENADA = requestAnimationFrame(mirar); return; }
    FRENADA = 0; primeroLoQueSeVe();
  };
  FRENADA = requestAnimationFrame(mirar);
}
let PASO = [0, 0];      // para saber a qué paso se baja (px por ms)
// Solo cuenta lo que se mueve en la lista o en la ficha: al abrir un género grande su pestaña se coloca sola de lado, se tomaba por «ya está bajando» y las fotos que no se ven quitaban el sitio a las que sí (N9.633)
addEventListener("scroll", e => { if (e.target !== document && !e.target.closest?.("#contenido, #ficha")) return; FOTOS.movida = true; if (document.documentElement.classList.contains("abriendo")) abierto(); const t = performance.now(), dt = t - PASO[0]; if (dt > 30) { FOTOS.ritmo = dt < 500 ? Math.abs(scrollY - PASO[1]) / dt : 0; PASO = [t, scrollY]; } rellenar(); if (FOTOS.ritmo > DEPRISA) mirarFrenada(); revisarFotos(); seguirAdelantando(); }, { passive: true, capture: true });
document.addEventListener("visibilitychange", revisarFotos); { const ya = () => { if (!ABIERTA) { ABIERTA = true; vigilarFotos($("#contenido")); seguirAdelantando(); } revisarFotos(); }; addEventListener("load", ya); setTimeout(() => { abierto(); ya(); }, 2500); }      // con tope: una sola foto lenta de otra web retenía el «load» más de 9 s
document.addEventListener("load", e => { if (e.target.tagName === "IMG") revisarFotos(); }, true);      // (en `document`: el «load» de una foto no llega a `window`)
for (const d of [$("#contenido"), $("#ficha")]) new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) vigilarFotos(n); }).observe(d, { childList: true, subtree: true });
function toast(texto) {
  const t = $("#toast"); t.textContent = texto; t.hidden = false;
  if (t.showPopover) { t.popover = "manual"; if (t.matches(":popover-open")) t.hidePopover(); t.showPopover(); }      // encima de la ficha: es un `dialog` abierto y lo tapaba
  clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; if (t.showPopover) t.hidePopover(); }, 2200);
}
async function compartir(titulo, texto, url) {
  try { if (navigator.share) { await navigator.share({ title: titulo, text: texto, url }); return; } } catch (e) { return; }
  copiar(url, "comun.enlace_copiado", "comun.copia_enlace");
}
async function copiar(texto, aviso, aMano) {      // si el navegador no deja copiar, se enseña el texto para copiarlo a mano
  try { await navigator.clipboard.writeText(texto); toast(t(aviso, { texto })); return true; } catch (e) { prompt(t(aMano), texto); return false; }
}
