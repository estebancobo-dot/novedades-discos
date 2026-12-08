# Límites y mejoras por fase

Escrito por `python -m scraper.mejoras` desde `data/mejoras.yaml`. Se aplican una a una; «hecha» exige medida.

**27 mejoras** · hechas 11 · pendientes 12 · del usuario 3 · descartadas 1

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
- `R3` [pendiente] Volcado completo de MusicBrainz: discos por mes frente a los nuestros (tarea N0.23)
- `R4` [hecha] Rescatar los descartados sin etiquetas con géneros de Deezer y TheAudioDB (ver enriquecer) — Deezer 39/40 con género; TheAudioDB 14/40 por artista
- `R5` [hecha] Más fuentes de reseñas por género (blues, folk, punk, indie) — folkandtumble añadida; Punknews y Sputnikmusic pendientes de probar (tarea N0.19)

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
- `E4` [usuario] Token de Discogs (gratis) — sin token 401 comprobado el 8-dic
- `E5` [usuario] Clave de Last.fm (gratis)
- `E8` [hecha] Comprobar que el enlace de Tidal existe (404 → se quita y la web ofrece búsqueda) — 3 de 60 enlaces de MusicBrainz eran 404 (5 %, ≈190 de 3.716), el del Molotovs incluido; tests/test_deezer_generos.py (tarea N0.17)
- `E6` [pendiente] Modelo de audio (Essentia/Discogs-EffNet) sobre la muestra de 30 s de Deezer (tarea N0.23)
- `E7` [pendiente] Wikidata también por búsqueda de nombre cuando MusicBrainz no trae enlace

## criticas

**Límites conocidos**

- Solo discos con artículo propio en Wikipedia (≈1.062 en 2025, 791 en 2026)
- Listas de fin de año: 2 por año en 2023 y 2024

**Mejoras**

- `C1` [pendiente] Listas de fin de año de 2023 y 2024 (más fuentes) (tarea N0.7)
- `C2` [pendiente] Modelo de sentimiento sobre el texto de reseñas sin nota (tarea N0.23)

## clasificar

**Límites conocidos**

- Regla de palabras: 88 % de precisión y 56 % de cobertura (medido)
- Muestra revisada de 60 discos (38 correctos): pequeña
- Familias genéricas (Rock, Metal) no bastan en fuentes mixtas: se exige subgénero

**Mejoras**

- `K1` [hecha] Regla de palabras antes de Claude — 88 % / 56 %
- `K2` [descartada] Embeddings MiniLM y rapidfuzz para etiquetas — 48-65 % y 77 % (con 27 % de cobertura): peores que la regla
- `K3` [pendiente] Ampliar la muestra revisada de 60 a 300 discos (tarea N0.19)
- `K4` [pendiente] Modelo NLI sin ejemplos contra las 479 etiquetas (tarea N0.23)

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

- 428 discos sin MBID sin portada del Cover Art Archive; iTunes apagado; 263 portadas de revistas sin re-alojar

**Mejoras**

- `P1` [hecha] Guardar siempre las portadas nuevas (git add -f) — N0.15, 474 portadas
- `P2` [pendiente] TheAudioDB y fanart.tv como portada de respaldo (tarea N3.4)

## web

**Límites conocidos**

- Rediseño pendiente (N9)
- Tidal: enlace directo en 36 % de los discos

**Mejoras**

- `W1` [usuario] Probar variantes de enlace Tidal en el móvil — site/prueba-tidal.html (tarea N0.17)

## referencias

**Límites conocidos**

- Una sola referencia independiente (Metacritic)

**Mejoras**

- `F1` [pendiente] Comparar con las listas de Wikipedia y el volcado de MusicBrainz (tarea N0.23)

## validar

**Límites conocidos**

- 8 requisitos sin comprobar; 4 avisos

**Mejoras**

- `V1` [pendiente] Comprobaciones de cobertura del universo (≥ 80 % últimas 4 semanas) y synthwave (tarea N0.20)

## auditoria

**Límites conocidos**

- Solo cruza peticiones con pruebas

**Mejoras**

- (ninguna medida todavía)
