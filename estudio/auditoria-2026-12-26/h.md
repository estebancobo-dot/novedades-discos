# Parte h: la fase de los géneros por dentro (clasificar, mapear, clasificar_2)

26-dic-2026. Código revisado: commit 11e981f6a4. `clasificar.py`, `mapear.py`, `clasificacion_metricas.py`, `validar/clasificacion.py`, la taxonomía y sus pruebas no han cambiado hasta c5044b6452.
Datos: los 21.158 discos guardados y 4.892 descartados por género. Mi copia del cálculo da los mismos subgéneros que lo guardado en los 21.158. No he tocado el repositorio.
La lista de géneros en sí es de la parte g; aquí no se repite.

## 0. Lo más importante

1. **Hay unas 700 reglas a mano, y al menos 300 no hacen nada hoy.** Quitar de golpe 206 (110 alias, 50 palabras ignoradas, 28 géneros ajenos, 18 genéricas) cambia 3 discos de 21.158 y ningún acierto. Otras 97 palabras de «¿es un género?» tampoco cambian ninguna decisión.
2. **El acierto publicado (65,5–65,9 % exacto, 91 % del principal) está bien sumado, pero no representa el catálogo.** Lo revisó Claude viendo la respuesta del código, y con más géneros raros que la web. Repesado al reparto real: **56 % exacto (51–62) y 82 % el principal**.
3. **De 38 roturas a propósito, 18 no las detecta ninguna prueba**, 11 de ellas en `mapear.py` (14 roturas probadas ahí).
4. **Las reglas que deciden si un disco ENTRA no se pueden medir**: la referencia de 365 no lleva discos «de fuera».

## 1. Todas las reglas puestas a mano

«Cambian» = discos de los 21.158 que cambian de género o familia al quitar o variar SOLO esa regla. «Salen» y «entran» = discos que dejan la web o entran en ella.
Acierto = puntos de F1 y, entre paréntesis, cuántos discos de referencia mejoran / empeoran **sin** la regla. Con más empeoran que mejoran, la regla ayuda.

**Aviso sobre `lab/oro.json`.** En 52 de los 365 discos, `lab/oro.py` vuelve a sumar a la verdad lo que predijo el código, aunque la revisión lo había corregido (la columna `no_esperado` está vacía en las 75 filas corregidas). Por eso doy dos columnas: la tuya y la «limpia» (sin esa suma). Se miden 354: los otros 11 ya no están en la web.

| Referencia | Discos | Exacta | Principal | Precisión | Recuerdo | F1 |
|---|---|---|---|---|---|---|
| 365 tal cual | 354 | 65,0 | 93,2 | 90,1 | 85,1 | 87,5 |
| 365 limpia | 354 | 61,9 | 90,7 | 82,6 | 87,2 | 84,8 |
| Solo prueba ciega, limpia | 227 | 63,4 | 89,9 | 81,9 | 86,7 | 84,2 |

### 1.1 Pesos, umbrales, listas y excepciones

| Regla y cambio probado | Dónde | Cambian | Salen | Entran | F1 365 | F1 limpia | Veredicto |
|---|---|---|---|---|---|---|---|
| max_subgeneros 4 → sin tope | clasificacion.yaml:13 | 455 | 0 | 0 | -0,9 (1/13) | -0,9 (1/13) | **ayuda** |
| max_subgeneros 4 → 3 | clasificacion.yaml:13 | 1298 | 0 | 0 | -1,6 (11/29) | -0,1 (22/18) | **ayuda** |
| max_subgeneros 4 → 2 | clasificacion.yaml:13 | 3622 | 0 | 0 | -8,7 (8/92) | -5,5 (21/79) | **ayuda** |
| apoyo_minimo 0,5 → 0 | clasificacion.yaml:19 | 4879 | 0 | 0 | -6,0 (33/104) | -6,5 (29/105) | **ayuda** |
| todos los pesos = 1 | clasificacion.yaml:21-22 | 4930 | 148 | 55 | -3,5 (24/67) | -3,2 (25/67) | **ayuda** |
| todos los pesos = 2 (≥ genérica fuerte) | clasificacion.yaml:21-22 | 4595 | 108 | 18 | -3,5 (24/67) | -3,2 (25/67) | **ayuda** |
| origen fuente: no cuenta (peso 0) | clasificacion.yaml:21-22 | 5208 | 1742 | 2 | -6,7 (17/83) | -7,3 (16/83) | **ayuda** |
| origen discogs: no cuenta (peso 0) | clasificacion.yaml:21-22 | 1116 | 389 | 15 | -0,6 (1/8) | -0,4 (1/7) | **ayuda** |
| origen bandcamp: no cuenta (peso 0) | clasificacion.yaml:21-22 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| origen musicbrainz_top: no cuenta (peso 0) | clasificacion.yaml:21-22 | 8294 | 1854 | 64 | -23,0 (15/169) | -20,6 (19/164) | **ayuda** |
| origen musicbrainz: no cuenta (peso 0) | clasificacion.yaml:21-22 | 4116 | 627 | 30 | -4,8 (12/57) | -3,0 (21/48) | **ayuda** |
| origen descripcion: no cuenta (peso 0) | clasificacion.yaml:21-22 | 388 | 82 | 0 | +0,1 (7/4) | +0,2 (7/4) | sin diferencia clara |
| origen categoria: no cuenta (peso 0) | clasificacion.yaml:21-22 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| origen wikidata: no cuenta (peso 0) | clasificacion.yaml:21-22 | 553 | 262 | 16 | -0,1 (1/8) | 0 (1/8) | **ayuda** |
| origen deezer: no cuenta (peso 0) | clasificacion.yaml:21-22 | 1844 | 851 | 1 | 0 (1/3) | +0,1 (1/2) | sin diferencia clara |
| origen theaudiodb: no cuenta (peso 0) | clasificacion.yaml:21-22 | 361 | 287 | 1 | -0,1 (0/1) | +0,1 (0/0) | sin diferencia clara |
| MusicBrainz/Bandcamp: solo 8 etiquetas → todas | clasificacion.yaml:24 | 1312 | 40 | 49 | -1,1 (4/13) | -0,5 (6/9) | **ayuda** |
| MusicBrainz: 3 primeras pesan 2 → todas 1 | clasificacion.yaml:25 | 3677 | 6 | 31 | -4,4 (17/63) | -3,5 (19/60) | **ayuda** |
| MusicBrainz: 3 primeras pesan 2 → todas 2 | clasificacion.yaml:25 | 3499 | 78 | 9 | -3,0 (19/50) | -2,4 (20/49) | **ayuda** |
| géneros ajenos: sin la regla | clasificacion.yaml:28-29 + taxonomia.yaml:18-20 | 129 | 0 | 178 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| ajenos_ratio 1,5 → 1 | clasificacion.yaml:28 | 71 | 35 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| ajenos_min 4 → 1 | clasificacion.yaml:29 | 143 | 106 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| alias en texto: 2 palabras → 1 | clasificacion.yaml:31 | 204 | 0 | 13 | -0,4 (0/5) | -0,3 (0/5) | **ayuda** |
| genericas_suman_familia → ninguna | clasificacion.yaml:33 | 559 | 138 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| genericas_suman_familia → las 9 familias | clasificacion.yaml:33 | 3941 | 0 | 754 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| generica_fuerte_min_peso 2 → 1 | clasificacion.yaml:34 | 108 | 0 | 15 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| separadores: no trocear | clasificacion.yaml:37 | 3674 | 1703 | 1 | -0,8 (13/21) | -0,9 (12/21) | **ayuda** |
| desempate alfabético → orden de la taxonomía | clasificacion.yaml:38 | 2845 | 0 | 0 | -1,0 (0/7) | -0,6 (0/4) | **ayuda** |
| correcciones a mano: sin ellas (el CSV ya las lleva escritas) | correcciones_etiquetas.yaml:4-17 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| filas origen «correccion» borradas | correcciones_etiquetas.yaml:4-17 | 47 | 3 | 0 | +0,3 (4/0) | +0,2 (4/0) | **estorba** (indicio) |
| mapeo: sin las filas de origen «palabras» | mapear.py / mapeo_etiquetas.csv | 320 | 80 | 0 | -0,1 (0/1) | -0,1 (0/1) | sin diferencia clara |
| mapeo: sin las filas de origen «wikidata» | mapear.py / mapeo_etiquetas.csv | 744 | 123 | 0 | -0,1 (1/3) | +0,1 (1/2) | sin diferencia clara |
| mapeo: sin las filas de origen «llm» | mapear.py / mapeo_etiquetas.csv | 2799 | 214 | 0 | -2,8 (9/40) | -2,7 (11/38) | **ayuda** |
| mapeo: sin las filas de origen «manual» | mapear.py / mapeo_etiquetas.csv | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| mapeo: sin las filas de origen «regla» | mapear.py / mapeo_etiquetas.csv | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| mapeo vacío (solo alias) | mapeo_etiquetas.csv | 3752 | 446 | 0 | -2,9 (11/43) | -2,7 (12/40) | **ayuda** |
| genérica por la cadena de Wikidata: no | clasificacion.yaml:62 / mapear.py:195-198 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| genérica por el sufijo «music»: no | mapear.py:193-194 | 10 | 0 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| alias amplio «experimental» → alias normal | taxonomia.yaml:27-32 | 1175 | 0 | 787 | +0,1 (2/0) | -0,1 (1/1) | sin diferencia clara |
| alias amplio «avantgarde» → alias normal | taxonomia.yaml:27-32 | 18 | 0 | 8 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| alias amplio «noise» → alias normal | taxonomia.yaml:27-32 | 202 | 0 | 353 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| alias amplio «soft rock» → alias normal | taxonomia.yaml:27-32 | 91 | 0 | 0 | +0,2 (3/1) | 0 (2/1) | sin diferencia clara |
| alias amplio «pop rock» → alias normal | taxonomia.yaml:27-32 | 154 | 0 | 0 | +0,2 (4/1) | +0,3 (4/1) | sin diferencia clara |
| alias amplio «hard rock» → alias normal | taxonomia.yaml:27-32 | 121 | 0 | 0 | +0,3 (5/2) | -0,3 (2/4) | sin diferencia clara |
| alias amplios: todos normales | taxonomia.yaml:26-32 + clasificar.py:125-156 | 1650 | 0 | 871 | +0,8 (14/4) | 0 (9/7) | **estorba** (indicio) |
| alias amplios: borrados del todo | taxonomia.yaml:26-32 + clasificar.py:125-156 | 1317 | 124 | 0 | -1,9 (4/23) | -1,9 (4/22) | **ayuda** |
| ignorar (lista): vacía | taxonomia.yaml:534 | 614 | 1 | 405 | -0,2 (0/3) | -0,2 (0/3) | ayuda algo |
| ignorar: sin «folk, world, & country» | taxonomia.yaml:534 | 286 | 1 | 52 | -0,1 (0/1) | -0,1 (0/1) | sin diferencia clara |
| ignorar: sin «instrumental» (su alias de post-rock revive) | taxonomia.yaml:534 | 329 | 0 | 354 | -0,1 (0/2) | -0,1 (0/2) | ayuda algo |
| ignorar_regex: no | taxonomia.yaml:530 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| genericas de las 9 familias: ninguna | taxonomia.yaml (genericas) | 259 | 106 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| nombres de artistas y sellos: sí cuentan como etiqueta | clasificar.py:211-215 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |
| _conocida_entera: siempre trocear | clasificar.py:232-236 | 320 | 1 | 52 | -0,1 (0/1) | -0,1 (0/1) | sin diferencia clara |
| _sin_genero_ajeno: siempre vale la familia de la fuente | clasificar.py:239-243 | 0 | 0 | 2 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| familia_sin_subgenero de la fuente: no | fuentes.yaml + clasificar.py:436-440 | 143 | 143 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| familia de la fuente: «siempre» | config.yaml:227 + clasificar.py:406-415 | 1698 | 0 | 0 | 0 (0/0) | 0 (0/0) | la referencia no la ve |
| frontera (0 subgéneros la usan): sin la regla | clasificar.py:371-374,445 | 0 | 0 | 0 | 0 (0/0) | 0 (0/0) | no hace nada hoy |

Cómo leerlo: «la referencia no la ve» no significa «sobra»; significa que nadie puede saber hoy si acierta. Son sobre todo las reglas de entrada (ajenos, genéricas, familia por defecto).
Con las filas revisadas que sí dicen «fuera» solo localizo 19; hoy se cuelan 16. Quitar la regla de ajenos cuela 1 más; bajar `ajenos_ratio` a 1 cuela 1 menos. Con 19 casos no se decide nada.
Las diferencias pequeñas no son concluyentes: 11 mejoran y 4 empeoran sale por azar el 12 % de las veces.

### 1.2 Las listas, palabra a palabra: 535 reglas

La tabla completa, con fichero:línea, discos y efecto en el acierto, está en `reglas_una_a_una.csv` (misma carpeta). Resumen:

| Lista | Dónde | Reglas | Ningún disco la lleva | Quitarla no cambia nada | Quitarla mejora algún disco de referencia y no empeora ninguno* |
|---|---|---|---|---|---|
| Alias → subgénero | taxonomia.yaml:64-528 | 381 | 82 | 110 | 10 |
| Etiquetas ignoradas | taxonomia.yaml:534 | 52 | 8 | 50 | 0 |
| Géneros ajenos | taxonomia.yaml:17-20 | 43 | 1 | 28 | 0 |
| Correcciones | correcciones_etiquetas.yaml:4-17 | 39 | 5 | 35 | 2 |
| Genéricas de familia | taxonomia.yaml:55-490 | 20 | 5 | 18 | 0 |

*En la referencia limpia. Casi todo son 1 o 2 discos: indicios, no pruebas. Los que tocan más de uno: `mathcore → metalcore` (3 mejoran, 0 empeoran; 41 discos), `glam rock → glam-sleaze` (2/0 en la limpia, pero 0/2 en la tuya; 52 discos), `melodic metal → heavy-metal` (2/0; 25 discos). Con uno: lo fi, doom, speed metal, desert rock, electroclash, pop metal, modern country, west coast, orchestral pop.

- **Los que sostienen la web** (discos que cambian sin ellos): indie rock 2.139, folk 1.784, indie pop 1.166, americana 689, hard rock 685, punk 681, singer songwriter 651, black metal 639, death metal 618, post punk 597, vaporwave → synthwave 527 (323 saldrían; ningún disco de referencia lo mide), r&b → soul-blues 424 (208 saldrían; en la revisión de alias acierta 1 de 10).
- **Las correcciones**: 35 de 39 dan lo mismo que no tener la etiqueta resuelta. Existen porque `por_palabras` y Wikidata resolvían mal; sin `por_palabras` sobrarían casi todas.

### 1.3 Listas de «¿esto es un género?»: no cambian el género de lo ya resuelto, deciden qué etiquetas nuevas se preguntan

Medido con las 24.461 etiquetas distintas de los discos (`ruido.py`).

| Regla | Dónde | Efecto de quitarla |
|---|---|---|
| `palabras_de_genero`, 114 palabras | taxonomia.yaml:41-47 | Se dejan de preguntar 202 etiquetas; 14 eran de un género. **89 de las 114, una a una, no cambian nada** |
| `palabras_de_genero_extra`, 12 | config.yaml:165 | Solo sirven dsbm, jangly, kosmiche y countrypolitan. **8 no hacen nada**; `bro-country` y `nu-gaze` no pueden coincidir nunca (al normalizar pierden el guion) |
| 19 raíces escritas en el código («core», «wave»…) | clasificar.py:121 | Se dejan de preguntar 565; 104 eran de un género. Sirven, pero incumplen «nada escrito en el código» |
| 13 palabras excluidas («the», «new»…) | clasificar.py:117 | Se preguntarían 707 más, casi todo ruido |
| Longitud mínima 3 | clasificar.py:116 | Se preguntarían 630 más |

### 1.4 Reglas que solo actúan al recoger o al resolver etiquetas (contadas o leídas, sin acierto medible)

| Regla | Dónde | Qué sé |
|---|---|---|
| `alias_ambiguos`: «R&B» solo no basta | config.yaml:168, recoger.py:339-345 | 1.778 descartes «según MusicBrainz»; en 83 se cita R&B. **Contradice** a taxonomia.yaml, donde R&B → soul-blues |
| `etiquetas_no_genero`, 13 | config.yaml:171 | Solo leído |
| `descripcion_ajena`, una expresión larga | config.yaml:260 | 720 descartes. Que acierte, sin medir |
| `etiquetas_sin_artista`, 7 + marca | config.yaml:239 | 0 discos publicados la llevan hoy (ya hizo su trabajo) |
| `familia_sin_subgenero`, 5 revistas | fuentes.yaml:175,262,391,614,630 | 143 discos existen solo por ella |
| `etiquetas_disco`, 8 | fuentes.yaml:962 | Radar de synthwave. Solo leído |
| Wikidata: 2 tipos de género, 3 niveles, 7 resultados, «genre» + 4 palabras, metal/blues/country obligan a su familia | mapear.py:29, 30, 51, 84, 98 | Quitar todo lo resuelto por Wikidata cambia 744 discos y el acierto no se mueve |
| `por_palabras`: máximo 6 palabras, gana la más larga | mapear.py:174-180 | Sección 5 |
| Confianzas 0,72 / 0,88 / 1 y «rehacer bajo 0,6» | clasificacion.yaml:55-60 | **No hace nada**: 0 filas por debajo de 0,6. Es una cifra fija por origen |
| Reintento de «ninguno» de Wikidata: 180 días, 200 por pasada | config `mapear`, mapear.py:268 | Solo leído |
| `max_por_disco: 12` | clasificacion.yaml:43 | 658 discos pierden parte del rastro |
| `resenas_que_confirman_album` 2; `genero_max` 3 | config.yaml:205, 512 | Solo leído |
| Mínimos de validación (65, 85, 90, 10, 8, 3, 30 %) | config.yaml `validacion` | Sección 4 |

### 1.5 Poda: quitar muchas a la vez

| Se quita | Reglas | Discos que cambian | Salen | F1 limpia | Exacta limpia | Mejoran/empeoran |
|---|---|---|---|---|---|---|
| Las que no hacen nada | 206 | 3 | 0 | 0 | 0 | 0/0 |
| + correcciones y «buscar alias en descripciones» | 247 | 438 | 85 | +0,4 | +2,3 | 11/4 |
| + alias que tocan 5 discos o menos | 320 | 599 | 95 | 0 | +1,7 | 13/9 |
| + alias que tocan 15 o menos | 363 | 940 | 117 | −1,1 | −1,1 | 14/23 |

**Recomiendo la primera fila y las 97 palabras de 1.3.** La segunda saca 85 discos de la web; antes hay que mirarlos. Riesgo: 82 alias que hoy no salen podrían salir mañana; en ese caso los resuelve la tabla de etiquetas, como cualquier etiqueta nueva.

Las 97 palabras de 1.3, quitadas todas a la vez, tampoco cambian ninguna decisión (comprobado).

## 2. Fallos

Gravedad: A = publica mal o engaña; B = pierde trabajo o esconde fallos; C = limpieza.

| # | Gr. | Dónde | Qué pasa y con qué entrada | Estado |
|---|---|---|---|---|
| 1 | A | lab/oro.py | La verdad de 52 discos incluye lo que predijo el código aunque se corrigió. Infla la precisión 7,5 puntos | Reproducido |
| 2 | A | recoger.py:345 y taxonomia.yaml (r&b → soul-blues) | La misma etiqueta «R&B» no basta para entrar en un sitio y da Blues en otro. 317 discos en soul-blues llevan R&B; 238 solo tienen ese género: SZA, Kelela, Sam Smith, Alessia Cara. taxonomia.yaml:21 dice que R&B volvió por decisión del usuario | Reproducido |
| 3 | A | clasificar.py:355 | Los géneros ajenos solo se miran en la etiqueta entera. `["hip hop","r&b","electropop"]` queda fuera; `["hip hop, r&b, electropop"]` se publica como soul-blues y synth-pop. Arreglarlo cambia 209 discos y saca 178; la referencia no dice si acierta | Reproducido |
| 4 | A | taxonomia.yaml:17-20 | «classical», «jazz», «opera», «reggae», «soundtrack» no están en ajenos. En unos 180 publicados esas etiquetas pesan 1,5 veces más que el género puesto: seis discos de Liszt o Rachmaninov en folk por «Hungarian folk music» | Reproducido |
| 5 | A | mapear.py:168-181 | `por_palabras` da un género nuestro a cualquier etiqueta que contenga un alias: «experimental electronic» → rock experimental, «instrumental hip hop» → post-rock, «western classical» → country, «uk garage» → garage rock. 104 discos están publicados solo por esta regla, y hay aciertos y fallos entre ellos | Reproducido |
| 6 | A | fuentes.yaml:262 | KLOF Mag, antes Folk Radio UK, tiene `familia` y `familia_sin_subgenero` **country**. 85 discos suyos sin subgénero salen solo en Country: more eaze & claire rousay (ambient), Macie Stewart (jazz), Natural Information Society | Reproducido |
| 7 | A | informe.py:223-228 | Dice «Muestra al azar de 492 discos revisados uno a uno». No es al azar y 330 tienen `resultado = por_revisar` | Reproducido |
| 8 | A | informe.py:139-155 | «Control»: compara el resultado con las mismas etiquetas que lo deciden | Solo leído |
| 9 | B | clasificar.py:519-529, 636 y .github/workflows/pruebas.yml:42-44 | La huella que salta la pasada no incluye el código. Con `decidir()` sustituida por un error, la huella sale idéntica (32e3dbbb9f88). Si una rama solo cambia el `.py`, Pruebas dice «sin cambios» y mira los resultados viejos | Reproducida la huella; el efecto en Pruebas, solo leído |
| 10 | B | clasificar.py:740-746 | `veces` se congela al resolver la etiqueta: coincide con lo real en 2.668 de 5.594 filas. Las propuestas salen mal ordenadas: «Classical Period» figura con 1 y son 134; «avant-garde metal» 12 y son 83 | Reproducido |
| 11 | B | mapear.py:287 | Las propuestas de subgénero incluyen etiquetas que ya son familia: la 1.ª, 2.ª y 3.ª de la lista son «American Metal», «Country Music» y «German Metal» | Reproducido |
| 12 | B | mapear.py:156-165, 331 | `--auditar` y `--propuestas` no los llama ninguna fase ni workflow. 18 etiquetas se quedan en «ninguno» para siempre: «late night lo-fi» (71 discos), kosmische (19), cybergrind (12) | Reproducido |
| 13 | B | clasificar.py:172-177, 203 | Quitar una corrección del YAML no la deshace: ya está escrita en el CSV. Además, si la etiqueta ya era «ninguno» de tipo genérica, la corrección no hace nada (esto último, solo leído) | Reproducido |
| 14 | B | tests/test_mapear_palabras.py:21-34 | Mide 90,6 % porque deja fuera las etiquetas que Claude marcó «ninguno». Contándolas acierta el 72,4 %, y por discos el 56,6 %. El 0,88 de clasificacion.yaml sale de ahí | Reproducido |
| 15 | B | clasificar.py:268 | `except Exception: return None` esconde cualquier fallo al medir el acierto | Solo leído |
| 16 | B | clasificar.py:225, recogida/disco.py:254-275 | Las etiquetas de Bandcamp (del disco) van detrás de las de MusicBrainz (del artista) y solo se miran 8: en 5.134 discos se corta la lista. El peso 2 de Bandcamp no se usa nunca | Reproducido |
| 17 | B | recogida/disco.py:258-260 | Une etiquetas sin igualar mayúsculas: «r&b», «r&b/soul», «R&B» y «R&B/Soul» suman cuatro veces. Pasa en 1.309 discos. Contarlas una vez cambia 566, pero **no mejora** (3 mejoran, 6 empeoran) | Reproducido |
| 18 | B | clasificar.py:366-367 | Con empate manda el alfabeto. Decide el género principal en 4.108 de 18.750 discos | Reproducido |
| 19 | B | mapear.py:118 | Si Wikidata devuelve varios géneros solo se usa el primero | Solo leído |
| 20 | B | radar.py:495 → recogida/disco.py:230 | Etiquetas de usuarios de ListenBrainz entran como «fuente», con el peso máximo (3), igual que una revista: 4.272 de los 8.550 discos que solo vienen de radares | Reproducido |
| 21 | C | lecturas de revistas | Notas («3.0» en 337 discos, «3.5» en 301) se guardan como etiquetas y se preguntaron a Wikidata | Reproducido |
| 22 | C | taxonomia.yaml (post-rock) y :534 | «instrumental» es alias de post-rock y a la vez está ignorada: el alias no actúa nunca | Reproducido |

## 3. Roturas a propósito: 38 probadas, 18 sin detectar

Cada rotura, sola, contra las 15 pruebas del encargo (todas en verde sin romper; aparté una que falla en mi copia por falta de datos de la web) y, las que sobrevivieron, contra otros 36 ficheros de pruebas. `mutar.py`, `tier2.py`, `mutaciones.jsonl`.

**No las detecta ninguna prueba**

| Dónde | Rotura | Consecuencia |
|---|---|---|
| clasificar.py:357 | Ajenos: «más que» en vez de «igual o más» | 32 discos están justo en ese límite |
| clasificar.py:527 | La huella olvida los candidatos | La pasada se salta aunque haya discos nuevos |
| clasificar.py:190 y 203 | No aplicar las correcciones al leer, o al guardar | Cada una sola no se nota porque la otra la cubre; las dos a la vez sí se detectan. Falta una prueba que lo compruebe |
| clasificar.py:742 | `veces` siempre 0 | Orden de propuestas y de consultas |
| clasificar.py:720 | Guardar los descartados sin etiquetas | No se puede saber por qué se descartó |
| clasificar.py:697 | No descartar lo que está fuera de fechas | Entrarían discos de otros años |
| mapear.py:30 | Subir 1 nivel en Wikidata en vez de 3 | Etiquetas sin resolver |
| mapear.py:84 | Aceptar cualquier descripción con «genre» | Géneros de cine o libros |
| mapear.py:108 | Aceptar elementos con otro nombre | El caso «Heart → Heartbeat» de la prueba pasa por otro motivo: su Wikidata falsa está vacía |
| mapear.py:109 | No mirar los otros nombres | Etiquetas sin resolver |
| mapear.py:174 | Sin tope de 6 palabras | Títulos leídos como género |
| mapear.py:176 | Que gane el alias más corto | Lo contrario de lo que dice la función |
| mapear.py:180 | Con empate, elegir uno | Género al azar |
| mapear.py:273 | Reabrir también lo reciente | Vuelve a preguntar lo mismo |
| mapear.py:326 | Las raras primero | Con tope, quedan sin resolver las comunes |
| mapear.py:383 | No parar tras 5 fallos | Miles de llamadas a un servicio caído |
| mapear.py:395 | No rellenar tipo y familia | Una familia tarda una pasada más |

**Detectadas, pero solo por comparar con una foto del resultado anterior** (`test_mismos_subgeneros…`, `test_capas_dan_la_misma_salida_congelada`): las 8 etiquetas, el apoyo mínimo, «sin_mayor», la genérica fuerte de fuente mixta y la familia por defecto de la fuente (5). Esas pruebas avisan de que algo cambió, no de que esté mal, y también se pondrán en rojo cuando se mejore.
**Detectadas por una prueba propia**: las otras 15.
- `test_clasificar.py:38` lleva un `or` que acepta el orden incorrecto.
- La medición automática (`mutacion.yml`) no ha llegado a `mapear.py`.

## 4. Los porcentajes de la validación, rehechos

Los he vuelto a calcular con código propio y con scikit-learn 1.10.0 (`valida.py`, `metr2.py`, `metr3.py`).

| Medida | Publicado (26-dic, 02:40) | Rehecho, datos de las 04:36 | ¿Bien sumado? |
|---|---|---|---|
| Exacta, prueba ciega | 65,9 % (184/279) | 65,8 % (183/278) | Sí |
| Exacta, calibración | 81,2 % | 81,2 % (117/144) | Sí, pero con vara más floja: basta acertar un género |
| Principal | 91,3 % (210/230) | 90,4 % (207/229) | Sí: con los mismos discos, el código del proyecto da también 207/229 |
| F1 de subgénero | 84,8 | 84,3 | Sí; scikit-learn da lo mismo |
| F1 con familias | 87,5 | 87,1 | Sí; scikit-learn da lo mismo |
| Acuerdo con Wikipedia | 94,5 % | 94,8 % (184/194 en mi copia) | Sí, pero no es independiente: 189 de 194 ya tienen Wikipedia entre sus fuentes. Al azar daría 23 % |
| Coherencia con la fuente | 90,5 % | 90,5 % | Sí, pero acepta «familias afines»: al azar da 54 %; exigiendo la familia exacta, 59 % |

**Lo que está mal es la muestra, no la cuenta:**
- Las 278 filas las revisó Claude; 209 son «correcto», es decir, la verdad es la respuesta que dio el código el 13-dic. Los textos dicen «una persona» (validar/clasificacion.py:98, 109, 189).
- De las 69 que se corrigieron, hoy se aciertan 16.
- Se eligieron primero los géneros raros. Synthwave es el 8,7 % de la web y el 0,9 % de la muestra; los discos sin subgénero, 8,4 % y 0,9 %.
- **Repesado al reparto de la web: exacta 56,2 % (intervalo 50,8–62,2) y principal 81,9 %**, frente a 63,3 % sin repesar en los mismos discos. Como synthwave y «sin subgénero» pesan mucho con 2 filas cada uno, tómalo como orden de magnitud.
- El mínimo es 65 % y el intervalo de la medida es 60–71: el verde o el rojo depende de uno o dos discos.
- La «doble pasada» no se ha medido nunca: no existe la columna `esperado_2` (0 filas).

## 5. Alternativas probadas para mis piezas

Las listas de géneros son de la parte g, los modelos de texto de la c y decidir sin pesos de la i. No se repiten.

**`por_palabras`** (1.164 etiquetas que llegan a esa regla y que Claude ya respondió: 456 con género y 708 sin él; quité 24 que también da Deezer, así que ningún modelo se entrena con ellas). `palabras.py`, `palabras2.py`.

| Opción | Responde | Bien | Da género a lo que no lo es | Cubre | Bien, contando discos |
|---|---|---|---|---|---|
| Hoy | 333 | 72,4 % | 9,5 % | 52,9 % | 56,6 % |
| Alias solo al final de la etiqueta | 261 | **79,3 %** | **4,8 %** | 45,4 % | 70,8 % |
| Clasificador de letras, scikit-learn, ≥ 0,8 | 202 | 84,2 % | 3,8 % | 37,3 % | **81,3 %** |
| Regla de hoy, salvo que el clasificador diga «no» | 298 | 77,9 % | 6,1 % | 50,9 % | 74,7 % |
| rapidfuzz ≥ 88 (medido con las 1.175) | 48 | 70,8 % | 1,1 % | 7,5 % | 71,9 % |
| **Quitarla y que responda Claude, como al resto** | — | — | — | — | Sin ella cambian 320 discos y el acierto no baja (0/1) |

Límite: la verdad es lo que respondió Claude, no una persona.

| Biblioteca (PyPI, 26-dic-2026) | Versión y fecha | Licencia | Para qué | Estado |
|---|---|---|---|---|
| [scikit-learn](https://pypi.org/project/scikit-learn/) | 1.10.0, 9-dic-2026 | BSD-3 | F1, precisión, recuerdo, kappa; clasificador | Probada |
| [rapidfuzz](https://pypi.org/project/rapidfuzz/) | 4.0.1, 18-dic-2026 | MIT | Etiquetas parecidas | Probada: pierde |
| [mutmut](https://pypi.org/project/mutmut/) | 3.10.0, 2-dic-2026 | BSD-3 | Roturas automáticas; ya está en el proyecto | Mirada |
| [hypothesis](https://pypi.org/project/hypothesis/) | 6.179.0, 25-dic-2026 | MPL-2.0 | Pruebas con entradas inventadas | Mirada |
| [balance](https://pypi.org/project/balance/) | 0.24.0, 18-nov-2026 | MIT | Repesar muestras | Mirada; lo hice en 5 líneas |
| [hiclass](https://pypi.org/project/hiclass/) | 5.0.8, 19-abr-2026 | BSD-3 | Medidas por árbol | Mirada |
| [cleanlab](https://pypi.org/project/cleanlab/) | 2.9.0, 13-ene-2026 | Apache-2.0 | Errores en la referencia | Mirada |
| [snorkel](https://pypi.org/project/snorkel/) | 0.10.0, 27-feb-2024 | Apache-2.0 | Aprender pesos de reglas | Mirada; parada desde 2024 |

### Ganador por pieza

| Pieza | Ganador | Números | Riesgo |
|---|---|---|---|
| Suma por puntos, mitad del principal, máximo 4 | **Lo de hoy**, frente a quitar cada umbral | Sin pesos, −3,2 a −3,5 de F1 | La parte i prueba otra forma |
| Tabla de etiquetas respondida por Claude | **Lo de hoy** | Sin ella, −2,7 de F1 (11/38) | Etiquetas nuevas, a mano |
| Reglas que no hacen nada (206 + 97) | **Quitarlas** | 3 discos cambian, 0 aciertos | Ver 1.5 |
| `por_palabras` | **Quitarla**, y pasar sus 450 etiquetas a Claude una vez | 72 % real, no 88 % | Salen 80 discos hasta que se respondan |
| Wikidata para etiquetas | Empate con quitarla | 744 discos, 1/3 y 1/2 | Salen 123 discos |
| Alias amplios (6 reglas con 3 modos) | Sin decidir | 14/4 en tu referencia, 9/7 en la limpia | Quitarlos mete 871 discos |
| Cálculo de F1 y kappa | scikit-learn, o lo de hoy: dan lo mismo | Iguales a 4 decimales | scikit-learn añade una dependencia grande; no urge |
| Muestra de validación | **Hoy no sirve para un mínimo de 65 %** | 56 % repesado | Hace falta una revisada sin ver la respuesta |

### Piezas que sobran en el código (comprobado)

- «Frontera»: ningún subgénero la usa y ningún disco la tiene. clasificar.py:78, 369-374, 411-412, 445-446, 727; enriquecer.py:106; validar/clasificacion.py:498; informe.py:249; web/idiomas.py:24.
- `tambien_en`: ninguno lo usa. clasificar.py:79, web/principal.py:148-152.
- Modelo «evidencias», que solo lanza un error, y el motivo `baja_confianza`. clasificar.py:31, 53-56; clasificacion.yaml.
- Pesos `bandcamp` y `categoria`; `ignorar_regex` (0 discos); columna `confianza` y `reabrir_baja_confianza` (mapear.py:250-262).
- Guardar la regla «ninguno» en la tabla: rama `else` de mapear.py:350-356, apagada por configuración.
- `clasificar_2`: su última pasada cambió 4 discos de 21.264. Solo hace falta si `mapear` resolvió algo.

## 6. Diez discos, de la etiqueta al género publicado

Salida completa: `python3 traza.py`. «Tuerce» = línea donde se estropea.

| Disco | Qué dice cada fuente → puntos | Publicado | Debía | Dónde se tuerce |
|---|---|---|---|---|
| **PassCode – INSIGNIA** | Discogs «Anarcho-Punk» 3 → punk; Discogs «J-Rock» 3 → alternativo; MusicBrainz «kawaii metal» → solo familia metal; Wikidata «J-pop» 2 → ajeno | Alternativo, punk | Fuera o metal (juicio mío; no está en la referencia) | clasificar.py:311-318: «kawaii metal» no da puntos. :357: J-pop suma 2 y hacen falta 4,5 |
| **Son Little – Cityfolk** | MusicBrainz «r&b» 2, «r&b/soul» 1, «R&B» 1, «R&B/Soul» 1 → soul-blues 5; «indie rock» 2 | Soul-blues | Indie rock | recogida/disco.py:258-260 no iguala mayúsculas; :364 exige 2,5 y «indie rock» tiene 2 |
| **Liszt; Collard – Piano Works** | MusicBrainz «classical», «orchestral» → nada; Wikidata «Hungarian folk music» 2 → folk | Folk | Fuera (juicio mío) | mapear.py:176-180 lee «folk» dentro; «classical» no está en ajenos (taxonomia.yaml:17) |
| **SZA – SOS Deluxe: LANA** | Deezer «R&B» 2 → soul-blues | Soul-blues | Fuera, según config.yaml:166-168 | taxonomia.yaml: alias r&b de soul-blues |
| **George Harrison – Early Takes** | Deezer «Rock» → familia; TheAudioDB «Rock/Pop» 1 → pop-rock | Pop-rock | Rock clásico | clasificar.py:319-323: una etiqueta de peso 1 decide sola |
| **Pile – Sunshine and Balance Beams** | MusicBrainz «post-hardcore» 2 → post-hardcore; «indie», «alternative», «rock» → familias | Post-hardcore | Experimental, indie rock | No es del código: ninguna fuente lo dice |
| **Ally Venable – Money & Power** | Discogs «Electric Blues» 3 + «Texas Blues» 3 + descripción 2 = 8; «blues rock» 3 + 3 = 6 | Electric blues, blues rock | Blues rock | clasificar.py:304-308: dos nombres del mismo género suman dos veces |
| Sir Richard Bishop – Hillbilly Ragas | MusicBrainz «avant-garde» 2 → experimental; «folk» 2 → folk | Folk, experimental | Experimental | :366-367: empate a 2, el alfabeto pone folk primero |
| Margo Price – Hard Headed Woman | Revistas «Americana Country» 3, «Neotraditional country» 3; MusicBrainz «americana» 2, 1 | Americana, country tradicional | — | Parece bien |
| Hibernaut – Obsidian Eye | Revista «Doom», «Sludge» y «Stoner Metal» 3+3+3; MusicBrainz 1+1 → doom 11; stoner-rock 2 | Doom | — | Parece bien; las cinco etiquetas suman juntas |

## 7. Línea a línea

«Bien» = leído y sin fallo encontrado. Los números de fallo remiten a la sección 2.

**scraper/clasificar.py (777 líneas, entero)**

| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-42 | Importaciones, nombres de campos, carga de la política | Bien. `MODELOS` sobra (31) |
| 45-107 | Carga taxonomía, alias, genéricas, pesos | Bien. Sobran 53-56, 78 y 79 |
| 110-122 | ¿Lleva una palabra de género? | 32 palabras escritas en el código (117, 121). Rehace el vocabulario en cada llamada: guardarlo reduce mi pasada completa de 14 a 5-9 s |
| 125-156 | Alias amplios, tres modos | Hace lo que dice; ganancia no demostrada (1.1) |
| 159-161 | Trocea etiquetas compuestas | «Drum & Bass» → «Drum» y «Bass». Sin efecto conocido |
| 164-177 | Correcciones a mano | Fallo 13 |
| 180-208 | Leer y guardar la tabla | Bien |
| 211-215 | Nombres de artistas y sellos | Bien. No cambia ningún género hoy; evita etiquetas desconocidas |
| 218-229 | Etiquetas con su origen | Fallo 16 |
| 232-243 | Etiqueta conocida entera; ¿hay género ajeno? | `_sin_genero_ajeno` solo afecta a 2 discos |
| 246-271 | Historial y acierto por pasada | Fallo 15 |
| 274-281 | Motivos de descarte | Bien |
| 284-345 | Capa 1: etiquetas → puntos | Correcta para lo que promete. Efectos: fallos 17 y 5 |
| 348-386 | Capa 2: decide | Fallos 3 y 18. 369-374 sobra |
| 389-403 | Une capas y recorta el rastro | Bien; 658 discos en el tope de 12 |
| 406-449 | Familias y descarte | Bien; 411-412 y 445-446 sobran |
| 452-483 | Sencillos y EP de Deezer | Bien |
| 486-529 | Huellas | Fallo 9 |
| 532-572 | Limpieza sin candidatos | Duda: su texto dice que los candidatos no están en `datos`, y sí están (`data/candidatos/`) |
| 575-608 | Aparta registros dañados; simulación | Bien |
| 611-777 | Pasada completa | Fallo 10. 727 sobra. El filtro de título y artista se repite en la recogida, a propósito |

**scraper/mapear.py (403, entero)**

| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-77 | Cliente de Wikidata | Bien |
| 80-98 | ¿Es género?; familia obligada | Bien; 84 y 98 son reglas a mano |
| 101-146 | Resolver subiendo por Wikidata | Fallo 19. Casi sin pruebas |
| 149-165 | Auditar y limpiar | Fallo 12 |
| 168-181 | `por_palabras` | Fallo 5 |
| 184-247 | Tipo, familia y confianza | Bien; la confianza no sirve |
| 250-262 | Reabrir confianza baja | Sobra |
| 265-276 | Reintento de «ninguno» | Bien |
| 279-304 | Propuestas | Fallos 10, 11 y 12 |
| 307-403 | Programa | Bien; 350-356 apagado; el texto de 328 cita una revisión de noviembre |

**scraper/clasificacion_metricas.py (154, entero)**: 1-95 bien, igual que scikit-learn; 98-126 bien; 129-154 (kappa) correcto, sin datos que medir.

**scraper/validar/clasificacion.py (596, entero)**

| Líneas | Qué hace | Veredicto |
|---|---|---|
| 18-53 | Taxonomía válida, varios subgéneros, pendientes | Bien |
| 56-79 | Coherencia con la fuente | Laxa (sección 4) |
| 82-184 | Lee la muestra y mide | Cuenta bien. 154: una familia de más no cuenta como fallo; hoy no ocurre en ninguna |
| 187-214 | Acierto y mínimo | Mínimo en el borde; 209 aplica el intervalo a una muestra que no es al azar |
| 221-313 | Cobertura, intervalo, por clase | Bien |
| 316-333 | Acierto con árbol | Bien; «doble pasada» sin datos |
| 336-456 | Construye las muestras | Reparto por géneros raros: falta guardar el peso de cada fila |
| 459-484 | Alias dudosos | Bien. Revisó Claude; nashville ya no es alias y sigue en la lista |
| 487-530 | Acuerdo con Wikipedia | No independiente |
| 533-596 | Etiquetas dominantes, traducción, lista útil | Bien |

**scraper/web/generos.py (31, entero)**: bien. **data/clasificacion.yaml (62, entero)**: 1.1 y 1.4; pesos muertos en 21-22; confianzas en 55-60. **data/correcciones_etiquetas.yaml (17, entero)**: 1.2; 13.
**data/taxonomia.yaml**: 1-129 enteras; 130-534 solo alias, genéricas e ignorar. Fallos 2, 4 y 22. «southern or blues rock» apunta a dos subgéneros.
**data/revision_clasificacion.csv (492 filas)** y **data/revision_alias.csv (90)**: analizadas con programa, no leídas fila a fila. Alias: 89 revisados por Claude, 1 vacío; nashville 0/10, R&B 1/10, experimental 1/9, vaporwave 2/10, soft rock 3/10, pop rock 6/10.
**data/mapeo_etiquetas.csv (5.594 filas)**: con programa. Claude 3.021, Wikidata 2.055, palabras 450, correcciones 38, regla 18, taxonomía 12.

**Trozos de género en otros ficheros** (solo esos trozos)

| Fichero | Líneas | Veredicto |
|---|---|---|
| consolidar.py | 71-72, 595, 608-620 | Bien |
| fusion.py | 19, 91 | Bien |
| enriquecer.py | 30-239 | Bien; 106 mira «frontera», que no existe |
| recogida/disco.py | 225-310 | Fallos 16, 17 y 20 |
| recoger.py | 330-390 | Fallo 2. Distingue lo nuestro con otra regla distinta a la de clasificar: basta una palabra suelta |
| radar.py | 79-85, 453-495 | Fallo 20 |
| informe.py | 135-155, 205-249 | Fallos 7 y 8 |
| artistas_ficha.py | 48-60, 91-104 | Bien |
| web/principal.py | 64-70, 145-152, 218, 297-311, 354 | Bien; 148-152 sobra |
| web/feeds.py | 27-48 | Bien |

**Pruebas (15 ficheros, 127 pruebas, leídas enteras aunque con las líneas cortadas a 240 caracteres)**

| Fichero | Pruebas | Veredicto |
|---|---|---|
| test_clasificar | 29 | Bien, salvo el `or` de la línea 38 |
| test_clasificar_equivalencia | 4 | Foto del resultado anterior |
| test_clasificacion_casos | 20 | Las más útiles: casos concretos |
| test_clasificacion_politica | 19 | Bien; una es foto |
| test_clasificacion_metricas | 10 | Bien |
| test_mapear_wikidata | 6 | Flojas: la Wikidata falsa no trae otros nombres ni elementos dudosos |
| test_mapear_palabras | 4 | Fallo 14; no comprueba empates, longitud ni orden |
| test_mapear_propuestas | 2 | No ve el fallo 11 |
| test_etiquetas_llm, test_generos_ajenos, test_n9_306, test_deezer_generos, test_depurar_guardados, test_resumenes_y_etiquetas, test_web_generos | 6, 3, 5, 7, 1, 10, 1 | Bien |

**CI**: pruebas.yml 15-110 (fallo 9), semanal.yml 95-300 (bien en lo de géneros; el orden sale de data/fases.yaml:12-14), mutacion.yml entero (bien; no llegó a mapear.py).

**No leído entero**: taxonomia.yaml 130-534, las dos tablas de revisión y la de etiquetas; semanal.yml y pruebas.yml fuera de lo citado; de los ficheros de la tabla «Trozos», el resto.

## 8. Cómo se repite

En esta carpeta: `prep.py` (datos), `base_ok.py` (resultado de hoy), `reglas.py INI FIN` (1.1), `alias.py` y `lineas.py` (1.2), `ruido.py` y `fin.py` (1.3), `poda.py` (1.5), `mutar.py` y `tier2.py` (3), `valida.py`, `metr2.py`, `metr3.py`, `azar.py` (4), `palabras.py`, `palabras2.py` (5), `traza.py` (6), `corr.py`, `huella.py`, `varios.py`, `veces.py`, `clasica.py`, `fuera.py` (2).

Antes de `mutar.py` hay que rehacer la copia que borré para dejar sitio: `mkdir mut && git -C /home/user/novedades-discos archive 11e981f6a4 | tar -x -C mut && cp data/mapeo_etiquetas.csv mut/data/`. Para `palabras2.py`: `pip install --no-deps --target pip rapidfuzz`.
