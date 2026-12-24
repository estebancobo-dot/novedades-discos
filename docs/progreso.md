# Dónde estamos (24-dic-2026)

**Qué sigue:** `python -m scraper.tareas --siguiente`. Enseña la tarea, qué documento leer antes y cómo se comprueba. La lista entera, en orden, está en `docs/tareas.md`.

**Cierre de esta fase (mensaje 528).** Orden: (1) rediseño aceptado por el usuario: N9.629 a N9.634 (y N9.611 a N9.618); (2) web que falta: N9.615, N9.619 (sello con identificador) y después N9.617, N9.503 y N9.596;
(3) datos, con **una sola carga al final y avisando antes**: N9.620, N9.603, N9.572, N0.27; (4) orden del código: N9.625, N9.623; (5) cierre: N9.621, N9.622, N9.626. Fuera de la fase: N9.101, N9.324 y N9.624 (base de datos y más años, «más adelante»),
N9.562 (cuando el usuario dé la web por terminada) y las seis decisiones suyas. La fase siguiente revisa **todo** uno a uno, sin muestras al azar.

**Mensaje 524 (23-dic):** no había modelo escrito. Ahora `data/modelo.yaml` define entidades, campos, relaciones y 13 casos de uso con su prueba: **se mira y se cambia antes de tocar una pantalla o un dato** (N9.618).
**Rediseño (mensajes 517 a 531):** el primero (23-dic, 17:49 UTC) **no lo aceptó el usuario** (mensaje 530: «casi igual que antes»; 531: faltaba comparar cada pantalla). El segundo sale de una comparativa medida (N9.634, `docs/web.md`): disco grande y filas que se deslizan, cuatro estilos a la vista (N9.630), sellos con portadas (N9.631), fecha y aviso de versión (N9.632) y fotos antes que datos (N9.633). **N9.629 a N9.634 siguen abiertas hasta que el usuario diga que lo acepta**, y la carga de datos, parada.
Publicadas y comprobadas en vivo el 23-dic: fotos enteras y las dos flechas de volver iguales (N9.612, N9.616).
**Noche del 23 al 24-dic (mensaje 542: seguir solo hasta la mañana):** revisión línea a línea de la web (N9.635), una sola reserva de fotos para todas las pantallas (`02-portadas.js`), y el rediseño por página: género, sello, artista y ficha con la misma cabecera
(foto, nombre y datos), lo mejor de cada uno primero, semana y mes con flechas, buscador con artistas y sellos, y cada estilo coloca los discos a su manera. Prueba nueva `tests/e2e/huecos.cjs`: baja por las 18 pantallas a tres velocidades, en cada subida y en la web publicada.
Listas largas (24-dic): `enTrozos`/`medirTrozos` en `02-portadas.js` las escriben en trozos que el navegador no dibuja si están lejos; `huecos.cjs --solo larga` lo mide con 1.500 discos. Comparación con Preact, Svelte y TanStack en `docs/web.md`: no compensa cambiar.
Trampa: las capturas de `aspecto` se renuevan sin nada más corriendo en la máquina; una renovada con carga salió con un punto de diferencia y habría fallado en GitHub.

**Hecho hoy:** repaso de todos los ficheros de código, configuración, procesos, documentos y pruebas (`data/revision_ficheros.yaml`); de 664 tareas abiertas a 45, cada una decidida con su motivo
(`data/tareas_cerradas.yaml`); documentos rehechos.

**En la web:** publicado el 22-dic el arreglo del parpadeo al recargar y del salto de la portada de la ficha. **Las fotos no están arregladas en todas las pantallas**: es el bloque 1.
Publicado y comprobado después, el 22-dic: carga de fotos del navegador, años por meses, enlaces directos sin el índice entero, prueba por pantalla, cuatro formas de ver (N9.555),
fotos en Géneros, parecidos, buscador y listas de 2025 y 2026 (N9.556 y N9.557). Publicado también: la web preparada para las portadas por año, ficha al instante y Mi música desde el móvil (N9.526, N9.532, N9.115).
**No subir nada a `portadas-2025` ni `portadas-2026` mientras copian**: su guardado final fallaría.
Publicadas y comprobadas el 22-dic en la web real (7 tareas): N9.533, N9.118, N9.530, N9.508, N9.529, N9.100 y N9.534. Trampa: lo que llame la primera pintada no puede vivir en `09-novedades-artistas.js`, que a veces llega después de los datos (X309).
**Publicado el 22-dic a las 18:08 UTC y comprobado desde la sesión** (74 pruebas de pantalla en verde): el freno de discos perdidos (N9.106-B4), cargas que no se quedan a medias (N9.81-C-T-A7, N9.452), 13 grabaciones de radio (N9.540) y 127
reediciones o titulares mal leídos fuera (N9.571), series que llenan un día (N9.498), artistas seguidos (N9.570), accesibilidad en cada subida (N9.521, N9.553, N9.545), semanas y meses sin bajar el año (N9.573) y sin `data/fichas` (N9.506).
**En `main` desde la tarde del 22-dic, se ve tras la próxima carga**: revistas bien leídas y repetidos (N9.574), Deezer por el enlace exacto (N9.103-2.9), la API de WordPress (N9.402), una carga
que falla no pierde lo leído (N9.403), foto de artista directa de Deezer (N9.531), y lo que se llama «metal», «blues» o «country» no acaba en otra familia (N9.422).
**Noche del 22-dic:** `artistas.py` partido en seis (N9.559); la web que se rehace sola ya no se guarda en `datos` (N9.81-D-D.3.2: hace falta `python -m scraper.web` tras `ramas superponer`); portadas de reseña para discos que ya
tienen género (N9.576); fotos retiradas por Deezer (N9.577); combinaciones de filtros al azar contra los datos (N9.578). Las pruebas de pantalla aceptan `DIA=2027-01-01` (así salió N9.579); la ficha en tableta, N9.580. Discogs (descargas) y, desde las 23:03, la API de Deezer responden 403 a GitHub: no insistir ni buscar otra vía.
**Mañana del 23-dic:** la carga 51190964212 terminó y está publicada (17.820 discos). La puesta al día corta (`modo=recalcular`, 51250366509) reparó 3.077 discos (N9.586).
También el 23-dic: frases de reseña de Glide, Line of Best Fit, Louder Than War y Blues Blast (N9.588), críticas ajenas fuera (N9.594), discografía y biografía de los artistas más escuchados primero
(N9.538; se ve tras otra carga de artistas) y reseñas con el nombre corto del artista (N9.81-F2-17). Al acabar la relectura: `modo=recalcular` con el código nuevo y mirar `docs/validacion.md`.
Fuera del catálogo desde el 23-dic: EP que su propia reseña llama así (14) y recopilatorios, maquetas y bandas sonoras que MusicBrainz no conoce (37, `titulo_recopilatorio`); y 25 discos que salían dos veces, unidos (`consolidar._misma_salida`).
**Tarde del 23-dic (mensaje 515: seguir solo; el usuario no mira el móvil):** borradas 15.362 fotos sin uso de `datos` y comprobado en vivo; acceso a idioma y tema desde Filtros (N9.605); comparación con lo que existe hoy, terminada (N9.600); `validar.py`, `enriquecer.py` y `recoger.py` partidos por temas (`scraper/validar/`, `servicios/` y `recogida/`, N9.599; en las pruebas de validar se cambia una función con `en_validar`). Copias de revista a 600 px: 251 de 479; las demás, cuando Bandcamp y Americana Highways dejen (contestan 403: se para, no se insiste). Discos de «Various Artists» con género prestado y «Suno AI», fuera en el próximo recálculo (N9.609).
**Mensaje 506 (23-dic)**: el usuario vio en su móvil recarga con parpadeo, portadas borrosas, huecos, un recuadro y discos del artista mezclados. Las pruebas no lo miraban: ahora sí (`recarga.spec.cjs`, N9.595; huecos N9.111; portadas que faltan o son pequeñas N9.596).
**Publicada el 23-dic a las 10:24 UTC**: cabecera en dos filas (N9.597), disco y artista iguales con accesos directos (N9.598), recarga y fotos (N9.595), y los datos releídos: 18.394 discos y 16.809 reseñas (N9.584). Comprobada en la web real.
**Publicada el 23-dic a las 07:36 UTC** con permiso del usuario (`aceptar_menos`, una vez). Desde el mensaje 505 un año futuro que baja solo avisa; los años ya llegados siguen parando la publicación.
Un «1 de enero» de MusicBrainz suele significar «este año» (N9.593): no fiarse de esa fecha.
Trampa: la carga instala las librerías después de traer el código de `main`; antes usaba la lista vieja de `datos` y se caía con una librería nueva.
Decidido y medido: los datos siguen en ficheros por pantalla (N9.507, `docs/arquitectura.md`). Las dos cuentas de peticiones cumplidas ya son una (N9.103-7.10).
Trampa: en GitHub, `playwright install --with-deps` se cuelga si el servidor de Ubuntu va lento; por eso existe `scripts/instalar_chromium.sh`.
Mensaje 498: no reinventar, mirar primero lo que ya existe. Mensajes 501 y 502: comparados Svelte, Preact, Pagefind y MiniSearch con lo propio (tablas en `docs/web.md`): se queda lo propio; seguir solo encadenando tareas. Antes de subir algo de la web, pasar la puerta en local (`validar --puerta`): el 22-dic paró una publicación por un texto sin usar. Al mover algo de sitio, buscar en `tests/e2e/web.mjs` quien lo mire: la página de artista salió roja por eso. Caducidad de los datos de artista repartida (ninguna semana pasa del 15 %). La base de datos (N9.101), más adelante por decisión del usuario (mensaje 489). ReGen, apagada: su robots.txt no permite leer las reseñas.
Limpieza del catálogo (22-dic), sin otra carga: `consolidar.publicables` deja fuera grabaciones de radio (N9.540), reediciones y titulares sin confirmar (N9.571), lo que solo se sostiene por etiquetas equivocadas (N9.422, `data/correcciones_etiquetas.yaml`) y títulos en otro alfabeto (N9.107), y añade críticas y notas ya leídas (`resenas.completar_resenas`). De 18.349 a 17.711 discos; 6 de los que salen tenían crítica (Kali Malone, clipping., Kettama…), todos de ruido, baile o clásica.
**Aviso de seguridad (22-dic, N9.575):** la clave de Discogs se puede leer en el historial público de `datos` (hasta el 13-dic iba en la dirección de cada página guardada). Ya va en la cabecera;
falta que el usuario genere otra. No reescribir el historial sin permiso.
**Solo los años del catálogo** (22-dic, mensaje 479): no trabajar en 2019 a 2024.
Móvil del usuario: Google Pixel 9a con Chrome o Brave, 5G o WiFi. Es la medida principal.

**Datos:** publicada la carga 51340234976 (23-dic, 15:06 UTC): 40 % de los discos con reseña (antes 37 %), 15.124 portadas nítidas. Falta otra: `modo=completa solo=pauseandplay fechas=2026-11-06:…` recupera noviembre de Pause & Play y pasa las reglas nuevas (N9.609, Vince Gill, dos fichas del mismo disco). `fechas` borraba lo anterior al tramo: arreglado, no usarla con código de antes del 23-dic.

**Al acabar un paso:** actualizar este fichero (corregir, no añadir debajo), cerrar la tarea con su prueba y subir.

## Decisiones del usuario que siguen valiendo
- Solo discos en inglés, solo álbumes: ni EP ni reediciones. Géneros cerrados: 9 familias y 54 subgéneros (5-dic); nunca crear uno, proponerlo.
- Nada de pago. Claude solo con el plan Pro; el usuario no pone el token en GitHub, así que las etiquetas dudosas se resuelven en sesión.
- La familia de una revista especializada cuenta solo si el disco no tiene un género claro de otra (29-nov).
- Estados de ánimo, fuera: solo el 1,4 % de los discos los traía (29-nov).
- La web la valora Claude contra los requisitos; las capturas son informativas.
- Sin servidor por ahora: no quiere crear una cuenta sin garantía de coste (21-dic). No volver a pedirla.
- Ninguna actualización de datos arranca sola hasta que la web esté terminada (mensaje 484): fuera la semanal (19-dic), la reanudación diaria y las portadas del día (22-dic). Se reponen en N9.562. No lanzar cargas largas sin avisar.
- Documentos: quedarse solo con los que valen y se usan; mover o borrar el resto (22-dic).
- El robot se identifica con la dirección del repositorio, nunca con un correo. La biografía, por la API de Wikipedia.
- R&B y vaporwave se quedan como están hasta que decida (N9.425).

## Webs bloqueadas o prohibidas: no intentar saltarlo
- Con comprobación anti-robots: AOTY, Rate Your Music, AllMusic y la lista anual de Paste. Metacritic deja leer sus listas de novedades.
- Estuvieron cortadas y en la última carga figuran bien: Louder Than War (captcha, 29-nov), Americana UK (4-dic), Heavy Harmonies y Rush On Rock.
  La carga usó páginas ya guardadas, así que sin comprobar en directo.
- Piden verificación al leer sus titulares (22-dic; se paró ahí): Metal Planet, Maximum Volume, The Punk Site, Blues Matters, Spectrum Culture, God Is in the TV,
  Spill, The Progressive Aspect y Angry Metal Guy (esta se sigue leyendo por su feed).
- Prohibidas por robots.txt: ReGen Magazine (desde el 21-dic), Sleaze Roxx, Rock and Blues Muse y song.link, que además cerró su acceso gratuito.
- Apagadas porque no daban discos: Holler (parada), Country Universe, Bluegrass Today, Blabbermouth, Punk Rock Theory y Folk and Tumble (dominio suspendido).
- Fallan en cada carga: PopMatters (406) y Beats Per Minute (0 discos); su lista anual da 404.
- iTunes respondió 403 (quitado el 22-dic) y Wikidata 429 al ir deprisa. Tidal bloquea que se compruebe su búsqueda.
- No se usan: Spotify (su API útil pide cuenta de pago), los filtros de New Music Tracker (robots.txt), ReccoBeats (catálogo hasta 2024) y Wikimedia Commons.

## Trampas de los datos
- Una carga «en verde» no dice que cada revista haya traído algo: mirar en su registro la línea de cada fuente y `frescura_fuente` (23-dic: Pause & Play cambió de página el 13-nov y salía «ok»; Bandcamp Daily solo descansa en Navidad).
- MusicBrainz tiene a veces disco y sencillo con el mismo nombre: a igualdad, gana el disco.
- «Box set» en la descripción de un disco nuevo no lo convierte en reedición.
- «Folk, World, & Country» de Discogs no es un género: se ignora. «Experimental» a secas no basta para entrar en metal.
- «&», «and» y «the» se igualan al comparar nombres (`util.clave_nombre`).
- El sello y la fecha de Deezer solo valen si es el disco completo y la fecha cae a 60 días o menos de la conocida.
- Las fuentes que solo dan RSS no llegan a 2025: la cobertura antigua siempre será menor.
- Una fuente puede funcionar desde casa y fallar desde GitHub: les pasó dos semanas a Metal Planet y Blues Rock Review.
- Quitar subgéneros con poco peso empeoraba tanto como mejoraba: no se hace.
