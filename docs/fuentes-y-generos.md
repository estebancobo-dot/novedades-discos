# Fuentes: verificación

Comprobado el **21-nov-2026** desde la nube (la misma red que usará el robot de recogida).
Cada fuente se ha pedido a mano, a ritmo lento, y se ha mirado qué devuelve de verdad.

Leyenda: ✅ funciona · ⚠️ funciona a medias · ❌ descartada

> **Reglas que aplica el robot:** como máximo 1 petición cada 2 s por web
> (MusicBrainz 1/s). Si una página devuelve una verificación anti-bots
> ("Just a moment…", "Client Challenge", "Verifying your connection…",
> "Attention Required"), el robot **deja esa fuente**, lo apunta en el informe
> y no intenta saltársela.

---

## 1. Country / americana / folk: prensa

| Fuente | Estado | Cómo se lee / por qué no |
|---|---|---|
| **Saving Country Music**: Release Radar | ✅ | Dos páginas HTML cubren la ventana: *"Most Anticipated New Albums for 2nd Half of 2026"* y *"…for Final Portion of 2026"*. Formato: fecha → `Artista – Título (género)`, con los EP marcados. También anuncia discos futuros. Las reseñas salen por RSS (`/feed/`) con nota X/10. |
| **Holler** (holler.country) | ⚠️ | No tiene RSS ni sitemap, y el índice de reseñas solo muestra 6 enlaces (el resto se carga con JavaScript). Se leen los *"First Listen: … albums you need to hear this week"* enlazados desde la portada. |
| **Whiskey Riff** | ⚠️ | El RSS funciona, pero casi todo es actualidad y estilo de vida: ninguna de las 10 últimas entradas trata de discos. Solo sirve para "reseñado en" cuando menciona un disco. |
| **Americana UK** | ✅ | Categoría *album-reviews*, paginada. El título va como `Artista "Título"` y la nota aparece como X/10. |
| **Twangville** | ✅ | RSS (`/feed/`) con reseñas `Artista – Título`. |
| **Country Universe** | ⚠️ | El RSS funciona, pero ahora mismo casi todo son series retrospectivas ("Every No. 1 Single…"). Tiene pocas reseñas de discos nuevos. |

## 2. Hard rock / AOR: prensa y listados

| Fuente | Estado | Cómo se lee / por qué no |
|---|---|---|
| **Heavy Harmonies**: newcds.cgi | ✅ | Lista HTML de unas 380 altas, del 27-jul al 15-nov-2026. ⚠️ La fecha es la de **alta en su base de datos**, no la de salida, e incluye discos antiguos. La ficha de cada disco da año, sello, nº de catálogo y pistas, y el género va en la ficha del grupo. |
| **MelodicRock.com** | ⚠️ | Se lee bien (`/rss.xml` y `/reviews`, con nota en %), pero **está casi parada**: la última reseña es del 23-jun-2026 y la última noticia del 19-ago-2026. Solo 2 reseñas caen en la ventana. |
| **Fireworks Magazine** | ✅ | `/albumreviewsnew` lista las reseñas del número actual (artista, título, género y si es *New Release* o *Reissue*). El blog (`/blog-feed.xml`) es sobre todo de conciertos y entrevistas. Solo cubre el número en curso. |
| **Angelic Warlord**: release dates | ✅ | Página HTML de fechas 2026-2027 (`Artista / Título / fecha`), con EP y reediciones marcados. Ojo: es una web de **rock y metal cristiano**, así que hay que filtrar mucho metal extremo. |
| **Get Ready to ROCK!** | ✅ | RSS (`/blog/feed/?paged=N`), entradas `Album review: ARTISTA – Título`. Mezcla reseñas de conciertos y de libros. |

## 3. Sellos

| Sello | Estado | Cómo se lee / por qué no |
|---|---|---|
| **New West** | ✅ | Tienda Shopify: la página HTML `/collections/recent-releases` se lee (21 productos, con merchandising mezclado). El acceso a sus datos en formato JSON (`products.json`) **pide verificación anti-bots**, así que no se usa. |
| **Thirty Tigers** | ❌ | No tiene página de novedades, solo la lista de artistas. Sus discos aparecen en Saving Country Music, Country Standard Time y MusicBrainz. |
| **Rounder** | ❌ | La web devuelve **"Verifying your connection…"**, una verificación anti-bots. |
| **Yep Roc** | ❌ | La web y su RSS no se actualizan desde marzo de 2024. |
| **Oh Boy Records** | ✅ | Shopify: la página HTML `/collections/new-releases-from-oh-boy-records` se lee (16 productos, preventas incluidas). |
| **Free Dirt Records** | ❌ | La web falla en la conexión segura (*SSL handshake failure*). |
| **Frontiers** | ✅ | frontiers.it redirige a su tienda (frontiers-us.shop). `/collections/new-releases` se lee en HTML (51 productos, CD y vinilo). |
| **Escape Music** | ⚠️ | `news.htm` se lee, pero es texto libre con fechas como "COMING 19th FEBRUARY" sin año. Se usa como señal y la fecha se confirma con MusicBrainz. |
| **ROAR / Reigning Phoenix** | ✅ | `/releases` en HTML: `ARTISTA / Título / (MM/DD/AAAA)`. Mezcla mucho metal, hay que filtrar. |
| **Silver Lining Music** | ✅ | La web buena es **silverliningmusic.co.uk**; silverliningmusic.com es de otra persona. RSS `/blogs/news-stories.rss` con 51 noticias (anuncios de discos, la última del 17-nov). Hay también una página `/latest-releases`, aunque muestra menús por años y no una lista con fechas. |
| **HNE Recordings** | ❌ | hnerecordings.com no responde. Su página en Cherry Red no muestra productos en el HTML. |

### Bandcamp: ✅ (con condiciones; ver la sección 6)

En la primera prueba, con identidad de navegador Chrome, todas las páginas devolvían
**"Client Challenge"**, una verificación anti-bots. Con la identidad real del robot
(`music-release-tracker/0.1`), Bandcamp sirve las páginas con normalidad. Su `robots.txt`:
- **prohíbe** la búsqueda (`/search`), así que no se usa;
- **permite** las páginas de disco y de artista.

Por eso solo se abren discos cuyo enlace ya conocemos: lo da MusicBrainz o la página
del artista. Ritmo: 1 petición cada 4 s. Si vuelve a aparecer la verificación, el robot
para y lo dice en el informe.

## 4. Enriquecimiento y comparación

| Fuente | Estado | Notas |
|---|---|---|
| **MusicBrainz** (API) | ✅ | Hay que identificarse con un nombre de aplicación (con un navegador genérico responde `ua-blocked`). A veces devuelve 503 "server busy": se reintenta con espera. Da tipo (Album/EP), fecha, **idioma**, sello, nº de pistas, enlaces (Spotify, Apple, Bandcamp…) e identificador para quitar duplicados. Como fuente para *descubrir* discos sirve poco: casi no tienen etiquetas de género (en la ventana, solo 5 discos con `americana`, 5 con `hard rock` y 0 con `aor`). |
| **Cover Art Archive** | ✅ | Portada en 250 px por identificador de MusicBrainz. |
| **Album of the Year** | ❌ | Toda la web (incluidas las páginas de género y el RSS) devuelve **"Just a moment…"**, la verificación anti-bots de Cloudflare. **La comparación con AOTY no se puede hacer.** El informe lo dirá y comparará con la prensa. |

---

## 5. Fuentes nuevas que propongo (verificadas, pendientes de tu OK)

### Country / americana / folk
1. **Country Standard Time**: `countrystandardtime.com/cdreleases.asp`. ✅ Lista *Upcoming* y *Recent* releases con fecha, sello y descripción (dice si es EP y cuántas canciones). Es de las que anuncian antes.
2. **No Depression**: RSS (`nodepression.org/rss/`). ✅ 9 de 15 entradas son reseñas (`ALBUM REVIEW: …`).
3. **Bluegrass Today**: RSS. ✅ Noticias de lanzamientos de bluegrass, el subgénero peor cubierto por las demás.
4. **KLOF Mag** (antes Folk Radio UK, ahora redirige ahí): RSS. ✅ Reseñas de folk y psych-folk.
5. **Glide Magazine**: RSS (`/feed.xml`). ✅ Reseñas de americana y roots, aunque mezcla mucho directo y jam.

Probadas y descartadas: *Americana Highways* (responde "429 Too Many Requests" a la primera petición), *The Bluegrass Situation* (verificación de Cloudflare), *Country Queer* (el RSS no publica discos desde mayo).

### Hard rock / AOR
1. **Loudwire**: *2026 Hard Rock + Metal Album Release Calendar*. ✅ Enorme lista por fecha `Artista – Título (Sello)`, con reediciones marcadas. Mucho metal que filtrar, pero es la que más hard rock encuentra y antes.
2. **Sleaze Roxx**: RSS. ✅ Noticias y reseñas de glam y sleaze, incluidos discos *upcoming*.
3. **Metal Planet Music**: RSS. ✅ Separa por categorías *Albums / EPs / Singles*, lo que ayuda a descartar EP.
4. **Rock & Blues Muse**: RSS. ✅ Blues-rock y southern.
5. **Louder** (Classic Rock / Prog): `/reviews`. ✅ Lista HTML de reseñas, pero el titular es editorial: hay que casar el artista.

Probadas y descartadas: *The Rockpit*, *Prog Archives* y *My Global Mind* (verificación de Cloudflare); *Blabbermouth* (las reseñas se cargan con JavaScript); *Rock Report* (la web solo funciona con JavaScript); *AOR Heaven* (cerrada, con mensaje de despedida); *Dangerdog* (sin reseñas desde septiembre de 2025); *Metal Express Radio* (RSS con 1 entrada); *All About The Rock* (no responde).

---

## 6. Segunda verificación (21-nov, ya con el robot real)

La fase 1 se probó con identidad de navegador. El robot se identifica honestamente
(`Mozilla/5.0 (compatible; music-release-tracker/0.1)`) y **respeta `robots.txt`**. Con esa
identidad, varias webs cambian:

| Fuente | Antes | Ahora | Motivo |
|---|---|---|---|
| Bandcamp | ❌ | ✅ | Sirve las páginas al robot identificado. La búsqueda está prohibida por `robots.txt`. |
| Rounder | ❌ | ❌ | La web ya responde, pero no tiene página de novedades y `robots.txt` prohíbe ordenar el catálogo por fecha. |
| Americana Highways | ❌ | ✅ | El RSS responde. Está en `fuentes.yaml` desactivada, a la espera de tu OK. |
| Sleaze Roxx | ✅ | ❌ | Su `robots.txt` prohíbe todo a cualquier robot salvo Google y similares. Se respeta. |
| Rock & Blues Muse | ✅ | ❌ | Su `robots.txt` no permite leer el feed. Se respeta. |
| Album of the Year, The Rockpit, Prog Archives, My Global Mind | ❌ | ❌ | Siguen con la verificación de Cloudflare. |

**MusicBrainz:** su `robots.txt` cierra `/ws` a los rastreadores. Pero `/ws/2` es su
[API pública documentada](https://musicbrainz.org/doc/MusicBrainz_API) para programas, y se cumplen
sus condiciones: identificarse y 1 petición/s. Está declarada como excepción explícita en
`data/config.yaml` (`apis_documentadas`).

### Fuentes recomendadas en r/Music

| Fuente | Estado | Uso |
|---|---|---|
| **Pause & Play**: On the CD Front | ✅ | Lista semanal `Artista \| "Título" (descripción) \| Sello`, con archivo por fechas (`/new-releases-nov-13-2026/`). Mezcla todos los géneros (`mixta`). Unos 580 lanzamientos en 24 semanas. **En uso.** |
| **Bandcamp Daily**: Essential Releases | ✅ | Selección semanal con enlace directo al disco en Bandcamp. Generalista. **En uso.** |
| Metacritic (música) | ❌ | Verificación de Cloudflare. |
| AllMusic (New Releases) | ❌ | Verificación de Cloudflare. |
| Album of the Year | ❌ | Verificación de Cloudflare (ver arriba). |
| Hello Weimar Republic (Substack) | — | Se lee, pero recomienda **canciones**, no discos. No se usa. |

### Repositorios revisados (22-nov)

| Repositorio | Qué ofrece | ¿Se usa? |
|---|---|---|
| jahsiaswhite/albumoftheyearapi | Librería para leer AOTY | ❌ Su propio código avisa de que AOTY la bloquea con Cloudflare. Su solución es reutilizar la cookie `cf_clearance` de un navegador e imitar a Chrome, es decir, saltarse la verificación. |
| rheera/album-of-the-year-analysis | Datos de AOTY y árbol de géneros | ❌ Los datos llegan hasta 2024, el árbol de géneros no tiene subgéneros de country, folk, rock ni metal, e incluye un script para saltarse Cloudflare. |
| Tema `allmusic` en GitHub | Lectores de AllMusic | ❌ AllMusic responde con la verificación de Cloudflare. |
| Radares de Spotify (spotify-new-albums-radar, Better-Release-Radar, spotify-albums, musicreleases) | Discos nuevos de artistas que sigues, con la API de Spotify | ⏸ La idea, un **radar de artistas**, es la mejor forma de encontrar más discos y antes. Necesita una app gratuita de Spotify (client id y secret). El 81 % de nuestros artistas tiene su Spotify enlazado en MusicBrainz, así que la identidad sería exacta. |
| estebancobo-dot/agenda-conciertos | Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats | ✅ Se reutiliza el enfoque: Wikidata, Discogs y Last.fm en `scraper/enriquecer.py`, APIs documentadas exentas de `robots.txt` e identidad por enlaces, no por nombre. ❌ **ReccoBeats** no sirve aquí: su catálogo se queda en 2024; Ian Noe, Willi Carlisle o Kaitlin Butts no tienen nada posterior. |

### Repositorios de GitHub sobre novedades (búsqueda del 22-nov)

| Repositorio | Qué hace | Qué se aprovecha |
|---|---|---|
| **Thrasher2020/home-assistant-upcoming-music-releases** | Calendario de lanzamientos de tus artistas con MusicBrainz y Apple Music | ✅ **Su técnica**: pedir a MusicBrainz *todos* los álbumes de un rango de fechas (troceado por meses y días, con exclusión de las fechas de solo año y el tope de 500) y cruzarlos con los artistas de interés. Base del **Radar de artistas** (`scraper/radar.py`). |
| canmils/catala-music-radar | Novedades y próximos de una lista de artistas con MusicBrainz, sin clave | ✅ Confirma el enfoque: lista de artistas, MusicBrainz, 1 petición/s |
| InstaZDLL/waveflow-plugin-release-radar | Radar de novedades de tu biblioteca con MusicBrainz y Cover Art Archive | ✅ Escaneo incremental que se para limpiamente ante un 503/429; lo hace igual nuestro navegador |
| benderham/riff-radar | Agente que busca discos de metal nuevos, los verifica con MusicBrainz y los ordena según tus gustos | 💡 Idea para más adelante: ordenar según "Mi lista" |
| danworkman1/album-tracker-cli | Próximos discos desde Wikipedia | ✅ Ya usamos Wikipedia |
| PaulMcInnis/Better-Release-Radar, robbyrussell/spotify-new-albums-radar, jessmartin/spotify-new-releases, MusicReleases/musicreleases.github.io, emlopezr/trackwatch, elenaecheva/album-drop-calendar | Radares con la API de Spotify | ❌ Necesitan una app de Spotify, que exige cuenta Premium |
| GurnB/Upcoming_Album_Release_Schedule, vir-malhotra/metacritic-scraper, joelzehring/new-music-scraper | Leen Metacritic o AllMusic | ❌ Esas webs devuelven el desafío anti-bots de Cloudflare (no es un veto de `robots.txt`) |
| hmlON/mun, ChrisSmith/AlbumTracker | Avisos de discos nuevos de tus artistas | 💡 Idea para "Mi lista": avisar cuando un artista guardado anuncie disco |

### Repositorios de la búsqueda del usuario (capturas, 22-nov)

| Repositorio / web | Qué hace | Qué se aprovecha |
|---|---|---|
| **JamieAfterlife/new-music-releases (DropSignal)** | Lista de artistas vigilada con MusicBrainz → RSS, página web y resumen diario | ✅ **Revisar cada vez los últimos 45 días** (MusicBrainz recibe datos tarde) · ✅ **RSS** por disco · ✅ enlaces exactos desde MusicBrainz y, si no hay, **enlace de búsqueda** en cada servicio |
| **jamj1m88/music-release-scout** | Tres "carriles" (tus artistas, artistas parecidos, prensa) y resumen semanal | ✅ **API de búsqueda de iTunes** (sin clave): enlace a Apple Music, nº de pistas y **género** · 💡 puntuar más los discos que salen por varios carriles |
| **roberto-cabal/new-albums** | Página que junta listas curadas (Needle Drop, Pitchfork BNA, Stereogum, The Quietus) | ✅ Filtro **"en 2+ listas"** para "lo mejor" · ✅ **API pública de Deezer** y de iTunes para escuchar · ✅ enlaces directos sólidos frente a búsquedas punteadas · ✅ enlace de **búsqueda en AOTY** para que la persona vea la nota (sin leer AOTY) |
| **ydniM/Music-Releases-Feed** | Novedades de una lista de artistas con **Deezer** | ✅ **Deezer como radar sin clave**: discografía al día con fecha y tipo (álbum/EP/single). Comprobado: Kaitlin Butts → *Hello, Honky Tonk* (30-oct-2026). A diferencia de ReccoBeats, está actualizado |
| tomasdrobnik/new-albums | Lista semanal de una web checa → página y playlist de Spotify | 💡 Secciones plegables por género y aviso por correo con secretos SMTP. Confirma que Spotify exige Premium desde febrero de 2026 |
| dkozynko/music-album-releases | Wiki anual de r/postrock y Sputnikmusic | ❌ Otro género; Reddit no se puede leer |
| purarue/albums | Listas de discos aclamados (1001 discos, Rolling Stone 500…) | 💡 Para "lo mejor de cada año" (histórico) |
| MoonWalker440/Music-Megathread | Lista enorme de recursos | 💡 Nada nuevo para nuestros géneros salvo Metal Tracker (descargas) |
| Federico0284364/latest-album-releases, savannah-hayes/music-releases, jessicaraepetersen/happyfridays, Better-Release-Radar, musicreleases.github.io | Radares con Spotify | ❌ Spotify exige Premium |
| newalbumreleases.net, downtify, SoulSync | Descargas de música | ❌ No se usan webs ni herramientas de descarga |
| hitsculture.com | Novedades de R&B y hip-hop | ❌ Fuera de nuestras familias |
| Pitchfork: *New Music Releases and Upcoming Albums 2026–2027* | Lista de próximos discos | 💡 Candidata a fuente de "próximamente" (por verificar) |

### Decisiones del 22-nov (modo autónomo)

| Fuente | Decisión | Por qué |
|---|---|---|
| Americana Highways | ✅ Activada | Verificada; publica reseñas `REVIEW: Artista "Título"` |
| Country Universe | ⏸ Desactivada | 0 discos en 5 meses: ahora publica sobre todo series retrospectivas |
| Bluegrass Today | ⏸ Desactivada | 0 discos en 5 meses: sus titulares son de fichajes y conciertos |
| Glide | ✅ Se mantiene | Solo 1 petición por semana; a veces publica reseñas de discos |
| **Pitchfork: guía de próximos discos** | ✅ Nueva | Se lee bien: `Artista: «Título» [Sello]` por fecha; unos 60 próximos discos |
| **The Line of Best Fit: Album release schedule** | ✅ Nueva | Agenda de lanzamientos por fecha, con los EP marcados; unos 180 discos |
| **Radar de artistas (Deezer)** | ✅ Nuevo | Discografía al día de nuestros artistas (idea de ydniM/Music-Releases-Feed). Solo artistas con nombre único en Deezer y solo lanzamientos de tipo álbum |

### Fuentes para las familias "en foco" (tarea 17, 22-nov)

| Fuente | Estado | Uso |
|---|---|---|
| Stereogum: Album of the Week | ✅ | Reseña semanal (indie, a veces country): "reseñado en" |
| Blues Blast Magazine | ✅ | Reseñas de blues `Artista – Título \| Album Review` |
| Blues Rock Review | ✅ | Reseñas `Artista: Título Review` y anuncios |
| Dying Scene | ✅ | Reseñas de punk `Dying Scene Album Review: Artista – "Título"` |
| The Quietus | ✅ | Noticias de discos (patrones de noticias) |
| American Blues Scene | ⚠️ No se usa | Solo artículos e historia, sin discos nuevos |
| Metal Injection: The Weekly Injection | ❌ | El RSS solo trae un resumen y los artículos piden la verificación de Cloudflare |
| BrooklynVegan | ❌ | Su `robots.txt` no permite el feed de novedades |
| Punknews | ❌ | El RSS de reseñas existe (`static.punknews.org/feeds/punknews-reviews.rdf`) pero lleva parado desde el 17-sep-2026; el de noticias solo trae los 15 últimos titulares, casi nunca con el título del disco |

**Segunda búsqueda (22-nov, tarde): synthwave/dark wave, metal, punk y blues.** Todas probadas con el robot real (`python -m scraper.probar ID`), respetando `robots.txt` y sin saltar ninguna verificación.

| Fuente | Familia | Estado | Uso |
|---|---|---|---|
| **Side-Line** (side-line.com) | Synthwave y dark wave | ✅ | Noticias de discos del mundo dark electrónico, EBM, synth y goth. Titulares con ficha: `Artista – Título (Digital/CD Album – Sello)` y anuncios. Fuente mixta (también industrial y ambient): solo entra el disco con subgénero |
| **ReGen Magazine** (regenmag.com) | Synthwave y dark wave | ✅ | Reseñas con ficha en el cuerpo: género (`Category: Synthpop / Dark Electro`), sello y **fecha de salida** exacta |
| **Angry Metal Guy** | Rock y metal | ✅ | Reseñas `Artista – Título Review` con nota sobre 5 |
| **Distorted Sound** | Rock y metal | ✅ | Reseñas `ALBUM REVIEW: Título – Artista` con nota sobre 10 |
| **Blabbermouth** | Rock y metal / hard rock | ✅ | Anuncios de discos de metal y hard rock (`ARTIST To Release 'Title' Album…`). Su RSS solo trae los ~30 últimos titulares: sirve para la ejecución semanal, no para el pasado |
| **Louder Than War** | Punk, post-punk, indie | ✅ | Reseñas `Artista: Título – Album Review` y anuncios |
| **Psychedelic Baby Magazine** | Psicodelia, garage, prog | ✅ | Anuncios de discos |
| Punk Rock Theory | Punk | ⚠️ Desactivada | Leídos 40 titulares: todos sencillos o vídeos, ningún álbum |
| Post-Punk.com | Dark wave / post-punk | ⚠️ Solo su lista anual | Los titulares son frases ("La banda X explora… en “Título”") y no separan el artista; sí se usa su lista del año |
| Synthpop Fanatic | Synth-pop | ⚠️ Solo su lista anual | Poca actividad de discos (entrevistas y canciones del mes) |
| Electrozombies | Dark wave | ❌ | Solo canciones sueltas |
| NewRetroWave | Synthwave | ❌ | Su RSS lleva parado desde julio de 2026 |
| Making a Scene | Blues / roots | ❌ | Titulares `Artista TÍTULO` sin separador fiable |
| Elmore Magazine | Blues / roots | ❌ | RSS con 3 entradas, la última de agosto |
| No Clean Singing | Metal extremo | ❌ No se usa | Titulares en mayúsculas mezclando estrenos de canciones y discos |
| IDIOTEQ | Hardcore | ❌ No se usa | Titulares narrativos, casi siempre de canciones |
| Invisible Oranges | Metal | ❌ | Su `robots.txt` no permite el feed |
| Ghost Cult, Cvlt Nation | Metal / dark | ❌ | Verificación de Cloudflare |
| New Noise, Northern Transmissions, The Big Takeover, Kerrang! | — | ❌ | Sin RSS (o 404) |

### Listas de fin de año (para "Lo mejor de cada año")

| Lista | Familia | Años | Estado |
|---|---|---|---|
| Heavy Harmonies: Best CDs | Hard rock / AOR | 2019–2025 (2016–2018 tienen otro formato) | ✅ |
| Saving Country Music: Essential Albums | Country / Americana | 2020–2025 | ✅ |
| Saving Country Music: AOTY nominees | Country / Americana | 2025 | ✅ |
| Holler: Best Country Music Albums | Country | 2025 (plantilla por año) | ✅ |
| Country Universe: The Forty Best | Country | 2025 (dirección con fecha: se añade cada año) | ✅ |
| Rush On Rock: Best melodic rock albums | Hard rock / AOR | 2025 (dirección con fecha) | ✅ |
| Classic Rock (Louder): 50 best rock albums | Hard rock / rock | 2025 (plantilla) | ✅ |
| Get Ready to ROCK!: Reviewer selections | Hard rock / rock | 2025 (dirección con número) | ✅ |
| Paste: The 50 best albums | Todas (indie sobre todo) | 2025 (plantilla) | ✅ |
| Beats Per Minute: Top 50 | Todas (indie sobre todo) | 2025 (plantilla) | ✅ |
| **Year End Lists** (yearendlists.com): todas las listas de discos del año (Mojo, Uncut, Decibel, AllMusic, Clash, Rough Trade, críticos…) | Todas | 2025 (≈135 listas) y 2026 (las que se van publicando) | ✅ Sugerida por el usuario. `robots.txt` solo prohíbe `/search`. Incluye las de **AllMusic**, que no se puede leer directamente |
| **Roots Music Report**: gráficas anuales de álbumes (Country, Folk, Bluegrass, Blues, Blues Rock; 50 primeros) | Country / Blues | 2025 y siguientes, solo años cerrados (plantilla por año) | ✅ Basadas en las radios de raíces: popularidad, no crítica |
| Rush On Rock: Best blues albums | Blues | 2025 (dirección con fecha) | ✅ |
| Rush On Rock: Best melodic rock albums | Hard rock / AOR | 2025 | ⛔ **Desde el 27-nov muestra una verificación anti-bots** ("Please wait while your request is being verified") en esa página. No se intenta saltar: queda como "bloqueada" en el informe. La de blues del mismo sitio sigue leyéndose |
| Synthpop Fanatic: The 25 best synthpop albums | Synthwave y dark wave | 2025 (plantilla por año) | ✅ |
| Post-Punk.com: The best of the year | Synthwave y dark wave / post-punk | 2025 (plantilla por año) | ✅ |
| Punk, metal y emo | — | — | Ya entran por Year End Lists: Alternative Press, Kerrang!, Louder Than War (top 100), Decibel, Loudwire, Ian Cohen (emo), A.A. Dowd (metal) |
| Treble: 50 best | — | — | ❌ Verificación de Cloudflare |
| Whiskey Riff: 40 best, Loudwire: best rock & metal | — | — | ❌ La lista no está en la página (se carga aparte) |

### Webs sociales y de recomendación (22-nov)

| Web | Qué es | ¿Se usa? |
|---|---|---|
| **Shfl** (theshfl.com) | Selección de discos recomendados por músicos y críticos, con página por año | ✅ Como **lista anual** ("selección de 2025/2026") para "Lo mejor del año". `/year/` está permitido; `/best-of` no (se respeta) |
| Musicboard (musicboard.app) | Red social de valoraciones (estilo Letterboxd) | ❌ La página solo funciona con JavaScript y su `robots.txt` bloquea expresamente a los rastreadores de IA. Se respeta. Idea de UX: valoraciones y listas de usuarios (no aplicable sin comunidad) |
| MusicTaste (musictaste.xyz) | Red social de reseñas y listas | ❌ Solo funciona con JavaScript (sus datos van por una API interna, que no se usa) |

## 7. Resumen

- **En uso: 30 fuentes activas en `data/fuentes.yaml`.** Son 13 de prensa y listados de country, 8 de hard rock, 2 generalistas (Pause & Play y Bandcamp Daily), 6 de sellos y la comprobación de Bandcamp. Hay otras 3 desactivadas: Americana Highways, pendiente de tu OK, y Sleaze Roxx y Rock & Blues Muse, por su `robots.txt`. A eso se suma el enriquecimiento con MusicBrainz, Cover Art Archive y Bandcamp. Las que fallen o se bloqueen en una ejecución quedan anotadas en `data/estado_fuentes.json` y en el informe.
- **Descartadas:**
  - Por verificación anti-bots: Album of the Year, Metacritic, AllMusic, The Rockpit, Prog Archives y My Global Mind.
  - Por `robots.txt`: Sleaze Roxx y Rock & Blues Muse.
  - Por otros motivos: Rounder (sin página de novedades), Yep Roc (web parada desde 2024), Free Dirt (error de conexión segura), Thirty Tigers (sin página de novedades) y HNE (no responde).
- **El mayor problema** para el objetivo sigue siendo que **Album of the Year no se puede leer**, así que no hay comparación directa con él.

## Sustitutos de Heavy Harmonies (28-nov-2026)

Heavy Harmonies sirve a las máquinas de GitHub unas reglas (robots.txt) que no permiten leerla. Se respeta y se
añaden fuentes de AOR y rock clásico que sí lo permiten (comprobado su robots.txt y que no hay verificación anti-bots):

| Fuente | Qué da | Estado |
|---|---|---|
| Ultimate Classic Rock – New Music Releases | Calendario de rock del mes en curso, por día (`ucr_lanzamientos`, mixta: solo entran los de nuestros géneros; libros, DVD y reediciones fuera) | ✅ |
| Burning Minds / Art of Melody Music | Lanzamientos de AOR, melodic rock y westcoast con fecha (`burningminds_aor`; sencillos fuera) | ✅ |
| Frontiers Music (sello principal de AOR) | Su web es una tienda dinámica: no hay lista legible sin JavaScript | ⛔ pendiente de otra vía |
| MelodicRock.com, Pride & Joy | Permiten leer; falta escribir sus reglas | ⬜ |
| Fireworks Magazine | Muestra verificación anti-bots | ❌ descartada (regla del usuario) |

## Fuentes que fallan solo desde las máquinas de GitHub (29-nov-2026)

| Fuente | Desde aquí | Desde GitHub | Qué se hace |
|---|---|---|---|
| Heavy Harmonies | se lee | robots.txt lo prohíbe | se respeta; sustituida por Ultimate Classic Rock y Burning Minds |
| Blues Rock Review | 7 discos | vacía dos semanas | se vigila (la validación avisa); no se intenta saltar |
| Metal Planet Music | 3 discos (intermitente) | vacía dos semanas | ídem |

Si una web responde distinto a las máquinas de GitHub, es decisión de esa web: no se usan otras redes ni
servicios intermedios para saltarlo (regla del usuario). Si siguen vacías, se buscan sustitutas (E1).

## Punk, indie y cantautores (29-nov-2026)

Búsqueda de fuentes especializadas para las familias sin ninguna (aviso `fuentes_por_familia`). Comprobado su
`robots.txt` y que no hay verificación anti-bots; probadas con el lector real (`python -m scraper.probar ID`).

| Fuente | Familia | Estado | Notas |
|---|---|---|---|
| **Punktastic** | Punk y garage (mixta) | ✅ `punktastic` | Reseñas `Artista – ‘TÍTULO’`; también metal y rock alternativo: cada disco entra solo con su subgénero. Sin nota numérica |
| **The Line of Best Fit** | Indie | ✅ `tlobf` | Listado `/albums?page=N` (20 páginas). Sus titulares son frases ("X mine suburbia for gold on Y"): cada uno es una **mención** que se empareja con un disco ya conocido por otra fuente (artista y título dentro del titular). Suma reseñas, no descubre discos. Sin nota en el listado |
| DIY | Indie | ❌ | Su `robots.txt` prohíbe leer a cualquier robot (el grupo `User-agent: *` comparte `Disallow: /`) |
| Under the Radar | Indie | ❌ | `robots.txt` como DIY y **captcha** (403): no se intenta |
| Louder Than War | Punk, post-punk, indie | ⚠️ captcha desde el 29-nov | Ya era fuente; ahora responde con captcha de SiteGround: se deja y se avisa |


---

<!-- fundido desde docs/taxonomia.md el 13-dic-2026 -->
## Géneros y subgéneros: de dónde salen y cómo se decide el de cada disco

La lista está en `data/taxonomia.yaml` (lista cerrada). La comprobación `doc_taxonomia` (requisito R46) avisa si este
documento deja de nombrar alguna familia de ese archivo, y `taxonomia_util` (R48) mide cada semana que la lista sigue
sirviendo para discos nuevos.

### 1. La lista actual: pensada para discos (aprobada por el usuario el 5-dic-2026)

El usuario preguntó (mensaje 86): «¿el árbol de géneros tiene sentido en esta web? Lo sacaste de la otra web de
conciertos… quiero esos géneros o similares, pero la taxonomía puede ser completamente diferente». Respuesta: no del
todo, y se rehízo. El 5-dic aprobó la propuesta «tal cual» (mensaje 88).

**De dónde sale.** No está copiada de ninguna web ni de ninguna clasificación publicada. La hice yo con estos datos:

1. **Los géneros que pidió el usuario** (mensajes 1 y 14): country/americana/folk, hard rock/AOR, rock y metal, punk y
   garage, indie y pop-rock, blues, synthwave y dark wave, cantautores. Se mantienen todos.
2. **Los 3.980 discos de 2026 que ya teníamos**: cuántos discos caían en cada subgénero y qué etiquetas ponen de verdad
   las fuentes (las más repetidas: rock 766, metal 679, folk 387, indie rock 353, death metal 276, americana 270,
   heavy metal 264, black metal 248, hard rock 235, punk 221, country 215, post-punk 176…).
3. **Tres reglas medibles** para que cada filtro sirva para elegir discos:
   - cada subgénero, al menos **10 discos al año** (en la lista anterior, 69 de 156 tenían menos);
   - ninguna familia con más del **30 %** de los discos («Rock y metal» tenía el 47 %);
   - **ningún subgénero en dos familias** (antes hard rock, glam, cantautor y blues-rock estaban repetidos).
4. **Lo que escribió el usuario se respeta**: Country/Americana/Folk y Hard rock/AOR conservan sus grupos; solo se
   juntan sus subgéneros casi vacíos.
5. **Nada se pierde**: cada subgénero antiguo pasa a uno nuevo (campo `antes`) con todas sus formas de escribirlo. Solo
   se quitan siete estilos de Discogs sin ningún disco nuevo en inglés (j-rock, yé-yé, twist, doo-wop, lounge, swamp pop,
   skiffle).

| Familia | Grupos y subgéneros | Por qué así |
|---|---|---|
| Country y americana | Country (actual, tradicional y honky-tonk, outlaw y red dirt, country-rock), Americana (americana y roots, alt-country), Bluegrass | La prensa de americana cubre country y americana; es la familia que escribió el usuario sin la parte de folk |
| Folk y cantautores | Folk (folk, indie folk y folk-pop, folk-rock), Cantautores | El folk y los cantautores son otro público; «Cantautores» solo tenía un subgénero y aquí tiene grupo propio |
| Blues | Blues-rock, blues eléctrico, blues acústico y tradicional, soul-blues y R&B | Los 13 estilos regionales (Chicago, Texas, Memphis…) casi no tenían discos nuevos |
| Hard rock y AOR | AOR y melodic, Hard rock (clásico, actual, glam y sleaze, southern, stoner), Prog | La lista del usuario, juntando los casi vacíos |
| Metal | Clásico (heavy y power, thrash y groove, sinfónico/gótico/folk), Extremo (death, black, doom/sludge, grindcore), Moderno (progresivo, metalcore, alternativo y nu metal, post-metal) | Separado del rock: era casi la mitad de «Rock y metal» y es otro público |
| Rock | Alternativo y grunge, clásico, psicodélico, post-rock y math rock, art rock y experimental | Lo que quedaba de «Rock y metal» |
| Punk y garage | Punk (punk, hardcore, post-hardcore y emo, pop-punk, post-punk), Garage | El emo pasa de metal a punk |
| Indie y pop-rock | Indie rock, indie pop, shoegaze y dream pop, pop-rock y power pop, new wave | |
| Synthwave y dark wave | Synth-pop, synthwave, darkwave, EBM e industrial, rock gótico | El industrial pasa de rock a esta familia |

Resultado medido con los discos de 2026 antes del cambio (`docs/taxonomia-propuesta.md`): 9 familias y 54 subgéneros,
ninguno con menos de 10 discos y la familia más grande con el 24 %. Los números reales salen de la clasificación y los
mide `taxonomia_util` cada semana.

Los ids de familia que ya existían se conservan (`country`, `hardrock`, `blues`, `punkgarage`, `indiepop`, `synthdark`)
para que no cambien las direcciones de los RSS y calendarios; `rockmetal` se partió en `metal` y `rock`, y
`cantautores` pasó a `folk`.

### 2. Cómo se cambia la lista (nunca sola)

1. Propuesta en `data/taxonomia_propuesta.yaml` (cada subgénero con los ids que junta en `antes`).
2. `python -m scraper.simular_taxonomia` → `docs/taxonomia-propuesta.md`: cuántos discos caerían en cada parte.
3. El usuario decide.
4. `python -m scraper.migrar_taxonomia` escribe `data/taxonomia.yaml` con todos los alias y traslada las etiquetas ya
   decididas (`data/mapeo_etiquetas.csv`), la muestra revisada a mano (`data/revision_clasificacion.csv`), la familia de
   cada fuente (`data/fuentes.yaml`) y las listas de fin de año; después, `python -m scraper.pipeline --desde=enriquecer`.

**Historia.** Hasta el 5-dic-2026 se usaba una lista con dos familias escritas por el usuario y seis importadas una
vez, de forma mecánica, de su otro proyecto `agenda-conciertos` (que usa los estilos de Discogs). Esas seis no se
revisaron una a una y no estaban pensadas para discos nuevos.

### 3. Reglas que puso el usuario (y siguen en vigor)

- **Lista cerrada.** Un disco puede tener varios subgéneros, pero solo de esta lista.
- **Alias por subgénero**: las distintas formas de escribir la misma etiqueta en las fuentes («alt country»,
  «alternative country», «insurgent country» → alt-country).
- **Las etiquetas que no encajan se preguntan una sola vez al LLM** («¿a qué subgénero de esta lista corresponde, o a
  ninguno?») y la respuesta se guarda en `data/mapeo_etiquetas.csv` (unas 7.000 etiquetas; la gran mayoría son
  «ninguno»: nombres de grupos, sellos o ciudades). Nunca se repite la pregunta.
- **Nunca se crean subgéneros nuevos automáticamente**: se proponen y los decide el usuario.
- **Fronteras**: ya no hay subgéneros «frontera» (todas las familias son foco); la regla sigue en el código por si
  vuelve a hacer falta.

### 4. Cómo se decide el subgénero de cada disco (decisiones mías, medidas)

Cada disco junta etiquetas de varios sitios y cada sitio pesa distinto (`reglas.pesos_origen` en el YAML):

| De dónde viene la etiqueta | Puntos |
|---|---|
| La web que anuncia o reseña el disco (prensa del género), Discogs | 3 |
| Bandcamp, primera etiqueta de MusicBrainz, Last.fm, Wikidata, descripción | 2 |
| Resto de MusicBrainz, categoría de la web, iTunes | 1 |

- Gana el subgénero con más puntos; los demás se añaden solo si tienen **al menos la mitad** de puntos que el primero
  (`apoyo_minimo_relativo: 0.5`). Esta cifra se eligió con la muestra revisada a mano
  (`data/revision_clasificacion.csv`): pasó de 37 a 41 aciertos de 45 sin estropear ninguno.
- **Como mucho 4 subgéneros** por disco (`max_subgeneros`).
- En textos libres solo cuentan alias de 2 palabras o más («western Pennsylvania» no es western).
- Etiquetas sin ninguna palabra de género se descartan sin preguntar al LLM.
- La familia sale de los subgéneros. Las genéricas («country», «metal», «rock») suman su familia aunque no haya
  subgénero.
- **Tres capas, misma salida** (N9.103-4.13, 20-dic-2026): `scraper/clasificar.py` separa `interpretar` (lee etiquetas y descripciones → puntos
  y rastro), `decidir` (política de `data/clasificacion.yaml` → subgéneros y motivo) y `aplicar` (según la fuente y el tipo del disco →
  familias o descarte). `clasificar_disco` solo las encadena. Prueba de equivalencia congelada: `tests/test_clasificar_equivalencia.py`
  (302 discos reales con su salida de antes; medido además en los 17.188 de la rama `datos`: 0 discos con salida distinta).
- **La regla «sin palabra de género» ya no se guarda** (N9.103-4.7): `clasificar` la calcula al momento (`reglas.mapeo_regla_al_momento: true`)
  y `python -m scraper.mapear` quita del mapeo las filas `regla`/«ninguno» que la regla recalcula (en los datos reales, 9.230 filas de 15.171;
  quedan 18 que llevan palabra de género o las resuelve la regla de palabras y se revisan con `--auditar`). Clasificación idéntica en 17.188 discos.
- **Historial por pasada** (N9.103-4.9): el bloque `clasificacion` de `estado_fuentes.json` guarda por pasada `version_reglas`, `discos`,
  `cambian_subgenero_segunda_pasada`, `etiquetas_pendientes` y `acierto` (% contra la muestra revisada, por conjunto), y conserva las 30 últimas.
- **Alias dudosos** (N9.103-4.5/4.6): `data/revision_alias.csv` (10 discos por alias) ya está revisado; los alias «amplios» de
  `taxonomia.yaml` (`alias_amplios`) solo cuentan con condiciones. R&B y vaporwave se quedan como decidió el usuario; ningún subgénero nuevo.

### 5. Cómo se comprueba solo cada semana (`scraper/validar.py`)

- `taxonomia_util`: cada subgénero con ≥ 10 discos y ninguna familia por encima del 30 % (`validacion` en
  `data/config.yaml`).
- `muestra_de_referencia`: los discos revisados a mano (`data/revision_clasificacion.csv`) se comparan cada semana, uno a
  uno, con su clasificación actual.
- `coherencia_fuentes`: un disco que viene de una web de country tiene que acabar con algún subgénero de country (≥ 90 %).
- `taxonomia_valida`: ningún disco tiene un subgénero o una familia que no estén en el YAML.
- `taxonomia_traducida`: cada familia, grupo y subgénero tiene su nombre y su explicación en inglés.
- `mapeo_sin_pendientes`: no quedan etiquetas sin preguntar que dejen discos sin subgénero.
- `doc_taxonomia`: este documento nombra todas las familias.
## N9.105 Estado del arte: clasificar género y subgénero

*(14-dic-2026. Estudio hecho desde cero a petición del usuario. Búsquedas y lecturas de la propia sesión, con fecha y enlace; pruebas sobre la muestra revisada `data/revision_clasificacion.csv` con los datos reales de la rama `datos`. Los scripts de prueba no se guardan en el repositorio: las cifras se pueden repetir con la tarea N9.105-2.)*

### 1. Resumen en cuatro líneas

1. **Ninguna fuente publicada ofrece nuestros 54 subgéneros ya hechos.** Todas hablan de «géneros» a su manera (de 15 a más de 1.000 etiquetas) y hay que traducirlas a nuestra lista cerrada. Esa traducción es lo que ya hacemos con alias y mapeo.
2. **Lo que hoy decide es la calidad de las etiquetas, no el método de sumarlas.** Votar con pesos aprendidos, o entrenar un modelo con las etiquetas que ya tenemos, da lo mismo que el sistema actual (diferencias dentro del margen de error de una muestra de 178 discos).
3. **Donde de verdad falla el sistema actual es en los discos con pocas etiquetas** (el 20 % de la muestra): ahí acierta el 69 %. Un LLM que lee las pocas pistas que hay (artista, título, etiquetas sueltas) llega al 91 % en la misma prueba, con la salvedad de la sección 5.
4. **Recomendación: híbrido.** Reglas cuando varias fuentes distintas coinciden (decide así el 38 % de los discos), y el LLM del plan Pro, con la evidencia por delante y una confianza guardada, para el resto. Audio, no. Entrenar un modelo propio, no (de momento).

### 2. Taxonomías y fuentes existentes (lo que hay en 2026)

| Fuente | Estructura | Licencia y uso permitido (lo que se pudo comprobar) | Discos nuevos |
|---|---|---|---|
| **MusicBrainz** (géneros) | Lista plana de más de mil géneros; son las etiquetas de la comunidad que están en una lista aprobada, y se votan ([musicbrainz.org/doc/Genre](https://musicbrainz.org/doc/Genre), [lista](https://musicbrainz.org/genres), leídas el 14-dic). No tiene jerarquía. | El nombre del género es CC0; **las asociaciones género-disco/artista son «datos suplementarios» CC BY-NC-SA 3.0** ([MusicBrainz Database](https://musicbrainz.org/doc/MusicBrainz_Database)): uso no comercial con atribución. API: 1 petición por segundo ([límite](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting)). | Etiquetas en el 62 % de nuestros discos (8.119 de 13.013), pero a menudo solo del artista, no del disco. Es la fuente principal hoy. |
| **Discogs** (géneros y estilos) | Dos niveles: género amplio y «estilo» (un artículo de 2017 contaba 11 géneros y 442 estilos; hoy no pude confirmar la cifra porque la página de normas devuelve 403). | Volcados mensuales en **CC0**; la API tiene condiciones propias y datos «restringidos» (imágenes de usuario) ([términos](https://support.discogs.com/hc/en-us/articles/360009334593), vistos solo por búsqueda: la página devolvió 403). | Solo 929 discos (7 %), porque hoy se pide a la API solo cuando falta subgénero. **El volcado CC0 cubriría todo sin peticiones.** |
| **Wikidata** (género musical, P136) | Grafo de géneros con «subgénero de», enlazado a MusicBrainz (P8052) | CC0 | Casi solo artistas conocidos: 447 discos (3 %). |
| **Every Noise at Once** | ~6.300 géneros de Spotify | Sigue en línea, pero su autor fue despedido en 2023 y **ya no se actualiza con discos nuevos** ([Billboard Canadá](https://ca.billboard.com/business/streaming/spotify-s-former-data-alchemist-gives-every-song-a-genre)) | Nula. No usar. |
| **Spotify** (género del artista) | Etiquetas de artista | Desde el 27-nov-2024 las aplicaciones nuevas pierden «artistas relacionados», recomendaciones y características de audio ([aviso oficial](https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api)); el aviso no menciona los géneros de artista, no pude confirmar si siguen. | No probado; además es género del artista, no del disco. |
| **Apple / iTunes** | Un solo género por disco, muy grueso («Rock», «Alternative») | Unas 20 peticiones por minuto ([documentación](https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/Searching.html)) | 321 discos (2 %). Útil solo como pista de familia. |
| **Deezer** | Géneros gruesos | API pública | 3.554 discos (27 %), pero casi siempre «Rock», «Pop»: dice la familia, no el subgénero. En la muestra apenas aporta. |
| **Last.fm** (etiquetas) | Etiquetas libres de usuarios, ordenadas por votos | Condiciones de la API: **solo uso no comercial**, y piden avisar antes ([condiciones](https://www.last.fm/api/tos)). Necesita clave y hoy no la tenemos. | 0 discos (sin clave). |
| **Bandcamp** (etiquetas) | Un género principal de una lista fija y etiquetas libres del artista; la ortografía exacta importa ([ayuda de Bandcamp](https://get.bandcamp.help/en/articles/15263096-what-are-tags-and-how-do-i-use-them)) | `robots.txt` (leído el 14-dic): las páginas `/tag/` no están prohibidas; sí `/api/` y `/search`. Máximo 1 petición cada 4 s (regla del usuario). | Muy buenas para indie y sellos pequeños; ya entran dentro de `etiquetas_musicbrainz_bandcamp`. |
| **AllMusic** | Géneros y estilos de editores (muy buena calidad) | `robots.txt` no se pudo leer (403); no hay API pública gratuita que haya encontrado. **Sin permiso claro: no usar.** | — |
| **RateYourMusic** | Árbol de géneros muy fino hecho por la comunidad | `robots.txt` no se pudo leer (403); la comunidad avisa de que sus condiciones prohíben rastrear y no hay API oficial. **No usar.** | — |

Regla del proyecto: ante un 403 o un captcha no se intenta rodear. Por eso AllMusic, RateYourMusic y la página de normas de Discogs quedan sin verificar.

### 3. Métodos

| Método | Qué hace | Lo que dice la literatura y lo que se pudo comprobar |
|---|---|---|
| **Reglas de etiquetas y alias** (lo actual) | Etiqueta → alias → subgénero; suma de puntos por origen | Simple, auditable, gratis. Falla con etiquetas nuevas o ruidosas. |
| **Voto ponderado entre fuentes** | Cada fuente aporta una probabilidad = su acierto medido | Medido aquí (sección 4). |
| **Aprendizaje supervisado sobre etiquetas** | Un clasificador (regresión logística sobre letras sueltas de las etiquetas) | Medido aquí con pseudo-etiquetas; con las 178 etiquetas humanas no hay datos para entrenar. |
| **Embeddings de texto** | Representar las etiquetas con un modelo de lenguaje y buscar el subgénero más cercano | **No medido**: no hay modelo descargado en esta máquina ni permiso para bajarlo sin necesidad. Esperable: parecido al supervisado, algo mejor con etiquetas raras. |
| **Audio** (Essentia/Discogs-EffNet 400 estilos, MTG-Jamendo 87 géneros, CLAP, MERT) | Un modelo escucha el disco | Existen y funcionan para poner etiqueta a un fragmento; las pruebas públicas usan conjuntos de 10 géneros (GTZAN) o miden con áreas bajo la curva (ROC-AUC), no con el acierto que nos interesa ([MARBLE](https://arxiv.org/pdf/2306.10548), [MTG-Jamendo](https://github.com/MTG/mtg-jamendo-dataset)); un trabajo de 2013 documenta que GTZAN tiene repeticiones y etiquetas mal puestas ([Sturm](https://arxiv.org/abs/1306.1461)). Los modelos de Essentia son **CC BY-NC-SA 4.0** ([Essentia](https://essentia.upf.edu/models.html)). El proyecto AcousticBrainz, que daba este tipo de datos ya calculados, **se cerró en 2022** por baja calidad ([MetaBrainz](https://community.metabrainz.org/t/acousticbrainz-making-a-hard-decision-to-end-the-project/572828)). **Hace falta el audio** y no lo tenemos (las vistas previas de Deezer o Apple tienen condiciones de uso propias). No viable sin audio. |
| **LLM con evidencia y confianza** | Se le da artista, título y todas las etiquetas por fuente y devuelve subgéneros de la lista cerrada, con su confianza | Medido aquí con una prueba (sección 4). La literatura de 2025-26 dice que la confianza que el modelo declara suele servir para decidir cuándo abstenerse, pero depende de la tarea y no es fiable por sí sola ([estudio 2025](https://arxiv.org/html/2505.23854v1), [otro de 2026](https://arxiv.org/html/2605.27752)): por eso se mide contra la muestra. No encontré un estudio serio de LLM clasificando género desde metadatos de discos. |
| **Híbrido** | Reglas si varias fuentes coinciden; LLM si no | Medido aquí. |
| **Multietiqueta jerárquica** | Predecir a la vez familia, grupo y subgénero | Nuestra lista ya es un árbol (familia, grupo, subgénero): se aprovecha para **medir**, no hace falta un modelo jerárquico. |

### 4. Mediciones sobre nuestra muestra

**Cómo se midió.**
- Muestra: las 178 filas de `data/revision_clasificacion.csv` que tienen «esperado» (los discos revisados a mano). No existía una división calibración/prueba; **la hice yo**: según el identificador del disco, mitad a calibración (82 discos) y mitad a prueba (96). Todo lo que se ajusta (pesos, umbrales) se ajusta solo en calibración y se mira en prueba.
- Etiquetas por fuente: reconstruidas de las cachés (`data/cache/`) para cada disco.
- «Acierto» = lo que ya mide `muestra_de_referencia`: sale algún subgénero esperado y ninguno de los prohibidos. «Exacto» = el conjunto es idéntico al esperado (muy estricto: el esperado es «cualquiera de estos»). «Principal» = el primer subgénero es uno de los esperados. «Familia» = la familia del principal es una esperada. «hF» = F1 jerárquica (se cuentan también el grupo y la familia de cada subgénero; así un fallo cercano cuesta menos que uno lejano; es la medida de Kiritchenko y otros, [descripción](https://hiclass.readthedocs.io/en/v4.9.0/algorithms/metrics.html)). «Cob.» = discos con alguna respuesta.

| Opción | Calibración (82): acierto · exacto · principal · hF | Prueba (96): acierto · exacto · principal · hF | Cob. |
|---|---|---|---|
| **Producción actual** (puntos por origen) | 92,7 · 52,4 · 89,0 · 83,3 | 87,5 · 40,6 · 79,2 · 77,9 | 100 % |
| Solo MusicBrainz, mapeo directo | 76,8 · 28,0 · 64,6 · 73,9 | 74,0 · 21,9 · 64,6 · 68,3 | 80 % |
| Solo la web que reseña el disco | 47,6 · 24,4 · 46,3 · 52,2 | 36,5 · 19,8 · 35,4 · 43,5 | 38-50 % |
| Solo Discogs / Deezer / iTunes / Wikidata / TheAudioDB | de 1 a 9 | de 0 a 6 | 1-15 % (solo se descargan si faltaba subgénero) |
| **Voto ponderado** (peso de cada fuente = su acierto en calibración, umbral elegido en calibración) | 91,5 · 48,8 · 79,3 · 81,2 | 87,5 · 34,4 · 70,8 · 72,9 | 100 % |
| **Supervisado** sobre pseudo-etiquetas (6.000 discos, letras sueltas de las etiquetas; p ≥ 0,3) | 90,2 · 34,1 · 79,3 · 76,7 | 91,7 · 36,5 · 82,3 · 78,1 | 97 % |
| **LLM-juez simulado** (Claude, una pasada, ve las etiquetas por fuente y no ve la nota) | 93,9 · 58,5 · 91,5 · 85,2 | 94,8 · 49,0 · 89,6 · 81,6 | 99-100 % |
| **Híbrido** (reglas si ≥ 2 grupos de fuentes coinciden en el principal; si no, LLM) | 95,1 · 62,2 · 92,7 · 85,1 | 95,8 · 54,2 · 91,7 · 84,7 | 100 % |

Pesos aprendidos (acierto de cada fuente en calibración): web 0,76 (solo cuando su etiqueta se reconoce), MusicBrainz 0,54-0,58, Discogs 0,62, TheAudioDB 0,53. Es decir: **la fuente web acierta más cuando tiene algo reconocible, pero lo tiene en pocos discos**; el peso fijo actual (3, 2, 1) no está mal ordenado.

**Discos con pocas etiquetas** (35 de 178: sin ninguna etiqueta de MusicBrainz que se reconozca): producción 68,6 % de acierto y 66,4 de hF; LLM-juez 91,4 % y 87,7; voto de la web sola 42,9 %. Es la única diferencia grande de todo el estudio.

**Lectura honesta.**
- Con 178 discos el margen de error es de unos ±7 puntos en el acierto: las diferencias de 2 a 5 puntos entre producción, voto y supervisado **no son diferencias**. Solo se sostienen la de los discos pobres (22 puntos) y, con menos fuerza, la del «principal» (79 → 90 en prueba).
- La comparación con producción **favorece a la producción**: muchas filas «correctas» de la muestra se apuntaron al revisar lo que producción ya había decidido.
- El 38 % de los discos (67 de 178) los decidirían las reglas por acuerdo de fuentes; los demás pasarían al LLM.

### 5. Lo que no pude medir o no vale tanto como parece

1. **El LLM-juez no es independiente.** Lo hice yo (Claude), una sola pasada, en la misma sesión; la muestra «esperada» también la escribieron sesiones de Claude mirando las mismas etiquetas, y antes de juzgar vi cuatro filas de la solución al abrir el archivo. Es un techo optimista. Una prueba limpia necesita: muestra nueva, etiquetada por otra vía (una persona o fuentes distintas), y el juicio hecho por la Action con el token del plan, sin ver la solución.
2. **La muestra está contaminada de origen** (sección anterior) y tiene pocos discos por subgénero (178 filas para 54 subgéneros: unos 3 por subgénero). No mide por subgénero.
3. **No medido:** modelos de audio (sin audio, y con licencia no comercial), embeddings de CLAP o MERT, embeddings de texto, Last.fm (sin clave), AllMusic y RYM (sin acceso permitido), Spotify (sin confirmar), calidad real de la «confianza» del LLM (hay que calibrarla con una muestra nueva).
4. **Discogs, Deezer, iTunes, Wikidata** salen con cobertura baja porque la recogida solo los pide cuando no había subgénero; no es que sean malos, es que casi no se midieron.
5. **Coste del LLM sobre todo el catálogo:** 13.013 discos no caben de una vez en una sesión del plan; el trabajo por lotes se hace en la Action semanal (regla 8). Los 1.391 discos sin subgénero y los discos nuevos de cada semana sí caben.
6. Decisiones del usuario que este estudio **no toca**: «R&B» dentro de soul-blues y vaporwave dentro de synthwave se quedan como están.

### 6. Recomendación

**Camino elegido: híbrido con evidencia (reglas + LLM del plan Pro), lista cerrada intacta.**

1. **Mantener las reglas** para los discos donde al menos dos grupos de fuentes (web, MusicBrainz/Bandcamp, Discogs, Deezer/iTunes, Wikidata, TheAudioDB) coinciden en el subgénero principal. Son baratas, auditables y aciertan.
2. **Mandar al LLM solo el resto** (discos con una fuente, o ninguna reconocible, o con contradicción): se le da artista, título, etiquetas por fuente y la lista cerrada, y devuelve hasta 3 subgéneros con su confianza y la etiqueta que más pesó. Se guarda en `evidencia` (ya existe el campo desde N9.102-2.3). Debajo de un umbral, **se abstiene** (sin subgénero y con motivo), que es lo que pide el contrato actual.
3. **Medir mejor antes de creerse nada:** muestra nueva y ciega (300 discos, por subgénero y por origen de etiquetas), y añadir a `validar` el acierto del principal, la F1 jerárquica y el acierto con abstención («acierto al decidir en el 90 % de los discos»).
4. **Más fuentes baratas y legales:** el **volcado mensual de Discogs (CC0)** y el de MusicBrainz, leídos sin peticiones, en lugar de la API. Sirven de evidencia extra para casi todos los discos con artista conocido.
5. **No ahora:** audio (no hay audio, licencia NC, y el gasto de montar y mantener algo que no se puede medir con 178 discos), modelo propio entrenado (no hay etiquetas humanas suficientes; con pseudo-etiquetas solo repite lo que ya hace producción), Every Noise, RateYourMusic y AllMusic.
6. **Cuándo rehacerlo:** si con la muestra ciega el híbrido no llega a 85 % de acierto en prueba, o si se juntan 1.000 discos revisados por una persona (entonces sí tiene sentido entrenar un modelo propio).

### 7. Comparativa final

| Opción | Acierto medido (prueba, 96 discos) | Coste | Cobertura de discos nuevos | Licencia / legalidad | Esfuerzo |
|---|---|---|---|---|---|
| Reglas actuales | 87,5 % (sesgo a favor) | 0 | 100 % (el 10,7 % sin subgénero) | Todo lo usado es legal | Hecho |
| Mapeo directo MusicBrainz | 74,0 % | 0 | 62-80 % | CC BY-NC-SA (no comercial) | Bajo |
| Mapeo directo Discogs (volcado) | No medido (3 % de cobertura en la muestra) | 0 | Pendiente de medir con el volcado completo | CC0 | Medio |
| Voto ponderado aprendido | 87,5 % | 0 | 100 % | = reglas | Bajo; no mejora de forma medible |
| Supervisado sobre etiquetas | 91,7 % (pseudo-etiquetas) | 0 | 97 % | = reglas | Medio; repite a producción |
| Embeddings de texto | No medido | 0 (modelo local) | Como el supervisado | Depende del modelo | Medio |
| Audio (Essentia, CLAP, MERT) | No viable sin audio | Cómputo + descarga | 0 % sin audio | NC en Essentia; vistas previas con condiciones | Muy alto |
| LLM con evidencia | 94,8 % (optimista) | Cuota del plan, por lotes en la Action | 100 % | Sin API de pago | Medio |
| **Híbrido** | **95,8 % (optimista)** | Cuota, solo ~62 % de los discos | 100 % | Sin API de pago | Medio |

### 8. Tareas derivadas (para apuntar en `data/tareas.yaml`)

| Id sugerido | Qué cambia | Cómo se valida |
|---|---|---|
| N9.105-1 | **Muestra ciega nueva:** 300 discos de 2026 (estratificados por familia y por si tienen o no etiquetas de MusicBrainz), etiquetados por una persona o por una vía distinta de la clasificación, y guardados con su división calibración/prueba fija (columna `conjunto`) en `data/revision_clasificacion.csv`. | `muestra_de_referencia` lee la columna; prueba: ≥ 5 discos por subgénero y 100 de ellos con origen «sin etiquetas MB». |
| N9.105-2 | **Métricas nuevas en `validar`:** acierto del principal, F1 jerárquica (subgénero, grupo, familia), acierto por familia y acierto con abstención. Repite además las tablas de esta sección (script en `scraper/`, no en `docs/`). | Comprobación nueva en `docs/validacion.md`; prueba con una muestra pequeña de ejemplo. |
| N9.105-3 | **Lector del volcado mensual de Discogs (CC0)** y del volcado de MusicBrainz: estilos y géneros por disco y artista sin peticiones, como origen nuevo `discogs_volcado` en `data/clasificacion.yaml`. | Cobertura medida sobre los 13.013 discos antes y después; acierto con la muestra N9.105-1. |
| N9.105-4 | **Juez LLM por lotes en la Action** (token del plan, sin API de pago): entrada = artista, título, etiquetas por fuente y lista cerrada; salida = ≤ 3 subgéneros + confianza + etiqueta clave; solo para los discos sin acuerdo de ≥ 2 grupos de fuentes. Resultado en `evidencia` con `via: llm`; nunca crea subgéneros. | Prueba con salidas simuladas (formato, ids válidos, tope de 3); medición en la muestra ciega con el juicio hecho por la Action. |
| N9.105-5 | **Modelo «híbrido»** en `clasificar.py` (interruptor en `data/clasificacion.yaml`, hoy `evidencias` no implementado): regla de acuerdo de fuentes, umbral de confianza y abstención con motivo `baja_confianza`. | Debe superar a producción en la muestra ciega (principal y hF) y no empeorar ninguna fila de la muestra actual sin revisión. |
| N9.105-6 | **Calibración de la confianza del LLM:** tabla confianza declarada frente a acierto real, y umbral de abstención elegido en calibración y comprobado en prueba. | Comprobación semanal: acierto de los discos con confianza alta ≥ 90 %. |
| N9.105-7 | **Los 1.391 discos sin subgénero** (10,7 %): pasarlos por el juez (N9.105-4) y revisar a mano una muestra de 50 de lo que decida. | Baja del porcentaje sin subgénero por debajo del 8 % (objetivo de N9.102-2) sin bajar el acierto de la muestra ciega. |
| N9.105-8 | **Audio: opción cerrada** (ver «Cierre de la opción de audio» abajo). | La sección recoge la decisión; `test_docs` en verde. |

*Fuentes consultadas el 13 y 14-dic-2026: las enlazadas arriba. Páginas que devolvieron 403 y por tanto no se leyeron: Discogs (términos y normas de géneros, `robots.txt`), AllMusic y RateYourMusic (`robots.txt`), Last.fm (condiciones, solo por resumen de la búsqueda).*

### 9. Métricas nuevas (N9.105-2) y muestra ciega (N9.105-1, diseño)

**Métricas** (`scraper/clasificacion_metricas.py`, funciones puras con pruebas en `tests/test_clasificacion_metricas.py`; repiten las tablas de la sección 4 sin script suelto). Sobre las filas revisadas con lista completa de subgéneros esperados (`casos_desde_filas`):
- **Acierto del principal:** el primer subgénero predicho está entre los esperados.
- **F1 por nivel** (subgénero, grupo, familia): precisión y recuerdo agregados tras proyectar predicho y esperado al nivel.
- **F1 jerárquica (hP, hR, hF):** cada conjunto se amplía con grupo y familia; da crédito parcial a acertar la familia con el subgénero equivocado.
- **Acierto por familia** (la familia esperada contra la del principal) y **acierto con abstención** (cobertura y acierto solo sobre lo que el código se atrevió a clasificar; predicción vacía = abstención).
- Las filas «fuera», las por revisar y los discos desaparecidos no entran. Engancharlo en `validar.py` queda pendiente de quien toque ese fichero: una comprobación que llame a `metricas(casos_desde_filas(leer_muestra(), c.discos), arbol_de_taxonomia(c.tax_datos))` y escriba el resultado en `docs/validacion.md`.

**Muestra ciega nueva: procedimiento reproducible** (solo diseño; no se ha generado ninguna etiqueta):
1. **Universo:** discos de 2026 con fecha de lanzamiento en 2026 que no estén ya en `data/revision_clasificacion.csv` (ninguna fila repetida, ni por `id` ni por artista y título).
2. **Estratos:** familia predicha (más «sin familia») × si el disco tiene o no etiquetas de MusicBrainz. Tamaño total 300, con al menos 100 sin etiquetas MB y al menos 5 por subgénero de `data/taxonomia.yaml`; los estratos pequeños entran enteros y el resto se reparte en proporción.
3. **Aleatoriedad fija:** dentro de cada estrato se ordenan los discos por `sha256(semilla + id)` y se toman los primeros; la semilla va en `data/config.yaml` y la selección es la misma en cualquier máquina. Se guarda la lista de ids antes de etiquetar.
4. **División fija:** `conjunto` = `prueba` para toda la muestra nueva (ciega); la de calibración no se toca. Nadie ajusta reglas mirando estas filas.
5. **Etiquetado independiente:** la persona o la vía que etiqueta ve artista, título, portada y reseñas, **no** las etiquetas ni la predicción de la clasificación (se ocultan `subgeneros`, `familias` y `prediccion` al revisor). Se marca `revisor` (hoy `claude`, porque el usuario no puede revisar: la medida es optimista) y `revision` = `correcto`/`corregido`.
6. **Sin inventar:** si no hay evidencia suficiente, la fila queda `no_verificable` y no cuenta en el acierto. La prueba de N9.105-1 comprueba los mínimos de los puntos 2 y 4.

### Cierre de la opción de audio (N9.105-8)

**Decisión: no se clasifica por audio.** Motivos: (1) el proyecto no tiene acceso a audio de los discos: solo metadatos y las vistas previas de terceros, cuyas condiciones no permiten bajarlas en masa y que no cubren todos los discos; (2) los modelos útiles (Essentia/Discogs-EffNet, MTG-Jamendo, y los de CLAP/MERT según su pesos) tienen licencia no comercial o dudosa y su coste de cómputo lo cargaría la Action; (3) no se podría medir: con 178 filas revisadas no hay con qué comparar contra la taxonomía de 54 subgéneros. **Alternativa adoptada:** el híbrido recomendado en la sección 1 (reglas con acuerdo de fuentes y juez LLM con evidencia textual). No se pide nada al usuario; solo se reabre si aparece una fuente de audio con licencia clara y una muestra con la que medir.

## TheAudioDB: decisión «solo género» (N9.103-5.9, 20-dic-2026)

**Pregunta:** ¿vale TheAudioDB como segunda opinión de los campos del ARTISTA (país, año de inicio, biografía), además de lo que ya aporta al género del disco?
**Medida** (`scraper/theaudiodb_artistas.py`; muestra guardada de 400 artistas en `tests/fixtures/theaudiodb_muestra.json`; la prueba reproduce tabla y decisión;
clave pública 123, mismo corte de nombre ≥ 0,86 que `enriquecer.theaudiodb`):

| Medida | Resultado |
|---|---|
| Artistas de la muestra | 400 |
| Encontrados | 153 (**37,2 %**); 4 con otro nombre (no cuentan) → 149 válidos |
| Con género | 111 |
| Con biografía | **0** |
| Acuerdo de país con MusicBrainz | **96,5 %** (111 de 115 comparables) |
| Acuerdo de año de inicio (solo grupos) | 84,6 % (55 de 65); para personas no se compara (MusicBrainz guarda el nacimiento y TheAudioDB el inicio de carrera: 33 casos) |
| País nuevo para los artistas sin país en MusicBrainz | **4,0 %** (de 100 sin país) |

**Decisión** (regla en `data/config.yaml` → `artistas.theaudiodb_decision`: acuerdo de país ≥ 95, de inicio ≥ 80 y país nuevo ≥ 10 % de los sin país): **`solo_genero`**.
Cumple los dos acuerdos pero no la ganancia (4 % < 10 %), y no aporta biografías. TheAudioDB **se queda exactamente como está** (género/estilo cuando lo demás no
resolvió, E4: 1.080 discos) y no se guarda como fuente de país, año ni biografía. Nunca se quita por esta medida. Sin verificar: los términos de uso de la clave 123 en una
web pública (N9.81-B-E4 sigue pendiente).

## Lectores de medios grandes: qué escribir y qué no (N9.103-3.9, 20-dic-2026)

Decisión tomada solo con lo ya documentado en el repo (robots.txt comprobado el 13-dic, sin peticiones nuevas); la tabla vive en `data/medios.yaml` → `lectores_pendientes`
y la comprueba `tests/test_medios_lectores.py`. «Cobertura Wikipedia» = reseñas de ese medio que ya entran por la tabla «Album ratings» de Wikipedia; un lector directo solo
añade lo reciente y lo que Wikipedia no recoge. Orden por retorno y por riesgo.

| Orden | Medio | Decisión | Vía | Nota | Espera | Cobertura Wikipedia | Dónde gana |
|---|---|---|---|---|---|---|---|
| 1 | Pitchfork | **leer** (hecho) | feed de reseñas para lo reciente + sitemap; nunca el buscador (lleva «?», vetado) | 0–10 en la ficha (`musicRating.score`) | 2 s | 340 | indie, rock, synth |
| 2 | Consequence | **leer** (sin verificar en vivo) | solo sitemap + fichas; el **feed ya está vetado** por robots.txt (`Disallow: /feed/`, releído el 20-dic) y `?s=` también | letra A+…F en el JSON-LD de la ficha (la convierte `nota_10`) | 2 s | no medida | indie, rock, pop |
| 3 | Mojo | **comprobar robots** | robots.txt no está documentado: una sola petición a robots.txt y a la portada de reseñas; si hay desafío o veto, descartar sin insistir | estrellas 0–5 | 2 s | 165 | rock |
| 4 | Clash | **descartado** | el 20-dic-2026 `sitemap_index.xml` contestó 403 de Cloudflare: bloqueo, parar y no insistir (regla del usuario); solo entra por Wikipedia (252 reseñas) | 0–10 | — | 252 | — |
| 5 | AllMusic | **descartado** | 403 con Cloudflare («Just a moment»): bloqueo, parar y no insistir (regla del usuario); solo entra por Wikipedia (444 reseñas) | estrellas | — | 444 | — |

Aviso de método: `python -m scraper.medios_rendimiento` (sin red) solo ordena; sobrevalora porque los discos sin reseña son los más oscuros. Estado (20-dic-2026): `scraper/medios_lectores.py` tiene
el lector de Pitchfork (feed + ficha, probado con una ficha y un feed reales recortados en `tests/fixtures/medios/`) y el de Consequence (sitemap + ficha JSON-LD,
probado **solo con fixture sintética**: el sitio no contestó y su estructura real está sin verificar). Todo pasa por `Navegador` (robots, ritmo) y se salta las
URL con «?» o de las rutas vetadas (`urls_vetadas`). Aún no se llama desde el pipeline (no se tocó `scraper/pipeline.py`); falta engancharlo y decidir el tope por carga.
