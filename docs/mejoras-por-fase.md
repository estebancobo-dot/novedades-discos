# Mejoras por fase: opciones gratuitas y estado (8-dic-2026)

Respuesta a: «¿has visto las mejoras fase por fase y usado todas las opciones (modelos de IA ya entrenados, frameworks, proyectos de GitHub, APIs y webs gratuitas)?».
**Hasta hoy no estaba hecho fase por fase.** Aquí está hecho, con una regla: *medido* = hay cifra en `docs/auditoria-carga.md` o `docs/alternativas-por-fase.md`; *candidato* = idea localizada, **sin medir** (no se adopta hasta medirla). Cada candidato es un paso de la tarea **N0.23**.

| # | Fase | Hoy usa | Ya aprovechado / medido | Candidatos gratuitos (sin medir) | Mejora concreta |
|---|---|---|---|---|---|
| 1 | recoger | 78 fuentes + radares MusicBrainz, Deezer, ListenBrainz | Radar ListenBrainz y etiquetas MB (código listo); semana 20-27 nov: 40 de 1.318 álbumes eran de nuestros géneros y 2 estaban | **Volcado completo de MusicBrainz** (libre, alcanzable), volcados de Discogs, listas mensuales de Wikipedia (≈1.062 discos 2025 con artículo), Bandcamp New & Notable, Scrapy/feedparser/trafilatura para lectores | Medir cobertura tras la carga (N0.20); volcado MB para saber cuántos discos hay por mes (N0.23-a) |
| 2 | enriquecer | MB, Wikidata, Deezer; Discogs y Last.fm sin credenciales | **Géneros de Deezer** (39 de 40 los tenían); alternativas de texto medidas y descartadas (MiniLM 48-65 %, rapidfuzz 77 %) | Token Discogs (gratis, lo crea el usuario), clave Last.fm (gratis), TheAudioDB y fanart.tv (claves gratis), **modelos de audio** Essentia/Discogs-EffNet sobre la muestra de 30 s de Deezer (clasifica género sin etiquetas) | **TheAudioDB (clave pública 123) medido 8-dic: género del artista en 14 de 40 discos sin etiquetas (35 %), a nivel de subgénero: Death Metal, Progressive Rock, Hard Rock…; por disco 0 de 40. Ya integrado** (máx. 1.200 consultas por carga). Medir el efecto de Deezer y TheAudioDB en la próxima carga; probar EffNet en 100 discos sin etiquetas (N0.23-b) |
| 3 | criticas | Tabla de notas de Wikipedia | 98,3 % de acuerdo con Wikipedia | Metacritic por género, Sputnikmusic, listas anuales (yearendlists, 2023-24), modelos de sentimiento de HuggingFace para convertir texto de reseña en nota | Buscar listas 2023/2024 (N0.7); sentimiento: medir contra notas reales (N0.23-c) |
| 4 | clasificar | Alias + mapeo + regla de palabras | Regla de palabras 88 % precisión / 56 % cobertura; 29 casos borde en pruebas | Clasificación sin ejemplos con modelos NLI (bart-mnli), Discogs-EffNet | Medir NLI contra las 479 etiquetas con subgénero (N0.23-d); ya medidos MiniLM y rapidfuzz: peores |
| 5 | mapear | Wikidata, regla de palabras (sin Claude) | 2.630 etiquetas pendientes | Modelo NLI del punto 4; Wikipedia/DBpedia para el género de cada etiqueta | Igual que 4 |
| 6 | clasificar_2 | Repite 4 | — | — | — |
| 7 | artistas | MusicBrainz, ListenBrainz | Fama de artista (96,8 % famosos presentes) | Wikidata (miembros, años), Wikipedia infobox, TheAudioDB | N4.12 (ficha de artista) |
| 8 | informe | Texto generado | — | — | — |
| 9 | portadas | Cover Art Archive, Deezer | N0.15 corregido (474 portadas) | fanart.tv, TheAudioDB, Wikimedia Commons | 428 sin MBID: probar TheAudioDB/Deezer artista (N3.4) |
| 10 | web | JavaScript propio, PWA | Pruebas de navegador, axe, Lighthouse | — (se rehace con N9) | N9.1 la semana que viene |
| 11 | referencias | Metacritic (lista) | 96,8 % famosos presentes | Wikipedia listas por mes/año, AOTY (bloquea: no), Sputnik | Comparar contra el volcado MB (N0.23-a) |
| 12 | validar | Comprobaciones propias | 220 de 233 requisitos | pandera/pydantic para validar el esquema de los JSON | Evaluar solo si falla algo que hoy no se detecte |
| 13 | auditoria | Cruce petición ↔ prueba | `peticiones_registradas` | — | — |

**Persistencia y tolerancia a fallos (pregunta anterior):** hoy JSON en git, fases reanudables (`estado_pipeline.json`), commit tras cada fase, corte a las 320 min y cola de GitHub. Candidatos: SQLite/DuckDB para consultas sobre 20.000+ discos. No hay fallo medido que lo pida; se evalúa si una consulta tarda o un fichero se corrompe.

**Lo que NO se usará:** nada de pago, nada que salte captchas o Cloudflare (AOTY, RYM, AllMusic, Under the Radar), Claude solo si el usuario pone el token (no lo hará).

## Tidal: cómo probarlo y qué opciones hay
- **Hoy:** enlace directo en 3.716 de 10.185 discos (36 %); en el resto se abre una búsqueda web, que no abre la app. Odesli ya no ofrece API sin clave (401 el 8-dic).
- **Prueba hecha para ti:** `…/novedades-discos/prueba-tidal.html` (aparece al publicarse esta rama). Siete enlaces con las variantes posibles: `tidal.com/album/ID`, `tidal.com/browse/album/ID`, `tidal://album/ID`, la búsqueda actual, `listen.tidal.com/search`, `tidal://search/…` y `song.link` con el enlace de Deezer. Dime cuáles abren la app y la web usará esos.
- **Otras opciones:** (a) `song.link/<enlace de Deezer>` para los 5.244 discos con Deezer y sin Tidal (página gratuita, no API); (b) API oficial de Tidal con clave de desarrollador gratuita (la crearía el usuario) para buscar el id exacto.
