# Informe de novedades · 2026-12-23

Ventana: del **2025-01-01** (5 meses atrás, de data/config.yaml → ventana) al **2027-06-23** (anunciados). Generado automáticamente por `scraper/informe.py`.

## Resumen

| | |
|---|---|
| Discos en la web | **6** (4 publicados · 2 próximamente) |
| Country | 3 |
| Rock | 4 |
| Con subgénero | 5 (83 %) |
| En Bandcamp | 1 (17 %) |
| Aparecen en una sola fuente | 4 (67 %) |
| Con al menos una reseña (de los publicados) | 3 de 4 (75.0 %) |
| Descartados | 5 (EP, reediciones, otro idioma, fuera de fecha, otros géneros…) |

> «En Bandcamp» = MusicBrainz enlaza el disco o el artista a Bandcamp, o se ha encontrado la página del disco. La búsqueda de Bandcamp está prohibida a robots y no se usa.

## ¿Mejor que el mercado?

### Frente a Album of the Year

Estado de la fuente en la última carga: **bloqueada** (403). Album of the Year responde a los lectores automáticos con la verificación anti-bots de Cloudflare; no se ha intentado saltar, así que **no se puede afirmar que esta web sea mejor que AOTY**. (Último intento: aoty: verificación.)

### Frente a cada fuente de prensa por separado

Cuántos discos de la web aparecen en cada fuente, por mes de salida. «Web» es la unión de todas tras filtrar EP, reediciones, idioma y género, así que **siempre es ≥ que cualquier fuente sola**: lo relevante es cuánto añade sobre la mejor.

**Country**

| Mes | Web | Revista | desconocida | Lista | Mezcla | Mejor fuente sola |
|---|---:|---:|---:|---:|---:|---:|
| octubre 2026 | **0** | 0 | 0 | 0 | 0 | 0 (—) |
| noviembre 2026 | **2** | 2 | 0 | 1 | 0 | 2 (100 %) |
| diciembre 2026 | **1** | 0 | 1 | 0 | 1 | 1 (100 %) |

**Rock**

| Mes | Web | desconocida | Lista | Mezcla | Mejor fuente sola |
|---|---:|---:|---:|---:|---:|
| octubre 2026 | **1** | 0 | 1 | 0 | 1 (100 %) |
| noviembre 2026 | **0** | 0 | 0 | 0 | 0 (—) |
| diciembre 2026 | **1** | 1 | 0 | 1 | 1 (100 %) |

### ¿Los encuentra antes?

- **2 discos anunciados** que todavía no han salido ya están en la web; 1 de ellos tienen ya alguna reseña.
- De los 4 discos reseñados por la prensa, **3 (75 %)** también estaban en listados, anuncios o sellos, es decir, se encuentran sin esperar a la reseña.
- 1 discos publicados (25 %) no tienen ninguna reseña en las fuentes leídas: son los que un lector de prensa no vería.
- Antelación: 2 de 6 discos guardan la fecha en que el robot los vio por primera vez (`detectado`); con ella se mide cuántos días antes de salir se anunciaron.

### ¿Asigna bien el subgénero?

No hay una referencia independiente fiable (AOTY no es legible). En los 4 discos en los que la prensa da un género reconocible, el subgénero asignado lo incluye en **50 %** de los casos (no mide el acierto: esas etiquetas son también las que deciden). Discos sin subgénero: **1** (17 %).

Ejemplos de desacuerdo para revisar:

- Bravo – *Uno*: prensa «Honky, raro, a» → asignado aor
- Bravo – *Tres*: prensa «aor» → asignado honky-tonk

## Calidad de los datos

### Cobertura de cada campo

| Campo | Discos | % |
|---|---:|---:|
| Portada | 2 | 33 % |
| Sello | 1 | 17 % |
| Número de pistas | 1 | 17 % |
| Fecha exacta (día) | 1 | 17 % |
| Idioma verificado | 1 | 17 % |
| Identificado en MusicBrainz | 1 | 17 % |
| Enlace para escuchar (Deezer, Bandcamp, Apple…) | 3 | 50 % |
| Subgénero | 5 | 83 % |
| Al menos una reseña (todos, publicados o no) | 4 | 67 % |

### Coherencia de la clasificación con fuentes especializadas

De los **4** discos con subgénero que vienen de una fuente especializada en una familia, **75 %** tienen al menos un subgénero de esa familia. Los demás pueden ser discos fuera de su género habitual o errores de clasificación:

- Zeta – *Futuro*: fuente de rock, subgéneros honky-tonk

### Posibles duplicados para revisar

Parejas del mismo artista con títulos muy parecidos que **no** se han unido: **1** (sobre 6 discos). Pueden ser el mismo disco escrito de dos formas o discos distintos (p. ej. un directo y el de estudio):

- Ruby Hollow: *Long Gone* (2026-11-06) · *Long Gone Too* (2026-11-20) — similitud 0.82

### Aciertos medidos en una muestra revisada

**8** discos revisados uno a uno por Claude (los de ajuste de `data/revision_clasificacion.csv`; los de prueba se miden en `validacion.md`). No es una muestra al azar: lleva más géneros raros que la web, y se revisó viendo la respuesta del programa. No la ha comprobado ninguna persona.

- De los **4** con subgénero que se pueden juzgar: correctos **50 %**, parcialmente correctos (algún subgénero de más) 25 %, incorrectos 25 %.
- Sin subgénero (pero en su familia): 1 · sin datos suficientes para juzgar: 1.
- Apartados al revisar las reglas: 2 (1 con razón, 1 probablemente por error).

Errores y su causa:

- A – *T3* (parcial): sobra uno
- A – *T7* (fuera mal): era country

## Discos por familia y subgénero

### Country · 3 discos

| Grupo | Subgénero | Discos |
|---|---|---:|
| Clásico | Honky Tonk | 4 |
| Clásico | outlaw | 1 |
| Otro | Cow Pop *(frontera)* | 0 |
| — | *sin subgénero* | 1 |

### Rock · 4 discos

| Grupo | Subgénero | Discos |
|---|---|---:|
| Duro | AOR | 1 |
| — | *sin subgénero* | 1 |

## Fuentes

| Fuente | Estado | Entradas leídas | Items | Menciones (con pareja / sin) | Discos en la web | Solo en esta fuente |
|---|---|---:|---:|---:|---:|---:|
| Revista | ✅ funciona | 0 | 4 | 2 / 6 | 2 | 1 |
| Sonda | ✅ responde | — | 0 | — | 0 | 0 |
| AOTY | ❌ bloqueo / verificación anti-bots | — | 0 | — | 0 | 0 |
| X | inventado | 3 | 0 | — | 0 | 0 |

MusicBrainz: 5 consultas · BLOQUEADO: 429. Bandcamp: 6 páginas · BLOQUEADO: captcha. Peticiones totales: 77.

Menciones (titulares sin artista/título claros): 8 leídas, 2 con pareja y 6 sin pareja (75 % descartadas). Solo informa: no cambia qué se decide.

Carga 123-1 · rama main.

Webs que respondieron con bloqueo o verificación anti-bots en esta ejecución:

- aoty: verificación
- otra: 403

## Descartes

| Motivo | Discos |
|---|---:|
| EP | 2 |
| tipo excluido | 2 |
| EP según MusicBrainz | 1 |

Lista completa en `data/descartados.json`.

## Etiquetas sin encajar y subgéneros propuestos

- Etiquetas en `data/mapeo_etiquetas.csv`: 7 · resueltas por el LLM: 3 · **pendientes: 3**.
- Las pendientes no tienen todavía respuesta del LLM (la Action semanal no tiene clave de API); se resuelven una sola vez en una sesión de Claude Code. Las más frecuentes:
  - «muy rara» (40 veces; p. ej. Ej 2)
  - «rara» (2 veces; p. ej. Ej 1)
  - «sin veces» (0 veces; p. ej. Ej 3)

**Subgéneros nuevos propuestos** (no se han creado; decide tú si se añaden a la taxonomía):

- **Otro: raro**: 9 apariciones (etiquetas: p3)
- **Cosmic Twang**: 5 apariciones (etiquetas: p1, p2)
