// Funciona sin conexión. Código, textos y datos (data/*.json): se sirve lo guardado y se actualiza detrás (stale-while-revalidate, N9.74); el resto, red primero.
// N9.94 (F8): el «cascarón» (página, código, estilos, textos, iconos) se sirve al instante de lo guardado y se actualiza detrás (stale-while-revalidate):
// pasados los 10 min de caché de GitHub Pages la recarga ya no espera una ida y vuelta por archivo. index.html lleva js/<tema>.js?v=<hash> y styles.css?v=<hash>
// (scraper/web.py), así que una página guardada pide siempre los archivos con los que se publicó: nunca se mezclan versiones.
const VERSION = "v23";
// N9.106-C6 y N9.503: portadas propias (img/… y las AVIF de portadas-<año>, en el mismo dominio) «caché primero» en su propia caché, con tope (se descartan las más antiguas); sobreviven a las versiones del cascarón.
const PORTADAS = "portadas-v1", TOPE_PORTADAS = 3000, ES_FOTO = /\/(img|portadas-\d+\/p)\/.+\.(avif|webp|jpe?g|png)$/, ES_DATO = /\/data\/.+\.json$/;
// Las de Cover Art Archive (discos nuevos que aún no hemos copiado) también se guardan: cada una da tres saltos y al recargar se pedía otra vez; la pantalla entera la esperaba (0,9 s, 25-dic)
const DE_CAA = url => url.hostname === "coverartarchive.org" && /^\/release(-group)?\/[^/]+\/front/.test(url.pathname);
const pedirFoto = peticion => DE_CAA(new URL(peticion.url)) ? fetch(peticion.url, { mode: "cors", credentials: "omit" }).catch(() => fetch(peticion)) : fetch(peticion);
let GUARDADAS = 0;
async function quitarViejas(c) { const ks = await c.keys(); for (let i = 0; i < ks.length - TOPE_PORTADAS; i++) await c.delete(ks[i]); }
async function portadaPropia(e) {
  const c = await caches.open(PORTADAS), guardada = await c.match(e.request);
  if (guardada) return guardada;
  const r = await pedirFoto(e.request);
  if (r.status === 200) e.waitUntil(c.put(e.request, r.clone()).then(async () => {
    if (GUARDADAS++ % 50) return;          // N9.500: se limpia cada 50 fotos (con cada una frenaba las que esperaban) y en la primera de cada vez que el navegador despierta este programa
    await quitarViejas(c);
  }).catch(() => {}));
  return r;
}
const RECIENTE = 600000;
const CARCASA = ["manifest.webmanifest", "icono-192.png", "icono-512.png"];
// index.html pide «js/<tema>.js?v=<hash>» (N9.110: el código son varios scripts clásicos, antes un solo app.js) y «styles.css?v=<hash>»: se precachean con el hash REAL (el de la página que se acaba de bajar). Sin eso, la primera visita sin red
// no encontraba «app.js?v=…» y la web quedaba rota. Al guardar una versión nueva se borra la anterior del mismo archivo (la caché no crece con cada despliegue).
const textosDe = html => { const v = (html.match(/data-textos="([^"]*)"/) || [])[1] || ""; return ["i18n/es.json" + v, "i18n/en.json" + v]; };
async function instalar() {
  const c = await caches.open(VERSION), pagina = await fetch("./", { cache: "reload" }), html = pagina.ok ? await pagina.clone().text() : "";
  const lista = [...CARCASA];
  const scripts = [...html.matchAll(/js\/[\w-]+\.js\?v=[0-9a-f]+/g)].map(m => m[0]);
  lista.push(...(scripts.length ? scripts : ["js/00-tanstack-query.js", "js/01-base.js", "js/00c-tanstack-virtual.js", "js/02-portadas.js", "js/02b-lista.js", "js/03-listado.js", "js/04-vistas.js", "js/05-artista.js", "js/06-busqueda-datos.js", "js/07-ficha.js", "js/07b-destinos.js", "js/08-arranque.js", "js/09-novedades-artistas.js"]));
  lista.push(...textosDe(html));
  const css = html.match(/styles\.css\?v=[0-9a-f]+/); lista.push(css ? css[0] : "styles.css");
  if (pagina.ok && !pagina.redirected) await c.put(new Request(new URL("./", self.registration.scope).href), pagina);
  await c.addAll(lista.map(u => new Request(u, { cache: "reload" })));
}
// La página nueva se guarda después de lo que pide (js, estilos y textos con su versión): si no, tras publicar y sin conexión quedaba una página sin su código
async function guardarPagina(c, clave, r) {
  const html = await r.clone().text(), codigo = [...html.matchAll(/(?:js\/[\w-]+\.js|styles\.css)\?v=[0-9a-f]+/g)].map(m => m[0]);
  const suyos = [...new Set([...codigo, ...textosDe(html)].map(u => new URL(u, self.registration.scope).href))];
  await Promise.all(suyos.map(async u => { if (!await c.match(u)) await c.add(u); }));
  await c.put(clave, r); for (const u of suyos) await olvidarViejas(c, new URL(u));
}
async function olvidarViejas(c, url) {
  if (!url.search) return;
  for (const k of await c.keys()) { const u = new URL(k.url); if (u.pathname === url.pathname && u.search !== url.search) await c.delete(k); }
}
self.addEventListener("install", e => {
  // Mensaje 668: una foto nuestra guardada la da el navegador sin despertar este programa y, si no lo está, va directa a la red con la preferencia de la página. Pasando por aquí,
  // la que se mira esperaba detrás de las que se adelantan. La página dice después cuáles se han bajado («guardar»). Donde no exista `addRoutes`, como siempre: portadaPropia()
  if (e.addRoutes) e.waitUntil(Promise.resolve(e.addRoutes([{ condition: { requestMethod: "GET", requestDestination: "image", urlPattern: { pathname: "/portadas-*" } }, source: { cacheName: PORTADAS } }])).catch(() => {}));
  e.waitUntil(instalar().then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION && k !== PORTADAS).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
// Primera visita: la página manda lo que ya había bajado (fotos y datos) y se guarda sacándolo de la memoria del navegador, sin pedirlo otra vez
self.addEventListener("message", e => {
  if (!Array.isArray(e.data?.guardar)) return;
  e.waitUntil(Promise.all(e.data.guardar.map(async u => {
    const p = new URL(u).pathname, foto = ES_FOTO.test(p) || DE_CAA(new URL(u)); if (!foto && !ES_DATO.test(p)) return;
    const c = await caches.open(foto ? PORTADAS : VERSION); if (await c.match(u)) return;
    const r = await fetch(u, { cache: "force-cache" }); if (r.status === 200) await c.put(u, r);
  }).map(x => x.catch(() => {}))).then(async () => { if (e.data.guardar.some(u => ES_FOTO.test(u))) await quitarViejas(await caches.open(PORTADAS)); }));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method === "GET" && e.request.destination === "image" && DE_CAA(url)) { e.respondWith(portadaPropia(e)); return; }
  if (e.request.method !== "GET" || url.origin !== location.origin || url.pathname.endsWith("/version.json")) return;      // N9.632: la versión publicada se pregunta siempre a la red
  // Mensaje 506: hoja vacía que tarda aposta: mientras falta, el navegador deja en pantalla lo de antes de recargar (guion de index.html, que la quita al estar listo)
  if (url.pathname.endsWith("/espera.css")) { e.respondWith(new Promise(ok => setTimeout(() => ok(new Response("", { headers: { "content-type": "text/css", "cache-control": "no-store" } })), 1200))); return; }
  if (ES_FOTO.test(url.pathname) && e.request.destination === "image") { e.respondWith(portadaPropia(e)); return; }
  // N9.74/N9.94: el cascarón se sirve de lo guardado y se actualiza detrás. La página («./» o index.html) se busca sin la cadena de consulta (?lang=…, ?artista=…).
  const cascaron = /\/(i18n\/[a-z]+\.json|icono-\d+\.png|manifest\.webmanifest|js\/[\w-]+\.js|letras\/[\w-]+\.woff2|styles\.css)$/.test(url.pathname) || /\/(index\.html)?$/.test(url.pathname) && !/\/d\/|\/artista\//.test(url.pathname);
  if (cascaron) {
    const clave = /\/(index\.html)?$/.test(url.pathname) ? new Request(url.origin + url.pathname) : e.request;
    e.respondWith(caches.open(VERSION).then(c => c.match(clave).then(guardado => {
      const pagina = clave !== e.request, red = fetch(e.request).then(r => { if (r.ok && !r.redirected) { const copia = r.clone();
        e.waitUntil((pagina ? guardarPagina(c, clave, copia) : c.put(clave, copia).then(() => olvidarViejas(c, url))).catch(() => {})); } return r; });
      if (guardado) { e.waitUntil(red.catch(() => {})); return guardado; }
      return red.catch(() => c.match(clave));
    })));
    return;
  }
  // N9.74: los datos (data/*.json) también «stale-while-revalidate»: se pintan al instante de lo guardado y se actualizan detrás con una petición condicional
  // (ETag → 304, casi sin bytes); la lectura siguiente ya ve lo nuevo. Sin nada guardado (primera visita) se espera a la red como siempre. Solo se guarda un 200 completo (nunca 206 ni 404).
  if (ES_DATO.test(url.pathname)) {
    e.respondWith(caches.open(VERSION).then(c => c.match(e.request).then(guardado => {
      if (guardado && Date.now() - Date.parse(guardado.headers.get("date")) < RECIENTE) return guardado;      // mensaje 693: recién bajado, ni se pregunta (es lo que GitHub Pages dice que vale una copia)
      const red = fetch(e.request, { cache: "no-cache" }).then(r => { if (r.status === 200) { const copia = r.clone(); e.waitUntil(c.put(e.request, copia).then(() => olvidarViejas(c, url)).catch(() => {})); } return r; });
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
