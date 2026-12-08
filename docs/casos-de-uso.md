# Casos de uso de la carga (8-dic-2026)

Todos los casos son **la misma tubería** (13 fases) con otros parámetros. Se lanzan desde GitHub → Actions → «Actualización de datos y web» → *Run workflow*
(o con `gh api …/semanal.yml/dispatches`), o en local con `python -m scraper.pipeline …`.

| Caso de uso | Parámetros (Action / local) | Qué ejecuta |
|---|---|---|
| Semana normal (sábado, automática) | modo `incremental` / `--incremental` | Relee las últimas 3 semanas y los próximos 180 días; todas las fases |
| Reanudar lo que se cortó (diaria, automática) | `--solo-reanudar` | Continúa la ejecución a medias (caduca a los 3 días) |
| Carga completa (ventana normal) | modo `completa` | Toda la ventana de `data/config.yaml → ventana` y las 13 fases |
| Un año entero (p. ej. 2025) | modo `completa` + `fechas=2025-01-01:2025-12-31` | Recoge ese tramo conservando lo anterior; después, el resto de fases |
| Un mes concreto | `fechas=2026-10-01:2026-10-31` | Igual, para ese mes |
| La semana que viene | modo `incremental` (los próximos 180 días ya se leen) o `fechas=` con esas fechas | — |
| Solo unas fuentes (fuente nueva, fuente arreglada) | `solo=bpm_mejores,rmr_country` | Recoge solo esas fuentes; el resto de fases con todo lo guardado |
| Solo unas fases (p. ej. tras cambiar el mapeo) | `fases=mapear,clasificar_2,web` | Solo esas fases; las demás se dan por hechas |
| Fuentes + fechas + fases | combinables | — |

Las fases desconocidas se rechazan y los parámetros solo admiten letras, cifras y `, : - _`.
Comprobado por `tests/test_casos_de_uso.py`.

## Fases e implementaciones disponibles (qué hay y qué se podría poner)

| Fase | Implementaciones que existen hoy | Otras opciones evaluadas o por evaluar |
|---|---|---|
| recoger | lector `texto` (HTML a texto + patrones), `rss`, `radar_musicbrainz`, `radar_deezer`, `sonda` | ListenBrainz «fresh releases» (N0.20); volcado completo de MusicBrainz |
| enriquecer | Wikidata, Discogs, Last.fm, Deezer, Bandcamp, iTunes (apagado) | Odesli para enlaces (N0.17) |
| criticas | Wikipedia «Album ratings» | Metacritic (solo lista) |
| clasificar | alias de la taxonomía + mapeo de etiquetas | — |
| mapear | regla de palabras, Wikidata, Claude (apagado) | — |
| artistas | MusicBrainz, ListenBrainz | — |
| portadas | Cover Art Archive | Deezer, iTunes (apagado), reseñas |
| web | generador propio | — |
| validar / auditoria | comprobaciones propias, Playwright, axe, Lighthouse | — |
