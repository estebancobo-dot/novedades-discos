"use strict";
// Artista: origen, discografía, enlaces y pintarArtista().
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// D1–D3 (W7): origen y discografía de cada artista (site/data/artistas/<clave>.json, de MusicBrainz). Si hay varios
// artistas con el mismo nombre, cada uno va por separado con su origen y sus discos.
// Nombres sin letras latinas (japonés, cirílico…): clave de respaldo «u-» + dos sumas del nombre = clave_respaldo() de web.py
function claveRespaldo(n) {
  const t = String(n || "").normalize("NFC").trim().toLowerCase(); if (!t) return "";
  let a = 0x811C9DC5, b = 5381;
  for (let i = 0; i < t.length; i++) { const c = t.charCodeAt(i); a = Math.imul(a ^ c, 0x01000193) >>> 0; b = (Math.imul(b, 33) + c) >>> 0; }
  return "u-" + a.toString(16).padStart(8, "0") + b.toString(16).padStart(8, "0");
}
const claveArtista = n => sinTildes(n).replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || claveRespaldo(n);     // = clave_archivo() de web.py
const urlArtista = k => `data/artistas/${k}.json`;
// lo que hay de un artista: sus datos, `undefined` si aún no han llegado o null si no se han podido bajar (aviso con «Reintentar») o su nombre no da para un fichero («@»). Un 404 no es un fallo: no tiene ficha
function artistaDe(nombre) { const k = claveArtista(nombre), q = k && CLIENTE.getQueryState([urlArtista(k)]); return k ? q?.data ?? (q?.status === "error" ? null : undefined) : null; }
const datosArtista = nombre => { const k = claveArtista(nombre); return k ? pedirDatos(urlArtista(k), { vacio: { artistas: [], d: [] } }).catch(() => null) : Promise.resolve(null); };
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
  if (!partes.length && a.pendiente) return "";      // N9.478: aún no se ha consultado su ficha: no se dice nada de su origen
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
// N9.641 (mensaje 547): las partes de un disco y de un artista son todas iguales: su título y, debajo, lo que hay. Sin dato no hay parte (ni título, ni «sin datos»)
const parte = (clave, titulo, html, id = "") => html ? `<section class="bloque parte" data-seccion="${clave}"${id ? ` id="${id}"` : ""}><h2>${/^</.test(titulo) ? titulo : `<span>${esc(titulo)}</span>`}</h2>${html}</section>` : "";
// N9.103-5.1: lo que el código ya recoge de cada artista y la página no enseñaba. Cada bloque sale solo si hay dato (nunca un título vacío ni «sin datos»).
const anosRel = x => x.d && x.h ? (x.d === x.h ? x.d : `${x.d}–${x.h}`) : x.d ? `${x.d}–` : x.h ? `–${x.h}` : "";
const GENTE_A_LA_VISTA = 8;
function listaRel(clave, lista) {
  const l = (Array.isArray(lista) ? lista : []).filter(x => x && x.n).sort((a, b) => (+!!b.d - +!!a.d) || (+!!a.h - +!!b.h) || String(a.d || "9").localeCompare(String(b.d || "9")) || a.n.localeCompare(b.n));      // primero quien sigue y, dentro, quien lleva más tiempo; los que no tienen fechas, al final
  if (!l.length) return "";
  const fila = x => `<li>${x.m ? `<a class="a-enl" href="https://musicbrainz.org/artist/${enc(x.m)}" target="_blank" rel="noopener">${esc(x.n)}</a>` : `<span>${esc(x.n)}</span>`}${anosRel(x) ? `<small>${esc(anosRel(x))}</small>` : ""}</li>`;
  const resto = l.length > GENTE_A_LA_VISTA + 1 ? l.slice(GENTE_A_LA_VISTA) : [];
  return parte("a-" + clave, t("artista." + clave), `<ul class="a-gente">${l.slice(0, l.length - resto.length).map(fila).join("")}</ul>${resto.length ? `<details class="a-gente-mas"><summary>${t("artista.gente_mas", { n: resto.length })}</summary><ul class="a-gente">${resto.map(fila).join("")}</ul></details>` : ""}`);
}
const oyentesArtista = a => a && a.lb > 0 ? ` · <span class="a-oyentes" title="${esc(t("artista.oyentes_tip"))}">${esc(t("artista.oyentes", { n: FMT.num.format(a.lb) }))}</span>` : "";
function fichaArtista(a) {
  if (!a) return "";
  const gen = (Array.isArray(a.genero) ? a.genero : []).filter(g => SUB[g]);
  const alias = (Array.isArray(a.alias) ? a.alias : []).filter(Boolean);
  const bio = typeof a.bio === "string" && a.bio.trim() ? a.bio.trim() : "";
  const url = typeof a.bio_url === "string" && /^https:\/\/([a-z-]+\.wikipedia|www\.discogs)\.(org|com)\//.test(a.bio_url) ? a.bio_url : "";
  const deDiscogs = url.includes("discogs.com");
  const intro = bio || alias.length || gen.length ? parte("a-bio", t(bio ? "salto.bio" : "artista.sobre"), [bio ? `<p class="a-texto">${esc(bio)}</p>` : "",
    alias.length ? `<p class="a-alias" data-seccion="a-alias">${esc(t("artista.alias", { nombres: alias.join(", ") }))}</p>` : "",
    gen.length ? `<div class="chips" data-seccion="a-genero" role="group" aria-label="${esc(t("artista.genero"))}">${gen.map(g => `<button class="chip chip-sm" data-filtro-sub="${esc(g)}">${esc(nombreSub(g))}</button>`).join("")}</div>` : "",
    bio ? `<p class="aviso">${esc(t("artista.bio_fuente"))}${url ? ` <a href="${esc(url)}" target="_blank" rel="noopener">${deDiscogs ? "Discogs" : "Wikipedia"}</a>` : " Wikipedia"}${deDiscogs ? "" : " · CC BY-SA 4.0"}</p>` : ""].join("")) : "";
  const h = intro + listaRel("miembros", a.miembros) + listaRel("miembro_de", a.miembro_de) + listaRel("colaboraciones", a.colaboraciones);
  return h ? `<div class="a-ficha" data-seccion="a-ficha">${h}</div>` : "";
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
const TIPOS_DISCO = ["todos", "album", "ep", "directo", "recopilatorio", "otro"];
// N9.529: sin elegir nada se abre en «Álbumes» (Metallica: 17 y no 1.017 mezclados con directos); quien no tiene álbumes, en el primer tipo que tenga
const tipoDefecto = ds => { const hay = new Set(ds.map(claseDisco)); return TIPOS_DISCO.find(k => hay.has(k)) || "todos"; };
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
// Un disco de la discografía: con su portada, su año y, si es nuestro, su nota. El que no es nuestro lleva a MusicBrainz (con una flecha): de él solo se sabe el título, el tipo y el año
function discoDe(x) {
  const d = x.id ? POR_ID[x.id] : null;
  // N9.554: la portada de un disco que no es nuestro se pide a Cover Art Archive al acercarse a ella (N9.531)
  const cara = d && d.portada ? d : x.rg ? { id: "", portada: expandirPortada("caa:" + x.rg) } : {};
  return `<li class="${x.id ? "nuestro" : ""}" data-clase="${claseDisco(x)}"${x.id ? ` data-id="${esc(x.id)}"` : ""}><span class="t-img"><span class="portada d-port">${portadaHTML(cara, false, tamanosCarta())}</span><span class="d-nota">${d ? cajaNota(d) : ""}</span></span>
      <span class="d-cuerpo">${x.id ? `<button class="enlace-filtro abre-ficha" data-id="${esc(x.id)}">${esc(x.t)}</button>` : x.rg ? `<a class="d-titulo d-ext" href="https://musicbrainz.org/release-group/${enc(x.rg)}" target="_blank" rel="noopener" aria-label="${esc(t("artista.ext_mb", { titulo: x.t }))}">${esc(x.t)}</a>` : `<span class="d-titulo">${esc(x.t)}</span>`}
      <small><span class="d-anio">${x.a || t("artista.sin_anio")}</span>${["ep", "otro"].includes(claseDisco(x)) ? ` · <span class="d-tipo">${tipoDisco(x)}</span>` : ""}</small>
      ${d && d.n_resenas && VISTA !== "rejilla" ? `<small class="d-resenas">${t("resenas.n", { n: d.n_resenas })}</small>` : ""}
      ${d && d.listas?.length && VISTA !== "rejilla" ? `<small class="d-listas">${t("d.en_listas", { n: d.listas.length })}</small>` : ""}</span></li>`;
}
// Mensaje 552: en la página del artista solo están los discos que tenemos. Los demás (casi todos antiguos) no salen ni piden sus portadas: hay que pulsar este botón
function botonDiscografia(a) {
  const todos = a.discografia || [];
  return todos.every(x => x.id) ? "" : `<p class="toda-discografia" data-seccion="toda-discografia">${verTodo({ discoTipo: tipoDefecto(todos) }, t("artista.toda", { n: FMT.num.format(todos.length) }))}</p>`;
}
// Al pulsarlo: la discografía entera en su propia pantalla, por tipos, con orden y, si es larga, buscador (N9.37). Lleva también los discos de Cara A
const DISCOS_TANDA = 60;
function htmlDiscografia(a, id) {
  const todos = a.discografia || [];
  if (!todos.length) return "";
  const hay = new Set(todos.map(claseDisco)), orden = estado.discoOrden || "nuevo";
  const q = norm(estado.discoQ || "");
  const tipo = TIPOS_DISCO.includes(estado.discoTipo) ? estado.discoTipo : q ? "todos" : tipoDefecto(todos);      // buscar por título mira en todos los tipos
  const ds = ordenarDiscografia((tipo === "todos" ? todos : todos.filter(x => claseDisco(x) === tipo)).filter(x => !q || norm(x.t).includes(q)), orden);
  const filas = ds.slice(0, DISCOS_TANDA * (1 + (estado.discografiaEntera || "").split(" ").filter(x => x === id).length));
  const orden2 = `<label><select data-disco-orden aria-label="${esc(t("dorden.discografia"))}">${["nuevo", "antiguo", "nota", "popular"].map(k =>
      `<option value="${k}"${k === orden ? " selected" : ""}>${t("dorden." + k)}</option>`).join("")}</select></label>`;
  const controles = hay.size > 1 || todos.length > 1 ? `<div class="d-controles"><div class="chips" role="group" aria-label="${esc(t("artista.tipo_disco"))}">${TIPOS_DISCO.filter(k => k === "todos" || hay.has(k)).map(k =>
      `<button class="chip chip-sm${k === tipo ? " activo" : ""}" data-disco-tipo="${k}" aria-pressed="${k === tipo}">${t("dtipo." + k)} <span class="d-cuenta">${k === "todos" ? todos.length : todos.filter(x => claseDisco(x) === k).length}</span></button>`).join("")}</div>
    <div class="fila-buscar">${todos.length > 12 ? `<input type="search" class="d-buscar" data-disco-q placeholder="${esc(t("artista.buscar_disco"))}" aria-label="${esc(t("artista.buscar_disco"))}" value="${esc(estado.discoQ || "")}">` : ""}${orden2}</div></div>` : "";
  const vacio = !ds.length ? `<p class="vacio-disco" role="status">${t("artista.disco_nada", { q: estado.discoQ || t("dtipo." + tipo) })} <button class="chip chip-sm" data-disco-limpiar>${t("filtros.quitar_todo")}</button></p>` : "";
  return `<section class="bloque" data-seccion="discografia"><h2><span>${t("artista.discografia")}</span><span data-disco-n>${ds.length}</span></h2>
    ${controles}${vacio}
    <ol class="discografia">${filas.map(discoDe).join("")}</ol>
    ${ds.length > filas.length ? `<button class="mas" data-discografia="${esc(id)}">${t("artista.discografia_mas", { n: ds.length - filas.length })}</button>` : ""}
    <p class="aviso">${t("artista.fuente_mb")}</p></section>`;
}
// Mientras llega el fichero del artista: el sitio de su foto (con lo que ya se sepa: «cubrirFoto») y, si aún no hay ningún disco suyo, el de sus discos
const esperaFoto = nombre => `<span class="a-foto a-foto-espera" data-inicial="${esc(inicialArtista(nombre))}" aria-hidden="true"></span>`;
const esperaDiscos = () => `<section class="bloque" data-seccion="discografia-espera" aria-hidden="true"><h2><span>${t("artista.en_cara_a")}</span></h2>
    <ol class="discografia">${`<li><span class="t-img"><span class="portada d-port"><span class="vacia"></span></span></span><span class="d-cuerpo"><span class="d-titulo">&nbsp;</span><small>&nbsp;</small></span></li>`.repeat(12)}</ol></section>`;
// N9-aparte (7-dic, mensaje 197): resumen de la ficha del artista con lo que ya tenemos (sin tocar la recogida)
// orden de los discos de un artista: más recientes (por defecto), mejor nota, o destacados primero
function ordenDiscosArtista(a, b) {
  const o = estado.artistaOrden || "fecha", f = b.fecha.localeCompare(a.fecha);
  if (o === "nota") return (b.nota ?? -1) - (a.nota ?? -1) || f;
  if (o === "destacados") return (!!b.destacado - !!a.destacado) || f;
  return f;
}
// N9.642: «En datos»: lo que no está ya en la cabecera ni en los discos (el último y el próximo son los dos primeros de la lista)
function resumenArtista(ds, a) {
  const conNota = ds.filter(d => d.nota != null && d.n_notas >= 2), mejor = conNota.length >= 2 && [...conNota].sort((x, y) => y.nota - x.nota || (y.n_notas || 0) - (x.n_notas || 0))[0];
  const sellos = [...new Map(ds.filter(d => d.sello).map(d => [claveSello(d.sello), d.sello])).values()].slice(0, 4);
  const resenas = ds.reduce((x, d) => x + (d.n_resenas || 0), 0), enListas = ds.filter(d => d.listas?.length).length;
  const casilla = (k, v) => `<div><dt>${t("artista.res." + k)}</dt><dd>${v}</dd></div>`;
  const c = [mejor && casilla("mejor", `<button class="enlace-filtro abre-ficha" data-id="${esc(mejor.id)}">${esc(mejor.titulo)}</button><small>${t("artista.res.nota", { n: nota1(mejor.nota), r: mejor.n_notas })}</small>`),
    resenas && casilla("resenas", FMT.num.format(resenas)), enListas && casilla("listas", FMT.num.format(enListas)),
    a?.lb > 0 && casilla("oyentes", `<span class="a-oyentes" title="${esc(t("artista.oyentes_tip"))}">${FMT.num.format(a.lb)}</span>`),
    sellos.length && casilla("sellos", `<span class="lista-comas">${sellos.map(x => `<button class="enlace-filtro" data-ir-sello="${esc(x)}">${esc(x)}</button>`).join("")}</span>`)].filter(Boolean);
  return (c.length ? `<dl class="a-resumen">${c.join("")}</dl>` : "") + (a ? lineaActividad(a) + lineaTiempo(a) : "");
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
const inicialArtista = n => (String(n).trim().replace(/^the\s+/i, "").match(/[\p{L}\p{N}]/u)?.[0] || "?").toUpperCase();
const monogramaArtista = nombre => `<span class="a-mono" aria-hidden="true">${esc(inicialArtista(nombre))}</span>`;       // N9.99: sin foto (11 % de los artistas) o si no carga, la inicial en un círculo, nunca un hueco
// N9.531: la foto se pide directamente al servidor de imágenes de Deezer (`foto`: su identificador; "" = no tiene). Sin ese dato, por su API, que tarda 1 s más
const urlFotoDz = (id, foto, px) => foto ? fotoDeezer(foto, px) : `https://api.deezer.com/artist/${enc(id)}/image?size=${px > 500 ? "xl" : px > 120 ? "big" : "medium"}`;
const fotosDz = (id, foto, lados) => `src="${urlFotoDz(id, foto, lados[0])}" srcset="${lados.map(px => `${urlFotoDz(id, foto, px)} ${px}w`).join(", ")}"`;
const SIN_FOTO = `onerror="sinFoto(this)"`;
// La foto no llega: la portada que la esperaba o, si no hay, la inicial
function sinFoto(im) {
  const q = im.parentElement, previa = q && $(".a-previa", q); if (!q) return;
  if (previa) return q.replaceWith(plantilla(previa.portada).firstElementChild);
  for (const a of ["href", "title"]) q.removeAttribute(a); q.className = "a-mono"; q.setAttribute("aria-hidden", "true"); q.textContent = im.dataset.ini;
}
// N9.684: la de Deezer; si no tiene, la libre de Wikimedia Commons (`commons`: el nombre de su fichero; autor y licencia, en la página a la que lleva); si tampoco, la portada de su último disco
function fotoArtista({ dz, commons } = {}, nombre, discos = []) {
  const img = (atr, alt) => `<img ${atr} alt="${esc(alt)}" width="500" height="500" fetchpriority="high" decoding="sync" data-ini="${esc(inicialArtista(nombre))}" ${SIN_FOTO}>`, ancho = `sizes="(min-width: 900px) 420px, 100vw"`, alt = t("artista.foto_alt", { nombre });
  const enlace = (href, tip, dentro) => `<a class="a-foto" href="${esc(href)}" target="_blank" rel="noopener" title="${esc(tip)}">${dentro}</a>`;
  if (dz && dz.foto !== "") return enlace(`https://www.deezer.com/artist/${enc(dz.id)}`, t("artista.foto_tip"), img(`${fotosDz(dz.id, dz.foto, [500, 1000])} ${ancho} referrerpolicy="no-referrer"`, alt));
  if (commons) { const u = px => esc(fotoCommons(commons, px)); return enlace(paginaCommons(commons), t("artista.foto_commons_tip"), img(`src="${u(500)}" srcset="${u(500)} 500w, ${u(1000)} 1000w" ${ancho}`, alt)); }
  const d = discos.find(x => x.portada), juego = d && juegoPortada(d.portada, TAMANOS_GRANDE);
  return d ? `<span class="a-foto a-foto-disco">${img(`src="${esc(d.portada)}"${juego ? ` srcset="${esc(juego)}" ${ancho}` : ""}`, t("artista.portada_alt", { titulo: d.titulo }))}</span>` : monogramaArtista(nombre);
}
const fansArtista = dz => dz && dz.fans > 0 ? ` · <span class="a-fans" title="${esc(t("artista.fans_tip"))}">${t("artista.fans", { n: FMT.num.format(dz.fans) })}</span>` : "";
// N9.99: enlaces del artista: MusicBrainz, Bandcamp (si el dato llega), Deezer y el lugar en el mapa (búsqueda en OpenStreetMap: no hay coordenadas), más búsquedas en otras webs que abre la persona
function enlacesArtista(a, extra = "") {
  const l = [], ab = (k, href, txt, tip) => l.push(`<a class="a-enl" data-enlace="${k}" href="${esc(href)}" target="_blank" rel="noopener"${tip ? ` title="${esc(tip)}"` : ""}>${txt}</a>`);
  if (a && a.mbid) ab("musicbrainz", `https://musicbrainz.org/artist/${enc(a.mbid)}`, t("artista.en_mb"));
  if (a && typeof a.bandcamp === "string" && /^https:\/\/[^/]*bandcamp\.com/.test(a.bandcamp)) ab("bandcamp", a.bandcamp, t("artista.en_bc"));
  return l.length || extra ? `<p class="a-enlaces">${l.join("")}${extra}</p>` : "";
}
// N9.686: su página oficial y sus perfiles, los de su ficha de MusicBrainz (por identificador, no buscando el nombre)
const REDES = { ...SERVICIOS, soundcloud: "SoundCloud", instagram: "Instagram", facebook: "Facebook" };
function redArtista(a) {
  const l = Object.entries(a?.enlaces || {}).filter(([k, u]) => (k === "web" || REDES[k]) && /^https?:\/\//.test(u));
  return l.length ? `<p class="a-enlaces">${l.map(([k, u]) => `<a class="a-enl" data-enlace="${k}" href="${esc(u)}" target="_blank" rel="noopener">${esc(REDES[k] || t("sello.web"))}</a>`).join("")}</p>` : "";
}
const OTRAS_WEBS = [["AllMusic", q => `https://www.allmusic.com/search/artists/${enc(q)}`], ["Rate Your Music", q => `https://rateyourmusic.com/search?searchterm=${enc(q)}&searchtype=a`],
  ["Album of the Year", q => `https://www.albumoftheyear.org/search/artists/?q=${enc(q)}`], ["Last.fm", q => `https://www.last.fm/search/artists?q=${enc(q)}`]];
const otrasWebs = (nombre, dz) => `<details class="a-otras" data-seccion="a-otras"><summary>${t("artista.otras_webs")}</summary><p class="aviso">${t("artista.otras_tip")}</p>
  <p class="a-enlaces">${dz && dz.id ? `<a class="a-enl" data-enlace="deezer" href="https://www.deezer.com/artist/${enc(dz.id)}" target="_blank" rel="noopener">${t("artista.en_deezer")}</a>` : ""}${OTRAS_WEBS.map(([n, f]) => `<a class="a-enl a-busca" data-enlace="${esc(n)}" href="${esc(f(nombre))}" target="_blank" rel="noopener">${esc(n)}</a>`).join("")}</p></details>`;
// La foto de un artista, con el mismo tamaño que tendrá en su página: se pide en cuanto se sabe cuál es, sin esperar a pintarla (mensaje 696)
// la foto de su página o, si varios se llaman así (135 artistas), la de cada uno, como salen en ella
const fotosArtista = (x, nombre, discos) => x.homonimos.length < 2 ? fotoArtista(x, nombre, discos) : x.homonimos.map(a => fotoArtista(a, nombre, discos.filter(d => a.discos.includes(d.id)))).join("");
function pedirFotoArtista(nombre, discos = [], tocado = false) {
  const [foto] = fotosDe(fotosArtista(quienEs(nombre, artistaDe(nombre)), nombre, discos));
  if (!foto) return null;
  if (tocado) dejarPaso(claveFoto(foto));
  prepararFoto(foto);
  return FOTOS.listas.get(claveFoto(foto))?.decode().catch(() => {});
}
// Con un disco abierto, lo siguiente que se toca es su artista: sus datos (unos KB) y su foto, desde el primer momento (N9.705)
function adelantarArtista(nombre) {
  if (!nombre || !DATOS || !conexionRapida() || redLenta()) return;
  const foto = () => { if (artistaDe(nombre)) pedirFotoArtista(nombre, DATOS.discos.filter(d => d.artista === nombre).sort((a, b) => b.fecha.localeCompare(a.fecha))); };
  if (artistaDe(nombre) === undefined) datosArtista(nombre).then(foto); else foto();
}
// La foto que aún se está bajando se enseña cuando está entera: entraba por franjas, media foto y luego la otra media
function entraEntera(img, luego) {
  if (!img || img.complete || FOTOS.listas.get(claveFoto({ src: img.getAttribute("src"), srcset: img.getAttribute("srcset") || "", sizes: img.sizes }))?.complete) return luego?.();
  img.style.opacity = 0; img.decode().catch(() => {}).then(() => { img.style.opacity = ""; if (luego && img.naturalWidth) Promise.allSettled(img.getAnimations().map(a => a.finished)).then(luego); });      // lo de debajo se quita cuando ya está tapado
}
// Su foto no sale nunca vacía: mientras llega se ve la portada suya que ya estaba a la vista (la del disco del que se viene) o la de su último disco; sin ninguna, su inicial (N9.707)
function portadaPrevia(nombre, ds) {
  const con = ds.filter(d => d.portada), enFicha = con.some(d => d.id === FICHA.dataset.id) && [...FICHA.querySelectorAll(".f-foto img")].filter(i => i.complete && i.naturalWidth).at(-1); if (!con.length) return null;
  const vista = enFicha || con.reduce((v, d) => v || fotoVista(d.id), null);
  const p = vista ? calco(vista) : document.createElement("span"); if (!vista) p.style.backgroundImage = `url("${encodeURI(portadaMediana(con[0].portada))}")`;
  p.className = "a-previa"; p.portada = fotoArtista({}, nombre, ds); return p;
}
function cubrirFoto(main, previa) {
  const foto = $(".artista-cab .a-foto", main), im = foto && $("img", foto); if (!foto) return;
  if (!im?.complete || !im.naturalWidth) { if (previa && !foto.matches(".a-foto-disco")) foto.prepend(previa); entraEntera(im, () => previa?.remove()); } else previa?.remove();
}
// La página se escribe una vez. Al llegar sus datos se ponen o se cambian solo las partes que son otras: lo que se está leyendo (su nombre, sus discos, un reproductor que suena) ni se rehace ni se mueve
const PARTES = new WeakMap(), CAJAS = ".artista-cab, .a-izq, .a-titulo, .saltos, [data-seccion$=-discos], .rejilla";      // cada parte, con el texto del que salió; en las cajas se mira dentro
function porPartes(nodos) { const m = new Map(); for (const e of nodos) { let k = e.dataset.seccion || e.dataset.id || e.className.split(" ")[0]; while (m.has(k)) k += "+"; m.set(k, e); } return m; }
function ponerPartes(caja, html) {
  const tpl = document.createElement("template"); tpl.innerHTML = html; const ya = porPartes(caja.children), nuevas = porPartes(tpl.content.children); let antes = null;
  for (const [k, e] of ya) if (!nuevas.has(k)) { guardarImagenes(e); e.remove(); }
  for (const [k, n] of nuevas) {
    const texto = n.outerHTML.replace(/ (loading|fetchpriority|decoding)="\w*"/g, ""), dentro = n.matches(CAJAS), vieja = ya.get(k); let e = vieja;
    if (!e || !dentro && PARTES.get(e) !== texto) { if (vieja) guardarImagenes(vieja); e = dentro ? document.importNode(n) : plantilla(n.outerHTML).firstElementChild; PARTES.set(e, texto); vieja?.replaceWith(e); }
    if (e.parentNode !== caja || e.previousElementSibling !== antes) if (antes) antes.after(e); else caja.prepend(e);
    if (dentro) { if (n.hasAttribute("style")) e.style.cssText = n.getAttribute("style"); if (n.childElementCount) ponerPartes(e, n.innerHTML); }
    antes = e;
  }
}
// Se ha tocado su nombre: su foto, delante de todo lo que se estaba bajando
function pedirArtista(nombre) {
  const suya = () => pedirFotoArtista(nombre, DATOS.discos.filter(d => d.artista === nombre).sort((a, b) => b.fecha.localeCompare(a.fecha)), true);
  if (artistaDe(nombre) === undefined) datosArtista(nombre).then(suya); else suya();
}
// quién es: los que se llaman así, él si es uno solo, y su ficha de Deezer (N9.35) o su foto de Commons
function quienEs(nombre, info) { const homonimos = info?.artistas || [], unico = homonimos.length === 1 ? homonimos[0] : null; return { homonimos, unico, dz: unico ? unico.dz : homonimos.length ? null : info?.dz, commons: unico?.commons }; }
const fotoLista = f => { const i = f && FOTOS.listas.get(claveFoto(f)); return i?.complete && i.naturalWidth && i.currentSrc || ""; };
function pintarArtista(lista, main) {
  const ds = [...lista].sort((a, b) => b.fecha.localeCompare(a.fecha));
  const nombre = ds[0]?.artista || estado.artista;
  const info = artistaDe(nombre);
  if (info === undefined) {          // se pinta ya y se completa al llegar sus datos
    VISTAS.espera = true; const turno = TURNO_PINTADO;
    datosArtista(nombre).then(() => { if (turno === TURNO_PINTADO && estado.artista) conFoco(pintar); });
  }
  const cargada = info !== undefined;
  const { homonimos, unico, dz: dzA } = quienEs(nombre, info);
  const notas = ds.filter(d => d.nota != null), media = notas.length ? notas.reduce((x, d) => x + d.nota, 0) / notas.length : null;
  const sellos = [...new Set(ds.map(d => d.sello).filter(Boolean))].slice(0, 3);
  const suFoto = cargada && homonimos.length < 2 && (dzA && dzA.foto !== "" || unico?.commons || ds.some(d => d.portada)) && !document.documentElement.classList.contains("recarga"); if (suFoto) PRIORITARIAS = 0;
  const falloFicha = cargada && info === null;       // N9.99: el fichero no llegó (sin red): no es «sin MusicBrainz»
  const sinDisc = cargada && !falloFicha && !homonimos.some(a => (a.discografia || []).length);      // N9.88 (A3): sin discografía que enseñar
  const sinMbid = sinDisc && !homonimos.length;       // N9.478: «no está identificado» solo si de verdad no lo está
  const avisar = `<a class="avisar-error" href="${esc(urlAvisoArtista(nombre))}" target="_blank" rel="noopener">${t("artista.avisar_error")}</a>`;
  // Un solo orden, el mismo que en un disco (N9.641): quién es, sus discos, sus canciones, su historia, parecidos y, al final, los datos y de dónde salen
  const canciones = () => !dzA ? "" : parte("a-canciones", t("artista.canciones"), `<div class="reproductor"><button class="b-escuchar" id="aEscuchar">${t("artista.escuchar_aqui")}</button></div>`);
  const parecidos = () => !(cargada && info && info.parecidos?.length) ? "" : parte("a-parecidos", t("artista.parecidos"), `<div class="a-pares">${info.parecidos.map(x =>
      `<button class="a-par" data-inicial="${esc(inicialArtista(x.n))}" data-ir-artista="${esc(x.n)}">${x.dz && x.foto !== "" ? `<img ${fotosDz(x.dz, x.foto, [120, 264])} sizes="88px" alt="" width="88" height="88" loading="lazy" decoding="async" onerror="this.remove()">` : ""}<span class="a-par-nombre"${LE()}>${esc(x.n)}</span></button>`).join("")}</div>`);
  const entera = !estado.discoTipo ? "" : homonimos.length ? homonimos.map(a => (unico ? "" : lineaOrigen(a, true)) + htmlDiscografia(a, a.mbid)).join("") : cargada ? "" : esperaDiscos();      // mientras llega, el hueco es ya el de esta pantalla y no el de la página del artista
  if (entera) { pintarEntera(entera, nombre, main); return; }
  const yaEsta = cargada && homonimos.length < 2 ? fotoLista(fotosDe(fotoArtista({ dz: dzA, commons: unico?.commons }, nombre, ds))[0]) : "";
  let html = `<section class="artista-cab con-ambiente" data-seccion="artista"${tonoDe({ tono: ordenFama(lista.filter(d => d.portada))[0]?.tono, portada: dzA?.foto ? urlFotoDz(dzA.id, dzA.foto, 56) : ordenFama(lista.filter(d => d.portada))[0]?.portada }, true, yaEsta)}><div class="a-izq">${!cargada ? esperaFoto(nombre) : homonimos.length > 1 ? "" : fotoArtista({ dz: dzA, commons: unico?.commons }, nombre, ds)}
    <div class="a-titulo"><h1 class="a-nombre" tabindex="-1"${LE()}>${esc(nombre)}</h1>
    ${!cargada ? `<p class="a-origen a-cargando" aria-busy="true"><span class="sr">${t("artista.cargando_ficha")}</span></p>`
      : unico ? lineaOrigen(unico, true) : homonimos.length > 1 ? `<p class="a-origen">${t("artista.homonimos", { n: homonimos.length })}</p>` : ""}</div>
    ${falloFicha && !ds.length ? "" : datosPagina([dato("cara_a", FMT.num.format(ds.length)), dato("nota", media != null && nota1(media)), !cargada ? `<div aria-hidden="true"><dt>&nbsp;</dt><dd>&nbsp;</dd></div>` : dzA?.fans > 0 ? dato("fans", `<span class="a-fans" title="${esc(t("artista.fans_tip"))}">${FMT.num.format(dzA.fans)}</span>`) : unico?.lb > 0 ? dato("oyentes", FMT.num.format(unico.lb)) : dato("sello", esc(sellos[0] || ""))])}
    <div class="a-acciones f-acciones">${botonSeguir(nombre, "seguirArtista")}
      <button class="b-compartir" id="aCompartir">${t("ficha.compartir")}</button></div></div></section>
    <nav class="saltos" aria-label="${esc(t("salto.ir"))}"></nav>`;
  // Mensajes 506 y 547: los discos que tenemos, primero y en un solo bloque (también los que aún no han salido, que son los más recientes); detrás, `disc`: el botón de su discografía entera
  let vistas = botonesVista();      // en el primer bloque, y escritos aquí: puestos después (colocarBotonesVista) no se marcaba el elegido
  const bloque = (lista2, clave, disc = "") => {
    const l = [...lista2].sort(ordenDiscosArtista), botones = l.length ? vistas : ""; if (l.length) vistas = "";
    return (l.length ? `<section class="semana" data-seccion="${clave}-discos"><h2 class="barra-lista"><span>${t("artista.en_cara_a")} <small>${l.length}</small></span>${l.length >= 6 ? `<label class="orden-vista"><span>${t("dorden.cara_a")}</span><select data-artista-orden>${["fecha", "nota", "destacados"].map(k =>
        `<option value="${k}"${k === (estado.artistaOrden || "fecha") ? " selected" : ""}>${t("aorden." + k)}</option>`).join("")}</select></label>` : ""}${botones}</h2>
      <div class="rejilla">${l.map(d => tarjeta(d)).join("")}</div>${disc}</section>` : disc);
  };
  if (homonimos.length > 1) {        // cada homónimo con su origen, su foto, sus discos y su discografía
    const usados = new Set();
    homonimos.forEach((a, i) => {
      const suyos = ds.filter(d => a.discos.includes(d.id)); suyos.forEach(d => usados.add(d.id));
      html += `<div class="homonimo" data-seccion="homonimo">${fotoArtista(a, nombre, suyos)}<h2 class="h-nombre">${esc(nombre)}</h2>
        ${lineaOrigen(a, true)}${a.dz && a.dz.fans > 0 || a.lb > 0 ? `<p class="a-datos">${(fansArtista(a.dz) + oyentesArtista(a)).replace(/^ · /, "")}</p>` : ""}${bloque(suyos, "artista", botonDiscografia(a))}${fichaArtista(a)}${redArtista(a)}${enlacesArtista(a)}</div>`;
    });
    const otros = ds.filter(d => !usados.has(d.id));
    if (otros.length) html += `<div class="homonimo"><h2 class="h-nombre">${t("artista.otros_mismo_nombre")}</h2>${bloque(otros, "artista")}</div>`;
  } else if (!ds.length && !cargada) html += esperaDiscos();
  else html += bloque(ds, "artista", unico ? botonDiscografia(unico) : "") + canciones() + (unico ? fichaArtista(unico) : "");      // los que ya se saben, desde el primer momento; lo que llega después se pone debajo
  html += `${sinMbid ? `<p class="aviso a-sin-mb" data-seccion="a-sin-mb">${t("artista.sin_mbid")} <a href="https://musicbrainz.org/search?type=artist&query=${enc(nombre)}" target="_blank" rel="noopener">${t("artista.buscar_mb")}</a></p>` : ""}
    ${sinDisc && !sinMbid ? `<p class="aviso" data-seccion="a-sin-disc">${t("artista.sin_discografia")}</p>` : ""}
    ${falloFicha ? `<p class="aviso a-sin-mb" data-seccion="a-ficha-error" role="status">${t("artista.ficha_error")} <button class="chip chip-sm" data-reintentar-ficha>${t("estado.reintentar")}</button></p>` : ""}`
    + parecidos() + (cargada ? parte("a-datos", t("artista.en_datos"), resumenArtista(ds, unico)) : "")
    + (redArtista(unico) ? parte("a-red", t("artista.en_la_red"), redArtista(unico)) : "")
    + parte("a-fuentes", t("ficha.fuentes"), otrasWebs(nombre, dzA) + (homonimos.length || info?.parecidos?.length ? `<p class="aviso">${t("artista.fuentes_txt")}${unico?.commons ? ` ${t("artista.foto_commons")} <a href="${esc(paginaCommons(unico.commons))}" target="_blank" rel="noopener">Wikimedia Commons</a>.` : ""}</p>` : "") + enlacesArtista(unico, avisar));      // al final, como el «Submit corrections» de AllMusic (N9.567)
  const clave = `${LANG} ${claveArtista(nombre)}`, cab = $(".artista-cab", main), sigue = cab?.dataset.de === clave, previa = !yaEsta && (!cargada || homonimos.length < 2) ? sigue && $(".a-previa", cab) || portadaPrevia(nombre, ds) : null;
  if (!sigue) main.innerHTML = "";
  ponerPartes(main, html); $(".artista-cab", main).dataset.de = clave; cubrirFoto(main, previa); soloLoQueSeVe(main);
  ponerSaltos(main, homonimos.length > 1 ? [] : [["[data-seccion=artista-discos]", t("artista.en_cara_a")], ["[data-seccion=a-canciones]", t("ficha.canciones")], ["[data-seccion=a-bio]", t(unico?.bio ? "salto.bio" : "artista.sobre")],
    ["[data-seccion=a-miembros]", t("artista.miembros")], ["[data-seccion=a-parecidos]", t("salto.parecidos")]]);
  if (cargada) anunciar(main.querySelector(".vacio-disco") ? main.querySelector(".vacio-disco").textContent.trim() : t("artista.n_cara_a", { n: ds.length }) + (estado.discoQ || estado.discoTipo ? " · " + [...main.querySelectorAll("[data-disco-n]")].map(e => e.textContent).join(" + ") : ""));
  if (FOCO_NOMBRE) { FOCO_NOMBRE = false; const h = $(".a-nombre", main); if (h) h.focus({ preventScroll: true }); }
  const aEsc = $("#aEscuchar", main);       // N9.36: reproductor de Deezer con las canciones más escuchadas del artista (se carga al pulsar)
  if (aEsc) aEsc.onclick = () => { aEsc.outerHTML = `<iframe title="${esc(t("artista.reproductor"))}" src="https://widget.deezer.com/widget/auto/artist/${enc(dzA.id)}/top_tracks" allow="encrypted-media; clipboard-write"></iframe>`; };
  enlazarDiscografia(main);
  $("#aCompartir", main).onclick = () => compartir(nombre, nombre, urlArtistaEstatica(nombre));   // N9.33 / N9.97: la página estática a/<clave>.html (título y vista previa propios; ella pasa a ?artista=)
  main.querySelectorAll("[data-reintentar-ficha]").forEach(b => { b.onclick = () => { const k = claveArtista(nombre); CLIENTE.removeQueries({ queryKey: [urlArtista(k)], exact: true }); ARTISTA_PROBADO.delete(k); conFoco(actualizar); }; });
  main.querySelectorAll("[data-artista-orden]").forEach(x => { x.onchange = () => { estado.artistaOrden = x.value; conFoco(pintar); }; });
  main.querySelectorAll("[data-filtro-sub]").forEach(b => { b.onclick = () => {
    nuevoPaso(); Object.assign(estado, IR.sub(b.dataset.filtroSub)); mostrar(); }; });
}
// los controles de la discografía entera
function enlazarDiscografia(main) {
  const repintar = () => { escribirURL(); conFoco(pintar); };      // N9.88 (A1/A11): el foco vuelve al control y la dirección guarda el filtro
  main.querySelectorAll("[data-disco-tipo]").forEach(b => { b.onclick = () => { estado.discoTipo = b.dataset.discoTipo; repintar(); }; });
  main.querySelectorAll("[data-disco-q]").forEach(i => { i.oninput = () => { estado.discoQ = i.value; escribirURL(); pintar();
    const n = main.querySelector("[data-disco-q]"); if (n) { n.focus(); n.setSelectionRange(n.value.length, n.value.length); } }; });
  main.querySelectorAll("[data-disco-orden]").forEach(s => { s.onchange = () => { estado.discoOrden = s.value; repintar(); }; });
  main.querySelectorAll("[data-discografia]").forEach(b => { b.onclick = () => { estado.discografiaEntera = `${estado.discografiaEntera || ""} ${b.dataset.discografia}`; repintar(); }; });
  main.querySelectorAll("[data-disco-limpiar]").forEach(b => { b.onclick = () => { estado.discoQ = ""; estado.discoTipo = "todos"; escribirURL(); pintar(); const c = $("[data-disco-tipo][aria-pressed=true]", main); if (c) c.focus({ preventScroll: true }); }; });
}
// La discografía entera (?dtipo=…) es su propia pantalla: «atrás» o el nombre vuelven al artista por donde iba
function pintarEntera(html, nombre, main) {
  main.innerHTML = `<div class="d-de"><h1 class="a-nombre" tabindex="-1"${LE()}><button class="enlace-filtro" data-ver-artista>${esc(nombre)}</button></h1></div>${html}`;
  $("[data-ver-artista]", main).onclick = () => { nuevoPaso(); Object.assign(estado, { discoTipo: "", discoQ: "", discografiaEntera: "" }); mostrar(); };
  if (!main.querySelector("[data-disco-n]")) return;
  anunciar(main.querySelector(".vacio-disco")?.textContent.trim() || `${t("artista.discografia")}: ${main.querySelector("[data-disco-n]").textContent}`);
  enlazarDiscografia(main);
}
