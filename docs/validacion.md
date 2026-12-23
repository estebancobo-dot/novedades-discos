# Validación automática · 2026-12-23

Generado por `python -m scraper.validar` (cada semana en la Action). Cada requisito de `data/requisitos.yaml` se comprueba solo, con los datos; nada se revisa a mano.

🟢 cumple · 🟡 aviso · 🔴 no cumple · ⚪ sin datos todavía · ⚫ sin comprobación automática

## Por capa

| Capa | 🟢 | 🟡 | 🔴 | ⚪ | ⚫ |
|---|---:|---:|---:|---:|---:|
| alcance | 1 | 0 | 0 | 0 | 0 |
| clasificacion | 9 | 2 | 0 | 0 | 0 |
| datos | 10 | 3 | 2 | 0 | 1 |
| descubrimiento | 4 | 1 | 0 | 0 | 0 |
| estudio | 2 | 0 | 0 | 0 | 0 |
| fuentes | 20 | 0 | 1 | 0 | 0 |
| informe | 0 | 0 | 0 | 0 | 1 |
| proceso | 3 | 0 | 0 | 0 | 0 |
| procesos | 19 | 5 | 1 | 0 | 2 |
| publicacion | 1 | 0 | 0 | 0 | 0 |
| reglas | 3 | 1 | 0 | 0 | 0 |
| validacion | 5 | 0 | 0 | 0 | 0 |
| web | 267 | 1 | 6 | 0 | 1 |

**Total: 372 requisitos** · cumplen 344 · aviso 13 · no cumplen 10 · sin datos 0 · sin comprobación 5

**Por severidad** (cierra la puerta solo lo que *bloquea*): bloquea 143 (🔴 3, 🟡 1) · vigila 225 (🔴 7, 🟡 12) · info 4 (🔴 0, 🟡 0)

Requisitos que bloquean y hoy no cumplen: C1 (fallo), J2 (fallo), J6 (aviso), X49 (fallo)

## Cambios bruscos frente a la ejecución anterior

- fuente «scm_resenas»: 46 → 2
- fuente «scm_noticias»: 38 → 0
- fuente «whiskeyriff»: 137 → 1
- fuente «americanauk»: 1003 → 26
- fuente «twangville»: 108 → 1
- fuente «nodepression»: 341 → 18
- fuente «klof»: 414 → 11
- fuente «glide»: 742 → 87
- fuente «americanahighways»: 1048 → 10
- fuente «getreadytorock»: 541 → 20
- fuente «metalplanet»: 250 → 2
- fuente «louder»: 90 → 17
- fuente «pauseandplay»: 1676 → 0
- fuente «bandcampdaily»: 179 → 0
- fuente «bluesblast»: 510 → 25
- fuente «bluesrockreview»: 206 → 10
- fuente «dyingscene»: 29 → 1
- fuente «punktastic»: 198 → 6
- fuente «quietus»: 727 → 29
- fuente «sideline»: 932 → 61
- fuente «angrymetalguy»: 1187 → 34
- fuente «distortedsound»: 743 → 20
- fuente «louderthanwar»: 647 → 6
- fuente «psychedelicbaby»: 100 → 2
- fuente «radar_musicbrainz»: 4177 → 518
- fuente «radar_listenbrainz»: 21138 → 594
- fuente «radar_deezer»: 3361 → 105
- fuente «newwest»: 75 → 0
- fuente «louder_mejores»: 34 → 50
- fuente «synthpopfanatic_mejores»: 25 → 50
- fuente «folking»: 384 → 10
- motivo «fuera de la ventana»: 217 → 75
- motivo «idioma ita»: 77 → 121
- motivo «idioma jpn»: 59 → 94
- motivo «no es un disco de un artista»: 336 → 1211
- motivo «sin fecha conocida»: 98 → 157
- fuente «scm_noticias» ha dejado de dar discos (38 → 0)
- fuente «pauseandplay» ha dejado de dar discos (1676 → 0)
- fuente «bandcampdaily» ha dejado de dar discos (179 → 0)
- fuente «regen» ha dejado de dar discos (633 → 0)
- fuente «newwest» ha dejado de dar discos (75 → 0)
- fuente «ohboy» ha dejado de dar discos (10 → 0)
- fuente «bpm_mejores» ha dejado de dar discos (50 → 0)
- fuente «beatsperminute» ha dejado de dar discos (355 → 0)

## Comprobaciones que fallan o avisan

- 🔴 **frescura_fuente**: fuentes activas que llevan mucho más de su cadencia sin aportar nada (fallo: obsoletas, más de 180 días) — 13
    - melodicrock: último item 2026-06-23 (183 días; su cadencia es de 14 días y el umbral 42)
    - scm_radar: casi nada en 2025-03, 2025-04, 2025-05, 2025-06, 2025-07, 2025-08, 2025-09, 2025-10, 2025-11, y sí en los meses de alrededor
    - scm_noticias: último item 2026-10-06 (78 días; su cadencia es de 14 días y el umbral 42)
    - whiskeyriff: último item 2026-11-16 (37 días; su cadencia es de 5 días y el umbral 30)
    - fireworks: último item 2026-10-23 (61 días; su cadencia es de 18 días y el umbral 52)
- 🔴 **resenas_cobertura**: 6878 de 17500 discos publicados tienen reseña = 39.3 % (mínimo 30.0 %); tres o más: 9.5 %; por familia: blues 60.1 %; country 60.4 %; folk 50.8 %; hardrock 36.1 %; indiepop 32.6 %; metal 48.5 %; punkgarage 36.4 %; rock 33.1 %; synthdark 13.6 %; 8499 discos solo de radar = 48.6 % (máximo 40.0 %) — 39.3
- 🔴 **reseñas_con_frase**: 7489 de 16003 reseñas con frase; 686 empiezan a medias — 46.8
    - None: hit the ground running with début album Westbound in 2025 wi
    - None: release their third album, pre-post-truth, containing twelve
    - None: has already had one career, releasing his first album in 200
    - None: is a musician from North West England who released two album
    - None: need no introduction. Bursting onto the scene in 2018, the M
- 🔴 **resenas_por_mes**: % de discos con reseña por familia y mes; ningún mes por debajo del 50% de su media — blues {'2025-01': 69.0, '2025-02': 68.4, '2025-03': 63.8, '2025-04': 58.9, '2025-05': 56.2, '2025-06': 60.7, '2025-07': 47.9, '2025-08': 68.6, '2025-09': 54.2, '2025-10': 63.9, '2025-11': 52.6, '2025-12': 61.5, '2026-01': 70.0, '2026-02': 69.6, '2026-03': 65.2, '2026-04': 50.8, '2026-05': 61.7, '2026-06': 55.9, '2026-07': 52.9, '2026-08': 60.0, '2026-09': 67.2, '2026-10': 58.7}, country {'2025-01': 67.1, '2025-02': 76.9, '2025-03': 57.1, '2025-04': 62.4, '2025-05': 64.8, '2025-06': 67.0, '2025-07': 64.4, '2025-08': 67.6, '2025-09': 69.9, '2025-10': 67.2, '2025-11': 67.5, '2025-12': 41.2, '2026-01': 56.0, '2026-02': 49.0, '2026-03': 57.7, '2026-04': 58.6, '2026-05': 55.9, '2026-06': 53.7, '2026-07': 55.3, '2026-08': 48.8, '2026-09': 64.3, '2026-10': 62.7}, folk {'2025-01': 54.8, '2025-02': 62.1, '2025-03': 45.6, '2025-04': 58.7, '2025-05': 50.3, '2025-06': 51.6, '2025-07': 51.2, '2025-08': 59.3, '2025-09': 66.4, '2025-10': 50.9, '2025-11': 46.6, '2025-12': 39.6, '2026-01': 42.6, '2026-02': 41.9, '2026-03': 53.9, '2026-04': 37.4, '2026-05': 52.4, '2026-06': 47.9, '2026-07': 47.7, '2026-08': 53.2, '2026-09': 58.4, '2026-10': 49.1}, hardrock {'2025-01': 38.3, '2025-02': 41.5, '2025-03': 50.0, '2025-04': 36.8, '2025-05': 29.3, '2025-06': 33.3, '2025-07': 39.2, '2025-08': 34.6, '2025-09': 37.9, '2025-10': 30.9, '2025-11': 26.5, '2025-12': 10.5, '2026-01': 34.7, '2026-02': 30.4, '2026-03': 43.8, '2026-04': 39.7, '2026-05': 42.4, '2026-06': 64.3, '2026-07': 38.3, '2026-08': 31.1, '2026-09': 37.4, '2026-10': 34.4}, indiepop {'2025-01': 30.7, '2025-02': 35.9, '2025-03': 33.3, '2025-04': 42.6, '2025-05': 40.6, '2025-06': 28.8, '2025-07': 35.2, '2025-08': 32.0, '2025-09': 32.1, '2025-10': 31.2, '2025-11': 32.0, '2025-12': 18.9, '2026-01': 28.7, '2026-02': 29.4, '2026-03': 33.9, '2026-04': 27.5, '2026-05': 32.4, '2026-06': 35.6, '2026-07': 42.9, '2026-08': 35.3, '2026-09': 34.3, '2026-10': 27.0}, metal {'2025-01': 52.4, '2025-02': 48.9, '2025-03': 48.0, '2025-04': 45.9, '2025-05': 46.8, '2025-06': 49.3, '2025-07': 48.4, '2025-08': 54.0, '2025-09': 46.1, '2025-10': 46.3, '2025-11': 48.7, '2025-12': 22.9, '2026-01': 47.9, '2026-02': 47.7, '2026-03': 54.8, '2026-04': 47.5, '2026-05': 50.9, '2026-06': 50.0, '2026-07': 53.2, '2026-08': 54.4, '2026-09': 50.7, '2026-10': 49.7}, punkgarage {'2025-01': 47.1, '2025-02': 46.3, '2025-03': 34.5, '2025-04': 36.3, '2025-05': 38.0, '2025-06': 34.5, '2025-07': 27.5, '2025-08': 42.6, '2025-09': 33.6, '2025-10': 30.1, '2025-11': 32.5, '2025-12': 26.1, '2026-01': 31.8, '2026-02': 36.5, '2026-03': 39.8, '2026-04': 39.2, '2026-05': 37.9, '2026-06': 35.5, '2026-07': 51.9, '2026-08': 41.9, '2026-09': 37.2, '2026-10': 30.1}, rock {'2025-01': 28.2, '2025-02': 37.9, '2025-03': 34.3, '2025-04': 40.1, '2025-05': 34.0, '2025-06': 37.0, '2025-07': 26.9, '2025-08': 37.3, '2025-09': 34.7, '2025-10': 30.4, '2025-11': 25.5, '2025-12': 14.4, '2026-01': 32.1, '2026-02': 27.8, '2026-03': 31.4, '2026-04': 27.3, '2026-05': 33.6, '2026-06': 42.1, '2026-07': 41.7, '2026-08': 36.1, '2026-09': 46.2, '2026-10': 37.0}
    - hardrock 2025-12: 10.5 % (media de la familia 37 %)
    - metal 2025-12: 22.9 % (media de la familia 48 %)
    - rock 2025-12: 14.4 % (media de la familia 33 %)
- 🔴 **sin_jerga**: textos para el usuario sin jerga técnica — 1
    - docs/estado.md: «json»
- 🟡 **descartes_con_resenas**: descartados con 2 o más reseñas especializadas sin revisar (revisar la regla); 2 ya revisados — 12
    - Tuk Smith & The Restless Hearts – Troubled Paradise: EP (según la fuente)
    - John Lee Hooker – The Standard School Broadcast Recordings: clasificación: edición ampliada de «The Standard School Broa
    - Femi Kuti – Journey Through Life: clasificación: fuente mixta y ningún subgénero de la taxonom
    - LIFE – LIFE: clasificación: fuente mixta y ningún subgénero de la taxonom
    - 100%WET – 100%WET: clasificación: fuente mixta y ningún subgénero de la taxonom
- 🟡 **titulos_de_noticia**: no son discos o repiten identificador: siguen en los datos y la web ya los deja fuera (los quitará la próxima clasificación) — 221
    - Grateful Dead – Dicks Picks Vol. 62, Vol. 63 and Vol. 64
    - haircuts for men – ショートバースト送信
    - haircuts for men – 大理石のファンタジー II
    - haircuts for men – ミニアルバム 初期の制作物 v1
    - GUILD MERCHANT – キャップストーン
- 🟡 **metricas_clasificacion**: 275 filas ciegas revisadas, 54 subgéneros medidos, 16 desaparecidos aparte — 275
    - singer-songwriter: precisión 0.375 (IC95 0.137–0.694, 8 casos)
- 🟡 **alias_dudosos**: 89 discos de alias dudosos revisados — 89
    - «R&B» → soul-blues: 10.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
    - «vaporwave» → synthwave: 20.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
    - «experimental» → experimental-rock: 11.1 % de acierto en 9 discos revisados (mínimo 70.0 %)
    - «pop rock» → pop-rock: 60.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
    - «soft rock» → aor: 30.0 % de acierto en 10 discos revisados (mínimo 70.0 %)
- 🟡 **presupuesto_web**: el que más se acerca a su tope es «anio», al 78 % (aviso 70 %, fallo 90 %) — 78.1
    - anio: 3.12 MB de 4.00 (78 %)
    - buscar: 2.16 MB de 3.00 (72 %)
- 🟡 **tamano_sitio**: site/ ocupa 792 MB, el 74 % de 1024 MiB de GitHub Pages (aviso 70 %, fallo 90 %) — 73.8
- 🟡 **portadas_de_casa**: 88.1 % de 17160 portadas son copia nuestra; fuera: Deezer 1923, otras webs 88, Cover Art Archive 35; 588 discos sin portada; la foto grande de la ficha también es nuestra en el 74.7 % — 88.1
    - Frànçois & the Atlas Mountains – Halage
    - Confess – Metalmorphosis
    - Water Damage – Gnration 032926
    - The Hellacopters – Cream Of The Crap! Collected Non-Album Works - Volume 3
    - Sub Morphine – LightWave
- 🟡 **reglas_y_cache_al_dia**: solo el 4.3 % de las peticiones vino de la caché (mínimo 50 %) — discos_viejos 0, cache_pct 4.3
- 🟡 **fuente_con_aporte_unico**: fuentes sin aporte único en los últimos 90 días (discos con fecha desde 2026-09-24) — scm_radar [123, 40], scm_resenas [5, 1], scm_noticias [2, 0], whiskeyriff [9, 0], americanauk [114, 38], twangville [9, 0], cst [14, 5], nodepression [22, 0]
    - scm_noticias: 2 discos, 0 únicos
    - whiskeyriff: 9 discos, 0 únicos
    - twangville: 9 discos, 0 únicos
    - nodepression: 22 discos, 0 únicos
    - glide: 52 discos, 0 únicos
- 🟡 **lectura_llega_al_inicio_de_ventana**: fuentes cuya lectura no llega a 2025-02-15 (o a su inicio de lectura) — 5
    - getreadytorock: su fecha más antigua es 2026-07-08, inicio de ventana 2025-01-01
    - louder: su fecha más antigua es 2026-11-20, inicio de ventana 2025-01-01
    - bandcampdaily: su fecha más antigua es 2026-03-13, inicio de ventana 2025-01-01
    - stereogum_aotw: su fecha más antigua es 2026-03-10, inicio de ventana 2025-01-01
    - dyingscene: su fecha más antigua es 2025-04-17, inicio de ventana 2025-01-01
- 🟡 **acierto_por_fuente**: fuentes con acierto casi nulo (items / entradas leídas) — 6
    - scm_noticias: 0 items de 31 entradas leídas (0%; mínimo 10%)
    - whiskeyriff: 1 items de 95 entradas leídas (1%; mínimo 10%)
    - metalplanet: 2 items de 67 entradas leídas (3%; mínimo 10%)
    - dyingscene: 1 items de 30 entradas leídas (3%; mínimo 10%)
    - louderthanwar: 6 items de 62 entradas leídas (10%; mínimo 10%)
- 🟡 **estado_sin_novedades_o_aviso**: fuentes en estado «aviso» o «sin_novedades» — 3
    - scm_noticias: sin_novedades vacía: HTTP 200, 29495 bytes, 31 entradas, 26 sin patrón
    - pauseandplay: sin_novedades 
    - bandcampdaily: sin_novedades 
- 🟡 **modulos_con_prueba**: módulos de scraper/ que ninguna prueba nombra — 2
    - html_texto
    - probar
- 🟡 **perdidos_reportados**: 2 de 3 en la web; 1 con causa apuntada — 2
    - Zeitgeist – These Colours: comprobado 2026-12-06: no figura en MusicBrainz ni en Deezer (búsqueda por artista y por título); sin fuente que lo anuncie no se puede añadir
- 🟡 **duplicados_parecidos**: 37 pares sospechosos (aviso a partir de 30) — 37
    - haircuts for men: «DELUXE ’70, V6» ~ «DELUXE ’70, V7» (92)
    - NEEDTOBREATHE: «Best of the Insiders: 4th Edition» ~ «Best of the Insiders: 5th Edition» (97)
    - LiSA: «LiVE is Smile Always～COCKTAiL PARTY～ [SOUR] at 国立代々木競技場第一体育館» ~ «LiVE is Smile Always～COCKTAiL PARTY～ [SWEET] at 国立代々木競技場第一体育館» (92)
    - known artiste: «𝗢𝗠𝗡𝗜 𝗘𝗡𝗖𝗢𝗗𝗘» ~ «𝗢𝗠𝗡𝗜 𝗗𝗘𝗖𝗢𝗗𝗘» (91)
    - Little Freddie King: «I Used to Be Down» ~ «I Use To Be Down» (97)
- 🟡 **calidad_artistas**: calidad por campo de los datos de artista (ficha, discografía, biografía, parecidos) — ficha {'con_fecha': 13538, 'sin_fecha': 388, 'caducados_pct': 0.0, 'max_semana_pct': 6.9}, discografia {'con_fecha': 13932, 'sin_fecha': 0, 'caducados_pct': 0.0, 'max_semana_pct': 12.0}, biografia {'con_fecha': 2216, 'sin_fecha': 0, 'caducados_pct': 0.0, 'max_semana_pct': 12.5}, parecidos {'con_fecha': 12301, 'sin_fecha': 0, 'caducados_pct': 0.0, 'max_semana_pct': 12.1}, discografias_sin_total 1062, discos_sin_artista_pct 10.2
    - 1062 discografías leídas con una sola página: no consta si están enteras (N9.538)

## Tus peticiones (`data/peticiones.yaml`)

**230 peticiones** sacadas del chat · cumplidas 157 · pendientes 47 · sin comprobar 25 · rechazadas por una regla tuya 1. Cumplida: todos sus requisitos en verde y todas sus tareas hechas. Sin comprobar: nada mira lo que se pidió.

| Petición | Mensaje | Qué pediste | Estado | Qué falta |
|---|---:|---|---|---|
| Q009 | 1 | Datos de cada disco (artista, título, fecha, sello, subgéneros, etiquetas, portada, pistas, tipo, fuentes, res | 🔴 pendiente | R26 |
| Q015 | 1 | Informe: discos por familia y subgénero, % con subgénero, % en Bandcamp, solo en una fuente, comparación con A | 🔴 pendiente | M1 |
| Q016 | 1 | Plan corto antes de programar y un commit por fase | 🔴 pendiente | R34 |
| Q018 | 2 | Preguntas y explicaciones sin tecnicismos | 🔴 pendiente | M5 |
| Q027 | 13 | Añadir los géneros y subgéneros de agenda-conciertos (rock, pop y afines; también el mensaje 14) | 🔴 pendiente | R46 |
| Q038 | 32 | No cerrar tareas a la ligera; usar todas las fuentes posibles; todo automático (también el 33) | 🔴 pendiente | P4 |
| Q042 | 43 | Arquitectura moderna, escenarios normales, de borde y de error, tolerancia a fallos, persistencia, velocidad,  | 🔴 pendiente | R38 |
| Q043 | 47 | Todo lo dicho en un plan con tareas validadas al 100 %; ¿en qué te basas para diseñar cada capa? | 🔴 pendiente | P4 |
| Q046 | 52 | Nada a mano en la sesión: todo en código automático sin gastar tokens (también el 53) | 🔴 pendiente | P4 |
| Q051 | 57 | Saber cómo entran los discos nuevos cada semana y que no se pierden | 🔴 pendiente | R44 |
| Q052 | 57 | Saber que todo el procesamiento es correcto (también 58: descubrimiento, categorías, reseñas) | 🔴 pendiente | P4 |
| Q053 | 59 | Revisarlo todo automático y al 100 %, en todas las capas, y reanudable sin perder nada | 🔴 pendiente | P4 |
| Q061 | 80 | ¿Qué fuentes usas? Faltan Caitlyn Smith – Peace in My Mind, Zeitgeist – These Colours y Wycked Angel – Intensi | 🔴 pendiente | R44 |
| Q068 | 85 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados | 🔴 pendiente | R47 |
| Q070 | 85 | Cómo se decidieron los géneros y subgéneros | 🔴 pendiente | R46 |
| Q073 | 88 | Adelante con la propuesta de géneros tal cual (y de dónde la he sacado) | 🔴 pendiente | R46 |
| Q095 | 143 | ¿Está todo apuntado de verdad en el plan y la agenda? (con capturas: la carga de 2025 a medias y el uso del pl | 🔴 pendiente | N3 |
| Q114 | 204 | Tidal abre el navegador y no la app (Spotify sí abre la app); en la web Spotify sale destacado y Tidal con lup | 🔴 pendiente | N0.19 |
| Q115 | 205 | Por qué las fases son así, qué hacen las apps profesionales, qué frameworks, proyectos de GitHub, persistencia | 🔴 pendiente | N0.19 |
| Q163 | 324 | Persistencia en ficheros de texto guardados en git en 2026 es absurda; los cambios explicados son cosméticos,  | 🔴 pendiente | N9.101 |
| Q166 | 335 | La web nueva: ¿está terminada y en main? Siguen tardando las imágenes en listados, ficha (álbumes similares),  | 🔴 pendiente | N9.104 |
| Q170 | 362 | En móvil la web sigue mal: el listado tarda con scroll rápido y las portadas tardan en cargar; los álbumes sim | 🔴 pendiente | N9.111, N9.114, N9.120 |
| Q172 | 374 | Que la web cargue rápido y navegue fluida: imágenes lentas en cualquier página, recarga mala; saber si lo hech | 🔴 pendiente | N9.120 |
| Q175 | 418 | Parar la carga y relanzarla con el arreglo; saber por qué hay fallos tan grandes en producción desde hace 3 se | 🔴 pendiente | N9.476 |
| Q176 | 419 | Pruebas de integración y validación de todo, como un producto profesional | 🔴 pendiente | N9.476 |
| Q177 | 420 | No depender de una carga larga cada vez que hay algo nuevo: poder trabajar de otra forma | 🔴 pendiente | N9.477 |
| Q179 | 423 | Que copiar a la web las portadas de fuera y crear las miniaturas sea automático, sin tener que pedírselo | 🔴 pendiente | N9.481 |
| Q190 | 436 | Que aguante años de artistas, álbumes e información y entidades nuevas, en velocidad, búsqueda y cargas | 🔴 pendiente | N9.324, N9.327 |
| Q191 | 437 | Con 20 años de discos: filtrar 2014 por género y ordenarlo, un listado de sellos y una búsqueda como la de Spo | 🔴 pendiente | N9.492 |
| Q193 | 439 | La portada parpadea y no carga al bajar; todas las imágenes van lentas; navegación mala y lenta | 🔴 pendiente | N9.481 |
| Q196 | 442 | Revisar al completo los registros de los workflows de datos | 🔴 pendiente | N9.499 |
| Q197 | 444 | Las fotos salen lentas al bajar rápido y al abrir fichas; al recargar sigue el parpadeo | 🔴 pendiente | N9.500 |
| Q198 | 444 | Revisar en detalle cada fichero del código subido y saber por qué se llenan los recursos de GitHub | 🔴 pendiente | N9.500 |
| Q199 | 445 | Cuántos ficheros hay, si están revisados uno a uno por bloques funcionales y unidos a tareas; las imágenes se  | 🔴 pendiente | N9.500 |
| Q203 | 451 | Que las imágenes vayan bien en todas las pantallas, no solo en el listado | 🔴 pendiente | N9.500 |
| Q204 | 452 | El listado y el resto de pantallas tardan en cargar: auditoría de todas | 🔴 pendiente | N9.500 |
| Q205 | 453 | No arreglar a medias ni improvisar: auditoría completa con causas, opciones y mejoras antes de tocar | 🔴 pendiente | N9.500 |
| Q208 | 460 | Revisar los pantallazos y las webs accesibles y resolver el tema de las imágenes al completo, de una vez | 🔴 pendiente | N9.503, N9.531 |
| Q211 | 464 | Revisar código, pantallas propias, webs accesibles y pantallazos, mezclarlo todo y cerrar la carga de imágenes | 🔴 pendiente | N9.503 |
| Q215 | 469 | Nada a medias: si GitHub no puede guardar todos los ficheros al crecer, buscar otra solución | 🔴 pendiente | N9.503, N9.492 |
| Q216 | 470 | Sí a los repositorios de portadas de 2025 y 2026; y saber si Deezer deja copiar sus portadas a una web sin áni | 🔴 pendiente | N9.503 |
| Q217 | 476 | Sí a la copia completa; qué queda para cerrar las imágenes, si se usa lo más moderno o algo hecho a mano, si s | 🔴 pendiente | N9.503 |
| Q218 | 477 | Lanzar en paralelo todas las tareas del bloque de imágenes, si se puede | 🔴 pendiente | N9.503 |
| Q220 | 479 | No trabajar en más años que los del catálogo: no lo ha pedido | 🔴 pendiente | N9.503 |
| Q222 | 484 | Quitar la actualización diaria hasta que la aplicación esté completa y terminada | 🔴 pendiente | N9.562 |
| Q224 | 488 | Saber si es cierto lo de las tareas descartadas y repetidas (487: cómo se llegó a esa conclusión) | 🔴 pendiente | N9.101 |
| Q225 | 489 | Dejar la base de datos para más adelante, seguir en paralelo con las tareas que toquen y saber el estado: work | 🔴 pendiente | N9.101 |
| Q044 | 48 | Revisar el chat de arriba a abajo y escribir lo pedido, lo hecho y lo validado | ⚪ sin comprobar | — |
| Q074 | 90 | Contestar cada mensaje y tenerlo en cuenta en el plan; terminar sin depender de la sesión (se queda sin tokens | ⚪ sin comprobar | — |
| Q081 | 107 | Seguir todo de forma automática sin consultarle, salvo lo que se salga de lo planeado | ⚪ sin comprobar | — |
| Q083 | 117 | Hacer de forma continuada todas las tareas posibles hasta acabar el plan, validado al 100 % y automático (sin  | ⚪ sin comprobar | — |
| Q096 | 144 | Que el relevo entre sesiones funcione (no quiere cambiar de sesión) y que haya un plan detallado a bajo nivel  | ⚪ sin comprobar | — |
| Q100 | 159 | Que el listado de tareas esté en orden y completo (una sola lista ordenada de lo que falta) | ⚪ sin comprobar | — |
| Q101 | 160 | Queja grave: cerca de 3 semanas sin producto cerrado ni horizonte; duda de que el plan tenga todo y de cómo se | ⚪ sin comprobar | — |
| Q105 | 172 | Queja: pruebas en local que tardan más de una hora sin acabar; pregunta qué pruebas son, por qué no se hacen e | ⚪ sin comprobar | — |
| Q129 | 242 | DISCOGS_TOKEN ya existe (reabrir la nota de usuarios de Discogs); ¿está completa la ficha del disco?; ¿qué sig | ⚪ sin comprobar | — |
| Q135 | 251 | Revisar completamente lo del álbum y del artista para ver si queda algo pendiente o algún hueco frente a los 3 | ⚪ sin comprobar | — |
| Q149 | 281 | Además de lo escrito, hacer yo el análisis de lo que hoy se espera de una arquitectura de datos de este tipo y | ⚪ sin comprobar | — |
| Q151 | 292 | Tener un solo documento o como mucho 5–10 (había 41) y no uno por petición; fundirlos en 8 (7 a mano + los gen | ⚪ sin comprobar | — |
| Q154 | 297 | El usuario no aprueba nada técnico: lo decide Claude a partir del análisis completo de datos (todos los nivele | ⚪ sin comprobar | — |
| Q157 | 302 | No lanzar cargas de datos sin pedirlo (se canceló la #49001606569); decir qué fases de datos se van a cambiar  | ⚪ sin comprobar | — |
| Q159 | 305 | Organizar el análisis y las tareas por capas: globales (técnica, infraestructura, pipelines, configuración) y  | ⚪ sin comprobar | — |
| Q160 | 306 | Las tareas pueden ir juntas o separadas dentro de una fase de implementación (no todo blanco o negro); no crea | ⚪ sin comprobar | — |
| Q162 | 320 | Parar el workflow, acabar todas las tareas de datos y lanzar el workflow nuevo completo o una prueba rápida (s | ⚪ sin comprobar | — |
| Q165 | 333 | Revisar en profundidad toda la arquitectura general, cada fase y etapa de las pipelines, en todos los aspectos | ⚪ sin comprobar | — |
| Q181 | 425 | Analizar de verdad por qué todo es estático y cambiar la arquitectura si hace falta (pedido muchas veces) | ⚪ sin comprobar | — |
| Q182 | 426 | Mirar el estado del arte de cómo están construidas las webs de este tipo antes de elegir la implementación | ⚪ sin comprobar | — |
| Q184 | 429 | Que se contesten sus preguntas y se haga lo que dice, antes de ponerse a construir por cuenta propia | ⚪ sin comprobar | — |
| Q185 | 430 | Confirmar al 100 % que el servidor no cobra y saber qué otras alternativas hay | ⚪ sin comprobar | — |
| Q186 | 431 | Saber si todos los workflows se pasan al servidor nuevo o qué cambia exactamente | ⚪ sin comprobar | — |
| Q187 | 432 | Que el servidor no sea solo para buscar: también filtrar por género, navegar, abrir un disco o un artista | ⚪ sin comprobar | — |
| Q227 | 494 | Que se conteste a todas las preguntas en cuanto llegan | ⚪ sin comprobar | — |
| Q025 | 10 | Pruebas de concepto saltándose Cloudflare con otras apps | ⛔ rechazada | La regla del propio usuario (mensaje 1 y CLAUDE.md) es no saltarse captchas ni b |
| Q001 | 1 | Web de novedades de country/americana/folk y hard rock/AOR, solo discos en inglés | 🟢 cumplida | — |
| Q002 | 1 | Mejor que el mercado frente a AOTY y la prensa: más discos, antes y con el subgénero correcto; si no, decirlo | 🟢 cumplida | — |
| Q003 | 1 | Taxonomía cerrada con alias, varios subgéneros por disco y subgéneros frontera | 🟢 cumplida | — |
| Q004 | 1 | Etiquetas que no encajan: al LLM una sola vez y guardar la respuesta en mapeo_etiquetas.csv | 🟢 cumplida | — |
| Q005 | 1 | Nunca crear subgéneros automáticamente: proponerlos en el informe | 🟢 cumplida | — |
| Q006 | 1 | Fuentes de prensa, listados y sellos concretos, verificadas una a una; descartar las de captcha | 🟢 cumplida | — |
| Q007 | 1 | Enriquecer con Bandcamp y MusicBrainz a 1 petición/4 s y 1/s; ante captcha o bloqueo, parar y avisar | 🟢 cumplida | — |
| Q008 | 1 | Buscar 5 fuentes más por familia y proponerlas | 🟢 cumplida | — |
| Q010 | 1 | Portada: cuadrícula de portadas por semana, la más reciente arriba | 🟢 cumplida | — |
| Q011 | 1 | Ficha: portada, artista, título, fecha, sello, subgéneros, reseñado en (con notas) y enlaces | 🟢 cumplida | — |
| Q012 | 1 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello y búsqueda | 🟢 cumplida | — |
| Q013 | 1 | Pensada primero para móvil | 🟢 cumplida | — |
| Q014 | 1 | Estática en GitHub Pages y datos actualizados cada semana con una Action | 🟢 cumplida | — |
| Q017 | 1 | No inventar datos ni fuentes; si algo no funciona, decirlo y seguir | 🟢 cumplida | — |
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
| Q031 | 16 | Revisar qué ofrecen AOTY, RYM, Metacritic y AllMusic, de forma automática (también 17, 26, 30 y 57) | 🟢 cumplida | — |
| Q032 | 22 | Repositorios de GitHub sobre novedades de discos y sus capturas (también el 23) | 🟢 cumplida | — |
| Q033 | 24 | ¿Tidal tiene API gratis? | 🟢 cumplida | — |
| Q034 | 25 | Todo lo de las conversaciones en tareas, sin perder nada (también 47 y 48) | 🟢 cumplida | — |
| Q035 | 27 | Claves LASTFM_KEY y DISCOGS_TOKEN como secretos, sin que salgan en claro | 🟢 cumplida | — |
| Q036 | 29 | Ser automático y autónomo | 🟢 cumplida | — |
| Q037 | 31 | Lo mejor del año: cómo se hace y qué géneros incluye | 🟢 cumplida | — |
| Q039 | 34 | Listas de fin de año de yearendlists.com (AllMusic y todas las de discos) | 🟢 cumplida | — |
| Q040 | 36 | ¿Aportan Musicboard, MusicTaste y The Shfl? | 🟢 cumplida | — |
| Q041 | 42 | Persistencia entre fases y datos guardados; web publicada; ¿sirve New Music Tracker? | 🟢 cumplida | — |
| Q045 | 49 | Plan a corto, medio y largo plazo con bloques, tareas normalizadas, estado, entradas y validación; paralelizar | 🟢 cumplida | — |
| Q047 | 54 | Aprobar las peticiones de cambio de forma automática | 🟢 cumplida | — |
| Q048 | 55 | Web profesional: carátulas, reseñas integradas, puntuaciones claras y artistas claros | 🟢 cumplida | — |
| Q049 | 56 | Revisar a fondo New Music Tracker | 🟢 cumplida | — |
| Q050 | 57 | Poder cargar el año 2025 en el futuro | 🟢 cumplida | — |
| Q054 | 62 | Web en inglés y español con selector (y el 63: cambiar el título) | 🟢 cumplida | — |
| Q055 | 67 | Lo valoras tú contra los requisitos, no yo | 🟢 cumplida | — |
| Q056 | 73 | Mejoras de usabilidad en todas las secciones (listados, velocidad, filtros, detalles) y todos los requisitos e | 🟢 cumplida | — |
| Q057 | 74 | Todos los años y meses en los filtros y filtros rápidos de fechas | 🟢 cumplida | — |
| Q058 | 76 | Sí a: la familia de la fuente solo si no hay subgéneros claros de otra, y quitar los estados de ánimo (C20) | 🟢 cumplida | — |
| Q059 | 76 | Enlace a Tidal (¿fijo o búsqueda?) | 🟢 cumplida | — |
| Q060 | 77 | Enlace de cada canción | 🟢 cumplida | — |
| Q062 | — | ¿Cómo haces las críticas? Ella Langley – Dandelion es muy famoso y no tiene ninguna (mensaje con capturas) | 🟢 cumplida | — |
| Q063 | 83 | Navegación y usabilidad con un estudio de la UX más moderna | 🟢 cumplida | — |
| Q064 | 85 | En el móvil (Pixel 9): cómo se vuelve al inicio y cómo se limpian los filtros; menos confuso | 🟢 cumplida | — |
| Q065 | 85 | Qué significan Destacados (Featured) y los distintos iconos | 🟢 cumplida | — |
| Q066 | 85 | Demasiados discos al azar y nada famosos; faltan los importantes de artistas de éxito, en todos los estilos | 🟢 cumplida | — |
| Q067 | 85 | Que los discos de cada semana entren solos | 🟢 cumplida | — |
| Q069 | 85 | ¿Se han tenido en cuenta las listas de años que pasé? | 🟢 cumplida | — |
| Q071 | 85 | Todo lo del chat grabado en tareas validadas; proceso automático y que no dependa del chat | 🟢 cumplida | — |
| Q072 | 86 | ¿Tiene sentido para discos el árbol de géneros sacado de la agenda de conciertos? Quiero esos géneros o pareci | 🟢 cumplida | — |
| Q075 | 91 | Saber el estado de las tareas: hecho, en marcha, pendiente, % acabado y cuántos días faltan | 🟢 cumplida | — |
| Q076 | 92 | Gastar mucho menos cuota (18 % de la semanal desde las 22 h) y no quedarse parado de madrugada | 🟢 cumplida | — |
| Q077 | 93 | Qué hay en la web y qué discos entran este sábado: la recogida programada tiene que funcionar sí o sí | 🟢 cumplida | — |
| Q078 | 95 | No perder trabajo por cortes (¿qué persistencia y cada cuánto?) y no tener que abrir él sesiones nuevas | 🟢 cumplida | — |
| Q079 | 97 | ¿Todo es automático y tú no haces nada? Gastar pocos tokens pero acabar todas las tareas pendientes del plan;  | 🟢 cumplida | — |
| Q080 | 102 | Que decida yo la arquitectura y el orden: sin ruido, sin gastar tokens, automático y asíncrono (fusión automát | 🟢 cumplida | — |
| Q082 | 109 | Revisar la web de arriba a abajo en detalle: carga en español y pasa a inglés, márgenes mal entre widgets, por | 🟢 cumplida | — |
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
| Q094 | 141 | Separar el desarrollo de la interfaz de la web de la carga de discos (hoy chocan y no se puede publicar mientr | 🟢 cumplida | — |
| Q097 | 147 | Hacer ya lo que dije que se podía hacer en paralelo sin chocar con la carga: N4.5 (filas de discografía con po | 🟢 cumplida | — |
| Q098 | 154 | En el móvil: la cabecera está muy junta y sin espacio; al pulsar un disco sale un color azul raro; y al ir al  | 🟢 cumplida | — |
| Q099 | 156 | Cuánto queda de 2025 (gestión asíncrona sola, sin que él vigile); comparar una por una las capturas de AllMusi | 🟢 cumplida | — |
| Q102 | 161 | Que una subida por mejora de la web no lance todo entero ni espere a la carga de datos (decenas de tareas de l | 🟢 cumplida | — |
| Q103 | 164 | No decir que la web funciona sin revisarla: contar tareas de web frente a backend; arreglar el listado de todo | 🟢 cumplida | — |
| Q104 | 168 | Dos fallos de scroll: en el detalle de un disco, al pasar a otro el nuevo no empieza arriba sino en el scroll  | 🟢 cumplida | — |
| Q106 | 175 | Queja: no se hace lo que se dice; hay decenas de tareas solo de la web que no necesitan la carga y no se están | 🟢 cumplida | — |
| Q107 | 182 | Análisis completo y a bajo nivel de cada pantalla de nuestra web frente a las webs de referencia (funciones, e | 🟢 cumplida | — |
| Q108 | 188 | Seguir en esta sesión con Sonnet y acabar las tareas de la carga y demás; las N9 (análisis UX) para la semana  | 🟢 cumplida | — |
| Q109 | 191 | N4.1: solo álbum y álbum en directo (sin EP, single ni recopilatorio); pide que se le aclare qué es N4.11 | 🟢 cumplida | — |
| Q110 | 197 | La ficha de un artista es muy pobre: añadir de forma rápida y sin tocar scrapers lo que se pueda con los datos | 🟢 cumplida | — |
| Q111 | 198 | Hacer el orden de discos del artista y destacados arriba; y decir qué botones de la web son de acción del usua | 🟢 cumplida | — |
| Q112 | 199 | Apuntar la exportación e importación de Mi música; y esperar ya solo a las tareas de la carga completa para ce | 🟢 cumplida | — |
| Q113 | 203 | Hacer sin parar y en orden N3.3, N3.4, N4.22, N4.7, N3.5, N4.26; confirmar que yearendlists se recorre por año | 🟢 cumplida | — |
| Q116 | 206 | La aplicación pierde discos (no los encuentra o los categoriza mal) y cada fase no está llevada a su límite; p | 🟢 cumplida | — |
| Q117 | 207 | Gestionar el proyecto de forma profesional y autónoma: saber el orden y la lista de tareas encadenadas, tener  | 🟢 cumplida | — |
| Q118 | 210 | Revisar una a una las 13 fases con sus mejoras y, por cada fase y etapa, usar todas las opciones (modelos de I | 🟢 cumplida | — |
| Q119 | 212 | Si el token de Discogs ya es secreto; catálogo de mejoras posibles por fase (servicios, modelos de IA entrenad | 🟢 cumplida | — |
| Q120 | 211 | Prueba de Tidal con datos reales: el disco salía como inexistente | 🟢 cumplida | — |
| Q121 | 218 | Analizar todos los registros de las capturas de datos de las cargas largas: había muchos errores en el último  | 🟢 cumplida | — |
| Q122 | 221 | Resultado de la prueba de Tidal en el móvil: funcionan todos menos 4 y 5 (búsquedas web de tidal.com); usar lo | 🟢 cumplida | — |
| Q123 | 232 | Empezar por las N9: análisis a bajo nivel y detallado, estudio del arte online y de las capturas frente a nues | 🟢 cumplida | — |
| Q124 | 233 | Pregunta si se ha hecho lo pedido: webs online, todos sus pantallazos, cada parte de la web, qué se cambia y s | 🟢 cumplida | — |
| Q125 | 234 | Rehacer la revisión de verdad (capturas del usuario, webs online, cada parte de la web, guías leídas enteras)  | 🟢 cumplida | — |
| Q126 | 235 | Pregunta si las webs online del estado del arte (Metacritic, NMT, ADM, Pitchfork, Bandcamp Daily, Musicboard,  | 🟢 cumplida | — |
| Q127 | 236 | Pregunta si estoy haciendo algo y si sé qué hacer (tras decir que seguía con las webs online sin avanzar) | 🟢 cumplida | — |
| Q128 | 241 | Implementar paso a paso y terminar la ficha de disco al 100 % primero; revisar si los descartes tienen sentido | 🟢 cumplida | — |
| Q130 | 243 | Lanzar la carga completa en la rama (lanzada con la Action semanal, modo completa); seguir con el detalle del  | 🟢 cumplida | — |
| Q131 | 245 | Hacer las ideas del artista que yo había descartado (foto y biografía, seguidores, «ocultar singles», buscador | 🟢 cumplida | — |
| Q132 | 246 | Añadir toda la información (que lo dicho esté de verdad en la web, no solo el código) y no quiere singles (se  | 🟢 cumplida | — |
| Q133 | 247 | La ficha del álbum publicada se ve horrible (estilos, fuentes, todo pequeño); no he aplicado el estado del art | 🟢 cumplida | — |
| Q134 | 250 | Revisar la página del artista abriéndola de verdad (capturas, letra, espacios) y corregir; y una forma de que  | 🟢 cumplida | — |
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
| Q150 | 287 | Ordenar el trabajo en 3 puntos (1 pendientes de listado, ficha de álbum, rendimiento, navegación y usabilidad; | 🟢 cumplida | — |
| Q152 | 293 | Hacer en paralelo: (1) lo pendiente solo de web del punto 1; (2) análisis completo del detalle de artista y su | 🟢 cumplida | — |
| Q153 | 296 | Decisiones de N9.90: sí al contacto en el User-Agent (enlace del repositorio) y sí a la API de Wikipedia; TheA | 🟢 cumplida | — |
| Q155 | 298 | Saber qué hay publicado en main de la web y si rendimiento, velocidad, usabilidad y navegación están publicado | 🟢 cumplida | — |
| Q156 | 300 | La página de artista falta datos (ejemplo: Pretenders) y verlo le causa mucho estrés: arreglarlo y no hacérsel | 🟢 cumplida | — |
| Q158 | 304 | Cerrar la web sin depender de los datos; el análisis de datos es pobre y debe dar decenas de tareas y miles de | 🟢 cumplida | — |
| Q161 | 316 | La web va peor (carga lenta, imágenes tardías, parpadeo, navegación mala); listado de álbum y artista pobres f | 🟢 cumplida | — |
| Q164 | 325 | Replantear toda la arquitectura y cada fase y pipeline a fondo (no cambios pequeños ni cosméticos): auditar to | 🟢 cumplida | — |
| Q167 | 339 | Revisar desde 0 y a fondo todo con el estado del arte actual: cómo catalogar géneros y subgéneros de un álbum  | 🟢 cumplida | — |
| Q168 | 340 | Dejar «R&B» dentro de soul-blues y vaporwave dentro de synthwave; esperar al resultado de las tareas de anális | 🟢 cumplida | — |
| Q169 | 360 | Diseño no monolítico: dividir la web (site/app.js 2.521 líneas, scraper/web.py 1.155) en módulos para poder de | 🟢 cumplida | — |
| Q171 | 368 | Saber cómo seguir en bloques con las ~600 tareas: agruparlas, ordenarlas y hacerlas en paralelo de la mejor ma | 🟢 cumplida | — |
| Q173 | 407 | Las portadas y el resto de imágenes se siguen cargando muy lento | 🟢 cumplida | — |
| Q174 | 412 | Estudio del estado del arte de UX moderna y usable, completo y por pantalla (funcional, estilos, usabilidad, n | 🟢 cumplida | — |
| Q178 | 422 | Seguir con las tareas de web a medias mientras corre la carga; saber si la carga global trae lo de la semanal  | 🟢 cumplida | — |
| Q180 | 424 | Seguir con las tareas de web; saber por qué aparecen fallos tan graves, si se ha revisado todo el código desde | 🟢 cumplida | — |
| Q183 | 427 | Saber qué se ha revisado y diseñado de verdad, y cómo lo hace la industria y las webs similares: que no sea un | 🟢 cumplida | — |
| Q188 | 433 | Revisar los registros de las cargas y los ficheros que desbordan GitHub; no tener que crear una cuenta sin sab | 🟢 cumplida | — |
| Q189 | 434 | Que las tareas tengan orden, fases y bloques claros en vez de cientos sueltas | 🟢 cumplida | — |
| Q192 | 438 | Revisar todos los documentos para saber de verdad las tareas, su estado, su validación y su orden | 🟢 cumplida | — |
| Q194 | 439 | Qué documentos se usan de verdad y por qué hay tantos | 🟢 cumplida | — |
| Q195 | 440 | Permiso para repetir la publicación del arreglo del parpadeo | 🟢 cumplida | — |
| Q200 | 446 | Revisar también todos los documentos (si sobran, su estructura y si se usan) y decir de cada fichero si está h | 🟢 cumplida | — |
| Q201 | 448 | Ver en el chat la lista de tareas y que el trabajo avance de verdad entre mensajes | 🟢 cumplida | — |
| Q202 | 450 | Hacer lo mejor con los documentos: mover o borrar los que no valgan y dejar solo los que sirvan al implementar | 🟢 cumplida | — |
| Q206 | 456 | Lanzar ayudantes en paralelo, acabar el análisis de todos los ficheros y documentos y dejar una lista de tarea | 🟢 cumplida | — |
| Q207 | 459 | Fotos con soluciones conocidas y no código propio, y portadas grandes en listados y fichas y fotos grandes de  | 🟢 cumplida | — |
| Q209 | 461 | Listas con fotos grandes como las de Rate Your Music, como otra opción además de los cuadros y la lista pequeñ | 🟢 cumplida | — |
| Q210 | 463 | Analizar las formas de ver los discos de las otras webs y dar esas opciones | 🟢 cumplida | — |
| Q212 | 465 | Mirar todas las pantallas y no solo la principal, que además cambia según los filtros | 🟢 cumplida | — |
| Q213 | 466 | Que carguen bien las imágenes en la ficha del álbum, el artista, las listas del año, el calendario y los favor | 🟢 cumplida | — |
| Q214 | 467 | Saber si están todas las tareas, su orden y cómo hacerlas, y si se ha repasado también la auditoría anterior d | 🟢 cumplida | — |
| Q219 | 478 | Que las funciones, el uso y la comodidad de nuestras pantallas frente a las mejores webs tengan su propio bloq | 🟢 cumplida | — |
| Q221 | 483 | Hacer las siete tareas de la web ya analizadas en una sola subida mientras se copian las portadas | 🟢 cumplida | — |
| Q223 | 486 | Hacer los cuatro arreglos en una sola subida (vista a mano, tema, notas con guion, medio repetido) y explicar  | 🟢 cumplida | — |
| Q226 | 492 | Borrar las 11 copias viejas; la portada publicada está mal, la cabecera ocupa media pantalla con filtro y un t | 🟢 cumplida | — |
| Q228 | 496 | Lista de tareas pendientes de uso, navegación, funciones y comparación con otras webs; no subir cambios sin va | 🟢 cumplida | — |
| Q229 | 498 | Usar herramientas de alto nivel ya existentes para analizar la web, no programas hechos a mano; no reinventar | 🟢 cumplida | — |
| Q230 | 502 | Seguir encadenando tareas solo hasta acabar lo máximo posible; sí a comparar un framework en la pantalla de li | 🟢 cumplida | — |

## Acierto de la clasificación (muestra ciega revisada)

226 casos. Acierto del subgénero principal **0.9159** (207 de 226) · F1 jerárquica **0.8792** (hP 0.8599, hR 0.8994) · cobertura 0.9912 (acierto sobre los respondidos 0.9241).

| Nivel | Precisión | Recuerdo | F1 |
|---|---:|---:|---:|
| subgenero | 0.8277 | 0.8781 | 0.8521 |
| grupo | 0.8777 | 0.9016 | 0.8895 |
| familia | 0.885 | 0.9259 | 0.905 |

| Familia | Casos | Bien | Acierto |
|---|---:|---:|---:|
| blues | 23 | 22 | 0.9565 |
| country | 39 | 36 | 0.9231 |
| folk | 28 | 23 | 0.8214 |
| hardrock | 30 | 28 | 0.9333 |
| indiepop | 41 | 36 | 0.878 |
| metal | 65 | 65 | 1.0 |
| punkgarage | 35 | 33 | 0.9429 |
| rock | 40 | 36 | 0.9 |
| synthdark | 23 | 21 | 0.913 |

## Fases de la web: ¿se pueden publicar?

Una fase se publica solo si cumplen **todos** sus requisitos (`python -m scraper.validar --fase W2`).

| Fase | Cumplen | Faltan |
|---|---|---|
| W1 | 🟢 20 de 20 | — |
| W2 | 18 de 20 | C1, J2 |
| W3 | 🟢 3 de 3 | — |
| W4 | 🟢 2 de 2 | — |
| W5 | 🟢 5 de 5 | — |
| W6 | 🟢 5 de 5 | — |
| W7 | 8 de 9 | J6 |
| W8 | 🟢 18 de 18 | — |
| W9 | 🟢 9 de 9 | — |
| W10 | 🟢 7 de 7 | — |
| W11 | 🟢 5 de 5 | — |
| W12 | 35 de 36 | X49 |
| W13 | 🟢 10 de 10 | — |
| W14 | 🟢 19 de 19 | — |
| W15 | 🟢 8 de 8 | — |
| W17 | 🟢 5 de 5 | — |
| W16 | 🟢 4 de 4 | — |
| W19 | 🟢 8 de 8 | — |
| W20 | 🟢 7 de 7 | — |
| W21 | 🟢 2 de 2 | — |
| W22 | 0 de 1 | X140 |
| W23 | 2 de 3 | X142 |
| W25 | 3 de 4 | X250 |
| W26 | 🟢 3 de 3 | — |
| W24 | 🟢 4 de 4 | — |
| W27 | 🟢 22 de 22 | — |
| W18 | 🟢 3 de 3 | — |

## Todos los requisitos

| ID | Requisito | Capa | Severidad | Fase dueña | Estado |
|---|---|---|---|---|---|
| R1 | Web de novedades de country/americana/folk y hard rock/AOR | alcance | vigila | recoger | 🟢 cumple |
| R2 | Solo discos en inglés | reglas | bloquea | clasificar | 🟢 cumple |
| R3 | "Mejor que el mercado" frente a AOTY (más discos, antes, subgénero correcto) y decirlo si  | descubrimiento | vigila | recoger | 🟢 cumple |
| R4 | Descartar EP | reglas | vigila | clasificar | 🟢 cumple |
| R41 | Solo discos: nada de titulares de noticia (estrenos de canciones, fichajes, anuncios) | reglas | vigila | clasificar | 🟡 aviso |
| R5 | Descartar reediciones / remasters | reglas | vigila | clasificar | 🟢 cumple |
| R6 | Todo 2026 (enero–diciembre) además de los 5 últimos meses | descubrimiento | vigila | recoger | 🟢 cumple |
| R7 | "Lo mejor de cada año" | web | vigila | web | 🟢 cumple |
| R8 | Taxonomía cerrada del usuario con alias | clasificacion | vigila | clasificar | 🟢 cumple |
| R9 | Familias "en foco" de agenda-conciertos (rock y metal, punk y garage, indie y pop-rock, bl | clasificacion | vigila | clasificar | 🟢 cumple |
| R10 | Etiqueta nueva → LLM una sola vez → mapeo_etiquetas.csv | clasificacion | vigila | clasificar | 🟢 cumple |
| R11 | Nunca crear subgéneros; proponerlos en el informe | clasificacion | vigila | clasificar | 🟢 cumple |
| R12 | LLM solo con el plan Pro, sin pagar API | procesos | bloquea | orquestacion | 🟢 cumple |
| R13 | Clasificación correcta | clasificacion | vigila | clasificar | 🟢 cumple |
| R14 | Verificar cada fuente propuesta | fuentes | vigila | recoger | 🟢 cumple |
| R15 | 5 fuentes extra por familia | fuentes | vigila | recoger | 🟢 cumple |
| R16 | Usar todas las fuentes posibles | fuentes | vigila | recoger | 🟢 cumple |
| R17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | fuentes | vigila | recoger | 🟢 cumple |
| R18 | Captcha o bloqueo: no saltarlo, avisar | fuentes | vigila | recoger | 🟢 cumple |
| R19 | Respetar robots.txt | fuentes | vigila | recoger | 🟢 cumple |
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
| R31 | Estática en GitHub Pages | publicacion | vigila | web | 🟢 cumple |
| R32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS,  | web | vigila | web | 🟢 cumple |
| R33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | estudio | vigila | estado_del_arte | 🟢 cumple |
| R34 | Plan corto y OK antes de programar; un commit por fase | procesos | info | orquestacion | ⚫ sin comprobación automática |
| R35 | Action semanal | procesos | vigila | orquestacion | 🟢 cumple |
| R36 | Todo automático, sin sesión ni gasto | procesos | vigila | orquestacion | 🟢 cumple |
| R37 | Persistencia, tolerancia a fallos, reanudar | procesos | vigila | orquestacion | 🟢 cumple |
| R38 | Escenarios nominales, de borde, esquina y error | procesos | vigila | orquestacion | 🟡 aviso |
| R39 | Rendimiento | web | bloquea | web | 🟢 cumple |
| R40 | Secretos fuera del chat y del código | procesos | bloquea | orquestacion | 🟢 cumple |
| M1 | El informe debe dar: discos por familia y subgénero, % con subgénero, % en Bandcamp, disco | informe | info | informe | ⚫ sin comprobación automática |
| M2 | Subgéneros "frontera" (country-blues, southern-gospel, heartland-rock; melodic-metal, powe | clasificacion | vigila | clasificar | 🟢 cumple |
| M3 | Un disco puede tener varios subgéneros | clasificacion | vigila | clasificar | 🟢 cumple |
| M4 | Fuentes concretas de prensa, listados y sellos | fuentes | vigila | recoger | 🟢 cumple |
| M5 | Preguntas y explicaciones no técnicas | procesos | vigila | orquestacion | 🔴 no cumple |
| M6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMu | fuentes | vigila | recoger | 🟢 cumple |
| M7 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify | fuentes | vigila | recoger | 🟢 cumple |
| M8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBea | fuentes | vigila | recoger | 🟢 cumple |
| M9 | Pruebas de concepto saltándose Cloudflare | fuentes | vigila | recoger | 🟢 cumple |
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
| J1 | Portadas en el 95 % de los publicados (hoy 79 %) | datos | bloquea | consolidar | 🟢 cumple |
| J2 | Primera frase de cada reseña | datos | bloquea | consolidar | 🔴 no cumple |
| J3 | Lista de canciones | datos | bloquea | consolidar | 🟢 cumple |
| J4 | Origen del artista | datos | bloquea | consolidar | 🟢 cumple |
| J5 | Popularidad | datos | bloquea | consolidar | 🟢 cumple |
| J6 | Discografía del artista | datos | bloquea | consolidar | 🟡 aviso |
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
| P6 | Webs que bloquean (AOTY, RYM, AllMusic) | procesos | vigila | orquestacion | 🟢 cumple |
| L1 | Web en español e inglés, con selector ES / EN en la cabecera | web | bloquea | web | 🟢 cumple |
| L2 | Idioma inicial el del móvil; se recuerda la elección; enlace con ?lang=en | web | bloquea | web | 🟢 cumple |
| L3 | Textos en archivos por idioma (site/i18n/es.json, en.json) | web | bloquea | web | 🟢 cumple |
| L4 | Familias y grupos con nombre en los dos idiomas; fechas y números según el idioma | web | bloquea | web | 🟢 cumple |
| L5 | Todos los textos existen en los dos idiomas y no queda texto sin traducir | web | bloquea | web | 🟢 cumple |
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
| X2 | El contenido empieza pronto: a ≤ 30 % del alto de pantalla (el primer disco a ≤ 45 %); enc | web | bloquea | web | 🟢 cumple |
| X3 | Ninguna sección dentro de un desplegable: Lo mejor, Próximos y Mi música se abren desde la | web | bloquea | web | 🟢 cumple |
| X4 | Artista y disco son páginas: barra superior con «←» y título, sin controles de lista | web | bloquea | web | 🟢 cumple |
| X5 | Filtros ordenados por uso (empiezan por Ordenar) y meses plegados | web | bloquea | web | 🟢 cumple |
| X6 | «Atrás» vuelve a la pantalla anterior paso a paso (sección → artista → disco) | web | bloquea | web | 🟢 cumple |
| X7 | Objetivos táctiles de la barra y la cabecera de al menos 44 × 44 px | web | bloquea | web | 🟢 cumple |
| X8 | Cada sección y página con dirección y título propios | web | bloquea | web | 🟢 cumple |
| X9 | Tareas típicas en ≤ 3 toques (6 tareas automatizadas) | web | bloquea | web | 🟢 cumple |
| R42 | Los discos conocidos primero (dentro de cada semana, por fama real: oyentes, seguidores, c | web | bloquea | web | 🟢 cumple |
| R43 | Ningún disco conocido perdido (≥ 95 % de los discos con artículo en las listas de Wikipedi | descubrimiento | vigila | recoger | 🟢 cumple |
| R44 | Los discos que el usuario dijo que faltaban están en la web o tienen su causa apuntada (da | descubrimiento | vigila | recoger | 🟡 aviso |
| R45 | Los discos conocidos tienen sus críticas (≥ 3 reseñas en el 90 % de los que tienen nota de | datos | vigila | consolidar | 🟢 cumple |
| R46 | Decisiones de géneros y subgéneros explicadas (de dónde sale cada familia y cada regla) en | datos | info | consolidar | ⚫ sin comprobación automática |
| R47 | Cómo se completan los datos de los discos nuevos, de los que ya estaban y de años pasados, | procesos | info | orquestacion | ⚫ sin comprobación automática |
| P10 | Lo largo (recogidas, reclasificación, releer fuentes) se hace en GitHub y no en la sesión: | procesos | vigila | orquestacion | 🟢 cumple |
| P11 | Saber en todo momento, sin preguntar a la sesión, qué % está hecho, qué está en marcha, qu | procesos | vigila | orquestacion | 🟢 cumple |
| R48 | Géneros pensados para discos nuevos, no copiados de la agenda de conciertos: cada subgéner | datos | vigila | consolidar | 🟢 cumple |
| P12 | Los ficheros de datos no se acercan al límite de GitHub: aviso al 85 % de 100 MiB y fallo  | procesos | vigila | orquestacion | 🟢 cumple |
| D6 | Ninguna etiqueta sola sostiene más del 3 % de los discos sin que se avise, y como mucho el | datos | vigila | consolidar | 🟢 cumple |
| P43 | Ningún fichero de la web se acerca a su tope de tamaño sin avisar: aviso al 70 % y fallo a | procesos | vigila | orquestacion | 🟡 aviso |
| P40 | El sitio publicado (site/) no se acerca al límite de 1 GB de GitHub Pages: aviso al 85 %,  | procesos | vigila | orquestacion | 🟡 aviso |
| P42 | Las portadas salen de copias propias y no de otra web: al menos el 98 % | datos | vigila | consolidar | 🟡 aviso |
| P41 | Cada disco tiene un identificador propio: los discos y las páginas de disco coinciden (18. | datos | vigila | consolidar | 🟢 cumple |
| P13 | Las cachés de páginas y lecturas no están en git (127.000 ficheros): viajan en la caché de | procesos | vigila | orquestacion | 🟢 cumple |
| P14 | El estado de la carga es verdadero: una parada por tiempo queda como «parcial» (código 75, | procesos | vigila | orquestacion | 🟢 cumple |
| P8 | Los discos de cada semana entran solos y a tiempo (la última recogida tiene ≤ 8 días) | procesos | vigila | orquestacion | 🟢 cumple |
| P9 | Todas las peticiones del chat apuntadas con sus requisitos; su estado se calcula solo | procesos | vigila | orquestacion | 🟢 cumple |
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
| N1 | La carga de datos y el desarrollo de la web no se pisan: los datos generados van a su prop | proceso | vigila | orquestacion | 🟢 cumple |
| N2 | La auditoría de mensajes revisa, petición por petición de la web, que la prueba mide lo pe | proceso | vigila | orquestacion | 🟢 cumple |
| N3 | Velocidad medida de los listados y de la navegación entre ellos; portadas que faltan copia | web | vigila | web | 🟡 aviso |
| N4 | Discografía del artista con tipo, orden y «ocultar singles»; puesto del año en la ficha; p | web | vigila | web | 🟢 cumple |
| N5 | Página de géneros con descripción y número de discos; «Under the radar» (RYM, AOTY; Q090–Q | web | vigila | web | 🟢 cumple |
| N6 | «Elige tu servicio» de escucha: el botón principal lleva al servicio preferido (Q085) | web | vigila | web | 🟢 cumple |
| N7 | Proceso sano: pruebas estables en GitHub y nada se sube con pruebas rotas; cada mensaje de | proceso | vigila | orquestacion | 🟢 cumple |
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
| X49 | «Lo mejor» del año está ponderado por número de reseñas: un disco con 1 reseña solo va por | web | bloquea | web | 🔴 no cumple |
| X50 | El porcentaje de discos con enlace directo (no solo búsqueda) en Tidal, Spotify y Apple Mu | datos | vigila | consolidar | 🟢 cumple |
| X51 | Al tocar un disco no sale el destello azul del navegador y la ficha no muestra un aro azul | web | bloquea | web | 🟢 cumple |
| X52 | La cabecera tiene aire entre sus filas (logo y buscador, familias, filtros de fecha y filt | web | bloquea | web | 🟢 cumple |
| X53 | En la ficha, pasar al disco anterior o siguiente tarda menos de 0,6 s hasta ver el nuevo d | web | bloquea | web | 🟢 cumple |
| X54 | En un móvil lento (CPU 4× más lenta) cambiar de familia, de sección o de fechas repinta el | web | bloquea | web | 🟢 cumple |
| X55 | Con una conexión 4G (1,6 Mbit/s, 150 ms) abrir la ficha de un disco enseña título y portad | web | bloquea | web | 🟢 cumple |
| X56 | Al apoyar el dedo (o pasar el ratón) sobre un disco ya se piden su detalle y su portada gr | web | bloquea | web | 🟢 cumple |
| X37 | En «Lo mejor» el filtro de género reduce la lista (todas las filas son de ese género) y se | web | bloquea | web | 🟢 cumple |
| X57 | Con una semana elegida hay flechas para ir a la semana anterior y a la siguiente (la sigui | web | bloquea | web | 🟢 cumple |
| X58 | Los títulos de las tarjetas y del ranking se leen enteros hasta en 2 líneas (no se cortan  | web | vigila | web | 🟢 cumple |
| X63 | Ningún control visible mide menos de 24 px (WCAG 2.5.8; los enlaces dentro de un texto est | web | vigila | web | 🟢 cumple |
| X59 | En móvil las pestañas de familia avisan con un degradado de que hay más, «Géneros» se alca | web | vigila | web | 🟢 cumple |
| X60 | Al buscar no hay fechas rápidas (se busca en todos los años) y una búsqueda sin resultados | web | vigila | web | 🟢 cumple |
| X61 | Mi música vacío tiene un botón «Ver novedades» dentro del contenido que lleva a Novedades | web | vigila | web | 🟢 cumple |
| X62 | La ficha de un disco sin reseñas muestra la sección compacta (no un título grande), deja 1 | web | vigila | web | 🟢 cumple |
| X64 | En Filtros las fechas están en una sola sección (un título de fechas con «Año y mes» dentr | web | vigila | web | 🟢 cumple |
| X65 | El número de cada día del calendario va sobre fondo opaco con contraste ≥ 4,5 : 1 en claro | web | vigila | web | 🟢 cumple |
| X66 | Géneros tiene saltos a cada familia y la barra inferior no marca ningún destino mientras s | web | vigila | web | 🟢 cumple |
| X67 | La ficha del artista no repite el mismo disco en dos estadísticas ni repite etiquetas | web | vigila | web | 🟢 cumple |
| X68 | La ficha del disco tiene un bloque de datos etiqueta→valor (tipo, fecha, sello y, si hay c | web | vigila | web | 🟢 cumple |
| X69 | Los botones de escuchar y comprar de la ficha miden al menos 44 px de alto y llevan un mon | web | vigila | web | 🟢 cumple |
| X70 | La ficha del disco tiene un enlace «Avisar de un error» que abre una incidencia de GitHub  | web | vigila | web | 🟢 cumple |
| X71 | Cada reseña con fecha muestra la antigüedad relativa («hace N d») junto a la fecha complet | web | vigila | web | 🟢 cumple |
| X72 | En la lista de canciones de la ficha se marca como «Más escuchada» solo la canción con más | web | vigila | web | 🟢 cumple |
| X73 | La página del artista muestra sus artistas parecidos (solo los que también están en la web | web | vigila | web | 🟢 cumple |
| X74 | Las reseñas que AnyDecentMusic marca como «Print edition only» llevan la etiqueta «solo ed | web | vigila | web | 🟢 cumple |
| X75 | En las listas de la ficha («Parecidos», «Más de este artista») la fecha de cada fila ocupa | web | vigila | web | 🟢 cumple |
| X76 | El filtro de tipo de la discografía del artista enseña cuántos discos hay de cada tipo | web | vigila | web | 🟢 cumple |
| X77 | La página del artista tiene el botón «Compartir» y el enlace «Avisar de un error» (inciden | web | vigila | web | 🟢 cumple |
| X78 | Los botones y enlaces de la página del artista miden al menos 24 × 24 px (WCAG 2.5.8) | web | vigila | web | 🟢 cumple |
| X79 | La tabla de lanzamientos en móvil no tiene filas altísimas: cada celda cabe en una línea ( | web | vigila | web | 🟢 cumple |
| X80 | La cabecera del artista muestra cuántos seguidores tiene en Deezer cuando hay dato | web | vigila | web | 🟢 cumple |
| X81 | La página del artista tiene un botón que carga el reproductor de Deezer con sus canciones  | web | vigila | web | 🟢 cumple |
| X82 | Si el artista tiene más de 12 discos, la discografía tiene un buscador por título que filt | web | vigila | web | 🟢 cumple |
| X84 | La cabecera del artista muestra su foto de Deezer, con texto alternativo y enlace a su pág | web | vigila | web | 🟢 cumple |
| X85 | La ficha del disco usa letra legible en móvil (datos 16 px, botones 15 px, reseñas 15 px,  | web | vigila | web | 🟢 cumple |
| X86 | La página del artista no tiene texto por debajo de 13 px, no repite el nombre del artista  | web | vigila | web | 🟢 cumple |
| X87 | Al recargar una dirección de ficha o de artista no se ve primero el listado inicial: se ve | web | vigila | web | 🟢 cumple |
| X88 | Ningún texto visible baja de 13 px en las tarjetas, la lista, la tabla, Lo mejor, Próximos | web | vigila | web | 🟢 cumple |
| X89 | En la tabla y en la ficha ningún botón ni selector mide menos de 24 px de alto y los enlac | web | vigila | web | 🟢 cumple |
| X90 | Las tarjetas marcan los discos destacados, la línea de género no se corta con puntos suspe | web | vigila | web | 🟢 cumple |
| X91 | El listado se puede ordenar por «Más escuchados» (de más a menos fama) y por artista de la | web | vigila | web | 🟢 cumple |
| X92 | En la tabla ordenada por fecha lo ya publicado va primero y lo anunciado va después | web | vigila | web | 🟢 cumple |
| X93 | «Destacados» es un botón a la vista junto a los periodos y las etiquetas de periodo son ig | web | vigila | web | 🟢 cumple |
| X94 | En móvil la tabla enseña entero el título del disco, sin desplazarse a los lados | web | vigila | web | 🟢 cumple |
| X95 | Si no llegan los datos, la web dice qué pasa sin números técnicos y ofrece «Reintentar», q | web | vigila | web | 🟢 cumple |
| X96 | En la ficha «Escuchar» y «Comprar» van antes de «Qué dice la crítica» y a menos de dos pan | web | vigila | web | 🟢 cumple |
| X97 | La antigüedad de las reseñas dice «hace 1 mes», «hace 2 meses», «hace 1 año», sin errores  | web | vigila | web | 🟢 cumple |
| X98 | Con más de 6 listas de fin de año la ficha enseña 5 y un botón «Ver las N listas» muestra  | web | vigila | web | 🟢 cumple |
| X99 | Los títulos de sección de la ficha tienen el mismo nivel, hay separación antes de la críti | web | vigila | web | 🟢 cumple |
| X100 | La portada no salta al llegar los datos: el desplazamiento de diseño (CLS) de la carga es  | web | vigila | web | 🟢 cumple |
| X101 | Abrir una ficha no descarga el año entero antes de pintarla: el archivo del año se pide de | web | vigila | web | 🟢 cumple |
| X102 | La carga de la portada respeta el presupuesto de data/presupuesto_rendimiento.yaml (peso y | web | vigila | web | 🟢 cumple |
| X103 | Con conexión lenta (3G o ahorro de datos) abrir una ficha no descarga el año entero y la f | web | vigila | web | 🟢 cumple |
| X104 | El puesto del año de la ficha viene en el detalle del disco, coincide con el calculado con | web | vigila | web | 🟢 cumple |
| X120 | En escritorio (1280 px) los 4 destinos están en la misma fila que la marca y el buscador ( | web | vigila | web | 🟢 cumple |
| X121 | Teclado (APG): Escape cierra la ficha y la leyenda y el foco vuelve al elemento que las ab | web | vigila | web | 🟢 cumple |
| X122 | Filtro «Reseñado por» en Filtros: el índice lleva el medio de cada reseña (solo medios con | web | vigila | web | 🟢 cumple |
| X123 | A1 y A16: el foco no cae en el cuerpo al filtrar la discografía (vuelve al chip o al selec | web | vigila | web | 🟢 cumple |
| X124 | A2 y A3: los chips de tipo llevan aria-pressed, una búsqueda sin resultados en la discogra | web | vigila | web | 🟢 cumple |
| X125 | A4, A7 y A8: la página del artista tiene un solo h1 con el nombre (la marca y la barra dej | web | vigila | web | 🟢 cumple |
| X126 | A5 y A6: sin controles táctiles menores de 24 px, selectores de 36 px o más, filas de disc | web | vigila | web | 🟢 cumple |
| X127 | A9, A10 y A12: foto y fans por cada artista con el mismo nombre, enlaces externos (MusicBr | web | vigila | web | 🟢 cumple |
| X128 | A11: tipo, orden y búsqueda de la discografía van en la dirección (dtipo, dorden, dq), sin | web | vigila | web | 🟢 cumple |
| X129 | A13 y A14: en escritorio el contenido del artista mide 1040 px como mucho con la cabecera  | web | vigila | web | 🟢 cumple |
| X130 | A15: contraste real (axe-core, color-contrast) sin fallos en la página del artista, con y  | web | vigila | web | 🟢 cumple |
| X131 | F1: la previa de index.html (y su precarga) solo lleva direcciones de imagen válidas (nada | web | vigila | web | 🟢 cumple |
| X132 | F2: tests/e2e/fluidez.cjs mide por fotograma destellos A→B→A, imágenes recreadas, saltos d | web | vigila | web | 🟢 cumple |
| X133 | F3: inicio.json se precarga en <head> y no espera a las portadas; las portadas de la previ | web | vigila | web | 🟢 cumple |
| X134 | F4: abrir y cerrar una ficha, o ir a un artista y volver con «Atrás», conserva las mismas  | web | vigila | web | 🟢 cumple |
| X135 | F5: la portada de la ficha usa la misma dirección que ya se ve en el listado (sin otra pet | web | vigila | web | 🟢 cumple |
| X136 | F6: las portadas fuera de la pantalla no llevan «src» (las pide un cargador con Intersecti | web | vigila | web | 🟢 cumple |
| X137 | F7 y F8: el cambio de pantalla es un fundido (View Transitions) si el navegador lo soporta | web | vigila | web | 🟢 cumple |
| X138 | N9.24: el borde de los campos de texto, fechas y selectores se distingue del fondo con al  | web | vigila | web | 🟢 cumple |
| X139 | N9.88: abrir directamente la página de un artista en escritorio no mueve la maqueta (CLS ≤ | web | vigila | web | 🟢 cumple |
| X140 | N9.95 (B1 y B2): abrir directamente ?artista= pide solo base.json y el fichero del artista | web | vigila | web | 🔴 no cumple |
| X141 | N9.96: abrir ?artista= no baja las portadas de la previa de index.html (viven en un templa | web | vigila | web | 🟢 cumple |
| X142 | N9.97: sitemap.xml lista todas las páginas estáticas a/<clave>.html de artista (y robots.t | web | vigila | web | 🔴 no cumple |
| X143 | N9.98: con filtros activos el botón de filtros dice «Filtros · N» (N = filtros activos) y  | web | vigila | web | 🟢 cumple |
| X250 | N9.99: la cabecera del artista dice el tipo de año (grupo: formado; persona: nacimiento),  | web | vigila | web | 🔴 no cumple |
| X251 | N9.99: la discografía lleva una línea de tiempo de lanzamientos por año (una barra por año | web | vigila | web | 🟢 cumple |
| X252 | N9.99: estados claros de la página del artista: sin origen ni año (lo dice), sin ficha en  | web | vigila | web | 🟢 cumple |
| X253 | N9.99: los discos de la discografía que no tenemos enlazan a su ficha de MusicBrainz (rele | web | vigila | web | 🟢 cumple |
| X270 | N9.102-4.3 (W3): al pasar de la lista a un artista o a otra sección y volver (con «Atrás»  | web | vigila | web | 🟢 cumple |
| X271 | N9.102-4.2 (W2): las portadas solo salen de una lista cerrada de hosts (data/presupuesto_r | web | vigila | web | 🟢 cumple |
| X272 | N9.102-4.1 (W1): el presupuesto de rendimiento (primera pantalla, elementos del documento  | web | vigila | web | 🟢 cumple |
| X150 | N9.101: la vista de lista añade a cada tarjeta el sello, el país y la frase de la mejor re | web | vigila | web | 🟢 cumple |
| X151 | N9.101: la tabla tiene las columnas Reseñas y País (ordenables; reseñas de mayor a menor p | web | vigila | web | 🟢 cumple |
| X152 | N9.102: «Ordenar» está a la vista sobre los resultados (≥ 24 px), sincronizado con el del  | web | vigila | web | 🟢 cumple |
| X153 | N9.103: la ficha muestra la insignia «Destacado», el atajo a «N listas», la frase de la me | web | vigila | web | 🟢 cumple |
| X160 | N9.102-4.9: la primera pantalla baja un inicio.json de ≤ 150 KB comprimidos (las últimas s | web | vigila | web | 🔴 no cumple |
| X161 | N9.102-4.5: abrir una ficha pide un solo fichero data/d/<id>.json (≤ 6 KB comprimidos) con | web | vigila | web | 🟢 cumple |
| X162 | N9.103-5.1: la página del artista enseña lo que ya recoge el código (final de la trayector | web | vigila | web | 🟢 cumple |
| X163 | N9.103-6.5: el índice de discos no lleva portada_alt (el respaldo de la portada va en data | web | vigila | web | 🟢 cumple |
| P15 | Cada fuente activa aporta algo propio (discos que ninguna otra tiene) y su lectura llega a | fuentes | vigila | recoger | 🔴 no cumple |
| R49 | Ningún disco repetido (mismo artista y título, o mismo disco de MusicBrainz) ni pares de t | datos | vigila | consolidar | 🟡 aviso |
| R50 | Cobertura del universo de MusicBrainz de nuestros géneros (en la web o descartado con moti | descubrimiento | vigila | recoger | 🟢 cumple |
| R51 | Ningún disco publicado procede solo de una web que prohíbe su lectura (regla del usuario s | fuentes | bloquea | recoger | 🟢 cumple |
| R52 | Toda fuente apagada deja escrito el motivo | fuentes | vigila | recoger | 🟢 cumple |
| R53 | Los discos están clasificados con la versión actual de las reglas y la caché sirve el míni | procesos | vigila | orquestacion | 🟡 aviso |
| R54 | La muestra ciega de clasificación cubre cada subgénero con al menos 6 filas y tiene al men | clasificacion | vigila | clasificar | 🟢 cumple |
| R55 | Precisión y recuerdo por subgénero y familia con su intervalo, medidos solo sobre las fila | clasificacion | vigila | clasificar | 🟡 aviso |
| R57 | Acierto del subgénero principal y F1 jerárquica (subgénero, grupo, familia) frente a la mu | clasificacion | vigila | clasificar | 🟢 cumple |
| R56 | Cada uno de los 9 alias dudosos tiene su revisión (10 discos) y acierta al menos el 70 % d | clasificacion | vigila | clasificar | 🟡 aviso |
| P16 | Cada requisito que se mide con una prueba en navegador (web:NOMBRE) tiene esa prueba escri | procesos | vigila | orquestacion | 🟢 cumple |
| P17 | Cada fuente activa tiene sus términos de uso revisados con fecha (data/terminos.yaml) y lo | fuentes | vigila | recoger | 🟢 cumple |
| X280 | D1: el primer elemento enfocable es «Saltar al contenido», solo se ve al enfocarlo y lleva | web | vigila | web | 🟢 cumple |
| X281 | D4: cada pantalla tiene su título de pestaña (también con la ficha abierta) y al cambiar d | web | vigila | web | 🟢 cumple |
| X282 | D5: al escribir en el buscador se anuncia «N sugerencias» en la zona de avisos #vivo (un s | web | vigila | web | 🟢 cumple |
| X283 | D7 y D11: títulos, artistas y citas llevan lang=en en la web en español; el medio de una r | web | vigila | web | 🟢 cumple |
| X284 | D13: el pie dice que no hay cookies ni seguimiento y que los datos se guardan solo en este | web | vigila | web | 🟢 cumple |
| X285 | D15: los estados vacíos explican qué pasa y ofrecen una acción concreta | web | vigila | web | 🟢 cumple |
| X286 | Bajar por la lista no descarga el año entero (722 KB) por detrás: no compite con las porta | web | vigila | web | 🟢 cumple |
| X287 | «Lo mejor» de un año se abre con su fichero de 100 discos, sin el año entero, y el orden e | web | vigila | web | 🟢 cumple |
| X288 | Buscar encuentra los discos de todos los años, también los de hace más de cinco meses; un  | web | vigila | web | 🟢 cumple |
| X289 | Buscar pide solo el trozo del índice que hace falta, no los años enteros, y encuentra lo m | web | vigila | web | 🟢 cumple |
| X290 | Cambiar de pantalla o buscar no arrastra filtros de la anterior ni deja texto en el buscad | web | vigila | web | 🟢 cumple |
| X291 | Mi música enseña todo lo guardado, también lo que ya no está en el catálogo | web | vigila | web | 🟢 cumple |
| X292 | Los fallos de red y los discos que no existen se dicen, con «Reintentar» | web | vigila | web | 🟢 cumple |
| X293 | «Mejor valorados» pondera por número de reseñas; los meses se restan bien a fin de mes; no | web | vigila | web | 🟢 cumple |
| X294 | La pantalla de géneros cuenta todos los discos sin bajarlos | web | vigila | web | 🟢 cumple |
| X295 | Un género en todas las fechas, o en un año y ordenado por nota, enseña todos sus discos y  | web | vigila | web | 🟢 cumple |
| X296 | Mi música pide solo lo de los artistas guardados | web | vigila | web | 🟢 cumple |
| X297 | Al bajar por la portada o por una lista solo se añaden discos; lo que ya se ve no se quita | web | vigila | web | 🟢 cumple |
| X298 | La página de un artista se abre al tocarlo, sin esperar a que lleguen sus datos | web | vigila | web | 🟢 cumple |
| X299 | Al recargar la portada se ve ya la pantalla entera (destinos, familias, fechas y tarjetas) | web | vigila | web | 🟢 cumple |
| X300 | La portada de una ficha no se quita ni se vuelve a pintar cuando llega el detalle | web | vigila | web | 🟢 cumple |
| X301 | El hueco de una portada propia tiene el color de la foto mientras llega | web | vigila | web | 🟢 cumple |
| X302 | Los géneros de la ficha del artista filtran también en el móvil | web | vigila | web | 🟢 cumple |
| X303 | Al llegar la ficha del artista ningún disco cambia de sitio ni de formato (salto 0,010 o m | web | vigila | web | 🟢 cumple |
| X304 | La discografía se abre en «Álbumes», con «Otros» y sin avisos falsos; nadie sale vacío | web | vigila | web | 🟢 cumple |
| X305 | Si falla una descarga se avisa y se puede reintentar; lo demás se sigue pidiendo | web | vigila | web | 🟢 cumple |
| X306 | «Hoy» es el día del móvil aunque los datos sean de hace días | web | vigila | web | 🟢 cumple |
| X307 | Un artista escrito con guion normal o tipográfico es uno solo | web | vigila | web | 🟢 cumple |
| X308 | La ficha enseña los créditos del disco cuando los hay | web | vigila | web | 🟢 cumple |
| X309 | La web termina de arrancar aunque su último fichero de código llegue después de los datos | web | vigila | web | 🟢 cumple |
| X310 | Se puede elegir tema claro, oscuro o el del móvil; se recuerda, no hay destello al recarga | web | vigila | web | 🟢 cumple |
| X311 | Las notas en porcentaje, letra o dobles salen como número en la ficha del disco | web | vigila | web | 🟢 cumple |
| X312 | El buscador sugiere artistas, discos, canciones y sellos, lo más conocido primero, y encue | web | vigila | web | 🟢 cumple |
| X313 | Hay un índice de sellos con buscador y orden, cada sello sale una vez y al abrirlo se pide | web | vigila | web | 🟢 cumple |
