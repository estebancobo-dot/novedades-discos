# Servicios de «enriquecer» y cómo se decide que es el mismo disco (26-dic-2026)

Todo se repite desde `aud616/b/` con `export PYTHONPATH=/home/user/novedades-discos` y `python3 NN_*.py`.
53 peticiones a api.deezer.com (tope 60), a menos de 1 por segundo, sin aviso de límite. Ningún otro servicio de música.

## 0. Los puntos importantes
1. **Otro volumen por bueno: reproducido con Deezer real.** El código de hoy acierta 3 de 11 búsquedas de volúmenes; el parche de `copia/`, 11 de 11 (`17_codigo_real.py`).
   Causa: el parecido de letras (0,86) da 0,90-0,98 a «Volume I» y «Volume II»; además, la búsqueda exacta se queda con lo que haya y no llega a la libre (Amble, «Live from Dublin»: la exacta solo trae «II»; la libre trae el bueno, 779565921).
2. **Las canciones pueden venir de MusicBrainz**, no de Deezer: 17.629 discos (83,3 %) tienen su lista en el volcado que ya se baja, y 3.764 de los 4.966 sin canciones las ganarían. Licencia CC0.
3. **Condiciones de Deezer (27-oct-2026), leídas hoy en su página:** reservan el acceso a desarrolladores aprobados por Deezer y prohíben base de datos separada y copia local (§III.4: «not authorised to extract Content in order to make a separate database… nor to make any local copy of any Content») y usar su contenido con IA («not authorised to use any Content in connection with any artificial intelligence systems or large language models»).
   Hoy: el repositorio es **público**, la rama `datos` lleva `data/cache/etiquetas_extra.json` (22.352 listas de canciones y 13.029 fichas de Deezer) y la web publica las canciones y un buscador de ellas (`scraper/web/buscar.py:104`).
   `data/terminos.yaml` dice que la web «solo enseña título, artista y enlace/portada»: no es exacto. Es una decisión del usuario, no la he tomado.

## 1. Línea a línea
### scraper/servicios/deezer.py (210, entero)
| Líneas | Qué hace | Juicio |
|---|---|---|
| 1-13 | expresiones | correcto; `RX_COLAB` no parte por «;», «/» sin espacios, «×» ni «\|» (Aesop Rock × Blockhead, John Zorn; Flatlands) |
| 16-23 | artista principal, título sin edición | correcto; solo el PRIMER artista: con «Beatie Wolfe & Brian Eno» Deezer lo tiene en Brian Eno y no se encuentra |
| 26-39 | versión de búsqueda; mismo título escrito distinto | correcto. Subir la versión solo repite los «no está» sin foto: **un acierto falso no se vuelve a mirar nunca** |
| 42-44 | ¿es un adelanto? | correcto |
| 47-56 | cambiar de ficha | **FALLO reproducido**: vacía canciones, portada y enlace, pero se quedan `pistas`, `sello` y `fecha` del disco equivocado |
| 59-80 | sello y fecha | correcto; la ficha `/album` trae `upc` y se tira (l. 206) |
| 84-99 | cuándo reintentar | correcto |
| 101-117 | caché y caducidad | un acierto vale para siempre y **no guarda el título de Deezer** (`_ficha_deezer`, l. 170-173): no se puede comprobar después |
| 118-132 | búsqueda exacta y libre | **FALLO reproducido**: otro volumen (l. 129); no usa el número de canciones aunque viene en la respuesta |
| 133-140 | tercera búsqueda | misma falta; además ignora la preferencia álbum/sencillo y `mismo_titulo_escrito` |
| 141-149 | guardar | **FALLO reproducido** (ya apuntado, N9.671): «demasiado deprisa» (200 con `error` 4) queda como «no está» |
| 151-168 | enlace de MusicBrainz | correcto; l. 167 mismo fallo de cuota, reproducido |
| 175-193 | canciones | **FALLO reproducido, nuevo**: con un `error` guarda `[]` **para siempre** (`all()` de una lista vacía es verdadero) y **borra las que había**. En la caché hay 10 vacías; 4 son de discos nuestros (Leatherhead, Soul Glo, BASTION ROSE, Crumbling Ghost). No sé si vinieron de este error o de una respuesta vacía |
| 195-210 | ficha | correcto; no caduca nunca |

### scraper/servicios/discogs.py (62, entero)
| Líneas | Juicio |
|---|---|
| 12-24 | correcto; `dga:` guardado vacío no caduca (3.431 de 6.511): **reproducido** «aún no está» → nunca más |
| 25-29 | solo los 40 últimos del artista; un artista prolífico se queda sin el suyo (solo leído) |
| 30-33 | **FALLO reproducido**: otro volumen; no mira el año, que viene en la respuesta |
| 34-36 | **FALLO reproducido**: si la ficha falla (500, corte), se guarda «sin estilos» para siempre |
| 38-48 · 51-62 | correcto · correcto (la clave, en la cabecera) |

### scraper/servicios/wikidata.py (62, entero)
| Líneas | Juicio |
|---|---|
| 11-17 | lote de 50, el máximo oficial. Un 200 con `error` se lee como «sin entidades» |
| 19-30 | correcto |
| 32-40 | **FALLO reproducido**: un nombre de género que no llega se guarda como vacío para siempre y para todos. En los datos hay uno, `Q3071`, y lo llevan 49 artistas guardados (18 tienen menos nombres que géneros). Solo se piden nombres `en`; Wikidata usa también `mul`: posible causa, sin comprobar (API vetada desde aquí) |
| 42-46 | correcto |
| 48-62 | **FALLO reproducido**: si falla la petición de nombres, el artista queda con `[]` para siempre (el comentario de la l. 58 promete lo contrario, y solo se cumple para la primera petición) |

### theaudiodb.py (41) y tidal.py (34), enteros
| Líneas | Juicio |
|---|---|
| tadb 12-15, 17-35 | correcto |
| tadb 36-41 | **FALLO reproducido con respuesta inventada**: con dos artistas del mismo nombre coge el primero; admite pedir por identificador de MusicBrainz y no se usa |
| tidal 11-34 | correcto: 90 de 2.090 muertos (4,3 %); un 5xx o un bloqueo dejan el enlace |

### scraper/servicios/comun.py (110) e `__init__.py` (14), enteros
31-43, 45-60, 62-66, 94-124: correctos. 68-92 `_json`: **duda de diseño**, un 200 con `error` no es fallo para nadie; arreglarlo aquí cierra los cuatro casos de Deezer y el de Wikidata de una vez.

### scraper/bandcamp.py (137, entero)
| Líneas | Juicio |
|---|---|
| 22-34 · 36-56 | correcto · correcto; 404 y 410 definitivos |
| 58-84 | **FALLO reproducido**: «no está en la página del artista» se guarda como `{}` y no caduca. Hay 1.111 así; 826 son de discos nuestros y 816 siguen sin enlace a Bandcamp. No sé cuántos aparecerían al volver a mirar |
| 86-104 | **FALLO reproducido** (l. 98-101): otro volumen. En la caché: «Until I Reach the Sun» ⇐ «…Vol. 2», «Miley May 2026» ⇐ «Miley May 2025», «Far Out Country I» ⇐ «…I&II» |
| 95 | **reproducido con página inventada**: si `/music` enseña directamente el único disco (sin lista), no lo ve. En webs reales, solo leído |
| 106-137 | correcto; un 200 sin JSON-LD queda `{}` para siempre |

### scraper/portada_buscada.py (46, entero)
12-19 correcto. 22-46 correcto; `except Exception` (l. 38) calla cualquier error de programa, no solo de red.

### scraper/resenas.py (leído entero; auditada `leer_agregador`, 223-252)
| Líneas | Juicio |
|---|---|
| 225-230 | **FALLO reproducido, nuevo**: no recoge `ConnectionError` ni `Caida`. Como `enriquecer.py:93` lo llama lo primero, un corte de AnyDecentMusic deja al disco **sin Deezer, portada ni géneros** en esa carga. Afecta a 16 discos |
| 231-252 | correcto; una nota «8/10» se pierde (`float`), solo leído |

### scraper/util.py (155, entero)
| Líneas | Juicio |
|---|---|
| 18-32 | correcto; `ø ß æ ł þ` no se separan: «MØL» → `m l`. 132 discos llevan alguna; 62 sin Deezer (47 %, frente al 23 % general; parte son nombres raros que quizá no estén) |
| 35-39 | **FALLO reproducido**: sin límite de palabra; borra «(Help Me)», «(Alpine Sessions)», «(Colorado)» (por `lp` y `color`), y también «(Acoustic Version)» y «(Live version)», que son otra grabación. En lo publicado: 34 títulos con algo borrado, 7 dicen ser otra grabación, 0 choques hoy |
| 42-53 | correcto para inglés; 51 títulos y 36 artistas quedan en texto vacío y comparten clave |
| 56-66, 69-84, 129-155 | correcto |
| 90-126 | **duda**: «Spring 2027» y «Q1 2027» → 1-ene-2027; «13 Songs» → 13-ene-2027; «Friday» → 2-ene-2027. Con `dia_primero`, «2026-10-05» → 10-may (reproducido; la única fuente que lo usa escribe DD-MM-AAAA: hoy no daña) |

### Configuración
`data/config.yaml` 417-430: `similitud_minima` 0,86 no puede arreglar los volúmenes: subirla a 0,96 los quita, pero pierde nombres (tabla de abajo). Deezer 0,125 s (8/s).
`data/terminos.yaml`: ver punto 0.3; `data/volcados.yaml` baja artistas y grupos, no pistas.

### Qué NO comprueban las pruebas
Averías puestas a propósito, una a una, en una copia (`19_mutantes.py`; pruebas de estos servicios, no la batería entera). **No las caza ninguna:**
aceptar cualquier artista en Deezer · umbral de Deezer a 0,5 · tercera búsqueda sin comprobar nada · guardar un error como ficha · perder el adelanto · umbral de Discogs a 0,3 · TheAudioDB sin mirar el nombre · guardar un fallo de Wikidata (dos) · Bandcamp en otro dominio · Bandcamp 410 · portada: recordar un 500 · agregador: bloqueo sin recoger · `normalizar` sin quitar ediciones · `normalizar` sin «+».
Sí cazan: fecha del «no está» exacto, orden de Discogs, tope de TheAudioDB, Tidal 5xx, umbral de Bandcamp, portada de Bandcamp sin `/album/`, parecido de textos vacíos.
Tampoco hay prueba de: volúmenes en la búsqueda por nombre (solo por enlace), respuesta con `error` 4, corte de red en `leer_agregador`, número de canciones. `test_util.py` no prueba quitar paréntesis, «+», `ø/ß/ł` ni «Spring 2027».

## 2. Emparejar: la prueba
**Referencia.** La verdad no la pongo yo: la dan el enlace a Deezer que MusicBrainz tiene en cada disco y el código de barras.
- **A, 5.292 parejas de 3.109 discos:** candidatos que devolvió Deezer de verdad (búsquedas guardadas). 2.634 son el mismo y 2.658 no.
- **B, 8.335 parejas:** discos del mismo artista con título parecido, ambos en Deezer. 6.886 el mismo y 1.449 no. Nombres de MusicBrainz, no de Deezer: más fácil de lo real en los aciertos.
- Difíciles: 429 parejas que NO son el mismo y hoy se dan por buenas; en 254 solo cambia un número.
- Ruido: MusicBrainz tiene fichas dobles; varios de los «mal» que quedan (Wide Eyed, Roasted, Thrown Away) son el disco bueno.

| Método (umbral aprendido en 4/5, medido en 1/5) | Precisión | Encuentra | F1 | Difíciles mal | Números mal |
|---|---|---|---|---|---|
| **Hoy** (rapidfuzz ratio 0,86 + reglas) | 95,49 | 97,68 | 96,57 | 429 | 254 |
| Hoy + mismos números | 98,07 | 97,63 | 97,85 | 175 | 0 |
| **Propuesta** (+ artista contenido) | 98,07 | 97,88 | 97,98 | 175 | 0 |
| Propuesta sin adelantos | 99,18 | 97,62 | 98,39 | 74 | 0 |
| rapidfuzz ratio / token_sort (~0,96) | 98,43 | 97,2 | 97,8 | 141 | 0 |
| rapidfuzz WRatio | 98,43 | 97,45 | 97,94 | 141 | 0 |
| rapidfuzz token_set / partial | 94,7 / 94,5 | 99,5 | 97,0 | 207 / 229 | 50 / 70 |
| rapidfuzz y jellyfish Jaro-Winkler | 98,22 | 97,33 | 97,77 | 160 | 19 |
| jellyfish jaro / jaccard / metaphone | 98,4 / 98,3 / 96,3 | 97,3 / 96,5 / 96,3 | 97,9 / 97,4 / 96,3 | 141 / 148 / 311 | 0 / 3 / 170 |
| recordlinkage, solo (ECM) / logística | 94,6 / 96,9 | 98,4 / 98,3 | 96,5 / 97,6 | 353 / 166 | 187 / 0 |
| Logística con canciones | 98,51 | 98,82 | 98,67 | 66 | 0 |
| Bosque con canciones | 98,92 | 98,75 | 98,83 | 58 | 1 |
| **Boosting con canciones** | 98,96 | 98,94 | **98,95** | 57 | 1 |

Tiempo por pareja, con la máquina cargada (orientativo): hoy 84-123 µs, propuesta 148-171, rapidfuzz y jellyfish 2-27, boosting 263. Memoria: **no medida**.
`pares.txt` guarda la tabla entera; `08b.py` repite las dos filas de la propuesta.

En B el artista es siempre el mismo, así que los umbrales de artista aprendidos (0,50-0,65) no son de fiar fuera de esta prueba.

**Lo que cuenta: qué ficha se elige, disco a disco** (6.426 discos, `16_clas_disco.py`):
| | Bien | Mal | Sin saber | Nada |
|---|---|---|---|---|
| Hoy | 2.442 | 18 | 2.496 | 1.470 |
| + números | 2.442 | 16 | 2.490 | 1.478 |
| + números, a igualdad las mismas canciones | 2.446 | 14 | 2.488 | 1.478 |
| **Propuesta entera** | 2.469 | 14 | 2.513 | 1.430 |
| Boosting ≥0,5 | 2.486 | 14 | 2.499 | 1.427 |
| Boosting ≥0,9 | 2.466 | 11 | 2.470 | 1.479 |

La propuesta añade 48 discos: 23 confirmados, 0 desmentidos, 25 sin verdad conocida (los he leído y parecen buenos). La regla del «artista contenido» salió de mirar los aciertos del clasificador en estos mismos discos: falta medirla con otros.
**11 búsquedas reales de volúmenes** (misma respuesta de Deezer para todos): hoy, 3 con el código tal cual y 4 mirando solo la búsqueda libre; boosting, 10; propuesta, 11.

**Por identificador** (979 parejas con ficha completa; la verdad, solo el enlace):
| | Precisión | Encuentra | Mal |
|---|---|---|---|
| **Código de barras** | 100 | 96,1 | 0 |
| Fecha a 3 / 60 días | 99,1 / 99,1 | 86,2 / 92,1 | 7 / 8 |
| Mismo número de canciones | 98,2 | 92,2 | 15 |
| Nombre hoy / con números | 98,8 / 99,3 | 89,5 / 89,3 | 10 / 6 |
| **Código y, si no, nombre con números** | 99,3 | **99,8** | 6 |

El código de barras lo tiene MusicBrainz para 9.362 de 17.773 discos. Preguntar a Deezer `album/upc:CÓDIGO` funciona (6 de 8 conocidos), pero **no** rescata los que faltan: 2 de 24. No está en la documentación que se puede leer sin cuenta. Su sitio es comprobar, no buscar.
Duración total e ISRC: **sin probar** (la copia local no trae `track` ni `recording`).

**Las 75 parejas difíciles** (son de unir repetidos, sin canciones ni código; la respuesta es la de nuestras propias pruebas): hoy en servicios 46; con números 54; con números y versión 55; WRatio 46; token_set 44; decir siempre «distintos» 39. Ninguno sustituye a `consolidar.py` ahí.

### El arreglo probado (`parche.py`, sobre `copia/`)
1. Los números del título tienen que ser los mismos, se escriban como se escriban (II = 2 = Two); un año que solo pone uno no cuenta.
2. A igualdad, la ficha con las mismas canciones. Hay que pasar `pistas` desde `enriquecer.py:119`: hoy no se pasa.
3. Artista contenido en el otro («Suede» / «The London Suede») solo con el mismo título y ±1 canción.
Las 122 pruebas de estos servicios pasan con el parche (`19_mutantes.py` y el parche corren en copias; el repositorio no se ha tocado).
**Coste conocido:** de 6.847 fichas por nombre cuyo título sabemos, la regla rechaza 15: unas 9 equivocadas de verdad (Rome, Sferro ×2, Caustic, Waldgeflüster, Occams Laser VI, Ace Frehley 3⇐1, Hybryds, Ron Gallo) y unas 6 buenas («<3» de Skrillex, «Downward (LP2)», «ll» por «II» de Jesse Welles, Motörhead, Ian Parry, Pinkerton Raid). Estas se salvan con el enlace o el código.
**Lo ya guardado no se arregla solo:** 8.056 fichas por nombre no tienen su título guardado. Con 705 peticiones (nuestro título lleva número o las canciones no coinciden) se mira lo más probable, no todo: se escapa el que solo lleva número en Deezer y tiene las mismas canciones; pero «Live from Dublin» ⇐ «II» solo sale ahí por sus canciones (12 y 10).
La misma regla hace falta en `discogs.py:30`, `bandcamp.py:98` y `musicbrainz.py` `_elegir` (reproducido: «Fiend I» ⇐ «Fiend II», 0,98).

## 3. Servicios y volcados: qué daría cada dato (21.158 discos)
| Dato | Hoy | Sin cuenta nueva y gratis | Cubre con lo guardado | Condiciones |
|---|---|---|---|---|
| Canciones | 16.192, todas de Deezer | **MusicBrainz, tabla `track` del mismo volcado** | 17.629; gana 3.764. Mismo número de canciones que Deezer en 13.614 de 13.870 | [CC0](https://musicbrainz.org/doc/MusicBrainz_Database/Download) |
| Sello | 18.903 (4.647 de Deezer) | MusicBrainz ya se usa (12.078) | solo 55 más; 281 de los de Deezer | CC0 |
| Portada | 20.193 | Cover Art Archive ya se usa (16.358) | 2 más; 54 de las 2.312 de Deezer | [sin límite publicado](https://musicbrainz.org/doc/Cover_Art_Archive/API); las tablas, CC BY-NC-SA |
| Enlaces | Deezer 16.259, Bandcamp 11.461, Apple 7.925, Spotify 7.050 | MusicBrainz ya se usa | Bandcamp 10.277, Apple 7.867, Spotify 7.011, Deezer 6.639, Tidal 5.956, Discogs 3.378 | CC0 |
| Fecha | 20.168 exactas (1.072 de Deezer) | MusicBrainz ya se usa | 17.444 con día | CC0 |
| Género | Deezer 4.697, Discogs 2.046, Wikidata 1.171, TheAudioDB 711 (discos con alguna) | ListenBrainz, Wikidata, Discogs: medidos en N9.670 y N9.672 | no repetido | [ListenBrainz](https://metabrainz.org/datasets/postgres-dumps) y [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access), CC0; etiquetas de MusicBrainz, NC |

- [Deezer](https://developers.deezer.com/termsofuse): no comercial, sin copia ni base de datos, sin IA. Sus páginas de la API piden cuenta: el límite de 50 cada 5 s sale de terceros.
- Discogs: página oficial vetada desde aquí; según el buscador, volcados mensuales CC0 y datos «restringidos» en la API ([condiciones](https://support.discogs.com/hc/en-us/articles/360009334593)).
- [TheAudioDB](https://www.theaudiodb.com/docs_terms_of_use.php): deja copiar lo que da su API; [30 por minuto](https://www.theaudiodb.com/free_music_api).
- ListenBrainz por volcado: su página no dice que traiga fechas ni etiquetas de discos.

## 4. Peticiones por lote
| Servicio | Lote según su documentación | Ahorro |
|---|---|---|
| MusicBrainz | volcado; en la API, [búsqueda de hasta 100](https://musicbrainz.org/doc/MusicBrainz_API/Search) | por volcado, 0 llamadas; ya se hace |
| ListenBrainz `metadata/release_group` | [lista de identificadores](https://listenbrainz.readthedocs.io/en/latest/users/api/metadata.html); 1.000 en su código | 17.773 discos: 18 llamadas en teoría, unas 90 si la dirección no puede pasar de 8.000 letras (cálculo, sin probar) |
| Wikidata | 50 | ya se hace: 2.305 artistas, 47 llamadas |
| Deezer | no he encontrado ninguno (documentación con cuenta) | canciones de MusicBrainz: hasta 13.865 listas menos en frío; la ficha ya trae ≤25 canciones |
| Discogs, TheAudioDB, Tidal, Cover Art Archive | ninguno documentado (Discogs y Tidal, sin leer su página) | 0 |

En la última carga: Deezer 846 peticiones de verdad, Discogs 332, TheAudioDB 207, Tidal 165, Wikidata 6.

## 5. Alternativas (PyPI, comprobado hoy)
| Librería | Versión y fecha | Licencia | |
|---|---|---|---|
| [rapidfuzz](https://pypi.org/project/rapidfuzz/) | 4.0.1, 18-dic-2026 (usamos 3.14.7) | MIT | probada la 3.14.7 |
| [jellyfish](https://pypi.org/project/jellyfish/) | 1.3.0, 16-oct-2026 | MIT | probada |
| [recordlinkage](https://pypi.org/project/recordlinkage/) | 0.16, 20-jul-2023 | BSD | probada; parada desde 2023 |
| [scikit-learn](https://pypi.org/project/scikit-learn/) | 1.10.0, 9-dic-2026 | BSD | probada |
| [dedupe](https://pypi.org/project/dedupe/) | 3.0.3, 15-ago-2024 | MIT | solo mirada |
| [splink](https://pypi.org/project/splink/) | 5.0.0, 28-sep-2026 | MIT | descartada antes (N9.675) |
| [deezer-python](https://pypi.org/project/deezer-python/) | 8.0.0, 7-nov-2026 | MIT | solo mirada |
| [musicbrainzngs](https://pypi.org/project/musicbrainzngs/) | 0.7.1, 11-ene-2020 | BSD | solo mirada; parada |

## 6. Ganador por pieza
| Pieza | Ganador | Riesgo |
|---|---|---|
| Emparejar con Deezer | enlace de MusicBrainz → nombre + mismos números + canciones, y el código de barras para comprobar | unas 6 fichas buenas rechazadas de 6.847 |
| Clasificador (boosting) | segundo: 17 aciertos conocidos más que la regla, iguales errores | añade scikit-learn y un modelo que reentrenar; falla un volumen real (lo deja vacío) |
| Métrica de texto | la de hoy (rapidfuzz ratio) | cambiar de métrica o de librería no arregla nada que no arreglen los números |
| Canciones | MusicBrainz por volcado, Deezer de reserva | **sin probar**: títulos y duraciones; solo comparado el número de canciones |
| Sello, portada, fecha, enlaces | lo de hoy | — |
| Errores con 200 | tratarlos en `comun._json` | **sin probar** |

## 7. Qué no demuestra esto
- La mitad de los candidatos de Deezer no tiene verdad conocida («sin saber»); los porcentajes son de los que MusicBrainz enlaza, que son los más conocidos.
- Las respuestas guardadas no llevan fecha de petición (los ficheros que miré son del 12-dic); las reales de hoy salen desde esta máquina: Deezer puede enseñar otra cosa en otro país.
- El parche no se ha pasado por una carga entera ni por la batería completa.
- Leídos enteros: los 11 ficheros de la tabla y `enriquecer.py`. **No enteros:** `consolidar.py`, `musicbrainz.py`, `http.py`, `lectores.py`, `radar.py`, `detalles_mb.py` (solo las funciones que tocan esta parte). De las pruebas, leídos `test_servicios*`, `test_deezer_generos`, `test_enriquecer_*`, `test_resenas` y `test_util` (en `pasos`, `datos` y `resenas`, las líneas muy largas salieron cortadas). Sin leer: `test_portadas` y las demás que solo usan `util`.
