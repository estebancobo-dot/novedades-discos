# (a) Motor de «enriquecer»: peticiones, ritmo, guardado y caducidad — 26-dic-2026

Código revisado: `main`/rama en 612bd0eb23; los ficheros de esta parte no han cambiado hasta f52a90f75a (solo una línea ajena de `config.yaml`). Nada del repositorio se ha tocado. No se ha contactado con ningún servicio de música: todo va contra un servidor falso local.
«Reproducido» = ejecutado con el código real (`fallos.py`, `repite.py`, `mutantes.py`). «Leído» = solo leído.

## 1. Línea a línea

### `scraper/enriquecer.py` (239, entero)
| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-30 | Texto e imports | Correcto. El texto omite Tidal, reseñas, canciones y portadas, que también hace |
| 33-44 | Acumula etiquetas sin repetir | Correcto, probado. Consecuencia: una etiqueta equivocada no se quita nunca |
| 47-55 | Un disco que falla se aparta | Correcto. Guarda tipo y mensaje, no la traza: con un fallo real no se sabe en qué línea fue |
| 61-82 | Prepara servicios y cachés | **Fallo F7** (por comun.py:19). Lee 30 MB de JSON, el almacén de MusicBrainz y Bandcamp en memoria |
| 84-87 | Guardar | Correcto |
| 89-106 | Pasos de cada disco | Correcto. Clasifica el mismo disco hasta 3 veces. Sale en la 98 si ya tiene género: por eso Tidal solo mira una parte |
| 108-115 | Reseñas del agregador | Duda (leído): `leer_agregador` no captura `ConnectionError`; con esa web caída, el disco entero se aparta sin Deezer ni género. 15 discos |
| 117-130 | Ficha y canciones de Deezer | **Fallo F8** en 129 |
| 132-141 | Portada | Correcto |
| 143-169 | Etiquetas | Correcto. `d.get("enlaces", {}).get` (155) fallaría con `enlaces: null`; hoy, 0 de 28.085 |
| 171-175 | Precarga Wikidata en lotes | Correcto. Se queda fuera quien recibe su artista después, en la línea 92 o 146: va de uno en uno |
| 178-205 | Recorrido con 6 hilos | Correcto. **Duda F10**: el orden de 185-186 junta los que esperan a TheAudioDB. Un corte pierde hasta 2.000 discos de candidatos, no las respuestas |
| 208-216 | Estado | Fallo ya conocido (N9.671): al reanudar solo cuenta la 2.ª pasada (846 de 7.835 peticiones a Deezer) |
| 219-235 | `main` | Correcto. Sin `try/finally`: una excepción fuera de un disco pierde hasta 60 s de respuestas (leído) |

### `scraper/servicios/__init__.py` (14, entero)
Reexporta y junta cinco clases. Correcto. Herencia múltiple con una sola caché y un solo candado de nombres: funciona, sin choques.

### `scraper/servicios/comun.py` (110, entero)
| Líneas | Qué hace | Veredicto |
|---|---|---|
| 17-29 | Carga y contadores | **F7**: JSON roto = la fase no arranca. `+= 1` de `Counter` entre hilos no es atómico (leído, efecto mínimo) |
| 31-37 | Guardar cada 60 s | Correcto, pero son 1,2 a 1,4 s por escritura (hasta 3,6 con la máquina cargada) |
| 39-46 | Guardar con 5 intentos | Sobra: `dict(cache)` es una copia de una vez y el error que espera no salta; si saltara 5 veces, no guardaría **y no avisaría** |
| 48-52 | Contar | Sobra 50-51: solo existe porque una prueba crea el objeto sin `__init__` |
| 54-78 | Pedir JSON | **F1** (no mira `error`), **F2** (un corte no suma en `consultas`) |
| 80-89 | Avisos | **F2**. Además `vacias` no puede saltar con Deezer: su vacío es `{"data":[]}`, no `{}` |
| 92-102 | «No existe» | Correcto. Los 60 días (94) no están en `config.yaml`: están escritos en el código |
| 104-110 | Respuesta guardada «sin mirar su edad» | **F1**: puede devolver el error de cuota guardado |

### `scraper/http.py` (452, entero)
| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-42 | Escritura atómica | Correcta. Sin `fsync`: aguanta la muerte del proceso, no un apagón. Un corte deja el `.tmp` de 30 MB (20 de 20; git lo ignora) |
| 45-60 | robots contradictorio | Correcto |
| 63-93 | Errores y respuesta | Correcto |
| 96-103 | Retry-After | **F4**: con fecha se ignora |
| 106-126 | Texto, clave, tabla con turno | Correcto |
| 129-182 | Reintentos | **F1** en 152, **F3** en 173, **F5** en 182 |
| 185-217 | Preparación | Correcto. Una sesión de requests entre hilos funciona, aunque requests no lo garantiza |
| 219-254 | Ritmo | Correcto (separación mínima medida: 113-127 ms para 125). **F5**: el descanso se mira una vez, antes de ponerse en la cola |
| 256-281 | Retroceso, cuentas, cortacircuitos | Correcto. Duda: a los 5 fallos la web se da por caída toda la carga y no se vuelve a probar |
| 283-328 | robots.txt | Correcto |
| 330-354 | Bloqueo y caída | Correcto |
| 356-383 | Qué se guarda | **F1**: el error de cuota pasa y se guarda 20 h |
| 385-413 | Pedir | Correcto. No usa `X-Discogs-Ratelimit-Remaining` (leído). **F6**: el límite de 30 s es por lectura, no total |
| 415-452 | get, post, flujo | Correcto |

### Configuración
- `config.yaml` 77-143, 145-161, 397-430 y contratos.yaml 12-33: leídos. 124 y 127 (120 s) **no pueden cumplirse nunca**: manda el tope total de 60 s de la 129 (F3).
- 11-15 dice ser «la única fuente» de caducidades y no lo es: hay 6 más en 403-427 y una en el código.
- `contratos.yaml:15`: `enriquecer` solo declara candidatos; no figuran `etiquetas_extra`, `bandcamp` ni `estado_fuentes`. No se pierden al cortar porque están en `persistencia.punto_control.caches` (557), salvo `estado_fuentes`.

### Fallos
| | Dónde | Entrada → qué pasa | Estado |
|---|---|---|---|
| **F1** | comun.py:72, http.py:363-375 y 357, deezer.py:124, 167 y 189 | Deezer contesta 200 `{"error":{"code":4}}` → el disco queda como «no está», las canciones como lista vacía **para siempre** (deezer.py:183: `all([])` es cierto) y el error se reutiliza 20 h | Reproducido. En los datos: 10 listas vacías guardadas, y las 10 son discos de 7 a 15 canciones según su propia ficha. La causa exacta de esas 10 no se puede demostrar |
| **F9** | deezer.py:158-164 | Deezer funde fichas: se pide la 111 y contesta la 222. Lo guardado nunca coincide y se vuelve a pedir en **cada** carga | Reproducido. 474 discos de hoy: 474 peticiones de más por carga, 1 min de ritmo. No estaba apuntado |
| **F2** | comun.py:63-65 y 80-89 | Servicio caído del todo: 200 preguntas, 200 fallos, `consultas` 0 → **ningún aviso**. Bloqueado: tampoco (solo sale en `bloqueos`) | Reproducido. Peor que lo apuntado en N9.671: el aviso ni se escribe |
| **F3** | http.py:173 con config 124 y 129 | 429 con `Retry-After: 70` → no espera y da la web por bloqueada toda la carga, en 0,13 s y 1 petición | Reproducido |
| **F8** | enriquecer.py:128-129 | Disco con canciones incompletas y Deezer sin contestar → canciones `[]` | Reproducido; hoy 0 de 20.171 discos en ese caso |
| **F4** | http.py:99-103 | `Retry-After` con fecha → espera 20 s fijos, pida lo que pida | Reproducido (con 20 s fijos tarda 61-81 s en 12 preguntas; pidiéndole 3 s, las demás 6-7) |
| **F7** | comun.py:19 | `etiquetas_extra.json` a medias → la fase no arranca | Reproducido; poco probable, la escritura es atómica |
| **F10** | enriquecer.py:185-186 | Los artistas nunca preguntados van primero → los 6 hilos esperan a TheAudioDB y Deezer se para | Solo en simulación: 56,9 s frente a 43,1 (suelo) sin ese orden |
| **F5** | http.py:237-247 | Tras un 429 salen aún 3 o 4 peticiones de los hilos ya en cola | Reproducido; leve |
| **F6** | http.py:392 | Servidor que gotea: con límite de 1 s tardó 6 s; no hay máximo | Reproducido; leve |
| **F11** | util.normalizar + deezer.py:125 | Título o artista en japonés, cirílico… → `similitud` da 0 consigo mismo: nunca se encuentra | Reproducido. 103 candidatos, 87 publicados; 256 de 256 guardados como «no está» |
| **F12** | 3 prefijos de la caché | `dgr:`, `it:`, `sinp:`: 2.994 entradas (183 KB) que ningún código lee. Y 3.882 fichas de discos que ya no están | Medido |

**Arreglo probado** (`arreglo.py`, copia en `parche/`): F1, F2, F3, F4 y F9 con unas 15 líneas. Los casos pasan (F2 para caídas, no para bloqueos) y las pruebas de los 13 ficheros siguen en verde.

### Pruebas (leídas enteras: test_enriquecer_pasos, _datos, _n9307, _avisos_404, test_servicios_sueltos, test_http, red_falsa; test_servicios, casi toda; test_deezer_generos hasta la 75)
Roturas a propósito: 39, una a una (`mutantes.log`, con 13 ficheros; las que escaparon, también con otros 10: `mutantes2.log`). **Cazadas 20, escapan 19.** Pasan aunque el código esté roto:
- **`test_429_espera_y_reintenta_antes_de_bloquear`** (test_http.py:38): ignorando `Retry-After` por completo, sigue en verde (5 de 5). Nadie comprueba que se respete.
- **`test_muchos_hilos_a_la_vez_encuentran_siempre_la_pagina_guardada`** (test_http.py:424): quitando el arreglo que dice vigilar (N9.666), en verde 5 de 5.
- **`test_e6_avisa_si_un_servicio_contesta_vacio…`**: usa `{}` como vacío de Deezer; Deezer nunca contesta eso.
- Escapan también: 1 solo hilo en lugar de 6; Bandcamp sin turno; 504 sin reintentar; el tope total de espera y su suma; no poner a cero los fallos seguidos; pedir sin límite de tiempo; `_guardada` aceptando un 404; el 404 de otra petición; caducidad larga más corta que la normal; quitar `Vary`.
- Cuatro no son fallos de las pruebas: el bucle de 5 intentos (código muerto), los dos topes de 120 s (inalcanzables) y WAL.
- No comprueban: respuesta de cuota, disco fundido, servicio caído, Retry-After largo o con fecha.
- `test_enriquecer_n9307._main` no cambia la ruta de Bandcamp: **escribe en el `data/cache/bandcamp.json` de verdad** (visto en la copia). Si coincide con una carga local, puede pisarla.

**Sin leer enteros:** test_servicios.py (radar, por encima), deezer/discogs/tidal/wikidata/theaudiodb.py (leídos, pero los juzga la parte b), almacen.py (desde la 480), y de las otras pruebas que importan `http` solo se ejecutaron 15.

## 2. Alternativas (PyPI, 26-dic-2026)
| Pieza | Probadas | Solo miradas |
|---|---|---|
| Pedir | [requests](https://pypi.org/project/requests/) 2.34.2 (14-may, Apache; hoy) · [httpx](https://pypi.org/project/httpx/) 0.29.0 (26-nov, BSD) · [httpx2](https://pypi.org/project/httpx2/) 2.13.1, la instalada (la última es 2.18.2, 23-dic, BSD) · [aiohttp](https://pypi.org/project/aiohttp/) 3.14.5 (11-oct, Apache/MIT) · [niquests](https://pypi.org/project/niquests/) 3.21.6 (21-dic, Apache) · [pyreqwest](https://pypi.org/project/pyreqwest/) 0.17.0 (18-dic) · [urllib3](https://pypi.org/project/urllib3/) 2.8 (MIT) | pycurl 7.49.1; scrapy 2.20.0; zapros 0.30.0; curl_cffi y rnet, descartadas: imitan navegadores |
| Reintentar | Lo propio · Retry de urllib3 · [tenacity](https://pypi.org/project/tenacity/) 9.2.1 (7-oct, Apache) · [stamina](https://pypi.org/project/stamina/) 26.2.0 (15-nov, MIT) | httpx-retries 0.6.0, aiohttp-retry 2.9.1 (2024), backoff (2022, parada), pybreaker 1.4.1 |
| Ritmo | [pyrate-limiter](https://pypi.org/project/pyrate-limiter/) 4.6.0 (26-nov, MIT; hoy) · [aiolimiter](https://pypi.org/project/aiolimiter/) 1.3.0 (7-sep, MIT) · [requests-ratelimiter](https://pypi.org/project/requests-ratelimiter/) 0.10.0 (22-abr, MIT) · el de niquests | limits 5.8.0 |
| Guardar | JSON (hoy) · [orjson](https://pypi.org/project/orjson/) 3.13.0 (7-oct) · SQLite con nuestro `almacen.py` · [diskcache](https://pypi.org/project/diskcache/) 5.6.4 (15-dic, Apache) · [lmdb](https://pypi.org/project/lmdb/) 3.0.0 (2-oct, OLDAP) · [duckdb](https://pypi.org/project/duckdb/) 2.0.1 (20-nov, MIT) · [requests-cache](https://pypi.org/project/requests-cache/) 1.4.0 (16-dic, BSD) · [hishel](https://pypi.org/project/hishel/) 2.1.0 (5-dic, BSD) | cashews, sqlitedict (2022), sqlite-utils |

## 3. Pruebas
Servidor: `servidor.py`. Tiempos de guardar, cliente solo y fase, con la máquina libre (09:40-10:00); la tabla de escenarios se hizo compartida (mide aciertos, no velocidad; repetidos en libre los casos dudosos).

**Pedir, cliente solo** (`clientes.py`: 3.000 peticiones, 16 a la vez, 20 ms): requests 737/s, aiohttp 733, httpx 720, niquests 718, pyreqwest 706, httpx asíncrono 671. Permitido en Deezer: **8/s**. No hay velocidad que ganar. Solo aiohttp y pyreqwest cortan a tiempo un servidor que gotea.

**Pila entera** (`motor.py`: 12 preguntas por escenario, 6 a la vez, una cada 125 ms; normal, lenta, 429, 429 con fecha, 500, corte a medias, cierre mudo, 200 «demasiado deprisa», castigo de 2 s):
| Pila | Escenarios con 12/12 | Lo que falla | ¿Respeta el ritmo al reintentar? |
|---|---|---|---|
| Hoy | 8 de 9 | «demasiado deprisa»: 0/12 buenas, 12 aceptadas como dato; con fecha, 61-81 s | Sí (123 ms) |
| **Hoy + 1 regla** | **9 de 9** | — (la fecha se arregla aparte, F4) | Sí |
| requests + Retry + requests-ratelimiter | 7 de 9 | cortes 0/12; «deprisa» 0/12 | **No** (0-26 ms) |
| niquests + Retry + su limitador | 7 de 9 | igual | **No** (0-23 ms) |
| httpx + tenacity o stamina + pyrate | 9 de 9 | — (la regla de cuota también hay que escribirla) | Sí |
| aiohttp + tenacity + aiolimiter | 9 de 9 | — | Casi: reintenta por su cuenta un cierre mudo a los 21 ms |
| httpx asíncrono + tenacity + aiolimiter | 9 de 9 | — | Casi (107 ms; una vez, 0) |

No demuestra: cómo se portan los servicios reales ni HTTP/2 o HTTP/3. La respuesta de cuota copia el código 4 que ya trata `radar.py`.

**¿Más hilos o asíncrono?** (`fase.py`: cola del 25-dic a escala 1:10, tiempos 5 veces más rápidos; una medida por caso; el reparto por disco es supuesto):
suelo por TheAudioDB 43,1 s · 6 hilos 56,9 · 12 hilos 54,2 · 24 hilos 49,0 · asíncrono 53,1 · **6 hilos sin poner delante a los no preguntados, 43,1**. Sin TheAudioDB: 6 hilos 35,2, asíncrono 30,4, suelo 20,2.
Manda TheAudioDB (984 × 2,2 s = 36 min de los 41 de la fase), no el cliente.

**Guardar** (`guardar.py`, 98.034 entradas reales; en todas se lee lo mismo que se guardó):
| | 500 cambios | 1 cambio | Leer todo | Leer 1 | Tamaño | Memoria |
|---|---|---|---|---|---|---|
| JSON (hoy) | 1.364 ms | 1.237 ms | 0,47 s | en memoria | 29,1 MB | 502 MB |
| orjson | 72 ms | 72 ms | 0,16 s | en memoria | 25,9 | 543 |
| SQLite, `almacen.py` | 19 ms | 0,03 ms | 0,47 s | 12 µs | 40,5 | 343 |
| **SQLite comprimido (el de MusicBrainz)** | **11 ms** | **0,03 ms** | 0,65 s | 15 µs | **22,7** | **331** |
| diskcache | 21 ms | 0,03 ms | 0,82 s | 10 µs | 35,9 | 380 |
| lmdb | 5 ms | 0,22 ms | 0,70 s | 8 µs | 33,3 → 38,3 | 374 |
| DuckDB | 12 ms | 2,3 ms | 0,52 s | 402 µs | 40,0 → 71,8 | 513 |

Matar el proceso a mitad (20 veces cada uno, menos `almacen` comprimido): los seis abren, ninguno queda a medias ni pierde lo confirmado. El JSON deja 20 `.tmp` abandonados y pierde hasta 60 s de respuestas; SQLite puede guardar cada una al llegar.
Guardar la respuesta entera (`cachehttp.py`): requests-cache 1,07 ms y 9,1 KB por respuesta de 7,1; hishel 0,51 ms y 9,9 KB. Con unas 60.000 serían más de 500 MB (cálculo): sirven para páginas, no para sustituir este fichero.
**En contra de SQLite: git** (`engit.py`, 7 cargas de 1.000 entradas): se envían por carga 52 KB (JSON), 148 (SQLite) o 193 (comprimido); el repositorio queda en 6,9, 9,5 y 13,5 MB. Asumible, pero crece casi el doble y se dejan de ver los cambios.

**Caducidad: las reglas de hoy**
1. Página 20 h, y 404 20 h: http.py:429 y 432. 2. 404 de Discogs, 60 días: comun.py:92-98. 3. Deezer «no está», 7 días y solo entre −7 y +14 de la salida: deezer.py:84-99. 4. Buscado antes de salir: deezer.py:114. 5. Comparación nueva y sin foto: deezer.py:115. 6. Sencillo de adelanto: deezer.py:108. 7. TheAudioDB, 180 días: theaudiodb.py:22-30. 8. Tidal, 60/14 días: tidal.py:16 y 32. 9. Reseña sin portada, 180 días: portada_buscada.py:28-35.
Fuera de esas 9: error de Bandcamp, 30 días (bandcamp.py:58-65); «incompleto» (deezer.py:183 y 200); y lo que **no caduca nunca**: ficha, canciones, Discogs y Wikidata, también vacíos.

**Una sola regla** (`caducidad.py`): cada respuesta lleva `caduca` y `versión`, calculados al guardar con una tabla de días; leer es siempre «¿hoy < caduca?». El código real y la regla única recorren los 28.085 candidatos con la caché real en 27 semanas simuladas: **66.609 preguntas iguales, 0 que se pierdan y 68 de más (0,1 %)**, todas en las dos primeras cargas (discos cuya ventana pasó entre dos cargas). Día a día, 28 días: solo las 29 del primero.
No cubre Wikidata, Bandcamp, portadas ni la búsqueda por artista de Discogs; aparta los discos fundidos (F9); no simula cambios de fecha de salida: si cambia, hay que recalcular `caduca`.

## 4. Ganador por pieza
| Pieza | Ganador | Por qué | Riesgo |
|---|---|---|---|
| Pedir | **Lo de hoy (requests)** | Ningún cliente es más rápido a 8/s; cambiar obliga a rehacer robots, bloqueo y caché | Ninguno |
| Reintentar y ritmo | **Lo de hoy + F1, F3 y F4** | 9 de 9 y respeta el ritmo; httpx con tenacity o stamina empata, no gana | Bajo: pruebas en verde |
| Paralelo | **6 hilos, sin el orden de 185-186** | Llega al suelo en la simulación; asíncrono, no | Medio: si se agota el tope de TheAudioDB, ese orden reparte entre cargas. Si TheAudioDB se va (N9.670), sobra. Falta verlo en una carga real |
| Guardar | **SQLite comprimido, el almacén que ya existe** | 120 veces más rápido, no pierde nada y no añade librerías | Medio: `artistas_metricas.py:164` lee el JSON a mano; git crece casi el doble |
| Guardar, si no se quiere migrar | orjson | 19 veces más rápido y sigue siendo texto | Una librería más |
| Caducidad | **Una regla** | 0 preguntas perdidas de 66.609 | Bajo; falta probar los tipos no cubiertos |

**Sin probar:** servicios reales, F10 en una carga de verdad, el corte del almacén comprimido, migrar la caché dentro de la fase, y una caducidad para lo vacío de Discogs y Wikidata.
