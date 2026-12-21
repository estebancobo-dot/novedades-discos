# ea-07 · Estado del arte: calidad, validación y observabilidad de datos (21-dic-2026)

Solo lectura del repo + consulta de PyPI (JSON oficial, 21-dic-2026) y GitHub (README/releases). **VERIFICADO** = leído en la fuente citada; **NO VERIFICADO** = recuerdo o inferencia.
No he ejecutado nada que escriba. No he tocado robots/captchas (solo pypi.org y github.com, 1–2 peticiones por sitio).

## 0. Lo que ya hay (VERIFICADO en el repo)

- `scraper/validar.py` (2.483 líneas, ~143 funciones; registro `COMPROBACIONES` en :36, decorador `comprobacion` en :39), con severidad `bloquea/vigila/info` y puerta `--puerta`. Requisitos en `data/requisitos.yaml` (2.065 líneas). Es ya un sistema propio tipo Great Expectations/Soda, y bueno.
- 124 ficheros de test (`tests/`), ~1.046 usos de `tmp_path/monkeypatch`; cobertura mínima 70 % (`.github/workflows/pruebas.yml:49`, `--cov-fail-under=70`), `pytest-xdist`, `pytest-cov`. Sin Hypothesis, syrupy, VCR, responses, pytest-socket, mutmut (grep en requirements*.txt, scraper/, tests/: 0 aciertos).
- Contratos: `data/contratos.yaml` (fases lee/escribe, claves de Item/candidato con huella versionada, bloque `odcs` apiVersion v3.0.0 :34 aprox.) comprobado con código propio en `almacen.validar_contrato_odcs()`.
- Observabilidad: `scraper/vigilante.py` (cron 07:23, `vigilante.yml`), `metricas_carga.json` (segundos y llamadas por fase, `pipeline.py:305-312`), `estado_pipeline.json`, `humo.py` (prueba de humo de 14 fases <25 min, rama `datos-humo`), `estado.py`, `auditoria.py`.
- Backlog: `scraper/tareas.py:15-37 problemas()` solo comprueba FORMA (id repetida, `valida` no vacío, órdenes 1..n, dependencias). `valida` es TEXTO LIBRE: nada lo ejecuta. Hechos: 683 tareas = 396 pendientes, 148 en curso, 139 hechas; 102 hechas sin `cierre_nota`.
- Ya hay `scraper/verificacion.py` (¿está en la web publicada lo que digo hecho? con `data/verificacion.yaml`): es la semilla correcta de «hecho es verdad», pero solo cubre web.

## 1. Diagnóstico de los 4 fallos que citas (causa → hueco)

| Fallo | Causa real | Hueco |
|---|---|---|
| Tareas «hecha en código» que no lo estaban (A3/B-E5 en `enriquecer`, A8, A17…; N9.129) | `valida` es texto; `estado` se cambia a mano; nada enlaza la tarea con una prueba que falle si no existe | Falta **valida ejecutable** (comando o nodeid de pytest) y una regla «hecha ⇒ su prueba pasa» |
| Un test escribió en `data/` real (el commit `69d624d26` «las pruebas ya no pisan la config real en paralelo» lo confirma) | `RAIZ` sale de `NOVEDADES_RAIZ` o de la ruta del repo (`scraper/config.py:10`); un test que olvida `tmp_path` escribe en el repo; `tests/test_extremo_a_extremo.py:16` lee `RAIZ` real | Falta **guardia global**: ningún test puede cambiar `data/`, `site/`, `docs/` |
| Estimaciones de tiempo no medidas (N9.128-M «falta 1 ejecución», real: 320 min solo en artistas) | `metricas_carga.json` guarda segundos por fase, pero no unidades hechas/totales por paso interno ni se compara estimación vs real | Falta **estimador medido** y el desvío estimado/real en `estado.md` |
| Fases sin prueba de corte y reanudación | `punto_control.registrar` solo lo usa `recoger`; la prueba de recorrido (`test_pipeline_recorrido.py`, rama a82) no está unida; `ejecutar_fase` no existe | Falta **prueba de corte genérica** por fase (parametrizada sobre las 14 fases con datos mini) |

## 2. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Mejora esperada |
|---|---|---|---|---|
| `validar.py` (reglas de calidad de datos) | funciones propias + yaml | Great Expectations 1.25.0 / Soda Core 4.35.0 / Pandera 0.37.1 / Pydantic 2.14.x | **DESCARTAR** GX y Soda; **PROBAR** Pandera/Pydantic solo para esquema de filas | no medida |
| `contratos.yaml` ODCS | ODCS v3.0.0 + validador propio | ODCS v3.2.0 + `datacontract-cli` 1.3.0 | **PROBAR** (solo `lint`, local, sin tocar flujo) | no medida |
| Test de bordes/formatos | ejemplos fijos | Hypothesis 6.177.1 | **ADOPTAR** en 3–4 funciones puras | detecta casos que ejemplos no ven; no medida |
| Fixtures HTML de fuentes | `tests/fixtures`, `NavegadorFalso` (`conftest.py:19`) | pytest-recording 0.15.0 (VCR) / responses 0.26.3 | **DESCARTAR** como sustituto; **PROBAR** `responses` no; mantener NavegadorFalso | — |
| Detección de cambio en HTML de fuente | `frescura_fuente`, `robots_por_fuente`, estado de fuentes | contrato de lector (golden + huella de estructura) con syrupy 7.0.4 | **PROBAR** | falla en segundos al cambiar una fuente |
| Aislar red/disco en tests | convención `tmp_path` | pytest-socket 0.8.1 + guardia de hashes propia | **ADOPTAR** ambas | evita escritura en `data/` y red real |
| Orden aleatorio | pytest-xdist | pytest-randomly 5.1.0 | **PROBAR** (una ejecución) | descubre acoplamientos entre tests |
| Pruebas de mutación | ninguna | mutmut 3.10.0 / cosmic-ray 8.9.0 | **PROBAR** mutmut en 3 módulos, **no** en CI de cada push | mide si los tests vigilan de verdad |
| Selección de tests | `-n auto` completo | pytest-testmon 2.4.2 | **DESCARTAR** (CI ya 2 min; el coste/riesgo no compensa) | — |
| Tiempo de carga | `metricas_carga.json` | estimador propio + OpenTelemetry | **ADOPTAR** el propio; **DESCARTAR** OTel | estimación medida |
| Logs/alertas | `vigilante.py`, `aviso.yml` | Issues de GitHub vía `gh` desde `vigilante.yml` | **ADOPTAR** (un Issue con etiqueta por alarma) | — |
| Perfilado de datos | métricas en validar | whylogs 1.6.4 / Evidently 0.7.23 | **DESCARTAR** (dependencias pesadas) ; usar el JSON de métricas propio | — |
| Esquema tabular de CSV/JSON | jsonschema 4.26.0 ya usado | Frictionless 5.21.0 | **DESCARTAR** | — |
| Lint de workflows | ninguno (A17 «NO») | actionlint (README cita v1.7.12) | **ADOPTAR** | evita fallos de YAML en carga de horas |
| Backlog 683 tareas | yaml + `tareas.py` | `valida_cmd` ejecutable + `--auditar` | **ADOPTAR** (propio, mínimo) | cierra el hueco principal |

## 3. Detalle por alternativa

**Great Expectations (GX Core 1.25.0, Apache-2.0, Python ≥3.10, PyPI 21-dic-2026, VERIFICADO).** Resuelve suites de expectativas y «data docs». Integración: `validar.py` ya hace lo mismo con 143 comprobaciones, severidades y puerta; migrar costaría reescribirlas y añadiría una dependencia grande. Coste 0 € / semanas de trabajo / minutos extra de instalación en Action. Riesgo: duplicar el sistema de requisitos (`requisitos.yaml`, P9). **DESCARTAR.**

**Soda Core 4.35.0 (PyPI: licencia «Proprietary», VERIFICADO).** La licencia declarada es propietaria → incompatible con «gratis y sin sorpresas». **DESCARTAR** (no he verificado condiciones de uso; basta la licencia declarada).

**Pandera 0.37.1 (MIT) / Pydantic 2.14.x (changelog 19-nov-2026; licencia/Python NO VERIFICADOS en la página; el README dice Python 3.10+).** Resuelven validar filas con tipos. Hoy el esquema de `discos.json` se valida con `jsonschema` (`tests/` esquema) y `almacen.verificar_esquema()`. Pasar a Pydantic daría mensajes de error mejores y modelos usables en `recoger._disco` y `Item` (`lectores.py`), sustituyendo las listas de claves de `contratos.yaml:claves`. Coste: medio (tocar lectores), ejecución: pydantic-core es rápido. Riesgo: cambia el contrato `claves` y su huella. **PROBAR**: un modelo Pydantic solo para `candidato` en una prueba (no en producción) y comprobar que valida los 17.000 registros reales en <10 s.

**ODCS v3.2.0 + datacontract-cli 1.3.0 (MIT, Python <3.15,>=3.10; ODCS: releases de bitol-io, v3.2.0 «Latest» 08 sep, año no visible; v3.1.0 hizo `team` objeto y validación más estricta, VERIFICADO).** Hoy `contratos.yaml` declara `apiVersion: v3.0.0`. `datacontract lint` comprobaría que el yaml es ODCS válido sin hacerlo a mano. Integración: un paso en `pruebas.yml` o una prueba que lo invoque. Riesgo: 3.1 es rompedor (stricter) → al subir a 3.2 habrá que ajustar `team`/propiedades; datacontract-cli arrastra muchas dependencias (NO VERIFICADO el tamaño). **PROBAR**: `pip install datacontract-cli` en un directorio temporal y `datacontract lint` sobre el bloque `odcs`; si pasa, solo anotar versión; no cambiar el flujo.

**Hypothesis 6.177.1 (MPL-2.0, Python ≥3.11, VERIFICADO).** Encuentra casos límite generando entradas. Candidatos en nuestro código (NO VERIFICADO el nombre exacto de cada función): normalización de artista/título y dedupe (`recoger`, `consolidar`), `almacen.mes_de`, parseo de fechas (`util`), `html_texto`, alfabeto no latino. Propiedades: idempotencia (`f(f(x))==f(x)`), «`recoger` no pierde ni inventa discos», «todo item válido produce clave estable». Coste: 1 día; ejecución: segundos con `max_examples=100`; usar `derandomize`/perfil CI para no hacer flaky. Python 3.12 de la Action es compatible. **ADOPTAR.** Añadir solo a `requirements-dev.txt`.

**pytest-recording 0.15.0 (MIT, subida 15-nov-2026, VERIFICADO) / responses 0.26.3 (Apache-2.0) / respx.** Graban peticiones reales y las reproducen. Nuestros lectores usan `Navegador` propio (capa `http.py`), no `requests` directo, así que VCR no se engancha por defecto; ya existe `NavegadorFalso` + fixtures. Grabar implicaría peticiones reales a fuentes (reglas: robots/captcha). **DESCARTAR** como sustituto. Lo que sí falta es lo de abajo (golden).

**syrupy 7.0.4 (MIT, Python ≥3.11, VERIFICADO) — golden files.** Un snapshot por lector con una página guardada: `lectores.leer(fixture) == snapshot`. Cuando una fuente cambia de HTML, hay dos señales: (a) la fixture vieja sigue pasando (el código no ha cambiado) y (b) la real da 0 items → ya lo detecta `frescura_fuente`. El hueco: **contrato de estructura** por fuente: guardar en `data/fuentes_huella.json` el nº de items y huella de selectores de la última lectura real; `validar` avisa si cae >50 % sin que el código haya cambiado. Alternativa sin dependencia: JSON propio y `assert ==`. **PROBAR** syrupy solo en `test_lectores.py`/`test_medios_lectores.py` (convertir 5 asserts a snapshots). Riesgo: snapshots a actualizar sin pensar (`--snapshot-update`); mitigar exigiendo revisión.

**pytest-socket 0.8.1 (MIT, subida 19-ago-2026, VERIFICADO).** `--disable-socket` hace fallar cualquier test que abra red. Hoy la red se evita por convención (`NavegadorFalso`). Integración: `addopts = --disable-socket --allow-unix-socket` en un `pytest.ini`/`conftest` (el que hay lo desconozco: no he mirado si existe `pytest.ini`). Riesgo: tests e2e que lanzan procesos y Playwright usan localhost: usar `--allow-hosts=127.0.0.1`. **ADOPTAR.**

**Guardia de escritura en `data/` (propia, mínima).** `tests/conftest.py`: fixture `autouse, scope=session` que calcula `sha1` de `git ls-files data docs site` (o mtime+tamaño, más barato) antes y después de la sesión y falla si cambia; con xdist, hacerlo en `pytest_sessionstart/finish` del proceso principal. Para evitar el fallo de raíz: `os.environ["NOVEDADES_RAIZ"]=tmp` por defecto en conftest, con una marca `@pytest.mark.datos_reales` para los pocos tests que leen el repo. Coste: medio día. **ADOPTAR (prioridad 1).**

**pytest-randomly 5.1.0 (MIT, Python ≥3.11, VERIFICADO).** Orden aleatorio y semilla fija. Con 124 ficheros y estado global (`_nav` en `verificacion.py:12`) revelará acoplamientos. **PROBAR** una ejecución (`-p randomly`) fuera del CI; si hay >5 fallos, no activar.

**mutmut 3.10.0 (BSD-3, 2-dic-2026) / cosmic-ray 8.9.0 (MIT).** mutmut 3: usa `fork` en POSIX (OK en ubuntu), selecciona tests por línea en Python ≥3.12, reanudable, `mutate_only_covered_lines`; limitación: no cubre código a nivel de módulo (README). Integración: `[tool.mutmut]` con `only_mutate` en `scraper/clasificar.py`, `scraper/consolidar.py`, `scraper/tareas.py`; workflow manual `workflow_dispatch` con tope de tiempo, no en cada push. Coste: horas la primera vez (NO MEDIDO). **PROBAR** en `tareas.py` (módulo pequeño, ~60 líneas): ¿cuántos mutantes sobreviven? Si sobreviven muchos, el test de validación de tareas no vigila nada. cosmic-ray: más lento y config pesada → **DESCARTAR** frente a mutmut.

**pytest-testmon 2.4.2.** Solo ejecuta los tests afectados. CLAUDE.md regla 10 ya dice no repetir la prueba completa localmente, pero CI tarda ~2 min (medido en tarea N9.70). **DESCARTAR** (riesgo de falsos verdes > ahorro).

**whylogs 1.6.4 (Apache-2.0) / Evidently 0.7.23 (Apache-2.0).** Perfilado y detección de deriva. `metricas_acierto`, `calidad_artistas` ya dan lo útil; la deriva real que importa (cobertura, nº de discos por mes, % país) se vigila con `validar`. **DESCARTAR.**

**Frictionless 5.21.0 (MIT).** Validación de CSV con Table Schema: solo tenemos pocos CSV de revisión; jsonschema/pytest bastan. **DESCARTAR.**

**OpenTelemetry (NO VERIFICADO versión).** Trazas/metricas distribuidas: no hay backend gratuito dentro de la Action sin servicios externos. **DESCARTAR.** En su lugar: `metricas_carga.json` + `$GITHUB_STEP_SUMMARY` (ya usado en `pruebas.yml:49`) + registro `::group::` por fase.

**Alertas con Issues de GitHub (NO VERIFICADO el detalle de límites; `gh` está en el entorno).** `vigilante.py` ya genera alertas (`evaluar`, `texto_aviso`). Hoy, ¿dónde se muestran? (`vigilante.yml`; no he leído el workflow). Mejora: crear/actualizar un único Issue por alarma con etiqueta `vigilante` (idempotente por título) y cerrarlo cuando se resuelve. Coste 0, permisos `issues: write`. **ADOPTAR.**

**actionlint (MIT; README cita v1.7.12; fecha de release no vista).** Comprueba sintaxis de workflows, expresiones `${{ }}`, entradas/salidas, shellcheck de `run:`, inyección de scripts y cron. Lo que falta en A17 y justamente el tipo de error que cuesta una carga de 5 h. Integración: paso en `pruebas.yml` con descarga del binario (versión fija). **ADOPTAR.**

**Backlog de 683 tareas (CODEOWNERS, ADRs, Issues).** Pasar las tareas a Issues de GitHub: **DESCARTAR** (683 issues sin automatismo se desfasan igual; el yaml ya da orden/dependencias, y se valida). **CODEOWNERS**: un solo propietario, no aporta. **ADRs**: ya hay sección de decisiones en `arquitectura.md`; NO crear ficheros nuevos (regla 12). La solución es hacer que el yaml **se compruebe a sí mismo** (siguiente apartado).

## 4. «Hecho es verdad»: diseño mínimo (propio, 0 dependencias)

1. Campo nuevo en `data/tareas.yaml`: `prueba: "tests/test_x.py::test_y"` (una o varias; nodeids de pytest) y/o `comprobacion: "id_de_validar"`. `valida` sigue como texto humano.
2. `scraper/tareas.py` — nuevo `python -m scraper.tareas --auditar`: para cada tarea con `estado: hecha`, (a) exige `prueba` o `comprobacion` o `cierre_nota` con fecha; (b) comprueba que el nodeid existe (`pytest --collect-only -q`, segundos); (c) en CI ejecuta solo esos nodeids (pytest recibe lista). Falla si una `hecha` no tiene prueba que pase.
3. Para las 102 ya hechas sin `cierre_nota`: lista de «deuda de evidencia» en `docs/validacion.md`; **no** cambiar su estado de golpe. Regla nueva en `validar` (`tareas_hechas_con_evidencia`, severidad `vigila` primero, `bloquea` cuando la deuda sea 0).
4. Contador honesto en `estado.md`: «hechas con prueba verde» frente a «hechas sin prueba».

## 5. Cinco decisiones de mayor impacto, en orden, con prueba barata

1. **Guardia de escritura + `NOVEDADES_RAIZ` por defecto en conftest + pytest-socket.** Prueba: (min 5) añadir un test de broma que escribe `data/x.tmp` → debe fallar la sesión; borrar el test. Luego `pytest -q` normal debe seguir en verde y `git status` limpio.
2. **`prueba:` ejecutable por tarea + `tareas --auditar`.** Prueba (min 10): correrlo sobre las 139 hechas; debe listar las ~102 sin evidencia (número exacto, sin tocar estados) y marcar si algún nodeid no existe (p. ej. las de N9.129 en `enriquecer`).
3. **Prueba de corte y reanudación por fase con datos mini** (`tests/test_pipeline_recorrido.py` de la rama a82 como base, parametrizada sobre las 14 fases del contrato `contratos.yaml:fases`): ejecutar la fase, cortar con TERM/`punto_control` a la mitad (señal real, `punto_control.py:76-89`), volver a lanzar y comparar salida y nº de llamadas (≤ las pendientes). Prueba barata (min 15): empezar con `enriquecer` y `artistas`, que son las que fallaron.
4. **Estimador medido de tiempo.** Añadir a `metricas_carga.json` por fase: `unidades_hechas`, `unidades_total`, `segundos`; `estado.md` calcula `restante = (total−hecho) / ritmo_reciente` (ritmo de la última hora, no de la media) y guarda la estimación para compararla con la real al acabar (desvío %). Prueba (min 10): alimentar el estimador con los tiempos del bucle de fichas de artistas medidos hoy en `docs/…07-tareas-docs.md` §0 (0→1.000 en 59 min … 7.000→7.300 en 9 min) y comprobar que habría dado una estimación entre 1,5× y 3× del real en vez de «1 ejecución».
5. **actionlint + Hypothesis en 3 funciones + mutmut en `tareas.py`.** Prueba (min 20 total): actionlint sobre `.github/workflows/*.yml` (sin instalar nada en repo, binario en el scratchpad); Hypothesis: idempotencia de la normalización de artista; mutmut: `mutmut run` limitado a `scraper/tareas.py`.

## 6. Errores aunque estén de moda

- **Migrar `validar.py` a Great Expectations o Soda** (reescritura enorme, duplica `requisitos.yaml`; Soda Core 4.35.0 consta como «Proprietary» en PyPI).
- **OpenTelemetry/Prometheus/Grafana**: no hay dónde alojarlo gratis dentro de la Action y no resuelve «¿tardará 2 días?».
- **683 tareas como Issues de GitHub**: se pierde orden/dependencias y no se desfasa menos.
- **VCR grabando fuentes reales**: peticiones a terceros en CI, riesgo con robots/captcha, cassettes que caducan.
- **pytest-testmon / mutmut en cada push**: falsos verdes o minutos de CI sin ganancia (CI ya 2 min).
- **Subir la exigencia de cobertura (70 % → 90 %)** sin mutación: mide líneas ejecutadas, no que el test vigile; el agujero real no es cobertura.
- **whylogs/Evidently**: dependencias grandes para métricas que ya calculamos.

## 7. Tareas nuevas a apuntar (ids propuestos; todas con `valida`, `cambios`, prioridad)

| id | que | valida | cambios | prio |
|---|---|---|---|---|
| N9.201 | Guardia de escritura de las pruebas: `NOVEDADES_RAIZ` temporal por defecto + marca `datos_reales` + comprobación de hashes de `data/`, `site/`, `docs/` al acabar la sesión | prueba que deliberadamente escribe en `data/` falla; `git status` limpio tras `pytest -n auto` | `tests/conftest.py`, `tests/test_guardia_escritura.py` | P0 |
| N9.202 | `pytest-socket`: tests sin red salvo localhost | un test que abre `socket` a una IP externa falla | `requirements-dev.txt`, `tests/conftest.py` | P0 |
| N9.203 | `prueba:`/`comprobacion:` ejecutable por tarea y `python -m scraper.tareas --auditar` (hecha ⇒ prueba que pasa o `cierre_nota` fechada) | `tests/test_tareas.py`: tarea hecha sin evidencia falla; informe de deuda | `scraper/tareas.py`, `tests/test_tareas.py`, `data/tareas.yaml` | P0 |
| N9.204 | Regla de `validar` `tareas_hechas_con_evidencia` (vigila → bloquea al llegar a 0) | `python -m scraper.validar` la lista; cifra en `docs/validacion.md` | `scraper/validar.py`, `data/requisitos.yaml` | P1 |
| N9.205 | Prueba de corte y reanudación por fase (14 fases, datos mini, señal real): sin repetir llamadas | `tests/test_pipeline_corte.py` en verde; `enriquecer` y `artistas` incluidas | `tests/test_pipeline_corte.py`, `scraper/pipeline.py`, `scraper/punto_control.py` | P0 |
| N9.206 | Estimador de tiempo medido: unidades hechas/total por fase en `metricas_carga.json`, ritmo reciente en `estado.md` y desvío estimado/real | prueba con los ritmos reales de `artistas` (0→7.300) da estimación 1,5–3× | `scraper/pipeline.py:305`, `scraper/estado.py`, `tests/test_estimador.py` | P0 |
| N9.207 | `actionlint` en `pruebas.yml` (versión fija) | un workflow con error de expresión deliberado hace fallar el paso | `.github/workflows/pruebas.yml`, `tests/test_workflow.py` | P1 |
| N9.208 | Hypothesis en 3–4 funciones puras (normalización de artista/título, fechas, clave de disco, `mes_de`) con `max_examples` fijo y `derandomize` en CI | propiedades idempotencia/estabilidad pasan y duran <10 s | `requirements-dev.txt`, `tests/test_propiedades.py` | P1 |
| N9.209 | Golden por lector (syrupy o JSON propio) + huella de estructura por fuente en `data/` (rama datos) y regla de `validar` si items caen >50 % sin cambio de código | prueba convierte 5 lectores; regla en validar | `tests/test_lectores.py`, `scraper/validar.py` | P1 |
| N9.210 | Mutación manual con mutmut en `tareas.py`, `consolidar.py`, `clasificar.py` (workflow manual, nunca en push) y tabla de supervivientes | informe de supervivientes por módulo; ≥ 1 test nuevo por cada superviviente relevante | `pyproject.toml`/`setup.cfg` `[tool.mutmut]`, `.github/workflows/mutacion.yml` | P2 |
| N9.211 | `vigilante.yml` abre/actualiza un Issue por alarma (etiqueta `vigilante`, idempotente) y lo cierra al resolverse | alarma simulada crea Issue una vez y no duplica; se cierra | `scraper/vigilante.py`, `.github/workflows/vigilante.yml` | P2 |
| N9.212 | `datacontract lint` del bloque ODCS y decisión sobre subir a v3.2.0 | `lint` pasa en temporal; nota con las diferencias de 3.1 | `data/contratos.yaml`, `tests/test_contratos_odcs.py` | P2 |
| N9.213 | `pytest-randomly` en una ejecución de prueba; listar tests con orden dependiente | informe de fallos con semilla; arreglar o dejar fuera | `requirements-dev.txt` | P2 |

Notas de límite: no verifiqué versión ni fecha de actionlint (solo v1.7.12 citada en README), ni la versión exacta de Pydantic (cambios de 2.14.4 solo en changelog), ni cuánto tarda mutmut en nuestro repo, ni el contenido de `vigilante.yml` ni si existe `pytest.ini`.
