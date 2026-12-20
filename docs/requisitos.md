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
| 14 | Verificar cada fuente propuesta | `docs/fuentes-y-generos.md` | Cada una probada con el robot real (`scraper.probar`) | ✅ |
| 15 | 5 fuentes extra por familia | `docs/fuentes-y-generos.md` §5–6 | Probadas | ✅ |
| 16 | Usar **todas** las fuentes posibles | ≈70 en `fuentes.yaml` + radares + listas | Búsquedas sucesivas documentadas con lo usado y lo descartado | 🟡 nunca puede darse por cerrado: hay que seguir buscando |
| 17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | `config.yaml` | Prueba que falla si se bajan; prueba de ritmo con hilos | ✅ |
| 18 | Captcha o bloqueo: no saltarlo, avisar | `scraper/http.py` | Pruebas (Cloudflare, 403, 429 persistente); en el informe y en el resumen de la Action | ✅ |
| 19 | Respetar `robots.txt` | `scraper/http.py` | Prueba de lectura prohibida; fuentes descartadas por ello | ✅ |
| 20 | No inventar datos ni fuentes | todo dato lleva su fuente y enlace | Revisión; la ficha enseña "Aparece en" con enlaces | ✅ |
| 21 | Extensible sin código: nuevas fuentes solo con configuración | `fuentes.yaml`, macros, lectores genéricos | Prueba que valida toda la configuración | ✅ |
| 22 | Wikipedia "List of 2026 albums" | fuente `wikipedia` | Recogida real | ✅ |
| 23 | Usar los repositorios compartidos (agenda-conciertos, radar de MusicBrainz, Deezer, UI de roberto-cabal…) | taxonomía importada, `scraper/radar.py`, enlaces de escucha | Recogida y web | ✅ |
| 24 | Year End Lists; evaluar Musicboard, MusicTaste, Shfl, New Music Tracker | listas anuales; `docs/fuentes-y-generos.md` | Probadas; descartes con motivo | ✅ |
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
| 32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS, app instalable, meses, destacados, Deezer, Qobuz, calendario de salidas…) | `docs/web.md` | Prueba de navegador | ✅ |
| 33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | `docs/web.md` §5 | Su web da el desafío anti-bots de Cloudflare (403); de `robots.txt` no consta | ⬜ necesita el navegador del usuario |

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
| 1 | Fuentes concretas de prensa, listados y sellos | `docs/fuentes-y-generos.md`: cada una con su estado. Descartadas con motivo: Country Universe (0 discos), Rounder y Thirty Tigers (sin página de novedades), Yep Roc (parada), Free Dirt (error de conexión), HNE (no responde) | ✅ |
| 2 | Preguntas y explicaciones no técnicas | Forma de comunicar | ✅ (a mejorar siempre) |
| 3, 45 | Sin clave de API; solo plan Pro; no gastar dinero | API de pago desactivada; LLM con Claude Code y el plan Pro | ✅ |
| 6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY | Pause & Play y Bandcamp Daily ✅ en uso; Hello Weimar Republic: recomienda canciones, no discos; Metacritic, AllMusic y AOTY dan el desafío anti-bots de Cloudflare (403; de `robots.txt` no consta) (sus listas de fin de año entran por Year End Lists) | ✅ evaluadas |
| 8 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify (robbyrussell, PaulMcInnis, dttncl, MusicReleases) | Revisados en `docs/fuentes-y-generos.md` (los de Spotify necesitan Premium o cuenta) | ✅ · dttncl y el topic "allmusic" no estaban anotados: añadidos aquí (dttncl usa la API de Spotify; el topic agrupa scrapers de AllMusic, que hoy bloquea) |
| 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia Commons | Todas salvo ReccoBeats (desactualizado) y Wikimedia Commons (fotos de artistas; la web usa portadas, no fotos) | ✅ |
| 10 | Pruebas de concepto saltándose Cloudflare | No se hace: contradice la regla del mensaje 1 ("no intentes saltártelo") | ⛔ por regla del propio usuario |
| 13, 14 | Ampliaciones 0, 1 y 2, con la 2 al final | Hechas en ese orden | 🟡 falta con todo 2026 |
| 15–21, 26, 30, 48 | Estudio de AOTY, RYM, Metacritic y AllMusic (qué ofrecen) | Robot y lector alternativo: AOTY, RYM y AllMusic responden 403; Metacritic deja leer su lista de novedades (no la ficha). Se completa con fuentes descriptivas (Wikipedia, apps, el proyecto albumoftheyearapi) | ⏳ |
| 22–23 | Repos de la búsqueda en GitHub (capturas) | `docs/fuentes-y-generos.md` | ✅ |
| 24 | ¿Tidal tiene API gratis? | No se ha podido confirmar si el acceso de desarrollador es gratuito: las fuentes encontradas son de terceros (catálogos de APIs y proyectos que usan su API privada, contra sus condiciones). Tampoco aportaría novedades por género que no den MusicBrainz y Deezer. No se usa | 🟡 sin confirmar las condiciones de acceso |
| 27–28 | Secretos LASTFM_KEY y DISCOGS_TOKEN | Añadidos por el usuario; la Action los usa | ✅ (se verá en la primera ejecución en `main`) |
| 29, 32 | Autonomía, sin cerrar tareas a la ligera, todas las fuentes posibles | Tareas solo cerradas con validación; búsqueda de fuentes continua | 🟡 continuo |
| 42 | New Music Tracker | Evaluado: datos de MusicBrainz y su `robots.txt` prohíbe los filtros; ideas tomadas (calendario, Qobuz) | ✅ |
| 43, 47, 48 | Estado del arte en cada capa y si se va a cambiar la app | Ver §7 y `docs/arquitectura.md` | ⏳ |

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


---

<!-- fundido desde docs/requisitos.md el 13-dic-2026 -->
## Requisitos de la web y plan de rediseño

28-nov-2026. Este documento nace de la crítica del usuario a la web publicada ("sin carátulas, sin reseñas
integradas, puntuaciones poco claras, artistas poco claros, confusa, nada profesional, parece la web de
conciertos"). La crítica es correcta: la web pasaba las pruebas técnicas, pero **nunca se validó visualmente
ni se comparó con las webs de referencia**. Los requisitos de datos y fuentes siguen en `docs/requisitos.md`;
aquí van los de la web.

Estado: ✅ hecho · 🟡 a medias · ❌ falta. Prioridad: **P1** imprescindible para que la web sirva,
**P2** la hace buena, **P3** extra.

### Qué se ha revisado y cómo

Estudio completo, con capturas y fuentes: `docs/estado-del-arte/README.md` (repetible con `node estudio/capturar.mjs`).


| Web | Cómo | Qué se vio |
|---|---|---|
| **New Music Tracker** | Navegador real en móvil, 10 tipos de página | Portada (Esta semana, Destacados, Populares, Recientes), Novedades con filtros, Destacados, picks de usuarios, página de disco, página de artista, géneros, búsqueda, "About" entero |
| Pitchfork | Navegador real en móvil | Lista de reseñas: portada grande, género, título en letra con remate, nota |
| Musicboard | Navegador real | Solo la portada (lo demás es app con cuenta) |
| AOTY, Metacritic (música), RYM, AllMusic | **Bloquean** a cualquier navegador automático (Cloudflare) | Lo que se sabe por su documentación pública y por Wikipedia: nota media de la crítica con color, nº de reseñas, nota de usuarios, listas por año. Revisarlas a fondo necesita el navegador del usuario (tarea F1 del plan) |

Lo que tienen en común las buenas: **la portada manda, el título y el artista se leen al primer vistazo, la
nota se ve sin abrir nada y no hay ruido**.

### 1. Portada (lo primero que se ve)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| A1 | Abrir en **"Esta semana"** (de viernes a jueves) con discos ya publicados | NMT | ❌ abre con "Próximamente" | P1 | **Cargar un año entero** (p. ej. 2025) cambiando solo la configuración | `ventana.anios_completos: [2025, 2026]` en `data/config.yaml` y ejecutar la Action en modo "completa". Wikipedia y Loudwire ya van **por plantilla desde el primer año de la ventana** (`desde: ventana`), igual que el radar de MusicBrainz y Deezer, las listas de fin de año y los archivos paginados. Quedan 5 artículos sueltos (radares de Saving Country Music y 4 listas con la fecha en la dirección): su dirección de cada año se añade en `data/fuentes.yaml`, con el motivo anotado (`anio_escrito`). Las fuentes que solo publican RSS no llegan tan atrás: la cobertura de 2025 será menor y se medirá por mes | 🟡 casi |
| A2 | Secciones: Esta semana · Destacados (mejor nota / más reseñas) · Recientes · Próximos | NMT | ❌ | P1 |
| A3 | Cada sección con "ver todo ›" | NMT | ✅ | P2 |
| A4 | Próximos lanzamientos aparte, en lista compacta por fecha (sin cuadros grandes) | NMT | ❌ | P1 |
| A5 | Sin cuadros de colores con el nombre: si no hay portada, un marcador neutro discreto | NMT, Pitchfork | ❌ | P1 |
| A6 | Cabecera limpia: nombre, buscar, menú; la fila de meses dentro de Filtros | NMT | 🟡 | P1 |
| A7 | "Semana del 27 de noviembre · 137 discos" visible | NMT | 🟡 | P2 |
| A8 | Identidad propia: nombre, logo y estilo que no recuerden a la web de conciertos | usuario | ✅ Cara A / Side A | P1 |
| A9 | "Mejores notas recientes": lista corta con nota, artista y medio | ADM | ❌ | P1 |
| A10 | "Discos a seguir": portada + una frase de una reseña con su nota y medio | ADM | ✅ | P2 |
| A11 | Sin publicidad ni rastreo | NMT (Metacritic y ADM llenan la página de anuncios) | ✅ | — |

### 2. Tarjeta de disco

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| B1 | Portada real, cuadrada, protagonista | NMT, Pitchfork | 🟡 79 % de los publicados la tienen; no se ve en la primera pantalla | P1 |
| B2 | **Título del disco** (letra con remate) y **artista** debajo, sin repetir el nombre | NMT, Pitchfork | ❌ hoy el artista sale dos veces | P1 |
| B3 | Fecha · estilo en una línea | NMT | 🟡 | P1 |
| B4 | **Nota visible** tipo Metacritic: cuadro de color (verde ≥ 8, amarillo 6–7,9, rojo < 6) + nº de reseñas | Metacritic, AOTY | ❌ | P1 |
| B5 | Indicador de interés (nº de reseñas/fuentes) en puntos, como la popularidad de NMT | NMT | ✅ | P2 |
| B6 | Marca de tipo cuando no es estudio (Directo, Recopilatorio) | NMT | ✅ 29-nov (marca «Directo» en la tarjeta) | P3 |
| B7 | Guardar con un toque | NMT | ✅ | — |

### 3. Página del disco

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| C1 | Página propia que se puede compartir (hoy es una ventana con `#id`) | NMT | ✅ página propia `d/<id>.html` con vista previa | P2 |
| C2 | Migas: Artista / Disco | NMT | ✅ | P2 |
| C3 | Cabecera: portada + **título grande** + "de **Artista**" enlazado + tipo · fecha · sello | NMT | ✅ | P1 |
| C4 | **Nota media grande** + "según N reseñas" | Metacritic, AOTY | ✅ | P1 |
| C5 | **"Qué dice la crítica"**: medio, nota, fecha, primera frase, "leer reseña" | Metacritic, AOTY | ✅ | P1 |
| C6 | Acciones: Escuchar luego · Escuchado · Favorito | NMT | ✅ y Mi lista por estados | P2 |
| C7 | Géneros y estilos como etiquetas que filtran | NMT | ✅ los géneros de la ficha filtran | P2 |
| C8 | Escuchar en Qobuz, TIDAL, Apple Music, Spotify, Deezer, Bandcamp, YouTube | NMT | ✅ | — |
| C9 | Comprar en Bandcamp / Qobuz | NMT | ✅ 29-nov (apartado «Comprar» en la ficha: Bandcamp y Qobuz) | P3 |
| C10 | Lista de canciones con duración | NMT | ✅ desde Deezer (85 % de los discos) | P2 |
| C11 | "Más de este artista" con portadas | NMT | ✅ con portadas | P2 |
| C12 | Parecidos | — | ✅ | — |
| C13 | En qué listas de fin de año aparece | AOTY | ✅ | P2 |
| C14 | Dónde lo vimos (fuentes) y enlace a MusicBrainz | NMT | ✅ | — |
| C15 | Nota con palabra: "Muy favorable / Favorable / Dividida / Desfavorable" + "según N reseñas" | Metacritic | ✅ | P1 |
| C16 | Barra de reseñas positivas / mixtas / negativas con su número | Metacritic | ✅ (desde 3 reseñas con nota) | P1 |
| C17 | Filtrar las reseñas: todas, positivas, mixtas, negativas | Metacritic | ✅ | P2 |
| C18 | Cada reseña como tarjeta: fecha, nota en cuadro de color, medio, frase, "reseña completa ↗" | Metacritic, ADM | ✅ | P1 |
| C19 | Resumen del disco en 1–2 frases | Metacritic, AllMusic | ✅ 1–2 frases (comprobado) | P2 |
| C20 | Estados de ánimo y temas | AllMusic | ⛔ descartado (usuario, 29-nov): solo 55 de 3.982 discos (1,4 %) traen etiquetas de ánimo en las fuentes gratuitas | P3 |

### 4. Página de artista

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| D1 | Página del artista con sus discos | NMT | ✅ 29-nov (`?artista=`; desde la ficha y las sugerencias) | P2 |
| D2 | Origen ("de Nashville, EE. UU.") | NMT | ❌ | P3 |
| D3 | Discografía: álbumes, EP, directos | NMT | ❌ | P3 |
| D4 | Seguir al artista → sus novedades arriba en la portada | NMT | ✅ 29-nov («De los artistas que sigues», arriba en la portada) | P2 |

### 5. Descubrir (listado completo)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| E1 | Periodo: esta semana · 30 días · 90 días · año | NMT | ✅ atajos en Filtros | P1 |
| E2 | Familia (chips) y subgénero dentro | NMT | ✅ | — |
| E3 | Orden: más nuevos · mejor nota · más reseñados | NMT, Metacritic | ✅ | — |
| E4 | País del artista | NMT | ❌ | P3 |
| E5 | "Solo mis artistas" | NMT | ✅ 29-nov (Filtros → «Solo de mis artistas», `?mis=1`) | P2 |
| E6 | Contador de resultados y "cargar más" | NMT | ✅ | — |
| E7 | Búsqueda por artista, disco o sello | NMT | ✅ | — |
| E8 | Vista de galería y de lista compacta | RYM | ✅ | — |
| E9 | Tabla de todos los lanzamientos, ordenable por artista, disco, sello, género y nota | AllMusic | ✅ vista Tabla | P2 |
| E10 | Agrupar por día con una línea de tiempo para saltar de fecha | ListenBrainz | ✅ 29-nov (periodos de hasta 31 días por día, línea de tiempo para saltar) | P3 |

### 6. Lo mejor

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| F1 | Lo mejor del año: **lista numerada** con portada, nota, nº de reseñas | AOTY | ✅ lista numerada con portada, nota, nº de reseñas y listas | P1 |
| F2 | Por familia | AOTY | ✅ | — |
| F3 | Lo mejor del mes y de la semana | NMT (picks de semana/mes) | ✅ selector año / mes / semana | P2 |
| F4 | Listas de fin de año de la prensa (2019–2025) | — | ✅ | — |
| F5 | Orden ponderado por nº de reseñas (que un disco con 1 reseña no gane) | AOTY | ✅ media bayesiana | — |
| F6 | Opción "un disco por artista" en los rankings | RYM | ✅ 29-nov (casilla «Un disco por artista» en Lo mejor, `?uno=1`) | P3 |
| F7 | "Imprescindibles" del mes (los de mejor nota con un mínimo de reseñas) | AOTY (must-hear) | ✅ etiqueta y sección en la portada (nota ≥ 8 con ≥ 3 reseñas, configurable) | P2 |
| F8 | "Tal día como hoy": discos que cumplen años | AOTY (on this day) | ❌ | P3 |

### 7. Lo personal (sin cuentas: se guarda en el móvil)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| G1 | Escuchar luego | NMT | ✅ ("Mi lista") | — |
| G2 | Escuchados | NMT | ❌ | P2 |
| G3 | Favoritos | NMT | ❌ | P2 |
| G4 | Seguir artistas | NMT | ✅ 29-nov (botón Seguir en la ficha y en la página del artista) | P2 |
| G5 | RSS y calendario | NMT | ✅ | — |

### 8. Diseño

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| I1 | Títulos con letra con remate; datos con letra sin remate | NMT, Pitchfork | ❌ | P1 |
| I2 | Paleta sobria con un color de acento | NMT | ✅ (comprobado: un solo color de acento) | P1 |
| I3 | Jerarquía y espacios: una cosa importante por bloque | NMT | ✅ (comprobado) | P1 |
| I4 | Iconos propios, sin emojis | NMT | ✅ (comprobado en todo el código de la web) | P2 |
| I5 | Escritorio: rejilla de 4–6 columnas; página del disco en dos columnas | NMT | ✅ comprobado (29-nov) | P2 |
| I6 | Modo oscuro | — | ✅ comprobado (29-nov) | — |

### 9. Datos que necesita la web

| ID | Requisito | Fuente gratuita | Estado | Prio |
|---|---|---|---|---|
| J1 | Portadas en el 95 % de los publicados (hoy 79 %) | Deezer, Cover Art Archive, Bandcamp | ✅ 30-nov: 95,0 % (Deezer, Cover Art Archive, Bandcamp, revistas y, desde el 29-nov, Apple) | P1 |
| J2 | Primera frase de cada reseña | el propio RSS de la reseña | ❌ | P1 |
| J3 | Lista de canciones | MusicBrainz | ✅ 85 % | P2 |
| J4 | Origen del artista | MusicBrainz | ❌ | P3 |
| J5 | Popularidad | ListenBrainz (la que usa NMT) | ❌ | P3 |
| J6 | Discografía del artista | MusicBrainz | ❌ | P3 |

### 10. Validación (lo que faltó)

| ID | Requisito | Estado |
|---|---|---|
| K1 | Capturas de cada pantalla en móvil y escritorio en cada ejecución; **cada fase se publica solo si cumple todos sus requisitos** (lo valora la validación automática, no el usuario: `python -m scraper.validar --fase W2`) | ✅ |
| K2 | Pruebas automáticas de contenido: portada en la primera pantalla, título y artista visibles, nota visible si existe, sin cuadros de color | ✅ |
| K3 | Comparación lado a lado con NMT en las mismas pantallas | ❌ |
| K4 | Accesibilidad WCAG 2.1 AA | ✅ |
| K5 | Rendimiento móvil ≥ 90 | 🟡 83–87 |

### 10 bis. Idiomas (pedido el 28-nov-2026)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| L1 | Web en español e inglés, con selector ES / EN en la cabecera | usuario | ✅ | P1 |
| L2 | Idioma inicial el del móvil; se recuerda la elección; enlace con `?lang=en` | NMT, buenas prácticas | ✅ | P1 |
| L3 | Textos en archivos por idioma (`site/i18n/es.json`, `en.json`); añadir otro idioma = un archivo más | buenas prácticas | ✅ | P1 |
| L4 | Familias y grupos de la taxonomía con nombre en los dos idiomas; fechas y números según el idioma | — | ✅ | P1 |
| L5 | Comprobación automática: todos los textos existen en los dos idiomas y no queda texto sin traducir | — | ✅ | P1 |
| L6 | Nombre propio: **Cara A** (en inglés **Side A**) y logo de etiqueta de disco | usuario | ✅ | P1 |

### 11. Procesos (lo que no se ve pero decide si la web es fiable)

| ID | Requisito | Cómo está hoy | Estado | Prio |
|---|---|---|---|---|
| P1 | **Cargar un año entero** (p. ej. 2025) cambiando solo la configuración | `ventana.anios_completos: [2025, 2026]` + ejecutar la Action en modo "completa". Radar de MusicBrainz y Deezer por meses, listas de fin de año y archivos paginados de las fuentes ya funcionan por año; **las listas de Wikipedia están escritas a mano para 2026** (hay que pasarlas a plantilla por año). Las fuentes que solo publican RSS no llegan tan atrás: la cobertura de 2025 será menor y se medirá por mes | 🟡 | P1 |
| P2 | **Recogida semanal** automática | Cada sábado: las ≈70 fuentes (RSS, listas, archivos), radar de MusicBrainz y Deezer de las últimas 3 semanas, MusicBrainz y Bandcamp para completar datos; cada día reanuda si algo quedó a medias; guarda y publica sola | ✅ | — |
| P3 | **Auditoría "¿perdemos discos?"** cada semana | Hoy el informe compara la web con cada fuente por mes, pero **no hay una comprobación contra listas externas completas**. Falta: tomar las listas de referencia (Wikipedia del mes con su columna de género, novedades de Metacritic, radar de MusicBrainz), quedarse con los de nuestros géneros y listar **los que no están y por qué** (descartado con motivo, o nunca visto → fuente que falta) | ❌ | P1 |
| P4 | **Validación automática del procesamiento** | (a) Pruebas de código en cada cambio ✅ (≈175 pruebas y 67 en navegador). (b) Comprobaciones de los datos en cada ejecución (formato, duplicados, fechas en la ventana, cada disco con fuente) 🟡. (c) La muestra revisada a mano como **conjunto de referencia**: en cada ejecución se recalcula el acierto y si baja, aviso ❌. (d) Comparar con la semana anterior: si una fuente o una familia cae de golpe, aviso 🟡 | 🟡 | P1 |
| P5 | **Estudio del estado del arte repetible** | `estudio/referencias.yaml` + `node estudio/capturar.mjs`: capturas y estructura de cada web de referencia (en directo o copia de archivo) | ✅ nuevo | — |
| P7 | Cada disco con sus **pruebas por fuente** (quién lo anunció, cuándo, con qué fecha) y una confianza | ArtistTrackarr | 🟡 hay fuentes y fechas, falta la confianza | P2 |
| P6 | Webs que bloquean (AOTY, RYM, AllMusic) | Desafío anti-bots de Cloudflare (403) a navegadores automáticos (de `robots.txt` no consta); la copia de archivo tampoco llega desde este entorno. No se salta el bloqueo (regla del usuario). Se estudian por su documentación, artículos y el código público que las lee | 🟡 | — |

### 12. Usabilidad y velocidad (revisión del 29-nov-2026)

Encontrado al revisar la web publicada en el móvil y frente al estudio (NMT, Metacritic, AOTY). Fase W8.

| ID | Requisito | Por qué | Estado | Prio |
|---|---|---|---|---|
| U1 | El botón «atrás» del móvil cierra la ficha | Antes salía de la web (la ficha no dejaba paso en el historial) | ✅ 29-nov | P1 |
| U2 | Filtros activos a la vista como etiquetas con × | Antes solo había un número en «Filtros» | ✅ 29-nov | P1 |
| U3 | Nota mínima y «solo con reseñas» | Lo primero que se filtra en Metacritic/AOTY | ✅ 29-nov | P1 |
| U4 | Buscador de subgéneros en el panel | 156 subgéneros en una lista larga | ✅ 29-nov | P2 |
| U5 | Reseñas plegadas (6 y «ver todas») | Fichas con 20–35 reseñas muy largas en el móvil | ✅ 29-nov (número en `data/config.yaml` → `web.resenas_visibles`) | P2 |
| U6 | Carga ligera | Antes: índice de 2,2 MB y la portada con ~6.800 elementos. Ahora la portada usa `data/inicio.json` (1,0 MB, 270 kB comprimido), ~2.100 elementos y el resto al bajar; el índice completo solo cuando hace falta | ✅ 29-nov | P1 |
| U7 | Reproductor de Deezer al pulsar | El reproductor se carga con cada ficha | ✅ 29-nov | P2 |
| U8 | Disco anterior / siguiente desde la ficha | Recorrer una semana sin cerrar la ficha | ✅ 29-nov (botones ‹ › y flechas del teclado) | P2 |
| U9 | Sugerencias en el buscador | Encontrar un artista sin escribirlo entero | ✅ 29-nov (artistas y discos; teclado: flechas, Intro, Esc) | P2 |
| U10 | Rendimiento móvil ≥ 90 medido solo | Se mide cada semana en la Action (`data/lighthouse.json`); 60 antes de U6, 70–77 antes del índice partido | ✅ 29-nov: 90–97 en la web publicada | P1 |
| E11 | Todos los años y meses con discos en Filtros, agrupados por año y con su número | Antes solo salían los meses de los últimos 5 meses ya publicados (pedido por el usuario, 29-nov) | ✅ 29-nov | P1 |
| E12 | Filtros rápidos de fecha a la vista: recientes, esta semana, 30 y 90 días, este mes, este año, próximos, todas | Pedido por el usuario (29-nov) | ✅ 29-nov | P1 |

Además pasan a W8 requisitos que no tenían fase: R39 (rendimiento), B6 (marca de directo/recopilatorio), E5 («solo mis
artistas»), E10 (línea de tiempo por día), I5 (escritorio en varias columnas, ya hecho; falta comprobarlo) e I6 (modo
oscuro, ya hecho; falta comprobarlo). G2 y G3 (escuchados, favoritos) ya los cubre la comprobación de C6.

### Plan, en orden

Cada fase: se construye → comprobaciones automáticas de cada requisito → `python -m scraper.validar --fase WN` en verde → se publica (al subir a `main` se publica solo). Las capturas se envían al usuario como información (29-nov: lo valora Claude contra los requisitos, no el usuario).

| Fase | Qué | Requisitos | Cómo se valida |
|---|---|---|---|
| **P-a** (a la vez que W1) | Auditoría "¿perdemos discos?" y validación automática con la muestra de referencia | P3, P4 | Sección nueva del informe con los que faltan y por qué; aviso en la Action |
| **W1** | Portada y tarjeta nuevas; identidad propia; tipografía | A1–A11, B1–B5, I1–I4 | `validar --fase W1` (prueba en navegador + capturas) |
| **W2** | Página del disco nueva, al estilo Metacritic: nota grande con palabra, barra positivas/mixtas/negativas, reseñas como tarjetas con frase; **web en español e inglés** | C1–C7, C13, C15–C19, J2, L1–L6 | `validar --fase W2` (prueba en navegador en ES y EN + datos) |
| **W3** | Lo mejor del año en lista numerada; lo mejor del mes y la semana; imprescindibles del mes | F1, F3, F7 | `validar --fase W3` |
| **W4** | Portadas al 95 % (automático en la recogida semanal); cargar otro año cambiando un número | J1, P1 | `validar --fase W4` |
| **W5** | Página de artista; seguir artistas; escuchados y favoritos | D1, D4, G2–G4 | `validar --fase W5` |
| **W6** | Canciones, más del artista, periodo semana/30/90 días, tabla ordenable | C10, C11, E1, E9, J3 | `validar --fase W6` |
| W7 | Extras: país, popularidad, discografía, comprar, estados de ánimo, un disco por artista, tal día como hoy | D2, D3, E4, C9, C20, F6, F8, J4–J6 | `validar --fase W7` |
| **W8** | Usabilidad y velocidad: atrás cierra la ficha, filtros a la vista, nota mínima, carga ligera, Lighthouse ≥ 90… | U1–U10, R39, B6, E5, E10, I5, I6 | `validar --fase W8` |

W1–W3 son las que convierten la web en algo útil y profesional; W4 en adelante la completan.