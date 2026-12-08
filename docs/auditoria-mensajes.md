# Auditoría de mensajes

Escrita sola por `python -m scraper.auditoria`. Cruza cada petición de `data/peticiones.yaml` con sus requisitos y con la evidencia real de la última validación (comprobaciones de datos y prueba en navegador). **Verde = alguna prueba en navegador la comprueba; amarillo = solo se comprueba con datos (no se mira la web); naranja = falta la prueba; rojo = falla.**

| Evidencia | Peticiones |
|---|---:|
| 🟢 navegador | 22 |
| 🟡 solo datos | 81 |
| 🟠 sin prueba | 0 |
| ⏳ pendiente del plan | 7 |
| 🔴 falla | 9 |
| ⛔ rechazada por una regla tuya | 1 |

## Peticiones por revisar (naranja y rojo)

- **Q004** (mensaje 1): Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv
  - R10 · mapeo_sin_pendientes: aviso
- **Q009** (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan
  - R26 · resenas_cobertura: fallo
  - R26 · resenas_por_mes: fallo
- **Q038** (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33)
  - P4 · descartes_con_resenas: aviso
- **Q043** (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa?
  - P4 · descartes_con_resenas: aviso
- **Q046** (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53)
  - P4 · descartes_con_resenas: aviso
- **Q051** (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden
  - R44 · perdidos_reportados: aviso
- **Q052** (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas)
  - P4 · descartes_con_resenas: aviso
- **Q053** (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada
  - P4 · descartes_con_resenas: aviso
- **Q061** (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82)
  - R44 · perdidos_reportados: aviso

## Todas las peticiones

| Petición | Msj | Qué pediste | Evidencia | Requisitos |
|---|---:|---|---|---|
| Q001 | 1 | Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés | 🟡 solo datos | R1, R2 |
| Q002 | 1 | Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo | 🟡 solo datos | R3 |
| Q003 | 1 | Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera | 🟡 solo datos | R8, M2, M3 |
| Q004 | 1 | Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv | 🔴 falla | R10 |
| Q005 | 1 | Nunca crear subgéneros automáticamente: proponerlos en el informe | 🟡 solo datos | R11 |
| Q006 | 1 | Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha | 🟡 solo datos | R14, M4, R18 |
| Q007 | 1 | Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar | 🟡 solo datos | R17, R18, R19 |
| Q008 | 1 | Buscar 5 fuentes más por familia y proponerlas | 🟡 solo datos | R15 |
| Q009 | 1 | Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, res | 🔴 falla | R26, R4 |
| Q010 | 1 | Portada: cuadrícula de portadas por semana, la más reciente arriba | 🟢 navegador | R27 |
| Q011 | 1 | Ficha: portada, artista, título, fecha, sello, subgéneros, reseñado en (con notas) y enlaces | 🟢 navegador | R28 |
| Q012 | 1 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello y búsqueda | 🟢 navegador | R29 |
| Q013 | 1 | Pensada primero para móvil | 🟢 navegador | R30, X13 |
| Q014 | 1 | Estática en GitHub Pages y datos actualizados cada semana con una Action | 🟡 solo datos | R31, R35, P8 |
| Q015 | 1 | Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con A | 🟡 solo datos | M1 |
| Q016 | 1 | Plan corto antes de programar y un commit por fase | 🟡 solo datos | R34 |
| Q017 | 1 | No inventar datos ni fuentes; si algo no funciona, decirlo y seguir | 🟡 solo datos | R20 |
| Q018 | 2 | Preguntas y explicaciones sin tecnicismos | 🟡 solo datos | M5 |
| Q019 | 3 (+44,45,46,51) | LLM solo con el plan Pro, sin clave ni gasto (repetido en los mensajes 44, 45, 46 y 51) | 🟡 solo datos | R12 |
| Q020 | 4 | Extensible sin código escrito a mano: todo configurable | 🟡 solo datos | R21 |
| Q021 | 4 (+6) | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY (también e | 🟡 solo datos | M6 |
| Q022 | 8 | Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases | 🟡 solo datos | M7 |
| Q023 | 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia | 🟡 solo datos | M8 |
| Q024 | 9 | Usar de verdad los repositorios que he pasado | 🟡 solo datos | R23 |
| Q025 | 10 | Pruebas de concepto saltándose Cloudflare con otras apps | ⛔ | M9 |
| Q026 | 11 | Usar la lista de Wikipedia «List of 2026 albums» | 🟡 solo datos | R22 |
| Q027 | 13 (+14) | Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) | 🟡 solo datos | R9, R46 |
| Q028 | 13 | Sacar los discos de todo 2026 | 🟡 solo datos | R6 |
| Q029 | 13 | Vistas reducidas con los mejores discos de cada año | 🟢 navegador | R7, F1, F4 |
| Q030 | 15 | UX moderna, usable y flexible tras un estudio del estado del arte a fondo de todas las webs parecidas | 🟡 solo datos | R32, P5, X1, X2, X3, X4 |
| Q031 | 16 (+17,26,30,57) | Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) | 🟡 solo datos | R33, P6 |
| Q032 | 22 (+23) | Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23) | 🟡 solo datos | R23, P5 |
| Q033 | 24 | ¿Tidal tiene API gratis? | 🟡 solo datos | M10, R25 |
| Q034 | 25 (+47,48) | Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) | 🟡 solo datos | P9, R37 |
| Q035 | 27 | Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro | 🟡 solo datos | R40 |
| Q036 | 29 | Ser automático y autónomo | 🟡 solo datos | R36 |
| Q037 | 31 | Lo mejor del año: cómo se hace y qué géneros incluye | 🟡 solo datos | R7, F1, F2, F5 |
| Q038 | 32 (+33) | No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) | 🔴 falla | R16, R36, P4 |
| Q039 | 34 | Listas de fin de año de yearendlists.com (AllMusic y todas las de discos) | 🟡 solo datos | R24, F4 |
| Q040 | 36 | ¿Aportan Musicboard, MusicTaste y The Shfl? | 🟡 solo datos | R24 |
| Q041 | 42 | Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? | 🟡 solo datos | R37, R31, M11 |
| Q042 | 43 | Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad,  | 🟡 solo datos | R37, R38, R39, R12, R32, P5, R36 |
| Q043 | 47 | Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? | 🔴 falla | P9, P4, P5 |
| Q044 | 48 | Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado | 🟡 solo datos | P9 |
| Q045 | 49 | Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar | 🟡 solo datos | P9, R37 |
| Q046 | 52 (+53) | Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) | 🔴 falla | R36, P4 |
| Q047 | 54 | Aprobar las peticiones de cambio de forma automática | 🟡 solo datos | K1 |
| Q048 | 55 | Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros | 🟡 solo datos | B1, J1, B4, C4, C5, D1, I3 |
| Q049 | 56 | Revisar a fondo New Music Tracker | 🟡 solo datos | M11, K3 |
| Q050 | 57 | Poder cargar el año 2025 en el futuro | 🟡 solo datos | P1 |
| Q051 | 57 | Saber cómo entran los discos nuevos cada semana y que no se pierden | 🔴 falla | P2, P3, P8, R43, R44 |
| Q052 | 57 (+58) | Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) | 🔴 falla | P4, R13, P3 |
| Q053 | 59 | Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada | 🔴 falla | P4, R37, K1 |
| Q054 | 62 (+63) | Web en inglés y español con selector (y el 63: cambiar el título) | 🟢 navegador | L1, L2, L3, L4, L5, L6 |
| Q055 | 67 | Lo valoras tú contra los requisitos, no yo | 🟡 solo datos | K1 |
| Q056 | 73 | Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos e | 🟢 navegador | U1, U2, U3, U4, U5, U6, U7, U8, U9, U10 |
| Q057 | 74 | Todos los años y meses en los filtros y filtros rápidos de fechas | 🟢 navegador | E11, E12 |
| Q058 | 76 | Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) | 🟡 solo datos | R13 |
| Q059 | 76 | Enlace a Tidal (¿fijo o búsqueda?) | 🟢 navegador | C8 |
| Q060 | 77 | Enlace de cada canción | 🟢 navegador | C21 |
| Q061 | 80 (+81,82) | ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensi | 🔴 falla | R44, P3, R16 |
| Q062 | 0 | ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) | 🟡 solo datos | R45 |
| Q063 | 83 | Navegación y usabilidad con un estudio de la UX más moderna | 🟢 navegador | X1, X2, X3, X4, X5, X6, X7, X8, X9 |
| Q064 | 85 | En el móvil (Pixel 9): cómo se vuelve al inicio y cómo se limpian los filtros; menos confuso | 🟢 navegador | X10, X11, X13, X14 |
| Q065 | 85 | Qué significan Destacados (Featured) y los distintos iconos | 🟢 navegador | X12 |
| Q066 | 85 | Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos | 🟡 solo datos | R42, R43 |
| Q067 | 85 | Que los discos de cada semana entren solos | 🟡 solo datos | P2, P8 |
| Q068 | 85 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados | 🟡 solo datos | P7, P1, R47 |
| Q069 | 85 | ¿Se han tenido en cuenta las listas de años que pasé? | 🟡 solo datos | R24, F4 |
| Q070 | 85 | Cómo se decidieron los géneros y subgéneros | 🟡 solo datos | R46 |
| Q071 | 85 | Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat | 🟡 solo datos | P9, R36 |
| Q072 | 86 | ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o pareci | 🟡 solo datos | R48 |
| Q073 | 88 | Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) | 🟡 solo datos | R48, R46 |
| Q074 | 90 | Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens | 🟡 solo datos | P9, P10 |
| Q075 | 91 | Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan | 🟡 solo datos | P11 |
| Q076 | 92 | Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada | 🟡 solo datos | P10, P11 |
| Q077 | 93 | Qué hay en la web y qué discos entran este sábado: la recogida programada tiene que funcionar sí o sí | 🟡 solo datos | P8, P2 |
| Q078 | 95 | No perder trabajo por cortes (¿qué persistencia y cada cuánto?) y no tener que abrir él sesiones nuevas | 🟡 solo datos | P10, P2 |
| Q079 | 97 | ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan;  | 🟡 solo datos | P10, P11 |
| Q080 | 102 (+103,105) | Que decida yo la arquitectura y el orden: sin ruido, sin gastar tokens, automático y asíncrono (fusión automát | 🟡 solo datos | P10, P2 |
| Q081 | 107 | Seguir todo de forma automática sin consultarle, salvo lo que se salga de lo planeado | 🟡 solo datos | P10 |
| Q082 | 109 | Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, por | 🟢 navegador | X15, X16, X17, X18, U10 |
| Q083 | 117 | Hacer de forma continuada todas las tareas posibles hasta acabar el plan, validado al 100 % y automático (sin  | 🟡 solo datos | P10 |
| Q084 | 122 | Análisis honesto y completo (qué queda del plan; usabilidad y funcional; cada pantalla revisada; carga lenta;  | 🟢 navegador | X23, X24, X25, X26, X27, X28 |
| Q085 | 123 | La foto del detalle de un disco tarda ~2 s con 5G/wifi y los listados tardan; comprobar que «Limpiar filtros»  | 🟢 navegador | X29, X30, X26, X23, X24, X25, X27, X28 |
| Q086 | 124 | Cómo solucionar que AOTY, RYM y AllMusic bloqueen con Cloudflare (hoy solo se conocen por documentación). Resp | 🟡 solo datos | R3 |
| Q087 | 131 | Capturas hechas por el usuario de AllMusic (nuevos lanzamientos por semana, ficha de disco, crítica, lista de  | 🟡 solo datos | R3 |
| Q088 | 132 | Capturas hechas por el usuario de Album of the Year (portada, ficha de disco con notas de crítica y de usuario | 🟡 solo datos | R3 |
| Q089 | 133 | Último lote de capturas de AOTY (discografía del artista con filtros y orden, lista de temas con nota, y la pá | 🟡 solo datos | X28, R3 |
| Q090 | 134 | Lote 1 de capturas de RYM (portada, reseñas, ficha de disco y de artista con discografía) como referencia, ya  | 🟡 solo datos | R3 |
| Q091 | 135 | Lote 2 de capturas de RYM (resto de la discografía por tipo y la página de géneros con sus subgéneros) como re | 🟡 solo datos | R3 |
| Q092 | 136 | Último lote de capturas de RYM (fin de géneros, listas de éxitos del año con notas y enlaces de escucha, y lis | 🟡 solo datos | R3 |
| Q093 | 139 (+138) | Analizar al 100 % y a bajo nivel las 3 webs de referencia (AllMusic, AOTY, RYM) para saber qué cambiar y en qu | 🟡 solo datos | R3 |
| Q094 | 141 (+142) | Separar el desarrollo de la interfaz de la web de la carga de discos (hoy chocan y no se puede publicar mientr | 🟡 solo datos | R31 |
| Q095 | 143 | ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del pl | ⏳ pendiente del plan | N1, N2, N3, N4, N5, N6 |
| Q096 | 144 (+145,146) | Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel  | ⏳ pendiente del plan | N7 |
| Q098 | 154 | En el móvil: la cabecera está muy junta y sin espacio; al pulsar un disco sale un color azul raro; y al ir al  | 🟢 navegador | X51, X52, X53 |
| Q097 | 147 (+148) | Hacer ya lo que dije que se podía hacer en paralelo sin chocar con la carga: N4.5 (filas de discografía con po | 🟢 navegador | X31, X32, X34, X35 |
| Q099 | 156 | Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusi | ⏳ pendiente del plan | N4, N7 |
| Q100 | 159 | Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) | ⏳ pendiente del plan | N7 |
| Q101 | 160 | Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se | ⏳ pendiente del plan | N7 |
| Q102 | 161 | Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de l | ⏳ pendiente del plan | R31, N7 |
| Q103 | 164 | No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todo | ⏳ pendiente del plan | R31, N7 |
| Q104 | 168 | Dos fallos de scroll: en el detalle de un disco, al pasar a otro el nuevo no empieza arriba sino en el scroll  | 🟢 navegador | X53 |
| Q105 | 172 | Queja: pruebas en local que tardan más de una hora sin acabar; pregunta qué pruebas son, por qué no se hacen e | 🟡 solo datos | P10 |
| Q106 | 175 | Queja: no se hace lo que se dice; hay decenas de tareas solo de la web que no necesitan la carga y no se están | 🟡 solo datos | P10 |
| Q107 | 182 | Análisis completo y a bajo nivel de cada pantalla de nuestra web frente a las webs de referencia (funciones, e | 🟡 solo datos | P10 |
| Q108 | 188 | Seguir en esta sesión con Sonnet y acabar las tareas de la carga y demás; las N9 (análisis UX) para la semana  | 🟡 solo datos | P10 |
| Q109 | 191 | N4.1: solo álbum y álbum en directo (sin EP, single ni recopilatorio); pide que se le aclare qué es N4.11 | 🟡 solo datos | P10 |
| Q110 | 197 | La ficha de un artista es muy pobre: añadir de forma rápida y sin tocar scrapers lo que se pueda con los datos | 🟢 navegador | D1 |
| Q111 | 198 | Hacer el orden de discos del artista y destacados arriba; y decir qué botones de la web son de acción del usua | 🟢 navegador | D1, C6 |
| Q112 | 199 | Apuntar la exportación e importación de Mi música; y esperar ya solo a las tareas de la carga completa para ce | 🟢 navegador | C6 |
| Q113 | 203 | Hacer sin parar y en orden N3.3, N3.4, N4.22, N4.7, N3.5, N4.26; confirmar que yearendlists se recorre por año | 🟡 solo datos | P9 |
| Q114 | 204 | Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lup | 🟡 solo datos | P9 |
| Q115 | 205 | Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia | 🟡 solo datos | P9 |
| Q116 | 206 | La aplicación pierde discos (no los encuentra o los categoriza mal) y cada fase no está llevada a su límite; p | 🟡 solo datos | P9 |
| Q117 | 207 | Gestionar el proyecto de forma profesional y autónoma: saber el orden y la lista de tareas encadenadas, tener  | 🟡 solo datos | P9 |
| Q118 | 210 | Revisar una a una las 13 fases con sus mejoras y, por cada fase y etapa, usar todas las opciones (modelos de I | 🟡 solo datos | P9 |
| Q119 | 212 | Si el token de Discogs ya es secreto; catálogo de mejoras posibles por fase (servicios, modelos de IA entrenad | 🟡 solo datos | P9 |
| Q120 | 211 | Prueba de Tidal con datos reales: el disco salía como inexistente | 🟡 solo datos | P9 |

## Mensajes que no piden nada (105)

215, 214, 213, 209, 208, 5, 7, 12, 162, 163, 165, 166, 167, 169, 170, 171, 173, 174, 176, 177, 178, 179, 180, 181, 183, 184, 185, 186, 187, 189, 190, 192, 193, 194, 195, 196, 197, 198, 200, 201, 202, 18, 19, 20, 21, 28, 35, 37, 38, 39, 40, 41, 50, 60, 61, 64, 65, 66, 68, 69, 70, 71, 72, 75, 78, 79, 84, 87, 89, 94, 96, 98, 99, 100, 101, 104, 106, 108, 110, 111, 112, 113, 114, 115, 116, 118, 119, 120, 121, 125, 126, 127, 128, 129, 130, 137, 140, 149, 150, 151, 152, 153, 155, 157, 158
