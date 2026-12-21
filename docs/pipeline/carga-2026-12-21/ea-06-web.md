# ea-06-web · Estado del arte: web estática, portadas, rendimiento móvil, hosting (21-dic-2026)

Solo lectura del repo + búsquedas. VERIFICADO = leído en la fuente indicada (fecha entre paréntesis = `dateModified` de la página o fecha del artículo). NO VERIFICADO = recuerdo, inferencia o blog secundario.
Lo ya medido y decidido en `docs/web.md` (N9.91, N9.94, N9.102-4, N9.106-C) NO se repite: aquí solo se cruza.

## 0. Hallazgo principal (leer esto)
La web ya implementa casi todo lo que hoy recomienda el estado del arte para este tipo de sitio: cargador propio con IntersectionObserver y prioridades (`site/js/02-portadas.js:9-67`), ventana de tarjetas (`:68-96`), DOM estable y vistas guardadas (`:120-200`), webp en Deezer (`01-base.js:309`), copias propias webp 200/400 (`01-base.js:303-307`), `content-visibility` (`styles.css:950,953`), View Transitions, SW con SWR y caché de portadas con tope (`sw.js`), presupuestos de fluidez por fotogramas (`data/presupuesto_rendimiento.yaml`, `tests/e2e/fluidez.cjs`).
**Cambiar de framework NO mejora nada de lo medido** (el problema nunca fue el JS: 26-53 ms al pintar, docs/web.md §3.5). Lo que queda pendiente es de **bytes y origen de las imágenes**, no de arquitectura:
1. Imágenes en blanco tras scroll rápido = latencia + peso por portada de orígenes externos (Deezer mediana 688 ms vs propia 252 ms, docs/web.md C.2) y cola de peticiones. La palanca más fuerte es que **toda portada de la lista salga de nuestro dominio en webp pequeño** y que la miniatura de lista pese ≤ 8 KB.
2. El plan actual de variantes (`config.yaml:589 propias_variantes: [200, 1000]`) llevaría `site/` a 1,1-1,6 GB (> límite de 1 GB de Pages; 05-salidas.md §3.1). Hay una forma de evitarlo sin perder nitidez en la ficha (ver D3).
3. Lo "borroso" (8) y "sobredimensionado" (41) son un problema de **elegir el tamaño por tarjeta**, resoluble con `sizes` exacto y una variante intermedia de 300 px.
4. Hay un dato sin medir que condiciona todo: **WebKit/iPhone**. El usuario mira desde iPhone y `fluidez.cjs` solo mide Chromium.

## 1. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Mejora esperada |
|---|---|---|---|---|
| Listado largo | todo en DOM + `content-visibility:auto` (desde la 3.ª sección) + ventana propia que vacía tarjetas (`02-portadas.js:68`) | virtua / TanStack Virtual (v. D1) | **DESCARTAR** (mantener lo propio) | no medida; sin ganancia esperada: el cuello no es el DOM |
| Cargador de portadas | IO banda 400 % + prioridad dinámica + cancelar al parar (`02-portadas.js`) | `loading=lazy` nativo (Chrome 1250/2500 px) | **MANTENER**; PROBAR afinado (D2) | medido antes: 35→13 peticiones |
| Origen de portada | Deezer webp 250/350/500 + CAA + copias propias parciales | todo propio webp 200/300/400 en Pages (sin CDN) | **PROBAR** (D3) | 688→252 ms por portada (medido en C.2) |
| Formato | webp | AVIF solo para 1000 px | **PROBAR** con 50 muestras (D4) | no medido; blogs: −10-30 % vs webp (NO VERIFICADO) |
| Marcador | color liso `var(--linea)` (`02-portadas.js:15`) | color dominante 3 B por disco; ThumbHash solo ficha | **PROBAR** color (D5) | percepción; sin medir |
| CDN de imágenes | no | wsrv.nl · Cloudflare Images · imgproxy | **DESCARTAR** (v. D6) | — |
| Hosting | GitHub Pages (`max-age=600`, sin cabeceras propias) | Cloudflare Pages (`_headers`, Early Hints) | **PROBAR** midiendo TTFB (D7); no migrar antes | no medida |
| Speculation Rules | no | `<script type=speculationrules>` | **DESCARTAR** | 0: SPA de una página y Safari no lo trae |
| View Transitions | misma página, 2 usos | igual (Baseline) | **MANTENER** | — |
| Service worker | a mano 67 líneas | Workbox | **DESCARTAR** | — |
| Búsqueda cliente | filtro propio con texto normalizado (`06-busqueda-datos.js:69`) | Pagefind / MiniSearch / Orama / FlexSearch | **DESCARTAR** hoy; PROBAR MiniSearch solo si la búsqueda difusa se pide (D8) | no medida |
| Framework | JS clásico 9 scripts, 4.305 líneas | Astro 6 / Svelte / Preact / 11ty / htmx / Alpine | **DESCARTAR** (D9) | negativa (coste de reescribir) |
| Medida CI | `fluidez.cjs` (Chromium) + Lighthouse sobre web publicada | + WebKit, `web-vitals` v5 attribution, Lighthouse CI sobre `site/` local | **ADOPTAR** WebKit; PROBAR LHCI | cierra el hueco iPhone |
| Cabecera que cambia (CLS 0,06) | sticky + vistas distintas | reservar altura (`min-height`) / `scrollbar-gutter` | **ADOPTAR** (arreglo directo) | CLS 0,06→<0,01 (esperado, sin medir) |

## 2. Detalle por alternativa

### D1 · Virtualización (virtua, TanStack Virtual, lit-virtualizer, content-visibility)
- Fuentes: búsqueda 21-dic-2026 → github.com/inokawa/virtua (README: ~3 kB por componente, ~5 kB React, según su propio README); benchmarks espejo de TanStack: montaje casi igual a 1k/10k ítems con altura dinámica, virtua gana solo en 100k+ ítems fijos (VERIFICADO a nivel de resultado de búsqueda, cifras de tamaño discrepantes entre fuentes: NO VERIFICADO el número exacto). tanstack.com/blog/tanstack-virtual-perf-and-ios (19-may-2026, VERIFICADO): arregla el inercial de iOS en listas de altura dinámica; lo logra aplazando escrituras de `scrollTop` hasta que el dedo se levanta. Lección: **virtualizar con altura dinámica en iOS es exactamente donde fallan las librerías**.
- Qué resuelve: DOM pequeño con 10⁴-10⁵ filas. Nuestro listado tiene ≤ 3.500 nodos tras 3 scrolls (docs/web.md C.2) y ya hay ventana propia.
- Integración: habría que reescribir `pintarLista`/`03-listado.js` y romper Ctrl+F, foco, vistas guardadas y la piscina de imágenes (`02-portadas.js:120-150`). Librerías son React/Vue/Svelte/Solid/vanilla-core (virtual-core); coste ≥ 1 semana + riesgo alto.
- Veredicto: **DESCARTAR**. Medida barata si se dudase: `fluidez.cjs` ya cuenta nodos y LoAF; si LoAF < 100 ms y nodos < 1.500 no hay problema de DOM.

### D2 · Cargador de portadas y lazy nativo
- Fuente: web.dev/articles/browser-level-image-lazy-loading (VERIFICADO hoy): Chrome carga lazy a 1250 px (4G) o 2500 px (3G-) de la pantalla, umbrales fijos; Chrome 121 igualó el scroll horizontal. Nuestra banda 400 % (`02-portadas.js:61-64`) equivale a ≈ 4 pantallas, más ancha que Chrome; coincide con docs/web.md N9.111.
- Safari/iOS: hilos de WebKit Bugzilla 226221, Apple forums 763055 y 681328 (VERIFICADO que existen; el contenido es anecdótico): imágenes que desaparecen con `loading=lazy` en iOS, posible presión de memoria; `decode()` en muchas a la vez puede bloquear Safari (NO VERIFICADO el límite de ~20). Nosotros no usamos `loading=lazy` salvo en `04-vistas.js:107`; la ventana (`ventanaSoltar`) conserva nodos, lo cual es lo prudente en iOS.
- Mejoras concretas (PROBAR, cada una = 1 variable en `fluidez.cjs`, 3 min): (a) limitar peticiones simultáneas de portada a 6-8 con cola (hoy `EN_VUELO` no tiene tope, `:12`), porque en HTTP/2 las visibles compiten con las lejanas; (b) en `alPararScroll` ya se cancelan las lejanas: medir si bajar el umbral de 120 ms a 80; (c) `decoding="async"` ya está. Riesgo: tocar el cargador sin WebKit en CI (ver D10).
- Veredicto: MANTENER; (a) PROBAR.

### D3 · Origen y tamaños de portada (lo de mayor impacto)
- Hoy: propias `img/p/<hash>.webp` 400 px (media 16 KB) y `-200` (media 6,1 KB, medido en 05-salidas.md) + `-1000` planificada; Deezer 250/350/500 webp (`01-base.js:309`); `sizes` = `TAMANOS`.
- Problema 1 (tamaño de Pages): `propias_variantes [200,1000]`: −1000 aporta +0,5-1,0 GB (05-salidas.md §3.1) → viola 1 GB. Fuente del límite: docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits (VERIFICADO hoy: sitio 1 GB, ancho de banda 100 GB/mes blando, despliegue 10 min, 429 posible).
- Hallazgo: `01-base.js:249-251` ya pide la grande de la ficha a Deezer en `1000x1000 … .webp` (47 KB, medido en N9.95). **No hace falta copiar -1000 de los 4.901 discos Deezer**; solo de los ≈ 600 con portada CAA/revistas (336+265, 05-salidas.md §2) y aun así a 800 px. Eso baja la proyección a ≈ +60 MB (−200) + ≈ 30 MB (−800 de unos 600) en vez de 0,5-1,0 GB.
- Problema 2 (borrosas): tarjeta ≈ 185 css px × 2,6-3 = 480-555 px físicos; 400 px base es 20-28 % corta, 200 px no sirve más que para las miniaturas de 56-112 px. Propuesta: lado de tarjeta **480 px** para los 400 más vistos (ventana inicial) o variante 320/480; coste ≈ ×1,4 bytes (≈ 23 KB). PROBAR con 8 borrosas conocidas: abrir las 8 y comparar a ojo/SSIM.
- Problema 3 (41 sobredimensionadas): corregir `sizes` por contenedor (miniaturas 56-112 px deben recibir `-200`; artistas, listas, calendario). Comprobación automática: en `fluidez.cjs` comparar `naturalWidth` con `clientWidth*dpr` y fallar si ratio > 2 (la medida ya se hace en el e2e de rendimiento).
- Cómo cambia la latencia: C.2 midió 688 ms (Deezer) vs 252 ms (propia). Con 18.000 discos × 16-23 KB = 290-420 MB (ver tamaño total en tarea N9.2xx de presupuesto).
- Condición pendiente C8 (NO resuelta): leer las condiciones de Deezer sobre guardar imágenes (docs/web.md C.2/C.7) antes de ampliar la copia de Deezer. Las 4.901 ya copiadas dependen de eso.
- Veredicto: **PROBAR** (barato): generar a mano 100 portadas en 480 px y medir el scroll rápido con `fluidez.cjs` (portadas propias vs simuladas Deezer).

### D4 · AVIF
- Fuentes: web.dev/learn/images/avif y blogs 2026 (modpagespeed.com/blog/avif-vs-webp-2026, dev.to swapfileio) — cifras discrepantes: AVIF 93-96 % de soporte, WebP 96-97 %, AVIF Safari desde 16.4 (marzo 2023) (VERIFICADO que las fuentes lo dicen; el % exacto NO VERIFICADO, hay que mirar caniuse.com/avif). Deezer devuelve 403 para AVIF (medido, docs/web.md §3.4).
- Integración: `scraper/portadas.py` (`copiar_propias`, `copiar_variantes`) con Pillow (Pillow ≥ 11 trae AVIF; NO VERIFICADO la versión mínima) o `pillow-avif-plugin`; `<picture>` o `srcset` con `type`. Doble ficheros ⇒ más tamaño en Pages salvo que reemplace.
- Coste: codificar AVIF es mucho más lento (blogs); solo viable para ≈ 600-9.000 portadas con `-1000/-800`.
- Veredicto: **PROBAR** con 50 portadas de 400 px: si AVIF < 70 % del webp con SSIM igual, usar AVIF solo para la variante grande; si no, DESCARTAR. No tocar el resto.

### D5 · Marcadores (LQIP, BlurHash, ThumbHash, color dominante)
- Fuente: github.com/evanw/thumbhash (VERIFICADO hoy): MIT; "más detalle en el mismo espacio" que BlurHash, codifica la proporción y colores más fieles; parámetros no configurables. El tamaño en bytes y la API `thumbHashToDataURL` no se pudieron leer en esa página (NO VERIFICADO; docs/web.md dice ≈ 25 B).
- Dónde: `scraper/web/` añade el campo al índice; `ponerMarcador` (`02-portadas.js:15`) usaría el color. Coste: calcular desde las copias propias (sin red extra, porque ya están en `site/img/p`): ≈ 18.000 × 3 B = 54 KB sin comprimir en `inicio*.json`. ThumbHash 18.000 × 25 B = 450 KB: NO compensa en lista; sí en ficha.
- Veredicto: **PROBAR color dominante** (3 B). Medir CLS y "tiempo con portada gris", no LCP. No añadir librería de decodificación en la primera pantalla.

### D6 · CDN/transformación de imágenes (wsrv.nl, Cloudflare Images, imgproxy)
- wsrv.nl (wsrv.nl, docs/ leídas hoy, VERIFICADO): servicio abierto (BSD-3, nginx+libvips), cacheado por Cloudflare; **sin política de uso, límites ni precio publicados**; formatos documentados JPEG/PNG/WebP/GIF/TIFF/BMP/PDF/SVG (AVIF y calidad no aparecen en la documentación leída). Es un servicio de un tercero sin SLA: nuestras portadas dependerían de él → riesgo alto para un sitio que ya depende de Deezer. **DESCARTAR** como dependencia de producción; válido solo como herramienta de prueba.
- Cloudflare Images (developers.cloudflare.com/images/pricing/, 8-dic-2026, VERIFICADO): 5.000 transformaciones únicas gratis al mes por combinación fuente+parámetros; al pasarlas **no se cobra**, las nuevas dan error 9422 y las ya en caché siguen sirviéndose. Con 18.000 discos × ≥ 2 tamaños = 36.000 > 5.000 ⇒ no cabe. **DESCARTAR**. (Si requiere zona propia: NO VERIFICADO.)
- imgproxy: requiere servidor propio; no hay donde correrlo gratis y siempre activo. **DESCARTAR**.
- Alternativa gratuita ya en el repo: Pillow en Action (`copiar_propias`) → ficheros estáticos en Pages. Es la mejor opción y no añade dependencia externa.

### D7 · Hosting: GitHub Pages vs Cloudflare Pages (Netlify/Vercel hobby: NO investigado a fondo)
- Cloudflare Pages Free (developers.cloudflare.com/pages/platform/limits/, 28-nov-2026, VERIFICADO): **20.000 ficheros por sitio**, 25 MiB por fichero, 500 builds/mes, `_headers` hasta 100 reglas. Early Hints automático (developers.cloudflare.com/pages/configuration/early-hints/, 30-nov-2026, VERIFICADO): se generan desde `<link rel=preload|preconnect|modulepreload>`, y los `fetchpriority`/`crossorigin` se omiten.
- **Incompatible hoy**: nuestro `site/` tiene 75.641 ficheros (05-salidas.md §0) > 20.000. Migrar exigiría reducir ficheros (consolidar `d/` y `data/d/` en paquetes) o usar Workers/R2 (otro modelo, NO analizado). Ancho de banda "ilimitado" sale de blogs (NO VERIFICADO en doc oficial).
- Ventajas reales de GitHub Pages para nosotros: cero configuración, la Action de datos ya despliega ahí, 1 GB (aprieta con portadas) y 100 GB/mes blando.
- Veredicto: **PROBAR solo la medida** (tarea C2 ya propuesta): TTFB de `index.html` y de `inicio.json` desde 3 regiones (curl). Si TTFB < 20 % del LCP, descartado. **No migrar**: el límite de 20.000 ficheros lo impide sin rediseño.

### D8 · Búsqueda cliente
- Pagefind (pagefind.app/docs, VERIFICADO hoy): indexa HTML estático tras el build, bundle estático con "chunks" (ejemplo: 2.496 páginas, 27 chunks); versión 1.5.0 con Component UI. Encaja con `site/d/*.html` (18.088 páginas) pero añadir 18.000 páginas al índice sube el tamaño de Pages y mezcla con la búsqueda por filtros actual (artista, género, sello).
- MiniSearch (github.com/lucaong/minisearch, VERIFICADO): v7.2.0 en el README, MIT, prefijo, difusa, `autoSuggest`; índice en memoria "que cabe en el proceso". FlexSearch/Orama: tamaños de librería de blogs contradictorios (Orama ≈ 22 KB, FlexSearch ≈ 6 KB; NO VERIFICADO); **no hay medida de índice de nadie para este volumen** (la búsqueda de resultados no dio cifras).
- Hoy: normalizar una vez y filtrar con `includes` (`06-busqueda-datos.js:69`), 213 ms → mejorado en N9.102-4.1; filtrar 7.125 discos ≈ 0 ms (docs/web.md §3.5).
- Veredicto: **DESCARTAR**. Una prueba barata cuando el usuario se queje de typos: construir MiniSearch con 18.000 `{artista,titulo}` en Node (2 min) y medir tiempo de índice y consulta con CPU ×4.

### D9 · Cambio de framework (Astro, 11ty, Svelte, Preact, Alpine, htmx)
- Astro 6 (astro.build/blog/astro-6, astro-610 vía búsqueda; VERIFICADO que existe 6.0/6.1 y exige Node ≥ 22; 6.1: el Client Router omite su animación si el navegador ya hace una, p. ej. gesto de iOS). Una v7 aparece en un changelog de terceros (NO VERIFICADO).
- Qué ganaría el proyecto: HTML prerenderizado (ya lo hace `scraper/web/previa.py`), islas (la web es una sola isla), enrutado (ya hay `history` propio). Qué perdería: 9 scripts clásicos probados con 497 comprobaciones de `web.mjs` (3.295 líneas), vistas guardadas, piscina de imágenes, SW con hashes por `index.html` (`scraper/web/manifiesto.py`).
- Coste estimado: 2-4 semanas de trabajo + regresiones en fluidez; beneficio medible previsto: 0 en LCP/INP, porque el JS pintado cuesta 26-53 ms (docs/web.md §3.5). Los blogs que dan "−94 %" miden cosas distintas (docs/web.md C.2).
- Svelte/Preact: solo DOM diffing; ya cubierto por `plantilla()`/`PISCINA_IMG` (`02-portadas.js:124-145`). htmx/Alpine: pensados para servidor / interactividad ligera; no aportan.
- Veredicto: **DESCARTAR todos. Es un error** (ver §4).

### D10 · Medida y CI
- web-vitals v5 (github.com/GoogleChrome/web-vitals, VERIFICADO hoy): ~3 KB brotli, build `attribution` ~1,5 KB más, `INP.attribution.longAnimationFrameEntries` con LoAF; **Safari soporta INP, LCP, FCP, TTFB; CLS solo Chromium**.
- Lighthouse CI (github.com/GoogleChrome/lighthouse-ci, VERIFICADO hoy: 7,2k estrellas, workflow con `@lhci/cli@0.18.x`; fecha de última publicación no visible). Útil para aserciones en `site/` local servido; ya hay Lighthouse en `semanal.yml` sobre la web publicada anterior (05-salidas.md §3.3: mide lo viejo).
- Playwright trae WebKit: `fluidez.cjs` hoy `chromium` (`tests/e2e/fluidez.cjs:10`). Ejecutar en `webkit` (no mide GPU/memoria de iPhone real; NO VERIFICADO cuánto se parece) cubre el 80 % del riesgo de iOS: comportamiento de IO, decode, `content-visibility`.
- Veredicto: ADOPTAR WebKit + `web-vitals` attribution en Playwright (INP real con LoAF) ; PROBAR LHCI contra `site/` local con 3 ejecuciones y aserción de aviso (no bloqueo) hasta ver varianza.

### D11 · Resto de temas pedidos
- **View Transitions** (developer.chrome.com/docs/web-platform/view-transitions, VERIFICADO): misma página: Chrome 111, Firefox 144, Safari 18; entre documentos: Chrome 126, Safari 18.2, Firefox 162. Ya usadas en misma página. MANTENER; no migrar a multipágina.
- **Speculation Rules** (caniuse.com/wf-speculation-rules + bugs.webkit.org 312221 y 295193, VERIFICADO solo a nivel de resultado de búsqueda): Safari iOS no soportado hasta 26.5; WebKit abr-2026 deshabilitó `prefetch` por regresiones; Mozilla (5-may-2026) lo da como "implementando". Sitio de una sola página ⇒ nada que precargar. DESCARTAR.
- **Workbox**: no leído. El SW propio hace SWR, caché de portadas con tope 400 y limpieza por hash en 67 líneas (`sw.js`); Workbox añade build. DESCARTAR.
- **Sprites / mosaicos de portadas**: no encontrado ejemplo en producción para listados de miles; rompe `srcset` y la caché por disco. No investigado a fondo; DESCARTAR sin medida.
- **bfcache**: no medible en Playwright; revisar con Chrome real (DevTools → Application → Back/forward cache). Barato y de alto valor en móvil. PROBAR a mano 1 vez.

## 3. Las 5 decisiones de mayor impacto, en orden, con prueba barata

1. **Poner WebKit en `fluidez.cjs` y `web-vitals` (INP con LoAF)** — hoy no se sabe cómo va en iPhone. Prueba: `npx playwright install webkit` + ejecutar `node tests/e2e/fluidez.cjs --veces 3` con `webkit`; 10 min. Éxito: mismas métricas sin romper presupuestos; si fallan, ese es el defecto real del usuario.
2. **Quitar `-1000` de las copias de portadas con Deezer y limitar a 800 px las CAA/revistas** (`config.yaml:589`, `copiar_variantes`). Prueba: `python -m scraper.portadas --seco` (tarea nueva) calcula tamaño proyectado de `site/img/p`; debe quedar < 0,6 GB en total de `site/`. 5 min, sin red.
3. **Tamaño de tarjeta 480 px + `sizes` exacto + comprobador de sobredimensionado** (resuelve borrosas y las 41 sobredimensionadas). Prueba: 100 portadas locales en 480 px, ejecutar `fluidez.cjs` y la comprobación `naturalWidth ≤ 2·clientWidth·dpr`; 15 min.
4. **Cola máxima de peticiones simultáneas de portada (6-8) + prioridad "visible primero"** (`02-portadas.js:12-30`). Prueba: `fluidez_scroll_250_pct` (hoy mín. 15 %, medido 67) y `scroll_3s_pct` en 3 ejecuciones con red de 9 Mbit; 10 min; solo se adopta si sube el % a 250 ms sin subir KB.
5. **Reservar altura de la cabecera/ficha de artista y color dominante** (CLS 0,06 y portadas grises). Prueba: `fluidez_cls_milli_max` (hoy 10) con recorrido a artista en móvil medio; 5 min. El arreglo es CSS (`.artista-cab{min-height:…}` y `scrollbar-gutter:stable` en `html`; NO VERIFICADO que la causa sea la altura de la cabecera: confirmar con el diagnóstico de `F.altos` de `fluidez.cjs:55-60`).

Después, en paralelo y con medida previa: AVIF en variante grande (D4), TTFB en Cloudflare (D7), MiniSearch solo si hay queja de typos (D8).

## 4. Errores que serían adoptar aunque estén de moda
- **Reescribir en Astro/Svelte/Preact** (D9): 2-4 semanas, 0 ganancia medible, pierde 497 comprobaciones y la piscina de imágenes.
- **Librería de virtualización** (D1): en iOS las listas de altura dinámica son precisamente donde falla el inercial (TanStack lo arregló solo en may-2026) y rompe Ctrl+F/foco; el DOM no es el problema.
- **Delegar portadas en wsrv.nl o Cloudflare Images** (D6): wsrv.nl no publica límites ni SLA; Cloudflare Images gratis tope 5.000 transformaciones.
- **Migrar a Cloudflare Pages ya**: 75.641 ficheros > 20.000 (D7).
- **Speculation Rules / Early Hints como prioridad**: Safari no los soporta o no aplican a una SPA en GitHub Pages.
- **Workbox, Pagefind sobre 18.000 páginas, ThumbHash en la lista** (peso y complejidad sin ganancia medida).
- **`decode()` masivo contra el blanco de iOS**: hay reportes de que no elimina el blanco y de que decodificar muchas a la vez causa memoria alta/cuelgues en Safari (WebKit Bugzilla 226221; NO VERIFICADO el umbral).

## 5. Tareas nuevas para `data/tareas.yaml` (ids propuestos)

| id | que | valida | cambios | prioridad |
|---|---|---|---|---|
| N9.2201 | `fluidez.cjs` también en WebKit (Playwright) y con `web-vitals` v5 attribution (INP/LoAF) en 3 recorridos | informe con LCP/CLS/INP en Chromium y WebKit; presupuestos aplicados a ambos | `tests/e2e/fluidez.cjs`, `package.json`, `data/presupuesto_rendimiento.yaml` | alta |
| N9.2202 | Política de variantes: sin `-1000` si la portada es de Deezer; `-800` para CAA/revistas; tope de tamaño de `site/img` en config y alarma en `validar` | `python -m scraper.portadas --seco` imprime MB proyectados; `validar` falla si `site/` > 90 % de 1 GB | `data/config.yaml:589`, `scraper/portadas.py:413`, `scraper/validar.py` (`almacen.alarmas_limites`) | alta |
| N9.2203 | Lado de tarjeta 480 px y `sizes` exacto por contenedor; comprobación de sobredimensionadas/borrosas por `naturalWidth` frente a `clientWidth·dpr` | e2e: 0 imágenes con ratio > 2 y 0 con ratio < 0,9 en lista/artista/ficha | `scraper/portadas.py`, `site/js/01-base.js:303-312`, `tests/e2e/fluidez.cjs` | alta |
| N9.2204 | Cola de peticiones de portada con tope 6-8 y prioridad por visibilidad | `fluidez_scroll_250_pct_min` sube sin aumentar `fluidez_scroll_kb_max` | `site/js/02-portadas.js` | media |
| N9.2205 | Cabecera/ficha de artista con altura reservada para CLS < 0,01 | `fluidez_cls_milli_max` = 10 también en el recorrido «abrir artista» | `site/styles.css:67,875`, `site/js/05-artista.js` | media |
| N9.2206 | Color dominante (3 B) por disco en el índice como marcador | CLS y «portadas grises a 250 ms» en `fluidez.cjs` | `scraper/web/fichas.py`, `site/js/02-portadas.js:15` | media |
| N9.2207 | Prueba AVIF vs webp con 50 portadas (tamaño y SSIM) para la variante grande | tabla de KB y SSIM; adoptar solo si < 70 % | script `scripts/` (no producción) | baja |
| N9.2208 | TTFB desde 3 regiones de GitHub Pages (index.html, inicio.json) y decisión Cloudflare Pages (límite 20.000 ficheros) | tabla; si TTFB < 20 % del LCP, cerrar descartado | script sin red a producción; solo curl | baja |
| N9.2209 | Comprobar bfcache con Chrome real y registrar el resultado como dato | fichero `data/*.yaml` con resultado y fecha | `docs/web.md` | baja |
| N9.2210 | Condiciones de Deezer sobre imágenes (C8 sin cerrar) antes de seguir copiando sus portadas | sección con enlace y fecha en `docs/fuentes-y-generos.md` | docs | alta (bloquea D3) |

## 6. Límites de este informe
- No se midió nada en el móvil del usuario ni en iPhone; todo cruce con `docs/rendimiento-medidas-13dic.json` (móvil medio: LCP 2.656 ms, CLS 0,075, 1.505 KB en frío) es sobre una medida de hace 8 días.
- Vercel/Netlify hobby no se investigaron (no hay motivo para migrar). Sprites y Workbox: no leídos.
- Cifras de AVIF, tamaño de bundles de librerías de búsqueda y ancho de banda ilimitado de Cloudflare: de blogs, NO VERIFICADO.
- WebFetch resume con un modelo pequeño: cuando dijo "no mencionado" no significa que no exista en la página completa.

## 7. Escala y extensión (requisito nuevo: 5-10 años de discos, módulos nuevos)

Base medida hoy (05-salidas.md): 18.091 discos (2025: 9.220 · 2026: 8.637), ≈ 9.000/año; `site/` 458 MB y 75.641 ficheros ≈ **25 KB y 4,2 ficheros por disco**; `discos.json` 71,5 MB; `anio/2025.json` 3,14 MB de 4,0 MB de presupuesto. Config ya parametrizada: `data/config.yaml:5-8` (`ventana.meses_atras`, `anios_completos: [2025, 2026]`), `listas_anuales_desde: 2019`; fases en una lista `FASES` (`scraper/pipeline.py:40-55`).
Extrapolación lineal (cálculo mío, no medido): 

| Años | Discos | `site/` | Ficheros | `discos.json` | Consecuencia |
|---|---|---|---|---|---|
| 2 (hoy) | 18 k | 0,46 GB | 76 k | 72 MB | ya en el límite (1 GB con portadas planeadas) |
| 5 | 45 k | 1,1 GB | 190 k | 180 MB | **supera 1 GB de Pages y 100 MB de git** |
| 10 | 90 k | 2,3 GB | 380 k | 360 MB | imposible en GitHub Pages tal como está; Cloudflare Pages (20.000 ficheros) también |

**Conclusión: la arquitectura «todo en `site/`» no escala a 5-10 años; sí escala si se separa «reciente» de «archivo».** Recomendaciones (todas configurables en `data/*.yaml`, sin tocar el núcleo):
1. **Datos por año (ya existe `site/data/anio/<año>.json`)**: se carga solo el año pedido. Con 10 años son 10 ficheros ≈ 3 MB cada uno comprimidos 0,7 MB; el presupuesto (`manifiesto.py`) ya falla si uno pasa de 4 MB. Mantener y partir por mitad de año si pasa del 70 % (config `web.anio_particion: semestre`). Añadir un año = añadirlo a `ventana.anios_completos`; **probar** con 2024 en 1 ejecución parcial (`--fechas`) midiendo MB y minutos.
2. **Nivel de detalle por antigüedad (política en YAML)**: `web.niveles: [{hasta_meses: 6, portada_propia: true, pagina_d: true, ficha_json: true}, {hasta_meses: 36, portada_propia: false, pagina_d: true}, {mas_antiguo: {portada: hotlink, pagina_d: false, ficha_json: true}}]`. Así el coste por disco antiguo baja de ≈ 25 KB a ≈ 4 KB. Esto mantiene `site/` < 0,9 GB con 10 años (cálculo: 9.000×25 KB reciente + 81.000×4 KB ≈ 0,55 GB; NO medido). Las `d/*.html` de archivo pueden quedar solo en el sitemap por años (partición `sitemap-<año>.xml`).
3. **Git**: `discos.json` monolítico bloquea a ≈ 25.000 discos (100 MB, 05-salidas.md §3.2). Pasar a **un fichero por año** `data/discos/<año>.json` (el almacén ya existe) y que `web` lea por año. Esto además hace incremental la web (solo se regenera el año tocado).
4. **Imágenes**: las copias propias (`img/p`, 16 KB) solo para el nivel reciente; para antiguos, Deezer directo con webp (ya soportado, `01-base.js:309`). Con 90.000 discos × 16 KB = 1,4 GB: no cabe; con solo 2 años + «reseñados» ≈ 0,3 GB.
5. **Buscador**: con 90.000 discos el filtro propio (`includes` sobre texto normalizado) sigue siendo rápido, pero el índice debe cargarse por año y bajo demanda; aquí SÍ pasaría a valer la pena probar **Pagefind** (índice en trozos que se bajan por consulta) o MiniSearch por año. Prueba barata: sintetizar 90.000 entradas y medir tiempo de consulta con CPU ×4 (5 min, Node). Hoy no se adopta.
6. **Hosting**: el criterio de cambio pasa a ser «`site/` > 0,8 GB o > 100.000 ficheros». Con la política 2 no se llega; si llegara, la salida es separar el archivo en un segundo sitio (otro repositorio de Pages o Cloudflare Pages para `/archivo/`; NO analizado en detalle) y enlazar. La web no es un framework, así que dividir por rutas es barato.
7. **Tiempos de Action**: la recogida de un año nuevo cuesta lo medido para 2025 (≈ 2 días en MusicBrainz, ver informes 01/04); por eso añadir años debe ser **una carga aparte y reanudable** (`anios_completos` + `--fechas`), no la carga normal. Las fases de salida (`web` 29 s, `portadas` por tandas) escalan lineal: `web` 10 años ≈ 2,5 min si se hace incremental por año; sin incremental ≈ 2,5 min igualmente (cálculo, no medido).

### Extensibilidad: añadir una entidad (p. ej. lista de sellos) o una fase sin tocar el núcleo
- Hoy el campo `sello` ya existe en disco (`scraper/web/feeds.py:48`, filtro «sello» en `claveVista`, `02-portadas.js` lista de campos) pero **no hay una entidad «sello» con página propia**: es un string.
- Patrón recomendado (el mismo que ya usa «artistas»: `scraper/artistas.py` → `site/data/artistas/` + `site/a/*.html` + `ARTISTAS` en la web): **definir en `data/entidades.yaml`** cada entidad `{id: sello, campo: sello, clave: slug, fuentes: [musicbrainz_label], pagina: true, rss: true, ics: false, presupuesto_kb: {indice: 200, ficha: 60}}` y que `scraper/web/` genere para cada entidad declarada el mismo conjunto (índice, ficha, página estática, sitemap) con **una sola función genérica** `escribir_entidad(cfg, discos)`. Hoy `fichas.py` y `artistas.py` son dos copias del mismo patrón (NO verificado que sean idénticas; leer antes de generalizar).
- **Registro de fases**: `FASES` es una lista en código (`pipeline.py:40`). Pasarla a `data/fases.yaml` `{nombre, modulo, depende_de, critica, tope_min, entradas, salidas}` y comprobar en un test que cada fase declara entradas/salidas (contrato) permite añadir `sellos` sin editar `pipeline.py`. Es lo que hacen Dagster/Prefect/dbt (ver informe 06-infra; no revalidado aquí). Riesgo: mover orden a YAML sin test de dependencias.
- **Fuentes**: añadir una fuente = entrada en `data/fuentes.yaml` + módulo con una interfaz fija (`recoger(ventana) -> list[Candidato]`); ya existe la idea en 01-recoger.md. Para la web, la única regla nueva es que cada tipo de fichero nuevo entre en `manifiesto.py` con presupuesto (lo exige ya `escribir_manifiesto`).
- **Web**: cada vista nueva (sellos) = un `data-vista` y un módulo `site/js/NN-sellos.js` (la web ya son scripts clásicos numerados y `index.html` los pone con hash). Sin framework no hace falta registro; basta una tabla `VISTAS` en `04-vistas.js`. Coste de añadir sellos en la web ≈ 1 paso de código tomando `05-artista.js` (281 líneas) como plantilla.
- **Contratos**: `data/contratos.yaml` ya existe (`:84 pages_bytes`). Añadir ahí por entidad: campos obligatorios, tamaño máximo, y que `validar` falle si una entidad declarada no genera su carpeta.

### Cómo se comporta cada alternativa de este informe con 5-10 años
| Alternativa | 5-10 años | Nota |
|---|---|---|
| Listado con ventana/`content-visibility` | bien: se pinta una semana/año a la vez, DOM acotado | virtualizar sigue sin hacer falta si se pagina por semanas |
| Variantes de portada (-200/-1000) | **no escala** (1,1-1,6 GB a 2 años) | política por nivel de antigüedad (punto 2) |
| Copias propias de portada | solo reciente | archivo con hotlink webp |
| Cloudflare Pages | peor: 20.000 ficheros | solo si el archivo va a otro sitio o a ficheros agrupados |
| Pagefind/MiniSearch | empieza a compensar con ≥ 50.000 discos | probar a esa escala sintética |
| Framework nuevo | sigue sin ayudar; la escala es de datos y bytes | — |
| AVIF | ahorra solo si se usa en lo reciente | — |

### Tareas nuevas (añadir a la lista de §5)
| id | que | valida | cambios | prioridad |
|---|---|---|---|---|
| N9.2211 | Política de detalle por antigüedad (`web.niveles` en config): portada propia, `d/`, ficha por nivel | prueba con datos sintéticos de 10 años: `site/` < 0,9 GB y < 100.000 ficheros | `data/config.yaml`, `scraper/web/principal.py`, `scraper/portadas.py` | alta |
| N9.2212 | `discos` por año en git y en la web (`data/discos/<año>.json`) en lugar de un monolito | `discos.json` ausente; ningún fichero de `data/` > 50 MiB con 10 años sintéticos | `scraper/almacen.py`, `scraper/web/*` | alta |
| N9.2213 | `data/entidades.yaml` + `escribir_entidad` genérica (sello como primera entidad nueva, artista como segunda) | añadir una entidad de prueba solo en YAML genera índice, ficha, página y entra en el manifiesto | `scraper/web/`, `data/entidades.yaml`, `site/js` | media |
| N9.2214 | `data/fases.yaml` con entradas/salidas/dependencias y test de contrato | `tests/`: cada fase declara sus ficheros; añadir una fase de prueba sin editar `pipeline.py` | `scraper/pipeline.py:40` | media |
| N9.2215 | Prueba sintética de escala: generar 90.000 discos y medir `web`, tamaño, búsqueda (Pagefind/MiniSearch) y presupuesto | tabla de minutos/MB/ms en 1 ejecución local < 10 min | `scripts/escala_sintetica.py` | media |
| N9.2216 | Partición de `anio/<año>.json` por semestre configurable cuando pase del 70 % del presupuesto | prueba con año sintético de 20.000 discos | `scraper/web/principal.py`, `manifiesto.py` | baja |
