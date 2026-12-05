# Géneros y subgéneros: de dónde salen y cómo se decide el de cada disco

Respuesta a la pregunta del usuario (4-dic-2026): «¿cómo has hecho los géneros y subgéneros, en base a qué decisiones?».
La lista está en `data/taxonomia.yaml` (lista cerrada) y la comprobación `doc_taxonomia` (requisito R46) avisa si este
documento deja de nombrar alguna familia de ese archivo.

## 1. De dónde sale cada familia

| Familia | Subgéneros | Origen |
|---|---|---|
| Country / Americana / Folk | 29 (3 de frontera) | **Escrita por el usuario** en su primer mensaje (21-nov): lista cerrada con grupos Country, Americana, Bluegrass y old-time, Folk y Fronteras (country-blues, southern-gospel, heartland-rock) |
| Hard rock / AOR | 18 (3 de frontera) | **Escrita por el usuario** en el mismo mensaje: AOR y melodic, Hard rock, Prog y Fronteras (melodic-metal, power-metal, soft-rock) |
| Rock y metal | 55 | Pedida por el usuario (mensajes 13 y 14, 22-nov: «añadir géneros y subgéneros de agenda-conciertos», con su lista de géneros base). Importada **de forma mecánica** de su otro proyecto `agenda-conciertos`, que a su vez usa los estilos de Discogs |
| Punk y garage | 19 | Igual que Rock y metal (importada de agenda-conciertos) |
| Indie y pop-rock | 10 | Igual (en la agenda se llama «pop e indie») |
| Blues | 13 | Igual |
| Synthwave y dark wave | 11 | Igual (en la agenda, «synth y dark wave») |
| Cantautores | 1 | Igual (en la agenda, «cantautor») |

La importación la hizo una vez `scraper/importar_taxonomia.py`: copia los estilos de Discogs de cada categoría de la
agenda y no toca las dos familias del usuario, que son más detalladas. Si un estilo ya estaba en ellas, se marca
`tambien_en` para que el disco cuente en las dos.

**Punto débil, dicho claro:** las seis familias importadas no se revisaron una a una. Por eso «Rock y metal» tiene
estilos de Discogs que casi no aparecen en discos nuevos en inglés (j-rock, yé-yé, doo-wop, twist, lounge). No molestan
(un subgénero sin discos no se ve), pero la lista no está pensada a mano como las dos primeras. Cualquier cambio se
**propone** al usuario y lo decide él (regla: nunca crear subgéneros solos).

## 2. Reglas que puso el usuario (y siguen en vigor)

- **Lista cerrada.** Un disco puede tener varios subgéneros, pero solo de esta lista.
- **Alias por subgénero**: las distintas formas de escribir la misma etiqueta en las fuentes («alt country»,
  «alternative country», «insurgent country» → alt-country).
- **Las etiquetas que no encajan se preguntan una sola vez al LLM** («¿a qué subgénero de esta lista corresponde, o a
  ninguno?») y la respuesta se guarda en `data/mapeo_etiquetas.csv` (hoy unas 7.000 etiquetas; la gran mayoría son
  «ninguno»: nombres de grupos, sellos o ciudades). Nunca se repite la pregunta.
- **Nunca se crean subgéneros nuevos automáticamente**: se proponen en `docs/informe.md`.
- **Fronteras**: se etiquetan, pero no son el foco; un disco que solo tenga subgéneros de frontera y venga solo de
  fuentes generalistas no entra en la web.

## 3. Cómo se decide el subgénero de cada disco (decisiones mías, medidas)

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
- La familia sale de los subgéneros. Las genéricas («country», «blues») suman su familia aunque no haya subgénero.

## 4. Cómo se comprueba solo cada semana (`scraper/validar.py`)

- `muestra_de_referencia`: los discos revisados a mano (`data/revision_clasificacion.csv`) se comparan cada semana, uno a
  uno, con su clasificación actual.
- `coherencia_fuentes`: un disco que viene de una web de country tiene que acabar con algún subgénero de country (≥ 90 %).
- `taxonomia_valida`: ningún disco tiene un subgénero o una familia que no estén en el YAML.
- `mapeo_sin_pendientes`: no quedan etiquetas sin preguntar que dejen discos sin subgénero.
- `doc_taxonomia`: este documento nombra todas las familias.

## 5. Propuesta de lista nueva pensada para discos (5-dic-2026)

El usuario preguntó si este árbol, sacado de la agenda de conciertos, sirve para discos. Medido con los discos de 2026
(comprobación `taxonomia_util`, requisito R48): no del todo. Hay 156 subgéneros y 69 tienen menos de 10 discos al año,
«Rock y metal» junta el 47 % de los discos y varios estilos están en dos familias (hard rock, glam, cantautor,
blues-rock). La propuesta está en `data/taxonomia_propuesta.yaml` y sus números en `docs/taxonomia-propuesta.md`
(`python -m scraper.simular_taxonomia`): 9 familias (metal aparte del rock; country y americana aparte de folk y
cantautores) y 54 subgéneros, cada uno con 10 discos o más y ninguna familia por encima del 30 %. No se usa hasta que
el usuario la decida.
