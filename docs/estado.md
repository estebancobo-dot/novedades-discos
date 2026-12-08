# Estado del proyecto

Escrito solo el 2026-12-08 07:20 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-08T01:04:09+00:00.

> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.

## Cuánto está hecho

- **Requisitos**: 220 de 233 en verde (**94 %**) · 🟡 aviso 4 · ⚫ sin comprobar 8 · 🔴 fallo 1
- **Tus peticiones del chat**: 91 de 111 cumplidas (**82 %**); 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 20/20 · W3 3/3 · W4 2/2 · W5 5/5 · W6 5/5 · W7 9/9 · W8 18/18 · W9 9/9 · W10 7/7 · W11 5/5 · W12 36/36

## En marcha

- Proceso de datos (completa), empezado el 2026-12-08 04:55 UTC: fase **—** (1 de 13). Faltan: enriquecer, criticas, clasificar, mapear, clasificar_2, artistas, informe, portadas, web, referencias, validar, auditoria.

## Qué falta para terminar

Un paso está hecho cuando todos sus requisitos están en verde. Los días son estimación.

| Paso | Qué | Estado | Requisitos que faltan | Días |
|---|---|---|---|---:|
| K1 | Géneros pensados para discos: reclasificar y publicar (con el móvil Android y los conocidos primero) | 🟢 hecho | — | 0.5 |
| K2 | Discos famosos al 95 % y los que dijiste que faltaban (Caitlyn Smith, Zeitgeist) | 🔴 falta | R44 | 1 |
| K3 | Críticas de los discos conocidos (Dandelion…) y reseñas en todos los meses | 🟢 hecho | — | 0.5 |
| K4 | Comprobación automática de las preguntas ya contestadas (Tidal, repositorios, fuentes de la agenda, plan, sin jerga) | 🟢 hecho | — | 0.5 |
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

**Quedan unos 7.5 días de trabajo** para lo necesario, más 0 de lo opcional o continuo.

## Tus peticiones pendientes

- Q004 (mensaje 1): Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv — falta R10
- Q034 (mensaje 25): Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) — falta P9
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P9, P4
- Q044 (mensaje 48): Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado — falta P9
- Q045 (mensaje 49): Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar lo posible — falta P9
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q071 (mensaje 85): Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat — falta P9
- Q074 (mensaje 90): Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens) — falta P9
- Q095 (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto) — falta N1, N2, N3, N4, N5, N6
- Q096 (mensaje 144): Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel de todas las tareas pendientes, con cómo validar cada una automáticamente — falta N7
- Q099 (mensaje 156): Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusic, AOTY y RYM con nuestra web a bajo nivel; y por qué N0 y N1 no se hacen ya — falta N4, N7
- Q100 (mensaje 159): Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) — falta N7
- Q101 (mensaje 160): Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se gestiona el proyecto. Pide un cierre claro (qué es «cerrado», qué falta, cuándo) — falta N7
- Q102 (mensaje 161): Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de la web bloqueadas por eso); abordarlo antes de seguir — falta N7
- Q103 (mensaje 164): No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todos los discos del año (sin orden ni separación) y revisar la web a fondo apuntando cada fallo — falta N7
