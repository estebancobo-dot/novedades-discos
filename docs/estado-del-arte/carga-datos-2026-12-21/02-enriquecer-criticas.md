# Análisis 02 — fases `enriquecer`, `criticas` y `busqueda_inversa` (solo lectura, 21-dic-2026)

Fuentes: código de `scraper/`, `data/config.yaml`, `data/tareas.yaml` (todas las no hechas de esas fases: 59), `docs/arquitectura.md`, `docs/fuentes-y-generos.md`,
logs reales en `scratchpad/lg/*.log` (carga del 20-dic: `b2.log`), `data/metricas_carga.json`, `data/busqueda_inversa.json` y los datos locales del 14-dic
(`data/discos.json` 17.281 discos, `data/cache/etiquetas_extra.json`). No se tocó nada del repo. Todo lo que digo "no medido" lo es.

---------------------------------------------------------------------------------------------------

## 0. Resumen en diez líneas

1. **Tiempos medidos (20-dic, caché caliente):** enriquecer **43 min** (20:41→21:24), criticas **22 s**, busqueda_inversa **4,6 min** (300 consultas). Las tres juntas: ~48 min.
   En la carga del 13-dic enriquecer tardó **104 min** (6.266 s; Deezer 18.854 llamadas, Discogs 1.802, TheAudioDB 1.200).
2. **El cuello de botella de enriquecer es el ritmo por web, no el código:** TheAudioDB 1.099 × 2,2 s ≈ 40 min; Discogs 843 × 2,5 s ≈ 35 min; Deezer 5.768 × 0,25 s ≈ 24 min.
   Corren en paralelo, así que la fase dura lo del servicio más lento (≈ 43 min).
3. **`enriquecer` NO vacía nada al recibir SIGTERM** (no llama a `registrar(...)` de `punto_control`; solo `recoger` lo hace, `recoger.py:476-480`). Sí escribe de forma
   atómica (`http.py:23-33`: fichero temporal + `os.replace`). Su "punto de control" es solo la caché cada 100 discos (`enriquecer.py:590-591`);
   **`candidatos` solo se escribe al final** (`enriquecer.py:594`). La tarea N9.81-B-E5 dice "hecha en código": **no es cierto para enriquecer.main**.
4. **`resenas_cobertura` 33,3-33,5 % frente a 50 %:** no es un fallo de código, es estructural. 7.999 de 17.281 discos (46 %) son «solo radar» y **solo 4 tienen reseña**.
   Los 9.282 con fuente editorial ya están en 61,2 %. Ni con el 100 % de los editoriales se llega al 50 % de todos (máximo 54 %). La búsqueda inversa aporta 27-40 reseñas por ejecución;
   haría falta **+2.960 discos con reseña**. No se alcanza con la configuración actual ni con un tope 10× mayor (§ 6).
5. **Falsos positivos reales** en la búsqueda inversa (hallados leyendo `data/discos.json`): «Arlo McKinley – *Untitled*» ↔ «readers-pick-arlo-mckinley-untitled»;
   «Buddy Miller – *Buddy Miller*» ↔ «live-review-buddy-miller-ryman-auditorium…» (reseña de concierto). La revisión de 50 aciertos (I5) **no existe** (`data/revision_busqueda_inversa.csv` falta).
6. **Los tests escriben en datos reales:** `data/busqueda_inversa.json` ("ultima") contiene la ejecución falsa de `test_i4_i6…` (revistas `r1`, `r2`, id `local-2026-12-20T22:55`),
   y `data/metricas_carga.json` tiene 4 ejecuciones con 0 s a las 22:55. Contaminan la medida que pide N9.81-B-I6.
7. **Estados de tareas desfasados:** E2, E3, E6, E7, I4, I5 y 3.2/3.3/3.4/3.13/3.8/3.11 ya están en el código; en `tareas.yaml` figuran "pendiente"/"en_curso"
   (§ tareas). Varias tareas se duplican o se contradicen.
8. **Reglas inquebrantables:** el código las respeta (robots.txt vía `Navegador`; Wikipedia con `maxlag`; `Bloqueado`→parar). Detalle en § 8.
9. **Carga incremental ya es el diseño** (cachés por clave con caducidad). Lo que falta para que "acabe en una ejecución" son 7 cambios mínimos (§ 9).
10. Arranque en frío (sin caché de Actions) **no cabe en una ejecución** (Discogs ~7.000 llamadas × 2,5 s ≈ 4,8 h; Deezer ~52.000 × 0,25 s ≈ 3,6 h; TheAudioDB ~5.900 × 2,2 s ≈ 3,6 h; en paralelo ≈ 4,8 h
    de ruta crítica, al límite de los 320 min): cálculo a partir de las cachés locales del 14-dic, no medido.

---------------------------------------------------------------------------------------------------

## 1. Bloque `enriquecer` (`scraper/enriquecer.py`, 610 líneas)

### 1.1 Qué hace hoy
- `main()` (`:485`): carga config, taxonomía, mapeo, caché de MusicBrainz del almacén (`:493`), candidatos (`:495`), y prepara `Extras` (`:492`).
- Para **cada candidato** (22.890 en la carga del 20-dic, también los que luego se descartan) `procesar(d)` (`:504-573`) en `hilos_enriquecer: 6` (`config.yaml:135`):
  1. Reseñas de AnyDecentMusic si el disco ya tiene enlace a él (`:508-514`, `resenas.leer_agregador`; solo 15 discos hoy).
  2. **Deezer** a todos (`:515-526`): `deezer()` (`:239`) busca el álbum (hasta 3 búsquedas), guarda `dz:`; luego `canciones_deezer` (`:282`, `dzc:`) y `deezer_disco` (`:302`, `dza:`).
  3. Si el disco ya tiene subgénero útil → fin (`:529-530`). Si no: Wikidata (`:536-537`), Discogs (`:538-540`), Last.fm (`:541`, sin clave no hace nada), portada de la reseña (`:543-546`),
     iTunes (`:547-557`, `activo:false`), comprobación de Tidal (`:558-560`, tope 1.500/carga), géneros de Deezer (`:561-562`), TheAudioDB solo si lo anterior no resolvió (`:563-570`).
  4. Etiquetas **acumulativas e idempotentes** (`fusionar_etiquetas_extra`, `:428-439`; N9.103-2.3).
- Antes del bucle: Wikidata por lotes de 50 (`precargar_wikidata`, `:583-585`; E3) y orden por "última consulta a TheAudioDB" (`:580-581`; E2).
- Contadores por servicio (`consultas`, `reales`, `de_cache`, `fallos`, `vacias`, `consultas_omitidas`; `:50-57`) y avisos si >80 % de respuestas vacías (`avisos()`, `:99-108`; E6),
  escritos en `estado_fuentes.json → etiquetas_extra` (`:598-603`).
- 404 de Discogs recordado 60 días (`_no_existe`/`_recordar_404`, `:111-121`; E7). Deezer "no está" solo se reintenta entre fecha−7 y fecha+14 (`:222-237`; N9.103-2.11).
- Escritura final: `ex.guardar()` (`:593`), `datos_io.escribir(config,"candidato",…)` (`:594`; JSON atómico + almacén por transacción, solo los meses que cambian), `datos_io.terminar` (`:595`).

### 1.2 Tiempo y peticiones (medidos)
| Dato | 13-dic (`metricas_carga.json`) | 20-dic (`b2.log`) |
|---|---|---|
| Duración fase | 6.266 s (104 min) | 43 min 17 s (20:41:17→21:24:34) |
| Deezer | 18.854 red, 3 caché (889 ms/llamada) | 5.768 consultas |
| TheAudioDB | 1.200 (tope) | 1.099 |
| Discogs | 1.802 red + 434 caché | 843 |
| Wikidata | 201 | 25 |
| Tidal | 336 | 177 |
| Discos sin subgénero / resueltos con extra | — | 8.341 / 2.921 |
- Caché local (14-dic): `dz` 24.919 (7.095 "no está" = 28 %), `dzc` 17.514, `dza` 9.697, `tadb` 5.929 (**4.442 vacíos = 75 %**; 4.739 sin fecha), `dga` 4.315, `dg` 2.591, `wd` 1.770.
- No medido: coste de guardar la caché de 23 MB cada 100 discos (≈ 229 veces por carga; con `indent=0` usa el codificador lento de Python; estimo varios minutos de CPU compartida, **no medido**);
  tiempo de una **reanudación** tras corte (se rehace el bucle entero sobre 22.890 discos con caché caliente).

### 1.3 Bugs y desperdicios (con línea)
1. **Sin vaciado en SIGTERM** (`enriquecer.py` entero): `punto_control.instalar_manejador` (`punto_control.py:76-86`) solo ejecuta lo registrado y hace `os._exit(75)`. Pérdida: hasta 99 discos de la caché
   `etiquetas_extra.json` **y todos los cambios de `candidatos` en memoria** (portadas, pistas, canciones, `etiquetas_extra`). Se recuperan en la siguiente ejecución desde la caché, pero se repite todo el bucle.
2. **Sin punto de control de `candidatos`** (`:594` único): la nota de E5 ("la subida a git de candidatos.json parcial no se hace, 52 MB") es correcta para git, pero
   el almacén SQLite sí admite escribir meses sueltos (`datos_io.py` docstring: "solo se reescriben los meses que cambian") y no se aprovecha.
3. **Un error en un solo disco tumba toda la fase y pierde todo** (`:587` `pool.map` sin `try/except` por disco). Ejemplo plausible: `theaudiodb()` `:394` `dt.date.fromisoformat(f)` con una fecha corrupta,
   o `d["artista"]` ausente. `pool.map` relanza la excepción al consumirla y `:594` no llega a ejecutarse.
4. **Entradas antiguas de TheAudioDB (`f == "0"`) no se refrescan nunca** (`:392-396`): el comentario dice "se fecha cuando se vuelva a pedir", pero la rama devuelve antes de pedir. 4.739 de 5.929 entradas locales sin fecha.
5. **TheAudioDB devuelve vacío en el 75 %** (4.442/5.929) y consume ~40 min/carga (`:397-398`). Está documentado (E2, 28 % de artistas con género) y E4 (config `:311`) decidió mantenerla. No es bug, es coste.
6. **Se enriquecen también los candidatos que luego se descartan** (22.890 candidatos vs 17.281 discos): ~25 % de las 3 llamadas Deezer por disco son para discos que `clasificar` descarta.
7. **`ex.guardar()` bajo el hilo principal** (`:590-591`) copia `dict(self.cache)` de 23 MB y lo serializa con `indent=0, sort_keys=True` (`:62`): lento e innecesario (mejor `separators=(",",":")` sin `indent`).
8. **`clasificar_disco` se ejecuta hasta 3 veces por disco** (`:527`, `:566`, `:573`): solo CPU, sin red.
9. **iTunes se consulta dos veces** (`:548`, `:553`; la segunda sale de caché). Hoy `itunes.activo:false`: código muerto.
10. **Discogs usa siempre 2,5 s de intervalo** (`config.yaml:78`) aunque exista `DISCOGS_TOKEN` (en `semanal.yml:100,379` ya se pasa); con token el límite es 60/min (intervalo 1,1 s) → 843 llamadas pasarían de 35 a ~15 min.
11. **Tidal solo se comprueba para discos sin subgénero** (`:529-530` sale antes de `:558`): los enlaces muertos de los demás discos no se detectan (decisión implícita, no documentada).
12. **Canciones/rank de Deezer:** la tarea N9.103-2.4 afirma "0 de 13.556 con popularidad". En la caché local (14-dic) **195.714 de 197.980 canciones traen `r`** (98,9 %). La tarea parece desfasada; verificar con la rama `datos` antes de tocar nada.

### 1.4 Tareas que lo cubren
- **En código y mal etiquetadas (pendiente/en_curso en `tareas.yaml`):** N9.81-B-E2 (reparto del tope TheAudioDB, `:563-581`), E3 (Wikidata en lotes, `:125-176`), E6 (aviso de vacíos, `:99-108`),
  E7 (404 de Discogs, `:111-121`), N9.103-2.3 (acumulativas, `:428`), N9.103-2.11 (ventana de Deezer, `:222`), N9.81-B-E1 (contadores). Falta solo **medirlas en una carga real**.
- **E5 (atómico + punto de control)**: atómico sí; **punto de control y vaciado en SIGTERM: no** (bugs 1-2).
- **Duplicadas:** N9.103-2.2 ≡ N9.102-2.11 (quitar iTunes y Last.fm); N9.100 ≡ N9.103-2.5 (créditos MusicBrainz; ya en `musicbrainz.py:183-195,278-288` y `recoger.py:423,893`,
  con `creditos_por_ejecucion: 300` (`config.yaml:40`): **~57 ejecuciones** para 17.000 discos; en datos locales 388 con créditos).
- **Contradictorias:** E2 dice "decisión del usuario B.6: TheAudioDB no se toca" pero el código y `config.yaml:311` ya aplican E2/E4 ("SE MANTIENE"); E4 sigue "pendiente: no se han leído los términos".
- **Dependen de otra cosa:** N9.103-2.8 y 2.15 (dependen de `N9.102-P4`, almacén); 2.12 depende de 2.7 (300 pares de prueba, no existen).
- **Faltan (no hay tarea):** vaciado SIGTERM + punto de control de candidatos; `try/except` por disco; refrescar `tadb f=="0"`; intervalo de Discogs con token; no enriquecer candidatos ya descartados antes;
  prueba de `enriquecer.main` de punta a punta con red falsa (no existe: ningún test llama a `enriquecer.main`).

### 1.5 Mejores opciones
| Opción | Pros | Contras | Coste |
|---|---|---|---|
| A. `registrar(ex.guardar)` + punto de control de candidatos cada 2.000 discos con `datos_io.escribir` | Corte sin pérdida; reanudar en minutos | Escribir meses al almacén añade segundos por punto | ~30 líneas + 1 test |
| B. Intervalo Discogs 1,1 s si hay token | −20 min/carga | Depende de que el secreto exista; 429 si se equivoca el límite | 5 líneas config + `http.py` |
| C. Discogs: **volcado mensual CC0** en vez de API (`docs/fuentes-y-generos.md:431`) | Sin peticiones; cubre todo | Fichero de GB, parser nuevo | Alto; no urgente |
| D. TheAudioDB: saltar artistas con respuesta vacía <180 d y subir la caducidad de vacíos a 365 d | Menos llamadas; 75 % son vacíos | Un artista nuevo en TADB tarda en aparecer | 3 líneas en `theaudiodb()` |
| E. Enriquecer solo candidatos "vivos" (no descartados en la última clasificación) | −25 % Deezer | Necesita leer descartados del almacén | Medio |
| F. `ex.guardar` sin `indent` y solo si hubo cambios | Menos CPU | — | 3 líneas |

### 1.6 Cómo probarlo en minutos
- **Existe:** `tests/test_enriquecer_datos.py` (E2/E3), `test_enriquecer_avisos_404.py` (E6/E7), `test_escalonado_y_contadores.py` (E1), `test_deezer_generos.py`, `test_discogs_nota_usuarios.py`,
  `test_persistencia.py:249` (SIGTERM con una **fase de prueba genérica**, no con enriquecer).
- **Falta:** (a) test que lance `python -m scraper.punto_control scraper.enriquecer` con `NavegadorFalso` (`tests/conftest.py`), mande SIGTERM a mitad y compruebe que `etiquetas_extra.json` y los candidatos quedan;
  (b) segunda ejecución sin llamadas de red (contador `reales == 0`); (c) test de disco con `fecha` corrupta que no tumbe la fase.
- **Humo:** `python -m scraper.pipeline --humo` (config `humo`, `config.yaml:~620`): TheAudioDB y Tidal a 40, `max_segundos_fase.enriquecer: 420`. Prueba la arquitectura, no el volumen.
- **Muestra local:** copiar 300 candidatos a un directorio temporal y ejecutar con `hilos_enriquecer: 2` y topes de 40 (el ritmo por web lo impone `Navegador`; no se puede acortar sin dejar de cumplir las reglas).

---------------------------------------------------------------------------------------------------

## 2. Bloque Bandcamp (`scraper/bandcamp.py`, 109 líneas; se ejecuta dentro de `recoger`)

1. **Qué hace:** lee páginas de disco ya conocidas (JSON-LD); nunca busca (robots lo veta). `config.yaml:288-291`: 600 páginas por ejecución, en paralelo a MusicBrainz. Ritmo 4,0 s (`config.yaml:77`) → 600 × 4 s = **40 min**.
   Vaciado en SIGTERM: sí (`recoger.py:480`).
2. **Medido:** 13-dic, subdominios `*.bandcamp.com` con 1-2 llamadas de red y el resto de caché (`metricas_carga.json`). En el log del 20-dic: "Bandcamp 600 páginas" (tope alcanzado).
3. **Bugs:** (a) `abiertas` se incrementa **antes** de pedir (`bandcamp.py:38-39`), también si la respuesta sale de la caché HTTP: las lecturas gratuitas consumen el tope de 600 y se leen menos páginas reales;
   (b) un fallo pasajero (timeout, 5xx) devuelve `{}` (`:84-85`) y se guarda **sin caducidad** (`:60`): un disco con error de un día se pierde para siempre.
4. **Tareas:** N9.103-2.9 (emparejar por identificador antes que por texto; `bandcamp.py` listado) y N9.103-2.15 (mover `bandcamp.json` al almacén). No hay tarea para (a) ni (b).
5. **Opción:** contar solo las llamadas con `desde_cache == False`; guardar `{"_no": fecha}` con reintento a 30 días para fallos. Coste: 10 líneas + 2 tests.
6. **Prueba:** `NavegadorFalso` con una página con JSON-LD y otra que devuelve 500; segunda pasada = 0 llamadas.

---------------------------------------------------------------------------------------------------

## 3. Bloque `criticas` (`scraper/criticas_wikipedia.py`, 383 líneas; `referencia_wikipedia.py`, 56)

### 3.1 Qué hace
- Lee por **API MediaWiki en lotes de 20** las listas `List_of_{año}_albums` (3 páginas por año, `config.yaml:230`) y construye artista|título→artículo (`:317-323`, `articulos_de_lista` `:150`).
- Para cada artículo "toca" leer (`motivo_lectura`, `:215`): nuevo, caducado (disco <240 días: `refrescar_dias 14 + hash%7`), o antiguo (≥240 días: cada 120 d, sin tabla cada 365 d, máx. 60/carga).
  Se piden hasta `max_articulos: 1500` (`:343`), extrae `{{Album ratings}}` (`criticas()` `:121`) y fusiona como reseñas vía `wikipedia` (`fusionar_resenas`).
- Guarda caché (`:371`), candidatos (`:372`), la referencia (`guardar_referencia`, `:328`).

### 3.2 Medido
- 20-dic: **22 s** en total; "2.903 discos con artículo en las listas de 2024-2027", "87 de 88 artículos por lotes (0 antiguos de 0)", "947 discos con tabla de críticas · 4.719 reseñas nuevas".
- 13-dic: 32 s. Arranque en frío (sin caché): ~2.900 artículos / 20 por lote ≈ 146 peticiones × 2 s (intervalo por defecto, `en.wikipedia.org` no tiene excepción) ≈ **5 min** (cálculo, no medido).
- Sin medir: crítica C3 (comparar con muestra de 200 artículos) y C4 (cuántos discos con artículo no entran por título distinto).

### 3.3 Bugs / desperdicios
1. **Sin vaciado SIGTERM** y la caché se escribe una sola vez al final (`:371`). Con 22 s de fase es irrelevante en la práctica.
2. **Artículo inexistente no se recuerda** (`:354-356` no cachea lo que no vuelve): 1 de 88 se pide en cada ejecución. Pequeño, pero crece con el número de listas.
3. **Un lote con error `maxlag` o no JSON devuelve `{}` en silencio** (`textos_de_lote` `:196-205` y `leer_por_lotes` `:241-246`): 20 artículos sin leer sin aviso ni reintento; el comentario de `config.yaml:243` ("si el lote falla se lee uno a uno") está **desfasado** (N9.103-3.6 lo quitó).
4. **Las páginas de lista (cientos de KB cada una) se piden en cada ejecución** (`:317-318`) aunque cambien poco; la HTTP-caché las absorbe, pero no hay `If-Modified-Since` propio.
5. `_balanceado` ya devuelve -1 si no cierra (`:46-60`, fix C2 hecho); la **prueba** de N9.81-B-C2 sigue pendiente.
6. Contrato de almacén incompleto (`contratos.yaml:12`): la fase escribe también `data/cache/criticas_wikipedia.json` y `referencia_wikipedia.json` (arquitectura §2.9; N9.103-3.5).

### 3.4 Tareas
- **En código, sin medir:** N9.81-B-C1 (reparto), C3 (lotes). **Pendiente real:** C2 (prueba de plantilla rota), C4 (discos sin artículo por título distinto).
- N9.103-3.6 ("Sacar de criticas la referencia"): ya hecho en código (`referencia_wikipedia.py`); N9.103-3.14 (refrescar antiguos): ya en `motivo_lectura`. Ambas con ruta antigua `scraper/criticas.py` que no existe.
- **Falta:** caché negativa de artículos inexistentes; aviso/reintento de lotes con error; test de lote con `maxlag`.

### 3.5 Opción mejor
Subir `lote` de 20 a 50 (límite de la API) reduce las peticiones en frío de 146 a ~60 (−3 min) con riesgo bajo; añadir reintento de lote con `maxlag`. Coste: config + 10 líneas.

### 3.6 Prueba en minutos
`tests/test_criticas_lote.py`, `test_criticas_bloqueo.py`, `test_criticas_plantillas.py`, `test_criticas_equivalencia.py` existen y corren sin red (`NavegadorFalso`). Añadir: lote con `{"error":{"code":"maxlag"}}` ⇒ 0 artículos y aviso; artículo inexistente ⇒ segunda pasada sin petición.

---------------------------------------------------------------------------------------------------

## 4. Bloque `busqueda_inversa` (`scraper/busqueda_inversa.py`, 314 líneas)

### 4.1 Qué hace
- Elige discos con menos de `min_resenas: 3` reseñas, últimos 150 días, hasta `max_discos: 250` (`elegir_discos` `:100`), con `pendiente()` (`:73`) para no repetir lo ya preguntado (I2) y distinguir error/sin buscador (I3).
- Un hilo por revista (`:236-282`; I4 **ya implementado**), caché guardada cada `guardar_cada: 100` consultas (`:277-279`), tope `max_consultas: 300` y `max_segundos: 900`, resumen en `data/busqueda_inversa.json` y `estado_fuentes.json` (`_resumen` `:163`; I6).
- Acepta un resultado solo si el titular contiene artista y título enteros (`coincide` `:36`), no es entrevista/noticia (`es_resena` `:92`), título ≥3 letras y fecha ±120 días (I5 **ya implementado**).

### 4.2 Medido
| Ejecución | Segundos | Discos | Consultas | Nuevas reseñas |
|---|---|---|---|---|
| 13-dic (carga) | 225 | — | — | — |
| 14-dic | 223,9 | 250 | 300 | 27 |
| 20-dic (`b2.log`) | ~276 (21:24:56→21:29:33, incluye carga y escritura) | 250 | 300 (0 errores) | 40 |
- Por revista el 14-dic: bluesblast 106 consultas/0 aciertos; quietus 59/2; americanauk, twangville, americanahighways 33/2 cada una; **sideline 19/19** (100 % de acierto: sospechoso).
  louderthanwar y regen: "no se pregunta más (robots o bloqueo)" el 20-dic.
- **Plan sin red** (calculado con `elegir_discos` + `plan` sobre los datos locales): ventana 150 d = 1.757 preguntas posibles (1.250 de ellas de las 5 revistas de familia `todas`); ventana 365 d = 54.632;
  todo el catálogo = 112.251. Con 17 revistas a 2 s por web, la revista más cargada (7.892 preguntas en 365 d) tarda ~4,4 h.

### 4.3 Bugs / desperdicios
1. **Consume una consulta del tope aunque la web esté vetada** (`:244-247` incrementa antes de `buscar`; el `except (Prohibido, Bloqueado)` en `:255` hace `return` sin recordar nada):
   louderthanwar y regen vuelven a gastar cada día su consulta y a pedir robots.txt. Debería guardarse `_sin_buscador|…` o `_vetada|…` (como I3) durante `sin_buscador_dias`.
2. **I1 reparte el tope mal:** al valer `todas` para cualquier disco, bluesblast, bluesrockreview, quietus, louderthanwar y psychedelicbaby reciben 5 × 250 = 1.250 de las 1.757 preguntas (71 %).
   Sus aciertos fuera de su género son bajos (bluesblast 0/106). Las revistas de familia concreta (country, synthdark…) quedan con las migajas del tope de 300.
3. **Falsos positivos** (arriba, § 0.5): títulos genéricos («Untitled», título igual al artista) y reseñas de concierto/«reader's pick». `es_resena` solo excluye `news|interview|…`; falta `live review`, `reader`, `pick`, `gig`, y excluir títulos iguales al nombre del artista salvo URL con `review`.
4. **`data/busqueda_inversa.json` contaminado por tests** (`tests/test_busqueda_inversa.py:116`: `cfg["rutas"]` no redefine `busqueda_inversa_resumen`, y `ruta` está parcheada a identidad → escribe `data/busqueda_inversa.json` real).
   La "última ejecución" que ve `validar` es la falsa (`r1`/`r2`, 0 s).
5. Carrera potencial: `cache[clave] = …` fuera de `candado` (`:262-268`) mientras otro hilo vuelca la caché (`:277-279`). Con `sort_keys=True` el volcado ordena una copia, así que **hoy no falla**, pero es frágil.
6. **No hay ventana de fecha por revista**: preguntar por un disco de hace 150 días a una revista que solo reseñó los 30 primeros días da el mismo coste.

### 4.4 Tareas
- **En código (el estado dice otra cosa):** N9.81-B-I1, I2, I3 (en_curso), **I4 (pendiente, pero implementado: hilo por revista y `guardar_cada`)**, **I5 (pendiente, pero implementada la tolerancia de título y fecha; falta la muestra revisada)**,
  N9.103-3.1 (tope bajo y fichero), N9.103-3.7 (déficit <3 implementado; **falta** `categories`/`excerpt`).
- **Pendientes reales:** N9.81-B-I6 / N9.103-3.1 (una **medida real**; el fichero actual está contaminado), I5 (revisión de 50-100 hallazgos en `data/revision_busqueda_inversa.csv`).
- **Duplicadas:** I6 ≈ 3.1; I5 ≈ 3.7 (muestra de 100); I2 se solapa con 3.7 (ambas reordenan la elección).

### 4.5 Mejores opciones
| Opción | Pros | Contras | Coste |
|---|---|---|---|
| A. Reparto equitativo del tope **por revista** (cada una su cupo) y ordenar `todas` por tasa de aciertos observada | Más aciertos por consulta | Hay que acumular estadística (ya hay `por_revista`) | 20 líneas |
| B. Recordar webs vetadas/sin buscador (bug 1) | Ahorra 2 consultas y 2 robots por día | — | 5 líneas |
| C. Subir el tope solo para las revistas de **su** familia (country, synthdark, folk…) | Donde hay aciertos | Las `todas` rinden menos | config |
| D. Pasar a `categories`+`excerpt` (`_fields=link,title,date,categories,excerpt`) y aceptar solo categoría reseña | Menos falsos positivos | Cada revista nombra distinto sus categorías | Medio |
| E. Medir primero el rendimiento sin red con `python -m scraper.busqueda_inversa --seco` y `scraper.medios_rendimiento` | Ya existe, gratis | Es estimación, no medida | 0 |

### 4.6 Prueba en minutos
`tests/test_busqueda_inversa.py` (I1-I6) y `test_busqueda_inversa_dirigida.py`: sin red (`buscar` parcheado). Añadir: (a) `Prohibido` en una revista ⇒ la segunda ejecución no vuelve a preguntar; (b) test con
`tmp_path` para `busqueda_inversa_resumen` (corrige el ensuciado); (c) casos negativos de titular («readers-pick», «live-review», título = artista). Corte y reanudación: ejecutar con `guardar_cada: 1`, matar tras N consultas y comprobar que la caché conserva N.

---------------------------------------------------------------------------------------------------

## 5. Bloque reseñas y medios (`resenas.py`, `medios_*.py`, `data/medios.yaml`)

- **`resenas.py` (216 líneas):** `medio_id` (`:38`), `nota_10` (`:48`), `deduplicar_medios` (`:92`), `normalizar_resenas` (`:121`), `nota_agregada` (`:130`), `leer_agregador` (`:152`), `fusionar_resenas` (`:178`),
  `cobertura_resenas` (`:206`, la **única cifra**; la usan `validar.py:1347` e `informe.py:91`). Ya hecho en código: N9.103-3.2, 3.3, 3.4, 3.11, 3.13. Las tareas siguen "en_curso/pendiente" y citan `scraper/criticas.py`, que no existe.
- **`medios_rendimiento.py`** (78 líneas, sin red): `python -m scraper.medios_rendimiento` da hoy **11.342 discos sin reseña de 17.020** (la tarea 3.8 habla de 7.277: desfasado).
  Estimación (no medida) de ganancia: Angry Metal Guy 2.446 (ya se lee), AllMusic 2.132 (**bloqueado por Cloudflare**), Pitchfork 1.804 (no se lee), Clash 1.400 (bloqueo 403 en sitemap el 20-dic), Louder Than War 1.933 (ya, pero robots lo veta a la búsqueda inversa).
  La propia docstring avisa: vale para ordenar, no para prometer.
- **`medios_lectores.py` (130) y `medios_enlaces.py` (100):** lógica pura sin fase en el pipeline ("ninguna fase la lanza todavía", `medios_enlaces.py`; `medios_lectores` solo lo importan tests). `enlaces_resenas.activo:false`.
  Pitchfork y Consequence están como `decision: leer` en `data/medios.yaml:56-76`, probados **solo con fixtures sintéticas**.
- **`referencia_wikipedia.py` (56):** helpers de clave y de familia; lo usa `criticas` y `validar`.
- **`theaudiodb_artistas.py`, `wikidata_artistas.py`:** módulos de **medida** (decisión sobre campos de artista); no forman parte de la carga. `etiquetas_llm.py`: exportar/aplicar etiquetas para `mapear`; con `llm.activo:false` no gasta.
- **Prueba:** `tests/test_resenas.py`, `test_rendimiento_medios.py`, `test_medios_*.py` existen.

---------------------------------------------------------------------------------------------------

## 6. `resenas_cobertura` 33,5 % (mínimo 50 %): qué lo causa

Datos locales (`data/discos.json`, 14-dic, 17.281 discos; `docs/validacion.md:62` dice 5.677/17.029 = 33,3 %):

| Grupo | Discos | Con reseña | % |
|---|---:|---:|---:|
| Todos | 17.281 | 5.680 | 32,9 |
| Solo radar (todas sus fuentes empiezan por `radar`) | 7.999 | **4** | 0,05 |
| Con alguna fuente editorial | 9.282 | 5.676 | 61,2 |
| Con ≥ 2 fuentes | 9.768 | 4.250 | 43,5 |
| Con ≥ 3 fuentes | 5.802 | 3.499 | 60,3 |
| Disco >240 días | 11.474 | 3.787 | 33,0 (no mejora con la edad) |
Origen de las reseñas (discos): angrymetalguy 1.114, americanahighways 954, americanauk 932, **wikipedia 833**, distortedsound 705, bluesblast 443, getreadytorock 412, louderthanwar 401, klof 371…

**Causa:** el 46 % de lo publicado entra solo por radares (ListenBrainz 13.796, MusicBrainz 6.039, Deezer 3.025 menciones) que no son revistas; son discos de poco eco. Ningún lector los reseña, y las dos vías que podrían
(Wikipedia: solo discos de las listas con artículo; búsqueda inversa: 27-40 aciertos por 300 consultas) mueven decenas, no miles.
**Aritmética:** para el 50 % de 17.020 publicados hacen falta 8.510 discos con reseña, o sea **+2.830** sobre los 5.680 de hoy. Incluso con el tope de 365 días (54.632 preguntas, ~4,4 h por la revista más cargada, **no cabe en una ejecución junto al resto**)
y un acierto optimista del 6 % (el observado, y distorsionado por sideline) serían ~3.300 intentos acertados en el mejor caso irreal; con el 1 % de los «todas» serían ~550.
**La cifra no se arregla con "más carga"**: hay que decidir (lo decide el usuario, no el código) una de estas:
  1. medir sobre el universo que **puede** tener reseña (discos con ≥ 2 fuentes: 43,5 % hoy; con fuente editorial: 61,2 %), manteniendo el 50 %;
  2. no publicar (o marcar "próximamente"/oculto) los solo-radar sin ninguna señal de calidad (≥ 2 menciones);
  3. mantener el universo y **bajar el umbral** a un valor alcanzable (≈ 38-40 %) y tratarlo como objetivo creciente.
  Mientras, añadir lectores reales (Pitchfork, Consequence; AllMusic y Clash están bloqueados) mueve unos pocos puntos (estimación de ganancia sin medir) y es trabajo aparte de la carga.

---------------------------------------------------------------------------------------------------

## 7. Mapa de tareas no hechas de estas fases (59) — qué hacer con cada una

| Ids | Situación real | Acción |
|---|---|---|
| N9.81-B-C1, C3, E1, E5, I1, I2, I3 | En código; falta medir en carga real. **E5 incompleta** (no registra vaciado ni punto de control de candidatos) | Cerrar con la carga; reabrir E5 |
| N9.81-B-E2, E3, E6, E7 | Ya en código y con test | Marcar "hecha en código", medir en carga |
| N9.81-B-E4 | Decidida en `config.yaml:311` (se mantiene) pero sin anotar en `docs/arquitectura.md` | Anotar y cerrar; leer términos TheAudioDB queda como aviso |
| N9.81-B-I4, I5 | En código (hilos, `guardar_cada`, tolerancia título/fecha). I5 le falta la muestra revisada | Cambiar a en_curso; crear `data/revision_busqueda_inversa.csv` |
| N9.81-B-I6 ≈ N9.103-3.1 | Hay que medir una ejecución real; el fichero está contaminado por un test | Arreglar test y ejecutar en la Action |
| N9.81-B-C2, C4 | Pendientes reales (prueba y medida) | Hacer |
| N9.100 ≡ N9.103-2.5 | Código hecho, tope 300 créditos/ejecución → ~57 cargas para todo | Subir tope o aceptar incremental; unificar tareas |
| N9.102-2.9 ≡ N9.103-3.8 | `medios_rendimiento.py` existe; cifras de la tarea (7.277) viejas (hoy 11.342) | Cerrar con la tabla actual en docs |
| N9.102-2.10 (918 agregadores) | Los agregadores son 15 | Anular (N9.103-3.12 ya lo pide y también está pendiente: ejecutarla) |
| N9.102-2.11 ≡ N9.103-2.2 | iTunes ya `activo:false`; Last.fm no hace nada sin clave | Borrar código y config |
| N9.103-2.1 | `metricas_carga.json` ya acumula por servicio | Medir tras la carga; evitar contaminación de tests |
| N9.103-2.3, 2.11 | En código | Medir |
| N9.103-2.4 | Desfasada (98,9 % con rank en caché local) | Verificar en `datos` y cerrar |
| N9.103-2.6, 2.7, 2.12 | Volcado MB / pares de prueba (no es mi fase) | Fuera de este análisis |
| N9.103-2.8, 2.15 | Dependen de `N9.102-P4` (almacén) | Esperar |
| N9.103-2.9, 2.10, 2.13, 2.14 | Mejoras (id antes que texto, `enriquecimiento.yaml`, idioma, cortacircuitos) | Después de lo mínimo |
| N9.103-3.2, 3.3, 3.4, 3.13 | En `resenas.py` (rutas antiguas) | Marcar hechas en código; corregir `cambios` |
| N9.103-3.5 | Dependiente de P4 | Esperar |
| N9.103-3.6, 3.14 | En código (`referencia_wikipedia.py`, `motivo_lectura`) | Marcar hechas, medir |
| N9.103-3.7 | Déficit <3 ya; falta `categories`/`excerpt` y muestra de 100 | Hacer tras medir |
| N9.103-3.9, 3.10 | Lectores sin fase; Metacritic sin probar | Opcional, tras decisión de § 6 |
| N9.103-3.11 | `cobertura_resenas` ya unificada; falla por la cifra real (no por código) | Decisión del usuario (§ 6) |
| N9.103-3.12 | Anular N9.102-2.10 | Hacer (es una línea de yaml) |

---------------------------------------------------------------------------------------------------

## 8. Reglas inquebrantables: dónde se cumplen

- **robots.txt / captcha:** `Navegador` respeta robots (`peticiones.respetar_robots_txt: true`); `Bloqueado`/`Prohibido` se atrapan en `enriquecer.py:79-84`, `criticas_wikipedia.py:236-241`, `busqueda_inversa.py:255-257`, `bandcamp.py:44-47` y paran el servicio **en esa ejecución** (no insisten ni buscan otro camino).
  Pendiente de memoria entre ejecuciones: bug 4.3.1.
- **Bandcamp ≤ 1/4 s:** `config.yaml:77` (4,0 s); la búsqueda de Bandcamp (vetada) no se hace. **MusicBrainz ≤ 1/s:** 1,1 s (`:76`), no lo tocan estas fases salvo `mb` caché.
- **Wikipedia:** API documentada, `maxlag=5`, un solo hilo, intervalo por defecto 2 s, User-Agent con contacto (test en `test_persistencia.py:415`).
- **Sin APIs de pago / solo plan Pro:** `llm.activo:false`; TheAudioDB con clave pública `123` (E4 sin leer términos; riesgo de cierre → N9.103-2.14).
- **Todo configurable:** `config.yaml:285-312` y `:228-244`, `:259-283`. Excepción: `theaudiodb` URL con la clave `123` escrita en el código (`enriquecer.py:399`), 60/14 días de Tidal (`:376`),
  y los umbrales 0,86 de similitud (`:262,342,404`): deberían ir a `data/enriquecimiento.yaml` (N9.103-2.10).
- **Solo discos en inglés:** no lo decide esta fase (lo hace `recoger`/`clasificar`; N9.103-2.13 trata el idioma).

---------------------------------------------------------------------------------------------------

## 9. Lista ORDENADA de cambios mínimos para que estas fases acaben en una ejecución (carga incremental)

Estimación del tiempo resultante, en régimen incremental con caché caliente: **enriquecer 20-25 min** (con Discogs a 1,1 s si hay token; si no, 40 min), **criticas ~0,5 min**, **busqueda_inversa ≤ 15 min** (tope `max_segundos: 900`).
Total ~40-60 min dentro de los 320 min. El arranque en frío (§ 0.10) **no** cabe en una ejecución y se reparte en varias cargas diarias gracias a las cachés escritas por clave.

1. **Arreglar los tests que escriben en `data/`** (`tests/test_busqueda_inversa.py:116` y los de métricas): redirigir `busqueda_inversa_resumen`, `metricas_carga`, etc. a `tmp_path`; restaurar `data/busqueda_inversa.json` desde `datos`. Sin esto no se puede medir (N9.81-B-I6).
2. **`enriquecer`: `registrar(ex.guardar)`** en `main()` (como `recoger.py:476-480`) para que SIGTERM vacíe la caché (5 líneas + test con `punto_control`).
3. **`enriquecer`: `try/except` por disco** en `procesar` (contar `errores`, seguir) y **escribir candidatos cada 2.000 discos** con `datos_io.escribir` (solo meses que cambian). Así un corte o un disco raro no tira 43 min.
4. **`busqueda_inversa`: recordar webs vetadas/sin buscador** (louderthanwar, regen) y **repartir el tope por revista**; endurecer `es_resena` (live review, reader's pick, título = artista). Crear `data/revision_busqueda_inversa.csv` con 50 aciertos y su comprobación semanal.
5. **`enriquecer`: TheAudioDB** — refrescar `f=="0"`, caducidad larga a los vacíos (`:392-396`); **Discogs** intervalo 1,1 s si `DISCOGS_TOKEN` (config condicional).
6. **`criticas`:** caché negativa de artículos inexistentes y reintento/aviso de lotes con `maxlag`; subir `lote` a 50; `bandcamp`: no contar lecturas de caché en `abiertas` y dar caducidad a los `{}` por error.
7. **Decisión del usuario sobre la cifra de reseñas** (§ 6): sin ella, `resenas_cobertura` seguirá en fallo aunque todo lo anterior vaya bien. Después, lanzar **una carga en la Action** (`modo=completa`) y cerrar con sus números las tareas "falta medir"
   (C1, C3, E1-E3, E5-E7, I1-I6, 2.1, 2.3, 2.11, 3.1). Limpiar `tareas.yaml` (duplicadas y desfasadas, § 7).

Orden recomendado de comprobación sin gastar red: pruebas unitarias nuevas (minutos) → `python -m scraper.pipeline --humo` (<25 min, rama `datos-humo`) → carga completa en Action.
