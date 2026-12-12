// Funciona sin conexión: todo se pide primero a la red (así se ven siempre las
// novedades y los cambios de la web) y, si no hay red, se usa lo último guardado.
const VERSION = "v11";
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
  // N9.74 (stale-while-revalidate): textos, iconos y manifiesto casi no cambian: se sirven al instante de lo guardado y se actualizan detrás
  if (/\/(i18n\/[a-z]+\.json|icono-\d+\.png|manifest\.webmanifest)$/.test(url.pathname)) {
    e.respondWith(caches.open(VERSION).then(c => c.match(e.request).then(guardado => {
      const red = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; });
      return guardado || red;
    })));
    return;
  }
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const copia = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copia)); }
    return r;
  }).catch(() => caches.match(e.request)));
});
