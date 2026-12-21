# Estado del arte — Reseñas, críticas y popularidad (21-dic-2026)

Solo lectura del repo + internet. **VERIFICADO** = leído en la fuente en esta sesión; **NO VERIFICADO** = recuerdo o inferencia.
Lo que ya dicen los informes 02 y 04 (tiempos, bugs, tareas) no se repite.

## 0. Hallazgos nuevos con datos propios (`data/discos.json` local del 14-dic, 17.281 discos)

Cobertura de reseña (≥1 reseña): **5.680 / 17.281 = 32,9 %**.

| Corte | Discos | Con reseña | % |
|---|---:|---:|---:|
| Todos | 17.281 | 5.680 | 32,9 |
| Oyentes del disco (ListenBrainz) ≥ 1 | 9.979 | 3.364 | 33,7 |
| ≥ 10 oyentes | 6.930 | 2.801 | 40,4 |
| ≥ 50 oyentes | 3.955 | 1.770 | 44,8 |
| ≥ 100 oyentes | 2.769 | 1.362 | 49,2 |
| ≥ 500 oyentes | 746 | 508 | 68,1 |
| Artista con ≥ 10.000 oyentes | 2.332 | 756 | 32,4 |
| Sin familia `synthdark` | 14.025 | 5.502 | 39,2 |
| ≥10 oyentes **o** ≥2 fuentes no radar (criterio A) | 8.008 | 3.678 | **45,9** |

Por familia: country 54,9 % (2.345), blues 56,9 %, folk 45,9 %, metal 43,8 %, hardrock 35,1 %, punkgarage 26,0 %, indiepop 23,2 %, rock 23,1 %, **synthdark 5,5 % (3.256 discos, 178 con reseña)**.
Reseñas por vía: wikipedia 4.306, angrymetalguy 1.114, americanahighways 954, americanauk 932, distortedsound 705, bluesblast 443… busqueda_inversa 26, anydecentmusic 193.

1. **La fama del artista NO predice la reseña** (≈32 % plano de 0 a 50.000 oyentes) pero **la del disco sí** (33 → 68 %). 1.576 discos de artistas con ≥10.000 oyentes siguen sin reseña: objetivo de la búsqueda dirigida (`busqueda_inversa --famosos`, `config.yaml:283`), mejor que «últimos 150 días».
2. **El cuello de botella es el catálogo:** `synthdark` es el 19 % y casi ninguna revista del registro lo cubre.
3. **«Con fuente editorial = 61 %» (informe 02) es un denominador circular** (una reseña cuenta como fuente). No sirve (§4).

## 1. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Mejora esperada |
|---|---|---|---|---|
| `criticas_wikipedia.py:307` | `Album ratings`+`Music ratings`, API MediaWiki, lotes de 20 | Igual; lote 50; Wikidata P444 solo si hay datos de álbum | MANTENER; PROBAR P444 (1 SPARQL) | −3 min en frío; P444 no medida |
| `busqueda_inversa.py` | Buscador `?search=` de WordPress por revista y disco | **Índice local por revista** (posts con `after/_fields` o sitemap) y casado en memoria | PROBAR | peticiones ∝ posts, no discos×revistas; acierto no medido |
| `busqueda_inversa.py:92` `es_resena` | Lista negra regex | Lista blanca URL/categoría + JSON-LD `Review` | ADOPTAR | menos falsos positivos (2 casos reales) |
| `busqueda_inversa.py:36` `coincide` | artista+título en el titular | Reglas + NLI `deberta-v3-*-zeroshot-v2.0-c` solo dudosos | PROBAR tras reglas | no medida |
| `resenas.py:48` `nota_10` / `medios_lectores.py` | texto «x/N» y lectores a medida | JSON-LD `reviewRating` con `bestRating/worstRating`; trafilatura (fecha/título) | ADOPTAR JSON-LD; PROBAR trafilatura | menos selectores a mano |
| `resenas.py:130` `nota_agregada` | media ponderada, ≥3 medios | normalización por medio + encogimiento bayesiano | PROBAR offline | nota estable con 3 reseñas |
| AllMusic/Clash/AOTY/RYM bloqueadas | descartadas | Common Crawl / Wayback (solo histórico) | DESCARTAR para novedades | ~0 |
| Búsqueda web (API) | ninguna | Brave/Bing/Google | DESCARTAR | — |
| `popularidad.py`, `artistas.py:279` | ListenBrainz por lotes | igual; `inc=ratings` de MB como señal aparte | MANTENER | — |
| `cobertura_resenas` `resenas.py:206` | % sobre todo el catálogo | denominador «con señal» independiente | ADOPTAR (decide el usuario) | 33 → ~46 % sin reseñas nuevas |

## 2. Detalle por alternativa

### 2.1 Wikipedia «Professional ratings» (`{{Music ratings}}`, antes `{{Album ratings}}`)
- Fuente: espejos de la documentación (búsqueda 21-dic-2026; no se leyó la página oficial). VERIFICADO: existe `Music ratings`, cada nota exige cita, título por defecto «Professional ratings», campos de agregadores. NO VERIFICADO: parámetros exactos.
- Ya es la vía nº1 (4.306 reseñas). Ya acepta ambas plantillas (`criticas_wikipedia.py:307`, `config.yaml:231`). Solo cubre discos con artículo: no mueve a los «solo radar». Texto CC BY-SA (NO VERIFICADO aquí): ya enlazamos a la cita.
- Escala: 3 páginas de lista por año (`config.yaml:230`); 10 años ≈ 30 páginas + ~14.000 artículos / 20 por lote ≈ 700 peticiones × 2 s ≈ 25 min en frío una sola vez; después incremental (caduca por edad, `motivo_lectura` `:215`). Añadir un año = añadirlo a la lista en config.
- Veredicto: MANTENER + caché negativa de artículos inexistentes + reintento de lote con `maxlag`.

### 2.2 Wikidata P444 «review score» (+ P447)
- Fuente: https://citygraph.abudhabi.nyu.edu/wiki/Property:P444 (copia, 21-dic-2026). VERIFICADO: existe, se usa con P447, hay bot para videojuegos con OpenCritic. NO VERIFICADO: uso en álbumes.
- PROBAR con 1 SPARQL de recuento (5 min). Si <1.000 álbumes, DESCARTAR.

### 2.3 MusicBrainz: enlaces «review» y valoraciones
- Fuentes: https://musicbrainz.org/doc/MusicBrainz_API y espejo https://music.kde.cs.tsukuba.ac.jp/relationships/release_group-url (21-dic-2026). VERIFICADO: release-group↔URL admite el tipo «review»; `inc=ratings` existe; 1 llamada/s y User-Agent propio. NO VERIFICADO: cuántos enlaces hay; campos de `ratings`.
- Encaje: `musicbrainz.py:183-195` ya pide relaciones; falta convertir las URL tipo review en reseña con `medio_id`. Red extra ≈ 0. PROBAR (contar en caché cuántos de los 17.281 traen review-URL; 10 min).
- `ratings` = valoración de usuarios, no de crítica: señal aparte, nunca en la cifra de cobertura.
- Escala: sale del mismo pedido de MB que ya se hace; no añade peticiones.

### 2.4 ListenBrainz
- Fuente: https://listenbrainz.readthedocs.io/en/latest/users/api/popularity.html (21-dic-2026). VERIFICADO: POST `/1/popularity/release-group|artist|recording|release` en lote → `total_listen_count`, `total_user_count`; sin datos `null`; GET top release groups por artista. Máximo de lote no publicado.
- `popularidad.py:21-49` ya lo usa bien. MANTENER. Se usa como **denominador**, no numerador.

### 2.5 Localizar la reseña de un disco en una revista sin buscador
- **a) `?search=` de WordPress (hoy).** Fuente: https://developer.wordpress.org/rest-api/reference/posts/ (21-dic-2026). VERIFICADO: `search`, `search_columns`, `after`, `before`, `categories`, `per_page` (defecto 10; máximo no figura; ~100 en la práctica, NO VERIFICADO). Falla por ruido (bluesblast 0/106).
- **b) Índice local por revista (propuesta).** Bajar una vez `/wp-json/wp/v2/posts?after=…&_fields=link,title,date,categories&per_page=100` o el sitemap, guardarlo y casar artista+título en memoria contra todos los discos. Cambios: `busqueda_inversa.py` (función `indice_revista`, `buscar` consulta el índice), `config.yaml → busqueda_inversa.modo: indice|buscador`. Riesgo: categorías distintas por revista; robots debe permitir `/wp-json/` (Louder Than War y Regen lo vetan: no se toca). PROBAR con americanahighways (954 reseñas conocidas = verdad de referencia gratis).
- **c) Lectores Pitchfork/Consequence** (`data/medios.yaml:56-76`): ADOPTAR y medir una vez; ganancia pequeña en novedades pequeñas.
- Escala: coste del índice ∝ nº de posts de la revista (WP 100/pág.); 10 años de una revista de 30.000 posts ≈ 300 peticiones ≈ 10 min a 2 s, una sola vez, luego solo lo nuevo (`after=`). El buscador actual ∝ discos × revistas: informe 02 da 112.251 preguntas para todo el catálogo (17 revistas) y la más cargada ~4,4 h en 365 d; con 60.000 discos sería inviable. **El índice local es el único diseño que escala a 5-10 años.**

### 2.6 Common Crawl, Wayback, GDELT en revistas muertas o bloqueadas
- **Common Crawl.** https://commoncrawl.org/faq (21-dic-2026). VERIFICADO: CCBot lee robots.txt antes, respeta Crawl-delay, un Disallow a CCBot lo excluye; hay registro de exclusión; el endpoint CDX está muy limitado (bloqueos de 24 h, sin multihilo ni proxies); para volumen, Athena/Spark. Índice Parquet en `https://data.commoncrawl.org/cc-index/table/cc-main/warc/` (VERIFICADO por búsqueda; DuckDB lo lee por HTTP; lectura fría de todo el crawl es lenta). Nombre de columna `url_host_registered_domain`: NO VERIFICADO.
  - Honesto: solo contiene lo que CCBot pudo pedir entonces. Consultarlo no toca el servidor de la revista, pero si hoy bloquea CCBot es señal de no querer ser archivada. **VERIFICADO: AOTY y Metacritic bloquean CCBot por nombre** (robots.txt 21-dic-2026) → fuera. Los recientes (150 días) normalmente aún no están (NO VERIFICADO). Sirve para histórico, no para novedades.
- **Wayback CDX.** https://github.com/internetarchive/wayback/tree/master/wayback-cdx-server (21-dic-2026). VERIFICADO: `url`, `matchType`, `filter`, `collapse`, `from/to`, `limit`, `output=json`; la página no habla de límites ni robots. Nieman Lab (ene-2026): NYT y Gannett bloquean `archive.org_bot`; The Guardian se excluyó de las API del Wayback. Para revistas grandes no se puede contar con ello; para una revista muerta pequeña, sí, como lectura de unas pocas capturas, no consulta por disco.
- **GDELT DOC 2.0.** https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ (21-dic-2026). VERIFICADO: ventana móvil de 3 meses, `domain:`, salida URL+título RSS/JSONFeed; sin datos de límites. Cubre prensa general, no revistas de nicho. DESCARTAR.
- **Respuesta honesta:** con CC/Wayback no se cubren revistas bloqueadas hoy (AllMusic, Clash, AOTY, RYM) sin ir contra su intención y sin resultados útiles para 2026. Para esos medios la vía legítima es solo Wikipedia (AllMusic 444, Clash 252 reseñas en el repo). **No es la palanca.**

### 2.7 Extracción de nota y texto
- **JSON-LD Review.** https://schema.org/Rating y https://developers.google.com/search/docs/appearance/structured-data/review-snippet (21-dic-2026). VERIFICADO: `Review → reviewRating → ratingValue/bestRating/worstRating`, `author`. Ya lo usa Pitchfork/Consequence. Mejora: leer siempre `bestRating/worstRating` en `nota_10` (`resenas.py:48-60`). ADOPTAR.
- **trafilatura.** https://trafilatura.readthedocs.io/en/latest/ (21-dic-2026). VERIFICADO: Apache-2.0 (GPL antes de 1.8.0), texto principal, título, autor, **fecha**, categorías, descubrimiento por sitemaps y feeds. NO VERIFICADO: JSON-LD, versión actual. PROBAR solo fecha+título en 100 páginas ya en caché. Escala: ms por página; dependencia única y pura Python.
- `newspaper`: DESCARTAR (NO VERIFICADO su mantenimiento). `extruct`: reserva si el JSON-LD a mano no basta.

### 2.8 Servicios de búsqueda web «gratis»
- Búsqueda 21-dic-2026 (algunas páginas son blogs comerciales). Bing Search API retirada el 11-ago-2025 (Microsoft Learn, VERIFICADO en el título/snippet). Google Custom Search JSON API cerrada a nuevos clientes desde ene-2026 y apagada el 1-ene-2027 (varias páginas; NO VERIFICADO en Google). Brave quitó el plan gratis en feb-2026: crédito de 5 $/mes con tarjeta y atribución (NO VERIFICADO en Brave).
- DESCARTAR todos (tarjeta/dinero/cierre). SearXNG o scraping de Google: contra términos y captchas; prohibido.

### 2.9 ¿Es una reseña del disco X?
1. **Reglas:** URL/categoría con `review`; JSON-LD `@type: Review` con `itemReviewed` que casa; excluir `live-review|reader|pick|gig|concert|best-of|interview`; título = artista solo con `review` en la URL.
2. **Fecha ±120 días** (ya, `busqueda_inversa.py:36-45`).
3. **NLI solo en dudosos:** `MoritzLaurer/deberta-v3-base-zeroshot-v2.0-c` (https://huggingface.co/MoritzLaurer/bge-m3-zeroshot-v2.0 y fichas hermanas, 21-dic-2026). VERIFICADO: familia v2.0 de 2024; los `-c` usan solo datos de uso comercial; licencia MIT; corre en CPU. Tamaño y velocidad: NO VERIFICADO (estimo 0,1-0,3 s/texto; a medir). Cachear el modelo con `actions/cache`.
- Veredicto: reglas ADOPTAR ya; NLI PROBAR sobre las 50-100 coincidencias revisadas (I5).

### 2.10 Nota agregada sólida
Hoy `resenas.py:130`: media ponderada (pesos todos 1,0 en `medios.yaml`), mínimo 3 medios, un medio cuenta una vez. Mejoras (conocimiento general, NO verificado en fuente nueva; se prueban con nuestros datos): (a) normalizar por medio (z-score o percentil); (b) encogimiento bayesiano `(v/(v+m))·R + (m/(v+m))·C` con C media global y m≈3; (c) mostrar `n_medios`; (d) pesos calibrados por correlación de cada medio con la mediana del resto, guardados en `data/medios.yaml`. PROBAR offline en minutos.

### 2.11 Agregadores externos y proyectos abiertos
- Metacritic robots (21-dic-2026): VERIFICADO `*` no veta `/music/`, sin Crawl-delay, veta CCBot/GPTBot/SemrushBot por nombre; sitemaps listados no son de música. El repo registra 403 en la ficha (`docs/arquitectura.md:793`) y la regla es no saltar desafíos → DESCARTAR. AOTY: robots veta CCBot/ClaudeBot/GPTBot/anthropic-ai (VERIFICADO), términos dan 403 → DESCARTAR. AnyDecentMusic robots: 503, no verificable. RYM: no consultado; descartado en el repo.
- Proyectos GitHub (búsqueda 21-dic-2026, no auditados): `nsgrantham/pitchfork-reviews`, `egimenos/albums-reviews`, `baronsmv/musiclists` (GPL-3.0), `tomsitter/AlbumReviewScraper`. Son scrapers puntuales; ninguno resuelve «emparejar disco con reseña sin buscador» de forma reutilizable. DESCARTAR; GPL no se copia.

## 3. Escala y extensión (5-10 años de discos y módulos nuevos)

Supuesto: hoy ~17.300 discos (≈ 2024-2027, ~5.700/año; estimación) → 5 años ≈ 30.000, 10 años ≈ 60.000. Cifras de red de los informes 02/04 y mías; no medido a esa escala.

| Pieza | Con 10 años | Cómo escala | Recomendación |
|---|---|---|---|
| Wikipedia críticas | +700 peticiones una vez (~25 min), luego incremental | lineal en artículos, lotes de 20-50 | añadir año = añadir línea en `config.yaml` (`listas_anuales`/años); lote 50 |
| Búsqueda inversa por buscador | discos × revistas (112.251 preguntas hoy en todo el catálogo; ~4× con 60k discos) | **no escala** | pasar a índice local por revista (§2.5b): coste ∝ posts, incremental con `after=` |
| Índice local de revistas | ≈10 min por revista de 30.000 posts, una vez | lineal en posts de la revista | guardar en almacén SQLite por `revista_id`; ventana configurable por año |
| Casado artista+título | 60.000 discos × 17 revistas en memoria | segundos con índice por artista normalizado | clave `normalizar(artista)` → posts; sin dependencias nuevas |
| Cobertura / nota agregada | O(n) | trivial | seguir en `resenas.py`; cifras por **año** y por **familia** para ver dónde falta |
| ListenBrainz popularidad | lotes de 100 (`config.yaml:402`) × 60.000 / 100 = 600 llamadas por pasada | lineal; caducidad `refrescar_dias` ya escalona (`popularidad.py`) | sin cambio; los años antiguos refrescan menos (caducidad por edad) |
| NLI (si se adopta) | solo dudosos (≪5 %) | acotado | tope por ejecución en config |

**Extensión sin tocar el núcleo (todo ya medio hecho en el repo; falta cerrar los huecos):**
1. **Una revista nueva = una entrada en `data/medios.yaml` + una línea en `busqueda_inversa.fuentes`** (id, dominio, familia, `modo: indice|buscador|sitemap|feed`, `espera_segundos`, categorías de reseña, `escala_nota`). Hoy el lector a medida vive en `medios_lectores.py`: moverlo a un **registro de lectores por nombre** (`lectores: {jsonld, wp_rest, sitemap, selectores}`) y que `medios.yaml` diga cuál usa cada medio. Prueba: añadir una revista de prueba solo con yaml y un fixture.
2. **Denominador, umbral y pesos fuera del código:** `requisitos.yaml` define `cobertura_resenas.universo` como lista de criterios (`oyentes_min`, `fuentes_no_radar_min`, `familias_excluidas`); así un año nuevo o una familia nueva no obliga a editar `validar.py:1347`.
3. **Años enteros nuevos:** el rango de años es un único parámetro; `elegir_discos` ya filtra por fecha (`dias_atras`) pero hoy está pensado para 150 días: añadir `desde_año`/`hasta_año` y ejecutar año a año con topes y caché por `(disco,revista)` para reanudar (`pendiente()` ya lo permite). Una carga de «2019 completo» no debe competir con las novedades: cola separada con prioridad.
4. **Entidades nuevas (p. ej. lista de sellos / label companies):** el modelo de reseña es por disco; un sello se agrega **a partir de sus discos** (tabla `sellos` con nombre normalizado → MBID de label de MusicBrainz, ya llega `sello` en cada disco, ver campo `sello`) y de MB (`label` tiene relaciones URL: NO VERIFICADO cuántas). Recomiendo no meter la lógica en `resenas.py` sino un módulo `agregados.py` genérico: `agregar(entidad="sello"|"artista"|"familia", clave, campos)` que reutilice `nota_agregada` y `cobertura_resenas`. Contrato en `data/contratos.yaml` (hoy ahí está `criticas_wikipedia` incompleto, informe 02 §3.3).
5. **Fases/fuentes como plugins:** cada fase expone `NOMBRE`, `ENTRADAS`, `SALIDAS`, `main()` y se registra en un fichero `data/fases.yaml` (orden y dependencias) en vez de una lista en `pipeline.py`; nueva fase = fichero + línea de yaml + contrato. (La parte de pipeline es del informe 06; aquí solo lo que toca reseñas.)
6. **Reanudación a escala:** claves de caché por `(disco, revista)` con fecha ya existen; añadir `version_reglas` para invalidar solo lo afectado cuando cambie `es_resena` (sin repetir 30.000 preguntas).

## 4. Denominador y umbral razonables
- Problema: 46 % del catálogo es «solo radar» (7.999 discos, 4 reseñas). +2.830 reseñas reales (informe 02) no son alcanzables con búsqueda.
- **Principio:** el denominador se fija con un criterio independiente del numerador (¿puede razonablemente tener reseña?), no «con fuente editorial» (circular, 61 %).
- Medidos: A) ≥10 oyentes o ≥2 fuentes no radar: 8.008 discos, **45,9 %**; B) ≥100 oyentes: 2.769, 49,2 % (16 % del catálogo: demasiado pequeño); C) sin synthdark: 39,2 % (decisión de producto); D) todo: 32,9 %.
- **Propuesta:** `validar` publica dos cifras: (1) informativa sobre todo el catálogo (33 %, sin umbral de fallo); (2) **puerta** sobre el universo A con **umbral 50 %** (hoy 45,9 %; faltan ≈ +330 discos reseñados de 8.008). Es **decisión del usuario** (redefine la meta): debe quedar escrita en `data/requisitos.yaml` y `docs/requisitos.md`. Alternativa que no cambia la meta: no publicar o marcar «sin reseñar» los solo-radar sin señal (pérdida de utilidad no medida). Caveat: A tiene una correlación social (un disco reseñado se escucha más): medir con cautela.

## 5. Mejor palanca de 34 % a 50 % (legítimamente)
Ganancias no medidas salvo donde se indica.
1. Redefinir el denominador (A): 32,9 → 45,9 % sin reseñas nuevas (medido).
2. Búsqueda dirigida por oyentes del disco (no del artista) con índice local; faltan ≈330 reseñas sobre A. Plausible en 1-3 semanas de cargas; no medido.
3. Pitchfork/Consequence ya escritos; ganancia pequeña.
4. Enlaces «review» de MusicBrainz: coste de red cero; ganancia desconocida.
5. Descartar: Common Crawl/Wayback/GDELT/buscadores/Metacritic/AOTY.

## 6. Las 5 decisiones de mayor impacto (orden y prueba barata)
1. **Denominador y umbral (A, 50 %)** [usuario]. Prueba (2 min, sin red): script de §0 sobre `discos.json` + test de que el denominador no mira `resenas`.
2. **Endurecer `es_resena` y título genérico.** Prueba (3 min): tests con `arlo-mckinley-untitled` y `buddy-miller-live-review`; revisar 50 aciertos → `data/revision_busqueda_inversa.csv`.
3. **Índice local por revista.** Prueba (15-20 min, ≈30 peticiones): 10 páginas de americanahighways, casar contra los 954 conocidos, medir recall/precisión.
4. **Dirigida por oyentes del disco.** Prueba (2 min, `--seco`): lista y reparto por revista.
5. **Nota agregada normalizada + bayesiana + `bestRating`.** Prueba (5 min, sin red): correlación entre medios y varianza con 3 reseñas antes/después.

## 7. Errores aunque estén de moda
- LLM que «lee/genera» notas o reseñas (inventar datos; sin API de pago).
- NLI como primer filtro de todo (caro, falsos positivos con títulos genéricos).
- Common Crawl/Wayback para rellenar lo bloqueado (poco útil y de dudosa ética con quien bloquea CCBot).
- APIs de búsqueda/SERP, SearXNG, scraping de Google.
- Embeddings/vector DB para emparejar: el titular lleva artista y título literales.
- Inflar cobertura contando «nota de usuarios» o enlaces como reseña.
- Copiar scrapers GPL o scrapear AOTY/RYM/AllMusic.
- Escribir un lector por revista en Python en vez de configuración (no escala a 17+ revistas ni a nuevos años).

## 8. Tareas nuevas (`data/tareas.yaml`)
| id | que | valida | cambios | prioridad |
|---|---|---|---|---|
| N9.2501 | Cobertura con denominador configurable «con señal» (criterios en yaml); la cifra total queda informativa | `validar` informa ambas; test: el denominador no mira `resenas` | `scraper/resenas.py:206`, `scraper/validar.py:1347`, `data/requisitos.yaml`, `docs/requisitos.md` | alta (decide el usuario) |
| N9.2502 | `es_resena` por lista blanca + excluir live review/reader/pick/título=artista | `tests/test_busqueda_inversa.py` con los 2 casos reales | `scraper/busqueda_inversa.py:92`, `data/config.yaml:270` | alta |
| N9.2503 | Índice local por revista (WP REST `after/_fields` o sitemap) y casado en memoria | recall ≥90 % vs reseñas conocidas de americanahighways con ≤30 peticiones | `scraper/busqueda_inversa.py`, `data/config.yaml → busqueda_inversa.modo`, `data/medios.yaml` | alta |
| N9.2504 | Dirigida por oyentes del disco | `--seco` lista discos ≥50 oyentes sin reseña | `scraper/busqueda_inversa.py`, `config.yaml:283` | media |
| N9.2505 | Contar enlaces «review» de MusicBrainz y convertirlos en reseñas | recuento local de release-groups con review-URL | `scraper/musicbrainz.py:183-195`, `scraper/resenas.py` | media |
| N9.2506 | `nota_10` con `bestRating/worstRating`; nota agregada normalizada por medio y bayesiana | `ratingValue=4,bestRating=5` → 8,0; correlación entre medios en `docs/` | `scraper/resenas.py:48,130`, `data/medios.yaml` | media |
| N9.2507 | SPARQL único de P444 en álbumes | recuento en `docs/arquitectura.md` | solo medida | baja |
| N9.2508 | NLI `-c` sobre 50-100 coincidencias revisadas | precisión/recall en `data/revision_busqueda_inversa.csv` | módulo opcional en `busqueda_inversa.py` | baja (tras N9.2502) |
| N9.2509 | Recordar webs vetadas/sin buscador; repartir el tope por revista | segunda ejecución no vuelve a pedir una revista vetada | `scraper/busqueda_inversa.py:244-255` | alta |
| N9.2510 | Los tests no escriben `data/busqueda_inversa.json` real | test con `tmp_path` | `tests/test_busqueda_inversa.py:116` | alta |
| N9.2511 | Registro de lectores por nombre en `medios.yaml` (jsonld, wp_rest, sitemap, selectores); nueva revista solo con yaml | test: revista de prueba solo con yaml + fixture | `scraper/medios_lectores.py`, `scraper/busqueda_inversa.py`, `data/medios.yaml` | media |
| N9.2512 | Rango de años (`desde_año/hasta_año`) y cola de histórico separada de novedades; `version_reglas` en la caché de búsqueda | test: ejecución de un año antiguo no consume el tope de novedades; cambio de regla invalida solo lo afectado | `scraper/busqueda_inversa.py`, `data/config.yaml` | media |
| N9.2513 | Módulo `agregados.py` genérico (sello/artista/familia) que reutiliza `nota_agregada` y `cobertura_resenas`; contrato en `contratos.yaml` | test: agregar por sello con 3 discos de prueba | `scraper/resenas.py`, nuevo `scraper/agregados.py`, `data/contratos.yaml` | baja (para futura lista de sellos) |

## 9. NO verificado (para no dar nada por cierto)
Página oficial de `Template:Music ratings`; uso de P444 en álbumes; nº de enlaces «review» de MB y formato de `ratings`; máximo de lote de ListenBrainz; robots de AnyDecentMusic (503); términos de AOTY (403); calendario de Common Crawl; política de Wayback ante robots posteriores; precios de Brave en su web; versión de trafilatura; tamaño y velocidad del modelo NLI; volumen por año (~5.700) es estimación. Las cifras de §0 y §4 son de la copia local del 14-dic, sin la carga del 20-dic.
