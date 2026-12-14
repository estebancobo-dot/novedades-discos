# Validación automática · 2026-12-14

Generado por `python -m scraper.validar` (cada semana en la Action). Cada requisito de `data/requisitos.yaml` se comprueba solo, con los datos; nada se revisa a mano.

🟢 cumple · 🟡 aviso · 🔴 no cumple · ⚪ sin datos todavía · ⚫ sin comprobación automática

## Por capa

| Capa | 🟢 | 🟡 | 🔴 | ⚪ | ⚫ |
|---|---:|---:|---:|---:|---:|
| alcance | 1 | 0 | 0 | 0 | 0 |
| clasificacion | 7 | 2 | 1 | 0 | 0 |
| datos | 7 | 0 | 5 | 0 | 1 |
| descubrimiento | 4 | 0 | 1 | 0 | 0 |
| estudio | 2 | 0 | 0 | 0 | 0 |
| fuentes | 16 | 2 | 2 | 0 | 0 |
| informe | 0 | 0 | 0 | 0 | 1 |
| proceso | 0 | 0 | 0 | 0 | 3 |
| procesos | 14 | 5 | 2 | 0 | 3 |
| publicacion | 0 | 0 | 1 | 0 | 0 |
| reglas | 2 | 1 | 1 | 0 | 0 |
| validacion | 5 | 0 | 0 | 0 | 0 |
| web | 147 | 2 | 2 | 0 | 90 |

**Total: 330 requisitos** · cumplen 205 · aviso 12 · no cumplen 15 · sin datos 0 · sin comprobación 98

**Por severidad** (cierra la puerta solo lo que *bloquea*): bloquea 143 (🔴 5, 🟡 2) · vigila 175 (🔴 10, 🟡 10) · info 12 (🔴 0, 🟡 0)

Requisitos que bloquean y hoy no cumplen: C1 (fallo), J1 (fallo), J4 (fallo), J6 (fallo), L3 (aviso), L5 (aviso), R42 (fallo)

## Cambios bruscos frente a la ejecución anterior

- familia «synthdark»: 1533 → 3256
- familia «metal»: 2643 → 3460
- familia «indiepop»: 3011 → 4072
- familia «punkgarage»: 1416 → 2329
- fuente «popmatters»: 94 → 0
- fuente «americanauk»: 38 → 995
- fuente «klof»: 20 → 412
- fuente «glide»: 87 → 42
- fuente «americanahighways»: 21 → 1055
- fuente «getreadytorock»: 24 → 538
- fuente «louder»: 4000 → 10
- fuente «pauseandplay»: 71 → 2309
- fuente «tlobf»: 777 → 39
- fuente «sideline»: 64 → 937
- fuente «angrymetalguy»: 45 → 1186
- fuente «distortedsound»: 28 → 745
- fuente «radar_musicbrainz»: 356 → 8033
- fuente «radar_listenbrainz»: 468 → 18606
- fuente «radar_deezer»: 348 → 4681
- fuente «ohboy»: 30 → 10
- fuente «frontiers»: 49 → 4
- fuente «yearendlists»: 32895 → 13313
- fuente «beatsperminute»: 41 → 355
- motivo «fuera de la ventana»: 36 → 98
- motivo «idioma deu»: 80 → 129
- motivo «idioma fra»: 98 → 148
- motivo «idioma ita»: 28 → 51
- motivo «idioma jpn»: 42 → 63
- motivo «idioma spa»: 65 → 137
- motivo «idioma swe»: 27 → 37
- motivo «no es un disco»: 46 → 5
- motivo «reedición o formato especial»: 877 → 566
- motivo «tipo excluido»: 538 → 1298
- fuente «holler» ha dejado de dar discos (12 → 0)
- fuente «popmatters» ha dejado de dar discos (94 → 0)
- fuente «regen» ha dejado de dar discos (10 → 0)

## Comprobaciones que fallan o avisan

- 🔴 **sin_reediciones**: títulos de reedición o edición especial entre los discos — 1
    - Tom Petty & the Heartbreakers – My Father’s Place, Roslyn, New York, November 29 1977 (Remastered, Live On Broadcasting)
- 🔴 **muestra_de_referencia**: 193 de 278 discos de prueba ciega exactamente bien; mínimo 85.0 %; muestra ciega: 278 revisadas y 39 por revisar; 13 desaparecidos aparte (no cuentan como fallo) — 69.4
    - Puddle of Mudd – Kiss the Machine: sobra alternative-metal
    - Feeder – Comfort in Sound Live: sobra indie-rock|modern-hard-rock
    - Andy Hedges – The Westerner: le falta americana
    - Saint Agnes – Your God Fearing Days are About to Begin: le falta blues-rock; sobra traditional-country
    - 38 Special – Milestone: le falta southern-rock
- 🔴 **tamano_ficheros**: el fichero más grande ocupa el 305 % de 50 MiB (aviso 70 %, fallo 95 %) — 305.3
    - data/almacen_datos.db: 152.7 MiB (305 % del aviso de GitHub)
    - data/discos.json: 65.6 MiB (131 % del aviso de GitHub)
    - data/novedades.db: 61.9 MiB (124 % del aviso de GitHub)
- 🔴 **frescura_fuente**: fuentes activas que llevan mucho más de su cadencia sin aportar nada (fallo: obsoletas, más de 180 días) — 7
    - frontiers: último item 2025-01-31 (682 días; su cadencia es de 8 días y el umbral 30)
    - scm_resenas: último item 2026-11-02 (42 días; su cadencia es de 11 días y el umbral 33)
    - melodicrock: último item 2026-06-23 (174 días; su cadencia es de 14 días y el umbral 42)
    - bandcampdaily: último item 2026-11-13 (31 días; su cadencia es de 7 días y el umbral 30)
    - dyingscene: último item 2026-09-07 (98 días; su cadencia es de 16 días y el umbral 46)
- 🔴 **terminos_de_uso_revisados**: falta data/revision_terminos.csv — None
- 🔴 **robots_por_fuente**: fuentes activas cuya URL el robots.txt no permite (apagarlas con nota) — 2
    - heavyharmonies: robots.txt de heavyharmonies.com no permite https://heavyharmonies.com/cgi-bin/newcds.cgi
    - hh_mejores: robots.txt de heavyharmonies.com no permite https://heavyharmonies.com/cgi-bin/2019best.cg
- 🔴 **cobertura_campos**: 17019 discos ya publicados — portada 94.9, fecha_exacta 95.3, sello 88.4, pistas 94.1, subgenero 92.6, enlace_escucha 91.3
    - portada: 94.9 % (mínimo 95 %)
- 🔴 **cobertura_portadas**: mínimo 95 % — 94.9
- 🔴 **duplicados**: mismo artista y título, o mismo disco de MusicBrainz — 1
    - days of blue skies & Τίποτα και όλα – ⵓⴷⵎⴰⵡⴻⵏ ⵉ ⵏⴻⵍⵙ. ⵜⵉⵟⵟⴰⵡⵉⵏ ⵉ ⵏⴻⵜⵜⵡⴰⵍⵉ. (2026-03-13 y 2026-02-13)
- 🔴 **resenas_cobertura**: 5677 de 17019 discos publicados tienen reseña = 33.4 % (mínimo 50.0 %); tres o más: 5.5 %; por familia: blues 57.3 %; country 55.8 %; folk 46.7 %; hardrock 35.6 %; indiepop 23.6 %; metal 44.6 %; punkgarage 26.5 %; rock 23.6 %; synthdark 5.5 %; 7941 discos solo de radar = 46.7 % (máximo 40.0 %) — 33.4
- 🔴 **web_publicada**: la web tiene 13013 discos y los datos 17281 — 13013
- 🔴 **paginas_de_disco**: páginas de disco de 13013 (faltan 3675, sin vista previa 0, sobran 56) — 9338
    - big-thief-horsepower
    - legion-of-the-damned-defiant-resurrection
    - oh-sleeper-back-to-the-wild
    - wolves-at-the-gate-borderland
    - ider-looking-gorgeous-expecting-everything
- 🔴 **origen_artistas**: % de discos (con artista en MusicBrainz) con el país del artista (mínimo 80 %) — 64.1
- 🔴 **discografia_artistas**: % de artistas con su discografía consultada en MusicBrainz (mínimo 80 %) — 67.4
- 🔴 **resenas_por_mes**: % de discos con reseña por familia y mes; ningún mes por debajo del 50% de su media — blues {'2025-01': 66.1, '2025-02': 61.0, '2025-03': 56.9, '2025-04': 59.7, '2025-05': 49.3, '2025-06': 58.3, '2025-07': 47.9, '2025-08': 64.3, '2025-09': 52.2, '2025-10': 54.5, '2025-11': 56.7, '2025-12': 62.1, '2026-01': 72.5, '2026-02': 62.5, '2026-03': 65.6, '2026-04': 43.1, '2026-05': 57.4, '2026-06': 58.9, '2026-07': 52.8, '2026-08': 56.9, '2026-09': 56.1, '2026-10': 55.6}, country {'2025-01': 64.0, '2025-02': 69.0, '2025-03': 53.8, '2025-04': 62.4, '2025-05': 62.2, '2025-06': 67.0, '2025-07': 56.1, '2025-08': 61.9, '2025-09': 69.1, '2025-10': 63.2, '2025-11': 60.9, '2025-12': 37.5, '2026-01': 53.3, '2026-02': 45.4, '2026-03': 52.2, '2026-04': 47.2, '2026-05': 47.5, '2026-06': 46.8, '2026-07': 48.9, '2026-08': 44.9, '2026-09': 60.2, '2026-10': 59.8}, folk {'2025-01': 56.1, '2025-02': 60.2, '2025-03': 45.7, '2025-04': 52.7, '2025-05': 44.2, '2025-06': 53.4, '2025-07': 44.3, '2025-08': 56.8, '2025-09': 57.0, '2025-10': 47.7, '2025-11': 37.0, '2025-12': 38.5, '2026-01': 36.6, '2026-02': 37.9, '2026-03': 50.8, '2026-04': 35.0, '2026-05': 43.9, '2026-06': 44.2, '2026-07': 46.4, '2026-08': 45.8, '2026-09': 55.5, '2026-10': 45.7}, hardrock {'2025-01': 39.3, '2025-02': 29.8, '2025-03': 39.0, '2025-04': 30.0, '2025-05': 32.5, '2025-06': 34.3, '2025-07': 45.3, '2025-08': 32.0, '2025-09': 40.3, '2025-10': 30.8, '2025-11': 36.4, '2025-12': 26.8, '2026-01': 32.2, '2026-02': 30.9, '2026-03': 49.1, '2026-04': 31.4, '2026-05': 40.9, '2026-06': 62.8, '2026-07': 28.3, '2026-08': 37.3, '2026-09': 33.8, '2026-10': 31.6}, indiepop {'2025-01': 20.5, '2025-02': 25.3, '2025-03': 25.3, '2025-04': 35.7, '2025-05': 30.2, '2025-06': 23.6, '2025-07': 26.0, '2025-08': 25.3, '2025-09': 22.8, '2025-10': 18.6, '2025-11': 22.7, '2025-12': 10.2, '2026-01': 23.6, '2026-02': 20.8, '2026-03': 21.5, '2026-04': 19.5, '2026-05': 26.9, '2026-06': 27.3, '2026-07': 30.9, '2026-08': 26.6, '2026-09': 28.8, '2026-10': 17.6}, metal {'2025-01': 51.8, '2025-02': 43.4, '2025-03': 44.6, '2025-04': 45.0, '2025-05': 46.0, '2025-06': 46.3, '2025-07': 45.4, '2025-08': 48.0, '2025-09': 39.5, '2025-10': 43.0, '2025-11': 44.4, '2025-12': 20.8, '2026-01': 43.9, '2026-02': 42.5, '2026-03': 49.3, '2026-04': 44.4, '2026-05': 46.7, '2026-06': 45.1, '2026-07': 46.3, '2026-08': 50.8, '2026-09': 47.4, '2026-10': 42.1}, punkgarage {'2025-01': 31.4, '2025-02': 35.2, '2025-03': 30.3, '2025-04': 25.3, '2025-05': 31.9, '2025-06': 26.7, '2025-07': 18.8, '2025-08': 31.6, '2025-09': 20.8, '2025-10': 18.4, '2025-11': 24.3, '2025-12': 7.8, '2026-01': 27.4, '2026-02': 22.9, '2026-03': 28.6, '2026-04': 32.3, '2026-05': 30.4, '2026-06': 27.6, '2026-07': 40.0, '2026-08': 23.8, '2026-09': 27.8, '2026-10': 20.5}, rock {'2025-01': 16.5, '2025-02': 26.0, '2025-03': 24.6, '2025-04': 29.9, '2025-05': 21.9, '2025-06': 30.4, '2025-07': 19.1, '2025-08': 28.8, '2025-09': 26.1, '2025-10': 22.7, '2025-11': 16.0, '2025-12': 7.1, '2026-01': 18.9, '2026-02': 20.4, '2026-03': 19.7, '2026-04': 21.9, '2026-05': 22.8, '2026-06': 30.6, '2026-07': 27.9, '2026-08': 28.7, '2026-09': 35.1, '2026-10': 23.8}
    - metal 2025-12: 20.8 % (media de la familia 44 %)
    - punkgarage 2025-12: 7.8 % (media de la familia 27 %)
    - rock 2025-12: 7.1 % (media de la familia 24 %)
    - synthdark 2025-12: 2.4 % (media de la familia 6 %)
- 🔴 **peticiones_registradas**: 168 peticiones de 340 mensajes; todas con requisito — 168
    - mensaje 303 sin apuntar
- 🔴 **perdidos_reportados**: 1 de 3 en la web; 1 con causa apuntada — 1
    - Wycked Angel – Intensifier
    - Zeitgeist – These Colours: comprobado 2026-12-06: no figura en MusicBrainz ni en Deezer (búsqueda por artista y por título); sin fuente que lo anuncie no se puede añadir
- 🔴 **fama_cobertura**: 16125 de 17019 discos con alguna medida de fama (mínimo 95.0 %) — 94.7
    - ilearnedtotalkinspring – halflife
    - Adam Majdecki‐Janicki – Synthworks
    - Adam Majdecki‐Janicki – Drogi wiatru
    - Adam Majdecki‐Janicki – Rough Melodies for Lady Neverwere
    - Adam Majdecki‐Janicki – Next Bardo
- 🟡 **descartes_con_resenas**: descartados con 2 o más reseñas especializadas sin revisar (revisar la regla); 4 ya revisados — 5
    - Tuk Smith & The Restless Hearts – Troubled Paradise: EP (según la fuente)
    - Parker Barrow – Hold The Mash: EP según MusicBrainz
    - ZZ Ward – Liberation: otro género (según MusicBrainz: pop, pop)
    - Neal Casal – Book Of Stories (Home Recordings 1998–2003): tipo excluido: Compilation
    - Motorhead – The Manticore Tapes: tipo excluido: Compilation
- 🟡 **titulos_de_noticia**: títulos con palabras de titular (revisar si son discos) — 11
    - Daniel Tidwell – Versus Video Games 5
    - Playlist Influencer – Ctrl+F Discovery
    - Playlist Influencer – New Scene
    - Playlist Influencer – Echoes of a Streamed Rerun
    - Playlist Influencer – Mixtape Therapist [Extended Session Edition]
- 🟡 **mapeo_sin_pendientes**: etiquetas pendientes que dejan discos sin subgénero; ids que no existen — pendientes 1193, en_discos_sin_subgenero 338, ids_invalidos 0
    - A Sinner's Prayer
    - A.J. Fullerton
    - Gerald McClendon
    - Get Up Off The Ground
    - Gikas Marks
- 🟡 **alias_dudosos**: 89 discos de alias dudosos revisados — 89
    - «R&B» → soul-blues: 10.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
    - «vaporwave» → synthwave: 20.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
    - «experimental» → experimental-rock: 11.1 % de acierto en 9 discos revisados (mínimo 70.0 %)
    - «pop rock» → pop-rock: 60.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
    - «soft rock» → aor: 30.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
- 🟡 **ejecucion_sin_parar**: la ejecución del 2026-12-13T02:23 sigue a medias (tiempo); la diaria la continúa — parcial
    - artistas: parcial
- 🟡 **fuente_con_aporte_unico**: fuentes sin aporte único en los últimos 90 días (discos con fecha desde 2026-09-15) — scm_radar [161, 66], scm_resenas [3, 1], scm_noticias [4, 1], whiskeyriff [11, 1], americanauk [119, 41], twangville [9, 0], cst [14, 4], nodepression [12, 2]
    - twangville: 9 discos, 0 únicos
    - glide: 19 discos, 0 únicos
    - fireworks: 2 discos, 0 únicos
    - louder: 1 discos, 0 únicos
    - lineofbestfit: 42 discos, 0 únicos
- 🟡 **lectura_llega_al_inicio_de_ventana**: fuentes cuya lectura no llega a 2025-02-15 (o a su inicio de lectura) — 41
    - nodepression: su fecha más antigua es 2026-10-23, inicio de ventana 2025-01-01
    - glide: su fecha más antigua es 2026-10-20, inicio de ventana 2025-01-01
    - melodicrock: su fecha más antigua es 2026-04-09, inicio de ventana 2025-01-01
    - bandcampdaily: su fecha más antigua es 2026-03-13, inicio de ventana 2025-01-01
    - stereogum_aotw: su fecha más antigua es 2026-03-10, inicio de ventana 2025-01-01
- 🟡 **acierto_por_fuente**: fuentes con acierto casi nulo (items / entradas leídas) — 2
    - dyingscene: 29 items de 610 entradas leídas (5%; mínimo 10%)
    - psychedelicbaby: 99 items de 1490 entradas leídas (7%; mínimo 10%)
- 🟡 **url_del_anio_en_curso**: fuentes de artículos anuales sin la dirección del año en curso — 2
    - rushonrock_mejores: ninguna dirección de 2026 en `urls` (añadir la del año nuevo; su nombre no sigue un patrón)
    - grtr_mejores: ninguna dirección de 2026 en `urls` (añadir la del año nuevo; su nombre no sigue un patrón)
- 🟡 **bloqueos_respetados**: fuentes bloqueadas o prohibidas ahora mismo (se dejan de leer) — 4
    - PopMatters – reseñas de discos: popmatters.com: robots.txt responde HTTP 406 a nuestro cliente (bloqueo)
    - Heavy Harmonies – New Additions: robots.txt de heavyharmonies.com no permite https://heavyharmonies.com/cgi-bin/n
    - ReGen Magazine – reseñas (industrial, synthpop, darkwave): regenmag.com: página de verificación (/.well-known/sgcaptcha/)
    - Heavy Harmonies – Best CDs of the year: robots.txt de heavyharmonies.com no permite https://heavyharmonies.com/cgi-bin/2
- 🟡 **modulos_con_prueba**: módulos de scraper/ que ninguna prueba nombra — 2
    - html_texto
    - probar
- 🟡 **idiomas_completos**: textos en es, en completos y con los mismos huecos; 2 sin usar — 373
    - ficha.oyentes
    - ficha.puesto
- 🟡 **duplicados_parecidos**: 32 pares sospechosos (aviso a partir de 30) — 32
    - Grateful Dead: «Fillmore Auditorium, San Francisco, CA (7/3/66)» ~ «Fillmore Auditorium, San Francisco, CA (7/3/66) (Live)» (95)
    - Grateful Dead: «Merriweather 6/30/85» ~ «Merriweather 6/30/85 (Live)» (89)
    - Grateful Dead: «The Music Never Stopped» ~ «The Music Never Stopped (Live)» (88)
    - Grateful Dead: «Boston Music Hall, Boston, MA 6/11/76» ~ «Boston Music Hall, Boston, MA 6/11/76 (Live)» (93)
    - haircuts for men: «DELUXE ’70, V6» ~ «DELUXE ’70, V7» (92)

## Tus peticiones (`data/peticiones.yaml`)

**168 peticiones** sacadas del chat · cumplidas 116 · pendientes 51 · rechazadas por una regla tuya 1. El estado sale de sus requisitos: una petición está cumplida solo si todos sus requisitos están en verde.

| Petición | Mensaje | Qué pediste | Estado | Requisitos que faltan |
|---|---:|---|---|---|
| Q004 | 1 | Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv | 🔴 pendiente | R10 |
| Q006 | 1 | Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha | 🔴 pendiente | R18 |
| Q007 | 1 | Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar | 🔴 pendiente | R18, R19 |
| Q009 | 1 | Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, res | 🔴 pendiente | R26 |
| Q014 | 1 | Estática en GitHub Pages y datos actualizados cada semana con una Action | 🔴 pendiente | R31 |
| Q015 | 1 | Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con A | 🔴 pendiente | M1 |
| Q016 | 1 | Plan corto antes de programar y un commit por fase | 🔴 pendiente | R34 |
| Q027 | 13 | Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) | 🔴 pendiente | R46 |
| Q031 | 16 | Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) | 🔴 pendiente | P6 |
| Q034 | 25 | Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) | 🔴 pendiente | P9, R37 |
| Q038 | 32 | No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) | 🔴 pendiente | P4 |
| Q041 | 42 | Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? | 🔴 pendiente | R37, R31 |
| Q042 | 43 | Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad,  | 🔴 pendiente | R37, R38 |
| Q043 | 47 | Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? | 🔴 pendiente | P9, P4 |
| Q044 | 48 | Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado | 🔴 pendiente | P9 |
| Q045 | 49 | Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar | 🔴 pendiente | P9, R37 |
| Q046 | 52 | Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) | 🔴 pendiente | P4 |
| Q048 | 55 | Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros | 🔴 pendiente | J1 |
| Q051 | 57 | Saber cómo entran los discos nuevos cada semana y que no se pierden | 🔴 pendiente | R44 |
| Q052 | 57 | Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) | 🔴 pendiente | P4, R13 |
| Q053 | 59 | Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada | 🔴 pendiente | P4, R37 |
| Q054 | 62 | Web en inglés y español con selector (y el 63: cambiar el título) | 🔴 pendiente | L3, L5 |
| Q058 | 76 | Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) | 🔴 pendiente | R13 |
| Q061 | 80 | ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensi | 🔴 pendiente | R44 |
| Q066 | 85 | Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos | 🔴 pendiente | R42 |
| Q068 | 85 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados | 🔴 pendiente | R47 |
| Q070 | 85 | Cómo se decidieron los géneros y subgéneros | 🔴 pendiente | R46 |
| Q071 | 85 | Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat | 🔴 pendiente | P9 |
| Q073 | 88 | Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) | 🔴 pendiente | R46 |
| Q074 | 90 | Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens | 🔴 pendiente | P9 |
| Q075 | 91 | Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan | 🔴 pendiente | P11 |
| Q076 | 92 | Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada | 🔴 pendiente | P11 |
| Q079 | 97 | ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan;  | 🔴 pendiente | P11 |
| Q094 | 141 | Separar el desarrollo de la interfaz de la web de la carga de discos (hoy chocan y no se puede publicar mientr | 🔴 pendiente | R31 |
| Q095 | 143 | ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del pl | 🔴 pendiente | N1, N2, N3, N4, N5, N6 |
| Q096 | 144 | Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel  | 🔴 pendiente | N7 |
| Q099 | 156 | Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusi | 🔴 pendiente | N4, N7 |
| Q100 | 159 | Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) | 🔴 pendiente | N7 |
| Q101 | 160 | Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se | 🔴 pendiente | N7 |
| Q102 | 161 | Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de l | 🔴 pendiente | R31, N7 |
| Q103 | 164 | No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todo | 🔴 pendiente | R31, N7 |
| Q113 | 203 | Hacer sin parar y en orden N3.3, N3.4, N4.22, N4.7, N3.5, N4.26; confirmar que yearendlists se recorre por año | 🔴 pendiente | P9 |
| Q114 | 204 | Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lup | 🔴 pendiente | P9 |
| Q115 | 205 | Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia | 🔴 pendiente | P9 |
| Q116 | 206 | La aplicación pierde discos (no los encuentra o los categoriza mal) y cada fase no está llevada a su límite; p | 🔴 pendiente | P9 |
| Q117 | 207 | Gestionar el proyecto de forma profesional y autónoma: saber el orden y la lista de tareas encadenadas, tener  | 🔴 pendiente | P9 |
| Q118 | 210 | Revisar una a una las 13 fases con sus mejoras y, por cada fase y etapa, usar todas las opciones (modelos de I | 🔴 pendiente | P9 |
| Q119 | 212 | Si el token de Discogs ya es secreto; catálogo de mejoras posibles por fase (servicios, modelos de IA entrenad | 🔴 pendiente | P9 |
| Q120 | 211 | Prueba de Tidal con datos reales: el disco salía como inexistente | 🔴 pendiente | P9 |
| Q121 | 218 | Analizar todos los registros de las capturas de datos de las cargas largas: había muchos errores en el último  | 🔴 pendiente | P9 |
| Q122 | 221 | Resultado de la prueba de Tidal en el móvil: funcionan todos menos 4 y 5 (búsquedas web de tidal.com); usar lo | 🔴 pendiente | P9 |
| Q025 | 10 | Pruebas de concepto saltándose Cloudflare con otras apps | ⛔ rechazada | La regla del propio usuario (mensaje 1 y CLAUDE.md) es no saltarse captchas ni b |
| Q001 | 1 | Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés | 🟢 cumplida | — |
| Q002 | 1 | Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo | 🟢 cumplida | — |
| Q003 | 1 | Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera | 🟢 cumplida | — |
| Q005 | 1 | Nunca crear subgéneros automáticamente: proponerlos en el informe | 🟢 cumplida | — |
| Q008 | 1 | Buscar 5 fuentes más por familia y proponerlas | 🟢 cumplida | — |
| Q010 | 1 | Portada: cuadrícula de portadas por semana, la más reciente arriba | 🟢 cumplida | — |
| Q011 | 1 | Ficha: portada, artista, título, fecha, sello, subgéneros, reseñado en (con notas) y enlaces | 🟢 cumplida | — |
| Q012 | 1 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello y búsqueda | 🟢 cumplida | — |
| Q013 | 1 | Pensada primero para móvil | 🟢 cumplida | — |
| Q017 | 1 | No inventar datos ni fuentes; si algo no funciona, decirlo y seguir | 🟢 cumplida | — |
| Q018 | 2 | Preguntas y explicaciones sin tecnicismos | 🟢 cumplida | — |
| Q019 | 3 | LLM solo con el plan Pro, sin clave ni gasto (repetido en los mensajes 44, 45, 46 y 51) | 🟢 cumplida | — |
| Q020 | 4 | Extensible sin código escrito a mano: todo configurable | 🟢 cumplida | — |
| Q021 | 4 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMusic, AOTY (también e | 🟢 cumplida | — |
| Q022 | 8 | Repositorios: albumoftheyearapi, album-of-the-year-analysis, topic allmusic, radares de Spotify, MusicReleases | 🟢 cumplida | — |
| Q023 | 8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia | 🟢 cumplida | — |
| Q024 | 9 | Usar de verdad los repositorios que he pasado | 🟢 cumplida | — |
| Q026 | 11 | Usar la lista de Wikipedia «List of 2026 albums» | 🟢 cumplida | — |
| Q028 | 13 | Sacar los discos de todo 2026 | 🟢 cumplida | — |
| Q029 | 13 | Vistas reducidas con los mejores discos de cada año | 🟢 cumplida | — |
| Q030 | 15 | UX moderna, usable y flexible tras un estudio del estado del arte a fondo de todas las webs parecidas | 🟢 cumplida | — |
| Q032 | 22 | Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23) | 🟢 cumplida | — |
| Q033 | 24 | ¿Tidal tiene API gratis? | 🟢 cumplida | — |
| Q035 | 27 | Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro | 🟢 cumplida | — |
| Q036 | 29 | Ser automático y autónomo | 🟢 cumplida | — |
| Q037 | 31 | Lo mejor del año: cómo se hace y qué géneros incluye | 🟢 cumplida | — |
| Q039 | 34 | Listas de fin de año de yearendlists.com (AllMusic y todas las de discos) | 🟢 cumplida | — |
| Q040 | 36 | ¿Aportan Musicboard, MusicTaste y The Shfl? | 🟢 cumplida | — |
| Q047 | 54 | Aprobar las peticiones de cambio de forma automática | 🟢 cumplida | — |
| Q049 | 56 | Revisar a fondo New Music Tracker | 🟢 cumplida | — |
| Q050 | 57 | Poder cargar el año 2025 en el futuro | 🟢 cumplida | — |
| Q055 | 67 | Lo valoras tú contra los requisitos, no yo | 🟢 cumplida | — |
| Q056 | 73 | Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos e | 🟢 cumplida | — |
| Q057 | 74 | Todos los años y meses en los filtros y filtros rápidos de fechas | 🟢 cumplida | — |
| Q059 | 76 | Enlace a Tidal (¿fijo o búsqueda?) | 🟢 cumplida | — |
| Q060 | 77 | Enlace de cada canción | 🟢 cumplida | — |
| Q062 | — | ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) | 🟢 cumplida | — |
| Q063 | 83 | Navegación y usabilidad con un estudio de la UX más moderna | 🟢 cumplida | — |
| Q064 | 85 | En el móvil (Pixel 9): cómo se vuelve al inicio y cómo se limpian los filtros; menos confuso | 🟢 cumplida | — |
| Q065 | 85 | Qué significan Destacados (Featured) y los distintos iconos | 🟢 cumplida | — |
| Q067 | 85 | Que los discos de cada semana entren solos | 🟢 cumplida | — |
| Q069 | 85 | ¿Se han tenido en cuenta las listas de años que pasé? | 🟢 cumplida | — |
| Q072 | 86 | ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o pareci | 🟢 cumplida | — |
| Q077 | 93 | Qué hay en la web y qué discos entran este sábado: la recogida programada tiene que funcionar sí o sí | 🟢 cumplida | — |
| Q078 | 95 | No perder trabajo por cortes (¿qué persistencia y cada cuánto?) y no tener que abrir él sesiones nuevas | 🟢 cumplida | — |
| Q080 | 102 | Que decida yo la arquitectura y el orden: sin ruido, sin gastar tokens, automático y asíncrono (fusión automát | 🟢 cumplida | — |
| Q081 | 107 | Seguir todo de forma automática sin consultarle, salvo lo que se salga de lo planeado | 🟢 cumplida | — |
| Q082 | 109 | Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, por | 🟢 cumplida | — |
| Q083 | 117 | Hacer de forma continuada todas las tareas posibles hasta acabar el plan, validado al 100 % y automático (sin  | 🟢 cumplida | — |
| Q084 | 122 | Análisis honesto y completo (qué queda del plan; usabilidad y funcional; cada pantalla revisada; carga lenta;  | 🟢 cumplida | — |
| Q085 | 123 | La foto del detalle de un disco tarda ~2 s con 5G/wifi y los listados tardan; comprobar que «Limpiar filtros»  | 🟢 cumplida | — |
| Q086 | 124 | Cómo solucionar que AOTY, RYM y AllMusic bloqueen con Cloudflare (hoy solo se conocen por documentación). Resp | 🟢 cumplida | — |
| Q087 | 131 | Capturas hechas por el usuario de AllMusic (nuevos lanzamientos por semana, ficha de disco, crítica, lista de  | 🟢 cumplida | — |
| Q088 | 132 | Capturas hechas por el usuario de Album of the Year (portada, ficha de disco con notas de crítica y de usuario | 🟢 cumplida | — |
| Q089 | 133 | Último lote de capturas de AOTY (discografía del artista con filtros y orden, lista de temas con nota, y la pá | 🟢 cumplida | — |
| Q090 | 134 | Lote 1 de capturas de RYM (portada, reseñas, ficha de disco y de artista con discografía) como referencia, ya  | 🟢 cumplida | — |
| Q091 | 135 | Lote 2 de capturas de RYM (resto de la discografía por tipo y la página de géneros con sus subgéneros) como re | 🟢 cumplida | — |
| Q092 | 136 | Último lote de capturas de RYM (fin de géneros, listas de éxitos del año con notas y enlaces de escucha, y lis | 🟢 cumplida | — |
| Q093 | 139 | Analizar al 100 % y a bajo nivel las 3 webs de referencia (AllMusic, AOTY, RYM) para saber qué cambiar y en qu | 🟢 cumplida | — |
| Q097 | 147 | Hacer ya lo que dije que se podía hacer en paralelo sin chocar con la carga: N4.5 (filas de discografía con po | 🟢 cumplida | — |
| Q098 | 154 | En el móvil: la cabecera está muy junta y sin espacio; al pulsar un disco sale un color azul raro; y al ir al  | 🟢 cumplida | — |
| Q104 | 168 | Dos fallos de scroll: en el detalle de un disco, al pasar a otro el nuevo no empieza arriba sino en el scroll  | 🟢 cumplida | — |
| Q105 | 172 | Queja: pruebas en local que tardan más de una hora sin acabar; pregunta qué pruebas son, por qué no se hacen e | 🟢 cumplida | — |
| Q106 | 175 | Queja: no se hace lo que se dice; hay decenas de tareas solo de la web que no necesitan la carga y no se están | 🟢 cumplida | — |
| Q107 | 182 | Análisis completo y a bajo nivel de cada pantalla de nuestra web frente a las webs de referencia (funciones, e | 🟢 cumplida | — |
| Q108 | 188 | Seguir en esta sesión con Sonnet y acabar las tareas de la carga y demás; las N9 (análisis UX) para la semana  | 🟢 cumplida | — |
| Q109 | 191 | N4.1: solo álbum y álbum en directo (sin EP, single ni recopilatorio); pide que se le aclare qué es N4.11 | 🟢 cumplida | — |
| Q110 | 197 | La ficha de un artista es muy pobre: añadir de forma rápida y sin tocar scrapers lo que se pueda con los datos | 🟢 cumplida | — |
| Q111 | 198 | Hacer el orden de discos del artista y destacados arriba; y decir qué botones de la web son de acción del usua | 🟢 cumplida | — |
| Q112 | 199 | Apuntar la exportación e importación de Mi música; y esperar ya solo a las tareas de la carga completa para ce | 🟢 cumplida | — |
| Q123 | 232 | Empezar por las N9: análisis a bajo nivel y detallado, estudio del arte online y de las capturas frente a nues | 🟢 cumplida | — |
| Q124 | 233 | Pregunta si se ha hecho lo pedido: webs online, todos sus pantallazos, cada parte de la web, qué se cambia y s | 🟢 cumplida | — |
| Q125 | 234 | Rehacer la revisión de verdad (capturas del usuario, webs online, cada parte de la web, guías leídas enteras)  | 🟢 cumplida | — |
| Q126 | 235 | Pregunta si las webs online del estado del arte (Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard,  | 🟢 cumplida | — |
| Q127 | 236 | Pregunta si estoy haciendo algo y si sé qué hacer (tras decir que seguía con las webs online sin avanzar) | 🟢 cumplida | — |
| Q128 | 241 | Implementar paso a paso y terminar la ficha de disco al 100 % primero; revisar si los descartes tienen sentido | 🟢 cumplida | — |
| Q129 | 242 | DISCOGS_TOKEN ya existe (reabrir la nota de usuarios de Discogs); ¿está completa la ficha del disco?; ¿qué sig | 🟢 cumplida | — |
| Q130 | 243 | Lanzar la carga completa en la rama (lanzada con la Action semanal, modo completa); seguir con el detalle del  | 🟢 cumplida | — |
| Q131 | 245 | Hacer las ideas del artista que yo había descartado (foto y biografía, seguidores, «ocultar singles», buscador | 🟢 cumplida | — |
| Q132 | 246 | Añadir toda la información (que lo dicho esté de verdad en la web, no solo el código) y no quiere singles (se  | 🟢 cumplida | — |
| Q133 | 247 | La ficha del álbum publicada se ve horrible (estilos, fuentes, todo pequeño); no he aplicado el estado del art | 🟢 cumplida | — |
| Q134 | 250 | Revisar la página del artista abriéndola de verdad (capturas, letra, espacios) y corregir; y una forma de que  | 🟢 cumplida | — |
| Q135 | 251 | Revisar completamente lo del álbum y del artista para ver si queda algo pendiente o algún hueco frente a los 3 | 🟢 cumplida | — |
| Q136 | 252 | Al recargar la página estando en una ficha o en un artista se ve el listado inicial; la carga y la navegación  | 🟢 cumplida | — |
| Q137 | 254 | Analizar todo a fondo antes de implementar nada más: todas las pantallas con capturas reales y medidas, frente | 🟢 cumplida | — |
| Q138 | 256 | Hacer el análisis a tres niveles (funcional, visual, datos/opciones) de todas las pantallas del estado del art | 🟢 cumplida | — |
| Q139 | 257 | Los «tres niveles» los inventé yo, no son lo que pidió: comparar solo lo que aplique entre webs online, captur | 🟢 cumplida | — |
| Q140 | 259 | Acabar el análisis completo del listado (con todos los ángulos que apliquen: rendimiento, navegación, estados, | 🟢 cumplida | — |
| Q141 | 260 | Implementar TODAS las tareas del listado y subirlas de golpe en una sola subida, no de una en una | 🟢 cumplida | — |
| Q142 | 262 | Ficha del álbum: rehacer el análisis en todos los ángulos frente a los 3 estados del arte y nuestra web, revis | 🟢 cumplida | — |
| Q143 | 263 | Pruebas lentas: medir cuánto tardan los workflows de pruebas, qué pruebas gastan más y por qué, y acelerarlas  | 🟢 cumplida | — |
| Q144 | 265 | Rendimiento de carga y navegación muy malo (recarga con parpadeo, listados y fichas lentos, la web parece de l | 🟢 cumplida | — |
| Q145 | 266 | Hacer en paralelo las tres cosas del mensaje 265 (rendimiento, ficha del álbum y listado); decir si hay detall | 🟢 cumplida | — |
| Q146 | 270 | No lanzar workflows por apuntar una tarea o un mensaje; agrupar el trabajo en un solo commit; que nada se olvi | 🟢 cumplida | — |
| Q147 | 274 | Hacer N9.80 bien y sin chapuzas; arreglar todo solo, sin pedirle modelo de móvil, navegador ni pantalla lenta  | 🟢 cumplida | — |
| Q148 | 278 | Revisar a fondo todos los procesos de datos (workflow, fases, servicios externos, fechas y rangos, tiempos) y  | 🟢 cumplida | — |
| Q149 | 281 | Además de lo escrito, hacer yo el análisis de lo que hoy se espera de una arquitectura de datos de este tipo y | 🟢 cumplida | — |
| Q150 | 287 | Ordenar el trabajo en 3 puntos (1 pendientes de listado, ficha de álbum, rendimiento, navegación y usabilidad; | 🟢 cumplida | — |
| Q151 | 292 | Tener un solo documento o como mucho 5–10 (había 41) y no uno por petición; fundirlos en 8 (7 a mano + los gen | 🟢 cumplida | — |
| Q152 | 293 | Hacer en paralelo: (1) lo pendiente solo de web del punto 1; (2) análisis completo del detalle de artista y su | 🟢 cumplida | — |
| Q153 | 296 | Decisiones de N9.90: sí al contacto en el User-Agent (enlace del repositorio) y sí a la API de Wikipedia; TheA | 🟢 cumplida | — |
| Q154 | 297 | El usuario no aprueba nada técnico: lo decide Claude a partir del análisis completo de datos (todos los nivele | 🟢 cumplida | — |
| Q155 | 298 | Saber qué hay publicado en main de la web y si rendimiento, velocidad, usabilidad y navegación están publicado | 🟢 cumplida | — |
| Q156 | 300 | La página de artista falta datos (ejemplo: Pretenders) y verlo le causa mucho estrés: arreglarlo y no hacérsel | 🟢 cumplida | — |
| Q157 | 302 | No lanzar cargas de datos sin pedirlo (se canceló la #49001606569); decir qué fases de datos se van a cambiar  | 🟢 cumplida | — |
| Q158 | 304 | Cerrar la web sin depender de los datos; el análisis de datos es pobre y debe dar decenas de tareas y miles de | 🟢 cumplida | — |
| Q159 | 305 | Organizar el análisis y las tareas por capas: globales (técnica, infraestructura, pipelines, configuración) y  | 🟢 cumplida | — |
| Q160 | 306 | Las tareas pueden ir juntas o separadas dentro de una fase de implementación (no todo blanco o negro); no crea | 🟢 cumplida | — |
| Q161 | 316 | La web va peor (carga lenta, imágenes tardías, parpadeo, navegación mala); listado de álbum y artista pobres f | 🟢 cumplida | — |
| Q162 | 320 | Parar el workflow, acabar todas las tareas de datos y lanzar el workflow nuevo completo o una prueba rápida (s | 🟢 cumplida | — |
| Q163 | 324 | Persistencia en ficheros de texto guardados en git en 2026 es absurda; los cambios explicados son cosméticos,  | 🟢 cumplida | — |
| Q164 | 325 | Replantear toda la arquitectura y cada fase y pipeline a fondo (no cambios pequeños ni cosméticos): auditar to | 🟢 cumplida | — |
| Q165 | 333 | Revisar en profundidad toda la arquitectura general, cada fase y etapa de las pipelines, en todos los aspectos | 🟢 cumplida | — |
| Q166 | 335 | La web nueva: ¿está terminada y en main? Siguen tardando las imágenes en listados, ficha (álbumes similares),  | 🟢 cumplida | — |
| Q167 | 339 | Revisar desde 0 y a fondo todo con el estado del arte actual: cómo catalogar géneros y subgéneros de un álbum  | 🟢 cumplida | — |
| Q168 | 340 | Dejar «R&B» dentro de soul-blues y vaporwave dentro de synthwave; esperar al resultado de las tareas de anális | 🟢 cumplida | — |

## Fases de la web: ¿se pueden publicar?

Una fase se publica solo si cumplen **todos** sus requisitos (`python -m scraper.validar --fase W2`).

| Fase | Cumplen | Faltan |
|---|---|---|
| W1 | 🟢 20 de 20 | — |
| W2 | 17 de 20 | C1, L3, L5 |
| W3 | 🟢 3 de 3 | — |
| W4 | 1 de 2 | J1 |
| W5 | 🟢 5 de 5 | — |
| W6 | 🟢 5 de 5 | — |
| W7 | 7 de 9 | J4, J6 |
| W8 | 🟢 18 de 18 | — |
| W9 | 🟢 9 de 9 | — |
| W10 | 6 de 7 | R42 |
| W11 | 🟢 5 de 5 | — |
| W12 | 🟢 36 de 36 | — |
| W13 | 0 de 10 | X58, X59, X60, X61, X62, X63, X64, X65, X66, X67 |
| W14 | 0 de 19 | X68, X69, X70, X71, X72, X73, X74, X75, X76, X77, X78, X79, X80, X81, X82, X84, X85, X86, X87 |
| W15 | 0 de 8 | X88, X89, X90, X91, X92, X93, X94, X95 |
| W17 | 0 de 5 | X100, X101, X102, X103, X104 |
| W16 | 0 de 4 | X96, X97, X98, X99 |
| W19 | 0 de 8 | X123, X124, X125, X126, X127, X128, X129, X130 |
| W20 | 0 de 7 | X131, X132, X133, X134, X135, X136, X137 |
| W21 | 0 de 2 | X138, X139 |
| W22 | 0 de 1 | X140 |
| W23 | 0 de 3 | X141, X142, X143 |
| W25 | 0 de 4 | X250, X251, X252, X253 |
| W26 | 0 de 3 | X270, X271, X272 |
| W24 | 0 de 4 | X150, X151, X152, X153 |
| W18 | 0 de 3 | X120, X121, X122 |

## Todos los requisitos

| ID | Requisito | Capa | Severidad | Fase dueña | Estado |
|---|---|---|---|---|---|
| R1 | Web de novedades de country/americana/folk y hard rock/AOR | alcance | vigila | recoger | 🟢 cumple |
| R2 | Solo discos en inglés | reglas | bloquea | clasificar | 🟢 cumple |
| R3 | "Mejor que el mercado" frente a AOTY (más discos, antes, subgénero correcto) y decirlo si  | descubrimiento | vigila | recoger | 🟢 cumple |
| R4 | Descartar EP | reglas | vigila | clasificar | 🟢 cumple |
| R41 | Solo discos: nada de titulares de noticia (estrenos de canciones, fichajes, anuncios) | reglas | vigila | clasificar | 🟡 aviso |
| R5 | Descartar reediciones / remasters | reglas | vigila | clasificar | 🔴 no cumple |
| R6 | Todo 2026 (enero–diciembre) además de los 5 últimos meses | descubrimiento | vigila | recoger | 🟢 cumple |
| R7 | "Lo mejor de cada año" | web | vigila | web | 🟢 cumple |
| R8 | Taxonomía cerrada del usuario con alias | clasificacion | vigila | clasificar | 🟢 cumple |
| R9 | Familias "en foco" de agenda-conciertos (rock y metal, punk y garage, indie y pop-rock, bl | clasificacion | vigila | clasificar | 🟢 cumple |
| R10 | Etiqueta nueva → LLM una sola vez → mapeo_etiquetas.csv | clasificacion | vigila | clasificar | 🟡 aviso |
| R11 | Nunca crear subgéneros; proponerlos en el informe | clasificacion | vigila | clasificar | 🟢 cumple |
| R12 | LLM solo con el plan Pro, sin pagar API | procesos | bloquea | orquestacion | 🟢 cumple |
| R13 | Clasificación correcta | clasificacion | vigila | clasificar | 🔴 no cumple |
| R14 | Verificar cada fuente propuesta | fuentes | vigila | recoger | 🟢 cumple |
| R15 | 5 fuentes extra por familia | fuentes | vigila | recoger | 🟢 cumple |
| R16 | Usar todas las fuentes posibles | fuentes | vigila | recoger | 🟢 cumple |
| R17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | fuentes | vigila | recoger | 🟢 cumple |
| R18 | Captcha o bloqueo: no saltarlo, avisar | fuentes | vigila | recoger | 🟡 aviso |
| R19 | Respetar robots.txt | fuentes | vigila | recoger | 🔴 no cumple |
| R20 | No inventar datos ni fuentes | datos | vigila | consolidar | 🟢 cumple |
| R21 | Extensible sin código: nuevas fuentes solo con configuración | fuentes | vigila | recoger | 🟢 cumple |
| R22 | Wikipedia "List of 2026 albums" | fuentes | vigila | recoger | 🟢 cumple |
| R23 | Usar los repositorios compartidos (agenda-conciertos, radar de MusicBrainz, Deezer, UI de  | fuentes | vigila | recoger | 🟢 cumple |
| R24 | Year End Lists; evaluar Musicboard, MusicTaste, Shfl, New Music Tracker | fuentes | vigila | recoger | 🟢 cumple |
| R25 | Spotify, Tidal | fuentes | vigila | recoger | 🟢 cumple |
| R26 | Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, ti | datos | vigila | consolidar | 🔴 no cumple |
| R27 | Cuadrícula de portadas por semanas, lo más reciente arriba | web | vigila | web | 🟢 cumple |
| R28 | Ficha del disco | web | vigila | web | 🟢 cumple |
| R29 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello, búsqueda | web | vigila | web | 🟢 cumple |
| R30 | Pensada para móvil | web | vigila | web | 🟢 cumple |
| R31 | Estática en GitHub Pages | publicacion | vigila | web | 🔴 no cumple |
| R32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS,  | web | vigila | web | 🟢 cumple |
| R33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | estudio | vigila | estado_del_arte | 🟢 cumple |
| R34 | Plan corto y OK antes de programar; un commit por fase | procesos | info | orquestacion | ⚫ sin comprobación automática |
| R35 | Action semanal | procesos | vigila | orquestacion | 🟢 cumple |
| R36 | Todo automático, sin sesión ni gasto | procesos | vigila | orquestacion | 🟢 cumple |
| R37 | Persistencia, tolerancia a fallos, reanudar | procesos | vigila | orquestacion | 🟡 aviso |
| R38 | Escenarios nominales, de borde, esquina y error | procesos | vigila | orquestacion | 🟡 aviso |
| R39 | Rendimiento | web | bloquea | web | 🟢 cumple |
| R40 | Secretos fuera del chat y del código | procesos | bloquea | orquestacion | 🟢 cumple |
| M1 | El informe debe dar: discos por familia y subgénero, % con subgénero, % en Bandcamp, disco | informe | info | informe | ⚫ sin comprobación automática |
| M2 | Subgéneros "frontera" (country-blues, southern-gospel, heartland-rock; melodic-metal, powe | clasificacion | vigila | clasificar | 🟢 cumple |
| M3 | Un disco puede tener varios subgéneros | clasificacion | vigila | clasificar | 🟢 cumple |
| M4 | Fuentes concretas de prensa, listados y sellos | fuentes | vigila | recoger | 🟢 cumple |
| M5 | Preguntas y explicaciones no técnicas | procesos | vigila | orquestacion | 🟢 cumple |
| M6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMu | fuentes | vigila | recoger | 🟢 cumple |
| M7 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify | fuentes | vigila | recoger | 🟢 cumple |
| M8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBea | fuentes | vigila | recoger | 🟢 cumple |
| M9 | Pruebas de concepto saltándose Cloudflare | fuentes | vigila | recoger | 🟡 aviso |
| M10 | ¿Tidal tiene API gratis? | fuentes | vigila | recoger | 🟢 cumple |
| M11 | New Music Tracker | estudio | vigila | estado_del_arte | 🟢 cumple |
| A1 | Abrir en "Esta semana" (de viernes a jueves) con discos ya publicados | web | bloquea | web | 🟢 cumple |
| A2 | Secciones: Esta semana · Destacados (mejor nota / más reseñas) · Recientes · Próximos | web | bloquea | web | 🟢 cumple |
| A3 | Cada sección con "ver todo ›" | web | bloquea | web | 🟢 cumple |
| A4 | Próximos lanzamientos aparte, en lista compacta por fecha (sin cuadros grandes) | web | bloquea | web | 🟢 cumple |
| A5 | Sin cuadros de colores con el nombre: si no hay portada, un marcador neutro discreto | web | bloquea | web | 🟢 cumple |
| A6 | Cabecera limpia: nombre, buscar, menú; la fila de meses dentro de Filtros | web | bloquea | web | 🟢 cumple |
| A7 | "Semana del 27 de noviembre · 137 discos" visible | web | bloquea | web | 🟢 cumple |
| A8 | Identidad propia: nombre, logo y estilo que no recuerden a la web de conciertos | web | bloquea | web | 🟢 cumple |
| A9 | "Mejores notas recientes": lista corta con nota, artista y medio | web | bloquea | web | 🟢 cumple |
| A10 | "Discos a seguir": portada + una frase de una reseña con su nota y medio | web | bloquea | web | 🟢 cumple |
| A11 | Sin publicidad ni rastreo | web | bloquea | web | 🟢 cumple |
| B1 | Portada real, cuadrada, protagonista | web | bloquea | web | 🟢 cumple |
| B2 | Título del disco (letra con remate) y artista debajo, sin repetir el nombre | web | bloquea | web | 🟢 cumple |
| B3 | Fecha · estilo en una línea | web | bloquea | web | 🟢 cumple |
| B4 | Nota visible tipo Metacritic: cuadro de color (verde ≥ 8, amarillo 6–7,9, rojo < 6) + nº d | web | bloquea | web | 🟢 cumple |
| B5 | Indicador de interés (nº de reseñas/fuentes) en puntos, como la popularidad de NMT | web | bloquea | web | 🟢 cumple |
| B6 | Marca de tipo cuando no es estudio (Directo, Recopilatorio) | web | bloquea | web | 🟢 cumple |
| B7 | Guardar con un toque | web | vigila | web | 🟢 cumple |
| C1 | Página propia que se puede compartir (hoy es una ventana con #id) | web | bloquea | web | 🔴 no cumple |
| C2 | Migas: Artista / Disco | web | bloquea | web | 🟢 cumple |
| C3 | Cabecera: portada + título grande + "de Artista" enlazado + tipo · fecha · sello | web | bloquea | web | 🟢 cumple |
| C4 | Nota media grande + "según N reseñas" | web | bloquea | web | 🟢 cumple |
| C5 | "Qué dice la crítica": medio, nota, fecha, primera frase, "leer reseña" | web | bloquea | web | 🟢 cumple |
| C6 | Acciones: Escuchar luego · Escuchado · Favorito | web | bloquea | web | 🟢 cumple |
| C7 | Géneros y estilos como etiquetas que filtran | web | bloquea | web | 🟢 cumple |
| C8 | Escuchar en Qobuz, TIDAL, Apple Music, Spotify, Deezer, Bandcamp, YouTube | web | vigila | web | 🟢 cumple |
| C9 | Comprar en Bandcamp / Qobuz | web | bloquea | web | 🟢 cumple |
| C10 | Lista de canciones con duración | web | bloquea | web | 🟢 cumple |
| C11 | "Más de este artista" con portadas | web | bloquea | web | 🟢 cumple |
| C12 | Parecidos | web | vigila | web | 🟢 cumple |
| C13 | En qué listas de fin de año aparece | web | bloquea | web | 🟢 cumple |
| C14 | Dónde lo vimos (fuentes) y enlace a MusicBrainz | web | vigila | web | 🟢 cumple |
| C15 | Nota con palabra: "Muy favorable / Favorable / Dividida / Desfavorable" + "según N reseñas | web | bloquea | web | 🟢 cumple |
| C16 | Barra de reseñas positivas / mixtas / negativas con su número | web | bloquea | web | 🟢 cumple |
| C17 | Filtrar las reseñas: todas, positivas, mixtas, negativas | web | bloquea | web | 🟢 cumple |
| C18 | Cada reseña como tarjeta: fecha, nota en cuadro de color, medio, frase, "reseña completa ↗ | web | bloquea | web | 🟢 cumple |
| C19 | Resumen del disco en 1–2 frases | web | bloquea | web | 🟢 cumple |
| C20 | Estados de ánimo y temas | web | vigila | web | ⚫ sin comprobación automática |
| D1 | Página del artista con sus discos | web | bloquea | web | 🟢 cumple |
| D2 | Origen ("de Nashville, EE. UU.") | web | bloquea | web | 🟢 cumple |
| D3 | Discografía: álbumes, EP, directos | web | bloquea | web | 🟢 cumple |
| D4 | Seguir al artista → sus novedades arriba en la portada | web | bloquea | web | 🟢 cumple |
| E1 | Periodo: esta semana · 30 días · año a un toque; 90 días y este mes en Filtros → Fechas (4 | web | bloquea | web | 🟢 cumple |
| E2 | Familia (chips) y subgénero dentro | web | vigila | web | 🟢 cumple |
| E3 | Orden: más nuevos · mejor nota · más reseñados | web | vigila | web | 🟢 cumple |
| E4 | País del artista | web | bloquea | web | 🟢 cumple |
| E5 | "Solo mis artistas" | web | bloquea | web | 🟢 cumple |
| E6 | Contador de resultados y "cargar más" | web | vigila | web | 🟢 cumple |
| E7 | Búsqueda por artista, disco o sello | web | vigila | web | 🟢 cumple |
| E8 | Vista de galería y de lista compacta | web | vigila | web | 🟢 cumple |
| E9 | Tabla de todos los lanzamientos, ordenable por artista, disco, sello, género y nota | web | bloquea | web | 🟢 cumple |
| E10 | Agrupar por día con una línea de tiempo para saltar de fecha | web | bloquea | web | 🟢 cumple |
| F1 | Lo mejor del año: lista numerada con portada, nota, nº de reseñas | web | bloquea | web | 🟢 cumple |
| F2 | Por familia | web | vigila | web | 🟢 cumple |
| F3 | Lo mejor del mes y de la semana | web | bloquea | web | 🟢 cumple |
| F4 | Listas de fin de año de la prensa (2019–2025) | web | vigila | web | 🟢 cumple |
| F5 | Orden ponderado por nº de reseñas (que un disco con 1 reseña no gane) | web | vigila | web | 🟢 cumple |
| F6 | Opción "un disco por artista" en los rankings | web | bloquea | web | 🟢 cumple |
| F7 | "Imprescindibles" del mes (los de mejor nota con un mínimo de reseñas) | web | bloquea | web | 🟢 cumple |
| F8 | "Tal día como hoy": discos que cumplen años | web | bloquea | web | 🟢 cumple |
| G1 | Escuchar luego | web | vigila | web | 🟢 cumple |
| G2 | Escuchados | web | bloquea | web | 🟢 cumple |
| G3 | Favoritos | web | bloquea | web | 🟢 cumple |
| G4 | Seguir artistas | web | bloquea | web | 🟢 cumple |
| G5 | RSS y calendario | web | vigila | web | 🟢 cumple |
| I1 | Títulos con letra con remate; datos con letra sin remate | web | bloquea | web | 🟢 cumple |
| I2 | Paleta sobria con un color de acento | web | bloquea | web | 🟢 cumple |
| I3 | Jerarquía y espacios: una cosa importante por bloque | web | bloquea | web | 🟢 cumple |
| I4 | Iconos propios, sin emojis | web | bloquea | web | 🟢 cumple |
| I5 | Escritorio: rejilla de 4–6 columnas; página del disco en dos columnas | web | bloquea | web | 🟢 cumple |
| I6 | Modo oscuro | web | bloquea | web | 🟢 cumple |
| J1 | Portadas en el 95 % de los publicados (hoy 79 %) | datos | bloquea | consolidar | 🔴 no cumple |
| J2 | Primera frase de cada reseña | datos | bloquea | consolidar | 🟢 cumple |
| J3 | Lista de canciones | datos | bloquea | consolidar | 🟢 cumple |
| J4 | Origen del artista | datos | bloquea | consolidar | 🔴 no cumple |
| J5 | Popularidad | datos | bloquea | consolidar | 🟢 cumple |
| J6 | Discografía del artista | datos | bloquea | consolidar | 🔴 no cumple |
| K1 | Capturas de cada pantalla en móvil y escritorio en cada ejecución; cada fase se publica so | validacion | vigila | validar | 🟢 cumple |
| K2 | Pruebas automáticas de contenido: portada en la primera pantalla, título y artista visible | validacion | vigila | validar | 🟢 cumple |
| K3 | Comparación lado a lado con NMT en las mismas pantallas | validacion | vigila | validar | 🟢 cumple |
| K4 | Accesibilidad WCAG 2.1 AA | validacion | vigila | validar | 🟢 cumple |
| K5 | Rendimiento móvil ≥ 90 | validacion | vigila | validar | 🟢 cumple |
| P1 | Cargar un año entero (p. ej. 2025) cambiando solo la configuración | procesos | bloquea | orquestacion | 🟢 cumple |
| P2 | Recogida semanal automática | procesos | vigila | orquestacion | 🟢 cumple |
| P3 | Auditoría "¿perdemos discos?" cada semana | procesos | vigila | orquestacion | 🟢 cumple |
| P4 | Validación automática del procesamiento | procesos | vigila | orquestacion | 🟡 aviso |
| P5 | Estudio del estado del arte repetible | procesos | vigila | orquestacion | 🟢 cumple |
| P7 | Cada disco con sus pruebas por fuente (quién lo anunció, cuándo, con qué fecha) y una conf | procesos | bloquea | orquestacion | 🟢 cumple |
| P6 | Webs que bloquean (AOTY, RYM, AllMusic) | procesos | vigila | orquestacion | 🟡 aviso |
| L1 | Web en español e inglés, con selector ES / EN en la cabecera | web | bloquea | web | 🟢 cumple |
| L2 | Idioma inicial el del móvil; se recuerda la elección; enlace con ?lang=en | web | bloquea | web | 🟢 cumple |
| L3 | Textos en archivos por idioma (site/i18n/es.json, en.json) | web | bloquea | web | 🟡 aviso |
| L4 | Familias y grupos con nombre en los dos idiomas; fechas y números según el idioma | web | bloquea | web | 🟢 cumple |
| L5 | Todos los textos existen en los dos idiomas y no queda texto sin traducir | web | bloquea | web | 🟡 aviso |
| L6 | Nombre propio: Cara A (Side A) y logo de etiqueta de disco | web | bloquea | web | 🟢 cumple |
| U1 | El botón «atrás» del móvil cierra la ficha (no sale de la web) | web | bloquea | web | 🟢 cumple |
| U2 | Filtros activos a la vista, como etiquetas con × encima de los resultados | web | bloquea | web | 🟢 cumple |
| U3 | Filtro de nota mínima y «solo con reseñas» | web | bloquea | web | 🟢 cumple |
| U4 | Buscador de subgéneros dentro del panel de filtros | web | bloquea | web | 🟢 cumple |
| U5 | Reseñas largas plegadas: las 6 primeras y «ver todas» | web | bloquea | web | 🟢 cumple |
| U6 | Carga ligera: índice de datos por partes y la portada sin pintar cientos de tarjetas de go | web | bloquea | web | 🟢 cumple |
| U7 | El reproductor de Deezer se carga solo al pulsar «Escuchar» | web | bloquea | web | 🟢 cumple |
| U8 | Pasar al disco anterior o siguiente desde la ficha | web | bloquea | web | 🟢 cumple |
| U9 | Buscador con sugerencias de artistas y discos | web | bloquea | web | 🟢 cumple |
| U10 | Rendimiento móvil (Lighthouse) ≥ 90, medido automáticamente | web | bloquea | web | 🟢 cumple |
| E11 | Todos los años y meses con discos en los filtros, agrupados por año y con su número de dis | web | bloquea | web | 🟢 cumple |
| E12 | Filtros rápidos de fecha: 5 a la vista (recientes, esta semana, 30 días, este año, todas)  | web | bloquea | web | 🟢 cumple |
| X1 | Barra de secciones (Novedades, Lo mejor, Próximos, Mi música) siempre visible en móvil, co | web | bloquea | web | 🟢 cumple |
| X2 | El contenido empieza pronto: a ≤ 30 % del alto de pantalla (el primer disco a ≤ 40 %) y si | web | bloquea | web | 🟢 cumple |
| X3 | Ninguna sección dentro de un desplegable: Lo mejor, Próximos y Mi música se abren desde la | web | bloquea | web | 🟢 cumple |
| X4 | Artista y disco son páginas: barra superior con «←» y título, sin controles de lista | web | bloquea | web | 🟢 cumple |
| X5 | Filtros ordenados por uso (empiezan por Ordenar) y meses plegados | web | bloquea | web | 🟢 cumple |
| X6 | «Atrás» vuelve a la pantalla anterior paso a paso (sección → artista → disco) | web | bloquea | web | 🟢 cumple |
| X7 | Objetivos táctiles de la barra y la cabecera de al menos 44 × 44 px | web | bloquea | web | 🟢 cumple |
| X8 | Cada sección y página con dirección y título propios | web | bloquea | web | 🟢 cumple |
| X9 | Tareas típicas en ≤ 3 toques (6 tareas automatizadas) | web | bloquea | web | 🟢 cumple |
| R42 | Los discos conocidos primero (dentro de cada semana, por fama real: oyentes, seguidores, c | web | bloquea | web | 🔴 no cumple |
| R43 | Ningún disco conocido perdido (≥ 95 % de los discos con artículo en las listas de Wikipedi | descubrimiento | vigila | recoger | 🟢 cumple |
| R44 | Los discos que el usuario dijo que faltaban están en la web o tienen su causa apuntada (da | descubrimiento | vigila | recoger | 🔴 no cumple |
| R45 | Los discos conocidos tienen sus críticas (≥ 3 reseñas en el 90 % de los que tienen nota de | datos | vigila | consolidar | 🟢 cumple |
| R46 | Decisiones de géneros y subgéneros explicadas (de dónde sale cada familia y cada regla) en | datos | info | consolidar | ⚫ sin comprobación automática |
| R47 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados, | procesos | info | orquestacion | ⚫ sin comprobación automática |
| P10 | Lo largo (recogidas, reclasificación, releer fuentes) se hace en GitHub y no en la sesión: | procesos | vigila | orquestacion | 🟢 cumple |
| P11 | Saber en todo momento, sin preguntar a la sesión, qué % está hecho, qué está en marcha, qu | procesos | info | orquestacion | ⚫ sin comprobación automática |
| R48 | Géneros pensados para discos nuevos, no copiados de la agenda de conciertos: cada subgéner | datos | vigila | consolidar | 🟢 cumple |
| P12 | Los ficheros de datos no se acercan al límite de GitHub: aviso al 70 % de 50 MiB y fallo a | procesos | vigila | orquestacion | 🔴 no cumple |
| P13 | Las cachés de páginas y lecturas no están en git (127.000 ficheros): viajan en la caché de | procesos | vigila | orquestacion | 🟢 cumple |
| P14 | El estado de la carga es verdadero: una parada por tiempo queda como «parcial» (código 75, | procesos | vigila | orquestacion | 🟡 aviso |
| P8 | Los discos de cada semana entran solos y a tiempo (la última recogida tiene ≤ 8 días) | procesos | vigila | orquestacion | 🟢 cumple |
| P9 | Todas las peticiones del chat apuntadas con sus requisitos; su estado se calcula solo (dat | procesos | vigila | orquestacion | 🔴 no cumple |
| C21 | Cada canción de la ficha enlaza a su página (Deezer) | web | bloquea | web | 🟢 cumple |
| X10 | El logo lleva al inicio (Novedades) | web | bloquea | web | 🟢 cumple |
| X11 | «Quitar filtros» a la vista encima de los resultados en cuanto hay algún filtro | web | bloquea | web | 🟢 cumple |
| X12 | Leyenda de las marcas (nota en color, puntos de fama, Destacado, Directo) a un toque desde | web | bloquea | web | 🟢 cumple |
| X13 | Probado en tamaño Android (Pixel 9, 412 × 923) además de iPhone | web | bloquea | web | 🟢 cumple |
| X14 | El encabezado de la semana dice la verdad («Esta semana» solo si es la semana actual) | web | bloquea | web | 🟢 cumple |
| X15 | Al entrar con el navegador en inglés no se ve español y luego inglés (ningún fotograma con | web | bloquea | web | 🟢 cumple |
| X16 | Al cargar, ninguna tarjeta enseña la portada de otro disco (la portada de cada disco no ca | web | bloquea | web | 🟢 cumple |
| X17 | «Limpiar» en Filtros deja todo como al entrar: también el orden y Destacados | web | bloquea | web | 🟢 cumple |
| X18 | La hoja de Filtros tiene aire entre sus bloques (≥ 8 px entre etiqueta y lo de encima): na | web | bloquea | web | 🟢 cumple |
| X19 | La ficha del disco cabe en la pantalla: las reseñas tienen margen a los dos lados, sin des | web | bloquea | web | 🟢 cumple |
| X21 | Al filtrar o buscar, la portada es una sola lista de resultados (los más conocidos primero | web | bloquea | web | 🟢 cumple |
| X22 | Las portadas lentas (Cover Art Archive) se sirven desde la propia web y cargan al momento | web | bloquea | web | 🟢 cumple |
| X29 | En la ficha de un disco la portada se ve al instante (la pequeña del listado) y la grande, | web | bloquea | web | 🟢 cumple |
| X30 | «Limpiar» deja la web como al entrar: quita también la búsqueda por texto, el género de ar | web | bloquea | web | 🟢 cumple |
| X23 | Cualquier filtro (también un rango de fechas, «Este año» o «Todas las fechas») termina en  | web | bloquea | web | 🟢 cumple |
| X24 | En la discografía de un artista, los discos que tenemos reseñados se distinguen a simple v | web | bloquea | web | 🟢 cumple |
| X25 | Márgenes coherentes en escritorio: logo, buscador, pestañas, chips de fechas y contenido e | web | bloquea | web | 🟢 cumple |
| X26 | Los botones de escucha abren la aplicación (Tidal, Spotify, Apple Music) cuando el disco t | web | bloquea | web | 🟢 cumple |
| X27 | Los filtros rápidos de fechas se ven enteros (ninguno cortado en el borde) o dejan claro q | web | bloquea | web | 🟢 cumple |
| X28 | Los listados anuales completos de la web de listados (cada lista con su medio y sus discos | web | bloquea | web | 🟢 cumple |
| X20 | Cada disco dice cuánto se fía uno de su fecha (alta, media o baja según cuántas pruebas co | web | bloquea | web | 🟢 cumple |
| N1 | La carga de datos y el desarrollo de la web no se pisan: los datos generados van a su prop | proceso | info | orquestacion | ⚫ sin comprobación automática |
| N2 | La auditoría de mensajes revisa, petición por petición de la web, que la prueba mide lo pe | proceso | info | orquestacion | ⚫ sin comprobación automática |
| N3 | Velocidad medida de los listados y de la navegación entre ellos; portadas que faltan copia | web | info | web | ⚫ sin comprobación automática |
| N4 | Discografía del artista con tipo, orden y «ocultar singles»; puesto del año en la ficha; p | web | info | web | ⚫ sin comprobación automática |
| N5 | Página de géneros con descripción y número de discos; «Under the radar» (RYM, AOTY; Q090–Q | web | info | web | ⚫ sin comprobación automática |
| N6 | «Elige tu servicio» de escucha: el botón principal lleva al servicio preferido (Q085) | web | info | web | ⚫ sin comprobación automática |
| N7 | Proceso sano: pruebas estables en GitHub y nada se sube con pruebas rotas; cada mensaje de | proceso | info | orquestacion | ⚫ sin comprobación automática |
| X31 | En la página del artista, la discografía se puede filtrar por tipo (álbumes, EP, directos, | web | bloquea | web | 🟢 cumple |
| X32 | En la página del artista, la discografía se puede ordenar por más nuevo, más antiguo y mej | web | bloquea | web | 🟢 cumple |
| X34 | Cada fila de la discografía lleva portada (o marcador), año y, en los discos que tenemos,  | web | bloquea | web | 🟢 cumple |
| X35 | La ficha dice el puesto del disco en «Lo mejor» de su año («Puesto n.º 3 de 2026»), igual  | web | bloquea | web | 🟢 cumple |
| X38 | Hay una pantalla «Géneros» con todos los subgéneros de nuestra clasificación, cada uno con | web | bloquea | web | 🟢 cumple |
| X39 | Un género tiene dirección propia («?genero=»): recargar lo conserva, «Atrás» vuelve a la p | web | bloquea | web | 🟢 cumple |
| X40 | La portada tiene «Under the radar»: discos con varias reseñas de medios y poca fama (el cr | web | bloquea | web | 🟢 cumple |
| X41 | En inglés, la pantalla de Géneros, la miga y «Under the radar» salen en inglés, sin texto  | web | bloquea | web | 🟢 cumple |
| X42 | Hay un ajuste «Mi servicio de escucha» en la ficha; se guarda en el navegador y se recuerd | web | bloquea | web | 🟢 cumple |
| X43 | El botón principal de la ficha lleva al servicio elegido (enlace directo, o su búsqueda co | web | bloquea | web | 🟢 cumple |
| X44 | Los enlaces de canción de la ficha buscan en el servicio elegido y cambian al cambiar de s | web | bloquea | web | 🟢 cumple |
| X45 | La portada pone primero discos conocidos de todos los estilos: al menos el 60 % de los 12  | web | bloquea | web | 🟢 cumple |
| X46 | La portada agrupa los discos por semanas (cada semana abarca 7 días como mucho) con la más | web | bloquea | web | 🟢 cumple |
| X47 | La ficha de un disco con notas lleva portada, artista, título, fecha, sello, subgéneros, n | web | bloquea | web | 🟢 cumple |
| X48 | Los filtros empiezan en 5 meses y dos subgéneros a la vez suman sus discos, con la cuenta  | web | bloquea | web | 🟢 cumple |
| X49 | «Lo mejor» del año está ponderado por número de reseñas: un disco con 1 reseña solo va por | web | bloquea | web | 🟢 cumple |
| X50 | El porcentaje de discos con enlace directo (no solo búsqueda) en Tidal, Spotify y Apple Mu | datos | vigila | consolidar | 🟢 cumple |
| X51 | Al tocar un disco no sale el destello azul del navegador y la ficha no muestra un aro azul | web | bloquea | web | 🟢 cumple |
| X52 | La cabecera tiene aire entre sus filas (logo y buscador, familias, filtros de fecha y filt | web | bloquea | web | 🟢 cumple |
| X53 | En la ficha, pasar al disco anterior o siguiente tarda menos de 0,6 s hasta ver el nuevo d | web | bloquea | web | 🟢 cumple |
| X54 | En un móvil lento (CPU 4× más lenta) cambiar de familia, de sección o de fechas repinta el | web | bloquea | web | 🟢 cumple |
| X55 | Con una conexión 4G (1,6 Mbit/s, 150 ms) abrir la ficha de un disco enseña título y portad | web | bloquea | web | 🟢 cumple |
| X56 | Al apoyar el dedo (o pasar el ratón) sobre un disco ya se piden su detalle y su portada gr | web | bloquea | web | 🟢 cumple |
| X37 | En «Lo mejor» el filtro de género reduce la lista (todas las filas son de ese género) y se | web | bloquea | web | 🟢 cumple |
| X57 | Con una semana elegida hay flechas para ir a la semana anterior y a la siguiente (la sigui | web | bloquea | web | 🟢 cumple |
| X58 | Los títulos de las tarjetas y del ranking se leen enteros hasta en 2 líneas (no se cortan  | web | vigila | web | ⚫ sin comprobación automática |
| X63 | Ningún control visible mide menos de 24 px (WCAG 2.5.8; los enlaces dentro de un texto est | web | vigila | web | ⚫ sin comprobación automática |
| X59 | En móvil las pestañas de familia avisan con un degradado de que hay más, «Géneros» se alca | web | vigila | web | ⚫ sin comprobación automática |
| X60 | Al buscar no hay fechas rápidas (se busca en todos los años) y una búsqueda sin resultados | web | vigila | web | ⚫ sin comprobación automática |
| X61 | Mi música vacío tiene un botón «Ver novedades» dentro del contenido que lleva a Novedades | web | vigila | web | ⚫ sin comprobación automática |
| X62 | La ficha de un disco sin reseñas muestra la sección compacta (no un título grande), deja 1 | web | vigila | web | ⚫ sin comprobación automática |
| X64 | En Filtros las fechas están en una sola sección (un título de fechas con «Año y mes» dentr | web | vigila | web | ⚫ sin comprobación automática |
| X65 | El número de cada día del calendario va sobre fondo opaco con contraste ≥ 4,5 : 1 en claro | web | vigila | web | ⚫ sin comprobación automática |
| X66 | Géneros tiene saltos a cada familia y la barra inferior no marca ningún destino mientras s | web | vigila | web | ⚫ sin comprobación automática |
| X67 | La ficha del artista no repite el mismo disco en dos estadísticas ni repite etiquetas | web | vigila | web | ⚫ sin comprobación automática |
| X68 | La ficha del disco tiene un bloque de datos etiqueta→valor (tipo, fecha, sello y, si hay c | web | vigila | web | ⚫ sin comprobación automática |
| X69 | Los botones de escuchar y comprar de la ficha miden al menos 44 px de alto y llevan un mon | web | vigila | web | ⚫ sin comprobación automática |
| X70 | La ficha del disco tiene un enlace «Avisar de un error» que abre una incidencia de GitHub  | web | vigila | web | ⚫ sin comprobación automática |
| X71 | Cada reseña con fecha muestra la antigüedad relativa («hace N d») junto a la fecha complet | web | vigila | web | ⚫ sin comprobación automática |
| X72 | En la lista de canciones de la ficha se marca como «Más escuchada» solo la canción con más | web | vigila | web | ⚫ sin comprobación automática |
| X73 | La página del artista muestra sus artistas parecidos (solo los que también están en la web | web | vigila | web | ⚫ sin comprobación automática |
| X74 | Las reseñas que AnyDecentMusic marca como «Print edition only» llevan la etiqueta «solo ed | web | vigila | web | ⚫ sin comprobación automática |
| X75 | En las listas de la ficha («Parecidos», «Más de este artista») la fecha de cada fila ocupa | web | vigila | web | ⚫ sin comprobación automática |
| X76 | El filtro de tipo de la discografía del artista enseña cuántos discos hay de cada tipo | web | vigila | web | ⚫ sin comprobación automática |
| X77 | La página del artista tiene el botón «Compartir» y el enlace «Avisar de un error» (inciden | web | vigila | web | ⚫ sin comprobación automática |
| X78 | Los botones y enlaces de la página del artista miden al menos 24 × 24 px (WCAG 2.5.8) | web | vigila | web | ⚫ sin comprobación automática |
| X79 | La tabla de lanzamientos en móvil no tiene filas altísimas: cada celda cabe en una línea ( | web | vigila | web | ⚫ sin comprobación automática |
| X80 | La cabecera del artista muestra cuántos seguidores tiene en Deezer cuando hay dato | web | vigila | web | ⚫ sin comprobación automática |
| X81 | La página del artista tiene un botón que carga el reproductor de Deezer con sus canciones  | web | vigila | web | ⚫ sin comprobación automática |
| X82 | Si el artista tiene más de 12 discos, la discografía tiene un buscador por título que filt | web | vigila | web | ⚫ sin comprobación automática |
| X84 | La cabecera del artista muestra su foto de Deezer, con texto alternativo y enlace a su pág | web | vigila | web | ⚫ sin comprobación automática |
| X85 | La ficha del disco usa letra legible en móvil (datos 16 px, botones 15 px, reseñas 15 px,  | web | vigila | web | ⚫ sin comprobación automática |
| X86 | La página del artista no tiene texto por debajo de 13 px, no repite el nombre del artista  | web | vigila | web | ⚫ sin comprobación automática |
| X87 | Al recargar una dirección de ficha o de artista no se ve primero el listado inicial: se ve | web | vigila | web | ⚫ sin comprobación automática |
| X88 | Ningún texto visible baja de 13 px en las tarjetas, la lista, la tabla, Lo mejor, Próximos | web | vigila | web | ⚫ sin comprobación automática |
| X89 | En la tabla y en la ficha ningún botón ni selector mide menos de 24 px de alto y los enlac | web | vigila | web | ⚫ sin comprobación automática |
| X90 | Las tarjetas marcan los discos destacados, la línea de género no se corta con puntos suspe | web | vigila | web | ⚫ sin comprobación automática |
| X91 | El listado se puede ordenar por «Más escuchados» (de más a menos fama) y por artista de la | web | vigila | web | ⚫ sin comprobación automática |
| X92 | En la tabla ordenada por fecha lo ya publicado va primero y lo anunciado va después | web | vigila | web | ⚫ sin comprobación automática |
| X93 | «Destacados» es un botón a la vista junto a los periodos y las etiquetas de periodo son ig | web | vigila | web | ⚫ sin comprobación automática |
| X94 | En móvil la tabla enseña entero el título del disco, sin desplazarse a los lados | web | vigila | web | ⚫ sin comprobación automática |
| X95 | Si no llegan los datos, la web dice qué pasa sin números técnicos y ofrece «Reintentar», q | web | vigila | web | ⚫ sin comprobación automática |
| X96 | En la ficha «Escuchar» y «Comprar» van antes de «Qué dice la crítica» y a menos de dos pan | web | vigila | web | ⚫ sin comprobación automática |
| X97 | La antigüedad de las reseñas dice «hace 1 mes», «hace 2 meses», «hace 1 año», sin errores  | web | vigila | web | ⚫ sin comprobación automática |
| X98 | Con más de 6 listas de fin de año la ficha enseña 5 y un botón «Ver las N listas» muestra  | web | vigila | web | ⚫ sin comprobación automática |
| X99 | Los títulos de sección de la ficha tienen el mismo nivel, hay separación antes de la críti | web | vigila | web | ⚫ sin comprobación automática |
| X100 | La portada no salta al llegar los datos: el desplazamiento de diseño (CLS) de la carga es  | web | vigila | web | ⚫ sin comprobación automática |
| X101 | Abrir una ficha no descarga el año entero antes de pintarla: el archivo del año se pide de | web | vigila | web | ⚫ sin comprobación automática |
| X102 | La carga de la portada respeta el presupuesto de data/presupuesto_rendimiento.yaml (peso y | web | vigila | web | ⚫ sin comprobación automática |
| X103 | Con conexión lenta (3G o ahorro de datos) abrir una ficha no descarga el año entero y la f | web | vigila | web | ⚫ sin comprobación automática |
| X104 | El puesto del año de la ficha viene en el detalle del disco, coincide con el calculado con | web | vigila | web | ⚫ sin comprobación automática |
| X120 | En escritorio (1280 px) los 4 destinos están en la misma fila que la marca y el buscador ( | web | vigila | web | ⚫ sin comprobación automática |
| X121 | Teclado (APG): Escape cierra la ficha y la leyenda y el foco vuelve al elemento que las ab | web | vigila | web | ⚫ sin comprobación automática |
| X122 | Filtro «Reseñado por» en Filtros: el índice lleva el medio de cada reseña (solo medios con | web | vigila | web | ⚫ sin comprobación automática |
| X123 | A1 y A16: el foco no cae en el cuerpo al filtrar la discografía (vuelve al chip o al selec | web | vigila | web | ⚫ sin comprobación automática |
| X124 | A2 y A3: los chips de tipo llevan aria-pressed, una búsqueda sin resultados en la discogra | web | vigila | web | ⚫ sin comprobación automática |
| X125 | A4, A7 y A8: la página del artista tiene un solo h1 con el nombre (la marca y la barra dej | web | vigila | web | ⚫ sin comprobación automática |
| X126 | A5 y A6: sin controles táctiles menores de 24 px, selectores de 36 px o más, filas de disc | web | vigila | web | ⚫ sin comprobación automática |
| X127 | A9, A10 y A12: foto y fans por cada artista con el mismo nombre, enlaces externos (MusicBr | web | vigila | web | ⚫ sin comprobación automática |
| X128 | A11: tipo, orden y búsqueda de la discografía van en la dirección (dtipo, dorden, dq), sin | web | vigila | web | ⚫ sin comprobación automática |
| X129 | A13 y A14: en escritorio el contenido del artista mide 1040 px como mucho con la cabecera  | web | vigila | web | ⚫ sin comprobación automática |
| X130 | A15: contraste real (axe-core, color-contrast) sin fallos en la página del artista, con y  | web | vigila | web | ⚫ sin comprobación automática |
| X131 | F1: la previa de index.html (y su precarga) solo lleva direcciones de imagen válidas (nada | web | vigila | web | ⚫ sin comprobación automática |
| X132 | F2: tests/e2e/fluidez.cjs mide por fotograma destellos A→B→A, imágenes recreadas, saltos d | web | vigila | web | ⚫ sin comprobación automática |
| X133 | F3: inicio.json se precarga en <head> y no espera a las portadas; las portadas de la previ | web | vigila | web | ⚫ sin comprobación automática |
| X134 | F4: abrir y cerrar una ficha, o ir a un artista y volver con «Atrás», conserva las mismas  | web | vigila | web | ⚫ sin comprobación automática |
| X135 | F5: la portada de la ficha usa la misma dirección que ya se ve en el listado (sin otra pet | web | vigila | web | ⚫ sin comprobación automática |
| X136 | F6: las portadas fuera de la pantalla no llevan «src» (las pide un cargador con Intersecti | web | vigila | web | ⚫ sin comprobación automática |
| X137 | F7 y F8: el cambio de pantalla es un fundido (View Transitions) si el navegador lo soporta | web | vigila | web | ⚫ sin comprobación automática |
| X138 | N9.24: el borde de los campos de texto, fechas y selectores se distingue del fondo con al  | web | vigila | web | ⚫ sin comprobación automática |
| X139 | N9.88: abrir directamente la página de un artista en escritorio no mueve la maqueta (CLS ≤ | web | vigila | web | ⚫ sin comprobación automática |
| X140 | N9.95 (B1 y B2): abrir directamente ?artista= pide solo base.json y el fichero del artista | web | vigila | web | ⚫ sin comprobación automática |
| X141 | N9.96: abrir ?artista= no baja las portadas de la previa de index.html (viven en un templa | web | vigila | web | ⚫ sin comprobación automática |
| X142 | N9.97: sitemap.xml lista todas las páginas estáticas a/<clave>.html de artista (y robots.t | web | vigila | web | ⚫ sin comprobación automática |
| X143 | N9.98: con filtros activos el botón de filtros dice «Filtros · N» (N = filtros activos) y  | web | vigila | web | ⚫ sin comprobación automática |
| X250 | N9.99: la cabecera del artista dice el tipo de año (grupo: formado; persona: nacimiento),  | web | vigila | web | ⚫ sin comprobación automática |
| X251 | N9.99: la discografía lleva una línea de tiempo de lanzamientos por año (una barra por año | web | vigila | web | ⚫ sin comprobación automática |
| X252 | N9.99: estados claros de la página del artista: sin origen ni año (lo dice), sin ficha en  | web | vigila | web | ⚫ sin comprobación automática |
| X253 | N9.99: los discos de la discografía que no tenemos enlazan a su ficha de MusicBrainz (rele | web | vigila | web | ⚫ sin comprobación automática |
| X270 | N9.102-4.3 (W3): al pasar de la lista a un artista o a otra sección y volver (con «Atrás»  | web | vigila | web | ⚫ sin comprobación automática |
| X271 | N9.102-4.2 (W2): las portadas solo salen de una lista cerrada de hosts (data/presupuesto_r | web | vigila | web | ⚫ sin comprobación automática |
| X272 | N9.102-4.1 (W1): el presupuesto de rendimiento (primera pantalla, elementos del documento  | web | vigila | web | ⚫ sin comprobación automática |
| X150 | N9.101: la vista de lista añade a cada tarjeta el sello, el país y la frase de la mejor re | web | vigila | web | ⚫ sin comprobación automática |
| X151 | N9.101: la tabla tiene las columnas Reseñas y País (ordenables; reseñas de mayor a menor p | web | vigila | web | ⚫ sin comprobación automática |
| X152 | N9.102: «Ordenar» está a la vista sobre los resultados (≥ 24 px), sincronizado con el del  | web | vigila | web | ⚫ sin comprobación automática |
| X153 | N9.103: la ficha muestra la insignia «Destacado», el atajo a «N listas», la frase de la me | web | vigila | web | ⚫ sin comprobación automática |
| X160 | N9.102-4.9: la primera pantalla baja un inicio.json de ≤ 150 KB comprimidos (las últimas s | web | vigila | web | ⚫ sin comprobación automática |
| X161 | N9.102-4.5: abrir una ficha pide un solo fichero data/d/<id>.json (≤ 6 KB comprimidos) con | web | vigila | web | ⚫ sin comprobación automática |
| X162 | N9.103-5.1: la página del artista enseña lo que ya recoge el código (final de la trayector | web | vigila | web | ⚫ sin comprobación automática |
| X163 | N9.103-6.5: el índice de discos no lleva portada_alt (el respaldo de la portada va en data | web | vigila | web | ⚫ sin comprobación automática |
| P15 | Cada fuente activa aporta algo propio (discos que ninguna otra tiene) y su lectura llega a | fuentes | vigila | recoger | 🔴 no cumple |
| R49 | Ningún disco repetido (mismo artista y título, o mismo disco de MusicBrainz) ni pares de t | datos | vigila | consolidar | 🔴 no cumple |
| R50 | Cobertura del universo de MusicBrainz de nuestros géneros (en la web o descartado con moti | descubrimiento | vigila | recoger | 🟢 cumple |
| R51 | Ningún disco publicado procede solo de una web que prohíbe su lectura (regla del usuario s | fuentes | bloquea | recoger | 🟢 cumple |
| R52 | Toda fuente apagada deja escrito el motivo | fuentes | vigila | recoger | 🟢 cumple |
| R53 | Los discos están clasificados con la versión actual de las reglas y la caché sirve el míni | procesos | vigila | orquestacion | 🟢 cumple |
| R54 | La muestra ciega de clasificación cubre cada subgénero con al menos 6 filas y tiene al men | clasificacion | vigila | clasificar | 🟢 cumple |
| R55 | Precisión y recuerdo por subgénero y familia con su intervalo, medidos solo sobre las fila | clasificacion | vigila | clasificar | 🟢 cumple |
| R56 | Cada uno de los 9 alias dudosos tiene su revisión (10 discos) y acierta al menos el 70 % d | clasificacion | vigila | clasificar | 🟡 aviso |
