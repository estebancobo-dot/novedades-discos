# Parte f · CI, workflows e infraestructura

F = `/tmp/claude-0/s/053082893942/scratchpad/aud616/f`. Código revisado: `F/copia` (los workflows no han cambiado desde entonces en el proyecto; comprobado con `diff -rq` el 26-dic a las 09:50 UTC).
Los tiempos de GitHub salen de 55 ejecuciones de «Pruebas», 35 de «Publicar la web» y 12 de «Publicar la rama» (23 a 26-dic). «Reproducido» = lo he ejecutado; «solo leído» = lo deduzco del código.

## 0. Los fallos, por gravedad

| N.º | Dónde | Qué pasa | Entrada que lo provoca | Prueba |
|---|---|---|---|---|
| 1 | semanal.yml:189 y 200 (con 91-105) | **Se puede perder la caché de páginas (horas de descarga).** Si la copia se descomprime a medias, la carga se para, pero «Empaquetar» y «Guardar» llevan `always()` y guardan el trozo como copia más nueva, que es la que coge la siguiente carga. El protector del 80 % (`vigilante.py:139`) evita borrar las buenas la primera vez, pero tras la carga siguiente las borra | Copia cortada al 30 % | Reproducido en local con las mismas órdenes (con gzip, aquí no hay zstd): 2.000 páginas → 601 guardadas. `copias_sobrantes` real: 1.ª vez no borra nada; 2.ª vez borra las dos buenas. No visto en GitHub |
| 2 | publicar.yml:36-39 | **La descarga del código puede colgarse sin límite propio**: `fetch-depth: 0`, sin tope de paso ni corte por lentitud | 51897483201: 45 min en `git fetch`; la siguiente (51899367559) tardó 42,4 min por esperarla | Reproducido con el checkout real v4.4.0 contra un servidor que se calla (3.2) |
| 3 | aviso.yml:10 y 25 | **Nadie se entera si falla la publicación.** No escucha «Publicar la web», Vigilante, Portadas, Volcados, Universo ni Respaldo. Y solo avisa con `failure`: un trabajo cortado por tope acaba `cancelled` | 9 de 60 publicaciones en rojo y 2 cortadas, sin aviso | Visto en las ejecuciones reales |
| 4 | semanal.yml:213 y 247 | La validación lleva `continue-on-error`. El paso que debe ponerla en rojo solo mira `sin_subir`, que se escribe al final: si se corta a los 20 min o `scraper.validar` cae antes, la carga sale verde y publica | Corte en la línea 218-237 | Solo leído |
| 5 | scripts/lint_workflows.py:62, data/lint_workflows_base.txt | **La lista de avisos admitidos está caducada**: admite 85 y hoy hay 36, así que caben 50 nuevos sin que falle (49 de «acción sin fijar») | `actions/checkout@v4` sin fijar en publicar.yml | Reproducido: el script no lo señala. Lo tapa `test_cada_accion_va_fijada` (test_workflow.py:485) solo para `workflows/*.yml` |
| 6 | semanal.yml:43-44, 65 y 218 | Permiso de escritura para todo el workflow, clave guardada en `.git/config` y luego `npm install` sin versiones fijas de lo que arrastra: un paquete malicioso podría escribir en el repositorio | Un paquete npm comprometido | Solo leído (zizmor avisa de las dos primeras) |
| 7 | publicar-rama.yml:109-127 | Mira la punta de la rama y luego fusiona sin decir cuál. Un envío en esos segundos (hasta 64 s con reintentos) entra en `main` sin probar | Subir código durante la fusión | Solo leído. Arreglo: `-f sha=<comprobado>` en la línea 124 |
| 8 | volcados.yml:41 y 67; mutacion.yml:37 | `echo "nombre=$(python …)"` se traga el fallo: nombre vacío y clave de caché `volcado-mb-f2-` | El programa sale con error | Reproducido en bash. En mutacion.yml el fallo se ve después |
| 9 | tests/test_subir.py:9 | **No prueba lo que dice**: el guion falla antes, en `scraper.tareas`, que no existe en el repositorio de mentira | Quitar la línea de pytest de subir.sh | Reproducido: la prueba sigue pasando |
| 10 | pruebas.yml:136-137 | Si WebKit no se descarga, «iphone» sale verde sin probar nada y se publica (solo un aviso) | Dos descargas fallidas | Solo leído; es una decisión escrita en el código |
| 11 | pruebas.yml:157-163 | «Fluidez con WebKit» fallaba 30 de 30 veces («Mouse wheel is not supported in mobile WebKit»), tapado por `continue-on-error`, 52 s cada vez | Siempre | Visto en registros. Ya arreglado a las 07:35 (07a4cce5df) |
| 12 | vigilante.yml:97-110 | Guarda la pasada antes de avisar: si falla el aviso, ese rojo ya no es «nuevo» y no se repite | Fallo de `gh api` en la 109 | Solo leído |
| 13 | upload-pages-artifact v3.0.1 | Usa por dentro `actions/upload-artifact@v4` sin fijar (su action.yml:77): la regla de fijar acciones no se cumple y ninguna prueba lo ve | — | Leído en su código |
| 14 | dependabot.yml | 10 propuestas abiertas desde el 28-nov/1-dic sin unir; no cubre npm (`playwright@1.63.0` está escrito en 4 sitios); sin espera antes de aceptar versiones recién salidas | — | Visto en GitHub |
| 15 | subir.sh:11 | `git commit … \|\| true` tapa cualquier fallo al guardar y dice «Subido» | Un commit rechazado | Solo leído |
| 16 | universo.yml:36-37 | Baja toda la historia de `datos` sin necesidad y usa otro correo de autor | Cada mes | Solo leído |
| 17 | respaldo.yml:42 | Comprueba el nombre del fichero subido, no su tamaño ni huella | Subida incompleta | Solo leído; la ida y vuelta local (33-37) sí se compara |
| 18 | `main` | Sin protección de rama en GitHub | — | Visto en GitHub |

## 1. Línea a línea

### Workflows (11)
| Fichero | Tramos |
|---|---|
| aviso.yml (57) | 1-6 texto · 8-11 **fallo 3** · 13-16 permisos justos · 18-25 **fallo 3** (cortados por tope) · 26-41 correcto: datos del evento por `env`, sin clave guardada · 42-57 correcto; un `gh api` caído deja el detalle vacío, no el aviso |
| mutacion.yml (88) | 1-20 correcto · 22-37 **fallo 8**, visible después · 39-68 correcto, topes 130 min · 69-74 guarda siempre · 76-88 resumen con `always()`; si no hay ningún resultado, `gh run download` falla a la vista |
| portadas.yml (45) | 1-16 correcto, cola propia · 18-32 correcto · 33-45 correcto: `curl -f` y asignación simple sí cortan si fallan |
| pruebas.yml (174) | 1-22 correcto · 24-36 correcto · 37-46 correcto; descarga sin tope propio (7 min 46 s en 51877613979; normal 56 s con la web) · 47-49 correcto (cobertura mínima 70 %) · 51-76 **fallo 5**; el shellcheck es el de la máquina: con 0.12.0 sale un aviso nuevo falso (SC2337 en respaldo.yml) · 78-108 correcto, repetido 7 veces en máquinas distintas · 109-128 correcto · 132-138 **fallo 10** · 139-156 correcto · 157-163 **fallo 11** · 164-174 correcto |
| publicar-rama.yml (133) | 1-28 correcto; zizmor avisa del disparador, falsa alarma: «Pruebas» solo corre con envíos del propio repositorio · 29-45 correcto; aquí sí hace falta la historia · 46-62 correcto · 63-102 correcto; guarda el código de salida de la puerta · 72 sobra: segundo `pip install` igual que el de la 57 · 103-133 **fallo 7** |
| publicar.yml (131) | 1-26 correcto; la cola cubre también 10 min de comprobaciones · 28-34 correcto · 35-39 **fallo 2** y `fetch-depth: 0` sobra (nada usa la historia) · 40-47 correcto · 48-60 correcto; la descarga de `datos` tampoco tiene tope · 61-68 correcto · 69-95 correcto, con reintento · 96-113 correcto, después de desplegar · 114-124 correcto · 125-131 correcto |
| respaldo.yml (44) | 1-30 correcto; hace falta `contents: write` · 31-37 correcto, bien pensado · 38-44 **fallo 17** |
| semanal.yml (422) | 1-41 correcto · 42-45 **fallo 6** · 46-55 correcto (`queue: max` está en la documentación; actionlint aún no la conoce) · 56-74 checkout con historia: aquí hace falta para subir con rebase · 75-87 correcto · 88-105 origen del **fallo 1** · 106-126 correcto · 127-184 correcto: distingue terminado, parcial y fallo · 185-204 **fallo 1** · 205-244 **fallos 4 y 6** · 245-251 **fallo 4** · 252-284 correcto, con tope de 4 · 285-317 correcto · 319-327 correcto · 328-351 correcto · 353-390 correcto · 391-422 correcto; no guarda caché |
| universo.yml (43) | 1-31 correcto · 32-43 **fallo 16** |
| vigilante.yml (110) | 1-44 correcto · 45-66 correcto, informativo · 67-89 correcto; los `\|\| true` son a propósito · 90-96 correcto · 97-110 **fallo 12** |
| volcados.yml (136) | 1-38 correcto · 39-41 **fallo 8** · 42-62 correcto · 65-67 **fallo 8** · 68-98 correcto · 99-107 correcto · 108-136 correcto |

### Scripts, configuración y pruebas
| Fichero | Tramos |
|---|---|
| dependabot.yml (11) | 1-11 **fallo 14** |
| borrar_copias_viejas.sh (11) | 1-11 correcto por sí solo; ver fallo 1 |
| comprimir_codigo.sh (6) | 1-6 correcto; esbuild con versión escrita, sin huella |
| instalar_chromium.sh (14) | 1-14 correcto: tope, 3 intentos y arranque de prueba. Es el modelo que falta en las descargas de git. La 14 no tiene tope |
| lint_workflows.py (92) | 1-47 correcto · 50-65 **fallo 5** (solo mira lo que sobra, no lo que falta) · 68-92 correcto |
| subir.sh (15) | 1-10 correcto · 11 **fallo 15** · 12-15 correcto |
| mutacion.py (122) | 1-48 reparto, correcto · 49-91 medida, correcto · 92-122 tabla, correcto |
| muestras_lectores.py (149) | 1-60 correcto · 61-101 recorte, correcto · 102-149 correcto. Uso manual; no lo lanza ningún workflow |
| repositorio_portadas (README, config.json) | Correcto; se usa a mano |
| requirements.txt (15), requirements-dev.txt (5) | 19 librerías directas con versión exacta; las que arrastran, no (≈ 43 instaladas). Sin huellas |
| ruff.toml (5), pytest.ini (4), .coveragerc (11) | Correcto. Ruff solo mira la familia «F». No existe pyproject.toml |
| conftest.py (122) | 1-20 correcto · 23-38 correcto · 41-89 correcto · 91-110 guardia de ficheros, correcto · 113-122 correcto |
| test_workflow.py (568) | 49 pruebas. Casi todas buscan textos en el fichero. Las que ejecutan algo: 303, 348, 453-479 y 544-568 |
| test_tope_gasto.py (42) | 1-33 correcto · 34-37 solo exige «ubuntu-…»: `ubuntu-latest` cambia solo (hoy es 26.04) · 40-42 correcto |
| test_subir.py (18) | 9-18 **fallo 9** |
| test_portadas_diarias.py (55) | Correcto |
| playwright.config.cjs (23) | Correcto. 1 repetición en GitHub; contra la web publicada usa 1 solo proceso, por eso tarda 412 s |
| ramas.py (158), unir_main.py (66), presupuesto_rendimiento.yaml, vivo.mjs (44), web_paralelo.sh (17), lint_workflows_base.txt | Correctos salvo lo dicho en el fallo 5 |

**Lo que las pruebas de workflows NO comprueban:** avisos de publicaciones, resultado real de la validación, permisos por trabajo, clave guardada en disco, topes de los pasos de red, acciones dentro de otras acciones, npm sin fijar, sistema operativo fijado, que la caché guardada esté entera.

**No leídos enteros:** fluidez.cjs, huecos.cjs, pantallas.cjs, publicada.cjs, recarga.spec, pantallas/web.cjs, test_ramas.py, test_vigilante.py (títulos y lo citado), volcado_mb.py, validar/motor.py, vigilante.py y manifiesto.py (casi entero).

### Qué pasa si se corta cada workflow
| Workflow | Antes del paso que escribe | Durante | Después |
|---|---|---|---|
| Pruebas | Nada que perder; no se publica | — | — |
| publicar-rama | `main` igual | La fusión la hace GitHub entera o nada | Si cae entre 124 y 133: **fusionado y sin publicar** hasta el próximo envío o carga; no avisa si sale `cancelled` |
| publicar | Web de antes | Pages cambia de golpe; se queda la anterior | La nueva está puesta aunque fallen las comprobaciones; no hay vuelta atrás |
| semanal | Copia a medias: **fallo 1** | Fases: guarda por fase y se reanuda | Cortada en la validación: datos bien, **sale verde** (fallo 4) |
| volcados, universo | Se queda el índice anterior | Igual | Nada |
| respaldo | Copias anteriores intactas | Puede quedar una Release sin fichero; no borra las viejas | Nada |
| portadas, vigilante | Se repite al día siguiente | Igual | Ver fallo 12 |
| aviso | Se pierde ese aviso | — | — |
| mutacion | No cambia nada | — | — |

## 2. Alternativas

| Pieza | Opciones | Estado |
|---|---|---|
| Revisar workflows | [actionlint](https://github.com/rhysd/actionlint) 1.7.12 (MIT) y [zizmor](https://github.com/zizmorcore/zizmor) 1.33.1 (MIT), los de hoy; shellcheck 0.12.0 (GPL-3) | Probados |
| Ejecutar en local | [act](https://github.com/nektos/act) 0.2.99 (MIT) | Probado, sin Docker |
| Elegir pruebas | [pytest-testmon](https://pypi.org/project/pytest-testmon/) 2.2.0 (MIT) | Probado |
| Repartir pruebas | [pytest-xdist](https://pypi.org/project/pytest-xdist/) 3.8.0 (MIT), 6 repartos | Probado con pruebas de mentira |
| Instalar | pip y [uv](https://pypi.org/project/uv/) 0.11.32 (Apache-2.0/MIT) | Probados |
| Preparación común | [Acción compuesta](https://docs.github.com/en/actions/reference/workflows-and-actions/metadata-syntax) y [workflow reutilizable](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations) | Escritos; acción probada en parte |
| Acciones oficiales | Todas fijadas y correctas, pero viejas: checkout 4.4.0 (hay 7.0.1), setup-python 5.6.0 (7.1.0), setup-node 4.4.0 (7.2.0), upload-artifact 4.6.2 (7.0.2), cache 4.3.0 (6.1.0), configure-pages 5.0.0 (6.0.0), upload-pages-artifact 3.0.1 (5.0.1), deploy-pages 4.0.5 (5.0.1) | Solo miradas. Son de Node 20 y GitHub ya las fuerza a Node 24 |

Las versiones están comprobadas; no anoté la fecha de publicación de cada una, así que no la doy.

## 3. Pruebas reales

### 3.1 Avisos de actionlint y zizmor
actionlint da 11 y zizmor 25 (68 en modo pedante, 72 en modo auditor). **De verdad:** clave guardada en disco junto a npm sin fijar (semanal) y permisos demasiado amplios. **Falsas alarmas:** `queue` desconocida, los dos «disparador peligroso», las 6 de inyección (valores propios), SC2034, SC2086 y SC2337.

### 3.2 Descarga colgada (`cuelga/prueba.sh`, checkout real v4.4.0, servidor local)
| | Sin cuelgue | 1 cuelgue | 2 cuelgues |
|---|---|---|---|
| Hoy | 2 s | colgado (lo corté a los 45 s) | colgado |
| Con `GIT_HTTP_LOW_SPEED_LIMIT=1000` y `GIT_HTTP_LOW_SPEED_TIME=5` | 2 s | 23 s, termina bien | 43 s, termina bien |

Son dos variables en el paso; el checkout ya reintenta solo. Propongo 60 s en lugar de 5. No cubre un goteo de más de 1.000 bytes/s: por eso además `timeout-minutes: 5` en el paso. No demuestra que el cuelgue de GitHub fuera de este tipo.

### 3.3 Preparación común (`propuesta/`)
- Hoy: 105 líneas en 12 trabajos. La acción ocupa 41. Se puede usar en 8 trabajos (78 líneas), que quedarían en unas 62 (41 + unas 21 de llamadas, estimado): **ahorra unas 16 líneas, no 60**. La ventaja es arreglar las descargas en un solo sitio.
- **No sirve** en semanal ni humo: descargan la rama `datos`, cuya carpeta `.github` es una copia vieja (11 ficheros distintos, faltan workflows), y GitHub leería la acción de ahí. Tampoco compensa en «workflows» (sin librerías) ni en publicar-rama (pasos condicionados).
- Diferencias: la descarga del código queda fuera; dentro no hay `timeout-minutes` (se usa `timeout`); `shell: bash` activa `pipefail`, que hoy no está.
- `act`: el paso de datos (fetch con tope, exclusiones) y el de pip funcionan en un repositorio de mentira, con `ramas.py` simulado. Python, Node y navegador no se han probado: `act` no pudo bajar esas acciones y aquí no hay Docker. **Sin probar en GitHub.**
- Quien la adopte debe ampliar `test_workflow.py:485`, el lint (hoy zizmor recibe solo `.github/workflows` y no ve la acción: comprobado) y dependabot.

### 3.4 pytest, testmon, xdist, uv
**testmon** con los 8 fallos reales de Python en GitHub (`testmon_replay.sh`): habría elegido las pruebas que fallaron en **4 de 8** (una de ellas de casualidad). Se escapan cambios en YAML, guiones, datos y procesos aparte. En una muestra de 360 pruebas (`testmon_tiempo.sh`, máquina libre, 4 procesos): 10,7 s sin testmon, 16,1 s la primera vez con él, 2,9 s sin cambios. Con un cambio de 2 ficheros de `scraper/` elige 94-95 de 360 (solo 2 cambios medidos; los otros 4 no valen porque el cambio de versión falló).

**xdist**, 1.360 pruebas de mentira con las duraciones reales, repetido con la máquina libre (2 veces, escala 0,15):
| Reparto | Segundos |
|---|---|
| `load` (hoy) | 41,9 y 41,7 |
| `load --maxschedchunk=4` | 44,3 y 41,5 |
| `worksteal` | 49,3 y 48,6 |
| `loadfile` | 53,8 y 60,2 |

Con la máquina cargada, `maxschedchunk=4` parecía mejor (75 frente a 80 s, escala 0,25); con ella libre no se confirma. No mide pruebas reales. 8 pruebas largas suman la mitad del trabajo: repartir en dos máquinas bajaría de unos 290 a unos 119 s (calculado, **sin probar**).

**pip y uv**: pip 8,9 s en frío y 5,3 s con caché; uv 1,95 y 0,2-0,3 s; mismas versiones (medido con algo de carga). En GitHub pip tarda 5-8 s: uv ahorraría eso por trabajo, sobre un camino de 7-8 min.

### 3.5 Fallos de fluidez (41 registros; 9 ejecuciones rojas de 55, 10 pasos)
| Causa | Pasos |
|---|---|
| Lentitud real (fotos de medio mega, 46 fotos a la vez, «familia» y «mes» por encima del tope) | 8 (en 7 ejecuciones: 5 de «mes» o «familia» y 2 de fotos y bajada) |
| Fallo de función (la tabla no aparece) | 1 |
| Defecto de la prueba (51869420809, ya arreglado) | 1 |
| **Ruido puro de la máquina** | **0** |

El ruido va al revés: **tapa fallos**. La foto pesada se vio en 7 de 18 ejecuciones y solo 3 salieron rojas; 51641644191 (roja) y 51641645647 (verde) son el mismo código. Los topes están entre 1,2 y 13 veces la mediana: un empeoramiento del 30 % casi nunca se ve. Medir mejor, sin tocar topes: guardar la mediana de las 10 últimas (los ficheros «fluidez» ya existen) y avisar si sube más de un 30 %; en los datos de hoy avisaría en 8 de 31, así que solo como aviso. Dividir por la velocidad de la máquina no ayuda (la variación de la portada pasa de 4,6 a 8,0 %).

### 3.6 Publicación (mediana 13,7 min)
| Paso | Segundos | Rojos |
|---|---|---|
| Pantallas publicadas | 412 | 4 de 29, todos de `recarga.spec` (3 por un defecto real, 1 de la prueba) |
| Huecos | 125 | 0 de 32 |
| Descargar el código | 59 (máx. 92) | se colgó 1 vez |
| Vivo · rendimiento · publicada | 53 · 49 · 43 | 1 · 1 · 3 |
| Datos y web · desplegar · subir | 44 · 22 · 11 | 0 |

- **Sobra** la historia completa: 59 s → unos 2 s (con profundidad 1 «Pruebas» tarda 2 s) más unos 9 s de los datos, que ya no vendrían incluidos.
- Las comprobaciones van después de desplegar y no hay vuelta atrás: no protegen la web, pero avisan. Quitar «pantallas» ahorraría 7 min y dejaría escapar los fallos de recarga que solo salen con datos nuevos: **no lo recomiendo**.
- **Mejor:** separar en `publicar` (unos 2,5-3 min en la cola, estimado) y `comprobar` (cola propia, cancela la anterior). No se quita ninguna comprobación. Riesgo: en los segundos entre desplegar una versión y cancelar la comprobación anterior puede salir un rojo falso. Está en `propuesta/`, sin errores de sintaxis en actionlint (queda el aviso SC2034, que ya existe hoy). Suma líneas (75 + 54 frente a 111). **Sin probar en GitHub.**

## 4. Ganador por pieza
| Pieza | Ganador | Motivo | Riesgo |
|---|---|---|---|
| Descargar el código | checkout de hoy + 2 variables + tope de paso + profundidad 1 en publicar | 23 s frente a colgado; 59 → ~2 s | Bajo |
| Caché de la carga | Guardar solo si se descomprimió bien (`steps.<id>.outcome == 'success'`) | 601 de 2.000 páginas | Bajo; el arreglo está sin probar |
| Publicación | Dos trabajos | La cola pasa de 13,7 a ~3 min (estimado) | Medio; sin probar en GitHub |
| Lint | Lo de hoy, con la lista rehecha a 36 y que falle si admite de más | 50 huecos libres | Bajo |
| Preparación común | Sin decidir | Ahorra ~16 líneas y no vale para semanal | Medio |
| Elegir pruebas | Lo de hoy: todas | testmon acierta 4 de 8 | — |
| Reparto | Lo de hoy: `load` | 41,8 s frente a 49-57 s | — |
| Instalar | Lo de hoy: pip | uv ahorra 5-7 s de 7-8 min | — |
| Fluidez | Topes de hoy + aviso por mediana | 0 de 10 rojos eran ruido | Avisos de más; sin probar |
| `act` | Descartado aquí | No baja las acciones ni hay Docker | — |

## 5. Sin probar y notas
- Nada se ha ejecutado en GitHub: ni la acción, ni los dos trabajos, ni los arreglos. Tampoco vi el tamaño real de las cachés (el acceso a esa parte de GitHub está vetado desde aquí; no insistí).
- Sin probar: dos máquinas para pytest, 2 procesos en «pantallas publicadas», `filter: blob:none` en publicar-rama, versiones nuevas de las acciones.
- Desliz mío: ejecuté un `git fetch` dentro del proyecto; solo actualiza las referencias remotas, no cambia ficheros ni ramas.
- Carpeta desmontada y borrada: `ov/`. `testmon_replay.sh` y `testmon_tiempo.sh` necesitan volver a montar una copia del proyecto en `F/ov/m`.
