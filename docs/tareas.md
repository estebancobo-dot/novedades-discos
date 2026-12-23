# Lo que falta por hacer

Lo escribe `python -m scraper.tareas` desde `data/tareas.yaml`. Se hace de arriba abajo. Una tarea se cierra cuando su comprobación pasa y se ha visto en la web publicada.

**36 abiertas** en 6 bloques. Cerradas (con su motivo, en `data/tareas_cerradas.yaml`): 620 hechas, 106 unidas a otra y 158 descartadas.

## 1. Fotos y rapidez en todas las pantallas (5)

1. **N9.503** · en curso — Un solo sistema de copia de portadas para todo el catálogo, sacadas de Cover Art Archive y no de Deezer (sus condiciones prohíben copiar). Hoy hay tres sistemas; 5.339 discos piden la foto fuera, 2.741 usan una copia de 250 px que se ve borrosa y los discos sin reseñas no se copian nunca.
   - Se comprueba: En la web publicada ninguna portada de los listados sale de otra web salvo las que solo existen en Deezer, Bandcamp o como imposibles, y el sitio pesa menos de 900 MB
   - Encontrado: 23-dic: 1.783 copias propias salían de Deezer, que lo prohíbe: la web ya no las usa y enseña su foto desde Deezer (500 px). Las de Cover Art Archive, en los repositorios de 2025 y 2026.
   - Condiciones leídas el 22-dic: Deezer «not authorised … to make any local copy of any Content»; Cover Art Archive no prohíbe copiar ni pone límite de ritmo (los derechos son del dueño de cada portada)
   - 14.796 de 18.362 discos ya tienen esa dirección en data/discos.json; muestra de 24 a 500 px: existen las 24, 2-8 s cada una
   - `--seco` para el número exacto y el peso
   - pendientes_propias: todos los discos (primero recientes, después por importancia); la copia de 500 px que ya hay en casa se aprovecha sin red
   - Sustituir las copias que salieron de Deezer por las de Cover Art Archive; donde no haya otra, enseñar la de Deezer sin copiarla
   - Quitar los bucles y ramas de caa y ext; borrar esas carpetas solo con el 98 % copiado (estimado: de 779 a unos 656 MB)
   - Dejar la decisión escrita en data/terminos.yaml
   - Propuesta del 22-dic (el usuario dijo que sí el 22-dic, mensaje 470): las portadas salen del sitio principal a un repositorio público por año del disco, cada uno con su propia web de GitHub (1 GB cada una); sin cuenta nueva, gratis y sin tope por catálogo
   - Cada portada en AVIF a 400 y 800 px (calidad 50). Medido con 39 portadas: 14,7 y 46,5 KB de media; estimado 455 MB para 2025 y 419 MB para 2026. En WebP a 800 serían 1.177 MB
   - La copia la hace la Action del propio repositorio de portadas (lee la lista pública de la web): no hace falta ningún secreto. Reanudable; con 3 s entre peticiones, unas 12 o 13 horas en total (la primera estimación de 3 a 4 horas no contaba con esa pausa)
   - Al terminar se quita site/img: el sitio baja de 738 a unos 447 MB
   - Descartado: guardar solo algunas a 800 px (el usuario no lo quiere a medias), wsrv.nl (límite de peticiones para galerías) y otros alojamientos (piden cuenta)
   - 22-dic, condiciones de Deezer releídas: el uso sin ánimo de lucro ya es el único que admiten, y aun así prohíben copiar (III.4) y juntar su contenido con imágenes (III.2). Pasar todas las portadas posibles a Cover Art Archive y buscar otra fuente para las 1.336 que solo están en Deezer (441 tienen ficha en MusicBrainz). Anotarlo en data/terminos.yaml
   - 22-dic: portadas-2025 y portadas-2026 con acceso y Pages activos; probado con 20 portadas en cada uno (40 de 40 publicadas, unos 51 KB por disco entre las dos copias). Los dos repositorios se turnan para no pedir el doble de deprisa. Copia entera lanzada el 22-dic a las 10:29 UTC con permiso del usuario: 2025 primero; 2026 a las 17:47 UTC por su revisión diaria (2025, a las 4:17)
   - Después: que la web use esas portadas (srcset 400 y 800, scraper/web/portadas.py y site/js/01-base.js) y quitar site/img
   - sw.js solo guarda img/*.webp|jpg|png: añadir las AVIF de portadas-AAAA (GitHub Pages las caduca a los 10 minutos). wsrv.nl medido el 22-dic: 2,7 s la primera vez y 0,1 s después, frente a 0,16 s la copia propia
   - 22-dic: la web ya sabe usarlas (índice «pa:<año>/<id>», 400 y 800 px, color medio, caché del móvil, respaldo al original); probado con la copia simulada completa. Faltan los pasos de docs/progreso.md al acabar la copia
   - 22-dic, contado en data/discos.json: 3.567 discos sin portada de Cover Art Archive: 1.180 de revista, 299 de Bandcamp, 1.336 solo de Deezer y 752 sin ninguna. 2.407 de ellos no están emparejados con MusicBrainz: emparejarlos es lo primero que hay que probar; los otros 1.160 sí lo están y allí no consta portada (volver a preguntar al acabar la copia, no a la vez)
   - 22-dic, probado sin red: emparejar los 2.407 con las discografías ya guardadas (data/artistas.json) solo da 38, y 22 son versiones de un disco que ya está enlazado. No sirve; queda preguntar a MusicBrainz (carga: avisar antes)
   - 22-dic noche: 2025 completo (7.620) y 1.702 de 2026; Cover Art Archive respondió 429 a las 18:44 y se paró. Quedan 5.452: una tanda al día a 5 s (unos 2 días). El copiador antiguo de la carga se ha retirado
2. **N9.500** · en curso — Lo que se ve al abrir y en la ficha: escribir la portada entera ya hecha dentro de la página (medido: lista completa de 1,4 a 0,7 s) y que la foto grande de la ficha salga de la copia propia al instante; de Cover Art Archive no se pide nada en vivo (6 a 8 s hoy). Quitar también el blanco de menos de 0,1 s al recargar.
   - Se comprueba: En la prueba por pantalla (N9.525) la portada enseña la lista completa sin esperar a los datos y la ficha su foto; en la web publicada, recarga mirada fotograma a fotograma
   - Publicado el 22-dic: fin de los saltos al recargar, cargador que no cancela, color medio
   - Descartado por medida el 22-dic: un solo fichero de código, recortar inicio.json, no bajar inicio_resto, pedir la foto grande a 600 en vez de 1000
3. **N9.111** · en curso · espera a N9.525, N9.503 — Fotos al bajar rápido: pedirlas con margen desde el principio y no un segundo después (medido: tres pantallas de fotos de 2,5 a 2,0 s). Criterio: 2 huecos como mucho a 0,3 s de parar y ninguno a 1 s.
   - Se comprueba: Prueba por pantalla (N9.525) en móvil y escritorio, y medido en la web publicada
   - Encontrado: 22-dic: con la carga del navegador, al bajar rápido con mala red las 4 fotos a la vista tardan 3,5 s: no cumple. Lo que queda es el peso y el servidor de las fotos: depende de las copias propias (N9.503). 23-dic (mensaje 506): se piden 3.000 px antes de verse (el navegador, 1.250); a 20 Mb/s, huecos al parar en seco tras bajar muy deprisa: 10, 10, 16 y 21 de 68 en cuatro medidas (antes 21 de 64, una medida): mejora modesta, no cumple; 1,5 s después solo faltan 2 discos que no tienen portada
4. **N9.596** · espera a N9.503 — Portadas que faltan o son pequeñas: 574 discos de 17.691 sin portada (107 con reseña) y 2.803 copias propias de 400 px o menos (la pantalla del móvil del usuario pide 483)
   - Se comprueba: Menos discos sin portada en la validación, y la prueba «a la resolución de la pantalla» sin excepción para las copias propias
   - Encontrado: Subir portadas.propia_lado de 400 a 600 obliga a volver a copiar las de Bandcamp y revistas; la web ocupa 792 MB de 1 GB, así que va después de quitar las copias que ya están en los repositorios por año 23-dic: quedan 721 sin foto (103 con reseña). Causas medidas: 63 tienen su página de Bandcamp enlazada y no se leía; en Deezer aparecen 31 de 330 al comparar mejor los títulos; el resto no está en ninguno de los dos. Hecho en código, falta una carga. Las 2.263 copias propias de 400 px se harán de 600 cuando el usuario autorice borrar las 15.636 fotos que ya no usa la web (471 MB: 8.162 de img/p, 7.131 de img/caa y 343 de img/ext). 23-dic: las 480 copias de revistas y Bandcamp se rehacen a 600 px con el mismo nombre (scraper/portadas.py::mejorables), desde el original de WordPress si existe. Falta la carga de portadas.
5. **N9.587** · en curso — La portada escrita en la página vale para el día en que se abre: ninguna foto se vuelve a crear ni parpadea aunque los datos sean de días antes. Los cinco puntos de interés son un solo elemento.
   - Se comprueba: Prueba «abierta días después de los datos» en verde en GitHub, topes de fluidez y pantallas cumplidos, y visto en la web publicada un día después de los datos
   - Encontrado: 23-dic: con los datos del 22 y abierta el 23 se rehacían 6-7 portadas y la página saltaba. En local: 0 rehechas, 0 px de salto, 1.295 elementos (antes 1.560) y todas las fotos a la vista en 2,2 s (antes 5,3).

## 2. Pantallas y uso frente a las mejores webs de música (4)

6. **N9.568** · en curso — Artistas sin foto ni seguidores (1.883 de 12.012, Queen y Metallica entre ellos): su número de Deezer por Wikidata, con el identificador de MusicBrainz y sin buscar por nombre. Y al revés: un grupo desconocido que se llama como uno famoso (hay otro «The Beatles») no lleva su foto ni sus seguidores.
   - Se comprueba: Tras la próxima carga de artistas, Queen, David Bowie, The Cure y Metallica con foto y seguidores en la web publicada, y The Beatles (el desconocido) sin ellos
   - Encontrado: 22-dic: hecho en código: el número de Deezer sale de Wikidata por el identificador de MusicBrainz, y un desconocido que se llama como un famoso no hereda sus seguidores. Medido: Wikidata enlaza 345 de 1.883, y 187 de los 201 con más de 10.000 oyentes. Falta verlo en una carga
7. **N9.531** · en curso · espera a N9.529, N9.503 — Fotos en la página de artista: la portada de los discos que no son nuestros (92 % de las filas salen sin nada) pedida solo al verse la fila, y la foto del artista sin pasar por Deezer en cada visita.
   - Se comprueba: En 20 artistas conocidos, al menos la mitad de las 12 primeras filas con foto, y abrir un artista no pide nada a api.deezer.com
   - Encontrado: 22-dic: portadas de la discografía: 55 de 70 filas con foto en 6 artistas conocidos (antes, el 92 % sin nada). La foto del artista ya no da el rodeo por la API de Deezer (medido: 0,2 s en vez de 1 s) y quien no tiene enseña su inicial; llega con la próxima carga. No se copia: las condiciones de Deezer no lo permiten
   - Medir antes con 200 discos cuántas portadas existen y cuánto tardan
   - Foto del artista: Wikidata exige citar al autor; la de Deezer no se puede copiar
8. **N9.576** · en curso — Discos recientes sin portada en la primera pantalla aunque su reseña la enseña (Empath, It’s Wilde): un disco que ya tenía género salía antes de mirar la foto de su reseña, y Blues Blast nombra las suyas «…album.jpg».
   - Se comprueba: Tras la próxima carga, Empath e It’s Wilde salen con su portada en la web publicada
   - Encontrado: 22-dic: hecho en código. Probado con las páginas reales: 33 de 45 discos de esas revistas recuperan su portada, y miradas una a una son portadas. Falta verlo en una carga
9. **N9.605** · en curso — Completar el análisis de uso y navegación (mensaje 512): el del 22-dic fue pantalla por pantalla y no miró la hoja de Filtros y Ajustes ni los caminos de principio a fin (encontrar un disco, filtrar y volver, guardar y recuperar, seguir a un artista); faltan iPhone, letra al 200 % y 320 px de ancho, y mirar las fichas con poca información (sin críticas, sin foto, sin biografía, artistas con el mismo nombre)
   - Se comprueba: Tabla en docs/web.md con cada camino, los toques que pide y lo que se corrige; cada camino con su prueba en tests/e2e/pantallas y mirado en la web publicada
   - Encontrado: 23-dic: la comparación de capturas encontró en Filtros tres desplegables sin estilo que el análisis no había visto (N9.604) 23-dic: caminos enteros con prueba y tabla en docs/web.md; falta iPhone y verlo publicado. 23-dic: iPhone añadido a Pruebas; encontró que la página se arrastraba de lado. Falta verlo publicado. 23-dic: iPhone publicado y comprobado en vivo. Resueltos los dos puntos por decidir (acceso a idioma y tema; discos sin salir): falta verlos publicados.

## 5. Discos y géneros correctos y completos (6)

10. **N9.600** · en curso — Completar la comparación con lo que existe hoy (mensaje 511), pieza a pieza y mirando la página oficial de cada producto: alojamiento, CI, orquestación, almacén, fotos, vigilancia, recogida, emparejado, géneros, metadatos de música, calidad de datos, pruebas, generador de páginas y buscador. Los 309 ficheros están leídos, pero solo unos 60 de los 153 que no son pruebas nombran un producto concreto, y con medida solo web, buscador y géneros
   - Se comprueba: Una tabla por pieza con lo nuestro, 2 o más alternativas gratis, de pago y de GitHub, la fecha y el enlace, y la decisión; lo que gane se prueba con medida antes de cambiarlo
   - Encontrado: 23-dic: hecha la primera vuelta de alojamiento, máquinas de CI, orquestación, almacén, fotos, vigilancia, calidad de datos, pruebas de imagen, generadores de páginas y aplicaciones (tabla en docs/arquitectura.md). Faltan las piezas de recogida, enriquecer, artistas y las reglas propias que solo dicen «no hay producto»
11. **N9.582** · en curso — Pause & Play perdía cinco meses de cada año (marzo, abril, junio, julio y septiembre) y desde el 13 de noviembre no da nada, sin que ninguna alarma lo dijera
   - Se comprueba: tests/test_lectores.py y tests/test_validar_fuentes.py; en la siguiente recogida entera de esa fuente, discos en los doce meses de 2025 y 2026
   - Encontrado: Encontrado el 23-dic al comparar por meses lo recogido. Causa de los meses: la dirección lleva «march», «april», «sept» y se pedía «mar», «apr», «sep». Lo de noviembre no se sabe aún: la página llega y ninguna línea encaja; la próxima lectura apunta su primera línea en el aviso. Desde la sesión la web contesta 202 vacío: no se insiste. Vista la misma cuenta en todas las fuentes: es la única con meses vacíos; Bandcamp Daily, getreadytorock, Heavy Harmonies, scm_radar y ucr_lanzamientos solo llegan a 2026 y piden relectura con la ventana entera. Carga del 23-dic (51252218187): los meses de 2025 ya llegan (2.991 discos leídos), pero la última semana con discos sigue siendo la del 6 de noviembre. 23-dic: causa de lo de noviembre: la página pasó de líneas con barras a una rejilla (Artist · Title and release details · Label). Añadida la forma nueva; falta verla leer discos y una recogida. Vista la página real (51333819471): añade «Buy nowDiscography» tras cada disco y la semana en curso va en casillas; las dos formas tienen prueba. 23-dic: comprobado en la prueba rápida 51336223773: Pause & Play pasa de 0 a 79 discos, el más nuevo del 11-dic. Falta una recogida normal para que entren al catálogo.
12. **N9.499** · en curso — Fuentes que ya no dan nada en la carga: `popmatters` (bloqueo HTTP 406 en todas las cargas), `beatsperminute` (355 → 0) y `bpm_mejores` (50 → 0; la lista de 2026 responde 404), y `getreadytorock` (541 → 145). Saber la causa de cada una sin saltarse ningún bloqueo; si está bloqueada, apagarla con nota.
   - Se comprueba: Cada fuente activa da datos o está apagada con su motivo (R5 y robots_por_fuente en verde)
   - Encontrado: 22-dic: apagadas PopMatters (bloquea) y las dos de Beats Per Minute (ahora es otra web); ReGen ya lo estaba. Get Ready to ROCK! se cortaba por un error pasajero del servidor: ahora se salta la página. Falta verlo en una carga
   - Registros 50832804126, 50904414854 y 50958663327
13. **N9.572** · en curso — Fuentes activas que llevan meses sin dar discos: Frontiers (sello de hard rock) no daba nada desde enero de 2025 porque leíamos una sección de su tienda que ya no actualizan. Revisar una a una las que la validación marca como calladas (P15).
   - Se comprueba: `frescura_fuente` sin ninguna fuente en rojo tras una carga
   - Encontrado: 22-dic: Frontiers lee ahora la tienda entera: 206 discos dados de alta desde 2025 frente a 4, de ellos 94 que no están en el catálogo (parte son reediciones que la carga descartará). New West y Dying Scene están vivas y publican poco. Falta una carga Carga del 23-dic: Bandcamp Daily no trae selecciones posteriores al 20 de noviembre (0 discos de diciembre) aunque figura «ok»; Whiskey Riff y Any Decent Music, casi nada desde noviembre. Mirar qué contesta cada una desde GitHub. Bandcamp Daily no está rota: descansa en Navidad (en 2025, del 14-nov al 16-ene).
14. **N9.538** · en curso — 4.771 de 12.745 artistas (The Cure, U2, Madonna…) siguen sin biografía ni miembros y 9.960 discografías se leyeron con una sola página: releerlas de la copia de MusicBrainz sin el tope de 1.000, que solo debe contar peticiones reales.
   - Se comprueba: En los 1.000 artistas más escuchados no queda ninguna ficha vieja y todas tienen rg_total
   - Encontrado: 22-dic: hecho en código: lo que está en la copia de MusicBrainz ya no gasta el tope de 1.000 y las discografías leídas con una página se rehacen enteras de ella. Falta una carga con la copia para ver las 4.771 fichas
   - Une N9.103-5.7
   - Repartir de paso la fecha de los parecidos: el 74 % caduca la misma semana
15. **N0.27** · en curso — Más reseñas agregadas (petición del 11-dic): buscar fuentes nuevas de reseñas con feed RSS permitido por robots.txt (PopMatters, Exclaim, Clash, DIY, Slant, God Is in the TV, Backseat Mafia, Ghost Cult, Metal Injection, Albumism, Treble, American Songwriter, Tiny Mix Tapes) y medir cuántos discos sin reseña cubren
   - Se comprueba: resenas_cobertura sube y solo_radar_max_pct baja; cada fuente nueva lee 20 o más entradas con patrón de título
   - Encontrado: 22-dic: probadas 40 revistas más; se añaden 23 (22 nuevas y Dying Scene). Discos con crítica: del 31 % al 37 % en la medición. Se ve en la próxima carga.

## 8. Calidad de los datos, después (9)

16. **N9.81-F1-02** · en curso — F1-02: Louder: leer la fecha de publicación de cada reseña
   - Se comprueba: prueba con la muestra guardada: fechas ≥ 27-jul-2026 y 0 sin fecha
   - Encontrado: 22-dic: hecho: el enlace envuelve la tarjeta y se perdía; con la página real, 20 de 20 con fecha, artista, título y nota exacta de la ficha, y ya no entran tocadiscos ni conciertos. Falta verlo en una carga
17. **N9.81-F2-17** · en curso — F2-17: The Line of Best Fit (reseñas): artista y título exactos
   - Se comprueba: ≥ 80 % de las 537 como candidato con artista, título y fecha
   - Encontrado: 22-dic: hecho para Line of Best Fit: abre cada reseña y saca artista, título, fecha de salida y nota (la lista de 20 páginas llega a octubre de 2024); Louder empareja por la ficha exacta. Falta verlo en una carga y mirar las que queden sin pareja de Glide (315), No Depression (106) y Stereogum (8 de 40)
18. **N9.103-2.9** · en curso — Emparejar por identificador antes que por texto (Deezer, Bandcamp, Discogs ya vienen de MusicBrainz).
   - Se comprueba: 30 % menos búsquedas por texto con los mismos aciertos.
   - Encontrado: 22-dic: hecho: si MusicBrainz trae el enlace de Deezer se usa ese disco. En los datos del 21-dic, 581 discos tenían la ficha de otro número (a veces otra edición, a veces otro disco) y 510 no tenían ninguna teniendo enlace. Falta verlo en una carga
19. **N9.106-A4** · en curso — Resolver el artículo de Wikipedia por `P436`/enlaces de MB y no solo por la lista del año (3.080 álbumes 2025+ enlazables)
   - Se comprueba: discos con tabla de críticas antes/después; objetivo +X puntos medido, sin cifra prometida
   - Encontrado: 22-dic: hecho. Medido: Wikidata une a su artículo 550 de 15.955 discos (los 3.080 del documento no eran ciertos); 163 no los leíamos y 17 de ellos traen 91 críticas. Además, 12 discos recuperan 59 críticas que se perdían por un comentario del editor. Falta verlo en una carga
20. **N9.81-D-D.3.2** · en curso — Dejar de guardar en datos lo que se regenera (site/d, site/data/{anio,fichas,artistas}, rss, cal, discos.json): quitarlo de GIT_RUTAS/datos_de_la_rama y generarlo en publicar/pruebas.
   - Se comprueba: Medir tamaño del repositorio y tiempo de git_guardar; tests/test_separacion_codigo_datos.py y test_ramas.py actualizados.
   - Encontrado: 22-dic: La web se regenera entera al publicar, así que guardar unos 47.000 ficheros generados en la rama datos solo hace lentas las subidas y las descargas y da choques. Quitar site/d, site/data, rss y cal
   - Quitar de `GIT_RUTAS` en pipeline.py (y `persistencia.git_rutas` en data/config.yaml) site/rss, site/cal y los subdirectorios regenerables de site/data.
   - Ajustar `patrones_generados` / datos_de_la_rama en scraper/ramas.py para no superponerlos.
   - Asegurar que publicar.yml y pruebas.yml (job web) ejecutan `python -m scraper.web` completo antes de subir/probar.
   - Actualizar tests/test_ramas.py y test_separacion_codigo_datos.py.
   - Limpiar de la rama datos lo ya versionado (git rm --cached) en un commit aparte.
21. **N9.128** · en curso — MusicBrainz tarda unos 23 s por llamada con 8 hilos en la carga (4.763 consultas en 5 h: 0,33/s frente al 1/s permitido). Medir dónde se pierde (esperas, 503, reintentos, hilos que se bloquean entre sí en el límite por servidor) y subir el ritmo sin pasar de 1/s.
   - Se comprueba: metricas_carga.json: ≥ 0,8 consultas/s sostenidas a MusicBrainz sin superar 1/s ni dar 503/429 repetidos
   - Encontrado: 22-dic: causa encontrada. MusicBrainz rechaza por saturación suya (cabecera X-RateLimit-Zone: global) 29 de 64 intentos hechos a 1,1 s; al repetirlos salen los 35. No se arregla con más hilos: lo que ahorra es preguntar menos (índice del volcado). La próxima carga apunta cuántos rechazos hubo y de qué tipo
22. **N9.574** · en curso — 56 discos salen dos veces: una bien y otra con un titular como nombre de artista («Luke Combs Is Giving Fans A Early – The Way I Am»). Unirlos al disco de verdad, y volver a leer los nombres de las etiquetas de WordPress, que se perdieron al cambiar de lector el 13-dic.
   - Se comprueba: Tras una carga, ningún disco sin identificar repite el título de otro cuyo artista está dentro de su nombre
   - Encontrado: 22-dic: hecho y repasados los 56 uno a uno con los datos del 21-dic. Falta verlo en una carga 23-dic: quedaban tres con dos fichas en MusicBrainz (Kai Hansen, Love/Hate, Jimi Hendrix): regla nueva con prueba; falta el recálculo.
23. **N9.606** · en curso — Unas 40 parejas de discos salían dos veces porque el artista o el título estaban escritos de otra manera («Taj Mahal & Keb’ Mo» y «Keb’ Mo’ and Taj Mahal», «At the BBC» y «Horslips at the BBC», «Fire & Dust» con y sin subtítulo, «Vaxis III»)
   - Se comprueba: tests/test_consolidar.py; en la web publicada, un solo «Luminal», un solo «Room on the Porch» y un solo «Vaxis – Act III»
   - Encontrado: 23-dic: medido con los datos de hoy: 41 repetidos unidos y revisados uno a uno, ninguna crítica perdida 23-dic, publicado: 38 repetidos unidos y sus reseñas conservadas. Leyendo lo que salía se vio que a Vince Gill se le quitaban nueve discos de la serie «50 Years From Home» como reediciones: regla de series nueva; falta un recálculo.
36. **N9.603** · en curso — Álbumes que se perdían o salían con una sola canción porque Deezer tenía antes su sencillo de adelanto con el mismo nombre: 89 descartados por eso (la mayoría álbumes; puede quedar algún sencillo de verdad), otros 46 que MusicBrainz llama sencillo y donde también hay álbumes («Morgan Wade – The Party Is Over») y 140 publicados con la lista de canciones del sencillo
   - Se comprueba: tests/test_clasificar.py y tests/test_servicios.py; en la web publicada están «Annie Bosko – California Cowgirl» y «Diane Hubka – Moon Over Larrabee», y «Needtobreathe – The Long Surrender» ya no enseña una sola canción; tras una recogida, está «Arion – Like The Phoenix I Will Rise»
   - Encontrado: 23-dic: medido con los datos de hoy: entran 70 discos y no sale ninguno; las fichas con una sola canción bajan de 154 a 14. Salen sin portada hasta que Deezer vuelva a contestar a GitHub (da 403 desde el 22-dic) 23-dic, publicado: vuelven 74 discos y ya están los tres ejemplos. Efecto malo: al quitar la ficha del sencillo, 39 discos se quedaron sin foto; 19 tienen la de su reseña (la copia la carga de portadas) y 20 esperan a que la próxima recogida encuentre el álbum en Deezer (NOFX, Clutch, Harem Scarem…).

## 9. Orden interno, lo último (6)

24. **N9.599** — Partir los ficheros de código que siguen haciendo demasiadas cosas: validar.py (2.751 líneas; el repaso decía «se parte en temas» y se cerró sin hacerlo), recoger.py (sus fases se pasan unas 30 variables) y enriquecer.py (siete servicios)
   - Se comprueba: Misma salida antes y después con los mismos datos (validacion.json idéntico) y todas las pruebas en verde
   - Encontrado: 23-dic, mensaje 510: visto al cruzar las 63 conclusiones «simplificar» o «sustituir» con sus tareas. No cambia lo que ve el usuario: va después de los datos
25. **N9.102-1h** — Sacar candidatos_io.py y cache/* de git y mover las 7 fuentes inactivas a fuentes_candidatas.yaml.
   - Se comprueba: datos no crece tras una carga; el JSON de la web sale igual.
   - Encontrado: 22-dic: La rama de datos pesa de más: sigue el fichero antiguo de MusicBrainz (26 MB), que ya solo se lee una vez para importarlo. Mover las fuentes apagadas a otro fichero no hace falta.
26. **N9.324** · en curso — Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración.
   - Se comprueba: Prueba: carga sintética de 100.000 discos sin superar 20 MB por fichero versionado
   - Encontrado: 22-dic: Hará falta si se añaden muchos años; hoy el fichero mayor (discos.json, 59 MB) va por el 56 % del límite.
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.205 trocear discos y descartados por mes; ea-02 N9.211 almacen.particion configurable; ea-01 §7 N9.211 estado y huella por partición; ea-08 N9.209 universo.anios y volcados.yaml como fuente única del rango; ea-06 §7.3 discos por año.
   - 21-dic: HECHO: scraper/particiones.py (clave mes/trimestre/anio, trozos .jsonl.gz por partición atómicos, huella y estado por partición: añadir un año ejecuta solo ese año), config.yaml → particiones, prueba tests/test_particiones.py (100.000 discos sintéticos, ningún fichero > 20 MB). FALTA: engancharlo a discos/descartados (almacen.py, datos_io.py) y a las fases con `particiones:` de data/fases.yaml; candidatos_io ya parte por mes; ventana de años única (ventana.anios_completos/volcados.yaml).
27. **N9.548** · en curso — Ficheros viejos que nadie borra al generar la web: 263 calendarios de artistas, mejores, listas y 756 copias de portadas sin disco.
   - Se comprueba: Un artista sin discos por salir no conserva su calendario
   - Encontrado: 22-dic: hecho para calendarios, «mejores» y listas: se generan en carpeta nueva cada vez. Quedan las 756 copias de portadas sin disco: se quitan con el resto de copias viejas al terminar N9.503, enseñando antes cuáles son 23-dic: contadas y vistas (muestra de 48): 15.636 fotos que ya no usa la web, 471 MB. Preguntado al usuario. 23-dic: autorizado (mensaje 515) y hecho: borradas 15.362 fotos (23.524 ficheros) de la rama `datos`. Al repasar toda la web salieron 274 de img/ext que sí se usan en las fichas: se quedan (la cuenta de 15.636 dicha al usuario solo miraba los listados). La web generada sin ellas es idéntica en sus 75.810 ficheros. Faltan los 263 calendarios.
28. **N9.562** — Al terminar la web: reponer la actualización automática de datos (recogida semanal, reanudación y portadas del día), quitada el 19 y el 22-dic a petición del usuario. Antes, que una ejecución sin nada pendiente acabe sin probar ni publicar: la del 22-dic a las 12:06 probó una copia incompleta y dio rojo.
   - Se comprueba: El usuario da la web por terminada; una ejecución sin nada pendiente acaba en verde sin validar ni publicar
29. **N9.101** — ¿Pasar los datos de trabajo a una base de datos y dejar de guardarlos como ficheros en git? Lo pediste el 13-dic (mensaje 324).
   - Se comprueba: Una carga entera sin subir ficheros de trabajo a git, con la web igual que antes
   - Encontrado: El usuario decidió el 22-dic (mensaje 489): más adelante. No proponerlo de nuevo antes de terminar la web. Recomendación: no ahora. Son semanas de trabajo que no se notan en la web; hoy el fichero mayor va por el 56 % del límite. Sí, si se amplían los años (N9.492).

## 10. Esperan una decisión tuya (6)

30. **N9.425** · Decisión del usuario — ¿Quitar vaporwave (681 discos entran solo por esa etiqueta) y R&B (373)? Son géneros ajenos a los que pediste.
   - Se comprueba: Decisión del usuario registrada en data/peticiones.yaml y alias aplicados con prueba, o rechazados con motivo
   - Encontrado: Recomendación: quitar los dos. Medido el 22-dic: 421 discos están en «soul-blues y R&B» y en 287 es su único género, casi siempre por la etiqueta «R&B» sola (Ariana Grande, SZA, Brent Faiyaz).
31. **N9.406** · Decisión del usuario — ¿Apagar Loudwire (sus condiciones prohíben leerla con programas; aporta 20 discos únicos en 90 días)? ¿Dejar Heavy Harmonies, que también tiene condiciones propias? Deezer seguiría solo por su API.
   - Se comprueba: Prueba: cada fuente vetada tiene `motivo` y `terminos.revisado` con fecha; ninguna se lee sin decisión
   - Encontrado: Recomendación: apagar Loudwire y dejar Heavy Harmonies mientras su web lo permita.
32. **N9.492** · Decisión del usuario — ¿Quieres 20 años de discos? Género, año, orden y sellos caben sin servidor si se recorta el detalle de los años viejos; buscar y combinar filtros sobre 20 años, no. Hoy hay 2025, 2026 y lo anunciado de 2027.
   - Se comprueba: Medida con 180.000 discos simulados: género y año, género en 20 años por nota, sello y búsqueda con erratas
   - Encontrado: Recomendación: primero dejar bien 2025-2027.
   - 21-dic, medido con 180.000 discos simulados y SQLite leída a trozos (GitHub Pages admite pedir trozos: 206): base de 129 MB; género de 2014 por nota 280 KB en 70 lecturas; género en 20 años por nota 472 KB en 118; un sello 196 KB; lista de sellos 16 KB; buscar «radio» 1.824 KB; género, país y nota a la vez 980 KB. Conclusión: sirve para listas con el orden preparado; para buscar y combinar filtros, no: eso pide un servidor.
   - 22-dic: sin fotos, el sitio pesa 447 MB con dos años: hacia el cuarto llegaría al tope de 1 GB. Repartir también los ficheros de cada año en su propio repositorio, igual que las portadas (N9.503)
33. **N9.103-3.13** · Decisión del usuario — ¿Enseñar una nota media propia en los discos con 3 medios o más? Está hecha y probada, pero no se enseña.
   - Se comprueba: Prueba de umbral.
   - Encontrado: Recomendación: sí, con el número de medios al lado.
34. **N9.575** — El usuario cambia la clave de Discogs: en discogs.com, Ajustes → Desarrolladores → generar clave nueva, y la guarda en GitHub como DISCOGS_TOKEN (Ajustes del repositorio → Secrets → Actions).
   - Se comprueba: Con la clave vieja, api.discogs.com/oauth/identity responde 401, y la siguiente carga lee Discogs con la nueva
   - Encontrado: 22-dic: la clave iba en la dirección de cada petición, la dirección se guardaba con la página y esas páginas estuvieron en la rama `datos` hasta el 13-dic: se puede leer en el historial público. Arreglado para adelante (va en la cabecera). Cambiarla solo puede hacerlo el usuario.
35. **N9.407** · Decisión del usuario — ¿Quitar los discos que solo salen en bases de datos (MusicBrainz, ListenBrainz, Deezer) y que nadie más menciona, o dejarlos?
   - Se comprueba: Decisión del usuario; si pide quitarlos, prueba en tests/ de la regla y número de discos que salen
   - Encontrado: Recomendación: dejarlos. Medido el 22-dic: son 9.075 de 18.362. Con las 35 revistas nuevas, 317 ganan crítica. Exigir una segunda señal (dos etiquetas de género, 1.000 seguidores del artista o una crítica) quitaría 2.232; casi todos son discos reales de grupos pequeños.
