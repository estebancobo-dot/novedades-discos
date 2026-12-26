# Géneros: qué clasificación usar (propuesta; no se ha cambiado nada del proyecto)

26-dic-2026. Discos: los 21.158 de `rec/data/discos`. Scripts y salidas en esta misma carpeta (`scripts/`, `sal*.txt`).

## 1. Recomendación

**Diseño C, mixto: el árbol de géneros de MusicBrainz pone los nombres y los padres; el proyecto solo guarda qué ramas enseña y a partir de cuántos discos.**
Quedan 9 familias y 96 subgéneros (hoy 54). Se elige por mantenimiento, por nombres y por colocación; **no porque acierte más: en acierto empata con lo de hoy** (sección 5).

Lo que deja de decidirse a mano: nombres, padres, qué género va dentro de cuál y cuáles se enseñan. Lo que sigue siendo decisión nuestra, y cabe en una página:
1. Las 8 ramas que se enseñan: rock, metal, punk, folk, country, blues, pop, electronic. Las demás (hip hop, r&b, jazz, classical, reggae) no son del proyecto.
2. El corte: un género tiene filtro si suma 10 artistas distintos en cada año y al menos el 3 % de los discos de su familia, o si su nombre ya se lee en los filtros que el usuario aprobó el 5-dic.
3. Rock pasa del 30 %, así que su rama mayor, «alternative rock», sale como familia propia.
4. Seis palabras que MusicBrainz trata como género y no sirven de filtro: instrumental, dance, progressive, psychedelic, gothic, avant-garde.
5. Cuando MusicBrainz no da padre (americana, singer-songwriter, dark wave, ambient, industrial, experimental, drone…): el que da Wikipedia y, si tampoco, la familia con la que ese género comparte la mitad o más de sus discos.
6. Cuando da dos padres (metalcore, country rock, blues rock…): el que más convive con él en nuestros discos.
7. La tabla de grafías que ya tenemos (alias y `mapeo_etiquetas.csv`), solo para lo que MusicBrainz no conoce («hardcore», «goth», «Singer & Songwriter»).

## 2. Candidatas mantenidas por otros

| Lista | Tamaño y niveles | Quién la mantiene | Última actualización | Licencia | Comprobado |
|---|---|---|---|---|---|
| [MusicBrainz](https://data.metabrainz.org/pub/musicbrainz/data/fullexport/20261226-002605/) | 2.233 géneros, 976 alias; 1.613 lazos de subgénero, 182 «mezcla de», 1.765 «influido por»; hasta 6 niveles | Fundación MetaBrainz y su comunidad | 22-dic-2026 (129 géneros tocados en 2026) | CC0 (fichero COPYING del volcado) | Sí: tablas `genre` y `l_genre_genre` del volcado del 26-dic |
| Discogs | 15 géneros y 499 estilos en la lista publicada; 2 niveles | Discogs y su comunidad | La [copia usada](https://essentia.upf.edu/models/classification-heads/genre_discogs519/genre_discogs519-discogs-maest-30s-pw-519l-1.json) es de enero de 2025; en nuestras respuestas guardadas hay nombres que no están en ella (Alt-Pop, Slowcore, Blackgaze, Britpop…) | Volcados CC0 según [este registro](https://projects.dharc.unibo.it/musow/view-1635268063-582466) | En parte: la web está vetada |
| Wikipedia, árbol de [beets](https://github.com/beetbox/beets/blob/master/beetsplug/lastgenre/genres-tree.yaml) | 795 nombres, 21 raíces, hasta 6 niveles | Programa beets | 16-jul-2026 | MIT | Sí. Su documentación dice que la lista (no el árbol) sale de Wikipedia |
| Wikidata | Sin contar; 2.206 de los 2.233 géneros de MusicBrainz enlazan a su ficha | Wikimedia | — | — | No: vetada, y en lo guardado no hay cadenas de «subclase de». Solo pude medir 609 nombres guardados, elegidos por nuestros artistas |
| Deezer | 68 nombres vistos en lo guardado; plano | Deezer | — | Propietaria | Solo lo guardado |
| Apple Music | 59 nombres vistos | Apple | — | Propietaria | Solo lo guardado |
| Bandcamp | MusicBrainz enlaza 35 géneros a sus páginas | Bandcamp | — | Propietaria | No: vetada |
| [FMA](https://github.com/mdeff/fma) | 163, 16 raíces, 5 niveles | Conjunto académico | 2017, congelado | CC BY 4.0 | Sí |
| [SoundStock](https://huggingface.co/datasets/SoundStock/soundstock.com-music-genres-taxonomy) | 1.642, 24 raíces, 3 niveles | Una empresa | 11-ene-2026 | MIT | Sí |
| [AcousticBrainz Genre](https://zenodo.org/records/2553414) | 4 listas; la mayor, 21 géneros y 745 subgéneros | UPF | 29-oct-2018, congelado | CC BY-NC-SA 4.0; la parte de AllMusic, solo investigación | Ficha, sin descargar |
| [MuMu](https://zenodo.org/records/831189) | Sin contar | UPF | 14-jul-2017, congelado | CC BY 4.0 | Ficha |
| [WASABI](https://zenodo.org/records/5603369) | [528 géneros](https://arxiv.org/pdf/1912.02477) | Proyecto académico | 9-dic-2020 | CC BY-NC 4.0 | Ficha |
| [MGPHot](https://zenodo.org/records/15372063) | Canciones de éxito 1958-2022, con rasgos musicales | Conjunto académico | 1-jun-2025 | CC BY-NC-ND 4.0 | Ficha; no la vi como lista de géneros |
| Every Noise | 6.291 géneros, plano | Una persona | Congelada: su autor perdió el acceso a los datos de Spotify en dic-2023 y Spotify retiró esos géneros | Sin licencia vista | **Descartada.** Descargué su portada antes de leer su `robots.txt`, que lo prohíbe; borré la copia y no se usó para medir |

Solo MusicBrainz reúne lista grande, árbol, licencia libre, cambios este mes y uso directo: ya es la fuente que más etiquetas nos da.

**Bajarlo es barato:** `scripts/rango_mb.py` lee solo los trozos del volcado de 7,9 GB donde están los géneros (unos 15 MB, segundos). Las dos tablas ocupan 0,4 MB.

## 3. Medido con nuestros discos, sin alias a mano

147.155 etiquetas, 22.992 distintas; el 37 % no es género en ninguna lista (nombres, fechas, «Reviews», notas).

| Lista | Etiquetas reconocidas | Discos con género | … más fino que la familia | Géneros con 10 discos en 2025 y en 2026 | Rama mayor (discos) |
|---|---|---|---|---|---|
| **MusicBrainz** | **56,2 %** | **95,9 %** | **82,4 %** | **341** | rock 10.711 |
| Discogs | 42,2 % | 92,1 % | 86,8 % | 180 | Rock 14.864 |
| Wikipedia (beets) | 43,3 % | 93,9 % | 80,8 % | 224 | rock 13.727 |
| SoundStock | 43,8 % | 93,9 % | 80,5 % | 179 | Rock 9.160 |
| FMA | 28,3 % | 86,2 % | 63,2 % | 84 | Rock 11.743 |
| Wikidata (guardado) | 32,6 % | 83,8 % | sin medir | sin medir | — |
| Deezer (guardado) | 18,1 % | 69,9 % | plana | — | — |
| La nuestra, solo nombres | 27,9 % | 75,0 % | 62,0 % | 56 | rock 6.749 |
| La nuestra con sus alias a mano | 43,0 % | 94,5 % | — | — | — |

- MusicBrainz tiene ventaja de origen: el 57 % de nuestras etiquetas salen del campo que junta MusicBrainz y Bandcamp. En las de revistas empata con nuestros alias a mano: 24 % frente a 23 %.
- Concentran demasiado: «rock» en MusicBrainz (51 % de los discos) y sobre todo en Discogs (70 %, porque mete dentro metal y punk). Por eso ninguna sirve tal cual como filtro de primer nivel.
- Hay etiquetas infladas por pocos artistas: «jamgrass» y «progressive bluegrass» (96 discos son de Magoo), «barber beats» (504 discos, 159 artistas). Por eso el corte cuenta artistas y no discos.

## 4. Los 54 de hoy, uno a uno

50 de 54 existen con ese nombre en MusicBrainz y 2 más con uno parecido (hardcore punk, glam), 41 en Discogs y 46 en Wikipedia. El padre coincide con MusicBrainz en 38; en 10 es otro, 4 no tienen padre allí y 2 no existen en ninguna (los dos «hard rock»).

| Hoy (id) | Familia de hoy | Discos | MusicBrainz: camino | Discogs | Wikipedia | ¿Mismo padre que en MusicBrainz? | Qué le pasa |
|---|---|---|---|---|---|---|---|
| country-pop | country | 157 | country pop < country | NO | country pop < country | sí | Se parte: «country pop» y «contemporary country» son dos géneros en MusicBrainz |
| traditional-country | country | 56 | traditional country < country | NO | NO | sí | Sobra como filtro: 56 discos y el nombre solo lleva 12; queda en Country |
| outlaw-country | country | 64 | outlaw country < progressive country < country | NO | outlaw country < country | sí | Bien; red dirt no llega a 10 al año por separado |
| country-rock | country | 160 | country rock < country | Country Rock [Rock] | country rock < country | sí | Bien |
| americana | country | 888 | americana | NO | americana < country | sin padre allí | Bien; MusicBrainz no le da padre, Wikipedia lo pone en country |
| alt-country | country | 235 | alternative country < country | NO | alternative country < country | sí | Bien (nombre completo: alternative country) |
| bluegrass | country | 289 | bluegrass < country | Bluegrass [Folk, World, & Country] | bluegrass < country | sí | Bien; ojo, 96 de sus discos son grabaciones de un solo artista (Magoo) |
| contemporary-folk | folk | 2076 | contemporary folk < folk | NO | contemporary folk < folk | sí | Mal hecho: es el género «folk» entero con nombre de subgénero; quien solo dice «folk» queda en la familia |
| indie-folk | folk | 609 | indie folk < contemporary folk < folk | NO | indie folk < folk | sí | Se parte: indie folk y folk pop |
| folk-rock | folk | 374 | folk rock < rock | Folk Rock [Rock] | folk rock < rock | no: rock | Padre distinto: rock en MusicBrainz, Discogs y Wikipedia |
| singer-songwriter | folk | 999 | singer-songwriter | NO | singer-songwriter | sin padre allí | Bien; MusicBrainz no le da padre, convive con folk (62 %) |
| blues-rock | blues | 328 | blues rock < blues | Blues Rock [Rock] | blues rock < blues | sí | Bien (mezcla de blues y rock) |
| electric-blues | blues | 112 | electric blues < blues | Electric Blues [Blues] | electric blues < blues | sí | Bien |
| acoustic-blues | blues | 101 | acoustic blues < blues | NO | NO | sí | Bien, pequeño |
| soul-blues | blues | 495 | soul blues < blues | NO | soul blues < blues | sí | Mal: 386 de sus 495 discos no llevan ninguna etiqueta de blues; son R&B y soul |
| aor | hardrock | 171 | aor < rock | AOR [Rock] | NO | no: rock | Bien; padre rock |
| classic-hard-rock | hardrock | 712 | NO | NO | NO | no existe | No existe en ninguna; es «hard rock» |
| modern-hard-rock | hardrock | 48 | NO | NO | NO | no existe | No existe en ninguna y tiene 48 discos; se reparte entre alternative rock y hard rock |
| glam-sleaze | hardrock | 108 | (≈) glam | Glam [Rock] | NO | sin padre allí | No existe junto; glam metal (72) cuelga de hard rock y glam rock (82) de rock |
| southern-rock | hardrock | 87 | southern rock < rock | Southern Rock [Rock] | southern rock < rock | no: rock | Bien; padre rock |
| stoner-rock | hardrock | 234 | stoner rock < hard rock < rock | Stoner Rock [Rock] | stoner rock < heavy metal < rock | sí | Bien; hijo de hard rock |
| prog-rock | hardrock | 725 | progressive rock < rock | Prog Rock [Rock] | progressive rock < rock | no: rock | Bien; padre rock en las tres, no hard rock |
| heavy-metal | metal | 760 | heavy metal < metal | Heavy Metal [Rock] | heavy metal < rock | sí | Se parte: power metal (271) es hermano, no parte |
| thrash | metal | 311 | thrash metal < metal | Thrash [Rock] | thrash metal < heavy metal < rock | sí | Se parte: groove metal es hermano |
| symphonic-metal | metal | 263 | symphonic metal < metal | Symphonic Metal [?] | symphonic metal < heavy metal < rock | sí | Se parte en tres hermanos sin relación entre sí: sinfónico, gótico y folk metal |
| death-metal | metal | 1015 | death metal < metal | Death Metal [Rock] | death metal < heavy metal < rock | sí | Bien; ganan sitio propio el melódico y el técnico |
| black-metal | metal | 920 | black metal < metal | Black Metal [Rock] | black metal < heavy metal < rock | sí | Bien; gana sitio propio el atmosférico |
| doom-metal | metal | 757 | doom metal < metal | Doom Metal [Rock] | doom metal < heavy metal < rock | sí | Se parte: sludge (296) y stoner metal (211) son hermanos |
| grindcore | metal | 194 | grindcore < hardcore punk < punk rock < punk | Grindcore [Rock] | grindcore < punk rock < rock | sí | Bien; mezcla de metal y hardcore punk (padre discutible) |
| progressive-metal | metal | 378 | progressive metal < metal | Progressive Metal [Rock] | progressive metal < heavy metal < rock | sí | Bien |
| metalcore | metal | 474 | metalcore < hardcore punk < punk rock < punk | Metalcore [Rock] | metalcore < heavy metal < rock | sí | Se parte: deathcore (187) |
| alternative-metal | metal | 442 | alternative metal < metal | Alternative Metal [?] | alternative metal < heavy metal < rock | sí | Se parte: nu metal es hijo suyo; industrial metal (155) es otra cosa |
| post-metal | metal | 146 | post-metal < metal | Post-Metal [Rock] | post-metal < heavy metal < rock | sí | Bien |
| alternative-rock | rock | 1410 | alternative rock < rock | Alternative Rock [Rock] | alternative rock < rock | sí | Bien; grunge (288) es hijo suyo |
| classic-rock | rock | 148 | classic rock < rock | Classic Rock [Rock] | classic rock < rock | sí | Bien, aunque es una época y no un estilo |
| psychedelic-rock | rock | 1012 | psychedelic rock < rock | Psychedelic Rock [Rock] | psychedelic rock < rock | sí | Se parte: krautrock (202) no es hijo suyo; space rock sí |
| post-rock | rock | 399 | post-rock < rock | Post Rock [Rock] | post-rock < alternative rock < rock | sí | Se parte: math rock (105) es hermano |
| experimental-rock | rock | 1334 | experimental rock < rock | NO | experimental rock < rock | sí | Mal: 425 de 1.334 no llevan ninguna etiqueta que diga «rock»; art rock, noise rock, experimental y noise son cosas distintas |
| punk | punkgarage | 959 | punk | Punk [Rock] | NO | sí | Es la familia; el género con nombre propio es punk rock |
| hardcore | punkgarage | 432 | (≈) hardcore punk < punk rock < punk | Hardcore [Electronic/Rock] | hardcore < electronic | sí | Bien (hardcore punk); «hardcore» a secas en Discogs también es electrónica |
| post-hardcore | punkgarage | 524 | post-hardcore < punk | Post-Hardcore [Rock] | post-hardcore < hardcore punk < punk rock < rock | sí | Se parte: emo (346) |
| pop-punk | punkgarage | 265 | pop punk < punk rock < punk | Pop Punk [Rock] | pop punk < punk rock < rock | sí | Bien |
| post-punk | punkgarage | 650 | post-punk < rock | Post-Punk [Rock] | post-punk < rock | no: rock | Padre distinto: rock en las tres |
| garage-rock | punkgarage | 538 | garage rock < rock | Garage Rock [Rock] | garage rock < rock | no: rock | Se parte: rock and roll y rockabilly son otra rama; padre rock |
| indie-rock | indiepop | 2607 | indie rock < alternative rock < rock | Indie Rock [Rock] | indie rock < alternative rock < rock | sí | Bien; hijo de alternative rock. Lo-fi (570) gana sitio propio |
| indie-pop | indiepop | 1818 | indie pop < pop | Indie Pop [Pop] | indie pop < alternative rock < rock | sí | Se parte: alternative, art y bedroom pop |
| shoegaze | indiepop | 735 | shoegaze < alternative rock < rock | Shoegaze [Rock] | shoegaze < alternative rock < rock | sí | Se parte: dream pop (566) es hermano |
| pop-rock | indiepop | 751 | pop rock < pop | Pop Rock [Rock] | pop rock < rock | sí | Se parte: power pop es hijo suyo |
| new-wave | indiepop | 222 | new wave < rock | New Wave [Electronic/Rock] | new wave < rock | no: rock | Bien; padre rock |
| synth-pop | synthdark | 559 | synth-pop < pop | Synth-pop [Electronic] | synth-pop < electronic rock < electronic | no: pop | Se parte: electropop (298); padre pop en MusicBrainz, electrónica en Discogs |
| synthwave | synthdark | 2145 | synthwave < electronic | Synthwave [Electronic] | synthwave < new wave < rock | sí | Mal: 1.530 de 2.145 no llevan ninguna etiqueta de synthwave; son vaporwave, chillwave y dungeon synth |
| darkwave | synthdark | 510 | dark wave | Darkwave [Electronic] | dark wave < electronic rock < electronic | sin padre allí | Bien; coldwave es hijo de post-punk en MusicBrainz |
| ebm | synthdark | 731 | ebm < post-industrial < industrial | EBM [Electronic] | NO | no: post-industrial | Mal: «industrial» (617) manda y EBM (243) es el pequeño |
| goth-rock | synthdark | 242 | gothic rock < rock | Goth Rock [Rock] | gothic rock < post-punk < rock | no: rock | Bien como género; padre rock, no electrónica |

**Los fallos claros**
- **Synthwave es un cajón**: 1.530 de sus 2.145 discos no llevan ninguna etiqueta de synthwave. Son sobre todo vaporwave (Visible Cloaks — Paradessence), chillwave (Robert Schroeder — Relaxesizer) y dungeon synth (Fief — VII).
- **Soul-blues es R&B**: 386 de 495 no llevan ninguna etiqueta de blues (Erika de Casier — Lifetime, The Weeknd — Hurry Up Tomorrow, Joy Crookes — Juniper).
- **Experimental-rock recoge lo que no es rock**: Merzbow — Sporangium, Peter Gregson, John Zorn — Prolegomena.
- **Folk es la familia disfrazada de subgénero**, y además recibe música clásica: un disco de piano de Liszt (Fülöp Ránki — Legends, Prayers…) sale hoy como folk.
- **Hard rock clásico y Hard rock actual no existen en ninguna lista**; el segundo tiene 48 discos.

**Lo que falta y tiene discos:** ambient (1.106), vaporwave (1.214), downtempo (359), drone (325), dark ambient (290), electronica (264), techno (180). Fuera de nuestro alcance, pero hoy dentro con otro nombre: hip hop, jazz y R&B.

## 5. Los diseños, con los mismos discos

A = lista de hoy corregida (71 subgéneros; `corregida()` en `scripts/disenos.py`). B = árbol tal cual, corte por número. C = mixto. Mismos pesos por fuente y misma regla (hasta 4, con la mitad de puntos que el primero).

| Diseño | Subgéneros | Con subgénero | Al menos familia | Ajeno (fuera) | Sin nada | Familia mayor |
|---|---|---|---|---|---|---|
| Hoy | 54 | 88,6 % | 94,7 % | 0,6 % | 4,8 % | Indie 23,4 % |
| A corregida | 71 | 87,9 % | 94,1 % | 0,5 % | 5,5 % | Synth y electrónica 24,9 % |
| B, corte 50 al año | 101 en 63 familias | 80,5 % | 95,9 % | — | 4,1 % | rock 39,9 % |
| B, corte 100 al año | 61 en 64 familias | 76,4 % | 95,9 % | — | 4,1 % | rock 39,5 % |
| C, 3 % sin más | 77 | 77,4 % | 89,9 % | 5,7 % | 4,4 % | rock 23,9 % |
| **C propuesto** | 96 (99 antes de quitar 3 que no llegan a 10) | 81,0 % | 91,8 % | 4,4 % | 3,7 % | rock 25,9 % |

El «con subgénero» de hoy está hinchado: cuenta como subgénero decir solo «folk» o solo «punk». En C esos discos salen en su familia.

**Acierto**

| Diseño | 352 de la referencia de 365: precisión | 188 a ciegas con la lista de hoy: precisión | 203 con palabras libres: coincidencia exacta (F1) | Los mismos 203, contando padres (F1) | Diferencia con hoy (95 %) |
|---|---|---|---|---|---|
| Hoy | 90,1 % | 53,0 % | 49,1 | 55,9 | — |
| A corregida | 89,1 % | 51,2 % | 45,7 | 53,7 | −2,2 (−3,7 a −0,8) |
| B 50 | 82,3 % | 55,7 % | 39,7 | 54,9 | −1,0 (−4,2 a +2,0) |
| B 100 | 83,4 % | 57,9 % | 39,4 | 53,3 | −2,6 (−6,2 a +1,0) |
| C 3 % sin más | 84,1 % | 56,8 % | 39,8 | 53,4 | −2,5 (−5,6 a +0,7) |
| **C propuesto** | 85,1 % | 56,4 % | 42,7 | 55,5 | **−0,4 (−3,2 a +2,4)** |

**Cómo se compensa la ventaja de lo de hoy**
- La referencia de 365 se hizo revisando lo que daba la lista de hoy; por eso hoy «acierta» el 90 % en ella y el 53 % en la hecha a ciegas. Cada subgénero de hoy se tradujo a los géneros de cada diseño por sus nombres y alias, y se restó lo que saldría al azar (cambia unos 2 puntos).
- Etiqueté 203 discos con palabras corrientes, sin lista delante, a partir de la frase de la reseña y de lo que sé del artista (`libre.txt`), antes de ver lo que decía cada diseño.
- La última medida cuenta también los padres, para no castigar al más fino ni premiar cajones anchos. A los subgéneros compuestos de hoy se les cuenta la parte del nombre que mejor encaja, lo que los favorece.

**Qué no se puede concluir**
- Que C acierte más. En coincidencia exacta gana hoy (49,1 frente a 42,7), en parte porque un cajón como «synthwave» es más fácil de acertar; contando padres, empatan.
- Las tres referencias las hizo Claude. La libre la hice yo después de ver el árbol de MusicBrainz, y sus palabras se le parecen.
- Probé 13 variantes sobre los mismos 203 discos y la propuesta se afinó mirando sus fallos: su cifra es optimista.
- La regla de «ajenos» de C no está fina (sección 6).

Otra medida que no necesita referencia, si revistas y MusicBrainz coinciden en el mismo disco (1.500 discos): todos los diseños dan 89-91 %. No separa.

## 6. Qué vería la persona

- **Rock** (22): hard rock, post-punk, progressive rock, psychedelic rock, folk rock, garage rock, post-rock, experimental rock, art rock, new wave, noise rock, stoner rock, gothic rock, classic rock, aor, krautrock, coldwave, space rock, southern rock, math rock, desert rock, glam
- **Electrónica** (15): experimental, vaporwave, ambient, industrial, synthwave, dark wave, downtempo, noise, drone, dark ambient, chillwave, electronica, ebm, electro, techno
- **Rock alternativo e indie** (6): indie rock, alternative rock, dream pop, shoegaze, lo-fi, grunge
- **Metal** (21): black metal, death metal, heavy metal, doom metal, metalcore, progressive metal, alternative metal, thrash metal, power metal, sludge metal, post-metal, melodic death metal, atmospheric black metal, symphonic metal, deathcore, gothic metal, nu metal, stoner metal, technical death metal, groove metal, folk metal
- **Pop** (9): indie pop, pop rock, synth-pop, alternative pop, electropop, art pop, bedroom pop, power pop, dance-pop
- **Folk** (4): singer-songwriter, contemporary folk, indie folk, folk pop
- **Country** (7): americana, bluegrass, alternative country, country rock, country pop, contemporary country, outlaw country
- **Punk** (8): punk rock, hardcore punk, emo, post-hardcore, pop punk, grindcore, screamo, deathrock
- **Blues** (4): blues rock, electric blues, acoustic blues, soul blues

Los nombres están en inglés, como en MusicBrainz; los españoles y las descripciones habría que escribirlos o conservar los de hoy. En B, la persona vería 63 familias sueltas (americana, ambient, dark wave, drone…), rock con el 40 % y también jazz, hip hop o clásica. En A vería lo de hoy con los cajones partidos.

**Qué discos cambian** (hoy → C)
- 17.836 conservan una familia equivalente; 1.318 cambian de familia; 941 quedan fuera por ajenos.
- 1.193 pierden el subgénero y se quedan en la familia (Megan Moroney o Deborah Rose, si sus etiquetas solo dicen «country» o «folk»); 185 pierden todo, sobre todo soul (Stone Foundation, Baby Rose); 193 sin subgénero lo ganan (Kwes. — Kinds → ambient, experimental).
- De rock a electrónica: Merzbow — Sporangium (experimental-rock → noise, drone). De punk a rock: IST IST — Live in Bologna (post-punk). De synth a pop: Molly Nilsson — Amateur (synth-pop).
- De heavy-metal a power metal: Dragonknight — Legions. De doom a sludge: Neurosis. De post-hardcore a emo: Hot Mulligan. De shoegaze a dream pop: Endearments.
- **Los ajenos**: 452 de hip hop, 246 de jazz, 148 de R&B, 60 de clásica, 35 de reggae; 602 tienen hoy subgénero nuestro. Miré 40 al azar de esos 602: unos 31 son de verdad ajenos (Destroy Lonely, Saba, Daniel Caesar) y unos 9 no deberían salir (Everlast, Autumn Tears, Gvllow). También salen mal Béla Fleck (bluegrass) y Shaboozey. Hay que afinar la regla antes de usarla.

Glam y sleaze se queda en «glam» (23 discos) por la regla de nombres; lo natural sería enseñar glam metal (72) y glam rock (82).

## 7. Lista propuesta completa

96 subgéneros. Honky tonk, red dirt y old-time cumplen por nombre pero no llegan a 10 discos en los dos años; se quedan en su padre. La suma supera el total porque un disco puede tener varios. Los discos de estos tres no están descontados en ninguna fila.

| Familia | Subgénero (nombre de MusicBrainz) | Padre | De dónde sale el padre | Discos (2025 / 2026) | También en | Hoy está en | Incluye |
|---|---|---|---|---|---|---|---|
| **Rock** | *(familia)* | — | MusicBrainz | **5471** (2715 / 2617) | | | solo familia: 777 |
| Rock | hard rock | rock | MusicBrainz | 907 (425 / 440) | Discogs, Wikipedia, Wikidata, Deezer | hardrock/classic-hard-rock | glam metal |
| Rock | post-punk | rock | MusicBrainz | 716 (344 / 351) | Discogs, Wikipedia, Wikidata | punkgarage/post-punk | dance-punk, post-punk revival |
| Rock | progressive rock | rock | MusicBrainz | 668 (340 / 315) | Wikipedia, Wikidata | hardrock/prog-rock | neo-progressive rock, crossover prog, symphonic prog, avant-prog |
| Rock | psychedelic rock | rock | MusicBrainz | 622 (328 / 284) | Discogs, Wikipedia, Wikidata | rock/psychedelic-rock | heavy psych, acid rock |
| Rock | folk rock | rock | MusicBrainz | 444 (215 / 218) | Discogs, Wikipedia, Wikidata | folk/folk-rock |  |
| Rock | garage rock | rock | MusicBrainz | 338 (161 / 169) | Discogs, Wikipedia, Wikidata | punkgarage/garage-rock | garage rock revival |
| Rock | post-rock | rock | MusicBrainz | 325 (164 / 157) | Discogs, Wikipedia, Wikidata | rock/post-rock |  |
| Rock | experimental rock | rock | MusicBrainz | 297 (145 / 150) | Wikipedia, Wikidata | rock/experimental-rock | no wave |
| Rock | art rock | rock | MusicBrainz | 297 (137 / 150) | Discogs, Wikipedia, Wikidata | rock/experimental-rock |  |
| Rock | new wave | rock | MusicBrainz | 258 (120 / 128) | Discogs, Wikipedia, Wikidata | indiepop/new-wave | new romantic |
| Rock | noise rock | rock | MusicBrainz | 222 (118 / 102) | Discogs, Wikipedia, Wikidata | rock/experimental-rock |  |
| Rock | stoner rock | hard rock | MusicBrainz | 215 (115 / 98) | Discogs, Wikipedia, Wikidata | hardrock/stoner-rock |  |
| Rock | gothic rock | rock | MusicBrainz | 205 (128 / 75) | Wikipedia, Wikidata | synthdark/goth-rock |  |
| Rock | classic rock | rock | MusicBrainz | 160 (80 / 73) | Discogs, Wikipedia, Wikidata | rock/classic-rock |  |
| Rock | aor | rock | MusicBrainz | 159 (80 / 77) | Discogs, Wikidata | hardrock/aor |  |
| Rock | krautrock | experimental rock | MusicBrainz | 154 (71 / 81) | Discogs, Wikipedia, Wikidata | rock/psychedelic-rock |  |
| Rock | coldwave | post-punk | MusicBrainz | 130 (71 / 58) | Discogs, Wikipedia, Wikidata | synthdark/darkwave |  |
| Rock | space rock | psychedelic rock | MusicBrainz | 100 (57 / 41) | Discogs, Wikipedia, Wikidata | rock/psychedelic-rock |  |
| Rock | southern rock | rock | MusicBrainz | 91 (49 / 40) | Discogs, Wikipedia, Wikidata | hardrock/southern-rock |  |
| Rock | math rock | rock | MusicBrainz | 61 (30 / 30) | Discogs, Wikipedia, Wikidata | rock/post-rock |  |
| Rock | desert rock | stoner rock | MusicBrainz | 35 (18 / 17) | Wikipedia | hardrock/stoner-rock |  |
| Rock | glam | rock | sin padre en MusicBrainz; convivencia en nuestros discos | 23 (11 / 11) | Discogs, Wikidata | hardrock/glam-sleaze |  |
| **Electrónica** | *(familia)* | — | MusicBrainz | **4878** (2685 / 2163) | | | solo familia: 179 |
| Electrónica | experimental | electronic | sin padre en MusicBrainz; convivencia en nuestros discos | 1639 (873 / 756) | Discogs, Wikidata | rock/experimental-rock | plunderphonics, sound collage, sound art |
| Electrónica | vaporwave | electronic | MusicBrainz | 1214 (760 / 454) | Discogs, Wikidata | synthdark/synthwave | barber beats, slushwave, broken transmission, dreampunk, mallsoft, utopian virtual, vaportrap, vapornoise, eccojams |
| Electrónica | ambient | electronic | sin padre en MusicBrainz; árbol de Wikipedia | 1106 (624 / 475) | Discogs, Wikipedia, Wikidata | no estaba |  |
| Electrónica | industrial | electronic | sin padre en MusicBrainz; árbol de Wikipedia | 607 (339 / 263) | Discogs, Wikipedia, Wikidata | synthdark/ebm | dark electro, electro-industrial, post-industrial, power noise, aggrotech, death industrial |
| Electrónica | synthwave | electronic | MusicBrainz | 595 (337 / 256) | Discogs, Wikipedia, Wikidata | synthdark/synthwave | darksynth, dreamwave, outrun, sovietwave |
| Electrónica | dark wave | electronic | sin padre en MusicBrainz; árbol de Wikipedia | 439 (235 / 201) | Discogs, Wikipedia, Wikidata | synthdark/darkwave | neoclassical dark wave, ethereal wave |
| Electrónica | downtempo | electronic | MusicBrainz | 359 (215 / 140) | Discogs, Wikipedia, Wikidata | no estaba | trip hop |
| Electrónica | noise | experimental | MusicBrainz | 351 (191 / 158) | Discogs, Wikipedia, Wikidata | rock/experimental-rock | harsh noise, harsh noise wall, power electronics |
| Electrónica | drone | electronic | sin padre en MusicBrainz; convivencia en nuestros discos | 325 (166 / 157) | Discogs, Wikidata | no estaba |  |
| Electrónica | dark ambient | electronic | sin padre en MusicBrainz; árbol de Wikipedia | 290 (160 / 129) | Discogs, Wikipedia, Wikidata | no estaba |  |
| Electrónica | chillwave | indietronica | MusicBrainz | 288 (166 / 122) | Discogs, Wikipedia, Wikidata | synthdark/synthwave |  |
| Electrónica | electronica | electronic | MusicBrainz | 264 (143 / 118) | Wikipedia, Wikidata | no estaba |  |
| Electrónica | ebm | post-industrial | MusicBrainz | 183 (102 / 78) | Discogs, Wikidata | synthdark/ebm |  |
| Electrónica | electro | dance | MusicBrainz | 181 (98 / 82) | Discogs, Wikipedia, Wikidata, Deezer | no estaba |  |
| Electrónica | techno | edm | MusicBrainz | 180 (93 / 87) | Discogs, Wikipedia, Wikidata | no estaba | industrial techno, ambient techno |
| **Rock alternativo e indie** | *(familia)* | rock | MusicBrainz | **4199** (2137 / 1952) | | | solo familia: 160 |
| Rock alternativo e indie | indie rock | alternative rock | MusicBrainz | 2388 (1230 / 1095) | Discogs, Wikipedia, Wikidata, Deezer | indiepop/indie-rock | noise pop, slowcore, slacker rock |
| Rock alternativo e indie | alternative rock | rock | MusicBrainz | 1503 (736 / 712) | Discogs, Wikipedia, Wikidata | rock/alternative-rock | post-grunge, britpop, alternative dance, j-rock, madchester |
| Rock alternativo e indie | dream pop | alternative rock | MusicBrainz | 451 (239 / 203) | Discogs, Wikipedia, Wikidata | indiepop/shoegaze |  |
| Rock alternativo e indie | shoegaze | alternative rock | MusicBrainz | 411 (228 / 177) | Discogs, Wikipedia, Wikidata | indiepop/shoegaze |  |
| Rock alternativo e indie | lo-fi | alternative rock | MusicBrainz | 306 (172 / 132) | Discogs, Wikipedia, Wikidata | indiepop/indie-rock |  |
| Rock alternativo e indie | grunge | alternative rock | MusicBrainz | 209 (97 / 107) | Discogs, Wikipedia, Wikidata | rock/alternative-rock |  |
| **Metal** | *(familia)* | — | MusicBrainz | **3978** (1996 / 1913) | | | solo familia: 98 |
| Metal | black metal | metal | MusicBrainz | 941 (469 / 469) | Discogs, Wikipedia, Wikidata | metal/black-metal | melodic black metal, blackgaze, depressive black metal, symphonic black metal, dissonant black metal |
| Metal | death metal | metal | MusicBrainz | 896 (451 / 435) | Discogs, Wikipedia, Wikidata | metal/death-metal | brutal death metal, blackened death metal, old school death metal, slam death metal |
| Metal | heavy metal | metal | MusicBrainz | 651 (305 / 325) | Discogs, Wikipedia, Wikidata | metal/heavy-metal | speed metal, nwobhm |
| Metal | doom metal | metal | MusicBrainz | 598 (322 / 272) | Discogs, Wikipedia, Wikidata | metal/doom-metal | death-doom metal, funeral doom metal, epic doom metal, traditional doom metal |
| Metal | metalcore | metal | MusicBrainz (hardcore punk + metal); el que más convive | 441 (184 / 242) | Discogs, Wikipedia, Wikidata | metal/metalcore | melodic metalcore, mathcore, progressive metalcore, electronicore |
| Metal | progressive metal | metal | MusicBrainz | 405 (200 / 194) | Discogs, Wikipedia, Wikidata | metal/progressive-metal | djent |
| Metal | alternative metal | metal | MusicBrainz | 298 (153 / 135) | Discogs, Wikipedia, Wikidata | metal/alternative-metal | rap metal |
| Metal | thrash metal | metal | MusicBrainz | 291 (145 / 143) | Wikipedia, Wikidata | metal/thrash | technical thrash metal |
| Metal | power metal | metal | MusicBrainz | 217 (108 / 98) | Discogs, Wikipedia, Wikidata | metal/heavy-metal |  |
| Metal | sludge metal | metal | MusicBrainz | 214 (119 / 94) | Discogs, Wikipedia, Wikidata | metal/doom-metal | atmospheric sludge metal |
| Metal | post-metal | metal | MusicBrainz | 185 (108 / 77) | Discogs, Wikipedia, Wikidata | metal/post-metal | doomgaze |
| Metal | melodic death metal | death metal | MusicBrainz | 155 (78 / 74) | Discogs, Wikipedia, Wikidata | metal/death-metal |  |
| Metal | atmospheric black metal | black metal | MusicBrainz | 137 (63 / 74) | Discogs, Wikidata | metal/black-metal |  |
| Metal | symphonic metal | metal | MusicBrainz | 130 (50 / 75) | Discogs, Wikipedia, Wikidata | metal/symphonic-metal |  |
| Metal | deathcore | metalcore | MusicBrainz (death metal + metalcore); el que más convive | 112 (54 / 56) | Discogs, Wikipedia, Wikidata | metal/metalcore |  |
| Metal | gothic metal | metal | MusicBrainz | 112 (66 / 45) | Discogs, Wikipedia, Wikidata | metal/symphonic-metal |  |
| Metal | nu metal | alternative metal | MusicBrainz | 105 (59 / 40) | Discogs, Wikipedia, Wikidata | metal/alternative-metal |  |
| Metal | stoner metal | metal | MusicBrainz | 102 (59 / 43) | Wikipedia, Wikidata | metal/doom-metal |  |
| Metal | technical death metal | death metal | MusicBrainz | 90 (41 / 48) | Discogs, Wikipedia, Wikidata | metal/death-metal | dissonant death metal |
| Metal | groove metal | metal | MusicBrainz | 71 (41 / 28) | Discogs, Wikipedia, Wikidata | metal/thrash |  |
| Metal | folk metal | metal | MusicBrainz | 61 (28 / 32) | Discogs, Wikipedia, Wikidata | metal/symphonic-metal |  |
| **Pop** | *(familia)* | — | MusicBrainz | **2914** (1418 / 1414) | | | solo familia: 202 |
| Pop | indie pop | pop | MusicBrainz | 1278 (644 / 604) | Discogs, Wikipedia, Wikidata, Deezer | indiepop/indie-pop | chamber pop, twee pop |
| Pop | pop rock | pop | MusicBrainz (pop + rock); el que más convive | 566 (268 / 274) | Discogs, Wikipedia, Wikidata | indiepop/pop-rock | jangle pop |
| Pop | synth-pop | pop | MusicBrainz | 422 (209 / 206) | Discogs, Wikipedia, Wikidata | synthdark/synth-pop |  |
| Pop | alternative pop | pop | MusicBrainz | 294 (140 / 149) | Wikidata | indiepop/indie-pop |  |
| Pop | electropop | pop | MusicBrainz | 210 (97 / 110) | Wikipedia, Wikidata | synthdark/synth-pop |  |
| Pop | art pop | pop | MusicBrainz | 200 (100 / 96) | Wikidata | indiepop/indie-pop |  |
| Pop | bedroom pop | indie pop | MusicBrainz | 153 (69 / 79) | Wikidata | indiepop/indie-pop |  |
| Pop | power pop | pop rock | MusicBrainz | 145 (75 / 68) | Discogs, Wikipedia, Wikidata | indiepop/pop-rock |  |
| Pop | dance-pop | pop | MusicBrainz | 126 (60 / 64) | Discogs, Wikipedia, Wikidata | no estaba |  |
| **Folk** | *(familia)* | — | MusicBrainz | **2371** (1188 / 1138) | | | solo familia: 608 |
| Folk | singer-songwriter | folk | sin padre en MusicBrainz; convivencia en nuestros discos | 1059 (544 / 496) | Wikipedia, Wikidata | folk/singer-songwriter |  |
| Folk | contemporary folk | folk | MusicBrainz | 477 (238 / 231) | Wikipedia, Wikidata | folk/contemporary-folk | alternative folk, psychedelic folk, dark folk, neofolk, freak folk, progressive folk, american primitive guitar, avant-folk, chamber folk, anti-folk |
| Folk | indie folk | contemporary folk | MusicBrainz | 424 (194 / 214) | Wikipedia, Wikidata | folk/indie-folk |  |
| Folk | folk pop | contemporary folk | MusicBrainz (contemporary folk + pop); el que más convive | 107 (58 / 48) | Wikidata | folk/indie-folk |  |
| **Country** | *(familia)* | — | MusicBrainz | **2024** (942 / 1049) | | | solo familia: 599 |
| Country | americana | country | sin padre en MusicBrainz; árbol de Wikipedia | 836 (395 / 425) | Wikipedia, Wikidata | country/americana |  |
| Country | bluegrass | country | MusicBrainz | 275 (117 / 157) | Discogs, Wikipedia, Wikidata, Deezer | country/bluegrass | progressive bluegrass, jamgrass |
| Country | alternative country | country | MusicBrainz | 255 (130 / 118) | Wikipedia, Wikidata | country/alt-country |  |
| Country | country rock | country | MusicBrainz (country + rock); el que más convive | 175 (79 / 92) | Discogs, Wikipedia, Wikidata | country/country-rock |  |
| Country | country pop | country | MusicBrainz (country + pop); el que más convive | 108 (59 / 48) | Wikipedia, Wikidata | country/country-pop |  |
| Country | contemporary country | country | MusicBrainz | 87 (42 / 44) | Wikidata | country/country-pop | neo-traditional country |
| Country | outlaw country | progressive country | MusicBrainz | 37 (16 / 20) | Wikipedia, Wikidata | country/outlaw-country |  |
| **Punk** | *(familia)* | — | MusicBrainz | **1530** (764 / 735) | | | solo familia: 94 |
| Punk | punk rock | punk | MusicBrainz | 354 (168 / 168) | Wikipedia, Wikidata | punkgarage/punk | garage punk, skate punk, ska punk, riot grrrl, queercore |
| Punk | hardcore punk | punk rock | MusicBrainz | 329 (168 / 159) | Wikipedia, Wikidata | punkgarage/hardcore | melodic hardcore, crust punk, noisecore, powerviolence, crossover thrash, d-beat, beatdown hardcore |
| Punk | emo | post-hardcore | MusicBrainz (alternative rock + post-hardcore); el que más convive | 320 (157 / 157) | Discogs, Wikipedia, Wikidata | punkgarage/post-hardcore | midwest emo, emo pop, emocore |
| Punk | post-hardcore | punk | MusicBrainz | 256 (126 / 125) | Discogs, Wikipedia, Wikidata | punkgarage/post-hardcore |  |
| Punk | pop punk | punk rock | MusicBrainz | 228 (113 / 109) | Discogs, Wikipedia, Wikidata | punkgarage/pop-punk |  |
| Punk | grindcore | hardcore punk | MusicBrainz (hardcore punk + metal); el que más convive | 172 (99 / 73) | Discogs, Wikipedia, Wikidata | metal/grindcore | deathgrind, goregrind, noisegrind |
| Punk | screamo | post-hardcore | MusicBrainz | 71 (24 / 46) | Wikipedia, Wikidata | no estaba | emoviolence |
| Punk | deathrock | punk rock | MusicBrainz | 38 (19 / 19) | Discogs, Wikipedia, Wikidata | synthdark/goth-rock |  |
| **Blues** | *(familia)* | — | MusicBrainz | **756** (389 / 357) | | | solo familia: 298 |
| Blues | blues rock | blues | MusicBrainz (blues + rock); el que más convive | 326 (153 / 165) | Discogs, Wikipedia, Wikidata | blues/blues-rock |  |
| Blues | electric blues | blues | MusicBrainz | 99 (57 / 42) | Discogs, Wikipedia, Wikidata | blues/electric-blues |  |
| Blues | acoustic blues | blues | MusicBrainz | 62 (33 / 29) | Wikidata, Deezer | blues/acoustic-blues |  |
| Blues | soul blues | blues | MusicBrainz | 32 (20 / 12) | Wikipedia, Wikidata | blues/soul-blues |  |

## 8. Sin probar
- La jerarquía de Wikidata, y las listas completas de Bandcamp, Discogs y Deezer de hoy (vetadas desde esta máquina).
- Una referencia hecha por una persona. Es lo único que diría qué lista acierta más.
- C dentro del programa real: aquí la decisión es una copia simplificada de la del proyecto (sin alias amplios y sin buscar géneros en las descripciones), así que A y hoy juegan con más ayuda.
- Cómo cambia la lista de un mes a otro al actualizar el árbol. Propuesta: que cada carga avise de los géneros que entran o salen y no cambie filtros sin aprobación.

## 9. Repetir
`python3 scripts/1_reconoce.py` (sección 3), `13_candidatas.py`, `4_nuestros54.py` y `15_tabla54.py` (sección 4), `6_mide.py`, `7_libre.py` y `11_jerarquico.py` (sección 5), `10_propuesta.py` y `14_ejemplos.py` (secciones 6 y 7). Los datos de fuera están en `ext/`.
