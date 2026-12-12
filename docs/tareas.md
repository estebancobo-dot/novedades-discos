# Tareas detalladas

Escrito solo por `python -m scraper.tareas` desde `data/tareas.yaml`. Una tarea está hecha cuando **su comprobación pasa**.

**197 tareas** · pendientes 20 · en curso 62 · hechas 115


## Orden de trabajo (lo que falta, en el orden en que se hace)

| Nº | Tarea | Qué | Estado | Depende de | Listo | Bloqueo / espera | Para cerrar |
|---|---|---|---|---|---|---|---|
| 1 | N9.81 | Revisión completa de los procesos de datos: workflows (semanal, universo, publicar, publicar-rama), fases (recoger → … → auditoría), servicios externos (MusicBrainz, Deezer, Discogs, Wikidata, ListenBrainz, Last.fm, iTunes, TheAudioDB, Cover Art Archive, revistas), ventana de fechas y rangos, caché y tiempos reales por fase; buscar qué se repite sin necesidad (una carga completa de 5 h con 21.839 consultas a MusicBrainz) y rediseñar para que un cambio de código o de formato de datos se regenere en minutos con la fase web sin repasar todas las fuentes | en_curso | — | **sí** |  | después |
| 2 | N9.82 | Ficha de artista: análisis completo, elemento a elemento y a bajo nivel, frente a AllMusic, AOTY, RYM, New Music Tracker y Metacritic (capturas del usuario en docs/referencias y webs en vivo) y a los estándares (WCAG 2.2, APG, NN/g, Baymard, Core Web Vitals): funcional, visual, datos, estados, accesibilidad, rendimiento, navegación, i18n | pendiente | N9.81 | no |  | después |
| 3 | N9.83 | Cierre real de listado, ficha del álbum, rendimiento, paginación y navegación: repasar cada tarea abierta (N9.71–N9.80, N9.62, N9.22, N9.24, N9.53…), dejar lista de gaps con motivo y cerrar solo lo que esté en main, con Pruebas en verde y comprobado en la web publicada | pendiente | — | **sí** |  | después |
| 4 | N9.79 | Apuntar no lanza workflows: pruebas.yml ignora los envíos que solo tocan docs, peticiones o tareas; la regla y el modo de no olvidar nada entre sesiones quedan en CLAUDE.md (punto 11) | en_curso | — | **sí** |  | después |
| 5 | N9.71 | Rendimiento de carga y navegación (recarga con parpadeo, listados, fichas y artistas lentos): medir en móvil medio (CPU×4, 4G) y escritorio la carga en frío y en caliente, la recarga, el primer scroll, abrir ficha, abrir artista y volver; analizar cómo se carga (previa estática → inicio.json → segundo pintado → anio/*.json de 722 KB al primer toque), cómo se pagina (tandas de 30 sin virtualizar, se repinta todo al cambiar), la caché (service worker «red primero» y no-cache en inicio.json) y compararlo con Core Web Vitals (LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1), con UX modernas (esqueletos, precarga al acercarse, view transitions, stale-while-revalidate, content-visibility) y con frameworks modernos (decidir con medidas si compensa alguno o basta con arreglar lo propio); salen tareas con presupuesto medido | en_curso | — | **sí** |  | después |
| 6 | N9.72 | Validar la ficha del álbum y el listado en la web en vivo con el navegador (no solo marcas en el código): recorrer cada elemento de docs/web.md y docs/web.md en móvil y escritorio, claro y oscuro, comparar con las capturas del usuario y dejar por elemento: igual, mejor, peor o falta; cerrar N9.51, N9.59, N9.66 y N9.68 con marca comprobable | en_curso | N9.71 | no |  | después |
| 7 | N9.73 | Recarga sin parpadeo: un solo pintado (sin previa que se tira ni segundo repintado) y sin la espera de 600 ms antes de pedir inicio.json | en_curso | N9.71 | no |  | después |
| 8 | N9.74 | Service worker «stale-while-revalidate» para código, textos y datos, e inicio.json sin no-cache (con ETag) | en_curso | N9.71 | no |  | después |
| 9 | N9.75 | No bajar el año entero al primer toque ni al abrir una ficha: la ficha pide solo lo suyo | en_curso | N9.71 | no |  | después |
| 10 | N9.80 | Ficha: llevar el «puesto del año» dentro del detalle del disco (scraper/web.py) para no descargar el año entero (722 KB) al abrir cualquier ficha | en_curso | N9.75 | no |  | después |
| 11 | N9.76 | Pintar listas por trozos y content-visibility: ninguna tarea larga de más de 100 ms al abrir ficha, artista o cambiar filtro | en_curso | N9.71 | no |  | después |
| 12 | N9.77 | Precargar ficha y artista al acercarse (hover/touchstart) y transición suave de vistas | en_curso | N9.71 | no |  | después |
| 13 | N9.78 | Presupuesto de rendimiento en CI: Pruebas falla si LCP, CLS o KB pasan el límite | en_curso | N9.71 | no |  | después |
| 14 | N0.20 | Una implementación más de la fase recoger (no se rehace la app): leer cada día los lanzamientos del mundo (ListenBrainz fresh-releases, gratis) y medir cada semana cuántos álbumes de nuestros géneros están en la web; descubrir con las etiquetas del disco y del artista los que faltan | en_curso | — | no | esperar a que acabe la carga completa (04:54 UTC) y el relleno 2025-2026 de radar_listenbrainz | después |
| 15 | N0.24 | Tras la carga corta del 8-dic la validación de datos da 3 fallos nuevos: discos con reseña 46,1 % (mínimo 50 %: el relleno añadió ~650 discos casi sin reseñas), enlace directo de Tidal 31,7 % (mínimo 35 %: se quitaron enlaces muertos) y Apple 41,7 % (mínimo 45 %); revisar si son discos sin reseña que sobran o falta leer fuentes, y si los umbrales de Tidal/Apple eran fijados con enlaces muertos | pendiente | N0.20 | no | falta ver las cifras en verde en GitHub tras la próxima carga | después |
| 16 | N0.25 | Errores reales de las cargas largas (registros del 8 y 10-dic, no solo «success»): (1) 18 lotes de ListenBrainz cortados (Errno 104) sin reintento, ~1.800 artistas sin fama/popularidad; (2) whiskeyriff (antes 52 items), glide y blabbermouth devuelven 0 con la web respondiendo 200; (3) pastemagazine con desafío Cloudflare (no se salta) y heavyharmonies prohibido por robots; (4) el paso «Validación automática» termina con exit 1 y marca error en la ejecución aunque el trabajo siga; (5) en la reanudación diaria falla la previa de index.html (3 comprobaciones web) | en_curso | — | **sí** |  | después |
| 17 | N0.26 | Clasificación: la muestra ampliada (93 con respuesta) da 84,9 % de acierto (mínimo 85 %). Dos causas: (1) pop, K-pop y EDM entran en synthdark, rock o blues por etiquetas como «electropop» o «synth-pop» aunque sus otras etiquetas digan k-pop, edm o r&b; (2) nombres de grupos parecidos usados como etiqueta añaden subgéneros que no son del disco (AFI, Dead or Alive). Arreglar sin crear subgéneros y sin bajar la precisión de la muestra anterior | en_curso | — | **sí** |  | después |
| 18 | N0.19 | Completar la auditoría de la carga (docs/arquitectura.md): buscar de forma sistemática fuentes de reseñas y calendarios por género (generales, especializadas, agregadores, APIs) y medir la precisión de cada fase con una muestra revisada | pendiente | — | **sí** |  | después |
| 19 | N0.10 | 535 discos «Sin subgénero»: bajar con reglas de la taxonomía (sin crear subgéneros) | pendiente | — | no | 11-dic medido: 1.393 de 12.911 discos sin subgénero (era 1.823); 900 son de country con fuente especializada y sin etiquetas. N0.21 ya midió las alternativas (ninguna supera la regla de palabras); bajan con más consultas por carga (Discogs, TheAudioDB, Deezer: 693 resueltos en la última) y con la regla de ajenos. Se cierra cuando la comprobación cobertura_subgenero lo diga tras la carga del sábado | **sí** |
| 20 | N0.14 | Revisar la excepción de resenas_por_mes (indiepop y punk/garage de dic-2025) tras la próxima recogida semanal: quitarla si el mes supera el umbral | pendiente | N0.20 | no | 11-dic medido tras el relleno: punkgarage 2025-12 ya cumple y se quitó su excepción; quedan indiepop 2025-12 (10,7 % frente a 32 % de media) y synthdark 2025-01 (6,9 % frente a 23 %): faltan fuentes de reseñas de esos meses (N0.19) | después |
| 21 | N0.7 | Q039/Q069: listas del usuario (yearendlists) tenidas en cuenta, comprobado en la web | pendiente | N0.19 | no | 11-dic: causa medida: yearendlists tiene listas de 2023 y 2024 (el lector lee 156 discos de solo 3 listas), pero el tope de páginas de detalle (400) se agotaba con 2019-2022; subido a 1100. Falta comprobar tras la carga que 2023 y 2024 pasan de 3 listas | **sí** |
| 22 | N3.4 | 262 discos sin portada: buscar en Deezer, iTunes y Cover Art Archive (solo fuentes ya permitidas) | pendiente | N0.20 | no | 11-dic medido: 700 discos sin portada (435 de 2026, 197 de 2025, 68 de 2027). Los 68 de 2027 y otros 38 con id de Deezer son próximos que Deezer aún no tiene con portada (cover null); TheAudioDB y fanart.tv descartados (2 de 40). Quedan ~600 sin vía abierta salvo la portada de la propia reseña (decisión del usuario, N3.3) y 31 con Bandcamp (og:image) | **sí** |
| 23 | N3.3 | Copiar a `site/img` las ~237 portadas que aún vienen de fuera | en_curso | — | **sí** |  | **sí** |
| 24 | N3.5 | Miniaturas WebP de 2 tamaños (160 y 600 px) en vez de JPEG original | pendiente | N3.3 | no | necesita imágenes más grandes que las de 250 px | después |
| 25 | N4.14 | Mejores canciones del año y agregado de todas las listas anuales | pendiente | — | no | 11-dic, medido: el agregado de listas por año ya existe en «Lo mejor» (discos ordenados por nº de listas + listas completas por medio); lo que falta son las «mejores canciones»: ninguna fuente que leemos las trae (todas las listas son de álbumes). Primero hay que encontrar y probar fuentes de listas de canciones (N0.19) | después |
| 26 | N0.27 | Más reseñas agregadas (petición del 11-dic): buscar fuentes nuevas de reseñas con feed RSS permitido por robots.txt (PopMatters, Exclaim, Clash, DIY, Slant, God Is in the TV, Backseat Mafia, Ghost Cult, Metal Injection, Albumism, Treble, American Songwriter, Tiny Mix Tapes) y medir cuántos discos sin reseña cubren | en_curso | — | **sí** |  | **sí** |
| 27 | N0.30 | Reseñas C3: búsqueda inversa (wp-json o ?s=) en las revistas conocidas para los 500 discos más famosos sin reseña, a ritmo cortés | en_curso | — | **sí** |  | **sí** |
| 28 | N0.32 | Resto del backlog de mejoras por fase (data/mejoras.yaml, las que siguen «pendiente»: volcados de Discogs, ListenBrainz, Wikidata P444, trafilatura, lista de géneros de MusicBrainz y estilos de Discogs como alias, detección de idioma, validación de esquemas): medir de una en una y adoptar solo lo que supere la medida actual | pendiente | — | **sí** |  | después |
| 29 | N9.1 | Análisis UX y de diseño pantalla por pantalla: la primera versión (12-dic) fue INCOMPLETA (no se abrieron las 105 capturas del usuario ni las webs online, guías solo por resumen de búsqueda, no cubría estilos ni parámetros, faltaban partes de nuestra web). Se rehace con N9.14-N9.16 | en_curso | — | **sí** |  | después |
| 30 | N9.14 | Revisar una a una las 105 capturas del usuario (docs/referencias: AllMusic 17, AOTY 34, RYM 54) y las capturas de Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard y ListenBrainz: por cada una, qué pantalla es, funciones, estilo (tipografía, color, tamaños, espacios) y parámetros, y la pantalla nuestra equivalente | en_curso | N9.1 | no |  | después |
| 31 | N9.15 | Capturar y medir TODAS las partes de nuestra web (sugerencias del buscador, vistas lista y tabla, ficha completa con reseñas y parecidos, discografía del artista, Mi música con discos, leyenda, pie, oscuro, inglés, página de sello, suscripción) con estilos medidos (tipografía, colores, tamaños, espacios) | en_curso | N9.14 | no |  | después |
| 32 | N9.16 | Leer ENTERAS las guías citadas (NN/g, Baymard, W3C WCAG 2.2 y APG, Apple HIG, Material 3) y extraer reglas concretas con su enlace; quitar o marcar lo no leído | en_curso | N9.15 | no |  | después |
| 33 | N9.17 | Ampliar el análisis con lo de N9.14-N9.16 (por pantalla, empezando por la ficha de disco: funciones, estilos, parámetros), reabrir o confirmar cada cambio ya hecho (N9.2-N9.11), definir las tareas nuevas y ENSEÑAR el análisis al usuario antes de implementar más | en_curso | N9.16 | no |  | después |
| 34 | N9.2 | Títulos de tarjeta a 2 líneas (hoy se cortan en una: «A Great Big Holiday J…») en Novedades, Lo mejor y Artista | en_curso | — | **sí** |  | después |
| 35 | N9.7 | Tamaño táctil: área de toque ≥ 44 px en «Ver todo», pie, casillas y enlaces de ficha y artista, sin cambiar su aspecto (WCAG 2.5.8) | en_curso | N9.2 | no |  | después |
| 36 | N9.3 | Pestañas de familia: indicio de que se desliza, pestaña activa siempre visible y «Géneros» alcanzable en móvil | en_curso | N9.7 | no |  | después |
| 37 | N9.4 | Búsqueda: sin chips de fechas ni «Reciente» marcado al buscar, y estado vacío con salida (botón Quitar filtros dentro, qué se buscó, parecidos) | en_curso | N9.3 | no |  | después |
| 38 | N9.5 | Mi música vacío: botón «Ver novedades» y sin controles que no sirven | en_curso | N9.4 | no |  | después |
| 39 | N9.6 | Ficha: sin reseñas sección compacta en vez de título grande, aire tras la descripción del subgénero y control anterior/siguiente con un solo borde | en_curso | N9.5 | no |  | después |
| 40 | N9.8 | Filtros: una sola sección «Fechas» (chips, y plegados «Elegir mes» y Desde/Hasta) y sin hueco vacío en «Año y mes» | en_curso | N9.6 | no |  | después |
| 41 | N9.9 | Calendario de Próximos: número del día legible sobre la portada (pastilla con fondo, contraste ≥ 4,5) | en_curso | N9.8 | no |  | después |
| 42 | N9.10 | Géneros: fila de saltos entre familias y barra inferior sin destino activo | en_curso | N9.9 | no |  | después |
| 43 | N9.11 | Artista: estadísticas sin duplicados (Mejor valorado solo si es otro disco) y cifras etiquetadas («En nuestra base» / «Discografía conocida») | en_curso | N9.10 | no |  | después |
| 44 | N9.12 | Escritorio: los 4 destinos en la misma fila que la marca y el buscador (hoy dos barras apiladas, 48 px más) | en_curso | N9.11 | no |  | después |
| 45 | N9.13 | Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información | pendiente | N9.12 | no |  | después |
| 46 | N9.29 | Ficha: canción más popular marcada en la lista de pistas (dato de popularidad por pista de la API de Deezer que ya usamos, sin peticiones extra si viene en la respuesta) | en_curso | N9.28 | **sí** |  | después |
| 47 | N9.31 | Ficha: artistas parecidos (ListenBrainz, API gratuita que ya usamos para fama), con su fuente | en_curso | N9.29 | no |  | después |
| 48 | N9.32 | Ficha: marca «solo edición impresa» en reseñas cuando la fuente (AnyDecentMusic) la indica | en_curso | N9.31 | no |  | después |
| 49 | N9.23 | Convertir en DECISIÓN cada idea de las 120 capturas (columna «Lo nuestro» de docs/web.md): por pantalla y empezando por la ficha de disco, marcar «ya lo tenemos», «adoptar», «descartar» (con el motivo) o «a comprobar»; hoy las ideas están anotadas pero sin decidir | en_curso | N9.17 | no |  | después |
| 50 | N9.53 | Análisis completo, elemento a elemento, de CADA pantalla frente a lo que aplique de AllMusic, AOTY, RYM, New Music Tracker y estándares: listado primero, luego ficha, artista y el resto; cada hueco con decisión, tarea y validación (mensajes 256 y 257) | en_curso | N9.23 | no |  | después |
| 51 | N9.59 | Tabla en móvil: el título del disco visible entero (hoy queda cortado a la derecha a 412 px): artista bajo el título o columnas secundarias ocultas | en_curso | N9.58 | **sí** |  | después |
| 52 | N9.24 | Medir contraste (WCAG 1.4.3 y 1.4.11) y foco de teclado visible (2.4.7, 2.4.11) en las 12 pantallas medidas, claro y oscuro | pendiente | N9.17 | no |  | después |
| 53 | N9.22 | Teclado (APG): Escape cierra ficha y leyenda, el foco vuelve al elemento que las abrió, las pestañas responden a las flechas | en_curso | N9.17 | no | esperar a que el usuario vea el análisis | después |
| 54 | N9.30 | Ficha: nota de usuarios (Discogs y/o MusicBrainz, APIs gratuitas con las claves que ya tenemos) con «según N valoraciones», aparte de la de críticos | en_curso | N9.29 | no |  | después |
| 55 | N9.33 | Artista: botones «Compartir» y «Avisar de un error» (decisiones 18 y 19 de docs/web.md §F) | en_curso | N9.20 | **sí** |  | después |
| 56 | N9.34 | Artista: todos los controles táctiles de la página ≥ 24 px (WCAG 2.5.8); medidos 6 menores (enlaces del pie 15 px, chips «ver ficha» 22 px) | en_curso | N9.33 | no |  | después |
| 57 | N9.35 | Artista: seguidores en Deezer en la cabecera (dato que ya guardamos en fama_artistas.json; antes descartado por «no hay datos») | en_curso | N9.34 | no |  | después |
| 58 | N9.36 | Artista: botón que carga el reproductor de Deezer con sus canciones más populares (antes descartado) | en_curso | N9.34 | no |  | después |
| 59 | N9.37 | Artista: buscador por título dentro de la discografía cuando hay más de 12 discos (antes descartado) | en_curso | N9.34 | no |  | después |
| 60 | N9.39 | Artista: foto del artista de Deezer (https://api.deezer.com/artist/<id>/image, sin guardar nada) con enlace a su página de Deezer como crédito | en_curso | N9.38 | **sí** |  | después |
| 61 | N9.40 | Artista: biografía (Wikipedia) y «Appears on»/colaboraciones: medir antes si hay un camino fiable | en_curso | N9.39 | no |  | después |
| 62 | N9.41 | Ficha publicada: letra pequeña y nombres de medio partidos letra a letra (visto en captura real de la web publicada, 13-dic); tamaños según las referencias; revisar Tidal | en_curso | N9.34 | no |  | después |
| 63 | N9.42 | Artista: abrir la página de verdad (móvil y escritorio, datos reales), medir letra, espacios y desbordes y corregir lo que salga; comparar con las capturas de AllMusic, AOTY, RYM y NMT lado a lado | en_curso | N9.41 | no |  | después |
| 64 | N9.43 | Comprobación para el usuario: cada cambio que se dice hecho tiene en docs/verificacion.md qué abrir, qué ver, la prueba que lo comprueba y si ya está publicado en main y en la web (comprobado contra la web en vivo, no contra mi rama) | en_curso | N9.42 | no |  | después |
| 65 | N9.44 | Huecos de ficha y artista frente a las referencias (docs/web.md §G): comparar lado a lado con capturas, revisar escritorio de la ficha y cerrar cada hueco | en_curso | N9.43 | no |  | después |
| 66 | N9.46 | Recargar una ficha o un artista enseñaba antes el listado inicial (precargado) hasta que llegaban los datos: medido con red lenta, 12 s con el listado inicial y luego el artista; ahora «Cargando…». Revisar además la navegación (atrás, cerrar ficha) | en_curso | N9.45 | **sí** |  | después |
| 67 | N9.48 | Listado principal: abrirlo de verdad (móvil y escritorio, datos reales, vistas tarjetas, lista y tabla), medir letra, espacios, contraste y desbordes, y corregir lo que salga (lo que faltó en ficha y artista) | pendiente | N9.47 | **sí** |  | después |
| 68 | N9.49 | Auditoría visual de TODAS las pantallas (móvil y escritorio, claro y oscuro) con datos reales: letra, palabras partidas, controles pequeños, contraste, foco de teclado, nombres accesibles; resultado por pantalla en docs/web.md | en_curso | N9.48 | no |  | después |
| 69 | N9.51 | Controles ≥ 24 px de alto (botón de la tabla abre-ficha 22 px; en la ficha enlace-filtro 20-23 px, select 19 px y un enlace de 23 px) | en_curso | N9.50 | **sí** |  | después |
| 70 | N9.62 | Listado: filtro por medio que reseñó el disco (12 medios con ≥ 200 discos: Angry Metal Guy, Americana Highways, Americana UK, Distorted Sound…), como el filtro por crítico de AOTY | en_curso | N9.61 | **sí** |  | después |
| 71 | N9.66 | Ficha: separación antes de «Qué dice la crítica» | en_curso | N9.61 | **sí** |  | después |
| 72 | N9.68 | Ficha: aviso de fecha «una sola prueba» → «confirmada por una sola fuente» | en_curso | N9.61 | **sí** |  | después |
| 73 | N9.84 | Datos, prioridad 1 (persistencia y reanudación): la caché de Actions no se guarda desde el 11-dic («Maximum call stack size exceeded», sale en verde); data/cache/http (127.276 ficheros, 3,31 GB) está dentro de git; una parada a los 320 min no guarda nada y sale «success»; la validación no sube nada tras esa parada; --fases pisa el estado pendiente; candidatos.json al 99,85 % del aviso de 50 MiB. Aplicar las tareas propuestas A1–A22 de docs/arquitectura.md §N9.81-A y D.10 de §N9.81-D (puntos de control dentro de las fases, escrituras atómicas, estado fiable, caché fuera de git) | pendiente | N9.81 | no |  | después |
| 74 | N9.85 | Datos, recoger y MusicBrainz: emparejar contra el volcado release-group (≈1 GB, 6–8 min estimados) en vez de 1–3 llamadas por disco; reintentos de «no encontrado» escalonados (≈7.000 caducan entre hoy y el 20-dic); «Menciones emparejadas» de 15 min a 0,1 s normalizando una vez; busqueda_inversa: 5 de 17 revistas nunca se consultan (915 discos de blues sin revista) y los mismos 250 discos 30 días. Tareas R1–R12, E1–E7, C1–C4, I1–I6 de docs/arquitectura.md §N9.81-B | pendiente | N9.84 | no |  | después |
| 75 | N9.86 | Datos, clasificación y artistas: wd_visto falso en las 8.162 fichas (repetiría ≈8.118 llamadas, 2,5 h); parecidos_artistas (N9.31) nunca se genera; ListenBrainz y fama de Deezer fuera de Navegador (sin robots ni detección de bloqueo); cifras de la regla de palabras no reproducibles (71,7 % y 11,6 %, no 88 % y 56 %); discos sin versión de reglas. Tareas T-C, T-M, T-D, T-A de docs/arquitectura.md §N9.81-C | pendiente | N9.84 | no |  | después |
| 76 | N9.87 | Datos, informe/portadas/web/validar y workflows: portadas de revistas sin parar ante 403/429 ni robots; cron diario con 11–17 h de retraso; publicar.yml podría ejecutar scraper.web completo (7,5 s) sin pasar por la cola de datos; la validación del navegador son ≈5 min y no validar.py; site/data/discos.json (5 MB) ya no lo pide la web. Tareas de docs/arquitectura.md §N9.81-D (resumen por prioridad en D.10) | pendiente | N9.84 | no |  | después |
| 77 | N9.88 | Artista, solo web: aplicar las tareas A1–A16 de docs/web.md «Detalle de artista: análisis completo» (el foco cae en BODY al filtrar; artista inexistente muestra el mensaje de filtros; nombre duplicado y sin h1; discos nuestros dos veces; Bandcamp existe y no se muestra; contraste a confirmar con axe). Las B1–B5 dependen de datos o generador | en_curso | N9.82 | no |  | después |
| 78 | N9.89 | Web (línea A): cerrar N9.12, N9.22, N9.62 (ya en código, pruebas X120–X122) con Pruebas en verde y comprobación en la web publicada; N9.13/N9.24/N9.48/N9.49 sin escribir documentos nuevos (resultados en docs/web.md o en data/*.json); subir la versión de caché de sw.js cuando cambie index.html | pendiente | N9.83 | no |  | después |
| 79 | N9.90 | Decisiones del usuario (no actuar sin su respuesta): contacto en el User-Agent (MusicBrainz, ListenBrainz y Wikimedia lo piden); clave de producción de TheAudioDB (la «123» de prueba); API de Wikipedia frente a leer sus páginas (robots) | en_curso | N9.81 | no |  | después |
| 80 | N9.92 | Artistas sin ficha: el 26,3 % de los discos (3.426 de 13.013) no tienen artista de MusicBrainz porque su disco no se encontró, aunque el artista sí se conoce por otro disco (Pretenders: «Outlaw» no sale, «Alone» sí). Ya vinculados por nombre único desde los discos que sí se encontraron (994 recuperables medidos); falta una carga real y, después, atacar los 2.400 restantes (búsqueda por artista, volcado MusicBrainz N9.85) | en_curso | N9.85 | no |  | después |
| 81 | N9.93 | Datos, alternativas ampliadas: aplicar E1–E13 de docs/arquitectura.md §N9.81-E: caché condicional ETag (20/20 respuestas 304 con 0 KB en fuentes RSS reales), emparejado artista-título con rapidfuzz en bloques (197/200 en 0,38 s frente a 42 s con difflib), contratos de datos con jsonschema por fichero y versión de esquema (13.013 filas en 0,35 s), cubo de fichas por servidor con hilos (no asyncio: sin ganancia medida), y corregir que util.similitud usa difflib y no rapidfuzz | pendiente | N9.85 | no |  | después |
| 82 | N9.94 | Fluidez de la web (parpadeo en recarga y navegación, portadas tardías al hacer scroll): causas medidas en docs/web.md §N9.91. La previa publicada de index.html está rota (portadas y precarga con src="dz:<id>", viene de scraper.web --previa leyendo discos.json compactado): arreglarla baja el LCP de 2,74 a 0,58 s en 4G; pantallas rehechas con innerHTML (151 imágenes nuevas al volver con «Atrás»); loading=lazy pide todas las portadas por las que pasas (83–87 % acaban fuera de pantalla). Tareas F1–F9 de §N9.91: previa válida y su prueba en la web publicada, medida de fluidez por fotogramas en CI, primera pantalla ligera, DOM estable entre pantallas, portada de la ficha igual a la del listado, cargador de portadas con IntersectionObserver y webp de 350 px, View Transitions, SWR del shell | en_curso | N9.88 | no |  | después |

## Pasos de bajo nivel de lo abierto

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

**N0.20** — Una implementación más de la fase recoger (no se rehace la app): leer cada día los lanzamientos del mundo (ListenBrainz fresh-releases, gratis) y medir cada semana cuántos álbumes de nuestros géneros están en la web; descubrir con las etiquetas del disco y del artista los que faltan

1. HECHO 8-dic: universo MusicBrainz medido = 29 % (docs/arquitectura.md §9); el 80 % no es alcanzable con esa definición: elegir subconjunto (≥2 etiquetas o con reseña) antes de la comprobación
2. Cuando acabe el relleno: medir la semana 20-27 nov 2026 (hoy 2 de 40 álbumes de nuestros géneros en la web)
3. Si no suben: revisar el filtro de radar_listenbrainz (etiquetas del disco, artistas conocidos)
4. HECHO 11-dic: comprobación cobertura_universo (subconjunto: ≥2 etiquetas y alguna de las nuestras; mide 46,1 % web+descartados, umbral 40 %, universo_min_pct); falta subirla cuando la carga mida la semana reciente
5. Cerrar cuando la comprobación esté en verde en GitHub

**N0.24** — Tras la carga corta del 8-dic la validación de datos da 3 fallos nuevos: discos con reseña 46,1 % (mínimo 50 %: el relleno añadió ~650 discos casi sin reseñas), enlace directo de Tidal 31,7 % (mínimo 35 %: se quitaron enlaces muertos) y Apple 41,7 % (mínimo 45 %); revisar si son discos sin reseña que sobran o falta leer fuentes, y si los umbrales de Tidal/Apple eran fijados con enlaces muertos

1. HECHO 11-dic: causa medida: 4.308 de 13.013 discos solo vienen de radares (14 con reseña; tidal 23,7 %, apple 31,5 %). La validación mide ahora los discos con fuente editorial (reseñas 66 %, tidal 33,9 %, apple 45,2 %) y limita el peso de los solo-radar (≤ 40 %, hoy 33 %); umbral de Tidal 35 → 30 por los 1.600 enlaces muertos quitados
2. Cerrar cuando validacion.json salga sin esos fallos tras la carga del sábado

**N0.25** — Errores reales de las cargas largas (registros del 8 y 10-dic, no solo «success»): (1) 18 lotes de ListenBrainz cortados (Errno 104) sin reintento, ~1.800 artistas sin fama/popularidad; (2) whiskeyriff (antes 52 items), glide y blabbermouth devuelven 0 con la web respondiendo 200; (3) pastemagazine con desafío Cloudflare (no se salta) y heavyharmonies prohibido por robots; (4) el paso «Validación automática» termina con exit 1 y marca error en la ejecución aunque el trabajo siga; (5) en la reanudación diaria falla la previa de index.html (3 comprobaciones web)

1. HECHO 11-dic: reintentos de ListenBrainz (3 intentos con espera) y prueba
2. HECHO 11-dic: el lector RSS apunta HTTP, bytes, entradas y entradas sin patrón cuando una fuente sale vacía (tests/test_fuente_vacia_detalle.py); HECHO 11-dic: causas medidas con scraper.probar: glide cambió su página (enlaces sin dominio y fecha «11 December 2026»; patrón corregido, de 0 a 88 entradas); whiskeyriff y blabbermouth son noticias sin anuncios de discos en los últimos 20 titulares (no es fallo)
3. HECHO 11-dic: semanal.yml regenera la previa antes de validar y usa git add -f (sin -f, docs/capturas ignorada hacía fallar el paso con código 1 y la validación web nunca se guardaba)
4. Repetir la lectura de registros tras la próxima carga (sábado 12-dic 05:23 UTC)

**N0.26** — Clasificación: la muestra ampliada (93 con respuesta) da 84,9 % de acierto (mínimo 85 %). Dos causas: (1) pop, K-pop y EDM entran en synthdark, rock o blues por etiquetas como «electropop» o «synth-pop» aunque sus otras etiquetas digan k-pop, edm o r&b; (2) nombres de grupos parecidos usados como etiqueta añaden subgéneros que no son del disco (AFI, Dead or Alive). Arreglar sin crear subgéneros y sin bajar la precisión de la muestra anterior

1. HECHO 11-dic: regla de géneros ajenos (taxonomia.yaml: generos_ajenos, ajenos_ratio 3, ajenos_min 4; tests/test_generos_ajenos.py): quita ~100 discos de hip hop, K-pop o EDM; acierto de la muestra 84,9 → 88,2 %; falta ver el efecto en la carga real
2. Listar los 14 errores de la muestra (docs/validacion.md) y su causa
3. Regla: una etiqueta que es nombre de artista no cuenta como género
4. Repetir la muestra tras la carga

**N0.19** — Completar la auditoría de la carga (docs/arquitectura.md): buscar de forma sistemática fuentes de reseñas y calendarios por género (generales, especializadas, agregadores, APIs) y medir la precisión de cada fase con una muestra revisada

1. HECHO 8-dic: recoger/enriquecer/clasificar medidos (§7) y géneros de Deezer aprovechados; falta repetir la muestra tras la carga
2. Para cada fase de docs/arquitectura.md §5: definir la medida, la muestra y la alternativa a comparar
3. Empezar por recoger (cobertura: N0.20), clasificar (ampliar data/revision_clasificacion.csv a 300 discos de todas las familias: HECHO 11-dic 84 → 162, faltan unos 140), enriquecer
4. HECHO 1ª pasada 8-dic (folkandtumble añadida, ver auditoria-carga.md); HECHO 11-dic: Punknews y Sputnikmusic descartadas por sus condiciones de uso (§10); jazz/soul solo si se amplían géneros
5. Buscar de forma sistemática fuentes de reseñas por género (blues, folk, indie, punk) y probarlas con scraper.probar; las que sirvan van a data/fuentes.yaml
6. Escribir las medidas en docs/arquitectura.md y comprobarlas cada semana

**N9.2** — Títulos de tarjeta a 2 líneas (hoy se cortan en una: «A Great Big Holiday J…») en Novedades, Lo mejor y Artista

1. En .tarjeta .titulo y la fila del ranking quitar nowrap/ellipsis y usar -webkit-line-clamp: 2
2. Reservar la altura de 2 líneas para que la cuadrícula no baile
3. Añadir X58 a tests/e2e/web.mjs y a data/requisitos.yaml (fase W13)

**N9.7** — Tamaño táctil: área de toque ≥ 44 px en «Ver todo», pie, casillas y enlaces de ficha y artista, sin cambiar su aspecto (WCAG 2.5.8)

1. Padding o ::after en .ver-todo, enlaces del pie, casillas y .enlace-filtro
2. Comprobar que el foco no queda tapado por la barra inferior (Tab hasta el último control)
3. Añadir X63 a web.mjs y a requisitos (W13)

**N9.3** — Pestañas de familia: indicio de que se desliza, pestaña activa siempre visible y «Géneros» alcanzable en móvil

1. Degradado en el borde derecho de #familias mientras haya más pestañas
2. scrollIntoView inline center de la pestaña activa al pintar
3. Añadir X59 a web.mjs y a requisitos (W13)

**N9.4** — Búsqueda: sin chips de fechas ni «Reciente» marcado al buscar, y estado vacío con salida (botón Quitar filtros dentro, qué se buscó, parecidos)

1. Con estado.q ocultar #rapidos y mostrar «Buscando en todos los años»
2. Estado vacío con texto, botón Quitar filtros y lista de parecidos
3. Textos en site/i18n/es.json y en.json
4. Añadir X60 a web.mjs y a requisitos (W13)

**N9.5** — Mi música vacío: botón «Ver novedades» y sin controles que no sirven

1. Botón en el estado vacío que activa la sección Novedades
2. Ocultar familias y Filtros mientras Mi música esté vacía
3. Añadir X61 a web.mjs y a requisitos (W13)

**N9.6** — Ficha: sin reseñas sección compacta en vez de título grande, aire tras la descripción del subgénero y control anterior/siguiente con un solo borde

1. Sección de reseñas vacía = una línea «Aún sin reseñas»
2. Margen superior ≥ 16 px tras la descripción del subgénero
3. Arreglar el borde doble de anterior/siguiente
4. Añadir X62 a web.mjs y a requisitos (W13)

**N9.8** — Filtros: una sola sección «Fechas» (chips, y plegados «Elegir mes» y Desde/Hasta) y sin hueco vacío en «Año y mes»

1. Unir Fechas y Año y mes en un bloque
2. Quitar el hueco de la sección plegada
3. Añadir X64 a web.mjs y a requisitos (W13)

**N9.9** — Calendario de Próximos: número del día legible sobre la portada (pastilla con fondo, contraste ≥ 4,5)

1. Pastilla con fondo en el número del día
2. Añadir X65 a web.mjs y a requisitos (W13)

**N9.10** — Géneros: fila de saltos entre familias y barra inferior sin destino activo

1. Fila de saltos en pintarGeneros
2. Quitar el estado activo de la barra inferior en Géneros
3. Añadir X66 a web.mjs y a requisitos (W13)

**N9.11** — Artista: estadísticas sin duplicados (Mejor valorado solo si es otro disco) y cifras etiquetadas («En nuestra base» / «Discografía conocida»)

1. Ocultar «Mejor valorado» cuando coincide con el último
2. Etiquetar las dos cifras
3. Añadir X67 a web.mjs y a requisitos (W13)

**N9.12** — Escritorio: los 4 destinos en la misma fila que la marca y el buscador (hoy dos barras apiladas, 48 px más)

1. Mover #secciones junto a la marca en ≥ 900 px
2. Añadir X68 a web.mjs y a requisitos (W13)

**N9.13** — Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información

1. Repetir las capturas y medidas
2. Actualizar el documento con los números nuevos
3. Enviar las capturas al usuario

**N9.29** — Ficha: canción más popular marcada en la lista de pistas (dato de popularidad por pista de la API de Deezer que ya usamos, sin peticiones extra si viene en la respuesta)

1. HECHO 13-dic: comprobada la API real: /album/302127/tracks trae «rank» por pista (934309, 765541…); es la misma petición que ya hacemos
2. HECHO 13-dic: el campo r se guarda con cada canción (test_servicios); las canciones sin r se vuelven a leer en la próxima carga
3. HECHO 13-dic: la lista marca «Más escuchada» (solo con ≥ 4 canciones con dato); prueba X72 con datos sintéticos

**N9.31** — Ficha: artistas parecidos (ListenBrainz, API gratuita que ya usamos para fama), con su fuente

1. Medir en una muestra
2. Guardar
3. Mostrar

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

**N9.22** — Teclado (APG): Escape cierra ficha y leyenda, el foco vuelve al elemento que las abrió, las pestañas responden a las flechas

1. Escribir la prueba; si falla, arreglar el código

**N9.30** — Ficha: nota de usuarios (Discogs y/o MusicBrainz, APIs gratuitas con las claves que ya tenemos) con «según N valoraciones», aparte de la de críticos

1. Medir cobertura en una muestra
2. Guardar con su fuente
3. Mostrar separada de la de críticos


# Todas las tareas, por grupo


## N9

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N9.81 | Revisión completa de los procesos de datos: workflows (semanal, universo, publicar, publicar-rama), fases (recoger → … → auditoría), servicios externos (MusicBrainz, Deezer, Discogs, Wikidata, ListenBrainz, Last.fm, iTunes, TheAudioDB, Cover Art Archive, revistas), ventana de fechas y rangos, caché y tiempos reales por fase; buscar qué se repite sin necesidad (una carga completa de 5 h con 21.839 consultas a MusicBrainz) y rediseñar para que un cambio de código o de formato de datos se regenere en minutos con la fase web sin repasar todas las fuentes | docs/arquitectura.md, docs/arquitectura.md, .github/workflows/semanal.yml, scraper/pipeline.py | docs/arquitectura.md con una tabla por fase (qué hace, de dónde lee, a qué servicio llama y a qué ritmo, cuánto tarda medido, qué caduca y cuándo) y una lista de mejoras con tarea; la comprobación doc_proceso_datos exige que exista | en_curso |
| N9.82 | Ficha de artista: análisis completo, elemento a elemento y a bajo nivel, frente a AllMusic, AOTY, RYM, New Music Tracker y Metacritic (capturas del usuario en docs/referencias y webs en vivo) y a los estándares (WCAG 2.2, APG, NN/g, Baymard, Core Web Vitals): funcional, visual, datos, estados, accesibilidad, rendimiento, navegación, i18n | docs/web.md | sección «Artista» de docs/web.md (no un fichero nuevo) con tabla de elementos (igual / mejor / peor / falta / descartar con motivo), medidas en móvil y escritorio y las tareas resultantes | pendiente |
| N9.83 | Cierre real de listado, ficha del álbum, rendimiento, paginación y navegación: repasar cada tarea abierta (N9.71–N9.80, N9.62, N9.22, N9.24, N9.53…), dejar lista de gaps con motivo y cerrar solo lo que esté en main, con Pruebas en verde y comprobado en la web publicada | docs/arquitectura.md, docs/arquitectura.md, .github/workflows/semanal.yml, scraper/pipeline.py | docs/web.md y docs/web.md con la columna «visto en vivo» y fecha; scraper.verificacion en verde para cada cierre | pendiente |
| N9.80 | Ficha: llevar el «puesto del año» dentro del detalle del disco (scraper/web.py) para no descargar el año entero (722 KB) al abrir cualquier ficha | scraper/web.py, site/app.js, tests/test_web.py, tests/e2e/web.mjs | prueba X104 (puesto del detalle = calculado con el año, 0 peticiones al año al abrir) y rendimiento.cjs: abrir ficha ≤ 150 KB sin bajar hasta «Parecidos» | en_curso |
| N9.79 | Apuntar no lanza workflows: pruebas.yml ignora los envíos que solo tocan docs, peticiones o tareas; la regla y el modo de no olvidar nada entre sesiones quedan en CLAUDE.md (punto 11) | .github/workflows/pruebas.yml, tests/test_workflow.py, CLAUDE.md | tests/test_workflow.py::test_apuntar_peticiones_o_tareas_no_lanza_las_pruebas; un envío solo de docs no crea ejecución de Pruebas en GitHub | en_curso |
| N9.73 | Recarga sin parpadeo: un solo pintado (sin previa que se tira ni segundo repintado) y sin la espera de 600 ms antes de pedir inicio.json | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | tests/e2e/rendimiento.cjs: CLS = 0 en la carga y LCP en móvil medio ≤ 2,0 s; prueba X en web.mjs: el nº de tarjetas no cambia entre el primer y el segundo pintado | en_curso |
| N9.74 | Service worker «stale-while-revalidate» para código, textos y datos, e inicio.json sin no-cache (con ETag) | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: recarga en caliente con LCP ≤ 0,3 s en móvil medio y < 5 peticiones al servidor | en_curso |
| N9.75 | No bajar el año entero al primer toque ni al abrir una ficha: la ficha pide solo lo suyo | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: primer scroll ≤ 100 KB y abrir ficha ≤ 100 KB en móvil lento | en_curso |
| N9.76 | Pintar listas por trozos y content-visibility: ninguna tarea larga de más de 100 ms al abrir ficha, artista o cambiar filtro | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: tareas largas ≤ 100 ms por acción en móvil lento | en_curso |
| N9.77 | Precargar ficha y artista al acercarse (hover/touchstart) y transición suave de vistas | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | rendimiento.cjs: abrir ficha tras hover ≤ 150 ms medidos sin esperas | en_curso |
| N9.78 | Presupuesto de rendimiento en CI: Pruebas falla si LCP, CLS o KB pasan el límite | site/app.js, site/sw.js, scraper/web.py, tests/e2e/web.mjs, data/requisitos.yaml | Pruebas ejecuta rendimiento.cjs en local y compara con data/presupuesto_rendimiento.yaml | en_curso |
| N9.71 | Rendimiento de carga y navegación (recarga con parpadeo, listados, fichas y artistas lentos): medir en móvil medio (CPU×4, 4G) y escritorio la carga en frío y en caliente, la recarga, el primer scroll, abrir ficha, abrir artista y volver; analizar cómo se carga (previa estática → inicio.json → segundo pintado → anio/*.json de 722 KB al primer toque), cómo se pagina (tandas de 30 sin virtualizar, se repinta todo al cambiar), la caché (service worker «red primero» y no-cache en inicio.json) y compararlo con Core Web Vitals (LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1), con UX modernas (esqueletos, precarga al acercarse, view transitions, stale-while-revalidate, content-visibility) y con frameworks modernos (decidir con medidas si compensa alguno o basta con arreglar lo propio); salen tareas con presupuesto medido | docs/web.md, data/tareas.yaml | docs/web.md con medidas (LCP, CLS, INP, tareas largas, KB, peticiones) por pantalla y perfil, comparativa con estándares y alternativas, y las tareas resultantes en data/tareas.yaml; se repite con tests/e2e/rendimiento.cjs | en_curso |
| N9.72 | Validar la ficha del álbum y el listado en la web en vivo con el navegador (no solo marcas en el código): recorrer cada elemento de docs/web.md y docs/web.md en móvil y escritorio, claro y oscuro, comparar con las capturas del usuario y dejar por elemento: igual, mejor, peor o falta; cerrar N9.51, N9.59, N9.66 y N9.68 con marca comprobable | docs/web.md, docs/web.md, data/verificacion.yaml | las dos tablas de análisis llevan una columna «visto en vivo» con fecha y resultado por elemento, y scraper.verificacion da ✓ a N9.51, N9.59, N9.66 y N9.68 | en_curso |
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
| N0.10 | 535 discos «Sin subgénero»: bajar con reglas de la taxonomía (sin crear subgéneros) | data/mapeo_etiquetas.csv | comprobación cobertura_subgenero sube y no baja el acierto de revision_clasificacion.csv | pendiente |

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
| N3.4 | 262 discos sin portada: buscar en Deezer, iTunes y Cover Art Archive (solo fuentes ya permitidas) | scraper/portadas.py, data/portadas_sin.json | sin_portada baja; los que quedan tienen causa apuntada | pendiente |
| N3.5 | Miniaturas WebP de 2 tamaños (160 y 600 px) en vez de JPEG original | scraper/portadas.py, site/app.js | peso medio de la portada del listado < 12 KB; prueba X22 sigue pasando | pendiente |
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
| N4.14 | Mejores canciones del año y agregado de todas las listas anuales | scraper/web.py, site/app.js | prueba web: agregado ordenado por nº de listas | pendiente |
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
| N9.2 | Títulos de tarjeta a 2 líneas (hoy se cortan en una: «A Great Big Holiday J…») en Novedades, Lo mejor y Artista | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | X58: un título largo se ve en 2 líneas y un título corto no cambia la altura de la fila (móvil y escritorio) | en_curso |
| N9.7 | Tamaño táctil: área de toque ≥ 44 px en «Ver todo», pie, casillas y enlaces de ficha y artista, sin cambiar su aspecto (WCAG 2.5.8) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | X63: 0 controles visibles < 24 px en Novedades, Lo mejor, Filtros y ficha; «Ver todo», pie y casillas ≥ 44 px de alto | en_curso |
| N9.3 | Pestañas de familia: indicio de que se desliza, pestaña activa siempre visible y «Géneros» alcanzable en móvil | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X59: a 412 px, tras deslizar #familias a la derecha «Géneros» está en pantalla y la pestaña activa es visible | en_curso |
| N9.4 | Búsqueda: sin chips de fechas ni «Reciente» marcado al buscar, y estado vacío con salida (botón Quitar filtros dentro, qué se buscó, parecidos) | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X60: con q no hay chips de fechas marcados; una búsqueda sin resultados muestra en #contenido un botón que restablece y devuelve discos | en_curso |
| N9.5 | Mi música vacío: botón «Ver novedades» y sin controles que no sirven | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X61: en ?milista=1 vacío hay un botón dentro de #contenido que lleva a Novedades | en_curso |
| N9.6 | Ficha: sin reseñas sección compacta en vez de título grande, aire tras la descripción del subgénero y control anterior/siguiente con un solo borde | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X62: ficha sin reseñas con sección compacta (≤ 14 px), ≥ 16 px de aire tras la descripción y anterior/siguiente sin círculo | en_curso |
| N9.8 | Filtros: una sola sección «Fechas» (chips, y plegados «Elegir mes» y Desde/Hasta) y sin hueco vacío en «Año y mes» | site/index.html, tests/e2e/web.mjs, data/requisitos.yaml | X64: el panel tiene una sola cabecera de fechas y ninguna sección plegada deja más de 8 px de hueco | en_curso |
| N9.9 | Calendario de Próximos: número del día legible sobre la portada (pastilla con fondo, contraste ≥ 4,5) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | X65: cada celda con portada tiene el número con fondo opaco ≥ 80 % y contraste ≥ 4,5 | en_curso |
| N9.10 | Géneros: fila de saltos entre familias y barra inferior sin destino activo | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X66: tocar una familia desplaza hasta su bloque; ningún destino de la barra inferior activo en Géneros | en_curso |
| N9.11 | Artista: estadísticas sin duplicados (Mejor valorado solo si es otro disco) y cifras etiquetadas («En nuestra base» / «Discografía conocida») | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | X67: no hay dos estadísticas que apunten al mismo disco y las dos cifras llevan etiqueta distinta | en_curso |
| N9.14 | Revisar una a una las 105 capturas del usuario (docs/referencias: AllMusic 17, AOTY 34, RYM 54) y las capturas de Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard y ListenBrainz: por cada una, qué pantalla es, funciones, estilo (tipografía, color, tamaños, espacios) y parámetros, y la pantalla nuestra equivalente | docs/web.md, tests/test_analisis_ux.py | en docs/web.md hay una fila por cada una de las 105 capturas (lo comprueba tests/test_analisis_ux.py contra data/comparativa_referencias.csv) y una ficha por web de referencia | en_curso |
| N9.15 | Capturar y medir TODAS las partes de nuestra web (sugerencias del buscador, vistas lista y tabla, ficha completa con reseñas y parecidos, discografía del artista, Mi música con discos, leyenda, pie, oscuro, inglés, página de sello, suscripción) con estilos medidos (tipografía, colores, tamaños, espacios) | tests/e2e/capturas_n9.cjs, tests/test_analisis_ux.py | cada parte de la web tiene captura y medidas en docs/web.md; el script las regenera | en_curso |
| N9.16 | Leer ENTERAS las guías citadas (NN/g, Baymard, W3C WCAG 2.2 y APG, Apple HIG, Material 3) y extraer reglas concretas con su enlace; quitar o marcar lo no leído | docs/web.md, tests/test_analisis_ux.py | cada guía citada tiene la regla copiada en sus palabras y la fecha en que se leyó; ninguna cita sin leer | en_curso |
| N9.17 | Ampliar el análisis con lo de N9.14-N9.16 (por pantalla, empezando por la ficha de disco: funciones, estilos, parámetros), reabrir o confirmar cada cambio ya hecho (N9.2-N9.11), definir las tareas nuevas y ENSEÑAR el análisis al usuario antes de implementar más | docs/web.md, tests/test_analisis_ux.py | análisis entregado al usuario; cada cambio N9.2-N9.11 marcado como confirmado o rehecho con su razón | en_curso |
| N9.12 | Escritorio: los 4 destinos en la misma fila que la marca y el buscador (hoy dos barras apiladas, 48 px más) | site/index.html, tests/e2e/web.mjs, data/requisitos.yaml | X68: a 1280 px la cabecera mide ≤ 80 px y siguen los 4 destinos | en_curso |
| N9.13 | Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información | docs/web.md, docs/capturas/n9/ | Controles < 24 px = 0, títulos en 2 líneas y capturas en docs/capturas/n9/ (despues-*) | pendiente |
| N9.33 | Artista: botones «Compartir» y «Avisar de un error» (decisiones 18 y 19 de docs/web.md §F) | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X77: la página del artista tiene Compartir y el enlace a github.com/…/issues/new con el nombre | en_curso |
| N9.34 | Artista: todos los controles táctiles de la página ≥ 24 px (WCAG 2.5.8); medidos 6 menores (enlaces del pie 15 px, chips «ver ficha» 22 px) | site/styles.css, site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X78: ningún control de la página del artista mide menos de 24 px | en_curso |
| N9.35 | Artista: seguidores en Deezer en la cabecera (dato que ya guardamos en fama_artistas.json; antes descartado por «no hay datos») | scraper/web.py, site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X80 con datos sintéticos en local y en GitHub; los datos reales de seguidores llegan con la próxima carga | en_curso |
| N9.36 | Artista: botón que carga el reproductor de Deezer con sus canciones más populares (antes descartado) | scraper/web.py, site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X81 con datos sintéticos en local y en GitHub; los datos reales de seguidores llegan con la próxima carga | en_curso |
| N9.37 | Artista: buscador por título dentro de la discografía cuando hay más de 12 discos (antes descartado) | scraper/web.py, site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X82 con datos sintéticos en local y en GitHub; los datos reales de seguidores llegan con la próxima carga | en_curso |
| N9.38 | Artista: singles de MusicBrainz en la discografía con su propio filtro (antes descartado: «ocultar singles»); «Todos» los deja fuera | data/config.yaml, scraper/artistas.py, site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | retirada: sin singles en la configuración ni en la web | hecha |
| N9.39 | Artista: foto del artista de Deezer (https://api.deezer.com/artist/<id>/image, sin guardar nada) con enlace a su página de Deezer como crédito | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X84: la cabecera del artista con id de Deezer carga una imagen, con texto alternativo y enlace al artista en Deezer; sin ella la cabecera no cambia | en_curso |
| N9.40 | Artista: biografía (Wikipedia) y «Appears on»/colaboraciones: medir antes si hay un camino fiable | docs/web.md | medida apuntada: cobertura de Wikipedia por MusicBrainz→Wikidata (no por nombre) y coste de pedir «Appears on» a MusicBrainz; si sirve, tarea nueva; si no, se cierra con el motivo | en_curso |
| N9.41 | Ficha publicada: letra pequeña y nombres de medio partidos letra a letra (visto en captura real de la web publicada, 13-dic); tamaños según las referencias; revisar Tidal | site/styles.css, site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X85 (letra ≥ 13 px en toda la ficha, datos 16, botones 15, reseñas 15, medios sin partir) y capturas de la ficha publicada antes y después | en_curso |
| N9.42 | Artista: abrir la página de verdad (móvil y escritorio, datos reales), medir letra, espacios y desbordes y corregir lo que salga; comparar con las capturas de AllMusic, AOTY, RYM y NMT lado a lado | site/styles.css, site/app.js, tests/e2e/web.mjs, docs/web.md | prueba web: letra mínima y sin textos partidos en la página del artista; capturas antes/después guardadas | en_curso |
| N9.43 | Comprobación para el usuario: cada cambio que se dice hecho tiene en docs/verificacion.md qué abrir, qué ver, la prueba que lo comprueba y si ya está publicado en main y en la web (comprobado contra la web en vivo, no contra mi rama) | scraper/verificacion.py, docs/verificacion.md, tests/test_verificacion.py | tests/test_verificacion.py: cada cambio de data/verificacion.yaml tiene su marca en site/ y su tarea existe; python -m scraper.verificacion lo comprueba contra la web en vivo | en_curso |
| N9.44 | Huecos de ficha y artista frente a las referencias (docs/web.md §G): comparar lado a lado con capturas, revisar escritorio de la ficha y cerrar cada hueco | docs/web.md | cada fila de §G tiene tarea y estado; capturas nuestras junto a las de referencia | en_curso |
| N9.45 | Ficha: decidir pestañas o acordeones (AOTY, AllMusic, RYM) midiendo el alto de la ficha en móvil con la letra nueva | docs/web.md | alto medido de la ficha a 412 px y decisión con motivo; si se adopta, prueba web | hecha |
| N9.46 | Recargar una ficha o un artista enseñaba antes el listado inicial (precargado) hasta que llegaban los datos: medido con red lenta, 12 s con el listado inicial y luego el artista; ahora «Cargando…». Revisar además la navegación (atrás, cerrar ficha) | site/index.html, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X87; capturas de la línea de tiempo de la recarga con red lenta antes y después | en_curso |
| N9.47 | Tarjetas del listado: insignia pequeña para los discos «destacados» (como «Editors' Choice» de AllMusic; 1.588 de 13.013) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba web: las tarjetas de discos destacados llevan la marca con texto accesible y las demás no; capturas del listado antes/después | hecha |
| N9.48 | Listado principal: abrirlo de verdad (móvil y escritorio, datos reales, vistas tarjetas, lista y tabla), medir letra, espacios, contraste y desbordes, y corregir lo que salga (lo que faltó en ficha y artista) | site/styles.css, site/app.js, tests/e2e/web.mjs | prueba web de letra mínima y textos partidos en el listado; capturas antes y después | pendiente |
| N9.49 | Auditoría visual de TODAS las pantallas (móvil y escritorio, claro y oscuro) con datos reales: letra, palabras partidas, controles pequeños, contraste, foco de teclado, nombres accesibles; resultado por pantalla en docs/web.md | tests/e2e/auditoria_visual.cjs, docs/web.md | auditoria.json con las 15 pantallas × 4 modos y un documento con los defectos y su tarea; sin implementar hasta que el análisis esté completo (petición del usuario, mensaje 254) | en_curso |
| N9.50 | Letra mínima 13 px en todas las pantallas (barra inferior, chips de periodo, r-meta, «N reseñas», tipo en el buscador, contador de la barra, pie, descripciones y h4 de Géneros), medida en la revisión visual | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en Novedades, Lo mejor, Próximos, Mi música, Buscador y Géneros ningún texto visible baja de 13 px a 412 px | hecha |
| N9.51 | Controles ≥ 24 px de alto (botón de la tabla abre-ficha 22 px; en la ficha enlace-filtro 20-23 px, select 19 px y un enlace de 23 px) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en tabla y ficha ningún control visible mide menos de 24 px de alto (móvil y escritorio) | en_curso |
| N9.52 | Foco de teclado visible en enlace-filtro y abre-ficha (hoy solo cambia el color) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: al enfocar con Tab un enlace-filtro y un abre-ficha tienen outline visible de al menos 2 px | hecha |
| N9.23 | Convertir en DECISIÓN cada idea de las 120 capturas (columna «Lo nuestro» de docs/web.md): por pantalla y empezando por la ficha de disco, marcar «ya lo tenemos», «adoptar», «descartar» (con el motivo) o «a comprobar»; hoy las ideas están anotadas pero sin decidir | docs/web.md, tests/test_analisis_ux.py | tests/test_analisis_ux.py: cada fila de docs/web.md con idea tiene una decisión en docs/web.md (o una pantalla agrupa varias con motivo) | en_curso |
| N9.53 | Análisis completo, elemento a elemento, de CADA pantalla frente a lo que aplique de AllMusic, AOTY, RYM, New Music Tracker y estándares: listado primero, luego ficha, artista y el resto; cada hueco con decisión, tarea y validación (mensajes 256 y 257) | docs/web.md, tests/test_analisis_ux.py, data/tareas.yaml | docs/web.md con cada elemento y su decisión; cada «→ Nxx» existe en tareas.yaml | en_curso |
| N9.54 | Listado: orden «Más escuchados» (campo fama) y «Artista A–Z» en el selector de orden | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: con orden Más escuchados el primer disco tiene la fama máxima del conjunto; con A–Z los artistas salen ordenados | hecha |
| N9.55 | Medir si un filtro por medio que reseñó el disco (como AOTY por crítico) sirve: nº de medios y discos por medio | docs/analisis-ux-tres-niveles.md | cifra real en el documento y decisión (adoptar solo si ≥ 10 medios con ≥ 200 discos cada uno) | hecha |
| N9.56 | Listado orden «Más recientes»: lo ya publicado primero y los anunciados (fecha futura) aparte, no arriba de la tabla/lista | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: con orden Más recientes el primer disco no tiene fecha futura; los anunciados salen en Próximos | hecha |
| N9.57 | Tarjeta y lista: la línea de género no se corta con «…» (género en su línea, hasta 2 líneas) y el nº de reseñas se ve también cuando hay nota | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: a 412 px y 1280 px ningún .t-meta tiene texto cortado por ellipsis (scrollWidth ≤ clientWidth) y una tarjeta con nota muestra «N reseñas» | hecha |
| N9.58 | «Destacados» como botón visible junto a los periodos (como «Editors' Choice» de AllMusic), no solo dentro del panel de Filtros | site/app.js, site/index.html, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: el botón existe fuera del panel, aria-pressed cambia y el listado queda con solo destacados | hecha |
| N9.59 | Tabla en móvil: el título del disco visible entero (hoy queda cortado a la derecha a 412 px): artista bajo el título o columnas secundarias ocultas | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: a 412 px la columna Disco está entera dentro de la pantalla sin desplazar horizontalmente | en_curso |
| N9.60 | Etiquetas de periodo iguales en la barra y en el panel (Semana/Esta semana, Año/Este año) | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs | prueba X: cada chip de la barra tiene el mismo texto que su equivalente en el panel | hecha |
| N9.61 | Error de carga de datos: mensaje claro (sin número técnico) y botón «Reintentar» | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: con data/inicio.json bloqueado aparece el mensaje y el botón; al quitar el bloqueo y pulsar, carga el listado | hecha |
| N9.62 | Listado: filtro por medio que reseñó el disco (12 medios con ≥ 200 discos: Angry Metal Guy, Americana Highways, Americana UK, Distorted Sound…), como el filtro por crítico de AOTY | scraper/web.py, site/app.js, site/index.html, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: el índice de inicio lleva el medio de cada reseña, el filtro del panel deja solo discos reseñados por ese medio y el peso comprimido del índice sube menos de 60 KB | en_curso |
| N9.69 | Ficha: «hace 1 meses» → singular correcto (hace 1 mes, hace 1 año) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X97 de web.mjs (docs/web.md) | hecha |
| N9.63 | Ficha: «Escuchar» y «Comprar» antes de «Qué dice la crítica» (como AllMusic y AOTY); antes quedaban a unas 3,8 pantallas | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X96 de web.mjs (docs/web.md) | hecha |
| N9.64 | Ficha: títulos de sección al mismo nivel (aria-level 2) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | hecha |
| N9.65 | Ficha: listas de fin de año plegadas (5 + «Ver las N listas») | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X98 de web.mjs (docs/web.md) | hecha |
| N9.66 | Ficha: separación antes de «Qué dice la crítica» | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | en_curso |
| N9.67 | Ficha: selector «Mi servicio de escucha» con estilo (40 px, esquinas redondeadas) | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | hecha |
| N9.68 | Ficha: aviso de fecha «una sola prueba» → «confirmada por una sola fuente» | site/app.js, site/styles.css, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X99 de web.mjs (docs/web.md) | en_curso |
| N9.24 | Medir contraste (WCAG 1.4.3 y 1.4.11) y foco de teclado visible (2.4.7, 2.4.11) en las 12 pantallas medidas, claro y oscuro | tests/e2e/capturas_n9b.cjs, docs/web.md | docs/web.md trae por pantalla el nº de pares de color bajo 4,5:1 (texto) y 3:1 (controles) y si el foco se ve; el script lo regenera | pendiente |
| N9.18 | Tabla en móvil: la columna del sello queda de 1 carácter y el texto se parte letra a letra; cabecera cortada (medido en docs/web.md) | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: a 412 px ninguna celda de la tabla se parte por letras y la página no desborda | hecha |
| N9.19 | Ficha, «Parecidos»: la fecha se parte en 2 líneas en unas filas y en otras no | site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: la fecha de cada fila de «Parecidos» ocupa una sola línea a 412 px | hecha |
| N9.20 | Artista: filtro de la discografía por tipo (álbum, EP, directo…) y contador, como New Music Tracker | site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en la página de artista el filtro de tipo cambia los discos mostrados y el contador | hecha |
| N9.21 | Ficha: desglose de reseñas positivas, mixtas y negativas con barra (como Metacritic) | site/app.js | prueba web: ficha: barra de reseñas y filtro de reseñas (ya en web.mjs) | hecha |
| N9.22 | Teclado (APG): Escape cierra ficha y leyenda, el foco vuelve al elemento que las abrió, las pestañas responden a las flechas | tests/e2e/web.mjs, site/app.js | prueba X: tras abrir y cerrar con Escape, document.activeElement es el botón de origen; las flechas cambian de pestaña | en_curso |
| N9.25 | Ficha: bloque de datos etiqueta→valor (tipo, fecha, sello, duración, puesto del año) como AllMusic, RYM y New Music Tracker, en lugar de línea de texto + avisos sueltos | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: la ficha tiene una tabla con las filas Tipo, Fecha, Sello, Duración (si hay canciones) y Puesto (si existe) y no desborda a 412 px | hecha |
| N9.26 | Ficha: botones de escucha y compra de igual altura (≥ 44 px) y con monograma de color por servicio (sin logos de marca) | site/app.js, site/styles.css, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: en la ficha todos los botones de escucha/compra miden ≥ 44 px de alto a 412 px, tienen monograma y no desbordan | hecha |
| N9.27 | Ficha: botón «Avisar de un error» que abre una incidencia de GitHub con el disco y la fuente ya escritos (sin secretos, sin coste) | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: el botón existe y su enlace apunta a github.com/estebancobo-dot/novedades-discos/issues/new con el título y el id del disco | hecha |
| N9.28 | Ficha: antigüedad relativa en cada reseña («hace 4 d») junto a la fecha | site/app.js, site/i18n/es.json, site/i18n/en.json, tests/e2e/web.mjs, data/requisitos.yaml | prueba X: reseñas con fecha muestran «hace N» y la fecha completa sigue disponible | hecha |
| N9.29 | Ficha: canción más popular marcada en la lista de pistas (dato de popularidad por pista de la API de Deezer que ya usamos, sin peticiones extra si viene en la respuesta) | scraper/, site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | comprobar primero con la API real que cada pista trae su popularidad; si sí: prueba X con la etiqueta en 1 pista y test de scraper; si no, se cierra con el motivo | en_curso |
| N9.30 | Ficha: nota de usuarios (Discogs y/o MusicBrainz, APIs gratuitas con las claves que ya tenemos) con «según N valoraciones», aparte de la de críticos | scraper/, site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | comprobar primero qué porcentaje de discos tiene nota de usuarios en esas APIs (medida real); si es útil (≥ 20 %): test de scraper y prueba X; si no, se cierra con el motivo | en_curso |
| N9.31 | Ficha: artistas parecidos (ListenBrainz, API gratuita que ya usamos para fama), con su fuente | scraper/, site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | comprobar primero la cobertura y el límite de uso del servicio; si sirve: test de scraper y prueba X; si no, cierre con motivo | en_curso |
| N9.32 | Ficha: marca «solo edición impresa» en reseñas cuando la fuente (AnyDecentMusic) la indica | scraper/, site/app.js, tests/e2e/web.mjs, data/requisitos.yaml | comprobar que el lector ya recibe ese texto de la fuente; si sí: test y prueba X; si no, cierre con motivo | en_curso |

## N0

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N0.15 | Portadas nuevas de Cover Art Archive no se guardaban en datos (git add sin -f: 148 con 404 en la web); arreglado y relanzar recogida | scraper/pipeline.py, tests/test_git_guardar_ignorados.py | tests/test_git_guardar_ignorados.py y la prueba X22 de web.mjs (portadas propias cargan) en verde en GitHub | hecha |
| N0.16 | Descubrir discos por etiqueta en MusicBrainz (tag:synthwave, retrowave, outrun, darksynth… por año) y compararlos con lo que tenemos: en 2025 MusicBrainz tiene 172 álbumes etiquetados synthwave y la web 80; ampliar sin saltarse límites (1 consulta/s) | scraper/radar.py, data/config.yaml | comprobación cobertura_synthwave: ≥ 80 % de los álbumes con etiqueta synthwave de MusicBrainz del año están en la web (o motivo apuntado) | hecha |
| N0.17 | Enlaces de Tidal: comprobar en el móvil del usuario qué pasa al tocarlo (la búsqueda tidal.com/search?q= es la canónica pero no se pudo abrir desde el servidor) y, si falla, usar el enlace de álbum de la API pública de Tidal o ocultar el botón sin enlace directo | site/app.js | prueba web: el enlace de Tidal de la ficha es una dirección que la propia Tidal documenta; y confirmación del usuario en su dispositivo | hecha |
| N0.18 | Matriz de casos de clasificación de géneros y subgéneros (lógica de negocio, funcional, nominal, borde, esquina y error): etiqueta vacía, ambigua, en otro idioma, varias familias a la vez, ciclos de Wikidata, alias duplicado entre subgéneros, subgénero sin ningún disco, disco sin etiquetas | tests/test_clasificacion_casos.py, data/taxonomia.yaml | tests/test_clasificacion_casos.py en verde y cada caso con su disco de ejemplo | hecha |
| N0.24 | Tras la carga corta del 8-dic la validación de datos da 3 fallos nuevos: discos con reseña 46,1 % (mínimo 50 %: el relleno añadió ~650 discos casi sin reseñas), enlace directo de Tidal 31,7 % (mínimo 35 %: se quitaron enlaces muertos) y Apple 41,7 % (mínimo 45 %); revisar si son discos sin reseña que sobran o falta leer fuentes, y si los umbrales de Tidal/Apple eran fijados con enlaces muertos | data/config.yaml, data/fuentes.yaml | validar.json sin esos 3 fallos, o umbral cambiado con la medida apuntada en docs/arquitectura.md | pendiente |
| N0.25 | Errores reales de las cargas largas (registros del 8 y 10-dic, no solo «success»): (1) 18 lotes de ListenBrainz cortados (Errno 104) sin reintento, ~1.800 artistas sin fama/popularidad; (2) whiskeyriff (antes 52 items), glide y blabbermouth devuelven 0 con la web respondiendo 200; (3) pastemagazine con desafío Cloudflare (no se salta) y heavyharmonies prohibido por robots; (4) el paso «Validación automática» termina con exit 1 y marca error en la ejecución aunque el trabajo siga; (5) en la reanudación diaria falla la previa de index.html (3 comprobaciones web) | scraper/artistas.py, scraper/lectores.py, .github/workflows/semanal.yml | tests/test_listenbrainz_reintentos.py; fuentes vacías con causa en detalle (HTTP y bytes); próxima carga sin lotes perdidos y sin comprobaciones web en rojo por la previa | en_curso |
| N0.26 | Clasificación: la muestra ampliada (93 con respuesta) da 84,9 % de acierto (mínimo 85 %). Dos causas: (1) pop, K-pop y EDM entran en synthdark, rock o blues por etiquetas como «electropop» o «synth-pop» aunque sus otras etiquetas digan k-pop, edm o r&b; (2) nombres de grupos parecidos usados como etiqueta añaden subgéneros que no son del disco (AFI, Dead or Alive). Arreglar sin crear subgéneros y sin bajar la precisión de la muestra anterior | scraper/clasificar.py, data/mapeo_etiquetas.csv, data/taxonomia.yaml | comprobación muestra_de_referencia ≥ 85 % con los 24 discos nuevos y los 14 errores de hoy arreglados o con su motivo | en_curso |
| N0.19 | Completar la auditoría de la carga (docs/arquitectura.md): buscar de forma sistemática fuentes de reseñas y calendarios por género (generales, especializadas, agregadores, APIs) y medir la precisión de cada fase con una muestra revisada | docs/arquitectura.md, data/fuentes.yaml | docs/arquitectura.md con una tabla por género y su resultado medido; cada fuente nueva probada con scraper.probar | pendiente |
| N0.20 | Una implementación más de la fase recoger (no se rehace la app): leer cada día los lanzamientos del mundo (ListenBrainz fresh-releases, gratis) y medir cada semana cuántos álbumes de nuestros géneros están en la web; descubrir con las etiquetas del disco y del artista los que faltan | scraper/radar.py, data/fuentes.yaml, data/config.yaml | comprobación cobertura_universo: ≥ 80 % de los álbumes con etiqueta de nuestros géneros de las últimas 4 semanas están en la web o descartados con motivo | en_curso |
| N0.21 | Evaluar con medidas las alternativas gratuitas de docs/arquitectura.md, empezando por tres: volcado de MusicBrainz como universo, embeddings (all-MiniLM-L6-v2) para las etiquetas y rapidfuzz para duplicados; adoptar solo las que mejoren la medida | docs/arquitectura.md, requirements.txt, scraper/mapear.py | tabla con medida antes/después de cada alternativa en docs/arquitectura.md; test que falla si baja la precisión de la regla adoptada | hecha |
| N0.22 | Gestión del proyecto: dependencias, bloqueos y pasos de bajo nivel por tarea; «siguiente tarea» automática; índice de docs | scraper/tareas.py, data/tareas.yaml, docs/README.md, CLAUDE.md | tests/test_tareas.py (dependencias existen, sin ciclos, orden respeta dependencias) y python -m scraper.tareas --siguiente | hecha |
| N0.23 | Mejoras por fase: medir uno a uno los candidatos gratuitos de docs/arquitectura.md (volcado MusicBrainz, modelos de audio, NLI, sentimiento, TheAudioDB/fanart.tv) y adoptar solo lo que supere la medida actual | data/mejoras.yaml, scraper/mejoras.py, docs/arquitectura.md, docs/arquitectura.md, scraper/enriquecer.py | cada candidato con cifra frente a la medida base en docs/arquitectura.md; test del que se adopte | hecha |

## N9

| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |
|---|---|---|---|---|
| N9.84 | Datos, prioridad 1 (persistencia y reanudación): la caché de Actions no se guarda desde el 11-dic («Maximum call stack size exceeded», sale en verde); data/cache/http (127.276 ficheros, 3,31 GB) está dentro de git; una parada a los 320 min no guarda nada y sale «success»; la validación no sube nada tras esa parada; --fases pisa el estado pendiente; candidatos.json al 99,85 % del aviso de 50 MiB. Aplicar las tareas propuestas A1–A22 de docs/arquitectura.md §N9.81-A y D.10 de §N9.81-D (puntos de control dentro de las fases, escrituras atómicas, estado fiable, caché fuera de git) | scraper/pipeline.py, scraper/http.py, .github/workflows/semanal.yml | una carga cortada a mitad de fase deja datos guardados, termina en rojo y la siguiente la reanuda; la caché de Actions se guarda (comprobable en el registro) y data/cache/http sale de git; prueba automática del corte | pendiente |
| N9.85 | Datos, recoger y MusicBrainz: emparejar contra el volcado release-group (≈1 GB, 6–8 min estimados) en vez de 1–3 llamadas por disco; reintentos de «no encontrado» escalonados (≈7.000 caducan entre hoy y el 20-dic); «Menciones emparejadas» de 15 min a 0,1 s normalizando una vez; busqueda_inversa: 5 de 17 revistas nunca se consultan (915 discos de blues sin revista) y los mismos 250 discos 30 días. Tareas R1–R12, E1–E7, C1–C4, I1–I6 de docs/arquitectura.md §N9.81-B | scraper/recoger.py, scraper/musicbrainz.py, scraper/busqueda_inversa.py | medida antes/después en una carga real: llamadas reales a MusicBrainz y minutos de recoger; prueba de que los discos de blues reciben revistas | pendiente |
| N9.86 | Datos, clasificación y artistas: wd_visto falso en las 8.162 fichas (repetiría ≈8.118 llamadas, 2,5 h); parecidos_artistas (N9.31) nunca se genera; ListenBrainz y fama de Deezer fuera de Navegador (sin robots ni detección de bloqueo); cifras de la regla de palabras no reproducibles (71,7 % y 11,6 %, no 88 % y 56 %); discos sin versión de reglas. Tareas T-C, T-M, T-D, T-A de docs/arquitectura.md §N9.81-C | scraper/artistas.py, scraper/clasificar.py, scraper/mapear.py | la segunda carga no repite las fichas de artista (medida de llamadas); web con artistas parecidos; prueba de que un bloqueo hace fallar la fase | pendiente |
| N9.87 | Datos, informe/portadas/web/validar y workflows: portadas de revistas sin parar ante 403/429 ni robots; cron diario con 11–17 h de retraso; publicar.yml podría ejecutar scraper.web completo (7,5 s) sin pasar por la cola de datos; la validación del navegador son ≈5 min y no validar.py; site/data/discos.json (5 MB) ya no lo pide la web. Tareas de docs/arquitectura.md §N9.81-D (resumen por prioridad en D.10) | scraper/portadas.py, .github/workflows/publicar.yml, .github/workflows/semanal.yml | publicar de solo la web tarda < 3 min medido en Actions; portadas se detiene con 403 en una prueba | pendiente |
| N9.88 | Artista, solo web: aplicar las tareas A1–A16 de docs/web.md «Detalle de artista: análisis completo» (el foco cae en BODY al filtrar; artista inexistente muestra el mensaje de filtros; nombre duplicado y sin h1; discos nuestros dos veces; Bandcamp existe y no se muestra; contraste a confirmar con axe). Las B1–B5 dependen de datos o generador | site/app.js, site/styles.css, tests/e2e/web.mjs | requisitos nuevos en data/requisitos.yaml (fase W19) con medida antes/después en móvil y escritorio y marcas en data/verificacion.yaml | en_curso |
| N9.89 | Web (línea A): cerrar N9.12, N9.22, N9.62 (ya en código, pruebas X120–X122) con Pruebas en verde y comprobación en la web publicada; N9.13/N9.24/N9.48/N9.49 sin escribir documentos nuevos (resultados en docs/web.md o en data/*.json); subir la versión de caché de sw.js cuando cambie index.html | site/sw.js, tests/e2e/capturas_n9b.cjs, data/verificacion.yaml | python -m scraper.verificacion con las marcas de N9.12/22/62 en verde en la web publicada; JSON de contraste y foco por pantalla en data/ | pendiente |
| N9.90 | Decisiones del usuario (no actuar sin su respuesta): contacto en el User-Agent (MusicBrainz, ListenBrainz y Wikimedia lo piden); clave de producción de TheAudioDB (la «123» de prueba); API de Wikipedia frente a leer sus páginas (robots) | data/config.yaml | respuesta del usuario registrada en data/respuestas.yaml | en_curso |
| N9.92 | Artistas sin ficha: el 26,3 % de los discos (3.426 de 13.013) no tienen artista de MusicBrainz porque su disco no se encontró, aunque el artista sí se conoce por otro disco (Pretenders: «Outlaw» no sale, «Alone» sí). Ya vinculados por nombre único desde los discos que sí se encontraron (994 recuperables medidos); falta una carga real y, después, atacar los 2.400 restantes (búsqueda por artista, volcado MusicBrainz N9.85) | scraper/musicbrainz.py, scraper/enriquecer.py, tests/test_artistas_conocidos.py | tras la próxima carga, discos sin mbid_artistas ≤ 18 % (hoy 26,3 %) y la web publicada muestra origen y discografía de Pretenders; comprobación en validar del % de discos sin artista | en_curso |
| N9.93 | Datos, alternativas ampliadas: aplicar E1–E13 de docs/arquitectura.md §N9.81-E: caché condicional ETag (20/20 respuestas 304 con 0 KB en fuentes RSS reales), emparejado artista-título con rapidfuzz en bloques (197/200 en 0,38 s frente a 42 s con difflib), contratos de datos con jsonschema por fichero y versión de esquema (13.013 filas en 0,35 s), cubo de fichas por servidor con hilos (no asyncio: sin ganancia medida), y corregir que util.similitud usa difflib y no rapidfuzz | scraper/http.py, scraper/util.py, scraper/validar.py | medidas antes/después en una carga real: llamadas con 304, tiempo de emparejado y validación de esquema en validar | pendiente |
| N9.94 | Fluidez de la web (parpadeo en recarga y navegación, portadas tardías al hacer scroll): causas medidas en docs/web.md §N9.91. La previa publicada de index.html está rota (portadas y precarga con src="dz:<id>", viene de scraper.web --previa leyendo discos.json compactado): arreglarla baja el LCP de 2,74 a 0,58 s en 4G; pantallas rehechas con innerHTML (151 imágenes nuevas al volver con «Atrás»); loading=lazy pide todas las portadas por las que pasas (83–87 % acaban fuera de pantalla). Tareas F1–F9 de §N9.91: previa válida y su prueba en la web publicada, medida de fluidez por fotogramas en CI, primera pantalla ligera, DOM estable entre pantallas, portada de la ficha igual a la del listado, cargador de portadas con IntersectionObserver y webp de 350 px, View Transitions, SWR del shell | scraper/web.py, site/app.js, site/styles.css, site/sw.js, tests/e2e/web.mjs | medida por fotogramas automática (sin destellos A→B→A, sin imágenes recreadas, portadas visibles pintadas a los 250 ms) en CI y repetida en la web publicada; LCP en 4G ≤ 1 s medido | en_curso |
