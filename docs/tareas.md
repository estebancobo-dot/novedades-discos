# Lo que falta por hacer

Lo escribe `python -m scraper.tareas` desde `data/tareas.yaml`. Se hace de arriba abajo. Una tarea se cierra cuando su comprobación pasa y se ha visto en la web publicada.

**30 abiertas** en 5 bloques. Cerradas (con su motivo, en `data/tareas_cerradas.yaml`): 638 hechas, 106 unidas a otra y 158 descartadas.

## 1. Fotos y rapidez en todas las pantallas (10)

1. **N9.611** · en curso — Defectos de aspecto que se ven en la web publicada en el móvil (mensaje 517): texto del buscador cortado; dos selectores casi iguales juntos al elegir un género («Recientes» y «Más recientes»); botones cortados por el borde en la ficha («Favorito») y en Lo mejor («Un disco…»); la portada de la ficha recortada por arriba y por abajo; la portada de inicio empieza por discos sin nota ni reseñas; los puntos de colores no se explican
   - Se comprueba: tests/e2e/pantallas: ningún control visible cortado por el borde ni texto de ayuda recortado, en móvil, en español e inglés; capturas miradas en local y en la web publicada
   - Encontrado: 23-dic: vistos en capturas de la web publicada a 390 px.
2. **N9.612** · en curso — Fotos enteras (mensaje 518): en las páginas de artista medidas la foto pierde el 40 % (se recorta a 5:3), la portada de la ficha el 15 % y las portadas que no son cuadradas hasta el 48 %
   - Se comprueba: tests/e2e/pantallas: en ninguna pantalla una foto pierde más del 3 % por el recorte; mirado en la web publicada
3. **N9.613** · en curso — Organización, cabecera y navegación (mensajes 518, 519, 521 y 522): lo que se repite en diez webs de música, no una sola (docs/web.md, «Lo que se repite en diez webs»), y las webs de referencia de otros sectores y los estudios de uso (mensaje 523); mismo orden de datos y mismo estilo en todas. una fila con el nombre, la lupa y los filtros; una fila de géneros; fechas y orden, dentro de Filtros; y una sección Explorar en la barra de abajo con géneros y sellos (hoy los sellos están escondidos detrás de la última pestaña de géneros)
   - Se comprueba: tests/e2e/pantallas: sellos y géneros a un toque desde cualquier pantalla; capturas de antes y después comparadas con las otras webs y miradas en móvil y ordenador, en español e inglés
4. **N9.614** · en curso — Página de Filtros (mensajes 518 y 523), como la hoja de IKEA (líneas plegadas, «Ver N discos» y «Borrar todo» fijos abajo): demasiadas cosas a la vez. Una lista corta (género, fecha, orden, nota, sello, país) y cada una abre la suya; vista, idioma y suscripciones fuera de ahí
   - Se comprueba: tests/e2e/pantallas: el panel entero cabe en una pantalla de móvil; todas las combinaciones siguen funcionando
5. **N9.615** — El usuario sigue viendo parpadeo al recargar y fotos lentas (mensaje 518). Con un móvil simulado (4G, procesador 4 veces más lento) no se reproduce el parpadeo; primera pantalla con todas sus fotos en 0,9 a 1,6 s
   - Se comprueba: Causa encontrada y repetida en una prueba antes de darlo por arreglado; tests/e2e/pantallas/recarga.spec.cjs
6. **N9.618** · en curso — Modelo escrito de la aplicación: 8 entidades con sus campos, obligatorios, opcionales y relaciones; 13 casos de uso con su camino, sus toques y su prueba. Una pantalla o un dato nuevo se define ahí antes de programarlo.
   - Se comprueba: tests/test_modelo.py, tests/e2e/pantallas/casos.spec.cjs y la comprobación modelo_de_datos con los datos de la siguiente carga
7. **N9.616** · en curso — Volver atrás (mensaje 520): la flecha de la web y la del móvil llevaban a sitios distintos después de volver una vez, de recargar o de buscar; en un sello y en los índices de géneros y sellos no había flecha; y el buscador dejaba un paso que nadie abrió. Falta: «atrás» con Filtros o una foto ampliada abiertos debe cerrar solo eso, y tras elegir filtro u orden debe deshacerlo (hoy sale del listado)
   - Se comprueba: tests/e2e/pantallas/recorridos.spec.cjs: cada recorrido, con las dos flechas, pasa por los mismos sitios; repetido en la web publicada
8. **N9.617** — Página de sello y seguir sellos (mensaje 522, como Tracknack): hoy un sello es una lista filtrada y solo se pueden seguir artistas
   - Se comprueba: tests/e2e/pantallas: desde la ficha se abre la página del sello con sus artistas y discos, se sigue, y sus novedades salen en Mi música
9. **N9.503** · en curso — Un solo sistema de copia de portadas para todo el catálogo, sacadas de Cover Art Archive y no de Deezer (sus condiciones prohíben copiar). Hoy hay tres sistemas; 5.339 discos piden la foto fuera, 2.741 usan una copia de 250 px que se ve borrosa y los discos sin reseñas no se copian nunca.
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
10. **N9.596** · espera a N9.503 — Portadas que faltan o son pequeñas: 574 discos de 17.691 sin portada (107 con reseña) y 2.803 copias propias de 400 px o menos (la pantalla del móvil del usuario pide 483)
   - Se comprueba: Menos discos sin portada en la validación, y la prueba «a la resolución de la pantalla» sin excepción para las copias propias
   - Encontrado: Subir portadas.propia_lado de 400 a 600 obliga a volver a copiar las de Bandcamp y revistas; la web ocupa 792 MB de 1 GB, así que va después de quitar las copias que ya están en los repositorios por año 23-dic: quedan 721 sin foto (103 con reseña). Causas medidas: 63 tienen su página de Bandcamp enlazada y no se leía; en Deezer aparecen 31 de 330 al comparar mejor los títulos; el resto no está en ninguno de los dos. Hecho en código, falta una carga. Las 2.263 copias propias de 400 px se harán de 600 cuando el usuario autorice borrar las 15.636 fotos que ya no usa la web (471 MB: 8.162 de img/p, 7.131 de img/caa y 343 de img/ext). 23-dic: las 480 copias de revistas y Bandcamp se rehacen a 600 px con el mismo nombre (scraper/portadas.py::mejorables), desde el original de WordPress si existe. Falta la carga de portadas.

## 5. Discos y géneros correctos y completos (3)

11. **N9.582** · en curso — Pause & Play perdía cinco meses de cada año (marzo, abril, junio, julio y septiembre) y desde el 13 de noviembre no da nada, sin que ninguna alarma lo dijera
   - Se comprueba: tests/test_lectores.py y tests/test_validar_fuentes.py; en la siguiente recogida entera de esa fuente, discos en los doce meses de 2025 y 2026
   - Encontrado: Encontrado el 23-dic al comparar por meses lo recogido. Causa de los meses: la dirección lleva «march», «april», «sept» y se pedía «mar», «apr», «sep». Lo de noviembre no se sabe aún: la página llega y ninguna línea encaja; la próxima lectura apunta su primera línea en el aviso. Desde la sesión la web contesta 202 vacío: no se insiste. Vista la misma cuenta en todas las fuentes: es la única con meses vacíos; Bandcamp Daily, getreadytorock, Heavy Harmonies, scm_radar y ucr_lanzamientos solo llegan a 2026 y piden relectura con la ventana entera. Carga del 23-dic (51252218187): los meses de 2025 ya llegan (2.991 discos leídos), pero la última semana con discos sigue siendo la del 6 de noviembre. 23-dic: causa de lo de noviembre: la página pasó de líneas con barras a una rejilla (Artist · Title and release details · Label). Añadida la forma nueva; falta verla leer discos y una recogida. Vista la página real (51333819471): añade «Buy nowDiscography» tras cada disco y la semana en curso va en casillas; las dos formas tienen prueba. 23-dic: comprobado en la prueba rápida 51336223773: Pause & Play pasa de 0 a 79 discos, el más nuevo del 11-dic. Falta una recogida normal para que entren al catálogo.
12. **N9.572** · en curso — Fuentes activas que llevan meses sin dar discos: Frontiers (sello de hard rock) no daba nada desde enero de 2025 porque leíamos una sección de su tienda que ya no actualizan. Revisar una a una las que la validación marca como calladas (P15).
   - Se comprueba: `frescura_fuente` sin ninguna fuente en rojo tras una carga
   - Encontrado: 22-dic: Frontiers lee ahora la tienda entera: 206 discos dados de alta desde 2025 frente a 4, de ellos 94 que no están en el catálogo (parte son reediciones que la carga descartará). New West y Dying Scene están vivas y publican poco. Falta una carga Carga del 23-dic: Bandcamp Daily no trae selecciones posteriores al 20 de noviembre (0 discos de diciembre) aunque figura «ok»; Whiskey Riff y Any Decent Music, casi nada desde noviembre. Mirar qué contesta cada una desde GitHub. Bandcamp Daily no está rota: descansa en Navidad (en 2025, del 14-nov al 16-ene).
13. **N0.27** · en curso — Más reseñas agregadas (petición del 11-dic): buscar fuentes nuevas de reseñas con feed RSS permitido por robots.txt (PopMatters, Exclaim, Clash, DIY, Slant, God Is in the TV, Backseat Mafia, Ghost Cult, Metal Injection, Albumism, Treble, American Songwriter, Tiny Mix Tapes) y medir cuántos discos sin reseña cubren
   - Se comprueba: resenas_cobertura sube y solo_radar_max_pct baja; cada fuente nueva lee 20 o más entradas con patrón de título
   - Encontrado: 22-dic: probadas 40 revistas más; se añaden 23 (22 nuevas y Dying Scene). Discos con crítica: del 31 % al 37 % en la medición. Se ve en la próxima carga.

## 8. Calidad de los datos, después (7)

14. **N9.574** · en curso — 56 discos salen dos veces: una bien y otra con un titular como nombre de artista («Luke Combs Is Giving Fans A Early – The Way I Am»). Unirlos al disco de verdad, y volver a leer los nombres de las etiquetas de WordPress, que se perdieron al cambiar de lector el 13-dic.
   - Se comprueba: Tras una carga, ningún disco sin identificar repite el título de otro cuyo artista está dentro de su nombre
   - Encontrado: 22-dic: hecho y repasados los 56 uno a uno con los datos del 21-dic. Falta verlo en una carga 23-dic: quedaban tres con dos fichas en MusicBrainz (Kai Hansen, Love/Hate, Jimi Hendrix): regla nueva con prueba; falta el recálculo.
15. **N9.606** · en curso — Unas 40 parejas de discos salían dos veces porque el artista o el título estaban escritos de otra manera («Taj Mahal & Keb’ Mo» y «Keb’ Mo’ and Taj Mahal», «At the BBC» y «Horslips at the BBC», «Fire & Dust» con y sin subtítulo, «Vaxis III»)
   - Se comprueba: tests/test_consolidar.py; en la web publicada, un solo «Luminal», un solo «Room on the Porch» y un solo «Vaxis – Act III»
   - Encontrado: 23-dic: medido con los datos de hoy: 41 repetidos unidos y revisados uno a uno, ninguna crítica perdida 23-dic, publicado: 38 repetidos unidos y sus reseñas conservadas. Leyendo lo que salía se vio que a Vince Gill se le quitaban nueve discos de la serie «50 Years From Home» como reediciones: regla de series nueva; falta un recálculo.
16. **N9.609** · en curso — 23 discos (Disney, bandas sonoras, ruido, techno) salían como «rock alternativo, pop rock y synth-pop» solo porque MusicBrainz los firma como «Various Artists» y se les pegaban las etiquetas de esa ficha genérica
   - Se comprueba: tests/test_consolidar.py; en la web publicada, ninguno de los 23 con género por esa ficha
   - Encontrado: 23-dic: encontrado buscando entradas raras (Suno AI). Falta que pase la próxima carga.
17. **N9.610** · en curso — Unos 14 discos salían dos veces porque una revista escribió mal una palabra del título («Live from Balise Session», «The Teadrop Throbs», «Tanzeid», «The Dublin Session 2»)
   - Se comprueba: tests/test_consolidar.py; en la web publicada, un solo «Live from Baloise Session» y un solo «The Teardrop Throbs»
   - Encontrado: 23-dic: leídas una a una las parejas que une. Falta que pase la próxima carga.
28. **N9.603** · en curso — Álbumes que se perdían o salían con una sola canción porque Deezer tenía antes su sencillo de adelanto con el mismo nombre: 89 descartados por eso (la mayoría álbumes; puede quedar algún sencillo de verdad), otros 46 que MusicBrainz llama sencillo y donde también hay álbumes («Morgan Wade – The Party Is Over») y 140 publicados con la lista de canciones del sencillo
   - Se comprueba: tests/test_clasificar.py y tests/test_servicios.py; en la web publicada están «Annie Bosko – California Cowgirl» y «Diane Hubka – Moon Over Larrabee», y «Needtobreathe – The Long Surrender» ya no enseña una sola canción; tras una recogida, está «Arion – Like The Phoenix I Will Rise»
   - Encontrado: 23-dic: medido con los datos de hoy: entran 70 discos y no sale ninguno; las fichas con una sola canción bajan de 154 a 14. Salen sin portada hasta que Deezer vuelva a contestar a GitHub (da 403 desde el 22-dic) 23-dic, publicado: vuelven 74 discos y ya están los tres ejemplos. Efecto malo: al quitar la ficha del sencillo, 39 discos se quedaron sin foto; 19 tienen la de su reseña (la copia la carga de portadas) y 20 esperan a que la próxima recogida encuentre el álbum en Deezer (NOFX, Clutch, Harem Scarem…).
29. **N9.619** — El sello como entidad: en los datos es un texto. La web ya junta sus formas de escribirlo (data/sellos.yaml, N9.490), pero quedan 59 grupos de nombres parecidos sin revisar («Frontiers Music Srl» y «Frontiers Records S.R.L.»; algunos serán sellos distintos), contados el 23-dic. Un identificador por sello, que hace falta para poder seguirlo (N9.617).
   - Se comprueba: Prueba con los grupos encontrados, y que dos sellos distintos de nombre parecido no se junten
30. **N9.620** — Unir con su artista los 2.172 discos (12 %) que no tienen identificador de artista: sin él, la página del artista y «seguir» dependen de que el nombre esté escrito igual.
   - Se comprueba: El número «sin unir a su artista» de la comprobación modelo_de_datos baja, sin uniones equivocadas en una muestra

## 9. Orden interno, lo último (4)

18. **N9.102-1h** · en curso — Sacar candidatos_io.py y cache/* de git y mover las 7 fuentes inactivas a fuentes_candidatas.yaml.
   - Se comprueba: datos no crece tras una carga; el JSON de la web sale igual.
   - Encontrado: 23-dic: comprobado que las 38.291 entradas del fichero antiguo están en el almacén; la próxima carga lo quita sola (scraper/cache_almacen.py). candidatos_io.py ya no guarda en git nada que crezca sin tope: 30 ficheros por mes. Mover las fuentes apagadas a otro fichero no hace falta.
19. **N9.324** · en curso — Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración.
   - Se comprueba: Prueba: carga sintética de 100.000 discos sin superar 20 MB por fichero versionado
   - Encontrado: 22-dic: Hará falta si se añaden muchos años; hoy el fichero mayor (discos.json, 59 MB) va por el 56 % del límite.
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.205 trocear discos y descartados por mes; ea-02 N9.211 almacen.particion configurable; ea-01 §7 N9.211 estado y huella por partición; ea-08 N9.209 universo.anios y volcados.yaml como fuente única del rango; ea-06 §7.3 discos por año.
   - 21-dic: HECHO: scraper/particiones.py (clave mes/trimestre/anio, trozos .jsonl.gz por partición atómicos, huella y estado por partición: añadir un año ejecuta solo ese año), config.yaml → particiones, prueba tests/test_particiones.py (100.000 discos sintéticos, ningún fichero > 20 MB). FALTA: engancharlo a discos/descartados (almacen.py, datos_io.py) y a las fases con `particiones:` de data/fases.yaml; candidatos_io ya parte por mes; ventana de años única (ventana.anios_completos/volcados.yaml).
20. **N9.562** — Al terminar la web: reponer la actualización automática de datos (recogida semanal, reanudación y portadas del día), quitada el 19 y el 22-dic a petición del usuario. Antes, que una ejecución sin nada pendiente acabe sin probar ni publicar: la del 22-dic a las 12:06 probó una copia incompleta y dio rojo.
   - Se comprueba: El usuario da la web por terminada; una ejecución sin nada pendiente acaba en verde sin validar ni publicar
21. **N9.101** — ¿Pasar los datos de trabajo a una base de datos y dejar de guardarlos como ficheros en git? Lo pediste el 13-dic (mensaje 324).
   - Se comprueba: Una carga entera sin subir ficheros de trabajo a git, con la web igual que antes
   - Encontrado: El usuario decidió el 22-dic (mensaje 489): más adelante. No proponerlo de nuevo antes de terminar la web. Recomendación: no ahora. Son semanas de trabajo que no se notan en la web; hoy el fichero mayor va por el 56 % del límite. Sí, si se amplían los años (N9.492).

## 10. Esperan una decisión tuya (6)

22. **N9.425** · Decisión del usuario — ¿Quitar vaporwave (681 discos entran solo por esa etiqueta) y R&B (373)? Son géneros ajenos a los que pediste.
   - Se comprueba: Decisión del usuario registrada en data/peticiones.yaml y alias aplicados con prueba, o rechazados con motivo
   - Encontrado: Recomendación: quitar los dos. Medido el 22-dic: 421 discos están en «soul-blues y R&B» y en 287 es su único género, casi siempre por la etiqueta «R&B» sola (Ariana Grande, SZA, Brent Faiyaz).
23. **N9.406** · Decisión del usuario — ¿Apagar Loudwire (sus condiciones prohíben leerla con programas; aporta 20 discos únicos en 90 días)? ¿Dejar Heavy Harmonies, que también tiene condiciones propias? Deezer seguiría solo por su API.
   - Se comprueba: Prueba: cada fuente vetada tiene `motivo` y `terminos.revisado` con fecha; ninguna se lee sin decisión
   - Encontrado: Recomendación: apagar Loudwire y dejar Heavy Harmonies mientras su web lo permita.
24. **N9.492** · Decisión del usuario — ¿Quieres 20 años de discos? Género, año, orden y sellos caben sin servidor si se recorta el detalle de los años viejos; buscar y combinar filtros sobre 20 años, no. Hoy hay 2025, 2026 y lo anunciado de 2027.
   - Se comprueba: Medida con 180.000 discos simulados: género y año, género en 20 años por nota, sello y búsqueda con erratas
   - Encontrado: Recomendación: primero dejar bien 2025-2027.
   - 21-dic, medido con 180.000 discos simulados y SQLite leída a trozos (GitHub Pages admite pedir trozos: 206): base de 129 MB; género de 2014 por nota 280 KB en 70 lecturas; género en 20 años por nota 472 KB en 118; un sello 196 KB; lista de sellos 16 KB; buscar «radio» 1.824 KB; género, país y nota a la vez 980 KB. Conclusión: sirve para listas con el orden preparado; para buscar y combinar filtros, no: eso pide un servidor.
   - 22-dic: sin fotos, el sitio pesa 447 MB con dos años: hacia el cuarto llegaría al tope de 1 GB. Repartir también los ficheros de cada año en su propio repositorio, igual que las portadas (N9.503)
25. **N9.103-3.13** · Decisión del usuario — ¿Enseñar una nota media propia en los discos con 3 medios o más? Está hecha y probada, pero no se enseña.
   - Se comprueba: Prueba de umbral.
   - Encontrado: Recomendación: sí, con el número de medios al lado.
26. **N9.575** — El usuario cambia la clave de Discogs: en discogs.com, Ajustes → Desarrolladores → generar clave nueva, y la guarda en GitHub como DISCOGS_TOKEN (Ajustes del repositorio → Secrets → Actions).
   - Se comprueba: Con la clave vieja, api.discogs.com/oauth/identity responde 401, y la siguiente carga lee Discogs con la nueva
   - Encontrado: 22-dic: la clave iba en la dirección de cada petición, la dirección se guardaba con la página y esas páginas estuvieron en la rama `datos` hasta el 13-dic: se puede leer en el historial público. Arreglado para adelante (va en la cabecera). Cambiarla solo puede hacerlo el usuario.
27. **N9.407** · Decisión del usuario — ¿Quitar los discos que solo salen en bases de datos (MusicBrainz, ListenBrainz, Deezer) y que nadie más menciona, o dejarlos?
   - Se comprueba: Decisión del usuario; si pide quitarlos, prueba en tests/ de la regla y número de discos que salen
   - Encontrado: Recomendación: dejarlos. Medido el 22-dic: son 9.075 de 18.362. Con las 35 revistas nuevas, 317 ganan crítica. Exigir una segunda señal (dos etiquetas de género, 1.000 seguidores del artista o una crítica) quitaría 2.232; casi todos son discos reales de grupos pequeños.
