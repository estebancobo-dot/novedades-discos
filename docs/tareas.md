# Lo que falta por hacer

Lo escribe `python -m scraper.tareas` desde `data/tareas.yaml`. Se hace de arriba abajo. Una tarea se cierra cuando su comprobación pasa y se ha visto en la web publicada.

**136 abiertas** en 9 bloques. Cerradas (con su motivo, en `data/tareas_cerradas.yaml`): 481 hechas, 101 unidas a otra y 154 descartadas.

## 1. Fotos y rapidez en todas las pantallas (17)

1. **N9.525** · en curso — Prueba por pantalla con fotos lentas: portada (primera visita, recarga y bajar rápido), género, año 2025, Lo mejor, calendario, Mi música, artista, ficha, volver atrás. Mide cuándo se ve el contenido y cuándo están todas las fotos, con la red y el procesador frenados y sin interruptores de prueba. Va la primera: es la forma de medir todo este bloque.
   - Se comprueba: Sale en rojo con el código anterior a 34a065857 y en verde con el actual o con la lista de pantallas que no cumplen
   - Encontrado: 22-dic: escrita y conectada a Pruebas; se cierra cuando salga verde en GitHub y se midan las mismas pantallas en la web publicada
   - Partir del instrumento de tests/e2e/revision_pantallas.cjs (líneas 26-75) y del perfil lento de rendimiento.cjs
   - Toda foto, propia o de fuera, con 300 ms de espera y 1,6 Mbit/s compartidos
   - Tres topes por pantalla: contenido, todas las fotos a la vista, 0 fotos que se vacían
2. **N9.526** — Que la web haga lo mismo con un robot que con una persona: quedan dos restos (esqueleto de la ficha y fundido entre pantallas) que se apagan en las pruebas.
   - Se comprueba: Una prueba falla si site/js vuelve a mirar navigator.webdriver
3. **N9.503** · en curso — Un solo sistema de copia de portadas para todo el catálogo, sacadas de Cover Art Archive y no de Deezer (sus condiciones prohíben copiar). Hoy hay tres sistemas; 5.339 discos piden la foto fuera, 2.741 usan una copia de 250 px que se ve borrosa y los discos sin reseñas no se copian nunca.
   - Se comprueba: En la web publicada ninguna portada de los listados sale de otra web salvo las que solo existen en Deezer, Bandcamp o como imposibles, y el sitio pesa menos de 900 MB
   - Condiciones leídas el 22-dic: Deezer «not authorised … to make any local copy of any Content»; Cover Art Archive no prohíbe copiar ni pone límite de ritmo (los derechos son del dueño de cada portada)
   - 14.796 de 18.362 discos ya tienen esa dirección en data/discos.json; muestra de 24 a 500 px: existen las 24, 2-8 s cada una
   - `--seco` para el número exacto y el peso
   - pendientes_propias: todos los discos (primero recientes, después por importancia); la copia de 500 px que ya hay en casa se aprovecha sin red
   - Sustituir las copias que salieron de Deezer por las de Cover Art Archive; donde no haya otra, enseñar la de Deezer sin copiarla
   - Quitar los bucles y ramas de caa y ext; borrar esas carpetas solo con el 98 % copiado (estimado: de 779 a unos 656 MB)
   - Dejar la decisión escrita en data/terminos.yaml
   - Propuesta del 22-dic (el usuario dijo que sí el 22-dic, mensaje 470): las portadas salen del sitio principal a un repositorio público por año del disco, cada uno con su propia web de GitHub (1 GB cada una); sin cuenta nueva, gratis y sin tope por catálogo
   - Cada portada en AVIF a 400 y 800 px (calidad 50). Medido con 39 portadas: 14,7 y 46,5 KB de media; estimado 455 MB para 2025 y 419 MB para 2026. En WebP a 800 serían 1.177 MB
   - La copia la hace la Action del propio repositorio de portadas (lee la lista pública de la web): no hace falta ningún secreto. Reanudable; con 3 s entre peticiones y 4,5 s reales por portada, unas 18 horas en total (la primera estimación de 3 a 4 horas no contaba con esa pausa)
   - Al terminar se quita site/img: el sitio baja de 738 a unos 447 MB
   - Descartado: guardar solo algunas a 800 px (el usuario no lo quiere a medias), wsrv.nl (límite de peticiones para galerías) y otros alojamientos (piden cuenta)
   - 22-dic, condiciones de Deezer releídas: el uso sin ánimo de lucro ya es el único que admiten, y aun así prohíben copiar (III.4) y juntar su contenido con imágenes (III.2). Pasar todas las portadas posibles a Cover Art Archive y buscar otra fuente para las 1.336 que solo están en Deezer (441 tienen ficha en MusicBrainz). Anotarlo en data/terminos.yaml
   - 22-dic: creados portadas-2025 y portadas-2026 (públicos, vacíos). Hecho el copiador (scraper/portadas_anio.py) y la plantilla del repositorio (scripts/repositorio_portadas); probado con 6 portadas. Falta: que el usuario dé acceso a la aplicación de Claude en GitHub, subir la plantilla, activar Pages (origen: GitHub Actions), probar con 20 y pedir permiso para la copia entera
   - Después: que la web use esas portadas (srcset 400 y 800, scraper/web/portadas.py y site/js/01-base.js) y quitar site/img
4. **N9.554** · en curso — Portadas y fotos grandes en todas las pantallas, como en las otras webs de discos: Lo mejor y la discografía del artista en cuadrícula de portadas grandes (antes 64 px), y la foto del artista a todo el ancho en el móvil (antes un círculo de 144 px).
   - Se comprueba: X34 y X126 en tests/e2e/web.mjs: portadas de la discografía de 140 px o más a 360 px de ancho y foto del artista a todo el ancho; visto en la web publicada
   - Hecho el 22-dic, falta verlo publicado
5. **N9.555** · en curso — Cuatro formas de ver los discos, como Rate Your Music (docs/referencias/rym, lote3_09 a 11): cuadros, portadas grandes (un disco por fila), lista y compacta con foto pequeña. En los listados y en Lo mejor, con botones encima y no solo dentro de Filtros.
   - Se comprueba: X150 en tests/e2e/web.mjs; visto en la web publicada
   - Hecho el 22-dic, falta verlo publicado
   - Las copias propias miden 400 px: en portadas grandes se ven algo blandas en el móvil. Guardarlas también a 800 px (N9.503)
6. **N9.556** · en curso — Fotos en las pantallas que no las tenían: una portada por género en Géneros (Rate Your Music), foto redonda en artistas parecidos (Album of the Year) y portada en las sugerencias del buscador. Fuera el hueco vacío bajo los títulos cortos.
   - Se comprueba: X150 en tests/e2e/web.mjs y tests/test_web_top.py; visto en la web publicada
7. **N9.557** · en curso — Todas las pantallas y sus filtros por las cuatro formas de ver (120 combinaciones): botones de vista en todas, tamaño correcto, foto en «Mejores notas», «Próximos» y «Quisiste decir», portadas en las listas de fin de año (2025 y 2026) y en el calendario una foto rápida por día.
   - Se comprueba: tests/e2e/matriz_vistas.cjs en Pruebas y tests/test_web_top.py; visto en la web publicada
   - Hecho el 22-dic (antes 48 de 112 mal), falta verlo publicado
8. **N9.558** — «Lo mejor» y las listas de fin de año de 2019 a 2024 salen solo con texto: de esos discos no hay ninguna portada guardada. Buscar la portada (Cover Art Archive; Deezer no deja copiar, ver N9.503) de los 150 primeros de cada año y enseñarlos como los demás años.
   - Se comprueba: tests/e2e/matriz_vistas.cjs con «Lo mejor» de 2024
   - Necesita una carga de datos: avisar antes al usuario
   - Lanzarla junto con N9.503
9. **N9.504** · en curso — Comparar con medidas la carga de fotos y el cambio de pantallas hechos a mano con lo ya existente: carga perezosa del navegador e idiomorph o morphdom, y la previa hecha con la misma plantilla que la web. Se adopta solo si iguala o mejora: fotos vistas al bajar rápido, fotogramas al recargar y líneas de código.
   - Se comprueba: Tabla de medidas antes y después en docs/web.md y decisión apuntada en data/revision_ficheros.yaml
   - Encontrado: 22-dic: carga de fotos decidida y hecha: la del navegador, sin código propio (igual de rápida: portada 2,03 s frente a 2,04; bajar rápido 3,5 frente a 3,3). Falta comparar idiomorph para el cambio de pantallas
10. **N9.500** · en curso · espera a N9.525 — Lo que se ve al abrir y en la ficha: escribir la portada entera ya hecha dentro de la página (medido: lista completa de 1,4 a 0,7 s) y que la foto grande de la ficha salga de la copia propia al instante; de Cover Art Archive no se pide nada en vivo (6 a 8 s hoy). Quitar también el blanco de menos de 0,1 s al recargar.
   - Se comprueba: En la prueba por pantalla (N9.525) la portada enseña la lista completa sin esperar a los datos y la ficha su foto; en la web publicada, recarga mirada fotograma a fotograma
   - Publicado el 22-dic: fin de los saltos al recargar, cargador que no cancela, color medio
   - Descartado por medida el 22-dic: un solo fichero de código, recortar inicio.json, no bajar inicio_resto, pedir la foto grande a 600 en vez de 1000
11. **N9.111** · en curso · espera a N9.525, N9.503 — Fotos al bajar rápido: pedirlas con margen desde el principio y no un segundo después (medido: tres pantallas de fotos de 2,5 a 2,0 s). Criterio: 2 huecos como mucho a 0,3 s de parar y ninguno a 1 s.
   - Se comprueba: Prueba por pantalla (N9.525) en móvil y escritorio, y medido en la web publicada
   - Encontrado: 22-dic: con la carga del navegador, al bajar rápido con mala red las 4 fotos a la vista tardan 3,5 s: no cumple. Lo que queda es el peso y el servidor de las fotos: depende de las copias propias (N9.503)
12. **N9.115** · en curso · espera a N9.525 — Que cada pantalla responda pronto en un móvil modesto. Medido el 22-dic en la web publicada: enlace directo a un filtro 1,7 a 1,9 s (baja el índice entero antes de lo que necesita), calendario 1,8 s, artista 1,5 s y Mi música 2,0 s (pide un fichero por cada artista guardado).
   - Se comprueba: Prueba por pantalla (N9.525): enlace directo, calendario y Mi música dentro de su tope; Mi música se pinta con lo guardado en el móvil, sin esperar a la red
   - Encontrado: 22-dic: hecho el enlace directo (base.json y su fichero) y el año por meses: año de 7,7 a 1,7 s, Lo mejor de 3,8 a 1,7, Mi música de 3,5 a 1,8. Falta pintar Mi música con lo guardado en el móvil, sin esperar a la red
   - Enlace a filtro: base.json y solo el fichero que hace falta (medido en Lo mejor: de 1,8 a 1,5 s)
   - Mi música: guardar también portada, sello y subgénero al añadir un disco
13. **N9.527** · espera a N9.503 — Comprobación «portadas de casa»: qué parte de los discos de los listados tiene foto propia y cuántas fichas piden la grande fuera (22-dic: 52 % y 94 %).
   - Se comprueba: Prueba con un disco de cada origen; aviso por debajo del 98 %
14. **N9.481** · en curso — Portadas nuevas en nuestra web cada día, sin esperar a una carga grande ni pedir permiso: portadas.yml mira cada noche si quedan portadas de webs ajenas y lanza solo las fases portadas y web. El 21-dic: 132 de 1.372 de inicio y ninguna miniatura de 200 px.
   - Se comprueba: La primera ejecución nocturna en verde y, en la web publicada, menos de 5 portadas de inicio de webs ajenas (salvo las que no existen)
   - Encontrado: 22-dic: Funciona para la portada de inicio, pero solo mira esa pantalla y cuenta como pendientes las que no existen. Hacer que mire todo el catálogo y descuente las imposibles, junto con N9.503. Falta ver una noche lanzada sola
   - 22-dic: lanzada a mano (50933201415, bien): copias propias en inicio de 1.071 a 1.191; quedan 142 ajenas de 1.497 (112 Cover Art Archive, 30 Deezer) tras entrar discos nuevos. La programada de las 02:19 UTC no había salido a las 03:36: comprobar si GitHub la retrasa o la salta.
   - Falta: ver la primera noche y medir la web
15. **N9.532** — Probar la caché de la web en el móvil (segunda visita y sin conexión): la única prueba está rota (pide la versión 17 y va por la 18) y no la lanza nadie.
   - Se comprueba: Corre en Pruebas y romper a propósito la caché de portadas la pone en rojo
16. **N9.109** — Con los datos nuevos del 14-dic (1.266 discos en la primera pantalla) fallan tres presupuestos web en Pruebas: carga ligera (4.195 elementos al abrir; tope 4.000), peso de la carga de la portada (2.070 KB en 26 peticiones; tope 24 peticiones) y reseñas con «hace N» (N9.28). Los datos crecen y la web no escala: reducir nodos al abrir (N9.102-4.7: ventana/virtualización o content-visibility medida, N9.106-C7) y peticiones de la primera pantalla.
   - Se comprueba: fluidez.cjs y web.mjs en verde sobre los datos reales de la rama datos sin relajar los topes.
   - Encontrado: 22-dic: Las pruebas pasan, pero porque el tope de la primera pantalla se subió a 1.100 KB esperando las copias propias. Ya están: medir y bajarlo (700 y luego 150) para que un empeoramiento salte
17. **N9.328** · en curso — Web: WebKit y web-vitals en fluidez.cjs (se mide solo Chromium ; el usuario usa un Pixel 9a con Chrome o Brave, así que Safari va después), tarjeta a 480 px con sizes exacto y comprobador naturalWidth frente a clientWidth·dpr (8 borrosas, 41 sobredimensionadas), tope de 6-8 peticiones de portada visibles primero, altura reservada de la cabecera de artista (une N9.130).
   - Se comprueba: Prueba: fluidez en WebKit con presupuestos; CLS de artista ≤0,010
   - Encontrado: 22-dic: Hecho: la medida con el motor del iPhone y el comprobador de tamaño de fotos. Falta corregir las fotos borrosas o demasiado grandes y poner tope de peticiones de fotos. Quitar de aquí la cabecera del artista, que va en N9.508
   - 21-dic: HECHO en tests/e2e: fluidez.cjs --motor webkit (se salta con aviso si WebKit no está instalado, salida 0; sin CPU×4 ni 4G emulada), comprobador naturalWidth frente a clientWidth·dpr (fluidez_imagenes.cjs; informa sobredimensionadas y borrosas, sin umbral nuevo: fluidez_sobredimensionadas_max / fluidez_borrosas_max opcionales en el yaml). Prueba tests/test_fluidez_webkit_imagenes.py. FALTA: web-vitals (paquete no instalado; no se añaden dependencias), tarjeta a 480 px y sizes exacto en site/js y portadas.py (cambia comportamiento, aparte), tope de 6-8 peticiones y altura reservada de la cabecera de artista, y medir en CI con WebKit instalado
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-06 N9.2201 WebKit y web-vitals; ea-06 N9.2203 tarjeta a 480 px y naturalWidth; ea-06 N9.2204 cola de peticiones de portada; ea-06 N9.2205 cabecera de artista con altura reservada.

## 2. Que la web no falle ni confunda (12)

18. **N9.533** — Si falla una sola descarga, la web deja de pedir los demás años durante toda la visita: las listas salen cortas, sin aviso ni «Reintentar». En Lo mejor, un fallo se guarda como lista vacía.
   - Se comprueba: Prueba que corta la red al pedir un año y Lo mejor, ve «No se pudo cargar todo · Reintentar», la devuelve y ve la lista completa
19. **N9.508** — Página de artista: los discos salen primero como tarjetas y, al llegar su fichero, desaparecen y salen como lista de la discografía. Es un salto que se ve. Pintarlos desde el principio donde van a quedarse.
   - Se comprueba: Prueba: con el fichero del artista tardando 2 s, ningún disco cambia de sitio ni de formato al llegar
   - Encontrado: 22-dic: Confirmado en el código: primero pinta tarjetas y al llegar el fichero las quita y las pasa a la lista. Es el salto que ve el usuario. Absorbe N9.130 con su medida (0,010 o menos)
   - Encontrado el 22-dic porque la prueba del orden del artista pillaba la pantalla intermedia
20. **N9.529** — Discografía del artista ordenada por tipo: abrir en «Álbumes» (Metallica: 17 en vez de 1.017 filas mezcladas con directos y piratas), con el número en cada tipo y botón «Otros». Quitar el aviso falso «Mostramos los 100 primeros».
   - Se comprueba: Metallica abre con 17 álbumes y sin el aviso; un artista que solo tiene EP no sale vacío
21. **N9.530** — En el móvil los botones de género del artista no hacen nada: el clic solo se conecta a los de la cabecera.
   - Se comprueba: La prueba pulsa uno a 412 px de ancho y cambia el listado
22. **N9.118** · en curso — El «hoy» de la web es la fecha de los datos, no la del reloj: sin carga durante días, un disco ya publicado sigue en Próximos y el calendario marca otro día.
   - Se comprueba: Prueba con datos de hace 5 días: el calendario marca el día real y un disco de ayer no sale en Próximos
23. **N9.501** · en curso — Fallos de la web con los datos del 22-dic: un disco con una sola reseña quedaba por encima de otro con 6 a 10 de nota parecida en Lo mejor; la cabecera del artista medía 766 px en el móvil (biografía y miembros tapaban los discos); y cuatro pruebas daban por fijos unos datos que cambian (portadas de la semana, discos del artista).
   - Se comprueba: F5, D1, D4, U9, U10 y X126 en verde en Pruebas con los datos del 22-dic y vistos en la web publicada
   - Encontrado: 22-dic: el código y las pruebas están subidos, pero la última validación guardada (22-dic 04:48, anterior al arreglo) aún tiene D4 y U10 en rojo. Falta ver Pruebas en verde y la web publicada
24. **N9.534** — Seis artistas salen partidos en dos y no se encuentran al buscar por tener un guion distinto (Cro-Mags, Bong-Ra…): igualar guiones en la web como ya hace scraper/util.py.
   - Se comprueba: Buscar «cro-mags» enseña todos sus discos juntos
25. **N9.531** · espera a N9.529, N9.503 — Fotos en la página de artista: la portada de los discos que no son nuestros (92 % de las filas salen sin nada) pedida solo al verse la fila, y la foto del artista sin pasar por Deezer en cada visita.
   - Se comprueba: En 20 artistas conocidos, al menos la mitad de las 12 primeras filas con foto, y abrir un artista no pide nada a api.deezer.com
   - Encontrado: 22-dic: hecha la primera parte: la portada de los discos que no son nuestros se pide a Cover Art Archive al acercarse a ella. Falta medir en 20 artistas y la foto del artista sin Deezer
   - Medir antes con 200 discos cuántas portadas existen y cuánto tardan
   - Foto del artista: Wikidata exige citar al autor; la de Deezer no se puede copiar
26. **N9.125** — Python y JS no calculan lo mismo (hallado por tests/vectores_web.json, 20-dic): claveEtiqueta no quita calificadores («Abbey Road (Deluxe Edition)»), nota1 redondea los empates hacia arriba y Python al par, notaDe no entiende «85%» ni «B+» ni comprueba la escala («9/9», «11/10») y con dos notas toma la primera en vez de la media, y la nota ponderada del JS parte de la nota ya redondeada. Decidir la regla correcta en cada caso y alinear el lado equivocado.
   - Se comprueba: tests/test_vectores_web.py sin ninguna entrada js_difiere
   - Encontrado: 22-dic: Que las 237 reseñas con nota en porcentaje, letra o doble (188 discos) no salgan con un guion en la ficha: publicar la nota ya convertida por Python y quitar la conversión de la web. El redondeo y el resto no se notan
27. **N9.505** — La comprobación contra la web publicada (docs/verificacion.md) solo busca una palabra en el fichero de código: da por buena la recarga sin saltos mientras el usuario veía el parpadeo. Cambiarla por acciones reales en un navegador sobre la web publicada.
   - Se comprueba: Cada línea de docs/verificacion.md sale de una acción en el navegador; con el código del 21-dic la recarga saldría en rojo
   - Encontrado: 22-dic: Que «está en la web» se compruebe usando la web. Ya hay 29 comprobaciones reales en publicada.cjs tras cada publicación; falta retirar la búsqueda de palabras y su lista, y que docs/verificacion.md salga de esas acciones
28. **N9.516** · en curso — Publicar repetía siempre unos 5 min de pruebas de navegador que ya habían pasado: comparaba el número de versión y nunca coincidía. Ahora compara el contenido.
   - Se comprueba: En la siguiente publicación (con esto ya en main) el paso dice «Reutilizo la prueba en navegador» y tarda menos de 2 min
   - Encontrado: 22-dic: Falta ver que la siguiente publicación reutiliza la prueba y tarda menos de 2 min
   - Encontrado el 22-dic en el repaso fichero a fichero (N9.486)
29. **N9.560** — El filtro por medio puede separar el mismo medio según su reseña llegue directa o por Wikipedia (usa la fuente y no el medio): al filtrar faltarían discos. Visto al leer el código; falta medir a cuántos afecta.
   - Se comprueba: caso nuevo en tests/test_medios_filtro.py
   - Contar los discos afectados con los datos actuales
   - Agrupar por medio_id

## 3. Que una carga no pierda datos ni publique algo peor (16)

30. **N9.106-B4** — Que una carga que pierde discos, reseñas o fuentes no se publique sola: el código para compararla con la anterior existe y nadie lo llama. Incluye que web y portadas se nieguen a trabajar con cero discos.
   - Se comprueba: Prueba: una carga con un 30 % menos de discos se guarda pero no pide publicar y lo dice; con cero discos la web anterior sigue intacta
31. **N9.81-C-T-A7** — Que el bloqueo de un solo servidor (Wikidata, Deezer, ListenBrainz) no pare la carga entera: hoy la fase artistas devuelve error y no se llega a escribir la web.
   - Se comprueba: Prueba: con Deezer bloqueado la fase termina con aviso y las siguientes se ejecutan
32. **N9.535** — Las alarmas de «esta fuente ha caído» no saltan en las cargas que se cortan y se reanudan: 65 de 72 fuentes no tienen historial (Get Ready to ROCK! bajó de 541 a 145 y sigue en verde).
   - Se comprueba: Prueba: leer, cortar antes de escribir y reanudar deja una sola entrada en el historial y la caída de 541 a 145 avisa
33. **N9.403** — recoger no pierde lo ya leído: capturar el fallo por disco (emparejado), por página (rss/wp_rest) y por artista (radar MB), conservar lo leído al bloquear (N9.81-B-R7) y emparejar primero lo que más valor tiene (radares con mbid, ventana reciente).
   - Se comprueba: Prueba: un 403 en la página 3 conserva las páginas 1-2; una excepción en un disco no tira el emparejado; el orden de emparejado es por valor
   - Encontrado: 22-dic: Si una web corta a mitad de la lectura, se tira todo lo que ya se había leído de ella.
34. **N9.476** — Que una carga larga se vigile a sí misma: (a) contar en `recoger` cuántas peticiones son de cosas ya guardadas y avisar en los primeros minutos si pasan de un tope; (b) comparar el ritmo real con el estimado y avisar si se desvía mucho (el 21-dic se estimaron 2.955 s y pasaron más de 5 h sin aviso); (c) una prueba de «segunda pasada»: con la caché real de la rama `datos`, repetir la fase no debe pedir casi nada. La prueba humo no lo vio porque solo mira que las fases acaben, no cuánto piden.
   - Se comprueba: Prueba que quita el arreglo N9.475 y comprueba que la alarma salta; y con el arreglo no salta
   - Encontrado: 22-dic: Evita otra carga perdida: el 21-dic se pidieron 6.181 discos que ya estaban guardados y nadie avisó en 5 horas. Ya se escribe el contador; falta la alarma y la prueba de «segunda pasada».
35. **N9.536** — Que cortar una carga en portadas, mapear o criticas no pierda lo hecho (en portadas puede ser casi una hora de imágenes).
   - Se comprueba: Prueba que recorre las fases con red y falla si una escribe algo costoso sin declararlo; corte real de portadas con imágenes de mentira
36. **N9.537** — Que la carga no muera por un corte de red al cerrar una fase ni acabe en verde si falta un módulo, y que publicar tenga tope de tiempo.
   - Se comprueba: Prueba: remoto que falla una vez al cerrar fase, módulo que no existe y todos los trabajos con tope
37. **N9.452** — `checkpoint_fichero` devuelve True cuando el almacén está ocupado aunque no haya copiado nada: usar `instantanea` (VACUUM INTO) y no dar por bueno un punto de control sin copia.
   - Se comprueba: Prueba: con el almacén bloqueado el punto de control falla o reintenta, no devuelve True
   - Encontrado: 22-dic: checkpoint_fichero da por buena la copia aunque la base estuviera ocupada; se podría subir un novedades.db sin lo último y repetir consultas a MusicBrainz al reanudar. Basta mirar la fila que devuelve wal_checkpoint
38. **N9.450** — semanal.yml: límite de tiempo de la carga a 310 min o job a 350 (hoy 320/340 muy justo), `timeout` y umbrales leídos de `config.yaml` por un paso Python, y un paso que imprime `llamadas_cache/llamadas_red` y el registro de restauración de caché.
   - Se comprueba: Prueba: test_workflow lee el límite de config; el registro de la carga muestra el % de caché
   - Encontrado: 22-dic: el trabajo se corta a 340 min, la carga para a 320 y luego vienen hasta 90 s de parada, empaquetar y hasta 12 min de validación; si no cabe, GitHub mata el trabajo antes de relanzar. Bajar a 310 o subir a 355
39. **N9.447** — Métricas por fase también en cada punto de control (no solo al terminar), en `GITHUB_STEP_SUMMARY`, con alarma si la caché de Actions sirve menos del 50 % (R53 en validar).
   - Se comprueba: Prueba: `registrar_metricas_parcial` escribe tras cada fase; R53 falla con caché < 50 %
   - Encontrado: 22-dic: sin esto las cifras de duración mienten. La carga del 21-dic duró 13 h 20 min y consta como 5 h 19 min porque cada reanudación pisa los segundos y contadores de la anterior. Sumar por pasada y escribir también en las paradas parciales
40. **N9.466** — Caché de Actions al 99 % (9,9 de 10 GB, aviso del vigilante del 21-dic durante la primera carga completa): GitHub expulsa las más viejas al llegar al tope y puede llevarse las cachés de páginas y lecturas o los índices de volcado. Limpieza propia en un workflow (gh cache delete con GITHUB_TOKEN; la sesión no puede listar cachés: el proxy lo prohíbe): borrar las de ramas cerradas, dependabot y humo, y conservar solo la última de cada familia de claves (cache-datos-*, volcado-mb-f2-*, volcado-artistas-*). Medir el tamaño por familia antes de decidir.
   - Se comprueba: Prueba: la limpieza elige para borrar solo cachés fuera de las familias protegidas y conserva la última de cada una (lista simulada); el vigilante deja de avisar bajo el 70 %
   - Encontrado: 22-dic: la caché de Actions está al 99 % de 10 GB; si GitHub borra las páginas leídas, la siguiente carga vuelve a pedirlas. La medida por familia ya está; falta borrar las copias viejas de cache-datos y dejar la última
   - 21-dic: apuntada al saltar el aviso del vigilante durante la carga. Es destructiva: se hace después de la carga y con la lista de lo que se borra a la vista. No se ha tocado nada.
41. **N9.326** · en curso — Respaldo del almacén: snapshot comprimido .db.zst con VACUUM INTO (almacen_datos.db pesa 129 MB y no puede ir a git), Release de GitHub con rotación de 3 (subir antes de borrar; nunca --clobber sobre un único asset), .db fuera de git; plan B novedades.db.zst en git y squash periódico de la rama datos.
   - Se comprueba: Prueba: restaurar el último snapshot reproduce el hash del almacén; fallo de subida no pierde el anterior
   - Encontrado: 22-dic: hoy no hay ninguna copia fuera de la rama datos. respaldo.yml no puede funcionar porque busca una caché almacen- que nadie guarda. Lo más corto: que la copia sea de data/novedades.db y los JSON de datos (que sí están en git), no de almacen_datos.db, que se rehace
   - 21-dic: scraper/respaldo.py (crear/restaurar/subir/bajar_ultimo, sin --clobber, rotación de 3), config `respaldo:`, .github/workflows/respaldo.yml escrito y NO ejecutado, tests/test_respaldo.py (4). Falta: lanzar respaldo.yml con gh real, ajustar la clave de caché del almacén en el workflow, cablear un punto de control en pipeline.py y el plan B (squash de datos).
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.202 snapshot comprimido; ea-02 N9.204 respaldo en Release con rotación; ea-02 N9.206 squash de la historia de datos; 06 §5 opción B (Release como respaldo); 03 §7 #7 (N9.108) clasificar sola desde datos o Release.
   - 22-dic: el workflow no puede funcionar: recupera una caché «almacen-» que ninguna carga guarda, y cada carga empieza sin la base. Los datos no corren peligro (están en la rama datos). Falta que la carga guarde la base antes de poder copiarla.
42. **N9.434** — `web.mjs` en tres partes dentro de `semanal.yml` con `tests/e2e/web_paralelo.sh` (de 8 a 3-4 min; margen contra el límite de 340 min).
   - Se comprueba: Prueba: test_workflow comprueba que semanal.yml usa web_paralelo.sh; la validación final espera las tres partes
   - Encontrado: 22-dic: La prueba en navegador tarda más de 8 min, el paso se corta a los 12 y también instala el navegador y mide con Lighthouse: si se pasa, esa carga se queda sin validación. Lanzar las tres partes a la vez
43. **N9.436** — Presupuesto `anio/<año>.json` (78 % de 4 MB): alarma temprana (aviso al 70 %, fallo al 90 %) y que durante la carga sea aviso, no `SystemExit`; el fallo queda para la puerta.
   - Se comprueba: Prueba: una carga con el año al 85 % avisa y sigue; la puerta falla al 91 %
   - Encontrado: 22-dic: El fichero de 2025 va al 78 % de su tope y al pasarse la web deja de generarse (se queda la vieja) sin aviso previo. Avisar al 70 % en validar
44. **N9.81-D-D.7.1-5** — Minutos: ejecutar el navegador solo si cambian los datos y no hacer la «diaria vacía» si no hay estado a medias; ahorro ≈ 7 min × 30 días.
   - Se comprueba: Medir minutos mensuales de Actions.
   - Encontrado: 22-dic: Cada noche, sin nada a medias, se instala el navegador, se prueba, se vuelve a publicar y se comenta en la petición 30, lo que despierta a la sesión y gasta cuota. Basta mirar estado_pipeline.json y salir
   - Añadir un paso previo en el job diario que compruebe sin checkout pesado si hay estado a medias (gh api del estado_pipeline.json en datos).
   - Si no hay, terminar con `exit 0` antes de checkout/pip/caché.
   - Combinar con D.5.4.
   - Medir.
45. **N9.81-F3-02** · en curso — F3-02: Estado «caída» para dominio suspendido o redirigido
   - Se comprueba: prueba unitaria con respuesta simulada
   - Encontrado: 22-dic: Si una web no responde, hoy se apunta como «error» o «vacía», se vuelve a esperar por ella y el aviso de «varias webs caídas» no puede saltar nunca. La prueba que hay solo busca la palabra en el código.

## 4. Discos y géneros correctos y completos (18)

46. **N9.423** — `python -m scraper.clasificar --simular`: repite toda la clasificación sobre el almacén en solo lectura (≈8 s), imprime acierto exacto, principal y hF y cuántos discos cambian; para probar reglas sin lanzar la Action.
   - Se comprueba: Prueba: --simular no escribe nada y reproduce las cifras de la muestra
   - Encontrado: 22-dic: Permite ver en 10 segundos qué discos entran y salen antes de tocar una etiqueta; sin eso se cambian reglas a ciegas
47. **N9.422** — Wikidata en mapear acotado: conjunto fijo de unas 300 etiquetas con respuesta revisada para probar cada cambio, recorrido de 1-2 niveles y que el antepasado coincida con la familia; corregir `mathcore → grindcore` con un fichero de correcciones manuales que viva en `main` (el CSV está solo en `datos`).
   - Se comprueba: Prueba: las 45 etiquetas frecuentes dan ≤3 errores con Wikidata simulado; mathcore deja de caer en grindcore
   - Encontrado: 22-dic: Quita 427 discos que no son de los géneros del usuario (353 usos de «harsh noise wall»; música clásica; baile duro) y sube el acierto a 70,0 %. Añadir: fichero de correcciones a mano en main que mande sobre Wikidata y la regla de alias amplios también para lo que venga de Wikidata
48. **N9.498** — Un artista que publica en masa llena la web: Rumonoise (1 oyente en ListenBrainz) tiene 249 discos en el catálogo y ocupa 85 de los 1.497 del índice de la portada. Regla general y configurable (discos por artista y mes sin reseña ni oyentes), nunca un nombre escrito a mano.
   - Se comprueba: Ningún artista sin reseñas pasa del tope configurado en el índice de la portada (comprobación en scraper/validar.py)
   - Encontrado: 22-dic: Confirmado: 249 discos de Rumonoise en los datos del 22-dic. Quita sitio a discos que interesan en la portada. No hay regla que lo limite
49. **N9.540** — Que no entren grabaciones antiguas de radio como novedades (Tom Petty 2, Judas Priest 1): «Remastered, Live On Broadcasting» en el título.
   - Se comprueba: Los tres títulos quedan fuera, R5 en verde y un directo nuevo sin «Remastered» sigue dentro
50. **N9.81-F3-25** — F3-25: `ucr_lanzamientos`: pedir `{año+1}` desde el 1-nov
   - Se comprueba: aparecen items de enero del año siguiente cuando exista la página
   - Encontrado: 22-dic: Los lanzamientos de rock de 2027 no se están leyendo y hoy es 22 de diciembre. Es cambiar una palabra: hasta «siguiente» en vez de «actual».
51. **N9.499** — Fuentes que ya no dan nada en la carga: `popmatters` (bloqueo HTTP 406 en todas las cargas), `beatsperminute` (355 → 0) y `bpm_mejores` (50 → 0; la lista de 2026 responde 404), y `getreadytorock` (541 → 145). Saber la causa de cada una sin saltarse ningún bloqueo; si está bloqueada, apagarla con nota.
   - Se comprueba: Cada fuente activa da datos o está apagada con su motivo (R5 y robots_por_fuente en verde)
   - Encontrado: 22-dic: Fuentes que fallan en cada carga: PopMatters (406), Beats Per Minute (0), su lista anual (404) y Get Ready to ROCK! (corta en la página 47; faltan 18 meses). Añadir ReGen, prohibida por robots.txt y aún encendida: mantiene R19 en rojo.
   - Registros 50832804126, 50904414854 y 50958663327
52. **N9.107** · en curso — La carga de 14-dic dejó data/discos.json con 17.281 discos (antes 13.013), 474 con título en alfabeto no latino (japonés, cirílico, griego) y ids de 1 carácter ('7','x','11'): se coló música que no es en inglés y las pruebas de Pruebas fallan (id demasiado corto, índice de 5,84 MB frente a 338 B/disco, portada de 2.071 KB). Averiguar por qué entran (qué fuente, qué filtro de idioma falla), arreglar el filtro de idioma/alfabeto y la generación del id (mínimo y unicidad con alfabeto no latino), y comprobar que la web publicada no cambia hasta que esté arreglado.
   - Se comprueba: data/discos.json sin títulos en alfabeto no latino, ids de ≥3 caracteres únicos, tests/test_config_y_datos.py y fluidez verdes en Pruebas.
   - Encontrado: 22-dic: 73 discos con el título entero en japonés u otro alfabeto siguen en la web: el filtro mira artista y título juntos, y un artista con nombre latino los salva. Los identificadores ya están bien. Ojo: las letras de adorno (𝒞𝑅𝒯) son latinas.
53. **N9.538** — 4.771 de 12.745 artistas (The Cure, U2, Madonna…) siguen sin biografía ni miembros y 9.960 discografías se leyeron con una sola página: releerlas de la copia de MusicBrainz sin el tope de 1.000, que solo debe contar peticiones reales.
   - Se comprueba: En los 1.000 artistas más escuchados no queda ninguna ficha vieja y todas tienen rg_total
   - Une N9.103-5.7
   - Repartir de paso la fecha de los parecidos: el 74 % caduca la misma semana
54. **N9.539** — La comprobación de discografías cortadas da un falso rojo (tres artistas completos con justo 100 filas) y no ve las 9.960 leídas a medias.
   - Se comprueba: J6 en verde con los datos del 22-dic y aviso con las que siguen sin total
55. **N9.81-F1-44** — F1-44: `americanauk`: abrir solo las reseñas sin nota
   - Se comprueba: Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada
   - Encontrado: 22-dic: 564 de las 945 críticas de Americana UK no tienen nota: siempre se abren las mismas 400 primeras, aunque ya la tengan, y nunca se llega a las demás.
56. **N9.81-F2-05** — F2-05: Leer las reseñas de The Quietus
   - Se comprueba: lector real sobre la página guardada da ≥ 10 items con artista y título correctos, 0 en «Books»/«Live Reviews»; los items sin datos no crecen
   - Encontrado: 22-dic: Las críticas de The Quietus se leen pero se guardan como noticia: casi ninguna sale como crítica en la ficha del disco. Falta que la categoría Reviews cuente como reseña.
57. **N9.81-F2-20** — F2-20: Angry Metal Guy: nota desde la etiqueta numérica
   - Se comprueba: ≥ 1.050 de 1.107 reseñas de AMG con nota; prueba con 5 casos reales
   - Encontrado: 22-dic: 697 de las 1.118 críticas de Angry Metal Guy salen sin nota, y la nota está en las etiquetas de la entrada.
58. **N9.550** — Quitar de la web lo que no es una reseña: unas 12 de las 51 que encontró la búsqueda por revistas son conciertos, vídeos, giras o avisos de venta, y se reponen en cada carga sin volver a mirarlas.
   - Se comprueba: Prueba con las 51 direcciones reales marcadas a mano: 0 malas aceptadas y ninguna buena perdida
   - Va antes de encender el índice por revista (N9.321), que multiplicaría las falsas
59. **N9.321** · en curso — Reseñas: es_resena con lista blanca (2 falsos positivos reales), webs vetadas recordadas, índice local por revista (descargar posts y casar en memoria: coste ∝ posts, no discos×revistas), búsqueda dirigida por oyentes del disco, nota normalizada por medio y bayesiana, denominador de cobertura configurable (decisión del usuario: universo «con señal» 8.008 discos = 45,9 %).
   - Se comprueba: Prueba: americanahighways (954 reseñas conocidas) se recupera con ≈30 peticiones; 0 falsos positivos en los casos conocidos
   - Encontrado: 22-dic: dos de cada tres discos no tienen ninguna reseña y la búsqueda actual gasta 300 preguntas por carga para 13 aciertos. Falta activar el índice por revista, medir su acierto y empezar por los discos con más oyentes
   - 21-dic: hecho: es_resena con lista blanca (config busqueda_inversa.es_resena_blanca, pisable por revista), webs vetadas recordadas (_vetada|id, vetada_dias), índice local por revista (modo indice: posts en data/cache/indice_revistas, retomable, casado en memoria; prueba tests/test_resenas_indice.py: 954 reseñas con ≤30 peticiones).
   - Falta: búsqueda dirigida por oyentes del disco, nota normalizada por medio y bayesiana (no tocadas), medir en la Action el acierto real por revista (la lista blanca puede bajar el recall: ajustar por revista con busqueda_inversa.es_resena_blanca: []).
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-05 N9.2501 denominador con señal; ea-05 N9.2502 es_resena con lista blanca; ea-05 N9.2503 índice local por revista; ea-05 N9.2504 dirigida por oyentes; ea-05 N9.2506 nota_10 con bestRating y agregada bayesiana; ea-05 N9.2509 webs vetadas recordadas; 02 §9 #4 (parte) webs vetadas y es_resena.
60. **N0.27** · en curso — Más reseñas agregadas (petición del 11-dic): buscar fuentes nuevas de reseñas con feed RSS permitido por robots.txt (PopMatters, Exclaim, Clash, DIY, Slant, God Is in the TV, Backseat Mafia, Ghost Cult, Metal Injection, Albumism, Treble, American Songwriter, Tiny Mix Tapes) y medir cuántos discos sin reseña cubren
   - Se comprueba: resenas_cobertura sube y solo_radar_max_pct baja; cada fuente nueva lee 20 o más entradas con patrón de título
   - Encontrado: 22-dic: Más discos con crítica: hoy la tienen el 31 % y casi la mitad de los discos (9.010) solo salen en bases de datos, sin ninguna revista.
61. **N9.407** — Medir el embudo de radar_listenbrainz con `universo_mb.json`: 28.922 candidatos de los que se descartan miles; probar el filtro de dos etiquetas de la taxonomía antes de convertir en candidato (decisión de producto: afecta a la cobertura, medir primero).
   - Se comprueba: Informe con cobertura perdida y consultas ahorradas del filtro de 2 etiquetas; sin cambiar el comportamiento hasta decidir
   - Encontrado: 22-dic: La mitad de la web (9.075 discos) son discos que solo salen en bases de datos y casi ninguno tiene crítica (2). Medir qué se perdería si se exige una segunda señal y proponérselo al usuario.
62. **N9.541** — El acierto por familia está mal calculado: rock sale 42 % y es 90 %.
   - Se comprueba: Un disco de dos familias acertadas cuenta entero; con los datos del 22-dic rock da 90 %
63. **N9.542** — Avisar cuando una sola etiqueta sostiene demasiados discos (habría cazado vaporwave, R&B y ruido) y cuando pase del 8 % los discos sin subgénero.
   - Se comprueba: Prueba con tres discos inventados

## 5. Lo que pediste: sellos, búsqueda y ponerse al día sin cargas enormes (7)

64. **N9.490** — Listado de sellos: índice de los 6.857 sellos que ya tienen los discos, con su número de discos, buscador y orden, y la página de cada uno pidiendo solo sus discos (hoy filtrar por sello baja los años enteros y no hay listado). 2.090 discos no traen sello.
   - Se comprueba: Prueba en navegador: el listado cuenta como los datos y abrir un sello pide menos de 100 KB
   - Encontrado: 22-dic: Hoy tocar un sello baja los años enteros y no hay listado de sellos
65. **N9.491** — Búsqueda como la de Spotify o Tidal: resultados agrupados (artistas, discos, sellos), lo más conocido primero, y erratas sin bajar todos los discos (hoy 1,5 MB). Canciones: hoy no se pueden buscar.
   - Se comprueba: Lista fija de búsquedas reales (con erratas) con el resultado esperado entre los tres primeros
   - Encontrado: 22-dic: Buscar «the cure» y que salga el artista primero, con erratas y sin bajar 1,5 MB, es de lo que más se nota. El dato para ordenar (oyentes por artista) ya está guardado: 11.598 artistas
66. **N9.477** — Trabajar sin cargas completas: un cambio de código recalcula solo las fases afectadas y las que dependen de ellas, sobre lo ya guardado; la carga normal es la incremental (21 días); la completa, solo la primera vez o al ampliar los años. (a) comprobar que esta carga deja los candidatos en `datos` (el 21-dic no había: «candidatos previos: no», por eso hubo que hacerla completa); (b) ejecutar de verdad una incremental y medirla; (c) que el workflow no acepte `completa` si ya hay candidatos, salvo que se pida expresamente con motivo; (d) al cambiar código, calcular qué fases tocan y lanzar solo esas (`fases=` ya existe, hoy se elige a mano).
   - Se comprueba: Una incremental real terminada y medida, y una prueba que cambia una regla de clasificación y no hace ninguna petición de red a las fuentes
   - Encontrado: 22-dic: que un cambio de regla no obligue a otra carga de 13 horas y que los datos se pongan al día con una incremental (estimada en 1,3 a 3,5 h, sin medir). Los candidatos ya están en datos (32 ficheros); falta una incremental real medida y lanzar solo las fases afectadas
67. **N9.474** — Filtros y navegación: chips combinables que se recuerdan, vista y orden como chips visibles, contador «Mostrando N de M», Géneros visible, cabecera más baja, esqueleto inicial y pantalla de error con Reintentar. Origen: N9.468 (docs/web.md, estado del arte de UX).
   - Se comprueba: Prueba e2e por cada requisito de la fase W correspondiente
   - Encontrado: 22-dic: Que cambiar entre rejilla, lista y tabla esté a la vista y no dentro de Filtros. El resto ya está hecho: orden visible, reintentar, número de discos, Géneros como pestaña, filtros guardados y esqueleto
68. **N9.100** — Créditos completos del disco (productor, músicos, estudio) con las relaciones de MusicBrainz (gratis) y mostrarlos en la ficha
   - Se comprueba: Prueba con respuesta de MusicBrainz de ejemplo y bloque de web.mjs: la ficha muestra productor y músicos cuando existen
   - Encontrado: 22-dic: 879 discos ya traen productor, músicos y estudio y esos datos llegan a los ficheros de la web, pero ninguna pantalla los pinta. Solo hay que enseñarlos en la ficha y añadir la prueba de navegador
69. **N9.507** — Los datos de la web repiten cada disco en 8 clases de fichero (unos 310 MB, más 129 MB de páginas que solo saltan a la web; medido en local el 22-dic). Probar con datos reales dos caminos gratuitos y sin cuenta: una sola base SQLite leída por trozos desde el navegador, y Pagefind o MiniSearch para buscar. Medir género y año, artista, búsqueda y ficha en móvil, y peso total.
   - Se comprueba: Tabla con tiempos y peso de hoy y de cada camino en docs/arquitectura.md (N9.485), y decisión apuntada en data/revision_ficheros.yaml
   - Encontrado: 22-dic: Los datos repiten cada disco en 8 clases de fichero (unos 230 MB); con menos peso caben más años y las cargas suben antes
   - Ya hay un análisis en docs/arquitectura.md (N9.106-B, tabla 2, 14-dic): se mantuvo el JSON troceado con 108 MB; hoy son unos 430 MB, así que hay que repetir la decisión, no el estudio. sql.js-httpvfs: su autor no lo da por apto para producción
70. **N9.506** — Quitar data/fichas (30 MB): repite lo que ya va en el fichero de cada disco (data/d) y la web solo lo usa si ese falta.
   - Se comprueba: La ficha se abre igual por clic y por enlace directo, y un disco inexistente avisa; el sitio pesa 30 MB menos
   - Encontrado: 22-dic: data/fichas repite data/d: 29 MB y 869 ficheros menos

## 6. Que el estado y las pruebas digan la verdad (10)

71. **N9.544** — Que «petición cumplida» signifique hecha: 75 de las 144 que salen cumplidas solo citan un requisito general que no mira lo pedido (las fotos lentas, por ejemplo, pedidas al menos 8 veces).
   - Se comprueba: Cumplida solo con sus requisitos en verde y sus tareas hechas; con solo un requisito general, «sin comprobar»; Q193 deja de salir cumplida
   - Estado nuevo «en pausa» (servidor con base de datos)
   - Una tarea que no existe es un error; quitar el comentario pegado en unas 200 líneas
72. **N9.489** — Los 8 requisitos en rojo de la última carga (R5, R19, R26, D4, J6, U10, P9 y P15): cada uno con su tarea, y avisar cuando uno lleve dos validaciones seguidas en rojo, porque hoy lo que ya estaba en rojo deja de reclamarse.
   - Se comprueba: La siguiente validación sin esos rojos, o con su causa escrita; prueba con tres validaciones seguidas en rojo
   - R5 → N9.540 · R19 → N9.499 · R26 → N0.27 y N9.407 · J6 → N9.539 · P9 y P15 → N9.521 · D4 y U10: la prueba cambió después; mirar en la siguiente carga
73. **N9.493** — Que el estado diga la verdad: `docs/estado.md` calcula «quedan 9 días» con un plan del 5-dic (data/plan_cierre.yaml) y 618 de 636 tareas cuelgan del mismo paso (K2). Lo que falta sale de los bloques de data/tareas.yaml; lo «hecho en código» se cierra con el registro de la carga o vuelve a pendiente (N9.129).
   - Se comprueba: Prueba: estado.md enseña tareas abiertas por bloque y ninguna cifra de días escrita a mano
   - Encontrado: 22-dic: docs/estado.md le dice al usuario días que salen de un plan del 5-dic y no de las tareas abiertas
74. **N9.521** — Comprobaciones que no comprueban (vistas al leer scraper/validar.py entero, 22-dic): (a) `capturas_al_dia` mira la fecha del fichero en disco, que en GitHub es siempre la de la descarga: da 0 días aunque las capturas sean viejas; (b) hay dos registros de términos de uso y el segundo (revision_terminos.csv) no se guardó nunca: su comprobación está en rojo desde que se creó; (c) el contraste y el foco se midieron una vez el 13-dic y la prueba lee ese fichero fijo, no la web; (d) `verificacion` da por hecho un cambio si un texto aparece en el código; (e) mínimos de 50 % y 60 % escritos en el código; (f) los mensajes 303, 353 y 354 no están apuntados; (g) el peso de la primera pantalla tiene un objetivo de 150 KB, pero el límite que se exige se subió de forma provisional a 1.100 KB el 14-dic y sigue ahí.
   - Se comprueba: Para cada una, una prueba que la hace fallar con un caso malo (capturas viejas, fuente vetada sin apuntar, contraste roto a propósito)
   - Encontrado: 22-dic: Comprobaciones que dan verde sin mirar: capturas, contraste, términos. Añadir las nuevas de validacion.md: requisitos que solo miran la fecha del estudio y frenan falsos rojos (P15)
75. **N9.523** — Repasar los 170 ficheros de pruebas, que no estaban en el repaso: qué comprueba cada uno de verdad, cuáles solo buscan un texto en el código o leen datos fijos, y cuáles se repiten.
   - Se comprueba: Los 170 con conclusión en data/revision_ficheros.yaml y las pruebas débiles apuntadas
   - Encontrado: 22-dic: El repaso de las 170 pruebas lo hace este barrido; falta aplicarlo: quitar las que miran documentos o ficheros viejos y arreglar las que siempre dan bien
76. **N9.546** — Pruebas que faltan de 32 cosas ya hechas (marcadas `sin_prueba` en data/tareas_cerradas.yaml): escribir la de las que protegen algo y dejar dicho cuáles no la necesitan.
   - Se comprueba: Ninguna tarea cerrada con `sin_prueba` salvo las que digan por qué no la necesitan
77. **N9.545** — Pruebas de navegador que no lanza nadie: rescatar novedades_artistas y parecidos_motivo dentro de web.mjs y retirar siete que solo sacaban capturas de un día.
   - Se comprueba: Ningún fichero de tests/e2e sin lanzar, salvo los marcados como manuales
78. **N9.547** — Quitar lo que nadie usa: informe.py y docs/informe.md, la variante de 1.000 px, servidor.py con su piloto, particiones, humo_vigente, alarmas_limites, artistas_esquema, theaudiodb_artistas y las listas viejas de trabajo.
   - Se comprueba: La carga de humo termina igual y las pruebas pasan sin esos ficheros
   - Une N9.509; mirar antes cada fichero: si alguien lo usa, se queda
79. **N9.559** — Ficheros que la auditoría del 22-dic marcó para simplificar, sustituir o archivar y que se quedaron sin tarea (26): sobre todo pruebas que nadie lanza o que solo miran palabras.
   - Se comprueba: tests/test_revision_ficheros.py: ninguno queda con esa conclusión sin tarea abierta
   - Archivar lo que no lanza nadie; antes, pasar a web.mjs lo único que comprueba parecidos_motivo.cjs y novedades_artistas.cjs
   - Qué hacer en cada uno: campo alternativa de data/revision_ficheros.yaml
80. **N9.103-7.10** — Borrar mejoras.py y mejoras.yaml, meter verificacion en la puerta de hecha y unir auditoria con estado_peticiones.
   - Se comprueba: Pytest verde y una sola cifra de peticiones cumplidas.
   - Encontrado: 22-dic: mejoras.py con mejoras.yaml y docs/mejoras-backlog.md repiten lo que ya hay en tareas; borrarlos deja una sola lista de pendientes. verificacion.py se queda

## 7. Calidad de los datos, después (27)

81. **N9.103-5.10** — Resolver los 2.920 nombres sin MBID con búsqueda por nombre, umbral y revisión de muestra.
   - Se comprueba: Precisión ≥ 95 % en 100 casos; sube el 73,7 % de discos con artista identificado.
   - Encontrado: 22-dic: El código funciona, pero pregunta a MusicBrainz nombre a nombre (unos 6 s cada uno): 185 hechos y 1.622 pendientes, unas 6 cargas más. El índice del volcado ya sabe buscar por nombre y nadie lo usa: haría casi todo sin peticiones. Los que se resuelvan ganan página completa. Une la parte pendiente de N9.312 y N9.430
82. **N9.81-A8** · en curso — Una sola capa HTTP: artistas.py, portadas.py, universo.py y verificacion.py pasan por Navegador (robots, bloqueo, candado, métricas); 5xx con retroceso exponencial y aleatoriedad en todos.
   - Se comprueba: grep urlopen scraper/*.py vacío (prueba); pruebas de 429/503 también en los módulos migrados.
   - Encontrado: 22-dic: portadas.py sigue pidiendo imágenes con su propio código (5 urlopen, líneas 176, 354, 436, 548 y 666), sin contadores ni bloqueo común; la prueba la excluye a propósito. Se evita no saber cuántas peticiones hace (la carga de portadas consta con 0 llamadas)
   - artistas.py: sustituir _abrir_con_reintentos (urllib.request.urlopen, línea ~42) por Navegador.get con 'acepta=application/json' y reintentos en la capa común; adaptar tests/test_listenbrainz_reintentos.py.
   - portadas.py: reemplazar los dos urlopen (líneas ~91 y ~125) por Navegador; las imágenes son binarias, así que añadir a Navegador un get_bytes con ritmo, robots y bloqueo (hoy Respuesta solo lleva texto).
   - universo.py: la lectura en streaming del volcado de ~8 GB (tarfile r|bz2 sobre urlopen) no cabe en Navegador.get; añadir un método de streaming con ritmo y User-Agent comunes, o documentar la excepción.
   - verificacion.py: texto() usa urlopen a la web propia; pasarlo por Navegador o declararlo excepción justificada.
   - Añadir test que haga grep de 'urlopen' en scraper/*.py y falle si aparece fuera de la lista de excepciones.
   - Añadir pruebas de 429/503 en los módulos migrados (servidor simulado).
83. **N9.81-A16** · en curso — Avisos que se ven: aviso.yml y el resumen distinguen 'parcial', 'caché no guardada' y 'fuente que pasa a bloqueada'; el aviso incluye el motivo. Estado: parcial y pasos fallidos hechos; falta 'fuente que pasa a bloqueada'.
   - Se comprueba: Simulacro con un registro de ejemplo (prueba del texto del aviso).
   - Encontrado: 22-dic: aviso.yml no dice qué fuentes han pasado a bloqueadas y además lee siempre el estado de la carga grande aunque la ejecución sea de otras fases (aviso.yml:46), así que el usuario puede recibir un aviso equivocado
   - Verificar que aviso.yml lee estado_pipeline.json de datos y añade CARGA PARCIAL con motivo_parcial y fases pendientes.
   - Verificar que el aviso lista los pasos fallidos (jobs API), incluida 'Comprobar que la caché se guardó'.
   - Añadir a aviso.yml (o al resumen de semanal.yml) la lista de fuentes que pasan a estado 'bloqueada' leyendo data/estado_fuentes.json de datos.
   - Añadir en tests/test_workflow.py una prueba con un registro de ejemplo que compruebe el texto del aviso.
84. **N9.81-B-R9** — robots.txt: guardarlo en disco con caducidad de 24 h y tratar 5xx/401/403 del propio robots.txt como «no leer» (G7, falla abierto).
   - Se comprueba: Prueba con robots.txt simulado 503 y 403: la URL no se permite; y otra con 404: se permite.
   - Encontrado: 22-dic: Evita leer una web sin saber si lo permite: si robots.txt no se puede bajar por un corte de red, hoy se toma como «permitido». Lo de los errores 5xx ya está hecho.
   - En Navegador._permitido (http.py:131) distinguir 404/410 (todo permitido) de 5xx/401/403 (no leer) según RFC 9309.
   - Guardar el texto de robots.txt en la carpeta de caché (p. ej. dir_cache/robots) con fecha y reutilizarlo 24 h; la caducidad sale de config.yaml → peticiones.
   - Mantener la excepción para apis_documentadas.
   - Añadir a tests/test_http.py casos con SesionFalsa: 503, 403, 404 y 200 con HTML.
   - Comprobar con validar.robots_activo que sigue activo y medir cuántas fuentes pasan a Prohibido.
85. **N9.81-F1-02** · en curso — F1-02: Louder: leer la fecha de publicación de cada reseña
   - Se comprueba: prueba con la muestra guardada: fechas ≥ 27-jul-2026 y 0 sin fecha
   - Encontrado: 22-dic: Las 90 críticas de Louder entran sin fecha, así que ninguna cuenta como reciente ni ayuda a encontrar discos: 0 discos solo suyos.
86. **N9.81-F1-23** — F1-23: `getreadytorock`: leer la nota abriendo la reseña
   - Se comprueba: Prueba automática del cambio y comprobación en validar.py; cierre con Pruebas en verde y carga comprobada
   - Encontrado: 22-dic: Ninguna de las 107 críticas de Get Ready to ROCK! trae nota. Hacerla después de N9.499, que arregla su lectura.
87. **N9.81-F2-17** — F2-17: The Line of Best Fit (reseñas): artista y título exactos
   - Se comprueba: ≥ 80 % de las 537 como candidato con artista, título y fecha
   - Encontrado: 22-dic: 867 de 1.956 titulares de revistas (44 %) no se enlazan con su disco, y esas críticas se pierden. Una sola tarea para Line of Best Fit (366 sin pareja), Glide (315), No Depression (106) y Louder (64): apuntar cuáles son y mejorar el patrón de cada una.
88. **N9.81-F2-24** — F2-24: Bandcamp Daily: llegar al inicio de la ventana
   - Se comprueba: fecha mínima de `lecturas/bandcampdaily.json` ≤ 2025-01-15; la carga larga se hace una sola vez y luego es incremental
   - Encontrado: 22-dic: Bandcamp Daily solo se lee desde marzo de 2026 (1 página): faltan 14 meses de su selección.
89. **N9.81-F3-19** — F3-19: Validar el tamaño esperado de cada lista
   - Se comprueba: `validar`
   - Encontrado: 22-dic: Las listas de «lo mejor del año» salen a medias sin que nadie avise (10 de 40 en Country Universe, 34 de 50 en Louder). Apuntar cuántos discos debe traer cada lista, avisar si faltan y arreglar esas dos.
90. **N9.103-1.1** · en curso — Guardar metricas_carga.json por servicio y por fuente (peticiones red/caché/304, segundos, bytes).
   - Se comprueba: Prueba de red simulada y comprobación en validar.
   - Encontrado: 22-dic: El registro ya se guarda por servicio y por fuente, pero 35 fuentes (todas las que empiezan por «www.») salen sin peticiones ni segundos porque se busca su nombre con «www.» y se guardó sin él: no se sabe cuáles van lentas.
91. **N9.401** — radar_deezer más rápido y seguro: 4 hilos con el mismo cubo de fichas (0,25 s entre inicios), escritura atómica, `radar_deezer.json` dentro del punto de control, y el presupuesto de 4.000 peticiones cuenta solo las de red (hoy 31 min con 1 hilo). Va después de la decisión de Deezer (N9.322).
   - Se comprueba: Prueba: radar con red simulada acaba en menos tiempo y nunca hay dos inicios a menos de 0,25 s; un corte no deja el JSON a medias
   - Encontrado: 22-dic: El radar de Deezer es el único que va de uno en uno (unos 31 min). Con 4 a la vez y el mismo ritmo permitido, baja. Depende de lo que se decida en N9.322 y N9.406.
92. **N9.402** — `wp_rest` en louderthanwar y psychedelicbaby (si su robots.txt lo permite: una petición en vez de recorrer páginas con crawl-delay largo); hoy son 48 y 50 min de la primera carga completa.
   - Se comprueba: Prueba: test_fuentes_wp_rest con ambas fuentes; ejecución `--solo=` en la Action medida en minutos
   - Encontrado: 22-dic: Louder Than War (58 min) y Psychedelic Baby (50 min) son lo que más tarda al leer revistas; por la API de WordPress serían unas pocas páginas, si su robots.txt lo permite.
93. **N9.404** — Puerta del índice del volcado: una carga completa falla o avisa si falta la caché `volcado-mb-*` (en la ejecución 1 del 20-dic no se encontró y en la 2 sí; explicar por qué: ámbito de caché o referencia), y recoger imprime el modo y `lectura_desde` reales.
   - Se comprueba: Prueba de workflow: sin índice, el paso falla o avisa; el registro de la primera ejecución muestra «Cache restored from key: volcado-mb-…»
   - Encontrado: 22-dic: Sin el índice de MusicBrainz una carga pasa de horas a días, y recoger no lo dice. El vigilante ya avisa si falta o es viejo y el modo ya se escribe en el registro; falta el aviso dentro de la carga.
94. **N9.460** — Prueba golden por lector (syrupy o JSON propio) y huella de estructura por fuente en `datos`, con una regla de `validar` si los items de una fuente caen más del 50 % sin cambio de código.
   - Se comprueba: Prueba: 5 lectores convertidos a golden; la regla salta con una fuente simulada que cae un 60 %
   - Encontrado: 22-dic: Cuando una web cambia de diseño, la fuente se queda a cero y las pruebas siguen bien porque usan textos inventados. Guardar una muestra real pequeña por lector.
95. **N9.103-2.7** — Conjunto de 300 pares de prueba de emparejado con comprobación semanal.
   - Se comprueba: Precisión ≥ 98 %.
   - Encontrado: 22-dic: si un disco se empareja con otro distinto, la ficha enseña portada, sello y enlaces equivocados, y hoy nada lo vigila. No existe la muestra revisada
96. **N9.103-2.9** — Emparejar por identificador antes que por texto (Deezer, Bandcamp, Discogs ya vienen de MusicBrainz).
   - Se comprueba: 30 % menos búsquedas por texto con los mismos aciertos.
   - Encontrado: 22-dic: MusicBrainz ya nos da el enlace exacto de Deezer de 12.812 discos y aun así se busca en Deezer por texto; usar el enlace evita errores de emparejado y peticiones
97. **N9.103-2.13** — Otra vía de idioma para los 4.608 discos sin él (Bandcamp, Discogs, texto de reseña).
   - Se comprueba: Sin idioma < 2.000.
   - Encontrado: 22-dic: 4.753 discos no tienen idioma y pueden colarse discos que no son en inglés; 2.346 de ellos están en MusicBrainz sin idioma y 2.407 no están en MusicBrainz
98. **N9.106-A4** — Resolver el artículo de Wikipedia por `P436`/enlaces de MB y no solo por la lista del año (3.080 álbumes 2025+ enlazables)
   - Se comprueba: discos con tabla de críticas antes/después; objetivo +X puntos medido, sin cifra prometida
   - Encontrado: 22-dic: solo 837 discos tienen artículo de Wikipedia porque se busca únicamente en las listas del año; con el enlace que guardan MusicBrainz y Wikidata entrarían más discos con críticas, y Wikipedia da ya el 37 % de las reseñas
99. **N9.316** · en curso — Limpieza de MusicBrainz y HTTP: «no encontrado» con volcado caduca escalonado (hoy ~8.000 búsquedas a la vez en cada volcado nuevo), enfriamiento global por 503 y Retry-After, estado por intento (63 % de intentos perdidos), User-Agent y robots (grupos por nombre de bot, 5xx = no leer), estado «caída» real.
   - Se comprueba: Prueba: un 503 enfría a todos los hilos; un volcado nuevo no invalida todas las entradas a la vez
   - Encontrado: 22-dic: en la última carga hicieron falta 5.537 peticiones para 2.746 respuestas buenas y la fase tardó 2 horas y 23 minutos; falta guardar qué pasó en cada intento para arreglar la causa. El resto está hecho
   - 21-dic: enfriamiento global por 503/429 con Retry-After, «no encontrado» tras volcado escalonado, token de robots; tests/test_n9316_mb_http_limpieza.py (4). Falta: guardar el estado de cada intento a MusicBrainz (63 % perdidos) y el estado «caída» (lectores.py:293).
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: 01 §11 #3 no encontrado + volcado escalonado; 01 §11 #7 enfriamiento global por 503; 01 §11 #9 token de producto de robots, robots 5xx, Caida real.
100. **N9.414** — criticas (Wikipedia): caché negativa de artículos inexistentes, reintento o aviso de los lotes con `maxlag` y lote de 50 títulos.
   - Se comprueba: Prueba: un artículo inexistente no se vuelve a pedir; un lote con maxlag se reintenta o avisa
   - Encontrado: 22-dic: si Wikipedia contesta «ocupado», ese grupo de 20 artículos se pierde en silencio hasta la siguiente carga
101. **N9.416** — Términos de las fuentes de enriquecido sin leer: TheAudioDB (clave pública 123, anotar la decisión E4 en arquitectura.md), fanart.tv y Last.fm; registrar `terminos:` con fecha y enlace. Si no permiten el uso, se quitan.
   - Se comprueba: Prueba: cada fuente de enriquecido tiene `terminos.revisado`; test_terminos falla si falta
   - Encontrado: 22-dic: las condiciones de TheAudioDB no están registradas y la comprobación no lo ve porque solo mira las fuentes de fuentes.yaml, no los servicios de enriquecido. Last.fm sobra (N9.103-2.2)
102. **N9.81-D-D.3.2** — Dejar de guardar en datos lo que se regenera (site/d, site/data/{anio,fichas,artistas}, rss, cal, discos.json): quitarlo de GIT_RUTAS/datos_de_la_rama y generarlo en publicar/pruebas.
   - Se comprueba: Medir tamaño del repositorio y tiempo de git_guardar; tests/test_separacion_codigo_datos.py y test_ramas.py actualizados.
   - Encontrado: 22-dic: La web se regenera entera al publicar, así que guardar unos 47.000 ficheros generados en la rama datos solo hace lentas las subidas y las descargas y da choques. Quitar site/d, site/data, rss y cal
   - Quitar de `GIT_RUTAS` en pipeline.py (y `persistencia.git_rutas` en data/config.yaml) site/rss, site/cal y los subdirectorios regenerables de site/data.
   - Ajustar `patrones_generados` / datos_de_la_rama en scraper/ramas.py para no superponerlos.
   - Asegurar que publicar.yml y pruebas.yml (job web) ejecutan `python -m scraper.web` completo antes de subir/probar.
   - Actualizar tests/test_ramas.py y test_separacion_codigo_datos.py.
   - Limpiar de la rama datos lo ya versionado (git rm --cached) en un commit aparte.
103. **N9.128** — MusicBrainz tarda unos 23 s por llamada con 8 hilos en la carga (4.763 consultas en 5 h: 0,33/s frente al 1/s permitido). Medir dónde se pierde (esperas, 503, reintentos, hilos que se bloquean entre sí en el límite por servidor) y subir el ritmo sin pasar de 1/s.
   - Se comprueba: metricas_carga.json: ≥ 0,8 consultas/s sostenidas a MusicBrainz sin superar 1/s ni dar 503/429 repetidos
   - Encontrado: 22-dic: Ahorrar horas de carga: el ritmo ya va al tope permitido, pero el 63 % de los intentos a MusicBrainz no dan respuesta buena. Guardar el resultado de cada intento y probar menos hilos; cambiar el objetivo a respuestas buenas por segundo
104. **N9.543** — Side-Line se corta en la página 75 y le falta un mes; el aviso existe pero se pierde entre otros 45 de fuentes que tienen una sola página.
   - Se comprueba: Side-Line llega a 2024-12-18 y el aviso solo nombra las que de verdad se quedan cortas
105. **N9.549** — «[unknown]», «[no artist]» y «Various Artists» tienen página de artista (2.444 discos la primera): no son artistas.
   - Se comprueba: No existe fichero de artista para ninguno
106. **N9.551** — No gastar peticiones donde no hay nada: un tercio de las preguntas de la búsqueda por revistas va a Blues Blast (339 preguntas, 0 aciertos) y en cada carga se bajan unas 350 páginas buscando una portada que no está.
   - Se comprueba: Prueba: tras 100 preguntas sin acierto deja de preguntar, y la segunda carga pide 0 páginas ya vistas sin portada; el resumen separa nuevas y repuestas
107. **N9.552** — El mismo medio sale partido en dos en «Reseñado por» según llegue directo o por Wikipedia (The Line of Best Fit: 255 y 35): juntarlos.
   - Se comprueba: El mismo medio directo y por Wikipedia sale una vez y ningún disco repite medio

## 8. Orden interno, lo último (25)

108. **N9.513** — Recogida: calcular una sola vez los artistas de interés para los tres radares, dejar una sola forma de búsqueda inversa y pasar menos variables sueltas entre fases.
   - Se comprueba: Misma salida que hoy en tests/test_recoger_equivalencia.py y menos segundos en la prueba de humo
   - Encontrado: 22-dic: Ahorra segundos de la recogida, no lo nota el usuario. Absorbe N9.103-1.12, que pide lo mismo
   - Encontrado el 22-dic al leer la recogida (N9.486)
109. **N9.320** — Filtro por embeddings estáticos (Model2Vec) antes de Wikidata (umbral 0,7: cobertura 71 %, acuerdo 87 %; medido contra etiquetas clasificadas por Claude) y paso LLM del plan Pro movido entre mapear y clasificar_2 (hoy al final obliga a repetir artistas, web y validar); debe funcionar con 0 llamadas al LLM.
   - Se comprueba: Prueba: repetir el experimento contra filas revisadas por una persona; errores de Wikidata de 11-12 a ≤3 en las 45 etiquetas frecuentes
   - Encontrado: 22-dic: Reescribir: quitar el paso de Claude de la carga. No contesta una etiqueta desde el 28-nov porque Wikidata responde antes a todo; y si contestara repetiría artistas y web. Se evita un paso con contraseña que no hace nada. El filtro por embeddings se descarta
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-04 N9.231 embeddings estáticos; ea-04 N9.232 LLM entre mapear y clasificar_2; 03 §7 #8 mover el paso LLM.
110. **N9.424** — Terminar la muestra de referencia: rellenar las 39 filas por revisar y reasignar ids a los 13 discos desaparecidos (la muestra actual la etiquetó Claude, no una persona, y es optimista).
   - Se comprueba: Prueba: validar no cuenta filas por revisar ni desaparecidas
   - Encontrado: 22-dic: Mantiene fiable la medida del acierto: hay 39 filas sin rellenar y 18 discos que ya no están
111. **N9.451** — Escrituras atómicas (archivo temporal + reemplazo) en `radar.py`, `mapear.py`, `universo.py` y `estado.py`: D.1.3 solo cubre informe, web y referencias.
   - Se comprueba: Prueba: un corte durante la escritura de cada uno deja el fichero anterior intacto
   - Encontrado: 22-dic: Evita un fichero a medias si la carga se corta al escribir. Solo quedan tres sitios; radar y la tabla de etiquetas ya están
112. **N9.515** — Archivar la propuesta de géneros ya aplicada (taxonomia_propuesta, simular_taxonomia y su documento), con el visto bueno del usuario; antes, mover a la validación las dos funciones que usa.
   - Se comprueba: Pruebas en verde y la validación da el mismo resultado; ningún texto cita programas que no existen
   - Encontrado: 22-dic: Quita código y un documento que ya se aplicaron el 5-dic. Antes hay que mover dos funciones a validar y cambiar la cita a migrar_taxonomia, que no existe
   - Encontrado el 22-dic en el repaso fichero a fichero (N9.486)
113. **N9.446** — Fijar las acciones de los workflows por SHA con `pinact run`, comprobar con `pinact run --check` y dejar a dependabot el mantenimiento (cierra A14; zizmor `unpinned-uses` limpio).
   - Se comprueba: Prueba: `pinact run --check` sin avisos; test_workflow falla si aparece una acción sin SHA
   - Encontrado: 22-dic: fijar las acciones por su número exacto evita que un cambio ajeno en una de ellas entre en la carga; hay 9 avisos aceptados en la línea base
114. **N9.454** — Fijar el código de la carga: guardar en `estado_pipeline.json` el SHA de `main` con que empezó y que cada reanudación use ese SHA (o falle con motivo si `scraper/` cambió), para no mezclar versiones entre ejecuciones.
   - Se comprueba: Prueba: una reanudación con `main` distinto usa el SHA del estado o falla con motivo; el registro de la 4.ª ejecución muestra el SHA
   - Encontrado: 22-dic: guardar en el estado qué versión del código hizo cada pasada, para poder explicar resultados raros. No fijar el código entre pasadas: el 21-dic convino que las reanudaciones trajeran los arreglos
115. **N9.81-B-R11** — No guardar en data/cache/http las URLs de musicbrainz.org/ws/2/ porque musicbrainz.json ya es la caché (G9: dos copias de lo mismo, menos ficheros en git).
   - Se comprueba: Prueba: tras MusicBrainz.buscar() no hay fichero HTTP nuevo para musicbrainz.org.
   - Encontrado: 22-dic: Ahorra espacio: cada respuesta de MusicBrainz se guarda dos veces (en su caché y en la de páginas).
   - Añadir a config.yaml → peticiones una lista (p. ej. sin_cache_http: [https://musicbrainz.org/ws/2/]).
   - En Navegador.get (http.py:165) no leer ni guardar en dir_cache las URLs que empiecen por esa lista.
   - Comprobar que MusicBrainz._json sigue funcionando sin la caché HTTP (musicbrainz.json cubre búsquedas y artistas).
   - Escribir prueba en tests/test_http.py con SesionFalsa: la URL de MusicBrainz no crea fichero en dir_cache.
   - Valorar el ahorro de ficheros en data/cache/http (cifra de 127.357 sin repetir).
116. **N9.102-1h** — Sacar candidatos_io.py y cache/* de git y mover las 7 fuentes inactivas a fuentes_candidatas.yaml.
   - Se comprueba: datos no crece tras una carga; el JSON de la web sale igual.
   - Encontrado: 22-dic: La rama de datos pesa de más: sigue el fichero antiguo de MusicBrainz (26 MB), que ya solo se lee una vez para importarlo. Mover las fuentes apagadas a otro fichero no hace falta.
117. **N9.132** — La clave `www.theaudiodb.com` de peticiones.intervalos nunca se aplica porque `_host` quita el «www.»: cae en el intervalo por defecto (2,0 s, que coincide con el límite publicado, por eso no es grave hoy). Normalizar las claves de intervalos con la misma función y probar que cada clave de data/config.yaml se aplica a algún host.
   - Se comprueba: Prueba: todas las claves de peticiones.intervalos coinciden con el host normalizado de al menos una fuente o servicio
   - Encontrado: 22-dic: El ritmo puesto a TheAudioDB no se aplica porque se escribió con «www.»; hoy no pasa nada porque el de por defecto es igual de prudente.
118. **N9.324** · en curso — Escala a 5-10 años: particiones por año (estado y huella por partición; añadir 2024 ejecuta solo 2024), discos/descartados/candidatos por mes, ningún fichero versionado crece con los años (discos.json pasaría de 69 MB a unos 345 MB a 10 años), ventana de años y partición (mes, trimestre, año) en configuración.
   - Se comprueba: Prueba: carga sintética de 100.000 discos sin superar 20 MB por fichero versionado
   - Encontrado: 22-dic: Hará falta si se añaden muchos años; hoy el fichero mayor (discos.json, 59 MB) va por el 56 % del límite.
   - 21-dic (N9.329): cubre estas propuestas de los informes de carga-2026-12-21: ea-02 N9.205 trocear discos y descartados por mes; ea-02 N9.211 almacen.particion configurable; ea-01 §7 N9.211 estado y huella por partición; ea-08 N9.209 universo.anios y volcados.yaml como fuente única del rango; ea-06 §7.3 discos por año.
   - 21-dic: HECHO: scraper/particiones.py (clave mes/trimestre/anio, trozos .jsonl.gz por partición atómicos, huella y estado por partición: añadir un año ejecuta solo ese año), config.yaml → particiones, prueba tests/test_particiones.py (100.000 discos sintéticos, ningún fichero > 20 MB). FALTA: engancharlo a discos/descartados (almacen.py, datos_io.py) y a las fases con `particiones:` de data/fases.yaml; candidatos_io ya parte por mes; ventana de años única (ventana.anios_completos/volcados.yaml).
119. **N9.405** — `completar` de MusicBrainz con tope y caducidad: créditos 300 por carga (≈57 cargas para todo con ese tope) y fallidos con caducidad; decidir si se sube el tope o se acepta hacerlo en incrementales (unifica N9.100 y N9.103-2.5).
   - Se comprueba: Prueba: `completar` no pasa del tope por carga y no reintenta antes de la caducidad
   - Encontrado: 22-dic: Los créditos de discos se completan de 300 en 300 por carga; falta que los que fallan no se repitan antes de tiempo (sin comprobar cuántos hay).
120. **N9.412** — Lector del volcado mensual de Discogs (artists.xml.gz, CC0) en streaming, unido por id de Discogs del volcado MB, para `profile` y miembros de artistas sin Wikipedia.
   - Se comprueba: Prueba: cobertura de biografía sobre artistas sin Wikipedia y texto limpio, medidos
   - Encontrado: 22-dic: Daría texto a artistas sin Wikipedia. Medir antes a cuántos con el fichero gratuito de Discogs.
121. **N9.512** — Usar Protego para leer robots.txt y feedparser para los RSS en lugar del código hecho a mano, si dan lo mismo.
   - Se comprueba: Con los robots.txt y feeds guardados de todas las fuentes, mismas decisiones y mismas entradas que hoy; toda diferencia explicada
   - Encontrado: 22-dic: Menos código propio que mantener (robots.txt y RSS). Solo si da exactamente lo mismo con las fuentes reales; antes hay que guardar las muestras de N9.460.
   - Encontrado el 22-dic al leer la recogida (N9.486)
122. **N9.520** — Ordenar los estilos: 147 selectores definidos más de una vez (la tarjeta de lista, 6 veces) y 12 clases sin uso. Una sola definición por pieza.
   - Se comprueba: Capturas de las pantallas iguales antes y después en móvil y escritorio, y ningún selector repetido fuera de los cambios por ancho
   - Encontrado: 22-dic: Orden interno de los estilos de la web; no es de recogida.
   - Encontrado el 22-dic en el repaso fichero a fichero (N9.486)
123. **N9.103-2.2** — Quitar iTunes y Last.fm (aportan 0).
   - Se comprueba: Pruebas verdes y sin rastro de ambos.
   - Encontrado: 22-dic: Last.fm e iTunes están apagados pero siguen en el código, en la configuración y en una prueba; quitarlos evita confusiones (952 entradas muertas de iTunes en la caché)
124. **N9.103-2.15** — Mover etiquetas_extra.json y bandcamp.json al almacén y borrar el volcado duplicado.
   - Se comprueba: Pruebas verdes y ficheros fuera de datos.
   - Encontrado: 22-dic: un fichero de 25 MB se reescribe entero cada 100 discos; llevarlo al almacén ahorra tiempo y riesgo de fichero cortado. La parte del volcado repetido es N9.518
125. **N9.413** — Config del enriquecido fuera del código: URL con la clave pública 123 de TheAudioDB, días de Tidal (60/14) y umbrales de similitud 0,86 pasan a `data/enriquecimiento.yaml`; además, buscar por id antes que por texto, tratar el idioma y poner un cortacircuitos por fuente que falla.
   - Se comprueba: Prueba: ninguna cifra ni clave queda escrita en enriquecer.py; el cortacircuitos para una fuente tras N fallos seguidos
   - Encontrado: 22-dic: la dirección con clave de TheAudioDB, los días de Tidal y el parecido 0,86 están escritos en el código y la regla del proyecto es que todo sea configurable
126. **N9.510** — Leer las tablas de críticas de Wikipedia con la librería mwparserfromhell en lugar del lector de plantillas hecho a mano, si da lo mismo o más.
   - Se comprueba: Con los artículos ya guardados, mismas críticas o más que con el lector actual, y menos líneas de código
   - Encontrado: 22-dic: el lector propio funciona (acuerdo con Wikipedia 95,7 %) y tiene pruebas de plantillas rotas; cambiarlo por la librería solo si en 200 artículos da más críticas
127. **N9.518** — Limpieza del arranque: órdenes y formato antiguos de volcado_mb, la lista de fases repetida en fases.py y el paso provisional de Pruebas que reclasifica los datos.
   - Se comprueba: Pruebas en verde con el mismo resultado y volcado construido igual
   - Encontrado: 22-dic: volcado_mb.py conserva órdenes y un formato que solo usan las pruebas, y su descripción dice «no se usa todavía», que es falso
   - Encontrado el 22-dic en el repaso fichero a fichero (N9.486)
128. **N9.81-D-D.1.3** — Escritura atómica (.tmp + os.replace) de los ficheros de salida de informe, web, referencias, validar y auditoria con la función común http.guardar_json / un guardar_texto.
   - Se comprueba: Prueba que simula muerte a mitad de escritura y comprueba que el fichero anterior queda intacto.
   - Encontrado: 22-dic: Falta en validar (docs/validacion.md), estado.md, inicio.json, base.json, inicio_resto.json, index.html, data/mejores y data/listas: un corte a mitad puede dejar un fichero roto en la rama datos
   - Añadir `guardar_texto(ruta, texto)` junto a `guardar_json` en scraper/http.py con el mismo patrón .tmp + os.replace.
   - Sustituir los `open(...,'w')`/`write_text` de informe.py (docs/informe.md), auditoria.py (líneas ~117-118), referencias.py y validar.py (validacion.json/md, estado.md) por esas funciones.
   - En web.py usar `guardar_json` para site/data/*.json que hoy se escriben con open.
   - Prueba en tests/test_http.py que mata la escritura (excepción en json.dump) y verifica el fichero previo intacto.
129. **N9.453** — Corregir afirmaciones falsas en configuración y documentos: `config.yaml:337` («almacen_datos viaja con la caché»), la causa de N9.108 (los candidatos van a git en trozos y los borraba sincronizar), `cron` de N9.81-A5 («cada 6 h») frente a N9.106-B6 («semanal») frente a lo real (diario con autorrelanzado), P1b («DuckDB») frente al código (SQLite).
   - Se comprueba: Prueba: test_docs/test_tareas no encuentran las afirmaciones viejas; cada texto dice lo que hace el código
   - Encontrado: 22-dic: Queda una frase falsa en la configuración: dice que el almacén de datos viaja con la caché de Actions y ningún workflow de carga lo guarda. Lo demás estaba en documentos que se sustituyen (N9.495)
130. **N9.473** — Tema Auto/Claro/Oscuro con interruptor, color-scheme y dos theme-color; letras secundarias a 13 px y controles menores de 24 px. Origen: N9.468 (docs/web.md, estado del arte de UX).
   - Se comprueba: Prueba de contraste y tamaño táctil
   - Encontrado: 22-dic: Poder elegir claro u oscuro sin depender del móvil: los colores ya están preparados, falta el interruptor, y la barra del navegador sale siempre oscura también en el tema claro
131. **N9.548** — Ficheros viejos que nadie borra al generar la web: 263 calendarios de artistas, mejores, listas y 756 copias de portadas sin disco.
   - Se comprueba: Un artista sin discos por salir no conserva su calendario
132. **N9.553** — Contraste medido de verdad en cada envío y no guardado en un fichero del 13-dic; y presupuesto de rendimiento sin los topes retirados.
   - Se comprueba: Bajar a propósito el contraste de una pestaña la pone en rojo

## 9. Esperan una decisión tuya (4)

133. **N9.425** · Decisión del usuario — ¿Quitar vaporwave (681 discos entran solo por esa etiqueta) y R&B (373)? Son géneros ajenos a los que pediste.
   - Se comprueba: Decisión del usuario registrada en data/peticiones.yaml y alias aplicados con prueba, o rechazados con motivo
   - Encontrado: Recomendación: quitar los dos.
134. **N9.406** · Decisión del usuario — ¿Apagar Loudwire (sus condiciones prohíben leerla con programas; aporta 20 discos únicos en 90 días)? ¿Dejar Heavy Harmonies, que también tiene condiciones propias? Deezer seguiría solo por su API.
   - Se comprueba: Prueba: cada fuente vetada tiene `motivo` y `terminos.revisado` con fecha; ninguna se lee sin decisión
   - Encontrado: Recomendación: apagar Loudwire y dejar Heavy Harmonies mientras su web lo permita.
135. **N9.492** · Decisión del usuario — ¿Quieres 20 años de discos? Género, año, orden y sellos caben sin servidor si se recorta el detalle de los años viejos; buscar y combinar filtros sobre 20 años, no. Hoy hay 2025, 2026 y lo anunciado de 2027.
   - Se comprueba: Medida con 180.000 discos simulados: género y año, género en 20 años por nota, sello y búsqueda con erratas
   - Encontrado: Recomendación: primero dejar bien 2025-2027.
   - 21-dic, medido con 180.000 discos simulados y SQLite leída a trozos (GitHub Pages admite pedir trozos: 206): base de 129 MB; género de 2014 por nota 280 KB en 70 lecturas; género en 20 años por nota 472 KB en 118; un sello 196 KB; lista de sellos 16 KB; buscar «radio» 1.824 KB; género, país y nota a la vez 980 KB. Conclusión: sirve para listas con el orden preparado; para buscar y combinar filtros, no: eso pide un servidor.
   - 22-dic: sin fotos, el sitio pesa 447 MB con dos años: hacia el cuarto llegaría al tope de 1 GB. Repartir también los ficheros de cada año en su propio repositorio, igual que las portadas (N9.503)
136. **N9.103-3.13** · Decisión del usuario — ¿Enseñar una nota media propia en los discos con 3 medios o más? Está hecha y probada, pero no se enseña.
   - Se comprueba: Prueba de umbral.
   - Encontrado: Recomendación: sí, con el número de medios al lado.
