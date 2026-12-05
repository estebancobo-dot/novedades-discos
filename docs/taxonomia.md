# Géneros y subgéneros: de dónde salen y cómo se decide el de cada disco

La lista está en `data/taxonomia.yaml` (lista cerrada). La comprobación `doc_taxonomia` (requisito R46) avisa si este
documento deja de nombrar alguna familia de ese archivo, y `taxonomia_util` (R48) mide cada semana que la lista sigue
sirviendo para discos nuevos.

## 1. La lista actual: pensada para discos (aprobada por el usuario el 5-dic-2026)

El usuario preguntó (mensaje 86): «¿el árbol de géneros tiene sentido en esta web? Lo sacaste de la otra web de
conciertos… quiero esos géneros o similares, pero la taxonomía puede ser completamente diferente». Respuesta: no del
todo, y se rehízo. El 5-dic aprobó la propuesta «tal cual» (mensaje 88).

**De dónde sale.** No está copiada de ninguna web ni de ninguna clasificación publicada. La hice yo con estos datos:

1. **Los géneros que pidió el usuario** (mensajes 1 y 14): country/americana/folk, hard rock/AOR, rock y metal, punk y
   garage, indie y pop-rock, blues, synthwave y dark wave, cantautores. Se mantienen todos.
2. **Los 3.980 discos de 2026 que ya teníamos**: cuántos discos caían en cada subgénero y qué etiquetas ponen de verdad
   las fuentes (las más repetidas: rock 766, metal 679, folk 387, indie rock 353, death metal 276, americana 270,
   heavy metal 264, black metal 248, hard rock 235, punk 221, country 215, post-punk 176…).
3. **Tres reglas medibles** para que cada filtro sirva para elegir discos:
   - cada subgénero, al menos **10 discos al año** (en la lista anterior, 69 de 156 tenían menos);
   - ninguna familia con más del **30 %** de los discos («Rock y metal» tenía el 47 %);
   - **ningún subgénero en dos familias** (antes hard rock, glam, cantautor y blues-rock estaban repetidos).
4. **Lo que escribió el usuario se respeta**: Country/Americana/Folk y Hard rock/AOR conservan sus grupos; solo se
   juntan sus subgéneros casi vacíos.
5. **Nada se pierde**: cada subgénero antiguo pasa a uno nuevo (campo `antes`) con todas sus formas de escribirlo. Solo
   se quitan siete estilos de Discogs sin ningún disco nuevo en inglés (j-rock, yé-yé, twist, doo-wop, lounge, swamp pop,
   skiffle).

| Familia | Grupos y subgéneros | Por qué así |
|---|---|---|
| Country y americana | Country (actual, tradicional y honky-tonk, outlaw y red dirt, country-rock), Americana (americana y roots, alt-country), Bluegrass | La prensa de americana cubre country y americana; es la familia que escribió el usuario sin la parte de folk |
| Folk y cantautores | Folk (folk, indie folk y folk-pop, folk-rock), Cantautores | El folk y los cantautores son otro público; «Cantautores» solo tenía un subgénero y aquí tiene grupo propio |
| Blues | Blues-rock, blues eléctrico, blues acústico y tradicional, soul-blues y R&B | Los 13 estilos regionales (Chicago, Texas, Memphis…) casi no tenían discos nuevos |
| Hard rock y AOR | AOR y melodic, Hard rock (clásico, actual, glam y sleaze, southern, stoner), Prog | La lista del usuario, juntando los casi vacíos |
| Metal | Clásico (heavy y power, thrash y groove, sinfónico/gótico/folk), Extremo (death, black, doom/sludge, grindcore), Moderno (progresivo, metalcore, alternativo y nu metal, post-metal) | Separado del rock: era casi la mitad de «Rock y metal» y es otro público |
| Rock | Alternativo y grunge, clásico, psicodélico, post-rock y math rock, art rock y experimental | Lo que quedaba de «Rock y metal» |
| Punk y garage | Punk (punk, hardcore, post-hardcore y emo, pop-punk, post-punk), Garage | El emo pasa de metal a punk |
| Indie y pop-rock | Indie rock, indie pop, shoegaze y dream pop, pop-rock y power pop, new wave | |
| Synthwave y dark wave | Synth-pop, synthwave, darkwave, EBM e industrial, rock gótico | El industrial pasa de rock a esta familia |

Resultado medido con los discos de 2026 antes del cambio (`docs/taxonomia-propuesta.md`): 9 familias y 54 subgéneros,
ninguno con menos de 10 discos y la familia más grande con el 24 %. Los números reales salen de la clasificación y los
mide `taxonomia_util` cada semana.

Los ids de familia que ya existían se conservan (`country`, `hardrock`, `blues`, `punkgarage`, `indiepop`, `synthdark`)
para que no cambien las direcciones de los RSS y calendarios; `rockmetal` se partió en `metal` y `rock`, y
`cantautores` pasó a `folk`.

## 2. Cómo se cambia la lista (nunca sola)

1. Propuesta en `data/taxonomia_propuesta.yaml` (cada subgénero con los ids que junta en `antes`).
2. `python -m scraper.simular_taxonomia` → `docs/taxonomia-propuesta.md`: cuántos discos caerían en cada parte.
3. El usuario decide.
4. `python -m scraper.migrar_taxonomia` escribe `data/taxonomia.yaml` con todos los alias y traslada las etiquetas ya
   decididas (`data/mapeo_etiquetas.csv`), la muestra revisada a mano (`data/revision_clasificacion.csv`), la familia de
   cada fuente (`data/fuentes.yaml`) y las listas de fin de año; después, `python -m scraper.pipeline --desde=enriquecer`.

**Historia.** Hasta el 5-dic-2026 se usaba una lista con dos familias escritas por el usuario y seis importadas una
vez, de forma mecánica, de su otro proyecto `agenda-conciertos` (que usa los estilos de Discogs). Esas seis no se
revisaron una a una y no estaban pensadas para discos nuevos.

## 3. Reglas que puso el usuario (y siguen en vigor)

- **Lista cerrada.** Un disco puede tener varios subgéneros, pero solo de esta lista.
- **Alias por subgénero**: las distintas formas de escribir la misma etiqueta en las fuentes («alt country»,
  «alternative country», «insurgent country» → alt-country).
- **Las etiquetas que no encajan se preguntan una sola vez al LLM** («¿a qué subgénero de esta lista corresponde, o a
  ninguno?») y la respuesta se guarda en `data/mapeo_etiquetas.csv` (unas 7.000 etiquetas; la gran mayoría son
  «ninguno»: nombres de grupos, sellos o ciudades). Nunca se repite la pregunta.
- **Nunca se crean subgéneros nuevos automáticamente**: se proponen y los decide el usuario.
- **Fronteras**: ya no hay subgéneros «frontera» (todas las familias son foco); la regla sigue en el código por si
  vuelve a hacer falta.

## 4. Cómo se decide el subgénero de cada disco (decisiones mías, medidas)

Cada disco junta etiquetas de varios sitios y cada sitio pesa distinto (`reglas.pesos_origen` en el YAML):

| De dónde viene la etiqueta | Puntos |
|---|---|
| La web que anuncia o reseña el disco (prensa del género), Discogs | 3 |
| Bandcamp, primera etiqueta de MusicBrainz, Last.fm, Wikidata, descripción | 2 |
| Resto de MusicBrainz, categoría de la web, iTunes | 1 |

- Gana el subgénero con más puntos; los demás se añaden solo si tienen **al menos la mitad** de puntos que el primero
  (`apoyo_minimo_relativo: 0.5`). Esta cifra se eligió con la muestra revisada a mano
  (`data/revision_clasificacion.csv`): pasó de 37 a 41 aciertos de 45 sin estropear ninguno.
- **Como mucho 4 subgéneros** por disco (`max_subgeneros`).
- En textos libres solo cuentan alias de 2 palabras o más («western Pennsylvania» no es western).
- Etiquetas sin ninguna palabra de género se descartan sin preguntar al LLM.
- La familia sale de los subgéneros. Las genéricas («country», «metal», «rock») suman su familia aunque no haya
  subgénero.

## 5. Cómo se comprueba solo cada semana (`scraper/validar.py`)

- `taxonomia_util`: cada subgénero con ≥ 10 discos y ninguna familia por encima del 30 % (`validacion` en
  `data/config.yaml`).
- `muestra_de_referencia`: los discos revisados a mano (`data/revision_clasificacion.csv`) se comparan cada semana, uno a
  uno, con su clasificación actual.
- `coherencia_fuentes`: un disco que viene de una web de country tiene que acabar con algún subgénero de country (≥ 90 %).
- `taxonomia_valida`: ningún disco tiene un subgénero o una familia que no estén en el YAML.
- `taxonomia_traducida`: cada familia, grupo y subgénero tiene su nombre y su explicación en inglés.
- `mapeo_sin_pendientes`: no quedan etiquetas sin preguntar que dejen discos sin subgénero.
- `doc_taxonomia`: este documento nombra todas las familias.
