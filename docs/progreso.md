# Progreso (se actualiza en cada paso)

Si la sesión se corta, la siguiente empieza por aquí. Cada línea de "Hecho" está subida a GitHub.

## Objetivo actual

**Validación automática y en profundidad de todas las capas y procesos frente a todos los requisitos**
(bloque V de `docs/progreso.md`), y después la web nueva (W1–W7). Pedido por el usuario el 28-nov-2026:
"revisar todo automático y al 100 % en profundidad, de todas las capas y procesos; todo reanudable".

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

**(7-dic mañana) Hecho:** petición 156 apuntada (Q099). N0.5 y N0.9 con prueba (`tests/test_descartes_y_animos.py`). N4.9: comparativa de las 105 capturas en `data/comparativa_referencias.csv` (una fila por captura; lo que falta → tareas N4.10–N4.21 o «rechazada» con motivo; lo comprueba `tests/test_comparativa_referencias.py`). N4.8 «Lo mejor» por género/mes/semana (X37; el género ya filtraba por las pestañas, falta solo la prueba). Carga de 2025: run 47733267325 en marcha; despertador a las 07:28 UTC. Prueba inestable corregida: X25 esperaba las pestañas tarde (falló una vez en GitHub, 7-dic 06:46). Hecho también N4.10 (flechas de semana, X57) y N4.7 en código. Siguiente: N0.10, N4.1, N4.7, N4.10…, preparar N1.

**(6-dic noche) Hecho en local mientras corría la carga de 2025:** N4.2 filtro por tipo (X31), N4.3 orden (X32), N4.4 no aplica (sin singles en los datos),
N4.5 fila con portada/año/reseñas/nota (X34), N4.6 puesto del año en la ficha (X35). N5.1 pantalla «Géneros» (X38: cada subgénero con su nº real; tocarlo filtra con el mismo nº; pestaña «Géneros» junto a las familias, `?generos=1`). N5.2 hecha (X39: `?genero=`, recarga, «Atrás», miga). N5.3 hecha («Under the radar», X40, criterio en config). N5.4 hecha (X41, inglés completo). Paso N5 terminado. N6 hecha («Mi servicio de escucha», X42–X44). N7.2 y N7.3 hechas (scripts/subir.sh), N7.1 en curso (esperar 10 ejecuciones seguidas sin fallo en la Action). N2.2 y N2.7 hechas (X45; fase auditoría). N2.1 hecha (data/revision_mensajes.csv: 26 peticiones de web: 14 «sí» y 12 «parcial», que abren tareas N2.8, N2.9, N2.6, N3.x y N0.7). N2.8 y N2.9 hechas (X46–X49; Q010, Q011, Q012, Q037 pasan a «sí»). N2.3–N2.6 hechas (X15–X18 a 4 anchos; capturas 6×3 en docs/capturas/revision; textos ≤ 130 y sin jerga; enlace directo vigilado). N3.1, N3.2, N3.6 y N3.8 hechas (la ficha con 4G pasó de 10,4 s a 0,3 s: detalle en 32 trozos por mes y sin esperar al índice del año; web.py cambia la forma de data/fichas). Siguiente: N3.3–N3.5, N3.7 (Lighthouse: se mide en la Action tras publicar) y, tras la carga, N1 y N0 (ver docs/tareas.md); luego el resto de `docs/tareas.md`.
Lección: una prueba que cambia el tamaño de la ventana debe devolverlo como estaba (rompió la de escritorio).

**Lista detallada: `docs/tareas.md` (53 tareas con su comprobación automática; fuente `data/tareas.yaml`).**

**(6-dic noche) Pasos N1–N6 de `data/plan_cierre.yaml` / bloque L de `docs/progreso.md`.** Orden: 1) esperar el aviso de la carga de 2025 (Action
47663091166, rama de trabajo; el usuario ve MusicBrainz ~1350/16769 a las 17:39 y casi todo son consultas reales, así que **puede volver a cortarse
por tiempo**: si pasa, relanzar `completa`); 2) con la carga acabada: fusionar a `main`, `vivo.mjs`, mirar R6/R44/R13; 3) N1 separar datos y web;
4) N2 auditoría de mensajes; 5) N3–N6. Regla del usuario: no preguntarle cosas técnicas, decidir y avisar en una frase. Contexto de la sesión al 68 %: abrir sesión nueva.

**Regla (29-nov):** las fases las valora Claude contra los requisitos (`python -m scraper.validar --fase WN`).

1. ✅ Publicado y comprobado en la web real (29-nov): W1, W2, W3, W6 (#13–#15); U1 "atrás" cierra la ficha y U6 carga ligera
   (#16); filtros de fecha rápidos y todos los años y meses (E11, E12, #17). Cada publicación se comprueba sola (`vivo.mjs`).
2. ✅ **U10 velocidad** (29-nov, #21): Lighthouse móvil de la web publicada **90–97** (antes 70–77; se guarda la medida
   del medio, 90, en `data/lighthouse.json`). Cómo: índice partido (`data/inicio.json` para la portada y el completo al
   usar la página o cuando la vista lo necesita), la previa de `index.html` se transforma sin quitarla (`fusionar`),
   portadas con `srcset` por anchos y el índice se pide cuando han llegado las primeras portadas. Las diferencias entre
   medidas vienen del tiempo de respuesta del servidor de GitHub (60–400 ms). Corregido después: el pie contaba solo los
   discos del índice de inicio (ahora `total`).
3. ✅ **W8 completa (18 de 18, 29-nov), publicada (#22)** y comprobada en la web real (`vivo.mjs` ES/EN; Lighthouse móvil 86–91,
   se guarda la del medio, 91; la misma medida en local antes y después de #22 da igual: las diferencias son del equipo): U1–U10, R39, B6 marca «Directo», E5 «Solo de mis artistas», E10 periodos cortos por
   día con línea de tiempo, E11, E12, I5 escritorio (comprobado), I6 modo oscuro (comprobado con accesibilidad). **Datos**
   (visto al probar U9): Heavy Harmonies pone recopilatorios antiguos de varios artistas bajo el "artista" *Compilations*;
   nueva regla `reglas.artista_generico` (recogida y clasificación) → 8 discos fuera.
4. ✅ **W5 (5 de 5, 29-nov)**: página del artista (D1, `?artista=`; desde la ficha y las sugerencias), seguir artistas
   (G4, en este navegador; lista en Mi lista) y sus novedades arriba en la portada (D4). «Solo de mis artistas» (E5)
   incluye ahora a los que sigues. **Aviso de datos**: la página junta por nombre, así que artistas homónimos se mezclan
   (p. ej. «Stone»: 4 discos de grupos distintos). Mejora pendiente: separar por identificador de MusicBrainz cuando lo haya.
5. **W7 (en curso, 29-nov)**: hechos F6 «un disco por artista» en Lo mejor y C9 «Comprar» (Bandcamp, Qobuz). En marcha
   (`scraper/artistas.py`, fase `artistas` del proceso, tras `clasificar_2`): origen del artista (J4/D2/E4: ciudad y país
   de MusicBrainz, sacado de las respuestas ya guardadas), discografía (J6/D3: release-groups, ≤ 1 petición/s, ~2 h la
   primera vez, caché `data/cache/artistas.json`, se refresca a los 60 días) y popularidad (J5: oyentes de ListenBrainz, en
   lotes). La web: origen y discografía en la página del artista (`site/data/artistas/<clave>.json`), homónimos por
   separado (por identificador de MusicBrainz), filtro por país en Filtros y oyentes en la ficha. Comprobaciones nuevas:
   `origen_artistas`, `discografia_artistas`, `popularidad_discos` y pruebas D2, D3, E4. **C20** (estados de ánimo): solo
   55 de 3.982 discos (1,4 %) tienen etiquetas de ánimo en las fuentes gratuitas → no se puede sin inventar; propuesta al
   usuario: sacarlo de W7. **F8** («tal día como hoy») necesita otro año cargado (P1). **Publicación**: el 29-nov la de #23
   falló otra vez por "No artifacts named github-pages" aunque el paquete ya se listaba; se volvió a lanzar y la Action
   hace ahora un segundo intento a los 30 s. W5 publicada (#23) y comprobada en la web real.
6. **P1, paso 1 (29-nov, hecho en la rama)**: índice por años. `data/anio/AAAA.json` (uno por año) y en
   `data/inicio.json` los recuentos por año y por mes; la web pide solo los años que necesita lo que se ve (al empezar a
   usarla, este año y los próximos; buscar, sello, Mi lista o un artista, todos). Así cargar 2025 no hace más pesada la
   portada ni lo reciente. Prueba: un periodo de un año solo descarga ese año. Paso 2: `ventana.anios_completos: [2025,
   2026]` y recogida completa (después de terminar la fase artistas, para no pasar de 1 petición/s a MusicBrainz).
7. W4 portadas 94 % → revalidar tras la recogida del sábado. Después W5 (artista) y W7 (extras).
8. Cargar 2025 (P1): antes, índice por años (cada año en su archivo) para que la web no pese el doble.
9. **Datos y reseñas (4-dic, en la rama)**:
   - Artistas leídos de titulares («Jack Barksdale Finds His Place on», «Michael Hurley’s 1964», «Charley Crockett
     Surprise»): regla `reglas.artista_resto_titular` + `artista_desde_etiquetas` en `scraper/recoger.py` (usa la etiqueta
     de la propia fuente; los nombres de grupo como «Buck Owens and the Buckaroos» no se tocan; prueba en
     `tests/test_config_y_datos.py`). KLOF descarta reediciones en el titular.
   - **No Depression** (5 → 142 críticas de 2026) y **Glide** (2 → ~400): se leen sus listas de críticas con páginas en vez
     del RSS (que solo trae las 10–15 últimas entradas).
   - Sin arreglo fácil: MelodicRock casi no publica críticas desde junio (no es fallo de lectura); la lista de Holler no
     lleva fechas (su mapa del sitio sí, pero con fechas de modificación poco fiables).
   - En marcha (scratchpad `cadena2.sh` y `cadena3.sh`): relectura de 10 webs de reseñas desde enero (`paginacion.hasta:
     400`) y radar de Deezer ampliado (6.000 artistas y vecinos); después No Depression, Glide, Americana Highways y KLOF
     con la regla nueva, y `pipeline --desde=enriquecer`. Si un reinicio los corta, relanzar (las cachés lo reanudan).
10. **Tus 85 mensajes apuntados (4-dic, hecho)**: `data/peticiones.yaml` (71 peticiones con sus requisitos; 1 rechazada:
    saltarse Cloudflare, por tu propia regla) y la comprobación `peticiones_registradas` (P9); su estado sale en
    `docs/validacion.md` («Tus peticiones»): 54 cumplidas, 16 pendientes. Regla nueva en `CLAUDE.md`: cada mensaje se
    apunta ahí en el mismo paso. Documentados `docs/fuentes-y-generos.md` (de dónde sale cada género, R46) y «Cómo se completan
    los datos» en `docs/arquitectura.md` (R47). **Fallo encontrado y corregido**: la recogida semanal (solo relee 3
    semanas) y las parciales (`--solo`) borraban los descartes anteriores, la fecha de la última recogida completa y los
    bloqueos de otras webs; por eso no se sabía por qué faltaban discos famosos (prueba nueva).
11. **Discos famosos primero (4-dic, R42, en la rama)**: fama de cada disco de 0 a 100 con seguidores del artista en Deezer
    y oyentes en ListenBrainz (la mejor de las dos), oyentes del disco, reseñas, listas y Wikipedia
    (`scraper/artistas.py` → `data/fama_artistas.json`; pesos en `web.fama`). Los puntos de la tarjeta son la fama en
    quintiles; cada semana va de más a menos puntos y los de 1–2 puntos quedan plegados tras «Ver N discos menos
    conocidos». Comprobaciones: `fama_cobertura` (≥ 95 % con alguna medida) y la prueba en navegador R42.
12. **Móvil Android (4-dic, W10, en la rama)**: logo → inicio sin filtros (X10), «Quitar filtros» primero en cuanto hay
    uno (X11), leyenda «¿Qué significan las marcas?» (X12), prueba completa en tamaño Pixel 9 412 × 923 (X13), «Esta
    semana» solo si lo es, con el reloj del móvil (X14), 5 fechas rápidas arriba y todas en Filtros. W10: 6 de 7 (falta
    `fama_cobertura`, 91,7 %, hasta que termine la descarga de seguidores de Deezer).
13. **Hecho (5-dic)**: fama al 96,6 % (`fama_cobertura` en verde, W10: 7 de 7); `data/estado_fuentes.json` corregido;
    la recogida guarda ahora por qué se descarta cada disco famoso (`famosos_presentes` 91,3 %: 158 de 173; los que
    faltan por EP, directo o recopilatorio cuentan aparte con su motivo, `validacion.famosos_motivos_validos`). El
    equipo se reinició a las 06:53 y cortó la recogida (MusicBrainz 4.150 de 4.211): relanzada como `cadena5.sh`
    (scratchpad: radar de Deezer + No Depression, Glide, Americana Highways, KLOF y Wikipedia con `--fusionar`, y
    después `pipeline --desde=enriquecer`; logs `cadena5.log`, `fuentes5.log`, `pipeline8.log`).
14. **Géneros pensados para discos (5-dic, R48, mensajes 86 y 88)**: el usuario preguntó si el árbol sacado de la
    agenda de conciertos sirve para discos (no: 156 subgéneros, 69 con menos de 10 discos, «Rock y metal» con el 47 %)
    y **aprobó la propuesta tal cual**. Aplicada con `python -m scraper.migrar_taxonomia` (nuevo, reutilizable):
    `data/taxonomia.yaml` con 9 familias (Country y americana, Folk y cantautores, Blues, Hard rock y AOR, Metal, Rock,
    Punk y garage, Indie y pop-rock, Synthwave y dark wave) y 54 subgéneros con nombre y explicación en español e inglés
    y todos los alias de los antiguos (`antes`); trasladados `mapeo_etiquetas.csv` (254 etiquetas),
    `revision_clasificacion.csv` (37 filas), la familia de 5 fuentes (las de metal → `metal`, RMR folk → `folk`) y
    `estado_fuentes.json`. Ids de familia conservados para no cambiar RSS ni calendarios (`rockmetal` → `metal` + `rock`,
    `cantautores` → `folk`). Quitado `scraper/importar_taxonomia.py` (la importación de la agenda). Documentado en
    `docs/fuentes-y-generos.md` (de dónde sale cada familia). **Falta**: reclasificar (`pipeline --desde=enriquecer`, en cuanto
    acabe la recogida en marcha) y volver a pasar `migrar_taxonomia` para las listas de fin de año y el estado que
    escriba la recogida; hasta entonces las pruebas de formato de `data/discos.json` fallan (ids antiguos).
15. **Forma de trabajar (5-dic, mensaje 90)**: el usuario se queja con razón de que su mensaje de las 23:06 (géneros)
    estuvo 8 horas sin respuesta y de que todo depende de la sesión y gasta sus tokens. Comprobado en la conversación
    guardada: sus 8 mensajes desde las 21:39 del 4-dic están apuntados (Q063–Q074). Cambios: regla 7 de `CLAUDE.md`
    (contestar primero), regla 8 y P10 (lo largo con la Action en la rama, que ya no publica fuera de `main`; comprobación
    `trabajo_largo_en_github`).
16. **Estado sin preguntar (5-dic, mensaje 91, P11)**: `docs/estado.md` se escribe solo (al empezar y acabar cada fase
    del proceso y en cada validación, `scraper/estado.py`): % de requisitos y de peticiones cumplidas, fases de la web,
    qué está en marcha, qué falta para terminar con los días estimados (`data/plan_cierre.yaml`; cada paso se da por
    hecho cuando sus requisitos están en verde) y las peticiones pendientes. Comprobación `estado_al_dia`.
17. **Siguiente**: cuando acabe `cadena5.sh`: motivos de los famosos que faltan, Caitlyn Smith y Zeitgeist, reseñas de
    discos conocidos; `validar --fase W1…W10`, prueba en navegador, petición a `main` y publicar si todo cumple (la
    Action del sábado 5-dic en `main` puede chocar con los datos de la rama). Después, la taxonomía si el usuario la decide.
18. **Hecho (5-dic, K1)**: reclasificación con los géneros nuevos publicada (#28). **Siguiente (en este orden)**: K2 famosos al 95 %
    (R44: Caitlyn Smith, Zeitgeist; `famosos_presentes` 167 de 197), K3 críticas de discos conocidos y reseñas por mes (R45, R26),
    K4 comprobaciones de lo ya contestado, K5 confianza por fuente, K6 fuentes de punk/indie/cantautores/synth, K7 cargar 2025 (opcional).
    **Arquitectura decidida (mensaje 99)**: lo largo lo hace la Action en la rama, no la sesión (regla 8); falta que la Action
    compruebe W1…W10 y fusione sola a `main` (visto bueno del usuario, 5-dic). `acuerdo_wikipedia` sale «sin datos» en la sesión
    porque `data/cache/lecturas/` no se guarda en git; en la Action sí tiene datos.
19. **Fusión automática a `main` (5-dic, en la rama)**: `.github/workflows/publicar-rama.yml`. Cuando «Pruebas» termina en verde en una
    rama `claude/**` y `data/estado_pipeline.json` dice `terminada` (ningún proceso a medias): une `main` en la rama (si hay
    conflictos se para en rojo), pasa la prueba en navegador y `python -m scraper.validar --puerta` (fases W1…W10 de
    `publicacion.fases` en `data/config.yaml`, menos `publicacion.aceptados`: hoy F8), abre la petición, la fusiona y pide a
    `semanal.yml` publicar (`modo=publicar`: solo la web, sin recoger). Prueba: `test_puerta_de_publicacion`. GitHub ejecuta este
    workflow tal como está en `main`, así que **funciona desde que este cambio se fusione a `main`** (la primera vez, a mano).
    Para quitar F8 de `aceptados`: K7 (cargar 2025). Fusionado a `main` (#29). Probado en GitHub: el modo `publicar` de `semanal.yml` (publica sin recoger, web real con `vivo.mjs` en verde) y
    `publicar-rama.yml` sin nada que fusionar (para a tiempo). **Sin probar aún**: el camino de fusión real (abrir la petición con el token
    de la Action y fusionar); se verá la próxima vez que una rama tenga cambios. Si falla por permisos, activar en Settings → Actions →
    «Allow GitHub Actions to create and approve pull requests» (cae a la fusión directa si no).
20. **K2 famosos (5-dic, en la rama)**: de los 30 famosos que «faltaban», 26 eran R&B actual (Drake, Ariana Grande…): el alias «R&B» de
    *Soul-blues y R&B* los daba por «nuestros». Nueva regla `reglas.alias_ambiguos` (config): «R&B» solo no basta (en la referencia de
    Wikipedia y en el descarte de la recogida); con «Blues» sí. `famosos_presentes` (R43): 167 de 172 = 97,1 %, en verde. Quedan 5
    explicados: We the Kingdom (cristiano contemporáneo), Madeon y Tove Styrke (electropop) y Nia Archives (jungle) son de otros
    géneros; **Violet Grohl** (grunge) se descartó mal porque su única etiqueta en MusicBrainz era «female vocals» (no es un género):
    arreglo pendiente en `recoger.enriquecer_mb` (descartar solo con una etiqueta que sí sea de otro género).
    **R44**: Caitlyn Smith – Peace in My Mind (16-oct-2026) y Zeitgeist – These Colours (6-nov-2026) existen en Deezer pero no
    entraron: Caitlyn sale como vecina del radar (3 coincidencias) y aun así no está; se lanza la recogida completa con la Action en la
    rama para ver si el radar la trae (si no, hay un fallo en la fase de vecinos). Zeitgeist (conjunto de música nueva de Minnesota en
    Deezer) puede no ser de nuestros géneros: se verá en la clasificación. Cuando la Action termine, `publicar-rama.yml` fusiona sola.
21. **Revisión de la web de arriba a abajo (5-dic, mensaje 109, W11, en la rama)**: el usuario: «la página da pena: carga en español y
    pasa a inglés, márgenes mal, portadas lentas, filtros que no funcionan». Revisado con el navegador sobre la web real (móvil y
    escritorio). Hallado y arreglado (cada uno con prueba automática que falla en la versión anterior y pasa en la nueva):
    - **X15 idioma**: los textos fijos (barra, cabecera) salían en español hasta que llegaban los datos; ahora se aplican en cuanto llega
      el idioma y, hasta entonces, la cabecera y la barra se ocultan si el idioma no es el de la página (`espera-idioma`). 0 fotogramas en español.
    - **X16 portadas**: `fusionar` (U10) reutilizaba por posición las tarjetas escritas en la página, y mientras cargaba la portada nueva
      se veía la de OTRO disco (p. ej. «Doomsayer» con la de Peter Gabriel). Ahora una tarjeta de otro disco se sustituye entera.
    - **X17 «Limpiar»** no reiniciaba el orden ni Destacados (la dirección seguía con `?orden=nota`).
    - **X18 márgenes** de la hoja de Filtros: «VISTA» y «Desde/Hasta» iban pegados (0 px); ahora ≥ 8 px. Buscador acortado («Buscar artista, disco…»).
    - País «XW» salía tal cual en el selector: ahora «Mundial» / «Worldwide» (y «XE»).
    - Espera previa a los datos 1,2 s → 0,6 s.
    **Sin arreglar todavía (pendiente)**: (a) 358 portadas dependen de Cover Art Archive (redirecciones, 1,2–1,7 s) y 262 discos no tienen
    portada: copiar miniaturas a `site/` en la fase web; (b) «Sin subgénero» tiene 535 discos; (c) con un filtro, la portada agrupa por
    semana («La semana pasada · 2 discos») aunque el botón diga «Ver 187»: pensar una vista de resultados plana al filtrar.
22. **Revisión de todas las pantallas (5-dic, tras «yo no la he visto entera»)**: capturas y lectura de Novedades, Lo mejor, Próximos, Mi música,
    ficha y artista (móvil). Nuevo fallo (X19): en la ficha las reseñas llegaban al borde derecho (una palabra larga ensanchaba la columna;
    ahora `minmax(0,1fr)` + `overflow-wrap`) y la barra tenía dos «‹» seguidos (volver y anterior): ahora «←» y un grupo «‹ ›».
    **Cómo se valida desde ahora (regla del usuario: no basta el semáforo)**: cada queja visible se convierte en una prueba que falla con la
    versión anterior de la web (se comprueba ejecutándola contra `git show HEAD:site/…`) y pasa con la nueva; además se mira la captura de
    cada pantalla y se envía al usuario. **Datos vistos y sin arreglar**: «Crock of Hits» (The Darkness, recopilatorio) está publicado aunque
    `data/revision_descartes.csv` dice que se descarta; 262 discos sin portada (círculo gris); «Sin subgénero» 535.

23. **Fusión automática y puerta (5-dic)**: `publicar-rama.yml` ahora usa `scraper/unir_main.py` (resuelve solo los conflictos de datos generados).
    Orden de la vista previa y de la app igualados por `id` (portadas equivocadas). `validar --puerta` abierta: `sin_secretos` ignora ficheros
    que git lista pero ya no existen; las claves `pais.XW/XE` se reconocen como prefijo dinámico. **Siguiente**: comprobar el PR automático
    (¿«Allow GitHub Actions to create pull requests» activado?), miniaturas propias, vista plana al filtrar, R44, K3–K6.
24. **Plan K2–K7 en una noche (6-dic, mensaje 117: «hazlo todo hasta acabar el plan»)**: K4 hecho (`data/respuestas.yaml` + comprobaciones
    `respuesta_*`, `plan_y_commits_de_fase`, `sin_jerga`); K3: «reseñas por mes» mide un mes cuando han pasado 30 días desde su fin;
    K5 hecho (confianza de la fecha alta/media/baja por disco, exactitud por fuente en `data/confianza_fuentes.json`, línea en la ficha, prueba X20);
    K6 hecho (`data/fuentes_candidatas.yaml`: 26 candidatas probadas, 2 activadas: Beats Per Minute y Folking; el resto con su motivo);
    F8 «Tal día como hoy» en «Lo mejor» (se llena sola al cargar otro año). `americanauk` y `klof` llevan `familia_sin_subgenero: country`
    (Diana Darby – Otterson, Our Man in the Field – Silverado). `pipeline.git_guardar` resuelve conflictos de datos generados.
    **Lección**: no subir a la rama mientras corre una recogida completa (el choque en docs/estado.md la paró a las 04:05).
    **Siguiente**: recogida completa en la Action (Caitlyn Smith, las 2 fuentes nuevas, americanauk/klof) → mirar R44 y descartes; después K7
    (`ventana.anios_completos: [2025, 2026]`) en otra Action.
25. **Sin vigilar (6-dic, mensaje 119: «yo no puedo estar mirando eso»)**: lo que corre solo en GitHub (la recogida completa con 2025, la fusión
    a `main`, el despliegue y `vivo.mjs` tras publicar) no se vigila con sondeos: queda **una sola revisión programada** (`send_later` a las
    13:20 UTC, tarea «Revisar carga de 2025») que mira el resultado, arregla lo que falle y deja el resumen. Si la recogida no ha acabado,
    reprograma otra de 120 min. **Corrección (mensaje 120)**: sin esperas ni sondeos: la sesión está suscrita a la PR #30 (cerrada) y el flujo
    `aviso.yml` comenta ahí al terminar cada recogida/publicación y cuando algo falla, lo que despierta a la sesión sola. Las recogidas cortadas se reanudan solas cada día a las 04:47 UTC.

### 26. 6-dic (tarde) — respuesta al mensaje 123 (Q085): ficha lenta, «Limpiar», Tidal
- **Medido** en la web publicada (conexión rápida del servidor): la portada de la ficha tarda 0,1–0,9 s y es de 1000×1000 px,
  de servidores externos; en móvil real será peor. Además la imagen de la ficha llevaba `loading="lazy"` (retraso añadido).
  **Arreglado** (X29): la portada pequeña del listado sale al instante, la grande (600 px) se funde encima, y la de la ficha ya no es perezosa.
- **«Limpiar»** funcionaba con los filtros del panel (sello, fechas, nota) pero NO quitaba la búsqueda, el género de arriba ni el artista.
  **Arreglado** (X30) con prueba en el navegador.
- **Tidal**: el botón siempre fue `tidal.com/search?q=…` salvo si el disco tiene su identificador (1931 de 5245 discos), en cuyo caso
  el enlace es `tidal.com/album/ID`, que sí abre la app. Es lo único comprobable; no hay forma de abrir la app sin identificador.
- Fallo propio hallado: `requisitos.yaml` tenía la clave `W12` repetida y la segunda borraba la primera (X21 y X22 nunca se comprobaban).
  Unificada + prueba `test_yaml_sin_claves_repetidas`.
- **Pendiente** (no hecho aún): X23–X28 (fechas→lista plana, discografía con color, márgenes de escritorio, chips de fechas, listas anuales completas),
  medir la navegación entre listados, 237 portadas por copiar. NO se sube a la rama mientras corra la Action de 2025 (en curso).
- **X23 hecho** (6-dic): un rango de fechas largo, «Este año» o «Todas las fechas» ahora dan la lista plana de resultados (`hayBusqueda()` cuenta las fechas); prueba en el navegador en `tests/e2e/web.mjs`. Siguen X24–X28.
- **X24 hecho**: en la discografía, el disco reseñado lleva punto de color y enlace en el color de acento; el no reseñado va en gris. Prueba en el navegador.
- **X25 hecho**: a más de 1280 px la cabecera se alinea con el contenido (antes el logo iba a 16 px y el contenido a 336 px en 1920). Prueba a 1280, 1600 y 1920 px.
- **X27 hecho**: filtros rápidos de fecha arriba con nombres cortos (Semana, Año, Todas) y más compactos: caben enteros a 360 px en español e inglés; en Filtros siguen los nombres largos. Prueba en el navegador.
- **X26 hecho (en lo que se puede comprobar)**: con identificador, Tidal/Spotify/Apple llevan al disco (en móvil abre la app); sin él son una búsqueda y ahora la ficha lo dice con una nota. No se puede probar desde aquí que el móvil abra la app: solo que el enlace es el correcto.
- **X28 hecho**: «Lo mejor» tiene una sección «Listas de fin de año» con cada lista (medio) y sus discos, para cada año (site/data/listas/<año>.json, generado por scraper/web.py). yearendlists se lee desde 2019 (antes 2025): se verá en la próxima recogida; hoy 2019–2024 tienen solo 1–2 listas. Orden alfabético: no se guardaba el puesto.

### 27. 6-dic (noche) — auditoría de mensajes (mensajes 138–139, Q093; el usuario dijo «sí, haz el punto 1»)
- Nuevo `scraper/auditoria.py` (`python -m scraper.auditoria`) → `docs/auditoria-mensajes.md` y `data/auditoria_mensajes.json`: cada una de las 92 peticiones
  cruzada con sus requisitos y con la evidencia real (prueba en navegador / solo datos / sin prueba / falla). Resultado: 16 con prueba en navegador,
  71 solo con datos (la mayoría son de datos, fuentes y procesos, no de la web), 5 fallan (R6, R13, R44: las de la recogida de 2025), 1 rechazada.
- Hallado: 4 peticiones de «Lo mejor» (Q029, Q037, Q039, Q069) se daban por cumplidas solo con datos. `R7` y `F4` ahora también exigen su prueba en navegador
  (`web:mejores`, `web:X28`). Quedan solo con datos `R39` (Lighthouse, medida real) y `F5` (orden ponderado: sin prueba en navegador todavía).
- Pruebas `tests/test_auditoria.py`: ninguna petición sin evidencia y ningún requisito de web comprobado solo con datos (salvo R39 y F5).
- **Límite que hay que decir**: la auditoría automática dice si hay prueba y si pasa, no si la prueba comprueba bien lo que el usuario quería decir.
  Siguiente: revisar, petición por petición de la web (22 + las de ficha/listados), que la prueba mide lo pedido (con capturas), empezando por los mensajes 85, 109, 122, 123.


---

<!-- fundido desde docs/progreso.md el 13-dic-2026 -->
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