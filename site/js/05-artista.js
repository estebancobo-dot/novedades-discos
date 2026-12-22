"use strict";
// Artista: origen, discografía, enlaces y pintarArtista().
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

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
// N9.103-5.1: lo que el código ya recoge de cada artista y la página no enseñaba. Cada bloque sale solo si hay dato (nunca un título vacío ni «sin datos»).
const anosRel = x => x.d && x.h ? (x.d === x.h ? x.d : `${x.d}–${x.h}`) : x.d ? `${x.d}–` : x.h ? `–${x.h}` : "";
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
  const url = typeof a.bio_url === "string" && /^https:\/\/([a-z-]+\.wikipedia|www\.discogs)\.(org|com)\//.test(a.bio_url) ? a.bio_url : "";
  const deDiscogs = url.includes("discogs.com");
  const h = [
    bio ? `<div class="a-bio" data-seccion="a-bio"><p>${esc(bio)}</p><p class="aviso">${esc(t("artista.bio_fuente"))}${url ? ` <a href="${esc(url)}" target="_blank" rel="noopener">${deDiscogs ? "Discogs" : "Wikipedia"}</a>` : " Wikipedia"}${deDiscogs ? "" : " · CC BY-SA 4.0"}</p></div>` : "",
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
function htmlDiscografia(a, id, ocultar = new Set()) {
  const todos = (a.discografia || []).filter(x => !x.id || !ocultar.has(x.id));      // N9.88 (A7): los que ya salen como tarjeta no se repiten
  if (!todos.length) return "";
  const hay = new Set(todos.map(claseDisco)), orden = estado.discoOrden || "nuevo";
  const q = norm(estado.discoQ || "");           // N9.37: buscador dentro de la discografía (solo si hay más de 12 discos)
  const tipo = TIPOS_DISCO.includes(estado.discoTipo) ? estado.discoTipo : q ? "todos" : tipoDefecto(todos);      // buscar por título mira en todos los tipos
  const ds = ordenarDiscografia((tipo === "todos" ? todos : todos.filter(x => claseDisco(x) === tipo)).filter(x => !q || norm(x.t).includes(q)), orden);
  const n = estado.discografiaEntera === id ? ds.length : 12;
  const filas = ds.filter((x, k) => k < n || x.id);          // los discos de Cara A siempre se ven, aunque pasen del 12
  const orden2 = `<label class="d-orden"><span>${t("dorden.discografia")}</span> <select data-disco-orden aria-label="${esc(t("dorden.discografia"))}">${["nuevo", "antiguo", "nota", "popular"].map(k =>
      `<option value="${k}"${k === orden ? " selected" : ""}>${t("dorden." + k)}</option>`).join("")}</select></label>`;
  const controles = hay.size > 1 || todos.length > 1 ? `<div class="d-controles"><div class="d-tipos">${orden2}<div class="chips" role="group" aria-label="${esc(t("artista.tipo_disco"))}">${TIPOS_DISCO.filter(k => k === "todos" || hay.has(k)).map(k =>
      `<button class="chip chip-sm${k === tipo ? " activo" : ""}" data-disco-tipo="${k}" aria-pressed="${k === tipo}">${t("dtipo." + k)} <span class="d-cuenta">${k === "todos" ? todos.length : todos.filter(x => claseDisco(x) === k).length}</span></button>`).join("")}</div></div>
    ${todos.length > 12 ? `<input type="search" class="d-buscar" data-disco-q placeholder="${esc(t("artista.buscar_disco"))}" aria-label="${esc(t("artista.buscar_disco"))}" value="${esc(estado.discoQ || "")}">` : ""}</div>` : "";
  const vacio = !ds.length ? `<p class="vacio-disco" role="status">${t("artista.disco_nada", { q: estado.discoQ || t("dtipo." + tipo) })} <button class="chip chip-sm" data-disco-limpiar>${t("filtros.quitar_todo")}</button></p>` : "";
  return `<section class="bloque" data-seccion="discografia"><h2><span>${t("artista.discografia")}</span><span data-disco-n>${ds.length}</span></h2>
    ${controles}${vacio}
    <ol class="discografia">${filas.map(x => { const d = x.id ? POR_ID[x.id] : null;       // N4.5: portada, año, reseñas y nota (solo de los discos que tenemos)
      // N9.554: portadas grandes en cuadrícula, como en los listados (antes filas de 64 px). La de un disco que no es nuestro se pide a Cover Art Archive al acercarse a ella (N9.531)
      const cara = d && d.portada ? d : x.rg ? { id: "", portada: expandirPortada("caa:" + x.rg) } : {};
      return `<li class="${x.id ? "nuestro" : ""}" data-clase="${claseDisco(x)}"${x.id ? ` data-id="${esc(x.id)}"` : ""}><span class="t-img"><span class="portada d-port">${portadaHTML(cara, false, tamanosVista())}</span><span class="d-nota">${d ? cajaNota(d) : ""}</span></span>
      <span class="d-cuerpo">${x.id ? `<button class="enlace-filtro abre-ficha" data-id="${esc(x.id)}">${esc(x.t)}</button>` : x.rg ? `<a class="d-titulo d-ext" href="https://musicbrainz.org/release-group/${enc(x.rg)}" target="_blank" rel="noopener" aria-label="${esc(t("artista.ext_mb", { titulo: x.t }))}">${esc(x.t)}</a>` : `<span class="d-titulo">${esc(x.t)}</span>`}
      <small><span class="d-anio">${x.a || "—"}</span> · <span class="d-tipo">${tipoDisco(x)}</span></small>
      ${d && d.n_resenas ? `<small class="d-resenas">${t("resenas.n", { n: d.n_resenas })}</small>` : ""}
      ${d && d.listas?.length ? `<small class="d-listas">${t("d.en_listas", { n: d.listas.length })}</small>` : ""}</span></li>`; }).join("")}</ol>
    ${ds.length > filas.length ? `<button class="mas" data-discografia="${esc(id)}">${t("artista.discografia_entera", { n: ds.length })}</button>` : ""}
    ${lineaActividad(a)}${lineaTiempo(a)}<p class="aviso">${t("artista.fuente_mb")}${filas.some(x => x.id) ? " " + t("artista.leyenda_punto") : ""}</p></section>`;
}
// N9.508: mientras llega el fichero del artista se guarda el sitio de su foto y de su discografía. Antes salían tarjetas que luego desaparecían y volvían como lista
const esperaFoto = () => `<span class="a-foto a-foto-espera" aria-hidden="true"></span>`;
const esperaDiscos = () => `<section class="bloque" data-seccion="discografia-espera" aria-hidden="true"><h2><span>${t("artista.discografia")}</span></h2>
    <ol class="discografia">${`<li><span class="t-img"><span class="portada d-port"><span class="vacia"></span></span></span><span class="d-cuerpo"><span class="d-titulo">&nbsp;</span><small>&nbsp;</small></span></li>`.repeat(12)}</ol></section>`;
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
const inicialArtista = n => (String(n).trim().replace(/^the\s+/i, "").match(/[\p{L}\p{N}]/u)?.[0] || "?").toUpperCase();
const monogramaArtista = nombre => `<span class="a-mono" aria-hidden="true">${esc(inicialArtista(nombre))}</span>`;       // N9.99: sin foto (11 % de los artistas) o si no carga, la inicial en un círculo, nunca un hueco
// N9.531: la foto se pide directamente al servidor de imágenes de Deezer (`foto`: su identificador; "" = no tiene). Sin ese dato, por su API, que tarda 1 s más
const urlFotoDz = (id, foto, px) => foto ? `https://cdn-images.dzcdn.net/images/artist/${enc(foto)}/${px}x${px}-000000-80-0-0.jpg` : `https://api.deezer.com/artist/${enc(id)}/image?size=${px > 500 ? "xl" : px > 120 ? "big" : "medium"}`;
const fotosDz = (id, foto, lados) => `src="${urlFotoDz(id, foto, lados[0])}" srcset="${lados.map(px => `${urlFotoDz(id, foto, px)} ${px}w`).join(", ")}"`;
const fotoArtista = (dz, nombre) => dz && dz.foto !== "" ? `<a class="a-foto" href="https://www.deezer.com/artist/${enc(dz.id)}" target="_blank" rel="noopener" title="${esc(t("artista.foto_tip"))}"><img ${fotosDz(dz.id, dz.foto, [500, 1000])} sizes="(min-width: 900px) 420px, 100vw" alt="${esc(t("artista.foto_alt", { nombre }))}" width="500" height="500" fetchpriority="high" referrerpolicy="no-referrer" data-ini="${esc(inicialArtista(nombre))}" onerror="const q=this.parentElement;q.removeAttribute('href');q.removeAttribute('title');q.className='a-mono';q.setAttribute('aria-hidden','true');q.textContent=this.dataset.ini"></a>` : monogramaArtista(nombre);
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
  const sinDisc = cargada && !falloFicha && !homonimos.some(a => (a.discografia || []).length);      // N9.88 (A3): sin discografía que enseñar
  const sinMbid = sinDisc && !homonimos.length;       // N9.478: «no está identificado» solo si de verdad no lo está
  const avisar = `<a class="avisar-error" href="${esc(urlAvisoArtista(nombre))}" target="_blank" rel="noopener">${t("artista.avisar_error")}</a>`;
  const unaColumna = !matchMedia("(min-width: 900px)").matches;       // N9.501: en el móvil la biografía y los miembros van detrás de los discos (la cabecera ocupaba 766 px y los tapaba)
  const detalles = () => `<div class="a-der">${unaColumna ? "" : fichaArtista(unico)}${resumenArtista(ds, homonimos)}
    ${dzA ? `<div class="reproductor"><button class="b-escuchar" id="aEscuchar">${t("artista.escuchar_aqui")}</button></div>` : ""}</div>`;
  const parecidos = () => cargada && info && info.parecidos?.length ? `<div class="a-parecidos" data-seccion="a-parecidos"><p class="aviso">${t("artista.parecidos")}</p>
      <div class="a-pares">${info.parecidos.map(x => `<button class="a-par" data-inicial="${esc(inicialArtista(x.n))}" data-ir-artista="${esc(x.n)}">${x.dz && x.foto !== "" ? `<img ${fotosDz(x.dz, x.foto, [120, 264])} sizes="88px" alt="" width="88" height="88" loading="lazy" decoding="async" onerror="this.remove()">` : ""}<span class="a-par-nombre"${LE()}>${esc(x.n)}</span></button>`).join("")}</div>
      <p class="aviso">${t("artista.parecidos_fuente")}</p></div>` : "";
  let html = `<section class="artista-cab" data-seccion="artista"><div class="a-izq">${!cargada ? esperaFoto() : homonimos.length > 1 ? "" : fotoArtista(dzA, nombre)}
    <div class="a-titulo"><h1 class="a-nombre" tabindex="-1"${LE()}>${esc(nombre)}</h1>
    ${!cargada ? `<p class="a-origen a-cargando" aria-busy="true"><span class="sr">${t("artista.cargando_ficha")}</span></p>`
      : unico ? lineaOrigen(unico, true) : homonimos.length > 1 ? `<p class="a-origen">${t("artista.homonimos", { n: homonimos.length })}</p>` : ""}</div>
    <p class="a-datos">${!cargada || (falloFicha && !ds.length) ? "&nbsp;" : `${t("artista.n_cara_a", { n: ds.length })}${media != null ? ` · ${t("artista.nota_media", { n: nota1(media) })}` : ""}${sellos.length ? `<span class="a-sello"> · ${esc(sellos.join(", "))}</span>` : ""}${fansArtista(dzA)}${oyentesArtista(unico)}`}</p>
    <div class="a-fila"><div class="a-acciones">${botonSeguir(nombre, "seguirArtista")}
      <button class="b-seguir b-compartir" id="aCompartir">${t("ficha.compartir")}</button></div>
    ${subs.length ? `<div class="chips">${subs.map(s => `<button class="chip chip-sm" data-filtro-sub="${esc(s)}">${esc(nombreSub(s))}</button>`).join("")}</div>` : ""}</div>
    ${unaColumna ? "" : enlacesArtista(unico, avisar)}</div>
    ${unaColumna ? "" : detalles()}</section>${unaColumna ? "" : parecidos()}
    ${sinMbid ? `<p class="aviso a-sin-mb" data-seccion="a-sin-mb">${t("artista.sin_mbid")} <a href="https://musicbrainz.org/search?type=artist&query=${enc(nombre)}" target="_blank" rel="noopener">${t("artista.buscar_mb")}</a></p>` : ""}
    ${sinDisc && !sinMbid ? `<p class="aviso" data-seccion="a-sin-disc">${t("artista.sin_discografia")}</p>` : ""}
    ${falloFicha ? `<p class="aviso a-sin-mb" data-seccion="a-ficha-error" role="status">${t("artista.ficha_error")} <button class="chip chip-sm" data-reintentar-ficha>${t("estado.reintentar")}</button></p>` : ""}`;
  // `disc`: la discografía va entre los próximos y los discos nuestros que no salen en ella (antes, dos directos tapaban los álbumes de Taylor Swift)
  const bloque = (titulo, lista2, clave, omitir = new Set(), disc = "") => {
    const prox = lista2.filter(d => d.fecha > HOY), publ = lista2.filter(d => d.fecha <= HOY && !omitir.has(d.id));      // N9.88 (A7): los de la discografía no se repiten
    let h = "";
    if (prox.length) h += `<section class="semana" data-seccion="${clave}-proximos"><h2><span>${titulo ? esc(titulo) + " · " : ""}${t("inicio.proximos")}</span><span>${prox.length}</span></h2>
      <div class="rejilla">${prox.reverse().map(tarjeta).join("")}</div></section>`;
    h += disc;
    if (publ.length) publ.sort(ordenDiscosArtista);
    if (publ.length) h += `<section class="semana" data-seccion="${clave}-discos"><h2><span>${titulo ? esc(titulo) + " · " : ""}${t(disc ? "artista.fuera_disc" : "artista.discos")}</span><span>${publ.length}</span></h2>
      ${publ.length >= 3 ? `<label class="d-orden a-orden">${t("dorden.cara_a")} <select data-artista-orden>${["fecha", "nota", "destacados"].map(k =>
        `<option value="${k}"${k === (estado.artistaOrden || "fecha") ? " selected" : ""}>${t("aorden." + k)}</option>`).join("")}</select></label>` : ""}
      <div class="rejilla">${publ.map(tarjeta).join("")}</div></section>`;
    return h;
  };
  const idsProx = lista2 => new Set(lista2.filter(d => d.fecha > HOY).map(d => d.id));
  const idsDisc = a => new Set((a.discografia || []).filter(x => x.id).map(x => x.id));
  // N9.529: los nuestros que no son del tipo con el que se abre la discografía (un directo, un EP) salen siempre, detrás de ella
  const deOtroTipo = (a, suyos) => { const prox = idsProx(suyos), l = (a.discografia || []).filter(x => !prox.has(x.id)), k = tipoDefecto(l), ids = new Set(l.filter(x => x.id && claseDisco(x) !== k).map(x => x.id));
    const ds2 = suyos.filter(d => ids.has(d.id)).sort(ordenDiscosArtista);
    return ds2.length ? `<section class="semana" data-seccion="artista-otros"><h2><span>${t("artista.otros_tipos")}</span><span>${ds2.length}</span></h2><div class="rejilla">${ds2.map(tarjeta).join("")}</div></section>` : ""; };
  if (homonimos.length > 1) {        // cada homónimo con su origen, su foto, sus discos y su discografía
    const usados = new Set();
    homonimos.forEach((a, i) => {
      const suyos = ds.filter(d => a.discos.includes(d.id)); suyos.forEach(d => usados.add(d.id));
      html += `<div class="homonimo" data-seccion="homonimo">${fotoArtista(a.dz, nombre)}<h2 class="h-nombre">${esc(nombre)} <small>${esc(lugarArtista(a) || t("artista.sin_origen"))}</small></h2>
        ${lineaOrigen(a, true)}${a.dz && a.dz.fans > 0 || a.lb > 0 ? `<p class="a-datos">${(fansArtista(a.dz) + oyentesArtista(a)).replace(/^ · /, "")}</p>` : ""}${fichaArtista(a)}${enlacesArtista(a)}${bloque("", suyos, "artista", idsDisc(a), htmlDiscografia(a, a.mbid, idsProx(suyos)) + deOtroTipo(a, suyos))}</div>`;
    });
    const otros = ds.filter(d => !usados.has(d.id));
    if (otros.length) html += `<div class="homonimo"><h2 class="h-nombre">${t("artista.otros_mismo_nombre")}</h2>${bloque("", otros, "artista")}</div>`;
  } else if (!cargada) html += esperaDiscos();
  else {
    html += bloque("", ds, "artista", unico ? idsDisc(unico) : new Set(), unico ? htmlDiscografia(unico, unico.mbid, idsProx(ds)) + deOtroTipo(unico, ds) : "");
    if (unico && unaColumna) html += fichaArtista(unico);
  }
  if (unaColumna) html += detalles() + parecidos();
  html += (unaColumna ? enlacesArtista(unico, avisar) : "") + otrasWebs(nombre, dzA);      // N9.99 y N9.567: al final de la página, como el «Submit corrections» de AllMusic (en la cabecera del móvil tapaban los discos)
  main.innerHTML = html; pintarMeses();
  if (cargada) anunciar(main.querySelector(".vacio-disco") ? main.querySelector(".vacio-disco").textContent.trim() : t("artista.n_cara_a", { n: ds.length }) + (estado.discoQ || estado.discoTipo ? " · " + [...main.querySelectorAll("[data-disco-n]")].map(e => e.textContent).join(" + ") : ""));
  if (FOCO_NOMBRE) { FOCO_NOMBRE = false; const h = $(".a-nombre", main); if (h) h.focus({ preventScroll: true }); }
  const aEsc = $("#aEscuchar", main);       // N9.36: reproductor de Deezer con las canciones más escuchadas del artista (se carga al pulsar)
  if (aEsc) aEsc.onclick = () => { aEsc.outerHTML = `<iframe title="${esc(t("artista.reproductor"))}" src="https://widget.deezer.com/widget/auto/artist/${enc(dzA.id)}/top_tracks" allow="encrypted-media; clipboard-write"></iframe>`; };
  $("#aCompartir", main).onclick = () => compartir(nombre, nombre, urlArtistaEstatica(nombre));   // N9.33 / N9.97: la página estática a/<clave>.html (título y vista previa propios; ella pasa a ?artista=)
  main.querySelectorAll("[data-reintentar-ficha]").forEach(b => { b.onclick = () => { const k = claveArtista(nombre); ARTISTAS.delete(k); ARTISTA_PROBADO.delete(k); conFoco(actualizar); }; });
  main.querySelectorAll("[data-artista-orden]").forEach(x => { x.onchange = () => { estado.artistaOrden = x.value; conFoco(pintar); }; });
  main.querySelectorAll("[data-filtro-sub]").forEach(b => { b.onclick = () => {
    nuevoPaso(); Object.assign(estado, sinFiltros(), { subs: new Set([b.dataset.filtroSub]), desde: "", hasta: "" }); actualizar(); window.scrollTo({ top: 0 }); }; });
  const repintar = () => { escribirURL(); conFoco(pintar); };      // N9.88 (A1/A11): el foco vuelve al control y la dirección guarda el filtro
  main.querySelectorAll("[data-disco-tipo]").forEach(b => { b.onclick = () => { estado.discoTipo = b.dataset.discoTipo; repintar(); }; });
  main.querySelectorAll("[data-disco-q]").forEach(i => { i.oninput = () => { estado.discoQ = i.value; escribirURL(); pintar();
    const n = main.querySelector("[data-disco-q]"); if (n) { n.focus(); n.setSelectionRange(n.value.length, n.value.length); } }; });
  main.querySelectorAll("[data-disco-orden]").forEach(s => { s.onchange = () => { estado.discoOrden = s.value; repintar(); }; });
  main.querySelectorAll("[data-discografia]").forEach(b => { b.onclick = () => { estado.discografiaEntera = b.dataset.discografia; repintar(); }; });
  main.querySelectorAll("[data-disco-limpiar]").forEach(b => { b.onclick = () => { estado.discoQ = ""; estado.discoTipo = ""; escribirURL(); pintar(); const c = $("[data-disco-tipo][aria-pressed=true]", main); if (c) c.focus({ preventScroll: true }); }; });
}
