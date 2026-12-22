# Progreso (se actualiza en cada paso)

Si la sesión se corta, la siguiente empieza por aquí. Cada línea de "Hecho" está subida a GitHub.

## Objetivo actual

**Validación automática y en profundidad de todas las capas y procesos frente a todos los requisitos**
(bloque V de `docs/progreso.md`), y después la web nueva (W1–W7). Pedido por el usuario el 28-nov-2026:
"revisar todo automático y al 100 % en profundidad, de todas las capas y procesos; todo reanudable".

**21-dic-2026 (N9.484–N9.486):** leído entero el JavaScript de la web: 13 fallos confirmados en la web publicada y corregidos en la rama (X290–X293). Decidido probar servidor con base de datos (`docs/arquitectura.md`, N9.485);
falta la cuenta gratuita de Cloudflare del usuario. Siguiente: comprobar N9.484 en la web publicada y seguir la lectura por `scraper/web/`.

**Orden vigente (21-dic-2026, noche):** cinco bloques en `data/tareas.yaml` (`bloque:`), arriba en `docs/tareas.md`: 1 que la carga termine y se guarde · 2 que la web no falle · 3 datos completos · 4 terminar la revisión del código · 5 aguantar más años.
No se empieza otra cosa sin cerrar lo de antes, salvo que esté esperando a una carga o a las pruebas.

## Pasos

| # | Paso | Estado |
|---|---|---|
| 1 | `CLAUDE.md` + este archivo (reanudar sin perder nada) | ✅ |
| 2 | `data/requisitos.yaml`: los 140 requisitos (datos R1–R40, revisión de mensajes M1–M11, web A–K, procesos P) con su capa y su comprobación automática | ✅ |
| 3 | `scraper/validar.py`: motor de comprobaciones → `data/validacion.json` + `docs/validacion.md` (semáforo por capa y por requisito) | ✅ 40 comprobaciones; pruebas en `tests/test_validar.py` |
| 4 | Comprobaciones con los datos que ya hay: duplicados (V2), cobertura de campos (V6), coherencia con fuentes (V4b), formato y fechas | ✅ primer resultado: 44 cumplen, 5 no cumplen (años escritos a mano, portadas 80 %, reseñas sin frase, sin canciones, cobertura), 79 sin datos (la web aún no informa) |
| 5 | Conjunto de referencia de la clasificación (`data/revision_clasificacion.csv` con subgéneros esperados) y su comprobación semanal (V4c) | ✅ 53 discos con respuesta esperada; hoy 79,2 % exactamente bien (mínimo 85 %): sobran subgéneros de etiquetas débiles de MusicBrainz → tarea de mejora medible |
| 6 | Acuerdo con el género de Wikipedia y de MusicBrainz/Discogs (V4a) | ✅ Wikipedia: 98,1 % (155/158) |
| 7 | Historial semana a semana y saltos por fuente, familia y motivo de descarte (V3) | 🟡 historial y avisos hechos (`data/historial_validacion.json`); falta el aviso de "descartado con ≥ 2 reseñas especializadas" |
| 8 | Descubrimiento frente a referencias externas: Metacritic, AnyDecentMusic (V1) | ✅ `scraper/referencias.py` (fase `referencias`): Metacritic "All New Music" 2026 → 97 en la web, **7 perdidos (6,7 %)**, 11 sin poder saber su género; lista de perdidos en `docs/validacion.md` |
| 9 | Reseñas frente a AnyDecentMusic (V5) | ✅ `scraper/resenas.py`: cada disco con página en AnyDecentMusic recibe **todas** sus reseñas (medio, nota, frase, enlace original): U2 pasa de 3 a 21. Comprobación `resenas_cobertura`: 52,5 % de los publicados con reseña. Falta: leer el archivo de ADM (solo hay páginas de los discos actuales: 15) |
| 10 | Web: pruebas de contenido + capturas automáticas de cada pantalla en cada publicación (V7) | ✅ resultados por requisito + capturas en `docs/capturas/` (portada, ficha y lo mejor; móvil y escritorio) en cada ejecución |
| 11 | Fase `validar` en el orquestador y semáforo en el resumen de la Action (V8) | ✅ fase `validar` en `scraper/pipeline.py`; en la Action: prueba en navegador → validar → guarda y pone el semáforo en el resumen |
| 12 | W1 portada y tarjeta (con capturas al usuario) | ✅ aprobada por el usuario; nombre **Cara A** (Side A) y logo; 🟡 hecha y con todas sus comprobaciones en verde; **encontrado y corregido el fallo de "sin carátulas"**: el marcador tapaba la portada aunque cargara (nueva comprobación automática: las portadas cargadas se ven). Falta: OK del usuario con capturas y publicar |
| 13 | W2 página del disco + idiomas | 🟡 hecha: estilo Metacritic (migas, título grande, nota con palabra, barra desde 3 reseñas, reseñas como tarjetas con frase, resumen limpio, sin portada = disco pequeño) y **web en español e inglés** (selector ES/EN, idioma del móvil, se recuerda, `?lang=en`; textos en `site/i18n/`; fechas y notas según el idioma; taxonomía traducida). Validación automática: `idiomas_completos`, `taxonomia_traducida` y prueba en navegador en inglés que falla si queda texto en español (probada metiendo un fallo a propósito). L1–L6 y las 7 de W2 en verde. Falta: OK del usuario con capturas y publicar |
| 14 | W3–W7 | ⬜ |
| 16 | Listas de fin de año del año en curso también descubren discos | ✅ código y configuración (`descubrir_en_listas_anuales`); comprobándose con una recogida real |
| 17 | Fuentes que sustituyen a Heavy Harmonies | ✅ Ultimate Classic Rock y Burning Minds/Art of Melody (`docs/fuentes-y-generos.md`) |
| 15 | Por qué faltan los discos perdidos | ✅ 2 eran fallos de comparación y 1 un duplicado (corregidos: mismo nombre con "&", "and", "the"); quedan 5 reales con su causa |

## W9 navegación y usabilidad (4-dic) — 9 de 9 en la rama

El usuario: «la navegación y usabilidad es muy rara y mal hecha». Estudio nuevo de navegación (no solo de funciones),
con fuentes (Material 3, Apple HIG, NN/g, Baymard, apps de música), problemas medidos y diseño nuevo
(`docs/web.md`, `docs/web.md`, capturas de antes y después en `docs/capturas/ux/`):
- barra de 4 secciones (Novedades, Lo mejor, Próximos, Mi música) abajo en el móvil y arriba en pantallas grandes;
- cabecera compacta (logo, buscador, Filtros); familias y, solo en Novedades, las fechas rápidas;
- orden, Destacados, vistas e idioma pasan a Filtros (que empieza por Ordenar; los meses van plegados);
- el artista es una página con «←»; el disco ocupa toda la pantalla en el móvil con su barra («←», título, ‹ ›);
- cada sección y página con título y dirección propios; «Atrás» vuelve paso a paso.
Medidas: controles antes del contenido 27 → 20; el contenido empieza a 295 → 193 px (44 % → 29 %).
Comprobaciones X1–X9 en la prueba en navegador, incluidas 7 tareas típicas en ≤ 3 toques.
Además (4-dic): portadas 94,9 % → 95,6 % (Deezer vuelve a buscar en cuanto sale el disco; carátula de la página de
la reseña con la regla del título: 26). Pendiente de datos: Jack Barksdale «Finds His Place on» y «Michael Hurley’s
1964» son artistas mal leídos de titulares.

## Avisos abiertos (los detectó la validación automática)

- **Americana UK (4-dic)**: ahora responde con la comprobación anti-robots de Cloudflare («Just a moment…», 403).
  Regla del usuario: no se intenta saltar. La recogida la marca como bloqueada y sigue con el resto; se conservan sus
  358 reseñas ya publicadas (marzo–noviembre). Si sigue bloqueada, buscar otra fuente de reseñas de americana.

- **Louder Than War** (29-nov): responde con un **captcha** (SiteGround). Regla del usuario: no se intenta saltar.
  La recogida ya lo reconoce como bloqueo (`bloqueo.textos` en `data/config.yaml`) y deja la web; aviso al usuario.
  Si sigue, buscar otra fuente de reseñas de punk/post-punk/indie.
- **Heavy Harmonies** (principal fuente de AOR) sirve a las máquinas de GitHub unas reglas (robots.txt) que no
  permiten leerla; desde otras redes sí. Se respeta (regla del usuario). Tarea: **buscar fuentes de AOR que la
  sustituyan** (E1).
- Metal Planet y Blues Rock Review: vacías dos semanas **solo desde GitHub** (desde otras redes se leen). Se respeta; si siguen, buscar sustitutas (ver `docs/fuentes-y-generos.md`).
- "First Songs" (Mike Hurley, 1964): corregido en MusicBrainz (búsqueda por título y apellido); sale en la próxima ejecución.
- Punk, indie y cantautores no tienen fuentes especializadas propias (E1).
- 5 discos perdidos frente a Metacritic (28-nov): The Mary Wallopers (solo sale en listas de fin de año: usarlas
  también para descubrir), Formal Sppeedwear, Faust, Dis Fig, "Miley" (ninguna fuente los tiene: buscar fuentes de
  krautrock/experimental, indie e industrial). Editors, Los Bitchos, Echo & the Bunnymen y Neil Young sí estaban:
  eran fallos de comparación ("&", "and", "the"), ya corregidos con `util.clave_nombre`.

- **Familia que solo pone la fuente (29-nov, decidido por el usuario: «sí, hazlo»)**: la familia de una fuente
  especializada cuenta solo si el disco no tiene subgéneros claros de otra familia (`reglas.familia_de_la_fuente`,
  función `familias_de` con su prueba). Cambian 96 discos: Country 1.391 → 1.358, Hard rock 692 → 636, Rock y metal
  1.894 → 1.887; ninguno sale de la web (p. ej. Bryan Adams y Teenage Fanclub dejan Country; Iommi y Yngwie Malmsteen,
  Hard rock).
- **C20 estados de ánimo (29-nov, decidido por el usuario)**: fuera de W7 (solo 55 de 3.982 discos, 1,4 %, traen
  etiquetas de ánimo en las fuentes gratuitas). W7 queda en 9 requisitos.
- **Tidal (29-nov, pregunta del usuario)**: enlace fijo al disco en el 37 % (1.466 de 3.982, de MusicBrainz); en el resto,
  búsqueda en Tidal. Tidal bloquea las comprobaciones automáticas (403), así que la búsqueda no se ha podido probar desde
  aquí. Para tener enlaces fijos en todos: Odesli (song.link) a partir del disco de Deezer, gratis y con límite de
  10 consultas/minuto (≈ 4 h la primera vez, luego solo los nuevos) — propuesta.

- **Enlace de cada canción (29-nov, pedido por el usuario)**: cada canción de la ficha enlaza a su página en Deezer
  (enlace fijo). Los identificadores salen de las respuestas de Deezer ya guardadas (35.878 canciones publicadas, 0
  peticiones nuevas); `canciones_deezer` los guarda desde ahora. **song.link** (enlaces fijos de todas las plataformas)
  ha cerrado su acceso gratuito sin clave (responde "PUBLIC_API_ACCESS_DEPRECATED") y su robots.txt prohíbe todo: no se usa.



- **Sello y fecha desde Deezer (29-nov)**: `completar_con_deezer` (enriquecer) toma el sello y la fecha exacta de la
  ficha del disco en Deezer, solo si es el disco completo (no el sencillo de adelanto) y, la fecha, solo si cae a ≤ 60
  días de la aproximada (la de la reseña). 1.020 consultas a Deezer, sin bloqueos. En lo publicado: sello 74,6 % → 92,9 %,
  fecha exacta 85,1 % → 92,4 %. Con la fecha buena se unió un duplicado (Eternal Drak). Prueba en `test_servicios`.
- **Descartes revisados (29-nov)**: `data/revision_descartes.csv` guarda con sus pruebas los descartados con ≥ 2 reseñas ya
  revisados (Laurelyn Dossett: EP; The Darkness «Crock of Hits»: recopilatorio); la comprobación solo avisa de los nuevos.
- La prueba de la ficha abre ahora un disco con nota (el primero de la semana puede no tenerla y C4/C15 fallaban).

- **W4 completa (30-nov)**: portadas al 95,0 % de los publicados (J1). Las 47 que faltaban salen de la búsqueda de Apple
  (iTunes, sin clave, 4 s entre consultas: 160 consultas), guardadas en 250 px para la tarjeta y 1000 px para la ficha
  (`itunes()` guarda ahora la portada; en el proceso semanal se usa con los discos sin portada). W4: 2 de 2.
- **Reinicio del equipo (30-nov, 00:40)**: la descarga de artistas se paró en 2.400 de 2.993; se relanzó y siguió por donde
  iba (la caché guarda cada 100).

## Publicado en `main`

- 5-dic-2026: #28 (géneros nuevos para discos: 9 familias y 54 subgéneros, reclasificación completa con los 209 discos que solo estaban en `main`; 4.820 discos). Comprobado en la web real: `vivo.mjs` ES/EN, familias nuevas en el índice. Fases: W1–W6 y W8–W10 cumplen todo; W7 8/9 (F8 necesita 2025). Pruebas: pytest 179 y navegador en verde. Dos ajustes de validación al cambiar de taxonomía: R13 con `validacion.familias_afines` (country↔folk/blues, hardrock↔metal; 75,5 % → 91,6 %) y U6 por disco (≤ 420 B; hoy 383) en vez de 1,6 MB fijos.

- 4-dic-2026: #26 (W9 navegación nueva 9/9, portadas 95,6 %, datos de artista de W7, búsqueda con erratas). Comprobado en
  la web real: `vivo.mjs` ES/EN (3.980 discos) y navegación en móvil: 4 secciones, el contenido empieza al 24 % de la
  pantalla, «Lo mejor» con 100 puestos y «Atrás» vuelve a Novedades.
- 29-nov-2026: #21 (U10 velocidad), #22 (W8 completa), #23 (W5) y #24 (enlace de cada canción a Deezer, búsqueda en Tidal, familia de la fuente, F6, C9, índice por años), cada uno comprobado en la web real: `vivo.mjs` ES/EN; en #24 además la ficha de Fontaines D.C. con 11 canciones enlazadas, Tidal directo y «Comprar».
- 28-nov-2026: petición #11 fusionada. Desde ahora **cada ejecución en GitHub valida todas las capas** (fases
  `referencias` y `validar`, prueba en navegador y semáforo en el resumen de la Action).

## Último paso hecho

Pasos 3, 4 y parte del 7 (28-nov-2026). Hallazgos reales: 12 direcciones con el año escrito a mano (impide cargar 2025 cambiando un número); portadas 80 %; punk, indie y cantautores sin fuentes especializadas propias.

## Siguiente paso

**13-dic 00:57 UTC: carga completa LANZADA (run 49048478303, rama de trabajo, modo=completa); espera en cola detrás de una ejecución programada de main (49025023006, empezó 20:53 del 12-dic) por el grupo `datos`. No lanzar otra.

**13-dic (el usuario no mira el móvil hasta las 10:00 y autorizó lanzar la carga; no depender de él):**
1. Cuando Pruebas de la rama de trabajo dé verde con todo lo entregado por los agentes: lanzar UNA carga completa con `gh api repos/estebancobo-dot/novedades-discos/actions/workflows/semanal.yml/dispatches -f ref=claude/discografia-country-rock-web-a98s2b -f 'inputs[modo]=completa'` (guarda en `datos`, no publica). No lanzar otra mientras esa corra (grupo `datos`).
2. Si acaba «parcial», la reanudación automática (hasta 4) sigue sola; si no, `modo=reanudar`. No mirar con esperas: despiertan los avisos de GitHub.
3. Al terminar: `python -m scraper.verificacion`, `validar --puerta`, comprobar Pretenders y 12 artistas al azar; si cumple, la rama se fusiona sola (`publicar-rama.yml`). Si falla algo, corregir y relanzar solo lo necesario.
4. Después: pasar a `hecha` solo las tareas con Pruebas verdes y comprobadas en la web (`python -m scraper.verificacion`); medir fluidez en la publicada (`tests/e2e/fluidez.cjs --url`, `rendimiento.cjs`).
5. Seguir con las tareas pendientes de `python -m scraper.tareas --siguiente`, con agentes en paralelo con ficheros disjuntos y sin tocar `tareas.yaml` (lo actualiza la sesión principal).

## Plan de trabajo

Fuente de verdad del plan. Cada tarea tiene: **entradas** (de qué depende), **salida**, **cómo se
valida** (criterio comprobable), **quién** la hace y **estado**. Actualizado el 28-nov-2026.

**Plan único.** Incluye los requisitos de datos (`docs/requisitos.md`), los de la web y los procesos
(`docs/requisitos.md`, IDs A–K y P) y el estudio del estado del arte (`docs/estado-del-arte/README.md`).

### Estado (6-dic-2026)

El estado al día (cuánto está hecho, qué está en marcha y qué falta, con días) lo escribe solo `docs/estado.md`; el de **cada
petición del chat**, `docs/validacion.md` («Tus peticiones»). Lo que se ha cerrado en esta fase final del plan:

- **K1** reclasificar con los géneros nuevos · **K2** discos famosos (R43) y los reportados (R44) · **K3** reseñas por mes (se miden
  30 días después de acabar el mes) · **K4** respuestas ya dadas comprobadas solas (`data/respuestas.yaml`) · **K5** confianza de la
  fecha de cada disco y exactitud por fuente · **K6** fuentes candidatas probadas (`data/fuentes_candidatas.yaml`) y dos nuevas ·
  **K7** cargar 2025 (opcional, `ventana.anios_completos`).
- **W12**: confianza en la ficha (X20), lista plana al filtrar (X21), portadas lentas copiadas a la propia web (X22), «tal día como hoy» (F8).


### Bloque N · Lo que sigue (6-dic-2026, noche; pasos N1–N6 en `data/plan_cierre.yaml`)

En este orden: **N1** separar carga de datos y web (hoy chocan; no se empieza hasta que acabe la carga de 2025) · **N2** auditoría de mensajes
contra la web real (`docs/auditoria-mensajes.md` ya existe; falta revisar que cada prueba mide lo pedido) · **N3** velocidad y portadas · **N4–N6** mejoras
sacadas de AllMusic, AOTY y RYM (capturas en `docs/referencias/`). Cada una con su requisito y su prueba antes de darla por hecha.

### Lo que se hizo a mano y cómo queda automático

| Trabajo hecho en el chat | Qué queda | ¿Se repite solo? |
|---|---|---|
| Mapeo de 1.517 etiquetas | `data/mapeo_etiquetas.csv` (se reutiliza cada semana) + regla "sin palabra de género" | ✅ las nuevas: regla automática; las que tienen palabra de género esperan (Action con token o sesión) |
| Revisión de 60 discos | `data/revision_clasificacion.csv` | ❌ **solo se midió una vez** → pasa a ser el conjunto de referencia de V4 |
| 7 fallos de reglas encontrados | Código con pruebas | ✅ |
| Revisión de duplicados y descartes | Reglas nuevas con pruebas | ❌ la revisión no se repite → V2 y V3 |
| Estudio del estado del arte | `estudio/capturar.mjs` + `estudio/referencias.yaml` | ✅ repetible con un comando |
| Validación de la web | Pruebas de que funciona | ❌ **no se comprueba que se vea bien** → V7 |

### Bloque V · Validación automática de cada capa (lo primero)

Cada ejecución semanal mide cada capa contra referencias **independientes**, compara con la semana
anterior y pone un semáforo en el resumen de la Action. Si una capa cae por debajo de su umbral, la
Action lo marca en rojo y no publica en silencio.

| ID | Capa | Qué se mide, solo | Referencia | Umbral | Estado |
|---|---|---|---|---|---|
| V1 | Descubrimiento | % de discos de nuestros géneros que tenemos; **lista de los que faltan y por qué** (descartado con motivo, o nunca visto → fuente que falta) | Novedades de Metacritic, AnyDecentMusic, Wikipedia del mes (columna de género) | ≥ 90 % | ✅ `referencias` frente a Metacritic cada semana: 6,7 % perdidos (máx. 10 %), lista con el motivo |
| V2 | Duplicados | Discos con el mismo artista y título (o el mismo MusicBrainz) que siguen separados | Comparación interna | 0 | ✅ `duplicados` (0) |
| V3 | Descartes | Descartes por motivo y su cambio semanal; discos con ≥ 2 reseñas especializadas descartados como "otro género" | Semana anterior | sin saltos > 30 % | 🟡 historial y saltos ✅; falta el aviso de "descartado con ≥ 2 reseñas" |
| V4 | Clasificación | (a) acuerdo con el género de Wikipedia y de MusicBrainz/Discogs del disco; (b) acuerdo con la fuente especializada (hoy 94 %); (c) acierto sobre la muestra revisada, recalculado en cada ejecución | Wikipedia, fuentes, `revision_clasificacion.csv` | (b) ≥ 90 %, (c) ≥ 85 % | 🟡 (a) Wikipedia 98 % ✅ · (b) ✅ · (c) 79 % → regla de apoyo mínimo (41 de 45 en la simulación); se mide tras la recogida del 29-nov |
| V5 | Reseñas | % de reseñas emparejadas con su disco; notas fuera de rango; reseñas por disco frente a AnyDecentMusic | AnyDecentMusic | ≥ 80 % de las de ADM | ✅ AnyDecentMusic integrada; 52 % de discos con reseña |
| V6 | Datos por disco | Cobertura de portada, fecha, sello, idioma, enlaces | Semana anterior | portada ≥ 95 % (W4) | ✅ se mide con umbrales (portadas 80 % → W4) |
| V7 | Web | Pruebas de contenido (portada en la primera pantalla, título y artista, nota visible) + **capturas de cada pantalla en cada publicación**, guardadas para comparar | Capturas de la semana anterior | todas las pruebas | ✅ pruebas de contenido por requisito + capturas en cada ejecución, en ES y EN |
| V8 | Resumen | Semáforo por capa en la Action y en el informe; aviso si algo cae | — | — | ✅ fase `validar` y semáforo en la Action; puerta por fases (`--fase`) |

### Bloque W · Web (detalle en `docs/requisitos.md`)

| ID | Qué | Requisitos | Estado |
|---|---|---|---|
| W1 | Portada y tarjeta (estilo New Music Tracker); identidad propia | A1–A11, B1–B5, I1–I4 | ✅ publicada (#12); los 6 que faltaban (A3, A8, A10, B5, I2, I3) hechos en la rama: 20 de 20 |
| W1 | (añadido) Nombre propio "Cara A" / "Side A" y logo | L6 | ✅ |
| W2 | Página del disco (estilo Metacritic / AnyDecentMusic) **y web en español e inglés** | C1–C7, C13, C15–C19, J2, L1–L5 | ✅ 20 de 20, publicada (#13, 29-nov) |
| W3 | Rankings numerados, imprescindibles del mes, mejor de la semana | F1, F3, F7 | ✅ 3 de 3 (29-nov) |
| W4 | Portadas al 95 %; años por plantilla (cargar 2025 = cambiar un número) | J1, P1 | ✅ 30-nov (`validar --fase W4`: 2 de 2; portadas 95,0 %) |
| W5 | Artista, seguir, escuchados, favoritos | D1, D4, G2–G4 | ✅ 29-nov (`validar --fase W5`: 5 de 5) |
| W6 | Canciones, más del artista, semana / 30 / 90 días, tabla ordenable | C10, C11, E1, E9, J3 | ✅ 5 de 5 (29-nov) |
| W7 | Extras | D2, D3, E4, C9, F6, F8, J4–J6 (C20 fuera, decidido por el usuario) | ⏳ 8 de 9: falta F8 «tal día como hoy», que necesita otro año cargado (P1) |
| W8 | Usabilidad y velocidad (revisión del 29-nov) | U1–U10, R39, B6, E5, E10, I5, I6 | ✅ 29-nov (`validar --fase W8`: 18 de 18) |
| W9 | Navegación y usabilidad (estudio con fuentes, 4-dic) | X1–X9 | ✅ publicada (#26, 4-dic): 9 de 9 |
| W10 | Móvil Android (Pixel 9) y discos conocidos primero (peticiones del 4-dic) | X10–X14, R42, C21 | ✅ 7 de 7 en la rama; se publica con la reclasificación |
| W11 | Revisión de arriba a abajo (5-dic): idioma sin parpadeo, portadas en su sitio, «Limpiar», márgenes, ficha | X15–X19 | ✅ 5 de 5, publicada (6-dic)
| W12 | Confianza de la fecha, lista plana al filtrar, portadas propias | X20, X21, X22, P7 | ⏳ en la rama; se publica cuando la puerta cumple

**Orden:** V1–V8 y W1 a la vez → W2 → W3 → W4 → W5 → W6 → W7. Cada fase de la web se enseña con capturas
del móvil antes de publicarse.

Estados: ✅ hecha y validada · ⏳ en curso · ⬜ pendiente · 👤 necesita al usuario.

### Cómo encajan (qué va en paralelo y qué no)

```
            ┌────────────── en paralelo, sin esperar a nada ───────────────┐
            │ E1 fuentes nuevas · B3 rendimiento · documentación · pruebas  │
            └──────────────────────────────────────────────────────────────┘
A1 recoger ─► A2 etiquetas extra ─► A3 consolidar+clasificar ─► A4 mapear ─► A3' reclasificar ─► A5 informe ─► A6 web
   (fuentes en paralelo,              (servicios en paralelo)                                       │
    radar en paralelo,                                                                               ▼
    MusicBrainz en paralelo)                                   B1 muestra revisada ─► B2 ─► C1 petición a main ─► 👤 C2 Pages ─► C3 1.ª Action
```

- **Lo que no puede ser paralelo:** cada fase usa la salida de la anterior (no se puede clasificar
  un disco antes de recogerlo). Y cada web tiene un ritmo máximo: MusicBrainz 1 petición/1,1 s,
  Bandcamp 1/4 s (pedido por el usuario), iTunes 1/3,1 s.
- **Lo que sí va en paralelo:** dentro de cada fase, las webs distintas a la vez (6 fuentes, 4
  consultas a MusicBrainz, 6 discos en las etiquetas extra), y mi trabajo (pruebas, documentación,
  mejoras) mientras la máquina recoge.

### Corto plazo (esta semana): datos de 2026, calidad y publicación

#### Bloque A · Datos de todo 2026

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| A1 | Recogida completa (fuentes, radares, listas anuales, MusicBrainz, Bandcamp) | `fuentes.yaml`, `config.yaml`, cachés | `data/candidatos.json`, `estado_fuentes.json`, `listas_anuales.json` | Todas las fuentes "ok" o con motivo; 0 bloqueos nuevos sin anotar; discos en cada mes de enero a diciembre | máquina (`scraper.pipeline`) | ✅ 66/67 fuentes ok (Rush On Rock: verificación anti-bots, anotada); todos los meses de 2026 y anuncios de 2027 |
| A2 | Etiquetas extra (Deezer, iTunes, Wikidata, Discogs, Last.fm) | A1 | candidatos enriquecidos | Consultas > 0 por servicio, sin bloqueos; baja el % sin subgénero | máquina | ✅ Deezer 3480, Discogs 561, Wikidata 147; 397 discos resueltos. iTunes (403) y Wikidata (429) pararon: respetado; iTunes se vuelve a probar la semana que viene a 1/4 s |
| A3 | Consolidar (duplicados, no-novedades) y clasificar | A2, `taxonomia.yaml`, `mapeo_etiquetas.csv` | `data/discos.json`, `descartados.json` | ≥ 75 % con subgénero; coherencia con fuentes especializadas ≥ 90 %; duplicados dudosos revisados uno a uno | máquina + revisión mía | ✅ 85 % con subgénero, coherencia 94 %; 15 parejas dudosas revisadas → 3 reglas nuevas (abreviaturas, título idéntico, ediciones ampliadas); quedan 9 que son discos distintos |
| A4 | Mapear etiquetas nuevas | etiquetas pendientes de A3 | `mapeo_etiquetas.csv` | 0 pendientes o justificadas; ids validados contra la taxonomía (automático) | Wikidata + yo (plan Pro, en sesión) | ✅ **0 pendientes**: 1517 revisadas en sesión (306 a subgénero), 3202 por la regla "sin palabra de género" (muestra revisada); 0 ids rechazados |
| A5 | Informe | A3–A4 | `docs/informe.md` | Todas las secciones con datos de enero a diciembre; cifras coherentes entre secciones | máquina | 🟡 generado cada semana; la parte de validación pasa a V8 |
| A6 | Web con los datos de 2026 | A5 | `site/data/*` | Pruebas de navegador en verde, 0 infracciones de accesibilidad, revisión visual en móvil | máquina + yo | ❌ publicada, pero **la revisión visual falló** (sin portadas arriba, notas y artistas poco claros) → bloque W y V7 |
| A7 | "Lo mejor del año" con 2026 | A3 + listas anuales | vista en la web | Ranking 2026 coherente (discos con más reseñas/nota/listas arriba); 2025 por listas | yo | 🟡 orden ponderado hecho; presentación → W3 |

#### Bloque B · Calidad medida

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| B1 | Revisar una muestra de 60 discos (subgéneros correctos, parciales o no) | A3 | `data/revision_clasificacion.csv` + aciertos en el informe | Objetivo: ≥ 85 % correctos o parciales; cada error explicado y, si es de reglas, corregido | yo (plan Pro, en sesión) | ✅ 98 % correctos o parciales (79 % correctos); 4 causas corregidas en las reglas (ver abajo) |
| B2 | Revisar descartes por regla (muestra de cada motivo) | A3 | notas en el informe | Ningún disco nuevo descartado por error en la muestra | yo | ✅ una vez (4 fallos corregidos) → **se automatiza en V3** |
| B3 | Rendimiento de la web (Lighthouse, móvil) | web actual | cifras en `docs/requisitos.md` | Rendimiento ≥ 90 y accesibilidad ≥ 95 en móvil | yo | 🟡 hecho: 83–87 (antes 56) y accesibilidad 100; repetir con la web publicada |
| B4 | Cobertura por campo, coherencia, duplicados | A3 | informe § Calidad | Se publica cada semana | máquina | ✅ (con 5 meses) |

#### Bloque C · Publicación

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| C1 | Petición para pasar los cambios a `main` | A6, B1 | petición en GitHub | Pruebas de GitHub en verde | yo | ✅ #1 fusionada |
| C2 | Aprobar la petición y activar GitHub Pages | C1 | web pública | Settings → Pages → Source: GitHub Actions | 👤 | ✅ web en https://estebancobo-dot.github.io/novedades-discos/ |
| C3 | Primera ejecución de la Action en `main` | C2 | web publicada + datos | Ejecución en verde; la web abre en el móvil; resumen sin fuentes nuevas con problemas | máquina (👤 la lanza o espera al sábado) | ✅ semanal en marcha |

#### Lo que encontraron B1 y B2 (28-nov) y cómo se corrigió

| Problema | Ejemplo | Corrección | Prueba |
|---|---|---|---|
| Disco y sencillo con el mismo nombre en MusicBrainz: a veces se cogía el sencillo y el disco se descartaba | Willie Nelson – *Dream Chaser* | A igualdad, gana el disco (`musicbrainz.py`); se repiten las 338 búsquedas que dieron sencillo/EP | `test_mb_disco_y_sencillo_con_el_mismo_nombre_elige_el_disco` |
| "¿Es de nuestros géneros?" no miraba la tabla de etiquetas: screamo, bedroom pop… contaban como "otro género" | Roman Candle (screamo) | La comprobación usa también `mapeo_etiquetas.csv`; "electropop" pasa a "ninguno" (traía Pitbull y K-pop) | prueba de extremo a extremo |
| Webs especializadas marcadas como mixtas: sus discos sin etiquetas se perdían | Blues Blast (90), Loudwire (108), Blues Rock Review (15) | `familia_sin_subgenero` en `fuentes.yaml`: sin etiquetas de género, la familia de la web | `test_familia_por_defecto_de_fuente_mixta_solo_sin_genero_ajeno` |
| "Box set" en la descripción de un disco nuevo (formatos de venta) se leía como reedición | Darkthrone – *Pre-Historic Metal* | Regla estricta para descripciones largas (`reedicion_en_descripcion`) | `test_reedicion_en_descripciones_largas_...` |
| La categoría amplia de Discogs "Folk, World, & Country" daba "contemporary folk" | Morgan Myles (country) | Se ignora entera; "country"/"blues" explícitos suman su familia | `test_categoria_amplia_de_discogs_...` |
| "Experimental" o "avant-garde" a secas metían en metal discos de electrónica, clásica o hip hop | Hildur Guðnadóttir, Skrillex | Subgéneros frontera: solos no bastan en fuentes mixtas | revisados los 59 que cambian |
| Reediciones que la fuente etiqueta "Reissues"/"Box sets" | Rainbow – *In Concert 1976* | `etiquetas_no_nuevo` en `config.yaml` | `test_la_fuente_lo_etiqueta_como_reedicion_o_caja` |

Decisiones que no se tomaron (y por qué): **no** recortar subgéneros con poco peso (quitaba tantos buenos
como malos: The Jayhawks perdía "americana"); **no** poner subgénero por defecto a Heavy Harmonies (sería
inventar: mezcla hard rock, AOR, metal y glam). Errores conocidos que quedan: Blackhaine (rap) entra en
Blues por una etiqueta de MusicBrainz; Kontrast – *Imperium – Proteus* se trató como edición ampliada (dudoso).

### Medio plazo (próximas semanas): funcionamiento solo y mejora continua

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| D1 | Token de Claude Code (plan Pro) para mapear etiquetas en la Action | 👤 `claude setup-token` | secreto `CLAUDE_CODE_OAUTH_TOKEN` | La Action semanal aplica respuestas válidas (paso "Claude clasifica") | 👤 (opcional) | ⬜ menos necesario: desde el 28-nov la regla "sin palabra de género" resuelve sola los nombres (85 % de las etiquetas nuevas); las pocas con palabra de género esperan a la Action con token o a una sesión, sin bloquear nada (salen en "Sin subgénero") |
| D2 | Vigilancia semanal | Action | resumen de cada ejecución | Si una fuente sale "vacía", "bloqueada" o "error" dos semanas seguidas, se revisa su patrón | máquina + yo | ⬜ |
| E1 | Búsqueda continua de fuentes (synth/dark, punk, blues, cantautores) | `docs/fuentes-y-generos.md` | fuentes nuevas probadas | Cada fuente nueva probada con `scraper.probar` y documentada con su motivo | yo | ⏳ continuo |
| E2 | Listas de fin de año 2026 (salen en diciembre–enero) | Year End Lists, plantillas por año | "Lo mejor de 2026" con listas | La vista muestra las listas de 2026 | máquina (automático) | ⬜ |
| F1 | Revisar AOTY, RYM y AllMusic con el navegador del usuario | 👤 navegador | `docs/estado-del-arte/README.md` | Ficha de disco y filtros de las 4 webs descritos | 👤 + yo | 🟡 Metacritic en directo ✅; AOTY/RYM/AllMusic bloquean: estudiadas por su documentación y el código abierto que las lee; verlas en directo necesita el navegador del usuario |
| F2 | Mejoras de la web que salgan de F1 y del uso real | F1, opiniones del usuario | cambios en `site/` | Pruebas de navegador y accesibilidad en verde | yo | ⬜ |

### Largo plazo (opcional, a decidir por el usuario)

| ID | Idea | Qué haría falta | Coste |
|---|---|---|---|
| G1 | Años anteriores (2025, 2024…) completos | Más ventana en `config.yaml`; más horas de recogida | 0 € |
| G2 | Recomendaciones a partir de "Mi lista" | Solo en el navegador, con subgéneros y parecidos | 0 € |
| G3 | Avisos (correo o móvil) de discos de tus artistas | RSS ya existe; avisos al móvil requieren un servicio externo | 0 € con RSS |
| G4 | Notas y listas de usuarios | Cuentas y servidor: deja de ser una web estática gratuita | coste y mantenimiento |

### Hecho y validado

| ID | Tarea | Cómo se validó |
|---|---|---|
| H1 | Fuentes verificadas (≈70) y documentadas | Cada una probada con el robot real (`docs/fuentes-y-generos.md`) |
| H2 | Taxonomía con alias y mapeo de etiquetas; desde el 5-dic, **pensada para discos** (9 familias, 54 subgéneros, aprobada por el usuario) | Prueba de coherencia; `taxonomia_util` (≥ 10 discos por subgénero, ninguna familia > 30 %); `docs/fuentes-y-generos.md` |
| H3 | Web: cuadrícula, ficha, filtros, Mi lista, orden, calendario, lo mejor, RSS, .ics, app instalable | 50 comprobaciones en navegador (móvil y escritorio) |
| H4 | Robustez: reanudar, lecturas guardadas, escrituras atómicas, 429, fuentes que fallan | Pruebas unitarias y de extremo a extremo |
| H5 | Pruebas en GitHub en cada envío (cobertura ≥ 70 %, accesibilidad WCAG 2.1 AA) | Ejecuciones en verde en GitHub |
| H6 | LLM solo con el plan Pro; API de pago desactivada | Pruebas con cliente falso |
| H7 | Velocidad: fuentes, radar y etiquetas en paralelo sin pasar del ritmo de cada web | Prueba de ritmo con hilos; recogida real |
| H8 | Calidad medida en el informe y consolidación (duplicados, no-novedades) | Revisión manual de cada unión y descarte |

### Actualización 8-dic: mejoras por fase
Cada fase tiene ahora su lista de opciones gratuitas en `docs/arquitectura.md` (tarea N0.23); orden de trabajo vivo en `docs/tareas.md` (`python -m scraper.tareas --siguiente`).

---

<!-- fundido desde docs/progreso.md el 13-dic-2026 -->
## Qué significa «producto cerrado» y cuánto falta (7-dic-2026)

Escrito tras la queja del usuario: «cerca de 3 semanas de trabajo, no hay un producto cerrado ni un horizonte».

### El producto hoy
La web publicada (https://estebancobo-dot.github.io/novedades-discos/) ya funciona con 8.855 discos (2025, 2026 y lo anunciado de 2027),
reseñas, listas anuales, géneros, filtros y «Elige tu servicio». Se actualiza sola cada sábado. Las pruebas pasan y la puerta de publicación está abierta.

### Cerrado = estas tareas (las 8 de abajo y el resto de N1) (columna «Para cerrar» de `docs/tareas.md`)
| Tarea | Qué | Por qué cuenta |
|---|---|---|
| N0.13 | Reseñas de metal/synthdark hasta enero de 2025 (carga en marcha) | falla la comprobación `resenas_por_mes` |
| N0.4 | Acuerdo con Wikipedia con datos | requisito R13 sin comprobar |
| N0.10 | Bajar los discos «Sin subgénero» | 535 discos sin clasificar |
| N0.7 | Listas del usuario tenidas en cuenta, comprobado en la web | petición Q039/Q069 «parcial» |
| N3.3 | Portadas externas copiadas a la web | petición Q082 «parcial» (portadas lentas) |
| N3.4 | 262 discos sin portada | petición Q048 «parcial» |
| N3.7 | Velocidad en móvil ≥ 90 se mantiene | petición Q042 «parcial» |
| N7.1 | El sábado 12-dic la actualización semanal termina en verde y publica sola | demuestra que no hace falta vigilarlo |

### Lo que NO es necesario para cerrar (se hace después, por este orden)
N1 (separar datos y web) **sí cuenta para cerrar**: es lo que hace que una mejora de la web no espere a una carga de datos. Hecho el 7-dic: la publicación de la web ya tiene su propia cola (`publicar.yml`). Falta separar los datos en su propia rama (N1.1–N1.3, N1.7–N1.11).

Se hace después:
1. Mejoras sacadas de comparar las 105 capturas (N4.11–N4.21), N4.22/N4.7/N4.1, N0.6, N0.8, N3.5.

### Horizonte honesto
Si no aparece ningún problema nuevo: **sábado 12-dic** (la semanal es la prueba final). Depende de: que acabe la carga actual, dos cargas más
cortas (portadas y subgéneros) y de la cuota del plan: a 7-dic estaba al 84 % semanal y se agota esta noche. Si se agota, lo automático sigue
(carga semanal y publicación) y el resto queda guardado en `docs/relevo.md` para retomarlo cuando se renueve (viernes 22:00).
## N9.104 · portadas propias y primera pantalla sin parpadeo (13-dic-2026)

- **Hecho en código (falta la carga y CI verde):** `scraper/portadas.py` (`copiar_propias`) guarda cada portada de la ventana de inicio como webp de ≈250 px y ≤12 KB en `site/img/p/<hash>.webp`;
  `scraper/web.py` la usa si existe (`_portadas`), quita `portada_alt` de esos discos (N9.103-6.5 en parte), pone dirección completa en `og:image` y RSS y `canonical` en `d/` (6.1),
  y escribe en `index.html` las tarjetas visibles de «Esta semana» (hasta `web.previa_tarjetas: 24`; N9.102-4.4 sin JSON aparte). `publicar.yml` borra `site/data/discos.json` antes de subir (6.6).
- **Siguiente paso:** lanzar la fase `portadas` con la Action (`propias_max_por_ejecucion: 500`; ~3.400 discos = unas 7 ejecuciones) y medir con `tests/e2e/fluidez.cjs --url … --real`.

- **21-dic (auditoría de la web publicada, N9.478 y N9.479)**: carga relanzada con N9.475 (50904414854). Medido en móvil sobre la web real. Corregido: 1.800 páginas de artista decían «no está identificado» siendo falso; 35 registros que no son discos (listas, homenaje, ruido blanco) o repiten identificador salen de la web sin esperar carga; la puerta de publicación no frenaba nada desde el 5-dic (`| tee`) y la revisión de workflows no tenía lista de referencia. **Siguiente paso**: comprobarlo en la web publicada; copiar las 132 portadas remotas y las miniaturas de 200 px (`fases=portadas,web`, cola propia; pedir permiso antes); seguir con las tareas web `en_curso`.
