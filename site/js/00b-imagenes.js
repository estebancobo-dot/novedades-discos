// Las fotos de la web: de qué servicio es cada una y a qué tamaño se pide. Toda dirección de un servicio de fotos sale de esta tabla y no se escribe en ningún otro sitio
// (mensaje 695). Hace lo mismo que scraper/imagenes.py; que coincidan lo comprueba tests/vectores_web.test.cjs
const IMAGENES = {"propia":{"direccion":"https://estebancobo-dot.github.io/portadas-{repo}/p/{dos}/{id}-{lado}.avif","hosts":["estebancobo-dot.github.io"],"corta":"pa","base":400,"grande":800,"juego":{"400":400,"800":800},"patron":"^https://estebancobo-dot\\.github\\.io/portadas-(?<repo>\\d{4})/p/(?<dos>[0-9a-f]{2})/(?<id>[\\w-]+)-(?<lado>\\d+)\\.avif$"},"cover_art_archive":{"direccion":"https://coverartarchive.org/release-group/{id}/front-{lado}","hosts":["coverartarchive.org"],"corta":"caa","base":250,"grande":500,"nitida":1200,"juego":{"250":250,"500":500},"patron":"^https://coverartarchive\\.org/release-group/(?<id>[\\w-]+)/front-(?<lado>\\d+)$"},"bandcamp":{"direccion":"https://f{servidor}.bcbits.com/img/{id}_{lado}.{ext}","hosts":[".bcbits.com"],"base":2,"grande":16,"nitida":10,"juego":{"2":350,"16":700},"patron":"^https://f(?<servidor>\\d)\\.bcbits\\.com/img/(?<id>[\\w-]+)_(?<lado>\\d+)\\.(?<ext>jpg|png|webp)$"},"deezer":{"direccion":"https://cdn-images.dzcdn.net/images/{clase}/{id}/{lado}x{lado}-000000-80-0-0.{ext}","hosts":["cdn-images.dzcdn.net"],"corta":"dz","base":250,"grande":1000,"mini":56,"juego":{"250":250,"350":350,"500":500},"juego_grande":{"800":800,"1000":1000},"ext":"jpg","ext_juego":"webp","patron":"^https://cdn-images\\.dzcdn\\.net/images/(?<clase>cover|artist)/(?<id>[\\w-]+)/(?<lado>\\d+)x\\k<lado>-000000-80-0-0\\.(?<ext>jpg|png|webp)$"},"commons":{"direccion":"https://commons.wikimedia.org/wiki/Special:FilePath/{id}?width={lado}","pagina":"https://commons.wikimedia.org/wiki/File:{id}","base":500,"grande":1000,"juego":{"500":500,"1000":1000}}}, HOSTS_IMAGEN = ["estebancobo-dot.github.io", "cdn-images.dzcdn.net", "coverartarchive.org", ".bcbits.com"];      // de data/imagenes.yaml: python -m scraper.imagenes
for (const x of Object.values(IMAGENES)) if (x.patron) x.rx = new RegExp(x.patron);
function deImagen(u) {
  if (u) for (const o in IMAGENES) { const m = IMAGENES[o].rx?.exec(u); if (m) return { origen: o, ...m.groups }; }
  return null;
}
function urlImagen(origen, id, lado, x = {}, plantilla = "direccion") {
  const o = IMAGENES[origen], d = { clase: "cover", dos: id.slice(0, 2), ext: o.ext || "", ...x, id, lado: lado || o.base };
  return o[plantilla].replace(/\{(\w+)\}/g, (_, k) => d[k]);
}
// La misma foto a otro tamaño (un número, o «base», «grande», «nitida»…). La que no se conoce, tal cual
function conLado(u, lado, ext) {
  const { origen, id, lado: tenia, ...x } = deImagen(u) || {}; if (!origen) return u;
  return urlImagen(origen, id, typeof lado === "string" ? IMAGENES[origen][lado] || tenia : lado, ext ? { ...x, ext } : x);
}
// En los datos, una foto va abreviada: «pa:2026/<id>» (copia nuestra), «caa:<id>» (Cover Art Archive), «dz:<id>» (Deezer)
const CORTAS = Object.fromEntries(Object.entries(IMAGENES).filter(([, x]) => x.corta).map(([o, x]) => [x.corta, o]));
function expandirPortada(c) {
  const i = c ? c.indexOf(":") : -1, o = i > 0 && CORTAS[c.slice(0, i)]; if (!o) return c;
  const resto = c.slice(i + 1);
  return o === "propia" ? urlImagen(o, resto.slice(5), 0, { repo: resto.slice(0, 4) }) : urlImagen(o, resto);
}
// Nuestra copia de una portada de Cover Art Archive se llama como el disco en MusicBrainz (36 letras): con eso se sabe dónde está la original. Las demás se llaman con otra clave
const originalDe = (id, lado) => id.length === 36 ? urlImagen("cover_art_archive", id, IMAGENES.cover_art_archive[lado]) : null;
const deCasa = u => deImagen(u)?.origen === "propia", deCAA = u => u.startsWith(new URL(IMAGENES.cover_art_archive.direccion).origin), esDeezer = u => deImagen(u)?.origen === "deezer", esLigera = u => /^img\//.test(u || "") || !!deImagen(u);
// Nuestras portadas se conocen por su carpeta, igual que en sw.js: vale también cuando la web se prueba en otra dirección
const esCopiaPropia = u => /\/portadas-\d+\//.test(u);
// Solo se piden fotos de estos servidores o de esta web (N9.102-4.2): una de una revista sin copia llegó a pesar 836 KB; el disco sale con su hueco
function imagenPermitida(u) {
  if (!u || !/^https?:\/\//i.test(u)) return u || null;
  const o = /^[^/]*\/\/[^/?#]*/.exec(u)[0]; if (!PERMITIDOS.has(o)) PERMITIDOS.set(o, servidorPermitido(o));      // se mira una vez por servidor y no una por disco: con todo el catálogo son 45.000
  return PERMITIDOS.get(o) ? u : null;
}
const PERMITIDOS = new Map();
function servidorPermitido(o) {
  let h = ""; try { h = new URL(o).hostname.toLowerCase(); } catch (e) { return false; }
  return HOSTS_IMAGEN.some(x => x.startsWith(".") ? h.endsWith(x) : h === x);
}
// Mensaje 506: la foto nítida pesa el triple. Con mala conexión (lo dice el navegador) o con ahorro de datos, la de 400 px: medido a 1,6 Mb/s bajando deprisa, 1,9 s en lugar de 2,8
const redLenta = () => document.documentElement.classList.contains("red-lenta");      // se decide en index.html, una vez
// Los tamaños que puede pedir el navegador, cada uno con su ancho. `hasta`: donde la foto va a todo el ancho, los mayores de Deezer hasta ese (N9.686: en «Portadas grandes» un móvil
// necesita unos 995 px). Con mala conexión, uno menos de cada servicio (index.html hace lo mismo con las tarjetas ya escritas)
function srcsetPortada(u, lenta = redLenta(), hasta = 0) {
  const o = IMAGENES[deImagen(u)?.origen]; if (!o) return null;
  const l = [...Object.entries(o.juego), ...Object.entries(o.juego_grande || {}).filter(([, w]) => w <= hasta)].map(([k, w]) => [conLado(u, +k, o.ext_juego), w]);
  if (lenta && deCasa(u)) return null;
  if (lenta && [500, 800].includes(l.at(-1)[1])) l.pop();
  return l.map(([d, w]) => `${d} ${w}w`).join(", ");
}
const juegoPortada = (u, tamanos, lenta = redLenta()) => srcsetPortada(u, lenta, tamanos === TAMANOS_GRANDE ? (lenta ? 800 : 1000) : tamanos === TAMANOS_HEROE ? 800 : 0);
// La de la ficha (N9.95 y 19-dic): Deezer sirve 1.000 px y en webp pesa la mitad; con una pantalla normal bastan 600
const urlGrande = u => esDeezer(u) ? conLado(u, (window.devicePixelRatio || 1) >= 2 ? 1000 : 600, "webp") : u || "";
const fotoMini = u => conLado(u || "", "mini");      // para un fondo desenfocado
const fotoDeezer = (id, px) => urlImagen("deezer", id, px, { clase: "artist" });
const fotoCommons = (fichero, px) => urlImagen("commons", enc(fichero), px), paginaCommons = fichero => urlImagen("commons", enc(fichero), 0, {}, "pagina");
