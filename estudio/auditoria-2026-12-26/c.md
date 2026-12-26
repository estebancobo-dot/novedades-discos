# Género con Claude y con modelos de texto (carpeta aud616/c)

Reparto cambiado a mitad: la lectura entera de `clasificar.py`, `mapear.py`, su configuración y sus pruebas es de aud616/h; los pesos aprendidos, de aud616/i; la taxonomía, de aud616/g. Lo que ya tenía visto de esos ficheros va abajo como PARCIAL.

## 0. Antes de leer ningún número: la referencia no sirve para comparar a Claude con lo de hoy
- `oro.json` no es neutral. Sale de `data/revision_clasificacion.csv`, revisada viendo las etiquetas y lo que proponía el sistema. En 76 de los 100 discos de mi muestra el veredicto es «correcto», y entonces la respuesta buena es lo que publicaba el proyecto ese día. Lo publicado hoy es idéntico a la referencia en 61 de 100.
- También la hizo Claude: en las 330 filas de «prueba», `revisor` es `claude` en 291 y las otras 39 están sin revisar; en las 162 de «calibración» el revisor está en blanco. O sea que el aviso «oro3 la etiquetó Claude» vale para las dos: oro favorece a lo de hoy, oro3 favorece a Claude. No hay ninguna muestra revisada por una persona, y `esperado_2` (segunda pasada) no existe.
- La referencia está incompleta (reproducido, `9_referencia.py`): de 62 discos cuya reseña nombra el género pegado a «band/album…», en 19 falta alguno en la referencia. Leídos los 19, unos son huecos claros (The Number Twelve Looks Like You: «metalcore band», sin metalcore; Sleep: «stoner rock stalwarts», sin stoner) y otros son fallos de mi regla (Laura Chavez: «instrumental album» → post-rock).
- Los 8 discos en los que el texto no dice nada del género y yo no contesto salen con un 100 % para lo de hoy: es la señal del sesgo, no de acierto.

## 1. Línea a línea: scraper/etiquetas_llm.py (entero, 101 líneas)
| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-11 | Explica el intercambio por ficheros | Correcto, pero nada lo lanza: ni workflows, ni scripts, ni fases; solo se nombra en `data/config.yaml:429` y `mapear.py:3` |
| 12-25 | Importaciones y dos rutas fijas en el código | Duda: la norma del proyecto es «todo configurable» y las otras rutas viven en `config.yaml → rutas` |
| 28-32 | Exporta las pendientes por frecuencia | **Fallo de alcance (medido)**: solo «pendiente». En la misma carga `mapear` pregunta a Wikidata y cierra como «ninguno» lo que no encuentra; hoy hay 0 pendientes y 1.854 «ninguno» de Wikidata (1.262 porque «no tiene un elemento con ese nombre»). A Claude no le llega nada nunca. `int(veces)` con «3.0» lanza ValueError (reproducido; no visto en los datos). Exporta un solo ejemplo, sin el texto ni las otras etiquetas |
| 35-49 | Valida la forma y la confianza | **Fallo (reproducido)**: 85 (en %) se guarda como 1; NaN como 0 y se reabre después. Debería rechazar lo que no esté entre 0 y 1 |
| 50-53 | Valida los identificadores | Correcto: rechaza ids inventados y «ninguno» mezclado. Duda: «Metalcore» con mayúscula se rechaza |
| 54-56 | Solo toca pendientes | Correcto, pero **calla (reproducido)**: una etiqueta que no existe o ya decidida no cuenta ni como aplicada ni como rechazada |
| 57-60 | Escribe la fila | **Fallo (reproducido)**: con 4 géneros guarda 3 sin decirlo. Dos escrituras de la misma etiqueta («Foo Core», «foo-core») con respuestas distintas: gana la primera, sin aviso |
| 63-76 | Órdenes y exportar | `--max=abc` da un ValueError sin explicación (reproducido). Menor |
| 77-86 | Lee las respuestas | Correcto: sin fichero, 0; JSON roto, 1 y lo conserva |
| 87-97 | Aplica, guarda y **borra** | **Fallo grave (reproducido)**: si el fichero es una lista (la misma forma que escribe `exportar`) aplica 0, borra las respuestas y sale con 0 (éxito). Con un id mal escrito, lo rechazado también se pierde al borrar. Línea 88 y líneas 92-94 |
| 100-101 | Arranque | Correcto |

Orden de arreglo: no borrar si hay rechazadas o ignoradas (dejar en el fichero solo esas) y salir con error; aceptar lista o decir que no vale; exportar también los «ninguno» de Wikidata sin elemento.
Pero **el rendimiento sería bajo**: miré las 170 etiquetas «ninguno» que más llevan los discos publicados y casi todas están bien (jazz, hip hop, electrónica, ciudades, fechas); mal claras vi «alternative indie rock» (37 discos, 1 sin género) y dudosa «fantasy synth» (36 y 0). Arreglar esta vía apenas da género a discos nuevos; leer la reseña, sí (punto 3).

### Pruebas (tests/test_etiquetas_llm.py entero, 58 líneas; y test_clasificacion_politica.py:154-159): qué NO comprueban
- `main aplicar` que sale bien: nunca se ejecuta (ni guardar, ni borrar, ni el tipo que calcula `completar_mapeo`). Por eso no se ve la pérdida de respuestas.
- Respuesta en forma de lista, rechazadas que se pierden, etiquetas desconocidas que se callan, 4 géneros, confianza fuera de rango, dos escrituras de la misma etiqueta.
- `main exportar` se prueba con el mapeo vacío y solo mira que imprima «etiquetas pendientes»: no abre el fichero.
- El nombre «máximo tres» no prueba el máximo: usa dos géneros distintos.
- Ninguna mide si Claude acierta.

### PARCIAL: clasificar.py y mapear.py (los leí enteros una vez; el análisis lo cierra aud616/h)
- Reproducido: el alias «instrumental» de post-rock no actúa nunca, porque también está en `ignorar` (taxonomia.yaml) y clasificar.py:299 mira `ignorar` antes.
- Reproducido: «R&B» es a la vez alias de soul-blues y género ajeno. Es decisión del usuario del 13-dic; solo lo apunto.
- Reproducido: la misma etiqueta de revista escrita de dos formas («Black Metal», «black metal») cuenta doble y escrita igual en dos revistas cuenta una (recogida/disco.py:231): 257 discos la llevan de dos formas.
- El peso `bandcamp: 2` no se usa: las de Bandcamp (del disco) entran detrás de las de MusicBrainz (del ARTISTA, recogida/disco.py:258) y a partir de la 8.ª se tiran. En 2.077 discos se pierde una que nombra un subgénero nuestro. **Probado arreglarlo y NO mejora** (`4_bandcamp.py`): F1 en oro −2,8 [−4,2, −1,4] sumando las perdidas y −4,7 poniéndolas aparte; en oro3, +0,6 [−1,8, +3,4] y −2,5. No tocar.
- Los géneros del propio disco en MusicBrainz están en nuestro índice local (volcado_mb.py:94-97) y la clasificación no los mira; solo leído, sin probar.
- Lo publicado se repite exactamente con el código de hoy: 21.158 de 21.158 (`3_comprobar_codigo.py`).

## 2. Claude a ciegas
Método: `1_preparar_ciego.py` saca 100 discos al azar (semilla 616) de los 260 de oro con reseña y escribe solo número y texto (sin artista, título, etiquetas ni respuesta). Quité uno cuya respuesta vi al mirar el formato. Etiqueté, sellé con huella (`sello.txt`) y puntué después; no cambié ninguna. Modelo: Claude Opus 5.6, leyendo todo seguido. En 65 el texto dice el género; en 27 lo puse porque reconozco al grupo que nombra; en 8 no contesté.
P = géneros puestos que están en la referencia; compl. = los de la referencia que se ponen; F1 medio por disco; entre corchetes, 95 % por remuestreo de discos (2.000).

**oro (100 discos; favorece a lo de hoy)**
| Opción | Con género | P | Compl. | F1 | Diferencia de F1 |
|---|---|---|---|---|---|
| Hoy | 98 | 89,9 [85-94] | 84,8 | 86,1 [82-90] | |
| Claude solo | 92 | 74,6 [67-82] | 47,6 | 58,6 [52-65] | −27,5 [−34,7, −20,8] |
| Claude solo si no hay género | 100 | 88,6 [84-93] | 84,8 | 86,1 | 0,0 (solo 2 discos sin género: no mide nada) |
| Si falta o es dudoso, manda Claude | 100 | 84,7 [78-90] | 60,5 | 73,0 | −13,1 [−18,1, −8,6] |
| Dudoso: Claude escoge entre los de hoy | 100 | 89,3 [84-94] | 63,3 | 75,5 | −10,6 [−15,0, −6,7] |
| Siempre Claude | 100 | 77,6 [70-84] | 56,2 | 66,6 | −19,5 [−25,5, −13,8] |
| Unión | 100 | 80,5 [75-86] | 88,6 | 83,5 | −2,6 [−5,2, 0,0] |

Claude pone 1,46 géneros por disco y lo de hoy 2,02: parte de la distancia es esa. En los 24 «corregidos» la distancia es igual (−29).

**oro3 (48 discos de una segunda tanda, mezclados a ciegas; la referencia es Claude: le favorece)**
| Opción | Con género | P | F1 | Diferencia de F1 |
|---|---|---|---|---|
| Hoy | 89,6 | 54,1 [44-66] | 58,2 [46-70] | |
| Claude solo | 89,6 | 79,7 [70-89] | 71,5 [60-81] | +13,3 [−1,2, +27,2] |
| Solo si no hay género | 95,8 | 55,7 | 63,1 | +4,9 [0,0, +11,1] |
| Si falta o es dudoso, manda Claude | 95,8 | 75,4 | 74,4 | +16,2 [+8,1, +24,4] |
| Siempre Claude | 95,8 | 77,5 | 75,8 | +17,6 [+5,5, +30,1] |

**libre (46 de esos discos, con las palabras corrientes de aud616/g pasadas a nuestra lista por sus alias; también la hizo Claude)**
| Opción | Con género | P | F1 | Diferencia de F1 |
|---|---|---|---|---|
| Hoy | 93,5 | 57,6 [48-69] | 59,8 | |
| Claude solo | 89,1 | 88,7 [81-96] | 75,1 | +15,4 [+2,4, +28,0] |
| Solo si no hay género | 95,7 | 58,1 | 62,0 | +2,2 [0,0, +6,5] |
| Siempre Claude; hoy si calla | 95,7 | 85,5 [77-94] | 79,6 | +19,8 [+8,3, +31,4] |

Tres lecturas separadas de Claude del mismo texto coinciden entre sí en F1 71 a 83. Ese es más o menos el techo: el 53 % de lo de hoy no se debe leer contra 100.
Conclusión: el signo cambia según quién hizo la referencia. **Que Claude mande sobre un género que ya hay queda SIN DECIDIR**.
«Dudoso» = 3 o más géneros, o 2 o más sin ninguno apoyado por dos orígenes distintos (sin contar Deezer; contándolo sale igual en estas muestras).

## 3. Donde más puede ganar: discos sin ningún género
2.408 publicados sin género; 1.338 tienen reseña guardada. 60 al azar de esos, a ciegas: Claude da género a **36 (60 %, entre 47 y 71)**, dice «fuera de la lista» en 12 (Drake, múm, Armand Hammer…) y «no sé» en 12. Proyectado: unos 800 discos (630 a 960).
Comprobación que no depende de Claude: la familia ya publicada coincide en 22 de 33. En los 11 restantes la publicada viene de la revista, no del disco (los 11, mirados uno a uno): Steve Howell y Little Bihlman son blues y están en country; Gracie (pop-rock) en metal; De'Wayne en hard rock. Salidas leídas una a una: `8_puntuar2.py`. No hay referencia humana de estos 60: la precisión no está medida.
La regla que decide ahí es «sin género → la familia de la fuente»: 1.252 de los 2.408 sin género enseñan solo la familia de la revista. KLOF (antes Folk Radio UK) tiene `familia: country` en `data/fuentes.yaml`: 85 de esos discos salen en Country por eso (dos en la muestra: Blake Hornsby, «British acid folk», y Dan Haywood). No hace falta IA para arreglarlo; sin probar el cambio.

## 4. Modelos gratuitos de texto
Todos sin datos de Deezer (sección 4b). P y F1; entre corchetes, diferencia de F1 con lo de hoy.
| Opción | Tamaño, memoria, tiempo | oro (260) | oro3 (161) | libre (162) | 60 sin género |
|---|---|---|---|---|---|
| Hoy | — | 91,1 / 87,8 | 51,7 / 55,7 | 51,9 / 56,4 | — |
| Lineal, palabras (TF-IDF) | scikit-learn; entrena en 2 s | 41,1 / 35,7 | 41,4 / 39,5 | 41,1 / 40,2 | coincide con Claude en 16 de 36 |
| Lineal, vectores arctic-embed-m-v1.5 | 110 MB; 0,5 GB; 0,03-0,05 s por disco | 37,9 / 37,3 | 34,8 / 38,5 | 30,2 / 34,6 | 15 de 36 |
| Lineal, los dos (media) | — | 40,8 / 40,2 [−51,8, −43,1] | 39,4 / 43,6 [−18,9, −5,0] | 35,2 / 40,5 [−22,9, −8,8] | 19 de 36; y pone género a los 12 de fuera de la lista |
| Hoy; si no hay, lineal con los dos | — | 89,9 / 88,0 [0,0, +0,5] | 51,2 / 60,0 [+1,9, +7,2] | 51,4 / 61,1 [+2,1, +7,6] | |
| Regla de texto: género pegado a «band/album/singer…» | sin modelo | en los 62 que responde: 70,1 (hoy 88,9) | en 32: 82,9 (hoy 55,0) | — | responde a 4, coincide en 0 |

Zero-shot, deberta-v3-xsmall-zeroshot-v1.1 (MIT, 87 MB cuantizado, 0,6 GB, 2 a 25 s por disco según la carga de la máquina; una pasada por cada uno de los 54 géneros). Muestra pequeña:
| | oro (26): P / F1 | oro3 (32): P / F1 |
|---|---|---|
| Hoy | 90,2 / 83,3 | 52,6 / 56,0 |
| Claude | 69,0 / 53,5 | 81,4 / 75,0 |
| Lineal, los dos | 32,7 / 30,8 | 39,1 / 43,8 |
| deberta, el mejor | 23,1 / 14,4 | 40,6 / 35,4 |
| deberta, los dos mejores | 19,2 / 19,7 | 29,7 / 34,4 |

Primero lo probé con una frase propia («The music on this album is…») y salía aún peor (1 de 19 bien en oro); comprobé con frases evidentes que el modelo estaba bien conectado (`14_cordura_nli.py`) y lo repetí con «This text is about…». Descartado.

Los lineales aprenden de lo que publicamos (5.695 discos fuera de oro y oro3); el umbral se eligió en 800 apartados. Los discos de «libre» están en oro3 o en su misma muestra, tampoco se usaron para entrenar. Como relleno para los sin género suben 4 puntos el F1 en las dos referencias, pero ponen género a jazz y hip hop: con seguridad ≥ 0,3 responden a 27 de 60 y coinciden con Claude en 11. Claude es mejor relleno.
La regla de texto daría género a 113 de los 1.338, pero en la muestra no coincidió con Claude en ninguno de los 4 que respondió. No basta para ponerla.
No he juntado reseña y etiquetas en un mismo clasificador: aprendería a copiar nuestras reglas, porque la respuesta con la que se entrena sale de esas etiquetas. Los pesos aprendidos los prueba aud616/i.

### 4b. Deezer: qué llevaban mis pruebas
- **Llevaban datos de Deezer**: la primera tanda de clasificadores lineales (`12_vectores.py`, `13_umbral_y_nli.py`). La respuesta con la que aprendían era el género publicado, y en 2.462 de los 8.966 discos con reseña hay etiquetas de Deezer (cambian el resultado en 894). Repetida entera en `16_vectores_sin_deezer.py` y `17_libre_y_nli.py`, con los géneros recalculados sin ellas y sin los 6 discos que solo trae Deezer. Las cifras de arriba son las repetidas; las viejas quedan en `prob_*.npy` y no se usan.
- **No los llevaban**: los textos que leí a ciegas, los vectores y el zero-shot (solo reseñas y descripciones; ninguno firmado por Deezer).
- **Los vi yo, que también soy un modelo**: al analizar, mis comandos sacaron por pantalla una ficha con identificador y canciones de Deezer, las etiquetas de Deezer de unos pocos discos y un recuento de etiquetas de todos los orígenes juntos. Las dos primeras, después de sellar las dos tandas; el recuento, después de la primera y antes de la segunda, sin decir de qué disco era cada etiqueta. No entraron en ninguna medida. La vuelta atrás no es posible; no lo he repetido.
- Quitar Deezer de lo que publicamos (reglas, sin IA) baja el F1 0,3 en oro, 3,1 en oro3 y 3,6 en libre, y los discos con género en oro3 de 91 % a 86 %. **Ojo**: cualquier modelo que se entrene con `subgeneros` lleva Deezer dentro aunque no se vea.

Solo mirados (PyPI, 26-dic): setfit 1.2.0 (4-sep-2026, Apache 2.0) y gliclass 0.1.22 (31-oct-2026, Apache 2.0). SetFit pide PyTorch y no lo instalé por el tope de 400 MB (no medí cuánto ocupa): **sin probar**. GLiClass small pesa 575 MB en ONNX: **sin probar**. Bibliotecas usadas: scikit-learn 1.10.0 (9-dic-2026, BSD), onnxruntime 1.29 (la última es 1.32.0, 13-nov-2026, MIT).
Enlaces: https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v1.5 · https://huggingface.co/MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33 · https://huggingface.co/knowledgator/gliclass-small-v1.0 · https://pypi.org/project/setfit/

## 5. Cuánto leería Claude por semana (medido, `10_gasto.py`)
Ritmo: discos publicados por semana de salida, del 31-ago al 13-dic-2026 (15 semanas). Texto: frases de las reseñas y descripciones guardadas. Tokens aproximados con el troceador de DeBERTa (el de Claude cuenta distinto).
| Qué lee | Ya acumulados | Por semana (mediana, máx.) | Letras por disco (mediana, media) | Tokens de texto por semana |
|---|---|---|---|---|
| Sin género y con texto | 1.461 | 15 (33) | 156, 200 | ≈ 720 |
| Dudosos con texto | 3.295 | 36 (54) | 199, 304 | ≈ 2.400 |
| Todos los que tienen texto | 9.369 | 104 (138) | 187, 277 | ≈ 6.200 |

Se suma la lista cerrada con sus descripciones, ≈ 1.300 tokens por tanda, y la respuesta, unos 15 por disco (estimado). Los sin género de una semana caben en una sola petición de unos 2.300 tokens; el atraso de 1.461, en unas 15 tandas de 100, ≈ 110.000 en total (cálculo, no medido). Lo que Claude Code añade por su cuenta en cada arranque no lo he medido y puede pesar más que esto.
**No sé cuánto es eso del límite del plan Pro**: no he visto la cifra publicada y no la invento. La documentación oficial dice que con `CLAUDE_CODE_OAUTH_TOKEN` la acción de GitHub gasta del plan y no de la API (https://code.claude.com/docs/en/github-actions). Hoy ningún workflow la usa; haría falta que el usuario cree ese secreto. Las reseñas son texto ajeno: Claude debería leerlas sin herramientas y nuestra validación aceptar solo ids de la lista.

## 6. Ganador por pieza
| Pieza | Ganador | Riesgo o duda |
|---|---|---|
| Disco que ya tiene género | **Sin decidir**; mientras, lo de hoy | Oro da la razón a lo de hoy; oro3 y libre, a Claude |
| Disco sin género y con reseña | Claude, solo ahí | Da género al 60 %; precisión sin medir por una persona |
| Modelo gratuito para todos | Ninguno | Los tres lineales y el zero-shot, peores que lo de hoy en todas las referencias |
| Relleno gratuito de los sin género | Solo si no se quiere usar Claude: lineal con los dos | Pone género a jazz y hip hop |
| Etiquetas sueltas a Claude (`etiquetas_llm`) | Corregir la pérdida de respuestas; no esperar mejora | 0 pendientes hoy |
| Etiquetas de Bandcamp aparte | Lo de hoy | Separarlas empeora en oro y no se nota en oro3 |

**Lo que desatasca todo**: que una persona revise a ciegas unos 100 discos (texto y lista, sin ver lo nuestro). `ciego_entrada.txt` ya sirve tal cual.

## 7. Qué no demuestra esto
Una sola lectura de un solo modelo Claude, en una conversación larga y no en tandas como iría en producción; los textos son frases sueltas, no reseñas enteras; 100, 48 y 60 discos (26 y 32 en el zero-shot). En oro había solo 2 sin género. Antes del cambio de reparto vi un trozo de las respuestas de oro3 (las 60 primeras, sin saber de qué disco), así que la segunda tanda sale solo de la posición 100 en adelante.
Propuestas de subgénero: ninguna nueva; entre los de fuera de la lista dominan jazz, hip hop y electrónica, que hoy están fuera a propósito. Lo mira aud616/g.
No leído entero: `validar/clasificacion.py`, `config.yaml`, `enriquecer.py`, `fusion.py`, `recogida/disco.py` (solo los tramos citados).

## 8. Cómo se repite
`export PYTHONPATH=/home/user/novedades-discos` y, desde esta carpeta: 1_preparar_ciego · 2_puntuar · 3_comprobar_codigo · 4_bandcamp · 5_etiquetas_llm · 6_etiquetas_sin · 7_segundo_ciego · 8_puntuar2 · 9_referencia · 10_gasto · 11_combinaciones · 15_deezer · emb.py + 16_vectores_sin_deezer · nli2.py + 17_libre_y_nli · 14_cordura_nli · las variantes `_sin_deezer` de 10 y 11. Datos: rec/data/discos del 26-dic.
