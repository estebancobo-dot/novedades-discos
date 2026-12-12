# Análisis UX y de diseño, pantalla por pantalla (N9.1, 12-dic-2026)

> **AVISO (12-dic, corregido a petición del usuario): esta primera versión es INCOMPLETA y se está rehaciendo.**
> No se abrieron las 105 capturas que hizo el usuario (`docs/referencias/`), no se volvió a visitar ninguna web de
> referencia (lo de Metacritic, NMT, ADM, etc. sale del resumen del 28-nov), las guías se citaron por el resumen de
> una búsqueda (ninguna página leída entera), no se midieron estilos ni parámetros (tipografía, color, tamaños,
> espacios) y faltan partes de nuestra web. Lo único firme: las capturas y medidas de nuestra web de §1 y los
> huecos que salen de ellas. Rehacer = tareas N9.14 a N9.17 en `data/tareas.yaml`. Los cambios de código N9.2-N9.11
> están **hechos solo en local, sin validar en GitHub**.

Sustituye al borrador del 7-dic (descartado). Hecho con Sonnet, a petición del usuario («seguimos con Sonnet,
pero hazlo bien»). Método repetible: capturas nuevas con `node` + Playwright (móvil 412 × 923, escritorio
1280 × 900, datos reales de `site/data`), medidas con JavaScript en la propia página (tamaño de los controles,
posición del primer contenido, nº de controles visibles) y comparación con las referencias de
`docs/estado-del-arte/` y con guías publicadas.

## 0. Qué fuentes se usan y qué se pudo comprobar (honestidad)

| Tipo | Fuente | Cómo se usó |
|---|---|---|
| Referencia vista **en directo** | Metacritic, AnyDecentMusic?, New Music Tracker, Pitchfork, Bandcamp Daily, Musicboard, ListenBrainz | Capturas del 28-nov en `docs/estado-del-arte/*/` (móvil y escritorio) y su estructura (`NN.json`) |
| Referencia **no abierta por el navegador** | Album of the Year, Rate Your Music, AllMusic | Bloquean a navegadores automáticos (Cloudflare; no se salta). **ERROR de la primera versión:** el usuario aportó 105 capturas suyas (`docs/referencias/`: AllMusic 17, AOTY 34, RYM 54) y no se abrieron; todo lo marcado «(indirecto)» debe sustituirse por lo visto en ellas (N9.14) |
| Guías de usabilidad | NN/g, Baymard, W3C (WCAG 2.2, WAI-ARIA), Apple HIG, Material | Búsquedas del 12-dic. Cada guía se cita con lo que **se pudo leer**; lo que la búsqueda no confirmó se dice. Las páginas de pago de Baymard solo se vieron en resumen |
| Nuestra web | `site/` con datos reales | Capturas nuevas en `docs/capturas/n9/` (`NN-pantalla-movil.jpg` y `-escritorio.jpg`; esa carpeta no se sube a git, se regenera con `python3 -m http.server -d site 8765` y `node tests/e2e/capturas_n9.cjs`) y las medidas en `medidas-movil.json` |

### Guías usadas (con su enlace y lo que dicen)

| Id | Guía | Qué dice (lo confirmado) |
|---|---|---|
| G1 | [NN/g, *Applying filters*](https://www.nngroup.com/articles/applying-filters/) | En móvil, filtrado **por lotes** con botón «Aplicar»: las cargas son lentas y se evitan combinaciones sin resultados |
| G2 | [Baymard, filtros aplicados](https://baymard.com/blog/how-to-design-applied-filters) y [UI de filtros](https://baymard.com/learn/ecommerce-filter-ui) | Mostrar los filtros aplicados como etiquetas que se quitan, encima de los resultados; el botón de filtros siempre a mano; botón de resultados fijo; al volver con «Atrás» los filtros siguen |
| G3 | [W3C, WCAG 2.2 — 2.5.8 Tamaño del objetivo (mínimo)](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/) | Objetivos táctiles ≥ 24 × 24 px CSS (nivel AA, con excepciones por separación); se recomienda 44 × 44 (AAA) |
| G4 | WCAG 2.2 — 2.4.11 Foco no oculto | Un elemento con foco no puede quedar tapado por cabeceras fijas, banners o capas |
| G5 | [NN/g, *Empty state interface design*](https://nngroup.com/articles/empty-state-interface-design) | El estado vacío debe dar ayuda contextual: instrucciones breves y explícitas o un enlace directo a los pasos para llenarlo |
| G6 | [Baymard, autocompletado](https://baymard.com/guidelines/363-displaying-autocomplete-suggestions) (resumen público) | Las sugerencias son «esenciales»; solo el 19 % de las webs acierta todos los detalles. No se pudo leer el texto completo |
| G7 | NN/g, patrones de navegación móvil y Apple HIG / Material (ya citados en `docs/ux-navegacion.md`) | Barra inferior con 3-5 destinos, navegación no escondida. La búsqueda confirmó 44 pt (iOS) y 48 dp (Android) solo en fuentes secundarias, no en Apple |
| G8 | W3C, WAI-ARIA APG: diálogo modal, pestañas, combobox | Diálogo con `role=dialog`, `aria-modal` y nombre; combobox con `aria-controls`; la búsqueda **no** devolvió la regla de devolver el foco ni las teclas de las pestañas: están sin confirmar en este estudio |

## 1. Medidas de nuestra web (móvil 412 px, datos reales)

| Pantalla | Controles visibles en la 1ª pantalla | Controles < 24 px | Controles 24–44 px | Primer contenido (px desde arriba) |
|---|---|---|---|---|
| Novedades | 31 | 12 (7 × «Ver todo ›» 57×15, pie 15 px) | 37 | 164 |
| Lo mejor | 30 | 5 (casilla 13×13, pie) | 27 | 120 |
| Próximos | 39 | — | — | 172 |
| Ficha | 45 | 33 (incluye los de la lista de detrás) | 57 | — |
| Filtros | 26 | 68 contando la página de detrás | 152 | — |

Lo que ya está bien (se mantiene): una sola `h1`; nada se desborda en horizontal (`scrollWidth` = 412); barra
inferior de 4 destinos; ficha como página con flecha atrás; filtros por lotes con botón «Ver N discos» fijo
(G1, G2); etiquetas de filtros activos que se quitan (G2); calendario con contador por día; géneros con
descripción y recuento.

## 2. Pantalla por pantalla

Formato: **Referencias** (qué hacen) · **Guías** · **Nuestra captura** · **Lo que falla** (con id de hueco, su
tarea y cómo se valida). Un hueco sin tarea no existe: todos tienen la suya (§4).

### 2.1 Novedades (portada por semanas) — capturas `1-novedades-*`

- **Referencias.** New Music Tracker: semanas de viernes a jueves con «Esta semana / Destacados / Populares»,
  tarjeta con portada, **título completo con remate**, artista, fecha · género. Metacritic y AnyDecentMusic: la
  nota en un cuadro de color sobre la tarjeta. ListenBrainz: agrupado por día con línea de tiempo. AOTY
  (indirecto): novedades por semana y por fecha.
- **Guías.** G2 (filtros aplicados visibles), G7 (navegación visible).
- **Lo nuestro.** Marca + buscador + Filtros; pestañas de familia; fechas rápidas; bloque «Esta semana»; barra
  inferior. Primer disco a 164 px.
- **Huecos.**
  - **NOV-1** Los títulos de la tarjeta se cortan en **una** línea («A Great Big Holiday J…», «Delta Blues &
    Vacuum…»): en NMT y en Metacritic el título se lee entero. → **N9.2**. Valida X58.
  - **NOV-2** Las pestañas de familia se cortan en el borde y la décima, **«Géneros», no se ve** en móvil: la
    única entrada a la lista de subgéneros está escondida; sin indicio de que se desliza. → **N9.3**. Valida X59.
  - **NOV-3** Con una búsqueda activa sigue marcado «Reciente» aunque la búsqueda mira todos los años (ver 2.7).
    → **N9.4**.
  - **NOV-4** «Ver todo ›» mide 57 × 15 px (G3: mínimo 24). → **N9.7**.
  - **NOV-5 (observado, sin tarea)** Los cinco puntos de cada tarjeta se parecen a un indicador de página; ya
    están explicados en el enlace «¿Qué significan las marcas?». Se deja: el usuario pidió ese enlace.

### 2.2 Lo mejor — capturas `2-lo-mejor-*`

- **Referencias.** Metacritic: orden por Metascore, fecha o nota de usuarios, filtro por año. AOTY (indirecto):
  rankings ponderados por nº de reseñas, por género, con mínimo de reseñas y periodo. Pitchfork: «Best New
  Albums» aparte.
- **Lo nuestro.** Año + periodo (Año/Mes/Semana) + «Un disco por artista»; ranking con nota en cuadro de color,
  «MUST-HEAR», nº de reseñas y de listas. Es la pantalla más cercana a las referencias.
- **Huecos.**
  - **LOM-1** El título del disco vuelve a cortarse («you seem pretty sad for a …»). → N9.2.
  - **LOM-2** Casilla «Un disco por artista» de 13 × 13 px. → N9.7.
  - **LOM-3 (observado)** El párrafo de cómo se ordena ocupa 4 líneas antes del primer disco; se acepta porque es
    la transparencia que se pidió («decir cómo se calcula»).

### 2.3 Próximos — capturas `3-proximos-*`

- **Referencias.** AOTY (indirecto): «Upcoming» por fecha. ListenBrainz: línea de tiempo por día. Freshwax
  (GitHub): calendario `.ics`.
- **Lo nuestro.** Calendario del mes con portada y contador por día + «Más esperados»; al tocar un día salen sus discos.
- **Huecos.**
  - **PRO-1** El número del día va **encima de la portada sin fondo**: el 1, el 7 y el 16 se leen mal sobre
    imágenes claras o con dibujo (WCAG 1.4.11, contraste de componentes). → **N9.9**. Valida X65.
  - **PRO-2 (observado)** Media pantalla queda vacía bajo el calendario hasta tocar un día. Se acepta: la
    indicación «Toca un día» está; abrir de oficio el día de hoy se valora en N9.9 como opción.

### 2.4 Mi música — capturas `4-mi-musica-*`

- **Referencias.** NMT: «Escuchar luego / Escuchado / Favorito» en la ficha. AOTY (indirecto): «Spin list».
  Musicboard: biblioteca personal con cuenta.
- **Guías.** G5 (estado vacío con enlace directo a los pasos).
- **Lo nuestro.** Vacío: una frase centrada y 700 px de fondo en blanco, con las pestañas de familia y el
  botón Filtros (que no sirven aquí).
- **Huecos.**
  - **MIA-1** El estado vacío no tiene botón: dice qué hacer pero no lleva a ningún sitio (G5). → **N9.5**. Valida X61.
  - **MIA-2** Se muestran controles sin efecto (fechas rápidas ya ocultas; familias y Filtros siguen). → N9.5.

### 2.5 Ficha de disco — capturas `9-ficha-*`

- **Referencias.** Metacritic: nota grande + barra positivas/mixtas/negativas, reseñas como tarjetas con extracto.
  ADM: nota en cuadro negro y todas las reseñas con «Read review». NMT: migas, Escuchar luego/Escuchado/Favorito,
  pistas con duración, «Más de este artista». AOTY (indirecto): discos parecidos, listas de fin de año.
- **Guías.** G4 (foco no tapado), G8 (diálogo: nombre, foco), G5.
- **Lo nuestro.** Barra con flecha atrás, título y flechas anterior/siguiente; portada grande; migas; fecha ·
  sello; botones Escuchar luego / Escuchado / Favorito / Compartir; subgénero con descripción; reseñas; pistas;
  Escuchar; Comprar; Parecidos. Tiene casi todo lo de NMT y Metacritic.
- **Huecos.**
  - **FIC-1** Sin reseñas la sección ocupa un título grande y debajo «No reviews found yet» (en la captura:
    «What the critics say» pegado a la descripción del subgénero, sin aire). El título grande para decir «nada» es
    ruido; una referencia como ADM simplemente no muestra la sección. → **N9.6**. Valida X62.
  - **FIC-2 (observado, sin tarea)** En móvil «Compartir» queda solo en una segunda fila. Al comprobarlo con la ficha de escritorio se ve que es un reparto primarias (guardar) / secundarias (compartir): con los textos en español no caben 4 botones en 380 px sin recortar el texto. Se deja.
  - **FIC-3** El control anterior/siguiente se dibuja como una píldora con un círculo superpuesto (borde doble)
    que parece un defecto. → N9.6.
  - **FIC-4** Enlaces del artista/sello dentro de la ficha de 18-19 px de alto (G3). → N9.7.
  - **FIC-5 (observado)** En escritorio la portada queda pegada al borde izquierdo de la ventana mientras el
    texto tiene margen. Se mira en N9.6 con el resto del espaciado.

### 2.6 Artista — capturas `6-artista-*`

- **Referencias.** NMT: origen, seguir, discografía por tipo. RYM (indirecto): discografía con nota y nº de
  valoraciones. AllMusic (indirecto): discografía con valoraciones.
- **Lo nuestro.** Página con flecha atrás, nombre, origen, resumen, estilos, estadísticas, «Seguir», álbumes y
  discografía.
- **Huecos.**
  - **ART-1** Estadísticas redundantes o confusas: «Último disco» y «Mejor valorado» son el mismo (Dandelion);
    «1 álbum» arriba y «Discografía desde 2023» + 3 en discografía debajo: dos cifras que parecen contradecirse
    (una cuenta lo que tenemos como novedad; la otra la discografía conocida). → **N9.11**. Valida X67.
  - **ART-2** Los botones de estilo (chips) miden 34 px de alto y el enlace «Dandelion» de la estadística 22 px. → N9.7.

### 2.7 Buscador y sugerencias — capturas `7-busqueda-*`, `7b-busqueda-escribiendo-movil`, `8-sin-resultados-*`

- **Referencias.** NMT, AOTY (indirecto): buscador con sugerencias de artistas y discos.
- **Guías.** G6 (sugerencias agrupadas y tipificadas), G5 (sin resultados con salida), G8 (combobox).
- **Lo nuestro.** Combobox con sugerencias «ARTISTA · Deerhoof · 2 álbumes»; resultados en todos los años;
  «¿Quisiste decir…?» cuando hay parecidos.
- **Huecos.**
  - **BUS-1** Con búsqueda activa el chip **«Reciente» sigue marcado** y las fechas rápidas visibles: parece que
    se busca solo en lo reciente cuando en realidad se busca en todos los años (`app.js` línea 1319). → **N9.4**. Valida X60.
  - **BUS-2** «No albums match these filters.» es un texto seco: sin botón para quitar filtros dentro del área
    vacía (el botón está arriba, fuera de la vista de lectura), sin decir qué se buscó ni sugerir nada (G5). → N9.4.

### 2.8 Filtros — capturas `10-filtros-*`

- **Referencias.** NMT: género y estilo, orden, periodo, país, álbumes/EP. RYM (indirecto): género, descriptores,
  país, idioma, sello. Bandcamp Discover: combinar etiquetas.
- **Guías.** G1 (por lotes con botón), G2 (aplicados como etiquetas, botón fijo).
- **Lo nuestro.** Hoja inferior con Ordenar, Ver como, Año y mes (plegado), Fechas (chips + Desde/Hasta), Nota,
  Solo con reseñas, Solo de mis artistas, Sello, País, Subgéneros, Suscribirse, Idioma y botones Limpiar / Ver N discos.
- **Huecos.**
  - **FIL-1** Las fechas salen tres veces dentro del panel (chips de periodo, «Año y mes», Desde/Hasta) y
    «Año y mes» plegado deja un hueco con un triángulo. → **N9.8**. Valida X64.
  - **FIL-2** Casillas y chips de 13-34 px (G3). → N9.7.
  - **FIL-3 (observado)** El botón «Filtros» de la cabecera no muestra cuántos filtros hay activos cuando el único
    es el periodo por defecto; es coherente con G2 porque las etiquetas aparecen debajo. Se deja.

### 2.9 Géneros — capturas `5-generos-*`

- **Referencias.** RYM (indirecto): árbol de géneros con descripción; ninguna otra referencia lo tiene (ventaja nuestra).
- **Lo nuestro.** Lista agrupada por familia con descripción y recuento; al tocar un subgénero se ve su lista.
- **Huecos.**
  - **GEN-1** Son ~40 filas largas sin forma de saltar entre familias y la pantalla marca «Novedades» como
    destino activo en la barra inferior. → **N9.10**. Valida X66.
  - **GEN-2** Es la entrada escondida de NOV-2. → N9.3.

### 2.10 Cabecera, barra inferior y navegación — capturas `1-novedades-*`

- **Referencias.** Pitchfork, Metacritic y NMT: barra superior única en escritorio. G7: barra inferior en móvil.
- **Lo nuestro.** Móvil: marca + buscador + Filtros y barra inferior de 4 destinos. Escritorio: una barra con los
  4 destinos **encima** de otra con la marca y el buscador.
- **Huecos.**
  - **CAB-1** En escritorio dos barras apiladas gastan 48 px antes del contenido; las referencias usan una.
    → **N9.12** (prioridad baja). Valida X68.

### 2.11 Leyenda, pie, idioma y copia — capturas de `index.html`

- **Lo nuestro.** Leyenda «¿Qué significan las marcas?»; pie con Informe/Fuentes/RSS y copia de seguridad de Mi música.
- **Huecos.**
  - **PIE-1** Los enlaces del pie miden 15 px de alto (G3). → N9.7.

### 2.12 Accesibilidad transversal

- Ya se prueba con axe (WCAG 2.1 A/AA, impacto grave y crítico) en `tests/e2e/web.mjs` y no hay fallos.
- **A11Y-1** WCAG 2.2 añadió 2.5.8 (tamaño) y 2.4.11 (foco no oculto), que **axe no detecta bien** (lo dice la
  propia búsqueda: requieren revisión manual). Se añade una comprobación propia de 2.5.8 (N9.7); el foco bajo la
  barra inferior se comprueba en N9.7 con Tab hasta el último control visible. La regla de devolver el foco al
  cerrar el diálogo no se pudo confirmar en las guías: ya la cubre la prueba existente de la ficha.

## 3. Orden y planificación

Criterio: primero lo que afecta a todas las pantallas y a lo que el usuario ve a la primera (tarjetas, pestañas,
tamaño táctil), después pantallas concretas, por último lo opcional.

| Orden | Tarea | Hueco(s) | Esfuerzo | Riesgo |
|---|---|---|---|---|
| 1 | N9.2 Títulos de tarjeta a 2 líneas | NOV-1, LOM-1 | bajo (CSS) | tarjetas más altas: se comprueba que no se rompe la cuadrícula |
| 2 | N9.7 Tamaño táctil | NOV-4, LOM-2, FIC-4, ART-2, FIL-2, PIE-1 | medio (CSS, área de toque ampliada sin cambiar el aspecto) | desplazar maquetación: captura antes/después |
| 3 | N9.3 Pestañas de familia | NOV-2, GEN-2 | medio | scroll horizontal en iOS |
| 4 | N9.4 Búsqueda y vacío | NOV-3, BUS-1, BUS-2 | medio | no romper X-pruebas de búsqueda existentes |
| 5 | N9.5 Mi música vacío | MIA-1, MIA-2 | bajo | — |
| 6 | N9.6 Ficha | FIC-1, FIC-3, FIC-5 | medio | la ficha tiene muchas pruebas (X-ficha) |
| 7 | N9.8 Filtros: fechas | FIL-1 | medio | muchas pruebas de fechas |
| 8 | N9.9 Calendario | PRO-1 | bajo | — |
| 9 | N9.10 Géneros: saltos | GEN-1 | bajo | — |
| 10 | N9.11 Artista: estadísticas | ART-1 | bajo | — |
| 11 | N9.12 Escritorio: una sola barra | CAB-1 | medio | baja prioridad |
| 12 | N9.13 Capturas «después» y re-medida | todas | bajo | — |

Cada tarea nueva trae su requisito (`data/requisitos.yaml`, fase **W13**: X58–X68) y su prueba en
`tests/e2e/web.mjs`; **se publica en `main` solo si `python -m scraper.validar --fase W13` cumple** (regla del
proyecto: los valora Claude contra los requisitos). Las pruebas completas corren en GitHub, no en la sesión.

## 4. Tareas (bajo nivel)

Cada una está también en `data/tareas.yaml` con `pasos`, `cambios`, `valida` y `depende`.

| Tarea | Pasos de bajo nivel | Validación (medible) |
|---|---|---|
| **N9.2** | `site/styles.css`: en `.tarjeta .titulo` y en la fila del ranking, quitar `white-space: nowrap; text-overflow: ellipsis` y usar `-webkit-line-clamp: 2` con `overflow: hidden`; reservar la altura de 2 líneas para que la cuadrícula no baile | X58: en móvil y escritorio, un disco con título largo se ve en 2 líneas (`scrollHeight` ≤ 2 líneas de `line-height`) y un título corto no cambia la altura de la fila |
| **N9.3** | `site/styles.css`: degradado en el borde derecho de `#familias` mientras haya más pestañas; `site/app.js`: al pintar, `scrollIntoView({inline:'center'})` de la pestaña activa; asegurar que «Géneros» es alcanzable | X59: a 412 px, tras deslizar `#familias` a la derecha, «Géneros» está dentro de la pantalla y la pestaña activa siempre es visible |
| **N9.4** | `site/app.js`: con `estado.q` ocultar `#rapidos` y mostrar «Buscando en todos los años»; vacío con texto «Nada para «x»», botón «Quitar filtros» dentro del área y, si hay parecidos, la lista «¿Quisiste decir…?»; `site/i18n/*.json` | X60: con búsqueda no hay chips de fechas visibles y no hay ninguno marcado; con una búsqueda sin resultados hay un botón dentro de `#contenido` que restablece y devuelve discos |
| **N9.5** | `site/app.js`: estado vacío de Mi música con botón «Ver novedades» (va a la sección Novedades) y ocultar familias y Filtros en esa vista mientras esté vacía | X61: en `?milista=1` vacío hay un botón dentro de `#contenido` que lleva a Novedades |
| **N9.6** | `site/app.js` y `styles.css`: sin reseñas, una línea gris «Aún sin reseñas» en lugar de título grande; margen superior ≥ 16 px entre descripción del subgénero y la sección siguiente; acciones en una sola fila (); control anterior/siguiente con un solo borde | X62: en una ficha sin reseñas no hay `h3` de reseñas vacío; el margen tras la descripción ≥ 16 px; los dos botones anterior/siguiente sin radio de círculo |
| **N9.7** | `site/styles.css`: área de toque mínima 44 px (padding o `::after`) para «Ver todo», enlaces del pie, casillas y enlaces de la ficha y la estadística del artista, sin cambiar su aspecto; comprobar que el foco no queda tapado por la barra inferior | X63: en Novedades, Lo mejor, Filtros y ficha, **0** controles visibles con ancho o alto < 24 px y «Ver todo», pie y casillas ≥ 44 px de alto |
| **N9.8** | `site/index.html` y `app.js`: una sola sección «Fechas» con chips de periodo y, plegado, «Elegir mes» y Desde/Hasta; quitar el hueco de «Año y mes» | X64: el panel tiene una sola cabecera de fechas; ninguna sección colapsada deja más de 8 px de hueco |
| **N9.9** | `site/styles.css`: el número del día dentro de una pastilla con fondo (contraste ≥ 4,5 : 1 con el texto) | X65: cada celda con portada tiene el número con fondo opaco ≥ 80 % y contraste calculado ≥ 4,5 |
| **N9.10** | `site/app.js`: fila pegajosa con las familias de la pantalla de Géneros que salta a cada bloque; barra inferior sin destino activo en Géneros | X66: tocar una familia desplaza hasta su bloque; ningún destino de la barra inferior está activo en Géneros |
| **N9.11** | `site/app.js`: mostrar «Mejor valorado» solo si es distinto del último; etiquetar «En nuestra base: N álbumes» y «Discografía conocida: M» | X67: no hay dos estadísticas que apunten al mismo disco, y las dos cifras llevan etiqueta distinta |
| **N9.12** | `site/index.html`/`styles.css`: en ≥ 900 px los 4 destinos van en la misma fila que la marca y el buscador | X68: a 1280 px la altura de la cabecera ≤ 80 px y siguen los 4 destinos |
| **N9.13** | Repetir `docs/capturas/n9/` («despues-*»), medidas y comparar con §1; actualizar este documento con los números nuevos | Controles < 24 px = 0; títulos en 2 líneas; capturas enviadas al usuario como información |

## 5. Lo que este análisis no cubre (dicho claro)

- Falta usar las 105 capturas del usuario de AOTY, RYM y AllMusic (N9.14).
- No se hicieron pruebas con personas: las decisiones salen de guías, referencias y medidas.
- Algunas guías no se pudieron leer completas (Baymard de pago; APG sin reglas de foco): están marcadas arriba.

## 6. Cambios de código hechos (12-dic) — solo en local, SIN validar en GitHub y sobre un análisis incompleto

Cada cambio lleva su prueba en `tests/e2e/web.mjs` (X58–X67, fase W13) y se comprobó en local con un navegador
real antes de subir; las pruebas completas corren en GitHub (Pruebas). Estado por tarea:

| Tarea | Estado | Qué cambió | Medida antes → después (móvil 412 px) |
|---|---|---|---|
| N9.2 | código hecho, sin validar | Títulos de tarjeta y de ranking hasta en 2 líneas, altura reservada | títulos cortados en 1 línea → enteros en ≤ 2 líneas; misma altura en la fila (X58) |
| N9.7 | código hecho, sin validar | «Ver todo», casillas y ⓘ con zona de toque ≥ 24/44 px sin mover nada | controles < 24 px: Novedades 12 → 4, Lo mejor 5 → 4, Filtros 68 → 4; los 4 que quedan son enlaces del pie dentro de un texto (exentos en WCAG 2.5.8) (X63) |
| N9.3 | código hecho, sin validar | Degradado en los bordes de las pestañas y pestaña activa siempre visible | «Géneros» alcanzable, aviso de que hay más (X59) |
| N9.4 | código hecho, sin validar | Al buscar se ocultan las fechas rápidas; el vacío dice qué se buscó y trae botón «Quitar filtros» | chip «Reciente» marcado al buscar → oculto (X60) |
| N9.5 | código hecho, sin validar | Mi música vacío con botón «Ver novedades» | texto sin salida → botón que lleva a Novedades (X61) |
| N9.6 | código hecho, sin validar | Sin reseñas: sección compacta; 20 px de aire tras la descripción; anterior/siguiente sin borde doble | título de 22 px → etiqueta de 13 px (X62). FIC-2 y FIC-5 quedan como observados |
| N9.8 | código hecho, sin validar | «Año y mes» dentro de la sección Fechas (un solo título) | 2 secciones de fechas → 1, sin hueco (X64) |
| N9.9 | código hecho, sin validar | Número del día en pastilla opaca | contraste ≥ 14 : 1 en claro y oscuro (X65) |
| N9.10 | código hecho, sin validar | Saltos a cada familia en Géneros y barra inferior sin destino activo | 0 saltos → 9; 1 destino activo → 0 (X66) |
| N9.11 | código hecho, sin validar | «Último disco y mejor valorado» en una sola casilla; «Primer disco conocido» | dos casillas con el mismo disco → una (X67) |
| N9.12 | pendiente | — | Una sola barra en escritorio: se deja, es de baja prioridad y toca la cabecera fija (riesgo de romper el desplazamiento) |

Lo que sigue sin cumplirse a 24 px: los enlaces del pie (inline, exentos) y los títulos de canción de la ficha
(17 px de alto, pero separados 29 px: cumplen la excepción de separación de WCAG 2.5.8).
