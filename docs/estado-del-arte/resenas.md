# Cómo obtener reseñas de discos: estudio de todas las vías (11-dic-2026)

Petición del usuario (mensaje 229): «estudio del arte en profundidad de cómo obtener reseñas de los discos al detalle, todas las
opciones posibles a bajo nivel». Objetivo de fondo: **aumentar al máximo la agregación de reseñas** (sin ella la app no sirve).

Reglas que acotan todo (CLAUDE.md): no saltarse captchas ni bloqueos; `robots.txt` respetado; **no gastar dinero**; sin inventar
datos; solo el plan Pro como LLM; secretos solo como secretos del repositorio. Una vía que las incumple se lista y se descarta.

## 0. Dónde estamos (medido hoy sobre `data/discos.json`, 12.913 discos)

| Reseñas por disco | Discos |
|---|---|
| 0 | **7.216 (56 %)** |
| 1 | 3.906 |
| 2 | 788 |
| 3 | 267 |
| 4 | 179 |
| 5 o más | 555 |

Reseñas guardadas por origen (28 orígenes): Wikipedia (tabla «Album ratings», con 4.647 críticas de AllMusic, Pitchfork, Clash…),
Angry Metal Guy 1.107, Americana Highways 957, Americana UK 927, Distorted Sound 702, KLOF 441, Get Ready to Rock 407, Blues Blast 284…
**Cuatro de cada diez reseñas salen de Wikipedia**, así que esa vía es la que más rinde por esfuerzo; las revistas pequeñas aportan
cola larga pero en pocos géneros.

La causa del hueco no es técnica: el 33 % de los discos solo viene de listas de lanzamientos («radares») y la mayoría son discos que
**nadie ha reseñado** (el 80 % del universo de MusicBrainz no es alcanzable por ninguna reseña, ver `docs/auditoria-carga.md` §9).
Por eso hay dos objetivos distintos: (a) encontrar reseñas que **existen y no leemos**; (b) aceptar que para el resto no existen.

## 1. Mapa de vías (de más a menos recomendable)

Leyenda de **estado**: ✔ ya en uso · ◐ en uso a medias · ○ no probada · ✘ descartada. «Verificado» = comprobado hoy en una fuente
oficial o midiendo; «no verificado» = lo dice un tercero o lo supongo, y hay que medirlo antes de construir.

### A. Datos abiertos y estructurados (la mejor relación coste/cobertura)

**A1. Tabla «Album ratings» de Wikipedia — ◐ (`scraper/criticas_wikipedia.py`).** Verificado: la plantilla `{{Album ratings}}` es la
vía recomendada por WikiProject Albums para los medios y notas; `{{Metacritic album}}` y `{{Metacritic album prose}}` dan la nota
de Metacritic y el número de reseñas ([plantilla](https://en.wikipedia.com/wiki/Template:Metacritic_album_prose)). Hoy solo leemos el
artículo de los discos enlazados desde «List of AAAA albums» (873 discos). Bajo nivel y mejoras posibles:
1. *Cobertura de enlaces*: MusicBrainz guarda la relación «Wikipedia» y Wikidata; resolver el artículo por el identificador
   `P1712`/enlace Wikidata en vez de por la lista alcanzaría los discos que no están en la lista del año.
2. *Lectura*: ya se usa `?action=raw` porque `robots.txt` de Wikipedia permite `/wiki/` y no la API ni `/w/` (decisión previa).
   Alternativa sin red: los volcados oficiales (`pages-articles`, más de 19 GB comprimido, multistream con índice: [Wikimedia](https://meta.wikimedia.org/wiki/Data_dumps/What%27s_available_for_download)),
   que no gastan peticiones pero sí disco y tiempo (sirve para una carga única en GitHub Actions, no en sesión).
3. *Plazo*: las críticas entran en el artículo en las primeras semanas; ya se relee solo el disco reciente.
4. *Cota*: solo existen para discos con artículo propio (un 1–3 % de los lanzamientos).

**A2. Wikidata — ○.** `P444` «review score» (puntuación recibida por una obra) existe ([propiedad](https://citygraph.abudhabi.nyu.edu/wiki/Property:P444));
no he podido verificar `P447` («reviewed by») ni cuántos álbumes de 2025-26 la tienen: **medir antes** con una consulta SPARQL
(`wdqs`), que tiene límites de tiempo; un volcado JSON es la alternativa. Hipótesis: casi todo lo que Wikidata sabe de notas
procede ya de la tabla de Wikipedia, así que aportaría poco nuevo. Se descarta como vía propia salvo que la medición diga lo contrario.

**A3. CritiqueBrainz (MetaBrainz) — ✘ (11-dic: su `robots.txt` prohíbe `/ws` y `/review`; no se usa).** Verificado: repositorio de reseñas con licencia Creative Commons (CC BY-SA o CC BY-NC-SA, a elección
del autor) sobre datos de MusicBrainz; las reseñas pueden apuntar a un *release group* y tiene servicio web ([blog](https://blog.musicbrainz.org/2014/05/19/announcing-the-beta-launch-of-critiquebrainz),
[documentación](https://critiquebrainz.readthedocs.io/)). **No he podido verificar** las rutas exactas ni el volumen de reseñas de
2025-26. Ventaja: ya usamos el mismo identificador (MBID de grupo de lanzamiento) y la licencia es explícita. Riesgo: pocos
usuarios, así que probablemente pocas reseñas actuales. Coste de medirlo: una petición por disco a ≤ 1/s (como MusicBrainz).

**A4. Volcados de datos de reseñas ya publicados — ✘ para novedades.** Hay conjuntos de investigación (p. ej. [MARD, UPF](https://www.upf.edu/web/mtg/mard),
reseñas de Amazon con metadatos de MusicBrainz) pero son históricos, no cubren 2025-26 y su licencia es de investigación.

**A5. Notas de usuarios de plataformas (Last.fm, Discogs, Genius) — ✘ para «reseñas» / ○ como señal.** Last.fm: la API `album.getInfo` devuelve
metadatos, lista de canciones y se puede buscar por MBID, pero exige clave de API ([documentación](https://www.last.fm/api/show/album.getInfo)); la decisión del
usuario fue **descartar Last.fm** (no deja crear cuenta). Genius: API con OAuth, trae metadatos y no reseñas. Discogs: ya tenemos
token, tiene valoraciones de comunidad (nota media y número) pero **no reseñas de crítica**; no verificado hoy el detalle del
endpoint de comunidad. Aportan «popularidad», no crítica.

### B. Agregadores de crítica (la nota ya está calculada)

| Agregador | Qué da | Estado | Motivo |
|---|---|---|---|
| Metacritic | Nota y n.º de críticas; reseñas con extracto | ✘ directo; ◐ vía Wikipedia | Bloquea robots; la nota llega por `{{Metacritic album}}` |
| AnyDecentMusic? | Nota ADM y reseñas con extracto | ✔ (210 reseñas) | Solo discos del momento |
| AOTY, RYM, AllMusic | Notas de crítica y de usuarios | ✘ | Cloudflare / `robots.txt`; regla del usuario: no saltarlo ([AllMusic robots.txt](https://www.allmusic.com/robots.txt) niega rutas de reseñas de usuarios) |
| Stereogum «Album of the Week» | 1 por semana | ✔ | |
| Under the Radar, Paste | Cloudflare | ✘ | |

Conclusión: **no hay agregador abierto con API**; las dos puertas legales son Wikipedia (A1) y AnyDecentMusic (ya).

### C. Revistas y blogs (la vía que ya usamos; es la que se puede escalar a bajo nivel)

Hay 80 fuentes configuradas en `data/fuentes.yaml`. Cinco están apagadas con motivo (Country Universe y Bluegrass Today: 0 discos en 5 meses;
Sleaze Roxx y Rock & Blues Muse: `robots.txt` prohíbe el feed; Punk Rock Theory: solo sencillos). Para **añadir** una revista:

1. **Descubrir el feed**: `/feed/` (WordPress), `/rss.xml`, `/atom.xml`; cabecera `<link rel="alternate" type="application/rss+xml">` en la
   portada; `sitemap.xml` o `news-sitemap.xml` (listas de URL con fecha, sin paginar el HTML).
2. **Comprobar permiso**: `robots.txt` (con `urllib.robotparser`, ya lo hace `scraper/http.py`) y los términos del sitio. En un estudio de 2026 el 84 % de las
   webs de música publican `robots.txt` ([Zyte](https://www.zyte.com/sowa/2026/industry/music)); el permiso de `robots.txt` **no** sustituye a los términos de uso.
3. **Paginar hacia atrás**: `?paged=N` (WordPress) hasta cubrir la ventana de 5 meses; ya está en `paginacion:`.
4. **Extraer título → artista/título del disco**: patrones con `{{ART}}`, `{{T}}`, `{{VERBO}}` (formato propio del proyecto); es la parte frágil
   y la que más tiempo cuesta por revista. La medida de éxito es «≥ 20 entradas con patrón de título» (tarea N0.27).
5. **Extraer nota**: regex de `x/10`, `x/5` o estrellas en el texto o en JSON-LD (ver C2).
6. **Identificar el disco**: emparejar por artista+título normalizado con nuestra base (`clave_nombre`), nunca crear discos nuevos desde una reseña sin fuente de lanzamiento.

**C2. Datos estructurados dentro de la propia página — ○ (mejora de bajo nivel, alto rendimiento).** Muchas revistas incrustan `schema.org`
(`Review`, `MusicAlbum`, `reviewRating.ratingValue`, `itemReviewed.byArtist`) en un `<script type="application/ld+json">`. Si existe, **no hace falta
escribir un patrón por revista**: se lee el JSON-LD y salen artista, título del disco, nota y autor. Pasos: (1) escribir un lector `jsonld`
genérico en `lectores.py`; (2) medir en las 80 fuentes actuales cuántas lo traen (una petición por fuente, dentro de la caché ya existente);
(3) activarlo como alternativa cuando el patrón de título falle. **No verificado** cuántas lo traen; hay que medirlo.

**C3. Cola larga con buscador de la propia revista — ○.** WordPress expone `?s=` y, a menudo, `/wp-json/wp/v2/posts?search=…` (API pública
de lectura). Sirve para el camino inverso: **dado un disco sin reseña, preguntar a las revistas que ya conocemos si lo reseñaron**
(hoy el flujo va revista → disco; esto lo invierte). Coste: una petición por revista y disco, así que solo para los discos con más
interés (p. ej. los 500 con más fama) y con el mismo ritmo cortés. Esta es la vía de «mayor agregación» para discos importantes.
Ojo: `wp-json` puede estar fuera de `robots.txt` en algunas webs; hay que comprobarlo por sitio.

**C4. Candidatas de revistas por abrir (no verificadas hoy).** PopMatters, Exclaim!, Clash, DIY, Slant, The Skinny, God Is in the TV, Backseat Mafia, Ghost Cult,
Metal Injection, Treble, American Songwriter, Tiny Mix Tapes, Albumism, NME, Uncut. El comprobador que lancé hoy para ver su `robots.txt` y su feed
**fue denegado por el sistema de permisos** y no lo repetí; lo único comprobado hoy (con `curl` sobre `robots.txt`) es que Consequence, Invisible Oranges y BrooklynVegan
llevan `Disallow: /feed/`; del resto solo sé que su `robots.txt` no mostraba esa línea, sin haber mirado su feed. Queda como paso 1 de N0.27 y necesita tu aprobación.

### D. Buscadores y noticias (para encontrar reseñas que no sabemos que existen)

**D1. GDELT DOC 2.0 — ○.** Verificado: búsqueda de texto completo gratuita, sin clave, ventana de unos 3 meses en los modos de listado
([GDELT](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)). Útil para descubrir **qué medios hablan de un disco** (`"Artista" "Título" review`),
no para extraer la nota. Calidad de cobertura musical: no verificada. Gratis pero con límites desconocidos; probar con 20 discos.

**D2. Google News / Bing News por RSS — ○ no verificado.** Un feed de búsqueda (`news.google.com/rss/search?q=…`) devuelve titulares y enlaces
de reseñas. Términos de uso: no verificados hoy. Mismo uso que D1 (descubrir) y mismas reglas.

**D3. Common Crawl (índice CDX y CC-NEWS) — ○.** Verificado: el índice permite consultar por dominio o prefijo ([blog](https://blog.commoncrawl.org/url-index)).
Sirve para **listar todas las URL de reseñas de una revista** sin pedirlas a la revista (cero carga sobre ella) y bajar solo la página
concreta del archivo. Limitación: va con meses de retraso (no sirve para el último mes) y el volumen es grande; es buena vía para el **histórico** de
cada revista nueva. Verificar antes: si las páginas objetivo están en el rastreo.

**D4. Wayback Machine (CDX) — ◐.** Ya se usó para ver AOTY/RYM; sirve como copia cuando el sitio actual bloquea, aunque se debe respetar la exclusión
de la fuente (no es una puerta trasera para lo que el usuario prohibió: AOTY/RYM/AllMusic quedan fuera).

**D5. API de buscadores de pago o con cuota — ✘.** Brave retiró su nivel gratuito en 2026 y cobra por consulta ([resumen](https://www.activepieces.com/blog/brave-search-api-pricing-plans-limits-cost-2026.md),
fuente secundaria); Google Programmable Search figura como cerrado a nuevos desarrollos en 2026 (no verificado); **la regla «no gastar dinero» lo descarta**.

### E. Redes sociales y vídeo (opinión, no crítica)

**E1. Bluesky — ○.** `app.bsky.feed.searchPosts` es público ([documentación](https://docs.bsky.app/docs/api/app-bsky-feed-search-posts)), pero hay
informes de 403 en el host público y de errores al paginar con `cursor`; hay que probarlo. Da menciones, no reseñas con nota.

**E2. Reddit — ✘.** Nivel gratuito solo para uso personal, moderación, accesibilidad e investigación no comercial; 100 consultas/min con OAuth
([resumen de 2026](https://www.citybiz.co/article/868288/reddit-api-pricing-in-2026-what-youll-actually-pay-at-every-tier/)); fuentes en conflicto sobre el cierre de nuevos accesos. Riesgo de términos y de continuidad: descartada.

**E3. YouTube — ○ señal.** `search.list` cuesta 100 unidades de las 10.000 diarias ([cuotas](https://developers.google.com/youtube/v3/determine_quota_cost)): unas
100 búsquedas al día. Sirve para encontrar vídeos de reseña (p. ej. de críticos con canal) pero la nota está en el vídeo, no en datos. Necesita clave
(secreto del repositorio, gratis). Valor bajo para extraer reseñas; se deja como señal de interés.

**E4. Mastodon — ○.** Líneas de tiempo por etiqueta públicas sin clave; mismo valor bajo que E1.

### F. Reseñas de usuarios de tiendas y plataformas (Bandcamp, Amazon, Qobuz, Apple Music)

- **Bandcamp**: la página del disco tiene comentarios de fans y «Bandcamp Daily» (ya ✔, 88 reseñas). Regla del usuario: ≤ 1 petición cada 4 s.
- **Apple Music / Spotify**: texto editorial («Editors' Notes» en Apple) sin API gratuita cómoda; **no verificado**; Spotify no da reseñas.
- **Amazon/Qobuz**: términos que prohíben extracción; descartadas.

### G. Generación y enriquecimiento con LLM (solo plan Pro; nunca de pago)

El LLM **no puede inventar reseñas** (regla del usuario). Sí puede **extraer** de forma fiable de texto ya leído: nota, resumen de una línea,
sentimiento, género. Ya está `scraper/llm.py` y `etiquetas_llm.py`. Aplicaciones válidas: (1) leer la página de una reseña cuando el patrón
falla y devolver `{artista, título, nota}`; (2) resumir a una frase la reseña en inglés (citando, no inventando); (3) puntuar el
sentimiento para revistas sin nota (marcado como «estimada»). Limitación: la cuota del plan; por eso va en la Action con `CLAUDE_CODE_OAUTH_TOKEN`,
que el usuario dijo que **no** pondrá → solo en sesión y a pequeña escala. Prioridad baja.

## 2. Lo que no se puede (y por qué)

| Vía | Por qué no |
|---|---|
| AOTY, RYM, AllMusic, Under the Radar, Paste | Cloudflare / robots: se deja de insistir |
| Metacritic directo, Amazon, Qobuz | Bloqueo o términos |
| Reddit | Términos y cuota |
| API de pago (Brave, SerpAPI, Spotify Premium…) | «No gastar dinero» |
| Reseñas generadas por LLM sin fuente | «No inventar datos» |
| Proxys o servicios intermedios para saltarse bloqueos | Regla explícita |

## 3. Orden recomendado (cada paso se mide antes de seguir)

1. **A1+: encontrar el artículo de Wikipedia de más discos** (por Wikidata/MusicBrainz, no solo por la lista del año). Medir: discos con tabla antes/después. Es la vía que ya rinde el 40 %.
2. **C2: lector JSON-LD** y medir en las 80 fuentes cuántas lo traen. Sin patrón por revista = escalar casi gratis.
3. **C3: búsqueda inversa** en las revistas conocidas para los 500 discos de más fama sin reseña. Mayor agregación para los discos que importan.
4. **A3: CritiqueBrainz**: 100 discos de muestra para medir si tiene algo de 2025-26.
5. **C4: revistas nuevas**, de una en una, con la comprobación de `robots.txt` y la prueba de 20 entradas (N0.27).
6. **D1/D3 (GDELT y Common Crawl)** solo para *descubrir* y para el histórico de revistas nuevas.
7. **G (LLM)** al final, para rescatar páginas que el patrón no entiende.

Techo realista (hipótesis, **no medida**): con 1–4 se puede bajar de 56 % a 45–50 % sin reseña; más allá hace falta que existan reseñas, y para la mayoría
de discos de radar no existen. Cada cifra se confirmará con la medida de la tarea correspondiente; no se promete una cobertura.

## 4. Qué se puede repetir

El estudio se repite leyendo `data/discos.json` (tabla de la sección 0) y las comprobaciones de `validar.py` (`resenas_cobertura`, `solo_radar_max_pct`).
