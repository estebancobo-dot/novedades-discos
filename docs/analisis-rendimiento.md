# Rendimiento de carga y navegación — análisis (N9.71, 13-dic-2026)

Medido en la web publicada con `tests/e2e/rendimiento.cjs` (Chromium; «móvil medio» = CPU ×4 y 4G de 9 Mbit/170 ms; «móvil lento» = CPU ×6 y 1,6 Mbit/300 ms).
Datos en `docs/rendimiento-medidas-13dic.json`. Las medidas son de un servidor de GitHub hacia un Chromium simulado: **no son las de un móvil real**; sirven para comparar antes y después.
Las columnas de «scroll», «artista» y «filtro» llevan esperas fijas de 1,2–2,5 s dentro: de ellas solo valen los KB, las peticiones y las tareas largas.

## Cómo se carga hoy (leído en `site/app.js`, `site/sw.js`, `site/index.html`)

1. `index.html` trae una **previa estática** (las primeras tarjetas escritas a mano por `scraper.web`).
2. `app.js` espera hasta **600 ms** a que lleguen las primeras portadas y entonces pide `data/inicio.json` (1,4 MB, 407 KB comprimido) con `cache: "no-cache"` (siempre revalida con el servidor).
3. Al llegar, quita la previa y pinta **7 tarjetas** y poco después **otras 158** (dos pintados seguidos → el «parpadeo»).
4. Al primer toque, scroll o tecla se pide `data/anio/2026.json` (**722 KB comprimido**, prioridad baja) y la lista se repinta.
5. Paginación: «tandas» de 30 discos (o una semana) con un botón; todo el DOM sigue ahí, sin virtualizar; cada cambio de filtro repinta la lista entera con `innerHTML`.
6. Ficha: pide `data/fichas/<mes>.json` (21 KB de media) y el año; artista: `data/artistas/<clave>.json` (1 KB de media). La ficha pinta antes de llegar el año.
7. Service worker `sw.js`: **red primero** para todo; la caché solo sirve sin conexión. No acelera nada.

## Resultados

| Perfil | Acción | LCP | CLS | Tareas largas | Peso |
|---|---|---|---|---|---|
| Móvil medio | carga en frío | 2,66 s (límite bueno 2,5 s) | 0,075 | 170 ms | 1.505 KB, 13 peticiones |
| Móvil medio | recarga con caché | 0,45 s | 0 | 47 ms | 0 KB (pero 13 peticiones) |
| Móvil medio | primer scroll | — | — | 237 ms | **423 KB** |
| Móvil medio | abrir ficha | — | — | 398 ms | 85 KB |
| Móvil lento | carga en frío | **7,3 s** | 0,075 | 244 ms | 617 KB |
| Móvil lento | primer scroll | — | — | 412 ms | **532 KB** |
| Móvil lento | abrir ficha | — | — | 631 ms | **932 KB** |
| Móvil lento | abrir artista | — | — | 808 ms | 55 KB |
| Escritorio | carga en frío | 0,27 s | 0,037 | 0 | 2.050 KB |

## Lo que dice cada medida frente a los estándares (web.dev / Core Web Vitals)

- **LCP**: en móvil medio roza el límite (2,5 s) y en móvil lento lo cuadruplica. Causas: la espera de 600 ms, el índice de 1,4 MB que se descarga y analiza antes de pintar nada real, y la previa que se tira.
- **CLS 0,075**: bajo el límite (0,1) pero es el parpadeo que ves: la previa se sustituye por las tarjetas reales dos veces.
- **Tareas largas** (> 50 ms) suben a 400–800 ms al abrir ficha y artista en móvil: el JavaScript bloquea el hilo (INP se resentiría). Se pinta con `innerHTML` y cadenas enormes.
- **Peso oculto tras el primer toque**: 423–700 KB que el usuario no pidió y que compiten con lo que sí pidió.
- **Ficha en móvil lento: 932 KB**: abrir una ficha puede descargar el año entero.
- **Caché**: 13 peticiones en recarga con 0 KB = todas revalidan; con el service worker «red primero» no hay recarga instantánea.

## Alternativas a evaluar (lo que falta del estudio)

Sin medir todavía; cada una pasa a tarea solo si la medida lo justifica:
- Esqueleto con las mismas medidas que la tarjeta real y **un único pintado** (sin previa que se tira).
- Service worker **stale-while-revalidate** para `app.js`, `styles.css`, `i18n` y los datos: pinta con lo guardado y actualiza detrás.
- `inicio.json` dividido (primera pantalla pequeña + resto) y sin `no-cache` (con ETag basta).
- Pedir la ficha/artista **al acercarse** (hover/touchstart) y la API View Transitions para que abrir/cerrar no parpadee.
- `content-visibility: auto` y listas virtualizadas en lugar de crecer el DOM; pintar por trozos con `requestIdleCallback` para no bloquear.
- Frameworks (Preact, Lit, htmx…): **sin decidir**. El problema medido es de carga y de pintado, no de falta de framework; reescribir 154 KB de `app.js` es caro. Se evalúa tras los arreglos propios con la misma batería de medidas.

## Tareas que salen

N9.73 un solo pintado sin parpadeo y sin la espera de 600 ms · N9.74 service worker stale-while-revalidate y `inicio.json` sin `no-cache` · N9.75 no descargar el año al primer toque y mover la ficha a datos por disco · N9.76 pintar por trozos / `content-visibility` (tareas largas < 100 ms) · N9.77 precarga de ficha y artista al acercarse y transición de vistas · N9.78 presupuesto de rendimiento en CI (LCP, CLS, KB) con `rendimiento.cjs`.
