# Análisis a tres niveles por pantalla (N9.53, 13-dic-2026)

Cada pantalla se analiza en **funcional y opciones**, **visual** y **datos**, frente a AllMusic, AOTY, RYM y New Music Tracker
(capturas del usuario: `docs/analisis-ux-capturas.md`) y frente a nuestro código (`site/app.js`, `site/index.html`) y datos reales
(`site/data/discos.json`: campos `id, artista, titulo, fecha, sello, familias, subgeneros, portada, pais, n_notas, puntos, fama, n_resenas`).
Decisión: **ya** (existe, comprobado en el código), **adoptar → tarea**, **descartar (motivo)**, **medir** (no se decide sin cifra).

## 1. Listado principal (Novedades: tarjetas, lista, tabla)

### 1a. Funcional y opciones

| # | Opción | Referencia | Nosotros (código) | Decisión |
|---|---|---|---|---|
| 1 | Ordenar | AOTY: Release / Critic / User / Popularity; AllMusic: año | `#orden`: Más recientes, Mejor valorados, Más reseñados | **adoptar «Más escuchados»** (hay campo `fama` en 12.683 de 13.013) y **«Artista A–Z»** → N9.54 |
| 2 | Solo destacados | AllMusic «Editors' Choice», AOTY «Featured» | botón «Destacados» | ya |
| 3 | Periodo | AOTY «Browse by», AllMusic semanas | chips Recientes/Semana/30 días/Año/Todas, año y mes, desde/hasta, calendario | ya |
| 4 | Nota mínima | AOTY (filtro por nota) | 6+, 7+, 8+ | ya |
| 5 | Solo con reseñas | — | casilla | ya |
| 6 | Filtro por sello | AllMusic/RYM (enlace de sello) | campo con lista de sellos | ya |
| 7 | Filtro por país | RYM | selector | ya |
| 8 | Subgéneros con búsqueda | AllMusic/RYM «Styles» | lista agrupada con búsqueda e ⓘ | ya |
| 9 | Filtro por tipo (álbum/EP/directo) | AOTY «Type» | no | descartar: 12.614 de 13.013 son álbumes (§H 18) |
| 10 | Filtro por medio que lo reseñó | AOTY (por crítico) | no | **medir**: cuántos medios distintos y si el filtro reduce la lista → N9.55 |
| 11 | Chips de filtros activos | AOTY | `#activos` con quitar | ya |
| 12 | Cambiar de semana | AllMusic «<» «>» | ‹ Semana del… › | ya |
| 13 | Vista tabla con orden por columna | AllMusic/RYM tablas | 6 columnas, `aria-sort`, orden al pulsar | ya |
| 14 | Columnas elegibles en la tabla | RYM | no | descartar: solo 6 columnas, cabe en escritorio |
| 15 | Fecha futura arriba en «Todas, más recientes» | — | la tabla ordenada por fecha baja empieza en 2027 (discos anunciados) | **adoptar** (medido: 258 de 13.013 discos tienen fecha futura): en orden «Más recientes» lo ya publicado primero y los anunciados aparte → N9.56 |
| 16 | Estado de la vista guardado | — | sí (vista persistente) | ya |

### 1b. Visual (medido en `docs/analisis-ux-revision-visual.md`)

| # | Hallazgo | Decisión |
|---|---|---|
| 1 | Letra 11–12,5 px en barra inferior, chips, «N reseñas», pie | N9.50 |
| 2 | Botón de la tabla 22 px de alto | N9.51 |
| 3 | Foco de teclado: tarjetas bien, enlaces de la tabla solo cambian de color | N9.52 |
| 4 | Sin texto partido, sin desbordes, contraste bueno en claro y oscuro | ya |
| 5 | Insignia «destacado» en la tarjeta | N9.47 |

### 1c. Datos

| # | Dato | Referencia lo enseña | Nosotros | Decisión |
|---|---|---|---|---|
| 1 | Nota y nº de notas | AllMusic estrellas, AOTY cuadro | cuadro de nota con «media de N» | ya |
| 2 | Nº de reseñas | AOTY «N ratings» | puntos de color + «N reseñas» si no hay nota | ya |
| 3 | Género | AllMusic | subgénero principal | ya |
| 4 | Sello | AllMusic | en lista y tabla, no en tarjeta | descartar en tarjeta (§H 7) |
| 5 | Tipo (álbum/EP/directo) | AOTY LP/EP | solo «Directo» | descartar (§H 18) |
| 6 | Cita de la crítica | AllMusic | «Discos a seguir» | ya |
| 7 | Nota de usuarios | AOTY | no | depende de N9.30 (Discogs, tras la carga) |
| 8 | Popularidad (`fama`) como dato visible | AOTY «Popularity» | solo ordena internamente | **adoptar con N9.54** (orden «Más escuchados», sin cifra en la tarjeta) |

## Pendiente de este documento

Ficha, artista, Lo mejor, Próximos, Mi música, Buscador, Filtros, Géneros, Cabecera y Leyenda: se rellenan en este mismo
fichero (secciones 2 a 11) antes de implementar. Los análisis anteriores de ficha y artista (`analisis-ux-decisiones.md` §E, §F, §G)
son por ideas de captura y huecos; **no** están todavía en tres niveles, y se rehacen aquí.
