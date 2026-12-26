# aud616/i · Cómo se decide el género de un disco y de dónde sacar pistas (26-dic-2026)

**Aviso que vale para todas las cifras de acierto de discos: las tres referencias las hizo Claude, ninguna una persona.** Miden parecido con el criterio de Claude, no «la verdad».

- **A** = `oro.json` limpia, 348 discos. Claude la hizo viendo lo que proponía el sistema: favorece a lo de hoy. Corregidos 49 discos por el fallo de `lab/oro.py` que reprodujo H.
- **B** = `oro3`, 188 discos a ciegas con género de la lista (más 19 «fuera de la lista»; 33 dudosos no cuentan).
- **L** = `g/libre.txt`, palabras libres pasadas a cada lista: 187 discos con la lista de 54 géneros y 181 con la mixta de G (103 aquí). Son los mismos discos que B: **no es una confirmación independiente**.

**Deezer.** Sus condiciones prohíben usar su contenido con IA, así que ningún modelo de este informe lo ve: quité etiquetas, sellos, fichas y canciones de Deezer, y 554 discos que solo existen por él. No he usado `subgeneros` para entrenar. «Lo de hoy (publicado)» sí lo lleva, porque es una regla y no un modelo. Una primera tanda con Deezer se paró y se borró sin sacar cifras, así que **no hay cifra «con Deezer» de los métodos que aprenden**.

[a, b] = intervalo del 95 % remuestreando discos. Precisión = de los géneros puestos, cuántos están en la referencia. F1 = nota conjunta de poner los que son y no poner de más, por disco. Los modelos se validan en 5 partes; 10 semillas, 5 en las tandas que entrenan solo con A o solo con B.

## 1. Línea a línea
Leí enteros `scraper/clasificar.py` (777 líneas) y `data/clasificacion.yaml` (62). La tabla por tramos y sus fallos están en `aud616/h/informe.md`; no los repito.

Comprobado aquí: la regla recalculada con el código da lo publicado en 21.158 de 21.158 discos.

| Hallazgo propio | Dónde | Estado |
|---|---|---|
| Falta apuntar la cláusula III.8 de Deezer (nada de su contenido con IA, ni como entrada ni para entrenar). Solo están la copia local y el uso no comercial | `data/terminos.yaml:18-25`; https://developers.deezer.com/termsofuse | leído en ambos sitios |
| `subgeneros` lleva puntos de Deezer dentro (peso 2, `pesos_origen`): entrenar con ese campo mete Deezer sin que se vea | `data/clasificacion.yaml`, `pesos_origen` | reproducido: sin Deezer cambian 1.474 de 20.604 discos y 1.178 se quedan sin género |
| Las etiquetas de usuarios de ListenBrainz entran como «fuente» (peso 3, igual que una revista) y son la fuente directa grande que menos acierta en B: 29 % frente a 52 % de las revistas | `scraper/radar.py:495` → `scraper/recogida/disco.py:230-232` (lo encontró H; aquí, el acierto) | medido |

La última fila no significa «quitarlas»: sin ellas la regresión pierde 1,0 de F1 en A [−1,9, −0,1] y en B [−2,1, +0,1]. Lo discutible es el peso 3, y un peso distinto **está sin probar**.

## 2. Decidir el género
### 2.1 F1 de cada manera (ΔF1 frente a la regla de hoy sin Deezer)
Todas las que aprenden eligen sus cortes solo con los discos de entrenar.

| Manera | B: precisión / F1 | B: ΔF1 | A: precisión / F1 | A: ΔF1 | L, lista 54: F1 / ΔF1 | L, lista mixta: F1 / ΔF1 |
|---|---|---|---|---|---|---|
| **Lo de hoy, publicado (con Deezer)** | 53,0 / 56,1 | +2,7 [+0,9, +4,9] | 82,9 / 85,8 | +0,3 [−0,1, +1,1] | 55,3 / +3,2 [+1,3, +5,5] | 48,7 / +2,0 [+0,5, +3,8] |
| Regla de hoy sin Deezer | 53,3 / 53,4 | 0 | 83,2 / 85,4 | 0 | 52,1 / 0 | 46,7 / 0 |
| Regresión logística + pistas nuevas | 55,8 / 55,4 | +2,0 [−0,0, +4,2] | 83,6 / 83,4 | **−2,0 [−3,5, −0,6]** | 55,1 / +3,0 [+0,2, +5,9] | 50,4 / +3,7 [+0,8, +6,8] |
| LightGBM + pistas nuevas | 54,4 / 55,3 | +1,8 [+0,3, +3,7] | 82,7 / 83,9 | **−1,6 [−2,7, −0,5]** | 55,1 / +3,0 [+0,3, +5,8] | 51,5 / +4,8 [+1,9, +8,0] |
| Voto simple, con pistas nuevas | 51,5 / 54,6 | +1,2 [−1,5, +3,9] | 72,3 / 76,1 | **−9,4 [−11,7, −7,1]** | 53,9 / +1,8 [−1,3, +5,0] | 52,7 / +6,0 [+2,5, +9,7] |
| Voto ponderado por acierto medido | 53,1 / 53,0 | −0,4 [−3,0, +2,2] | 78,2 / 79,9 | **−5,6 [−7,5, −3,6]** | 53,4 / +1,3 [−1,6, +4,4] | 47,0 / +0,4 [−2,5, +3,3] |
| Snorkel LabelModel | 55,1 / 53,5 | +0,1 [−3,5, +3,7] | 77,4 / 74,6 | **−10,8 [−13,6, −8,0]** | 52,9 / +0,8 [−2,8, +4,4] | 49,0 / +2,3 [−1,4, +6,1] |
| Dawid-Skene (crowd-kit) | 52,7 / 52,4 | −1,1 [−3,9, +1,8] | 78,9 / 77,3 | **−8,1 [−10,7, −5,6]** | 53,3 / +1,1 [−1,9, +4,4] | 47,3 / +0,6 [−2,6, +4,0] |
| MACE (crowd-kit) | 52,4 / 52,8 | −0,6 [−3,3, +2,1] | 77,5 / 77,8 | **−7,6 [−10,0, −5,3]** | 52,4 / +0,3 [−2,6, +3,3] | 48,6 / +1,9 [−1,3, +5,2] |

Lectura:
- **Con la lista de 54, ninguna alternativa supera a lo publicado hoy.** Las que mejoran algo en B o L mejoran frente a la regla *sin* Deezer; contra lo publicado, disco a disco, la regresión queda en −0,7 [−3,8, +2,1] en B, −0,2 [−3,6, +3,3] en L y −2,4 [−4,0, −0,8] en A; LightGBM, casi igual (`r_contra_publicado.log`). Tampoco se puede asegurar que la regla gane en B o L.
- Snorkel, Dawid-Skene, MACE y los votos pierden con claridad en A. Parte de esa ventaja de hoy es el sesgo de A; en B y L solo empatan.
- **Con la lista mixta** las que aprenden y el voto simple con pistas nuevas apuntan por encima de lo publicado: voto simple +4,0 [+0,0, +7,8], LightGBM +2,8 [−0,6, +6,1], regresión +1,7 [−1,7, +5,0]. Ninguna lo asegura con holgura. Es una sola muestra de 181 discos, y los pesos y cortes de hoy se ajustaron para la lista de 54. Es motivo para repetir la prueba si se adopta esa lista, no para decidir ahora.
- Quitar Deezer de la regla cuesta 2,7 de F1 en B y 6 puntos de discos con género (91,0 → 85,1 %).
- En los 19 discos fuera de la lista, lo de hoy pone género al 32 % y las que usan pistas nuevas al 58 %: arrastran discos ajenos (19 discos, muy pocos para asegurar cuánto).
- **Dejar la regla y usar la regresión solo donde no hay género** nunca baja el F1 frente a lo publicado: +0,4 [+0,0, +1,1] en B, 0,0 en A, +1,6 [+0,0, +3,7] en L y +2,2 [+0,4, +4,2] con la lista mixta. El precio: pone género a más discos ajenos (58 % en vez de 32 % de 19).
- Techo: el género correcto ni siquiera está entre los candidatos en una cuarta parte de los casos (B 74,5 %, L 75,5 %, mixta 75,4 %; A 97,0 %). **Ninguna manera de decidir arregla eso; hacen falta pistas.** C da 60 % leyendo la reseña con Claude.

### 2.2 Lo que sí mejora: saber de qué fiarse
Los puntos de hoy no sirven como nota de confianza. La regresión sí ordena mejor lo bueno y lo malo (AP; más es mejor):

| | B | B, entrenando solo con A | A | L, 54 | L, mixta |
|---|---|---|---|---|---|
| Puntos de hoy (sin Deezer) | 62,7 | 62,7 | 84,7 | 60,6 | 52,5 |
| Regresión logística | 73,9 | 72,0 | 91,3 | 71,7 | 65,9 |
| Diferencia | [+8,0, +14,4] | [+6,4, +12,2] | [+4,7, +8,4] | [+6,7, +15,9] | [+8,7, +18,0] |
| LightGBM | 72,6 | 71,2 | 91,3 | 71,5 | 67,1 |

- Si solo se pone género al 60 % de los discos, la precisión en B pasa de 62 a 81 % (+19 [+11, +27]) y en A de 91 a 97 %. Los puntos de hoy tienen muchos empates, así que su corte es tosco.
- **Calibración en B** (distancia media entre confianza dicha y acierto; menos es mejor): puntos de hoy 21,0, Dawid-Skene 21,8, Snorkel 18,4, regresión 9,4. Se pasa de segura: cuando dice 74 % acierta 34 % (35 parejas). Recalibrar con isotónica la deja en 3,8. Entrenando solo con L, en la lista mixta, 1,9.
- **Recortar géneros flojos de lo publicado, dejando siempre uno:** entrenando con A y midiendo en B, con confianza ≥ 0,5 la precisión sube de 53,0 a 57,9 [+2,7, +7,3] y el F1 no se mueve (56,3; [−1,4, +1,7]). En A (entrenando con A y B) la precisión sube a 89,0 pero el F1 **baja** 4,3 [−6,1, −2,5].
- **Control que baja el entusiasmo:** quitando el mismo número de géneros por la cola del orden ya publicado, la regresión saca de +1 a +4 puntos de precisión en la lista de 54, pero **sin poder asegurarlo** ([−1,3, +4,4] en B con 15 %). Solo se asegura en la mixta quitando el 30 % ([+1,0, +10,1]).
- Impacto si se aplicara ≥ 0,5 al catálogo: tocaría 5.079 discos y quitaría 7.384 géneros (los que más, `indie-rock` 827, `alternative-rock` 542, `experimental-rock` 524).

### 2.3 Jerarquía y quedarse en la familia
Un solo género por disco, acierto de género / familia (sin género cuenta como fallo):

| | B | A | L, mixta |
|---|---|---|---|
| HiClass (por padre) | 62,8 / 80,1 | 88,2 / 94,3 | 40,9 / 65,4 |
| Regresión + pistas | 63,3 / 76,1 | 92,5 / 94,8 | 55,8 / 73,5 |
| Lo de hoy, publicado | 62,8 / 75,0 | 91,7 / 94,3 | 51,4 / 71,8 |

- HiClass no gana en género. En B acierta más la familia (80 frente a 75), con intervalos que se pisan, y en la mixta es el peor.
- Quedarse en la familia si se duda (B, regresión): exigiendo ≥ 0,7, el 68 % lleva género con 75 % de precisión y el 21 % solo familia, bien en el 60 % de 40 discos. Con la lista mixta y ≥ 0,5: 57 % con género al 74 %, 35 % solo familia, bien en el 71 % de 63. Los umbrales están vistos sobre los mismos discos: son orientación, no una regla lista.

## 3. Etiqueta nueva → género
322 alias de la lista escondidos uno a uno y 66 etiquetas ajenas que no deberían recibir género. **Los alias los escribió el propio proyecto: no es referencia neutral.**

| Método | Responde | Acierta | Pone género a ajenas |
|---|---|---|---|
| Palabras (hoy, primer paso) | 34 % | 81 % [74-88] | 6 % |
| Relación oficial de MusicBrainz, padre directo | 33 % | 86 % [79-92] | 3 % |
| **Palabras y, si no, MusicBrainz** | 57 % | 82 % [76-87] | 8 % |
| Aparición conjunta en todo MusicBrainz | 41 % | 83 % [77-89] | 39 % |
| Vectores bge-small ≥ 0,9 | 60 % | 85 % [80-90] | 20 % |
| **Acuerdo de 2 entre palabras, MB, conjunta y vectores** | 56 % | 92 % [88-96] | 14 % |

- La aparición conjunta en nuestros discos da lo mismo con y sin Deezer (responde 30 %, acierta 79 %).
- Wikidata, que ya está en producción, resolvió 452 etiquetas; MusicBrainz conoce 195 y difiere en 23.
- **En el catálogo real gana poco:** MB llevaría a un género 87 etiquetas que hoy no llegan a ninguno, pero solo daría género a 85 de los 2.408 discos sin él, casi todos por R&B contemporáneo o alternativo → `soul-blues`, que el proyecto trata como ajeno. Útiles: `post punk revival` → post-punk, `electro pop` → synth-pop, `c86` → indie-pop. Dudosas: `post industrial` → ebm.
- Por eso sirve para **proponer con las listas de ajenos y de correcciones mandando**, no para aplicar solo.

## 4. Pistas nuevas
### 4.1 Etiquetas (volcado de MusicBrainz ya bajado; licencia CC BY-NC-SA 3.0)
| Pista | Discos del catálogo con ella | Precisión A / B |
|---|---|---|
| Revistas (hoy) | 17,7 % | 78,7 / 52,0 |
| 3 primeras etiquetas del disco en MB (hoy) | 56,3 % | 81,0 / 58,5 |
| **3 primeras etiquetas del artista en MB** | 46,5 % | 80,7 / 63,0 |
| **Los otros discos del artista en MB (nueva)** | 60,8 % | 62,8 / 52,5 |
| Artistas parecidos | 55,0 % | 47,4 / 45,0 |
| Sello | 43,3 % | 33,5 / 36,5 |

- Donde ya hay fuentes aportan casi nada: sin artista ni otros discos de MB la regresión cambia −0,1 [−0,8, +0,6] en B y −1,0 [−1,8, −0,3] en A. Quitar revistas sí duele: −2,2 [−4,0, −0,7] y −4,1 [−5,8, −2,4].
- **Como relleno** (solo si hoy no hay género), sin contar los que solo existen por Deezer: etiquetas del artista en MB alcanzan 149 discos sin género, los otros discos del artista 466 y los parecidos 474; alguna, 923 de 2.345. Con confianza de la regresión ≥ 0,5 quedan 130.
- **El acierto del relleno está sin medir de verdad:** en B solo hay 17 discos sin género. Rellenar con etiquetas del artista en MB suma 0,0 en B, +0,5 [+0,0, +1,6] en L y +0,4 [+0,0, +1,1] con la mixta. Mirando al azar los rellenos de la regresión sin umbral hay disparates (jazz y rap con géneros de rock), los que vi, con confianza de 0,1 o menos.

### 4.2 Audio
- **Fragmento de 30 s de Deezer: no se puede.** III.8 prohíbe usar su contenido con IA, III.3 limita el audio a su reproductor y III.4 prohíbe copias. No he descargado nada suyo.
- **Probado** Discogs-EffNet con 400 estilos sobre 110 fragmentos libres de FMA (la referencia la pone cada artista, ruidosa): acierta el primer género 27 % [19-36], entre los tres primeros 49 % [39-59], familia 50 % [41-59]; decir siempre el más común da 15 %. Tarda 1,25 s por fragmento con un hilo y usa 408 MB: cabe en la máquina de GitHub. Acierta menos que las etiquetas y, sin audio legal de los discos, no tiene con qué trabajar.
- **Sin probar** (solo mirados): CLAP `larger_clap_music` 776 MB, Apache-2.0; MuQ-MuLan 2,65 GB, MERT 0,4-1,3 GB, MAEST 348 MB y OMAR-RQ 2,3 GB, todos de uso no comercial; musicnn 0.1.0, de 2019. Comparativa: https://arxiv.org/html/2509.06936

### 4.3 Conjuntos descargables
| Conjunto | Tamaño | Veredicto |
|---|---|---|
| [MusicBrainz derived](https://metabrainz.org/datasets/derived-dumps) | 516 MB (más 7 GB el principal) | sirve; dos por semana |
| [ListenBrainz](https://data.metabrainz.org/pub/musicbrainz/listenbrainz/fullexport/) | 107-111 GB; estadísticas 18 GB | no trae etiquetas y no cabe |
| [AcousticBrainz](https://acousticbrainz.org/download) | unos 30 GB | parado desde junio de 2022: ningún disco de 2025-2027 |
| [AcousticBrainz Genre](https://zenodo.org/records/2553414) | – | de 2018, no comercial; solo mirado |

## 5. Qué se puede asegurar con esta muestra
| Comparación, en B (188 discos) | Diferencia mínima de F1 que se vería | Discos para ver 2 / 3 / 5 puntos |
|---|---|---|
| Regresión contra la regla | 3,3 | 515 / 229 / 82 |
| Snorkel contra la regla | 4,9 | 1.130 / 502 / 181 |
| Voto simple contra la regla | 2,2 | 221 / 98 / 35 |

- Con L y la lista mixta harían falta unos 530 discos para ver 3 puntos de la regresión.
- Para dar la precisión de hoy con ±3 puntos: unos 540 discos a ciegas; con ±2, unos 1.200.
- Más discos etiquetados por Claude no quitan el sesgo de Claude. **Falta una muestra revisada por una persona.**

## 6. Alternativas miradas (versiones de PyPI, 26-dic-2026)
| Herramienta | Versión, fecha, licencia | Estado |
|---|---|---|
| [scikit-learn](https://pypi.org/project/scikit-learn/) | 1.10.0, 9-dic-2026, BSD | probada |
| [LightGBM](https://pypi.org/project/lightgbm/) | 4.7.0, 18-jul-2026, MIT | probada |
| [Snorkel](https://pypi.org/project/snorkel/) | 0.10.0, 27-feb-2024, Apache; exige torch | probada |
| [crowd-kit](https://pypi.org/project/crowd-kit/) | 1.4.2, 13-oct-2025, Apache | probados voto, Dawid-Skene, una moneda y MACE. Wawa falla con este scikit-learn; GLAD, demasiado lento |
| [HiClass](https://pypi.org/project/hiclass/) | 5.0.8, 19-abr-2026, BSD | probada |
| XGBoost 3.5.0, CatBoost 1.2.10, TabPFN 10.5.0, TabICL 2.2.1 | – | sin probar |
| FlyingSquid (2020), skweak 0.3.3 (2023) | – | sin probar; viejas |

Lo publicado encaja: BoxWRENCH (https://arxiv.org/abs/2501.07727) encuentra que el voto mayoritario y Dawid-Skene son de los mejores para combinar sin verdad, y que lo supervisado a menudo necesita más de 1.000 ejemplos limpios para igualar; aquí hay unos 550. Para traducir etiquetas, https://arxiv.org/abs/1907.08698 también saca lo mejor de mezclar relaciones entre géneros con un modelo.

## 7. Ganador por pieza
| Pieza | Ganador | Riesgo o duda |
|---|---|---|
| Decidir, lista de 54 | **Lo de hoy** (suma de puntos) | A lo favorece; en B y L es empate, no victoria clara |
| Decidir, lista mixta | **Sin decidir.** Apuntan mejor voto simple con pistas, LightGBM y regresión | una muestra de 181 discos; repetir si se adopta la lista |
| Nota de confianza por disco | **Regresión logística recalibrada**, sin Deezer | entrenada con respuestas de Claude; falta probarla dentro del programa |
| Recortar géneros flojos | **Sin decidir** | sube precisión, no F1; no gana con seguridad a cortar por el orden publicado |
| Jerarquía | **Lo de hoy**; HiClass no gana | quedarse en la familia, prometedor pero con umbral sin validar |
| Etiqueta nueva | **Palabras y luego MusicBrainz, o acuerdo de 2, como propuesta** | referencia no neutral; ganancia real pequeña; ajenos deben mandar |
| Discos que hoy no tienen género | **Regresión como relleno**, con confianza mínima | gana poco (+0,4 a +2,2 de F1), con 16-22 discos sin género por muestra (4 en A); mete género a más discos ajenos; el umbral (≥ 0,5: 130 discos) está sin validar |
| Pista nueva | **Etiquetas del artista en MB**, la que más acierta en B | donde ya hay fuentes no mejora la nota |
| Audio | **Ninguno** | sin audio legal de los discos |

## 8. Cómo se repite
Desde `/tmp/claude-0/s/053082893942/scratchpad/aud616/i`, con `OMP_NUM_THREADS=2 nice -n 15`:
`00_mb.py` → `01_votos.py 54` y `C` → `02_rasgos.py` → `03_sinverdad.py` → `04_decidir.py 10 AB 54` (también `10 L 54`, `10 L C`, `5 B 54`, `5 A 54`) → `10_jerarquia.py`, `11_ablacion.py`, `12_impacto.py`, `13_potencia.py`, `14_confianza.py`, `15_filtro.py`, `16_filtro_simple.py`, `18_contra_publicado.py`. Etiquetas: `05_etiquetas.py` y `17_mb_pendientes.py`, con `PYTHONPATH` del repositorio. Audio: `06`-`08b`; los fragmentos se borraron al acabar y `07_audio_baja.py` los vuelve a bajar. Salidas en `r_*.log` y `08.log`.

## 9. Sin probar
Referencia hecha por una persona; cualquier cambio dentro del programa real; juntar la lectura de Claude (C) con las etiquetas; otro peso para las etiquetas de ListenBrainz; acierto del relleno en discos sin género; CLAP, MuQ, MERT, MAEST y OMAR-RQ; XGBoost, CatBoost, TabPFN y TabICL; Wawa y GLAD.
