# Estado del proyecto

Escrito solo el 2026-12-05 07:39 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-05T07:34:26+00:00.

> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.

## Cuánto está hecho

- **Requisitos**: 164 de 184 en verde (**89 %**) · 🔴 fallo 9 · 🟡 aviso 2 · ⚫ sin comprobar 8 · ⚪ sin datos 1
- **Tus peticiones del chat**: 54 de 73 cumplidas (**74 %**); 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 20/20 · W3 3/3 · W4 2/2 · W5 5/5 · W6 5/5 · W7 8/9 · W8 18/18 · W9 9/9 · W10 7/7

## En marcha

- Proceso de datos (completa), empezado el 2026-12-05 07:29 UTC: fase **enriquecer** (2 de 11). Faltan: criticas, clasificar, mapear, clasificar_2, artistas, informe, web, referencias, validar.

## Qué falta para terminar

Un paso está hecho cuando todos sus requisitos están en verde. Los días son estimación (`data/plan_cierre.yaml`).

| Paso | Qué | Estado | Requisitos que faltan | Días |
|---|---|---|---|---:|
| K1 | Géneros pensados para discos: reclasificar y publicar (con el móvil Android y los conocidos primero) | 🔴 falta | R48 | 0.5 |
| K2 | Discos famosos al 95 % y los que dijiste que faltaban (Caitlyn Smith, Zeitgeist) | 🔴 falta | R44 | 1 |
| K3 | Críticas de los discos conocidos (Dandelion…) y reseñas en todos los meses | 🔴 falta | R45, R26 | 0.5 |
| K4 | Comprobación automática de las preguntas ya contestadas (Tidal, repositorios, fuentes de la agenda, plan, sin jerga) | 🔴 falta | R25, R34, M5, M7, M8, M10 | 0.5 |
| K5 | Confianza por fuente en cada disco | 🔴 falta | P7 | 0.5 |
| K6 | 5 fuentes especializadas por familia (faltan en punk, indie, cantautores y synth) (continuo) | 🔴 falta | R15 | 1 |
| K7 | Cargar 2025 entero (hace funcionar «tal día como hoy») (opcional) | 🔴 falta | F8 | 1 |

**Quedan unos 3 días de trabajo** para lo necesario, más 2 de lo opcional o continuo.

## Tus peticiones pendientes

- Q001 (mensaje 1): Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés — falta R1
- Q003 (mensaje 1): Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera — falta R8, M2
- Q005 (mensaje 1): Nunca crear subgéneros automáticamente: proponerlos en el informe — falta R11
- Q008 (mensaje 1): Buscar 5 fuentes más por familia y proponerlas — falta R15
- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q016 (mensaje 1): Plan corto antes de programar y un commit por fase — falta R34
- Q018 (mensaje 2): Preguntas y explicaciones sin tecnicismos — falta M5
- Q022 (mensaje 8): Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases — falta M7
- Q023 (mensaje 8): Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia — falta M8
- Q027 (mensaje 13): Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) — falta R9
- Q033 (mensaje 24): ¿Tidal tiene API gratis? — falta M10, R25
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta R13
- Q058 (mensaje 76): Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) — falta R13
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q062 (mensaje —): ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) — falta R45
- Q068 (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados — falta P7
- Q072 (mensaje 86): ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o parecidos, pero la taxonomía puede ser completamente diferente (y el estado de todo) — falta R48
- Q073 (mensaje 88): Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) — falta R48
