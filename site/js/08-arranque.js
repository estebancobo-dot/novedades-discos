"use strict";
// Eventos y arranque (debe ir el último): enlaza la interfaz y pide los datos.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// ------------------------------------------------------------ eventos
// tocar un disco, un artista o un enlace de la pantalla
function eventosContenido() {
  // N3.6: al apoyar el dedo (o pasar el ratón) sobre un disco ya se piden su detalle y su portada grande, antes de abrirlo
  // (80 ms después: quien apoya el dedo para bajar no la pide, el navegador avisa con `pointercancel`)
  let esperaFicha = 0;
  const precargarFicha = e => { const b = e.target.closest?.("[data-id]"), d = b && POR_ID[b.dataset.id]; clearTimeout(esperaFicha); if (!d || d._precargado) return;
    esperaFicha = setTimeout(() => { d._precargado = true; adelantarFicha(d); }, 80); };
  for (const ev of ["pointerdown", "mouseover"]) $("#contenido").addEventListener(ev, precargarFicha, { passive: true });
  $("#contenido").addEventListener("pointercancel", () => clearTimeout(esperaFicha), { passive: true });
  // N9.77: lo mismo con el artista: al acercarse a su nombre (ficha, chips de «parecidos», sugerencias) ya se pide su fichero data/artistas/<clave>.json
  const precargarArtista = e => { const b = e.target.closest?.("[data-ir-artista],#fichaArtista,[data-migas-artista],[data-artista]"); if (!b) return;
    const n = b.dataset.irArtista || b.dataset.artista || (b.id === "fichaArtista" || b.hasAttribute("data-migas-artista") ? POR_ID[FICHA_ABIERTA]?.artista : ""); if (n) datosArtista(n); };
  for (const ev of ["pointerdown", "mouseover", "touchstart"]) { $("#contenido").addEventListener(ev, precargarArtista, { passive: true }); $("#ficha")?.addEventListener(ev, precargarArtista, { passive: true }); }
  $("#contenido").addEventListener("click", e => {
    const mc = e.target.closest(".menos-conocidos");
    if (mc) { const r = mc.nextElementSibling; if (r.dataset.plegados) { r.innerHTML = r.dataset.plegados.split(" ").map(i => tarjeta(POR_ID[i])).join(""); r.removeAttribute("data-plegados"); }      // N9.635: se escriben al desplegarlos; antes, unas cien tarjetas por semana que nadie veía
      r.hidden = !r.hidden; mc.setAttribute("aria-expanded", String(!r.hidden)); return; }
    const f = e.target.closest("button[data-semana]"); if (f) { nuevoPaso(); Object.assign(estado, { desde: f.dataset.semana, hasta: f.dataset.hasta, }); mostrar(); return; }
    if (e.target.closest("[data-compartir-sello]")) { compartir(estado.sello, estado.sello, location.href); return; }
    const sg = e.target.closest("[data-sub-pagina]"); if (sg) { nuevoPaso(); Object.assign(estado, sinFiltros(), { subs: new Set([sg.dataset.subPagina]) }); mostrar(); return; }
    const v = e.target.closest(".ver-todo[data-ver]");
    if (v) { e.preventDefault(); nuevoPaso(); Object.assign(estado, JSON.parse(v.dataset.ver)); RANGO_PREVIO = null; mostrar(); return; }
    const vb = e.target.closest("[data-vista]"); if (vb) { ponerVista(vb.dataset.vista); return; }
    const is = e.target.closest("[data-ir-sello]"); if (is) { irSello(is.dataset.irSello); return; }
    const ir = e.target.closest("[data-ir-artista]"); if (ir) { irArtista(ir.dataset.irArtista); return; }
    const ol = e.target.closest("[data-olvidar]"); if (ol) { delete MI_LISTA[ol.dataset.olvidar]; local.set("milista", MI_LISTA); MIS_ARTISTAS = null; actualizar(); return; }
    const x = e.target.closest(".tarjeta, .abre-ficha, [data-abrir]"); if (x) abrirFicha(x.dataset.id || x.dataset.abrir);
  });
}
// la caja de buscar y sus sugerencias
function eventosBuscador() {
  $("#q").value = estado.q;
  $("#q").addEventListener("focus", cargarNombres);          // N9.491
  $("#q").addEventListener("input", e => {
    const v = e.target.value;
    clearTimeout(TEMP_Q); ESCRIBIENDO = true;
    if (v.trim() && v.trim().length < 2) { cerrarSugerencias(); return; }          // con una letra no se busca todavía
    const corta = !COMPLETO && /^[\x20-\x7e]*$/.test(v) && (!claveBuscar(v, false) || largoBuscado(v) < (DATOS.buscar?.letras || 0));      // «the w», «wi»: aún se está escribiendo; no se baja todo por eso
    Promise.all([cargarNombres(), corta && !claveBuscar(v, false) ? null : cargarBuscar(v), claveBuscar(v, false) ? cargarCanciones(v) : null]).then(() => { if ($("#q").value === v) sugerir(v); });
    TEMP_Q = setTimeout(() => {           // escribir una búsqueda sale de la página del artista (antes la ignoraba)
      // N9.484: y también de Géneros, Lo mejor y Próximos, que no enseñaban lo buscado («Nada para wilco» en Lo mejor 2026)
      const q = e.target.value.trim(); ESCRIBIENDO = false;
      const fuera = estado.artista || estado.generos || ["mejor", "calendario"].includes(estado.orden);
      if (q && (fuera || !estado.q)) { nuevoPaso(); NAV.busca = true; }
      if (q && fuera) { Object.assign(estado, { artista: "", generos: false, orden: "fecha", desde: "", hasta: "" }); }
      estado.q = q; mostrar(); }, corta && v.trim() ? 900 : COMPLETO || claveBuscar(v, false) ? ESPERA_BUSQUEDA_MS : 200);      // N9.102-4.1: con el índice entero ya cargado la búsqueda tarda ~40 ms: se espera menos (medido: 216 → ~140 ms hasta el resultado)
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
}
// abrir y cerrar el panel de filtros
function eventosPanel() {
  const panel = $("#panel");
  // con el panel abierto la página de detrás no se desplaza (en el móvil, deslizar dentro del panel
  // movía la lista de fondo y el panel se descolocaba respecto al dedo)
  // N9.24 (WCAG 2.4.11 y APG): con el panel abierto lo de detrás no recibe el foco (inert) y al cerrar el foco vuelve al botón que lo abrió
  const detras = () => [...document.body.children].filter(n => n !== panel && !/^(SCRIPT|DIALOG)$/.test(n.tagName) && !n.contains(panel));
  const abrir = () => { if (!panel.hidden) return; abrirCapa(() => cerrar(true)); panel.hidden = false; document.documentElement.classList.add("con-panel");
    detras().forEach(n => n.inert = true);
    $("#abrirFiltros").setAttribute("aria-expanded", "true"); pintarPanel();
    if (estado.orden === "mejor" && !anioCargado(String(estado.anio))) cargarAnios([String(estado.anio)]).then(() => { if (!$("#panel").hidden) pintarPanel(); });      // N9.482: el ranking solo trae sus 100
    // lo que falte lo pide pintarPanel()      // N9.488: la lista puede estar a medias (se baja según se avanza)
    if (INICIO_PENDIENTE || RESTO_PENDIENTE) cargarInicio().then(() => { if (!$("#panel").hidden) pintarPanel(); });      // N9.95: las cuentas del panel necesitan el inicio
    $("#cerrarFiltros").focus({ preventScroll: true });
  };
  const cerrar = deAtras => { const abierto = !panel.hidden; if (abierto && deAtras !== true) dejarCapa(); panel.hidden = true; document.documentElement.classList.remove("con-panel");
    detras().forEach(n => n.inert = false);
    $("#abrirFiltros").setAttribute("aria-expanded", "false"); if (abierto) [$("#abrirFiltros"), $("#filtrosPagina")].find(b => b.offsetParent)?.focus({ preventScroll: true }); };
  $("#abrirFiltros").onclick = $("#filtrosPagina").onclick = abrir;
  $("#cerrarFiltros").onclick = () => cerrar();
  $("#aplicar").onclick = () => cerrar();
  panel.addEventListener("click", e => { if (e.target === panel) cerrar(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !panel.hidden) cerrar(); });
}
// seguir artistas y sellos; flechas en la ficha
function eventosSeguir() {
  // G4: seguir / dejar de seguir a un artista (en la ficha y en su página); se actualizan todos sus botones
  document.addEventListener("click", e => {
    const b = e.target.closest("button[data-seguir]"); if (!b) return;
    const a = b.dataset.seguir; alternarSeguir(a);
    document.querySelectorAll("button[data-seguir]").forEach(x => { if (norm(x.dataset.seguir) !== norm(a)) return;
      x.setAttribute("aria-pressed", sigue(a)); x.textContent = t(sigue(a) ? "artista.siguiendo" : "artista.seguir"); });
    toast(t(sigue(a) ? "artista.aviso_seguir" : "artista.aviso_dejar", { nombre: a }));
    if (!$("#ficha").open) pintar();
  });
  document.addEventListener("click", e => {      // N9.617
    const b = e.target.closest("button[data-seguir-sello]"); if (!b) return;
    const s = b.dataset.seguirSello; alternarSello(s);
    toast(t(sigueSello(s) ? "artista.aviso_seguir" : "artista.aviso_dejar", { nombre: s })); pintar();
  });
  // U8: con la ficha abierta, las flechas del teclado pasan al disco anterior o siguiente
  document.addEventListener("keydown", e => {
    const dlg = $("#ficha");
    if (!dlg.open || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.target.closest?.("input, textarea, select")) return;
    const b = e.key === "ArrowLeft" ? $("#fAnterior", dlg) : e.key === "ArrowRight" ? $("#fSiguiente", dlg) : null;
    if (b && !b.disabled) { e.preventDefault(); b.click(); }
  });
}
// cada filtro del panel y quitar los activos
function eventosFiltros() {
  $("#subgeneros").addEventListener("click", e => {
    const i = e.target.closest(".info");
    if (i) { const s = SUB[i.dataset.info]; const p = $("#subInfo"); p.hidden = false;
      p.innerHTML = `<b>${esc(tx(s, "nombre"))}:</b> ${esc(tx(s, "descripcion"))}`; return; }
    const c = e.target.closest(".chip"); if (!c) return;
    const s = c.dataset.s;
    estado.subs.has(s) ? estado.subs.delete(s) : estado.subs.add(s);
    mostrar();
  });
  $("#fDesde").onchange = e => { estado.desde = e.target.value; mostrar(); };
  $("#fHasta").onchange = e => { estado.hasta = e.target.value; mostrar(); };
  $("#fSello").onchange = e => { estado.sello = e.target.value.trim(); mostrar(); };
  // «Limpiar» deja la página como al entrar: también la búsqueda, el género de arriba y el artista (antes seguían puestos)
  $("#limpiar").onclick = () => { clearTimeout(TEMP_Q); ESCRIBIENDO = false; pasoFiltro(); Object.assign(estado, sinFiltros(), { orden: "fecha" }); mostrar(); };
  // U3: nota mínima y solo con reseñas
  $("#notaMin").onclick = e => { const b = e.target.closest("button[data-nmin]"); if (!b) return;
    estado.notaMin = +b.dataset.nmin || 0; mostrar(); };
  $("#unoEnPanel").onchange = e => { estado.unoPorArtista = e.target.checked; mostrar(); };
  $("#conResenas").onchange = e => { estado.conResenas = e.target.checked; mostrar(); };
  $("#misArtistas").onchange = e => { estado.misArtistas = e.target.checked; mostrar(); };
  // N9.685: al abrir «País» o «Reseñado por» desde la portada se bajan los demás años (al elegir uno harían falta igual) y salen todas las opciones con su número
  for (const x of document.querySelectorAll("#panel [data-linea=pais], #panel [data-linea=medio]")) x.addEventListener("toggle", () => { if (x.open && !COMPLETO && enPortada()) cargarCompleto().then(() => { if (!$("#panel").hidden) pintarPanel(); }); });
  $("#fPais").onchange = e => { estado.pais = e.target.value; mostrar(); };
  $("#fMedio").onchange = e => { estado.medio = e.target.value; mostrar(); };
  // U2: quitar un filtro activo desde su etiqueta
  $("#activos").onclick = e => {
    const b = e.target.closest("button[data-quitar]"); if (!b) return;
    const [tipo, valor] = b.dataset.quitar.split(":"); pasoFiltro();
    if (tipo === "sub") estado.subs.delete(valor);
    else if (tipo === "fechas") { estado.desde = estado.hasta = ""; }
    else if (tipo === "todo") clearTimeout(TEMP_Q), ESCRIBIENDO = false, Object.assign(estado, sinFiltros());
    else if (tipo === "q") { estado.q = ""; $("#q").value = ""; }
    else estado[tipo] = tipo === "notaMin" ? 0 : tipo === "sello" || tipo === "pais" || tipo === "medio" ? "" : false;
    mostrar();
  };
}
// cómo y en qué orden se ven los discos; salidas de una pantalla vacía
function eventosVista() {
  for (const caja of [$("#contenido"), $("#mandos")]) caja.addEventListener("change", e => { const v = e.target.closest?.("[data-vista-sel]"); if (v) ponerVista(v.value); });
  for (const caja of [$("#contenido"), $("#mandos")]) caja.addEventListener("change", e => { const o = e.target.closest?.("[data-orden-vista]"); if (!o) return; pasoFiltro(); estado.orden = o.value; mostrar(); });
  $("#orden").onchange = e => { estado.orden = e.target.value; mostrar(); };
  // el año de «Lo mejor» está en su propia cabecera (W9)
  document.addEventListener("click", e => { const l = e.target.closest("[data-ir-lista]"); if (l) irLista(l.dataset.irLista, l.dataset.anio || estado.anio); });      // N9.643: también desde un disco
  $("#contenido").addEventListener("click", e => {
    const q = e.target.closest("[data-buscar]"); if (q) { nuevoPaso(); Object.assign(estado, sinFiltros(), { q: q.dataset.buscar, orden: "fecha" }); mostrar(); }
  });
  $("#contenido").addEventListener("change", e => { if (e.target.id === "anio") { pasoFiltro(); estado.anio = e.target.value; estado.listaClase = ""; mostrar(); } });
  document.addEventListener("click", e => { if (e.target.closest("[data-reintentar-carga]")) reintentarCarga(); });      // N9.533: en el aviso fijo o dentro de una pantalla vacía
  $("#contenido").addEventListener("click", e => {       // N9.4: salida del estado vacío
    const b = e.target.closest("[data-vacio-salida]"); if (!b) return;
    if (b.dataset.vacioSalida === "novedades") irSeccion("novedades", {}); else $("#limpiar").click();
  });
}
// secciones, pestañas con teclado, abrir el buscador y volver
function eventosCabecera() {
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
  $("#ficha").addEventListener("click", e => { const b = e.target.closest("[data-destino]"); if (b) irSeccion(b.dataset.destino); });
  // Con el teclado, el género elegido se ve entero: el navegador no mueve la fila si ya asoma un trozo, y quedaba debajo del desplegable de fechas (N9.597)
  $("#familias").addEventListener("focusin", e => { if (e.target.matches(":focus-visible")) e.target.scrollIntoView({ block: "nearest", inline: "nearest" }); });
  $("#abrirBuscar").onclick = $("#buscarPagina").onclick = () => { $(".cab").classList.add("buscando"); medirCab(); $("#q").focus(); $("#q").select(); };
  $("#cerrarBuscar").onclick = () => { $("#q").blur(); $(".cab").classList.remove("buscando"); medirCab(); };
  $("#q").addEventListener("blur", () => setTimeout(() => { if (document.activeElement !== $("#q")) { $(".cab").classList.remove("buscando"); medirCab(); } }, 200));      // N9.598: en el móvil, la página del artista lleva la barra del disco; el buscador se abre aquí
  $("#volver").onclick = () => { if (PASOS > 0) return atras();
    const de = paginaActual()?.[0] || ""; if (de === "lista") return irSeccion("mejor", { orden: "mejor", periodo: "listas", anio: estado.anio }); if (!/^(sub:|sello)/.test(de)) return irSeccion(NAV.sec || "novedades");      // quien llega por un enlace no tiene pasos: un género sube a Géneros y un sello a Sellos
    irSeccion("explorar", { generos: de === "sello" ? "sellos" : "1" }); };
  $("#btnDest").onclick = () => { estado.destacados = !estado.destacados; mostrar(); };
}
// N9.632: cuándo se publicó la web y si ya hay otra. La página y los datos salen de lo guardado en el móvil (sw.js): lo recién publicado no se veía hasta la siguiente visita, sin decirlo
const PUBLICADA = () => document.querySelector('meta[name="publicada"]').content;
const VERSION_WEB = { mirada: 0, hay: false };
function pintarPublicada() {
  const p = PUBLICADA(), texto = p ? t("version.publicada", { fecha: new Date(p).toLocaleString(LANG, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) }) : "";
  $("#publicada").textContent = $("#publicadaPie").textContent = texto; $("#publicada").hidden = $("#publicadaPie").hidden = !texto;
}
async function hayVersionNueva() {
  VERSION_WEB.mirada = Date.now();
  try { const r = await fetch("version.json?" + Date.now(), { cache: "no-store" }); return r.ok && (await r.json()).publicada > PUBLICADA(); } catch (e) { return false; }      // sin red: ya se mirará
}
async function ponerVersionNueva() {      // fuera lo guardado, menos las fotos, y a cargar de nuevo
  try { for (const k of await caches.keys()) if (!k.startsWith("portadas-")) await caches.delete(k); } catch (e) { /* modo privado: no hay nada guardado */ }
  location.reload();
}
function vigilarVersion() {
  if (!PUBLICADA()) return;      // en local y en las pruebas la página no lleva fecha
  const mirar = async () => { if (!VERSION_WEB.hay && Date.now() - VERSION_WEB.mirada > 3e5 && document.visibilityState === "visible" && await hayVersionNueva()) { VERSION_WEB.hay = true; pintarAvisos(); } };
  setTimeout(mirar, 1500); setInterval(mirar, 9e5); document.addEventListener("visibilitychange", mirar);
}
// fechas rápidas, logo, leyenda, aspecto e idioma
function eventosAjustes() {
  iniciarCopia();
  $("#rapidos").onclick = $("#rapidosPanel").onclick = e => {
    if (e.target.closest("button[data-dest-barra]")) { pasoFiltro(); estado.destacados = !estado.destacados; mostrar(); return; }
    const b = e.target.closest("button[data-rapido]"); if (!b) return;
    const [, desde, hasta] = rangosRapidos().find(r => r[0] === b.dataset.rapido); pasoFiltro();
    Object.assign(estado, { desde, hasta, destacados: false });      // también si ya era ese: «Todas» es todo
    if (estado.orden === "mejor") estado.orden = "fecha";
    mostrar();
  };
  // X10: el logo vuelve al inicio (Novedades, sin filtros)
  $("#irInicio").onclick = e => {
    e.preventDefault(); irSeccion("novedades", {});
  };
  // X12: leyenda de las marcas
  $("#contenido").addEventListener("click", e => { if (e.target.closest(".abre-leyenda")) { $("#leyenda").showModal(); abrirCapa(() => $("#leyenda").close()); } });
  $("#leyenda").addEventListener("close", dejarCapa);
  $("#cerrarLeyenda").onclick = () => $("#leyenda").close();
  $("#leyenda").addEventListener("click", e => { if (e.target === $("#leyenda")) $("#leyenda").close(); });
  // N9.473: tema claro, oscuro o el del móvil; `ponerTema` está en index.html porque corre antes de pintar
  $("#tema").value = local.get("tema", "auto"); $("#tema").onchange = e => { local.set("tema", e.target.value); ponerTema(e.target.value); };
  // N9.630: el estilo. La letra se baja antes de cambiar: con `font-display: optional`, si no está lista al pintar no entra hasta la siguiente visita
  const hoja = $("#aspecto"), estilos = [...hoja.querySelectorAll("[data-poner-estilo]")];
  const marcarEstilo = () => estilos.forEach(b => { const si = b.dataset.ponerEstilo === document.documentElement.dataset.estilo; b.setAttribute("aria-checked", si); b.tabIndex = si ? 0 : -1; });
  const elegirEstilo = async b => {
    const e = b.dataset.ponerEstilo; local.set("estilo", e); b.focus();
    try { await Promise.race([document.fonts.load(`700 20px ${getComputedStyle(b).getPropertyValue("--titulos").split(",")[0]}`), new Promise(r => setTimeout(r, 1500))]); } catch (x) { /* sin letra propia: la del aparato */ }
    if (local.get("estilo", "") === e) { ponerEstilo(e); marcarEstilo(); }
  };
  hoja.querySelector(".estilos").onclick = e => { const b = e.target.closest("[data-poner-estilo]"); if (b) elegirEstilo(b); };
  hoja.querySelector(".estilos").onkeydown = e => {      // un grupo de opciones: se cambia con las flechas
    const paso = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!paso) return;
    e.preventDefault(); elegirEstilo(estilos[(estilos.indexOf(document.activeElement) + paso + estilos.length) % estilos.length]);
  };
  marcarEstilo();
  $("#abrirAspecto").onclick = async () => {      // cada muestra, con su letra de verdad: se bajan al abrir la hoja (unos 130 KB), no antes
    await Promise.race([Promise.all(estilos.map(b => document.fonts.load(`700 20px ${getComputedStyle(b).getPropertyValue("--titulos").split(",")[0]}`))).catch(() => {}), new Promise(r => setTimeout(r, 400))]);
    pintarSuscribir(); hoja.showModal(); abrirCapa(() => hoja.close());
  };
  hoja.addEventListener("close", dejarCapa);
  $("#cerrarAspecto").onclick = () => hoja.close();
  hoja.addEventListener("click", e => { if (e.target === hoja) hoja.close(); });
  $("#buscarVersion").onclick = async () => { if (await hayVersionNueva()) ponerVersionNueva(); else toast(t("version.al_dia")); };
  // idioma: se guarda la elección; con el panel o una ficha abiertos, se repintan en el idioma nuevo
  $("#idioma").onchange = async e => {
    const l = e.target.value; local.set("idioma", l);
    if (estado.lang) estado.lang = l;
    await cargarIdioma(l); aplicarTextos(); actualizar();
    if ($("#ficha").open && FICHA_ABIERTA) abrirFicha(FICHA_ABIERTA);
  };
}
// en este orden: el de siempre
function eventos() {
  const raiz = document.documentElement.classList;      // ¿teclado o dedo? (styles.css, .con-teclado)
  addEventListener("keydown", () => raiz.add("con-teclado"), { capture: true, passive: true }); addEventListener("pointerdown", () => raiz.remove("con-teclado"), { capture: true, passive: true });
  eventosContenido(); eventosBuscador(); eventosPanel(); eventosSeguir(); eventosFiltros(); eventosVista(); eventosCabecera(); eventosAjustes();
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
}).catch(() => { INICIO_PENDIENTE = false; ARTISTA_PROBADO.clear(); ARTISTA_LISTO.clear(); return pedirJSON("data/inicio.json"); })
  // N9.115: un enlace a «Lo mejor», Mi música, un género o un año antiguo sale de su propio fichero (index.html ya lo pide): basta base.json; el inicio se pide después
  : window.SOLO_BASE ? pedirJSON("data/base.json").then(base => { INICIO_PENDIENTE = true; return { ...base, discos: [] }; }).catch(() => pedirJSON("data/inicio.json")) : pedirJSON("data/inicio.json"));
Promise.all([ARRANQUE, IDIOMA_LISTO])
  .then(([datos]) => {
    DATOS = datos;
    FECHA_DATOS = datos.actualizado; HOY = hoyWeb(FECHA_DATOS);
    SIGUIENDO = Object.fromEntries(Object.values(SIGUIENDO).map(a => [norm(a), a]));      // N9.534: las claves guardadas antes de igualar guiones y apóstrofos
    FAMA_CORTES = datos.fama_cortes || [];
    COMPLETO = !datos.desde_inicio || !datos.anios;            // sin índice de inicio por años: ya está todo
    RESTO_PENDIENTE = !COMPLETO && !!datos.desde_primera;      // N9.102-4.9
    for (const [fk, f] of Object.entries(datos.familias))
      for (const g of f.grupos) for (const s of g.subs) {
        const prev = SUB[s.id];
        SUB[s.id] = { ...(prev || s), familias: [...new Set([...(prev?.familias || []), fk])] };
      }
    normalizar(datos.discos);      // después de SUB: las familias que faltan salen de los subgéneros
    if (RESTO_PENDIENTE && datos.radar_discos) { normalizar(datos.radar_discos); for (const d of datos.radar_discos) if (!POR_ID[d.id]) { POR_ID[d.id] = d; RADAR_EXTRA.push(d); RADAR_PEND.add(d); } }
    for (const f of Object.values(datos.familias)) for (const g of f.grupos) for (const sb of g.subs)      // N4.18: etiqueta → subgénero (por alias de la taxonomía)
      for (const al of [...(sb.alias || []), claveEtiqueta(sb.nombre || "")]) if (al && !(al in ALIAS_SUB)) ALIAS_SUB[al] = sb.id;
    for (const d of datos.discos) POR_ID[d.id] = d;
    // las sugerencias de sello (~1.400) se crean al tocar el campo, no al abrir la web (eran el 40 % de la página; U10)
    $("#fSello").addEventListener("focus", async () => {
      if ($("#sellos").childElementCount) return;
      await cargarNombres();
      const sellos = nombresDe().s.map(x => x.nombre).sort((a, b) => a.localeCompare(b));
      $("#sellos").innerHTML = sellos.map(s => `<option value="${esc(s)}">`).join("");
    });
    aplicarTextos();

    leerURL();
    if (estado.orden === "mejor" && !DATOS.mejores?.[estado.anio]) estado.anio = anioPorDefecto();   // enlace sin año (o con uno sin datos)

    eventos(); NAV.sitio = NAV.sitios[NAV.paso] || null; if (NAV.sitio) estado.tandas = NAV.sitio.tandas || 1;      // al recargar, por donde iba
    const { sitio } = NAV; actualizar();
    vigilarVersion();
    if (typeof iniciarNovedadesArtistas === "function") iniciarNovedadesArtistas();      // N9.118 / N9.106-C11 (09-novedades-artistas.js)
    // N9.482: el año entero (722 KB) ya no se baja «por si acaso» al bajar por la lista: competía con las portadas justo al hacer scroll, y en iPhone siempre
    // (Safari no dice la velocidad de la conexión). Se pide solo cuando hace falta (aniosNecesarios).
    if (RESTO_PENDIENTE && !INICIO_PENDIENTE && conexionRapida()) setTimeout(() => (window.requestIdleCallback || (f => setTimeout(f, 0)))(cargarResto, { timeout: 3000 }), 800);      // N9.102-4.9: la portada ya está pintada; el resto de la ventana, a mano sin que nadie espere
    if (INICIO_PENDIENTE && conexionRapida()) setTimeout(() => { if (INICIO_PENDIENTE) cargarInicio(); }, 10000);      // N9.95: el inicio, ya a mano por si se sale del artista
    const m = location.hash.match(/disco=([^&]+)/);
    if (m) {
      if (history.state?.ficha) FICHA_EN_HISTORIAL = true;      // se recarga con el disco abierto: su paso ya existe
      else history.replaceState(estadoPaso(), "", location.pathname + location.search);      // enlace a un disco: debajo queda la portada, para que «atrás» cierre la ficha y no la web
      abrirFicha(decodeURIComponent(m[1]), { sitio });
    }
    addEventListener("popstate", e => {
      const deHoja = VOLVIENDO_CAPA, vuelta = VOLVIENDO; VOLVIENDO_CAPA = VOLVIENDO = false; NAV.volviendo = 0;
      if (!deHoja) apuntarSitio();
      const p = e.state || {}; PASOS = p.app || 0; NAV.paso = p.paso || ++NAV.ultimo; NAV.sec = p.sec || "";
      if (deHoja) { escribirURL(); return; }      // se cerró una hoja con su botón: debajo está todo igual
      if (CAPA) { const { cerrar } = CAPA; CAPA = null; cerrar(); }      // y sigue: si en la hoja se eligió algo, se vuelve a lo de antes
      const dlg = $("#ficha"), disco = decodeURIComponent(location.hash.match(/disco=([^&]+)/)?.[1] || "");
      if (vuelta && dlg.open) { FICHA_EN_HISTORIAL = !!disco; pasoFicha(FICHA_ABIERTA); return; }      // se abrió otro disco mientras se volvía del anterior: se queda, con su propio paso
      if (vuelta && NAV.nuevo) { escribirURL(); return; }      // o se fue a otra pantalla
      if (dlg.open && !disco) { FICHA_EN_HISTORIAL = false; dlg.close(); }
      // Si debajo está la misma lista no se toca (N9.113); si es otra, vuelve entera y a su sitio
      const antes = urlEstado(); leerURL(); RANGO_PREVIO = null;      // N9.578: al volver, la dirección manda: sin esto, otras fechas apagaban «Destacados»
      const igual = urlEstado() === antes && $("#contenido").childElementCount && !$("#contenido[aria-busy]") && VISTAS.actual?.ok, sitio = NAV.sitios[NAV.paso];
      $("#q").value = estado.q; if (igual) pintarSecciones(); else mostrar(sitio);
      if (disco && !(dlg.open && FICHA_ABIERTA === disco)) { FICHA_EN_HISTORIAL = true; abrirFicha(disco, { sitio }); }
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

// N9.500: la foto de la primera pantalla para la próxima recarga (la pone un guion corto de index.html antes del primer pintado; la web la transforma después sin quitarla).
// Solo la portada sin filtros. Se guarda al esconderse la página (recargar, cambiar de pestaña), así no cuesta nada mientras se usa.
const FOTO_CAB = ["secciones", "familias", "mandos", "rapidos"], FOTO_TARJETAS = 6;
function guardarFoto() {
  try {
    if (!DATOS || location.search || location.hash || estado.generos || estado.artista || seccionActual() !== "novedades" || VISTA !== "rejilla") return;
    const orig = document.querySelector('#contenido > [data-seccion="semana"]'); if (!orig) return;
    const sec = document.implementation.createHTMLDocument("").importNode(orig, true);      // en un documento aparte: una copia en este volvía a pedir cada foto, y la recarga esperaba detrás (N9.635)
    sec.classList.add("previa"); sec.setAttribute("aria-hidden", "true");
    [...sec.querySelectorAll(".tarjeta")].slice(FOTO_TARJETAS).forEach(c => c.remove());
    sec.querySelectorAll("button, a").forEach(b => { b.tabIndex = -1; });
    sec.querySelectorAll("img").forEach(im => { ["style", "onerror", "onload"].forEach(x => im.removeAttribute(x)); im.dataset.previa = "1"; });      // sin `onerror`: puede fallar antes de que exista portadaFallida; al pintar de verdad se vuelve a poner
    // Se guarda con todos los tamaños: index.html quita uno si al recargar la conexión es mala. Guardada ya sin él, quitaba otro y la foto se bajaba dos veces
    sec.querySelectorAll(".tarjeta[data-id] img").forEach(im => { const c = im.closest(".tarjeta"), d = POR_ID[c.dataset.id], tam = c.classList.contains("con-ambiente") ? TAMANOS_HEROE : TAMANOS;
      const juego = d && im.getAttribute("src") === d.portada && juegoPortada(d.portada, tam, false); if (juego) { im.setAttribute("srcset", juego); im.setAttribute("sizes", tam); } });
    const cab = Object.fromEntries(FOTO_CAB.map(k => [k, document.getElementById(k).innerHTML]));
    localStorage.setItem("nd:foto", JSON.stringify({ v: 2, dia: fechaMovil(), ancho: innerWidth >= 900, cab, sec: sec.outerHTML }));
  } catch (e) { /* modo privado o sin sitio: la próxima vez sale la previa de siempre */ }
}
// se guarda la altura en la que la persona se quedó parada: al marcharse, el navegador puede recolocar la página unos píxeles (y se volvía 19 más allá)
let Y_PARADA = 0, TEMP_Y; addEventListener("scroll", () => { clearTimeout(TEMP_Y); TEMP_Y = setTimeout(() => { Y_PARADA = scrollY; }, 120); }, { passive: true });
addEventListener("pagehide", () => { guardarNav(); try { sessionStorage.setItem("nd:y", Math.round(Math.abs(scrollY - Y_PARADA) < 40 ? Y_PARADA : scrollY) + ($(".cab").classList.contains("oculta") ? "o" : "") + " " + location.href); } catch (e) { /* modo privado */ } });      // la usa el guion «recarga» de index.html
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") { guardarNav(); guardarFoto(); } });

// En la primera visita, sw.js empieza cuando la página ya está cargada: se le dice qué fotos y datos se han bajado para que los guarde (si no, la segunda vez se bajaban otra vez)
if ("serviceWorker" in navigator && !navigator.serviceWorker.controller) navigator.serviceWorker.addEventListener("controllerchange", () =>
  navigator.serviceWorker.controller?.postMessage({ guardar: performance.getEntriesByType("resource").map(r => r.name).filter(u => u.startsWith(location.origin) || u.startsWith("https://coverartarchive.org/")) }), { once: true });
// Las fotos ya no pasan por sw.js (mensaje 668): con la pantalla quieta se le dice cuáles han llegado y las guarda sacándolas de la memoria del navegador
if ("serviceWorker" in navigator && window.PerformanceObserver) { let l = [], tic = 0; const mandar = () => { tic = 0; if (l.length) navigator.serviceWorker.controller?.postMessage({ guardar: l.splice(0) }); };
  new PerformanceObserver(es => { if (!navigator.serviceWorker.controller) return; for (const e of es.getEntries()) if (e.initiatorType === "img" && /\/portadas-\d+\//.test(e.name) && e.transferSize) l.push(e.name);
    if (l.length) tic ||= setTimeout(() => alVagar(mandar), 1200); }).observe({ type: "resource", buffered: true });
  addEventListener("pagehide", mandar); }
if ("serviceWorker" in navigator) { let ya = false; const poner = () => { if (!ya) { ya = true; navigator.serviceWorker.register("sw.js").catch(() => {}); } }; addEventListener("load", poner); setTimeout(poner, 5000); }

// La cabecera del móvil (mensaje 680): se queda fija una sola fila (géneros, número, orden y vista; o «←» y el título) y la del nombre y la lupa se va y vuelve pegada al dedo, píxel a píxel.
// Antes, con subir 8 px bajaban las dos solas, 97 px de golpe
const CAB = { el: $(".cab"), alto: 0, sube: 0, y: scrollY };
function medirCab() {
  const fila = $(".cab-fila"), h = EN_MOVIL.matches && !CAB.el.classList.contains("buscando") ? fila.offsetHeight : 0;      // 0 si no se ve (artista, sello, búsqueda): su única fila no se mueve
  CAB.alto = h && h - Math.max(0, parseFloat(getComputedStyle(fila).paddingTop) - 2);      // la franja de la hora del teléfono sigue tapada
  moverCab(Math.min(CAB.sube, CAB.alto));
}
function moverCab(sube, sola) {
  CAB.sube = sube; CAB.el.classList.toggle("sola", !!sola); CAB.el.classList.toggle("oculta", sube > 0 && sube >= CAB.alto);
  CAB.el.style.setProperty("--sube", -sube + "px"); CAB.el.style.setProperty("--se-ve", CAB.alto ? 1 - sube / CAB.alto : 1);
}
(() => {
  let pendiente = false, quieta, dedo = false, baja = false;
  const parar = () => { if (!dedo && CAB.sube > 0 && CAB.sube < CAB.alto && scrollY > CAB.alto) moverCab(baja ? CAB.alto : 0, true); };      // al soltar no se queda a medias: acaba lo que iba haciendo (con el dedo puesto, quieta)
  const espera = () => { clearTimeout(quieta); quieta = setTimeout(parar, 140); };
  addEventListener("touchstart", () => { dedo = true; }, { passive: true });
  for (const fin of ["touchend", "touchcancel"]) addEventListener(fin, e => { dedo = !!e.touches?.length; espera(); }, { passive: true });
  addEventListener("scroll", () => {
    espera(); if (pendiente) return; pendiente = true;
    requestAnimationFrame(() => { pendiente = false;
      const y = Math.max(0, scrollY), d = y - CAB.y; CAB.y = y;
      if (!CAB.alto || !d) return; baja = d > 0;
      const sube = Math.min(Math.max(0, Math.min(CAB.alto, CAB.sube + d)), y); if (sube !== CAB.sube) moverCab(sube);
    });
  }, { passive: true });
  addEventListener("resize", medirCab);
  $(".cab-fila").addEventListener("focusin", () => moverCab(0));
})();
