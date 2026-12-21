# 07 · Tareas y documentos de la carga de datos (solo lectura, 21-dic-2026)

Qué he leído: las 544 tareas no hechas de `data/tareas.yaml` (las 480 de capas fase/transversal/calidad/sin capa a fondo; las 64 de capa `salida` = web solo por encima),
`docs/relevo.md`, `README.md`, `progreso.md`, `arquitectura.md` (§0 bis, N9.128-M, N9.81-A…G, N9.102/103/106), `estado`/`validacion` de la rama `datos` (04:57 de hoy),
los registros `lg/a.log`, `b.log`, `c.log` (+ `*2.log`) y el código (grep y lectura). No he ejecutado nada que escriba.

## 0. Hechos medidos hoy (la base de todo lo demás)

**La carga incremental en marcha (el «no tardar 2 días»)**
| Ejecución | Hora (UTC 20/21-dic) | Qué hizo | Medido |
|---|---|---|---|
| 1 | 12:46 → 18:10 (5 h 24) | solo `recoger` (leer fuentes 83 min + emparejar MusicBrainz hasta parar) | parada 75 a los 320 min |
| 2 | 18:10 → 23:34 (5 h 24) | acaba `recoger` (8.935 s), `enriquecer` 2.588 s, críticas 16 s, búsq. inversa 272 s, clasificar 17 s, `mapear` 926 s, clasificar_2 20 s, `artistas` parcial 6.361 s | parada 75 |
| 3 | 23:34 → 04:57 (5 h 23) | **todo en `artistas`**: repite fama+popularidad+resolver nombres (23:36→00:05 = **29 min** repetidos, mismas cifras que en la 2), parecidos (~21 min), bucle de fichas **0 → 7.300 de 12.501** | parada 75 |
| 4 | 04:57 → … (en marcha; `artistas` en_curso desde 04:59) | — | — |

- Total gastado hasta ahora: **16 h 11 min** de reloj en 3 ejecuciones, y `artistas` aún no ha terminado. El relanzado automático (`semanal.yml` «Relanzar», tope 4 seguidas) **funciona**: huecos de 10 s entre ejecuciones.
- Ritmo del bucle de fichas de `artistas` (de las marcas de hora de `c.log`): 0→1.000: 59 min; 1.000→2.000: 59 min; 2.000→3.000: 89 min; 3.000→4.000: 27 min; 4.000→5.000: 14 min; 5.000→6.000: 12,5 min; 6.000→7.000: 12 min; 7.000→7.300: 9 min. Es decir 11–83 fichas/min según cuántas haya que pedir de verdad a MusicBrainz (2.499 consultas en total en ~4,8 h = 0,14/s, cuando el límite es 1/s).
- La ficha de artista tiene fecha en 7.292 artistas y **sin fecha 3.842** (`calidad_artistas`): es lo que falta pedir de verdad. Quedan por tanto entre ~3.800 y ~5.200 fichas.
- Hay un volcado de MusicBrainz que resuelve el 27,9 % de las búsquedas en `recoger` (ejecución 2); en la 1 no se encontró la caché `volcado-mb-` (mismo repositorio, misma rama `datos`; causa **no explicada**).
- Caché de Actions: se guarda y se restaura (796 MB, ~1 min). Nada de 304 (0 de 21.138 peticiones): la caché condicional **no está probada**.

**Estado de la validación en `datos` (04:57)**: 286 ok · 15 aviso · 18 fallo · 13 sin comprobar. Los fallos que **cierran la puerta** (`bloquea`): `C1` (páginas de disco: 8.731 de 17.188; la web aún no se ha regenerado tras la carga parcial), `J4` (país del artista 77,6 % < 80 %), `J6` (calidad/discografía de artistas), `R42` (fama 94,4 % < 95 %), `L3`/`L5` (aviso: 2 textos `ficha.oyentes` y `ficha.puesto` sin usar). W17 y W20 no están en `publicacion.fases`. Los que solo vigilan pero son de datos: `muestra_de_referencia` (198/278 = **71,2 %** < 85 %), `resenas_cobertura` (**34,7 %** < 50 %), `tamano_ficheros` (**`data/discos.json` 68,2 MiB y `data/novedades.db` 66,4 MiB** frente a un aviso de 50 y un bloqueo de GitHub a 100), `web_publicada` (17.188 frente a 18.091), `robots_por_fuente`, `frescura_fuente`, `terminos_de_uso_revisados` (falta `data/revision_terminos.csv`), `resenas_por_mes`, `perdidos_reportados`, `sin_reediciones`.

---
## 1. Tareas de la carga de datos por tema real

Leyenda de «real»: **V** = verificado en código/prueba/registro; **V-reg** = verificado con el registro del 20-dic; **parcial**; **NO** = «apuntada hecha pero no existe»; **ya existe** = apuntada pendiente pero está en el código; **sin carga** = código sí, comprobación en carga real no. Las ids con prefijo `N9.81-` van abreviadas (p. ej. `A3` = `N9.81-A3`, `F1-07` = `N9.81-F1-07`).

### G1. Reanudación, puntos de control, parada ordenada
| ids | estado apuntado | real |
|---|---|---|
| A3, B-R4, D.7.1-3, B-E5, B-R2 (atómico) | en_curso «hecha en código» | A3/R4/D.7.1-3: **V-reg** en `recoger` (3 de 3 vaciados en el registro) y parada 75 en las 3 ejecuciones. **`enriquecer`: NO** tiene `registrar(...)` (solo `recoger.py` llama a `punto_control.registrar`), así que B-E5 y la parte de enriquecer de A3 son falsas (lo dice N9.129). `artistas`: «1 de 1 vaciados» pero sin `registrar` propio → solo vacía métricas; sus cachés (`cache/artistas.json` 15,7 MiB) no. B-R2 **V** (prueba `test_escribir_es_atomico`) |
| A4, D.5.2, D.7.1-4 | en_curso | **V-reg**: parcial/75, estado en `datos`, «Comprobar que la validación se subió» |
| A5 | **pendiente** | **ya existe**: paso «Relanzar para reanudar» en `semanal.yml`, funcionó dos veces. Falta solo medir retraso (`valida`) |
| A1, D.7.1-1, A2 | en_curso | **V-reg**: «Cache saved with key …» y restore; `_vigente` en `http.py` **V** |
| A11, N9.103-1.2/1.3/1.4 | A11 pendiente, 1.2-1.3 en_curso | 1.3 **V** (`recoger` en 7 fases `fase_*`); 1.2 **V** (prueba de equivalencia); 1.4/A11 **parcial** (`guardar_lectura(huella)`, `cargar_lectura`: ya hay huella por lectura; falta dividir descarga/interpretación) |
| E11, N9.103-7.12, N9.102-P8 | pendiente | solapadas: «cortar en cada punto». 7.12 + 7.5 + 7.6 están **escritas** en la rama `worktree-agent-a82d62c92fe758baa` (commit `33a07e6b6`, `tests/test_pipeline_recorrido.py`) que **NO está en la rama de trabajo** (ver §2). `ejecutar_fase` no existe en `scraper/` |
| N9.103-7.5, 7.6 | pendiente | = código de a82, sin unir |
| N9.133 | pendiente | **real y es lo que está costando horas** (29 min repetidos por reanudación + bucle desde 0). Hallazgo 21-dic: `popularidad_estado.json` no llega a `datos` |
| N9.108 | pendiente | real: ejecuciones de una sola fase fallan sin la caché de candidatos |
| N9.81-D-D.7.1-2 (caché entre ramas), N9.81-D-D.7.1-8 (historial por fase), N9.81-D-D.5.4/7.1-5 (no repetir navegador) | pendiente | D.7.1-2 podría explicar la caché del volcado no encontrada en la ejecución 1; D.7.1-8 es lo que permitiría estimar horas restantes sin deducir |

Orden lógico: N9.133 (artistas por subpasos) → N9.103-7.5/7.6/7.12 (unir a82) → E11/P8 (prueba de cortes) → N9.108 → D.7.1-8.

### G2. Menos peticiones / caché / ritmo
| ids | real |
|---|---|
| **MusicBrainz**: N9.128 (rendimiento 0,14/s vs 1/s), N9.103-1.1 (estado por intento), B-R3/A10 (escalonar «no encontrado»: **V** `dias_escalonados`; **sin carga**), B-R10/E1 (contadores honestos: V), N9.103-5.3 (una sola ficha para recoger y artistas), N9.132 (clave `www.theaudiodb.com` sin aplicar) | **N9.128 es la tarea con más horas**: 63 % de los intentos no sirven (7.819 intentos / 3.265 finales). Su `valida` («≥ 0,8 consultas/s») **contradice** su propia sección de arquitectura (el ritmo de intentos ya es 0,875/s; hay que medir finales buenos/s). Sin esa medida (N9.103-1.1 paso 1) no se puede arreglar con criterio |
| **Volcado MusicBrainz**: A6, B-R5, E3, E3b, N9.103-1.11, N9.103-2.6, N9.103-7.2, N9.102-1e, F3-40, N9.81-C-T-A9, N9.134 | Cubiertas entre sí: **A6 + 1.11 + 7.2 + 2.6** son la misma comprobación («¿se usa el índice?») y el registro ya la responde: **sí, 27,9 % en la ejecución 2, 0 en la 1**. B-R5/E3/N9.102-1e son el paso siguiente (resolver en local ≥ 98 %). N9.134 (volcado de artistas, ~2 GB) y C-T-A9 son la misma idea para `artistas`; N9.134 la amplía con workflow |
| **Caché condicional**: E1, F1-25, F2-04, F3-11, E5 (reintentos) | cuádruple duplicado de `If-None-Match` en `http.py` (**V** código). 304 = 0 en el registro → no hay prueba real; N9.106-A5 es la medida. Cubiertas por **E1** |
| **TheAudioDB/Discogs/Wikidata**: B-E2, B-E3, B-E7, C-T-M3, C-T-M6, N9.103-2.4, 2.11, 2.9, N9.102-2.11, N9.103-2.2 | TheAudioDB = 85 % de `enriquecer` (2.198 s de 2.588). `mapear` = 926 s para 28 subgéneros. iTunes **sigue** en `enriquecer.py` (N9.103-2.2/N9.102-2.11 pendientes: correcto). Cubiertas: 2.2 ⊃ N9.102-2.11 |
| **Radar Deezer/MB/LB**: B-R6, F3-33/34/35/36/37, F2-25/26/27/28, F3-39/41/42/43, N9.103-1.5, N9.131 | B-R6 ≡ F3-33 ≡ F3-34 ≡ F2-26 ≡ N9.103-1.5 (mismo objetivo: menos peticiones de `radar_deezer`). N9.131 (lectura incremental `louderthanwar`, `psychedelicbaby`, ventana delta `radar_musicbrainz`) ≈ F2-18 + F3-43 + B-R6: en el registro, **4 fuentes eran el camino crítico de 83 min** |
| **artistas**: N9.103-5.3, 5.5, 5.11, C-T-A1/A3/A4/A5/A10/A11, N9.133 | A4 ≡ 5.5 (escalonar fechas); A5 ≡ 5.11 (popularidad con fecha); A10 ≡ N9.81-A9/E4 (hilos por host) |
| Orden: N9.128-medida → B-E2/F3-34 (peticiones inútiles) → N9.131 → A9/E4 (solapar fases) |

### G3. Volcados offline y fuentes masivas
N9.81-A6 (parcial: workflow `volcados.yml` existe y construyó `volcado-mb-20261219`), A20/N9.105-3/N9.106-A3 (volcado Discogs 609 MB: **la misma tarea ×3**), A13 (DuckDB), E6 (zstd), N9.106-A1/A2/A13, N9.103-7.2. **Cubiertas por N9.105-3** las otras dos de Discogs. Ninguna es necesaria para cerrar una carga validada; sí lo es que el índice exista **antes** de empezar (N9.103-1.11, §3).

### G4. Fuentes (leer, apagar, REST, robots) — 127 tareas `N9.81-F*` + N0.27, N0.30, N9.95
- **V** (código): lector `wp_rest` (F1-10 ≡ F2-03), folkandtumble apagada (F3-01), `Crawl-delay` en `http.py` (F2-01), louder corta páginas repetidas (F1-01), 404 de años en caché (F3-12), `F3-10`, `F3-13/14`.
- **Duplicados a fusionar sin descartar**: F1-06 ≡ F2-01 (Crawl-delay; **F1-06 está «pendiente» y ya existe**); F1-25 ≡ F2-04 ≡ F3-11 (≡ E1); F1-10 ≡ F2-03; F1-21 ≡ F1-16 (americanahighways, url + REST); F1-22 ≡ F1-11; F1-20 ≡ F1-15; F1-18 ≡ F1-14; F1-36 ≡ F2-30 ≡ N9.81-A22 ≡ F1-43 (alarmas de frescura/caída: A22 **V** código, `frescura_fuente` ya en `validar` y **falla hoy**); F1-47 ≡ F2-29 ≡ F3-24 (robots semanal; `robots_por_fuente` ya falla); F1-46 ≡ F2-21 (términos de uso; falta `data/revision_terminos.csv`, falla `terminos_de_uso_revisados`); F3-05 ≡ F3-47 (yearendlists no releer); F3-19 ≡ F3-15; F1-26 ≡ F1-31 (no releer si no cambió).
- **Trabajo que cambia datos**: F1-09 (whiskeyriff), F3-03/F3-04/F3-05/F3-06/F3-07/F3-08 (yearendlists; es la fuente de las listas de fin de año), F2-24 (Bandcamp Daily hasta ene-2025), F2-11/12/13 (tiendas Shopify), F2-17/20 (LoBF y AMG), F1-13/16 (REST), F3-22 (paste).
- Cierre honesto: casi ninguna se puede cerrar sin carga real; las que están «hecha en código» deben cerrarse con **el registro del 20-dic** (aportación por fuente en `metricas_carga.json`) — ver hueco N9.142.
- Reseñas: N0.27, N0.30, N9.103-3.9, 3.10, N9.106-A7/A8/A9: ver G6.

### G5. Calidad de la clasificación
| ids | real |
|---|---|
| N9.102-2.1, 2.2, 2.3, 2.5 | **ya existen** (arquitectura §9 «Hecho el 13-dic» + `tests/test_clasificacion_politica.py`; evidencia y `motivo_sin_subgenero` en `clasificar.py`); siguen «pendiente» |
| N9.102-2.12, N9.103-4.12 | **ya existe**: `scraper/llm.py` y `migrar_taxonomia.py` ya no están; `mapear.py` dice «Sin ninguna API de pago». Falta solo cerrar con Pruebas en verde |
| N9.103-4.2/4.3/4.5/4.6/4.1/4.8/4.9/4.10 | en_curso/hechas según §0 bis; la muestra ciega tiene 278 filas revisadas |
| **Muestra y modelo**: N0.26 ≡ N9.102-2.6 ≡ N9.103-4.14 ≡ N9.105-5 (modelo «evidencias»); C3 ≡ N9.102-2.7 ≡ N9.103-4.2 ≡ N9.105-1 (muestra ampliada); C5 ≡ N9.102-2.5 (política a yaml: V); C1/C2/N0.10/N9.105-7/N9.102-2.1 (sin subgénero) | **Cifra real**: 71,2 % «exactamente bien» (198/278) vs 85 % mínimo; por familia: blues 96 %, country 90 %, metal 89 %, **folk 42 %, indiepop 49 %, hardrock 53 %, punkgarage 54 %, rock 41 %** (`metricas_acierto`). Doc y tareas citan 78,2 %, 81 % y 84,9 % (cifras de 13-dic, otra muestra); las de hoy son más bajas |
| N9.105-1…8 | estudio del estado del arte: juez LLM en la Action (N9.105-4), calibración (-6), híbrido (-5). 105-8 (cerrar audio) es solo texto |
| N9.107 | discos en alfabeto no latino (474) descartados: código **V** (`9187cf8ab`), falta comprobar en carga; vigilar `sin_reediciones` (falla) |

Orden: 4.2 muestra ciega (ya) → 105-2 métricas (ya parcialmente en `validar`) → C2/N0.10 diagnóstico de sin subgénero → 105-4/105-5 juez/híbrido → 4.14. **No cambiar reglas de clasificación mientras corre la carga** (cambian `version_reglas` y obligan a re-clasificar).

### G6. Reseñas
N0.27, N0.30 (parcial: `busqueda_inversa` **V**), N9.103-3.1…3.14, N9.102-2.8/2.9/2.10, N9.106-A4/A7/A8/A9, N9.81-B-C1…C4, B-I1…I6, N9.81-F2-14/16/17/20.
- Duplicados: N9.102-2.8 ≡ N9.103-3.11 (una sola cifra de cobertura); N9.102-2.9 ≡ N9.103-3.8 (qué medio ganaría más; `medios_rendimiento.py` **V** existe); N9.102-2.10 **anulada por** N9.103-3.12 (los «918 agregadores» eran 15; 3.12 está «pendiente» y es solo hacer la anulación); N9.103-3.2 y 3.3: **V** (nota_10, medios.yaml) pero siguen en_curso por la «ruta antigua scraper/criticas.py» (nota).
- **Cobertura real hoy 34,7 %** (6.178 de 17.828; con 3+ reseñas 6,0 %), **no** 44,1 % (N9.102-2.8) ni 45,0 % (N9.103-3.11): bajó porque la carga de 14-dic subió de 13.013 a 17.281–18.091 discos. El objetivo «≥ 55 %» es de otra escala. `N0.24` (umbral con medida) es lo que lo cubre.
- Lectores de Pitchfork/Consequence: escritos (relevo), «comprobar con datos reales» (N9.103-3.9).

### G7. Almacén / persistencia
Cuatro listas que son **una sola**: N9.101 ≡ N9.102-P1…P12 ≡ N9.102-1b…1h ≡ N9.106-B1…B11 ≡ las sub-tareas de «tablas» (N9.103-1.4, 1.8, 2.8, 2.15, 3.5, 5.4, 5.13).
| fase de la migración | real |
|---|---|
| P1 medidas, P2 `almacen.py` (≡ 1b), P3 cachés HTTP y MB al almacén (≡ 1c, 1d), P4 candidatos/discos/descartados con doble escritura | **V**: `almacen.py` 804 líneas con migraciones 1–4, `cache_almacen.py`, `datos_io.py`; `musicbrainz.py` y `http.py` lo usan. Marcadas «pendiente» (apuntada hecha pero pendiente) |
| N9.106-B1 (STRICT), B3 (VACUUM INTO + integrity_check), B4 (regresión), B9 (idempotencia), B10, B11 | **V** en `almacen.py` (rama a802 **sí unida**: commit `95c1e9e09` es ancestro). Falta «probar en humo» y que algo **las llame**: no hay llamada a `comprobar_regresion`/`instantanea` desde `pipeline.py` |
| P5 (artistas, informe, web leen el almacén), P6, P7 (Releases `almacen-ultimo`, B2), P8, P9, P10 | **NO hechas**. `data/almacen_datos.db` (76 MB) **no va a git** (`FUERA_DE_GIT`): vive solo en la caché de Actions — de ahí N9.108 |
| N9.108 | consecuencia directa: si se pierde la caché, se pierde el almacén. B2 (Releases) es el seguro |
Orden: **no migrar durante la carga** (cambia dónde leen las fases). Después: B2 (Releases como copia de seguridad) → N9.108 → P5/P6 → P7 → P8/P9 → P10.

### G8. Ficheros grandes (límite 100 MB de GitHub)
- `candidatos.json` (52 MB) → ya troceado `data/candidatos/AAAA-MM.jsonl.gz` (**V** `candidatos_io.py`); la nota de A12 «falta JSONL.gz» está **desfasada**.
- **No cubiertos por ninguna tarea**: `data/discos.json` **68,2 MiB** (crece ~4 MiB por cada 1.000 discos; llegará a 100 con ~26.000 discos), `data/novedades.db` 66,4 MiB (BD antigua que sigue en git), `data/cache/musicbrainz.json` 25 MiB, `etiquetas_extra.json` 23 MiB. `N9.102-P10` los quita al final (lejos). `tamano_ficheros` ya falla (136 %). → hueco **N9.135**.
- A12 (en_curso), A13, E6, N9.106-B8/B10, N9.102-1h.

### G9. CI y workflows
D.3.1 ≡ D.7.3-1 ≡ A19 (regenerar web en publicar: sin carga); D.7.3-2 (`--excluir`: sin carga); D.5.1, D.5.3, D.5.4 ≡ D.7.1-5, D.7.1-6 ≡ A14 ≡ D.7.6-1 (permisos/seguridad; D.7.6-1 **V**), D.7.1-7, D.7.2-1/2 (universo.yml), D.7.3-3, D.7.4-1/2, D.7.5-1/2/3, A16, A17 (**NO**: no hay `actionlint` en ningún workflow ni prueba), N9.103-7.7, 7.8, 7.9, 7.13, E9, N9.126 (carga parcial no corre web.mjs: **V-reg**, `c.log` «Carga parcial: la web aún no se ha construido»), N9.79.
- Duplicados: A14 ≡ D.7.1-6 ≡ N9.103-... (permisos); D.5.4 ≡ D.7.1-5 (navegador solo si cambian datos); D.7.5-2 ≡ N9.103-7.8 (reutilizar Pruebas).
- **Riesgo estructural no apuntado**: la carga trae «el código de main» en **cada** reanudación (`ramas sincronizar`) y se relanza con `--ref main`. Si algo se fusiona a `main` mientras corre (hoy se fusionaron PR 154–158), una reanudación usa **otra versión del código** que la anterior. → hueco **N9.137**.

### G10. Vigilancia y métricas
N9.81-A7 (**V**: `metricas_carga.json`), A22, N9.103-1.1 (en_curso, nota 20-dic: falta estado por intento), N9.103-1.6 (aportación por fuente), N9.103-7.1 (vigilante: **V** `vigilante.yml`, cron 07:23), N9.103-7.3/7.4 (severidad `bloquea/vigila/info`: **V** en `validar`), N9.103-7.10/7.11, N9.99, N9.106-A5/A11/A12/A13, B4/B6/B7/B8/B10, N9.81-E12, F2-22, F1-30, F1-37, F3-46, N9.129 (auditoría de «hechas en código»). Orden: N9.103-1.1 (por intento) → N9.128 → A5-medida → E1.

### G11. Resto de datos (artistas, créditos, referencia, web de datos)
N9.103-5.1…5.14 (artistas: ver G2; 5.2 `parecidos_artistas.json` **V**, 5.6, 5.8 **V** `wikidata_artistas.py`, 5.10, 5.13 **V** `exportar_artistas`), N9.100 y N9.103-2.5 (créditos: 0 de 16.128), N9.92, N9.40, N0.7, N0.14, N0.24, N0.19, N0.20 (cobertura universo ≥ 80 %: **no medido** hoy), N3.3, N3.4, N0.32 (backlog «resto» ≡ lo que ya tiene id propio).
`N0.32` es un cajón de sastre: **cubierta por** C-T-*, N9.106-A*, N9.81-E*.

---
## 2. Contradicciones (documentos ↔ código ↔ tareas ↔ registros)

1. **`docs/relevo.md` dice «la huella/pausa del pipeline se unieron a la rama de trabajo (6e947bc8c)». Falso**: ese commit solo toca `data/peticiones.yaml`; `worktree-agent-a82d62c92fe758baa` (huella de entradas, intentos, `ejecutar_fase`, prueba de recorrido) **no es ancestro** de HEAD; no existe `ejecutar_fase` ni `tests/test_pipeline_recorrido.py`. En cambio `arquitectura.md §0 bis` dice que la rama del **almacén** (a802…) está «sin unir», y **sí lo está** (`95c1e9e09`). Cada documento se equivoca en una de las dos.
2. **Estimación de tiempo restante**: `arquitectura.md N9.128-M §6` dice «falta **1** ejecución (≈115 min; resto de `artistas` ≤ 60 min)». El registro lo desmiente: la ejecución 3 gastó **320 min solo en `artistas`** y llegó a 7.300/12.501. Ese cálculo suponía que `artistas` ya llevaba 57 min de «paso silencioso»; en realidad el paso es el bucle de fichas y la reanudación lo recorre desde 0.
3. **`N9.128` (`valida`: «≥ 0,8 consultas/s»)** frente a su propia sección N9.128-M («el ritmo de intentos ya está al 96 % del tope, subirlo no es posible; hay que medir finales buenos/s»): la propia §5 pide reformular el `valida` y la tarea sigue con el texto viejo.
4. **N9.128-M §7(3)** «paso de `artistas` sin líneas de avance»: la ejecución 3 sí imprime `N/12501 · M consultas` cada 100 fichas (hecho; el doc está desfasado). También cita `artistas` en `estado_pipeline.json` de la 2.ª «≈ 880 intentos deducidos»: sin comprobar.
5. **Notas «hecha en código» falsas** (N9.129 ya las lista; confirmo con código): A3 y B-E5 para `enriquecer` (sin `registrar`), A8/D.2.1 (`portadas.py` usa `urlopen`; `artistas.py` ya no), A17 (sin actionlint), A12 (la nota dice que falta JSONL.gz y ya está), A16 (solo `parcial`). N9.129 está **pendiente**, así que nadie las ha corregido todavía.
6. **Tareas «pendiente» que ya están en código**: A5, F1-06, N9.102-2.1/2.2/2.3/2.5, N9.102-2.12 y N9.103-4.12 (llm.py borrado), N9.102-P1…P4 y 1b/1c/1d (almacén). Ambos sentidos distorsionan «% hecho».
7. **Cifras de calidad con tres versiones**: muestra 78,2 % (N9.102-2.6), 81,0 %/84,9 % (N0.26, arquitectura §9), 71,2 % (validación de hoy, 278 filas); `metricas_acierto` da 90,8 % «principal» sobre 229. Son medidas distintas (set exacto frente a subgénero principal) pero ninguna doc lo aclara. Igual con reseñas: 44,1 → 45,0 → **34,7 %**.
8. **`progreso.md`** conserva «Horizonte honesto: sábado 12-dic» y «las pruebas pasan y la puerta de publicación está abierta» (5-dic); hoy es 21-dic y la puerta está cerrada por 6 requisitos. `estado.md` empieza con N9.81 «en curso» (13 puntos) sin fecha cerrada. (`progreso.md` es «diario»; esto es texto histórico, no estado.)
9. **N9.104** (`progreso.md`): «~3.400 discos = unas 7 ejecuciones» de `portadas` (cap 500); N9.128-M supone `portadas ≤ 20 min` en 1 ejecución. Una de las dos es falsa; con `propias_max_por_ejecucion: 500` manda la primera → **no medido** cuántas portadas faltan hoy.
10. **N9.133 vs N9.128-M**: N9.133 dice «se hace en cuanto pare la carga en marcha», pero la carga **no para sola**: se relanza hasta 4 veces. Tocar código de `artistas` exige esperar a que acabe `artistas` o aceptar que cada relanzado coja el código nuevo de `main` (ver §1-G9).
11. **El volcado de MB**: en la ejecución 1 no se encontró la caché `volcado-mb-` y en la 2 sí (ya existía desde el 19-dic). N9.103-1.11 la da por «comprobar»; el registro prueba que **depende de la ejecución** y la doc no lo explica.
12. **Validación**: `peticiones_registradas` falla («172 peticiones de 379 mensajes»), pero CLAUDE.md regla 6 dice que cada mensaje se apunta; el contador de mensajes del repositorio ya va por 385 (último commit). `web_publicada`: 17.188 en la web vs 18.091 datos (la web no se ha regenerado tras la carga parcial: es esperado, no un fallo del código).
13. `N9.81-A6` apuntada «hecha total o parcial»: el workflow y el índice existen; **no** hay medida de coincidencia ≥ 98 % (la condición de su `valida`).

---
## 3. Camino crítico para UNA carga completa validada y publicada

**Dónde estamos**: ejecuciones 1-3 hechas; la 4 está haciendo `artistas`. Quedan: resto de `artistas`, `informe`, `portadas`, `web`, `referencias`, `validar`, `auditoria`, publicación.

| Paso | Qué | Horas | Fuente de la cifra |
|---|---|---|---|
| 0 | Reanudación (preparación + restaurar 796 MB) | 0,03 h por ejecución | medido (77–97 s) |
| 1 | `artistas` (resto del bucle de fichas, 3.800–5.200 fichas) | **1,5 a 7 h** (central ~3–4 h = 1 ejecución de 320 min casi completa) | **estimado**: ritmo medido 11–83 fichas/min (§0); no medido para las que faltan. +29 min de trabajo repetido por reanudación (N9.133) |
| 2 | `informe` | **no medido** (módulo de 325 líneas, sin dato en estado) | — |
| 3 | `portadas` | **no medido** (13-dic 4.645 s primera vez; 92–170 s con caché en las del 20-dic; tope 500 propias por ejecución) | N9.128-M, N9.104 |
| 4 | `web` | segundos (6–15 s según D.3) — pero la prueba de la web en navegador tarda 6–8 min | arquitectura D.3/D.5 |
| 5 | `referencias` | 34 min (13-dic; **no medido** después) | arquitectura |
| 6 | `validar` + navegador + `auditoria` | 6–8 min | arquitectura D.5 |
| 7 | Publicación de datos (`publicar.yml`) | **no medido** | — |
| 8 | Si la puerta de `publicar-rama` ha de dejar entrar código a `main` | ~5 min de Pruebas + puerta | CLAUDE.md regla 10 |
| **Total restante** | pasos 1–7 | **≈ 3 a 9 h** → **1–2 ejecuciones más de 320 min** (no 1 como dice N9.128-M §6). Si `artistas` acaba en la ejecución 4 (320 min) y la 5 hace `informe→validar`: **~6 h de reloj**; peor caso ≈ 11 h | estimación, **no medida** salvo donde se dice |

**Qué tiene que ser verdad para que `validar --puerta` abra** (según la validación de hoy): C1 (web regenerada con todas las páginas), J4 (país ≥ 80 %: hoy 77,6; subirá con las fichas que faltan pero **no está garantizado**), J6 (`calidad_artistas`: 17 artistas con exactamente 100 filas sin `truncada`, `max_semana_pct` 40,6 % de fichas sin repartir fecha), R42 (fama ≥ 95 %: hoy 94,4; ejemplos con nombres «Adam Majdecki‐Janicki» que llevan guion Unicode: posible duplicado de nombre → hueco N9.141), L3/L5 (quitar 2 textos sin usar: cambio de `site/i18n`, no de fases). Es decir: **la carga completa no basta; J4/J6/R42 pueden seguir en rojo** y la única forma de saberlo es acabar `artistas`.

**Secuencia mínima (sin tareas nuevas de fondo)**
1. Dejar correr la ejecución 4 y las siguientes **sin tocar `main`** (ver G9). Medir con las líneas `N/12501`.
2. Cuando `artistas` pase de 12.501: leer `data/validacion.json` (la ejecución ya valida) y ver `J4`, `J6`, `R42`.
3. Arreglar L3/L5 (2 textos): tarea web, se puede hacer en cualquier momento **sin tocar fases**, pero hay que fusionarla a `main` → ver paralelización.
4. Con la carga terminada y la web regenerada: `python -m scraper.validar --puerta` → publicar.

**Paralelizable ahora (no toca código de fases ni `main`)**: análisis y documentos; escribir pruebas nuevas sin fusionar; N9.142 (cerrar con evidencia las «hecha en código» usando los registros); preparar N9.133/N9.103-7.5/7.6 en rama aparte (a82 está hecha); medir en local con el código de la rama; N9.129 (auditoría de notas, solo `tareas.yaml`/docs); estudios N9.105/N9.106 (texto); tareas web que no usan datos de fases (N9.114–N9.124) **mientras no se fusionen a `main` antes de que acabe la carga**.

**Tocan código de fases y NO deben hacerse mientras la carga corra** (cada reanudación coge `main`): N9.133, N9.128, N9.131, N9.132, N9.134, N9.103-1.1, N9.103-5.x, todas las `N9.81-B-*`, `C-T-*`, `F*` (lectores/`fuentes.yaml`: cambian lo que lee `recoger` y su `huella` de lecturas), N9.103-4.x/N9.105 (cambian `version_reglas` → obliga a re-clasificar), N9.102-P5…P10, N9.103-7.5/7.6/7.12 (pipeline), `semanal.yml`.

**Antes de la próxima carga larga** (recomendación): (a) unir a82 (pipeline: huella, intentos, prueba de recorrido) y N9.133; (b) pasar `humo` (workflow de 40 min con todas las fases y parada por tiempo) **con ese mismo SHA**; (c) fijar el SHA del código en el estado de la carga (N9.137); (d) medir MusicBrainz por intento (N9.103-1.1/N9.128) para saber si 1 h o 4 h; (e) comprobar que `discos.json` < 50 MiB o troceado (N9.135).

---
## 4. Huecos: NO están en `tareas.yaml` y deberían

| id propuesto | qué | `valida` (concreto) |
|---|---|---|
| **N9.135** | `discos.json` (68,2 MiB) y `novedades.db` (66,4 MiB) están por encima del aviso de 50 MiB y a 30 MiB del bloqueo de 100 MiB de GitHub. Trocear `discos.json` (por mes, `.jsonl.gz` como candidatos) y sacar `novedades.db` de git (BD antigua, ver `FUERA_DE_GIT`) | `python -m scraper.validar`: `tamano_ficheros` en ok (ningún fichero de git > 47,5 MiB); prueba con 40.000 discos sintéticos: el mayor trozo < 10 MiB; la web publicada sale idéntica (md5 de `site/data`) |
| **N9.137** | Fijar el código de la carga: guardar en `estado_pipeline.json` el SHA de `main` con que empezó y que cada reanudación use ese SHA (o aborte con aviso si `main` cambió en `scraper/`); evitar mezclar versiones entre ejecuciones | `tests/test_workflow.py`/`test_pipeline`: una reanudación con `main` distinto usa el SHA del estado o falla con motivo; registro de la 4.ª ejecución muestra el SHA |
| **N9.138** | Hacer que `ejecucion_sin_parar` y «carga terminada» **bloqueen** la publicación de datos: hoy es un aviso (`ejecucion_sin_parar` en aviso) y la web puede publicarse con una carga a medias | `validar --puerta` cerrada si `estado_pipeline.json.terminada` es falso en modo carga completa; prueba con estado parcial |
| **N9.139** | Estimar horas restantes automáticamente en `docs/estado.md` (historial por fase y ritmo del bucle de artistas) en vez de deducirlas a mano, y avisar si la estimación supera 2 ejecuciones | `docs/estado.md` muestra «horas restantes (medidas/no medidas)»; prueba con un historial de ejemplo (usa D.7.1-8) |
| **N9.140** | Recalibrar los mínimos de `resenas_cobertura` (50 %), `muestra_de_referencia` (85 %) y `fama_cobertura` (95 %) con la medida actual y apuntar por qué (hoy 34,7 %, 71,2 %, 94,4 %), para que la puerta distinga «dato malo» de «umbral de otra escala» | cada umbral en `data/config.yaml` con fecha y medida en comentario; prueba que lo exige |
| **N9.141** | Normalizar guiones Unicode (U+2010 «‐», U+2011, U+2013) y espacios raros en `util.clave_nombre` para evitar artistas duplicados («Adam Majdecki‐Janicki» / «Adam Majdecki Janicki»); **por comprobar** que es la causa de los ejemplos de `fama_cobertura` | `util.clave_nombre('A‐B') == clave_nombre('A-B')`; `fama_cobertura` ≥ 95 % tras la carga |
| **N9.142** | Cerrar con evidencia las 148 «en_curso» «hecha en código» usando los registros de las ejecuciones del 20-dic (las que se vean en `lg/*.log` y `metricas_carga.json`: A1, A3-A5, A7, R1, R3…); N9.129 solo cubre 97 | cada tarea cerrada lleva `evidencia:` (run id y línea de registro); `tests/test_tareas.py` falla si una `hecha` no la lleva |
| **N9.143** | Explicar y arreglar la caché `volcado-mb-` no encontrada en la ejecución 1 (cache scope/refs) y hacer que `recoger` falle o espere si falta el índice en una completa | prueba de workflow: falta el índice ⇒ el paso falla/avisa; registro: «Cache restored from key: volcado-mb-…» en la 1.ª ejecución de la próxima carga |
| **N9.144** | Comprobar en el estado que `enriquecer` y `artistas` tienen vaciadores registrados (`punto_control.registrar`) y que el registro lo cuente («N de M vaciados» ya sale) | prueba: con SIGTERM a mitad de `enriquecer`, `etiquetas_extra.json` conserva lo hecho; `artistas` conserva sus fichas hechas |
| **N9.145** | Unir la rama a82 (pipeline: huella/`ejecutar_fase`/prueba de recorrido) o decir que no se hace; corregir relevo/arquitectura §0 bis | `git merge-base --is-ancestor` verdadero y `tests/test_pipeline_recorrido.py` en `main`; el relevo y §0 bis coinciden con el repositorio |
| **N9.146** | Medir cuántas portadas propias faltan y cuántas ejecuciones necesita `portadas` (cap 500/ejecución) para llegar al requisito de portadas locales | número en `docs/estado.md`; validar `portadas_locales` ≥ 99 % de los que tienen portada tras N ejecuciones |

Nota sobre las que **no** añado porque ya existen: reanudar `artistas` por subpasos (N9.133), usar el volcado en `artistas` (N9.134), lectura incremental (N9.131), medida por intento de MusicBrainz (N9.103-1.1/N9.128), caché de candidatos para ejecuciones sueltas (N9.108).

**Límites de este análisis**: no he ejecutado `validar` (escribe ficheros) ni abierto GitHub; las cifras de hoy salen de `datos` (04:57), de los 3 registros y del código local. Las horas de `informe`, `portadas`, publicación y el resto de `artistas` son estimaciones o «no medido».
