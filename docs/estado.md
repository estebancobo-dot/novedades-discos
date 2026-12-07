# Estado del proyecto

Escrito solo el 2026-12-07 12:58 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-07T12:56:40+00:00.

> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.

## Cuánto está hecho

- **Requisitos**: 219 de 233 en verde (**94 %**) · 🟡 aviso 4 · ⚪ sin datos 1 · 🔴 fallo 1 · ⚫ sin comprobar 8
- **Tus peticiones del chat**: 85 de 102 cumplidas (**83 %**); 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 20/20 · W3 3/3 · W4 2/2 · W5 5/5 · W6 5/5 · W7 9/9 · W8 18/18 · W9 9/9 · W10 7/7 · W11 5/5 · W12 36/36

## En marcha

- Proceso de datos (completa), empezado el 2026-12-07 10:48 UTC: fase **—** (2 de 13). Faltan: criticas, clasificar, mapear, clasificar_2, artistas, informe, portadas, web, referencias, validar, auditoria.

## Qué falta para terminar

Un paso está hecho cuando todos sus requisitos están en verde. Los días son estimación.

| Paso | Qué | Estado | Requisitos que faltan | Días |
|---|---|---|---|---:|
| K1 | Géneros pensados para discos: reclasificar y publicar (con el móvil Android y los conocidos primero) | 🟢 hecho | — | 0.5 |
| K2 | Discos famosos al 95 % y los que dijiste que faltaban (Caitlyn Smith, Zeitgeist) | 🔴 falta | R44 | 1 |
| K3 | Críticas de los discos conocidos (Dandelion…) y reseñas en todos los meses | 🔴 falta | R26 | 0.5 |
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

**Quedan unos 8 días de trabajo** para lo necesario, más 0 de lo opcional o continuo.

## Tus peticiones pendientes

- Q004 (mensaje 1): Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv — falta R10
- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P4
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4, R13
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4
- Q058 (mensaje 76): Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) — falta R13
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q095 (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto) — falta N1, N2, N3, N4, N5, N6
- Q096 (mensaje 144): Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel de todas las tareas pendientes, con cómo validar cada una automáticamente — falta N7
- Q099 (mensaje 156): Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusic, AOTY y RYM con nuestra web a bajo nivel; y por qué N0 y N1 no se hacen ya — falta N4, N7
- Q100 (mensaje 159): Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) — falta N7
- Q101 (mensaje 160): Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se gestiona el proyecto. Pide un cierre claro (qué es «cerrado», qué falta, cuándo) — falta N7
- Q102 (mensaje 161): Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de la web bloqueadas por eso); abordarlo antes de seguir — falta N7
- Q103 (mensaje 164): No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todos los discos del año (sin orden ni separación) y revisar la web a fondo apuntando cada fallo — falta N7
