# Estado del proyecto

Escrito solo el 2026-12-26 19:16 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-26T19:16:29+00:00.

> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.

## Cuánto está hecho

- **Requisitos**: 337 de 358 en verde (**94 %**) · 🟡 aviso 11 · 🔴 fallo 5 · ⚫ sin comprobar 5
- **Tus peticiones del chat**: 181 de 310 cumplidas (**58 %**); 103 pendientes, 26 sin nada que las compruebe y 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 20/20 · W3 3/3 · W4 2/2 · W5 3/3 · W6 5/5 · W7 9/9 · W8 16/18 · W9 9/9 · W10 7/7 · W11 5/5 · W12 36/36 · W13 10/10 · W14 19/19 · W15 8/8 · W16 4/4 · W17 5/5 · W18 3/3 · W19 8/8 · W20 7/7 · W21 2/2 · W22 1/1 · W23 3/3 · W24 4/4 · W25 4/4 · W26 3/3 · W27 22/22
- **Tareas cerradas**: 679 hechas · 639 citan una prueba (que esa prueba sea buena está por medir) · **13 aceptadas por ti**

## Publicado, a la espera de que digas si vale

- N9.503 (en la web desde el 2026-12-23): Un solo sistema de copia de portadas para todo el catálogo, sacadas de Cover Art Archive y no de Deezer (sus condiciones prohíben copiar). Hoy hay tres…

## Fase siguiente: revisarlo todo, uno a uno

- 944 de las 944 tareas cerradas, por volver a comprobar (`data/tareas_cerradas`).
- 203 de los 352 ficheros han cambiado desde que se leyeron enteros (la lista: `python -m scraper.repaso`).

## En marcha

- Proceso de datos (incremental), empezado el 2026-12-26 11:50 UTC: fase **auditoria** (16 de 16). Faltan: nada.

## Qué falta para terminar

**50 tareas abiertas** (la lista entera, por orden, en `docs/tareas.md`). «A medias» = hecha en parte, o hecha y a la espera de verla en una carga o en la web.

| Bloque | Sin empezar | A medias |
|---|---:|---:|
| 0. Ciclo de datos: análisis antes de seguir | 5 | 23 |
| 1. Fotos y rapidez en todas las pantallas | 1 | 6 |
| 5. Discos y géneros correctos y completos | 0 | 2 |
| 9. Orden interno, lo último | 2 | 1 |
| 10. Esperan una decisión tuya | 6 | 2 |
| 99. Fase siguiente: revisarlo todo | 2 | 0 |

## Qué está mal ahora mismo

- 🔴 R26: Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, tipo, fuentes, reseñas (web + nota), enlaces — lo arregla N0.27 (lleva 39 validaciones seguidas en rojo)
- 🔴 R39: Rendimiento móvil ≥ 90 — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 U10: Rendimiento móvil (Lighthouse) ≥ 90, medido automáticamente — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 N3: Velocidad medida de los listados y de la navegación entre ellos; portadas que faltan copiadas a la propia web (Q085) — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 R49: Ningún disco repetido (mismo artista y título, o mismo disco de MusicBrainz), ni pares de títulos casi iguales sin unir, ni datos que se contradicen — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)

## Fuentes de artistas

Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).

- 🟢 **MusicBrainz**: 14550 de 16903 fichas con país de origen (86,1 %) · última carga: 1376 peticiones, 35 errores
- 🟢 **ListenBrainz**: 14816 de 16109 artistas con oyentes (92,0 %) · última carga: 47 peticiones, 0 errores
- 🟢 **Deezer**: 14908 de 18547 artistas con seguidores (80,4 %) · última carga: 1 peticiones, 0 errores
- 🟢 **Wikidata**: 5262 de 5906 biografías con texto (89,1 %) · última carga: 11 peticiones, 0 errores
- 🟢 **TheAudioDB**: 1874 de 9124 artistas con género o estilo (20,5 %)

## Tus peticiones pendientes

- Q004 (mensaje 1): Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv — falta R10
- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q015 (mensaje 1): Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con AOTY — falta M1
- Q016 (mensaje 1): Plan corto antes de programar y un commit por fase — falta R34
- Q027 (mensaje 13): Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) — falta R46
- Q034 (mensaje 25): Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) — falta R37
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q041 (mensaje 42): Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? — falta R37
- Q042 (mensaje 43): Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad, IA, UX y estado del arte, todo automático sin gastar — falta R37, R39
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P4
- Q045 (mensaje 49): Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar lo posible — falta R37
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4, R37
- Q056 (mensaje 73): Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos en la web — falta U10
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q068 (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados — falta R47
- Q070 (mensaje 85): Cómo se decidieron los géneros y subgéneros — falta R46
- Q073 (mensaje 88): Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) — falta R46
- Q082 (mensaje 109): Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, portadas lentas, filtros que no funcionan — falta U10
- Q095 (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto) — falta N3
- Q114 (mensaje 204): Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lupa (solo búsqueda): arreglarlo; auditar con rigor todo el sistema y algoritmia de carga de datos, fase por fase: qué fases hay, qué estudio del arte, qué herramientas, webs, APIs, frameworks e IAs se usan; y decidir yo cómo seguir sin que el usuario tenga que elegir — falta N0.19
- Q115 (mensaje 205): Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia, tolerancia a fallos y modelos se usan; cómo saber cuántos discos se publican en el mundo cada día, cuáles nos aplican y de ahí información normal, críticas e información especialista — falta N0.19
- Q163 (mensaje 324): Persistencia en ficheros de texto guardados en git en 2026 es absurda; los cambios explicados son cosméticos, no profundos ni profesionales; exige análisis a fondo de la parte de datos nueva — falta N9.101
- Q166 (mensaje 335): La web nueva: ¿está terminada y en main? Siguen tardando las imágenes en listados, ficha (álbumes similares), artistas, y al recargar sigue el parpadeo — falta N9.104
- Q170 (mensaje 362): En móvil la web sigue mal: el listado tarda con scroll rápido y las portadas tardan en cargar; los álbumes similares salen tarde, lentos y pequeños; la foto redonda del artista y la discografía salen muy pequeñas; hay parpadeo y la navegación no es fluida — falta N9.120
- Q172 (mensaje 374): Que la web cargue rápido y navegue fluida: imágenes lentas en cualquier página, recarga mala; saber si lo hecho ya está subido — falta N9.120
- Q190 (mensaje 436): Que aguante años de artistas, álbumes e información y entidades nuevas, en velocidad, búsqueda y cargas — falta N9.324, N9.327
- Q191 (mensaje 437): Con 20 años de discos: filtrar 2014 por género y ordenarlo, un listado de sellos y una búsqueda como la de Spotify o Tidal — falta N9.492
- Q208 (mensaje 460): Revisar los pantallazos y las webs accesibles y resolver el tema de las imágenes al completo, de una vez — falta N9.503
- Q211 (mensaje 464): Revisar código, pantallas propias, webs accesibles y pantallazos, mezclarlo todo y cerrar la carga de imágenes. Su móvil: Google Pixel 9a, Chrome o Brave, 5G o WiFi — falta N9.503
- Q215 (mensaje 469): Nada a medias: si GitHub no puede guardar todos los ficheros al crecer, buscar otra solución — falta N9.503, N9.492
- Q216 (mensaje 470): Sí a los repositorios de portadas de 2025 y 2026; y saber si Deezer deja copiar sus portadas a una web sin ánimo de lucro — falta N9.503
- Q217 (mensaje 476): Sí a la copia completa; qué queda para cerrar las imágenes, si se usa lo más moderno o algo hecho a mano, si se puede acelerar y si se han mirado todas las alternativas — falta N9.503
- Q218 (mensaje 477): Lanzar en paralelo todas las tareas del bloque de imágenes, si se puede — falta N9.503
- Q220 (mensaje 479): No trabajar en más años que los del catálogo: no lo ha pedido — falta N9.503
- Q224 (mensaje 488): Saber si es cierto lo de las tareas descartadas y repetidas (487: cómo se llegó a esa conclusión) — falta N9.101
- Q225 (mensaje 489): Dejar la base de datos para más adelante, seguir en paralelo con las tareas que toquen y saber el estado: workflows, logs por revisar, ramas y qué hay en la web — falta N9.101
- Q231 (mensaje 505): Que un año futuro (2027) avise pero no impida publicar la web; los años ya llegados siguen parando. Y saber por qué no se cargan más portadas — falta N9.503
- Q232 (mensaje 506): Portadas vacías en el listado que la ficha sí tiene; recuadro al abrir un artista o un disco desde el buscador; la recarga parpadea y tarda; fotos con poca definición; en la página del artista no se sabe qué discos son los nuestros. Y qué queda de la web y de la carga de datos — falta N9.596
- Q237 (mensaje 513): Saber si se han leído enteros los registros de las cargas de datos lanzadas desde ayer, si funcionan o no y si se ha corregido lo que fallaba — falta N9.572
- Q238 (mensaje 515): Borrar de la rama de datos las fotos guardadas que la web ya no usa y seguir con las tareas de forma automática — falta N9.596
- Q240 (mensaje 517): Saber si faltan cientos de cosas por subir y miles de portadas, y cuál es el estado; todo le sigue pareciendo horrible — falta N9.596
- Q245 (mensaje 524): Que haya un modelo definido antes de diseñar y programar: entidades, tipos, campos obligatorios y opcionales, relaciones, casos de uso, requisitos y flujos de usuario — falta P18
- Q247 (mensaje 527): Cómo saber que en las 600 tareas y los 300 ficheros no hay nada inventado: ni la solución, ni la validación, ni la aceptación, ni el descarte — falta N9.626
- Q248 (mensaje 528): Acabar las tareas pendientes y cerrar esta fase completa, con pruebas unitarias, de integración, de aceptación y de navegador automáticas; nada de muestras al azar; en la fase siguiente se revisa todo de nuevo a fondo — falta N9.626
- Q249 (mensaje 530): No acepta el rediseño: se ve casi igual que antes (estilos, distribución, pestañas y cabecera). Pide elegir entre estilos, otra distribución de la información, listados y fotos rápidos, navegación por sellos a la vista, y saber cuándo se publicó la web y que avise para cargar lo nuevo — falta N9.633
- Q251 (mensaje 534): Que la web vaya rápida y suave como las conocidas: datos ya listos al navegar, bajar despacio o deprisa sin huecos, fotos que aparecen suaves y sin parpadeo, aunque haya cientos o miles por pantalla. Pregunta qué se usa y qué alternativas modernas hay — falta N9.635
- Q252 (mensaje 535): Nada de fotos borrosas mientras llega la buena: no lo ha visto en webs de este estilo y no es una opción — falta N9.635
- Q253 (mensaje 536): Arreglar el problema de fondo de la velocidad, sin añadir parches — falta N9.635
- Q254 (mensaje 537): Que las imágenes funcionen de una vez y se guarden a la máxima resolución, sin perder calidad (pregunta cómo se hace) — falta N9.635, N9.596
- Q255 (mensaje 540): Que el análisis de las imágenes esté hecho en todas las pantallas, no en unas cuantas — falta N9.635
- Q256 (mensaje 542): Terminar sin parar, con agentes en paralelo, para mañana por la mañana: el rediseño, las imágenes al instante en todas las pantallas (listas y fichas con cientos o miles) sin huecos, parpadeo ni bajar la calidad de ahora, y las tareas a corto plazo; revisar cada línea y si hay frameworks que mejoren la velocidad. La calidad HD y el resto, mañana — falta N9.635, N9.633
- Q257 (mensaje 544): Usar frameworks que ya existen en lugar de código propio, y hacerlo todo de cero si hace falta; y que se le conteste cuando escribe — falta N9.635
- Q260 (mensaje 547): Rehacer a fondo las páginas de disco y de artista (Grateful Dead); explicar estilos, claro y oscuro, campos opcionales y pestañas; qué enseña cada vista; listas de fin de año por género y crítico; y sellos con logotipo y más datos — falta N9.644
- Q262 (mensaje 552): En la página del artista, los discos que no son de los años configurados, ocultos o detrás de un botón y sin cargar por defecto; hacerlo bien en otra fase — falta N9.647
- Q264 (mensaje 556): Acabar lo que está a medias a corto plazo y hacer un tag del estado de la web — falta R37, N9.644, N9.649
- Q265 (mensaje 558): Da la web por buena («muy bien ahora»): lo que venga serán mejoras futuras. Cerrar en paralelo todo lo que se pueda — falta R37, N9.644, N9.649, N0.27, N9.596
- Q268 (mensaje 562): Análisis a bajo nivel del ciclo de datos, fichero a fichero: arquitectura general y fase de recogida, con fuentes, cachés, volcados, saltar fases, tramo de fechas y alternativas, antes de seguir con las otras fases — falta N9.651, N9.652, N9.653, N9.654, N9.655, N9.656
- Q269 (mensaje 563): Revisar ya la recogida por completo, cambiar o analizar lo que haga falta y hacer pruebas para ver qué es lo mejor, sin interrumpir ni romper lo que hay; también la parte común (pipeline, CI, workflows) que le toque — falta N9.652, N9.653, N9.654, N9.655, N9.656
- Q270 (mensaje 564): Saber si las alternativas de la recogida se conocen y si se han probado; probar las que puedan mejorar algo (volcado entero, GLiNER2, Scrapy, Splink) y dar los números — falta N9.653, N9.656
- Q271 (mensaje 565): Otras fuentes de álbumes y artistas para la recogida, y saber si las reseñas entran en esta fase — falta N0.27, N9.572
- Q272 (mensaje 572): Que la recogida esté analizada línea a línea (código, pruebas, configuración y workflows), que se miren todas las alternativas (servicios, APIs, copias completas, librerías, modelos de IA) y que se busquen webs de cada estilo y de cada subgénero — falta N9.657, N0.27
- Q273 (mensaje 573): Volver a leer Maximum Volume Music (da permiso); respuesta clara a si se ha leído cada línea de cada fichero, si se han mirado todas las alternativas y si se han buscado webs de cada estilo y subgénero — falta N9.657, N0.27
- Q274 (mensaje 577): Si las portadas van en la recogida y que salgan las que faltan y en HD; que el sistema admita otro año entero (2024) sin cargarlo aún; más velocidad y aguante en la recogida; más fuentes, en general y por género y subgénero — falta N9.658, N9.596, N9.657
- Q275 (mensaje 583): Comprobar que la recogida no es código propio reinventado: probar de verdad las herramientas que existen, partiendo de cero si hace falta, y poder comprobarlo sin fiarse de mi palabra — falta N9.659
- Q276 (mensaje 587): Volver a probar la copia completa de Discogs y saber qué falló; que cada fallo se investigue y se arregle en vez de olvidarse — falta N9.660
- Q277 (mensaje 588): Valorar de verdad el resto de servicios y webs descartados, viendo el motivo real de cada fallo — falta N9.661
- Q278 (mensaje 590): Dar una visita más a las 26 revistas que bloquearon y ver qué ocurre (autorizado) — falta N9.661
- Q279 (mensaje 591): No usar la copia mensual de Discogs si no es automática; lo nuevo solo se pone si va igual o mejor que lo de antes — falta N9.659, N9.660
- Q280 (mensaje 594): Acabar ya la fase de recogida: fallos, mejoras y configuración — falta N9.651, N9.657
- Q281 (mensaje 595): Un botón en la ficha del álbum que copie de un toque el artista y el álbum — falta N9.662
- Q282 (mensaje 597): En «Lo mejor», nada de parpadeos al cambiar de género, año o listas; y el botón de copiar, siempre pegado al título — falta N9.664
- Q283 (mensaje 597): El género elegido queda centrado en su fila, se toque donde se toque — falta N9.664
- Q284 (mensaje 597): Un disco que sale en una lista de lo mejor del año y no tenemos se añade solo al catálogo — falta N9.665
- Q285 (mensaje 602): Cuánto queda para cerrar la recogida, y hacer la auditoría de la etapa siguiente en paralelo — falta N9.669
- Q286 (mensaje 603): Análisis completo desde cero, sin implementarlo, de la fase siguiente de la pipeline (enriquecer): cada fichero, configuración, infraestructura, CI y procesos — falta N9.669
- Q287 (mensaje 605): Auditar a fondo cada fichero de la fase enriquecer, con mejoras y alternativas; la pipeline es confusa, compleja y con muchos puntos de fallo — falta N9.669
- Q288 (mensaje 608): Que enriquecer funcione lo mejor posible, no que se simplifique: probar de verdad todas las alternativas (frameworks, librerías, API, copias de datos, lotes, modelos de IA, servicios externos) para cada tipo de fichero — falta N9.669, N9.672
- Q289 (mensaje 608): La pipeline general es compleja por tanta pieza hecha a medida: compararla con lo estándar — falta N9.675
- Q290 (mensaje 609): Cuando toque la fase de géneros, revisar la taxonomía entera, que se definió a mano, con todo lo que hay hoy en Internet — falta N9.676
- Q291 (mensaje 610): Sí, quitar los discos que son otra versión de uno que ya existía (ediciones especiales, sin voz y sesiones de radio); y decir el estado actual — falta R41
- Q292 (mensaje 614): Menos reglas a mano y condiciones sueltas en el código; que sea automático y con un patrón mejor (y cuántos if hay) — falta N9.675
- Q293 (mensaje 616): Saber qué se ha revisado línea a línea en cada fichero de enriquecer y de la pipeline (código, pruebas, configuración, infraestructura, CI) y frente al estado del arte; probar las alternativas en paralelo, quedarse con la mejor tras la prueba, y si se ha hecho con varios agentes — falta N9.669, N9.672, N9.675
- Q294 (mensaje 617): Saber qué hay en marcha en los workflows y a qué se espera; y si se han leído enteros los registros de las ejecuciones de la noche y arreglado lo que salía — falta N9.680
- Q295 (mensaje 618): La lista de géneros la escribió Claude a mano y el mensaje sobre ello se dejó de lado: que cambie — falta N9.676
- Q296 (mensaje 619): Los géneros, como todo: revisar línea a línea cada fichero de su fase (código, pruebas, configuración, infraestructura, CI), frente al estado del arte actual, probar las alternativas en paralelo con varios agentes y quedarse con la mejor — falta N9.676, N9.672
- Q297 (mensaje 621): Seguir en automático sin que mire el móvil, sin importar la hora de las 11, y acabar enteros los seis bloques (recogida, registros de los workflows, CI y esperas, enriquecer, pipeline y géneros) antes de pasar a lo siguiente — falta N9.679, N9.680, N9.669, N9.675, N9.676
- Q298 (mensaje 625): Los géneros son un punto de dolor de la web: muchos discos no tienen el suyo y hay familias que se repiten; arreglarlo de fondo — falta N9.676
- Q299 (mensaje 626): De dónde sale el género de Ella Langley – Dandelion (Country y también Hard rock); no va a dar más ejemplos: los fallos los busca Claude — falta N9.676
- Q300 (mensaje 627): No ve válido un sistema de reglas a mano: buscar otra solución y revisar todo el estado del arte — falta N9.676
- Q301 (mensaje 631): Alternativas a las canciones de Deezer: otras API, copias descargables o pedirlas solo al abrir o pulsar algo — falta N9.672
- Q302 (mensaje 631): En las listas de lo mejor del año entran también los discos en otros idiomas y las mixtapes — falta N9.665
- Q303 (mensaje 632): Sí a quitar las canciones guardadas de Deezer y poner las de MusicBrainz, pidiendo a Deezer las que falten al abrir la ficha; y saber para qué se usa Deezer, porque si no se puede usar quedan solo casos sueltos — falta N9.672
- Q304 (mensaje 634): Sin el reproductor de Deezer y sin que la web vaya más lenta: lo suyo, en segundo plano y solo si no cambia la velocidad; si no, quitarlo entero y buscar otras opciones. Y si una web que junta lo propio con peticiones a otros servicios escala como si todo fuese propio — falta N9.672
- Q305 (mensaje 635): Qué alternativas hay a Deezer y probarlas todas — falta N9.672
- Q306 (mensaje 636): Que el estudio de las alternativas a Deezer se haga desde cero y no con lo de días anteriores — falta N9.672
- Q307 (mensaje 640): Que las copias nuevas, los horarios de los workflows, el guardado y los modos (semana, meses y años pasados, próximos) estén acompasados y no se pierda nada; y por qué no se usan las copias de ListenBrainz y Cover Art — falta N9.675
- Q308 (mensaje 641): Que lo que se guarda en disco se rote o se reparta para no pasar los topes de tamaño del repositorio ni de cada fichero — falta N9.675
- Q309 (mensaje 642): Saber en qué fase va y cómo funciona la descarga de portadas en alta calidad; revisarla desde cero y rediseñarla mirando todo el estado del arte y las alternativas — falta N9.681
- Q310 (mensaje 651): Que las portadas e imágenes se vean a calidad completa, sin perder nada, y tan rápido o más que en la web de ahora — falta N9.681
- Q311 (mensaje 653): Implementar y acabar todas las tareas de los bloques; no entiende qué se le pide de Deezer (contestado: nada; los datos de Deezer que quedan se conservan y se van cambiando por los de MusicBrainz) — falta N9.675

## Lo que Claude descartó sin preguntarte

144 tareas. Si alguna te interesa, dilo y se reabre.

- N9.81: Revisión completa de los procesos de datos: workflows (semanal, universo, publicar, publicar-rama), fases (recoger → … — *Tarea paraguas: el análisis está hecho y cada propuesta tiene su propia tarea (todas están en esta lista). Mantenerla abierta no hace que se haga nada*
- N9.83: Cierre real de listado, ficha del álbum, rendimiento, paginación y navegación: repasar cada tarea abierta (N9.71–N9.80… — *Es una tarea para repasar otras tareas; la sustituye este repaso completo con decisión por cada una*
- N0.32: Resto del backlog de mejoras por fase (data/mejoras, las que siguen «pendiente»: volcados de Discogs… — *Cajón de sastre: lo útil ya tiene tarea propia o está descartado con medida (volcado de Discogs en N9.105-3, trafilatura en N9.81-E7, puntuaciones de Wikidata…*
- N3.4: 262 discos sin portada: buscar en Deezer, iTunes y Cover Art Archive (solo fuentes ya permitidas) — *Ya se buscó en todas las fuentes permitidas; TheAudioDB y fanart.tv dieron 2 de 40. Quedan 756 de 18.362 (4,1 %) y la cobertura vigilada (96,3 % de los…*
- N4.14: Mejores canciones del año y agregado de todas las listas anuales — *No hay ninguna fuente de canciones en el proyecto y la web es de discos. La parte de listas anuales ya existe*
- N9.16: Leer ENTERAS las guías citadas (NN/g, Baymard, W3C WCAG 2.2 y APG, Apple HIG, Material 3) y extraer reglas concretas… — *Las 11 guías están leídas y sus reglas aplicadas; seguir leyendo guías no cambia la web. Lo que falta (guía del buscador desplegable) ya lo cubren las pruebas…*
- N9.13: Capturas «después», re-medida de §1 de docs/web.md y envío al usuario como información — *Pedía capturas de «después» de unos cambios del 12-dic; la web ha cambiado mucho desde entonces y las capturas se rehacen en cada carga*
- N9.44: Huecos de ficha y artista frente a las referencias (docs/web.md §G): comparar lado a lado con capturas, revisar… — *Tarea paraguas («cerrar los huecos»): cada hueco ya tiene o tuvo su propia tarea (N9.31, N9.35 a N9.40, N9.88, N9.99). Mantenerla abierta no hace que se haga…*
- N9.81-E2: Contratos de datos: un esquema jsonschema por fichero de salida (candidatos, discos, artistas, lecturas) con campo… — *Un esquema jsonschema por fichero repite lo que ya hacen las tablas STRICT con CHECK, los contratos de 5 fases y validar; no hay ningún fallo apuntado que…*
- N9.81-A9: Solapar fases por servidor (cubo de fichas por host, hilos con límite por host; E4 sustituye asyncio por hilos) una vez… — *Solapar fases gana muy poco (criticas y busqueda_inversa suman 404 s de 19.166) y obliga a rehacer estado, paradas y ritmo por servidor; las portadas ya tienen…*
- N9.81-A13: Prototipo de DuckDB como derivado para validar y analizar (no como fuente) y decisión escrita con medidas de consulta. — *No hay lentitud que resolver: todas las comprobaciones de datos tardan unos 6 s y la fase validar 21 s*
- N9.81-A20: Medir el volcado de Discogs masters (609 MB gz) como fuente de estilos para los discos sin subgénero. — *Volcado completo de Discogs, descartado en N9.105-3; lo que puede servir es N9.412*
- N9.81-E3b: Informe de falsos negativos de los 7.027 'no encontrado' de MusicBrainz con model2vec (segunda opinión, solo informe… — *Ese modelo, medido en otra tarea del proyecto (géneros), acertó 62 de 97 frente a 95 de 97 de la regla; aquí no se ha medido, pero lo no encontrado ya se…*
- N9.81-E6: zstd en los ficheros de A1 y medir tamaño y tiempo frente a gzip con la caché real de 349 MB. — *zstd ya se usa; comparar niveles no arregla el problema real, que es el número de copias guardadas (N9.466)*
- N9.81-E7: Medir trafilatura con 20 reseñas reales (de criticas_wikipedia y de la búsqueda inversa) frente a selectores. — *Medido: trafilatura conserva el título en 21 de 30 páginas y nuestros lectores en 26 de 30, y quita tablas que se necesitan*
- N9.81-E8: Feeds de revistas con ETag (Pitchfork feed-album-reviews, Consequence) en data/fuentes; antes leer su robots.txt y… — *Pitchfork ya es fuente por su página de próximos y las reseñas de revistas se buscan por la búsqueda inversa; añadir dos RSS más es trabajo de fuentes, no de…*
- N9.81-E9: uv pip compile con sumas de comprobación y ruff en Pruebas (opcional). — *Las versiones ya están fijadas con == y dependabot las actualiza; sumas de comprobación y ruff no evitan ningún fallo visto*
- N9.81-E10: Prueba de dlt 1.33.0 en una sola fuente (p. ej. radar_deezer, 78 % de las páginas, G8 de B): medir si su estado… — *dlt mete su propio estado y no sabe de robots ni de ritmo por web; el ETag y la caché ya cubren releer lo no cambiado*
- N9.81-E13: Corregir D.1 ('util.similitud usa rapidfuzz'): util.py usa difflib. Hecho en la propia sección E. — *Corregía una frase de un documento y ha quedado al revés: util.similitud sí usa rapidfuzz ahora*
- N9.81-B-C4: Medir los discos conocidos con artículo en Wikipedia que no entran por la lista del año (título distinto) y dar la… — *Es solo una cifra de informe: no cambia qué discos se ven. La cobertura ya se mide contra Metacritic y contra los discos famosos*
- N9.81-C-T-C2: Medir cuántos de los 1.391 discos sin subgénero tienen etiquetas finas no mapeadas (etiquetas desconocidas por… — *Era una medida y ya está hecha: el resto sin subgénero es falta de dato (839 solo género general; 336 sin etiquetas; 152 sin reconocer)*
- N9.81-C-T-C6: Medir si el tope `max_subgeneros: 4` recorta (770 discos lo alcanzan, 5,9 %): comparar con tope 6 sobre la muestra. — *Era una medida y ya está hecha: subir el tope de 4 a 6 cambia el 1,8 % y bajarlo a 3 empeora a 66,9 %. Se queda en 4*
- N9.81-C-T-M4: Corregir el mensaje «LLM: sin clave» (distinguir apagado de sin clave) y documentar que Claude entra por el proceso de GitHub. — *El mensaje era de llm.py, que se borró*
- N9.81-C-T-M6: Medir cuánto aporta Wikidata (163 útiles de 1.267) frente a su coste (~6–10 s por etiqueta) y decidir si se mantiene. — *Medido: da subgénero a 222 etiquetas y se usa en 1.841 discos; se mantiene pero acotado (N9.422)*
- N9.81-D-D.2.5: Tiempos por servicio: registrar peticiones reales y espera por host de la fase portadas en el estado del la carga. — *Sería una medida que nadie mira: el registro ya dice cuántas se copian y la fase ya anota sus segundos*
- N9.81-D-D.5.6: Dividir validar.py por capas sin cambiar resultados (hay COMPROBACIONES por decorador). — *Partir un fichero sin cambiar nada no arregla ningún fallo ni lo nota nadie, y obliga a tocar pruebas y rutas*
- N9.81-D-D.6.3: Leer plan_cierre una sola vez en auditoria. — *El fichero plan_cierre ya no existe: el estado sale de las tareas abiertas (N9.493)*
- N9.81-D-D.7.2-1: universo.yml: cambiar a release-group.tar.xz/de datos, tiempo < 8 min con la misma cobertura. — *Corre una vez al mes, tarda 13-22 min en segundo plano y no frena nada*
- N9.81-D-D.7.2-2: universo.yml: observar la primera ejecución por schedule y registrar la causa de la fallida del 8-dic. — *Es mirar un fallo de hace dos semanas de un proceso mensual. Si vuelve a fallar se ve en la pestaña Actions*
- N9.81-D-D.7.3-3: publicar.yml: prueba en vivo antes de publicar a todos (despliegue previo) y revertir si falla. — *0 fallos en 77 publicaciones medidas, la puerta ya prueba la web antes y la publicada se comprueba después*
- N9.81-D-D.7.4-2: publicar-rama.yml: registrar y clasificar la causa de las 20 ejecuciones fallidas. — *Clasificar fallos viejos no cambia nada: la puerta se rehízo después (N9.479)*
- N9.81-D-D.7.5-3: Clasificar los 148 fallos de Pruebas por causa (código, datos de datos, red). — *Clasificar 148 fallos viejos no cambia nada para quien usa la web*
- N9.81-F3-03: F3-03: `yearendlists`: leer por RSS de categoría — *Se midió y es peor: el RSS solo trae 50 listas y la página da 14.468 entradas*
- N9.81-F1-26: F1-26: Angelic Warlord: saltar si no cambió — *Es una sola página por carga: no ahorra nada que se note*
- N9.81-F1-29: F1-29: `scm_radar`: quitar duplicados entre sus 3 páginas — *Los repetidos ya se juntan después: los discos se agrupan por artista y título*
- N9.81-F1-31: F1-31: Wikipedia: saltar páginas sin cambios con `revid` de la API — *Son muy pocas páginas y ya se preguntan con «solo si ha cambiado»*
- N9.81-F1-33: F1-33: Loudwire: no releer el calendario del año cerrado en el incremental — *Es una página: no ahorra nada que se note*
- N9.81-F1-39: F1-39: Fireworks: leer números anteriores — *La revista solo publica el número actual; dio 9 entradas y ningún disco que no estuviera ya por otra fuente*
- N9.81-F1-40: F1-40: MelodicRock: medir si hay archivo paginado — *6 entradas en toda la carga y lleva 182 días sin nada nuevo: no compensa*
- N9.81-F1-48: F1-48: Revisión trimestral de las apagadas — *La comprobación ya existe (avisa a los 92 días) y solo afecta a webs apagadas por robots; no necesita tarea*
- N9.81-F2-14: F2-14: Any Decent Music: fecha — *La web no da la fecha; la del disco ya llega por otras fuentes y no hay ningún disco que solo salga aquí*
- N9.81-F2-16: F2-16: The Line of Best Fit (reseñas): duplicados — *Los repetidos ya se juntan al agrupar por artista y título*
- N9.81-F2-28: F2-28: Radar MusicBrainz: descubrir artistas por etiqueta — *Ya lo cubre ListenBrainz, que da todos los lanzamientos (22.208 entradas)*
- N9.81-F3-20: F3-20: Descubrir la URL anual por sitemap — *Pasa una vez al año y ya hay un aviso cuando falta la dirección del año*
- N9.81-F3-21: F3-21: `scm_esenciales`, `scm_nominados`, `holler_mejores` y demás con plantilla de año: no pedir el año en curso antes… — *Los 404 se recuerdan, así que pedir el año que aún no existe no cuesta nada*
- N9.81-F3-35: F3-35: `radar_deezer`: escalonar el refresco de `relacionados` — *El presupuesto ya reparte: cada carga sigue por los que hace más que no se miran*
- N9.81-F3-36: F3-36: `radar_deezer`: homónimos — *Sin un caso real apuntado, y lo de otro género se descarta después con MusicBrainz*
- N9.81-F3-39: F3-39: `radar_musicbrainz`: contar peticiones reales y no solo tramos — *El radar ya no hace peticiones: sale del índice del volcado*
- N9.81-F3-41: F3-41: `radar_musicbrainz`: etiquetas de disco para todos los géneros — *El índice ya conserva las etiquetas del disco y del artista*
- N9.81-F2-06: F2-06: «Album of the Week» de The Quietus — *Una sección de una entrada por semana de una web que ya se lee entera*
- N9.81-F2-09: F2-09: Silver Lining: titulares sin comillas — *Es un sello con 7 entradas y ningún disco que no estuviera ya por otra fuente*
- N9.81-F2-10: F2-10: Silver Lining: fecha de salida desde el titular — *Es un sello con 7 entradas: la fecha ya la da MusicBrainz*
- N9.81-F2-15: F2-15: Any Decent Music: duplicados por URL — *Los repetidos ya se juntan al agrupar por artista y título*
- N9.81-F2-18: F2-18: The Line of Best Fit (reseñas): parar al llegar a lo ya visto — *Es un ahorro de 20 páginas por carga*
- N9.81-F2-23: F2-23: Line of Best Fit calendario: nombre limpio — *No queda ningún nombre sucio: 0 casos en los 18.362 discos*
- N9.81-F2-25: F2-25: Radar Deezer: respuestas más pequeñas — *Ahorro de bytes en un servicio gratuito: no cambia el tiempo, que lo marca la espera entre peticiones*
- N9.81-F2-32: F2-32: Psychedelic Baby: patrón «Ahead of New Album» — *Un patrón para una sola frase de una web que da 2 discos únicos en 90 días*
- N9.81-F3-07: F3-07: `yearendlists`: aprovechar el uuid de `/albums/` — *El identificador no se usa para nada: los discos se unen por artista y título*
- N9.81-F3-08: F3-08: `yearendlists`: usar la señal «número de listas» — *El número de listas ya se guarda en cada disco y la web ya ordena «lo mejor del año» con él*
- N9.81-F3-27: F3-27: `escape`: revisar el patrón y usar `If-Modified-Since` — *2 entradas por carga*
- N9.81-F3-28: F3-28: `burningminds_aor`: medir la página y buscar histórico/RSS — *3 entradas por carga y 1 disco único en 90 días*
- N9.81-F3-29: F3-29: `rmr_*`: probar listas mensuales de `print_chart` — *Las listas de radio no aportan discos que falten (0 únicos)*
- N9.81-F3-30: F3-30: `rmr_bluesrock`: añadir la columna género al patrón — *El género ya lo dan otras fuentes*
- N9.81-F3-37: F3-37: `radar_deezer`: probar `/editorial/{genre}/releases` y `/chart` — *Se probó y esas direcciones salen vacías*
- N9.81-F3-42: F3-42: Separar el origen real de la etiqueta `radar_musicbrainz` — *Solo cambia un nombre interno: no lo ve nadie*
- N9.81-F3-45: F3-45: `wikipedia`: probar la API de `wikitext` — *El lector actual da 3.605 entradas sin fallos: cambiarlo es riesgo sin ganancia*
- N9.102-2.4: Contrato en validar: evidencia y motivo obligatorios. — *Vigilaría algo que no puede fallar por separado: la misma función escribe subgénero y motivo; hoy 0 de 18.362 sin ellos*
- N9.102-2.6: Modelo de fuentes distintas detrás del interruptor modelo: puntos|evidencias. — *Probado y peor: el modelo de evidencias dio 73 % en validación cruzada frente a 78,9 % del actual*
- N9.102-2.10: Agregadores: leer los 918 discos con agregador y añadir otros con robots.txt permitido; si hay captcha, parar y avisar. — *Los 918 discos con agregador no existen: son 15. Lo dice la tarea N9.103-3.12*
- N9.102-4.6: Partir app.js en módulos ES con import() por pantalla. — *El código entero pesa 78 KB comprimido y dibujar la lista cuesta 26-53 ms con el móvil frenado: partirlo por pantalla añadiría esperas al cambiar de pantalla…*
- N9.102-1f: criticas y busqueda_inversa solo insertan en resena; punto_control reducido a SIGTERM → cerrar y salir con 75. — *Las dos fases van una detrás de otra y tardan 17 s y 387 s: ponerlas a la vez no se notaría*
- N9.102-1g: Partir recoger.main en leer, unir y decidir; separar descargar de interpretar en los lectores. — *recoger ya está partido en fases; y si se cambia un patrón, las páginas salen de la caché*
- N9.102-P5: artistas, portadas, informe, referencias y auditoría leen y escriben el almacén; artistas se separa en cuatro trabajos… — *Es un paso de la base de datos única (N9.101), que no se hace*
- N9.102-P6: Partir web.py en un paquete exportar/ que lee solo del almacén y escribe en una carpeta de construcción; publicar.yml… — *Es un paso de la base de datos única (N9.101), que no se hace*
- N9.102-P7: la carga.py solo orquesta; estado en tabla ejecucion; almacen.subir/bajar a Releases con rama almacen de respaldo… — *Es un paso de la base de datos única (N9.101), que no se hace*
- N9.102-P9: pruebas.yml y publicar-rama.yml usan la base de muestra en lugar de superponer 20.000 ficheros; se quita unir_main del… — *Es un paso de la base de datos única (N9.101), que no se hace*
- N9.102-P10: Quitar la doble escritura y borrar de datos de datos, ~19.000 ficheros derivados de site/ en datos, unir_main… — *Es un paso de la base de datos única (N9.101), que no se hace*
- N9.102-P11: Partir validar.py en un paquete validar/ por capa con las comprobaciones como consultas. — *Partir validar.py para que tarde menos no compensa: las comprobaciones de datos tardan unos 6 s*
- N9.103: Segunda auditoría a fondo por fase (7 bloques, línea a línea, con datos reales y requisitos): qué hace cada módulo, qué… — *Es una auditoría escrita, no un cambio; está terminada y la sustituye este repaso. Sus subtareas tienen id propio*
- N9.103-2.12: Zona gris 0,80–0,86 y año, tipo y pistas en _elegir. — *No existe esa zona gris: de 17.509 emparejados solo 18 tienen un parecido menor de 0,95*
- N9.103-5.8: Wikidata como fuente de campos de artista (inicio, fin, país, miembros, imagen) y acuerdo con MusicBrainz. — *Medido: de los 1.663 artistas sin país solo 45 tienen identificador de Wikidata, así que la mejora máxima es 45. La foto de Wikidata, que sí serviría, va en la…*
- N9.103-5.9: Decidir TheAudioDB: medir acierto y guardar biografía, país y año como segunda opinión, o quitarlo. — *se midió y se decidió (TheAudioDB, solo para el género); el código de la medida se retiró el 22-dic (N9.547)*
- N9.103-5.13: Exportar los artistas desde el almacén y borrar los 7 de datos y el código muerto. — *Es un paso de la base de datos única (N9.101), que no se hace*
- N9.103-6.4: Tabla portada en el almacén con ancho, alto y bytes. — *Una tabla con ancho y alto de cada foto que nadie iba a leer: todas son cuadradas y el tamaño ya va en el nombre*
- N9.103-6.9: Sacar métricas a scraper/metricas.py y partir web.main en exportadores sin globales. — *El paquete scraper/web ya está partido en 12 ficheros; seguir partiendo no arregla nada*
- N9.103-6.12: Informe de 4 secciones desde el almacén con un apartado de cambios desde la semana pasada. — *Nadie lee docs/informe.md: ni la web ni la validación lo usan. Se propone quitarlo, no rehacerlo*
- N9.103-6.13: Leer Metacritic y ListenBrainz con caché de MusicBrainz en el almacén. — *Las dos referencias se leen y guardan lo consultado (22-dic: 373 discos, 183 en la web, 4 perdidos). Llegar a 300 comparables es una cifra sin efecto*
- N9.103-1.4: Lecturas guardadas en la tabla cache con la huella dividida en descarga e interpretación. — *La caché de páginas ya evita volver a la red al cambiar un patrón; partir la huella en dos añade complicación*
- N9.103-1.7: Limpiar fuentes: mover 9 inactivas a candidatas, decidir prohibidas, limitar louder por fecha, revisar whiskeyriff. — *Las fuentes apagadas ya llevan su motivo y no molestan*
- N9.103-1.8: Leer candidatos por id desde la tabla candidato y unificar el agrupador de recoger con el de consolidar. — *Mejora teórica sin nada que medir en la carga real*
- N9.103-3.5: Tablas resena, consulta_inversa y agregada en el almacén con doble escritura; corregir contrato de criticas. — *Tablas nuevas y doble escritura para 11.486 reseñas que caben en memoria y ya se guardan con contrato: más piezas sin mejora visible*
- N9.103-3.12: Anular N9.102-2.10 (los 918 agregadores no existen: son 15). — *Era un trámite: cerrar N9.102-2.10 como anulada porque los 918 agregadores no existen. Cerrar las dos a la vez (hoy una apunta a la otra y ninguna se cierra)*
- N9.103-7.5: Un solo ejecutar_fase para carga, humo y pruebas; NOVEDADES_CONFIG_EXTRA en vez de reescribir config. — *La prueba de humo restaura config aunque muera a medias y tiene su prueba; unificar los dos bucles no arregla ningún fallo actual*
- N9.103-7.7: Solapar criticas y busqueda_inversa tras P4. — *criticas tarda 17 s y busqueda_inversa 387 s: solaparlas ahorra 17 s*
- N9.103-7.9: Cola y rama coherentes: relanzada usa la rama de origen; universo.yml usa la cola datos. — *Se decidió lo contrario: relanzar siempre en main para ver la caché (N9.302). universo.yml sube un solo fichero propio y reintenta con pull, no choca*
- N9.103-7.13: Dividir semanal.yml en carga.yml y humo.yml y dar margen a la completa. — *El humo ya es un trabajo aparte con su cola; partir el fichero no cambia nada. El margen de tiempo va en N9.450*
- N9.103-4.4: Acuerdo entre fuentes por web, fiabilidad por fuente concreta y etiquetas_de con fuente_id. — *Ajustar el peso de cada fuente no mejora: el voto con pesos aprendidos dio lo mismo que el actual (87,5 %)*
- N9.103-4.14: Modelo «evidencias» con validación cruzada (sustituye N9.102-2.6). — *Ya se hizo la validación cruzada y salió peor (73 % frente a 78,9 %)*
- N9.103-4.15: Medir el LLM contra un humano con 200 de las 3.021 respuestas revisadas. — *Necesita una persona que revise 200 etiquetas y no la hay; la muestra de discos ya mide el resultado*
- N9.106-C2: Medir el TTFB del HTML publicado y decidir con el dato si compensa Cloudflare Pages. — *Cloudflare Pages gratis admite 20.000 ficheros y el sitio tiene más de 75.000: no cabe. Si se cambia de alojamiento, la decisión es la de N9.485 y N9.492*
- N9.106-C7: content-visibility con alturas medidas y «cargar más semanas» antes de W7; W7 solo si INP >200 ms. — *Se probó ocultar semanas con content-visibility y la página daba saltos (reservaba 700 px y ocupan varios miles); la carga continua por tandas ya existe y el…*
- N9.106-A1: Retraso de alta: con dos volcados `release-group` consecutivos y `fresh-releases`, medir días entre fecha de salida y… — *El problema de fondo ya está resuelto: lo no encontrado caduca de forma escalonada y un volcado nuevo pone al día la fecha. Medir el retraso de alta no…*
- N9.106-A2: Probar una semana el feed de novedades de Apple y `discover_web` de Bandcamp (≤ 1/4 s, con `robots`): cuántos discos… — *Más fuentes de discos nuevos no hacen falta: el 49,8 % de los discos ya llega solo por radares y sin reseñas, por encima del tope de 40 %*
- N9.106-A3: Volcado de Discogs (CC0) en lugar de la API para estilos, sello y país; sin imágenes ni «datos restringidos» — *Volcado completo de Discogs, descartado en N9.105-3; lo que puede servir es N9.412*
- N9.106-A5: Medir el ahorro real de la caché condicional (ETag/If-Modified-Since): peticiones y segundos por servicio antes y… — *Ya medido en la carga del 21-dic: solo 39 respuestas «sin cambios», todas de una web (klof). El mecanismo funciona y no hay más que ganar*
- N9.106-A8: Pesos por medio medidos («dejar uno fuera») y contracción bayesiana por familia; `k` en `config` — *Pesos medidos por medio para una nota media que no se publica. Hoy los 25 medios pesan 1 y solo el 5,6 % de los discos tiene 3 reseñas o más: no hay datos para…*
- N9.106-A9: Medir cuántas de las 74 fuentes traen JSON-LD `Review` o REST con reseñas, sin red nueva si hay caché — *Un inventario de formatos no trae ninguna reseña; la vía elegida es el índice por revista de N9.321*
- N9.106-A10: Conjunto dorado de emparejado (N9.103-2.7) como condición para probar Splink; si precisión ≥ 98 % con reglas, no se… — *Depende de una herramienta nueva (Splink) que la propia tarea descarta si las reglas aciertan el 98 %; la muestra útil es N9.103-2.7*
- N9.106-A13: Probar `fresh-releases` con y sin clave y registrar el cambio de reglas de MetaBrainz — *Funciona sin clave: 22.208 álbumes leídos en la última carga. Si algún día falla, la fuente sale como caída*
- N9.106-B3: Instantánea consistente antes de subir (`VACUUM INTO`) y `integrity_check` antes de subir y tras bajar; si falla, no se… — *estuvo hecha y ninguna carga la usaba: retirada el 22-dic (N9.547); la copia que sí se hace es la de respaldo.yml (N9.326)*
- N9.106-B5: Medir las comprobaciones de `validar.py` contra el almacén (SQL) frente a cargar de datos, para decidir el orden de M8 — *Medir SQL frente a de datos para una validación que tarda unos 6 s no cambia ninguna decisión*
- N9.106-B6: Reducir el horario diario de reanudar a uno semanal y registrar cada vez el retraso real (`started_at` − hora programada)… — *La diaria cuesta minutos gratis y es la red de seguridad cuando se agotan los 4 relanzados; bajarla a semanal alarga las cargas cortadas*
- N9.106-B7: Monitor de silencio: ping al terminar una carga correcta y alerta si pasan > 36 h; requiere cuenta externa y la decide… — *Pide una cuenta externa para vigilar algo que ya vigila vigilante.yml; y ya no hay carga automática cuyo silencio detectar*
- N9.106-B9: Prueba de idempotencia: ejecutar cada fase dos veces seguidas sobre la muestra y comparar el hash de las tablas — *Ejecutar cada fase real dos veces es caro y la prueba de corte ya comprueba que reanudar no repite ni cambia el resultado*
- N9.106-B11: `contratos` con el vocabulario de ODCS (esquema, calidad, SLA) sin dependencia nueva — *estuvo hecha y nada leía ese contrato: retirada el 22-dic (N9.559)*
- N9.105-3: Lector del volcado mensual de Discogs (CC0) y del volcado de MusicBrainz: estilos y géneros por disco y artista sin… — *Pide bajar y mantener volcados mensuales grandes para afinar como mucho 1.327 discos (7,2 %) cuando el objetivo ya se cumple; Discogs ya se pregunta disco a…*
- N9.105-4: Juez LLM por lotes en la Action (clave del plan, sin API de pago): entrada = artista, título, etiquetas por fuente y… — *Gastaría la cuota del plan en cada carga y el subgénero principal ya acierta el 90,2 %*
- N9.105-5: Modelo «híbrido» en `clasificar.py` (interruptor en `data/clasificacion`, hoy `evidencias` no implementado): regla… — *Depende del juez de Claude, que se descarta; la mejora del estudio (95,8 %) está inflada porque Claude era también quien corregía*
- N9.105-6: Calibración de la confianza del LLM: tabla confianza declarada frente a acierto real, y umbral de abstención elegido en… — *Sin juez no hay confianza que calibrar*
- N9.105-7: Los 1.391 discos sin subgénero (10,7 %): pasarlos por el juez (N9.105-4) y revisar a mano una muestra de 50 de lo que… — *El objetivo de menos del 8 % sin subgénero está cumplido (7,2 %) y depende del juez descartado*
- N9.408: Ampliar el volcado de `universo.py` a las tablas release, release_label, label, language y portada de Cover Art… — *El volcado de ediciones pesa 22 GB y no cabe en la máquina gratuita*
- N9.409: Lectura de fuentes por (fuente, año): cambiar `desde_anio` no invalida las lecturas de otros años y la huella no lleva… — *La huella ya no lleva la fecha; separar por años solo haría falta con 5-10 años y no está pedido*
- N9.410: Registro de lectores por decorador o por tipo (incluidos los radares): añadir un lector de prueba sin editar… — *Añadir una fuente de un tipo conocido ya es solo de ajustes; un tipo nuevo es una línea en LECTORES*
- N9.411: Pruebas de escala del volcado: 100.000 MBID sintéticos sobre el trozo de 80 MB (tiempo del filtro casi constante… — *Es una prueba de tamaño para un crecimiento que no está pedido*
- N9.417: Reseñas desde los enlaces «review» de MusicBrainz: contarlos y convertirlos en reseñas (primero medir cuántos… — *Medido en la base local: entre los 20 sitios más enlazados desde MusicBrainz no hay ninguna revista de reseñas; son tiendas, plataformas y bases de datos…*
- N9.418: Registro de lectores de medios por nombre en `medios` (jsonld, wp_rest, sitemap, selectores): una revista nueva se… — *Montar un sistema de lectores por configuración para dos revistas que aún no se usan; primero decidir N9.509*
- N9.419: Búsqueda inversa por rango de años (`desde_año/hasta_año`), cola de histórico separada de las novedades y… — *Colas y versiones de reglas para una búsqueda que hoy da 13 aciertos por carga; con el índice por revista (N9.321) el coste ya no depende del año del disco*
- N9.420: Medidas opcionales de reseñas: un único SPARQL de P444 (valoraciones de Wikidata) en álbumes y recuento en… — *Ya medido: Wikidata tiene nota de solo 42 álbumes de 2025 en adelante; y el modelo de lenguaje sobre 50-100 casos no llega a ninguna pantalla*
- N9.421: Módulo `agregados.py` genérico (sello, artista, familia) que reutiliza `nota_agregada` y `cobertura_resenas`, con su… — *Un módulo genérico para una lista que no existe, que reutiliza una nota que no se publica*
- N9.427: Peso de etiqueta por votos (`min_weight` al estilo beets) en clasificar, medido sobre las 278 filas de la muestra sin… — *El estudio ya probó pesos aprendidos y dieron el mismo acierto*
- N9.428: Medir `llama-bench` con Qwen3-1.7B Q4 en el runner (5 min) sobre 100 etiquetas, solo si el filtro de embeddings deja… — *Solo tenía sentido si quedaban etiquetas sin resolver y hay 0 pendientes*
- N9.430: artistas: la discografía y la ficha guardadas se leen sin edad (no depender de la caché HTTP de 20 h para reanudar) y… — *Ya no hace falta: lo guardado se lee por su fecha y no por la caché de 20 h, hay minutos por subpaso, y el tope de 2.000 biografías sobra porque solo 2.518…*
- N9.431: artistas: relleno de los que no estén en el volcado con `release-group?artist=…&type=album|ep` (menos páginas que el… — *Optimizaba las consultas a la API cuando eran 12.500. Con el volcado, la última ejecución hizo 87 peticiones para todas las fichas. No compensa más código*
- N9.432: Punto de control por fase con ritmo propio: `cada_minutos` por fase (la caché de artistas pesa 16 MB: subirla cada 30… — *Pensada para una fase de horas. Con el volcado la segunda ejecución duró minutos y se sube como mucho un par de veces por fase. Ritmo por fase no existe y no…*
- N9.435: `scripts/comprobar_salidas.sh`: receta de 2 minutos para comprobar las fases de salida sobre los datos reales (worktree… — *Pruebas ya hace lo mismo en GitHub con los datos reales en cada envío*
- N9.443: TTFB de GitHub Pages desde 3 regiones (index.html e inicio) y decisión sobre Cloudflare Pages (límite de 20.000… — *Cloudflare Pages admite 20.000 ficheros y la web tiene más de 75.000, así que la medida no puede cambiar la decisión*
- N9.444: Comprobar bfcache con Chrome real (navegar atrás/adelante) y registrar el resultado y la fecha como dato. — *Apuntar una comprobación de un día no vale de nada: volver con «atrás» dentro de la web ya se prueba en cada envío*
- N9.448: Documentar y comprobar la decisión «no se reparte MusicBrainz en varios runners» (el límite de 1/s es del proyecto, no… — *Nadie reparte MusicBrainz en varias máquinas y semanal.yml no tiene reparto; basta una línea en el documento de arquitectura, recogida en el resumen nuevo*
- N9.457: Unir la rama del la carga `worktree-agent-a82d62c92fe758baa` (huella de entradas, intentos, `ejecutar_fase`, prueba de… — *La rama vieja (33a07e6b6 y db12dbb4c) parte de un la carga que ya se reescribió; lo útil, la huella por fase, va en N9.477. relevo.md ya no dice que se unió*
- N9.458: Regla de `validar` `tareas_hechas_con_evidencia`: vigila (aviso) mientras haya hechas sin prueba y bloquea al llegar a… — *Ya lo hace una prueba en cada envío; repetirlo en la validación de datos no detecta nada más*
- N9.459: Hypothesis en 3-4 funciones puras (normalización de artista y título, fechas, clave de disco, `mes_de`) con… — *Añade una librería para probar cuatro funciones que ya tienen casos en tests/test_util.py. No hay ningún fallo conocido que hubiera cazado; el de los guiones…*
- N9.462: `vigilante.yml` abre o actualiza un Issue por alarma (etiqueta `vigilante`, idempotente) y lo cierra al resolverse. — *El vigilante ya comenta en la petición 30 y sale en rojo; una incidencia por alarma es otra bandeja más que mirar*
- N9.463: `datacontract lint` del bloque ODCS de `contratos` y decisión sobre subir de ODCS 3.1 a 3.2.0 (nota con las… — *El bloque ODCS no lo usa la carga; comprobarlo con otra herramienta o cambiar de versión no mejora ningún dato*
- N9.465: Limpieza de tareas según los informes (sin borrar historia): anular N9.102-2.10 (918 agregadores: son 15), borrar… — *Lo hace este barrido con las 837 tareas*
