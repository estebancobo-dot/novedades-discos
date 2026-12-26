# Fuentes, reseñas y géneros: de dónde sale cada dato

Rehecho el 22-dic-2026 leyendo el código entero. Lo que falta está en `docs/tareas.md`. El estado de cada fuente (encendida, apagada y por qué) está en `data/fuentes.yaml`; lo que permite
cada web, en `data/terminos.yaml`. Los análisis anteriores están en el historial de git (`git show 1c9cdc9c5:docs/fuentes-y-generos.md`). Si algo cambia, se corrige aquí.

## Recogida: cómo se juntan los discos

**Qué hace.** `python -m scraper.recoger` lee las fuentes, junta lo que habla del mismo disco, lo busca en MusicBrainz, aplica las reglas
(solo discos nuevos, largos y en inglés) y deja la lista de candidatos para la fase siguiente.

**Entradas**: `data/fuentes.yaml` (81 fuentes, 68 encendidas), `data/config.yaml` (`recogida`, `peticiones`, `reglas`, `ventana`),
`data/taxonomia.yaml`, `data/mapeo_etiquetas.csv`, el índice de MusicBrainz (`data/cache/volcado_mb.jsonl.gz`) y lo de la carga anterior.
**Salidas**: candidatos y descartados (en el almacén SQLite y en `data/candidatos/AAAA-MM.jsonl.gz`), `data/listas_anuales.json` y
`data/estado_fuentes.json`.

**Fases** (`scraper/recoger.py`, una función por fase):
1. `fase_preparar`: opciones, fechas y reglas. Ventana de hoy: del 1-ene-2025 (primer año de `anios_completos`) a 6 meses después de hoy.
2. `fase_leer`: varias webs a la vez, cada una a su ritmo. Lo leído se guarda y vale 30 horas si la carga se corta.
3. `fase_agrupar`: limpia, separa listas anuales y titulares, y junta por artista + título. Quita EP y reediciones que ya dice la fuente.
4. `fase_enriquecer`: busca cada disco en MusicBrainz; a la vez, un hilo lee Bandcamp.
5. `fase_reglas`: decide la fecha y descarta (fuera de fechas, EP, directo, otro idioma, otro alfabeto, otro género).
6. `fase_menciones`: une titulares de revistas con discos ya aceptados.
7. `fase_escribir`: une con lo anterior, cuenta lo que aporta cada fuente y guarda.

**Modos**
| Modo | Qué lee | Cuidado |
|---|---|---|
| completa | toda la ventana, con 14 días de margen | la única que rehace todo |
| `--incremental` | los últimos 21 días y conserva lo anterior | sin datos previos se niega a seguir, a propósito |
| `--solo=a,b` | esas fuentes | añadir `--fusionar` para no perder el resto |
| `--fechas=a:b` | un tramo | el final nunca recorta los próximos lanzamientos |

**Lectores** (`scraper/lectores.py`, `scraper/radar.py`)
| Lector | Para qué | Notas |
|---|---|---|
| `texto` | páginas normales, con patrones | avisa si falta la frase que marca el principio o el final |
| `rss` | revistas | para al llegar a lo antiguo o si la página se repite |
| `wp_rest` | revistas hechas con WordPress | más rápido que el RSS y con categorías, fecha y portada |
| `shopify` | tiendas de sellos (`products.json`) | junta variantes y quita camisetas |
| `sonda` | solo comprueba que se puede leer | Bandcamp |
| `radar_musicbrainz` | todos los discos del índice | 19.658 entradas y 0 peticiones |
| `radar_listenbrainz` | lanzamientos de 90 días por petición | 22.208 entradas con 10 peticiones; unos 34 MB cada una, no se guardan |
| `radar_deezer` | novedades de artistas conocidos | primero los que hace más que no se miran, con tope de 8.000 peticiones; en cada uno, desde su última visita (N9.652) |

**Servicios y límites** (`data/config.yaml`, `peticiones`)
| Servicio | Ritmo | Notas |
|---|---|---|
| MusicBrainz | 1 cada 1,1 s, 8 hilos esperando | primero el índice, luego por identificador y al final por nombre |
| Bandcamp | 1 cada 4 s, 600 páginas por carga | 40 min, pero a la vez que MusicBrainz |
| Deezer | 4 por segundo | su límite es 50 cada 5 s; sus términos prohíben hacer una copia |
| Cualquier otra web | 1 cada 2 s, o lo que pida su robots.txt (hasta 30 s) | |

**Cómo se porta con las webs** (`scraper/http.py`)
- Lee robots.txt con el nombre `music-release-tracker-bot`. Si da 5xx, no se lee la web. Si da 406 o una página de comprobación, para y avisa.
- Tras un 429 o un 503, la web descansa para todos los hilos y se respeta el tiempo que pida.
- Pregunta «solo si ha cambiado» y recuerda los 404, así que probar el año que viene no cuesta nada.
- Si pide captcha, no se intenta saltar nunca.

**Cifras medidas**
| Qué | Medida |
|---|---|
| Última completa | 5 h 20 min sumando el último intento de cada fase: recoger 2 h 26 min, enriquecer 57 min, portadas 52 min, artistas 38 min. De principio a fin, con cortes, 13 h 20 min |
| Unir titulares | menos de 1 s (antes 15 min) |
| Primera carga sin nada guardado | unas 61.000 preguntas: de 19 a 45 h; de 8 a 12 h con el índice (estimado) |
| Resultado | 18.362 discos; 15.955 con identificador de MusicBrainz; 17.610 con portada |
| Solo en bases de datos | 9.075 discos (49 %); de ellos, 2 con crítica |

**Repaso del 24-dic (N9.651): qué no se vuelve a pedir y qué falla**
- Carga corta del 24-dic: 11 min de recogida. Las 68 lecturas estaban guardadas (1 s) y casi todo el tiempo fue pedir los créditos de 300 discos viejos a MusicBrainz, de los que solo tiene uno de cada doce. Carga del 22-dic: 5 h 9 min y 27.289 peticiones, 4.003 de Deezer.
- No se repite: la lectura de una fuente (30 h), una página (20 h; después, solo si ha cambiado), un 404 (20 h), un disco ya encontrado en MusicBrainz (nunca), uno no encontrado (de 10 a 20 días, hasta ×4) ni un artista sin novedades en Deezer (14 días).
- Copias de MusicBrainz: la semanal de discos (1 GB) da nombre, fecha, tipo y etiquetas de 528.233 álbumes; la completa (7,9 GB, `scraper/detalles_mb.py`, cada domingo en `volcados.yml`), sello, canciones, idioma, enlaces y créditos. Probada con 15.626 discos: 64 s frente a unas 5 h preguntando; misma cantidad de canciones en el 97 %, mismo idioma en casi todos. A igual fecha elige la edición con sello y las canciones más habituales. El catálogo gana poco (361 con créditos): lo que se ahorra es tiempo.
- La carga corta decide con lo que lee ese día; un disco publicado que hoy se rechaza se conserva y ya no sale en los dos sitios, salvo que sea EP, recopilatorio o reedición claros (`sale_del_catalogo`, N9.654).
- El 1-ene no hay que tocar nada para seguir recogiendo: la ventana empieza en el primer año de `anios_completos`. Añadir 2027 ahí hace que también se compruebe mes a mes.

**Trampas conocidas**
- No perder `novedades.db` (34,6 MB): guarda lo ya preguntado a MusicBrainz. Sin él, la carga pasa de horas a días.
- Las cargas largas se lanzan siempre desde `main`: la caché de GitHub no se comparte entre ramas.
- La carga se para sola a los 310 min y sigue en otra; GitHub rechaza ficheros de más de 100 MB y borra la caché a los 7 días sin uso (10 GB en total).
- «segundos por llamada: 23,9» en el estado no es lo que tarda MusicBrainz: suma la espera de los 8 hilos.
- «Fin: tope» en una fuente de una sola página no es un problema. Sí lo es en Side-Line.
- Lo que sale en una lista de lo mejor de 2025 en adelante entra aunque no sea de nuestros géneros (sin familia; `listas_de_cualquier_genero`, N9.665); si nadie lo fecha, solo con el año.
- Al cambiar lo que saca un lector hay que subir `VERSION_LECTURA`; si no, se reutiliza la lectura de antes.

**Decisiones tomadas**
- Bandcamp y MusicBrainz, siempre a su ritmo. Contacto: la dirección del repositorio, nunca un correo.
- Una fuente sin respuesta no para la carga: se avisa y se vuelve a leer en la siguiente.
- Si MusicBrainz no sabe el idioma, lo dicen los títulos de sus canciones (`scraper/idioma.py`); si tampoco está claro, se queda «sin verificar».
- Los EP se quitan: lo dice una fuente, lo dice MusicBrainz o tiene 6 canciones o menos.
- Una fuente apagada lleva siempre su motivo en `nota`.
- TheAudioDB se mantiene como fuente de estilos (E4): 1.080 discos solo tienen un estilo útil gracias a ella.

**Lo que se probó y no sirvió**
| Opción | Por qué no |
|---|---|
| Splink para duplicados (probado el 24-dic) | 457 parejas, 392 de discos distintos; confunde Vol. 1 y Vol. 2. Sirvió para ver 20 repetidos por erratas (`_unir_artista_con_errata`) |
| selectolax, DuckDB | sin mejora que se note con este tamaño |
| YearEndLists por RSS | solo 50 listas; la página, 14.468 entradas |
| Novedades editoriales de Deezer | vienen vacías |
| Artistas parecidos de Deezer | 58 % de las peticiones para 88 discos |
| iTunes | responde 403 |
| Metacritic y Album of the Year | sus términos y el control de Cloudflare |
| Spotify | sus condiciones |
| Sputnikmusic | sus términos |
| Ghost Cult, Treble | bloquean |
| Exclaim, Albumism | su RSS da 404 |
| Blabbermouth | 30 titulares y sin páginas |

**Con qué se piden las páginas** (N9.659, 24-dic: las mismas 1.567 páginas reales de 62 fuentes, con las esperas divididas entre 20)
| Opción | Segundos | Registros | Peticiones ante un 403 · un captcha · un servidor muerto |
|---|---|---|---|
| Lo nuestro de antes | 223 | 28.263 | 4 · 4 · 15 |
| **requests-cache y pyrate-limiter (elegida)** | 139 | los mismos | 4 · 4 · 15 |
| Scrapy, con 12 líneas para que pare | 163 | los mismos | 4 · 4 · 6; obliga a rehacer los 9 lectores |
| Crawlee | – | – | 73 · 10 (y lo da por bueno) · 40 |

Discogs (copia mensual, licencia libre; textos de artista, N9.412) contesta 403 a las máquinas de GitHub, el 22 y el 24-dic, y bien a otras: no es la clave ni el tamaño.
Lo apagado, con lo que contestó y cuándo se revisa, está en `data/apagado.yaml`.

## Datos y reseñas de cada disco

### El camino de un disco
1. **recoger** junta discos y reseñas de las revistas y pregunta a **MusicBrainz** (primero al índice local, luego a su servicio).
2. **enriquecer** añade portada, canciones, sello y etiquetas de género (Deezer, Discogs, Wikidata, TheAudioDB, Tidal) y lee Any Decent Music (ADM).
3. **criticas** lee la tabla de críticas del artículo de Wikipedia de cada disco.
4. **busqueda_inversa** baja los titulares de las revistas y busca en ellos cada disco.
5. Después se clasifica, se escribe la web y se valida.

Un disco con su reseña se une por el **medio** (`data/medios.yaml`, 25 medios con alias) y las notas se pasan a una escala de 0 a 10.

### Resultado medido
25-dic: 20.951 discos (20.580 publicados), 23.441 reseñas, 2.191 sin subgénero, 791 sin portada ni ficha en Deezer. Los créditos (4,8 % el 22-dic) no se ven en la web.

Con reseña por familia: country 57,7 · blues 56,6 · folk 46,4 · metal 41,6 · hard rock 26,1 · punk/garage 26,1 · indie/pop 23,7 · rock 19,9 · synth/dark 5,3 %.

### MusicBrainz (`scraper/musicbrainz.py`, `scraper/volcado_mb.py`)
- **Entrada:** artista y título, o el identificador si la fuente lo trae (`por_gid`). **Salida:** identificador, fecha, tipo, idioma, sello, enlaces, créditos.
- **Límite:** 1 petición por segundo en total. Es del proyecto, no de la máquina: **decidido no repartirlo en varias máquinas**; la salida es el índice local.
- **Índice local:** `volcados.yml` (domingos) baja el volcado de álbumes (~1 GB) y deja un índice de álbumes y EP desde 2023 (41 MB, 8 min 44 s).
  No va a git: vive en la caché de Actions. El volcado de artistas pesa 1,78 GB y también se procesa ahí.
- **Reglas de emparejado:** parecido mínimo 0,86 (60 % título, 40 % artista), con preferencia por el álbum. Solo 18 de 17.509 parejas bajan de 0,95.
- **Lo no encontrado** caduca a los 10 días de forma escalonada; un volcado nuevo pone al día fecha y tipo sin red (`musicbrainz.py:212-222`).
- **Créditos:** hasta 300 discos antiguos por carga (`data/config.yaml:47`); los nuevos los traen en la misma llamada.
  De 18.337 discos preguntados, 1.488 (8 %) tienen créditos: completar todos subiría poco.
- **Guardado:** `data/novedades.db`, tabla `cache` con `ns='musicbrainz'` (62.335 filas: 34.986 por nombre, 8.904 por identificador, 18.414 artistas).
- **Trampa:** `_json` no distingue «no existe» de «fallo de red».

### Enriquecer: auditoría por fichero (26-dic, N9.669). **La meta es el mejor resultado, no menos piezas** (mensaje 608): la columna «Idea» es lo que hay que probar, no lo decidido
**Por qué confunde:** hace cinco trabajos (género, canciones, portadas, reseñas de AnyDecentMusic, enlaces de Tidal), guarda 15 tipos de respuesta en un JSON de 30 MB que se escribe entero, y hay 9 reglas distintas de cuándo volver a preguntar.
| Fichero (líneas) | Qué aporta, medido | Idea |
|---|---|---|
| `enriquecer.py` (239) | 27.757 discos en unos 40 min, 0 con error | Solo género y ficha de Deezer |
| `servicios/deezer.py` (210) | 16.466 fichas, canciones, sello de 4.632; 1.389 discos con género solo por él; acierto del género, 60 % | Una ficha por disco: ya trae las canciones si son 25 o menos (98 % de los discos; 28 de 28 iguales) |
| `servicios/discogs.py` (62) | 618 solo por él; acierto, 83 % | Se queda |
| `servicios/wikidata.py` (62) | 353 solo por él; 77 %; 27 peticiones | Se queda |
| `servicios/theaudiodb.py` (41) | 364 solo por él; 60 %; unos 35 min de espera | **Fuera:** los géneros de artista de la copia semanal de MusicBrainz (90 %) |
| `servicios/tidal.py` (34) | 4 % de enlaces muertos, y solo mira 982 de 5.764 | Fuera de esta fase: un repaso de enlaces para todos |
| `servicios/comun.py` (110) | Contadores, guardado y «no existe» propios | Al almacén SQLite que ya usa MusicBrainz, con **una** regla de caducidad |
| `portada_buscada.py` (46) | 151 portadas | A la fase de portadas |
| `resenas.leer_agregador` | 15 discos; ninguno se queda sin reseñas al quitarlo | Fuera |

Acierto = coincide en algún subgénero con las etiquetas de las revistas (muestras: MusicBrainz 4.008, Deezer 149, Discogs 100, Wikidata 64, TheAudioDB 35: esta, pequeña).
**La sustitución, probada con todos los discos:** con subgénero hoy, 18.620 publicados y 1.452 sin publicar; sin TheAudioDB y con la copia **solo cuando no hay nada mejor**, 18.556 y 1.611 (95 más en total; los 64 no se pierden: lo guardado se conserva).
Quitar también Wikidata resta 128 publicados: no compensa. Sumar la copia siempre, en vez de como reserva, empeora (57 menos).

**Fallos que la propuesta tiene que cerrar** (N9.670 a N9.672): Deezer dice «vas demasiado deprisa» con un 200 y se guarda como «no existe» (`radar.py:320` ya lo hace bien); si un servicio cae, el aviso no lo lee ninguna comprobación;
104 discos son más de un año anteriores según Deezer y nadie lo compara; lo vacío no caduca en Discogs (3.431 de 6.511) ni en Wikidata (644 de 2.305).
**No es un fallo:** preguntar por los que no se publican (4.895 esperan justo un género, y las canciones dicen el idioma), ni no volver a buscar lo que «no está en Deezer» (0 de 120 al azar están).
**Alternativas miradas:** beets, whatlastgenre y Moe preguntan a los mismos sitios y parten de ficheros de música.

### Críticas de Wikipedia (`scraper/criticas_wikipedia.py`, `referencia_wikipedia.py`), analizada entera el 26-dic (N9.669)
- El artículo sale de las listas «List of AAAA albums» y, si no está, del identificador de MusicBrainz en Wikidata. Se leen de 50 en 50, nunca de uno en uno (13-dic).
- Se relee a los 14 días (+0..7) si el disco tiene menos de 240; después cada 120 (365 sin tabla), 60 por carga como mucho.
- **Bien:** 5.443 de 24.112 reseñas en 23 segundos; 1.067 discos, 263 sin otra vía. De 240 artículos «sin tabla» con copia, 237 no la tienen: el lector acierta. «Ocupado» se reintenta y se avisa. Acuerdo de géneros: 95,7 %.
- **Mal** (tarea N9.673): 89 de esos 240 cuentan las críticas en el texto, con 333 citas, y se pierden; 45 discos tienen artículo y no se encuentra (Wikidata no trae su identificador: por artista y título sí sale);
  FKA twigs lleva un 0 de Pitchfork por una nota doble («9.1/108.0/10»); 13 notas sin «/10» no cuentan; 4 medias de Metacritic se pierden por no haber tabla; ninguna comprobación mira si la fase leyó algo.

### Reseñas por revista (`scraper/busqueda_inversa.py`, nuevo el 22-dic)
- Baja la lista de titulares de 35 revistas (interfaz pública de WordPress, de 100 en 100) y busca en ella todos los discos. La primera vez, dos años;
  después solo lo nuevo. Antes preguntaba disco a disco: 300 preguntas y entre 13 y 53 reseñas por carga.
- **Medido con los datos del 22-dic:** unas 4.170 reseñas nuevas; discos con alguna, de 5.662 a 6.843 (31 % → 37 %); con 3 o más, de 1.030 a 1.598.
  En una muestra leída de 90, 89 buenas.
- **Se acepta** si el titular nombra artista y disco enteros (dos veces si se llaman igual), la fecha está a ±200 días y la sección de la revista es de críticas.
- **Dos listas en `config.yaml`:** `fuentes` (las que ya leemos) y `solo_titulares` (solo para esto; en ellas solo vale lo que dice «review»).
  Las descartadas y su motivo están en el comentario de la propia lista: no volver a probarlas si piden verificación.
- Una web que prohíbe, pide verificación o no tiene lista se deja 30 días.
- **`por_mapa` (24-dic, N9.661):** 20 revistas que no dan la lista de WordPress: 14 se leen por su mapa web (`sitemap.xml`) con la librería `ultimate-sitemap-parser` y 6 por su lista de reseñas página a página (`scraper/mapas_web.py`).
  El titular es el nombre de la página, así que solo vale si es artista y disco y nada más («run-the-jewels-run-the-jewels-3» no es «Rún» de Rún). Medido con los datos del 24-dic:
  1.810 discos nuestros, 297 sin ninguna reseña antes. Antes de descartar una web por no tener RSS, mirar su mapa.
- **Discos nuevos de esos titulares** (`scraper/titulares.py`, fuente `titulares_revistas`, N9.657d): los álbumes que una revista reseña y nadie nos traía, confirmados en el índice de MusicBrainz, sin
  peticiones. El 24-dic, con 20 de las 63 revistas: 909, de los que 645 no nos habían llegado nunca. En una muestra leída de 40, las 40 bien. Los titulares se leen antes que los discos (fase `titulares`). El género y el idioma los filtran las reglas de siempre.

### Notas y medios (`scraper/resenas.py`, `data/medios.yaml`)
- `nota_10` entiende /5, /10, /100, %, letras y notas dobles (se hace la media). «Positive» y similares quedan sin nota: no se inventa.
- Hay nota media con 3 medios o más (`nota_agregada`), probada y **no publicada**: la decisión es del usuario.
- Los lectores de Pitchfork y Consequence y el comprobador de enlaces rotos están escritos y **ninguna carga los usa** (tarea N9.509).

### Lo que se probó y no sirvió (no repetir)
| Vía | Resultado |
|---|---|
| Notas de Wikidata (P444) | 42 álbumes de 2025 en adelante |
| Nota de usuarios de Discogs | 126 de 18.362 discos (0,7 %); 47 con 5 votos o más |
| Reseñas desde enlaces de MusicBrainz | Ninguna revista entre los 20 sitios más enlazados: tiendas y bases de datos |
| Metacritic (ficha del disco), iTunes | 403. No se insiste |
| AOTY, RYM, AllMusic | 403, desafío o condiciones. No se leen |
| Clash | 403 de Cloudflare |
| NME | Veta su API de WordPress |
| CritiqueBrainz | Lo prohíbe su `robots.txt` |
| Last.fm | Descartado por el usuario |
| Common Crawl, Wayback, GDELT, buscadores web, Reddit | Sin utilidad para notas o contra sus condiciones |
| Elegir discos por fama del **artista** | No predice nada (≈32 % en todos los tramos) |

**Lo que sí predice:** los oyentes del **disco** (de 33 % a 68 % con reseña según suben). Por eso la búsqueda debe empezar por ellos.
Contando solo discos «con señal» (10 oyentes o 2 fuentes que no sean radar) la cobertura era del 45,9 % (medido el 21-dic con datos del 14-dic): cambiar la base de la cuenta es decisión del usuario.

### Decisiones que siguen vigentes
- Ante un bloqueo se para y no se insiste. Bandcamp 1 petición cada 4 s. MusicBrainz 1 por segundo.
- TheAudioDB se mantiene (217 discos dependen de él). Sus condiciones permiten usar los datos de su API (`data/terminos.yaml`).
- Deezer: uso no comercial y su fichero de radar no se publica (`data/terminos.yaml`, vigilado por `tests/test_terminos.py`).
- Umbral de reseñas 30 % y de muestra 65 %, ya decididos (`config.yaml:515-518`).

## Medios grandes: cuáles se pueden leer (`data/medios.yaml` → `lectores_pendientes`)

Decisión tomada solo con lo ya documentado en el repo (robots.txt comprobado el 13-dic, sin peticiones nuevas); la tabla vive en `data/medios.yaml` → `lectores_pendientes`
y la comprueba `tests/test_medios_lectores.py`. «Cobertura Wikipedia» = reseñas de ese medio que ya entran por la tabla «Album ratings» de Wikipedia; un lector directo solo
añade lo reciente y lo que Wikipedia no recoge. Orden por retorno y por riesgo.

| Orden | Medio | Decisión | Vía | Nota | Espera | Cobertura Wikipedia | Dónde gana |
|---|---|---|---|---|---|---|---|
| 1 | Pitchfork | **leer** (hecho) | feed de reseñas para lo reciente + sitemap; nunca el buscador (lleva «?», vetado) | 0–10 en la ficha (`musicRating.score`) | 2 s | 340 | indie, rock, synth |
| 2 | Consequence | **leer** (sin verificar en vivo) | solo sitemap + fichas; el **feed ya está vetado** por robots.txt (`Disallow: /feed/`, releído el 20-dic) y `?s=` también | letra A+…F en el JSON-LD de la ficha (la convierte `nota_10`) | 2 s | no medida | indie, rock, pop |
| 3 | Mojo | **comprobar robots** | robots.txt no está documentado: una sola petición a robots.txt y a la portada de reseñas; si hay desafío o veto, descartar sin insistir | estrellas 0–5 | 2 s | 165 | rock |
| 4 | Clash | **descartado** | el 20-dic-2026 `sitemap_index.xml` contestó 403 de Cloudflare: bloqueo, parar y no insistir (regla del usuario); solo entra por Wikipedia (252 reseñas) | 0–10 | — | 252 | — |
| 5 | AllMusic | **descartado** | 403 con Cloudflare («Just a moment»): bloqueo, parar y no insistir (regla del usuario); solo entra por Wikipedia (444 reseñas) | estrellas | — | 444 | — |

Decidido el 22-dic (N9.509): ninguno de los cinco se lee directamente. De Pitchfork y Consequence no se pudieron leer las condiciones de uso; sus reseñas siguen llegando por Wikipedia (309 de Pitchfork).

## Webs revisadas y por qué se usan o no

La fase 1 se probó con identidad de navegador. El robot se identifica honestamente
(`Mozilla/5.0 (compatible; music-release-tracker/0.1)`) y **respeta `robots.txt`**. Con esa
identidad, varias webs cambian:

| Fuente | Antes | Ahora | Motivo |
|---|---|---|---|
| Bandcamp | ❌ | ✅ | Sirve las páginas al robot identificado. La búsqueda está prohibida por `robots.txt`. |
| Rounder | ❌ | ❌ | La web ya responde, pero no tiene página de novedades y `robots.txt` prohíbe ordenar el catálogo por fecha. |
| Sleaze Roxx | ✅ | ❌ | Su `robots.txt` prohíbe todo a cualquier robot salvo Google y similares. Se respeta. |
| Album of the Year, The Rockpit, Prog Archives, My Global Mind | ❌ | ❌ | Siguen con la verificación de Cloudflare. |

**MusicBrainz:** su `robots.txt` cierra `/ws` a los rastreadores. Pero `/ws/2` es su
[API pública documentada](https://musicbrainz.org/doc/MusicBrainz_API) para programas, y se cumplen
sus condiciones: identificarse y 1 petición/s. Está declarada como excepción explícita en
`data/config.yaml` (`apis_documentadas`).

### Repositorios y herramientas revisados (22-nov)

| Repositorio | Qué ofrece | ¿Se usa? |
|---|---|---|
| jahsiaswhite/albumoftheyearapi | Librería para leer AOTY | ❌ Su propio código avisa de que AOTY la bloquea con Cloudflare. Su solución es reutilizar la cookie `cf_clearance` de un navegador e imitar a Chrome, es decir, saltarse la verificación. |
| rheera/album-of-the-year-analysis | Datos de AOTY y árbol de géneros | ❌ Los datos llegan hasta 2024, el árbol de géneros no tiene subgéneros de country, folk, rock ni metal, e incluye un script para saltarse Cloudflare. |
| Tema `allmusic` en GitHub | Lectores de AllMusic | ❌ AllMusic responde con la verificación de Cloudflare. |
| Radares de Spotify (robbyrussell/spotify-new-albums-radar, PaulMcInnis/Better-Release-Radar, spotify-albums, musicreleases) | Discos nuevos de artistas que sigues, con la API de Spotify | ❌ Su app de Spotify exige cuenta Premium. La idea, un **radar de artistas**, sí se usa: con MusicBrainz, ListenBrainz y Deezer. |
| estebancobo-dot/agenda-conciertos | Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats | ✅ Se reutiliza el enfoque: Wikidata, Discogs y Last.fm en `scraper/enriquecer.py`, APIs documentadas exentas de `robots.txt` e identidad por enlaces, no por nombre. ❌ **ReccoBeats** no sirve aquí: su catálogo se queda en 2024; Ian Noe, Willi Carlisle o Kaitlin Butts no tienen nada posterior. |

### Alternativas para la recogida, vistas otra vez el 24-dic (N9.651)

| Qué | Para qué serviría | Decisión |
|---|---|---|
| Copia completa de MusicBrainz | casi todas las preguntas a su API | **Sí** (N9.653). [mbdata](https://pypi.org/project/mbdata/) y mbslave piden PostgreSQL; basta leer las tablas |
| [GLiNER2](https://arxiv.org/html/2507.18546v1): modelo pequeño y gratis, sin tarjeta gráfica | sacar artista y título de titulares que no encajan en un patrón | No: 18 de 37 discos y 79 errores con 250 titulares; los patrones, 27 y 1 (N9.656) |
| [Crawl4AI](https://scrapfly.io/blog/posts/best-open-source-web-scrapers) | webs con mucho JavaScript | No: abre un navegador por página y nuestras fuentes no lo piden |
| Firecrawl, Soundcharts, SonoVault | leer webs o listas ya hechas | No: de pago |
| Wikidata como fuente de discos | más discos | No: 1.520 álbumes de 2026; 552 ya están, 215 rechazados, y de los otros 753 casi todos son de otros idiomas o géneros |
| Webs por subgénero (N9.657) | discos sin reseña: synthwave 97 %, grindcore 78 %, new wave 77 % | Buscados los 54: 71 probadas, 10 dentro; con Maximum Volume, primera reseña para 442 discos. Synthwave sigue sin críticas de verdad |
| [MusicReleaseTracker](https://blck-b.github.io/MusicReleaseTracker) | avisa de discos de tus artistas | No: programa de ordenador, sin géneros ni críticas |

### Repositorios de GitHub sobre novedades (búsqueda del 22-nov)

| Repositorio | Qué hace | Qué se aprovecha |
|---|---|---|
| **Thrasher2020/home-assistant-upcoming-music-releases** | Calendario de lanzamientos de tus artistas con MusicBrainz y Apple Music | ✅ **Su técnica**: pedir a MusicBrainz *todos* los álbumes de un rango de fechas (troceado por meses y días, con exclusión de las fechas de solo año y el tope de 500) y cruzarlos con los artistas de interés. Base del **Radar de artistas** (`scraper/radar.py`). |
| canmils/catala-music-radar | Novedades y próximos de una lista de artistas con MusicBrainz, sin clave | ✅ Confirma el enfoque: lista de artistas, MusicBrainz, 1 petición/s |
| InstaZDLL/waveflow-plugin-release-radar | Radar de novedades de tu biblioteca con MusicBrainz y Cover Art Archive | ✅ Escaneo incremental que se para limpiamente ante un 503/429; lo hace igual nuestro navegador |
| benderham/riff-radar | Agente que busca discos de metal nuevos, los verifica con MusicBrainz y los ordena según tus gustos | 💡 Idea para más adelante: ordenar según "Mi lista" |
| danworkman1/album-tracker-cli | Próximos discos desde Wikipedia | ✅ Ya usamos Wikipedia |
| hmlON/mun, ChrisSmith/AlbumTracker | Avisos de discos nuevos de tus artistas | 💡 Idea para "Mi lista": avisar cuando un artista guardado anuncie disco |

### Repositorios de la búsqueda del usuario (capturas, 22-nov)

| Repositorio / web | Qué hace | Qué se aprovecha |
|---|---|---|
| **JamieAfterlife/new-music-releases (DropSignal)** | Lista de artistas vigilada con MusicBrainz → RSS, página web y resumen diario | ✅ **Revisar cada vez los últimos 45 días** (MusicBrainz recibe datos tarde) · ✅ **RSS** por disco · ✅ enlaces exactos desde MusicBrainz y, si no hay, **enlace de búsqueda** en cada servicio |
| **jamj1m88/music-release-scout** | Tres "carriles" (tus artistas, artistas parecidos, prensa) y resumen semanal | ✅ **API de búsqueda de iTunes** (sin clave): enlace a Apple Music, nº de pistas y **género** · 💡 puntuar más los discos que salen por varios carriles |
| **roberto-cabal/new-albums** | Página que junta listas curadas (Needle Drop, Pitchfork BNA, Stereogum, The Quietus) | ✅ Filtro **"en 2+ listas"** para "lo mejor" · ✅ **API pública de Deezer** y de iTunes para escuchar · ✅ enlaces directos sólidos frente a búsquedas punteadas · ✅ enlace de **búsqueda en AOTY** para que la persona vea la nota (sin leer AOTY) |
| **ydniM/Music-Releases-Feed** | Novedades de una lista de artistas con **Deezer** | ✅ **Deezer como radar sin clave**: discografía al día con fecha y tipo (álbum/EP/single). Comprobado: Kaitlin Butts → *Hello, Honky Tonk* (30-oct-2026). A diferencia de ReccoBeats, está actualizado |
| tomasdrobnik/new-albums | Lista semanal de una web checa → página y playlist de Spotify | 💡 Secciones plegables por género y aviso por correo con secretos SMTP. Confirma que Spotify exige Premium desde febrero de 2026 |
| dkozynko/music-album-releases | Wiki anual de r/postrock y Sputnikmusic | ❌ Otro género; Reddit no se puede leer |
| purarue/albums | Listas de discos aclamados (1001 discos, Rolling Stone 500…) | 💡 Para "lo mejor de cada año" (histórico) |
| Federico0284364/latest-album-releases, savannah-hayes/music-releases, jessicaraepetersen/happyfridays, Better-Release-Radar, musicreleases.github.io | Radares con Spotify | ❌ Spotify exige Premium |
| Pitchfork: *New Music Releases and Upcoming Albums 2026–2027* | Lista de próximos discos | 💡 Candidata a fuente de "próximamente" (por verificar) |

### Fuentes por familia

| Fuente | Estado | Uso |
|---|---|---|
| Stereogum: Album of the Week | ✅ | Reseña semanal (indie, a veces country): "reseñado en" |
| Blues Blast Magazine | ✅ | Reseñas de blues `Artista – Título \| Album Review` |
| Blues Rock Review | ✅ | Reseñas `Artista: Título Review` y anuncios |
| Dying Scene | ✅ | Reseñas de punk `Dying Scene Album Review: Artista – "Título"` |
| The Quietus | ✅ | Noticias de discos (patrones de noticias) |
| American Blues Scene | ⚠️ No se usa | Solo artículos e historia, sin discos nuevos |
| Metal Injection: The Weekly Injection | ❌ | El RSS solo trae un resumen y los artículos piden la verificación de Cloudflare |
| BrooklynVegan | ❌ | Su `robots.txt` no permite el feed de novedades |
| Punknews | por añadir (N9.661) | Sus reseñas están en `/reviews`, y sus condiciones solo prohíben el uso comercial |

| Fuente | Familia | Estado | Uso |
|---|---|---|---|
| **Side-Line** (side-line.com) | Synthwave y dark wave | ✅ | Noticias de discos del mundo dark electrónico, EBM, synth y goth. Titulares con ficha: `Artista – Título (Digital/CD Album – Sello)` y anuncios. Fuente mixta (también industrial y ambient): solo entra el disco con subgénero |
| **ReGen Magazine** (regenmag.com) | Synthwave y dark wave | ❌ Su `robots.txt` lo prohíbe desde el 21-dic (N9.499) | Reseñas con ficha en el cuerpo: género (`Category: Synthpop / Dark Electro`), sello y **fecha de salida** exacta |
| **Angry Metal Guy** | Rock y metal | ✅ | Reseñas `Artista – Título Review` con nota sobre 5 |
| **Distorted Sound** | Rock y metal | ✅ | Reseñas `ALBUM REVIEW: Título – Artista` con nota sobre 10 |
| **Blabbermouth** | Rock y metal / hard rock | ⏸ Apagada | Anuncios de discos de metal y hard rock (`ARTIST To Release 'Title' Album…`). Su RSS solo trae los ~30 últimos titulares: sirve para la ejecución semanal, no para el pasado |
| **Louder Than War** | Punk, post-punk, indie | ✅ | Reseñas `Artista: Título – Album Review` y anuncios |
| **Psychedelic Baby Magazine** | Psicodelia, garage, prog | ✅ | Anuncios de discos |
| Punk Rock Theory | Punk | ⚠️ Desactivada | Leídos 40 titulares: todos sencillos o vídeos, ningún álbum |
| Post-Punk.com | Dark wave / post-punk | ⚠️ Solo su lista anual | Los titulares son frases ("La banda X explora… en “Título”") y no separan el artista; sí se usa su lista del año |
| Synthpop Fanatic | Synth-pop | ⚠️ Solo su lista anual | Poca actividad de discos (entrevistas y canciones del mes) |
| Electrozombies | Dark wave | ❌ | Solo canciones sueltas |
| NewRetroWave | Synthwave | ❌ | Su RSS lleva parado desde julio de 2026 |
| Making a Scene | Blues / roots | ❌ | Titulares `Artista TÍTULO` sin separador fiable |
| Elmore Magazine | Blues / roots | ❌ | RSS con 3 entradas, la última de agosto |
| No Clean Singing | Metal extremo | ❌ No se usa | Titulares en mayúsculas mezclando estrenos de canciones y discos |
| IDIOTEQ | Hardcore | ❌ No se usa | Titulares narrativos, casi siempre de canciones |
| Invisible Oranges | Metal | ❌ | Su `robots.txt` no permite el feed |
| Ghost Cult, Cvlt Nation | Metal / dark | ❌ | Verificación de Cloudflare |
| New Noise | — | ❌ | Su `robots.txt` lo prohíbe |
| Northern Transmissions | Indie | ❌ | A veces pide verificación |
| The Big Takeover, Kerrang! | Indie, rock | ✅ Solo sus reseñas | Sin RSS ni mapa web; por su lista de reseñas (N9.661) |

### Punk, indie y cantautores

Búsqueda de fuentes especializadas para las familias sin ninguna (aviso `fuentes_por_familia`). Comprobado su
`robots.txt` y que no hay verificación anti-bots; probadas con el lector real (`python -m scraper.probar ID`).

| Fuente | Familia | Estado | Notas |
|---|---|---|---|
| **Punktastic** | Punk y garage (mixta) | ✅ `punktastic` | Reseñas `Artista – ‘TÍTULO’`; también metal y rock alternativo: cada disco entra solo con su subgénero. Sin nota numérica |
| **The Line of Best Fit** | Indie | ✅ `tlobf` | Listado `/albums?page=N` (20 páginas). Sus titulares son frases ("X mine suburbia for gold on Y"): cada uno es una **mención** que se empareja con un disco ya conocido por otra fuente (artista y título dentro del titular). Suma reseñas, no descubre discos. Sin nota en el listado |
| DIY | Indie | ❌ | Su `robots.txt` prohíbe leer a cualquier robot (el grupo `User-agent: *` comparte `Disallow: /`) |
| Under the Radar | Indie | ❌ | `robots.txt` como DIY y **captcha** (403): no se intenta |
| Louder Than War | Punk, post-punk, indie | ⚠️ sin aclarar | Pidió captcha el 29-nov; en la última carga figura bien, pero con páginas ya guardadas (N9.406) |

### Listas de fin de año

| Lista | Familia | Años | Estado |
|---|---|---|---|
| Heavy Harmonies: Best CDs | Hard rock / AOR | 2019–2025 (2016–2018 tienen otro formato) | ✅ |
| Saving Country Music: Essential Albums | Country / Americana | 2020–2025 | ✅ |
| Saving Country Music: AOTY nominees | Country / Americana | 2025 | ✅ |
| Holler: Best Country Music Albums | Country | 2025 (plantilla por año) | ✅ (sus noticias están apagadas: dejó de publicar) |
| Country Universe: The Forty Best | Country | 2025 (dirección con fecha: se añade cada año) | ✅ |
| Rush On Rock: Best melodic rock albums | Hard rock / AOR | 2025 (dirección con fecha) | ✅ |
| Classic Rock (Louder): 50 best rock albums | Hard rock / rock | 2025 (plantilla) | ✅ |
| Get Ready to ROCK!: Reviewer selections | Hard rock / rock | 2025 (dirección con número) | ✅ |
| Paste: The 50 best albums | Todas (indie sobre todo) | 2025 (plantilla) | ⏸ Apagada: verificación de Cloudflare |
| Beats Per Minute: Top 50 | Todas (indie sobre todo) | 2025 (plantilla) | ✅ |
| **Year End Lists** (yearendlists.com): todas las listas de discos del año (Mojo, Uncut, Decibel, AllMusic, Clash, Rough Trade, críticos…) | Todas | 2025 (≈135 listas) y 2026 (las que se van publicando) | ✅ Sugerida por el usuario. `robots.txt` solo prohíbe `/search`. Incluye las de **AllMusic**, que no se puede leer directamente |
| **Roots Music Report**: gráficas anuales de álbumes (Country, Folk, Bluegrass, Blues, Blues Rock; 50 primeros) | Country / Blues | 2025 y siguientes, solo años cerrados (plantilla por año) | ✅ Basadas en las radios de raíces: popularidad, no crítica |
| Rush On Rock: Best blues albums | Blues | 2025 (dirección con fecha) | ✅ |
| Rush On Rock: Best melodic rock albums | Hard rock / AOR | 2025 | ⛔ **Desde el 27-nov muestra una verificación anti-bots** ("Please wait while your request is being verified") en esa página. No se intenta saltar: queda como "bloqueada" en el informe. La de blues del mismo sitio sigue leyéndose |
| Synthpop Fanatic: The 25 best synthpop albums | Synthwave y dark wave | 2025 (plantilla por año) | ✅ |
| Post-Punk.com: The best of the year | Synthwave y dark wave / post-punk | 2025 (plantilla por año) | ✅ |
| Punk, metal y emo | — | — | Ya entran por Year End Lists: Alternative Press, Kerrang!, Louder Than War (top 100), Decibel, Loudwire, Ian Cohen (emo), A.A. Dowd (metal) |
| Treble: 50 best | — | — | ❌ Verificación de Cloudflare |
| Whiskey Riff: 40 best, Loudwire: best rock & metal | — | — | ❌ La lista no está en la página (se carga aparte) |

### Webs sociales y de recomendación

| Web | Qué es | ¿Se usa? |
|---|---|---|
| **Shfl** (theshfl.com) | Selección de discos recomendados por músicos y críticos, con página por año | ✅ Como **lista anual** ("selección de 2025/2026") para "Lo mejor del año". `/year/` está permitido; `/best-of` no (se respeta) |
| Musicboard (musicboard.app) | Red social de valoraciones (estilo Letterboxd) | ❌ La página solo funciona con JavaScript y su `robots.txt` bloquea expresamente a los rastreadores de IA. Se respeta. Idea de UX: valoraciones y listas de usuarios (no aplicable sin comunidad) |
| MusicTaste (musictaste.xyz) | Red social de reseñas y listas | ❌ Solo funciona con JavaScript (sus datos van por una API interna, que no se usa) |

## Géneros: la lista

La lista está en `data/taxonomia.yaml` y es cerrada: 9 familias y 54 subgéneros.

El usuario preguntó (mensaje 86): «¿el árbol de géneros tiene sentido en esta web? Lo sacaste de la otra web de
conciertos… quiero esos géneros o similares, pero la taxonomía puede ser completamente diferente». Respuesta: no del
todo, y se rehízo. El 5-dic aprobó la propuesta «tal cual» (mensaje 88).

**De dónde sale.** No está copiada de ninguna web ni de ninguna clasificación publicada. La hice yo con estos datos:

1. **Los géneros que pidió el usuario** (mensajes 1 y 14): country/americana/folk, hard rock/AOR, rock y metal, punk y
   garage, indie y pop-rock, blues, synthwave y dark wave, cantautores. Se mantienen todos.
2. **Los 3.980 discos de 2026 que ya teníamos**: cuántos discos caían en cada subgénero y qué etiquetas ponen de verdad
   las fuentes (las más repetidas: rock 766, metal 679, folk 387, indie rock 353, death metal 276, americana 270,
   heavy metal 264, black metal 248, hard rock 235, punk 221, country 215, post-punk 176…).
3. **Tres reglas medibles** para que cada filtro sirva para elegir discos:
   - cada subgénero, al menos **10 discos al año** (en la lista anterior, 69 de 156 tenían menos);
   - ninguna familia con más del **30 %** de los discos («Rock y metal» tenía el 47 %);
   - **ningún subgénero en dos familias** (antes hard rock, glam, cantautor y blues-rock estaban repetidos).
4. **Lo que escribió el usuario se respeta**: Country/Americana/Folk y Hard rock/AOR conservan sus grupos; solo se
   juntan sus subgéneros casi vacíos.
5. **Nada se pierde**: cada subgénero antiguo pasa a uno nuevo (campo `antes`) con todas sus formas de escribirlo. Solo
   se quitan siete estilos de Discogs sin ningún disco nuevo en inglés (j-rock, yé-yé, twist, doo-wop, lounge, swamp pop,
   skiffle).

| Familia | Grupos y subgéneros | Por qué así |
|---|---|---|
| Country y americana | Country (actual, tradicional y honky-tonk, outlaw y red dirt, country-rock), Americana (americana y roots, alt-country), Bluegrass | La prensa de americana cubre country y americana; es la familia que escribió el usuario sin la parte de folk |
| Folk y cantautores | Folk (folk, indie folk y folk-pop, folk-rock), Cantautores | El folk y los cantautores son otro público; «Cantautores» solo tenía un subgénero y aquí tiene grupo propio |
| Blues | Blues-rock, blues eléctrico, blues acústico y tradicional, soul-blues y R&B | Los 13 estilos regionales (Chicago, Texas, Memphis…) casi no tenían discos nuevos |
| Hard rock y AOR | AOR y melodic, Hard rock (clásico, actual, glam y sleaze, southern, stoner), Prog | La lista del usuario, juntando los casi vacíos |
| Metal | Clásico (heavy y power, thrash y groove, sinfónico/gótico/folk), Extremo (death, black, doom/sludge, grindcore), Moderno (progresivo, metalcore, alternativo y nu metal, post-metal) | Separado del rock: era casi la mitad de «Rock y metal» y es otro público |
| Rock | Alternativo y grunge, clásico, psicodélico, post-rock y math rock, art rock y experimental | Lo que quedaba de «Rock y metal» |
| Punk y garage | Punk (punk, hardcore, post-hardcore y emo, pop-punk, post-punk), Garage | El emo pasa de metal a punk |
| Indie y pop-rock | Indie rock, indie pop, shoegaze y dream pop, pop-rock y power pop, new wave | |
| Synthwave y dark wave | Synth-pop, synthwave, darkwave, EBM e industrial, rock gótico | El industrial pasa de rock a esta familia |

Resultado medido con los discos de 2026 antes del cambio: 9 familias y 54 subgéneros,
ninguno con menos de 10 discos y la familia más grande con el 24 %. Los números reales salen de la clasificación y los
mide `taxonomia_util` cada semana.

Los ids de familia que ya existían se conservan (`country`, `hardrock`, `blues`, `punkgarage`, `indiepop`, `synthdark`)
para que no cambien las direcciones de los RSS y calendarios; `rockmetal` se partió en `metal` y `rock`, y
`cantautores` pasó a `folk`.

### Cómo se cambia (nunca sola)

1. Se propone y decide el usuario.
2. Se cambia `data/taxonomia.yaml`; `python -m scraper.clasificar --simular` dice qué discos cambiarían, sin guardar nada.
3. Se reclasifica en la siguiente carga.

### Reglas que puso el usuario

- **Lista cerrada.** Un disco puede tener varios subgéneros, pero solo de esta lista.
- **Alias por subgénero**: las distintas formas de escribir la misma etiqueta en las fuentes («alt country»,
  «alternative country», «insurgent country» → alt-country).
- **Las etiquetas que no encajan se preguntan una sola vez al LLM** («¿a qué subgénero de esta lista corresponde, o a
  ninguno?») y la respuesta se guarda en `data/mapeo_etiquetas.csv` (5.321 filas). Nunca se repite la pregunta.
- **Nunca se crean subgéneros nuevos automáticamente**: se proponen y los decide el usuario.
- **Fronteras**: ya no hay subgéneros «frontera» (todas las familias son foco); la regla sigue en el código por si
  vuelve a hacer falta.

## Géneros: cómo se decide el de cada disco

### El recorrido
1. **`clasificar`** (25 s): junta las etiquetas de cada disco, las traduce a nuestros subgéneros y decide. Lo que no conoce lo apunta como «pendiente».
2. **`mapear`** (393 s): resuelve las etiquetas pendientes. Primero la regla «sin palabra de género», luego por palabras, luego Wikidata.
3. **`clasificar_2`** (28 s): repite el paso 1 con lo aprendido. En la última carga cambió 43 discos. Si nada cambió, se salta.
4. Al final de la carga hay un paso de Claude para las etiquetas que queden. **Hoy no hace nada** (N9.320).

### Entradas y salidas
| Qué | Dónde |
|---|---|
| Lista cerrada: 9 familias y 54 subgéneros, con sus alias | `data/taxonomia.yaml` (`main`) |
| Pesos, topes, mínimos y desempate | `data/clasificacion.yaml` (`main`) |
| Palabras de género y alias ambiguos | `data/config.yaml:160-175` (`main`) |
| Traducción de etiquetas aprendida (5.321 filas) | `data/mapeo_etiquetas.csv` (`datos`) |
| Discos con género, subgéneros, evidencia y motivo | almacén de la rama `datos` |
| Historial de 30 pasadas, versión de reglas, acierto | `data/estado_fuentes.json`, bloque `clasificacion` (`datos`) |
| Muestra revisada: 330 de prueba y 162 de ajuste | `data/revision_clasificacion.csv` (`datos`) |
| Revisión de alias dudosos (90 filas) | `data/revision_alias.csv` |

### Cómo decide
- Cada etiqueta suma puntos según quién la dice: medio de reseñas 3, Discogs 3; Bandcamp, tres primeras de MusicBrainz, descripción, Wikidata
  y Deezer 2; resto de MusicBrainz, categoría y TheAudioDB 1.
- Se queda con un máximo de 4 subgéneros; cada uno necesita al menos la mitad de puntos que el primero.
- Un alias **amplio** (experimental, soft rock, noise) solo cuenta si otra etiqueta lo apoya.
- Si los géneros ajenos (K-pop, EDM, rap) pesan claramente más, no se le pone subgénero; en fuentes mixtas el disco se descarta.
- La familia de la fuente solo se usa si no hay subgéneros claros (decisión del usuario, 29-nov).
- Si no hay subgénero se apunta el motivo. Hoy ningún disco está sin motivo ni sin evidencia.
- «Sin datos» (951 descartes) se reintenta; «no es nuestro» (3.188), no.
- El código está en tres capas: `interpretar`, `decidir`, `aplicar`. Un disco dañado se aparta y la fase sigue.

### Servicios y límites
- Solo `mapear` usa la red: Wikidata, unos 3,2-3,5 s por etiqueta, máximo 1.000 por ejecución, guarda cada 50, corta con 5 fallos seguidos.
- Lo que Wikidata no supo se vuelve a preguntar a los 180 días, 200 por carga como mucho.

### Resultado de hoy
| Medida | Valor |
|---|---|
| Lista exacta igual a la revisada | 69,2 % (margen 63,5-74,4; mínimo fijado por el usuario el 21-dic: 65) |
| **Subgénero principal correcto** | **90,2 %** (margen 85,6-93,4) |
| Discos ajenos bien dejados fuera | 41 de 48 |
| Sin subgénero | 1.327 discos (7,2 %; el objetivo era menos del 8 %) |
| De ellos, solo dicen «country» o «blues» | 839 (no hay más dato) |
| Etiquetas pendientes | 0 |

De los 84 fallos de la lista exacta, 38 son solo un subgénero de más. Lo más flojo: cantautor (precisión 0,38), folk contemporáneo (0,58) y
rock alternativo (0,67).

### Decisiones vigentes
- La lista de géneros nunca se cambia sola; se propone y decide el usuario. Aprobada el 5-dic (de 156 a 54 subgéneros).
- Mínimo de acierto 65 (`data/config.yaml:516`).
- R&B dentro de soul-blues y vaporwave dentro de synthwave: el usuario pidió esperar al análisis (`data/peticiones.yaml:202`). Ya hay datos: es la pregunta de N9.425 (vaporwave: 681 discos solo por esa etiqueta; R&B: 373).
- TheAudioDB se usa solo para género.

### Lo probado que no sirvió (no repetir)
| Prueba | Resultado |
|---|---|
| Máximo de 3 subgéneros / de 6 | 66,9 % (peor) / cambia el 1,8 % |
| Mínimo de apoyo 0,4 / 0,6 / 0,7 / 0,8 en vez de 0,5 | 66,5 / 61,5 / 54 / 50 % |
| Quitar «folk» cuando hay otro folk más concreto | 68,3 % |
| Modelo de evidencias | 73 % en prueba cruzada frente a 78,9 % del actual |
| Pesos aprendidos por fuente | igual que el actual (87,5 = 87,5) |
| Juez Claude, solo o mezclado | 94,8 y 95,8 %, pero el corrector también era Claude; gasta cuota |
| Parecido de texto (rapidfuzz) | 77 % acuerdo, 27 % falsos positivos |
| Embeddings MiniLM / modelo NLI | 65/31 y 50/46 (acuerdo / falsos positivos) |
| Embeddings Model2Vec, umbral 0,7 / 0,8 | cubre 71 / 39 %, acuerdo 87 / 90 %, falsos 6,3 / 2,3 % |
| Clasificar por audio (Essentia) | 56/41; no hay audio y la licencia no lo permite |

Model2Vec es lo único con cifras aceptables, pero ahorraría minutos de Wikidata que hoy no molestan (393 s y 0 pendientes).

### Trampas
- `data/mapeo_etiquetas.csv` no está en `main`. En GitHub las pruebas corren con la tabla vacía; en local, con la real si se han superpuesto los datos.
- Una corrección hecha a mano en ese CSV vive en `datos`: no pasa por las pruebas ni por la puerta de `main`.
- Los alias de la taxonomía mandan sobre la tabla, pero la marca «amplio» **no** alcanza a lo que Wikidata lleva al mismo subgénero.
- Reclasificar todo tarda unos 10 s en local: medir antes de tocar es barato.

### Por qué no se clasifica por audio

**Decisión: no se clasifica por audio.** Motivos: (1) el proyecto no tiene acceso a audio de los discos: solo metadatos y las vistas previas de terceros, cuyas condiciones no permiten bajarlas en masa y que no cubren todos los discos; (2) los modelos útiles (Essentia/Discogs-EffNet, MTG-Jamendo, y los de CLAP/MERT según su pesos) tienen licencia no comercial o dudosa y su coste de cómputo lo cargaría la Action; (3) no se podría medir: con 178 filas revisadas no hay con qué comparar contra la taxonomía de 54 subgéneros. **Alternativa adoptada:** el híbrido recomendado en la sección 1 (reglas con acuerdo de fuentes y juez LLM con evidencia textual). No se pide nada al usuario; solo se reabre si aparece una fuente de audio con licencia clara y una muestra con la que medir.

### TheAudioDB: solo para el género

**Pregunta:** ¿vale TheAudioDB como segunda opinión de los campos del ARTISTA (país, año de inicio, biografía), además de lo que ya aporta al género del disco?
**Medida** (muestra de 400 artistas; el código de la medida se borró el 22-dic, N9.547;
clave pública 123, mismo corte de nombre ≥ 0,86 que `enriquecer.theaudiodb`):

| Medida | Resultado |
|---|---|
| Artistas de la muestra | 400 |
| Encontrados | 153 (**37,2 %**); 4 con otro nombre (no cuentan) → 149 válidos |
| Con género | 111 |
| Con biografía | **0** |
| Acuerdo de país con MusicBrainz | **96,5 %** (111 de 115 comparables) |
| Acuerdo de año de inicio (solo grupos) | 84,6 % (55 de 65); para personas no se compara (MusicBrainz guarda el nacimiento y TheAudioDB el inicio de carrera: 33 casos) |
| País nuevo para los artistas sin país en MusicBrainz | **4,0 %** (de 100 sin país) |

**Decisión** (regla en `data/config.yaml` → `artistas.theaudiodb_decision`: acuerdo de país ≥ 95, de inicio ≥ 80 y país nuevo ≥ 10 % de los sin país): **`solo_genero`**.
Cumple los dos acuerdos pero no la ganancia (4 % < 10 %), y no aporta biografías. TheAudioDB **se queda exactamente como está** (género/estilo cuando lo demás no
resolvió, E4: 1.080 discos) y no se guarda como fuente de país, año ni biografía. Nunca se quita por esta medida. Sin verificar: los términos de uso de la clave 123 en una
web pública (N9.81-B-E4 sigue pendiente).
