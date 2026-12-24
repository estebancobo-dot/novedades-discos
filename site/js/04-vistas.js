"use strict";
// Vistas del listado: Esta semana, tabla, calendario, Lo mejor (ranking), listas anuales.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// X14: «Esta semana» solo si de verdad es la semana de hoy (con el reloj del móvil, no con la fecha de los datos:
// los datos se recogen los sábados y el viernes siguiente esa semana ya es «la pasada»).
function tituloSemana(k) {
  const hoyReal = fechaMovil(), estaSemana = lunes(hoyReal);
  const pasada = comoFecha(estaSemana); pasada.setUTCDate(pasada.getUTCDate() - 7);
  return k === estaSemana ? t("inicio.esta_semana") : k === pasada.toISOString().slice(0, 10) ? t("inicio.semana_pasada")
    : t("inicio.semana_del", { fecha: fechaLarga(k) });
}
// R42 (4-dic): los discos más conocidos primero. Por puntos (la fama en quintiles: seguidores y oyentes del artista,
// reseñas, listas, Wikipedia); dentro de cada nivel, con portada antes y por fama. Debe coincidir con
// scraper/web.py (_orden_semana): las primeras tarjetas ya vienen escritas en la página.
const LIGERA = /^img\/|\/portadas-\d+\/|dzcdn\.net|coverartarchive\.org|bcbits\.com|mzstatic\.com/;
function ordenFama(ds) {
  return ds.sort((a, b) => (b.interes || 0) - (a.interes || 0) || (!!b.portada - !!a.portada) || (b.fama || 0) - (a.fama || 0)
    || (LIGERA.test(b.portada || "") - LIGERA.test(a.portada || "")) || b.n_resenas - a.n_resenas || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));   // el id desempata igual que en scraper/web.py (_orden_semana)
}
// Rejilla de una semana o un día: los conocidos a la vista y los poco conocidos (1–2 puntos) plegados detrás de un
// botón, para que no tapen a los importantes. Si casi todos son poco conocidos, se enseñan al menos MIN_VISIBLES.
const MIN_VISIBLES = 8, MIN_ESTA_SEMANA = 4, MAX_POR_ARTISTA = 2;      // N9.611: en una semana floja (Navidad), «Esta semana» no llena la portada de discos sin nota: enseguida vienen los mejores del mes
const MAX_CARRIL = 12;
function rejillaFama(ds, minimo = MIN_VISIBLES, conHeroe = false, clase = "") {
  // N9.498: de un artista poco conocido, dos a la vista como mucho (Rumonoise, 249 discos en un año, llenaba los días flojos)
  const n = Math.max(minimo, ds.filter(d => (d.interes || 0) >= 3).length), vis = [], resto = [], de = {};
  for (const d of ds) ((d.interes || 0) >= 3 || (vis.length < n && (de[d.artista] = (de[d.artista] || 0) + 1) <= MAX_POR_ARTISTA) ? vis : resto).push(d);
  if (clase && vis.length > MAX_CARRIL) resto.unshift(...vis.splice(MAX_CARRIL));      // N9.633: una fila que se desliza no lleva 150 portadas; las demás, debajo o en «Ver todo»
  const lista = conHeroe ? `<div class="rejilla protagonista">${heroe(vis[0])}</div>${carril(vis.slice(1).map(d => tarjeta(d)), undefined, Math.max(EN_FILA, document.querySelectorAll(".previa .carril > .tarjeta").length))}` : clase ? carril(vis.map(d => tarjeta(d))) : `<div class="rejilla">${vis.map(d => tarjeta(d)).join("")}</div>`;
  return lista + (resto.length
    ? `<button class="mas menos-conocidos" aria-expanded="false">${t("inicio.menos_conocidos", { n: resto.length })}</button>
       <div class="rejilla" hidden data-plegados="${esc(resto.map(d => d.id).join(" "))}"></div>` : "");
}

function conectarMas() {
  const mas = $("#mas");
  if (mas) mas.onclick = () => { if (mas.hasAttribute("data-resto") && RESTO_PENDIENTE) cargarResto(true).then(pintarMas); else pintarMas(); };      // portada: las semanas anteriores esperan al resto (N9.102-4.9)
  alVagar(medirTrozos);
  // carga continua: al acercarse el botón "Ver más", se pinta la tanda siguiente (el botón sigue para teclado)
  observadorMas?.disconnect();
  if (mas && "IntersectionObserver" in window) {
    observadorMas = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { observadorMas.disconnect(); mas.click(); } },
      { rootMargin: `${MARGEN_LISTA}px 0px` });
    observadorMas.observe(mas);
  }
  const masProx = $("#masProx");
  if (masProx) masProx.onclick = () => { estado.verProximos = true; pintar(); };
}

// Tabla de todos los lanzamientos (E9, como AllMusic): ordenable por fecha, artista, disco, sello, género y nota.
const COLUMNAS = [["fecha", d => d.fecha], ["artista", d => norm(d.artista)], ["disco", d => norm(d.titulo)],
  ["sello", d => norm(d.sello || "")], ["genero", d => norm(estiloDe(d, 1))], ["nota", d => d.nota ?? -1],
  ["resenas", d => d.n_resenas || 0], ["pais", d => norm(d.pais ? nombrePais(d.pais) : "")]];
function pintarTabla(lista, main) {
  const { campo = "fecha", dir = "desc" } = estado.tabla || {};
  const clave = Object.fromEntries(COLUMNAS)[campo];
  const ordenar = ds => porClave(ds, clave, (x, y, a, b) => {
    if (campo === "fecha" && dir === "desc" && (a.fecha > HOY) !== (b.fecha > HOY)) return a.fecha > HOY ? 1 : -1;      // N9.56: lo anunciado, después de lo publicado
    if (campo === "fecha" && dir === "desc" && a.fecha > HOY) return a.fecha < b.fecha ? -1 : 1;
    return (x < y ? -1 : x > y ? 1 : 0) * (dir === "asc" ? 1 : -1) || b.fecha.localeCompare(a.fecha); }), orden = ordenar([...lista]);
  const vis = orden.slice(0, estado.tandas * 100);
  const cab = COLUMNAS.map(([c]) => `<th scope="col" aria-sort="${c === campo ? (dir === "asc" ? "ascending" : "descending") : "none"}">
      <button data-col="${c}">${t("tabla." + c)}${c === campo ? (dir === "asc" ? " ▲" : " ▼") : ""}</button></th>`).join("");
  // N9.121: cada celda lleva su clase para que en móvil la fila sea de dos líneas (disco + artista) y sin celdas vacías
  const fila = d => `<tr><td class="t-fecha"><span class="portada t-mini" data-abrir="${esc(d.id)}">${portadaHTML(d, false, "48px")}</span><span>${d.fecha.startsWith(HOY.slice(0, 4)) || d.fecha_exacta === false ? fechaDisco(d) : fechaLarga(d.fecha)}</span></td><td class="c-artista" title="${esc(d.artista)}">${esc(d.artista)}</td>
      <td class="c-disco"><button class="abre-ficha enlace-filtro" data-id="${esc(d.id)}" title="${esc(d.titulo)}">${esc(d.titulo)}</button></td>
      <td class="c-sello" title="${esc(d.sello || "")}">${esc(d.sello || "")}</td><td class="c-genero">${esc(estiloDe(d, 1))}</td>
      <td class="c-nota">${cajaNota(d)}</td><td class="t-num c-resenas">${d.n_resenas || ""}</td><td class="c-pais">${esc(d.pais ? nombrePais(d.pais) : "")}</td></tr>`;
  const filas = ds => { let h = ""; for (let i = 0; i < ds.length; i += 100) h += `<tbody class="trozo" data-caben="100">${ds.slice(i, i + 100).map(fila).join("")}</tbody>`; return h; };
  main.innerHTML = `<section class="semana" data-seccion="tabla"><h2 class="barra-lista"><span class="b-n">${t("discos.n", { n: totalPerezoso() ?? orden.length })}${RESTO_PENDIENTE ? "+" : ""}</span>${botonesVista()}</h2>
    <div class="tabla-caja"><table class="tabla-discos"><thead><tr>${cab}</tr></thead>${filas(vis)}</table></div>
    ${orden.length > vis.length ? `<button class="mas" id="mas">${t("comun.ver_mas")}</button>` : ""}</section>`;
  main.querySelector("thead").onclick = e => {
    const b = e.target.closest("button[data-col]"); if (!b) return;
    const c = b.dataset.col;
    estado.tabla = { campo: c, dir: c === campo ? (dir === "asc" ? "desc" : "asc") : (["fecha", "nota", "resenas"].includes(c) ? "desc" : "asc") };
    estado.tandas = 1; pintar();
  };
  const mas = $("#mas"); if (mas) mas.onclick = pintarMas;
  const tabla = main.querySelector("table"); crecer(100, orden, ordenar, filas, ds => anadirHTML(tabla, filas(ds)));
  alVagar(medirTrozos);
  pintarMeses();
}

const masEsperados = lista => ordenFama(lista.filter(d => d.fecha > HOY && d.portada)).slice(0, 12);
function caraDia(ds) {      // N9.557: para la casilla, una foto que llegue pronto: Cover Art Archive tardó 4,3 s (22-dic); solo si el día no tiene otra
  const portada = (ds.find(d => d.portada && !d.portada.includes("coverartarchive.org")) || ds.find(d => d.portada))?.portada, juego = srcsetPortada(portada);
  return portada ? `<img src="${esc(portada)}"${juego ? ` srcset="${esc(juego)}" sizes="64px"` : ""} alt="" loading="lazy" onerror="portadaFallida(this)">` : "";
}
// N9.635: las fotos de la primera pantalla de las otras pestañas, para que al tocarlas ya estén (las pide `pedirFotos` cuando no hay nada más que bajar)
async function fotosDeOtrasPestanas() {
  const s = seccionActual(), l = [], lista = DATOS.discos.filter(d => d.portada);
  if (s !== "proximos") {
    const mes = HOY.slice(0, 7), dias = new Map(); for (const d of lista) if (d.fecha.startsWith(mes) && d.fecha_exacta !== false) { if (!dias.has(d.fecha)) dias.set(d.fecha, []); dias.get(d.fecha).push(d); }
    l.push(...masEsperados(lista).slice(0, 4).map(d => portadaHTML(d)), ...[...dias.values()].map(caraDia));
  }
  if (s !== "mejor") l.push(...lista.filter(d => d.fecha.startsWith(String(anioPorDefecto())) && d.fecha <= HOY).sort((a, b) => b.puntos - a.puntos || b.fecha.localeCompare(a.fecha)).slice(0, 6).map(d => portadaHTML(d, false, TAMANOS_GRANDE)));
  if (estado.generos !== "1") l.push(...Object.values(DATOS.familias)[0].grupos.flatMap(g => g.otras ? [] : g.subs).slice(0, 8).map(x => caraGenero(x.id)));
  if (estado.generos !== "sellos") {
    await Promise.all([SELLOS.fotos || pedirJSON("data/sellos.json").then(f => { SELLOS.fotos = f; }), cargarNombres()]).catch(() => { /* sin fotos la lista vale igual */ });
    if (SELLOS.fotos && NOMBRES) l.push(...NOMBRES.s.slice(0, 8).map(x => mosaico(fotosSello(x.nombre))));
  }
  return fotosDe(l.join(""));
}
// Calendario de salidas: un mes por bloque (lunes a domingo); cada día con su número de discos y
// una portada. Al tocar un día se muestran sus discos debajo. Por defecto, el mes en curso.
function pintarCalendario(lista, main) {
  // N4.23: pestañas «Calendario» y «Muy esperados» (los próximos lanzamientos más conocidos, de más a menos fama)
  const vista = estado.vistaProx === "esperados" ? "esperados" : "calendario";
  if (vista === "esperados") {
    const prox = ordenFama(lista.filter(d => d.fecha > HOY)).slice(0, 30);
    main.innerHTML = `<button class="chip" data-vista-prox="calendario">‹ ${t("prox.calendario")}</button><section class="semana" data-seccion="esperados"><h2><span>${t("prox.esperados")}</span><span>${prox.length}</span></h2>
      ${prox.length ? `<div class="rejilla protagonista">${heroe(prox[0])}</div><div class="rejilla">${prox.slice(1).map(d => tarjeta(d)).join("")}</div>` : `<p class="estado">${t("estado.sin_resultados")}</p>`}</section>`;
    main.querySelectorAll("[data-vista-prox]").forEach(b => { b.onclick = () => { pasoFiltro(); estado.vistaProx = b.dataset.vistaProx === "esperados" ? "esperados" : ""; actualizar(); }; });
    return;
  }
  const porDia = new Map();
  const sinDia = lista.filter(d => d.fecha_exacta === false);       // N9.484: de estos solo se sabe el mes: van aparte, no en un día inventado
  for (const d of lista) if (d.fecha_exacta !== false) { if (!porDia.has(d.fecha)) porDia.set(d.fecha, []); porDia.get(d.fecha).push(d); }
  const meses = [...new Set(lista.map(d => d.fecha.slice(0, 7)))].sort();
  const mes = meses.includes(estado.mesCal) ? estado.mesCal : meses.includes(HOY.slice(0, 7)) ? HOY.slice(0, 7) : meses[meses.length - 1], [y, m] = mes.split("-").map(Number);
  const primero = new Date(Date.UTC(y, m - 1, 1)), dias = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const hueco = (primero.getUTCDay() + 6) % 7;                 // lunes = 0
  const i = meses.indexOf(mes);
  let celdas = "";
  for (let k = 0; k < hueco; k++) celdas += `<div class="cal-dia vacio" aria-hidden="true"></div>`;
  for (let dia = 1; dia <= dias; dia++) {
    const f = `${mes}-${String(dia).padStart(2, "0")}`, ds = porDia.get(f) || [];
    celdas += ds.length
      ? `<button class="cal-dia${f === HOY ? " hoy" : f < HOY ? " pasado" : ""}${f === estado.diaCal ? " activo" : ""}" data-dia="${f}" aria-label="${esc(t("cal.dia", { dia, n: ds.length }))}">
          ${caraDia(ds)}<span class="n">${dia}</span><b>${ds.length}</b></button>`
      : `<div class="cal-dia${f === HOY ? " hoy" : ""}"><span class="n">${dia}</span></div>`;
  }
  const sinDiaMes = ordenFama(sinDia.filter(d => d.fecha.startsWith(mes)));
  const delDia = estado.diaCal?.startsWith(mes) ? (porDia.get(estado.diaCal) || []) : [];
  // N9.629: lo más esperado, a la vista encima del calendario
  const esperados = masEsperados(lista);
  main.innerHTML = `${esperados.length >= 4 ? `<section class="bloque" data-seccion="esperados-fila"><h2><span>${t("prox.esperados_corto")}</span><button class="ver-todo" data-vista-prox="esperados">${t("prox.ver_30")} ›</button></h2>${carril(esperados.map(d => tarjeta(d)))}</section>` : ""}<section class="semana calendario"><h2>
      <button class="cal-nav" id="calAnt" ${i <= 0 ? "disabled" : ""} aria-label="${t("cal.anterior")}">‹</button>
      <span>${FMT.mesAnio.format(comoFecha(mes + "-01"))}</span>
      <button class="cal-nav" id="calSig" ${i >= meses.length - 1 ? "disabled" : ""} aria-label="${t("cal.siguiente")}">›</button></h2>
      <div class="cal-cab">${[1, 2, 3, 4, 5, 6, 7].map(k => `<span>${FMT.diaSemana.format(new Date(Date.UTC(2024, 0, k)))}</span>`).join("")}</div>
      <div class="cal-rejilla">${celdas}</div></section>
    ${delDia.length ? `<section class="semana"><h2><span>${fechaLarga(estado.diaCal)}</span><span>${delDia.length}</span></h2>
      <div class="rejilla">${delDia.map(d => tarjeta(d)).join("")}</div></section>` : `<p class="aviso">${t("cal.toca_dia")}</p>`}${sinDiaMes.length ? `<section class="semana" data-seccion="cal-sin-dia"><h2><span>${t("dias.sin_dia")}</span><span>${sinDiaMes.length}</span></h2>
      <div class="rejilla">${sinDiaMes.map(d => tarjeta(d)).join("")}</div></section>` : ""}`;
  main.querySelectorAll("[data-vista-prox]").forEach(b => { b.onclick = () => { pasoFiltro(); estado.vistaProx = b.dataset.vistaProx === "esperados" ? "esperados" : ""; actualizar(); }; });
  const ver = cambio => { pasoFiltro(); Object.assign(estado, cambio); actualizar(); };      // cada mes, día o vista es un paso: «atrás» lo deshace (antes se salía de Próximos)
  $("#calAnt").onclick = () => ver({ mesCal: meses[i - 1] });
  $("#calSig").onclick = () => ver({ mesCal: meses[i + 1] });
  main.querySelectorAll("[data-dia]").forEach(b => { b.onclick = () => ver({ diaCal: b.dataset.dia }); });
  pintarMeses();
}

// Año de "Lo mejor" por defecto: el año en curso; en enero, mientras no llena su lista con discos ya salidos y con reseña (`corto`, scraper.web), el anterior (N9.579).
function anioPorDefecto() {
  const m = DATOS.mejores || {}, este = HOY.slice(0, 4), previo = String(este - 1);
  return m[este] && !(m[este].corto && m[previo]) ? este : m[previo] ? previo : Object.keys(m).sort().reverse()[0] || este;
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
  // N9.554: portada grande, como el resto de listados (antes 64 px): el puesto y la nota van sobre ella
  return `<li><button class="abre-ficha ranking-disco${i ? "" : " con-ambiente"}" data-id="${esc(d.id)}"${i ? "" : tonoDe(d, true)}>
    <span class="t-img"><span class="puesto">${i + 1}</span><span class="portada">${portadaHTML(d, false, i || VISTA !== "rejilla" ? tamanosVista() : TAMANOS_HEROE)}</span></span>
    <span class="r-texto"><b class="r-titulo"${LE()}>${esc(d.titulo)}</b><span class="r-artista"${LE()}>${esc(d.artista)}</span>
      <span class="r-nota">${cajaNota(d)}<small>${t("resenas.n", { n: d.n_notas || d.n_resenas })}</small>${d.listas?.length ? ` <small>${t("mejores.en_listas", { n: d.listas.length })}</small>` : ""}</span>
      <span class="r-meta">${fechaDisco(d)}${estilo ? " · " + esc(estilo) : ""}</span>
      ${imprescindible(d) ? ETIQUETA_IMPRESCINDIBLE() : ""}${VISTA === "grande" ? extraLista(d) : ""}</span>
  </button></li>`;
}

// Lo mejor del año, de un mes o de la semana (F1, F3): por puntos (nota ponderada, listas, reseñas, fuentes).
function pintarRanking(lista, main) {
  const max = DATOS.ranking_max || { anio: 100, mes: 50, semana: 20 };
  const cuentan = lista.filter(d => d.fecha <= HOY && (d.n_resenas || d.listas?.length));        // un lunes, o el día 1, lo nuevo aún no tiene reseñas: se abre el último mes o semana que sí
  const meses = [...new Set(cuentan.map(d => d.fecha.slice(0, 7)))].sort();
  if (estado.periodo === "mes" && !meses.includes(estado.mesRanking))
    estado.mesRanking = meses.includes(HOY.slice(0, 7)) ? HOY.slice(0, 7) : meses[meses.length - 1] || "";
  const semana = lunes(cuentan.map(d => d.fecha).sort().pop() || HOY);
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
  const hasta = estado.tandas * DISCOS_POR_TANDA;      // como los demás listados: los 100 de golpe tardaban en salir el doble que cualquier otra pestaña
  const r = DATOS.imprescindible || { nota: 8, resenas: 3 };
  const boton = (p, txt) => `<button data-periodo="${p}" aria-pressed="${estado.periodo === p}">${txt}</button>`;
  const selAnio = selectorAnio();
  main.innerHTML = `<section class="semana" data-seccion="ranking"><h2 class="barra-lista"><span>${esc(titulo)}</span><button class="abre-leyenda" aria-haspopup="dialog" aria-label="${esc(t("leyenda.abrir"))}" title="${esc(t("leyenda.abrir"))}"><i class="ico-i" aria-hidden="true">i</i></button>${botonesVista()}</h2>
    <div class="periodos" role="group" aria-label="${t("mejores.periodo")}">
      ${selAnio}${boton("anio", t("mejores.anio"))}${boton("mes", t("mejores.mes"))}${boton("semana", t("mejores.semana"))}
      ${estado.periodo === "mes" ? `<label class="orden"><span class="sr">${t("mejores.mes")}</span><select id="mesRanking">${meses.slice().reverse().map(m =>
        `<option value="${m}"${m === estado.mesRanking ? " selected" : ""}>${esc(FMT.mesAnio.format(comoFecha(m + "-01")))}</option>`).join("")}</select></label>` : ""}
      <label class="con-resenas"><input type="checkbox" id="unoPorArtista"${estado.unoPorArtista ? " checked" : ""}> <span>${t("mejores.uno_por_artista")}</span></label>
    </div>
    ${orden.length ? `<ol class="ranking-lista">${orden.slice(0, hasta).map(filaRanking).join("")}</ol>${orden.length > hasta ? `<button class="mas" id="mas">${t("comun.ver_mas")}</button>` : ""}` : `<p class="estado">${t("mejores.sin_discos")}</p>`}
    <p class="aviso">${t("mejores.top", { n: orden.length })} · ${t("mejores.orden")} ${t("mejores.imprescindible_def", { nota: nota1(r.nota), n: r.resenas })}</p></section>`;
  main.insertAdjacentHTML("beforeend", seccionListasAnuales());
  main.insertAdjacentHTML("beforeend", seccionTalDia());
  const puesto = new Map(orden.map((d, i) => [d, i])), filas = ds => ds.map(d => filaRanking(d, puesto.get(d))).join(""), fila = main.querySelector(".ranking-lista");
  crecer(DISCOS_POR_TANDA, orden, () => orden, filas, ds => anadirHTML(fila, filas(ds))); conectarMas();
  main.querySelector(".periodos").onclick = e => {
    const b = e.target.closest("button[data-periodo]"); if (!b) return;
    pasoFiltro(); estado.periodo = b.dataset.periodo; actualizar();
  };
  const sel = main.querySelector("#mesRanking");
  if (sel) sel.onchange = () => { pasoFiltro(); estado.mesRanking = sel.value; actualizar(); };
  main.querySelector("#unoPorArtista").onchange = e => { pasoFiltro(); estado.unoPorArtista = e.target.checked; actualizar(); };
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
  const ls = await fetch(`data/listas/${anio}.json`).then(r => r.ok ? r.json() : r.status === 404 ? [] : null).catch(() => null);
  if (sec.dataset.anioMostrado !== String(anio)) return;       // se pulsó otro año mientras llegaba este
  if (!ls) { caja.innerHTML = htmlFallo("data-listas-otra-vez"); $("button", caja).onclick = () => mostrarListasAnuales(anio); return; }
  // N9.557: con portada donde la tenemos; se ponen al desplegar cada lista (158 listas con unos 20 discos: pintarlas todas de golpe serían miles de elementos)
  const conFotos = ls.some(l => l.d.some(d => d[3]));
  caja.innerHTML = ls.map(l => `<details class="lista-anual${conFotos ? " con-fotos" : ""}"><summary>${logoMedio(l.n)}<b>${esc(l.n)}</b> <span>${t("discos.n", { n: l.d.length })}</span></summary>
    <${l.o ? "ol" : "ul class=\"sin-numero\""}>${l.d.map(([a, ti, id, foto]) => `<li>${conFotos ? `<span class="portada l-mini"${id ? ` data-abrir="${esc(id)}" data-foto="${esc(foto)}"` : ""}><span class="vacia" aria-hidden="true"></span></span>` : ""}<span><button class="enlace-filtro" data-buscar="${esc(a + " " + ti)}">${esc(a)}</button> – ${id ? `<button class="enlace-filtro" data-abrir="${esc(id)}">${esc(ti)}</button>` : esc(ti)}</span></li>`).join("")}</${l.o ? "ol" : "ul"}></details>`).join("")
    || `<p class="estado">${t("estado.sin_resultados")}</p>`;
  caja.querySelectorAll("details").forEach(x => x.addEventListener("toggle", () => {
    if (x.open) x.querySelectorAll("[data-foto]").forEach(p => { p.innerHTML = portadaHTML({ portada: expandirPortada(p.dataset.foto) }, false, "48px"); p.removeAttribute("data-foto"); });
  }));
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
    if (FALLOS.has("mejores-" + estado.anio)) { main.innerHTML = `<div class="periodos">${selectorAnio()}</div>${htmlFallo()}`; return; }
    const anio = estado.anio;
    fetch(`data/mejores/${anio}.json`).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(l => { info.lista = l; }).catch(() => anotarFallo("mejores-" + anio))      // N9.533: un fallo no es una lista vacía
      .then(() => { if (estado.orden === "mejor" && estado.anio === anio) pintar(); });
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
