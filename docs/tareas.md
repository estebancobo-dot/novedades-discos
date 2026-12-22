# Tareas detalladas

Escrito solo por `python -m scraper.tareas` desde `data/tareas.yaml`. Una tarea está hecha cuando **su comprobación pasa**.

**837 tareas** · pendientes 486 · en curso 178 · hechas 173

## Ahora: 53 tareas en 6 bloques

Se hacen en este orden. Detrás esperan: 7. Comprobar con la carga terminada (código hecho) (110) · 8. Fuentes (154) · 9. Géneros (38) · 10. Reseñas (30) · 11. Artistas (26) · 12. Mejoras de la web (107) · 13. Arquitectura y automatismos (95) · 14. Cubiertas por otra tarea (51).

**1. Que la carga termine y se guarde**

- N9.487 (en_curso): Ningún fichero de `datos` llega a los 100 MB que rechaza GitHub: novedades.db (81,5 MB el 21-dic a las 23:36, 15 MB más que por la mañana) baja a 32,6 MB comprimiendo la caché; discos.json, un disco por línea (68 → 54 MB); y si alguno se pasa, se deja fuera y lo demás se guarda. N9.309 solo avisaba al final de la carga, cuando ya no servía.
- N9.497 (en_curso): Que un fallo de la carga se vea: (a) la prueba en navegador de la carga falla y la ejecución sale en verde (el fallo se traga con un `|| echo`); (b) arreglar las pruebas que se paran por los datos (web.mjs, selector de orden de la ficha: usa el artista con más discos y con discografía completa ese selector no sale).
- N9.476 (pendiente): Que una carga larga se vigile a sí misma: (a) contar en `recoger` cuántas peticiones son de cosas ya guardadas y avisar en los primeros minutos si pasan de un tope; (b) comparar el ritmo real con el estimado y avisar si se desvía mucho (el 21-dic se estimaron 2.955 s y pasaron más de 5 h sin aviso); (c) una prueba de «segunda pasada»: con la caché real de la rama `datos`, repetir la fase no debe pedir casi nada. La prueba humo no lo vio porque solo mira que las fases acaben, no cuánto piden.
- N9.477 (pendiente): Trabajar sin cargas completas: un cambio de código recalcula solo las fases afectadas y las que dependen de ellas, sobre lo ya guardado; la carga normal es la incremental (21 días); la completa, solo la primera vez o al ampliar los años. (a) comprobar que esta carga deja los candidatos en `datos` (el 21-dic no había: «candidatos previos: no», por eso hubo que hacerla completa); (b) ejecutar de verdad una incremental y medirla; (c) que el workflow no acepte `completa` si ya hay candidatos, salvo que se pida expresamente con motivo; (d) al cambiar código, calcular qué fases tocan y lanzar solo esas (`fases=` ya existe, hoy se elige a mano).
- N9.326 (en_curso): Respaldo del almacén: snapshot comprimido .db.zst con VACUUM INTO (almacen_datos.db pesa 129 MB y no puede ir a git), Release de GitHub con rotación de 3 (subir antes de borrar; nunca --clobber sobre un único asset), .db fuera de git; plan B novedades.db.zst en git y squash periódico de la rama datos.
- N9.466 (pendiente): Caché de Actions al 99 % (9,9 de 10 GB, aviso del vigilante del 21-dic durante la primera carga completa): GitHub expulsa las más viejas al llegar al tope y puede llevarse las cachés de páginas y lecturas o los índices de volcado. Limpieza propia en un workflow (gh cache delete con GITHUB_TOKEN; la sesión no puede listar cachés: el proxy lo prohíbe): borrar las de ramas cerradas, dependabot y humo, y conservar solo la última de cada familia de claves (cache-datos-*, volcado-mb-f2-*, volcado-artistas-*). Medir el tamaño por familia antes de decidir.
- N9.404 (pendiente): Puerta del índice del volcado: una carga completa falla o avisa si falta la caché `volcado-mb-*` (en la ejecución 1 del 20-dic no se encontró y en la 2 sí; explicar por qué: ámbito de caché o referencia), y recoger imprime el modo y `lectura_desde` reales.
- N9.108 (pendiente): Las ejecuciones de una sola fase (p. ej. clasificar,clasificar_2) fallan con ContratoIncumplido: la tabla candidato no existe porque los candidatos solo viven en la caché de Actions y la restauración tomó una caché antigua (cache-datos-49121621160, de la carga cancelada del 13-dic); la carga de 11 h del 14-dic no dejó caché nueva. Hacer que una ejecución parcial pueda rehacerse desde datos (o desde el Release del almacén, N9.102-P5/P6) y que la carga guarde su caché al terminar; avisar si no se guardó.

**2. Que la web no falle**

- N9.500 (en_curso): Lo que el usuario ve el 22-dic: (1) al recargar salían las fotos solas y el resto de golpe; (2) fotos lentas al bajar rápido (prioridad baja fija, hueco gris, limpieza de la caché con cada foto); (3) la portada de la ficha se tiraba y se pintaba otra. Publicado el 22-dic y mirado fotograma a fotograma en la web real (móvil simulado, procesador ×4 más lento): ya no salta nada, pero la pantalla se queda en blanco menos de 0,1 s antes de pintarse. Queda: ese blanco, la primera visita (la previa de Python aún sale sin pestañas ni fechas) y la portada grande de la ficha, que viene de Deezer (0,4 a 1,4 s).
- N9.501 (en_curso): Fallos de la web con los datos del 22-dic: un disco con una sola reseña quedaba por encima de otro con 6 a 10 de nota parecida en Lo mejor; la cabecera del artista medía 766 px en el móvil (biografía y miembros tapaban los discos); y cuatro pruebas daban por fijos unos datos que cambian (portadas de la semana, discos del artista).
- N9.502 (en_curso): Portadas de revistas: se copiaban sin mirar robots.txt y una imagen que no se abre se tomaba por fallo de red y se volvía a pedir en cada ejecución.
- N9.503 (pendiente): Un solo sistema de copia de portadas en vez de tres (caa, ext y propia), y copiar también las que faltan: el 22-dic, en 2025 y 2026, 5.339 de 18.128 discos piden la foto a Deezer o Bandcamp (todos sin reseñas) y 2.741 usan la copia antigua. Calcular antes el tamaño para no pasar del límite de 1 GB.
- N9.504 (pendiente): Comparar con medidas la carga de fotos y el cambio de pantallas hechos a mano con lo ya existente: carga perezosa del navegador e idiomorph o morphdom, y la previa hecha con la misma plantilla que la web. Se adopta solo si iguala o mejora: fotos vistas al bajar rápido, fotogramas al recargar y líneas de código.
- N9.508 (pendiente): Página de artista: los discos salen primero como tarjetas y, al llegar su fichero, desaparecen y salen como lista de la discografía. Es un salto que se ve. Pintarlos desde el principio donde van a quedarse.
- N9.509 (pendiente): Código escrito y probado que ninguna carga usa: lector de reseñas de Pitchfork y Consequence, comprobación de enlaces de reseñas, país y años de artistas desde Wikidata, tablas de artistas, regla de TheAudioDB, y avisos de regresión y de tamaño del almacén. Decidir uno a uno: conectarlo o archivarlo (con el visto bueno del usuario).
- N9.510 (pendiente): Leer las tablas de críticas de Wikipedia con la librería mwparserfromhell en lugar del lector de plantillas hecho a mano, si da lo mismo o más.
- N9.511 (en_curso): Radar de Deezer: si la lectura se cortaba o Deezer frenaba a mitad, se perdía todo lo preguntado, y un corte al guardar dejaba el fichero roto y la fuente parada.
- N9.512 (pendiente): Usar Protego para leer robots.txt y feedparser para los RSS en lugar del código hecho a mano, si dan lo mismo.
- N9.513 (pendiente): Recogida: calcular una sola vez los artistas de interés para los tres radares, dejar una sola forma de búsqueda inversa y pasar menos variables sueltas entre fases.
- N9.514 (en_curso): MusicBrainz: la fecha y el tipo de un disco ya encontrado se guardaban para siempre; si el disco se retrasaba o se concretaba el día, la web no se enteraba.
- N9.515 (pendiente): Archivar la propuesta de géneros ya aplicada (taxonomia_propuesta, simular_taxonomia y su documento), con el visto bueno del usuario; antes, mover a la validación las dos funciones que usa.
- N9.516 (en_curso): Publicar repetía siempre unos 5 min de pruebas de navegador que ya habían pasado: comparaba el número de versión y nunca coincidía. Ahora compara el contenido.
- N9.517 (en_curso): La carga semanal que el usuario quitó el 19-dic se habría vuelto a lanzar sola a los 8 días de la última recogida (hacia el 29-dic). Ahora solo si se activa en la configuración.
- N9.518 (pendiente): Limpieza del arranque: órdenes y formato antiguos de volcado_mb, la lista de fases repetida en fases.py y el paso provisional de Pruebas que reclasifica los datos.
- N9.519 (en_curso): El enlace «Fuentes» del pie de la web daba error 404: apuntaba a un documento que se juntó con otro.
- N9.520 (pendiente): Ordenar los estilos: 147 selectores definidos más de una vez (la tarjeta de lista, 6 veces) y 12 clases sin uso. Una sola definición por pieza.
- N9.481 (en_curso): Portadas nuevas en nuestra web cada día, sin esperar a una carga grande ni pedir permiso: portadas.yml mira cada noche si quedan portadas de webs ajenas y lanza solo las fases portadas y web. El 21-dic: 132 de 1.372 de inicio y ninguna miniatura de 200 px.

**3. Que los datos sean correctos y completos**

- N9.496 (pendiente): ReGen Magazine prohíbe desde el 21-dic que se lea su web (robots.txt; el 14-dic lo permitía). Ya no se lee. 105 discos publicados solo tienen esa fuente (R51 en rojo): buscarles otra fuente que sí lo permita (MusicBrainz, Deezer) y retirar los que no la tengan. Y que la puerta de publicación compare con una validación hecha con los MISMOS datos: el 22-dic cerró el paso a un arreglo de la web por este cambio de datos.
- N9.498 (pendiente): Un artista que publica en masa llena la web: Rumonoise (1 oyente en ListenBrainz) tiene 249 discos en el catálogo y ocupa 85 de los 1.497 del índice de la portada. Regla general y configurable (discos por artista y mes sin reseña ni oyentes), nunca un nombre escrito a mano.
- N9.499 (pendiente): Fuentes que ya no dan nada en la carga: `popmatters` (bloqueo HTTP 406 en todas las cargas), `beatsperminute` (355 → 0) y `bpm_mejores` (50 → 0; la lista de 2026 responde 404), y `getreadytorock` (541 → 145). Saber la causa de cada una sin saltarse ningún bloqueo; si está bloqueada, apagarla con nota.
- N9.489 (pendiente): Los requisitos en rojo de la última validación (R5, R19, R26, R30, R31, C1, J4, J6, R42, R44, P41, P9, X102, X132, X133, X135, P15): por cada uno, la causa y si es fallo real, dato que falta por la carga o medida mal hecha.
- N9.493 (pendiente): Que el estado diga la verdad: `docs/estado.md` calcula «quedan 9 días» con un plan del 5-dic (data/plan_cierre.yaml) y 618 de 636 tareas cuelgan del mismo paso (K2). Lo que falta sale de los bloques de data/tareas.yaml; lo «hecho en código» se cierra con el registro de la carga o vuelve a pendiente (N9.129).
- N9.105-1 (pendiente): Muestra ciega nueva: 300 discos de 2026 (estratificados por familia y por si tienen o no etiquetas de MusicBrainz), etiquetados por una persona o por una vía distinta de la clasificación, y guardados con su división calibración/prueba fija (columna `conjunto`) en `data/revision_clasificacion.csv`. (Aviso: el usuario no puede revisar; etiquetará Claude con evidencia distinta de la clasificación y se marca revisor=claude; la medida es optimista.)
- N9.105-2 (pendiente): Métricas nuevas en `validar`: acierto del principal, F1 jerárquica (subgénero, grupo, familia), acierto por familia y acierto con abstención. Repite además las tablas de esta sección (script en `scraper/`, no en `docs/`).
- N9.105-7 (pendiente): Los 1.391 discos sin subgénero (10,7 %): pasarlos por el juez (N9.105-4) y revisar a mano una muestra de 50 de lo que decida.
- N9.103-4.10 (pendiente): Descarte sin_datos distinto de «no es nuestro», con reintento al llegar etiquetas (2.790 casos).
- N9.322 (en_curso): Cumplimiento de términos: Deezer prohíbe copia o base de datos local del contenido y exige uso privado no comercial, y radar_deezer.json llega a la web; Bandcamp restringe guardar contenido; campo `terminos:` por fuente con test. Decisión del usuario sobre Deezer.

**4. Lo pedido para la web: sellos, búsqueda y muchos años**

- N9.490 (pendiente): Listado de sellos: índice de los 6.857 sellos que ya tienen los discos, con su número de discos, buscador y orden, y la página de cada uno pidiendo solo sus discos (hoy filtrar por sello baja los años enteros y no hay listado). 2.090 discos no traen sello.
- N9.491 (pendiente): Búsqueda como la de Spotify o Tidal: resultados agrupados (artistas, discos, sellos), lo más conocido primero, y erratas sin bajar todos los discos (hoy 1,5 MB). Canciones: hoy no se pueden buscar.
- N9.492 (pendiente): 20 años de discos (hoy solo 2025, 2026 y lo anunciado de 2027): decidir servidor con base de datos o base de datos en la propia web antes de cargar años viejos.

**5. Terminar la revisión del código**

- N9.486 (en_curso): Terminar la revisión del código leído entero, fichero a fichero: falta styles.css, index.html y todo scraper/ (unas 19.500 líneas). Cada fallo se confirma antes de apuntarlo.
- N9.129 (pendiente): Auditoría de las tareas en curso (20-dic, 97 de prioridad P0 y P1): 62 hechas en código con prueba, 7 sin prueba, 27 parciales, 1 bloqueada. Notas «hecha en código» que no son ciertas y hay que corregir o terminar: N9.81-A3 (enriquecer no registra su vaciado de caché al recibir TERM, una parada pierde etiquetas_extra), N9.81-A8 y D.2.1 (portadas.py usa urlopen directo, sin robots.txt ni parada ante bloqueo), N9.81-B-E5 (enriquecer sin punto de control en git cada N discos), N9.81-A16 (aviso.yml solo trata «parcial», no «caché no guardada» ni «fuente bloqueada»), N9.81-A17 (no hay actionlint), y las tareas N9.102/103/105/106 que dicen que test_docs las comprueba y no es cierto. Además muchos campos `cambios` citan rutas que ya no existen (scraper/web.py, site/app.js).
- N9.495 (en_curso): Demasiados documentos: 40 ficheros .md (15 en docs/ y 25 en subcarpetas) y arquitectura.md de 847 KB, que nadie puede leer entero. Dejar lo vigente (arquitectura actual, requisitos, tareas) y pasar el historial y los informes a una carpeta aparte. Borrar algo, solo con el visto bueno del usuario.
- N9.505 (pendiente): La comprobación contra la web publicada (docs/verificacion.md) solo busca una palabra en el fichero de código: da por buena la recarga sin saltos mientras el usuario veía el parpadeo. Cambiarla por acciones reales en un navegador sobre la web publicada.
- N9.506 (pendiente): Quitar data/fichas (30 MB): repite lo que ya va en el fichero de cada disco (data/d) y la web solo lo usa si ese falta.
- N9.507 (pendiente): Los datos de la web repiten cada disco en 8 clases de fichero (unos 310 MB, más 129 MB de páginas que solo saltan a la web; medido en local el 22-dic). Probar con datos reales dos caminos gratuitos y sin cuenta: una sola base SQLite leída por trozos desde el navegador, y Pagefind o MiniSearch para buscar. Medir género y año, artista, búsqueda y ficha en móvil, y peso total.
- N9.521 (pendiente): Comprobaciones que no comprueban (vistas al leer scraper/validar.py entero, 22-dic): (a) `capturas_al_dia` mira la fecha del fichero en disco, que en GitHub es siempre la de la descarga: da 0 días aunque las capturas sean viejas; (b) hay dos registros de términos de uso y el segundo (revision_terminos.csv) no se guardó nunca: su comprobación está en rojo desde que se creó; (c) el contraste y el foco se midieron una vez el 13-dic y la prueba lee ese fichero fijo, no la web; (d) `verificacion` da por hecho un cambio si un texto aparece en el código; (e) mínimos de 50 % y 60 % escritos en el código; (f) los mensajes 303, 353 y 354 no están apuntados; (g) el peso de la primera pantalla tiene un objetivo de 150 KB, pero el límite que se exige se subió de forma provisional a 1.100 KB el 14-dic y sigue ahí.
- N9.522 (pendiente): scraper/validar.py tiene 2.609 líneas y 97 comprobaciones en un solo fichero, con dos lectores de YAML iguales. Partirlo por temas (fuentes, géneros, artistas, web, procesos) sin cambiar ningún resultado. Y dejar una sola lista de trabajo: hoy hay tres (data/tareas.yaml, data/mejoras.yaml con 19 pendientes y data/plan_cierre.yaml).
- N9.523 (pendiente): Repasar los 170 ficheros de pruebas, que no estaban en el repaso: qué comprueba cada uno de verdad, cuáles solo buscan un texto en el código o leen datos fijos, y cuáles se repiten.
- N9.524 (pendiente): Ordenar los documentos (con el visto bueno del usuario): docs/arquitectura.md tiene 5.585 líneas y analiza la misma fase hasta seis veces (8-dic, N9.81, N9.102, N9.103, N9.106 y docs/pipeline/carga-2026-12-21); ningún proceso ni prueba lee esa carpeta. Dejar una versión vigente por tema y mover lo viejo a un archivo.

**6. Que aguante más años**

- N9.324 (en_curso): Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración.
- N9.327 (en_curso): Nivel de detalle por antigüedad (web.niveles): portada propia, página d/ y ficha solo para lo reciente; archivo con enlace directo; a 10 años site/ quedaría ≈0,55 GB frente a 2,3 GB (cálculo sin medir). Alarma al 80 % de 1 GB o 100.000 ficheros.
- N9.309 (en_curso): Tamaño y duplicados: ids de disco únicos (3 duplicados: 18.091 discos dan 18.088 páginas) y alarma a 85 MB por fichero versionado (discos.json 71,5 MB, novedades.db 69,6 MB; límite duro de GitHub 100 MB).


## Orden de trabajo (lo que falta, en el orden en que se hace)

| Nº | Tarea | Qué | Estado | Depende de | Listo | Bloqueo / espera | Para cerrar |
|---|---|---|---|---|---|---|---|
| 1 | N9.487 | Ningún fichero de `datos` llega a los 100 MB que rechaza GitHub: novedades.db (81,5 MB el 21-dic a las 23:36, 15 MB más que por la mañana) baja a 32,6 MB comprimiendo la caché; discos.json, un disco por línea (68 → 54 MB); y si alguno se pasa, se deja fuera y lo demás se guarda. N9.309 solo avisaba al final de la carga, cuando ya no servía. | en_curso | — | **sí** |  | después |
| 2 | N9.497 | Que un fallo de la carga se vea: (a) la prueba en navegador de la carga falla y la ejecución sale en verde (el fallo se traga con un `|| echo`); (b) arreglar las pruebas que se paran por los datos (web.mjs, selector de orden de la ficha: usa el artista con más discos y con discografía completa ese selector no sale). | en_curso | — | **sí** |  | después |
| 3 | N9.476 | Que una carga larga se vigile a sí misma: (a) contar en `recoger` cuántas peticiones son de cosas ya guardadas y avisar en los primeros minutos si pasan de un tope; (b) comparar el ritmo real con el estimado y avisar si se desvía mucho (el 21-dic se estimaron 2.955 s y pasaron más de 5 h sin aviso); (c) una prueba de «segunda pasada»: con la caché real de la rama `datos`, repetir la fase no debe pedir casi nada. La prueba humo no lo vio porque solo mira que las fases acaben, no cuánto piden. | pendiente | N9.475 | **sí** |  | después |
| 4 | N9.477 | Trabajar sin cargas completas: un cambio de código recalcula solo las fases afectadas y las que dependen de ellas, sobre lo ya guardado; la carga normal es la incremental (21 días); la completa, solo la primera vez o al ampliar los años. (a) comprobar que esta carga deja los candidatos en `datos` (el 21-dic no había: «candidatos previos: no», por eso hubo que hacerla completa); (b) ejecutar de verdad una incremental y medirla; (c) que el workflow no acepte `completa` si ya hay candidatos, salvo que se pida expresamente con motivo; (d) al cambiar código, calcular qué fases tocan y lanzar solo esas (`fases=` ya existe, hoy se elige a mano). | pendiente | N9.475 | **sí** |  | después |
| 5 | N9.326 | Respaldo del almacén: snapshot comprimido .db.zst con VACUUM INTO (almacen_datos.db pesa 129 MB y no puede ir a git), Release de GitHub con rotación de 3 (subir antes de borrar; nunca --clobber sobre un único asset), .db fuera de git; plan B novedades.db.zst en git y squash periódico de la rama datos. | en_curso | — | **sí** |  | después |
| 6 | N9.466 | Caché de Actions al 99 % (9,9 de 10 GB, aviso del vigilante del 21-dic durante la primera carga completa): GitHub expulsa las más viejas al llegar al tope y puede llevarse las cachés de páginas y lecturas o los índices de volcado. Limpieza propia en un workflow (gh cache delete con GITHUB_TOKEN; la sesión no puede listar cachés: el proxy lo prohíbe): borrar las de ramas cerradas, dependabot y humo, y conservar solo la última de cada familia de claves (cache-datos-*, volcado-mb-f2-*, volcado-artistas-*). Medir el tamaño por familia antes de decidir. | pendiente | — | **sí** |  | después |
| 7 | N9.310 | Índice del volcado ampliado: release-group con tags, géneros, primera fecha, tipo y artist-credit (artista, país, géneros); sustituye a radar_musicbrainz (65-82 min) con 0 llamadas. Construcción medida: 8 min 44 s, 41 MB. | en_curso | — | **sí** |  | después |
| 8 | N9.404 | Puerta del índice del volcado: una carga completa falla o avisa si falta la caché `volcado-mb-*` (en la ejecución 1 del 20-dic no se encontró y en la 2 sí; explicar por qué: ámbito de caché o referencia), y recoger imprime el modo y `lectura_desde` reales. | pendiente | N9.310 | no |  | después |
| 9 | N9.108 | Las ejecuciones de una sola fase (p. ej. clasificar,clasificar_2) fallan con ContratoIncumplido: la tabla candidato no existe porque los candidatos solo viven en la caché de Actions y la restauración tomó una caché antigua (cache-datos-49121621160, de la carga cancelada del 13-dic); la carga de 11 h del 14-dic no dejó caché nueva. Hacer que una ejecución parcial pueda rehacerse desde datos (o desde el Release del almacén, N9.102-P5/P6) y que la carga guarde su caché al terminar; avisar si no se guardó. | pendiente | — | **sí** |  | después |
| 10 | N9.500 | Lo que el usuario ve el 22-dic: (1) al recargar salían las fotos solas y el resto de golpe; (2) fotos lentas al bajar rápido (prioridad baja fija, hueco gris, limpieza de la caché con cada foto); (3) la portada de la ficha se tiraba y se pintaba otra. Publicado el 22-dic y mirado fotograma a fotograma en la web real (móvil simulado, procesador ×4 más lento): ya no salta nada, pero la pantalla se queda en blanco menos de 0,1 s antes de pintarse. Queda: ese blanco, la primera visita (la previa de Python aún sale sin pestañas ni fechas) y la portada grande de la ficha, que viene de Deezer (0,4 a 1,4 s). | en_curso | — | **sí** |  | después |
| 11 | N9.501 | Fallos de la web con los datos del 22-dic: un disco con una sola reseña quedaba por encima de otro con 6 a 10 de nota parecida en Lo mejor; la cabecera del artista medía 766 px en el móvil (biografía y miembros tapaban los discos); y cuatro pruebas daban por fijos unos datos que cambian (portadas de la semana, discos del artista). | en_curso | — | **sí** |  | después |
| 12 | N9.502 | Portadas de revistas: se copiaban sin mirar robots.txt y una imagen que no se abre se tomaba por fallo de red y se volvía a pedir en cada ejecución. | en_curso | — | **sí** |  | después |
| 13 | N9.503 | Un solo sistema de copia de portadas en vez de tres (caa, ext y propia), y copiar también las que faltan: el 22-dic, en 2025 y 2026, 5.339 de 18.128 discos piden la foto a Deezer o Bandcamp (todos sin reseñas) y 2.741 usan la copia antigua. Calcular antes el tamaño para no pasar del límite de 1 GB. | pendiente | — | **sí** |  | después |
| 14 | N9.504 | Comparar con medidas la carga de fotos y el cambio de pantallas hechos a mano con lo ya existente: carga perezosa del navegador e idiomorph o morphdom, y la previa hecha con la misma plantilla que la web. Se adopta solo si iguala o mejora: fotos vistas al bajar rápido, fotogramas al recargar y líneas de código. | pendiente | — | **sí** |  | después |
| 15 | N9.508 | Página de artista: los discos salen primero como tarjetas y, al llegar su fichero, desaparecen y salen como lista de la discografía. Es un salto que se ve. Pintarlos desde el principio donde van a quedarse. | pendiente | — | **sí** |  | después |
| 16 | N9.509 | Código escrito y probado que ninguna carga usa: lector de reseñas de Pitchfork y Consequence, comprobación de enlaces de reseñas, país y años de artistas desde Wikidata, tablas de artistas, regla de TheAudioDB, y avisos de regresión y de tamaño del almacén. Decidir uno a uno: conectarlo o archivarlo (con el visto bueno del usuario). | pendiente | — | **sí** |  | después |
| 17 | N9.510 | Leer las tablas de críticas de Wikipedia con la librería mwparserfromhell en lugar del lector de plantillas hecho a mano, si da lo mismo o más. | pendiente | — | **sí** |  | después |
| 18 | N9.511 | Radar de Deezer: si la lectura se cortaba o Deezer frenaba a mitad, se perdía todo lo preguntado, y un corte al guardar dejaba el fichero roto y la fuente parada. | en_curso | — | **sí** |  | después |
| 19 | N9.512 | Usar Protego para leer robots.txt y feedparser para los RSS en lugar del código hecho a mano, si dan lo mismo. | pendiente | — | **sí** |  | después |
| 20 | N9.513 | Recogida: calcular una sola vez los artistas de interés para los tres radares, dejar una sola forma de búsqueda inversa y pasar menos variables sueltas entre fases. | pendiente | — | **sí** |  | después |
| 21 | N9.514 | MusicBrainz: la fecha y el tipo de un disco ya encontrado se guardaban para siempre; si el disco se retrasaba o se concretaba el día, la web no se enteraba. | en_curso | — | **sí** |  | después |
| 22 | N9.515 | Archivar la propuesta de géneros ya aplicada (taxonomia_propuesta, simular_taxonomia y su documento), con el visto bueno del usuario; antes, mover a la validación las dos funciones que usa. | pendiente | — | **sí** |  | después |
| 23 | N9.516 | Publicar repetía siempre unos 5 min de pruebas de navegador que ya habían pasado: comparaba el número de versión y nunca coincidía. Ahora compara el contenido. | en_curso | — | **sí** |  | después |
| 24 | N9.517 | La carga semanal que el usuario quitó el 19-dic se habría vuelto a lanzar sola a los 8 días de la última recogida (hacia el 29-dic). Ahora solo si se activa en la configuración. | en_curso | — | **sí** |  | después |
| 25 | N9.518 | Limpieza del arranque: órdenes y formato antiguos de volcado_mb, la lista de fases repetida en fases.py y el paso provisional de Pruebas que reclasifica los datos. | pendiente | — | **sí** |  | después |
| 26 | N9.519 | El enlace «Fuentes» del pie de la web daba error 404: apuntaba a un documento que se juntó con otro. | en_curso | — | **sí** |  | después |
| 27 | N9.520 | Ordenar los estilos: 147 selectores definidos más de una vez (la tarjeta de lista, 6 veces) y 12 clases sin uso. Una sola definición por pieza. | pendiente | — | **sí** |  | después |
| 28 | N9.481 | Portadas nuevas en nuestra web cada día, sin esperar a una carga grande ni pedir permiso: portadas.yml mira cada noche si quedan portadas de webs ajenas y lanza solo las fases portadas y web. El 21-dic: 132 de 1.372 de inicio y ninguna miniatura de 200 px. | en_curso | — | **sí** |  | después |
| 29 | N9.496 | ReGen Magazine prohíbe desde el 21-dic que se lea su web (robots.txt; el 14-dic lo permitía). Ya no se lee. 105 discos publicados solo tienen esa fuente (R51 en rojo): buscarles otra fuente que sí lo permita (MusicBrainz, Deezer) y retirar los que no la tengan. Y que la puerta de publicación compare con una validación hecha con los MISMOS datos: el 22-dic cerró el paso a un arreglo de la web por este cambio de datos. | pendiente | — | **sí** |  | después |
| 30 | N9.498 | Un artista que publica en masa llena la web: Rumonoise (1 oyente en ListenBrainz) tiene 249 discos en el catálogo y ocupa 85 de los 1.497 del índice de la portada. Regla general y configurable (discos por artista y mes sin reseña ni oyentes), nunca un nombre escrito a mano. | pendiente | — | **sí** |  | después |
| 31 | N9.499 | Fuentes que ya no dan nada en la carga: `popmatters` (bloqueo HTTP 406 en todas las cargas), `beatsperminute` (355 → 0) y `bpm_mejores` (50 → 0; la lista de 2026 responde 404), y `getreadytorock` (541 → 145). Saber la causa de cada una sin saltarse ningún bloqueo; si está bloqueada, apagarla con nota. | pendiente | — | **sí** |  | después |
| 32 | N9.489 | Los requisitos en rojo de la última validación (R5, R19, R26, R30, R31, C1, J4, J6, R42, R44, P41, P9, X102, X132, X133, X135, P15): por cada uno, la causa y si es fallo real, dato que falta por la carga o medida mal hecha. | pendiente | N9.487 | no |  | después |
| 33 | N9.493 | Que el estado diga la verdad: `docs/estado.md` calcula «quedan 9 días» con un plan del 5-dic (data/plan_cierre.yaml) y 618 de 636 tareas cuelgan del mismo paso (K2). Lo que falta sale de los bloques de data/tareas.yaml; lo «hecho en código» se cierra con el registro de la carga o vuelve a pendiente (N9.129). | pendiente | — | **sí** |  | después |
| 34 | N9.105-1 | Muestra ciega nueva: 300 discos de 2026 (estratificados por familia y por si tienen o no etiquetas de MusicBrainz), etiquetados por una persona o por una vía distinta de la clasificación, y guardados con su división calibración/prueba fija (columna `conjunto`) en `data/revision_clasificacion.csv`. (Aviso: el usuario no puede revisar; etiquetará Claude con evidencia distinta de la clasificación y se marca revisor=claude; la medida es optimista.) | pendiente | — | **sí** |  | después |
| 35 | N9.105-2 | Métricas nuevas en `validar`: acierto del principal, F1 jerárquica (subgénero, grupo, familia), acierto por familia y acierto con abstención. Repite además las tablas de esta sección (script en `scraper/`, no en `docs/`). | pendiente | — | **sí** |  | después |
| 36 | N9.105-7 | Los 1.391 discos sin subgénero (10,7 %): pasarlos por el juez (N9.105-4) y revisar a mano una muestra de 50 de lo que decida. | pendiente | — | **sí** |  | después |
| 37 | N9.103-4.10 | Descarte sin_datos distinto de «no es nuestro», con reintento al llegar etiquetas (2.790 casos). | pendiente | — | **sí** |  | después |
| 38 | N9.322 | Cumplimiento de términos: Deezer prohíbe copia o base de datos local del contenido y exige uso privado no comercial, y radar_deezer.json llega a la web; Bandcamp restringe guardar contenido; campo `terminos:` por fuente con test. Decisión del usuario sobre Deezer. | en_curso | — | **sí** |  | después |
| 39 | N9.490 | Listado de sellos: índice de los 6.857 sellos que ya tienen los discos, con su número de discos, buscador y orden, y la página de cada uno pidiendo solo sus discos (hoy filtrar por sello baja los años enteros y no hay listado). 2.090 discos no traen sello. | pendiente | — | **sí** |  | después |
| 40 | N9.491 | Búsqueda como la de Spotify o Tidal: resultados agrupados (artistas, discos, sellos), lo más conocido primero, y erratas sin bajar todos los discos (hoy 1,5 MB). Canciones: hoy no se pueden buscar. | pendiente | N9.490 | no |  | después |
| 41 | N9.492 | 20 años de discos (hoy solo 2025, 2026 y lo anunciado de 2027): decidir servidor con base de datos o base de datos en la propia web antes de cargar años viejos. | pendiente | N9.326 | no |  | después |
| 42 | N9.486 | Terminar la revisión del código leído entero, fichero a fichero: falta styles.css, index.html y todo scraper/ (unas 19.500 líneas). Cada fallo se confirma antes de apuntarlo. | en_curso | — | **sí** |  | después |
| 43 | N9.129 | Auditoría de las tareas en curso (20-dic, 97 de prioridad P0 y P1): 62 hechas en código con prueba, 7 sin prueba, 27 parciales, 1 bloqueada. Notas «hecha en código» que no son ciertas y hay que corregir o terminar: N9.81-A3 (enriquecer no registra su vaciado de caché al recibir TERM, una parada pierde etiquetas_extra), N9.81-A8 y D.2.1 (portadas.py usa urlopen directo, sin robots.txt ni parada ante bloqueo), N9.81-B-E5 (enriquecer sin punto de control en git cada N discos), N9.81-A16 (aviso.yml solo trata «parcial», no «caché no guardada» ni «fuente bloqueada»), N9.81-A17 (no hay actionlint), y las tareas N9.102/103/105/106 que dicen que test_docs las comprueba y no es cierto. Además muchos campos `cambios` citan rutas que ya no existen (scraper/web.py, site/app.js). | pendiente | — | **sí** |  | después |
| 44 | N9.495 | Demasiados documentos: 40 ficheros .md (15 en docs/ y 25 en subcarpetas) y arquitectura.md de 847 KB, que nadie puede leer entero. Dejar lo vigente (arquitectura actual, requisitos, tareas) y pasar el historial y los informes a una carpeta aparte. Borrar algo, solo con el visto bueno del usuario. | en_curso | — | **sí** |  | después |
| 45 | N9.505 | La comprobación contra la web publicada (docs/verificacion.md) solo busca una palabra en el fichero de código: da por buena la recarga sin saltos mientras el usuario veía el parpadeo. Cambiarla por acciones reales en un navegador sobre la web publicada. | pendiente | — | **sí** |  | después |
| 46 | N9.506 | Quitar data/fichas (30 MB): repite lo que ya va en el fichero de cada disco (data/d) y la web solo lo usa si ese falta. | pendiente | — | **sí** |  | después |
| 47 | N9.507 | Los datos de la web repiten cada disco en 8 clases de fichero (unos 310 MB, más 129 MB de páginas que solo saltan a la web; medido en local el 22-dic). Probar con datos reales dos caminos gratuitos y sin cuenta: una sola base SQLite leída por trozos desde el navegador, y Pagefind o MiniSearch para buscar. Medir género y año, artista, búsqueda y ficha en móvil, y peso total. | pendiente | — | **sí** |  | después |
| 48 | N9.521 | Comprobaciones que no comprueban (vistas al leer scraper/validar.py entero, 22-dic): (a) `capturas_al_dia` mira la fecha del fichero en disco, que en GitHub es siempre la de la descarga: da 0 días aunque las capturas sean viejas; (b) hay dos registros de términos de uso y el segundo (revision_terminos.csv) no se guardó nunca: su comprobación está en rojo desde que se creó; (c) el contraste y el foco se midieron una vez el 13-dic y la prueba lee ese fichero fijo, no la web; (d) `verificacion` da por hecho un cambio si un texto aparece en el código; (e) mínimos de 50 % y 60 % escritos en el código; (f) los mensajes 303, 353 y 354 no están apuntados; (g) el peso de la primera pantalla tiene un objetivo de 150 KB, pero el límite que se exige se subió de forma provisional a 1.100 KB el 14-dic y sigue ahí. | pendiente | — | **sí** |  | después |
| 49 | N9.522 | scraper/validar.py tiene 2.609 líneas y 97 comprobaciones en un solo fichero, con dos lectores de YAML iguales. Partirlo por temas (fuentes, géneros, artistas, web, procesos) sin cambiar ningún resultado. Y dejar una sola lista de trabajo: hoy hay tres (data/tareas.yaml, data/mejoras.yaml con 19 pendientes y data/plan_cierre.yaml). | pendiente | — | **sí** |  | después |
| 50 | N9.523 | Repasar los 170 ficheros de pruebas, que no estaban en el repaso: qué comprueba cada uno de verdad, cuáles solo buscan un texto en el código o leen datos fijos, y cuáles se repiten. | pendiente | — | **sí** |  | después |
| 51 | N9.524 | Ordenar los documentos (con el visto bueno del usuario): docs/arquitectura.md tiene 5.585 líneas y analiza la misma fase hasta seis veces (8-dic, N9.81, N9.102, N9.103, N9.106 y docs/pipeline/carga-2026-12-21); ningún proceso ni prueba lee esa carpeta. Dejar una versión vigente por tema y mover lo viejo a un archivo. | pendiente | — | **sí** |  | después |
| 52 | N9.324 | Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración. | en_curso | N9.326 | no |  | después |
| 53 | N9.327 | Nivel de detalle por antigüedad (web.niveles): portada propia, página d/ y ficha solo para lo reciente; archivo con enlace directo; a 10 años site/ quedaría ≈0,55 GB frente a 2,3 GB (cálculo sin medir). Alarma al 80 % de 1 GB o 100.000 ficheros. | en_curso | N9.324 | no |  | después |
| 54 | N9.309 | Tamaño y duplicados: ids de disco únicos (3 duplicados: 18.091 discos dan 18.088 páginas) y alarma a 85 MB por fichero versionado (discos.json 71,5 MB, novedades.db 69,6 MB; límite duro de GitHub 100 MB). | en_curso | — | **sí** |  | después |
| 55 | N9.81-A1 | Sacar data/cache/http y data/cache/lecturas de git (git rm --cached en datos; git_guardar sin -f para esas rutas) y guardar la caché de Actions como un solo fichero tar.zst por ejecución. Estado (N9.84): implementado; falta confirmarlo en una carga real. | en_curso | — | **sí** |  | después |
| 56 | N9.81-A2 | Caché HTTP con fecha interna: la caducidad sale de la fecha escrita dentro del registro y no del mtime del fichero; opcional un SQLite por servicio. Estado (N9.84): implementada la fecha interna en Navegador._vigente; SQLite no. | en_curso | N9.81-A1 | no |  | después |
| 57 | N9.81-A3 | Manejador de TERM + punto de control: al recibir TERM cada fase vacía sus cachés, pipeline sube un commit de punto de control (musicbrainz.json, etiquetas_extra.json) y marca la fase en_curso; subida periódica cada ~30 min. Estado: hecho salvo registrar vaciadores en recoger/musicbrainz. | en_curso | — | **sí** |  | después |
| 58 | N9.81-A4 | Estado verdadero: estado en_curso en git al empezar cada fase; --fases/--desde/--solo/--fechas no pisan una ejecución pendiente (data/estado_pipeline_manual.json); salida 75 y estado parcial por tiempo; el workflow lo muestra como aviso. timeout --preserve-status. Estado: hecho. | en_curso | — | **sí** |  | después |
| 59 | N9.81-B-R1 | Menciones emparejadas con textos normalizados una vez e índice por palabra (antes O(M·N), 10-15 min de cálculo sin llamadas; medido 0,1 s). | en_curso | — | **sí** |  | después |
| 60 | N9.81-B-R2 | _escribir de recoger y la escritura de enriquecer usan guardar_json (atómico) para que un SIGTERM no deje candidatos.json truncado (G4, 52 MB). | en_curso | — | **sí** |  | después |
| 61 | N9.81-B-R3 | Reintentos de «no encontrado» de MusicBrainz escalonados: caducidad = dias + hash(clave) % dias, para evitar la oleada de ~7.000 búsquedas en una semana (2-4 h). | en_curso | — | **sí** |  | después |
| 62 | N9.81-B-C1 | Caducidad de la caché de críticas de Wikipedia con reparto: refrescar_dias + hash(artículo) % 7, para evitar la oleada de ~1.400 lecturas cada 14 días. | en_curso | — | **sí** |  | después |
| 63 | N9.81-B-I1 | Las fuentes con familia 'todas' valen para cualquier disco en la búsqueda inversa (G1: cinco revistas muertas y blues sin cobertura). | en_curso | — | **sí** |  | después |
| 64 | N9.81-B-I2 | Excluir de la elección lo ya preguntado en los últimos reintento_dias y reponer lo hallado antes del tope de consultas (G2: estancamiento en los mismos 250 discos). | en_curso | — | **sí** |  | después |
| 65 | N9.81-B-I3 | Distinguir error (red, 5xx) de «no hay»: error se reintenta a 1 día y un 404 de wp-json marca la web como «sin buscador» 90 días (G3). | en_curso | — | **sí** |  | después |
| 66 | N9.81-C-T-C1 | Un fallo por disco no debe parar la fase: try/except por disco que lo aparta con motivo «clasificación: registro dañado». | en_curso | — | **sí** |  | después |
| 67 | N9.81-D-D.3.1 | Publicar sin repetir la recogida: publicar.yml ejecuta scraper.web completo tras superponer, en lugar de --previa. | en_curso | — | **sí** |  | después |
| 68 | N9.81-D-D.5.2 | El paso de validación no puede dar verde si no subió: pull --rebase --autostash y exit 1 si fallan los intentos. | en_curso | — | **sí** |  | después |
| 69 | N9.81-D-D.7.1-1 | Arreglar el guardado de la caché: un único .tar.zst de data/cache/http y data/cache/lecturas; comprobar «Cache saved». | en_curso | — | **sí** |  | después |
| 70 | N9.81-D-D.7.1-3 | Parada a los 320 min con guardado: SIGTERM en el pipeline y subida de lo hecho de la fase en curso, resultado «parcial». | en_curso | — | **sí** |  | después |
| 71 | N9.81-D-D.7.1-4 | Validación y guardado sin árbol sucio, y que el paso falle si no se sube. | en_curso | — | **sí** |  | después |
| 72 | N9.81-A8 | Una sola capa HTTP: artistas.py, portadas.py, universo.py y verificacion.py pasan por Navegador (robots, bloqueo, candado, métricas); 5xx con retroceso exponencial y aleatoriedad en todos. | en_curso | — | **sí** |  | después |
| 73 | N9.81-A7 | Métricas de carga: contador por servicio de llamadas reales, aciertos de caché y errores en Navegador y en los caminos que lo saltan; data/metricas_carga.json con histórico por ejecución y tabla en el resumen; validar avisa si cae el % de caché o sube el nº de llamadas. | en_curso | N9.81-A8 | no |  | después |
| 74 | N9.81-A10 | Escalonar los reintentos de 'no encontrado': a dias_reintento_musicbrainz se suma una dispersión fija por clave (0..dispersion días). Estado: implementado (util.dias_escalonados, dispersion_reintento_musicbrainz: 10). | en_curso | — | **sí** |  | después |
| 75 | N9.81-A12 | candidatos.json en trozos (JSONL.gz por mes) y comprobación tamano_ficheros en validar (aviso 70 % de 50 MiB, fallo 95 %). Estado: la comprobación está hecha; falta partir candidatos.json. | en_curso | — | **sí** |  | después |
| 76 | N9.81-A16 | Avisos que se ven: aviso.yml y el resumen distinguen 'parcial', 'caché no guardada' y 'fuente que pasa a bloqueada'; el aviso incluye el motivo. Estado: parcial y pasos fallidos hechos; falta 'fuente que pasa a bloqueada'. | en_curso | N9.81-A4 | no |  | después |
| 77 | N9.81-A17 | Pruebas de fallo: TERM a mitad de fase, red caída (con cortacircuitos), dos escritores en datos, y análisis estático de workflows (actionlint) en Pruebas; no lanzar la validación de 6-8 min con if: always() tras un fallo temprano. Estado: TERM, dos escritores y glob de setup-python hechos; falta red caída y actionlint. | en_curso | N9.81-A3 | no |  | después |
| 78 | N9.81-E1 | Caché condicional en Navegador: guardar etag/last_modified en el registro HTTP (con la fecha interna de A2), reenviar If-None-Match/If-Modified-Since cuando caduca la caché, tratar 304 como renovación; contadores '304' en las métricas (A7). | en_curso | N9.81-A2, N9.81-A7 | no |  | después |
| 79 | N9.81-E5 | Retroceso exponencial con aleatoriedad en http.py para 5xx y errores de red (hoy solo 503 de MusicBrainz y 429), sin dependencia nueva. | en_curso | N9.81-A8 | no |  | después |
| 80 | N9.81-B-R4 | Punto de control dentro de la fase: subir musicbrainz.json y cachés pequeñas a git al parar o periódicamente y marcar como parcial (no success) si se paró dentro de una fase (B.0-5, parada de 320 min). | en_curso | — | **sí** |  | después |
| 81 | N9.81-B-R8 | User-Agent con la URL pública del proyecto y la palabra «bot» (política de MusicBrainz, ListenBrainz y Wikimedia; G6). | en_curso | — | **sí** |  | después |
| 82 | N9.81-B-R10 | Contadores honestos: llamadas_reales frente a desde_cache por servidor en estado_fuentes.json (B.0-2: hoy los contadores cuentan también lo que sale de la caché HTTP). | en_curso | — | **sí** |  | después |
| 83 | N9.81-B-E1 | Contadores llamadas_reales/cache por servicio en enriquecer, que validar lee y exige. | en_curso | — | **sí** |  | después |
| 84 | N9.81-B-E5 | enriquecer atómico y con punto de control en git cada N discos (G4, parada de 320 min). | en_curso | — | **sí** |  | después |
| 85 | N9.81-B-C3 | Leer los artículos de Wikipedia por lotes con action=query (declarado en apis_documentadas): 1.400 lecturas pasan a ~70 y menos riesgo de bloqueo. | en_curso | — | **sí** |  | después |
| 86 | N9.81-D-D.1.1 | Informe no crítico: que un fallo de informe no pare la tubería (se anota «fallida · no crítica») y la web se siga generando. | en_curso | — | **sí** |  | después |
| 87 | N9.81-D-D.5.1 | Orden correcto: navegador antes de validar y auditoria, o ejecutar auditoria al final del paso de validación y subir docs/auditoria-mensajes.md. | pendiente | — | **sí** |  | después |
| 88 | N9.81-D-D.6.2 | Auditoria como fase no crítica y ejecutada al final del paso de validación. | en_curso | N9.81-D-D.1.1, N9.81-D-D.5.1 | no |  | después |
| 89 | N9.81-A11 | Separar recoger en leer e interpretar y poner versión de esquema en candidatos/discos. | pendiente | N9.81-A1 | no |  | después |
| 90 | N9.81-A6 | Volcado de MusicBrainz release-group como índice local para el emparejado de recoger (workflow volcados.yml, cola propia, resultado como asset de Release); la API solo para lo no resuelto. | en_curso | N9.81-A1, N9.81-A11 | no |  | después |
| 91 | N9.81-A15 | User-Agent con contacto (URL pública del repositorio, nunca un correo) para MusicBrainz y Wikimedia. Estado: hecho (data/config.yaml -> identificacion). | en_curso | — | **sí** |  | después |
| 92 | N9.81-A18 | Cortacircuitos de red por servidor: tras N ConnectionError seguidos, el servidor se da por caído toda la ejecución. | en_curso | N9.81-A4, N9.81-A8 | no |  | después |
| 93 | N9.81-A21 | Constantes a data/config.yaml (reintentos y esperas de http.py, CADUCIDAD_DIAS, reintentos de git) y prueba que busca URLs de API en el código. Estado: constantes de http.py y pipeline.py hechas; las direcciones de API de otros módulos siguen en su código. | en_curso | — | **sí** |  | después |
| 94 | N9.81-A22 | Detectar caída de una fuente: items frente a la media de las últimas 4 lecturas, y avisar. | en_curso | N9.81-A7 | no |  | después |
| 95 | N9.81-A9 | Solapar fases por servidor (cubo de fichas por host, hilos con límite por host; E4 sustituye asyncio por hilos) una vez hechos A6 y A8. Estimado 10-20 % tras el volcado; hoy sin medir. | pendiente | N9.81-A6, N9.81-A7, N9.81-A8 | no |  | después |
| 96 | N9.81-E4 | Cubo de fichas por servidor con hilos (no asyncio): sustituye la formulación de A9 por 'hilos con límite por host; fases de servidores distintos se solapan'. Anotar en A.4.2 que httpx/aiohttp se midieron y no aportan. | en_curso | N9.81-A8, N9.81-A9 | no |  | después |
| 97 | N9.81-E13 | Corregir D.1 ('util.similitud usa rapidfuzz'): util.py usa difflib. Hecho en la propia sección E. | en_curso | — | **sí** |  | después |
| 98 | N9.81-D-D.7.3-2 | publicar.yml: usar superponer --excluir=data/cache/http/ para no descargar 127.000 ficheros. | en_curso | — | **sí** |  | después |
| 99 | N9.81-D-D.7.6-1 | aviso.yml: pasar head_branch/name/conclusion por env: en vez de interpolarlos en la orden. | en_curso | — | **sí** |  | después |
| 100 | N9.81-F2-01 | F2-01: Respetar `Crawl-delay` de robots.txt | en_curso | — | **sí** |  | después |
| 101 | N9.81-F2-02 | F2-02: Quitar los topes que cortan la ventana y parar por fecha | en_curso | — | **sí** |  | después |
| 102 | N9.81-F3-01 | F3-01: Apagar `folkandtumble` | en_curso | — | **sí** |  | después |
| 103 | N9.81-F3-02 | F3-02: Estado «caída» para dominio suspendido o redirigido | en_curso | — | **sí** |  | después |
| 104 | N9.81-F3-09 | F3-09: `folking`: leer por la API REST de WordPress | en_curso | — | **sí** |  | después |
| 105 | N9.81-F1-01 | F1-01: Louder: cortar la paginación cuando la página se repite | en_curso | — | **sí** |  | después |
| 106 | N9.81-F1-02 | F1-02: Louder: leer la fecha de publicación de cada reseña | en_curso | N9.81-F1-01 | no |  | después |
| 107 | N9.81-F1-07 | F1-07: PopMatters: tratar 406 como bloqueo y corregir la nota del YAML | en_curso | — | **sí** |  | después |
| 108 | N9.81-F1-10 | F1-10: Lector `wp_rest` genérico | en_curso | — | **sí** |  | después |
| 109 | N9.81-F1-09 | F1-09: Whiskey Riff: leer por REST con fecha y filtro | en_curso | N9.81-F1-10 | no |  | después |
| 110 | N9.81-F1-11 | F1-11: `scm_resenas` por REST | en_curso | — | **sí** |  | después |
| 111 | N9.81-F1-12 | F1-12: `scm_noticias` por REST | en_curso | — | **sí** |  | después |
| 112 | N9.81-F1-14 | F1-14: `twangville` por REST | en_curso | — | **sí** |  | después |
| 113 | N9.81-F1-15 | F1-15: `klof` por REST | en_curso | — | **sí** |  | después |
| 114 | N9.81-F1-17 | F1-17: `metalplanet` por REST | en_curso | — | **sí** |  | después |
| 115 | N9.81-F1-19 | F1-19: `twangville`: añadir `Premiere` al `excluir` | en_curso | — | **sí** |  | después |
| 116 | N9.81-F3-10 | F3-10: `folking` y `beatsperminute`: URL final sin `www` | en_curso | — | **sí** |  | después |
| 117 | N9.81-F3-12 | F3-12: Cachear los 404 de años aún no publicados | en_curso | — | **sí** |  | después |
| 118 | N9.81-F3-13 | F3-13: `scm_nominados`: `desde: 2025` | en_curso | — | **sí** |  | después |
| 119 | N9.81-F3-14 | F3-14: `holler_mejores`: `desde: 2025` | en_curso | — | **sí** |  | después |
| 120 | N9.81-F3-44 | F3-44: `wikipedia`: no pedir las páginas que dan 404 cada vez | en_curso | — | **sí** |  | después |
| 121 | N9.95 | Lector wp_rest: recoger la portada (portada_rss) y filtrar por categoría por nombre; luego pasar americanauk y americanahighways | en_curso | — | **sí** |  | después |
| 122 | N9.99 | validar: aviso si hay discos con versión de reglas vieja (version_reglas) y si el % de aciertos de caché baja | en_curso | — | **sí** |  | después |
| 123 | N9.103-2.1 | Métricas reales por servicio (hallados, no hallados, 4xx/5xx, aciertos del volcado, tiempo) y subir metricas_carga.json a datos. | en_curso | — | **sí** |  | después |
| 124 | N9.103-2.3 | etiquetas_extra acumulativa e idempotente (hoy se rehace de cero y el disco pierde etiquetas si TheAudioDB llega a su tope). | en_curso | — | **sí** |  | después |
| 125 | N9.103-2.11 | Deezer reintenta «no está» solo entre fecha−7 y fecha+14 días. | en_curso | — | **sí** |  | después |
| 126 | N9.103-5.1 | Pintar en la página del artista lo que ya produce el código (miembros, miembro de, biografía con crédito, fin, género, oyentes, alias). | en_curso | — | **sí** |  | después |
| 127 | N9.103-1.1 | Guardar metricas_carga.json por servicio y por fuente (peticiones red/caché/304, segundos, bytes). | en_curso | — | **sí** |  | después |
| 128 | N9.103-1.2 | Prueba de equivalencia del flujo con 15 fuentes de muestra y salida congelada (antes de tocar nada). | en_curso | — | **sí** |  | después |
| 129 | N9.103-1.5 | Acotar Deezer con presupuesto de peticiones y recuerdo de «sin novedades» por artista. | en_curso | — | **sí** |  | después |
| 130 | N9.103-3.1 | Hacer correr la búsqueda inversa con tope bajo y dejar data/busqueda_inversa.json. | en_curso | — | **sí** |  | después |
| 131 | N9.103-3.2 | Normalización de notas en un solo sitio y nota_10 por reseña. | en_curso | — | **sí** |  | después |
| 132 | N9.103-3.3 | Registro data/medios.yaml con alias, pesos y medio_id. | en_curso | — | **sí** |  | después |
| 133 | N9.103-3.11 | Una sola cifra de cobertura de reseñas sobre publicados, con desglose por familia. | en_curso | — | **sí** |  | después |
| 134 | N9.103-7.1 | Vigilante diario independiente: datos de más de 8 días, ejecución a medias, caché sin guardar, volcado sin construir o rojo nuevo. | en_curso | — | **sí** |  | después |
| 135 | N9.103-7.3 | Quitar o sustituir las ~20 falsas seguridades de validar y dar requisito a las 6 comprobaciones sueltas. | en_curso | — | **sí** |  | después |
| 136 | N9.103-7.4 | Regla ejecutable única con id, severidad (bloquea/vigila/info) y fase dueña; W13+ entran como vigila. | en_curso | — | **sí** |  | después |
| 137 | N9.103-4.1 | Quitar el alias «R&B» de soul-blues (sostiene 478 de 519 discos; saldrían ~284 de la web). | en_curso | — | **sí** |  | después |
| 138 | N9.103-4.2 | Muestra ciega de 330 filas estratificadas (≥6 por subgénero, ≥40 «fuera», columna conjunto calibración/prueba). | en_curso | — | **sí** |  | después |
| 139 | N9.103-4.3 | Métricas por subgénero y familia (precisión, recuerdo, intervalo) con desaparecidos aparte. | en_curso | N9.103-4.2 | no |  | después |
| 140 | N9.103-4.5 | Revisar los 9 alias dudosos con 10 discos cada uno (data/revision_alias.csv). | en_curso | — | **sí** |  | después |
| 141 | N9.103-4.6 | Alias con calificador o marca «amplio» en la taxonomía, sin crear subgéneros. | en_curso | — | **sí** |  | después |
| 142 | N9.105 | Estudio del estado del arte para catalogar género y subgénero de un álbum (taxonomías MusicBrainz/Discogs/Wikidata/Every Noise/AllMusic, etiquetas Last.fm/Bandcamp, audio Essentia/MTG/CLAP, LLM con evidencia, híbridos): comparar acierto sobre nuestra muestra revisada, coste cero, cobertura de discos nuevos y licencias; recomendar la mejor opción y qué cambia en data/taxonomia.yaml, mapear y clasificar. Sección nueva de docs/fuentes-y-generos.md (no documento nuevo). | en_curso | — | **sí** |  | después |
| 143 | N9.106 | Estudio del estado del arte, desde cero, de cada fase del proyecto (recoger, enriquecer, reseñas, artistas, almacén/persistencia, orquestación/CI, web/rendimiento, validación): comparar con cómo lo resuelven hoy proyectos y servicios comparables, elegir la mejor opción por nivel y derivar tareas de rediseño. Una sección por fase en arquitectura.md/web.md. | en_curso | — | **sí** |  | después |
| 144 | N9.107 | La carga de 14-dic dejó data/discos.json con 17.281 discos (antes 13.013), 474 con título en alfabeto no latino (japonés, cirílico, griego) y ids de 1 carácter ('7','x','11'): se coló música que no es en inglés y las pruebas de Pruebas fallan (id demasiado corto, índice de 5,84 MB frente a 338 B/disco, portada de 2.071 KB). Averiguar por qué entran (qué fuente, qué filtro de idioma falla), arreglar el filtro de idioma/alfabeto y la generación del id (mínimo y unicidad con alfabeto no latino), y comprobar que la web publicada no cambia hasta que esté arreglado. | en_curso | — | **sí** |  | después |
| 145 | N9.126 | Carga parcial por tiempo: la prueba en navegador de la Action de datos se caía a mitad (ENOENT en site/d/<id>.html, web.mjs C1) porque la fase web aún no había corrido, y dejaba rojas paginas_de_disco y la validación aunque no había ningún fallo real. Arreglado el 20-dic: en parcial no se prueba la web, y web.mjs ya no se cae si falta la página. Falta comprobar en la próxima carga completa que la validación sale sin esos rojos. | en_curso | — | **sí** |  | después |
| 146 | N9.300 | Los candidatos no se borran de `datos` (ramas.sincronizar los quitaba: data/candidatos/*.jsonl.gz no está en publicacion.datos_de_la_rama) y `recoger --incremental` sin candidatos FALLA con aviso en vez de convertirse en silencio en una carga completa (recoger.py:228). | en_curso | — | **sí** |  | después |
| 147 | N9.301 | Punto de control completo: las rutas que sube derivan de `contratos.yaml.escribe` (hoy una lista manual olvidó 11 ficheros, entre ellos los 7 de artistas), y enriquecer y artistas registran vaciadores al recibir SIGTERM (punto_control.py hace os._exit(75): no corren los finally). | en_curso | — | **sí** |  | después |
| 148 | N9.302 | Reanudación segura: caducidad_ejecucion_dias 7 y renovada en cada reanudación (hoy 3 días desde el inicio); el relanzado conserva fases/solo/fechas; las cargas se lanzan con ref=main y se corrige CLAUDE.md §8 (la caché de Actions no se ve entre ramas). | en_curso | — | **sí** |  | después |
| 149 | N9.303 | semanal.yml: guardar la caché antes de validar, timeout propio de la validación, sincronizar .github desde main sin commit (X132 y 3 comprobaciones leen workflows viejos), auditoría después de la validación final y subida de sus ficheros, `concurrency: queue: max`, actionlint y zizmor con línea base. | en_curso | — | **sí** |  | después |
| 150 | N9.304 | Prueba de corte y reanudación de todas las fases (SIGTERM y SIGKILL × 14 fases × 3 puntos, remoto git bare local, hash final igual al de una ejecución sin cortes, ninguna petición repetida). Fusiona N9.81-E11, N9.102-P8 y N9.103-7.12. Es la puerta antes de cualquier carga larga. | en_curso | — | **sí** |  | después |
| 151 | N9.305 | Ningún test escribe en data/ ni en site/ reales (hoy test_busqueda_inversa.py:116 pisa data/busqueda_inversa.json): NOVEDADES_RAIZ temporal por defecto en conftest, guardia de hashes de data/, site/ y docs/ al final de la sesión y pytest-socket. | en_curso | — | **sí** |  | después |
| 152 | N9.306 | Robustez de mapear y clasificar: el tope --max de mapear solo para Wikidata (hoy deja 392 pendientes sin reglas gratuitas), try/except por etiqueta capturando Prohibido, cierre de N9.81-C-T-C1 (consolidación protegida, contador y comprobación en validar). | en_curso | — | **sí** |  | después |
| 153 | N9.307 | enriquecer: try/except por disco (pool.map sin protección tumba la fase), escribir candidatos cada 2.000 discos con escritura atómica, refrescar entradas TheAudioDB con f=="0", Discogs a 1,1 s si hay DISCOGS_TOKEN, Bandcamp sin contar lecturas de caché contra el tope y con caducidad en errores. | en_curso | — | **sí** |  | después |
| 154 | N9.308 | portadas: fase no crítica; topes altos (propias_max_por_ejecucion, variantes) y política de variantes (no generar -1000 de Deezer; 800 px solo para CAA y revistas); robots.txt y pausa por host en copiar_propias (hoy 8 hilos sin robots); `portadas --seco`; alarma de 1 GB de Pages en validar; condiciones de Deezer (C8) resueltas antes de seguir copiando. | en_curso | — | **sí** |  | después |
| 155 | N9.311 | mbid de los radares en `Item` y consulta por gid en recoger.py:462 (hoy se ignora y se busca por nombre; el 42 % de los candidatos aceptados vienen solo de radares). Sube la versión en contratos.yaml. | en_curso | — | **sí** |  | después |
| 156 | N9.312 | Volcado de artistas como fuente primaria de ficha y discografía: extractor genérico (data/volcados.yaml) sobre artist.tar.xz (1,78 GB) y release-group.tar.xz, índice a nuestros ~12.500 MBID guardado en datos, índice local de nombre+alias para los 2.102 sin MBID. Une N9.134 y N9.81-C-T-A9. Medido: 4-12 min de CPU extrapolados; falta medir MB/s del runner. | en_curso | N9.301 | no |  | después |
| 157 | N9.313 | artistas por subpasos: estado_artistas.json con huella y presupuesto en minutos por subpaso (fama, popularidad, nombres, fichas, parecidos, biografías), el bucle de fichas retoma sin repetir, `fallo` solo con 404 (no con 503), orden determinista, medir latencia por petición, popularidad_estado.json subido. Parte principal de N9.133. | en_curso | N9.301 | no |  | después |
| 158 | N9.314 | Wikidata por SPARQL en lotes de 300-500 QIDs (de ~12.500 peticiones a ~35; tamaño de lote sin verificar) y parecidos de ListenBrainz en carril propio con presupuesto y guardado incremental (plan B local por tags o miembros). | en_curso | N9.313 | no |  | después |
| 159 | N9.315 | ListenBrainz fresh-releases con days=90 (hoy 7 días por petición; respuesta de 33,7 MB que no debe ir a la caché HTTP) y huella de lectura sin la fecha de hoy (una reanudación tras medianoche UTC relee todo). | en_curso | — | **sí** |  | después |
| 160 | N9.316 | Limpieza de MusicBrainz y HTTP: «no encontrado» con volcado caduca escalonado (hoy ~8.000 búsquedas a la vez en cada volcado nuevo), enfriamiento global por 503 y Retry-After, estado por intento (63 % de intentos perdidos), User-Agent y robots (grupos por nombre de bot, 5xx = no leer), estado «caída» real. | en_curso | — | **sí** |  | después |
| 161 | N9.317 | Estimador de tiempo medido: guardar unidades hechas y totales por fase, calcular el restante con el ritmo reciente y comparar con lo real al acabar; prueba de humo con el mismo SHA de código antes de cada carga larga; métricas por fase en GITHUB_STEP_SUMMARY. | en_curso | — | **sí** |  | después |
| 162 | N9.318 | Campo `prueba:` ejecutable en cada tarea y `python -m scraper.tareas --auditar`: una tarea hecha exige una prueba que pase (102 de 139 hechas no tienen evidencia); cerrar con evidencia las «hecha en código» desfasadas (≈60 identificadas en los informes). | en_curso | — | **sí** |  | después |
| 163 | N9.319 | Medida de la muestra ciega con intervalo de Wilson al 95 % y doble pasada independiente con kappa; muestra estratificada también por año. La VARA del 85 % (exacta 69,4 % / principal 89,2 % / F1 0,88) la decide el usuario: no se cambia sin su decisión. | en_curso | — | **sí** |  | después |
| 164 | N9.321 | Reseñas: es_resena con lista blanca (2 falsos positivos reales), webs vetadas recordadas, índice local por revista (descargar posts y casar en memoria: coste ∝ posts, no discos×revistas), búsqueda dirigida por oyentes del disco, nota normalizada por medio y bayesiana, denominador de cobertura configurable (decisión del usuario: universo «con señal» 8.008 discos = 45,9 %). | en_curso | — | **sí** |  | después |
| 165 | N9.323 | Escalable y configurable: las fases en data/fases.yaml con depende/lee/escribe/particiones en lugar de la lista fija FASES (pipeline.py:41-48); importlib por nombre; orden topológico con graphlib; una fase nueva = un módulo + una entrada YAML. | en_curso | N9.304 | no |  | después |
| 166 | N9.325 | Entidades nuevas sin tocar el núcleo (sellos discográficos): data/entidades.yaml con tabla genérica y migraciones numeradas, escribir_entidad en la web (índice, ficha, página, sitemap, presupuesto), label.tar.xz (177 MB) y Discogs labels.xml.gz (88 MB) como primeras fuentes; plantilla probada «añadir una entidad». | en_curso | N9.323, N9.324 | no |  | después |
| 167 | N9.485 | Web con servidor y base de datos (docs/arquitectura.md, N9.485): piloto de búsqueda y géneros con Cloudflare Workers + D1 en plan gratuito, con los ficheros actuales como respaldo. | en_curso | — | no | En pausa: el usuario no quiere crear una cuenta sin garantías (21-dic); se resuelve antes sin servidor con N9.488 | después |
| 168 | N9.81-B-R5 | Identificación local con el volcado de release-group de MusicBrainz y API solo para lo que falte y para completar (2-4 h de espera por oleada pasan a minutos). | pendiente | — | **sí** |  | después |
| 169 | N9.81-B-R7 | Conservar lo ya leído cuando una fuente se bloquea a mitad de lectura y marcarla parcial en lugar de descartar los items (G5). | pendiente | — | **sí** |  | después |
| 170 | N9.81-B-R9 | robots.txt: guardarlo en disco con caducidad de 24 h y tratar 5xx/401/403 del propio robots.txt como «no leer» (G7, falla abierto). | pendiente | — | **sí** |  | después |
| 171 | N9.81-B-R11 | No guardar en data/cache/http las URLs de musicbrainz.org/ws/2/ porque musicbrainz.json ya es la caché (G9: dos copias de lo mismo, menos ficheros en git). | pendiente | — | **sí** |  | después |
| 172 | N9.81-B-R12 | Mover a config.yaml lo que está escrito en el código: pesos de _elegir, límites de página, reintentos de red (regla «todo configurable»). | pendiente | — | **sí** |  | después |
| 173 | N9.81-B-E2 | TheAudioDB solo a los artistas que MusicBrainz y Deezer no resolvieron y reparto equitativo del tope por carga (orden por última consulta), en vez de consumirlo siempre los primeros discos (44 min, 72 % de respuestas vacías). | pendiente | — | **sí** |  | después |
| 174 | N9.81-B-E3 | Wikidata por lotes: wbgetentities con hasta 50 ids por llamada en vez de 13 llamadas por artista. | pendiente | — | **sí** |  | después |
| 175 | N9.81-B-E4 | Decidir y anotar si la clave pública 123 de TheAudioDB puede usarse en una web pública (leer sus términos) o sustituirla. | pendiente | — | **sí** |  | después |
| 176 | N9.81-B-E6 | Aviso si un servicio devuelve vacío en más de X % de una carga (formato cambiado): hoy {}/[] sin aviso. | pendiente | — | **sí** |  | después |
| 177 | N9.81-B-E7 | El 404 de Discogs también se guarda ([] con caducidad) para no repetirse cada día. | pendiente | — | **sí** |  | después |
| 178 | N9.81-F3-03 | F3-03: `yearendlists`: leer por RSS de categoría | pendiente | — | **sí** |  | después |
| 179 | N9.81-F3-04 | F3-04: `yearendlists`: alerta de caída de items | pendiente | — | **sí** |  | después |
| 180 | N9.81-F3-16 | F3-16: `countryuniverse_mejores`: leer los 40 | pendiente | — | **sí** |  | después |
| 181 | N9.81-F3-17 | F3-17: `louder_mejores`: leer los 50 | pendiente | — | **sí** |  | después |
| 182 | N9.81-F3-32 | F3-32: `radar_deezer`: paginar los artistas con 50 álbumes | pendiente | — | **sí** |  | después |
| 183 | N9.81-F1-03 | F1-03: Louder: medir la utilidad tras F1-01/F1-02 | pendiente | — | **sí** |  | después |
| 184 | N9.81-F1-04 | F1-04: Heavy Harmonies: robots.txt ambiguo | pendiente | — | **sí** |  | después |
| 185 | N9.81-F1-05 | F1-05: Heavy Harmonies: discos que solo vienen de una fuente prohibida | pendiente | — | **sí** |  | después |
| 186 | N9.81-F1-08 | F1-08: Glide: guardar qué recibió la Action y averiguar por qué sale vacía | pendiente | — | **sí** |  | después |
| 187 | N9.81-F1-13 | F1-13: `americanauk` por REST | pendiente | — | **sí** |  | después |
| 188 | N9.81-F1-16 | F1-16: `americanahighways` por REST | pendiente | — | **sí** |  | después |
| 189 | N9.81-F1-23 | F1-23: `getreadytorock`: leer la nota abriendo la reseña | pendiente | — | **sí** |  | después |
| 190 | N9.81-F1-24 | F1-24: `getreadytorock`: probar un feed filtrado | pendiente | — | **sí** |  | después |
| 191 | N9.81-F1-25 | F1-25: Peticiones condicionales en `http.py` | en_curso | — | **sí** |  | después |
| 192 | N9.81-F1-26 | F1-26: Angelic Warlord: saltar si no cambió | pendiente | N9.81-F1-25 | no |  | después |
| 193 | N9.81-F1-27 | F1-27: `scm_radar`: descubrir la URL del año siguiente | pendiente | — | **sí** |  | después |
| 194 | N9.81-F1-28 | F1-28: `scm_radar`: avisar si falta un marcador `desde`/`hasta` | pendiente | — | **sí** |  | después |
| 195 | N9.81-F1-29 | F1-29: `scm_radar`: quitar duplicados entre sus 3 páginas | pendiente | — | **sí** |  | después |
| 196 | N9.81-F1-30 | F1-30: `estado_fuentes`: guardar items únicos y duplicados | pendiente | — | **sí** |  | después |
| 197 | N9.81-F1-31 | F1-31: Wikipedia: saltar páginas sin cambios con `revid` de la API | pendiente | — | **sí** |  | después |
| 198 | N9.81-F1-32 | F1-32: Pause & Play: semanas hasta el inicio de la ventana | pendiente | — | **sí** |  | después |
| 199 | N9.81-F1-33 | F1-33: Loudwire: no releer el calendario del año cerrado en el incremental | pendiente | — | **sí** |  | después |
| 200 | N9.81-F1-35 | F1-35: Holler: tratar como obsoleta | pendiente | — | **sí** |  | después |
| 201 | N9.81-F1-37 | F1-37: `estado_fuentes`: distinguir «vacía» de «sin coincidencias» | pendiente | — | **sí** |  | después |
| 202 | N9.81-F1-38 | F1-38: No Depression: medir y mejorar las 130 menciones sin artista/título | pendiente | — | **sí** |  | después |
| 203 | N9.81-F1-39 | F1-39: Fireworks: leer números anteriores | pendiente | — | **sí** |  | después |
| 204 | N9.81-F1-40 | F1-40: MelodicRock: medir si hay archivo paginado | pendiente | — | **sí** |  | después |
| 205 | N9.81-F1-41 | F1-41: CST: añadir `files/rss/cdreviews.xml` como fuente de reseñas | pendiente | — | **sí** |  | después |
| 206 | N9.81-F1-42 | F1-42: Muestras guardadas de HTML y prueba de patrón para las fuentes `texto` | pendiente | — | **sí** |  | después |
| 207 | N9.81-F1-44 | F1-44: `americanauk`: abrir solo las reseñas sin nota | pendiente | — | **sí** |  | después |
| 208 | N9.81-F1-45 | F1-45: Documentar los vetos de IA en `robots.txt` | pendiente | — | **sí** |  | después |
| 209 | N9.81-F1-48 | F1-48: Revisión trimestral de las apagadas | pendiente | — | **sí** |  | después |
| 210 | N9.81-F2-05 | F2-05: Leer las reseñas de The Quietus | pendiente | — | **sí** |  | después |
| 211 | N9.81-F2-07 | F2-07: Dying Scene: titular actual | pendiente | — | **sí** |  | después |
| 212 | N9.81-F2-08 | F2-08: Blabbermouth: medir y decidir | pendiente | — | **sí** |  | después |
| 213 | N9.81-F2-11 | F2-11: Leer las tiendas Shopify por `products.json` | pendiente | — | **sí** |  | después |
| 214 | N9.81-F2-12 | F2-12: Deduplicar variantes de un mismo disco en el lector | pendiente | — | **sí** |  | después |
| 215 | N9.81-F2-13 | F2-13: Frontiers y otras tiendas: descartar en origen lo anterior a la ventana | pendiente | N9.81-F2-11 | no |  | después |
| 216 | N9.81-F2-14 | F2-14: Any Decent Music: fecha | pendiente | — | **sí** |  | después |
| 217 | N9.81-F2-16 | F2-16: The Line of Best Fit (reseñas): duplicados | pendiente | — | **sí** |  | después |
| 218 | N9.81-F2-17 | F2-17: The Line of Best Fit (reseñas): artista y título exactos | pendiente | — | **sí** |  | después |
| 219 | N9.81-F2-20 | F2-20: Angry Metal Guy: nota desde la etiqueta numérica | pendiente | — | **sí** |  | después |
| 220 | N9.81-F2-21 | F2-21: Revisar los términos de uso de las 27 webs y guardarlo como dato | pendiente | — | **sí** |  | después |
| 221 | N9.81-F2-22 | F2-22: Contadores de acierto por fuente y alarma | pendiente | — | **sí** |  | después |
| 222 | N9.81-F2-24 | F2-24: Bandcamp Daily: llegar al inicio de la ventana | pendiente | — | **sí** |  | después |
| 223 | N9.81-F2-28 | F2-28: Radar MusicBrainz: descubrir artistas por etiqueta | pendiente | — | **sí** |  | después |
| 224 | N9.81-F2-29 | F2-29: Comprobar robots.txt cada semana | pendiente | — | **sí** |  | después |
| 225 | N9.81-F3-05 | F3-05: `yearendlists`: caché permanente de listas cerradas | pendiente | — | **sí** |  | después |
| 226 | N9.81-F3-06 | F3-06: `yearendlists`: limitar años a la ventana + 1 año de contexto | pendiente | — | **sí** |  | después |
| 227 | N9.81-F3-15 | F3-15: `scm_esenciales`: revisar el año 2020 (94 items) y no pedir 2026 antes del 1-dic | pendiente | — | **sí** |  | después |
| 228 | N9.81-F3-18 | F3-18: `bpm_mejores`: recuperar los 2 que faltan | pendiente | — | **sí** |  | después |
| 229 | N9.81-F3-19 | F3-19: Validar el tamaño esperado de cada lista | pendiente | — | **sí** |  | después |
| 230 | N9.81-F3-20 | F3-20: Descubrir la URL anual por sitemap | pendiente | — | **sí** |  | después |
| 231 | N9.81-F3-21 | F3-21: `scm_esenciales`, `scm_nominados`, `holler_mejores` y demás con plantilla de año: no pedir el año en curso antes de su mes de publicación | pendiente | — | **sí** |  | después |
| 232 | N9.81-F3-22 | F3-22: `paste_mejores`: apagar y sonda mensual | pendiente | — | **sí** |  | después |
| 233 | N9.81-F3-25 | F3-25: `ucr_lanzamientos`: pedir `{año+1}` desde el 1-nov | pendiente | — | **sí** |  | después |
| 234 | N9.81-F3-26 | F3-26: `ucr_lanzamientos`: no depender de la frase `texto.desde` | pendiente | — | **sí** |  | después |
| 235 | N9.81-F3-35 | F3-35: `radar_deezer`: escalonar el refresco de `relacionados` | pendiente | — | **sí** |  | después |
| 236 | N9.81-F3-36 | F3-36: `radar_deezer`: homónimos | pendiente | — | **sí** |  | después |
| 237 | N9.81-F3-39 | F3-39: `radar_musicbrainz`: contar peticiones reales y no solo tramos | pendiente | — | **sí** |  | después |
| 238 | N9.81-F3-40 | F3-40: `radar_musicbrainz`: volcado JSON de release-group | pendiente | — | **sí** |  | después |
| 239 | N9.81-F3-41 | F3-41: `radar_musicbrainz`: etiquetas de disco para todos los géneros | pendiente | — | **sí** |  | después |
| 240 | N9.81-F3-46 | F3-46: Cifras de `docs/arquitectura.md` §8 sin respaldo | pendiente | — | **sí** |  | después |
| 241 | N9.81-F2-06 | F2-06: «Album of the Week» de The Quietus | pendiente | — | **sí** |  | después |
| 242 | N9.81-F2-09 | F2-09: Silver Lining: titulares sin comillas | pendiente | — | **sí** |  | después |
| 243 | N9.81-F2-10 | F2-10: Silver Lining: fecha de salida desde el titular | pendiente | — | **sí** |  | después |
| 244 | N9.81-F2-15 | F2-15: Any Decent Music: duplicados por URL | pendiente | — | **sí** |  | después |
| 245 | N9.81-F2-18 | F2-18: The Line of Best Fit (reseñas): parar al llegar a lo ya visto | pendiente | — | **sí** |  | después |
| 246 | N9.81-F2-19 | F2-19: Stereogum: URL canónica y menciones perdidas | pendiente | — | **sí** |  | después |
| 247 | N9.81-F2-23 | F2-23: Line of Best Fit calendario: nombre limpio | pendiente | — | **sí** |  | después |
| 248 | N9.81-F2-25 | F2-25: Radar Deezer: respuestas más pequeñas | pendiente | — | **sí** |  | después |
| 249 | N9.81-F2-27 | F2-27: Radar ListenBrainz: guardar el embudo | pendiente | — | **sí** |  | después |
| 250 | N9.81-F2-31 | F2-31: `punkrocktheory`: decidir | pendiente | — | **sí** |  | después |
| 251 | N9.81-F2-32 | F2-32: Psychedelic Baby: patrón «Ahead of New Album» | pendiente | — | **sí** |  | después |
| 252 | N9.81-F3-07 | F3-07: `yearendlists`: aprovechar el uuid de `/albums/` | pendiente | — | **sí** |  | después |
| 253 | N9.81-F3-08 | F3-08: `yearendlists`: usar la señal «número de listas» | pendiente | — | **sí** |  | después |
| 254 | N9.81-F3-23 | F3-23: `hh_mejores`: quitar 2016–2018 y documentar la decisión | pendiente | — | **sí** |  | después |
| 255 | N9.81-F3-27 | F3-27: `escape`: revisar el patrón y usar `If-Modified-Since` | pendiente | — | **sí** |  | después |
| 256 | N9.81-F3-28 | F3-28: `burningminds_aor`: medir la página y buscar histórico/RSS | pendiente | — | **sí** |  | después |
| 257 | N9.81-F3-29 | F3-29: `rmr_*`: probar listas mensuales de `print_chart` | pendiente | — | **sí** |  | después |
| 258 | N9.81-F3-30 | F3-30: `rmr_bluesrock`: añadir la columna género al patrón | pendiente | — | **sí** |  | después |
| 259 | N9.81-F3-31 | F3-31: `shfl`, `synthpopfanatic_mejores`, `postpunk_mejores`: tests con muestra guardada | pendiente | — | **sí** |  | después |
| 260 | N9.81-F3-37 | F3-37: `radar_deezer`: probar `/editorial/{genre}/releases` y `/chart` | pendiente | — | **sí** |  | después |
| 261 | N9.81-F3-42 | F3-42: Separar el origen real de la etiqueta `radar_musicbrainz` | pendiente | — | **sí** |  | después |
| 262 | N9.81-F3-43 | F3-43: `radar_listenbrainz`: leer solo las semanas nuevas | pendiente | — | **sí** |  | después |
| 263 | N9.81-F3-45 | F3-45: `wikipedia`: probar la API de `wikitext` | pendiente | — | **sí** |  | después |
| 264 | N9.100 | Créditos completos del disco (productor, músicos, estudio) con las relaciones de MusicBrainz (gratis) y mostrarlos en la ficha | pendiente | — | **sí** |  | después |
| 265 | N9.102-1a | Medir antes de tocar: que una carga escriba metricas_carga.json real y que busqueda_inversa guarde su caché y resumen en datos. | pendiente | — | **sí** |  | después |
| 266 | N9.102-1b | Crear scraper/almacen.py (DuckDB, esquema versionado, escritura por lotes); misma pieza que N9.101. | pendiente | — | **sí** |  | después |
| 267 | N9.102-1c | La caché HTTP pasa a la tabla pagina con la misma firma de Navegador.get. | pendiente | N9.102-1b | no |  | después |
| 268 | N9.102-1d | musicbrainz.py sobre mb_rg, mb_artista y consulta con una sola regla de caducidad por servicio. | pendiente | N9.102-1b | no |  | después |
| 269 | N9.102-1e | Volcado de release-group a la tabla mb_universo (workflow mensual); emparejar primero en local; borrar volcado_mb.py; radar desde la tabla. | pendiente | N9.102-1b | no |  | después |
| 270 | N9.102-1f | criticas y busqueda_inversa solo insertan en resena; punto_control reducido a SIGTERM → cerrar y salir con 75. | pendiente | N9.102-1b | no |  | después |
| 271 | N9.102-1g | Partir recoger.main en leer, unir y decidir; separar descargar de interpretar en los lectores. | pendiente | N9.102-1b | no |  | después |
| 272 | N9.102-1h | Sacar candidatos_io.py y cache/* de git y mover las 7 fuentes inactivas a fuentes_candidatas.yaml. | pendiente | N9.102-1b | no |  | después |
| 273 | N9.102-1i | Informar de las menciones sin pareja (75 %) por fuente y decidir qué fuentes de noticias se mantienen. | pendiente | — | **sí** |  | después |
| 274 | N9.103-2.2 | Quitar iTunes y Last.fm (aportan 0). | pendiente | — | **sí** |  | después |
| 275 | N9.103-2.4 | Arreglar la relectura de canciones de Deezer (0 de 13.556 con popularidad) y comprobar si existe rank. | pendiente | — | **sí** |  | después |
| 276 | N9.103-2.5 | Alimentar y comprobar los créditos del disco (N9.100): hoy 0 de 16.128. | pendiente | — | **sí** |  | después |
| 277 | N9.103-2.6 | Medir el volcado de MusicBrainz en datos reales y decidir si se mantiene. | pendiente | — | **sí** |  | después |
| 278 | N9.103-2.7 | Conjunto de 300 pares de prueba de emparejado con comprobación semanal. | pendiente | — | **sí** |  | después |
| 279 | N9.102-P1 | Medir la viabilidad: importar los JSON actuales a SQLite en local y medir tamaño comprimido, tiempo de carga y consultas de validar; medir el historial de datos. | pendiente | — | **sí** |  | después |
| 280 | N9.102-P2 | Crear scraper/almacen.py (esquema, migraciones, caché clave-valor, exportar a JSON) y data/contratos.yaml con exigir/verificar por fase. | pendiente | N9.102-P1 | no |  | después |
| 281 | N9.102-P4 | Candidatos, discos y descartados pasan a tablas (con hijas para canciones, enlaces y reseñas) con doble escritura al JSON. | pendiente | N9.102-P2 | no |  | después |
| 282 | N9.103-2.8 | Procedencia por campo en el almacén. | pendiente | N9.102-P4 | no |  | después |
| 283 | N9.103-2.9 | Emparejar por identificador antes que por texto (Deezer, Bandcamp, Discogs ya vienen de MusicBrainz). | pendiente | — | **sí** |  | después |
| 284 | N9.103-2.10 | data/enriquecimiento.yaml con caducidad y topes por servicio; borrar las claves dispersas. | pendiente | — | **sí** |  | después |
| 285 | N9.103-2.12 | Zona gris 0,80–0,86 y año, tipo y pistas en _elegir. | pendiente | N9.103-2.7 | no |  | después |
| 286 | N9.103-2.13 | Otra vía de idioma para los 4.608 discos sin él (Bandcamp, Discogs, texto de reseña). | pendiente | — | **sí** |  | después |
| 287 | N9.103-2.14 | Cortacircuitos por servicio ante 5xx repetidos y aviso si TheAudioDB cierra su clave pública. | pendiente | — | **sí** |  | después |
| 288 | N9.103-2.15 | Mover etiquetas_extra.json y bandcamp.json al almacén y borrar el volcado duplicado. | pendiente | N9.102-P4 | no |  | después |
| 289 | N9.103-1.3 | Partir main() de recoger en 7 funciones sin cambiar la lógica y borrar _codigo_parcial. | pendiente | N9.103-1.2 | no |  | después |
| 290 | N9.103-1.4 | Lecturas guardadas en la tabla cache con la huella dividida en descarga e interpretación. | pendiente | N9.102-P4 | no |  | después |
| 291 | N9.103-1.6 | Aportación por fuente (discos, únicos, reseñas, menciones) y aviso tras 3 cargas con 0. | pendiente | — | **sí** |  | después |
| 292 | N9.103-1.7 | Limpiar fuentes.yaml: mover 9 inactivas a candidatas, decidir prohibidas, limitar louder por fecha, revisar whiskeyriff. | pendiente | — | **sí** |  | después |
| 293 | N9.103-1.8 | Leer candidatos por id desde la tabla candidato y unificar el agrupador de recoger con el de consolidar. | pendiente | N9.102-P4 | no |  | después |
| 294 | N9.103-1.9 | Contrato versionado de claves de Item y candidato en contratos.yaml. | pendiente | — | **sí** |  | después |
| 295 | N9.103-1.10 | Sacar a config.yaml los números fijos del código y probar el rango de fechas por modo. | pendiente | — | **sí** |  | después |
| 296 | N9.103-1.11 | Comprobar si el índice del volcado de MusicBrainz se usa en cargas. | pendiente | — | **sí** |  | después |
| 297 | N9.103-1.12 | artistas_de_interes una sola vez por ejecución y un solo cargar_config(). | pendiente | — | **sí** |  | después |
| 298 | N9.106-A1 | Retraso de alta: con dos volcados `release-group` consecutivos y `fresh-releases`, medir días entre fecha de salida y alta en MB; fijar `caducidad.no_hallado_dias` por ese dato (`scraper/volcado_mb.py`, informe) | pendiente | — | **sí** |  | después |
| 299 | N9.106-A2 | Probar una semana el feed de novedades de Apple y `discover_web` de Bandcamp (≤ 1/4 s, con `robots`): cuántos discos únicos aportan frente al universo | pendiente | — | **sí** |  | después |
| 300 | N9.106-A4 | Resolver el artículo de Wikipedia por `P436`/enlaces de MB y no solo por la lista del año (3.080 álbumes 2025+ enlazables) | pendiente | — | **sí** |  | después |
| 301 | N9.106-A5 | Medir el ahorro real de la caché condicional (ETag/If-Modified-Since): peticiones y segundos por servicio antes y después | pendiente | — | **sí** |  | después |
| 302 | N9.106-A6 | `data/campos.yaml`: orden de fuentes por campo, licencia, caducidad y qué se puede publicar; la tabla `campo` guarda la procedencia | pendiente | — | **sí** |  | después |
| 303 | N9.106-A7 | Corregir el motivo del rechazo de Metacritic/AOTY en `resenas.md`, N9.103-3 y `fuentes-y-generos.md` («términos/desafío», no `robots`); mantener «no usar» | pendiente | — | **sí** |  | después |
| 304 | N9.106-A8 | Pesos por medio medidos («dejar uno fuera») y contracción bayesiana por familia; `k` en `config.yaml` | pendiente | — | **sí** |  | después |
| 305 | N9.106-A9 | Medir cuántas de las 74 fuentes traen JSON-LD `Review` o REST con reseñas, sin red nueva si hay caché | pendiente | — | **sí** |  | después |
| 306 | N9.106-A10 | Conjunto dorado de emparejado (N9.103-2.7) como condición para probar Splink; si precisión ≥ 98 % con reglas, no se adopta | pendiente | — | **sí** |  | después |
| 307 | N9.106-A11 | Regla de tope de gasto: prohibir en CI activar exceso de caché de Actions y comprobar que no hay almacenamiento de pago | pendiente | — | **sí** |  | después |
| 308 | N9.106-A12 | Comprobar que el `User-Agent` del `Navegador` cumple: contacto, sin nombres bloqueados por `robots` (ClaudeBot, GPTBot, CCBot…), «bot» para Wikimedia | pendiente | — | **sí** |  | después |
| 309 | N9.106-A13 | Probar `fresh-releases` con y sin token y registrar el cambio de reglas de MetaBrainz | pendiente | — | **sí** |  | después |
| 310 | N9.131 | Lectura incremental en las fuentes con crawl-delay largo (louderthanwar, psychedelicbaby) y ventana delta en radar_musicbrainz: hoy releen todo en cada carga (≈23 min solo quitando el radar, ≈50 min con las otras dos), sin saltarse ningún límite. Medido en los registros del 20-dic (sección N9.128-M de arquitectura.md). | pendiente | — | **sí** |  | después |
| 311 | N9.132 | La clave `www.theaudiodb.com` de peticiones.intervalos nunca se aplica porque `_host` quita el «www.»: cae en el intervalo por defecto (2,0 s, que coincide con el límite publicado, por eso no es grave hoy). Normalizar las claves de intervalos con la misma función y probar que cada clave de data/config.yaml se aplica a algún host. | pendiente | — | **sí** |  | después |
| 312 | N9.401 | radar_deezer más rápido y seguro: 4 hilos con el mismo cubo de fichas (0,25 s entre inicios), escritura atómica, `radar_deezer.json` dentro del punto de control, y el presupuesto de 4.000 peticiones cuenta solo las de red (hoy 31 min con 1 hilo). Va después de la decisión de Deezer (N9.322). | pendiente | N9.322 | no |  | después |
| 313 | N9.402 | `wp_rest` en louderthanwar y psychedelicbaby (si su robots.txt lo permite: una petición en vez de recorrer páginas con crawl-delay largo); hoy son 48 y 50 min de la primera carga completa. | pendiente | — | **sí** |  | después |
| 314 | N9.403 | recoger no pierde lo ya leído: capturar el fallo por disco (emparejado), por página (rss/wp_rest) y por artista (radar MB), conservar lo leído al bloquear (N9.81-B-R7) y emparejar primero lo que más valor tiene (radares con mbid, ventana reciente). | pendiente | N9.311 | no |  | después |
| 315 | N9.405 | `completar` de MusicBrainz con tope y caducidad: créditos 300 por carga (≈57 cargas para todo con ese tope) y fallidos con caducidad; decidir si se sube el tope o se acepta hacerlo en incrementales (unifica N9.100 y N9.103-2.5). | pendiente | — | **sí** |  | después |
| 316 | N9.406 | Fuentes frenadas por términos o robots que hay que decidir con el usuario: Loudwire («uso automatizado», vetos de IA), robots de Deezer (`Disallow: /*`), Heavy Harmonies, y corregir el motivo de AOTY/Metacritic en fuentes.yaml («términos/desafío», no `robots`). Nada se salta: se registra la decisión. | pendiente | N9.322 | no |  | después |
| 317 | N9.407 | Medir el embudo de radar_listenbrainz con `universo_mb.json`: 28.922 candidatos de los que se descartan miles; probar el filtro de dos etiquetas de la taxonomía antes de convertir en candidato (decisión de producto: afecta a la cobertura, medir primero). | pendiente | N9.310 | no |  | después |
| 318 | N9.408 | Ampliar el volcado de `universo.py` a las tablas release, release_label, label, language y portada de Cover Art Archive, para tener sellos, idioma y portada sin llamar a la API. | pendiente | N9.312 | no |  | después |
| 319 | N9.409 | Lectura de fuentes por (fuente, año): cambiar `desde_anio` no invalida las lecturas de otros años y la huella no lleva la fecha de hoy (complementa N9.315 para escalar a 5-10 años). | pendiente | N9.315 | no |  | después |
| 320 | N9.410 | Registro de lectores por decorador o por tipo (incluidos los radares): añadir un lector de prueba sin editar `leer_fuente`, y cada fuente declara su `ritmo_seg` y host (el limitador por host es configuración, no código). | pendiente | — | **sí** |  | después |
| 321 | N9.411 | Pruebas de escala del volcado: 100.000 MBID sintéticos sobre el trozo de 80 MB (tiempo del filtro casi constante, tamaño del índice por artista estable) y una ejecución manual con `volcados.desde_anio: 2016` que escribe filas, MB y tiempos en el resumen del job. | pendiente | N9.312 | no |  | después |
| 322 | N9.413 | Config del enriquecido fuera del código: URL con la clave pública 123 de TheAudioDB, días de Tidal (60/14) y umbrales de similitud 0,86 pasan a `data/enriquecimiento.yaml`; además, buscar por id antes que por texto, tratar el idioma y poner un cortacircuitos por fuente que falla. | pendiente | N9.307 | no |  | después |
| 323 | N9.416 | Términos de las fuentes de enriquecido sin leer: TheAudioDB (clave pública 123, anotar la decisión E4 en arquitectura.md), fanart.tv y Last.fm; registrar `terminos:` con fecha y enlace. Si no permiten el uso, se quitan. | pendiente | N9.322 | no |  | después |
| 324 | N9.429 | Clave gratuita de Last.fm (0 €) y medir su aporte a los 35 discos pobres de etiquetas. Requiere que el usuario cree el secreto `LASTFM_KEY` en el repositorio (nunca en el chat). | pendiente | N9.307 | no |  | después |
| 325 | N0.26 | Clasificación: la muestra ampliada (93 con respuesta) da 84,9 % de acierto (mínimo 85 %). Dos causas: (1) pop, K-pop y EDM entran en synthdark, rock o blues por etiquetas como «electropop» o «synth-pop» aunque sus otras etiquetas digan k-pop, edm o r&b; (2) nombres de grupos parecidos usados como etiqueta añaden subgéneros que no son del disco (AFI, Dead or Alive). Arreglar sin crear subgéneros y sin bajar la precisión de la muestra anterior | en_curso | — | **sí** |  | después |
| 326 | N9.81-C-T-C4 | Guardar `version_reglas` (hash de taxonomía + mapeo + config de reglas) en data/estado_fuentes.json y en cada disco. | pendiente | — | **sí** |  | después |
| 327 | N9.81-C-T-C5 | Sacar PESOS, el tope 40, el troceo (_trocear) y el desempate a data/taxonomia.yaml → reglas (regla «todo configurable»). | pendiente | — | **sí** |  | después |
| 328 | N9.81-C-T-M1 | Auditar la regla «sin palabra de género»: pasar las 8.527 etiquetas `regla` por la regla de palabras y por Wikidata (o Claude), listar discrepancias y añadir al vocabulario las raíces que falten (dsbm, jangly, kosmiche, countrypolitan…). | pendiente | — | **sí** |  | después |
| 329 | N9.81-C-T-M2 | Conjunto de referencia fijo de 300 etiquetas (revisadas por Claude, en CSV) para medir regla de palabras, Wikidata y alternativas sin sesgo. | pendiente | — | **sí** |  | después |
| 330 | N9.81-C-T-D1 | Registrar en `estado_pipeline.json` cuántos discos cambian de subgénero entre `clasificar` y `clasificar_2` y cuántas etiquetas resolvió `mapear`. | pendiente | — | **sí** |  | después |
| 331 | N9.81-C-T-C3 | Ampliar la muestra de referencia a 300 filas estratificadas por subgénero (≥ 5 por subgénero) y publicar acierto por familia. | pendiente | — | **sí** |  | después |
| 332 | N9.81-C-T-C6 | Medir si el tope `max_subgeneros: 4` recorta (770 discos lo alcanzan, 5,9 %): comparar con tope 6 sobre la muestra. | pendiente | N9.81-C-T-C3 | no |  | después |
| 333 | N9.81-C-T-M3 | Reintento escalonado de los «ninguno» de origen `wikidata` (no `regla`) a los 180 días y con tope por ejecución. | pendiente | — | **sí** |  | después |
| 334 | N9.81-C-T-M4 | Corregir el mensaje «LLM: sin clave» (distinguir apagado de sin clave) y documentar que Claude entra por el workflow. | pendiente | — | **sí** |  | después |
| 335 | N9.81-C-T-M5 | Meter `etiquetas_llm exportar/aplicar` como fase opcional del orquestador, con su estado. | pendiente | — | **sí** |  | después |
| 336 | N9.81-C-T-M6 | Medir cuánto aporta Wikidata (163 útiles de 1.267) frente a su coste (~6–10 s por etiqueta) y decidir si se mantiene. | pendiente | N9.81-C-T-M2 | no |  | después |
| 337 | N9.81-C-T-D2 | Saltar `clasificar_2` si el hash del mapeo no cambió (ahorra 16 s y un commit). | pendiente | N9.81-C-T-D1 | no |  | después |
| 338 | N9.102-2.1 | Etiquetas nuestras marcadas «ninguno» por error pasan a genérica de familia. | pendiente | — | **sí** |  | después |
| 339 | N9.102-2.2 | Mapeo de etiquetas con columnas tipo y confianza. | pendiente | — | **sí** |  | después |
| 340 | N9.102-2.3 | Guardar evidencia y motivo_sin_subgenero en cada disco. | pendiente | — | **sí** |  | después |
| 341 | N9.102-2.5 | Política de clasificación a data/clasificacion.yaml y calibración con la muestra. | pendiente | — | **sí** |  | después |
| 342 | N9.102-2.12 | Borrar llm.py y migrar_taxonomia.py con sus pruebas. | pendiente | — | **sí** |  | después |
| 343 | N9.103-4.4 | Acuerdo entre fuentes por web, fiabilidad por fuente concreta y etiquetas_de con fuente_id. | pendiente | — | **sí** |  | después |
| 344 | N9.103-4.7 | Mapeo: no guardar las 8.527 decisiones de regla; calcular la regla al momento. | pendiente | — | **sí** |  | después |
| 345 | N9.103-4.8 | data/propuestas_subgenero.yaml generado con recuentos (nunca crea subgéneros). | pendiente | — | **sí** |  | después |
| 346 | N9.103-4.9 | Historial por pasada (version_reglas, acierto, cambios) y medir si clasificar_2 cambia algo. | pendiente | — | **sí** |  | después |
| 347 | N9.103-4.11 | Señal de alcance para el pop de listas generalistas. | pendiente | N9.103-4.2 | no |  | después |
| 348 | N9.103-4.12 | Quitar el paso LLM de pago de mapear; mover _subgeneros_actuales y metricas a validar; borrar llm.py y migrar_taxonomia.py (sustituye N9.102-2.12). | pendiente | — | **sí** |  | después |
| 349 | N9.103-4.13 | Capas interpretar/decidir/aplicar sin cambiar la salida. | pendiente | — | **sí** |  | después |
| 350 | N9.103-4.15 | Medir el LLM contra un humano con 200 de las 3.021 respuestas revisadas. | pendiente | — | **sí** |  | después |
| 351 | N9.105-3 | Lector del volcado mensual de Discogs (CC0) y del volcado de MusicBrainz: estilos y géneros por disco y artista sin peticiones, como origen nuevo `discogs_volcado` en `data/clasificacion.yaml`. | pendiente | — | **sí** |  | después |
| 352 | N9.105-4 | Juez LLM por lotes en la Action (token del plan, sin API de pago): entrada = artista, título, etiquetas por fuente y lista cerrada; salida = ≤ 3 subgéneros + confianza + etiqueta clave; solo para los discos sin acuerdo de ≥ 2 grupos de fuentes. Resultado en `evidencia` con `via: llm`; nunca crea subgéneros. | pendiente | — | **sí** |  | después |
| 353 | N9.105-5 | Modelo «híbrido» en `clasificar.py` (interruptor en `data/clasificacion.yaml`, hoy `evidencias` no implementado): regla de acuerdo de fuentes, umbral de confianza y abstención con motivo `baja_confianza`. | pendiente | — | **sí** |  | después |
| 354 | N9.105-6 | Calibración de la confianza del LLM: tabla confianza declarada frente a acierto real, y umbral de abstención elegido en calibración y comprobado en prueba. | pendiente | — | **sí** |  | después |
| 355 | N9.105-8 | Cerrar por escrito la opción de clasificar por audio (no hay acceso a audio y los modelos son CC BY-NC-SA); no se pide nada al usuario. | pendiente | — | **sí** |  | después |
| 356 | N9.320 | Filtro por embeddings estáticos (Model2Vec) antes de Wikidata (umbral 0,7: cobertura 71 %, acuerdo 87 %; medido contra etiquetas clasificadas por Claude) y paso LLM del plan Pro movido entre mapear y clasificar_2 (hoy al final obliga a repetir artistas, web y validar); debe funcionar con 0 llamadas al LLM. | pendiente | — | **sí** |  | después |
| 357 | N9.422 | Wikidata en mapear acotado: conjunto fijo de unas 300 etiquetas con respuesta revisada para probar cada cambio, recorrido de 1-2 niveles y que el antepasado coincida con la familia; corregir `mathcore → grindcore` con un fichero de correcciones manuales que viva en `main` (el CSV está solo en `datos`). | pendiente | N9.306 | no |  | después |
| 358 | N9.423 | `python -m scraper.clasificar --simular`: repite toda la clasificación sobre el almacén en solo lectura (≈8 s), imprime acierto exacto, principal y hF y cuántos discos cambian; para probar reglas sin lanzar la Action. | pendiente | — | **sí** |  | después |
| 359 | N9.424 | Terminar la muestra de referencia: rellenar las 39 filas por revisar y reasignar ids a los 13 discos desaparecidos (la muestra actual la etiquetó Claude, no una persona, y es optimista). | pendiente | N9.319 | no |  | después |
| 360 | N9.425 | Decisiones de alias pendientes del usuario, presentadas con su efecto medido (≈ +3 puntos de la exacta): R&B → soul-blues, vaporwave → synthwave, experimental/noise → experimental-rock, soft rock → aor, nashville; y la propuesta de qué cuenta como 85 % (exacta, o principal + hF). No se crean subgéneros nuevos ni se cambia la vara sin su decisión. | pendiente | N9.319 | no |  | después |
| 361 | N9.426 | Retirar o marcar como históricos `scraper/simular_taxonomia.py` y `taxonomia-propuesta.md`, y llevar `_subgeneros_actuales` a validar para que nada vivo dependa de ellos. | pendiente | — | **sí** |  | después |
| 362 | N9.427 | Peso de etiqueta por votos (`min_weight` al estilo beets) en clasificar, medido sobre las 278 filas de la muestra sin empeorar el subgénero principal. | pendiente | N9.423 | no |  | después |
| 363 | N9.428 | Medir `llama-bench` con Qwen3-1.7B Q4 en el runner (5 min) sobre 100 etiquetas, solo si el filtro de embeddings deja ruido: tokens por segundo reales y acuerdo con la revisión. | pendiente | N9.320 | no |  | después |
| 364 | N0.20 | Una implementación más de la fase recoger (no se rehace la app): leer cada día los lanzamientos del mundo (ListenBrainz fresh-releases, gratis) y medir cada semana cuántos álbumes de nuestros géneros están en la web; descubrir con las etiquetas del disco y del artista los que faltan | en_curso | — | no | esperar a que acabe la carga completa (04:54 UTC) y el relleno 2025-2026 de radar_listenbrainz | después |
| 365 | N0.24 | Tras la carga corta del 8-dic la validación de datos da 3 fallos nuevos: discos con reseña 46,1 % (mínimo 50 %: el relleno añadió ~650 discos casi sin reseñas), enlace directo de Tidal 31,7 % (mínimo 35 %: se quitaron enlaces muertos) y Apple 41,7 % (mínimo 45 %); revisar si son discos sin reseña que sobran o falta leer fuentes, y si los umbrales de Tidal/Apple eran fijados con enlaces muertos | pendiente | N0.20 | no | falta ver las cifras en verde en GitHub tras la próxima carga | después |
| 366 | N0.19 | Completar la auditoría de la carga (docs/arquitectura.md): buscar de forma sistemática fuentes de reseñas y calendarios por género (generales, especializadas, agregadores, APIs) y medir la precisión de cada fase con una muestra revisada | pendiente | — | **sí** |  | después |
| 367 | N0.27 | Más reseñas agregadas (petición del 11-dic): buscar fuentes nuevas de reseñas con feed RSS permitido por robots.txt (PopMatters, Exclaim, Clash, DIY, Slant, God Is in the TV, Backseat Mafia, Ghost Cult, Metal Injection, Albumism, Treble, American Songwriter, Tiny Mix Tapes) y medir cuántos discos sin reseña cubren | en_curso | — | **sí** |  | **sí** |
| 368 | N0.30 | Reseñas C3: búsqueda inversa (wp-json o ?s=) en las revistas conocidas para los 500 discos más famosos sin reseña, a ritmo cortés | en_curso | — | **sí** |  | **sí** |
| 369 | N9.1 | Análisis UX y de diseño pantalla por pantalla: la primera versión (12-dic) fue INCOMPLETA (no se abrieron las 105 capturas del usuario ni las webs online, guías solo por resumen de búsqueda, no cubría estilos ni parámetros, faltaban partes de nuestra web). Se rehace con N9.14-N9.16 | en_curso | — | **sí** |  | después |
| 370 | N9.14 | Revisar una a una las 105 capturas del usuario (docs/referencias: AllMusic 17, AOTY 34, RYM 54) y las capturas de Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard y ListenBrainz: por cada una, qué pantalla es, funciones, estilo (tipografía, color, tamaños, espacios) y parámetros, y la pantalla nuestra equivalente | en_curso | N9.1 | no |  | después |
| 371 | N9.15 | Capturar y medir TODAS las partes de nuestra web (sugerencias del buscador, vistas lista y tabla, ficha completa con reseñas y parecidos, discografía del artista, Mi música con discos, leyenda, pie, oscuro, inglés, página de sello, suscripción) con estilos medidos (tipografía, colores, tamaños, espacios) | en_curso | N9.14 | no |  | después |
| 372 | N9.31 | Ficha: artistas parecidos (ListenBrainz, API gratuita que ya usamos para fama), con su fuente | en_curso | N9.29 | **sí** |  | después |
| 373 | N9.32 | Ficha: marca «solo edición impresa» en reseñas cuando la fuente (AnyDecentMusic) la indica | en_curso | N9.31 | no |  | después |
| 374 | N9.81-B-I4 | Punto de control de la caché cada 100 consultas e hilos por servidor distinto en la búsqueda inversa (hoy bucle secuencial). | pendiente | — | **sí** |  | después |
| 375 | N9.81-B-I6 | Medir una ejecución real (tiempo, consultas, aciertos por revista) y apuntarlo en estado_fuentes.json para que validar lo lea. | pendiente | — | **sí** |  | después |
| 376 | N9.81-E7 | Medir trafilatura con 20 reseñas reales (de criticas_wikipedia y de la búsqueda inversa) frente a selectores. | pendiente | — | **sí** |  | después |
| 377 | N9.81-B-C2 | Prueba de plantilla mal formada ({{Album ratings sin cerrar, <ref> sin cierre): _balanceado devuelve el final del texto sin avisar. | pendiente | — | **sí** |  | después |
| 378 | N9.81-B-C4 | Medir los discos conocidos con artículo en Wikipedia que no entran por la lista del año (título distinto) y dar la cifra en docs/validacion.md. | pendiente | — | **sí** |  | después |
| 379 | N9.81-B-I5 | Mínimo de longitud o de palabras del título en coincide y comprobación de la fecha de la reseña (± 120 días del disco) para evitar falsos positivos con títulos de una palabra. | pendiente | — | **sí** |  | después |
| 380 | N9.103-3.4 | Fusión de reseñas por (disco, medio) con prioridad por completitud. | pendiente | N9.103-3.3 | no |  | después |
| 381 | N9.103-3.5 | Tablas resena, consulta_inversa y agregada en el almacén con doble escritura; corregir contrato de criticas. | pendiente | N9.102-P4 | no |  | después |
| 382 | N9.103-3.6 | Sacar de criticas la referencia de Wikipedia y el camino «uno a uno». | pendiente | — | **sí** |  | después |
| 383 | N9.103-3.7 | Búsqueda inversa por déficit (< 3 reseñas) aceptando solo reseñas. | pendiente | N9.103-3.1 | no |  | después |
| 384 | N9.103-3.8 | Prueba sin red de qué medio ganaría cuántos de los 7.277 discos sin reseña. | pendiente | — | **sí** |  | después |
| 385 | N9.103-3.9 | Lectores de Pitchfork, Consequence, Clash, Sputnikmusic y NME si 3.8 los justifica (respetando robots y bloqueos). | pendiente | N9.103-3.8 | no |  | después |
| 386 | N9.103-3.10 | Prueba de 3 fichas de Metacritic con Navegador; parar si hay desafío. | pendiente | — | **sí** |  | después |
| 387 | N9.103-3.12 | Anular N9.102-2.10 (los 918 agregadores no existen: son 15). | pendiente | — | **sí** |  | después |
| 388 | N9.103-3.13 | Ponderación por medio y nota agregada solo con ≥ 3 notas de medios distintos. | pendiente | N9.103-3.2 | no |  | después |
| 389 | N9.103-3.14 | Recomprobar enlaces y refrescar Wikipedia más allá de 240 días. | pendiente | — | **sí** |  | después |
| 390 | N9.414 | criticas (Wikipedia): caché negativa de artículos inexistentes, reintento o aviso de los lotes con `maxlag` y lote de 50 títulos. | pendiente | — | **sí** |  | después |
| 391 | N9.415 | Muestra revisada de la búsqueda inversa: `data/revision_busqueda_inversa.csv` con 50 aciertos (y 100 casos para `categories/excerpt`) y comprobación semanal en validar (cierra N9.81-B-I5). | pendiente | N9.321 | no |  | después |
| 392 | N9.417 | Reseñas desde los enlaces «review» de MusicBrainz: contarlos y convertirlos en reseñas (primero medir cuántos release-groups los tienen). | pendiente | N9.321 | no |  | después |
| 393 | N9.418 | Registro de lectores de medios por nombre en `medios.yaml` (jsonld, wp_rest, sitemap, selectores): una revista nueva se añade solo con yaml. | pendiente | N9.321 | no |  | después |
| 394 | N9.419 | Búsqueda inversa por rango de años (`desde_año/hasta_año`), cola de histórico separada de las novedades y `version_reglas` en la caché de búsqueda (un cambio de regla invalida solo lo afectado). | pendiente | N9.321 | no |  | después |
| 395 | N9.420 | Medidas opcionales de reseñas: un único SPARQL de P444 (valoraciones de Wikidata) en álbumes y recuento en arquitectura.md; y NLI `-c` sobre 50-100 coincidencias revisadas con precisión y recall en `data/revision_busqueda_inversa.csv` (módulo opcional, después de es_resena). | pendiente | N9.321 | no |  | después |
| 396 | N9.421 | Módulo `agregados.py` genérico (sello, artista, familia) que reutiliza `nota_agregada` y `cobertura_resenas`, con su contrato en `contratos.yaml`; para la futura lista de sellos. | pendiente | N9.325 | no |  | después |
| 397 | N9.81-C-T-A2 | Llamar a `parecidos_artistas` desde `main()` (o fase propia) con su tope `maximo: 9000`. | pendiente | — | **sí** |  | después |
| 398 | N9.81-C-T-A6 | Usar `Navegador` (o un envoltorio común) también para ListenBrainz y Deezer-fama: robots.txt, bloqueo→parar, X-RateLimit-Reset-In. | pendiente | — | **sí** |  | después |
| 399 | N9.81-C-T-A7 | Que un bloqueo deje la fase en estado «aviso/fallida» en `estado_pipeline.json` y en `docs/estado.md`. | pendiente | — | **sí** |  | después |
| 400 | N9.81-C-T-A1 | Escalonar la recarga forzada por `wd_visto`: limitarla a ≈ 1.000 fichas por ejecución (los de más discos primero), sin bloquear la discografía ni la popularidad. | pendiente | — | **sí** |  | después |
| 401 | N9.81-C-T-A3 | Guardar fallos de ficha (`origen: {}` + `fecha` de intento) con reintento a 30 días. | pendiente | — | **sí** |  | después |
| 402 | N9.81-C-T-A11 | Prueba de `artistas.main()` con red simulada (nominal, bloqueo, 429, corte a mitad, reanudación). | pendiente | — | **sí** |  | después |
| 403 | N9.81-C-T-A8 | Paginar release-groups (`offset`) cuando haya ≥ 100 y medir cuántos artistas se truncan. | pendiente | — | **sí** |  | después |
| 404 | N9.81-C-T-A10 | Ejecutar ListenBrainz, Deezer y MusicBrainz en paralelo (3 hilos, uno por host). | pendiente | N9.81-C-T-A6 | no |  | después |
| 405 | N9.103-5.2 | Que la carga produzca parecidos_artistas.json, artistas_indice.json y bio_artistas.json en datos y validar falle si faltan. | pendiente | — | **sí** |  | después |
| 406 | N9.103-5.3 | Una sola petición de ficha de MusicBrainz para recoger y artistas (con artist-rels): hoy ~8.118 peticiones y 2,5 h evitables. | pendiente | — | **sí** |  | después |
| 407 | N9.103-5.4 | Tablas de artista, campo con procedencia, discografía, fama, parecido y trabajo en el almacén, con doble escritura. | pendiente | N9.102-P4 | no |  | después |
| 408 | N9.103-5.5 | Caducidad y fallo por campo y por trabajo, y reparto de fechas (hoy ~8.100 peticiones caducan entre el 28-ene y el 6-feb). | pendiente | — | **sí** |  | después |
| 409 | N9.103-5.6 | Identidad: todos los artistas del disco, método y confianza, y separar colaboraciones (758). | pendiente | — | **sí** |  | después |
| 410 | N9.103-5.7 | Discografía completa: todos los tipos, repaginar los 62 cortados a 100 y marcar truncada. | pendiente | — | **sí** |  | después |
| 411 | N9.103-5.8 | Wikidata como fuente de campos de artista (inicio, fin, país, miembros, imagen) y acuerdo con MusicBrainz. | pendiente | — | **sí** |  | después |
| 412 | N9.103-5.9 | Decidir TheAudioDB: medir acierto y guardar biografía, país y año como segunda opinión, o quitarlo. | pendiente | — | **sí** |  | después |
| 413 | N9.103-5.10 | Resolver los 2.920 nombres sin MBID con búsqueda por nombre, umbral y revisión de muestra. | pendiente | — | **sí** |  | después |
| 414 | N9.103-5.11 | Popularidad con fecha y distinción «sin dato» / «no preguntado»; fama de Deezer por artista. | pendiente | — | **sí** |  | después |
| 415 | N9.103-5.12 | Medidas por trabajo (peticiones, segundos, caché, errores) en metrica y docs/estado.md. | pendiente | — | **sí** |  | después |
| 416 | N9.103-5.13 | Exportar los artistas desde el almacén y borrar los 7 JSON y el código muerto. | pendiente | N9.103-5.4 | no |  | después |
| 417 | N9.103-5.14 | Comprobación de calidad por campo en validar (cobertura, caducado, discrepancia). | pendiente | — | **sí** |  | después |
| 418 | N9.128 | MusicBrainz tarda unos 23 s por llamada con 8 hilos en la carga (4.763 consultas en 5 h: 0,33/s frente al 1/s permitido). Medir dónde se pierde (esperas, 503, reintentos, hilos que se bloquean entre sí en el límite por servidor) y subir el ritmo sin pasar de 1/s. | pendiente | — | **sí** |  | después |
| 419 | N9.412 | Lector del volcado mensual de Discogs (artists.xml.gz, CC0) en streaming, unido por id de Discogs del volcado MB, para `profile` y miembros de artistas sin Wikipedia. | pendiente | N9.312 | no |  | después |
| 420 | N9.430 | artistas: la discografía y la ficha guardadas se leen sin edad (no depender de la caché HTTP de 20 h para reanudar) y los topes de primera carga (`biografia.maximo` 2.000 → 15.000 y `resolver_nombres.maximo` 300) pasan a presupuesto por minutos. | pendiente | N9.313 | no |  | después |
| 421 | N9.431 | artistas: relleno de los que no estén en el volcado con `release-group?artist=…&type=album|ep` (menos páginas que el recorrido completo) y, si el volcado se retrasa, 3-4 hilos solo para ese relleno (≤1/s por el cubo de fichas). | pendiente | N9.312 | no |  | después |
| 422 | N9.433 | Normalizar guiones Unicode (U+2010, U+2011, U+2013) y espacios raros en `util.clave_nombre` para no duplicar artistas («Adam Majdecki‐Janicki»); comprobar que es la causa de los ejemplos que bajan `fama_cobertura`. | pendiente | — | **sí** |  | después |
| 423 | N9.81 | Revisión completa de los procesos de datos: workflows (semanal, universo, publicar, publicar-rama), fases (recoger → … → auditoría), servicios externos (MusicBrainz, Deezer, Discogs, Wikidata, ListenBrainz, Last.fm, iTunes, TheAudioDB, Cover Art Archive, revistas), ventana de fechas y rangos, caché y tiempos reales por fase; buscar qué se repite sin necesidad (una carga completa de 5 h con 21.839 consultas a MusicBrainz) y rediseñar para que un cambio de código o de formato de datos se regenere en minutos con la fase web sin repasar todas las fuentes | en_curso | — | **sí** |  | después |
| 424 | N9.82 | Ficha de artista: análisis completo, elemento a elemento y a bajo nivel, frente a AllMusic, AOTY, RYM, New Music Tracker y Metacritic (capturas del usuario en docs/referencias y webs en vivo) y a los estándares (WCAG 2.2, APG, NN/g, Baymard, Core Web Vitals): funcional, visual, datos, estados, accesibilidad, rendimiento, navegación, i18n | pendiente | N9.81 | no |  | después |
| 425 | N9.83 | Cierre real de listado, ficha del álbum, rendimiento, paginación y navegación: repasar cada tarea abierta (N9.71–N9.80, N9.62, N9.22, N9.24, N9.53…), dejar lista de gaps con motivo y cerrar solo lo que esté en main, con Pruebas en verde y comprobado en la web publicada | pendiente | — | **sí** |  | después |
| 426 | N9.76 | Pintar listas por trozos y content-visibility: ninguna tarea larga de más de 100 ms al abrir ficha, artista o cambiar filtro | en_curso | N9.71 | **sí** |  | después |
| 427 | N0.25 | Errores reales de las cargas largas (registros del 8 y 10-dic, no solo «success»): (1) 18 lotes de ListenBrainz cortados (Errno 104) sin reintento, ~1.800 artistas sin fama/popularidad; (2) whiskeyriff (antes 52 items), glide y blabbermouth devuelven 0 con la web respondiendo 200; (3) pastemagazine con desafío Cloudflare (no se salta) y heavyharmonies prohibido por robots; (4) el paso «Validación automática» termina con exit 1 y marca error en la ejecución aunque el trabajo siga; (5) en la reanudación diaria falla la previa de index.html (3 comprobaciones web) | en_curso | — | **sí** |  | después |
| 428 | N3.4 | 262 discos sin portada: buscar en Deezer, iTunes y Cover Art Archive (solo fuentes ya permitidas) | pendiente | N0.20 | no | 11-dic medido: 700 discos sin portada (435 de 2026, 197 de 2025, 68 de 2027). Los 68 de 2027 y otros 38 con id de Deezer son próximos que Deezer aún no tiene con portada (cover null); TheAudioDB y fanart.tv descartados (2 de 40). Quedan ~600 sin vía abierta salvo la portada de la propia reseña (decisión del usuario, N3.3) y 31 con Bandcamp (og:image) | **sí** |
| 429 | N3.3 | Copiar a `site/img` las ~237 portadas que aún vienen de fuera | en_curso | — | **sí** |  | **sí** |
| 430 | N3.5 | Miniaturas WebP de 2 tamaños (160 y 600 px) en vez de JPEG original | pendiente | N3.3 | no | necesita imágenes más grandes que las de 250 px | después |
| 431 | N9.16 | Leer ENTERAS las guías citadas (NN/g, Baymard, W3C WCAG 2.2 y APG, Apple HIG, Material 3) y extraer reglas concretas con su enlace; quitar o marcar lo no leído | en_curso | N9.15 | no |  | después |
| 432 | N9.17 | Ampliar el análisis con lo de N9.14-N9.16 (por pantalla, empezando por la ficha de disco: funciones, estilos, parámetros), reabrir o confirmar cada cambio ya hecho (N9.2-N9.11), definir las tareas nuevas y ENSEÑAR el análisis al usuario antes de implementar más | en_curso | N9.16 | no |  | después |
| 433 | N9.13 | Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información | pendiente | N9.12 | **sí** |  | después |
| 434 | N9.23 | Convertir en DECISIÓN cada idea de las 120 capturas (columna «Lo nuestro» de docs/web.md): por pantalla y empezando por la ficha de disco, marcar «ya lo tenemos», «adoptar», «descartar» (con el motivo) o «a comprobar»; hoy las ideas están anotadas pero sin decidir | en_curso | N9.17 | no |  | después |
| 435 | N9.53 | Análisis completo, elemento a elemento, de CADA pantalla frente a lo que aplique de AllMusic, AOTY, RYM, New Music Tracker y estándares: listado primero, luego ficha, artista y el resto; cada hueco con decisión, tarea y validación (mensajes 256 y 257) | en_curso | N9.23 | no |  | después |
| 436 | N9.24 | Medir contraste (WCAG 1.4.3 y 1.4.11) y foco de teclado visible (2.4.7, 2.4.11) en las 12 pantallas medidas, claro y oscuro | en_curso | N9.17 | no |  | después |
| 437 | N9.30 | Ficha: nota de usuarios (Discogs y/o MusicBrainz, APIs gratuitas con las claves que ya tenemos) con «según N valoraciones», aparte de la de críticos | en_curso | N9.29 | **sí** |  | después |
| 438 | N9.40 | Artista: biografía (Wikipedia) y «Appears on»/colaboraciones: medir antes si hay un camino fiable | en_curso | N9.39 | **sí** |  | después |
| 439 | N9.43 | Comprobación para el usuario: cada cambio que se dice hecho tiene en docs/verificacion.md qué abrir, qué ver, la prueba que lo comprueba y si ya está publicado en main y en la web (comprobado contra la web en vivo, no contra mi rama) | en_curso | N9.42 | **sí** |  | después |
| 440 | N9.44 | Huecos de ficha y artista frente a las referencias (docs/web.md §G): comparar lado a lado con capturas, revisar escritorio de la ficha y cerrar cada hueco | en_curso | N9.43 | no |  | después |
| 441 | N9.88 | Artista, solo web: aplicar las tareas A1–A16 de docs/web.md «Detalle de artista: análisis completo» (el foco cae en BODY al filtrar; artista inexistente muestra el mensaje de filtros; nombre duplicado y sin h1; discos nuestros dos veces; Bandcamp existe y no se muestra; contraste a confirmar con axe). Las B1–B5 dependen de datos o generador | en_curso | N9.82 | no |  | después |
| 442 | N9.92 | Artistas sin ficha: el 26,3 % de los discos (3.426 de 13.013) no tienen artista de MusicBrainz porque su disco no se encontró, aunque el artista sí se conoce por otro disco (Pretenders: «Outlaw» no sale, «Alone» sí). Ya vinculados por nombre único desde los discos que sí se encontraron (994 recuperables medidos); falta una carga real y, después, atacar los 2.400 restantes (búsqueda por artista, volcado MusicBrainz N9.85) | en_curso | N9.81 | no |  | después |
| 443 | N9.81-D-D.2.1 | Revistas: copiar_ext debe parar ante bloqueo (403/429/503 detiene ese host), respetar robots.txt (pasar por scraper/http.py) y no apuntar fallos de red como «sin». | en_curso | — | **sí** |  | después |
| 444 | N9.81-D-D.1.2 | Protección «cero datos»: informe, portadas, web y referencias salen con error claro si discos.json no existe o tiene 0 discos (y web si cae más de un 30 % respecto al historial). | pendiente | — | **sí** |  | después |
| 445 | N9.81-D-D.1.3 | Escritura atómica (.tmp + os.replace) de los ficheros de salida de informe, web, referencias, validar y auditoria con la función común http.guardar_json / un guardar_texto. | pendiente | — | **sí** |  | después |
| 446 | N9.81-D-D.2.2 | Escritura atómica y comprobación de imagen en portadas (.tmp + os.replace, abrir con Pillow antes de guardar) y puntos de control de portadas_sin.json / portadas_ext_sin.json cada 50 portadas. | en_curso | — | **sí** |  | después |
| 447 | N9.81-D-D.3.6 | Avisos en lugar de silencio: fallo si faltan artistas.json, popularidad.json, fama_artistas.json o los marcadores de index.html (salvo modo --previa). | pendiente | N9.81-D-D.1.2 | no |  | después |
| 448 | N9.81-D-D.4.1 | Referencias: exigir un mínimo de elementos y capturar errores de red (si lee < N, estado «aviso»; ConnectionError → «error» sin tumbar la fase). | pendiente | — | **sí** |  | después |
| 449 | N9.81-D-D.1.4 | Textos fijos del informe a datos: ventana (5 meses) desde config.yaml, estado de Album of the Year desde estado_fuentes y eliminar el aviso obsoleto «primera carga». | pendiente | — | **sí** |  | después |
| 450 | N9.81-D-D.2.3 | Reducir las portadas CAA >100 KB con reducir() y guardar WebP opcional; medir MB de site/img/caa antes y después (esperable -20 % de 46 MB). | pendiente | N9.81-D-D.2.2 | no |  | después |
| 451 | N9.81-D-D.2.4 | Primera ejecución de ext controlada: lanzar --fases=portadas una vez y medir tiempo y bloqueos (235 pendientes, ~26 min estimados). | pendiente | N9.81-D-D.2.1 | no |  | después |
| 452 | N9.81-D-D.2.5 | Tiempos por servicio: registrar peticiones reales y espera por host de la fase portadas en el estado del pipeline. | pendiente | — | **sí** |  | después |
| 453 | N9.81-D-D.3.3 | ICS estables: DTSTAMP = actualizado a las 00:00Z en vez de la hora actual. | en_curso | — | **sí** |  | después |
| 454 | N9.81-D-D.3.4 | Escritura atómica por directorio de web: generar en site/.nuevo y renombrar al terminar. | en_curso | N9.81-D-D.1.3 | no |  | después |
| 455 | N9.81-D-D.3.2 | Dejar de guardar en datos lo que se regenera (site/d, site/data/{anio,fichas,artistas}, rss, cal, discos.json): quitarlo de GIT_RUTAS/datos_de_la_rama y generarlo en publicar/pruebas. | pendiente | N9.81-D-D.3.1 | no |  | después |
| 456 | N9.81-D-D.3.5 | Dejar de generar site/data/discos.json (la web ya no lo pide) o convertirlo en fichero de prueba (tests/ y validar lo leen): 5 MB menos por despliegue. | pendiente | N9.81-D-D.3.2 | no |  | después |
| 457 | N9.81-D-D.3.7 | Medir la cobertura de pruebas de web.py (pytest --cov=scraper.web) y completar los casos esquina. | en_curso | — | **sí** |  | después |
| 458 | N9.81-D-D.4.2 | Segunda referencia independiente (ListenBrainz fresh-releases) para reducir la dependencia de Metacritic. | pendiente | N9.81-D-D.4.1 | no |  | después |
| 459 | N9.81-D-D.4.3 | current-year de Metacritic → ventana de fechas de config.yaml (leer también el año anterior hasta mediados de año). | pendiente | — | **sí** |  | después |
| 460 | N9.81-D-D.4.4 | Reglas fijas de referencias (rx_extra, umbral 0,9, [:4] géneros, [:8] etiquetas) a config.yaml. | pendiente | — | **sí** |  | después |
| 461 | N9.102-4.1 | Presupuesto automático de la web (peso, nodos, imágenes) y medida del buscador con un caso con resultados. | en_curso | — | **sí** |  | después |
| 462 | N9.102-4.2 | Hosts de imagen cerrados y portada propia redimensionada (quita ~1 MB de Próximos). | pendiente | — | **sí** |  | después |
| 463 | N9.102-4.4 | primera.json incrustado en el HTML (24 discos, 6 campos). | en_curso | — | **sí** |  | después |
| 464 | N9.102-4.5 | Ficha por disco (d/<id>.json) y reutilizar la portada de la tarjeta. | en_curso | — | **sí** |  | después |
| 465 | N9.102-4.6 | Partir app.js en módulos ES con import() por pantalla. | pendiente | — | **sí** |  | después |
| 466 | N9.102-4.7 | Ventana de tarjetas del listado (quita las lejanas, huecos de altura conocida). | en_curso | — | **sí** |  | después |
| 467 | N9.102-4.8 | Artista con portada y nota por álbum, orden por año y «mejor valorado». | pendiente | — | **sí** |  | después |
| 468 | N9.102-4.10 | CSS por pantalla y borrado de lo que la cobertura confirme muerto. | pendiente | — | **sí** |  | después |
| 469 | N9.102-4.11 | View Transitions entre ficha, artista y lista con respaldo y prefers-reduced-motion. | pendiente | — | **sí** |  | después |
| 470 | N9.102-P5 | artistas, portadas, informe, referencias y auditoría leen y escriben el almacén; artistas se separa en cuatro trabajos con su contrato. | pendiente | N9.102-P4 | no |  | después |
| 471 | N9.102-P12 | Revisar docs/referencias, estado-del-arte y capturas: qué hace falta en la rama; corregir el comentario obsoleto de data/candidatos en config.yaml; revisar mejoras.py y verificacion.py. | pendiente | — | **sí** |  | después |
| 472 | N9.104 | Portadas propias: servir desde nuestro dominio una portada webp pequeña (≈250 px, ≤12 KB) de cada disco de la ventana en lugar de la de Deezer (mediana 688 ms frente a 252 ms medido a 4G emulado); la misma en ficha, parecidos y artista; sin parpadeo al recargar (primera.json en el HTML, N9.102-4.4). | en_curso | — | **sí** |  | después |
| 473 | N9.103-6.2 | Ejecutar copiar_ext con tope de tiempo (hoy nunca se ha ejecutado; 236 discos sin portada). | pendiente | — | **sí** |  | después |
| 474 | N9.103-6.3 | portadas con tope de tiempo real y reanudación; borrar preparar_retina y reducir_existentes (hoy caben ~150 por ejecución). | pendiente | — | **sí** |  | después |
| 475 | N9.103-6.4 | Tabla portada en el almacén con ancho, alto y bytes. | pendiente | N9.102-P4 | no |  | después |
| 476 | N9.103-6.5 | Dejar de guardar portada_alt y portada_grande (12 % del índice). | en_curso | — | **sí** |  | después |
| 477 | N9.103-6.8 | tests/vectores_web.json leído por pytest y por node: Python y JS no se apartan. | pendiente | — | **sí** |  | después |
| 478 | N9.103-6.9 | Sacar métricas a scraper/metricas.py y partir web.main en exportadores sin globales. | pendiente | — | **sí** |  | después |
| 479 | N9.103-6.10 | Campo esquema en cada JSON, manifiesto.json y presupuesto de bytes por tipo de fichero. | pendiente | — | **sí** |  | después |
| 480 | N9.103-6.11 | RSS reducido (todo, familias y subgéneros grandes) con atom:link self. | pendiente | — | **sí** |  | después |
| 481 | N9.103-6.12 | Informe de 4 secciones desde el almacén con un apartado de cambios desde la semana pasada. | pendiente | N9.102-P4 | no |  | después |
| 482 | N9.103-6.13 | Leer Metacritic y ListenBrainz con caché de MusicBrainz en el almacén. | pendiente | — | **sí** |  | después |
| 483 | N9.106-C1 | Medir LCP, CLS e INP en Chromium y WebKit (iPhone) con CPU ×4; no cambia nada. | pendiente | — | **sí** |  | después |
| 484 | N9.106-C2 | Medir el TTFB del HTML publicado y decidir con el dato si compensa Cloudflare Pages. | pendiente | — | **sí** |  | después |
| 485 | N9.106-C3 | web.py pinta las 24 primeras tarjetas como HTML estático (≤150 KB, visible sin JS). | pendiente | — | **sí** |  | después |
| 486 | N9.106-C4 | Portadas propias en WebP (tamaño medio ≤70 % del JPEG). | pendiente | — | **sí** |  | después |
| 487 | N9.106-C5 | Color dominante por disco como marcador mientras carga la portada. | pendiente | — | **sí** |  | después |
| 488 | N9.106-C6 | Service worker: portadas propias «caché primero» con tope de 400. | pendiente | — | **sí** |  | después |
| 489 | N9.106-C7 | content-visibility con alturas medidas y «cargar más semanas» antes de W7; W7 solo si INP >200 ms. | pendiente | — | **sí** |  | después |
| 490 | N9.106-C9 | Prueba de User-Agent con contacto genérico y de 1 petición/s en los lectores. | pendiente | — | **sí** |  | después |
| 491 | N9.106-C10 | .ics con REFRESH-INTERVAL, X-PUBLISHED-TTL, LAST-MODIFIED y SEQUENCE, y .ics por artista con próximo disco. | pendiente | — | **sí** |  | después |
| 492 | N9.106-C11 | «Novedades de tus artistas desde tu última visita» e importar la lista de artistas desde texto. | pendiente | — | **sí** |  | después |
| 493 | N9.106-C12 | «Parecidos» con datos propios y motivo visible; ordenar por oyentes de ListenBrainz solo si la licencia lo permite (tras C8). | pendiente | — | **sí** |  | después |
| 494 | N9.109 | Con los datos nuevos del 14-dic (1.266 discos en la primera pantalla) fallan tres presupuestos web en Pruebas: carga ligera (4.195 elementos al abrir; tope 4.000), peso de la carga de la portada (2.070 KB en 26 peticiones; tope 24 peticiones) y reseñas con «hace N» (N9.28). Los datos crecen y la web no escala: reducir nodos al abrir (N9.102-4.7: ventana/virtualización o content-visibility medida, N9.106-C7) y peticiones de la primera pantalla. | pendiente | — | **sí** |  | después |
| 495 | N9.110 | Diseño modular (mensaje 360): site/app.js (2.521 líneas) y scraper/web.py (1.155) son monolitos que impiden trabajar en paralelo (agentes y cambios se pisan). Dividir app.js en módulos ES (arranque/carga, listado y tarjetas, ficha, artista, portadas, buscador/filtros, ajustes) y web.py en módulos por salida (índice, fichas, artistas, previa), con un fichero por responsabilidad y sin cambiar el comportamiento. Hacerlo DESPUÉS de unir los dos agentes en curso (N9.73-N9.77/N9.80) para no chocar. | pendiente | — | **sí** |  | después |
| 496 | N9.111 | Scroll rápido en móvil (mensaje 362): el listado y las portadas tardan en pintarse; medir con fluidez.cjs (scroll_rapido) en el perfil móvil 412 px DPR 2,6 sobre la web publicada y mejorar el cargador de portadas (banda, prioridad, decodificación, tamaños) hasta que la cobertura tras el scroll rápido supere el objetivo, sin relajar presupuestos. | pendiente | — | **sí** |  | después |
| 497 | N9.112 | Tamaños en móvil (mensaje 362): álbumes similares de la ficha (tarde, lentos, pequeños), foto redonda del artista, discografía del artista y «Más de este artista» salen demasiado pequeños; fijar tamaños medidos a 412 px × DPR 2,6 con capturas antes y después y que sus portadas no tarden (prioridad, precarga) al abrir la ficha o el artista. | pendiente | — | **sí** |  | después |
| 498 | N9.113 | Parpadeo y navegación poco fluida (mensaje 362): eliminar destellos al abrir/cerrar ficha y artista, al volver atrás y al cambiar filtro; navegación suave (transiciones, conservar scroll y lo ya pintado); medir con fluidez.cjs (destellos, imágenes recreadas, saltos) en móvil sobre la web publicada. | pendiente | — | **sí** |  | después |
| 499 | N9.114 | Imágenes en blanco tras scroll rápido (revisión pantalla a pantalla 20-dic): hasta 12 en móvil y 18 en escritorio siguen sin pintar de 0,3 a 3 s después de parar. Precargar con margen en la dirección del scroll y poner marcador (color o miniatura borrosa) en vez de hueco blanco. | pendiente | — | **sí** |  | después |
| 500 | N9.115 | Interacciones lentas en móvil con CPU ×4: «Todas» 1,4 s, Lo mejor 1,1 s, abrir ficha 2,0 s, abrir artista 2,65 s, cambiar idioma 1,3-1,5 s. Esqueleto inmediato de ficha y artista, pintar las primeras 8-12 tarjetas y diferir el resto, no reconstruir todo el DOM al cambiar de idioma. | pendiente | — | **sí** |  | después |
| 501 | N9.116 | «Destacados» se queda puesto al elegir un rango o cambiar de pestaña (?dest=1 persiste) y deja Próximos casi vacío. Elegir un rango quita Destacados o es un interruptor separado; las pestañas no heredan filtros que no les aplican. | pendiente | — | **sí** |  | después |
| 502 | N9.117 | Artista, discografía: el año sale cortado («026») porque la miniatura lo tapa y los lanzamientos antiguos llevan un disco gris vacío. Columna de año de ancho fijo y, sin portada, ocultar la miniatura y compactar la fila. | pendiente | — | **sí** |  | después |
| 503 | N9.118 | «Hoy» desactualizado: el calendario marca el 14-dic y los datos dicen «actualizado el 14 dic» (hoy 20). Comprobar si es la fecha de los datos o una caché, avisar de la antigüedad de los datos si pasa de N días y lanzar una carga incremental. | pendiente | — | **sí** |  | después |
| 504 | N9.119 | Miniaturas pequeñas, borrosas o sobredimensionadas: Lo mejor 64 px, lista 56 px mostrados con 400 descargados, calendario 49 px, ficha 400 px estirada a 1071 px físicos, orden por nota 189 px. Generar 3 tamaños (120/240/480) con srcset y ficha ≥ 800 px; la etiqueta DIRECTO no debe pisar el título en lista. | pendiente | — | **sí** |  | después |
| 505 | N9.120 | Portadas externas (Deezer, 250 px) tardan más de 1 s en Mi música, parecidos y artista. Espejarlas en img/p o mostrar marcador mientras llegan. | pendiente | — | **sí** |  | después |
| 506 | N9.121 | Tabla en móvil: artista y disco cortados con «…» y la columna Nota casi siempre vacía. Fila de dos líneas (título + artista) y ocultar Nota si no hay. | pendiente | — | **sí** |  | después |
| 507 | N9.122 | Zonas de toque menores de 44 px: pestañas de familia 41 px, chips de rango 34 px, buscador 42 px, 59 de 73 en el panel de Filtros; separación ≥ 8 px. | pendiente | — | **sí** |  | después |
| 508 | N9.123 | Cabecera de lista que se parte («RESULTADOS Ordenar … 17.188 / DISCOS»), enlaces del artista y placeholder del buscador cortados, contraste de pestañas inactivas 3,46 (<4,5), Lo mejor en escritorio con la nota muy lejos del título, selector de fecha en inglés. | pendiente | — | **sí** |  | después |
| 509 | N9.124 | «Todas» tarda unos 5,7 s en mostrar la lista (medido 20-dic con red 4G): es espera de red de los datos por años (cargarAnios en 06-busqueda-datos.js), no CPU. Pedir menos datos al primer toque, precargar los años en un hueco o paginar por trozos; que el esqueleto no sea la única señal. | pendiente | — | **sí** |  | después |
| 510 | N9.125 | Python y JS no calculan lo mismo (hallado por tests/vectores_web.json, 20-dic): claveEtiqueta no quita calificadores («Abbey Road (Deluxe Edition)»), nota1 redondea los empates hacia arriba y Python al par, notaDe no entiende «85%» ni «B+» ni comprueba la escala («9/9», «11/10») y con dos notas toma la primera en vez de la media, y la nota ponderada del JS parte de la nota ya redondeada. Decidir la regla correcta en cada caso y alinear el lado equivocado. | pendiente | — | **sí** |  | después |
| 511 | N9.127 | Salto de diseño en la página de un artista (Foo Fighters: CLS 0,32 en móvil y 0,27 en escritorio, unos 22 px cuando llega la ficha; The Beatles 0,004). Puede ser un artefacto de la prueba (imágenes externas bloqueadas) o real: comprobar con las imágenes cargadas y arreglar reservando el espacio. | pendiente | — | **sí** |  | después |
| 512 | N9.130 | [20-dic: el esqueleto del artista del agente (MutationObserver sobre aria-busy en 05-artista.js) dejó rojas las pruebas de web A, B, C y fluidez con TimeoutError y falló test_vectores_web; se revirtió. Rehacerlo sin sustituir #contenido durante la carga inicial, y con su prueba cls_artista.cjs.] Al entrar en la página de un artista desde otra vista la cabecera se encoge de ~167 a ~117 px en móvil (de 149 a 117 en escritorio) a los 10 ms de pulsar, porque pintarSecciones, pintarFamilias y pintarRapidos quitan los filtros: CLS 0,06 en móvil y 0,083 en escritorio, con el esqueleto del artista ya puesto. Reservar o suavizar esa altura (misma altura de cabecera en las dos vistas o transición) sin romper los límites de cabecera de web.mjs. | pendiente | — | **sí** |  | después |
| 513 | N9.328 | Web: WebKit y web-vitals en fluidez.cjs (se mide solo Chromium y el usuario usa iPhone), tarjeta a 480 px con sizes exacto y comprobador naturalWidth frente a clientWidth·dpr (8 borrosas, 41 sobredimensionadas), tope de 6-8 peticiones de portada visibles primero, altura reservada de la cabecera de artista (une N9.130). | en_curso | — | **sí** |  | después |
| 514 | N9.434 | `web.mjs` en tres partes dentro de `semanal.yml` con `tests/e2e/web_paralelo.sh` (de 8 a 3-4 min; margen contra el límite de 340 min). | pendiente | N9.303 | no |  | después |
| 515 | N9.435 | `scripts/comprobar_salidas.sh`: receta de 2 minutos para comprobar las fases de salida sobre los datos reales (worktree de `datos`, informe, web, validar --puerta, auditoría, fluidez) sin lanzar la Action. | pendiente | N9.308 | no |  | después |
| 516 | N9.436 | Presupuesto `anio/<año>.json` (78 % de 4 MB): alarma temprana (aviso al 70 %, fallo al 90 %) y que durante la carga sea aviso, no `SystemExit`; el fallo queda para la puerta. | pendiente | — | **sí** |  | después |
| 517 | N9.437 | Quitar `site/img/caa` del paquete de Pages cuando todos los discos tengan copia propia (−206 MB) y valorar imágenes fuera de git (Release de GitHub, ≤2 GiB por fichero, o `tar.zst` en caché) si se mantiene `-1000`. | pendiente | N9.308 | no |  | después |
| 518 | N9.439 | `web.anio_particion: semestre`: partir `anio/<año>.json` por mitad de año si pasa del 70 % del presupuesto; probar añadir 2024 en una ejecución parcial (`--fechas`) midiendo MB y minutos. | pendiente | N9.324 | no |  | después |
| 519 | N9.440 | Buscador con 90.000 discos: prueba sintética de 90.000 entradas (tiempo de consulta con CPU ×4) y, si pasa de límite, índice por año o por trozos (Pagefind o MiniSearch por año). Hoy no se adopta nada. | pendiente | N9.327 | no |  | después |
| 520 | N9.442 | Prueba AVIF frente a webp con 50 portadas (tamaño y SSIM) para la variante grande; adoptar solo si pesa menos del 70 %. | pendiente | — | **sí** |  | después |
| 521 | N9.444 | Comprobar bfcache con Chrome real (navegar atrás/adelante) y registrar el resultado y la fecha como dato. | pendiente | — | **sí** |  | después |
| 522 | N9.445 | Medir cuántas portadas propias faltan hoy y cuántas ejecuciones necesita `portadas` con el tope actual (3.400 discos ≈ 7 ejecuciones de 500, o 1 con los topes nuevos); el número entra en `docs/estado.md`. | pendiente | N9.308 | no |  | después |
| 523 | N9.467 | Imágenes lentas: la web pedía la miniatura de 200 px (-200.webp) de cada portada propia aunque aún no existe (404 + segunda petición). El índice lleva ahora `variantes_propias` (solo true si ≥95 % de las copias propias tienen su variante en disco) y la web solo pide la miniatura si es true. Quedan ~5.500 portadas sin copia propia (remotas): las genera la fase portadas de la carga. | en_curso | — | **sí** |  | después |
| 524 | N9.468 | Estado del arte de UX completo por pantalla: 5 análisis independientes (apps móviles de música gratis y de pago; webs de reseñas y descubrimiento; patrones por pantalla; técnico: frameworks, librerías, rendimiento; accesibilidad y navegación) y un cruce que los reconcilia en una sección nueva de docs/web.md con decisiones y tareas. Sin saltar bloqueos ni captchas. | en_curso | — | **sí** |  | después |
| 525 | N9.469 | Alarma de tamaño de site/: ya existía (N9.308, `tamano_sitio` en validar, 422 MB = 42 % de 1 GB); se bajan los umbrales a aviso 70 % y fallo 90 % (data/config.yaml). Estimación: ~5.500 portadas propias pendientes × ~20 KB más variantes de 200 px suman unos 110–150 MB (sin medir), es decir, 53–57 % del tope. Sin comprobar en la web publicada. | en_curso | N9.468 | no |  | después |
| 526 | N9.472 | SEO y compartir: sitemap.xml, robots.txt, canonical y og:image en a/ y d/, JSON-LD MusicAlbum solo con datos visibles. Origen: N9.468 (docs/web.md, estado del arte de UX). | pendiente | N9.468 | no |  | después |
| 527 | N9.473 | Tema Auto/Claro/Oscuro con interruptor, color-scheme y dos theme-color; letras secundarias a 13 px y controles menores de 24 px. Origen: N9.468 (docs/web.md, estado del arte de UX). | pendiente | N9.468 | no |  | después |
| 528 | N9.474 | Filtros y navegación: chips combinables que se recuerdan, vista y orden como chips visibles, contador «Mostrando N de M», Géneros visible, cabecera más baja, esqueleto inicial y pantalla de error con Reintentar. Origen: N9.468 (docs/web.md, estado del arte de UX). | pendiente | N9.468 | no |  | después |
| 529 | N9.79 | Apuntar no lanza workflows: pruebas.yml ignora los envíos que solo tocan docs, peticiones o tareas; la regla y el modo de no olvidar nada entre sesiones quedan en CLAUDE.md (punto 11) | en_curso | — | **sí** |  | después |
| 530 | N0.14 | Revisar la excepción de resenas_por_mes (indiepop y punk/garage de dic-2025) tras la próxima recogida semanal: quitarla si el mes supera el umbral | pendiente | N0.20 | no | 11-dic medido tras el relleno: punkgarage 2025-12 ya cumple y se quitó su excepción; quedan indiepop 2025-12 (10,7 % frente a 32 % de media) y synthdark 2025-01 (6,9 % frente a 23 %): faltan fuentes de reseñas de esos meses (N0.19) | después |
| 531 | N0.7 | Q039/Q069: listas del usuario (yearendlists) tenidas en cuenta, comprobado en la web | pendiente | N0.19 | no | 11-dic: causa medida: yearendlists tiene listas de 2023 y 2024 (el lector lee 156 discos de solo 3 listas), pero el tope de páginas de detalle (400) se agotaba con 2019-2022; subido a 1100. Falta comprobar tras la carga que 2023 y 2024 pasan de 3 listas | **sí** |
| 532 | N4.14 | Mejores canciones del año y agregado de todas las listas anuales | pendiente | — | no | 11-dic, medido: el agregado de listas por año ya existe en «Lo mejor» (discos ordenados por nº de listas + listas completas por medio); lo que falta son las «mejores canciones»: ninguna fuente que leemos las trae (todas las listas son de álbumes). Primero hay que encontrar y probar fuentes de listas de canciones (N0.19) | después |
| 533 | N0.32 | Resto del backlog de mejoras por fase (data/mejoras.yaml, las que siguen «pendiente»: volcados de Discogs, ListenBrainz, Wikidata P444, trafilatura, lista de géneros de MusicBrainz y estilos de Discogs como alias, detección de idioma, validación de esquemas): medir de una en una y adoptar solo lo que supere la medida actual | pendiente | — | **sí** |  | después |
| 534 | N9.89 | Web (línea A): cerrar N9.12, N9.22, N9.62 (ya en código, pruebas X120–X122) con Pruebas en verde y comprobación en la web publicada; N9.13/N9.24/N9.48/N9.49 sin escribir documentos nuevos (resultados en docs/web.md o en data/*.json); subir la versión de caché de sw.js cuando cambie index.html | pendiente | N9.83 | no |  | después |
| 535 | N9.90 | Decisiones del usuario (no actuar sin su respuesta): contacto en el User-Agent (MusicBrainz, ListenBrainz y Wikimedia lo piden); clave de producción de TheAudioDB (la «123» de prueba); API de Wikipedia frente a leer sus páginas (robots) | en_curso | N9.81 | no |  | después |
| 536 | N9.81-A5 | Reloj fiable: cron cada 6 h con comprobación barata ('nada que hacer' en < 1 min) y autorrelanzado (gh workflow run) cuando una ejecución acaba en parcial. | pendiente | N9.81-A4 | no |  | después |
| 537 | N9.81-D-D.5.4 | No repetir el navegador si los datos no cambiaron: hash de site/data/*.json+index.html guardado en data/; las diarias vacías pasan de 8 a ~2 min. | pendiente | — | **sí** |  | después |
| 538 | N9.81-D-D.6.1 | Auditoría: rutas por config.yaml y tolerancia a ficheros ausentes (validacion_web.json ausente = {}). | pendiente | — | **sí** |  | después |
| 539 | N9.81-D-D.7.1-2 | Caché entre ramas: guardar con clave de main o usar un release como almacén para que una completa desde claude/… restaure la última. | pendiente | N9.81-D-D.7.1-1 | no |  | después |
| 540 | N9.81-D-D.7.1-5 | Minutos: ejecutar el navegador solo si cambian los datos y no hacer la «diaria vacía» si no hay estado a medias; ahorro ≈ 7 min × 30 días. | pendiente | N9.81-D-D.5.4 | no |  | después |
| 541 | N9.81-D-D.7.1-8 | Histórico de tiempos por fase en data/historial_fases.json que no pise estado_pipeline.json. | pendiente | — | **sí** |  | después |
| 542 | N9.81-D-D.7.5-1 | pruebas.yml: concurrency group pruebas-${{ github.ref }} con cancel-in-progress: true. | pendiente | — | **sí** |  | después |
| 543 | N9.81-E2 | Contratos de datos: un esquema jsonschema por fichero de salida (candidatos, discos, artistas, lecturas) con campo version_esquema; cada fase valida lo que escribe y falla en origen. Añadir a A.5 el principio 6: 'cada frontera bronce/plata/oro tiene esquema'. | pendiente | N9.81-A11 | no |  | después |
| 544 | N9.81-E3 | Emparejador con rapidfuzz.process.cdist en bloques (primera palabra del artista o título) para el índice local del volcado (A6) y para 'menciones emparejadas' (B.0-3); medir con los 22.268 casos reales. | pendiente | N9.81-A6 | no |  | después |
| 545 | N9.81-A13 | Prototipo de DuckDB como derivado para validar y analizar (no como fuente) y decisión escrita con medidas de consulta. | pendiente | N9.81-A12 | no |  | después |
| 546 | N9.81-A14 | Seguridad de workflows: permisos mínimos por trabajo (quitar pages/id-token de semanal), acciones fijadas por SHA, valores de workflow_run por env en aviso.yml, y limitar Write de Claude a una ruta. Estado: aviso.yml ya pasa el evento por env. | pendiente | — | **sí** |  | después |
| 547 | N9.81-E3b | Informe de falsos negativos de los 7.027 'no encontrado' de MusicBrainz con model2vec (segunda opinión, solo informe, nunca decide). | pendiente | N9.81-A6 | no |  | después |
| 548 | N9.81-E6 | zstd en los ficheros de A1 y medir tamaño y tiempo frente a gzip con la caché real de 349 MB. | pendiente | N9.81-A1 | no |  | después |
| 549 | N9.81-E8 | Feeds de revistas con ETag (Pitchfork feed-album-reviews, Consequence) en data/fuentes.yaml; antes leer su robots.txt y términos (sin comprobar). | pendiente | N9.81-E1 | no |  | después |
| 550 | N9.81-E9 | uv pip compile con sumas de comprobación y ruff en Pruebas (opcional). | pendiente | — | **sí** |  | después |
| 551 | N9.81-E10 | Prueba de dlt 1.33.0 en una sola fuente (p. ej. radar_deezer, 78 % de las páginas, G8 de B): medir si su estado incremental evita releer y dónde guarda su estado. | pendiente | N9.81-A1 | no |  | después |
| 552 | N9.81-E12 | Medida de escala: ejecutar recoger/clasificar/web con 5x los discos (datos sintéticos) y registrar tiempo y memoria; aviso si una fase crece más que lineal. | pendiente | N9.81-A7 | no |  | después |
| 553 | N9.81-D-D.5.3 | Partes del navegador en paralelo en semanal.yml (web_paralelo.sh) y registrar el tiempo de A, B y C. | pendiente | — | **sí** |  | después |
| 554 | N9.81-D-D.5.6 | Dividir validar.py por capas sin cambiar resultados (hay COMPROBACIONES por decorador). | pendiente | — | **sí** |  | después |
| 555 | N9.81-D-D.6.3 | Leer plan_cierre.yaml una sola vez en auditoria. | pendiente | — | **sí** |  | después |
| 556 | N9.81-D-D.7.1-7 | queue: max y/o grupo de concurrencia distinto para la fase web, para que no se cancelen peticiones en espera. | pendiente | — | **sí** |  | después |
| 557 | N9.81-D-D.7.2-1 | universo.yml: cambiar a release-group.tar.xz/JSON, tiempo < 8 min con la misma cobertura. | pendiente | — | **sí** |  | después |
| 558 | N9.81-D-D.7.2-2 | universo.yml: observar la primera ejecución por schedule y registrar la causa de la fallida del 8-dic. | pendiente | — | **sí** |  | después |
| 559 | N9.81-D-D.7.3-3 | publicar.yml: prueba en vivo antes de publicar a todos (despliegue previo) y revertir si falla. | pendiente | — | **sí** |  | después |
| 560 | N9.81-D-D.7.4-1 | publicar-rama.yml: comprobar que no se ejecuta para envíos solo de documentos. | pendiente | — | **sí** |  | después |
| 561 | N9.81-D-D.7.4-2 | publicar-rama.yml: registrar y clasificar la causa de las 20 ejecuciones fallidas. | pendiente | — | **sí** |  | después |
| 562 | N9.81-D-D.7.5-3 | Clasificar los 148 fallos de Pruebas por causa (código, datos de datos, red). | pendiente | — | **sí** |  | después |
| 563 | N9.81-D-D.7.6-2 | aviso.yml: avisar de la diaria solo si no es una ejecución vacía. | pendiente | — | **sí** |  | después |
| 564 | N9.101 | Persistencia real: base de datos (SQLite/DuckDB) como almacén único de la carga; git deja de guardar datos de trabajo. JSON solo como exportación para la web. | pendiente | — | **sí** |  | después |
| 565 | N9.102 | Auditoría y rediseño por fases: para cada fase y para la arquitectura global, qué hace el código, qué se usa de verdad (código muerto, datos sin leer), qué debería hacer y el rediseño propuesto con plan de migración. | en_curso | — | **sí** |  | después |
| 566 | N9.102-2.4 | Contrato en validar: evidencia y motivo obligatorios. | pendiente | — | **sí** |  | después |
| 567 | N9.102-P3 | Mover las cachés (cache/*.json y cache/http) a la tabla cache del almacén. | pendiente | N9.102-P2 | no |  | después |
| 568 | N9.102-P6 | Partir web.py en un paquete exportar/ que lee solo del almacén y escribe en una carpeta de construcción; publicar.yml baja el almacén y construye. | pendiente | N9.102-P4 | no |  | después |
| 569 | N9.102-P7 | pipeline.py solo orquesta; estado en tabla ejecucion; almacen.subir/bajar a Releases con rama almacen de respaldo sustituyen git_guardar y punto de control; semanal.yml restaura y sube el almacén. | pendiente | N9.102-P3, N9.102-P4 | no |  | después |
| 570 | N9.102-P9 | pruebas.yml y publicar-rama.yml usan la base de muestra en lugar de superponer 20.000 ficheros; se quita unir_main del flujo. | pendiente | N9.102-P6, N9.102-P7 | no |  | después |
| 571 | N9.102-P8 | Prueba «cortar en cada fase y reanudar»: 14 fases × 3 puntos con SIGTERM y SIGKILL sobre una base de muestra. | pendiente | N9.102-P7 | no |  | después |
| 572 | N9.102-P10 | Quitar la doble escritura y borrar JSON de datos, ~19.000 ficheros derivados de site/ en datos, unir_main, candidatos_io, probar y ramas.sincronizar; reiniciar datos como rama sin historial. | pendiente | N9.102-P8, N9.102-P9 | no |  | después |
| 573 | N9.102-P11 | Partir validar.py en un paquete validar/ por capa con las comprobaciones como consultas. | pendiente | N9.102-P5 | no |  | después |
| 574 | N9.103 | Segunda auditoría a fondo por fase (7 bloques, línea a línea, con datos reales y requisitos): qué hace cada módulo, qué se usa, qué debería hacer, brechas frente a docs/requisitos.md, rediseño con orden de migración; más una síntesis de arquitectura global. | en_curso | — | **sí** |  | después |
| 575 | N9.103-7.2 | Primera ejecución real de volcados.yml y medida del índice de MusicBrainz. | pendiente | — | **sí** |  | después |
| 576 | N9.103-7.5 | Un solo ejecutar_fase para carga, humo y pruebas; NOVEDADES_CONFIG_EXTRA en vez de reescribir config.yaml. | pendiente | — | **sí** |  | después |
| 577 | N9.103-7.6 | Huella de entradas por fase, contrato de salida que para la carga, intentos con espera y tope. | pendiente | — | **sí** |  | después |
| 578 | N9.103-7.7 | Solapar criticas y busqueda_inversa tras P4. | pendiente | N9.102-P4 | no |  | después |
| 579 | N9.103-7.8 | CI sin repeticiones: publicar-rama reutiliza Pruebas si el SHA coincide; aviso.yml integrado. | pendiente | — | **sí** |  | después |
| 580 | N9.103-7.9 | Cola y rama coherentes: relanzada usa la rama de origen; universo.yml usa la cola datos. | pendiente | — | **sí** |  | después |
| 581 | N9.103-7.10 | Borrar mejoras.py y mejoras.yaml, meter verificacion en la puerta de hecha y unir auditoria con estado_peticiones. | pendiente | — | **sí** |  | después |
| 582 | N9.103-7.11 | Escribir las 82 pruebas web: que faltan o retirar el requisito con motivo. | pendiente | — | **sí** |  | después |
| 583 | N9.103-7.13 | Dividir semanal.yml en carga.yml y humo.yml y dar margen a la completa. | pendiente | — | **sí** |  | después |
| 584 | N9.106-B1 | Migración 3 de `almacen.py`: tablas `STRICT` con columnas (`clave`, `artista`, `titulo`, `fecha`, `estado`, `familia`) + `CHECK` de estado y fecha, `json` solo para el resto; `contratos.yaml` pasa a listar columnas obligatorias | pendiente | — | **sí** |  | después |
| 585 | N9.106-B3 | Instantánea consistente antes de subir (`VACUUM INTO`) y `integrity_check` antes de subir y tras bajar; si falla, no se sube | pendiente | — | **sí** |  | después |
| 586 | N9.106-B4 | Regresión de datos: tabla `metrica` (filas por estado, fuente y familia, medianas de campos rellenos) y regla de puerta «ninguna cifra baja más de X % frente a la ejecución anterior» con X en `config.yaml` y excepciones anotadas con motivo | pendiente | — | **sí** |  | después |
| 587 | N9.106-B5 | Medir las comprobaciones de `validar.py` contra el almacén (SQL) frente a cargar JSON, para decidir el orden de M8 | pendiente | — | **sí** |  | después |
| 588 | N9.106-B6 | Reducir el cron diario de reanudar a uno semanal y registrar cada vez el retraso real (`started_at` − hora programada) en `metrica` | pendiente | — | **sí** |  | después |
| 589 | N9.106-B7 | Monitor de silencio: ping al terminar una carga correcta y alerta si pasan > 36 h; requiere cuenta externa y la decide el usuario; el secreto va como secreto del repositorio | pendiente | — | **sí** |  | después |
| 590 | N9.106-B8 | Comprobación en `validar`: peso de la primera carga de la web (gzip de `inicio` + `discos.json`) y de los trozos que lee un filtro; umbral 10 MB / 30 % | pendiente | — | **sí** |  | después |
| 591 | N9.106-B9 | Prueba de idempotencia: ejecutar cada fase dos veces seguidas sobre la muestra y comparar el hash de las tablas | pendiente | — | **sí** |  | después |
| 592 | N9.106-B10 | Alarmas de límites en `validar`: tamaño del almacén frente a 2 GiB (aviso al 70 %), paquete de Pages frente a 1 GB (aviso al 70 %), peticiones de API por ejecución frente a 1.000/h | pendiente | — | **sí** |  | después |
| 593 | N9.106-B11 | `contratos.yaml` con el vocabulario de ODCS (esquema, calidad, SLA) sin dependencia nueva | pendiente | — | **sí** |  | después |
| 594 | N9.329 | Importar a tareas.yaml, con ids únicos y sin descartar ninguna, las tareas propuestas por los 15 informes de docs/pipeline/carga-2026-12-21/ que no estén ya cubiertas por N9.300-N9.328; fusionar las duplicadas indicando «cubierta por X»; cerrar con evidencia las hechas en código desfasadas. | pendiente | — | **sí** |  | después |
| 595 | N9.432 | Punto de control por fase con ritmo propio: `cada_minutos` por fase (la caché de artistas pesa 16 MB: subirla cada 30 min inflaría `datos`; solo en la parada y cada 60 min) y `rutas_punto_control(config, fase)`. | pendiente | N9.301 | no |  | después |
| 596 | N9.438 | Pruebas de escala sintéticas de almacén y salidas: 18 mil discos (hoy) y 90 mil (10 años), midiendo tamaño de `site/`, de `discos.json` y de `novedades.db`, tiempos de preparar/terminar y proyección a 5 y 10 años; aviso al 85 % de 100 MB. Ninguna prueba ejecuta hoy las fases de salida con el volumen real. | pendiente | N9.324 | no |  | después |
| 597 | N9.446 | Fijar las acciones de los workflows por SHA con `pinact run`, comprobar con `pinact run --check` y dejar a dependabot el mantenimiento (cierra A14; zizmor `unpinned-uses` limpio). | pendiente | N9.303 | no |  | después |
| 598 | N9.447 | Métricas por fase también en cada punto de control (no solo al terminar), en `GITHUB_STEP_SUMMARY`, con alarma si la caché de Actions sirve menos del 50 % (R53 en validar). | pendiente | N9.317 | no |  | después |
| 599 | N9.448 | Documentar y comprobar la decisión «no se reparte MusicBrainz en varios runners» (el límite de 1/s es del proyecto, no de la IP): sección de arquitectura.md y comprobación de que semanal.yml no tiene `strategy.matrix` sobre fases de MB; la alternativa es el volcado. | pendiente | — | **sí** |  | después |
| 600 | N9.449 | Composite action local `.github/actions/datos` (checkout de `datos`, sincronizar, restaurar caché y guardar) usada por semanal, universo y volcados en lugar de copiar los pasos. | pendiente | N9.303 | no |  | después |
| 601 | N9.450 | semanal.yml: límite de tiempo de la carga a 310 min o job a 350 (hoy 320/340 muy justo), `timeout` y umbrales leídos de `config.yaml` por un paso Python, y un paso que imprime `llamadas_cache/llamadas_red` y el registro de restauración de caché. | pendiente | N9.303 | no |  | después |
| 602 | N9.451 | Escrituras atómicas (archivo temporal + reemplazo) en `radar.py`, `mapear.py`, `universo.py` y `estado.py`: D.1.3 solo cubre informe, web y referencias. | pendiente | — | **sí** |  | después |
| 603 | N9.452 | `checkpoint_fichero` devuelve True cuando el almacén está ocupado aunque no haya copiado nada: usar `instantanea` (VACUUM INTO) y no dar por bueno un punto de control sin copia. | pendiente | N9.326 | no |  | después |
| 604 | N9.453 | Corregir afirmaciones falsas en configuración y documentos: `config.yaml:337` («almacen_datos viaja con la caché»), la causa de N9.108 (los candidatos van a git en trozos y los borraba sincronizar), `cron` de N9.81-A5 («cada 6 h») frente a N9.106-B6 («semanal») frente a lo real (diario con autorrelanzado), P1b («DuckDB») frente al código (SQLite). | pendiente | — | **sí** |  | después |
| 605 | N9.454 | Fijar el código de la carga: guardar en `estado_pipeline.json` el SHA de `main` con que empezó y que cada reanudación use ese SHA (o falle con motivo si `scraper/` cambió), para no mezclar versiones entre ejecuciones. | pendiente | N9.302 | no |  | después |
| 606 | N9.455 | La publicación de datos espera a la carga: `ejecucion_sin_parar` y «carga terminada» pasan de aviso a bloqueo en `validar --puerta` cuando la carga es completa y no ha terminado. | pendiente | — | **sí** |  | después |
| 607 | N9.456 | Recalibrar y documentar los mínimos de `resenas_cobertura` (50 %), `muestra_de_referencia` (85 %) y `fama_cobertura` (95 %) con la medida actual (34,7 %, 71,2 %, 94,4 %), apuntando en cada umbral la fecha y qué mide, para que la puerta distinga dato malo de umbral de otra escala. No baja ninguno sin decisión del usuario (N9.319, N9.321). | pendiente | N9.319, N9.321 | no |  | después |
| 608 | N9.457 | Unir la rama del pipeline `worktree-agent-a82d62c92fe758baa` (huella de entradas, intentos, `ejecutar_fase`, prueba de recorrido) a la rama de trabajo, o decir que no se hace, y corregir `docs/relevo.md` (dice que se unió, falso) y `arquitectura.md §0 bis` (dice que la del almacén está sin unir, y sí lo está). | pendiente | — | **sí** |  | después |
| 609 | N9.458 | Regla de `validar` `tareas_hechas_con_evidencia`: vigila (aviso) mientras haya hechas sin prueba y bloquea al llegar a 0; la cifra entra en `docs/validacion.md`. | pendiente | N9.318 | no |  | después |
| 610 | N9.459 | Hypothesis en 3-4 funciones puras (normalización de artista y título, fechas, clave de disco, `mes_de`) con `max_examples` fijo y `derandomize` en CI. | pendiente | — | **sí** |  | después |
| 611 | N9.460 | Prueba golden por lector (syrupy o JSON propio) y huella de estructura por fuente en `datos`, con una regla de `validar` si los items de una fuente caen más del 50 % sin cambio de código. | pendiente | — | **sí** |  | después |
| 612 | N9.461 | Mutación manual con mutmut en `tareas.py`, `consolidar.py` y `clasificar.py` (workflow manual, nunca en push) y tabla de supervivientes por módulo. | pendiente | — | **sí** |  | después |
| 613 | N9.462 | `vigilante.yml` abre o actualiza un Issue por alarma (etiqueta `vigilante`, idempotente) y lo cierra al resolverse. | pendiente | — | **sí** |  | después |
| 614 | N9.463 | `datacontract lint` del bloque ODCS de `contratos.yaml` y decisión sobre subir de ODCS 3.1 a 3.2.0 (nota con las diferencias). | pendiente | — | **sí** |  | después |
| 615 | N9.464 | `pytest-randomly` en una ejecución de prueba para listar los tests de orden dependiente; arreglar o dejar fuera con motivo. | pendiente | N9.305 | no |  | después |
| 616 | N9.465 | Limpieza de tareas.yaml según los informes (sin borrar historia): anular N9.102-2.10 (918 agregadores: son 15), borrar el código y la config de iTunes y Last.fm sin clave (N9.102-2.11 ≡ N9.103-2.2), cerrar con la tabla actual N9.102-2.9 ≡ N9.103-3.8 (11.342, no 7.277), reformular N9.128 («finales buenos por segundo», no ≥0,8 consultas/s), corregir la contradicción de N9.103-5.7 (solo Álbum+EP, decidido en el mensaje 246), y fusionar duplicadas indicando «cubierta por». | pendiente | N9.318 | no |  | después |
| 617 | N0.10 | 535 discos «Sin subgénero»: bajar con reglas de la taxonomía (sin crear subgéneros) | pendiente | — | no | 11-dic medido: 1.393 de 12.911 discos sin subgénero (era 1.823); 900 son de country con fuente especializada y sin etiquetas. N0.21 ya midió las alternativas (ninguna supera la regla de palabras); bajan con más consultas por carga (Discogs, TheAudioDB, Deezer: 693 resueltos en la última) y con la regla de ajenos. Se cierra cuando la comprobación cobertura_subgenero lo diga tras la carga del sábado | **sí** |
| 618 | N9.81-D-D.7.3-1 | publicar.yml: regenerar la web con scraper.web (igual que D.3.1). | en_curso | N9.81-D-D.3.1 | no |  | después |
| 619 | N9.81-A19 | Regenerar la web sin esperar a la carga: publicar.yml ejecuta scraper.web completo (6-15 s) en vez de solo --previa. Estado: hecho. | en_curso | — | **sí** |  | después |
| 620 | N9.81-E11 | Prueba 'cortar en cada punto': para cada fase, matar el proceso en 3 puntos y comprobar que la reanudación da el mismo resultado. | pendiente | N9.81-A3 | no |  | después |
| 621 | N9.81-B-R6 | radar_deezer con hilos propios (4) o más ritmo hasta el límite de Deezer, tras verificar su cuota (G8: camino crítico de 43-63 min, 78 % de las páginas leídas). | pendiente | — | **sí** |  | después |
| 622 | N9.81-C-T-A4 | Escalonar caducidades: `refrescar_discografia_dias` + desplazamiento por MBID (hash 0–14 días). | pendiente | — | **sí** |  | después |
| 623 | N9.81-C-T-A5 | Caducidad y reutilización para popularidad y fama de ListenBrainz (guardar fecha; pedir solo nuevos o > 14 días). | pendiente | — | **sí** |  | después |
| 624 | N9.81-D-D.5.5 | Esquema de discos.json (jsonschema) como comprobación P0 de validar con mínimos (≥ N discos, claves obligatorias). | pendiente | — | **sí** |  | después |
| 625 | N9.81-D-D.7.5-2 | publicar-rama.yml reutiliza el resultado del navegador de Pruebas (artefacto validacion_web.json) y solo corre validar --puerta; ahorro ~5 min. | pendiente | N9.81-D-D.7.5-1 | no |  | después |
| 626 | N9.81-A20 | Medir el volcado de Discogs masters (609 MB gz) como fuente de estilos para los discos sin subgénero. | pendiente | N9.81-A6 | no |  | después |
| 627 | N9.81-C-T-C2 | Medir cuántos de los 1.391 discos sin subgénero tienen etiquetas finas no mapeadas (etiquetas desconocidas por frecuencia) y cuántos son country/blues genéricos. Objetivo: bajar 10,7 % a < 8 %. | pendiente | — | **sí** |  | después |
| 628 | N9.81-C-T-A9 | Probar el volcado `artist.tar.xz` de MusicBrainz: tiempo de descarga/filtrado en Action y % de los 8.118 artistas que resuelve. | pendiente | — | **sí** |  | después |
| 629 | N9.81-D-D.7.1-6 | Permisos mínimos: quitar pages e id-token de semanal.yml. | pendiente | — | **sí** |  | después |
| 630 | N9.81-F3-38 | F3-38: `radar_deezer`: decisión sobre el robots `Disallow: /*` | pendiente | — | **sí** |  | después |
| 631 | N9.81-F1-06 | F1-06: `http.py`: respetar `Crawl-delay` del robots.txt | pendiente | — | **sí** |  | después |
| 632 | N9.81-F1-18 | F1-18: `twangville`: `urls` → `/category/reviews/feed/` | pendiente | — | **sí** |  | después |
| 633 | N9.81-F1-20 | F1-20: `klof`: `urls` → `/category/albums/feed/` | pendiente | — | **sí** |  | después |
| 634 | N9.81-F1-21 | F1-21: `americanahighways`: `urls` → `/category/reviews/feed/` | pendiente | — | **sí** |  | después |
| 635 | N9.81-F1-22 | F1-22: `scm_resenas`: `urls` → `/category/reviews/feed/` | pendiente | — | **sí** |  | después |
| 636 | N9.81-F1-34 | F1-34: Loudwire: decidir sobre la cláusula de términos «(h) automated use … prohibited» | pendiente | — | **sí** |  | después |
| 637 | N9.81-F1-36 | F1-36: Comprobación `frescura_fuente` en `validar` | pendiente | — | **sí** |  | después |
| 638 | N9.81-F1-43 | F1-43: Alerta por caída de items respecto a la carga anterior | pendiente | — | **sí** |  | después |
| 639 | N9.81-F1-46 | F1-46: Guardar los términos de uso de cada fuente | pendiente | — | **sí** |  | después |
| 640 | N9.81-F1-47 | F1-47: `robots.txt` por fuente en `estado_fuentes` | pendiente | — | **sí** |  | después |
| 641 | N9.81-F2-03 | F2-03: Lector `wp` (API REST de WordPress) para las fuentes WordPress | en_curso | — | **sí** |  | después |
| 642 | N9.81-F2-26 | F2-26: Radar Deezer: priorizar artistas por rendimiento | pendiente | — | **sí** |  | después |
| 643 | N9.81-F2-30 | F2-30: Alarma de frescura | pendiente | — | **sí** |  | después |
| 644 | N9.81-F3-11 | F3-11: Peticiones condicionales (`ETag`/`If-Modified-Since`) en `http.py` | en_curso | — | **sí** |  | después |
| 645 | N9.81-F3-33 | F3-33: `radar_deezer`: paralelizar y bajar el intervalo a lo permitido | pendiente | — | **sí** |  | después |
| 646 | N9.81-F3-34 | F3-34: `radar_deezer`: no gastar 58 % de las peticiones en vecinos de bajo rendimiento | pendiente | — | **sí** |  | después |
| 647 | N9.81-F3-47 | F3-47: Listas anuales: no releer cada día | pendiente | — | **sí** |  | después |
| 648 | N9.81-F2-04 | F2-04: Peticiones condicionales (`ETag` / `If-Modified-Since`) en `http.py` | en_curso | — | **sí** |  | después |
| 649 | N9.81-F3-24 | F3-24: Comprobar la regla de robots con la «token» del producto | pendiente | — | **sí** |  | después |
| 650 | N9.102-2.6 | Modelo de fuentes distintas detrás del interruptor modelo: puntos|evidencias. | pendiente | — | **sí** |  | después |
| 651 | N9.102-2.7 | Ampliar la muestra de referencia a 300 filas estratificadas. | pendiente | — | **sí** |  | después |
| 652 | N9.102-2.8 | Una sola cifra de cobertura de reseñas con desglose por familia. | pendiente | — | **sí** |  | después |
| 653 | N9.102-2.9 | Medir sin red qué fuentes de reseña ganarían cuántos de los 7.277 discos sin reseña. | pendiente | — | **sí** |  | después |
| 654 | N9.102-2.10 | Agregadores: leer los 918 discos con agregador y añadir otros con robots.txt permitido; si hay captcha, parar y avisar. | pendiente | — | **sí** |  | después |
| 655 | N9.102-2.11 | Quitar Last.fm e iTunes inertes y subir la cobertura de etiquetas de Discogs. | pendiente | — | **sí** |  | después |
| 656 | N9.103-7.12 | Prueba de recorrido de la orquestación (reanudar, parcial, no crítica, --desde, fase repetida, SIGTERM/SIGKILL). | pendiente | — | **sí** |  | después |
| 657 | N9.103-4.14 | Modelo «evidencias» con validación cruzada (sustituye N9.102-2.6). | pendiente | N9.103-4.2 | no |  | después |
| 658 | N9.106-C8 | Registrar las condiciones de Deezer y ListenBrainz (imágenes, licencia) en fuentes-y-generos.md; si Deezer no autoriza guardar imágenes, no copiarlas. | pendiente | — | **sí** |  | después |
| 659 | N9.106-A3 | Volcado de Discogs (CC0) en lugar de la API para estilos, sello y país; sin imágenes ni «datos restringidos» | pendiente | — | **sí** |  | después |
| 660 | N9.106-B2 | Política de Releases: una etiqueta por ejecución (`almacen-AAAA-MM-DD-N`), etiqueta móvil `almacen-ultimo`, se conservan las 5 últimas + 1 al mes; subida con nombre temporal y renombrado | pendiente | — | **sí** |  | después |
| 661 | N9.133 | La fase artistas repite en cada reanudación fama, popularidad, resolver nombres y parecidos (mismas cifras que la ejecución anterior) y recorre otra vez el bucle de fichas desde 0 (pasa rápido hasta donde llegó, pero tarda). En 3 ejecuciones seguidas de 320 min no termina. Guardar cada subpaso como hecho con su huella y retomar el bucle en el último artista; medir cuánto tarda la reanudación. Se hace en cuanto pare la carga en marcha (no tocar código de fases mientras corre). HALLAZGO 21-dic: data/popularidad_estado.json (lo que recuerda qué discos ya se preguntaron a ListenBrainz) NO está en la rama datos aunque _popularidad() lo escribe: por eso cada reanudación pregunta otra vez los mismos 5.204 discos. Comprobar por qué no se sube (ruta, escritura, punto de control) y probarlo. Además max_consultas: 4000 por ejecución en el bucle de fichas (12.510 artistas × 1-6 peticiones): la primera carga necesita varias ejecuciones por diseño salvo con el volcado (N9.134). | pendiente | — | **sí** |  | después |
| 662 | N9.134 | Usar el volcado de MusicBrainz también en la fase artistas (hoy 12.510 consultas una a una a la API, horas). Comprobar si existe la caché volcado-mb-* en Actions (si no, el índice local nunca se usa ni en recoger); construir el índice de artistas (artist.tar.xz ~2 GB) con un workflow aparte, restaurarlo en semanal.yml y consultar primero en local. Medir cuántas consultas de API y cuántos minutos ahorra. | pendiente | N9.133 | no |  | después |
| 663 | N9.441 | Color dominante de 3 bytes por disco en el índice como marcador mientras llega la portada, para bajar el CLS y las «portadas grises a 250 ms». | pendiente | N9.328 | no |  | después |
| 664 | N9.443 | TTFB de GitHub Pages desde 3 regiones (index.html e inicio.json) y decisión sobre Cloudflare Pages (límite de 20.000 ficheros); si el TTFB es menos del 20 % del LCP, se cierra como descartado. | pendiente | — | **sí** |  | después |

## Pasos de bajo nivel de lo abierto

**N9.487** — Ningún fichero de `datos` llega a los 100 MB que rechaza GitHub: novedades.db (81,5 MB el 21-dic a las 23:36, 15 MB más que por la mañana) baja a 32,6 MB comprimiendo la caché; discos.json, un disco por línea (68 → 54 MB); y si alguno se pasa, se deja fuera y lo demás se guarda. N9.309 solo avisaba al final de la carga, cuando ya no servía.

1. 22-dic 03:36 UTC: en main y usado por la reanudación 50958663327, pero novedades.db sigue en 85,6 MB: solo lo abren recoger y enriquecer, y quedaba artistas (no lo toca, tampoco crece). Probado con el fichero real de datos: 85,6 → 34,2 MB. Se verá en la próxima ejecución que recoja.
2. Hecho en la rama; falta que esté en main antes de que la carga se reanude y medir el fichero en datos

**N9.497** — Que un fallo de la carga se vea: (a) la prueba en navegador de la carga falla y la ejecución sale en verde (el fallo se traga con un `|| echo`); (b) arreglar las pruebas que se paran por los datos (web.mjs, selector de orden de la ficha: usa el artista con más discos y con discografía completa ese selector no sale).

1. Registros leídos el 22-dic: en la 50958663327 la prueba se para en web.mjs:2055 (344 bien, 11 mal, el resto sin probar)

**N9.326** — Respaldo del almacén: snapshot comprimido .db.zst con VACUUM INTO (almacen_datos.db pesa 129 MB y no puede ir a git), Release de GitHub con rotación de 3 (subir antes de borrar; nunca --clobber sobre un único asset), .db fuera de git; plan B novedades.db.zst en git y squash periódico de la rama datos.

1. 21-dic: scraper/respaldo.py (crear/restaurar/subir/bajar_ultimo, sin --clobber, rotación de 3), config `respaldo:`, .github/workflows/respaldo.yml escrito y NO ejecutado, tests/test_respaldo.py (4). Falta: lanzar respaldo.yml con gh real, ajustar la clave de caché del almacén en el workflow, cablear un punto de control en pipeline.py y el plan B (squash de datos).
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.202 snapshot comprimido; ea-02 N9.204 respaldo en Release con rotación; ea-02 N9.206 squash de la historia de datos; 06 §5 opción B (Release como respaldo); 03 §7 #7 (N9.108) clasificar sola desde datos o Release.
3. 22-dic: el workflow no puede funcionar: recupera una caché «almacen-» que ninguna carga guarda, y cada carga empieza sin la base. Los datos no corren peligro (están en la rama datos). Falta que la carga guarde la base antes de poder copiarla.

**N9.466** — Caché de Actions al 99 % (9,9 de 10 GB, aviso del vigilante del 21-dic durante la primera carga completa): GitHub expulsa las más viejas al llegar al tope y puede llevarse las cachés de páginas y lecturas o los índices de volcado. Limpieza propia en un workflow (gh cache delete con GITHUB_TOKEN; la sesión no puede listar cachés: el proxy lo prohíbe): borrar las de ramas cerradas, dependabot y humo, y conservar solo la última de cada familia de claves (cache-datos-*, volcado-mb-f2-*, volcado-artistas-*). Medir el tamaño por familia antes de decidir.

1. 21-dic: apuntada al saltar el aviso del vigilante durante la carga. Es destructiva: se hace después de la carga y con la lista de lo que se borra a la vista. No se ha tocado nada.

**N9.310** — Índice del volcado ampliado: release-group con tags, géneros, primera fecha, tipo y artist-credit (artista, país, géneros); sustituye a radar_musicbrainz (65-82 min) con 0 llamadas. Construcción medida: 8 min 44 s, 41 MB.

1. 21-dic: índice del volcado ampliado (etiquetas, géneros, país del artista; FORMATO_INDICE=2), radar_musicbrainz lee del índice con 0 peticiones; tests/test_n9310_indice_ampliado.py (4). Falta: medir con volcado real (volcados.yml forzar), verificar claves del artist-credit.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 01 §11 #4 radar_musicbrainz fuera del camino crítico; ea-03 N9.202 índice del volcado con tags; ea-03 N9.203 radar_musicbrainz con origen índice.

**N9.404** — Puerta del índice del volcado: una carga completa falla o avisa si falta la caché `volcado-mb-*` (en la ejecución 1 del 20-dic no se encontró y en la 2 sí; explicar por qué: ámbito de caché o referencia), y recoger imprime el modo y `lectura_desde` reales.

1. Origen: informe 01-recoger §11 #10, §0 falta 12-13; 07-tareas-docs N9.143 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.508** — Página de artista: los discos salen primero como tarjetas y, al llegar su fichero, desaparecen y salen como lista de la discografía. Es un salto que se ve. Pintarlos desde el principio donde van a quedarse.

1. Encontrado el 22-dic porque la prueba del orden del artista pillaba la pantalla intermedia

**N9.509** — Código escrito y probado que ninguna carga usa: lector de reseñas de Pitchfork y Consequence, comprobación de enlaces de reseñas, país y años de artistas desde Wikidata, tablas de artistas, regla de TheAudioDB, y avisos de regresión y de tamaño del almacén. Decidir uno a uno: conectarlo o archivarlo (con el visto bueno del usuario).

1. Encontrado el 22-dic al leer los bloques de almacén, reseñas y artistas (N9.486)

**N9.511** — Radar de Deezer: si la lectura se cortaba o Deezer frenaba a mitad, se perdía todo lo preguntado, y un corte al guardar dejaba el fichero roto y la fuente parada.

1. Encontrado el 22-dic al leer la recogida (N9.486)

**N9.512** — Usar Protego para leer robots.txt y feedparser para los RSS en lugar del código hecho a mano, si dan lo mismo.

1. Encontrado el 22-dic al leer la recogida (N9.486)

**N9.513** — Recogida: calcular una sola vez los artistas de interés para los tres radares, dejar una sola forma de búsqueda inversa y pasar menos variables sueltas entre fases.

1. Encontrado el 22-dic al leer la recogida (N9.486)

**N9.514** — MusicBrainz: la fecha y el tipo de un disco ya encontrado se guardaban para siempre; si el disco se retrasaba o se concretaba el día, la web no se enteraba.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.515** — Archivar la propuesta de géneros ya aplicada (taxonomia_propuesta, simular_taxonomia y su documento), con el visto bueno del usuario; antes, mover a la validación las dos funciones que usa.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.516** — Publicar repetía siempre unos 5 min de pruebas de navegador que ya habían pasado: comparaba el número de versión y nunca coincidía. Ahora compara el contenido.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.517** — La carga semanal que el usuario quitó el 19-dic se habría vuelto a lanzar sola a los 8 días de la última recogida (hacia el 29-dic). Ahora solo si se activa en la configuración.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.518** — Limpieza del arranque: órdenes y formato antiguos de volcado_mb, la lista de fases repetida en fases.py y el paso provisional de Pruebas que reclasifica los datos.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.519** — El enlace «Fuentes» del pie de la web daba error 404: apuntaba a un documento que se juntó con otro.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.520** — Ordenar los estilos: 147 selectores definidos más de una vez (la tarjeta de lista, 6 veces) y 12 clases sin uso. Una sola definición por pieza.

1. Encontrado el 22-dic en el repaso fichero a fichero (N9.486)

**N9.481** — Portadas nuevas en nuestra web cada día, sin esperar a una carga grande ni pedir permiso: portadas.yml mira cada noche si quedan portadas de webs ajenas y lanza solo las fases portadas y web. El 21-dic: 132 de 1.372 de inicio y ninguna miniatura de 200 px.

1. 22-dic: lanzada a mano (50933201415, bien): copias propias en inicio de 1.071 a 1.191; quedan 142 ajenas de 1.497 (112 Cover Art Archive, 30 Deezer) tras entrar discos nuevos. La programada de las 02:19 UTC no había salido a las 03:36: comprobar si GitHub la retrasa o la salta.
2. Falta: ver la primera noche y medir la web

**N9.499** — Fuentes que ya no dan nada en la carga: `popmatters` (bloqueo HTTP 406 en todas las cargas), `beatsperminute` (355 → 0) y `bpm_mejores` (50 → 0; la lista de 2026 responde 404), y `getreadytorock` (541 → 145). Saber la causa de cada una sin saltarse ningún bloqueo; si está bloqueada, apagarla con nota.

1. Registros 50832804126, 50904414854 y 50958663327

**N9.322** — Cumplimiento de términos: Deezer prohíbe copia o base de datos local del contenido y exige uso privado no comercial, y radar_deezer.json llega a la web; Bandcamp restringe guardar contenido; campo `terminos:` por fuente con test. Decisión del usuario sobre Deezer.

1. 21-dic: hecho: data/terminos.yaml (registro por dominio con revisado/uso/decision/no_publicar), comprobación validar.terminos_fuentes (requisito P17), publicar.yml ya no trae data/cache/radar_deezer.json; tests/test_terminos.py.
2. Falta: cláusulas de Loudwire/Heavy Harmonies (decisión del usuario) y marcar fuentes concretas con términos propios cuando se lean.
3. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-03 N9.209 decisión de cumplimiento de Deezer.

**N9.492** — 20 años de discos (hoy solo 2025, 2026 y lo anunciado de 2027): decidir servidor con base de datos o base de datos en la propia web antes de cargar años viejos.

1. 21-dic, medido con 180.000 discos simulados y SQLite leída a trozos (GitHub Pages admite pedir trozos: 206): base de 129 MB; género de 2014 por nota 280 KB en 70 lecturas; género en 20 años por nota 472 KB en 118; un sello 196 KB; lista de sellos 16 KB; buscar «radio» 1.824 KB; género, país y nota a la vez 980 KB. Conclusión: sirve para listas con el orden preparado; para buscar y combinar filtros, no: eso pide un servidor.

**N9.486** — Terminar la revisión del código leído entero, fichero a fichero: falta styles.css, index.html y todo scraper/ (unas 19.500 líneas). Cada fallo se confirma antes de apuntarlo.

1. Leídos: los 9 ficheros de site/js y sw.js
2. Falta: scraper/web, resto de scraper, styles.css, index.html
3. 22-dic (mensajes 445 y 446): se revisa por bloques funcionales, incluidos los documentos, y en cada fichero se apunta si ya existe un producto o una librería gratuita y probada que lo haga mejor

**N9.495** — Demasiados documentos: 40 ficheros .md (15 en docs/ y 25 en subcarpetas) y arquitectura.md de 847 KB, que nadie puede leer entero. Dejar lo vigente (arquitectura actual, requisitos, tareas) y pasar el historial y los informes a una carpeta aparte. Borrar algo, solo con el visto bueno del usuario.

1. 22-dic, índice de los 38 documentos mirado y 4 leídos enteros (README, relevo, mejoras-backlog, verificacion)
2. arquitectura.md: unos 25 KB describen lo que hay (secciones 0 a 9); el resto, unos 820 KB, son auditorías con fecha del 8 al 21 de diciembre
3. web.md: casi todo son análisis con fecha del 4 al 21 de diciembre
4. progreso.md: su apartado Siguiente paso era del 13-dic y CLAUDE.md mandaba empezar por él
5. docs/pipeline: 16 informes del 21-dic ya importados a tareas (N9.329)
6. taxonomia-propuesta.md: aplicada el 5-dic; mejoras-backlog.md repite lo que hay en tareas
7. Falta: leer enteros los demás, proponer al usuario qué se queda, se resume o se archiva, y esperar su visto bueno

**N9.507** — Los datos de la web repiten cada disco en 8 clases de fichero (unos 310 MB, más 129 MB de páginas que solo saltan a la web; medido en local el 22-dic). Probar con datos reales dos caminos gratuitos y sin cuenta: una sola base SQLite leída por trozos desde el navegador, y Pagefind o MiniSearch para buscar. Medir género y año, artista, búsqueda y ficha en móvil, y peso total.

1. Ya hay un análisis en docs/arquitectura.md (N9.106-B, tabla 2, 14-dic): se mantuvo el JSON troceado con 108 MB; hoy son unos 430 MB, así que hay que repetir la decisión, no el estudio. sql.js-httpvfs: su autor no lo da por apto para producción

**N9.324** — Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración.

1. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.205 trocear discos y descartados por mes; ea-02 N9.211 almacen.particion configurable; ea-01 §7 N9.211 estado y huella por partición; ea-08 N9.209 universo.anios y volcados.yaml como fuente única del rango; ea-06 §7.3 discos por año.
2. 21-dic: HECHO: scraper/particiones.py (clave mes/trimestre/anio, trozos .jsonl.gz por partición atómicos, huella y estado por partición: añadir un año ejecuta solo ese año), config.yaml → particiones, prueba tests/test_particiones.py (100.000 discos sintéticos, ningún fichero > 20 MB). FALTA: engancharlo a discos/descartados (almacen.py, datos_io.py) y a las fases con `particiones:` de data/fases.yaml; candidatos_io ya parte por mes; ventana de años única (ventana.anios_completos/volcados.yaml).

**N9.327** — Nivel de detalle por antigüedad (web.niveles): portada propia, página d/ y ficha solo para lo reciente; archivo con enlace directo; a 10 años site/ quedaría ≈0,55 GB frente a 2,3 GB (cálculo sin medir). Alarma al 80 % de 1 GB o 100.000 ficheros.

1. 21-dic: hecho en código (niveles.py, web.niveles por defecto = sin recorte, ficha_json y pagina_d filtrados; prueba tests/test_niveles.py). Falta: portada_propia (portadas.py no lee aún el nivel), alarma 80 % en validar con proyectar_tamano/alarma_tamano, medir coste real por disco y comprobar en la web publicada.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-06 §7.2 niveles de detalle por antigüedad; ea-06 §7.6 criterio de cambio de hosting (80 % de 1 GB).

**N9.309** — Tamaño y duplicados: ids de disco únicos (3 duplicados: 18.091 discos dan 18.088 páginas) y alarma a 85 MB por fichero versionado (discos.json 71,5 MB, novedades.db 69,6 MB; límite duro de GitHub 100 MB).

1. 21-dic: hecho en código (ids únicos con sufijo, alarmas de tamaño); falta comprobar en la web publicada que 18.091 discos dan 18.091 páginas y revisar si Afton Wolfe es un duplicado real.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 05 §7 #7 ids duplicados; 05 §7 #6 / falta 8 tamano_ficheros 100 MiB con aviso 70 y fallo 90; 06 §7 #8 fallo a 85 MB; ea-02 N9.203 sacar .db de git; ea-02 N9.207 validar falla a 85 MB; 07 N9.135 discos.json y novedades.db frente a 100 MB; 01 §11 #11 (parte) novedades.db < 100 MB.

**N9.81-A1** — Sacar data/cache/http y data/cache/lecturas de git (git rm --cached en datos; git_guardar sin -f para esas rutas) y guardar la caché de Actions como un solo fichero tar.zst por ejecución. Estado (N9.84): implementado; falta confirmarlo en una carga real.

1. En pipeline.py comprobar que git_guardar(...) excluye rutas_fuera_de_git(config) con ':(exclude)' y hace 'git rm -r --cached --ignore-unmatch' cuando rutas is None.
2. En data/config.yaml confirmar persistencia.fuera_de_git: [cache_http, cache_lecturas].
3. En semanal.yml verificar los pasos 'Empaquetar' (tar -I 'zstd -T0 -3'), cache/save@v4 con clave cache-datos-<run_id> y 'Comprobar que la caché se guardó' (gh api actions/caches?key=).
4. En validar.py confirmar cache_fuera_de_git (git ls-files sobre rutas_fuera_de_git = 0 -> ok).
5. Tras la primera carga real, ejecutar python -m scraper.validar y comprobar en datos que git ls-files data/cache/http da 0.

**N9.81-A2** — Caché HTTP con fecha interna: la caducidad sale de la fecha escrita dentro del registro y no del mtime del fichero; opcional un SQLite por servicio. Estado (N9.84): implementada la fecha interna en Navegador._vigente; SQLite no.

1. En http.py verificar que Navegador.get guarda 'fecha' con guardar_json(ruta, {url, estado, fecha, texto}) y que _vigente(d) usa d['fecha'] frente a self.cache_seg.
2. Mantener que un registro sin fecha cuenta como caducado pero no se borra (otros módulos leen la copia con _cache_http).
3. Comprobar con tests/test_persistencia.py (test_la_cache_http_caduca_por_su_fecha_interna_no_por_el_mtime) y añadir caso de os.utime nuevo + fecha vieja si falta.
4. Opcional: decidir en docs/arquitectura.md si un SQLite por servicio compensa; no implementar sin medida.
5. Tras la siguiente carga leer el % de aciertos de caché (usa A7) y anotarlo.

**N9.81-A3** — Manejador de TERM + punto de control: al recibir TERM cada fase vacía sus cachés, pipeline sube un commit de punto de control (musicbrainz.json, etiquetas_extra.json) y marca la fase en_curso; subida periódica cada ~30 min. Estado: hecho salvo registrar vaciadores en recoger/musicbrainz.

1. En recoger.py, tras crear MusicBrainz(...) y Bandcamp(...), llamar a punto_control.registrar(mb.guardar) y registrar(bc.guardar).
2. En enriquecer.py, tras crear Extras(...), registrar(ex.guardar) (cache_etiquetas_extra).
3. Importar con 'from scraper.punto_control import registrar' (no desde __main__).
4. Comprobar que pipeline.rutas_punto_control(config) devuelve cache_musicbrainz, cache_etiquetas_extra y cache_bandcamp y que SubidaPeriodica sube cada persistencia.punto_control.cada_minutos.
5. Añadir prueba que lance recoger/enriquecer con un módulo simulado, envíe SIGTERM y compruebe que el fichero de caché queda escrito y el código es 75.
6. En la siguiente completa pararla a los 20 min y verificar que la reanudación no repite consultas.

**N9.81-A4** — Estado verdadero: estado en_curso en git al empezar cada fase; --fases/--desde/--solo/--fechas no pisan una ejecución pendiente (data/estado_pipeline_manual.json); salida 75 y estado parcial por tiempo; el workflow lo muestra como aviso. timeout --preserve-status. Estado: hecho.

1. En pipeline._main verificar que 'manual' usa rutas.estado_pipeline_manual y que cada fase se marca en_curso y se sube con punto_de_control antes de _correr.
2. Verificar _cerrar_parcial: estado parcial=True, motivo_parcial, terminada=False y return codigo_parcial(config).
3. En semanal.yml verificar LIMITE='timeout --preserve-status -s TERM 320m' y el case 0/75|124|143/otro con GITHUB_OUTPUT resultado=ok|parcial|fallo.
4. Confirmar tests: test_parada_por_tiempo_deja_estado_parcial_codigo_75_y_la_diaria_continua y test_una_ejecucion_manual_no_pisa_la_carga_completa_a_medias.
5. Ejecutar una completa real y comprobar que el resumen muestra PARCIAL cuando corresponda.

**N9.81-B-R1** — Menciones emparejadas con textos normalizados una vez e índice por palabra (antes O(M·N), 10-15 min de cálculo sin llamadas; medido 0,1 s).

1. Hecho: indexar_discos() normaliza cada disco una vez e indexa por primera palabra del artista (recoger.py:649).
2. Hecho: emparejar_mencion() recorre solo las palabras del titular y elige el nombre más largo (recoger.py:660).
3. Verificar que main() usa ambas en el paso de menciones y no la comprensión antigua.
4. Mantener test_mismas_parejas_que_la_funcion_antigua, test_si_encajan_varios_gana_el_nombre_mas_largo y test_rapido_con_muchos_discos.

**N9.81-B-R2** — _escribir de recoger y la escritura de enriquecer usan guardar_json (atómico) para que un SIGTERM no deje candidatos.json truncado (G4, 52 MB).

1. Hecho: recoger._escribir llama a guardar_json (recoger.py:674-677).
2. Hecho: enriquecer.main escribe candidatos.json y estado_fuentes.json con guardar_json (enriquecer.py:470 y 477).
3. Mantener tests/test_menciones_rapidas.py::test_escribir_es_atomico y tests/test_http.py::test_guardar_json_es_atomico.
4. Comprobar con grep que no queda ningún open(...,'w') sobre salidas principales en scraper/recoger.py ni enriquecer.py.

**N9.81-B-R3** — Reintentos de «no encontrado» de MusicBrainz escalonados: caducidad = dias + hash(clave) % dias, para evitar la oleada de ~7.000 búsquedas en una semana (2-4 h).

1. Hecho: util.dias_escalonados(base, dispersion, clave) (util.py:54).
2. Hecho: MusicBrainz.buscar() la aplica a las entradas no_encontrado (musicbrainz.py:82-90).
3. Hecho: data/config.yaml recogida.dispersion_reintento_musicbrainz: 10 y recoger.py lo pasa al constructor.
4. Mantener tests/test_escalonado_y_contadores.py (dispersión fija, reparto, config, caducidad).

**N9.81-B-C1** — Caducidad de la caché de críticas de Wikipedia con reparto: refrescar_dias + hash(artículo) % 7, para evitar la oleada de ~1.400 lecturas cada 14 días.

1. Hecho: criticas_wikipedia.dispersion_dias: 7 en config.yaml.
2. Hecho: main usa dias_escalonados(refrescar, dispersion, art) en el camino por lotes y en el individual (criticas_wikipedia.py:359 y 386).
3. Mantener tests/test_escalonado_y_contadores.py (dispersión fija y reparto).
4. Opcional: simulación explícita <= 250 lecturas/día sobre las fechas reales de criticas_wikipedia.json.

**N9.81-B-I1** — Las fuentes con familia 'todas' valen para cualquier disco en la búsqueda inversa (G1: cinco revistas muertas y blues sin cobertura).

1. Hecho: busqueda_inversa.vale(f, d) acepta familia == 'todas' (busqueda_inversa.py:35).
2. Hecho: elegir_discos y main usan vale().
3. Mantener tests/test_busqueda_inversa.py::test_i1_familia_todas_vale_para_cualquier_disco.

**N9.81-B-I2** — Excluir de la elección lo ya preguntado en los últimos reintento_dias y reponer lo hallado antes del tope de consultas (G2: estancamiento en los mismos 250 discos).

1. Hecho: pendiente(cache, d, f, hoy, ...) y elegir_discos(..., cache) descartan lo ya preguntado (busqueda_inversa.py:48-82).
2. Hecho: main repone todas las reseñas halladas antes del bucle de consultas y fuera del tope (busqueda_inversa.py:128-134).
3. Mantener test_i2_lo_ya_preguntado_no_ocupa_plaza y test_i2_lo_hallado_no_es_pendiente.

**N9.81-B-I3** — Distinguir error (red, 5xx) de «no hay»: error se reintenta a 1 día y un 404 de wp-json marca la web como «sin buscador» 90 días (G3).

1. Hecho: buscar() lanza ConnectionError en 5xx/408 y SinBuscador en 404 o no JSON (busqueda_inversa.py:86-95).
2. Hecho: main guarda error con reintento_error_dias (1) y _sin_buscador con sin_buscador_dias (90) (config.yaml:179-190).
3. Mantener test_i3_error_pasajero_se_reintenta_a_un_dia_y_no_a_treinta, test_i3_web_sin_buscador_se_deja_90_dias y test_i3_buscar_distingue_5xx_de_web_sin_buscador.

**N9.81-C-T-C1** — Un fallo por disco no debe parar la fase: try/except por disco que lo aparta con motivo «clasificación: registro dañado».

1. En clasificar.main(), envolver el cuerpo del bucle `for d in discos` (desde `rev = revisados.get(...)` hasta `quedan.append(d)`) en try/except (KeyError, TypeError, ValueError).
2. En el except añadir a `descartados` {artista, titulo, motivo:'clasificación: registro dañado', fuentes, fecha} usando d.get() y continue.
3. Imprimir el contador de registros dañados junto a la línea final 'Discos: ...'.
4. Añadir en tests/test_clasificar.py un test que pasa un disco sin 'fecha' y comprueba que se aparta y el resto se clasifica (extraer el cuerpo a una función si hace falta para probarlo).
5. Añadir en scraper/validar.py una comprobación @comprobacion que cuente en descartados.json los motivos 'registro dañado' (aviso si > 0).

**N9.81-D-D.3.1** — Publicar sin repetir la recogida: publicar.yml ejecuta scraper.web completo tras superponer, en lugar de --previa.

1. Verificado: publicar.yml, paso «Poner encima los datos…», ejecuta `python -m scraper.web` tras `scraper.ramas superponer --excluir=data/cache/http/`.
2. Si no existe, añadir en tests/test_workflow.py una aserción de que publicar.yml contiene `python -m scraper.web` y no `--previa`.
3. Comprobar en la web publicada con `python -m scraper.verificacion`.

**N9.81-D-D.5.2** — El paso de validación no puede dar verde si no subió: pull --rebase --autostash y exit 1 si fallan los intentos.

1. Verificado: semanal.yml usa `git pull --rebase --autostash` en 4 intentos y emite `::error` + `exit 1` si no sube.
2. Confirmar que tests/test_workflow.py tiene la aserción; si no, añadirla.
3. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.

**N9.81-D-D.7.1-1** — Arreglar el guardado de la caché: un único .tar.zst de data/cache/http y data/cache/lecturas; comprobar «Cache saved».

1. Verificado en semanal.yml: se empaqueta con `tar -I 'zstd -T0 -3'` y se usa actions/cache/save con cache.tar.zst.
2. git_guardar excluye las cachés (`rutas_fuera_de_git`).
3. Paso final verifica con gh api que existe la clave.
4. Pendiente solo confirmar en una ejecución real.

**N9.81-D-D.7.1-3** — Parada a los 320 min con guardado: SIGTERM en el pipeline y subida de lo hecho de la fase en curso, resultado «parcial».

1. Verificado: pipeline.py instala `signal.signal(SIGTERM, _al_recibir_term)`, `_cerrar_parcial` y código 75; punto_control vacía cachés.
2. semanal.yml usa `timeout --preserve-status -s TERM 320m` y distingue ok/parcial/fallo.
3. Confirmar test.

**N9.81-D-D.7.1-4** — Validación y guardado sin árbol sucio, y que el paso falle si no se sube.

1. Verificado: --autostash y exit 1 si no se sube.
2. Condición `always() && resultado in (ok, parcial)`.
3. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.

**N9.81-A8** — Una sola capa HTTP: artistas.py, portadas.py, universo.py y verificacion.py pasan por Navegador (robots, bloqueo, candado, métricas); 5xx con retroceso exponencial y aleatoriedad en todos.

1. artistas.py: sustituir _abrir_con_reintentos (urllib.request.urlopen, línea ~42) por Navegador.get con 'acepta=application/json' y reintentos en la capa común; adaptar tests/test_listenbrainz_reintentos.py.
2. portadas.py: reemplazar los dos urlopen (líneas ~91 y ~125) por Navegador; las imágenes son binarias, así que añadir a Navegador un get_bytes con ritmo, robots y bloqueo (hoy Respuesta solo lleva texto).
3. universo.py: la lectura en streaming del volcado de ~8 GB (tarfile r|bz2 sobre urlopen) no cabe en Navegador.get; añadir un método de streaming con ritmo y User-Agent comunes, o documentar la excepción.
4. verificacion.py: texto() usa urlopen a la web propia; pasarlo por Navegador o declararlo excepción justificada.
5. Añadir test que haga grep de 'urlopen' en scraper/*.py y falle si aparece fuera de la lista de excepciones.
6. Añadir pruebas de 429/503 en los módulos migrados (servidor simulado).

**N9.81-A7** — Métricas de carga: contador por servicio de llamadas reales, aciertos de caché y errores en Navegador y en los caminos que lo saltan; data/metricas_carga.json con histórico por ejecución y tabla en el resumen; validar avisa si cae el % de caché o sube el nº de llamadas.

1. En Navegador (http.py) añadir un Counter por host (reales, de_cache, errores) actualizado en get(); el contador global ya existe como self.peticiones.
2. Al terminar cada fase (pipeline._main tras _correr) volcar los contadores a data/metricas_carga.json añadiendo una entrada por ejecución (histórico); cada fase es un proceso aparte, así que cada módulo debe escribir su parte (p. ej. al final de main()).
3. Unificar con los contadores existentes: Extras.consultas/reales/de_cache en enriquecer.py y MusicBrainz.llamadas_reales/desde_cache.
4. Añadir a validar.py una comprobación que lea metricas_carga.json y avise si el % de caché cae o suben las llamadas respecto a la media; umbrales en data/config.yaml -> validacion.
5. Añadir la tabla al paso 'Resumen' de semanal.yml.
6. Prueba: suma por servicio == contador global; aviso con datos de ejemplo.

**N9.81-A10** — Escalonar los reintentos de 'no encontrado': a dias_reintento_musicbrainz se suma una dispersión fija por clave (0..dispersion días). Estado: implementado (util.dias_escalonados, dispersion_reintento_musicbrainz: 10).

1. Verificar util.dias_escalonados(base, dispersion, clave) con hash md5 estable.
2. Verificar que MusicBrainz.buscar usa dias_escalonados(self.dias_reintento, self.dispersion_dias, k) y que recoger.py pasa dispersion_reintento_musicbrainz.
3. Comprobar tests/test_escalonado_y_contadores.py::test_oleada_de_reintentos_se_reparte_en_dias (1.000 claves, < 20 % en un día).
4. Marcar la tarea hecha tras comprobarla en la web publicada (python -m scraper.verificacion).

**N9.81-A12** — candidatos.json en trozos (JSONL.gz por mes) y comprobación tamano_ficheros en validar (aviso 70 % de 50 MiB, fallo 95 %). Estado: la comprobación está hecha; falta partir candidatos.json.

1. En recoger.py cambiar _escribir(ruta(config['rutas']['candidatos']), salida) para escribir un JSONL.gz por mes en un directorio; actualizar _cargar_previos para leerlo.
2. Actualizar los lectores de candidatos.json (grep en scraper: enriquecer, clasificar, web, validar) para usar una función común que lea los trozos.
3. Añadir la clave de ruta nueva en data/config.yaml -> rutas y migrar el fichero existente una vez.
4. tamano_ficheros (validar.py) ya existe: verificar que sigue en ok con los trozos.
5. Ejecutar en datos y comprobar que ningún fichero supera 40 MiB.

**N9.81-A16** — Avisos que se ven: aviso.yml y el resumen distinguen 'parcial', 'caché no guardada' y 'fuente que pasa a bloqueada'; el aviso incluye el motivo. Estado: parcial y pasos fallidos hechos; falta 'fuente que pasa a bloqueada'.

1. Verificar que aviso.yml lee estado_pipeline.json de datos y añade CARGA PARCIAL con motivo_parcial y fases pendientes.
2. Verificar que el aviso lista los pasos fallidos (jobs API), incluida 'Comprobar que la caché se guardó'.
3. Añadir a aviso.yml (o al resumen de semanal.yml) la lista de fuentes que pasan a estado 'bloqueada' leyendo data/estado_fuentes.json de datos.
4. Añadir en tests/test_workflow.py una prueba con un registro de ejemplo que compruebe el texto del aviso.

**N9.81-A17** — Pruebas de fallo: TERM a mitad de fase, red caída (con cortacircuitos), dos escritores en datos, y análisis estático de workflows (actionlint) en Pruebas; no lanzar la validación de 6-8 min con if: always() tras un fallo temprano. Estado: TERM, dos escritores y glob de setup-python hechos; falta red caída y actionlint.

1. Verificar tests de test_persistencia.py: test_sigterm_a_mitad_de_fase_vacia_las_caches_y_sale_con_75 y test_dos_escritores_sobre_datos_se_unen_y_en_conflicto_gana_lo_propio.
2. Verificar test_ningun_setup_python_con_cache_pip_sin_cache_dependency_path en test_workflow.py.
3. Añadir en pruebas.yml un paso con actionlint (binario descargado en el job python) sobre .github/workflows/.
4. Añadir test en tests/test_http.py de red caída: servidor simulado que no responde; comprobar ConnectionError tras reintentos (el cortacircuitos completo es A18).
5. Verificar en semanal.yml que la validación usa if: always() && resultado in (ok, parcial).

**N9.81-E1** — Caché condicional en Navegador: guardar etag/last_modified en el registro HTTP (con la fecha interna de A2), reenviar If-None-Match/If-Modified-Since cuando caduca la caché, tratar 304 como renovación; contadores '304' en las métricas (A7).

1. En Navegador.get, al guardar con guardar_json, añadir r.headers.get('ETag') y r.headers.get('Last-Modified') al registro (junto a 'fecha').
2. En la rama de caché caducada (d existe pero _vigente falso), añadir cabeceras If-None-Match / If-Modified-Since a 'cab' antes de self.sesion.get.
3. Si r.status_code == 304: reescribir el registro con 'fecha' nueva y devolver Respuesta(d['url'], d['estado'], d['texto'], True), sin pasar por es_bloqueo; contar el 304 en la métrica de A7.
4. Cuidar que 304 no se confunda con bloqueo y que los registros antiguos sin etag funcionen igual.
5. Prueba con http.server local en tests/test_http.py que devuelve 200 con ETag y luego 304.
6. Tras la siguiente completa leer el % de 304 por servicio.

**N9.81-E5** — Retroceso exponencial con aleatoriedad en http.py para 5xx y errores de red (hoy solo 503 de MusicBrainz y 429), sin dependencia nueva.

1. En Navegador.get, ampliar la condición del 503 (hoy 'r.status_code == 503 and musicbrainz.org in host') a todos los 5xx (500, 502, 503, 504) para cualquier host.
2. Calcular la espera como espera_503_seg * 2**intento * random.uniform(0.5, 1.5) con tope, en vez de espera_503 * intento; hacer lo mismo con espera_red en el except de requests.
3. Poner el tope y el factor aleatorio en data/config.yaml -> peticiones (patrón de A21).
4. Pruebas con 500/502/503 simulados en tests/test_http.py (fijar random.seed o parchear time.sleep).

**N9.81-B-R4** — Punto de control dentro de la fase: subir musicbrainz.json y cachés pequeñas a git al parar o periódicamente y marcar como parcial (no success) si se paró dentro de una fase (B.0-5, parada de 320 min).

1. Hecho (N9.84/A3, línea A): scraper.punto_control lanza la fase con manejador SIGTERM y sale con código 75 (punto_control.py).
2. Hecho: pipeline.rutas_punto_control sube cada persistencia.punto_control.cada_minutos las cachés cache_musicbrainz, cache_etiquetas_extra y cache_bandcamp (config.yaml:280-284).
3. Verificar: ninguna fase llama a punto_control.registrar(...); las cachés se vacían por los guardados periódicos de la fase (mb.guardar cada 50 discos), no por registrar.
4. Opcional: registrar(mb.guardar) en recoger.main y registrar(ex.guardar) en enriquecer.main para vaciado exacto al recibir TERM.
5. Mantener tests/test_persistencia.py (parada parcial, código 75, subida solo de estado y cachés pequeñas).

**N9.81-B-R8** — User-Agent con la URL pública del proyecto y la palabra «bot» (política de MusicBrainz, ListenBrainz y Wikimedia; G6).

1. Hecho: config.yaml identificacion.contacto_url y user_agent / user_agent_musicbrainz con la URL del repositorio (decisión del usuario, N9.84/A15).
2. Mantener tests/test_persistencia.py::test_el_user_agent_lleva_la_url_publica_como_contacto_y_nunca_un_correo.
3. Opcional: añadir la palabra «bot» al UA y a esa prueba (Wikimedia lo recomienda); hoy dice music-release-tracker/0.1 sin «bot».
4. Opcional: comprobación en scraper/validar.py que exija URL en ambos UA.

**N9.81-B-R10** — Contadores honestos: llamadas_reales frente a desde_cache por servidor en estado_fuentes.json (B.0-2: hoy los contadores cuentan también lo que sale de la caché HTTP).

1. Hecho: MusicBrainz._json cuenta llamadas_reales y desde_cache (musicbrainz.py:58-75) y recoger.py:459 los escribe en estado_fuentes.json → musicbrainz.
2. Hecho: Extras._contar separa reales y de_cache por servicio (enriquecer.py:59) y main los escribe en etiquetas_extra.
3. Mantener test_mb_cuenta_llamadas_reales_y_de_cache y test_e1_enriquecer_cuenta_reales_y_cache_por_servicio.
4. Pendiente: una comprobación en scraper/validar.py que lea llamadas_reales/desde_cache (hoy validar.py no los menciona).

**N9.81-B-E1** — Contadores llamadas_reales/cache por servicio en enriquecer, que validar lee y exige.

1. Hecho: Extras.reales y Extras.de_cache (Counter por servicio) en enriquecer.py:42-63.
2. Hecho: main escribe llamadas_reales y desde_cache en estado_fuentes.json → etiquetas_extra (enriquecer.py:474-475).
3. Mantener tests/test_escalonado_y_contadores.py::test_e1_enriquecer_cuenta_reales_y_cache_por_servicio.
4. Pendiente: comprobación en scraper/validar.py que lea ambos contadores.

**N9.81-B-E5** — enriquecer atómico y con punto de control en git cada N discos (G4, parada de 320 min).

1. Hecho: enriquecer escribe candidatos.json y estado_fuentes.json con guardar_json (enriquecer.py:470, 477).
2. Hecho: Extras.guardar() se llama cada 100 discos con guardar_json (enriquecer.py:51-57).
3. Hecho: pipeline sube periódicamente cache_etiquetas_extra (config.yaml:282).
4. Mantener las pruebas de R2 y R4 (tests/test_persistencia.py, test_menciones_rapidas.py).

**N9.81-B-C3** — Leer los artículos de Wikipedia por lotes con action=query (declarado en apis_documentadas): 1.400 lecturas pasan a ~70 y menos riesgo de bloqueo.

1. Hecho: textos_de_lote, lotes y main con la API por lotes de 20 (criticas_wikipedia.py:248-285 y 340-400).
2. Hecho: config.yaml criticas_wikipedia.api y apis_documentadas incluye https://en.wikipedia.org/w/api.php (decisión del usuario 13-dic).
3. Hecho: si el lote falla se lee el artículo uno a uno; el bloqueo para la fase.
4. Mantener tests/test_criticas_lote.py (4 pruebas).

**N9.81-D-D.1.1** — Informe no crítico: que un fallo de informe no pare la tubería (se anota «fallida · no crítica») y la web se siga generando.

1. Añadir en data/config.yaml → persistencia la lista `fases_no_criticas: [informe, referencias, auditoria]` (nada escrito en código).
2. En scraper/pipeline.py añadir función `es_critica(nombre, config)` leyendo esa lista.
3. En `_main`, rama `if r != 0:` del bucle de fases: si la fase no es crítica, poner estado `fallida_no_critica`, guardar y `continue` en vez de `return 1`.
4. Hacer que `pendientes()` y el cierre `terminada=True` traten `fallida_no_critica` como no bloqueante, pero que el código final del pipeline lo refleje en un aviso.
5. Prueba en tests/test_web_y_fases.py con una fase falsa que devuelve 1 y comprobación de que `web` corre después.

**N9.81-D-D.5.1** — Orden correcto: navegador antes de validar y auditoria, o ejecutar auditoria al final del paso de validación y subir docs/auditoria-mensajes.md.

1. En semanal.yml, paso «Validación automática», añadir `python -m scraper.auditoria` después de `python -m scraper.validar`.
2. Añadir docs/auditoria-mensajes.md y data/auditoria_mensajes.json al `git add -f` del paso.
3. Opcional: sacar validar y auditoria de FASES en pipeline.py y dejarlas solo al final.
4. Prueba en tests/test_workflow.py.

**N9.81-D-D.6.2** — Auditoria como fase no crítica y ejecutada al final del paso de validación.

1. Incluir auditoria en `fases_no_criticas` (D.1.1).
2. Ejecutarla al final del paso de validación (D.5.1).
3. Prueba con auditoria forzada a fallar.

**N9.81-A11** — Separar recoger en leer e interpretar y poner versión de esquema en candidatos/discos.

1. Dividir recoger.main (líneas 135-485): extraer la lectura (guardar_lectura/cargar_lectura en data/cache/lecturas) en una función leer() y el resto (_disco, _fusionar, emparejado) en interpretar().
2. Añadir opción '--solo-interpretar' en recoger.py que no abra red y use solo cargar_lectura con horas ilimitadas.
3. Añadir 'version_esquema' a las salidas candidatos.json y discos.json (_escribir en recoger.py) y subirlo cuando cambie la estructura.
4. Actualizar _huella/cargar_lectura para que la lectura guardada no dependa de las reglas de interpretación.
5. Prueba: cambiar una regla de data/config.yaml, reinterpretar sin red y comparar con la completa.

**N9.81-A6** — Volcado de MusicBrainz release-group como índice local para el emparejado de recoger (workflow volcados.yml, cola propia, resultado como asset de Release); la API solo para lo no resuelto.

1. Crear .github/workflows/volcados.yml (cola propia, 2 veces por semana) que descargue release-group.tar.xz y publique el índice como asset de Release.
2. En volcado_mb.py ampliar lineas_volcado/indexar para escribir el índice a disco (clave normalizar(titulo)|normalizar(artista)) y leerlo.
3. Añadir en MusicBrainz.buscar (musicbrainz.py) un camino previo: consultar el índice local y usar _elegir() sobre sus candidatos; solo si no resuelve, llamar a _buscar() (API).
4. En recoger.py pasar la ruta del índice desde data/config.yaml (nueva clave en rutas/enriquecimiento) y descargar el asset al inicio de la fase.
5. Contar en MusicBrainz.llamadas_reales las llamadas a la API para comparar antes/después.
6. Prueba: 500 candidatos, MBID índice vs API >= 98 %; ampliar tests/test_volcado_mb.py con índice y fallback.
7. Medir tiempo de recoger completa y llamadas a MusicBrainz.

**N9.81-A15** — User-Agent con contacto (URL pública del repositorio, nunca un correo) para MusicBrainz y Wikimedia. Estado: hecho (data/config.yaml -> identificacion).

1. Verificar identificacion.user_agent y user_agent_musicbrainz en data/config.yaml (URL del repositorio, sin correo).
2. Verificar que Navegador._ua usa user_agent_musicbrainz para musicbrainz.org y comprobar si Wikimedia (en.wikipedia.org, criticas_wikipedia.py) usa un UA con contacto.
3. Confirmar tests/test_persistencia.py::test_el_user_agent_lleva_la_url_publica_como_contacto_y_nunca_un_correo.

**N9.81-A18** — Cortacircuitos de red por servidor: tras N ConnectionError seguidos, el servidor se da por caído toda la ejecución.

1. En Navegador.get, en la rama except requests.RequestException (tras agotar reintentos_red), incrementar un contador de fallos seguidos por host; poner a cero cuando haya una respuesta.
2. Al llegar a persistencia/peticiones.fallos_seguidos_max (nueva clave en data/config.yaml) añadir el host a un dict hosts_caidos y lanzar una excepción nueva (p. ej. ServidorCaido) en llamadas posteriores, igual que hosts_bloqueados.
3. Hacer que las fases que capturan ConnectionError terminen en parcial (código 75) si todos sus servidores están caídos; pipeline._cerrar_parcial ya gestiona el código.
4. Prueba en tests/test_http.py con un host que no responde: la fase termina en < 2 min.

**N9.81-A21** — Constantes a data/config.yaml (reintentos y esperas de http.py, CADUCIDAD_DIAS, reintentos de git) y prueba que busca URLs de API en el código. Estado: constantes de http.py y pipeline.py hechas; las direcciones de API de otros módulos siguen en su código.

1. Verificar peticiones.reintentos_red, espera_red_seg, espera_503_seg, espera_429_seg, retry_after_max_seg y persistencia.* en data/config.yaml, leídos por Navegador.__init__ y pipeline._pers.
2. Confirmar tests/test_persistencia.py::test_la_configuracion_trae_todas_las_constantes_de_http_y_pipeline.
3. Revisar test_los_modulos_de_infraestructura_no_llevan_direcciones_de_servicios_escritas: ampliarlo si procede.
4. Mover a data/config.yaml las URL base de API que siguen en el código (API_MB en artistas.py y musicbrainz.py, BASE en universo.py).
5. Mantener la prueba que busca URLs de API en scraper/*.py y falla si aparecen.

**N9.81-A22** — Detectar caída de una fuente: items frente a la media de las últimas 4 lecturas, y avisar.

1. En recoger.py, al escribir data/estado_fuentes.json, guardar por fuente un historial corto (últimos 4 recuentos de items).
2. Añadir en validar.py una comprobación que compare el recuento actual con la media de las últimas 4 lecturas y avise si cae más de un umbral (data/config.yaml -> validacion).
3. Incluir el aviso en el resumen de semanal.yml (paso Resumen, tabla de fuentes con problemas).
4. Prueba con lecturas de ejemplo en tests/test_validar.py.

**N9.81-A9** — Solapar fases por servidor (cubo de fichas por host, hilos con límite por host; E4 sustituye asyncio por hilos) una vez hechos A6 y A8. Estimado 10-20 % tras el volcado; hoy sin medir.

1. Definir en data/config.yaml qué fases usan servidores disjuntos y pueden solaparse (p. ej. criticas con Wikipedia frente a enriquecer con Deezer).
2. Ejecutar el planificador de pipeline._main con un pequeño grafo de dependencias de datos en vez de la lista lineal FASES.
3. Asegurar que el candado por host de Navegador (_esperar) se comparte entre fases solapadas: hoy cada fase es un proceso con su Navegador; decidir si pasa a un cubo de fichas global (fichero de bloqueo) o se solapan solo fases de hosts distintos.
4. Ajustar estado, punto de control y SIGTERM para varios hijos (_hijo es único).
5. Medir la completa antes y después con data/metricas_carga.json (A7).

**N9.81-E4** — Cubo de fichas por servidor con hilos (no asyncio): sustituye la formulación de A9 por 'hilos con límite por host; fases de servidores distintos se solapan'. Anotar en A.4.2 que httpx/aiohttp se midieron y no aportan.

1. Generalizar Navegador._esperar (candado por host con intervalo mínimo) a un cubo de fichas por host, compartido por varios hilos de la misma ejecución.
2. Mantener ThreadPoolExecutor en las fases (hilos_fuentes, hilos_musicbrainz, hilos_enriquecer ya existen en data/config.yaml) y no introducir asyncio.
3. Redactar en docs/arquitectura.md la nueva formulación de A9 y anotar en A.4.2 que httpx/aiohttp no aportan (M3: hilos = asíncrono, +-3 %).
4. Ampliar tests/test_http.py::test_ritmo_con_hilos_nunca_baja_del_intervalo con dos hosts simulados de ritmos distintos: el total es el del más lento.

**N9.81-E13** — Corregir D.1 ('util.similitud usa rapidfuzz'): util.py usa difflib. Hecho en la propia sección E.

1. Comprobar en scraper/util.py que similitud() usa difflib.SequenceMatcher (hoy cierto).
2. Comprobar que la línea ~1618 de docs/arquitectura.md (D.1) ya dice que usa difflib y no rapidfuzz.
3. Sin trabajo pendiente; marcar la tarea como hecha.

**N9.81-D-D.7.3-2** — publicar.yml: usar superponer --excluir=data/cache/http/ para no descargar 127.000 ficheros.

1. Verificado: la línea ya lleva --excluir=data/cache/http/.
2. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.
3. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.

**N9.81-D-D.7.6-1** — aviso.yml: pasar head_branch/name/conclusion por env: en vez de interpolarlos en la orden.

1. Verificado: aviso.yml usa env NOMBRE, RAMA, CONCLUSION, URL, ID, REPO.
2. Añadir test si falta.
3. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.

**N9.300** — Los candidatos no se borran de `datos` (ramas.sincronizar los quitaba: data/candidatos/*.jsonl.gz no está en publicacion.datos_de_la_rama) y `recoger --incremental` sin candidatos FALLA con aviso en vez de convertirse en silencio en una carga completa (recoger.py:228).

1. 21-dic: hecho en código (patrón data/candidatos/* y incremental exige candidatos); falta Pruebas verdes y comprobarlo en una carga real; la primera carga debe lanzarse con modo completa.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 01 §11 #1 candidatos persistentes y fallar sin ellos; 06 §7 #1 datos_de_la_rama conserva data/candidatos; ea-02 N9.201 sincronizar conserva candidatos y .db.zst; 07 N9.135 (parte: nada de data/candidatos fuera de git).

**N9.301** — Punto de control completo: las rutas que sube derivan de `contratos.yaml.escribe` (hoy una lista manual olvidó 11 ficheros, entre ellos los 7 de artistas), y enriquecer y artistas registran vaciadores al recibir SIGTERM (punto_control.py hace os._exit(75): no corren los finally).

1. 21-dic: hecho en código (registrar_guardado, rutas derivadas de contratos, artistas registra sus 7 ficheros); falta Pruebas verdes y medir en una carga real; kill -9 no se cubre (N9.304).
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 02 §9 #2 enriquecer registra su vaciador; 04 §6 bloque 1 #1-5 y prueba estática (artistas en el punto de control y vaciadores); 04 faltan 1-2 artistas-persistir y artistas-vaciadores; 06 §7 #2 y #4 punto_control.caches ampliado y registrar vaciadores; ea-02 N9.213 punto_control.caches desde contratos.escribe; ea-01 N9.207 (mitad) punto_control.py:84 os._exit; 07 N9.144 vaciadores de enriquecer y artistas.

**N9.302** — Reanudación segura: caducidad_ejecucion_dias 7 y renovada en cada reanudación (hoy 3 días desde el inicio); el relanzado conserva fases/solo/fechas; las cargas se lanzan con ref=main y se corrige CLAUDE.md §8 (la caché de Actions no se ve entre ramas).

1. 21-dic: hecho en código (caducidad 7 días renovada, relanzado con parámetros, CLAUDE.md §8 ref=main); falta Pruebas verdes y una carga real.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 06 §7 #3 caducidad_ejecucion_dias; 06 §7 #6 ref=main y CLAUDE.md §8; ea-01 N9.204 relanzado conserva fases/solo/fechas; 06 ausentes 3, 8 y 10.

**N9.303** — semanal.yml: guardar la caché antes de validar, timeout propio de la validación, sincronizar .github desde main sin commit (X132 y 3 comprobaciones leen workflows viejos), auditoría después de la validación final y subida de sus ficheros, `concurrency: queue: max`, actionlint y zizmor con línea base.

1. 21-dic: hecho en código (caché antes de validar, tope de validación, auditoría tras validar, .github de main, queue max, lint); falta ejecutar en GitHub y rellenar data/lint_workflows_base.txt quitando la marca SIN_LINEA_BASE.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-01 N9.201 queue: max; ea-01 N9.202 actionlint y zizmor; ea-07 N9.207 actionlint en pruebas.yml; 05 §7 #3 sincronizar .github sin commit; 05 §7 #4 auditoría tras la validación final; 06 §7 #5 (parte) guardar caché antes de validar y timeout de validación.

**N9.304** — Prueba de corte y reanudación de todas las fases (SIGTERM y SIGKILL × 14 fases × 3 puntos, remoto git bare local, hash final igual al de una ejecución sin cortes, ninguna petición repetida). Fusiona N9.81-E11, N9.102-P8 y N9.103-7.12. Es la puerta antes de cualquier carga larga.

1. 21-dic: tests/test_corte_reanudacion.py escrito (fases de juguete con los 14 nombres, orquestador real con --git sobre remoto bare, SIGTERM y SIGKILL, hash igual, sin repetir, sin pérdida con SIGTERM; 78 s en local; comprobado que falla si una fase no registra su guardado). Falta: verde en GitHub y probar con las fases reales (modo humo).
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-01 N9.207 P8 con SIGKILL; ea-07 N9.205 prueba de corte por fase; 06 §6 diseño de P8 y §7 #11; 04 §5 pruebas 2-3 corte y reanudación de artistas.

**N9.305** — Ningún test escribe en data/ ni en site/ reales (hoy test_busqueda_inversa.py:116 pisa data/busqueda_inversa.json): NOVEDADES_RAIZ temporal por defecto en conftest, guardia de hashes de data/, site/ y docs/ al final de la sesión y pytest-socket.

1. 21-dic: guardia de ficheros versionados y pytest-socket; falta ver en GitHub que ningún test necesita red; la raíz temporal por defecto queda pendiente.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 02 §9 #1 tests que escriben en data/; ea-05 N9.2510 tests no escriben busqueda_inversa.json; ea-07 N9.201 guardia de escritura; ea-07 N9.202 pytest-socket.

**N9.306** — Robustez de mapear y clasificar: el tope --max de mapear solo para Wikidata (hoy deja 392 pendientes sin reglas gratuitas), try/except por etiqueta capturando Prohibido, cierre de N9.81-C-T-C1 (consolidación protegida, contador y comprobación en validar).

1. 21-dic: hecho en código; falta Pruebas verdes y una carga real.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 03 §7 #1 mapear --max solo Wikidata; 03 §7 #2 try/except por etiqueta y Prohibido; 03 §7 #3 consolidación protegida (C1); ea-04 N9.233 (parte) try/except por etiqueta.

**N9.307** — enriquecer: try/except por disco (pool.map sin protección tumba la fase), escribir candidatos cada 2.000 discos con escritura atómica, refrescar entradas TheAudioDB con f=="0", Discogs a 1,1 s si hay DISCOGS_TOKEN, Bandcamp sin contar lecturas de caché contra el tope y con caducidad en errores.

1. 21-dic: hecho en código; falta Pruebas verdes y medir en la próxima carga (Discogs a 1,1 s sin 429, discos_con_error).
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 02 §9 #3 try/except por disco y candidatos cada 2.000; 02 §9 #5 TheAudioDB f==0 y Discogs 1,1 s; 02 §9 #6 (parte) bandcamp sin contar caché.

**N9.308** — portadas: fase no crítica; topes altos (propias_max_por_ejecucion, variantes) y política de variantes (no generar -1000 de Deezer; 800 px solo para CAA y revistas); robots.txt y pausa por host en copiar_propias (hoy 8 hilos sin robots); `portadas --seco`; alarma de 1 GB de Pages en validar; condiciones de Deezer (C8) resueltas antes de seguir copiando.

1. 21-dic: hecho en código salvo copiar_ext sin robots, tope 3000 s frente al timeout del job y la condición C8 de Deezer; falta Pruebas verdes y --seco sobre datos reales.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 05 §7 #1 portadas en fases_no_criticas; 05 §7 #2 topes y variantes; 05 §7 #8 copiar_propias robots y pausa por host; 05 §7 #9 portadas --seco; 05 §4 falta 2 política de variantes; 05 §4 falta 1 alarma de Pages (parte); 05 §4 falta 9; ea-06 N9.2202 política de variantes y tope de site/img; ea-06 N9.2210 / 03 C8 condiciones de Deezer sobre imágenes; 05 §4 falta 4 «cero datos» en portadas y web (existe D.1.2).

**N9.311** — mbid de los radares en `Item` y consulta por gid en recoger.py:462 (hoy se ignora y se busca por nombre; el 42 % de los candidatos aceptados vienen solo de radares). Sube la versión en contratos.yaml.

1. 21-dic: Item.mbid, MusicBrainz.por_gid, enriquecer_mb prueba el gid antes que el nombre; tests/test_n9311_mbid_radares.py (5). Falta: medir el efecto real en una carga.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 01 §11 #2 mbid de radar al Item; ea-03 N9.201 Item.mbid_rg y consulta por gid.

**N9.312** — Volcado de artistas como fuente primaria de ficha y discografía: extractor genérico (data/volcados.yaml) sobre artist.tar.xz (1,78 GB) y release-group.tar.xz, índice a nuestros ~12.500 MBID guardado en datos, índice local de nombre+alias para los 2.102 sin MBID. Une N9.134 y N9.81-C-T-A9. Medido: 4-12 min de CPU extrapolados; falta medir MB/s del runner.

1. 21-dic: extractor genérico (data/volcados.yaml), IndiceArtistas, `volcado_mb artistas`, artistas usa el índice antes que la API, workflows volcados/semanal; tests/test_n9312_volcado_artistas.py (7). Falta: lanzar volcados.yml forzar para medir MB/s y ≥99 % de coincidencia con la API en 300 artistas; guardar el índice en `datos`; validar.py de equivalencia; decidir por_nombre en resolver_nombres.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-03 N9.205 índice de artistas; ea-03 N9.207 volcados.yaml genérico; ea-08 N9.201 extractor de artistas y release-group; ea-08 N9.202 artistas lee primero el índice; ea-08 N9.203 nombres sin MBID con índice local; ea-08 N9.204 medir MB/s del runner; ea-08 N9.208 índice reducido en la rama datos; 04 §6 bloque 3 #12-16 volcado_artistas y equivalencia; 04 §4 N9.81-C-T-A9 ≡ N9.134.

**N9.313** — artistas por subpasos: estado_artistas.json con huella y presupuesto en minutos por subpaso (fama, popularidad, nombres, fichas, parecidos, biografías), el bucle de fichas retoma sin repetir, `fallo` solo con 404 (no con 503), orden determinista, medir latencia por petición, popularidad_estado.json subido. Parte principal de N9.133.

1. 21-dic: scraper/artistas_estado.py (estado_artistas.json: huella, peticiones y pendientes por subpaso; Plazo en minutos), 7 subpasos envueltos, 404≠5xx, orden (-discos, mbid), corte tras 30 fallos seguidos; tests/test_n9313_artistas_subpasos.py (13). Falta: Pruebas verdes en GitHub y ajustar los minutos (20,20,60,30,90,60,30: estimación) con metricas_artistas.json de una carga real.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 04 faltan 3 presupuesto por subpaso; 04 faltan 4 fallo solo con 404; 04 faltan 5 latencia por petición; 04 faltan 8 orden determinista; 04 §6 bloque 2 #8-9 Plazo y estado_artistas.json; 04 §4 partir N9.133 en dos.

**N9.314** — Wikidata por SPARQL en lotes de 300-500 QIDs (de ~12.500 peticiones a ~35; tamaño de lote sin verificar) y parecidos de ListenBrainz en carril propio con presupuesto y guardado incremental (plan B local por tags o miembros).

1. 21-dic: Wikidata por SPARQL en lotes (artistas.biografia.sparql.lote=300, SIN VERIFICAR; robots de query.wikidata.org sin comprobar), parecidos en hilo propio con plan B local; mismos tests. Falta: probar un lote real de 300 en una Action y usar campos_sparql para país/inicio.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-08 N9.205 Wikidata SPARQL en lotes y biografías con el sitelink de la misma consulta; ea-08 N9.207 parecidos en carril propio.

**N9.315** — ListenBrainz fresh-releases con days=90 (hoy 7 días por petición; respuesta de 33,7 MB que no debe ir a la caché HTTP) y huella de lectura sin la fecha de hoy (una reanudación tras medianoche UTC relee todo).

1. 21-dic: ListenBrainz days=90 sin guardar en caché HTTP, huella de lectura sin fecha de hoy; tests/test_n9315_listenbrainz_huella.py. Falta: comprobar que la API acepta days=90 con past/future; carga real.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-03 N9.204 LB con 90 días y sin caché HTTP; 01 §11 #10 (parte) huella sin fecha.

**N9.316** — Limpieza de MusicBrainz y HTTP: «no encontrado» con volcado caduca escalonado (hoy ~8.000 búsquedas a la vez en cada volcado nuevo), enfriamiento global por 503 y Retry-After, estado por intento (63 % de intentos perdidos), User-Agent y robots (grupos por nombre de bot, 5xx = no leer), estado «caída» real.

1. 21-dic: enfriamiento global por 503/429 con Retry-After, «no encontrado» tras volcado escalonado, token de robots; tests/test_n9316_mb_http_limpieza.py (4). Falta: guardar el estado de cada intento a MusicBrainz (63 % perdidos) y el estado «caída» (lectores.py:293).
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 01 §11 #3 no encontrado + volcado escalonado; 01 §11 #7 enfriamiento global por 503; 01 §11 #9 token de producto de robots, robots 5xx, Caida real.

**N9.317** — Estimador de tiempo medido: guardar unidades hechas y totales por fase, calcular el restante con el ritmo reciente y comparar con lo real al acabar; prueba de humo con el mismo SHA de código antes de cada carga larga; métricas por fase en GITHUB_STEP_SUMMARY.

1. 21-dic: estimador (estado.py: registrar_unidades, ritmo_reciente, estimar_restante, desviacion_pct), tabla por fase en GITHUB_STEP_SUMMARY, humo_vigente; tests/test_n9317_estimador.py. Falta: que semanal.yml exija humo_vigente antes de una carga larga.
2. 21-dic (seguimiento): punto_control.volcar_unidades(hechas, total, clave) escribe `unidades` en NOVEDADES_METRICAS_FASE (suma claves, máx. cada 5 s, conserva lo que vuelca instalar_metricas); lo llaman enriquecer (candidatos), recoger (fuentes leídas y discos MB), mapear (etiquetas Wikidata) y artistas (cada subpaso, y progreso de fichas); pipeline.py ya lo copiaba a la fase; tests/test_n9317_unidades_fases.py. Falta: ver en GitHub que la tabla del resumen sale con las unidades de una carga real.
3. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 07 N9.139 estimador de horas restantes; ea-07 N9.206 estimador medido; ea-01 N9.205 (parte) métricas por fase en el step summary.

**N9.318** — Campo `prueba:` ejecutable en cada tarea y `python -m scraper.tareas --auditar`: una tarea hecha exige una prueba que pase (102 de 139 hechas no tienen evidencia); cerrar con evidencia las «hecha en código» desfasadas (≈60 identificadas en los informes).

1. 21-dic: hecho en código: campo `prueba:` (nodo de pytest o lista), `python -m scraper.tareas --auditar [--ejecutar]`, y la comprobación de forma falla si una tarea hecha no tiene prueba salvo las 139 ya hechas, en data/tareas_sin_prueba.yaml. Falta: ir poniendo `prueba:` a las hechas desfasadas (y quitarlas de la lista) y lanzar --ejecutar en GitHub.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 07 N9.142 cerrar con evidencia las en_curso; ea-07 N9.203 campo prueba y --auditar; 01 §11 #12 cerrar hechas y duplicadas; 03 §7 #4 cerrar tareas ya hechas.

**N9.319** — Medida de la muestra ciega con intervalo de Wilson al 95 % y doble pasada independiente con kappa; muestra estratificada también por año. La VARA del 85 % (exacta 69,4 % / principal 89,2 % / F1 0,88) la decide el usuario: no se cambia sin su decisión.

1. 21-dic: hecho en código: la medida de la muestra sale con su intervalo de Wilson 95 % (muestra_de_referencia y acierto_jerarquico), columna esperado_2 (2.ª pasada) con kappa de Cohen en clasificacion_metricas.doble_pasada, y el relleno de la muestra nueva se reparte por año. Falta: que alguien haga la 2.ª pasada (rellenar esperado_2) y ver el kappa; la vara (65 %) no se toca.
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-04 N9.230 intervalo de Wilson; ea-04 N9.235 doble pasada y kappa; ea-04 §7 estratificar por año.

**N9.321** — Reseñas: es_resena con lista blanca (2 falsos positivos reales), webs vetadas recordadas, índice local por revista (descargar posts y casar en memoria: coste ∝ posts, no discos×revistas), búsqueda dirigida por oyentes del disco, nota normalizada por medio y bayesiana, denominador de cobertura configurable (decisión del usuario: universo «con señal» 8.008 discos = 45,9 %).

1. 21-dic: hecho: es_resena con lista blanca (config busqueda_inversa.es_resena_blanca, pisable por revista), webs vetadas recordadas (_vetada|id, vetada_dias), índice local por revista (modo indice: posts en data/cache/indice_revistas, retomable, casado en memoria; prueba tests/test_resenas_indice.py: 954 reseñas con ≤30 peticiones).
2. Falta: búsqueda dirigida por oyentes del disco, nota normalizada por medio y bayesiana (no tocadas), medir en la Action el acierto real por revista (la lista blanca puede bajar el recall: ajustar por revista con busqueda_inversa.es_resena_blanca: []).
3. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-05 N9.2501 denominador con señal; ea-05 N9.2502 es_resena con lista blanca; ea-05 N9.2503 índice local por revista; ea-05 N9.2504 dirigida por oyentes; ea-05 N9.2506 nota_10 con bestRating y agregada bayesiana; ea-05 N9.2509 webs vetadas recordadas; 02 §9 #4 (parte) webs vetadas y es_resena.

**N9.323** — Escalable y configurable: las fases en data/fases.yaml con depende/lee/escribe/particiones en lugar de la lista fija FASES (pipeline.py:41-48); importlib por nombre; orden topológico con graphlib; una fase nueva = un módulo + una entrada YAML.

1. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-01 N9.206 DAG de fases (depende en contratos); ea-01 §7 N9.210 FASES a data/fases.yaml.
2. 21-dic: HECHO: data/fases.yaml (modulo/args/depende; lee/escribe/particiones opcionales) y scraper/fases.py (graphlib estable, importlib/find_spec); pipeline.FASES = cargar_fases() (sin YAML usa la lista de siempre: mismo orden y argumentos); almacen._leer_contratos completa con lee/escribe del YAML; prueba tests/test_fases_yaml.py. FALTA: Pruebas en GitHub y comprobar en la carga real; `particiones` solo se lee (N9.324).

**N9.325** — Entidades nuevas sin tocar el núcleo (sellos discográficos): data/entidades.yaml con tabla genérica y migraciones numeradas, escribir_entidad en la web (índice, ficha, página, sitemap, presupuesto), label.tar.xz (177 MB) y Discogs labels.xml.gz (88 MB) como primeras fuentes; plantilla probada «añadir una entidad».

1. 21-dic: HECHO: data/entidades.yaml (sello, sin datos), migración 5 `entidad` en almacen.py (solo añade) con escribir/leer/contar_entidad, scraper/web/entidades.py (índice, ficha, datos, sitemap, presupuesto; enganchado en principal.main, no escribe sin registros), plantilla en docs/arquitectura.md, prueba tests/test_entidades.py. FALTA: lectores de label.tar.xz y labels.xml.gz (sin escribir datos reales), contrato en contratos.yaml, enlace desde la web
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.212 entidades en entidades.yaml; ea-03 N9.208 lista de sellos (Discogs y label.tar.xz); ea-01 §7 N9.213 plantilla «añadir una entidad»; ea-06 §7 escribir_entidad.

**N9.485** — Web con servidor y base de datos (docs/arquitectura.md, N9.485): piloto de búsqueda y géneros con Cloudflare Workers + D1 en plan gratuito, con los ficheros actuales como respaldo.

1. Hecho: comparación, límites y medida con los 18.056 discos
2. Hecho: prototipo en servidor/ sin conectar a la web; 120 de 121 consultas dan lo mismo que la web
3. Falta: visto bueno del usuario, su cuenta gratuita de Cloudflare y su clave como secreto del repositorio
4. Piloto de búsqueda y géneros; medir; decidir si se pasan también fichas y artistas

**N9.81-B-R5** — Identificación local con el volcado de release-group de MusicBrainz y API solo para lo que falte y para completar (2-4 h de espera por oleada pasan a minutos).

1. Existe solo el prototipo scraper/volcado_mb.py (lineas_volcado, nombre_credito, indexar) con tests/test_volcado_mb.py; recoger no lo usa.
2. Crear .github/workflows/volcados.yml que baje release-group.tar.xz del directorio vigente y publique un índice reducido (título, artista, tipo, fecha, MBID) como asset.
3. Añadir clave de config (p. ej. recogida.volcado_mb) con la ruta o URL del índice reducido; sin datos en el código.
4. En MusicBrainz.buscar() consultar primero el índice con _elegir y llamar a _buscar() solo si no hay pareja; completar() sigue usando la API.
5. Escribir prueba: pareja exacta del índice evita la llamada a nav.get; sin pareja cae a la API.
6. Medir en una carga real llamadas a la API antes/después (llamadas_reales) y exactitud contra los ya emparejados.

**N9.81-B-R7** — Conservar lo ya leído cuando una fuente se bloquea a mitad de lectura y marcarla parcial en lugar de descartar los items (G5).

1. Ver leer_fuente (lectores.py:515): al capturar Bloqueado crea ResultadoFuente(id,'bloqueada') vacío y pierde res.items.
2. Hacer que leer_texto, leer_rss y leer_sonda acumulen en un ResultadoFuente compartido y que leer_fuente conserve res.items al capturar Bloqueado.
3. Añadir el estado 'parcial' a ResultadoFuente.estado y tratarlo en recoger.cargar_lectura (no se reutiliza como ok) y en validar.fuentes_estado.
4. Mantener la regla de parar y avisar: hosts_bloqueados sigue impidiendo nuevas peticiones al host.
5. Escribir prueba en tests/test_lectores.py con nav_falso que lanza Bloqueado en la página 3.

**N9.81-B-R9** — robots.txt: guardarlo en disco con caducidad de 24 h y tratar 5xx/401/403 del propio robots.txt como «no leer» (G7, falla abierto).

1. En Navegador._permitido (http.py:131) distinguir 404/410 (todo permitido) de 5xx/401/403 (no leer) según RFC 9309.
2. Guardar el texto de robots.txt en la carpeta de caché (p. ej. dir_cache/robots) con fecha y reutilizarlo 24 h; la caducidad sale de config.yaml → peticiones.
3. Mantener la excepción para apis_documentadas.
4. Añadir a tests/test_http.py casos con SesionFalsa: 503, 403, 404 y 200 con HTML.
5. Comprobar con validar.robots_activo que sigue activo y medir cuántas fuentes pasan a Prohibido.

**N9.81-B-R11** — No guardar en data/cache/http las URLs de musicbrainz.org/ws/2/ porque musicbrainz.json ya es la caché (G9: dos copias de lo mismo, menos ficheros en git).

1. Añadir a config.yaml → peticiones una lista (p. ej. sin_cache_http: [https://musicbrainz.org/ws/2/]).
2. En Navegador.get (http.py:165) no leer ni guardar en dir_cache las URLs que empiecen por esa lista.
3. Comprobar que MusicBrainz._json sigue funcionando sin la caché HTTP (musicbrainz.json cubre búsquedas y artistas).
4. Escribir prueba en tests/test_http.py con SesionFalsa: la URL de MusicBrainz no crea fichero en dir_cache.
5. Valorar el ahorro de ficheros en data/cache/http (cifra de 127.357 sin repetir).

**N9.81-B-R12** — Mover a config.yaml lo que está escrito en el código: pesos de _elegir, límites de página, reintentos de red (regla «todo configurable»).

1. Parcial: http.py ya lee reintentos_red, espera_red_seg, espera_503_seg, espera_429_seg y retry_after_max_seg de config (N9.84/A21, test_las_esperas_y_reintentos_de_red_salen_de_la_configuracion).
2. Mover a config los pesos 0,6/0,4 y los bonus 0,02/0,01 de MusicBrainz._elegir (musicbrainz.py:123-125) y limit=8/limit=50 (líneas 132, 141, 159).
3. Mover TOPE=500 y POR_PAGINA=100 de radar.py y limit=50 del álbum de Deezer.
4. Mover el umbral 0,86 de enriquecer.py (líneas 131, 172, 182, 257, 308) a una clave única.
5. Prueba que cambia un valor en la config y comprueba el efecto en _elegir y _paginas.

**N9.81-B-E2** — TheAudioDB solo a los artistas que MusicBrainz y Deezer no resolvieron y reparto equitativo del tope por carga (orden por última consulta), en vez de consumirlo siempre los primeros discos (44 min, 72 % de respuestas vacías).

1. En enriquecer.procesar (enriquecer.py:395) llamar a Extras.theaudiodb solo si el artista no tiene etiquetas de MusicBrainz (mb['art:...']) ni de Deezer.
2. Ordenar los discos pendientes de TheAudioDB por fecha de última consulta (guardar fecha en la caché tadb:) para repartir theaudiodb.max_por_carga (config.yaml: 1200).
3. Mantener el tope y el intervalo de 2,2 s de www.theaudiodb.com.
4. Escribir prueba: con tope pequeño, dos ejecuciones consultan artistas distintos.
5. Comparar con_subgenero_tras_extra y minutos de la fase antes/después.

**N9.81-B-E3** — Wikidata por lotes: wbgetentities con hasta 50 ids por llamada en vez de 13 llamadas por artista.

1. En Extras.wikidata (enriquecer.py:84) reunir los ids P136 del artista y pedir todas las etiquetas con una sola llamada wbgetentities&ids=Q1|Q2|..., en lugar de _etiqueta_wd por id.
2. Guardar cada etiqueta en wdl:<Q> como ahora para no romper la caché existente.
3. Respetar el intervalo de wikidata.org (2,0 s) y el tope de 50 ids.
4. Escribir prueba con _json simulado: una sola llamada y mismas etiquetas que el camino antiguo (tests/test_origen_wikidata.py).

**N9.81-B-E4** — Decidir y anotar si la clave pública 123 de TheAudioDB puede usarse en una web pública (leer sus términos) o sustituirla.

1. Leer los términos de uso de TheAudioDB sobre la clave de prueba 123 (no verificado hoy).
2. Registrar la decisión del usuario (OK necesario si se sustituye) como sección en docs/arquitectura.md (no crear documento nuevo).
3. Si se sustituye: sacar la clave 123 de enriquecer.py:305 a config.yaml (enriquecimiento.etiquetas_extra.theaudiodb).
4. Si se deja fuera: poner theaudiodb.activo a false o usar alternativas (etiquetas MusicBrainz, ListenBrainz).

**N9.81-B-E6** — Aviso si un servicio devuelve vacío en más de X % de una carga (formato cambiado): hoy {}/[] sin aviso.

1. En Extras._contar (enriquecer.py:59) distinguir respuestas 200 sin el campo esperado y contarlas por servicio (p. ej. vacias).
2. Escribir vacias en estado_fuentes.json → etiquetas_extra junto a llamadas_reales.
3. Añadir comprobación en scraper/validar.py con umbral en data/config.yaml → validacion que dé aviso si vacias/llamadas_reales supera el umbral.
4. Registrar el requisito en data/requisitos.yaml.
5. Prueba con Extras y _json simulado devolviendo {}.

**N9.81-B-E7** — El 404 de Discogs también se guarda ([] con caducidad) para no repetirse cada día.

1. En Extras._discogs_estilos (enriquecer.py:137) y discogs (línea 112) distinguir 404 de error de red: _json devuelve None para ambos.
2. Hacer que _json devuelva el estado (o anotar r.estado == 404) para poder guardar cache[k] = [] con fecha en 404.
3. Añadir caducidad configurable (config.yaml → enriquecimiento.etiquetas_extra.discogs) a esa entrada.
4. Escribir prueba en tests/test_discogs_nota_usuarios.py: 404 se guarda, 5xx no.

**N9.401** — radar_deezer más rápido y seguro: 4 hilos con el mismo cubo de fichas (0,25 s entre inicios), escritura atómica, `radar_deezer.json` dentro del punto de control, y el presupuesto de 4.000 peticiones cuenta solo las de red (hoy 31 min con 1 hilo). Va después de la decisión de Deezer (N9.322).

1. Origen: informe 01-recoger §11 #5 y §0 falta 11 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.402** — `wp_rest` en louderthanwar y psychedelicbaby (si su robots.txt lo permite: una petición en vez de recorrer páginas con crawl-delay largo); hoy son 48 y 50 min de la primera carga completa.

1. Origen: informe 01-recoger §11 #6 y §0 falta 10 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.403** — recoger no pierde lo ya leído: capturar el fallo por disco (emparejado), por página (rss/wp_rest) y por artista (radar MB), conservar lo leído al bloquear (N9.81-B-R7) y emparejar primero lo que más valor tiene (radares con mbid, ventana reciente).

1. Origen: informe 01-recoger §11 #8 y §0 falta 6 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.405** — `completar` de MusicBrainz con tope y caducidad: créditos 300 por carga (≈57 cargas para todo con ese tope) y fallidos con caducidad; decidir si se sube el tope o se acepta hacerlo en incrementales (unifica N9.100 y N9.103-2.5).

1. Origen: informe 01-recoger §11 #11; 02-enriquecer-criticas §7 (N9.100 ≡ N9.103-2.5) (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.406** — Fuentes frenadas por términos o robots que hay que decidir con el usuario: Loudwire («uso automatizado», vetos de IA), robots de Deezer (`Disallow: /*`), Heavy Harmonies, y corregir el motivo de AOTY/Metacritic en fuentes.yaml («términos/desafío», no `robots`). Nada se salta: se registra la decisión.

1. Origen: informe 01-recoger §9 (cumplimiento: F1-34/45, F2-21, F3-38, F1-04/05, N9.106-A7) (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.407** — Medir el embudo de radar_listenbrainz con `universo_mb.json`: 28.922 candidatos de los que se descartan miles; probar el filtro de dos etiquetas de la taxonomía antes de convertir en candidato (decisión de producto: afecta a la cobertura, medir primero).

1. Origen: informe 01-recoger §3 D2 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.408** — Ampliar el volcado de `universo.py` a las tablas release, release_label, label, language y portada de Cover Art Archive, para tener sellos, idioma y portada sin llamar a la API.

1. Origen: informe ea-03-recogida N9.206 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.409** — Lectura de fuentes por (fuente, año): cambiar `desde_anio` no invalida las lecturas de otros años y la huella no lleva la fecha de hoy (complementa N9.315 para escalar a 5-10 años).

1. Origen: informe ea-03-recogida N9.210 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.410** — Registro de lectores por decorador o por tipo (incluidos los radares): añadir un lector de prueba sin editar `leer_fuente`, y cada fuente declara su `ritmo_seg` y host (el limitador por host es configuración, no código).

1. Origen: informe ea-03-recogida N9.211; ea-01-orquestacion §7.3 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.411** — Pruebas de escala del volcado: 100.000 MBID sintéticos sobre el trozo de 80 MB (tiempo del filtro casi constante, tamaño del índice por artista estable) y una ejecución manual con `volcados.desde_anio: 2016` que escribe filas, MB y tiempos en el resumen del job.

1. Origen: informe ea-03-recogida N9.212; ea-08-artistas N9.210 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.413** — Config del enriquecido fuera del código: URL con la clave pública 123 de TheAudioDB, días de Tidal (60/14) y umbrales de similitud 0,86 pasan a `data/enriquecimiento.yaml`; además, buscar por id antes que por texto, tratar el idioma y poner un cortacircuitos por fuente que falla.

1. Origen: informe 02-enriquecer-criticas §8 y §7 (N9.103-2.9, 2.10, 2.13, 2.14) (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.416** — Términos de las fuentes de enriquecido sin leer: TheAudioDB (clave pública 123, anotar la decisión E4 en arquitectura.md), fanart.tv y Last.fm; registrar `terminos:` con fecha y enlace. Si no permiten el uso, se quitan.

1. Origen: informe 02-enriquecer-criticas §7 (N9.81-B-E4); ea-08 §8 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.429** — Clave gratuita de Last.fm (0 €) y medir su aporte a los 35 discos pobres de etiquetas. Requiere que el usuario cree el secreto `LASTFM_KEY` en el repositorio (nunca en el chat).

1. Origen: informe ea-04-clasificacion N9.238 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N0.26** — Clasificación: la muestra ampliada (93 con respuesta) da 84,9 % de acierto (mínimo 85 %). Dos causas: (1) pop, K-pop y EDM entran en synthdark, rock o blues por etiquetas como «electropop» o «synth-pop» aunque sus otras etiquetas digan k-pop, edm o r&b; (2) nombres de grupos parecidos usados como etiqueta añaden subgéneros que no son del disco (AFI, Dead or Alive). Arreglar sin crear subgéneros y sin bajar la precisión de la muestra anterior

1. HECHO 11-dic: regla de géneros ajenos (taxonomia.yaml: generos_ajenos, ajenos_ratio 3, ajenos_min 4; tests/test_generos_ajenos.py): quita ~100 discos de hip hop, K-pop o EDM; acierto de la muestra 84,9 → 88,2 %; falta ver el efecto en la carga real
2. Listar los 14 errores de la muestra (docs/validacion.md) y su causa
3. Regla: una etiqueta que es nombre de artista no cuenta como género
4. Repetir la muestra tras la carga

**N9.81-C-T-C4** — Guardar `version_reglas` (hash de taxonomía + mapeo + config de reglas) en data/estado_fuentes.json y en cada disco.

1. Añadir en clasificar.py una función version_reglas(tax, mapeo, config) que haga sha1 de json ordenado de tax.alias/tax.genericas/tax.reglas, de las filas del mapeo (etiqueta, subgenero) y config['reglas'].
2. En main(), calcular el hash tras cargar_mapeo y guardarlo en d['version_reglas'] de cada disco de `quedan` y en estado_fuentes.json (ruta rutas['estado_fuentes']).
3. Añadir en validar.py una comprobación que cuente discos con version_reglas distinto del de estado_fuentes.json y avise.
4. Test en tests/test_clasificar.py: dos Taxonomia con un alias distinto dan hashes distintos.

**N9.81-C-T-C5** — Sacar PESOS, el tope 40, el troceo (_trocear) y el desempate a data/taxonomia.yaml → reglas (regla «todo configurable»).

1. Mover el diccionario PESOS de clasificar.py a data/taxonomia.yaml reglas.pesos_origen (ya existe; dejar sin valores por defecto en código y fallar si falta).
2. Añadir reglas.etiqueta_max_caracteres: 40 y sustituir `len(n) <= 40` en clasificar_disco.
3. Añadir reglas.separadores_etiqueta (regex) y usarlo en _trocear en lugar del literal.
4. Añadir reglas.desempate (p. ej. orden por puntos desc y id) y leerlo en la ordenación `orden`.
5. Test en tests/test_clasificar.py que cambia un peso y verifica que cambia el resultado (ya hay test_pesos_por_origen_configurables: ampliarlo).

**N9.81-C-T-M1** — Auditar la regla «sin palabra de género»: pasar las 8.527 etiquetas `regla` por la regla de palabras y por Wikidata (o Claude), listar discrepancias y añadir al vocabulario las raíces que falten (dsbm, jangly, kosmiche, countrypolitan…).

1. Filtrar data/mapeo_etiquetas.csv con origen == 'regla' y pasar cada etiqueta por mapear.por_palabras y mapear.resolver (Wikidata, solo lecturas).
2. Listar las que dan subgénero y estaban como 'ninguno' (discrepancias) y guardarlas en un CSV de referencia.
3. Añadir las raíces que falten a data/taxonomia.yaml reglas.palabras_de_genero (leído en mapear.main como `extra`).
4. Añadir en tests/test_mapear_palabras.py un test parametrizado con las 31 etiquetas: tiene_palabra_de_genero devuelve True.

**N9.81-C-T-M2** — Conjunto de referencia fijo de 300 etiquetas (revisadas por Claude, en CSV) para medir regla de palabras, Wikidata y alternativas sin sesgo.

1. Muestrear 300 etiquetas de data/mapeo_etiquetas.csv con semilla fija, estratificadas por origen.
2. Revisión por Claude y guardar data/referencia_mapeo.csv (etiqueta, subgenero_correcto).
3. Añadir en validar.py @comprobacion mapeo_referencia: acierto de mapear.por_palabras y del mapeo actual contra el CSV.
4. Añadir el umbral a data/config.yaml y documentar en docs/arquitectura.md que las cifras 88/56 pasan a reproducirse.

**N9.81-C-T-D1** — Registrar en `estado_pipeline.json` cuántos discos cambian de subgénero entre `clasificar` y `clasificar_2` y cuántas etiquetas resolvió `mapear`.

1. En clasificar.main() guardar el resumen (subgeneros por disco) en un fichero pequeño y, en la segunda pasada, comparar con la anterior y contar cambios.
2. En mapear.main() devolver/escribir el número de etiquetas resueltas (por_regla, por_pal, LLM, Wikidata).
3. En pipeline._main tras cada fase, leer esas cifras y añadirlas a estado['fases'][nombre] (campos 'cambios', 'resueltas').
4. En estado.texto_estado() mostrar las cifras en docs/estado.md.

**N9.81-C-T-C3** — Ampliar la muestra de referencia a 300 filas estratificadas por subgénero (≥ 5 por subgénero) y publicar acierto por familia.

1. Elegir de data/discos.json hasta 300 discos con ≥ 5 por subgénero de data/taxonomia.yaml (script de muestreo estratificado con semilla fija).
2. Revisión por Claude de cada fila (columnas esperado/no_esperado/familia_esperada/familia_no_esperada/fuera) y guardar en data/revision_clasificacion.csv.
3. En validar.muestra_de_referencia() calcular el acierto agrupado por familia (usar c.tax.sub[s]['familias']) y devolverlo en `ejemplos`/detalle.
4. Añadir umbral mínimo por familia en data/config.yaml (umbrales) y test en tests/test_validar.py con un CSV mínimo.

**N9.81-C-T-C6** — Medir si el tope `max_subgeneros: 4` recorta (770 discos lo alcanzan, 5,9 %): comparar con tope 6 sobre la muestra.

1. Contar en data/discos.json los discos con len(subgeneros) == reglas.max_subgeneros.
2. Ejecutar clasificar_disco sobre la muestra con max_subgeneros 4 y 6 (tax.reglas modificado en memoria).
3. Comparar acierto con la lógica de validar.muestra_de_referencia.
4. Anotar el resultado en docs/arquitectura.md N9.81-C y dejar el tope si no mejora.

**N9.81-C-T-M3** — Reintento escalonado de los «ninguno» de origen `wikidata` (no `regla`) a los 180 días y con tope por ejecución.

1. En mapear.main(), antes del paso 2, construir la lista de claves con subgenero 'ninguno', origen 'wikidata' y fecha anterior a hoy-180 días (config enriquecimiento/mapeo: reintento_ninguno_dias, reintento_ninguno_max).
2. Marcarlas 'pendiente' hasta el tope y pasarlas por resolver().
3. Imprimir 'Reintentados: N'.
4. Test con fila de fecha vieja: pasa a pendiente; con fecha reciente o origen 'regla': no.

**N9.81-C-T-M4** — Corregir el mensaje «LLM: sin clave» (distinguir apagado de sin clave) y documentar que Claude entra por el workflow.

1. Mirar MapeadorLLM.disponible(cfg_llm) en scraper/llm.py y separar los casos cfg_llm.get('activo') falso y falta de CLAUDE_CODE_OAUTH_TOKEN.
2. En mapear.main() sustituir el print del else ('LLM: sin clave configurada; se usa solo Wikidata') por un mensaje por caso, e incluir el caso --sin-llm.
3. Test en tests/test_llm.py que captura la salida en los tres casos.
4. Añadir una línea en docs/arquitectura.md: Claude entra por el workflow.

**N9.81-C-T-M5** — Meter `etiquetas_llm exportar/aplicar` como fase opcional del orquestador, con su estado.

1. En pipeline.FASES añadir ('etiquetas_llm', 'scraper.etiquetas_llm', ['aplicar']) entre mapear y clasificar_2 (o fase opcional marcada en config).
2. Hacer que etiquetas_llm.main() con 'aplicar' devuelva 0 si no hay respuestas (ya lo hace).
3. Comprobar _main (--fases=) con la nueva fase y que escribe su estado en estado_pipeline.json.
4. Ampliar tests/test_web_y_fases.py (o el test de fases existente) con --fases=etiquetas_llm.

**N9.81-C-T-M6** — Medir cuánto aporta Wikidata (163 útiles de 1.267) frente a su coste (~6–10 s por etiqueta) y decidir si se mantiene.

1. Contar en data/mapeo_etiquetas.csv las filas origen 'wikidata' con subgénero distinto de 'ninguno' y su fecha.
2. Estimar el tiempo con las esperas de Navegador (data/config.yaml, intervalo de wikidata).
3. Comparar con la referencia de T-M2 la precisión de esas 163.
4. Escribir la decisión (mantener, limitar o quitar el paso 2 de mapear.main) en docs/arquitectura.md.

**N9.81-C-T-D2** — Saltar `clasificar_2` si el hash del mapeo no cambió (ahorra 16 s y un commit).

1. Guardar en estado['fases']['clasificar'] el hash de data/mapeo_etiquetas.csv (o version_reglas) al terminar.
2. En pipeline._main, antes de lanzar clasificar_2, comparar con el hash actual; si coincide, marcar la fase hecha con nota 'sin cambios' y continue (como ya se hace con 'módulo no disponible').
3. Test con mapeo igual y con mapeo cambiado.

**N9.320** — Filtro por embeddings estáticos (Model2Vec) antes de Wikidata (umbral 0,7: cobertura 71 %, acuerdo 87 %; medido contra etiquetas clasificadas por Claude) y paso LLM del plan Pro movido entre mapear y clasificar_2 (hoy al final obliga a repetir artistas, web y validar); debe funcionar con 0 llamadas al LLM.

1. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-04 N9.231 embeddings estáticos; ea-04 N9.232 LLM entre mapear y clasificar_2; 03 §7 #8 mover el paso LLM.

**N9.422** — Wikidata en mapear acotado: conjunto fijo de unas 300 etiquetas con respuesta revisada para probar cada cambio, recorrido de 1-2 niveles y que el antepasado coincida con la familia; corregir `mathcore → grindcore` con un fichero de correcciones manuales que viva en `main` (el CSV está solo en `datos`).

1. Origen: informe 03-clasificar-mapear §4 y §7 #5 (B4, M2, M6); ea-04-clasificacion N9.233 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.423** — `python -m scraper.clasificar --simular`: repite toda la clasificación sobre el almacén en solo lectura (≈8 s), imprime acierto exacto, principal y hF y cuántos discos cambian; para probar reglas sin lanzar la Action.

1. Origen: informe 03-clasificar-mapear §6 y §7 #6 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.424** — Terminar la muestra de referencia: rellenar las 39 filas por revisar y reasignar ids a los 13 discos desaparecidos (la muestra actual la etiquetó Claude, no una persona, y es optimista).

1. Origen: informe 03-clasificar-mapear §5.3 y §7 #10 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.425** — Decisiones de alias pendientes del usuario, presentadas con su efecto medido (≈ +3 puntos de la exacta): R&B → soul-blues, vaporwave → synthwave, experimental/noise → experimental-rock, soft rock → aor, nashville; y la propuesta de qué cuenta como 85 % (exacta, o principal + hF). No se crean subgéneros nuevos ni se cambia la vara sin su decisión.

1. Origen: informe 03-clasificar-mapear §5 (decisiones pendientes) (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.426** — Retirar o marcar como históricos `scraper/simular_taxonomia.py` y `taxonomia-propuesta.md`, y llevar `_subgeneros_actuales` a validar para que nada vivo dependa de ellos.

1. Origen: informe 03-clasificar-mapear §4 (g) y §7 #4 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.427** — Peso de etiqueta por votos (`min_weight` al estilo beets) en clasificar, medido sobre las 278 filas de la muestra sin empeorar el subgénero principal.

1. Origen: informe ea-04-clasificacion N9.236 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.428** — Medir `llama-bench` con Qwen3-1.7B Q4 en el runner (5 min) sobre 100 etiquetas, solo si el filtro de embeddings deja ruido: tokens por segundo reales y acuerdo con la revisión.

1. Origen: informe ea-04-clasificacion N9.237 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N0.20** — Una implementación más de la fase recoger (no se rehace la app): leer cada día los lanzamientos del mundo (ListenBrainz fresh-releases, gratis) y medir cada semana cuántos álbumes de nuestros géneros están en la web; descubrir con las etiquetas del disco y del artista los que faltan

1. HECHO 8-dic: universo MusicBrainz medido = 29 % (docs/arquitectura.md §9); el 80 % no es alcanzable con esa definición: elegir subconjunto (≥2 etiquetas o con reseña) antes de la comprobación
2. Cuando acabe el relleno: medir la semana 20-27 nov 2026 (hoy 2 de 40 álbumes de nuestros géneros en la web)
3. Si no suben: revisar el filtro de radar_listenbrainz (etiquetas del disco, artistas conocidos)
4. HECHO 11-dic: comprobación cobertura_universo (subconjunto: ≥2 etiquetas y alguna de las nuestras; mide 46,1 % web+descartados, umbral 40 %, universo_min_pct); falta subirla cuando la carga mida la semana reciente
5. Cerrar cuando la comprobación esté en verde en GitHub

**N0.24** — Tras la carga corta del 8-dic la validación de datos da 3 fallos nuevos: discos con reseña 46,1 % (mínimo 50 %: el relleno añadió ~650 discos casi sin reseñas), enlace directo de Tidal 31,7 % (mínimo 35 %: se quitaron enlaces muertos) y Apple 41,7 % (mínimo 45 %); revisar si son discos sin reseña que sobran o falta leer fuentes, y si los umbrales de Tidal/Apple eran fijados con enlaces muertos

1. HECHO 11-dic: causa medida: 4.308 de 13.013 discos solo vienen de radares (14 con reseña; tidal 23,7 %, apple 31,5 %). La validación mide ahora los discos con fuente editorial (reseñas 66 %, tidal 33,9 %, apple 45,2 %) y limita el peso de los solo-radar (≤ 40 %, hoy 33 %); umbral de Tidal 35 → 30 por los 1.600 enlaces muertos quitados
2. Cerrar cuando validacion.json salga sin esos fallos tras la carga del sábado

**N0.19** — Completar la auditoría de la carga (docs/arquitectura.md): buscar de forma sistemática fuentes de reseñas y calendarios por género (generales, especializadas, agregadores, APIs) y medir la precisión de cada fase con una muestra revisada

1. HECHO 8-dic: recoger/enriquecer/clasificar medidos (§7) y géneros de Deezer aprovechados; falta repetir la muestra tras la carga
2. Para cada fase de docs/arquitectura.md §5: definir la medida, la muestra y la alternativa a comparar
3. Empezar por recoger (cobertura: N0.20), clasificar (ampliar data/revision_clasificacion.csv a 300 discos de todas las familias: HECHO 11-dic 84 → 162, faltan unos 140), enriquecer
4. HECHO 1ª pasada 8-dic (folkandtumble añadida, ver auditoria-carga.md); HECHO 11-dic: Punknews y Sputnikmusic descartadas por sus condiciones de uso (§10); jazz/soul solo si se amplían géneros
5. Buscar de forma sistemática fuentes de reseñas por género (blues, folk, indie, punk) y probarlas con scraper.probar; las que sirvan van a data/fuentes.yaml
6. Escribir las medidas en docs/arquitectura.md y comprobarlas cada semana

**N9.31** — Ficha: artistas parecidos (ListenBrainz, API gratuita que ya usamos para fama), con su fuente

1. Medir en una muestra
2. Guardar
3. Mostrar

**N9.81-B-I4** — Punto de control de la caché cada 100 consultas e hilos por servidor distinto en la búsqueda inversa (hoy bucle secuencial).

1. Hecho: guardar_cada: 100 en config.yaml y guardado periódico de la caché en main (busqueda_inversa.py:166-167).
2. Pendiente: agrupar las consultas por host y lanzarlas con ThreadPoolExecutor (un hilo por servidor) reutilizando el candado por host de Navegador._esperar.
3. Proteger cache, nuevas y consultas con un Lock; respetar el tope max_consultas global.
4. Escribir prueba de corte con nav falso: tras guardar_cada consultas el fichero de caché contiene lo preguntado.
5. Prueba de concurrencia: mismo resultado que en serie y sin romper el intervalo por servidor.
6. Medir tiempo de la fase en una ejecución real.

**N9.81-B-I6** — Medir una ejecución real (tiempo, consultas, aciertos por revista) y apuntarlo en estado_fuentes.json para que validar lo lea.

1. Contar en main por revista consultas, aciertos, errores y segundos (time.monotonic).
2. Escribir el resumen en data/estado_fuentes.json → busqueda_inversa con guardar_json (hoy solo imprime una línea por pantalla, busqueda_inversa.py:171).
3. Añadir comprobación en scraper/validar.py que lea el resumen y avise si una revista tiene 0 aciertos en N consultas.
4. Registrar el requisito en data/requisitos.yaml.
5. Prueba con navegador falso: el resumen sale con las cifras esperadas.

**N9.81-E7** — Medir trafilatura con 20 reseñas reales (de criticas_wikipedia y de la búsqueda inversa) frente a selectores.

1. Elegir 20 páginas de reseña reales de data/cache/http (de criticas_wikipedia y busqueda_inversa).
2. Medir con un script fuera del repo la extracción actual (html_texto.html_a_texto + selectores de resenas.py) frente a trafilatura, contando frases recuperadas.
3. Guardar el resultado en la sección E.1/M4 de docs/arquitectura.md.
4. Solo si recupera >= 90 % de las frases, añadir la dependencia y un camino alternativo en resenas.py.

**N9.81-B-C2** — Prueba de plantilla mal formada ({{Album ratings sin cerrar, <ref> sin cierre): _balanceado devuelve el final del texto sin avisar.

1. Añadir a tests/test_criticas_lote.py una prueba con un texto con {{Album ratings sin cerrar seguido de otro artículo.
2. Comprobar con tiempo limitado que criticas()/plantilla() termina (_balanceado, criticas_wikipedia.py:36).
3. Si mezcla parámetros: hacer que plantilla() devuelva None cuando _balanceado llega al final sin cerrar.
4. Prueba análoga con <ref> sin cierre en referencias_con_nombre (línea 124).

**N9.81-B-C4** — Medir los discos conocidos con artículo en Wikipedia que no entran por la lista del año (título distinto) y dar la cifra en docs/validacion.md.

1. Con la referencia data/referencia_wikipedia.json (guardar_referencia, criticas_wikipedia.py:220) listar discos de candidatos que Wikipedia tiene en la lista pero cuyo artículo no se emparejó por clave_disco.
2. Contar además artistas con artículo propio cuyos discos no están emparejados (título distinto).
3. Añadir comprobación en scraper/validar.py con ejemplos y registrar el requisito en data/requisitos.yaml.
4. Escribir prueba con listas y candidatos de ejemplo.

**N9.81-B-I5** — Mínimo de longitud o de palabras del título en coincide y comprobación de la fecha de la reseña (± 120 días del disco) para evitar falsos positivos con títulos de una palabra.

1. En coincide() (busqueda_inversa.py:24) exigir un mínimo de caracteres o palabras del título (clave en config.yaml → busqueda_inversa).
2. En main comparar hallada['fecha'] con d['fecha'] y descartar fuera de ± N días (clave de config).
3. Mantener test_coincide_exige_artista_y_titulo_enteros y añadir casos con título de una palabra.
4. Tras una ejecución real, revisar 50 aciertos y guardar el resultado en data/revision_busqueda_inversa.csv.
5. Comprobación automática semanal sobre ese CSV (como revision_clasificacion.csv).

**N9.414** — criticas (Wikipedia): caché negativa de artículos inexistentes, reintento o aviso de los lotes con `maxlag` y lote de 50 títulos.

1. Origen: informe 02-enriquecer-criticas §9 #6 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.415** — Muestra revisada de la búsqueda inversa: `data/revision_busqueda_inversa.csv` con 50 aciertos (y 100 casos para `categories/excerpt`) y comprobación semanal en validar (cierra N9.81-B-I5).

1. Origen: informe 02-enriquecer-criticas §9 #4 y §7 (N9.81-B-I5, N9.103-3.7) (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.417** — Reseñas desde los enlaces «review» de MusicBrainz: contarlos y convertirlos en reseñas (primero medir cuántos release-groups los tienen).

1. Origen: informe ea-05-resenas N9.2505 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.418** — Registro de lectores de medios por nombre en `medios.yaml` (jsonld, wp_rest, sitemap, selectores): una revista nueva se añade solo con yaml.

1. Origen: informe ea-05-resenas N9.2511 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.419** — Búsqueda inversa por rango de años (`desde_año/hasta_año`), cola de histórico separada de las novedades y `version_reglas` en la caché de búsqueda (un cambio de regla invalida solo lo afectado).

1. Origen: informe ea-05-resenas N9.2512 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.420** — Medidas opcionales de reseñas: un único SPARQL de P444 (valoraciones de Wikidata) en álbumes y recuento en arquitectura.md; y NLI `-c` sobre 50-100 coincidencias revisadas con precisión y recall en `data/revision_busqueda_inversa.csv` (módulo opcional, después de es_resena).

1. Origen: informe ea-05-resenas N9.2507 y N9.2508 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.421** — Módulo `agregados.py` genérico (sello, artista, familia) que reutiliza `nota_agregada` y `cobertura_resenas`, con su contrato en `contratos.yaml`; para la futura lista de sellos.

1. Origen: informe ea-05-resenas N9.2513 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.81-C-T-A2** — Llamar a `parecidos_artistas` desde `main()` (o fase propia) con su tope `maximo: 9000`.

1. En artistas.main() añadir `parecidos_artistas(config, discos)` tras fama_artistas (hoy solo se llama con --solo-fama), bajo `if not bloqueo`.
2. Mantener el maximo de config artistas.parecidos.
3. Prueba en tests/test_parecidos_artistas.py que monkeypatchea parecidos_artistas y fama_artistas y comprueba que main() la llama.
4. Añadir comprobación en validar.py de cobertura ≥ 60 %.

**N9.81-C-T-A6** — Usar `Navegador` (o un envoltorio común) también para ListenBrainz y Deezer-fama: robots.txt, bloqueo→parar, X-RateLimit-Reset-In.

1. Sustituir _abrir_con_reintentos (urllib directo) en fama_artistas, parecidos_artistas y popularidad por nav.get(...) con acepta='application/json' (POST necesita añadir método a Navegador.get o un envoltorio nuevo en http.py).
2. Definir intervalos por host en config (ListenBrainz) para que Navegador._esperar los respete.
3. Leer X-RateLimit-Reset-In en Navegador.es_bloqueo/get y esperar.
4. Capturar Bloqueado/Prohibido y salir de la fase marcando bloqueo.
5. Pruebas con 429 y 403 simulados en tests/test_http.py y tests/test_parecidos_artistas.py.

**N9.81-C-T-A7** — Que un bloqueo deje la fase en estado «aviso/fallida» en `estado_pipeline.json` y en `docs/estado.md`.

1. En artistas.main() devolver un código distinto de 0 (p. ej. 2) cuando `bloqueo` esté puesto; hoy termina con return 0.
2. En pipeline._main tratar ese código como estado 'aviso' (fase.update estado 'aviso', nota) sin detener otras fases, o 'fallida' según config.
3. En estado.texto_estado() listar las fases en 'aviso'.
4. Prueba con Bloqueado simulado.

**N9.81-C-T-A1** — Escalonar la recarga forzada por `wd_visto`: limitarla a ≈ 1.000 fichas por ejecución (los de más discos primero), sin bloquear la discografía ni la popularidad.

1. En artistas.main(), añadir contador `recargas_wd` y el tope cfg.get('max_recargas_wikidata', 1000).
2. Cambiar la condición `not e.get('wd_visto')` para que solo fuerce la recarga mientras recargas_wd < tope; si se supera, seguir con la discografía.
3. Mantener el orden por nº de discos (`sorted(mbids, key=-mbids[x])`) para que los de más discos vayan primero.
4. Añadir max_recargas_wikidata a artistas: en data/config.yaml.
5. Prueba con cache simulada de 1.500 artistas sin wd_visto: solo 1.000 consultas.

**N9.81-C-T-A3** — Guardar fallos de ficha (`origen: {}` + `fecha` de intento) con reintento a 30 días.

1. En artistas.main(), cuando `info` es None tras pedir la ficha, guardar e['origen']={} y e['fecha_ficha_fallida']=hoy.
2. Cambiar la condición de pedir la ficha para saltar si fecha_ficha_fallida es de hace menos de 30 días (config artistas.reintento_ficha_dias).
3. Prueba con pedir() simulado devolviendo None: en la segunda pasada no se llama.

**N9.81-C-T-A11** — Prueba de `artistas.main()` con red simulada (nominal, bloqueo, 429, corte a mitad, reanudación).

1. Crear tests/test_artistas.py con un Navegador falso (monkeypatch de A.Navegador) y rutas en tmp_path.
2. Caso nominal: main() escribe artistas.json y cache.
3. Caso Bloqueado: main() se para y devuelve el código esperado.
4. Caso 429 en ListenBrainz (monkeypatch de _abrir_con_reintentos): sigue.
5. Caso corte a mitad y reanudación: segunda llamada no repite consultas ya guardadas.

**N9.81-C-T-A8** — Paginar release-groups (`offset`) cuando haya ≥ 100 y medir cuántos artistas se truncan.

1. En artistas.main() leer d['release-group-count'] de la respuesta de release-group?artist=...&limit=100.
2. Mientras len(acumulados) < count, pedir con &offset=N (misma función pedir, respeta max_consultas).
3. Concatenar los release-groups y pasarlos a discografia().
4. Contar y mostrar los artistas con count > 100 antes/después.
5. Prueba con respuesta simulada de 150 grupos.

**N9.81-C-T-A10** — Ejecutar ListenBrainz, Deezer y MusicBrainz en paralelo (3 hilos, uno por host).

1. Refactorizar artistas.main() en tres funciones por host (musicbrainz, listenbrainz, deezer).
2. Lanzarlas con concurrent.futures.ThreadPoolExecutor(3), cada una con su Navegador/intervalo por host.
3. Proteger la escritura de ficheros con un lock o escribir cada una en su fichero.
4. Comparar fases['artistas']['segundos'] antes/después.

**N9.412** — Lector del volcado mensual de Discogs (artists.xml.gz, CC0) en streaming, unido por id de Discogs del volcado MB, para `profile` y miembros de artistas sin Wikipedia.

1. Origen: informe ea-08-artistas N9.206 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.430** — artistas: la discografía y la ficha guardadas se leen sin edad (no depender de la caché HTTP de 20 h para reanudar) y los topes de primera carga (`biografia.maximo` 2.000 → 15.000 y `resolver_nombres.maximo` 300) pasan a presupuesto por minutos.

1. Origen: informe 04-artistas §4 (artistas-http-20h, artistas-carga-inicial-limites) y §6 #6c, #10 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.431** — artistas: relleno de los que no estén en el volcado con `release-group?artist=…&type=album|ep` (menos páginas que el recorrido completo) y, si el volcado se retrasa, 3-4 hilos solo para ese relleno (≤1/s por el cubo de fichas).

1. Origen: informe 04-artistas §4 (artistas-filtro-tipo) y §6 #18 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.433** — Normalizar guiones Unicode (U+2010, U+2011, U+2013) y espacios raros en `util.clave_nombre` para no duplicar artistas («Adam Majdecki‐Janicki»); comprobar que es la causa de los ejemplos que bajan `fama_cobertura`.

1. Origen: informe 07-tareas-docs N9.141 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.81** — Revisión completa de los procesos de datos: workflows (semanal, universo, publicar, publicar-rama), fases (recoger → … → auditoría), servicios externos (MusicBrainz, Deezer, Discogs, Wikidata, ListenBrainz, Last.fm, iTunes, TheAudioDB, Cover Art Archive, revistas), ventana de fechas y rangos, caché y tiempos reales por fase; buscar qué se repite sin necesidad (una carga completa de 5 h con 21.839 consultas a MusicBrainz) y rediseñar para que un cambio de código o de formato de datos se regenere en minutos con la fase web sin repasar todas las fuentes

1. HECHO 13-dic: documentos fundidos de 41 a 7 a mano + generados (docs/README.md, regla 12 de CLAUDE.md, tests/test_docs.py); pendiente depurar repeticiones dentro de web.md y arquitectura.md al revisarlas en N9.82/N9.81
2. Análisis de «qué se espera hoy de una arquitectura de datos así» (lista de criterios: idempotencia, puntos de control, observabilidad, linaje, calidad de datos, límites de servicios, seguridad, coste, pruebas, evolución del esquema, recuperación, escalado) puntuando lo que hay y lo que falta, en docs/arquitectura.md §7 (mensaje 281)
3. HECHO 12-dic: descubierto que una carga completa parada a los 320 min no guarda nada (docs/arquitectura.md §4.6): diseñar puntos de control dentro de las fases largas y que una parada no se marque como éxito
4. Medir cada fase con contadores separados de llamadas reales y caché (instrumentar scraper/pipeline.py y scraper/http.py y guardar tiempos en data/estado_pipeline.json)
5. recoger (lectores de fuentes: 30 fuentes, 63 min; RSS/HTML/API; reglas de descarte; fechas; reanudación) en docs/pipeline/recoger.md con la plantilla: negocio, entradas y salidas, servicios y límites, algoritmo, concurrencia, caché e idempotencia, escenarios nominal / borde / error, rendimiento medido, tolerancia a fallos, configuración, librerías y alternativas, estado del arte, mejoras
6. recoger · emparejado de menciones (15 min de cálculo sin llamadas): medir y proponer
7. enriquecer (Deezer, TheAudioDB, Discogs, Wikidata, Last.fm, Tidal; 45 min por esperas en un solo hilo; ¿hace falta TheAudioDB?)
8. criticas, busqueda_inversa, clasificar, mapear (LLM del plan Pro vs reglas vs modelos locales), artistas (MusicBrainz, ListenBrainz, Deezer), informe, portadas, web, referencias, validar, auditoria: una ficha por fase con la misma plantilla
9. universo y radar (MusicBrainz y ListenBrainz): cobertura, ritmo y límites
10. Infraestructura: capa HTTP (asíncrona, token bucket por servidor, peticiones condicionales, reintentos con retroceso), persistencia (git frente a SQLite o Parquet con DuckDB, caché comprimida), planificación y colas (grupos de concurrencia, fase web aparte, reanudación), volcados masivos (MusicBrainz JSON dumps) y observabilidad
11. Escenarios transversales: sin red, 429/503, captcha (parar y avisar), cambio de formato de una fuente, corte a mitad, dos escritores en la rama datos, secretos ausentes, cuotas
12. Estado del arte: por cada servicio, qué ofrece hoy (lotes, volcados, webhooks, feeds) y qué usamos; por cada librería, alternativas (httpx, aiohttp, selectolax, polars/duckdb, prefect/dagster frente a Actions)
13. Propuesta final: arquitectura objetivo, migración por pasos que no rompa lo publicado, una tarea por mejora con su medida y orden

**N0.25** — Errores reales de las cargas largas (registros del 8 y 10-dic, no solo «success»): (1) 18 lotes de ListenBrainz cortados (Errno 104) sin reintento, ~1.800 artistas sin fama/popularidad; (2) whiskeyriff (antes 52 items), glide y blabbermouth devuelven 0 con la web respondiendo 200; (3) pastemagazine con desafío Cloudflare (no se salta) y heavyharmonies prohibido por robots; (4) el paso «Validación automática» termina con exit 1 y marca error en la ejecución aunque el trabajo siga; (5) en la reanudación diaria falla la previa de index.html (3 comprobaciones web)

1. HECHO 11-dic: reintentos de ListenBrainz (3 intentos con espera) y prueba
2. HECHO 11-dic: el lector RSS apunta HTTP, bytes, entradas y entradas sin patrón cuando una fuente sale vacía (tests/test_fuente_vacia_detalle.py); HECHO 11-dic: causas medidas con scraper.probar: glide cambió su página (enlaces sin dominio y fecha «11 December 2026»; patrón corregido, de 0 a 88 entradas); whiskeyriff y blabbermouth son noticias sin anuncios de discos en los últimos 20 titulares (no es fallo)
3. HECHO 11-dic: semanal.yml regenera la previa antes de validar y usa git add -f (sin -f, docs/capturas ignorada hacía fallar el paso con código 1 y la validación web nunca se guardaba)
4. Repetir la lectura de registros tras la próxima carga (sábado 12-dic 05:23 UTC)

**N9.13** — Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información

1. Repetir las capturas y medidas
2. Actualizar el documento con los números nuevos
3. Enviar las capturas al usuario

**N9.23** — Convertir en DECISIÓN cada idea de las 120 capturas (columna «Lo nuestro» de docs/web.md): por pantalla y empezando por la ficha de disco, marcar «ya lo tenemos», «adoptar», «descartar» (con el motivo) o «a comprobar»; hoy las ideas están anotadas pero sin decidir

1. HECHO 12-dic: ficha de disco (26 decisiones, §E)
2. HECHO 13-dic: artista (20 decisiones, §F; tareas N9.33 a N9.40; 6 descartes se reabrieron a petición del usuario)
3. HECHO 13-dic: Novedades/listado (21 decisiones, §H; tareas N9.47 y N9.48)
4. Lo mejor, Próximos, Mi música, Buscador, Filtros, Géneros, Cabecera, Leyenda
5. Enseñar al usuario la lista de decisiones

**N9.53** — Análisis completo, elemento a elemento, de CADA pantalla frente a lo que aplique de AllMusic, AOTY, RYM, New Music Tracker y estándares: listado primero, luego ficha, artista y el resto; cada hueco con decisión, tarea y validación (mensajes 256 y 257)

1. HECHO 13-dic: listado (31 elementos con rendimiento, navegación, estados, textos y confianza)
2. HECHO 13-dic: ficha del álbum (17 elementos y 10 ángulos, docs/web.md)
3. Artista
4. Lo mejor, Próximos, Mi música
5. Buscador, Filtros, Géneros, Cabecera, Leyenda
6. Enseñar al usuario

**N9.24** — Medir contraste (WCAG 1.4.3 y 1.4.11) y foco de teclado visible (2.4.7, 2.4.11) en las 12 pantallas medidas, claro y oscuro

1. Revisado 21-dic: ya implementado (tests/e2e/auditoria_visual.cjs con axe + 1.4.11 propio + foco; resultado en data/contraste_foco.yaml y docs/web.md; tests/test_contraste_foco.py verde). Falta repetir la medida sobre la web publicada (scraper.verificacion) y cerrar con Pruebas en verde.

**N9.30** — Ficha: nota de usuarios (Discogs y/o MusicBrainz, APIs gratuitas con las claves que ya tenemos) con «según N valoraciones», aparte de la de críticos

1. Medir cobertura en una muestra
2. Guardar con su fuente
3. Mostrar separada de la de críticos

**N9.81-D-D.2.1** — Revistas: copiar_ext debe parar ante bloqueo (403/429/503 detiene ese host), respetar robots.txt (pasar por scraper/http.py) y no apuntar fallos de red como «sin».

1. En portadas.copiar_ext (línea ~78) sustituir `urllib.request.urlopen` por el `Navegador` de scraper/http.py (robots.txt, candado por host) o replicar `Bloqueado/Prohibido`.
2. Ante 403/429/503 añadir el host a un conjunto `bloqueados` y saltar sus portadas restantes; no escribir en `sin`.
3. Ante excepciones de red (URLError, timeout) no apuntar «sin»; solo 404/410/400 o imagen corrupta lo hacen.
4. Imprimir aviso «parar y avisar» y salir con código parcial si hubo bloqueo.
5. Prueba con servidor HTTP local en tests/test_servicios.py.

**N9.81-D-D.1.2** — Protección «cero datos»: informe, portadas, web y referencias salen con error claro si discos.json no existe o tiene 0 discos (y web si cae más de un 30 % respecto al historial).

1. Añadir en scraper/util.py `cargar_discos_o_parar(ruta, minimo)` que lance un error claro si falta el fichero o hay menos de `minimo` discos.
2. Umbral `discos_minimos` y `caida_max_pct: 30` en data/config.yaml (sección web/persistencia).
3. Llamarla al principio de `main()` de informe.py, portadas.py, referencias.py y web.py.
4. En web.py comparar con el último total de data/historial_validacion.json y salir con error si cae más del umbral (salvo `--previa`).
5. Pruebas parametrizadas en tests/test_web_y_fases.py (ausente, `[]`, caída).

**N9.81-D-D.1.3** — Escritura atómica (.tmp + os.replace) de los ficheros de salida de informe, web, referencias, validar y auditoria con la función común http.guardar_json / un guardar_texto.

1. Añadir `guardar_texto(ruta, texto)` junto a `guardar_json` en scraper/http.py con el mismo patrón .tmp + os.replace.
2. Sustituir los `open(...,'w')`/`write_text` de informe.py (docs/informe.md), auditoria.py (líneas ~117-118), referencias.py y validar.py (validacion.json/md, estado.md) por esas funciones.
3. En web.py usar `guardar_json` para site/data/*.json que hoy se escriben con open.
4. Prueba en tests/test_http.py que mata la escritura (excepción en json.dump) y verifica el fichero previo intacto.

**N9.81-D-D.2.2** — Escritura atómica y comprobación de imagen en portadas (.tmp + os.replace, abrir con Pillow antes de guardar) y puntos de control de portadas_sin.json / portadas_ext_sin.json cada 50 portadas.

1. Función `guardar_imagen(ruta, datos)` en portadas.py: abrir con Pillow (`Image.open(...).verify()`), escribir a .tmp y `os.replace`.
2. Usarla en `main` (CAA) y `copiar_ext`.
3. Escribir portadas_sin.json y portadas_ext_sin.json con `guardar_json` cada 50 portadas y al final (también en el `break` ante 429/503).
4. Al calcular `existentes`, ignorar ficheros .tmp y de tamaño menor a 500 bytes.
5. Prueba en tests/test_http.py/test_servicios.py.

**N9.81-D-D.3.6** — Avisos en lugar de silencio: fallo si faltan artistas.json, popularidad.json, fama_artistas.json o los marcadores de index.html (salvo modo --previa).

1. En web.main sustituir el tratamiento de ausentes como `{}` por una comprobación `exigir(ruta)`.
2. En `_previa_portada`, `_idiomas_en_html`, `_precargar_portadas`: si faltan los marcadores `<!-- previa:inicio -->` y el modo no es `--previa`, error.
3. Mensajes claros en español.
4. Pruebas parametrizadas.

**N9.81-D-D.4.1** — Referencias: exigir un mínimo de elementos y capturar errores de red (si lee < N, estado «aviso»; ConnectionError → «error» sin tumbar la fase).

1. Añadir `minimo_elementos` a data/config.yaml → validacion.referencias.
2. En referencias.leer_referencia envolver `nav.get(url)` con `except requests.RequestException` → devolver (items, 'error: ...').
3. Tras leer, si len(items) < minimo devolver estado «aviso» y escribirlo en data/referencias.json.
4. Prueba en tests/test_comparativa_referencias.py.

**N9.81-D-D.1.4** — Textos fijos del informe a datos: ventana (5 meses) desde config.yaml, estado de Album of the Year desde estado_fuentes y eliminar el aviso obsoleto «primera carga».

1. En informe.py (línea ~61) calcular «N meses atrás» desde `config.yaml → ventana` en lugar de «5 meses» fijo.
2. Línea ~78-80: leer el estado de la fuente AOTY de estado_fuentes.json en vez de la frase «No se puede hacer».
3. Línea ~117: quitar la «Limitación honesta… primera carga» (ya existe `detectado`).
4. Mover los límites [:10],[:12],[:15] y umbral 0,75 a data/config.yaml → informe.
5. Añadir comprobación en tests/test_docs.py.

**N9.81-D-D.2.3** — Reducir las portadas CAA >100 KB con reducir() y guardar WebP opcional; medir MB de site/img/caa antes y después (esperable -20 % de 46 MB).

1. Añadir en data/config.yaml → portadas `max_kb_caa: 100` y `webp: false`.
2. En `main` pasar `datos` por `reducir()` (ya existe, thumbnail 500, JPEG q82) si superan el umbral.
3. Script de una sola vez que recorre site/img/caa y reduce las existentes >100 KB (los 20 mayores pesan 11,5 MB).
4. Opción WebP con Pillow bajo el flag y `srcset` en web.py si se activa.
5. Registrar MB antes/después en el estado.

**N9.81-D-D.2.4** — Primera ejecución de ext controlada: lanzar --fases=portadas una vez y medir tiempo y bloqueos (235 pendientes, ~26 min estimados).

1. Esperar a que D.2.1 esté fusionado.
2. Añadir `max_ext_por_ejecucion` a data/config.yaml → portadas (hoy solo está en el código con 400).
3. Lanzar `semanal.yml` con `fases=portadas` y `modo=incremental`.
4. Leer data/estado_pipeline_manual.json y el registro: segundos, copiadas, bloqueos.
5. Anotar los tiempos en la sección D de docs/arquitectura.md.

**N9.81-D-D.2.5** — Tiempos por servicio: registrar peticiones reales y espera por host de la fase portadas en el estado del pipeline.

1. En portadas.py acumular `{host: {peticiones, espera_seg}}` en cada petición.
2. Escribir el resumen en un JSON pequeño leído por pipeline.py.
3. En `_main` incorporar ese resumen al `fase.update({...})` de la fase.
4. Mostrarlo en el resumen del workflow (semanal.yml, paso «Resumen»).
5. Prueba con fase simulada.

**N9.81-D-D.3.3** — ICS estables: DTSTAMP = actualizado a las 00:00Z en vez de la hora actual.

1. En web._ics (línea ~859) cambiar `sello = dt.datetime.now(...)` por el `actualizado` recibido convertido a `AAAAMMDDT000000Z`.
2. Dejar el resto de `_ics` igual.
3. Prueba que genera los .ics dos veces y compara md5.
4. El código ya estaba hecho (feeds._ics: sello = actualizado a las 00:00Z, N9.106-C10). Se añade tests/test_web_y_fases.py::test_ics_dos_generaciones_dan_el_mismo_md5 (dos generaciones con 1 s de diferencia, md5 igual). Falta: Pruebas en verde en GitHub y comprobar en la web publicada.

**N9.81-D-D.3.4** — Escritura atómica por directorio de web: generar en site/.nuevo y renombrar al terminar.

1. Hoy web.main hace `shutil.rmtree` de fichas/, anio/, artistas/ y d/ y reescribe.
2. Escribir cada directorio generado en `site/.nuevo/<dir>` y al final hacer `os.replace` de cada uno.
3. Limpiar `.nuevo` al arrancar.
4. Prueba que lanza una excepción a mitad y verifica el sitio anterior intacto.
5. El código ya estaba hecho (comun._carpeta_nueva/_intercambiar_carpetas + main limpia site/.nuevo al arrancar). Se añade prueba de corte (test_corte_a_mitad_deja_el_sitio_anterior_intacto) y site/.nuevo/ en .gitignore. Falta: Pruebas en verde en GitHub y comprobar en la web publicada.

**N9.81-D-D.3.2** — Dejar de guardar en datos lo que se regenera (site/d, site/data/{anio,fichas,artistas}, rss, cal, discos.json): quitarlo de GIT_RUTAS/datos_de_la_rama y generarlo en publicar/pruebas.

1. Quitar de `GIT_RUTAS` en pipeline.py (y `persistencia.git_rutas` en data/config.yaml) site/rss, site/cal y los subdirectorios regenerables de site/data.
2. Ajustar `patrones_generados` / datos_de_la_rama en scraper/ramas.py para no superponerlos.
3. Asegurar que publicar.yml y pruebas.yml (job web) ejecutan `python -m scraper.web` completo antes de subir/probar.
4. Actualizar tests/test_ramas.py y test_separacion_codigo_datos.py.
5. Limpiar de la rama datos lo ya versionado (git rm --cached) en un commit aparte.

**N9.81-D-D.3.5** — Dejar de generar site/data/discos.json (la web ya no lo pide) o convertirlo en fichero de prueba (tests/ y validar lo leen): 5 MB menos por despliegue.

1. Inventariar con grep los lectores de site/data/discos.json (validar.py, tests, regenerar_previa, web.py línea ~356).
2. Hacer que inicio.json/anio se escriban directamente desde la lista en memoria, sin releer el fichero.
3. Mover el índice completo a data/ (no publicado) o generarlo solo con --pruebas.
4. Actualizar validar.py y tests.

**N9.81-D-D.3.7** — Medir la cobertura de pruebas de web.py (pytest --cov=scraper.web) y completar los casos esquina.

1. Ejecutar `pytest --cov=scraper.web --cov-report=term-missing` (en Actions, no en la sesión).
2. Listar líneas sin cubrir (esquinas: descripciones vacías, reseñas sin nota, portada None, homónimos).
3. Añadir casos en tests/test_web_y_fases.py.
4. Subir el umbral por módulo en .coveragerc.
5. Medido en local (22 ficheros de prueba que usan scraper.web, sin los e2e que fallan sin datos): 76 % total; principal.py solo lo cubren los e2e en subproceso (14 % aquí). Añadidas 6 pruebas de esquina (cita, etiquetas, confianza, idiomas, portadas) en tests/test_web_y_fases.py: confianza 29→~100 %, idiomas 59→100 %. No se sube el umbral (coverage no admite umbral por módulo; el global 70 % de pruebas.yml se queda). Falta: ver la cobertura real en Actions y decidir el umbral.

**N9.81-D-D.4.2** — Segunda referencia independiente (ListenBrainz fresh-releases) para reducir la dependencia de Metacritic.

1. Revisar términos de uso de ListenBrainz.
2. Añadir en config.yaml → validacion.referencias una segunda entrada con tipo `listenbrainz`.
3. En referencias.py abstraer `leer_referencia` por tipo (HTML o JSON, reutilizando radar.py).
4. Ajustar `perdidos_reportados` en validar.py para unir las referencias.
5. Pruebas con respuestas simuladas.

**N9.81-D-D.4.3** — current-year de Metacritic → ventana de fechas de config.yaml (leer también el año anterior hasta mediados de año).

1. Poner en config.yaml la URL con `{anio}` y `meses_año_anterior`.
2. En `leer_referencia` generar las URLs del año actual y anterior según la fecha.
3. Inyectar la fecha (parámetro `hoy`) para pruebas.
4. Prueba del 3-ene.

**N9.81-D-D.4.4** — Reglas fijas de referencias (rx_extra, umbral 0,9, [:4] géneros, [:8] etiquetas) a config.yaml.

1. Mover `rx_extra` (línea 88) a config.yaml → validacion.referencias.rx_extra.
2. Mover 0,9 (línea 32), [:4] (79) y [:8] (105) a claves de config.
3. Leerlos en `main`.
4. Prueba que verifica la lectura.

**N9.102-4.1** — Presupuesto automático de la web (peso, nodos, imágenes) y medida del buscador con un caso con resultados.

1. Revisado 21-dic: ya implementado (fluidez.cjs mide primera pantalla, nodos tras 3 scrolls, imagen mayor, hosts y buscador; topes en data/presupuesto_rendimiento.yaml; X272 en web.mjs). Falta medirlo con datos reales en GitHub (job fluidez) y quitar los topes _hoy cuando W4/W7 estén.

**N9.102-4.7** — Ventana de tarjetas del listado (quita las lejanas, huecos de altura conocida).

1. 21-dic: la ventana ya estaba en site/js/02-portadas.js (467c5fbbc). Medido con fluidez.cjs sobre datos reales: 1.438 elementos tras 3 scrolls (sin ventana 2.214), alto de página ±9 px, foco de teclado y Tab seguidos y Atrás a la misma posición (4000 → 4000). Hecho: se exige ya el tope 1.500 (quitado fluidez_nodos_3_scrolls_hoy). Falta: Pruebas en verde en GitHub y comprobar en la web publicada.
2. 21-dic (decisión mía): NO se ha quitado el tope laxo `fluidez_nodos_3_scrolls_hoy: 4000` de data/presupuesto_rendimiento.yaml: el margen medido es del 4 % (1.438 de 1.500) y `fluidez_destellos_max` falla hoy (1 destello) también sin la ventana; primero medir en GitHub con datos reales.

**N9.328** — Web: WebKit y web-vitals en fluidez.cjs (se mide solo Chromium y el usuario usa iPhone), tarjeta a 480 px con sizes exacto y comprobador naturalWidth frente a clientWidth·dpr (8 borrosas, 41 sobredimensionadas), tope de 6-8 peticiones de portada visibles primero, altura reservada de la cabecera de artista (une N9.130).

1. 21-dic: HECHO en tests/e2e: fluidez.cjs --motor webkit (se salta con aviso si WebKit no está instalado, salida 0; sin CPU×4 ni 4G emulada), comprobador naturalWidth frente a clientWidth·dpr (fluidez_imagenes.cjs; informa sobredimensionadas y borrosas, sin umbral nuevo: fluidez_sobredimensionadas_max / fluidez_borrosas_max opcionales en el yaml). Prueba tests/test_fluidez_webkit_imagenes.py. FALTA: web-vitals (paquete no instalado; no se añaden dependencias), tarjeta a 480 px y sizes exacto en site/js y portadas.py (cambia comportamiento, aparte), tope de 6-8 peticiones y altura reservada de la cabecera de artista, y medir en CI con WebKit instalado
2. 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-06 N9.2201 WebKit y web-vitals; ea-06 N9.2203 tarjeta a 480 px y naturalWidth; ea-06 N9.2204 cola de peticiones de portada; ea-06 N9.2205 cabecera de artista con altura reservada.

**N9.434** — `web.mjs` en tres partes dentro de `semanal.yml` con `tests/e2e/web_paralelo.sh` (de 8 a 3-4 min; margen contra el límite de 340 min).

1. Origen: informe 05-salidas §4 falta 5 y §7 #5 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.435** — `scripts/comprobar_salidas.sh`: receta de 2 minutos para comprobar las fases de salida sobre los datos reales (worktree de `datos`, informe, web, validar --puerta, auditoría, fluidez) sin lanzar la Action.

1. Origen: informe 05-salidas §4 falta 7 y §6 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.436** — Presupuesto `anio/<año>.json` (78 % de 4 MB): alarma temprana (aviso al 70 %, fallo al 90 %) y que durante la carga sea aviso, no `SystemExit`; el fallo queda para la puerta.

1. Origen: informe 05-salidas §4 falta 10 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.437** — Quitar `site/img/caa` del paquete de Pages cuando todos los discos tengan copia propia (−206 MB) y valorar imágenes fuera de git (Release de GitHub, ≤2 GiB por fichero, o `tar.zst` en caché) si se mantiene `-1000`.

1. Origen: informe 05-salidas §5 opciones D y E (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.439** — `web.anio_particion: semestre`: partir `anio/<año>.json` por mitad de año si pasa del 70 % del presupuesto; probar añadir 2024 en una ejecución parcial (`--fechas`) midiendo MB y minutos.

1. Origen: informe ea-06-web §7.1 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.440** — Buscador con 90.000 discos: prueba sintética de 90.000 entradas (tiempo de consulta con CPU ×4) y, si pasa de límite, índice por año o por trozos (Pagefind o MiniSearch por año). Hoy no se adopta nada.

1. Origen: informe ea-06-web §7.5 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.442** — Prueba AVIF frente a webp con 50 portadas (tamaño y SSIM) para la variante grande; adoptar solo si pesa menos del 70 %.

1. Origen: informe ea-06-web N9.2207 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.444** — Comprobar bfcache con Chrome real (navegar atrás/adelante) y registrar el resultado y la fecha como dato.

1. Origen: informe ea-06-web N9.2209 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.445** — Medir cuántas portadas propias faltan hoy y cuántas ejecuciones necesita `portadas` con el tope actual (3.400 discos ≈ 7 ejecuciones de 500, o 1 con los topes nuevos); el número entra en `docs/estado.md`.

1. Origen: informe 07-tareas-docs N9.146 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.81-A5** — Reloj fiable: cron cada 6 h con comprobación barata ('nada que hacer' en < 1 min) y autorrelanzado (gh workflow run) cuando una ejecución acaba en parcial.

1. En semanal.yml cambiar el cron diario '47 4 * * *' por una expresión cada 6 h y adaptar la comparación CRON en el paso 'Fases' (hoy compara con '47 4 * * *' para elegir --solo-reanudar).
2. Hacer que 'python -m scraper.pipeline --solo-reanudar' (rama sin ejecución a medias) salga en segundos con código 0 y sin instalar nada pesado: mover la comprobación antes del pip install si es posible.
3. Añadir paso final: si steps.fases.outputs.resultado == 'parcial', ejecutar gh workflow run semanal.yml (permiso actions: write ya existe) con inputs que reanuden.
4. Mantener concurrency group 'datos' sin cancelar para que el relanzado espere.
5. Actualizar tests/test_workflow.py: nueva expresión cron y paso de autorrelanzado.
6. Registrar el retraso observado (hora de parada vs. hora de reanudación) durante 2 semanas.

**N9.81-D-D.5.4** — No repetir el navegador si los datos no cambiaron: hash de site/data/*.json+index.html guardado en data/; las diarias vacías pasan de 8 a ~2 min.

1. Crear un script/módulo que calcule hash de site/data y site/index.html tras scraper.web.
2. Guardar el hash en data/hash_web.json.
3. En semanal.yml saltar el navegador/Lighthouse si coincide con el guardado.
4. Subir el nuevo hash junto con la validación.
5. Medir minutos.

**N9.81-D-D.6.1** — Auditoría: rutas por config.yaml y tolerancia a ficheros ausentes (validacion_web.json ausente = {}).

1. Usar scraper.config.ruta en auditoria.cargar() en vez de RAIZ / "data/...".
2. Tratar la ausencia de validacion.json y validacion_web.json como {}.
3. Añadir las rutas a config.yaml → rutas.
4. Prueba en tests/test_auditoria.py.

**N9.81-D-D.7.1-2** — Caché entre ramas: guardar con clave de main o usar un release como almacén para que una completa desde claude/… restaure la última.

1. Caché actual: clave cache-datos-run_id con restore-keys cache-datos- y ámbito por rama.
2. Opción A: lanzar cargas desde main/datos.
3. Opción B: subir el tar.zst a un release (gh release upload) y descargarlo al inicio.
4. Verificar restauración.

**N9.81-D-D.7.1-5** — Minutos: ejecutar el navegador solo si cambian los datos y no hacer la «diaria vacía» si no hay estado a medias; ahorro ≈ 7 min × 30 días.

1. Añadir un paso previo en el job diario que compruebe sin checkout pesado si hay estado a medias (gh api del estado_pipeline.json en datos).
2. Si no hay, terminar con `exit 0` antes de checkout/pip/caché.
3. Combinar con D.5.4.
4. Medir.

**N9.81-D-D.7.1-8** — Histórico de tiempos por fase en data/historial_fases.json que no pise estado_pipeline.json.

1. Estado actual: las ejecuciones manuales ya escriben estado_pipeline_manual.json, pero no hay histórico.
2. Añadir `registrar_historial(nombre, segundos, modo)` en pipeline.py.
3. Llamarla tras cada fase hecha.
4. Limitar a N entradas.
5. Prueba.

**N9.81-D-D.7.5-1** — pruebas.yml: concurrency group pruebas-${{ github.ref }} con cancel-in-progress: true.

1. Añadir concurrency.
2. Revisar interacción con publicar-rama.
3. Prueba.

**N9.81-E2** — Contratos de datos: un esquema jsonschema por fichero de salida (candidatos, discos, artistas, lecturas) con campo version_esquema; cada fase valida lo que escribe y falla en origen. Añadir a A.5 el principio 6: 'cada frontera bronce/plata/oro tiene esquema'.

1. Mover DISCO_ESQUEMA de tests/test_config_y_datos.py a un módulo de runtime (nuevo, p. ej. scraper/esquemas.py) y añadir esquemas para candidatos, artistas y lecturas.
2. Mover jsonschema de requirements-dev.txt a requirements.txt (hoy sin uso en runtime).
3. Añadir 'version_esquema' a cada fichero de salida (coordinado con A11) y una función validar_salida(datos, esquema) que use el validador compilado una vez (como en test_config_y_datos.py, 0,35 s para 13.013 filas).
4. Llamarla antes de guardar_json en recoger._escribir, enriquecer.main (línea ~470) y clasificar/artistas; si falla, lanzar excepción para que la fase salga con error.
5. Prueba: un campo mal formado detiene la fase; subir version_esquema al cambiar el esquema.
6. Añadir a A.5 de docs/arquitectura.md el principio 6.

**N9.81-E3** — Emparejador con rapidfuzz.process.cdist en bloques (primera palabra del artista o título) para el índice local del volcado (A6) y para 'menciones emparejadas' (B.0-3); medir con los 22.268 casos reales.

1. rapidfuzz ya está en requirements.txt (hoy solo lo usa validar.titulos_casi_iguales); util.similitud (línea ~73) usa difflib.SequenceMatcher.
2. En volcado_mb.py agrupar el índice en bloques (primera palabra normalizada del artista y del título) y comparar con rapidfuzz.process.cdist por bloque.
3. Añadir en util.py una función similitud_rapida (misma escala 0..1) y usarla en MusicBrainz._elegir solo con el índice local; dejar similitud tal cual para la API.
4. Escribir un script de comparación (fuera del repo) con los 22.268 casos reales: decisiones difflib vs rapidfuzz; fallar si > 0,5 % cambian.
5. Ampliar tests/test_volcado_mb.py con el emparejado por bloques.
6. Medir tiempo con bloques frente a la estimación de 90 min sin bloques.

**N9.81-A13** — Prototipo de DuckDB como derivado para validar y analizar (no como fuente) y decisión escrita con medidas de consulta.

1. Elegir 3 comprobaciones de validar.py con recorridos sobre discos.json (p. ej. cobertura_campos, duplicados, sin_ep).
2. Escribir un script de medida fuera del repo que cargue discos.json con duckdb read_json_auto y repita esas consultas en SQL (duckdb solo como dependencia de dev, requirements-dev.txt).
3. Medir tiempo y memoria JSON vs DuckDB.
4. Anotar la decisión y las medidas en la sección A.4.4 de docs/arquitectura.md; no cambiar el flujo si no compensa.

**N9.81-A14** — Seguridad de workflows: permisos mínimos por trabajo (quitar pages/id-token de semanal), acciones fijadas por SHA, valores de workflow_run por env en aviso.yml, y limitar Write de Claude a una ruta. Estado: aviso.yml ya pasa el evento por env.

1. semanal.yml: quitar 'pages: write' e 'id-token: write' (la publicación vive en publicar.yml); dejar contents: write y actions: write.
2. Fijar por SHA las acciones (checkout, setup-python, setup-node, cache/restore y save, upload-artifact, claude-code-action) con comentario de versión; dependabot (github-actions, mensual) ya las actualiza.
3. semanal.yml, paso de Claude: cambiar --allowedTools 'Read,Write' por 'Read,Write(data/respuestas_llm.json)' (comprobar la sintaxis en la documentación de claude-code-action).
4. Añadir en tests/test_workflow.py una prueba que recorra .github/workflows/*.yml y falle si hay '${{ github.event.' dentro de bloques run: o permisos no usados.
5. Confirmar que aviso.yml ya usa env (NOMBRE, RAMA, URL...).

**N9.81-E3b** — Informe de falsos negativos de los 7.027 'no encontrado' de MusicBrainz con model2vec (segunda opinión, solo informe, nunca decide).

1. Leer las claves 'rg:artista|titulo' con 'no_encontrado' de data/cache/musicbrainz.json (7.027).
2. Con el índice local de A6, buscar para cada una los candidatos más parecidos con embeddings de model2vec (dependencia solo de dev, no instalada hoy).
3. Escribir los pares dudosos en un fichero de referencia (nuevo, en data/) sin tocar ninguna decisión.
4. Revisar 50 pares con Claude en la sesión y guardar el resultado como CSV de referencia (patrón de revision_*.csv).
5. Añadir una comprobación semanal en validar.py que lea ese CSV.

**N9.81-E6** — zstd en los ficheros de A1 y medir tamaño y tiempo frente a gzip con la caché real de 349 MB.

1. semanal.yml ya empaqueta con tar -I 'zstd -T0 -3'; añadir antes una medida: tiempo y tamaño de tar+gzip frente a zstd en niveles 3 y 9 sobre data/cache.
2. Escribir la tabla (tamaño, segundos) en $GITHUB_STEP_SUMMARY desde el paso 'Empaquetar páginas y lecturas'.
3. Elegir el nivel con mejor compromiso y fijarlo; actualizar la comprobación de test_workflow.py (tar -I 'zstd -T0 -3' -cf).

**N9.81-E8** — Feeds de revistas con ETag (Pitchfork feed-album-reviews, Consequence) en data/fuentes.yaml; antes leer su robots.txt y términos (sin comprobar).

1. Leer robots.txt y términos de Pitchfork y Consequence (sin comprobar hoy) y anotar el resultado.
2. Añadir las dos fuentes a data/fuentes_candidatas.yaml con tipo rss (el lector rss de scraper/lectores.py ya existe).
3. Probar con python -m scraper.probar o recoger --solo=<id> y comprobar discos nuevos y bloqueos.
4. Pasar a data/fuentes.yaml con activa: true solo si da >= 1 disco nuevo y 0 bloqueos; si no, documentar el motivo.
5. Confirmar que Navegador manda If-None-Match con el ETag (depende de E1).

**N9.81-E9** — uv pip compile con sumas de comprobación y ruff en Pruebas (opcional).

1. Generar un fichero de bloqueo con hashes (uv pip compile --generate-hashes) a partir de requirements.txt y requirements-dev.txt.
2. En pruebas.yml instalar con pip install --require-hashes sobre el bloqueo.
3. Añadir una prueba o paso que recompile y falle si el resultado difiere del bloqueo del repositorio.
4. Opcional: añadir un paso con ruff (ruff check) en el job python y configuración mínima.
5. Comprobar que dependabot (pip, mensual) sigue funcionando con el bloqueo.

**N9.81-E10** — Prueba de dlt 1.33.0 en una sola fuente (p. ej. radar_deezer, 78 % de las páginas, G8 de B): medir si su estado incremental evita releer y dónde guarda su estado.

1. Localizar la fuente radar_deezer en data/fuentes.yaml y cómo la lee scraper/radar.py / lectores.py.
2. Escribir un prototipo fuera del repo con dlt (dependencia no instalada hoy) que lea esa sola fuente con estado incremental.
3. Comparar la salida con la del lector actual (mismos discos) y contar peticiones en una 2.ª pasada.
4. Anotar dónde guarda dlt su estado (compatibilidad con la caché de A1) y la decisión en docs/arquitectura.md.

**N9.81-E12** — Medida de escala: ejecutar recoger/clasificar/web con 5x los discos (datos sintéticos) y registrar tiempo y memoria; aviso si una fase crece más que lineal.

1. Escribir un generador de datos sintéticos (a partir de data/discos.json ampliado 5x con títulos distintos) en tests o en un script, sin tocar datos reales.
2. Ejecutar las tres fases sobre ese conjunto, midiendo tiempo y memoria máxima (resource.getrusage).
3. Volcar la tabla al resumen de métricas de A7 (data/metricas_carga.json).
4. Añadir en validar.py un aviso si el tiempo por fase crece más que linealmente (comparación 1x frente a 5x).

**N9.81-D-D.5.3** — Partes del navegador en paralelo en semanal.yml (web_paralelo.sh) y registrar el tiempo de A, B y C.

1. Sustituir `CAPTURAS=1 node tests/e2e/web.mjs site` por `tests/e2e/web_paralelo.sh site` en semanal.yml.
2. En web_paralelo.sh registrar segundos de cada parte A/B/C.
3. Conservar CAPTURAS=1 en una de ellas.
4. Medir resultado.

**N9.81-D-D.5.6** — Dividir validar.py por capas sin cambiar resultados (hay COMPROBACIONES por decorador).

1. Guardar md5 de la salida actual.
2. Crear paquete scraper/validacion/ con módulos por capa.
3. Mover grupos de comprobaciones conservando el registro por decorador.
4. Dejar scraper/validar.py como fachada.
5. Comparar md5 y tests.

**N9.81-D-D.6.3** — Leer plan_cierre.yaml una sola vez en auditoria.

1. Cargar plan_cierre.yaml una vez en `auditar()`.
2. Pasar el resultado a `evidencia_requisito`.
3. Eliminar la relectura en `pendientes_del_plan()`.
4. Prueba.

**N9.81-D-D.7.1-7** — queue: max y/o grupo de concurrencia distinto para la fase web, para que no se cancelen peticiones en espera.

1. Revisar concurrency group: datos.
2. Evaluar `queue: max`.
3. Decidir con N9.81-A.
4. Prueba.

**N9.81-D-D.7.2-1** — universo.yml: cambiar a release-group.tar.xz/JSON, tiempo < 8 min con la misma cobertura.

1. Revisar volcado_mb.py y universo.py.
2. Añadir lector del volcado JSON de release-group.
3. Comparar resultados.
4. Actualizar universo.yml y pruebas.

**N9.81-D-D.7.2-2** — universo.yml: observar la primera ejecución por schedule y registrar la causa de la fallida del 8-dic.

1. Mirar la ejecución fallida con gh run view.
2. Añadir salida de error visible.
3. Esperar al 8 del mes siguiente.
4. Anotar resultado.

**N9.81-D-D.7.3-3** — publicar.yml: prueba en vivo antes de publicar a todos (despliegue previo) y revertir si falla.

1. Evaluar despliegue previo.
2. Mover vivo.mjs.
3. Mecanismo de revertir.
4. Prueba.

**N9.81-D-D.7.4-1** — publicar-rama.yml: comprobar que no se ejecuta para envíos solo de documentos.

1. Confirmar paths-ignore en pruebas.yml.
2. Buscar con gh api ejecuciones tras un envío solo-docs.
3. Anotar.

**N9.81-D-D.7.4-2** — publicar-rama.yml: registrar y clasificar la causa de las 20 ejecuciones fallidas.

1. Listar ejecuciones fallidas con gh api.
2. Leer registro.
3. Clasificar.
4. Anotar.

**N9.81-D-D.7.5-3** — Clasificar los 148 fallos de Pruebas por causa (código, datos de datos, red).

1. Listar fallos con gh api.
2. Leer registro.
3. Clasificar.
4. Anotar.

**N9.81-D-D.7.6-2** — aviso.yml: avisar de la diaria solo si no es una ejecución vacía.

1. Leer estado_pipeline.json.
2. Saltar si terminada y sin cambios.
3. Probar.

**N9.329** — Importar a tareas.yaml, con ids únicos y sin descartar ninguna, las tareas propuestas por los 15 informes de docs/pipeline/carga-2026-12-21/ que no estén ya cubiertas por N9.300-N9.328; fusionar las duplicadas indicando «cubierta por X»; cerrar con evidencia las hechas en código desfasadas.

1. 21-dic: importadas 65 tareas nuevas N9.401–N9.465 (las que ninguna de N9.300–N9.328 cubre) y enlazadas en `pasos` de N9.300–N9.328 las 123 propuestas de los informes que ya cubren (cada una con su origen). Resumen en docs/arquitectura.md (sección N9.135, «Importación de las propuestas de los informes»).
2. Falta: cerrar con evidencia las hechas en código desfasadas (eso es N9.318 y N9.465) y ver Pruebas en verde en GitHub.

**N9.432** — Punto de control por fase con ritmo propio: `cada_minutos` por fase (la caché de artistas pesa 16 MB: subirla cada 30 min inflaría `datos`; solo en la parada y cada 60 min) y `rutas_punto_control(config, fase)`.

1. Origen: informe 04-artistas §6 bloque 1 #1-2 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.438** — Pruebas de escala sintéticas de almacén y salidas: 18 mil discos (hoy) y 90 mil (10 años), midiendo tamaño de `site/`, de `discos.json` y de `novedades.db`, tiempos de preparar/terminar y proyección a 5 y 10 años; aviso al 85 % de 100 MB. Ninguna prueba ejecuta hoy las fases de salida con el volumen real.

1. Origen: informe ea-02-almacen N9.210; 05-salidas §6 huecos; ea-01-orquestacion N9.212 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.446** — Fijar las acciones de los workflows por SHA con `pinact run`, comprobar con `pinact run --check` y dejar a dependabot el mantenimiento (cierra A14; zizmor `unpinned-uses` limpio).

1. Origen: informe ea-01-orquestacion N9.203 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.447** — Métricas por fase también en cada punto de control (no solo al terminar), en `GITHUB_STEP_SUMMARY`, con alarma si la caché de Actions sirve menos del 50 % (R53 en validar).

1. Origen: informe ea-01-orquestacion N9.205 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.448** — Documentar y comprobar la decisión «no se reparte MusicBrainz en varios runners» (el límite de 1/s es del proyecto, no de la IP): sección de arquitectura.md y comprobación de que semanal.yml no tiene `strategy.matrix` sobre fases de MB; la alternativa es el volcado.

1. Origen: informe ea-01-orquestacion N9.208 y §2.3 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.449** — Composite action local `.github/actions/datos` (checkout de `datos`, sincronizar, restaurar caché y guardar) usada por semanal, universo y volcados en lugar de copiar los pasos.

1. Origen: informe ea-01-orquestacion N9.209 y §2.8 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.450** — semanal.yml: límite de tiempo de la carga a 310 min o job a 350 (hoy 320/340 muy justo), `timeout` y umbrales leídos de `config.yaml` por un paso Python, y un paso que imprime `llamadas_cache/llamadas_red` y el registro de restauración de caché.

1. Origen: informe 06-infra §7 #5; ea-01-orquestacion N9.214 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.451** — Escrituras atómicas (archivo temporal + reemplazo) en `radar.py`, `mapear.py`, `universo.py` y `estado.py`: D.1.3 solo cubre informe, web y referencias.

1. Origen: informe 06-infra §4 ausente 9 y §7 #9 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.452** — `checkpoint_fichero` devuelve True cuando el almacén está ocupado aunque no haya copiado nada: usar `instantanea` (VACUUM INTO) y no dar por bueno un punto de control sin copia.

1. Origen: informe 06-infra §4 ausente 5 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.453** — Corregir afirmaciones falsas en configuración y documentos: `config.yaml:337` («almacen_datos viaja con la caché»), la causa de N9.108 (los candidatos van a git en trozos y los borraba sincronizar), `cron` de N9.81-A5 («cada 6 h») frente a N9.106-B6 («semanal») frente a lo real (diario con autorrelanzado), P1b («DuckDB») frente al código (SQLite).

1. Origen: informe 06-infra §4 contradictorias y §7 #7 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.454** — Fijar el código de la carga: guardar en `estado_pipeline.json` el SHA de `main` con que empezó y que cada reanudación use ese SHA (o falle con motivo si `scraper/` cambió), para no mezclar versiones entre ejecuciones.

1. Origen: informe 07-tareas-docs N9.137 y §3 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.455** — La publicación de datos espera a la carga: `ejecucion_sin_parar` y «carga terminada» pasan de aviso a bloqueo en `validar --puerta` cuando la carga es completa y no ha terminado.

1. Origen: informe 07-tareas-docs N9.138 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.456** — Recalibrar y documentar los mínimos de `resenas_cobertura` (50 %), `muestra_de_referencia` (85 %) y `fama_cobertura` (95 %) con la medida actual (34,7 %, 71,2 %, 94,4 %), apuntando en cada umbral la fecha y qué mide, para que la puerta distinga dato malo de umbral de otra escala. No baja ninguno sin decisión del usuario (N9.319, N9.321).

1. Origen: informe 07-tareas-docs N9.140 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.457** — Unir la rama del pipeline `worktree-agent-a82d62c92fe758baa` (huella de entradas, intentos, `ejecutar_fase`, prueba de recorrido) a la rama de trabajo, o decir que no se hace, y corregir `docs/relevo.md` (dice que se unió, falso) y `arquitectura.md §0 bis` (dice que la del almacén está sin unir, y sí lo está).

1. Origen: informe 07-tareas-docs N9.145 y §2.1 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.458** — Regla de `validar` `tareas_hechas_con_evidencia`: vigila (aviso) mientras haya hechas sin prueba y bloquea al llegar a 0; la cifra entra en `docs/validacion.md`.

1. Origen: informe ea-07-calidad N9.204 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.459** — Hypothesis en 3-4 funciones puras (normalización de artista y título, fechas, clave de disco, `mes_de`) con `max_examples` fijo y `derandomize` en CI.

1. Origen: informe ea-07-calidad N9.208 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.460** — Prueba golden por lector (syrupy o JSON propio) y huella de estructura por fuente en `datos`, con una regla de `validar` si los items de una fuente caen más del 50 % sin cambio de código.

1. Origen: informe ea-07-calidad N9.209 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.461** — Mutación manual con mutmut en `tareas.py`, `consolidar.py` y `clasificar.py` (workflow manual, nunca en push) y tabla de supervivientes por módulo.

1. Origen: informe ea-07-calidad N9.210 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.462** — `vigilante.yml` abre o actualiza un Issue por alarma (etiqueta `vigilante`, idempotente) y lo cierra al resolverse.

1. Origen: informe ea-07-calidad N9.211 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.463** — `datacontract lint` del bloque ODCS de `contratos.yaml` y decisión sobre subir de ODCS 3.1 a 3.2.0 (nota con las diferencias).

1. Origen: informe ea-07-calidad N9.212 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.464** — `pytest-randomly` en una ejecución de prueba para listar los tests de orden dependiente; arreglar o dejar fuera con motivo.

1. Origen: informe ea-07-calidad N9.213 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.465** — Limpieza de tareas.yaml según los informes (sin borrar historia): anular N9.102-2.10 (918 agregadores: son 15), borrar el código y la config de iTunes y Last.fm sin clave (N9.102-2.11 ≡ N9.103-2.2), cerrar con la tabla actual N9.102-2.9 ≡ N9.103-3.8 (11.342, no 7.277), reformular N9.128 («finales buenos por segundo», no ≥0,8 consultas/s), corregir la contradicción de N9.103-5.7 (solo Álbum+EP, decidido en el mensaje 246), y fusionar duplicadas indicando «cubierta por».

1. Origen: informe 01-recoger §9; 02-enriquecer-criticas §7; 04-artistas §4; 05-salidas §4; 06-infra §4; 07-tareas-docs §1-2 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.81-D-D.7.3-1** — publicar.yml: regenerar la web con scraper.web (igual que D.3.1).

1. Verificado en publicar.yml.
2. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.
3. Ejecutar `python -m pytest -q tests/test_workflow.py` (o la prueba del cambio) y `python -m scraper.tareas` para comprobar el resultado.

**N9.81-A19** — Regenerar la web sin esperar a la carga: publicar.yml ejecuta scraper.web completo (6-15 s) en vez de solo --previa. Estado: hecho.

1. Verificar que publicar.yml ejecuta 'python -m scraper.web' tras superponer los datos de la rama datos.
2. Verificar que tiene concurrency group 'publicar' distinto de 'datos'.
3. Comprobar tests/test_workflow.py::test_publicar_regenera_la_web_entera_sin_esperar_a_la_carga.
4. Medir el tiempo de llegada a Pages con una carga en curso.

**N9.81-E11** — Prueba 'cortar en cada punto': para cada fase, matar el proceso en 3 puntos y comprobar que la reanudación da el mismo resultado.

1. Partir de test_sigterm_a_mitad_de_fase_vacia_las_caches_y_sale_con_75 y test_punto_control_pasa_los_argumentos_y_el_codigo_de_salida_de_la_fase en tests/test_persistencia.py.
2. Parametrizar por fase (14 en FASES) y por 3 puntos de corte (inicio, mitad, antes de guardar) con datos de ejemplo de tests/fixtures.
3. Para cada caso: lanzar la fase con punto_control, enviar SIGTERM en el punto, relanzar y comparar la salida con una ejecución sin corte.
4. Resolver con una variable de entorno de prueba o un módulo simulado el modo de provocar el corte en un punto fijo.
5. Debe ser rápida (la prueba completa corre en GitHub, no en la sesión).

**N9.81-B-R6** — radar_deezer con hilos propios (4) o más ritmo hasta el límite de Deezer, tras verificar su cuota (G8: camino crítico de 43-63 min, 78 % de las páginas leídas).

1. Verificar la cuota vigente en developers.deezer.com (la cifra «50 por 5 s» de config.yaml:42 no está verificada).
2. En radar.leer_radar_deezer (radar.py:137) paralelizar el bucle por artista con ThreadPoolExecutor usando un parámetro de la fuente radar_deezer en data/fuentes.yaml (p. ej. hilos).
3. Mantener el intervalo por servidor de Navegador._esperar para no superar api.deezer.com: 0.25 s.
4. Guardar ids_dz y relacionados en la caché de forma segura frente a hilos.
5. Prueba con navegador falso: mismos resultados que en serie y ritmo respetado.
6. Comparar min de la fuente radar_deezer en estado_fuentes.json antes y después.

**N9.81-C-T-A4** — Escalonar caducidades: `refrescar_discografia_dias` + desplazamiento por MBID (hash 0–14 días).

1. Añadir función desplazamiento(m, dias=14) = int(sha1(m).hexdigest(),16) % (dias+1) en artistas.py.
2. En el cálculo de `viejo`, comparar con refrescar + desplazamiento(m).
3. Config artistas.escalonado_dias: 14.
4. Prueba: con 1.000 MBID de la misma fecha, las caducidades se reparten y ninguna semana supera el 15 %.

**N9.81-C-T-A5** — Caducidad y reutilización para popularidad y fama de ListenBrainz (guardar fecha; pedir solo nuevos o > 14 días).

1. En popularidad (main) guardar 'f' fecha por rg y filtrar `rgs` a los sin dato o con fecha > popularidad.refrescar_dias (14).
2. En fama_artistas, filtrar `mbids` con fama['lb'] sin fecha reciente (guardar fama['lb_fecha'][mbid]).
3. Imprimir número de llamadas por bloque.
4. Prueba con datos recientes: 0 llamadas.

**N9.81-D-D.5.5** — Esquema de discos.json (jsonschema) como comprobación P0 de validar con mínimos (≥ N discos, claves obligatorias).

1. Definir el esquema en data/ (p. ej. data/esquema_discos.json).
2. Añadir comprobación con decorador `@comprobacion` en validar.py usando jsonschema.
3. Umbral `discos_minimos` en config.yaml.
4. Enlazar al requisito P0 en data/requisitos.yaml.
5. Pruebas en tests/test_validar.py.

**N9.81-D-D.7.5-2** — publicar-rama.yml reutiliza el resultado del navegador de Pruebas (artefacto validacion_web.json) y solo corre validar --puerta; ahorro ~5 min.

1. En pruebas.yml subir data/validacion_web.json como artefacto.
2. En publicar-rama.yml descargar el artefacto del run asociado.
3. Quitar web_paralelo.sh del paso.
4. Mantener `validar --puerta`.
5. Medir.

**N9.81-A20** — Medir el volcado de Discogs masters (609 MB gz) como fuente de estilos para los discos sin subgénero.

1. Escribir un script de medida (fuera del repo) que lea el volcado masters en streaming (como lineas_volcado de volcado_mb.py) y filtre por artista y título normalizados con util.normalizar.
2. Cruzar con los 1.824 discos sin subgénero de data/discos.json y contar cobertura.
3. Medir precisión frente a data/revision_clasificacion.csv y las 479 etiquetas con subgénero.
4. Adoptar solo si supera 88 % / 56 %; si no, documentar el resultado en docs/arquitectura.md.
5. Si se adopta, añadir un lector en enriquecer.py (estilos Discogs) reutilizando la descarga de A6.

**N9.81-C-T-C2** — Medir cuántos de los 1.391 discos sin subgénero tienen etiquetas finas no mapeadas (etiquetas desconocidas por frecuencia) y cuántos son country/blues genéricos. Objetivo: bajar 10,7 % a < 8 %.

1. Escribir una función en scraper/informe.py (o módulo nuevo mínimo) que lea data/discos.json y seleccione discos con subgeneros == [].
2. Para cada uno, recorrer clasificar.etiquetas_de(d, tax) y contar las etiquetas no presentes en tax.alias ni tax.genericas ni mapeo (reutilizar clasificar._conocida_entera).
3. Separar los discos cuyo único hallazgo es una familia genérica (tax.genericas: country/blues) de los que tienen etiquetas finas desconocidas.
4. Escribir data/informe_sin_subgenero.csv (etiqueta, veces, discos) y las cifras de reparto.
5. Añadir en validar.py una comprobación con umbral configurable (sin_subgenero_max_pct: 8) en data/config.yaml.

**N9.81-C-T-A9** — Probar el volcado `artist.tar.xz` de MusicBrainz: tiempo de descarga/filtrado en Action y % de los 8.118 artistas que resuelve.

1. Revisar scraper/volcado_mb.py (ya existe) y extender para leer artist.tar.xz.
2. Filtrar por MBID de data/artistas.json y extraer país/ciudad con la misma función origen().
3. Comparar país con artistas.json y calcular % de coincidencia.
4. Medir tiempos en una Action de prueba (workflow_dispatch).
5. Si ≥ 99 %, usar el volcado como fuente antes de pedir a la API en artistas.main().

**N9.81-D-D.7.1-6** — Permisos mínimos: quitar pages e id-token de semanal.yml.

1. Eliminar `pages: write` e `id-token: write` del bloque permissions.
2. Mantener contents y actions write.
3. Prueba.

**N9.441** — Color dominante de 3 bytes por disco en el índice como marcador mientras llega la portada, para bajar el CLS y las «portadas grises a 250 ms».

1. Origen: informe ea-06-web N9.2206 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.

**N9.443** — TTFB de GitHub Pages desde 3 regiones (index.html e inicio.json) y decisión sobre Cloudflare Pages (límite de 20.000 ficheros); si el TTFB es menos del 20 % del LCP, se cierra como descartado.

1. Origen: informe ea-06-web N9.2208 (docs/pipeline/carga-2026-12-21/). Importada por N9.329 el 21-dic-2026; sin empezar.


# Todas las tareas, por grupo


## N9

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N9.81 | Revisión completa de los procesos de datos: workflows (semanal, universo, publicar, publicar-rama), fases (recoger → … → auditoría), servicios externos (MusicBrainz, Deezer, Discogs, Wikidata, ListenBrainz, Last.fm, iTunes, TheAudioDB, Cover Art Archive, revistas), ventana de fechas y rangos, caché y tiempos reales por fase; buscar qué se repite sin necesidad (una carga completa de 5 h con 21.839 consultas a MusicBrainz) y rediseñar para que un cambio de código o de formato de datos se regenere en minutos con la fase web sin repasar todas las fuentes | docs/arquitectura.md, docs/arquitectura.md, .github/workflows/semanal.yml, scraper/pipeline.py | docs/arquitectura.md con una tabla por fase (qué hace, de dónde lee, a qué servicio llama y a qué ritmo, cuánto tarda medido, qué caduca y cuándo) y una lista de mejoras con tarea; la comprobación doc_proceso_datos exige que exista | en_curso |
| N9.82 | Ficha de artista: análisis completo, elemento a elemento y a bajo nivel, frente a AllMusic, AOTY, RYM, New Music Tracker y Metacritic (capturas del usuario en docs/referencias y webs en vivo) y a los estándares (WCAG 2.2, APG, NN/g, Baymard, Core Web Vitals): funcional, visual, datos, estados, accesibilidad, rendimiento, navegación, i18n | docs/web.md | sección «Artista» de docs/web.md (no un fichero nuevo) con tabla de elementos (igual / mejor / peor / falta / descartar con motivo), medidas en móvil y escritorio y las tareas resultantes | pendiente |
| N9.83 | Cierre real de listado, ficha del álbum, rendimiento, paginación y navegación: repasar cada tarea abierta (N9.71–N9.80, N9.62, N9.22, N9.24, N9.53…), dejar lista de gaps con motivo y cerrar solo lo que esté en main, con Pruebas en verde y comprobado en la web publicada | docs/arquitectura.md, docs/arquitectura.md, .github/workflows/semanal.yml, scraper/pipeline.py | docs/web.md y docs/web.md con la columna «visto en vivo» y fecha; scraper.verificacion en verde para cada cierre | pendiente |
| N9.80 | Ficha: llevar el «puesto del año» dentro del detalle del disco (scraper/web.py) para no descargar el año entero (722 KB) al abrir cualquier ficha | scraper/web/, site/js/, tests/test_puesto_anio.py, tests/e2e/web.mjs | prueba X104 (puesto del detalle = calculado con el año, 0 peticiones al año al abrir) y rendimiento.cjs: abrir ficha ≤ 150 KB sin bajar hasta «Parecidos» | hecha |
| N9.79 | Apuntar no lanza workflows: pruebas.yml ignora los envíos que solo tocan docs, peticiones o tareas; la regla y el modo de no olvidar nada entre sesiones quedan en CLAUDE.md (punto 11) | .github/workflows/pruebas.yml, tests/test_workflow.py, CLAUDE.md | tests/test_workflow.py::test_apuntar_peticiones_o_tareas_no_lanza_las_pruebas; un envío solo de docs no crea ejecución de Pruebas en GitHub | en_curso |
| N9.73 | Recarga sin parpadeo: un solo pintado (sin previa que se tira ni segundo repintado) y sin la espera de 600 ms antes de pedir inicio.json | site/js/, site/sw.js, scraper/web/, tests/e2e/web.mjs, data/requisitos.yaml | tests/e2e/rendimiento.cjs: CLS = 0 en la carga y LCP en móvil medio ≤ 2,0 s; prueba X en web.mjs: el nº de tarjetas no cambia entre el primer y el segundo pintado | hecha |
| N9.74 | Service worker «stale-while-revalidate» para código, textos y datos, e inicio.json sin no-cache (con ETag) | site/js/, site/sw.js, scraper/web/, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: recarga en caliente con LCP ≤ 0,3 s en móvil medio y < 5 peticiones al servidor | hecha |
| N9.75 | No bajar el año entero al primer toque ni al abrir una ficha: la ficha pide solo lo suyo | site/js/, site/sw.js, scraper/web/, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: primer scroll ≤ 100 KB y abrir ficha ≤ 100 KB en móvil lento | hecha |
| N9.76 | Pintar listas por trozos y content-visibility: ninguna tarea larga de más de 100 ms al abrir ficha, artista o cambiar filtro | site/js/, site/sw.js, scraper/web/, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: tareas largas ≤ 100 ms por acción en móvil lento | en_curso |
| N9.77 | Precargar ficha y artista al acercarse (hover/touchstart) y transición suave de vistas | site/js/, site/sw.js, scraper/web/, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: abrir ficha tras hover ≤ 150 ms medidos sin esperas | hecha |
| N9.78 | Presupuesto de rendimiento en CI: Pruebas falla si LCP, CLS o KB pasan el límite | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | Pruebas ejecuta rendimiento.cjs en local y compara con data/presupuesto_rendimiento.yaml | hecha |
| N9.71 | Rendimiento de carga y navegación (recarga con parpadeo, listados, fichas y artistas lentos): medir en móvil medio (CPU×4, 4G) y escritorio la carga en frío y en caliente, la recarga, el primer scroll, abrir ficha, abrir artista y volver; analizar cómo se carga (previa estática → inicio.json → segundo pintado → anio/*.json de 722 KB al primer toque), cómo se pagina (tandas de 30 sin virtualizar, se repinta todo al cambiar), la caché (service worker «red primero» y no-cache en inicio.json) y compararlo con Core Web Vitals (LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1), con UX modernas (esqueletos, precarga al acercarse, view transitions, stale-while-revalidate, content-visibility) y con frameworks modernos (decidir con medidas si compensa alguno o basta con arreglar lo propio); salen tareas con presupuesto medido | docs/web.md, data/tareas.yaml | docs/web.md con medidas (LCP, CLS, INP, tareas largas, KB, peticiones) por pantalla y perfil, comparativa con estándares y alternativas, y las tareas resultantes en data/tareas.yaml; se repite con tests/e2e/rendimiento.cjs | hecha |
| N9.72 | Validar la ficha del álbum y el listado en la web en vivo con el navegador (no solo marcas en el código): recorrer cada elemento de docs/web.md y docs/web.md en móvil y escritorio, claro y oscuro, comparar con las capturas del usuario y dejar por elemento: igual, mejor, peor o falta; cerrar N9.51, N9.59, N9.66 y N9.68 con marca comprobable | docs/web.md, docs/web.md, data/verificacion.yaml | las dos tablas de análisis llevan una columna «visto en vivo» con fecha y resultado por elemento, y scraper.verificacion da ✓ a N9.51, N9.59, N9.66 y N9.68 | hecha |
| N9.70 | Acelerar las pruebas: medido en GitHub, Pruebas python ≈ 7,5 min (datos 253 s + pytest 173 s) y Pruebas web ≈ 14 min (datos 323 s + navegador en serie 508 s); publicar-rama repite todo. Causas: se baja todo el historial de la rama datos y se copian 147.000 ficheros (127.000 son la caché HTTP que nadie lee), pytest en un solo proceso y la prueba del navegador en un solo proceso | scraper/ramas.py, .github/workflows/pruebas.yml, .github/workflows/publicar-rama.yml, tests/e2e/web.mjs, tests/e2e/web_paralelo.sh, requirements-dev.txt | duraciones de los jobs python y web de Pruebas en GitHub antes (7,5 y 14 min) y después, con las pruebas en verde | hecha |

## N0

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N0.1 | Cuando acabe la carga de 2025: fusionar a main y comprobar la web real | git merge, node tests/e2e/vivo.mjs | vivo.mjs pasa en la URL publicada y muestra X23–X30 | hecha |
| N0.2 | R6: todo 2026 (ene–dic) presente | data/config.yaml ventana | comprobación ventana_y_meses en verde | hecha |
| N0.3 | R44: Caitlyn Smith, Zeitgeist y Wycked Angel en la web o con causa apuntada | data/revision_perdidos.csv | comprobación perdidos_reportados en verde | hecha |
| N0.4 | R13: clasificación correcta con datos suficientes (acuerdo con Wikipedia) | data/referencia_wikipedia.json | comprobación acuerdo_wikipedia con datos y ≥ umbral | hecha |
| N0.5 | C20 estados de ánimo: quitarlos de la web (el usuario lo pidió, Q058) | site/app.js, site/i18n/*.json | tests/test_descartes_y_animos.py: ningún estado de ánimo en la web | hecha |
| N0.6 | F5 orden ponderado por nº de reseñas sin prueba en navegador | tests/e2e/web.mjs | prueba web:F5: un disco con 1 reseña no queda por encima de uno con 6 de nota parecida | hecha |
| N0.7 | Q039/Q069: listas del usuario (yearendlists) tenidas en cuenta, comprobado en la web | tests/e2e/web.mjs | web:X28 ya la cubre; revisar que lista 2019–2024 tiene ≥ 3 listas tras la carga | pendiente |
| N0.8 | Americana UK y Louder Than War bloqueadas: buscar fuente alternativa legal (sin saltar bloqueos) | data/fuentes.yaml, data/fuentes_candidatas.yaml | estado_fuentes.json: fuente nueva en ok con ≥ 20 reseñas | hecha |
| N0.9 | «Crock of Hits» publicado aunque revision_descartes.csv lo descarta | scraper/consolidar.py | tests/test_descartes_y_animos.py: ningún descarte revisado está en discos.json | hecha |
| N0.10 | 535 discos «Sin subgénero»: bajar con reglas de la taxonomía (sin crear subgéneros) | datos:data/mapeo_etiquetas.csv | comprobación cobertura_subgenero sube y no baja el acierto de revision_clasificacion.csv | pendiente |

## N1

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N1.1 | Crear la rama `datos` con el estado actual de los datos generados | git branch datos | script scraper/ramas.py comprueba que `datos` existe y tiene site/data y data/*.json | hecha |
| N1.2 | La recogida guarda SOLO en `datos` (GIT_RUTAS y push) | scraper/pipeline.py, .github/workflows/semanal.yml | test: el workflow semanal hace checkout y push de `datos`, y nunca de la rama de código | hecha |
| N1.3 | Mover a `datos` lo que escribe la máquina: docs/estado.md, validacion.md, informe.md, auditoria-mensajes.md, data/validacion*.json | scraper/estado.py, scraper/validar.py, scraper/auditoria.py | test: esos ficheros no están versionados en main | hecha |
| N1.4 | Workflow nuevo `publicar.yml`: une código de main + datos de `datos`, prueba y despliega; cola propia `publicar` | .github/workflows/publicar.yml | tests/test_workflow.py: grupo distinto de `datos`; la prueba real (N1.10) termina en < 10 min | hecha |
| N1.5 | Disparadores de publicar: push a main (site/**), fin de la recogida y a mano | .github/workflows/publicar.yml, .github/workflows/semanal.yml | test: los tres `on:` presentes; prueba real: un cambio de código se publica con la carga corriendo | hecha |
| N1.6 | Quitar del semanal el trabajo de despliegue (deja de bloquear la cola) | .github/workflows/semanal.yml | test: semanal.yml no contiene deploy-pages | hecha |
| N1.7 | publicar-rama.yml solo para código y sin empujar a la rama de trabajo (evita el choque) | .github/workflows/publicar-rama.yml, scraper/unir_main.py | test: no hay `git push` a la rama de trabajo; 5 push seguidos sin fallo en la Action | hecha |
| N1.8 | Pruebas del navegador sin datos guardados en el código: en GitHub (Pruebas, publicar-rama) y en local se ponen encima los datos reales de la rama `datos` (en lugar de ≈200 discos de ejemplo, que no representarían los datos reales) | .github/workflows/pruebas.yml, .github/workflows/publicar-rama.yml, scraper/ramas.py | tests/test_workflow.py: pruebas.yml y publicar-rama.yml ejecutan `scraper.ramas superponer` antes de probar; las pruebas pasan en un árbol sin datos tras superponer | hecha |
| N1.9 | Comprobación automática: un commit de código no toca datos generados y al revés | scraper/validar.py | comprobación separacion_codigo_datos en verde; falla si se mete un fichero de datos en main | hecha |
| N1.10 | Prueba de humo real: recogida incremental en marcha + cambio de interfaz publicado a la vez | Action manual | ambas terminan en success y la web real muestra el cambio | hecha |
| N1.11 | Documentar la arquitectura nueva en lenguaje sencillo y actualizar relevo y CLAUDE.md | docs/arquitectura.md, docs/relevo.md, CLAUDE.md | comprobación sin_jerga y relevo.md menciona la rama datos | hecha |

## N2

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N2.1 | Tabla data/revision_mensajes.csv: por cada petición de la web, ¿la prueba mide lo pedido? (sí/parcial/no + captura) | data/revision_mensajes.csv, docs/capturas/revision/ | tests/test_revision_mensajes.py: ninguna petición de web sin fila; las «no/parcial» abren tarea | hecha |
| N2.2 | Msj 85/Q066: discos famosos de todos los estilos en la portada | tests/e2e/web.mjs | prueba X45: ≥ 60 % de los 12 primeros de la semana tienen fama ≥ corte | hecha |
| N2.3 | Msj 109: idioma sin parpadeo, márgenes, portadas lentas, filtros | tests/e2e/web.mjs | X15–X18 siguen en verde en 4 anchos (360, 412, 768, 1280) | hecha |
| N2.4 | Msj 122: cada pantalla revisada (Novedades, Lo mejor, Próximos, Mi música, ficha, artista) en móvil, escritorio e inglés | docs/capturas/revision/ | tests/test_capturas_revision.py: tests/e2e/revision.mjs guarda las 6×3 pantallas y el cambio respecto a la anterior en manifiesto.json | hecha |
| N2.5 | Msj 122: texto y divisiones confusos: lista de textos largos/ambiguos y su arreglo | site/i18n/*.json, site/styles.css | tests/test_textos_web.py: ningún texto de la web > 130 caracteres y sin jerga técnica en es y en (reglas en data/lenguaje.yaml) | hecha |
| N2.6 | Msj 123: Tidal: porcentaje de discos con enlace directo (hoy 1931 de 5245) y mejora con ID de Tidal si hay fuente abierta | scraper/enriquecer.py | comprobación enlace_directo (X50) con mínimos en config: % con enlace directo no baja; nota de búsqueda visible en el resto (X26) | hecha |
| N2.7 | Auditoría automática en cada validación (que `docs/auditoria-mensajes.md` no se quede desfasado) | scraper/pipeline.py | fase `auditoria` en el pipeline; tests/test_auditoria.py: el informe tiene todas las peticiones y la fase va después de validar; scripts/subir.sh lo regenera | hecha |

## N3

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N3.1 | Medir el tiempo de pintar el listado al cambiar filtro, semana o sección (CPU 4× más lenta, red 4G) | tests/e2e/rendimiento.mjs | prueba X54: cambiar de familia, fechas o sección con la CPU 4× más lenta tarda ≤ 800 ms | hecha |
| N3.2 | Medir el tiempo de la portada de la ficha con 4G (hoy 0,1–0,9 s desde servidor) | tests/e2e/rendimiento.mjs | prueba X55 (4G emulado: de 10,4 s a 0,3 s) y tests/test_fichas_trozos.py | hecha |

## N0

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N0.27 | Más reseñas agregadas (petición del 11-dic): buscar fuentes nuevas de reseñas con feed RSS permitido por robots.txt (PopMatters, Exclaim, Clash, DIY, Slant, God Is in the TV, Backseat Mafia, Ghost Cult, Metal Injection, Albumism, Treble, American Songwriter, Tiny Mix Tapes) y medir cuántos discos sin reseña cubren | data/fuentes.yaml | resenas_cobertura sube y solo_radar_max_pct baja; cada fuente nueva lee 20 o más entradas con patrón de título | en_curso |
| N0.28 | Reseñas A1+: hallar el artículo de Wikipedia de más discos (por Wikidata/MusicBrainz, no solo por la lista del año) y leer su tabla Album ratings (estudio docs/estado-del-arte/resenas.md) | scraper/criticas_wikipedia.py | discos con tabla de críticas antes y después (medido), sin discos inventados | hecha |
| N0.29 | Reseñas C2: lector genérico de JSON-LD schema.org Review y medir cuántas de las 80 fuentes lo traen | scraper/lectores.py | prueba con una página real guardada y número de fuentes que lo traen, anotado | hecha |
| N0.30 | Reseñas C3: búsqueda inversa (wp-json o ?s=) en las revistas conocidas para los 500 discos más famosos sin reseña, a ritmo cortés | scraper/resenas.py | reseñas nuevas encontradas sobre los 500 y respeto de robots.txt (prueba) | en_curso |
| N0.31 | Reseñas A3: medir CritiqueBrainz con 100 discos de muestra y decidir si se añade | scraper/resenas.py | cifra medida anotada en el estudio | hecha |
| N0.32 | Resto del backlog de mejoras por fase (data/mejoras.yaml, las que siguen «pendiente»: volcados de Discogs, ListenBrainz, Wikidata P444, trafilatura, lista de géneros de MusicBrainz y estilos de Discogs como alias, detección de idioma, validación de esquemas): medir de una en una y adoptar solo lo que supere la medida actual | data/mejoras.yaml | cada candidato con su medida en data/mejoras.yaml (hecha o descartada) | pendiente |

## N3

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N3.3 | Copiar a `site/img` las ~237 portadas que aún vienen de fuera | scraper/portadas.py | comprobación portadas_locales ≥ 99 % de los que tienen portada | en_curso |
| N3.4 | 262 discos sin portada: buscar en Deezer, iTunes y Cover Art Archive (solo fuentes ya permitidas) | scraper/portadas.py, datos:data/portadas_sin.json | sin_portada baja; los que quedan tienen causa apuntada | pendiente |
| N3.5 | Miniaturas WebP de 2 tamaños (160 y 600 px) en vez de JPEG original | scraper/portadas.py, site/js/ | peso medio de la portada del listado < 12 KB; prueba X22 sigue pasando | pendiente |
| N3.6 | Precargar la ficha al tocar/pasar sobre una tarjeta | site/app.js | prueba X56: al apoyar el dedo sobre un disco ya se pide su detalle | hecha |
| N3.7 | Lighthouse móvil ≥ 90 se mantiene | data/lighthouse.json | comprobación rendimiento_movil en verde | hecha |

## N4

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N4.1 | Campo `tipo` en los datos: solo álbum y álbum en directo (decisión del usuario, 7-dic; EP, single y recopilatorio no entran) | scraper/clasificar.py, scraper/web.py | comprobación tipo_presente ≥ 99 % de los discos | hecha |
| N4.2 | Discografía del artista: filtro por tipo (Todos, Álbumes, EP, Singles, Directos, Recopilatorios) | site/app.js, site/styles.css, site/i18n/*.json | prueba X31: cada tipo muestra solo ese tipo y el contador coincide | hecha |
| N4.3 | Discografía: orden por fecha, nota o popularidad | site/app.js, site/i18n/*.json | prueba X32: orden correcto en las 3 opciones, también con empates | hecha |
| N4.4 | Discografía: «ocultar singles» — NO APLICA: los datos de MusicBrainz solo traen Álbum y EP (no se piden singles) | scraper/artistas.py | comprobación de datos: ningún tipo «Single» en site/data/artistas; si algún día se piden singles, se añade el interruptor | hecha |
| N4.5 | Fila de discografía con portada, año, nº de reseñas y nota (como RYM y AOTY) | site/app.js, site/styles.css | prueba X34: cada fila tiene portada o marcador y año; sin desbordes a 360 px (reseñas y nota solo en los discos que tenemos) | hecha |
| N4.6 | Puesto del año en la ficha («#12 de 2026») calculado con nuestro ranking | scraper/web.py, site/app.js | prueba X35: el puesto de la ficha = posición en «Lo mejor» de ese año | hecha |
| N4.7 | Guardar el puesto de cada disco en cada lista anual (hoy sale alfabético) | scraper/lectores.py, scraper/web.py, site/data/listas/ | prueba X36: las listas salen en el orden del medio; test de datos: puesto 1..n sin huecos cuando la fuente lo da | hecha |
| N4.8 | Charts de «Lo mejor» filtrables por género y por semana además de año | site/app.js | prueba X37: filtro de género reduce la lista y todas las filas son de ese género | hecha |

## N5

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N5.1 | Pantalla Géneros: familias y subgéneros con nº de discos (sin textos inventados: solo los nuestros) | site/app.js, scraper/web.py, site/i18n/*.json | prueba X38: cada subgénero lista su nº real y al tocarlo filtra con ese mismo nº | hecha |
| N5.2 | Dirección propia `?genero=` y migas | site/app.js | prueba X39: recargar conserva el género; «Atrás» vuelve a Géneros | hecha |
| N5.3 | «Under the radar»: discos con ≥ 2 reseñas de medios especializados y poca fama | scraper/web.py, site/app.js | test de datos: criterio en data/config.yaml; prueba X40: la sección sale y tiene ≥ 5 discos | hecha |
| N5.4 | Español e inglés completos en todo lo nuevo | site/i18n/*.json | comprobaciones idiomas_completos y prueba en inglés sin texto en español | hecha |

## N6

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N6.1 | Ajuste «Mi servicio de escucha» (Spotify, Apple, Tidal, Deezer, YouTube, Bandcamp) guardado en el navegador | site/app.js, site/i18n/*.json | prueba X42: se guarda y se recuerda tras recargar | hecha |
| N6.2 | El botón principal de la ficha lleva a ese servicio; si no hay enlace directo, a la búsqueda de ese servicio con la nota | site/app.js | prueba X43: con 4 servicios distintos el primer botón cambia; sin servicio elegido, comportamiento actual | hecha |
| N6.3 | Mismo comportamiento en tarjetas y en canciones | site/app.js | prueba X44: los enlaces de canción respetan el servicio elegido | hecha |

## N7

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N7.1 | Pruebas inestables (X25, X26) más robustas en GitHub: esperas por estado, no por tiempo | tests/e2e/web.mjs | 10 ejecuciones seguidas en la Action sin fallo | hecha |
| N7.2 | Antes de cada push: pytest y pruebas locales obligatorias (hook propio), para no subir pruebas rotas | .claude/settings.json o scripts/subir.sh | tests/test_subir.py: scripts/subir.sh falla si pytest falla y no hace push | hecha |
| N7.3 | Cada mensaje nuevo del usuario crea su petición y sus tareas aquí (no solo en el chat) | CLAUDE.md, scraper/tareas.py | comprobación peticiones_registradas (P9) y tareas_con_valida | hecha |
| N7.4 | La carga larga se para sola a los 320 min para que se guarde la memoria de páginas (6-dic: cortada a 340 min sin guardar, se perdieron 5 h 40) | .github/workflows/semanal.yml | tests/test_workflow.py: el paso de la recogida usa timeout 320m y acepta el código 124; el límite del trabajo es mayor | hecha |

## N2

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N2.8 | Pruebas propias para R27 (portada agrupada por semanas, la más reciente arriba), R28 (contenido de la ficha: portada, sello, subgéneros, reseñas, enlaces) y R29 (5 meses por defecto y varios subgéneros a la vez), en lugar de enlazarlas por texto | tests/e2e/web.mjs | prueba X46/X47/X48 en navegador y la comprobación revision_mensajes sigue en verde | hecha |
| N2.9 | Prueba en navegador del orden ponderado de «Lo mejor» (un disco con 1 reseña no supera a uno con varias) | tests/e2e/web.mjs | prueba X49: en «Lo mejor» ningún disco con 1 reseña está por encima de uno con ≥ 3 y mejor nota ponderada | hecha |
| N2.10 | Cabecera con más aire entre filas (logo/buscador, familias, fechas, filtros activos) (mensaje 154, punto 1) | site/styles.css | prueba X52: huecos ≥ 8/4/6 px y logo→buscador ≥ 8 px con filtros activos; X2 sigue en verde | hecha |
| N2.11 | Sin destello azul al tocar un disco ni aro azul al abrir la ficha (mensaje 154, punto 2) | site/styles.css | prueba X51: tap-highlight transparente y sin outline en la ficha | hecha |

## N3

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N3.8 | Pasar al disco anterior/siguiente en la ficha al instante: detalle y portada grande de los vecinos ya preparados (mensaje 154, punto 3) | site/app.js | prueba X53: ≤ 600 ms hasta ver el nuevo disco con portada | hecha |

## N4

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N4.9 | Comparativa captura a captura de las 105 capturas (AllMusic 17, AOTY 34, RYM 54): qué función muestra, si la tenemos (sí/parcial/no) y la tarea que falta | data/comparativa_referencias.csv, tests/test_comparativa_referencias.py | test: una fila por cada captura de docs/referencias y cada 'no/parcial' apunta a una tarea existente | hecha |
| N4.10 | Flechas de semana anterior/siguiente en «Recientes» (como AllMusic) | site/app.js | prueba X57: las flechas cambian de semana y la siguiente se desactiva en la actual | hecha |
| N4.11 | «Destacados» con una regla única para todos los años (nota ponderada ≥ 7,5 o en ≥ 2 listas de fin de año; ≈ 14-15 % de los discos), en data/config.yaml → web.destacado; el filtro y la insignia ya existían | scraper/web.py, data/config.yaml, site/i18n/es.json, site/i18n/en.json, tests/test_destacado.py, tests/e2e/web.mjs | prueba web: el filtro reduce la lista y el contador coincide | hecha |
| N4.12 | Ficha de artista: país, años activos, miembros y estilos con datos de fuentes abiertas (sin copiar biografías) | scraper/artistas.py, site/app.js | comprobación: ≥ 60 % de artistas con país; prueba web: se ve en la ficha | hecha |
| N4.13 | Ficha de disco: duración total, formato y duración por tema con datos abiertos | scraper/enriquecer.py, site/app.js | comprobación: duración presente en ≥ 70 % de discos con temas | hecha |
| N4.14 | Mejores canciones del año y agregado de todas las listas anuales | scraper/web/, site/js/ | prueba web: agregado ordenado por nº de listas | pendiente |
| N4.15 | Ampliar la portada a pantalla completa al tocarla | site/app.js, site/styles.css | prueba web: tocar la portada la amplía y se cierra con la X | hecha |
| N4.16 | «Hace N años»: disco aniversario del día | scraper/web.py, site/app.js | prueba web: aparece un disco con la fecha correcta | hecha |
| N4.17 | Discografía: sección «aparece en» y orden por popularidad | site/app.js | prueba web: orden por popularidad cambia la lista | hecha |
| N4.18 | Etiquetas libres de los medios en la ficha (solo las ya recogidas) | site/app.js | prueba web: etiquetas visibles y filtran | hecha |
| N4.19 | Pestañas de año en las listas anuales (hecho 7-dic; «muy esperados» pasó a N4.23) | site/app.js | prueba web: cambiar de año cambia la lista | hecha |
| N4.23 | Pestaña «muy esperados» (próximos lanzamientos más esperados) junto a las listas anuales | site/app.js | prueba web: la pestaña muestra solo discos próximos y cambia la lista | hecha |
| N4.24 | Ficha de artista: resumen con último disco, mejor valorado, reseñas, discos en listas de fin de año y discografía desde (solo con lo que ya hay, sin tocar la recogida) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs | prueba web: la ficha de un artista con notas muestra el resumen con enlaces a sus discos y sin desborde en móvil | hecha |
| N4.25 | Ficha de artista: selector para ordenar sus discos (más recientes, mejor nota, destacados primero); y prueba de las acciones del usuario (estados del disco, seguir, compartir, calendario) y de que sobreviven a recargar | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs | pruebas web D1 y C6 | hecha |
| N4.26 | Mi música: exportar a un archivo e importar desde él (copia de seguridad de lo seguido y de los estados del disco, que hoy solo viven en este navegador) | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs | prueba web: exportar descarga un archivo con lo guardado, vaciar el navegador y importar lo recupera igual | hecha |
| N4.20 | Monograma (inicial y color por medio) en cada lista anual, sin descargar logos (los logos reales no se tienen) | site/app.js, site/styles.css | prueba web: cada lista muestra su logo sin romper la carga (≤ 2 KB por logo) | hecha |
| N4.21 | Cifras de la base en la portada (nº de discos, medios, listas) | site/app.js | prueba web: las cifras coinciden con discos.json | hecha |
| N4.22 | Marcar `con_puesto: true` en las fuentes de listas anuales que de verdad vienen ordenadas (Top 50, Forty Best, Roots Music Report…) tras comprobar el orden de su página, y relanzar solo esas fuentes | data/fuentes.yaml | tests/test_listas_puesto.py + comprobación: en cada fuente con_puesto los puestos son 1..n sin repetidos | hecha |

## N0

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N0.11 | Tras cargar 2025: quitar los 2 duplicados (Hayward x Dälek; WheelOfTime – Asymmetry con fechas 2025-11-12 y 2026-08-30) | scraper/consolidar.py | comprobación duplicados en verde | hecha |
| N0.12 | Tras cargar 2025: coherencia fuente/subgénero al 88,6 % (mínimo 90 %): revisar las reglas de las fuentes de country/metal con discos de otros géneros | data/fuentes.yaml, data/mapeo_etiquetas.csv | comprobación coherencia_fuentes ≥ 90 % | hecha |
| N0.13 | Tras cargar 2025: discos con reseña por mes por debajo del 50 % de su media (resenas_por_mes); decidir si es falta de fuentes en 2025 o fallo | data/config.yaml | resenas_por_mes: metal 2025 al 60-67 %; dic-2025 de indiepop y punk/garage con excepción documentada (N0.14) | hecha |

## N8

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N8.1 | Lista de todos los discos de un periodo (año, 30 días, «todo») con o sin género: hoy sale por fama, sin orden por fecha ni separación; debe salir ordenada por fecha y separada por mes (o día) | site/app.js, site/styles.css | prueba web: con periodo «Todo» y con un año, las fechas bajan sin saltos y hay cabeceras por mes; sin y con filtro de género | hecha |
| N8.2 | Revisión a fondo de TODA la web pantalla por pantalla (inicio, listas, filtros, fichas, géneros, mejores, próximos, mi música, buscador, inglés, móvil) y apuntar cada fallo como tarea; el resultado se guarda como dato y se comprueba cada semana | data/revision_web.csv, tests/e2e/web.mjs | data/revision_web.csv con una fila por pantalla (ok/fallo → tarea) y test que falla si una pantalla no tiene fila | hecha |

## N0

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N0.14 | Revisar la excepción de resenas_por_mes (indiepop y punk/garage de dic-2025) tras la próxima recogida semanal: quitarla si el mes supera el umbral | data/config.yaml | comprobación resenas_por_mes en verde sin excepciones | pendiente |

## N8

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N8.3 | Cabecera de mes con «De» en mayúscula («Diciembre De 2026») en las listas largas | site/styles.css, tests/e2e/web.mjs | prueba N8.1: ninguna cabecera de mes lleva « De » y todas empiezan por mayúscula | hecha |
| N8.4 | Pantalla de Géneros: quitar los botones de periodo (Recientes/Semana/30 días/Año/Todas) y no marcar «Novedades» como activa, porque no tienen efecto ahí | site/app.js | prueba web: en la pantalla de géneros no hay botones de periodo y la pestaña activa es la de Géneros | hecha |
| N8.5 | Detalle de disco: cada disco nuevo empieza arriba (no hereda el scroll del anterior) y al volver a la lista se ve el último disco visto, no el primero | site/app.js, tests/e2e/web.mjs | prueba web N8.5: tras pasar por 3 discos con scroll el detalle está arriba y al cerrar la tarjeta del último disco está a la vista | hecha |

## N9

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N9.1 | Análisis UX y de diseño pantalla por pantalla: la primera versión (12-dic) fue INCOMPLETA (no se abrieron las 105 capturas del usuario ni las webs online, guías solo por resumen de búsqueda, no cubría estilos ni parámetros, faltaban partes de nuestra web). Se rehace con N9.14-N9.16 | docs/web.md, tests/test_analisis_ux.py | docs/web.md con una sección por pantalla que cite lo visto en cada captura del usuario y de cada web, estilos y parámetros medidos, guías leídas enteras y una tarea por hueco; tests/test_analisis_ux.py | en_curso |
| N9.2 | Títulos de tarjeta a 2 líneas (hoy se cortan en una: «A Great Big Holiday J…») en Novedades, Lo mejor y Artista | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | X58: un título largo se ve en 2 líneas y un título corto no cambia la altura de la fila (móvil y escritorio) | hecha |
| N9.7 | Tamaño táctil: área de toque ≥ 44 px en «Ver todo», pie, casillas y enlaces de ficha y artista, sin cambiar su aspecto (WCAG 2.5.8) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | X63: 0 controles visibles < 24 px en Novedades, Lo mejor, Filtros y ficha; «Ver todo», pie y casillas ≥ 44 px de alto | hecha |
| N9.3 | Pestañas de familia: indicio de que se desliza, pestaña activa siempre visible y «Géneros» alcanzable en móvil | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X59: a 412 px, tras deslizar #familias a la derecha «Géneros» está en pantalla y la pestaña activa es visible | hecha |
| N9.4 | Búsqueda: sin chips de fechas ni «Reciente» marcado al buscar, y estado vacío con salida (botón Quitar filtros dentro, qué se buscó, parecidos) | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X60: con q no hay chips de fechas marcados; una búsqueda sin resultados muestra en #contenido un botón que restablece y devuelve discos | hecha |
| N9.5 | Mi música vacío: botón «Ver novedades» y sin controles que no sirven | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X61: en ?milista=1 vacío hay un botón dentro de #contenido que lleva a Novedades | hecha |
| N9.6 | Ficha: sin reseñas sección compacta en vez de título grande, aire tras la descripción del subgénero y control anterior/siguiente con un solo borde | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X62: ficha sin reseñas con sección compacta (≤ 14 px), ≥ 16 px de aire tras la descripción y anterior/siguiente sin círculo | hecha |
| N9.8 | Filtros: una sola sección «Fechas» (chips, y plegados «Elegir mes» y Desde/Hasta) y sin hueco vacío en «Año y mes» | site/index.html, tests/e2e/web.mjs, data/requisitos.yaml | X64: el panel tiene una sola cabecera de fechas y ninguna sección plegada deja más de 8 px de hueco | hecha |
| N9.9 | Calendario de Próximos: número del día legible sobre la portada (pastilla con fondo, contraste ≥ 4,5) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | X65: cada celda con portada tiene el número con fondo opaco ≥ 80 % y contraste ≥ 4,5 | hecha |
| N9.10 | Géneros: fila de saltos entre familias y barra inferior sin destino activo | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X66: tocar una familia desplaza hasta su bloque; ningún destino de la barra inferior activo en Géneros | hecha |
| N9.11 | Artista: estadísticas sin duplicados (Mejor valorado solo si es otro disco) y cifras etiquetadas («En nuestra base» / «Discografía conocida») | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X67: no hay dos estadísticas que apunten al mismo disco y las dos cifras llevan etiqueta distinta | hecha |
| N9.14 | Revisar una a una las 105 capturas del usuario (docs/referencias: AllMusic 17, AOTY 34, RYM 54) y las capturas de Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard y ListenBrainz: por cada una, qué pantalla es, funciones, estilo (tipografía, color, tamaños, espacios) y parámetros, y la pantalla nuestra equivalente | docs/web.md, tests/test_analisis_ux.py | en docs/web.md hay una fila por cada una de las 105 capturas (lo comprueba tests/test_analisis_ux.py contra data/comparativa_referencias.csv) y una ficha por web de referencia | en_curso |
| N9.15 | Capturar y medir TODAS las partes de nuestra web (sugerencias del buscador, vistas lista y tabla, ficha completa con reseñas y parecidos, discografía del artista, Mi música con discos, leyenda, pie, oscuro, inglés, página de sello, suscripción) con estilos medidos (tipografía, colores, tamaños, espacios) | tests/e2e/capturas_n9.cjs, tests/test_analisis_ux.py | cada parte de la web tiene captura y medidas en docs/web.md; el script las regenera | en_curso |
| N9.16 | Leer ENTERAS las guías citadas (NN/g, Baymard, W3C WCAG 2.2 y APG, Apple HIG, Material 3) y extraer reglas concretas con su enlace; quitar o marcar lo no leído | docs/web.md, tests/test_analisis_ux.py | cada guía citada tiene la regla copiada en sus palabras y la fecha en que se leyó; ninguna cita sin leer | en_curso |
| N9.17 | Ampliar el análisis con lo de N9.14-N9.16 (por pantalla, empezando por la ficha de disco: funciones, estilos, parámetros), reabrir o confirmar cada cambio ya hecho (N9.2-N9.11), definir las tareas nuevas y ENSEÑAR el análisis al usuario antes de implementar más | docs/web.md, tests/test_analisis_ux.py | análisis entregado al usuario; cada cambio N9.2-N9.11 marcado como confirmado o rehecho con su razón | en_curso |
| N9.12 | Escritorio: los 4 destinos en la misma fila que la marca y el buscador (hoy dos barras apiladas, 48 px más) | site/index.html, tests/e2e/web.mjs, data/requisitos.yaml | X68: a 1280 px la cabecera mide ≤ 80 px y siguen los 4 destinos | hecha |
| N9.13 | Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información | docs/web.md, nuevo:docs/capturas/n9/ | Controles < 24 px = 0, títulos en 2 líneas y capturas en docs/capturas/n9/ (despues-*) | pendiente |
| N9.33 | Artista: botones «Compartir» y «Avisar de un error» (decisiones 18 y 19 de docs/web.md §F) | site/js/, tests/e2e/web.mjs, data/requisitos.yaml | prueba X77: la página del artista tiene Compartir y el enlace a github.com/…/issues/new con el nombre | hecha |
| N9.34 | Artista: todos los controles táctiles de la página ≥ 24 px (WCAG 2.5.8); medidos 6 menores (enlaces del pie 15 px, chips «ver ficha» 22 px) | site/styles.css, site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X78: ningún control de la página del artista mide menos de 24 px | hecha |
| N9.35 | Artista: seguidores en Deezer en la cabecera (dato que ya guardamos en fama_artistas.json; antes descartado por «no hay datos») | scraper/web/, site/js/, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X80 con datos sintéticos en local y en GitHub; los datos reales de seguidores llegan con la próxima carga | hecha |
| N9.36 | Artista: botón que carga el reproductor de Deezer con sus canciones más populares (antes descartado) | scraper/web/, site/js/, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X81 con datos sintéticos en local y en GitHub; los datos reales de seguidores llegan con la próxima carga | hecha |
| N9.37 | Artista: buscador por título dentro de la discografía cuando hay más de 12 discos (antes descartado) | scraper/web/, site/js/, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X82 con datos sintéticos en local y en GitHub; los datos reales de seguidores llegan con la próxima carga | hecha |
| N9.38 | Artista: singles de MusicBrainz en la discografía con su propio filtro (antes descartado: «ocultar singles»); «Todos» los deja fuera | data/config.yaml, scraper/artistas.py, site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | retirada: sin singles en la configuración ni en la web | hecha |
| N9.39 | Artista: foto del artista de Deezer (https://api.deezer.com/artist/<id>/image, sin guardar nada) con enlace a su página de Deezer como crédito | site/js/, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X84: la cabecera del artista con id de Deezer carga una imagen, con texto alternativo y enlace al artista en Deezer; sin ella la cabecera no cambia | hecha |
| N9.40 | Artista: biografía (Wikipedia) y «Appears on»/colaboraciones: medir antes si hay un camino fiable | docs/web.md | medida apuntada: cobertura de Wikipedia por MusicBrainz→Wikidata (no por nombre) y coste de pedir «Appears on» a MusicBrainz; si sirve, tarea nueva; si no, se cierra con el motivo | en_curso |
| N9.41 | Ficha publicada: letra pequeña y nombres de medio partidos letra a letra (visto en captura real de la web publicada, 13-dic); tamaños según las referencias; revisar Tidal | site/styles.css, site/js/, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X85 (letra ≥ 13 px en toda la ficha, datos 16, botones 15, reseñas 15, medios sin partir) y capturas de la ficha publicada antes y después | hecha |
| N9.42 | Artista: abrir la página de verdad (móvil y escritorio, datos reales), medir letra, espacios y desbordes y corregir lo que salga; comparar con las capturas de AllMusic, AOTY, RYM y NMT lado a lado | site/styles.css, site/js/, tests/e2e/web.mjs, docs/web.md | prueba web: letra mínima y sin textos partidos en la página del artista; capturas antes/después guardadas | hecha |
| N9.43 | Comprobación para el usuario: cada cambio que se dice hecho tiene en docs/verificacion.md qué abrir, qué ver, la prueba que lo comprueba y si ya está publicado en main y en la web (comprobado contra la web en vivo, no contra mi rama) | scraper/verificacion.py, docs/verificacion.md, tests/test_verificacion.py | tests/test_verificacion.py: cada cambio de data/verificacion.yaml tiene su marca en site/ y su tarea existe; python -m scraper.verificacion lo comprueba contra la web en vivo | en_curso |
| N9.44 | Huecos de ficha y artista frente a las referencias (docs/web.md §G): comparar lado a lado con capturas, revisar escritorio de la ficha y cerrar cada hueco | docs/web.md | cada fila de §G tiene tarea y estado; capturas nuestras junto a las de referencia | en_curso |
| N9.45 | Ficha: decidir pestañas o acordeones (AOTY, AllMusic, RYM) midiendo el alto de la ficha en móvil con la letra nueva | docs/web.md | alto medido de la ficha a 412 px y decisión con motivo; si se adopta, prueba web | hecha |
| N9.46 | Recargar una ficha o un artista enseñaba antes el listado inicial (precargado) hasta que llegaban los datos: medido con red lenta, 12 s con el listado inicial y luego el artista; ahora «Cargando…». Revisar además la navegación (atrás, cerrar ficha) | site/index.html, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X87; capturas de la línea de tiempo de la recarga con red lenta antes y después | hecha |
| N9.47 | Tarjetas del listado: insignia pequeña para los discos «destacados» (como «Editors' Choice» de AllMusic; 1.588 de 13.013) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba web: las tarjetas de discos destacados llevan la marca con texto accesible y las demás no; capturas del listado antes/después | hecha |
| N9.48 | Listado principal: abrirlo de verdad (móvil y escritorio, datos reales, vistas tarjetas, lista y tabla), medir letra, espacios, contraste y desbordes, y corregir lo que salga (lo que faltó en ficha y artista) | site/styles.css, site/app.js, tests/e2e/web.mjs | prueba web de letra mínima y textos partidos en el listado; capturas antes y después | hecha |
| N9.49 | Auditoría visual de TODAS las pantallas (móvil y escritorio, claro y oscuro) con datos reales: letra, palabras partidas, controles pequeños, contraste, foco de teclado, nombres accesibles; resultado por pantalla en docs/web.md | tests/e2e/auditoria_visual.cjs, docs/web.md | auditoria.json con las 15 pantallas × 4 modos y un documento con los defectos y su tarea; sin implementar hasta que el análisis esté completo (petición del usuario, mensaje 254) | hecha |
| N9.50 | Letra mínima 13 px en todas las pantallas (barra inferior, chips de periodo, r-meta, «N reseñas», tipo en el buscador, contador de la barra, pie, descripciones y h4 de Géneros), medida en la revisión visual | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en Novedades, Lo mejor, Próximos, Mi música, Buscador y Géneros ningún texto visible baja de 13 px a 412 px | hecha |
| N9.51 | Controles ≥ 24 px de alto (botón de la tabla abre-ficha 22 px; en la ficha enlace-filtro 20-23 px, select 19 px y un enlace de 23 px) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en tabla y ficha ningún control visible mide menos de 24 px de alto (móvil y escritorio) | hecha |
| N9.52 | Foco de teclado visible en enlace-filtro y abre-ficha (hoy solo cambia el color) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: al enfocar con Tab un enlace-filtro y un abre-ficha tienen outline visible de al menos 2 px | hecha |
| N9.23 | Convertir en DECISIÓN cada idea de las 120 capturas (columna «Lo nuestro» de docs/web.md): por pantalla y empezando por la ficha de disco, marcar «ya lo tenemos», «adoptar», «descartar» (con el motivo) o «a comprobar»; hoy las ideas están anotadas pero sin decidir | docs/web.md, tests/test_analisis_ux.py | tests/test_analisis_ux.py: cada fila de docs/web.md con idea tiene una decisión en docs/web.md (o una pantalla agrupa varias con motivo) | en_curso |
| N9.53 | Análisis completo, elemento a elemento, de CADA pantalla frente a lo que aplique de AllMusic, AOTY, RYM, New Music Tracker y estándares: listado primero, luego ficha, artista y el resto; cada hueco con decisión, tarea y validación (mensajes 256 y 257) | docs/web.md, tests/test_analisis_ux.py, data/tareas.yaml | docs/web.md con cada elemento y su decisión; cada «→ Nxx» existe en tareas.yaml | en_curso |
| N9.54 | Listado: orden «Más escuchados» (campo fama) y «Artista A–Z» en el selector de orden | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: con orden Más escuchados el primer disco tiene la fama máxima del conjunto; con A–Z los artistas salen ordenados | hecha |
| N9.55 | Medir si un filtro por medio que reseñó el disco (como AOTY por crítico) sirve: nº de medios y discos por medio | docs/analisis-ux-tres-niveles.md | cifra real en el documento y decisión (adoptar solo si ≥ 10 medios con ≥ 200 discos cada uno) | hecha |
| N9.56 | Listado orden «Más recientes»: lo ya publicado primero y los anunciados (fecha futura) aparte, no arriba de la tabla/lista | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: con orden Más recientes el primer disco no tiene fecha futura; los anunciados salen en Próximos | hecha |
| N9.57 | Tarjeta y lista: la línea de género no se corta con «…» (género en su línea, hasta 2 líneas) y el nº de reseñas se ve también cuando hay nota | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: a 412 px y 1280 px ningún .t-meta tiene texto cortado por ellipsis (scrollWidth ≤ clientWidth) y una tarjeta con nota muestra «N reseñas» | hecha |
| N9.58 | «Destacados» como botón visible junto a los periodos (como «Editors' Choice» de AllMusic), no solo dentro del panel de Filtros | site/app.js, site/index.html, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: el botón existe fuera del panel, aria-pressed cambia y el listado queda con solo destacados | hecha |
| N9.59 | Tabla en móvil: el título del disco visible entero (hoy queda cortado a la derecha a 412 px): artista bajo el título o columnas secundarias ocultas | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: a 412 px la columna Disco está entera dentro de la pantalla sin desplazar horizontalmente | hecha |
| N9.60 | Etiquetas de periodo iguales en la barra y en el panel (Semana/Esta semana, Año/Este año) | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs | prueba X: cada chip de la barra tiene el mismo texto que su equivalente en el panel | hecha |
| N9.61 | Error de carga de datos: mensaje claro (sin número técnico) y botón «Reintentar» | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: con data/inicio.json bloqueado aparece el mensaje y el botón; al quitar el bloqueo y pulsar, carga el listado | hecha |
| N9.62 | Listado: filtro por medio que reseñó el disco (12 medios con ≥ 200 discos: Angry Metal Guy, Americana Highways, Americana UK, Distorted Sound…), como el filtro por crítico de AOTY | scraper/web/, site/js/, site/index.html, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: el índice de inicio lleva el medio de cada reseña, el filtro del panel deja solo discos reseñados por ese medio y el peso comprimido del índice sube menos de 60 KB | hecha |
| N9.69 | Ficha: «hace 1 meses» → singular correcto (hace 1 mes, hace 1 año) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X97 de web.mjs (docs/web.md) | hecha |
| N9.63 | Ficha: «Escuchar» y «Comprar» antes de «Qué dice la crítica» (como AllMusic y AOTY); antes quedaban a unas 3,8 pantallas | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X96 de web.mjs (docs/web.md) | hecha |
| N9.64 | Ficha: títulos de sección al mismo nivel (aria-level 2) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | hecha |
| N9.65 | Ficha: listas de fin de año plegadas (5 + «Ver las N listas») | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X98 de web.mjs (docs/web.md) | hecha |
| N9.66 | Ficha: separación antes de «Qué dice la crítica» | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | hecha |
| N9.67 | Ficha: selector «Mi servicio de escucha» con estilo (40 px, esquinas redondeadas) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | hecha |
| N9.68 | Ficha: aviso de fecha «una sola prueba» → «confirmada por una sola fuente» | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | hecha |
| N9.24 | Medir contraste (WCAG 1.4.3 y 1.4.11) y foco de teclado visible (2.4.7, 2.4.11) en las 12 pantallas medidas, claro y oscuro | tests/e2e/capturas_n9b.cjs, docs/web.md | docs/web.md trae por pantalla el nº de pares de color bajo 4,5:1 (texto) y 3:1 (controles) y si el foco se ve; el script lo regenera | en_curso |
| N9.18 | Tabla en móvil: la columna del sello queda de 1 carácter y el texto se parte letra a letra; cabecera cortada (medido en docs/web.md) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: a 412 px ninguna celda de la tabla se parte por letras y la página no desborda | hecha |
| N9.19 | Ficha, «Parecidos»: la fecha se parte en 2 líneas en unas filas y en otras no | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: la fecha de cada fila de «Parecidos» ocupa una sola línea a 412 px | hecha |
| N9.20 | Artista: filtro de la discografía por tipo (álbum, EP, directo…) y contador, como New Music Tracker | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en la página de artista el filtro de tipo cambia los discos mostrados y el contador | hecha |
| N9.21 | Ficha: desglose de reseñas positivas, mixtas y negativas con barra (como Metacritic) | site/app.js | prueba web: ficha: barra de reseñas y filtro de reseñas (ya en web.mjs) | hecha |
| N9.22 | Teclado (APG): Escape cierra ficha y leyenda, el foco vuelve al elemento que las abrió, las pestañas responden a las flechas | tests/e2e/web.mjs, site/app.js | prueba X: tras abrir y cerrar con Escape, document.activeElement es el botón de origen; las flechas cambian de pestaña | hecha |
| N9.25 | Ficha: bloque de datos etiqueta→valor (tipo, fecha, sello, duración, puesto del año) como AllMusic, RYM y New Music Tracker, en lugar de línea de texto + avisos sueltos | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: la ficha tiene una tabla con las filas Tipo, Fecha, Sello, Duración (si hay canciones) y Puesto (si existe) y no desborda a 412 px | hecha |
| N9.26 | Ficha: botones de escucha y compra de igual altura (≥ 44 px) y con monograma de color por servicio (sin logos de marca) | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en la ficha todos los botones de escucha/compra miden ≥ 44 px de alto a 412 px, tienen monograma y no desbordan | hecha |
| N9.27 | Ficha: botón «Avisar de un error» que abre una incidencia de GitHub con el disco y la fuente ya escritos (sin secretos, sin coste) | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: el botón existe y su enlace apunta a github.com/estebancobo-dot/novedades-discos/issues/new con el título y el id del disco | hecha |
| N9.28 | Ficha: antigüedad relativa en cada reseña («hace 4 d») junto a la fecha | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: reseñas con fecha muestran «hace N» y la fecha completa sigue disponible | hecha |
| N9.29 | Ficha: canción más popular marcada en la lista de pistas (dato de popularidad por pista de la API de Deezer que ya usamos, sin peticiones extra si viene en la respuesta) | scraper/, site/js/, tests/e2e/web.mjs, data/requisitos.yaml | comprobar primero con la API real que cada pista trae su popularidad; si sí: prueba X con la etiqueta en 1 pista y test de scraper; si no, se cierra con el motivo | hecha |
| N9.30 | Ficha: nota de usuarios (Discogs y/o MusicBrainz, APIs gratuitas con las claves que ya tenemos) con «según N valoraciones», aparte de la de críticos | scraper/, site/js/, tests/e2e/web.mjs, data/requisitos.yaml | comprobar primero qué porcentaje de discos tiene nota de usuarios en esas APIs (medida real); si es útil (≥ 20 %): test de scraper y prueba X; si no, se cierra con el motivo | en_curso |
| N9.31 | Ficha: artistas parecidos (ListenBrainz, API gratuita que ya usamos para fama), con su fuente | scraper/, site/js/, tests/e2e/web.mjs, data/requisitos.yaml | comprobar primero la cobertura y el límite de uso del servicio; si sirve: test de scraper y prueba X; si no, cierre con motivo | en_curso |
| N9.32 | Ficha: marca «solo edición impresa» en reseñas cuando la fuente (AnyDecentMusic) la indica | scraper/, site/js/, tests/e2e/web.mjs, data/requisitos.yaml | comprobar que el lector ya recibe ese texto de la fuente; si sí: test y prueba X; si no, cierre con motivo | en_curso |

## N0

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N0.15 | Portadas nuevas de Cover Art Archive no se guardaban en datos (git add sin -f: 148 con 404 en la web); arreglado y relanzar recogida | scraper/pipeline.py, tests/test_git_guardar_ignorados.py | tests/test_git_guardar_ignorados.py y la prueba X22 de web.mjs (portadas propias cargan) en verde en GitHub | hecha |
| N0.16 | Descubrir discos por etiqueta en MusicBrainz (tag:synthwave, retrowave, outrun, darksynth… por año) y compararlos con lo que tenemos: en 2025 MusicBrainz tiene 172 álbumes etiquetados synthwave y la web 80; ampliar sin saltarse límites (1 consulta/s) | scraper/radar.py, data/config.yaml | comprobación cobertura_synthwave: ≥ 80 % de los álbumes con etiqueta synthwave de MusicBrainz del año están en la web (o motivo apuntado) | hecha |
| N0.17 | Enlaces de Tidal: comprobar en el móvil del usuario qué pasa al tocarlo (la búsqueda tidal.com/search?q= es la canónica pero no se pudo abrir desde el servidor) y, si falla, usar el enlace de álbum de la API pública de Tidal o ocultar el botón sin enlace directo | site/app.js | prueba web: el enlace de Tidal de la ficha es una dirección que la propia Tidal documenta; y confirmación del usuario en su dispositivo | hecha |
| N0.18 | Matriz de casos de clasificación de géneros y subgéneros (lógica de negocio, funcional, nominal, borde, esquina y error): etiqueta vacía, ambigua, en otro idioma, varias familias a la vez, ciclos de Wikidata, alias duplicado entre subgéneros, subgénero sin ningún disco, disco sin etiquetas | tests/test_clasificacion_casos.py, data/taxonomia.yaml | tests/test_clasificacion_casos.py en verde y cada caso con su disco de ejemplo | hecha |
| N0.24 | Tras la carga corta del 8-dic la validación de datos da 3 fallos nuevos: discos con reseña 46,1 % (mínimo 50 %: el relleno añadió ~650 discos casi sin reseñas), enlace directo de Tidal 31,7 % (mínimo 35 %: se quitaron enlaces muertos) y Apple 41,7 % (mínimo 45 %); revisar si son discos sin reseña que sobran o falta leer fuentes, y si los umbrales de Tidal/Apple eran fijados con enlaces muertos | data/config.yaml, data/fuentes.yaml | validar.json sin esos 3 fallos, o umbral cambiado con la medida apuntada en docs/arquitectura.md | pendiente |
| N0.25 | Errores reales de las cargas largas (registros del 8 y 10-dic, no solo «success»): (1) 18 lotes de ListenBrainz cortados (Errno 104) sin reintento, ~1.800 artistas sin fama/popularidad; (2) whiskeyriff (antes 52 items), glide y blabbermouth devuelven 0 con la web respondiendo 200; (3) pastemagazine con desafío Cloudflare (no se salta) y heavyharmonies prohibido por robots; (4) el paso «Validación automática» termina con exit 1 y marca error en la ejecución aunque el trabajo siga; (5) en la reanudación diaria falla la previa de index.html (3 comprobaciones web) | scraper/artistas.py, scraper/lectores.py, .github/workflows/semanal.yml | tests/test_listenbrainz_reintentos.py; fuentes vacías con causa en detalle (HTTP y bytes); próxima carga sin lotes perdidos y sin comprobaciones web en rojo por la previa | en_curso |
| N0.26 | Clasificación: la muestra ampliada (93 con respuesta) da 84,9 % de acierto (mínimo 85 %). Dos causas: (1) pop, K-pop y EDM entran en synthdark, rock o blues por etiquetas como «electropop» o «synth-pop» aunque sus otras etiquetas digan k-pop, edm o r&b; (2) nombres de grupos parecidos usados como etiqueta añaden subgéneros que no son del disco (AFI, Dead or Alive). Arreglar sin crear subgéneros y sin bajar la precisión de la muestra anterior | scraper/clasificar.py, datos:data/mapeo_etiquetas.csv, data/taxonomia.yaml | comprobación muestra_de_referencia ≥ 85 % con los 24 discos nuevos y los 14 errores de hoy arreglados o con su motivo | en_curso |
| N0.19 | Completar la auditoría de la carga (docs/arquitectura.md): buscar de forma sistemática fuentes de reseñas y calendarios por género (generales, especializadas, agregadores, APIs) y medir la precisión de cada fase con una muestra revisada | docs/arquitectura.md, data/fuentes.yaml | docs/arquitectura.md con una tabla por género y su resultado medido; cada fuente nueva probada con scraper.probar | pendiente |
| N0.20 | Una implementación más de la fase recoger (no se rehace la app): leer cada día los lanzamientos del mundo (ListenBrainz fresh-releases, gratis) y medir cada semana cuántos álbumes de nuestros géneros están en la web; descubrir con las etiquetas del disco y del artista los que faltan | scraper/radar.py, data/fuentes.yaml, data/config.yaml | comprobación cobertura_universo: ≥ 80 % de los álbumes con etiqueta de nuestros géneros de las últimas 4 semanas están en la web o descartados con motivo | en_curso |
| N0.21 | Evaluar con medidas las alternativas gratuitas de docs/arquitectura.md, empezando por tres: volcado de MusicBrainz como universo, embeddings (all-MiniLM-L6-v2) para las etiquetas y rapidfuzz para duplicados; adoptar solo las que mejoren la medida | docs/arquitectura.md, requirements.txt, scraper/mapear.py | tabla con medida antes/después de cada alternativa en docs/arquitectura.md; test que falla si baja la precisión de la regla adoptada | hecha |
| N0.22 | Gestión del proyecto: dependencias, bloqueos y pasos de bajo nivel por tarea; «siguiente tarea» automática; índice de docs | scraper/tareas.py, data/tareas.yaml, docs/README.md, CLAUDE.md | tests/test_tareas.py (dependencias existen, sin ciclos, orden respeta dependencias) y python -m scraper.tareas --siguiente | hecha |
| N0.23 | Mejoras por fase: medir uno a uno los candidatos gratuitos de docs/arquitectura.md (volcado MusicBrainz, modelos de audio, NLI, sentimiento, TheAudioDB/fanart.tv) y adoptar solo lo que supere la medida actual | data/mejoras.yaml, scraper/mejoras.py, docs/arquitectura.md, docs/arquitectura.md, scraper/enriquecer.py | cada candidato con cifra frente a la medida base en docs/arquitectura.md; test del que se adopte | hecha |

## N9

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N9.88 | Artista, solo web: aplicar las tareas A1–A16 de docs/web.md «Detalle de artista: análisis completo» (el foco cae en BODY al filtrar; artista inexistente muestra el mensaje de filtros; nombre duplicado y sin h1; discos nuestros dos veces; Bandcamp existe y no se muestra; contraste a confirmar con axe). Las B1–B5 dependen de datos o generador | site/js/, site/styles.css, tests/e2e/web.mjs | requisitos nuevos en data/requisitos.yaml (fase W19) con medida antes/después en móvil y escritorio y marcas en data/verificacion.yaml | en_curso |
| N9.89 | Web (línea A): cerrar N9.12, N9.22, N9.62 (ya en código, pruebas X120–X122) con Pruebas en verde y comprobación en la web publicada; N9.13/N9.24/N9.48/N9.49 sin escribir documentos nuevos (resultados en docs/web.md o en data/*.json); subir la versión de caché de sw.js cuando cambie index.html | site/sw.js, tests/e2e/capturas_n9b.cjs, data/verificacion.yaml | python -m scraper.verificacion con las marcas de N9.12/22/62 en verde en la web publicada; JSON de contraste y foco por pantalla en data/ | pendiente |
| N9.90 | Decisiones del usuario (no actuar sin su respuesta): contacto en el User-Agent (MusicBrainz, ListenBrainz y Wikimedia lo piden); clave de producción de TheAudioDB (la «123» de prueba); API de Wikipedia frente a leer sus páginas (robots) | data/config.yaml | respuesta del usuario registrada en data/respuestas.yaml | en_curso |
| N9.92 | Artistas sin ficha: el 26,3 % de los discos (3.426 de 13.013) no tienen artista de MusicBrainz porque su disco no se encontró, aunque el artista sí se conoce por otro disco (Pretenders: «Outlaw» no sale, «Alone» sí). Ya vinculados por nombre único desde los discos que sí se encontraron (994 recuperables medidos); falta una carga real y, después, atacar los 2.400 restantes (búsqueda por artista, volcado MusicBrainz N9.85) | scraper/musicbrainz.py, scraper/enriquecer.py, tests/test_artistas_conocidos.py | tras la próxima carga, discos sin mbid_artistas ≤ 18 % (hoy 26,3 %) y la web publicada muestra origen y discografía de Pretenders; comprobación en validar del % de discos sin artista | en_curso |
| N9.94 | Fluidez de la web (parpadeo en recarga y navegación, portadas tardías al hacer scroll): causas medidas en docs/web.md §N9.91. La previa publicada de index.html está rota (portadas y precarga con src="dz:<id>", viene de scraper.web --previa leyendo discos.json compactado): arreglarla baja el LCP de 2,74 a 0,58 s en 4G; pantallas rehechas con innerHTML (151 imágenes nuevas al volver con «Atrás»); loading=lazy pide todas las portadas por las que pasas (83–87 % acaban fuera de pantalla). Tareas F1–F9 de §N9.91: previa válida y su prueba en la web publicada, medida de fluidez por fotogramas en CI, primera pantalla ligera, DOM estable entre pantallas, portada de la ficha igual a la del listado, cargador de portadas con IntersectionObserver y webp de 350 px, View Transitions, SWR del shell | scraper/web.py, site/app.js, site/styles.css, site/sw.js, tests/e2e/web.mjs | medida por fotogramas automática (sin destellos A→B→A, sin imágenes recreadas, portadas visibles pintadas a los 250 ms) en CI y repetida en la web publicada; LCP en 4G ≤ 1 s medido | hecha |
| N9.81-A1 | Sacar data/cache/http y data/cache/lecturas de git (git rm --cached en datos; git_guardar sin -f para esas rutas) y guardar la caché de Actions como un solo fichero tar.zst por ejecución. Estado (N9.84): implementado; falta confirmarlo en una carga real. | scraper/pipeline.py, scraper/validar.py, data/config.yaml, .github/workflows/semanal.yml, tests/test_persistencia.py, tests/test_workflow.py | Prueba: git ls-files data/cache/http vacío en datos; paso del workflow que consulta la API actions/caches?key= y falla si no se guardó; validar: cache_fuera_de_git (P13). | en_curso |
| N9.81-A2 | Caché HTTP con fecha interna: la caducidad sale de la fecha escrita dentro del registro y no del mtime del fichero; opcional un SQLite por servicio. Estado (N9.84): implementada la fecha interna en Navegador._vigente; SQLite no. | scraper/http.py, tests/test_persistencia.py, tests/test_http.py | Prueba: un fichero con mtime nuevo y fecha interna vieja se vuelve a pedir; medir % de aciertos de caché en la siguiente carga. | en_curso |
| N9.81-A3 | Manejador de TERM + punto de control: al recibir TERM cada fase vacía sus cachés, pipeline sube un commit de punto de control (musicbrainz.json, etiquetas_extra.json) y marca la fase en_curso; subida periódica cada ~30 min. Estado: hecho salvo registrar vaciadores en recoger/musicbrainz. | scraper/punto_control.py, scraper/pipeline.py, scraper/musicbrainz.py, scraper/enriquecer.py, scraper/recoger.py, data/config.yaml, tests/test_persistencia.py | Prueba con SIGTERM a un proceso de prueba; en la siguiente completa, parar a los 20 min y comprobar que la reanudación no repite las consultas. | en_curso |
| N9.81-A4 | Estado verdadero: estado en_curso en git al empezar cada fase; --fases/--desde/--solo/--fechas no pisan una ejecución pendiente (data/estado_pipeline_manual.json); salida 75 y estado parcial por tiempo; el workflow lo muestra como aviso. timeout --preserve-status. Estado: hecho. | scraper/pipeline.py, .github/workflows/semanal.yml, tests/test_persistencia.py, tests/test_workflow.py, data/config.yaml | Pruebas de pipeline: parcial -> diaria reanuda; manual no pisa; test_workflow.py: el paso distingue 0/75/otro. | en_curso |
| N9.81-B-R1 | Menciones emparejadas con textos normalizados una vez e índice por palabra (antes O(M·N), 10-15 min de cálculo sin llamadas; medido 0,1 s). | scraper/recoger.py, tests/test_menciones_rapidas.py | tests/test_menciones_rapidas.py: mismas parejas que la función antigua en muestra; recoger completa baja >= 10 min. | en_curso |
| N9.81-B-R2 | _escribir de recoger y la escritura de enriquecer usan guardar_json (atómico) para que un SIGTERM no deje candidatos.json truncado (G4, 52 MB). | scraper/recoger.py, scraper/enriquecer.py, tests/test_menciones_rapidas.py, tests/test_http.py | Prueba que corta la escritura y comprueba que queda el fichero anterior (test_escribir_es_atomico, test_guardar_json_es_atomico). | en_curso |
| N9.81-B-R3 | Reintentos de «no encontrado» de MusicBrainz escalonados: caducidad = dias + hash(clave) % dias, para evitar la oleada de ~7.000 búsquedas en una semana (2-4 h). | scraper/util.py, scraper/musicbrainz.py, scraper/recoger.py, data/config.yaml, tests/test_escalonado_y_contadores.py | Simulación: reparto de caducidades <= 800/día en 10 días y test sobre MusicBrainz.buscar() (test_oleada_de_reintentos_se_reparte_en_dias, test_mb_no_encontrado_caduca_escalonado). | en_curso |
| N9.81-B-C1 | Caducidad de la caché de críticas de Wikipedia con reparto: refrescar_dias + hash(artículo) % 7, para evitar la oleada de ~1.400 lecturas cada 14 días. | scraper/criticas_wikipedia.py, scraper/util.py, data/config.yaml, tests/test_escalonado_y_contadores.py | Simulación: <= 250 lecturas/día; prueba. | en_curso |
| N9.81-B-I1 | Las fuentes con familia 'todas' valen para cualquier disco en la búsqueda inversa (G1: cinco revistas muertas y blues sin cobertura). | scraper/busqueda_inversa.py, tests/test_busqueda_inversa.py | Prueba: un disco blues consulta bluesblast (test_i1_familia_todas_vale_para_cualquier_disco). | en_curso |
| N9.81-B-I2 | Excluir de la elección lo ya preguntado en los últimos reintento_dias y reponer lo hallado antes del tope de consultas (G2: estancamiento en los mismos 250 discos). | scraper/busqueda_inversa.py, tests/test_busqueda_inversa.py | Prueba con caché simulada: la 2.ª ejecución elige discos distintos; reponer no cuenta como consulta. | en_curso |
| N9.81-B-I3 | Distinguir error (red, 5xx) de «no hay»: error se reintenta a 1 día y un 404 de wp-json marca la web como «sin buscador» 90 días (G3). | scraper/busqueda_inversa.py, data/config.yaml, tests/test_busqueda_inversa.py | Prueba con respuestas simuladas (test_i3_*). | en_curso |
| N9.81-C-T-C1 | Un fallo por disco no debe parar la fase: try/except por disco que lo aparta con motivo «clasificación: registro dañado». | scraper/clasificar.py, tests/test_clasificar.py, scraper/validar.py | Prueba con un disco sin `fecha` en tests/test_clasificar.py; validar cuenta los descartes «registro dañado». | en_curso |
| N9.81-C-T-A2 | Llamar a `parecidos_artistas` desde `main()` (o fase propia) con su tope `maximo: 9000`. | scraper/artistas.py, tests/test_parecidos_artistas.py | data/parecidos_artistas.json con ≥ 60 % de artistas; prueba de `main` que la llama. | pendiente |
| N9.81-C-T-A6 | Usar `Navegador` (o un envoltorio común) también para ListenBrainz y Deezer-fama: robots.txt, bloqueo→parar, X-RateLimit-Reset-In. | scraper/artistas.py, scraper/http.py, tests/test_http.py | Prueba con 429/403 simulados que marca la fase. | pendiente |
| N9.81-C-T-A7 | Que un bloqueo deje la fase en estado «aviso/fallida» en `estado_pipeline.json` y en `docs/estado.md`. | scraper/artistas.py, scraper/pipeline.py, scraper/estado.py, tests/test_web_y_fases.py | Prueba con `Bloqueado`. | pendiente |
| N9.81-D-D.2.1 | Revistas: copiar_ext debe parar ante bloqueo (403/429/503 detiene ese host), respetar robots.txt (pasar por scraper/http.py) y no apuntar fallos de red como «sin». | scraper/portadas.py, scraper/http.py, tests/test_http.py, tests/test_servicios.py | Prueba con servidor falso que devuelve 403 y comprueba que no se piden más portadas de ese host; un fallo de red no escribe en portadas_ext_sin.json. | en_curso |
| N9.81-D-D.3.1 | Publicar sin repetir la recogida: publicar.yml ejecuta scraper.web completo tras superponer, en lugar de --previa. | .github/workflows/publicar.yml, scraper/web/, tests/test_workflow.py | Comparar el sitio generado con el de datos (md5) y la comprobación web_publicada; tests/test_workflow.py comprueba que publicar.yml llama a scraper.web sin --previa. | en_curso |
| N9.81-D-D.5.2 | El paso de validación no puede dar verde si no subió: pull --rebase --autostash y exit 1 si fallan los intentos. | .github/workflows/semanal.yml, tests/test_workflow.py | Prueba de workflow que exige `--autostash` y `exit 1` si subido != 1. | en_curso |
| N9.81-D-D.7.1-1 | Arreglar el guardado de la caché: un único .tar.zst de data/cache/http y data/cache/lecturas; comprobar «Cache saved». | .github/workflows/semanal.yml, scraper/pipeline.py, tests/test_workflow.py | Paso «Comprobar que la caché se guardó» y que la ejecución siguiente restaura lo anterior. | en_curso |
| N9.81-D-D.7.1-3 | Parada a los 320 min con guardado: SIGTERM en el pipeline y subida de lo hecho de la fase en curso, resultado «parcial». | scraper/pipeline.py, scraper/punto_control.py, .github/workflows/semanal.yml, tests/test_persistencia.py | tests/test_persistencia.py cubre SIGTERM → estado parcial, código 75. | en_curso |
| N9.81-D-D.7.1-4 | Validación y guardado sin árbol sucio, y que el paso falle si no se sube. | .github/workflows/semanal.yml | Misma que D.5.2. | en_curso |
| N9.81-D-D.7.3-1 | publicar.yml: regenerar la web con scraper.web (igual que D.3.1). | .github/workflows/publicar.yml | Igual que D.3.1. | en_curso |
| N9.81-A5 | Reloj fiable: cron cada 6 h con comprobación barata ('nada que hacer' en < 1 min) y autorrelanzado (gh workflow run) cuando una ejecución acaba en parcial. | .github/workflows/semanal.yml, scraper/pipeline.py, tests/test_workflow.py, data/config.yaml | Medir en 2 semanas: retraso máximo entre 'hay algo pendiente' y la reanudación (hoy 11-17 h) < 1 h. | pendiente |
| N9.81-A8 | Una sola capa HTTP: artistas.py, portadas.py, universo.py y verificacion.py pasan por Navegador (robots, bloqueo, candado, métricas); 5xx con retroceso exponencial y aleatoriedad en todos. | scraper/artistas.py, scraper/portadas.py, scraper/universo.py, scraper/verificacion.py, scraper/http.py, tests/test_http.py, tests/test_listenbrainz_reintentos.py | grep urlopen scraper/*.py vacío (prueba); pruebas de 429/503 también en los módulos migrados. | en_curso |
| N9.81-A7 | Métricas de carga: contador por servicio de llamadas reales, aciertos de caché y errores en Navegador y en los caminos que lo saltan; data/metricas_carga.json con histórico por ejecución y tabla en el resumen; validar avisa si cae el % de caché o sube el nº de llamadas. | scraper/http.py, scraper/enriquecer.py, scraper/musicbrainz.py, scraper/pipeline.py, scraper/validar.py, .github/workflows/semanal.yml, data/config.yaml | Prueba: la suma de llamadas por servicio coincide con el contador global; aviso con datos de ejemplo. | en_curso |
| N9.81-A10 | Escalonar los reintentos de 'no encontrado': a dias_reintento_musicbrainz se suma una dispersión fija por clave (0..dispersion días). Estado: implementado (util.dias_escalonados, dispersion_reintento_musicbrainz: 10). | scraper/util.py, scraper/musicbrainz.py, scraper/recoger.py, data/config.yaml, tests/test_escalonado_y_contadores.py | Prueba: la distribución de caducidades de 1.000 claves no concentra más del 20 % en un día. | en_curso |
| N9.81-A12 | candidatos.json en trozos (JSONL.gz por mes) y comprobación tamano_ficheros en validar (aviso 70 % de 50 MiB, fallo 95 %). Estado: la comprobación está hecha; falta partir candidatos.json. | scraper/recoger.py, scraper/validar.py, data/config.yaml, scraper/web/, tests/test_persistencia.py, tests/test_fichas_trozos.py | Prueba de validar; en datos: ningún fichero > 40 MiB. | en_curso |
| N9.81-A16 | Avisos que se ven: aviso.yml y el resumen distinguen 'parcial', 'caché no guardada' y 'fuente que pasa a bloqueada'; el aviso incluye el motivo. Estado: parcial y pasos fallidos hechos; falta 'fuente que pasa a bloqueada'. | .github/workflows/aviso.yml, .github/workflows/semanal.yml, scraper/pipeline.py, tests/test_workflow.py | Simulacro con un registro de ejemplo (prueba del texto del aviso). | en_curso |
| N9.81-A17 | Pruebas de fallo: TERM a mitad de fase, red caída (con cortacircuitos), dos escritores en datos, y análisis estático de workflows (actionlint) en Pruebas; no lanzar la validación de 6-8 min con if: always() tras un fallo temprano. Estado: TERM, dos escritores y glob de setup-python hechos; falta red caída y actionlint. | .github/workflows/pruebas.yml, .github/workflows/semanal.yml, tests/test_persistencia.py, tests/test_workflow.py, tests/test_http.py | Pruebas falla si se reintroduce un glob sin cache-dependency-path. | en_curso |
| N9.81-A19 | Regenerar la web sin esperar a la carga: publicar.yml ejecuta scraper.web completo (6-15 s) en vez de solo --previa. Estado: hecho. | .github/workflows/publicar.yml, .github/workflows/pruebas.yml, tests/test_workflow.py | Un cambio en el generador llega a Pages en < 10 min con una carga en curso. | en_curso |
| N9.81-E1 | Caché condicional en Navegador: guardar etag/last_modified en el registro HTTP (con la fecha interna de A2), reenviar If-None-Match/If-Modified-Since cuando caduca la caché, tratar 304 como renovación; contadores '304' en las métricas (A7). | scraper/http.py, tests/test_http.py, tests/test_persistencia.py | Prueba con servidor local que devuelve 304; en la siguiente completa, % de 304 en las fuentes con ETag. | en_curso |
| N9.81-E5 | Retroceso exponencial con aleatoriedad en http.py para 5xx y errores de red (hoy solo 503 de MusicBrainz y 429), sin dependencia nueva. | scraper/http.py, data/config.yaml, tests/test_http.py, tests/test_persistencia.py | Pruebas con 500/502/503 simulados. | en_curso |
| N9.81-E11 | Prueba 'cortar en cada punto': para cada fase, matar el proceso en 3 puntos y comprobar que la reanudación da el mismo resultado. | tests/test_persistencia.py, scraper/pipeline.py, scraper/punto_control.py, tests/test_extremo_a_extremo.py | Prueba parametrizada sobre datos de ejemplo. | pendiente |
| N9.81-B-R4 | Punto de control dentro de la fase: subir musicbrainz.json y cachés pequeñas a git al parar o periódicamente y marcar como parcial (no success) si se paró dentro de una fase (B.0-5, parada de 320 min). | scraper/pipeline.py, scraper/punto_control.py, data/config.yaml, tests/test_persistencia.py | Prueba de pipeline con SIGTERM simulado: la siguiente ejecución continúa en la misma fase (test_sigterm_a_mitad_de_fase_vacia_las_caches_y_sale_con_75, test_parada_por_tiempo_deja_estado_parcial...). | en_curso |
| N9.81-B-R5 | Identificación local con el volcado de release-group de MusicBrainz y API solo para lo que falte y para completar (2-4 h de espera por oleada pasan a minutos). | scraper/volcado_mb.py, scraper/musicbrainz.py, scraper/recoger.py, .github/workflows/volcados.yml, data/config.yaml, tests/test_volcado_mb.py | Medir en Actions: pares resueltos en local frente a API y exactitud >= 98 % contra los 15.231 ya encontrados y sobre 500 candidatos. | pendiente |
| N9.81-B-R6 | radar_deezer con hilos propios (4) o más ritmo hasta el límite de Deezer, tras verificar su cuota (G8: camino crítico de 43-63 min, 78 % de las páginas leídas). | scraper/radar.py, data/fuentes.yaml, data/config.yaml, tests/test_lectores.py | Medir tiempo de la fuente antes/después en el registro de la Action; sin 429. | pendiente |
| N9.81-B-R8 | User-Agent con la URL pública del proyecto y la palabra «bot» (política de MusicBrainz, ListenBrainz y Wikimedia; G6). | data/config.yaml, tests/test_persistencia.py | Prueba de configuración: el UA contiene la URL pública y nunca un correo (test_el_user_agent_lleva_la_url_publica_como_contacto_y_nunca_un_correo). | en_curso |
| N9.81-B-R10 | Contadores honestos: llamadas_reales frente a desde_cache por servidor en estado_fuentes.json (B.0-2: hoy los contadores cuentan también lo que sale de la caché HTTP). | scraper/musicbrainz.py, scraper/enriquecer.py, scraper/recoger.py, scraper/validar.py, tests/test_escalonado_y_contadores.py | validar lee el contador; prueba con caché simulada (test_mb_cuenta_llamadas_reales_y_de_cache). | en_curso |
| N9.81-B-E1 | Contadores llamadas_reales/cache por servicio en enriquecer, que validar lee y exige. | scraper/enriquecer.py, scraper/validar.py, tests/test_escalonado_y_contadores.py | validar lee estado_fuentes.json y exige ambos; test_e1_enriquecer_cuenta_reales_y_cache_por_servicio. | en_curso |
| N9.81-B-E5 | enriquecer atómico y con punto de control en git cada N discos (G4, parada de 320 min). | scraper/enriquecer.py, scraper/pipeline.py, tests/test_persistencia.py | R2 + R4: escritura atómica probada y SIGTERM simulado continúa en la misma fase. | en_curso |
| N9.81-B-C3 | Leer los artículos de Wikipedia por lotes con action=query (declarado en apis_documentadas): 1.400 lecturas pasan a ~70 y menos riesgo de bloqueo. | scraper/criticas_wikipedia.py, data/config.yaml, tests/test_criticas_lote.py | Medir tiempos de la fase antes/después; mismas críticas en una muestra de 200 artículos (test_main_usa_la_api_por_lotes). | en_curso |
| N9.81-B-I4 | Punto de control de la caché cada 100 consultas e hilos por servidor distinto en la búsqueda inversa (hoy bucle secuencial). | scraper/busqueda_inversa.py, data/config.yaml, tests/test_busqueda_inversa.py | Prueba de corte (la caché guardada cada guardar_cada consultas) y tiempo medido en una ejecución real. | pendiente |
| N9.81-B-I6 | Medir una ejecución real (tiempo, consultas, aciertos por revista) y apuntarlo en estado_fuentes.json para que validar lo lea. | scraper/busqueda_inversa.py, scraper/validar.py, tests/test_busqueda_inversa.py | validar lee el resumen de estado_fuentes.json → busqueda_inversa. | pendiente |
| N9.81-C-T-C3 | Ampliar la muestra de referencia a 300 filas estratificadas por subgénero (≥ 5 por subgénero) y publicar acierto por familia. | data/revision_clasificacion.csv, scraper/validar.py, tests/test_validar.py | Comprobación `muestra_de_referencia` con desglose por familia. | pendiente |
| N9.81-C-T-C4 | Guardar `version_reglas` (hash de taxonomía + mapeo + config de reglas) en data/estado_fuentes.json y en cada disco. | scraper/clasificar.py, scraper/validar.py, tests/test_clasificar.py | Prueba: cambiar un alias cambia el hash; validar avisa si hay discos con hash viejo. | pendiente |
| N9.81-C-T-C5 | Sacar PESOS, el tope 40, el troceo (_trocear) y el desempate a data/taxonomia.yaml → reglas (regla «todo configurable»). | scraper/clasificar.py, data/taxonomia.yaml, tests/test_clasificar.py | Prueba de que cambiar un peso cambia el resultado. | pendiente |
| N9.81-C-T-M1 | Auditar la regla «sin palabra de género»: pasar las 8.527 etiquetas `regla` por la regla de palabras y por Wikidata (o Claude), listar discrepancias y añadir al vocabulario las raíces que falten (dsbm, jangly, kosmiche, countrypolitan…). | scraper/mapear.py, data/taxonomia.yaml, tests/test_mapear_palabras.py | Prueba de que las 31 etiquetas conocidas ya no caen en «ninguno». | pendiente |
| N9.81-C-T-M2 | Conjunto de referencia fijo de 300 etiquetas (revisadas por Claude, en CSV) para medir regla de palabras, Wikidata y alternativas sin sesgo. | nuevo:data/referencia_mapeo.csv, scraper/validar.py | Comprobación semanal `mapeo_referencia` en validar.py. | pendiente |
| N9.81-C-T-D1 | Registrar en `estado_pipeline.json` cuántos discos cambian de subgénero entre `clasificar` y `clasificar_2` y cuántas etiquetas resolvió `mapear`. | scraper/pipeline.py, scraper/clasificar.py, scraper/mapear.py, scraper/estado.py | Número visible en docs/estado.md tras una carga. | pendiente |
| N9.81-C-T-A1 | Escalonar la recarga forzada por `wd_visto`: limitarla a ≈ 1.000 fichas por ejecución (los de más discos primero), sin bloquear la discografía ni la popularidad. | scraper/artistas.py, data/config.yaml, tests/test_artistas_conocidos.py | Recuento de consultas ≤ tope; `wikidata` presente en ≥ 90 % de artistas con enlace. | pendiente |
| N9.81-C-T-A3 | Guardar fallos de ficha (`origen: {}` + `fecha` de intento) con reintento a 30 días. | scraper/artistas.py, tests/test_artistas_conocidos.py | Prueba con 404 simulado: no se repite en la segunda pasada. | pendiente |
| N9.81-C-T-A4 | Escalonar caducidades: `refrescar_discografia_dias` + desplazamiento por MBID (hash 0–14 días). | scraper/artistas.py, tests/test_artistas_conocidos.py | Histograma de `fecha_discografia`: ninguna semana > 15 %. | pendiente |
| N9.81-C-T-A5 | Caducidad y reutilización para popularidad y fama de ListenBrainz (guardar fecha; pedir solo nuevos o > 14 días). | scraper/artistas.py, data/config.yaml, tests/test_listenbrainz_reintentos.py | Número de llamadas en el registro. | pendiente |
| N9.81-C-T-A11 | Prueba de `artistas.main()` con red simulada (nominal, bloqueo, 429, corte a mitad, reanudación). | tests/test_artistas.py, scraper/artistas.py | `pytest tests/test_artistas.py`. | pendiente |
| N9.81-D-D.1.1 | Informe no crítico: que un fallo de informe no pare la tubería (se anota «fallida · no crítica») y la web se siga generando. | scraper/pipeline.py, tests/test_web_y_fases.py, data/config.yaml | Prueba que fuerza el fallo de informe y comprueba que la fase web se ejecuta y el estado queda «fallida · no crítica». | en_curso |
| N9.81-D-D.1.2 | Protección «cero datos»: informe, portadas, web y referencias salen con error claro si discos.json no existe o tiene 0 discos (y web si cae más de un 30 % respecto al historial). | scraper/informe.py, scraper/portadas.py, scraper/web/, scraper/referencias.py, scraper/util.py, tests/test_web_y_fases.py, data/config.yaml | Prueba con discos.json ausente, vacío y con caída >30 %: cada fase sale con código distinto de 0 y mensaje claro. | pendiente |
| N9.81-D-D.1.3 | Escritura atómica (.tmp + os.replace) de los ficheros de salida de informe, web, referencias, validar y auditoria con la función común http.guardar_json / un guardar_texto. | scraper/http.py, scraper/informe.py, scraper/web/, scraper/referencias.py, scraper/validar.py, scraper/auditoria.py, tests/test_http.py | Prueba que simula muerte a mitad de escritura y comprueba que el fichero anterior queda intacto. | pendiente |
| N9.81-D-D.2.2 | Escritura atómica y comprobación de imagen en portadas (.tmp + os.replace, abrir con Pillow antes de guardar) y puntos de control de portadas_sin.json / portadas_ext_sin.json cada 50 portadas. | scraper/portadas.py, scraper/http.py, tests/test_http.py | Prueba de muerte a mitad: no queda JPG truncado y los «sin» se conservan hasta el último punto de control. | en_curso |
| N9.81-D-D.3.2 | Dejar de guardar en datos lo que se regenera (site/d, site/data/{anio,fichas,artistas}, rss, cal, discos.json): quitarlo de GIT_RUTAS/datos_de_la_rama y generarlo en publicar/pruebas. | scraper/pipeline.py, scraper/ramas.py, data/config.yaml, .github/workflows/publicar.yml, .github/workflows/pruebas.yml, tests/test_separacion_codigo_datos.py, tests/test_ramas.py | Medir tamaño del repositorio y tiempo de git_guardar; tests/test_separacion_codigo_datos.py y test_ramas.py actualizados. | pendiente |
| N9.81-D-D.3.6 | Avisos en lugar de silencio: fallo si faltan artistas.json, popularidad.json, fama_artistas.json o los marcadores de index.html (salvo modo --previa). | scraper/web/, tests/test_web_y_fases.py | Prueba con cada fichero ausente: web sale con error (excepto en --previa). | pendiente |
| N9.81-D-D.4.1 | Referencias: exigir un mínimo de elementos y capturar errores de red (si lee < N, estado «aviso»; ConnectionError → «error» sin tumbar la fase). | scraper/referencias.py, data/config.yaml, tests/test_comparativa_referencias.py | Prueba con respuesta vacía y con red caída: la fase termina y deja estado «aviso»/«error». | pendiente |
| N9.81-D-D.5.1 | Orden correcto: navegador antes de validar y auditoria, o ejecutar auditoria al final del paso de validación y subir docs/auditoria-mensajes.md. | .github/workflows/semanal.yml, scraper/pipeline.py | Comprobar que auditoria refleja el resultado de la misma ejecución (docs/auditoria-mensajes.md generado tras validacion_web.json). | pendiente |
| N9.81-D-D.5.4 | No repetir el navegador si los datos no cambiaron: hash de site/data/*.json+index.html guardado en data/; las diarias vacías pasan de 8 a ~2 min. | .github/workflows/semanal.yml, scraper/estado.py | Medir minutos mensuales de Actions antes/después. | pendiente |
| N9.81-D-D.5.5 | Esquema de discos.json (jsonschema) como comprobación P0 de validar con mínimos (≥ N discos, claves obligatorias). | scraper/validar.py, requirements-dev.txt, data/config.yaml, tests/test_validar.py | Prueba con discos.json vacío y con claves ausentes: la comprobación sale en fallo. | pendiente |
| N9.81-D-D.6.1 | Auditoría: rutas por config.yaml y tolerancia a ficheros ausentes (validacion_web.json ausente = {}). | scraper/auditoria.py, data/config.yaml, tests/test_auditoria.py | Prueba sin validacion_web.json: auditoria termina sin FileNotFoundError. | pendiente |
| N9.81-D-D.6.2 | Auditoria como fase no crítica y ejecutada al final del paso de validación. | scraper/pipeline.py, .github/workflows/semanal.yml | Una auditoria rota no marca la carga como fallida. | en_curso |
| N9.81-D-D.7.1-2 | Caché entre ramas: guardar con clave de main o usar un release como almacén para que una completa desde claude/… restaure la última. | .github/workflows/semanal.yml | Una carga completa desde claude/… restaura la caché más reciente. | pendiente |
| N9.81-D-D.7.1-5 | Minutos: ejecutar el navegador solo si cambian los datos y no hacer la «diaria vacía» si no hay estado a medias; ahorro ≈ 7 min × 30 días. | .github/workflows/semanal.yml, scraper/pipeline.py | Medir minutos mensuales de Actions. | pendiente |
| N9.81-D-D.7.1-8 | Histórico de tiempos por fase en data/historial_fases.json que no pise estado_pipeline.json. | scraper/pipeline.py, scraper/estado.py, tests/test_persistencia.py | Prueba de que tras dos ejecuciones el histórico conserva ambas. | pendiente |
| N9.81-D-D.7.5-1 | pruebas.yml: concurrency group pruebas-${{ github.ref }} con cancel-in-progress: true. | .github/workflows/pruebas.yml, tests/test_workflow.py | Prueba de workflow del bloque concurrency. | pendiente |
| N9.81-D-D.7.5-2 | publicar-rama.yml reutiliza el resultado del navegador de Pruebas (artefacto validacion_web.json) y solo corre validar --puerta; ahorro ~5 min. | .github/workflows/publicar-rama.yml, .github/workflows/pruebas.yml, tests/e2e/web_paralelo.sh | Medir reducción del tiempo. | pendiente |
| N9.81-A11 | Separar recoger en leer e interpretar y poner versión de esquema en candidatos/discos. | scraper/recoger.py, scraper/lectores.py, scraper/pipeline.py, data/config.yaml, tests/test_extremo_a_extremo.py, tests/test_config_y_datos.py | Prueba: cambiar una regla y reinterpretar sin red da el mismo resultado que la completa. | pendiente |
| N9.81-A6 | Volcado de MusicBrainz release-group como índice local para el emparejado de recoger (workflow volcados.yml, cola propia, resultado como asset de Release); la API solo para lo no resuelto. | scraper/volcado_mb.py, scraper/musicbrainz.py, scraper/recoger.py, data/config.yaml, tests/test_volcado_mb.py, .github/workflows/universo.yml | Muestra de 500 candidatos: coincidencia de MBID índice vs API >= 98 %; tiempo de recoger en una completa; llamadas a MusicBrainz por carga. | en_curso |
| N9.81-E2 | Contratos de datos: un esquema jsonschema por fichero de salida (candidatos, discos, artistas, lecturas) con campo version_esquema; cada fase valida lo que escribe y falla en origen. Añadir a A.5 el principio 6: 'cada frontera bronce/plata/oro tiene esquema'. | tests/test_config_y_datos.py, scraper/recoger.py, scraper/enriquecer.py, scraper/clasificar.py, scraper/artistas.py, scraper/validar.py, requirements.txt, docs/arquitectura.md | Prueba: un campo mal formado detiene la fase que lo escribe; validar ya no tiene que descubrirlo; cambiar el esquema sube la versión. | pendiente |
| N9.81-E3 | Emparejador con rapidfuzz.process.cdist en bloques (primera palabra del artista o título) para el índice local del volcado (A6) y para 'menciones emparejadas' (B.0-3); medir con los 22.268 casos reales. | scraper/util.py, scraper/volcado_mb.py, scraper/musicbrainz.py, scraper/recoger.py, requirements.txt, tests/test_util.py, tests/test_volcado_mb.py | Muestra de 500 candidatos: >= 98 % de acuerdo con la API (condición de A6) y mismas decisiones que difflib en los 22.268 casos reales (falla si > 0,5 % cambian). | pendiente |
| N9.81-A9 | Solapar fases por servidor (cubo de fichas por host, hilos con límite por host; E4 sustituye asyncio por hilos) una vez hechos A6 y A8. Estimado 10-20 % tras el volcado; hoy sin medir. | scraper/pipeline.py, scraper/http.py, tests/test_http.py, tests/test_persistencia.py | Tiempo de la completa antes/después con las métricas de A7; test_http de ritmo sigue en verde. | pendiente |
| N9.81-A13 | Prototipo de DuckDB como derivado para validar y analizar (no como fuente) y decisión escrita con medidas de consulta. | scraper/validar.py, requirements-dev.txt, docs/arquitectura.md | Medidas de 3 consultas de validar en JSON vs DuckDB. | pendiente |
| N9.81-A14 | Seguridad de workflows: permisos mínimos por trabajo (quitar pages/id-token de semanal), acciones fijadas por SHA, valores de workflow_run por env en aviso.yml, y limitar Write de Claude a una ruta. Estado: aviso.yml ya pasa el evento por env. | .github/workflows/semanal.yml, .github/workflows/aviso.yml, .github/workflows/pruebas.yml, .github/workflows/publicar.yml, .github/workflows/publicar-rama.yml, .github/workflows/universo.yml, tests/test_workflow.py, .github/dependabot.yml | test_workflow.py recorre los YAML: sin ${{ github.event.* }} dentro de run:, sin permisos no usados. | pendiente |
| N9.81-A15 | User-Agent con contacto (URL pública del repositorio, nunca un correo) para MusicBrainz y Wikimedia. Estado: hecho (data/config.yaml -> identificacion). | data/config.yaml, scraper/http.py, tests/test_persistencia.py | Prueba sobre la configuración. | en_curso |
| N9.81-A18 | Cortacircuitos de red por servidor: tras N ConnectionError seguidos, el servidor se da por caído toda la ejecución. | scraper/http.py, scraper/pipeline.py, data/config.yaml, tests/test_http.py | Prueba con un servidor simulado que no responde: la fase termina parcial en < 2 min. | en_curso |
| N9.81-A20 | Medir el volcado de Discogs masters (609 MB gz) como fuente de estilos para los discos sin subgénero. | scraper/enriquecer.py, scraper/volcado_mb.py, data/revision_clasificacion.csv, docs/arquitectura.md | Cobertura y precisión frente a las 479 etiquetas con subgénero y la muestra revisada (regla: debe superar 88 % / 56 %). | pendiente |
| N9.81-A21 | Constantes a data/config.yaml (reintentos y esperas de http.py, CADUCIDAD_DIAS, reintentos de git) y prueba que busca URLs de API en el código. Estado: constantes de http.py y pipeline.py hechas; las direcciones de API de otros módulos siguen en su código. | data/config.yaml, scraper/http.py, scraper/pipeline.py, scraper/musicbrainz.py, scraper/artistas.py, scraper/enriquecer.py, tests/test_persistencia.py | La prueba de búsqueda automática pasa. | en_curso |
| N9.81-A22 | Detectar caída de una fuente: items frente a la media de las últimas 4 lecturas, y avisar. | scraper/recoger.py, scraper/validar.py, datos:data/estado_fuentes.json, data/config.yaml, scraper/lectores.py | Prueba con lecturas de ejemplo. | en_curso |
| N9.81-E3b | Informe de falsos negativos de los 7.027 'no encontrado' de MusicBrainz con model2vec (segunda opinión, solo informe, nunca decide). | scraper/musicbrainz.py, scraper/validar.py, data/revision_perdidos.csv, docs/arquitectura.md | Un fichero con los pares dudosos y una revisión de 50 por Claude guardada como referencia. | pendiente |
| N9.81-E4 | Cubo de fichas por servidor con hilos (no asyncio): sustituye la formulación de A9 por 'hilos con límite por host; fases de servidores distintos se solapan'. Anotar en A.4.2 que httpx/aiohttp se midieron y no aportan. | scraper/http.py, scraper/pipeline.py, tests/test_http.py, docs/arquitectura.md | Prueba: dos servidores simulados con ritmos distintos; el total es el del más lento y ninguno baja de su intervalo (test_http). | en_curso |
| N9.81-E6 | zstd en los ficheros de A1 y medir tamaño y tiempo frente a gzip con la caché real de 349 MB. | .github/workflows/semanal.yml, tests/test_workflow.py | Tabla de tamaños y tiempos en el resumen de la carga. | pendiente |
| N9.81-E7 | Medir trafilatura con 20 reseñas reales (de criticas_wikipedia y de la búsqueda inversa) frente a selectores. | scraper/resenas.py, scraper/html_texto.py, scraper/busqueda_inversa.py, docs/arquitectura.md | Resultado guardado en docs/arquitectura.md; solo se adopta si recupera >= 90 % de las frases. | pendiente |
| N9.81-E8 | Feeds de revistas con ETag (Pitchfork feed-album-reviews, Consequence) en data/fuentes.yaml; antes leer su robots.txt y términos (sin comprobar). | data/fuentes.yaml, data/fuentes_candidatas.yaml, scraper/lectores.py, scraper/http.py | Fuente nueva con activa: true solo si el rastreo de prueba da >= 1 disco nuevo y 0 bloqueos. | pendiente |
| N9.81-E9 | uv pip compile con sumas de comprobación y ruff en Pruebas (opcional). | requirements.txt, requirements-dev.txt, .github/workflows/pruebas.yml, .github/dependabot.yml | Pruebas falla si cambia una versión sin actualizar el bloqueo. | pendiente |
| N9.81-E10 | Prueba de dlt 1.33.0 en una sola fuente (p. ej. radar_deezer, 78 % de las páginas, G8 de B): medir si su estado incremental evita releer y dónde guarda su estado. | scraper/lectores.py, scraper/recoger.py, data/fuentes.yaml, docs/arquitectura.md | Misma salida que el lector actual y menos peticiones en la 2.ª pasada. | pendiente |
| N9.81-E12 | Medida de escala: ejecutar recoger/clasificar/web con 5x los discos (datos sintéticos) y registrar tiempo y memoria; aviso si una fase crece más que lineal. | scraper/recoger.py, scraper/clasificar.py, scraper/web/, scraper/validar.py, tests/test_extremo_a_extremo.py | Tabla en el resumen de métricas; aviso si una fase crece más que lineal. | pendiente |
| N9.81-E13 | Corregir D.1 ('util.similitud usa rapidfuzz'): util.py usa difflib. Hecho en la propia sección E. | docs/arquitectura.md, scraper/util.py | Sin comprobación propia (el documento marca '—'): comprobar en util.py que similitud usa difflib.SequenceMatcher y que D.1 ya no dice rapidfuzz. | en_curso |
| N9.81-B-R7 | Conservar lo ya leído cuando una fuente se bloquea a mitad de lectura y marcarla parcial en lugar de descartar los items (G5). | scraper/lectores.py, scraper/recoger.py, tests/test_lectores.py | Prueba con servidor simulado que da 403 en la página 3: se conservan los items de las páginas 1-2 y el estado es parcial. | pendiente |
| N9.81-B-R9 | robots.txt: guardarlo en disco con caducidad de 24 h y tratar 5xx/401/403 del propio robots.txt como «no leer» (G7, falla abierto). | scraper/http.py, data/config.yaml, tests/test_http.py | Prueba con robots.txt simulado 503 y 403: la URL no se permite; y otra con 404: se permite. | pendiente |
| N9.81-B-R11 | No guardar en data/cache/http las URLs de musicbrainz.org/ws/2/ porque musicbrainz.json ya es la caché (G9: dos copias de lo mismo, menos ficheros en git). | scraper/http.py, scraper/musicbrainz.py, data/config.yaml, tests/test_http.py | Prueba: tras MusicBrainz.buscar() no hay fichero HTTP nuevo para musicbrainz.org. | pendiente |
| N9.81-B-R12 | Mover a config.yaml lo que está escrito en el código: pesos de _elegir, límites de página, reintentos de red (regla «todo configurable»). | scraper/musicbrainz.py, scraper/radar.py, scraper/enriquecer.py, scraper/http.py, data/config.yaml | Prueba que lee los valores de config y comprueba que cambian el comportamiento. | pendiente |
| N9.81-B-E2 | TheAudioDB solo a los artistas que MusicBrainz y Deezer no resolvieron y reparto equitativo del tope por carga (orden por última consulta), en vez de consumirlo siempre los primeros discos (44 min, 72 % de respuestas vacías). | scraper/enriquecer.py, data/config.yaml, tests/test_escalonado_y_contadores.py | con_subgenero_tras_extra no baja y los minutos de TheAudioDB bajan a la mitad; prueba de reparto. | pendiente |
| N9.81-B-E3 | Wikidata por lotes: wbgetentities con hasta 50 ids por llamada en vez de 13 llamadas por artista. | scraper/enriquecer.py, tests/test_origen_wikidata.py | Prueba con respuesta simulada de lote: mismas etiquetas que antes. | pendiente |
| N9.81-B-E4 | Decidir y anotar si la clave pública 123 de TheAudioDB puede usarse en una web pública (leer sus términos) o sustituirla. | docs/arquitectura.md, data/config.yaml | Decisión anotada en docs/arquitectura.md. | pendiente |
| N9.81-B-E6 | Aviso si un servicio devuelve vacío en más de X % de una carga (formato cambiado): hoy {}/[] sin aviso. | scraper/enriquecer.py, scraper/validar.py, data/config.yaml, tests/test_escalonado_y_contadores.py | Prueba con respuesta simulada vacía: la comprobación avisa por encima del umbral. | pendiente |
| N9.81-B-E7 | El 404 de Discogs también se guarda ([] con caducidad) para no repetirse cada día. | scraper/enriquecer.py, tests/test_discogs_nota_usuarios.py | Prueba: tras un 404 la segunda llamada no sale a la red. | pendiente |
| N9.81-B-C2 | Prueba de plantilla mal formada ({{Album ratings sin cerrar, <ref> sin cierre): _balanceado devuelve el final del texto sin avisar. | scraper/criticas_wikipedia.py, tests/test_criticas_lote.py | Prueba que comprueba que no mezcla discos y que no cuelga. | pendiente |
| N9.81-B-C4 | Medir los discos conocidos con artículo en Wikipedia que no entran por la lista del año (título distinto) y dar la cifra en docs/validacion.md. | scraper/criticas_wikipedia.py, scraper/validar.py, tests/test_criticas_lote.py | Cifra en docs/validacion.md generada por validar. | pendiente |
| N9.81-B-I5 | Mínimo de longitud o de palabras del título en coincide y comprobación de la fecha de la reseña (± 120 días del disco) para evitar falsos positivos con títulos de una palabra. | scraper/busqueda_inversa.py, data/config.yaml, nuevo:data/revision_busqueda_inversa.csv, tests/test_busqueda_inversa.py | Muestra revisada de 50 aciertos guardada como dato (revision_*.csv) que se comprueba sola. | pendiente |
| N9.81-C-T-C2 | Medir cuántos de los 1.391 discos sin subgénero tienen etiquetas finas no mapeadas (etiquetas desconocidas por frecuencia) y cuántos son country/blues genéricos. Objetivo: bajar 10,7 % a < 8 %. | scraper/informe.py, nuevo:data/informe_sin_subgenero.csv, scraper/clasificar.py | Informe en data/ con tabla; objetivo de porcentaje sin subgénero < 8 % comprobado por validar. | pendiente |
| N9.81-C-T-C6 | Medir si el tope `max_subgeneros: 4` recorta (770 discos lo alcanzan, 5,9 %): comparar con tope 6 sobre la muestra. | data/taxonomia.yaml, scraper/simular_taxonomia.py | Comparar con tope 6 sobre la muestra de referencia; si no cambia el acierto, nada. | pendiente |
| N9.81-C-T-M3 | Reintento escalonado de los «ninguno» de origen `wikidata` (no `regla`) a los 180 días y con tope por ejecución. | scraper/mapear.py, data/config.yaml, tests/test_mapear_palabras.py | Prueba con fecha vieja; contador en la salida. | pendiente |
| N9.81-C-T-M4 | Corregir el mensaje «LLM: sin clave» (distinguir apagado de sin clave) y documentar que Claude entra por el workflow. | scraper/mapear.py, scraper/llm.py, tests/test_llm.py | Prueba de texto. | pendiente |
| N9.81-C-T-M5 | Meter `etiquetas_llm exportar/aplicar` como fase opcional del orquestador, con su estado. | scraper/pipeline.py, scraper/etiquetas_llm.py, tests/test_web_y_fases.py | Prueba de `--fases=`. | pendiente |
| N9.81-C-T-M6 | Medir cuánto aporta Wikidata (163 útiles de 1.267) frente a su coste (~6–10 s por etiqueta) y decidir si se mantiene. | docs/arquitectura.md, scraper/mapear.py | Informe de coste/beneficio. | pendiente |
| N9.81-C-T-D2 | Saltar `clasificar_2` si el hash del mapeo no cambió (ahorra 16 s y un commit). | scraper/pipeline.py, scraper/clasificar.py, tests/test_web_y_fases.py | Prueba con mapeo igual (nota «sin cambios»). | pendiente |
| N9.81-C-T-A8 | Paginar release-groups (`offset`) cuando haya ≥ 100 y medir cuántos artistas se truncan. | scraper/artistas.py, tests/test_artistas_conocidos.py | Recuento antes/después. | pendiente |
| N9.81-C-T-A9 | Probar el volcado `artist.tar.xz` de MusicBrainz: tiempo de descarga/filtrado en Action y % de los 8.118 artistas que resuelve. | scraper/volcado_mb.py, scraper/artistas.py, tests/test_volcado_mb.py | Comparar origen del volcado con `artistas.json` (≥ 99 % coincidencia de país). | pendiente |
| N9.81-C-T-A10 | Ejecutar ListenBrainz, Deezer y MusicBrainz en paralelo (3 hilos, uno por host). | scraper/artistas.py, tests/test_listenbrainz_reintentos.py | Tiempo de la fase en `estado_pipeline.json` antes/después. | pendiente |
| N9.81-D-D.1.4 | Textos fijos del informe a datos: ventana (5 meses) desde config.yaml, estado de Album of the Year desde estado_fuentes y eliminar el aviso obsoleto «primera carga». | scraper/informe.py, data/config.yaml, tests/test_docs.py | Prueba de que docs/informe.md generado no contiene «primera carga» y que la ventana sale de config.yaml → ventana. | pendiente |
| N9.81-D-D.2.3 | Reducir las portadas CAA >100 KB con reducir() y guardar WebP opcional; medir MB de site/img/caa antes y después (esperable -20 % de 46 MB). | scraper/portadas.py, data/config.yaml | Medida automática: tamaño total de site/img/caa antes/después en la prueba y ninguna imagen CAA por encima del umbral configurado. | pendiente |
| N9.81-D-D.2.4 | Primera ejecución de ext controlada: lanzar --fases=portadas una vez y medir tiempo y bloqueos (235 pendientes, ~26 min estimados). | scraper/portadas.py, docs/arquitectura.md | Registro de la ejecución en data/estado_pipeline_manual.json y comprobación de que site/img/ext tiene copias sin bloqueos. | pendiente |
| N9.81-D-D.2.5 | Tiempos por servicio: registrar peticiones reales y espera por host de la fase portadas en el estado del pipeline. | scraper/portadas.py, scraper/pipeline.py, scraper/estado.py | Prueba de que tras ejecutar la fase el estado contiene peticiones y segundos de espera por host. | pendiente |
| N9.81-D-D.3.3 | ICS estables: DTSTAMP = actualizado a las 00:00Z en vez de la hora actual. | scraper/web/, tests/test_web_y_fases.py | Dos ejecuciones seguidas de scraper.web producen md5 idéntico en site/cal/*.ics. | en_curso |
| N9.81-D-D.3.4 | Escritura atómica por directorio de web: generar en site/.nuevo y renombrar al terminar. | scraper/web/, tests/test_web_y_fases.py | Prueba de corte: si la generación falla a mitad, fichas/, anio/, artistas/ y d/ anteriores siguen intactos. | en_curso |
| N9.81-D-D.3.5 | Dejar de generar site/data/discos.json (la web ya no lo pide) o convertirlo en fichero de prueba (tests/ y validar lo leen): 5 MB menos por despliegue. | scraper/web/, scraper/validar.py, site/js/, tests/test_web_y_fases.py | tests y validar leen la fuente alternativa; la web pasa web.mjs sin discos.json. | pendiente |
| N9.81-D-D.3.7 | Medir la cobertura de pruebas de web.py (pytest --cov=scraper.web) y completar los casos esquina. | scraper/web/, tests/test_web_y_fases.py, tests/test_puesto_anio.py, .coveragerc | pytest --cov=scraper.web con umbral mínimo en .coveragerc/pruebas.yml. | en_curso |
| N9.81-D-D.4.2 | Segunda referencia independiente (ListenBrainz fresh-releases) para reducir la dependencia de Metacritic. | scraper/referencias.py, scraper/radar.py, data/config.yaml, scraper/validar.py | Comprobación perdidos_reportados con dos fuentes en validar. | pendiente |
| N9.81-D-D.4.3 | current-year de Metacritic → ventana de fechas de config.yaml (leer también el año anterior hasta mediados de año). | scraper/referencias.py, data/config.yaml, tests/test_comparativa_referencias.py | Prueba con fecha simulada del 3-ene: se leen ambos años. | pendiente |
| N9.81-D-D.4.4 | Reglas fijas de referencias (rx_extra, umbral 0,9, [:4] géneros, [:8] etiquetas) a config.yaml. | scraper/referencias.py, data/config.yaml | Prueba de que cambiar el valor en config.yaml cambia el resultado y de que el código no contiene la regex. | pendiente |
| N9.81-D-D.5.3 | Partes del navegador en paralelo en semanal.yml (web_paralelo.sh) y registrar el tiempo de A, B y C. | .github/workflows/semanal.yml, tests/e2e/web_paralelo.sh, tests/e2e/web.mjs | Medir la reducción del paso (objetivo < 3 min) con los tiempos por parte. | pendiente |
| N9.81-D-D.5.6 | Dividir validar.py por capas sin cambiar resultados (hay COMPROBACIONES por decorador). | scraper/validar.py, tests/test_validar.py | md5 de data/validacion.json y docs/validacion.md idéntico antes y después. | pendiente |
| N9.81-D-D.6.3 | Leer plan_cierre.yaml una sola vez en auditoria. | scraper/auditoria.py, tests/test_auditoria.py | Prueba que cuenta lecturas (una por ejecución). | pendiente |
| N9.81-D-D.7.1-6 | Permisos mínimos: quitar pages e id-token de semanal.yml. | .github/workflows/semanal.yml, tests/test_workflow.py | tests/test_workflow.py comprueba permisos. | pendiente |
| N9.81-D-D.7.1-7 | queue: max y/o grupo de concurrencia distinto para la fase web, para que no se cancelen peticiones en espera. | .github/workflows/semanal.yml, tests/test_workflow.py | Prueba de workflow del grupo/queue. | pendiente |
| N9.81-D-D.7.2-1 | universo.yml: cambiar a release-group.tar.xz/JSON, tiempo < 8 min con la misma cobertura. | .github/workflows/universo.yml, scraper/universo.py, scraper/volcado_mb.py, tests/test_universo.py, tests/test_volcado_mb.py | Cobertura idéntica al método actual y tiempo < 8 min. | pendiente |
| N9.81-D-D.7.2-2 | universo.yml: observar la primera ejecución por schedule y registrar la causa de la fallida del 8-dic. | .github/workflows/universo.yml | Registro de una ejecución por cron. | pendiente |
| N9.81-D-D.7.3-2 | publicar.yml: usar superponer --excluir=data/cache/http/ para no descargar 127.000 ficheros. | .github/workflows/publicar.yml | Segundos del paso. | en_curso |
| N9.81-D-D.7.3-3 | publicar.yml: prueba en vivo antes de publicar a todos (despliegue previo) y revertir si falla. | .github/workflows/publicar.yml, tests/e2e/vivo.mjs | Un despliegue roto no llega a producción. | pendiente |
| N9.81-D-D.7.4-1 | publicar-rama.yml: comprobar que no se ejecuta para envíos solo de documentos. | .github/workflows/publicar-rama.yml, .github/workflows/pruebas.yml, tests/test_workflow.py | Verificación en ejecuciones reales. | pendiente |
| N9.81-D-D.7.4-2 | publicar-rama.yml: registrar y clasificar la causa de las 20 ejecuciones fallidas. | .github/workflows/publicar-rama.yml | Tabla de causas. | pendiente |
| N9.81-D-D.7.5-3 | Clasificar los 148 fallos de Pruebas por causa (código, datos de datos, red). | .github/workflows/pruebas.yml | Tabla de causas. | pendiente |
| N9.81-D-D.7.6-1 | aviso.yml: pasar head_branch/name/conclusion por env: en vez de interpolarlos en la orden. | .github/workflows/aviso.yml, tests/test_workflow.py | actionlint/zizmor sin avisos. | en_curso |
| N9.81-D-D.7.6-2 | aviso.yml: avisar de la diaria solo si no es una ejecución vacía. | .github/workflows/aviso.yml | Menos comentarios en #30. | pendiente |
| N9.81-F2-01 | F2-01: Respetar `Crawl-delay` de robots.txt | scraper/http.py | prueba con un robots simulado que exige 10 s (el intervalo efectivo es 10), `python -m scraper.validar` comprueba que el intervalo medido en `estado_fuentes` ≥ crawl-delay | en_curso |
| N9.81-F2-02 | F2-02: Quitar los topes que cortan la ventana y parar por fecha | scraper/validar.py | comprobación en `validar.py` «cada fuente RSS paginada llega a una entrada anterior al inicio de la ventana o a una página sin entradas»; resultado: la fecha mínima de cada `lecturas/*.json` ≤ 2025-01-01 | en_curso |
| N9.81-F3-01 | F3-01: Apagar `folkandtumble` | data/fuentes.yaml | `python -m scraper.validar` sin esa fuente; prueba de que ninguna fuente activa responde 302 a `suspendedpage` | en_curso |
| N9.81-F3-02 | F3-02: Estado «caída» para dominio suspendido o redirigido | scraper/http.py | prueba unitaria con respuesta simulada | en_curso |
| N9.81-F3-03 | F3-03: `yearendlists`: leer por RSS de categoría | data/fuentes.yaml | items de 2025 y 2026 > 0 en la lectura; test con una muestra del RSS guardada | pendiente |
| N9.81-F3-04 | F3-04: `yearendlists`: alerta de caída de items | data/fuentes.yaml | prueba con lecturas simuladas | pendiente |
| N9.81-F3-09 | F3-09: `folking`: leer por la API REST de WordPress | data/fuentes.yaml | items desde 2025-01 > los 36 actuales | en_curso |
| N9.81-F3-16 | F3-16: `countryuniverse_mejores`: leer los 40 | data/fuentes.yaml | 40 items (el título dice «forty») | pendiente |
| N9.81-F3-17 | F3-17: `louder_mejores`: leer los 50 | data/fuentes.yaml | 50 items | pendiente |
| N9.81-F3-32 | F3-32: `radar_deezer`: paginar los artistas con 50 álbumes | data/fuentes.yaml | ningún artista con exactamente 50 items | pendiente |
| N9.81-F3-38 | F3-38: `radar_deezer`: decisión sobre el robots `Disallow: /*` | data/fuentes.yaml | test de que el host está declarado | pendiente |
| N9.81-F1-01 | F1-01: Louder: cortar la paginación cuando la página se repite | data/fuentes.yaml | prueba con 3 páginas simuladas (la 3 repetida) y `estado_fuentes.json` con `paginas ≤ 12` para `louder` | en_curso |
| N9.81-F1-02 | F1-02: Louder: leer la fecha de publicación de cada reseña | data/fuentes.yaml | prueba con la muestra guardada: fechas ≥ 27-jul-2026 y 0 sin fecha | en_curso |
| N9.81-F1-03 | F1-03: Louder: medir la utilidad tras F1-01/F1-02 | data/fuentes.yaml | cifra guardada en la sección y comprobación `validar` de «fuente sin aporte único en 90 días» | pendiente |
| N9.81-F1-04 | F1-04: Heavy Harmonies: robots.txt ambiguo | data/fuentes.yaml | prueba con el archivo de muestra de hoy y con una versión sin `Allow` | pendiente |
| N9.81-F1-05 | F1-05: Heavy Harmonies: discos que solo vienen de una fuente prohibida | data/fuentes.yaml | `validar` falla si hay discos cuyo único origen está `prohibida` | pendiente |
| N9.81-F1-06 | F1-06: `http.py`: respetar `Crawl-delay` del robots.txt | data/config.yaml, scraper/http.py | prueba con robots de muestra y con `peticiones.intervalos` | pendiente |
| N9.81-F1-07 | F1-07: PopMatters: tratar 406 como bloqueo y corregir la nota del YAML | data/fuentes.yaml | prueba de `es_bloqueo(406, …)` y estado «bloqueada» en la carga | en_curso |
| N9.81-F1-08 | F1-08: Glide: guardar qué recibió la Action y averiguar por qué sale vacía | data/fuentes.yaml | `estado_fuentes.detalle` de `glide` no vacío si hay 0 items | pendiente |
| N9.81-F1-10 | F1-10: Lector `wp_rest` genérico | scraper/lectores.py | prueba con respuesta guardada y paridad con el lector RSS sobre 100 titulares | en_curso |
| N9.81-F1-09 | F1-09: Whiskey Riff: leer por REST con fecha y filtro | data/fuentes.yaml | items con fecha < 15-mar-2026 > 0 y peticiones ≤ 60 (cálculo: 14,7 entradas/día × 711 días de ventana ≈ 10.450 entradas ⇒ ≈ 105 peticiones sin `search`; con `search=album` bastantes menos, sin medir) | en_curso |
| N9.81-F1-11 | F1-11: `scm_resenas` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F1-12 | F1-12: `scm_noticias` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F1-13 | F1-13: `americanauk` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-14 | F1-14: `twangville` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F1-15 | F1-15: `klof` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F1-16 | F1-16: `americanahighways` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-17 | F1-17: `metalplanet` por REST | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F1-18 | F1-18: `twangville`: `urls` → `/category/reviews/feed/` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-19 | F1-19: `twangville`: añadir `Premiere` al `excluir` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F1-20 | F1-20: `klof`: `urls` → `/category/albums/feed/` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-21 | F1-21: `americanahighways`: `urls` → `/category/reviews/feed/` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-22 | F1-22: `scm_resenas`: `urls` → `/category/reviews/feed/` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-23 | F1-23: `getreadytorock`: leer la nota abriendo la reseña | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-24 | F1-24: `getreadytorock`: probar un feed filtrado | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-25 | F1-25: Peticiones condicionales en `http.py` | scraper/http.py | prueba con servidor simulado que da 304 y registro de «304» en `estado_fuentes` | en_curso |
| N9.81-F1-26 | F1-26: Angelic Warlord: saltar si no cambió | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-27 | F1-27: `scm_radar`: descubrir la URL del año siguiente | data/fuentes.yaml | prueba con año simulado; aviso en `validar` si falta la URL del año en curso | pendiente |
| N9.81-F1-28 | F1-28: `scm_radar`: avisar si falta un marcador `desde`/`hasta` | data/fuentes.yaml | prueba con página sin marcador: estado «aviso». 1 paso (aplicable a `pauseandplay`, `heavyharmonies`) | pendiente |
| N9.81-F1-29 | F1-29: `scm_radar`: quitar duplicados entre sus 3 páginas | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-30 | F1-30: `estado_fuentes`: guardar items únicos y duplicados | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-31 | F1-31: Wikipedia: saltar páginas sin cambios con `revid` de la API | data/fuentes.yaml | prueba con mismo `revid` = 0 descargas | pendiente |
| N9.81-F1-32 | F1-32: Pause & Play: semanas hasta el inicio de la ventana | data/fuentes.yaml | fecha mínima ≤ ventana o motivo documentado | pendiente |
| N9.81-F1-33 | F1-33: Loudwire: no releer el calendario del año cerrado en el incremental | data/fuentes.yaml | incremental con 2 páginas y mismos discos | pendiente |
| N9.81-F1-34 | F1-34: Loudwire: decidir sobre la cláusula de términos «(h) automated use … prohibited» | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-35 | F1-35: Holler: tratar como obsoleta | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-36 | F1-36: Comprobación `frescura_fuente` en `validar` | data/fuentes.yaml | falla con holler hoy | pendiente |
| N9.81-F1-37 | F1-37: `estado_fuentes`: distinguir «vacía» de «sin coincidencias» | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-38 | F1-38: No Depression: medir y mejorar las 130 menciones sin artista/título | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-39 | F1-39: Fireworks: leer números anteriores | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-40 | F1-40: MelodicRock: medir si hay archivo paginado | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-41 | F1-41: CST: añadir `files/rss/cdreviews.xml` como fuente de reseñas | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-42 | F1-42: Muestras guardadas de HTML y prueba de patrón para las fuentes `texto` | data/fuentes.yaml | el parser frente a cambios de la web (hoy solo se ve en la carga) | pendiente |
| N9.81-F1-43 | F1-43: Alerta por caída de items respecto a la carga anterior | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-44 | F1-44: `americanauk`: abrir solo las reseñas sin nota | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-45 | F1-45: Documentar los vetos de IA en `robots.txt` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-46 | F1-46: Guardar los términos de uso de cada fuente | nuevo:data/revision_terminos.csv | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-47 | F1-47: `robots.txt` por fuente en `estado_fuentes` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F1-48 | F1-48: Revisión trimestral de las apagadas | data/fuentes.yaml | la comprobación falla si una apagada por robots pasa a permitir | pendiente |
| N9.81-F2-03 | F2-03: Lector `wp` (API REST de WordPress) para las fuentes WordPress | data/fuentes.yaml | el lector `wp` y el RSS sobre las mismas fechas dan el mismo conjunto de títulos (test con respuestas guardadas) y el nº de peticiones baja un 80 % | en_curso |
| N9.81-F2-05 | F2-05: Leer las reseñas de The Quietus | data/fuentes.yaml | lector real sobre la página guardada da ≥ 10 items con artista y título correctos, 0 en «Books»/«Live Reviews»; los items sin datos no crecen | pendiente |
| N9.81-F2-07 | F2-07: Dying Scene: titular actual | data/fuentes.yaml | sobre las 3 páginas guardadas el patrón da 2 items y 0 falsos (los «DS Show Review»/«Book Club» no entran) | pendiente |
| N9.81-F2-08 | F2-08: Blabbermouth: medir y decidir | data/fuentes.yaml | informe con las 20 muestras y la decisión en `fuentes.yaml` | pendiente |
| N9.81-F2-11 | F2-11: Leer las tiendas Shopify por `products.json` | data/fuentes.yaml | mismos discos distintos que hoy (21/11/30) más fecha en todos; sin merchandising | pendiente |
| N9.81-F2-12 | F2-12: Deduplicar variantes de un mismo disco en el lector | data/fuentes.yaml | 64→21, 30→11, 49→30 | pendiente |
| N9.81-F2-13 | F2-13: Frontiers y otras tiendas: descartar en origen lo anterior a la ventana | data/fuentes.yaml | descartes «no es nuevo» de `frontiers` ≤ 3 en la siguiente carga | pendiente |
| N9.81-F2-14 | F2-14: Any Decent Music: fecha | data/fuentes.yaml | ≥ 90 % con fecha | pendiente |
| N9.81-F2-16 | F2-16: The Line of Best Fit (reseñas): duplicados | data/fuentes.yaml | 537 items | pendiente |
| N9.81-F2-17 | F2-17: The Line of Best Fit (reseñas): artista y título exactos | data/fuentes.yaml | ≥ 80 % de las 537 como candidato con artista, título y fecha | pendiente |
| N9.81-F2-20 | F2-20: Angry Metal Guy: nota desde la etiqueta numérica | data/fuentes.yaml | ≥ 1.050 de 1.107 reseñas de AMG con nota; prueba con 5 casos reales | pendiente |
| N9.81-F2-21 | F2-21: Revisar los términos de uso de las 27 webs y guardarlo como dato | nuevo:data/revision_terminos.csv, scraper/validar.py | comprobación en `validar.py` que falla si falta una fuente | pendiente |
| N9.81-F2-22 | F2-22: Contadores de acierto por fuente y alarma | scraper/validar.py | comprobación nueva en `docs/validacion.md`; con las páginas guardadas hoy debe señalar a esas 4 | pendiente |
| N9.81-F2-24 | F2-24: Bandcamp Daily: llegar al inicio de la ventana | data/fuentes.yaml | fecha mínima de `lecturas/bandcampdaily.json` ≤ 2025-01-15; la carga larga se hace una sola vez y luego es incremental | pendiente |
| N9.81-F2-26 | F2-26: Radar Deezer: priorizar artistas por rendimiento | data/fuentes.yaml | peticiones por carga −50 % sin perder discos (comparación con una carga completa) | pendiente |
| N9.81-F2-28 | F2-28: Radar MusicBrainz: descubrir artistas por etiqueta | data/fuentes.yaml | informe de la medición y, si procede, aumento de discos nuevos con 0 falsos de otro género | pendiente |
| N9.81-F2-29 | F2-29: Comprobar robots.txt cada semana | scraper/validar.py | informe en `docs/validacion.md`, falla si alguna URL queda prohibida | pendiente |
| N9.81-F2-30 | F2-30: Alarma de frescura | data/fuentes.yaml | la alarma salta hoy para `regen`, `dyingscene` y `silverlining` | pendiente |
| N9.81-F3-05 | F3-05: `yearendlists`: caché permanente de listas cerradas | data/fuentes.yaml | segunda lectura sin peticiones a esas URLs | pendiente |
| N9.81-F3-06 | F3-06: `yearendlists`: limitar años a la ventana + 1 año de contexto | data/fuentes.yaml | `listas_anuales.json` conserva los años históricos que ya tenga (no borra) | pendiente |
| N9.81-F3-10 | F3-10: `folking` y `beatsperminute`: URL final sin `www` | data/fuentes.yaml | `estado_fuentes` sin redirecciones | en_curso |
| N9.81-F3-11 | F3-11: Peticiones condicionales (`ETag`/`If-Modified-Since`) en `http.py` | scraper/http.py | test con servidor simulado | en_curso |
| N9.81-F3-12 | F3-12: Cachear los 404 de años aún no publicados | data/fuentes.yaml | segunda lectura sin repetirlas | en_curso |
| N9.81-F3-13 | F3-13: `scm_nominados`: `desde: 2025` | data/fuentes.yaml | 0 404 en `detalle` | en_curso |
| N9.81-F3-14 | F3-14: `holler_mejores`: `desde: 2025` | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | en_curso |
| N9.81-F3-15 | F3-15: `scm_esenciales`: revisar el año 2020 (94 items) y no pedir 2026 antes del 1-dic | data/fuentes.yaml | máximo 25 items por año en `validar` o se justifica | pendiente |
| N9.81-F3-18 | F3-18: `bpm_mejores`: recuperar los 2 que faltan | data/fuentes.yaml | 50 items | pendiente |
| N9.81-F3-19 | F3-19: Validar el tamaño esperado de cada lista | data/fuentes.yaml | `validar` | pendiente |
| N9.81-F3-20 | F3-20: Descubrir la URL anual por sitemap | data/fuentes.yaml | encuentra la entrada de 2025 sin URL escrita | pendiente |
| N9.81-F3-21 | F3-21: `scm_esenciales`, `scm_nominados`, `holler_mejores` y demás con plantilla de año: no pedir el año en curso antes de su mes de publicación | data/fuentes.yaml | sin 404 del año en curso | pendiente |
| N9.81-F3-22 | F3-22: `paste_mejores`: apagar y sonda mensual | data/fuentes.yaml | `validar` sin «bloqueada» permanente | pendiente |
| N9.81-F3-25 | F3-25: `ucr_lanzamientos`: pedir `{año+1}` desde el 1-nov | data/fuentes.yaml | aparecen items de enero del año siguiente cuando exista la página | pendiente |
| N9.81-F3-26 | F3-26: `ucr_lanzamientos`: no depender de la frase `texto.desde` | data/fuentes.yaml | prueba con la página sin la frase | pendiente |
| N9.81-F3-33 | F3-33: `radar_deezer`: paralelizar y bajar el intervalo a lo permitido | data/fuentes.yaml | tiempo medido de la lectura, 0 respuestas 429 | pendiente |
| N9.81-F3-34 | F3-34: `radar_deezer`: no gastar 58 % de las peticiones en vecinos de bajo rendimiento | data/fuentes.yaml | mismo número de discos nuevos con menos peticiones | pendiente |
| N9.81-F3-35 | F3-35: `radar_deezer`: escalonar el refresco de `relacionados` | data/fuentes.yaml | ninguna ejecución renueva más del 15 % | pendiente |
| N9.81-F3-36 | F3-36: `radar_deezer`: homónimos | data/fuentes.yaml | baja del 14 % medido | pendiente |
| N9.81-F3-39 | F3-39: `radar_musicbrainz`: contar peticiones reales y no solo tramos | data/fuentes.yaml | `estado_fuentes` con cifra real | pendiente |
| N9.81-F3-40 | F3-40: `radar_musicbrainz`: volcado JSON de release-group | data/fuentes.yaml | mismos discos o más con 0 llamadas | pendiente |
| N9.81-F3-41 | F3-41: `radar_musicbrainz`: etiquetas de disco para todos los géneros | data/fuentes.yaml | discos nuevos medidos en una semana | pendiente |
| N9.81-F3-46 | F3-46: Cifras de `docs/arquitectura.md` §8 sin respaldo | data/fuentes.yaml | un fichero por carga | pendiente |
| N9.81-F3-47 | F3-47: Listas anuales: no releer cada día | data/fuentes.yaml | segunda ejecución del día no pide esas páginas | pendiente |
| N9.81-F2-04 | F2-04: Peticiones condicionales (`ETag` / `If-Modified-Since`) en `http.py` | scraper/http.py | prueba con servidor simulado que responde 304; contador de «304» en `estado_pipeline.json` | en_curso |
| N9.81-F2-06 | F2-06: «Album of the Week» de The Quietus | data/fuentes.yaml | test con 3 titulares reales guardados | pendiente |
| N9.81-F2-09 | F2-09: Silver Lining: titulares sin comillas | data/fuentes.yaml | sobre los 54 titulares guardados da ≥ 14 de 17 correctos y 0 falsos positivos | pendiente |
| N9.81-F2-10 | F2-10: Silver Lining: fecha de salida desde el titular | data/fuentes.yaml | `exactitud` de `silverlining` ≥ 0,5 en la siguiente carga | pendiente |
| N9.81-F2-15 | F2-15: Any Decent Music: duplicados por URL | data/fuentes.yaml | 16 items | pendiente |
| N9.81-F2-18 | F2-18: The Line of Best Fit (reseñas): parar al llegar a lo ya visto | data/fuentes.yaml | peticiones medidas por carga ≤ 3 en una semana normal | pendiente |
| N9.81-F2-19 | F2-19: Stereogum: URL canónica y menciones perdidas | data/fuentes.yaml | sin redirecciones en el registro de peticiones; lista de los 8 con su causa | pendiente |
| N9.81-F2-23 | F2-23: Line of Best Fit calendario: nombre limpio | data/fuentes.yaml | 0 items con `[` en `artista` en `lecturas/lineofbestfit.json` | pendiente |
| N9.81-F2-25 | F2-25: Radar Deezer: respuestas más pequeñas | data/fuentes.yaml | mismos items que con `limit=50` en esos 30 artistas | pendiente |
| N9.81-F2-27 | F2-27: Radar ListenBrainz: guardar el embudo | data/fuentes.yaml | campo presente y gráfica en `docs/informe.md` | pendiente |
| N9.81-F2-31 | F2-31: `punkrocktheory`: decidir | data/fuentes.yaml | test que exige `nota` en toda fuente con `activa: false` | pendiente |
| N9.81-F2-32 | F2-32: Psychedelic Baby: patrón «Ahead of New Album» | data/fuentes.yaml | test con 3 titulares reales (2 positivos, 1 negativo) | pendiente |
| N9.81-F3-07 | F3-07: `yearendlists`: aprovechar el uuid de `/albums/` | data/fuentes.yaml | porcentaje de aciertos medido y guardado en un test | pendiente |
| N9.81-F3-08 | F3-08: `yearendlists`: usar la señal «número de listas» | data/fuentes.yaml | `validar` comprueba que se rellena | pendiente |
| N9.81-F3-23 | F3-23: `hh_mejores`: quitar 2016–2018 y documentar la decisión | data/fuentes.yaml | sin «prohibida» por años que ni dan datos | pendiente |
| N9.81-F3-24 | F3-24: Comprobar la regla de robots con la «token» del producto | data/fuentes.yaml | informe de qué webs cambian de estado, sin cambiarlas | pendiente |
| N9.81-F3-27 | F3-27: `escape`: revisar el patrón y usar `If-Modified-Since` | data/fuentes.yaml | items recuperables medidos (1 de ~36 «COMING» hoy) | pendiente |
| N9.81-F3-28 | F3-28: `burningminds_aor`: medir la página y buscar histórico/RSS | data/fuentes.yaml | items por carga > 4 o justificación | pendiente |
| N9.81-F3-29 | F3-29: `rmr_*`: probar listas mensuales de `print_chart` | data/fuentes.yaml | una muestra guardada y un `lector` nuevo si compensa | pendiente |
| N9.81-F3-30 | F3-30: `rmr_bluesrock`: añadir la columna género al patrón | data/fuentes.yaml | `genero` relleno | pendiente |
| N9.81-F3-31 | F3-31: `shfl`, `synthpopfanatic_mejores`, `postpunk_mejores`: tests con muestra guardada | data/fuentes.yaml | Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada | pendiente |
| N9.81-F3-37 | F3-37: `radar_deezer`: probar `/editorial/{genre}/releases` y `/chart` | data/fuentes.yaml | muestra guardada y discos nuevos medidos | pendiente |
| N9.81-F3-42 | F3-42: Separar el origen real de la etiqueta `radar_musicbrainz` | data/fuentes.yaml | `solo` por fuente coherente con las lecturas | pendiente |
| N9.81-F3-43 | F3-43: `radar_listenbrainz`: leer solo las semanas nuevas | data/fuentes.yaml | la segunda lectura pide 2–3 semanas, no 16 | pendiente |
| N9.81-F3-44 | F3-44: `wikipedia`: no pedir las páginas que dan 404 cada vez | data/fuentes.yaml | 0 404 | en_curso |
| N9.81-F3-45 | F3-45: `wikipedia`: probar la API de `wikitext` | data/fuentes.yaml | mismo número de discos | pendiente |
| N9.82-B1 | Página estática por artista a/<clave>.html (10.642 ficheros) y datos ligeros por artista: hecho en código; falta publicar y medir en la web publicada | scraper/web/, site/js/, tests/test_web_artista.py | python -m scraper.verificacion marca ✓ y rendimiento.cjs --url sobre la publicada: ?artista= directo ≤260 KB | hecha |
| N9.95 | Lector wp_rest: recoger la portada (portada_rss) y filtrar por categoría por nombre; luego pasar americanauk y americanahighways | scraper/lectores.py, data/fuentes.yaml | Prueba con respuesta WP de ejemplo con imagen destacada; las dos fuentes mantienen sus carátulas | en_curso |
| N9.96 | Página de artista: no cargar la previa de portadas (85 KB) ni todo el listado cuando el artista no existe (1,8 MB) | site/js/, site/index.html, scraper/web/ | Medido con rendimiento.cjs: ?artista= directo ≤150 KB y artista inexistente ≤260 KB | hecha |
| N9.97 | sitemap.xml con las páginas de artista y «Compartir» comparte a/<clave>.html | scraper/web/, site/js/ | Prueba: el sitemap lista todas las claves y el botón compartir devuelve la URL estática | hecha |
| N9.98 | Contador «Filtros · N» en el botón de filtros | site/js/, site/styles.css | Bloque de web.mjs: con 2 filtros activos el botón dice «Filtros · 2» y mide ≥24 px | hecha |
| N9.99 | validar: aviso si hay discos con versión de reglas vieja (version_reglas) y si el % de aciertos de caché baja | scraper/validar.py | Prueba con datos simulados: aviso con versión vieja; ok con versión actual | en_curso |
| N9.100 | Créditos completos del disco (productor, músicos, estudio) con las relaciones de MusicBrainz (gratis) y mostrarlos en la ficha | scraper/enriquecer.py, scraper/musicbrainz.py, site/js/ | Prueba con respuesta de MusicBrainz de ejemplo y bloque de web.mjs: la ficha muestra productor y músicos cuando existen | pendiente |
| N9.101 | Persistencia real: base de datos (SQLite/DuckDB) como almacén único de la carga; git deja de guardar datos de trabajo. JSON solo como exportación para la web. | scraper/almacen.py, scraper/pipeline.py, docs/arquitectura.md | Una carga de humo escribe y lee todo desde la base; git de datos no contiene cachés ni candidatos; las consultas de validar tardan menos que con JSON. | pendiente |
| N9.102 | Auditoría y rediseño por fases: para cada fase y para la arquitectura global, qué hace el código, qué se usa de verdad (código muerto, datos sin leer), qué debería hacer y el rediseño propuesto con plan de migración. | docs/arquitectura.md, scraper/pipeline.py | Cada fase tiene en arquitectura.md su sección de auditoría con medidas (qué se lee, qué se escribe, qué no se usa) y su rediseño; lo comprueba tests/test_docs.py. | en_curso |
| N9.102-2.1 | Etiquetas nuestras marcadas «ninguno» por error pasan a genérica de familia. | datos:data/mapeo_etiquetas.csv, scraper/mapear.py | Prueba: ninguna genérica queda «ninguno» y baja el número de discos sin subgénero. | pendiente |
| N9.102-2.2 | Mapeo de etiquetas con columnas tipo y confianza. | scraper/clasificar.py, scraper/mapear.py, scraper/etiquetas_llm.py | Lectura retrocompatible; lo del LLM con confianza < 0,6 se rehace. | pendiente |
| N9.102-2.3 | Guardar evidencia y motivo_sin_subgenero en cada disco. | scraper/clasificar.py | Mismos subgéneros que antes en los 13.013 discos. | pendiente |
| N9.102-2.4 | Contrato en validar: evidencia y motivo obligatorios. | scraper/validar.py | Comprobación nueva en verde. | pendiente |
| N9.102-2.5 | Política de clasificación a data/clasificacion.yaml y calibración con la muestra. | data/clasificacion.yaml, scraper/clasificar.py | Cambiar un peso cambia el resultado; desvío de calibración ≤ 0,15. | pendiente |
| N9.102-2.6 | Modelo de fuentes distintas detrás del interruptor modelo: puntos|evidencias. | scraper/clasificar.py | El modelo nuevo llega a ≥ 85 % en la muestra (hoy 78,2 %). | pendiente |
| N9.102-2.7 | Ampliar la muestra de referencia a 300 filas estratificadas. | data/revision_clasificacion.csv, scraper/validar.py | Al menos 5 filas por subgénero y acierto por familia. | pendiente |
| N9.102-2.8 | Una sola cifra de cobertura de reseñas con desglose por familia. | scraper/validar.py | discos_con_resena_pct (hoy 44,1 %, objetivo ≥ 55 %). | pendiente |
| N9.102-2.9 | Medir sin red qué fuentes de reseña ganarían cuántos de los 7.277 discos sin reseña. | scraper/resenas.py | Tabla fuente → discos ganados. | pendiente |
| N9.102-2.10 | Agregadores: leer los 918 discos con agregador y añadir otros con robots.txt permitido; si hay captcha, parar y avisar. | scraper/resenas.py, data/config.yaml | Más de 191 reseñas de agregador y ningún bloqueo. | pendiente |
| N9.102-2.11 | Quitar Last.fm e iTunes inertes y subir la cobertura de etiquetas de Discogs. | scraper/enriquecer.py, data/config.yaml | Etiquetas de Discogs en más del 17 % de los discos. | pendiente |
| N9.102-2.12 | Borrar llm.py y migrar_taxonomia.py con sus pruebas. | scraper/llm.py, scraper/migrar_taxonomia.py, tests/ | Pruebas verdes en GitHub. | pendiente |
| N9.102-4.1 | Presupuesto automático de la web (peso, nodos, imágenes) y medida del buscador con un caso con resultados. | tests/e2e/fluidez.cjs, tests/e2e/web.mjs | Falla si la primera pantalla supera 150 KB, hay más de 1.500 nodos tras 3 scrolls o una imagen pesa más de 120 KB; «wilco» devuelve ≥ 1 resultado en ≤ 200 ms. | en_curso |
| N9.102-4.2 | Hosts de imagen cerrados y portada propia redimensionada (quita ~1 MB de Próximos). | scraper/web/, site/js/ | Ninguna imagen > 120 KB en el recorrido; prueba que falla si aparece un host de portada nuevo. | pendiente |
| N9.102-4.3 | Vistas hermanas que no se destruyen al cambiar de sección o volver con «Atrás». | site/js/, site/index.html, site/styles.css | Volver a la lista crea 0 imágenes nuevas y conserva el scroll. | hecha |
| N9.102-4.4 | primera.json incrustado en el HTML (24 discos, 6 campos). | scraper/web/, site/index.html, site/js/ | Primera pantalla completa sin JS y ≤ 150 KB hasta ella. | en_curso |
| N9.102-4.5 | Ficha por disco (d/<id>.json) y reutilizar la portada de la tarjeta. | scraper/web/, site/js/ | Abrir ficha = 1 petición JSON ≤ 6 KB y 0 portadas nuevas. | en_curso |
| N9.102-4.6 | Partir app.js en módulos ES con import() por pantalla. | site/js/, site/sw.js | JS inicial ≤ umbral fijado en la tarea 1. | pendiente |
| N9.102-4.7 | Ventana de tarjetas del listado (quita las lejanas, huecos de altura conocida). | site/js/, site/styles.css | ≤ 1.500 nodos tras 3 scrolls; sin saltos de scroll. | en_curso |
| N9.102-4.8 | Artista con portada y nota por álbum, orden por año y «mejor valorado». | site/js/, site/styles.css, scraper/web/ | ?artista= ≤ 80 KB y las 12 primeras filas con portada visible. | pendiente |
| N9.102-4.9 | Índice anual en columnas y Lo mejor paginado; buscar.json mínimo bajo demanda. | scraper/web/, site/js/ | Lo mejor ≤ 40 KB y ≤ 50 imágenes; buscador sin bajar el índice grande. | hecha |
| N9.102-4.10 | CSS por pantalla y borrado de lo que la cobertura confirme muerto. | site/styles.css, site/index.html | Cobertura en 3 anchos; tamaño máximo de CSS como prueba. | pendiente |
| N9.102-4.11 | View Transitions entre ficha, artista y lista con respaldo y prefers-reduced-motion. | site/js/, site/styles.css | Sin destellos por fotogramas en el cambio de pantalla (fluidez.cjs). | pendiente |
| N9.102-1a | Medir antes de tocar: que una carga escriba metricas_carga.json real y que busqueda_inversa guarde su caché y resumen en datos. | scraper/pipeline.py, scraper/busqueda_inversa.py, data/config.yaml | La próxima carga deja metricas_carga.json y cache/busqueda_inversa.json en datos. | pendiente |
| N9.102-1b | Crear scraper/almacen.py (DuckDB, esquema versionado, escritura por lotes); misma pieza que N9.101. | scraper/almacen.py, tests/test_almacen.py | Insertar 10.000 filas, cortar a mitad y reabrir sin pérdida. | pendiente |
| N9.102-1c | La caché HTTP pasa a la tabla pagina con la misma firma de Navegador.get. | scraper/http.py | tests/test_http.py pasa sin cambios; 1 fichero en lugar de 127.357. | pendiente |
| N9.102-1d | musicbrainz.py sobre mb_rg, mb_artista y consulta con una sola regla de caducidad por servicio. | scraper/musicbrainz.py, data/config.yaml | Misma salida que con JSON sobre 500 discos de muestra. | pendiente |
| N9.102-1e | Volcado de release-group a la tabla mb_universo (workflow mensual); emparejar primero en local; borrar volcado_mb.py; radar desde la tabla. | .github/workflows/universo.yml, scraper/radar.py, scraper/musicbrainz.py | Medir % de discos resueltos en local y llamadas a la API antes y después. | pendiente |
| N9.102-1f | criticas y busqueda_inversa solo insertan en resena; punto_control reducido a SIGTERM → cerrar y salir con 75. | scraper/criticas_wikipedia.py, scraper/busqueda_inversa.py, scraper/punto_control.py | Las dos fases a la vez sobre la misma tabla sin pisarse. | pendiente |
| N9.102-1g | Partir recoger.main en leer, unir y decidir; separar descargar de interpretar en los lectores. | scraper/recoger.py, scraper/lectores.py | Cambiar un regex de una fuente relee 0 páginas. | pendiente |
| N9.102-1h | Sacar candidatos_io.py y cache/* de git y mover las 7 fuentes inactivas a fuentes_candidatas.yaml. | scraper/candidatos_io.py, data/config.yaml, data/fuentes.yaml, tests/test_separacion_codigo_datos.py | datos no crece tras una carga; el JSON de la web sale igual. | pendiente |
| N9.102-1i | Informar de las menciones sin pareja (75 %) por fuente y decidir qué fuentes de noticias se mantienen. | scraper/recoger.py, data/fuentes.yaml | El informe lista por fuente menciones emparejadas y sin pareja. | pendiente |
| N9.102-P1 | Medir la viabilidad: importar los JSON actuales a SQLite en local y medir tamaño comprimido, tiempo de carga y consultas de validar; medir el historial de datos. | docs/arquitectura.md | La sección N9.102-3 tiene los números y decide Releases frente a rama almacen. | pendiente |
| N9.102-P2 | Crear scraper/almacen.py (esquema, migraciones, caché clave-valor, exportar a JSON) y data/contratos.yaml con exigir/verificar por fase. | scraper/almacen.py, data/contratos.yaml, tests/test_almacen.py | Ida y vuelta de discos.json con el mismo hash; un contrato incumplido para la fase. | pendiente |
| N9.102-P3 | Mover las cachés (cache/*.json y cache/http) a la tabla cache del almacén. | scraper/http.py, scraper/musicbrainz.py, scraper/punto_control.py | Con un servidor falso la segunda llamada no sale a la red y la caducidad funciona. | pendiente |
| N9.102-P4 | Candidatos, discos y descartados pasan a tablas (con hijas para canciones, enlaces y reseñas) con doble escritura al JSON. | scraper/recoger.py, scraper/enriquecer.py, scraper/clasificar.py, scraper/candidatos_io.py | En una carga de humo, discos queda idéntico por las dos vías. | pendiente |
| N9.102-P5 | artistas, portadas, informe, referencias y auditoría leen y escriben el almacén; artistas se separa en cuatro trabajos con su contrato. | scraper/artistas.py, scraper/portadas.py, scraper/informe.py, scraper/referencias.py, scraper/auditoria.py, scraper/util.py | Resultados iguales a los de JSON sobre la muestra; pruebas de artistas y portadas en verde. | pendiente |
| N9.102-P6 | Partir web.py en un paquete exportar/ que lee solo del almacén y escribe en una carpeta de construcción; publicar.yml baja el almacén y construye. | scraper/web/, nuevo:scraper/exportar/, .github/workflows/publicar.yml | web.mjs y vivo.mjs verdes y diff de site/ sin diferencias de contenido. | pendiente |
| N9.102-P7 | pipeline.py solo orquesta; estado en tabla ejecucion; almacen.subir/bajar a Releases con rama almacen de respaldo sustituyen git_guardar y punto de control; semanal.yml restaura y sube el almacén. | scraper/pipeline.py, scraper/punto_control.py, .github/workflows/semanal.yml | Prueba de corte durante la subida y la de P8. | pendiente |
| N9.102-P8 | Prueba «cortar en cada fase y reanudar»: 14 fases × 3 puntos con SIGTERM y SIGKILL sobre una base de muestra. | nuevo:tests/test_reanudar.py, nuevo:tests/fixtures/almacen_muestra.db | El almacén final es idéntico por hash al de una ejecución sin cortes y ninguna fase hecha se repite. | pendiente |
| N9.102-P9 | pruebas.yml y publicar-rama.yml usan la base de muestra en lugar de superponer 20.000 ficheros; se quita unir_main del flujo. | .github/workflows/pruebas.yml, .github/workflows/publicar-rama.yml | Las pruebas corren sin fetch datos y la fusión automática sigue funcionando. | pendiente |
| N9.102-P10 | Quitar la doble escritura y borrar JSON de datos, ~19.000 ficheros derivados de site/ en datos, unir_main, candidatos_io, probar y ramas.sincronizar; reiniciar datos como rama sin historial. | scraper/, data/config.yaml, tests/test_separacion_codigo_datos.py | Ningún JSON de datos ni site/data en commits nuevos y la rama datos tiene menos de 2.000 ficheros. | pendiente |
| N9.102-P11 | Partir validar.py en un paquete validar/ por capa con las comprobaciones como consultas. | nuevo:scraper/validar/ | Mismo validacion.json antes y después y menor tiempo de ejecución. | pendiente |
| N9.102-P12 | Revisar docs/referencias, estado-del-arte y capturas: qué hace falta en la rama; corregir el comentario obsoleto de data/candidatos en config.yaml; revisar mejoras.py y verificacion.py. | data/config.yaml, .gitignore | La rama datos no contiene copias de referencias externas y test_docs.py sigue verde. | pendiente |
| N9.103 | Segunda auditoría a fondo por fase (7 bloques, línea a línea, con datos reales y requisitos): qué hace cada módulo, qué se usa, qué debería hacer, brechas frente a docs/requisitos.md, rediseño con orden de migración; más una síntesis de arquitectura global. | docs/arquitectura.md | Cada fase tiene en arquitectura.md su sección N9.103-x con tabla función a función, brechas con requisitos, medidas reales y rediseño; la síntesis cruza fases y lista contratos y cuellos de botella. | en_curso |
| N9.104 | Portadas propias: servir desde nuestro dominio una portada webp pequeña (≈250 px, ≤12 KB) de cada disco de la ventana en lugar de la de Deezer (mediana 688 ms frente a 252 ms medido a 4G emulado); la misma en ficha, parecidos y artista; sin parpadeo al recargar (primera.json en el HTML, N9.102-4.4). | scraper/portadas.py, scraper/web/, site/js/ | tests/e2e/fluidez.cjs: en scroll rápido móvil la mediana de carga de portada ≤ 300 ms y 0 portadas sin pintar a los 250 ms; ficha y artista igual; medida repetida en la web publicada. | en_curso |
| N9.103-2.1 | Métricas reales por servicio (hallados, no hallados, 4xx/5xx, aciertos del volcado, tiempo) y subir metricas_carga.json a datos. | scraper/musicbrainz.py, scraper/enriquecer.py, scraper/pipeline.py | Prueba de contadores y fichero presente tras una carga. | en_curso |
| N9.103-2.2 | Quitar iTunes y Last.fm (aportan 0). | scraper/enriquecer.py, data/config.yaml | Pruebas verdes y sin rastro de ambos. | pendiente |
| N9.103-2.3 | etiquetas_extra acumulativa e idempotente (hoy se rehace de cero y el disco pierde etiquetas si TheAudioDB llega a su tope). | scraper/enriquecer.py | Dos pasadas con tope de TheAudioDB distinto dan lo mismo. | en_curso |
| N9.103-2.4 | Arreglar la relectura de canciones de Deezer (0 de 13.556 con popularidad) y comprobar si existe rank. | scraper/enriquecer.py | Segunda pasada sin llamadas. | pendiente |
| N9.103-2.5 | Alimentar y comprobar los créditos del disco (N9.100): hoy 0 de 16.128. | scraper/musicbrainz.py | Al menos 90 % de 300 discos con la clave creditos. | pendiente |
| N9.103-2.6 | Medir el volcado de MusicBrainz en datos reales y decidir si se mantiene. | scraper/volcado_mb.py, .github/workflows/volcados.yml, scraper/validar.py | Cifra de aciertos locales en docs/validacion.md. | pendiente |
| N9.103-2.7 | Conjunto de 300 pares de prueba de emparejado con comprobación semanal. | nuevo:data/revision_emparejado.csv, scraper/validar.py | Precisión ≥ 98 %. | pendiente |
| N9.103-2.8 | Procedencia por campo en el almacén. | scraper/almacen.py, data/contratos.yaml, scraper/enriquecer.py, scraper/recoger.py | Cada campo publicado tiene su origen. | pendiente |
| N9.103-2.9 | Emparejar por identificador antes que por texto (Deezer, Bandcamp, Discogs ya vienen de MusicBrainz). | scraper/enriquecer.py, scraper/bandcamp.py | 30 % menos búsquedas por texto con los mismos aciertos. | pendiente |
| N9.103-2.10 | data/enriquecimiento.yaml con caducidad y topes por servicio; borrar las claves dispersas. | nuevo:data/enriquecimiento.yaml, data/config.yaml, scraper/musicbrainz.py, scraper/enriquecer.py | Cambiar un valor cambia el resultado. | pendiente |
| N9.103-2.11 | Deezer reintenta «no está» solo entre fecha−7 y fecha+14 días. | scraper/enriquecer.py | De ~5.800 a < 2.500 llamadas por carga sin perder portadas. | en_curso |
| N9.103-2.12 | Zona gris 0,80–0,86 y año, tipo y pistas en _elegir. | scraper/musicbrainz.py | Sin bajar la precisión del conjunto de pares. | pendiente |
| N9.103-2.13 | Otra vía de idioma para los 4.608 discos sin él (Bandcamp, Discogs, texto de reseña). | scraper/recoger.py, scraper/enriquecer.py | Sin idioma < 2.000. | pendiente |
| N9.103-2.14 | Cortacircuitos por servicio ante 5xx repetidos y aviso si TheAudioDB cierra su clave pública. | scraper/enriquecer.py | Prueba con 5xx simulados. | pendiente |
| N9.103-2.15 | Mover etiquetas_extra.json y bandcamp.json al almacén y borrar el volcado duplicado. | scraper/cache_almacen.py, scraper/enriquecer.py, scraper/bandcamp.py, scraper/volcado_mb.py | Pruebas verdes y ficheros fuera de datos. | pendiente |
| N9.103-5.1 | Pintar en la página del artista lo que ya produce el código (miembros, miembro de, biografía con crédito, fin, género, oyentes, alias). | site/js/, site/styles.css, scraper/web/ | web.mjs: cada bloque aparece con dato y no existe sin dato. | en_curso |
| N9.103-5.2 | Que la carga produzca parecidos_artistas.json, artistas_indice.json y bio_artistas.json en datos y validar falle si faltan. | scraper/artistas.py, scraper/validar.py | Los tres ficheros existen tras una carga. | pendiente |
| N9.103-5.3 | Una sola petición de ficha de MusicBrainz para recoger y artistas (con artist-rels): hoy ~8.118 peticiones y 2,5 h evitables. | scraper/musicbrainz.py, scraper/artistas.py | 0 peticiones a artist/ para los 8.118 ya guardados. | pendiente |
| N9.103-5.4 | Tablas de artista, campo con procedencia, discografía, fama, parecido y trabajo en el almacén, con doble escritura. | scraper/almacen.py, scraper/artistas.py | Mismos 8.118 artistas y campos que los JSON, fila a fila. | pendiente |
| N9.103-5.5 | Caducidad y fallo por campo y por trabajo, y reparto de fechas (hoy ~8.100 peticiones caducan entre el 28-ene y el 6-feb). | scraper/artistas.py, data/config.yaml | Segunda pasada sin peticiones; ninguna semana con más del 15 %. | pendiente |
| N9.103-5.6 | Identidad: todos los artistas del disco, método y confianza, y separar colaboraciones (758). | scraper/artistas.py, scraper/web/ | Colaboraciones unen discos con cada integrante; 0 mezclas de homónimos. | pendiente |
| N9.103-5.7 | Discografía completa: todos los tipos, repaginar los 62 cortados a 100 y marcar truncada. | scraper/artistas.py, scraper/web/, site/js/ | 0 artistas con exactamente 100 filas sin truncada; filtro de singles. | pendiente |
| N9.103-5.8 | Wikidata como fuente de campos de artista (inicio, fin, país, miembros, imagen) y acuerdo con MusicBrainz. | scraper/artistas.py, data/config.yaml | Acuerdo de país ≥ 95 % en 300 artistas; sube la cobertura de los 718 sin país. | pendiente |
| N9.103-5.9 | Decidir TheAudioDB: medir acierto y guardar biografía, país y año como segunda opinión, o quitarlo. | scraper/enriquecer.py, scraper/artistas.py | Tabla de acierto sobre 300 artistas y decisión escrita. | pendiente |
| N9.103-5.10 | Resolver los 2.920 nombres sin MBID con búsqueda por nombre, umbral y revisión de muestra. | scraper/artistas.py | Precisión ≥ 95 % en 100 casos; sube el 73,7 % de discos con artista identificado. | pendiente |
| N9.103-5.11 | Popularidad con fecha y distinción «sin dato» / «no preguntado»; fama de Deezer por artista. | scraper/artistas.py | Segunda pasada con 0 llamadas a ListenBrainz de disco. | pendiente |
| N9.103-5.12 | Medidas por trabajo (peticiones, segundos, caché, errores) en metrica y docs/estado.md. | scraper/artistas.py, scraper/estado.py | Cada trabajo aparece con segundos y llamadas tras una carga. | pendiente |
| N9.103-5.13 | Exportar los artistas desde el almacén y borrar los 7 JSON y el código muerto. | scraper/web/, scraper/artistas.py | site/data/artistas/* idéntico; test_separacion_codigo_datos en verde. | pendiente |
| N9.103-5.14 | Comprobación de calidad por campo en validar (cobertura, caducado, discrepancia). | scraper/validar.py, data/requisitos.yaml | Falla si un campo supera su caducidad en más del 10 %. | pendiente |
| N9.103-6.1 | Arreglar og:image y la imagen del RSS (anteponer URL_WEB; hoy roto en 1.346 discos) y canonical en d/. | scraper/web/ | Ningún og:image ni imagen de RSS relativo. | hecha |
| N9.103-6.2 | Ejecutar copiar_ext con tope de tiempo (hoy nunca se ha ejecutado; 236 discos sin portada). | scraper/portadas.py | % con portada ≥ 94,5 (hoy 92,8). | pendiente |
| N9.103-6.3 | portadas con tope de tiempo real y reanudación; borrar preparar_retina y reducir_existentes (hoy caben ~150 por ejecución). | scraper/portadas.py | Con 10 s de tope no pasa de 10 s. | pendiente |
| N9.103-6.4 | Tabla portada en el almacén con ancho, alto y bytes. | scraper/almacen.py, scraper/portadas.py | Mismos 12.077 discos con portada antes y después. | pendiente |
| N9.103-6.5 | Dejar de guardar portada_alt y portada_grande (12 % del índice). | scraper/web/, site/js/ | Índice −12 % y prueba e2e de portada de respaldo en verde. | en_curso |
| N9.103-6.6 | No desplegar data/discos.json (5 MB que la web nunca pide). | scraper/web/ | site/ baja 5 MB y web.mjs en verde. | hecha |
| N9.103-6.7 | Páginas d/ con contenido real, canonical y entrada en el sitemap. | scraper/web/ | Cada d/ tiene h1 y canonical y está en el sitemap. | hecha |
| N9.103-6.8 | tests/vectores_web.json leído por pytest y por node: Python y JS no se apartan. | tests/vectores_web.json, tests/test_vectores_web.py, tests/e2e/web.mjs | Falla si Python y JS difieren en una de las 7 funciones duplicadas. | pendiente |
| N9.103-6.9 | Sacar métricas a scraper/metricas.py y partir web.main en exportadores sin globales. | scraper/web/, nuevo:scraper/metricas.py | Salida idéntica byte a byte; empezar midiendo con cProfile. | pendiente |
| N9.103-6.10 | Campo esquema en cada JSON, manifiesto.json y presupuesto de bytes por tipo de fichero. | scraper/web/ | La generación falla si un tipo se pasa de su presupuesto. | pendiente |
| N9.103-6.11 | RSS reducido (todo, familias y subgéneros grandes) con atom:link self. | scraper/web/ | site/rss ≤ 40 ficheros. | pendiente |
| N9.103-6.12 | Informe de 4 secciones desde el almacén con un apartado de cambios desde la semana pasada. | scraper/informe.py, scraper/validar.py | informe.md ≤ 8 KB y validar comprueba las 4 secciones. | pendiente |
| N9.103-6.13 | Leer Metacritic y ListenBrainz con caché de MusicBrainz en el almacén. | scraper/referencias.py | validacion.md muestra ≥ 300 discos comparables y su tasa de pérdidas. | pendiente |
| N9.103-1.1 | Guardar metricas_carga.json por servicio y por fuente (peticiones red/caché/304, segundos, bytes). | scraper/http.py, scraper/recoger.py, scraper/validar.py | Prueba de red simulada y comprobación en validar. | en_curso |
| N9.103-1.2 | Prueba de equivalencia del flujo con 15 fuentes de muestra y salida congelada (antes de tocar nada). | tests/test_recoger_equivalencia.py | Salida idéntica a la congelada. | en_curso |
| N9.103-1.3 | Partir main() de recoger en 7 funciones sin cambiar la lógica y borrar _codigo_parcial. | scraper/recoger.py | 1.2 en verde y main() < 60 líneas. | pendiente |
| N9.103-1.4 | Lecturas guardadas en la tabla cache con la huella dividida en descarga e interpretación. | scraper/recoger.py, scraper/cache_almacen.py | Cambiar un regex relee 0 páginas de la red. | pendiente |
| N9.103-1.5 | Acotar Deezer con presupuesto de peticiones y recuerdo de «sin novedades» por artista. | scraper/radar.py, data/config.yaml | ≤ 4.000 peticiones (hoy ~11.262) y ≥ 95 % de discos solo-Deezer retenidos. | en_curso |
| N9.103-1.6 | Aportación por fuente (discos, únicos, reseñas, menciones) y aviso tras 3 cargas con 0. | scraper/recoger.py, scraper/validar.py | Marca popmatters, glide, dyingscene y varios sellos. | pendiente |
| N9.103-1.7 | Limpiar fuentes.yaml: mover 9 inactivas a candidatas, decidir prohibidas, limitar louder por fecha, revisar whiskeyriff. | data/fuentes.yaml, data/fuentes_candidatas.yaml | Pruebas de config verdes y 0 fuentes inactivas en fuentes.yaml. | pendiente |
| N9.103-1.8 | Leer candidatos por id desde la tabla candidato y unificar el agrupador de recoger con el de consolidar. | scraper/recoger.py, scraper/consolidar.py | 0 uniones posteriores en consolidar. | pendiente |
| N9.103-1.9 | Contrato versionado de claves de Item y candidato en contratos.yaml. | data/contratos.yaml, tests/test_almacen.py | La prueba falla si cambian las claves sin versión. | pendiente |
| N9.103-1.10 | Sacar a config.yaml los números fijos del código y probar el rango de fechas por modo. | scraper/recoger.py, data/config.yaml | Acierto ≥ 90 % de descartes en 100 casos de revision_descartes.csv. | pendiente |
| N9.103-1.11 | Comprobar si el índice del volcado de MusicBrainz se usa en cargas. | scraper/volcado_mb.py | desde_volcado > 0 en la carga siguiente, o rechazada con motivo. | pendiente |
| N9.103-1.12 | artistas_de_interes una sola vez por ejecución y un solo cargar_config(). | scraper/recoger.py | Una lectura de discos.json por ejecución. | pendiente |
| N9.103-3.1 | Hacer correr la búsqueda inversa con tope bajo y dejar data/busqueda_inversa.json. | scraper/busqueda_inversa.py, data/config.yaml | El fichero existe tras una carga con resumen. | en_curso |
| N9.103-3.2 | Normalización de notas en un solo sitio y nota_10 por reseña. | scraper/criticas.py, site/js/ | Notas no convertibles < 1 % (hoy 3,9 %). | en_curso |
| N9.103-3.3 | Registro data/medios.yaml con alias, pesos y medio_id. | data/medios.yaml, scraper/criticas.py | 0 medios duplicados por disco (hoy 266). | en_curso |
| N9.103-3.4 | Fusión de reseñas por (disco, medio) con prioridad por completitud. | scraper/criticas.py | Prueba de fusión sin duplicados. | pendiente |
| N9.103-3.5 | Tablas resena, consulta_inversa y agregada en el almacén con doble escritura; corregir contrato de criticas. | scraper/almacen.py, data/contratos.yaml | Mismas reseñas que el JSON fila a fila. | pendiente |
| N9.103-3.6 | Sacar de criticas la referencia de Wikipedia y el camino «uno a uno». | scraper/criticas.py | Contrato coincide con lo que escribe. | pendiente |
| N9.103-3.7 | Búsqueda inversa por déficit (< 3 reseñas) aceptando solo reseñas. | scraper/busqueda_inversa.py | Revisión de 100 hallazgos con precisión ≥ 90 %. | pendiente |
| N9.103-3.8 | Prueba sin red de qué medio ganaría cuántos de los 7.277 discos sin reseña. | tests/test_rendimiento_medios.py | Tabla por medio en docs. | pendiente |
| N9.103-3.9 | Lectores de Pitchfork, Consequence, Clash, Sputnikmusic y NME si 3.8 los justifica (respetando robots y bloqueos). | scraper/lectores.py, data/fuentes.yaml | Cobertura sube y 0 bloqueos. | pendiente |
| N9.103-3.10 | Prueba de 3 fichas de Metacritic con Navegador; parar si hay desafío. | scraper/lectores.py | 3 fichas leídas o parada documentada. | pendiente |
| N9.103-3.11 | Una sola cifra de cobertura de reseñas sobre publicados, con desglose por familia. | scraper/validar.py, scraper/informe.py | validar muestra una sola cifra (hoy falla con 45,0 %). | en_curso |
| N9.103-3.12 | Anular N9.102-2.10 (los 918 agregadores no existen: son 15). | data/tareas.yaml | Tarea anulada con motivo. | pendiente |
| N9.103-3.13 | Ponderación por medio y nota agregada solo con ≥ 3 notas de medios distintos. | scraper/criticas.py, site/js/ | Prueba de umbral. | pendiente |
| N9.103-3.14 | Recomprobar enlaces y refrescar Wikipedia más allá de 240 días. | scraper/criticas.py | Segunda pasada sin llamadas inútiles. | pendiente |
| N9.103-7.1 | Vigilante diario independiente: datos de más de 8 días, ejecución a medias, caché sin guardar, volcado sin construir o rojo nuevo. | .github/workflows/vigilante.yml, scraper/vigilante.py, tests/test_vigilante.py | Prueba con 3 estados simulados y aviso en #30 con datos forzado a 9 días. | en_curso |
| N9.103-7.2 | Primera ejecución real de volcados.yml y medida del índice de MusicBrainz. | .github/workflows/volcados.yml | gh run list con ≥1 ejecución ok y desde_volcado > 0. | pendiente |
| N9.103-7.3 | Quitar o sustituir las ~20 falsas seguridades de validar y dar requisito a las 6 comprobaciones sueltas. | scraper/validar.py, data/requisitos.yaml, tests/test_validar.py | Ninguna comprobación devuelve ok constante. | en_curso |
| N9.103-7.4 | Regla ejecutable única con id, severidad (bloquea/vigila/info) y fase dueña; W13+ entran como vigila. | scraper/validar.py, data/requisitos.yaml, data/config.yaml | Id sin regla o regla sin id falla en pytest; la puerta cierra solo con bloquea. | en_curso |
| N9.103-7.5 | Un solo ejecutar_fase para carga, humo y pruebas; NOVEDADES_CONFIG_EXTRA en vez de reescribir config.yaml. | scraper/pipeline.py, scraper/humo.py, scraper/config.py | Con y sin humo recorre las mismas fases; no quedan .humo_original_*. | pendiente |
| N9.103-7.6 | Huella de entradas por fase, contrato de salida que para la carga, intentos con espera y tope. | scraper/pipeline.py, data/contratos.yaml | Cambiar clasificar y reanudar repite solo esa fase y las siguientes. | pendiente |
| N9.103-7.7 | Solapar criticas y busqueda_inversa tras P4. | scraper/pipeline.py | Baja el tiempo en metricas_carga.json y el hash del almacén es igual. | pendiente |
| N9.103-7.8 | CI sin repeticiones: publicar-rama reutiliza Pruebas si el SHA coincide; aviso.yml integrado. | .github/workflows/publicar-rama.yml, .github/workflows/aviso.yml | 0 ejecuciones omitidas de aviso y fusión ≥5 min más rápida. | pendiente |
| N9.103-7.9 | Cola y rama coherentes: relanzada usa la rama de origen; universo.yml usa la cola datos. | .github/workflows/semanal.yml, .github/workflows/universo.yml | Prueba en test_workflow.py y ejecución real por rama. | pendiente |
| N9.103-7.10 | Borrar mejoras.py y mejoras.yaml, meter verificacion en la puerta de hecha y unir auditoria con estado_peticiones. | scraper/mejoras.py, scraper/verificacion.py, scraper/auditoria.py | Pytest verde y una sola cifra de peticiones cumplidas. | pendiente |
| N9.103-7.11 | Escribir las 82 pruebas web: que faltan o retirar el requisito con motivo. | tests/e2e/web.mjs, data/requisitos.yaml | Sin comprobación baja de 89 a 7. | pendiente |
| N9.103-7.12 | Prueba de recorrido de la orquestación (reanudar, parcial, no crítica, --desde, fase repetida, SIGTERM/SIGKILL). | nuevo:tests/test_pipeline_recorrido.py | Las 5 rutas pasan con 3 fases falsas. | pendiente |
| N9.103-7.13 | Dividir semanal.yml en carga.yml y humo.yml y dar margen a la completa. | .github/workflows/semanal.yml | La completa acaba con ≥30 min de margen o se parte en dos encadenadas. | pendiente |
| N9.103-4.1 | Quitar el alias «R&B» de soul-blues (sostiene 478 de 519 discos; saldrían ~284 de la web). | data/clasificacion.yaml, data/taxonomia.yaml | La muestra no baja de 116/147 y se informa de los discos que salen. | en_curso |
| N9.103-4.2 | Muestra ciega de 330 filas estratificadas (≥6 por subgénero, ≥40 «fuera», columna conjunto calibración/prueba). | data/revision_clasificacion.csv, scraper/validar.py | validar falla si un subgénero tiene <6 filas. | en_curso |
| N9.103-4.3 | Métricas por subgénero y familia (precisión, recuerdo, intervalo) con desaparecidos aparte. | scraper/validar.py | validacion.json trae la tabla. | en_curso |
| N9.103-4.4 | Acuerdo entre fuentes por web, fiabilidad por fuente concreta y etiquetas_de con fuente_id. | data/fuentes.yaml, scraper/clasificar.py | Con todo a 3 la salida es igual; aviso si desvío >0,15. | pendiente |
| N9.103-4.5 | Revisar los 9 alias dudosos con 10 discos cada uno (data/revision_alias.csv). | data/revision_alias.csv, scraper/validar.py | Aviso semanal si un alias <70 % de acierto. | en_curso |
| N9.103-4.6 | Alias con calificador o marca «amplio» en la taxonomía, sin crear subgéneros. | data/taxonomia.yaml, scraper/clasificar.py | Prueba de caso y test_taxonomia verdes. | en_curso |
| N9.103-4.7 | Mapeo: no guardar las 8.527 decisiones de regla; calcular la regla al momento. | scraper/mapear.py, datos:data/mapeo_etiquetas.csv | Mismas decisiones en 13.013 discos y 0 de los 16 falsos «ninguno». | pendiente |
| N9.103-4.8 | data/propuestas_subgenero.yaml generado con recuentos (nunca crea subgéneros). | scraper/mapear.py | La lista existe y la taxonomía no cambia. | pendiente |
| N9.103-4.9 | Historial por pasada (version_reglas, acierto, cambios) y medir si clasificar_2 cambia algo. | scraper/clasificar.py, scraper/estado.py | Bloque clasificacion en estado_fuentes.json. | pendiente |
| N9.103-4.10 | Descarte sin_datos distinto de «no es nuestro», con reintento al llegar etiquetas (2.790 casos). | scraper/clasificar.py, scraper/recoger.py | Recuento por motivo y reintento probado. | pendiente |
| N9.103-4.11 | Señal de alcance para el pop de listas generalistas. | scraper/clasificar.py | De 7 «debía fuera» a ≤2 en la muestra ciega sin perder aciertos. | pendiente |
| N9.103-4.12 | Quitar el paso LLM de pago de mapear; mover _subgeneros_actuales y metricas a validar; borrar llm.py y migrar_taxonomia.py (sustituye N9.102-2.12). | scraper/mapear.py, scraper/validar.py, scraper/llm.py | Pytest verde en GitHub. | pendiente |
| N9.103-4.13 | Capas interpretar/decidir/aplicar sin cambiar la salida. | scraper/clasificar.py | Hash idéntico de subgeneros y familias en 13.013 discos. | pendiente |
| N9.103-4.14 | Modelo «evidencias» con validación cruzada (sustituye N9.102-2.6). | scraper/clasificar.py | Solo se activa si gana ≥3 puntos en la prueba ciega. | pendiente |
| N9.103-4.15 | Medir el LLM contra un humano con 200 de las 3.021 respuestas revisadas. | nuevo:data/revision_llm.csv, scraper/validar.py | La confianza del LLM sale de esa revisión. | pendiente |
| N9.105 | Estudio del estado del arte para catalogar género y subgénero de un álbum (taxonomías MusicBrainz/Discogs/Wikidata/Every Noise/AllMusic, etiquetas Last.fm/Bandcamp, audio Essentia/MTG/CLAP, LLM con evidencia, híbridos): comparar acierto sobre nuestra muestra revisada, coste cero, cobertura de discos nuevos y licencias; recomendar la mejor opción y qué cambia en data/taxonomia.yaml, mapear y clasificar. Sección nueva de docs/fuentes-y-generos.md (no documento nuevo). | docs/fuentes-y-generos.md, docs/arquitectura.md | Sección con tabla comparativa medida (≥4 opciones probadas sobre las 147+291 filas revisadas), recomendación y tareas derivadas; test_docs en verde. | en_curso |
| N9.106 | Estudio del estado del arte, desde cero, de cada fase del proyecto (recoger, enriquecer, reseñas, artistas, almacén/persistencia, orquestación/CI, web/rendimiento, validación): comparar con cómo lo resuelven hoy proyectos y servicios comparables, elegir la mejor opción por nivel y derivar tareas de rediseño. Una sección por fase en arquitectura.md/web.md. | docs/arquitectura.md, docs/web.md | Cada fase tiene tabla de alternativas con criterio medible y recomendación; tareas derivadas en data/tareas.yaml. | en_curso |
| N9.106-C1 | Medir LCP, CLS e INP en Chromium y WebKit (iPhone) con CPU ×4; no cambia nada. | tests/e2e/rendimiento.cjs | Informe con las tres métricas en ambos motores. | pendiente |
| N9.106-C2 | Medir el TTFB del HTML publicado y decidir con el dato si compensa Cloudflare Pages. | docs/web.md | Cifra de TTFB y decisión escrita. | pendiente |
| N9.106-C3 | web.py pinta las 24 primeras tarjetas como HTML estático (≤150 KB, visible sin JS). | scraper/web/, site/index.html | Visible sin JavaScript y primera pantalla ≤150 KB. | pendiente |
| N9.106-C4 | Portadas propias en WebP (tamaño medio ≤70 % del JPEG). | scraper/portadas.py, data/config.yaml | Medida de tamaño medio antes/después. | pendiente |
| N9.106-C5 | Color dominante por disco como marcador mientras carga la portada. | scraper/web/, site/js/, site/styles.css | CLS ≤0,05. | pendiente |
| N9.106-C6 | Service worker: portadas propias «caché primero» con tope de 400. | site/sw.js | Segunda visita sin peticiones de portada propia. | pendiente |
| N9.106-C7 | content-visibility con alturas medidas y «cargar más semanas» antes de W7; W7 solo si INP >200 ms. | site/js/, site/styles.css | INP medido y nodos tras 3 scrolls ≤1.500. | pendiente |
| N9.106-C8 | Registrar las condiciones de Deezer y ListenBrainz (imágenes, licencia) en fuentes-y-generos.md; si Deezer no autoriza guardar imágenes, no copiarlas. | docs/fuentes-y-generos.md | Condiciones citadas con fecha y decisión escrita. | pendiente |
| N9.106-C9 | Prueba de User-Agent con contacto genérico y de 1 petición/s en los lectores. | tests/test_http.py | La prueba falla si falta el User-Agent o se excede el ritmo. | pendiente |
| N9.106-C10 | .ics con REFRESH-INTERVAL, X-PUBLISHED-TTL, LAST-MODIFIED y SEQUENCE, y .ics por artista con próximo disco. | scraper/web/ | Prueba de formato iCal. | pendiente |
| N9.106-C11 | «Novedades de tus artistas desde tu última visita» e importar la lista de artistas desde texto. | site/js/ | Prueba e2e de ambos flujos. | pendiente |
| N9.106-C12 | «Parecidos» con datos propios y motivo visible; ordenar por oyentes de ListenBrainz solo si la licencia lo permite (tras C8). | scraper/web/, site/js/ | El motivo se ve en la ficha. | pendiente |
| N9.106-A1 | Retraso de alta: con dos volcados `release-group` consecutivos y `fresh-releases`, medir días entre fecha de salida y alta en MB; fijar `caducidad.no_hallado_dias` por ese dato (`scraper/volcado_mb.py`, informe) | docs/arquitectura.md, scraper/volcado_mb.py | tabla en este documento; la caducidad sale de `config.yaml` y una prueba lo comprueba | pendiente |
| N9.106-A2 | Probar una semana el feed de novedades de Apple y `discover_web` de Bandcamp (≤ 1/4 s, con `robots`): cuántos discos únicos aportan frente al universo | docs/arquitectura.md | informe con discos únicos/semana; si < 1 %, se descartan por escrito | pendiente |
| N9.106-A3 | Volcado de Discogs (CC0) en lugar de la API para estilos, sello y país; sin imágenes ni «datos restringidos» | docs/arquitectura.md | etiquetas Discogs en > 17 % de discos; prueba de que no se copian campos restringidos | pendiente |
| N9.106-A4 | Resolver el artículo de Wikipedia por `P436`/enlaces de MB y no solo por la lista del año (3.080 álbumes 2025+ enlazables) | docs/arquitectura.md | discos con tabla de críticas antes/después; objetivo +X puntos medido, sin cifra prometida | pendiente |
| N9.106-A5 | Medir el ahorro real de la caché condicional (ETag/If-Modified-Since): peticiones y segundos por servicio antes y después | docs/arquitectura.md | `metricas_carga.json` (N9.103-1.1); baja el nº de peticiones a red en la segunda pasada | pendiente |
| N9.106-A6 | `data/campos.yaml`: orden de fuentes por campo, licencia, caducidad y qué se puede publicar; la tabla `campo` guarda la procedencia | docs/arquitectura.md, data/campos.yaml | prueba: cada campo de `discos.json` tiene fuente y licencia; falla si falta | pendiente |
| N9.106-A7 | Corregir el motivo del rechazo de Metacritic/AOTY en `resenas.md`, N9.103-3 y `fuentes-y-generos.md` («términos/desafío», no `robots`); mantener «no usar» | docs/arquitectura.md | prueba de docs: ninguna ficha dice «bloquea robots» sin `robots` que lo diga; `robots_por_fuente` lee el real | pendiente |
| N9.106-A8 | Pesos por medio medidos («dejar uno fuera») y contracción bayesiana por familia; `k` en `config.yaml` | docs/arquitectura.md | prueba: 1 reseña de 10 < 3 de 8,5; los pesos se recalculan solos cada semana y avisan si cambian > 0,15 | pendiente |
| N9.106-A9 | Medir cuántas de las 74 fuentes traen JSON-LD `Review` o REST con reseñas, sin red nueva si hay caché | docs/arquitectura.md | tabla fuente → sí/no; decide el orden de lectores (N9.103-3.9) | pendiente |
| N9.106-A10 | Conjunto dorado de emparejado (N9.103-2.7) como condición para probar Splink; si precisión ≥ 98 % con reglas, no se adopta | docs/arquitectura.md | informe con precisión por método; sin DuckDB nuevo si no gana | pendiente |
| N9.106-A11 | Regla de tope de gasto: prohibir en CI activar exceso de caché de Actions y comprobar que no hay almacenamiento de pago | docs/arquitectura.md | prueba de workflow + `gh api` de uso de caché ≤ 10 GB en `vigilante` | pendiente |
| N9.106-A12 | Comprobar que el `User-Agent` del `Navegador` cumple: contacto, sin nombres bloqueados por `robots` (ClaudeBot, GPTBot, CCBot…), «bot» para Wikimedia | docs/arquitectura.md | `tests/test_http.py`: falla si el UA coincide con un bloqueo conocido o no lleva contacto | pendiente |
| N9.106-A13 | Probar `fresh-releases` con y sin token y registrar el cambio de reglas de MetaBrainz | docs/arquitectura.md | `estado_fuentes` marca `listenbrainz: sin_token | pendiente |
| N9.106-B1 | Migración 3 de `almacen.py`: tablas `STRICT` con columnas (`clave`, `artista`, `titulo`, `fecha`, `estado`, `familia`) + `CHECK` de estado y fecha, `json` solo para el resto; `contratos.yaml` pasa a listar columnas obligatorias | docs/arquitectura.md | N9.102-3 P4 | pendiente |
| N9.106-B2 | Política de Releases: una etiqueta por ejecución (`almacen-AAAA-MM-DD-N`), etiqueta móvil `almacen-ultimo`, se conservan las 5 últimas + 1 al mes; subida con nombre temporal y renombrado | docs/arquitectura.md | B3 | pendiente |
| N9.106-B3 | Instantánea consistente antes de subir (`VACUUM INTO`) y `integrity_check` antes de subir y tras bajar; si falla, no se sube | docs/arquitectura.md | — | pendiente |
| N9.106-B4 | Regresión de datos: tabla `metrica` (filas por estado, fuente y familia, medianas de campos rellenos) y regla de puerta «ninguna cifra baja más de X % frente a la ejecución anterior» con X en `config.yaml` y excepciones anotadas con motivo | docs/arquitectura.md | B1 | pendiente |
| N9.106-B5 | Medir las comprobaciones de `validar.py` contra el almacén (SQL) frente a cargar JSON, para decidir el orden de M8 | docs/arquitectura.md | B1 | pendiente |
| N9.106-B6 | Reducir el cron diario de reanudar a uno semanal y registrar cada vez el retraso real (`started_at` − hora programada) en `metrica` | docs/arquitectura.md | B4 | pendiente |
| N9.106-B7 | Monitor de silencio: ping al terminar una carga correcta y alerta si pasan > 36 h; requiere cuenta externa y la decide el usuario; el secreto va como secreto del repositorio | docs/arquitectura.md | decisión del usuario | pendiente |
| N9.106-B8 | Comprobación en `validar`: peso de la primera carga de la web (gzip de `inicio` + `discos.json`) y de los trozos que lee un filtro; umbral 10 MB / 30 % | docs/arquitectura.md | — | pendiente |
| N9.106-B9 | Prueba de idempotencia: ejecutar cada fase dos veces seguidas sobre la muestra y comparar el hash de las tablas | docs/arquitectura.md | N9.102-3 M6 | pendiente |
| N9.106-B10 | Alarmas de límites en `validar`: tamaño del almacén frente a 2 GiB (aviso al 70 %), paquete de Pages frente a 1 GB (aviso al 70 %), peticiones de API por ejecución frente a 1.000/h | docs/arquitectura.md | — | pendiente |
| N9.106-B11 | `contratos.yaml` con el vocabulario de ODCS (esquema, calidad, SLA) sin dependencia nueva | docs/arquitectura.md | B1 | pendiente |
| N9.105-1 | Muestra ciega nueva: 300 discos de 2026 (estratificados por familia y por si tienen o no etiquetas de MusicBrainz), etiquetados por una persona o por una vía distinta de la clasificación, y guardados con su división calibración/prueba fija (columna `conjunto`) en `data/revision_clasificacion.csv`. (Aviso: el usuario no puede revisar; etiquetará Claude con evidencia distinta de la clasificación y se marca revisor=claude; la medida es optimista.) | docs/fuentes-y-generos.md, data/revision_clasificacion.csv | `muestra_de_referencia` lee la columna; prueba: ≥ 5 discos por subgénero y 100 de ellos con origen «sin etiquetas MB». | pendiente |
| N9.105-2 | Métricas nuevas en `validar`: acierto del principal, F1 jerárquica (subgénero, grupo, familia), acierto por familia y acierto con abstención. Repite además las tablas de esta sección (script en `scraper/`, no en `docs/`). | docs/fuentes-y-generos.md | Comprobación nueva en `docs/validacion.md`; prueba con una muestra pequeña de ejemplo. | pendiente |
| N9.105-3 | Lector del volcado mensual de Discogs (CC0) y del volcado de MusicBrainz: estilos y géneros por disco y artista sin peticiones, como origen nuevo `discogs_volcado` en `data/clasificacion.yaml`. | docs/fuentes-y-generos.md, data/clasificacion.yaml | Cobertura medida sobre los 13.013 discos antes y después; acierto con la muestra N9.105-1. | pendiente |
| N9.105-4 | Juez LLM por lotes en la Action (token del plan, sin API de pago): entrada = artista, título, etiquetas por fuente y lista cerrada; salida = ≤ 3 subgéneros + confianza + etiqueta clave; solo para los discos sin acuerdo de ≥ 2 grupos de fuentes. Resultado en `evidencia` con `via: llm`; nunca crea subgéneros. | docs/fuentes-y-generos.md | Prueba con salidas simuladas (formato, ids válidos, tope de 3); medición en la muestra ciega con el juicio hecho por la Action. | pendiente |
| N9.105-5 | Modelo «híbrido» en `clasificar.py` (interruptor en `data/clasificacion.yaml`, hoy `evidencias` no implementado): regla de acuerdo de fuentes, umbral de confianza y abstención con motivo `baja_confianza`. | docs/fuentes-y-generos.md, data/clasificacion.yaml | Debe superar a producción en la muestra ciega (principal y hF) y no empeorar ninguna fila de la muestra actual sin revisión. | pendiente |
| N9.105-6 | Calibración de la confianza del LLM: tabla confianza declarada frente a acierto real, y umbral de abstención elegido en calibración y comprobado en prueba. | docs/fuentes-y-generos.md | Comprobación semanal: acierto de los discos con confianza alta ≥ 90 %. | pendiente |
| N9.105-7 | Los 1.391 discos sin subgénero (10,7 %): pasarlos por el juez (N9.105-4) y revisar a mano una muestra de 50 de lo que decida. | docs/fuentes-y-generos.md | Baja del porcentaje sin subgénero por debajo del 8 % (objetivo de N9.102-2) sin bajar el acierto de la muestra ciega. | pendiente |
| N9.105-8 | Cerrar por escrito la opción de clasificar por audio (no hay acceso a audio y los modelos son CC BY-NC-SA); no se pide nada al usuario. | docs/fuentes-y-generos.md | La sección N9.105 recoge la decisión y test_docs en verde. | pendiente |
| N9.107 | La carga de 14-dic dejó data/discos.json con 17.281 discos (antes 13.013), 474 con título en alfabeto no latino (japonés, cirílico, griego) y ids de 1 carácter ('7','x','11'): se coló música que no es en inglés y las pruebas de Pruebas fallan (id demasiado corto, índice de 5,84 MB frente a 338 B/disco, portada de 2.071 KB). Averiguar por qué entran (qué fuente, qué filtro de idioma falla), arreglar el filtro de idioma/alfabeto y la generación del id (mínimo y unicidad con alfabeto no latino), y comprobar que la web publicada no cambia hasta que esté arreglado. | scraper/recoger.py, scraper/consolidar.py, scraper/util.py, data/config.yaml | data/discos.json sin títulos en alfabeto no latino, ids de ≥3 caracteres únicos, tests/test_config_y_datos.py y fluidez verdes en Pruebas. | en_curso |
| N9.108 | Las ejecuciones de una sola fase (p. ej. clasificar,clasificar_2) fallan con ContratoIncumplido: la tabla candidato no existe porque los candidatos solo viven en la caché de Actions y la restauración tomó una caché antigua (cache-datos-49121621160, de la carga cancelada del 13-dic); la carga de 11 h del 14-dic no dejó caché nueva. Hacer que una ejecución parcial pueda rehacerse desde datos (o desde el Release del almacén, N9.102-P5/P6) y que la carga guarde su caché al terminar; avisar si no se guardó. | scraper/datos_io.py, scraper/almacen.py, .github/workflows/semanal.yml | Prueba: una ejecución de solo clasificar sobre un checkout limpio de datos no falla; el vigilante avisa si no hay caché nueva tras una carga. | pendiente |
| N9.109 | Con los datos nuevos del 14-dic (1.266 discos en la primera pantalla) fallan tres presupuestos web en Pruebas: carga ligera (4.195 elementos al abrir; tope 4.000), peso de la carga de la portada (2.070 KB en 26 peticiones; tope 24 peticiones) y reseñas con «hace N» (N9.28). Los datos crecen y la web no escala: reducir nodos al abrir (N9.102-4.7: ventana/virtualización o content-visibility medida, N9.106-C7) y peticiones de la primera pantalla. | site/js/, scraper/web/, data/presupuesto_rendimiento.yaml | fluidez.cjs y web.mjs en verde sobre los datos reales de la rama datos sin relajar los topes. | pendiente |
| N9.110 | Diseño modular (mensaje 360): site/app.js (2.521 líneas) y scraper/web.py (1.155) son monolitos que impiden trabajar en paralelo (agentes y cambios se pisan). Dividir app.js en módulos ES (arranque/carga, listado y tarjetas, ficha, artista, portadas, buscador/filtros, ajustes) y web.py en módulos por salida (índice, fichas, artistas, previa), con un fichero por responsabilidad y sin cambiar el comportamiento. Hacerlo DESPUÉS de unir los dos agentes en curso (N9.73-N9.77/N9.80) para no chocar. | site/js/, site/index.html, site/sw.js, scraper/web/ | web.mjs y fluidez.cjs en verde sin cambios de comportamiento ni de presupuesto; ningún fichero de site/*.js ni de scraper/web*.py por encima de 600 líneas; sw.js precachea los módulos. | pendiente |
| N9.111 | Scroll rápido en móvil (mensaje 362): el listado y las portadas tardan en pintarse; medir con fluidez.cjs (scroll_rapido) en el perfil móvil 412 px DPR 2,6 sobre la web publicada y mejorar el cargador de portadas (banda, prioridad, decodificación, tamaños) hasta que la cobertura tras el scroll rápido supere el objetivo, sin relajar presupuestos. | site/js/ | fluidez.cjs: cobertura tras scroll rápido y tiempo de pintado medidos antes y después sobre la web publicada. | pendiente |
| N9.112 | Tamaños en móvil (mensaje 362): álbumes similares de la ficha (tarde, lentos, pequeños), foto redonda del artista, discografía del artista y «Más de este artista» salen demasiado pequeños; fijar tamaños medidos a 412 px × DPR 2,6 con capturas antes y después y que sus portadas no tarden (prioridad, precarga) al abrir la ficha o el artista. | site/js/, site/styles.css | Capturas móviles antes y después de ficha y artista; tamaños de imagen ≥ el de pantalla; tiempo hasta pintar las miniaturas medido. | pendiente |
| N9.113 | Parpadeo y navegación poco fluida (mensaje 362): eliminar destellos al abrir/cerrar ficha y artista, al volver atrás y al cambiar filtro; navegación suave (transiciones, conservar scroll y lo ya pintado); medir con fluidez.cjs (destellos, imágenes recreadas, saltos) en móvil sobre la web publicada. | site/js/, site/styles.css | fluidez.cjs: destellos, recreadas y saltos a 0 en navegación real; grabación de fotogramas antes y después. | pendiente |
| N9.114 | Imágenes en blanco tras scroll rápido (revisión pantalla a pantalla 20-dic): hasta 12 en móvil y 18 en escritorio siguen sin pintar de 0,3 a 3 s después de parar. Precargar con margen en la dirección del scroll y poner marcador (color o miniatura borrosa) en vez de hueco blanco. | site/js/02-portadas.js | revision_pantallas.cjs: imágenes visibles sin pintar tras scroll rápido ≤ 2 a 0,3 s y 0 a 1 s, móvil y escritorio | pendiente |
| N9.115 | Interacciones lentas en móvil con CPU ×4: «Todas» 1,4 s, Lo mejor 1,1 s, abrir ficha 2,0 s, abrir artista 2,65 s, cambiar idioma 1,3-1,5 s. Esqueleto inmediato de ficha y artista, pintar las primeras 8-12 tarjetas y diferir el resto, no reconstruir todo el DOM al cambiar de idioma. | site/js/03-listado.js, site/js/07-ficha.js, site/js/05-artista.js, site/js/01-base.js | revision_pantallas.cjs: toque→fin ≤ 600 ms en ficha, artista, Todas e idioma | pendiente |
| N9.116 | «Destacados» se queda puesto al elegir un rango o cambiar de pestaña (?dest=1 persiste) y deja Próximos casi vacío. Elegir un rango quita Destacados o es un interruptor separado; las pestañas no heredan filtros que no les aplican. | site/js/06-busqueda-datos.js, site/js/04-vistas.js | prueba e2e: tras pulsar Recientes no queda dest=1 ni en Próximos, Lo mejor o Mi música | pendiente |
| N9.117 | Artista, discografía: el año sale cortado («026») porque la miniatura lo tapa y los lanzamientos antiguos llevan un disco gris vacío. Columna de año de ancho fijo y, sin portada, ocultar la miniatura y compactar la fila. | site/js/05-artista.js, site/styles.css | captura del artista sin años cortados ni huecos grises; prueba e2e | pendiente |
| N9.118 | «Hoy» desactualizado: el calendario marca el 14-dic y los datos dicen «actualizado el 14 dic» (hoy 20). Comprobar si es la fecha de los datos o una caché, avisar de la antigüedad de los datos si pasa de N días y lanzar una carga incremental. | site/js/04-vistas.js, site/js/01-base.js | el calendario marca el día real; aviso de datos antiguos; carga incremental publicada | pendiente |
| N9.119 | Miniaturas pequeñas, borrosas o sobredimensionadas: Lo mejor 64 px, lista 56 px mostrados con 400 descargados, calendario 49 px, ficha 400 px estirada a 1071 px físicos, orden por nota 189 px. Generar 3 tamaños (120/240/480) con srcset y ficha ≥ 800 px; la etiqueta DIRECTO no debe pisar el título en lista. | scraper/portadas.py, scraper/web/portadas.py, site/js/03-listado.js, site/js/07-ficha.js | revision_pantallas.cjs: 0 borrosas y 0 sobredimensionadas >2,5× en las pantallas medidas | pendiente |
| N9.120 | Portadas externas (Deezer, 250 px) tardan más de 1 s en Mi música, parecidos y artista. Espejarlas en img/p o mostrar marcador mientras llegan. | scraper/portadas.py, site/js/02-portadas.js | revision_pantallas.cjs: peticiones de imagen > 1 s = 0 en Mi música, parecidos y artista | pendiente |
| N9.121 | Tabla en móvil: artista y disco cortados con «…» y la columna Nota casi siempre vacía. Fila de dos líneas (título + artista) y ocultar Nota si no hay. | site/js/04-vistas.js, site/styles.css | captura de la tabla móvil sin textos cortados | pendiente |
| N9.122 | Zonas de toque menores de 44 px: pestañas de familia 41 px, chips de rango 34 px, buscador 42 px, 59 de 73 en el panel de Filtros; separación ≥ 8 px. | site/styles.css | revision_pantallas.cjs: dianas < 44 px = 0 en las pantallas medidas | pendiente |
| N9.123 | Cabecera de lista que se parte («RESULTADOS Ordenar … 17.188 / DISCOS»), enlaces del artista y placeholder del buscador cortados, contraste de pestañas inactivas 3,46 (<4,5), Lo mejor en escritorio con la nota muy lejos del título, selector de fecha en inglés. | site/styles.css, site/js/04-vistas.js | capturas sin cortes; contraste ≥ 4,5 | pendiente |
| N9.124 | «Todas» tarda unos 5,7 s en mostrar la lista (medido 20-dic con red 4G): es espera de red de los datos por años (cargarAnios en 06-busqueda-datos.js), no CPU. Pedir menos datos al primer toque, precargar los años en un hueco o paginar por trozos; que el esqueleto no sea la única señal. | site/js/06-busqueda-datos.js, scraper/web/principal.py | revision_pantallas.cjs: toque→lista pintada de «Todas» ≤ 1,5 s en móvil con 4G simulado, sin subir el peso de la primera carga | pendiente |
| N9.125 | Python y JS no calculan lo mismo (hallado por tests/vectores_web.json, 20-dic): claveEtiqueta no quita calificadores («Abbey Road (Deluxe Edition)»), nota1 redondea los empates hacia arriba y Python al par, notaDe no entiende «85%» ni «B+» ni comprueba la escala («9/9», «11/10») y con dos notas toma la primera en vez de la media, y la nota ponderada del JS parte de la nota ya redondeada. Decidir la regla correcta en cada caso y alinear el lado equivocado. | site/js/03-listado.js, site/js/01-base.js, tests/vectores_web.json | tests/test_vectores_web.py sin ninguna entrada js_difiere | pendiente |
| N9.126 | Carga parcial por tiempo: la prueba en navegador de la Action de datos se caía a mitad (ENOENT en site/d/<id>.html, web.mjs C1) porque la fase web aún no había corrido, y dejaba rojas paginas_de_disco y la validación aunque no había ningún fallo real. Arreglado el 20-dic: en parcial no se prueba la web, y web.mjs ya no se cae si falta la página. Falta comprobar en la próxima carga completa que la validación sale sin esos rojos. | .github/workflows/semanal.yml, tests/e2e/web.mjs | Una carga parcial no ejecuta web.mjs ni deja paginas_de_disco en rojo; una completa sí prueba la web | en_curso |
| N9.127 | Salto de diseño en la página de un artista (Foo Fighters: CLS 0,32 en móvil y 0,27 en escritorio, unos 22 px cuando llega la ficha; The Beatles 0,004). Puede ser un artefacto de la prueba (imágenes externas bloqueadas) o real: comprobar con las imágenes cargadas y arreglar reservando el espacio. | site/js/05-artista.js, site/styles.css | fluidez.cjs en la página de Foo Fighters: CLS ≤ 0,010 en móvil y escritorio con imágenes cargadas | pendiente |
| N9.128 | MusicBrainz tarda unos 23 s por llamada con 8 hilos en la carga (4.763 consultas en 5 h: 0,33/s frente al 1/s permitido). Medir dónde se pierde (esperas, 503, reintentos, hilos que se bloquean entre sí en el límite por servidor) y subir el ritmo sin pasar de 1/s. | scraper/http.py, scraper/artistas.py | metricas_carga.json: ≥ 0,8 consultas/s sostenidas a MusicBrainz sin superar 1/s ni dar 503/429 repetidos | pendiente |
| N9.129 | Auditoría de las tareas en curso (20-dic, 97 de prioridad P0 y P1): 62 hechas en código con prueba, 7 sin prueba, 27 parciales, 1 bloqueada. Notas «hecha en código» que no son ciertas y hay que corregir o terminar: N9.81-A3 (enriquecer no registra su vaciado de caché al recibir TERM, una parada pierde etiquetas_extra), N9.81-A8 y D.2.1 (portadas.py usa urlopen directo, sin robots.txt ni parada ante bloqueo), N9.81-B-E5 (enriquecer sin punto de control en git cada N discos), N9.81-A16 (aviso.yml solo trata «parcial», no «caché no guardada» ni «fuente bloqueada»), N9.81-A17 (no hay actionlint), y las tareas N9.102/103/105/106 que dicen que test_docs las comprueba y no es cierto. Además muchos campos `cambios` citan rutas que ya no existen (scraper/web.py, site/app.js). | data/tareas.yaml, scraper/enriquecer.py, scraper/portadas.py, .github/workflows/aviso.yml | Cada nota «hecha en código» tiene una prueba que la cubre; los campos `cambios` apuntan a ficheros que existen (lo comprueba tests/test_tareas.py) | pendiente |
| N9.130 | [20-dic: el esqueleto del artista del agente (MutationObserver sobre aria-busy en 05-artista.js) dejó rojas las pruebas de web A, B, C y fluidez con TimeoutError y falló test_vectores_web; se revirtió. Rehacerlo sin sustituir #contenido durante la carga inicial, y con su prueba cls_artista.cjs.] Al entrar en la página de un artista desde otra vista la cabecera se encoge de ~167 a ~117 px en móvil (de 149 a 117 en escritorio) a los 10 ms de pulsar, porque pintarSecciones, pintarFamilias y pintarRapidos quitan los filtros: CLS 0,06 en móvil y 0,083 en escritorio, con el esqueleto del artista ya puesto. Reservar o suavizar esa altura (misma altura de cabecera en las dos vistas o transición) sin romper los límites de cabecera de web.mjs. | site/js/01-base.js, site/js/03-listado.js, site/js/04-vistas.js, site/js/06-busqueda-datos.js, site/styles.css | tests/e2e/cls_artista.cjs: CLS total al entrar en un artista ≤ 0,010 en móvil y escritorio | pendiente |
| N9.131 | Lectura incremental en las fuentes con crawl-delay largo (louderthanwar, psychedelicbaby) y ventana delta en radar_musicbrainz: hoy releen todo en cada carga (≈23 min solo quitando el radar, ≈50 min con las otras dos), sin saltarse ningún límite. Medido en los registros del 20-dic (sección N9.128-M de arquitectura.md). | scraper/recoger.py, scraper/lectores.py, data/fuentes.yaml | metricas_carga.json: recoger lee solo lecturas caducadas en una incremental sin perder discos (prueba de equivalencia de recoger) | pendiente |
| N9.132 | La clave `www.theaudiodb.com` de peticiones.intervalos nunca se aplica porque `_host` quita el «www.»: cae en el intervalo por defecto (2,0 s, que coincide con el límite publicado, por eso no es grave hoy). Normalizar las claves de intervalos con la misma función y probar que cada clave de data/config.yaml se aplica a algún host. | scraper/http.py, data/config.yaml | Prueba: todas las claves de peticiones.intervalos coinciden con el host normalizado de al menos una fuente o servicio | pendiente |
| N9.133 | La fase artistas repite en cada reanudación fama, popularidad, resolver nombres y parecidos (mismas cifras que la ejecución anterior) y recorre otra vez el bucle de fichas desde 0 (pasa rápido hasta donde llegó, pero tarda). En 3 ejecuciones seguidas de 320 min no termina. Guardar cada subpaso como hecho con su huella y retomar el bucle en el último artista; medir cuánto tarda la reanudación. Se hace en cuanto pare la carga en marcha (no tocar código de fases mientras corre). HALLAZGO 21-dic: data/popularidad_estado.json (lo que recuerda qué discos ya se preguntaron a ListenBrainz) NO está en la rama datos aunque _popularidad() lo escribe: por eso cada reanudación pregunta otra vez los mismos 5.204 discos. Comprobar por qué no se sube (ruta, escritura, punto de control) y probarlo. Además max_consultas: 4000 por ejecución en el bucle de fichas (12.510 artistas × 1-6 peticiones): la primera carga necesita varias ejecuciones por diseño salvo con el volcado (N9.134). | scraper/artistas.py, scraper/pipeline.py | Prueba: reanudar artistas con subpasos hechos no repite ninguna consulta ni subpaso; la reanudación real tarda menos de 5 min hasta el primer artista nuevo | pendiente |
| N9.134 | Usar el volcado de MusicBrainz también en la fase artistas (hoy 12.510 consultas una a una a la API, horas). Comprobar si existe la caché volcado-mb-* en Actions (si no, el índice local nunca se usa ni en recoger); construir el índice de artistas (artist.tar.xz ~2 GB) con un workflow aparte, restaurarlo en semanal.yml y consultar primero en local. Medir cuántas consultas de API y cuántos minutos ahorra. | scraper/artistas.py, scraper/volcado_mb.py, .github/workflows/semanal.yml | Prueba: con el índice local, artistas hace 0 consultas a MusicBrainz para los artistas que están en él; medido en un workflow real | pendiente |
| N9.300 | Los candidatos no se borran de `datos` (ramas.sincronizar los quitaba: data/candidatos/*.jsonl.gz no está en publicacion.datos_de_la_rama) y `recoger --incremental` sin candidatos FALLA con aviso en vez de convertirse en silencio en una carga completa (recoger.py:228). | data/config.yaml, scraper/ramas.py, scraper/recoger.py, nuevo:tests/test_candidatos_persisten.py | Prueba: ramas.sincronizar con un .jsonl.gz en datos no lo borra; incremental sin candidatos devuelve error y el log imprime el modo real | en_curso |
| N9.301 | Punto de control completo: las rutas que sube derivan de `contratos.yaml.escribe` (hoy una lista manual olvidó 11 ficheros, entre ellos los 7 de artistas), y enriquecer y artistas registran vaciadores al recibir SIGTERM (punto_control.py hace os._exit(75): no corren los finally). | scraper/pipeline.py, scraper/punto_control.py, scraper/artistas.py, scraper/enriquecer.py, data/config.yaml, data/contratos.yaml | Prueba estática: toda ruta que escribe una fase está en el punto de control; SIGTERM real a artistas y enriquecer deja sus ficheros en datos | en_curso |
| N9.302 | Reanudación segura: caducidad_ejecucion_dias 7 y renovada en cada reanudación (hoy 3 días desde el inicio); el relanzado conserva fases/solo/fechas; las cargas se lanzan con ref=main y se corrige CLAUDE.md §8 (la caché de Actions no se ve entre ramas). | scraper/pipeline.py, .github/workflows/semanal.yml, CLAUDE.md | Prueba: una ejecución parcial de 4 días se reanuda; el relanzado repite los mismos argumentos | en_curso |
| N9.303 | semanal.yml: guardar la caché antes de validar, timeout propio de la validación, sincronizar .github desde main sin commit (X132 y 3 comprobaciones leen workflows viejos), auditoría después de la validación final y subida de sus ficheros, `concurrency: queue: max`, actionlint y zizmor con línea base. | .github/workflows/semanal.yml, .github/workflows/pruebas.yml, scraper/validar.py | Prueba: actionlint sin errores nuevos; una validación colgada se corta; la caché se guarda aunque validar falle | en_curso |
| N9.304 | Prueba de corte y reanudación de todas las fases (SIGTERM y SIGKILL × 14 fases × 3 puntos, remoto git bare local, hash final igual al de una ejecución sin cortes, ninguna petición repetida). Fusiona N9.81-E11, N9.102-P8 y N9.103-7.12. Es la puerta antes de cualquier carga larga. | tests/test_corte_reanudacion.py, scraper/pipeline.py | Prueba: menos de 90 s en CI y falla si una fase repite trabajo al reanudar | en_curso |
| N9.305 | Ningún test escribe en data/ ni en site/ reales (hoy test_busqueda_inversa.py:116 pisa data/busqueda_inversa.json): NOVEDADES_RAIZ temporal por defecto en conftest, guardia de hashes de data/, site/ y docs/ al final de la sesión y pytest-socket. | tests/conftest.py, scraper/config.py | Prueba: la guardia falla si un test cambia un fichero versionado; los tests corren sin red | en_curso |
| N9.306 | Robustez de mapear y clasificar: el tope --max de mapear solo para Wikidata (hoy deja 392 pendientes sin reglas gratuitas), try/except por etiqueta capturando Prohibido, cierre de N9.81-C-T-C1 (consolidación protegida, contador y comprobación en validar). | scraper/mapear.py, scraper/clasificar.py, scraper/consolidar.py, scraper/validar.py | Prueba: un disco sin artista o fecha y una etiqueta que falla no paran la fase; queda contados | en_curso |
| N9.307 | enriquecer: try/except por disco (pool.map sin protección tumba la fase), escribir candidatos cada 2.000 discos con escritura atómica, refrescar entradas TheAudioDB con f=="0", Discogs a 1,1 s si hay DISCOGS_TOKEN, Bandcamp sin contar lecturas de caché contra el tope y con caducidad en errores. | scraper/enriquecer.py, scraper/bandcamp.py | Prueba: un disco que falla se aparta con motivo; SIGTERM conserva lo hecho | en_curso |
| N9.308 | portadas: fase no crítica; topes altos (propias_max_por_ejecucion, variantes) y política de variantes (no generar -1000 de Deezer; 800 px solo para CAA y revistas); robots.txt y pausa por host en copiar_propias (hoy 8 hilos sin robots); `portadas --seco`; alarma de 1 GB de Pages en validar; condiciones de Deezer (C8) resueltas antes de seguir copiando. | scraper/portadas.py, data/config.yaml, scraper/validar.py | Prueba: --seco calcula cuántas portadas y bytes sin red; validar falla si site/ supera el 85 % de 1 GB | en_curso |
| N9.309 | Tamaño y duplicados: ids de disco únicos (3 duplicados: 18.091 discos dan 18.088 páginas) y alarma a 85 MB por fichero versionado (discos.json 71,5 MB, novedades.db 69,6 MB; límite duro de GitHub 100 MB). | scraper/validar.py, scraper/consolidar.py | Prueba: ids únicos; validar da rojo a 85 MB | en_curso |
| N9.310 | Índice del volcado ampliado: release-group con tags, géneros, primera fecha, tipo y artist-credit (artista, país, géneros); sustituye a radar_musicbrainz (65-82 min) con 0 llamadas. Construcción medida: 8 min 44 s, 41 MB. | scraper/volcado_mb.py, scraper/recoger.py, scraper/radar.py, .github/workflows/volcados.yml | Prueba: con el índice, radar_musicbrainz hace 0 peticiones a musicbrainz.org y coincide ≥99 % con la API en una muestra de 300 | en_curso |
| N9.311 | mbid de los radares en `Item` y consulta por gid en recoger.py:462 (hoy se ignora y se busca por nombre; el 42 % de los candidatos aceptados vienen solo de radares). Sube la versión en contratos.yaml. | scraper/lectores.py, scraper/recoger.py, data/contratos.yaml | Prueba: un disco de radar con mbid no hace búsqueda Lucene | en_curso |
| N9.312 | Volcado de artistas como fuente primaria de ficha y discografía: extractor genérico (data/volcados.yaml) sobre artist.tar.xz (1,78 GB) y release-group.tar.xz, índice a nuestros ~12.500 MBID guardado en datos, índice local de nombre+alias para los 2.102 sin MBID. Une N9.134 y N9.81-C-T-A9. Medido: 4-12 min de CPU extrapolados; falta medir MB/s del runner. | scraper/artistas.py, scraper/volcado_mb.py, .github/workflows/volcados.yml, data/volcados.yaml | Prueba: origen() del índice coincide ≥99 % con la API en 300 artistas; artistas hace 0 consultas a MusicBrainz para los que están en el índice; medido en un workflow real | en_curso |
| N9.313 | artistas por subpasos: estado_artistas.json con huella y presupuesto en minutos por subpaso (fama, popularidad, nombres, fichas, parecidos, biografías), el bucle de fichas retoma sin repetir, `fallo` solo con 404 (no con 503), orden determinista, medir latencia por petición, popularidad_estado.json subido. Parte principal de N9.133. | scraper/artistas.py, scraper/popularidad.py, scraper/artistas_metricas.py | Prueba: 100 artistas con red falsa, corte en la petición 60 y reanudar con otra caché HTTP: ninguna URL repetida | en_curso |
| N9.314 | Wikidata por SPARQL en lotes de 300-500 QIDs (de ~12.500 peticiones a ~35; tamaño de lote sin verificar) y parecidos de ListenBrainz en carril propio con presupuesto y guardado incremental (plan B local por tags o miembros). | scraper/wikidata_artistas.py, scraper/artistas.py | Prueba: 1 consulta de 300 QIDs devuelve lo mismo que la API por artista; corte en el artista 60 de 100 reanuda | en_curso |
| N9.315 | ListenBrainz fresh-releases con days=90 (hoy 7 días por petición; respuesta de 33,7 MB que no debe ir a la caché HTTP) y huella de lectura sin la fecha de hoy (una reanudación tras medianoche UTC relee todo). | scraper/recoger.py, data/fuentes.yaml | Prueba: huella igual a distinta fecha; una petición de 90 días sustituye a 13 | en_curso |
| N9.316 | Limpieza de MusicBrainz y HTTP: «no encontrado» con volcado caduca escalonado (hoy ~8.000 búsquedas a la vez en cada volcado nuevo), enfriamiento global por 503 y Retry-After, estado por intento (63 % de intentos perdidos), User-Agent y robots (grupos por nombre de bot, 5xx = no leer), estado «caída» real. | scraper/musicbrainz.py, scraper/http.py | Prueba: un 503 enfría a todos los hilos; un volcado nuevo no invalida todas las entradas a la vez | en_curso |
| N9.317 | Estimador de tiempo medido: guardar unidades hechas y totales por fase, calcular el restante con el ritmo reciente y comparar con lo real al acabar; prueba de humo con el mismo SHA de código antes de cada carga larga; métricas por fase en GITHUB_STEP_SUMMARY. | scraper/pipeline.py, scraper/humo.py, scraper/estado.py | Prueba: la estimación de artistas con el ritmo real de c.log (59→9 min por 1.000) acierta ±20 % | en_curso |
| N9.318 | Campo `prueba:` ejecutable en cada tarea y `python -m scraper.tareas --auditar`: una tarea hecha exige una prueba que pase (102 de 139 hechas no tienen evidencia); cerrar con evidencia las «hecha en código» desfasadas (≈60 identificadas en los informes). | scraper/tareas.py, tests/test_tareas.py | Prueba: --auditar lista las tareas hechas sin prueba y falla en las nuevas | en_curso |
| N9.319 | Medida de la muestra ciega con intervalo de Wilson al 95 % y doble pasada independiente con kappa; muestra estratificada también por año. La VARA del 85 % (exacta 69,4 % / principal 89,2 % / F1 0,88) la decide el usuario: no se cambia sin su decisión. | scraper/validar.py, scraper/clasificacion_metricas.py | Prueba: validar informa la medida con su intervalo; la puerta no cambia hasta la decisión del usuario | en_curso |
| N9.320 | Filtro por embeddings estáticos (Model2Vec) antes de Wikidata (umbral 0,7: cobertura 71 %, acuerdo 87 %; medido contra etiquetas clasificadas por Claude) y paso LLM del plan Pro movido entre mapear y clasificar_2 (hoy al final obliga a repetir artistas, web y validar); debe funcionar con 0 llamadas al LLM. | scraper/mapear.py, .github/workflows/semanal.yml | Prueba: repetir el experimento contra filas revisadas por una persona; errores de Wikidata de 11-12 a ≤3 en las 45 etiquetas frecuentes | pendiente |
| N9.321 | Reseñas: es_resena con lista blanca (2 falsos positivos reales), webs vetadas recordadas, índice local por revista (descargar posts y casar en memoria: coste ∝ posts, no discos×revistas), búsqueda dirigida por oyentes del disco, nota normalizada por medio y bayesiana, denominador de cobertura configurable (decisión del usuario: universo «con señal» 8.008 discos = 45,9 %). | scraper/busqueda_inversa.py, scraper/resenas.py, scraper/validar.py | Prueba: americanahighways (954 reseñas conocidas) se recupera con ≈30 peticiones; 0 falsos positivos en los casos conocidos | en_curso |
| N9.322 | Cumplimiento de términos: Deezer prohíbe copia o base de datos local del contenido y exige uso privado no comercial, y radar_deezer.json llega a la web; Bandcamp restringe guardar contenido; campo `terminos:` por fuente con test. Decisión del usuario sobre Deezer. | scraper/radar.py, scraper/enriquecer.py, data/fuentes.yaml | Prueba: cada fuente activa tiene terminos con fecha de revisión | en_curso |
| N9.323 | Escalable y configurable: las fases en data/fases.yaml con depende/lee/escribe/particiones en lugar de la lista fija FASES (pipeline.py:41-48); importlib por nombre; orden topológico con graphlib; una fase nueva = un módulo + una entrada YAML. | scraper/pipeline.py, scraper/fases.py, data/fases.yaml | Prueba: orden topológico igual al actual; una fase de juguete añadida solo por YAML se ejecuta | en_curso |
| N9.326 | Respaldo del almacén: snapshot comprimido .db.zst con VACUUM INTO (almacen_datos.db pesa 129 MB y no puede ir a git), Release de GitHub con rotación de 3 (subir antes de borrar; nunca --clobber sobre un único asset), .db fuera de git; plan B novedades.db.zst en git y squash periódico de la rama datos. | scraper/almacen.py, scraper/pipeline.py | Prueba: restaurar el último snapshot reproduce el hash del almacén; fallo de subida no pierde el anterior | en_curso |
| N9.324 | Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración. | scraper/almacen.py, scraper/candidatos_io.py, scraper/datos_io.py, scraper/particiones.py, data/config.yaml | Prueba: carga sintética de 100.000 discos sin superar 20 MB por fichero versionado | en_curso |
| N9.325 | Entidades nuevas sin tocar el núcleo (sellos discográficos): data/entidades.yaml con tabla genérica y migraciones numeradas, escribir_entidad en la web (índice, ficha, página, sitemap, presupuesto), label.tar.xz (177 MB) y Discogs labels.xml.gz (88 MB) como primeras fuentes; plantilla probada «añadir una entidad». | scraper/almacen.py, scraper/web/principal.py, data/entidades.yaml | Prueba: una entidad de juguete añadida solo con YAML y un módulo aparece en la web | en_curso |
| N9.327 | Nivel de detalle por antigüedad (web.niveles): portada propia, página d/ y ficha solo para lo reciente; archivo con enlace directo; a 10 años site/ quedaría ≈0,55 GB frente a 2,3 GB (cálculo sin medir). Alarma al 80 % de 1 GB o 100.000 ficheros. | scraper/web/principal.py, scraper/web/niveles.py, scraper/web/fichas.py, data/config.yaml, tests/test_niveles.py, scraper/validar.py | Prueba: carga sintética de 90.000 discos; site/ < 0,9 GB | en_curso |
| N9.328 | Web: WebKit y web-vitals en fluidez.cjs (se mide solo Chromium y el usuario usa iPhone), tarjeta a 480 px con sizes exacto y comprobador naturalWidth frente a clientWidth·dpr (8 borrosas, 41 sobredimensionadas), tope de 6-8 peticiones de portada visibles primero, altura reservada de la cabecera de artista (une N9.130). | tests/e2e/fluidez.cjs, site/js/02-portadas.js, site/js/05-artista.js | Prueba: fluidez en WebKit con presupuestos; CLS de artista ≤0,010 | en_curso |
| N9.329 | Importar a tareas.yaml, con ids únicos y sin descartar ninguna, las tareas propuestas por los 15 informes de docs/pipeline/carga-2026-12-21/ que no estén ya cubiertas por N9.300-N9.328; fusionar las duplicadas indicando «cubierta por X»; cerrar con evidencia las hechas en código desfasadas. | data/tareas.yaml | Prueba: cada tarea propuesta por un informe tiene un id en tareas.yaml o una nota «cubierta por» | pendiente |
| N9.401 | radar_deezer más rápido y seguro: 4 hilos con el mismo cubo de fichas (0,25 s entre inicios), escritura atómica, `radar_deezer.json` dentro del punto de control, y el presupuesto de 4.000 peticiones cuenta solo las de red (hoy 31 min con 1 hilo). Va después de la decisión de Deezer (N9.322). | scraper/radar.py, data/config.yaml, nuevo:tests/test_radar.py | Prueba: radar con red simulada acaba en menos tiempo y nunca hay dos inicios a menos de 0,25 s; un corte no deja el JSON a medias | pendiente |
| N9.402 | `wp_rest` en louderthanwar y psychedelicbaby (si su robots.txt lo permite: una petición en vez de recorrer páginas con crawl-delay largo); hoy son 48 y 50 min de la primera carga completa. | data/fuentes.yaml, tests/test_fuentes_wp_rest.py | Prueba: test_fuentes_wp_rest con ambas fuentes; ejecución `--solo=` en la Action medida en minutos | pendiente |
| N9.403 | recoger no pierde lo ya leído: capturar el fallo por disco (emparejado), por página (rss/wp_rest) y por artista (radar MB), conservar lo leído al bloquear (N9.81-B-R7) y emparejar primero lo que más valor tiene (radares con mbid, ventana reciente). | scraper/recoger.py, scraper/lectores.py, scraper/radar.py | Prueba: un 403 en la página 3 conserva las páginas 1-2; una excepción en un disco no tira el emparejado; el orden de emparejado es por valor | pendiente |
| N9.404 | Puerta del índice del volcado: una carga completa falla o avisa si falta la caché `volcado-mb-*` (en la ejecución 1 del 20-dic no se encontró y en la 2 sí; explicar por qué: ámbito de caché o referencia), y recoger imprime el modo y `lectura_desde` reales. | .github/workflows/semanal.yml, .github/workflows/volcados.yml, scraper/recoger.py, tests/test_workflow.py | Prueba de workflow: sin índice, el paso falla o avisa; el registro de la primera ejecución muestra «Cache restored from key: volcado-mb-…» | pendiente |
| N9.405 | `completar` de MusicBrainz con tope y caducidad: créditos 300 por carga (≈57 cargas para todo con ese tope) y fallidos con caducidad; decidir si se sube el tope o se acepta hacerlo en incrementales (unifica N9.100 y N9.103-2.5). | scraper/musicbrainz.py, data/config.yaml | Prueba: `completar` no pasa del tope por carga y no reintenta antes de la caducidad | pendiente |
| N9.406 | Fuentes frenadas por términos o robots que hay que decidir con el usuario: Loudwire («uso automatizado», vetos de IA), robots de Deezer (`Disallow: /*`), Heavy Harmonies, y corregir el motivo de AOTY/Metacritic en fuentes.yaml («términos/desafío», no `robots`). Nada se salta: se registra la decisión. | data/fuentes.yaml, docs/fuentes-y-generos.md, tests/test_terminos.py | Prueba: cada fuente vetada tiene `motivo` y `terminos.revisado` con fecha; ninguna se lee sin decisión | pendiente |
| N9.407 | Medir el embudo de radar_listenbrainz con `universo_mb.json`: 28.922 candidatos de los que se descartan miles; probar el filtro de dos etiquetas de la taxonomía antes de convertir en candidato (decisión de producto: afecta a la cobertura, medir primero). | scraper/radar.py, docs/arquitectura.md | Informe con cobertura perdida y consultas ahorradas del filtro de 2 etiquetas; sin cambiar el comportamiento hasta decidir | pendiente |
| N9.408 | Ampliar el volcado de `universo.py` a las tablas release, release_label, label, language y portada de Cover Art Archive, para tener sellos, idioma y portada sin llamar a la API. | scraper/universo.py, scraper/musicbrainz.py, .github/workflows/universo.yml | Prueba: 100 discos con los mismos sellos, idioma y portada que `_releases`; tiempo del job medido | pendiente |
| N9.409 | Lectura de fuentes por (fuente, año): cambiar `desde_anio` no invalida las lecturas de otros años y la huella no lleva la fecha de hoy (complementa N9.315 para escalar a 5-10 años). | scraper/recoger.py | Prueba: cambiar desde_anio relee solo el año nuevo; reanudar a otra hora no relee | pendiente |
| N9.410 | Registro de lectores por decorador o por tipo (incluidos los radares): añadir un lector de prueba sin editar `leer_fuente`, y cada fuente declara su `ritmo_seg` y host (el limitador por host es configuración, no código). | scraper/lectores.py, scraper/radar.py, data/fuentes.yaml | Prueba: un lector de juguete registrado solo con el decorador y una fuente de tipo existente solo con yaml | pendiente |
| N9.411 | Pruebas de escala del volcado: 100.000 MBID sintéticos sobre el trozo de 80 MB (tiempo del filtro casi constante, tamaño del índice por artista estable) y una ejecución manual con `volcados.desde_anio: 2016` que escribe filas, MB y tiempos en el resumen del job. | nuevo:tests/test_volcado_escala.py, .github/workflows/volcados.yml | Prueba: test de escala en verde; resumen del job con filas, MB y segundos de construcción y de consulta | pendiente |
| N9.412 | Lector del volcado mensual de Discogs (artists.xml.gz, CC0) en streaming, unido por id de Discogs del volcado MB, para `profile` y miembros de artistas sin Wikipedia. | nuevo:scraper/discogs_artistas.py, data/config.yaml | Prueba: cobertura de biografía sobre artistas sin Wikipedia y texto limpio, medidos | pendiente |
| N9.413 | Config del enriquecido fuera del código: URL con la clave pública 123 de TheAudioDB, días de Tidal (60/14) y umbrales de similitud 0,86 pasan a `data/enriquecimiento.yaml`; además, buscar por id antes que por texto, tratar el idioma y poner un cortacircuitos por fuente que falla. | scraper/enriquecer.py, nuevo:data/enriquecimiento.yaml, nuevo:tests/test_enriquecer.py | Prueba: ninguna cifra ni clave queda escrita en enriquecer.py; el cortacircuitos para una fuente tras N fallos seguidos | pendiente |
| N9.414 | criticas (Wikipedia): caché negativa de artículos inexistentes, reintento o aviso de los lotes con `maxlag` y lote de 50 títulos. | scraper/criticas_wikipedia.py, data/config.yaml | Prueba: un artículo inexistente no se vuelve a pedir; un lote con maxlag se reintenta o avisa | pendiente |
| N9.415 | Muestra revisada de la búsqueda inversa: `data/revision_busqueda_inversa.csv` con 50 aciertos (y 100 casos para `categories/excerpt`) y comprobación semanal en validar (cierra N9.81-B-I5). | nuevo:data/revision_busqueda_inversa.csv, scraper/validar.py, scraper/busqueda_inversa.py | Prueba: validar comprueba el CSV y falla si la precisión baja del mínimo configurado | pendiente |
| N9.416 | Términos de las fuentes de enriquecido sin leer: TheAudioDB (clave pública 123, anotar la decisión E4 en arquitectura.md), fanart.tv y Last.fm; registrar `terminos:` con fecha y enlace. Si no permiten el uso, se quitan. | data/config.yaml, data/fuentes.yaml, tests/test_terminos.py, docs/arquitectura.md | Prueba: cada fuente de enriquecido tiene `terminos.revisado`; test_terminos falla si falta | pendiente |
| N9.417 | Reseñas desde los enlaces «review» de MusicBrainz: contarlos y convertirlos en reseñas (primero medir cuántos release-groups los tienen). | scraper/musicbrainz.py, scraper/resenas.py | Prueba: recuento local de release-groups con review-URL y conversión a reseña con su medio | pendiente |
| N9.418 | Registro de lectores de medios por nombre en `medios.yaml` (jsonld, wp_rest, sitemap, selectores): una revista nueva se añade solo con yaml. | scraper/medios_lectores.py, scraper/busqueda_inversa.py, data/medios.yaml | Prueba: una revista de prueba solo con yaml y un fixture se lee y casa | pendiente |
| N9.419 | Búsqueda inversa por rango de años (`desde_año/hasta_año`), cola de histórico separada de las novedades y `version_reglas` en la caché de búsqueda (un cambio de regla invalida solo lo afectado). | scraper/busqueda_inversa.py, data/config.yaml | Prueba: una ejecución de un año antiguo no consume el tope de novedades; cambiar una regla invalida solo lo afectado | pendiente |
| N9.420 | Medidas opcionales de reseñas: un único SPARQL de P444 (valoraciones de Wikidata) en álbumes y recuento en arquitectura.md; y NLI `-c` sobre 50-100 coincidencias revisadas con precisión y recall en `data/revision_busqueda_inversa.csv` (módulo opcional, después de es_resena). | scraper/busqueda_inversa.py, docs/arquitectura.md | Informe con el recuento de P444 y la precisión/recall del NLI; sin activarlo en producción hasta ver el resultado | pendiente |
| N9.421 | Módulo `agregados.py` genérico (sello, artista, familia) que reutiliza `nota_agregada` y `cobertura_resenas`, con su contrato en `contratos.yaml`; para la futura lista de sellos. | scraper/resenas.py, nuevo:scraper/agregados.py, data/contratos.yaml | Prueba: agregar por sello con 3 discos de prueba | pendiente |
| N9.422 | Wikidata en mapear acotado: conjunto fijo de unas 300 etiquetas con respuesta revisada para probar cada cambio, recorrido de 1-2 niveles y que el antepasado coincida con la familia; corregir `mathcore → grindcore` con un fichero de correcciones manuales que viva en `main` (el CSV está solo en `datos`). | scraper/mapear.py, data/clasificacion.yaml, tests/test_mapear_palabras.py | Prueba: las 45 etiquetas frecuentes dan ≤3 errores con Wikidata simulado; mathcore deja de caer en grindcore | pendiente |
| N9.423 | `python -m scraper.clasificar --simular`: repite toda la clasificación sobre el almacén en solo lectura (≈8 s), imprime acierto exacto, principal y hF y cuántos discos cambian; para probar reglas sin lanzar la Action. | scraper/clasificar.py, tests/test_clasificar.py | Prueba: --simular no escribe nada y reproduce las cifras de la muestra | pendiente |
| N9.424 | Terminar la muestra de referencia: rellenar las 39 filas por revisar y reasignar ids a los 13 discos desaparecidos (la muestra actual la etiquetó Claude, no una persona, y es optimista). | datos:data/revision_clasificacion.csv, scraper/validar.py | Prueba: validar no cuenta filas por revisar ni desaparecidas | pendiente |
| N9.425 | Decisiones de alias pendientes del usuario, presentadas con su efecto medido (≈ +3 puntos de la exacta): R&B → soul-blues, vaporwave → synthwave, experimental/noise → experimental-rock, soft rock → aor, nashville; y la propuesta de qué cuenta como 85 % (exacta, o principal + hF). No se crean subgéneros nuevos ni se cambia la vara sin su decisión. | data/clasificacion.yaml, docs/requisitos.md | Decisión del usuario registrada en data/peticiones.yaml y alias aplicados con prueba, o rechazados con motivo | pendiente |
| N9.426 | Retirar o marcar como históricos `scraper/simular_taxonomia.py` y `taxonomia-propuesta.md`, y llevar `_subgeneros_actuales` a validar para que nada vivo dependa de ellos. | scraper/simular_taxonomia.py, scraper/validar.py | Prueba: ningún módulo vivo importa simular_taxonomia | pendiente |
| N9.427 | Peso de etiqueta por votos (`min_weight` al estilo beets) en clasificar, medido sobre las 278 filas de la muestra sin empeorar el subgénero principal. | scraper/clasificar.py, data/clasificacion.yaml | Prueba: calibración con y sin min_weight; solo se adopta si el principal no baja | pendiente |
| N9.428 | Medir `llama-bench` con Qwen3-1.7B Q4 en el runner (5 min) sobre 100 etiquetas, solo si el filtro de embeddings deja ruido: tokens por segundo reales y acuerdo con la revisión. | nuevo:scripts/llama_bench.sh | Informe con tokens/s y acuerdo; sin pagar nada | pendiente |
| N9.429 | Clave gratuita de Last.fm (0 €) y medir su aporte a los 35 discos pobres de etiquetas. Requiere que el usuario cree el secreto `LASTFM_KEY` en el repositorio (nunca en el chat). | scraper/enriquecer.py, data/config.yaml | Cobertura y subgénero principal en los 35 discos pobres con y sin Last.fm | pendiente |
| N9.430 | artistas: la discografía y la ficha guardadas se leen sin edad (no depender de la caché HTTP de 20 h para reanudar) y los topes de primera carga (`biografia.maximo` 2.000 → 15.000 y `resolver_nombres.maximo` 300) pasan a presupuesto por minutos. | scraper/artistas.py, data/config.yaml | Prueba: reanudar con otra caché HTTP vacía no repite peticiones de MB; la primera carga no se queda en 2.000 biografías | pendiente |
| N9.431 | artistas: relleno de los que no estén en el volcado con `release-group?artist=…&type=album|ep` (menos páginas que el recorrido completo) y, si el volcado se retrasa, 3-4 hilos solo para ese relleno (≤1/s por el cubo de fichas). | scraper/artistas.py, scraper/http.py | Prueba: menos páginas pedidas por artista con el filtro; nunca más de 1 petición/s a MB | pendiente |
| N9.432 | Punto de control por fase con ritmo propio: `cada_minutos` por fase (la caché de artistas pesa 16 MB: subirla cada 30 min inflaría `datos`; solo en la parada y cada 60 min) y `rutas_punto_control(config, fase)`. | scraper/pipeline.py, data/config.yaml, tests/test_persistencia.py | Prueba: la fase artistas sube sus ficheros cada 60 min y en la parada; las demás fases mantienen su ritmo | pendiente |
| N9.433 | Normalizar guiones Unicode (U+2010, U+2011, U+2013) y espacios raros en `util.clave_nombre` para no duplicar artistas («Adam Majdecki‐Janicki»); comprobar que es la causa de los ejemplos que bajan `fama_cobertura`. | scraper/util.py, tests/test_util.py | Prueba: clave_nombre('A‐B') == clave_nombre('A-B'); fama_cobertura ≥ 95 % tras la carga | pendiente |
| N9.434 | `web.mjs` en tres partes dentro de `semanal.yml` con `tests/e2e/web_paralelo.sh` (de 8 a 3-4 min; margen contra el límite de 340 min). | .github/workflows/semanal.yml, tests/e2e/web_paralelo.sh, tests/test_workflow.py | Prueba: test_workflow comprueba que semanal.yml usa web_paralelo.sh; la validación final espera las tres partes | pendiente |
| N9.435 | `scripts/comprobar_salidas.sh`: receta de 2 minutos para comprobar las fases de salida sobre los datos reales (worktree de `datos`, informe, web, validar --puerta, auditoría, fluidez) sin lanzar la Action. | nuevo:scripts/comprobar_salidas.sh | Ejecutar el script en una copia de `datos` y ver web + validar --puerta en < 10 min | pendiente |
| N9.436 | Presupuesto `anio/<año>.json` (78 % de 4 MB): alarma temprana (aviso al 70 %, fallo al 90 %) y que durante la carga sea aviso, no `SystemExit`; el fallo queda para la puerta. | scraper/web/manifiesto.py, scraper/validar.py, data/config.yaml | Prueba: una carga con el año al 85 % avisa y sigue; la puerta falla al 91 % | pendiente |
| N9.437 | Quitar `site/img/caa` del paquete de Pages cuando todos los discos tengan copia propia (−206 MB) y valorar imágenes fuera de git (Release de GitHub, ≤2 GiB por fichero, o `tar.zst` en caché) si se mantiene `-1000`. | .github/workflows/publicar.yml, scraper/portadas.py | Prueba: publicar.yml solo quita caa si no quedan discos que dependan de ella; tamaño de site/ medido antes y después | pendiente |
| N9.438 | Pruebas de escala sintéticas de almacén y salidas: 18 mil discos (hoy) y 90 mil (10 años), midiendo tamaño de `site/`, de `discos.json` y de `novedades.db`, tiempos de preparar/terminar y proyección a 5 y 10 años; aviso al 85 % de 100 MB. Ninguna prueba ejecuta hoy las fases de salida con el volumen real. | scraper/datos_io.py, scraper/almacen.py, scraper/validar.py, nuevo:tests/test_escala_almacen.py | Prueba: 120 meses sin ningún fichero versionado > 25 MB; la proyección sale en `validar` | pendiente |
| N9.439 | `web.anio_particion: semestre`: partir `anio/<año>.json` por mitad de año si pasa del 70 % del presupuesto; probar añadir 2024 en una ejecución parcial (`--fechas`) midiendo MB y minutos. | scraper/web/manifiesto.py, data/config.yaml, site/js/06-busqueda-datos.js | Prueba: con el año al 75 % se parte en dos ficheros y la web los lee | pendiente |
| N9.440 | Buscador con 90.000 discos: prueba sintética de 90.000 entradas (tiempo de consulta con CPU ×4) y, si pasa de límite, índice por año o por trozos (Pagefind o MiniSearch por año). Hoy no se adopta nada. | nuevo:tests/e2e/busqueda_escala.cjs, docs/web.md | Medida: tiempo de consulta del filtro propio con 90.000 entradas; decisión escrita en web.md | pendiente |
| N9.441 | Color dominante de 3 bytes por disco en el índice como marcador mientras llega la portada, para bajar el CLS y las «portadas grises a 250 ms». | scraper/web/fichas.py, site/js/02-portadas.js, tests/e2e/fluidez.cjs | Prueba: CLS y portadas grises a 250 ms en fluidez.cjs mejoran sin subir el presupuesto del índice | pendiente |
| N9.442 | Prueba AVIF frente a webp con 50 portadas (tamaño y SSIM) para la variante grande; adoptar solo si pesa menos del 70 %. | nuevo:scripts/prueba_avif.py | Tabla de KB y SSIM; sin cambio en producción | pendiente |
| N9.443 | TTFB de GitHub Pages desde 3 regiones (index.html e inicio.json) y decisión sobre Cloudflare Pages (límite de 20.000 ficheros); si el TTFB es menos del 20 % del LCP, se cierra como descartado. | nuevo:scripts/ttfb_regiones.sh, docs/web.md | Tabla de TTFB por región y decisión escrita en web.md | pendiente |
| N9.444 | Comprobar bfcache con Chrome real (navegar atrás/adelante) y registrar el resultado y la fecha como dato. | docs/web.md, nuevo:data/medidas_web.yaml | Resultado y fecha guardados en `data/medidas_web.yaml` y citados en web.md | pendiente |
| N9.445 | Medir cuántas portadas propias faltan hoy y cuántas ejecuciones necesita `portadas` con el tope actual (3.400 discos ≈ 7 ejecuciones de 500, o 1 con los topes nuevos); el número entra en `docs/estado.md`. | scraper/portadas.py, scraper/estado.py | `portadas --seco` da el número; validar `portadas_locales` ≥ 99 % de los que tienen portada tras N ejecuciones | pendiente |
| N9.446 | Fijar las acciones de los workflows por SHA con `pinact run`, comprobar con `pinact run --check` y dejar a dependabot el mantenimiento (cierra A14; zizmor `unpinned-uses` limpio). | .github/workflows/pruebas.yml, .github/workflows/semanal.yml, .github/workflows/publicar.yml | Prueba: `pinact run --check` sin avisos; test_workflow falla si aparece una acción sin SHA | pendiente |
| N9.447 | Métricas por fase también en cada punto de control (no solo al terminar), en `GITHUB_STEP_SUMMARY`, con alarma si la caché de Actions sirve menos del 50 % (R53 en validar). | scraper/pipeline.py, scraper/validar.py, .github/workflows/semanal.yml, data/requisitos.yaml | Prueba: `registrar_metricas_parcial` escribe tras cada fase; R53 falla con caché < 50 % | pendiente |
| N9.448 | Documentar y comprobar la decisión «no se reparte MusicBrainz en varios runners» (el límite de 1/s es del proyecto, no de la IP): sección de arquitectura.md y comprobación de que semanal.yml no tiene `strategy.matrix` sobre fases de MB; la alternativa es el volcado. | docs/arquitectura.md, tests/test_workflow.py | Prueba: test_workflow falla si hay matrix sobre fases de MusicBrainz | pendiente |
| N9.449 | Composite action local `.github/actions/datos` (checkout de `datos`, sincronizar, restaurar caché y guardar) usada por semanal, universo y volcados en lugar de copiar los pasos. | nuevo:.github/actions/datos/action.yml, .github/workflows/semanal.yml, .github/workflows/universo.yml, .github/workflows/volcados.yml | actionlint pasa y `universo.yml` en modo humo sigue verde | pendiente |
| N9.450 | semanal.yml: límite de tiempo de la carga a 310 min o job a 350 (hoy 320/340 muy justo), `timeout` y umbrales leídos de `config.yaml` por un paso Python, y un paso que imprime `llamadas_cache/llamadas_red` y el registro de restauración de caché. | .github/workflows/semanal.yml, data/config.yaml, tests/test_workflow.py | Prueba: test_workflow lee el límite de config; el registro de la carga muestra el % de caché | pendiente |
| N9.451 | Escrituras atómicas (archivo temporal + reemplazo) en `radar.py`, `mapear.py`, `universo.py` y `estado.py`: D.1.3 solo cubre informe, web y referencias. | scraper/radar.py, scraper/mapear.py, scraper/universo.py, scraper/estado.py | Prueba: un corte durante la escritura de cada uno deja el fichero anterior intacto | pendiente |
| N9.452 | `checkpoint_fichero` devuelve True cuando el almacén está ocupado aunque no haya copiado nada: usar `instantanea` (VACUUM INTO) y no dar por bueno un punto de control sin copia. | scraper/almacen.py, tests/test_almacen.py | Prueba: con el almacén bloqueado el punto de control falla o reintenta, no devuelve True | pendiente |
| N9.453 | Corregir afirmaciones falsas en configuración y documentos: `config.yaml:337` («almacen_datos viaja con la caché»), la causa de N9.108 (los candidatos van a git en trozos y los borraba sincronizar), `cron` de N9.81-A5 («cada 6 h») frente a N9.106-B6 («semanal») frente a lo real (diario con autorrelanzado), P1b («DuckDB») frente al código (SQLite). | data/config.yaml, docs/arquitectura.md, data/tareas.yaml | Prueba: test_docs/test_tareas no encuentran las afirmaciones viejas; cada texto dice lo que hace el código | pendiente |
| N9.454 | Fijar el código de la carga: guardar en `estado_pipeline.json` el SHA de `main` con que empezó y que cada reanudación use ese SHA (o falle con motivo si `scraper/` cambió), para no mezclar versiones entre ejecuciones. | scraper/pipeline.py, .github/workflows/semanal.yml, tests/test_workflow.py | Prueba: una reanudación con `main` distinto usa el SHA del estado o falla con motivo; el registro de la 4.ª ejecución muestra el SHA | pendiente |
| N9.455 | La publicación de datos espera a la carga: `ejecucion_sin_parar` y «carga terminada» pasan de aviso a bloqueo en `validar --puerta` cuando la carga es completa y no ha terminado. | scraper/validar.py, tests/test_validar.py | Prueba: puerta cerrada con `estado_pipeline.json.terminada` falso en modo completa; abierta en parcial | pendiente |
| N9.456 | Recalibrar y documentar los mínimos de `resenas_cobertura` (50 %), `muestra_de_referencia` (85 %) y `fama_cobertura` (95 %) con la medida actual (34,7 %, 71,2 %, 94,4 %), apuntando en cada umbral la fecha y qué mide, para que la puerta distinga dato malo de umbral de otra escala. No baja ninguno sin decisión del usuario (N9.319, N9.321). | data/config.yaml, scraper/validar.py | Prueba: cada umbral en data/config.yaml lleva fecha y medida en el comentario y un test lo exige | pendiente |
| N9.457 | Unir la rama del pipeline `worktree-agent-a82d62c92fe758baa` (huella de entradas, intentos, `ejecutar_fase`, prueba de recorrido) a la rama de trabajo, o decir que no se hace, y corregir `docs/relevo.md` (dice que se unió, falso) y `arquitectura.md §0 bis` (dice que la del almacén está sin unir, y sí lo está). | docs/relevo.md, docs/arquitectura.md, scraper/pipeline.py | Prueba: `git merge-base --is-ancestor` verdadero y tests/test_pipeline_recorrido.py presente; relevo y §0 bis coinciden con el repositorio | pendiente |
| N9.458 | Regla de `validar` `tareas_hechas_con_evidencia`: vigila (aviso) mientras haya hechas sin prueba y bloquea al llegar a 0; la cifra entra en `docs/validacion.md`. | scraper/validar.py, data/requisitos.yaml, tests/test_validar.py | Prueba: validar lista las hechas sin evidencia y falla cuando la lista tolerada está vacía y aparece una | pendiente |
| N9.459 | Hypothesis en 3-4 funciones puras (normalización de artista y título, fechas, clave de disco, `mes_de`) con `max_examples` fijo y `derandomize` en CI. | requirements-dev.txt, nuevo:tests/test_propiedades.py | Prueba: propiedades de idempotencia y estabilidad pasan en menos de 10 s | pendiente |
| N9.460 | Prueba golden por lector (syrupy o JSON propio) y huella de estructura por fuente en `datos`, con una regla de `validar` si los items de una fuente caen más del 50 % sin cambio de código. | tests/test_lectores.py, scraper/validar.py | Prueba: 5 lectores convertidos a golden; la regla salta con una fuente simulada que cae un 60 % | pendiente |
| N9.461 | Mutación manual con mutmut en `tareas.py`, `consolidar.py` y `clasificar.py` (workflow manual, nunca en push) y tabla de supervivientes por módulo. | nuevo:.github/workflows/mutacion.yml, nuevo:setup.cfg | Informe de supervivientes; al menos una prueba nueva por cada superviviente relevante | pendiente |
| N9.462 | `vigilante.yml` abre o actualiza un Issue por alarma (etiqueta `vigilante`, idempotente) y lo cierra al resolverse. | scraper/vigilante.py, .github/workflows/vigilante.yml, tests/test_vigilante.py | Prueba: una alarma simulada crea un Issue una sola vez y se cierra al resolverse | pendiente |
| N9.463 | `datacontract lint` del bloque ODCS de `contratos.yaml` y decisión sobre subir de ODCS 3.1 a 3.2.0 (nota con las diferencias). | data/contratos.yaml, tests/test_contratos_odcs.py | Prueba: lint pasa en un directorio temporal | pendiente |
| N9.464 | `pytest-randomly` en una ejecución de prueba para listar los tests de orden dependiente; arreglar o dejar fuera con motivo. | requirements-dev.txt | Informe de fallos con la semilla | pendiente |
| N9.465 | Limpieza de tareas.yaml según los informes (sin borrar historia): anular N9.102-2.10 (918 agregadores: son 15), borrar el código y la config de iTunes y Last.fm sin clave (N9.102-2.11 ≡ N9.103-2.2), cerrar con la tabla actual N9.102-2.9 ≡ N9.103-3.8 (11.342, no 7.277), reformular N9.128 («finales buenos por segundo», no ≥0,8 consultas/s), corregir la contradicción de N9.103-5.7 (solo Álbum+EP, decidido en el mensaje 246), y fusionar duplicadas indicando «cubierta por». | data/tareas.yaml | Prueba: test_tareas pasa; las tareas anuladas llevan «cubierta por» o «anulada» | pendiente |
| N9.466 | Caché de Actions al 99 % (9,9 de 10 GB, aviso del vigilante del 21-dic durante la primera carga completa): GitHub expulsa las más viejas al llegar al tope y puede llevarse las cachés de páginas y lecturas o los índices de volcado. Limpieza propia en un workflow (gh cache delete con GITHUB_TOKEN; la sesión no puede listar cachés: el proxy lo prohíbe): borrar las de ramas cerradas, dependabot y humo, y conservar solo la última de cada familia de claves (cache-datos-*, volcado-mb-f2-*, volcado-artistas-*). Medir el tamaño por familia antes de decidir. | .github/workflows/vigilante.yml, scraper/vigilante.py | Prueba: la limpieza elige para borrar solo cachés fuera de las familias protegidas y conserva la última de cada una (lista simulada); el vigilante deja de avisar bajo el 70 % | pendiente |
| N9.467 | Imágenes lentas: la web pedía la miniatura de 200 px (-200.webp) de cada portada propia aunque aún no existe (404 + segunda petición). El índice lleva ahora `variantes_propias` (solo true si ≥95 % de las copias propias tienen su variante en disco) y la web solo pide la miniatura si es true. Quedan ~5.500 portadas sin copia propia (remotas): las genera la fase portadas de la carga. | scraper/web/principal.py, site/js/08-arranque.js | Pruebas verdes y, en la web publicada, ninguna petición 404 a -200.webp (python -m scraper.verificacion) | en_curso |
| N9.468 | Estado del arte de UX completo por pantalla: 5 análisis independientes (apps móviles de música gratis y de pago; webs de reseñas y descubrimiento; patrones por pantalla; técnico: frameworks, librerías, rendimiento; accesibilidad y navegación) y un cruce que los reconcilia en una sección nueva de docs/web.md con decisiones y tareas. Sin saltar bloqueos ni captchas. | docs/web.md | Sección en docs/web.md con fuentes leídas y no leídas marcadas, tabla de decisiones y tareas enlazadas (tests/test_docs.py) | en_curso |
| N9.469 | Alarma de tamaño de site/: ya existía (N9.308, `tamano_sitio` en validar, 422 MB = 42 % de 1 GB); se bajan los umbrales a aviso 70 % y fallo 90 % (data/config.yaml). Estimación: ~5.500 portadas propias pendientes × ~20 KB más variantes de 200 px suman unos 110–150 MB (sin medir), es decir, 53–57 % del tope. Sin comprobar en la web publicada. | data/config.yaml, scraper/validar.py, tests/test_salidas_portadas_ids.py | Prueba que falla al superar el 90 % y aviso al 70 % | en_curso |
| N9.470 | Rendimiento y accesibilidad medidos en cada subida (D1/D2 del estado del arte de UX): LCP, CLS e INP de portada y ficha, recuento de fetchpriority="high" y precargas de imagen en el DOM real (dejar 1–2 portadas), axe-core serious/critical en portada, ficha y artista con lista base tolerada, fluidez con WebKit informativa y nota sobre Lighthouse CI. | tests/e2e/vitales.cjs, data/presupuesto_rendimiento.yaml, data/axe_base.yaml, scraper/web/previa.py, site/js/01-base.js, site/js/02-portadas.js, site/js/03-listado.js, site/js/07-ficha.js, .github/workflows/pruebas.yml | Pruebas verdes en GitHub (paso «Core Web Vitals…» del trabajo fluidez) y vitales.json con 2 portadas con fetchpriority alta; en la web publicada, python -m scraper.verificacion | hecha |
| N9.471 | Accesibilidad rápida: enlace «Saltar al contenido», título y foco por pantalla, anuncio de recuentos en #vivo, lang=en en títulos y citas, frase de privacidad, ayuda en estados vacíos. Origen: N9.468 (docs/web.md, estado del arte de UX). | site/index.html, site/js/01-base.js, site/js/03-listado.js, site/js/04-vistas.js, site/js/05-artista.js, site/js/06-busqueda-datos.js, site/js/07-ficha.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | Prueba e2e de cada punto | hecha |
| N9.472 | SEO y compartir: sitemap.xml, robots.txt, canonical y og:image en a/ y d/, JSON-LD MusicAlbum solo con datos visibles. Origen: N9.468 (docs/web.md, estado del arte de UX). | scraper/web/principal.py | Prueba que comprueba los ficheros y su contenido | pendiente |
| N9.473 | Tema Auto/Claro/Oscuro con interruptor, color-scheme y dos theme-color; letras secundarias a 13 px y controles menores de 24 px. Origen: N9.468 (docs/web.md, estado del arte de UX). | site/styles.css | Prueba de contraste y tamaño táctil | pendiente |
| N9.474 | Filtros y navegación: chips combinables que se recuerdan, vista y orden como chips visibles, contador «Mostrando N de M», Géneros visible, cabecera más baja, esqueleto inicial y pantalla de error con Reintentar. Origen: N9.468 (docs/web.md, estado del arte de UX). | site/js/03-listado.js | Prueba e2e por cada requisito de la fase W correspondiente | pendiente |
| N9.475 | `recoger` volvía a pedir a MusicBrainz discos ya guardados: N9.311 los busca por id (`gid:`) y no miraba los guardados por nombre (`rg:`). Medido en el primer tramo de la carga 50832804126 (21-dic): 6.285 discos pedidos, 6.181 (98 %) ya completos. Ahora se reutiliza la entrada guardada con cualquier clave. | scraper/musicbrainz.py, scraper/recoger.py, tests/test_n9311_mbid_radares.py | tests/test_n9311_mbid_radares.py en verde y, en la carga siguiente, el registro con «ya guardados» alto y pocas consultas de red | hecha |
| N9.476 | Que una carga larga se vigile a sí misma: (a) contar en `recoger` cuántas peticiones son de cosas ya guardadas y avisar en los primeros minutos si pasan de un tope; (b) comparar el ritmo real con el estimado y avisar si se desvía mucho (el 21-dic se estimaron 2.955 s y pasaron más de 5 h sin aviso); (c) una prueba de «segunda pasada»: con la caché real de la rama `datos`, repetir la fase no debe pedir casi nada. La prueba humo no lo vio porque solo mira que las fases acaben, no cuánto piden. | scraper/recoger.py, scraper/humo.py, data/config.yaml | Prueba que quita el arreglo N9.475 y comprueba que la alarma salta; y con el arreglo no salta | pendiente |
| N9.477 | Trabajar sin cargas completas: un cambio de código recalcula solo las fases afectadas y las que dependen de ellas, sobre lo ya guardado; la carga normal es la incremental (21 días); la completa, solo la primera vez o al ampliar los años. (a) comprobar que esta carga deja los candidatos en `datos` (el 21-dic no había: «candidatos previos: no», por eso hubo que hacerla completa); (b) ejecutar de verdad una incremental y medirla; (c) que el workflow no acepte `completa` si ya hay candidatos, salvo que se pida expresamente con motivo; (d) al cambiar código, calcular qué fases tocan y lanzar solo esas (`fases=` ya existe, hoy se elige a mano). | scraper/pipeline.py, .github/workflows/semanal.yml | Una incremental real terminada y medida, y una prueba que cambia una regla de clasificación y no hace ninguna petición de red a las fuentes | pendiente |
| N9.478 | Páginas de artista que decían algo falso y «discos» que no lo son (auditoría de la web publicada, 21-dic). (a) 1.800 artistas identificados cuya ficha aún no se ha recogido salían como «no está identificado en MusicBrainz»: ahora salen con su enlace, foto y seguidores (1.099 ganan foto) y un aviso cierto. (b) 35 registros fuera de la web sin esperar a una carga: listas de favoritos, avisos «new album and tour», un homenaje a Dolly Parton, ruido blanco y «frecuencias curativas» en serie, e identificadores repetidos. | scraper/web/artistas.py, scraper/consolidar.py, scraper/web/principal.py, scraper/validar.py, data/config.yaml, data/revision_descartes.csv, site/js/05-artista.js, site/i18n/es.json, site/i18n/en.json | tests/test_consolidar.py y tests/test_web_artista.py en verde y, en la web publicada, Yellow Magic Orchestra sin «no está identificado» y White Noise Radiance sin discos | hecha |
| N9.479 | La puerta de publicación no frenaba nada desde el 5-dic: `validar --puerta | tee` devolvía el resultado de `tee` y se publicaba con «PUERTA: cerrada». Ahora su resultado para la publicación, se compara con la última validación (cierra lo que empeora, enseña aparte lo que ya fallaba) y corre sobre la web entera. El mismo fallo, corregido en la revisión de workflows. | .github/workflows/publicar-rama.yml, .github/workflows/pruebas.yml, scraper/validar.py, tests/test_validar.py, tests/test_workflow.py | tests/test_workflow.py y tests/test_validar.py en verde y el registro de «Publicar la rama de trabajo» con «PUERTA: abierta» | hecha |
| N9.480 | Medir la web publicada de verdad tras cada publicación (móvil 390×844, procesador ×4 más lento en ficha y filtro): saltos, KB por acción, letra, controles, volver, filtros, artista, compartir, mapa del sitio. Si algo no cumple, la publicación sale en rojo. | tests/e2e/publicada.cjs, .github/workflows/publicar.yml | El paso «Medir la web publicada en un móvil» en verde en la publicación | hecha |
| N9.481 | Portadas nuevas en nuestra web cada día, sin esperar a una carga grande ni pedir permiso: portadas.yml mira cada noche si quedan portadas de webs ajenas y lanza solo las fases portadas y web. El 21-dic: 132 de 1.372 de inicio y ninguna miniatura de 200 px. | .github/workflows/portadas.yml, scraper/portadas_diarias.py, data/config.yaml, tests/test_portadas_diarias.py | La primera ejecución nocturna en verde y, en la web publicada, menos de 5 portadas de inicio de webs ajenas (salvo las que no existen) | en_curso |
| N9.482 | El año entero (722 KB) se bajaba por detrás al hacer scroll (en iPhone siempre) y al abrir «Lo mejor»: competía con las portadas. Ahora solo se pide al ir a buscar o al filtrar por fuera de lo cargado, y «Lo mejor» usa un fichero de 100 discos por año y familia (~15 KB). N9.75 y N9.102-4.9 lo daban por resuelto con una medida demasiado corta. | site/js/08-arranque.js, site/js/06-busqueda-datos.js, scraper/web/principal.py, scraper/web/manifiesto.py, tests/e2e/web.mjs, tests/e2e/publicada.cjs, tests/test_web_top.py, data/requisitos.yaml | X286 y X287 en verde y, en la web publicada, node tests/e2e/publicada.cjs con N9.75 y N9.102-4.9 en ✓ | hecha |
| N9.483 | Buscar decía «Nada para wilco. Se busca en todos los años» habiendo discos que casaban (de David y Alex Wilcox; de Wilco no hay ninguno, como se apuntó por error): el rango «Reciente» (5 meses) no se enseña al buscar pero recortaba los resultados (y los de un sello). Ahora solo limitan las fechas elegidas, que se ven con su etiqueta. | site/js/06-busqueda-datos.js, tests/e2e/web.mjs, tests/e2e/publicada.cjs, data/requisitos.yaml | X288 en verde y «buscar deftones» con su disco de 2025 en tests/e2e/publicada.cjs sobre la web publicada | hecha |
| N9.484 | Trece fallos encontrados al leer entero el JavaScript de la web y confirmados en la web publicada: filtros que se arrastran entre pantallas (Géneros, Lo mejor, Próximos, Mi música), texto que se queda en el buscador, Atrás que no vuelve, «sin reseñas» cuando falla la red, enlaces rotos sin aviso, guardados que desaparecen, notas de una sola reseña arriba y días inventados. La causa común: cada botón borraba su propia lista de filtros a mano; ahora hay una sola (sinFiltros). | site/js/, site/i18n/, tests/e2e/web.mjs, data/requisitos.yaml | X290 a X293 en verde y las mismas comprobaciones repetidas en la web publicada | hecha |
| N9.485 | Web con servidor y base de datos (docs/arquitectura.md, N9.485): piloto de búsqueda y géneros con Cloudflare Workers + D1 en plan gratuito, con los ficheros actuales como respaldo. | docs/arquitectura.md, site/js/06-busqueda-datos.js | Piloto medido desde la web: buscar y abrir un género en menos de 300 ms y 15 KB en el percentil 75, 0 € y, con el servidor apagado, la web sigue funcionando | en_curso |
| N9.486 | Terminar la revisión del código leído entero, fichero a fichero: falta styles.css, index.html y todo scraper/ (unas 19.500 líneas). Cada fallo se confirma antes de apuntarlo. | data/revision_ficheros.yaml, scraper/, site/styles.css, site/index.html | data/revision_ficheros.yaml sin ningún fichero pendiente: cada uno leído entero, con veredicto (se queda, simplificar, sustituir, archivar), con la alternativa ya existente que se miró y con sus tareas; lo comprueba tests/test_revision_ficheros.py | en_curso |
| N9.487 | Ningún fichero de `datos` llega a los 100 MB que rechaza GitHub: novedades.db (81,5 MB el 21-dic a las 23:36, 15 MB más que por la mañana) baja a 32,6 MB comprimiendo la caché; discos.json, un disco por línea (68 → 54 MB); y si alguno se pasa, se deja fuera y lo demás se guarda. N9.309 solo avisaba al final de la carga, cuando ya no servía. | scraper/almacen.py, scraper/cache_almacen.py, scraper/pipeline.py, scraper/http.py, scraper/datos_io.py, data/config.yaml | tests/test_tamano_git.py en verde y, en la rama datos tras la siguiente reanudación, novedades.db por debajo de 45 MB | en_curso |
| N9.488 | Géneros, filtrar un género en todas las fechas y Mi música bajan 1.537 KB cada una (medido el 21-dic en la web publicada). Sin servidor ni cuentas: recuento de géneros en un fichero pequeño, un fichero por género con sus discos por tandas y Mi música con la ficha de cada guardado. | scraper/web/, site/js/, tests/e2e/web.mjs, tests/e2e/publicada.cjs | Las tres por debajo de 100 KB en la web publicada, con el mismo resultado que hoy | hecha |
| N9.489 | Los requisitos en rojo de la última validación (R5, R19, R26, R30, R31, C1, J4, J6, R42, R44, P41, P9, X102, X132, X133, X135, P15): por cada uno, la causa y si es fallo real, dato que falta por la carga o medida mal hecha. | scraper/validar.py, data/requisitos.yaml | Cada requisito en verde o con su causa y su tarea escritas | pendiente |
| N9.490 | Listado de sellos: índice de los 6.857 sellos que ya tienen los discos, con su número de discos, buscador y orden, y la página de cada uno pidiendo solo sus discos (hoy filtrar por sello baja los años enteros y no hay listado). 2.090 discos no traen sello. | scraper/web/, site/js/, tests/e2e/web.mjs | Prueba en navegador: el listado cuenta como los datos y abrir un sello pide menos de 100 KB | pendiente |
| N9.491 | Búsqueda como la de Spotify o Tidal: resultados agrupados (artistas, discos, sellos), lo más conocido primero, y erratas sin bajar todos los discos (hoy 1,5 MB). Canciones: hoy no se pueden buscar. | scraper/web/buscar.py, site/js/06-busqueda-datos.js | Lista fija de búsquedas reales (con erratas) con el resultado esperado entre los tres primeros | pendiente |
| N9.492 | 20 años de discos (hoy solo 2025, 2026 y lo anunciado de 2027): decidir servidor con base de datos o base de datos en la propia web antes de cargar años viejos. | docs/arquitectura.md, servidor/ | Medida con 180.000 discos simulados: género y año, género en 20 años por nota, sello y búsqueda con erratas | pendiente |
| N9.493 | Que el estado diga la verdad: `docs/estado.md` calcula «quedan 9 días» con un plan del 5-dic (data/plan_cierre.yaml) y 618 de 636 tareas cuelgan del mismo paso (K2). Lo que falta sale de los bloques de data/tareas.yaml; lo «hecho en código» se cierra con el registro de la carga o vuelve a pendiente (N9.129). | scraper/estado.py, data/plan_cierre.yaml | Prueba: estado.md enseña tareas abiertas por bloque y ninguna cifra de días escrita a mano | pendiente |
| N9.494 | La portada parpadeaba y las fotos no cargaban al bajar (22-dic, mensaje 439). Causas: cada tanda nueva borraba y rehacía la página entera; las portadas se cancelaban al alejarse y se volvían a pedir desde cero en cada parada del dedo (y un vigilante que debía apagarse seguía encendido por un `disconnect` metido en un comentario); las tarjetas lejanas se vaciaban y rellenaban; en las listas por meses cada tanda recolocaba lo que ya se veía; y al tocar un artista la pantalla vieja se quedaba quieta hasta que llegaba su fichero. Las pruebas no lo veían: el vaciado de tarjetas estaba apagado bajo automatización. | site/js/02-portadas.js, site/js/03-listado.js, site/js/04-vistas.js, site/js/06-busqueda-datos.js, site/styles.css, tests/e2e/web.mjs | X297 y X298 en Pruebas, y en la web publicada: 0 tarjetas quitadas y 0 portadas pedidas dos veces al bajar | hecha |
| N9.495 | Demasiados documentos: 40 ficheros .md (15 en docs/ y 25 en subcarpetas) y arquitectura.md de 847 KB, que nadie puede leer entero. Dejar lo vigente (arquitectura actual, requisitos, tareas) y pasar el historial y los informes a una carpeta aparte. Borrar algo, solo con el visto bueno del usuario. | docs/README.md, docs/arquitectura.md, tests/test_docs.py | Prueba: los documentos vigentes suman menos de 150 KB y docs/README.md los enumera | en_curso |
| N9.496 | ReGen Magazine prohíbe desde el 21-dic que se lea su web (robots.txt; el 14-dic lo permitía). Ya no se lee. 105 discos publicados solo tienen esa fuente (R51 en rojo): buscarles otra fuente que sí lo permita (MusicBrainz, Deezer) y retirar los que no la tengan. Y que la puerta de publicación compare con una validación hecha con los MISMOS datos: el 22-dic cerró el paso a un arreglo de la web por este cambio de datos. | data/fuentes.yaml, scraper/validar.py, .github/workflows/publicar-rama.yml | R51 en verde; prueba: un requisito que falla igual con el código de main y los mismos datos no cierra la puerta | pendiente |
| N9.499 | Fuentes que ya no dan nada en la carga: `popmatters` (bloqueo HTTP 406 en todas las cargas), `beatsperminute` (355 → 0) y `bpm_mejores` (50 → 0; la lista de 2026 responde 404), y `getreadytorock` (541 → 145). Saber la causa de cada una sin saltarse ningún bloqueo; si está bloqueada, apagarla con nota. | data/fuentes.yaml | Cada fuente activa da datos o está apagada con su motivo (R5 y robots_por_fuente en verde) | pendiente |
| N9.500 | Lo que el usuario ve el 22-dic: (1) al recargar salían las fotos solas y el resto de golpe; (2) fotos lentas al bajar rápido (prioridad baja fija, hueco gris, limpieza de la caché con cada foto); (3) la portada de la ficha se tiraba y se pintaba otra. Publicado el 22-dic y mirado fotograma a fotograma en la web real (móvil simulado, procesador ×4 más lento): ya no salta nada, pero la pantalla se queda en blanco menos de 0,1 s antes de pintarse. Queda: ese blanco, la primera visita (la previa de Python aún sale sin pestañas ni fechas) y la portada grande de la ficha, que viene de Deezer (0,4 a 1,4 s). | site/index.html, site/js/, site/sw.js, scraper/web/portadas.py | X299, X300 y X301 en verde y la recarga de la web publicada mirada fotograma a fotograma | en_curso |
| N9.501 | Fallos de la web con los datos del 22-dic: un disco con una sola reseña quedaba por encima de otro con 6 a 10 de nota parecida en Lo mejor; la cabecera del artista medía 766 px en el móvil (biografía y miembros tapaban los discos); y cuatro pruebas daban por fijos unos datos que cambian (portadas de la semana, discos del artista). | scraper/web/resenas.py, site/js/05-artista.js, tests/e2e/web.mjs, tests/e2e/vitales.cjs | F5, D1, D4, U9, U10 y X126 en verde en Pruebas con los datos del 22-dic y vistos en la web publicada | en_curso |
| N9.502 | Portadas de revistas: se copiaban sin mirar robots.txt y una imagen que no se abre se tomaba por fallo de red y se volvía a pedir en cada ejecución. | scraper/portadas.py, tests/test_portadas.py | Prueba: con robots.txt que lo veta no se pide, y la imagen ilegible queda apuntada | en_curso |
| N9.503 | Un solo sistema de copia de portadas en vez de tres (caa, ext y propia), y copiar también las que faltan: el 22-dic, en 2025 y 2026, 5.339 de 18.128 discos piden la foto a Deezer o Bandcamp (todos sin reseñas) y 2.741 usan la copia antigua. Calcular antes el tamaño para no pasar del límite de 1 GB. | scraper/portadas.py, scraper/web/portadas.py, data/config.yaml | En la web publicada ninguna portada del listado sale de otro dominio y el sitio sigue por debajo de 900 MB | pendiente |
| N9.504 | Comparar con medidas la carga de fotos y el cambio de pantallas hechos a mano con lo ya existente: carga perezosa del navegador e idiomorph o morphdom, y la previa hecha con la misma plantilla que la web. Se adopta solo si iguala o mejora: fotos vistas al bajar rápido, fotogramas al recargar y líneas de código. | site/js/02-portadas.js, site/js/01-base.js, scraper/web/previa.py | Tabla de medidas antes y después en docs/web.md y decisión apuntada en data/revision_ficheros.yaml | pendiente |
| N9.508 | Página de artista: los discos salen primero como tarjetas y, al llegar su fichero, desaparecen y salen como lista de la discografía. Es un salto que se ve. Pintarlos desde el principio donde van a quedarse. | site/js/05-artista.js | Prueba: con el fichero del artista tardando 2 s, ningún disco cambia de sitio ni de formato al llegar | pendiente |
| N9.509 | Código escrito y probado que ninguna carga usa: lector de reseñas de Pitchfork y Consequence, comprobación de enlaces de reseñas, país y años de artistas desde Wikidata, tablas de artistas, regla de TheAudioDB, y avisos de regresión y de tamaño del almacén. Decidir uno a uno: conectarlo o archivarlo (con el visto bueno del usuario). | scraper/medios_lectores.py, scraper/medios_enlaces.py, scraper/wikidata_artistas.py, scraper/artistas_esquema.py, scraper/theaudiodb_artistas.py, scraper/almacen.py | Prueba automática: ningún fichero de scraper se queda sin que lo use una fase, un workflow o una herramienta declarada | pendiente |
| N9.510 | Leer las tablas de críticas de Wikipedia con la librería mwparserfromhell en lugar del lector de plantillas hecho a mano, si da lo mismo o más. | scraper/criticas_wikipedia.py, requirements.txt | Con los artículos ya guardados, mismas críticas o más que con el lector actual, y menos líneas de código | pendiente |
| N9.511 | Radar de Deezer: si la lectura se cortaba o Deezer frenaba a mitad, se perdía todo lo preguntado, y un corte al guardar dejaba el fichero roto y la fuente parada. | scraper/radar.py, tests/test_servicios.py | Prueba: con un bloqueo a mitad queda guardado lo ya preguntado, y con un fichero roto la fuente vuelve a empezar | en_curso |
| N9.512 | Usar Protego para leer robots.txt y feedparser para los RSS en lugar del código hecho a mano, si dan lo mismo. | scraper/http.py, scraper/lectores.py, requirements.txt | Con los robots.txt y feeds guardados de todas las fuentes, mismas decisiones y mismas entradas que hoy; toda diferencia explicada | pendiente |
| N9.513 | Recogida: calcular una sola vez los artistas de interés para los tres radares, dejar una sola forma de búsqueda inversa y pasar menos variables sueltas entre fases. | scraper/radar.py, scraper/recoger.py, scraper/busqueda_inversa.py | Misma salida que hoy en tests/test_recoger_equivalencia.py y menos segundos en la prueba de humo | pendiente |
| N9.514 | MusicBrainz: la fecha y el tipo de un disco ya encontrado se guardaban para siempre; si el disco se retrasaba o se concretaba el día, la web no se enteraba. | scraper/musicbrainz.py, tests/test_n9311_mbid_radares.py | Prueba: con un volcado más nuevo la fecha se corrige sin peticiones; tras la siguiente carga, contar cuántos discos cambian de fecha | en_curso |
| N9.515 | Archivar la propuesta de géneros ya aplicada (taxonomia_propuesta, simular_taxonomia y su documento), con el visto bueno del usuario; antes, mover a la validación las dos funciones que usa. | scraper/simular_taxonomia.py, scraper/validar.py, data/taxonomia_propuesta.yaml, data/taxonomia.yaml | Pruebas en verde y la validación da el mismo resultado; ningún texto cita programas que no existen | pendiente |
| N9.516 | Publicar repetía siempre unos 5 min de pruebas de navegador que ya habían pasado: comparaba el número de versión y nunca coincidía. Ahora compara el contenido. | .github/workflows/publicar-rama.yml, tests/test_workflow.py | En la siguiente publicación (con esto ya en main) el paso dice «Reutilizo la prueba en navegador» y tarda menos de 2 min | en_curso |
| N9.517 | La carga semanal que el usuario quitó el 19-dic se habría vuelto a lanzar sola a los 8 días de la última recogida (hacia el 29-dic). Ahora solo si se activa en la configuración. | scraper/pipeline.py, scraper/estado.py, data/config.yaml, tests/test_web_y_fases.py | Prueba: con datos de hace 8 días la revisión diaria no lanza nada; el 30-dic no hay una carga lanzada sola | en_curso |
| N9.518 | Limpieza del arranque: órdenes y formato antiguos de volcado_mb, la lista de fases repetida en fases.py y el paso provisional de Pruebas que reclasifica los datos. | scraper/volcado_mb.py, scraper/fases.py, .github/workflows/pruebas.yml | Pruebas en verde con el mismo resultado y volcado construido igual | pendiente |
| N9.519 | El enlace «Fuentes» del pie de la web daba error 404: apuntaba a un documento que se juntó con otro. | site/index.html, tests/test_docs.py | Prueba: los enlaces de la web a documentos del repositorio existen; en la web publicada «Fuentes» abre el documento | en_curso |
| N9.520 | Ordenar los estilos: 147 selectores definidos más de una vez (la tarjeta de lista, 6 veces) y 12 clases sin uso. Una sola definición por pieza. | site/styles.css | Capturas de las pantallas iguales antes y después en móvil y escritorio, y ningún selector repetido fuera de los cambios por ancho | pendiente |
| N9.505 | La comprobación contra la web publicada (docs/verificacion.md) solo busca una palabra en el fichero de código: da por buena la recarga sin saltos mientras el usuario veía el parpadeo. Cambiarla por acciones reales en un navegador sobre la web publicada. | scraper/verificacion.py, data/verificacion.yaml, tests/e2e/publicada.cjs | Cada línea de docs/verificacion.md sale de una acción en el navegador; con el código del 21-dic la recarga saldría en rojo | pendiente |
| N9.506 | Quitar data/fichas (30 MB): repite lo que ya va en el fichero de cada disco (data/d) y la web solo lo usa si ese falta. | scraper/web/principal.py, scraper/web/manifiesto.py, site/js/07-ficha.js | La ficha se abre igual por clic y por enlace directo, y un disco inexistente avisa; el sitio pesa 30 MB menos | pendiente |
| N9.507 | Los datos de la web repiten cada disco en 8 clases de fichero (unos 310 MB, más 129 MB de páginas que solo saltan a la web; medido en local el 22-dic). Probar con datos reales dos caminos gratuitos y sin cuenta: una sola base SQLite leída por trozos desde el navegador, y Pagefind o MiniSearch para buscar. Medir género y año, artista, búsqueda y ficha en móvil, y peso total. | scraper/web/, site/js/06-busqueda-datos.js | Tabla con tiempos y peso de hoy y de cada camino en docs/arquitectura.md (N9.485), y decisión apuntada en data/revision_ficheros.yaml | pendiente |
| N9.498 | Un artista que publica en masa llena la web: Rumonoise (1 oyente en ListenBrainz) tiene 249 discos en el catálogo y ocupa 85 de los 1.497 del índice de la portada. Regla general y configurable (discos por artista y mes sin reseña ni oyentes), nunca un nombre escrito a mano. | data/config.yaml, scraper/clasificar.py | Ningún artista sin reseñas pasa del tope configurado en el índice de la portada (comprobación en scraper/validar.py) | pendiente |
| N9.497 | Que un fallo de la carga se vea: (a) la prueba en navegador de la carga falla y la ejecución sale en verde (el fallo se traga con un `|| echo`); (b) arreglar las pruebas que se paran por los datos (web.mjs, selector de orden de la ficha: usa el artista con más discos y con discografía completa ese selector no sale). | .github/workflows/semanal.yml, tests/e2e/web.mjs | Una carga con la prueba en navegador fallida se distingue de una buena sin abrir su registro; la prueba completa llega hasta el final con los datos de la última carga | en_curso |
| N9.521 | Comprobaciones que no comprueban (vistas al leer scraper/validar.py entero, 22-dic): (a) `capturas_al_dia` mira la fecha del fichero en disco, que en GitHub es siempre la de la descarga: da 0 días aunque las capturas sean viejas; (b) hay dos registros de términos de uso y el segundo (revision_terminos.csv) no se guardó nunca: su comprobación está en rojo desde que se creó; (c) el contraste y el foco se midieron una vez el 13-dic y la prueba lee ese fichero fijo, no la web; (d) `verificacion` da por hecho un cambio si un texto aparece en el código; (e) mínimos de 50 % y 60 % escritos en el código; (f) los mensajes 303, 353 y 354 no están apuntados; (g) el peso de la primera pantalla tiene un objetivo de 150 KB, pero el límite que se exige se subió de forma provisional a 1.100 KB el 14-dic y sigue ahí. | scraper/validar.py, data/requisitos.yaml, tests/test_contraste_foco.py, scraper/verificacion.py, tests/e2e/web.mjs | Para cada una, una prueba que la hace fallar con un caso malo (capturas viejas, fuente vetada sin apuntar, contraste roto a propósito) | pendiente |
| N9.522 | scraper/validar.py tiene 2.609 líneas y 97 comprobaciones en un solo fichero, con dos lectores de YAML iguales. Partirlo por temas (fuentes, géneros, artistas, web, procesos) sin cambiar ningún resultado. Y dejar una sola lista de trabajo: hoy hay tres (data/tareas.yaml, data/mejoras.yaml con 19 pendientes y data/plan_cierre.yaml). | scraper/validar.py, data/mejoras.yaml, data/plan_cierre.yaml | Los mismos estados comprobación a comprobación antes y después con los datos de la última carga | pendiente |
| N9.523 | Repasar los 170 ficheros de pruebas, que no estaban en el repaso: qué comprueba cada uno de verdad, cuáles solo buscan un texto en el código o leen datos fijos, y cuáles se repiten. | tests/, data/revision_ficheros.yaml | Los 170 con conclusión en data/revision_ficheros.yaml y las pruebas débiles apuntadas | pendiente |
| N9.524 | Ordenar los documentos (con el visto bueno del usuario): docs/arquitectura.md tiene 5.585 líneas y analiza la misma fase hasta seis veces (8-dic, N9.81, N9.102, N9.103, N9.106 y docs/pipeline/carga-2026-12-21); ningún proceso ni prueba lee esa carpeta. Dejar una versión vigente por tema y mover lo viejo a un archivo. | docs/arquitectura.md, docs/web.md, docs/progreso.md, docs/README.md | Cada fase aparece una sola vez en docs/arquitectura.md; ningún enlace a un documento que no existe (prueba en tests/test_docs.py) | pendiente |
