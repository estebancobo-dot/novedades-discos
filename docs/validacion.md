# Validación automática · 2026-12-08

Generado por `python -m scraper.validar` (cada semana en la Action). Cada requisito de `data/requisitos.yaml` se comprueba solo, con los datos; nada se revisa a mano.

🟢 cumple · 🟡 aviso · 🔴 no cumple · ⚪ sin datos todavía · ⚫ sin comprobación automática

## Por capa

| Capa | 🟢 | 🟡 | 🔴 | ⚪ | ⚫ |
|---|---:|---:|---:|---:|---:|
| alcance | 1 | 0 | 0 | 0 | 0 |
| clasificacion | 6 | 1 | 0 | 0 | 0 |
| datos | 10 | 0 | 2 | 0 | 0 |
| descubrimiento | 3 | 1 | 0 | 0 | 0 |
| estudio | 2 | 0 | 0 | 0 | 0 |
| fuentes | 17 | 0 | 0 | 0 | 0 |
| informe | 1 | 0 | 0 | 0 | 0 |
| proceso | 0 | 0 | 0 | 0 | 3 |
| procesos | 19 | 1 | 0 | 0 | 0 |
| publicacion | 1 | 0 | 0 | 0 | 0 |
| reglas | 3 | 1 | 0 | 0 | 0 |
| validacion | 5 | 0 | 0 | 0 | 0 |
| web | 151 | 0 | 0 | 0 | 5 |

**Total: 233 requisitos** · cumplen 219 · aviso 4 · no cumplen 2 · sin datos 0 · sin comprobación 8

## Cambios bruscos frente a la ejecución anterior

- familia «folk»: 1356 → 2123
- familia «indiepop»: 1516 → 2722
- familia «rock»: 1745 → 2308
- familia «blues»: 798 → 1203
- familia «synthdark»: 892 → 1475
- fuente «americanauk»: 39 → 1003
- fuente «americanahighways»: 32 → 1058
- fuente «getreadytorock»: 20 → 532
- fuente «pauseandplay»: 101 → 1281
- fuente «wikipedia»: 1788 → 3563
- fuente «sideline»: 68 → 950
- fuente «angrymetalguy»: 48 → 1179
- fuente «distortedsound»: 27 → 738
- fuente «louderthanwar»: 22 → 263
- fuente «radar_musicbrainz»: 241 → 7681
- fuente «radar_deezer»: 394 → 11485
- fuente «beatsperminute»: 41 → 355
- motivo «fuera de la ventana»: 35 → 6
- motivo «idioma fra»: 63 → 91
- motivo «otro género»: 928 → 1364

## Comprobaciones que fallan o avisan

- 🔴 **enlace_directo**: enlace directo por servicio — tidal 31.7 % · spotify 36.1 % · apple 41.7 %
    - tidal 31.7 % (mínimo 35 %)
    - apple 41.7 % (mínimo 45 %)
- 🔴 **resenas_cobertura**: 5711 de 12393 discos publicados con reseñas (mínimo 50.0 %) — con_resena_pct 46.1, media_por_disco 2.1, con_3_o_mas 1018, con_agregador_integrado 916
- 🔴 **resenas_por_mes**: % de discos con reseña por familia y mes; ningún mes por debajo del 50% de su media — blues {'2025-01': 57.1, '2025-02': 45.8, '2025-03': 51.2, '2025-04': 42.3, '2025-05': 34.9, '2025-06': 59.1, '2025-07': 42.1, '2025-08': 70.8, '2025-09': 59.6, '2025-10': 57.6, '2025-11': 55.7, '2025-12': 59.4, '2026-01': 67.9, '2026-02': 64.0, '2026-03': 68.3, '2026-04': 48.1, '2026-05': 64.1, '2026-06': 56.9, '2026-07': 58.2, '2026-08': 53.3, '2026-09': 62.0, '2026-10': 52.4}, country {'2025-01': 85.0, '2025-02': 75.7, '2025-03': 70.8, '2025-04': 73.0, '2025-05': 69.9, '2025-06': 78.8, '2025-07': 69.8, '2025-08': 72.3, '2025-09': 76.3, '2025-10': 75.4, '2025-11': 80.6, '2025-12': 68.6, '2026-01': 63.8, '2026-02': 61.2, '2026-03': 66.3, '2026-04': 58.9, '2026-05': 58.1, '2026-06': 54.5, '2026-07': 64.9, '2026-08': 51.2, '2026-09': 62.1, '2026-10': 58.5}, folk {'2025-01': 69.4, '2025-02': 65.2, '2025-03': 60.2, '2025-04': 67.5, '2025-05': 54.8, '2025-06': 68.0, '2025-07': 62.7, '2025-08': 69.9, '2025-09': 68.0, '2025-10': 62.5, '2025-11': 53.2, '2025-12': 56.7, '2026-01': 48.6, '2026-02': 43.4, '2026-03': 59.8, '2026-04': 49.5, '2026-05': 47.6, '2026-06': 53.3, '2026-07': 48.7, '2026-08': 54.0, '2026-09': 58.7, '2026-10': 52.3}, hardrock {'2025-01': 50.0, '2025-02': 43.6, '2025-03': 50.0, '2025-04': 48.9, '2025-05': 49.1, '2025-06': 61.4, '2025-07': 60.4, '2025-08': 51.2, '2025-09': 53.7, '2025-10': 48.1, '2025-11': 47.8, '2025-12': 36.0, '2026-01': 39.2, '2026-02': 41.9, '2026-03': 55.8, '2026-04': 50.9, '2026-05': 55.2, '2026-06': 65.9, '2026-07': 28.3, '2026-08': 28.6, '2026-09': 30.9, '2026-10': 30.8}, indiepop {'2025-01': 27.0, '2025-02': 43.5, '2025-03': 40.0, '2025-04': 47.1, '2025-05': 39.8, '2025-06': 40.9, '2025-07': 35.4, '2025-08': 43.7, '2025-09': 33.6, '2025-10': 31.8, '2025-11': 27.3, '2025-12': 11.3, '2026-01': 30.1, '2026-02': 34.9, '2026-03': 35.2, '2026-04': 33.1, '2026-05': 36.6, '2026-06': 32.8, '2026-07': 35.2, '2026-08': 29.4, '2026-09': 31.6, '2026-10': 21.7}, metal {'2025-01': 61.9, '2025-02': 57.3, '2025-03': 69.1, '2025-04': 60.7, '2025-05': 61.2, '2025-06': 68.4, '2025-07': 65.9, '2025-08': 63.2, '2025-09': 56.9, '2025-10': 60.5, '2025-11': 61.1, '2025-12': 34.1, '2026-01': 53.7, '2026-02': 63.9, '2026-03': 62.3, '2026-04': 57.1, '2026-05': 63.2, '2026-06': 56.1, '2026-07': 60.0, '2026-08': 61.8, '2026-09': 57.9, '2026-10': 50.3}, punkgarage {'2025-01': 69.7, '2025-02': 46.2, '2025-03': 47.2, '2025-04': 38.6, '2025-05': 57.1, '2025-06': 47.4, '2025-07': 41.7, '2025-08': 47.3, '2025-09': 31.3, '2025-10': 37.7, '2025-11': 41.0, '2025-12': 26.1, '2026-01': 47.2, '2026-02': 45.1, '2026-03': 50.0, '2026-04': 47.1, '2026-05': 46.6, '2026-06': 43.3, '2026-07': 61.1, '2026-08': 40.0, '2026-09': 39.0, '2026-10': 25.8}, rock {'2025-01': 27.4, '2025-02': 36.3, '2025-03': 40.2, '2025-04': 39.0, '2025-05': 35.2, '2025-06': 51.1, '2025-07': 35.6, '2025-08': 50.0, '2025-09': 49.4, '2025-10': 48.1, '2025-11': 36.7, '2025-12': 17.5, '2026-01': 34.1, '2026-02': 33.7, '2026-03': 38.1, '2026-04': 37.6, '2026-05': 38.7, '2026-06': 45.9, '2026-07': 41.3, '2026-08': 36.1, '2026-09': 41.0, '2026-10': 30.1}
    - rock 2025-12: 17.5 % (media de la familia 38 %)
- 🟡 **descartes_con_resenas**: descartados con 2 o más reseñas especializadas sin revisar (revisar la regla); 4 ya revisados — 7
    - Tuk Smith & The Restless Hearts – Troubled Paradise: EP (según la fuente)
    - Parker Barrow – Hold The Mash: EP según MusicBrainz
    - Armand Hammer & The Alchemist – Mercy: clasificación: fuente mixta y ningún subgénero de la taxonom
    - billy woods – Golliwog: clasificación: fuente mixta y ningún subgénero de la taxonom
    - Wet Leg – Moisturizer: clasificación: fuente mixta y ningún subgénero de la taxonom
- 🟡 **titulos_de_noticia**: títulos con palabras de titular (revisar si son discos) — 11
    - Ewah – Houston Nights | The Playlist
    - video forum – digital heaven
    - Lucy Liyou – Every Video Without Your Face, Every Sound Without Your Name
    - Various Artists, Ippei Torii, John Fraser & Vasili Igor – Ena: Dream Bbq (Chapter 1) [Original Video Game Soundtrack]
    - Playlist Influencer – New Scene
- 🟡 **mapeo_sin_pendientes**: etiquetas pendientes que dejan discos sin subgénero; ids que no existen — pendientes 60, en_discos_sin_subgenero 6, ids_invalidos 0
    - Wolf Records International GMBH
    - Woody Mann
    - Yes Thank You
    - Yoshino Shigihara
    - ZYX-Music
- 🟡 **perdidos_reportados**: 2 de 3 en la web; 1 con causa apuntada — 2
    - Zeitgeist – These Colours: comprobado 2026-12-06: no figura en MusicBrainz ni en Deezer (búsqueda por artista y por título); sin fuente que lo anuncie no se puede añadir

## Tus peticiones (`data/peticiones.yaml`)

**120 peticiones** sacadas del chat · cumplidas 103 · pendientes 16 · rechazadas por una regla tuya 1. El estado sale de sus requisitos: una petición está cumplida solo si todos sus requisitos están en verde.

| Petición | Mensaje | Qué pediste | Estado | Requisitos que faltan |
|---|---:|---|---|---|
| Q004 | 1 | Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv | 🔴 pendiente | R10 |
| Q009 | 1 | Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, res | 🔴 pendiente | R26 |
| Q038 | 32 | No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) | 🔴 pendiente | P4 |
| Q043 | 47 | Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? | 🔴 pendiente | P4 |
| Q046 | 52 | Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) | 🔴 pendiente | P4 |
| Q051 | 57 | Saber cómo entran los discos nuevos cada semana y que no se pierden | 🔴 pendiente | R44 |
| Q052 | 57 | Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) | 🔴 pendiente | P4 |
| Q053 | 59 | Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada | 🔴 pendiente | P4 |
| Q061 | 80 | ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensi | 🔴 pendiente | R44 |
| Q095 | 143 | ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del pl | 🔴 pendiente | N1, N2, N3, N4, N5, N6 |
| Q096 | 144 | Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel  | 🔴 pendiente | N7 |
| Q099 | 156 | Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusi | 🔴 pendiente | N4, N7 |
| Q100 | 159 | Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) | 🔴 pendiente | N7 |
| Q101 | 160 | Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se | 🔴 pendiente | N7 |
| Q102 | 161 | Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de l | 🔴 pendiente | N7 |
| Q103 | 164 | No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todo | 🔴 pendiente | N7 |
| Q025 | 10 | Pruebas de concepto saltándose Cloudflare con otras apps | ⛔ rechazada | La regla del propio usuario (mensaje 1 y CLAUDE.md) es no saltarse captchas ni b |
| Q001 | 1 | Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés | 🟢 cumplida | — |
| Q002 | 1 | Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo | 🟢 cumplida | — |
| Q003 | 1 | Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera | 🟢 cumplida | — |
| Q005 | 1 | Nunca crear subgéneros automáticamente: proponerlos en el informe | 🟢 cumplida | — |
| Q006 | 1 | Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha | 🟢 cumplida | — |
| Q007 | 1 | Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar | 🟢 cumplida | — |
| Q008 | 1 | Buscar 5 fuentes más por familia y proponerlas | 🟢 cumplida | — |
| Q010 | 1 | Portada: cuadrícula de portadas por semana, la más reciente arriba | 🟢 cumplida | — |
| Q011 | 1 | Ficha: portada, artista, título, fecha, sello, subgéneros, reseñado en (con notas) y enlaces | 🟢 cumplida | — |
| Q012 | 1 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello y búsqueda | 🟢 cumplida | — |
| Q013 | 1 | Pensada primero para móvil | 🟢 cumplida | — |
| Q014 | 1 | Estática en GitHub Pages y datos actualizados cada semana con una Action | 🟢 cumplida | — |
| Q015 | 1 | Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con A | 🟢 cumplida | — |
| Q016 | 1 | Plan corto antes de programar y un commit por fase | 🟢 cumplida | — |
| Q017 | 1 | No inventar datos ni fuentes; si algo no funciona, decirlo y seguir | 🟢 cumplida | — |
| Q018 | 2 | Preguntas y explicaciones sin tecnicismos | 🟢 cumplida | — |
| Q019 | 3 | LLM solo con el plan Pro, sin clave ni gasto (repetido en los mensajes 44, 45, 46 y 51) | 🟢 cumplida | — |
| Q020 | 4 | Extensible sin código escrito a mano: todo configurable | 🟢 cumplida | — |
| Q021 | 4 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY (también e | 🟢 cumplida | — |
| Q022 | 8 | Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases | 🟢 cumplida | — |
| Q023 | 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia | 🟢 cumplida | — |
| Q024 | 9 | Usar de verdad los repositorios que he pasado | 🟢 cumplida | — |
| Q026 | 11 | Usar la lista de Wikipedia «List of 2026 albums» | 🟢 cumplida | — |
| Q027 | 13 | Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) | 🟢 cumplida | — |
| Q028 | 13 | Sacar los discos de todo 2026 | 🟢 cumplida | — |
| Q029 | 13 | Vistas reducidas con los mejores discos de cada año | 🟢 cumplida | — |
| Q030 | 15 | UX moderna, usable y flexible tras un estudio del estado del arte a fondo de todas las webs parecidas | 🟢 cumplida | — |
| Q031 | 16 | Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) | 🟢 cumplida | — |
| Q032 | 22 | Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23) | 🟢 cumplida | — |
| Q033 | 24 | ¿Tidal tiene API gratis? | 🟢 cumplida | — |
| Q034 | 25 | Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) | 🟢 cumplida | — |
| Q035 | 27 | Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro | 🟢 cumplida | — |
| Q036 | 29 | Ser automático y autónomo | 🟢 cumplida | — |
| Q037 | 31 | Lo mejor del año: cómo se hace y qué géneros incluye | 🟢 cumplida | — |
| Q039 | 34 | Listas de fin de año de yearendlists.com (AllMusic y todas las de discos) | 🟢 cumplida | — |
| Q040 | 36 | ¿Aportan Musicboard, MusicTaste y The Shfl? | 🟢 cumplida | — |
| Q041 | 42 | Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? | 🟢 cumplida | — |
| Q042 | 43 | Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad,  | 🟢 cumplida | — |
| Q044 | 48 | Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado | 🟢 cumplida | — |
| Q045 | 49 | Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar | 🟢 cumplida | — |
| Q047 | 54 | Aprobar las peticiones de cambio de forma automática | 🟢 cumplida | — |
| Q048 | 55 | Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros | 🟢 cumplida | — |
| Q049 | 56 | Revisar a fondo New Music Tracker | 🟢 cumplida | — |
| Q050 | 57 | Poder cargar el año 2025 en el futuro | 🟢 cumplida | — |
| Q054 | 62 | Web en inglés y español con selector (y el 63: cambiar el título) | 🟢 cumplida | — |
| Q055 | 67 | Lo valoras tú contra los requisitos, no yo | 🟢 cumplida | — |
| Q056 | 73 | Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos e | 🟢 cumplida | — |
| Q057 | 74 | Todos los años y meses en los filtros y filtros rápidos de fechas | 🟢 cumplida | — |
| Q058 | 76 | Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) | 🟢 cumplida | — |
| Q059 | 76 | Enlace a Tidal (¿fijo o búsqueda?) | 🟢 cumplida | — |
| Q060 | 77 | Enlace de cada canción | 🟢 cumplida | — |
| Q062 | — | ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) | 🟢 cumplida | — |
| Q063 | 83 | Navegación y usabilidad con un estudio de la UX más moderna | 🟢 cumplida | — |
| Q064 | 85 | En el móvil (Pixel 9): cómo se vuelve al inicio y cómo se limpian los filtros; menos confuso | 🟢 cumplida | — |
| Q065 | 85 | Qué significan Destacados (Featured) y los distintos iconos | 🟢 cumplida | — |
| Q066 | 85 | Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos | 🟢 cumplida | — |
| Q067 | 85 | Que los discos de cada semana entren solos | 🟢 cumplida | — |
| Q068 | 85 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados | 🟢 cumplida | — |
| Q069 | 85 | ¿Se han tenido en cuenta las listas de años que pasé? | 🟢 cumplida | — |
| Q070 | 85 | Cómo se decidieron los géneros y subgéneros | 🟢 cumplida | — |
| Q071 | 85 | Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat | 🟢 cumplida | — |
| Q072 | 86 | ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o pareci | 🟢 cumplida | — |
| Q073 | 88 | Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) | 🟢 cumplida | — |
| Q074 | 90 | Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens | 🟢 cumplida | — |
| Q075 | 91 | Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan | 🟢 cumplida | — |
| Q076 | 92 | Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada | 🟢 cumplida | — |
| Q077 | 93 | Qué hay en la web y qué discos entran este sábado: la recogida programada tiene que funcionar sí o sí | 🟢 cumplida | — |
| Q078 | 95 | No perder trabajo por cortes (¿qué persistencia y cada cuánto?) y no tener que abrir él sesiones nuevas | 🟢 cumplida | — |
| Q079 | 97 | ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan;  | 🟢 cumplida | — |
| Q080 | 102 | Que decida yo la arquitectura y el orden: sin ruido, sin gastar tokens, automático y asíncrono (fusión automát | 🟢 cumplida | — |
| Q081 | 107 | Seguir todo de forma automática sin consultarle, salvo lo que se salga de lo planeado | 🟢 cumplida | — |
| Q082 | 109 | Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, por | 🟢 cumplida | — |
| Q083 | 117 | Hacer de forma continuada todas las tareas posibles hasta acabar el plan, validado al 100 % y automático (sin  | 🟢 cumplida | — |
| Q084 | 122 | Análisis honesto y completo (qué queda del plan; usabilidad y funcional; cada pantalla revisada; carga lenta;  | 🟢 cumplida | — |
| Q085 | 123 | La foto del detalle de un disco tarda ~2 s con 5G/wifi y los listados tardan; comprobar que «Limpiar filtros»  | 🟢 cumplida | — |
| Q086 | 124 | Cómo solucionar que AOTY, RYM y AllMusic bloqueen con Cloudflare (hoy solo se conocen por documentación). Resp | 🟢 cumplida | — |
| Q087 | 131 | Capturas hechas por el usuario de AllMusic (nuevos lanzamientos por semana, ficha de disco, crítica, lista de  | 🟢 cumplida | — |
| Q088 | 132 | Capturas hechas por el usuario de Album of the Year (portada, ficha de disco con notas de crítica y de usuario | 🟢 cumplida | — |
| Q089 | 133 | Último lote de capturas de AOTY (discografía del artista con filtros y orden, lista de temas con nota, y la pá | 🟢 cumplida | — |
| Q090 | 134 | Lote 1 de capturas de RYM (portada, reseñas, ficha de disco y de artista con discografía) como referencia, ya  | 🟢 cumplida | — |
| Q091 | 135 | Lote 2 de capturas de RYM (resto de la discografía por tipo y la página de géneros con sus subgéneros) como re | 🟢 cumplida | — |
| Q092 | 136 | Último lote de capturas de RYM (fin de géneros, listas de éxitos del año con notas y enlaces de escucha, y lis | 🟢 cumplida | — |
| Q093 | 139 | Analizar al 100 % y a bajo nivel las 3 webs de referencia (AllMusic, AOTY, RYM) para saber qué cambiar y en qu | 🟢 cumplida | — |
| Q094 | 141 | Separar el desarrollo de la interfaz de la web de la carga de discos (hoy chocan y no se puede publicar mientr | 🟢 cumplida | — |
| Q097 | 147 | Hacer ya lo que dije que se podía hacer en paralelo sin chocar con la carga: N4.5 (filas de discografía con po | 🟢 cumplida | — |
| Q098 | 154 | En el móvil: la cabecera está muy junta y sin espacio; al pulsar un disco sale un color azul raro; y al ir al  | 🟢 cumplida | — |
| Q104 | 168 | Dos fallos de scroll: en el detalle de un disco, al pasar a otro el nuevo no empieza arriba sino en el scroll  | 🟢 cumplida | — |
| Q105 | 172 | Queja: pruebas en local que tardan más de una hora sin acabar; pregunta qué pruebas son, por qué no se hacen e | 🟢 cumplida | — |
| Q106 | 175 | Queja: no se hace lo que se dice; hay decenas de tareas solo de la web que no necesitan la carga y no se están | 🟢 cumplida | — |
| Q107 | 182 | Análisis completo y a bajo nivel de cada pantalla de nuestra web frente a las webs de referencia (funciones, e | 🟢 cumplida | — |
| Q108 | 188 | Seguir en esta sesión con Sonnet y acabar las tareas de la carga y demás; las N9 (análisis UX) para la semana  | 🟢 cumplida | — |
| Q109 | 191 | N4.1: solo álbum y álbum en directo (sin EP, single ni recopilatorio); pide que se le aclare qué es N4.11 | 🟢 cumplida | — |
| Q110 | 197 | La ficha de un artista es muy pobre: añadir de forma rápida y sin tocar scrapers lo que se pueda con los datos | 🟢 cumplida | — |
| Q111 | 198 | Hacer el orden de discos del artista y destacados arriba; y decir qué botones de la web son de acción del usua | 🟢 cumplida | — |
| Q112 | 199 | Apuntar la exportación e importación de Mi música; y esperar ya solo a las tareas de la carga completa para ce | 🟢 cumplida | — |
| Q113 | 203 | Hacer sin parar y en orden N3.3, N3.4, N4.22, N4.7, N3.5, N4.26; confirmar que yearendlists se recorre por año | 🟢 cumplida | — |
| Q114 | 204 | Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lup | 🟢 cumplida | — |
| Q115 | 205 | Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia | 🟢 cumplida | — |
| Q116 | 206 | La aplicación pierde discos (no los encuentra o los categoriza mal) y cada fase no está llevada a su límite; p | 🟢 cumplida | — |
| Q117 | 207 | Gestionar el proyecto de forma profesional y autónoma: saber el orden y la lista de tareas encadenadas, tener  | 🟢 cumplida | — |
| Q118 | 210 | Revisar una a una las 13 fases con sus mejoras y, por cada fase y etapa, usar todas las opciones (modelos de I | 🟢 cumplida | — |
| Q119 | 212 | Si el token de Discogs ya es secreto; catálogo de mejoras posibles por fase (servicios, modelos de IA entrenad | 🟢 cumplida | — |
| Q120 | 211 | Prueba de Tidal con datos reales: el disco salía como inexistente | 🟢 cumplida | — |

## Fases de la web: ¿se pueden publicar?

Una fase se publica solo si cumplen **todos** sus requisitos (`python -m scraper.validar --fase W2`).

| Fase | Cumplen | Faltan |
|---|---|---|
| W1 | 🟢 20 de 20 | — |
| W2 | 🟢 20 de 20 | — |
| W3 | 🟢 3 de 3 | — |
| W4 | 🟢 2 de 2 | — |
| W5 | 🟢 5 de 5 | — |
| W6 | 🟢 5 de 5 | — |
| W7 | 🟢 9 de 9 | — |
| W8 | 🟢 18 de 18 | — |
| W9 | 🟢 9 de 9 | — |
| W10 | 🟢 7 de 7 | — |
| W11 | 🟢 5 de 5 | — |
| W12 | 🟢 36 de 36 | — |

## Todos los requisitos

| ID | Requisito | Capa | Estado |
|---|---|---|---|
| R1 | Web de novedades de country/americana/folk y hard rock/AOR | alcance | 🟢 cumple |
| R2 | Solo discos en inglés | reglas | 🟢 cumple |
| R3 | "Mejor que el mercado" frente a AOTY (más discos, antes, subgénero correcto) y decirlo si  | descubrimiento | 🟢 cumple |
| R4 | Descartar EP | reglas | 🟢 cumple |
| R41 | Solo discos: nada de titulares de noticia (estrenos de canciones, fichajes, anuncios) | reglas | 🟡 aviso |
| R5 | Descartar reediciones / remasters | reglas | 🟢 cumple |
| R6 | Todo 2026 (enero–diciembre) además de los 5 últimos meses | descubrimiento | 🟢 cumple |
| R7 | "Lo mejor de cada año" | web | 🟢 cumple |
| R8 | Taxonomía cerrada del usuario con alias | clasificacion | 🟢 cumple |
| R9 | Familias "en foco" de agenda-conciertos (rock y metal, punk y garage, indie y pop-rock, bl | clasificacion | 🟢 cumple |
| R10 | Etiqueta nueva → LLM una sola vez → mapeo_etiquetas.csv | clasificacion | 🟡 aviso |
| R11 | Nunca crear subgéneros; proponerlos en el informe | clasificacion | 🟢 cumple |
| R12 | LLM solo con el plan Pro, sin pagar API | procesos | 🟢 cumple |
| R13 | Clasificación correcta | clasificacion | 🟢 cumple |
| R14 | Verificar cada fuente propuesta | fuentes | 🟢 cumple |
| R15 | 5 fuentes extra por familia | fuentes | 🟢 cumple |
| R16 | Usar todas las fuentes posibles | fuentes | 🟢 cumple |
| R17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | fuentes | 🟢 cumple |
| R18 | Captcha o bloqueo: no saltarlo, avisar | fuentes | 🟢 cumple |
| R19 | Respetar robots.txt | fuentes | 🟢 cumple |
| R20 | No inventar datos ni fuentes | datos | 🟢 cumple |
| R21 | Extensible sin código: nuevas fuentes solo con configuración | fuentes | 🟢 cumple |
| R22 | Wikipedia "List of 2026 albums" | fuentes | 🟢 cumple |
| R23 | Usar los repositorios compartidos (agenda-conciertos, radar de MusicBrainz, Deezer, UI de  | fuentes | 🟢 cumple |
| R24 | Year End Lists; evaluar Musicboard, MusicTaste, Shfl, New Music Tracker | fuentes | 🟢 cumple |
| R25 | Spotify, Tidal | fuentes | 🟢 cumple |
| R26 | Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, ti | datos | 🔴 no cumple |
| R27 | Cuadrícula de portadas por semanas, lo más reciente arriba | web | 🟢 cumple |
| R28 | Ficha del disco | web | 🟢 cumple |
| R29 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello, búsqueda | web | 🟢 cumple |
| R30 | Pensada para móvil | web | 🟢 cumple |
| R31 | Estática en GitHub Pages | publicacion | 🟢 cumple |
| R32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS,  | web | 🟢 cumple |
| R33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | estudio | 🟢 cumple |
| R34 | Plan corto y OK antes de programar; un commit por fase | procesos | 🟢 cumple |
| R35 | Action semanal | procesos | 🟢 cumple |
| R36 | Todo automático, sin sesión ni gasto | procesos | 🟢 cumple |
| R37 | Persistencia, tolerancia a fallos, reanudar | procesos | 🟢 cumple |
| R38 | Escenarios nominales, de borde, esquina y error | procesos | 🟢 cumple |
| R39 | Rendimiento | web | 🟢 cumple |
| R40 | Secretos fuera del chat y del código | procesos | 🟢 cumple |
| M1 | El informe debe dar: discos por familia y subgénero, % con subgénero, % en Bandcamp, disco | informe | 🟢 cumple |
| M2 | Subgéneros "frontera" (country-blues, southern-gospel, heartland-rock; melodic-metal, powe | clasificacion | 🟢 cumple |
| M3 | Un disco puede tener varios subgéneros | clasificacion | 🟢 cumple |
| M4 | Fuentes concretas de prensa, listados y sellos | fuentes | 🟢 cumple |
| M5 | Preguntas y explicaciones no técnicas | procesos | 🟢 cumple |
| M6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMu | fuentes | 🟢 cumple |
| M7 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify | fuentes | 🟢 cumple |
| M8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBea | fuentes | 🟢 cumple |
| M9 | Pruebas de concepto saltándose Cloudflare | fuentes | 🟢 cumple |
| M10 | ¿Tidal tiene API gratis? | fuentes | 🟢 cumple |
| M11 | New Music Tracker | estudio | 🟢 cumple |
| A1 | Abrir en "Esta semana" (de viernes a jueves) con discos ya publicados | web | 🟢 cumple |
| A2 | Secciones: Esta semana · Destacados (mejor nota / más reseñas) · Recientes · Próximos | web | 🟢 cumple |
| A3 | Cada sección con "ver todo ›" | web | 🟢 cumple |
| A4 | Próximos lanzamientos aparte, en lista compacta por fecha (sin cuadros grandes) | web | 🟢 cumple |
| A5 | Sin cuadros de colores con el nombre: si no hay portada, un marcador neutro discreto | web | 🟢 cumple |
| A6 | Cabecera limpia: nombre, buscar, menú; la fila de meses dentro de Filtros | web | 🟢 cumple |
| A7 | "Semana del 27 de noviembre · 137 discos" visible | web | 🟢 cumple |
| A8 | Identidad propia: nombre, logo y estilo que no recuerden a la web de conciertos | web | 🟢 cumple |
| A9 | "Mejores notas recientes": lista corta con nota, artista y medio | web | 🟢 cumple |
| A10 | "Discos a seguir": portada + una frase de una reseña con su nota y medio | web | 🟢 cumple |
| A11 | Sin publicidad ni rastreo | web | 🟢 cumple |
| B1 | Portada real, cuadrada, protagonista | web | 🟢 cumple |
| B2 | Título del disco (letra con remate) y artista debajo, sin repetir el nombre | web | 🟢 cumple |
| B3 | Fecha · estilo en una línea | web | 🟢 cumple |
| B4 | Nota visible tipo Metacritic: cuadro de color (verde ≥ 8, amarillo 6–7,9, rojo < 6) + nº d | web | 🟢 cumple |
| B5 | Indicador de interés (nº de reseñas/fuentes) en puntos, como la popularidad de NMT | web | 🟢 cumple |
| B6 | Marca de tipo cuando no es estudio (Directo, Recopilatorio) | web | 🟢 cumple |
| B7 | Guardar con un toque | web | 🟢 cumple |
| C1 | Página propia que se puede compartir (hoy es una ventana con #id) | web | 🟢 cumple |
| C2 | Migas: Artista / Disco | web | 🟢 cumple |
| C3 | Cabecera: portada + título grande + "de Artista" enlazado + tipo · fecha · sello | web | 🟢 cumple |
| C4 | Nota media grande + "según N reseñas" | web | 🟢 cumple |
| C5 | "Qué dice la crítica": medio, nota, fecha, primera frase, "leer reseña" | web | 🟢 cumple |
| C6 | Acciones: Escuchar luego · Escuchado · Favorito | web | 🟢 cumple |
| C7 | Géneros y estilos como etiquetas que filtran | web | 🟢 cumple |
| C8 | Escuchar en Qobuz, TIDAL, Apple Music, Spotify, Deezer, Bandcamp, YouTube | web | 🟢 cumple |
| C9 | Comprar en Bandcamp / Qobuz | web | 🟢 cumple |
| C10 | Lista de canciones con duración | web | 🟢 cumple |
| C11 | "Más de este artista" con portadas | web | 🟢 cumple |
| C12 | Parecidos | web | 🟢 cumple |
| C13 | En qué listas de fin de año aparece | web | 🟢 cumple |
| C14 | Dónde lo vimos (fuentes) y enlace a MusicBrainz | web | 🟢 cumple |
| C15 | Nota con palabra: "Muy favorable / Favorable / Dividida / Desfavorable" + "según N reseñas | web | 🟢 cumple |
| C16 | Barra de reseñas positivas / mixtas / negativas con su número | web | 🟢 cumple |
| C17 | Filtrar las reseñas: todas, positivas, mixtas, negativas | web | 🟢 cumple |
| C18 | Cada reseña como tarjeta: fecha, nota en cuadro de color, medio, frase, "reseña completa ↗ | web | 🟢 cumple |
| C19 | Resumen del disco en 1–2 frases | web | 🟢 cumple |
| C20 | Estados de ánimo y temas | web | ⚫ sin comprobación automática |
| D1 | Página del artista con sus discos | web | 🟢 cumple |
| D2 | Origen ("de Nashville, EE. UU.") | web | 🟢 cumple |
| D3 | Discografía: álbumes, EP, directos | web | 🟢 cumple |
| D4 | Seguir al artista → sus novedades arriba en la portada | web | 🟢 cumple |
| E1 | Periodo: esta semana · 30 días · año a un toque; 90 días y este mes en Filtros → Fechas (4 | web | 🟢 cumple |
| E2 | Familia (chips) y subgénero dentro | web | 🟢 cumple |
| E3 | Orden: más nuevos · mejor nota · más reseñados | web | 🟢 cumple |
| E4 | País del artista | web | 🟢 cumple |
| E5 | "Solo mis artistas" | web | 🟢 cumple |
| E6 | Contador de resultados y "cargar más" | web | 🟢 cumple |
| E7 | Búsqueda por artista, disco o sello | web | 🟢 cumple |
| E8 | Vista de galería y de lista compacta | web | 🟢 cumple |
| E9 | Tabla de todos los lanzamientos, ordenable por artista, disco, sello, género y nota | web | 🟢 cumple |
| E10 | Agrupar por día con una línea de tiempo para saltar de fecha | web | 🟢 cumple |
| F1 | Lo mejor del año: lista numerada con portada, nota, nº de reseñas | web | 🟢 cumple |
| F2 | Por familia | web | 🟢 cumple |
| F3 | Lo mejor del mes y de la semana | web | 🟢 cumple |
| F4 | Listas de fin de año de la prensa (2019–2025) | web | 🟢 cumple |
| F5 | Orden ponderado por nº de reseñas (que un disco con 1 reseña no gane) | web | 🟢 cumple |
| F6 | Opción "un disco por artista" en los rankings | web | 🟢 cumple |
| F7 | "Imprescindibles" del mes (los de mejor nota con un mínimo de reseñas) | web | 🟢 cumple |
| F8 | "Tal día como hoy": discos que cumplen años | web | 🟢 cumple |
| G1 | Escuchar luego | web | 🟢 cumple |
| G2 | Escuchados | web | 🟢 cumple |
| G3 | Favoritos | web | 🟢 cumple |
| G4 | Seguir artistas | web | 🟢 cumple |
| G5 | RSS y calendario | web | 🟢 cumple |
| I1 | Títulos con letra con remate; datos con letra sin remate | web | 🟢 cumple |
| I2 | Paleta sobria con un color de acento | web | 🟢 cumple |
| I3 | Jerarquía y espacios: una cosa importante por bloque | web | 🟢 cumple |
| I4 | Iconos propios, sin emojis | web | 🟢 cumple |
| I5 | Escritorio: rejilla de 4–6 columnas; página del disco en dos columnas | web | 🟢 cumple |
| I6 | Modo oscuro | web | 🟢 cumple |
| J1 | Portadas en el 95 % de los publicados (hoy 79 %) | datos | 🟢 cumple |
| J2 | Primera frase de cada reseña | datos | 🟢 cumple |
| J3 | Lista de canciones | datos | 🟢 cumple |
| J4 | Origen del artista | datos | 🟢 cumple |
| J5 | Popularidad | datos | 🟢 cumple |
| J6 | Discografía del artista | datos | 🟢 cumple |
| K1 | Capturas de cada pantalla en móvil y escritorio en cada ejecución; cada fase se publica so | validacion | 🟢 cumple |
| K2 | Pruebas automáticas de contenido: portada en la primera pantalla, título y artista visible | validacion | 🟢 cumple |
| K3 | Comparación lado a lado con NMT en las mismas pantallas | validacion | 🟢 cumple |
| K4 | Accesibilidad WCAG 2.1 AA | validacion | 🟢 cumple |
| K5 | Rendimiento móvil ≥ 90 | validacion | 🟢 cumple |
| P1 | Cargar un año entero (p. ej. 2025) cambiando solo la configuración | procesos | 🟢 cumple |
| P2 | Recogida semanal automática | procesos | 🟢 cumple |
| P3 | Auditoría "¿perdemos discos?" cada semana | procesos | 🟢 cumple |
| P4 | Validación automática del procesamiento | procesos | 🟡 aviso |
| P5 | Estudio del estado del arte repetible | procesos | 🟢 cumple |
| P7 | Cada disco con sus pruebas por fuente (quién lo anunció, cuándo, con qué fecha) y una conf | procesos | 🟢 cumple |
| P6 | Webs que bloquean (AOTY, RYM, AllMusic) | procesos | 🟢 cumple |
| L1 | Web en español e inglés, con selector ES / EN en la cabecera | web | 🟢 cumple |
| L2 | Idioma inicial el del móvil; se recuerda la elección; enlace con ?lang=en | web | 🟢 cumple |
| L3 | Textos en archivos por idioma (site/i18n/es.json, en.json) | web | 🟢 cumple |
| L4 | Familias y grupos con nombre en los dos idiomas; fechas y números según el idioma | web | 🟢 cumple |
| L5 | Todos los textos existen en los dos idiomas y no queda texto sin traducir | web | 🟢 cumple |
| L6 | Nombre propio: Cara A (Side A) y logo de etiqueta de disco | web | 🟢 cumple |
| U1 | El botón «atrás» del móvil cierra la ficha (no sale de la web) | web | 🟢 cumple |
| U2 | Filtros activos a la vista, como etiquetas con × encima de los resultados | web | 🟢 cumple |
| U3 | Filtro de nota mínima y «solo con reseñas» | web | 🟢 cumple |
| U4 | Buscador de subgéneros dentro del panel de filtros | web | 🟢 cumple |
| U5 | Reseñas largas plegadas: las 6 primeras y «ver todas» | web | 🟢 cumple |
| U6 | Carga ligera: índice de datos por partes y la portada sin pintar cientos de tarjetas de go | web | 🟢 cumple |
| U7 | El reproductor de Deezer se carga solo al pulsar «Escuchar» | web | 🟢 cumple |
| U8 | Pasar al disco anterior o siguiente desde la ficha | web | 🟢 cumple |
| U9 | Buscador con sugerencias de artistas y discos | web | 🟢 cumple |
| U10 | Rendimiento móvil (Lighthouse) ≥ 90, medido automáticamente | web | 🟢 cumple |
| E11 | Todos los años y meses con discos en los filtros, agrupados por año y con su número de dis | web | 🟢 cumple |
| E12 | Filtros rápidos de fecha: 5 a la vista (recientes, esta semana, 30 días, este año, todas)  | web | 🟢 cumple |
| X1 | Barra de secciones (Novedades, Lo mejor, Próximos, Mi música) siempre visible en móvil, co | web | 🟢 cumple |
| X2 | El contenido empieza pronto: a ≤ 30 % del alto de pantalla (el primer disco a ≤ 40 %) y si | web | 🟢 cumple |
| X3 | Ninguna sección dentro de un desplegable: Lo mejor, Próximos y Mi música se abren desde la | web | 🟢 cumple |
| X4 | Artista y disco son páginas: barra superior con «←» y título, sin controles de lista | web | 🟢 cumple |
| X5 | Filtros ordenados por uso (empiezan por Ordenar) y meses plegados | web | 🟢 cumple |
| X6 | «Atrás» vuelve a la pantalla anterior paso a paso (sección → artista → disco) | web | 🟢 cumple |
| X7 | Objetivos táctiles de la barra y la cabecera de al menos 44 × 44 px | web | 🟢 cumple |
| X8 | Cada sección y página con dirección y título propios | web | 🟢 cumple |
| X9 | Tareas típicas en ≤ 3 toques (6 tareas automatizadas) | web | 🟢 cumple |
| R42 | Los discos conocidos primero (dentro de cada semana, por fama real: oyentes, seguidores, c | web | 🟢 cumple |
| R43 | Ningún disco conocido perdido (≥ 95 % de los discos con artículo en las listas de Wikipedi | descubrimiento | 🟢 cumple |
| R44 | Los discos que el usuario dijo que faltaban están en la web o tienen su causa apuntada (da | descubrimiento | 🟡 aviso |
| R45 | Los discos conocidos tienen sus críticas (≥ 3 reseñas en el 90 % de los que tienen nota de | datos | 🟢 cumple |
| R46 | Decisiones de géneros y subgéneros explicadas (de dónde sale cada familia y cada regla) en | datos | 🟢 cumple |
| R47 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados, | procesos | 🟢 cumple |
| P10 | Lo largo (recogidas, reclasificación, releer fuentes) se hace en GitHub y no en la sesión: | procesos | 🟢 cumple |
| P11 | Saber en todo momento, sin preguntar a la sesión, qué % está hecho, qué está en marcha, qu | procesos | 🟢 cumple |
| R48 | Géneros pensados para discos nuevos, no copiados de la agenda de conciertos: cada subgéner | datos | 🟢 cumple |
| P8 | Los discos de cada semana entran solos y a tiempo (la última recogida tiene ≤ 8 días) | procesos | 🟢 cumple |
| P9 | Todas las peticiones del chat apuntadas con sus requisitos; su estado se calcula solo (dat | procesos | 🟢 cumple |
| C21 | Cada canción de la ficha enlaza a su página (Deezer) | web | 🟢 cumple |
| X10 | El logo lleva al inicio (Novedades) | web | 🟢 cumple |
| X11 | «Quitar filtros» a la vista encima de los resultados en cuanto hay algún filtro | web | 🟢 cumple |
| X12 | Leyenda de las marcas (nota en color, puntos de fama, Destacado, Directo) a un toque desde | web | 🟢 cumple |
| X13 | Probado en tamaño Android (Pixel 9, 412 × 923) además de iPhone | web | 🟢 cumple |
| X14 | El encabezado de la semana dice la verdad («Esta semana» solo si es la semana actual) | web | 🟢 cumple |
| X15 | Al entrar con el navegador en inglés no se ve español y luego inglés (ningún fotograma con | web | 🟢 cumple |
| X16 | Al cargar, ninguna tarjeta enseña la portada de otro disco (la portada de cada disco no ca | web | 🟢 cumple |
| X17 | «Limpiar» en Filtros deja todo como al entrar: también el orden y Destacados | web | 🟢 cumple |
| X18 | La hoja de Filtros tiene aire entre sus bloques (≥ 8 px entre etiqueta y lo de encima): na | web | 🟢 cumple |
| X19 | La ficha del disco cabe en la pantalla: las reseñas tienen margen a los dos lados, sin des | web | 🟢 cumple |
| X21 | Al filtrar o buscar, la portada es una sola lista de resultados (los más conocidos primero | web | 🟢 cumple |
| X22 | Las portadas lentas (Cover Art Archive) se sirven desde la propia web y cargan al momento | web | 🟢 cumple |
| X29 | En la ficha de un disco la portada se ve al instante (la pequeña del listado) y la grande, | web | 🟢 cumple |
| X30 | «Limpiar» deja la web como al entrar: quita también la búsqueda por texto, el género de ar | web | 🟢 cumple |
| X23 | Cualquier filtro (también un rango de fechas, «Este año» o «Todas las fechas») termina en  | web | 🟢 cumple |
| X24 | En la discografía de un artista, los discos que tenemos reseñados se distinguen a simple v | web | 🟢 cumple |
| X25 | Márgenes coherentes en escritorio: logo, buscador, pestañas, chips de fechas y contenido e | web | 🟢 cumple |
| X26 | Los botones de escucha abren la aplicación (Tidal, Spotify, Apple Music) cuando el disco t | web | 🟢 cumple |
| X27 | Los filtros rápidos de fechas se ven enteros (ninguno cortado en el borde) o dejan claro q | web | 🟢 cumple |
| X28 | Los listados anuales completos de la web de listados (cada lista con su medio y sus discos | web | 🟢 cumple |
| X20 | Cada disco dice cuánto se fía uno de su fecha (alta, media o baja según cuántas pruebas co | web | 🟢 cumple |
| N1 | La carga de datos y el desarrollo de la web no se pisan: los datos generados van a su prop | proceso | ⚫ sin comprobación automática |
| N2 | La auditoría de mensajes revisa, petición por petición de la web, que la prueba mide lo pe | proceso | ⚫ sin comprobación automática |
| N3 | Velocidad medida de los listados y de la navegación entre ellos; portadas que faltan copia | web | ⚫ sin comprobación automática |
| N4 | Discografía del artista con tipo, orden y «ocultar singles»; puesto del año en la ficha; p | web | ⚫ sin comprobación automática |
| N5 | Página de géneros con descripción y número de discos; «Under the radar» (RYM, AOTY; Q090–Q | web | ⚫ sin comprobación automática |
| N6 | «Elige tu servicio» de escucha: el botón principal lleva al servicio preferido (Q085) | web | ⚫ sin comprobación automática |
| N7 | Proceso sano: pruebas estables en GitHub y nada se sube con pruebas rotas; cada mensaje de | proceso | ⚫ sin comprobación automática |
| X31 | En la página del artista, la discografía se puede filtrar por tipo (álbumes, EP, directos, | web | 🟢 cumple |
| X32 | En la página del artista, la discografía se puede ordenar por más nuevo, más antiguo y mej | web | 🟢 cumple |
| X34 | Cada fila de la discografía lleva portada (o marcador), año y, en los discos que tenemos,  | web | 🟢 cumple |
| X35 | La ficha dice el puesto del disco en «Lo mejor» de su año («Puesto n.º 3 de 2026»), igual  | web | 🟢 cumple |
| X38 | Hay una pantalla «Géneros» con todos los subgéneros de nuestra clasificación, cada uno con | web | 🟢 cumple |
| X39 | Un género tiene dirección propia («?genero=»): recargar lo conserva, «Atrás» vuelve a la p | web | 🟢 cumple |
| X40 | La portada tiene «Under the radar»: discos con varias reseñas de medios y poca fama (el cr | web | 🟢 cumple |
| X41 | En inglés, la pantalla de Géneros, la miga y «Under the radar» salen en inglés, sin texto  | web | 🟢 cumple |
| X42 | Hay un ajuste «Mi servicio de escucha» en la ficha; se guarda en el navegador y se recuerd | web | 🟢 cumple |
| X43 | El botón principal de la ficha lleva al servicio elegido (enlace directo, o su búsqueda co | web | 🟢 cumple |
| X44 | Los enlaces de canción de la ficha buscan en el servicio elegido y cambian al cambiar de s | web | 🟢 cumple |
| X45 | La portada pone primero discos conocidos de todos los estilos: al menos el 60 % de los 12  | web | 🟢 cumple |
| X46 | La portada agrupa los discos por semanas (cada semana abarca 7 días como mucho) con la más | web | 🟢 cumple |
| X47 | La ficha de un disco con notas lleva portada, artista, título, fecha, sello, subgéneros, n | web | 🟢 cumple |
| X48 | Los filtros empiezan en 5 meses y dos subgéneros a la vez suman sus discos, con la cuenta  | web | 🟢 cumple |
| X49 | «Lo mejor» del año está ponderado por número de reseñas: un disco con 1 reseña solo va por | web | 🟢 cumple |
| X50 | El porcentaje de discos con enlace directo (no solo búsqueda) en Tidal, Spotify y Apple Mu | datos | 🔴 no cumple |
| X51 | Al tocar un disco no sale el destello azul del navegador y la ficha no muestra un aro azul | web | 🟢 cumple |
| X52 | La cabecera tiene aire entre sus filas (logo y buscador, familias, filtros de fecha y filt | web | 🟢 cumple |
| X53 | En la ficha, pasar al disco anterior o siguiente tarda menos de 0,6 s hasta ver el nuevo d | web | 🟢 cumple |
| X54 | En un móvil lento (CPU 4× más lenta) cambiar de familia, de sección o de fechas repinta el | web | 🟢 cumple |
| X55 | Con una conexión 4G (1,6 Mbit/s, 150 ms) abrir la ficha de un disco enseña título y portad | web | 🟢 cumple |
| X56 | Al apoyar el dedo (o pasar el ratón) sobre un disco ya se piden su detalle y su portada gr | web | 🟢 cumple |
| X37 | En «Lo mejor» el filtro de género reduce la lista (todas las filas son de ese género) y se | web | 🟢 cumple |
| X57 | Con una semana elegida hay flechas para ir a la semana anterior y a la siguiente (la sigui | web | 🟢 cumple |
