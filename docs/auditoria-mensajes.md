# Auditoría de mensajes

Escrita sola por `python -m scraper.auditoria`. Cruza cada petición de `data/peticiones.yaml` con sus requisitos y con la evidencia real de la última validación (comprobaciones de datos y prueba en navegador). **Verde = alguna prueba en navegador la comprueba; amarillo = solo se comprueba con datos (no se mira la web); naranja = falta la prueba; rojo = falla.**

**169 de 297 cumplidas**: la misma cifra que `docs/validacion.md` (N9.103-7.10); aquí se ve con qué se comprueba cada una.

| Evidencia | Peticiones |
|---|---:|
| 🟢 navegador | 32 |
| 🟡 solo datos | 137 |
| ⚪ sin comprobar: solo cita un requisito general | 26 |
| 🟠 sin prueba | 4 |
| ⏳ pendiente de una tarea | 62 |
| 🔴 falla | 35 |
| ⛔ rechazada por una regla tuya | 1 |

## Peticiones por revisar (naranja y rojo)

- **Q001** (mensaje 1): Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés
  - R1 · familias_presentes: fallo
- **Q002** (mensaje 1): Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo
  - R3 · descubrimiento_referencias: fallo
- **Q006** (mensaje 1): Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha
  - R14 · fuentes_estado: fallo
- **Q009** (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan
  - R26 · cobertura_campos: fallo
  - R26 · resenas_cobertura: fallo
  - R26 · resenas_por_mes: sin_datos
- **Q015** (mensaje 1): Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con AOTY
  - M1 · sin ninguna comprobación
- **Q016** (mensaje 1): Plan corto antes de programar y un commit por fase
  - R34 · sin ninguna comprobación
- **Q021** (mensaje 4): Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY (también el mensaje 6)
  - R14 · fuentes_estado: fallo
- **Q024** (mensaje 9): Usar de verdad los repositorios que he pasado
  - R23 · radares_activos: fallo
- **Q027** (mensaje 13): Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14)
  - R9 · familias_presentes: fallo
  - R46 · sin ninguna comprobación
- **Q032** (mensaje 22): Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23)
  - R23 · radares_activos: fallo
- **Q034** (mensaje 25): Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48)
  - R37 · ejecucion_sin_parar: sin_datos
- **Q038** (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33)
  - R14 · fuentes_estado: fallo
- **Q041** (mensaje 42): Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker?
  - R37 · ejecucion_sin_parar: sin_datos
- **Q042** (mensaje 43): Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad, IA, UX y estado del arte, todo automático sin gastar
  - R37 · ejecucion_sin_parar: sin_datos
- **Q045** (mensaje 49): Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar lo posible
  - R37 · ejecucion_sin_parar: sin_datos
- **Q048** (mensaje 55): Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros
  - J1 · cobertura_portadas: fallo
- **Q051** (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden
  - R3 · descubrimiento_referencias: fallo
  - R43 · famosos_presentes: fallo
  - R44 · perdidos_reportados: fallo
- **Q052** (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas)
  - R13 · coherencia_fuentes: sin_datos
  - R13 · acuerdo_wikipedia: sin_datos
  - R3 · descubrimiento_referencias: fallo
- **Q053** (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada
  - R37 · ejecucion_sin_parar: sin_datos
- **Q058** (mensaje 76): Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20)
  - R13 · coherencia_fuentes: sin_datos
  - R13 · acuerdo_wikipedia: sin_datos
- **Q061** (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82)
  - R44 · perdidos_reportados: fallo
  - R3 · descubrimiento_referencias: fallo
  - R14 · fuentes_estado: fallo
- **Q062** (mensaje 0): ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas)
  - R45 · resenas_discos_conocidos: sin_datos
  - R45 · resenas_enlazan_a_su_disco: sin_datos
- **Q066** (mensaje 85): Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos
  - R42 · fama_cobertura: fallo
  - R43 · famosos_presentes: fallo
- **Q068** (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados
  - R47 · sin ninguna comprobación
- **Q070** (mensaje 85): Cómo se decidieron los géneros y subgéneros
  - R46 · sin ninguna comprobación
- **Q072** (mensaje 86): ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o parecidos, pero la taxonomía puede ser completamente diferente (y el estado de todo)
  - R48 · taxonomia_util: fallo
- **Q073** (mensaje 88): Adelante con la propuesta de géneros tal cual (y de dónde la he sacado)
  - R48 · taxonomia_util: fallo
  - R46 · sin ninguna comprobación
- **Q086** (mensaje 124): Cómo solucionar que AOTY, RYM y AllMusic bloqueen con Cloudflare (hoy solo se conocen por documentación). Respuesta: no se salta el bloqueo (regla del usuario); opciones legales: fuentes abiertas equivalentes, sus avisos por correo o RSS si existen, o exportaciones hechas por el usuario desde su navegador
  - R3 · descubrimiento_referencias: fallo
- **Q087** (mensaje 131): Capturas hechas por el usuario de AllMusic (nuevos lanzamientos por semana, ficha de disco, crítica, lista de temas, ficha de artista y discografía) como referencia de cómo funciona; se guardan como referencia y se compara con nuestra web
  - R3 · descubrimiento_referencias: fallo
- **Q088** (mensaje 132): Capturas hechas por el usuario de Album of the Year (portada, ficha de disco con notas de crítica y de usuarios, ficha de artista) como referencia (lote 1); se guardan y se compara con nuestra web
  - R3 · descubrimiento_referencias: fallo
- **Q089** (mensaje 133): Último lote de capturas de AOTY (discografía del artista con filtros y orden, lista de temas con nota, y la página de listas de fin de año por medio y por año) como referencia de dónde están las listas anuales completas
  - R3 · descubrimiento_referencias: fallo
- **Q090** (mensaje 134): Lote 1 de capturas de RYM (portada, reseñas, ficha de disco y de artista con discografía) como referencia, ya que RYM bloquea a navegadores automáticos
  - R3 · descubrimiento_referencias: fallo
- **Q091** (mensaje 135): Lote 2 de capturas de RYM (resto de la discografía por tipo y la página de géneros con sus subgéneros) como referencia
  - R3 · descubrimiento_referencias: fallo
- **Q092** (mensaje 136): Último lote de capturas de RYM (fin de géneros, listas de éxitos del año con notas y enlaces de escucha, y listas destacadas/populares) como referencia
  - R3 · descubrimiento_referencias: fallo
- **Q093** (mensaje 139): Analizar al 100 % y a bajo nivel las 3 webs de referencia (AllMusic, AOTY, RYM) para saber qué cambiar y en qué orden, sin cambiar nada todavía; y por qué no se ha hecho la revisión de todos los mensajes (tabla de mensajes contra el comportamiento real de la web, con pruebas)
  - R3 · descubrimiento_referencias: fallo
- **Q095** (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto)
  - N1 · prueba:tests/test_separacion_codigo_datos.py: la ejecutan las Pruebas en cada subida
  - N2 · prueba:tests/test_auditoria.py::test_cumplida_solo_si_se_hizo_lo_pedido: la ejecutan las Pruebas en cada subida
  - N3 · portadas_de_casa: aviso
- **Q264** (mensaje 556): Acabar lo que está a medias a corto plazo y hacer un tag del estado de la web
  - R37 · ejecucion_sin_parar: sin_datos
- **Q265** (mensaje 558): Da la web por buena («muy bien ahora»): lo que venga serán mejoras futuras. Cerrar en paralelo todo lo que se pueda
  - R37 · ejecucion_sin_parar: sin_datos
- **Q284** (mensaje 597): Un disco que sale en una lista de lo mejor del año y no tenemos se añade solo al catálogo
  - R58 · discos_de_las_listas: fallo

## Todas las peticiones

| Petición | Msj | Qué pediste | Evidencia | Requisitos |
|---|---:|---|---|---|
| Q001 | 1 | Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés | 🔴 falla | R1, R2 |
| Q002 | 1 | Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo | 🔴 falla | R3 |
| Q003 | 1 | Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera | 🟡 solo datos | R8, M3 |
| Q004 | 1 | Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv | 🟡 solo datos | R10 |
| Q005 | 1 | Nunca crear subgéneros automáticamente: proponerlos en el informe | 🟡 solo datos | R8 |
| Q006 | 1 | Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha | 🔴 falla | R14, R18 |
| Q007 | 1 | Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar | 🟡 solo datos | R17, R18, R19 |
| Q008 | 1 | Buscar 5 fuentes más por familia y proponerlas | 🟡 solo datos | R15 |
| Q009 | 1 | Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, res | 🔴 falla | R26, R4 |
| Q010 | 1 | Portada: cuadrícula de portadas por semana, la más reciente arriba | 🟢 navegador | R27 |
| Q011 | 1 | Ficha: portada, artista, título, fecha, sello, subgéneros, reseñado en (con notas) y enlaces | 🟢 navegador | R28 |
| Q012 | 1 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello y búsqueda | 🟢 navegador | R29 |
| Q013 | 1 | Pensada primero para móvil | 🟢 navegador | R30, X13 |
| Q014 | 1 | Estática en GitHub Pages y datos actualizados cada semana con una Action | 🟡 solo datos | R31, R35 |
| Q015 | 1 | Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con A | 🟠 sin prueba | M1 |
| Q016 | 1 | Plan corto antes de programar y un commit por fase | 🟠 sin prueba | R34 |
| Q017 | 1 | No inventar datos ni fuentes; si algo no funciona, decirlo y seguir | 🟡 solo datos | R20 |
| Q018 | 2 | Preguntas y explicaciones sin tecnicismos | 🟡 solo datos | M5 |
| Q019 | 3 (+44,45,46,51) | LLM solo con el plan Pro, sin clave ni gasto (repetido en los mensajes 44, 45, 46 y 51) | 🟡 solo datos | R12 |
| Q020 | 4 | Extensible sin código escrito a mano: todo configurable | 🟡 solo datos | R21 |
| Q021 | 4 (+6) | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY (también e | 🔴 falla | R14 |
| Q022 | 8 | Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases | 🟡 solo datos | M7 |
| Q023 | 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia | 🟡 solo datos | M8 |
| Q024 | 9 | Usar de verdad los repositorios que he pasado | 🔴 falla | R23 |
| Q025 | 10 | Pruebas de concepto saltándose Cloudflare con otras apps | ⛔ | P6 |
| Q026 | 11 | Usar la lista de Wikipedia «List of 2026 albums» | 🟡 solo datos | R22 |
| Q027 | 13 (+14) | Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) | 🔴 falla | R9, R46 |
| Q028 | 13 | Sacar los discos de todo 2026 | 🟡 solo datos | R6 |
| Q029 | 13 | Vistas reducidas con los mejores discos de cada año | 🟢 navegador | R7, F1, F4 |
| Q030 | 15 | UX moderna, usable y flexible tras un estudio del estado del arte a fondo de todas las webs parecidas | 🟡 solo datos | R32, R33, X1, X2, X3, X4 |
| Q031 | 16 (+17,26,30,57) | Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) | 🟡 solo datos | R33, P6 |
| Q032 | 22 (+23) | Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23) | 🔴 falla | R23, R33 |
| Q033 | 24 | ¿Tidal tiene API gratis? | 🟡 solo datos | M10, R25 |
| Q034 | 25 (+47,48) | Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) | 🔴 falla | P9, R37 |
| Q035 | 27 | Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro | 🟡 solo datos | R40 |
| Q036 | 29 | Ser automático y autónomo | 🟡 solo datos | R36 |
| Q037 | 31 | Lo mejor del año: cómo se hace y qué géneros incluye | 🟡 solo datos | R7, F1, F2, F5 |
| Q038 | 32 (+33) | No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) | 🔴 falla | R14, R36, P4 |
| Q039 | 34 | Listas de fin de año de yearendlists.com (AllMusic y todas las de discos) | 🟡 solo datos | R24, F4 |
| Q040 | 36 | ¿Aportan Musicboard, MusicTaste y The Shfl? | 🟡 solo datos | R24 |
| Q041 | 42 | Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? | 🔴 falla | R37, R31, R33 |
| Q042 | 43 | Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad,  | 🔴 falla | R37, R38, R39, R12, R32, R33, R36 |
| Q043 | 47 | Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? | 🟡 solo datos | P9, P4, R33 |
| Q044 | 48 | Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado | ⚪ sin comprobar: solo cita un requisito general | P9 |
| Q045 | 49 | Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar | 🔴 falla | P9, R37 |
| Q046 | 52 (+53) | Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) | 🟡 solo datos | R36, P4 |
| Q047 | 54 | Aprobar las peticiones de cambio de forma automática | 🟡 solo datos | K1 |
| Q048 | 55 | Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros | 🔴 falla | B1, J1, B4, C4, C5, D1, I3 |
| Q049 | 56 | Revisar a fondo New Music Tracker | 🟡 solo datos | R33 |
| Q050 | 57 | Poder cargar el año 2025 en el futuro | 🟡 solo datos | P1 |
| Q051 | 57 | Saber cómo entran los discos nuevos cada semana y que no se pierden | 🔴 falla | R35, R3, R43, R44 |
| Q052 | 57 (+58) | Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) | 🔴 falla | P4, R13, R3 |
| Q053 | 59 | Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada | 🔴 falla | P4, R37, K1 |
| Q054 | 62 (+63) | Web en inglés y español con selector (y el 63: cambiar el título) | 🟢 navegador | L1, L2, L3, L4, L5, L6 |
| Q055 | 67 | Lo valoras tú contra los requisitos, no yo | 🟡 solo datos | K1 |
| Q056 | 73 | Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos e | 🟢 navegador | U1, U2, U3, U4, U5, U6, U7, U8, U9, U10 |
| Q057 | 74 | Todos los años y meses en los filtros y filtros rápidos de fechas | 🟢 navegador | E11, E12 |
| Q058 | 76 | Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) | 🔴 falla | R13 |
| Q059 | 76 | Enlace a Tidal (¿fijo o búsqueda?) | 🟢 navegador | C8 |
| Q060 | 77 | Enlace de cada canción | 🟢 navegador | C21 |
| Q061 | 80 (+81,82) | ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensi | 🔴 falla | R44, R3, R14 |
| Q062 | 0 | ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) | 🔴 falla | R45 |
| Q063 | 83 | Navegación y usabilidad con un estudio de la UX más moderna | 🟢 navegador | X1, X2, X3, X4, X5, X6, X7, X8, X9 |
| Q064 | 85 | En el móvil (Pixel 9): cómo se vuelve al inicio y cómo se limpian los filtros; menos confuso | 🟢 navegador | X10, X11, X13, X14 |
| Q065 | 85 | Qué significan Destacados (Featured) y los distintos iconos | 🟢 navegador | X12 |
| Q066 | 85 | Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos | 🔴 falla | R42, R43 |
| Q067 | 85 | Que los discos de cada semana entren solos | 🟡 solo datos | R35 |
| Q068 | 85 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados | 🟠 sin prueba | P7, P1, R47 |
| Q069 | 85 | ¿Se han tenido en cuenta las listas de años que pasé? | 🟡 solo datos | R24, F4 |
| Q070 | 85 | Cómo se decidieron los géneros y subgéneros | 🟠 sin prueba | R46 |
| Q071 | 85 | Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat | 🟡 solo datos | P9, R36 |
| Q072 | 86 | ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o pareci | 🔴 falla | R48 |
| Q073 | 88 | Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) | 🔴 falla | R48, R46 |
| Q074 | 90 | Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens | ⚪ sin comprobar: solo cita un requisito general | P9, P10 |
| Q075 | 91 | Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan | 🟡 solo datos | P11 |
| Q076 | 92 | Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada | 🟡 solo datos | P10, P11 |
| Q077 | 93 | Qué hay en la web y qué discos entran este sábado: la recogida programada tiene que funcionar sí o sí | 🟡 solo datos | R35 |
| Q078 | 95 | No perder trabajo por cortes (¿qué persistencia y cada cuánto?) y no tener que abrir él sesiones nuevas | 🟡 solo datos | P10, R35 |
| Q079 | 97 | ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan;  | 🟡 solo datos | P10, P11 |
| Q080 | 102 (+103,105) | Que decida yo la arquitectura y el orden: sin ruido, sin gastar tokens, automático y asíncrono (fusión automát | 🟡 solo datos | P10, R35 |
| Q081 | 107 | Seguir todo de forma automática sin consultarle, salvo lo que se salga de lo planeado | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q082 | 109 | Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, por | 🟢 navegador | X15, X16, X17, X18, U10 |
| Q083 | 117 | Hacer de forma continuada todas las tareas posibles hasta acabar el plan, validado al 100 % y automático (sin  | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q084 | 122 | Análisis honesto y completo (qué queda del plan; usabilidad y funcional; cada pantalla revisada; carga lenta;  | 🟢 navegador | X23, X24, X25, X26, X27, X28 |
| Q085 | 123 | La foto del detalle de un disco tarda ~2 s con 5G/wifi y los listados tardan; comprobar que «Limpiar filtros»  | 🟢 navegador | X29, X30, X26, X23, X24, X25, X27, X28 |
| Q086 | 124 | Cómo solucionar que AOTY, RYM y AllMusic bloqueen con Cloudflare (hoy solo se conocen por documentación). Resp | 🔴 falla | R3 |
| Q087 | 131 | Capturas hechas por el usuario de AllMusic (nuevos lanzamientos por semana, ficha de disco, crítica, lista de  | 🔴 falla | R3 |
| Q088 | 132 | Capturas hechas por el usuario de Album of the Year (portada, ficha de disco con notas de crítica y de usuario | 🔴 falla | R3 |
| Q089 | 133 | Último lote de capturas de AOTY (discografía del artista con filtros y orden, lista de temas con nota, y la pá | 🔴 falla | X28, R3 |
| Q090 | 134 | Lote 1 de capturas de RYM (portada, reseñas, ficha de disco y de artista con discografía) como referencia, ya  | 🔴 falla | R3 |
| Q091 | 135 | Lote 2 de capturas de RYM (resto de la discografía por tipo y la página de géneros con sus subgéneros) como re | 🔴 falla | R3 |
| Q092 | 136 | Último lote de capturas de RYM (fin de géneros, listas de éxitos del año con notas y enlaces de escucha, y lis | 🔴 falla | R3 |
| Q093 | 139 (+138) | Analizar al 100 % y a bajo nivel las 3 webs de referencia (AllMusic, AOTY, RYM) para saber qué cambiar y en qu | 🔴 falla | R3 |
| Q094 | 141 (+142) | Separar el desarrollo de la interfaz de la web de la carga de discos (hoy chocan y no se puede publicar mientr | 🟡 solo datos | R31 |
| Q095 | 143 | ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del pl | 🔴 falla | N1, N2, N3, N4, N5, N6 |
| Q096 | 144 (+145,146) | Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel  | ⚪ sin comprobar: solo cita un requisito general | N7 |
| Q098 | 154 | En el móvil: la cabecera está muy junta y sin espacio; al pulsar un disco sale un color azul raro; y al ir al  | 🟢 navegador | X51, X52, X53 |
| Q097 | 147 (+148) | Hacer ya lo que dije que se podía hacer en paralelo sin chocar con la carga: N4.5 (filas de discografía con po | 🟢 navegador | X31, X32, X34, X35 |
| Q099 | 156 | Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusi | 🟢 navegador | N4, N7 |
| Q100 | 159 | Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) | ⚪ sin comprobar: solo cita un requisito general | N7 |
| Q101 | 160 | Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se | ⚪ sin comprobar: solo cita un requisito general | N7 |
| Q102 | 161 | Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de l | 🟡 solo datos | R31, N7 |
| Q103 | 164 | No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todo | 🟡 solo datos | R31, N7 |
| Q104 | 168 | Dos fallos de scroll: en el detalle de un disco, al pasar a otro el nuevo no empieza arriba sino en el scroll  | 🟢 navegador | X53 |
| Q105 | 172 | Queja: pruebas en local que tardan más de una hora sin acabar; pregunta qué pruebas son, por qué no se hacen e | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q106 | 175 | Queja: no se hace lo que se dice; hay decenas de tareas solo de la web que no necesitan la carga y no se están | 🟡 solo datos | P10 |
| Q107 | 182 | Análisis completo y a bajo nivel de cada pantalla de nuestra web frente a las webs de referencia (funciones, e | 🟡 solo datos | P10 |
| Q108 | 188 | Seguir en esta sesión con Sonnet y acabar las tareas de la carga y demás; las N9 (análisis UX) para la semana  | 🟡 solo datos | P10 |
| Q109 | 191 | N4.1: solo álbum y álbum en directo (sin EP, single ni recopilatorio); pide que se le aclare qué es N4.11 | 🟡 solo datos | P10 |
| Q110 | 197 | La ficha de un artista es muy pobre: añadir de forma rápida y sin tocar scrapers lo que se pueda con los datos | 🟢 navegador | D1 |
| Q111 | 198 | Hacer el orden de discos del artista y destacados arriba; y decir qué botones de la web son de acción del usua | 🟢 navegador | D1, C6 |
| Q112 | 199 | Apuntar la exportación e importación de Mi música; y esperar ya solo a las tareas de la carga completa para ce | 🟢 navegador | C6 |
| Q113 | 203 | Hacer sin parar y en orden N3.3, N3.4, N4.22, N4.7, N3.5, N4.26; confirmar que yearendlists se recorre por año | 🟡 solo datos | P9 |
| Q114 | 204 | Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lup | ⏳ pendiente de una tarea | P9 |
| Q115 | 205 | Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia | ⏳ pendiente de una tarea | P9 |
| Q116 | 206 | La aplicación pierde discos (no los encuentra o los categoriza mal) y cada fase no está llevada a su límite; p | 🟡 solo datos | P9 |
| Q117 | 207 | Gestionar el proyecto de forma profesional y autónoma: saber el orden y la lista de tareas encadenadas, tener  | 🟡 solo datos | P9 |
| Q118 | 210 | Revisar una a una las 13 fases con sus mejoras y, por cada fase y etapa, usar todas las opciones (modelos de I | 🟡 solo datos | P9 |
| Q119 | 212 | Si el token de Discogs ya es secreto; catálogo de mejoras posibles por fase (servicios, modelos de IA entrenad | 🟡 solo datos | P9 |
| Q120 | 211 | Prueba de Tidal con datos reales: el disco salía como inexistente | 🟡 solo datos | P9 |
| Q121 | 218 | Analizar todos los registros de las capturas de datos de las cargas largas: había muchos errores en el último  | 🟡 solo datos | P9 |
| Q122 | 221 | Resultado de la prueba de Tidal en el móvil: funcionan todos menos 4 y 5 (búsquedas web de tidal.com); usar lo | 🟡 solo datos | P9 |
| Q123 | 232 | Empezar por las N9: análisis a bajo nivel y detallado, estudio del arte online y de las capturas frente a nues | 🟡 solo datos | P10 |
| Q124 | 233 | Pregunta si se ha hecho lo pedido: webs online, todos sus pantallazos, cada parte de la web, qué se cambia y s | 🟡 solo datos | P10 |
| Q125 | 234 | Rehacer la revisión de verdad (capturas del usuario, webs online, cada parte de la web, guías leídas enteras)  | 🟡 solo datos | P10 |
| Q126 | 235 | Pregunta si las webs online del estado del arte (Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard,  | 🟡 solo datos | P10 |
| Q127 | 236 | Pregunta si estoy haciendo algo y si sé qué hacer (tras decir que seguía con las webs online sin avanzar) | 🟡 solo datos | P10 |
| Q128 | 241 | Implementar paso a paso y terminar la ficha de disco al 100 % primero; revisar si los descartes tienen sentido | 🟡 solo datos | P10 |
| Q129 | 242 | DISCOGS_TOKEN ya existe (reabrir la nota de usuarios de Discogs); ¿está completa la ficha del disco?; ¿qué sig | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q130 | 243 | Lanzar la carga completa en la rama (lanzada con la Action semanal, modo completa); seguir con el detalle del  | 🟡 solo datos | P10 |
| Q131 | 245 | Hacer las ideas del artista que yo había descartado (foto y biografía, seguidores, «ocultar singles», buscador | 🟡 solo datos | P10 |
| Q132 | 246 | Añadir toda la información (que lo dicho esté de verdad en la web, no solo el código) y no quiere singles (se  | 🟡 solo datos | P10 |
| Q133 | 247 | La ficha del álbum publicada se ve horrible (estilos, fuentes, todo pequeño); no he aplicado el estado del art | 🟡 solo datos | P10 |
| Q134 | 250 | Revisar la página del artista abriéndola de verdad (capturas, letra, espacios) y corregir; y una forma de que  | 🟡 solo datos | P10 |
| Q135 | 251 | Revisar completamente lo del álbum y del artista para ver si queda algo pendiente o algún hueco frente a los 3 | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q136 | 252 | Al recargar la página estando en una ficha o en un artista se ve el listado inicial; la carga y la navegación  | 🟡 solo datos | P10 |
| Q137 | 254 | Analizar todo a fondo antes de implementar nada más: todas las pantallas con capturas reales y medidas, frente | 🟡 solo datos | P10 |
| Q138 | 256 | Hacer el análisis a tres niveles (funcional, visual, datos/opciones) de todas las pantallas del estado del art | 🟡 solo datos | P10 |
| Q139 | 257 | Los «tres niveles» los inventé yo, no son lo que pidió: comparar solo lo que aplique entre webs online, captur | 🟡 solo datos | P10 |
| Q140 | 259 | Acabar el análisis completo del listado (con todos los ángulos que apliquen: rendimiento, navegación, estados, | 🟡 solo datos | P10 |
| Q141 | 260 | Implementar TODAS las tareas del listado y subirlas de golpe en una sola subida, no de una en una | 🟡 solo datos | P10 |
| Q142 | 262 | Ficha del álbum: rehacer el análisis en todos los ángulos frente a los 3 estados del arte y nuestra web, revis | 🟡 solo datos | P10 |
| Q143 | 263 | Pruebas lentas: medir cuánto tardan los workflows de pruebas, qué pruebas gastan más y por qué, y acelerarlas  | 🟡 solo datos | P10 |
| Q144 | 265 | Rendimiento de carga y navegación muy malo (recarga con parpadeo, listados y fichas lentos, la web parece de l | 🟡 solo datos | P10 |
| Q145 | 266 | Hacer en paralelo las tres cosas del mensaje 265 (rendimiento, ficha del álbum y listado); decir si hay detall | 🟡 solo datos | P10 |
| Q146 | 270 | No lanzar workflows por apuntar una tarea o un mensaje; agrupar el trabajo en un solo commit; que nada se olvi | 🟡 solo datos | P10 |
| Q147 | 274 | Hacer N9.80 bien y sin chapuzas; arreglar todo solo, sin pedirle modelo de móvil, navegador ni pantalla lenta  | 🟡 solo datos | P10 |
| Q148 | 278 | Revisar a fondo todos los procesos de datos (workflow, fases, servicios externos, fechas y rangos, tiempos) y  | 🟡 solo datos | P10 |
| Q149 | 281 | Además de lo escrito, hacer yo el análisis de lo que hoy se espera de una arquitectura de datos de este tipo y | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q150 | 287 | Ordenar el trabajo en 3 puntos (1 pendientes de listado, ficha de álbum, rendimiento, navegación y usabilidad; | 🟡 solo datos | P10 |
| Q151 | 292 | Tener un solo documento o como mucho 5–10 (había 41) y no uno por petición; fundirlos en 8 (7 a mano + los gen | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q152 | 293 | Hacer en paralelo: (1) lo pendiente solo de web del punto 1; (2) análisis completo del detalle de artista y su | 🟡 solo datos | P10 |
| Q153 | 296 | Decisiones de N9.90: sí al contacto en el User-Agent (enlace del repositorio) y sí a la API de Wikipedia; TheA | 🟡 solo datos | P10 |
| Q154 | 297 | El usuario no aprueba nada técnico: lo decide Claude a partir del análisis completo de datos (todos los nivele | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q155 | 298 | Saber qué hay publicado en main de la web y si rendimiento, velocidad, usabilidad y navegación están publicado | 🟡 solo datos | P10 |
| Q156 | 300 | La página de artista falta datos (ejemplo: Pretenders) y verlo le causa mucho estrés: arreglarlo y no hacérsel | 🟡 solo datos | P10 |
| Q157 | 302 | No lanzar cargas de datos sin pedirlo (se canceló la #49001606569); decir qué fases de datos se van a cambiar  | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q158 | 304 | Cerrar la web sin depender de los datos; el análisis de datos es pobre y debe dar decenas de tareas y miles de | 🟡 solo datos | P10 |
| Q159 | 305 | Organizar el análisis y las tareas por capas: globales (técnica, infraestructura, pipelines, configuración) y  | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q160 | 306 | Las tareas pueden ir juntas o separadas dentro de una fase de implementación (no todo blanco o negro); no crea | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q161 | 316 | La web va peor (carga lenta, imágenes tardías, parpadeo, navegación mala); listado de álbum y artista pobres f | 🟡 solo datos | P10 |
| Q162 | 320 | Parar el workflow, acabar todas las tareas de datos y lanzar el workflow nuevo completo o una prueba rápida (s | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q163 | 324 | Persistencia en ficheros de texto guardados en git en 2026 es absurda; los cambios explicados son cosméticos,  | ⏳ pendiente de una tarea | P10 |
| Q164 | 325 | Replantear toda la arquitectura y cada fase y pipeline a fondo (no cambios pequeños ni cosméticos): auditar to | 🟡 solo datos | P10 |
| Q165 | 333 | Revisar en profundidad toda la arquitectura general, cada fase y etapa de las pipelines, en todos los aspectos | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q166 | 335 | La web nueva: ¿está terminada y en main? Siguen tardando las imágenes en listados, ficha (álbumes similares),  | ⏳ pendiente de una tarea | P10 |
| Q167 | 339 | Revisar desde 0 y a fondo todo con el estado del arte actual: cómo catalogar géneros y subgéneros de un álbum  | 🟡 solo datos | P10 |
| Q168 | 340 | Dejar «R&B» dentro de soul-blues y vaporwave dentro de synthwave; esperar al resultado de las tareas de anális | 🟡 solo datos | P10 |
| Q169 | 360 | Diseño no monolítico: dividir la web (site/app.js 2.521 líneas, scraper/web.py 1.155) en módulos para poder de | 🟡 solo datos | P10 |
| Q170 | 362 | En móvil la web sigue mal: el listado tarda con scroll rápido y las portadas tardan en cargar; los álbumes sim | ⏳ pendiente de una tarea | P10 |
| Q171 | 368 | Saber cómo seguir en bloques con las ~600 tareas: agruparlas, ordenarlas y hacerlas en paralelo de la mejor ma | 🟡 solo datos | P10 |
| Q172 | 374 | Que la web cargue rápido y navegue fluida: imágenes lentas en cualquier página, recarga mala; saber si lo hech | ⏳ pendiente de una tarea | P10 |
| Q173 | 407 | Las portadas y el resto de imágenes se siguen cargando muy lento | 🟡 solo datos | P10 |
| Q174 | 412 | Estudio del estado del arte de UX moderna y usable, completo y por pantalla (funcional, estilos, usabilidad, n | 🟡 solo datos | P10 |
| Q175 | 418 | Parar la carga y relanzarla con el arreglo; saber por qué hay fallos tan grandes en producción desde hace 3 se | 🟡 solo datos | P10 |
| Q176 | 419 | Pruebas de integración y validación de todo, como un producto profesional | 🟡 solo datos | P10 |
| Q177 | 420 | No depender de una carga larga cada vez que hay algo nuevo: poder trabajar de otra forma | 🟡 solo datos | P10 |
| Q178 | 422 | Seguir con las tareas de web a medias mientras corre la carga; saber si la carga global trae lo de la semanal  | 🟡 solo datos | P10 |
| Q179 | 423 | Que copiar a la web las portadas de fuera y crear las miniaturas sea automático, sin tener que pedírselo | 🟡 solo datos | P10 |
| Q180 | 424 | Seguir con las tareas de web; saber por qué aparecen fallos tan graves, si se ha revisado todo el código desde | 🟡 solo datos | P10 |
| Q181 | 425 | Analizar de verdad por qué todo es estático y cambiar la arquitectura si hace falta (pedido muchas veces) | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q182 | 426 | Mirar el estado del arte de cómo están construidas las webs de este tipo antes de elegir la implementación | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q183 | 427 (+428) | Saber qué se ha revisado y diseñado de verdad, y cómo lo hace la industria y las webs similares: que no sea un | 🟡 solo datos | P10 |
| Q184 | 429 | Que se contesten sus preguntas y se haga lo que dice, antes de ponerse a construir por cuenta propia | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q185 | 430 | Confirmar al 100 % que el servidor no cobra y saber qué otras alternativas hay | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q186 | 431 | Saber si todos los workflows se pasan al servidor nuevo o qué cambia exactamente | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q187 | 432 | Que el servidor no sea solo para buscar: también filtrar por género, navegar, abrir un disco o un artista | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q188 | 433 | Revisar los registros de las cargas y los ficheros que desbordan GitHub; no tener que crear una cuenta sin sab | 🟡 solo datos | P10 |
| Q189 | 434 | Que las tareas tengan orden, fases y bloques claros en vez de cientos sueltas | 🟡 solo datos | P10 |
| Q190 | 436 | Que aguante años de artistas, álbumes e información y entidades nuevas, en velocidad, búsqueda y cargas | ⏳ pendiente de una tarea | P10 |
| Q191 | 437 | Con 20 años de discos: filtrar 2014 por género y ordenarlo, un listado de sellos y una búsqueda como la de Spo | ⏳ pendiente de una tarea | P10 |
| Q192 | 438 | Revisar todos los documentos para saber de verdad las tareas, su estado, su validación y su orden | 🟡 solo datos | P10 |
| Q193 | 439 | La portada parpadea y no carga al bajar; todas las imágenes van lentas; navegación mala y lenta | 🟡 solo datos | P10 |
| Q194 | 439 | Qué documentos se usan de verdad y por qué hay tantos | 🟡 solo datos | P10 |
| Q195 | 440 | Permiso para repetir la publicación del arreglo del parpadeo | 🟡 solo datos | P10 |
| Q196 | 442 | Revisar al completo los registros de los workflows de datos | 🟡 solo datos | P10 |
| Q197 | 444 | Las fotos salen lentas al bajar rápido y al abrir fichas; al recargar sigue el parpadeo | 🟡 solo datos | P10 |
| Q198 | 444 | Revisar en detalle cada fichero del código subido y saber por qué se llenan los recursos de GitHub | 🟡 solo datos | P10 |
| Q199 | 445 | Cuántos ficheros hay, si están revisados uno a uno por bloques funcionales y unidos a tareas; las imágenes se  | 🟡 solo datos | P10 |
| Q200 | 446 | Revisar también todos los documentos (si sobran, su estructura y si se usan) y decir de cada fichero si está h | 🟡 solo datos | P10 |
| Q201 | 448 | Ver en el chat la lista de tareas y que el trabajo avance de verdad entre mensajes | 🟡 solo datos | P10 |
| Q202 | 450 | Hacer lo mejor con los documentos: mover o borrar los que no valgan y dejar solo los que sirvan al implementar | 🟡 solo datos | P10 |
| Q203 | 451 | Que las imágenes vayan bien en todas las pantallas, no solo en el listado | 🟡 solo datos | P10 |
| Q204 | 452 | El listado y el resto de pantallas tardan en cargar: auditoría de todas | 🟡 solo datos | P10 |
| Q205 | 453 | No arreglar a medias ni improvisar: auditoría completa con causas, opciones y mejoras antes de tocar | 🟡 solo datos | P10 |
| Q206 | 456 | Lanzar ayudantes en paralelo, acabar el análisis de todos los ficheros y documentos y dejar una lista de tarea | 🟡 solo datos | P10 |
| Q207 | 459 | Fotos con soluciones conocidas y no código propio, y portadas grandes en listados y fichas y fotos grandes de  | 🟡 solo datos | P10 |
| Q208 | 460 | Revisar los pantallazos y las webs accesibles y resolver el tema de las imágenes al completo, de una vez | ⏳ pendiente de una tarea | P10 |
| Q209 | 461 | Listas con fotos grandes como las de Rate Your Music, como otra opción además de los cuadros y la lista pequeñ | 🟢 navegador | X150 |
| Q210 | 463 | Analizar las formas de ver los discos de las otras webs y dar esas opciones | 🟢 navegador | X150 |
| Q211 | 464 | Revisar código, pantallas propias, webs accesibles y pantallazos, mezclarlo todo y cerrar la carga de imágenes | ⏳ pendiente de una tarea | P10, X150 |
| Q212 | 465 | Mirar todas las pantallas y no solo la principal, que además cambia según los filtros | 🟢 navegador | X150 |
| Q213 | 466 | Que carguen bien las imágenes en la ficha del álbum, el artista, las listas del año, el calendario y los favor | 🟢 navegador | X150 |
| Q214 | 467 | Saber si están todas las tareas, su orden y cómo hacerlas, y si se ha repasado también la auditoría anterior d | 🟡 solo datos | P9 |
| Q215 | 469 | Nada a medias: si GitHub no puede guardar todos los ficheros al crecer, buscar otra solución | ⏳ pendiente de una tarea | P10 |
| Q216 | 470 | Sí a los repositorios de portadas de 2025 y 2026; y saber si Deezer deja copiar sus portadas a una web sin áni | ⏳ pendiente de una tarea | P10 |
| Q217 | 476 | Sí a la copia completa; qué queda para cerrar las imágenes, si se usa lo más moderno o algo hecho a mano, si s | ⏳ pendiente de una tarea | P10 |
| Q218 | 477 | Lanzar en paralelo todas las tareas del bloque de imágenes, si se puede | ⏳ pendiente de una tarea | P10 |
| Q219 | 478 | Que las funciones, el uso y la comodidad de nuestras pantallas frente a las mejores webs tengan su propio bloq | 🟡 solo datos | P9 |
| Q220 | 479 | No trabajar en más años que los del catálogo: no lo ha pedido | ⏳ pendiente de una tarea | P9 |
| Q221 | 483 | Hacer las siete tareas de la web ya analizadas en una sola subida mientras se copian las portadas | 🟡 solo datos | P10 |
| Q222 | 484 | Quitar la actualización diaria hasta que la aplicación esté completa y terminada | 🟡 solo datos | P10 |
| Q223 | 486 | Hacer los cuatro arreglos en una sola subida (vista a mano, tema, notas con guion, medio repetido) y explicar  | 🟡 solo datos | P10 |
| Q224 | 488 | Saber si es cierto lo de las tareas descartadas y repetidas (487: cómo se llegó a esa conclusión) | ⏳ pendiente de una tarea | P10 |
| Q225 | 489 | Dejar la base de datos para más adelante, seguir en paralelo con las tareas que toquen y saber el estado: work | ⏳ pendiente de una tarea | P10 |
| Q226 | 492 (+493,495) | Borrar las 11 copias viejas; la portada publicada está mal, la cabecera ocupa media pantalla con filtro y un t | 🟢 navegador | P10, X11, X52 |
| Q227 | 494 (+499) | Que se conteste a todas las preguntas en cuanto llegan | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q228 | 496 (+497) | Lista de tareas pendientes de uso, navegación, funciones y comparación con otras webs; no subir cambios sin va | 🟡 solo datos | P10 |
| Q229 | 498 (+500,501) | Usar herramientas de alto nivel ya existentes para analizar la web, no programas hechos a mano; no reinventar | 🟡 solo datos | P10 |
| Q230 | 502 | Seguir encadenando tareas solo hasta acabar lo máximo posible; sí a comparar un framework en la pantalla de li | 🟡 solo datos | P10 |
| Q231 | 505 | Que un año futuro (2027) avise pero no impida publicar la web; los años ya llegados siguen parando. Y saber po | ⏳ pendiente de una tarea | P10 |
| Q232 | 506 | Portadas vacías en el listado que la ficha sí tiene; recuadro al abrir un artista o un disco desde el buscador | ⏳ pendiente de una tarea | P9 |
| Q233 | 507 | Cabecera más pequeña y con menos cosas; accesos directos; que la ficha del disco y la del artista sean iguales | 🟡 solo datos | P9 |
| Q234 | 510 | Seguir en paralelo y avisar al publicar; saber si la revisión de datos, fases, workflows y cada fichero está h | 🟡 solo datos | P10 |
| Q235 | 511 | Revisar cada fichero de código, configuración, infraestructura y CI contra el estado del arte de hoy (librería | 🟡 solo datos | P10 |
| Q236 | 512 | Saber si la ficha del disco y la del artista son siempre iguales o cambian según la información; si el análisi | 🟡 solo datos | P10 |
| Q237 | 513 | Saber si se han leído enteros los registros de las cargas de datos lanzadas desde ayer, si funcionan o no y si | ⏳ pendiente de una tarea | P10 |
| Q238 | 515 | Borrar de la rama de datos las fotos guardadas que la web ya no usa y seguir con las tareas de forma automátic | ⏳ pendiente de una tarea | P10 |
| Q239 | 516 | Seguir con las tareas y avisar cuando esté publicado | 🟡 solo datos | P10 |
| Q240 | 517 | Saber si faltan cientos de cosas por subir y miles de portadas, y cuál es el estado; todo le sigue pareciendo  | ⏳ pendiente de una tarea | P9, P10 |
| Q241 | 518 (+519) | Fotos sin cortar y rápidas; que no parpadee al recargar; navegación y accesos claros; dónde están los sellos;  | 🟡 solo datos | P9, P10 |
| Q242 | 520 | Saber por qué se recortaron las fotos y por qué cambian de aspecto según la pantalla; que volver atrás lleve s | 🟡 solo datos | P10 |
| Q243 | 521 (+522) | No copiar una sola web: analizar varias enteras, en línea y con las capturas enviadas, y juntar lo que tienen  | 🟡 solo datos | P10 |
| Q244 | 523 | Mirar también webs de referencia de otros negocios, no solo de música, para saber cómo resolver de forma óptim | 🟡 solo datos | P10 |
| Q245 | 524 | Que haya un modelo definido antes de diseñar y programar: entidades, tipos, campos obligatorios y opcionales,  | 🟡 solo datos | P18 |
| Q246 | 526 | Que la revisión de cada línea de código, pruebas y sus variantes, configuración, infraestructura, CI y workflo | 🟡 solo datos | P10 |
| Q247 | 527 | Cómo saber que en las 600 tareas y los 300 ficheros no hay nada inventado: ni la solución, ni la validación, n | ⏳ pendiente de una tarea | P10 |
| Q248 | 528 | Acabar las tareas pendientes y cerrar esta fase completa, con pruebas unitarias, de integración, de aceptación | ⏳ pendiente de una tarea | P10 |
| Q249 | 530 | No acepta el rediseño: se ve casi igual que antes (estilos, distribución, pestañas y cabecera). Pide elegir en | ⏳ pendiente de una tarea | P9, P10 |
| Q250 | 531 | Que el rediseño salga de una comparativa completa de cada pantalla: uso, temas, colores, letras, funciones, na | 🟡 solo datos | P9, P10 |
| Q251 | 534 | Que la web vaya rápida y suave como las conocidas: datos ya listos al navegar, bajar despacio o deprisa sin hu | ⏳ pendiente de una tarea | X132, X136 |
| Q252 | 535 | Nada de fotos borrosas mientras llega la buena: no lo ha visto en webs de este estilo y no es una opción | ⏳ pendiente de una tarea | X132, X136 |
| Q253 | 536 | Arreglar el problema de fondo de la velocidad, sin añadir parches | ⏳ pendiente de una tarea | X132, X136 |
| Q254 | 537 | Que las imágenes funcionen de una vez y se guarden a la máxima resolución, sin perder calidad (pregunta cómo s | ⏳ pendiente de una tarea | X132, X136 |
| Q255 | 540 | Que el análisis de las imágenes esté hecho en todas las pantallas, no en unas cuantas | ⏳ pendiente de una tarea | X132, X136 |
| Q256 | 542 | Terminar sin parar, con agentes en paralelo, para mañana por la mañana: el rediseño, las imágenes al instante  | ⏳ pendiente de una tarea | X132, X136 |
| Q257 | 544 | Usar frameworks que ya existen en lugar de código propio, y hacerlo todo de cero si hace falta; y que se le co | ⏳ pendiente de una tarea | X132, X136 |
| Q258 | 545 | El rediseño aún tiene muchos fallos: Tidal como servicio principal, desplegables raros que se quedan marcados, | 🟢 navegador | X137, X42, X43, X270 |
| Q259 | 546 | Navegación a varios niveles, vertical (álbum, artista) y horizontal (vistas y menú de abajo), y que bajando si | 🟢 navegador | X137, X270, X136 |
| Q260 | 547 | Rehacer a fondo las páginas de disco y de artista (Grateful Dead); explicar estilos, claro y oscuro, campos op | ⏳ pendiente de una tarea | X62, X24, X31, X82, D3 |
| Q261 | 550 (+548) | No quiere discos antiguos: solo los años configurados (2025, 2026 y 2027); los demás los pedirá él por el fluj | ⚪ sin comprobar: solo cita un requisito general | P10 |
| Q262 | 552 | En la página del artista, los discos que no son de los años configurados, ocultos o detrás de un botón y sin c | ⏳ pendiente de una tarea | X304, X24 |
| Q263 | 553 | Revisar letra, tamaño y color de cada dato, en los 4 estilos y en claro y oscuro: que nada sea blanco o negro  | 🟢 navegador | I2, X310, X130 |
| Q264 | 556 (+555) | Acabar lo que está a medias a corto plazo y hacer un tag del estado de la web | 🔴 falla | R37 |
| Q265 | 558 | Da la web por buena («muy bien ahora»): lo que venga serán mejoras futuras. Cerrar en paralelo todo lo que se  | 🔴 falla | R37 |
| Q266 | 559 | Que al recargar la página quede igual: en la de un disco se pierden las flechas | 🟢 navegador | X87, X270 |
| Q267 | 561 | Volver a activar la actualización automática de datos cuando acabe la última carga | 🟡 solo datos | P10 |
| Q268 | 562 | Análisis a bajo nivel del ciclo de datos, fichero a fichero: arquitectura general y fase de recogida, con fuen | ⏳ pendiente de una tarea | P10, P9 |
| Q269 | 563 | Revisar ya la recogida por completo, cambiar o analizar lo que haga falta y hacer pruebas para ver qué es lo m | ⏳ pendiente de una tarea | P10, P9 |
| Q270 | 564 | Saber si las alternativas de la recogida se conocen y si se han probado; probar las que puedan mejorar algo (v | ⏳ pendiente de una tarea | P10, P9 |
| Q271 | 565 | Otras fuentes de álbumes y artistas para la recogida, y saber si las reseñas entran en esta fase | ⏳ pendiente de una tarea | P10, P9 |
| Q272 | 572 | Que la recogida esté analizada línea a línea (código, pruebas, configuración y workflows), que se miren todas  | ⏳ pendiente de una tarea | P10, P9 |
| Q273 | 573 | Volver a leer Maximum Volume Music (da permiso); respuesta clara a si se ha leído cada línea de cada fichero,  | ⏳ pendiente de una tarea | P10, P9 |
| Q274 | 577 | Si las portadas van en la recogida y que salgan las que faltan y en HD; que el sistema admita otro año entero  | ⏳ pendiente de una tarea | P10, P9 |
| Q275 | 583 | Comprobar que la recogida no es código propio reinventado: probar de verdad las herramientas que existen, part | ⏳ pendiente de una tarea | P10, P9 |
| Q276 | 587 | Volver a probar la copia completa de Discogs y saber qué falló; que cada fallo se investigue y se arregle en v | ⏳ pendiente de una tarea | P44, P10 |
| Q277 | 588 | Valorar de verdad el resto de servicios y webs descartados, viendo el motivo real de cada fallo | ⏳ pendiente de una tarea | P44, P10 |
| Q278 | 590 | Dar una visita más a las 26 revistas que bloquearon y ver qué ocurre (autorizado) | ⏳ pendiente de una tarea | P44, P10 |
| Q279 | 591 | No usar la copia mensual de Discogs si no es automática; lo nuevo solo se pone si va igual o mejor que lo de a | ⏳ pendiente de una tarea | P44, P10 |
| Q280 | 594 | Acabar ya la fase de recogida: fallos, mejoras y configuración | ⏳ pendiente de una tarea | P44, P10 |
| Q281 | 595 | Un botón en la ficha del álbum que copie de un toque el artista y el álbum | ⏳ pendiente de una tarea | R32 |
| Q282 | 597 | En «Lo mejor», nada de parpadeos al cambiar de género, año o listas; y el botón de copiar, siempre pegado al t | ⏳ pendiente de una tarea | R32 |
| Q283 | 597 | El género elegido queda centrado en su fila, se toque donde se toque | ⏳ pendiente de una tarea | R32 |
| Q284 | 597 | Un disco que sale en una lista de lo mejor del año y no tenemos se añade solo al catálogo | 🔴 falla | R58 |
| Q285 | 602 | Cuánto queda para cerrar la recogida, y hacer la auditoría de la etapa siguiente en paralelo | ⏳ pendiente de una tarea | P10 |
| Q286 | 603 | Análisis completo desde cero, sin implementarlo, de la fase siguiente de la pipeline (enriquecer): cada ficher | ⏳ pendiente de una tarea | P10 |
| Q287 | 605 | Auditar a fondo cada fichero de la fase enriquecer, con mejoras y alternativas; la pipeline es confusa, comple | ⏳ pendiente de una tarea | P10 |
| Q288 | 608 | Que enriquecer funcione lo mejor posible, no que se simplifique: probar de verdad todas las alternativas (fram | ⏳ pendiente de una tarea | P10 |
| Q289 | 608 | La pipeline general es compleja por tanta pieza hecha a medida: compararla con lo estándar | ⏳ pendiente de una tarea | P10 |
| Q290 | 609 | Cuando toque la fase de géneros, revisar la taxonomía entera, que se definió a mano, con todo lo que hay hoy e | ⏳ pendiente de una tarea | P10 |
| Q291 | 610 | Sí, quitar los discos que son otra versión de uno que ya existía (ediciones especiales, sin voz y sesiones de  | 🟡 solo datos | R41 |
| Q292 | 614 | Menos reglas a mano y condiciones sueltas en el código; que sea automático y con un patrón mejor (y cuántos if | ⏳ pendiente de una tarea | P10 |
| Q293 | 616 | Saber qué se ha revisado línea a línea en cada fichero de enriquecer y de la pipeline (código, pruebas, config | ⏳ pendiente de una tarea | P10 |
| Q294 | 617 | Saber qué hay en marcha en los workflows y a qué se espera; y si se han leído enteros los registros de las eje | ⏳ pendiente de una tarea | P10 |
| Q295 | 618 | La lista de géneros la escribió Claude a mano y el mensaje sobre ello se dejó de lado: que cambie | ⏳ pendiente de una tarea | P10 |
| Q296 | 619 | Los géneros, como todo: revisar línea a línea cada fichero de su fase (código, pruebas, configuración, infraes | ⏳ pendiente de una tarea | P10 |
| Q297 | 621 | Seguir en automático sin que mire el móvil, sin importar la hora de las 11, y acabar enteros los seis bloques  | ⏳ pendiente de una tarea | P10 |

## Mensajes que no piden nada (334)

620, 615, 613, 612, 611, 607, 606, 604, 601, 600, 599, 598, 596, 593, 592, 589, 586, 585, 584, 582, 581, 580, 579, 578, 576, 575, 574, 571, 570, 569, 568, 567, 566, 560, 557, 554, 551, 549, 543, 541, 539, 538, 533, 532, 529, 525, 514, 509, 508, 504, 503, 354, 353, 303, 491, 490, 487, 485, 482, 481, 480, 475, 474, 473, 472, 471, 468, 462, 458, 457, 455, 454, 449, 447, 443, 441, 435, 421, 416, 417, 413, 414, 415, 408, 409, 410, 411, 406, 404, 405, 403, 402, 401, 400, 399, 398, 397, 396, 395, 394, 393, 390, 391, 392, 386, 387, 388, 389, 384, 385, 383, 382, 380, 381, 379, 378, 377, 376, 375, 373, 372, 371, 370, 369, 367, 366, 365, 364, 363, 361, 359, 358, 357, 356, 355, 352, 351, 350, 349, 348, 347, 346, 345, 344, 343, 342, 341, 338, 337, 336, 335, 334, 333, 332, 331, 330, 329, 328, 327, 326, 325, 324, 323, 322, 321, 320, 319, 318, 317, 316, 315, 314, 313, 312, 311, 310, 309, 308, 307, 301, 299, 295, 294, 291, 290, 289, 288, 286, 285, 284, 283, 282, 280, 279, 277, 276, 275, 273, 272, 271, 269, 268, 267, 264, 261, 258, 255, 253, 249, 248, 244, 240, 239, 238, 237, 231, 230, 229, 228, 227, 226, 225, 224, 223, 222, 220, 219, 217, 216, 215, 214, 213, 209, 208, 5, 7, 12, 162, 163, 165, 166, 167, 169, 170, 171, 173, 174, 176, 177, 178, 179, 180, 181, 183, 184, 185, 186, 187, 189, 190, 192, 193, 194, 195, 196, 197, 198, 200, 201, 202, 18, 19, 20, 21, 28, 35, 37, 38, 39, 40, 41, 50, 60, 61, 64, 65, 66, 68, 69, 70, 71, 72, 75, 78, 79, 84, 87, 89, 94, 96, 98, 99, 100, 101, 104, 106, 108, 110, 111, 112, 113, 114, 115, 116, 118, 119, 120, 121, 125, 126, 127, 128, 129, 130, 137, 140, 149, 150, 151, 152, 153, 155, 157, 158
