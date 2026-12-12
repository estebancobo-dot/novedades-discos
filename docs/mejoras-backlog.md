# Límites y mejoras por fase

Escrito por `python -m scraper.mejoras` desde `data/mejoras.yaml`. Se aplican una a una; «hecha» exige medida.

**50 mejoras** · hechas 15 · pendientes 19 · del usuario 2 · descartadas 14

## recoger

**Límites conocidos**

- Identificar en MusicBrainz va a 1 consulta/s (intervalos de data/config.yaml)
- Cada RSS paginado se lee hasta 40 páginas; lo anterior no se ve
- 5.074 candidatos descartados por «fuente mixta y ningún subgénero»; 4.073 sin ninguna etiqueta (medido 8-dic)
- Semana 20-27 nov: 40 de 1.318 álbumes de nuestros géneros y solo 2 en la web (medido 8-dic)
- Las reseñas tardan semanas (resenas_mes_espera_dias 30): un mes reciente siempre parece pobre

**Mejoras**

- `R1` [hecha] Radar de ListenBrainz (novedades por fecha) — código en main; efecto en la carga de hoy (N0.20)
- `R2` [hecha] Radar de MusicBrainz por etiquetas del disco (synthwave, retrowave…) — código en main; synthwave 166 → comprobar tras la carga (N0.16)
- `R3` [hecha] Volcado completo de MusicBrainz: discos por mes frente a los nuestros — 8-dic: universo medido (docs/auditoria-carga.md §9): 7.737 álbumes 2025-26 con etiquetas de nuestros géneros, 2.209 en la web = 29 %; falta decidir el subconjunto para la comprobación (tarea N0.32)
- `R4` [hecha] Rescatar los descartados sin etiquetas con géneros de Deezer y TheAudioDB (ver enriquecer) — Deezer 39/40 con género; TheAudioDB 14/40 por artista
- `R13` [hecha] Tramo de fechas (--fechas) ya no descarta los discos posteriores al tramo — 8-dic: el relleno 2025-01-01:2026-12-08 dejó 0 de 198 discos próximos (Próximos vacío en la web); corregido en recoger.py y prueba en tests/test_casos_de_uso.py; los próximos vuelven con la siguiente recogida normal
- `R5` [hecha] Más fuentes de reseñas por género (blues, folk, punk, indie) — folkandtumble añadida; Punknews y Sputnikmusic pendientes de probar (tarea N0.19)
- `R6` [descartada] Wikidata SPARQL: álbumes con fecha y género en un rango — 8-dic: solo 104 álbumes en todo noviembre 2026 (81 con género) frente a ≈1.300 por semana en el universo: sirve de complemento, no de fuente
- `R7` [descartada] Apple Music: feed público de novedades — 8-dic: rss.marketingtools.apple.com responde 502 y el feed antiguo solo trae listas de «más escuchados», no novedades por fecha
- `R8` [descartada] Deezer: novedades editoriales por género (/editorial/ID/releases) — 8-dic: devuelve 0 discos en los 5 géneros probados (0, 152, 84, 85, 129); el radar de Deezer actual sigue siendo la vía
- `R9` [pendiente] Volcados de Discogs (CC0, mensuales): lanzamientos con género y estilo por año (tarea N0.32)
- `R10` [pendiente] Estudiar proyectos de GitHub de seguimiento de novedades (MusicReleaseTracker, ynori7/music, numutracker) para fuentes que no tenemos (tarea N0.19)
- `R11` [descartada] Scrapy/trafilatura/extruct (schema.org MusicAlbum) para fuentes sin RSS — 12-dic (N0.29): marcado schema.org de reseñas en solo 5 de los sitios con ld+json de 4.278 páginas guardadas, y 2 ya son fuentes nuestras (tarea N0.32)
- `R12` [hecha] Duplicados entre fuentes: probar splink/recordlinkage/rapidfuzz contra pares conocidos — 12-dic: rapidfuzz sobre 12.840 discos: 153 pares parecidos, 20 con los mismos números, ≈15 reales; se adopta solo como aviso (duplicados_parecidos), no une solo (tarea N0.32)

## enriquecer

**Límites conocidos**

- Deezer: 8.661 de 10.185 discos publicados con enlace (85 %); faltan 1.524 (colaboraciones, «Deluxe Edition», artista mal leído)
- Discogs responde 401 sin token; Last.fm sin clave; iTunes apagado por bloqueo
- Solo 279 de 8.059 discos sin subgénero se resolvieron con etiquetas extra (3,5 %)
- Wikidata solo para artistas con enlace en MusicBrainz (160 consultas)

**Mejoras**

- `E1` [hecha] Géneros del álbum de Deezer como etiqueta — 39 de 40 sin etiquetas los tienen; 5 de 40 reciben subgénero con la regla actual; tests/test_deezer_generos.py
- `E2` [hecha] TheAudioDB (clave pública) para género/estilo del artista — 14 de 40 (35 %); tope 1.200 consultas por carga
- `E3` [hecha] Deezer: segundo intento con el primer artista y sin «(Deluxe Edition)» — 15 de 60 de los que fallaban se rescatan (25 %, ≈380 discos); «Live» no se toca
- `E4` [hecha] Token de Discogs (gratis): el workflow ya lo lee de secrets.DISCOGS_TOKEN pero el registro de la carga del 7-dic muestra DISCOGS_TOKEN vacío, o sea el secreto NO existe — 8-dic: el usuario creó el secreto DISCOGS_TOKEN; falta comprobar en la próxima carga que estado_fuentes.json ya no dice «discogs: HTTP 401» y cuántos discos resuelve
- `E5` [descartada] Clave de Last.fm (gratis): LASTFM_KEY también vacío en el registro — 8-dic: Last.fm no deja crear la clave (lo dice el usuario); se sustituye por ListenBrainz, Deezer y TheAudioDB
- `E8` [hecha] Comprobar que el enlace de Tidal existe (404 → se quita y la web ofrece búsqueda) — 3 de 60 enlaces de MusicBrainz eran 404 (5 %, ≈190 de 3.716), el del Molotovs incluido; tests/test_deezer_generos.py (tarea N0.17)
- `E6` [descartada] Modelo de audio (Essentia/Discogs-EffNet) sobre la muestra de 30 s de Deezer — 12-dic: Essentia + Discogs-EffNet con 30 s de Deezer sobre 99 discos de la muestra: top-5 contiene un estilo esperado en el 63 %, pero el estilo principal acierta solo el 35 % (56-59 % con seguridad ≥ 0,3, respondiendo el 29-41 %); la regla de palabras acierta el 88 %. Cuesta 1,5 s por disco y ≈ 600 MB de instalación (tarea N0.32)
- `E7` [pendiente] Wikidata también por búsqueda de nombre cuando MusicBrainz no trae enlace
- `E9` [descartada] Wikidata por lotes con el MBID del disco (P436) → género P136 — 8-dic: 0 géneros para 400 de los 866 discos sin etiquetas que tienen MBID (Wikidata no conoce los discos pequeños); la consulta por lotes sí funciona (1 petición, 200 OK)
- `E10` [descartada] Géneros de MusicBrainz del grupo de lanzamiento y del artista — ya entran en etiquetas_musicbrainz_bandcamp; los discos sin etiquetas son justo los que MusicBrainz no tiene etiquetados
- `E11` [pendiente] ListenBrainz: etiquetas/popularidad de grabaciones y artistas (api.listenbrainz.org/1/popularity) (tarea N0.32)
- `E12` [descartada] Modelos de audio MAEST / Discogs-EffNet (400 estilos de Discogs) con las muestras de 30 s de Deezer; licencia CC BY-NC-SA 4.0: solo uso no comercial — 12-dic: igual que E6 (misma medida) (tarea N0.32)
- `E13` [usuario] Apple Music API / Spotify Web API (claves gratuitas de desarrollador, las crearía el usuario): géneros y enlaces directos (tarea N0.32)
- `E14` [descartada] fanart.tv y TheAudioDB por disco: portadas y fotos de artista — 11-dic: TheAudioDB (searchalbum por artista y título) devuelve portada para 2 de 40 discos sin portada (5 %); fanart.tv necesita MBID y solo 66 de los 700 sin portada lo tienen

## busqueda_inversa

**Límites conocidos**

- Solo 17 revistas con buscador wp-json permitido por robots.txt (medido 11-dic); solo se aceptan titulares con artista y disco enteros; sin nota

**Mejoras**

- `B1` [pendiente] Preguntar a las revistas de su género por los discos sin reseña (tarea N0.30)

## criticas

**Límites conocidos**

- Solo discos con artículo propio en Wikipedia (≈1.062 en 2025, 791 en 2026)
- Listas de fin de año: 2 por año en 2023 y 2024

**Mejoras**

- `C1` [pendiente] Listas de fin de año de 2023 y 2024 (más fuentes) (tarea N0.7)
- `C2` [descartada] Modelo de sentimiento sobre el texto de reseñas sin nota — 12-dic: DistilBERT-SST2 sobre 2.985 reseñas con nota: correlación 0,23, acierto 72,6 % frente a 79,4 % de decir siempre «positiva»; ponerle nota sería inventarla (tarea N0.32)
- `C3` [pendiente] Wikidata: puntuaciones de reseñas (P444 review score) de los discos que las tengan (tarea N0.32)
- `C4` [pendiente] trafilatura para sacar el texto de reseñas y resumirlas sin copiar (tarea N0.32)

## clasificar

**Límites conocidos**

- Regla de palabras: 88 % de precisión y 56 % de cobertura (medido)
- Muestra revisada de 60 discos (38 correctos): pequeña
- Familias genéricas (Rock, Metal) no bastan en fuentes mixtas: se exige subgénero

**Mejoras**

- `K1` [hecha] Regla de palabras antes de Claude — 88 % / 56 %
- `K2` [descartada] Embeddings MiniLM y rapidfuzz para etiquetas — 48-65 % y 77 % (con 27 % de cobertura): peores que la regla
- `K3` [pendiente] Ampliar la muestra revisada de 60 a 300 discos — 8-dic: de 60 a 84; de 24 revisados, 16 correctos (67 %), 5 parciales/incorrectos, 3 sin subgénero (tarea N0.19)
- `K4` [descartada] Modelo NLI sin ejemplos contra las 479 etiquetas — 12-dic: NLI DeBERTa-v3-xsmall: precisión 33 % (responde 100 %) a 57 % (responde 11 %) frente al 88 % de la regla de palabras (tarea N0.32)
- `K5` [pendiente] Lista oficial de géneros de MusicBrainz (~2.000) y estilos de Discogs (400) como diccionario de alias de la taxonomía (tarea N0.32)
- `K6` [pendiente] Árbol de géneros de Wikidata (subclase de, P279): llevar cualquier etiqueta a un nodo de nuestra taxonomía (tarea N0.10)
- `K7` [pendiente] Detección de idioma (lingua/fastText lid.176) para la regla «solo discos en inglés» (tarea N0.32)

## mapear

**Límites conocidos**

- 2.630 etiquetas pendientes; sin Claude (el usuario no pone el token)

**Mejoras**

- `M1` [hecha] Vaciar pendientes con regla de palabras + Wikidata en cada carga — default --max 1000
- `M2` [pendiente] NLI / DBpedia para el resto (tarea N0.10)

## clasificar_2

**Límites conocidos**

- Repite clasificar con lo mapeado; mismo límite

**Mejoras**

- (ninguna medida todavía)

## artistas

**Límites conocidos**

- max_consultas 4.000 por ejecución; la ficha no tiene miembros ni estilos

**Mejoras**

- `A1` [pendiente] Miembros, años y estilos con Wikidata (tarea N4.12)

## informe

**Límites conocidos**

- Solo texto generado; sin medida propia

**Mejoras**

- (ninguna medida todavía)

## portadas

**Límites conocidos**

- 428 discos sin MBID sin portada del Cover Art Archive; iTunes apagado; portadas de revistas: copia a site/img/ext hecha en código (N3.3), falta la carga

**Mejoras**

- `P1` [hecha] Guardar siempre las portadas nuevas (git add -f) — N0.15, 474 portadas
- `P2` [descartada] TheAudioDB y fanart.tv como portada de respaldo — 11-dic: 2 de 40 (5 %) con TheAudioDB; ver E14

## web

**Límites conocidos**

- Rediseño pendiente (N9)
- Tidal: enlace directo en 36 % de los discos

**Mejoras**

- `W1` [usuario] Probar variantes de enlace Tidal en el móvil — site/prueba-tidal.html (tarea N0.17)
- `W2` [pendiente] Pagefind: búsqueda estática en el navegador sin servidor (tarea N9.1)

## referencias

**Límites conocidos**

- Una sola referencia independiente (Metacritic)

**Mejoras**

- `F1` [pendiente] Comparar con las listas de Wikipedia y el volcado de MusicBrainz (tarea N0.32)

## validar

**Límites conocidos**

- 8 requisitos sin comprobar; 4 avisos

**Mejoras**

- `V1` [pendiente] Comprobaciones de cobertura del universo (≥ 80 % últimas 4 semanas) y synthwave (tarea N0.20)
- `V2` [pendiente] pandera/jsonschema: validar el esquema de data/*.json en cada carga (tarea N0.32)
- `V3` [pendiente] Great Expectations o Soda como puerta de calidad (solo si pandera no basta) (tarea N0.32)

## auditoria

**Límites conocidos**

- Solo cruza peticiones con pruebas

**Mejoras**

- (ninguna medida todavía)
