# EA-01 · Estado del arte: orquestación, reanudación y CI de cargas largas
Fecha del estudio: 21-dic-2026. Solo lectura del repo + internet. Marco: **VERIFICADO** = leído hoy en la fuente (URL citada); **NO VERIFICADO** = recuerdo o inferencia mía. No pude llamar a la API de GitHub de otros repos (el proxy lo bloquea), así que **no tengo versiones/fechas de actionlint, zizmor, pinact ni de las acciones** salvo lo que dice cada README. Las versiones de las librerías Python salen del JSON de PyPI de hoy (verificado).
Lo que ya dicen los informes 04 y 06 (hallazgos H1–H8, P8, opciones A–E) **no se repite**: aquí se contrasta con el estado del arte.

## 0. Hechos verificados que condicionan todo lo demás

| Hecho | Fuente (leída hoy) |
|---|---|
| Cada job en runner de GitHub: **máximo 6 h**; un run completo: 35 días; matriz: **máx. 256 jobs** por run; plan gratuito: **20 jobs simultáneos**; 500 runs/10 s; `GITHUB_TOKEN`: 1.000 peticiones/hora/repo; caché: 10 GB por repo, **200 subidas/min**; artefactos 500 MB (Free) | https://docs.github.com/en/actions/reference/limits |
| Caché: se borra lo no usado en **7 días**; al llenarse, borra por último acceso; `restore-keys` por prefijo, gana el más reciente; **un run solo restaura cachés de su rama o de la rama por defecto; nunca de ramas hermanas/hijas** | https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching |
| Concurrencia: por defecto **1 en marcha + 1 pendiente** (el pendiente nuevo sustituye al anterior). Novedad: `queue: max` → hasta **100 pendientes**, en orden; no se combina con `cancel-in-progress: true`. Changelog del 7-may-2026 (según búsqueda; la página de docs no da fecha) | https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency · https://blog.github.com/changelog/2026-05-07-github-actions-concurrency-groups-now-allow-larger-queues/ |
| Releases: cada asset **< 2 GiB**, hasta 1.000 assets por release, **sin límite de tamaño total ni de ancho de banda** | https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases |
| MusicBrainz: «límite ≈ **1 petición/s de media por IP**»; si se pasa, **se rechaza el 100 %** de esa IP hasta bajar; User-Agent con contacto; límite global ≈300/s; la página dice que las reglas son de 2012 y «pueden cambiar». **No dice nada de varias IPs.** | https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting |
| Política de organización «exigir SHA completo» (changelog 15-ago-2025): los workflows con acciones sin SHA completo **fallan**; es todo o nada; las acciones locales pasan | https://blog.github.com/changelog/2025-08-15-github-actions-policy-now-supports-blocking-and-sha-pinning-actions/ (+ pruebas de terceros: dev.classmethod.jp, zenn.dev/shunsuke_suzuki; discrepan en detalles) |
| Versiones PyPI (hoy): dlt 1.33.0 (2-dic-2026, Apache-2.0), dagster 1.13.35 (18-dic-2026, Apache-2.0), prefect 3.9.8 (10-dic-2026, Apache-2.0), sf-hamilton 1.90.0 (25-abr-2026, Apache-2.0), snakemake 9.27.2 (15-nov-2026, MIT), doit 0.37.0 (9-feb-2026, MIT), dvc 3.67.1 (31-mar-2026, Apache-2.0), luigi 3.8.1 (7-may-2026), apache-airflow 3.4.1 (11-dic-2026, Apache-2.0) | `https://pypi.org/pypi/<paquete>/json` |

## 1. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Ahorro / mejora esperada |
|---|---|---|---|---|
| Orquestador `scraper/pipeline.py` (531 l.) | Script propio: lista `FASES` (l.34-49), estado en JSON, `subprocess` por fase, parcial=75 | Quedarse; añadir **contratos entre fases** (ya hay `contratos.yaml`) y subpasos con huella | **ADOPTAR** (mejorar lo propio) | Evita reescritura; quita el «reanuda y repite» sin framework. No medido |
| Idem, frente a frameworks | — | Dagster / Prefect / Airflow / Kestra / Luigi | **DESCARTAR** | Exigen servidor/UI o añaden deps y estado propio; Actions ya es el planificador |
| Idem, DAG de fases | Lista lineal de 14 fases | DAG **mínimo propio** (campo `depende` en `contratos.yaml`) + `doit`/Snakemake solo si hace falta paralelismo | **PROBAR** (medida abajo) | Solo útil para paralelizar fases independientes (informe‖portadas‖referencias). No medido |
| Fase `recoger/enriquecer` (huella de entrada) | Reanudar = repetir la fase apoyándose en caché HTTP | Estado por *unidad de trabajo* en SQLite (patrón *dlt*: cursores + estado versionado), o `doit` (`file_dep`/`uptodate`) | **PROBAR** `doit` en 1 fase; **DESCARTAR** dlt entero | Reanudación sin repetir peticiones; no medido |
| Particionado en shards paralelos (artistas ×4 por MBID) | Un proceso, 1 petición/1,1 s (`config.yaml:129-134`) | Matriz de jobs | **DESCARTAR para MusicBrainz** (elude la regla); **ADOPTAR para fuentes en hosts distintos** | MB: 0. Otras fuentes: ya hay hilos (`hilos_fuentes: 6`); el cuello real no es el reloj de GitHub |
| 61.000 consultas a MB | API a 1/s | **Volcado JSON de MB** (ya propuesto en 04-artistas, opción D) | **ADOPTAR** (es la única vía que reduce horas sin saltar la regla) | De ~8 h de API de artistas a minutos de lectura local; ver informe 04 |
| Caché `actions/cache` (`semanal.yml:76-88,244`) | Un tar zstd por run, clave `cache-datos-<run_id>` | Release «almacén» (assets < 2 GiB) como respaldo; la caché solo para HTTP | **PROBAR** (opción B de 06-infra) | Quita el problema de ámbito por rama (H6) y el LRU de 7 días |
| Concurrencia `semanal.yml:42-44` | `cancel-in-progress:false`, grupo `datos` | `queue: max` (≤100 pendientes) | **ADOPTAR** | Un cron que llega con un relanzado pendiente ya **no lo pisa** |
| Relanzado en cadena (`semanal.yml:250-264`) | `gh workflow run … --ref main`, tope 4, pierde parámetros | Mantener, pasando `fases/solo/fechas`; o un único job largo con **bucle de 5 h 40** y relanzado | **ADOPTAR** (pasar parámetros) | Sin pérdida de parámetros |
| Linter de workflows | `tests/test_workflow.py` (23 comprobaciones de texto) | **actionlint** (MIT) + **zizmor** (MIT) en `pruebas.yml` | **ADOPTAR** ambos | Cazan expresiones/shell/inyección/permisos antes de lanzar; no medido |
| Pin de acciones | `@v4`, `@v5` (tags) | `pinact run` + dependabot (ya hay `dependabot.yml`, mensual) | **ADOPTAR** | Cierra A14; coste 1 commit |
| Reusable workflows | Pasos copiados en `semanal/universo/volcados` | `workflow_call` para «restaurar caché + sincronizar + guardar» | **PROBAR** | Menos duplicación; riesgo bajo |
| Observabilidad por fase | `registrar_metricas` solo al terminar (`pipeline.py:304-321,519-522`) | `GITHUB_STEP_SUMMARY` + métricas por fase escritas en cada punto de control | **ADOPTAR** | Ver en 10 s qué fase gasta y cuántas peticiones vienen de caché |
| Pruebas de corte | `test_persistencia.py` (TERM simulado) | Fixture con remoto git bare + SIGKILL (P8 de 06-infra) | **ADOPTAR** | Valida la reanudación en ~60-90 s en vez de 2 días |
| DVC (datos versionados) | git `datos` | DVC con remoto | **DESCARTAR** | Necesita almacenamiento remoto aparte; Release ya cumple |
| Dagger (CI portable) | Actions YAML | Dagger | **DESCARTAR** | Añade motor de contenedores; nuestro problema no es portabilidad |

## 2. Detalle por alternativa

### 2.1 Cargas largas e idempotentes en Actions (lo que se hace hoy)
Patrones usados por proyectos reales (conocimiento general, **NO VERIFICADO** proyecto por proyecto; solo el primero está leído):
1. **Git scraping** (Simon Willison, 9-oct-2020, https://simonwillison.net/2020/Oct/9/git-scraping/, leído): un workflow programado trae datos y los *commitea* si cambian. Es lo que hace nuestra rama `datos`. Funciona para ficheros pequeños y de texto; **no** para binarios de 70 MB (H7 de 06-infra).
2. **Reanudar por autorrelanzado** (nuestro `semanal.yml:250-264`): un job corta a las ~5 h 20 y se vuelve a lanzar con `workflow_dispatch` vía `github.token`. Es el patrón estándar; lo nuestro está bien hecho, pero pierde `fases/solo/fechas` y la entrada caduca a los 3 días (H5).
3. **Estado en un asset de Release** (NO VERIFICADO en proyectos concretos; el límite sí está verificado: 2 GiB por asset, sin tope de ancho de banda). Ventaja decisiva frente a la caché: **no tiene ámbito por rama** y no caduca a los 7 días.
4. **Matriz dinámica** (`strategy.matrix: ${{ fromJSON(...) }}`, máx. 256 jobs, 20 simultáneos en plan gratuito: verificado). Sirve para trocear trabajo de **cómputo local o de hosts distintos**.

Integración en lo nuestro: `semanal.yml` (l.42-44 concurrencia; l.250-264 relanzado; l.74-95 cachés), `pipeline.py:381-394` (caducidad y reanudación).
Coste: 0 €. Riesgo: bajo en `queue: max`; medio en Release (hay que escribir subir/bajar y purgar).

### 2.2 `queue: max` en la concurrencia — **ADOPTAR**
- Fuente: docs de concurrencia (leída) y changelog 7-may-2026 (vía búsqueda).
- Resuelve: hoy **solo hay 1 pendiente por grupo** (06-infra §1 «Cola» lo reconoce como «inocuo»); con `queue: max` los 100 pendientes se ejecutan en orden. No es compatible con `cancel-in-progress: true`; el nuestro es `false`: compatible.
- Cambio: `semanal.yml:42-44` añadir `queue: max` dentro de `concurrency`. **Ojo:** `actionlint` debe ser una versión que lo entienda (hay un issue de terceros que lo menciona: «after actionlint support», NO VERIFICADO el número de versión). Prueba barata: `actionlint` local sobre el yml.
- Riesgo: 100 pendientes pueden acumular ejecuciones «reanudar» inútiles; como `--solo-reanudar` sale rápido si no hay nada, es barato.

### 2.3 Particionado en shards (artistas en 4 jobs por MBID) — **análisis honesto**
Lo que se pide: 4 jobs en paralelo, cada uno con su IP de runner y su 1 petición/s.
- Hecho verificado: MB limita «≈1/s de media **por IP**» y rechaza todo lo que pase; la página **no menciona varias IPs**. Los runners de GitHub tienen IPs distintas (inferencia mía, plausible).
- **Mi conclusión: sí elude la regla del usuario aunque técnicamente cada IP cumpla.** La regla del usuario es «MusicBrainz ≤ 1 petición/s» para *nuestro proyecto*, y la regla del proyecto añade «tampoco desde otras máquinas, redes o servicios intermedios» para los bloqueos. El efecto neto de 4 shards es **4 peticiones/s de un mismo cliente (mismo User-Agent)** contra un servicio gratuito y voluntario; la propia página recomienda repartir el trabajo y no abusar. Si MB se lo tomase mal, el bloqueo sería del User-Agent, que es de toda la aplicación. Además la regla del usuario no distingue IPs.
- Por tanto: **DESCARTAR para MusicBrainz, Bandcamp y cualquier host con límite propio**. Si el usuario quisiera esa vía, tendría que pedirla expresamente (y mejor pedir permiso a MB; el volcado es la alternativa legítima).
- Lo que **sí** es legítimo: trocear en paralelo fases cuyo límite es **por host distinto** (Deezer, ListenBrainz, Wikipedia, revistas): ya lo hacen los hilos (`hilos_fuentes: 6`, `config.yaml:134`; `artistas.py:371,880` usan 2-3 hilos). Un job extra solo añadiría complejidad (checkout, caché, merge) sin acelerar un reloj que no es el cuello.
- La mejora real y legítima de las 29.000 consultas: **leer el volcado de MB** (informe 04, opción D) y dejar la API solo para el relleno.

### 2.4 Orquestadores ligeros (¿tienen sentido sin servidor propio y de pago?)
Versiones verificadas en PyPI hoy. Qué hacen exactamente, de recuerdo salvo lo anotado (NO VERIFICADO si no hay URL):
| Herramienta | Qué ofrece | Sin servidor | Veredicto y razón |
|---|---|---|---|
| **dlt** 1.33.0 | Extraer/cargar con cursores incrementales y estado del pipeline guardado en el destino. La guía de despliegue en Actions (https://dlthub.com/docs/walkthroughs/deploy-a-pipeline/deploy-with-github-actions, leída) solo genera el workflow y avisa de que el cron de GitHub tiene ≈30 min de imprecisión; **no explica la persistencia del estado ni tiempos máximos** | Sí, pero el estado vive en el destino (necesitaría una BD) | **DESCARTAR**: nuestra «extracción» son scrapers con reglas propias; dlt no aportaría las reglas de cortesía ni el contrato de fases; solo copiar la *idea* (cursor + huella por unidad de trabajo) |
| **Dagster** 1.13.35 | Activos con partición y reintento, UI. README leído: Apache-2.0, Python ≥3.9 | Se puede ejecutar en proceso (NO VERIFICADO aquí) | **DESCARTAR**: dependencia pesada, estado propio (SQLite/Postgres), la UI no sirve en Actions |
| **Prefect** 3.9.8 | Flujos con reintentos y estado; el modo gratuito sin servidor es limitado (NO VERIFICADO) | Parcial | **DESCARTAR**: mismo motivo; la nube es de pago a partir de cierto uso |
| **Airflow** 3.4.1 | Planificador completo | No (servicios) | **DESCARTAR** |
| **Luigi** 3.8.1 | Tareas con salidas «objetivo» (parecido a Make); Python <3.14 | Sí | **DESCARTAR**: python ≤3.13 limita, y poca ventaja sobre lo propio |
| **Kestra** | Orquestador en Java con servidor | No | **DESCARTAR** (servidor) |
| **Hamilton** 1.90.0 | DAG de funciones Python | Sí (es una librería) | **DESCARTAR**: para transformaciones de datos en memoria, no para fases de red largas |
| **doit** 0.37.0 (MIT; README leído: tareas = funciones Python, re-ejecuta solo si cambian dependencias de fichero, ejecución concurrente) | Make en Python | Sí, 1 dependencia ligera | **PROBAR** en una fase (ver §3, decisión 4): da DAG + «actualizado/no» sin servidor |
| **Snakemake** 9.27.2 (MIT) | Make para ciencia, con reanudación por ficheros de salida | Sí | **DESCARTAR**: sintaxis propia, tiempo de arranque, pensado para ficheros no para APIs lentas |
| **DVC** 3.67.1 | Versionar datos con remoto externo | Sí, pero necesita almacenamiento | **DESCARTAR**: Release ya hace de remoto gratuito |
| **Dagger** | CI portable con contenedores | Necesita motor | **DESCARTAR** (NO VERIFICADO; irrelevante para nuestro problema) |

Veredicto general: **ninguno** resuelve nuestro problema real (reloj de 1/s de MB + persistencia fiable entre runners). Los frameworks añaden estado propio y dependencias; lo que falta lo da un contrato de fases y pruebas de corte, ambos baratos y ya a medio hacer (`data/contratos.yaml`, `almacen.py`).

### 2.5 ¿Pasar de un proceso a un DAG de fases con contratos? — **PROBAR, no reescribir**
Hoy: `FASES` lineal (`pipeline.py:34-49`), cada fase es un proceso (`_correr`, l.264-276) y los contratos existen para 5 fases (`almacen.contratos.yaml`; mapear/artistas/web «siguen siendo borrador», 06-infra §2.6).
- Qué se ganaría de verdad: (a) paralelizar fases independientes: tras `clasificar_2`, `informe`‖`portadas`‖`referencias` no se leen entre sí (comprobación con `contratos.yaml:lee/escribe`: NO verificada por mí fase a fase); (b) **reanudar sin repetir**: «hecho = subpaso + huella de las entradas» (N9.133); (c) rechazo temprano de una fase con entradas que no existen (ya lo hace `ContratoIncumplido`).
- Qué NO se ganaría: velocidad en lo que manda (artistas/enriquecer son de cola de red a 1/s).
- Cómo: añadir `depende:` a cada fase en `contratos.yaml` y calcular el orden con `graphlib.TopologicalSorter` (biblioteca estándar, 0 dependencias). Ejecutar en paralelo solo las ramas sin dependencias entre sí y sin recurso compartido (no dos que escriban `data/`). Coste ≈ medio día; ejecución: ahorra ~1 h por carga como mucho (NO medido). Riesgo: dos fases escribiendo en `data/`/git a la vez → `git_guardar` ya reintenta pero hace falta serializarlo.
- Medida barata: leer `contratos.yaml` y comprobar con un test que el grafo calculado es acíclico y que el orden topológico respeta el orden actual de `FASES`.

### 2.6 Checkpoint/restart en CI y pruebas de corte — **ADOPTAR (P8)**
Ya diseñado en 06-infra §6. Aporto del estado del arte: la técnica es **inyección de fallos**: para cada fase y cada punto, matar con SIGKILL (no solo SIGTERM, porque `punto_control.py:84` usa `os._exit` y el kill duro no corre `finally`) y reanudar; criterio = hash final idéntico a una ejecución sin cortes + ninguna fase repetida. Recuerdo: Jepsen y los *chaos tests* de bases de datos usan este esquema (NO VERIFICADO URL). Coste 1 día; se ejecuta en `pruebas.yml` en <2 min.

### 2.7 Linters y seguridad de workflows
**actionlint** (rhysd, MIT; README leído, «v1.7.12» aparece como última versión en la página, sin fecha): comprueba sintaxis, tipos de expresiones `${{ }}`, `shellcheck` y `pyflakes` sobre los `run:`, cron, reusable workflows, riesgos de inyección. Cómo: paso en `pruebas.yml` job python, descargando el binario (hay script de descarga para CI) y `actionlint -color`. Sustituye gran parte de `test_workflow.py` (el test de texto de 23 reglas se mantiene solo para reglas propias, como `320 < 340-10`). Riesgo: avisos de shellcheck en nuestros `run:` largos (hay mucho shell en `semanal.yml`): habrá que arreglar o ignorar con `-ignore`.
**zizmor** (zizmorcore, MIT; auditorías leídas en docs.zizmor.sh/audits: `unpinned-uses`, `cache-poisoning`, `artipacked`, `excessive-permissions`, `template-injection`, `dangerous-triggers`, `secrets-outside-env`, `concurrency-limits`, `dangerous-checkout`…): análisis estático de seguridad. Útil aquí porque tenemos `workflow_run` (aviso.yml, publicar-rama.yml), `contents: write` con `github.token` y un paso que corre `claude-code-action`. Cómo: `zizmor .github/workflows` en pruebas. Riesgo: ruido inicial; empezar con `--min-severity medium` (NO VERIFICADO el nombre exacto del flag: comprobar con `--help`).
**Pin por SHA**: política de organización disponible desde 15-ago-2025 (verificado), pero no ayuda en un repo personal si no hay organización (inferencia: la política vive en ajustes de org/repo; no verificado que exista en repo personal). Alternativa: `pinact run` (MIT; leído: fija `@v3` → SHA y deja el comentario `# v3.5.1`; `pinact run --check` falla si algo queda sin fijar, útil en CI). Dependabot (ya en `.github/dependabot.yml`: pip y github-actions, mensual) **actualiza acciones**; la página de ayuda que leí **no dice si mantiene el comentario de versión en acciones fijadas por SHA** (NO VERIFICADO; en la práctica lo hace, de recuerdo). Orden: `pinact run` → `dependabot` sigue → `zizmor` comprueba `unpinned-uses`.

### 2.8 Reusable workflows (`workflow_call`) — **PROBAR**
Hoy `semanal.yml` (383 l.), `universo.yml`, `volcados.yml` y `vigilante.yml` repiten checkout de `datos`, restauración de caché y guardado. Un workflow reutilizable `restaurar-datos.yml` o una *composite action* local `.github/actions/datos/action.yml` reduciría la copia (NO VERIFICADO el ahorro en líneas). Riesgo: los permisos y los secretos hay que pasarlos explícitamente; una composite action es más sencilla que un workflow reutilizable para pasos, y con `uses: ./.github/actions/x` no necesita pin. Medida barata: pasar `universo.yml` (43 líneas) a la composite y comprobar con actionlint.

### 2.9 Observabilidad por fase — **ADOPTAR**
Hoy `registrar_metricas` (`pipeline.py:304-321`) solo se ejecuta al terminar (l.519-522); una carga que no termina deja el histórico viejo (06-infra §2.8). Mejora: (a) escribir en `$GITHUB_STEP_SUMMARY` una tabla por fase (segundos, llamadas red/caché, cache_nuevos) **en cada punto de control** (cada 30 min, `SubidaPeriodica` l.226-248) y en `_cerrar_parcial`; (b) alarma `llamadas_cache/llamadas_red` < umbral (ya hay R53 en `validar`: 4,1 % frente a mínimo 50 %). Coste: ~1 h, 0 ejecución. Es la única forma de ver en 10 s si la caché se restauró (H6).

## 3. Las 5 decisiones de mayor impacto (orden recomendado) y su prueba barata

1. **Reparar la persistencia antes que nada** (H1 `sincronizar` borra candidatos; H4 cachés de artistas fuera del punto de control; H5 caducidad). Es la causa de «tarda 2 días y se repite». *Prueba (≤2 min, sin red):* test que carga `data/config.yaml` + `contratos.yaml` y exige que cada fichero escrito por una fase esté en `punto_control.caches` o `git_rutas`; y otro que llama a `ramas.sincronizar` sobre un repo temporal con un `data/candidatos/x.jsonl.gz` y comprueba que sigue ahí.
2. **Test de corte P8 con SIGKILL** contra un remoto git bare. Es la puerta de todo lo demás. *Prueba:* 14 fases falsas × 3 puntos × 2 señales < 90 s; criterio: hash final idéntico y ninguna fase `hecha` repetida.
3. **Volcado de MusicBrainz para artistas** (informe 04, opción D) y **no** shards paralelos contra la API. *Prueba (10 min):* con el `artist.tar.xz` de juguete de 5 artistas, `artistas` hace 0 GET a `musicbrainz.org` y el `origen()` coincide con el de la API en 300 artistas (≥99 %).
4. **Contrato de fases con `depende:` + `graphlib`** y estado por subpaso con huella; probar `doit` solo si hace falta paralelizar. *Prueba (5 min):* test de orden topológico y de «mismo hash de entradas ⇒ la fase se salta y no hace peticiones» con la fase falsa.
5. **CI barata de calidad:** `actionlint` + `zizmor` + `pinact --check` + `queue: max` + `GITHUB_STEP_SUMMARY`. *Prueba (3 min):* ejecutar `actionlint` y `zizmor` sobre `.github/workflows` en local; el resultado se guarda como línea base y un test falla si empeora.

(Después, no antes: Release «almacén» como respaldo — opción B de 06-infra — con la prueba de corte como puerta.)

## 4. Errores que sería caro adoptar aunque estén de moda
- **Shards de MusicBrainz en varios runners**: viola el espíritu de la regla, riesgo de bloqueo del User-Agent de todo el proyecto y no resuelve la raíz (el volcado sí).
- **Dagster/Prefect/Airflow/Kestra**: servidor o estado propio, dependencias pesadas, cero ganancia en un problema limitado por el reloj de las fuentes.
- **dlt/DVC como «almacén»**: duplican `almacen.py` (ya hecho en SQLite) y exigen un destino externo.
- **Matriz de 256 jobs «porque se puede»**: el plan gratuito da 20 concurrentes y cada job vuelve a hacer checkout+pip+caché; añade carreras de push a `datos`.
- **`cancel-in-progress: true`** en el grupo `datos`: mataría una carga larga con la siguiente; mantener `false`.
- **Subir más cachés por run** a `actions/cache`: 200 subidas/min no es el límite, pero 10 GB LRU y 7 días sí; y no cruza ramas.
- **Fijar por SHA y no actualizar**: sin dependabot/pinact se queda con versiones viejas; mantener ambos.

## 5. Tareas nuevas propuestas para `data/tareas.yaml`
(Formato: id · que · valida · cambios · prioridad. Las de persistencia ya están en 06-infra; aquí solo lo nuevo de este estudio.)

- **N9.201** · `que`: `queue: max` en el grupo `datos` de `semanal.yml` para que un cron no sustituya al relanzado pendiente. · `valida`: `test_workflow.py` comprueba la clave y `actionlint` pasa. · `cambios`: `.github/workflows/semanal.yml:42-44`, `tests/test_workflow.py`. · prioridad: media.
- **N9.202** · `que`: `actionlint` y `zizmor` en `pruebas.yml` con línea base; arreglar o ignorar de forma justificada. · `valida`: paso verde en Pruebas; test que falla si aparecen avisos nuevos. · `cambios`: `pruebas.yml`, `data/lint_workflows_base.txt` (nuevo). · prioridad: alta (barata).
- **N9.203** · `que`: fijar acciones por SHA con `pinact run` y comprobar con `pinact run --check`; dependabot mantiene. · `valida`: `--check` sin avisos y zizmor `unpinned-uses` limpio (cierra A14). · `cambios`: `.github/workflows/*.yml`. · prioridad: media.
- **N9.204** · `que`: relanzado de `semanal.yml` conserva `fases/solo/fechas` y renueva `inicio`/`ultima_actividad` en cada reanudación (caducidad de 3 días). · `valida`: prueba P8 con reanudación a >3 días de `inicio` simulado. · `cambios`: `semanal.yml:250-264`, `pipeline.py:153-161,381-394`. · prioridad: alta.
- **N9.205** · `que`: métricas por fase en `GITHUB_STEP_SUMMARY` y en cada punto de control (no solo al terminar), con alarma si caché < 50 %. · `valida`: test de `registrar_metricas_parcial` + R53 en `validar`. · `cambios`: `pipeline.py:226-248,304-321,519-522`, `semanal.yml`. · prioridad: alta.
- **N9.206** · `que`: DAG de fases: campo `depende` en `data/contratos.yaml`, orden con `graphlib`, test de acíclico y de coherencia con `FASES`; paralelo solo de `informe‖portadas‖referencias` si el test de contratos lo permite. · `valida`: test + medida de tiempo con `--humo`. · `cambios`: `data/contratos.yaml`, `pipeline.py:34-49,444-512`, `tests/test_pipeline_dag.py`. · prioridad: baja (después de P8).
- **N9.207** · `que`: P8 con SIGKILL (no solo TERM) y comprobar que `punto_control.py:84` (`os._exit`) no pierde lo registrado. · `valida`: test de corte duro con remoto bare, hash idéntico. · `cambios`: `tests/test_corte.py` (nuevo), `punto_control.py`. · prioridad: alta (fusiona N9.81-E11 = N9.102-P8 = N9.103-7.12).
- **N9.208** · `que`: documentar la decisión «no se reparte MusicBrainz en varios runners» (regla del usuario ≤1/s por proyecto, no por IP) y proponer en su lugar el volcado. · `valida`: test de docs (una sección de `arquitectura.md`, no fichero nuevo) y comprobación de que `semanal.yml` no tiene `strategy.matrix` sobre fases de MB. · `cambios`: `docs/arquitectura.md`, `tests/test_workflow.py`. · prioridad: media.
- **N9.209** · `que`: composite action local `.github/actions/datos` (checkout de `datos`, sincronizar, restaurar caché, guardar) usada por `semanal/universo/volcados`. · `valida`: actionlint + `universo.yml` verde en humo. · `cambios`: `.github/actions/datos/action.yml`, tres workflows. · prioridad: baja.

## 6. Lo no verificado (resumen honesto)
- No leí versiones de actionlint (solo «v1.7.12» en el README), zizmor, pinact, ni de las acciones oficiales; no pude consultar la API de GitHub de otros repos.
- No verifiqué si dlt/Dagster/Prefect corren sin servidor ni sus límites (descartados por criterio de dependencias, no por medida).
- No verifiqué que las IPs de runners difieran ni cómo reaccionaría MB ante varias IPs con el mismo User-Agent; la conclusión sobre shards se basa en la regla del usuario y en el propósito de la política de MB, no en una prueba.
- La política «exigir SHA» está verificada solo como característica de organización; no sé si aplica a un repo personal.
- No medí tiempos de las propuestas; las cifras de ahorro son «no medido».

## 7. Escala y extensión (requisito nuevo: más años, más funciones, configurable)
Punto de partida verificado en el repo: la ventana ya es configurable (`data/config.yaml:5-8`, `anios_completos: [2025, 2026]`) y hay un mínimo por mes de años completos (`config.yaml:461`). Pero las fases están **escritas en código** (`pipeline.py:40-55`, lista `FASES`) y los contratos solo cubren 5 fases.

**Cómo se comporta cada alternativa con 5-10 años de discos** (estimación mía, NO medida): hoy 2 años ≈ 13.000 discos, `discos.json` 41-71 MB, 61.000 consultas MB y 2 días. Escala casi lineal ⇒ 5 años ≈ 2,5× y 10 años ≈ 5×: `discos.json` pasaría de 100 MB (límite duro de git) y el almacén SQLite de ~300 MB; 150.000+ consultas a MB a 1/s = ~42 h solo de red.
- **git `datos` con JSON**: no escala (100 MB por fichero, clon con historial enorme). Hay que sacar `discos.json`/`novedades.db` de git (Release < 2 GiB por asset, verificado; o particionar por año: un fichero por año).
- **Actions + caché**: la caché (10 GB, 7 días) aguanta HTTP, no 10 años de lecturas; el estado debe ir en Release.
- **Shards paralelos contra MB**: tampoco escalan legítimamente (ver 2.3). Con 10 años **el volcado de MB es obligatorio**, no opcional.
- **Orquestadores externos**: no cambian la escala; el coste lo marca la red.
- **Clave de diseño: particionar por año/mes.** Una fase procesa «particiones» (`2024`, `2025-03`…) con estado y huella por partición: añadir años = añadir particiones nuevas; el histórico ya hecho no se recalcula (idempotente). Es el patrón de *partitions* de Dagster/dlt sin adoptar el framework.
- **Carga por tandas**: añadir un año entero = lanzar solo esa partición (`fechas`/`anios_completos` ya existen) y tener un tope por ejecución para no volver al «2 días». Con el volcado, los años antiguos cuestan minutos.

**Cómo añadir cosas sin tocar el núcleo** (recomendaciones):
1. **Registro de fases en YAML**: mover `FASES` a `data/fases.yaml` (`nombre, modulo, args, depende, lee, escribe, critica: si/no, particiones`) y que `pipeline.py` lo lea; los contratos (`data/contratos.yaml`) pasan a ser la misma fuente. Una fase nueva = un módulo con `main()` + una entrada YAML. Prueba: test que exige que cada módulo de `scraper/` listado exista y que `FASES` cargado de YAML == el actual (idéntico antes de cambiar nada).
2. **Entidades nuevas (p. ej. sellos/label companies)**: tratarlas como una *entidad* con su propia fase, su tabla en `almacen` y su contrato (`lee: disco`, `escribe: sello`), con sus fuentes en `data/fuentes.yaml` y su lista en `data/sellos.yaml`. No se toca `recoger`/`web`: la web las lee del almacén por el contrato. Hace falta la migración numerada de `almacen.py` (ya existe el mecanismo, `_m1…_m4`).
3. **Fuentes nuevas**: ya van en `data/fuentes.yaml`; asegurar con un test que añadir una fuente de tipo existente no requiere código (lector genérico por tipo) y que cada fuente declara su límite de cortesía (`ritmo_seg`) y host, de modo que el limitador por host sea configuración y no código.
4. **Plugins**: no hace falta `entry_points`/framework; basta importar por nombre de módulo desde YAML (`importlib`). Más complejidad es un error.
5. **Todo parametrizado**: límites de tiempo (`timeout 320m` en `semanal.yml:115`, hoy fijo en shell) leídos de `config.yaml`; tamaños de aviso por fichero; particiones activas por año.
6. **Escalar CI**: un workflow reutilizable/composite (2.8) con entradas `fases` y `particion` para lanzar «solo sellos 2023» sin copiar YAML.

**Tareas nuevas de esta sección**
- **N9.210** · `que`: mover `FASES` a `data/fases.yaml` con `depende/lee/escribe/critica/particiones`. · `valida`: test de equivalencia con la lista actual y de módulos existentes. · `cambios`: `pipeline.py:40-55`, `data/fases.yaml`, `data/contratos.yaml`. · prioridad: media.
- **N9.211** · `que`: estado y huella por partición (año/mes) en las fases pesadas; lanzar un año nuevo sin tocar los hechos. · `valida`: prueba con fases falsas: añadir `2024` ejecuta solo `2024` y deja idénticas las demás. · `cambios`: `pipeline.py`, `almacen.py` (tabla de estado), `config.yaml:5-8`. · prioridad: alta si se quiere ampliar años.
- **N9.212** · `que`: informe de escala: proyectar tamaño (`discos.json`, `novedades.db`) y consultas a MB con 5 y 10 años y fallar el aviso al 85 % de 100 MB; trocear por año. · `valida`: `validar` con la proyección. · `cambios`: `scraper/validar.py`, `config.yaml`. · prioridad: media.
- **N9.213** · `que`: plantilla documentada y probada «añadir una entidad» (sellos como ejemplo): fuente + fase + contrato + migración sin tocar `pipeline.py` ni `web.py` núcleo. · `valida`: test que añade una entidad de juguete solo con YAML y módulo. · `cambios`: `docs/arquitectura.md` (sección), `tests/`. · prioridad: media.
- **N9.214** · `que`: sacar el `timeout` y los umbrales de `semanal.yml` a `config.yaml` (leídos por un paso Python). · `valida`: `test_workflow.py`. · prioridad: baja.
