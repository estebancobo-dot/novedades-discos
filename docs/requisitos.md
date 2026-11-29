# Requisitos: trazabilidad, validación y base del diseño

Cada cosa que se ha pedido en la conversación, dónde está hecha, cómo se ha comprobado y en qué
estado está. **Estado:** ✅ hecho y comprobado · 🟡 hecho, falta validarlo con todos los datos o en
producción · ⏳ en curso · ⛔ no se puede (motivo) · ⬜ pendiente.
Actualizado el 27-nov-2026.

## 1. Alcance y objetivo

| # | Requisito | Dónde | Cómo se ha comprobado | Estado |
|---|---|---|---|---|
| 1 | Web de novedades de country/americana/folk y hard rock/AOR | `site/`, `scraper/` | Revisión con 1.267 discos reales, prueba de navegador | ✅ |
| 2 | Solo discos en inglés | `config.yaml` → `idiomas_permitidos`; idioma de MusicBrainz | Descartes "idioma X" en el informe. Si MusicBrainz no sabe el idioma, se mantiene y la ficha dice "Idioma sin verificar" | 🟡 un % de discos queda sin idioma verificado |
| 3 | "Mejor que el mercado" frente a AOTY (más discos, antes, subgénero correcto) y decirlo si no se logra | `docs/informe.md` | AOTY bloquea a todo lector automático (Cloudflare); el informe lo dice y compara con cada fuente por separado, mide "antes" y el acuerdo de subgénero con la prensa | ⛔ frente a AOTY · ✅ frente a cada fuente |
| 4 | Descartar EP | reglas de `config.yaml`, Deezer, MusicBrainz, nº de pistas | Prueba de extremo a extremo + descartes reales en el informe | ✅ |
| 5 | Descartar reediciones / remasters | regla `reedicion` | Prueba de extremo a extremo | ✅ |
| 6 | Todo 2026 (enero–diciembre) además de los 5 últimos meses | `ventana.anios_completos` | Recogida completa | ⏳ |
| 7 | "Lo mejor de cada año" | `scraper/web.py`, vista en la web, listas anuales | Prueba de navegador; con 2025 por listas | 🟡 falta con todo 2026 |

## 2. Taxonomía y clasificación

| # | Requisito | Dónde | Cómo se ha comprobado | Estado |
|---|---|---|---|---|
| 8 | Taxonomía cerrada del usuario con alias | `data/taxonomia.yaml` | Prueba de coherencia (ids únicos, familias existentes) | ✅ |
| 9 | Familias "en foco" de agenda-conciertos (rock y metal, punk y garage, indie y pop-rock, blues, synthwave y dark wave, cantautores; americana = country; "sin clasificar" como filtro) | `taxonomia.yaml`, filtro "Sin subgénero" | Clasificación de los 5 meses y web | 🟡 falta con todo 2026 |
| 10 | Etiqueta nueva → LLM **una sola vez** → `mapeo_etiquetas.csv` | `scraper/mapear.py` (Wikidata), `scraper/etiquetas_llm.py` (Claude con plan Pro), sesión | Pruebas (ids inventados rechazados, solo pendientes, una vez) | ✅ |
| 11 | Nunca crear subgéneros; proponerlos en el informe | notas "propuesta:" → informe | Pruebas | ✅ |
| 12 | LLM solo con el plan Pro, sin pagar API | API de pago desactivada; Action con `CLAUDE_CODE_OAUTH_TOKEN` | Pruebas con cliente falso | 🟡 la Action con token no se ha ejecutado aún (requiere `main` y el token) |
| 13 | Clasificación correcta | reglas, alias, mapeo, pesos por origen | Acuerdo con el género que da la prensa, en el informe | 🟡 no hay un conjunto de referencia revisado a mano (ver §6) |

## 3. Fuentes

| # | Requisito | Dónde | Cómo se ha comprobado | Estado |
|---|---|---|---|---|
| 14 | Verificar cada fuente propuesta | `docs/fuentes.md` | Cada una probada con el robot real (`scraper.probar`) | ✅ |
| 15 | 5 fuentes extra por familia | `docs/fuentes.md` §5–6 | Probadas | ✅ |
| 16 | Usar **todas** las fuentes posibles | ≈70 en `fuentes.yaml` + radares + listas | Búsquedas sucesivas documentadas con lo usado y lo descartado | 🟡 nunca puede darse por cerrado: hay que seguir buscando |
| 17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | `config.yaml` | Prueba que falla si se bajan; prueba de ritmo con hilos | ✅ |
| 18 | Captcha o bloqueo: no saltarlo, avisar | `scraper/http.py` | Pruebas (Cloudflare, 403, 429 persistente); en el informe y en el resumen de la Action | ✅ |
| 19 | Respetar `robots.txt` | `scraper/http.py` | Prueba de lectura prohibida; fuentes descartadas por ello | ✅ |
| 20 | No inventar datos ni fuentes | todo dato lleva su fuente y enlace | Revisión; la ficha enseña "Aparece en" con enlaces | ✅ |
| 21 | Extensible sin código: nuevas fuentes solo con configuración | `fuentes.yaml`, macros, lectores genéricos | Prueba que valida toda la configuración | ✅ |
| 22 | Wikipedia "List of 2026 albums" | fuente `wikipedia` | Recogida real | ✅ |
| 23 | Usar los repositorios compartidos (agenda-conciertos, radar de MusicBrainz, Deezer, UI de roberto-cabal…) | taxonomía importada, `scraper/radar.py`, enlaces de escucha | Recogida y web | ✅ |
| 24 | Year End Lists; evaluar Musicboard, MusicTaste, Shfl, New Music Tracker | listas anuales; `docs/fuentes.md` | Probadas; descartes con motivo | ✅ |
| 25 | Spotify, Tidal | — | Spotify requiere Premium para la API útil; no se usa | ⛔ |

## 4. Datos por disco

| # | Requisito | Dónde | Cómo se ha comprobado | Estado |
|---|---|---|---|---|
| 26 | Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, tipo, fuentes, reseñas (web + nota), enlaces | `data/discos.json`, esquema validado | Prueba de formato + **cobertura medida en el informe** (§ Calidad de los datos): portada 83 %, pistas 83 %, sello 63 %, idioma verificado 52 % (datos de 5 meses) | ✅ campos · 🟡 sello e idioma con cobertura baja |

## 5. Web

| # | Requisito | Dónde | Cómo se ha comprobado | Estado |
|---|---|---|---|---|
| 27 | Cuadrícula de portadas por semanas, lo más reciente arriba | `site/app.js` | Prueba de navegador | ✅ |
| 28 | Ficha del disco | `site/app.js` | Prueba de navegador | ✅ |
| 29 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello, búsqueda | `site/app.js` | Prueba de navegador: familia, búsqueda, fechas, sello, limpiar | ✅ |
| 30 | Pensada para móvil | CSS móvil primero | Prueba en móvil emulado: sin desbordes, botones con nombre | ✅ |
| 31 | Estática en GitHub Pages | `site/`, Action `publicar` | — | ⬜ falta pasar a `main` y activar Pages (usuario) |
| 32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS, app instalable, meses, destacados, Deezer, Qobuz, calendario de salidas…) | `docs/ux.md` | Prueba de navegador | ✅ |
| 33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | `docs/ux.md` §5 | Bloquean a los robots | ⬜ necesita el navegador del usuario |

## 6. Proceso, robustez y automatización

| # | Requisito | Dónde | Cómo se ha comprobado | Estado |
|---|---|---|---|---|
| 34 | Plan corto y OK antes de programar; un commit por fase | historial de git | — | ✅ |
| 35 | Action semanal | `.github/workflows/semanal.yml` | YAML validado | 🟡 no se ha ejecutado: solo corre en `main` |
| 36 | Todo automático, sin sesión ni gasto | Action + Wikidata + Claude con plan Pro | — | 🟡 igual que 35 |
| 37 | Persistencia, tolerancia a fallos, reanudar | `scraper/pipeline.py`, lecturas guardadas, escrituras atómicas | Pruebas de reanudación y de extremo a extremo | ✅ |
| 38 | Escenarios nominales, de borde, esquina y error | `tests/` (110 de Python + 47 comprobaciones de navegador), cobertura 72 % con mínimo exigido del 70 % | Se ejecutan en GitHub en cada envío | ✅ |
| 39 | Rendimiento | índice ligero + fichas por mes; menos elementos al abrir; portadas con prioridad y precarga; sitio reservado (sin saltos) | Lighthouse móvil (4G lenta simulada, servidor con compresión como GitHub Pages): **rendimiento 83–87** (antes 56), accesibilidad 100, buenas prácticas 96, SEO 100; bloqueo 60–150 ms (antes 900), desplazamiento 0,006 (antes 0,87) | 🟡 objetivo 90 no alcanzado aquí: la primera portada tarda ~4,5 s, sobre todo por los servidores de portadas (Cover Art Archive encadena redirecciones) a través del proxy de esta sesión |
| 40 | Secretos fuera del chat y del código | secretos del repositorio | Revisión | ✅ |
| 41 | Solo discos: nada de titulares de noticia (estrenos de canciones, fichajes, anuncios) | `reglas.no_es_disco` en la recogida | `titulos_de_noticia` (semanal) | ✅ 29-nov |

## 6 bis. Revisión mensaje a mensaje (los 48 mensajes de la conversación, leídos del registro completo el 27-nov)

Lo que faltaba en las tablas anteriores o no estaba documentado:

| Mensaje | Petición | Dónde / qué se hizo | Estado |
|---|---|---|---|
| 1 | El informe debe dar: discos por familia y subgénero, % con subgénero, % en Bandcamp, discos que solo están en una fuente, comparación con la página de géneros de AOTY o decir que no se puede | `docs/informe.md` (secciones Resumen, Mercado, Por familia y subgénero) | ✅ con 5 meses · 🟡 falta con todo 2026 |
| 1 | Subgéneros "frontera" (country-blues, southern-gospel, heartland-rock; melodic-metal, power-metal, soft-rock): se etiquetan pero no son el foco | `frontera: true` en la taxonomía; una fuente mixta no admite un disco solo con fronteras | ✅ |
| 1 | Un disco puede tener varios subgéneros | hasta 4 (`max_subgeneros`) | ✅ |
| 1 | Fuentes concretas de prensa, listados y sellos | `docs/fuentes.md`: cada una con su estado. Descartadas con motivo: Country Universe (0 discos), Rounder y Thirty Tigers (sin página de novedades), Yep Roc (parada), Free Dirt (error de conexión), HNE (no responde) | ✅ |
| 2 | Preguntas y explicaciones no técnicas | Forma de comunicar | ✅ (a mejorar siempre) |
| 3, 45 | Sin clave de API; solo plan Pro; no gastar dinero | API de pago desactivada; LLM con Claude Code y el plan Pro | ✅ |
| 6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY | Pause & Play y Bandcamp Daily ✅ en uso; Hello Weimar Republic: recomienda canciones, no discos; Metacritic, AllMusic y AOTY bloquean al robot (sus listas de fin de año entran por Year End Lists) | ✅ evaluadas |
| 8 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify (robbyrussell, PaulMcInnis, dttncl, MusicReleases) | Revisados en `docs/fuentes.md` (los de Spotify necesitan Premium o cuenta) | ✅ · dttncl y el topic "allmusic" no estaban anotados: añadidos aquí (dttncl usa la API de Spotify; el topic agrupa scrapers de AllMusic, que hoy bloquea) |
| 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia Commons | Todas salvo ReccoBeats (desactualizado) y Wikimedia Commons (fotos de artistas; la web usa portadas, no fotos) | ✅ |
| 10 | Pruebas de concepto saltándose Cloudflare | No se hace: contradice la regla del mensaje 1 ("no intentes saltártelo") | ⛔ por regla del propio usuario |
| 13, 14 | Ampliaciones 0, 1 y 2, con la 2 al final | Hechas en ese orden | 🟡 falta con todo 2026 |
| 15–21, 26, 30, 48 | Estudio de AOTY, RYM, Metacritic y AllMusic (qué ofrecen) | Robot y lector alternativo: AOTY, RYM y AllMusic responden 403; Metacritic deja leer su lista de novedades (no la ficha). Se completa con fuentes descriptivas (Wikipedia, apps, el proyecto albumoftheyearapi) | ⏳ |
| 22–23 | Repos de la búsqueda en GitHub (capturas) | `docs/fuentes.md` | ✅ |
| 24 | ¿Tidal tiene API gratis? | No se ha podido confirmar si el acceso de desarrollador es gratuito: las fuentes encontradas son de terceros (catálogos de APIs y proyectos que usan su API privada, contra sus condiciones). Tampoco aportaría novedades por género que no den MusicBrainz y Deezer. No se usa | 🟡 sin confirmar las condiciones de acceso |
| 27–28 | Secretos LASTFM_KEY y DISCOGS_TOKEN | Añadidos por el usuario; la Action los usa | ✅ (se verá en la primera ejecución en `main`) |
| 29, 32 | Autonomía, sin cerrar tareas a la ligera, todas las fuentes posibles | Tareas solo cerradas con validación; búsqueda de fuentes continua | 🟡 continuo |
| 42 | New Music Tracker | Evaluado: datos de MusicBrainz y su `robots.txt` prohíbe los filtros; ideas tomadas (calendario, Qobuz) | ✅ |
| 43, 47, 48 | Estado del arte en cada capa y si se va a cambiar la app | Ver §7 y `docs/estado-del-arte.md` | ⏳ |

## 7. En qué se basa el diseño, capa por capa (y qué falta contrastar)

| Capa | Decisión | Referencias en que se basa | Qué no está contrastado todavía |
|---|---|---|---|
| Arquitectura | *git scraping* + web estática + GitHub Actions | Patrón de Simon Willison (*git scraping*), JAMstack; proyectos revisados que hacen lo mismo (radar de novedades de Thrasher2020, new-albums de roberto-cabal) | Alternativa con base de datos (SQLite) solo justificada por volumen; no medida |
| Lectura de webs | RSS/HTML con patrones en configuración; APIs oficiales | `robots.txt` (RFC 9309), límites publicados de MusicBrainz, Deezer, iTunes, Discogs, Wikidata | No se usan navegadores automatizados para leer webs con JavaScript (decisión: no saltar protecciones) |
| Identificación de discos | Normalización + similitud + ids de MusicBrainz + consolidación (`scraper/consolidar.py`) | Recomendaciones de MusicBrainz (release groups) | Medido: había 15 duplicados sin unir y 47 lanzamientos que no eran discos nuevos (recopilatorios, bandas sonoras, deluxe); corregidos y revisados uno a uno. El informe lista cada semana las parejas dudosas |
| Clasificación | Reglas + alias + base de conocimiento (Wikidata) + LLM con salida estructurada y validada | Enfoque híbrido habitual: determinista primero, LLM restringido a una lista cerrada | **No hay conjunto de referencia** revisado a mano para medir aciertos; solo el acuerdo con la prensa |
| Datos | JSON versionado, esquema validado en las pruebas | JSON Schema | Cobertura por campo no medida en el informe |
| Orquestación | Fases como procesos, estado persistente, reanudación diaria | Patrones de *checkpointing* de los ETL | Sin alertas propias además del correo de GitHub |
| Web | JavaScript sin framework, PWA, carga diferida, URL como estado | Guías de Google (web.dev) de PWA y Core Web Vitals; WCAG 2.1 AA; patrones de AOTY/RYM vistos en el estudio | Accesibilidad: axe (WCAG 2.1 A/AA) en cada envío, 0 infracciones; Lighthouse accesibilidad 100. Rendimiento: Lighthouse móvil 83–87 (objetivo 90) |
| Pruebas | pytest + Playwright + axe en CI | Pirámide de pruebas: unitarias, integración, extremo a extremo | Cobertura 72 % (mínimo 70 % en CI); lo menos cubierto: radar de Deezer y etiquetas extra de Wikidata/Discogs/Last.fm |
| Seguridad | Secretos de GitHub, sin claves en código, LLM solo escribe un archivo validado, versiones fijas, Dependabot | Guía de seguridad de la Action de Claude Code | Sin cabeceras de seguridad propias (GitHub Pages no las permite) |
| IA | Claude con el plan Pro vía Claude Code; Wikidata como base gratuita | Documentación oficial de la Action de Claude Code | La Action con token no se ha ejecutado |

**Conclusión honesta:** no está "validado al 100%". Están hechos y probados los requisitos marcados
con ✅. Los 🟡 dependen de terminar la recogida de todo 2026 o de pasar a `main`. Los ⬜ necesitan
una acción tuya. Y la última columna de §7 es lo que falta para poder decir con datos que cada capa
está al nivel de lo mejor que existe: medir aciertos de clasificación y de unión de duplicados,
y auditar el rendimiento con Lighthouse. Accesibilidad, cobertura de pruebas y dependencias ya están cubiertas (27-nov).
