# Análisis 04 — fase `artistas` (solo lectura, 21-dic-2026)

Qué he mirado: `scraper/artistas.py` entero, `popularidad.py`, `artistas_metricas.py`, `artistas_esquema.py`, `http.py` (ritmo, 503, 429, cortacircuitos),
`pipeline.py` (puntos de control), `punto_control.py`, `data/config.yaml`, `semanal.yml`, `volcados.yml`, `volcado_mb.py`, la rama `datos`
(`git ls-tree` / `git log`), los logs `lg/b.log` y `lg/c.log`, `data/estado_pipeline.json` de `datos`, los tests y las tareas.
También bajé 2 MB y 3 MB del principio de `artist.tar.xz` y `release-group.tar.xz` (volcado 20261219-001001) para ver el formato.
No he tocado ningún fichero del repo.

## 1. Causa raíz (comprobada)

### 1.1 Por qué cada reanudación repite fama, popularidad, resolver nombres y parecidos

**Los ficheros de la fase `artistas` no llegan nunca a la rama `datos` cuando la fase se para por tiempo.** Es una sola causa para todo:

1. A los 320 min el workflow manda SIGTERM. `punto_control.py:81-87` (`al_recibir_term`) llama a los vaciadores registrados y hace `os._exit(75)`.
   `artistas.py` **no registra ningún vaciador** (no hay un solo `registrar(` en `scraper/artistas*.py`; el log lo confirma: «1 de 1 vaciados hechos», y ese 1 es el de métricas HTTP).
   Además `os._exit` se salta el `finally` de `artistas.main()` (`artistas.py:~869-874`), que es lo único que escribe `data/artistas.json`, `artistas_discos.json` y `metricas_artistas.json`.
2. El orquestador cierra con `_cerrar_parcial` (`pipeline.py:340-351`) → `punto_de_control` (`pipeline.py:212-222`). Este sube **solo** `estado_pipeline.json`, `docs/estado.md` y las claves de
   `persistencia.punto_control.caches` (`data/config.yaml:420`): `[almacen, cache_musicbrainz, cache_etiquetas_extra, cache_bandcamp, cache_busqueda_inversa]`.
   **Ninguna de las 7 rutas de la fase artistas está ahí**: `cache_artistas`, `fama_artistas`, `parecidos_artistas`, `popularidad`, `popularidad_estado`, `cache_artistas_busqueda`, `cache_bio_artistas`.
3. El job termina y el runner se destruye: lo escrito en disco por la fase (que sí se escribió) se pierde. Solo sobrevive la caché HTTP (SQLite en `data/cache/http/almacen.db`, que viaja en la caché de Actions).

Pruebas:
- `git show --stat` de los commits de parada (`88f0cda7f`, `c2ce50746`): solo `data/estado_pipeline.json` y `docs/estado.md`.
- `git log origin/datos -- data/cache/artistas.json`: último cambio 19-dic 11:44 (antes de que `artistas` empezara). `fama_artistas.json`, `parecidos_artistas.json`, `popularidad.json` igual.
- `git log origin/datos -- data/popularidad_estado.json data/cache/artistas_busqueda.json data/artistas_discos.json data/metricas_artistas.json`: **vacío, nunca se han subido**.
  `data/cache/bio_artistas.json` en `datos` pesa 2 bytes (`{}`): las biografías nunca han corrido porque van después del bucle de fichas, que nunca termina.
- Cifras idénticas en `b.log` (ejecución 2) y `c.log` (ejecución 3): «popularidad 5204 preguntados, 427 con dato», «fama LB 384 pedidos», «parecidos 2893 consultados», «resolver nombres 300 búsquedas, 162 resueltos de 284».

Por qué `popularidad_estado.json` en concreto «no se sube»: sí se escribe (`artistas.py:~819`, al final de `_popularidad`), pero no está en ninguna lista de subida del punto de control, y la subida normal (`git_guardar` sin rutas, `pipeline.py:512`) solo ocurre cuando la fase **termina** («fase artistas»), cosa que nunca ocurre.
(`.gitignore` no tiene nada que ver: `git add -f` fuerza y `data/cache/artistas.json` sí se ha subido otras veces.)

Qué se pierde exactamente por subpaso (todo en `artistas.py`):
| Subpaso | Cuándo escribe | Qué pierde un SIGTERM |
|---|---|---|
| popularidad (`_popularidad`, ~786) | solo al final | todo el subpaso (53 lotes, ~1 min; barato) |
| fama LB (`_fama_lb`, 279) | solo al final (`fama_artistas` guarda al final; en `main` se guarda en el `finally`, que no corre) | todo |
| fama Deezer (`_fama_dz`, 306) | cada 200 consultas, pero a un fichero que no se sube | todo |
| parecidos (`parecidos_artistas`, 379) | solo al final (`guardar_json` tras el bucle de ~2.900 × 1 s ≈ 49 min) | 49 min si cae antes de acabar |
| resolver nombres (643) | solo al final (si `hechos`) | las 300 búsquedas (≈ 28 min medidos) |
| fichas y discografías (`_discografias`, 411) | cada 100 artistas, a `data/cache/artistas.json` (no se sube) | todo lo de la ejecución |
| biografías (531) | al final; nunca se llega | — |

### 1.2 Por qué el bucle de fichas «repite» y es tan lento al reanudar
- Con el fichero perdido, `cache` arranca con la versión vieja de `datos` (10.478 artistas, todos con `fecha_discografia` de 29-nov…14-dic, **sin `rg_total` ni `fecha_ficha`**, solo 3.315 con `wd_visto == 2`). Recorre el orden de más discos a menos desde 0 (`artistas.py:~444`).
- Lo ya pedido solo se salva por la caché HTTP, y ahí hay una trampa: la ficha se lee con `_cache_http` (`artistas.py:58`, **sin mirar edad**), pero la discografía va por `pedir` → `nav.get(usar_cache=True)` y esa **caduca a las 20 h** (`config.yaml:15`, `http.py:_vigente`). Una reanudación a más de 20 h de la anterior vuelve a pedir TODAS las discografías de verdad.
- «Pasa rápido» tampoco es gratis: recorrer artistas ya en caché cuesta ≈ 0,3 s por artista (lectura SQLite), medido en `c.log` (100 artistas en 29–68 s con 11–18 peticiones reales). Unos 40 min solo para volver a donde estaba, y sin que se guarde nada.
- Tope `max_consultas: 4000` (`config.yaml:374`) nunca se alcanzó (2.499 en la ejecución 3): lo que corta es el reloj, no el tope.

### 1.3 Por qué el ritmo de la ficha es tan variable (23 veces entre bloques de 100)
Medido en `c.log` (ejecución 3, bloques de 100 artistas): de 29 s a 683 s; segundos por petición real: de 2,7 a 13,2 (mediana ≈ 6). Causas, de más a menos probable:
1. **Latencia real de MusicBrainz desde el runner**: la fase hace UNA petición a la vez (un hilo; `main()` solo tiene un hilo MB). El ritmo es 1/(latencia + 1,1 s), no 1/1,1 s. Con 5-7 s de latencia salen 0,13-0,17 peticiones/s. Evidencia: `estado_pipeline.json` → `recoger` hizo 7.819 intentos a MB en 70.259 s acumulados (9 s por intento; con 8 hilos), 406 con 5xx (5,2 %). En `artistas` el hilo es único, así que los 6,9 s medios por petición (17.300 s / 2.499) son latencia + reintentos, no cola. Las búsquedas (`artist/?query=`) tardaron 5,6 s de media (28 min / 300).
2. **Mezcla de aciertos de caché y peticiones reales**: 11 a 88 reales por cada 100 artistas.
3. **Artistas de catálogo grande** (los de arriba del orden): 98 artistas tienen ≥100 álbumes/EP y se repaginan hasta 5 páginas (`necesita_repaginar`, `artistas.py:148`).
4. **503 con retroceso**: `http.py:467-475`, 5 reintentos con espera 3·2^(n-1) s (+25 % azar), tope de espera total por petición 60 s (`espera_total_max_seg`). Un 503 persistente devuelve la respuesta 503 igualmente (`http.py:471-475`). Aporta ~1 s de media (5 % × ~20 s); no explica los 6,9 s por sí solo.
5. Timeouts de 30 s × (1 + 2 reintentos de red) en una petición colgada (hasta ~105 s en el peor caso).
**No lo he podido demostrar al 100 %:** `data/metricas_artistas.json` (segundos y red por trabajo) se escribe en el `finally` que `os._exit` se salta, y `Navegador` no guarda la latencia de cada petición. Es la tarea N9.128 (primer paso: medir). Se resuelve midiendo en la próxima ejecución, no a ojo.

### 1.4 Defectos latentes que he visto leyendo (no son la causa, pero hay que arreglarlos a la vez)
- `_discografias` (`artistas.py:~479`): si la ficha falla por **503 persistente o por cortacircuitos** (`Caida`, `pedir` devuelve None), se apunta `e["fallo"] = hoy` y **no se reintenta en 30 días**, aunque sea un fallo temporal. Solo debería apuntarse con 404 (artista fusionado/borrado). Si el cortacircuitos de MB salta (30 fallos seguidos, `config.yaml:123`), el bucle sigue y marca como fallo a los 12.000 artistas restantes.
- `max_consultas` cuenta ficha+páginas pero un 503 final también suma como consulta.
- Orden del bucle: `sorted(mbids, key=-count)` sin desempate → el orden entre empates depende del orden de `discos.json` (poco estable entre ejecuciones).
- `exportar_artistas` solo corre en el `finally` → con una parada por tiempo la web sigue con `data/artistas.json` viejo aunque haya datos nuevos.

## 2. Cuántas peticiones y cuánto tarda la primera carga completa

Hoy: 12.501 artistas con ficha (12.344 en el `discos.json` de `datos`; 10.478 en caché; 2.256 sin caché), 2.204 discos sin artista (2.102 nombres distintos), 15.138 discos con MBID de disco.

Peticiones por artista: 1 ficha + ⌈release-groups/100⌉ páginas (≤ 5). El filtro Álbum/EP se hace DESPUÉS de bajar (`discografia()`, `artistas.py:136`): se bajan también singles y demás. En la caché: media 11,5 álbumes+EP por artista (mediana 6, p90 25); 98 artistas con ≥100. `rg_total` no está guardado para nadie, así que las páginas son una estimación: **~1,1 por artista** (rango 1,05-1,2).

Primera carga **desde cero** (sin caché):
| Bloque | Peticiones | A 1,1 s (tope de la regla) | A 6,9 s (lo medido, un hilo) |
|---|---|---|---|
| Fichas MB | 12.501 | 3,8 h | 24 h |
| Discografías MB | ~13.800 (12.501 × 1,1) | 4,2 h | 26 h |
| Resolver nombres (2.102 nombres) | 2.102 | 0,6 h | 3,3 h (a 5,6 s) |
| Biografías (Wikidata 50/lote, Wikipedia 20/lote, 2 s) | ~250 + ~450 | 0,4 h | 0,4 h |
| **Total MB + wikis** | **~29.000** | **≈ 9 h** | **≈ 54 h (≈ 2 días y cuarto)** |
| ListenBrainz: popularidad 152 lotes + fama 118 lotes | 270 | 5 min | 5 min |
| ListenBrainz: parecidos (1 por artista, 1/s) | 11.834 | 3,3 h (hilo aparte) | 3,3 h |
| Deezer fama (0,25 s) | ~12.500 + hasta 6.000 de álbum | ≤ 1,2 h (hilo aparte) | ≤ 1,2 h |
Es decir: lo de «2 días» es exactamente esto. Con 1 hilo y ~0,15 peticiones/s no hay carga de 29.000 peticiones que acabe en una ejecución de 5 h (caben ~2.500).

Estado de hoy (caché `datos` de 19-dic): faltan ~2.256 artistas nuevos (× ~2,1 = 4.700 peticiones), ~6.800 fichas por recargar por `wd_visto != 2` (el tope `wd_max_por_ejecucion: 1000` las reparte en 7 ejecuciones; las que ya estén en la caché HTTP no cuestan) y ~100 repaginaciones (~300). **≈ 12.000 peticiones ≈ 23 h a 6,9 s ≈ 5 ejecuciones de 5 h** aunque se arregle la persistencia, y eso suponiendo que la caché HTTP (20 h) aguanta.

## 3. Mejor diseño — opciones

| Opción | Qué es | Pros | Contras | Coste de hacerlo | Riesgo | Primera carga |
|---|---|---|---|---|---|---|
| **A. Solo persistir y reanudar bien** | Subir los 7 ficheros en cada punto de control y en la parada; guardar más a menudo; vaciadores; estado por subpaso | Quita el «volver a empezar»; arreglo pequeño (medio día) | La API sigue a 0,15 pet/s: 12.000 peticiones = 5 ejecuciones | 0,5 día | Muy bajo | ≈ 23 h (5 ejecuciones) |
| **B. Más hilos a MB (4-6 trabajadores compartiendo el cubo de fichas de `Navegador._esperar`)** | `_discografias` con `ThreadPoolExecutor`; el ritmo lo sigue marcando `_esperar` (≤ 1 inicio/s) | Pasa de 0,15 a ~0,8 pet/s sin cambiar de fuente; cumple ≤ 1/s | MB limita por IP y el runner es compartido: más 503; hay que repartir bien el estado/guardado (candado) | 1 día | Medio (503/429 → parar y avisar, ya está) | ≈ 4-5 h por 12.000 (1 ejecución) |
| **C. Volcado `artist.tar.xz` + `release-group.tar.xz` indexado en local** (workflow aparte, caché de Actions) | Un job lee 3 GB una vez (streaming), se queda con los 12.5 k MBID y guarda un índice pequeño; `artistas` lo consulta primero y llama a la API solo si falta | **0 peticiones a MB para fichas y discografías**; actualizable cada 3 días; usa la misma maquinaria que ya funciona (`volcados.yml`, caché `volcado-mb-20261219-001001` de 39 MB se restaura bien en `c.log`); incremental baratísimo | Datos con hasta ~3 días de retraso (los artistas nuevos de esos días van por API); un workflow más; hay que verificar equivalencia con la API (≥ 99 % de acuerdo de país, tarea A9) | 1-2 días | Bajo-medio (formato casi igual a la API; verificado en una muestra) | **~0 peticiones; ~3-5 min de lectura del índice** |
| **D. C + A + (B solo para el relleno)** | El índice del volcado como fuente principal; persistencia y subpasos arreglados; un solo hilo basta para los pocos que falten | Lo mejor de todo; el resto de la fase ya no depende de MB | Más piezas | 2-3 días | Bajo (cada pieza se prueba aparte) | **fase entera ≈ 1-1,3 h** |
| E. Wikidata SPARQL por lotes (citada en `arquitectura.md`) | País/inicio vía P434 | Sin tocar MB | No da discografía ni relaciones; WDQS limitado (60 s/min) | 1 día | Medio | No resuelve el problema |
| F. Volcado completo SQL (`fullexport`) en SQLite local | Base MB entera | Todo local | 8-16 GB, esquema complejo | semanas | Alto | Excesivo (ya descartada en `arquitectura.md`) |

**Recomendación: D (C + A, y B solo si el workflow del volcado tarda mucho en estar).** Orden: primero A (porque pierde trabajo cada día), luego C.

### Datos reales del volcado (comprobado hoy)
- `https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/20261219-001001/`: `artist.tar.xz` 2 G, `release-group.tar.xz` 1 G, publicados cada ~3 días (16 y 19 dic). `LATEST` funciona.
- Muestra de `artist.tar.xz` (20 MB descomprimidos, 331 artistas): claves `name, id, type, country, area{iso-3166-1-codes}, begin-area, life-span{begin,end,ended}, genres[{name,count}], tags, relations[{type, direction, begin, end, target-type, artist{id,name}}], ...` = **las mismas que la API con `inc=genres+tags+url-rels+artist-rels`**, así que `origen(info, tax, cfg)` (`artistas.py:117`) vale sin cambios. **No verificado** en la muestra: la relación `url` de tipo `wikidata` en artistas (en release-group sí aparece `url: {resource}`); hay que comprobarlo en el primer workflow.
- Muestra de `release-group.tar.xz` (43 MB, 6.544 grupos): `id, title, first-release-date, primary-type, secondary-types, artist-credit` → todo lo que usa `discografia()` (`artistas.py:136`). El navegado de la API (`release-group?artist=`) devuelve los mismos grupos donde el artista figura en el crédito.
- Tamaño estimado del índice filtrado a 12.5 k artistas: ~30 MB de ficha recortada + ~40 MB de release-groups → ~10-15 MB comprimido (cabe en caché de Actions; el repo ya usa 6,4 GB de 10).
- Tiempo del job (estimado, **sin medir**): descarga 3 GB < 2 min a ~100 MB/s; descompresión + filtro de ~35 GB descomprimidos: 15-30 min en Python (referencia medida en el repo: `universo.py` procesó 8 GB bz2 en 15 min mediana). Presupuesto del workflow: 90 min (como `volcados.yml`).
- Licencia: datos centrales CC0; etiquetas/géneros/votos son de uso no comercial (CC BY-NC-SA). Es lo mismo que ya se lee por la API; no cambia nada, pero conviene dejarlo escrito.

### Subpasos con estado propio y bucle reanudable
- El bucle **no necesita cursor**: ya decide por fecha por artista (`fecha_ficha`, `fecha_discografia`, `wd_visto`). Si el fichero se guarda y se sube, reanudar es recalcular la lista de pendientes en memoria (segundos). Hay que: (1) subirlo siempre, (2) guardar cada 100 artistas Y en el vaciador de SIGTERM, (3) orden determinista (`-count`, luego MBID), (4) no recorrer la caché HTTP para los que ya están al día.
- Estado de subpaso: `data/estado_artistas.json` = `{subpaso: {"hecho": fecha, "peticiones": n, "pendientes": n, "huella": sha1(mbids ordenados + claves de config relevantes)}}`; un subpaso con `hecho == hoy` y misma huella se salta entero (la reanudación del mismo día cuesta ~0). Cada subpaso conserva además su fecha por elemento (ya existe: `lb_fecha`, `est`, `datos[m]["f"]`).
- **Presupuesto de tiempo por subpaso** (`artistas.max_minutos`, p. ej. 90 para MB y 60 para parecidos): al cumplirse, guarda, apunta «pendientes: N» y termina con código 0. Así `artistas` ya **no bloquea** `portadas → referencias → informe → web` (hoy llevan 3 ejecuciones esperando). Lo que quede se hace en la ejecución diaria siguiente. Parecidos (3,3 h en frío) debe ir en su propio carril con este presupuesto.

## 4. Tareas: existentes, duplicadas, obsoletas y las que faltan

(Salida de `tareas.cargar()`; todas las de abajo están `pendiente` salvo 5.1 `en_curso`.)

**Ya implementadas en el código y con prueba, pero marcadas pendientes** → pasarlas a `hecha` tras comprobarlo (`python -m scraper.verificacion`):
- N9.81-C-T-A1 (tope wd: `wd_max_por_ejecucion`, `tests/test_artistas_fase.py::test_wd_tope_y_fallo`), A2 (parecidos desde `main`: `lb()`), A3 (fallo recordado, ver defecto 1.4), A4 (`desplazamiento`, `test_caducidad_escalonada`), A5 (fechas de LB: `lb_fecha`, `popularidad_estado`), A6 (`_json_lb` por `Navegador`), A7 (`return 1` con aviso), A8 (paginación en `_discografias`), A10 (`ThreadPoolExecutor(3)` en `main`), A11 (`tests/test_artistas.py`).
- N9.103-5.3 (una sola ficha para recoger y artistas): `musicbrainz.url_ficha` + `_cache_http` ya lo hacen; falta solo medir «0 peticiones `artist/` para los ya guardados» (la `valida`).
- N9.103-5.5, 5.6, 5.10, 5.11, 5.12: código hecho (`caducado`, `discos_por_artista`, `resolver_nombres`, `popularidad.py`, `Medidor`); sus `valida` (segunda pasada sin peticiones, etc.) fallaron en producción **por la causa 1.1** (no se guardaba). Se vuelven a validar tras el arreglo.
- N9.103-5.7: repaginar y `truncada` están hechas; el título pide «todos los tipos» pero el usuario decidió solo Álbum+EP (`config.yaml:372`, mensaje 246): **contradicción a cerrar** (cambiar la tarea).

**Duplicadas:** N9.81-C-T-A9 (volcado de artistas) ≡ N9.134 → fusionar en N9.134. N9.133 incluye dos cosas distintas (persistir y subpasos) → partir en dos.
**Fuera de fase:** N9.128 (ritmo de MB) es de `recoger`; para `artistas` solo aporta «medir latencia por petición».
**Bloqueadas por otras:** 5.4 y 5.13 (almacén; dependen de N9.102-P4); 5.8 y 5.9 (Wikidata/TheAudioDB): módulos de biblioteca, **ninguno se llama desde `artistas.main()`**; sin prioridad para cerrar la carga.
**Pendiente real y mal escrita:** N9.103-5.2 (los ficheros existen tras una carga): es el mismo defecto que N9.133 (no se suben); `bio_artistas.json` vacío indica que nunca corrió.

**Faltan (propongo darlas de alta):**
1. `artistas-persistir`: añadir las 7 rutas de `FICHEROS_FASE` al punto de control y a la parada (+ prueba estática). *(sustituye la primera mitad de N9.133 y 5.2)*
2. `artistas-vaciadores`: `registrar(...)` en `artistas.py` para cada fichero y generar `artistas.json`/`artistas_discos.json` también al recibir SIGTERM.
3. `artistas-presupuesto`: `artistas.max_minutos` por subpaso y fase no bloqueante.
4. `artistas-fallo-503`: no apuntar `fallo` 30 días con 5xx/`Caida`; solo con 404.
5. `artistas-medir-latencia`: ms y estado por petición a MB en `Navegador` (para N9.128) y volcar `metricas_artistas.json` también en el vaciador.
6. `artistas-http-20h`: la discografía no debe depender de la caché HTTP de 20 h para reanudar (leer sin edad como la ficha, o guardarla ya en `artistas.json`, que es lo que hace el arreglo 1).
7. `artistas-carga-inicial-limites`: `biografia.maximo` (2.000 → 15.000 solo en la primera carga) y `resolver_nombres.maximo` (300 → presupuesto por minutos).
8. Orden determinista del bucle (desempate por MBID).
9. `artistas-filtro-tipo`: probar `release-group?artist=…&type=album|ep` en el navegado de la API (menos páginas) para el relleno de los que no estén en el volcado.

## 5. Cómo probarlo en minutos

Qué existe: `tests/test_artistas.py` (red falsa `Red`/`entorno`, `main()` con 1 artista: caso normal, bloqueo, 429, corte de red, reanudación, segunda pasada sin peticiones), `tests/test_artistas_fase.py` (tope wd, fallo, caducidad), `tests/test_persistencia.py:253-279` (parada con SIGTERM real de una fase de juguete con `scraper.punto_control`), `tests/test_persistencia.py:303` (qué cachés suben los puntos de control).
**Por qué no cazaron el fallo:** `test_reanudacion_no_repite_lo_ya_pedido` pasa porque la segunda llamada lee la **caché HTTP** de la primera; nunca comprueba que los ficheros de la fase estén en lo que se sube a git. Y `test_persistencia` solo mira que haya dos cachés concretas.

Pruebas nuevas (cada una < 10 s, sin red real, sin dormir: `time.sleep` parcheado e intervalos 0):
1. **Estática, 1 ms** (`tests/test_persistencia.py`): para cada clave de `artistas.FICHEROS_FASE`, su ruta de `config["rutas"]` está en `pipeline.rutas_punto_control(cfg)` (o en la lista nueva de ficheros de fase). **Hoy fallaría con 7 rutas**: sería la prueba que habría evitado los 3 días.
2. **100 artistas, corte y reanudación** (`tests/test_artistas_reanudar.py`, reutiliza la fixture `entorno`): fichero `discos.json` con 100 artistas; la red falsa responde ficha y release-group por MBID y cuenta cada URL de MB. Ejecución 1: a la petición nº N (p. ej. 60) la red falsa lanza una excepción de «proceso muerto» (o se llama al vaciador como lo haría SIGTERM). Ejecución 2 con **otro directorio de caché HTTP vacío** (así la caché no puede esconder duplicados) y los mismos ficheros de datos. Comprobar: (a) ninguna URL de MB aparece dos veces entre las dos ejecuciones; (b) peticiones de la ejecución 2 = 100 × 2 − las de la 1; (c) 0 POST a `popularity/release-group` y a `popularity/artist` en la 2 salvo lotes sin hacer; (d) 0 llamadas a `similar-artists` en la 2; (e) `artistas.json` contiene a los 100.
3. **SIGTERM real** (copiando `test_persistencia.py:253-279`): subproceso `python -m scraper.punto_control scraper.artistas` con un `sitecustomize`/envoltorio que parchea config y `Navegador.sesion`; al llegar a la petición 60 de MB el test manda `os.kill(pid, SIGTERM)`; comprobar código 75 y que los 7 ficheros existen y están completos (JSON válido) en disco. ~10 s.
4. **Volcado de juguete**: un `artist.tar.xz` y un `release-group.tar.xz` mínimos (5 artistas) con el formato real recortado; comprobar que `artistas` con el índice hace **0 GET a `musicbrainz.org`** para ellos y que `origen()` da lo mismo que con la ficha de la API (los mismos 300 artistas de la tarea A9, ya guardados en `tests/fixtures/` si se quiere).
5. **503 final**: `Red` devuelve 503 siempre para un artista; comprobar que NO se apunta `fallo` 30 días y que se reintenta en la siguiente ejecución; con 404 sí se apunta.
Y la prueba grande, una vez: lanzar la Action en la rama con `--fases=artistas` y mirar `data/metricas_artistas.json` + `estado_pipeline.json` (no repetir en local, regla 10 de CLAUDE.md).

## 6. Lista ORDENADA de cambios (fichero y función exactos)

**Bloque 1 — dejar de perder trabajo (obligatorio, ~0,5 día; arreglo mínimo)**
1. `data/config.yaml:418-422` (`persistencia.punto_control`): nueva clave `fases: {artistas: [cache_artistas, fama_artistas, parecidos_artistas, popularidad, popularidad_estado, cache_artistas_busqueda, cache_bio_artistas, artistas_discos, estado_artistas]}`. `rutas`: añadir `estado_artistas: data/estado_artistas.json`.
2. `scraper/pipeline.py`: `rutas_punto_control(config)` (l.103) → acepta `fase` y suma `punto_control.fases[fase]`; `punto_de_control(mensaje, p_estado, config)` (l.212) → parámetro `fase`; `_cerrar_parcial` (l.340) y la llamada de inicio (l.~451) pasan el nombre de la fase. Cuidado con el peso: `cache/artistas.json` 16 MB por cada commit de 30 min → subir solo en la parada y cada 60 min para la fase (`cada_minutos` por fase) para no inflar `datos`.
3. `tests/test_persistencia.py` (junto a l.303): prueba estática del punto 5.1.
4. `scraper/artistas.py`: en `_discografias` (411), `_popularidad` (786), `_fama_lb` (279), `_fama_dz` (306), `parecidos_artistas` (379), `resolver_nombres` (643), `biografias` (531): `from .punto_control import registrar` y `registrar(lambda: guardar_json(...))` sobre los diccionarios en memoria; además guardar parcial: parecidos cada 100 artistas, popularidad y fama LB cada 10 lotes, resolver cada 25 búsquedas.
5. `scraper/artistas.py: main` (822): mover `componer_salida` + `medidor.guardar` a un `registrar(...)` (los `finally` no corren con `os._exit`) y seguir llamándolos también en `finally`.
6. `scraper/artistas.py: _discografias`: (a) orden `sorted(mbids, key=lambda x: (-mbids[x], x))`; (b) `pedir` devuelve también el estado: `e["fallo"]` solo con 404; con 5xx o `Caida` no se apunta y se corta el bucle tras N seguidos; (c) leer la discografía guardada sin edad en vez de depender de la caché de 20 h.
7. Medición: `scraper/http.py: Navegador.get` (l.523) → guardar en `contadores` los ms por petición ya medidos (`_medir`) y el máximo/percentil 90; `artistas.py` imprime una línea cada 100 artistas con «ms medios, % 503» (para N9.128).

**Bloque 2 — fase no bloqueante y subpasos (~0,5 día)**
8. `scraper/artistas.py`: nueva `Plazo(max_minutos)` (compara `time.monotonic()`), usada en los bucles de `_discografias`, `parecidos_artistas`, `resolver_nombres`, `biografias`; `data/config.yaml → artistas`: `max_minutos: {mb: 90, parecidos: 60, resolver: 30, bio: 30}`.
9. `scraper/artistas.py: main`: lee/escribe `data/estado_artistas.json` (`hecho`, `peticiones`, `pendientes`, `huella`) y salta subpasos hechos hoy con la misma huella; devuelve 0 aunque queden pendientes (el aviso queda en `docs/estado.md` vía `estado.py`).
10. `data/config.yaml → artistas`: `biografia.maximo` y `resolver_nombres.maximo` subibles para la primera carga (o por plazo); `parecidos.maximo: 9000` ya vale con plazo.
11. Pruebas 2, 3 y 5 de la sección 5.

**Bloque 3 — volcado de artistas (el cambio grande, ~1-2 días)**
12. `scraper/volcado_artistas.py` (nuevo; reutiliza `volcado_mb.lineas_flujo` l.24 y `Navegador.flujo` `http.py:503`): descarga en streaming `artist.tar.xz` y `release-group.tar.xz` del último volcado (`volcado_mb.ultimo_volcado` l.153), filtra con los MBID de `data/discos.json` (más `artistas_busqueda`), recorta la ficha a lo que usa `origen()` y los release-groups a `{id, title, first-release-date, primary-type, secondary-types}`, y escribe `data/cache/volcado_artistas.jsonl.gz` + `.meta.json` (fecha del volcado, nº artistas, nº grupos). Si salen < `minimo_artistas` no sustituye el índice anterior (como `volcados.minimo_guardados`).
13. `.github/workflows/volcados.yml`: segundo bloque de pasos (o job) con clave de caché `volcado-artistas-<fecha>`; en `semanal.yml` (tras l.95) restaurar con `restore-keys: volcado-artistas-`.
14. `data/config.yaml`: `rutas.indice_volcado_artistas`, añadirlo a `persistencia.fuera_de_git` (l.412) y a `FUERA_DE_GIT` (`pipeline.py:60`); `artistas.volcado: {activo: true, max_dias: 14, minimo_artistas: 10000}`.
15. `scraper/artistas.py`: `_info_de_volcado(idx, mbid)` y `_grupos_de_volcado(idx, mbid)`; en `_discografias`, antes de `_cache_http(...) or pedir(url)`, usar el índice si existe y no está viejo; marcar `e["fuente"] = "volcado"`, `e["fecha_ficha"]`, `e["fecha_discografia"]`, `rg_total = rg_leidos = nº de grupos` (sin `truncada`). Solo los que no estén van por API.
16. Comprobación de equivalencia (tarea A9): 300 artistas, `origen` del volcado vs `data/cache/artistas.json`; ≥ 99 % de país igual; la mide `scraper/validar.py` (nueva comprobación `volcado_artistas_equivalente`).
17. Tareas: cerrar A1-A8, A10, A11 (tras `verificacion`), fusionar A9 en N9.134, partir N9.133, dar de alta las 9 de la sección 4.

**Bloque 4 — opcional**
18. `_discografias` con 3-4 hilos solo para el relleno por API (opción B), si el volcado se retrasa. 19. Resolver nombres en local por coincidencia exacta normalizada única (más rápido, pero cambia la regla de precisión de 5.10: decidir antes).

## 7. Tiempo de la fase

| Escenario | Fase artistas |
|---|---|
| Hoy (sin arreglar) | No termina: 3 × 320 min parados; cada ejecución pierde todo; la web no recibe `artistas.json` nuevo |
| Solo bloque 1 + 2 | Primera carga: 5 ejecuciones de 5 h (~23 h de MB a 6,9 s/pet) con progreso acumulado; incremental ≈ 35-45 min/día (≈ 350-400 peticiones a MB: ~600 artistas nuevos/semana × 2,1 + caducidades 60/180 d ≈ 250 págs/día) |
| Bloques 1-3 (recomendado) | **Primera carga ≈ 1-1,3 h** (carril MB: resolver ~30 min o 6 min con tope + lectura del índice 3-5 min + biografías ~25 min; carril LB: popularidad+fama 5 min + parecidos hasta 60 min con plazo, el resto en las diarias; Deezer en paralelo ≤ 50 min). **Incremental ≈ 8-15 min** (≈ 50-150 peticiones MB a artistas nuevos de los últimos 3 días, lotes de LB, bios pocas) |
Más 1-2 h una vez para construir el índice del volcado (workflow aparte, no bloquea la carga). Todo estimado: lo único medido es el ritmo actual (6,9 s por petición) y las cifras de datos; los tiempos del volcado y del incremental se confirman en la primera ejecución real (`metricas_artistas.json`).

## 8. Cosas a tener en cuenta
- La ejecución 4 ya está en marcha (`9ea4d1817`, 04:59 de hoy) con el mismo código: **perderá lo mismo al llegar a los 320 min**. Esperar a que acabe no aporta nada; parar y relanzar tras el bloque 1 no pierde más que la caché HTTP si no se guarda (el paso `always()` suele correr al cancelar, **no verificado**).
- Reglas: ≤ 1/s a MB (el cubo de fichas de `Navegador._esperar` lo garantiza aunque se añadan hilos), `robots.txt` (`data.metabrainz.org` ya pasa por `Navegador.flujo`; en `apis_documentadas` aparece `fullexport/`; comprobar que `json-dumps/` está permitido — `volcados.yml` ya lo descarga, así que lo está), captcha → `Bloqueado` y parar (se mantiene), sin pago, todo en `data/config.yaml`.
- Riesgo mayor del plan: el equivalente de formato del volcado con la API. Mitigación: la comprobación 16 antes de apagar las llamadas a la API.
