# Orquestación de las cargas: revisión línea a línea, alternativas y pruebas

Código revisado: copia de `HEAD` 90d3b872ec (26-dic-2026 07:30). Nada del repositorio se ha tocado. Toda prueba con git usa repositorios desechables de `aud616/d/`.
«Reproducido» = ejecutado por mí con la entrada que se dice. «Solo leído» = sale de leer el código, sin ejecutarlo.

## 1. Línea a línea

### 1.1 scraper/pipeline.py (674 líneas, 40 funciones)

| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-55 | Ayuda, códigos de salida, constantes | correcto |
| 58-72 | Lee `persistencia`; código 3 «nada» y 75 «parcial»; rutas relativas | correcto |
| 75-83 | Rutas que no van a git (cachés y web que se rehace) | correcto |
| 86-92 | Fases no críticas | correcto |
| 95-122 | Ficheros del punto de control, sacados de los contratos | correcto |
| 125-150 | Identidad de la ejecución; suma de peticiones por servicio | correcto |
| 153-160 | `cargar_estado` | **fallo 7**: un JSON roto se trata como «no hay» sin decirlo |
| 163-187 | Ejecución vigente, a medias igual, reanudar (renueva el plazo) | **fallo 3**: una fase que falla siempre no caduca nunca |
| 190-216 | SHA del código, pasadas, ejecución nueva | correcto |
| 219-220 | Pendientes = las que no están hechas | duda (**fallo 14**): no mira si una fase nueva obliga a rehacer las que dependen de ella |
| 223-232 | Aparta ficheros enormes | correcto (s18) |
| 235-271 | `git_guardar`: añade, confirma, baja, une, sube, reintenta | **fallo 1** (:256-261 no mira el resultado de `git add`) y **fallo 5** (sin tope de tiempo) |
| 274-298 | Guardado al cerrar fase y punto de control: un fallo avisa y se sigue | correcto |
| 301-304 | Aviso de lentitud | **fallo 8**: el estimado mezcla cargas de tamaño distinto |
| 307-329 | Hilo de subida periódica | correcto |
| 332-357 | Recibe TERM, avisa a la fase, la mata a los 90 s | **fallo 9** (TERM antes de que haya fase) y **fallo 6** (sin tope propio por fase) |
| 360-370 | Cuenta ficheros nuevos de caché | sobra: desde que las páginas van en un sqlite la cifra no significa nada (**fallo 12**) |
| 373-409 | Métricas por fuente e historial de 52 cargas | correcto; las pruebas lo ensucian (**fallo 15**) |
| 412-422 | Resumen en la Action | bajo: añade la tabla entera tras cada fase, hasta 16 tablas (solo leído) |
| 425-451 | Guardar estado; cierre parcial | correcto |
| 454-464 | `main`: pone y quita el manejador | correcto |
| 467-500 | `--humo`, modo, `--solo-reanudar`, semanal automática | **fallos 2, 4, 7 y 11** |
| 501-560 | A la carta: `--fases`, `--desde`, `--solo`, `--fechas`, `--recalcular`, motivo de la completa | correcto salvo argumentos sin validar (**fallo 11**) |
| 561-586 | Por fase: ¿parar?, rehacer la web antes de validar, módulo que no existe, argumentos de `recoger` | correcto; la rehechura de la web no mira su código de salida (solo leído) |
| 587-627 | Lanza, mide, suma pasadas | correcto salvo fallos 8 y 9 |
| 628-655 | Parcial, no crítica, fallida, hecha | correcto (s15, s16) |
| 656-674 | Cierre y subida final | correcto: si la subida final falla, código 1 (s09) |

`_main` tiene 204 líneas y 89 bifurcaciones: es la única función realmente mala del grupo. Le siguen `git_guardar` (37 líneas, 18) y `registrar_metricas` (24, 15).

### 1.2 Los demás ficheros

| Fichero y líneas | Qué hace | Veredicto |
|---|---|---|
| **fases.py** 1-23 | Lee el YAML | correcto |
| 26-52 | Orden topológico con `graphlib` y errores claros | correcto |
| 55-69 | ¿Existe el módulo?; carga | correcto |
| 72-75 | `lee`/`escribe` opcionales | correcto; hoy ninguna fase los usa |
| **punto_control.py** 1-63 | Registro de lo que hay que vaciar, con candado | correcto |
| 66-93 | Vacía todo con tope de tiempo | correcto |
| 96-134 | Copia del almacén, configuración y manejador de TERM | correcto |
| 137-191 | Unidades hechas y métricas de red | correcto |
| 194-211 | Envoltura que arranca la fase | correcto |
| **ramas.py** 1-41 | Patrones de lo generado | correcto |
| 44-52 | Trae rutas por la entrada estándar | correcto |
| 55-70 | `sincronizar` código de main a datos | **fallo 10** (:58-62): con una base que no existe borra todo el código |
| 73-83 | Baja juntos los ficheros que faltan | correcto |
| 86-118 | Superponer datos; previa de index.html | correcto |
| 121-136 | Comprobar que `datos` tiene datos | correcto |
| 139-158 | `main` | **fallo 11**: una orden mal escrita no da error |
| **unir_main.py** 1-24 | Clasifica conflictos | bajo: git sin carpeta fija (solo leído) |
| 27-42 | Resuelve la unión en curso | bajo: `.split()` rompe nombres con espacios; hoy no hay ninguno (solo leído) |
| 45-66 | `main` | correcto |
| **humo.py** 1-84 | Mezcla de ajustes y validación de fuentes | correcto |
| 87-124 | Superpone y restaura la configuración | duda: si muere el proceso, la de humo queda puesta hasta el siguiente humo (solo leído) |
| 127-220 | Limpieza, métricas, ritmo, tablas | correcto |
| 223-253 | Salidas mínimas | **fallo 13** (:250): la fecha del fichero tras un checkout es «ahora» |
| 256-280 | Guarda en rama aparte | correcto |
| 283-297 | Comprueba que el código es el de la rama | correcto |
| 300-434 | Recorre las fases con tope | duda: una fase que ignora TERM no se mata, porque `_correr` mira `_t_term` y humo no lo fija (solo leído). 135 líneas: repite el bucle de `_main` |
| **vigilante.py** 1-38 | Fechas y rojos | correcto |
| 41-51 y 65-105 | ¿Viva? y alertas | **fallo 9b** (:49, :79): no mira `renovada` |
| 54-62, 108-141 | Caché de Actions, texto, copias sobrantes | correcto |
| 144-183 | `main` | correcto; no mira `estado_pipeline_manual.json` (solo leído) |
| **estado.py** 1-42 | Lectura y ritmo reciente | correcto |
| 45-51 | `estimado_inicial` | **fallo 8**: no distingue modo ni tamaño |
| 54-105 | Desviación, tablas, palabras claras | correcto |
| 108-169 | Texto del estado (62 líneas, 48 bifurcaciones) | correcto; no enseña una carga a la carta a medias (solo leído) |
| 172-207 | Escribir sin parar la carga si falla | correcto |
| **data/fases.yaml** 1-22 | 16 fases | duda: es una cadena, cada una depende solo de la anterior. Así el orden topológico no aporta nada y no se puede saber qué rehacer ni qué va en paralelo |
| **config.yaml** 541-559 | `persistencia` | correcto; falta un tope de git y un tope por fase |
| 734-736 | `datos_de_la_rama` | correcto |
| 780-809 / 813-822 | `humo` / `vigilante` | correcto; humo sí tiene tope por fase (`max_segundos_fase`) y la carga real no |

### 1.3 Fallos, de más a menos grave

1. **GRAVE · pipeline.py:256-261 · reproducido (s08).** Entrada: existe `.git/index.lock` (lo deja un git muerto). `git add` falla, nadie lo mira, `diff --cached` dice «sin cambios» y la carga acaba en **código 0 con el remoto vacío**. Luigi hace lo mismo.
2. **GRAVE · pipeline.py:481-500 y semanal.yml:271 · reproducido (`repro.py` A).** Entrada: carga con `--solo=louder` (o `recalcular`) parada por tiempo. `--solo-reanudar` solo mira `estado_pipeline.json`: código 3 y no lanza nada. El workflow avisa de que «lo sigue la ejecución diaria», y no es verdad.
3. **GRAVE · pipeline.py:163-187 · reproducido (B).** Entrada: carga de hace 20 días en la que `validar` falla siempre. Cada intento renueva el plazo, no caduca, y `--incremental` lanza `validar` y `auditoria` con código 0 **sin recoger**.
4. **MEDIO · pipeline.py:478 · reproducido (C, s17).** Completa a medias + `--incremental`: la semanal pisa su estado y al pedir la completa empieza de cero. Luigi y la opción propia la conservan.
5. **MEDIO · pipeline.py:256-268 · reproducido (s05).** Git sin tope: con una subida colgada, 25 s sin hacer ninguna fase y, al pedir parar, sigue 40 s después. Igual en Luigi.
6. **MEDIO · pipeline.py:345 · reproducido (s10).** Una fase colgada espera hasta el límite general de 310 min, sin aviso. Igual en Luigi.
7. **MEDIO · pipeline.py:153 · reproducido (D, s12).** Estado cortado, vacío o `[]` → código 3 «nada que reanudar» y la carga a medias se pierde en silencio. Un estado sin `fases` → `KeyError`.
8. **MEDIO · estado.py:45, pipeline.py:589 · reproducido (F) con el historial real.** En 31 cargas de `datos` salen 10 avisos «más lenta de lo normal», casi todos falsos (recoger 16.679 s frente a 678 s de una carga pequeña).
9. **BAJO · pipeline.py:598-604 · reproducido (s21).** Si TERM llega mientras se sube el «empieza la fase X», la fase arranca igual, no recibe aviso y se mata a los 90 s sin vaciar. Se pierde como mucho lo hecho en esos 90 s.
   **9b · BAJO · vigilante.py:49,79 · reproducido (G).** Carga empezada hace 60 h, renovada hace 1 h y en marcha → alerta falsa `ejecucion_a_medias`.
10. **BAJO · ramas.py:58-62 · reproducido (H).** `sincronizar` con base inexistente responde bien y confirma el borrado de todo el código. Hoy lo evita el `git fetch` que va antes.
11. **BAJO · argumentos a mano · reproducido (E, I).** `--incremenal` lanza una **completa**; `--fases=` vacío lanza las 16; `ramas sincroniza` hace otra cosa. `argparse` (biblioteca estándar) lo arregla.
12. **BAJO · pipeline.py:360 · visto en datos reales.** «llamadas nuevas» = 200 con 35.448 peticiones de red.
13. **BAJO · humo.py:250 · solo leído.** Una `validacion.json` vieja recién bajada vale como hecha en esta ejecución.
14. **BAJO · pipeline.py:219 · reproducido (s13).** Fase nueva puesta tras un corte: se ejecuta, pero no se rehace la que depende de ella. Solo Hamilton lo hace bien.
15. **MEDIO · pruebas · reproducido.** `test_persistencia` (la preparación `entorno` no cambia la ruta de `metricas_carga`) escribe en el `data/metricas_carga.json` de verdad: 18 cargas falsas en mi copia. Como el tope es 52, expulsan el historial local. La rama `datos` está bien. Además `test_pipeline_reanudar` deja puesta `NOVEDADES_METRICAS_FASE` y, si corre antes, falla `test_el_tiempo_y_las_peticiones_de_una_fase_cortada_se_suman`.

**Retirado:** en una primera pasada anoté que pipeline no terminaba si otro subía cambios al mismo fichero (s07). Era un defecto de mi banco (no declaraba sus ficheros en `datos_de_la_rama`). Corregido, termina bien en 11 s.

### 1.4 Qué NO comprueban las pruebas

36 roturas puestas a propósito en una copia: **8 cazadas, 28 se escapan** (`mut_a.txt`, `mut_b.txt`). Cada rotura se probó con las pruebas de orquestación de su fichero (75 para pipeline.py), no con la batería entera: alguna podría cazarla otra prueba. Seis (P01, P02, P10, P21, P24, P26) se repitieron con `test_corte_reanudacion` y `test_almacen`: tampoco las cazan (`mut_corte.txt`).

| Se escapa | Consecuencia si pasa de verdad |
|---|---|
| P04 completa sin `--fusionar` | **se borran discos ya recogidos** |
| P05 semanal lanzada como completa; P06/P07 `--solo` y `--fechas` no llegan | horas de carga de más o carga equivocada |
| P03, P17, P26 fallo de subida en silencio | datos perdidos en verde |
| P01, P02 la fase no recibe TERM o no se la mata | se pierde lo no guardado |
| P08, P09 una no crítica para la carga o no deja aviso | sin web, o fallo oculto |
| P11, P12, P20, P25 web sin rehacer, base sin volcar, temporales a git, candidatos sin partir | validación o subida mala |
| P13, P21 dos hilos usan git a la vez; sin subida periódica | choque o pérdida |
| P16 reanudar no renueva; P23 tiempo cortado no se suma | caducidad y cifras malas |
| P14, P15, P18, P19 sin aviso, resumen, cifras ni SHA | solo información |
| R3, R4 `superponer` no excluye; fallo al traer código en verde | código viejo sin saberlo |
| V1, V2 vigilante | alertas de más o de menos |
| H1 humo no recupera la configuración al empezar | carga normal con ajustes de humo |

Cazadas: P10, P22, P24, R1, R2, U1, H2, F1.
Tampoco prueban: `git add` que falla, git colgado, disco lleno, estado roto, fase nueva tras un corte, y que la diaria siga una carga a la carta.

### 1.5 NO leído entero
`tests/test_recoger_fases.py` (solo 1-80 y nombres), `config.yaml` fuera de las secciones citadas, `semanal.yml` (comentarios recortados), los demás workflows, `almacen.py`, `datos_io.py` desde la 200, y `clasificar`/`mapear`/`informe` (solo búsquedas).

## 2. Abogado del diablo: el prototipo Luigi (`orq/nuevo/carga.py`, 67 líneas) frente a pipeline.py

| Función de pipeline.py | Luigi |
|---|---|
| Orden, saltar lo hecho, cortar y seguir en otra máquina, modos separados | cubre (mejor en modos separados) |
| Fase no crítica que falla, `--fases`, subida periódica, lentitud, fichero enorme, resumen | cubre |
| Subida final que falla → código 1 | **mal**: imprime el error y sale con 0 (s09) |
| Fase crítica que para sola a medias → 75 | **mal**: código 1 (s15) |
| Fase no crítica que para a medias → sigue otro día | **mal**: la da por hecha a 5 de 10 (s16). En real afecta a `artistas` (unas 2 h) |
| Relanzar una carga terminada → 3 | **mal**: empieza otra (s20) |
| Estado roto | **mal**: falla para siempre hasta borrarlo a mano (s12) |
| Fase nueva tras un corte | **mal**: repite todo desde el principio (s13) |
| Qué se sube | **mal**: solo `data/`; `docs/informe.md` no llega a la rama (medido con fases reales) y las cachés no se excluyen por configuración |
| `--solo`, `--fechas`, motivo de la completa, semanal automática, `--solo-reanudar`, humo | no cubre |
| Métricas por fuente e historial, `estado.md`, tiempo sumado entre pasadas, SHA e identidad | no cubre |
| Rehacer la web antes de validar, partir candidatos, volcar el almacén antes de git, módulo inexistente, `se_rehace` | no cubre |
| `git add` sin mirar, git sin tope, fase sin tope | mismos fallos 1, 5 y 6 |

N9.675 compara 67 líneas con 674, pero las 67 hacen mucho menos. Lo que aporta Luigi (orden y qué está hecho) son 13 líneas con la biblioteca estándar.

## 3. Alternativas

Versiones y fechas de PyPI, miradas el 26-dic-2026. Enlace de cada una: `https://pypi.org/project/<nombre>/`.

| Pieza | Versión, fecha, licencia | Estado |
|---|---|---|
| `graphlib` + JSON (biblioteca estándar de Python) | — | **probada** (banco y fases reales) |
| luigi | 3.8.1, 2026-05-07, Apache-2.0 | **probada** (banco y fases reales) |
| kedro | 1.9.0, 2026-12-07, Apache-2.0 | **probada** (banco) |
| apache-hamilton | 1.90.0, 2026-04-25, Apache-2.0 | **probada** (banco) |
| dbos | 3.9.0, 2026-12-18, MIT | **probada** (banco) |
| GitHub Actions, un trabajo por fase | — | **sin probar**: ejecutar `act` se me denegó y no puedo lanzar workflows. Solo coste estimado |
| dlt | 1.34.0, 2026-12-22, Apache-2.0 | solo mirada: carga datos, no ordena fases |
| snakemake | 9.27.2, 2026-11-15, MIT | solo mirada aquí |
| doit 0.37.0 (MIT), dvc 3.68.0, redun 0.51.1, pipefunc 0.94.0 (MIT) | feb-dic 2026 | solo miradas |
| dagster 1.13.35, prefect 3.9.9, metaflow 2.19.41, zenml 0.100.0 | 2026 | solo miradas |
| ploomber 0.23.3 (2024-09), pydra 0.25 (2024-11), bonobo 0.6.4 (2019) | — | solo miradas: sin versiones recientes |

Las tres primeras de fuera se probaron con las mismas funciones propias (`alt/comun.py`): lanzar, parar, guardar en git, estado por petición. Así solo se compara el orquestador.

### 3.1 Banco de 21 situaciones de fallo (fases de juguete, git de verdad)

Resultados: `banco/r_pipeline3.txt`, `r_luigi3.txt`, `r_propio3.txt`, `r_kedro.txt`, `r_hamilton.txt`, `r_kh3.txt` (s06-s08, s12 y s20 repetidas con la versión final), `r_dbos.txt`, `r_s21.txt`. Cada situación se pasó una o dos veces.
Para repetir Kedro, Hamilton o DBOS hay que volver a instalarlos (`pip install --target aud616/d/pip_<nombre> <nombre>`): los borré para no llenar el disco.
Cómo se repite: `cd aud616/d/banco && python banco.py <pipeline|luigi|propio|kedro|hamilton|dbos> [s01 …]`.

| Situación | pipeline.py | Luigi | propio (graphlib) |
|---|---|---|---|
| s01-s04 normal, corte, muerte súbita, corte al subir | bien | bien | bien |
| s05 subida colgada | **no para en 40 s** | **no para en 40 s** | para en 14 s, código 1 |
| s06 dos cargas a la vez | bien | bien | bien |
| s07 otro cambia lo mismo | bien (11 s) | bien (6 s) | bien (5 s) |
| s08 cerrojo de git | **0 sin subir nada** | **0 sin subir nada** | bien, todo subido |
| s09 sin remoto al final | bien (1) | **0** | bien (1) |
| s10 fase colgada | **colgado** | **colgado** | cortada con aviso a los 8 s |
| s11 fase que ignora TERM | bien (5,5 s) | bien | bien (5,4 s) |
| s12 estado roto | **3, en silencio** | **1 siempre** | 1 con aviso; lo aparta |
| s13 fase nueva tras corte | no rehace la dependiente | **repite todo** | no rehace la dependiente |
| s14 fase que ya no existe | bien | **repite lo ya hecho** | bien |
| s15 fase para sola a medias | bien (75) | **1** | bien (75) |
| s16 no crítica a medias | bien (75) | **dada por hecha** | bien (75) |
| s17 semanal con completa a medias | **pierde la completa** | bien | bien |
| s18 fichero enorme · s19 disco lleno | bien | bien | bien |
| s20 relanzar terminada | bien (3) | **empieza otra** | bien (3) |
| s21 parar mientras se sube «empieza b» | **arranca b sin avisarla y la mata** | la arranca y la avisa enseguida (solo leído) | no la arranca (solo leído) |

Kedro: igual que «propio» en las 21, s13 incluida.
Hamilton: igual que «propio», pero sí rehace la fase dependiente en s13; en cambio en s06 una de las dos cargas falla (su base queda de solo lectura).
DBOS: descartado. Tras un corte ordenado no reanuda (sale con 75 sin hacer nada en s02, s04, s13, s14, s15 y s17); tras una muerte súbita sí.

| | líneas del orquestador | peso instalado |
|---|---|---|
| propio | 13 | 0 |
| Kedro | 18 | 31 MB, 38 paquetes |
| Hamilton | 22 | 119 MB, 8 paquetes |
| DBOS | 29 | 51 MB, 11 paquetes |
| parte común a todas (`comun.py`) | unas 150 | — |

### 3.2 Fases reales, sin red (clasificar, mapear, clasificar_2, informe)

Entrada: 28.085 candidatos y 21.264 discos. Se comparan los 151 ficheros guardados, uno a uno, con los de una carga entera de pipeline.py. Se repite con `python real.py <pipeline|luigi|propio> entera` o `corta <fase> <segundos>`.

| | pipeline.py | Luigi | propio |
|---|---|---|---|
| carga entera, misma tanda | 74 s | 79 s | 58-62 s |
| ficheros iguales | 151 de 151 | 150: falta `docs/informe.md` | todos los de datos |
| cortes con código 75 y reanudación en otra copia | 4 cortes: 151 de 151 en los cuatro | 3 cortes: 150 de 151 | 2 cortes: 150 de 151 |

Una primera versión de «propio» tampoco guardaba `docs/informe.md` y subía de más `paginas.sqlite`: era fallo mío (rutas sin configurar). Los dos cortes son de esa versión. Corregida, la carga entera sale igual en los 150 ficheros de datos; el que falta es `carga.yaml`, que cambié yo. **Los cortes con la versión corregida están sin repetir.**
Los tiempos se midieron con otros agentes usando la máquina (carga 2-3): las diferencias de pocos segundos no significan nada. El orquestador no cambia lo que tarda una carga.

Qué no demuestra: solo 4 de las 16 fases, sin red, cortes en 4 puntos y una o dos repeticiones. No dice nada de `recoger`, `enriquecer` ni `artistas`, que son las largas.

### 3.3 Un trabajo de GitHub Actions por fase (sin probar)

Medido en la ejecución real 51864844199: preparar cada trabajo (código, instalar, cachés, índices, guardar) cuesta unos 105 s. Con 16 fases serían unos 28 min más por carga; en 3 o 4 grupos, de 5 a 7 min.
A favor, según la documentación: tope propio y hasta 6 h por trabajo, y repetir solo los que fallan hasta 30 días después. En contra: el estado tendría que seguir yendo por `datos`, así que no quita los fallos 1-7.

## 4. El cron de GitHub sale tarde

Medido con `gh api` de lectura, desde el 29-nov: retraso frente a la hora anterior del cron.

| Workflow | n | mínimo | mediana | máximo |
|---|---|---|---|---|
| semanal | 26 | 0,8 h | **11,0 h** | 23,6 h |
| vigilante | 12 | 5,9 h | 7,5 h | 20,4 h |
| portadas | 2 | 6,7 h | — | 6,9 h |
| volcados | 1 | 6,2 h | — | — |

Corrige el «5 a 10 h» de N9.675. Los días 23 y 24-dic sin carga no son un fallo de GitHub: el cron estaba quitado (del 22-dic 18:00 al 24-dic 15:15).
La documentación (docs.github.com, «Events that trigger workflows») avisa de retrasos y de ejecuciones perdidas con mucha carga, sobre todo al empezar la hora. `timezone` no arregla retrasos. Otro usuario cuenta 8-14 h en github.com/orgs/community/discussions/201738, sin respuesta oficial.

| Opción gratuita y sin cuenta nueva | Para qué sirve | Riesgo | Estado |
|---|---|---|---|
| **A. Cadena con «wait timer» de un environment**: cada carga pide la siguiente con `workflow_dispatch` y esta espera (1-43.200 min; no se factura) | no depende del cron | si la cadena se rompe, no sigue: hay que dejar el cron de red de seguridad. El usuario crea el environment una vez en Ajustes. Va en un workflow aparte, fuera de la cola `datos` | sin probar |
| B. Varios cron repartidos y que solo trabaje el primero | más sencillo; menos retraso esperable | no garantiza la hora | sin probar |
| C. Tarea programada de Claude Code que lance el workflow | usa el plan que ya hay | gasta cuota; en vista previa | sin probar |
| D. Servicio de cron de fuera | — | pide cuenta: descartado | — |

Recomiendo B primero (solo cambia el YAML) y A si no basta. **No hay ganador por prueba**: no puedo lanzar workflows. `gh api …/environments` dio 403 y no insistí.

## 5. Ganador por pieza

| Pieza | Ganador | Por qué, con la prueba | Riesgo |
|---|---|---|---|
| Orquestador | **ninguno de fuera: `graphlib`, que ya se usa** | 13 líneas hacen lo mismo que Kedro y Hamilton en el banco; Luigi falla además en s09, s12, s13, s14, s15, s16 y s20 | se pierde «rehacer lo que depende», que solo hace Hamilton (s13) |
| pipeline.py | **conservarlo y partirlo**, no reescribirlo | pasa 14 de 21 situaciones tal cual y 151 de 151 ficheros tras cada corte; las que falla están en 5 sitios concretos | `_main` tiene 89 bifurcaciones y 23 de 26 roturas se escapan: primero pruebas, luego partir |
| Guardar en git | **el de `alt/comun.py`** (mira `add`, quita el cerrojo, tope de tiempo) | único que pasa s05 y s08 | quitar el cerrojo solo vale si nadie más usa esa copia |
| Estado | **un fichero por petición** | pasa s12 (avisa y sale con 1) y s17 | hay que cambiar también vigilante, `estado.md` y `semanal.yml`, que leen el fichero único |
| Tope por fase | **el de `alt/comun.py`** | pasa s10 | los valores hay que elegirlos con el historial; no lo he hecho |
| Un trabajo de Actions por fase | sin probar | — | unos 28 min más por carga |
| Cron | sin probar | — | ver apartado 4 |

`comun.py` es un banco de pruebas, no un sustituto: no tiene métricas, `estado.md`, `--solo`, `--fechas`, humo ni partir candidatos.

Orden propuesto: (1) mirar el resultado de `git add` y poner tope a git; (2) que la diaria siga las cargas a la carta; (3) que el plazo no se renueve si la fase vuelve a fallar; (4) pruebas de los argumentos de `recoger` (P04-P07) y arreglar la preparación `entorno` de `test_persistencia`; (5) `argparse`, estado por petición y partir `_main`.

## 6. Comprobación de los arreglos que ya están a medio hacer en el árbol de trabajo

Al acabar vi que `scraper/pipeline.py`, `estado.py`, `humo.py`, `ramas.py` y `vigilante.py` tienen cambios sin confirmar que no son míos. Copié la versión de `pipeline.py` de las 10:05 (hay otra de las 10:15 **que no he probado**) y le pasé el mismo banco y los mismos casos (`arr/banco/r_arreglado.txt`, `arr/repro2.py`).

| Fallo | Resultado con el arreglo |
|---|---|
| 1 `git add` / cerrojo (s08) | arreglado: todo subido, código 0 |
| 2 carga a la carta cortada | arreglado: la diaria la sigue y conserva `--solo` y `--fechas`; `recalcular` sigue por `mapear` |
| 3 fase que falla siempre | arreglado: a los 3 fallos empieza de nuevo y recoge. Hasta entonces, esas cargas siguen sin recoger |
| 4 semanal con completa a medias (s17) | arreglado: la completa sigue por b; la diaria acaba primero la semanal y luego la completa |
| 5 git colgado (s05) | **a medias**: con un tope de 8 s tampoco para en 40 s, porque repite 4 veces `push` y `pull` aunque ya se haya pedido parar. Con el valor puesto (600 s) son hasta 4 × (600 + 600) s = 80 min por guardado, y entre el aviso de parar (310 min) y el corte de GitHub (355) solo hay 45 |
| 6 fase colgada (s10) | arreglado en las fases con tope (probado con 6 s: corta, código 1 y error visible). `recoger`, `enriquecer`, `artistas` y las demás que van a internet no tienen |
| 7 estado roto (s12) | arreglado: código 1, con aviso, y lo aparta |
| 8 aviso de lentitud | mejor: de 10 avisos a 3 en las mismas 31 cargas |
| 9 y 9b, 10, 11, 14 | arreglados (s21, G, H, E/I, s13) |

Las demás situaciones siguen bien. Falta del 5: no reintentar si git se colgó o si ya se pidió parar, y un tope más corto (con 120 s y sin repetir, como mucho 4 min).
No comprobé si los cambios traen pruebas para las 28 roturas que se escapan.
