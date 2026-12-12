// Funciona sin conexión. Los datos se piden primero a la red (así se ven siempre las novedades) y, si no hay red, se usa lo último guardado.
// N9.94 (F8): el «cascarón» (página, código, estilos, textos, iconos) se sirve al instante de lo guardado y se actualiza detrás (stale-while-revalidate):
// pasados los 10 min de caché de GitHub Pages la recarga ya no espera una ida y vuelta por archivo. index.html lleva app.js?v=<hash> y styles.css?v=<hash>
// (scraper/web.py), así que una página guardada pide siempre los archivos con los que se publicó: nunca se mezclan versiones.
const VERSION = "v13";
const CARCASA = ["./", "index.html", "app.js", "styles.css", "manifest.webmanifest", "icono-192.png", "icono-512.png", "i18n/es.json", "i18n/en.json"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CARCASA)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  // N9.74/N9.94: el cascarón se sirve de lo guardado y se actualiza detrás. La página («./» o index.html) se busca sin la cadena de consulta (?lang=…, ?artista=…).
  const cascaron = /\/(i18n\/[a-z]+\.json|icono-\d+\.png|manifest\.webmanifest|app\.js|styles\.css)$/.test(url.pathname) || /\/(index\.html)?$/.test(url.pathname) && !/\/d\/|\/artista\//.test(url.pathname);
  if (cascaron) {
    const clave = /\/(index\.html)?$/.test(url.pathname) ? new Request(url.origin + url.pathname) : e.request;
    e.respondWith(caches.open(VERSION).then(c => c.match(clave).then(guardado => {
      const red = fetch(e.request).then(r => { if (r.ok && !r.redirected) c.put(clave, r.clone()); return r; });
      if (guardado) { e.waitUntil(red.catch(() => {})); return guardado; }
      return red.catch(() => c.match(clave));
    })));
    return;
  }
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const copia = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copia)); }
    return r;
  }).catch(() => caches.match(e.request)));
});
