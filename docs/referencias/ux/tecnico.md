# Estado del arte TÉCNICO de front-end — Novedades discográficas

Fecha: 21-dic-2026. Alcance: solo lectura (no se tocó código ni git). Sin captchas ni bloqueos al consultar.

**Cómo leer las marcas:** **[L]** = leído hoy (con su URL). **[B]** = resultado de búsqueda, no página leída entera (dato de segunda mano). **[M]** = de memoria / no comprobado: hay que verificarlo antes de decidir. **[C]** = medido o leído en este repositorio.

## 0. Resumen en 10 líneas

1. **No hay evidencia nueva que justifique un framework.** Lo decidido en `docs/web.md` (no migrar; el problema era carga y portadas, no el JS) se sostiene. Lo reabro solo con criterios claros (decisión D3).
2. **Hallazgo nuevo y serio: el tamaño del sitio publicado.** `site/` pesa **422 MB y 75.639 archivos** [C] (`img` 291 MB, `d` 72 MB, `a` 56 MB, `data` 217 MB incluido en el total). GitHub Pages permite **1 GB** publicado, **100 GB/mes** de tráfico (blando) y 10 min de despliegue [L: docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits]. Vamos al **42 %** del tope y no hay ninguna alarma. (D2)
3. **Cloudflare Pages gratis queda descartado por número de archivos**: máximo 20.000 por sitio en el plan gratis [B: developers.cloudflare.com/pages/platform/limits]; nosotros tenemos 75.639 [C].
4. **El usuario usa iPhone** (según `docs/web.md`) y las pruebas son Chromium. Playwright trae WebKit y Firefox gratis, y en Linux es barato [L: playwright.dev/docs/browsers], pero **WebKit de Playwright no es Safari** (viene de la rama principal de WebKit, a veces por delante de Safari). Es la mayor brecha de pruebas (D1).
5. **Buscador:** se mantiene el propio. Ninguna librería (MiniSearch, Fuse, FlexSearch, Orama, Pagefind, sqlite-wasm) mejora de forma demostrada lo que ya funciona (mide < 200 ms [C]); MiniSearch solo si se quiere tolerancia a erratas (D10).
6. **View Transitions mismo documento** ya es Baseline desde oct-2025 (Chrome/Edge 111, Safari 18, Firefox 144) [L: developer.chrome.com/blog/view-transitions-in-2025; B: web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available]. Se usan en 2 sitios [C]; ampliar con cuidado (D8).
7. **Speculation Rules y `scheduler.yield()` no funcionan en Safari** (siguen sin soporte según caniuse vía búsqueda) [B]. Para un usuario con iPhone, bajo valor (D14).
8. **CSS moderno casi sin usar:** 0 `@container`, 0 `@layer`, 3 `:has(` [C]. Container queries es Baseline «ampliamente disponible» desde 14-ago-2025 [B]. Hay ganancia de mantenimiento, no de velocidad (D11).
9. **bfcache:** la web no tiene `unload`/`beforeunload`/`pagehide` [C] y GitHub Pages no manda `no-store`; probablemente es elegible, pero solo cuenta para salidas de la página (enlaces externos y volver), no para la navegación interna [L: web.dev/articles/bfcache]. Falta comprobarlo con DevTools/Lighthouse (D7).
10. Herramientas de prueba: axe-core (MPL-2.0, detecta de media ~57 % de problemas WCAG de forma automática [L: github.com/dequelabs/axe-core]) y Lighthouse CI (Apache-2.0, con presupuestos [L: github.com/GoogleChrome/lighthouse-ci]) son gratis y encajan; hoy el repositorio **no usa ninguna de las dos** como herramienta (solo menciona «axe» en una prueba propia de contraste) [C].

## 1. Lo que ya está decidido (no se repite) y lo que cuestiono

| Decisión previa (fuente en repo) | ¿La cuestiono? | Motivo / evidencia nueva |
|---|---|---|
| «Frameworks: no» (`web.md` §6, secc. 1540 y 1937) | **No la cambio**, pero añado criterios de reapertura | Ninguna fuente leída hoy da una ganancia medible para este caso. Ver D3 |
| «Virtualización completa: no; `content-visibility:auto` sí» | **La confirmo** | MDN: con `auto` el contenido sigue en el DOM y en el árbol de accesibilidad; la búsqueda del navegador (Ctrl+F), el foco y la selección funcionan [L: developer.mozilla.org/en-US/docs/Web/CSS/content-visibility]. Es Baseline 2024 «newly available» (sept-2024) [L, misma URL] |
| «WebP solo, sin `<picture>`; AVIF después si > 20 % sobre WebP» | La confirmo | Cifras de AVIF vs WebP discrepan entre blogs [C: web.md 1929, de blogs]; solo vale medir en nuestras portadas |
| «Speculation rules: no» | La confirmo | Safari sin soporte hasta 26.5 y Firefox solo prototipa (intención de mayo 2026) [B: caniuse.com/wf-speculation-rules y lista dev-platform de Mozilla] |
| «Service worker a mano, sin Workbox» (`sw.js` v18, 5,4 KB [C]) | La confirmo | Son pocas reglas; Workbox añadiría build y dependencia [M] |
| «Early Hints / Cloudflare Pages: no migrar sin medir» | **La refuerzo**: además hay un tope de 20.000 archivos | [B] developers.cloudflare.com/pages/platform/limits |
| Presupuesto `fluidez_loaf_ms_max: 300`, `fluidez_evento_ms_max: 200` (`presupuesto_rendimiento.yaml`) | Correcto | 200 ms es el umbral «bueno» de INP; 200–500 «mejorable»; > 500 «malo», medido al percentil 75 en campo [L: web.dev/articles/inp, actualizado 2-sep-2025] |
| **No decidido:** tamaño del sitio y número de archivos | **Nuevo** | Ver D2 |
| **No decidido:** pruebas en WebKit/Firefox | **Nuevo** (ya se apuntó en `web.md` como brecha) | Ver D1 |

## 2. Frameworks y librerías de interfaz

Tamaños: las cifras de internet **no coinciden** entre fuentes; las doy como orden de magnitud y las marco [B]. Nuestro JS actual: 9 ficheros, **~236 KB sin comprimir** y ≈59 KB comprimidos [C: `web.md` 1937; suma de `site/js/*.js` = 235 KB], con 66 % sin ejecutar al cargar [C].

| Opción | Tamaño (orden) | Madurez / licencia | Encaje con nuestro caso | Coste de migrar | Veredicto |
|---|---|---|---|---|---|
| **JS puro (hoy)** | 59 KB comprimidos [C] | Es nuestro | Funciona; 270+ requisitos pasan [C] | 0 | **Mantener** |
| **Preact + htm** | Preact ≈ 3–4 KB (README dice 4 kB) [L: github.com/preactjs/preact]; htm ≈ 1 KB [M] | MIT [L]; muy extendido [M] | Funciona **sin build** (htm = plantillas en JS). Resolvería el repintado con diffing, pero ya existe `fusionar()` (≈30 líneas) [C: web.md 1640] | **Alto**: reescribir 9 ficheros (~236 KB) y todas las pruebas e2e basadas en el DOM actual | **Descartar** ahora; «probar en una isla nueva» solo si nace una pantalla compleja (D3) |
| **lit / lit-html** | Runtime ≈ 5,5 kB gzip [B: dev.to/sendotltd/lit-3-port…] | Apache-2.0 [M] | Componentes web; encaja con HTML estático, pero el DOM «sombra» complica estilos globales y pruebas | Alto | **Descartar** |
| **Svelte 5** | Sin runtime grande; depende de la app («hello world» ≈ 1,2 kB gzip) [B] | MIT [M] | **Exige compilador** (build) y reescritura | Alto | **Descartar**: rompe «JS puro sin build» |
| **Solid** | Runtime ≈ 6–8 kB gzip [B] | MIT [M] | Exige build para JSX (o `solid-js/html`, menos usado [M]) | Alto | **Descartar** |
| **Alpine.js** | ≈ 7 kB (otra fuente 16 kB) [B, discrepan] | MIT [M] | Pensado para «espolvorear» interactividad sobre HTML de servidor; nuestra app ya es toda JS | Medio | **Descartar** |
| **htmx** | ≈ 14 kB (otra fuente 1,3 kB, ¡discrepan!) [B] | BSD [M] | Pide un servidor que devuelva fragmentos HTML; **no tenemos servidor** (solo GitHub Pages) | No aplica | **Descartar** |
| **Astro (islas)** | Cero JS por defecto; el coste es el build [M] | MIT [M] | Necesita Node en el build; nuestro generador es Python (`scraper/web.py`) y ya prerrenderiza la previa | Muy alto | **Descartar** (la idea «HTML primero, JS después» ya se aplica) |
| **Eleventy** | Generador sin JS en cliente [M] | MIT [M] | Podría generar las 18.000 `d/<id>.html`, pero ya las genera Python [C: `site/d` 72 MB] | Alto, sin ganancia | **Descartar** |
| **Vite sin framework** | Solo empaqueta/minifica [M] | MIT [M] | Aporta minificación y hash; ya hay hash `?v=` en `web.py` [C] | Medio (introduce Node y `package.json`) | **Probar solo la minificación**, no Vite (D12) |

**Pregunta para cuestionar lo decidido:** ¿el mantenimiento será un problema? Hoy 330 KB de código JS+CSS a mano. Señales que reabrirían el debate (propuesta de criterios, ver D3): (a) un fichero supera ~60 KB o aparece estado compartido difícil de seguir; (b) el repintado vuelve a producir destellos/imágenes recreadas pese a `fusionar()`; (c) se añade una pantalla con formularios o listas editables.

## 3. Búsqueda en el cliente

Datos: `inicio.json` 509 KB sin comprimir, `discos.json` 6,1 MB, ~18.088 discos [C]. El buscador propio mide < 200 ms [C: presupuesto]. Ya normaliza y usa `localeCompare`/`Intl` [C: 20 y 12 usos].

| Opción | Tamaño | Licencia / madurez | Qué aporta | Encaje y coste | Veredicto |
|---|---|---|---|---|---|
| **Buscador propio (hoy)** | dentro de `06-busqueda-datos.js` (30 KB) [C] | — | Sugerencias de artistas y discos, ya medido | 0 | **Mantener** |
| **MiniSearch** | ≈ 5,9 kB gzip [B: devpick.pages.dev/fuse.js-vs-minisearch] (el README no da cifra) [L] | MIT; prefijo, difuso (`fuzzy`) y `autoSuggest` [L: github.com/lucaong/minisearch]; «el índice debe caber en memoria»; pensado para móviles [L] | Tolerancia a erratas («Radiohed») | Medio: cambiar la parte de búsqueda de un fichero de 30 KB; hay que indexar 18.000 discos en el navegador (tiempo y memoria **sin medir**) | **Probar** solo si se decide que la tolerancia a erratas es requisito (D10) |
| **Fuse.js** | 4–20 kB según fuente [B, discrepan] | Apache-2.0 [M] | Difusa simple; **lento**: puntúa todos los documentos (≈ 1000× más lento que FlexSearch según un benchmark de tercero) [B: harryzorus.pages.dev/pack/sorex/docs/benchmarks] | — | **Descartar** con 18.000 discos |
| **FlexSearch** | 6 kB «light» hasta cientos de kB según variante [B] | Apache-2.0 [M] | Muy rápido en coincidencia exacta [B] | Medio, memoria **sin medir** | **Descartar** (sin necesidad medida) |
| **Orama** | ≈ 22 kB [B: pkgpulse.com/guides/fusejs-vs-flexsearch-vs-orama-client-side-search-2026] | Apache-2.0 [M] | Texto completo, facetas | Medio-alto | **Descartar**: más de lo que se necesita |
| **Pagefind** | Carga inicial ≈ 30 KB (WASM + manifiesto), el resto por trozos [B: dev.to/morinaga/…pagefind…]; MIT [B: npmjs.com/package/pagefind] | Indexa **HTML estático** ya generado; sin servidor [L: pagefind.app/docs] | Búsqueda de texto completo en 18.000 páginas `d/*.html` | **Malo aquí**: añadiría miles de ficheros de índice a los 75.639 y duplicaría datos que ya están en JSON; hay que correrlo en el build | **Descartar** |
| **sqlite-wasm (OPFS)** | Tamaño **no comprobado** | Oficial `@sqlite.org/sqlite-wasm`; el VFS `opfs` necesita cabeceras COOP/COEP que GitHub Pages no permite poner [B: sqlite.org/wasm/doc/…/persistence.md; lo de Pages es de memoria **[M]**]; `opfs-sahpool` no las necesita pero solo admite una conexión [B] | Consultas SQL en el navegador | Muy alto (cambiar formato de datos de todo el sitio) | **Descartar** |

## 4. Listas largas y virtualización

| Técnica | Estado en el repo [C] | Evidencia | Veredicto |
|---|---|---|---|
| `content-visibility:auto` + `contain-intrinsic-size: auto <alto>` | **Ya** en `section.semana`/`.bloque` desde la 3.ª y en reseñas/discografía | MDN: Baseline 2024; el contenido saltado sigue en DOM y árbol de accesibilidad; Ctrl+F, foco y selección funcionan [L: MDN] | **Mantener**; afinar alturas por semana (tarea C7) |
| Virtualizador por JS (ventana de tarjetas, W7) | Decidida sin medida, luego rebajada a «solo si INP > 200 ms» (C7) | Complica foco, lector de pantalla y «Atrás» [C: web.md 1630] | **Descartar** salvo INP medido > 200 ms |
| Paginar por semanas con «ver más» | No | Patrón de AOTY/Pitchfork [C: web.md 1928] | **Probar** si INP lo pide; es lo más simple y accesible |
| `IntersectionObserver` para portadas | Ya (7 usos) | Medido: −63 % de peticiones de portada [C: web.md 1640] | **Mantener** |
| `requestIdleCallback` / `scheduler.yield()` | `rIC` 2 usos; `scheduler` 0 | `scheduler.yield()`: Chrome/Edge 129 y Firefox 142, **Safari no** [B: caniuse.com/mdn-api_scheduler_yield] | Usar solo con detección y respaldo `setTimeout`; **bajo valor** (D14) |

## 5. Imágenes

| Cuestión | Estado [C] | Evidencia nueva | Veredicto |
|---|---|---|---|
| WebP en copias propias | `img/p/<hash>.webp` y variantes por lado (N9.104/N9.119); 291 MB en `site/img` | Deezer sirve `.webp` (−46 % a 500 px) [C: web.md 1585] | Hecho; **vigilar el peso total** (D2) |
| AVIF | No; Deezer responde 403 [C] | Más pequeño que WebP según blogs, pero cifras discrepan (10–29 %) y codifica mucho más lento [C: web.md 1929] | **Probar** solo en copias propias, con medida; criterio: > 20 % sobre WebP |
| ThumbHash / BlurHash | No hay marcador; color dominante propuesto | ThumbHash ≈ 25 bytes y BlurHash ≈ 20–30 caracteres; ThumbHash conserva mejor color y proporción [B: github.com/evanw/thumbhash y fuentes de terceros; su velocidad: cifras de blogs, discrepan] | Lista: **color dominante** (3 B). ThumbHash solo en la ficha y solo si se decodifica sin librería pesada; **sin medir** el beneficio real |
| `srcset`/`sizes` | Ya | — | Mantener |
| CDN gratis delante | No (portadas de Deezer/CAA/bcbits/mzstatic directas + copia propia) | Cloudflare Pages: sin medir tráfico de estáticos; límite de 20.000 archivos [B] | **Descartar** migrar (D14); Cloudflare Images no comprobado **[M]** |
| Límites de GitHub Pages | 422 MB publicados | 1 GB sitio, 100 GB/mes de tráfico (blando), 10 builds/h solo si no se usa Action (nosotros sí) [L: docs.github.com…github-pages-limits] | **D2** |
| Portadas de Deezer: ¿se pueden copiar? | Pendiente de leer condiciones (ya anotado en `web.md`) | No lo he verificado hoy | **Sin comprobar** |

## 6. PWA, offline y navegación

| Tema | Estado [C] | Evidencia | Veredicto |
|---|---|---|---|
| Service worker (`sw.js` v18) | SWR para cascarón, portadas propias «caché primero» con tope de 400 | Correcto para el caso [M] | **Mantener**; revisar que `portadas-v1` no crezca sin tope en el origen (hay tope de 400 entradas) |
| bfcache | Sin `unload`/`beforeunload`/`pagehide`/`pageshow` | Bloqueos: `unload`, `beforeunload` innecesario, `Cache-Control: no-store`, `window.opener`, peticiones en curso; **la navegación interna de una SPA no usa bfcache**; se prueba en DevTools > Application > Back-forward Cache y con Lighthouse ≥ 10 y la API `NotRestoredReasons` [L: web.dev/articles/bfcache, actualizado 16-oct-2026] | **Adoptar** una comprobación puntual (D7) |
| View Transitions (mismo documento) | 2 usos de `startViewTransition` | Baseline oct-2025; Firefox 144 **sin «types»**; `view-transition-class` ya sirve para estilar grupos; las transiciones «con ámbito» son experimentales (Chrome 140 con flag) [L: developer.chrome.com/blog/view-transitions-in-2025] | **Probar** ampliación (D8) |
| View Transitions entre documentos | No | Compatibilidad Firefox parcial [C: web.md 1929] | **Descartar** |
| Navigation API | No; 3 `history.pushState` | Baseline «newly available» desde 13-ene-2026 (Firefox 147, Safari 26.2); a Safari le faltaba el manejador `precommit` en mayo-2026 [B: web.dev/blog/baseline-navigation-api; infoq.com/news/2026/05/navigation-api-browser] | **Descartar** ahora: la historia actual funciona y sería reescribir enrutado sin ganancia para el usuario |
| Speculation Rules | No | Solo Chromium; Safari no (hasta 26.5), Firefox en prototipo [B] | **Descartar** (D14) |
| Cabeceras de caché | GitHub Pages: `max-age=600` [C] | No se pueden cambiar en Pages [M] | El hash `?v=` ya compensa |

## 7. CSS moderno

| Función | Uso hoy [C] | Soporte | Para qué serviría aquí | Veredicto |
|---|---|---|---|---|
| Container queries (`@container`) | 0 | «Ampliamente disponible» desde 14-ago-2025 [B: web-platform-dx.github.io/web-features-explorer/features/container-queries]. Las consultas de **estilo** de contenedor: «newly available» mayo-2026 [B: web.dev/blog/baseline-digest-may-2026] | Tarjeta de disco que cambie de forma según su hueco (rejilla vs. lista) en vez de media queries globales | **Probar** en la tarjeta (D11) |
| `:has()` | 3 en CSS, 2 en JS | «Newly available» dic-2023; «ampliamente disponible» jun-2026 según una página de web.dev con fechas mezcladas [B] | Estados de formulario/filtros sin JS | Usar con moderación; ya es seguro |
| `@layer` | 0 | Estado oficial **no comprobado** hoy (solo un blog) [B] | Ordenar 89 KB de `styles.css` (base, componentes, utilidades) y evitar guerras de especificidad | **Probar** (D11), con comprobar el soporte antes |
| `prefers-reduced-motion` | 4 en CSS, 3 en JS | — | Ya cubierto | Mantener |

## 8. Accesibilidad técnica

| Tema | Estado | Evidencia | Veredicto |
|---|---|---|---|
| WCAG 2.2 | Hay una comprobación propia del criterio 2.5.8 (N9.7) [C: `docs/ux-navegacion.md`] | 2.5.8 tamaño mínimo de objetivo AA = **24×24 px CSS** (AAA 44×44) [B: boia.org, equalweb.com] | Mantener |
| Marco legal UE (EAA, desde 28-jun-2025) | — | Remite a EN 301 549, que aún cita **WCAG 2.1 AA**; la versión que incorpora 2.2 estaba pendiente y las fuentes **discrepan** [B: commission.europa.eu/…accessibility; deque.com] | Apuntar a **2.2 AA** (cubre 2.1); no es obligación probada para un proyecto personal sin ánimo comercial **[M, no comprobado]** |
| axe-core | Sin integrar [C] | MPL-2.0; ~57 % de problemas automáticos; marca los dudosos como «incomplete» [L: github.com/dequelabs/axe-core]. `@axe-core/playwright` **no comprobado** | **Adoptar** (D4) |
| Diálogo nativo `<dialog>` / `popover` | 0 `<dialog>`, 0 `popover`; se usa `inert` (3) [C] | Soporte **no comprobado** hoy [M: Baseline desde 2022–2025] | **Probar** en la ficha (D15), no migrar si rompe pruebas |
| Foco y «Atrás» | Cubiertos por pruebas propias | — | Mantener |

## 9. Internacionalización (i18n)

Hoy: `site/i18n/es.json` y `en.json` cacheados por el service worker [C]. `Intl.*` (12 usos) y `localeCompare` (20) [C].

| Opción | Veredicto |
|---|---|
| JSON propio + `Intl` (fechas, orden, plurales) | **Mantener**. Sin librería (i18next, FormatJS son [M] 10–40 KB: innecesarias con 2 idiomas) |
| `Intl.Segmenter` / normalización NFD para búsqueda sin acentos | [M] probablemente ya cubierto por la normalización propia; verificar con «Beyoncé»/«Sigur Rós» al probar MiniSearch |
| Rutas por idioma (`/en/`) | **Descartar**: duplicaría las 18.000 páginas y el límite de 1 GB (D2) |

## 10. Métricas y herramientas de prueba

| Herramienta | Gratis | Qué aporta | Encaje | Veredicto |
|---|---|---|---|---|
| **Playwright** (Chromium, hoy) | Sí (Apache-2.0 [M]) | Ya hay ~15 scripts en `tests/e2e/` [C] | — | Mantener |
| **Playwright WebKit / Firefox** | Sí | WebKit/Firefox en Linux; **WebKit ≠ Safari**, el más cercano está en macOS (no disponible gratis en Actions: runners macOS existen, minutos no comprobados) [L: playwright.dev/docs/browsers] | Corre `web.mjs` ampliado a 3 motores; las medidas de fotogramas (`startScreencast`) son de Chromium, no se portan | **Adoptar** para pruebas funcionales (D1) |
| **Lighthouse CI** | Sí (Apache-2.0) | Presupuestos y regresiones por commit, ejemplo con GitHub Actions; incluye auditoría bfcache (Lighthouse ≥ 10) [L: github.com/GoogleChrome/lighthouse-ci; web.dev/articles/bfcache] | Duplica parte de `rendimiento.cjs` pero con **estándar** | **Probar** como complemento (D5) |
| **axe-core** | Sí (MPL-2.0) | Ver §8 | — | **Adoptar** |
| **web-vitals** (biblioteca de Google) | Sí [M] | LCP/INP/CLS reales | **Sin servidor no hay dónde guardar datos de campo**; CrUX no tiene datos de un sitio pequeño [M] | **Probar** solo como modo de depuración local (`?vitals`), D6 |
| Umbrales | INP ≤ 200 ms «bueno» [L: web.dev/articles/inp]; LCP «bueno» ≤ 2,5 s y CLS ≤ 0,1 [M, ya en el presupuesto del repo [C]] | | | Mantener |

## 11. Decisiones propuestas (priorizadas)

Escala: **P1** = hacerlo primero; **Esfuerzo** S ≤ 1 paso, M = unos pasos, L = semanas.

| # | Decisión | Acción | Prioridad | Esfuerzo | Por qué / criterio de «hecho» |
|---|---|---|---|---|---|
| **D1** | Pruebas en **WebKit y Firefox**, no solo Chromium | Añadir en `pruebas.yml` una matriz Playwright (WebKit + Firefox) que ejecute un subconjunto de `web.mjs` (carga, abrir ficha, volver, buscador). Documentar que WebKit de Playwright no es Safari | **P1** | M | El usuario usa iPhone; hoy nada se prueba en WebKit [C: web.md 1940]. «Hecho»: la matriz corre en verde y detecta una regresión inducida |
| **D2** | **Presupuesto del tamaño y nº de archivos del sitio publicado** | Medir `site/` (hoy 422 MB, 75.639 archivos) en `publicar.yml`; avisar al llegar al **70 %** del tope (700 MB) y fallar al 90 % (900 MB). Registrar la tendencia en `docs/estado.md`. Decidir antes qué se poda (p. ej. `img/` 291 MB, `a/` 56 MB) | **P1** | S | Límite oficial 1 GB y 100 GB/mes (blando) [L]. Hoy sin alarma → un crecimiento (más portadas propias) rompería la publicación de golpe |
| **D3** | **No migrar a framework**; fijar criterios de reapertura | Registrar en `web.md` §6 los 3 criterios: (a) un fichero JS > 60 KB o estado compartido ilegible; (b) destellos/imágenes recreadas en el repintado pese a `fusionar()`; (c) pantalla nueva con formularios/listas editables. Si ocurre, probar **Preact + htm** (sin build, MIT, 4 kB) en una sola pantalla nueva | **P1** | S | Cierra la duda sin gastar semanas; la alternativa más cercana a nuestro modo (sin build) es Preact+htm [L: github.com/preactjs/preact] |
| **D4** | **axe-core en las pruebas e2e** | Ejecutar axe (con etiquetas WCAG 2.2 AA) sobre 4–5 pantallas (inicio, ficha, artista, filtros, vacío) en Playwright; fallar con 0 violaciones «serious/critical». Comprobar antes que `@axe-core/playwright` existe y su licencia | **P1** | S–M | Cubre ~57 % de problemas automáticos [L]; el resto sigue siendo revisión manual guardada como dato (regla 3 del CLAUDE.md) |
| **D5** | **Lighthouse CI** como complemento (no sustituto) | Un trabajo semanal/manual con `lhci autorun` en móvil, con presupuestos tomados de `presupuesto_rendimiento.yaml` (LCP, CLS, TBT, bfcache, a11y). Si duplica `rendimiento.cjs` sin aportar, retirarlo | P2 | S–M | Estándar reconocible y auditoría bfcache incluida [L]; gratis (Apache-2.0) |
| **D6** | **Modo de depuración `?vitals`** con `web-vitals` | Mostrar LCP/INP/CLS en pantalla en modo oculto para que el usuario los vea en su iPhone; **sin enviar nada** (no hay servidor ni se quiere rastrear) | P3 | S | Hoy toda la medición es de laboratorio y el usuario se queja en móvil real [C]. **Sin medir** el beneficio; `web-vitals` **[M]** (comprobar tamaño y licencia) |
| **D7** | **Comprobar bfcache** | (1) DevTools > Back-forward Cache > «Run Test» en la web publicada; (2) auditoría bfcache de Lighthouse; (3) asegurar `rel="noopener"` en todos los enlaces externos (Spotify, Bandcamp, etc.) y cerrar `fetch` en curso en `pagehide`. Registrar el resultado | P2 | S | Beneficio solo al volver de otra app/enlace externo [L]; Playwright lo desactiva y no se puede medir ahí [C] |
| **D8** | **Ampliar View Transitions** con cuidado | Mantener `if (document.startViewTransition)` y `prefers-reduced-motion`; usar `view-transition-class` para ficha/cierre; **no** depender de «types» (Firefox 144 no los trae) | P2 | M | Baseline desde oct-2025 [B/L]; criterio: sin destellos y `fluidez_loaf_ms_max` ≤ 300 con la transición activa |
| **D9** | **Imágenes: color dominante sí; ThumbHash no (en lista); AVIF solo con medida** | (1) añadir color dominante (3 B) a `inicio.json`; (2) medir AVIF vs WebP en **50 portadas propias** (sin Deezer: 403); adoptar solo si > 20 % menos y descodifica bien en iPhone | P2 | M | ThumbHash ≈ 25 B por disco ×18.000 ≈ 450 KB sin comprimir, no compensa en la lista [cálculo propio sobre [B]]; AVIF no probado en nuestras portadas |
| **D10** | **Buscador: mantener el propio; MiniSearch solo si se pide tolerancia a erratas** | Primero decidir con el usuario si «Radiohed → Radiohead» es requisito. Si lo es: prototipo con MiniSearch (MIT, ≈ 6 kB) sobre `inicio.json` y medir tiempo de indexado y memoria en un móvil lento; el límite sigue siendo `fluidez_buscador_ms_max: 200` | P3 | M | Fuse/FlexSearch/Orama/Pagefind/sqlite-wasm descartados por tamaño, build, cabeceras o duplicación de datos (§3) |
| **D11** | **CSS moderno de mantenimiento: `@layer` y `@container`** | Envolver `styles.css` en capas (`reset, base, componentes, utilidades`) y usar `@container` en la tarjeta de disco. Comprobar soporte de `@layer` en caniuse antes (no verificado hoy) | P3 | M | No mejora velocidad; reduce guerras de especificidad en 89 KB de CSS. Criterio: capturas idénticas y `web.mjs` en verde |
| **D12** | **Medir la minificación** en publicación | En `scraper/web.py`, medir el ahorro gzip de minificar JS/CSS (herramienta Python o esbuild solo en el paso de publicación). Adoptar si ahorra > 15 % del JS comprimido | P3 | S–M | El código se sirve sin minificar (236 KB JS + 89 KB CSS) [C]; ganancia **sin medir** (estimación de memoria: 20–30 % sin comprimir, mucho menos comprimido) |
| **D13** | **Mantener `content-visibility:auto` y no virtualizar** | Afinar `contain-intrinsic-size: auto <alto medido>` por semana (C7); virtualizar solo si INP > 200 ms | P2 | S | MDN: DOM y accesibilidad intactos; Ctrl+F funciona [L] |
| **D14** | **Descartar de forma explícita** Cloudflare Pages, Speculation Rules y `scheduler.yield()` como vía principal | Anotarlo en `web.md` con la fuente. `scheduler.yield()` solo con detección y respaldo `setTimeout` si un día se mide una tarea larga | P3 | S | Cloudflare gratis: 20.000 archivos vs 75.639 [B]; Speculation Rules: sin Safari [B]; `scheduler.yield()`: sin Safari [B] |
| **D15** | **Probar `<dialog>` nativo en la ficha** (solo si se rehace) y **descartar Navigation API** | No tocar ahora; al rediseñar la ficha, evaluar `<dialog>` modal + `inert` frente a lo actual. Navigation API: no | P3 | M | Ganancia de accesibilidad/menos código [M, soporte no comprobado hoy]; Navigation API: sin beneficio para el usuario [B] |

## 12. Orden recomendado (3 tandas)

1. **Tanda A (protege lo que hay):** D2, D1, D4, D3.
2. **Tanda B (mide lo que falta):** D7, D5, D13, D8.
3. **Tanda C (mejoras con medida previa):** D9, D12, D10, D11, D6, D14, D15.

## 13. Qué NO he podido comprobar (límites)

- Tamaños exactos de Preact+htm, Lit, Svelte, Solid, Alpine, htmx, MiniSearch, Orama, FlexSearch, Fuse: las fuentes **se contradicen** (blogs de terceros). Hay que medirlos con bundlejs/Bundlephobia antes de decidir (no accesibles desde aquí).
- Eleventy, Astro, Vite, Workbox, i18next: datos **de memoria**, sin lectura hoy.
- `@axe-core/playwright`, `web-vitals`, `<dialog>`/`popover` y `@layer`: soporte y licencia **sin comprobar** hoy.
- Condiciones de uso de Deezer sobre copiar portadas: pendiente (ya anotado en `web.md`).
- Si GitHub Pages permite cabeceras personalizadas y sus límites de caché: lo asumo **[M]**.
- No medí rendimiento de nada: todo el informe es de lectura y búsqueda; ningún código ni git fue tocado.

## 14. Fuentes principales

- GitHub Pages, límites: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits [L]
- Cloudflare Pages, límites: https://developers.cloudflare.com/pages/platform/limits [B]
- web.dev INP: https://web.dev/articles/inp [L]
- web.dev bfcache: https://web.dev/articles/bfcache [L]
- Chrome, View Transitions 2025: https://developer.chrome.com/blog/view-transitions-in-2025 [L]
- Baseline View Transitions: https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available [B]
- MDN content-visibility: https://developer.mozilla.org/en-US/docs/Web/CSS/content-visibility [L]
- Playwright navegadores: https://playwright.dev/docs/browsers [L]
- Lighthouse CI: https://github.com/GoogleChrome/lighthouse-ci [L]
- axe-core: https://github.com/dequelabs/axe-core [L]
- Preact: https://github.com/preactjs/preact [L]; MiniSearch: https://github.com/lucaong/minisearch [L]; Pagefind: https://pagefind.app/docs/ [L]
- ThumbHash: https://github.com/evanw/thumbhash [B]
- Speculation Rules: https://caniuse.com/wf-speculation-rules [B]
- `scheduler.yield`: https://caniuse.com/mdn-api_scheduler_yield [B]
- Navigation API: https://web.dev/blog/baseline-navigation-api [B]
- Container queries: https://web-platform-dx.github.io/web-features-explorer/features/container-queries [B]
- Búsqueda en cliente (comparativas de terceros): https://www.pkgpulse.com/guides/fusejs-vs-flexsearch-vs-orama-client-side-search-2026 y https://devpick.pages.dev/fuse.js-vs-minisearch [B]
- sqlite-wasm persistencia: https://sqlite.org/wasm/doc/trunk/persistence.md [B]
- Accesibilidad: https://commission.europa.eu/resources/europa-web-guide/design-content-and-development/accessibility/what-accessibility_en [B]
