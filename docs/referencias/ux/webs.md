# Estado del arte UX: webs de reseñas, agregadores y descubrimiento musical (21-dic-2026)

Informe para «Cara A». No repite lo ya analizado en `docs/web.md` (AllMusic, AOTY, RYM, Metacritic, Musicboard, NMT, Pitchfork-capturas, ListenBrainz-capturas, ADM, Bandcamp Daily-capturas). Aquí se añade lo nuevo y lo que no estaba.

## 0. Cómo se hizo y qué límites tiene (leer primero)

Tres niveles de fiabilidad. Cada dato lleva uno:

- **[L] Leído**: página abierta hoy con WebFetch (la herramienta resume la página; no da CSS ni capturas, así que **no hay medidas de tipografía ni colores**).
- **[B] Buscador**: solo titular/resumen de resultados de búsqueda (con su URL). Fiable para hechos de prensa, no para diseño.
- **[M] Memoria**: lo que yo sé de antes. Va marcado y **no es prueba**.

**No leídos (bloqueo o error; no se saltó nada, no se usaron intermediarios):**

| Sitio | Qué pasó | Estado |
|---|---|---|
| Pitchfork (`/reviews/albums/`) | La herramienta no permite abrir ese dominio | **No leído** (solo [B] de prensa y las capturas de `docs/web.md`) |
| Genius | Herramienta no permite el dominio | **No leído** |
| Discogs (búsqueda) | HTTP 403 | **No leído** (solo [B] de su ayuda) |
| Last.fm (álbum y novedades) | HTTP 402 | **No leído** (solo [B] de su página Pro) |
| NME | HTTP 403 | **No leído** |
| Everynoise | HTTP 403 | **No leído** (solo [B] de prensa 2024) |
| Metal Archives, Sputnikmusic, Metal Injection | HTTP 403 | **No leídos** |
| Bandsintown | HTTP 403 | **No leído** |
| MusicBrainz | Pantalla «Verifying your browser» | **Parado** (es un desafío anti-bots; no se intentó pasarlo) |
| ListenBrainz | Devolvió solo el título (carga por JS) | No leído en directo; [B] + capturas previas |
| Bandcamp Discover | «A required part of this site couldn't load» (JS) | No leído en directo; [B] |
| Resident Advisor reseñas | Solo menú y pie, sin listado (JS) | Parcial |
| Goodreads | Página vacía | **No leído** |
| Axios (artículo Pitchfork) | 403 | Solo [B] |

**Leídos de verdad [L]:** Stereogum (reseñas), Bandcamp Daily (Album of the Day), Boomkat (novedades y ficha), The Quietus (un artículo; la URL de listado no devolvió listado), Angry Metal Guy (reseñas), Setlist.fm (portada y página de artista), Songkick (portada), Letterboxd (ficha), Hacker News, Metacritic (devuelve videojuegos: la URL de música redirige, ya anotado en `docs/web.md`).

## 1. Ficha por web

### 1.1 Pitchfork — no leído en directo

| Aspecto | Dato | Nivel |
|---|---|---|
| Muro | Muro de pago desde 20-ene-2026: 5 $/mes o 50 $/año; sin pagar, **4 reseñas al mes**; noticias, listas y reportajes siguen gratis. Pagar da comentar, **puntuar discos (nota de lector)** y archivo de +30.000 reseñas | [B] https://axios.com/2026/01/20/pitchfork-subscription-reader-scores-comments (resumen en buscador); https://www.skiddle.com/news/all/Pitchfork-launches-new-subscription-service-introducing-reader-scores-and-commenting/61180/ |
| Pantallas (listado, reseña, nota en círculo, píldoras de sección, 2 col. en móvil, banda de suscripción) | Ya medido por capturas | `docs/web.md` (capturas 28-nov y 12-dic) |
| Lo que se sabe de memoria | Nota decimal 0–10, «Best New Music» como sello | [M] |

Lectura: su muro es el mejor ejemplo de **qué NO hacer si quieres retener**: la gente va a otros sitios. Nuestro modelo (sin cuentas, sin muro, enlaza a la fuente) es la ventaja.

### 1.2 Stereogum — leído [L] https://www.stereogum.com/category/reviews/

- **Listado**: columna única cronológica inversa; cada fila = etiqueta de categoría (Album Of The Week, Premature Evaluation, The Anniversary…), titular, fecha (no siempre), miniatura cuadrada, nº de comentarios en algunas. Barra lateral con las 7 subcategorías.
- **Paginación**: botón «Older» + **«Jump to» mes/año** (2026 a 2006). Útil: salto directo a una fecha.
- **Filtros**: ninguno; solo categorías.
- **Menú**: panel desplegable con 5 grupos (New Music, Columns, Interviews, Reviews, Lists).
- **Dinero**: «Subscribe», «Log In», «Gift Subscriptions», «Tip Jar»; en la página leída no hay muro visible sobre las reseñas.
- **Estilo/densidad**: blog editorial; baja densidad (una pieza por fila). Móvil: no comprobado.
- **Adoptar**: «Jump to mes/año». **Descartar**: sin filtros ni datos estructurados (no sirve para descubrir).

### 1.3 Bandcamp Daily — leído [L] https://daily.bandcamp.com/album-of-the-day

- «Album of the Day»: **«1 to 30 of 2429»** (contador + 30 por página), cada ítem = portada, etiqueta, fecha, título «Artista, Álbum». Paginación solo «Older posts» (`?page=2`), sin números.
- Bloques de enlaces antes del listado: listas «Best of» por año (2026→2016) y por género, **«Franchises» (17 series: Acid Test, Hidden Gems, Shortlist…)** y **25 géneros**.
- Sin muro ni suscripción mencionados (cookies modal ya anotado en `docs/web.md`).
- **Adoptar**: contador «N de M» visible; series/«franquicias» con nombre propio como colecciones editoriales (ya tenemos «Lo mejor»). **Descartar**: paginación solo «Older» sin salto.

### 1.4 Bandcamp Discover — [B]/[M] (no cargó)

| Dato | Nivel |
|---|---|
| Vistas predefinidas: más vendidos, recién llegados, recomendados por artistas; idea de «hojear cajas de discos» | [L] blog 2012 https://blog.bandcamp.com/2012/06/07/behold-the-glory-of-the-discoverinator/ |
| 2015: filtro por género, lugar y formato en la app | [B] https://blog.bandcamp.com/2015/07/07/app-update-browse-by-genre-location-and-format/ |
| Pedían combinar etiquetas (2012); hoy se combinan (según guías, no comprobado en vivo) | [L] comentarios del blog / [B] |
| Reproductor integrado en la tarjeta | [L] blog 2012; hoy no comprobado |

Adoptar: **combinar filtros** y vistas con nombre («recién llegados», «más escuchados»). Estilo móvil: no comprobado.

### 1.5 Discogs — no leído [B]

- Página de lanzamiento: lista de pistas, créditos, botones de mercado («Shop Now», «Sell a copy»); la ficha **«Master»** agrupa todas las ediciones (país, sello, nº de catálogo, formato, año); dato comunitario «tengo/quiero» y nota. [B] https://support.discogs.com/hc/en-us/articles/360005055373 y https://www.firecrawl.dev/alexandria/agents/providers/discogs-com (esta última es de terceros).
- De memoria [M]: muy denso, mucho texto; gratis con cuenta para el catálogo, ingresos por comisión del mercado.
- **Adoptar**: idea «Master + ediciones» (un disco, varias ediciones: ya lo tenemos como disco con versión de lujo, revisar). **Descartar**: densidad de tablas en móvil.

### 1.6 MusicBrainz / ListenBrainz — parado / [B]

- MusicBrainz: desafío anti-bots → **parado, no leído**. 
- ListenBrainz «Fresh Releases»: rediseño dic-2023 con filtros por tipo (Álbum, Single, Remix…) combinables **en columna lateral junto a la parrilla**, interruptor «ocultar sin portada», **desplazamiento pasado/futuro en una sola línea de tiempo** (sin botones «nuevos/próximos»), sección «Para ti» según tus escuchas, **feed Atom/RSS en beta** [B] https://blog.metabrainz.org/?p=9832 y https://community.metabrainz.org/t/syndication-feeds-atom-rss-now-out-for-beta-testing/726559. Capturas anteriores en `docs/web.md`.
- Hay un error conocido: los «Varios artistas» ensucian la lista [B] (PR LB-1264 en GitHub).
- **Adoptar**: «ocultar sin portada» (ya tenemos algo parecido), línea de tiempo pasado/futuro, RSS. **Descartar**: panel lateral en móvil (ya se vio que es mala idea ahí).

### 1.7 Last.fm — no leído [B]

- Pro: 4,99 $/mes o 49,99 $/año; quita anuncios (salvo vídeo de terceros), estadísticas avanzadas, editar scrobbles, insignia [B] https://www.last.fm/pro/benefits (sin fecha, puede haber cambiado).
- Estructura de álbum y novedades: no comprobado (HTTP 402). De memoria [M]: ficha con oyentes/reproducciones, etiquetas, wiki, «similares».
- **Adoptar**: idea de etiquetas como chips que enlazan al género. **Descartar**: scrobbling (requiere cuentas).

### 1.8 NME, The Quietus, Resident Advisor

| Web | Dato | Nivel |
|---|---|---|
| NME | Reseñas con estrellas (de memoria); web no abierta (403) | **No leído** / [M] |
| The Quietus | Artículo «Music of the Month» (lista de elecciones: artista, *título* en cursiva, (sello), párrafo, autor) + lista de novedades Bandcamp del día agrupada en EPs/Singles, LPs, Recopilaciones. Sin filtros ni paginación. **Insignia «Subscribers»** en contenidos de pago (podcasts, playlists, ensayos), «tQ Subscriber Plus», prueba gratis de 30 días, petición de donativos; el artículo en sí es gratis | [L] https://thequietus.com/reviews/albums/ (resultó ser un artículo de mayo de 2020 con pie de 2026) |
| Resident Advisor | Menú Reviews con pestañas **Overview / RA Recommends / Albums / Singles**; enlace a `/pro` sin explicar; **desde sep-2019 las reseñas no llevan nota numérica** | [L] https://ra.co/reviews/albums ; [B] https://ra.co/news/44363 |

Adoptar (RA): la **pestaña «Recomendados»** como filtro editorial separado de «todo». Quietus: agrupar por tipo (EP/LP/recopilación) en el listado del día.

### 1.9 Boomkat — leído [L] https://boomkat.com/new-releases y https://boomkat.com/products/ok-computer

La más interesante de todas para nuestro «listado de novedades»:

| Pantalla | Qué hay |
|---|---|
| Novedades | Cabecera con **pestañas de formato** (Todo/Descarga/Vinilo/CD/Casete/Otros) y **conmutador parrilla/lista**. Resultados **agrupados por fecha** («Today», «19th December 2026»…). Cada ítem: portada, etiqueta «Reissue»/«Back in Stock», artista, título, sello, género (todos enlazados), **frase de reseña breve o «No review currently available»**, formato, botón Buy |
| Filtros | Formato; **Género/Artista/Sello/Estilo con «See all» y índice A–Z**; rango de fechas (7 días, 4 y 6 semanas); calidad de descarga; disponibilidad; tipo (reedición, banda sonora, recopilación…); **«Excluir sin reseña»**, Recomendado, Clásico, Exclusivo, «Álbum de la semana». Botones «Apply filters» y «clear all filters». **«Showing 50 out of 1498»**, «Back to top» |
| Ficha | Migas Home > Artista > Disco; sello, géneros, nº de catálogo, fecha; **selector de formato con precio**; lista de pistas numerada con duración y compra por pista; «Play all / Add to queue»; reproductor y «crate» (cesta) globales; bloques «Más de artista», «Más del sello», «Más como esto», «Gente que también compró» |
| Dinero | Es una tienda: gratis para mirar, se paga el disco; sin muro |

- **Adoptar**: agrupar por día/semana con cabecera; **«Excluir sin reseña»**; «Recomendado/Álbum de la semana» como filtro; contador «Mostrando 50 de 1.498»; nº de catálogo y sello como datos de la ficha; bloque «Más del mismo sello». 
- **Descartar**: precio, cesta y compra (no somos tienda); reproductor global con cola.
- Móvil: no comprobado.

### 1.10 Angry Metal Guy — leído [L] https://www.angrymetalguy.com/category/reviews/

- 10 reseñas por página; ítem = miniatura, «Banda – Álbum Review», autor + fecha, **etiquetas de género**, nº de comentarios (6–103), extracto y lema. **El listado no muestra la nota**; la escala (0,5 «Unlistenable» a 5,0 «Iconic», saltos de 0,5) está en la barra lateral.
- Paginación numerada con **página 945** (se ve la profundidad del archivo), «Next».
- Lateral: buscador, «entrada al azar», «Record o' the Month», contador «Score Safety», suscripción por correo, nube de etiquetas.
- Sin muro. 
- **Adoptar**: **clave de la escala siempre visible** (qué significa cada nota), botón «al azar». **Descartar**: nube de etiquetas, nota oculta en el listado (nosotros sí la mostramos).

### 1.11 Metal Archives, Metal Injection, Sputnikmusic — no leídos

| Web | Dato | Nivel |
|---|---|---|
| Metal Archives | Fichas de banda con **estado** (activa, separada…, 6 valores); encuesta anual de usuarios «top 10» con foco en discos aún sin reseñas. Columnas de «próximos álbumes»: **no comprobado** | [B] https://metal-archives.com/news ; resto no leído |
| Sputnikmusic | Escala de 5 con saltos de 0,1 (redacción) y 0,5 (usuarios); rankings de usuarios ponderados por actividad e intervalo de confianza; Metacritic usa sus reseñas ×20 | [B] https://en.wikipedia.org/wiki/Sputnikmusic y https://www.sputnikmusic.com/blog/?p=23355 (blog de usuario) |
| Metal Injection | No leído; nada fiable | — |

Adoptar (Sputnik): **ponderar por nº de valoraciones** al ordenar «Lo mejor» (no dejar que un 5/5 con 1 voto suba). Metal Archives: estado de artista (activo/separado) como dato opcional.

### 1.12 Everynoise — no leído [B]

- Mapa de géneros de Spotify; **desde feb-2024 es una foto estática** (su autor fue despedido; no se actualiza) [B] https://techcrunch.com/2024/02/12/every-noise-shut-down-spotify-layoffs ; la API pública de Spotify no permite listar novedades por género (según prensa, [B]).
- Lección: **no depender de una API de un tercero** para novedades; nuestra cadena de fuentes propias es más estable.
- Descartar: mapa 2D (inusable en móvil, [M]).

### 1.13 Genius — no leído. Solo [M]: ficha con letras y anotaciones; mucha publicidad. **Descartar** (letras: derechos y fuera de alcance).

### 1.14 Setlist.fm — leído [L] https://www.setlist.fm/ y página de artista

- **Portada**: buscador grande con contadores (10,8 M setlists, 487,6 k artistas…), bloques de 10 filas (Populares, Próximos eventos, Ediciones recientes), **índice A–Z de artistas y salas**, «Recent Events» por fecha (Hoy… hace 7 días), **tema Auto/Oscuro/Claro** seleccionable. Muy denso, texto con enlaces, sin casi imágenes; cada bloque con «Last updated».
- **Artista**: migas, desambiguación («3 artistas con este nombre»), **filtros plegables con recuento** (Gira, País, Sala, Año, cada uno «Todos (n)»), lista de 10 por página con **paginación numerada (1…116)**, resumen de estadísticas (canciones más tocadas con nº), secciones apiladas sin pestañas.
- Dinero: gratis; tienda y sorteo como banner; anuncios.
- **Adoptar**: **filtros con recuento entre paréntesis**, desambiguación de artistas homónimos, «Última actualización» por bloque, selector de tema claro/oscuro/auto. **Descartar**: densidad de texto sin jerarquía y paginación de 116 páginas.

### 1.15 Songkick y Bandsintown — Songkick leído, Bandsintown no leído

- Songkick [L] https://www.songkick.com/ : portada con enlace «Conciertos cerca de ti» y «Cambiar ubicación» (**ciudad como primer filtro**), **8 teselas de género** (Indie & Alt, Electronic, Hip-Hop, Jazz, Metal, Pop, R&B, Rock), «Tus artistas» (importación de Spotify). Sin filtro de fecha en la portada.
- Bandsintown: 403, no leído. [B] Ambos importan tu biblioteca (Spotify/Apple) para avisarte; **no consta exportación a calendario (.ics) oficial** en ninguno [B] https://www.androidauthority.com/bandsintown-songkick-concert-notifications-3492068/ ; (se dice que Songkick fue comprado por Suno en nov-2025, solo de terceros [B], sin confirmar).
- **Adoptar**: «Próximos» con teselas de género como filtro rápido; nuestro .ics por álbum ya supera a ambos. **Descartar**: ubicación (no aplica a discos).

### 1.16 Letterboxd (analogía fichas/reseñas) — leído [L] https://letterboxd.com/film/parasite-2019/

- Ficha: título, año, título original, director, sinopsis; **pestañas** Reparto, Equipo, Detalles, Géneros, **Estrenos (por país y tipo)**; reseñas populares (~12, con nota, «me gusta», aviso de spoiler); **«Similar films»** (6 pósters, de un proveedor externo); «Dónde ver» (JustWatch); histograma en subpágina; panel «Añadir a tus películas» (visto, nota, me gusta, etiquetas, **privacidad**); **«Mentioned by»**: enlaces editoriales externos.
- Dinero: **Pro** quita anuncios y da estadísticas; el núcleo es gratis. 
- **Adoptar**: «Mencionado por» (= nuestras reseñas externas, ya lo hacemos), **fechas de estreno por tipo** (digital/vinilo), «Similares» pequeños. **Descartar**: histograma (necesita votos de usuarios que no tenemos), cuentas.
- Goodreads: **no leído** (vacío). [M] ficha con distribución de notas y «estanterías»; no se usa.

### 1.17 Hacker News (listado denso) — leído [L] https://news.ycombinator.com/news

- 2 líneas por fila: nº, voto, título + (dominio), y debajo puntos/usuario/hace cuánto/comentarios. 30 por página; **un solo «More»**. Menú de 7 palabras. CSS no medible con la herramienta.
- **Adoptar**: la **fila de 2 líneas** como modo «lista compacta» (ya existe vista tabla/lista), el **dominio de la fuente entre paréntesis** (= nombre de la reseña externa) y «hace N días». **Descartar**: ranking numérico (no es un ranking).

### 1.18 Metacritic — leído [L] https://www.metacritic.com/browse/albums/release-date/new-releases/date

La URL de música redirige a videojuegos (ya sabido). Patrón válido: filtros, orden por nota/usuario/fecha, **25/50/100 por página**, «14.505 resultados», paginación 1…291, **exclusión de títulos con menos de 7 reseñas** (nota de pie). Adoptar: **umbral mínimo de reseñas** declarado en pantalla.

## 2. Comparación por pantalla

### Listado de novedades

| Web | Agrupación | Densidad | Dato clave visible | Contador | Filtros |
|---|---|---|---|---|---|
| Boomkat | por día | media (sello+género+frase) | frase de reseña | «50 de 1498» | muchísimos, con A–Z |
| Bandcamp Daily | cronológica | baja | solo portada y título | «1 a 30 de 2429» | solo menú de géneros |
| Stereogum | cronológica | baja | categoría | no | no (salto mes/año) |
| AMG | cronológica | media | género, autor, comentarios | no | no |
| HN | ranking | **muy alta** | dominio, edad | no | no |
| ListenBrainz | línea pasado/futuro | media | tipo | no | lateral, combinables |
| **Cara A (hoy)** | semana | ver `docs/web.md` | nota, géneros | sí | sí |

### Ficha

Boomkat (nº catálogo, sello, formatos, pistas con duración, «más del sello», «más como esto»), Letterboxd (pestañas, estrenos por tipo, «mencionado por», similares, privacidad), Discogs (master + ediciones), Setlist.fm (estadísticas).

### Búsqueda y filtros

Setlist.fm: buscador como héroe + contadores. Boomkat: filtros con «See all» y A–Z. Setlist.fm: facetas con recuento. Metacritic: umbral de reseñas.

### Calendario de próximos

ListenBrainz (línea única pasado/futuro, RSS), Songkick (teselas de género), Boomkat (preórdenes como menú propio). Nadie de los leídos ofrece .ics oficial; es ventaja nuestra.

### Dinero y muros (resumen)

| Web | Gratis | De pago | Nivel |
|---|---|---|---|
| Pitchfork | noticias, listas, 4 reseñas/mes | 5 $/mes: todo + comentar + notas de lector | [B] |
| Quietus | artículos | «Subscribers» (podcasts, playlists…), prueba 30 días | [L] |
| Stereogum | lectura (en lo leído) | «Subscribe», regalos, propinas | [L] |
| Last.fm | todo lo básico | Pro 4,99 $/mes: sin anuncios, estadísticas | [B] |
| Letterboxd | núcleo | Pro: sin anuncios, estadísticas | [L] |
| Boomkat, Discogs | consulta | compras (Discogs: comisión [M]) | [L]/[M] |
| Setlist.fm | todo | tienda/anuncios | [L] |
| RA | reseñas, sin nota | `/pro` sin explicar | [L] |
| AMG, Bandcamp Daily, HN | todo | donativos/ninguno | [L] |

Tendencia: **los muros se ponen en reseñas** (Pitchfork 2026). Nuestro enfoque «extracto + enlace a la fuente» no replica el texto, así que no compite con ellos; conviene **indicar cuándo una fuente tiene muro** (ver decisiones).

### Móvil

Solo hay datos de las capturas ya analizadas (`docs/web.md`). En esta ronda **no se pudo comprobar el móvil de ninguna web nueva** (la herramienta no ejecuta navegador). Lo único útil: Letterboxd y Boomkat tienen estructura en bloques apilados; Setlist.fm y Quietus son texto denso que se apila.

## 3. Qué NO se ha podido hacer (honesto)

- Sin medidas de tipografía, colores ni tamaños táctiles de ninguna web de esta ronda.
- Pitchfork, Discogs, Last.fm, NME, Genius, Metal Archives, Sputnik, Metal Injection, Bandsintown, Goodreads, Everynoise, MusicBrainz: **no leídos**; lo dicho de ellos es [B] o [M].
- Bandcamp Discover: sin leer en vivo.
- Para completar: capturas del usuario (como ya hizo con AOTY/RYM) de Discogs, Last.fm, Pitchfork actual, Bandcamp Discover y Metal Archives «Upcoming».

## 4. Decisiones propuestas (priorizadas)

| # | Decisión | Qué adoptamos / descartamos | De dónde | Esfuerzo |
|---|---|---|---|---|
| 1 | **Filtros con recuento entre paréntesis** («Rock (214)») y que se actualicen al combinar | Adoptar | Setlist.fm [L] | Bajo |
| 2 | **Filtro «Solo con reseña / Recomendados»** (ocultar discos sin ninguna reseña) y «Destacados» como interruptor | Adoptar | Boomkat [L], RA [L] | Bajo |
| 3 | **Agrupar por día con cabecera** dentro de cada semana («Hoy», «Vie 19 dic») en la vista lista | Adoptar | Boomkat [L] | Bajo-medio |
| 4 | **Contador «Mostrando N de M»** siempre visible, y **«Subir arriba»** | Adoptar | Boomkat, Bandcamp Daily [L] | Bajo |
| 5 | **Clave de la escala** de notas accesible desde cualquier nota (qué es un 7, un 8,5) y **umbral mínimo de reseñas** declarado en «Lo mejor» | Adoptar | AMG, Metacritic [L] | Bajo |
| 6 | **Ponderar «Lo mejor» por nº de reseñas** (intervalo de confianza o mínimo) para que un 9 con una sola fuente no gane a un 8,5 con cinco | Adoptar | Sputnikmusic [B] | Medio |
| 7 | **Salto directo a mes/semana** (selector «Ir a») además de desplazar | Adoptar | Stereogum [L], AOTY (ya analizado) | Bajo |
| 8 | **Marcar con candado/«con registro»** las reseñas de fuentes con muro (Pitchfork 4/mes, Quietus suscriptores) para no frustrar al pulsar | Adoptar | Pitchfork [B], Quietus [L] | Bajo (dato en `data/*.yaml`) |
| 9 | **Ficha: bloques «Más de este sello» y «Más de este género/año»**, y mostrar sello + nº de catálogo si existe | Adoptar | Boomkat [L], Letterboxd [L] | Medio |
| 10 | **RSS/Atom de novedades por género** y mantener el .ics por álbum (ventaja frente a Songkick/Bandsintown) | Adoptar | ListenBrainz [B] | Medio |
| 11 | **Selector de tema Auto/Claro/Oscuro** explícito, si aún no es así | Adoptar | Setlist.fm [L] | Bajo |
| 12 | **Desambiguar artistas homónimos** en búsqueda y ficha («3 artistas con este nombre») | Adoptar | Setlist.fm [L] | Bajo |
| 13 | **Botón «Disco al azar»** en cabecera o en «Lo mejor» | Adoptar | AMG [L] | Bajo |
| 14 | **«Próximos» con teselas de género** como filtro rápido en la parte alta | Adoptar | Songkick [L] | Bajo |
| 15 | **Descartar**: muro/cuentas, nube de etiquetas, mapa de géneros tipo Everynoise, histogramas de votos, precios/compra, letras, ranking numerado tipo HN, panel lateral de filtros en móvil, dependencia de una API de terceros para novedades | Descartar | Pitchfork, AMG, Everynoise, Letterboxd, Boomkat, Genius, HN, ListenBrainz | — |

Orden sugerido: 1-2-4-5 (rápidos y de alto valor), luego 3, 7, 8, 13, 14, 12, 11; después 6, 9, 10.

## Fuentes

Leídas [L]: https://www.stereogum.com/category/reviews/ · https://daily.bandcamp.com/album-of-the-day · https://boomkat.com/new-releases · https://boomkat.com/products/ok-computer · https://thequietus.com/reviews/albums/ · https://www.angrymetalguy.com/category/reviews/ · https://www.setlist.fm/ · https://www.setlist.fm/setlists/radiohead-3bd6bc5c.html (la herramienta describió una página de otra artista; sirve solo como plantilla) · https://www.songkick.com/ · https://letterboxd.com/film/parasite-2019/ · https://news.ycombinator.com/news · https://ra.co/reviews/albums (parcial) · https://blog.bandcamp.com/2012/06/07/behold-the-glory-of-the-discoverinator/ · https://www.metacritic.com/browse/albums/release-date/new-releases/date

Buscador [B]: https://axios.com/2026/01/20/pitchfork-subscription-reader-scores-comments · https://www.skiddle.com/news/all/Pitchfork-launches-new-subscription-service-introducing-reader-scores-and-commenting/61180/ · https://blog.bandcamp.com/2015/07/07/app-update-browse-by-genre-location-and-format/ · https://support.discogs.com/hc/en-us/articles/360005055373 · https://www.last.fm/pro/benefits · https://techcrunch.com/2024/02/12/every-noise-shut-down-spotify-layoffs · https://blog.metabrainz.org/?p=9832 · https://community.metabrainz.org/t/syndication-feeds-atom-rss-now-out-for-beta-testing/726559 · https://ra.co/news/44363 · https://en.wikipedia.org/wiki/Sputnikmusic · https://www.androidauthority.com/bandsintown-songkick-concert-notifications-3492068/ · https://metal-archives.com/news
