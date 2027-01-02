"use strict";
// Listado y tarjetas: filtros de fecha y rápidos, pintar() y pintarVista(), vista por días.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// ------------------------------------------------------------ pintar
// Lo elegido de una fila que se desliza queda en el centro, se toque donde se toque (mensaje 597: solo se centraba si no se veía entero). Al abrir la página, sin moverse; después, deslizando
function centrar(nav, b) {
  if (!b || nav.scrollWidth <= nav.clientWidth) return;
  const n = nav.getBoundingClientRect(), r = b.getBoundingClientRect(); if (!n.width) return;
  const x = Math.round(Math.max(0, Math.min(nav.scrollWidth - nav.clientWidth, nav.scrollLeft + r.left + r.width / 2 - n.left - n.width / 2)));
  if (nav.irA === x && nav.elegido === b) return;      // ya está ahí, o de camino: la pantalla se repinta al llegar sus datos
  nav.elegido = b; nav.irA = x;
  nav.scrollTo({ left: x, behavior: !nav.tocada || matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });      // se desliza solo si se ha tocado: al abrir ya sale en su sitio
}
// se mide al ir a dibujar, con todo ya escrito: medir en medio obligaba al navegador a colocar la página entera dos veces más en cada toque
let CENTRAR = 0;
const centrarPestana = () => { CENTRAR ||= requestAnimationFrame(() => { CENTRAR = 0; const nav = $("#familias"); centrar(nav, nav.querySelector('[aria-selected="true"]')); nav.onscroll?.(); }); };
document.fonts?.ready.then(centrarPestana);      // con la letra propia los nombres miden otra cosa. Una sola vez: preguntarlo obliga al navegador a recalcular la página
function pintarFamilias() {
  const nav = $("#familias");
  const opciones = [["todas", t("cab.todo")], ...Object.entries(DATOS.familias).map(([k, f]) => [k, tx(f, "corto") || tx(f, "nombre")])], texto = JSON.stringify(opciones);
  if (nav.texto !== texto) {      // las pestañas se hacen una vez por idioma; al elegir solo cambia la marcada
    nav.texto = texto; nav.innerHTML = opciones.map(([k, n]) => `<button role="tab" data-f="${k}">${esc(n)}</button>`).join("");
  }
  for (const b of nav.children) b.setAttribute("aria-selected", estado.familia === b.dataset.f);
  nav.onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    nav.tocada = true; pasoFiltro(); Object.assign(estado, IR.familia(b.dataset.f));
    mostrar();
  };
  // N9.3: un degradado avisa de que hay más a los lados
  const avisar = () => {
    const mas = [nav.scrollLeft > 4 ? "izq" : "", nav.scrollLeft + nav.clientWidth < nav.scrollWidth - 4 ? "der" : ""].filter(Boolean).join(" ");
    if (nav.dataset.mas !== mas) nav.dataset.mas = mas;
  };
  nav.onscroll = avisar; centrarPestana();
}

// Nota en cuadro de color, como Metacritic: verde ≥ 8, amarillo 6–7,9, rojo < 6.
function claseNota(n) { return n >= 8 ? "verde" : n >= 6 ? "amarillo" : "rojo"; }
function cajaNota(d, extra = "") {
  return d.nota != null ? `<span class="nota-caja ${claseNota(d.nota)}${extra}" title="${esc(t("nota.media_de", { n: d.n_notas }))}">${nota1(d.nota)}</span>` : "";
}
function fechaCorta(iso) { return FMT.corta.format(comoFecha(iso)); }
const conAnio = () => !!(estado.artista || estado.sello || estado.q);      // N9.641: donde se mezclan años, la fecha lleva el suyo
const fechaDisco = d => d.fecha_exacta === false ? fechaAprox(d.fecha) : conAnio() ? fechaLarga(d.fecha) : fechaCorta(d.fecha);      // N9.484: si solo se sabe el mes, no se enseña un día

// N9.119: en la vista de lista la portada mide 88 px (styles.css), no lo que mide una tarjeta de la rejilla: así el navegador elige la copia pequeña
const TAMANOS_LISTA = "88px", tamanosFila = () => VISTA === "lista" ? TAMANOS_LISTA : "48px";
// N9.629: el primer disco de la portada va a todo el ancho, con la frase de su reseña y el fondo del color de su foto
const TAMANOS_HEROE = "(min-width: 900px) 440px, 100vw";
// el color medio de la foto (en los listados) y, en las cabeceras grandes, además la foto en pequeño para el fondo (.con-ambiente)
// `ya`: la foto que ya se está viendo. Con otra, aunque pese 2 KB, el fondo salía gris y cambiaba de color después (mensaje 728)
const tonoDe = (d, ambiente = false, ya = "") => { const s = (/^[0-9a-f]{6}$/.test(d?.tono || "") ? `--tono:#${d.tono};` : "") + (ambiente && d?.portada ? `--amb:url("${encodeURI(ya || fotoMini(d.portada))}");` : ""); return s ? ` style="${esc(s)}"` : ""; };
function heroe(d) {
  const c = d.cita, frase = c?.f ? c.f.replace(SOLO_IMPRESA, "").trim() : "";
  return tarjeta(d, VISTA === "rejilla" ? TAMANOS_HEROE : tamanosVista(), frase && VISTA === "rejilla" ? `<div class="t-cita h-cita"><q${LE()}>${esc(frase)}</q> <span class="t-cita-medio">${esc(c.m || "")}</span></div>` : "");
}
// ordena calculando la clave de cada disco una sola vez: calcularla en cada comparación paraba la web hasta 7 s con todo el catálogo (N9.635)
function porClave(ds, clave, comparar) { const k = new Map(ds.map(d => [d, clave(d)])); return ds.sort((a, b) => comparar(k.get(a), k.get(b), a, b)); }
const marcaLista = id => MI_LISTA[id] ? `<span class="lista-badge" role="img" title="${t("lista.en_mi_lista")}" aria-label="${t("lista.en_mi_lista")}"></span>` : "";
function tarjeta(d, tamanos = tamanosVista(), extra = "") {
  const estilo = estiloDe(d);
  const resenas = d.n_resenas && !(conAnio() && VISTA === "rejilla") ? ` · ${t("resenas.n", { n: d.n_resenas })}` : "";
  return `<button class="tarjeta${tamanos === TAMANOS_HEROE ? " con-ambiente" : ""}" data-id="${esc(d.id)}"${d.nota != null ? ` data-nota="${d.nota}"` : ""}${d.portada ? " data-portada" : ""}${tonoDe(d, tamanos === TAMANOS_HEROE)}>
    <div class="t-img"><div class="portada">${portadaHTML(d, false, tamanos)}</div>${marcaFuturo(d)}${marcaTipo(d)}${d.destacado ? `<span class="t-dest" role="img" aria-label="${esc(t("tarjeta.destacado"))}" title="${esc(t("tarjeta.destacado"))}">★<span class="txt"> ${t("tarjeta.destacado")}</span></span>` : ""}
      ${marcaLista(d.id)}</div>
    <div class="t-texto"><div class="t-titulo"${LE()}>${esc(d.titulo)}</div>
    <div class="t-artista"${LE()}>${esc(d.artista)}</div>
    <div class="t-meta">${cajaNota(d)}${puntosInteres(d)}<span class="t-fecha-res">${fechaDisco(d)}${resenas}</span></div>${estilo ? `<div class="t-estilo">${esc(estilo)}</div>` : ""}${VISTA === "lista" || VISTA === "grande" ? extraLista(d) : ""}${extra}</div>
  </button>`;
}

// N9.645: qué enseña cada vista, igual en todas las pantallas (docs/web.md): Rejilla, lo mínimo; Grande y Lista añaden género, sello, país y la frase de la mejor reseña; Tabla, columnas
function extraLista(d) {
  const donde = [d.sello, d.pais && nombrePais(d.pais)].filter(Boolean).join(" · "), c = d.cita, frase = c?.f ? c.f.replace(SOLO_IMPRESA, "").trim() : "";
  return (donde ? `<div class="t-sello">${esc(donde)}</div>` : "") + (frase ? `<div class="t-cita"><q${LE()}>${esc(frase)}</q> <span class="t-cita-medio">${esc(c.m || "")}${c.n != null ? ` · ${nota1(c.n)}` : ""}</span></div>` : "");
}
// Mensaje 694: en un artista, un sello, una búsqueda o lo guardado, lo que aún no ha salido se dice (en «Próximos» lo son todos)
const marcaFuturo = d => esFuturo(d) && estado.orden !== "calendario" ? `<span class="t-tipo t-futuro">${t("tarjeta.proximo")}</span>` : "";
// B6: marca cuando no es un disco de estudio (en directo, recopilatorio…), como New Music Tracker
function marcaTipo(d) {
  if (!d.tipo || d.tipo === "álbum") return "";
  const k = /directo/.test(d.tipo) ? "tipo.directo" : /recopilatorio/.test(d.tipo) ? "tipo.recopilatorio" : null;
  return `<span class="t-tipo">${k ? t(k) : esc(d.tipo)}</span>`;
}
// Interés de 1 a 5 en puntos (B5, como la popularidad de New Music Tracker): fuentes, reseñas y listas.
function puntosInteres(d) {
  if (!d.interes) return "";
  return `<span class="interes" style="--n:${d.interes}" role="img" aria-label="${t("tarjeta.interes", { n: d.interes })}" title="${t("tarjeta.interes", { n: d.interes })}"></span>`;
}
// "Discos a seguir" (A10, como AnyDecentMusic): portada y la frase de su mejor reseña, con nota y medio.
function filaCita(d) {
  const c = d.cita;
  return `<li><button class="abre-ficha seguir" data-id="${esc(d.id)}"><div class="portada">${portadaHTML(d, false, "88px")}</div>
    <span class="s-texto"><b class="s-titulo"${LE()}>${esc(d.titulo)}</b> <span class="s-artista"${LE()}>${esc(d.artista)}</span>
    <q class="frase">${esc(c.f)}</q>
    <span class="s-medio">${c.n != null ? `<span class="nota-caja ${claseNota(c.n)}">${nota1(c.n)}</span>` : ""}<span class="medio">${esc(c.m)}</span></span></span></button></li>`;
}
// "Ver todo ›" de cada sección (A3): enlace real (se puede abrir aparte) que aquí cambia la vista sin recargar.
function verTodo(cambio, texto = t("inicio.ver_todo")) {
  const prev = { ...estado, subs: new Set(estado.subs) };
  Object.assign(estado, cambio);
  const url = urlEstado();
  Object.assign(estado, prev);
  return `<a class="ver-todo" href="${esc(url)}" data-ver='${esc(JSON.stringify(cambio))}'>${esc(texto)}</a>`;
}
// N9.102: «Ordenar» a la vista en el encabezado de los resultados (AOTY: Release / Critic / Popularity), sincronizado con el del panel
// N9.555: cómo se ven los discos, a la vista encima del listado (como Rate Your Music) y no solo dentro de Filtros
// «Escenario» pone la foto al lado del texto, de 124 px, menos en las filas que se deslizan y en el disco grande de cada mes: ahí, `tamanosCarta`
const tamanosCarta = () => VISTA === "lista" ? TAMANOS_LISTA : VISTA === "grande" ? TAMANOS_GRANDE : VISTA === "tabla" ? "48px" : TAMANOS;
const tamanosVista = () => VISTA === "rejilla" && document.documentElement.dataset.estilo === "escenario" ? "124px" : tamanosCarta(), enCarril = d => tarjeta(d, tamanosCarta());
const botonesVista = () => `<span class="vistas vistas-lista" role="group" aria-label="${esc(t("vista.etiqueta"))}">${["rejilla", "grande", "lista", "tabla"].map(v =>
  `<button data-vista="${v}" aria-pressed="${VISTA === v}" title="${esc(t("vista." + v))}" aria-label="${esc(t("vista." + v))}">${iconoVista(v)}</button>`).join("")}</span>${selectorVista()}`;
// N9.597: en el móvil, un solo botón con la vista puesta; al tocarlo, la lista del propio teléfono (un <select> transparente encima del icono)
const ICONOS_VISTA = {
  rejilla: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" fill="currentColor"/></svg>`,
  grande: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v11H4z" fill="currentColor"/><path d="M4 19h11" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
  lista: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
  tabla: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3zM3 10h18M3 15h18M9 5v14" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>`,
};
const iconoVista = v => ICONOS_VISTA[v];
const selectorVista = () => `<label class="vista-sel">${iconoVista(VISTA)}<select data-vista-sel aria-label="${esc(t("vista.etiqueta"))}">${["rejilla", "grande", "lista", "tabla"].map(v =>
  `<option value="${v}"${VISTA === v ? " selected" : ""}>${esc(t("vista." + v))}</option>`).join("")}</select></label>`;
// N9.557: los botones, en todas las pantallas con discos (órdenes, días, calendario, Mi música, artista…) sin escribirlos en cada una: en el primer título que tenga discos debajo
function colocarBotonesVista(main) {
  if ($("[data-vista]", main)) return;
  const titulo = $(".rejilla, .ranking-lista, .discografia", main)?.closest("section")?.querySelector("h2");
  if (titulo) { titulo.classList.add("barra-lista"); titulo.insertAdjacentHTML("beforeend", botonesVista()); }
}
// Mensaje 680: en el móvil, el número de discos, el orden y la vista van en la fila de los géneros (la única fija) y no en otra fila aparte. Se leen de la barra de la lista, que ahí no se enseña
function ponerMandos() {
  const caja = $("#mandos"), con = EN_MOVIL.matches && !$("#familias").hidden, orden = con && $("#contenido [data-orden-vista]"), vista = con && $("#contenido [data-vista]"), clave = [t("orden.etiqueta"), orden ? orden.innerHTML : "", vista ? VISTA : ""].join();
  if (caja.clave !== clave) { caja.clave = clave;
    caja.innerHTML = (orden ? `<label class="vista-sel orden-sel"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16M3.5 16.5L7 20l3.5-3.5M17 20V4M13.5 7.5L17 4l3.5 3.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg><select data-orden-vista aria-label="${esc(t("orden.etiqueta"))}">${orden.innerHTML}</select></label>` : "") + (vista ? selectorVista() : ""); }
  if (orden) $("select", caja).value = estado.orden;
  document.body.classList.toggle("con-mandos", con); ponerCuenta(); medirCab();
}
function ponerCuenta() {
  const n = $("#contenido .barra-lista > .b-n")?.textContent.match(/\d[\d.,\s]*\+?/)?.[0].trim();
  for (const b of $("#familias").children) { if (n && b.getAttribute("aria-selected") === "true") b.dataset.n = n; else delete b.dataset.n; }
  centrarPestana();      // con el número y los mandos puestos, la fila ya mide lo que mide
}
function ponerVista(v) {
  const dentro = document.activeElement?.closest?.("#contenido [data-vista], :is(#contenido, #mandos) [data-vista-sel]:focus-visible");
  const main = $("#contenido"), espera = () => main.getAttribute("aria-busy") === "true", esperaba = espera();
  VISTA = v; local.set("vista", v); if (v === "tabla") estado.tandas = 1;
  actualizar();
  if (!esperaba && espera()) {      // la tabla pide más discos de los que hay: la vista cambia ya con ellos y se completa al llegar el resto (antes se quedaba la de antes)
    pintar(); main.dataset.amedias = ""; main.setAttribute("aria-busy", "true");
    if (VISTAS.actual) VISTAS.actual.ok = false;
  }
  if (dentro) $(dentro.matches("select") ? `${EN_MOVIL.matches && !$("#familias").hidden ? "#mandos" : "#contenido"} [data-vista-sel]` : `#contenido [data-vista="${v}"]`)?.focus({ preventScroll: true });
}
function selectorOrdenVista() {
  return `<label class="orden-vista"><span>${t("orden.etiqueta")}</span><select data-orden-vista>${$("#orden").innerHTML.replace(` value="${estado.orden}"`, ` value="${estado.orden}" selected`).replace(`>${t("orden.fecha")}<`, `>${t(estado.q ? "orden.parecido" : hayBusqueda() && paginaActual()?.[0] !== "sello" ? "orden.meses" : "orden.fecha")}<`)}</select></label>`;      // lo que de verdad hace en cada lista: al buscar, lo que más se parece; en un género, por meses y dentro lo más conocido
}
const finSemana = k => { const x = comoFecha(k); x.setUTCDate(x.getUTCDate() + 6); return x.toISOString().slice(0, 10); };

// Fila compacta (próximos y mejores notas): abre la ficha igual que una tarjeta.
function filaCompacta(d, conNota = false) {
  return `<li><button class="abre-ficha fila" data-id="${esc(d.id)}"><span class="portada t-mini">${portadaHTML(d, false, tamanosFila())}</span>
    ${conNota ? cajaNota(d) : `<span class="f-fecha">${fechaDisco(d)}</span>`}
    <span class="f-texto"><b>${esc(d.titulo)}</b> <span>${esc(d.artista)}</span></span>
    ${conNota ? `<span class="f-extra">${t("resenas.n", { n: d.n_notas })}</span>` : ""}</button></li>`;
}

// E11: todos los años y meses con discos (de todos los datos, no solo de lo que se ve), con su número de discos.
// Tocar un año o un mes filtra a ese periodo.
const finMes = m => { const [a, b] = m.split("-").map(Number); return new Date(Date.UTC(a, b, 0)).toISOString().slice(0, 10); };
function pintarMeses() {
  const nav = $("#meses");
  // los recuentos de todos los meses vienen en el índice de inicio (sin tener que cargar todos los años)
  const porMes = recuento("meses");
  if (!DATOS.meses) for (const d of DATOS.discos) if (!esFuturo(d)) porMes[d.fecha.slice(0, 7)] = (porMes[d.fecha.slice(0, 7)] || 0) + 1;
  const anios = [...new Set(Object.keys(porMes).map(m => m.slice(0, 4)))].sort().reverse();
  const boton = (desde, hasta, texto, n, clase) => `<button class="chip ${clase}" data-desde="${desde}" data-hasta="${hasta}"
    aria-pressed="${estado.desde === desde && estado.hasta === hasta}">${texto}<small>${FMT.num.format(n)}</small></button>`;
  nav.innerHTML = anios.map(a => { const meses = Object.keys(porMes).filter(m => m.startsWith(a)).sort();
    return `<div class="anio-meses">${boton(a + "-01-01", a + "-12-31", a, meses.reduce((s, m) => s + porMes[m], 0), "anio")}
      <div class="chips">${meses.map(m => boton(m + "-01", finMes(m), FMT.mesLargo.format(comoFecha(m + "-01")), porMes[m], "chip-sm")).join("")}</div></div>`; }).join("");
  nav.onclick = e => {
    const b = e.target.closest("button[data-desde]"); if (!b) return;
    Object.assign(estado, IR.fechas(b.dataset.desde, b.dataset.hasta));
    mostrar(); if (!$("#panel").hidden) $("#cerrarFiltros").click();
  };
}

// E12: filtros rápidos de fecha a la vista, sin abrir "Filtros" (y E1: semana, 30 y 90 días, año)
function rangosRapidos() {
  const dias = n => { const x = comoFecha(HOY); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  const mes = HOY.slice(0, 7), anio = HOY.slice(0, 4);
  return [["todo", "", ""], ["semana", lunes(HOY), finSemana(lunes(HOY))], ["30", dias(-30), HOY],
    ["90", dias(-90), HOY], ["mes", mes + "-01", finMes(mes)], ["anio", anio + "-01-01", anio + "-12-31"],
    ["recientes", recientes(), ""]];
}
// 4-dic (Q064, menos confuso): arriba solo 5; todos, en Filtros → Fechas. «Próximos» ya es una sección de la barra.
const RAPIDOS_ARRIBA = ["todo", "semana", "30", "anio", "recientes"];
function pintarRapidos() {
  // W9: las fechas rápidas, solo en Novedades (en Lo mejor, Próximos, Mi música y el artista no hacen nada)
  $("#rapidos").hidden = seccionActual() !== "novedades" || !!tituloPagina() || !!estado.q;      // N9.4: al buscar se mira en todos los años, los chips de fechas engañan
  // arriba, nombres cortos (X27: así caben enteros en una fila en el móvil); en Filtros, los largos
  const chip = corto => ([k, d, h]) => `<button class="chip chip-sm" data-rapido="${k}"
    aria-pressed="${estado.desde === d && estado.hasta === h}">${t(corto && ["semana", "anio", "todo"].includes(k) ? "rapidoc." + k : "rapido." + k)}</button>`;
  $("#rapidos").innerHTML = rangosRapidos().filter(r => RAPIDOS_ARRIBA.includes(r[0])).map(chip(true)).join("")
    + `<button class="chip chip-sm" data-dest-barra aria-pressed="${estado.destacados}">★ ${t("cab.destacados")}</button>`;
  $("#rapidosPanel").innerHTML = rangosRapidos().map(chip(true)).join("");      // N9.60: mismas etiquetas que arriba
}

const EN_MOVIL = matchMedia("(max-width: 759px)"); EN_MOVIL.addEventListener("change", () => { if (DATOS) ponerMandos(); });
// N4.10 (como AllMusic) y N9.629: una semana o un mes enteros son la pantalla: su nombre en grande, con flechas al anterior y al siguiente. Un rango cualquiera, solo su nombre
function tituloPeriodo(n) {
  const { desde, hasta } = estado, semana = lunes(desde) === desde && finSemana(desde) === hasta, mes = desde.endsWith("-01") && finMes(desde.slice(0, 7)) === hasta;
  const mover = k => { const x = comoFecha(desde); if (semana) x.setUTCDate(x.getUTCDate() + 7 * k); else x.setUTCMonth(x.getUTCMonth() + k); const d = x.toISOString().slice(0, 10); return [d, semana ? finSemana(d) : finMes(d.slice(0, 7))]; };
  const flecha = (k, signo, vale) => { const [d, h] = mover(k); return `<button class="cal-nav" data-semana="${d}" data-hasta="${h}"${vale ? "" : " disabled"} aria-label="${esc(k < 0 ? t(semana ? "semana.anterior" : "cal.anterior") : t(semana ? "semana.siguiente" : "cal.siguiente"))}">${signo}</button>`; };
  const rapido = rangosRapidos().find(([, d, h]) => d === desde && h === hasta)?.[0];
  const nombre = semana ? t("semana.de", { fecha: fechaCorta(desde) }) : mes ? FMT.mesAnio.format(comoFecha(desde)) : rapido ? t("rapido." + rapido) : `${fechaCorta(desde)} – ${fechaCorta(hasta)}`;
  return `<h2 class="periodo barra-lista"${semana || mes ? ` role="group" aria-label="${esc(t(semana ? "semana.nav" : "cal.nav"))}"` : ""}>${semana || mes ? flecha(-1, "‹", DATOS.meses ? desde.slice(0, 7) > Object.keys(DATOS.meses).sort()[0] : DATOS.discos.some(d => d.fecha < desde)) : ""}
    <span class="semana-txt">${esc(nombre)}<small>${t("discos.n", { n })}</small></span>${semana || mes ? flecha(1, "›", mover(1)[0] <= HOY) : ""}${botonesVista()}</h2>`;
}

let TURNO_PINTADO = 0;
// N9.484: la nota ponderada por el número de reseñas (como AOTY), igual en la portada y en «Mejor valorados»: antes allí salían primero los discos con una sola reseña de 10
const ponderada = d => { const { media = 7, peso = 2 } = DATOS.ponderacion || {}; return (d.nota * d.n_notas + media * peso) / (d.n_notas + peso); };
// A igualdad manda siempre lo mismo. Antes mandaba el fichero que hubiera llegado primero, y la misma pantalla enseñaba un disco u otro
const desempate = (a, b) => b.fecha.localeCompare(a.fecha) || (b.fama || 0) - (a.fama || 0) || (a.id < b.id ? -1 : 1);
const porNota = (a, b) => ponderada(b) - ponderada(a) || b.n_notas - a.n_notas || desempate(a, b);
// N9.484: lo guardado que ya no está en el catálogo no desaparece sin decir nada: se enseña con la copia mínima que se guardó
const guardadosPerdidos = () => COMPLETO ? Object.entries(MI_LISTA).filter(([id]) => !POR_ID[id]) : [];
// N9.490: Géneros y Sellos son dos índices de lo mismo: un botón para cada uno (estado.generos vale "1" o "sellos")
const indiceHTML = cual => `<nav class="g-saltos g-indices" aria-label="${esc(t("sellos.indices"))}">${[["1", "generos.boton"], ["sellos", "sellos.titulo"]].map(([k, n]) => `<button class="chip chip-sm" data-indice="${k}" aria-pressed="${k === cual}">${esc(t(n))}</button>`).join("")}</nav>`;
function irIndice(k) { if (estado.generos === k) return; nuevoPaso(); estado.generos = k; mostrar(); }
// todos los sellos con su número de discos (data/nombres.json, el mismo fichero del buscador); al tocar uno, sus discos (su trozo de data/buscar)
const SELLOS = { q: "", orden: "discos", ver: 60 };
const cargarFotosSellos = () => pedirDatos("data/sellos.json", { alLlegar: f => { SELLOS.fotos = f; } }).catch(() => { /* sin fotos la lista vale igual */ });
function pintarSellos() {
  const main = $("#contenido"); main.classList.remove("lista", "tabla", "grande");
  const falta = !NOMBRES;
  main.innerHTML = `<section class="semana" data-seccion="sellos">${indiceHTML("sellos")}<h2><span>${esc(t("sellos.titulo"))}</span><span id="sellosN"></span></h2><p class="g-intro">${esc(t("sellos.intro"))}</p>
    <div class="s-controles fila-buscar"><input id="sellosQ" type="search" autocomplete="off" placeholder="${esc(t("sellos.buscar"))}" aria-label="${esc(t("sellos.buscar"))}" value="${esc(SELLOS.q)}">
    <label><select id="sellosOrden" aria-label="${esc(t("sellos.orden"))}"><option value="discos">${esc(t("sellos.orden_discos"))}</option><option value="nombre">${esc(t("sellos.orden_nombre"))}</option></select></label></div>
    <div class="generos" id="sellosLista" aria-busy="${falta}"></div><p class="s-mas"><button class="chip" id="sellosMas" hidden>${esc(t("sellos.mas"))}</button></p></section>`;
  const filas = () => {
    if (!NOMBRES) return;
    const q = limpiaBusqueda(SELLOS.q); let l = NOMBRES.s;
    if (q) { const ps = q.split(" "); l = l.filter(x => rango(x.t, q, ps) < 9); if (!l.length) l = conErratas(NOMBRES.s, q, 6).map(x => x.x); }
    if (SELLOS.orden === "nombre") l = [...l].sort((a, b) => a.t.localeCompare(b.t));
    $("#sellosN").textContent = t("sellos.n", { n: l.length }); $("#sellosLista").setAttribute("aria-busy", "false");
    $("#sellosLista").innerHTML = l.slice(0, SELLOS.ver).map(x => `<button class="sello-ficha" data-ir-sello="${esc(x.nombre)}">${caraSello(x.nombre)}<b>${esc(x.nombre)}</b><small>${t("discos.n", { n: x.n })}</small></button>`).join("")
      || `<p class="vacio-nota">${esc(t("estado.nada_para", { q: SELLOS.q }))}</p>`;
    $("#sellosMas").hidden = l.length <= SELLOS.ver;
  };
  $("#sellosOrden").value = SELLOS.orden;
  $("#sellosQ").oninput = e => { SELLOS.q = e.target.value; SELLOS.ver = 60; filas(); };
  $("#sellosOrden").onchange = e => { SELLOS.orden = e.target.value; SELLOS.ver = 60; filas(); };
  $("#sellosMas").onclick = () => { const n = SELLOS.ver; SELLOS.ver += 120; filas(); $("#sellosLista").children[n]?.focus({ preventScroll: true }); };
  main.onclick = e => { const i = e.target.closest("[data-indice]"); if (i) irIndice(i.dataset.indice); };
  filas();
  if (!SELLOS.fotos) cargarFotosSellos().then(() => { if (SELLOS.fotos && estado.generos === "sellos" && $("#sellosLista")) filas(); });
  if (falta) cargarNombres().then(() => { if (estado.generos !== "sellos" || !$("#sellosLista")) return;
    if (NOMBRES) filas(); else { main.innerHTML = htmlFallo("data-reintentar-sellos"); $("[data-reintentar-sellos]").onclick = pintarSellos; } });
}
const caraGenero = id => portadaHTML({ portada: expandirPortada(DATOS.caras?.[id]) }, false, "(min-width: 640px) 200px, 46vw");
const fotosSello = nombre => (SELLOS.fotos?.f?.[nombre] || []).map(portada => ({ portada: expandirPortada(portada) }));
const mosaicoSello = nombre => mosaico(fotosSello(nombre), "(min-width: 560px) 140px, 100px", "(min-width: 560px) 280px, 200px");
const caraSello = nombre => SELLOS.fotos?.l?.[nombre] ? logoSello(SELLOS.fotos.l[nombre], ' loading="lazy"', mosaicoSello(nombre)) : mosaicoSello(nombre);
// N5.1: pantalla de géneros: cada subgénero de nuestra clasificación con su número real de discos; al tocarlo, esos discos
function pintarGeneros() {
  const cuenta = cuentasGenero() || {}, total = publicados();      // N9.488: el recuento ya viene hecho; no hace falta bajar los discos
  if (!DATOS.cuentas) for (const d of DATOS.discos) if (!esFuturo(d)) { for (const s of d.subgeneros) cuenta[s] = (cuenta[s] || 0) + 1; if (!d.subgeneros.length) cuenta[SIN_SUB] = (cuenta[SIN_SUB] || 0) + 1; }
  const fila = (id, nombre, desc) => `<button class="genero" data-sub="${id}" data-n="${cuenta[id] || 0}"><span class="g-foto"><span class="portada g-cara">${caraGenero(id)}</span><span class="g-nombre">${esc(nombre)}</span>
    <span class="g-n">${FMT.num.format(cuenta[id] || 0)}</span></span>${desc ? `<span class="g-desc">${esc(desc)}</span>` : ""}</button>`;
  let html = `<section class="semana" data-seccion="generos">${indiceHTML("1")}<h2><span>${esc(t("generos.titulo"))}</span><span>${t("discos.n", { n: total })}</span></h2><p class="g-intro">${esc(t("generos.intro"))}</p>
    <nav class="g-saltos" aria-label="${esc(t("generos.saltos"))}">${Object.entries(DATOS.familias).map(([fk, fam]) => `<button class="chip chip-sm" data-salto="${fk}">${esc(tx(fam, "corto") || tx(fam, "nombre"))}</button>`).join("")}</nav>`;      // N9.10: saltar a cada familia
  for (const [fk, fam] of Object.entries(DATOS.familias)) {
    html += `<h3 class="fam-titulo fam-${fk}" id="fam-${fk}">${esc(tx(fam, "nombre"))}</h3>`;
    html += `<div class="grupo generos">${fam.grupos.flatMap(g => g.subs).map(s => fila(s.id, tx(s, "nombre"), tx(s, "descripcion"))).join("")}</div>`;      // seguidos: con un título por grupo quedaban filas de una sola foto
  }
  html += `<h3 class="fam-titulo">${esc(t("panel.otros"))}</h3><div class="grupo generos">${fila(SIN_SUB, t("panel.sin_subgenero"), "")}</div></section>`;
  const main = $("#contenido");
  main.classList.remove("lista", "tabla", "grande");
  main.innerHTML = html;
  main.onclick = e => {
    const indice = e.target.closest("[data-indice]"); if (indice) { irIndice(indice.dataset.indice); return; }
    const salto = e.target.closest("[data-salto]");
    if (salto) { document.getElementById("fam-" + salto.dataset.salto)?.scrollIntoView({ behavior: "auto", block: "start" }); return; }
    const b = e.target.closest(".genero"); if (!b) return;
    nuevoPaso();
    Object.assign(estado, IR.sub(b.dataset.sub));
    mostrar();
  };
}

// N9.633: una fila que se desliza lleva en el móvil las tres primeras (las que asoman); las demás se ponen al tocarla o al quedarse a la vista. Con todas puestas,
// abrir la portada pedía 38 fotos, casi todas fuera de la pantalla, y competían con las que se ven
const EN_FILA = 3, FILAS = matchMedia("(max-width: 899px)");
const carril = (cartas, clase = "rejilla carril", minimo = EN_FILA, tipo = "div") => { const n = FILAS.matches && (VISTA === "rejilla" || !clase.startsWith("rejilla")) ? minimo : cartas.length;
  return `<${tipo} class="${clase}">${cartas.slice(0, n).join("")}${cartas.length > n ? `<template>${cartas.slice(n).join("")}</template>` : ""}</${tipo}>`; };
const abrirFila = e => { const f = e?.closest?.(".carril"), resto = f?.querySelector(":scope > template"); if (resto) resto.replaceWith(plantilla(resto.innerHTML)); };      // (con las fotos que ya había)
for (const que of ["scroll", "pointerdown", "focusin"]) document.addEventListener(que, e => abrirFila(e.target), { capture: true, passive: true });
FILAS.addEventListener("change", () => document.querySelectorAll(".carril").forEach(abrirFila));
let turnoFilas = 0;
const filasVistas = () => { if (!DATOS) return; clearTimeout(turnoFilas); turnoFilas = setTimeout(() => Promise.race([fotosVistas(false), new Promise(r => setTimeout(r, 600))]).then(() => { for (const f of document.querySelectorAll("#contenido .carril:has(> template)")) { const r = f.getBoundingClientRect(); if (r.height && r.top < innerHeight && r.bottom > 0) abrirFila(f); } }), 250); };      // antes de que se toque: si crecía con el dedo encima, daba un tirón (mensaje 671)
addEventListener("scroll", filasVistas, { passive: true });
new MutationObserver(filasVistas).observe($("#contenido"), { childList: true });

// N9.629: «Mi música» sin nada guardado no se queda en blanco: discos muy bien valorados para empezar
let EMPEZAR = null;      // «Mi música» se abre sin discos (basta base.json): se piden al verla vacía
const paraEmpezar = () => {
  if (!DATOS.discos.length && !EMPEZAR) { cargarInicio().then(() => { EMPEZAR = true; if (estado.milista) pintar(); }); return ""; }
  const ds = ordenFama(DATOS.discos.filter(d => d.fecha <= HOY && d.nota >= 8 && d.portada && d.n_resenas >= 3)).slice(0, 12);
  return ds.length < 4 ? "" : `<section class="bloque" data-seccion="para-empezar"><h2><span>${t("inicio.para_empezar")}</span>${verTodo({ orden: "mejor" })}</h2>${carril(ds.map(enCarril))}</section>`; };
// N9.631: los sellos, a la vista en la portada y con sus portadas: los que más discos han sacado en las últimas semanas; al tocar uno, su página
const mosaico = (ds, lado = "100px", uno = "200px") => { const con = ds.filter(d => d.portada).slice(0, 4), n = con.length >= 4 ? 4 : Math.min(con.length, 1);
  return `<span class="mosaico m${n}" aria-hidden="true">${con.slice(0, n).map(d => `<span class="portada">${portadaHTML(d, false, n === 1 ? uno : lado)}</span>`).join("")}</span>`; };
function seccionSellosInicio(publ) {
  const desde = restarMeses(HOY, 2), de = new Map();
  for (const d of publ) if (d.sello && d.fecha >= desde && d.portada) { const k = claveSello(d.sello); if (!de.has(k)) de.set(k, []); de.get(k).push(d); }
  const l = [...de.values()].filter(ds => ds.length >= 2).map(ds => ordenFama(ds)).sort((a, b) => b.length - a.length || (b[0].fama || 0) - (a[0].fama || 0) || a[0].sello.localeCompare(b[0].sello)).slice(0, 12);
  return l.length < 3 ? "" : `<section class="bloque" data-seccion="sellos-inicio"><h2><span>${esc(t("inicio.sellos"))}</span>${verTodo({ generos: "sellos" }, t("inicio.ver_sellos"))}</h2>
    ${carril(l.map(ds => `<button class="sello-ficha" data-ir-sello="${esc(ds[0].sello)}">${mosaico(ds, undefined, VISTA === "lista" ? "88px" : undefined)}<b${LE()}>${esc(ds[0].sello)}</b><small>${t("discos.n", { n: ds.length })}</small></button>`), "carril sellos-carril")}</section>`;
}
// N9.629: UNA cabecera para todo lo que es una página (artista, sello, género): su foto, qué es, su nombre en grande, sus datos en rejilla (los mismos huecos que la ficha del disco) y sus botones, sobre el color de la foto
const dato = (k, v) => v ? `<div><dt>${esc(t("dato." + k))}</dt><dd>${v}</dd></div>` : "";
const datosPagina = ds => { const l = ds.filter(Boolean); return l.length ? `<dl class="f-datos a-datos">${l.join("")}</dl>` : ""; };
const cabeceraPagina = ({ seccion, tipo, nombre, origen, foto, de, texto, datos, acciones }) => `<section class="artista-cab pag-cab con-ambiente" data-seccion="${seccion}" aria-label="${esc(nombre)}"${tonoDe(de, true)}>
    <div class="p-foto">${foto}</div><div class="p-quien"><p class="p-tipo">${esc(tipo)}</p><h2 class="a-nombre"${LE()}>${esc(nombre)}</h2>${origen ? `<p class="a-origen">${esc(origen)}</p>` : ""}${datosPagina(datos)}</div>
    <div class="p-mas">${texto ? `<p class="p-texto">${texto}</p>` : ""}${acciones ? `<div class="a-acciones f-acciones">${acciones}</div>` : ""}</div></section>`;
// un artista con la portada de su disco más conocido (la foto del artista solo viene en su propio fichero)
const caraArtista = (nombre, d) => `<button class="a-par" data-inicial="${esc(inicialArtista(nombre))}" data-ir-artista="${esc(nombre)}">${d?.portada ? `<span class="portada">${portadaHTML(d, false, "88px")}</span>` : ""}<span class="a-par-nombre"${LE()}>${esc(nombre)}</span></button>`;
const filaArtistas = (titulo, clave, caras) => `<section class="bloque" data-seccion="${clave}"><h2><span>${esc(titulo)}</span></h2><div class="a-pares cuadradas">${caras.join("")}</div></section>`;
const mediaDe = ds => { const n = ds.filter(d => d.nota != null); return n.length >= 3 ? nota1(n.reduce((x, d) => x + d.nota, 0) / n.length) : ""; };
// los mejor valorados de una página, en una fila: con pocos discos o pocas notas no se pone (sería repetir la lista)
// (y solo con lo que cumple los filtros puestos: N9.629)
const filaMejores = (titulo, ds) => { ds = ds.filter(d => pasa(d)); const l = ds.filter(d => d.nota != null && d.portada && d.fecha <= HOY && ponderada(d) >= 7).sort(porNota).slice(0, 8);
  return VISTA !== "rejilla" || ds.length < 12 || l.length < 4 ? "" : `<section class="semana" data-seccion="lo-mejor-de"><h2><span>${esc(titulo)}</span></h2>${carril(l.map(enCarril))}</section>`; };
// lo que abre la página de un género o de un sello; se escribe a la vez que su lista (ponerHTML)
let CABECERA = "";
const TAMANOS_CARA = "(min-width: 900px) 240px, 120px";
function cabeceraActual() {
  const p = paginaActual()?.[0] || "", limpia = estado.orden === "fecha";
  if (p === "sello") return cabeceraSello(estado.sello, limpia);
  if (!p.startsWith("sub:")) return "";
  const id = p.slice(4), cara = expandirPortada(DATOS.caras?.[id]), desde = recientes(), n = DATOS.cuentas?.["s-" + id] && recuento("s-" + id), a = +HOY.slice(0, 4), por = k => n?.[k] ? FMT.num.format(n[k]) : "";
  return cabeceraPagina({ seccion: "genero", tipo: t("dato.genero"), nombre: tituloPagina(), foto: `<span class="portada">${portadaHTML({ portada: cara }, false, TAMANOS_CARA)}</span>`, de: { portada: cara }, texto: esc(tx(SUB[id] || {}, "descripcion") || ""),
    datos: n && [dato("discos", FMT.num.format(sumar(n))), por(a) && `<div><dt>${a}</dt><dd>${por(a)}</dd></div>`, por(a - 1) && `<div><dt>${a - 1}</dt><dd>${por(a - 1)}</dd></div>`] || [] })
    + (limpia ? filaMejores(t("pagina.mejor_reciente"), DATOS.discos.filter(d => d.fecha >= desde && !esFuturo(d) && d.subgeneros.includes(id))) : "");
}
// N9.644 (mensaje 547): la ficha de cada sello (data/sello/<trozo>.json; scraper/web/sellos.py). Baja a la vez que sus discos; si no está, la página sale sin esos datos, y si falla lo dice
const trozoSello = k => [...k].reduce((n, c) => (n * 31 + c.codePointAt(0)) % 199, 0);
const urlSello = nombre => `data/sello/${trozoSello(claveSello(nombre))}.json`, fichaSello = nombre => tengo(urlSello(nombre))?.[claveSello(nombre)];
const cargarFichaSello = nombre => pedirDatos(urlSello(nombre), { vacio: {} }).catch(() => anotarFallo(urlSello(nombre)));
const enlaceSello = n => `<button class="enlace-filtro" data-ir-sello="${esc(n)}">${esc(n)}</button>`;
// si el logotipo no llega, en su sitio salen las portadas del sello
const logoSello = (l, de, respaldo) => `<span class="logo-sello${/^img\//.test(l) ? " calado" : ""}"><img src="${esc(l)}" alt="" decoding="async"${de} onerror="const c = this.parentNode; c.replaceWith(c.nextElementSibling.content)"></span><template>${respaldo}</template>`;
const REDES_SELLO = { bandcamp: "Bandcamp", instagram: "Instagram", youtube: "YouTube", facebook: "Facebook", soundcloud: "SoundCloud", discogs: "Discogs" };
// lo que no se sabe no sale: ni la fila, ni la parte entera
function sobreSello(f, ds) {
  const fila = (k, v) => v ? `<div><dt>${esc(t(k))}</dt><dd>${v}</dd></div>` : "", comas = l => l?.length ? `<span class="lista-comas">${l.join("")}</span>` : "";
  const conNota = ds.filter(d => d.nota != null && d.n_notas >= 2).sort(porNota), resenas = ds.reduce((x, d) => x + (d.n_resenas || 0), 0), listas = ds.filter(d => d.listas?.length).length;
  const filas = fila("sello.fundadores", comas(f.f?.map(x => `<span>${esc(x)}</span>`))) + fila("sello.dueno", f.D ? enlaceSello(f.D) : f.d && esc(f.d)) + fila("sello.suyos", comas([...(f.S || []).map(enlaceSello), ...(f.s || []).map(x => `<span>${esc(x)}</span>`)]))
    + fila("artista.res.mejor", conNota.length > 1 && `<button class="enlace-filtro abre-ficha" data-id="${esc(conNota[0].id)}">${esc(conNota[0].titulo)}</button><small>${esc(conNota[0].artista)} · ${t("artista.res.nota", { n: nota1(conNota[0].nota), r: conNota[0].n_notas })}</small>`)
    + fila("artista.res.resenas", resenas && FMT.num.format(resenas)) + fila("artista.res.listas", listas && FMT.num.format(listas));
  const redes = Object.entries(REDES_SELLO).filter(([k]) => /^https:/.test(f.r?.[k] || "")).map(([k, n]) => `<a class="a-enl" data-enlace="${k}" href="${esc(f.r[k])}" target="_blank" rel="noopener">${n}</a>`).join("");
  return parte("sello-sobre", t("sello.sobre"), (f.t ? `<p class="a-texto" lang="en">${esc(f.t)}</p>` : "") + (filas ? `<dl class="a-resumen">${filas}</dl>` : "") + (redes ? `<p class="a-enlaces">${redes}</p>` : "")
    + (f.id ? `<p class="aviso">${t("sello.fuente")} <a href="https://musicbrainz.org/label/${enc(f.id)}" target="_blank" rel="noopener">MusicBrainz</a>${f.u ? ` · <a href="${esc(f.u)}" target="_blank" rel="noopener">Wikipedia</a> (CC BY-SA 4.0)` : ""}${f.c ? ` · ${t("sello.logo_de")} <a href="https://commons.wikimedia.org/wiki/File:${enc(f.c)}" target="_blank" rel="noopener">Wikimedia Commons</a>` : ""}</p>` : ""));
}
const saltosSello = main => ponerSaltos(main, [["[data-seccion=lo-mejor-de]", t("sello.salto_mejor")], ["[data-seccion=sello-proximos]", t("salto.proximos")], ["[data-seccion=sello-artistas]", t("dato.artistas")], ["[data-seccion=sello-sobre]", t("artista.en_datos")], ["[data-seccion=resultados]", t("dato.discos")]]);
const caraDeSello = (nombre, conFoto) => { const { l } = fichaSello(nombre) || {}, caras = mosaico(conFoto, TAMANOS_MOSAICO); return l ? logoSello(l, ' width="240" height="240" fetchpriority="high"', caras) : caras; };
function cabeceraSello(nombre, limpia) {
  const ds = DATOS.discos.filter(d => d.sello && claveSello(d.sello) === claveSello(nombre)); if (!ds.length) return "";
  const f = fichaSello(nombre) || {};
  if (!tengo(urlSello(nombre)) && !FALLOS.has(urlSello(nombre))) cargarFichaSello(nombre).then(() => { if (estado.sello && fichaSello(estado.sello)) conFoco(pintar); });      // llega con sus discos (cargarBusqueda); aquí, si ya estaban todos
  nombre = ds[0].sello;      // un enlace antiguo puede traerlo escrito de otra forma
  const suyos = new Map(), subs = new Map(), conFoto = ordenFama(ds.filter(d => d.portada)), proximos = ds.filter(d => d.fecha > HOY && pasa(d)).sort((a, b) => a.fecha.localeCompare(b.fecha));
  for (const d of ordenFama([...ds])) { if (!suyos.has(d.artista)) suyos.set(d.artista, []); suyos.get(d.artista).push(d); for (const s of d.subgeneros) subs.set(s, (subs.get(s) || 0) + 1); }
  const arts = [...suyos].sort((a, b) => b[1].length - a[1].length), generos = [...subs].sort((a, b) => b[1] - a[1]).slice(0, 3);
  const origen = [f.p && nombrePais(f.p), f.a && (f.z ? `${f.a}–${f.z}` : t("sello.desde", { a: f.a }))].filter(Boolean).join(" · ");
  return cabeceraPagina({ seccion: "sello", tipo: t("ficha.dato.sello"), nombre, origen, foto: caraDeSello(nombre, conFoto), de: conFoto[0], texto: generos.map(([s]) => `<button class="enlace-filtro" data-sub-pagina="${esc(s)}">${esc(nombreSub(s))}</button>`).join(" · "),
    datos: [dato("discos", FMT.num.format(ds.length)), dato("artistas", FMT.num.format(arts.length)), dato("nota", mediaDe(ds))],
    acciones: `${botonSello(nombre)}${/^https?:/.test(f.w || "") ? `<a class="b-compartir" href="${esc(f.w)}" target="_blank" rel="noopener">${t("sello.web")}</a>` : ""}<button class="b-compartir" data-compartir-sello>${t("ficha.compartir")}</button>` })
    + (!limpia ? "" : `<nav class="saltos" aria-label="${esc(t("salto.ir"))}"></nav>` + filaMejores(t("sello.lo_mejor"), ds)
      + (proximos.length ? `<section class="semana" data-seccion="sello-proximos"><h2><span>${t("sello.proximos")}</span></h2>${carril(proximos.slice(0, 12).map(enCarril))}</section>` : "")
      + (VISTA === "rejilla" && arts.length > 1 ? filaArtistas(t("sello.sus_artistas"), "sello-artistas", arts.slice(0, 16).map(([a, l]) => caraArtista(a, l.find(d => d.portada)))) : "") + sobreSello(f, ds));
}
// al buscar, primero los artistas y los sellos que se llaman así (si los hay) y luego los discos
function gruposBusqueda(lista) {
  const q = limpiaBusqueda(estado.q); if (!q) return "";
  const arts = new Map(), sellos = new Map(), casa = x => ` ${limpiaBusqueda(x)}`.includes(" " + q);
  for (const d of ordenFama([...lista])) { if (casa(d.artista) && !arts.has(d.artista)) arts.set(d.artista, d); if (d.sello && casa(d.sello) && d.portada) { const k = claveSello(d.sello); if (!sellos.has(k)) sellos.set(k, [d.sello]); if (sellos.get(k).length < 5) sellos.get(k).push(d); } }
  // en una sola fila, para que los discos encontrados no queden fuera de la pantalla: tres artistas y un sello, tres y uno…
  const caras = [...arts].slice(0, 12).map(([a, d]) => caraArtista(a, d));
  [...sellos.values()].slice(0, 6).forEach(([s, ...ds], i) => caras.splice(Math.min(caras.length, i * 4 + 3), 0, `<button class="a-par" data-ir-sello="${esc(s)}">${mosaico(ds, "88px", "88px")}<span class="a-par-nombre"${LE()}>${esc(s)}</span><small>${esc(t("ficha.dato.sello"))}</small></button>`));
  return caras.length ? filaArtistas(t(sellos.size ? arts.size ? "buscar.artistas_y_sellos" : "sellos.titulo" : "buscar.artistas"), "q-grupos", caras) : "";
}
// N9.617: lo nuevo de los sellos que sigues
function seccionDeSellos() {
  const desde = restarMeses(HOY, 2), ds = Object.keys(SELLOS_SEGUIDOS).length ? DATOS.discos.filter(d => d.fecha >= desde && !esFuturo(d) && sigueSello(d.sello)).sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, 24) : [];
  return !ds.length ? "" : `<section class="semana" data-seccion="de-tus-sellos"><h2><span>${t("sello.de_los_que_sigues")}</span><span>${ds.length}</span></h2><div class="rejilla">${ds.map(d => tarjeta(d)).join("")}</div></section>`;
}
// G4: los artistas que sigues, para ir a su página; también cuando aún no has guardado ningún disco (N9.570: antes no salían)
function seccionSiguiendo() {
  const n = Object.keys(SIGUIENDO).length, sellos = Object.values(SELLOS_SEGUIDOS).sort((a, b) => a.localeCompare(b));
  return (!n ? "" : `<section class="bloque" data-seccion="siguiendo"><h2><span>${t("artista.que_sigues")}</span><span>${n}</span></h2>
      <div class="chips">${Object.values(SIGUIENDO).sort((a, b) => a.localeCompare(b)).map(a => `<button class="chip" data-ir-artista="${esc(a)}">${esc(a)}</button>`).join("")}</div></section>`)
    + (!sellos.length ? "" : `<section class="bloque" data-seccion="sellos-seguidos"><h2><span>${t("sello.que_sigues")}</span><span>${sellos.length}</span></h2>
      <div class="chips">${sellos.map(s => `<button class="chip" data-ir-sello="${esc(s)}">${esc(s)}</button>`).join("")}</div></section>`) + seccionDeSellos();
}
function pintar() {
  $("#contenido").removeAttribute("aria-busy"); delete $("#contenido").dataset.amedias;
  const k = claveVista(), f = familiaVista();
  if (restaurarVista(k)) { TURNO_PINTADO++; avisarFallo(); ponerSitio(); if (FOCO_SECCION) focoEncabezado(); return; }
  VISTAS.pendiente = k; VISTAS.familia = f; VISTAS.espera = false; VISTAS.parcial = false; VISTAS.lista = null;
  pintarVista();
  colocarBotonesVista($("#contenido")); ponerMandos(); if (FOCO_SECCION) focoEncabezado();      // N9.471 (D4)
  if (faltaPorFallo()) VISTAS.espera = true;      // a medias: no se guarda para volver a ella
  VISTAS.actual = { k, f, ver: VISTAS.ver, ok: !VISTAS.espera && !VISTAS.parcial, tandas: estado.tandas, dep: depVista(), seq: VISTAS.seq, lista: VISTAS.lista, clases: $("#contenido").className };
  ponerSitio(); avisarFallo();
}
// N9.607: «TEN» enseñaba 30 discos («Everyone for Ten Minutes», «Tennis»…) antes que «TEN – TEN». Primero lo que se llama justo así, luego las palabras enteras
function primeroLoExacto(ds, q) {
  const limpio = x => norm(x).replace(/[^\p{L}\p{N}]+/gu, " ").trim().replace(/^the /, ""), b = limpio(q); if (!b) return ds;
  const palabras = b.split(" "), nivel = d => { const a = limpio(d.artista), x = limpio(d.titulo), todo = ` ${a} ${x} `;
    return a + " " + x === b || x + " " + a === b ? 0 : a === b || x === b ? 1 : palabras.every(p => todo.includes(` ${p} `)) ? 2 : 3; };
  const n = new Map(ds.map(d => [d, nivel(d)])); return ds.sort((x, y) => n.get(x) - n.get(y));
}
// En qué orden sale una lista (un género, un sello, una búsqueda, por nota…): lo usan la pantalla y la preparación de sus fotos
const porMesODeSello = () => { const deSello = paginaActual()?.[0] === "sello";      // N9.617: un sello saca uno o dos discos al mes: van por años y por fecha
  return { porMeses: !estado.q && estado.orden === "fecha", deSello, mesDe: d => (d.fecha > HOY ? "p" : "") + d.fecha.slice(0, deSello ? 4 : 7) }; };
// El más conocido de cada mes va en grande si tiene buena nota y foto
const conDiscoGrande = ds => !!(ds[0].nota >= 7 && ds[0].portada && ds.length > 2);
const tituloMes = (m, n, grande, deSello = false) => `<h3 class="mes-grupo${grande ? " con-grande" : ""}"${deSello ? "" : ` data-mes="${m.slice(-7)}"`}><span>${deSello ? m.slice(-4) : esc(FMT.mesAnio.format(comoFecha(m.slice(-7) + "-01")))}${m[0] === "p" ? ` · ${t("ficha.proximamente")}` : ""}</span><span>${t("discos.n", { n })}</span></h3>`;
function ordenDeLista(porMes = new Map()) {      // `porMes`: ahí quedan los discos de cada mes
  const { orden } = estado, { porMeses, deSello, mesDe } = porMesODeSello();
  if (orden === "artista") { const { compare } = new Intl.Collator(); return ds => porClave([...ds], d => norm(d.artista), (x, y, a, b) => compare(x, y) || desempate(a, b)); }
  if (orden !== "fecha") { const clave = orden === "nota" ? (d => d.nota == null ? -1 : ponderada(d) * 1000 + d.n_notas / 1000) : orden === "fama" ? (d => d.fama || 0) : (d => d.n_resenas * 100 + (d.nota ?? 0));
    return ds => porClave([...ds], clave, (x, y, a, b) => y - x || desempate(a, b)); }
  if (!porMeses) return ds => primeroLoExacto(ordenFama([...ds]), estado.q);
  return ds => {      // N9.494: dentro de cada mes el orden se decide con TODOS sus discos, no con los pintados: si no, cada tanda recolocaba las tarjetas que ya se estaban viendo
    porMes.clear(); for (const d of [...ds].sort((a, b) => ((a.fecha > HOY) - (b.fecha > HOY)) || (a.fecha > HOY ? a.fecha.localeCompare(b.fecha) : 0) || desempate(a, b))) { const m = mesDe(d); if (!porMes.has(m)) porMes.set(m, []); porMes.get(m).push(d); }
    return [...porMes.values()].flatMap(ds => deSello ? ds : ordenFama(ds)); };
}
// Una semana de la portada. La que aún no ha llegado, o queda lejos, es su título y un sitio con su alto (pedirSemanas, 02-portadas.js)
const semanaAntes = k => { const x = comoFecha(k); x.setUTCDate(x.getUTCDate() - 7); return x.toISOString().slice(0, 10); };
const mesSemana = k => { const m = finSemana(k).slice(0, 7), hoy = HOY.slice(0, 7); return m > hoy ? hoy : m; };
const tituloDeSemana = k => `<h2><span>${t("inicio.semana_del", { fecha: fechaLarga(k) })}</span><span>${verTodo({ desde: k, hasta: finSemana(k), orden: "fecha" })}</span></h2>`;
const semanaHTML = (k, top = SEM_TOP.get(k), ds = top?.ds || discosDeSemana(k)) => ds.length ? `<section class="semana" data-semana="${k}" data-mes="${mesSemana(k)}">${tituloDeSemana(k)}${top ? carril(ds.map(enCarril)) + menosConocidos(top.n - ds.length, `data-de-semana="${k}"`) : rejillaFama(ds, MIN_VISIBLES, false, " carril")}</section>` : "";
const sitioSemana = k => { const llego = !faltaDeSemana(k).length; return `<section class="semana ${llego ? "hueco" : "semana-falta"}" data-semana="${k}" data-mes="${mesSemana(k)}"${llego ? ` data-hueco="${huecoDeSemana(k)}"` : ""} data-titulo="${esc(t("inicio.semana_del", { fecha: fechaLarga(k) }))}"></section>`; };      // un solo elemento: son más de cien
function pintarVista() {
  TURNO_PINTADO++;
  PRIORITARIAS = 4; ALTAS = 0; ESCRITOS = 0; FILA = null; olvidarHuecos();
  if (estado.generos) return estado.generos === "sellos" ? pintarSellos() : pintarGeneros();
  const lista = losQuePasan(); VISTAS.seq = VISTAS.nuevos.length;
  const main = $("#contenido"); CABECERA = cabeceraActual(); if (estado.sello && lista.length && paginaActual()?.[0] === "sello") $("#tituloPagina").textContent = lista[0].sello;
  main.classList.toggle("lista", VISTA === "lista"); main.classList.toggle("grande", VISTA === "grande");
  main.classList.toggle("tabla", VISTA === "tabla");
  main.classList.toggle("pagina-artista", !!estado.artista); document.documentElement.classList.remove("carga-artista", "carga-pagina");   // N9.88: desde aquí lo mantiene la clase de main
  if (enListas()) return pintarListas(main);
  const cuantos = totalPerezoso() ?? lista.length;      // N9.488: con la lista a medias se dice el total de verdad, no lo cargado
  if ($("#sugerencias").hidden) anunciar(t("discos.n", { n: cuantos }));      // N9.471 (D5): con las sugerencias abiertas se anuncian ellas, no el recuento de la lista de detrás
  const claveA = estado.artista && claveArtista(estado.artista);
  if (!lista.length && claveA && ((!COMPLETO && !ARTISTA_PROBADO.has(claveA)) || artistaDe(estado.artista) === null)) {      // N9.494: aún no hay ningún disco suyo: su nombre y el sitio de lo demás; si su fichero falló, el aviso con «Reintentar»
    pintarArtista(lista, main); return;
  }
  if (!lista.length && estado.artista) {        // N9.88 (A3): un artista que no existe no es «filtros sin resultados»
    main.innerHTML = `<div class="estado vacio-caja" data-seccion="artista-no-encontrado"><h1 class="a-nombre" tabindex="-1">${esc(estado.artista)}</h1>
      <p>${t("artista.no_encontrado", { nombre: estado.artista })}</p><button class="chip vacio-salida" data-vacio-salida="novedades">${t("estado.ver_novedades")}</button></div>`;
    anunciar(t("artista.no_encontrado", { nombre: estado.artista }));
    if (FOCO_NOMBRE) { FOCO_NOMBRE = false; $(".a-nombre", main).focus({ preventScroll: true }); }
    return;
  }
  const perdidos = estado.milista ? guardadosPerdidos() : [];
  if (!lista.length && !perdidos.length) {
    // una búsqueda sin resultados (p. ej. con una errata: «Intesifier»): los artistas y discos de nombre más parecido
    const parecidos = estado.q && !estado.milista ? parecidosA(estado.q) : [];
    // N9.4: el vacío ofrece una salida dentro del propio contenido (nada de texto seco): ver novedades o quitar filtros
    const salida = estado.milista && !Object.keys(MI_LISTA).length
      ? `<button class="chip vacio-salida" data-vacio-salida="novedades">${t("estado.ver_novedades")}</button>`
      : `<button class="chip vacio-salida" data-vacio-salida="limpiar">${t("filtros.quitar_todo")}</button>`;
    if (faltaPorFallo()) { main.innerHTML = htmlFallo(); return; }      // N9.533: «no hay discos» sería mentira: no se han podido bajar
    main.innerHTML = `<div class="estado vacio-caja"><p>${estado.milista && !Object.keys(MI_LISTA).length ? t("estado.lista_vacia") : estado.q ? t("estado.nada_para", { q: estado.q }) : t("estado.sin_resultados")}</p>`
      + (estado.q && !estado.milista ? `<p class="vacio-nota">${t("busqueda.todos_los_anios")}</p>` : "") + salida + `</div>` + (estado.milista ? seccionSiguiendo() + paraEmpezar() : "")
      + (parecidos.length ? `<section class="bloque" data-seccion="quisiste"><h2><span>${t("busqueda.quisiste")}</span></h2><ul class="quisiste">${parecidos.map(x =>
        x.d ? `<li><button class="abre-ficha fila" data-id="${esc(x.d.id)}"><span class="portada t-mini">${portadaHTML(x.d, false, "48px")}</span><span class="s-tipo">${t("sug.disco")}</span> <b>${esc(x.d.titulo)}</b> <span>${esc(x.d.artista)}</span></button></li>`
            : x.c ? `<li><button class="abre-ficha fila" data-id="${esc(x.id)}"><span class="s-tipo">${t("sug.cancion")}</span> <b>${esc(x.c)}</b> <span>${esc(x.a)}</span></button></li>`
            : x.s ? `<li><button class="enlace-filtro" data-ir-sello="${esc(x.s)}"><span class="s-tipo">${t("sug.sello")}</span> <b>${esc(x.s)}</b></button></li>`
            : `<li><button class="enlace-filtro" data-ir-artista="${esc(x.a)}"><span class="s-tipo">${t("sug.artista")}</span> <b>${esc(x.a)}</b></button></li>`).join("")}</ul></section>` : "");
    return;
  }
  let html = "";
  if (estado.artista) { pintarArtista(lista, main); return; }
  if (estado.orden === "mejor") { pintarRanking(lista, main); return; }
  if (estado.orden === "calendario") { pintarCalendario(lista, main); return; }
  if (VISTA === "tabla" && !estado.milista) { pintarTabla(lista, main); return; }
  if (estado.orden === "fecha" && !estado.milista && porDias()) { pintarPorDias(lista, main); return; }
  let cola = "";      // N9.569: detrás de lo guardado (antes salían hasta 24 discos ajenos por delante de los tuyos)
  if (estado.milista) {      // discos de los artistas que has guardado y que aún no están en tu lista
    const tuyos = new Set(Object.values(MI_LISTA).map(x => norm(x.a)));
    const nuevos = DATOS.discos.filter(d => !MI_LISTA[d.id] && tuyos.has(norm(d.artista)))
      .sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, 24);
    if (nuevos.length) cola = `<section class="semana prox" data-seccion="de-tus-artistas"><h2><span>${t("lista.de_tus_artistas")}</span><span>${nuevos.length}</span></h2>
      <p class="aviso">${t("lista.de_tus_artistas_aviso")}</p>
      <div class="rejilla">${nuevos.map(d => tarjeta(d)).join("")}</div></section>`;
  }
  if (estado.milista) cola = seccionSiguiendo() + cola;
  if (estado.milista && estado.orden === "fecha") {     // Mi lista: para escuchar, favoritos y escuchados
    for (const st of ESTADOS) {
      const ds = lista.filter(d => MI_LISTA[d.id]?.e?.[st]).sort(desempate);
      if (ds.length) html += `<section class="semana" data-seccion="lista-${st}"><h2><span>${t("lista.sec_" + st)}</span><span>${ds.length}</span></h2>
        <div class="rejilla">${ds.map(d => tarjeta(d)).join("")}</div></section>`;
    }
    if (perdidos.length) html += `<section class="bloque" data-seccion="lista-perdidos"><h2><span>${t("lista.perdidos")}</span><span>${perdidos.length}</span></h2><p class="aviso">${t("lista.perdidos_aviso")}</p>
      <ul class="f-lista">${perdidos.map(([id, x]) => `<li><b>${esc(x.t)}</b> – ${esc(x.a || "")} <button class="chip chip-sm" data-olvidar="${esc(id)}">${t("lista.quitar")}</button></li>`).join("")}</ul></section>`;
    main.innerHTML = html + cola; return;
  }
  if (estado.orden !== "fecha") {
    const orden = ordenDeLista()(lista);
    const titulo = t("orden." + (["nota", "fama", "artista"].includes(estado.orden) ? estado.orden : "resenas"));
    html += `<section class="semana" data-seccion="orden" aria-label="${titulo}"><h2 class="barra-lista"><span class="b-n">${t("discos.n", { n: orden.length })}</span>${selectorOrdenVista()}${botonesVista()}</h2>
      ${enTrozos(orden)}</section>`;
    main.innerHTML = html + cola;
  } else if (hayBusqueda() && !porDias()) {
    // Con un filtro o una búsqueda: una sola lista de resultados, los más conocidos primero (no agrupada por semanas,
    // que enseñaba «La semana pasada · 2 discos» aunque el botón dijera «Ver 187»)
    // N8.1 (7-dic): sin texto de búsqueda y ordenado por fecha (un año, «Todas las fechas», un género…): los meses van de
    // más reciente a más antiguo (lo que aún no ha salido, al final), cada uno con su cabecera, y dentro de cada mes los más conocidos primero. Con texto
    // de búsqueda manda lo que más se parece (los más conocidos primero), como antes.
    // (ya salidos: del más reciente al más antiguo; los próximos, al final y por orden de salida)
    const { porMeses, deSello, mesDe } = porMesODeSello(), porMes = new Map(), ordenar = ordenDeLista(porMes), orden = ordenar(lista);
    const vis = aSalvo(orden);
    let cuerpo;
    const porGrupos = vis => {
      const grupos = new Map();
      for (const d of vis) { const m = mesDe(d); if (!grupos.has(m)) grupos.set(m, []); grupos.get(m).push(d); }
      return [...grupos].map(([m, ds]) => { const grande = conDiscoGrande(ds); return `${tituloMes(m, porMes.get(m).length, grande, deSello)}
        ${enTrozos(ds, grande)}`; }).join("");
    };
    const filas = porMeses && conFilas(), antes = laLista();      // N9.706: la lista por filas
    if (filas) cuerpo = '<div class="filas"></div>'; else if (porMeses) cuerpo = porGrupos(vis); else cuerpo = enTrozos(vis);
    html += `<section class="semana" data-seccion="resultados"><h2 class="barra-lista"><span class="b-n">${t("discos.n", { n: cuantos })}</span>${selectorOrdenVista()}${botonesVista()}</h2>
      ${cuerpo}</section>`;
    if (!filas) html += botonMas(vis.length, totalPerezoso());
    main.innerHTML = gruposBusqueda(lista) + html; if (filas) { ponerLista(CAJAS_FILAS[0], antes); return; }
    const seccion = main.querySelector('[data-seccion="resultados"]');
    listaLarga(orden, ordenar, ds => anadirHTML(seccion, porMeses ? porGrupos(ds) : enTrozos(ds)));      // lo que llega empieza siempre en un mes nuevo (`aSalvo`)
  } else {
    const prox = DATOS.discos.filter(d => esFuturo(d) && pasa(d, "", true)).sort((a, b) => a.fecha.localeCompare(b.fecha));
    const publ = lista.filter(d => d.fecha <= HOY);
    discosDeSemana(""); const claves = [...SEMANAS.de.keys()].sort().slice(-1);      // la última semana con discos y, detrás, todas las anteriores hasta el primer año
    if (claves.length) for (let k = semanaAntes(claves[0]), fin = lunes(`${todosLosAnios()[0]}-01-01`); k >= fin; k = semanaAntes(k)) claves.push(k);
    // 0. D4: novedades de los artistas que sigues, arriba (los dos últimos meses)
    if (Object.keys(SIGUIENDO).length || Object.keys(SELLOS_SEGUIDOS).length) {
      const desdeSeg = restarMeses(HOY, 2);
      const deSeguidos = lista.filter(d => (sigue(d.artista) || sigueSello(d.sello)) && d.fecha >= desdeSeg).sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, 12);
      if (deSeguidos.length) html += `<section class="semana" data-seccion="tus-artistas"><h2><span>${t("inicio.de_tus_artistas")}</span><span>${deSeguidos.length}</span></h2>
        <div class="rejilla">${deSeguidos.map(d => tarjeta(d)).join("")}</div></section>`;
    }
    // 1. Esta semana (la última semana con discos publicados)
    if (claves.length) {
      const k0 = claves[0], ds = discosDeSemana(k0);
      html += `<section class="semana" data-seccion="semana" data-mes="${k0.slice(0, 7)}"><h2 class="barra-lista"><span>${tituloSemana(k0)}<small class="b-cuantos">${t("inicio.semana_del", { fecha: fechaCorta(k0) })}<span class="nb"> · ${t("discos.n", { n: ds.length })}</span></small></span><button class="abre-leyenda" aria-haspopup="dialog" aria-label="${esc(t("leyenda.abrir"))}" title="${esc(t("leyenda.abrir"))}"><i class="ico-i" aria-hidden="true">i</i></button>${verTodo({ desde: k0, hasta: finSemana(k0), orden: "fecha" })}${botonesVista()}</h2>
        <p class="sub-semana">${t("inicio.semana_del", { fecha: fechaLarga(k0) })} · ${t("discos.n", { n: ds.length })}</p>
        ${rejillaFama(ds, MIN_ESTA_SEMANA, true)}</section>`;
    }
    html += seccionSellosInicio(publ);      // N9.631: los sellos, justo después de lo nuevo (estaban a 1.500 px)
    // 2. Mejores notas recientes (último mes), como AnyDecentMusic
    const haceUnMes = restarMeses(HOY, 1);
    // ordenadas con la nota ponderada por el número de reseñas (como AOTY y "Lo mejor"): una sola reseña de 10 no gana
    const conNota = publ.filter(d => d.nota != null && d.fecha >= haceUnMes).sort(porNota).slice(0, 8);
    if (conNota.length) html += `<section class="bloque" data-seccion="mejores-notas"><h2><span>${t("inicio.mejores_notas")}</span>${verTodo({ orden: "nota", desde: recientes() })}</h2>
      <ol class="lista-notas">${conNota.map(d => filaCompacta(d, true)).join("")}</ol></section>`;
    const corte = html.length;        // U10: "Esta semana" se pinta primero; el resto, en la tarea siguiente
    // 1 bis. Imprescindibles del mes (F7): nota alta con un mínimo de reseñas; si este mes aún no hay, los del anterior
    const mesActual = HOY.slice(0, 7), mesAnterior = restarMeses(HOY, 1).slice(0, 7);
    let mesImp = mesActual, imp = publ.filter(d => d.fecha.startsWith(mesActual) && imprescindible(d));
    if (!imp.length) { mesImp = mesAnterior; imp = [...new Set([...publ, ...RADAR_EXTRA])].filter(d => d.fecha.startsWith(mesAnterior) && imprescindible(d)); }
    imp = imp.sort((a, b) => b.puntos - a.puntos).slice(0, 8);
    if (imp.length) html += `<section class="semana" data-seccion="imprescindibles"><h2><span>${esc(t("inicio.imprescindibles", { mes: FMT.mesLargo.format(comoFecha(mesImp + "-01")) }))}</span><span>${verTodo({ orden: "mejor", anio: mesImp.slice(0, 4), periodo: "mes", mesRanking: mesImp })}</span></h2>
      ${carril(imp.map(enCarril))}</section>`;
    // 1 ter. Under the radar (N5.3): bien reseñados por los medios y poco conocidos (criterio en data/config.yaml)
    const ur = DATOS.under_radar || { resenas: 2, fama_max: 31, max: 8 };
    const cumple = d => d.n_resenas >= ur.resenas && (d.fama ?? 0) < ur.fama_max;
    const radar = [...publ.filter(d => enVentana(d) && cumple(d)), ...RADAR_EXTRA.filter(d => d.fecha <= HOY && cumple(d))].sort((a, b) => b.puntos - a.puntos).slice(0, ur.max);
    if (radar.length) html += `<section class="semana" data-seccion="under-radar"><h2><span>${esc(t("inicio.under_radar"))}</span><span>${verTodo({ orden: "resenas", desde: recientes() })}</span></h2>
      <p class="g-intro">${esc(t("inicio.under_radar_desc", { n: ur.resenas }))}</p>${carril(radar.map(enCarril))}</section>`;
    // 2 bis. Discos a seguir: la frase de su mejor reseña
    const aSeguir = publ.filter(d => d.cita && d.fecha >= haceUnMes)
      .sort((a, b) => (b.cita.n ?? 0) - (a.cita.n ?? 0) || b.puntos - a.puntos).slice(0, 4);
    if (aSeguir.length) html += `<section class="bloque" data-seccion="a-seguir"><h2><span>${t("inicio.a_seguir")}</span>${verTodo({ orden: "resenas", desde: recientes() })}</h2>
      <ul class="a-seguir">${aSeguir.map(filaCita).join("")}</ul></section>`;
    // 3. Destacados de las últimas semanas (más reseñas y mejor nota)
    const haceSeis = restarMeses(HOY, 2);
    const dest = publ.filter(d => enVentana(d) && d.destacado && d.fecha >= haceSeis && !(claves.length && lunes(d.fecha) === claves[0]))
      .sort((a, b) => b.puntos - a.puntos).slice(0, 8);
    if (dest.length) html += `<section class="semana" data-seccion="destacados"><h2><span>${t("cab.destacados")}</span><span>${verTodo({ destacados: true, desde: recientes() })}</span></h2>
      ${carril(dest.map(enCarril))}</section>`;
    // 4. Próximos lanzamientos: lista compacta por fecha
    const nProx = estado.verProximos ? prox.length : 15;
    if (prox.length) html += `<section class="bloque" data-seccion="proximos"><h2><span>${t("inicio.proximos")}</span><span>${verTodo({ orden: "calendario" })}</span></h2>
      <ol class="lista-compacta">${prox.slice(0, nProx).map(d => filaCompacta(d)).join("")}</ol>
      ${prox.length > nProx ? `<button class="mas" id="masProx">${t("inicio.ver_proximos", { n: prox.length })}</button>` : ""}</section>`;
    // 5. Recientes: las semanas anteriores
    if (claves.length > 1) html += `<div data-seccion="recientes">${claves.slice(1).map((k, i) => i < 2 && !faltaDeSemana(k).length ? semanaHTML(k) : sitioSemana(k)).join("")}</div>`;
    const resto = html.slice(corte), turno = TURNO_PINTADO;
    // U10: las tarjetas que ya venían escritas en la página se transforman en las de verdad sin quitarlas: la primera
    // portada que se ve no depende de descargar los datos y no se vuelve a pintar
    const previa = main.querySelector("section.previa");
    const tpl = document.createElement("template"); tpl.innerHTML = html.slice(0, corte);
    const nueva = tpl.content.querySelector('[data-seccion="semana"]');
    if (NAV.sitio?.y || VISTAS.actual?.k === VISTAS.pendiente) { main.innerHTML = html; conectarMas(); return; }
    if (previa && nueva?.parentNode === tpl.content) {
      const nodos = [...tpl.content.childNodes], i = nodos.indexOf(nueva);
      for (const c of [...main.childNodes]) if (c !== previa) c.remove();
      previa.before(...nodos.slice(0, i)); previa.after(...nodos.slice(i + 1));
      fusionar(previa, nueva);
    } else main.innerHTML = html.slice(0, corte);
    if (resto) {       // así el navegador enseña antes lo primero y no se bloquea pintando toda la portada de golpe
      VISTAS.parcial = true;      // hasta que llegue el resto no se guarda esta pantalla (W3)
      setTimeout(() => { if (turno !== TURNO_PINTADO) return; anadirHTML(main, resto); conectarMas(); if (VISTAS.actual) VISTAS.actual.ok = !VISTAS.espera; }, 0);
      return;
    }
  }
  conectarMas();
}

// E10 (como ListenBrainz): un periodo corto (una semana, un mes, 30 días) se agrupa por día, con una línea de tiempo
// arriba para saltar a una fecha.
function porDias() {
  if (!estado.desde || !estado.hasta) return false;
  return (Date.parse(estado.hasta) - Date.parse(estado.desde)) / 864e5 <= 31;
}
function pintarPorDias(lista, main) {
  const exactos = lista.filter(d => d.fecha_exacta), sinDia = lista.filter(d => !d.fecha_exacta);
  const dias = new Map();
  for (const d of exactos) { if (!dias.has(d.fecha)) dias.set(d.fecha, []); dias.get(d.fecha).push(d); }
  const claves = [...dias.keys()].sort().reverse();
  const orden = ordenFama;
  const mejor = VISTA === "rejilla" && orden(exactos.filter(d => d.portada && d.nota >= 7 && d.fecha <= HOY))[0];      // el más conocido con buena nota abre la semana o el mes
  let html = `${tituloPeriodo(lista.length)}<nav class="linea-tiempo" aria-label="${t("dias.saltar")}">${claves.map(k =>
    `<button class="chip chip-sm" data-dia="${k}"${k === HOY ? ' aria-current="date"' : ""}>${esc(FMT.diaCorto.format(comoFecha(k)))}<small>${FMT.num.format(dias.get(k).length)}</small></button>`).join("")}
    ${sinDia.length ? `<button class="chip chip-sm" data-dia="sin">${t("dias.sin_dia")}<small>${FMT.num.format(sinDia.length)}</small></button>` : ""}</nav>`;
  const diaHTML = k => {
    const ds = orden(dias.get(k));
    return `<section class="semana dia" id="dia-${k}" data-seccion="dia"><h2><span>${esc(FMT.diaLargo.format(comoFecha(k)))}</span><span>${t("discos.n", { n: ds.length })}</span></h2>
      ${trozo(ds, () => rejillaFama(ds), "div", repartirFama(ds).vis.length)}</section>`;
  };
  if (mejor && lista.length >= 12) html += `<div class="rejilla protagonista" data-seccion="periodo-mejor">${heroe(mejor)}</div>`;
  html += claves.map(diaHTML).join("");
  if (sinDia.length) html += `<section class="semana dia" id="dia-sin" data-seccion="dia"><h2><span>${t("dias.sin_dia")}</span><span>${t("discos.n", { n: sinDia.length })}</span></h2>
      ${enTrozos(orden(sinDia))}</section>`;
  main.innerHTML = html; conectarMas();
  $(".linea-tiempo", main).onclick = e => {
    const b = e.target.closest("button[data-dia]"); if (!b) return;
    const sec = document.getElementById("dia-" + b.dataset.dia);
    if (sec) { sec.scrollIntoView(); rellenar(); sec.scrollIntoView();      // directo: deslizarse por un mes entero eran segundos, y al escribirse lo de en medio se quedaba corto
      sec.querySelector(".tarjeta")?.focus({ preventScroll: true }); }
  };
}
