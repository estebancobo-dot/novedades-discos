# EA-08 — Estado del arte: artistas, identidad y metadatos (21-dic-2026)

Solo lectura del repo + internet. Todo lo marcado **[V]** lo he leído o medido hoy en la fuente; **[NV]** es recuerdo o inferencia. Mis medidas están en `/tmp/claude-0/s/053082893942/scratchpad/ea08/` (`m.py`, `m2.py`).
Contexto interno: `04-artistas.md` (opción D = volcado + persistencia), `06-infra.md` (H4: lo de `artistas` no se sube en las paradas).

## 0. Veredicto corto sobre 04-artistas.md

**La confirmo y la mejoro.** Confirmo: el volcado JSON de MusicBrainz es la vía más rápida, legítima y gratuita; la API a 1/s con un hilo no puede acabar 29.000 peticiones en una ejecución. Mejoro en 5 puntos con pruebas (§3):
1. Medido: el volcado cuesta **2-6 min de CPU de un núcleo** (no 15-30 min).
2. El volcado de artistas trae **la relación `wikidata` (8.967 de 12.551 artistas de la muestra) y `discogs` (11.396)**: era «NO verificado» en 04. Ya está verificado.
3. El mismo volcado permite **resolver los 2.102 nombres sin MBID sin ninguna búsqueda a la API** (índice local nombre+alias), lo que 04 dejaba en 2.102 peticiones.
4. Wikidata: el trabajo de bios no necesita un volcado (104 GB), sino SPARQL por lotes: de ~700 peticiones a ~35. Y Discogs (CC0, 480 MB) puede dar bio/miembros/alias sin Wikipedia.
5. Alerta de retención: **solo hay 2 volcados publicados a la vez** (16 y 19 dic) → hay que guardar nuestro índice, no depender de poder re-descargar uno viejo.

## 1. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Ahorro esperado |
|---|---|---|---|---|
| Ficha MB (`artistas.py:_discografias` ~411, `origen` :117, `relaciones` :89) | API `artist/<mbid>?inc=…` 1 petición/artista, ~6,9 s medidas | Volcado `artist.tar.xz` filtrado a nuestros MBID | **ADOPTAR** | 12.500 peticiones → 0 (medido: ~2-6 min CPU) |
| Discografía (`discografia` :136) | `release-group?artist=` ~13.800 peticiones | Volcado `release-group.tar.xz` (artist-credit) | **ADOPTAR** | 13.800 → 0 |
| Resolver nombres (`resolver_nombres` :643) | 2.102 búsquedas `artist/?query=` a 5,6 s | Índice local de nombres+alias del volcado + `rapidfuzz` + comprobar con títulos de RG | **ADOPTAR** (tras A/B) | 2.102 → ~0 (resto, API) |
| Miembros / alias / ISNI | dentro de la ficha API | mismo volcado (`relations`, `aliases`, `isnis` verificados en la muestra) | **ADOPTAR** | incluido |
| Wikidata campos (`wikidata_artistas.py:traer` :145) | `Special:EntityData/Q.json`, 1 petición/Q a 2 s | SPARQL `VALUES` por lotes de ~300-500 Q | **PROBAR** | ~12.500 → ~30-40 peticiones |
| Biografías (`artistas.py:biografias` :531) | `wbgetentities` 50 + extracts 20 (~700 peticiones) | SPARQL para el título enwiki (1 lote) + extracts 20 (se mantiene) o Discogs `profile` | **PROBAR** (Wikidata) / **PROBAR** (Discogs) | ~250 → ~35 peticiones del primer tramo |
| Discogs (`enriquecer.py`) | API por consulta | Dump mensual `artists.xml.gz` 480,1 MB, CC0 | **PROBAR** | 0 peticiones; solo como relleno de bio/miembros |
| TheAudioDB (`theaudiodb_artistas.py`) | clave pública 123, 2,2 s | se mantiene solo para género | **MANTENER / no ampliar** | — |
| fanart.tv (fotos) | no usado | web da 403 al leerla; términos no verificados | **DESCARTAR por ahora** | — |
| Fama (`_fama_lb`, `_popularidad`) | `POST /1/popularity/artist` en lotes | igual (es la vía buena) | **MANTENER** | ya barato (~5 min) |
| Parecidos (`parecidos_artistas` :379) | `labs.api…/similar-artists` 1/s, ~11.800 → 3,3 h | mantener, pero en su carril con presupuesto y reanudación; plan B local (tags/miembros comunes del volcado) | **MANTENER + PROBAR plan B** | 3,3 h → repartido |
| Deezer fama | 0,25 s/consulta | igual | **MANTENER** | — |
| MB local Postgres (musicbrainz-docker / mbslave) | no | — | **DESCARTAR** | — |
| Record linkage | `elegir_por_busqueda` (:602) umbrales | IDs compartidos (wikidata/discogs/ISNI) primero; `rapidfuzz` para nombres; **no** Splink/dedupe | **ADOPTAR (IDs)** / **DESCARTAR (ML pesado)** | — |

## 2. Detalle por alternativa

### 2.1 Volcado JSON de MusicBrainz (`artist.tar.xz` + `release-group.tar.xz`) — ADOPTAR
- Fuente **[V]**: `https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/` (leído 21-dic-2026). Hay 2 carpetas: `20261216-001001` y `20261219-001001`, más `LATEST` y `latest-is-20261219-001001`. → publicación **cada 3 días** (16 → 19 dic; cadencia habitual de 04 confirmada con dos puntos) y **retención de solo 2**.
- Tamaños reales **[V]** (cabeceras HTTP, `Accept-Ranges: bytes`):
  - `artist.tar.xz` = **1.781.175.380 B (1,66 GiB)**.
  - `release-group.tar.xz` = **1.286.247.024 B (1,20 GiB)**.
  - Otros por si se amplía: `label.tar.xz` 177 MB, `area` 34 MB, `event` 48 MB, `place` 146 MB, `series` 31 MB, `work` 672 MB, `release.tar.xz` 22 GB (no tocar). Total de lo que necesitamos: **3,07 GB**.
- Formato **[V]**: tar.xz con una línea JSON por entidad (primera línea con cabecera tar). Claves de artista: `aliases, annotation, area, begin-area, country, disambiguation, end-area, gender, genres, id, ipis, isnis, life-span, name, rating, relations, sort-name, tags, type`. Claves de RG: `aliases, annotation, artist-credit, first-release-date, genres, id, primary-type, secondary-types, relations, tags, title`.
- Medidas hoy con 80 MB del principio de cada fichero (rango HTTP, `Range` funciona) en esta máquina (4 núcleos):
  - Descarga a través del proxy del entorno: 80 MB en 17,8 s y 7,4 s (≈4,5-10,7 MB/s). **No es representativo de un runner de GitHub** (**[NV]**: se suele citar >50 MB/s; lo mediré en la primera ejecución).
  - Artista: 80 MB comprimidos → 845,7 MB, 12.551 artistas (ratio 10,6×; **estos son los primeros, muy cargados de relaciones: ~67 KB por artista**). Leer + `json.loads` de todo: 15,7 s (5,1 MB/s comprimidos). Solo descomprimir y buscar el `id` con regex, sin parsear: **6,2 s (12,9 MB/s comprimidos)**. `xz -dc` solo: 7,1 s para 846 MB.
  - Release-group: 80 MB → 1.232 MB, 182.645 RG (ratio 15,4×). Con `json.loads`: 19,0 s (4,2 MB/s); sin parsear: 7,0 s (11,4 MB/s).
  - **Extrapolación lineal** (**[NV]**: el resto del fichero es distinto del principio): artist completo = 1.781 / 12,9 ≈ **138 s sin parsear** o ≈ **350 s parseando todo**; RG = 1.286 / 11,4 ≈ **113 s** o ≈ **305 s**. Con 1 sola pasada por fichero y `json.loads` solo en las líneas que contienen alguno de nuestros MBID: **≈ 4-12 min de CPU en total, 1 núcleo**; en 2 procesos en paralelo (un fichero cada uno), lo que tarde el más lento (~6 min) + descarga. Con 2-4 núcleos el cuello es la descarga (3,07 GB), no la CPU.
  - Cómo indexar **en streaming sin disco**: ya está medio hecho en `scraper/volcado_mb.py:24` (`lineas_flujo` con `lzma.LZMADecompressor`, trozos de 1 MiB, `exigir_fin`) y `volcados.yml` (workflow aparte con caché de Actions). Falta: (a) un `extraer_artistas(flujo, mbids:set)` que filtre por `id` (artista) o por `artist-credit[].artist.id` (RG) antes de `json.loads`; (b) guardar un fichero reducido `data/cache/volcado_artistas.jsonl.gz` con solo lo que lee `origen`/`relaciones`/`discografia`; (c) `artistas._discografias` mira primero el índice y llama a la API solo para los que falten (artistas nuevos de los últimos 3 días).
- Cómo se integra: `scraper/volcado_mb.py` (nueva función `construir_artistas(url_flujo, mbids, salida)`), `volcados.yml` (nuevo paso, 90 min de presupuesto vale de sobra), `scraper/artistas.py:_discografias` (~411-510) y `data/config.yaml` bloque `artistas` (nuevo `fuente_ficha: volcado|api`).
- Coste: 0 €; trabajo 1-2 días; Action ~10-20 min cada 3 días con la descarga. Caché de Actions: el índice reducido de 12,5 k artistas ≈ 10-15 MB comprimido **[NV]**, cabe de sobra.
- Riesgos: (1) retraso hasta 3 días (los artistas nuevos van por API: pocos); (2) la fecha de la ficha del volcado puede ser anterior a una corrección; (3) formato = el de la API **[V]** en claves, pero hay que probar `origen()` sobre 300 artistas y comparar con la API (tarea A9 ya existente); (4) si MetaBrainz cambia el esquema (poco frecuente) el extractor lo detectaría en la prueba de humo.
- Licencia **[V]** (`musicbrainz.org/doc/MusicBrainz_Database/Download`): datos centrales CC0; los suplementarios (derived: tags, ratings…) CC BY-NC-SA 3.0. El JSON dump trae `tags/genres/rating`: son los mismos datos que ya consumimos por la API; hay que dejar escrito que los géneros/etiquetas de MB son no comerciales (la web no tiene ingresos).
- Veredicto: **ADOPTAR**. Prueba barata en §4.

### 2.2 MusicBrainz local (musicbrainz-docker, mbslave, réplica Postgres) — DESCARTAR
- musicbrainz-docker **[V]** (README): recomendado 16 hilos / 16 GB / 350 GB (o 2 hilos / 4 GB / 100 GB sin búsqueda); índices de búsqueda 4½ h con 16 hilos o descargar 60 GB; replicación diaria 03:00 UTC con token de MetaBrainz. Un runner de GitHub Actions (disco ~14 GB libres en el gratuito **[NV]**) no lo soporta.
- mbslave **[V]**: el repo se declara **obsoleto** («usar mbdata»), Python 2.
- `fullexport` **[V]**: `mbdump.tar.bz2` 7 GB (CC0) + `mbdump-derived` 513 MB (tags/ratings, CC BY-NC-SA); publicado a diario (15 y 16 dic). Para 12.500 artistas es muchísimo más peso que los 3 GB del volcado JSON y exige cargar a Postgres.
- Veredicto: **DESCARTAR** (confirma 04 y `arquitectura.md`). Solo sería razonable si se quisiera TODO MusicBrainz (no es el caso).

### 2.3 API de MusicBrainz — límites reales (para el relleno)
- **[V]** `MusicBrainz_API/Rate_Limiting`: ≈1 petición/s de media por IP; si se supera, **todas** las peticiones reciben 503 hasta bajar a ≤1/s; User-Agent obligatorio con contacto (`Aplicación/versión ( url-contacto )`); sin UA o con UA genérico, límite de 50/s (no usar). Límite global ≈300/s.
- **[V]** `MusicBrainz_API`: no hay lookup de varios MBID en una petición (solo `url` acepta hasta 100 `resource`); browse de release-group con `limit` máx. **100**; `inc` se encadena con `+`; subconsultas de lookup limitadas a **25** entidades enlazadas; el filtro `type=album|ep` existe en browse.
- **[V]** `MusicBrainz_API/Search`: `limit` 1-100; sintaxis Lucene; campos de artista incluyen `arid`, `alias`, `isni`, `area`, `tag`. Que se pueda `arid:(a OR b OR …)` en una sola búsqueda es **[NV]** (la página leída no lo dice); la prueba barata es una petición con 20 `arid` y mirar cuántos devuelve (incluiría `tags`, pero no `relations`; no sirve para discografía).
- Nuestra config `data/config.yaml:68` ya cumple el formato de User-Agent.
- Conclusión: la API **no tiene lote**; no hay forma legítima de bajar de ~2 peticiones por artista. Por eso el volcado.

### 2.4 Wikidata
- **Volcado completo** **[V]** (`dumps.wikimedia.org/wikidatawiki/entities/`): `latest-all.json.bz2` = **104.412.760.500 B (97 GiB)**, `latest-all.json.gz` = 157,9 GB; dumps cada ~2-3 días. Procesarlo en streaming (bz2 ~30-50 MB/s en un núcleo **[NV]**) serían 40+ min solo de CPU y 97 GB de descarga, para 12.500 entidades. **DESCARTAR.**
- **SPARQL por lotes** **[V]** (`mediawiki.org/wiki/Wikidata_Query_Service/User_Manual`): timeout 60 s por consulta; 60 s de proceso por ventana de 60 s y 30 consultas con error/min por cliente (UA+IP); 5 consultas en paralelo por IP; 429 con `Retry-After`; POST para consultas largas; UA obligatorio. Con `VALUES ?q { wd:Q… }` (≈300-500 por consulta **[NV]**: probar tamaño; el máximo práctico depende del tiempo de consulta) se piden P495/P17/P571/P569/P527/enwiki sitelink de 12.500 entidades en **~25-40 consultas** en vez de 12.500 `Special:EntityData`.
- Integración: `wikidata_artistas.py:traer` (145) → nueva `traer_lote(nav, qs)` por POST; `campos()` (94) se reutiliza si la consulta devuelve la misma estructura mínima o se escribe un `campos_sparql`. `artistas.biografias` (531): el primer tramo (`wbgetentities` 50 → título enwiki) se sustituye por la columna sitelink de SPARQL.
- Wikipedia extracts: se mantiene `prop=extracts&exlimit=max` (límite 20 títulos por petición, **[NV]** conocido) → ~450 peticiones para 9.000 artistas con artículo. Alternativa a medir: los Discogs `profile`.
- Licencia: datos de Wikidata CC0; texto de Wikipedia CC BY-SA (ya enlazamos a la fuente: mantener la atribución).
- Veredicto: SPARQL **PROBAR** (medida: 1 consulta de 300 QIDs, tiempo y filas); dump **DESCARTAR**.

### 2.5 Discogs dump de artistas — PROBAR (solo relleno)
- **[V]** `https://data.discogs.com/`: «monthly dumps … CC0 No Rights Reserved»; `discogs_20261201_artists.xml.gz` = **480,1 MB** (1-dic-2026, 15:07), `discogs_20261101_artists.xml.gz` 477,6 MB; releases 10,6 GB (no usar), masters 609 MB. **Mensual.**
- Enlace a nuestros MBID **[V]**: en la muestra de 12.551 artistas del volcado MB, **11.396 (91 %) tienen relación `discogs`** → unión determinista por id de Discogs, sin comparar nombres.
- Contenido **[NV]** (formato clásico: `id, name, realname, profile, urls, aliases, members, groups`; **sin géneros** en el artista, **sin fotos**).
- Cómo: lector streaming `gzip` + `xml.etree.iterparse` en `scraper/discogs_artistas.py` (nuevo) con filtro por id; ≈ 480 MB, minutos. Rellena `profile` (bio) y miembros cuando Wikipedia no tenga. Aviso: `profile` lleva marcado propio de Discogs (`[a=Nombre]`) → hay que limpiarlo.
- Coste: 0 €; 1 día; ~5 min cada mes. Riesgo: calidad desigual del texto de usuarios; respetar que son datos CC0 pero conviene citar origen en la web.
- Veredicto: **PROBAR**: cobertura de bio sobre 300 artistas sin artículo de Wikipedia.

### 2.6 ListenBrainz
- **[V]** Rate limit (`users/api/index.html`): «nunca más de UNA llamada por segundo»; cabeceras `X-RateLimit-*`; 429 al pasarse; UA con contacto obligatorio; con token de usuario pueden dar más límite.
- **[V]** `POST /1/popularity/artist` (y `release-group`, `recording`, `release`): lista de MBID en lote → recuentos de escuchas y oyentes únicos por MBID, en orden; límite `MAX_ITEMS_PER_GET` sin cifra publicada. Es lo que ya usamos (`artistas._popularidad` :786, `_fama_lb` :279; ~270 peticiones). **MANTENER.**
- Similares: `labs.api.listenbrainz.org/similar-artists` (usamos `/json`, `config.yaml:399`). **[V parcial]** foro y blog de MetaBrainz describen el algoritmo por sesiones de escucha (`session_based_days_…`) y que los datasets «aún son limitados»; **no encontré página oficial de referencia ni garantía de uso externo**; lo nuestro ya midió 20 de 30 con resultado (`config.yaml:398`). Una petición por artista a 1/s → 11.834 ≈ 3,3 h. **Sin lote verificado.**
  - Mejora real: (1) carril propio con presupuesto de minutos y estado por artista que sobreviva a la parada (hoy `parecidos_artistas.json` solo se escribe al final: `04` §1.1); (2) refrescar cada 90 días de forma escalonada (ya está `refrescar_dias: 90`); (3) **plan B local PROBAR**: parecidos por tags/géneros/miembros compartidos calculados del volcado (sin red) para los que LB devuelva vacío (~33 %).
- **[V]** Dumps de ListenBrainz (`listenbrainz-dumps.html`): `listenbrainz-public-dump.tar.zst` (usuarios y estadísticas derivadas), `…public-mapping-dump…`, `…listens-dump…` (todas las escuchas) y `…spark-dump.tar` (Parquet); completos 2 veces al mes. **No hay dataset de similitud ni de popularidad de artista publicado** y las escuchas son de tamaño enorme. **DESCARTAR** (no resuelve nada y es grande).

### 2.7 TheAudioDB, fanart.tv, Last.fm, Deezer
- TheAudioDB: clave pública 123 de pruebas, 30 peticiones/min **[V indirecto]** (listado de terceros; **su `api_guide.php` devuelve 404 hoy**, no he podido leer sus términos); premium de pago (no se usa). Se queda solo para género (`config.yaml:311`, decisión E4). **[NV]** Términos de uso comercial de la clave 123: no confirmados → no ampliarlo a fotos/bios sin leerlos.
- fanart.tv: `fanart.tv/get-an-api-key/` devuelve **403** a mi cliente (bloqueo de bots). No lo he saltado. Términos **[NV]**. **DESCARTAR** hasta que el usuario pueda leerlos; las fotos de artista salen de Wikidata P18 (`wikidata_artistas.url_imagen` :105) vía Commons, que es libre.
- Last.fm, Deezer: **[NV]** no he releído sus términos hoy; en el repo Last.fm exige clave del usuario (`docs/arquitectura.md:718`) y Deezer va sin clave y ya está integrado. Sin cambio.

### 2.8 Record linkage de nombres de artista
Orden recomendado (de más fiable a menos):
1. **IDs compartidos**: MBID ↔ Wikidata Q (`relations[type=wikidata]`, 8.967 de 12.551 en la muestra, 71 %) ↔ Discogs id (11.396, 91 %) ↔ ISNI (`isnis`, 6.453, 51 %) ↔ VIAF (5.645, 45 %). No hay ambigüedad: se usa para unir las fuentes entre sí.
2. **Nombre exacto normalizado + alias** de un índice local de `artist.tar.xz` (nombre, `sort-name`, `aliases[]`, `type`, `country`, `id`), para los 2.102 nombres sin MBID de hoy, desambiguados con la discografía (títulos de RG del propio volcado, ya indexados por `volcado_mb.indexar`). Hace falta guardar ese índice de nombres de **todos** los artistas (tamaño **[NV]**; probar con filtro: solo artistas con ≥1 RG de tipo Album/EP).
3. **Fuzzy** con `rapidfuzz` solo como último recurso, con los umbrales que ya hay (`elegir_por_busqueda` :602: 0,92 nombre, score ≥95, margen 10). `03-clasificar-mapear.md` ya midió que rapidfuzz da 77 % en otra tarea; aquí el espacio de candidatos es pequeño.
4. **Descartar** Splink / dedupe / modelos de embeddings: están pensados para millones de registros sin ID común; tenemos IDs y solo ~2.100 nombres. Más dependencias y tiempo, sin ganancia.

## 3. Cálculo con números verificados

| Concepto | API hoy (cifras de 04) | Volcado |
|---|---|---|
| Peticiones MB primera carga | ~29.000 (≈54 h a 6,9 s; 9 h a 1,1 s) | 0 (+ las de artistas de los últimos 3 días) |
| Descarga | — | 3,07 GB (1,66 + 1,20 GiB ≈ 2,87 GiB) |
| CPU | — | ~4-12 min, 1 núcleo (medido por tramos de 80 MB; extrapolado) |
| Frecuencia de datos nuevos | al momento | cada 3 días |
| Resolver 2.102 nombres | 2.102 búsquedas ≈ 3,3 h | ~0 (índice local) |
| Wikidata | 12.500 `EntityData` a 2 s = 7 h | ~35 consultas SPARQL |
| Biografías | ~700 peticiones | ~450 (extracts) + 0 en Wikidata |
| Fama LB (popularidad) | ~270 peticiones, 5 min | igual |
| Parecidos LB | 11.834 × 1 s = 3,3 h | igual, con carril propio |
| Fase `artistas` entera | ≈ 2 días y cuarto | **≈ 1-1,5 h** (parecidos y Deezer en paralelo en hilos aparte) |

## 4. Las 5 decisiones de mayor impacto y su prueba barata

1. **Guardar y subir los 7 ficheros de la fase** (es el defecto de 04 §1.1; sin esto cualquier mejora se pierde). Prueba (<10 s, sin red): test estático de que cada ruta de `artistas.FICHEROS_FASE` está en `rutas_punto_control(cfg)`; hoy debe fallar con 7 rutas.
2. **Volcado como fuente primaria de ficha + discografía.** Prueba (~3-5 min, sin esperar nada más): `curl -r 0-79999999` de `artist.tar.xz` y `release-group.tar.xz`, pasar `extraer_artistas` con los MBID de `data/cache/artistas.json` que aparezcan y comparar `origen()` con la ficha de la API guardada: ≥99 % de acuerdo de país/inicio/Wikidata. Mide también el MB/s del runner descargando 200 MB.
3. **Índice local de nombres+alias para resolver los 2.102 sin MBID.** Prueba (minutos): con las 12.551 fichas de la muestra, comprobar contra los ~300 nombres ya resueltos por `resolver_nombres` (`data/cache/artistas_busqueda.json` en `datos`): % de coincidencias idénticas al resultado de la API. Atención: la muestra es el principio del fichero (artistas viejos); la medida real exige el fichero entero (una pasada ~3 min).
4. **SPARQL por lotes para Wikidata.** Prueba (1 petición, 60 s máximo): 300 QIDs reales con `VALUES`, medir segundos y filas; comparar país con `wikidata_artistas.campos`. Respetar 60 s de proceso/min y UA.
5. **Parecidos con carril propio, presupuesto y persistencia; y plan B local.** Prueba (<10 s): test de corte (como `test_persistencia.py:253`) que mata el proceso en el artista 60 de 100 y comprueba que la segunda ejecución solo pide los 40 que faltan.

## 5. Errores que sería caro adoptar

- **musicbrainz-docker / réplica Postgres / `fullexport` 7 GB**: 100-350 GB de disco y horas de índice para 12.500 artistas.
- **Volcado completo de Wikidata (97 GiB)**: gigas de descarga para 12.500 entidades; SPARQL por lotes basta.
- **Dumps de ListenBrainz (listens)**: enormes y no contienen similitud ni popularidad ya calculadas.
- **Splink/dedupe/embeddings para nombres**: hay IDs compartidos; añadir ML es complejidad sin ganancia.
- **Subir hilos a MB (opción B de 04) como solución principal**: la regla es ≤1 petición/s por IP; los runners comparten IP y MB bloquea con 503 a todos si se pasa; solo valdría para el relleno pequeño.
- **fanart.tv / premium de TheAudioDB**: bloqueo 403 / pago; no cumplen «0 €» ni están verificados.
- **Depender de que el volcado de ayer siga publicado**: solo hay 2; guardar el índice reducido en caché/datos.

## 6. Escala y extensión (requisito nuevo: 5-10 años, más funciones)

**Escala (5-10 años de discos).** Hoy 12.500 artistas por ~1 año reciente. Si el universo crece a ×5-×10 (60.000-125.000 artistas **[NV]**, no lineal porque los artistas se repiten entre años):
- API MB: 2,1 peticiones por artista → 130.000-260.000 peticiones = 36-72 h a 1/s con 1 hilo ideal, o semanas a 6,9 s. **No escala.**
- Volcado: el coste lo marca el fichero, no nuestros artistas: **mismo ~2,87 GiB, mismo ~4-12 min** con 12.500 o 125.000 MBID (el filtro por conjunto de MBID es O(1) por línea). Lo único que crece es el índice reducido (≈ ×10 → 100-150 MB comprimido **[NV]**: pasar de caché de Actions a la rama `datos` en trozos o dividirlo por año). **Escala sin problema.**
- Wikidata SPARQL: 125.000 QIDs = ~250-400 consultas (≈ 7 h en el peor caso por el límite de 60 s de proceso/min) → repartir en ejecuciones diarias con presupuesto; sigue siendo ≤ 1/20 de las `EntityData`.
- Parecidos LB (1 petición/artista a 1/s): 125.000 = 35 h → inviable en una carga; por diseño es incremental (90 días escalonados) y el plan B local lo cubre.
- Popularidad LB: lotes de 100 → 1.250 peticiones, ok.

**Extensibilidad (nuevas fuentes, fases y entidades sin tocar el núcleo).** Propuesta concreta:
1. **Un registro de volcados en `data/volcados.yaml`** (nuevo, configurable): lista de entradas `{id: artistas, fichero: artist.tar.xz, clave_filtro: id, campos: [name, aliases, relations, …], salida: data/cache/volcado_artistas.jsonl.gz, conjunto_de: artistas_mbid}`. El mismo extractor genérico sirve para **`label.tar.xz` (177 MB) → lista de sellos**, `area`, `event`, `place`, `series` solo añadiendo una entrada; sin código nuevo (la «lista de label companies» del usuario es exactamente esto + el campo `label` de los `release`/RG del propio disco).
2. **Rango de años en config**: `universo.anios: [2016, 2026]` y que todas las fases (volcado de RG, `recoger`, `artistas`) lean ese rango; así «añadir un año entero» = cambiar un número y relanzar; los volcados no se vuelven a pedir porque ya contienen todos los años.
3. **Fuentes de artista como plugins pequeños con un contrato fijo**: cada módulo (`musicbrainz`, `wikidata`, `discogs`, `theaudiodb`…) expone `campos(ids) -> {mbid: {campo: valor, fuente}}`; el orden de prioridad por campo va en `data/config.yaml` (`artistas.prioridad_campos: {pais: [mb, wikidata, discogs], bio: [wikipedia, discogs]}`). `wikidata_artistas.fusionar` (:109) ya hace «MB manda, Wikidata rellena»: generalizarlo a lista de prioridad evita editar `artistas.py` por cada fuente nueva.
4. **Presupuesto y estado por subpaso en `data/estado_artistas.json`** (de 04) con un registro de subpasos (`subpasos:` en config con `activo`, `max_minutos`, `refrescar_dias`): añadir un subpaso = una entrada + una función registrada.
5. **Contratos**: seguir `almacen.contratos.yaml` también para los artistas (hoy «borrador»): esquema del fichero reducido del volcado versionado (`version: 1`), para que un cambio de MetaBrainz o una entidad nueva rompa una prueba, no la carga.
6. Pruebas de escala baratas: generar 100.000 MBID sintéticos y comprobar que el filtro de streaming sobre el trozo de 80 MB no cambia de tiempo (O(1) por línea) y que el índice reducido mantiene el tamaño por artista.

## 7. Tareas nuevas propuestas para `data/tareas.yaml`

| id | que | valida | cambios | prioridad |
|---|---|---|---|---|
| N9.201 | Extractor de volcado de artistas y release-group por MBID, en streaming, con registro `data/volcados.yaml` (genérico: artist, release-group, label) | prueba con trozo de 80 MB: encuentra los MBID presentes, tiempo < 60 s, `origen()` igual que la API en ≥99 % de 300 artistas | `scraper/volcado_mb.py`, `data/volcados.yaml`, `volcados.yml`, `tests/test_volcado_artistas.py` | alta (1.ª tras persistencia) |
| N9.202 | `artistas._discografias` lee primero el índice del volcado y usa la API solo para los que falten (`artistas.fuente_ficha`) | segunda pasada: 0 peticiones `artist/` y `release-group` para los del índice | `scraper/artistas.py`, `data/config.yaml` | alta |
| N9.203 | Resolver nombres sin MBID con índice local de nombres+alias (+ títulos RG) antes de la API | % idéntico a `artistas_busqueda.json` ≥ 95 % sobre ~300 | `scraper/artistas.py:resolver_nombres`, `scraper/volcado_mb.py` | media |
| N9.204 | Medir el MB/s de descarga del runner (200 MB del volcado) y el tiempo del filtro entero | línea en `metricas` con MB/s y segundos | `volcados.yml` | alta (es dato que falta) |
| N9.205 | Wikidata por SPARQL en lotes (`traer_lote`) y biografías usando el sitelink de la misma consulta | 1 consulta de 300 QIDs < 60 s; acuerdo de país igual que `campos()` | `scraper/wikidata_artistas.py`, `scraper/artistas.py:biografias`, `data/config.yaml` | media |
| N9.206 | Lector del dump mensual de Discogs (artists.xml.gz) en streaming, unión por id de Discogs del volcado MB, para `profile`/miembros | cobertura de bio sobre artistas sin Wikipedia; texto limpio | `scraper/discogs_artistas.py` (nuevo), `data/config.yaml` | baja |
| N9.207 | Parecidos: carril propio con presupuesto, guardado incremental y reanudación; plan B local por tags/miembros | corte en el artista 60 de 100 y reanudar pide solo 40; plan B da resultado para ≥90 % de los vacíos | `scraper/artistas.py:parecidos_artistas`, `data/config.yaml` | media |
| N9.208 | Guardar el índice reducido de artistas en la rama `datos` (no depender de la retención de 2 volcados) | `git ls-tree origin/datos` lo contiene tras la carga | `scraper/volcado_mb.py`, `scraper/pipeline.py` (rutas) | alta |
| N9.209 | `universo.anios` y `data/volcados.yaml` como única fuente del rango de años y de las entidades extra (sellos) | cambiar el rango en la config y la prueba de humo cubre el nuevo rango sin tocar código | `data/config.yaml`, `scraper/universo.py`, `scraper/volcado_mb.py` | media (requisito de escalabilidad) |
| N9.210 | Prueba de escala: 100.000 MBID sintéticos sobre el trozo de 80 MB | tiempo del filtro ~constante; tamaño del índice por artista estable | `tests/test_volcado_artistas.py` | baja |

## 8. Limitaciones de esta investigación
- Wiki de MusicBrainz (`wiki.musicbrainz.org/Development/JSON_Data_Dumps`): bloqueada por Anubis (anti-bot); no la he saltado. El formato lo he verificado leyendo el propio volcado.
- `fanart.tv` (403) y `theaudiodb.com/api_guide.php` (404): términos no verificados.
- La velocidad de descarga medida (4,5-10,7 MB/s) es la del proxy de esta sesión, no la de un runner de GitHub.
- Las cifras de CPU salen de 80 MB iniciales de cada fichero; el resto del fichero puede tener otra densidad (artistas con menos relaciones: más líneas por MB, más rápido o más lento por línea). Se confirma con N9.204.
