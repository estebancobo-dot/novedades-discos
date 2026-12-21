# Estado del arte — Recogida de novedades y fuentes (ea-03-recogida) · 21-dic-2026

Solo lectura del repo + comprobaciones por internet. **VERIFICADO** = leído o medido hoy en la fuente/ejecución; **NO VERIFICADO** = recuerdo o inferencia.
Informes internos leídos: `01-recoger.md` (no se repite lo ya dicho: candidatos perdidos, mbid de radares ignorado, `radar_musicbrainz` lento, huella con fecha, 503 por hilo).

## 0. Hallazgos nuevos medidos hoy (los más importantes)

1. **El volcado de MusicBrainz ya sirve de base de datos local y construirlo cuesta 8 min 44 s.** Registro del workflow `volcados.yml` (run 50627512871, 20-dic): descarga + indexado en streaming 12:51:52 → 13:00:36; 4.725.707 release-groups leídos, 526.834 guardados (2023+, Album/EP), 41 MB; el job entero 9 m 11 s. VERIFICADO.
2. **El JSON del release-group ya trae lo que hoy pedimos a la API**: en una muestra de 17.587 filas del `release-group.tar.xz` (volcado 20261219-001001) hay `tags`, `genres`, `first-release-date`, `primary-type`, `secondary-types`, `aliases`, `relations`, y dentro de `artist-credit` el artista con `id`, `country`, `tags`, `genres`, `aliases`. VERIFICADO (descargué 8 MB del principio). Nuestro índice (`scraper/volcado_mb.py:134` `escribir_reducido`) tira casi todo eso.
3. **`radar_listenbrainz` puede pedir 90 días por petición, no 7.** La documentación dice `days` máx. 90, `past`/`future`, `sort` (VERIFICADO en listenbrainz.readthedocs.io, misc.html). Prueba real: `fresh-releases/?days=90&release_date=2026-10-01` devolvió **77.694 releases (2026-07-03 → 2026-12-30), 33,7 MB, 1 petición**, cabeceras `X-RateLimit-Limit: 30`. Hoy `fuentes.yaml:825` usa `dias_por_peticion: 7` (≈16-110 peticiones). Cada item trae `release_group_mbid`, `artist_mbids`, `release_tags`.
4. **Deezer: sus términos de uso prohíben crear una base de datos o copia local del contenido (incluye metadatos) y exigen uso privado no comercial** (developers.deezer.com/termsofuse, III.4, III.1, leído hoy). Nuestro `radar_deezer` guarda `radar_deezer.json` y los datos pasan a la web. Es un riesgo de cumplimiento (no técnico) que ninguna tarea cubre bien; ver F3-38. VERIFICADO el texto; su aplicación a un uso concreto es una decisión de usted.
5. **Spotify**: `GET /browse/new-releases` se marcó «removed» en feb-2026 para apps en modo desarrollo; el changelog de dic-2026 revierte solo los «Get Several …» y no menciona New Releases. Además exige cuenta Premium del desarrollador (TechCrunch 6-feb-2026, solo resumen de búsqueda). → no depender de Spotify. VERIFICADO parcialmente.
6. **Límites de GitHub Actions que condicionan todo el diseño local**: runner público estándar 4 vCPU / 16 GB RAM / **14 GB SSD**; caché de repositorio **10 GB**, y se borra lo que no se usa en 7 días (docs.github.com, leído hoy). Nuestra caché ya es de 5,5-6,1 GB (01-recoger §2), o sea el 60 % del tope. VERIFICADO.

## 1. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Ahorro / mejora esperada |
|---|---|---|---|---|
| Emparejado `musicbrainz.py` (`_buscar_local` L228, `_buscar` L239) | índice 526k filas, solo coincidencia exacta título+artista (27,9 %); resto API Lucene | Índice SQLite local ampliado (gid, tags, géneros, artistas) + clave por artista + `rapidfuzz` sobre sus release-groups | **ADOPTAR (en 2 pasos; PROBAR primero el paso 2)** | hasta 50-70 % de consultas a 0 (estimado; medir con `volcado_mb medir`) |
| `radar_musicbrainz` (`radar.py:98`) | ≈4.500 llamadas, 65-82 min | Leer los mismos discos del índice del volcado (con `first-release-date`, tags) + LB para la última semana | **ADOPTAR** | −65…82 min, 0 llamadas |
| `radar_listenbrainz` (`radar.py:204`, `fuentes.yaml:825`) | 1 petición / 7 días | `days=90` (≈8 peticiones para 2 años) o 1 petición ±90 d | **ADOPTAR** (con tope de memoria) | de ≈16-110 a ≈4-8 peticiones; mismo contenido; no medido el tiempo (hoy 2 min) |
| `Item` / `enriquecer_mb` (`recoger.py:462`) | busca por texto aunque el radar traiga el mbid | Campo `mbid_rg` + consulta por gid en el índice local | **ADOPTAR** | 42 % de candidatos aceptados vienen de radares (01-recoger) |
| `artista()` (`musicbrainz.py:293`, 12.780 `art:` en frío) | 1 llamada por artista | `artist.tar.xz` (2 GB, VERIFICADO tamaño) en streaming a un índice reducido (id, país, tags, géneros, enlaces) | **PROBAR** | −12,8 k llamadas (≈3,5-4 h a 1,1 s) en frío; tiempo de construcción no medido |
| `_releases()` (`musicbrainz.py:260`, 17,5 k en frío) | 1 llamada por disco: sellos, idioma, enlaces, créditos, portada | `release.tar.xz` = **22 GB** (VERIFICADO): demasiado; alternativa: tablas del `mbdump.tar.bz2` (7 GB) que ya recorre `universo.py` | **PROBAR** (medida abajo) | −17,5 k llamadas (≈5 h) si sale bien; riesgo de 14 GB de disco |
| `universo.py` (tablas, 15-23 min) | descarga mbdump 7 GB para contar álbumes | Reutilizar el mismo recorrido para el índice (una sola descarga) | **PROBAR** | −1 descarga; unifica `volcado_mb.py` y `universo.py` |
| Portadas (`_releases` portada) | mira `cover-art-archive` por llamada | `mbdump-cover-art-archive.tar.bz2` (166 MB, VERIFICADO tamaño) → qué releases tienen portada | **PROBAR** | pequeño, barato |
| mbslave / musicbrainz-docker | — | no cabe | **DESCARTAR** | — |
| Discogs dumps (CC0) | no se usan | releases 10,6 GB .gz, artistas 480 MB, labels 88 MB, masters 609 MB (dic-2026, VERIFICADO) | **PROBAR solo labels** (para la lista de sellos futura) | nuevo dato, no ahorro |
| Wikidata / WDQS | no se usa | dump JSON (≈90 GB bz2 antes de jul-2025, NO VERIFICADO hoy) | **DESCARTAR** | el enlace ya viene en `relations` de MB |
| Spotify / Last.fm / iTunes | no se usan (Tidal/Deezer sí) | — | **DESCARTAR** como fuente de recogida | ver §2 |
| Caché HTTP (`http.py:523+`) | SQLite propia con ETag/Last-Modified ya implementada | hishel 1.x / requests-cache | **DESCARTAR** | ver §2 |
| Parseo HTML (`lectores.py:360`, bs4+lxml) | BeautifulSoup + lxml | selectolax | **DESCARTAR de momento** | el tiempo se va en esperas, no en parseo |
| Emparejado difuso | `rapidfuzz` ya fijado en `requirements.txt` (3.14.7) | Splink / dedupe / recordlinkage | **DESCARTAR** | ver §2 |

## 2. Detalle por alternativa

### A. Índice local del volcado de MusicBrainz (ampliarlo) — ADOPTAR
- Fuente: https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/ (listado 21-dic-2026: carpetas 20261216-001001 y 20261219-001001; `LATEST` de 16 bytes). Tamaños del 19-dic: `release-group.tar.xz` 1 G, `artist.tar.xz` 2 G, `release.tar.xz` **22 G**, `label.tar.xz` 177 M, `work` 672 M. VERIFICADO.
- Qué resuelve: sustituye búsquedas Lucene (1-2 llamadas × 2,39 intentos × 1,1 s) por consultas locales de coste cero.
- Medido: construcción 8 m 44 s para 4,7 M release-groups; el JSON pesa de media ≈6,4 KB por release-group en la muestra (NO es representativo de todo el volcado). Cuello: parsear JSON en Python (≈27 MB/s de salida, deducido de 8:44), no la descarga.
- Tamaño local (medido en muestra de 17.587 filas, SQLite con FTS5 de título y artista): ≈273 bytes/fila → **≈1,3 GB si se guardaran los 4,7 M release-groups** (extrapolado; la muestra puede estar sesgada); 2023+ Album/EP = 526.834 filas → ≈150 MB en SQLite (estimado) frente a 41 MB hoy en JSONL.gz. SQLite con FTS5 está disponible en el Python del repo (comprobado).
- Integración: `volcado_mb.py:134 escribir_reducido`: conservar `id`, `title`, `artist-credit[].artist.{id,name,country,tags,genres}`, `tags`, `genres`, `first-release-date`, `primary-type`, `secondary-types`; guardar en SQLite (`rg`, tabla por artista, índice por `gid`) en vez de dict en memoria; `Indice.cargar` y `buscar_local` consultan SQLite (hoy se carga entero en RAM: 14 s). `musicbrainz.py:228 _buscar_local`: primero por `gid` (radares), luego por artista + `_elegir` (umbral 0,86) y solo al final la API.
- Coste: 1-2 días de trabajo; Action ya existe (9 min semanales); 0 €.
- Riesgos: el volcado va con hasta 3-7 días de retraso (un disco dado de alta ayer no está): se cubre con LB (que lee la base viva) y con la API solo para lo que el índice no resuelve. El «no encontrado» del índice **nunca** debe cerrar un caso (ya es regla en `volcados.yml`).
- Licencia: datos de núcleo CC0 (`mbdump.tar.bz2`); `mbdump-derived`, `cover-art-archive`, `stats` CC BY-NC-SA 3.0 (musicbrainz.org/doc/MusicBrainz_Database/Download, leído hoy). Los JSON dumps: licencia no comprobada hoy (NO VERIFICADO; se supone la misma política).
- Veredicto: **ADOPTAR**. La prueba barata está en §3.

### B. `radar_musicbrainz` → desde el índice — ADOPTAR
Ver 01-recoger §4 D1. Con el índice ampliado, «discos con `first-release-date` en [hoy−21, hoy+180] y etiquetas nuestras» es una consulta SQL. Archivos: `radar.py:98 leer_radar` (nueva rama `origen: indice`), `fuentes.yaml` (id `radar_musicbrainz`). Ahorro 65-82 min (estimado de 01-recoger). Riesgo: el retraso de ≤7 días para lo recién dado de alta; LB lo cubre.

### C. ListenBrainz fresh releases con `days=90` — ADOPTAR
- Fuente: https://listenbrainz.readthedocs.io/en/latest/users/api/misc.html (leído 21-dic-2026) y llamada real (cabeceras `X-RateLimit-Limit: 30`, `X-RateLimit-Remaining: 29`, `Reset-In: 3` s). Robots de `listenbrainz.org` redirige con barra (no concluyente; la API está documentada para uso público).
- Integración: `radar.py:204 leer_radar_listenbrainz`, `dias_por_peticion` → 90; **ojo**: la respuesta es de 34 MB, hay que procesarla sin guardarla en `data/cache/http` (hoy la caché HTTP la guardaría entera: `http.py:545`). Para 2 años: ≈8 peticiones de ≈34 MB.
- Coste: 1 hora. Riesgo: memoria (≈34 MB de JSON → ≈300 MB de objetos Python, NO MEDIDO). Alternativa más segura `days=30`.
- Veredicto: **ADOPTAR** tras medir memoria y tiempo con 1 petición (§3).
- Escala: con 10 años serían ≈40 peticiones; sigue siendo trivial.

### D. `artist.tar.xz` a índice de artistas — PROBAR
Muestra de 1.114 artistas del principio: 74 KB/artista de JSON (muy cargado de `relations`; no es la media). Trae `tags`, `genres`, `country`, `relations` con URLs (discogs, rateyourmusic…). Sustituye `artista()` (`musicbrainz.py:293`). Tiempo de construcción **no medido**: 2 GB xz ≈ 2× el de release-group; si el parseo domina, ≈15-30 min (estimado, NO VERIFICADO). Cabe en un job de 90-320 min. Medida barata: ver §3-4.

### E. `release` (sellos, idioma, enlaces, créditos) — PROBAR con cautela
`release.tar.xz` 22 GB: parseo en Python ≈ 22× el de release-group ≈ 3 h (estimado); disco no hace falta (streaming), pero el job pasa de las 6 h si no se filtra antes de parsear. Alternativa: `mbdump.tar.bz2` (7 GB, tablas `release`, `release_label`, `label`, `language`, `l_release_url`, `url`…) que `universo.py` ya recorre en 15-23 min (VERIFICADO duración de los runs 48015604385 y 48037854845). Medida: añadir tablas a `TABLAS` en `universo.py:23` y ver cuánto sube el tiempo. Los créditos (`creditos_de`, `musicbrainz.py:~280`) necesitan relaciones artista-release (`l_artist_release`): más tablas.

### F. mbslave / musicbrainz-docker en Actions — DESCARTAR
- musicbrainz-docker README (leído hoy): espejo completo con búsqueda = 16 hilos, 16 GB RAM, **350 GB** de disco; sin búsqueda = 2 hilos, 4 GB, **100 GB**; reindexar Solr tarda 4,5 h con 16 hilos; réplica diaria 3 UTC; «15 GB» solo para desarrollo con muestra. El runner tiene 14 GB de SSD (docs.github.com, leído hoy) y 6 h máx. Imposible. mbslave (https://github.com/metabrainz/mbslave, no se pudo abrir hoy: 404) necesita además token gratuito de MetaBrainz para los paquetes horarios (mbslave docs, vía búsqueda; NO VERIFICADO de primera mano) y un Postgres con decenas de GB.
- Alternativa realista si alguna vez hace falta un espejo vivo: una máquina propia (fuera de GitHub). No es gratis ni cabe en las reglas.

### G. Discogs dumps — PROBAR solo `labels`
data.discogs.com (dic-2026): `discogs_20261201_*`: artists 480 MB, labels 87,8 MB, masters 609 MB, releases 10,6 GB (.gz XML); licencia CC0 (VERIFICADO leyendo la página). Para la futura **lista de sellos**: `labels.xml.gz` (88 MB) trae nombre, sub-sellos, perfil, URLs; se lee con `iterparse` en <5 min (estimado). Para discos nuevos no sirve (dump mensual con retraso de ≈15 días, p. ej. el de 1-ene-2026 se publicó el 15-ene). Veredicto: sellos sí; releases no.

### H. Wikidata — DESCARTAR
Dump JSON enorme (75,9 GiB bz2 en 2023, 90,4 GiB «normal» en 2025 según Phabricator; incidencia de jul-2025 con 4,9 GB; no verificado el estado actual). WDQS tiene límites de consulta (valor no verificado hoy). MusicBrainz ya enlaza el QID en `relations`.

### I. Servicios con API
- **Deezer** (términos leídos): uso privado y no comercial; prohíbe copia local del contenido (metadatos incluidos), entrenamiento de IA. → **riesgo de cumplimiento**; decisión del usuario; mantenerlo solo como señal efímera (no guardar `radar_deezer.json` en `datos`) o sustituirlo por LB+índice.
- **Spotify**: ver §0.5; **DESCARTAR**.
- **Last.fm**: solo uso no comercial; no hay cifra oficial de límite (última cifra «5 req/s» es de un agregador, NO VERIFICADO); pide cachear según cabeceras. No aporta novedades por fecha. **DESCARTAR** como recogida.
- **iTunes Search / Apple RSS**: no pude comprobarlo (la búsqueda se interrumpió). NO VERIFICADO. **DESCARTAR** hasta que alguien lo verifique.
- **Bandcamp** (https://bandcamp.com/terms_of_use, leído hoy): no menciona «scraping» ni «crawlers»; prohíbe guardar contenido para uso no personal/no comercial y remite a la «Acceptable Use and Content Moderation Policy» (no se pudo abrir: 404). Fuentes secundarias dicen que prohíbe minería de datos y entrenamiento de IA (NO VERIFICADO). Recomendación: mantener ≤1/4 s y no ampliar; lo que no se pueda justificar se pasa a «enlace desde MusicBrainz» (`relations`).

### J. Técnicas de scraping respetuoso
- ETag/If-Modified-Since: ya implementado (`http.py:545-552`); 0 respuestas 304 medidas el 20-dic (01-recoger §2), así que casi ninguna fuente lo envía. **hishel** (RFC 9111, 1.x, última versión vista 1.1.3, 6-nov-2025, vía piwheels; puede haber otra) y **requests-cache**: **DESCARTAR**: nuestra capa propia ya hace caché de 20 h, 404, robots y ritmo por servidor; cambiar de librería no quita peticiones.
- Feeds/WordPress REST: ya hay `rss` y `wp_rest` (9 fuentes). Falta pasar `louderthanwar` y `psychedelicbaby` a `wp_rest` (01-recoger §3).
- trafilatura / extruct / feedparser / selectolax / scrapy / crawlee: **DESCARTAR** (no verifiqué versiones salvo selectolax 1.0.2, oct-2026, fuente pepy). El tiempo de lectura (83 min) es espera por crawl-delay y por MB, no parseo; Scrapy/Crawlee traerían su propio planificador, duplicando `http.py`.
- **Splink / dedupe / recordlinkage**: pensados para millones de registros sin identificador común. Aquí hay un identificador (mbid) y un índice exacto; basta `rapidfuzz` (ya en `requirements.txt:rapidfuzz==3.14.7`). **DESCARTAR**.
- **Typesense / Elasticsearch**: ListenBrainz usa Typesense para su mapeo (listenbrainz.readthedocs.io, mapping.html, vía búsqueda); necesitan un servidor. SQLite FTS5 (comprobado en el entorno) cubre 5 M filas en ≈1,3 GB. **DESCARTAR**.
- **DuckDB** para leer los TSV del mbdump: NO VERIFICADO; el tar.bz2 se lee en streaming en Python, DuckDB no lo lee directo. **DESCARTAR** por ahora.

## 3. Cinco decisiones de mayor impacto (orden) y prueba barata

1. **Pasar el mbid de los radares al `Item` y consultar el índice por gid** (`lectores.py:31-52`, `radar.py:128/236`, `recoger.py:462`). Prueba (10 min, sin red): script que lea `data/cache/lecturas/radar_listenbrainz.json` y cuente cuántos de sus gid están en el índice descargado de la caché de Actions (`python -m scraper.volcado_mb medir`); si ≥90 %, ≈42 % de candidatos ya no usan red.
2. **Ampliar el índice (SQLite, tags, géneros, artistas, gid, FTS5) y sustituir `radar_musicbrainz`**. Prueba (15 min): `curl -r 0-25000000` del volcado → construir el SQLite con el código nuevo → comparar con `lecturas/radar_musicbrainz.json` (mismos discos o más).
3. **`days=90` en LB**. Prueba (2 min): 1 petición, medir segundos y pico de memoria (`/usr/bin/time -v`).
4. **Índice de artistas desde `artist.tar.xz`**. Prueba (10 min): descargar 100 MB del principio, medir artistas/s, extrapolar a 2,5 M (NO VERIFICADO el total) y comprobar que `tags/genres/relations` equivalen a lo que guarda `artista()` en 50 artistas al azar de `data/cache/musicbrainz.json`.
5. **Ampliar `universo.py` con tablas `release`/`release_label`/`label`/`language`/`cover-art-archive`** para quitar `_releases`. Prueba (20 min en Action, con `workflow_dispatch` y el humo): añadir 3 tablas a `TABLAS` y comparar el tiempo con los 15-23 min actuales; comparar sellos de 100 discos con los de la caché.
   Antes de todas: corregir la oleada de «no encontrado» semanal y los candidatos perdidos (01-recoger §0.1 y §5.3.2).

## 4. Errores aunque estén de moda
- **musicbrainz-docker/mbslave en Actions**: no cabe (350/100 GB frente a 14 GB) y no ahorra nada que el volcado no ahorre.
- **Splink/dedupe/Elasticsearch**: complejidad sin ganancia con mbid disponible.
- **Cambiar a httpx asíncrono / hishel / Scrapy**: el límite es 1 petición/s a MB, no el cliente.
- **Guardar la respuesta de 34 MB de LB en la caché HTTP** (se llenaría la caché de 10 GB, que se borra a los 7 días sin uso).
- **Usar Spotify o Last.fm como fuente**: acceso inestable o términos restrictivos.
- **Bajar `release.tar.xz` entero cada semana**: 22 GB, ≈3 h de parseo (estimado) para sacar lo que 17 k llamadas puntuales dan.
- **Dar por buena una respuesta «no encontrado» del índice**: el volcado va con retraso.

## 5. Escala y extensión (requisito del usuario: 5-10 años, más funciones)

Comportamiento con más años (todo extrapolado de 2023+ = 526.834 filas, 41 MB, VERIFICADO):
- **Tamaño del índice**: ≈14 MB/año en JSONL.gz → 10 años ≈ 140 MB (estimado; los años antiguos tienen menos tags y menos altas, posiblemente menos). En SQLite con FTS5 ≈ 0,5-1 GB para 10 años. Cabe en la caché de 10 GB, pero hay que **dar prioridad**: quitar la caché HTTP (6,1 GB) del paquete o recortarla.
- **Tiempo de construcción**: no depende de los años; depende del volcado entero (8:44 hoy; se lee todo igual). Cambiar `volcados.desde_anio` (`config.yaml:605`) no cuesta tiempo extra, solo más filas guardadas.
- **Colisión con la ventana de recogida** (`recoger.py:233`, `desde = 2025-01-01`): ampliar a 2020 implicaría releer fuentes de 5 años (crawl-delay: louderthanwar 58 min por 286 páginas; psychedelicbaby 50 min). Para años enteros antiguos hay que **leer de los volcados, no de las webs**: LB `days=90` ≈8 peticiones por 2 años, e índice local. Las webs de crítica solo en incremental.
- **Cuello de botella real con años nuevos = emparejado de los discos nuevos con MB**: 61 k consultas para 2025 (01-recoger). 5 años = ≈150 k consultas (≈1,9 días a 1 consulta/s sin desperdicio, estimado). Solo viable si el índice local resuelve la mayoría: por eso las decisiones 1, 2, 4 y 5 son requisito de escala, no mejoras.
- **Reanudación**: con más años la lectura de fuentes se parte por año/mes en el fichero de lectura (clave `(fuente, año)`), no por fuente entera; así añadir un año no invalida los demás (hoy la huella de `recoger.py:88-91` incluye `lectura_desde`).
- **GitHub**: caché 10 GB y eliminación a los 7 días sin uso: un índice que no se use una semana desaparece; `volcados.yml` ya lo regenera los domingos.

Cómo añadir cosas sin tocar el núcleo (extensibilidad/configuración):
- **Fuente nueva**: ya es solo una entrada en `data/fuentes.yaml` si usa un lector existente (`lectores.py:841 LECTORES`). Debilidad: los radares están **escritos a mano** en `leer_fuente` (`lectores.py:846-850`, un `if` con 3 nombres). Recomendación: un registro único `LECTORES` con `@lector("nombre")` (decorador) también para radares y para lectores de volcado, y un `contrato` de `ResultadoFuente` (ya existe `data/contratos.yaml`).
- **Entidad nueva (sellos / label companies)**: crear un «origen» genérico `volcado` con lista de tablas/campos en YAML (`data/volcados.yaml`: `entidad: sello`, `origen: discogs_labels` o `musicbrainz label.tar.xz` 177 MB, `campos`, `clave`), que construye una tabla en el mismo SQLite (`entidad_sello`). Así `volcado_mb.py` y `universo.py` se unifican en un constructor con tablas declaradas en config. Para sellos: `label.tar.xz` de MB (177 MB, VERIFICADO) y `discogs_labels.xml.gz` (88 MB, CC0, VERIFICADO) cubren el 100 % sin llamadas.
- **Fase nueva**: la lista de fases ya vive en `pipeline.py`; añadir una fase de «sellos» debería ser una entrada en config + un módulo con `ejecutar(cfg)` y un contrato de entrada/salida (los 14 fases ya tienen `scraper/<fase>.py`); falta comprobarlo, NO VERIFICADO si el orden está en YAML o en código (no lo leí).
- **Cumplimiento por fuente en YAML**: campo `terminos: {uso: ..., revisado: fecha, decision: ...}` en cada fuente; un test que falle si falta `revisado` (cubre F2-21/F1-46).
- **Todo configurable**: años (`volcados.desde_anio`), tipos (`volcados.tipos`), tablas y campos del índice, `dias_por_peticion`, ventana, etiquetas de interés → `data/*.yaml`; nada de nombres de géneros o de sellos en el código.

## 6. Tareas nuevas para `data/tareas.yaml`

| id | que | valida | cambios | prioridad |
|---|---|---|---|---|
| N9.201 | `Item.mbid_rg` desde los radares y consulta por gid en el índice | la misma prueba `test_n981h_rendimiento` con y sin mbid: menos llamadas; medir % de gid del radar presentes en el índice | `lectores.py:31-52`, `radar.py:128,236`, `recoger.py:462`, `data/contratos.yaml` | P0 |
| N9.202 | Índice del volcado en SQLite (gid, tags, géneros, artistas, FTS5), columnas configurables | índice de la muestra de 25 MB: mismos discos que el JSONL actual y ≥ filas con tags; `python -m scraper.volcado_mb medir` ≥ 50 % local | `volcado_mb.py:134`, `musicbrainz.py:228`, `volcados.yml`, `config.yaml:603` | P0 |
| N9.203 | `radar_musicbrainz` con origen `indice` (sin red) | mismos discos o más que `lecturas/radar_musicbrainz.json`, 0 llamadas | `radar.py:98`, `fuentes.yaml` | P0 |
| N9.204 | `radar_listenbrainz` con `dias_por_peticion: 90` y sin guardar en la caché HTTP | 1 petición: segundos y memoria máxima; mismos `release_group_mbid` que con 7 días | `radar.py:204`, `fuentes.yaml:825`, `http.py` (opción `sin_cache`) | P1 |
| N9.205 | Índice de artistas desde `artist.tar.xz` | 50 artistas: iguales `generos/etiquetas/enlaces/pais` que `artista()`; tiempo medido | `volcado_mb.py` (nuevo `descargar --tabla artist`), `musicbrainz.py:293` | P1 |
| N9.206 | Ampliar `universo.py` a tablas de `release`, `release_label`, `label`, `language`, portada CAA | 100 discos: mismos sellos/idioma/portada que `_releases`; tiempo del job medido | `universo.py:23`, `musicbrainz.py:260` | P1 |
| N9.207 | `volcados.yaml` genérico: una entidad por entrada (disco, artista, sello) con origen, tabla y campos; unir `volcado_mb.py` y `universo.py` | añadir `sello` solo editando YAML y ver `entidad_sello` creada; test de contrato | `data/volcados.yaml` (nuevo), `scraper/volcados.py` | P1 |
| N9.208 | Lista de sellos: `labels.xml.gz` de Discogs (CC0) + `label.tar.xz` de MB | emparejar 50 sellos de la web con ambos; cobertura medida | nuevo `scraper/sellos.py`, `data/fuentes.yaml` | P2 |
| N9.209 | Decisión de cumplimiento Deezer: no guardar su contenido en `datos` o pasarlo a señal efímera; registrar en `terminos:` de la fuente | test: ningún campo de `radar_deezer` llega a `site/data`; campo `terminos.revisado` obligatorio | `radar.py:248`, `fuentes.yaml`, `tests/test_terminos.py` | P0 (usuario decide) |
| N9.210 | Lectura de fuentes por `(fuente, año)` y huella sin fecha de hoy | cambiar `desde_anio` no invalida otros años; reanudar a otra hora no relee | `recoger.py:88-127,233` | P1 |
| N9.211 | Registro de lectores con decorador (incluidos radares) | añadir un lector de prueba sin editar `leer_fuente` | `lectores.py:841-852`, `radar.py` | P2 |
| N9.212 | Medir el índice con 5-10 años: filas, MB, tiempo de construcción y de consulta | `volcados.desde_anio: 2016` en una ejecución manual; informe en el resumen del job | `volcados.yml` (escribir tiempos en `$GITHUB_STEP_SUMMARY`) | P2 |

## 7. No pude verificar (para que nadie lo dé por hecho)
Licencia de los JSON dumps; tiempo de `artist.tar.xz` y de `release.tar.xz`; existencia de `mbslave` en GitHub (404 hoy); Acceptable Use de Bandcamp (404); iTunes/Apple RSS (búsqueda cortada); versiones de trafilatura, feedparser, extruct, Splink; límite real de peticiones de LB (solo se vio `X-RateLimit-Limit: 30`); memoria de procesar 34 MB de JSON; solape LB↔MB.
Peticiones hechas hoy: un puñado a `data.metabrainz.org` (listados + dos descargas parciales de 8 MB), `api.listenbrainz.org` (2 peticiones), `data.discogs.com` (listado), `developers.deezer.com`, `bandcamp.com`, Spotify docs, GitHub docs.

Fuentes: data.metabrainz.org/pub/musicbrainz/data/{json-dumps,fullexport}/ (21-dic-2026); musicbrainz.org/doc/MusicBrainz_Database/Download; github.com/metabrainz/musicbrainz-docker; listenbrainz.readthedocs.io/en/latest/users/api/misc.html; data.discogs.com; developers.deezer.com/termsofuse; bandcamp.com/terms_of_use; developer.spotify.com/documentation/web-api/references/changes/december-2026; docs.github.com (dependency-caching, github-hosted-runners); registros de Actions 50627512871, 48037854845, 48015604385.
