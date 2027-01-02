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
  const k = d.enlaces?.[SERVICIO_ESC] || d.fecha <= HOY ? SERVICIO_ESC : Object.keys(SERVICIOS_ESC).find(x => d.enlaces?.[x]); if (!k) return d._detalle ? "" : '<a class="b-escuchar principal" id="fPrincipalEnlace" aria-hidden="true" style="visibility:hidden">&nbsp;</a>';      // su sitio, hasta saber si ya está
  const { url, directo } = urlServicio(d, k);      // (la lupa, cuando se sabe: al llegar su fichero)
  return `<a class="b-escuchar principal" id="fPrincipalEnlace" href="${esc(url)}" target="_blank" rel="noopener">${esc(t("ficha.escuchar_en", { servicio: SERVICIOS_ESC[k] }))}${directo || !d._detalle ? "" : " " + ICO_BUSCAR}</a>`;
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
    : d.fecha <= HOY ? `<p class="f-sin-nota">${t("ficha.sin_resenas")}</p>` : "";      // N9.641: una línea aquí, no una parte vacía más abajo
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

// ------------------------------------------------------------ la ficha: una capa encima de la lista (N9.707)
// Está siempre en la página, colocada y sin verse (#ficha, en index.html): abrir un disco es cambiar sus textos y su foto y enseñarla. Con la ventana del navegador (showModal) casi todo lo que tardaba en
// abrir se iba en apartar la lista de debajo, más cuanto más larga; aquí se aparta después de pintar. Lo que aquella hacía sola (el tabulador, Escape, el foco, el lector) está en apartarLista y prepararFicha
const FICHA = $("#ficha");
let FICHA_ABIERTA = null, NAV_FICHA = [], TURNO_FICHA = 0;      // el disco que se ve, los de ‹ › y qué vez se ha abierto: lo que llega tarde de otra vez no pinta
let AL_ABRIR = {};      // cómo estaba la lista: su dirección, lo guardado, el primer disco y si el foco venía de una tarjeta
const firmaLista = () => [urlEstado(), estado.milista && JSON.stringify(Object.entries(MI_LISTA).map(([i, x]) => [i, x.e])), Object.keys(SIGUIENDO).join(), LANG, VISTA].join("|");
const guardadosAhora = () => Object.keys(MI_LISTA).join();
// N9.635: guardar o quitar un disco solo cambia su marca en la tarjeta; fuera de Mi música la lista no se rehace (con cientos de discos a la vista eran cientos de tarjetas por una marca)
function ponerMarcas() {
  if (AL_ABRIR.guardados === guardadosAhora()) return;
  for (const h of HUECOS.values()) h.hecho = null;      // los trozos preparados por adelantado, sin la marca nueva
  for (const c of document.querySelectorAll("#contenido .tarjeta[data-id]")) {
    const b = c.querySelector(".lista-badge"); if (!!b === !!MI_LISTA[c.dataset.id]) continue;
    if (b) b.remove(); else c.querySelector(".t-img")?.insertAdjacentHTML("beforeend", marcaLista(c.dataset.id));
  }
  if (VISTAS.actual) VISTAS.actual.ver = VISTAS.ver;      // sigue al día: «ver más» y volver no la rehacen
}
const trasPintar = () => document.hidden ? Promise.resolve() : new Promise(listo => requestAnimationFrame(() => { const c = new MessageChannel(); c.port1.onmessage = listo; c.port2.postMessage(0); }));
// Lo de debajo, fuera del teclado y del lector mientras la ficha está abierta. Los avisos siguen
function apartarLista() { for (const x of document.body.children) if (x !== FICHA && !x.matches("script, dialog, #fichaFondo, #toast, #vivo")) x.inert = FICHA.open; }

// ---- abrir y cerrar
// Cada disco abierto es un nivel del historial: «atrás» (el botón, el gesto del móvil, «←», Escape y tocar fuera) es siempre lo mismo y lo atiende `popstate` (08-arranque.js). Con ‹ › se sigue en el mismo
function pasoFicha(id, nivel) {
  const url = location.pathname + location.search + "#disco=" + enc(id);
  if (history.state?.ficha && !nivel) history.replaceState(estadoPaso({ ficha: true }), "", url); else { NAV.paso = ++NAV.ultimo; history.pushState(estadoPaso({ ficha: true }), "", url); }
}
function cerrarFicha() { if (FICHA.open) atras(); }
function quitarFicha() { TURNO_FICHA++; FICHA.removeAttribute("open"); }
function dejarFicha() { quitarFicha(); FICHA.classList.add("sin-fundir"); apartarLista(); }      // a otra pantalla, que sale ya: sin fundido y sin esperar
// La lista sigue puesta debajo: solo cambian las marcas, y se coloca en el último disco visto si quedó fuera de la pantalla (N8.5, N9.113). `igual`: es la misma pantalla que al abrir
function volverALaLista(igual) {
  const id = FICHA_ABIERTA, suya = () => [...document.querySelectorAll("#contenido [data-id]")].find(x => x.dataset.id === id);
  if (igual) {
    if (AL_ABRIR.firma === firmaLista() && $("#contenido [data-id]")) ponerMarcas(); else pintar();      // N9.94 (F4)
    if (id !== AL_ABRIR.primera) { escribirDisco(id); const r = suya()?.getBoundingClientRect(), tope = $(".cab").getBoundingClientRect().bottom; if (r && (r.bottom < Math.max(0, tope) + 40 || r.top > innerHeight - 40)) suya().scrollIntoView({ block: "center" }); }
    const foto = seMueve() && EN_MOVIL.matches && fotoEnPantalla(id); if (foto) viajar(foto.getBoundingClientRect(), true);
  }
  trasPintar().then(() => { if (FICHA.open) return; apartarLista(); if (igual && AL_ABRIR.foco) suya()?.focus({ preventScroll: true }); });      // N9.22
}
// La portada va de su sitio en la lista al de la ficha, y vuelve. Se mueve solo el dibujo: lo que se toca mientras tanto es ya lo que hay debajo, en su sitio definitivo
let VIAJE = null;
function viajar(lista, vuelve) {
  const foto = $(".f-foto", FICHA), b = foto.parentNode.getBoundingClientRect(); VIAJE?.cancel(); if (!foto.querySelector("img") || b.bottom < 60) return;
  const alli = { transformOrigin: "0 0", transform: `translate(${lista.left - b.left}px, ${lista.top - b.top}px) scale(${lista.width / b.width}, ${lista.height / b.height})` }, aqui = { transformOrigin: "0 0", transform: "none" };
  FICHA.classList.add("entrando"); const v = VIAJE = foto.animate(vuelve ? [aqui, alli] : [alli, aqui], { duration: 200, easing: "cubic-bezier(.2, 0, 0, 1)" });
  v.onfinish = v.oncancel = () => { if (VIAJE === v) { VIAJE = null; FICHA.classList.remove("entrando"); } };
}
// Los discos por los que pasan las flechas, para guardarlos con el sitio (cien a cada lado: hasta cien pasos se guardan al recargar)
function vecinosFicha() { const i = NAV_FICHA.indexOf(FICHA_ABIERTA); return i < 0 ? undefined : NAV_FICHA.slice(Math.max(0, i - 100), i + 101); }
// Lo que ya se sabe de un disco sin su fichero: por la lista o por la ficha desde la que se abre («Parecidos», «Más del artista»)
function discoConocido(id) {
  if (!POR_ID[id]) { const r = Object.values(POR_ID[FICHA_ABIERTA]?._rel || {}).flat().find(x => x.id === id); if (r) sumarDisco(r); }
  return POR_ID[id];
}
// Mensaje 711: la ficha sale en el acto con lo que se sabe (portada, título, artista, nota y botones, en su sitio definitivo) y lo que trae su fichero se escribe una sola vez, debajo.
// `nivel`: se abre desde otro disco y «atrás» vuelve a él; `sitio`: al recargar o volver, por dónde se iba leyendo y los discos de las flechas
async function abrirFicha(id, { nivel = false, sitio = null } = {}) {
  const entra = !FICHA.open, alto = sitio?.ficha || 0, turno = ++TURNO_FICHA, sigue = () => turno === TURNO_FICHA; montarFicha();
  if (entra || nivel) apuntarSitio();
  if (entra) { NAV.bajo = NAV.sitios[NAV.paso]; NAV_FICHA = idsLista(); AL_ABRIR = { primera: id, firma: firmaLista(), guardados: guardadosAhora(), foco: !!document.activeElement?.closest?.("[data-id]") }; }
  const antes = sitio?.lista; if (antes?.includes(id) && !(NAV_FICHA.includes(id) && NAV_FICHA.length >= antes.length)) NAV_FICHA = antes;      // mensaje 559: al recargar, la lista de debajo aún no está pintada y las flechas se perdían
  let d = discoConocido(id); const vista = fotoVista(id), de = entra && !sitio && EN_MOVIL.matches && fotoEnPantalla(id)?.getBoundingClientRect(), cuerpo = $(".f-cuerpo", FICHA);
  FICHA_ABIERTA = id; if (d) dejarPaso(grandeDe(d), portadaMediana(d.portada || ""), urlNitida(d, grandeDe(d)));
  FICHA.setAttribute("aria-busy", "true"); ponerCabecera(d || { id, titulo: "", artista: "", fecha: "", subgeneros: [] }, vista); cuerpo.innerHTML = rayas(); $(".saltos", FICHA).replaceChildren();
  if (entra) { FICHA.classList.remove("sin-fundir"); FICHA.setAttribute("open", ""); FICHA.focus({ preventScroll: true }); trasPintar().then(apartarLista); }      // mensaje 506: el foco, a la ficha y no a su primer botón
  FICHA.scrollTop = 0; pasoFicha(id, nivel && !entra); if (entra && !sitio && seMueve()) { $(".f-id", FICHA).animate([{ opacity: .35 }, {}], { duration: 200 }); if (de) viajar(de); }
  if (!d) {          // N9.102-4.5: un enlace a un disco se abre con su fichero, sin bajar los años enteros; solo si la publicación no lo tiene se baja lo de siempre
    const x = await datosDisco(id); if (x?.r) mezclarDiscos([x.r]); else await cargarCompleto();
    if (!sigue()) return; d = POR_ID[id]; if (!d) { cerrarFicha(); toast(t("ficha.no_abre")); return; }      // N9.484
    ponerCabecera(d);
  }
  if (!d._detalle) await cargarDetalle(d); else if (entra && !alto && EN_MOVIL.matches) await trasPintar();      // en el móvil, lo de abajo no se ve: primero la portada y el título
  if (!sigue()) return;
  ponerPrincipal(d); ponerNitida(d); cuerpo.innerHTML = htmlCuerpo(d); rellenarCanciones(d, FICHA); vigilarRelacionados(d);
  ponerSaltos(FICHA, [["#fCritica", t("salto.critica")], ["#fListas", t("salto.listas")], ["#fCanciones", t("ficha.canciones")], ["#fOir", t("ficha.escuchar")], ["[data-seccion=f-mismo]", t("salto.mismo")], ["[data-seccion=f-parecidos]", t("salto.parecidos")], ["[data-seccion=f-datos]", t("artista.en_datos")]]);
  if (alto) FICHA.scrollTop = alto; FICHA.removeAttribute("aria-busy"); alQuedarQuieta();
  adelantarArtista(d.artista); const i = NAV_FICHA.indexOf(id); if (i >= 0) for (const k of [i + 1, i - 1, i + 2]) if (NAV_FICHA[k]) adelantarFicha(NAV_FICHA[k]);      // N3.8: pasar de uno a otro es inmediato
}

// ---- la portada
// El encargado de bajar es uno (FOTOS, 02-portadas.js): cada foto se pide una vez y se enseña esa misma imagen. Chrome 161 pinta vacía por un instante una <img> nueva aunque esté en la caché
const yaBajada = u => { const i = FOTOS.listas.get(u); return i?.complete && i.naturalWidth ? i : null; };
function pedirFoto(u, prioridad) { const ya = FOTOS.listas.get(u); if (ya && (!ya.complete || ya.naturalWidth)) return ya; FOTOS.listas.delete(u); return prepararFoto({ src: u, prioridad }); }
const grandeDe = d => urlGrande(d.portada ? conLado(d.portada, "grande") : imagenPermitida(d.portada_grande));      // siempre la misma foto que la de la lista: se sabe sin esperar a su fichero, y una de Deezer retirada no tapa la nuestra (N9.577)
// La foto de ese disco que ya se está viendo, en la lista, en el buscador o en otra ficha: la de más puntos
function fotoVista(id) {
  const k = CSS.escape(id); let mejor = null;
  for (const i of document.querySelectorAll(`#contenido [data-id="${k}"] img, #sugerencias [data-id="${k}"] img, [data-abrir="${k}"] img`)) if (i.complete && i.naturalWidth > (mejor?.naturalWidth || 0)) mejor = i;
  return mejor;
}
const mismaForma = (a, b) => Math.abs(a.naturalWidth / a.naturalHeight / (b.naturalWidth / b.naturalHeight) - 1) < .02;
// De abajo arriba: su color, un calco de la foto que ya se veía (sale en el mismo dibujo, sin pedir nada) y la mejor que haya; las mejores entran encima según llegan, ya descodificadas
function calco(vista) {
  const c = document.createElement("canvas"); c.width = Math.round(vista.clientWidth * (devicePixelRatio || 1)) || 1; c.height = Math.round(c.width * vista.naturalHeight / vista.naturalWidth);
  c.getContext("2d").drawImage(vista, 0, 0, c.width, c.height); c.className = vista.classList.contains("entera") ? "entera" : ""; return c;
}
function ponerPortada(d, vista) {
  const caja = $(".f-portada", FICHA), foto = $(".f-foto", caja), hay = !!d.portada, g = grandeDe(d); soltarNitida();
  caja.classList.toggle("sin", !hay && !!d.titulo); caja.classList.toggle("amplificable", hay);
  for (const [k, v] of [["tabindex", "0"], ["role", "button"], ["aria-label", t("ficha.ampliar")]]) if (hay) caja.setAttribute(k, v); else caja.removeAttribute(k);      // N4.15
  foto.innerHTML = `<div class="vacia${hay || !d.titulo ? " tono" : ""}"${/^[0-9a-f]{6}$/.test(d.tono || "") && hay ? ` style="background:#${d.tono}"` : ""} aria-hidden="true"></div>`; if (!hay) return;
  const capa = (im, clase) => { im.className = clase; im.alt = ""; im.onload = null; im.onerror = () => portadaFallida(im); if (d.portada_alt) im.dataset.alt = d.portada_alt; if (im.parentNode !== foto) foto.append(im); verEntera(im); return im; };
  if (vista) foto.append(calco(vista));
  const buena = yaBajada(g), mejor = buena && yaBajada(urlNitida(d, g));
  if (buena) { capa(mejor && mismaForma(mejor, buena) ? mejor : buena, "base"); ponerNitida(d); return; }
  const base = capa(pedirFoto(+deImagen(vista?.currentSrc)?.lado >= 350 ? vista.currentSrc : portadaMediana(d.portada), "high"), "base");
  const cuando = (im, f) => { if (im.complete && im.naturalWidth) f(); else im.onload = f; }, entra = () => { if (!base.isConnected) return; const im = pedirFoto(g, "high"); if (im === base) return cuando(im, () => ponerNitida(d));
    capa(im, "grande"); cuando(im, () => im.decode().catch(() => {}).then(() => { if (im.isConnected && im.naturalWidth) { im.classList.add("lista"); ponerNitida(d); } })); };
  if (base.complete || vista) entra(); else for (const ev of ["load", "error"]) base.addEventListener(ev, entra, { once: true });      // sin nada que enseñar, la mediana va sola: a la vez, la grande le quitaba la línea
}
// N9.681: nuestra copia mide 800 px y un móvil enseña más (998 en un Pixel 9a): la de 1.200 del original entra encima. No con mala conexión, ni si la pantalla no la aprovecha, ni si no es la misma foto.
// Al pasar a otro disco se corta
let NITIDA = null;
function soltarNitida() { const n = NITIDA; NITIDA = null; if (n && !n.complete) { FOTOS.listas.delete(n.getAttribute("src")); n.foto = null; n.src = ""; n.acabar?.(); } }
function ponerNitida(d) {
  const g = [...FICHA.querySelectorAll(".f-foto img")].at(-1), u = g?.complete && urlNitida(d, g.currentSrc || g.src);
  if (!u || NITIDA || redLenta() || Math.max(g.naturalWidth, g.naturalHeight) < 800 || g.clientWidth * (devicePixelRatio || 1) <= 800) return;
  const n = NITIDA = pedirFoto(u, "low"), poner = () => n.decode().then(() => { if (NITIDA !== n || n.naturalWidth <= g.naturalWidth || !mismaForma(n, g)) return;
    n.className = "grande"; n.alt = ""; g.after(n); requestAnimationFrame(() => n.classList.add("lista")); }, () => {});
  if (n.complete) poner(); else n.addEventListener("load", poner, { once: true });
}
// el detalle de un disco y su portada grande, antes de abrirlo. `visto`: nadie lo ha tocado aún (07b-destinos.js); espera su turno
async function adelantarFicha(id, visto = false) {
  const d = discoConocido(id), foto = x => { const u = x && grandeDe(x); if (!u) return; if (visto) { FOTOS.grandes.push({ src: u, k: "disco " + id }); pedirGrandes(); } else pedirFoto(u); };
  if (!d) return foto((await datosDisco(id))?.f);
  foto(d); if (!d._detalle) await cargarDetalle(d);
}

// ---- lo que se escribe
const ICO_VOLVER = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H5M11 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const rayas = () => [[40, 18], [90], [75], [85], [60]].map(([w, h = 14]) => `<div style="height:${h}px;width:${w}%;border-radius:7px;background:var(--linea);opacity:.25;margin:14px 0"></div>`).join("");
// Lo que no cambia de un disco a otro se escribe una vez por idioma. El menú de abajo, también dentro del disco: en el móvil la ficha tapa el de la página
function montarFicha() {
  if (FICHA.dataset.idioma === LANG) return; FICHA.dataset.idioma = LANG;
  const boton = (id, clave, dentro, clase = "") => `<button id="${id}"${clase} aria-label="${t(clave)}" title="${t(clave)}">${dentro}</button>`;
  FICHA.innerHTML = `<div class="f-barra"><button class="f-cerrar volver" aria-label="${t("nav.atras")}">${ICO_VOLVER}</button><span class="f-barra-titulo" data-pon="titulo"></span>
      <div class="f-nav">${boton("fAnterior", "ficha.anterior", "‹")}${boton("fSiguiente", "ficha.siguiente", "›")}</div></div>
    <div class="f-cab con-ambiente"><div class="f-portada"><div class="f-foto"></div></div>
      <div class="f-id">
        <nav class="migas" aria-label="${t("ficha.migas")}"><button class="enlace-filtro" data-migas-artista data-pon="artista"></button><span aria-hidden="true">/</span><span data-pon="titulo"></span></nav>
        <div class="f-tit"><h1 id="fichaTitulo" class="f-titulo" data-pon="titulo"${LE()}></h1>${boton("fCopiar", "ficha.copiar", ICO_COPIAR, ' class="f-copiar"')}</div>
        <p class="de-artista">${t("ficha.de")} <button class="enlace-filtro" id="fichaArtista" title="${t("ficha.ver_artista")}" data-pon="artista"></button> <span data-pon="seguir"></span></p>
        <div data-pon="nota"></div><div id="fPrincipal"></div><div class="f-acciones"></div><div data-pon="datos"></div>
      </div></div>
    <nav class="saltos" aria-label="${esc(t("salto.ir"))}"></nav><div class="f-cuerpo"></div>
    <nav class="secciones en-ficha" aria-label="${esc(t("nav.secciones"))}"></nav>`;
}
function ponerCabecera(d, vista = null) {
  const pon = (que, html) => { for (const e of FICHA.querySelectorAll(`[data-pon=${que}]`)) e.innerHTML = html; }, conoce = !!d.titulo, proximo = d.fecha > HOY, pos = NAV_FICHA.indexOf(d.id);
  FICHA.dataset.id = d.id; FICHA.classList.toggle("sin-datos", !conoce); if (conoce) document.title = `${d.titulo} · ${d.artista} · ${t("marca")}`;      // N9.471 (D4); al cerrar vuelve el de la sección (pintarSecciones)
  pon("titulo", esc(d.titulo)); pon("artista", esc(d.artista)); $(".secciones", FICHA).innerHTML = $("#secciones").innerHTML.replace(/ id="[^"]*"/g, "");
  $(".f-nav", FICHA).hidden = pos < 0; $("#fAnterior").disabled = pos <= 0; $("#fSiguiente").disabled = pos >= NAV_FICHA.length - 1;      // U8
  $(".f-cab", FICHA).style.cssText = conoce ? estiloTono(d, true, vista?.currentSrc) : ""; ponerPortada(d, vista); if (!conoce) return;
  pon("seguir", botonSeguir(d.artista, "fSeguir")); pon("nota", htmlNotaGrande(d)); $("#fPrincipal").innerHTML = htmlPrincipal(d);
  $(".f-acciones", FICHA).innerHTML = botonEstado(d, "luego", "fGuardar") + (proximo && !MI_LISTA[d.id]?.e?.escuchado ? "" : botonEstado(d, "escuchado", "fEscuchado")) + botonEstado(d, "fav", "fFavorito")
    + `<button id="fCompartir">${ICO_COMPARTIR} ${t("ficha.compartir")}</button>` + (proximo && d.fecha_exacta !== false ? `<button id="fCal" aria-label="${esc(t("ficha.calendario"))}">${ICO_CALENDARIO} ${t("ficha.calendario_corto")}</button>` : "");
  const tipo = !d.tipo || d.tipo === "álbum" ? t("ficha.album") : TEXTOS["ficha.tipo." + d.tipo] ? t("ficha.tipo." + d.tipo) : esc(d.tipo);
  pon("datos", `<dl class="f-datos">${filaDato("tipo", tipo)}${filaDato("fecha", fechaLarga(d.fecha, d.fecha_exacta) + (proximo ? ` · ${t("ficha.proximamente")}` : ""))}
    ${filaDato("sello", d.sello ? `<button class="enlace-filtro" id="fichaSello" title="${t("ficha.ver_sello")}">${esc(d.sello)}</button>` : "")}</dl>${insigniasFicha(d)}${citaFicha(d)}`);
}
const estiloTono = (...a) => { const x = document.createElement("template"); x.innerHTML = `<i${tonoDe(...a)}>`; return x.content.firstChild.getAttribute("style") || ""; };
const filaDato = (k, v) => v ? `<div><dt>${t("ficha.dato." + k)}</dt><dd>${v}</dd></div>` : "";      // N9.25: etiqueta → valor (como AllMusic, RYM y New Music Tracker)
// Al llegar su fichero se sabe si hay enlace directo: el botón es el mismo y se queda donde está
function ponerPrincipal(d) {
  const ya = $("#fPrincipalEnlace"), x = document.createElement("template"); x.innerHTML = htmlPrincipal(d); const nuevo = x.content.firstElementChild;
  if (!ya || !nuevo) { $("#fPrincipal").replaceChildren(x.content); return; }
  if (ya.isEqualNode(nuevo)) return; for (const a of [...ya.attributes]) ya.removeAttribute(a.name); for (const a of nuevo.attributes) ya.setAttribute(a.name, a.value); ya.replaceChildren(...nuevo.childNodes);
}
// N9.641 (mensaje 547): las partes del disco, con el mismo aspecto y el mismo orden que las del artista. La que no tiene nada que enseñar no sale
function htmlCuerpo(d) {
  const subs = d.subgeneros.map(s => `<button class="chip" data-filtro-sub="${esc(s)}" title="${esc(t("ficha.ver_sub", { nombre: nombreSub(s) }))}">${esc(nombreSub(s))}</button>`).join(" ");
  const descs = d.subgeneros.filter(s => tx(SUB[s], "descripcion")).map(s => `<p class="sub-desc"><b>${esc(nombreSub(s))}:</b> ${esc(tx(SUB[s], "descripcion"))}</p>`).join("");
  const htmlDescs = descs && d.subgeneros.length < 2 ? descs : descs && `<details class="sub-descs"><summary>${t("ficha.que_significan")}</summary>${descs}</details>`;
  const fuentes = d.fuentes.map(f => `<li><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.nombre)}</a>
      <span class="aviso">${f.fecha ? fechaLarga(f.fecha) : ""}${f.coincide === false ? " · " + t("ficha.fecha_distinta") : ""}</span></li>`).join("");
  const q = enc(`${d.artista} ${d.titulo}`);
  const otras = `<a class="busqueda" href="https://www.albumoftheyear.org/search/albums/?q=${q}" target="_blank" rel="noopener">${monoServicio("Album of the Year")}Album of the Year</a>
    <a class="busqueda" href="https://www.metacritic.com/search/${enc(d.titulo)}/" target="_blank" rel="noopener">${monoServicio("Metacritic")}Metacritic</a>
    <a class="busqueda" href="https://rateyourmusic.com/search?searchterm=${q}&searchtype=l" target="_blank" rel="noopener">${monoServicio("Rate Your Music")}Rate Your Music</a>`;
  const proximo = d.fecha > HOY, puesto = puestoAnio(d);
  const mas = `<dl class="f-datos">${filaDato("duracion", d.canciones?.length ? cuantasCanciones(d.canciones) : "")}
    ${filaDato("pais", d.pais ? esc(nombrePais(d.pais)) : "")}
    ${filaDato("popular", d.interes ? puntosInteres(d) + d.interes + "/5" : "")}
    ${filaDato("oyentes", d.oyentes ? `<span class="oyentes" title="${t("ficha.oyentes_fuente")}">${t("ficha.oyentes_dd", { n: FMT.num.format(d.oyentes) })}</span>` : "")}
    ${puesto ? `<div class="f-puesto"><dt>${t("ficha.dato.puesto")}</dt><dd><button class="enlace-filtro" data-puesto-anio="${d.fecha.slice(0, 4)}">${t("ficha.puesto_dd", { n: puesto, anio: d.fecha.slice(0, 4) })}</button></dd></div>` : ""}</dl>`;
  const escuchar = enlacesEscucha(d), comprar = enlacesEscucha(d, "comprar"), generos = subs || esc([estiloDe(d), t("ficha.sin_subgenero")].filter(Boolean).join(" · "));
  const plegables = d.listas?.length > 6;
  return parte("f-sobre", t(d.dicen?.length ? "ficha.resumen" : "ficha.generos"), `${d.dicen?.length ? `<ul class="dicen">${d.dicen.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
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
}
// N9.75: «Parecidos» y «Más del artista» vienen en el fichero del disco; si falta, salen con lo que hay cargado y el año entero (722 KB) solo se baja cuando esa zona está a punto de verse
function vigilarRelacionados(d) {
  const caja = $("#fRelacionados"); if (!caja || d._rel || COMPLETO || !conexionRapida()) return;
  new IntersectionObserver((es, ob) => { if (!es.some(e => e.isIntersecting)) return; ob.disconnect(); cargarRecientes().then(() => { if (!caja.isConnected) return;
    const parteEn = caja.contains(document.activeElement) && document.activeElement.dataset.seccion; caja.innerHTML = htmlRelacionados(d);
    const x = parteEn && $(`[data-seccion=${parteEn}]`, caja); if (x) { x.tabIndex = -1; x.focus({ preventScroll: true }); } }).catch(() => {}); }, { rootMargin: "400px" }).observe(caja);
}

// ---- lo que se toca
// artista y sello: cierran la ficha y enseñan todos sus discos, sin límite de fechas. El disco conserva su paso: «atrás» vuelve a él (N9.605)
function filtrarPor(campo, valor) {
  if (campo === "artista") { if (estado.artista && claveArtista(estado.artista) === claveArtista(valor)) cerrarFicha(); else irArtista(valor); return; }      // si ya se está en su página, basta con cerrar
  nuevoPaso(); Object.assign(estado, IR[campo](valor)); $("#q").value = estado.q; dejarFicha(); mostrar();
  toast(t(campo === "sub" ? "ficha.discos_sub" : "ficha.discos_sello", { nombre: campo === "sub" ? nombreSub(valor) : valor }));
}
const desplegar = (que, boton) => { for (const li of FICHA.querySelectorAll(`[${que}]`)) { li.hidden = false; li.removeAttribute(que); } boton?.remove(); };
const pasarFicha = paso => { const otro = NAV_FICHA[NAV_FICHA.indexOf(FICHA_ABIERTA) + paso], b = $(paso < 0 ? "#fAnterior" : "#fSiguiente"); if (!otro) return; abrirFicha(otro); (b.disabled ? $(".f-nav button:not(:disabled)", FICHA) : b)?.focus({ preventScroll: true }); };
const AL_TOCAR = [
  [".f-cerrar", cerrarFicha], ["#fAnterior", () => pasarFicha(-1)], ["#fSiguiente", () => pasarFicha(1)], ["#fichaArtista, [data-migas-artista]", (b, d) => filtrarPor("artista", d.artista)], ["#fichaSello", (b, d) => filtrarPor("sello", d.sello)],
  ["[data-filtro-sub]", b => filtrarPor("sub", b.dataset.filtroSub)], ["[data-abrir]", b => abrirFicha(b.dataset.abrir, { nivel: true })], ["[data-puesto-anio]", b => irSeccion("mejor", { anio: b.dataset.puestoAnio })],
  ["[data-estado]", (b, d) => { alternarEstado(d, b.dataset.estado); const x = document.createElement("template"); x.innerHTML = botonEstado(d, b.dataset.estado, b.id); const n = x.content.firstChild; b.setAttribute("aria-pressed", n.getAttribute("aria-pressed")); b.replaceChildren(...n.childNodes); contarFiltros(); }],
  ["#fCopiar", async (b, d) => { if (await copiar(`${d.artista} – ${d.titulo}`, "ficha.copiado", "ficha.copia_a_mano")) { b.innerHTML = ICO_COPIADO; clearTimeout(b.t); b.t = setTimeout(() => { b.innerHTML = ICO_COPIAR; }, 2200); } }],
  ["#fCompartir", (b, d) => compartir(`${d.artista} – ${d.titulo}`, `${d.artista} – ${d.titulo}`, new URL(`d/${enc(d.id)}.html`, location.origin + location.pathname).href)], ["#fCal", (b, d) => icsDisco(d)],
  ["[data-reintentar-disco]", (b, d) => abrirFicha(d.id)], ["#verResenas", b => desplegar("data-plegada", b)], ["#verListas", b => desplegar("data-plegada-lista", b)],
  ["[data-ir]", b => { desplegar("data-plegada-lista", $("#verListas")); $("#" + b.dataset.ir)?.scrollIntoView({ block: "start" }); }],
  [".filtro-resenas button[data-clase]", b => { desplegar("data-plegada", $("#verResenas"));      // C17: todas, positivas, mixtas, negativas
    for (const x of FICHA.querySelectorAll(".filtro-resenas button")) x.setAttribute("aria-pressed", x === b); for (const li of FICHA.querySelectorAll(".resena-tarjeta")) li.hidden = b.dataset.clase !== "todas" && li.dataset.clase !== b.dataset.clase; }],
  ["#fEscuchar", (b, d) => { b.outerHTML = `<iframe title="${t("ficha.reproductor")}" src="https://widget.deezer.com/widget/auto/album/${enc(d.deezer_id)}?tracklist=true" allow="encrypted-media; clipboard-write"></iframe>`; $(".reproductor iframe", FICHA)?.focus(); }],      // U7: se carga solo al pulsar
  [".f-portada.amplificable", (b, d) => ampliarPortada(FICHA, d)],
];
function prepararFicha() {
  Object.defineProperty(FICHA, "open", { get: () => FICHA.hasAttribute("open") });
  let toque = [0, 0, -1e3];      // el segundo toque de un doble toque en un disco cae ya en su ficha, y no es para lo que haya ahí
  document.addEventListener("click", e => { if (!e.isTrusted || !e.detail) return;
    if (FICHA.open && (e.detail > 1 || e.timeStamp - toque[2] < 300) && Math.hypot(e.clientX - toque[0], e.clientY - toque[1]) < 12) { e.preventDefault(); e.stopPropagation(); }
    else if (e.target.closest?.("[data-id]:not(#ficha), [data-abrir]")) toque = [e.clientX, e.clientY, e.timeStamp]; }, true);
  FICHA.addEventListener("click", e => { if (e.target.closest(".ampliada")) return; for (const [sel, hacer] of AL_TOCAR) { const b = e.target.closest(sel); if (b) return hacer(b, POR_ID[FICHA_ABIERTA]); } });
  FICHA.addEventListener("change", e => { if (e.target.id === "fServicio") elegirServicio(POR_ID[FICHA_ABIERTA], e.target.value); });
  FICHA.addEventListener("keydown", e => { if (e.target.matches(".f-portada") && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); e.target.click(); } });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && FICHA.open && !e.defaultPrevented) { e.preventDefault(); cerrarFicha(); } });
  const fondo = $("#fichaFondo"); fondo.onclick = cerrarFicha; for (const ev of ["wheel", "touchmove"]) fondo.addEventListener(ev, e => e.preventDefault(), { passive: false });      // la página de debajo no se mueve
  alVagar(montarFicha);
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
