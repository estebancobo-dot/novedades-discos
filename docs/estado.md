# Estado del proyecto

Escrito solo el 2026-12-21 20:43 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-21T04:57:21+00:00.

> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.

## Cuánto está hecho

- **Requisitos**: 286 de 332 en verde (**86 %**) · 🟡 aviso 15 · 🔴 fallo 18 · ⚫ sin comprobar 13
- **Tus peticiones del chat**: 120 de 171 cumplidas (**70 %**); 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 17/20 · W3 3/3 · W4 2/2 · W5 5/5 · W6 5/5 · W7 7/9 · W8 18/18 · W9 9/9 · W10 6/7 · W11 5/5 · W12 36/36 · W13 10/10 · W14 19/19 · W15 8/8 · W16 4/4 · W17 4/5 · W18 3/3 · W19 8/8 · W20 4/7 · W21 2/2 · W22 1/1 · W23 3/3 · W24 4/4 · W25 4/4 · W26 3/3

## En marcha

- Proceso de datos (completa), empezado el 2026-12-21 15:23 UTC: fase **—** (0 de 14). Faltan: recoger, enriquecer, criticas, busqueda_inversa, clasificar, mapear, clasificar_2, artistas, informe, portadas, web, referencias, validar, auditoria.

## Qué falta para terminar

Un paso está hecho cuando todos sus requisitos están en verde. Los días son estimación.

| Paso | Qué | Estado | Requisitos que faltan | Días |
|---|---|---|---|---:|
| K1 | Géneros pensados para discos: reclasificar y publicar (con el móvil Android y los conocidos primero) | 🔴 falta | R42 | 0.5 |
| K2 | Discos famosos al 95 % y los que dijiste que faltaban (Caitlyn Smith, Zeitgeist) | 🔴 falta | R44 | 1 |
| K3 | Críticas de los discos conocidos (Dandelion…) y reseñas en todos los meses | 🔴 falta | R26 | 0.5 |
| K4 | Comprobación automática de las preguntas ya contestadas (Tidal, repositorios, fuentes de la agenda, plan, sin jerga) | 🔴 falta | R34 | 0.5 |
| K5 | Confianza por fuente en cada disco | 🟢 hecho | — | 0.5 |
| K6 | 5 fuentes especializadas por familia (faltan en punk, indie, cantautores y synth) (continuo) | 🟢 hecho | — | 1 |
| K7 | Cargar 2025 entero (hace funcionar «tal día como hoy») (opcional) | 🟢 hecho | — | 1 |
| N1 | Separar la carga de datos del desarrollo de la web (rama de datos propia y publicación independiente) — se hace en cuanto acabe la carga de 2025 | 🔴 falta | N1 | 1 |
| N2 | Revisar tus mensajes uno a uno contra lo que hace la web (empezando por 85, 109, 122, 123), con capturas | 🔴 falta | N2 | 1 |
| N3 | Medir la velocidad de listados y navegación; copiar las portadas que faltan | 🔴 falta | N3 | 1 |
| N4 | Discografía con tipo y orden, puesto del año en la ficha y puesto en las listas anuales | 🔴 falta | N4 | 1.5 |
| N5 | Página de géneros y «Under the radar» | 🔴 falta | N5 | 1 |
| N6 | «Elige tu servicio» de escucha | 🔴 falta | N6 | 0.5 |
| N7 | Proceso sano: pruebas estables y nada se sube roto; cada mensaje genera sus tareas | 🔴 falta | N7 | 0.5 |

**Quedan unos 9 días de trabajo** para lo necesario, más 0 de lo opcional o continuo.

## Fuentes de artistas

Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).

- 🟢 **MusicBrainz**: 9279 de 10477 fichas con país de origen (88,6 %)
- 🟢 **ListenBrainz**: 11077 de 11912 artistas con oyentes (93,0 %)
- 🟢 **Deezer**: 11611 de 14186 artistas con seguidores (81,8 %)
- 🟡 **Wikidata**: 0 de 0 biografías con texto (—) — ⚠ sin consultas guardadas: la fuente no ha aportado nada
- 🟢 **TheAudioDB**: 1572 de 7005 artistas con género o estilo (22,4 %)

## Tus peticiones pendientes

- Q004 (mensaje 1): Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv — falta R10
- Q006 (mensaje 1): Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha — falta R18
- Q007 (mensaje 1): Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar — falta R18, R19
- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q013 (mensaje 1): Pensada primero para móvil — falta R30
- Q014 (mensaje 1): Estática en GitHub Pages y datos actualizados cada semana con una Action — falta R31
- Q015 (mensaje 1): Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con AOTY — falta M1
- Q016 (mensaje 1): Plan corto antes de programar y un commit por fase — falta R34
- Q027 (mensaje 13): Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) — falta R46
- Q031 (mensaje 16): Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) — falta P6
- Q034 (mensaje 25): Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) — falta P9, R37
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q041 (mensaje 42): Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? — falta R37, R31
- Q042 (mensaje 43): Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad, IA, UX y estado del arte, todo automático sin gastar — falta R37, R38
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P9, P4
- Q044 (mensaje 48): Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado — falta P9
- Q045 (mensaje 49): Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar lo posible — falta P9, R37
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4, R13
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4, R37
- Q054 (mensaje 62): Web en inglés y español con selector (y el 63: cambiar el título) — falta L3, L5
- Q058 (mensaje 76): Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) — falta R13
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q066 (mensaje 85): Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos — falta R42
- Q068 (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados — falta R47
- Q070 (mensaje 85): Cómo se decidieron los géneros y subgéneros — falta R46
- Q071 (mensaje 85): Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat — falta P9
- Q073 (mensaje 88): Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) — falta R46
- Q074 (mensaje 90): Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens) — falta P9
- Q075 (mensaje 91): Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan — falta P11
- Q076 (mensaje 92): Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada — falta P11
- Q079 (mensaje 97): ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan; la sesión nueva no debe perder el contexto — falta P11
- Q094 (mensaje 141): Separar el desarrollo de la interfaz de la web de la carga de discos (hoy chocan y no se puede publicar mientras corre la carga); explicar sin términos técnicos y decidir sin consultarle; mejorar la gestión del ciclo de vida del proyecto — falta R31
- Q095 (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto) — falta N1, N2, N3, N4, N5, N6
- Q096 (mensaje 144): Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel de todas las tareas pendientes, con cómo validar cada una automáticamente — falta N7
- Q099 (mensaje 156): Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusic, AOTY y RYM con nuestra web a bajo nivel; y por qué N0 y N1 no se hacen ya — falta N4, N7
- Q100 (mensaje 159): Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) — falta N7
- Q101 (mensaje 160): Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se gestiona el proyecto. Pide un cierre claro (qué es «cerrado», qué falta, cuándo) — falta N7
- Q102 (mensaje 161): Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de la web bloqueadas por eso); abordarlo antes de seguir — falta R31, N7
- Q103 (mensaje 164): No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todos los discos del año (sin orden ni separación) y revisar la web a fondo apuntando cada fallo — falta R31, N7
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
