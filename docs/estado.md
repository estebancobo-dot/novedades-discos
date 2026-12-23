# Estado del proyecto

Escrito solo el 2026-12-23 04:53 UTC (proceso y validación: `python -m scraper.estado`). Última validación: 2026-12-23T04:53:49+00:00.

## Cuánto está hecho

- **Requisitos**: 344 de 372 en verde (**92 %**) · 🟡 aviso 13 · 🔴 fallo 10 · ⚫ sin comprobar 5
- **Tus peticiones del chat**: 157 de 229 cumplidas (**69 %**); 47 pendientes, 25 sin nada que las compruebe y 1 rechazada por una regla tuya
- **Fases de la web**: W1 20/20 · W2 18/20 · W3 3/3 · W4 2/2 · W5 5/5 · W6 5/5 · W7 8/9 · W8 18/18 · W9 9/9 · W10 7/7 · W11 5/5 · W12 35/36 · W13 10/10 · W14 19/19 · W15 8/8 · W16 4/4 · W17 5/5 · W18 3/3 · W19 8/8 · W20 7/7 · W21 2/2 · W22 0/1 · W23 2/3 · W24 4/4 · W25 3/4 · W26 3/3 · W27 22/22

## En marcha

- Nada. Último proceso de datos terminado el 2026-12-23 04:12 UTC. El siguiente se lanza a mano (cada día se retoma solo lo que quede a medias).

## Qué falta para terminar

**54 tareas abiertas** (la lista entera, por orden, en `docs/tareas.md`). «A medias» = hecha en parte, o hecha y a la espera de verla en una carga o en la web.

| Bloque | Sin empezar | A medias |
|---|---:|---:|
| 1. Fotos y rapidez en todas las pantallas | 0 | 4 |
| 2. Pantallas y uso frente a las mejores webs de música | 0 | 3 |
| 4. Que una carga no pierda datos ni publique algo peor | 0 | 5 |
| 5. Discos y géneros correctos y completos | 0 | 17 |
| 6. Lo que pediste: sellos, búsqueda y ponerse al día sin cargas enormes | 0 | 1 |
| 8. Calidad de los datos, después | 0 | 13 |
| 9. Orden interno, lo último | 3 | 2 |
| 10. Esperan una decisión tuya | 6 | 0 |

## Qué está mal ahora mismo

- 🔴 R26: Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, tipo, fuentes, reseñas (web + nota), enlaces — lo arregla N9.321 (lleva 6 validaciones seguidas en rojo)
- 🔴 M5: Preguntas y explicaciones no técnicas — **sin tarea que lo arregle**
- 🔴 C1: Página propia que se puede compartir (hoy es una ventana con #id) — **sin tarea que lo arregle** (lleva 3 validaciones seguidas en rojo)
- 🔴 J2: Primera frase de cada reseña — **sin tarea que lo arregle** (lleva 4 validaciones seguidas en rojo)
- 🔴 X49: «Lo mejor» del año está ponderado por número de reseñas: un disco con 1 reseña solo va por encima de uno con 3 o más si tiene mejor nota — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 X140: N9.95 (B1 y B2): abrir directamente ?artista= pide solo base.json y el fichero del artista (que lleva sus discos), sin inicio.json ni los años de discos; al salir del artista se baja el inicio y se pinta el listado; cada artista tiene una página estática a/<clave>.html con título, og:title, descripción y la lista de sus discos — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 X142: N9.97: sitemap.xml lista todas las páginas estáticas a/<clave>.html de artista (y robots.txt lo señala) y «Compartir» en la página de un artista comparte esa dirección estática — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 X250: N9.99: la cabecera del artista dice el tipo de año (grupo: formado; persona: nacimiento), los años y el número de la discografía conocida, y enlaza a MusicBrainz, Deezer (solo con dato) y el lugar en el mapa (solo con ciudad), todos ≥ 44 px; sin foto de Deezer, o si no carga, sale un monograma y no un hueco — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 X160: N9.102-4.9: la primera pantalla baja un inicio.json de ≤ 150 KB comprimidos (las últimas semanas y lo próximo); el resto de la ventana de inicio llega después, en silencio, de inicio_resto.json — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)
- 🔴 P15: Cada fuente activa aporta algo propio (discos que ninguna otra tiene) y su lectura llega al inicio de la ventana; si no, se avisa para decidir si se apaga o se amplía — lo arregla N9.572 (lleva 6 validaciones seguidas en rojo)

## Fuentes de artistas

Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).

- 🟢 **MusicBrainz**: 11996 de 13926 fichas con país de origen (86,1 %) · última carga: 1850 peticiones, 1 errores
- 🟢 **ListenBrainz**: 11690 de 12658 artistas con oyentes (92,4 %) · última carga: 147 peticiones, 0 errores
- 🟢 **Deezer**: 12375 de 15513 artistas con seguidores (79,8 %) · última carga: 11943 peticiones, 0 errores
- 🟢 **Wikidata**: 2216 de 2566 biografías con texto (86,4 %)
- 🟢 **TheAudioDB**: 1609 de 7469 artistas con género o estilo (21,5 %)

## Tus peticiones pendientes

- Q009 (mensaje 1): Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, reseñas, enlaces); los EP se descartan — falta R26
- Q015 (mensaje 1): Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con AOTY — falta M1
- Q016 (mensaje 1): Plan corto antes de programar y un commit por fase — falta R34
- Q018 (mensaje 2): Preguntas y explicaciones sin tecnicismos — falta M5
- Q027 (mensaje 13): Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) — falta R46
- Q038 (mensaje 32): No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) — falta P4
- Q042 (mensaje 43): Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad, IA, UX y estado del arte, todo automático sin gastar — falta R38
- Q043 (mensaje 47): Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? — falta P4
- Q046 (mensaje 52): Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) — falta P4
- Q051 (mensaje 57): Saber cómo entran los discos nuevos cada semana y que no se pierden — falta R44
- Q052 (mensaje 57): Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) — falta P4
- Q053 (mensaje 59): Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada — falta P4
- Q061 (mensaje 80): ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensifier (80–82) — falta R44
- Q068 (mensaje 85): Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados — falta R47
- Q070 (mensaje 85): Cómo se decidieron los géneros y subgéneros — falta R46
- Q073 (mensaje 88): Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) — falta R46
- Q095 (mensaje 143): ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del plan al 75 % semanal y 68 % de contexto) — falta N3
- Q114 (mensaje 204): Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lupa (solo búsqueda): arreglarlo; auditar con rigor todo el sistema y algoritmia de carga de datos, fase por fase: qué fases hay, qué estudio del arte, qué herramientas, webs, APIs, frameworks e IAs se usan; y decidir yo cómo seguir sin que el usuario tenga que elegir — falta N0.19
- Q115 (mensaje 205): Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia, tolerancia a fallos y modelos se usan; cómo saber cuántos discos se publican en el mundo cada día, cuáles nos aplican y de ahí información normal, críticas e información especialista — falta N0.19
- Q163 (mensaje 324): Persistencia en ficheros de texto guardados en git en 2026 es absurda; los cambios explicados son cosméticos, no profundos ni profesionales; exige análisis a fondo de la parte de datos nueva — falta N9.101
- Q166 (mensaje 335): La web nueva: ¿está terminada y en main? Siguen tardando las imágenes en listados, ficha (álbumes similares), artistas, y al recargar sigue el parpadeo — falta N9.104
- Q170 (mensaje 362): En móvil la web sigue mal: el listado tarda con scroll rápido y las portadas tardan en cargar; los álbumes similares salen tarde, lentos y pequeños; la foto redonda del artista y la discografía salen muy pequeñas; hay parpadeo y la navegación no es fluida — falta N9.111, N9.114, N9.120
- Q172 (mensaje 374): Que la web cargue rápido y navegue fluida: imágenes lentas en cualquier página, recarga mala; saber si lo hecho ya está subido — falta N9.120
- Q175 (mensaje 418): Parar la carga y relanzarla con el arreglo; saber por qué hay fallos tan grandes en producción desde hace 3 semanas y que dejen de pasar — falta N9.476
- Q176 (mensaje 419): Pruebas de integración y validación de todo, como un producto profesional — falta N9.476
- Q177 (mensaje 420): No depender de una carga larga cada vez que hay algo nuevo: poder trabajar de otra forma — falta N9.477
- Q179 (mensaje 423): Que copiar a la web las portadas de fuera y crear las miniaturas sea automático, sin tener que pedírselo — falta N9.481
- Q190 (mensaje 436): Que aguante años de artistas, álbumes e información y entidades nuevas, en velocidad, búsqueda y cargas — falta N9.324, N9.327
- Q191 (mensaje 437): Con 20 años de discos: filtrar 2014 por género y ordenarlo, un listado de sellos y una búsqueda como la de Spotify o Tidal — falta N9.492
- Q193 (mensaje 439): La portada parpadea y no carga al bajar; todas las imágenes van lentas; navegación mala y lenta — falta N9.481
- Q196 (mensaje 442): Revisar al completo los registros de los workflows de datos — falta N9.499
- Q197 (mensaje 444): Las fotos salen lentas al bajar rápido y al abrir fichas; al recargar sigue el parpadeo — falta N9.500
- Q198 (mensaje 444): Revisar en detalle cada fichero del código subido y saber por qué se llenan los recursos de GitHub — falta N9.500
- Q199 (mensaje 445): Cuántos ficheros hay, si están revisados uno a uno por bloques funcionales y unidos a tareas; las imágenes se han rehecho más de 20 veces — falta N9.500
- Q203 (mensaje 451): Que las imágenes vayan bien en todas las pantallas, no solo en el listado — falta N9.500
- Q204 (mensaje 452): El listado y el resto de pantallas tardan en cargar: auditoría de todas — falta N9.500
- Q205 (mensaje 453): No arreglar a medias ni improvisar: auditoría completa con causas, opciones y mejoras antes de tocar — falta N9.500
- Q208 (mensaje 460): Revisar los pantallazos y las webs accesibles y resolver el tema de las imágenes al completo, de una vez — falta N9.503, N9.531
- Q211 (mensaje 464): Revisar código, pantallas propias, webs accesibles y pantallazos, mezclarlo todo y cerrar la carga de imágenes. Su móvil: Google Pixel 9a, Chrome o Brave, 5G o WiFi — falta N9.503
- Q215 (mensaje 469): Nada a medias: si GitHub no puede guardar todos los ficheros al crecer, buscar otra solución — falta N9.503, N9.492
- Q216 (mensaje 470): Sí a los repositorios de portadas de 2025 y 2026; y saber si Deezer deja copiar sus portadas a una web sin ánimo de lucro — falta N9.503
- Q217 (mensaje 476): Sí a la copia completa; qué queda para cerrar las imágenes, si se usa lo más moderno o algo hecho a mano, si se puede acelerar y si se han mirado todas las alternativas — falta N9.503
- Q218 (mensaje 477): Lanzar en paralelo todas las tareas del bloque de imágenes, si se puede — falta N9.503
- Q220 (mensaje 479): No trabajar en más años que los del catálogo: no lo ha pedido — falta N9.503
- Q222 (mensaje 484): Quitar la actualización diaria hasta que la aplicación esté completa y terminada — falta N9.562
- Q224 (mensaje 488): Saber si es cierto lo de las tareas descartadas y repetidas (487: cómo se llegó a esa conclusión) — falta N9.101
- Q225 (mensaje 489): Dejar la base de datos para más adelante, seguir en paralelo con las tareas que toquen y saber el estado: workflows, logs por revisar, ramas y qué hay en la web — falta N9.101
