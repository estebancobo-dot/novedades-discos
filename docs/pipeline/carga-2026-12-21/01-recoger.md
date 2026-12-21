# Análisis de la fase `recoger` (solo lectura; 21-dic-2026)

Qué se ha leído: `scraper/recoger.py` (959 líneas), `lectores.py`, `http.py`, `musicbrainz.py`, `volcado_mb.py`, `radar.py`, `universo.py`,
`consolidar.py`, `candidatos_io.py`, `data/fuentes.yaml` (81 fuentes, 72 activas), `data/config.yaml` (ventana, caducidad, recogida, peticiones,
enriquecimiento, volcados, humo), `.github/workflows/{semanal,volcados,universo}.yml`, `docs/arquitectura.md` (§0 bis, B.1, H, H2, N9.128-M, N9.102-1),
los 5 registros de las cargas del 20-dic (`/tmp/claude-0/s/053082893942/scratchpad/lg/{a,b,c}.log`), las 179 tareas no hechas con fase recoger, y la
foto de datos local (14-dic) y la rama `origin/datos` (al día: 21-dic 04:59).
Regla del informe: lo **medido** lleva fuente; lo **deducido** o **estimado** se dice; lo que no hay dato dice «no medido».

---------------------------------------------------------------------------------------------------------------------------------------
## 0. Lo más importante (léelo primero)

1. **Hallazgo grave (hay que comprobarlo ya): los candidatos ya no se guardan en ningún sitio entre ejecuciones.**
   - Hecho: el último commit de la rama `datos` (`3cfb3e7ce`, 20-dic 23:35, «Código de main (sincronizado)») **borra los 32 ficheros `data/candidatos/*.jsonl.gz`**
     (`git show 3cfb3e7ce --name-status`). `git ls-tree origin/datos data/` ya no los lista. Tampoco están en la caché de Actions: el paquete solo lleva
     `data/cache/http` y `data/cache/lecturas` (`semanal.yml:235`), y `data/almacen_datos.db` está fuera de git (`pipeline.py:60-61`, `.gitignore`).
     El propio código lo asume: `clasificar.py:483` dice «candidatos (solo viven en la caché de Actions, no en `datos`)», pero ninguna caché los guarda.
   - Consecuencia en `recoger.py:228-231`: `incremental = "--incremental" in args and datos_io.existe(config,"candidato")` → sin candidatos, **«incremental»
     pasa a ser «completa» en silencio** (ventana de lectura de 2 años: `lectura_desde = desde - margen`, línea 233) y `fusionar` pasa a False
     (los discos de meses atrás que una fuente ya no enseña se pierden: justo el caso de Heavy Harmonies que explica el comentario de `pipeline.py:451`).
   - Indicio de que ya ocurrió el 20-dic: la ejecución «incremental» de las 12:46 leyó `radar_listenbrainz` = **21.138 items** (a.log:546; una semana de MusicBrainz entera
     son ≈1.300 álbumes, 100 semanas ≈ 21.000), `louderthanwar` 58 min (286 páginas × 10 s de crawl-delay, a.log:563) y `wikipedia` 3.605 items. Con 21 días
     de ventana serían ≈3 páginas. **El registro no imprime ni el modo real ni `lectura_desde`** (hueco de medida; añadir una línea de log).
   - Cómo comprobarlo en 1 min: `git ls-tree origin/datos data/candidatos` (vacío = confirmado) y, en la próxima ejecución, mirar `estado_fuentes.json → lectura_desde`
     (debe ser hoy−21 días en incremental).
   - Arreglo mínimo: o bien meter `data/candidatos` + `data/almacen_datos.db` en el paquete de la caché de Actions (`semanal.yml:235`), o bien dejar de borrarlos de `datos`
     (`scraper/ramas.py sincronizar`). Y en `recoger.py` **fallar con aviso** (o al menos `log` con `##[warning]`) si piden `--incremental` y no hay candidatos, en vez de degradar en silencio.
2. **El tiempo de `recoger` sale de 3 cosas** (medido en los registros del 20-dic): leer fuentes **83 min** (la última, `radar_musicbrainz`, a las 14:10; `louderthanwar`
   13:45, `psychedelicbaby` 13:47, `radar_deezer` 13:18; las otras 68 acabaron a las 13:07 = 19 min); emparejar con MusicBrainz **237 min + 149 min** (dos ejecuciones;
   28.922 candidatos, 8.152 consultas finales, 0,343 finales/s); y Bandcamp en paralelo (600 páginas, tope alcanzado a las 19:24 en la 2.ª).
   Total `recoger` de la carga del 20-dic: 83 + 237 + 149 = **469 min ≈ 7,8 h en 2 ejecuciones de GitHub**.
3. **Dos desperdicios enormes que ningún documento ni tarea recoge bien:**
   - **Los radares ya traen el id de MusicBrainz y `recoger` lo ignora.** `radar_listenbrainz` (21.138 items) y `radar_musicbrainz` (4.177) dan `release_group_mbid`
     (en `Item.url`, `radar.py:128`/`:236`) y los datos del release-group; aun así `enriquecer_mb` (`recoger.py:462`) hace `mb.buscar(artista, título)` con búsqueda Lucene
     (1-2 llamadas × 2,39 intentos × 1,1 s). En la foto local (14-dic) **7.564 de 17.908 candidatos aceptados (42 %) vienen solo de radares**; en las 28.922 agrupaciones antes de filtrar
     el porcentaje es probablemente mayor (no medido). Pasar el mbid evita la búsqueda; con el índice del volcado (ya cargado) ni siquiera hace falta red.
   - **`radar_musicbrainz` hace ≈4.500 llamadas (65-82 min)** para sacar lo que `radar_listenbrainz` saca en ≈110 llamadas (2 min) y el índice del volcado puede sacar con 0.
     (Solape real entre ambos: no medido en la carga del 20-dic; en la foto de 6-8-dic no se puede comparar porque las ventanas eran distintas.)
4. **Dos fallos de seguridad del proyecto que hay que arreglar aunque no den velocidad:** (a) el `User-Agent` de páginas empieza por `Mozilla/5.0 (compatible; music-release-tracker-bot…)`
   y `urllib.robotparser` solo mira el trozo anterior a «/» → `mozilla`; **nunca aplica un grupo `User-agent: music-release-tracker-bot` ni su `Crawl-delay`** (comprobado ejecutándolo:
   `can_fetch(ua_mozilla)=True` y `crawl_delay=5` del grupo `*`, mientras con el token del producto da `False`). (b) Un robots.txt que responde 5xx/401/timeout se trata como «permitido» (`http.py:369-374`, G7).
5. **`Caida` nunca llega a ser estado «caída»** (bug comprobado ejecutándolo): `leer_texto` se traga `ConnectionError` (y `Caida` lo es; `lectores.py:293`) y `leer_fuente` lo convierte en
   `error` (`lectores.py:863`); el `except Caida` de `recoger.py:266` es código muerto y `caidas_para_parcial` (`recoger.py:678`) nunca salta. La prueba `test_fuentes_caida.py:72` solo comprueba que el texto
   «except Caida» está en el fichero, no que funcione.

---------------------------------------------------------------------------------------------------------------------------------------
## 1. Bloque A — Preparación, lecturas guardadas y ventana (`recoger.py:88-127, 207-247`)

**(1) Qué hace hoy.** `fase_preparar` (L207): ventana `desde = min(hoy−5 meses, 1-ene-2025)` = 2025-01-01, `hasta = hoy+6 meses`; `lectura_desde = hoy−21 d` si incremental, si no `desde−margen` (L233).
`_huella` (L88-91) = sha1(config de la fuente, `lectura_desde`, `VERSION_LECTURA`). `cargar_lectura` (L105) reutiliza `data/cache/lecturas/<id>.json` si misma huella, < 30 h y `estado == "ok"`.
**(2) Cuánto.** Con lecturas guardadas: ≈7 s para 72 fuentes (b.log, 2.ª ejecución). Caché de Actions: restaurar 690 MB → 5,5-6,1 GB, 138.315 ficheros en 14-33 s (a.log:396-417, b.log:416).
**(3) Qué falla.**
 - **Huella dependiente del día** (L91 + L233): `lectura_desde = hoy − 21 d` cambia a las 00:00 UTC → una reanudación de madrugada (`cron 04:47`) invalida **todas** las lecturas aunque tengan <30 h. Hoy lo salva la caché HTTP (20 h), que también caduca;
   si la ejecución previa acabó hace >20 h se relee todo (83 min). Debe depender del tipo de ventana (modo + días) y no de la fecha de hoy.
 - `cargar_lectura` solo acepta `ok` (L115): `aviso`, `sin_novedades` y `vacia` se releen siempre (barato con caché HTTP, pero no para fuentes con crawl-delay).
 - El silencio del §0.1 (L228-231).
 - Nada en el log dice el modo ni `lectura_desde` (L253-255 sí lo guardan en `estado_fuentes.json`, no se imprime).
**(4) Tareas.** N9.131 (lectura incremental de crawl-delay; **no cubre** el §0.1 ni la huella), N9.102-1g / N9.103-1.4 (leer/interpretar por separado: `1.3` ya hecho en código, `1.4` pendiente: «huella dividida en descarga e interpretación» es lo que arreglaría la huella),
 N9.81-A11 (duplicada con N9.102-1g), N9.81-F1-26 (angelicwarlord «saltar si no cambió»), F1-31 (Wikipedia revid), F3-47 (listas anuales no releer). **Faltan:** (i) candidatos persistentes / fallar si faltan; (ii) huella sin fecha; (iii) línea de log con modo y `lectura_desde`.
**(5) Mejoras.** Huella = sha1(cfg, modo, días_ventana, VERSION_LECTURA) — coste 3 líneas, sin dependencia nueva. Pro: reanudar a cualquier hora. Contra: ninguna.
**(6) Prueba en minutos.** `tests/test_recoger_equivalencia.py` (15 fuentes sembradas, sin red, <1 min) y `tests/test_extremo_a_extremo.py::test_relanzar_reutiliza_lo_leido` ya existen; **falta** una prueba «misma lectura, día siguiente → sigue valiendo» (parchear `dt.date.today`) y otra «`--incremental` sin candidatos → error/aviso explícito».

---------------------------------------------------------------------------------------------------------------------------------------
## 2. Bloque B — Capa HTTP (`http.py`): ritmo, robots, caché, reintentos

**(1) Qué hace.** Cubo de fichas por servidor (`_esperar` L185-199: una ficha cada `intervalo`; con 8 hilos no baja de 1,1 s a MusicBrainz, comprobado por `test_ritmo_con_hilos_nunca_baja_del_intervalo`).
`_pedir` (L431-): reintentos de red (2), 5xx (2; MusicBrainz 5, L467), 429 (2 con `Retry-After`), tope de espera total 60 s, cortacircuitos 5 fallos seguidos (MusicBrainz 30). `get` (L523-): caché en SQLite (`almacen.db`) 20 h para 200 y 404, petición condicional (ETag/Last-Modified, L545-552, **ya implementada**),
robots.txt por dominio una vez por ejecución (`_permitido` L342-380), `crawl-delay` ≤ 30 s (L361-364).
**(2) Medido (20-dic, 2.ª ejecución, `estado_pipeline.json` vía N9.128-M).** 21.138 peticiones a red, 637 desde caché (2,9 %), **0 respuestas 304**, 475 × 5xx (473 de MusicBrainz), 0 × 4xx. MusicBrainz al **96 % de su tope**: 0,875 intentos/s.
**(3) Qué falla o desperdicia.**
 - **El retroceso por 503 es local al hilo** (L467-472): un hilo duerme 3-6-12-24 s pero los otros 7 siguen pidiendo a 1,1 s; el ritmo **global** al servidor sigue siendo el máximo mientras MusicBrainz responde 503. 63 % de los intentos a MB no sirven (7.819 intentos / 3.265 finales; deducido, N9.128-M). Un enfriamiento global (subir `ultimo[host]`/intervalo ×2 tras un 503 y bajarlo poco a poco) es lo normal (AIMD) y aquí **no existe**. Tampoco se lee `Retry-After` en 503 (solo en 429, L486).
 - **Token del producto de robots** (L361, `_ua(url)` para páginas = «Mozilla/5.0 (compatible; …»): ver §0.4. Tareas F3-24 y N9.106-A12 lo recogen (pendientes).
 - **robots.txt falla abierto** (L369-374: 5xx/401/excepción → `None` = permitido). Tarea N9.81-B-R9 pendiente. Además no se guarda en disco: una petición por dominio y ejecución (≈70 en 83 min; coste pequeño).
 - **Carrera en `_permitido`** (L345 `if base not in self._robots` sin candado): dos hilos pueden bajar el mismo robots.txt a la vez (menor).
 - **Doble caché de MusicBrainz**: cada búsqueda se guarda en `almacen.db` (texto completo de la respuesta) **y** en `musicbrainz` (resumen). N9.81-B-R11 pendiente. Coste: espacio (6,1 GB de caché), no tiempo.
 - `_medir` cuenta el estado una sola vez por consulta y `red` cuenta cada intento: por eso «hallados + 5xx ≠ red». Tarea N9.103-1.1 (en_curso) pide estado de **cada intento**; sin eso no se sabe por qué el 63 % falla (¿límite por IP compartida de los runners?, ¿carga de Lucene?, ¿nuestro?).
**(4) Tareas.** Crawl-delay: **F2-01, F1-06 (duplicadas; ya implementado: `http.py:361-364`, `tests/test_crawl_delay.py`)**. ETag: **F1-25, F2-04, F3-11 (tres duplicadas; ya implementado: `http.py:545-552`, `test_http.py:120`)** + N9.106-A5 (medir el ahorro; es lo único que queda y su valor es de bytes, no de peticiones). 404 en caché: F3-12/F3-44 (implementado: `horas_404`). 406 de PopMatters: F1-07 (implementado: `robots_estados_bloqueo`). Contadores: N9.81-B-R10, N9.103-1.1.
 → Hay **≈9 tareas que ya están hechas en código** y siguen `en_curso`/`pendiente`; cerrarlas (con su prueba y verificación) limpia el plan.
 → **Falta** la tarea del enfriamiento global por 503/429 y la de `Retry-After` en 503.
**(5) Mejoras.**
 - Enfriamiento global por servidor (AIMD): pro: menos intentos inútiles, MusicBrainz deja de estar saturado (los intentos buenos suben); contra: si el límite real es por IP compartida de GitHub, la ganancia puede ser pequeña; coste 15-20 líneas + prueba con servidor simulado.
 - Subir el intervalo de MusicBrainz 1,1→1,3 s solo como experimento medido: **no** vale si el 63 % es por saturación del servidor (más lento por intento = más reintentos).
 - Concurrencia por servidor: ya hay (cubo de fichas); lo que falta es más hilos *solo donde la latencia domina* (Deezer, ver bloque E).
 - HTTP/2 o `httpx` asíncrono: no aporta (el límite es el intervalo, no el cliente). Descartado.
**(6) Prueba en minutos.** `tests/test_http.py` usa sesión simulada (`SesionCaida`, `test_n981h_rendimiento.py:94`) → añadir: «tras un 503 el siguiente intento de OTRO hilo espera más»; `test_crawl_delay.py` para el token del producto con un robots.txt simulado de dos grupos (rojo hoy); robots.txt 503/403 → no permitido.

---------------------------------------------------------------------------------------------------------------------------------------
## 3. Bloque C — Lectores de fuentes (`lectores.py`) y las 72 fuentes (`fuentes.yaml`)

**(1) Qué hace.** 5 lectores: `texto` (HTML + regex, L276), `rss` (L390), `wp_rest` (L526, API REST con `after`/`categories`/100 por página), `shopify` (L773), `sonda`; más 3 radares. `leer_fuente` (L844) convierte excepciones en estado.
Reparto de las 72 activas: 39 texto, 17 rss, 9 wp_rest, 3 shopify, 3 radares, 1 sonda.
**(2) Cuánto.** Medido a.log:494-566: 68 fuentes de páginas en 19 min (12:47→13:07, 6 hilos); camino crítico = `louderthanwar` (286 págs × 10 s) y `psychedelicbaby` (149 págs × 20 s ≈ 50 min cada una, ya con crawl-delay respetado) y los 3 radares (bloque D/E).
En estado estable «incremental real»: **no medido** (por el §0.1 no hay ninguna).
**(3) Qué falla.**
 - **G5 (lo leído se pierde si la web bloquea a mitad):** `leer_rss` (L390) y `leer_wp_rest` no capturan `ConnectionError`/`Bloqueado` por página; salen por `leer_fuente` (L859-863) y se tira `res.items` entero. `leer_texto` solo captura `ConnectionError` (L293), no `Bloqueado`. Tarea N9.81-B-R7 (P2; yo la subiría a P1: una lectura de 58 min que se pierde por un 403 en la última página es 1 h).
 - **`Caida` degradada** (§0.5).
 - `_seguir_detalles` (L615): `parar` solo para `Bloqueado`, no para `Caida`.
 - `louderthanwar` y `psychedelicbaby` son **WordPress** (RSS `?paged=N`, 10 entradas por página): `wp_rest` con `per_page=100` y `after=lectura_desde` pediría ≈ 4-6 páginas (verificado como método en 6 fuentes, `fuentes.yaml:88-253`). Con crawl-delay de 10/20 s serían 40-120 s en vez de ≈ 50 min. **Falta comprobar** que su `robots.txt` permite `/wp-json/` (1 petición; no verificado aquí, no hay red). Es la mejora de lectura con mejor relación coste/beneficio. N9.131 propone otra cosa (parar al llegar a lo ya visto), que solo sirve en incremental; la primera carga completa seguiría en 50 min.
 - Fuentes con 0 items siguen entrando cada vez: `bandcamp` (sonda, 0), `burningminds_aor` (vacía por HTTP 503, reintento secuencial a las 14:10:35, a.log:566), 2 bloqueadas/prohibidas permanentes (PopMatters 406, Regen sgcaptcha: el captcha **se respeta**, bien) y 2 prohibidas por robots (Heavy Harmonies). Tareas F1-35, F1-48, N9.103-1.7 / N9.102-1h (duplicadas), F1-04/05.
 - Reintento de fuentes vacías (L282-292): **secuencial y tras terminar todo**, así que `burningminds` reintenta a las 14:10 mientras el resto ya acabó hace 1 h (poco coste real aquí, pero se debería lanzar en el mismo `leer_una`).
**(4) Tareas** (74 de fuentes, F1-xx/F2-xx/F3-xx): son mejoras de calidad por fuente. Las que **aceleran** la carga: F1-10…F1-17 (wp_rest; varias `en_curso`), F1-26, F1-33, F2-18, F2-24, F3-47, N9.131. Las que **faltan o se contradicen:**
 - F2-02 («quitar topes y parar por fecha») y N9.131 («parar en lo ya visto») piden cosas opuestas para louderthanwar/psychedelicbaby; decidir **wp_rest** (ver arriba) y cerrar ambas.
 - F2-21/F1-46 (términos de uso de 27 webs), F1-45 y F1-34 (cláusula «uso automatizado» de Loudwire, 2097 items): **decisión de cumplimiento pendiente que bloquea una fuente**; no es de velocidad.
 - F2-12/F2-13 duplican N9.103-1.7; F3-19/F1-43/F2-22/F2-30/F1-36 son 5 versiones de «alarma de caída/frescura» (A22 ya existe, `recoger.py:130`).
**(5) Mejoras.** `wp_rest` para las dos fuentes lentas; parar por `fecha` ya existe en el lector. Para fuentes HTML sin API (`texto`), `If-Modified-Since` (ya implementado) solo ahorra bytes.
**(6) Prueba.** `tests/test_lectores.py`, `test_fuentes_wp_rest.py`, `test_lectores` de paginación con página repetida; **falta** una con 403 en la página 3 que conserve las páginas 1-2 (B-R7) y otra que fuerce `Caida` y compruebe el estado `caida`.

---------------------------------------------------------------------------------------------------------------------------------------
## 4. Bloque D — Radares (`radar.py`)

### D1. `radar_musicbrainz` (`leer_radar`, L98-134)
**(1)** Pide `release-group?query=firstreleasedate:[a TO b]` por meses (L35), parte por la mitad si hay >500 resultados (L49-60, hasta días sueltos) y pagina de 100 en 100. Filtra por `ids/nombres` de artistas de interés (`artistas_de_interes`, L69, **lee toda la caché de MusicBrainz y `discos.json` completos**; se llama 3 veces, una por radar) o por etiquetas de disco (synthwave…). 4 hilos propios (L111).
**(2)** 4.177 items; termina a las 14:10 = **≈4.500 llamadas × 1,1 s ≈ 82 min** (arquitectura §H; la cifra de llamadas es de la carga #101, **no medida el 20-dic**, solo el fin de la fuente).
**(3) Qué falla.**
 - `_paginas` devuelve `[]` si la respuesta no es 200 (L51-52) y corta la paginación en silencio (L62-63): **un 503 pierde un día/mes entero sin dejar rastro** (el estado sigue `ok`).
 - Cualquier `ConnectionError` en un hilo (p. ej. cortacircuitos) rompe `list(ex.map(...))` (L111-112) y **tira los ~65 min** (G5).
 - Sin `hilos` en `fuentes.yaml` → 4 por defecto (L111), pero el límite es el intervalo de 1,1 s, así que más hilos no ayudan.
 - En incremental el rango es hoy−21 d…hoy+180 d (≈7 meses; no medido) y no hay «ventana delta» de verdad (N9.131): vuelve a pedir meses ya leídos y sin cambios.
**(4) Tareas.** F3-40 (volcado JSON de release-group; `valida` «mismos discos o más con 0 llamadas»), F2-28 (descubrir por etiqueta), F3-39, F3-41, F3-42, N9.102-1e, N9.81-B-R5, N9.103-1.11, N9.106-A1, A13. **Cinco tareas para el mismo cambio**: unificar en una.
**(5) Opciones.**
 | Opción | Llamadas | Retraso de los datos | Pros | Contras / coste |
 |---|---|---|---|---|
 | Hoy: API por fechas | ≈4.500 (65-82 min) | 0 | exacto, al día | todo el camino crítico; pierde meses con 503 sin avisar |
 | **Índice del volcado con etiquetas y fecha** (`volcados.yml`, ya existe; añadir `tags`, `genres` y `artist-credit` al índice, hoy `escribir_reducido` los quita, `volcado_mb.py:~135`) | **0** | hasta ≈7 días (el workflow corre los domingos; MusicBrainz publica miércoles y sábado) | quita la fuente más lenta; sirve también para el emparejado | índice más grande (hoy 526.834 filas/39 MB, carga 14 s, b.log:718); hay que cubrir lo publicado esa semana con LB (2 min) |
 | Solo `radar_listenbrainz` + delta de 2 semanas de `radar_musicbrainz` | ≈300 | 0 | simple; ya existe `dias_adelante` y `desde` | hay que medir el solape LB↔MB (no medido) |
 **Recomendación:** índice del volcado con etiquetas + LB para la última semana; borrar `radar_musicbrainz` del camino crítico. Ahorro: ≈65-82 min en la carga completa, ≈15-20 min en incremental (estimado).
**(6) Prueba.** `tests/test_volcado_mb.py`, `python -m scraper.volcado_mb medir` (sin red, sobre el índice y la caché: % local y mismo MBID) y la comparación de `lecturas/radar_musicbrainz.json` frente al índice (script de 20 líneas, minutos, sin red).

### D2. `radar_listenbrainz` (L204-): 1 petición por 7 días (`dias_por_peticion`), 16-110 peticiones, **2 min** (a.log:546). Bien. Fallos: `release_tags` en `tax.alias` deja pasar casi todo el rock/pop del mundo (21.138 items de ≈103.000 álbumes del universo desde 2025, `universo_mb.json`); es un *embudo* de 28.922 candidatos que luego se descartan (22.890 → 18.082 discos). Tarea F2-27 (guardar el embudo) y N9.102-1i (menciones sin pareja 75 %). Un paso de menos: filtrar con **2 etiquetas** de la taxonomía (como hace `cobertura_universo_pct`, `validar.py:2340`) antes de convertir en candidato ahorraría consultas a MusicBrainz — decisión de producto (afecta a cobertura), **medir primero** con `universo_mb.json`.

### D3. `radar_deezer` (L137-): por cada artista de interés: búsqueda (si no hay id), `/albums?limit=50`, `/related` y luego los «vecinos». **1 hilo** (sin `ThreadPoolExecutor`), intervalo 0,25 s, presupuesto 4.000 peticiones.
**(2)** 31 min para 3.361 items (a.log:562; 12:47→13:18). 4.000 × 0,25 s = 17 min de intervalo; el resto (≈14 min) es **latencia de un solo hilo** (≈0,46 s por petición real). El límite de Deezer documentado/configurado es 4/s (config) frente a 10/s publicado (N9.128-M).
**(3) Qué falla.**
 - `res.paginas` cuenta también lo que sale de caché (L173-175 y `quedan()` L168): con la caché caliente se agota el presupuesto antes (menos artistas por carga, sin necesidad).
 - Se escribe `radar_deezer.json` **sin atomicidad** (L248: `open(p_rd,"w")`+`json.dump`; las demás cachés usan `guardar_json`) y solo al final: un SIGTERM a mitad pierde `ids`, `relacionados`, `sin_novedades` y `consultado`, y `radar_deezer.json` **no está en `persistencia.punto_control.caches`** (config.yaml:420), así que ni el punto de control lo sube.
 - `limit=50` álbumes por artista (L183): los artistas con >50 discos se cortan (F3-32 pendiente, P0).
 - Robots de Deezer: `api.deezer.com` está en `apis_documentadas` → no se consulta robots; F3-38 pide decidir sobre `Disallow: /*` (P0, es de cumplimiento).
**(4) Tareas.** N9.81-B-R6, F3-33, F3-34, F3-35, F3-36, F3-37, F2-25, F2-26, N9.103-1.5 (en_curso, P0: «≤4.000 peticiones y ≥95 % retenidos»; **ya implementado** el presupuesto y `sin_novedades_dias`; falta la medida) → **ocho tareas sobre el mismo módulo**; consolidar en 3: (a) hilos, (b) prioridad por rendimiento + presupuesto honesto, (c) paginación >50 y robots.
**(5) Opciones.** 4 hilos con el mismo cubo de fichas (intervalo 0,25 s ya impide pasar de 4/s): 31 → ≈17 min (el tope por intervalo); subir a 10/s: ≈10 min, requiere verificar cuota (tarea B-R6 lo dice). Pro: −14 a −21 min; contra: Deezer devuelve 429 si la cuota real es menor (se detecta: `_pedir` 429 → espera y reintenta, luego bloqueo, se para).
**(6) Prueba.** Con red simulada (como `NavMB`, `test_n981h_rendimiento.py:19`): 200 artistas × latencia 0,2 s, 1 hilo vs 4: tiempo y nunca <0,25 s entre inicios (ya hay `test_ritmo_con_hilos_nunca_baja_del_intervalo`). Hoy `tests/test_deezer_generos.py` no cubre el lector.

---------------------------------------------------------------------------------------------------------------------------------------
## 5. Bloque E — Emparejado con MusicBrainz (`recoger.py:408-513`, `musicbrainz.py`) — **el cuello de botella**

**(1) Qué hace.** Para cada grupo (28.922) `enriquecer_mb` (L450): filtro por descripción ajena (solo fuentes mixtas) → `mb.buscar` (`musicbrainz.py:144`): caché `rg:<artista>|<título>`; si «no encontrado» y vigente (`_no_encontrado_vigente` L171: días 10 + dispersión 0-10, ×2 por intento hasta ×4) no se pregunta; si no, **local** (`_buscar_local` L228: coincidencia exacta de título+artista normalizados en el índice) y si falla, **API** (`_buscar` L239: búsqueda Lucene limit 8; si 2+ palabras en el artista, una segunda por apellido). Luego `completar` (`_releases` L260: 1 llamada con sellos, idioma, enlaces, créditos, portada) y hasta 2 `artista()` (L293). 8 hilos (`hilos_musicbrainz`), Bandcamp adelantado en otro hilo (L485-493).
**(2) Medido (20-dic).** 1.ª ejecución: 14.235 s, 4.887 finales (0,343/s), 2,65 intentos/final (inferido). 2.ª: 8.935 s, 3.265 finales, 7.819 intentos (2,39/final, 63 % de intentos sin respuesta buena), 1.262 resueltas por el índice local (27,9 % de las búsquedas, ≈55 min ahorrados). 8,15 mil finales en total ≈ 6,5 h.
**Estimación de arranque en frío** (caché de MusicBrainz perdida): foto 13-dic = 25.493 `rg:` (7.974 «no encontrado», 17.509 encontrados de los que 16.128 con `release`) + 12.780 `art:`. Sin caché: ≈17,5 k búsquedas + 17,5 k `release` + 12,8 k `art` + 13,6 k (no encontrados × 1,7) ≈ **61 k consultas finales**; a 2,39 intentos × 1,1 s = **≈45 h**; sin desperdicio (1 intento por consulta) ≈ **19 h**. Esto es el origen de «tarda 2 días». Por eso `data/novedades.db` (caché de MB, 63 MB en git) **no se puede perder** (ver riesgo de tamaño abajo).
**(3) Qué falla o desperdicia (bugs con línea).**
 1. **Ignora el mbid que ya traen los radares** (`recoger.py:462`; `Item` no tiene campo, `lectores.py:31-52`; los radares meten el id solo en `url`). Ver §0.3. Arreglo: campo `Item.mbid_rg` (sube `version` en `data/contratos.yaml` y la huella: `claves_item`, `recoger.py:909`) y en `enriquecer_mb` usar el `rg` del índice o `release-group/<id>?inc=artist-credits` (1 llamada) en vez de la búsqueda. Para `radar_musicbrainz` hasta sobra la llamada: `_paginas` ya trae título, créditos, tipo y fecha (el mismo formato que `_resultado`, L215).
 2. **`no_encontrado` + volcado = oleada semanal** (`musicbrainz.py:161-162, 171-176`): si había índice cargado, el «no encontrado» se etiqueta con `volcado=<version>` y deja de caducar por días: «vale hasta el volcado siguiente». Pero `version = tamaño-mtime` del fichero (`volcado_mb.py` `Indice.cargar`, `ind.version`) cambia con **cada reconstrucción semanal** → **los ≈8.000 no-encontrados dejan de ser vigentes el mismo día** y pasan todos por la API (≈13.500 llamadas ≈ 3-4 h): justo la oleada que el escalonado (A10/R3) evitaba. Aún no ha pasado (la 2.ª ejecución fue la primera con índice y sus etiquetas son nuevas), **ocurrirá la primera carga tras el siguiente volcado**. Arreglo: el índice local se consulta siempre (es gratis) pero la **API solo se reintenta por la regla de días escalonados**, con o sin etiqueta. Además `version` debería ser el nombre del volcado (está en `…jsonl.gz.meta.json`, que **no** se guarda en la caché de Actions: `volcados.yml` solo guarda el `.jsonl.gz`), no el mtime.
 3. **503 sin enfriamiento global** (bloque B).
 4. **Orden de proceso arbitrario** (`recoger.py:495`: `ex.map(enriquecer_mb, discos)` en orden de inserción por fuente): si la ejecución se para por tiempo (320 min), los discos no emparejados son los «últimos» sin criterio. Ordenar antes por (próximos y recientes primero, más fuentes primero, con mbid de radar primero) hace que cualquier parada deje lo más valioso hecho.
 5. **Una excepción en un hilo tumba el emparejado entero** (`ex.map` re-lanza al consumir, L496). Las cachés se vacían por `registrar`, pero se pierde la ejecución. Capturar por disco y seguir.
 6. **`completar` no vuelve a intentar con control**: un encontrado sin `release` (1.381 en la foto) repite `_releases` en cada ejecución hasta que responde; y `creditos_por_ejecucion: 300` añade hasta 300 llamadas × 2,39 × 1,1 s ≈ 13 min por carga (N9.100). Debe tener caducidad/tope como «no encontrado».
 7. **El índice local solo acierta por coincidencia exacta** de título y artista normalizados (27,9 %). Una clave por artista + `_elegir` (mismo umbral 0,86) sobre sus release-groups cubriría variantes («Deluxe», puntuación, orden) — **no medido**; `python -m scraper.volcado_mb medir` ya calcula «cuántos y con el mismo MBID» sin red, y es la prueba que decide.
 8. **`guardar()` cada 120 s** de la caché MB (L505) es incremental (solo lo cambiado, `_guardar_almacen` L88-105): bien. Riesgo: `data/novedades.db` = 63-66 MB en git por cada punto de control (cada 30 min, a.log:722…1144: «GH001 Large files detected»); **GitHub rechaza ficheros >100 MB**: con 61 k entradas de una carga en frío o el doble de `art:` se llega. `tamano_ficheros` avisa al 70 % (`test_persistencia.py:443`); hace falta que *falle* antes (o partir/podar la tabla `cache` por servicio).
 9. `Bandcamp` es un hilo en paralelo (600 págs × 4 s = **40 min mínimos**): cuando MusicBrainz baje de 40 min, **Bandcamp pasa a ser el camino crítico**. Hoy se corta a 600 y el resto sigue en la próxima carga (bien). Subir/bajar `max_paginas_por_ejecucion` según el tiempo restante.
**(4) Tareas.** B-R3/R4/R8/R10 (en_curso: R3 escalonado **implementado y medido** en §H; R4 punto de control implementado; R8 UA hecho; R10 contadores hecho en código: **cerrar**), B-R5, N9.102-1d (hecho en código: caché en almacén), 1e, N9.103-1.11, N9.106-A1/A13 (retraso de alta; fresh-releases con/sin token), N9.128 (reformular: medir **finales buenos/s**) y las de §0.3/§5.3.2-5.3.6 que **no existen**: (a) mbid de radar, (b) `no_encontrado` + volcado, (c) orden por valor, (d) captura por disco, (e) tope de `completar`.
**(5) Opciones.**
 | Opción | Efecto | Retraso | Contras / coste |
 |---|---|---|---|
 | mbid de radar (§5.3.1) | quita búsquedas de ≥ 42 % de lo aceptado (foto 14-dic) | 0 | cambio de contrato de `Item`, 3 ficheros |
 | Índice por artista con `_elegir` | más del 27,9 % local (no medido) | hasta 7 d | índice más grande |
 | Enfriamiento global 503 | baja el 63 % de intentos perdidos (si es nuestro) | 0 | puede no cambiar nada si el límite es de IP compartida |
 | Volcado de `release` (no de release-group) para sellos/idioma/enlaces | quitaría los 17,5 k `_releases` del arranque en frío | 7 d | tamaño no verificado (varios GB); sin dato de su coste |
 | `musicbrainz-docker` local | 0 límite | 0 | decenas de GB: descartado (ya en §B.1) |
 | Subir el intervalo | nada | — | prohibido por la regla (≤1/s ya se cumple a 1,1 s) |
**(6) Prueba en minutos.** `tests/test_n981h_rendimiento.py` ya simula MusicBrainz (`NavMB`) y cuenta llamadas: añadir (i) mismo conjunto con y sin mbid → llamadas; (ii) un `no_encontrado` etiquetado con volcado A y volcado B → 0 llamadas el día del cambio; (iii) 503 persistente → intentos totales por final. Prueba de equivalencia `test_recoger_equivalencia.py` ejecuta `--sin-mb`: **no cubre el emparejado**; falta una versión con `NavMB` y 5 discos (salida congelada).

---------------------------------------------------------------------------------------------------------------------------------------
## 6. Bloque F — Agrupar, reglas, menciones, escribir (`recoger.py:320-693`)

**(1)** Agrupa por `clave(artista, título)` (L373), aplica EP/reedición/ventana en origen (L383-404); después de MusicBrainz: fecha (MB exacta > fuente > MB aprox > reseña), EP/single, tipos, alfabeto no latino (L564, N9.107), idioma (L566), `_disco` construye el registro; menciones por índice de palabras (L927-949, 0,1 s medido); escribe candidatos (L654, atómico vía `candidatos_io`), descartados, `estado_fuentes.json` y `listas_anuales.json`.
**(2)** 28.922 agrupaciones en 33 s (a.log:711, b.log:717); menciones 1.087/1.956 emparejadas (55,6 %); escritura final ≈ 3 s (b.log:1309-1310). Sin coste relevante.
**(3) Qué falla.**
 - `idioma_desconocido: mantener` (config.yaml:165): si MusicBrainz no contesta (503 agotados o cortacircuitos 30 seguidos → `Caida` → `ConnectionError` → `None`, `musicbrainz.py:127`) el disco entra **sin tipo, sin idioma y sin créditos**; no se re-emparejará hasta la próxima carga y la única señal es `estado_fuentes.musicbrainz.bloqueado`/`hosts_caidos`. Un contador «discos aceptados sin comprobar en MusicBrainz» en `estado_fuentes` + comprobación de `validar` evitaría publicar mal.
 - Los duplicados que MusicBrainz une por mbid se consultan dos veces (dos claves, mismo disco) y `consolidar.unir_duplicados` (en `clasificar`, no aquí) los une después: coste pequeño pero medible (no medido).
 - `fase_escribir` solo escribe al final (L654): una parada a mitad de `fase_enriquecer` no deja candidatos parciales. Hoy es aceptable porque la reanudación reutiliza `lecturas` + caché MB (la 2.ª ejecución lo demostró: 7 s de lectura + 33 s de agrupar + 15 s de cargar el índice + el resto del emparejado); pero cada reanudación **repite agrupar y recorrer 28.922 discos cacheados** (b.log:719-740: 350 discos en 100 s al principio).
 - Carga del índice 14 s (b.log:718) y `artistas_de_interes` ×3 (cada radar lee toda la caché MB y `discos.json`): N9.103-1.12.
**(4) Tareas.** N9.102-1g/N9.103-1.3 (hecho en código: `fase_*`), N9.103-1.8, 1.9 (hecho: contratos), 1.10 (hecho: config), 1.12, N9.107 (en curso P0: filtro de alfabeto **ya está en L564**; falta confirmar con una carga que `discos.json` no tenga alfabeto no latino ni ids de <3 caracteres: `_slug` L801 ya añade huella), N9.132 (clave de TheAudioDB con «www.»: es de enriquecer).
**(5)** Marcar «sin comprobar en MusicBrainz» y reintentar solo esos con prioridad en la siguiente carga.
**(6)** `test_recoger_equivalencia.py`, `test_recoger_config.py`, `test_recoger_aportacion.py`, `test_menciones_rapidas.py`, `test_alfabeto_no_latino.py`, `test_consolidar.py`, `test_candidatos_io.py`: cubren esto; **falta** el caso «MusicBrainz caído → disco sin comprobar queda marcado».

---------------------------------------------------------------------------------------------------------------------------------------
## 7. Bloque G — Workflows de volcado: `volcados.yml`, `universo.yml`, `volcado_mb.py`, `universo.py`

**(1)** `volcados.yml` (semanal, domingo 06:41 UTC, 90 min): lee `LATEST` de `data.metabrainz.org/.../json-dumps/`, baja `release-group.tar.xz` (~1 GB, **tamaño no verificado hoy**) en streaming con la capa HTTP del proyecto (robots, intervalo 2 s por host, bloqueo), guarda solo Album/EP desde 2023 (`escribir_reducido`) → 526.834 filas / 39 MB, y lo cachea con clave `volcado-mb-<nombre>`. `semanal.yml:89-95` lo restaura con `restore-keys: volcado-mb-`.
`universo.yml` (mensual, día 8, 150 min): baja `mbdump.tar.bz2` (~8 GB) en streaming, cuenta álbumes/mes y los de nuestros géneros → `data/universo_mb.json` (103.347 álbumes desde 2025; 7.737 con etiquetas nuestras, generado 8-dic). **Solo lo usa `validar.cobertura_universo`**; `recoger` no lo lee.
**(2) Tiempos.** Cargar el índice en la carga: 14 s (b.log:718). Descarga del volcado y de universo: **no medido** (no hay registros en `lg/`; los workflows no escriben tiempos en el resumen salvo el `meta.json`: añadir `segundos`).
**(3) Qué falla / sobra.**
 - La **1.ª ejecución del 20-dic no encontró índice** (`Cache not found for input keys: volcado-mb-no-existe, volcado-mb-`, a.log) y la 2.ª sí (`volcado-mb-20261219-001001`): el workflow no se había ejecutado antes de la carga. Pérdida medida: ≈66 min (§N9.128-M). **Una carga no debe empezar sin índice** o debe avisar en rojo (N9.103-1.11 lo pide como comprobación, no como puerta).
 - El `version` del índice es `tamaño-mtime` (§5.3.2) y el `.meta.json` no viaja con el índice.
 - **Dos descargas distintas de datos solapados** (`volcado_mb.py` = JSON release-group 1 GB; `universo.py` = tablas 8 GB): el índice con `tags`+fecha de la primera podría **sustituir** a `universo.py` (misma finalidad: contar álbumes por mes y por etiqueta) y ahorrar 8 GB/mes. Contra: el índice solo tiene Album/EP desde 2023 y `universo` mide desde 2025 de «Album» sin secundarios: se solapan; hay que añadir `secondary-types` (ya está en `escribir_reducido`).
 - `Indice.cargar` indexa todo en memoria (526 k filas → ≈ cientos de MB de RAM: no medido) y normaliza cada fila: 14 s; aceptable.
**(4) Tareas.** N9.81-B-R5, F3-40, N9.102-1e (borrar `volcado_mb.py` y pasar a tabla `mb_universo`), N9.103-1.11, N9.106-A1 (retraso de alta: **la medida que decide cuánto puede valer un «no encontrado» del volcado**), A13, A3 (Discogs CC0), A4 (resolver Wikipedia por P436), A8-A10. Dos contradicciones: N9.102-1e «borrar `volcado_mb.py`» frente a N9.81-B-R5 «usarlo»; y el plan de **tabla** `mb_universo` en `almacen.py` depende de las migraciones 3-4 que «no se han probado en humo» (§0 bis).
**(5)** Ejecutar `volcados.yml` **antes** de cada carga completa (`workflow_run` o paso previo con la caché ya comprobada) y fallar si falta.
**(6)** `tests/test_volcado_mb.py`, `tests/test_universo.py`; el índice se puede probar con un trozo de 25 MB (`curl -r 0-25000000`, ya documentado en `volcado_mb.py:1-7`) en <1 min.

---------------------------------------------------------------------------------------------------------------------------------------
## 8. Bloque H — `consolidar.py`, `candidatos_io.py`

`consolidar.unir_duplicados` corre en `clasificar` (no en `recoger`) y es O(grupo²) por artista (`consolidar.py:136-152`): sin coste relevante (clasificar tarda 17 s). `candidatos_io` (trozos mensuales `.jsonl.gz`, escritura atómica con renombrados, `recuperar` tras corte): correcto y con pruebas (`test_candidatos_io.py`, `test_n981h_rendimiento.py:153`). El único problema es **de persistencia entre ejecuciones** (§0.1) y N9.102-1h (sacar `candidatos_io` y `cache/*` de git) **debe diseñarse junto con el arreglo del §0.1**: si se sacan de git, hay que guardarlos en la caché de Actions o en el almacén que sí viaja.

---------------------------------------------------------------------------------------------------------------------------------------
## 9. Tareas de `data/tareas.yaml` (fase recoger no hechas): resumen de limpieza

Total de ids revisados: 179 no hechos con fase recoger. Agrupados:
 - **Ya hechas en el código (cerrar tras su prueba y `verificacion`)**: F2-01, F1-06 (crawl-delay), F1-25, F2-04, F3-11 (ETag), F3-12, F3-44 (404 en caché), F1-07 (406), F1-10, F2-03, N9.95 (wp_rest), N9.81-B-R2/R3/R4/R8/R10, N9.103-1.5 (presupuesto Deezer), N9.103-1.1 (métricas; faltan estados por intento), F3-02 (caída; **pero rota**, §0.5), N9.99.
 - **Duplicadas** (mismo cambio, 2-8 ids): volcado/índice (B-R5, F3-40, N9.102-1e, 1.11, A1, A13); radar Deezer (B-R6, F3-33…F3-37, F2-25/26, 1.5); limpiar fuentes (N9.102-1h, N9.103-1.7, F1-35, F1-48); alarma de caída (F1-36, F1-43, F2-22, F2-30, F3-19); partir `main` (N9.81-A11, N9.102-1g, N9.103-1.3, 1.4).
 - **Contradicciones**: N9.102-1e (borrar `volcado_mb.py`) vs B-R5 (usarlo); F2-02 (quitar topes) vs N9.131 (parar en lo ya visto) para las fuentes con crawl-delay; N9.102-1h (candidatos fuera de git) sin plan de dónde viven.
 - **Faltan** (no existen): (1) candidatos persistentes / fallar si faltan [§0.1]; (2) huella sin fecha [§1]; (3) enfriamiento global por 503 + `Retry-After` en 503 [§2]; (4) mbid de los radares → `Item` [§5.3.1]; (5) `no_encontrado`+volcado sin oleada y `version` por nombre de volcado [§5.3.2]; (6) orden de emparejado por valor + captura por disco [§5.3.4-5]; (7) `completar` con tope/caducidad [§5.3.6]; (8) `Caida` realmente «caída» + prueba de comportamiento [§0.5]; (9) token de producto en robots [§0.4]; (10) `wp_rest` para louderthanwar/psychedelicbaby; (11) `radar_deezer.json` en `punto_control.caches` y escritura atómica; (12) línea de log con modo/`lectura_desde`; (13) puerta «no empezar sin índice de volcado».
 - **De cumplimiento que bloquean fuentes** (no de velocidad; decidir con el usuario): F1-34/F1-45/F2-21 (Loudwire «uso automatizado», vetos de IA), F3-38 (Deezer robots `Disallow: /*`), F1-04/05 (Heavy Harmonies), N9.106-A7 (corregir el motivo de AOTY/Metacritic: «términos/desafío», no `robots`).

---------------------------------------------------------------------------------------------------------------------------------------
## 10. Cómo probar todo en minutos (qué existe y qué falta)

| Qué | Cómo | Tiempo | Existe |
|---|---|---|---|
| Lógica de `recoger` sin red (15 fuentes sembradas, salida congelada) | `pytest tests/test_recoger_equivalencia.py` | <1 min | Sí |
| Cadena completa y relanzar reutiliza lecturas | `pytest tests/test_extremo_a_extremo.py` | <1 min | Sí |
| MusicBrainz con red simulada (llamadas por disco, volcado, no-encontrado) | `tests/test_n981h_rendimiento.py` (`NavMB`) | segundos | Sí (ampliar con mbid, 503 global, versión del volcado) |
| HTTP: ritmo con hilos, 503/429, robots, crawl-delay, ETag | `tests/test_http.py`, `test_crawl_delay.py` | segundos | Sí (falta token del producto y robots 5xx) |
| Corte a mitad y reanudación | `tests/test_persistencia.py::test_sigterm_a_mitad_de_fase_vacia_las_caches_y_sale_con_75` + `test_parada_por_tiempo…` | segundos | Sí (falta «recoger incremental sin candidatos») |
| Índice del volcado: % local y mismo mbid | `python -m scraper.volcado_mb medir <índice> <caché mb>` con un trozo de 25 MB | minutos, sin red | Sí (es la prueba que decide el índice por artista) |
| Todas las fases con poco volumen en GitHub | Action `modo=humo` (`config.yaml:612-640`: 14 días, 8 fuentes incluidos los 3 radares y Bandcamp, tope 25 min, `max_llamadas_musicbrainz: 600`; rama `datos-humo`) | ≤25 min | Sí; es el ensayo previo obligatorio antes de la carga completa |
| Una sola fuente o un tramo | `--solo=ID --fechas=AAAA-MM-DD:AAAA-MM-DD` (inputs `solo`/`fechas` en `semanal.yml`) | min | Sí |
| Carga de 1 semana real con caché | `modo=incremental` tras arreglar §0.1 | ≈1-2,5 h | — |
| Qué NO se puede probar en local: `robots.txt` reales, límites de MusicBrainz/Deezer, tiempos de GitHub. Siempre en Action. | | | |

---------------------------------------------------------------------------------------------------------------------------------------
## 11. Lista ORDENADA de cambios mínimos (para `recoger` < 3 h en carga incremental)

Orden = de más a menos valor/seguridad. «Ahorro» = estimado salvo que diga medido.

| # | Cambio | Dónde | Ahorro / razón | Prueba |
|---|---|---|---|---|
| 1 | **Persistir los candidatos entre ejecuciones** (caché de Actions con `data/candidatos` + `almacen_datos.db`, o dejar de borrarlos de `datos`) y **fallar/avisar** si piden `--incremental` sin ellos; imprimir modo y `lectura_desde` | `semanal.yml:235`, `scraper/ramas.py`, `recoger.py:228-233, 253` | Sin esto la «incremental» es completa (83 min de lectura + más emparejado) y puede **perder discos** | nueva: incremental sin candidatos → error; con candidatos → `lectura_desde = hoy−21` |
| 2 | **mbid de radar → `Item` → saltar la búsqueda** (índice local por id o `release-group/<id>`) | `lectores.py:31`, `radar.py:128,236`, `recoger.py:462`, `contratos.yaml` (subir versión) | ≥ 42 % de lo aceptado sin búsqueda; ≈ −1,5…−2,5 h de emparejado en la carga (estimado) | `NavMB` con y sin mbid |
| 3 | **Arreglar «no encontrado» + volcado** (API solo por días escalonados; índice local siempre; `version` = nombre del volcado en `meta.json` dentro de la caché) | `musicbrainz.py:161-176`, `volcado_mb.py` `Indice.cargar`, `volcados.yml` | Evita una oleada de ≈ 8.000 búsquedas (≈ 3-4 h) en la primera carga tras el siguiente volcado | `NavMB` con dos versiones |
| 4 | **Sacar `radar_musicbrainz` del camino crítico**: índice con `tags` + fecha, o solo delta de 2 semanas + LB | `volcado_mb.py` (`escribir_reducido`), `radar.py:98`, `fuentes.yaml:800` | −65…82 min en completa; ≈ −15…20 min incremental | `volcado_mb medir` + comparar con `lecturas/radar_musicbrainz.json` |
| 5 | **`radar_deezer` con 4 hilos** (mismo cubo de fichas), escritura atómica y en `punto_control.caches`; contar solo red en el presupuesto | `radar.py:137-250`, `config.yaml:420` | −14 min (31→≈17) | simulada: tiempo y ≥0,25 s entre inicios |
| 6 | **`wp_rest` en `louderthanwar` y `psychedelicbaby`** (si su robots lo permite: 1 petición) | `fuentes.yaml:748, 766` | −48 min y −50 min **en la primera carga completa** (son ya el camino crítico #2 y #3) y en incremental | `test_fuentes_wp_rest.py` + `--solo=` en Action |
| 7 | **Enfriamiento global por 503/429** y `Retry-After` en 503; guardar estado de **cada intento** | `http.py:467-486`, `_medir` | Si el 63 % de intentos perdidos es nuestro: −0…−4 h (N9.128-M); si es de IP compartida: 0, **pero se aprende por qué** | servidor simulado |
| 8 | **Capturar por disco/por página** (emparejado, radar MB, rss/wp_rest) y conservar lo leído al bloquear (B-R7); orden de emparejado por valor | `recoger.py:495`, `lectores.py:390,526`, `radar.py:111` | Evita perder 1-3 h por un fallo suelto; una parada deja lo valioso hecho | 403 en página 3; excepción en un disco |
| 9 | **Corregir token de producto de robots**, robots 5xx = no leer, `Caida` real | `http.py:361,369-374`, `lectores.py:293,863`, `recoger.py:266` | Cumplimiento (regla del usuario: respetar `robots.txt`) | robots simulado de dos grupos |
| 10 | **Huella sin fecha**; índice del volcado obligatorio antes de la carga (puerta) | `recoger.py:88-91`, `semanal.yml:89`, `volcados.yml` | Reanudar a cualquier hora sin releer 83 min; evita perder ≈66 min | día siguiente → sigue valiendo |
| 11 | Topes de `completar` (créditos 300/carga, fallidos) y `novedades.db` <100 MB (fallar al 90 %) | `musicbrainz.py:181-195`, `test_persistencia.py:443` | ≈13 min/carga; evita un `push` rechazado | |
| 12 | Cerrar tareas ya hechas/duplicadas (§9) y reformular N9.128 («finales buenos por segundo») | `data/tareas.yaml` | Plan limpio y honesto | `tests/test_tareas.py` |

**Cuánto tarda recoger tras estos cambios (estimado, no medido):**
 - *Incremental con caché y candidatos persistentes:* preparar 2 min + leer 20-30 min (Deezer 17 min es lo más largo; louderthanwar/psychedelicbaby 2 min vía REST) + emparejar 25-45 min (≈ 900 reintentos de «no encontrado» y ≈ 100-300 nuevos, con mbid de radar y menos intentos perdidos) + Bandcamp en paralelo (hasta 40 min, pasa a ser el límite si MB baja de ahí) + reglas/escribir 2 min ⇒ **≈ 1-1,5 h** (hoy, estimado en N9.128-M: 1,3-3,5 h; medido sin incremental real: ninguno).
 - *Primera carga completa con la caché de MusicBrainz intacta (la de git `datos`):* hoy **469 min medidos** (83 + 237 + 149, dos ejecuciones). Con los cambios 2-6: leer ≈ 20-25 min + emparejar ≈ 1,5-2,5 h + reglas 3 min ⇒ **≈ 2-3 h, una sola ejecución de GitHub (< 320 min)**.
 - *Primera carga desde cero, sin caché de MusicBrainz:* ≈ 61 k consultas finales = **≈ 45 h hoy, ≈ 19 h como mínimo teórico** a 1 intento por consulta, **≈ 8-12 h** si el índice local resuelve ≈ 50 % de las búsquedas y el mbid de radar el resto de los candidatos de radar (no medido), y solo con el volcado de `release` (sellos/idioma/enlaces) bajaría de ahí. **No hay forma de cumplir ≤1 petición/s y ser menos de ≈ 8 h en frío**: lo importante es **no perder `data/novedades.db`** y mantener su tamaño <100 MB (§5.3.8).

## 12. Lo que no he podido medir (honesto)
 - Modo real de las ejecuciones del 20-dic (el log no lo imprime; indicios fuertes de «completa»).
 - Llamadas de `radar_musicbrainz` y `radar_deezer` el 20-dic (solo la hora de fin); solape de LB con MB; porcentaje exacto de candidatos con mbid de radar entre las 28.922 agrupaciones.
 - Estado (503/429/red) de cada intento a MusicBrainz; latencia real por llamada; coste de cada subida a git (≈ cada 30 min; 64-66 MB).
 - Tamaño y tiempos de descarga de `release-group.tar.xz` y `mbdump.tar.bz2` (sin registros de `volcados.yml`/`universo.yml` en `lg/`).
 - Si `louderthanwar` y `psychedelicbaby` permiten `/wp-json/` en su `robots.txt` (sin red aquí).
 - Memoria de `Indice.cargar` con 526 k filas.
