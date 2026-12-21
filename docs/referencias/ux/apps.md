# Estado del arte UX: apps móviles y de escritorio de música (21-dic-2026)

**Alcance y honestidad.** Modo standard: 8 búsquedas + 15 lecturas de página. Todo lo de abajo es *LEÍDO* (con URL) o está marcado *MEMORIA* (lo sé de antes, no comprobado hoy) o *NO LEÍDO*.
Las búsquedas web devuelven resúmenes de terceros, no las apps reales: **no se abrió ninguna app**, así que estilos (tipografía, color, densidad) casi todos son *MEMORIA* o *no comprobado*. Muchas fuentes son antiguas (2016-2023); el estado actual (dic-2026) de las apps **no está comprobado**.
Páginas **no leídas** (HTTP 403 del acceso, no captcha; no se intentó saltar nada): ghacks (YouTube Music cuadrícula), phonearena (Deezer Home/Explore, solo vi el resumen del buscador), plex.tv (blog Plexamp gratis), discogs.com/about/news (app nueva 2025), albumoftheyear.org/changelog. support.spotify.com y support.bandcamp.com dieron 404 (URL mal puesta). No leí robots.txt de cada sitio; solo se hicieron lecturas sueltas de páginas públicas.
Ya cubierto en `docs/web.md` (no se repite): AllMusic, AOTY web, RYM web, guías de usabilidad, frameworks.

## 1. Tabla resumen: pantallas equivalentes a las nuestras

| App | Novedades | Ficha disco | Artista | Búsqueda/filtros | Biblioteca personal | Descubrimiento | Gratis / de pago |
|---|---|---|---|---|---|---|---|
| Spotify | Home/Browse (MEMORIA) | Página álbum (MEMORIA) | Página artista (MEMORIA) | Filtros dinámicos en Biblioteca (leído) | «Your Library»: filtros, orden, cuadrícula, 4 fijados (leído) | Home, Browse (MEMORIA) | Biblioteca gratis; descargas = Premium (leído) |
| Apple Music | «Listen Now» 1.ª pestaña; Browse con Géneros/Moods/Charts (leído) | no comprobado | no comprobado | Búsqueda con ámbito «Apple Music / biblioteca» (leído, criticado) | Pestaña Library (leído) | Listen Now, Browse | Todo requiere suscripción (MEMORIA) |
| Bandcamp app | Feed de seguidos (leído) | no comprobado | no comprobado | no comprobado | Colección + Wishlist + Descargas + Playlists (leído) | Feed «como radio de gente en quien confías» (leído) | Escuchar gratis con límites (MEMORIA); comprar = colección |
| Qobuz | «New Releases», Álbum de la semana, Qobuzissime (leído) | no comprobado | no comprobado | Buscar por sello y por premio (leído) | no comprobado | Discover: «Editor's Picks» (humano) + «For You» (algoritmo) (leído) | De pago (MEMORIA) |
| Tidal | Home con mixes y editorial (leído, fecha dudosa) | no comprobado | no comprobado | Explore: géneros, moods, HiRes/Atmos (leído) | Collection (MEMORIA) | Explore, Tidal Rising (leído) | De pago (MEMORIA) |
| Deezer | Explore = música nueva curada (leído, solo resumen) | no comprobado | no comprobado | no comprobado | no comprobado | Home + Flow infinito (leído) | Home/Explore para todos (leído) |
| YouTube Music | Explore (MEMORIA) | — | — | — | Library | Home, Samples (MEMORIA) | Gratis con anuncios (MEMORIA); sin leer |
| Last.fm | — | Página de álbum web | Página artista | — | Scrobbles + «Library Explorer» por fechas (leído, 2012-2015) | Recomendaciones | Gratis (MEMORIA) |
| Discogs app | — | Release | — | Escáner de código de barras junto a búsqueda (leído) | Colección + Wantlist con filtros y valor (leído) | Marketplace | Gratis; compra de discos (leído) |
| Musicboard | — | Página con nota media (leído) | — | — | Diario con fecha+estrellas+reseña, listas (leído) | Social, algo | Gratis (leído); fallos reportados (leído, anecdótico) |
| Letterboxd (analogía) | — | — | — | — | Diario/listas (MEMORIA) | — | Gratis + Pro (MEMORIA, no leído) |
| RYM | **No encontré app oficial** (leído) | — | — | — | — | — | Solo web; terceros: Rate.fm (antes Wavelength), iOS |
| AOTY app | iOS/iPad/Apple TV (leído en AlternativeTo, flojo) | — | — | — | — | — | no comprobado |
| Shazam | Charts | Historial de lo identificado (leído) | — | Identificar escuchando | Historial sincronizado; lista «My Shazam Tracks» (leído) | Charts | Gratis; canciones completas requieren Apple Music (leído) |
| Roon | Discover = «revista diaria» (leído) | Ricas, con créditos (MEMORIA) | Ricas (MEMORIA) | **Focus**: filtro multi-parámetro (leído) | Library | Discover, Genres visual (leído) | Suscripción; precios contradictorios en las fuentes |
| Plexamp | — | — | — | — | Biblioteca propia | Mixes y «Sonic Sage» | Gratis básico; Plex Pass 4,99 $/mes (leído, precio quizá viejo) |
| Pitchfork/NME app | Antigua app iOS de revista (leído, vieja) | — | — | — | — | — | No hay app oficial actual encontrada |
| Newsletters | — | — | — | — | — | Ver §3 | MEMORIA, no leído |

## 2. Por app: lo leído, patrón y lo que sacamos

### Spotify (leído)
- Biblioteca 2021: «filtros dinámicos» (álbumes, artistas, playlists, podcasts), filtro «Descargados», orden (alfabético, reciente, creador), **fijar hasta 4** elementos deslizando, **vista cuadrícula** con portadas grandes. Los filtros se combinan y se actualizan según lo que hay. Fuentes: https://newsroom.spotify.com/2021-04-29/listeners-can-explore-their-spotify-collections-faster-and-easier-with-a-new-your-library-2/ · https://www.macrumors.com/2021/04/29/spotify-updated-your-library-filters-grid-view/
- Escritorio: barra lateral con filtros combinables; el filtro y el orden elegidos se **recuerdan al reiniciar** (resumen de buscador; https://newsroom.spotify.com/?p=23515, no abierto).
- Prueba 2026-ish: filtros personalizados, «Pins» en cuadrícula de 4 columnas, selección múltiple; **solo prueba**, sin fecha (https://androidauthority.com/spotify-your-library-redesign-test-3747093, solo resumen).
- Navegación inferior (Home/Search/Library/Create), oscuro por defecto, verde: *MEMORIA*, no comprobado hoy.
- Adoptar: chips de filtro **combinables y que se recuerdan**; cuadrícula con portadas grandes; fijar favoritos. Descartar: Premium para descargas (no aplica).

### Apple Music (leído solo historia)
- iOS 10 (2016): barra inferior Library, For You, Browse, Radio, Search. iOS 14: «For You»→«Listen Now» primera pestaña. Browse agrupa Géneros, Moods, Charts, Vídeos bajo «More to Explore» (2019). Críticas: el selector «Apple Music / biblioteca» en la búsqueda se olvida y confunde; un revisor pide barra de búsqueda arriba y sección propia de música nueva. Fuentes: https://www.macrumors.com/2016/06/21/apple-music-ios-10 · https://9to5mac.com/2019/03/22/apple-music-browse-tab-redesigned/ · https://9to5mac.com/2020/06/24/ios-14-apple-music/
- Adoptar: **música nueva con sección propia y evidente**. Evitar: ámbitos de búsqueda ocultos (si buscamos en «todo» vs «mi música», que sea visible).
- Apple Music Classical: app aparte para repertorio, con guías «Essentials» y biografías (https://imore.com/music-movies-tv/apple-music/apple-music-classical-support-comes-to-apples-music-id-app). Lección: una app/vista especializada por género si la ficha estándar no sirve; para nosotros, solo mención.

### Bandcamp app (leído)
- Pestañas/ideas: Feed (seguir fans y artistas, «radio programada por quienes respetas»), Colección (compras + wishlist), pestaña Descargas (offline, 2021), Playlists (2023). Fuentes: https://blog.bandcamp.com/2014/01/30/bandcamp-app-now-with-music-feed · https://blog.bandcamp.com/2021/05/21/listen-to-your-bandcamp-collection-offline · https://blog.bandcamp.com/2023/02/22/the-bandcamp-app-now-supports-playlists
- Pulsación larga sobre la portada en la cuadrícula de colección para acciones (leído, misma entrada 2021).
- Adoptar: «Mi música» con **wishlist/pendientes** separada de «ya escuchado». Descartar: feed social (no tenemos usuarios).

### Qobuz (leído)
- Discover mezcla **editorial puro («Editor's Picks») y algorítmico («For You»)**; Release Watch (aviso de lanzamientos de artistas seguidos); «Álbum de la semana» cada viernes; Qobuzissime (premio a 1.º/2.º álbum); páginas por **sello** y por **premio**, búsqueda por sello/premio. Fuentes: https://community.qobuz.com/press-en/qobuz-unveils-its-new-discover-page · https://community.qobuz.com/press-en/qobuz-introduces-label-and-award-pages-a-new-way-to-discover-music · https://www.whathifi.com/au/streaming-entertainment/music-streaming/qobuzs-latest-update-lets-you-search-by-record-label-and-awards
- Adoptar: **«Álbum de la semana» fijo** arriba de Novedades; **filtro/página por sello** (ya tenemos sello en datos? comprobar); separar «Selección nuestra» de «Por tus gustos».
- Descartar: premio propio tipo Qobuzissime (no tenemos equipo editorial).

### Tidal y Deezer (leído, resúmenes antiguos)
- Tidal 2017: Explore con Géneros+Moods y artistas nuevos; Home con editorial que se refresca a diario. Current: Explore filtra por calidad (HiRes, Atmos) y «Tidal Rising» para artistas emergentes (fecha dudosa). Fuentes: https://www.engadget.com/2017/07/20/tidal-redesigned-app-music-discovery/ · https://tech.yahoo.com/audio/articles/tidal-review-115808836.html
- Deezer: separó **Home (para ti, Flow)** y **Explore (música nueva curada)** en móvil, para todos los usuarios. Fuente: https://www.phonearena.com/news/deezer-update-home-explore-tabs_id150085 (solo el resumen del buscador; página no leída 403).
- Patrón común: **dos mundos: «lo mío» y «lo nuevo»**. Nuestro Novedades/Mi música ya lo hace; mantener.
- Adoptar: «Emergentes» como sección (no tenemos popularidad fiable: solo con criterio de datos propio). Descartar: filtros por calidad HiRes (no aplica).

### YouTube Music (casi no leído)
- Solo: «cuadrícula que enfatiza la portada» 2023 (título del resultado; página 403, no leída). Home/Samples/Explore/Library: *MEMORIA*. No sacar conclusiones.

### Last.fm y Discogs (leído parcial)
- Last.fm: 2015 rediseño Android con listas de pestañas criticadas; «Library Explorer» para navegar escuchas por fecha (https://www.androidpolice.com/2015/06/11/last-fm-app-gets-a-long-overdue-redesign-in-v2-0/ · https://blog.last.fm/2012/08/03/design-changes-to-lastfm). Pantallas actuales no comprobadas.
- Discogs app: Colección con valor total, filtros (artista, nº de catálogo, campos, notas), Wantlist con avisos y distintivo de precio, **escáner de código de barras** junto a la búsqueda. Fuentes: https://www.discogs.com/about/features/app/ · https://www.discogs.com/about/updates/new-discogs-app-updates-2025/ (solo resumen). Los datos de los códigos no siempre están (leído).
- Adoptar: filtros ricos en «Mi música» (artista, año, género, estado). Descartar: escáner y marketplace (fuera de alcance).

### Musicboard, Letterboxd, RYM, AOTY, Rate.fm (leído parcial)
- Musicboard: diario (fecha+estrellas+reseña opcional), listas ordenadas/temáticas, nota media de la comunidad; reseñas de usuarios sobre caídas y álbumes que faltan (anecdótico). Fuente: https://www.techradar.com/computing/software/i-love-music-and-this-app-makes-my-experience-complete · https://apps.apple.com/app/id1503544789
- Rate.fm (antes Wavelength): iOS, nota sobre 10, muestra puntuación de **19 publicaciones** junto a la tuya (listado, no oficial): https://alternativeto.net/software/rate-fm/about/. Idea cercana a nuestra «nota de la crítica».
- RYM: **sin app oficial encontrada**; AOTY app: sin detalles. Letterboxd: analogía solo de memoria (diario + listas + «lo que ve la gente»), no leí nada.
- Adoptar: registro «escuchado» con fecha y marca; lista propia exportable. Descartar: reseñas de usuarios (sin cuentas ni moderación).

### Shazam, Roon, Plexamp
- Shazam: historial de identificados, sincronía a «My Shazam Tracks», charts locales/globales; canciones completas = Apple Music (https://support.apple.com/guide/shazam/dev9b5e0fa36 · https://support.apple.com/guide/shazam/deve9fff0ee4/web). Lección: **historial automático sin esfuerzo**; nosotros podemos guardar «visto» localmente. Identificar audio: descartar.
- Roon: Discover como «revista diaria basada en tu colección», Genres visual, Home con estadísticas de la semana, **Focus** (filtro multiparámetro con búsqueda en todo). Fuentes: https://www.soundandvision.com/content/roon-demystified · https://petri.com/rediscover-music-roon/. Precios en las fuentes se contradicen (119 $/año vs 699 $ de por vida; no comprobado). Adoptar: panel de filtros multiparámetro («Focus») y estadísticas simples de «Mi música».
- Plexamp: gratis (reproducción gapless, nivelación de volumen); de pago (Plex Pass): Sonic Sage, mezclas, similares por sonido, descargas, letras. Fuentes: https://plex.tv/blog/free-bird-plexamp-spreads-its-wings-for-every-music-lover (resumen de buscador) · https://support.plex.tv/articles/201751006-plex-pass-feature-overview/. «Similares por sonido» no podemos (sin análisis de audio); «parecidos» por metadatos sí.

### Pitchfork/NME y newsletters
- Pitchfork: la antigua app de revista semanal (Hypebot, vieja); no encontré app actual. NME: no comprobado. Newsletters: **no leído**. *MEMORIA*: Bandcamp Daily, Pitchfork «Album of the day», newsletters de «Release Radar» semanales por correo; patrón = resumen semanal corto con portada + 1 frase. Propuesta apoyada solo en memoria: ya tenemos RSS; un resumen semanal por correo/RSS vale la pena probarlo.

## 3. Patrones transversales

| Patrón | Dónde | Evidencia | Encaja con Cara A |
|---|---|---|---|
| Barra inferior 4-5 pestañas con «lo nuevo» y «lo mío» separados | Apple, Spotify, Deezer | leído (Apple, Deezer) / memoria | Ya tenemos barra inferior; mantener |
| Filtros como chips combinables y recordados | Spotify | leído | Sí, prioridad |
| Cuadrícula de portadas grandes + opción lista | Spotify, YouTube Music, Bandcamp | leído | Ya hay tarjetas/lista/tabla |
| Fijar favoritos (máx. 4) | Spotify | leído | Sí en Mi música |
| Mezcla editorial + personal rotulada | Qobuz | leído | Rotular «selección» vs «tuyo» |
| Álbum destacado semanal | Qobuz | leído | Sí |
| Aviso de lanzamientos de artistas seguidos | Qobuz Release Watch, Discogs wantlist | leído | Sí (RSS/iCal ya planeado) |
| Búsqueda por sello/premio | Qobuz | leído | Probar |
| Historial automático | Shazam, Last.fm | leído | Marcas «visto» locales |
| Filtro multiparámetro | Roon Focus, Discogs | leído | Sí en «Filtros» |
| Modo oscuro por defecto | Spotify, AOTY, Plexamp | memoria (AOTY ya visto en web.md) | Comprobar el nuestro |

**Estilos (tipografía, color, densidad):** no comprobado en esta ronda. Solo hay: Spotify/YouTube Music apuestan por portada grande (leído, YouTube solo título). No se midió nada de tipografía ni color de ninguna app. Para eso haría falta capturas reales de cada app: pedirlas al usuario o medirlas en sus webs de escritorio con la herramienta de medición ya usada en `web.md`.

**Gratis vs pago (resumen):** lo de pago casi siempre es *reproducción completa, descargas, calidad*; lo gratuito es *biblioteca, descubrimiento, listas*. Cara A no reproduce, así que todo su valor es del lado gratuito: descubrimiento y biblioteca. Los enlaces de escucha deben salir a servicios (ya está).

## 4. Decisiones propuestas (priorizadas)

| # | Decisión | Tipo | Motivo y fuente | Esfuerzo |
|---|---|---|---|---|
| 1 | Filtros como chips combinables que **se recuerdan** entre visitas | ADOPTAR | Spotify (leído) | bajo |
| 2 | «Álbum de la semana» fijo y rotulado arriba de Novedades | ADOPTAR | Qobuz (leído) | bajo |
| 3 | Separar claramente «Selección» (Lo mejor/Novedades) de «Para ti» (Mi música) | ADOPTAR | Qobuz Editor's Picks/For You (leído) | bajo |
| 4 | «Mi música»: pestañas Pendiente / Escuchado / Descargas→«Guardado», y fijar hasta 4 | ADOPTAR | Bandcamp+Spotify (leído) | medio |
| 5 | Ámbito de búsqueda **visible** (todo vs mi música) y sin olvidarse | ADOPTAR | Crítica a Apple (leído) | bajo |
| 6 | Panel de filtros multiparámetro (género, año, sello, nota, estado) | ADOPTAR | Roon Focus, Discogs (leído) | medio |
| 7 | Página/filtro por sello | PROBAR | Qobuz (leído); depende de datos de sello | medio |
| 8 | Aviso de lanzamientos de artistas seguidos (RSS/iCal ya planeado) | PROBAR | Qobuz Release Watch (leído) | medio |
| 9 | Historial «visto/escuchado» automático, solo en el dispositivo | PROBAR | Shazam/Last.fm (leído) | bajo |
| 10 | Resumen semanal por correo/RSS (portada+1 frase) | PROBAR | newsletters (memoria, no leído) | medio |
| 11 | Estadísticas simples en Mi música (semana/mes) | PROBAR | Roon Home (leído) | bajo |
| 12 | Mostrar notas de la crítica junto a la propia (varias fuentes) | PROBAR | Rate.fm (listado, no oficial) | bajo si ya hay datos |
| 13 | Feed social, reseñas de usuarios, cuentas | DESCARTAR | Musicboard/Bandcamp; sin usuarios ni moderación | — |
| 14 | Escáner de código, marketplace, calidad HiRes, «similares por sonido», identificar audio | DESCARTAR | Discogs/Tidal/Plexamp/Shazam; fuera de alcance, sin audio ni dinero | — |
| 15 | Capturas reales de las apps para medir tipografía/color/densidad | PENDIENTE | No comprobado en esta ronda | pide al usuario |
