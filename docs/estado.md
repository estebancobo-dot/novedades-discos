# Estado del proyecto

Escrito solo el 2026-12-05 14:52 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-05T14:52:25+00:00.

> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.

## Cuánto está hecho

- **Requisitos**: 171 de 185 en verde (**92 %**) · 🟡 aviso 3 · ⚫ sin comprobar 8 · 🔴 fallo 3
- **Tus peticiones del chat**: 63 de 79 cumplidas (**80 %**); 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 20/20 · W3 3/3 · W4 2/2 · W5 5/5 · W6 5/5 · W7 8/9 · W8 18/18 · W9 9/9 · W10 7/7

## En marcha

- Proceso de datos (incremental), empezado el 2026-12-05 14:33 UTC: fase **—** (11 de 11). Faltan: nada.

## Qué falta para terminar

Un paso está hecho cuando todos sus requisitos están en verde. Los días son estimación (`data/plan_cierre.yaml`).

| Paso | Qué | Estado | Requisitos que faltan | Días |
|---|---|---|---|---:|
| K1 | Géneros pensados para discos: reclasificar y publicar (con el móvil Android y los conocidos primero) | 🟢 hecho | — | 0.5 |
| K2 | Discos famosos al 95 % y los que dijiste que faltaban (Caitlyn Smith, Zeitgeist) | 🔴 falta | R44 | 1 |
| K3 | Críticas de los discos conocidos (Dandelion…) y reseñas en todos los meses | 🔴 falta | R26 | 0.5 |
| K4 | Comprobación automática de las preguntas ya contestadas (Tidal, repositorios, fuentes de la agenda, plan, sin jerga) | 🔴 falta | R25, R34, M5, M7, M8, M10 | 0.5 |
| K5 | Confianza por fuente en cada disco | 🔴 falta | P7 | 0.5 |
| K6 | 5 fuentes especializadas por familia (faltan en punk, indie, cantautores y synth) (continuo) | 🔴 falta | R15 | 1 |
| K7 | Cargar 2025 entero (hace funcionar «tal día como hoy») (opcional) | 🔴 falta | F8 | 1 |

**Quedan unos 2.5 días de trabajo** para lo necesario, más 2 de lo opcional o continuo.

## Tus peticiones pendientes

- Q008 (mensaje 1): Buscar 5 fuentes más por familia y proponerlas — falta R15
- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q016 (mensaje 1): Plan corto antes de programar y un commit por fase — falta R34
- Q018 (mensaje 2): Preguntas y explicaciones sin tecnicismos — falta M5
- Q022 (mensaje 8): Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases — falta M7
- Q023 (mensaje 8): Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia — falta M8
- Q033 (mensaje 24): ¿Tidal tiene API gratis? — falta M10, R25
- Q035 (mensaje 27): Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro — falta R40
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P4
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q068 (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados — falta P7
