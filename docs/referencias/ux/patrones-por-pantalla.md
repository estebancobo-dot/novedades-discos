# Estado del arte de UX/UI por pantalla — Cara A (21-dic-2026)

Informe 03 del estudio «uxarte». Solo lectura: no se ha tocado código ni git.
Esfuerzo: **S** = menos de medio día · **M** = 1–2 días · **L** = 3 días o más.

## 0. Cómo leer esto (honestidad)

**Qué se leyó de verdad** (texto devuelto por la herramienta, hoy 21-dic-2026; la herramienta resume con un modelo pequeño, así que las «citas» son las que ella devolvió, no las he contrastado palabra por palabra con el original):

| Id | Fuente | Estado |
|---|---|---|
| S1 | [NN/g — Skeleton screens](https://www.nngroup.com/articles/skeleton-screens/) | leída entera |
| S2 | [NN/g — Bottom sheet](https://www.nngroup.com/articles/bottom-sheet/) | leída entera |
| S3 | [NN/g — Onboarding tutorials](https://www.nngroup.com/articles/onboarding-tutorials/) | leída entera |
| S4 | [NN/g — Mobile tables](https://www.nngroup.com/articles/mobile-tables/) | leída entera |
| S5 | [W3C APG — Combobox](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/) | leída entera |
| S6 | [web.dev — Optimize CLS](https://web.dev/articles/optimize-cls) | leída entera |
| S7 | [web.dev — Optimize LCP](https://web.dev/articles/optimize-lcp) | leída entera |
| S8 | [NN/g — Mobile navigation patterns](https://www.nngroup.com/articles/mobile-navigation-patterns/) | leída entera |
| S9 | [NN/g — Site search suggestions](https://www.nngroup.com/articles/site-search-suggestions/) | leída entera |
| S10 | [NN/g — Infinite scrolling tips](https://www.nngroup.com/articles/infinite-scrolling-tips/) | leída entera |
| S11 | [Smashing — Pagination, infinite scroll o «Cargar más» (Baymard, 2016)](https://smashingmagazine.com/2016/03/pagination-infinite-scrolling-load-more-buttons) | leída entera (estudio de e-commerce de 2016: aplicarlo con cautela) |
| S12 | [NN/g — Filters vs facets](https://www.nngroup.com/articles/filters-vs-facets/) | leída entera |
| S13 | [NN/g — Response times: 3 limits](https://www.nngroup.com/articles/response-times-3-important-limits/) | leída (resumen corto) |
| S14 | [NN/g — Empty states](https://www.nngroup.com/articles/empty-state-interface-design/) | leída entera |
| S15 | [NN/g — Mobile subnavigation](https://www.nngroup.com/articles/mobile-subnavigation/) | leída entera (no habla de chips) |
| S16 | [NN/g — Modal vs nonmodal](https://www.nngroup.com/articles/modal-nonmodal-dialog/) | leída entera |
| S17 | [NN/g — Cards](https://www.nngroup.com/articles/cards-component/) | leída entera |
| S18 | [NN/g — Sticky headers](https://www.nngroup.com/articles/sticky-headers/) | leída entera |
| S19 | [NN/g — Taxonomy 101](https://www.nngroup.com/articles/taxonomy-101/) | leída entera (no da cifras de profundidad) |
| S20 | [NN/g — Search: visible and simple](https://www.nngroup.com/articles/search-visible-and-simple/) | leída entera (no da ancho en caracteres) |
| S21 | [NN/g — Progress indicators](https://www.nngroup.com/articles/progress-indicators/) | leída entera |
| S22 | [Laws of UX (portada)](https://lawsofux.com/) | solo los enunciados de una línea, no los artículos |
| S23 | [The A11Y Project — Checklist](https://www.a11yproject.com/checklist/) | leída (resumen); no trata diálogos ni «live regions» |
| S24 | [Refactoring UI (web)](https://www.refactoringui.com/) | solo página de venta; **sin contenido citable salvo «use fewer borders»** |

**Ya leídas en el estudio anterior** (`docs/web.md`, «Guías de usabilidad y accesibilidad», N9.16; las doy por buenas, no las he releído hoy): WCAG 2.2 2.5.8 (objetivo 24×24 px), 2.4.11 (foco no oculto), 1.4.3 / 1.4.11 (contraste), APG diálogo modal y pestañas, NN/g *User Intent Affects Filter Design*, Baymard *What Is an Ecommerce Filter?* y *Applied Filters* (parcial).

**NO leído (no se usa como regla; solo «de memoria», marcado así):**

| Fuente | Motivo |
|---|---|
| Material Design 3 (navigation bar, chips, bottom sheets, search) | `m3.material.io` devuelve solo el título (se carga con JavaScript). |
| Apple HIG (tab bars, etc.) | Igual: solo el título. |
| Baymard autocompletado (363/359/404) y su blog de «load more» | De pago o la herramienta devolvió solo la portada. De la búsqueda solo vi extractos de terceros: «4–8 sugerencias en móvil» (Baymard, **de segunda mano**). |
| Smashing — calendarios / listados | La búsqueda no encontró un artículo de Smashing sobre calendarios de eventos; solo el de *date picker* (2017), no leído. |
| NN/g sobre chips y filtros en móvil | La búsqueda no devolvió ninguna página de NN/g; solo sistemas de diseño de Volvo/eBay (terceros, **no leídos enteros**). |
| Apps y webs competidoras | Fuera de este informe (lo cubre el informe de referencias). Si cito alguna, va marcada «de memoria». |

Captcha/bloqueos: **ninguno** encontrado. Todo lo leído fue de páginas públicas; no se saltó nada.

## 1. Lo que ya tenemos y no hay que rehacer (leído en código hoy)

Para no proponer lo que ya existe (`site/index.html`, `site/js/*.js`, `site/styles.css`):

- Diálogo nativo `<dialog>` para ficha y leyenda (`showModal`), foco y Escape del navegador; ficha a pantalla completa en móvil (`100dvh`), con **esqueleto al abrir** (N9.115) y botón Atrás que cierra (se apunta en el historial con `pushState`).
- Esqueleto de lista a los 150 ms (`02-portadas.js`), con animación que respeta `prefers-reduced-motion`.
- Barra inferior fija de 4 destinos con icono + etiqueta y `env(safe-area-inset-bottom)`; en ≥ 760 px pasa arriba como pestañas.
- Cabecera pegajosa que se oculta al bajar (`.cab.oculta`) y reaparece al subir.
- Buscador `role=combobox` con `aria-activedescendant`, flechas, Enter y Escape; sugerencias tipadas «ARTISTA / DISCO».
- Carga continua con botón «Ver más» de respaldo (observador + botón para teclado); posición de scroll guardada al volver (`VISTAS.guardadas`, `popstate`).
- Hoja de filtros por lotes con «Limpiar» y «Ver N discos» fijos; el resto de la página queda `inert` (según `docs/web.md` F5).
- Tabla con `th scope=col` y `aria-sort`; pestañas con flechas (APG); transiciones de vista con `startViewTransition` desactivadas con movimiento reducido.
- Estado vacío con salida («Ver novedades» / «Quitar filtros») y «¿Quisiste decir…?».
- Imágenes: `aspect-ratio:1` en tarjetas y portada de ficha; 2 `<link rel=preload as=image>` en `index.html`; `content-visibility:auto` desde la 3.ª semana.
- Idioma ES/EN, tema claro/oscuro por `prefers-color-scheme`, copia de seguridad exportar/importar.
- **No hay** onboarding ni mensaje de primera visita (grep en `08-arranque.js`/`01-base.js`: nada).

## 2. Pantalla por pantalla

### 2.1 Novedades (listado por semanas; tarjeta / lista / tabla)

| | |
|---|---|
| **Patrón actual recomendado** | Tarjetas para *explorar*; lista vertical para *escanear y comparar*; la tabla es la vista de «comparar». Carga continua con botón como respaldo. Encabezado de grupo (semana) visible. |
| **Evidencia** | S17: «Cards are better suited when users browse for information than when they search»; la lista «es más fácil de escanear porque los elementos ocupan posiciones fijas» y cabe más. S10: infinite scroll solo para elementos homogéneos y sin tarea concreta; hay que **recordar la posición al volver** y poder llegar al pie. S11 (2016, e-commerce): «Cargar más» gana a paginación e infinito para leer con atención; en móvil 15–30 elementos por tanda y cargarlos de una vez; más del 90 % de los sitios con «Cargar más» rompen el botón Atrás. S4: tabla en móvil → cabeceras fijas, primera columna fija, indicar que hay más columnas al lado. |
| **Hoy** | Cuadrícula por defecto (2/3/4/6 columnas según ancho); vista lista y tabla en «Filtros → Ver como»; agrupa por días/semanas; observador «Ver más» + botón; vuelve a la posición guardada; tabla con `aria-sort`. |
| **Brecha** | (a) El cambio de vista está **dentro de la hoja de Filtros**, no a mano; quien quiere «lista» no lo descubre (S17: lista vs. tarjeta es una decisión de tarea). (b) No he comprobado si la tabla fija cabecera/primera columna en móvil (S4): `no comprobado` en código. (c) Tandas: no medido si el tamaño sigue las cifras de S11. |
| **Mejora pequeña (S)** | Revisar tamaño de tanda y confirmar con una prueba que Atrás devuelve al mismo disco (no solo al mismo scroll). |
| **Mediana (M)** | Botón de vista (cuadrícula/lista) **visible en la barra de resultados**, no en la hoja; recordar la elección (ya se guarda `VISTA`, comprobar). Cabecera y primera columna fijas en la tabla móvil + sombra de borde que indique scroll horizontal. |
| **Grande (L)** | Ninguna justificada por evidencia leída. |

### 2.2 Lo mejor (clasificación del año)

| | |
|---|---|
| **Patrón** | Ranking = **lista** (no tarjetas): posición, portada, título, artista, nota, nº de reseñas. Explicar cómo se ordena. Un solo criterio de orden claro. |
| **Evidencia** | S17: la lista es mejor para comparar y el ranking pierde protagonismo si las tarjetas varían de tamaño. S22 (Von Restorff / posición serial, solo enunciados): destacar lo que difiere, recordar primeros y últimos. |
| **Hoy** | Lista con posición, portada 80 px en escritorio, cuadro de nota, «Imprescindible», explicación de 4 líneas antes del primero, casilla «un disco por artista», pestañas de familia, selector de año. |
| **Brecha** | La explicación de 4 líneas antes del primero empuja el ranking hacia abajo en móvil (S18 habla de cabecera, pero el principio de espacio útil es el mismo; **inferencia mía**). No hay enlace directo a un puesto (compartir «#7»). |
| **S** | Plegar la explicación tras «Cómo se calcula» (`<details>`), abierta la primera vez. |
| **M** | Ancla por posición (`#puesto=7`) y botón «Copiar enlace». |
| **L** | — |

### 2.3 Próximos (calendario)

| | |
|---|---|
| **Patrón** | En móvil, una **agenda (lista por día)** suele servir más que una rejilla mensual cuando hay pocos eventos por día; la rejilla sirve de mapa. «Muy esperados» como segunda vista. |
| **Evidencia** | **Débil.** No hay fuente leída de NN/g/Material sobre calendarios de eventos (S: búsqueda sin resultado útil). Solo extractos de terceros (ixdf, SAP Fiori, Canonical: no leídos enteros) que describen la rejilla mensual como «mapa» y la lista como alternativa. Material y Apple: no leídos. **De memoria:** AOTY usa lista por día en «Upcoming». |
| **Hoy** | Rejilla mes (L–D) con portada y contador por día; navegación ‹ ›; al tocar un día salen sus discos debajo; pestañas Calendario / Muy esperados (`04-vistas.js`). Celdas de ~55 px a 412 px de ancho. |
| **Brecha** | Celdas de ancho ≈ 55 px: cumplen WCAG 2.5.8 (24 px) pero el contenido (portada + número + contador) es pequeño. Sin vista «agenda» cronológica. Ya había una decisión de descartar el aviso «Toca un día…» (`docs/web.md` P3). |
| **S** | Mostrar por defecto el **día de hoy abierto** (o el primer día con discos ≥ hoy) para no dejar 400 px vacíos. |
| **M** | Tercera vista «Agenda»: lista por día con tarjetas compactas (reutiliza la vista lista). |
| **L** | — |

### 2.4 Mi música (biblioteca local)

| | |
|---|---|
| **Patrón** | Lista propia con estados (escuchar luego / favorito / escuchado), segmentada; **estado vacío con acción** (S14); copia de seguridad visible porque no hay cuenta; avisar de que los datos viven solo en este navegador. |
| **Evidencia** | S14: el vacío debe comunicar estado, enseñar con una pista y dar la acción. S3: ayuda **en el momento** (pull), no tutorial al inicio. |
| **Hoy** | Pestañas por estado; vacío con frase + «Ver novedades»; copia en el **pie de página** (exportar/importar JSON). «Seguir artista» y filtro «Solo de mis artistas». |
| **Brecha** | La copia está en el pie: quien guarda 50 discos no la ve. No hay aviso de «solo en este navegador / se pierde si borras datos» **en Mi música** (S14, S3: ayuda contextual). Verificar si el vacío de Mi música explica *cómo* se guarda un disco (la pista de S14: «Star your favorites to list them here»). |
| **S** | Vacío de Mi música con 1 frase: «Guarda un disco desde su ficha con ★ y aparecerá aquí» + icono real del botón. |
| **M** | Barra en Mi música: «Tus datos solo están en este dispositivo · Guardar copia» (descartable). |
| **L** | — (cuentas descartadas por decisión previa). |

### 2.5 Ficha de disco

| | |
|---|---|
| **Patrón** | Página de detalle con **acción principal fija** y «volver» claro. En móvil, la ficha completa a pantalla completa **no es una bottom sheet** (S2: las hojas son para interacciones breves y «no sustituir flujos página a página, como una ficha de producto»). Modal solo si es corto (S16). |
| **Evidencia** | S2 y S16 (ver arriba). S6/S7: portada con tamaño reservado y sin `lazy` si es la imagen principal. APG diálogo (leído en N9.16): foco dentro, Escape cierra, foco vuelve. |
| **Hoy** | `<dialog>` a pantalla completa en móvil con barra superior fija, esqueleto al abrir, entrada animada `translateY(18px)`, URL `#disco=` con Atrás que cierra, Escape. Es un *modal* de contenido largo (reseñas, discografía, «Parecidos»). |
| **Brecha** | **Choque con S16/S2:** una ficha larga y compartible dentro de un `<dialog>` modal es justo lo que NN/g desaconseja («modales cortos y directos»). Se mitiga con URL y Atrás, pero no hay vista previa al compartir ni pestaña propia, y el scroll/foco de un modal largo es más frágil. Es una decisión de arquitectura; no urgente (hay evidencia de uso correcto: foco, Escape, historial). |
| **S** | Comprobar en prueba que `portada` de la ficha no lleva `loading=lazy` (S7) y que la primera reseña no empuja la cabecera (CLS, S6). |
| **M** | Barra de acciones fija abajo en la ficha móvil (Guardar / Escuchar en…); hoy están en el cuerpo (**no comprobado dónde exactamente**). |
| **L** | Convertir la ficha en **ruta de página** (`?disco=…`, no `<dialog>`), con transición de vista. Gran cambio; solo si se quiere compartir/SEO y restaurar scroll con fiabilidad. |

### 2.6 Artista

| | |
|---|---|
| **Patrón** | Cabecera con identidad (foto/nombre/acción «Seguir») + resumen + discografía con filtro por tipo; barra «←» con título. |
| **Evidencia** | S8: etiquetas visibles, navegación predecible. S10 (posición al volver). S4/S15 (jerarquía de contenido: ocultar lo secundario). |
| **Hoy** | Barra «←» y título; `Seguir`; resumen; discografía con filtro por tipo y «nada» con acción (`vacio-disco`); chips que se desplazan en horizontal en móvil sin ocultar scroll. |
| **Brecha** | Discografía con `content-visibility` desde el 13.º elemento: bien para rendimiento, pero sin contador «12 de 48». Chips en horizontal: S15 **no** avala ni desaconseja (no habla de chips); sin indicador visual de que hay más a la derecha (`no comprobado`). |
| **S** | Degradado de borde derecho en la fila de chips que desborda. |
| **M** | Orden por año en la discografía con salto rápido por década si > 40 discos. |
| **L** | — |

### 2.7 Buscador y sugerencias

| | |
|---|---|
| **Patrón** | Combobox APG; sugerencias **tipadas** pero **simples en móvil**; la lista no debe tapar lo que recibe el foco; resultados con «¿Quisiste decir…?»; campo visible y escrito, no enlace. |
| **Evidencia** | S5 (teclado: ↓ entra en la lista, Esc cierra y devuelve foco; `aria-expanded`, `aria-controls`, `aria-activedescendant`). S9: «adaptive approach… simplify for mobile»; las sugerencias deben llevar siempre a resultados relevantes (sin vacíos). S20: la búsqueda es un campo, no un enlace. Baymard vía búsqueda (segunda mano, **no verificado**): 4–8 sugerencias en móvil. |
| **Hoy** | `role=combobox`, `aria-activedescendant`, flechas/Enter/Escape; Tab cierra (X138); filas «ARTISTA · nombre · n discos» y «DISCO · título · artista»; campo siempre visible en cabecera. |
| **Brecha** | (a) S5: el combobox con `aria-autocomplete="list"` hoy declara la lista como `listbox`; falta comprobar `aria-controls` solo cuando visible (hoy está fijo en HTML; S5 dice «solo necesario cuando visible» → menor). (b) **Sin anuncio de nº de resultados** a lectores (`#vivo` existe; si se usa para sugerencias, `no comprobado`). (c) Nº máximo de sugerencias en móvil: `no comprobado`. (d) Sin resaltar lo escrito (S9). |
| **S** | Resaltar en negrita la parte coincidente (S9) y limitar a 6–8 sugerencias en móvil. |
| **M** | Anunciar «5 sugerencias» por `aria-live` (`#vivo`) y garantizar que cada sugerencia abre algo con contenido. |
| **L** | — |

### 2.8 Filtros (chips y hoja)

| | |
|---|---|
| **Patrón** | Filtrado por lotes («Ver N discos») cuando el usuario sabe lo que quiere; interactivo cuando explora; resumen visible de filtros activos; hoja inferior **modal con botón Cerrar visible, sin apilar, corta**. Un filtro simple suele ser mejor que muchas facetas. |
| **Evidencia** | S2: hoja = elemento transitorio; permitir Atrás; **botón de cierre visible**, no solo el tirador; no apilar; no para contenido largo; no ocultar fondo que se necesita. S12: «A simple filter can often be easier to understand and faster to use»; las facetas cuestan más y añaden coste de interacción. NN/g *User intent* y Baymard (leídos en N9.16): por lotes + contador + resumen de aplicados. Chips: de terceros (Volvo, eBay: 3–5 chips en móvil y fila única; **no leídos enteros**). |
| **Hoy** | Hoja con cabecera/pie fijos, ×, «Limpiar», «Ver N discos»; ~10 secciones en la hoja: Ordenar, Ver como, Fechas, Nota, Sello, País, Reseñado por, Subgéneros, Suscribirse, **Idioma** (todo en el mismo panel). Contador `#numFiltros` en el botón. Etiquetas de activos bajo la cabecera. |
| **Brecha** | **Hoja larga** (S2: «solo para interacciones breves»). Mezcla filtros con *preferencias* (idioma, suscripción, vista, orden): son tareas distintas. Chips de fecha y de familia en cabecera ocupan altura (S18: cabecera lo más baja posible). |
| **S** | Sacar «Idioma» y «Suscribirse» a una sección «Preferencias» (ver 2.12). |
| **M** | Dividir en «Filtros» (nota, fechas, subgéneros, medio, país, sello) y «Ver» (orden + vista) con chips visibles de **Orden** y **Vista** en la barra de resultados; secciones plegables (acordeón) con las 3 más usadas abiertas. |
| **L** | Facetas con **contadores por opción** («Folk · 212»): coste de metadatos y recálculo (S12 avisa del coste); solo si hay datos de uso que lo pidan. |

### 2.9 Géneros (taxonomía / navegación jerárquica)

| | |
|---|---|
| **Patrón** | Taxonomía cerrada como **mapa navegable**: familia → grupo → subgénero con descripción corta y recuento; cada nodo lleva a su listado. Subgéneros en la hoja de filtros como segunda entrada. |
| **Evidencia** | S19: la taxonomía es un mapa de conceptos con términos cerrados; jerarquía = un criterio, facetas = varios; **no da cifras de profundidad** (no inventar). S15: acordeón con < 6 subcategorías; «menús de sección» de 6–15; páginas de categoría > 15 (es la única regla numérica leída). |
| **Hoy** | Pantalla «Géneros»: saltos por familia (chips), `h3` por familia, `h4` por grupo, botón por subgénero con nombre, recuento y descripción (`pintarGeneros`); fila especial «sin subgénero». |
| **Brecha** | Pantalla larga de una sola columna (3.497 discos, muchos subgéneros). Según S15, con > 15 subcategorías conviene **página de categoría** (hoy es una sola página con saltos, aceptable). La hoja de filtros repite el árbol: dos formas de elegir lo mismo. Sin «ver todos los de la familia» como acción. |
| **S** | Botón «Ver toda la familia» en cada `h3` y orden por nº de discos dentro del grupo (hoy: por orden de taxonomía). |
| **M** | Plegar grupos (`<details>`) con los 2 más grandes abiertos; buscador de subgénero también en esta pantalla (ya existe en la hoja: `buscaSub`). |
| **L** | — |

### 2.10 Cabecera y barra inferior móvil

| | |
|---|---|
| **Patrón** | Barra inferior con **3–5 destinos, icono + etiqueta**, siempre visible; cabecera pegajosa lo más baja posible, **opaca**, que puede ocultarse al bajar y volver al subir (animación ~300–400 ms). |
| **Evidencia** | S8: «Tab bars … well suited for sites with relatively few navigation options»; más de 5 estropea el tamaño táctil; iconos con etiqueta; la hamburguesa es «least discoverable». S18: cabecera opaca, lo más baja posible, ocultar-al-bajar/mostrar-al-subir con pocos píxeles; animar solo así; **evitar menús que siguen al scroll con retraso**. Material 3 / Apple HIG: **no leídos** (de memoria: 3–5 destinos; no tratar como regla). |
| **Hoy** | 4 destinos (Novedades, Lo mejor, Próximos, Mi música) con icono y etiqueta; `aria-current`; contador en «Mi música»; cabecera = logo + buscador + «Filtros» + familias + fechas + activos (hasta 5 filas); se oculta al bajar. Géneros **no está en la barra** (se llega por la pestaña «Géneros» entre las familias). |
| **Brecha** | (a) Cabecera alta: 3–4 filas visibles al inicio en móvil (S18: reducir altura). (b) «Géneros» está *dentro* de una fila de pestañas de familia, no en la navegación principal: Ley de Jakob (S22) → los destinos principales deberían estar en el mismo sitio. (c) Cabecera con fondo `--fondo-cab` (no comprobado si opaco/translúcido; S18 pide opaca). |
| **S** | Comprobar fondo opaco de la cabecera y de la barra inferior; añadir `:focus-visible` en todos los destinos. |
| **M** | Pasar «Géneros» a la navegación principal (5.º destino) o a «Novedades → Géneros» claramente rotulado; mover «Fechas rápidas» a la barra de resultados para bajar una fila. |
| **L** | — |

### 2.11 Estados vacíos, errores y carga (esqueletos)

| | |
|---|---|
| **Patrón** | **< 1 s**: ni esqueleto ni spinner; **1–10 s**: esqueleto (de contenido, no solo marco) o indicador en bucle; **> 10 s**: porcentaje + posibilidad de cancelar. Vacío: *estado + pista + acción*. Error: decir qué pasó y cómo reintentar. Reservar espacio para evitar saltos. |
| **Evidencia** | S1: «If a page takes less than 1 second to load, skeleton screens or spinners aren't necessary»; esqueletos para espera < 10 s; **evitar esqueletos «solo marco»**; los brillos pueden distraer o dar problemas de accesibilidad. S13/S21: > 1 s indicar actividad; en bucle 2–10 s; porcentaje ≥ 10 s; no usar «Cargando…» estático. S14: tres funciones del vacío; «si el proceso sigue en curso, indicador de progreso en lugar de “sin registros”». S6: reservar espacio (`aspect-ratio`), no insertar contenido arriba sin acción del usuario; «Cargar más» iniciado por el usuario; si la carga > 500 ms, reservar espacio. S7: no `lazy` en la imagen principal; `fetchpriority=high` en una o dos imágenes como mucho. |
| **Hoy** | Esqueleto de tarjetas a los 150 ms (umbral razonable, S1); esqueleto de ficha; previa estática de la semana pre-pintada; `aspect-ratio:1` en portadas; 2 preloads de imagen; `estado.cargando` («Cargando discos…» estático) sigue en `index.html`; vacíos con salida. Errores de red: **`no comprobado`** si hay mensaje de reintento. |
| **Brecha** | (a) «Cargando discos…» es un texto estático (S21 lo desaconseja) aunque la previa lo tape. (b) Sin pantalla de **error de datos** con «Reintentar» comprobada. (c) `fetchpriority="high"` aparece 5 veces en `index.html` (en `<template>` incluidos): S7 dice que más de 1–2 resta utilidad; hay que ver cuántas quedan en el DOM real. (d) Tu queja del usuario («las portadas tardan tanto»): la evidencia leída apunta a **fases del LCP** (S7: TTFB ~40 %, descarga ~40 %, retrasos < 10 % cada uno) y a no cargar en `lazy` las del primer pantallazo; **sin medir en campo no sé qué fase pesa** (ver decisión D1). |
| **S** | Sustituir el «Cargando discos…» estático por el esqueleto desde el primer pintado; revisar nº real de `fetchpriority=high` en el DOM. |
| **M** | Pantalla de error con «Reintentar» y mensaje en lenguaje llano (red caída / datos no disponibles) + prueba. Anunciar «Cargados N discos» por `#vivo`. |
| **L** | Medir LCP/CLS/INP de campo (web-vitals) y fijar presupuesto. |

### 2.12 Onboarding y preferencias

| | |
|---|---|
| **Patrón** | **Sin tutorial de entrada**; ayuda *contextual* y descartable que reaparece cuando hace falta; preferencias agrupadas y encontrables; valores por defecto sensatos. |
| **Evidencia** | S3: «Tutorials interrupt users, don't necessarily improve task performance, and are quickly forgotten»; alternativa: «pull revelations» (tooltips, coach marks, ayuda en el paso); permitir descartar y volver a encontrar; omitir lo convencional. S14: el vacío enseña. S16: los modales no deben llevar información no esencial (p. ej. boletines). |
| **Hoy** | Sin onboarding (correcto según S3). Preferencias dispersas: **idioma** y **suscripción RSS/calendario** dentro de Filtros; **vista y orden** dentro de Filtros; copia de seguridad en el pie; «Qué significa cada marca» (leyenda) en un diálogo corto. Sin selector de tema (sigue al sistema). |
| **Brecha** | Preferencias *escondidas* donde nadie las busca (idioma en una hoja de filtros). Primera visita: sin pista de qué es «Cara A» ni de «Mi música» (la leyenda explica las marcas pero solo si se toca). |
| **S** | Icono de engranaje/«Ajustes» en cabecera o pie que abra una hoja corta: idioma, vista, suscripciones, copia, leyenda. |
| **M** | Una **pista descartable** en la primera visita bajo la cabecera («Guarda discos con ★ y los verás en Mi música»), guardada en `nd:` al descartarla y reabrible desde Ajustes (S3). |
| **L** | — (no tutorial guiado; S3). |

## 3. Cuadro resumen: brecha por pantalla

| Pantalla | Estado vs. evidencia | Mayor brecha | Esfuerzo mínimo útil |
|---|---|---|---|
| Novedades | Bien | Vista lista/tabla escondida en Filtros; tabla móvil sin comprobar | M |
| Lo mejor | Bien | Explicación larga empuja el ranking | S |
| Próximos | Aceptable (evidencia débil) | 400 px vacíos hasta tocar un día; sin agenda | S–M |
| Mi música | Aceptable | Copia en el pie; falta pista de cómo guardar | S |
| Ficha | Funciona, pero modal largo (S16/S2) | Arquitectura de `<dialog>` | M (L si ruta) |
| Artista | Bien | Indicador de scroll de chips | S |
| Buscador | Bien (APG) | Resaltado y nº de sugerencias en móvil; anuncio a lectores | S |
| Filtros | Hoja demasiado larga y mezclada | Separar preferencias/vista/orden | M |
| Géneros | Aceptable | Dos entradas para lo mismo; fuera de la barra | M |
| Cabecera/barra | Bien en barra; cabecera alta | Altura de cabecera; Géneros fuera | M |
| Vacíos/carga | Bien en esqueletos | Texto estático, error sin comprobar, medir LCP | S–M |
| Onboarding/prefs | Sin onboarding (bien) | Ajustes dispersos | S–M |

## 4. Decisiones propuestas, priorizadas (18)

Prioridad: **P1** = hacer ya (evidencia fuerte y bajo coste o queja del usuario); **P2** = siguiente; **P3** = valorar con datos.

| # | P | Decisión | Pantalla | Evidencia | Esfuerzo |
|---|---|---|---|---|---|
| D1 | P1 | **Medir en campo LCP, CLS e INP** de la portada y de la ficha (web-vitals en `sw`/página, enviado a un fichero propio o solo a consola en pruebas) antes de tocar más la carga de portadas; fijar presupuesto (LCP ≤ 2,5 s en el 75 % de visitas). | Carga | S7: «LCP ≤ 2,5 s; fases ≈ 40/<10/40/<10 %»; sin medición no se sabe qué fase arreglar | M |
| D2 | P1 | Revisar el **nº real de `fetchpriority="high"`** y de `<link rel=preload as=image>` en el DOM de `index.html` (hoy 5 apariciones, 2 preloads): dejar 1–2 imágenes de alta prioridad. | Carga | S7: «más de una o dos resta utilidad»; «no lazy en la imagen LCP» | S |
| D3 | P1 | Quitar el texto estático «Cargando discos…» y mostrar **esqueleto con forma de tarjetas** desde el primer pintado; mantener el umbral de 150 ms para listas ya cacheadas. | Vacíos/carga | S1 (< 1 s no hace falta; esqueleto que representa contenido), S21 (no estáticos) | S |
| D4 | P1 | **Pantalla de error con «Reintentar»** (datos no cargados / sin red) y prueba que la fuerce; hoy `no comprobado`. | Vacíos/carga | S14 (el vacío no debe confundir con error); S13 | M |
| D5 | P1 | Sacar **Idioma, Suscripción y copia** a una hoja corta «Ajustes» (icono en cabecera o pie) y dejar Filtros solo para filtrar. | Prefs/Filtros | S2 («hoja = breve»), S16 (no mezclar), S3 (ayuda encontrable) | M |
| D6 | P1 | Poner **vista (cuadrícula/lista/tabla) y orden como chips visibles** en la barra de resultados, fuera de la hoja. | Novedades/Filtros | S17 (lista vs. tarjeta es decisión de tarea); S2 | M |
| D7 | P2 | **Resaltar la parte coincidente** y limitar a ~6–8 sugerencias en móvil; garantizar que toda sugerencia lleva a resultados. | Buscador | S9 (resaltar, calidad, móvil simple); Baymard 4–8 (segunda mano) | S |
| D8 | P2 | **Anunciar por `#vivo`** el nº de sugerencias y de resultados tras filtrar («3.497 discos»), y «aria-controls» solo cuando la lista está visible. | Buscador/Filtros | S5 (ARIA), S23 (a11y; la checklist no trata «live regions», **por tanto esto sale de APG, no de la checklist**) | S |
| D9 | P2 | Vacío de **Mi música** con pista explícita («Guarda un disco con ★…») y aviso descartable «datos solo en este dispositivo · Guardar copia». | Mi música | S14 (pista + acción) | S |
| D10 | P2 | **Cabecera más baja** en móvil: mover «Fechas rápidas» a la barra de resultados y confirmar fondo **opaco** de cabecera y barra. | Cabecera | S18 (opaca, mínima altura) | M |
| D11 | P2 | **Géneros como 5.º destino** de la barra inferior (o rotulado fijo bajo «Novedades») en lugar de pestaña dentro de las familias. | Cabecera/Géneros | S8 (≤ 5 destinos con etiqueta); S22 Jakob | S–M |
| D12 | P2 | Tabla móvil: **cabecera y primera columna fijas** + indicio de scroll horizontal (sombra de borde). Comprobar primero qué hace hoy. | Novedades (tabla) | S4 | M |
| D13 | P2 | Próximos: **abrir hoy (o el primer día con discos) por defecto** y valorar una vista «Agenda» por días. | Próximos | Evidencia débil (de terceros, no leídos) → solo la parte «no dejar vacío» está respaldada por S14 | S–M |
| D14 | P3 | Géneros: «Ver toda la familia», grupos plegables con los 2 más grandes abiertos y orden por nº de discos. | Géneros | S15 (acordeón < 6, sección 6–15, página > 15), S19 | M |
| D15 | P3 | Lo mejor: plegar la explicación tras «Cómo se calcula» y permitir enlace por puesto. | Lo mejor | S17 (ranking = lista legible), principio de espacio útil (inferencia) | S–M |
| D16 | P3 | Ficha: barra de acción fija en móvil (Guardar / Escuchar) y comprobar `portada` sin `lazy`. | Ficha | S6, S7; S16 como aviso | M |
| D17 | P3 | Artista: degradado/indicio de «hay más» en la fila de chips y contador «12 de 48» en la discografía. | Artista | S10 (indicadores de que hay más); S15 no avala chips | S |
| D18 | P3 | **Pista de primera visita** descartable y reabrible desde Ajustes (sin tutorial). | Onboarding | S3 | M |

Fuera de lista (a propósito, con evidencia): **no** convertir la hoja de filtros en facetas con contadores por opción sin datos de uso (S12: coste); **no** añadir tutorial inicial (S3); **no** usar esqueleto con brillo animado sin respetar `prefers-reduced-motion` (S1; ya se respeta); **no** pasar la ficha a ruta de página ahora (L, sin urgencia).

## 5. Lo que este informe NO prueba

1. **Material 3 y Apple HIG no se pudieron leer** (páginas con JavaScript). Las menciones a «3–5 destinos» en esos sistemas son de memoria; lo que sí está respaldado es S8 (NN/g) y WCAG 2.5.8 leído antes.
2. **Calendarios y chips de filtro**: sin fuente de NN/g/Baymard leída; solo extractos de terceros. D13 y las frases sobre chips deben tomarse como *propuesta razonable*, no como regla.
3. **Baymard** (autocompletado y filtros móviles): de pago o no devuelto; solo lo ya leído en N9.16 y un extracto de segunda mano.
4. **Smashing** (en vez de calendarios) aportó el estudio 2016 de «Cargar más» (S11), que es de e-commerce y de hace 10 años.
5. **Refactoring UI**: solo página de venta; no se usa como evidencia.
6. «Cómo está hoy» sale de leer `index.html`, `js/*.js` y `styles.css`, **sin ejecutar la web**; lo que no pude saber desde el código va como `no comprobado`. No se han hecho capturas ni medidas nuevas.
7. Las **apps y webs competidoras** no están aquí: este informe es patrones y guías; la comparación es otro informe.
8. Estimaciones de esfuerzo (S/M/L) son mías, sin medir.
