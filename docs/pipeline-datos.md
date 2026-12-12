# Procesos de datos — revisión (N9.81, empezada el 13-dic-2026)

Estado: **primera pasada, solo lo comprobado leyendo el código y la configuración o midiendo.** Lo que no está comprobado va marcado
«por medir». Falta: leer cada fase entera, medir tiempos por fase y llamadas reales por servicio, y decidir con números.
Corrección a lo que dije el 13-dic: «21.839 consultas a MusicBrainz» era el número de **discos candidatos** de la fase `recoger`; las
llamadas reales a la API son menos (la fase cuenta también las que salen de la caché). Cuántas son, por medir.

## 1. Quién lanza qué

| Workflow | Cuándo | Qué hace | Cola |
|---|---|---|---|
| `semanal.yml` «Actualización de datos y web» | cada día 04:47 UTC (reanuda lo que quedó a medias), sábados 05:23 UTC, o a mano con `modo` (incremental · completa), `fases`, `solo`, `fechas` | recoge, enriquece, clasifica y genera la web; sube a la rama `datos` | **grupo `datos`, sin cancelar**: una carga de 5 h bloquea cualquier otra (también la fase `web` de 2 min) |
| `universo.yml` | (por leer) | radar de MusicBrainz/ListenBrainz para medir cobertura | (por leer) |
| `publicar.yml` | al cambiar `site/**` en main, tras fusionar una rama, al acabar la carga | despliega Pages: código de main + datos de `datos` + `scraper.web --previa` | grupo `publicar`, propio |
| `publicar-rama.yml` | tras Pruebas en verde | fusiona la rama a main si la puerta pasa | — |
| `pruebas.yml` | cada envío (menos solo-documentos) | pytest en paralelo y navegador en 3 procesos | — |

Medido: incremental ≈ **9 min** (fases 2,3 min + validación 6 min). Completa ≈ **5 h** (la #96 va por 4 h 58 min en `recoger`).

## 2. Datos y fechas

`data/config.yaml → ventana`: últimos **5 meses**, próximos **6 meses** y los años enteros **2025 y 2026** (`anios_completos`). Los años
anteriores solo salen de las 22 listas de fin de año (`data/listas_anuales.json`). La incremental relee las **3 últimas semanas** de cada
fuente (`dias_relectura_incremental: 21`); lo ya leído hace menos de **30 h** no se vuelve a pedir (`horas_validez_lecturas`); la caché HTTP
vale **20 h** (`cache_horas`); «no está en MusicBrainz» caduca a los **10 días**, «no está en Deezer» a los **7**, la discografía del artista a los **60**.

## 3. Fases (`scraper/pipeline.py → FASES`, en este orden y una detrás de otra)

recoger → enriquecer → criticas (Wikipedia) → busqueda_inversa → clasificar → mapear (etiquetas nuevas con Wikidata y, si hay token, Claude del plan Pro)
→ clasificar_2 → artistas (MusicBrainz + ListenBrainz + Deezer) → informe → portadas → web → referencias → validar → auditoria.

Paralelismo **comprobado en el código**: `recoger` lee fuentes con `hilos_fuentes` y consulta MusicBrainz con `hilos_musicbrainz: 4`;
`enriquecer` usa `hilos_enriquecer` (valor por defecto 1); `radar` 4 hilos; el resto es secuencial. Las fases no se solapan aunque llamen a
servicios distintos.

## 4. Hallazgos comprobados

1. **Capa HTTP** (`scraper/http.py`): `requests` síncrono con un candado por servidor que **duerme mientras lo tiene**: el ritmo máximo por
   servidor es 1/intervalo (MusicBrainz 1,1 s, Bandcamp 4 s, Discogs 2,5 s, Deezer 0,25 s, Wikidata 2 s). Los hilos solo ocultan la latencia.
   Sin peticiones condicionales (ETag/If-Modified-Since), sin HTTP/2, sin reintento con retroceso exponencial salvo 503 de MusicBrainz y 429.
2. **Persistencia = git**: la caché HTTP guarda **un fichero JSON por URL con el texto entero** (127.357 ficheros de los 147.482 de `datos`),
   el historial de `datos` pesa ~1,2 GB y cada checkout o fetch lo paga. Es base de datos hecha con ficheros sueltos en git.
   (Ya se evita bajarlo entero en Pruebas: N9.70.)
3. **Tiempo total = suma de fases**, aunque el límite real es **por servidor**: mientras `recoger` espera a MusicBrainz, Deezer, Discogs o
   Wikidata no se usan. Con las fases de servidores distintos a la vez, el tiempo sería el del servidor más lento, no la suma. Por medir cuánto.
4. **Una sola cola `datos`** para todo: una carga de 5 h impide regenerar la web (2 min) tras un cambio de formato de datos (p. ej. N9.80).
5. **ListenBrainz ya se usa por lotes** (`POST /1/popularity/artist` y `/release-group`, hasta `MAX_ITEMS_PER_GET` por llamada): bien.

6. **La carga completa #96 (5,5 h) no guardó nada** (comprobado en su registro y en la rama `datos`). El proceso se paró solo a los 320 min
   («Parado a los 320 min a propósito: se reanuda en la ejecución diaria») cuando MusicBrainz iba por 20.900 de 21.839 y la fase `recoger`
   no había terminado. GitHub la marcó como **success**. Los datos se suben a git **solo al acabar cada fase** (`git_guardar`), y el estado
   de la ejecución (`data/estado_pipeline.json`) también, así que una parada a mitad de una fase pierde el estado. Solo sobreviven las
   páginas y lecturas (caché de Actions, válidas 20 h y 30 h). La promesa del comentario «se reanuda en la ejecución diaria» no se
   cumple para una parada dentro de una fase: la diaria ve el estado anterior («terminada») y dice «nada que reanudar». Dos defectos de
   diseño: (a) no hay punto de control dentro de una fase larga; (b) el resultado de una parada se marca success.
   El 12-dic a las 15:02 UTC se relanzó la completa (#97) para aprovechar la caché de lecturas; si tarda mucho menos que 5 h, se confirma que la caché sirve.

## 5. Alternativas verificadas que existen (a medir antes de adoptar)

| Qué | Dato comprobado el 13-dic | Para qué serviría |
|---|---|---|
| Volcados JSON de MusicBrainz (`data.metabrainz.org/pub/musicbrainz/data/json-dumps/`, dos veces por semana) | `release-group.tar.xz` ≈ 1 GB, `artist.tar.xz` ≈ 2 GB, `release.tar.xz` ≈ 23 GB | Resolver discos y artistas en local, sin una llamada por disco; la API solo para lo nuevo. Por medir: qué parte de las llamadas actuales se evita y cuánto cuesta bajar y filtrar 1–3 GB en Actions |
| Volcados completos (`fullexport`, `LATEST` = 20261210) | tablas en `mbdump-*.tar.bz2` (alguna de 16 GB) | Base local completa; probablemente excesiva |
| ListenBrainz `POST /1/popularity/*` por lotes | existe para artista, recording, release y release-group | ya adoptado en parte |
| Discogs volcados mensuales | el índice S3 respondió 403 desde aquí; **no verificado** | por comprobar con otra ruta |

## 5 bis. Tiempos medidos de una carga completa real (run #89 del 8-dic, 2 h 42 min de fases + 6 min de validación)

Sacados del registro de GitHub Actions (marcas de hora de cada fase). La #96 de hoy tarda ~5 h porque hay más candidatos (21.839 frente a 7.014).

| Fase | Duración | Qué ocupa ese tiempo (medido en el registro) |
|---|---|---|
| recoger · leer fuentes | **63 min** (13:01 → 14:04) | ~30 fuentes; las grandes: Wikipedia 3.564 items, Loudwire 2.096, scm_radar 716; **15.044 peticiones HTTP** |
| recoger · emparejar con MusicBrainz | 14 min | 7.014 candidatos, solo **502 llamadas reales** (el resto, caché); a 1,1 s cada una son ~9 min |
| recoger · «menciones emparejadas» | **15 min** | 4.824 menciones, 1.561 emparejadas: **no hay llamadas en ese rato**, es cálculo (por qué tarda 15 min: por medir, candidato a O(n²) en comparar nombres) |
| enriquecer | **45 min** | 17.908 discos revisados con muy pocas llamadas: Deezer 745, **TheAudioDB 1.205 (a 2,2 s = 44 min)**, Discogs 133, Tidal 84, Wikidata 4. Un solo hilo (`hilos_enriquecer` = 1): las esperas de cada servidor se suman |
| criticas | 41 s | 1.943 discos con artículo en Wikipedia |
| clasificar / clasificar_2 | 17 s / 16 s | |
| mapear | 4,6 min | «LLM: sin clave configurada; se usa solo Wikidata» (en esa carga) |
| artistas | 12 min | 8.118 artistas con identificador |
| informe | 4 s | |
| portadas | 6 min | |
| web, referencias, validar, auditoria | 15 s, 16 s, 23 s, 5 s | |
| Validación (navegador + comprobaciones) | 5,8 min | paso aparte |

Lectura: **ninguna fase está limitada por el ancho de banda**; el tiempo son esperas obligadas entre peticiones (por servidor) y cálculo en un solo hilo.
Con servidores distintos a la vez, enriquecer pasaría de ~45 min a lo que tarde el servidor más lento (TheAudioDB, ~44 min) y **solo ahí hay
que atacar**: ¿hace falta TheAudioDB en 1.205 discos, o se pide solo a los que no tienen otro dato? Eso es una decisión de negocio, no de velocidad.

## 6. Lo que falta por revisar (por hacer, en este orden)

1. Medir por fase: tiempo, nº de llamadas por servicio y cuántas salen de caché (registro de la próxima carga; hoy la fase imprime «consultas» sin separar caché).
2. Leer cada fase entera: `recoger` (lectores, `_fusionar`, reglas), `enriquecer`, `criticas_wikipedia`, `busqueda_inversa`, `clasificar`, `mapear`, `artistas`, `informe`, `portadas`, `web`, `referencias`, `validar`, `auditoria`, `universo`, `radar`.
3. Casos límite y de error de cada una: sin red, 429/503, captcha (parar y avisar, regla del usuario), respuesta vacía, fuente que cambia de formato, datos duplicados, fecha futura, disco sin artista, cortes a mitad (reanudación).
4. Alternativas de **persistencia** (SQLite/Parquet con DuckDB, caché comprimida, activos de release en vez de git) y de **concurrencia** (asyncio/httpx con un cubo de fichas por servidor y fases solapadas).
5. Alternativas de **clasificación** sin llamar a un modelo de pago: ya medidas NLI y sentimiento (N0.21/N0.23, no adoptadas); por revisar embeddings locales y reglas.
6. Separar la **cola de la fase web** de la carga (grupo de concurrencia propio) y cómo evitar dos escritores en la rama `datos`.
7. Decidir y proponer: cada mejora con su medida, riesgo y orden; una tarea por mejora.


## 7. Qué se espera hoy de una arquitectura de datos como esta (mensaje 281) — EN CURSO

Estado honesto: **todavía no está hecho**. Hasta ahora se revisó lo que existe (secciones 1–6), no se partió de lo que debería tener.
Lista de criterios que se usarán para puntuar cada fase (cada criterio, con lo que hay y lo que falta, se rellena y verifica con código y medidas; nada se da por hecho sin comprobarlo):

1. Idempotencia y reanudación dentro de cada fase (puntos de control; una parada no pierde trabajo). Visto: **falla** (hallazgo 6).
2. Estado de la ejecución visible y fiable (éxito real vs. parada parcial, que no salga «success»). Visto: **falla**.
3. Observabilidad: llamadas reales vs. caché por servicio, tiempos por fase y por servicio, errores, alertas. Parcial (tiempos por fase sí; llamadas por servicio no).
4. Límites y cortesía con cada servicio (intervalos, 429/503, robots.txt, captcha → parar y avisar). Hay intervalos por servicio; falta comprobar cada servicio contra sus condiciones actuales.
5. Rendimiento: concurrencia por servicio (hoy casi todo en un solo hilo), carga masiva (volcados) en vez de llamada a llamada, caché condicional (ETag).
6. Calidad de datos: validación de esquema en cada salida, detección de cambios de formato de una fuente, duplicados, cobertura por fuente.
7. Linaje y procedencia: de qué fuente y fecha sale cada dato (hay parte; falta comprobarlo campo a campo).
8. Evolución del esquema y reproceso: cambiar una regla no debe obligar a volver a descargar todo (separar «descargar bruto» de «interpretar»). Hoy la caché de páginas y lecturas ayuda, pero la interpretación y la descarga van juntas en `recoger`.
9. Planificación y concurrencia entre ejecuciones (grupos de concurrencia, dos escritores sobre `datos`, cancelaciones).
10. Persistencia y almacenamiento: git con JSON (histórico ~1,2 GB) frente a alternativas (SQLite/Parquet, artefactos, releases).
11. Seguridad y secretos (solo secretos del repositorio, mínimos permisos del token).
12. Coste: sin APIs de pago; minutos de Actions; límites del plan.
13. Pruebas y entornos: datos de ejemplo reproducibles, pruebas por fase sin red, simulacro de fallos (429, 503, corte).
14. Operación: qué hace una persona cuando algo falla, cuánto tarda recuperarse, documentación mínima.
15. Configurabilidad: todo en `data/*.yaml` y sin datos en el código (comprobar con búsqueda automática).

Siguiente: puntuar cada criterio por fase con evidencia, y de cada fallo sacar una tarea con su comprobación.


## 8. De dónde salen los 21.839 candidatos y por qué MusicBrainz tardó 250 min (medido el 13-dic con el registro de #96 y los datos de `datos`)

- **Entradas:** 72 fuentes leídas, 77.563 items. Tres fuentes dan 52.162: `yearendlists` 32.797, `radar_deezer` 11.001, `radar_musicbrainz` 8.364. Agrupados por (artista, título) y tras quitar menciones/EP/reediciones quedan **21.839 candidatos**; 1.908 se descartan por la fuente; 7.091 son menciones.
- **No es un error:** la ventana abarca desde el 1-ene-2025 hasta el 2027 (`anios_completos: [2025, 2026]` + 5 meses atrás + 6 adelante), unos 700–1.100 discos al mes. El resultado final de la carga #89 fue 17.908 candidatos tras reglas y 13.013 discos en la web.
- **Por qué tarda:** cada candidato sin respuesta guardada cuesta 1–3 llamadas a MusicBrainz (búsqueda, búsqueda por apellido, detalle) con ≥1,1 s entre llamadas. La caché de `musicbrainz.json` tiene 22.268 búsquedas de disco, de las cuales **7.027 (32 %) son «no encontrado»** y se vuelven a buscar a los 10 días (`dias_reintento_musicbrainz`). Todas se grabaron en dos días (5 y 13 días de edad), así que **caducan juntas**: 2.097 estaban caducadas en #96 y otras 3.190 caducan a la vez en pocos días. Es una oleada, no un ritmo constante. Con 8.409 llamadas a ~1,8 s cada una salen los ~250 min observados.
- **Corrección a lo dicho antes:** la cifra «7.014 candidatos, 502 llamadas reales» de #89 no es comparable con estas (otro momento de la caché); no la uso.
- **Hipótesis pendiente de medir:** qué parte de los no encontrados son discos que de verdad no están en MusicBrainz (novedades de Deezer sin alta) y cuáles son fallos de emparejado (nombre del artista distinto). Se mide cruzando contra el volcado de MusicBrainz.
- **Propuesta (tareas en N9.81):** (1) emparejar con el **volcado JSON de `release-group` de MusicBrainz** (~1 GB, se actualiza dos veces por semana) en local, sin llamadas ni límite de 1 s, y llamar a la API solo para lo que falte; (2) reintentos de «no encontrado» escalonados por disco, no todos a la vez; (3) guardar la caché de MusicBrainz cada N discos para que una parada no pierda trabajo.
