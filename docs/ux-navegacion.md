# Navegación y usabilidad: estudio, problemas y diseño nuevo (W9, 4-dic-2026)

## Por qué este estudio

El usuario (4-dic): «la navegación y usabilidad es muy rara y mal hecha… ¿has hecho un estudio o cómo has validado
todo?». Respuesta honesta: el estudio de `docs/estado-del-arte/` y `docs/ux.md` fue de **funciones** (qué enseña cada
web) y la validación, **funcional** (cada función hace lo que dice), de **accesibilidad** (axe) y de **velocidad**
(Lighthouse). Nada de eso mide si la navegación es clara. Las funciones se fueron añadiendo una a una (W1–W8) y el
resultado no tiene un modelo de navegación.

## 1. Problemas medidos (iPhone 13, 390 × 664, capturas en `docs/capturas/ux/`)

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

## 2. Estado del arte de la navegación (fuentes)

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

## 3. Diseño nuevo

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

## 4. Requisitos (W9) y cómo se comprueban solos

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

## 5. W10 (4-dic-2026): lo que faltaba en Android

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
