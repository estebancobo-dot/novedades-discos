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


---

<!-- fundido desde docs/analisis-ux-decisiones.md el 13-dic-2026 -->
## Decisiones: qué se mantiene y qué se propone (N9.17, 12-dic-2026)

**Esto es para que lo revises tú. No se implementa nada nuevo hasta que lo veas.**
Se apoya en tres documentos: `docs/analisis-ux-capturas.md` (105 capturas tuyas + 15 webs online, una a una, con estilos medidos), `docs/analisis-ux-nuestra-web.md` (12 partes de nuestra web medidas) y `docs/analisis-ux-guias.md` (11 guías leídas, con lo que **no** se pudo leer).

### A. Los diez cambios ya hechos (N9.2–N9.11): confirmar o rehacer

Estado técnico: las Pruebas completas de GitHub están **en verde** en fb8e8a8, d364a7f y a48d80b. Esto es otra cosa: si el cambio tiene respaldo en lo estudiado.

| Cambio | Respaldo encontrado | Confianza | Decisión |
|---|---|---|---|
| **N9.2** Títulos de tarjeta a 2 líneas | Pitchfork no corta títulos (hasta 5 líneas) y genera huecos desiguales; NMT los corta a 1 línea con «…». Nuestro límite de 2 líneas con altura reservada evita los huecos | media | **Mantener** |
| **N9.3** Pestañas con difuminado y activa visible | Baymard: en móvil, recortar o difuminar el último elemento para indicar que hay más (guía parcial); NMT deja el último chip cortado como pista | media | **Mantener** |
| **N9.4** Búsqueda: vacío con salida y sin fechas rápidas | NN/g (completa): un vacío debe explicar el estado y dar camino directo a la tarea | alta | **Mantener** |
| **N9.5** Mi música vacío con botón «Ver novedades» | NN/g (completa): vacío como camino directo | alta | **Mantener** |
| **N9.6** Ficha: sin reseñas compacta, aire, control sin doble borde | Metacritic explica el vacío («tbd, tras 4 notas»); el resto es observación nuestra, sin guía que lo respalde | baja | **Mantener** (cambio pequeño y reversible); no se cuenta como «validado por estudio» |
| **N9.7** Zona de toque ≥ 44 px sin cambiar el aspecto | WCAG 2.5.8 (completa) pide 24 px y cumple por excepciones: **medido hoy con un cálculo aproximado propio (`tests/e2e/tamano_objetivo_ficha.cjs`), dentro de la ficha 0 controles fallan el criterio de espaciado** y los menores de 24 px son enlaces en línea o están separados. 44 px es nivel AAA (2.5.5); el 44 de Apple no se pudo confirmar (solo lo cita Baymard) | media | **Mantener**; no es obligatorio, es mejora |
| **N9.8** Filtros: una sola sección «Fechas» | Solo observación nuestra | baja | **Mantener** |
| **N9.9** Calendario: número del día en pastilla opaca | WCAG 1.4.3 (completa): 4,5:1; medido ≥ 14:1 en claro y oscuro. ListenBrainz es el contraejemplo (etiquetas solapadas ilegibles) | alta | **Mantener** |
| **N9.10** Géneros: saltos entre familias; barra inferior sin destino activo | Solo observación nuestra (y RYM tiene un índice de géneros) | baja | **Mantener** |
| **N9.11** Artista: casilla fusionada «Último disco y mejor valorado» | NMT muestra contador de lanzamientos y evita duplicados; resto, observación nuestra. La prueba de GitHub falló una vez por esto y se corrigió | media | **Mantener** |

Resultado: **ninguno se rehace**. Tres tienen respaldo alto o medio-alto, tres medio, cuatro solo observación propia (se dice claro).

### B0. Corrección importante (12-dic)

**N9.21 (desglose de reseñas positivas/mixtas/negativas) ya existe** en la ficha: `htmlNotaGrande` pinta la palabra de la nota («Muy favorable»), «según N reseñas» y la barra verde/amarilla/roja con porcentajes, y `htmlCritica` filtra por positivas/mixtas/negativas (comprobado en el código y con pruebas en `web.mjs`). Mi propuesta se basó en una captura de ficha sin reseñas. Queda cerrada como ya hecha. Es el motivo de la sección E: **cada idea se contrasta con el código antes de decidir**.

### B. Lo nuevo que salió de la medición (propuesta, sin implementar)

| Id | Qué | Evidencia | Validación propuesta |
|---|---|---|---|
| N9.18 | **Tabla en móvil**: la columna del sello queda de 1 carácter y el texto se parte letra a letra; cabecera cortada | Captura `02-vista-tabla-movil` (medido, 412 px) | X: a 412 px ninguna celda de la tabla tiene menos de 4 caracteres de ancho útil ni se parte por letras; sin desborde de la página |
| N9.19 | **Ficha, «Parecidos»**: la fecha se parte en 2 líneas en unas filas y en otras no | Captura `03-ficha-abajo-movil` | X: la fecha de cada fila de «Parecidos» ocupa una línea |
| N9.20 | **Discografía del artista con filtro por tipo** (álbum/EP/directo…) y contador | NMT ficha de artista (captura y móvil); tenemos el tipo en los datos del artista (`primary-type` de MusicBrainz) | X: en la página de artista hay filtro por tipo y el contador cambia; a comprobar antes que los datos de tipo llegan a la web |
| N9.21 | **Desglose de reseñas** positivas/mixtas/negativas con barra y etiqueta («Generally Favorable») | Metacritic ficha móvil | **Antes hay que comprobar** si guardamos la nota de cada reseña; si no, no se hace |
| N9.22 | **Teclado**: Escape cierra ficha y leyenda, el foco vuelve a quien abrió, las pestañas responden a flechas | APG diálogo modal y pestañas (completas) | Prueba en `web.mjs`: tras abrir y cerrar con Escape, `document.activeElement` es el botón de origen; flechas cambian de pestaña. Hoy solo hay 1 uso de ArrowLeft y no se comprueba el foco |

No propuestos (a propósito): copiar banners, vídeos, publicidad o el diseño de ninguna web; reorganizar la ficha (NMT pone las acciones bajo la carátula; tú no lo has pedido y la evidencia es de una sola web).

### C. Lo que sigue sin saberse

- Apple HIG y Material 3: no se pudieron leer; 44 pt y 48 dp **sin confirmar** en la fuente.
- Baymard sobre autocompletado: de pago, sin consejos leídos.
- Metacritic y Musicboard bloquean con pantalla de seguridad (no se evita); AnyDecentMusic y ListenBrainz sin medir en vivo.
- `metacritic/01-movil.jpg` sin abrir.
- Contraste y foco de teclado de nuestras pantallas: sin medir salvo el calendario.
- Mi música con discos solo se probó con datos de prueba (6 guardados).

### D. Qué necesito de ti

Una de estas respuestas:
1. **«Adelante con N9.18 y N9.19»** (defectos medidos, bajo riesgo).
2. Añadir también N9.20 y/o N9.22.
3. Cambiar la lista (quitar o pedir otra cosa).

### E. Ficha de disco: cada idea de las capturas → decisión (N9.23, contrastada con el código)

Columnas: **Ya** = lo que `site/app.js` hace hoy (verificado leyendo `abrirFicha`, `htmlCritica`, `htmlNotaGrande`, `htmlCanciones`, `htmlRelacionados`, `enlacesEscucha`).

| # | Idea (de dónde) | Ya | Decisión | Motivo |
|---|---|---|---|---|
| 1 | Nota agregada con palabra, «según N reseñas», barra y desglose (Metacritic, AOTY) | **sí** | ya lo tenemos | — |
| 2 | Filtrar reseñas por positivas/mixtas/negativas (Metacritic) | **sí** | ya lo tenemos | — |
| 3 | Caja de color con la nota de cada reseña (AOTY, ADM) | **sí** | ya lo tenemos | La barra bajo la cifra de AOTY no añade información |
| 4 | Nota de usuarios, «tu nota», estrellas, contadores sociales (AllMusic, AOTY, RYM) | no | **descartar** | No hay datos de usuarios y no inventamos; no somos una red social |
| 5 | Reseña completa dentro de la ficha (AllMusic, RYM) | no | **descartar** | Derechos de autor: mostramos extracto y enlace a la fuente |
| 6 | Pestañas o acordeones dentro de la ficha (AOTY, AllMusic, RYM) | no (columna única, 2516 px en móvil) | **a decidir contigo** | Tres webs la dividen; la nuestra es larga. Es decisión de producto: plegar «Ver la nota en», «Aparece en» y «Comprar» ahorraría mucho scroll, pero esconde enlaces |
| 7 | Bloque de datos etiqueta→valor: tipo, fecha, sello, duración, puesto del año (AllMusic, RYM, NMT, AOTY «Details») | parcial (línea de texto + aviso de duración + puesto aparte) | **adoptar → N9.25** | Lo hacen 4 de 4 referencias; los datos ya existen; riesgo bajo |
| 8 | Botones de servicio grandes y de igual altura (AOTY 3 botones ~45 px, RYM cuadrados ~95 px, NMT) | no | **adoptar → N9.26** | Medidos a 33 px; ahora ≥ 44 px con monograma de color |
| 9 | Logos de marca de cada servicio (RYM, AllMusic) | no | **descartar** | Uso de marcas sin licencia; el nombre en texto basta |
| 10 | Servicio sin enlace directo atenuado (NMT) | **sí** (discontinuo + lupa + nota «la lupa indica una búsqueda») | ya lo tenemos | — |
| 11 | Pistas: duración total, numeración, enlace por pista | **sí** (total «N canciones, X min», `<ol>`, enlace a Deezer o servicio elegido) | ya lo tenemos | — |
| 12 | Pistas destacadas / nota por pista / «POPULAR» (AllMusic, AOTY, NMT) | no | **adoptar → N9.29** | Deezer da el `rank` de cada pista en la petición que ya hacemos; sale cuando la carga lo guarde |
| 13 | Zebra en la lista de pistas (RYM) | no | **descartar** | Solo estilo; sin evidencia de mejora |
| 14 | Antigüedad relativa de la reseña, «4d» (AOTY) | no | **adoptar → N9.28** | Se añade «hace N d» sin quitar la fecha completa |
| 15 | «Solo edición impresa» (ADM, AOTY) | no | **adoptar → N9.32** | El texto ya llegaba en 16 de 191 reseñas de AnyDecentMusic |
| 16 | Anterior/siguiente con miniatura (RYM) | flechas ‹ › | **descartar** | Ya hay navegación; la miniatura añade peso |
| 17 | Portada ampliada (AOTY) | **sí** | ya lo tenemos | — |
| 18 | Etiquetas como chips que filtran (AOTY, NMT) | **sí** (subgéneros y etiquetas enlazadas) | ya lo tenemos | — |
| 19 | Artistas parecidos en círculos (AOTY) | no | **adoptar → N9.31** | ListenBrainz «similar-artists»; 20 de 30 artistas con resultado; van en la página del artista |
| 20 | Listas en las que aparece el disco (RYM) | **sí** («Aparece en» + listas de fin de año) | ya lo tenemos | — |
| 21 | Enviar corrección o enlace (AllMusic, AOTY) | no | **adoptar → N9.27** | Botón «Avisar de un error» que abre una incidencia de GitHub con el disco ya escrito |
| 22 | Estado vacío explicado (Metacritic «tbd»; NN/g) | **sí** («Sin reseñas encontradas todavía») | ya lo tenemos | — |
| 23 | Reproductor integrado (AllMusic, ListenBrainz) | **sí** («Escuchar aquí» con Deezer) | ya lo tenemos | — |
| 24 | Compartir, migas, guardar/escuchado/favorito (NMT, RYM, AllMusic) | **sí** | ya lo tenemos | Acciones visibles en la primera pantalla (a ~626 px de 923) |
| 25 | Boletín por correo (AllMusic) | no | **descartar** | Tenemos RSS y calendario |
| 26 | Paginación de reseñas e «incluir todos los idiomas» (RYM) | no («Ver las N reseñas» plegado) | **descartar** | Todos los discos son en inglés por regla; pocas reseñas por disco |

**Resultado de la ficha:** 12 ya lo tenemos, 9 descartar (con motivo), 1 adoptar (N9.25), 3 a comprobar, 2 a decidir contigo (6 y 21).
Pendiente de la misma forma: Novedades, Lo mejor, Próximos, Mi música, Artista, Buscador, Filtros, Géneros, Cabecera y Leyenda.

#### E2. Descartes reconsiderados (a petición del usuario, mensaje 241)

Criterio: si la función tiene sentido y el dato se puede sacar con APIs gratuitas y sin saltarse límites, se hace; antes de construir se **mide** con la fuente real y, si no sirve, se cierra con el motivo.

| Idea | Antes | Ahora | Tarea |
|---|---|---|---|
| Nota de usuarios | descartar (no hay datos) | **se intenta**: Discogs y MusicBrainz tienen valoraciones públicas; se mide la cobertura primero | N9.30 |
| Pista popular | a comprobar | **se intenta**: comprobar si Deezer da la popularidad de cada pista en la respuesta que ya pedimos | N9.29 |
| Artistas parecidos | a comprobar | **se intenta** con ListenBrainz (ya lo usamos para la fama) | N9.31 |
| Solo edición impresa | descartar (no hay dato) | **se intenta**: AnyDecentMusic lo escribe en su lista; comprobar que el lector lo recibe | N9.32 |
| Antigüedad relativa | descartar | **se hace** (barato, sin datos nuevos) | N9.28 |
| Botones de servicio grandes | a comprobar | **se hace**: igual altura ≥ 44 px y monograma de color, **sin logos de marca** (licencia) | N9.26 |
| Avisar de un error | a decidir | **se hace**: botón que abre una incidencia de GitHub con el disco ya escrito | N9.27 |
| Bloque de datos etiqueta→valor | adoptar | **se hace primero** | N9.25 |
| Pestañas/acordeones en la ficha | a decidir | **no por ahora**: esconder enlaces no tiene evidencia clara de mejora; se revisa cuando la ficha esté completa | — |
| Reseña completa, logos de marca, boletín, paginación, zebra, miniatura anterior/siguiente | descartar | **siguen descartadas**: derechos, licencia o sin beneficio | — |

Orden de la ficha: N9.25 → N9.26 → N9.27 → N9.28 → N9.29 → N9.30 → N9.31 → N9.32. Cada una con su prueba, subida y resultado de GitHub antes de pasar a la siguiente.

### F. Artista: cada idea de las capturas → decisión (N9.23, contrastada con el código)

Columna **Ya** = lo que `site/app.js` hace hoy (leído en `pintarArtista`, `htmlDiscografia`, `lineaOrigen`, `resumenArtista`). Datos medidos el 13-dic en `data/artistas.json`: 8.118 artistas, mediana 6 discos en la discografía, el 10 % pasa de 26, el máximo es 100.

| # | Idea (de dónde) | Ya | Decisión | Motivo |
|---|---|---|---|---|
| 1 | Origen y año de formación en la cabecera (AllMusic «Active/Born», AOTY «Details», RYM «Born») | **sí** (`lineaOrigen`) | ya lo tenemos | Miembros y «artistas relacionados» no vienen en los datos que pedimos a MusicBrainz |
| 2 | Botón «Seguir» (AllMusic, AOTY, RYM) | **sí** (`botonSeguir`) | ya lo tenemos | Sin contador de seguidores: no somos red social |
| 3 | Nota agregada del artista (AOTY «Critic score · based on N reviews») | **sí** (media de los discos, «nota media») | ya lo tenemos | — |
| 4 | Foto del artista y biografía (AllMusic, AOTY, RYM) | no | **foto: adoptar → N9.39** · **biografía: a comprobar → N9.40** | 13-dic, a petición del usuario (mensaje 245): la foto sale de Deezer (`/artist/<id>/image`, 15 de 15 artistas medidos la tienen) con enlace a Deezer como crédito, sin guardar nada. La biografía por nombre solo existe en 2 de 20 artistas y puede confundir homónimos: antes de usarla se mide el camino fiable (enlace de Wikidata de MusicBrainz) |
| 5 | Seguidores (AOTY, RYM) y valoraciones de usuarios | no | **seguidores: adoptar → N9.35** · **valoraciones: ver N9.30** | Los seguidores de Deezer ya los guardamos (`fama_artistas.json`, 9.182 artistas); las valoraciones de usuarios dependen de la nota de Discogs (N9.30) |
| 6 | Filtro de la discografía por tipo, con contador por tipo (AOTY «Type», RYM secciones, NMT) | **sí** (chips) + contador (N9.20) | ya lo tenemos | — |
| 7 | Orden de la discografía (AOTY «Release ⌄», AllMusic selector) | **sí** (nuevo, antiguo, nota, popular) | ya lo tenemos | — |
| 8 | «Ocultar singles» (AOTY) | no | **adoptar → N9.38** | Se piden también los singles a MusicBrainz (0–41 por artista); «Todos» los deja fuera y tienen su propio filtro |
| 9 | «Mostrar 11 de 16 · ver todo» (RYM) | **sí** (12 y «Ver los N») | ya lo tenemos | — |
| 10 | Buscador dentro de la discografía (RYM «filter discography») | no | **adoptar → N9.37** | Solo aparece con más de 12 discos (el 10 % de los artistas pasa de 26) |
| 11 | Miniatura, nota y número de reseñas alineados por fila (RYM tabla) | **sí** (portada, año, reseñas, listas, tipo, nota) | ya lo tenemos | — |
| 12 | Etiqueta de tipo tras el título (RYM «[live]») | **sí** (`d-tipo`) | ya lo tenemos | — |
| 13 | Artistas parecidos en círculos (AOTY) | **sí desde N9.31** (chips con nombre, solo los que están en la web) | ya lo tenemos | Sin fotos (descartada la idea 4) |
| 14 | Carrusel «más discos» (AOTY) | no | **descartar** | Es la propia discografía, que ya está en la misma página |
| 15 | Pestañas con contador / acordeones (RYM, AllMusic) | no (página corta, 3 bloques) | **descartar** | Mediana 6 discos: no hace falta plegar nada |
| 16 | Reproductor del artista (AllMusic «Top tracks» de Spotify) | no | **adoptar → N9.36** | Widget de Deezer del artista, que solo se carga al pulsar (como el del disco) |
| 17 | «Appears on» y colaboraciones (RYM) | no | **a comprobar → N9.40** | MusicBrainz no lo trae en las peticiones que hacemos; se mide el coste antes de decidir |
| 18 | «Submit corrections» (AllMusic) | **solo en la ficha de disco** (N9.27) | **adoptar → N9.33** | Mismo botón, mismo coste (incidencia de GitHub) |
| 19 | Compartir el artista (RYM «Share this») | no, pero la página del artista ya tiene dirección propia (`?artista=`) | **adoptar → N9.33** | Se reutiliza `compartir()` de la ficha |
| 20 | Controles táctiles de la página del artista ≥ 24 px (WCAG 2.5.8) | 6 controles < 24 px medidos (pie 15 px, chips «ver ficha» 22 px) | **adoptar → N9.34** | Es medida nuestra, no de una web |

### G. Huecos que quedan (revisión del 13-dic, ficha y artista) — N9.44

Revisado con las capturas reales de la web, el código y las pruebas. **No es «todo hecho»**: esto es lo que falta.

| # | Hueco | Qué falta | Tarea |
|---|---|---|---|
| 1 | Datos reales de N9.29, N9.31, N9.35 (fans), N9.39 (foto) | Llegan con la carga completa en marcha y la publicación posterior; se comprueba con `python -m scraper.verificacion` | N9.29, N9.31, N9.35, N9.39 |
| 2 | Nota de usuarios de Discogs | Se guarda con la carga; falta medir cobertura y, si ≥ 20 %, mostrarla | N9.30 |
| 3 | Biografía y «Appears on» | Medir el camino por Wikidata y el coste de «Appears on» | N9.40 |
| 4 | Contraste y foco de teclado (WCAG 1.4.3, 2.4.7) | Contraste medido hoy en ficha y artista, claro y oscuro: fallaba el monograma de los servicios (3,6–4,1; corregido). Foco de teclado y orden de tabulación **sin medir** | N9.24 |
| 5 | Teclado según APG (ficha como diálogo, filtros) | Sin pruebas | N9.22 |
| 6 | Pestañas o acordeones en la ficha | **Sin decidir**: la ficha es larga en móvil y con la letra mayor lo es más | N9.45 |
| 7 | Comparación lado a lado con capturas de las referencias | Solo hecha a mano para la ficha publicada y el artista; falta una captura nuestra junto a cada referencia | N9.44 |
| 8 | Escritorio de la ficha (1280 px) | Sin revisar tras subir la letra | N9.44 |
| 9 | Tidal: el usuario dice que no funciona | Sin ejemplo concreto; medidas: 8 de 12 fichas con enlace directo, 4 con song.link | N0.17 |
| 10 | Metacritic y Musicboard | Devuelven una página de seguridad; no se salta | — |
| 11 | Resto de pantallas | Novedades, Lo mejor, Próximos, Mi música, Buscador, Filtros, Géneros, Cabecera y Leyenda sin decidir | N9.23 |

### H. Listado principal (Novedades, vistas tarjetas, lista y tabla): cada idea → decisión (N9.23, contrastada con el código)

Contrastado con `pintar`, `tarjeta`, `pintarTabla`, `semanaNav`, `puntosInteres`, `filaCita` de `site/app.js` y con los datos (13.013 discos: 12.614 álbumes y 399 en directo; 1.588 «destacados»). **Las capturas nuestras de este listado todavía no se han revisado una a una con medidas de letra y espacios (N9.48): esto es la decisión sobre las ideas, no el visto bueno visual.**

| # | Idea (de dónde) | Ya | Decisión | Motivo |
|---|---|---|---|---|
| 1 | Cambiar de semana con anterior/siguiente (AllMusic «<» y selector, NMT «This week») | **sí** (‹ Semana del… ›, desactivadas en los extremos) | ya lo tenemos | El selector con lista de 5 semanas de AllMusic no aporta sobre las flechas |
| 2 | Agrupar por día (ListenBrainz) | no (por semana) | **descartar** | NMT, AllMusic y AOTY agrupan por semana; la fecha va en cada tarjeta |
| 3 | Título de la tarjeta entero, en 2 líneas (NMT, Metacritic) | **sí** (N9.2) | ya lo tenemos | — |
| 4 | Nota en un cuadro de color sobre la portada (Metacritic, ADM, AOTY) | **sí** (`cajaNota`) | ya lo tenemos | — |
| 5 | Insignia «Editors' Choice» sobre la portada (AllMusic) | no en la tarjeta (solo existe la sección «Destacados» y el filtro) | **adoptar → N9.47** | 1.588 discos son «destacados» (12 %); una marca pequeña los distingue sin entrar en la ficha |
| 6 | Cita breve de la crítica con su firma (AllMusic) | **sí** («Discos a seguir», `filaCita`) | ya lo tenemos | — |
| 7 | Sello en la tarjeta (AllMusic) | no (sí en lista y tabla) | **descartar** | Espacio de la tarjeta a 2 columnas; el sello está en la ficha, la lista y la tabla |
| 8 | Contador de lanzamientos (NMT «9954 releases») | **sí** («N discos» en cada bloque y en la tabla) | ya lo tenemos | — |
| 9 | Filtro de texto rápido sobre la lista (NMT) | **sí** (buscador de la cabecera + panel de filtros) | ya lo tenemos | — |
| 10 | «Under the radar» (AOTY) | **sí** (con el mismo nombre) | ya lo tenemos | — |
| 11 | «Highly anticipated» / próximos (AOTY) | **sí** («Próximos lanzamientos», «Ver los N próximos») | ya lo tenemos | — |
| 12 | «Browse by» década, año, mes, semana (AOTY) | **sí** (fechas rápidas, filtro de año, calendario) | ya lo tenemos | — |
| 13 | «Popular now» (AOTY) | **sí, sin etiqueta** (dentro de cada semana se ordena por fama) | ya lo tenemos | No se enseña el criterio; se explica en la leyenda |
| 14 | Rejilla solo de portadas (AOTY listas) | no | **descartar** | Sin texto no se puede decidir qué abrir |
| 15 | Rejilla de 2 columnas en móvil (NMT, AOTY, AllMusic) | **sí** | ya lo tenemos | — |
| 16 | Doble nota crítica / usuarios (AOTY) | no | **descartar** | No hay nota de usuarios (N9.30 mide Discogs) |
| 17 | Fila de 7 iconos de servicio en cada tarjeta (RYM charts) | no | **descartar** | Recargaría la tarjeta; los servicios están en la ficha con botones grandes |
| 18 | Píldoras de tipo: álbum, EP, directo… (ListenBrainz, Pitchfork) | solo marca «Directo» en la portada | **descartar** | 12.614 de 13.013 son álbumes y 399 directos: un filtro casi no filtra |
| 19 | Conmutador cuadrícula / lista / tabla (AllMusic tabla, RYM tabla) | **sí** | ya lo tenemos | La tabla en móvil se arregló en N9.18 |
| 20 | Estado «sin resultados» explicado (NN/g) | **sí** («Sin resultados» con sugerencias) | ya lo tenemos | — |
| 21 | Carga: no enseñar lo que no es (NN/g, medida propia del 13-dic) | **corregido** (N9.46: «Cargando…» en vez del listado inicial al recargar un artista o ficha) | ya lo tenemos | El índice de 5 MB sigue siendo lento en red lenta |

---

<!-- fundido desde docs/analisis-ux-capturas.md el 13-dic-2026 -->
## Revisión captura a captura de las capturas del usuario (N9.14)

> **Corrección 12-dic (N9.23):** la columna «Lo nuestro» se escribió mirando capturas de nuestra web; al contrastarla con el código de la ficha (`site/app.js`) 7 filas estaban mal (duración total, «según N reseñas», barra positivas/mixtas/negativas, puesto del año, pistas enlazadas, anterior/siguiente). Están corregidas. **Las filas de las demás pantallas aún no se han contrastado con el código**; se hace pantalla a pantalla en N9.23.


Se han abierto una a una (12-dic-2026). Móvil Android, 1080 × 2424 px (≈ 360 px CSS de ancho a escala 3). Cada fila: qué se ve,
funciones, estilo (lo que se aprecia a ojo en la captura; no hay medidas exactas) y qué tenemos nosotros.
Hasta que no esté marcada «revisada» la captura, no cuenta en `tests/test_analisis_ux.py`.

### AllMusic

| Captura | Pantalla | Qué se ve (funciones y estilo) | Lo nuestro |
|---|---|---|---|
| allmusic/19006ef6 | Artista (SOAK) → Discografía | Dos selectores nativos a ancho completo («Main Albums», «Year (Oldest to Newest)»). Filas con miniatura cuadrada (~54 px CSS), año, título en azul con icono de reseña, sello y 5 estrellas cian con medias. Fila con fondo azul claro = «album pick» y leyenda «blue highlight denotes album pick». Debajo, acordeones azules a todo ancho (Songs, Credits, Related, Moods and Themes) | Discografía con portada, año, nº de reseñas y nota (N4.5), filtro por tipo en chips y orden. Sin marca de «disco recomendado» en la discografía; sin créditos ni «estados de ánimo» |
| allmusic/1f36b230 | Nuevos lanzamientos | «Featured New Releases for December 4, 2026» con selector de semana (hoja nativa con 5 semanas + «All New Releases»); dos botones oscuros anchos «Editors' Choice» y «All New Releases» | Flechas de semana anterior/siguiente (N4.10); no hay lista de semanas para saltar directo ni botón «solo destacados de la crítica» |
| allmusic/3072cb3c | Nuevos lanzamientos (tarjetas) | Rejilla de 2 columnas: portada grande, insignia «Editors' Choice» (icono + texto, abajo a la izquierda sobre la portada), artista en texto normal, título en azul y negrita, sello, género («Pop/Rock»), 5 estrellas cian y **reseña corta de 8 líneas firmada** («— Fred Thomas») con interlineado muy amplio | Tarjeta sin texto de reseña, con puntos, subgénero y nº de reseñas; «MUST-HEAR» solo en Lo mejor |
| allmusic/36234a9e | Artista (SOAK) → cabecera | Foto a todo ancho con crédito, nombre + «(followed by 28 users)», botón naranja «Follow Artist +», biografía de 2 líneas + «Read Full Biography», filas «Active 2010s - 2020s» y «Born May 2, 1996 in Derry, Northern Ireland» | Origen, año de formación y «Seguir»; sin foto ni biografía (decisión: no se copian textos); no mostramos nº de seguidores |
| allmusic/37a78ec7 | Artista → escuchar | Botón azul «Set Your Streaming Service» + «Suggest Streaming Links»; «STREAM OR BUY:» con logos de Amazon y Apple Music; «Album Highlights» con 3 portadas y «See Full Discography» | «Mi servicio» y botón principal de escucha en la ficha del disco; en el artista no hay escucha |
| allmusic/4112dc46 | Artista → discografía, selector de tipo abierto | Hoja nativa con «Main Albums / Singles & EPs / All» | Chips de tipo en la discografía |
| allmusic/5c5765fe | Artista → final de página | «See Full Discography»; seis acordeones azules a ancho completo y alto ~45 px CSS (Biography, Discography, Songs, Credits, Related, Moods and Themes) con chevron; «Submit Corrections» | Ficha de artista en una sola página larga, sin acordeones; no hay «enviar corrección» |
| allmusic/66315629 | Ficha de disco → datos | Tabla etiqueta/valor a dos columnas: Release Date, Duration (41:15), Genre (Pop/Rock, enlace), Styles (4 estilos, enlaces azules); «Set Your Streaming Service» + «Suggest Streaming Links»; «STREAM OR BUY» Amazon / Apple Music; acordeón «Review by AllMusic» | Fecha y sello junto al título; subgéneros como chips con descripción; duración total sí («N canciones, X min» bajo las pistas), pero fuera de una tabla de datos; escucha/compra en botones propios |
| allmusic/74d268d8 | Ficha de disco → cabecera | Portada a ancho completo (~330 px CSS), título blanco + artista en azul, dos botones naranjas «Add to Custom List» / «Add to Collection», filas «AllMusic Rating» (estrellas cian), «User Rating (7)» (estrellas rojas) y «Your Rating» (estrellas vacías, para puntuar) | Portada grande, acciones Escuchar luego/Escuchado/Favorito; **nota en cuadro de color 0-10** con palabra («Muy favorable») y «según N reseñas», no estrellas; no hay nota de usuarios ni «tu nota» (no hay datos de usuarios) |
| allmusic/79788500 | Ficha → reseña abierta | «Highway to Hell Review by Fred Thomas» (autor enlazado), texto largo a ~18 px con interlineado ~2, nombres de artistas enlazados dentro del texto | Mostramos solo extracto y enlace a la reseña original (no se copian textos completos) |
| allmusic/9609eb67 | Nuevos lanzamientos (clásica) | Misma tarjeta que 3072cb3c: insignia «Editors' Choice», artista (a veces varias líneas), título azul, sello, género, estrellas, reseña breve con firma; abajo botón azul «<» (semana anterior) + selector «Week of Dec 04, 2026» | Flechas de semana (N4.10); no hay selector de semana |
| allmusic/9668b14d | Ficha de disco → final | Siete acordeones azules (Review, User Reviews, Track List, Credits, Additional Releases, Similar Albums, Moods and Themes) + «Submit Corrections» + formulario de boletín semanal «SIGN UP FOR OUR WEEKLY NEW RELEASES NEWSLETTER» | Ficha en una sola página larga con secciones abiertas (reseñas, pistas, escuchar, comprar, parecidos); sin acordeones, sin boletín (tenemos RSS) |
| allmusic/a91895c8 | Nuevos lanzamientos → cabecera | Cabecera negra: logo, menú hamburguesa y buscador a ancho completo (sin icono, solo borde); gran hueco de anuncio; tres botones apilados a ancho completo: «Featured New Releases» (activo, azul), «Editors' Choice», «All New Releases» (grises) = 3 vistas del mismo listado; título «Featured New Releases for December 4, 2026» con selector de semana | Buscador en cabecera; 4 destinos en barra inferior; sin vistas «solo destacados»/«todo» separadas (tenemos el chip Destacados en Filtros) |
| allmusic/d4f69106 | Artista → datos y reproductor | Filas Active / Born / Genre / Styles (enlaces); botón verde «Listen on Spotify» y reproductor embebido de Spotify («Top tracks», Seguir, lista con duración) | Reproductor de Deezer en la ficha del disco (30 s); no en el artista |
| allmusic/e76a6283 | Ficha de disco → final (idéntica a 9668b14d) | Misma pantalla que 9668b14d (7 acordeones + boletín) | (duplicada: no aporta nada nuevo) |
| allmusic/f966d00c | Nuevos lanzamientos, semana anterior | Tarjeta de clásica con 4 estrellas y reseña corta; abajo «<» azul, selector «Week of Nov 27, 2026» y «>» azul (flechas cuadradas 105 px = ~35 px CSS) | Flechas de semana propias (N4.10) |
| allmusic/fd1bbf0c | Ficha de disco → lista de pistas | Filas de 45 px CSS con corazón gris (favorita de pista), nº, título azul, artista, duración alineada a la derecha; las pistas destacadas («picks») con fondo azul claro | Lista de pistas con nº, título y duración; sin pistas destacadas ni favorito por pista |

### Album of the Year (AOTY) — oscuro, móvil Android

| Captura | Pantalla | Qué se ve (funciones y estilo) | Lo nuestro |
|---|---|---|---|
| aoty/06f95bdc | Ficha de disco → resumen | Pestañas horizontales con scroll (OVERVIEW, USER REVIEWS, LISTS, COMMENTS (20), DIS…) en mayúsculas con espaciado de letra; artista (gris) y título (negrita) centrados; portada centrada ~180 px CSS; tarjeta con **CRITIC SCORE 74 «Based on 4 reviews»** y **USER SCORE 76 «Based on 88 ratings»**, cada nota en cifra grande con barra de color (verde) debajo; fila de iconos con contadores (estrella 0, corazón 17, auriculares 104, colección 116, listas 56); bloque DETAILS con «SUBMIT CORRECTION» y la fecha como enlace | Ficha con nota agregada en cuadro de color, «según N reseñas» y barra positivas/mixtas/negativas con filtro (comprobado en el código); **no hay nota de usuarios, ni contadores sociales, ni pestañas dentro de la ficha** (todo en una página larga) |
| aoty/0f16a133 | Portada → final | Fila de lanzamientos con tipo bajo cada uno (LP, Compilation, Mixtape, Demo); «VIEW MORE» (botón píldora con borde); «USERS' BEST SONGS OF 2026» (miniatura 44 px CSS, canción, artista, nota verde 96 a la derecha); «BEST ALBUMS OF 2026» con lista de medios (Pitchfork, Needle Drop, AllMusic, NME, Rolling Stone, Guardian) con su logotipo y nombre en mayúsculas | «Lo mejor» con ranking y listas de fin de año por medio dentro de la ficha; no hay entrada directa «mejores del año según cada medio» |
| aoty/1749f6b6 | Portada → medios y géneros | Mismos medios; «POPULAR GENRES» (Rock, Pop, Indie Rock, Metal, Alternative Rock, Singer-Songwriter) como lista de filas con línea fina y alto ~35 px CSS; pie con botón verde «SEPTEMBER PLAYLIST» y «GO AD-FREE», y enlaces ALBUMS (Highest Rated, Must Hear Albums, Year End Lists…) / ARTISTS | Pantalla de Géneros propia con ~40 filas y descripción; sin «géneros populares» en la portada |
| aoty/244315cd | Portada (inicio) | Cabecera: logo «AOTY» grande, «SIGN IN», hamburguesa; bloque «AOTY 2026» (resalte morado) con 4 accesos CRITICS / USERS / SONGS / LISTS con icono; «NEW RELEASES» con selector «ALBUMS ⟳» y «VIEW ALL»; tarjetas en 2 columnas: portada ~160 px CSS, artista (gris) y título (negrita), debajo **dos notas**: «84 critic score (13)» y «81 user score (4,594)» con barra de color (verde/amarillo) | Tarjeta con portada, título, artista, fecha, subgénero y nº de reseñas; la nota solo como cuadro sobre la portada si existe; sin nota de usuarios |
| aoty/270d22b1 | Ficha → portada ampliada | Ventana «Cover Art» con icono, botón ✕ redondo y la portada a ancho completo (~320 px CSS) | Portada ampliada al tocar (N4.15) |
| aoty/451f0d3a | Listas → «Recent best music» | Rejilla de 3 columnas de portadas sin texto; pie con enlaces | No hay rejilla solo de portadas |
| aoty/4637edd9 | Ficha → portada ampliada (idéntica a 270d22b1) | Misma ventana «Cover Art» con ✕ (otra captura de la misma pantalla) | Ídem |
| aoty/58fefe50 | Listas de fin de año | Lista larga de filas de texto («The Sunday Times' 20 Best Albums of 2026», «Slate's…», «Pitchfork's 30 Best Pop Albums…», PopMatters por género…), cada una con línea fina y alto ~35 px CSS; banda turquesa «Become a Subscriber» | Cada disco enseña en qué listas de fin de año aparece (texto); **no hay pantalla navegable de listas por medio** |
| aoty/5a4c2331 | Ficha → relacionados | «RELATED MEDIA» (fuente en naranja, titular, fecha) con «SUBMIT A LINK»; «SIMILAR ARTISTS» en círculos (~90 px CSS) con scroll horizontal; «TAGS» como chips gris oscuro + «Add Tag»; pie con enlaces ALBUMS / ARTISTS / GENRE / MORE (On This Day, Newsworthy, User Updates) | «Discos parecidos» en la ficha; etiquetas como enlaces; sin artistas parecidos, sin etiquetas editables |
| aoty/6829740b | Portada → «Under the radar» y «On this day» | «UNDER THE RADAR» (carrusel horizontal de portadas con artista/título), un candado en un disco bloqueado (solo suscriptores); «ON THIS DAY»: «15 YEARS AGO» con portada grande centrada, artista, título y notas critic/user con barras | Bloque «Under the radar» propio (discos con pocas reseñas); no hay «tal día como hoy» |
| aoty/6d3e0eb6 | Artista → discos | Botón «+ FILTER» y orden «Release ⌄» (menú: Release, Critic Score, User Score, Popularity); secciones Albums / EPs; rejilla de 3 columnas con portada, título, año y las dos notas (critic/user con nº) | Discografía en lista (no rejilla) con orden por fecha/nota/destacados |
| aoty/7414e142 | Portada → «Newsworthy» | Lista de noticias: miniatura 66 px CSS, fuente en naranja, titular, corazones y comentarios; «VIEW MORE»; «BROWSE BY» | No agregamos noticias (decisión del proyecto: solo discos) |
| aoty/82a5874d | Ficha → detalles, enlaces y reseñas | Caja «DETAILS» (fecha, formato LP, sello, géneros principal y secundarios como enlaces subrayados, «FULL CREDITS»); 3 botones iguales Amazon / Music / Spotify (~45 px CSS alto); barra «SIGN IN TO RATE AND REVIEW»; «CRITIC REVIEWS» con selector «Highest Rated ⌄»; cada reseña: nota grande (80) con barra verde bajo la cifra, logo del medio, nombre, autor, frase de resumen, «Full Review · 4d» | Reseñas con nota y enlace, pero sin barra de color bajo la nota ni antigüedad relativa; botones de compra como texto |
| aoty/8476c92a | Listas «All time» | Lista de enlaces con viñeta cuadrada (Apple Music 100 best, NME 500, Paste, Pitchfork, Rolling Stone 500…) bajo encabezado «ALL TIME LISTS» | No tenemos listas históricas por medio |
| aoty/8913f68d | Ficha → pistas y listas de usuarios | «TRACK LIST»: nº, título, duración gris y nota por tema en verde a la derecha (79, 82…); «Total Length: 30 minutes»; «USER LISTS» con avatar redondo, título y autor; «VIEW ALL» | Pistas sin nota por tema ni duración total |
| aoty/9b075dd1 | Listas misceláneas | Otra lista larga de enlaces (Complex, Consequence, NPR 150 Greatest Albums Made By Women, Paste 250, Pitchfork Top 100 of the 1980s, Guardian 100 best 21st century…), «RECENTLY ADDED LISTS» + «SUBMIT LIST» | Ídem |
| aoty/9ba6ed0d | Página de artista (cabecera) | Barra de URL de Brave visible; nombre centrado; foto circular ~550 px; tarjeta «CRITIC SCORE 74 · Based on 34 reviews» y «USER SCORE 78 · Based on 1,653 ratings» con barras; botón «FOLLOW» claro + «39 Followers»; «DETAILS»: formado, disuelto, país con bandera, miembros | Resumen de artista sin notas agregadas; no seguir |
| aoty/9d3dff6e | Artista → discografía | «+ FILTER», «Hide Singles», orden «Release ⌄»; sección «All»; rejilla 3 columnas con portada, título (truncado con …), año • tipo (LP/Single/Live/Compilation) y hasta 2 notas con barra amarilla/verde y nº de votos | Discografía en lista; tenemos filtro por tipo pero no «ocultar singles» como interruptor |
| aoty/9d8b872e | Ficha → reseñas de críticos y de usuarios | Cada reseña de crítico: nota grande con barra verde, logo cuadrado, medio en negrita, extracto, «Full Review · 2d» (o «Print Only» con icono si es de papel y «1mo»); menú «···» por reseña; «POPULAR USER REVIEWS» con avatar, nombre, nota pequeña con barra, texto, corazones, comentarios y antigüedad | Reseñas sin barra de nota ni marca «solo en papel» |
| aoty/a39562fc | Menú móvil (hamburguesa abierto) | Buscador redondeado «search albums, artists, genres etc.» + botón ✕ cuadrado; menú vertical a pantalla completa: Best Albums, Discover, New Releases, Lists, Genres, News, Community, Sign In; filas ~64 px CSS con línea fina, letras espaciadas; iconos de redes al pie | Nuestra navegación es una barra inferior de 5 pestañas (siempre visible), no un menú a pantalla completa |
| aoty/a5bcb94e | Ficha (cabecera) | Logo «AOTY», «SIGN IN», hamburguesa; caja «AOTY 2026» con CRITICS/USERS/SONGS/LISTS; pestañas OVERVIEW / USER REVIEWS / LISTS / COMMENTS (20) / DIS…; artista (gris) y título (negrita) centrados; portada ~270 px CSS; tarjeta de notas (critic 74 «Based on 4 reviews», user 76 «Based on 88 ratings») | Ficha sin pestañas: una sola columna larga; sí mostramos «según N reseñas» junto a la nota agregada y el desglose positivas/mixtas/negativas |
| aoty/ab63f7c9 | Listas de fin de año | Pestañas «CRITIC LISTS / USER LISTS»; botón destacado «2026 CRITIC LIST AGGREGATE»; orden «A → Z»; «Featured Lists» en 2 columnas con logo redondo y nombre del medio (AP, BBC 6, Bleep, Complex, Consequence, Crack…) | Sin vista de listas por medio |
| aoty/b30ae5d5 | Artista → filtro abierto (panel lateral) | Botón «— FILTER» abre panel a la izquierda (~40 % ancho) con «Type / Clear» y opciones con contador (All 18, Featured [azul = activo], Compilation 3, EP 1, Live 2, LP 6, Single 6) y «Credits»; las portadas pasan a 2 columnas a la derecha y se cortan por el borde (el contenido desborda en móvil); «+ ADD A RELEASE» | Nuestros filtros por tipo no llevan contador por opción; el panel de AOTY en móvil desborda (mal ejemplo) |
| aoty/b824f822 | Artista → más y parecidos | «MORE ALBUMS · FULL DISCOGRAPHY» carrusel de portadas (con estrella en el destacado), barra de progreso gris; «YOU MAY ALSO LIKE · VIEW ALL» (artista gris + título negrita, truncados con …); «TAGS» chips (alternative rock, blues rock, jazz rock); «CONTRIBUTIONS BY» usuarios; pie con botón verde Spotify «SEPTEMBER PLAYLIST» y «GO AD-FREE» | Ficha de artista sin carrusel de «más discos», sin etiquetas; sin créditos de contribución (no aplica) |
| aoty/beeef588 | Artista → detalles | Misma página de artista más abajo: «DETAILS» con formado/disuelto/país con bandera/miembros/artistas relacionados «+2 more…»/géneros/web, todo con enlaces subrayados y etiqueta gris «/ formed»; texto ~25 px CSS; luego «+ FILTER», «Release ⌄» y «Albums» | Nuestro resumen de artista tiene menos campos (sin miembros ni relacionados) |
| aoty/bf04ed37 | Lista (rejilla de 2 columnas, móvil) | Portadas grandes a 2 columnas (~240 px CSS), artista en gris y título en negrita truncado con «…», hasta 2 notas por disco (critic/user con barra verde y nº de votos entre paréntesis) | Nuestras tarjetas muestran más datos pero con portada más pequeña |
| aoty/cba0c419 | Portada → «Popular user reviews» | Tarjeta por reseña: portada cuadrada ~125 px CSS a la izquierda, artista (gris) y título (negrita), avatar redondo, usuario, nota con barra (verde 100 / roja 35), texto largo con «… read more», corazones y comentarios; «VIEW MORE» | Reseñas de usuarios no existen en nuestra app (solo críticos) |
| aoty/cf045efe | Portada → fin de reseñas y pie | Reseñas con «read more», fecha relativa (2d, 7h); botón de contorno «MORE POPULAR REVIEWS»; caja marrón «Purchasing Cocoon from Amazon helps support Album of the Year. Or consider a donation?» con enlaces subrayados en verde; banda «Become a Subscriber» | Financiación explicada en una caja con tono distinto; nosotros solo tenemos «Acerca de» |
| aoty/d832e772 | Portada → «Browse by» y «Highly anticipated» | «BROWSE BY» 4 píldoras iguales (Decade, Year, Month, Week; ~48 px CSS alto); «HIGHLY ANTICIPATED ALBUMS · VIEW ALL» en 2 columnas: portada, artista gris, título negrita, fecha de salida («Jan 8», «TBA»), nota si hay y contadores de comentarios/listas; portada vacía con icono de disco cuando falta | Portada hueca: icono; navegación por año/mes con chips; no tenemos «muy esperados» |
| aoty/da7fe674 | Ficha → cabecera con «MORE» | Pestañas, artista/título centrados, portada, tarjeta de notas con «MORE ⌄» para ampliar (distribución de votos), caja DETAILS | Nuestra ficha muestra todo seguido sin plegar |
| aoty/e44011a4 | Portada → «Popular now» | Filas de 2 columnas con miniatura 78 px CSS, artista gris, título negrita truncado, nota con barra; «POPULAR NOW» con conmutador «ALBUMS ⟳» y «VIEW MORE»; carrusel de portadas grandes con barra de progreso; botón de contorno «VIEW MORE» centrado | Nuestro carrusel/lista no tiene barra de progreso ni conmutador álbumes/artistas |
| aoty/eb880022 | Listas → medios destacados | «2026 Featured Lists»: rejilla de 2 columnas con logo redondo ~80 px CSS + nombre del medio (AP, BBC Radio 6, Bleep, Complex, Consequence, Crack, Dazed, Decibel, Exclaim!, Glide, Gorilla vs. Bear, Harper's, Mojo, Mondo Sonoro, Paste, Pitchfork, Rolling Stone…); bloque «ADVERTISEMENT / Hide Ads» intercalado | Mostramos los medios como texto sin logo |
| aoty/f6274b71 | Listas → «Other 2026 Lists» | Igual: logo + nombre con variantes («Pitchfork (Pop)», «PopMatters (Emo)», «Consequence (Metal & Hard Rock)»); botón «2025 ›» con borde blanco para año anterior | Ídem; navegación a año anterior con botón |
| aoty/fdc0848b | Artista → discos (otra posición) | «+ FILTER», «Release ⌄»; «Albums» 3 columnas: portada, título, año; dos filas: «74 critic score (4)» y «76 user score (88)» con barras verde/amarilla; estrella en portada destacada (Cure for Pain, rincón naranja); «ADVERTISEMENT»; «EPs» | Duplica 6d3e0eb6 |

### RYM (Rate Your Music) — 54 capturas del usuario (`docs/referencias/rym/`)

| Captura | Pantalla | Qué se ve (funciones, estilo) | Lo nuestro |
|---|---|---|---|
| rym/lote1_01 | Portada (móvil) | Barra azul oscura: logo, «RYM», buscador redondeado, «sign in»; segunda fila con 4 pestañas iguales (New Music, Genres, Charts, Lists) separadas por líneas; iconos de redes; bienvenida con cifras de la base (1.978.144 artistas, 7.659.492 lanzamientos, 183 M valoraciones…); bloque destacado «Sonemic Selects» con portada; «Featured reviews [+all reviews]» | Cabecera sin cifras de la base; pestañas inferiores en vez de superiores |
| rym/lote1_02 | Portada → «Featured reviews» | Tarjeta de disco: portada a ancho completo (~950 px), pestaña «Review» arriba a la derecha, título en azul claro con (año), artista en azul negrita, «3.60 from 542 ratings», «Genres» (principales en blanco, secundarios en gris), «Descriptors» como lista de palabras separadas por comas | La nota agregada va con nº de valoraciones y géneros; no hay «descriptores» (adjetivos) |
| rym/lote1_03 | Portada → otra tarjeta destacada | Igual (Thy Catafalque, 3.70 from 767 ratings): géneros y descriptores | Ídem |
| rym/lote1_04 | Portada → «1980s Album Anniversary» | Bloque de aniversario con título en cursiva y barra lateral gris, mismo formato de tarjeta (Timely!!, 3.92 from 10,851 ratings, City Pop, Disco) | No tenemos aniversarios |
| rym/lote1_05 | «Latest reviews» (/latest) | Barra superior compacta en modo escritorio (letra ~11 px CSS: new music, genres, charts, lists); miga «Home › Latest Reviews»; «Next 15 >>»; día «December 06»; cada reseña: portada 80 px CSS, título cursiva azul, artista azul negrita, fecha, «Rated: ★★★★★», texto completo de la reseña, «Reviewed by X at 02:24 PM», «Track ratings · show» | Reseñas nuestras son extractos con enlace; RYM muestra texto íntegro de usuarios |
| rym/lote1_06 | «Latest reviews» (sigue) | Reseñas en coreano con enlace de imagen roto («Various Artists - 아악!» como texto alternativo, sin portada); estrellas medias; el texto sin truncar hace la página muy larga | Mostrar bien una portada que falla: nosotros tenemos hueco con icono (ver d832e772 de AOTY, mismo caso) |
| rym/lote1_07 | «Latest reviews» (sigue) | Más reseñas, varias de un mismo disco con portada rota; reseña corta con título en negrita; «Reviewed by X at hora» | Ídem lote1_06 |
| rym/lote1_08 | Ficha (cabecera) | Título grande «o\i», «By Peter Gabriel» (azul), id «[Album16842407]»; barra fina multicolor bajo el título; portada a ancho completo (~1070 px); fila de 6 iconos de servicios (Apple Music, Bandcamp, Spotify, Tidal, Deezer, Qobuz) en cuadrados redondeados de ~95 px; tabla Type/Released | Nuestros enlaces de escucha/compra son texto, sin iconos de servicio ni cuadrados táctiles grandes |
| rym/lote1_09 | Ficha → datos | Tabla de 2 columnas (etiqueta gris a la izquierda, valor a la derecha): Type, Released (año en azul = enlace), Recorded, RYM Rating «3.60 / 5.0 from 542 ratings», Ranked «#69 for 2026», Genres (principal negrita azul, secundarios más ligeros), Descriptors, Language; «Track listing · Show track credits»; pistas con numeración 1.1, 1.2… y duración | «Puesto del año» ya existe en la ficha (se rellena al cargar el año); idioma no se muestra (todos son en inglés por regla); pistas numeradas, sin numeración por disco |
| rym/lote1_10 | Ficha → pistas | Filas alternando dos tonos de azul, número en negrita gris, título azul (enlace) y duración gris; la duración baja a segunda línea si el título es largo; discos 1 y 2 («Bright-Side Mix» / «Dark-Side Mix») | Filas sin zebra; **sí** enlazamos cada pista (a Deezer o al servicio elegido) |
| rym/lote1_11 | Ficha → valorar y reseñas | «Previous / Next» con miniaturas (i/o ← → I Don't Remember); «Rate/Catalog»: 5 estrellas + «---», botones Catalog, Set listening, Tags, Review, Track ratings (~88 px de alto CSS); acordeones «Issues ▸», «Credits ▸»; «9 Reviews», casilla «Include all languages», paginación «Page 1 2 >>»; cabecera de reseña: avatar, usuario azul, fecha, 5 estrellas | Nuestra ficha tiene anterior/siguiente con flechas ‹ › (sin miniatura), ni casilla de idioma ni paginación de reseñas |
| rym/lote1_12 | Ficha → reseña larga | Texto íntegro del usuario (13 líneas, ~25 px CSS por línea), sin «leer más»; «Published» y «[Rating306589363]» | Nosotros truncamos y enlazamos fuente |
| rym/lote1_13 | Ficha → catálogo de valoraciones | «Catalog»: 3 pestañas segmentadas (Ratings 542 / Cataloged 406 / Track ratings 77); paginación «Page 1 2 3 .. 7 .. 11 … >>» con saltos; filas de ~66 px CSS: fecha, avatar, usuario azul, estrellas (media estrella incluida); al pie «122 Lists» (listas en las que aparece el disco) | No mostramos quién lo valora ni listas; la paginación con saltos no aplica |
| rym/lote1_14 | Artista (cabecera) | Nombre enorme (~45 px CSS), id «[Artist557]», foto a ancho completo y sangrado, «Born / Currently» en azul | Artista sin foto: sólo texto y resumen |
| rym/lote1_15 | Artista → datos y pestañas | Campos Born, Currently, Member of, Notes, Also Known As, Genres (todos enlaces azules); «Share this» (botón con icono) y «Follow · 24,411 followers»; pestañas «Discography 862 / Credits 461 / Filmography 19» con contador y subrayado de la activa; campo «filter discography» con lupa | Nuestro buscador de discos del artista no existe (sólo orden y tipo); pestañas con contador: patrón útil |
| rym/lote1_16 | Artista → discografía por tipo | Secciones «Album · Showing 11 of 16 · show all», «Live Album», «EP», «Single»; tabla con cabeceras «Title / Release Date · Ratings/Rev. · Avg.»; miniatura 116 px CSS, título azul (negrita = más valorados), año, nº valoraciones/reseñas apilados y media «3.60» azul grande; botón ▾ por fila para más acciones | Discografía sin miniatura+nota+recuento en columnas alineadas; «mostrar 11 de 16» con enlace «show all» = misma idea que nuestro «Ver todo» |
| rym/lote1_17 | Artista → Live / EP / Single | Botones anchos «Show all 36 Live Albums», «Show all 16 Albums»; etiquetas [archival], [live] tras el título; «-» cuando no hay reseñas | Etiquetas de tipo tras el título (nosotros las ponemos en chip aparte) |
| rym/lote1_18 | Artista → singles y EPs | Más filas del mismo formato; subtítulo con año • artistas colaboradores («Peter Gabriel & Kate Bu…»); «Show all 109 Singles» | Ídem |
| rym/lote1_19 | Artista → videos y «Appears on» | Secciones «Music video (3 de 37)» y «Appears On (11 de 90)»; en «Appears on» cada fila añade año • tipo • artista principal; notas medias en azul (gris cuando hay una sola valoración) | Ídem lote1_16; sin colaboraciones |
| rym/lote1_20 | Artista → recopilatorios | «Compilation», «V/A Compilation (2 de 170)», «Bootleg / Unauthorized (2 de 127)»; portada que no carga muestra el texto alternativo («Enable image in display settings») | Tipos que no entran en nuestro alcance (solo discos nuevos en inglés) |
| rym/lote2_01 | Artista → discografía (repetida) | Idéntica a lote1_16 (misma posición de scroll) | — |
| rym/lote2_02 | Artista → Live/EP (repetida) | Idéntica a lote1_17 | — |
| rym/lote2_03 | Artista → EP/Single (repetida) | Idéntica a lote1_18 | — |
| rym/lote2_04 | Artista → videos/«Appears on» (repetida) | Idéntica a lote1_19 | — |
| rym/lote2_05 | Artista → recopilatorios (repetida) | Idéntica a lote1_20 | — |
| rym/lote2_06 | «All Genres» (/genres/) | Título enorme + botón azul de compartir; cada género es una tarjeta redondeada (radio ~20 px CSS, fondo azul oscuro) con portada apilada (3 cartas) a la izquierda, nombre del género en azul grande, descripción de 3–5 líneas y botón ancho «Show 6 subgenres» (Ambient, Blues 20…) | Nuestra pantalla Géneros agrupa por familia con chips; no tiene descripción corta por género ni «cuántos subgéneros» (nuestra taxonomía es cerrada y plana) |
| rym/lote2_07 | Géneros (sigue) | Classical Music («Show 219 subgenres»), Country (29), Dance; todas con descripción de una frase; botón de ~55 px CSS de alto | Idea útil: frase breve que explique cada familia |
| rym/lote2_08 | Géneros (sigue) | Dance 345, Easy Listening 7, Electronic 422 | Ídem |
| rym/lote2_09 | Géneros (sigue) | Experimental 37, Folk 472; la barra de scroll lateral muestra página muy larga (~5 pantallas para 8 géneros) | Nuestra pantalla Géneros ya tiene saltos por familia (N9.10) |
| rym/lote2_10 | Géneros (sigue) | Hip Hop 107, Industrial/Noise | Ídem |
| rym/lote2_11 | Géneros (sigue) | Jazz (52 subgéneros) y Metal (75) con su descripción; misma tarjeta; barra de URL de Brave visible | Ídem lote2_06 |
| rym/lote2_12 | Géneros (sigue) | Pop (168), Psychedelia (27), Punk/Post-Punk/Hardcore (84); título largo en dos líneas | Ídem |
| rym/lote2_13 | Géneros (sigue) | R&B/Soul/Funk (44), Reggae/Ska/Dancehall (30), Regional Music; descripciones de hasta 8 líneas (~60 px CSS por línea) | Texto largo en columna estrecha (portada ocupa 1/3): ilegible en móvil pequeño |
| rym/lote2_14 | Géneros → «Uncategorized» | Subgéneros sueltos sin familia (Ambient Pop, ASMR, Audio Documentary) en tarjetas sin portada, texto algo más pequeño; botón «Show 1 subgenre» | No aplica: nuestra taxonomía es cerrada |
| rym/lote2_15 | Géneros (sigue) | Rock (278), Scenes & Movements (320, sin descripción), Singer-Songwriter (19) | Ídem |
| rym/lote2_16 | Géneros → «Uncategorized» (sigue) | Beatboxing, Bugle Call, Children's Music; tarjetas de altura variable con mucho hueco bajo el texto | Ídem |
| rym/lote2_17 | Géneros → «Uncategorized» | Comedy (12), Concert Band, Dark Cabaret, Darkwave (3): tarjetas sin portada, botón solo si hay subgéneros | Ídem lote2_14 |
| rym/lote2_18 | Géneros (con panel flotante del sistema) | Field Recording (8), Gospel (9), Hanmai; sobre la pantalla aparece una barra flotante de Android (grabación/notificaciones) que tapa el borde derecho: no es de RYM | Sin información de la web (captura estropeada por la barra del sistema) |
| rym/lote2_19 | Géneros (sigue) | Hauntology, Hymn (6), Jingles | Ídem lote2_14 |
| rym/lote2_20 | Géneros (sigue) | Krautrock (1), Mantra (2), March (4) | Ídem |
| rym/lote3_01 | Géneros (repetida) | Idéntica a lote2_15 (Rock, Scenes & Movements, Singer-Songwriter) | — |
| rym/lote3_02 | Géneros (repetida) | Idéntica a lote2_14 (Spoken Word, Uncategorized) | — |
| rym/lote3_03 | Géneros → Uncategorized (repetida) | Idéntica a lote2_16 | — |
| rym/lote3_04 | Géneros → Uncategorized (repetida) | Idéntica a lote2_17 | — |
| rym/lote3_05 | Géneros (repetida, con barra flotante) | Idéntica a lote2_18 | — |
| rym/lote3_06 | Géneros (repetida) | Idéntica a lote2_20 | — |
| rym/lote3_07 | Géneros → Uncategorized | Marching Band (7), Mashup, Mechanical Music, Novelty, Parlour Music: tarjetas de ~210–230 px CSS de alto con mucho hueco | Ídem |
| rym/lote3_08 | Géneros (repetida) | Idéntica a lote2_19 | — |
| rym/lote3_09 | Charts (/charts/) | Pestañas de nivel 1 (New Music, Genres, Charts, Lists) y de nivel 2 con subrayado (Current chart / Add filters / Saved charts / Soundtracks…, desborda a la derecha); selector de tipo en píldoras (Albums activo en azul, Songs, Films, Games) + botón compartir; «Top albums of 2026»; píldoras de periodo (All time, 2026, 2025, 2024…, desborda); iconos de 4 vistas de lista (filas, mixta, miniaturas, rejilla); conmutador «Weekly: 1 Dec / Daily: 4 Dec»; ⚙ ajustes y paginación «⏮ 1 2 … 26 Next ⏭» con la activa en círculo azul; tarjeta #1: portada ~630 px CSS, título, artista azul, fecha, rango «1» a la derecha | Nuestro conmutador lista/tabla/tarjetas es similar; no hay vista diaria/semanal ni rangos; desbordes horizontales con cortes bruscos (ver N9.3 de pestañas) |
| rym/lote3_10 | Charts → tarjetas | Cada tarjeta: portada, título, artista, fecha completa, géneros (principales en negrita), fila de 7 iconos de servicio (Apple, Bandcamp, Spotify, SoundCloud, Tidal, Deezer, Qobuz; ~70 px CSS cada uno), y barra inferior con ★ «3.80 / 21k» y nº de reseñas «273» | Nuestras tarjetas muestran nota y reseñas; los iconos de servicio permiten escuchar con un toque (hoy solo enlaces de texto) |
| rym/lote3_11 | Charts → tarjetas (sigue) | Neurosis #4 (3.78/12k, 128 reseñas); géneros «Atmospheric Sludge Metal» (azul negrita) y «Post-Rock, Doom Metal» (azul normal); icono de YouTube añadido | Ídem |
| rym/lote3_12 | Listas (/lists/) | Título centrado «Lists»; pestañas «Featured / Popular / By category / Recently updated / Search Lists» en dos filas con subrayado en la activa; portada de lista con avatar superpuesto; título azul de ~45 px CSS, autor, «85 items», fecha, descripción larga | No tenemos listas de usuarios |
| rym/lote3_13 | Listas (sigue) | Descripción recortada con degradado y botón ancho «Expand description»; imagen de lista rota (texto alternativo «List image» y «profile image for itskeit» solapando la fecha): fallo visible | Ejemplo a evitar: imagen rota solapa el texto |
| rym/lote3_14 | Listas populares (/lists/popular/) | Misma estructura; cabecera con conexión «H+» (red lenta); «Recommended Classical Music Recordings» 3360 items | — |

---

### Webs online (capturas propias de `docs/estado-del-arte/`, 12-dic-2026) — revisión una a una

> Estas capturas se hicieron el 28-nov para estudiar fuentes de reseñas, no usabilidad. Aquí se miran para UX. **Pendiente en todas:** medir estilos reales (tipografía, colores, tamaños) volviendo a abrir la web.

| Captura | Pantalla | Qué se ve (funciones/estilo) | Lo nuestro |
|---|---|---|---|
| metacritic/01 y 02 escritorio | Listado «Best Games of All Time» | **Captura inválida para música**: la URL de álbumes redirigió a la página de *videojuegos* (14.476 resultados). Sirve solo como patrón de listado: filtros a la izquierda (año único/rango, plataformas con casillas y «Show More», géneros), pestañas Games/Movies/TV/Music, orden y «50 por página» en desplegables; tarjetas con carátula, título numerado, fecha·clasificación, resumen de 2 líneas cortado con «…», cuadrado verde con nota «Metascore». Anuncios grandes arriba y en medio del listado. | Nuestros filtros están en una hoja/píldoras, no en columna lateral; en móvil es lo correcto. Idea: resumen de 2 líneas en tarjeta (ya hecho el título a 2 líneas, N9.2). |
| metacritic/04 móvil | Ficha de álbum (U2, Carnaval de Luz) | Cabecera con carátula grande a ancho completo, franja verde con año·sello, título 28 px+ y «By U2», fecha. **Metascore**: cuadrado verde con 76, etiqueta «Generally Favorable», «Based on 17 Critic Reviews» (enlace subrayado), **barra tricolor** (verde/amarillo/rojo) con proporción de positivas/mixtas/negativas; «User Score» = «tbd, available after 4 ratings» (estado vacío explicado). Resumen, géneros como etiquetas, artista y sello. «Critic Reviews»: contadores 76 % Positive (13) / 18 % Mixed (3) / 6 % Negative (1); pestañas All/Positive/Mixed; cada reseña = fecha, nota en cuadrado de color, medio, extracto y «FULL REVIEW ↗». Aviso amarillo «Metacritic Music is under construction» (descartable con ✕). | Nuestra ficha ya muestra media y nº de reseñas; **nos falta** el desglose positivas/mixtas/negativas con barra y el texto de la banda («Generally Favorable»). Candidata nueva: N9.x «desglose de reseñas». Estado vacío explicado («tbd, tras 4 notas»): buen patrón. |
| anydecentmusic/01 escritorio | Portada y gráfico «The Chart: top rated new albums» | Cabecera con lema («We review the reviews. You get the final word.»), explicación de cómo funciona en 4 líneas, selectores «Source list» y «Specialist genres», buscador, alta por correo. Gráfico: fila destacada en color sólido con nota grande (8.7) y resto en gris con nota 8.4, 8.2…; carátula, artista (serif rojo), título en negrita, descripción 2–3 líneas y «Added: fecha». Fila amarilla con «NEW». Columnas laterales: «Highest recent ratings» (nota + artista + medio), «Albums to watch» con cita de crítica, «Latest reviews». Mucha publicidad/donaciones; denso, 3 columnas. | La **explicación de cómo se calcula la nota** va arriba, visible: nosotros la tenemos en la leyenda. Patrón útil: descripción de una línea («Debut album from the Vancouver noise rock band…») = nuestro resumen del artista. Densidad excesiva: no copiar. |
| anydecentmusic/02 escritorio | Ficha de álbum con lista de reseñas | Carátula, artista, título, descripción, **cuadro negro 7.0 «ADM RATING»**, sello, fecha UK/US; «Listen to it at Spotify», enlaces relacionados (iconos), «Share». Lista de reseñas ordenada por «most recent»: **nota | medio** en serif rojo, extracto, «Read Review»; «Print edition only» cuando no hay web. A la derecha: Amazon/iTunes y «Watch it» (vídeo: «Couldn't load plugin» — **fallo visible**), «All-time top 10». | Lista de reseñas con nota y medio por fila = lo que enseñamos; «Print edition only» es un detalle honesto que podríamos usar donde no hay enlace. Evitar el bloque roto de vídeo: nosotros no incrustamos. |
| pitchfork/02 escritorio | Reseña de álbum | Barra negra con menú (News, Reviews, Best New Music, Features, Lists, Columns, Video), logo centrado, «Subscribe» rojo. Título muy grande en cursiva serif, artista, año; **nota 7.8 en círculo grueso** a la izquierda; «Reader score: No score yet, be the first to add» (otro estado vacío). Etiquetas sello/fecha, autor y fecha de reseña, texto serif en columna estrecha (~540 px, línea larga cómoda), botón guardar (marcador) fijo a la izquierda, banner de oferta sticky sobre el contenido. | La columna de lectura estrecha es la referencia de ancho de línea. Botón guardar flotante = nuestro «Guardar» en ficha. No copiar banner sticky. |
| nmt/02 escritorio | «New Releases» | Menú Discover/Picks/Featured, buscador grande, «Sign in/Sign up». Título serif; filtro de texto; **«9954 releases»** (contador); chips de género (All Genres activo en negro, Rock, Electronic…) con 2 filas; desplegables **Newest / 90 days / Anywhere / Albums & EPs / More**. Parrilla 5 columnas de carátulas cuadradas; debajo título, artista (subrayado, enlace), **fecha · género** y **puntos de popularidad** (●●●●○). | Es lo más parecido a nuestra portada. Nuestras píldoras ya cubren géneros; **la «popularidad» en puntos** y el **contador de resultados** son patrones a valorar. Títulos cortados con «…» en una línea (nosotros: 2 líneas). |
| nmt/04 escritorio | Ficha de disco (Vault 6) | Migas «6LACK / Vault 6». Carátula grande 400 px con sombra; tres botones **Listen Later / Listened / Pick** con icono. Tipo·fecha·sello en mayúsculas pequeñas, título muy grande serif, «by 6LACK» + botón «Follow». Tabla de datos con filas separadas por línea: **Genre** (chips), **Style**, **Popularity**, **Listen on** (Qobuz, TIDAL, Apple Music en gris = no disponible, «More ⌄»), **Buy on**. «Tracks» con nº, título, duración y etiqueta «POPULAR» en la canción; «5 tracks, 14 min 22 sec»; enlace «MusicBrainz ↗». «More by 6LACK ›» como carrusel de 6 carátulas con título, tipo·año. | Muy relevante para nuestra ficha: **tabla etiqueta→valor** limpia, servicios como botones con el no disponible **atenuado** (nosotros: texto con nota), migas, lista de temas con duración, y «Más de este artista». Nosotros ya enlazamos servicios; el atenuado de «sin enlace directo» es mejor que ocultar. |
| musicboard/01 escritorio | Portada (modo oscuro) | Fondo casi negro, titular 3 líneas grande, CTA azul «Join Musicboard for free!», carátulas flotantes inclinadas de adorno. «Popular This Week»: carrusel de 7 carátulas con título cortado «…» y artista. «Musicboard lets you…»: 6 tarjetas con icono en círculo + una frase. «Trending Reviews»: tarjeta con avatar, nombre, tipo (Artist/Album), título, texto cortado con **«Read more…»** botón ancho, autor con insignia PRO ✓, corazones y comentarios con contadores. «Trending Lists»: mosaico de 6 carátulas + título + descripción + ♥ 29 · 💬 8. **Banner de cookies que tapa el carrusel** (Decline/Accept del mismo peso visual). | Comparación de **modo oscuro**: fondo #0d1117-like, tarjetas ligeramente más claras, texto secundario gris: el nuestro debe medirse igual (pendiente N9.15). «Read more…» como botón de ancho completo = patrón para nuestros resúmenes largos. Nosotros no tenemos banner de cookies (no usamos). |
| bandcamp_daily/01 escritorio | «Best of 2025» (lista de listas) | Cabecera: logo, «Bandcamp Daily», menú lists·features·album of the day·view all. Título centrado grande, subtítulo, «1 to 18 of 18». **Diálogo de privacidad modal** sobre la página con «Accept all» (negro) y «Accept necessary only» (borde): ambos mismo tamaño (patrón correcto). Parrilla de 3 columnas de tarjetas con ilustración pixelada por género, etiqueta «BEST OF 2025 · fecha» pequeña en gris y título negro 18 px. Pie oscuro con radio y 3 miniaturas. | Equivale a nuestras «listas de fin de año»: nosotros usamos monograma de color por medio; ellos una ilustración por género. Etiqueta pequeña de tipo·fecha sobre el título = jerarquía simple que ya usamos. |
| listenbrainz/01 escritorio | «Fresh Releases» | Barra lateral izquierda fija (Feed, Dashboard, Explore, buscar), migas «Explore > Fresh Releases». Pastillas All / For You; **Sort by** + **Direction** + botón RSS. Aviso azul doble («estadísticas inestables», «oleada de importaciones de Last.FM») con ✕. **Panel derecho oscuro «Filter»**: Range (Semana), interruptores Past/Future, **Types** con 10 interruptores (Album, Compilation, Single, EP, Live, Soundtrack, DJ-mix, Demo, Mixtape/Street, Remix, Audio drama). Parrilla de tarjetas con carátula cuadrada (marcador de reloj de arena mientras carga), etiqueta de tipo + fecha **en una banda azul oscura sobre la carátula**, título en azul negrita, artista. Separadores por día («Dec 4») y **línea de tiempo** horizontal con marcas por día. Reproductor fijo inferior; el reproductor ampliado aparece capturado a media pantalla (ruido de la captura). | Muy relevante: filtro por **tipo de publicación** con interruptores (nosotros: píldoras) y **agrupación por día con línea de tiempo** (nuestro calendario). Los marcadores de carga (reloj de arena) los tenemos como esqueletos. Los avisos de estado con ✕ son útiles; el nuestro «datos de hace X» es equivalente. |
| nmt/05 escritorio | Ficha de artista (6LACK) | Avatar circular grande 190 px con sombra, nombre en serif 56 px, bandera + «Person from Baltimore», botón «Follow» morado. «Discography» con contador **«14 releases»**, línea fina bajo el título; chips **All / Albums / EPs** y dos interruptores Live / Compilations; parrilla 5 columnas con carátula, título (cortado «…»), «Tipo · año»; insignia «REMIX» sobre la carátula. | Nuestra ficha de artista debería poder **filtrar la discografía por tipo** (álbum/EP/…) y mostrar el contador; ahora ordena por fecha/nota/destacados. Insignia sobre la carátula = patrón para «Remix/Live/Reedición». |
| nmt/01 escritorio | Portada | «This week ›» con un disco destacado grande (carátula 220 px con sombra, etiqueta POPULAR, título serif 34 px, artista subrayado, «EP · Hip Hop · Latin», botones **Listen on Qobuz** (morado, primario) y **+ Listen Later** (contorno)) y 4 más pequeños al lado; «Week of November 27» + botón «More». Bloque oscuro redondeado «Featured ›» («Hand-picked new music. No algorithms.») con nota del editor y 4 carátulas. «Popular ›» y «Recent ›»: filas de 6 carátulas con título, artista, fecha·género. Pie mínimo (About, Privacy, ©). Cada título de sección es un enlace con «›». | Buen patrón de **portada con jerarquía**: 1 destacado + resto, un botón primario de escucha en el destacado. Nuestro «destacados» y «lo más esperado» cumplen el papel. El «›» indica que el título lleva a la lista completa: ya lo hacemos con «ver todo». |
| nmt/03 escritorio | «Featured Releases» | Lema «Hand-picked new music. No algorithms. No ads.»; destacado con carátula 290 px, etiqueta FEATURED, título, artista, fecha larga, **chips de género** (Rock, Alternative Rock, Garage Rock…) y texto del editor en gris. Parrilla de 5 columnas por mes (carátula, título cortado «…», artista, «Oct 2026 · Folk, World & Country»). | La **nota del editor** de una línea sobre el disco destacado es lo que hace único el bloque; nosotros usamos el resumen automático. Chips de subgénero en ficha = nuestro género/subgénero. |
| pitchfork/01 escritorio | Listado «Albums» | Cabecera negra, título «Albums» centrado enorme; **píldoras de sección** (Albums activo en negro, Best New Albums, Best New Reissues, 8.0+ Reviews, Sunday Reviews, Tracks). Banda de suscripción. Parrilla de 3 columnas (de 5 posibles): carátula cuadrada 230 px, **género en mayúsculas pequeñas**, título en cursiva serif bold 22 px (hasta 4 líneas, sin cortar), artista, autor + fecha, separador fino. Etiqueta roja «BEST NEW ALBUM». Columna derecha vacía de anuncio. | Los títulos **no se cortan**: la tarjeta crece (nosotros: máx. 2 líneas, N9.2). Filtros-píldora con la activa en negro = nuestro patrón. Género sobre el título como etiqueta mínima. |

#### Capturas móviles de las webs online (12-dic)

| Captura | Pantalla | Qué se ve (funciones/estilo) | Lo nuestro |
|---|---|---|---|
| nmt/04 móvil (422 px) | Ficha de disco | Cabecera compacta: ☰, logo, lupa, «Sign up». Migas. **Carátula a ancho completo** (390 px), debajo **3 botones en fila de igual ancho** (Listen Later / Listened / Pick, ~125×70 px con icono arriba y texto debajo, muy fáciles de tocar). Título 36 px serif, «by artista» + Follow. Tabla etiqueta→valor en una columna: Genre/Style en chips, Popularity en puntos, **Listen on** con botones y «More ⌄» que ajusta en 2 líneas; el servicio sin disco queda **atenuado con borde punteado**. Lista de temas con duración a la derecha; el título largo salta a 2 líneas (no se corta), «POPULAR» en el tema. «More by …» en **2 columnas** con título cortado a 1 línea. Pie en una fila. | Misma estructura que debemos tener en móvil. Diferencia clave: ellos ponen **las acciones (guardar/escuchado) justo bajo la carátula**; nosotros las tenemos tras el resumen. Anotado para N9.17 (orden de la ficha). |
| pitchfork/02 móvil (335 px) | Reseña | Menú ☰ + logo + «Subscribe» rojo + lupa. Título centrado en cursiva serif 28 px a 4 líneas, artista, año, carátula pequeña a la izquierda con la **nota 7.8 en círculo** a la derecha, «Reader score: no score yet» con círculo vacío. Etiquetas sello/fecha centradas, botón «SAVE THIS STORY» en píldora, bloque negro «Trending now» y un vídeo entre la cabecera y el texto (empuja el texto abajo ~1200 px). Texto serif 17 px, línea de ~35 caracteres. Banner sticky de oferta sobre la carátula (tapa contenido). | Muestra lo que **no** hacer: publicidad/vídeo antes del contenido y banner que tapa la carátula. La nota en círculo junto a la carátula es un buen patrón de cabecera de ficha. |
| musicboard/01 móvil (335 px) | Portada | Cabecera con avatar, lupa, ☰, «Log In» y «Sign Up» azul. Titular 4 líneas centrado, descripción, botones de tiendas (App Store/Google Play) **tapados a medias por el banner de cookies** fijo (Decline/Accept iguales). «Popular This Week» en parrilla de 3 columnas (se ven 6). Seis tarjetas «Musicboard lets you…» **apiladas en una columna** (muy largas: 180 px cada una con icono y una frase). «Trending Reviews»: avatar, nombre, título, texto cortado con «Read more…» ancho completo; reseña con ★ en amarillo; ♥ y 💬 con contadores. | Banner de cookies que tapa contenido útil: nosotros no tenemos. Tarjetas verticales largas para frases cortas = desperdicio de pantalla; evitar. |
| nmt/02 móvil (335 px) | «New Releases» | Parrilla de **2 columnas** de carátulas (~150 px) con título a 1 línea (cortado «…»), artista subrayado, fecha·género y puntos de popularidad; chips de género en **una fila con scroll horizontal** (el último, «Pop», queda cortado = pista de que hay más); desplegables Newest/90 days/Anywhere/Albums & EPs/More en 2 filas; contador «9954 releases». | Mismo patrón que nuestras píldoras con desplazamiento (N9.3 añadió difuminado en los bordes; ellos solo cortan el último chip, que también funciona como pista). 2 columnas en móvil = lo que ya usamos. |
| listenbrainz/01 móvil (335 px) | «Fresh Releases» | Cabecera con ☰ en recuadro y logo; migas; All/For You; Sort by/Direction en 2 desplegables nativos + RSS. **Dos avisos azules enormes** (≈120 px cada uno) con ✕ ocupan casi una pantalla antes de ver un disco. Lista en **1 columna con carátula de 140 px a la izquierda y 60 % de la pantalla vacío a la derecha** (mal uso del ancho). Reproductor a pantalla completa abierto sobre la lista (ruido de la captura). Botón de ajustes flotante (⚙) fijo abajo a la derecha. Línea de tiempo con etiquetas **solapadas** («30 Today» ilegible). | Ejemplos de lo que evitar: avisos que desplazan el contenido, columna con medio ancho vacío y etiquetas de la línea de tiempo solapadas. Nuestro calendario móvil debe medirse contra esto (N9.15). |
| anydecentmusic/02 móvil (335 px) | Ficha de álbum | **No es responsive**: es la página de escritorio reducida; la columna central de reseñas queda cortada por la derecha (texto desbordado, «Read R…») y se necesita scroll horizontal. Fuente serif pequeña (~12 px), tipografía de cabecera enorme que ocupa 200 px. Barra lateral «Highest recent ratings» se apila antes que el contenido. | Contra-ejemplo claro: **desborde horizontal en móvil**. Nuestra prueba «desborde 0» existe justo para esto. Sin lección positiva de diseño móvil. |
| bandcamp_daily/01 móvil (335 px) | «Best of 2025» | Cabecera mínima (logo «bc», Sign up, Log in). **Diálogo de cookies modal** casi a ancho completo con «Accept all» (negro) y «Accept necessary only» (borde): botones de ~40 px de alto, iguales. Lista en **1 columna**: ilustración a ancho completo (~300×180), etiqueta «BEST OF 2025 · fecha» 11 px gris, título 18 px negrita que salta a 2 líneas sin cortar. Separación vertical ~35 px entre tarjetas. | Una columna con imagen grande funciona para pocas tarjetas (18); para cientos de discos NO sirve (por eso nuestras 2 columnas). Títulos a 2 líneas sin cortar = coherente con N9.2. |
| nmt/05 móvil (424 px) | Ficha de artista | Avatar redondo 170 px, nombre 40 px serif, bandera + «Person from Baltimore», botón «Follow». «Discography» + contador «14 releases» a la derecha; chips All/Albums/EPs y 2 interruptores (Live, Compilations) en una fila. Parrilla de **2 columnas**; título 1 línea cortada «…», «Tipo · año»; insignia REMIX sobre carátula. | Confirma que el filtro de tipo de la discografía cabe en móvil en 2 filas. |
| metacritic/02 móvil (335 px) | Listado (otra vez de videojuegos) | Cabecera negra con ☰, logo, lupa y «Register» amarillo. Título, pestañas Games/Movies/TV Shows/Music (la activa subrayada, scroll). **Los filtros quedan tras un botón «Filters»** y el orden en un desplegable; «50 per page». Tarjetas de **1 columna**: carátula pequeña 65 px a la izquierda, título numerado negrita, fecha·clasificación 12 px, resumen cortado a 2 líneas con «…», cuadrado verde con la nota + «Metascore». **Anuncios de ~250 px de alto** intercalados cada 4 tarjetas (grandes huecos grises). | Nuestro botón «Filtros» + hoja es lo mismo. Densidad: ellos 4 tarjetas por pantalla; nosotros 2 columnas de carátula = más discos por pantalla. Nota en cuadrado de color + etiqueta = nuestra nota con color. |
| nmt/01 móvil (335 px) | Portada | «This week ›» con el destacado a **ancho 220 px**, POPULAR, título 34 px, artista, «EP · Hip Hop · Latin» y botones «Listen on Qobuz» (morado) + «+ Listen Later» en la misma fila; debajo 4 discos en **lista** (carátula 90 px + etiqueta, título, artista, género). Bloque oscuro «Featured ›» con nota del editor y mini-parrilla 2×2. «Popular ›» y «Recent ›» en 2 columnas. | Cambio de patrón por tamaño: 1 destacado + lista compacta, luego parrillas. Es una jerarquía clara que nosotros no tenemos en móvil (portada = lista única por fecha). Idea para N9.17. |
| nmt/03 móvil (335 px) | «Featured Releases» | Destacado con carátula a ancho completo, chips de género (2 filas), nota del editor; parrilla de 2 columnas con «Oct 2026 · Folk, World & Cou…» cortado en 1 línea. | Género cortado «…» en la línea de metadatos: pérdida de información; el nuestro se parte en 2 líneas. |
| pitchfork/01 móvil (335 px) | Listado «Albums» | Píldoras de sección con scroll horizontal (la 3.ª cortada «BEST NE…»); banda de suscripción de ~90 px; parrilla de **2 columnas** (en escritorio 3): carátula, género en mayúsculas 11 px (puede ocupar 2 líneas: «ELECTRONIC / EXPERIMENTAL»), título cursiva bold que **no se corta** (hasta 5 líneas), artista, autor, fecha. Alturas desiguales entre las dos columnas (huecos blancos). | Confirma: las tarjetas altas desiguales dejan huecos; nuestra alineación a 2 líneas máx. evita esos huecos. |
| anydecentmusic/01 móvil (335 px) | Portada y gráfico | Igual que la ADM de ficha: página de escritorio **sin adaptar**; el gráfico queda cortado a la derecha (títulos y notas ilegibles), cabeceras enormes. Colores de fila (rojo = mejor, amarillo = «NEW», gris = resto) se entienden aun cortados. | Contra-ejemplo (desborde). Sí aprovechable: color de fila para «nuevo» y para «mejor». |

> Estado de las capturas móviles: abiertas 14 de 15. **No abierta:** `metacritic/01-movil.jpg` (por tamaño de fichero es casi idéntica a la 02, también de videojuegos; no lo doy por revisado).

#### Estilos medidos en las webs online (12-dic-2026, una carga por página y tamaño, robots.txt respetado)

Medido con el navegador (valores calculados, escritorio 1280 px y móvil 412 px). Son los **primeros elementos que cumplen el selector**, no una auditoría completa: sirven como orden de magnitud.

| Web | Página | Tipografía cuerpo | Título h1 (esc → móvil) | Fondo / texto | Controles más pequeños (alto) | Desborde horizontal |
|---|---|---|---|---|---|---|
| New Music Tracker | Ficha (Vault 6) | DM Sans 16 px | Fraunces 60 → 36 px, peso 400 | fondo crema oklch(.955 .009 80), texto casi negro oklch(.145 .015 285) | 36 px (botones icono móvil 36×36) | 0 |
| New Music Tracker | Listado «recent» | DM Sans 16 px | Fraunces 30 px | igual | 30 px (chips) | 0 |
| Pitchfork | Listado y reseña | PT Serif 17 px (cuerpo) | FeatureFlatDisplay 48 → 28–32 px, peso 700 | fondo transparente sobre blanco, texto negro puro | 16–24 px (enlaces de texto) | 0 |
| Bandcamp Daily | Best of 2025 | Helvetica Neue 16 px | Agipo 32 → 30 px, peso 700 | blanco / negro puro | 28 px | 0 |
| Metacritic | Ficha de álbum | **no medible** | — | — | — | — |
| Musicboard | Portada | **no medible** | — | — | — | — |
| AnyDecentMusic | — | **no medible**: la conexión se cortó (no es de la web: el túnel del servidor cerró) | — | — | — | — |
| ListenBrainz | — | no medido: la dirección responde con redirección y no se siguió | — | — | — | — |

**Bloqueos (regla del usuario: parar y avisar, no saltar):** Metacritic y Musicboard devuelven una **pantalla de seguridad** («This website uses a security service…») en lugar de la página. No se ha intentado evitarla. Sus estilos solo se conocen por las capturas del 28-nov.

Lectura para nuestra web (a validar en N9.15 con nuestras propias medidas):
- Las tres webs medidas usan **cuerpo de 16–17 px**, títulos serif o display de **28–36 px en móvil** y **48–60 px en escritorio**; nuestro texto base se medirá contra esto.
- Controles táctiles: NMT mide **36 px** como mínimo en móvil (por encima de los 24 px de WCAG 2.5.8 pero por debajo de los 44 px de Apple); Pitchfork tiene enlaces de **16 px** de alto (por debajo de 24 px, con la excepción de WCAG de enlaces en línea de texto). Referencia: nosotros fijamos mínimo 34 px en N9.7.
- Ninguna de las tres desborda en horizontal; ADM sí lo hace en móvil (visto en captura).

---

<!-- fundido desde docs/analisis-ux-guias.md el 13-dic-2026 -->
## Guías de usabilidad y accesibilidad — lo leído de verdad (N9.16, 12-dic-2026)

Cada guía lleva su estado: **completa** (texto entero devuelto), **parcial** (parte resumida por la herramienta, no literal) o **no obtenida**. Las reglas están escritas con mis palabras. Lo que no se pudo leer **no se cita como regla** (ver «No leído»).

| Id | Guía | Estado | Reglas concretas |
|---|---|---|---|
| G3 | [W3C WCAG 2.2 — 2.5.8 Tamaño del objetivo (mínimo), AA](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) | **completa** | Un objetivo de puntero debe contener un cuadrado de **24×24 px CSS**. Cinco excepciones: **espaciado** (si mide menos, un círculo de 24 px centrado en él no puede tocar otro objetivo ni el círculo de otro pequeño: 20×20 con 4 px de hueco pasa; 20×20 pegados no), **equivalente** (otro control de la misma página cumple), **en línea** (enlaces dentro de una frase o limitados por el interlineado), **control del navegador** (no modificado) y **esencial**. Lo oculto tras un diálogo/desplegable no se mide mientras está tapado. Recomienda 44×44 (criterio 2.5.5, AAA) para lo importante. |
| G4 | [W3C WCAG 2.2 — 2.4.11 Foco no oculto (mínimo), AA](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) | **completa** | Al recibir foco de teclado, un componente no puede quedar **entero** tapado por contenido del autor (cabeceras o pies fijos, banners). Taparlo en parte se admite en AA. Un diálogo modal que toma el foco cumple. Técnica: `scroll-padding` (C43). Fallo típico F110: cabecera/pie fijo que tapa el elemento enfocado. |
| G9 | [W3C WCAG 2.2 — 1.4.3 Contraste (mínimo), AA](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) | **completa** | Texto normal **4,5:1**; texto grande (≥ 18 pt ≈ 24 px, o ≥ 14 pt negrita ≈ 18,5 px) **3:1**. No se redondea (4,499 no cumple). Exentos: texto incidental, logotipos y componentes inactivos. El texto de marcador (placeholder) sí cuenta. |
| G10 | [W3C WCAG 2.2 — 1.4.11 Contraste no textual, AA](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) | **parcial** (se leyeron 39.925 de 61.515 caracteres; el resto, solo un resumen de la herramienta) | **3:1** frente al color adyacente para lo necesario para identificar un componente y sus estados y para gráficos imprescindibles; el indicador de foco también. Exentos: inactivos, estilo de foco por defecto del navegador, logotipos, presentación esencial. |
| G8a | [W3C APG — Diálogo modal](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) | **completa** | Al abrir: el foco pasa a un elemento dentro. **Tab/Shift+Tab circulan dentro** sin salir. **Escape cierra**. Al cerrar, el foco **vuelve al elemento que lo abrió** (salvo que ya no exista). Roles: `role="dialog"`, `aria-modal="true"`, nombre con `aria-labelledby` (título visible) o `aria-label`; recomienda un botón visible para cerrar. |
| G8b | [W3C APG — Pestañas](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/) | **completa** | `role="tablist"` / `tab` / `tabpanel`; la activa `aria-selected="true"`; cada pestaña `aria-controls` su panel y el panel `aria-labelledby` su pestaña. Teclado: **flechas izquierda/derecha** mueven entre pestañas con vuelta al principio/final; Inicio/Fin opcionales; Tab sale de la lista hacia el panel; activar con Espacio/Intro si no se activa al enfocar (recomienda activar al enfocar si el panel carga sin retraso). |
| G1 | [NN/g — *User Intent Affects Filter Design* (2016)](https://www.nngroup.com/articles/applying-filters/) | **completa** | Filtrado **interactivo** (aplicar al instante) para quien explora; **por lotes** (botón «Aplicar») para quien ya sabe qué criterios quiere o si el sitio es lento. «Ante la duda, por lotes», sobre todo en **móvil** (cuatro cargas por cuatro filtros elevan demasiado el coste). Si es interactivo: actualizar tras 1–2 s sin actividad; resultados < 1 s; **atenuar** la zona de resultados con indicador de progreso (evita parpadeo); **no volver arriba** mientras la persona sigue en los filtros. |
| G5 | [NN/g — *Designing Empty States in Complex Applications* (2021)](https://www.nngroup.com/articles/empty-state-interface-design/) | **completa** | Nunca dejar un vacío sin explicar (genera duda: ¿cargando?, ¿error?, ¿filtros mal?). Mensaje de **estado del sistema** cuando acaba de procesar («no hay registros para el rango elegido»); **no** mostrar «sin registros» mientras aún carga. Usar el vacío como **ayuda contextual** y como **camino directo** a la tarea (botón o enlace al paso, no solo texto). |
| G7a | [NN/g — *Basic Patterns for Mobile Navigation* (2015)](https://www.nngroup.com/articles/mobile-navigation-patterns/) | **completa** | La barra de pestañas fija sirve para **pocas opciones (hasta ~5)** si se quiere un tamaño táctil cómodo; con iconos **con etiqueta**. El menú «hamburguesa» es lo menos descubrible: solo para sitios de mucho contenido, y debe haber otras vías. Evitar menús que solo se muestran con un gesto desde el borde. |
| G2a | [Baymard — *What Is an Ecommerce Filter?* (abr-2026)](https://baymard.com/learn/ecommerce-filter-ui) | **completa** | Varias opciones por filtro (casillas; AND entre tipos y OR dentro de un tipo); **contadores** junto a cada opción; en móvil, cajón/hoja de filtros, disparador fijo «Filtrar y ordenar» y botón «Mostrar X resultados» con contador; filtros aplicados visibles como etiquetas que se quitan; **conservar filtros al volver («Atrás»)**, mejor en la URL; «Borrar todo» y reinicio por grupo; priorizar 5–10 atributos. Cita 44×44 pt de Apple HIG **como dato secundario**. |
| G2b | [Baymard — *Display Applied Filters in an Overview* (may-2026)](https://baymard.com/blog/how-to-design-applied-filters) | **parcial** (39.937 de 57.169 caracteres literales; el resto, resumen) | Mostrar un resumen de filtros aplicados en escritorio y móvil (28 % de los sitios no lo hace). En móvil: lista **con desplazamiento horizontal**, recortando o difuminando el último para que se vea que hay más; no mostrar solo «4 filtros»; mostrar el tipo («Ancho: 90 cm») solo si la opción es ambigua. |

### No leído (no se usa como regla)

| Guía | Motivo |
|---|---|
| Apple HIG (botones, accesibilidad) | La página es de carga por JavaScript: la herramienta solo devolvió el título. **El mínimo de 44 pt no está confirmado en Apple**; solo aparece citado por Baymard (G2a). |
| Material Design 3 (estructura, estados) | Igual: solo el título. **Los 48 dp no están confirmados en Material.** |
| Baymard, autocompletado (guía 363) | Acceso de pago: solo se vio la ficha (importancia «esencial», aplica a escritorio, móvil y app; problema: sugerencias lentas o inesperadas). **Sin consejos ni cifras.** |
| WAI-ARIA APG, patrón *combobox* (autocompletado) | No se pidió en esta tanda. Pendiente. |

### Para qué sirve esto en N9.17

- Contra **G3**: nuestros 25 controles < 24 px en la ficha móvil (migas, sello, títulos de «Parecidos») solo se salvan por «en línea» si están dentro de una frase; los de «Parecidos» y migas son enlaces solos: **a valorar**.
- Contra **G10/G9**: contraste aún sin medir en nuestra web (pendiente N9.15).
- Contra **G8a/G8b**: comprobar en `web.mjs` que Escape cierra la ficha/leyenda, que el foco vuelve al elemento que abrió y que las pestañas se mueven con flechas.
- Contra **G1/G2**: nuestro panel de filtros ya es por lotes con «Aplicar» y etiquetas de filtros aplicados; falta el contador en el botón de resultados (a comprobar).

---

<!-- fundido desde docs/analisis-ux-ficha.md el 13-dic-2026 -->
## Ficha del álbum frente a las referencias — análisis completo (N9.53, 13-dic-2026)

Solo se compara lo que aplica. Fuentes: capturas del usuario de AllMusic (`74d268d8` cabecera y valoraciones, `66315629` datos y «Stream or buy»,
`9668b14d` acordeones, `fd1bbf0c` pistas, `79788500` reseña), AOTY (`82a5874d` detalles, enlaces y reseñas críticas, `9d8b872e` reseñas, `8913f68d` pistas con nota,
`5a4c2331` medios relacionados y parecidos, `06f95bdc` pestañas) y New Music Tracker; NUESTRA web real abierta con el disco con más reseñas
(Dopamine Chamber, 36 reseñas, 82 listas) en móvil 412 px y escritorio 1280 px (capturas en `/tmp/fi`, no se suben), el código de `abrirFicha` y las pruebas X68–X87.

### Qué hay en la ficha, de arriba abajo, frente a las referencias

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| 1 | Cabecera: portada, título, artista, «Seguir» | AllMusic (portada a ancho, título, artista), AOTY | portada a ancho (móvil) o a la izquierda (escritorio), migas, título, artista con «Seguir» | ya |
| 2 | Nota grande con palabra y barra de positivas/mixtas/negativas | AOTY barra de color con nota; AllMusic estrellas; Metacritic | cuadro 8,1 «Muy favorable según 36 reseñas» + barra + porcentajes | ya |
| 3 | Nota de usuarios | AllMusic «User Rating (7)», AOTY «user score» | no hay | pendiente de dato: N9.30 (Discogs, tras la carga); no se inventa |
| 4 | Datos etiqueta → valor (fecha, duración, género, estilos, sello, formato) | AllMusic tabla, AOTY «Details» | cuadrícula Tipo, Fecha, Sello, Duración, Oyentes, Puesto del año | ya (N9.25) |
| 5 | Créditos completos, momentos y temas | AllMusic «Credits», «Moods and Themes» | no | descartar: sin dato fiable y gratuito |
| 6 | Acciones: guardar, escuchado, favorito, compartir | AllMusic «Add to Collection», AOTY «Sign in to rate» | 4 botones; «Añadir al calendario» si es próximo | ya |
| 7 | **Dónde están Escuchar y Comprar** | AllMusic y AOTY: justo debajo de los datos, antes de las reseñas | estaban DESPUÉS de crítica, listas y canciones: en el disco medido a ~3.500 px (3,8 pantallas) | **adoptar → N9.63** (hecho: ahora a 1.172 px en móvil) |
| 8 | Selector «Mi servicio de escucha» | AllMusic «Set your streaming service» (botón con estilo) | `select` nativo sin estilo (borde negro, 19 px) | **adoptar → N9.67** |
| 9 | Subgéneros y descripción | AllMusic «Styles» enlazados, AOTY géneros | chips + descripciones | ya |
| 10 | Reseñas de críticos: nota, medio, extracto, enlace, antigüedad | AOTY «Full Review · 4d», «Print Only» | tarjeta con nota, medio, extracto, «Leer la reseña», fecha y «hace N»; filtro todas/positivas/mixtas/negativas; plegado a 6 + «Ver las N» | ya; **error «hace 1 meses» → N9.69** |
| 11 | Título «Qué dice la crítica» | — | pegado a la descripción de arriba (sin margen) y con estilo distinto a los demás títulos | **adoptar → N9.66** (separación 30 px) |
| 12 | Listas de fin de año | AOTY «Lists» (enlace), AllMusic no | lista completa: en el disco medido 82 filas seguidas (una pantalla y media) | **adoptar → N9.65** (5 y «Ver las 82 listas») |
| 13 | Pistas con duración, más escuchada, total | AllMusic y AOTY pistas, AOTY nota por pista | lista con duración y total; «Más escuchada» (N9.29, necesita la carga) | ya; nota por pista descartada (no hay dato) |
| 14 | Parecidos / discos relacionados | AOTY «Similar artists», AllMusic «Similar albums» | «Parecidos» con fecha | ya |
| 15 | Medios relacionados y «ver la nota en» | AOTY «Related media» | «Ver la nota en», «Aparece en» con fuentes y fechas | ya |
| 16 | Corregir errores | AOTY «Submit correction» | «Avisar de un error en esta ficha» (incidencia GitHub) al final | ya (N9.27) |
| 17 | Pestañas o acordeones | AOTY pestañas, AllMusic 7 acordeones | una sola columna; alto medido tras los cambios: 4.887 px en móvil (caso extremo con 36 reseñas y 82 listas; antes 5.178) | **descartar pestañas (N9.45)**: ya se pliegan reseñas y listas y lo importante sube arriba; las pestañas esconderían las reseñas |

### Los demás ángulos

| Ángulo | Medido o comprobado | Decisión |
|---|---|---|
| Visual | letra ≥ 13 px (N9.41/N9.50); botones ≥ 44 px; contraste 4,5:1 en claro y oscuro | ya |
| Visual: jerarquía de títulos | «Qué dice la crítica» en serif 22 px y el resto en mayúsculas pequeñas | se deja (la crítica es la sección principal); solo se arregla la separación (N9.66) |
| Responsive | escritorio 1280 px: dos columnas (portada + datos) y cuerpo a ancho completo; móvil una columna | ya |
| Accesibilidad: títulos | las secciones eran `h3` bajo un solo `h2` («crítica») | **adoptar → N9.64** (todas a nivel 2) |
| Accesibilidad: teclado | cierre con Escape, retorno del foco, flechas: sin prueba | N9.22 (pendiente, ya en la lista) |
| Estados | sin reseñas: «Sin reseñas encontradas todavía»; sin duración: la fila no sale; sin portada: marcador | ya |
| Textos | «Fecha con una sola prueba» no se entendía | **adoptar → N9.68** («Fecha confirmada por una sola fuente») |
| Navegación | `#disco=` compartible, «atrás» cierra la ficha, anterior/siguiente | ya |
| Rendimiento | datos por mes cargados al abrir; la ficha pinta antes de llegar el año | ya |
| Confianza | fuentes, fechas, aviso de error, fecha con su nivel de confianza | ya |
| Tidal | 8 de 12 fichas con enlace directo, 4 por song.link; el usuario dice que no funciona | N0.17 (necesito un disco concreto) |
| Datos pendientes de la carga | rank por pista (N9.29), parecidos (N9.31), fans (N9.35), foto (N9.39), nota de Discogs (N9.30), Wikidata (N9.40) | se comprueban tras la carga |

### Tareas de este análisis

N9.69 (singular de «hace 1 mes»), N9.63 (Escuchar y Comprar antes de la crítica), N9.64 (títulos al mismo nivel), N9.65 (listas plegadas),
N9.66 (separación antes de la crítica), N9.67 (selector de servicio con estilo), N9.68 (texto del aviso de fecha). Cierre de N9.45 (sin pestañas).
Pruebas X96–X99 (fase W16).

---

<!-- fundido desde docs/analisis-ux-listado.md el 13-dic-2026 -->
## Listado principal (Novedades) frente a las referencias — análisis completo (N9.53, 13-dic-2026)

Solo se compara lo que aplica. Fuentes abiertas una a una: capturas del usuario de AllMusic (`1f36b230` selector de semana, `3072cb3c`
y `f966d00c` tarjetas), AOTY (`244315cd` «New releases», `0f16a133`, `6829740b`), New Music Tracker (captura en directo
`estado-del-arte/nmt/01-movil.jpg`), y NUESTRA web real (30 capturas de `docs/capturas/n9c/` + `auditoria.json`), el código
(`tarjeta`, `pintarTabla`, `index.html`) y los datos (13.013 discos). Estándares aplicados: WCAG 2.2 (letra, 1.4.3, 2.4.7, 2.5.8),
NN/g (estado vacío, carga). Decisión: **ya** / **adoptar → tarea** / **descartar (motivo)**.

### Cada elemento del listado, uno a uno

| # | Elemento | Referencias | Nuestra web (visto en captura/código) | Decisión |
|---|---|---|---|---|
| 1 | Selector de semana | AllMusic: lista de 5 semanas + «All New Releases»; NMT: «Week of Nov 27» | ‹ Semana del 7 dic › con flechas y contador «7 discos» | ya |
| 2 | **Alternar «solo destacados»** a la vista | AllMusic: botón «Editors' Choice» junto a «All New Releases» | el botón «Destacados» está **dentro del panel de Filtros → Ordenar**, no a la vista | **adoptar → N9.58** |
| 3 | Insignia de destacado sobre la portada | AllMusic: «Editors' Choice» (icono + texto) | no hay | **adoptar → N9.47** |
| 4 | Línea de metadatos de la tarjeta | AllMusic: sello y género en líneas propias, completas; NMT: «EP · Hip Hop · Latin» completa | **se corta con «…»**: «Pop-rock y pow…», «Cantautores · 1 r…», «Country tradicio…» (capturas móvil y escritorio) | **adoptar → N9.57** |
| 5 | Nº de valoraciones junto a la nota | AOTY: «84 critic score (13)» | caja de nota; el nº solo en un `title` (invisible en móvil); «N reseñas» solo si no hay nota | **adoptar → N9.57** |
| 6 | Nota de usuarios | AOTY: segunda barra «user score» | no existe | descartar: sin dato (N9.30 mide Discogs; se reabre si ≥ 20 %) |
| 7 | Extracto de la reseña en cada tarjeta | AllMusic | solo en «Discos a seguir» | descartar: alargaría cada tarjeta de 2 columnas (14.203 px ya); el extracto está en la ficha |
| 8 | Acción rápida sobre la tarjeta («Listen later», NMT) | NMT solo en el disco principal; AllMusic/AOTY no la tienen | la tarjeta es un solo botón; guardar se hace en la ficha | descartar: un botón dentro de otro botón rompe el teclado y el lector de pantalla |
| 9 | Sello en la tarjeta | AllMusic | no (sí en lista y tabla) | descartar: no cabe a 2 columnas |
| 10 | Tipo (LP/EP/directo) | AOTY, NMT | solo «Directo» | descartar: 12.614 de 13.013 son álbumes |
| 11 | Orden | AOTY: Release / Critic / User / Popularity | Más recientes, Mejor valorados, Más reseñados | **adoptar → N9.54** (Más escuchados: `fama` en 12.683 de 13.013; Artista A–Z) |
| 12 | Filtro por medio/crítico | AOTY | no | medido (N9.55): 46 fuentes con reseña, 13 con ≥ 200 discos → **adoptar → N9.62** (necesita el dato en el índice) |
| 13 | Etiquetas de periodo coherentes | — | la barra dice «Semana», «Año»; el panel «Esta semana», «Este año», «90 días», «Próximos» | **adoptar → N9.60** |
| 14 | Tabla en móvil | AllMusic/RYM (tabla simple) | a 412 px el **título del disco queda cortado a la derecha** («End Of T», «Ears as ar»): Fecha, Artista y Sello ocupan el ancho | **adoptar → N9.59** |
| 15 | Fechas futuras arriba | — | «Más recientes» empieza en febrero de 2027 (258 discos con fecha futura) | **adoptar → N9.56** |
| 16 | Letra y controles | WCAG 2.2 | 11–12,5 px; botones de tabla 22 px; enlaces de la tabla sin anillo de foco | N9.50, N9.51, N9.52 |
| 17 | Contador y «Ver N discos» | NMT «N releases» | «Ver 3497 discos» en el panel y «N discos» en cada bloque | ya |
| 18 | Chips de filtros activos, estado vacío con sugerencias, vista guardada, filtros por sello/país/nota/subgénero | AOTY (filtro), NN/g | existen y se vieron en el panel | ya |
| 19 | Rejilla de 2 columnas móvil / 6 escritorio, «Ver más» | AllMusic, NMT, AOTY | sí | ya |
| 20 | Cabecera, familias, barra inferior | AOTY menú, AllMusic cabecera | sí; contraste correcto (5,38:1) | ya |
| 21 | Pie con fuentes, informe, copia de «Mi música» | — | sí | ya |
| 22 | Carga al recargar un artista o ficha | NN/g | «Cargando…» en vez del listado inicial (N9.46) | ya (en curso hasta ver Pruebas en verde) |
| 23 | Fechas del panel en formato del dispositivo | — | «mm/dd/yyyy» sale del navegador de la prueba, no de la web | descartar (no es defecto nuestro) |

### Ángulos que faltaban (medidos con la web real, 13-dic)

| # | Ángulo | Qué se midió | Resultado | Decisión |
|---|---|---|---|---|
| 24 | Rendimiento | La portada NO carga el `discos.json` de 5 MB: usa `data/inicio.json` (1,4 MB, **407 KB comprimido**) y el resto por año/artista/mes a demanda | Corrijo lo que dije antes («índice de 5 MB lento»): el peso de inicio es razonable | ya |
| 25 | Navegación: dirección | Cada filtro cambia la URL (`?familia=folk&desde=…&hasta=…`), la ficha añade `#disco=…` | compartible y recargable | ya |
| 26 | Navegación: «atrás» | Con una ficha abierta, «atrás» la cierra y deja el listado con sus filtros | correcto | ya |
| 27 | Navegación: recargar con filtro | Mantiene familia y periodo | correcto | ya |
| 28 | Estado vacío | «Nada para «zzzz». Se busca en todos los años… · Quitar filtros» | correcto (NN/g) | ya |
| 29 | Estado de error de carga | Texto «No se pudieron cargar los datos (404).» sin botón para reintentar; el número técnico no dice nada al usuario | **adoptar → N9.61** |
| 30 | Textos | Etiquetas de periodo distintas entre barra y panel (fila 13) | N9.60 |
| 31 | Confianza | Pie con nº de discos, fecha de actualización, fuentes, informe y RSS; aviso de error en ficha y artista, no en el listado | ya (el listado no tiene fichas que corregir) |

### Tareas nuevas de este análisis

N9.62 (filtro por medio, tras medirlo en N9.55), N9.57 (meta de la tarjeta sin cortar + nº de reseñas), N9.58 («Destacados» a la vista), N9.59 (tabla móvil con el título visible),
N9.60 (etiquetas de periodo iguales), N9.61 (error de carga con «Reintentar»). Ya existentes: N9.47, N9.50, N9.51, N9.52, N9.54, N9.55, N9.56.

### Listado y ficha, matriz frente a las referencias (13-dic-2026, comprobada leyendo `site/app.js`, no la documentación)

Motivo: el usuario dijo que listado y ficha seguían pobres frente a AllMusic, AOTY, RYM y NMT. Se recorrió elemento a elemento (62) y se contrastó con el código. **Corrección:** este documento decía que el sello ya salía en la lista; no era cierto (solo en la tabla). Capturas antes/después en `docs/capturas/antes-*` y `despues-*` (no se suben).

| Estado | N | Elementos |
|---|---|---|
| Ya estaba (verificado en código) | 39 | Tarjeta: portada, título en 2 líneas, artista, nota en caja de color, nº de reseñas, 2 subgéneros, fecha, puntos de interés, «Destacado», marca de directo, marca «en mi lista». Listado: agrupación por semana/mes/día, filtros (familia, periodo, destacados, subgénero, sello, país, nota, medio), chips activos, estado vacío con salida, vistas rejilla/lista/tabla persistentes, contador, «Ver más», tabla ordenable, foco y contraste. Ficha: portada ampliable, migas, seguir, nota grande con barra, datos, acciones, descripción de subgénero, resumen, escuchar/comprar con servicio elegido, reproductor, reseñas por medio con filtro y plegado, listas plegadas, pistas con duración y «más escuchada», etiquetas, más del artista, enlaces a otras notas, fuentes y confianza, avisar de un error, anterior/siguiente |
| **Faltaba y se hizo hoy** | 11 | N9.101 lista: sello y país (AllMusic) y frase de la mejor reseña con medio y nota (AllMusic, AOTY); lista: miniatura alineada arriba y sin hueco de 2 líneas de título; tabla: columnas Reseñas y País, ordenables (RYM, AllMusic). N9.102: «Ordenar» a la vista sobre los resultados (AOTY), sincronizado con el panel y la URL. N9.103 ficha: insignia «Destacado» (Editors' Choice), atajo «En N listas» (AOTY «Lists»), frase de la mejor reseña junto a la nota, fila «País», miniaturas de portada en «Parecidos» (AOTY/AllMusic «Similar») |
| Falta el dato → propuesta de datos | 4 | Nota de usuarios (N9.30, Discogs: ya apuntada), créditos completos (MusicBrainz «relations», gratuito, no apuntada), nota por pista (no hay fuente gratuita), nota de usuarios en la tarjeta (depende de N9.30) |
| Descartado con motivo | 8 | Tipo EP/LP (el 97 % son álbumes), guardar desde la tarjeta (botón dentro de botón rompe teclado y lector), extracto en la cuadrícula (alarga 2 columnas), compartir y enlaces de escucha en la tarjeta (recargan), «moods y temas» (sin dato fiable), pestañas (N9.45), reseña completa (derechos de autor) |

Pruebas: X150–X153 (fase W24, `tests/e2e/web.mjs`). Rendimiento: `fluidez.cjs` local antes y después sin cambio (LCP 544–588 frente a 568–616 ms, ruido entre ejecuciones; la rejilla por defecto no cambia, el selector de orden solo se pinta en resultados y las frases solo en la lista).

---

<!-- fundido desde docs/analisis-ux-nuestra-web.md el 13-dic-2026 -->
## Lo mejor, Próximos, Mi música, buscador, filtros, géneros, cabecera y leyenda — elemento a elemento (N9.53, 13-dic-2026)

Completa N9.53 junto a las secciones «Ficha del álbum» y «Listado principal». Mirado en la **web publicada** (capturas móvil 412 px y escritorio 1280 px,
claro y oscuro, de `tests/e2e/auditoria_visual.cjs`) contra lo que aplica de AllMusic, AOTY, RYM, New Music Tracker (NMT), Metacritic, Pitchfork y los
estándares (WCAG 2.2, APG, NN/g). Lo que ninguna referencia tiene se marca «nuestra ventaja». Decisión: **ya** / **hecho ahora** / **propuesta Pn** (tarea nueva,
en el informe de N9.83 para que se apunte) / **descartar (motivo)**.

### Lo mejor (clasificación)

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| L1 | Año + periodo (Año/Mes/Semana) | Metacritic: «by year»; AOTY: «Top of the year / month» | selector de año y tres botones; «LO MEJOR DE 2026 · TOP 100» | ya |
| L2 | Explicación de cómo se ordena | Ninguna lo dice en pantalla (AOTY lo oculta en «Ayuda») | párrafo de 4 líneas antes del primero (transparencia pedida por el usuario) | ya (nuestra ventaja) |
| L3 | Posición, portada, título (2 líneas), artista, fecha y género | AOTY: posición grande + cuadro de nota | los cinco presentes; títulos de 2 líneas sin cortarse («you seem pretty sad for a girl so in love» entero) | ya |
| L4 | Nota en cuadro de color + nº de reseñas y de listas | AOTY: «84 · 13 ratings»; Metacritic: cuadro verde/amarillo/rojo | cuadro 7,7 / 8,8 / 9,0 y «9 reseñas en 21 listas» | ya |
| L5 | Insignia «Imprescindible» | Metacritic «Must-See»; AOTY «Must hear» | etiqueta con borde (nota ≥ 8 con ≥ 3 reseñas); el 1.º de la lista (7,7) no la lleva y los siguientes sí: coherente con la regla escrita | ya |
| L6 | «Un disco por artista» | ninguna | casilla de 24 px (era 13) | ya (nuestra ventaja) |
| L7 | Filtrar por género dentro del ranking | AOTY, Metacritic: sí | las pestañas de familia de arriba filtran el ranking (Country, Folk…) | ya |
| L8 | Orden alternativo (por nota de usuarios, por fecha) | Metacritic: Metascore / fecha / user score | no hay | descartar: la nota de usuarios no existe (N9.30) y por fecha ya está Novedades |

### Próximos

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| P1 | Calendario del mes con portada y contador por día | AOTY «Upcoming»: lista por día; ListenBrainz: línea de tiempo | rejilla L–D con portada y contador; número del día en pastilla blanca (se lee sobre cualquier portada) | ya (N9.9) |
| P2 | «Muy esperados» | AOTY: «Most anticipated» | segundo botón; misma pantalla con lista | ya |
| P3 | Aviso «Toca un día para ver sus discos» | NN/g: decir qué se puede hacer | frase de 13 px bajo el calendario; el resto de la pantalla queda vacío (≈ 400 px a 412 px de ancho) | descartar: abrir un día de oficio movería la pantalla; la frase basta |
| P4 | Días sin discos | AOTY: no los lista | cuadro blanco sin portada; los pasados se ven con la portada atenuada | ya |
| P5 | Suscripción al calendario (.ics) | Freshwax (GitHub) | está en Filtros → Suscribirse | ya |

### Mi música

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| M1 | Guardar como «Escuchar luego / Favorito / Escuchado» | NMT: «Listen later»; AOTY: «Spin list»; Musicboard: biblioteca | tres estados en la ficha; pantalla «Mi música» con pestañas | ya |
| M2 | Estado vacío con salida | NN/g: el vacío lleva un botón | frase + botón «Ver novedades» (N9.5); sin controles que no sirven | ya |
| M3 | Copia de seguridad | ninguna (todas piden cuenta) | exportar/importar en el pie | ya (nuestra ventaja: sin cuenta) |
| M4 | Cuentas y sincronización | AOTY, RYM, Musicboard | no | descartar: requiere servidor y datos personales; el usuario no lo pide |

### Buscador

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| B1 | Sugerencias agrupadas y tipificadas (APG combobox) | NMT, AOTY, RYM | «ARTISTA · Don Williams · 3 discos» / «DISCO · título · artista»; flechas, Enter, Escape | ya |
| B2 | Ancho de la lista en escritorio | NMT: del ancho del cuadro | **mide 1.250 px**: tipo y nº de discos quedan a 1.000 px | **hecho ahora** (520 px a la derecha, ≥ 900 px) |
| B3 | Tab con la lista abierta | APG: Tab cierra el popup | seguía abierta y tapaba lo que recibía el foco (WCAG 2.4.11) | **hecho ahora** (X138) |
| B4 | Sin resultados | NN/g | texto, qué se buscó, «¿Quisiste decir…?» y «Quitar filtros» dentro (N9.4) | ya |
| B5 | Búsqueda sin chips de fechas marcados | — | sin «Reciente» marcado al buscar (N9.4) | ya |
| B6 | Historial de búsquedas | RYM: no; AOTY: no | no | descartar: ninguna referencia lo tiene |

### Filtros

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| F1 | Hoja inferior por lotes con «Ver N discos» fijo | Baymard: botón con el resultado; NN/g | «Limpiar» y «Ver 3497 discos» fijos abajo | ya |
| F2 | Una sola sección «Fechas» (chips + Año y mes + Desde/Hasta) | RYM: año y década | una cabecera «Fechas» (N9.8); «Año y mes» plegado | ya |
| F3 | Nota mínima | AOTY: 6+/7+/8+ | chips «Cualquiera / 6+ / 7+ / 8+» | ya |
| F4 | Campos con borde distinguible (WCAG 1.4.11) | WCAG 2.2 | **borde a 1,35:1 en Desde/Hasta, Sello, País, selects y buscador** | **hecho ahora** (3,7:1 claro, 3,8:1 oscuro; X138) |
| F5 | Foco dentro de la hoja (APG diálogo) | APG | el foco podía salir a la página de detrás (tapada por el velo) | **hecho ahora**: lo de detrás pasa a `inert`, el foco entra en «×» y vuelve a «Filtros» al cerrar |
| F6 | Contador de filtros activos en el botón «Filtros» | Baymard: sí | no (las etiquetas aparecen debajo, FIL-3) | propuesta P1: «Filtros · 2» cuando haya filtros distintos de los de fábrica |
| F7 | «Reseñado por» (medio) | RYM: no; ninguna | N9.62 en código; solo aparece cuando el índice lleva `medios` (espera a datos) | ya (código) |
| F8 | Región y fecha en formato local | — | el selector de fecha usa el formato del navegador (mm/dd/aaaa en un Chrome en inglés) | descartar: es del sistema, no se puede fijar sin librería |

### Géneros

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| G1 | Árbol de géneros con descripción y recuento | RYM: sí, con más niveles | familia → subgénero con descripción de 2–3 líneas y recuento | ya (nuestra ventaja: descripción en cada uno) |
| G2 | Saltos entre familias | RYM: índice lateral | fila de 8 chips arriba (N9.10) | ya |
| G3 | Destino activo en la barra inferior | G7 | ninguno activo en Géneros | ya (N9.10) |
| G4 | Géneros no cerrados / nuevos | — | taxonomía cerrada por regla del usuario | descartar (regla) |

### Cabecera y navegación

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| C1 | Marca + buscador + Filtros + 4 destinos | Pitchfork, Metacritic: una barra | escritorio: una sola fila con los 4 destinos (N9.12); móvil: marca y buscador arriba, barra inferior de 4 | ya |
| C2 | Barra inferior (móvil) | G7 / Material 3: 3–5 destinos | 4 destinos con icono y texto de 13 px | ya |
| C3 | Pestañas de familia con indicio de que se deslizan | NN/g: pista de scroll | degradado en el borde, activa siempre visible (N9.3) | ya |
| C4 | Cabecera fija que no tape el foco (WCAG 2.4.11) | WCAG 2.2 | medido tabulando 24 veces en 15 pantallas: ningún control queda tapado por la cabecera o la barra | ya |
| C5 | Idioma es/en | — | selector en el pie; la página se traduce entera | ya |

### Leyenda y pie

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| Y1 | Leyenda de marcas | AOTY: «Ayuda» aparte | hoja «Qué significa cada marca» (nota, puntos de fama, Destacado, Directo, En Mi lista) | ya (nuestra ventaja) |
| Y2 | Cierre y foco | APG diálogo | Escape cierra y el foco vuelve a «¿Qué significan las marcas?» (N9.22) | ya |
| Y3 | Pie: Informe, Fuentes, RSS, copia | Pitchfork: enlaces legales | enlaces de ≥ 24 px de alto (N9.7) | ya |

**Resumen.** 43 elementos mirados: 32 ya estaban, 4 se han hecho ahora (B2, B3, F4, F5), 1 propuesta (P1) y 6 se descartan con motivo. El contador «Filtros · N» (P1)
queda como tarea nueva solo-web.

### Contraste y foco visible, pantalla por pantalla (N9.24, 13-dic-2026)

Medido con `tests/e2e/auditoria_visual.cjs` (axe-core + cálculo propio) en las 15 pantallas de arriba × móvil/escritorio × claro/oscuro, con datos reales; resultado por
pantalla en **`data/contraste_foco.yaml`** (se regenera con el mismo script; lo comprueba `tests/test_contraste_foco.py`). Criterios: 1.4.3 (texto ≥ 4,5:1), 1.4.11
(borde de campos ≥ 3:1), 2.4.7 (contorno al tabular, 24 Tab por pantalla), 2.4.11 (el enfocado no queda tapado), 2.5.8 (≥ 24 px) y letra ≥ 13 px.

| Criterio | Antes (web publicada, 13-dic) | Después (con los arreglos de hoy, en local) | Qué se hizo |
|---|---|---|---|
| 1.4.3 texto < 4,5:1 (axe) | **0** en las 60 combinaciones | **0** | nada que arreglar (los «1,20» de la herramienta propia eran cabecera semitransparente: falsos positivos, axe no los da) |
| 1.4.11 borde de campos < 3:1 | **72** campos (buscador, selectores de orden, año, país, idioma, sello, fechas y «mi servicio» a 1,2–1,6:1) | **0** (3,7:1 claro, 3,8:1 oscuro) | variable `--borde-campo` en `styles.css` aplicada a todos los campos (X138) |
| 2.4.11 foco tapado | **20** paradas: con los filtros abiertos el Tab salía a la página tapada por el velo; con las sugerencias abiertas el foco caía bajo la lista | **0** | filtros: lo de detrás pasa a `inert`, el foco entra en «×» y vuelve a «Filtros» al cerrar; sugerencias: Tab las cierra (X138) |
| 2.4.7 sin contorno al tabular | 10 paradas: 8 eran el botón de la tarjeta (el contorno está en su portada: falso positivo de la herramienta, ya medido en el hijo) y 2 las fechas «Desde/Hasta» | **0** (la 4.ª parada de cada fecha es el botón nativo del calendario, que dibuja su foco) | contorno explícito en fechas, sello, país e idioma |
| 2.5.8 controles < 24 px | **0** | **0** | — |
| Letra < 13 px | **0** | **0** | — |

Límites honestos: axe no puede calcular el contraste sobre imágenes (las insignias sobre portadas salen como «incompleto», no como fallo; el número del día del calendario lleva
pastilla opaca por N9.9); el foco se midió en modo claro y con teclado, no con lector de pantalla; 1.4.11 solo se mide en campos, no en iconos sueltos (los de la barra
inferior llevan texto al lado). Después = en local; se repite sobre la web publicada cuando se despliegue (`python -m scraper.verificacion` da ✗ a N9.24 hasta entonces).

### Visto en vivo: ficha del álbum y listado (13-dic-2026)

Columna «visto en vivo» de las dos tablas anteriores, por tarea: la marca está en el archivo **publicado** (`python -m scraper.verificacion`, 13-dic) y, con datos reales, la auditoría de `tests/e2e/auditoria_visual.cjs` sobre la web publicada midió en tarjetas, lista, tabla y ficha (móvil 412 y escritorio 1280, claro y oscuro): letra menor de 13 px **0**, controles menores de 24 px **0**, texto partido **0** (salvo textos solo para lectores de pantalla), contraste de texto con axe **0 fallos**, desborde horizontal **0**, errores de consola 0.

| Tarea | Qué se ve | En la web publicada (13-dic) |
|---|---|---|
| N9.47 | Tarjetas: insignia «Destacado» sobre la portada | ✓ visto en vivo, 13-dic |
| N9.50 | Listado: letra mínima de 13 px en todas las pantallas | ✓ visto en vivo, 13-dic |
| N9.51 | Controles de la ficha de al menos 24 px de alto | ✓ visto en vivo, 13-dic |
| N9.54 | Orden «Más escuchados» y «Artista (A–Z)» | ✓ visto en vivo, 13-dic |
| N9.56 | Orden «Más recientes»: los anunciados (fecha futura) van aparte, no arriba | ✓ visto en vivo, 13-dic |
| N9.57 | Tarjeta: el género en su propia línea, sin «…» | ✓ visto en vivo, 13-dic |
| N9.58 | Botón «Destacados» a la vista junto a los periodos | ✓ visto en vivo, 13-dic |
| N9.59 | Tabla en móvil: título del disco visible entero | ✓ visto en vivo, 13-dic |
| N9.60 | Mismas etiquetas de periodo en la barra y en el panel | ✓ visto en vivo, 13-dic |
| N9.61 | Error de carga con botón «Reintentar» | ✓ visto en vivo, 13-dic |
| N9.63 | Ficha: «Escuchar» y «Comprar» antes de «Qué dice la crítica» | ✓ visto en vivo, 13-dic |
| N9.64 | Ficha: títulos de sección al mismo nivel | ✓ visto en vivo, 13-dic |
| N9.65 | Ficha: listas de fin de año plegadas con «Ver las N listas» | ✓ visto en vivo, 13-dic |
| N9.66 | Ficha: separación de 30 px antes de «Qué dice la crítica» | ✓ visto en vivo, 13-dic |
| N9.67 | Ficha: selector «Mi servicio de escucha» con estilo | ✓ visto en vivo, 13-dic |
| N9.68 | Aviso de fecha: «Fecha confirmada por una sola fuente» | ✓ visto en vivo, 13-dic |
| N9.69 | Reseñas: «hace 1 mes» en singular | ✓ visto en vivo, 13-dic |
| N9.25 | Abre cualquier disco: bloque de datos Tipo / Fecha / Sello / Duración / Oyentes bajo la nota | ✓ visto en vivo, 13-dic |
| N9.26 | En la ficha, botones de escuchar y comprar altos, con un círculo de color con la inicial | ✓ visto en vivo, 13-dic |
| N9.27 | Al final de la ficha: «Avisar de un error en esta ficha» | ✓ visto en vivo, 13-dic |
| N9.28 | En «Qué dice la crítica», cada fecha lleva «hace N d / meses» | ✓ visto en vivo, 13-dic |
| N9.19 | En «Parecidos» de la ficha, cada fecha en una sola línea | ✓ visto en vivo, 13-dic |
| N9.41 | Ficha: letra de 16 px y nombres de medio enteros (DIY, Exclaim!, The Guardian) | ✓ visto en vivo, 13-dic |

## Nuestra web, parte por parte — capturas y medidas (N9.15, 12-dic-2026)

Medido con `tests/e2e/capturas_n9b.cjs` (Playwright, datos reales, móvil 412 px ×2 y escritorio 1280 px). Las capturas se guardan en `docs/capturas/n9b/` (no se suben a git) y las medidas en `docs/capturas/n9b/medidas.json`. Complementa `tests/e2e/capturas_n9.cjs` (portada, Lo mejor, Próximos, Mi música, Géneros, artista, búsqueda, ficha, filtros). **Esto es medición y observación: aún no hay decisiones de cambio (eso es N9.17).**

| Parte | Medido | Observación (de la captura abierta) |
|---|---|---|
| Sugerencias del buscador (`#sugerencias`) | 8 filas, **44 px** de alto cada una, letra 15 px, ancho = el de la pantalla menos márgenes (380 px móvil) | Etiqueta ARTISTA/DISCO a la izquierda, nombre en negrita, nº de discos o artista a la derecha. Títulos largos se cortan con «…». Cumple 44 px. |
| Vista lista | filas de **99 px**, 185 filas pintadas, desborde 0 | — |
| Vista tabla | filas de **34 px**, 201 filas, desborde 0 | **Defecto visible en móvil**: la 4.ª columna (sello) queda de ~1 carácter de ancho y el texto se parte letra a letra («N / G», «R / P»), y la cabecera «S…» está cortada; las filas crecen hasta 4 líneas. En escritorio no ocurre. |
| Ficha, secciones de abajo | 8 secciones: Qué dice la crítica, Canciones, Escuchar, Comprar, Parecidos, Más de este artista, Ver la nota en, Aparece en; alto 2516 px móvil / 2026 px escritorio | «Parecidos»: la fecha («4 dic 2026») se parte en dos líneas en unas filas y en otras no, y queda desalineada. Los servicios sin enlace directo se muestran con borde discontinuo y lupa (ya como en NMT). «Más de este artista» pone una sola carátula pequeña con mucho blanco al lado. |
| Ficha, controles | 189 controles; **25 menores de 24 px en móvil** (28 en escritorio): enlaces de texto (migas 82×19, sello 97×18, títulos de «Parecidos» 17 px de alto) | Los enlaces en línea de texto tienen excepción en WCAG 2.5.8; los de «Parecidos» y migas son enlaces solos, no en párrafo. A valorar en N9.17. |
| Artista | 30 controles, 6 menores de 24 px (enlaces del pie 15 px, chips «ver ficha» de 22 px de alto); sin desborde | Resumen fusionado «Último disco y mejor valorado» (N9.11) en 2 líneas de etiqueta. Portada sin imagen: marcador gris con icono. |
| Mi música (con 6 guardados con estado) | 28 controles, 4 menores de 24 px (pie); sin desborde | Orden: «De tus artistas» (4) → «Para escuchar» → favoritos → escuchados. Insignia con el contador (6) sobre el icono del menú. |
| Leyenda (diálogo) | alto 477 px móvil / 456 px escritorio; título 18 px | Hoja inferior con muestras de color (8,5 / 7,0 / 5,0), puntos de fama, «Destacados» y «DIRECTO»; cada una con 1–2 líneas. Se abre desde «¿Qué significan las marcas?» de la portada. |
| Pie | texto 12 px (`rgb(107,97,88)` sobre el fondo crema), enlaces 12 px de alto 15 px; botón «Guardar copia» 13,6 px, 206×34 px | Enlaces de pie por debajo de 24 px. |
| Modo oscuro (según sistema) | fondo `rgb(20,17,15)`, texto `rgb(241,235,228)`, 15 px | La ficha oscura mantiene jerarquía (título serif, acciones en píldoras con borde); carátula a ancho completo ocupa ~465 px antes de las acciones. |
| Inglés (`?lang=en`) | 143 controles, 4 menores de 24 px, sin desborde | Navegación y calendario traducidos («Side A», «Calendar / Most anticipated»). |
| Sello (`?sello=Nettwerk Music Group`) | 62 controles, 4 menores de 24 px | — |
| Suscripción (panel de Filtros) | 2 enlaces de **33 px** de alto («RSS · all new releases», «Upcoming · all new releases») | Por debajo de 44 px, por encima de 24 px. |
| Calendario con día elegido | 32 celdas; **51×51 px** móvil / 175×175 px escritorio; día activo marcado con borde; sin desborde | Las celdas con disco muestran la carátula difuminada y el contador en círculo; la cabecera del día elegido sale debajo («DEC 12, 2026 · 1»). |

**Errores de JavaScript durante el recorrido:** ninguno (móvil y escritorio).

**Limitaciones:** las medidas son de una carga con los datos de hoy; no se midió contraste (WCAG 1.4.3) ni foco de teclado en estas pantallas, y la primera comprobación de «Mi música» salió incompleta por mi propio dato de prueba (guardados sin estado) y se repitió con estados. Los números de los controles < 24/44 px cuentan botones, enlaces, entradas y resúmenes visibles, incluidos enlaces dentro de texto.

---

<!-- fundido desde docs/analisis-ux-revision-visual.md el 13-dic-2026 -->
## Revisión visual de TODAS las pantallas (N9.49, 13-dic-2026)

Cómo se hizo: `tests/e2e/auditoria_visual.cjs` abre la web real (datos reales, sin caché) en 15 pantallas ×
móvil (412 px) y escritorio (1280 px) × claro y oscuro, y mide letra, palabras partidas, controles pequeños,
contraste, nombres accesibles, imágenes sin texto alternativo, desbordes y foco de teclado (24 pulsaciones de
Tab, solo en claro). Las 30 capturas y `auditoria.json` quedan en `docs/capturas/n9c/` (no se suben a git a propósito).
Pantallas: Novedades (tarjetas, lista, tabla), Lo mejor, Próximos (calendario, esperados), Mi música, Artista,
Buscador (sugerencias, sin resultados), Filtros, Géneros, Leyenda, Ficha, Pie.

### Lo que NO es un defecto (falso positivo de la herramienta, comprobado)

| Aviso de la herramienta | Por qué no es real |
|---|---|
| Contraste 1,20 en «Cara A», «Todo», «Buscar» (`span.sr`), título del artista, barra de la ficha | Elementos con fondo transparente o texto solo para lectores de pantalla: la herramienta cogió el fondo equivocado. Color real del texto y fondo medido a mano. |
| Contraste 3,46 en las familias («Country · Americana»…) | Color `--tinta-suave` #6b6158 sobre #f6f1ea = **5,38:1** (cumple 4,5). La herramienta midió en plena transición. |
| Contraste en oscuro: 0 fallos | Correcto. |
| `button.tarjeta` «sin foco» | El anillo de foco está en la portada (`.tarjeta:focus-visible .portada`, styles.css:143) y se ve en la captura del artista (tarjeta con borde marrón). Se mide mal por mirar el botón y no su hijo. |
| Sin nombre accesible / sin alt / desbordes horizontales | 0 en todas las pantallas. Bien. |

### Defectos reales (cada uno con su tarea)

| # | Defecto medido | Dónde | Tarea |
|---|---|---|---|
| 1 | Letra de 11–12,5 px: etiquetas de la barra inferior (12), chips «Recientes/Semana» (12,5), `r-meta` (12), «N reseñas» (11), `s-tipo` (11), contador de la barra (11), pie (12), descripciones de género (12,5), `h4` de Géneros (12) | casi todas | N9.50 |
| 2 | Botones de la tabla `abre-ficha` de 22 px de alto (100 por pantalla); en la ficha `enlace-filtro` de 20–23 px, un `select` de 113×19 y un enlace de 52×23 | Tabla, Ficha | N9.51 |
| 3 | `enlace-filtro` (géneros, etiquetas en la ficha y el artista) solo cambia de color al enfocarlo: sin anillo visible | Ficha, Artista | N9.52 |
| 4 | Controles por debajo de 44 px (recomendado, no obligatorio): 37 en Novedades, 126 en tabla, 208 en el panel de filtros | varias | N9.51 (solo los que son botones principales; en tabla se mantiene 24) |
| 5 | La herramienta da falsos positivos de contraste y foco (ver arriba): el medidor tiene que ignorar `sr-only`, fondos transparentes y medir el foco en el hijo | `auditoria_visual.cjs` | N9.24 |
| 6 | Página de Novedades en tarjetas: 14.203 px de alto en móvil (22.170 con pie) sin salto al principio visible aquí; la carga de index (5 MB) sigue lenta | Novedades | N9.46 (en curso) |
| 7 | En la tabla, la columna «Nota» sale vacía en filas sin nota y la columna «Fecha» muestra 2027 con el filtro «Recientes» | Tabla | N9.48 (revisar con datos) |
| 8 | Artista en oscuro: el script falló una vez (`DATOS` nulo) | herramienta | N9.24 |

### Lo que sí está bien (medido)

Sin texto partido en ninguna pantalla (salvo `sr-only`), sin desbordes, sin imágenes sin alt, sin controles sin
nombre, contraste correcto en oscuro, ficha y artista con letra ≥ 13 px tras N9.41/N9.42.

### Siguiente

Con este análisis cerrado (sin implementar nada más hasta que el usuario lo vea, petición del mensaje 254), el
orden de implementación es: N9.50 → N9.51 → N9.52 → N9.24 → N9.47 → N9.48 → N9.22; cada una con prueba,
Pruebas en verde en GitHub y comprobación contra la web publicada (`python -m scraper.verificacion`).

---

<!-- fundido desde docs/analisis-rendimiento.md el 13-dic-2026 -->
## Rendimiento de carga y navegación — análisis (N9.71, 13-dic-2026)

Medido en la web publicada con `tests/e2e/rendimiento.cjs` (Chromium; «móvil medio» = CPU ×4 y 4G de 9 Mbit/170 ms; «móvil lento» = CPU ×6 y 1,6 Mbit/300 ms).
Datos en `docs/rendimiento-medidas-13dic.json`. Las medidas son de un servidor de GitHub hacia un Chromium simulado: **no son las de un móvil real**; sirven para comparar antes y después.
Las columnas de «scroll», «artista» y «filtro» llevan esperas fijas de 1,2–2,5 s dentro: de ellas solo valen los KB, las peticiones y las tareas largas.

### Cómo se carga hoy (leído en `site/app.js`, `site/sw.js`, `site/index.html`)

1. `index.html` trae una **previa estática** (las primeras tarjetas escritas a mano por `scraper.web`).
2. `app.js` espera hasta **600 ms** a que lleguen las primeras portadas y entonces pide `data/inicio.json` (1,4 MB, 407 KB comprimido) con `cache: "no-cache"` (siempre revalida con el servidor).
3. Al llegar, quita la previa y pinta **7 tarjetas** y poco después **otras 158** (dos pintados seguidos → el «parpadeo»).
4. Al primer toque, scroll o tecla se pide `data/anio/2026.json` (**722 KB comprimido**, prioridad baja) y la lista se repinta.
5. Paginación: «tandas» de 30 discos (o una semana) con un botón; todo el DOM sigue ahí, sin virtualizar; cada cambio de filtro repinta la lista entera con `innerHTML`.
6. Ficha: pide `data/fichas/<mes>.json` (21 KB de media) y el año; artista: `data/artistas/<clave>.json` (1 KB de media). La ficha pinta antes de llegar el año.
7. Service worker `sw.js`: **red primero** para todo; la caché solo sirve sin conexión. No acelera nada.

### Resultados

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

### Lo que dice cada medida frente a los estándares (web.dev / Core Web Vitals)

- **LCP**: en móvil medio roza el límite (2,5 s) y en móvil lento lo cuadruplica. Causas: la espera de 600 ms, el índice de 1,4 MB que se descarga y analiza antes de pintar nada real, y la previa que se tira.
- **CLS 0,075**: bajo el límite (0,1) pero es el parpadeo que ves: la previa se sustituye por las tarjetas reales dos veces.
- **Tareas largas** (> 50 ms) suben a 400–800 ms al abrir ficha y artista en móvil: el JavaScript bloquea el hilo (INP se resentiría). Se pinta con `innerHTML` y cadenas enormes.
- **Peso oculto tras el primer toque**: 423–700 KB que el usuario no pidió y que compiten con lo que sí pidió.
- **Ficha en móvil lento: 932 KB**: abrir una ficha puede descargar el año entero.
- **Caché**: 13 peticiones en recarga con 0 KB = todas revalidan; con el service worker «red primero» no hay recarga instantánea.

### Alternativas a evaluar (lo que falta del estudio)

Sin medir todavía; cada una pasa a tarea solo si la medida lo justifica:
- Esqueleto con las mismas medidas que la tarjeta real y **un único pintado** (sin previa que se tira).
- Service worker **stale-while-revalidate** para `app.js`, `styles.css`, `i18n` y los datos: pinta con lo guardado y actualiza detrás.
- `inicio.json` dividido (primera pantalla pequeña + resto) y sin `no-cache` (con ETag basta).
- Pedir la ficha/artista **al acercarse** (hover/touchstart) y la API View Transitions para que abrir/cerrar no parpadee.
- `content-visibility: auto` y listas virtualizadas en lugar de crecer el DOM; pintar por trozos con `requestIdleCallback` para no bloquear.
- Frameworks (Preact, Lit, htmx…): **sin decidir**. El problema medido es de carga y de pintado, no de falta de framework; reescribir 154 KB de `app.js` es caro. Se evalúa tras los arreglos propios con la misma batería de medidas.

### Tareas que salen

N9.73 un solo pintado sin parpadeo y sin la espera de 600 ms · N9.74 service worker stale-while-revalidate y `inicio.json` sin `no-cache` · N9.75 no descargar el año al primer toque y mover la ficha a datos por disco · N9.76 pintar por trozos / `content-visibility` (tareas largas < 100 ms) · N9.77 precarga de ficha y artista al acercarse y transición de vistas · N9.78 presupuesto de rendimiento en CI (LCP, CLS, KB) con `rendimiento.cjs`.

---

<!-- fundido desde docs/ux.md el 13-dic-2026 -->
## UX: cómo es la web y cómo se compara

Estudio del 22-nov-2026. Las capturas del nicho se hicieron en un iPhone 13 simulado.

**Cómo se analizaron Album of the Year, Rate Your Music, Metacritic y AllMusic:** no se pueden abrir
de forma automática, porque piden la verificación anti-bots de Cloudflare, y las copias del Internet
Archive se descartaron por la misma razón. Sus funciones salen de lo que publican sobre sí mismas:
el registro de cambios de AOTY (citado en búsquedas), los artículos de Wikipedia sobre RYM,
Metacritic y AllMusic, y reseñas o fichas en directorios. **Falta ver su interfaz real.** Para
completarlo, lo mejor son capturas hechas desde un móvil por una persona (ver el final).

### 1. Cómo es nuestra web hoy

| Pantalla | Qué hace | Por qué |
|---|---|---|
| Cabecera fija | Marca, buscador (artista, disco o sello), botón **Filtros** con contador y pestañas de familia | Lo que más se usa, siempre a mano con el pulgar |
| Portada | Bloque **Próximamente** arriba; debajo, una **semana por bloque**, la más reciente primero. Cuadrícula de 2 columnas en móvil y hasta 6 en pantalla grande | Es lo que pediste. La portada del disco es lo que se reconoce de un vistazo |
| Tarjeta | Portada (o un degradado con el nombre si no la hay), artista, título, subgéneros y "N reseñas" | Lo justo para decidir si abrir la ficha |
| Ficha | Hoja que sube desde abajo en móvil (ventana centrada en ordenador). Portada grande, fecha, sello, pistas, subgéneros, **Reseñado en** (con nota), **Aparece en** (las fuentes) y botones para escuchar | Toda la información sin salir de la lista |
| Filtros | Hoja inferior en móvil y panel lateral en ordenador: fechas (por defecto 5 meses), sello y subgéneros en "chips" agrupados, **con el número de discos de cada uno** y botón "Ver N discos" | Se ve el efecto antes de aplicar y nunca se llega a cero resultados sin saberlo |
| Enlaces | Filtros y ficha abierta quedan en la dirección (`?familia=country&sub=honky-tonk#disco=…`) | Se puede compartir o guardar una búsqueda |
| Otros | Modo oscuro automático, carga diferida de portadas y "Ver semanas anteriores" | Rápida en móvil |

### 2. Estado del arte

#### a) Grandes agregadores (generalistas)

| Web | Lo mejor | Lo peor (para este uso) |
|---|---|---|
| **Album of the Year** (verificado solo por su registro de cambios) | Nota de crítica y de usuarios con número de reseñas; listas "para escuchar"; filtros de artistas seguidos, escuchado/no escuchado; navegación por década, año, mes y semana | Todos los géneros mezclados; nicho (AOR, red dirt) muy poco cubierto; requiere cuenta para lo personal; su web responde con el desafío anti-bots de Cloudflare (403; consta por escrito, no por `robots.txt`) |
| **Rate Your Music** (verificado solo por búsquedas) | Árbol de géneros enorme y "descriptores"; listas filtrables por género, año, país e idioma | Página de novedades históricamente limitada; muy densa, pensada para usuarios registrados |
| **Metacritic** (verificado solo por búsquedas) | Metascore claro; orden por fecha, nota de crítica o de usuarios | Solo discos con muchas reseñas: el nicho casi no aparece; sin subgéneros |
| **AllMusic New Releases** | Selección semanal editada con resumen de cada disco | 10-30 discos por semana; su web responde con el desafío anti-bots de Cloudflare (403); no consta que su `robots.txt` lo prohíba |
| **Bandcamp Discover** | Combinar varias etiquetas, filtrar por formato y lugar, modo oscuro, reproductor integrado | Solo lo que está en Bandcamp; sin fechas de salida ni reseñas externas |
| **MusicButler / Muspy** | Avisos (correo o RSS) cuando sacan disco los artistas que sigues | Solo artistas que ya conoces; no descubre nada nuevo |

**Qué copiar de cada una:**
- **Metacritic:** junto a la nota, un **extracto de cada reseña** con enlace. Aquí se puede mostrar la primera frase que da el feed de cada reseña.
- **Rate Your Music:** una **taxonomía explicada**: cada género tiene descripción y fuentes. Aquí, una frase por subgénero (qué es westcoast frente a AOR, por ejemplo) al tocar el chip.
- **AllMusic:** el **"Editor's Choice"**. Aquí se marcarían como *Destacado* los discos que la prensa especializada pone entre sus favoritos (la selección principal del Release Radar, las notas de 8/10 o más).
- **Album of the Year:** la **lista para escuchar** (*Spin List*), el filtro de **artistas seguidos** y la navegación por **mes y semana**. Equivalen aquí a "Mi lista", al radar de mis artistas y al índice de meses.

#### b) El nicho (las webs que usamos como fuente)

| Web | Lo mejor | Lo peor |
|---|---|---|
| **Saving Country Music, Release Radar** | Selección experta, con anticipación, y comentario de cada disco | Un artículo larguísimo de texto, sin portadas ni filtros, con anuncios emergentes |
| **Pause & Play** | Lista semanal muy completa, con sello y descripción | Tabla de texto de todos los géneros; el aviso de afiliados ocupa la primera pantalla |
| **Wikipedia, List of 2026 albums** | La lista más completa del año, con género y sello | Tablas de escritorio, ilegibles en móvil |
| **Heavy Harmonies** | Base de datos de AOR y hard rock imbatible | Diseño de 2002, sin adaptación a móvil, con anuncios |
| **Loudwire, calendario** | Calendario anual completo | Texto plano, mucho metal y un anuncio que tapa la primera pantalla |
| **Bandcamp Daily, Essential Releases** | Portadas, reproductor y texto editorial | Generalista; aviso de cookies sobre el contenido |

#### c) Tu agenda de conciertos (referencia de estilo)
Tiene cosas que esta web todavía no tiene: **"Mis conciertos" guardados en el móvil**, **compartir**,
**calendario `.ics`** por concierto, **suscripción a un calendario por género**, **funciona como app**
(*service worker*) y avisos breves.

### 3. Comparación

#### Lo que mejoramos
- **Un solo sitio para dos nichos** que hoy están repartidos entre más de 30 webs, con duplicados eliminados.
- **Subgéneros finos** (AOR, westcoast, red dirt, honky-tonk…) con filtro y recuento. Ningún agregador los tiene y ninguna web del nicho filtra.
- **Portadas y móvil primero**, frente a listas de texto pensadas para escritorio.
- **Sin anuncios ni ventanas emergentes.**
- **Transparencia:** cada disco dice en qué webs aparece y dónde se ha reseñado.
- **Antes:** sección "Próximamente" con lo ya anunciado.
- **Filtros compartibles** por enlace.

#### Lo que está igual
- Agrupación por semana o fecha (AOTY, Pause & Play, Loudwire).
- Enlaces para escuchar (Bandcamp, Spotify, Apple…).
- Modo oscuro (Bandcamp).

#### Lo que empeoramos (hoy)
- **No hay nota agregada fiable:** solo algunos discos tienen nota (Saving Country Music, Americana UK…), frente al Metascore o la nota de AOTY.
- **No hay votos de usuarios ni comunidad** (AOTY, Rate Your Music).
- **No se puede escuchar dentro de la web** (Bandcamp Daily sí).
- **No hay lista personal, avisos ni calendario** (MusicButler, AOTY y tu propia agenda sí).
- **Solo cuadrícula:** falta una vista de lista compacta para repasar muchos discos rápido (Rate Your Music, Wikipedia).
- **Solo se puede ordenar por fecha:** falta "mejor valorados" o "más reseñados".
- **No se puede instalar como app ni usar sin conexión** (tu agenda sí).

### 4. Mejoras propuestas

**Ahora (dentro de la fase 5, unas 3 horas):**
1. **Mi lista:** guardar discos en el móvil, sin cuentas, como "Mis conciertos".
2. **Escuchar en la ficha:** reproductor de Bandcamp o de Spotify incrustado cuando haya enlace. Spotify sin Premium reproduce fragmentos.
3. **Nota media** en la tarjeta cuando haya notas, y **orden**: recientes, mejor valorados, más reseñados.
4. **Vista de lista** compacta, con un interruptor cuadrícula/lista.
5. **Compartir** un disco o una búsqueda (menú nativo del móvil).
6. **Calendario** de "Próximamente": `.ics` por disco y suscripción por familia.
7. **RSS** por familia y subgénero, generado cada semana.
8. **Instalable como app** y con caché sin conexión (*service worker*), como tu agenda.
9. **Saltar a un mes** con un índice de meses.
10. **Destacados** (al estilo "Editor's Choice") y **descripción de cada subgénero** al tocar su chip.
12. **Escuchar sin cuentas:** reproductor de **Deezer** incrustado (fragmentos de 30 s, gratis) y enlaces a Apple Music y Deezer. Los enlaces directos van en botón sólido y las búsquedas (Spotify, YouTube Music, Bandcamp) en botón punteado, como en roberto-cabal/new-albums.
13. **"Ver nota en AOTY / Metacritic / RYM":** enlaces de búsqueda que abre la persona en su navegador. Esta web no lee esas páginas.
11. **Extracto de la reseña** junto a la nota, cuando el feed lo dé.

**Más adelante (hechas el 22-nov):**
- ✅ Radar de **mis artistas**: en "Mi lista" aparece "De tus artistas" con los otros discos de los artistas que has guardado (los nuevos anuncios llegan con la recogida semanal, que incluye el radar de MusicBrainz).
- ✅ Vista **"Lo mejor del año"** (punto 2 del plan).
- ✅ Por artista y por sello: en la ficha, el artista y el sello se pueden tocar y muestran todos sus discos; la ficha lista también "Del mismo artista".

**Ajustes tras probar con datos reales (22-nov):** la cabecera se esconde al bajar y vuelve al subir en el móvil; la barra de orden cabe en una línea; la vista de lista ocupa todo el ancho (dos columnas en escritorio); si una portada no carga se prueba la de Deezer; los subgéneros sin discos se atenúan; nombres de subgéneros homogéneos.

### 5. Para completar el estudio (opcional)

Capturas desde tu móvil, navegando con normalidad:
1. **Album of the Year:** la página de novedades (*New Releases*), la de próximos (*Upcoming*) y la ficha de un disco.
2. **Rate Your Music:** *New Music* y el panel de filtros de *Charts*.
3. **Metacritic:** la lista de discos nuevos y la ficha de un disco.
4. **AllMusic:** *New Releases*.

---

<!-- fundido desde docs/ux-heuristicas.md el 13-dic-2026 -->
## Las 10 heurísticas de usabilidad de Nielsen, aplicadas a Cara A

Fuente: Jakob Nielsen, «10 Usability Heuristics for User Interface Design» (NN/g). Cada cambio de la web se revisa
con esta lista; lo que se puede medir tiene su comprobación automática (requisitos X1–X9 de W9, `docs/ux-navegacion.md`).

| # | Heurística | En Cara A | Comprobación |
|---|---|---|---|
| 1 | Visibilidad del estado del sistema | sección activa marcada en la barra; filtros aplicados a la vista; «Cargando…» y número de resultados | X1, U2 |
| 2 | Relación con el mundo real | nombres de las secciones como los usa la gente (Novedades, Lo mejor, Próximos, Mi música); fechas y notas en su idioma | L1–L6 |
| 3 | Control y libertad | «Atrás» vuelve paso a paso; cada filtro se quita con su ×; «Quitar todo» | X6, U1, U2 |
| 4 | Consistencia y estándares | barra inferior de 4 secciones (Material 3, Apple); páginas con «←» y título; nada de navegación en desplegables | X1, X3, X4 |
| 5 | Prevención de errores | buscador tolerante a erratas («¿Buscabas…?»); el botón de filtros dice cuántos discos saldrán | U9 |
| 6 | Reconocer mejor que recordar | sugerencias al escribir; secciones siempre visibles; filtros aplicados a la vista | X1, U9 |
| 7 | Flexibilidad y eficiencia | atajos de fecha a la vista; teclado (flechas en la ficha, Esc); enlaces propios de cada vista | E12, U8, X8 |
| 8 | Diseño estético y minimalista | solo los controles de la pantalla en la que se está; el contenido empieza arriba | X2, X4 |
| 9 | Ayudar a reconocer y salir de errores | búsqueda sin resultados: propone parecidos y deja quitar filtros | U9 |
| 10 | Ayuda y documentación | ⓘ en cada subgénero; explicación del orden de «Lo mejor» | C6, F1 |

---

<!-- fundido desde docs/ux-navegacion.md el 13-dic-2026 -->
## Navegación y usabilidad: estudio, problemas y diseño nuevo (W9, 4-dic-2026)

### Por qué este estudio

El usuario (4-dic): «la navegación y usabilidad es muy rara y mal hecha… ¿has hecho un estudio o cómo has validado
todo?». Respuesta honesta: el estudio de `docs/estado-del-arte/` y `docs/ux.md` fue de **funciones** (qué enseña cada
web) y la validación, **funcional** (cada función hace lo que dice), de **accesibilidad** (axe) y de **velocidad**
(Lighthouse). Nada de eso mide si la navegación es clara. Las funciones se fueron añadiendo una a una (W1–W8) y el
resultado no tiene un modelo de navegación.

### 1. Problemas medidos (iPhone 13, 390 × 664, capturas en `docs/capturas/ux/`)

| # | Problema | Medida |
|---|---|---|
| P1 | Demasiados controles antes del contenido: marca, Mi lista, Filtros, idioma, buscador, familias, fechas rápidas, orden, Destacados y 3 vistas | 27 controles y 5 filas; el primer disco empieza a 295 px de 664 (44 % de la pantalla) |
| P2 | Navegación principal escondida en un desplegable de orden: «Lo mejor del año» y «Calendario» son opciones de «Más recientes» | 2 secciones dentro de un `<select>` |
| P3 | En «Lo mejor» siguen las fechas rápidas, el orden, Destacados y las vistas, que no hacen nada ahí | 12 controles sin efecto |
| P4 | El artista es un estado de filtro («× Ella Langley», «× Todas las fechas», «Quitar todo», orden y vistas), no una página | sin título de página ni botón Atrás |
| P5 | El disco es una ventana encima de la lista, con la cabecera de la web asomando detrás | — |
| P6 | Filtros: empieza por 30 botones de meses; las fechas salen tres veces (fechas rápidas, meses y casillas) | — |
| P7 | «Mi lista» es un icono con un número; no hay secciones claras (Novedades, Lo mejor, Próximos, lo mío) | — |
| P8 | El idioma ocupa sitio fijo en la cabecera aunque se cambia una vez | — |

### 2. Estado del arte de la navegación (fuentes)

- **Barra de navegación inferior en móvil**, de 3 a 5 destinos del mismo nivel, siempre visible: Material 3 / Android
  ([patrones de navegación](https://developer.android.com/design/ui/mobile/guides/layout-and-content/layout-and-nav-patterns),
  [barra de navegación](https://developer.android.com/develop/ui/compose/components/navigation-bar)) y Apple
  ([tab bars](https://developer.apple.com/design/human-interface-guidelines/tab-bars.md): «para moverse entre las secciones
  de la app, no para acciones»). Más de 5, los objetivos quedan demasiado juntos
  ([Smashing](https://smashingmagazine.com/2019/08/bottom-navigation-pattern-mobile-web-pages)).
- **No esconder la navegación**: esconder la navegación principal casi reduce a la mitad que se encuentre; no poner
  la navegación global en desplegables ([NN/g, menús desplegables](https://www.nngroup.com/articles/drop-down-menus/),
  [NN/g, hamburguesa](https://www.nngroup.com/articles/find-navigation-mobile-even-hamburger/),
  [NN/g, patrones móviles](https://www.nngroup.com/articles/mobile-navigation-patterns/)).
- **Bajar de nivel = página nueva con «Atrás» arriba** (barra de navegación de la jerarquía,
  [Apple](https://developer-mdn.apple.com/design/human-interface-guidelines/components/navigation-and-search/navigation-bars));
  las ventanas modales son para avisos o tareas breves, no para contenido que se consulta
  ([NN/g, diálogos](https://nngroup.com/articles/modal-nonmodal-dialog/),
  [Smashing, modal o página](https://smashingmagazine.com/2026/03/modal-separate-page-ux-decision-tree)).
- **Filtros**: un botón «Filtrar y ordenar» que abre una hoja inferior o a pantalla completa, y los filtros
  aplicados a la vista como etiquetas que se quitan ([Baymard, filtros aplicados](https://baymard.com/blog/how-to-design-applied-filters),
  [Baymard, filtros](https://baymard.com/learn/ecommerce-filter-ui)).
- **Apps de música**: Spotify pasó a 3 pestañas (Inicio, Buscar, Biblioteca) y puso lo nuevo en Inicio
  ([MacStories](https://www.macstories.net/ios/spotify-brings-back-the-tab-bar-on-ios/),
  [TechCrunch](https://techcrunch.com/?p=1734533)); Apple Music, «Escuchar ahora» primero
  ([9to5Mac](https://9to5mac.com/2020/07/26/spotify-vs-apple-music-on-ios-14/)).

### 3. Diseño nuevo

**Cuatro secciones** en una barra inferior (móvil) o en la cabecera (escritorio):
**Novedades** (la portada por semanas) · **Lo mejor** (rankings) · **Próximos** (calendario) · **Mi música** (Mi lista
y artistas que sigues).

**Cabecera compacta**: marca, buscador y botón «Filtros (N)». Debajo, las familias. Solo en Novedades, las fechas
rápidas (las pidió el usuario a la vista, E12). Los filtros aplicados, solo si hay alguno.

**Todo lo demás, en la hoja de Filtros**, en orden de uso: Ordenar (más recientes, mejor nota, más reseñas,
destacados), Ver como (cuadrícula, lista, tabla), Cuándo (los meses, plegados), Subgéneros (con buscador), Nota,
Sello, País, Mis artistas, Suscribirse e Idioma.

**Artista y disco son páginas**: barra superior con «←» y el nombre; sin controles de lista. El disco ocupa toda la
pantalla en el móvil (sin la web asomando detrás); «Atrás» del móvil vuelve a donde se estaba.

### 4. Requisitos (W9) y cómo se comprueban solos

| ID | Requisito | Comprobación automática (prueba en navegador, iPhone 13) |
|---|---|---|
| X1 | Barra de secciones (4) siempre visible en móvil, con la activa marcada | `nav.secciones` con 4 destinos, `aria-current` en el activo, visible en todas las pantallas |
| X2 | El contenido empieza pronto | el contenido de Novedades empieza a ≤ 30 % del alto de pantalla y el primer disco a ≤ 40 %; ningún control de orden ni de vista encima |
| X3 | Ninguna sección dentro de un desplegable | «Lo mejor», «Próximos» y «Mi música» se abren desde la barra; el orden no tiene esas opciones |
| X4 | Artista y disco son páginas | barra superior con «←» y título; sin fechas rápidas, orden, vistas ni filtros aplicados |
| X5 | Filtros ordenados por uso, meses plegados | la hoja empieza por Ordenar; los meses dentro de un desplegable cerrado |
| X6 | «Atrás» vuelve a la pantalla anterior | sección → artista → disco y atrás, atrás: se vuelve paso a paso |
| X7 | Objetivos táctiles grandes | botones de la barra y de la cabecera ≥ 44 × 44 px |
| X8 | Cada sección y página con dirección y título propios | `document.title` y la dirección cambian al cambiar de sección o página |
| X9 | Tareas típicas en pocos pasos | 6 tareas automatizadas (encontrar un disco, lo mejor del mes de country, próximos de hard rock, artista desde un disco y volver, guardar y verlo en Mi música, filtrar por subgénero), cada una en ≤ 3 toques |

Además, cada cambio de la web se valora con las 10 heurísticas de usabilidad de Nielsen (lista en
`docs/ux-heuristicas.md`) y se envían capturas al usuario como información.

### 5. W10 (4-dic-2026): lo que faltaba en Android

El usuario (Pixel 9): «¿cómo se vuelve al inicio?, ¿cómo se limpian los filtros?, ¿qué significan las etiquetas y los
iconos?, hay discos al azar y faltan los importantes». La revisión de W9 se hizo solo en tamaño iPhone y con medidas
propias, no con personas.

| ID | Requisito | Comprobación automática (Pixel 9, 412 × 923) |
|---|---|---|
| X10 | El logo lleva al inicio | desde «Lo mejor» con un filtro, tocar el logo deja Novedades, sin filtros y arriba |
| X11 | «Quitar filtros» a la vista | con un solo filtro, el botón está entero en pantalla y lo quita todo |
| X12 | Leyenda de las marcas | «¿Qué significan las marcas?» abre la explicación de nota, puntos, Destacado, Directo y Mi lista (sin errores de accesibilidad) |
| X13 | Probado en Android | sin desplazamiento lateral, barra de secciones abajo, primer disco a ≤ 40 % del alto |
| X14 | Encabezado de la semana veraz | «Esta semana» solo si es la de hoy; con el reloj dos semanas después dice «Semana del …» |
| R42 | Los conocidos primero | puntos de más a menos; los de 1–2 puntos plegados tras un botón que los despliega |

---

# Detalle de artista: análisis completo (N9.82, 13-dic-2026)

**Cómo se midió (13-dic).** «Medido» = Playwright/Chromium contra `site/` servido en local con los datos reales de la rama `datos` y `python -m scraper.web` (8.240 ficheros `site/data/artistas/*.json`), en móvil 412 px (táctil, escala 2,6) y escritorio 1280 px, 8 casos: típico (Deerhoof, 48 discos), 100 discos y 2 homónimos (Merzbow), 2 homónimos (Worm), un solo disco (Spooky Eyes), sin MBID (ZZ Top), con acentos (Låpsley), nombre que no existe y muchos discos nuestros (undersaken, 99). Capturas en el scratchpad de la sesión y `docs/capturas/` (no se suben). «Código» = leído en `site/app.js` (`pintarArtista`, `htmlDiscografia`, `resumenArtista`, `lineaOrigen`). «Capturas de referencia» = `docs/referencias/allmusic|aoty|rym` y `docs/estado-del-arte/nmt|pitchfork|…`, ya descritas en este documento (secciones F, G y «Revisión captura a captura»); aquí solo se citan. Webs en vivo: **no se abrió ninguna** (AllMusic, AOTY, RYM, Metacritic y Musicboard dan un desafío anti-bots o pantalla de seguridad; no se salta). Pitchfork, AnyDecentMusic, Metacritic y Bandcamp no tienen ficha de artista comparable con discografía y nota (Pitchfork y Metacritic solo listan reseñas del artista; Bandcamp es la tienda del artista, con foto, texto y discos): se comparan por lo ya descrito, **sin medir en vivo**. Lo ya decidido sobre artista está en N9.11, N9.20–N9.23, N9.33–N9.46 (secciones 2.6, F y G); no se repite: solo se corrige o se añade lo medido hoy.

## 1. Lo que hay hoy (medido)

| Medida | Móvil 412 px | Escritorio 1280 px |
|---|---|---|
| Alto de la cabecera (nombre → botón «Escuchar») | 663 px con foto (Deerhoof, el 72 % de la pantalla de 915); 410 px sin foto | 414 px |
| Alto de página | 1.342 (nombre que no existe) – 2.634 (típico) – 6.076 (Merzbow) – 7.332 px (undersaken) | 1.156 – 2.092 – 3.624 – 3.686 px |
| Letra mínima del contenido | 13 px (0 textos por debajo) | igual |
| Desborde horizontal | ninguno en los 8 casos; a 206 px de ancho (reflujo 400 %) tampoco (WCAG 1.4.10) | ninguno |
| Controles táctiles | 10–51 por página; **1 enlace de título < 24 px** en 7 de 8 casos (22 px de alto; WCAG 2.5.8 mínimo 24); **6–17 < 44 px** (recomendación 44) | igual (más enlaces de 22 px) |
| Foco de teclado | contorno visible 2 px en los 14 primeros tabuladores (WCAG 2.4.7 cumple); orden lógico: barra, atrás, estilos, discos, Seguir | igual |
| CLS / LCP | CLS 0–0,049 (Bueno ≤ 0,1); LCP 344–1.108 ms en local | CLS 0,036; LCP 236–984 ms |
| Peticiones al abrir `?artista=` directo, local | 12–37; 6,6–10,5 MB sin comprimir (incluye `discos.json` de 5 MB) | 12–52 |
| Igual, **web publicada** (Deerhoof, móvil) | 11 peticiones, 1,9 MB por la red, 1,7 s: `inicio.json` 402 KB + `2025.json` 630 KB + `2026.json` 713 KB (gzip). El fichero del artista pesa 0,9 KB de mediana | — |
| Título de pestaña | «Deerhoof · Cara A» | igual |
| `h1` | 1 en toda la página (sin comprobar si es la marca); el nombre del artista es `h2` y sale **dos veces** (barra superior y cabecera) | igual |
| Meta para compartir | `<meta description>` sí; `og:title`, `canonical` **no** para el artista (las fichas de disco sí: `d/<id>.html`) | igual |
| Idioma | inglés correcto en los textos medidos (`?lang=en`: «from San Francisco, United States · formed in 1994», «12,111 fans on Deezer»); `lang` y título bien | igual |

## 2. Tabla de elementos frente al estado del arte

Veredictos: **igual** (cubierto como la referencia), **mejor** (por encima), **peor** (existe pero con defecto medido), **falta** (la referencia lo tiene, nosotros no), **descartar** (motivo).

| # | Elemento | Referencias (captura) | Nuestra web (evidencia) | Veredicto |
|---|---|---|---|---|
| 1 | Cabecera: nombre, tipo, origen, formación | AllMusic `36234a9e` (Active / Born), AOTY Details, RYM (Born), NMT `nmt/05` (bandera, «Person from Baltimore») | «de San Francisco, Estados Unidos · formado en 1994» (medido; `ciudad` en 4.086 y `pais` en 7.400 de 8.118 artistas de `data/artistas.json`; `inicio` solo en 5.153) | igual (sin bandera; AllMusic/NMT sí) |
| 2 | Foto del artista | AllMusic foto a todo ancho, NMT avatar redondo 170–190 px, AOTY, RYM | 96 px redonda a la derecha, de Deezer; **medida con datos reales: 7.383 de 8.306 artistas (89 %) la traen** tras `scraper.web`, pero la web **publicada aún no** (sus JSON no llevan `dz`: medido). Sin foto con homónimos (Merzbow, Worm: el código solo la pinta si hay un artista, `dzA`) | peor (foto pequeña; homónimos sin ella aunque el dato ya está por artista) |
| 3 | Cabecera en móvil | AllMusic: foto + 2 líneas de texto + seguir en ~1 pantalla | 663 px con foto: nombre, origen, datos, estilos y **5 casillas de resumen** antes de los discos; la 5.ª («Primer disco conocido») repite lo que la discografía enseña debajo | peor |
| 4 | Nombre dos veces | AllMusic/NMT: una vez | Barra «‹ Deerhoof» + «Deerhoof» grande a 28 px (captura típico móvil/escritorio); además `h2` dos veces y ningún `h1` de página | peor (WCAG 1.3.1/2.4.6) |
| 5 | Seguidores / fans | AllMusic «followed by 28 users», AOTY, RYM | «12.111 fans en Deezer» en la línea de datos, con ayuda; sin red social propia | igual |
| 6 | Seguir | AllMusic «Follow Artist +», NMT «Follow» | «Seguir» + «Compartir» + «Avisar de un error»; el seguir alimenta «Solo de mis artistas» y la portada | mejor (la referencia sigue sin efecto fuera de su cuenta) |
| 7 | Biografía | AllMusic, AOTY, RYM | No existe. Ninguna fuente gratuita fiable por MBID medida (N9.40: Wikidata sin medir aún) | falta, depende de datos (N9.40) |
| 8 | Nota del artista | AOTY «Critic score · N reviews» | «nota media 7,4» = media de nuestros discos; «Mejor valorado … Nota 7,4 · 6 reseñas» | igual |
| 9 | Resumen en casillas | AOTY/RYM: pocos datos clave | Último / mejor valorado / reseñas / listas / primer disco, con N9.11 (casilla fusionada). Dos números de «discos» siguen a la vista: «2 discos» (cabecera) y «Discografía 48» | peor leve (el «2 discos» no dice que son los de Cara A) |
| 10 | Discos nuestros (tarjetas) y discografía | AllMusic/RYM: **una sola lista** con nota y reseñas | Los discos que tenemos salen **dos veces**: en tarjetas «Discos» y, con punto y nota, en «Discografía» (captura típico móvil: Divine Schism y Noble and Godlike aparecen en ambas) | peor (redundante; la cabecera de «Discos» no dice «en Cara A») |
| 11 | Discografía: filas | RYM tabla con portada, año, nº valoraciones, nota; AllMusic `19006ef6` portada, año, título, sello, estrellas | Portada (vacía si no es nuestro: círculo gris), año, título, reseñas, listas, tipo, nota 0–10 | igual (sin sello ni nº de pistas: no hay dato por disco ajeno) |
| 12 | Filtro por tipo con contador | AOTY Type, AllMusic selector `4112dc46`, NMT chips | Chips con contador («Álbumes 22 · EP 14 · Directos 8»); los chips **no marcan estado accesible** (`aria-pressed` = null, medido) | peor leve (APG botón de alternancia) |
| 13 | Orden | AOTY (Release, Critic, User, Popularity), AllMusic | Orden de discografía (4 criterios) **y** otro «Orden» (3 criterios) para las tarjetas, ambos con el mismo rótulo «Orden» (código) | peor (dos controles con el mismo nombre) |
| 14 | Buscar en la discografía | RYM «filter discography» | Cuadro nativo solo con > 12 discos (N9.37); sin resultados deja la lista **vacía y muda** (medido: texto vacío; la región `aria-live` es todo `main`) | peor (sin estado vacío) |
| 15 | Ocultar singles / singles | AOTY | No hay: los datos solo traen Álbum (74.300) y EP (20.316) (medido en `artistas.json`); N9.38 pide los singles | falta, depende de datos (N9.38) |
| 16 | «Mostrar 12 · ver todos» | RYM | «Ver la discografía entera (48)»; con 100 discos pinta 101 filas de golpe (15.594 px de alto en Merzbow) | igual |
| 17 | Artistas parecidos | AOTY círculos, AllMusic Related, NMT | El código está (N9.31) pero **0 de 8.306 artistas** lo traen hoy (falta `data/parecidos_artistas.json`) | falta, depende de datos (N9.31) |
| 18 | Escuchar | AllMusic «Stream or buy», NMT/RYM iconos | Botón «Escuchar sus canciones más populares» a ancho completo que carga el reproductor de Deezer al pulsar (solo si hay `dz`); sin enlaces a MusicBrainz ni a Bandcamp del artista, aunque `discos.json` guarda `enlace_artista_bandcamp` (4.818 de 10.741 artistas) y el MBID existe | peor (falta enlaces externos) |
| 19 | Corregir | AllMusic «Submit Corrections» | «Avisar de un error en este artista» (N9.33), enlace de texto de 15 px de alto en la cuenta del pie | igual (zona táctil pequeña, ver 24) |
| 20 | Compartir / dirección | RYM Share, NMT | `?artista=Nombre` y botón «Compartir». El tipo, el orden y la búsqueda **no** van en la dirección (medido: tras filtrar «Directos» la URL es `?desde=&artista=Deerhoof`, con `desde=` vacío sobrante) | peor leve |
| 21 | Entrada y salida | — | Desde la ficha del disco → artista → «atrás» vuelve a Novedades (medido); la recarga conserva el artista; el foco tras entrar queda en `BODY` (no se mueve al nombre) | peor leve |
| 22 | Foco al filtrar | APG: no perder el foco al actualizar | Al pulsar un chip, `pintar()` rehace toda la lista y el foco cae en `BODY` (medido). Con el buscador se devuelve el foco, con los chips y selectores no | peor (WCAG 2.4.3) |
| 23 | Estados: artista sin datos | AllMusic/AOTY: «no encontrado» | Nombre que no existe → «No albums match these filters. Clear filters» (medido): mensaje de filtros, no de artista | peor |
| 24 | Estados: artista sin MBID | — | ZZ Top (3 discos): cabecera con «3 discos · sello» y tarjetas; **sin origen ni discografía y sin explicarlo** (medido; el 26 % de los discos, 3.426 de 13.013, no tiene `mbid_artistas`, y 2.419 de 10.741 nombres no tienen fichero de artista) | peor (silencio) |
| 25 | Estados: un solo disco / muchos / homónimos | — | Un disco: sin controles (bien, medido). 99–100 discos: buscador y orden aparecen (bien). Homónimos: «2 artistas con este nombre», cada uno con su origen y discos (bien); sin foto ni fans (ver 2) | igual |
| 26 | Estados: cargando / error de red | — | «Cargando…» hasta tener la ficha (N9.46); si falla el fichero del artista, la página sigue con los discos nuestros (código: `.catch(() => null)`); sin mensaje | igual |
| 27 | Nombres raros | — | Acentos (Låpsley), apóstrofos tipográficos, «&» y «,»: bien (medido, Låpsley: foto, 8 discos). **436 ficheros** de artista son colaboraciones tratadas como un artista («Elton John & Brandi Carlile», con 100 discos de discografía; medido): el filtro por nombre no las une con cada integrante | peor, depende de datos (separar artistas) |
| 28 | Límite de discografía | NMT «14 releases» | MusicBrainz se corta a 100 (máximo medido: 100); Merzbow muestra «100» sin avisar de que hay más | peor leve |
| 29 | Acordeones / pestañas | AllMusic 6, RYM pestañas | Una página; decidido descartar (F-15: mediana 6 discos). La medida confirma que no hace falta salvo con ≥ 40 discos (7.332 px) | descartar |
| 30 | «Appears on», créditos, filmografía, reseñas del artista | RYM, AllMusic | Sin dato en ninguna fuente gratuita medida (MusicBrainz sin relaciones en nuestras peticiones) | falta, depende de datos (N9.40) |
| 31 | Seguidores/valoraciones de usuarios propias, «Your rating» | AllMusic, RYM, AOTY | No somos red social; sin cuentas | descartar |
| 32 | Accesibilidad general | WCAG 2.2 AA, APG | Letra ≥ 13 px, contorno de foco, reflujo y tabulación bien (medidos). Contraste: mi script marcó «★ Destacado» y «Directo» a 1,12:1, casi seguro **falso positivo** (insignias sobre la portada, fondo no calculable) — **sin confirmar**; N9.24 ya cubre el contraste. Región `aria-live` = todo `main` (anuncia toda la página al repintar) | peor leve |
| 33 | SEO / compartir | AllMusic/AOTY/RYM: páginas de artista indexables | Solo la aplicación con `?artista=`; título bien, sin `og:*`, sin `canonical`, sin página estática (las fichas de disco sí tienen `d/<id>.html`) | falta |
| 34 | Rendimiento al abrir el enlace de un artista | Core Web Vitals: LCP ≤ 2,5 s | CLS y LCP bien (medidos). Peso: 1,9 MB por la red para ver una página que usa 1 KB propio, por pedir `inicio.json` + dos años de `discos` | peor |

## 3. Datos: qué hay y qué no existe

Medido en `data/artistas.json` (8.118 artistas), `site/data/artistas/` (8.240 ficheros, 8.306 artistas, 64 nombres con homónimos), `data/fama_artistas.json` (`dz` 9.182, `dz_disco` 10.748, `lb` 8.149) y `data/discos.json` (13.013 discos, 10.741 nombres de artista).

| Campo | Cobertura medida | Uso hoy |
|---|---|---|
| Origen: país / ciudad / tipo (persona, grupo) / año de formación | 7.400 / 4.086 / 7.712 / 5.153 de 8.118 | cabecera |
| Discografía (título, año, tipo, secundarios `sec`) | 94.616 filas; 8.109 artistas; mediana 6, máximo 100 | lista |
| Seguidores y foto (Deezer) | 7.383 artistas tras la generación local (89 %); la web publicada aún no los lleva | cabecera, reproductor |
| Oyentes ListenBrainz (`lb`) | 8.149 artistas | solo dentro de los puntos de fama; **no se muestran** |
| Enlace de artista en Bandcamp | 4.818 de 10.741 nombres | **no se muestra** |
| MBID (enlace a MusicBrainz) | 9.587 de 13.013 discos | **no se muestra el enlace** |
| Parecidos | 0 | pendiente (N9.31) |
| Biografía, miembros, «Appears on», créditos, singles, sello por disco ajeno, nota de usuarios por disco ajeno, bandera | no existe en ninguna fuente gratuita medida o no se ha pedido | no se inventan |

## 4. Tareas propuestas SOLO WEB

Sin datos nuevos (cada una con prueba en `site/` + requisito en `data/requisitos.yaml`; esfuerzo en pasos de una sesión):

| # | Qué | Por qué | Cómo se valida | Esfuerzo |
|---|---|---|---|---|
| A1 | Devolver el foco tras repintar la discografía (chips, orden, «Ver la discografía entera») al control pulsado; mover el foco al nombre del artista al entrar | Medido: foco → `BODY` al filtrar (WCAG 2.4.3; APG) | prueba Playwright: tras clic en chip, `document.activeElement` es el chip | 1 **Estado (13-dic): hecha en código (X123); pendiente de comprobar en la web publicada.** |
| A2 | `aria-pressed` en los chips de tipo y estado vacío con aviso («Ninguno coincide con "zzzz"», con botón para limpiar) y anuncio `role="status"` | Medido: chips sin estado, lista vacía muda | `axe` sin errores + prueba del texto vacío | 1 **Estado (13-dic): hecha en código (X124); pendiente de comprobar en la web publicada.** |
| A3 | Estado «artista no encontrado» propio (nombre que no existe) y nota para artista sin MBID («Sin discografía: no lo tenemos identificado en MusicBrainz») | Medido: mensaje de filtros engañoso; ZZ Top mudo | prueba con `?artista=Zzzz` y `?artista=ZZ Top` | 1 **Estado (13-dic): hecha en código (X124); pendiente de comprobar en la web publicada.** |
| A4 | Un solo nombre visible: dejar la barra solo con «‹ Atrás» o con el nombre pequeño y hacer del nombre grande el `h1` de la página | Medido: nombre dos veces, sin `h1` del artista (WCAG 1.3.1, 2.4.6) | prueba: 1 `h1` con el nombre en `?artista=` | 1 **Estado (13-dic): hecha en código (X125); pendiente de comprobar en la web publicada.** |
| A5 | Zonas táctiles: toda la fila de discografía como enlace (≥ 44 px) y el «Avisar de un error» como botón de 44 px | Medido: enlaces de 22 px de alto, 6–17 controles < 44 px | prueba de tamaños (ninguno < 24 px; filas ≥ 44) | 1 **Estado (13-dic): hecha en código (X126); pendiente de comprobar en la web publicada.** |
| A6 | Cabecera móvil más corta: casillas del resumen en dos columnas compactas y quitar «Primer disco conocido» (ya sale en la lista ordenada «Más antiguo»); rotular «2 discos en Cara A» | Medido: 663 px (72 % de pantalla); dos cifras de discos | prueba: cabecera ≤ 480 px en móvil con foto; X67 sigue verde | 1 **Estado (13-dic): hecha en código (X126): cabecera móvil 663 → 475 px; pendiente de comprobar en la web publicada.** |
| A7 | Unificar «Discos» (tarjetas) y «Discografía»: renombrar «Discos» a «En Cara A» y quitar del listado inferior las filas ya mostradas arriba, o dejar solo la lista con portada | Medido: cada disco nuestro sale dos veces; AllMusic/RYM usan una lista | captura antes/después + prueba: ningún id repetido | 2 **Estado (13-dic): hecha en código (X125): el disco nuestro sale como tarjeta o como fila, no en las dos; pendiente de comprobar en la web publicada.** |
| A8 | Un solo control «Orden» claro: renombrar el de las tarjetas («Orden de los discos de Cara A») y asociarlo a su sección | Medido: dos «Orden» iguales | prueba de etiquetas distintas | 1 **Estado (13-dic): hecha en código (X125); pendiente de comprobar en la web publicada.** |
| A9 | Foto y fans también con homónimos (cada artista con su `dz`, que ya viene por artista) | Medido: Merzbow y Worm sin foto aunque el dato existe | prueba con `?artista=Worm`: foto en cada bloque | 1 **Estado (13-dic): hecha en código (X127); pendiente de comprobar en la web publicada.** |
| A10 | Enlaces externos del artista: MusicBrainz (por `mbid`) y Bandcamp (cuando exista) junto a «Compartir» | Dato ya guardado; AllMusic/RYM enlazan fuentes; sin esto no se puede comprobar el dato | prueba: enlace con `rel=noopener` y destino correcto | 1 **Estado (13-dic): MusicBrainz hecha en código (X127); Bandcamp solo sale cuando el dato llegue a site/data/artistas (hoy no está); pendiente de comprobar en la web publicada.** |
| A11 | Tipo, orden y búsqueda de la discografía en la dirección (`?dtipo=&dorden=&dq=`), sin el `desde=` vacío | Medido: URL ensucia y el filtro no se comparte ni sobrevive a la recarga | prueba de recarga con filtro | 1 **Estado (13-dic): hecha en código (X128); pendiente de comprobar en la web publicada.** |
| A12 | Aviso «Mostrando 100: MusicBrainz limita; ver el resto» con enlace a MusicBrainz | Medido: tope de 100 sin avisar | prueba con Merzbow | 1 **Estado (13-dic): hecha en código (X127); pendiente de comprobar en la web publicada.** |
| A13 | Escritorio: ancho máximo del contenido y cabecera a dos columnas (foto y datos a un lado, resumen a otro), nota y año cerca del título | Medido en captura: contenido a 1.248 px de ancho; discografía a todo el ancho **sin medir** | capturas 1280 px + requisitos de la fase W | 2 **Estado (13-dic): hecha en código (X129); pendiente de comprobar en la web publicada.** |
| A14 | Presupuesto de rendimiento del artista: LCP ≤ 2,5 s y ≤ 1,2 MB en la publicada al abrir `?artista=` | Medido: 1,9 MB | `rendimiento.cjs` con caso de artista | 1 **Estado (13-dic): presupuesto escrito y medida añadida (X129); con B2 mide 214 KB y LCP 0,8 s en local (límite nuevo `artista_directo_kb_max: 260`); pendiente de comprobar en la web publicada.** |
| A15 | Verificar el contraste de «★ Destacado» y «Directo» sobre la portada con axe real (no mi cálculo) | Posible falso positivo 1,12:1, sin confirmar | axe-core sobre `?artista=Deerhoof` y `?artista=Merzbow` | 1 **Estado (13-dic): hecha (X130): axe sin fallos; el 1,12:1 era falso positivo, el fallo real era el contador del chip activo (arreglado); pendiente de comprobar en la web publicada.** |
| A16 | `region aria-live` solo en el contador de resultados, no en todo `main` | Cada repintado anuncia la página entera | prueba de DOM: `main` sin `aria-live` | 1 **Estado (13-dic): hecha en código (X123); pendiente de comprobar en la web publicada.** |

Dependen de datos o del generador (no solo de la web):

| # | Qué | Depende de | Cómo se valida | Esfuerzo |
|---|---|---|---|---|
| B1 | Página estática por artista `a/<clave>.html` con título, `og:*` y `canonical`, como las fichas de disco | `scraper/web.py` (generador), 10.642 ficheros pequeños (11,9 MB en total; 1,1 KB de media) | `og:title` y `canonical` presentes; prueba en `tests/` | 2 **Estado (13-dic): hecha en código (X140, `tests/test_web_artista.py`); `canonical` y `og:image` solo con `URL_WEB` (lo pone `semanal.yml`). La página lleva la lista de discos en el HTML y pasa a `?artista=` con JavaScript (sin `meta refresh`, para que quien rastrea vea el contenido). No hay `sitemap.xml` (sin hacer); los botones «Compartir» siguen compartiendo `?artista=`. Pendiente de comprobar en la web publicada.** |
| B2 | Abrir un artista directo sin pedir `inicio.json` ni dos años de discos: un fichero por artista con sus discos nuestros (los `discos` ya están en `site/data/artistas/<clave>.json` solo como ids) | `scraper/web.py` | publicada: ≤ 150 KB al abrir `?artista=` | 3 **Estado (13-dic): hecha en código (X140). Cada `artistas/<clave>.json` lleva `d` (sus discos en el formato del índice; también los 2.402 artistas sin ficha de MusicBrainz, ahora con fichero) y hay `data/base.json` (el inicio sin discos, 27 KB, 7 KB comprimido). `?artista=` pide solo `base.json` + el fichero (3 KB) y baja `inicio.json` cuando se sale del artista, se abre el panel o se busca. Medido en local con gzip (móvil 4G, CPU ×4 y escritorio): 1.911 KB → 214 KB (−89 %); LCP móvil 1.616 → 792 ms, móvil lento 4.380 → 1.908 ms, tareas largas 170 → 4 ms. NO llega a ≤ 150 KB: de los 214 KB, ~85 son las portadas de la previa de la portada (`index.html` las pide también con `?artista=`), unos 40 las del propio artista y ~54 el código; para bajar de 150 hay que dejar de pedir la previa en las páginas de artista (sin hacer: toca la precarga de F1/F3). Un nombre que no existe sigue bajando todo (1,8 MB). Pendiente de comprobar en la web publicada.** |
| B3 | Separar colaboraciones («A & B») en artistas, para que «Elton John» reúna sus discos | Datos de MusicBrainz por MBID (436 ficheros afectados) | prueba con 3 casos de colaboración | 3 |
| B4 | Mostrar parecidos, foto y fans en la publicada | N9.31, N9.35 y N9.39 (publicación con datos) | `python -m scraper.verificacion` | ya apuntadas |
| B5 | Biografía y singles | N9.40 y N9.38 | ya apuntadas | ya apuntadas |

**Lo que no se pudo medir.** Las webs en vivo de AllMusic, AOTY, RYM, Metacritic y Musicboard (bloqueo, no se salta); Pitchfork, AnyDecentMusic y Bandcamp en vivo (sin ficha de artista comparable; solo lo ya descrito); lector de pantalla real (solo árbol de DOM y roles); INP y red lenta del artista (N9.71 ya midió 808 ms y 55 KB navegando desde dentro de la app; aquí solo la carga directa); contraste con axe (ver A15); LCP con la foto de Deezer en red real (la foto se cargó en 4 de 8 casos con CDN accesible desde el entorno).

## 5. Página del artista frente a AllMusic, RYM, AOTY, Bandcamp, MusicBrainz y Last.fm: matriz y lo hecho (N9.99, 13-dic-2026)

Medido con los datos reales (`site/data/artistas/*.json`, 10.642 ficheros) en móvil 412 y escritorio 1280; capturas antes/después en `docs/capturas/artista/` (no se suben). Webs en vivo: no abiertas (desafío anti-bots de Cloudflare, 403; no se salta); la columna de referencias sale de las capturas y de lo ya descrito arriba. Corrige y completa las secciones 2 y 3.

| Elemento | AllMusic | RYM | AOTY | Bandcamp | MusicBrainz | Last.fm | Cara A ahora (dato) |
|---|---|---|---|---|---|---|---|
| Foto | sí | sí | sí | sí | no | sí | Deezer (89 %); **nuevo:** monograma si no hay o no carga |
| Biografía | sí | sí | sí | texto del artista | anotación | sí | **falta** (no hay dato) |
| Origen | sí | sí | sí | ciudad | área | sí | país/ciudad (7.572 / 4.202 de 8.306); **nuevo:** el lugar enlaza al mapa; si no hay, lo dice |
| Años activos | «Active» | sí | sí | — | inicio y fin | sí | **nuevo:** formado (grupo) / nacimiento (persona) y «discografía conocida 1995–2026 · N»; fin: **falta** |
| Géneros | sí | sí | sí | etiquetas | etiquetas | etiquetas | estilos de nuestra taxonomía (de sus discos en Cara A) |
| Discografía por tipo/año | sí | sí | sí | sí | sí | sí | chips por tipo, orden, buscador, nota; **nuevo:** línea de tiempo por año y títulos ajenos con enlace a su ficha de MusicBrainz |
| Notas por disco | estrellas | nota | nota | — | — | — | nota y reseñas de los discos que tenemos |
| Próximos | — | — | sí | sí | — | — | sección «Próximos» + **nuevo:** casilla «Próximo disco» en el resumen |
| Parecidos | sí | sí | sí | — | — | sí | código listo; **sin dato** (0 artistas) |
| Fans / oyentes | seguidores | seguidores | seguidores | seguidores | — | oyentes | fans de Deezer (7.383); oyentes ListenBrainz guardados pero no volcados |
| Enlaces | — | — | — | — | — | — | MusicBrainz, Bandcamp (cuando llegue el dato), Deezer, **nuevo:** búsquedas en AllMusic, RYM, AOTY y Last.fm (las abre la persona) |
| Miembros / colaboraciones | sí | sí | — | — | sí | — | **falta** (no hay dato) |
| Mapa | — | — | — | — | — | — | solo enlace de búsqueda (sin coordenadas; no se inventa un mapa) |
| Estadísticas | — | sí | sí | — | — | sí | nota media, reseñas, listas, lanzamientos por año |

**Estados (sin vacíos ni roturas).** Antes de llegar la ficha: relleno donde irá el origen (sin saltos). Sin origen ni año: lo dice. Sin ficha en MusicBrainz (p. ej. Pretenders): lo explica, enlaza a buscarlo y enseña sus discos con monograma. Fichero que no llega por falta de red: aviso propio con «Reintentar» (antes decía «sin MusicBrainz», falso). Ya no queda un « ·» colgando en el móvil cuando se oculta el sello. Requisitos X250–X253 (fase W25); prueba en `tests/e2e/web.mjs`. Rendimiento medido (artista directo, gzip, 5 pasadas): 123 → 126 KB, LCP 332 → 340 ms móvil, cabecera móvil 475 px sin cambio.

**Tareas de datos (no se pueden hacer solo con la web).**
- `fin` (año de disolución o muerte) y `genero` de MusicBrainz por artista → «años activos» completos y estilos propios del artista.
- `miembros: [{n, mbid, inicio, fin}]` y `colaboraciones: [{n, mbid}]` por artista (relaciones de MusicBrainz) → bloques «Miembros» y «También en».
- `bio` (de Wikidata/Wikipedia por MBID, con enlace de crédito) → biografía.
- `lb` (oyentes ListenBrainz) y `bandcamp` volcados a `site/data/artistas/<clave>.json`.
- Conciliar nombres: «Pretenders» no tiene MBID aunque existe «The Pretenders» (el 26 % de los discos no tiene `mbid_artistas`).
- `parecidos` (N9.31) y un índice de artistas `artistas/indice.json` [{n, k, d (discos en Cara A), p (país), fans}] por letra para un listado A–Z (hoy el único listado de artistas es el buscador y «Mi música»).

**No hecho.** Bandera del país (no se pinta bien en Windows), listado A–Z de artistas (sin índice de datos), miembros, biografía, mapa con coordenadas.

## 6. Datos de artista que consume la web (N9.100, 13-dic-2026) — estado: HECHO en los datos (`scraper/artistas.py`), falta que `web.py` los copie y la web los pinte

Todo sale de **la misma ficha de MusicBrainz** (una petición por artista, ahora con `inc=genres+tags+url-rels+artist-rels`; las fichas viejas se recargan escalonadas, 1.000 por ejecución, `wd_visto` = 2) y de APIs oficiales por lotes. Los campos nuevos van **dentro de `origen`** de `data/artistas.json[mbid]`, así `web.py` (que ya hace `{"mbid": m, **origen}`) los copia a `site/data/artistas/<clave>.json` sin tocar nada. Lo que la fuente no sabe, no se pone.

| Campo (en `origen`) | Qué es | Fuente / límite |
|---|---|---|
| `fin` | año de fin (grupo disuelto, persona fallecida); `disuelto: true` si MusicBrainz dice «terminado» sin año | `life-span` |
| `genero[]` | hasta 3 ids de subgénero de `data/taxonomia.yaml` (los géneros de MusicBrainz traducidos con `mapear.por_palabras`; lo que no encaja se descarta: taxonomía cerrada) | `genres` (`artistas.genero_max`) |
| `miembros[]` | `{m: mbid, n: nombre, d: año entrada, h: año salida}`; los actuales (sin `h`) primero; varias etapas se funden | `member of band`, dirección «backward» (`max_miembros: 30`) |
| `miembro_de[]` | igual, para una persona: los grupos a los que pertenece (cada uno se puede abrir si está en la web) | `member of band`, «forward» |
| `colaboraciones[]` | `{m, n, d, h}` | `collaboration` (`max_colaboraciones: 20`) |
| `bio`, `bio_url` | biografía corta (≤ 600 caracteres, corte en frase) y enlace a Wikipedia; la web debe rotular «Wikipedia» (CC BY-SA) | Wikidata `wbgetentities` (50 ids por llamada) → Wikipedia `extracts` (20 títulos por llamada), API oficial, sin HTML; `data/cache/bio_artistas.json` (≈ 160 + 400 llamadas por 8.000 artistas, una vez; reintento 30 días si no hay artículo, refresco 180) |
| `lb` | oyentes del artista en ListenBrainz (ya estaba en `fama_artistas.json`) | volcado, sin peticiones |
| `bandcamp` | enlace del artista en Bandcamp (el que ya guardó `recoger`) | volcado, sin peticiones |
| `alias[]` | nombres con que aparece el artista en discos sin MBID («Pretenders» → «The Pretenders»; sin «The», sin acentos, «&» = «and»); con dos candidatos no se adivina | `artistas.conciliar_nombres`. **La web debe unir esos discos al artista** por este nombre |

- **`data/artistas_indice.json`** (la web lo copia a `site/data/artistas/indice.json`): `{v: 1, a: [[nombre, nº de discos en Cara A]]}`, A–Z sin acentos; solo nombre y cuenta (≈ 10.700 nombres: unos 45 KB comprimidos, < 200 KB).
- **`parecidos`**: `parecidos_artistas()` ya se llama desde la fase (T-A2) con su tope `maximo: 9000`; `web.py` ya lo vuelca (solo los que están en la web).
- **Créditos del disco** (productor, ingeniero, mezcla, músicos con instrumento…): `disco.creditos[] = {r: rol de MusicBrainz, n, m: mbid, a: [instrumento]}` (roles en `musicbrainz.ROLES_CREDITOS`; la web puede traducirlos con ese mismo diccionario). Salen de la **misma llamada** de sellos/pistas (`release?release-group=…&inc=…+artist-rels`): 0 llamadas nuevas por disco; los discos ya completados antes lo piden una vez, con tope `recoger.creditos_por_ejecucion: 300` por carga. `[]` = consultado y sin créditos.
- Llamadas: no suben por artista ni por disco (una ficha y una página de discografía por artista; una llamada de «releases» por disco). Pruebas: `tests/test_artistas_datos.py`, `tests/test_artistas.py::test_n9100_*`.

<!-- fin N9.82 -->


# Fluidez y arquitectura de la web: análisis desde cero (N9.91, 13-dic-2026)

Queja del usuario (la ve en su móvil con 5G y WiFi): la web «no es fluida»; parpadea al recargar y al navegar, y en los listados las portadas tardan si se avanza rápido.
Esta sección **corrige y sustituye** lo dicho en «Rendimiento de carga y navegación (N9.71)» donde no coincide con lo medido hoy. Cada cifra lleva **medido** (con cómo) o **sin medir**.

## 0. Resumen en diez líneas

1. **La previa de `index.html` publicada está rota** (hallazgo principal, medido): sus portadas y su precarga llevan `src="dz:<id>"`, una dirección compacta que ningún navegador entiende. Por eso, en cada carga y recarga se ven seis discos grises con el icono de «imagen rota» hasta que llegan los datos (1,9–2,4 s en 4G), y la precarga de las dos primeras portadas **nunca se hace**. Causa: `python -m scraper.web --previa` (lo ejecutan `publicar.yml` y `semanal.yml`) lee `site/data/discos.json`, que lleva las portadas compactadas, y escribe esas direcciones tal cual en `index.html` (`scraper/web.py`, `regenerar_previa`).
2. **El parpadeo de la recarga y de «Atrás» no lo ve el CLS** (0,037–0,056): lo causan (a) esa previa rota que se vuelve a pintar y (b) que cada pantalla se rehace con `innerHTML`; cada vez que se vuelve a la lista con «Atrás» se **crean 151 imágenes nuevas** (y al ir a un artista se quitan las 151 anteriores; medido), que se decodifican de una en una.
3. **Con scroll rápido** (8 deslizamientos de 1.000 px en 0,9 s) **las 6 portadas que quedan a la vista siguen sin pintar a los 250 ms en todos los perfiles**, y en 3G-rápida siguen sin pintar a los 6 s (medido). Chrome pide **todas** las portadas por las que pasas (36–46 peticiones, 2,2–2,6 MB) y el **83–87 % acaba fuera de pantalla**; las visibles hacen cola detrás.
4. La ficha pide al abrir **otra** portada (la de 250 px) en lugar de reutilizar la de 500 px que ya bajó el listado, así que sale un disco gris y la imagen entra pintándose de arriba abajo (medido en fotogramas).
5. El JavaScript no es el cuello de botella: construir la lista y filtrar 7.125 discos cuesta 26–53 ms con la CPU ×4 y el filtro ≈ 0 ms (medido). Un Web Worker o un framework no arreglan nada de esto.
6. Lo que sí pesa antes del primer pintado real: la cadena HTML → `app.js` → `inicio.json` (412 KB comprimidos) en serie; con 3G-rápida el listado real tarda 5,8 s (medido).
7. Cinco arreglos pequeños y sin dependencias cubren casi todo: previa válida, cargador de portadas propio, primera pantalla completa en el HTML, DOM estable entre pantallas y portada de ficha reutilizada (sección 7).
8. Con **solo** arreglar la previa (probado en el navegador sobre la web publicada), el LCP baja de 2,74 s a 0,58 s en 4G y de 8,06 s a 1,98 s en 3G-rápida (medido, una ejecución cada uno).
9. Hace falta una **medida automática de fluidez por fotogramas** que hoy no existe (`rendimiento.cjs` mide tiempos, no destellos): se diseña en la sección 8 con los fotogramas que ya se graban en Chromium sin vídeo.
10. No encajan con este sitio: frameworks de DOM virtual, Astro/Qwik, speculation rules (no hay navegación entre páginas), Web Workers y virtualización completa (sección 6).

## 1. Cómo se midió y qué límites tiene

- Web **publicada** (`https://estebancobo-dot.github.io/novedades-discos/`, commit de `main` del 12-dic y datos del 11-dic) con Playwright y Chromium 158 en modo móvil: 412 px de ancho, densidad de píxeles 2,625, toque táctil. Sin Chrome real de móvil (ver sección 9).
- Perfiles: **libre** (sin limitar), **4G** (CPU ×4, 9 Mbit/s, 170 ms) y **3G-rápida** (CPU ×4, 1,6 Mbit/s, 150 ms). El mismo estrangulamiento de red que `rendimiento.cjs` (4G) y el «Slow 4G» de Lighthouse (3G-rápida).
- Fotogramas: `Page.startScreencast` de Chromium (un JPEG cada vez que cambia la pantalla, con su marca de tiempo) y comparación en Python (PIL/numpy) a 103×215 px. Un «destello» es un fotograma que cambia más del 8 % de los píxeles respecto al anterior y cuyo siguiente vuelve a parecerse al anterior (A→B→A). Ordené por marca de tiempo.
- Dentro de la página: `PerformanceObserver` de LCP, CLS, long tasks, **Long Animation Frames**, Event Timing (clics de ≥ 16 ms, lo que alimenta INP) y un `MutationObserver` que cuenta imágenes quitadas y añadidas; un bucle con `requestAnimationFrame` anota tarjetas, portadas visibles y portadas visibles sin pintar.
- Cada celda de la tabla es **una ejecución** (el ruido entre ejecuciones es de ±10–15 % en tiempos de red, sin medir con más repeticiones). Los scripts usados (`medir.cjs`, `d2.cjs`, `proto.cjs`, `analiza.py`, `hoja.py`) y las hojas de fotogramas están en `docs/capturas/n9.91/` (carpeta ignorada por git: se reescriben desde la descripción de la sección 8).
- Importante: la red de pruebas pasa por un proxy que fuerza HTTP/1.1 (6 conexiones por servidor); en un móvil real con HTTP/2 las descargas se reparten el ancho de banda y las portadas visibles tardarían **más**, no menos, detrás de las de relleno.

## 2. Correcciones a N9.71–N9.78

| Lo que decía N9.71–N9.78 | Lo medido hoy | Efecto en las tareas |
|---|---|---|
| «CLS 0,075 es el parpadeo que ves» | CLS 0,037 (4G, 3G) y 0,056 (4G, español). El parpadeo real **no cuenta en el CLS**: son imágenes que se rehacen y una previa rota | N9.73 «CLS = 0» no basta: el criterio debe ser por fotogramas (sección 8) |
| «La previa se tira y se pintan 7 + 158 tarjetas» | Cierto (6 → 7 → 158 en 80–250 ms, medido con el bucle de `requestAnimationFrame`); pero la previa **ni siquiera tiene portadas válidas** | N9.73 debe empezar por arreglar la previa |
| «La espera de 600 ms retrasa `inicio.json`» | `inicio.json` empieza a los 632 ms (4G), justo cuando termina `app.js` (532 ms) + ejecución; la espera de 600 ms se resuelve al instante porque las imágenes rotas disparan `error`. El retraso real es la **cadena en serie** HTML → `app.js` → `inicio.json` | Precargar `inicio.json` en `<head>` (medido: listo 1.937 → 1.663 ms en 4G, −14 %, una ejecución) |
| «Recarga con caché: 13 peticiones y 0 KB = todas revalidan» | Son **aciertos de la caché HTTP** (`fromDiskCache`, cabecera de GitHub Pages `cache-control: max-age=600`), no revalidaciones. Pasados 10 min sí revalidan (sin medir) | N9.74 «recarga ≤ 0,3 s» ya se cumple dentro de esos 10 min (LCP 0,27–0,44 s medido); falta medir la recarga pasados los 10 min |
| «Service worker red primero: no acelera nada» | Sigue siendo cierto para `index.html`, `app.js`, `styles.css` y datos; solo textos (`i18n`), iconos y manifiesto van ya con «stale-while-revalidate» (`sw.js` v11) | Sin cambios |
| «Frameworks: sin decidir» | Decidido: **no** (sección 6) | Cerrar la duda en N9.71 |
| N9.75 «el primer toque descarga el año (722 KB)» | Hoy solo con conexión rápida y 1,5 s después (código leído); no se midió el efecto con scroll en 3G | Sin cambios |
| «Ficha: la portada pequeña (ya bajada en el listado) sale al instante» (comentario de `portadaHTML`) | **No es cierto**: el listado baja la versión de 500 px (por `srcset`) y la ficha pide la de 250 px: otra petición | Tarea F5 (sección 8) |

## 3. Medidas

### 3.1 Carga en frío, recarga y navegación (medido, perfiles de la sección 1)

| Perfil | FCP | LCP | CLS | TBT | LoAF máx. | KB | Peticiones | Listado real (158 tarjetas) |
|---|---|---|---|---|---|---|---|---|
| Libre, carga en frío | 124 ms | 328 ms | 0 | 0 | 62 ms | 1.961 | 16 | 0,29 s |
| 4G, carga en frío (navegador en inglés) | 636 ms | **3.020 ms** | 0,037 | 372 ms | 301 ms | 1.762 | 13 | 2,55 s |
| 4G, carga en frío (navegador en español) | 700 ms | **2.432 ms** | 0,056 | 164 ms | — | 1.762 | 13 | 2,08 s |
| 3G-rápida, carga en frío | 680 ms | **8.224 ms** | 0,037 | 256 ms | 438 ms | 926 | 13 | 5,80 s |
| Recarga (todos los perfiles, caché de 10 min) | 144–172 ms | 272–436 ms | 0 | 42–64 ms | 104 ms | 0 | 13–16 | 0,25–0,45 s |

Navegación Inicio → ficha → atrás → ficha → artista → atrás (4G y 3G-rápida):
- Clics medidos con Event Timing: 64–192 ms cada uno (el de 192 ms es el segundo abrir ficha). Está en la zona «buena» de INP (≤ 200 ms) **con la CPU ×4**.
- Long Animation Frames: 105–206 ms por acción (de ellos 55–100 ms bloqueantes); TBT de las cuatro acciones: 435–497 ms.
- **«Atrás» rehace la lista**: 7 tarjetas y luego 158; al volver de la ficha se **quitan 151 imágenes y se crean 151**, al ir al artista se quitan otras 151 y al volver de él se crean 151 (medido con `MutationObserver`).
- Sin limitar la CPU se ve el destello: al volver del artista a la lista, 27 % de los píxeles cambian de golpe dos veces (cubiertas → discos grises → cubiertas), 2 destellos A→B→A (hoja `h_libre_aba.png`). Con CPU ×4 no se detectó A→B→A pero la lista se redibuja igual (50–150 ms de LoAF).

### 3.2 Lo que se ve fotograma a fotograma en la carga (hojas `hoja_g4_frio.png`, `h_es_frio.png`, `hoja_g4_rec.png`)

1. 0–0,7 s: pantalla en blanco (el index.html y el CSS llegan antes que nada).
2. 0,7–2,0 s (4G, español): cabecera y barra de navegación; **hueco en blanco** donde irán las familias y las fechas; debajo, seis discos grises **con el icono de imagen rota** (`src="dz:…"`, sin petición). Esto es la «previa».
3. ≈ 2,0 s: llegan los datos y **todo se mueve 19 px hacia abajo** (aparecen familias, fechas, subtítulo y «¿Qué significan las marcas?»); la previa se transforma en 7 y luego en 158 tarjetas.
4. 2,2–2,5 s: las portadas entran **de una en una y pintándose de arriba abajo** (JPEG progresivo, `decoding="async"`).
5. En la **recarga**, el primer fotograma es la página anterior completa; ≈ 150 ms después sale la previa gris (47 % de los píxeles cambian) y ≈ 270 ms más tarde vuelven las portadas: **recargar = ver las portadas, perderlas y recuperarlas**.

### 3.3 Portadas y scroll rápido (medido con `d2.cjs`: 8 × `wheel` de 1.000 px cada 110 ms, desde la parte alta de la lista ya cargada)

| Perfil | Visibles sin pintar a 250 ms / 1 s / 3 s / 6 s | Desde que entran hasta que acaban de bajar | Peticiones de portada | MB | Fuera de pantalla al final |
|---|---|---|---|---|---|
| Libre | 6 de 6 / 0 / 0 / 0 | 670–794 ms (se pidieron 350–450 ms **antes** de entrar) | 46 | 2,6 | 40 (87 %) |
| 4G | 6 de 6 / 0 / 0 / 0 | 587–995 ms | 36 | 2,2 | 30 (83 %) |
| 3G-rápida | 6 de 6 / 6 / 6 / **6** | sin terminar a los 6 s: 19 peticiones aún en vuelo | 35 | 1,1 | 17 + 19 sin terminar |

Con un deslizamiento humano más lento (400 px cada 350 ms, 8 pasos, medido en libre y 4G): 0 portadas sin pintar a 250 ms; se piden 1.050–1.750 ms antes de entrar. **El problema solo aparece al «lanzar» el dedo**, justo lo que el usuario dice.

Por qué (código leído y medido): las portadas de la lista son `loading="lazy"` nativo. Chrome empieza a bajar cada una cuando está a 1.250 px (4G) o 2.500 px (conexiones lentas) de la pantalla —cifras de la documentación de Chrome, sin medir aquí— y **no cancela** las que ya empezó. Al lanzar el dedo se disparan decenas de peticiones de portadas por las que se pasa en 100 ms; las que se quedan a la vista hacen cola detrás de ellas.

### 3.4 Tamaño de lo que se pide (medido con `curl` y con las peticiones de Chromium)

- Los 3.734 discos de `inicio.json`: portada en Deezer 2.948 (79 %), propia `img/caa/*.jpg` 396 (11 %; ≈ 36 KB cada una, en GitHub Pages con `max-age=600`), sin portada 297 (8 %), otras 90 (2 %).
- Deezer, mismo disco: 250 px 24,4 KB; 350 px 39,1 KB; 500 px 67,9 KB; 1000 px 188 KB. **El mismo servidor sirve `.webp` cambiando la extensión**: 250 px 14,3 KB (−41 %), 350 px 22,4 KB (−43 %), **500 px 37,0 KB (−46 %)**; AVIF responde 403. Anchos pequeños: 120 px 7,8 KB (jpg) / 4,9 KB (webp). Cabeceras: `cache-control: public, max-age=12960000` (150 días), `access-control-allow-origin: *`, HTTP/2 (curl).
- En pantalla una tarjeta mide 184–189 px CSS; con densidad 2,625 hacen falta 497 px físicos: el `srcset` elige 500 px (medido: `naturalWidth` 189 = 500/2,65). **Pedir 500×500 para 184 px es correcto para un móvil de 2–3× y no es el fallo**; la ganancia está en el formato (webp −46 %) y en no pedir lo que no se ve. Con 350 px webp (22 KB, −67 % frente al jpg de 500) se ve algo más blando en 3×: **sin medir** la calidad.
- `index.html` publicado: 17,6 KB, 5,4 KB comprimido; `app.js` 48 KB; `styles.css` 16 KB; `inicio.json` 412 KB comprimidos / 1,4 MB (GitHub Pages solo ofrece gzip).
- HTTP/2: GitHub Pages y Deezer responden con HTTP/2 (curl). HTTP/3: ninguno lo anuncia (`alt-svc` ausente en curl). Dentro de Chromium el proxy lo baja a HTTP/1.1, **sin medir** en Chrome real.

### 3.5 Coste de JavaScript (medido, CPU ×4, `pintar()` llamado 5 veces)

| Qué | Tiempo |
|---|---|
| Filtrar + construir el HTML y pintar las primeras 7 tarjetas (con 3.734 o 7.125 discos) | 26–53 ms |
| Maquetar tras pintar | 1–11 ms |
| `actualizar()` de «Todas» (158 tarjetas) | 23 ms + 3 ms |
| Filtrar 7.125 discos con `pasa()` | ≈ 0 ms (redondeado) |
| El resto de la lista (145 tarjetas con `insertAdjacentHTML` en el `setTimeout` siguiente) | no medido por separado: LoAF de 150–300 ms con CPU ×4 en esos instantes |

## 4. Cómo está hecha hoy y qué causa cada síntoma

Leído en `site/app.js`, `site/index.html`, `site/sw.js`, `site/styles.css` y `scraper/web.py`.

| Pieza | Cómo funciona | Síntoma que produce | Evidencia |
|---|---|---|---|
| Carga inicial | HTML → CSS + `app.js` (a la vez) → `app.js` pide `i18n` e `inicio.json` → pinta. Sin `preload` de datos | Listado real tarde: 2,1–2,5 s en 4G, 5,8 s en 3G | 3.1, 3.2 |
| Previa estática (`<!-- previa:inicio -->`) | 6 tarjetas escritas por `scraper.web` con portada por `<img src>` + `preload` | **Discos grises con icono roto y precarga inútil**: LCP de 2,4–3,0 s (4G) y 8,2 s (3G); en la recarga, portadas → grises → portadas | 0 y 3.2; el prototipo con la previa válida baja el LCP a 0,58 s / 1,98 s |
| Previa ≠ pantalla final | La previa lleva `<h2>&nbsp;</h2>` y no lleva familias, fechas ni subtítulo | Salto de 19 px y CLS 0,037–0,056 | 3.2 |
| Pintado en dos tiempos | `pintar()` pinta 7 tarjetas, y en `setTimeout(0)` el resto | 6 → 7 → 158 tarjetas: «cambio brusco» | bucle `rAF`, 3.1 |
| Pantallas | Cada vista (Novedades, Mejor, Próximos, Artista, Mi música, filtros) se hace con `main.innerHTML = html` en `pintar*()` | **151 imágenes quitadas y 151 creadas** al volver con «Atrás» de una ficha (y otras 151 al volver del artista); destello al volver | 3.1 |
| Ficha | `<dialog>` modal que se rellena con `innerHTML`; la portada «base» es la de 250 px, la grande la de 600 px; la grande entra con `opacity .25s` cuando carga | Disco gris al abrir; portada que se pinta por franjas | hoja `h_g3_ficha.png` |
| Cabecera | Se esconde con `transform .22s` al bajar y reaparece al subir | Se ve deslizar al cambiar de página; no mueve el contenido | hoja `h_g3_art.png` |
| Portadas de lista | `loading="lazy"` nativo + `decoding="async"` + `srcset` 250/350/500 (4 primeras `eager`+`fetchpriority="high"`) | Con scroll rápido, 6 de 6 sin pintar a 250 ms; 83–87 % de lo pedido no se ve | 3.3 |
| Datos | `inicio.json` 1,4 MB con 3.734 discos; el año (722 KB) tras el primer gesto si hay buena conexión | Peso inicial alto en 3G; compite con las portadas de la previa cuando esta funcione | 3.1, ver prototipo `previa` (la lista real pasa de 5,6 s a 7,4 s en 3G porque las portadas de 500 px compiten con el JSON) |
| Caché | GitHub Pages: `max-age=600` para todo; `sw.js` «red primero» salvo textos e iconos | Recarga dentro de 10 min: instantánea; pasados 10 min: 1 ida y vuelta por archivo (sin medir) | cabeceras `curl`, 3.1 |
| Preload de la previa | `<link rel="preload" as="image" href="dz:…">` | No hace nada | HTML publicado |
| Mejoras ya hechas (se mantienen) | `content-visibility:auto` desde la 3.ª sección; reservas de altura en tarjeta; `fusionar()` reaprovecha nodos de la previa | — | `styles.css` 936–939; `app.js` `fusionar` |

**Una anomalía de proceso:** `site/index.html` en `main` sí lleva URLs completas con `srcset`; la que se publica la regenera `--previa` desde `discos.json` (compactado) y la estropea. Ninguna prueba ni comprobación mira que la previa publicada cargue sus imágenes.

## 5. Comparación con lo que hacen las webs fluidas

Coste de todo lo siguiente: 0 €. «Ganancia» = medida si hay prototipo; si no, **sin medir** y solo estimada.

| Técnica | Encaja con sitio estático sin build y 13.000 discos | Riesgo | Ganancia |
|---|---|---|---|
| **View Transitions same-document** (`document.startViewTransition`) | **Sí**: la web es una sola página; envolver el repintado de ficha/sección/artista en la transición da un fundido sin destello. Soporte: Chrome/Edge, Safari 18+, Firefox reciente (sin medir en el móvil del usuario) | Bajo con `if (document.startViewTransition)` y `prefers-reduced-motion`; con un DOM estable (F4) | Elimina la sensación de «corte». Estimada; sin medir |
| View Transitions entre documentos (MPA) | No: no hay navegación entre páginas (las `d/<id>.html` solo sirven para compartir) | — | — |
| **Speculation rules** / prerender | No: no hay página siguiente; ficha y artista son la misma página | Prerenderizar páginas `d/…` sería trabajo tirado | Ninguna |
| Virtualización de lista | Parcial: **ya** hay `content-visibility:auto` desde la 3.ª sección. Una virtualización por JS exige filas de altura fija y complica el foco, el lector de pantalla y «Atrás» | Alto | Con 158 tarjetas el DOM es de 3.271 elementos (medido): no es el cuello de botella. Con miles de tarjetas **sin medir** |
| **Esqueletos que respetan la maqueta** | **Sí, y es lo que debería ser la previa** (misma cabecera, familias, fechas y tarjetas con altura real) | Nulo | Quita el salto de 19 px y el CLS 0,037–0,056 (estimado) |
| **Blur-up / LQIP / ThumbHash / color dominante** | Sí, como fase 2: 3 bytes de color dominante por disco son 11 KB en `inicio.json` (3.734 discos); ThumbHash ≈ 25 bytes = 93 KB sin comprimir. Calcularlos exige bajar las 13.000 portadas pequeñas en el proceso de datos (no se mide) | Medio (tiempo de la Action; Deezer limita) | Una portada que no ha llegado deja de ser un disco gris: **sin medir**; no resuelve el retraso, solo lo disimula |
| **`fetchpriority` / `preload`** | **Sí**: `fetchpriority="high"` ya está en las 4 primeras y en las dos precargas, que hoy **no funcionan por la previa rota**. Falta precargar `inicio.json` | Nulo | Medido: precargar `inicio.json` y `en.json`: listado real −0,27 s (4G) y −0,55 s (3G), una ejecución |
| **CDN de imágenes / redimensionado** | **Sí**: Deezer ya redimensiona por la dirección y admite `.webp` (medido). Coverart de MusicBrainz admite `front-250`/`-500`. Las 396 propias (`img/caa/*.jpg`, 36 KB) se pueden pasar a webp de 250 px en el proceso de datos | Bajo (formato no documentado de Deezer; hay que validar con una prueba que la dirección `.webp` responde 200) | Medido: **−46 %** de bytes por portada con 500 px webp; −67 % con 350 px webp |
| AVIF | No en Deezer (403, medido) | — | — |
| **App shell + streaming** | Sí en versión mínima: el HTML ya es el «shell»; ponerle dentro **la primera pantalla completa** y un JSON pequeño | Bajo | Estimada: listado real en ≈ 1 s en 4G (hoy 2,1–2,5 s); sin medir |
| Islas / Astro / Qwik (resumabilidad) | No: exigen build y reescribir. El TBT real es de 164–372 ms con CPU ×4: Qwik no ganaría lo bastante | Muy alto | Pequeña |
| **Frameworks con DOM diffing** (Preact + htm, lit-html, Svelte) frente a `innerHTML` | Resolverían «151 imágenes recreadas por «Atrás»», pero **ya existe `fusionar()`** (la «morph» de la previa, ≈ 30 líneas). Generalizarla por `data-id` da lo mismo sin una dependencia nueva ni reescribir 2.000 líneas | Reescribir `app.js` = riesgo alto; vendorizar Preact (≈ 4 KB) es viable pero solo si falla `fusionar()` | Igual que la propia `fusionar()`; sin medir |
| **Web Workers** para filtrar | No: filtrar 7.125 discos ≈ 0 ms (medido); lo caro es maquetar y decodificar | Medio (copiar datos) | Ninguna |
| **IntersectionObserver con margen** (cargador de portadas propio) | **Sí, es la pieza que falta**: pide solo lo que se queda a la vista (espera de 120–150 ms) | Medio: hay que cuidar el foco, `onerror` y el modo sin JS (la previa lleva `src` real) | Medido con prototipo: peticiones de portada 35 → 13 (−63 %), MB 2,2 → 0,95 (−57 %); con webp, 0,76 MB (−66 %), en 4G |
| **bfcache** | Probablemente elegible: no hay `unload`/`beforeunload` (buscado en `app.js` e `index.html`) ni `Cache-Control: no-store`. Playwright lo desactiva: **no se puede medir** aquí | Bajo | Volver a la web desde otra aplicación sería instantáneo; sin medir |

## 6. Qué prototipos se midieron (web publicada, index.html sustituido en el navegador, una ejecución cada celda)

| Variante | 4G: LCP | 4G: listado real | 4G: portadas / MB tras scroll rápido | 3G: LCP | 3G: listado real | 3G: portadas / MB |
|---|---|---|---|---|---|---|
| Publicada hoy | 2.736 ms | 2,36 s | 35 / 2,2 | 8.060 ms | 5,59 s | 35 / 0,6 (sin terminar) |
| Previa con URLs válidas | **576 ms** | 1,94 s | 35 / 2,2 | **1.980 ms** | 7,39 s | 35 / 1,2 |
| + cargador con espera de 150 ms | 584 ms | 1,97 s | **13 / 0,95** | 1.884 ms | 7,29 s | **13 / 0,4** |
| + `.webp` | 564 ms | 1,84 s | 13 / **0,76** | 1.984 ms | 7,49 s | 13 / 0,58 |
| Previa válida + precarga de `inicio.json` y `en.json` | 688 ms | **1,66 s** | 35 / 2,2 | 2.324 ms | **6,84 s** | 35 / 0,45 |

Lecturas honestas:
- Arreglar la previa mejora mucho el LCP pero **en 3G-rápida empeora el listado real** (5,6 → 7,4 s) porque las portadas de 500 px compiten con `inicio.json` por 1,6 Mbit/s. Por eso hace falta **también** que la previa pida portadas pequeñas (250 px webp: 14 KB cada una) y que la primera pantalla no dependa de un JSON de 412 KB (F3).
- El cargador con espera reduce bytes y peticiones pero **no acelera lo visible en 4G**: a 500 ms siguen 5 de 5 sin pintar. Lo que lo acelera es que cada portada pese menos (webp 350 px) y que lo no visto no ocupe la cola. En 3G-rápida, 6 portadas de 68 KB son 408 KB = 2 s de línea; con webp 350 px serían 134 KB = 0,7 s (cálculo, sin medir).
- Una sola ejecución por celda: el ruido puede mover cada cifra de red ±10–15 %.

## 7. Conclusiones

### (a) Causa raíz de cada síntoma

| Síntoma que ve el usuario | Causa raíz | Prueba |
|---|---|---|
| Parpadeo en la **recarga** | La previa estática lleva portadas `dz:` rotas: la página vieja se sustituye por discos grises y 1,5–2 s después vuelven las portadas; además el repintado en dos tiempos (6 → 7 → 158) y el salto de 19 px | 3.2, hoja `hoja_g4_rec.png` |
| Parpadeo en la **navegación** («Atrás», ficha, artista) | `innerHTML` rehace cada pantalla: 151 imágenes quitadas y creadas cada vez que se sale de la lista y se vuelve; la ficha abre con una portada distinta de la ya descargada | 3.1, hojas `h_libre_aba.png` y `h_g3_ficha.png` |
| Portadas que **tardan al avanzar rápido** | `loading="lazy"` nativo: pide todo lo que pasa cerca, no cancela, y las visibles hacen cola; cada portada pesa 68 KB (jpg 500 px) | 3.3, 3.4, prototipo |
| «No es fluida» en general | Suma de lo anterior más tareas largas de 100–300 ms al pintar listas (CPU ×4) y una cadena de carga en serie | 3.1, 3.5 |
| Carga lenta en 3G/móvil flojo | `inicio.json` de 412 KB bloquea el primer pintado real; la previa no ayuda mientras esté rota | 3.1, 3.2 |

El rendimiento de JavaScript **no** es la causa raíz: construir y filtrar cuesta decenas de milisegundos.

### (b) Diseño objetivo (pequeño, sin build ni dependencias)

1. **Previa = primera pantalla de verdad.** `scraper.web` escribe en `index.html` la cabecera, las familias, las fechas y **las 8–12 primeras tarjetas con su texto, nota y portada real** (webp 250 px, `srcset`, `fetchpriority` alto en las 4 primeras), con las mismas medidas que el listado final. `regenerar_previa()` expande `dz:`/`caa:` igual que `expandirPortada()` de `app.js`, y una prueba falla si `index.html` contiene `src="dz:` o `href="dz:`.
2. **Un JSON pequeño para la primera pantalla** (`primera.json`, ≤ 15 KB comprimidos: la semana y los bloques de «Inicio»), con `<link rel="preload" as="fetch">` en `<head>`; el resto (`inicio.json`) baja después, con prioridad baja, y sin repintar lo ya visible.
3. **Un solo pintado y DOM estable.** `app.js` «adopta» el HTML que ya hay (es lo que ya hace `fusionar()` con la previa) y generaliza esa fusión a **todas** las pantallas, por `data-id`: una tarjeta que sigue en la lista conserva su `<img>`. «Atrás» no recrea imágenes; si hace falta, la pantalla anterior se guarda oculta (`hidden`) y se vuelve a mostrar con su scroll.
4. **Cargador de portadas propio** (`IntersectionObserver` con margen de una pantalla y espera de 120–150 ms): fuera de la pantalla no hay `src` (se guarda en `data-src`); lo visible se pide con `fetchpriority="high"`, se `decode()`a y entra con un fundido de 120 ms sobre el color de fondo (o, en la fase 2, el color dominante). Deezer en **webp** de 350 px (`srcset` 250/350/500 con `.webp`) y, si una prueba lo confirma, el resto de fuentes sin cambios. Sin JS, la previa lleva `src` real.
5. **Ficha:** la portada «base» usa **la misma URL que el listado** (ya en la caché del navegador); la grande entra cuando está decodificada, no por franjas.
6. **Transiciones:** `document.startViewTransition` alrededor del repintado de sección, ficha y artista (fundido ≤ 150 ms; sin él si `prefers-reduced-motion` o el navegador no lo soporta).
7. **Caché del shell:** «stale-while-revalidate» en `sw.js` para `index.html`, `app.js`, `styles.css` y primera pantalla (versión por contenido, ya que GitHub Pages no deja cambiar cabeceras).

Lo que **no** se propone: frameworks, Astro/Qwik, Web Workers, virtualización completa, speculation rules.

### (c) Tareas propuestas

Se numeran F1–F9 porque `data/tareas.yaml` es de otra mano; al apuntarlas pasan a N9.92 en adelante. Todas se validan con **F2** (la medida de fluidez) y con las pruebas de `web.mjs`.

| Id | Qué | Por qué | Cómo se valida (medida automática) | Esfuerzo | Depende de |
|---|---|---|---|---|---|
| **F1** | Arreglar `regenerar_previa()` para que escriba URLs completas y `srcset` (y la precarga) y que una prueba rechace `dz:`/`caa:` en `index.html`; añadir a `scraper.verificacion` la comprobación en la **web publicada** | Es la causa del parpadeo de la recarga y del LCP de 2,4–8,2 s; el arreglo mide 2,7 → 0,58 s en 4G | Prueba Python (`dz:` no aparece); en F2: LCP ≤ 1,0 s en 4G; previa con 0 imágenes rotas | 1 paso | — |
| **F2** | `tests/e2e/fluidez.cjs`: medida por fotogramas (ver abajo) y presupuesto en `data/presupuesto_rendimiento.yaml` | Hoy no hay forma de ver el parpadeo ni las portadas tardías; CLS = 0 no lo capta | Se ejecuta en Pruebas y falla si se supera el presupuesto | 2 pasos | — (hacerla primero: da el «antes») |
| **F3** | Previa con portadas pequeñas (webp 250 px) y `primera.json` + `preload` de datos | 3G: el listado real empeora si la previa pide 500 px; cadena en serie | F2: listado real ≤ 1,5 s en 4G y ≤ 4 s en 3G-rápida; KB iniciales ≤ 200 | 2 pasos | F1, F2 |
| **F4** | `fusionar()` generalizada por `data-id` a todas las pantallas; «Atrás» sin recrear imágenes; un solo pintado | 151 imágenes recreadas cada vez que se vuelve a la lista; 6 → 7 → 158 | F2: imágenes recreadas por transición = 0; destellos A→B→A = 0; saltos de la primera tarjeta ≤ 4 px entre previa y final; LoAF ≤ 100 ms | 3 pasos | F2 |
| **F5** | Ficha: portada base igual a la del listado y entrada decodificada | Disco gris y pintado por franjas | F2: primer fotograma tras el toque con la portada ya pintada ≤ 100 ms (portada en caché) | 1 paso | F2 |
| **F6** | Cargador de portadas con `IntersectionObserver`, espera y webp 350 px para Deezer (con prueba de que `.webp` responde 200) | Con scroll rápido 6 de 6 sin pintar a 250 ms y 83–87 % de peticiones perdidas | F2: tras 8 deslizamientos de 1.000 px, ≥ 90 % de portadas visibles pintadas a 1 s en 4G y 100 % a 3 s; ≤ 1 MB descargado en el scroll | 2 pasos | F2 (F3 ayuda) |
| **F7** | View Transitions same-document para sección, ficha y artista | Cortes bruscos al navegar | F2: sin destellos y fotogramas sin huecos > 100 ms en la transición | 1 paso | F4 |
| **F8** | «Stale-while-revalidate» del shell en `sw.js` y versión por contenido | Pasados 10 min de caché, 1 ida y vuelta por archivo en cada recarga | Recarga con caché caducada (simulada) ≤ 0,5 s hasta el primer pintado en 4G | 1 paso | F1 |
| **F9** | (Fase 2, solo si F6 no basta) color dominante por disco en el proceso de datos | Que lo no llegado no sea un disco gris | F2: portadas pintadas con color antes de la imagen, sin saltos | 2 pasos | F6 |

**Relación con las tareas abiertas:** N9.73 (un solo pintado) = F1 + F3 + F4; N9.77 (precarga y transición) = F5 + F7; N9.76 (pintar por trozos) queda cubierta por F4 si el LoAF baja de 100 ms; N9.78 (presupuesto en CI) se amplía con F2 (una sola medida, no dos).

**Diseño de la medida de fluidez por fotogramas (F2)**, sin vídeo ni dependencias nuevas (Chromium de Playwright, `Page.startScreencast` y comparar píxeles en Node con `pngjs` o en la propia página con `canvas`):
1. Escenarios (móvil 412 px, 2,625, CPU ×4, 4G): carga en frío; recarga; Inicio → ficha → atrás → artista → atrás; scroll rápido (8 × 1.000 px en 0,9 s).
2. **Destellos**: fotogramas A→B→A con más del 8 % de píxeles distintos. Presupuesto: 0.
3. **Saltos de maqueta**: desplazamiento vertical de la primera tarjeta entre el primer y el último fotograma de la carga (≤ 4 px) y CLS ≤ 0,01.
4. **Imágenes recreadas** por acción (`MutationObserver`): 0 en «Atrás» y en cambios de filtro.
5. **Pasos de pintado** de `#contenido` (cambios de nº de tarjetas): ≤ 2 entre el primer pintado y el listado real.
6. **Cobertura de portadas** tras el scroll rápido: % de portadas visibles ya pintadas a 250 ms, 1 s y 3 s; KB y peticiones de portada.
7. **LoAF máximo por acción** ≤ 100 ms; clics > 200 ms = 0 (Event Timing).
8. Mediana de 3 ejecuciones; presupuestos relativos al estado actual (los de hoy están en la sección 3) con CPU ×4 para que la variación entre máquinas pese menos. Los fotogramas se guardan como artefactos de la Action, no en git.

### (d) Qué no se pudo medir

- **El móvil real del usuario** (Chrome/Safari reales, GPU, decodificación de imágenes, 5G): todo es Chromium simulado en un servidor. No se pide nada al usuario.
- **HTTP/2 y HTTP/3 dentro del navegador**: el proxy de la sandbox los baja a HTTP/1.1; solo se midió con `curl` que GitHub Pages y Deezer responden con HTTP/2. Con HTTP/2 real, las portadas de relleno compartirían el ancho de banda con las visibles (la cola sería peor, no mejor).
- **bfcache** (Playwright lo desactiva) y **View Transitions** (el soporte real en el móvil del usuario y su efecto sobre los fotogramas): sin medir.
- **Recarga con la caché de 10 minutos caducada**: no se pudo simular sin servidor propio; la estimación (1 ida y vuelta por archivo, 170–300 ms) es un cálculo.
- **Calidad visual** de las portadas en webp 350 px frente al jpg de 500 px en pantallas 3×.
- **Navegador en inglés**: con idioma distinto del español se oculta la cabecera hasta bajar `en.json` (hasta 2,5 s): lo medido en inglés (LCP 3,02 s) lo incluye; qué idioma usa el móvil del usuario es **sin medir**.
- **Variación entre ejecuciones**: una sola ejecución por celda (el ruido de red puede ser ±10–15 %); los prototipos de la sección 6 deben repetirse al implementar cada tarea.
- **DOM con miles de tarjetas** (páginas de «Cargar más» llevadas al límite) y consumo de memoria: sin medir.

### (e) Estado de la implementación (N9.94, 13-dic)

Estado de cada tarea: **hecha en código** = escrita, medida en local y con prueba automática (X131–X137, fase W20); **pendiente de comprobar en la web publicada** = falta Pruebas en verde en GitHub y repetir `node tests/e2e/fluidez.cjs site --url <web> --real` + `python -m scraper.verificacion`. Ninguna se da por `hecha` hasta entonces.

| Tarea | Estado | Qué se hizo (archivo) | Medido antes → después (móvil 412 px, CPU ×4, 4G; `tests/e2e/fluidez.cjs`, mediana de 3, portadas simuladas con red de 9 Mbit/s) |
|---|---|---|---|
| F1 | hecha en código; pendiente de comprobar en la web publicada | `expandir_portada()` en `scraper/web.py`: `regenerar_previa()` escribe direcciones completas; prueba Python (`test_la_previa_de_index_no_lleva_direcciones_abreviadas`), X131 y `fluidez_previa_invalida_max` (también contra la web publicada con `--url`) | direcciones no válidas en la previa 6 → 0; portadas «imagen rota» a la vista 4 → 0; CLS 0,061 → 0 |
| F2 | hecha en código | `tests/e2e/fluidez.cjs` (muestreo por fotograma en la página + MutationObserver + LoAF + Event Timing; sin vídeo ni dependencias), presupuesto `fluidez_*` en `data/presupuesto_rendimiento.yaml`, paso en `pruebas.yml`. Falla con el código anterior (6 límites rotos) y pasa con el nuevo | — |
| F3 | hecha en código (sin `primera.json`, ver abajo) | `<link rel="preload" href="data/inicio.json">` y precarga del idioma en `index.html`; `app.js` ya no espera a las portadas; previa en webp con la misma altura que el listado (línea de estilos y subtítulo de relleno invisible, mismo margen) | salto de la primera tarjeta 38 px → 0; pantalla lista 1.323 → 1.158 ms |
| F4 | hecha en código | `ponerHTML()`/`anadirHTML()` y la piscina de imágenes (`PISCINA_IMG`) en `app.js`: toda pantalla escrita con `main.innerHTML` reutiliza la `<img>` de cada disco (clave id + portada); al cerrar la ficha no se repinta si no cambió nada | imágenes recreadas al cerrar la ficha 154 → 0, al volver de un artista 151 → 0 |
| F5 | hecha en código | la portada «base» de la ficha es la `currentSrc` de la tarjeta (misma petición, `decoding="sync"`); la grande entra tras `decode()` | portada de la ficha pintada tras el toque 276 → 169 ms; fotogramas con disco gris 7 → 0 |
| F6 | hecha en código | cargador con `IntersectionObserver` (banda del 40 % de pantalla, espera de 150 ms, cancela al salir), `data-src`; Deezer en webp 250/350/500 con vuelta a jpg si falla (`portadaFallida`) | scroll rápido: 48 → 23 portadas y 3.088 → 792 KB (−74 %); pintadas a 250 ms 33 → 67 %, a 1 s y 3 s 100 % (con Deezer real y red real: 83 % a 1 s, 100 % a 3 s) |
| F7 | hecha en código; sin medir en el móvil del usuario | `conTransicion()` (sección, artista y «Atrás») con `document.startViewTransition`, fundido de 140 ms; sin soporte, con «menos movimiento» o bajo automatización se hace al instante (X137 prueba las dos vías) | sin medir (la medida automática no ve el fundido) |
| F8 | hecha en código | `sw.js` v13: «stale-while-revalidate» para `index.html`, `app.js`, `styles.css`, textos e iconos; `scraper.web` (`_versionar_shell`) escribe `app.js?v=<hash>` y `styles.css?v=<hash>` en `index.html` para no mezclar versiones | la recarga con caché caducada no se pudo simular (sin medir) |
| F9 | no se hace | tras F6 las portadas visibles se pintan al 100 % a 1 s en la medida estable | — |

Decisiones y límites (honestos):
- **`primera.json` no se hace**: la previa escrita en el propio HTML ya es la primera pantalla y llega antes que cualquier JSON; un fichero aparte añadiría una petición y duplicaría la lógica de `pintar()`. Se precarga `inicio.json` en `<head>` (medido en N9.91: −14 %).
- **webp de 500 px en lugar de 350 px** como mayor tamaño del juego de imágenes: pesa 37 KB (el jpg de 350 px pesaba 39 KB) y no baja la nitidez en pantallas 3×; el de 350 px queda como paso intermedio.
- La medida usa portadas simuladas: es estable, pero un LCP con la red real no sale de ahí (con `--real` en el proxy de la sandbox salió 1,9 s en 4G; el objetivo «LCP ≤ 1 s» queda **sin comprobar** hasta medir la web publicada).
- El cargador espera 150 ms: tras parar el scroll, las portadas llegan ~0,3 s después (antes llegaban todas, pero tarde y con cola); es el precio de no pedir las que se pasan de largo.

### (f) Medido en la web PUBLICADA (13-dic-2026, https://estebancobo-dot.github.io/novedades-discos/)

Tras el último despliegue (N9.94 incluido), con `node tests/e2e/rendimiento.cjs <url>` (CPU y red del perfil; una ejecución) y `node tests/e2e/fluidez.cjs --url <web>` (mediana de 3, portadas simuladas a 9 Mbit/s):

| Acción | Móvil 412 px (CPU ×4, 4G): ms · LCP ms · KB · CLS · tareas largas ms | Móvil lento (CPU ×6, 1,6 Mbit/s): ms · KB · tareas largas | Escritorio 1280 px: ms · LCP · KB · CLS |
|---|---|---|---|
| Carga en frío | 1671 · 760 · 1455 · 0.017 · 129 | 5839 · 620 · 175 | 213 · 144 · 1455 · 0 |
| Primer scroll | 2516 · 760 · 269 · 0.017 · 198 | 2518 · 1120 · 175 | 2513 · 144 · 116 · 0 |
| Abrir ficha | 277 · 760 · 130 · 0.017 · 285 | 399 · 131 · 306 | 89 · 144 · 131 · 0 |
| Abrir artista (desde el listado) | 2630 · 760 · 45 · 0.017 · 353 | 2780 · 30 · 731 | 2531 · 144 · 44 · 0 |
| Recarga en caliente | 393 · 140 · 0 · 0 · 75 | 595 · 0 · 167 | 85 · 60 · 0 · 0 |
| Cambiar filtro | 1707 · 140 · 0 · 0 · 182 | 1747 · 0 · 200 | 1549 · 60 · 0 · 0 |
| Abrir ?artista= directo | 3209 · 2896 · 1956 · 0.014 · 188 | 4543 · 579 · 445 | 435 · 440 · 1989 · 0.106 |

Los «ms» de primer scroll, abrir artista y cambiar filtro incluyen una espera fija del script (2,5 / 2,5 / 1,5 s): no son latencia de la web; valen los KB, el LCP, el CLS y las tareas largas.

Fluidez publicada (`fluidez.cjs --url`, 16 límites de `data/presupuesto_rendimiento.yaml`): **16 de 16 se cumplen** — portadas rotas 0, destellos 0, imágenes recreadas al navegar 0 (carga: 1 de 2), salto de maqueta 0 px, CLS 0, LCP 516 ms (límite 1.500), pasos de pintado 3, portadas pintadas a 250 ms 67 % / a 1 s 100 %, 792 KB en el scroll rápido (límite 1.100), LoAF máximo 135 ms (300), portada de la ficha pintada a los 165 ms (400), clic más lento 48 ms (200). El «LCP ≤ 1 s en 4G» de N9.94 queda comprobado con portadas simuladas (516 ms); con portadas reales desde esta sandbox no es fiable (proxy), así que no se afirma más.

Qué cumple y qué no, frente a lo que pedían N9.73–N9.80 (en el móvil medio salvo que se diga):

| Tarea | Pedía | Medido publicado | Resultado |
|---|---|---|---|
| N9.73 | CLS de la carga = 0 | 0,017 en carga en frío móvil (0 en recarga); fluidez: 0 | **casi**: 0,017 es «bueno» (< 0,1); lo que queda lo mide fluidez.cjs con 0 |
| N9.74 | recarga en caliente LCP ≤ 0,3 s y < 5 peticiones | LCP 140 ms (móvil), 60 ms (escritorio); 11 peticiones, 0 KB | LCP **sí**; las 11 peticiones son comprobaciones condicionales (304) de 0 KB: el límite «< 5» no se cumple en número, sí en coste. **13-dic (N9.95): medido con un servidor que cuenta lo que le llega, una recarga con la caché HTTP fresca (< 10 min) solo llega al servidor 2 veces (`/` y `sw.js`, ambas 304): los datos salen de la caché del navegador; las «11 peticiones» de `rendimiento.cjs` incluyen las servidas de caché. Servir los datos desde el service worker no cambia nada (se probó y se descartó: mismas 2 peticiones). Lo que quedaría es la comprobación tras los 10 min (1 ida y vuelta por archivo): solo se evita con «stale-while-revalidate» de los datos, que enseñaría datos de la visita anterior; no se hace.** |
| N9.75 | primer scroll ≤ 100 KB y ficha ≤ 100 KB en móvil lento | scroll 1.120 KB (móvil lento; 269 en el medio); ficha 131 KB | **no**: el límite de 100 KB no cuenta las portadas, que son lo que más pesa; el límite real de portadas es `fluidez_scroll_kb_max` (792 medido). La ficha pesaba 131 KB. **13-dic (N9.95, en local): la portada grande de la ficha va en webp 600 px (47 KB en vez de 86 KB en jpg, medido contra Deezer) y los vecinos ya no precargan una jpg 250 repetida: ficha 131 → 46–47 KB en móvil medio, lento y escritorio. Pendiente de comprobar en la publicada.** |
| N9.76 | tareas largas ≤ 100 ms por acción en móvil lento | ficha 306, artista 731, filtro 200 | **no** en el móvil lento (CPU ×6); en el medio: ficha 285, artista 353. El JavaScript de la ficha es pequeño; lo largo es maquetar y decodificar. **13-dic (N9.95, perfil de CPU ×4 en local): ninguna tarea pasa de 99 ms con el móvil medio; lo largo es `showModal` (47 ms) y el análisis de los dos JSON de año (2,3 y 2,6 MB, 54 y 90 ms), que se pide tras el primer gesto: ahora en un hueco (`requestIdleCallback`) y no en pleno gesto. Suma de tareas largas en el móvil medio (una sola ejecución, ruido ±30 %): ficha 436 → 271, artista 535 → 283, carga 220 → 114; en el móvil lento 395 → 353 y 811 → 382. Sigue sin cumplirse ≤ 100 ms por acción en el móvil lento.** |
| N9.77 | abrir ficha tras hover ≤ 150 ms | abrir ficha 277 ms (móvil medio), 89 ms (escritorio) | escritorio **sí**; móvil medio 277 ms **no** (tocar no tiene hover) |
| N9.80 | abrir ficha ≤ 150 KB sin bajar el año | 130–131 KB | **sí** (el «puesto del año» en el detalle espera a que la carga regenere `discos.json`: depende de datos) |
| N9.88 (A14) | ?artista= directo ≤ 1,2 MB y LCP ≤ 2,5 s | 1.956 KB y LCP 2.896 ms (móvil medio) | **no** en la publicada (pide el índice entero). **13-dic (N9.95, B2, en local): 214 KB y LCP 0,8 s (móvil medio); se comprobará al publicar.** |
| Escritorio | CLS ?artista= directo | **0,106** (por encima de «bueno» 0,1) | **corregido hoy** (X139): sin pestañas ni atajos de fecha desde el primer pintado, barra de página y ancho de 1.040 px reservados, margen colapsado del «Cargando…» anulado: 0,106 → 0,001 en local; se comprobará en la publicada tras el despliegue |

**N9.74 — resultado (20-dic-2026, `site/sw.js` v17, `tests/e2e/sw.cjs`):** los `data/*.json` se sirven desde la caché del service worker con stale-while-revalidate (se devuelve lo guardado y se revalida detrás con `cache: "no-cache"`; sin nada guardado se espera a la red; solo se guarda un 200, nunca 206/404; una sola clave por archivo aunque cambie `?v=`). Medido con un servidor local que cuenta peticiones: 1.ª lectura con SW → red; 2.ª tras cambiar el servidor → devuelve lo viejo y hace 1 petición de revalidación; 3.ª → lo nuevo; sin conexión → lo guardado; 404 y 206 no se guardan; las cachés de versiones viejas se borran al activar; la primera visita sin SW lee la red igual que antes. **No medido aquí:** el efecto en tiempos reales sobre la web publicada (LCP/recarga pasados los 10 min). Contrapartida aceptada por petición: tras un despliegue de datos, la primera lectura puede enseñar los datos de la visita anterior (la siguiente ya ve lo nuevo).

### (g) N9.96–N9.98 (13-dic-2026): artista directo ligero, sitemap, «Filtros · N» y tareas largas

Medido en local con `rendimiento.cjs` (servidor con gzip, datos reales de la rama `datos`, una ejecución; el ruido de las tareas largas es ±30 %). Antes = `main` antes del cambio; después = con el cambio.

| Medida | Antes | Después |
|---|---|---|
| `?artista=Deerhoof` directo, móvil medio: KB por la red · peticiones · LCP | 242 · 13 · 816 ms | **145** · 9 · 724 ms (objetivo ≤ 150) |
| Igual, móvil lento (CPU ×6, 1,6 Mbit/s) | 242 KB · LCP 1.884 ms | 115 KB · LCP 1.404 ms |
| `?artista=` que no existe, móvil medio | 1.894 KB (prueba aparte; en rendimiento.cjs 578) · 14 peticiones | **91 KB** · 6 peticiones (límite 260) |
| Carga en frío, móvil medio: LCP · CLS · KB | 1.576 ms · 0,043 · 1.535 | 536 ms · 0,017 · 1.438 |
| Tareas largas (suma de lo que pasa de 50 ms), móvil medio: ficha · artista desde listado · cambiar filtro · primer scroll | 246 · 255 · 126 · 154 | **186 · 191 · 52 · 98** |
| Móvil lento: ficha · artista · filtro | 319 · 360 · 179 | 328 · 375 · 174 (sin cambio: es maquetar y decodificar) |

- **N9.96.** Las 6 portadas de la previa de `index.html` (y sus precargas) iban siempre, aunque se abriera un artista (unos 85 KB). Ahora van dentro de un `<template>` (el navegador no descarga lo que hay dentro) y un script en línea las pone en la página solo si la dirección no lleva `?artista=`, filtro ni `#disco=`. Un artista que no existe ya no cae al camino largo (`inicio.json` + todos los años = 1,8 MB): con `base.json` y sin fichero del artista se enseña «no tenemos discos de…» al instante. El límite `artista_directo_kb_max` baja de 260 a **150** y se añade `artista_inexistente_kb_max: 260` (`data/presupuesto_rendimiento.yaml`); `rendimiento.cjs` mide los dos casos. Requisito X141.
- **N9.97.** `scraper/web.py` escribe `site/sitemap.xml` (la portada y las 10.642 páginas `a/<clave>.html`, con `URL_WEB` delante) y `site/robots.txt` con la línea `Sitemap:`. El botón «Compartir» del artista comparte `…/a/<clave>.html` (con título y vista previa propios; ella pasa a `?artista=`). Requisito X142 (prueba: el sitemap lista todas las claves de `site/a/`).
- **N9.98.** El botón de filtros dice «Filtros · 2» (número como texto del propio botón, sin pastilla aparte; sin filtros solo «Filtros»); mide 94 × 44 px a 412 px. Requisito X143.
- **Tareas largas del móvil (pendiente de §(f)).** El JSON de cada año (2,3 y 2,6 MB; `r.json()` = 54 y 90 ms de una tarea) lo lee ahora un Worker y devuelve los discos en trozos de 250; el hilo principal solo los normaliza y mezcla en tareas cortas (sin Worker o si falla, se lee como antes). Resultado: la suma de tareas largas baja (tabla). `showModal` (47 ms) **no se ha trocado**: es el recálculo de estilos al abrir la capa superior de `<dialog>` con el listado detrás, y no se puede dividir; con CPU ×4 sigue por debajo de 100 ms. En el móvil lento (CPU ×6) siguen sin cumplirse ≤ 100 ms por acción.

## 10. «Va peor que antes»: comparación de versiones por fotogramas (N9.91, 13-dic-2026, tarde)

El usuario dice que la web va peor: portadas que tardan y llegan tarde, parpadeo, navegación mala. Las métricas de la sección 3 (LCP, CLS) decían lo contrario, porque **no miraban la espera de cada portada mientras se desplaza**.
Método (**medido**, `perc.cjs` temporal, no guardado): muestreo por fotograma (`requestAnimationFrame`) de «portada visible → pintada» de cada tarjeta, Chromium móvil 412 px, CPU ×4, red 9 Mbit/s con 170 ms (4G) y 400 ms de latencia (alta), portadas servidas con el peso real de Deezer por una red estrangulada igual que la página; 2 pasadas por celda. Versiones: 8-dic (`596a8563a`), 11-dic (`5dc486ca9`), justo antes de N9.94 (`120fa155e`) y la de hoy.

| Escenario (mediana) | 8-dic | 11-dic | antes N9.94 | N9.94 (hoy a mediodía) | con el arreglo |
|---|---|---|---|---|---|
| Desplazamiento normal (1.200 px/s), 4G: espera de portada visible, mediana / p90 | 0 / 0 | 0 / 0 | 0 / 0 | **133 / 400 ms** (15 % del tiempo con portadas sin pintar) | 0 / 0 |
| Igual con 400 ms de latencia | 0 / 0 | 0 / 0 | 0 / 0 | **366 / 385 ms** (31 %; 12 portadas > 300 ms) | 0 / 0 |
| Gesto rápido (fling 6.000 px/s), 400 ms: p90 | 0 | 0 | 450 | 583 (40 % sin pintar) | 282 (13 %) |
| Carga en frío 4G: LCP | 1.572 | 1.472 | 628 | 568 | 540 |
| Volver con «Atrás»: % del tiempo sin pintar | 74 % | 74 % | 74 % | 0 % | 0 % |
| Filtro: mediana de espera | 366 | 366 | 311 | 467 | 313–359 |

**Causa (medida): el cargador de portadas de N9.94 (F6).** Con `loading=lazy` nativo, Chrome pide las portadas ≈ 1.250 px antes de que entren: al desplazarse a ritmo normal ya están pintadas al llegar (espera 0). El cargador propio pedía solo con la portada a 40 % de pantalla (≈ 310 px) y **esperaba 150 ms**: a ritmo normal la portada tarda 100–150 ms en cruzar esa banda y la descarga (170–400 ms de red) empieza cuando ya se ve. Era una mejora de la métrica «peticiones tras un fling» (−63 %) a costa de lo que se ve a ritmo normal. La prueba de N9.94 solo medía el fling y la carga; no el desplazamiento normal.
**Arreglo:** banda del 200 % (≈ 1.560 px, como el nativo) y sin espera; sigue cancelando las descargas de las portadas que quedan fuera de la banda. Coste: el fling baja más KB (1.419 frente a 765 con la banda estrecha; 3.088 antes de N9.94) pero **las 6 portadas visibles están pintadas a los 250 ms (100 %, antes 67 %)**.
**Lo que sí mejoró y se mantiene:** previa válida (LCP 1.572 → 540 ms), «Atrás» sin recrear imágenes (74 % → 0 % del tiempo sin pintar), CLS 0,07 → 0.
**Medido en frío con latencia alta:** las 6 portadas de la previa tardan 518 ms (antes de N9.94: 149 ms) en estar pintadas porque `inicio.json` (412 KB) y el código compiten con ellas por la red; el listado real llega antes (1,3 s frente a 2,0 s). Se deja así (el usuario ve antes la lista completa); no se midió una variante intermedia que dé prioridad a las portadas.
**Service worker (v13):** no se vio mezcla de versiones: la página guardada pide `app.js?v=<hash>` y ese archivo estaba en la caché de su mismo despliegue. Sí había dos fallos reales: `CARCASA` precacheaba `app.js` y `styles.css` **sin** hash, así que `app.js?v=…` no existía en la caché tras instalar (primera visita sin red = web rota), y cada despliegue añadía entradas sin borrar las viejas. v14 precachea con el hash real leído de la página y borra las versiones antiguas del mismo archivo (comprobado: sin red carga 158 tarjetas).
**Lighthouse (LCP 3,7–4,1 s frente a 0,5 s observado):** reproducido aquí con Lighthouse 12.6.1 sobre la web publicada (nota 0,89, LCP 3,7 s; el observado fue 545 ms). Es la simulación de «4G lenta» (1,6 Mbit/s): el LCP simulado **no depende de `app.js` ni de la precarga de `inicio.json`**. Probado en local: con precarga alta, baja, sin precarga, con la petición de datos retrasada hasta la carga de la portada o hasta el evento `load`: todas dan 4,2–4,8 s; y una página **sin JavaScript** (solo la previa de HTML) da 3,9 s. El origen está en el HTML+CSS de la previa (la imagen LCP sale como 44 % «retraso de carga» en la simulación). No se encontró arreglo con cambio mínimo; queda abierto (tarea para quien lo tome: probar a insertar los estilos críticos en línea y medir con Lighthouse en local con `srvdir`).
**`?artista=` con nombre sin letras latinas (p. ej. `@`):** no era una página vacía sino un **bucle infinito** (la pestaña se congelaba): `datosArtista` devolvía `null` sin guardar nada y `pintarArtista` repintaba sin fin esperándolo. Arreglado guardando `null` para la clave vacía.
**Prueba nueva:** `tests/e2e/fluidez.cjs` mide el desplazamiento normal (3 claves en `data/presupuesto_rendimiento.yaml`: % sin pintar ≤ 2, espera máxima ≤ 100 ms, fotogramas en blanco 0). Con el cargador de N9.94 daba 7 % y 194 ms (falla); ahora 0 y 0.
**Sin medir:** Chrome real en un móvil, HTTP/2 con Deezer real, la pasada de recarga con la caché de 10 min caducada.

<!-- fin N9.91 -->

## N9.102-4 Auditoría y rediseño: web (13-dic-2026)

**Qué es esto.** Auditoría de lo que la web descarga, pinta y usa de verdad, y rediseño por pantallas. Es una sección que completa (y no repite) «Rendimiento de carga y navegación» (N9.71), «N9.91» (fotogramas) y las comparaciones por pantalla (N9.53); aquí solo hay lo medido hoy y lo que se propone cambiar. La auditoría (§1–§6) no tocó código; lo hecho después de ella está en §7.

### 1. Cómo se midió y qué límites tiene

- Web **publicada** (`estebancobo-dot.github.io/novedades-discos/`, versión `app.js?v=b6eb15ec`), Chromium con Playwright en modo móvil (412 × 915 px), sin limitar red ni CPU, sin service worker (primera visita). Una ejecución por celda; los kilobytes son los transferidos (comprimidos), no los del fichero.
- Recorrido: cargar → bajar 15.000 px → abrir una ficha → cargar `?artista=` directo → Lo mejor → Próximos → Mi música → volver a Novedades → filtros → buscar «wilco».
- Cobertura de `app.js` con el perfilador de V8 (cobertura precisa por bloques) y de `styles.css` con la cobertura de CSS de Chromium. **Límite:** es cobertura de un solo recorrido móvil; el CSS de pantallas anchas (≥ 900 px), de estados raros (errores, sin conexión) y de la tabla no se ejercitó, así que «sin usar» es un **máximo**, no código muerto demostrado. Para borrar algo hace falta el paso de prueba de la tabla 4.
- **Webs de referencia:** Album of the Year, Rate Your Music y Bandcamp Daily respondieron **403** a una petición normal desde aquí; **no se intentó saltar el bloqueo** (regla del usuario). Se lee solo una (Pitchfork reseñas: 200, 246 KB de HTML sin comprimir, la lista viene en el HTML del servidor, sin JSON aparte). Para estructura de información de AOTY y RYM se usan las capturas y notas ya guardadas (`docs/referencias/aoty`, `rym`; sección N9.53). No hay medida de rendimiento propia de esas tres webs: se dice sin rodeos.

### 2. Lo medido hoy (web publicada, móvil)

| Paso | Peticiones | KB | Nodos DOM / imágenes | Observación |
|---|---|---|---|---|
| Carga del listado | 12 | **713** (`inicio.json` 402, `app.js` 59, CSS 19, 7 portadas 220) | 3.548 / 165 (186 tarjetas, 207 KB de HTML en `main`, página de 15.009 px) | La previa ya lleva portadas válidas (corregido tras N9.91) |
| Bajar 15.000 px | 37 | 597 (30 portadas de Deezer 393 KB, 5 propias 203 KB) | 5.567 / 267 (313 tarjetas) | El DOM **crece sin parar**: nunca se quita nada; una portada externa de `americana-uk.com` pesa 168 KB |
| Abrir ficha | 6 | **14** | +170 nodos | Barato: 4 ficheros de `fichas/<día>.json` de 3-4 KB. Pero baja los de 4 días para un disco |
| Artista (`?artista=`) | 10 | **69** (`base.json` 8, ficha del artista 2) | **485 / 2** | El mejor punto de la web: N9.95 funciona. Las 12 filas de discografía casi no llevan portada |
| Lo mejor | 11 | 80 (9 portadas) | 1.791 / 98 | Pide todo el año de golpe |
| Próximos | 15 | **1.174** | 414 / 16 | **836 KB son una sola portada externa** (`americana-uk.com`) enlazada tal cual, sin redimensionar |
| Mi música (vacía) | 1 | 0 | 303 / 0 | Sin fallo; sin contenido |
| Volver a Novedades | 1 | 15 | 3.548 / 165 | Se rehace el `innerHTML` de 225 KB |
| Abrir filtros | 1 | 0 | +358 nodos, 30 KB de HTML | Se construye al abrir: bien |
| Buscar «wilco» | 0 | 0 | `main` casi vacío (227 caracteres) | **No concluyente**: no se esperó al aviso de «sin resultados»; debe medirse con un caso con resultados |

**Código sin usar (máximos):** `app.js` tiene 189.689 caracteres; en la carga **67 % no se ejecuta** y tras recorrer todas las pantallas **66 %** (la cobertura por bloques cuenta ramas de error, de otros idiomas y de pantallas anchas). `styles.css` ocupa 79.171 caracteres y el recorrido móvil usó **32.374 (41 %)**: queda hasta un 59 % sin usar en móvil, de lo cual una parte es de escritorio. La compresión deja el JS en 59 KB y el CSS en 19 KB: **el peso del código no es el problema** (713 KB de la carga: 56 % es un JSON); el problema es el coste de ejecutar y de mantener 190 KB de JS en un fichero, y el reparto de datos.

### 3. Qué falla de verdad, por orden de importancia

1. **Una sola pantalla, un solo `innerHTML`.** Cada cambio de sección rehace 200 KB de HTML y 160 imágenes (confirma N9.91). Es la causa del parpadeo al volver y de la sensación de «ir peor».
2. **El listado de Novedades es un muro de 15.000 px que no se recicla**: 313 tarjetas y 5.500 nodos tras un scroll, y todos siguen en memoria. Los sitios de referencia paginan o agrupan (AOTY: tarjetas por fecha con «cargar más»; Pitchfork: 12 reseñas por página con enlace «siguiente»).
3. **Datos con forma de «volcado»**: `inicio.json` (402 KB) trae todos los campos de 3.700 discos aunque la tarjeta solo usa ~6; la ficha trae cuatro ficheros por día. Lo que se ve en la primera pantalla (≈ 20 discos) no necesita 402 KB.
4. **Portadas externas sin control**: `americana-uk.com` 836 KB y 168 KB. Ni se redimensionan ni tienen límite de peso; en Próximos eso es el 71 % de los bytes de la pantalla.
5. **El artista y el disco son pobres de información** frente a AOTY/RYM (ver tabla 5): el artista no tiene portadas de su discografía a la vista, ni línea de tiempo, ni nota media por álbum; la ficha no ordena las reseñas por peso ni enseña «a quién le gustó» (créditos y listas, N9.100).
6. **Buscador/filtros**: el panel se construye al abrir (bien) pero no se comprueba el estado vacío ni el tiempo hasta resultado: falta medida.

### 4. Rediseño propuesto (arquitectura)

**Principio: una cáscara fija, pantallas como «vistas con DOM propio» que se conservan, y datos por pantalla con la forma de la pantalla.**

- **Datos.** Tres formas, todas estáticas y escritas por `scraper.web`:
  1. `primera.json` (≈ 15-25 KB): los 24 primeros discos del listado con los 6 campos de la tarjeta; se incrusta **dentro del HTML** (sin petición extra) y la portada va en `<img>` real. Con eso la primera pantalla es completa sin JS.
  2. `indice-<año>.bin/json` por años en columnas (listas paralelas: `[ids], [títulos], [artistas], [fechas], [notas]`) en lugar de un objeto por disco: menos bytes y se lee con `JSON.parse` sin crear 3.700 objetos de golpe.
  3. Fichas por disco (`d/<id>.json`, 2-4 KB) en lugar de por día; la página ya tiene `d/<id>.html` para compartir.
- **Render.** Dividir `app.js` en módulos ES (`lista`, `ficha`, `artista`, `buscador`, `filtros`, `datos`) cargados con `import()` solo cuando se entra en la pantalla; el recorrido de 5 pantallas no usa el 66 %. Sin build (ES modules nativos y `modulepreload`).
- **Pantallas con DOM propio.** `<section data-vista="novedades|mejor|proximos|mia|artista">` hermanas dentro de `main`; se muestra una y las demás quedan con `hidden`, **sin destruir** (la lista conserva scroll, nodos e imágenes). «Atrás» y cambiar de sección dejan de rehacer 160 imágenes. Las que cuestan memoria (Novedades) se acotan con ventana: se quitan las tarjetas fuera de ±3 pantallas y se sustituyen por un hueco de altura conocida.
- **Transición.** `document.startViewTransition` (con respaldo y `prefers-reduced-motion`) para ficha → artista → lista.
- **Imágenes.** Solo desde un conjunto cerrado de hosts (Deezer, CAA, `img/caa`); lo demás se sustituye por una portada propia de 250 px `.webp` generada en el proceso de datos o por un marcador. Carga con `IntersectionObserver` (margen de 1 pantalla) y `fetchpriority` en las 4 primeras (de N9.91). Color dominante de 3 bytes por disco para que la portada pendiente no sea un cuadro gris.
- **Caché.** `sw.js` con «stale-while-revalidate» también para `primera.json` y los índices anuales (con la fecha de datos en el nombre: `indice-2026.<hash>.json`, inmutable con `max-age` largo si el alojamiento lo permite).
- **Rendimiento como puerta.** Un presupuesto en `tests/e2e/fluidez.cjs`: carga ≤ 150 KB hasta la primera pantalla, ≤ 1.500 nodos tras 3 scrolls, ninguna imagen > 120 KB.

### 5. Cambios por pantalla

| Pantalla | Problema medido | Cambio profundo | Prueba |
|---|---|---|---|
| Listado (Novedades) | 713 KB y 3.548 nodos al cargar; 5.567 tras bajar 15.000 px; se rehace 225 KB de HTML al volver | `primera.json` incrustado en el HTML; índice anual en columnas bajo demanda; ventana que quita las tarjetas lejanas; vistas hermanas que no se destruyen | Playwright móvil: carga ≤ 150 KB hasta la primera pantalla; ≤ 1.500 nodos tras 3 scrolls; volver con «Atrás» crea 0 imágenes nuevas (`MutationObserver`) |
| Ficha | 14 KB bien, pero 4 ficheros por día y portada distinta a la del listado | `d/<id>.json` por disco; reutilizar el `<img>` de la tarjeta (transición compartida); bloque de reseñas ordenado por peso; créditos (N9.100) | Abrir ficha: 1 petición JSON ≤ 6 KB, 0 portadas nuevas, `fichas` de otros días no se piden |
| Artista | Bien (69 KB, 485 nodos) pero pobre: sin portadas ni línea de tiempo | Discografía con portada y nota por álbum (miniaturas 96 px `.webp`), orden por año, «mejor valorado» destacado; conservar `base.json` + fichero del artista | `?artista=` ≤ 80 KB y las 12 primeras filas con portada visible; bloque de `web.mjs` que cuente portadas |
| Lo mejor | Pide el año entero; 98 imágenes | Un `top-<año>.json` con solo 50 y paginación «ver más»; esqueleto con las alturas finales | ≤ 40 KB y ≤ 50 imágenes a la primera pintada |
| Próximos | 1.174 KB; 836 KB en una portada externa | Lista de hosts permitidos + portada propia redimensionada; lista por fecha con cabeceras pegajosas | Ninguna petición de imagen > 120 KB; prueba que falla si aparece un host nuevo |
| Mi música | Vacía: sin invitación a actuar; 303 nodos innecesarios | Estado vacío con ejemplos y botón «recuperar copia»; no construir hasta entrar | Entrar vacía: ≤ 100 nodos y texto de ayuda visible |
| Buscador | Resultado sin medir; carga todo el índice | Sugerencias desde un índice mínimo (`buscar.json`, solo artistas y títulos, ≈ 150 KB sin comprimir en 1 fichero, bajo demanda al enfocar); estado «sin resultados» con salida | «wilco» devuelve ≥ 1 resultado en ≤ 200 ms tras cargar el índice; búsqueda vacía enseña mensaje |
| Filtros | Se construye bien al abrir (30 KB) | Mantener; guardar en la URL y que «Ver N discos» no repinte si no cambió | Aplicar dos veces el mismo filtro no repinta (contador de mutaciones = 0) |
| Tablas | No medidas aquí | Medirlas con los mismos presupuestos antes de tocar | Añadir la vista de tabla al recorrido de `fluidez.cjs` |
| Código | 190 KB de JS y 79 KB de CSS en un fichero; 66 % de JS y hasta 59 % de CSS sin ejecutar/usar en móvil | Partir en módulos con `import()`; CSS por pantalla (`<link media>` o `@layer`); borrar solo lo que la cobertura multi-pantalla y ancha confirme muerto | Cobertura (Playwright) en 3 anchos y 2 idiomas: lo que quede en 0 % se borra; tamaño máximo de JS inicial como prueba |

### 6. Orden y pasos pequeños

P0 (primero, mayor efecto): **W1** presupuesto automático y medida del buscador; **W2** hosts de imágenes cerrados + portada propia (quita 1 MB de Próximos); **W3** vistas hermanas sin destruir (acaba con el parpadeo al volver).
P1: **W4** `primera.json` en el HTML; **W5** ficha por disco; **W6** módulos con `import()`.
P2: **W7** ventana de tarjetas; **W8** artista con portadas y nota; **W9** índice en columnas, Lo mejor paginado; **W10** CSS por pantalla; **W11** transiciones de vista.
Cada paso se prueba con el presupuesto de W1 y se sube a GitHub, no se repite el conjunto completo en local (regla 10 del proyecto).

### 7. Hecho (13-dic-2026): W1, W2 y W3

- **W1 · presupuesto automático** (`tests/e2e/fluidez.cjs` + `data/presupuesto_rendimiento.yaml`, requisito X272). Mide la primera pantalla (KB de red hasta ver las primeras tarjetas + portadas simuladas por su peso real), los elementos del documento tras 3 desplazamientos, la imagen más pesada y los hosts de imagen, y el buscador con un caso con resultados (artista con más discos). Cada tope lleva el **objetivo** de §4 (150 KB, 1.500 elementos, 120 KB por imagen, 0 hosts nuevos, 200 ms) y, mientras W4 y W7 no estén hechas, un `_hoy` que sí se exige (no empeorar) y un aviso del objetivo pendiente: la primera pantalla mide hoy **555 KB** (517 de red, casi todo `inicio.json`) y el documento **3.539 elementos** tras 3 desplazamientos con 186 tarjetas; ambos son lo que arreglan W4 y W7. El buscador pasó de **216 ms** a **~130 ms** de la última letra al resultado: 200 → 110 ms de espera tras escribir cuando el índice entero ya está cargado, y el texto normalizado de cada disco se calcula una vez.
- **W2 · hosts de imagen cerrados** (X271). `imagen_hosts` (yaml) lo leen `scraper/web.py` (una portada de un host no permitido y sin copia propia sale `null`; si hay alternativa permitida, esa pasa a principal; la lista viaja en el índice como `hosts_imagen`), `site/app.js` (mismo cierre en el navegador, con respaldo para un índice antiguo) y `fluidez.cjs` (falla si se pide una imagen a otro host). `tests/test_hosts_imagen.py` comprueba el filtro y que el respaldo de `app.js` coincide con el yaml. La «portada propia redimensionada» ya existía (`scraper/portadas.py` → `img/ext/<hash>.jpg`, 500 px máx.); lo que faltaba era no usar la externa mientras la copia no existe (tope de 400 por ejecución). Con los datos de hoy: al menos 68 portadas de revistas del índice de inicio (24 de `americana-uk.com`) pasan a copia propia o a marcador y se quitan 145 alternativas externas (medido antes de cambiar; el recuento exacto lo da `hosts_no_permitidos` de `fluidez.cjs`).
- **W3 · vistas que no se destruyen** (X270). Al pasar a otra familia de pantalla (Novedades → artista → Lo mejor → Próximos…), los nodos de la pantalla vieja se guardan sin tocar (hasta 4) y «Atrás» o la barra los vuelven a poner: 0 nodos nuevos, 0 imágenes nuevas, 0 `innerHTML` y el mismo desplazamiento. Solo se guarda una pantalla completa (no «cargando» ni a medias) y se descarta si cambió lo guardado (seguir, Mi lista, servicio), los datos del artista o cuántos discos cumplen el filtro. Dentro de una misma familia (filtrar, ordenar, buscar) sigue la piscina de imágenes de N9.94. Es el mismo efecto que «vistas hermanas con `hidden`» con mucho menos cambio de código; la ventana de tarjetas (W7) sigue pendiente.


## N9.106-C Estado del arte: web, rendimiento y artistas (13-dic-2026)

**Qué es esto.** Estudio desde cero, con búsquedas y lecturas reales hechas el 13-dic-2026, para tres preguntas: (1) cómo se hace una web estática de descubrimiento de música rápida y sin parpadeo; (2) qué datos y fuentes usan las páginas de artista comparables y cómo resuelven la identidad; (3) cómo se hace un calendario de novedades que se pueda seguir. Completa y critica N9.102-4 y N9.103 (no repite las medidas de allí). Mide contra lo ya medido: portadas de Deezer mediana 688 ms frente a 252 ms las propias; primera pantalla 209 KB; ficha 1,7 KB.

### C.0 Límites (leer antes de fiarse de las tablas)

- **Búsqueda web, no navegación completa.** Las fuentes son páginas oficiales y artículos leídos o resumidos por la herramienta de búsqueda el 13-dic-2026. Donde el resumen no daba la cifra exacta lo digo («no confirmado»). Las cifras de ahorro de formatos de imagen vienen de blogs con números que discrepan entre sí; son órdenes de magnitud, no medidas nuestras.
- **Webs comparables: casi no se pudieron abrir.** Last.fm respondió **402**, Every Noise **403**, Pitchfork no se pudo leer desde aquí; Album of the Year, RYM y Bandcamp ya daban 403 en N9.102-4. **No se intentó saltar ningún bloqueo** (regla del usuario). Por eso la parte de artistas se apoya en la documentación oficial de las **fuentes** (MusicBrainz, Wikimedia, ListenBrainz, Deezer, Last.fm) y en lo que ya guardan `docs/referencias/` y la matriz de §5, no en una medición de esas webs. **Cómo resuelven la identidad AOTY, RYM y Metacritic no está publicado y no lo encontré**: lo único comprobable es que MusicBrainz guarda enlaces a RYM como relación de URL del artista, lo que no dice quién enlazó a quién. No afirmo más.
- **Lo medido hoy por mí** (curl a la web publicada y lectura del código): cabeceras de GitHub Pages y qué usa ya `site/`. No repetí medidas de rendimiento de N9.102-4/N9.94.
- Cualquier recomendación de «es más rápido» queda como hipótesis hasta que su tarea la mida con `tests/e2e/fluidez.cjs` y se suba a GitHub.

### C.1 Lo que no se puede cambiar: el alojamiento (medido hoy)

`curl -I` a `estebancobo-dot.github.io/novedades-discos/` y a `app.js` (13-dic-2026): `HTTP/2`, `server: GitHub.com`, `via: 1.1 varnish`, **`cache-control: max-age=600`** en HTML y JS, `etag`, `vary: Accept-Encoding`, sin cabecera `link:` (nada de precarga por cabecera). La documentación de GitHub Pages fija además un **límite blando de 100 GB al mes** de ancho de banda, **1 GB** de sitio publicado y 10 minutos de plazo de despliegue (docs.github.com, «GitHub Pages limits»). Consecuencias:

1. **No hay cabeceras propias**: ni `Cache-Control: immutable`, ni `103 Early Hints` (no encontré documentación de que GitHub Pages los envíe; las búsquedas solo dieron Cloudflare Pages y Fastly, donde sí existen con `_headers`). La única palanca de caché es **el nombre del fichero** (hash en el nombre, ya hecho para `app.js?v=`) y el service worker.
2. **Los 10 minutos** (`max-age=600`) significan que cada visita pasados 10 min revalida cada fichero con una ida y vuelta (`304`). La caché «stale-while-revalidate» del `sw.js` (N9.94) ya lo evita para el cascarón.
3. **Presupuesto de ancho de banda**: 100 GB/mes es mucho para esta web hoy (primera pantalla 209 KB ⇒ unas 480.000 primeras visitas al mes antes de tocar el límite, aritmética mía), pero **no hay medida de visitas** y cada portada propia suma. Las portadas de Deezer no cuentan contra ese límite (las sirve su CDN): copiarlas **sí** las cuenta. Esto es un coste real del plan «todo propio».

### C.2 Rendimiento: tabla de alternativas con criterio medible

Estado actual comprobado en el código (13-dic): `content-visibility: auto` + `contain-intrinsic-size: auto 700px` ya en `section.semana`/`.bloque` desde la 3.ª (styles.css:940) y en reseñas y discografía de la ficha; `srcset` en `app.js` y `index.html`; `loading="lazy"` y `decoding`; `fetchpriority`; `<link rel="preload" as="image">` de la primera portada y `preconnect` a coverartarchive, archive.org y cdn-images.dzcdn.net; `startViewTransition` (2 usos); `sw.js` v14. **Falta:** formato WebP (`webp: false` en `data/config.yaml`, «sin srcset» ya no es cierto), marcador de color, `<picture>`, caché de imágenes en el service worker, Speculation Rules, notificaciones.

| Tema | Alternativas | Criterio medible | Hecho / hoy | Brecha | Recomendación |
|---|---|---|---|---|---|
| **Listado largo** | A) todo el DOM + `content-visibility:auto` (hoy); B) ventana que quita tarjetas lejanas (W7, N9.102-4); C) paginar por semanas con «ver más» (AOTY, Pitchfork) | Nodos en el DOM tras 3 desplazamientos; INP al pulsar un filtro con la lista cargada; salto de la barra de desplazamiento (CLS) | 3.539 elementos tras 3 desplazamientos; `content-visibility` en semanas ≥3. MDN: con `auto` el contenido fuera de pantalla **sigue en el DOM y en el árbol de accesibilidad**, la búsqueda de la página y el foco funcionan; web.dev exige `contain-intrinsic-size: auto <alto>` para no colapsar | Se decidió B sin haber medido qué parte del coste es el DOM y qué parte el diseño de lo visible; el tope de 1.500 nodos del presupuesto es una cifra elegida, no medida | **Corrijo W7**: B rompe la búsqueda del navegador, los enlaces ancla y el foco, y añade lógica que mantener. Primero medir A con el tope de `contain-intrinsic-size` correcto (la altura real de una semana varía: 700 px fijo desajusta la barra) y C como «Cargar más semanas» cada 4. Dejar B solo si INP > 200 ms con A+C | 
| **Imágenes: formato** | JPEG (hoy, 250/500 px); WebP; AVIF | KB por portada 250 px (mediana) y por pantalla; compatibilidad | Blogs 2026: WebP ≈ 95–97 % de navegadores, AVIF ≈ 93–95 %; AVIF ≈ 30–50 % menor que JPEG y entre 10 y 29 % menor que WebP (cifras discrepan); AVIF tarda mucho más en codificar (web.dev, dev.to, modpagespeed, consultados hoy) | Ni WebP ni AVIF | **WebP solo** (sin `<picture>` ni respaldo: Safari lo lleva desde 2020; el 3-5 % sin soporte ve el marcador y no se rompe nada). AVIF queda para después y solo si la medida con nuestras 250 px da > 20 % sobre WebP. La CDN de Deezer sirve JPEG: lo que se gana es solo en las portadas propias |
| **Imágenes: origen** | A) Deezer/CAA directos (hoy); B) copia propia en GitHub Pages; C) CDN gratuita delante (Cloudflare) | Mediana de carga de portada en 5G/WiFi desde 3 regiones; KB/mes contra los 100 GB | **Deezer 688 ms vs propia 252 ms (medido)**: 2,7 ×, ≈ 436 ms por portada | Solo hay copia de parte (CAA y revistas, 1.349 ficheros ≈ 46 MB en la rama de datos; mi suma, aproximada). **No encontré** en la documentación de Deezer que permita guardar sus imágenes: su página de normas solo prohíbe de forma expresa guardar **audio**, y no leí las condiciones completas | Antes de copiar portadas de Deezer: **comprobar la condición** (si no la autoriza, se descarta; no se copia «por si acaso»). Mientras: pedir a Deezer solo 250 px, `fetchpriority` y `preconnect` (ya están), y copiar las **24 primeras de cada vista** solo de fuentes con licencia clara (CAA) |
| **Imágenes: marcador** | color dominante (3 B); BlurHash (≈ 20-30 caracteres) ; ThumbHash (≈ 25 B, conserva proporción y color mejor) | Bytes por disco en la primera pantalla; salto visual (CLS) | Ninguno; el marcador es un cuadro gris | Falta | **Color dominante** en la lista (3 B × 24 en `primera.json` ≈ 72 B; ThumbHash para 3.700 serían ≈ 93 KB, no compensa) y ThumbHash solo en la ficha. No añadir librerías de decodificación a la primera pantalla |
| **Caché de imágenes** | nada (hoy: red; el SW solo guarda lo mismo-origen **de reserva sin conexión**); caché con tope en SW | Repetición de portada en 2.ª visita: ms y KB | `sw.js`: las imágenes y datos van **primero a la red** y se guardan sin tope en la caché `VERSION` | Una 2.ª visita no acelera las portadas; la caché crece sin límite | SW: portadas propias «caché primero» con tope de 400 entradas (las propias llevan hash en el nombre ⇒ inmutables). Las de Deezer son de otro origen: guardarlas «opacas» pesa mucho en la cuota del navegador (cada respuesta opaca cuenta varios MB en Chrome según la documentación de Workbox; **no lo comprobé hoy**), así que solo con `crossorigin` si Deezer devuelve CORS (**hay que medirlo**) |
| **Primera pantalla** | HTML con datos incrustados (W4); HTML ya con las tarjetas (prerender en la publicación); streaming | KB hasta primera tarjeta; LCP; ausencia de «marcador→contenido» | 209 KB; ya hay `previa` y precarga de la primera portada | Hasta el objetivo de 150 KB; LCP no medido en el móvil real | Lo más barato y mayor efecto es **pintar en `web.py` las 24 primeras tarjetas como HTML estático** (no `primera.json` que JS convierte): se ven sin ejecutar JS, la portada LCP es un `<img>` descubierto por el analizador, y el JS solo «adopta» ese HTML. Streaming no aplica (no hay servidor) |
| **Precarga de la siguiente pantalla** | Speculation Rules (prefetch/prerender); `rel=prefetch` | Tiempo ficha→pintada; solo donde existe | Ninguna | **Chrome/Chromium solo**; Firefox lo está prototipando (aviso de mayo de 2026) y Safari/iOS no lo admite hasta la 26.5 según caniuse (consultado hoy). El usuario mira desde un iPhone y Android | **Bajo valor para el usuario en iPhone.** Si se hace, como mejora progresiva (`HTMLScriptElement.supports('speculationrules')`) y con tarea de bajo orden; el `<link rel=prefetch>` de la ficha al acercar el dedo es lo que sí llega a Safari |
| **103 Early Hints** | cabecera de Cloudflare/Fastly; no hay en GitHub Pages | TTFB y LCP | No disponible (arriba) | — | Descartado salvo cambio de alojamiento. **Cloudflare Pages** (gratis, `_headers` con caché larga e Early Hints) es la única alternativa sin dinero que he visto; **no migrar sin medir**: primero medir TTFB del HTML (tarea C2). Migrar toca el publicador, el dominio, las rutas `cal/`, `rss/` y las URL ya compartidas |
| **Transiciones de vista** | JS `startViewTransition` (misma página); CSS `@view-transition` (entre documentos) | Existe en Firefox/Safari/Chrome | Misma página: **Baseline desde octubre de 2025** (Firefox 144). Entre documentos: Safari 18.2, Firefox parcial | Ya usado (2 sitios) | Mantener la de la misma página; no depender de la de entre documentos |
| **Marco de trabajo** | JS puro (hoy, 190 KB `app.js`); Preact; Svelte; Astro con islas | JS inicial (KB comprimidos) y TBT con el mismo recorrido; coste de mantener | 59 KB de JS comprimido; 66 % sin ejecutar (N9.102-4) | — | **No cambiar.** Los blogs no comparan lo mismo (hay cifras de 3 KB, 12 KB y 94 % de ahorro que miden cosas distintas); un cambio de marco es semanas de migración con riesgo en una web que cumple 270+ requisitos, y el problema medido no es el tamaño del JS sino la **forma de los datos y las portadas externas**. Lo que sí vale de Astro/islas es la idea: HTML estático primero y JS después, que es C-primera pantalla |
| **PWA / sin conexión** | `sw.js` actual; Workbox | Funciona sin red; instalación | `manifest.webmanifest` + `sw.js` v14 con SWR del cascarón | Datos de red-primero sin límite | Mantener a mano (3,3 KB); no meter Workbox (dependencia y build) por tres reglas |

**Crítica a lo ya decidido.** (1) W7 (ventana de tarjetas) estaba decidida sin la medida que la justifique: ver fila 1. (2) `webp: false` con la razón «sin srcset» está obsoleta porque `srcset` ya existe. (3) Se mide la primera pantalla en red de laboratorio sin limitar; con 5G/WiFi (la queja del usuario) la medida que cuenta es LCP y fluidez al deslizar, no los KB. (4) **Un cambio de Chromium/Playwright no es un teléfono**: el usuario usa iPhone; faltan medidas en WebKit (Playwright lo trae) que son el sitio donde `content-visibility` y las imágenes se comportan distinto.

### C.3 Métricas y cómo se miden en CI

| Métrica | «Bueno» (web.dev, consultado hoy) | Cómo medirla aquí | Límite |
|---|---|---|---|
| **LCP** (carga) | ≤ 2,5 s | Lighthouse CI (`treosh/lighthouse-ci-action`, aserción `largest-contentful-paint` con `maxNumericValue: 2500`, 3 ejecuciones para evitar falsos fallos) sobre la web **publicada** y sobre `site/` servido en local | Medida de laboratorio; varía de una ejecución a otra |
| **INP** (respuesta) | ≤ 200 ms | **No se mide en Lighthouse** (no hay interacción); medir en Playwright con `PerformanceObserver` de eventos y la librería `web-vitals` (`onINP`), pulsando filtros y la ficha sobre la lista cargada | Playwright sin CPU limitada no se parece a un móvil: usar `CPU throttling ×4` (ya usado en N9.91) |
| **CLS** (estabilidad) | ≤ 0,1 | `PerformanceObserver('layout-shift')` en el recorrido; vigila la barra al aparecer portadas | — |
| **Datos de usuarios reales** | percentil 75 de CrUX | Una web pequeña **no entra en CrUX** (necesita tráfico); `web-vitals` + `sendBeacon` necesitaría un recolector. GitHub Pages **no acepta POST**, así que haría falta un servicio externo (no hay uno gratis y sin cuenta que yo haya comprobado) | **No hay medida de campo** y no se va a tener sin servidor; se dice. El «usuario» único puede medirse a mano en su iPhone con la inspección remota (Safari ↔ Mac) o con `?perf=1` que muestre las cifras en pantalla |

Lighthouse puntúa con ayuda de Chrome; el usuario usa Safari. **Recomendación:** puerta en CI con LCP/CLS de Lighthouse CI (aviso, no bloqueo, hasta tener 20 ejecuciones y conocer la variación) y con INP de Playwright ×4 (bloqueo), más una ejecución de WebKit.

### C.4 Datos para la ficha de disco y «parecidos»

Hoy (N9.103): ficha 1,7 KB, «Parecidos» con miniaturas, créditos (N9.100), reseñas por peso. Lo nuevo del estudio:

| Dato | Fuente comprobable | Licencia / límite (leído hoy) | Lo que hay | Recomendación |
|---|---|---|---|---|
| **Popularidad del disco y artista** | ListenBrainz: `POST /1/popularity/release-group` y `/artist` (oyentes y escuchas), `GET .../top-release-groups-for-artist/<mbid>` | Documentación de la API; **no encontré ahí** límite de peticiones ni licencia de los datos; MetaBrainz los describe como abiertos | `lb` ya guardado para artistas (`fama_artistas.json`) | Volcar oyentes por disco en la ficha como «escuchado por N personas» y ordenar «Parecidos» por popularidad; una petición por lote. **Antes: leer la licencia de ListenBrainz** (no la he verificado) |
| **Parecidos** | ListenBrainz **no** tiene endpoint de «artistas parecidos» en esa página de documentación; Last.fm sí lo tiene | Last.fm: uso comercial requiere acuerdo; el límite de almacenamiento de 100 MB solo lo vi en una especificación de terceros, **no confirmado**; el caché debe respetar las cabeceras (cláusula 4.4, vía una wiki) | `parecidos` por etiquetas propias (0 artistas hace poco, ya se llama T-A2) | Calcular «parecidos» **con nuestros datos** (mismos subgéneros, mismos sellos, créditos comunes, listas en común) y publicar el porqué («comparten sello X y subgénero Y»). Es explicable y no depende de una API que cambie de condiciones |
| **Identidad del disco** | MusicBrainz: **grupo de lanzamientos** (álbum abstracto) frente a **lanzamiento** (producto real con fecha, país, sello) | Esquema oficial: «Release group: grupo de lanzamientos con un tipo»; los MBID fusionados se redirigen (`*_gid_redirect`) | Se usa el grupo de lanzamientos | Guardar **también el MBID anterior** si el redirect cambia (evita fichas rotas al fusionar) y mostrar la **edición** que se usó para la fecha |
| **Portada** | Cover Art Archive: miniaturas 250/500/1200, redirige (307) a archive.org | La documentación dice que no hay límites por ahora; una copia de la documentación de un archivo hermano habla de 503 por exceso: tratar 503 con espera | 250/500 propias | Mantener 250/500; pedir siempre el tamaño en la URL |

### C.5 Páginas de artista: datos, fuentes e identidad

**Lo que sí se pudo establecer** (fuentes leídas hoy):

| Pregunta | Qué dice la fuente | Aplicación |
|---|---|---|
| ¿Quién es el mismo artista? | MusicBrainz: el artista es una entidad con MBID; los créditos (`artist credit`) son otra cosa y «mantienen separadas las variantes de nombre de la identidad» (esquema oficial). Los MBID fusionados se redirigen | La web ya usa `?artista=` por clave; **clave por MBID**, no por nombre; `alias[]` ya existe (N9.100) para discos sin MBID |
| ¿Cómo se une MusicBrainz a Wikipedia? | Wikidata propiedad **P434** (ID de artista de MusicBrainz); el enlace lo hace un robot a partir de enlaces **humanos** a Wikipedia, **no por nombre** (foro MetaBrainz) | N9.100 ya usa Wikidata → Wikipedia. No inventar el enlace por nombre; si no hay, «sin biografía» |
| Licencias | MusicBrainz: núcleo **CC0**, el resto **CC BY-NC-SA** (versión discrepante entre fuentes: 2.0/3.0; comprobar en su página); Wikipedia: **CC BY-SA 4.0 en la mayoría**, con atribución (título, autor, fuente, licencia) y compartir igual; Wikidata: no verificado hoy (conozco que es CC0, **sin confirmar con fuente**) | Extractos de Wikipedia con rótulo «Wikipedia · CC BY-SA» y enlace (ya previsto en N9.100). **NC** del resto de MusicBrainz: si la web llegara a tener ingresos, revisar |
| Cabeceras de cortesía | Wikimedia exige `User-Agent` con contacto en todas las peticiones o puede bloquear sin aviso; MusicBrainz exige agente identificable y ≈ 1 petición/s por IP (la página de límites es de 2012, **«puede cambiar»**) | Lo cumple `scraper/` (regla del usuario); tarea C9 lo comprueba por prueba |
| Deezer | Normas de desarrolladores: prohíben guardar **audio**; **no leí** las condiciones sobre imágenes ni metadatos | Foto del artista de Deezer (89 %): mantener enlazada, no copiada, hasta leer las condiciones |

**Brecha con las webs de referencia.** Last.fm, Every Noise, AOTY, RYM, Metacritic y Bandcamp no se pudieron leer: la matriz de §5 sigue siendo la única comparación. **Lo que se añade** (ideas contrastadas en documentación de la fuente, no en esas webs): (a) orden de la discografía por **popularidad en ListenBrainz** además de por año; (b) «miembros» y «miembro de» ya vienen de MusicBrainz (N9.100); (c) el «artista parecido» se explica con datos propios (C.4). **Lo que no se hace**: biografías propias, ni foto sin licencia, ni fusión de artistas por nombre.

### C.6 Calendario de novedades: UX, seguimiento, avisos, RSS/iCal

| Función | Cómo la hacen (apps de seguimiento de lanzamientos en la App Store, vistas hoy) | Lo que hay | Viable sin servidor | Recomendación |
|---|---|---|---|---|
| Línea de tiempo y cuadrícula de mes | MusicHarbor: cronología y rejilla tipo calendario, filtro por tipo | «Próximos» por fecha, filtros por familia | Sí (estático) | Vista de mes con puntos por día; filtro por tipo (álbum/EP) |
| Seguir artistas | importar de Apple Music, Spotify, Last.fm o la biblioteca local | `botonSeguir` (local), «Discos a seguir» | Seguir sí (localStorage); **importar** de Spotify/Last.fm necesita sus claves/OAuth: no | Importar desde un **fichero** (CSV/lista pegada de nombres) y casar por nombre/MBID; la copia de «Mi música» ya existe |
| Aviso de novedad | Notificaciones push; reseñas del mercado: **fallan con frecuencia y, en días de muchos lanzamientos, llegan tarde** | Ninguno | **No**: Web Push necesita un servidor que guarde suscripciones y envíe; en iOS solo en una web **instalada en la pantalla de inicio** (iOS 16.4+), con el permiso pedido tras un toque, y hay que mostrar la notificación al recibirla o Safari revoca el permiso (WebKit, Apple) | **No prometer push.** Alternativa sin servidor: al abrir la web, «**N discos nuevos de tus artistas desde tu última visita**» (insignia en la pestaña) + suscripción por calendario |
| iCal | `webcal://` suscribible | `cal/<familia>.ics` por familia (8 ficheros) | Sí | Añadir **por artista** (`cal/a/<clave>.ics`, solo si tiene próximo) y por **semana**; añadir `REFRESH-INTERVAL;VALUE=DURATION:PT6H` y `X-PUBLISHED-TTL:PT6H` (RFC 7986 y Microsoft; los clientes los usan de forma desigual y un comentario anecdótico dice que Google y Outlook nuevos los ignoran), `LAST-MODIFIED`/`SEQUENCE` para que los cambios de fecha actualicen el evento. **Hecho (N9.106-C10, `scraper/web/feeds.py`)**: `cal/<familia>.ics` y `cal/a/<clave>.ics` (solo artistas con próximo disco) llevan `REFRESH-INTERVAL`/`X-PUBLISHED-TTL` `PT6H`, `LAST-MODIFIED` y `SEQUENCE` (= día ordinal de la generación, crece cada día), con líneas plegadas a 75 octetos; `tests/test_ics.py` valida el formato sin red. Falta el calendario por semana |
| RSS/Atom | feeds por sección | `rss/todo.xml` (enlazado en `index.html`) | Sí | Un feed por **familia** y uno por **artista seguido** no se puede personalizar sin servidor: generar feeds de artistas con próximo disco (≈ cientos, no 10.600) |

**Honesto con lo que no se puede.** Notificaciones de verdad requieren un servidor o un servicio de terceros; sin eso, calendario suscrito + «lo nuevo desde tu última visita» es lo máximo; los mensajes de las apps del mercado confirman que incluso con servidor el aviso falla a menudo.

### C.6 bis Salida de la web: esquema, manifiesto, presupuesto y RSS (N9.103-6.1, 6.5–6.7, 6.10, 6.11)

| Tarea | Estado | Dónde | Cómo se comprueba |
|---|---|---|---|
| 6.1 og:image y RSS absolutos | hecha | `_absoluta()` en `scraper/web/comun.py` (antepone `URL_WEB`; sin ella no se escribe imagen) | `tests/test_web_salida.py`, `tests/test_portadas_propias.py` |
| 6.5 sin `portada_alt`/`portada_grande` en el índice | hecha | están en `CAMPOS_FICHA`; la web las pide a la ficha (`datosDisco`) y solo si la portada falla | `tests/test_web_salida.py` |
| 6.6 no desplegar `data/discos.json` | hecha en `publicar.yml` (`rm -f` tras generar); lo leen `previa.py`, validación y e2e en local | `tests/test_portadas_propias.py` |
| 6.7 páginas `d/` con h1, canonical y sitemap | hecha | `scraper/web/fichas.py`, `feeds.escribir_sitemap` | `tests/test_web_salida.py` |
| 6.10 `esquema`, `manifiesto.json`, presupuesto | `esquema` (1) va en `discos.json`, `inicio.json`, `inicio_resto.json`, `base.json` y `anio/*.json`; no en `fichas/`, `mejores/` ni `listas/` (son listas o mapas por id: un campo extra se leería como dato). `data/manifiesto.json` lista por tipo ficheros, bytes y el mayor; `web.presupuesto_bytes` (config) fija el tope del fichero mayor de cada tipo y la generación falla si se pasa | `scraper/web/manifiesto.py` | `tests/test_web_salida.py` |
| 6.11 RSS reducido | `todo` + familias + subgéneros con ≥ `web.rss.subgeneros_min_discos` discos, hasta `web.rss.max_ficheros` (40); los sobrantes se borran; `atom:link rel=self` con `URL_WEB` | `feeds._rss` | `tests/test_web_salida.py` |

Pendiente de quien toque `site/js`: el panel de suscripción (`06-busqueda-datos.js`) enlaza `rss/<subgénero>.xml` para cualquier subgénero elegido; para uno sin RSS propio ese enlace daría 404 (debería enlazar al RSS de su familia). Los presupuestos de `config.yaml` son holgados (no hay datos reales a mano para medir): afinarlos con la primera generación completa.

### C.7 Tareas derivadas (para que las apunte quien tenga permiso sobre `data/tareas.yaml`)

| Id | Qué cambia | Cómo se valida |
|---|---|---|
| **N9.106-C1** | Medir primero (sin cambiar nada): `fluidez.cjs` pasa a medir también **WebKit** y con CPU ×4: LCP, CLS, INP (`web-vitals`) en 3 recorridos (carga, deslizar, ficha) | Informe con las 3 cifras en Chromium y WebKit; sin umbral hasta tener 5 ejecuciones |
| **N9.106-C2** | Medir TTFB y caché del HTML desde CI contra la web publicada; decidir con el dato si compensa Cloudflare Pages (Early Hints, `_headers`) | Tabla de TTFB medianos; si el TTFB del HTML es < 20 % del LCP, se descarta migrar |
| **N9.106-C3** | `web.py` pinta las **24 primeras tarjetas como HTML** en `index.html` (no solo `primera.json`); `app.js` las adopta | `fluidez.cjs`: primera pantalla ≤ 150 KB y primera tarjeta visible con JavaScript desactivado |
| **N9.106-C4** | Portadas propias en **WebP** 250/500 (`portadas.webp: true` ya con `srcset`) | Prueba: tamaño medio ≤ 70 % del JPEG anterior en la muestra de 200; ninguna rota en WebKit |
| **N9.106-C5** | Color dominante por disco en la tarjeta (3 B) y en `primera.json` | CLS en el recorrido ≤ 0,05; prueba de que el color existe para las 24 primeras |
| **N9.106-C6** | Service worker: portadas **propias** «caché primero» con tope (400); datos siguen red-primero | `fluidez.cjs` 2.ª visita: 0 bytes de portadas ya vistas; caché ≤ 400 entradas |
| **N9.106-C7** | Probar `content-visibility` con alturas medidas por semana y botón «cargar más semanas» **antes** de W7 (ventana). W7 solo si INP > 200 ms | INP y nodos antes/después; `Ctrl+F` encuentra un disco de la semana 6 |
| **N9.106-C8** | Cumplimiento de fuentes: comprobar y registrar las condiciones de **Deezer** (imágenes, metadatos) y de **ListenBrainz** (licencia) en `docs/fuentes-y-generos.md`; si Deezer no autoriza guardar, **no** copiar sus portadas | Sección con enlace a la condición y fecha; prueba de que `portadas.py` no copia hosts no permitidos (ya hay `test_hosts_imagen.py`) |
| **N9.106-C9** | `User-Agent` con contacto y respeto de 1 petición/s para Wikimedia, MusicBrainz y ListenBrainz comprobado por prueba | Prueba sin red que lee las cabeceras de la configuración |
| **N9.106-C10** | `.ics`: `REFRESH-INTERVAL`, `X-PUBLISHED-TTL`, `LAST-MODIFIED`, `SEQUENCE`; `.ics` por artista con próximo disco | Prueba que valida el `.ics` y que cambia el `SEQUENCE` si cambia la fecha |
| **N9.106-C11** | «Novedades de tus artistas desde la última visita» (insignia + banda) usando seguir (local); importar lista de artistas desde texto | Prueba de navegador: seguir A, publicar disco de A, volver ⇒ banda con 1 |
| **N9.106-C12** | «Parecidos» calculados con datos propios (subgénero, sello, créditos, listas) con el motivo visible; ordenar discografía por oyentes de ListenBrainz si la licencia lo permite (tras C8) | ≥ 50 % de artistas con ≥ 3 parecidos con motivo; ninguna cifra sin fuente |

**Orden:** C1 y C2 (medir, nada cambia) → C8 (permisos) → C3, C4, C5 → C6, C7 → C10, C11, C12. Lo que **no** se hace: marco de trabajo nuevo, Speculation Rules como prioridad (no llega al iPhone), push (necesita servidor), migración de alojamiento sin C2.

### C.8 Fuentes consultadas (13-dic-2026)

web.dev, «How the Core Web Vitals metrics thresholds were defined» (actualizado 7-may-2025) y «Best practices for measuring Web Vitals in the field»; web.dev y MDN sobre `content-visibility` (Baseline 2024) y `contain-intrinsic-size`; docs.github.com «GitHub Pages limits»; `treosh/lighthouse-ci-action` (README) y web.dev «Performance monitoring with Lighthouse CI»; caniuse «Speculation rules» y aviso de Mozilla de mayo de 2026; caniuse y web.dev «View Transitions» (Baseline oct-2025); artículos 2026 en dev.to y modpagespeed sobre AVIF/WebP; evanw/thumbhash y mux.com sobre marcadores; Cloudflare y Fastly sobre Early Hints; WebKit «Web Push for Web Apps on iOS and iPadOS» y documentación de Apple; mediawiki.org (política de acceso y reutilización de contenido); musicbrainz.org (límites de peticiones —texto de 2012—, esquema, licencias); listenbrainz.readthedocs.io (popularidad); coverartarchive (API); developers.deezer.com/guidelines; last.fm/api/tos; RFC 7986 (`REFRESH-INTERVAL`); fichas de la App Store de MusicHarbor, MusicDrops y Calendia. **No se pudo leer:** Last.fm (402), Every Noise (403), Pitchfork, AOTY, RYM, Bandcamp, Metacritic.

## N9.114-N9.124 Revisión pantalla a pantalla de la web publicada (20-dic-2026)

**Qué es.** `tests/e2e/revision_pantallas.cjs` (Playwright; no arregla nada, solo mide y captura) recorre todas las pantallas y estados de la web publicada en dos
perfiles: móvil 412×860, DPR 2,6, CPU ×4 y 4G (9 Mbit/s, 100 ms); escritorio 1280×800, DPR 1 y el mismo 4G. Mide: tiempo de la imagen principal, imágenes visibles sin
pintar a los 0,3 / 1 / 3 s, borrosidad (ancho natural frente a mostrado × DPR), saltos de diseño, destellos, peticiones > 1 s, fotogramas largos y defectos de
usabilidad (texto pequeño, dianas < 44 px, texto cortado, desborde). Uso: `node tests/e2e/revision_pantallas.cjs [--url ..] [--perfil movil|escritorio|ambos] [--solo ..]`.
Es una herramienta de revisión, no una prueba de CI.

**Estado real de cada defecto** (cifras = las medidas del 20-dic que recogen las tareas; «sin verificar» = no se ha vuelto a pasar el script tras el arreglo):

| Tarea | Defecto medido | Estado |
|---|---|---|
| N9.114 | Hasta 12 imágenes (móvil) y 18 (escritorio) sin pintar de 0,3 a 3 s tras un scroll rápido | **Parcial, ya en `main` y publicado (20-dic, 11:39); falta medir en el móvil** (`ebeed72a7`): precarga según la dirección del scroll, poda al parar y marcador mientras llegan. Sin verificar contra el objetivo (≤ 2 a 0,3 s, 0 a 1 s) |
| N9.115 | Móvil CPU ×4: «Todas» 1,4 s, Lo mejor 1,1 s, ficha 2,0 s, artista 2,65 s, idioma 1,3–1,5 s | **Parcial, ya en `main` y publicado (20-dic, 11:39); falta medir en el móvil**: esqueleto de lista mientras llegan los datos y de ficha inmediato con cuerpo diferido un fotograma (solo fuera de automatización; `ebfa15b90`). Artista e idioma: sin hacer. Objetivo ≤ 600 ms sin verificar |
| N9.116 | «Destacados» (`?dest=1`) persiste al elegir rango o cambiar de pestaña y deja Próximos casi vacío | **Hecho en código, ya en `main` y publicado (20-dic, 11:39); pendiente comprobar con `verificacion`** (`62e361852`) |
| N9.117 | Discografía del artista: año cortado («026») y disco gris vacío en lanzamientos antiguos | **Hecho en código, ya en `main` y publicado (20-dic, 11:39); pendiente comprobar con `verificacion`** (`62e361852`) |
| N9.118 | Calendario «Hoy» en el 14-dic con datos «actualizados el 14 dic» (hoy 20) | **Pendiente**: falta decidir si es la fecha de los datos o una caché; la carga incremental no está lanzada |
| N9.119 | Miniaturas pequeñas, borrosas o sobredimensionadas (Lo mejor 64 px, lista 56 px con 400 descargados, ficha 400 px estirada a 1071 físicos…) | **Pendiente** (3 tamaños con `srcset` en `scraper/portadas.py`). Nota: otro commit subió la miniatura de la lista de 56 a 88 px (N9.76), anterior a esta revisión |
| N9.120 | Portadas externas (Deezer, 250 px) tardan > 1 s en Mi música, parecidos y artista | **Parcial**: solo el marcador mientras llegan (`ebeed72a7`); espejarlas en `img/p` está sin hacer |
| N9.121 | Tabla móvil con artista y disco cortados y columna Nota vacía | **Hecho en código, ya en `main` y publicado (20-dic, 11:39); pendiente comprobar con `verificacion`** (`62e361852`: fila de dos líneas) |
| N9.122 | Dianas < 44 px (pestañas de familia 41, chips de rango 34, buscador 42, 59 de 73 en Filtros) | **Hecho en código, ya en `main` y publicado (20-dic, 11:39); pendiente comprobar con `verificacion`** (`62e361852`) |
| N9.123 | Cabecera de lista partida, enlaces/placeholder cortados, contraste de pestañas inactivas 3,46 (< 4,5), selector de fecha en inglés | **Hecho en código, ya en `main` y publicado (20-dic, 11:39); pendiente comprobar con `verificacion`** (`62e361852`; el selector de fecha en inglés no se comprobó aparte: sin verificar) |
| N9.124 | «Todas» tarda ~5,7 s (4G): espera de red de los datos por años (`cargarAnios`), no CPU | **Apuntada, sin hacer** (el esqueleto de `6509d6bab` solo lo disimula) |

**N9.123, resto (20-dic, medido a 412 y 1280 px con datos reales):** la cabecera «Resultados · Ordenar · N discos» ya no se parte (título arriba, orden y cifra en una fila, sin cortes ni desborde en
es/en). Quedaba el enlace de lugar de origen del artista (`a.a-lugar`), que era `inline-flex` con altura de 44 px y se comportaba como una caja: «from» quedaba solo en una línea
y el lugar saltaba abajo; ahora es `inline` con relleno vertical (6 px; 12 px en móvil) y el texto parte con normalidad. **Selector de fecha propio: no hecho, a propósito.** El `<input type="date">`
(`site/index.html`, `#fDesde`/`#fHasta`) muestra el formato del navegador/sistema (en Chrome no lo cambia ni el atributo `lang`); sustituirlo exige un calendario propio accesible
(teclado, lector de pantalla, 44 px) que toca `index.html`, `06-busqueda-datos.js` (estado y rango) y `08-arranque.js` (eventos), más pruebas de foco y de lector, y deja peor a quien hoy usa el
selector nativo del móvil (rueda del sistema). No es una corrección sencilla; queda como tarea aparte si se quiere.

«Publicado» = en `main`; a 20-dic `main` está en el PR n.º 149 (`1fdfe71b2`) y **ninguno de los commits de esta tabla está en `main`**: pasan por `publicar-rama.yml` si
las pruebas y `validar --puerta` cumplen. Las tareas siguen `pendiente` en `data/tareas.yaml`: solo pasan a `hecha` con Pruebas en verde y comprobadas en la web publicada.

**Cambios de umbrales en las pruebas** (commit `2f5dd393b`, `tests/e2e/web.mjs` y `data/requisitos.yaml`). Motivo único: los controles táctiles pasaron a 44 px (N9.122), lo que
alarga la cabecera y empuja el contenido; se movieron los topes en lugar de volver a controles pequeños.

| Prueba | Antes | Ahora | Por qué |
|---|---|---|---|
| X126 cabecera móvil del artista (N9.88 A6) | ≤ 480 px | **≤ 520 px** | los enlaces de la cabecera pasan a 44 px de alto (siguen en una fila desplazable, sin «Primer disco conocido») |
| X2 primer disco en la primera pantalla | ≤ 40 % de la pantalla | **≤ 45 %** | los controles de 44 px suben el contenido |
| X68 «Guardar» a la vista en la ficha (N9.25) | borde inferior ≤ alto de pantalla | **≤ alto + 12 px** | los enlaces de 44 px alargan el bloque de datos |

## Vectores compartidos Python ↔ JS (N9.103-6.8, 20-dic-2026)

`tests/vectores_web.json` (generado con Python por `python tests/test_vectores_web.py --generar`) lo leen `tests/test_vectores_web.py` (que comprueba que está al día y lanza el
test de node) y `tests/vectores_web.test.cjs` (carga `site/js/01,03,05,06,07` en un contexto `vm` con un DOM de mentira). Cubre 7 lógicas duplicadas entre `scraper/` y `site/js/`:
clave de archivo del artista (`clave_archivo` ↔ `claveArtista`), clave de respaldo para alfabetos no latinos (`clave_respaldo` ↔ `claveRespaldo`), clave de etiqueta
(`util.normalizar` ↔ `claveEtiqueta`), lunes de la semana (`semana_de` ↔ `lunes`), nota ponderada (`es_destacado`/`puntuacion` ↔ `ponderada` de 03-listado.js, extraída de la fuente),
redondeo de la nota (`round(x,1)` ↔ `nota1`) y texto de nota → 0‑10 (`nota_10` ↔ `notaDe`). `node tests/vectores_web.test.cjs --mostrar` lista las diferencias.

Diferencias reales halladas (no corregidas; están fijadas en el JSON como `js_difiere`, así que si alguien las arregla la prueba avisa para quitarlas):
- `claveEtiqueta` no quita calificadores («(Deluxe Edition)», «[Remastered]») y `normalizar` sí, aunque el comentario dice «igual que».
- Redondeo: Python redondea el empate al par (`round(7.25,1)=7.2`) y JS lo sube (`7.3`); sin efecto hoy porque la nota ya llega con un decimal.
- `notaDe` solo entiende «N/M»: no «85%» ni letras («B+»), no comprueba la escala («9/9», «11/10» dan 10 y 11 en vez de nada) y en dobles («1.5/5 4.0/5») toma la primera (3) en vez de la media (5.5).
- Nota ponderada: el JS pondera la nota ya redondeada a 1 decimal (`d.nota`), Python las notas sueltas: hueco ≤ 0,04 (la prueba admite 0,05).

## Estado del arte de UX completo (N9.468, 21-dic-2026): cruce de cinco análisis

Cinco análisis independientes (informes completos, con fuente y marca de fiabilidad en cada dato, en `docs/estado-del-arte/ux/`): `apps.md` (apps de música gratis y de pago), `webs.md` (webs de reseñas y descubrimiento), `patrones-por-pantalla.md` (12 pantallas frente a NN/g, W3C, web.dev), `tecnico.md` (frameworks, librerías, imágenes, pruebas) y `accesibilidad.md` (WCAG 2.2, navegación, SEO, idioma).

**Fiabilidad (dicho claro):** es un estudio de segunda mano; nadie abrió las apps ni midió tipografías o colores de otras webs (la herramienta no ejecuta navegador). No se saltó ningún bloqueo: no leídos por 403/402/captcha — Discogs, NME, Everynoise, Metal Archives, Sputnikmusic, Bandsintown, Last.fm, MusicBrainz (pantalla «Verifying your browser»), Pitchfork y Genius (herramienta); Material 3 y Apple HIG cargan con JavaScript y no se leyeron. «Cómo está hoy» sale de leer el código, no de ejecutar la web. Las estimaciones de esfuerzo son nuestras, sin medir.

**Lo que coincide en varios informes (más confianza):**
| Decisión | Apareció en | Estado |
|---|---|---|
| Filtros en chips combinables que se recuerdan; vista y orden como chips visibles, fuera de la hoja | apps, webs, patrones | propuesta |
| Contador «Mostrando N de M» y anunciar el recuento por `#vivo` | webs, patrones, accesibilidad | propuesta |
| Interruptor de tema Auto/Claro/Oscuro (el CSS `[data-theme]` ya existe, ningún JS lo activa) | webs, accesibilidad | propuesta |
| «Mi música» con Pendiente/Escuchado, fijados y pista de estado vacío | apps, patrones | propuesta |
| Filtro «solo con reseña» y notas de varias críticas | apps, webs | depende de datos (comprobar) |
| Cabecera más baja y Géneros como destino visible | patrones, accesibilidad | propuesta |
| Esqueleto desde el primer pintado y pantalla de error con «Reintentar» | patrones | propuesta (error sin comprobar) |
| Enlace «Saltar al contenido», título de página por pantalla, `lang="en"` en títulos y citas | accesibilidad | propuesta |
| `sitemap.xml`, `robots.txt`, `canonical`/`og:image` en artista y disco | accesibilidad | propuesta |

**Hallazgos nuevos que cambian prioridades:**
1. **Tamaño publicado:** `site/` pesa 422 MB y 75.639 ficheros (≈42 % del tope de 1 GB de GitHub Pages) y **no hay alarma**; crecerá cuando la fase `portadas` copie las ~5.500 portadas pendientes. Alarma al 70 % y fallo al 90 %. Cloudflare Pages gratis queda descartado (tope 20.000 ficheros, dato de buscador).
2. **Pruebas solo con Chromium** aunque el usuario usa iPhone: probar con WebKit de Playwright (no es Safari exacto); añadir axe-core y Lighthouse CI (gratis, sin usar).
3. **Carga:** medir LCP/CLS/INP en campo antes de tocar más; revisar el número real de `fetchpriority="high"` y los `preload` de imagen (hoy 5 y 2 en `index.html`).
4. **Framework: se mantiene JS puro** (sin evidencia nueva); criterios para reabrir y, si hiciera falta, Preact+htm. Buscador propio se mantiene.

**Descartado con motivo:** cuentas, feed social, reseñas de usuarios, marketplace/compra, escáner de código, «similares por sonido», muro de pago propio, mapa tipo Everynoise, panel lateral de filtros en móvil, depender de una API de terceros para novedades, Speculation Rules y `scheduler.yield()` como vía principal (no funcionan en Safari, dato de buscador), ThumbHash, virtualización completa.

**Ventaja nuestra (sin comprobar de forma directa):** el `.ics` por álbum no consta en Songkick ni Bandsintown.

**Sin decidir, pendientes de comprobar:** soporte de `@layer`, cabeceras personalizadas en GitHub Pages, condiciones de Deezer para copiar portadas, tamaños reales de librerías (los blogs se contradicen), marco legal EAA/WCAG 2.1 vs 2.2, y la frase de privacidad y las citas de reseñas (sin revisión legal).

Las tareas que salen de este cruce se apuntan como N9.469–N9.474 en `data/tareas.yaml` (agrupadas por tema; ninguna está hecha).
