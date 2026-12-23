// Funciona sin conexión. Código, textos y datos (data/*.json): se sirve lo guardado y se actualiza detrás (stale-while-revalidate, N9.74); el resto, red primero.
// N9.94 (F8): el «cascarón» (página, código, estilos, textos, iconos) se sirve al instante de lo guardado y se actualiza detrás (stale-while-revalidate):
// pasados los 10 min de caché de GitHub Pages la recarga ya no espera una ida y vuelta por archivo. index.html lleva js/<tema>.js?v=<hash> y styles.css?v=<hash>
// (scraper/web.py), así que una página guardada pide siempre los archivos con los que se publicó: nunca se mezclan versiones.
const VERSION = "v21";
// N9.106-C6 y N9.503: portadas propias (img/… y las AVIF de portadas-<año>, en el mismo dominio) «caché primero» en su propia caché, con tope de 1.200 (se descartan las más antiguas); sobreviven a las versiones del cascarón.
const PORTADAS = "portadas-v1", TOPE_PORTADAS = 1200;
let GUARDADAS = 0;
async function portadaPropia(e) {
  const c = await caches.open(PORTADAS), guardada = await c.match(e.request);
  if (guardada) return guardada;
  const r = await fetch(e.request);
  if (r.status === 200) e.waitUntil(c.put(e.request, r.clone()).then(async () => {
    if (++GUARDADAS % 50) return;          // N9.500: se cuenta y se limpia cada 50 fotos: hacerlo con cada una frenaba las que esperaban al bajar rápido
    const ks = await c.keys(); for (let i = 0; i < ks.length - TOPE_PORTADAS; i++) await c.delete(ks[i]);
  }));
  return r;
}
const CARCASA = ["manifest.webmanifest", "icono-192.png", "icono-512.png", "i18n/es.json", "i18n/en.json"];
// index.html pide «js/<tema>.js?v=<hash>» (N9.110: el código son varios scripts clásicos, antes un solo app.js) y «styles.css?v=<hash>»: se precachean con el hash REAL (el de la página que se acaba de bajar). Sin eso, la primera visita sin red
// no encontraba «app.js?v=…» y la web quedaba rota. Al guardar una versión nueva se borra la anterior del mismo archivo (la caché no crece con cada despliegue).
async function instalar() {
  const c = await caches.open(VERSION), pagina = await fetch("./", { cache: "reload" }), html = pagina.ok ? await pagina.clone().text() : "";
  const lista = [...CARCASA];
  const scripts = [...html.matchAll(/js\/[\w-]+\.js\?v=[0-9a-f]+/g)].map(m => m[0]);
  lista.push(...(scripts.length ? scripts : ["js/01-base.js", "js/02-portadas.js", "js/03-listado.js", "js/04-vistas.js", "js/05-artista.js", "js/06-busqueda-datos.js", "js/07-ficha.js", "js/08-arranque.js", "js/09-novedades-artistas.js"]));
  const css = html.match(/styles\.css\?v=[0-9a-f]+/); lista.push(css ? css[0] : "styles.css");
  if (pagina.ok && !pagina.redirected) await c.put(new Request(new URL("./", self.registration.scope).href), pagina);
  await c.addAll(lista.map(u => new Request(u, { cache: "reload" })));
}
async function olvidarViejas(c, url) {
  for (const k of await c.keys()) { const u = new URL(k.url); if (u.pathname === url.pathname && u.search !== url.search) await c.delete(k); }
}
self.addEventListener("install", e => {
  e.waitUntil(instalar().then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION && k !== PORTADAS).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || url.pathname.endsWith("/version.json")) return;      // N9.632: la versión publicada se pregunta siempre a la red
  // Mensaje 506: hoja vacía que tarda aposta: mientras falta, el navegador deja en pantalla lo de antes de recargar (guion de index.html, que la quita al estar listo)
  if (url.pathname.endsWith("/espera.css")) { e.respondWith(new Promise(ok => setTimeout(() => ok(new Response("", { headers: { "content-type": "text/css", "cache-control": "no-store" } })), 1200))); return; }
  if (/\/(img|portadas-\d+\/p)\/.+\.(avif|webp|jpe?g|png)$/.test(url.pathname) && e.request.destination === "image") { e.respondWith(portadaPropia(e)); return; }
  // N9.74/N9.94: el cascarón se sirve de lo guardado y se actualiza detrás. La página («./» o index.html) se busca sin la cadena de consulta (?lang=…, ?artista=…).
  const cascaron = /\/(i18n\/[a-z]+\.json|icono-\d+\.png|manifest\.webmanifest|js\/[\w-]+\.js|letras\/[\w-]+\.woff2|styles\.css)$/.test(url.pathname) || /\/(index\.html)?$/.test(url.pathname) && !/\/d\/|\/artista\//.test(url.pathname);
  if (cascaron) {
    const clave = /\/(index\.html)?$/.test(url.pathname) ? new Request(url.origin + url.pathname) : e.request;
    e.respondWith(caches.open(VERSION).then(c => c.match(clave).then(guardado => {
      const red = fetch(e.request).then(r => { if (r.ok && !r.redirected) { const copia = r.clone(); c.put(clave, copia).then(() => olvidarViejas(c, url)); } return r; });
      if (guardado) { e.waitUntil(red.catch(() => {})); return guardado; }
      return red.catch(() => c.match(clave));
    })));
    return;
  }
  // N9.74: los datos (data/*.json) también «stale-while-revalidate»: se pintan al instante de lo guardado y se actualizan detrás con una petición condicional
  // (ETag → 304, casi sin bytes); la lectura siguiente ya ve lo nuevo. Sin nada guardado (primera visita) se espera a la red como siempre. Solo se guarda un 200 completo (nunca 206 ni 404).
  if (/\/data\/.+\.json$/.test(url.pathname)) {
    e.respondWith(caches.open(VERSION).then(c => c.match(e.request).then(guardado => {
      const red = fetch(e.request, { cache: "no-cache" }).then(r => { if (r.status === 200) c.put(e.request, r.clone()).then(() => olvidarViejas(c, url)); return r; });
      if (guardado) { e.waitUntil(red.catch(() => {})); return guardado; }
      return red;
    })));
    return;
  }
  // resto: red primero; lo guardado solo se usa si no hay red. Solo se guarda una respuesta completa (200), nunca una parcial.
  e.respondWith(fetch(e.request).then(r => {
    if (r.status === 200) { const copia = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copia)); }
    return r;
  }).catch(() => caches.match(e.request)));
});
