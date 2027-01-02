"use strict";
// Ficha del disco: servicios de escucha, detalle, críticas, canciones, relacionados y abrirFicha().
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// ------------------------------------------------------------ ficha
// C9: Bandcamp y Qobuz van en «Comprar»; el resto, en «Escuchar» (enlace directo si lo hay; si no, búsqueda)
const COMPRA = new Set(["bandcamp", "qobuz"]);
// N6: «Mi servicio de escucha»: se guarda en el navegador; el botón principal de la ficha y los enlaces de canción van a él
const SERVICIOS_ESC = { tidal: "Tidal", spotify: "Spotify", apple: "Apple Music", deezer: "Deezer", youtube: "YouTube Music", bandcamp: "Bandcamp" };
let SERVICIO_ESC = local.get("servicio", ""); if (!SERVICIOS_ESC[SERVICIO_ESC]) SERVICIO_ESC = "tidal";      // el del usuario (mensaje 545), mientras no se elija otro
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
  // N9.614 (caso de uso C6): siempre hay un botón de escuchar a la vista, y va al servicio elegido: al disco o, si no se conoce su dirección, a su búsqueda (con su lupa). Uno que aún no ha salido, solo si ya está en alguno
  const k = d.enlaces?.[SERVICIO_ESC] || d.fecha <= HOY ? SERVICIO_ESC : Object.keys(SERVICIOS_ESC).find(x => d.enlaces?.[x]); if (!k) return "";
  const { url, directo } = urlServicio(d, k);
  return `<a class="b-escuchar principal" id="fPrincipalEnlace" href="${esc(url)}" target="_blank" rel="noopener">${esc(t("ficha.escuchar_en", { servicio: SERVICIOS_ESC[k] }))}${directo ? "" : " " + ICO_BUSCAR}</a>`;
}
function elegirServicio(d, k) {
  SERVICIO_ESC = k; local.set("servicio", SERVICIO_ESC);
  $("#fPrincipal").innerHTML = htmlPrincipal(d);
  const ol = document.querySelector("#ficha .canciones");
  const cs = d.canciones || CANCIONES_DZ.get(d.id);
  if (ol && cs?.length) ol.outerHTML = htmlCanciones(cs, d).match(/<ol class="canciones">[\s\S]*?<\/ol>/)[0];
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
    ["tidal", "Tidal", urlTidalBusqueda(d, q)],
    ["spotify", "Spotify", `https://open.spotify.com/search/${q}`],
    ["youtube", "YouTube Music", `https://music.youtube.com/search?q=${q}`],
    ["bandcamp", "Bandcamp", `https://bandcamp.com/search?q=${q}&item_type=a`],
    ["apple", "Apple Music", `https://music.apple.com/search?term=${q}`],
    ["qobuz", "Qobuz", `https://www.qobuz.com/search?q=${q}`],
  ].filter(([k]) => !tiene.has(k) && es(k) && d.fecha <= HOY);      // N9.641: uno que aún no ha salido no se busca: solo se enseñan los sitios donde ya está
  const primero = l => l.sort((a, b) => (b[0] === SERVICIO_ESC) - (a[0] === SERVICIO_ESC));
  return primero(directos).map(([k, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${monoServicio(SERVICIOS[k])}${SERVICIOS[k]}</a>`).join("") +
    primero(busquedas).map(([, n, u]) => `<a class="busqueda" href="${u}" target="_blank" rel="noopener" title="${t("comun.busqueda")}">${monoServicio(n)}${n} ${ICO_BUSCAR}</a>`).join("");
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
  x.d = copiaMinima(d);
  if (Object.keys(x.e).length) MI_LISTA[d.id] = x; else delete MI_LISTA[d.id];
  local.set("milista", MI_LISTA); MIS_ARTISTAS = null;
  toast(x.e[st] ? t("lista.guardado") : t("lista.quitado"));
}

// N9.102-4.5: lo que pide una ficha es UN fichero (data/d/<id>.json, ~2 KB): el registro del disco, su detalle y sus «Parecidos» y «Más de este artista»
// ya elegidos y con portada. null = sin red o sin fichero: la ficha lo dice y deja reintentar.
const datosDisco = id => pedirDatos(`data/d/${enc(id)}.json`).catch(() => null);      // sin red: la próxima vez se vuelve a pedir, también desde un enlace o al fallar una foto
const relacionado = r => POR_ID[r.id] || (normalizar([r]), r);
function cargarDetalle(d) {
  return datosDisco(d.id).then(x => {
    Object.assign(d, { resenas: [], fuentes: [], enlaces: {}, dicen: [] }, x?.f || {}, { _detalle: !!x });
    if (d.portada_alt) d.portada_alt = imagenPermitida(expandirPortada(d.portada_alt));
    if (x) d._rel = { p: (x.p || []).map(relacionado), m: (x.m || []).map(relacionado) };
    return d;
  });
}

// Nota con palabra y reseñas positivas / mixtas / negativas, como Metacritic (escala de 10).
function palabraNota(n) { return t(n >= 8.1 ? "nota.muy_favorable" : n >= 6.1 ? "nota.favorable" : n >= 4 ? "nota.dividida" : "nota.desfavorable"); }
const ICO_BUSCAR = '<svg class="ico ico-sm" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
const ICO_GUARDAR = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';
const ICO_GUARDADO = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z" fill="currentColor"/></svg>';
const ICO_ENLACE = '<svg class="ico ico-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const ICO_ESCUCHADO = on => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2"/><path d="M8 12.5l2.7 2.7L16 10" fill="none" stroke="${on ? "var(--acento)" : "currentColor"}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICO_FAV = on => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>`;
const ICO_COPIAR = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 9h11v11H9zM5 15H4V4h11v1" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICO_COPIADO = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICO_COMPARTIR = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V4M8 7.5L12 3.5l4 4M6 11H5v9h14v-9h-1" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICO_CALENDARIO = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16v14H4zM4 10h16M8 3v4M16 3v4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const ICONO_ESTADO = { luego: on => on ? ICO_GUARDADO : ICO_GUARDAR, escuchado: ICO_ESCUCHADO, fav: ICO_FAV };
function botonEstado(d, st, id) {
  const on = !!MI_LISTA[d.id]?.e?.[st];
  return `<button id="${id}" data-estado="${st}" aria-pressed="${on}">${ICONO_ESTADO[st](on)} ${t("lista." + st)}</button>`;
}

// N9.125: la nota de cada reseña (`n`, sobre 10) la calcula solo Python (scraper/resenas.py: también «85%», «B+» y notas dobles)
function htmlCritica(d) {
  const clase = n => n == null ? "sin" : n >= 7 ? "pos" : n >= 5 ? "mix" : "neg";
  const lista = d.resenas.map(r => ({ ...r, n: r.n ?? null })).sort((a, b) => (b.n ?? -1) - (a.n ?? -1));
  if (!d._detalle) return `<p class="aviso" data-sin-detalle role="status">${t("ficha.sin_detalle")} <button class="chip chip-sm" data-reintentar-disco>${t("estado.reintentar")}</button></p>`;      // N9.484: sin red no se dice «sin reseñas»
  if (!lista.length) return "";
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
      <div class="r-cuerpo"><p class="r-cab"><cite class="medio">${esc(r.nombre)}</cite>${r.autor ? `<span class="r-autor">${esc(r.autor)}</span>` : ""}${r.fecha ? `<span class="r-fecha" title="${esc(fechaLarga(r.fecha))}">${fechaLarga(r.fecha)}${haceCuanto(r.fecha) ? ` · <span class="r-hace">${haceCuanto(r.fecha)}</span>` : ""}</span>` : ""}</p>
        ${r.frase ? `<p class="frase"${LE()}>${esc(r.frase.replace(SOLO_IMPRESA, "").trim())}${SOLO_IMPRESA.test(r.frase) ? ` <span class="solo-impresa" title="${esc(t("ficha.solo_impresa_tip"))}">${t("ficha.solo_impresa")}</span>` : ""}</p>` : ""}
        <a href="${esc(r.url || buscar(r))}" target="_blank" rel="noopener" aria-label="${esc((r.url ? t("ficha.leer_resena") : t("ficha.buscar_resena")) + " · " + r.nombre)}">${r.url ? t("ficha.leer_resena") : t("ficha.buscar_resena")} ${ICO_ENLACE}</a></div>
    </li>`).join("")}</ol>${plegar ? `<button class="mas" id="verResenas">${t("ficha.ver_todas_resenas", { n: lista.length })}</button>` : ""}`;
}

function htmlNotaGrande(d) {
  const conNota = d.resenas ? d.resenas.filter(r => r.n != null).length : d.n_notas, cuantas = d.resenas ? d.resenas.length : d.n_resenas;      // sin su fichero, las cuentas de la lista: son las mismas
  if (d.nota == null || !conNota) return cuantas ? `<p class="f-sin-nota">${t("nota.sin_numero", { n: cuantas })}</p>`
    : d._detalle && d.fecha <= HOY ? `<p class="f-sin-nota">${t("ficha.sin_resenas")}</p>` : "";      // N9.641: una línea aquí, no una parte vacía más abajo
  return `<div class="f-nota-bloque">
      <span class="nota-grande nota-caja ${claseNota(d.nota)}">${nota1(d.nota)}</span>
      <div><b class="f-palabra">${palabraNota(d.nota)}</b><span class="f-segun">${t("nota.segun", { n: conNota })}</span></div>
    </div>`;
}
// el reparto va con las críticas: arriba, junto a la nota, tapaba «Guardar» en la primera pantalla del móvil (N9.569)
function htmlReparto(d) {
  const notas = d.resenas.map(r => r.n).filter(n => n != null);
  if (d.nota == null || notas.length < 3) return "";
  const pos = notas.filter(n => n >= 7).length, mix = notas.filter(n => n >= 5 && n < 7).length, neg = notas.length - pos - mix;
  const pct = x => Math.round(100 * x / notas.length);
  return `<div class="barra-resenas" role="img" aria-label="${t("nota.barra", { pos, mix, neg })}">
      <span class="verde" style="flex:${pos}"></span><span class="amarillo" style="flex:${mix}"></span><span class="rojo" style="flex:${neg}"></span>
    </div>
    <p class="leyenda-barra"><span>${t("nota.positivas", { pct: pct(pos), n: pos })}</span><span>${t("nota.mixtas", { pct: pct(mix), n: mix })}</span><span>${t("nota.negativas", { pct: pct(neg), n: neg })}</span></p>`;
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

let LISTA_AL_ABRIR = "", FICHA_ABIERTA = null, FICHA_PRIMERA = null, FICHA_EN_HISTORIAL = false, NAV_FICHA = [];
let VOLVIENDO = false;      // se ha cerrado la ficha y el navegador aún está volviendo atrás
// Canciones con su duración (C10, como New Music Tracker), y el total.
const cuantasCanciones = cs => cs.every(c => c.s) ? t("ficha.duracion", { n: cs.length, min: Math.max(1, Math.round(cs.reduce((a, c) => a + c.s, 0) / 60)) }) : t("ficha.num_canciones", { n: cs.length });      // MusicBrainz no siempre sabe lo que dura
const duracion = s => s ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "";
// N9.32: AnyDecentMusic marca con «Print edition only» las críticas que solo salen en la edición impresa (no hay texto en la web del medio)
const SOLO_IMPRESA = /\s*Print edition only\.?\s*$/i;
// N9.100: créditos del disco (relaciones de MusicBrainz, ya en su fichero de detalle): cada persona una vez por apartado, con lo que tocó. Sin créditos, nada
const GRUPOS_CREDITO = { produccion: ["producer"], musicos: ["instrument", "vocal", "performer"], composicion: ["composer", "lyricist", "writer", "arranger", "orchestrator"],
  grabacion: ["engineer", "recording", "programming", "sound", "audio", "conductor"], mezcla: ["mix", "remixer"], masterizacion: ["mastering"], imagen: ["art direction", "photography"] };
const CREDITO_SIN_VALOR = new Set(["task", "guest", "additional", "other instruments", "solo", "vocal"]);      // MusicBrainz los usa de comodín: no dicen qué hizo
const nombreInstrumento = x => { const k = "instr." + x.replace(/ \(.*\)$/, "").replace(/[^a-z]+/g, "_"); return TEXTOS[k] ? t(k) : x.replace(/ \(.*\)$/, ""); };
function htmlCreditos(cs) {
  const filas = Object.entries(GRUPOS_CREDITO).map(([k, roles]) => {
    const gente = new Map();
    for (const c of cs || []) { if (!roles.includes(c.r) || !c.n) continue;
      const g = gente.get(c.m || c.n) || gente.set(c.m || c.n, { n: c.n, m: c.m, a: new Set() }).get(c.m || c.n);
      if (k === "musicos") { if (c.r === "vocal" && !(c.a || []).some(x => !CREDITO_SIN_VALOR.has(x))) g.a.add(t("instr.voz")); for (const x of c.a || []) if (!CREDITO_SIN_VALOR.has(x)) g.a.add(nombreInstrumento(x)); } }
    return gente.size ? `<div data-credito="${k}"><dt>${t("credito." + k)}</dt><dd>${[...gente.values()].map(g => `${g.m ? `<a href="https://musicbrainz.org/artist/${enc(g.m)}" target="_blank" rel="noopener">${esc(g.n)}</a>` : esc(g.n)}${g.a.size ? ` <small>(${esc([...g.a].join(", "))})</small>` : ""}`).join(", ")}</dd></div>` : "";
  }).join("");
  return filas ? `<h3>${t("ficha.creditos")}</h3><dl class="f-creditos" data-seccion="creditos">${filas}</dl><p class="aviso">${t("ficha.creditos_fuente")}</p>` : "";
}
function htmlCanciones(cs, d) {
  const titulo = c => `<a class="c-titulo" data-cancion="${esc(c.t)}" href="${esc(urlServicio(d, SERVICIO_ESC, c.t).url)}" target="_blank" rel="noopener"
    title="${esc(t("ficha.cancion_en", { titulo: c.t, servicio: SERVICIOS_ESC[SERVICIO_ESC] }))}">${esc(c.t)}</a>`;      // al servicio de escucha elegido
  // N9.29: la canción con más escuchas en ListenBrainz se marca como «Más escuchada» (solo si hay ≥ 4 canciones con dato)
  const conRank = cs.filter(c => c.r > 0), top = conRank.length >= 4 ? conRank.reduce((m, c) => c.r > m.r ? c : m) : null;
  return parte("f-canciones", t("ficha.canciones"), `<ol class="canciones">${cs.map(c => `<li${c === top ? ' class="c-top"' : ""}>${titulo(c)}<span class="c-dur">${duracion(c.s)}</span>${c === top ? `<span class="c-popular" title="${esc(t("ficha.popular_tip"))}">${t("ficha.popular")}</span>` : ""}</li>`).join("")}</ol>
    <p class="aviso">${cuantasCanciones(cs)}</p>`, "fCanciones");
}

// N9.672: las canciones que MusicBrainz no tiene se preguntan a Deezer solo cuando esa parte de la ficha está a punto de verse, y no se guardan (sus condiciones lo prohíben).
// Deezer solo contesta con un programa (JSONP): se ejecuta en un marco aislado, sin acceso a esta página, y de él solo se aceptan títulos y duraciones.
const CANCIONES_DZ = new Map();      // solo mientras la página está abierta
const huecoCanciones = d => d._detalle && d.deezer_id && d.pistas ? parte("f-canciones", t("ficha.canciones"),      // el sitio ya reservado: al llegar no se mueve nada
  `<ol class="canciones" aria-busy="true">${'<li><a class="c-titulo">&nbsp;</a><span class="c-dur">&nbsp;</span></li>'.repeat(Math.min(d.pistas, 100))}</ol><p class="aviso">&nbsp;</p>`, "fCanciones") : "";
function pedirCanciones(d, espera = 8000) {
  if (CANCIONES_DZ.has(d.id)) return Promise.resolve(CANCIONES_DZ.get(d.id));
  return new Promise((bien, mal) => {
    const marco = document.createElement("iframe"), fin = (f, x) => { clearTimeout(reloj); removeEventListener("message", oir); marco.remove(); f(x); };
    const oir = e => { if (e.source !== marco.contentWindow) return;
      const cs = (Array.isArray(e.data) ? e.data : []).slice(0, 300).map(c => ({ t: String(c?.t || ""), s: Number(c?.s) || null })).filter(c => c.t);
      if (!cs.length) return fin(mal); CANCIONES_DZ.set(d.id, cs); fin(bien, cs); };
    const reloj = setTimeout(() => fin(mal), espera);
    addEventListener("message", oir);
    marco.hidden = true; marco.setAttribute("sandbox", "allow-scripts"); marco.setAttribute("aria-hidden", "true");
    marco.srcdoc = `<script>const da = x => parent.postMessage((x && x.data || []).map(c => ({ t: c.title_short || c.title, s: c.duration })), "*");</` + `script><script src="https://api.deezer.com/album/${enc(d.deezer_id)}/tracks?limit=100&output=jsonp&callback=da" onerror="da()"></` + "script>";
    document.body.append(marco);
  });
}
function rellenarCanciones(d, dlg) {
  const caja = $("#fCanciones", dlg); if (!caja || !$("[aria-busy]", caja)) return;
  new IntersectionObserver((es, ob) => { if (!es.some(e => e.isIntersecting)) return; ob.disconnect();
    pedirCanciones(d).then(cs => { if (!caja.isConnected) return;
      caja.outerHTML = htmlCanciones(cs, d); $("#fCanciones .aviso", dlg).append(` · ${t("ficha.canciones_deezer")}`); },
    () => { if (!caja.isConnected) return;      // no contesta: el enlace, y el hueco solo se cierra si aún no se ve (si no, movería lo que se está leyendo)
      const ol = $("ol", caja), aviso = $(".aviso", caja); ol.before(aviso); ol.removeAttribute("aria-busy");
      if (caja.getBoundingClientRect().top > innerHeight) ol.remove(); else ol.style.visibility = "hidden";
      aviso.innerHTML = `<a class="a-enl" href="https://www.deezer.com/album/${enc(d.deezer_id)}" target="_blank" rel="noopener">${t("ficha.canciones_en_deezer")}</a>`; });
  }, { rootMargin: "300px" }).observe(caja);
}

// «Parecidos» y «Más de este artista»: necesitan el índice completo del año; la ficha sale sin esperarlo y esto se rellena al llegar (N3.2)
// N9.106-C12: por qué se parece, solo con lo que el propio registro del disco ya trae (subgéneros, sello, país); sin dato no hay motivo
function motivoParecido(d, x) {
  const subs = (x.subgeneros || []).filter(s => (d.subgeneros || []).includes(s)).map(nombreSub);
  const m = [];
  if (subs.length) m.push(t(subs.length > 1 ? "ficha.motivo_subs" : "ficha.motivo_sub", { s: subs.slice(0, 2).join(", ") }));
  if (d.sello && x.sello && norm(d.sello) === norm(x.sello)) m.push(t("ficha.motivo_sello"));
  if (d.pais && x.pais && d.pais === x.pais) m.push(t("ficha.motivo_pais"));
  return m.join(" · ");
}
function htmlRelacionados(d) {
  if (d._rel) return htmlRelacionadosDe(d._rel.p, d._rel.m, d);          // N9.102-4.5: ya vienen elegidas en el fichero del disco
  const mismos = DATOS.discos.filter(x => x.id !== d.id && norm(x.artista) === norm(d.artista)).sort((a, b) => b.fecha.localeCompare(a.fecha));
  // parecidos: comparten algún subgénero, de otro artista, ordenados por subgéneros en común y cercanía de fecha
  const campo = d.subgeneros.length ? "subgeneros" : "familias", suyos = new Set(d[campo]), tD = Date.parse(d.fecha);      // sin subgénero, los de su género grande
  const parecidos = suyos.size ? DATOS.discos
    .filter(x => x.id !== d.id && norm(x.artista) !== norm(d.artista) && x[campo].some(s => suyos.has(s)))
    .map(x => [x, x[campo].filter(s => suyos.has(s)).length, Math.abs(Date.parse(x.fecha) - tD)])
    .sort((a, b) => b[1] - a[1] || a[2] - b[2]).slice(0, 6).map(([x]) => x) : [];
  return htmlRelacionadosDe(parecidos, mismos, d);
}
function htmlRelacionadosDe(parecidos, mismos, d) {
  // N9.112: las primeras filas de «Parecidos» y «Más de este artista» van con «src» (no esperan al cargador: dentro del diálogo llegaban tarde); el resto, perezosas
  const previas = PRIORITARIAS; ALTAS = 0; let n = 0; const prio = () => { PRIORITARIAS = n++ < 4 ? 1 : 0; };
  const mini = (x, i, extra) => `<li><button class="mini" data-abrir="${esc(x.id)}"><div class="portada">${fotos[i]}</div><span class="m-titulo">${esc(x.titulo)}</span>${extra}</button></li>`;
  let fotos = parecidos.map(x => { prio(); return portadaHTML(x, false, "160px"); });
  const pa = parecidos.map((x, i) => mini(x, i, `<span class="m-artista">${esc(x.artista)}</span>${d && motivoParecido(d, x) ? `<span class="m-fecha motivo">${esc(motivoParecido(d, x))}</span>` : ""}`)).join("");
  n = 0; fotos = mismos.map(x => { prio(); return portadaHTML(x, false, "160px"); });
  const mi = mismos.map((x, i) => mini(x, i, `<span class="m-fecha">${fechaLarga(x.fecha, x.fecha_exacta)}</span>`)).join("");
  PRIORITARIAS = previas;
  return parte("f-mismo", t("ficha.mismo_artista"), mismos.length ? `<ul class="mini-tarjetas">${mi}</ul>` : "") + parte("f-parecidos", t("ficha.parecidos"), parecidos.length ? `<ul class="mini-tarjetas">${pa}</ul>` : "");
}

let FOCO_ORIGEN = false;
let FIRMA_AL_ABRIR = "";
const firmaLista = () => [urlEstado(), estado.milista && JSON.stringify(Object.entries(MI_LISTA).map(([i, x]) => [i, x.e])), Object.keys(SIGUIENDO).join(), LANG, VISTA].join("|");
let GUARDADOS_AL_ABRIR = "";
const guardadosAhora = () => Object.keys(MI_LISTA).join();
// N9.635: guardar o quitar un disco solo cambia su marca en la tarjeta; fuera de Mi música la lista no se rehace (con cientos de discos a la vista eran cientos de tarjetas por una marca)
function ponerMarcas() {
  if (GUARDADOS_AL_ABRIR === guardadosAhora()) return;
  for (const h of HUECOS.values()) h.hecho = null;      // los trozos preparados por adelantado, sin la marca nueva
  for (const c of document.querySelectorAll("#contenido .tarjeta[data-id]")) {
    const b = c.querySelector(".lista-badge"); if (!!b === !!MI_LISTA[c.dataset.id]) continue;
    if (b) b.remove(); else c.querySelector(".t-img")?.insertAdjacentHTML("beforeend", marcaLista(c.dataset.id));
  }
  if (VISTAS.actual) VISTAS.actual.ver = VISTAS.ver;      // sigue al día: «ver más» y volver no la rehacen
}
// el detalle de un disco y su portada grande, antes de abrirlo (la dirección de la grande viene en el detalle: hay que esperarlo)
// `visto`: nadie lo ha tocado aún (07b-destinos.js); espera su turno
const adelantarFicha = async (id, visto = false) => { const d = POR_ID[id], x = d ? d._detalle ? d : await cargarDetalle(d) : (await datosDisco(id))?.f, u = urlGrande(x?.portada_grande); if (!u) return; const foto = { src: u, k: "disco " + id }; if (visto) { FOTOS.grandes.push(foto); pedirGrandes(); } else prepararFoto(foto); };
// «←», Esc o tocar fuera: un nivel hacia atrás (la lista, o el disco desde el que se abrió este)
// De un disco a otra pantalla: la nueva sale ya. Solo al volver a la lista, que sigue puesta, se funde: con una pantalla nueva debajo el móvil dibujaba las dos y tardaba 80 ms más
function dejarFicha() { const d = $("#ficha"); FICHA_EN_HISTORIAL = false; d.classList.add("sin-fundir"); d.close(); }
function cerrarFicha() { const d = $("#ficha"); if (d.open) { if (FICHA_EN_HISTORIAL && location.hash.includes("disco=")) atras(); else d.close(); } }
// Cada disco abierto es un nivel. Con las flechas de anterior y siguiente se sigue en el mismo
function pasoFicha(id, nivel) {
  const url = location.pathname + location.search + "#disco=" + enc(id);
  if (FICHA_EN_HISTORIAL && !nivel) history.replaceState(estadoPaso({ ficha: true }), "", url);
  else { NAV.paso = ++NAV.ultimo; history.pushState(estadoPaso({ ficha: true }), "", url); FICHA_EN_HISTORIAL = true; }
}
// El menú de abajo, también dentro del disco (en el móvil la ficha tapa el de la página)
const menuFicha = () => `<nav class="secciones en-ficha" aria-label="${esc(t("nav.secciones"))}">${$("#secciones").innerHTML.replace(/ id="[^"]*"/g, "")}</nav>`;
// U1: al cerrar la ficha (antes un cierre dentro de abrirFicha; ahora a nivel global para que valga también para el esqueleto)
let TITULO_FICHA = "";      // N9.471 (D4): el título de la pestaña con la ficha abierta es «Disco · Artista · Cara A»; al cerrar vuelve el de la sección
function alCerrarFicha() {
  if ($("#ficha").open || (ABRIENDO && ABRIENDO === seAbre(FICHA_ABIERTA))) return;          // el aviso de cierre llega un poco después: si ya se abrió otra ficha, ese paso del historial es suyo (antes se cerraba sola)
  const fuera = urlEstado() !== LISTA_AL_ABRIR; if (TITULO_FICHA) { if (!fuera) document.title = TITULO_FICHA; TITULO_FICHA = ""; }
  if (FICHA_EN_HISTORIAL) { FICHA_EN_HISTORIAL = false; if (location.hash.includes("disco=")) { VOLVIENDO = true; history.back(); } }
  else if (location.hash) history.replaceState(estadoPaso(), "", location.pathname + location.search);
  // N9.94 (F4): si desde la ficha no cambió nada de lo que enseña la lista (ni Mi lista, ni a quién sigues, ni la dirección) no se repinta: «Atrás» deja la lista tal cual
  if (!fuera && !(FIRMA_AL_ABRIR && FIRMA_AL_ABRIR === firmaLista() && $("#contenido .tarjeta, #contenido [data-id]"))) pintar(); else if (!fuera) ponerMarcas();
  // N8.5: la lista vuelve al ÚLTIMO disco visto (el navegador devolvía el foco, y con él la pantalla, al primero que se abrió;
  // y «atrás» restaura el scroll de antes de abrir): se recoloca ya y otra vez cuando el navegador ha terminado
  const vistoId = FICHA_ABIERTA;
  let tocado = false; const quitar = new AbortController(), marca = () => { tocado = true; quitar.abort(); };
  for (const ev of ["pointerdown", "keydown", "wheel", "touchstart"]) addEventListener(ev, marca, { passive: true, capture: true, signal: quitar.signal });
  // (si se cerró para ir a otra lista o a un artista, esa pantalla empieza arriba)
  const alUltimo = () => { if (tocado || vistoId === FICHA_PRIMERA || $("#ficha").open || urlEstado() !== LISTA_AL_ABRIR) return;
    const c = [...document.querySelectorAll("#contenido [data-id]")].find(x => x.dataset.id === vistoId);
    // N9.113: solo se recoloca si el disco quedó fuera de la pantalla; si ya se ve (aunque sea en parte: lo tocaron ahí), la lista no se mueve (antes saltaba hasta 355 px al cerrar)
    if (c) { const r = c.getBoundingClientRect(), tope = document.querySelector(".cab")?.getBoundingClientRect().bottom || 0;
      if (r.bottom < Math.max(0, tope) + 40 || r.top > innerHeight - 40) c.scrollIntoView({ block: "center" }); } };
  alUltimo(); for (const ms of [60, 250]) setTimeout(alUltimo, ms);
  if (FOCO_ORIGEN) { FOCO_ORIGEN = false;          // N9.22: el foco vuelve a la tarjeta o fila que abrió la ficha (el listado se repinta al cerrar, el navegador no sabe a cuál)
    const enfocar = () => { if ($("#ficha").open) return; const c = [...document.querySelectorAll("#contenido [data-id]")].find(x => x.dataset.id === vistoId);
      if (c && (!document.activeElement || document.activeElement === document.body)) c.focus({ preventScroll: true }); };
    enfocar(); for (const ms of [0, 60, 250]) setTimeout(enfocar, ms); }
}
const ICO_VOLVER = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H5M11 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
// Mensaje 506: el foco, a la ficha y no a su primer botón: salía un recuadro en «←»
function mostrarFicha(dlg) { ABRIENDO = ""; dlg.classList.remove("sin-fundir"); dlg.tabIndex = -1; const lista = $("#contenido"); lista.style.containIntrinsicHeight = `${lista.offsetHeight}px`; dlg.showModal(); dlg.focus({ preventScroll: true }); }
// Mensaje 711: al tocar un disco su ficha sale en el acto, con todo lo que la lista ya sabe de él (portada, título, artista, nota, sello y botones, en su sitio definitivo). Lo que falta es su
// fichero (2 KB): mientras llega, el cuerpo lleva unas rayas. Nunca se espera a nada antes de abrir: hasta el 27-dic se esperaba hasta 0,25 s y parecía que el toque no había hecho nada
const rayas = () => [[40, 18], [90], [75], [85], [60]].map(([w, h = 14]) => `<div style="height:${h}px;width:${w}%;border-radius:7px;background:var(--linea);opacity:.25;margin:14px 0"></div>`).join("");
function abrirSinDatos(dlg, id) {      // un enlace a un disco que aún no se conoce: no se sabe ni el título
  dlg.innerHTML = `<div class="f-barra"><button class="f-cerrar volver" aria-label="${t("nav.atras")}">${ICO_VOLVER}</button><span class="f-barra-titulo"></span></div>
    <div class="f-cab con-ambiente"><div class="f-portada sin"><div class="vacia" aria-hidden="true"></div></div><div class="f-id"></div></div><div class="f-cuerpo" aria-busy="true">${rayas()}</div>${menuFicha()}`;
  dlg.dataset.id = id; dlg.dataset.esqueleto = "1";
  $(".f-cerrar", dlg).onclick = () => cerrarFicha();
  dlg.onclose = alCerrarFicha; dlg.onclick = e => { if (e.target === dlg) cerrarFicha(); };
  mostrarFicha(dlg); dlg.scrollTop = 0;
  pasoFicha(id);
}
// Los discos por los que pasan las flechas, para guardarlos con el sitio (cien a cada lado: hasta cien pasos se guardan al recargar)
function vecinosFicha() { const i = NAV_FICHA.indexOf(FICHA_ABIERTA); return i < 0 ? undefined : NAV_FICHA.slice(Math.max(0, i - 100), i + 101); }
// `nivel`: se abre desde otro disco y «atrás» vuelve a él; `sitio`: al recargar o volver, por dónde se iba leyendo y los discos de las flechas
// Un disco que se está abriendo (hasta que se ve) cuenta como abierto: al volver atrás, la dirección lo pedía otra vez y el cierre del anterior, que avisa tarde, lo daba por cerrado
let ABRIENDO = "";
const seAbre = id => `${NAV.idas}|${id}`;
async function abrirFicha(id, opciones) {
  const esta = seAbre(id);
  if (!$("#ficha").open && ABRIENDO === esta) return;
  ABRIENDO = esta;
  try { await ponerFicha(id, opciones); } finally { if (ABRIENDO === esta) ABRIENDO = ""; }
}
async function ponerFicha(id, { nivel = false, sitio = null } = {}) {
  const dlg = $("#ficha"), alto = sitio?.ficha || 0; nivel &&= dlg.open && FICHA_EN_HISTORIAL;
  if (nivel) { apuntarSitio(); pasoFicha(id, true); }
  ENTRA = !dlg.open && !sitio && seMueve() ? { de: EN_MOVIL.matches && fotoEnPantalla(id)?.getBoundingClientRect() } : null;
  if (!dlg.open) {
    FOCO_ORIGEN = !!document.activeElement?.closest?.("[data-id]");          // N9.22: si la ficha se abrió desde una tarjeta o fila, al cerrarla el foco vuelve a ella
    FICHA_PRIMERA = id; apuntarSitio(); NAV.bajo = NAV.sitios[NAV.paso];
    LISTA_AL_ABRIR = urlEstado(); FIRMA_AL_ABRIR = firmaLista(); GUARDADOS_AL_ABRIR = guardadosAhora();            // U8: al abrir desde un listado, se puede pasar al disco anterior o siguiente de lo que se ve, sin cerrar la ficha
    NAV_FICHA = idsLista();
  }
  // Mensaje 559: al recargar, la lista de debajo (un artista, una búsqueda) aún no está pintada y las flechas se perdían: valen las que había
  const antes = sitio?.lista; if (antes?.includes(id) && !(NAV_FICHA.includes(id) && NAV_FICHA.length >= antes.length)) NAV_FICHA = antes;
  let d = POR_ID[id];
  FICHA_ABIERTA = id;
  if (!dlg.open) dejarPaso(urlGrande(d?.portada_grande), d && urlNitida(d, urlGrande(d.portada_grande)));
  dlg.setAttribute("aria-busy", "true");          // N9.526: hasta que está entera (cabecera y cuerpo); las pruebas esperan a que se quite, igual que un lector de pantalla
  if (!d) {          // N9.102-4.5: un enlace a un disco se abre con su fichero (2 KB), sin bajar los años enteros; solo si la publicación no lo tiene se baja lo de siempre
    if (!dlg.open) abrirSinDatos(dlg, id);
    const x = await datosDisco(id); if (x?.r) mezclarDiscos([x.r]); else await cargarCompleto();
    if (FICHA_ABIERTA !== id) return;
    d = POR_ID[id];
    if (!d) { if (dlg.dataset.esqueleto && dlg.open) dlg.close(); toast(t("ficha.no_abre")); return; }      // N9.484: antes no pasaba nada
  }
  const datos = d._detalle ? null : cargarDetalle(d);          // N3.2: la ficha sale con su detalle; el índice del año (0,5 MB) solo completa «Parecidos» y «Más del artista»
  if (!d._detalle && datos) {
    pintarFicha(d, dlg, { id, nivel, alto: 0, entera: false });
    await datos; if (FICHA_ABIERTA !== id || !dlg.open) return;      // se ha abierto otro o se ha cerrado
  }
  pintarFicha(d, dlg, { id, nivel, alto, entera: true });
}
// Al abrirse desde una lista, la portada va de su sitio al de la ficha y el texto aparece; la ficha ya está puesta
let ENTRA = null;
function entrar(dlg) {
  if (!ENTRA) return; const { de } = ENTRA, modo = { duration: 200, easing: "cubic-bezier(.2, 0, 0, 1)" }; ENTRA = null;
  $(".f-id", dlg).animate([{ opacity: 0 }, { opacity: 1 }], modo);
  const f = $(".f-portada:not(.sin)", dlg), b = f && de && f.getBoundingClientRect(); if (!b?.width) return;
  const vuela = f.animate([{ transformOrigin: "0 0", transform: `translate(${de.left - b.left}px, ${de.top - b.top}px) scale(${de.width / b.width})` }, { transformOrigin: "0 0", transform: "none" }], modo);
  dlg.classList.add("entrando"); vuela.onfinish = vuela.oncancel = () => dlg.classList.remove("entrando");
}
// Al llegar los datos del disco se pone lo que falta y lo demás se queda. Escribirla entera otra vez quitaba de debajo del dedo el botón que se estaba tocando, y en el iPhone ese toque se perdía (2-ene)
function completarFicha(viejo, nuevo) {
  let aqui = viejo.firstElementChild;
  for (const x of [...nuevo.children]) {
    let igual = aqui; while (igual && !igual.isEqualNode(x) && !(x.matches(".f-cab, .f-id") && igual.className === x.className)) igual = igual.nextElementSibling;
    if (!igual) { viejo.insertBefore(x, aqui); continue; }
    while (aqui !== igual) { const fuera = aqui; aqui = aqui.nextElementSibling; fuera.remove(); }
    if (!igual.isEqualNode(x)) { for (const a of x.attributes) igual.setAttribute(a.name, a.value); completarFicha(igual, x); }
    aqui = igual.nextElementSibling;
  }
  while (aqui) { const fuera = aqui; aqui = aqui.nextElementSibling; fuera.remove(); }
}
// la foto de ese disco que la lista ya tiene puesta
const fotoCargada = d => { const i = document.querySelector(`#contenido [data-id="${CSS.escape(d.id)}"] .portada img`); return i?.complete && i.naturalWidth && i.currentSrc || ""; };
function pintarFicha(d, dlg, { id, nivel, alto, entera }) {
  const deEsqueleto = dlg.open && dlg.dataset.esqueleto === "1";
  if (entera) delete dlg.dataset.esqueleto; else dlg.dataset.esqueleto = "1";
  const subs = d.subgeneros.map(s => `<button class="chip" data-filtro-sub="${esc(s)}" title="${esc(t("ficha.ver_sub", { nombre: nombreSub(s) }))}">${esc(nombreSub(s))}</button>`).join(" ");
  const descs = d.subgeneros.filter(s => tx(SUB[s], "descripcion")).map(s => `<p class="sub-desc"><b>${esc(nombreSub(s))}:</b> ${esc(tx(SUB[s], "descripcion"))}</p>`).join("");
  const htmlDescs = descs && d.subgeneros.length < 2 ? descs : descs && `<details class="sub-descs"><summary>${t("ficha.que_significan")}</summary>${descs}</details>`;
  const fuentes = !entera ? "" : d.fuentes.map(f => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.nombre)}</a>
      <span class="aviso">${f.fecha ? fechaLarga(f.fecha) : ""}${f.coincide === false ? " · " + t("ficha.fecha_distinta") : ""}</span></li>`).join("");
  const q = enc(`${d.artista} ${d.titulo}`);
  const otras = `<a class="busqueda" href="https://www.albumoftheyear.org/search/albums/?q=${q}" target="_blank" rel="noopener">${monoServicio("Album of the Year")}Album of the Year</a>
    <a class="busqueda" href="https://www.metacritic.com/search/${enc(d.titulo)}/" target="_blank" rel="noopener">${monoServicio("Metacritic")}Metacritic</a>
    <a class="busqueda" href="https://rateyourmusic.com/search?searchterm=${q}&searchtype=l" target="_blank" rel="noopener">${monoServicio("Rate Your Music")}Rate Your Music</a>`;
  const proximo = d.fecha > HOY;
  const tipo = !d.tipo || d.tipo === "álbum" ? t("ficha.album") : TEXTOS["ficha.tipo." + d.tipo] ? t("ficha.tipo." + d.tipo) : esc(d.tipo);
  // N9.25: datos etiqueta → valor (como AllMusic, RYM y New Music Tracker)
  const fila = (k, v) => v ? `<div><dt>${t("ficha.dato." + k)}</dt><dd>${v}</dd></div>` : "";
  const principales = `<dl class="f-datos">${fila("tipo", tipo)}${fila("fecha", fechaLarga(d.fecha, d.fecha_exacta) + (proximo ? ` · ${t("ficha.proximamente")}` : ""))}
    ${fila("sello", d.sello ? `<button class="enlace-filtro" id="fichaSello" title="${t("ficha.ver_sello")}">${esc(d.sello)}</button>` : "")}</dl>`;
  const puesto = puestoAnio(d);
  const mas = `<dl class="f-datos">${fila("duracion", d.canciones?.length ? cuantasCanciones(d.canciones) : "")}
    ${fila("pais", d.pais ? esc(nombrePais(d.pais)) : "")}
    ${fila("popular", d.interes ? puntosInteres(d) + d.interes + "/5" : "")}
    ${fila("oyentes", d.oyentes ? `<span class="oyentes" title="${t("ficha.oyentes_fuente")}">${t("ficha.oyentes_dd", { n: FMT.num.format(d.oyentes) })}</span>` : "")}
    ${puesto ? `<div class="f-puesto"><dt>${t("ficha.dato.puesto")}</dt><dd><button class="enlace-filtro" data-puesto-anio="${d.fecha.slice(0, 4)}">${t("ficha.puesto_dd", { n: puesto, anio: d.fecha.slice(0, 4) })}</button></dd></div>` : ""}</dl>`;
  // U8: al abrir desde un listado, se puede pasar al disco anterior o siguiente de lo que se ve, sin cerrar la ficha
  const pos = NAV_FICHA.indexOf(d.id);
  // W9 (X4): el disco es una página: barra superior con «←», el título y anterior / siguiente
  const htmlCab = `<div class="f-barra">
      <button class="f-cerrar volver" aria-label="${t("nav.atras")}">${ICO_VOLVER}</button>
      <span class="f-barra-titulo">${esc(d.titulo)}</span>
      ${pos >= 0 ? `<div class="f-nav"><button id="fAnterior" aria-label="${t("ficha.anterior")}" title="${t("ficha.anterior")}"${pos > 0 ? "" : " disabled"}>‹</button><button id="fSiguiente" aria-label="${t("ficha.siguiente")}" title="${t("ficha.siguiente")}"${pos < NAV_FICHA.length - 1 ? "" : " disabled"}>›</button></div>` : ""}
    </div>
    <div class="f-cab con-ambiente"${tonoDe(d, true, fotoCargada(d))}>
      <div class="f-portada${d.portada ? "" : " sin"}">${portadaHTML(d, true)}</div>
      <div class="f-id">
        <nav class="migas" aria-label="${t("ficha.migas")}"><button class="enlace-filtro" data-migas-artista>${esc(d.artista)}</button><span aria-hidden="true">/</span><span>${esc(d.titulo)}</span></nav>
        <div class="f-tit"><h1 id="fichaTitulo" class="f-titulo"${LE()}>${esc(d.titulo)}</h1><button id="fCopiar" class="f-copiar" aria-label="${t("ficha.copiar")}" title="${t("ficha.copiar")}">${ICO_COPIAR}</button></div>
        <p class="de-artista">${t("ficha.de")} <button class="enlace-filtro" id="fichaArtista" title="${t("ficha.ver_artista")}">${esc(d.artista)}</button> ${botonSeguir(d.artista, "fSeguir")}</p>
        ${htmlNotaGrande(d)}
        <div id="fPrincipal">${htmlPrincipal(d)}</div>
        <div class="f-acciones">
          ${botonEstado(d, "luego", "fGuardar")}${proximo && !MI_LISTA[d.id]?.e?.escuchado ? "" : botonEstado(d, "escuchado", "fEscuchado")}${botonEstado(d, "fav", "fFavorito")}
          <button id="fCompartir">${ICO_COMPARTIR} ${t("ficha.compartir")}</button>
          ${proximo && d.fecha_exacta !== false ? `<button id="fCal" aria-label="${esc(t("ficha.calendario"))}">${ICO_CALENDARIO} ${t("ficha.calendario_corto")}</button>` : ""}
        </div>
        ${principales}
        ${insigniasFicha(d)}
        ${citaFicha(d)}
      </div>
    </div>
    <nav class="saltos" aria-label="${esc(t("salto.ir"))}"></nav>`;
  // N9.641 (mensaje 547): las partes del disco, con el mismo aspecto y el mismo orden que las del artista. La que no tiene nada que enseñar no sale
  const escuchar = entera ? enlacesEscucha(d) : "", comprar = entera ? enlacesEscucha(d, "comprar") : "", generos = subs || esc([estiloDe(d), t("ficha.sin_subgenero")].filter(Boolean).join(" · "));
  const plegables = d.listas?.length > 6;
  const htmlCuerpo = () => parte("f-sobre", t(d.dicen?.length ? "ficha.resumen" : "ficha.generos"), `${d.dicen?.length ? `<ul class="dicen">${d.dicen.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
      <div class="chips">${subs || `<span class="aviso">${generos}</span>`}</div>${htmlDescs}`)
    + parte("f-critica", t("ficha.critica"), !d._detalle || d.resenas.length ? htmlReparto(d) + htmlCritica(d) : "", "fCritica")
    + parte("f-listas", t("ficha.listas"), d.listas?.length ? `<ul class="f-lista listas-anio">${d.listas.map((l, i) => `<li${i >= 5 && plegables ? " data-plegada-lista hidden" : ""}><button class="enlace-filtro" data-ir-lista="${esc(claveLista(l))}" data-anio="${esc(d.listas_anio?.[i] || d.fecha.slice(0, 4))}"${LE()}>${esc(l)}</button></li>`).join("")}</ul>${plegables ? `<button class="mas" id="verListas">${t("ficha.ver_todas_listas", { n: d.listas.length })}</button>` : ""}` : "", "fListas")
    + (d.canciones?.length ? htmlCanciones(d.canciones, d) : huecoCanciones(d))
    + parte("f-oir", t("ficha.escuchar"), !escuchar && !comprar && !d.deezer_id ? "" : `${proximo ? "" : `<div class="mi-servicio"><label>${t("ficha.mi_servicio")} <select id="fServicio">${Object.entries(SERVICIOS_ESC).map(([k, n]) => `<option value="${k}"${k === SERVICIO_ESC ? " selected" : ""}>${esc(n)}</option>`).join("")}</select></label></div>`}
      ${d.deezer_id ? `<div class="reproductor"><button class="b-escuchar" id="fEscuchar">${t("ficha.escuchar_aqui")}</button></div>` : ""}
      ${escuchar ? `<div class="enlaces">${escuchar}</div>` : ""}${escuchar.includes('class="busqueda"') ? `<p class="aviso nota-busqueda">${t("ficha.nota_busqueda")}</p>` : ""}${comprar ? `<h3>${t("ficha.comprar")}</h3><div class="enlaces">${comprar}</div>` : ""}`, "fOir")
    + `<div id="fRelacionados">${htmlRelacionados(d)}</div>`
    + parte("f-datos", t("artista.en_datos"), (/<dt>/.test(mas) ? mas : "") + htmlCreditos(d.creditos) + (d.etiquetas?.length ? `<h3>${t("ficha.etiquetas")}</h3><p class="etiquetas lista-comas">${d.etiquetas.map(e => { const sb = ALIAS_SUB[claveEtiqueta(e)];
        return sb ? `<button class="etiqueta-enlace" data-filtro-sub="${esc(sb)}" title="${esc(t("ficha.ver_sub", { nombre: nombreSub(sb) }))}">${esc(e)}</button>` : `<span>${esc(e)}</span>`; }).join("")}</p>` : ""))
    + parte("f-fuentes", t("ficha.fuentes"), `<ul class="f-lista">${fuentes}</ul>
      ${d.confianza ? `<p class="aviso confianza" data-confianza="${esc(d.confianza)}">${t("ficha.confianza." + d.confianza, { n: d.confianza_n })}</p>` : ""}${d.idioma ? "" : `<p class="aviso">${t("ficha.idioma_sin_verificar")}</p>`}
      ${proximo && !d.resenas.length ? "" : `<h3>${t("ficha.ver_nota_en")}</h3><div class="enlaces">${otras}</div>`}
      <p class="a-enlaces">${d.enlaces?.musicbrainz ? `<a class="a-enl" href="${esc(d.enlaces.musicbrainz)}" target="_blank" rel="noopener">${t("ficha.musicbrainz")}</a>` : ""}${/^https:\/\/[a-z-]+\.wikipedia\.org\//.test(d.enlaces?.wikipedia || "") ? `<a class="a-enl" data-enlace="wikipedia" href="${esc(d.enlaces.wikipedia)}" target="_blank" rel="noopener">${t("ficha.wikipedia")}</a>` : ""}<a class="a-enl avisar-error" href="${esc(urlAvisoError(d))}" target="_blank" rel="noopener">${t("ficha.avisar_error")}</a></p>`);
  const html = htmlCab + `<div class="f-cuerpo"${entera ? "" : ' aria-busy="true"'}>${entera ? htmlCuerpo() : rayas()}</div>${menuFicha()}`;
  const vista = deEsqueleto && dlg.dataset.id === d.id && $(".f-portada img", dlg);
  if (vista) {
    const hoja = document.createElement("template"), caja = vista.closest(".f-portada"); hoja.innerHTML = html; const nueva = $(".f-portada", hoja.content), grande = nueva.querySelector("img.grande");
    nueva.replaceWith(caja.cloneNode(true));       // N9.500: la portada se queda tal cual (antes se tiraba y se pintaba otra: parpadeo)
    completarFicha(dlg, hoja.content);
    // (si aún no sabía la dirección de la grande, se añade encima y entra con su fundido)
    if (grande && !caja.querySelector("img.grande")) { vista.classList.add("base"); caja.append(grande); if (vista.complete) trasLaBase(vista); else for (const ev of ["load", "error"]) vista.addEventListener(ev, () => trasLaBase(vista), { once: true }); }
  } else { dlg.innerHTML = html; ponerLaBajada($(".f-portada img.base", dlg), true); }
  if (!TITULO_FICHA) TITULO_FICHA = document.title; document.title = `${d.titulo} · ${d.artista} · ${t("marca")}`;
  dlg.dataset.id = d.id;              // qué disco muestra la ficha (lo usan las pruebas al saltar de una a otra)
  $(".f-cerrar", dlg).onclick = () => cerrarFicha();
  const alPulsarEstado = e => {
    const b = e.currentTarget, id = b.id;
    alternarEstado(d, b.dataset.estado); b.outerHTML = botonEstado(d, b.dataset.estado, id);
    $("#" + id, dlg).onclick = alPulsarEstado; contarFiltros();
  };
  dlg.querySelectorAll("[data-estado]").forEach(b => { b.onclick = alPulsarEstado; });
  $("#fCopiar", dlg).onclick = async e => {
    const b = e.currentTarget;
    if (await copiar(`${d.artista} – ${d.titulo}`, "ficha.copiado", "ficha.copia_a_mano")) { b.innerHTML = ICO_COPIADO; clearTimeout(b.t); b.t = setTimeout(() => { b.innerHTML = ICO_COPIAR; }, 2200); }
  };
  $("#fCompartir", dlg).onclick = () => compartir(`${d.artista} – ${d.titulo}`, `${d.artista} – ${d.titulo}`,
    new URL(`d/${enc(d.id)}.html`, location.origin + location.pathname).href);
  dlg.querySelectorAll("[data-reintentar-disco]").forEach(b => { b.onclick = () => abrirFicha(d.id); });
  if ($("#fCal", dlg)) $("#fCal", dlg).onclick = () => icsDisco(d);
  ponerSaltos(dlg, [["#fCritica", t("salto.critica")], ["#fListas", t("salto.listas")], ["#fCanciones", t("ficha.canciones")], ["#fOir", t("ficha.escuchar")], ["[data-seccion=f-mismo]", t("salto.mismo")], ["[data-seccion=f-parecidos]", t("salto.parecidos")], ["[data-seccion=f-datos]", t("artista.en_datos")]]);
  // artista y sello: cierran la ficha y filtran todos sus discos (sin límite de fechas)
  const filtrarPor = (campo, valor) => {
    if (campo === "artista") { if (estado.artista && claveArtista(estado.artista) === claveArtista(valor)) cerrarFicha(); else irArtista(valor); return; }      // si ya se está en su página, basta con cerrar
    nuevoPaso();      // N9.605: el disco conserva su paso: «atrás» vuelve a él y no directamente a la lista
    Object.assign(estado, IR[campo](valor));
    $("#q").value = estado.q;
    dejarFicha(); mostrar();
    toast(t(campo === "q" ? "ficha.discos_de" : campo === "sub" ? "ficha.discos_sub" : "ficha.discos_sello",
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
  dlg.querySelectorAll("[data-puesto-anio]").forEach(b => { b.onclick = () => irSeccion("mejor", { anio: b.dataset.puestoAnio }); });
  if (d.sello) $("#fichaSello", dlg).onclick = () => filtrarPor("sello", d.sello);
  dlg.querySelectorAll("[data-abrir]").forEach(b => { b.onclick = () => abrirFicha(b.dataset.abrir, { nivel: true }); });
  const verListas = $("#verListas", dlg);
  if (verListas) verListas.onclick = () => { dlg.querySelectorAll("[data-plegada-lista]").forEach(li => { li.hidden = false; li.removeAttribute("data-plegada-lista"); }); verListas.remove(); };
  // U5: «Ver las N reseñas»
  const verResenas = $("#verResenas", dlg);
  if (verResenas) verResenas.onclick = () => { dlg.querySelectorAll("[data-plegada]").forEach(li => { li.hidden = false; li.removeAttribute("data-plegada"); }); verResenas.remove(); };
  // N9.75: «Parecidos» y «Más del artista» salen al momento con lo que ya hay cargado; el año entero (722 KB) solo se baja cuando esa zona está a punto de verse
  const pintarRelacionados = () => { const caja = $("#fRelacionados", dlg); if (!caja || FICHA_ABIERTA !== d.id) return;
    const parteEn = caja.contains(document.activeElement) && document.activeElement.dataset.seccion;
    caja.innerHTML = htmlRelacionados(d); if (parteEn) { const x = $(`[data-seccion=${parteEn}]`, caja); if (x) { x.tabIndex = -1; x.focus({ preventScroll: true }); } } caja.querySelectorAll("[data-abrir]").forEach(b => { b.onclick = () => abrirFicha(b.dataset.abrir, { nivel: true }); }); };
  if (entera) rellenarCanciones(d, dlg);
  const cajaRel = $("#fRelacionados", dlg);
  if (cajaRel && !d._rel && !COMPLETO && conexionRapida()) new IntersectionObserver((es, ob) => { if (!es.some(e => e.isIntersecting)) return; ob.disconnect(); cargarRecientes().then(pintarRelacionados).catch(() => {}); }, { rootMargin: "400px" }).observe(cajaRel);
  // N4.15: tocar la portada la amplía a pantalla completa (se cierra con la X, tocando o con Esc)
  const caja = $(".f-portada:not(.sin)", dlg);
  if (caja) { caja.classList.add("amplificable"); caja.tabIndex = 0; caja.setAttribute("role", "button"); caja.setAttribute("aria-label", t("ficha.ampliar"));
    const abrir = () => ampliarPortada(dlg, d); caja.onclick = abrir; caja.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); abrir(); } }; }
  const selServicio = $("#fServicio", dlg); if (selServicio) selServicio.onchange = () => elegirServicio(d, selServicio.value);
  // U7: el reproductor de Deezer se carga solo al pulsar (antes, con cada ficha)
  const oirAqui = $("#fEscuchar", dlg);
  if (oirAqui) oirAqui.onclick = () => {
    oirAqui.outerHTML = `<iframe title="${t("ficha.reproductor")}" src="https://widget.deezer.com/widget/auto/album/${enc(d.deezer_id)}?tracklist=true" allow="encrypted-media; clipboard-write"></iframe>`;
    $(".reproductor iframe", dlg)?.focus();
  };
  // U8: anterior / siguiente (botones y flechas del teclado)
  // (el foco se queda en el botón pulsado aunque la ficha se vuelva a pintar; las flechas, en eventosSeguir())
  const ir = (paso, boton) => { const otro = NAV_FICHA[pos + paso];
    if (otro) abrirFicha(otro).then(() => { const b = $(boton, dlg); (b && !b.disabled ? b : $(".f-nav button:not(:disabled)", dlg))?.focus(); }); };
  // N3.8: los vecinos (anterior y siguiente) se preparan ya: su detalle y su portada grande, para que pasar de uno a otro sea inmediato
  if (pos >= 0) setTimeout(() => { for (const i of [pos + 1, pos - 1, pos + 2]) if (NAV_FICHA[i]) adelantarFicha(NAV_FICHA[i]); }, 250);
  if (pos >= 0) { $("#fAnterior", dlg).onclick = () => ir(-1, "#fAnterior"); $("#fSiguiente", dlg).onclick = () => ir(1, "#fSiguiente"); }
  // U1: la ficha deja un paso en el historial: "atrás" (el botón del móvil) la cierra sin salir de la web
  dlg.onclose = alCerrarFicha;
  dlg.onclick = e => { if (e.target === dlg) cerrarFicha(); };
  if (!dlg.open) mostrarFicha(dlg);
  if (!deEsqueleto || alto) dlg.scrollTop = alto; dlg.querySelectorAll(".f-cuerpo").forEach(x => { x.scrollTop = 0; });   // N8.5: cada disco empieza arriba (antes heredaba el scroll del anterior)
  if (!nivel) pasoFicha(id);
  entrar(dlg); if (entera) { dlg.removeAttribute("aria-busy"); adelantarArtista(d.artista); }
  // al volver, por donde se iba leyendo; «Parecidos» llega después y hasta entonces puede no haber bastante página
  if (alto) { const fin = new AbortController(), crece = new ResizeObserver(() => { if (!dlg.open || FICHA_ABIERTA !== id) return fin.abort(); if (dlg.scrollTop < alto) dlg.scrollTop = alto; });
    fin.signal.addEventListener("abort", () => crece.disconnect()); for (const ev of ["wheel", "touchmove", "keydown", "close"]) dlg.addEventListener(ev, () => fin.abort(), { passive: true, signal: fin.signal });
    for (const x of dlg.children) crece.observe(x); }
}

function ampliarPortada(dlg, d) {
  $(".ampliada", dlg)?.remove();
  const img = [...dlg.querySelectorAll(".f-portada img.grande")].at(-1) || $(".f-portada img:not(.base)", dlg) || $(".f-portada img", dlg);
  const url = (img?.currentSrc || img?.src || d.portada_grande || d.portada || "").replace("/600x600-", "/1000x1000-");
  if (!url) return;
  const v = document.createElement("div");
  v.className = "ampliada"; v.setAttribute("role", "dialog"); v.setAttribute("aria-modal", "true"); v.setAttribute("aria-label", t("ficha.ampliar"));
  v.innerHTML = `<button class="amp-x" aria-label="${t("ficha.cerrar_portada")}">×</button><img src="${esc(url)}" alt="${esc(d.artista + " – " + d.titulo)}">`;
  // Si la versión grande (externa) no llega, se enseña la portada que ya está en la ficha en vez de un hueco con el texto alternativo
  const ya = $(".f-portada img", dlg), respaldo = ya?.currentSrc || ya?.src || d.portada || "";
  const grande = $("img", v); if (grande && respaldo && respaldo !== url) grande.onerror = () => { grande.onerror = null; grande.src = respaldo; };
  const cerrar = () => { dejarCapa(); v.remove(); document.removeEventListener("keydown", tecla, true); $(".f-portada", dlg)?.focus({ preventScroll: true }); };
  const tecla = e => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); cerrar(); } };
  document.addEventListener("keydown", tecla, true);
  v.onclick = cerrar; abrirCapa(cerrar);
  dlg.appendChild(v); $(".amp-x", v).focus();
  const nitida = () => masNitida(grande, d, n => { n.alt = grande.alt; grande.replaceWith(n); });
  if (grande.complete) nitida(); else grande.addEventListener("load", nitida, { once: true });
}
