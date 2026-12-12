# Alternativas gratuitas por fase (8-dic-2026)

Pregunta del usuario: ¿por qué no se usan modelos de IA ya entrenados, librerías de Python, proyectos de GitHub, APIs y webs gratuitas, en cada fase?
Respuesta honesta: **no se evaluaron de forma sistemática**; las fases se montaron con lo mínimo (requests + reglas). Esto es la primera evaluación.
«Comprobado» = lo he abierto o descargado hoy desde este entorno. «Sin probar» = lo sé de documentación, no lo he ejecutado aquí.

## Wikipedia: ¿tiene los discos publicados por mes y año, a nivel mundial y completos?
No completos. Hay una página «List of AAAA albums» por año (a veces dos mitades), ordenada por mes, pero **solo incluye discos con artículo propio**:
en nuestros datos son **1.062 discos de 2025 y 791 de 2026** (≈ 80–130 por mes). Entre los 3.409 lanzamientos de una sola semana de noviembre de 2026
(1.318 álbumes) hay más de lo que Wikipedia lista en un mes. Sirve para los conocidos (referencia de «famosos», críticas), no para el universo.

## El universo completo y abierto
| Fuente | Qué da | Estado |
|---|---|---|
| **MusicBrainz, volcado completo** (`data.musicbrainz.org/pub/musicbrainz/data/fullexport/`, semanal, datos centrales CC0) | Todos los discos (release-groups) con fecha, tipo, artistas, etiquetas, país, idioma de los lanzamientos, enlaces. **Sin límite de 1 consulta/s** | Comprobado: accesible (último: 20261205; el fichero «derived» pesa 535 MB) |
| **ListenBrainz «fresh releases»** | Lanzamientos por día con etiquetas; ya usada (N0.20) | Comprobado, en uso |
| **Discogs, volcados mensuales** (`data.discogs.com`, CC0) | Todos los lanzamientos con género y **estilo** (≈ 500 estilos, el vocabulario más parecido a nuestra taxonomía) | Comprobado: el sitio responde; descarga sin probar |
| Wikidata (volcado o consultas SPARQL) | Géneros del artista y del disco | En uso por API |

## Por fase: lo que hay hoy y lo que existe
| Fase | Hoy | Alternativas gratuitas | Lo que aportarían | Estado |
|---|---|---|---|---|
| recoger (universo) | 78 fuentes + radar por artistas + etiquetas | Volcado de MusicBrainz; Discogs; ListenBrainz | Cobertura del 100 % del universo en vez de lo que nombran las fuentes | N0.20 empezada; volcado = N0.21 |
| recoger (extraer texto de páginas) | HTML a texto + patrones propios | `trafilatura`, `extruct` (JSON-LD/microdatos), Scrapy (cortesía y reintentos) | Menos patrones frágiles por fuente | Sin probar |
| recoger / enriquecer (identidad y duplicados) | `difflib` + normalización | `rapidfuzz` (rápida, mejores métricas), `recordlinkage`/`dedupe` | Menos duplicados y menos discos perdidos por títulos casi iguales | `rapidfuzz` instalable (comprobado) |
| idioma «solo discos en inglés» | Reglas | Idioma del lanzamiento en MusicBrainz; `fastText lid.176`, `lingua-py` | Filtro más exacto | Sin probar |
| clasificar / mapear (etiquetas → subgéneros) | Alias + Wikidata + regla de palabras (88 % de acierto, 56 % de respuestas) | **Embeddings** `sentence-transformers/all-MiniLM-L6-v2` (CPU, gratis; HuggingFace responde); lista oficial de géneros de MusicBrainz; estilos de Discogs; Last.fm `tag.getSimilar` | Entender variantes y jerga sin Claude | Modelo accesible (comprobado); sin medir |
| clasificar (por el sonido) | — | **Essentia** con modelos preentrenados «Discogs-EffNet» (≈ 400 estilos) sobre un fragmento de audio; los previews de Deezer son gratuitos | Género real aunque no haya etiquetas | Sin probar; hay que revisar las condiciones de Deezer |
| críticas | Wikipedia «Album ratings», AnyDecentMusic, 29 webs | Metacritic (solo lista), OpenCritic no es de música; AOTY/RYM/AllMusic bloquean | Poco más gratis | Estudio hecho el 27-nov |
| artistas / fama | MusicBrainz, ListenBrainz, Deezer | Last.fm (clave gratuita), Wikidata | Más señales de popularidad | En uso parcial |
| portadas | Cover Art Archive, Deezer | Odesli/Discogs (con token gratuito) | Menos discos sin portada | Sin probar |
| enlaces (Tidal) | MusicBrainz + búsqueda | Odesli (song.link, gratis con límite) | Enlace directo a la app | N0.17 |
| persistencia | JSON/CSV en git | SQLite/DuckDB + Parquet (gratis, sin servidor) | Consultas, integridad, ficheros más pequeños | Sin probar |
| orquestación y fallos | Orquestador propio | Prefect/Dagster (gratis), tenacity (reintentos) | Reintentos por registro y alertas | Sin probar |
| validación de datos | Comprobaciones propias | `pydantic`, `pandera`, Great Expectations | Esquemas que fallan solos | Sin probar |

## Cómo se decide (sin opiniones): medir contra una referencia
1. Clasificación de etiquetas: las 3.021 respuestas de Claude y las 60 revisadas a mano (`data/revision_clasificacion.csv`) como referencia; la alternativa entra si iguala o mejora el 88 % / 56 % de la regla de palabras.
2. Cobertura: la semana de referencia de ListenBrainz (hoy 2 de 40) y MusicBrainz por etiqueta (hoy 5 de 100 en synthwave).
3. Identidad/duplicados: pares conocidos de duplicados y de «mismo disco, título distinto».

## Resultados medidos (8-dic) — N0.21
Prueba con las 479 etiquetas que ya tienen subgénero válido (regla, Wikidata o Claude), 80 % para aprender y 20 % (95) para comprobar:

| Alternativa | Responde | Precisión | Comparada con |
|---|---:|---:|---|
| Regla de palabras (ya en uso) | 56 % | 88 % | — |
| rapidfuzz (parecido de texto ≥ 88) | 27 % (26/95) | 77 % | peor que la regla |
| Embeddings MiniLM, vecino más cercano, umbral 0,8 | 31 % (29/95) | 65 % | peor |
| Embeddings MiniLM, umbral 0,9 | 7 % | 86 % | responde casi nada |
| Embeddings MiniLM, sin umbral | 100 % | 48 % | inservible |

**Decisión: no se adoptan** para clasificar etiquetas; la regla de palabras + Wikidata + los géneros de Deezer rinden más. Sin medir todavía: volcado de MusicBrainz (para cobertura de discos por mes, requiere workflow aparte).

## Resultados medidos (12-dic) — N0.21 y N0.23

Todo con modelos gratuitos y de código abierto, ejecutados en la sesión (CPU) y sin gastar nada.

### Sentimiento de la reseña frente a su nota real (N0.23 c)
Modelo DistilBERT-SST2 (ONNX cuantizado, Xenova/distilbert-base-uncased-finetuned-sst-2-english) sobre el titular o extracto de
2.985 reseñas con nota (convertida a escala de 10):

| Medida | Resultado |
|---|---|
| Correlación (Spearman) entre probabilidad positiva y nota | 0,23 |
| AUC notas ≥ 8 frente a ≤ 6 | 0,70 |
| Acierto positiva/no (nota ≥ 7) | 72,6 % (decir siempre «positiva» acierta el 79,4 %) |
| Probabilidad media por nota | 3→0,41 · 5→0,47 · 7→0,75 · 9→0,82 |

**Decisión: no se adopta.** Sube con la nota pero débilmente, y es peor que no hacer nada en acierto. Los titulares y extractos casi
nunca dicen la valoración; ponerle nota a una reseña sin nota con esto sería inventar un dato.

### NLI (inferencia de lenguaje) frente a las etiquetas ya clasificadas (N0.23 d)
Modelo DeBERTa-v3-xsmall NLI (ONNX cuantizado, Xenova/nli-deberta-v3-xsmall): para cada etiqueta, «This music is <subgénero>.» con cada
uno de los subgéneros de la taxonomía; 479 etiquetas con subgénero válido, como referencia las ya clasificadas:

| Umbral de seguridad | Responde | Precisión |
|---|---:|---:|
| ninguno | 100 % | 33 % |
| 0,5 | 61 % | 47 % |
| 0,7 | 46 % | 50 % |
| 0,9 | 11 % | 57 % |
| *Regla de palabras (en uso)* | *56 %* | *88 %* |

**Decisión: no se adopta.** Con cualquier umbral la precisión es muy inferior a la de la regla de palabras.

### Audio: Essentia + Discogs-EffNet (N0.23 b)
Modelo «Genre Discogs400» (400 estilos de Discogs) sobre 30 s de la segunda canción de cada disco (previa de Deezer), con 99 discos de la
muestra de referencia con Deezer; los estilos se pasan a nuestros subgéneros con los alias de la taxonomía:

| Medida | Resultado |
|---|---|
| Algún estilo del top-5 coincide con un subgénero esperado | 62 de 99 (63 %) |
| Solo el estilo principal | responde 87 % · acierta 35 % |
| Estilo principal con seguridad ≥ 0,3 | responde 41 % · acierta 56 % |
| Estilo principal con seguridad ≥ 0,4 | responde 29 % · acierta 59 % |
| *Regla de palabras (en uso)* | *56 % · 88 %* |

Coste: 1,5 s por disco y ≈ 600 MB de instalación (TensorFlow). **Decisión: no se adopta.** Licencia de los modelos CC BY-NC-SA 4.0
(solo uso no comercial). Reconocidos con una mezcla de familias (Kreator → heavy/death metal, no thrash; Ruthie Foster → pop rock), no
mejora a las etiquetas.

### Títulos parecidos para detectar duplicados (N0.21, rapidfuzz)
En los 12.840 discos, pares del mismo artista con títulos casi iguales (≥ 88): 153; casi todos son «Vol. 3» frente a «Vol. 4» (volúmenes
distintos). Exigiendo además los mismos números o cifras romanas quedan 20 pares; unos 15 eran el mismo disco (erratas como
«Cursum perficio»/«Cursom Perficio», «Tanzneid»/«Tanzeid», sufijo «(Live)») y 5 no (versión nueva, «Tokyo»/«NY»).

**Decisión: se adopta solo como aviso** (`duplicados_parecidos` en `validar.py`, límite 30 pares): no se unen solos porque ≈ 25 % de los pares
no lo son. Detectado, no corregido: 15 discos duplicados de 12.840 (0,1 %).

### Volcado de MusicBrainz como universo (N0.21 / N0.23 a)
Hecho el 8-dic (§ N0.20): universo medido en `data/universo_mb.json`; comprobación `cobertura_universo` activa (46,1 % con 2 o más etiquetas y alguna de las nuestras).
