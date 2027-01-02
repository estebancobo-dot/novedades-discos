"use strict";
// Estado <-> URL, filtrado, buscador y panel de filtros, y carga de datos por años / inicio / artista.
// Script clásico (no módulo): comparte el ámbito global con los demás de site/js/ (se cargan en este orden desde index.html); N9.110.

// ------------------------------------------------------------ la caché de datos
// Mensaje 693: todo `data/*.json` pasa por aquí. TanStack Query (00-tanstack-query.js) lo pide una vez, aunque lo quieran varios a la vez, y ya no vuelve a pedirlo mientras la web esté
// abierta; si falla la conexión, un segundo intento. Sustituye a nueve cachés hechas a mano, cada una con sus reglas. De una visita a otra lo guarda sw.js
const CLIENTE = new TanStackQuery.QueryClient({ defaultOptions: { queries: { staleTime: "static", gcTime: Infinity, networkMode: "always", structuralSharing: false,
  retry: (n, e) => !n && !e.estado && navigator.onLine, retryDelay: 400 } } });
async function bajar(u, vacio, priority = "auto") {      // `vacio`: lo que vale un fichero que no existe (404), si eso no es un fallo
  const r = await fetch(u, { priority }); if (r.status === 404 && vacio !== undefined) return vacio;
  if (!r.ok) throw Object.assign(new Error(r.status), { estado: r.status }); return r.json();
}
// `alLlegar`: qué se hace con ello una sola vez (lo que devuelva es lo que queda guardado); `leer`: otra manera de bajarlo
const pedirDatos = (u, { vacio, alLlegar, leer = () => bajar(u, vacio) } = {}) => CLIENTE.query({ queryKey: [u], queryFn: async () => { const x = await leer(); if (!alLlegar) return x ?? true; const r = alLlegar(x) ?? true; await ceder(); return r; } });
// Mezclar miles de discos y pintar la pantalla iban seguidos, en una sola tarea de un tercio de segundo en un móvil modesto, sin atender al dedo: entre lo uno y lo otro se deja paso
const ceder = () => window.scheduler?.yield ? scheduler.yield() : new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); r(); }; c.port2.postMessage(0); });
const tengo = u => CLIENTE.getQueryData([u]);

// ------------------------------------------------------------ estado <-> URL
function leerURL(de = location.search) {      // `de`: la dirección de una lista guardada (irSeccion)
  const p = new URLSearchParams(de.startsWith("?") ? de : "");
  estado.familia = p.get("familia") || "todas";
  estado.subs = new Set((p.get("sub") || p.get("genero") || "").split(",").filter(Boolean));       // N5.2: «?genero=» es un alias de «?sub=»
  estado.desde = p.get("desde") || "";
  estado.hasta = p.get("hasta") || "";
  estado.sello = p.get("sello") || "";
  estado.q = p.get("q") || "";
  estado.orden = p.get("orden") || "fecha";
  estado.destacados = p.get("dest") === "1";
  estado.milista = p.get("milista") === "1";
  estado.notaMin = +p.get("nmin") || 0;
  estado.conResenas = p.get("resenas") === "1";
  estado.misArtistas = p.get("mis") === "1";
  estado.artista = p.get("artista") || "";
  estado.pais = p.get("pais") || "";
  estado.medio = p.get("medio") || "";
  estado.anio = p.get("anio") || "";
  // N9.88 (A11): tipo, orden y búsqueda de la discografía del artista viven en la dirección
  estado.discoTipo = TIPOS_DISCO.includes(p.get("dtipo")) ? p.get("dtipo") : "";
  estado.discoOrden = ["antiguo", "nota", "popular"].includes(p.get("dorden")) ? p.get("dorden") : "nuevo";
  estado.discoQ = p.get("dq") || "";
  estado.periodo = ["mes", "semana", "listas"].includes(p.get("periodo")) ? p.get("periodo") : "anio";
  estado.lista = estado.periodo === "listas" && /^[\p{L}\p{N}_-]{1,90}$/u.test(p.get("lista") || "") ? p.get("lista") : ""; estado.listaClase = CLASES_LISTA.includes(p.get("clase")) ? p.get("clase") : "";
  estado.mesRanking = p.get("mes") || "";
  estado.unoPorArtista = p.get("uno") === "1";
  estado.vistaProx = p.get("prox") === "esperados" ? "esperados" : ""; estado.mesCal = p.get("cal") || ""; estado.diaCal = p.get("dia") || "";      // Próximos
  estado.lang = IDIOMAS.includes(p.get("lang")) ? p.get("lang") : "";
  estado.generos = ["1", "sellos"].includes(p.get("generos")) && p.get("generos");
}
function urlEstado() {
  const p = new URLSearchParams();
  if (estado.familia !== "todas") p.set("familia", estado.familia);
  if (estado.subs.size) p.set("sub", [...estado.subs].join(","));
  if (estado.desde) p.set("desde", estado.desde);
  if (estado.hasta) p.set("hasta", estado.hasta);
  if (estado.sello) p.set("sello", estado.sello);
  if (estado.q) p.set("q", estado.q);
  if (estado.orden !== "fecha") p.set("orden", estado.orden);
  if (estado.destacados) p.set("dest", "1");
  if (estado.milista) p.set("milista", "1");
  if (estado.notaMin) p.set("nmin", estado.notaMin);
  if (estado.conResenas) p.set("resenas", "1");
  if (estado.misArtistas) p.set("mis", "1");
  if (estado.artista) {
    p.set("artista", estado.artista);
    if (estado.discoTipo) p.set("dtipo", estado.discoTipo);
    if (estado.discoOrden && estado.discoOrden !== "nuevo") p.set("dorden", estado.discoOrden);
    if (estado.discoQ) p.set("dq", estado.discoQ);
  }
  if (estado.pais) p.set("pais", estado.pais);
  if (estado.medio) p.set("medio", estado.medio);
  if (estado.orden === "mejor" && estado.anio) p.set("anio", estado.anio);
  if (estado.orden === "mejor" && estado.periodo !== "anio") p.set("periodo", estado.periodo);
  if (estado.orden === "mejor" && estado.lista) p.set("lista", estado.lista); else if (estado.orden === "mejor" && estado.periodo !== "mes" && estado.listaClase) p.set("clase", estado.listaClase);
  if (estado.orden === "mejor" && estado.periodo === "mes" && estado.mesRanking) p.set("mes", estado.mesRanking);
  if (estado.orden === "mejor" && estado.unoPorArtista) p.set("uno", "1");
  if (estado.generos) p.set("generos", estado.generos);
  if (estado.orden === "calendario") for (const [k, v] of [["prox", estado.vistaProx], ["cal", estado.mesCal], ["dia", estado.diaCal]]) if (v) p.set(k, v);
  if (estado.lang) p.set("lang", LANG);           // el enlace con idioma lo conserva
  const qs = p.toString();
  return qs ? "?" + qs : location.pathname;
}

// ------------------------------------------------------------ filtrado
// N9.102-4.1: el texto normalizado del disco y de lo buscado se calculan una vez (antes, norm() por disco y por consulta: 213 ms de Intro a resultado con 13.000 discos y CPU ×4)
const ESPERA_BUSQUEDA_MS = 110;      // pausa tras la última letra antes de buscar (con todos los años ya cargados)
const NORMA = { q: null, palabras: [], artista: null, artistaN: "" };
const normArtista = d => d._na ??= norm(d.artista);
// Mensaje 694: lo que aún no ha salido no está en los listados ni en sus números; su sitio es «Próximos» y, señalado, donde se busca algo en concreto: un artista, un sello, una búsqueda, lo guardado
// o unas fechas futuras puestas a mano. El día que sale entra solo
const esFuturo = d => d.fecha > HOY;
const conFuturos = () => !!(estado.artista || estado.sello || estado.q || estado.milista) || estado.orden === "calendario" || estado.desde > HOY;
function pasa(d, ignorar = "", futuros = conFuturos()) {
  if (!futuros && esFuturo(d)) return false;
  if (estado.artista) { if (NORMA.artista !== estado.artista) { NORMA.artista = estado.artista; NORMA.artistaN = norm(estado.artista); } return normArtista(d) === NORMA.artistaN; }      // D1: página del artista (todos sus discos)
  if (estado.orden === "mejor") {             // en "lo mejor del año" manda el año, no el rango de fechas
    if (!d.fecha.startsWith(estado.anio)) return false;
    return pasaSinFechas(d, ignorar);
  }
  return pasaSinFechas(d, ignorar, true);
}
const losQuePasan = () => { const futuros = conFuturos(); return DATOS.discos.filter(d => pasa(d, "", futuros)); };      // se pregunta una vez y no una por disco
// N9.102-4.9: lo buscado casa por el principio de las palabras («land» no encuentra «Cleveland»): es lo que permite pedir solo el trozo del índice que hace falta
const LETRA = /[\p{L}\p{N}]/u;
function empiezaPalabra(texto, p) {
  if (!LETRA.test(p[0] || "")) return texto.includes(p);
  for (let i = texto.indexOf(p); i >= 0; i = texto.indexOf(p, i + 1)) if (i === 0 || !LETRA.test(texto[i - 1])) return true;
  return false;
}
const casaPalabras = (d, palabras) => { const texto = d._tx ??= norm(`${d.artista} ${d.titulo} ${d.sello || ""}`); return palabras.every(p => empiezaPalabra(texto, p)); };
function pasaSinFechas(d, ignorar = "", conFechas = false) {
  if (estado.milista && !MI_LISTA[d.id]) return false;
  if (estado.notaMin && (d.nota == null || d.nota < estado.notaMin)) return false;      // U3
  if (estado.conResenas && !d.n_resenas) return false;
  if (estado.misArtistas && !esMio(d)) return false;        // E5
  if (estado.pais && ignorar !== "pais" && d.pais !== estado.pais) return false;        // E4
  if (estado.medio && ignorar !== "medio" && !(d.medios || []).includes(idxMedio(estado.medio))) return false;        // N9.62
  if (estado.familia !== "todas" && !d.familias.includes(estado.familia)) return false;
  if (ignorar !== "subs" && estado.subs.size) {
    const ok = d.subgeneros.some(s => estado.subs.has(s)) || (estado.subs.has(SIN_SUB) && !d.subgeneros.length);
    if (!ok) return false;
  }
  if (estado.destacados && !d.destacado) return false;
  if (conFechas && !estado.milista) {
    if (estado.desde && d.fecha < estado.desde) return false;
    if (estado.hasta && d.fecha > estado.hasta) return false;
  }
  if (estado.sello && (!d.sello || claveSello(d.sello) !== claveSello(estado.sello))) return false;
  if (estado.q) {               // todas las palabras, en cualquier orden ("price margo" → Margo Price)
    if (NORMA.q !== estado.q) { NORMA.q = estado.q; NORMA.palabras = norm(estado.q).split(/\s+/).filter(Boolean); }
    if (!casaPalabras(d, NORMA.palabras)) return false;
  }
  return true;
}

// U4: buscar un subgénero por su nombre (o su clave) dentro del panel: se ocultan los demás y los grupos vacíos
function filtrarSubs() {
  const q = norm($("#buscaSub").value.trim()), caja = $("#subgeneros");
  caja.querySelectorAll(".chip-grupo").forEach(c => { const b = c.querySelector("[data-s]");
    c.hidden = !!q && !norm(b.textContent).includes(q) && !norm(b.dataset.s).includes(q); });
  caja.querySelectorAll(".grupo").forEach(g => { g.hidden = !!q && !g.querySelector(".chip-grupo:not([hidden])"); });
  caja.querySelectorAll(".fam-titulo").forEach(f => { let x = f.nextElementSibling, alguno = false;
    while (x && !x.classList.contains("fam-titulo")) { if (x.classList.contains("grupo") && !x.hidden) alguno = true; x = x.nextElementSibling; }
    f.hidden = !!q && !alguno; });
  $("#subNada").hidden = !q || !!caja.querySelector(".chip-grupo:not([hidden])");
}

// N9.491: los nombres de artistas (del más al menos conocido) y sellos están en data/nombres.json, que se pide al tocar el buscador; los títulos, en
// data/titulos.json, solo cuando lo escrito no aparece en ningún sitio (una errata). Ninguna búsqueda baja ya los años enteros por eso (eran 1,7 MB).
let NOMBRES = null, TITULOS = null;
const PARECIDOS = new Map();                    // búsqueda normalizada → [{ a } | { s } | { d }]: lo más parecido, ya calculado
const filaNombre = x => { const [nombre, n] = typeof x === "string" ? [x, 1] : x; return { nombre, n, t: norm(nombre) }; };      // con un solo disco, el fichero trae solo el nombre
const cargarNombres = () => pedirDatos("data/nombres.json", { alLlegar: x => { NOMBRES = { a: x.a.map(filaNombre), s: x.s.map(filaNombre) }; } }).catch(() => {});      // sin él, los de los discos ya cargados
// N9.563: canciones con una palabra que empieza así: [título, id del disco, artista], la más oída primero (data/canciones/<clave>.json, unos 15 KB)
const urlCanciones = q => `data/canciones/${claveBuscar(q)}.json`;
function cargarCanciones(q) {
  if (!claveBuscar(q) || !DATOS.buscar.canciones) return Promise.resolve();
  return pedirDatos(urlCanciones(q), { vacio: [], alLlegar: x => x.map(([c, id, a]) => ({ c, id, a, t: norm(c), ta: norm(a) })) }).catch(() => {});      // sin él, se busca sin canciones
}
function cancionesDe(q, maximo) {
  const l = tengo(urlCanciones(q)), palabras = q.split(" "); if (!Array.isArray(l) || q.length < 3) return [];
  const res = [];
  for (const x of l) { let r = rango(x.t, q, palabras); if (r === 9 && palabras.length > 1 && palabras.some(p => empiezaPalabra(x.t, p)) && palabras.every(p => empiezaPalabra(x.t, p) || empiezaPalabra(x.ta, p))) r = 3; if (r < 9) res.push({ x, r }); }
  return res.sort((a, b) => a.r - b.r).slice(0, maximo);      // (a igualdad, el orden del fichero: la más oída)
}
const cargarTitulos = () => pedirDatos("data/titulos.json", { alLlegar: x => { TITULOS = x.map(t => ({ t })); } }).catch(() => {});
function nombresDe() {
  if (NOMBRES) return NOMBRES;
  const cuenta = campo => { const m = new Map(); for (const d of DATOS.discos) if (d[campo]) m.set(d[campo], (m.get(d[campo]) || 0) + 1); return [...m].sort((x, y) => y[1] - x[1]).map(filaNombre); };
  return { a: cuenta("artista"), s: cuenta("sello") };
}
const limpiaBusqueda = texto => norm(texto).trim().replace(/\s+/g, " ");
const sinArticulo = x => x.replace(/^(the|a|an) /, "");
// 0: es ese nombre («cure» y «the cure» valen igual); 1: empieza así; 2: cada palabra buscada empieza una suya; 9: no
function rango(t, q, palabras) {
  const corto = sinArticulo(t);
  if (t === q || corto === q) return 0;
  if (t.startsWith(q) || corto.startsWith(q)) return 1;
  return palabras.every(p => empiezaPalabra(t, p)) ? 2 : 9;
}
// los mejores de una lista ya ordenada por lo conocidos que son: «dylan» da antes a Bob Dylan que a un Dylan que casi nadie oye
function mejoresNombres(lista, q, maximo) {
  const palabras = q.split(" "), res = [];
  lista.forEach((x, i) => { const r = rango(x.t, q, palabras); if (r < 9) res.push({ x, r, i, p: r === 0 ? -1 : r === 1 ? i : i * 2 + 150 }); });
  return res.sort((a, b) => a.p - b.p || a.i - b.i).slice(0, maximo);
}
// letras de diferencia entre dos palabras (cambiar, quitar, añadir o cruzar dos seguidas); más de `maximo` da igual cuántas
function distancia(a, b, maximo) {
  if (Math.abs(a.length - b.length) > maximo) return maximo + 1;
  let antes = [], fila = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const nueva = [i]; let menor = i;
    for (let j = 1; j <= b.length; j++) {
      let v = Math.min(fila[j] + 1, nueva[j - 1] + 1, fila[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, antes[j - 2] + 1);
      nueva[j] = v; if (v < menor) menor = v;
    }
    if (menor > maximo) return maximo + 1;
    antes = fila; fila = nueva;
  }
  return fila[b.length];
}
const tolerancia = n => n < 4 ? 0 : n < 7 ? 1 : 2;
const sueltas = x => sinArticulo(x).replace(/[&+]/g, " and ").split(/[^\p{L}\p{N}]+/u).filter(Boolean);      // «mumford and sons» es Mumford & Sons
// los de menos letras de diferencia con lo buscado (juntos o palabra a palabra); a igualdad, el que tiene menos palabras de más y es más conocido
function conErratas(lista, q, maximo) {
  const palabras = sueltas(q), junto = palabras.join("");      // juntas, «acdc» es AC/DC
  let mejor = 3, res = [];
  if (junto.length < 4) return [];
  lista.forEach((x, i) => {
    x.palabras ??= sueltas(x.t); x.junto ??= x.palabras.join("");
    let dif = distancia(x.junto, junto, Math.min(mejor, tolerancia(junto.length))), sobran = 0;
    if (dif > tolerancia(junto.length) || dif > mejor) {
      dif = 0; sobran = Math.max(0, x.palabras.length - palabras.length);
      for (const p of palabras) { let m = 9; for (const w of x.palabras) { const tol = tolerancia(p.length), y = w.startsWith(p) ? 0 : distancia(w, p, tol); m = Math.min(m, y > tol ? 9 : y); if (!m) break; }
        dif += m; if (dif > mejor) return; }
    }
    if (dif < mejor) { mejor = dif; res = []; }
    res.push({ x, r: 5, i, p: i + sobran * 2000 });
  });
  return res.sort((a, b) => a.p - b.p).slice(0, maximo);
}
const discosConTitulo = ts => { const s = new Set(ts); return DATOS.discos.filter(d => s.has(d._nt ??= norm(d.titulo))).sort((a, b) => b.puntos - a.puntos); };
// lo más parecido a una búsqueda sin resultados; con lo que haya cargado (sin red)
function parecidosA(texto, maximo = 6) {
  const q = limpiaBusqueda(texto), hechos = PARECIDOS.get(q); if (hechos) return hechos;
  const cs = cancionesDe(q, maximo).filter(x => x.r < 9); if (cs.length) return cs.map(({ x }) => ({ c: x.c, id: x.id, a: x.a }));      // es una canción, no una errata
  const n = nombresDe(), a = conErratas(n.a, q, 3), s = conErratas(n.s, q, 2);
  const titulos = TITULOS || [...new Set(DATOS.discos.map(d => d._nt ??= norm(d.titulo)))].map(t => ({ t }));
  const ds = discosConTitulo(conErratas(titulos, q, 4).map(x => x.x.t));
  return [...a.map(x => ({ a: x.x.nombre, n: x.x.n })), ...ds.slice(0, 4).map(d => ({ d })), ...s.map(x => ({ s: x.x.nombre, n: x.x.n }))].slice(0, maximo);
}
// lo mismo, pidiendo antes los nombres, los títulos y el trozo de los discos que salgan
function cargarParecidos(texto) {
  const q = limpiaBusqueda(texto); if (PARECIDOS.has(q)) return Promise.resolve();
  return cargarCanciones(q).then(() => cancionesDe(q, 1).length ? PARECIDOS.set(q, parecidosA(texto)) : cargarErratas(texto, q));
}
function cargarErratas(texto, q) {
  return Promise.all([cargarNombres(), COMPLETO ? null : cargarTitulos()])
    .then(() => COMPLETO || !TITULOS ? null : Promise.all([...new Set(conErratas(TITULOS, q, 4).map(x => x.x.t).filter(claveBuscar))].map(cargarBuscar)))
    .then(() => { const r = parecidosA(texto); PARECIDOS.set(q, r); });
}
// U9 y N9.491: sugerencias mientras se escribe, en grupos (artistas, discos, canciones y sellos; teclado: flechas, Intro y Esc)
function sugerir(texto) {
  const ul = $("#sugerencias"), q = limpiaBusqueda(texto);
  if (q.length < 2) { cerrarSugerencias(); return; }
  const nombres = nombresDe(), palabras = q.split(" ");
  let arts = mejoresNombres(nombres.a, q, 4);
  let sellos = mejoresNombres(nombres.s, q, 6).filter(s => !arts.some(a => a.x.t === s.x.t)).slice(0, 2);      // quien se autoedita ya sale como artista
  const discos = [];
  for (const d of DATOS.discos) {
    let r = rango(d._nt ??= norm(d.titulo), q, palabras);
    if (r === 9 && palabras.every(p => empiezaPalabra(normArtista(d), p) || empiezaPalabra(d._nt, p))) r = 3;      // «cure songs»: el artista y el título, o los discos del artista
    if (r < 9) discos.push({ d, r });
  }
  discos.sort((a, b) => a.r - b.r || b.d.puntos - a.d.puntos || (a.d.fecha < b.d.fecha ? 1 : -1));
  const canciones = cancionesDe(q, 3);
  if (!arts.length && !sellos.length && !canciones.length && q.length >= 4) {          // errata: se comparan los nombres y, si tampoco, los títulos
    arts = conErratas(nombres.a, q, 3); sellos = conErratas(nombres.s, q, 1);
    if (!discos.length && !PARECIDOS.has(q)) { cargarParecidos(texto).then(() => { if ($("#q").value === texto && document.activeElement === $("#q")) sugerir(texto); }); if (!arts.length && !sellos.length) { cerrarSugerencias(); return; } }
    if (!discos.length) for (const x of PARECIDOS.get(q) || []) if (x.d) discos.push({ d: x.d, r: 5 });
  }
  const ds = discos.slice(0, Math.max(2, 8 - arts.length - sellos.length - canciones.length));
  if (!arts.length && !ds.length && !sellos.length && !canciones.length) { cerrarSugerencias(); return; }
  // qué grupo va primero: el que lleva el nombre exacto; si no, artistas, discos y sellos
  const a0 = arts[0], s0 = sellos[0], d0 = ds[0], c0 = canciones[0];
  const grupos = [
    ["artistas", a0 ? (a0.r === 0 ? 0 : a0.r === 1 || (a0.r === 2 && a0.i < 1500) ? 1 : a0.r === 2 ? 3 : 6) : 9, arts.map(({ x }) => [`data-artista="${esc(x.nombre)}"`, `<span class="s-nombre">${esc(x.nombre)}</span><small>${t("discos.n", { n: x.n })}</small>`])],
    ["discos", d0 ? (d0.r === 0 ? 2 : d0.r < 3 ? 4 : d0.r === 3 ? 5 : 8) : 9, ds.map(({ d }) => [`data-id="${esc(d.id)}"`, `<span class="portada s-cara">${portadaHTML(d, false, "40px")}</span><span class="s-nombre">${esc(d.titulo)}</span><small>${esc(d.artista)}</small>`])],
    ["canciones", c0 ? (c0.r === 0 ? 2.5 : c0.r < 3 ? 4.7 : 5.2) : 9, canciones.map(({ x }) => [`data-id="${esc(x.id)}" data-cancion`, `<span class="s-nombre">${esc(x.c)}</span><small>${esc(x.a)}</small>`])],
    ["sellos", s0 ? (s0.r === 0 && s0.x.n > 2 ? .5 : s0.r === 1 ? (s0.x.n >= 20 ? 2.2 : 4.5) : s0.r === 5 ? 7 : 5.5) : 9, sellos.map(({ x }) => [`data-sello="${esc(x.nombre)}"`, `<span class="s-nombre">${esc(x.nombre)}</span><small>${t("discos.n", { n: x.n })}</small>`])],
  ].filter(g => g[2].length).sort((x, y) => x[1] - y[1]);
  let i = 0;
  ul.innerHTML = grupos.map(([g, , filas]) => `<li class="s-grupo" role="presentation">${t("sug." + g)}</li>`
    + filas.map(([dato, dentro]) => `<li role="option" id="sug${i++}" aria-selected="false" ${dato}>${dentro}</li>`).join("")).join("");
  anunciar(t("sug.n", { n: i }));      // N9.471 (D5)
  ul.hidden = false; $("#q").setAttribute("aria-expanded", "true"); $("#q").removeAttribute("aria-activedescendant");
}
function cerrarSugerencias() {
  ULTIMO_AVISO = "";      // N9.471: la próxima lista de sugerencias vuelve a anunciarse aunque tenga el mismo número
  $("#sugerencias").hidden = true; $("#q").setAttribute("aria-expanded", "false"); $("#q").removeAttribute("aria-activedescendant");
}
let TEMP_Q = null;           // la búsqueda se lanza 200 ms después de dejar de escribir
function elegirSugerencia(li) {
  clearTimeout(TEMP_Q);        // elegir una sugerencia anula la búsqueda que estaba por lanzarse
  cerrarSugerencias();
  if (li.dataset.id) { abrirFicha(li.dataset.id); return; }
  SUSTITUYE_PASO = !!history.state?.busca;
  if (li.dataset.sello) { irSello(li.dataset.sello); return; }
  // un artista: su página, con todos sus discos (D1)
  $("#q").value = ""; irArtista(li.dataset.artista);
}

function irSello(nombre) {
  nuevoPaso(); $("#q").value = "";
  Object.assign(estado, IR.sello(nombre));
  mostrar();
}

// N9.614: cada línea plegada de Filtros dice lo que hay elegido en ella (como las hojas de IKEA o Airbnb)
function pintarLineas() {
  const rapido = rangosRapidos().find(([, d, h]) => estado.desde === d && estado.hasta === h), op = id => { const s = $(id); return s.value ? s.selectedOptions[0]?.textContent.replace(/\s*\(\d+\)$/, "") : ""; };
  const v = { orden: estado.orden === "mejor" || estado.orden === "calendario" ? "" : t("orden." + estado.orden),
    genero: [...estado.subs].map(s => s === SIN_SUB ? t("panel.sin_subgenero") : nombreSub(s)).join(", "),
    fechas: rapido ? t("rapido." + rapido[0]) : `${estado.desde ? fechaLarga(estado.desde) : "…"} – ${estado.hasta ? fechaLarga(estado.hasta) : "…"}`,
    nota: [estado.notaMin && estado.notaMin + "+", estado.destacados && t("cab.destacados"), estado.conResenas && t("panel.con_resenas"), estado.misArtistas && t("panel.mis_artistas")].filter(Boolean).join(", "),
    sello: estado.sello, pais: op("#fPais"), medio: op("#fMedio") };
  document.querySelectorAll("#panel [data-valor]").forEach(e => { const x = v[e.dataset.valor]; e.textContent = x || t("panel.cualquiera"); e.classList.toggle("elegido", !!x && e.dataset.valor !== "orden" && !(e.dataset.valor === "fechas" && rapido?.[0] === "todo")); });
}
// los avisos (RSS y calendario), en Ajustes de Mi música
function pintarSuscribir() {
  // suscripciones: la familia elegida (o todo) y, si hay un solo subgénero, el suyo
  const fam = estado.familia === "todas" ? "todo" : estado.familia;
  const nombreFam = fam === "todo" ? t("panel.todas_novedades") : tx(DATOS.familias[fam], "nombre");
  const base_url = new URL(".", location.href).href;
  // en otra pestaña: el navegador enseña el RSS como código, y en la misma se perdía la pantalla en la que se estaba
  $("#suscribir").innerHTML = `<a href="rss/${fam}.xml" target="_blank" rel="noopener">RSS · ${esc(nombreFam)}</a>
    <a href="${esc(base_url.replace(/^https?:/, "webcal:"))}cal/${fam}.ics">${esc(t("panel.proximos", { nombre: nombreFam }))}</a>`;
}
let PANEL_PIDE = "";
// El panel abierto se pone al día en su propia tarea, detrás de la lista, y una sola vez aunque lo pidan varios a la vez
let PANEL_PRONTO = false;
const repasarPanel = () => { if (PANEL_PRONTO) return; PANEL_PRONTO = true; ceder().then(() => { PANEL_PRONTO = false; if (!$("#panel").hidden) pintarPanel(); }); };
function pintarPanel() {
  // mensaje 672: con parte de los años sin bajar, el panel contaba solo lo que había («Ver 723 discos» de 2.530) y ahí se quedaba. Ahora no da un número hasta tenerlos todos
  const falta = estado.orden !== "mejor" && !enPortada() && necesitaCompleto(), pide = [urlEstado(), DATOS.discos.length].join("|");
  if (falta && PANEL_PIDE !== pide) { PANEL_PIDE = pide; Promise.all([sobraInicio() ? null : cargarInicio(), cargarNecesario()]).then(repasarPanel); }
  const contando = falta && PANEL_PIDE === pide;
  const portada = !COMPLETO && !!DATOS.cuentas && enPortada();      // N9.685: sin nada elegido, los números son los del catálogo, que ya vienen hechos
  const sinDiscos = !COMPLETO && (portada || soloSubs()) && cuentasGenero();      // N9.488: con solo subgéneros elegidos, las cuentas ya vienen hechas
  const base = sinDiscos ? [] : DATOS.discos.filter(d => pasa(d, "subs"));
  const cuenta = sinDiscos || {};
  for (const d of base) { for (const s of d.subgeneros) cuenta[s] = (cuenta[s] || 0) + 1; if (!d.subgeneros.length) cuenta[SIN_SUB] = (cuenta[SIN_SUB] || 0) + 1; }
  const chip = (id, nombre, desc) => `<span class="chip-grupo"><button class="chip" data-s="${id}" data-vacio="${cuenta[id] ? 0 : 1}" aria-pressed="${estado.subs.has(id)}">
      ${esc(nombre)}<small>${cuenta[id] || 0}</small></button>${desc ? `<button class="info" data-info="${id}" aria-label="${esc(t("panel.que_es", { nombre }))}"><i class="ico-i" aria-hidden="true">i</i></button>` : ""}</span>`;
  let html = `<p class="sub-desc nota-info" id="subInfo" hidden></p>`;
  for (const [fk, fam] of Object.entries(DATOS.familias)) {
    if (estado.familia !== "todas" && estado.familia !== fk) continue;
    if (estado.familia === "todas") html += `<p class="fam-titulo fam-${fk}">${esc(tx(fam, "nombre"))}</p>`;
    for (const g of fam.grupos) {
      html += `<div class="grupo"><h4>${esc(tx(g, "nombre"))}</h4><div class="chips">${g.subs.map(s => chip(s.id, tx(s, "nombre"), tx(s, "descripcion"))).join("")}</div></div>`;
    }
  }
  html += `<div class="grupo"><h4>${t("panel.otros")}</h4><div class="chips">${chip(SIN_SUB, t("panel.sin_subgenero"), "")}</div></div>`;
  pintarMeses();
  $("#subgeneros").innerHTML = html;
  filtrarSubs();
  $("#fDesde").value = estado.desde; $("#fHasta").value = estado.hasta; $("#fSello").value = estado.sello;
  document.querySelectorAll("#notaMin button").forEach(b => b.setAttribute("aria-pressed", (+b.dataset.nmin || 0) === estado.notaMin));
  $("#conResenas").checked = estado.conResenas;
  $("#misArtistas").checked = estado.misArtistas;
  $("#unoEnPanel").checked = estado.unoPorArtista; $("#unoEnPanel").closest("label").hidden = estado.orden !== "mejor";      // N9.611: en el móvil no cabía en la fila de «Lo mejor»
  pintarPaises(); pintarMedios(); pintarLineas();
  const nRes = portada ? publicados() : losQuePasan().length;
  $("#panel").classList.toggle("contando", contando); $("#aplicar").setAttribute("aria-busy", contando);
  $("#aplicar").innerHTML = esc(t("panel.ver", { n: nRes })).replace(FMT.num.format(nRes), m => `<span id="numResultados">${contando ? "…" : m}</span>`);
}

// ¿Hay algo que acote lo que se ve (búsqueda, familia, subgénero, sello, nota, país…)? Entonces se enseña una lista plana
function hayBusqueda() {
  return !!(estado.q || estado.familia !== "todas" || estado.subs.size || estado.sello || estado.notaMin || estado.conResenas
    || estado.misArtistas || estado.pais || estado.medio || estado.destacados
    || estado.hasta || estado.desde);      // X23: también un rango de fechas («Este año», «Todas las fechas»)
}

function contarFiltros() {
  const enTitulo = paginaActual()?.[0] || "";
  const n = estado.subs.size + (estado.sello ? 1 : 0) + (estado.hasta || estado.desde ? 1 : 0)
    + (estado.notaMin ? 1 : 0) + (estado.conResenas ? 1 : 0) + (estado.misArtistas ? 1 : 0) + (estado.pais ? 1 : 0) + (estado.medio ? 1 : 0)
    - (/^(sub:|sello)/.test(enTitulo) ? 1 : 0);      // el género o el sello de la página ya está en el título
  for (const id of ["#numFiltros", "#numFiltrosPagina"]) { const el = $(id); el.hidden = !n; el.textContent = n || ""; }
  const nl = Object.keys(MI_LISTA).length; for (const n of document.querySelectorAll(".contador-nav")) { n.textContent = nl || ""; n.hidden = !nl; }
  $("#btnDest").setAttribute("aria-pressed", estado.destacados);
  if (["fecha", "nota", "resenas", "fama", "artista"].includes(estado.orden)) $("#orden").value = estado.orden;
}

// U2: los filtros activos a la vista, como etiquetas con × (y "Quitar todo")
function pintarActivos() {
  const et = [];
  const etiqueta = (quitar, texto) => et.push(`<button class="chip chip-sm activo" data-quitar="${esc(quitar)}" aria-label="${esc(t("filtros.quitar", { nombre: texto }))}">${esc(texto)} <span aria-hidden="true">×</span></button>`);
  if (estado.artista || estado.generos) { const caja = $("#activos"); caja.innerHTML = ""; caja.hidden = true; return; }
  const enTitulo = paginaActual()?.[0];      // lo que ya dice la cabecera no se repite
  if (estado.q && enTitulo !== "q") etiqueta("q", `«${estado.q}»`);
  // N9.564: lo que ya se ve marcado encima (la pestaña del género, el botón de fecha, ★ Destacados) no se repite como etiqueta: la cabecera llegaba a media pantalla
  for (const s of estado.subs) if (enTitulo !== "sub:" + s) etiqueta("sub:" + s, s === SIN_SUB ? t("panel.sin_subgenero") : nombreSub(s));
  if (estado.sello && enTitulo !== "sello") etiqueta("sello", estado.sello);
  if (estado.notaMin) etiqueta("notaMin", t("filtros.nota", { n: estado.notaMin }));
  if (estado.conResenas) etiqueta("conResenas", t("panel.con_resenas"));
  if (estado.misArtistas) etiqueta("misArtistas", t("panel.mis_artistas"));
  if (estado.pais) etiqueta("pais", nombrePais(estado.pais));
  if (estado.medio) etiqueta("medio", t("filtros.medio", { n: (DATOS.medios || []).find(m => m.id === estado.medio)?.n || estado.medio }));
  const rapido = rangosRapidos().find(([, d, h]) => estado.desde === d && estado.hasta === h);
  if (estado.destacados && ($("#rapidos").hidden || EN_MOVIL.matches)) etiqueta("destacados", t("cab.destacados"));
  if (rapido && rapido[0] !== "todo" && !porDias() && ($("#rapidos").hidden || EN_MOVIL.matches || !RAPIDOS_ARRIBA.includes(rapido[0]))) etiqueta("fechas", t("rapido." + rapido[0]));
  if (!rapido && !porDias()) etiqueta("fechas", `${estado.desde ? fechaLarga(estado.desde) : "…"} – ${estado.hasta ? fechaLarga(estado.hasta) : "…"}`);
  // X11: «Quitar filtros» en cuanto hay alguno, el primero (a la vista sin desplazar la fila)
  if (et.length) et.unshift(`<button class="chip chip-sm quitar-todo" data-quitar="todo">${t("filtros.quitar_todo")}</button>`);
  const caja = $("#activos"); caja.innerHTML = et.join(""); caja.hidden = !et.length;
}

// ------------------------------------------------------------ índice por años (U10, P1)
// La portada usa el índice de inicio (data/inicio.json). Los demás discos están en un archivo por año
// (data/anio/AAAA.json) y se piden solo los años que necesita lo que se ve: así cargar otro año no hace la web
// más pesada para quien solo mira lo reciente.
let COMPLETO = false;
// N9.533: lo que no se ha podido bajar («2019», «inicio», «resto», «buscar», «mejores-2019»). Antes un solo fallo dejaba de pedir años toda la visita y las listas salían cortas sin decirlo.
// Un fallo cuenta como «ya mirado» (se pinta lo que hay, sin reintentar sin fin) y, si afecta a lo que se ve, sale el aviso con «Reintentar» (09-novedades-artistas.js)
const FALLOS = new Set();
function anotarFallo(k) { FALLOS.add(k); if (VISTAS.actual) VISTAS.actual.ok = false; setTimeout(avisarFallo, 0); }
const htmlFallo = (dato = "data-reintentar-carga") => `<div class="estado vacio-caja" data-seccion="fallo-carga"><p>${t("aviso.fallo")}</p><button class="chip" ${dato}>${t("estado.reintentar")}</button></div>`;
function faltaPorFallo() {
  if (!FALLOS.size || estado.artista || (estado.generos && DATOS.cuentas)) return false;      // (el artista tiene su propio aviso)
  if (enListas()) return ["", "-" + (estado.lista || claveSuma())].some(x => FALLOS.has(`listas-${estado.anio}${x}`));
  if (estado.sello && FALLOS.has(urlSello(estado.sello))) return true;
  if (COMPLETO) return false;
  if (!sobraInicio() && (FALLOS.has("inicio") || (FALLOS.has("resto") && pideResto()))) return true;
  if (bastaBuscar() || bastaTop() || bastaMias()) return false;
  return aniosNecesarios().some(a => FALLOS.has(a) && !anioTraido(a));
}
const AVISO_FALLO = { hay: false, cerrado: 0 };
function avisarFallo() {      // solo se repinta si cambia: la capa es un aviso para lectores de pantalla. Vive aquí y no en 09, que puede llegar después de pintar
  const f = faltaPorFallo() && !$("#contenido [data-seccion=fallo-carga]"); if (!FALLOS.size) AVISO_FALLO.cerrado = 0;
  if (f !== AVISO_FALLO.hay) { AVISO_FALLO.hay = f; if (typeof pintarAvisos === "function") pintarAvisos(); }
}
function reintentarCarga() {
  if (FALLOS.has("resto") && !COMPLETO) RESTO_PENDIENTE = true;
  if (FALLOS.has("inicio") && !COMPLETO) INICIO_PENDIENTE = true;
  FALLOS.clear(); TOP_FALLA.clear(); GENERO_FALLA = MES_FALLA = MIAS_FALLA = false;
  avisarFallo(); actualizar();
}
// N9.668: lo que se sabe por el resto del disco no viaja (scraper/web/portadas.py, `sin_lo_que_se_calcula`): su identificador y el año de su portada. Un año entero baja un 19 % menos
const idDe = d => `${claveEtiqueta(d.artista)}-${claveEtiqueta(d.titulo)}`.replace(/ /g, "-");
const completar = ds => { for (const d of ds) { d.id ??= idDe(d); if (d.portada?.[0] === "/") d.portada = "pa:" + d.fecha.slice(0, 4) + d.portada; } return ds; };
function normalizar(ds) {          // índice ligero (U6): portadas abreviadas y valores por defecto omitidos
  for (const d of ds) {
    d.portada = imagenPermitida(expandirPortada(d.portada)); d.portada_alt = imagenPermitida(expandirPortada(d.portada_alt));
    if (!d.portada && d.portada_alt) { d.portada = d.portada_alt; d.portada_alt = null; }       // la principal era de un host no permitido: la alternativa pasa a principal
    d.fecha_exacta ??= true; d.destacado ??= false; d.tipo ??= "álbum"; d.listas = (d.listas || []).map(l => DATOS.nombres_listas?.[l] ?? l); d.nota ??= null; d.sello ??= null; d.n_resenas ??= 0; d.n_notas ??= 0;
    d.familias ??= [...new Set(d.subgeneros.flatMap(s => SUB[s]?.familias || []))];      // solo faltan si son justo las de sus subgéneros (sin_familias, scraper/web/principal.py)
    d.fama ??= 0; d.interes = 1 + FAMA_CORTES.filter(c => d.fama >= c).length;     // puntos de 1 a 5 (R42)
  }
}
const todosLosAnios = () => Object.keys(DATOS.anios || {}).sort();
const urlAnio = a => `data/anio/${a}.json`, anioCargado = a => tengo(urlAnio(a)) === true;
// N9.96 (f): el JSON de un año (2,3–2,6 MB) se leía con r.json() en el hilo principal: 54–90 ms de una sola tarea. Ahora lo lee y analiza un Worker (otro hilo)
// y devuelve los discos en trozos de 250; cada trozo es una tarea corta del hilo principal. Sin Worker (o si falla) se lee como antes.
const TRABAJO_ANIO = "onmessage=async e=>{try{const r=await fetch(e.data,{priority:'low'});if(!r.ok)throw new Error(r.status);const ds=(await r.json()).discos;for(let i=0;i<ds.length;i+=250)postMessage({d:ds.slice(i,i+250)});postMessage({fin:1})}catch(x){postMessage({err:String(x&&x.message||x)})}}";
let URL_TRABAJO = null;
function leerAnio(a, alLlegar) {
  const u = urlAnio(a), directo = () => bajar(u, undefined, "low").then(x => alLlegar(x.discos));
  if (typeof Worker === "undefined" || typeof Blob === "undefined") return directo();
  return new Promise((ok, mal) => {
    let w, hecho = false;
    try { URL_TRABAJO ??= URL.createObjectURL(new Blob([TRABAJO_ANIO], { type: "text/javascript" })); w = new Worker(URL_TRABAJO); } catch (e) { return directo().then(ok, mal); }
    const acabar = f => { if (hecho) return; hecho = true; w.terminate(); f(); };
    w.onmessage = e => { try { if (e.data.err) acabar(() => directo().then(ok, mal)); else if (e.data.fin) acabar(ok); else alLlegar(e.data.d); } catch (x) { acabar(() => mal(x)); } };
    w.onerror = () => acabar(() => directo().then(ok, mal));
    w.postMessage(new URL(u, location.href).href);
  });
}
function cargarAnios(anios) {
  const faltan = anios.filter(a => !anioCargado(a) && !FALLOS.has(a));
  return Promise.all(faltan.map(a => pedirDatos(urlAnio(a), { leer: () => leerAnio(a, ds => {
      normalizar(completar(ds).filter(d => !POR_ID[d.id]));
      for (const d of ds) sumarDisco(d);   // se conservan los ya cargados
    }) }).then(() => {
      COMPLETO = todosLosAnios().every(anioCargado);
      if (COMPLETO) INICIO_PENDIENTE = RESTO_PENDIENTE = false;          // los años ya traen todos los discos del índice de inicio
    }, () => anotarFallo(a))));         // sin él, se sigue con lo que hay
}
// N9.482: «Lo mejor» de un año sin más filtros que la familia son 100 discos ya elegidos (data/top/<año>-<familia>.json, ~10 KB): no hace falta el año entero.
// Por mes, por semana, uno por artista, con otros filtros o con el panel abierto (cuenta todo el año) se pide el año, como siempre.
const TOP_FALLA = new Set(), urlTop = k => `data/top/${k}.json`;
const claveTop = () => estado.anio + "-" + estado.familia;
const bastaTop = () => estado.orden === "mejor" && !!DATOS.top_por_anio && !TOP_FALLA.has(claveTop()) && DATOS.mejores?.[estado.anio]?.tipo === "discos" && estado.periodo === "anio" && !estado.unoPorArtista
  && !estado.artista && !estado.q && !estado.sello && !estado.milista && !estado.notaMin && !estado.conResenas && !estado.misArtistas && !estado.pais && !estado.medio && !estado.subs.size
  && !estado.destacados && $("#panel").hidden;
function cargarTop(k) {
  return pedirDatos(urlTop(k), { alLlegar: ds => mezclarDiscos(ds, true) }).catch(() => { TOP_FALLA.add(k); });      // sin él, el camino de siempre
}
// N9.102-4.9: buscar pide data/buscar/<clave>.json (los discos con una palabra que empieza así; scraper/web/buscar.py) en vez de los años enteros (1,5 MB).
const urlBuscar = k => `data/buscar/${k}.json`;
function claveBuscar(q, corrientes = true) {      // la de la palabra más larga; las muy corrientes («the», «live»), solo si no hay otra; lo escrito en otro alfabeto, en un solo fichero (N9.703)
  const c = DATOS.buscar; if (!c) return "";
  let mejor = "", largo = 0, comun = "", largoComun = 0, otro = "";
  for (const p of norm(q).split(/\s+/)) {
    const m = p.match(/[\p{L}\p{N}]+/u); if (!m) continue;
    const k = m[0].slice(0, c.letras), entera = m[0].length >= c.letras || m.index + m[0].length < p.length;      // «ma» puede seguir («margo»); «r» en «r.e.m.», no
    if (!/^[a-z0-9]+$/.test(k)) { otro = c.otro || ""; continue; }
    if (!(entera || p === norm(q).trim())) continue;
    if (c.sin.includes(k)) { if (m[0].length > largoComun) { comun = k; largoComun = m[0].length; } } else if (m[0].length > largo) { mejor = k; largo = m[0].length; }
  }
  return mejor || otro || (corrientes ? comun : "");
}
function cargarBuscar(q) {
  const k = claveBuscar(q);
  if (COMPLETO || tengo(urlBuscar(k))) return Promise.resolve();
  if (!k) return cargarCompleto();
  return pedirDatos(urlBuscar(k), { vacio: [], alLlegar: ds => mezclarDiscos(ds, true) }).catch(() => { anotarFallo("buscar"); return cargarCompleto(); });      // sin él, el camino de siempre
}
const largoBuscado = q => Math.max(0, ...norm(q).split(/\s+/).map(p => p.length));
const hayCoincidencia = q => { const ps = norm(q).split(/\s+/).filter(Boolean); return DATOS.discos.some(d => casaPalabras(d, ps)); };
// N9.491: buscar y filtrar por un sello salen de su trozo; si nada casa, de lo más parecido (cargarParecidos). Los años enteros, solo si el trozo falla o no lo hay
const textoPedido = () => estado.q || estado.sello;
const bastaBuscar = () => !!textoPedido() && !COMPLETO && !FALLOS.has("buscar") && !estado.artista && !estado.generos && !estado.milista && !!claveBuscar(textoPedido());
const busquedaLista = () => !!tengo(urlBuscar(claveBuscar(textoPedido())))
  && (!estado.q || largoBuscado(estado.q) < DATOS.buscar.letras || hayCoincidencia(estado.q) || PARECIDOS.has(limpiaBusqueda(estado.q)));
const cargarBusqueda = () => { const q = estado.q; return Promise.all([cargarBuscar(textoPedido()), !q && estado.sello && cargarFichaSello(estado.sello)]).then(() => q && !COMPLETO && !hayCoincidencia(q) ? cargarParecidos(q) : undefined); };
// N9.488: un género (subgéneros elegidos o familia) pide sus propios ficheros por año (data/genero/<clave>-<año>.json; scraper/web/generos.py), no los años enteros
const urlGenero = (k, a) => `data/genero/${k}-${a}.json`; let GENERO_FALLA = false;
// Los recuentos vienen hechos con todo lo que hay en los ficheros (`cuentas`, `anios`, `meses`: por ellos se sabe qué bajar); lo que se enseña es sin lo anunciado (mensaje 694).
// Lo anunciado está entero en inicio.json; sin él, base.json trae `futuros`: { fecha: { clave de género o "": cuántos } }
let ANUNCIADOS = { de: null };      // se cuenta una vez mientras no cambien los datos: cada toque lo pedía tres veces
function anunciados() {
  const de = [HOY, DATOS, DATOS.futuros, DATOS.futuros ? 0 : DATOS.discos.length]; if (!ANUNCIADOS.de?.every((x, i) => x === de[i])) ANUNCIADOS = { de, r: contarAnunciados() };
  return ANUNCIADOS.r;
}
function contarAnunciados() {
  const r = {}, pon = (c, k, n) => { (r[c] ||= {})[k] = (r[c][k] || 0) + n; };
  const de = (f, cs) => { if (f > HOY) for (const [c, n] of cs) { pon(c, f.slice(0, 4), n); if (!c) pon("meses", f.slice(0, 7), n); } };
  if (DATOS.futuros) for (const [f, cs] of Object.entries(DATOS.futuros)) de(f, Object.entries(cs));
  else for (const d of DATOS.discos) if (esFuturo(d)) de(d.fecha, [["", 1], ...(d.subgeneros.length ? d.subgeneros : [SIN_SUB]).map(s => ["s-" + s, 1]), ...d.familias.map(f => ["f-" + f, 1])]);
  return r;
}
// { año o mes: discos ya publicados } de un género, de todo ("") o por meses ("meses")
function recuento(c, fut = anunciados()) { const n = c === "meses" ? DATOS.meses : c ? DATOS.cuentas[c] : DATOS.anios; return Object.fromEntries(Object.entries(n || {}).map(([k, x]) => [k, x - (fut[c]?.[k] || 0)]).filter(([, x]) => x > 0)); }
const sumar = x => Object.values(x).reduce((s, n) => s + n, 0);
const publicados = () => DATOS.anios ? sumar(recuento("")) : DATOS.discos.filter(d => !esFuturo(d)).length;
const cuentasGenero = () => { if (!DATOS.cuentas) return null; const fut = anunciados(); return Object.fromEntries(Object.keys(DATOS.cuentas).filter(k => k.startsWith("s-")).map(k => [k.slice(2), sumar(recuento(k, fut))])); };
const sinMasFiltros = () => !estado.q && !estado.artista && !estado.generos && !estado.sello && !estado.milista && !estado.notaMin && !estado.conResenas && !estado.misArtistas && !estado.pais && !estado.medio && !estado.destacados;
const soloSubs = () => !!DATOS.cuentas && estado.subs.size > 0 && estado.familia === "todas" && !estado.desde && !estado.hasta && estado.orden !== "mejor" && sinMasFiltros();
function clavesGenero() {          // de qué ficheros salen los discos de lo que se ve; [] si no es un género
  if (!DATOS.cuentas || GENERO_FALLA || estado.q || estado.artista || estado.generos || estado.sello || estado.milista || estado.orden === "mejor") return [];
  if (estado.subs.size && ($("#panel").hidden || soloSubs())) return [...estado.subs].map(s => "s-" + s);      // (el panel cuenta los demás subgéneros: necesita toda la familia)
  return estado.familia !== "todas" ? ["f-" + estado.familia] : [];
}
// N9.633: lo primero, sus últimos meses (<clave>-reciente.json, unos 90 discos): { desde, discos }. Con mala conexión el año entero hacía esperar más de un segundo a las fotos
const recienteDe = k => tengo(urlGenero(k, "reciente"))?.desde || "9999-12-31"; let RECIENTE_FALLA = false;
const cargarReciente = k => pedirDatos(urlGenero(k, "reciente"), { alLlegar: x => { mezclarDiscos(x.discos, true); return { desde: x.desde, meses: x.meses }; } }).catch(() => { RECIENTE_FALLA = true; });      // sin él, el año
const generoListo = (k, a) => !DATOS.cuentas[k]?.[a] || !!tengo(urlGenero(k, a)) || recienteDe(k) <= a + "-01-01";
const anioListo = a => FALLOS.has(a) || anioTraido(a);
function anioTraido(a) { if (anioCargado(a)) return true; if (porMeses() && (mesesTramo() || Object.keys(DATOS.meses)).every(m => m.slice(0, 4) !== a || mesListo(m))) return true; const ks = clavesGenero(); return ks.length > 0 && ks.every(k => generoListo(k, a)); }
function cargarGenero(anios) {
  return Promise.all(clavesGenero().flatMap(k => anios.filter(a => !generoListo(k, a)).map(a =>
    pedirDatos(urlGenero(k, a), { alLlegar: ds => mezclarDiscos(ds, true) }).catch(() => { GENERO_FALLA = true; })))).then(() => GENERO_FALLA ? cargarAnios(anios) : undefined);      // sin ellos, el camino de siempre
}
// N9.488: Mi música pide el fichero de cada artista guardado (data/artistas/<clave>.json lleva todos sus discos); si algo guardado no aparece ahí, los años enteros
let MIAS_FALLA = false;
const artistasMios = () => [...new Set(Object.values(MI_LISTA).map(x => x.a).filter(Boolean))];
const bastaMias = () => estado.milista && !COMPLETO && !MIAS_FALLA && !!DATOS.mi_musica_artistas && artistasMios().length <= DATOS.mi_musica_artistas;
const miasListas = () => artistasMios().every(a => ARTISTA_LISTO.has(claveArtista(a)));
const cargarMias = () => Promise.all(artistasMios().filter(a => !ARTISTA_LISTO.has(claveArtista(a))).map(cargarDiscosArtista))
  .then(() => { if (!miasListas() || Object.keys(MI_LISTA).some(faltaDisco)) MIAS_FALLA = true; });
const cargarNecesario = (anios = aniosNecesarios()) => bastaMias() ? cargarMias() : bastaBuscar() ? cargarBusqueda() : bastaTop() ? cargarTop(claveTop()) : clavesGenero().length ? cargarGenero(anios) : mesesTramo() ? cargarTramo(mesesTramo(), anios) : cargarAnios(anios);
// N9.115: un rango antiguo (un año, un mes) por fechas se baja mes a mes, del más reciente al más antiguo (data/mes/AAAA-MM.json): se ve al llegar el primero
const urlMes = m => `data/mes/${m}.json`; let MES_FALLA = false;
const mesListo = m => !DATOS.meses?.[m] || anioCargado(m.slice(0, 4)) || !!tengo(urlMes(m));
const porMeses = () => !!DATOS.por_meses && !MES_FALLA && !clavesGenero().length;
// un tramo corto (una semana, un mes, un día) sale solo de sus meses, unos 65 KB cada uno: antes esperaba al año entero (710 KB). null = no se puede o no compensa
function mesesTramo() {
  if (!porMeses() || !estado.desde || estado.orden === "mejor" || estado.q || estado.artista || estado.generos || estado.sello || estado.milista) return null;
  const ini = estado.desde.slice(0, 7), fin = (estado.hasta || "9999").slice(0, 7), ms = Object.keys(DATOS.meses).filter(m => m >= ini && m <= fin && m <= DATOS.desde_inicio.slice(0, 7));
  return ms.length <= 4 ? ms : null;
}
const cargarTramo = (ms, anios) => Promise.all(ms.map(m => mesListo(m) || cargarMes(m))).then(() => MES_FALLA ? cargarAnios(anios) : undefined);
const cargarMes = m => pedirDatos(urlMes(m), { alLlegar: x => mezclarDiscos(x.discos, true) }).catch(() => { MES_FALLA = true; });      // sin él, el año entero, como siempre
// ¿lo que se abre sale entero de su propio fichero, sin el índice de inicio? «Lo mejor», Mi música, un género, o fechas anteriores a la ventana de inicio
const soloGeneros = () => clavesGenero().length > 0;      // también un género grande: bajaba el inicio entero (150 KB) y con mala conexión sus fotos tardaban medio segundo más (N9.633)
const soloAntiguo = () => !!estado.hasta && estado.hasta < DATOS.desde_inicio && estado.orden === "fecha" && !estado.q && !estado.sello && !estado.milista && !estado.artista && !estado.generos;
const sobraInicio = () => enListas() || bastaTop() || (bastaMias() && !Object.keys(SELLOS_SEGUIDOS).length) || soloGeneros() || soloAntiguo();
const cargarCompleto = () => COMPLETO ? Promise.resolve() : Promise.all([cargarInicio(), cargarAnios(todosLosAnios())]);
// lo reciente: este año y los siguientes (próximos); lo que suele hacer falta al empezar a usar la página
// N9.75: con conexión lenta (3G o menos) o ahorro de datos no se bajan años enteros (722 KB) «por si acaso»: se pide solo lo que lo visible necesita
const conexionRapida = () => { const c = navigator.connection; return !c || (!c.saveData && !/^(slow-2g|2g|3g)$/.test(c.effectiveType || "")); };
const cargarRecientes = () => cargarAnios(todosLosAnios().filter(a => a >= HOY.slice(0, 4)));
// años que necesita lo que se ve (además del índice de inicio)
function aniosNecesarios() {
  const todos = todosLosAnios().filter(a => conFuturos() || a <= HOY.slice(0, 4));
  if ((INICIO_PENDIENTE || (RESTO_PENDIENTE && estado.desde < DATOS.desde_primera)) && soloGeneros() && estado.desde) return todos.filter(a => a >= estado.desde.slice(0, 4) && a <= (estado.hasta || "9999").slice(0, 4));      // N9.115: sin el índice de inicio entero, el género sale de sus ficheros
  if (estado.generos || estado.artista || estado.q || estado.sello || estado.milista) return todos;          // buscar: en todos los años
  if (estado.orden === "mejor") return todos.filter(a => a === String(estado.anio));
  if ((estado.desde && estado.desde >= DATOS.desde_inicio) || (!estado.desde && (estado.orden === "calendario" || (enPortada() && VISTA !== "tabla")))) return [];      // (la portada baja sus semanas al llegar a ellas: pedirSemanas)
  const desde = (estado.desde || "0000").slice(0, 4), hasta = (estado.hasta || "9999").slice(0, 4);
  return todos.filter(a => a >= desde && a <= hasta);
}
// N9.95 (B2): un artista se abre con su propio fichero (data/artistas/<clave>.json lleva `d`, sus discos en el formato del índice): ni el índice de
// inicio ni los años enteros de discos. `inicio.json` se pide después (INICIO_PENDIENTE), solo cuando se sale de la página del artista.
const ARTISTA_PROBADO = new Set(), ARTISTA_LISTO = new Set();
let INICIO_PENDIENTE = false;
// N9.102-4.9: `inicio.json` lleva solo las últimas semanas y lo próximo (primera pantalla ≤ 150 KB); el resto de la ventana de inicio está en `inicio_resto.json`
let RESTO_PENDIENTE = false;
const enVentana = d => !DATOS.desde_primera || d.fecha >= DATOS.desde_primera;      // lo que la portada calcula (destacados, under the radar) no cambia cuando llega el resto
// N9.633: el resto de la ventana (300 KB) se pedía a la vez que las fotos y con mala conexión les quitaba el sitio: en un género, la primera pantalla tardaba 4,2 s. Primero las fotos que se ven (como mucho 2,5 s)
let SIN_ESPERAR = null;      // quien llega abajo del todo ya quiere el resto: no espera a las fotos
const fotosVistas = (cortar = true) => {      // `cortar`: quien espera al resto del índice puede dejar de esperar (SIN_ESPERAR); las filas no, y pisaban su aviso
  const fondo = EN_MOVIL.matches ? $("#secciones").getBoundingClientRect().top : innerHeight;      // lo que asoma unos píxeles por encima de la barra no retrasa los datos: «Próximos» salía medio segundo más tarde
  const v = pideResto() ? [] : aLaVista("img").filter(i => { if (i.complete) return false; const r = i.getBoundingClientRect(); return r.top + r.height / 4 < fondo; });
  return v.length ? Promise.race([new Promise(r => { if (cortar) SIN_ESPERAR = r; }), Promise.all(v.map(i => new Promise(r => { i.addEventListener("load", r, { once: true }); i.addEventListener("error", r, { once: true }); }))), new Promise(r => setTimeout(r, 2500))]) : Promise.resolve(); };
function cargarResto(ya) {
  if (!RESTO_PENDIENTE) return Promise.resolve();
  if (ya === true) SIN_ESPERAR?.();
  return pedirDatos("data/inicio_resto.json", { leer: async () => { if (ya !== true) await fotosVistas(); return bajar("data/inicio_resto.json"); }, alLlegar: x => { mezclarDiscos(x.discos, true); RESTO_PENDIENTE = false; totalTabla(); alQuedarQuieta(); } })
    .catch(() => { RESTO_PENDIENTE = false; anotarFallo("resto"); });         // sin él, se sigue con lo que hay
}
// ¿lo que se abre necesita el resto de la ventana de inicio? La portada y las listas que ya caen dentro de la primera parte, no (el resto llega después y en silencio)
function pideResto() {
  if (estado.artista || estado.orden === "mejor") return false;
  if (estado.orden === "calendario" && !estado.q) return !!estado.mesCal && estado.mesCal + "-01" < DATOS.desde_primera;      // lo anunciado va en la primera parte: Próximos esperaba 370 KB que no usa (N9.635)
  if (estado.desde && estado.desde >= DATOS.desde_primera) return false;
  return !!(estado.generos || estado.milista || estado.orden !== "fecha" || hayBusqueda());
}
const artistaLocal = () => !!estado.artista && (ARTISTA_LISTO.has(claveArtista(estado.artista)));
// `resto`: los discos de `inicio_resto.json` no invalidan las pantallas guardadas: lo que se pintó sin ellos no los necesitaba (si hubiera hecho falta, se habría esperado a que llegaran)
// `RADAR_EXTRA`: discos de «Under the radar» y de «Imprescindibles» del mes anterior que caen en la parte de `inicio_resto.json` (van en `inicio.json` como `radar_discos`); ya están en POR_ID, pero no en DATOS.discos
// hasta que llega su parte: entonces se reutiliza ese mismo objeto (`RADAR_PEND`)
const RADAR_EXTRA = [], RADAR_PEND = new Set();
// N9.115: lo guardado en Mi música lleva lo justo para pintar su tarjeta; esa copia se enseña al abrir y la completa el disco de verdad en cuanto llega
const PROVISIONAL = new Set();
const copiaMinima = d => Object.fromEntries(["portada", "sello", "subgeneros", "familias", "nota", "n_resenas", "n_notas", "fama", "tipo", "destacado", "pais", "fecha_exacta"].filter(k => d[k] != null).map(k => [k, d[k]]));
const faltaDisco = id => !POR_ID[id] || PROVISIONAL.has(POR_ID[id]);
function ponerGuardados() {
  const ds = Object.entries(MI_LISTA).filter(([id, x]) => !POR_ID[id] && x.d && x.f).map(([id, x]) => ({ id, artista: x.a, titulo: x.t, fecha: x.f, subgeneros: [], familias: [], n_resenas: 0, n_notas: 0, ...x.d }));
  mezclarDiscos(ds); for (const d of ds) PROVISIONAL.add(d);
  return Object.keys(MI_LISTA).length > 0 && Object.keys(MI_LISTA).every(id => POR_ID[id]);
}
// con los datos de verdad: se renueva la copia de cada guardado y se quitan las provisionales que ya no existen en la web (salen como «perdidos»)
function renovarGuardados() {
  let cambia = false;
  if (COMPLETO) for (const d of PROVISIONAL) { delete POR_ID[d.id]; const i = DATOS.discos.indexOf(d); if (i >= 0) DATOS.discos.splice(i, 1); PROVISIONAL.delete(d); }
  for (const [id, x] of Object.entries(MI_LISTA)) { if (faltaDisco(id)) continue;
    const n = copiaMinima(POR_ID[id]); if (JSON.stringify(n) !== JSON.stringify(x.d)) { x.d = n; cambia = true; } }
  if (cambia) local.set("milista", MI_LISTA);
}
function sumarDisco(d0, resto = false) {
  const v = POR_ID[d0.id]; if (v && PROVISIONAL.delete(v)) { Object.assign(v, d0); if (!resto) VISTAS.nuevos.push(v); return; }
  if (v && !RADAR_PEND.has(v)) return;
  const d = v || d0; RADAR_PEND.delete(d); POR_ID[d.id] = d; DATOS.discos.push(d); if (!resto) VISTAS.nuevos.push(d);
}
function mezclarDiscos(ds, resto = false) {
  normalizar(completar(ds).filter(d => faltaDisco(d.id)));
  for (const d of ds) sumarDisco(d, resto);
}
function cargarInicio() {
  if (!INICIO_PENDIENTE) return cargarResto();
  return pedirDatos("data/inicio.json", { alLlegar: x => { mezclarDiscos(x.discos); INICIO_PENDIENTE = false; } })
    .catch(() => { INICIO_PENDIENTE = false; anotarFallo("inicio"); })         // sin él, se sigue con lo que hay
    .then(() => cargarResto());
}
function ponerDiscosArtista(nombre) {
  const k = claveArtista(nombre), info = artistaDe(nombre); ARTISTA_PROBADO.add(k);
  if (info && info.d) { mezclarDiscos(info.d); ARTISTA_LISTO.add(k); }
}
const cargarDiscosArtista = nombre => datosArtista(nombre).then(() => ponerDiscosArtista(nombre));
function necesitaCompleto() {
  if (artistaLocal() || enListas() || (estado.generos && DATOS.cuentas)) return false;      // N9.488: la pantalla de géneros solo necesita el recuento
  if (INICIO_PENDIENTE && !sobraInicio()) return true;
  if (bastaBuscar()) return !busquedaLista();
  if (bastaTop()) return !anioCargado(String(estado.anio)) && !tengo(urlTop(claveTop()));
  if (bastaMias()) return !miasListas() || Object.keys(MI_LISTA).some(faltaDisco);
  if (RESTO_PENDIENTE && !sobraInicio() && pideResto()) return true;
  return !COMPLETO && aniosNecesarios().some(a => !anioListo(a));
}

// N9.124: lista por meses (de lo más reciente a lo más antiguo) que se puede pintar ya sin esperar a los años viejos. Lo cargado es completo desde `cobertura`
// (el índice de inicio llega hasta `desde_inicio`; cada año entero cargado, seguido, la adelanta); si ahí hay más discos de los que enseñan `tandas` tandas,
// lo que se ve no cambiará cuando lleguen los demás años (van al final). Se deja fuera el mes de la cobertura (puede estar a medias: su total y sus discos).
function coberturaDesde() {
  if (COMPLETO) return "0000-00-00";
  let cov = INICIO_PENDIENTE ? "9999-12-31" : RESTO_PENDIENTE ? (DATOS.desde_primera || "") : (DATOS.desde_inicio || "");
  if (!cov) return "9999-12-31";
  if (estado.hasta && estado.hasta < cov) { const s = comoFecha(estado.hasta); s.setUTCDate(s.getUTCDate() + 1); cov = s.toISOString().slice(0, 10); }      // N9.115: nada posterior a «hasta» hace falta
  for (const y of todosLosAnios().reverse()) {
    const ini = y + "-01-01"; if (ini >= cov || (ini > HOY && !conFuturos())) continue;
    if (anioListo(y)) { cov = ini; continue; }
    const ks = clavesGenero(), de = ks.map(recienteDe).sort().at(-1); if (de < cov) cov = de;
    if (porMeses()) for (let m = 12; m; m--) { const k = `${y}-${String(m).padStart(2, "0")}`; if (k + "-01" >= cov) continue; if (!mesListo(k)) break; cov = k + "-01"; }
    break;
  }
  return cov;
}
const coberturaMeses = () => {      // solo meses enteros
  const cov = coberturaDesde(); if (cov >= HOY || cov.slice(8) === "01") return cov;
  const m = comoFecha(cov); m.setUTCMonth(m.getUTCMonth() + 1, 1); return m.toISOString().slice(0, 10);
};
// Con parte de los años por bajar, los discos que ya tienen su sitio definitivo: los publicados desde donde está todo. Los demás, al llegar lo que falta
const aMedias = () => necesitaCompleto() && listaParcialValida(1);
const aSalvo = orden => { if (!aMedias()) return orden; const cov = coberturaMeses(); return orden.filter(d => d.fecha >= cov && d.fecha <= HOY); };
function listaParcialValida(tandas = estado.tandas) {
  if (COMPLETO || estado.q || estado.sello || estado.milista || estado.artista || estado.generos || estado.orden !== "fecha" || porDias() || (enPortada() && VISTA !== "tabla")) return false;
  if (VISTA === "tabla" && estado.tabla && !(estado.tabla.campo === "fecha" && estado.tabla.dir === "desc")) return false;      // por artista, sello…: hacen falta todos
  const cov = coberturaMeses();
  if (cov >= HOY) return false;
  const necesarios = tandas * discosPorTanda(); let n = 0;
  for (const d of DATOS.discos) if (d.fecha >= cov && d.fecha <= HOY && pasa(d) && ++n > necesarios) return true;
  return false;
}
// El total de la cabecera («1.234 discos») cuenta solo lo cargado: lleva «+» hasta que llegan todos los años y entonces se corrige en su sitio (sin repintar la lista)
function totalCabecera(antes, despues) {
  const span = $("#contenido .barra-lista > .b-n"); if (!span) return;
  const tn = [...span.childNodes].reverse().find(n => n.nodeType === 3 && n.nodeValue.includes(antes)); if (tn) tn.nodeValue = tn.nodeValue.replace(antes, despues); ponerCuenta();
}
// N9.564: en la portada, la vista compacta se quedaba con el total de lo primero que llega (1.497 de 4.141)
function totalTabla() {
  const n = $('#contenido [data-seccion="tabla"] .b-n'); if (n && !necesitaCompleto() && !estado.artista) { n.textContent = t("discos.n", { n: losQuePasan().length }); ponerCuenta(); }
}
function completarParcial(carga) {
  const turno = TURNO_PINTADO, n0 = FMT.num.format(losQuePasan().length);
  totalCabecera(n0, n0 + "+");
  if (VISTAS.actual) VISTAS.actual.ok = false;           // la pantalla está a medias: no se guarda para volver a ella
  let espera = null, listo = false;
  const mas = $("#mas");
  if (mas && mas.onclick) {       // «Ver más» antes de que lleguen los años: se pinta la tanda siguiente cuando estén (no una lista corta sin más botón)
    const orig = mas.onclick;
    mas.onclick = ev => { if (listo || listaParcialValida(estado.tandas + 1)) return orig.call(mas, ev); espera = () => orig.call(mas, ev); };
  }
  carga.then(() => {
    listo = true;
    if (turno !== TURNO_PINTADO) return;                 // ya se ha pintado otra cosa
    if (VISTAS.actual) Object.assign(VISTAS.actual, { ok: !VISTAS.espera, seq: VISTAS.nuevos.length });      // ya está entera: se guarda para volver a ella (N9.635: no se quitaba la marca y «atrás» la rehacía desde arriba)
    if (laLista()) rehacer(laLista()); else if (espera) espera(); else if (mas?.isConnected) mas.onclick();      // la tanda que se pidió antes de tiempo se añade debajo, sin tocar la cabecera: el total se corrige igual (en Fanzine se quedaba en «168+»)
    totalCabecera(n0 + "+", FMT.num.format(losQuePasan().length));
  });
}

// N9.488: con un género (o «Todas») y años enteros el total ya se sabe (`cuentas`, `anios`): la lista se pinta con lo reciente y lo antiguo se baja, año a año, solo al llegar a ello
function perezosaPosible() {
  return !COMPLETO && !!DATOS.cuentas && $("#panel").hidden && sinMasFiltros() && estado.orden === "fecha" && /^$|-01-01$/.test(estado.desde) && /^$|-12-31$/.test(estado.hasta)
    && !(estado.subs.size > 1 || (estado.subs.size && estado.familia !== "todas") || GENERO_FALLA);
}
function totalPerezoso() {      // el total de la lista si aún está a medias y se puede seguir así; null si no
  if (!perezosaPosible() || !necesitaCompleto() || !listaParcialValida()) return null;
  const n = recuento(clavesGenero()[0] || "");
  return aniosNecesarios().reduce((s, a) => s + (n[a] || 0), 0);
}
const mesQueFalta = (cov = coberturaDesde()) => porMeses() && Object.keys(DATOS.meses).sort().reverse().find(k => k + "-01" < cov && k >= estado.desde.slice(0, 7) && !mesListo(k));      // el mes más reciente que falta por bajar
// Lo que falta por bajar para enseñar una semana de la portada (N9.702): data/semanas/AAAA.json lleva, de cada una, los 8-12 discos que se ven y cuántos hay (45 KB un año; scraper/web/semanas.py).
// Hasta el 27-dic se bajaban sus meses enteros, unos 250 discos por semana, y al bajar deprisa no llegaban a tiempo
const urlSemanas = a => `data/semanas/${a}.json`, SEM_TOP = new Map(); let SEMANAS_FALLA = false;
function cargarSemanas(a) {
  return pedirDatos(urlSemanas(a), { alLlegar: x => { for (const { k, n, d } of x.semanas) {
    normalizar(d.filter(y => !POR_ID[y.id])); SEM_TOP.set(k, { n, ds: d.map(y => { if (!POR_ID[y.id]) { POR_ID[y.id] = y; RADAR_PEND.add(y); } return POR_ID[y.id]; }) }); } } }).catch(() => { SEMANAS_FALLA = true; });      // sin él, los meses enteros, como antes
}
function faltaDeSemana(k) {
  const a = finSemana(k).slice(0, 4);
  return SEM_TOP.has(k) ? [] : DATOS.semanas?.[a] && !SEMANAS_FALLA && !tengo(urlSemanas(a)) && k < DATOS.desde_primera ? [() => cargarSemanas(a)] : faltaDeSemanaEntera(k);
}
// y para tenerlos todos (al tocar «Ver N discos menos conocidos»): el resto de la ventana de inicio y sus meses (unos 70 KB cada uno); sin ellos, su año
function faltaDeSemanaEntera(k) {
  if (COMPLETO || k >= (RESTO_PENDIENTE ? DATOS.desde_primera : DATOS.desde_inicio)) return [];
  const pide = [], fin = finSemana(k); if (RESTO_PENDIENTE && fin >= DATOS.desde_inicio) pide.push(() => cargarResto(true));
  if (k >= DATOS.desde_inicio) return pide;
  for (const m of new Set([k.slice(0, 7), fin.slice(0, 7)])) { if (m + "-01" >= DATOS.desde_inicio) continue; const a = m.slice(0, 4);
    if (porMeses() ? !mesListo(m) : !!DATOS.anios?.[a] && !anioListo(a)) pide.push(() => porMeses() ? cargarMes(m) : cargarAnios([a])); }
  return pide;
}
function pasoPerezosa(mas = 1) {          // lo siguiente que hace falta para una tanda más (null: nada): primero el resto del inicio y luego un año cada vez, del más reciente al más antiguo
  if (!necesitaCompleto() || listaParcialValida(estado.tandas + mas)) return null;
  const [k] = clavesGenero(); if (k && !RECIENTE_FALLA && !tengo(urlGenero(k, "reciente")) && (!estado.hasta || estado.hasta >= HOY)) return cargarReciente(k);      // antes que el resto del índice: 10-25 KB y no 380; el primer cambio de género esperaba 2 s (N9.705)
  if ((INICIO_PENDIENTE || RESTO_PENDIENTE) && !sobraInicio()) return cargarInicio();
  const m = mesQueFalta(); if (m) return cargarMes(m);
  const faltan = aniosNecesarios().filter(a => !anioListo(a)).reverse(), hoy = HOY.slice(0, 4);
  const reciente = faltan.find(a => a <= hoy) || faltan[0];
  return cargarNecesario(sobraInicio() ? faltan.filter(a => a >= reciente) : [reciente]);      // sin el índice de inicio, con lo anunciado (~10 KB): si no, la lista no se podía pintar hasta tener también los años viejos
}
async function avanzarPerezosa(mas = 1) { for (let p; (p = pasoPerezosa(mas));) await p; }
function seguirPerezosa() {
  const mas = $("#mas"); if (!mas || totalPerezoso() == null) return false;
  const orig = mas.onclick; let espera = false;
  mas.onclick = ev => {
    const seguir = () => { orig.call(mas, ev); seguirPerezosa(); };
    if (listaParcialValida(estado.tandas + 1)) return seguir();
    if (espera) return; espera = true;
    const turno = TURNO_PINTADO;
    avanzarPerezosa().then(() => { if (turno === TURNO_PINTADO) seguir(); });
  };
  return true;
}

let RANGO_PREVIO = null, ESCRIBIENDO = false, TURNO_CARGA = 0;
function actualizar() {
  const turno = ++TURNO_CARGA;
  if (!ESCRIBIENDO && $("#q").value.trim() !== estado.q) $("#q").value = estado.q;      // N9.484: el buscador siempre dice lo que se está buscando («Quitar filtros» y Géneros dejaban el texto)
  // N9.116: elegir otro rango de fechas (chips, semana, panel) apaga «Destacados» (que es un interruptor aparte y deja Próximos casi vacío)
  const rango = estado.desde + "|" + estado.hasta;
  if (RANGO_PREVIO !== null && rango !== RANGO_PREVIO && estado.destacados) estado.destacados = false;
  RANGO_PREVIO = rango;
  if (estado.artista && !COMPLETO && !ARTISTA_PROBADO.has(claveArtista(estado.artista))) {          // N9.95 (B2): solo el fichero del artista
    escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos();
    // N9.494: la página del artista se abre AL TOCAR, con su nombre y los discos que ya se conocen; antes la pantalla vieja se quedaba quieta hasta que llegaba el fichero
    const nombre = estado.artista, paso = NAV.paso;
    if (artistaDe(nombre)) { ponerDiscosArtista(nombre); return actualizar(); }      // ya estaba bajado: sale entero, sin pasar por la pantalla de espera
    datosArtista(nombre).then(() => { if (estado.artista === nombre) TURNO_PINTADO++; });      // (se repinta una vez, abajo, ya con sus discos)
    const carga = cargarDiscosArtista(nombre);
    pintar(); contarFiltros();
    carga.then(() => { if (estado.artista === nombre && paso === NAV.paso) conFoco(actualizar); });
    return;
  }
  const listas = enListas() && faltanListas();
  if (listas) {
    escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); contarFiltros();
    const main = $("#contenido"); main.setAttribute("aria-busy", "true");
    listas.then(() => faltanListas() || fotosAntes(primerasDeMejor())).then(() => { if (turno === TURNO_CARGA) conFoco(actualizar); });
    return;
  }
  if (necesitaCompleto()) {          // lo pedido está fuera del índice de inicio: se pinta cuando llega el completo (U10)
    if (totalPerezoso() != null) {
      escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); pintar(); seguirPerezosa(); contarFiltros();
      return;
    }
    const carga = perezosaPosible() ? avanzarPerezosa(0) : Promise.all([sobraInicio() ? null : cargarInicio(), cargarNecesario()]);
    if (listaParcialValida()) {      // N9.124: «Todas», un año…: lo primero que se ve ya está cargado (lo reciente); los años viejos llegan detrás y no mueven nada
      escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); pintar(); contarFiltros();
      repasarPanel();
      completarParcial(carga);
      return;
    }
    if (estado.milista && ponerGuardados()) {      // N9.115: Mi música sale ya con lo guardado en el móvil, también sin conexión
      escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); pintar(); contarFiltros();
      const paso = NAV.paso; carga.then(() => { renovarGuardados(); if (estado.milista && paso === NAV.paso && !necesitaCompleto()) conFoco(actualizar); });
      return;
    }
    escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); contarFiltros();
    const main = $("#contenido"); main.setAttribute("aria-busy", "true");
    carga.then(() => turno === TURNO_CARGA && seccionActual() === "mejor" && !estado.artista ? fotosAntes(primerasDeMejor()) : null).then(() => { if (turno !== TURNO_CARGA) return; main.removeAttribute("aria-busy"); if (estado.milista) renovarGuardados(); actualizar(); });      // si ya se está en otra pantalla, esta carga no la toca
    return;
  }
  escribirURL(); pintarSecciones(); pintarFamilias(); pintarRapidos(); pintarActivos(); pintar(); contarFiltros();
  repasarPanel();
}
