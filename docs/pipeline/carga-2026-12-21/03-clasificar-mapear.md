# Análisis 03 — fases `clasificar`, `mapear`, `clasificar_2` y taxonomía

(Solo lectura. Todo lo marcado «medido» lo he ejecutado o leído de los logs de la carga del 20-21 dic; lo que no, dice «no medido».
Mis pruebas de simulación están en `/tmp/claude-0/s/053082893942/scratchpad/sim1.py` … `sim5.py`; no tocan el repositorio.)

## 1. Qué hace hoy cada paso (fichero:línea)

**Orden** (`scraper/pipeline.py:41-48`): `clasificar` → `mapear` → `clasificar_2`. `clasificar` y `clasificar_2` son el mismo módulo (`scraper/clasificar.py`).
Si una fase falla (código ≠ 0) la carga se para (`pipeline.py` ~l. 470-480); solo `informe`, `referencias` y `auditoria` son «no críticas» (`data/config.yaml:416`). `mapear` y `clasificar` SÍ son críticas.

### `clasificar` (`scraper/clasificar.py`, `main` l. 519-672)
1. l. 520-526: cuenta filas del almacén. Si no hay candidatos pero sí discos → `depurar_guardados` (l. 482) y sale (es el caso N9.108).
2. l. 527-548: carga taxonomía, política (`data/clasificacion.yaml`), mapeo; `completar_mapeo` rellena tipo/familia/confianza.
3. l. 551-562: `version_reglas` (hash taxonomía + mapeo + política, l. 452) y `_huella_entradas` (l. 471). Si la huella no cambió → «Clasificación sin cambios» y no hace nada (`--forzar` lo evita). **Esto ya hace «saltar clasificar_2 si el mapeo no cambió» (T-D2).**
4. l. 568-590: consolidación (`consolidar.unir_duplicados`, `ampliaciones`, `motivo_no_nuevo`), descarte por alfabeto no latino.
5. l. 596-632: por disco `procesar`: revisado a mano → fuera de ventana → «no es un disco» → artista genérico → `clasificar_disco` → `aplicar`. **Está envuelto en `try/except` (l. 630-637)**: un disco dañado se aparta como «clasificación: registro dañado».
6. Las 3 capas: `interpretar` (l. 264-325: etiquetas → puntos por subgénero con pesos por origen, alias, genéricas, mapeo, regla «sin palabra de género» al momento, descripciones, alias amplios), `decidir` (l. 328-366: géneros ajenos → nada; corta por `apoyo_minimo_relativo` 0,5 y `max_subgeneros` 4; frontera), `aplicar` (l. 398-425: familias, descarte Deezer EP/single, exigencias de las fuentes mixtas).
7. l. 639-672: escribe etiquetas desconocidas como `pendiente` en el mapeo, `disco`/`descartado` al almacén, `estado_fuentes.json` (`version_reglas`, huella, `cambian_subgenero_segunda_pasada`, `acierto` de la muestra, historial de pasadas).

### `mapear` (`scraper/mapear.py`, `main` l. 292-377)
1. Reabre filas del LLM con confianza < 0,6 y los «ninguno» de Wikidata de más de 180 días (máx. 200) (l. 301-307; funciones l. 215-241).
2. **l. 308-309: `pend = sorted(...)[:maximo]` con `maximo=1000` → el tope se aplica ANTES de las reglas gratuitas** (ver bug B2).
3. Regla «sin palabra de género» (l. 319-345): hoy se calcula al momento y solo limpia filas viejas del CSV.
4. Regla de palabras `por_palabras` (l. 164-178): alias de la taxonomía como palabras enteras.
5. Wikidata (l. 358-372): `wbsearchentities` + `wbgetentities`, sube por «subclase de» hasta 3 niveles buscando un alias de la taxonomía (`resolver`, l. 78-125). Guarda cada 50.
6. `completar_mapeo` y guarda (l. 373-377). Ya no hay LLM de pago en el módulo (N9.103-4.12 hecha); el LLM del plan Pro entra por el workflow `semanal.yml:145-190` (`etiquetas_llm exportar/aplicar`).

### Taxonomía y política
- `data/taxonomia.yaml`: 9 familias, 54 subgéneros (medido), alias, genéricas, `generos_ajenos` (l. 17-19), `alias_amplios` (l. 24-30), `palabras_de_genero` (l. 39-46).
- `data/clasificacion.yaml`: pesos por origen, `max_subgeneros: 4`, `apoyo_minimo_relativo: 0.5`, `ajenos_ratio 1.5`, `ajenos_min 4`, mapeo/confianza. `modelo: evidencias` lanza `NotImplementedError` a propósito (`clasificar.py:51`).
- `scraper/etiquetas_llm.py`: exportar/aplicar respuestas del LLM validando ids contra la taxonomía (nunca crea subgéneros).
- `scraper/simular_taxonomia.py` + `docs/taxonomia-propuesta.md`: **obsoletos** (propuesta aprobada el 5-dic y aplicada; el .md habla de 3.980 discos y 156 subgéneros). Solo se conserva porque `validar.py:364` importa `_subgeneros_actuales` (tarea 4.12 pide moverla).
- `scraper/clasificacion_metricas.py` (principal, F1 jerárquica, abstención): **ya está enganchado** en `validar.py` (`acierto_jerarquico`, l. ~480-495) aunque `docs/fuentes-y-generos.md` §9 dice que falta.

## 2. Tiempo (medido en logs 20-21 dic; `lg/b.log` líneas 1552-1576)

| Fase | Inicio → fin | Duración |
|---|---|---|
| clasificar | 21:29:33 → 21:30:03 | **30 s** (3 s leer, 9 s consolidar, ~11 s clasificar, ~10 s subir a git) |
| mapear | 21:30:03 → 21:45:34 | **15 min 31 s**: reglas 4 s; Wikidata 270 etiquetas en ~14,5 min = **3,2-3,5 s/etiqueta** (50 cada ~2,9 min) |
| clasificar_2 | 21:45:34 → 21:46:05 | **31 s** (58 discos cambian de subgénero) |

- Las tres fases suman **~16,5 min**. No son el cuello de botella: `recoger` 18:12→20:41 (2 h 29), `enriquecer` 20:41→21:24 (43 min), `artistas` 21:46→… (parcial a las 23:32 y sigue hasta ~04:57 en `c.log`). Eso no es mío.
- En el log b `clasificar` trabajó con 22.890 candidatos y 18.082 discos; quedaron «con subgénero: 16.799» y tras mapear 16.808 de 18.091 → **7,1 % sin subgénero** (el objetivo de «< 8 %» de N9.81-C-T-C2 / N9.105-7 / N0.10 ya se cumple en esa carga; no está comprobado en `validar`).
- Reclasificar TODO en local (mis simulaciones, 17.281 discos del almacén): **3,7 s** (+3,5 s de carga). Pruebas de clasificar/mapear/métricas (`pytest` de 9 ficheros, 103 pruebas): **2,6 s**.
- El tiempo de `mapear` «6-10 s por etiqueta» de `docs/arquitectura.md` N9.81-C es sobreestimado: real 3,2-3,5 s.

## 3. Bugs y riesgos reales

**B1 — C1 está a medias (N9.81-C-T-C1 figura «pendiente»).** El `try/except` por disco existe (`clasificar.py:630-637`) y hay prueba (`tests/test_clasificar.py:268-279`, con `deezer=5`, no con «disco sin fecha»). Falta: (a) contador junto a «Discos: …»; (b) comprobación en `validar.py` que cuente «registro dañado» (grep: no existe); (c) **lo que queda FUERA del try puede parar toda la fase**: el bucle de consolidación (l. 576-587: `d['artista']`, `d['fecha']`, `fraccion_no_latina(f"{d['artista']}…")`), `tax.ignorar.add(normalizar(d.get("artista")))`, `unir_duplicados`/`ampliaciones` de `consolidar.py` (varios `discos[j]['titulo']`, `['fecha']`). Un candidato sin `artista`/`fecha` y con motivo de descarte tumba la fase y, como `clasificar` es crítica, **toda la carga**. Hoy sin medir con qué frecuencia ocurre (los candidatos salen de `recoger`, que ya tiene contrato de claves).

**B2 — `mapear` deja 392 etiquetas pendientes por diseño torcido.** `--max=1000` recorta la lista ANTES de quitar las 638 de «regla» y las 92 de «palabras» (log: «1392 pendientes» → «270 a Wikidata» → «pendientes: 392»). `clasificar_2` corre con esas 392 sin resolver y los discos que dependen de ellas esperan a otra carga. Arreglo: aplicar el tope solo al paso de Wikidata (las reglas son gratis).

**B3 — `mapear` sin protección por etiqueta.** `resolver` (l. 78) no tiene `try/except`: una respuesta de Wikidata con forma inesperada (`c["id"]` KeyError), o `Prohibido` (robots; `Wikidata._json` solo captura `Bloqueado` y `ConnectionError`, l. 41), devuelve código ≠ 0 y **para la carga**. Mismo tipo de riesgo que C1. Además, si Wikidata falla tras haber respondido alguna vez, el bucle sigue contando fallos hasta agotar la lista (el corte «5 fallos» solo vale con `hechas == 0`, l. 364).

**B4 — Wikidata mete errores y nadie los mide.** Las 181 filas de origen `wikidata` con subgénero no tienen confianza (columna vacía, `clasificacion.yaml` «sin medir»). Revisé las 45 más frecuentes: errores claros ≈ 10-12 (≈ 25 %) aparte de vaporwave: `mathcore → grindcore` (19 discos; **provoca 4 de los 85 fallos de la muestra ciega**), `horror metal → punk`, `jazz metal → punk`, `gabberpop/j-core/speedcore/raggacore → hardcore` (gabber no es hardcore punk), `speed garage → garage-rock`, `stoner punk → doom-metal|stoner-rock`, `pirate metal → heavy|symphonic|thrash`, `Skiffle`/`darkfolk → contemporary-folk`, `noise punk → experimental-rock`. Causa: `subgeneros_de` acepta cualquier antepasado hasta 3 niveles (`mapear.py:94-100, 110-123`), y cualquier etiqueta de Wikidata cuyo alias coincida. Los «útiles» eran 163 de 1.267 (tarea M6, sin cerrar).

**B5 — Paso LLM al final del workflow repite todo lo de después.** `semanal.yml:145-190`: el LLM se pregunta solo si la carga terminó `ok`, y luego `python -m scraper.pipeline --desde=clasificar_2 --git` reejecuta `clasificar_2 → artistas → informe → web → validar…` (artistas son horas). Debe ir tras `mapear` y antes de `clasificar_2`. Sin medir si el secreto `CLAUDE_CODE_OAUTH_TOKEN` existe (en el log solo se ve `LASTFM_KEY` vacío).

**B6 — N9.108** (ejecución de una sola fase falla sin caché de candidatos): sigue pendiente. Impacta directamente lo que quieres («tocar clasificación y repetir solo clasificar»). Con el almacén local (`data/almacen_datos.db`, 17.908 candidatos) sí funciona en mi simulación; en Actions depende de la caché.

**B7 — Contradicciones en docs.** `taxonomia.yaml:21` dice «R&B y vaporwave VUELVEN (decisión del usuario)» mientras `N9.103-4.6` dice «vaporwave no es synthwave» y `N9.103-4.1` quiere quitar R&B. Las dos cosas son decisiones del usuario: no las toco, pero las tareas se contradicen entre sí y con la prueba `test_clasificar.py:282`.

## 4. Tareas: cubren, duplicadas, contradictorias, faltan

Hay 44 tareas de estas fases sin cerrar (38 `pendiente`, 6 `en_curso`). **Muchas ya están hechas en el código y solo falta cerrarlas** (regla del repo: Pruebas en verde + web publicada, `scraper.verificacion`):
- Código existe: **C4** (`version_reglas`, l. 452; aviso en `validar.py:793`), **C5** (pesos/40/troceo/desempate → `clasificacion.yaml`), **D1** (`cambian_subgenero_segunda_pasada`), **D2** (huella → «sin cambios»), **M3** (`reabrir_ninguno_wikidata`), **2.1/2.2** (`completar_mapeo`), **2.3** (`evidencia`, `motivo_sin_subgenero`), **2.5** (política), **4.7** (regla al momento), **4.8** (`--propuestas`), **4.9** (historial), **4.10** (`MOTIVO_SIN_DATOS`), **4.12 y 2.12** (`llm.py` y `migrar_taxonomia.py` ya no existen; falta mover `_subgeneros_actuales`), **4.13** (capas), **N9.105-2** (métricas en `validar`), **4.2** (330 filas, `muestra_ciega_cobertura` en «ok»), **M4** (obsoleta: ya no existe `MapeadorLLM`).
- **Duplicadas**: sin subgénero < 8 % → N0.10, C2, N9.105-7 (y ya se cumple, 7,1 %). Muestra de referencia → C3, N9.102-2.7, N9.103-4.2, N9.105-1 (la muestra ciega de 330 existe; N9.105-1 pide otra de 300 más). Modelo «evidencias/híbrido» → N9.102-2.6, N9.103-4.14, N9.105-5. Borrar llm.py → 2.12 y 4.12. Acierto del LLM → 4.15 y N9.105-6.
- **Contradictorias**: ver B7; N0.26 («muestra ≥ 85 %», 84,9 %) y N9.103-4.2 hablan de umbrales con medidas distintas (laxa vs. exacta, ver §5).
- **Faltan**: (a) cerrar C1 (B1); (b) tope de `mapear` tras las reglas (B2); (c) `try/except` por etiqueta en `mapear` (B3); (d) conjunto fijo de referencia de etiquetas Wikidata y guarda de profundidad (B4; existe M2/M6 pero sin el arreglo); (e) mover el paso LLM antes de `clasificar_2` (B5); (f) archivo de correcciones manuales del mapeo que viva en `main` (el CSV vive solo en la rama `datos`: `.gitignore:20`); (g) retirar `simular_taxonomia.py`/`taxonomia-propuesta.md` o marcarlos históricos; (h) una prueba/orden de «repetir la clasificación sobre el almacén en segundos» (ver §6).

## 5. Por qué la muestra ciega da 69,4 % (medido; mínimo 85 %)

Reproducido: 193 de 278 filas (`data/validacion.json` → `muestra_de_referencia`; mi repetición con el código actual da 192-193). **El 85 % se fijó para otra medida.**

1. **La métrica cambió y el umbral no.** Antes «acierto» = sale algún esperado y ningún prohibido (el estudio N9.105 da 87,5 % en prueba). Con la muestra ciega (`revision = correcto/corregido`, lista COMPLETA) `fallos_de_fila` (`validar.py:~300-325`) exige **igualdad exacta de conjuntos**: cualquier subgénero secundario de más o de menos es fallo. Medidas sobre las MISMAS 278 filas:

   | Definición | Resultado |
   |---|---|
   | Conjunto exacto (la puerta actual) | **69,4 %** |
   | Todo lo esperado está y puede sobrar algo | 83,5 % |
   | Primer subgénero (principal) ∈ esperados | **89,2 %** (90,4 % sobre las 229 con lista) |
   | Sale al menos un esperado | 93,2 % |
   | F1 por subgénero / grupo / familia | 0,854 / 0,887 / 0,907; hF jerárquica **0,880** |
   | «Fuera»: acertados 41 de 48 | 85,4 % |

   El proyecto ya calcula principal y hF (`acierto_jerarquico`, solo informa). Una métrica exacta con listas de hasta 4 es muy dura: así el 85 % es casi inalcanzable sin sacrificar recuerdo.
2. **Reparto de los 85 fallos** (medido): 38 solo «sobra» (secundarios de más), 18 falta+sobra, 12 solo «falta», 8 «debía quedar fuera», 6 falta de familia, 3 otros.
   - **Secundarios correctos por etiqueta pero ausentes en la lista del revisor** (≈ 25-30 filas): `folk → contemporary-folk` (9 veces: la etiqueta «folk» suelta añade el subgénero genérico junto a indie-folk/folk-rock), `indie rock`, `alternative rock`, `americana`, `indie pop`, `synth-pop` (el revisor puso 2-3 y el código 4). Probar `max_subgeneros` 3: **empeora** (66,9 %); `apoyo_minimo_relativo` 0,4/0,6/0,7/0,8: 66,5/61,5/54,0/50,0 %. **Los parámetros están en su óptimo local; no hay mejora ahí.**
   - **Errores de mapeo/alias** (≈ 12): `mathcore → grindcore` (Wikidata, 4 filas), `rock and roll`/`rock & roll → garage-rock` (3), `hard rock → classic-hard-rock` (2, ya con alias amplio `sin_rival`), `glam rock/pop metal → glam-sleaze` (2), `heavy psych → stoner-rock` (llm), `post-grunge`, `western → traditional-country`.
   - **Faltan** (≈ 25): `aor` (3: `soft rock`/`arena rock` en discos con otras etiquetas), `pop-rock` (3: «pop rock» es amplio `sin_mayor`), `ebm` (3: «E.B.M.» cae en regla «sin palabra de género» porque no tiene la palabra suelta; es la tarea M1), `thrash` (2: «groove metal» pesa 1 punto frente a 5 de death metal y no llega al 50 %), `americana/outlaw-country` (6), `post-punk`, `darkwave/goth-rock`, `progressive-metal`, `indie-pop`.
   - **Discos con casi ninguna etiqueta** (Ruby Dice, Brayden Baird, Emma Cook, The Tabasco Birds: solo «Country»/«Folk»/«Rock» de Deezer): sin subgénero o con el genérico. Es el hueco que el volcado de Discogs (N9.105-3) y el juez LLM (N9.105-4) cubrirían; no lo he medido sobre esta muestra.
   - **Decisiones pendientes del usuario** (8 filas «debía quedar fuera» + 3 «aor» + «experimental»): R&B → soul-blues (3: Jalen Ngonda, Chris Grey, Ravyn Lenae), vaporwave → synthwave (2), «experimental/noise» → experimental-rock (3: Zorn, Merzbow, Sodium Chloride; más 1 «sobra»). Techo si se resolviesen todas: unos **+3 puntos** en la exacta. Alias dudosos en `validacion.json`: R&B 10 %, vaporwave 20 %, experimental 11 %, soft rock 30 %, nashville 0 %, pop rock 60 %.
3. **La muestra es optimista y desigual:** la etiquetó Claude (`revisor=claude`, 216 «correcto» + 75 «corregido»), no una persona; 39 filas por revisar y 13 «desaparecidos» no cuentan (el 13-dic se avisó). Por familias el principal acierta mal en `folk` 43 %, `indiepop` 46 %, `rock` 44 %, `punkgarage` 54 %, `hardrock` 53 % (n=23-65): ahí está el trabajo real; `blues` 96 %, `country` 90 %, `metal` 89 %.
4. **Qué lo subiría sin crear subgéneros** (medido solo lo que dice «medido»):
   - Datos: corregir `mathcore` (+3 filas, **medido: 69,1 → 70,1 %**); revisar las filas Wikidata erróneas (B4); añadir a `palabras_de_genero` «e.b.m», «dsbm»… (M1); rellenar las 39 por revisar y reasignar ids a los 13 desaparecidos.
   - Reglas: «folk» suelto no debe sumar `contemporary-folk` si ya hay otro subgénero del grupo Folk (probado con un modo nuevo `sin_hermano`: **sin mejora, 68,3 %** → no merece la pena tal cual); revisar `rock and roll → garage-rock` y `groove metal` (umbral relativo).
   - Medida: gobernar la puerta por **principal ≥ 85 % y hF ≥ 0,85** (hoy 89,2 % y 0,88 → cumplirían) y dejar la exacta como seguimiento. **Es mover la vara de medir: debe decidirlo el usuario o al menos informarle.**
   - Muestra: terminar las 39 filas, y como pide N9.105-1, una muestra etiquetada sin ver la predicción (la actual puede estar contaminada por sesiones previas).
   - Fuentes/método: volcado Discogs CC0 (N9.105-3) y juez LLM por lotes (N9.105-4/5) para los discos pobres: el estudio mide 68,6 % → 91,4 % en discos con pocas etiquetas (n=35, optimista).

## 6. Cómo probarlo en minutos y qué hay en `tests/`

- **Pruebas existentes (todas rápidas, 2,6 s los 9 ficheros):** `test_clasificar.py` (incluye `test_disco_danado_no_para_la_fase`, huella/segunda pasada, R&B), `test_clasificar_equivalencia.py` (misma salida con regla al momento), `test_clasificacion_casos.py` (29 casos borde), `test_clasificacion_politica.py`, `test_clasificacion_metricas.py`, `test_mapear_palabras.py`, `test_mapear_propuestas.py`, `test_etiquetas_llm.py`, `test_taxonomia_propuesta.py`. No hay `test_taxonomia.py` aunque la tarea 4.6 lo cita. No hay prueba de `mapear.resolver` con Wikidata simulado más allá de «sin respuesta».
- **Repetir TODA la clasificación sobre datos reales en ~8 s** (con el almacén local): `PYTHONPATH=. python3 sim1.py` (mi script: carga discos, aplica `clasificar_disco` + `aplicar` con la taxonomía/mapeo actuales, y mide la muestra con `validar.medir_muestra`). Reproduce el 69,1-69,4 % y permite probar un cambio de regla o de alias en segundos, **sin lanzar la Action**. Lo recomendable es convertirlo en `python -m scraper.clasificar --simular` (solo lectura, imprime acierto exacto/principal/hF y cuántos discos cambian), que no existe hoy.
- **Prueba para B1/B2/B3** (nuevas, pequeñas): disco sin `artista` o `fecha` con motivo de descarte; `main()` de mapear con 1.392 pendientes de los que 700 son «regla» y comprobar que Wikidata recibe más que 270; `Wikidata.buscar` lanzando `Prohibido`/`KeyError`.

## 7. Lista ORDENADA de cambios mínimos

Sin decisión del usuario:
1. **`mapear`: aplicar `--max` solo a Wikidata** (después de reglas y palabras) — `mapear.py:308-309`. Quita las «392 pendientes» y evita que `clasificar_2` corra con trabajo sin hacer. (B2)
2. **`mapear`: `try/except` por etiqueta + capturar `Prohibido`** (`mapear.py:41, 358-372`) y cortar si Wikidata falla N veces seguidas aunque haya respondido antes. (B3)
3. **`clasificar`: meter la consolidación y el bucle de `ignorar` bajo la misma protección por disco**, contar «registro dañado» en la salida y añadir la comprobación en `validar` + prueba con disco sin `fecha`/`artista`. Cierra C1. (B1)
4. **Cerrar las tareas ya hechas** (lista en §4) y fusionar duplicadas; marcar `simular_taxonomia.py`/`taxonomia-propuesta.md` como históricos (o moverlos y llevar `_subgeneros_actuales` a `validar`). Sin esto `docs/estado.md` seguirá mostrando 44 tareas de estas fases.
5. **Wikidata:** conjunto fijo de ~300 etiquetas con respuesta revisada (M2) + medir y, si procede, limitar el recorrido a 1-2 niveles y exigir que el antepasado coincida con la familia; corregir ya `mathcore` (en `main` hace falta un fichero de correcciones manuales que viva fuera del CSV de `datos`, o un alias explícito `mathcore` en la taxonomía). (B4)
6. **`--simular` solo lectura** en clasificar y prueba de equivalencia con la muestra, para validar cualquier regla en segundos antes de lanzar nada.
7. **N9.108:** que `clasificar` se pueda ejecutar sola desde `datos`/Release del almacén; sin esto «repetir solo clasificar» sigue siendo un riesgo de 2 días. (B6)
8. **Workflow:** mover el paso Claude/`etiquetas_llm` entre `mapear` y `clasificar_2` en vez de al final. (B5)
9. Ampliar la lista de `palabras_de_genero` (M1: «e.b.m», «dsbm», «jangly», «kosmiche», «countrypolitan») y medir con las 31 conocidas.
10. Terminar las 39 filas por revisar y los 13 desaparecidos; luego, si se quiere subir de verdad el recuerdo en discos pobres: N9.105-3 (volcado Discogs) y N9.105-4/5 (juez LLM), pero solo después de 1-9.

Dependen de decisión del usuario:
- **Qué cuenta como 85 %:** exacto (hoy 69,4 %) o principal + hF (89,2 % / 0,88). Mover la vara no es mío.
- **R&B → soul-blues, vaporwave → synthwave, experimental/noise → experimental-rock, soft rock → aor, nashville:** pendientes; valen ~+3 puntos de la exacta y arreglarían las 8 filas «fuera».
- **Subgéneros nuevos** (p. ej. los que salgan de `mapear --propuestas`): solo propuestas; nunca los creo.
- Que el revisor de la muestra sea una persona (el usuario dijo que no puede): la medida seguirá siendo optimista.
