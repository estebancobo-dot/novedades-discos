# Validación automática · 2026-12-05

Generado por `python -m scraper.validar` (cada semana en la Action). Cada requisito de `data/requisitos.yaml` se comprueba solo, con los datos; nada se revisa a mano.

🟢 cumple · 🟡 aviso · 🔴 no cumple · ⚪ sin datos todavía · ⚫ sin comprobación automática

## Por capa

| Capa | 🟢 | 🟡 | 🔴 | ⚪ | ⚫ |
|---|---:|---:|---:|---:|---:|
| alcance | 0 | 0 | 1 | 0 | 0 |
| clasificacion | 2 | 0 | 5 | 0 | 0 |
| datos | 8 | 0 | 2 | 1 | 0 |
| descubrimiento | 3 | 0 | 1 | 0 | 0 |
| estudio | 2 | 0 | 0 | 0 | 0 |
| fuentes | 12 | 1 | 0 | 0 | 4 |
| informe | 1 | 0 | 0 | 0 | 0 |
| procesos | 16 | 1 | 0 | 0 | 2 |
| publicacion | 1 | 0 | 0 | 0 | 0 |
| reglas | 4 | 0 | 0 | 0 | 0 |
| validacion | 5 | 0 | 0 | 0 | 0 |
| web | 110 | 0 | 0 | 0 | 2 |

**Total: 184 requisitos** · cumplen 164 · aviso 2 · no cumplen 9 · sin datos 1 · sin comprobación 8

## Cambios bruscos frente a la ejecución anterior

- fuente «radar_deezer»: 967 → 4572
- motivo «no es nuevo»: 63 → 330
- fuente «glide» ha dejado de dar discos (2 → 0)

## Comprobaciones que fallan o avisan

- 🔴 **familias_presentes**: mínimo 20 por familia — punkgarage 500, indiepop 661, rockmetal 1885, synthdark 236, hardrock 636, cantautores 185, country 1358, blues 307
    - folk: 0
    - metal: 0
    - rock: 0
- 🔴 **taxonomia_valida**: subgéneros y familias que no existen en la taxonomía — 2408
    - The Molotovs – Welcome To Urbia: ['mod', 'punk']
    - Panchiko – Chimera: ['alternative-rock', 'indie-rock', 'dream-pop', 'emo']
    - Bullet for My Valentine – Social Apocalypse: ['metalcore']
    - Bruce Dickinson – PsychoGod: ['heavy-metal']
    - The Chats – Half Cut: ['punk', 'garage-rock', 'hard-rock']
- 🔴 **coherencia_fuentes**: 908 de 1297; mínimo 90.0 % — 70.0
    - Tophouse – The Bigger Picture: fuente de country, subgéneros ['indie-folk']
    - in:tides – In:Tides: fuente de metal, subgéneros ['instrumental', 'post-rock']
    - Grymheart – Wake Not The Beast: fuente de metal, subgéneros ['folk-metal', 'power-metal']
    - Girish and The Chronicles – Disintegrate: fuente de hardrock, subgéneros ['hard-rock']
    - Yngwie Malmsteen – Hell or High Water: fuente de hardrock, subgéneros ['heavy-metal', 'power-metal']
- 🔴 **muestra_de_referencia**: 44 de 53 discos de referencia exactamente bien; mínimo 85.0 % — 83.0
    - Onasander & RNGMNN – Illumination Phases: ha desaparecido de la web
    - Sick Joy – More Forever: le falta alternative-rock
    - The Notwist – News from Planet Zombie: sobra post-hardcore|post-rock
    - Art d’Ecco – Scheele's Green: le falta glam-sleaze
    - Linda Perry – Let It Die Here: sobra classic-rock
- 🔴 **acuerdo_wikipedia**: 101 de 167 discos con la familia que indica Wikipedia; mínimo 85.0 % — 60.5
    - Beyond the Black – Break the Silence: Wikipedia «Power metal, symphonic metal», aquí ['rockmetal']
    - Crystal Lake – The Weight of Sound: Wikipedia «Metalcore, deathcore», aquí ['rockmetal']
    - The Damned – Not Like Everybody Else: Wikipedia «Rock», aquí ['punkgarage', 'rockmetal']
    - Poppy – Empty Hands: Wikipedia «Metalcore, alternative metal, industrial metal», aquí ['rockmetal']
    - Textures – Genotype: Wikipedia «Progressive metalcore, djent», aquí ['rockmetal']
- 🔴 **resenas_por_mes**: % de discos con reseña por familia y mes; ningún mes por debajo del 50% de su media — blues {'2026-01': 75.9, '2026-02': 68.4, '2026-03': 82.4, '2026-04': 72.0, '2026-05': 74.3, '2026-06': 84.6, '2026-07': 96.0, '2026-08': 76.9, '2026-09': 93.8, '2026-10': 76.3, '2026-11': 66.7}, cantautores {'2026-05': 25.9, '2026-06': 55.6, '2026-08': 54.5, '2026-09': 33.3, '2026-10': 30.0}, country {'2026-01': 20.4, '2026-02': 16.4, '2026-03': 39.6, '2026-04': 47.4, '2026-05': 46.2, '2026-06': 53.8, '2026-07': 68.4, '2026-08': 60.7, '2026-09': 70.7, '2026-10': 61.6, '2026-11': 58.8}, hardrock {'2026-01': 50.0, '2026-02': 41.9, '2026-03': 51.4, '2026-04': 52.9, '2026-05': 54.3, '2026-06': 76.1, '2026-07': 47.7, '2026-08': 37.8, '2026-09': 37.4, '2026-10': 39.3, '2026-11': 44.1}, indiepop {'2026-01': 15.0, '2026-02': 12.7, '2026-03': 19.1, '2026-04': 17.9, '2026-05': 23.8, '2026-06': 23.4, '2026-07': 27.8, '2026-08': 32.8, '2026-09': 20.0, '2026-10': 15.4, '2026-11': 16.3}, punkgarage {'2026-01': 31.0, '2026-02': 44.7, '2026-03': 51.4, '2026-04': 37.2, '2026-05': 44.3, '2026-06': 34.7, '2026-07': 48.9, '2026-08': 38.5, '2026-09': 39.6, '2026-10': 27.3, '2026-11': 33.3}, rockmetal {'2026-01': 47.8, '2026-02': 58.2, '2026-03': 54.3, '2026-04': 53.6, '2026-05': 56.7, '2026-06': 58.6, '2026-07': 53.3, '2026-08': 60.9, '2026-09': 50.0, '2026-10': 45.8, '2026-11': 46.6}, synthdark {'2026-01': 27.8, '2026-02': 28.6, '2026-03': 13.6, '2026-04': 16.7, '2026-05': 30.8, '2026-06': 17.4, '2026-07': 40.0, '2026-09': 9.1, '2026-10': 26.9, '2026-11': 0.0}
    - country 2026-01: 20.4 % (media de la familia 49 %)
    - country 2026-02: 16.4 % (media de la familia 49 %)
    - synthdark 2026-09: 9.1 % (media de la familia 21 %)
    - synthdark 2026-11: 0.0 % (media de la familia 21 %)
- 🔴 **perdidos_reportados**: 1 de 3 en la web; 0 con causa apuntada — 1
    - Caitlyn Smith – Peace in My Mind
    - Zeitgeist – These Colours
- 🔴 **taxonomia_util**: 8 de 54 subgéneros con pocos discos; familias demasiado grandes: country, rockmetal (propuesta en docs/taxonomia-propuesta.md) — subgeneros_pocos 8, familias_grandes 2
    - familia con más del 30 %: country (1316 de 3877)
    - familia con más del 30 %: rockmetal (1840 de 3877)
    - subgénero con menos de 10 discos: acoustic-blues (0)
    - subgénero con menos de 10 discos: alternative-metal (0)
    - subgénero con menos de 10 discos: classic-hard-rock (6)
- 🟡 **fuentes_por_familia**: fuentes especializadas por familia (mínimo 5; además cuentan las generales y los radares) — country 20, hardrock 17, metal 4, blues 5, punkgarage 1, indiepop 1, synthdark 4, folk 1
    - folk: 1
    - metal: 4
    - rock: 0
    - punkgarage: 1
    - indiepop: 1
- 🟡 **pruebas_por_fuente**: cada disco con fuente y fecha; falta la confianza por fuente (P7) — 60.7

## Tus peticiones (`data/peticiones.yaml`)

**74 peticiones** sacadas del chat · cumplidas 54 · pendientes 19 · rechazadas por una regla tuya 1. El estado sale de sus requisitos: una petición está cumplida solo si todos sus requisitos están en verde.

| Petición | Mensaje | Qué pediste | Estado | Requisitos que faltan |
|---|---:|---|---|---|
| Q001 | 1 | Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés | 🔴 pendiente | R1 |
| Q003 | 1 | Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera | 🔴 pendiente | R8, M2 |
| Q005 | 1 | Nunca crear subgéneros automáticamente: proponerlos en el informe | 🔴 pendiente | R11 |
| Q008 | 1 | Buscar 5 fuentes más por familia y proponerlas | 🔴 pendiente | R15 |
| Q009 | 1 | Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, res | 🔴 pendiente | R26 |
| Q016 | 1 | Plan corto antes de programar y un commit por fase | 🔴 pendiente | R34 |
| Q018 | 2 | Preguntas y explicaciones sin tecnicismos | 🔴 pendiente | M5 |
| Q022 | 8 | Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases | 🔴 pendiente | M7 |
| Q023 | 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia | 🔴 pendiente | M8 |
| Q027 | 13 | Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) | 🔴 pendiente | R9 |
| Q033 | 24 | ¿Tidal tiene API gratis? | 🔴 pendiente | M10, R25 |
| Q051 | 57 | Saber cómo entran los discos nuevos cada semana y que no se pierden | 🔴 pendiente | R44 |
| Q052 | 57 | Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) | 🔴 pendiente | R13 |
| Q058 | 76 | Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) | 🔴 pendiente | R13 |
| Q061 | 80 | ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensi | 🔴 pendiente | R44 |
| Q062 | — | ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) | 🔴 pendiente | R45 |
| Q068 | 85 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados | 🔴 pendiente | P7 |
| Q072 | 86 | ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o pareci | 🔴 pendiente | R48 |
| Q073 | 88 | Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) | 🔴 pendiente | R48 |
| Q025 | 10 | Pruebas de concepto saltándose Cloudflare con otras apps | ⛔ rechazada | La regla del propio usuario (mensaje 1 y CLAUDE.md) es no saltarse captchas ni b |
| Q002 | 1 | Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo | 🟢 cumplida | — |
| Q004 | 1 | Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv | 🟢 cumplida | — |
| Q006 | 1 | Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha | 🟢 cumplida | — |
| Q007 | 1 | Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar | 🟢 cumplida | — |
| Q010 | 1 | Portada: cuadrícula de portadas por semana, la más reciente arriba | 🟢 cumplida | — |
| Q011 | 1 | Ficha: portada, artista, título, fecha, sello, subgéneros, reseñado en (con notas) y enlaces | 🟢 cumplida | — |
| Q012 | 1 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello y búsqueda | 🟢 cumplida | — |
| Q013 | 1 | Pensada primero para móvil | 🟢 cumplida | — |
| Q014 | 1 | Estática en GitHub Pages y datos actualizados cada semana con una Action | 🟢 cumplida | — |
| Q015 | 1 | Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con A | 🟢 cumplida | — |
| Q017 | 1 | No inventar datos ni fuentes; si algo no funciona, decirlo y seguir | 🟢 cumplida | — |
| Q019 | 3 | LLM solo con el plan Pro, sin clave ni gasto (repetido en los mensajes 44, 45, 46 y 51) | 🟢 cumplida | — |
| Q020 | 4 | Extensible sin código escrito a mano: todo configurable | 🟢 cumplida | — |
| Q021 | 4 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY (también e | 🟢 cumplida | — |
| Q024 | 9 | Usar de verdad los repositorios que he pasado | 🟢 cumplida | — |
| Q026 | 11 | Usar la lista de Wikipedia «List of 2026 albums» | 🟢 cumplida | — |
| Q028 | 13 | Sacar los discos de todo 2026 | 🟢 cumplida | — |
| Q029 | 13 | Vistas reducidas con los mejores discos de cada año | 🟢 cumplida | — |
| Q030 | 15 | UX moderna, usable y flexible tras un estudio del estado del arte a fondo de todas las webs parecidas | 🟢 cumplida | — |
| Q031 | 16 | Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) | 🟢 cumplida | — |
| Q032 | 22 | Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23) | 🟢 cumplida | — |
| Q034 | 25 | Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) | 🟢 cumplida | — |
| Q035 | 27 | Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro | 🟢 cumplida | — |
| Q036 | 29 | Ser automático y autónomo | 🟢 cumplida | — |
| Q037 | 31 | Lo mejor del año: cómo se hace y qué géneros incluye | 🟢 cumplida | — |
| Q038 | 32 | No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) | 🟢 cumplida | — |
| Q039 | 34 | Listas de fin de año de yearendlists.com (AllMusic y todas las de discos) | 🟢 cumplida | — |
| Q040 | 36 | ¿Aportan Musicboard, MusicTaste y The Shfl? | 🟢 cumplida | — |
| Q041 | 42 | Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? | 🟢 cumplida | — |
| Q042 | 43 | Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad,  | 🟢 cumplida | — |
| Q043 | 47 | Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? | 🟢 cumplida | — |
| Q044 | 48 | Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado | 🟢 cumplida | — |
| Q045 | 49 | Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar | 🟢 cumplida | — |
| Q046 | 52 | Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) | 🟢 cumplida | — |
| Q047 | 54 | Aprobar las peticiones de cambio de forma automática | 🟢 cumplida | — |
| Q048 | 55 | Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros | 🟢 cumplida | — |
| Q049 | 56 | Revisar a fondo New Music Tracker | 🟢 cumplida | — |
| Q050 | 57 | Poder cargar el año 2025 en el futuro | 🟢 cumplida | — |
| Q053 | 59 | Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada | 🟢 cumplida | — |
| Q054 | 62 | Web en inglés y español con selector (y el 63: cambiar el título) | 🟢 cumplida | — |
| Q055 | 67 | Lo valoras tú contra los requisitos, no yo | 🟢 cumplida | — |
| Q056 | 73 | Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos e | 🟢 cumplida | — |
| Q057 | 74 | Todos los años y meses en los filtros y filtros rápidos de fechas | 🟢 cumplida | — |
| Q059 | 76 | Enlace a Tidal (¿fijo o búsqueda?) | 🟢 cumplida | — |
| Q060 | 77 | Enlace de cada canción | 🟢 cumplida | — |
| Q063 | 83 | Navegación y usabilidad con un estudio de la UX más moderna | 🟢 cumplida | — |
| Q064 | 85 | En el móvil (Pixel 9): cómo se vuelve al inicio y cómo se limpian los filtros; menos confuso | 🟢 cumplida | — |
| Q065 | 85 | Qué significan Destacados (Featured) y los distintos iconos | 🟢 cumplida | — |
| Q066 | 85 | Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos | 🟢 cumplida | — |
| Q067 | 85 | Que los discos de cada semana entren solos | 🟢 cumplida | — |
| Q069 | 85 | ¿Se han tenido en cuenta las listas de años que pasé? | 🟢 cumplida | — |
| Q070 | 85 | Cómo se decidieron los géneros y subgéneros | 🟢 cumplida | — |
| Q071 | 85 | Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat | 🟢 cumplida | — |
| Q074 | 90 | Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens | 🟢 cumplida | — |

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
| W7 | 8 de 9 | F8 |
| W8 | 🟢 18 de 18 | — |
| W9 | 🟢 9 de 9 | — |
| W10 | 🟢 7 de 7 | — |

## Todos los requisitos

| ID | Requisito | Capa | Estado |
|---|---|---|---|
| R1 | Web de novedades de country/americana/folk y hard rock/AOR | alcance | 🔴 no cumple |
| R2 | Solo discos en inglés | reglas | 🟢 cumple |
| R3 | "Mejor que el mercado" frente a AOTY (más discos, antes, subgénero correcto) y decirlo si  | descubrimiento | 🟢 cumple |
| R4 | Descartar EP | reglas | 🟢 cumple |
| R41 | Solo discos: nada de titulares de noticia (estrenos de canciones, fichajes, anuncios) | reglas | 🟢 cumple |
| R5 | Descartar reediciones / remasters | reglas | 🟢 cumple |
| R6 | Todo 2026 (enero–diciembre) además de los 5 últimos meses | descubrimiento | 🟢 cumple |
| R7 | "Lo mejor de cada año" | web | 🟢 cumple |
| R8 | Taxonomía cerrada del usuario con alias | clasificacion | 🔴 no cumple |
| R9 | Familias "en foco" de agenda-conciertos (rock y metal, punk y garage, indie y pop-rock, bl | clasificacion | 🔴 no cumple |
| R10 | Etiqueta nueva → LLM una sola vez → mapeo_etiquetas.csv | clasificacion | 🟢 cumple |
| R11 | Nunca crear subgéneros; proponerlos en el informe | clasificacion | 🔴 no cumple |
| R12 | LLM solo con el plan Pro, sin pagar API | procesos | 🟢 cumple |
| R13 | Clasificación correcta | clasificacion | 🔴 no cumple |
| R14 | Verificar cada fuente propuesta | fuentes | 🟢 cumple |
| R15 | 5 fuentes extra por familia | fuentes | 🟡 aviso |
| R16 | Usar todas las fuentes posibles | fuentes | 🟢 cumple |
| R17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | fuentes | 🟢 cumple |
| R18 | Captcha o bloqueo: no saltarlo, avisar | fuentes | 🟢 cumple |
| R19 | Respetar robots.txt | fuentes | 🟢 cumple |
| R20 | No inventar datos ni fuentes | datos | 🟢 cumple |
| R21 | Extensible sin código: nuevas fuentes solo con configuración | fuentes | 🟢 cumple |
| R22 | Wikipedia "List of 2026 albums" | fuentes | 🟢 cumple |
| R23 | Usar los repositorios compartidos (agenda-conciertos, radar de MusicBrainz, Deezer, UI de  | fuentes | 🟢 cumple |
| R24 | Year End Lists; evaluar Musicboard, MusicTaste, Shfl, New Music Tracker | fuentes | 🟢 cumple |
| R25 | Spotify, Tidal | fuentes | ⚫ sin comprobación automática |
| R26 | Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, ti | datos | 🔴 no cumple |
| R27 | Cuadrícula de portadas por semanas, lo más reciente arriba | web | 🟢 cumple |
| R28 | Ficha del disco | web | 🟢 cumple |
| R29 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello, búsqueda | web | 🟢 cumple |
| R30 | Pensada para móvil | web | 🟢 cumple |
| R31 | Estática en GitHub Pages | publicacion | 🟢 cumple |
| R32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS,  | web | 🟢 cumple |
| R33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | estudio | 🟢 cumple |
| R34 | Plan corto y OK antes de programar; un commit por fase | procesos | ⚫ sin comprobación automática |
| R35 | Action semanal | procesos | 🟢 cumple |
| R36 | Todo automático, sin sesión ni gasto | procesos | 🟢 cumple |
| R37 | Persistencia, tolerancia a fallos, reanudar | procesos | 🟢 cumple |
| R38 | Escenarios nominales, de borde, esquina y error | procesos | 🟢 cumple |
| R39 | Rendimiento | web | 🟢 cumple |
| R40 | Secretos fuera del chat y del código | procesos | 🟢 cumple |
| M1 | El informe debe dar: discos por familia y subgénero, % con subgénero, % en Bandcamp, disco | informe | 🟢 cumple |
| M2 | Subgéneros "frontera" (country-blues, southern-gospel, heartland-rock; melodic-metal, powe | clasificacion | 🔴 no cumple |
| M3 | Un disco puede tener varios subgéneros | clasificacion | 🟢 cumple |
| M4 | Fuentes concretas de prensa, listados y sellos | fuentes | 🟢 cumple |
| M5 | Preguntas y explicaciones no técnicas | procesos | ⚫ sin comprobación automática |
| M6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMu | fuentes | 🟢 cumple |
| M7 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify | fuentes | ⚫ sin comprobación automática |
| M8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBea | fuentes | ⚫ sin comprobación automática |
| M9 | Pruebas de concepto saltándose Cloudflare | fuentes | 🟢 cumple |
| M10 | ¿Tidal tiene API gratis? | fuentes | ⚫ sin comprobación automática |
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
| F8 | "Tal día como hoy": discos que cumplen años | web | ⚫ sin comprobación automática |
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
| P4 | Validación automática del procesamiento | procesos | 🟢 cumple |
| P5 | Estudio del estado del arte repetible | procesos | 🟢 cumple |
| P7 | Cada disco con sus pruebas por fuente (quién lo anunció, cuándo, con qué fecha) y una conf | procesos | 🟡 aviso |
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
| R44 | Los discos que el usuario dijo que faltaban están en la web o tienen su causa apuntada (da | descubrimiento | 🔴 no cumple |
| R45 | Los discos conocidos tienen sus críticas (≥ 3 reseñas en el 90 % de los que tienen nota de | datos | ⚪ sin datos todavía |
| R46 | Decisiones de géneros y subgéneros explicadas (de dónde sale cada familia y cada regla) en | datos | 🟢 cumple |
| R47 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados, | procesos | 🟢 cumple |
| P10 | Lo largo (recogidas, reclasificación, releer fuentes) se hace en GitHub y no en la sesión: | procesos | 🟢 cumple |
| R48 | Géneros pensados para discos nuevos, no copiados de la agenda de conciertos: cada subgéner | datos | 🔴 no cumple |
| P8 | Los discos de cada semana entran solos y a tiempo (la última recogida tiene ≤ 8 días) | procesos | 🟢 cumple |
| P9 | Todas las peticiones del chat apuntadas con sus requisitos; su estado se calcula solo (dat | procesos | 🟢 cumple |
| C21 | Cada canción de la ficha enlaza a su página (Deezer) | web | 🟢 cumple |
| X10 | El logo lleva al inicio (Novedades) | web | 🟢 cumple |
| X11 | «Quitar filtros» a la vista encima de los resultados en cuanto hay algún filtro | web | 🟢 cumple |
| X12 | Leyenda de las marcas (nota en color, puntos de fama, Destacado, Directo) a un toque desde | web | 🟢 cumple |
| X13 | Probado en tamaño Android (Pixel 9, 412 × 923) además de iPhone | web | 🟢 cumple |
| X14 | El encabezado de la semana dice la verdad («Esta semana» solo si es la semana actual) | web | 🟢 cumple |
