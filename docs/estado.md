# Estado del proyecto

Escrito solo el 2026-12-22 19:52 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-22T12:16:50+00:00.

## Cuánto está hecho

- **Requisitos**: 317 de 365 en verde (**87 %**) · 🟡 aviso 11 · 🔴 fallo 9 · ⚫ sin comprobar 28
- **Tus peticiones del chat**: 172 de 220 cumplidas (**78 %**); 48 pendientes, 0 sin nada que las compruebe y 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 19/20 · W3 3/3 · W4 2/2 · W5 4/5 · W6 5/5 · W7 8/9 · W8 17/18 · W9 9/9 · W10 7/7 · W11 5/5 · W12 36/36 · W13 10/10 · W14 19/19 · W15 8/8 · W16 4/4 · W17 5/5 · W18 3/3 · W19 8/8 · W20 7/7 · W21 2/2 · W22 1/1 · W23 3/3 · W24 4/4 · W25 4/4 · W26 3/3 · W27 14/22

## En marcha

- Nada. Último proceso de datos terminado el 2026-12-22 04:43 UTC. El siguiente se lanza a mano (cada día se retoma solo lo que quede a medias).

## Qué falta para terminar

**67 tareas abiertas** (la lista entera, por orden, en `docs/tareas.md`). «A medias» = hecha en parte, o hecha y a la espera de verla en una carga o en la web.

| Bloque | Sin empezar | A medias |
|---|---:|---:|
| 1. Fotos y rapidez en todas las pantallas | 1 | 5 |
| 2. Pantallas y uso frente a las mejores webs de música | 1 | 1 |
| 4. Que una carga no pierda datos ni publique algo peor | 0 | 6 |
| 5. Discos y géneros correctos y completos | 1 | 8 |
| 6. Lo que pediste: sellos, búsqueda y ponerse al día sin cargas enormes | 2 | 0 |
| 7. Que el estado y las pruebas digan la verdad | 0 | 4 |
| 8. Calidad de los datos, después | 9 | 10 |
| 9. Orden interno, lo último | 12 | 3 |
| 10. Esperan una decisión tuya | 4 | 0 |

## Qué está mal ahora mismo

- 🔴 R5: Descartar reediciones / remasters — **sin tarea que lo arregle**
- 🔴 R19: Respetar robots.txt — **sin tarea que lo arregle**
- 🔴 R26: Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, tipo, fuentes, reseñas (web + nota), enlaces — **sin tarea que lo arregle**
- 🔴 C1: Página propia que se puede compartir (hoy es una ventana con #id) — **sin tarea que lo arregle**
- 🔴 D4: Seguir al artista → sus novedades arriba en la portada — **sin tarea que lo arregle**
- 🔴 J6: Discografía del artista — **sin tarea que lo arregle**
- 🔴 U10: Rendimiento móvil (Lighthouse) ≥ 90, medido automáticamente — **sin tarea que lo arregle**
- 🔴 P9: Todas las peticiones del chat apuntadas con sus requisitos; su estado se calcula solo (data/peticiones.yaml) — **sin tarea que lo arregle**
- 🔴 P15: Cada fuente activa aporta algo propio (discos que ninguna otra tiene) y su lectura llega al inicio de la ventana; si no, se avisa para decidir si se apaga o se amplía — **sin tarea que lo arregle**

## Fuentes de artistas

Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).

- 🟢 **MusicBrainz**: 11452 de 13161 fichas con país de origen (87,0 %) · última carga: 364 peticiones, 1 errores
- 🟢 **ListenBrainz**: 11598 de 12549 artistas con oyentes (92,4 %) · última carga: 61 peticiones, 0 errores
- 🟢 **Deezer**: 11867 de 14840 artistas con seguidores (80,0 %)
- 🟢 **Wikidata**: 2216 de 2518 biografías con texto (88,0 %) · última carga: 30 peticiones, 0 errores
- 🟢 **TheAudioDB**: 1589 de 7298 artistas con género o estilo (21,8 %)

## Tus peticiones pendientes

- Q006 (mensaje 1): Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha — falta R18
- Q007 (mensaje 1): Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar — falta R18, R19
- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q015 (mensaje 1): Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con AOTY — falta M1
- Q016 (mensaje 1): Plan corto antes de programar y un commit por fase — falta R34
- Q027 (mensaje 13): Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) — falta R46
- Q031 (mensaje 16): Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) — falta P6
- Q034 (mensaje 25): Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) — falta P9
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q042 (mensaje 43): Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad, IA, UX y estado del arte, todo automático sin gastar — falta R38
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P9, P4
- Q044 (mensaje 48): Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado — falta P9
- Q045 (mensaje 49): Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar lo posible — falta P9
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4
- Q056 (mensaje 73): Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos en la web — falta U10
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q068 (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados — falta R47
- Q070 (mensaje 85): Cómo se decidieron los géneros y subgéneros — falta R46
- Q071 (mensaje 85): Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat — falta P9
- Q073 (mensaje 88): Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) — falta R46
- Q074 (mensaje 90): Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens) — falta P9
- Q075 (mensaje 91): Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan — falta P11
- Q076 (mensaje 92): Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada — falta P11
- Q079 (mensaje 97): ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan; la sesión nueva no debe perder el contexto — falta P11
- Q082 (mensaje 109): Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, portadas lentas, filtros que no funcionan — falta U10
- Q095 (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto) — falta N1, N2, N3, N4, N5, N6
- Q096 (mensaje 144): Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel de todas las tareas pendientes, con cómo validar cada una automáticamente — falta N7
- Q099 (mensaje 156): Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusic, AOTY y RYM con nuestra web a bajo nivel; y por qué N0 y N1 no se hacen ya — falta N4, N7
- Q100 (mensaje 159): Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) — falta N7
- Q101 (mensaje 160): Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se gestiona el proyecto. Pide un cierre claro (qué es «cerrado», qué falta, cuándo) — falta N7
- Q102 (mensaje 161): Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de la web bloqueadas por eso); abordarlo antes de seguir — falta N7
- Q103 (mensaje 164): No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todos los discos del año (sin orden ni separación) y revisar la web a fondo apuntando cada fallo — falta N7
- Q113 (mensaje 203): Hacer sin parar y en orden N3.3, N3.4, N4.22, N4.7, N3.5, N4.26; confirmar que yearendlists se recorre por año; listar las páginas de reseñas y buscar todas las posibles (generales, especializadas, agregadores, APIs); revisar si de verdad solo quedan esas tareas (docs, chat, revisión de la web, estado del arte; enlaces de Tidal); fuentes especializadas por género; por qué faltan discos de synthwave/retrowave; de dónde salen y cómo se clasifican géneros y subgéneros con todos los casos — falta P9
- Q114 (mensaje 204): Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lupa (solo búsqueda): arreglarlo; auditar con rigor todo el sistema y algoritmia de carga de datos, fase por fase: qué fases hay, qué estudio del arte, qué herramientas, webs, APIs, frameworks e IAs se usan; y decidir yo cómo seguir sin que el usuario tenga que elegir — falta P9
- Q115 (mensaje 205): Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia, tolerancia a fallos y modelos se usan; cómo saber cuántos discos se publican en el mundo cada día, cuáles nos aplican y de ahí información normal, críticas e información especialista — falta P9
- Q116 (mensaje 206): La aplicación pierde discos (no los encuentra o los categoriza mal) y cada fase no está llevada a su límite; por qué no se usan modelos de IA entrenados, frameworks de Python, proyectos de GitHub, APIs y webs gratuitas, por cada fase; si Wikipedia tiene los discos por mes y año a nivel mundial completos — falta P9
- Q117 (mensaje 207): Gestionar el proyecto de forma profesional y autónoma: saber el orden y la lista de tareas encadenadas, tener plan y detalle de bajo nivel, y que los docs se usen y valgan (no se pierdan conversaciones) — falta P9
- Q118 (mensaje 210): Revisar una a una las 13 fases con sus mejoras y, por cada fase y etapa, usar todas las opciones (modelos de IA entrenados, frameworks de Python, proyectos de GitHub, APIs y webs gratuitas); actualizar el plan; poder probar Tidal y ver si hay más opciones — falta P9
- Q119 (mensaje 212): Si el token de Discogs ya es secreto; catálogo de mejoras posibles por fase (servicios, modelos de IA entrenados, frameworks de Python, proyectos de GitHub, APIs y webs gratuitas) más allá de lo ya visto; si el plan está actualizado — falta P9
- Q120 (mensaje 211): Prueba de Tidal con datos reales: el disco salía como inexistente — falta P9
- Q121 (mensaje 218): Analizar todos los registros de las capturas de datos de las cargas largas: había muchos errores en el último día — falta P9
- Q122 (mensaje 221): Resultado de la prueba de Tidal en el móvil: funcionan todos menos 4 y 5 (búsquedas web de tidal.com); usar los que funcionan — falta P9
- Q214 (mensaje 467): Saber si están todas las tareas, su orden y cómo hacerlas, y si se ha repasado también la auditoría anterior de código, documentos y tareas — falta P9
- Q219 (mensaje 478): Que las funciones, el uso y la comodidad de nuestras pantallas frente a las mejores webs tengan su propio bloque de tareas — falta P9
- Q220 (mensaje 479): No trabajar en más años que los del catálogo: no lo ha pedido — falta P9
