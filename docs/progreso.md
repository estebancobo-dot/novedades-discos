# Dónde estamos (2-ene-2027)

**Qué sigue:** `python -m scraper.tareas --siguiente`. Enseña la tarea, qué documento leer antes y cómo se comprueba. La lista entera, en orden, está en `docs/tareas.md`.

**Mensaje 716 (27-dic, noche):** cerrar solo todas las tareas de bugs, mejoras y bloques. Una tarea se cierra con las Pruebas de GitHub en verde **y** vista en la web publicada, nunca antes. La siguiente fase (N9.627, N9.647) espera a que él lo diga.
Decide el usuario: N9.407 (discos que nadie ha reseñado; ahí van los 95 conciertos de Magoo), N9.103-3.13, N9.406 y N9.575. Más adelante: N9.101, N9.324 y N9.624. Al final, el tag `fase1` (N9.649).
Trampa: la web publicada deja a veces de contestar unos minutos a una máquina de GitHub; un rojo en `publicar.yml` se repite desde otra antes de creerlo, y la prueba dice qué no llegó.

**Mensajes 719 a 726 (1-ene): listas y fichas lentas en su móvil (N9.705).** No era la conexión ni el peso de las fotos (se quedan en HD): nuestro código paraba la página al bajar. Cargador de fotos rehecho y artista que sale entero (`docs/web.md`). Publicado el 2-ene y medido en la web publicada y en cuatro Android de GitHub: cifras en N9.705. Trampas de esa prueba, ya corregidas: una sola bajada engaña (se hacen tres), la página de control no puede tener franjas en blanco, y no se toca hasta que la página se para.
Ahora un Android de verdad usa la web en GitHub (`movil.yml`, cuatro máquinas) y da un veredicto. Nada se da por arreglado sin verlo bien ahí **con la web publicada**. Decide él si se rehace la parte visible desde cero (N9.706).
Trampa: las pruebas de huecos contaban solo fotos y una pantalla vacía salía al 0 %; ya cuentan también lo vacío y las pausas. Comprobar siempre que una prueba nueva falla con la web rota a propósito.

**Mensajes 562 a 571 (24-dic): recogida rehecha con pruebas y números** (N9.651 a N9.657; `docs/fuentes-y-generos.md`).

**Mensajes 601 a 609 (26-dic):** una fase cada vez: primero cerrar la recogida. «Enriquecer»: **que funcione lo mejor posible**, probando todas las alternativas (N9.672). La pipeline general, contra lo estándar (N9.675). **Orden pedido en el 615: nada de listas a mano; luego pipeline y arquitectura desde cero.** Hecho: otras versiones fuera sin lista (N9.674). Por ver en la carga: repetidos por álbum de Deezer (N9.677), fecha por mayoría de fuentes (N9.678) y lo leído sin rastro (N9.679). La taxonomía se escribió a mano: revisarla entera en su fase (N9.676).
Trampa de las pruebas de género: `data/revision_clasificacion.csv` se revisó viendo lo que proponía el sistema y favorece a las fuentes de hoy; antes de elegir hace falta una muestra revisada a ciegas.
Notas de 14 revistas que la publican y no leíamos: N9.682. V13 pidió verificación: no insistir.

**Mensajes 610 a 664: acabar seis bloques antes de abrir otra cosa**, sin esperar al usuario (N9.651 a N9.681; lo hecho y lo que falta, en cada tarea). El 27-dic: carga grande hecha en 3 h 50 min, publicada y comprobada; cerradas N9.663, N9.671, N9.673, N9.674, N9.678 y N9.680.
Necesita su sí: la lista de géneros, borrar discos o datos, gastar dinero. **No lanzar cargas cortas en seguidilla**: seis en un día hicieron que cuatro revistas pidieran verificación (descansan hasta el 23-ene, `sin_pedir_hasta`).
**No subir los topes de tamaño: quitar lo que se repite** (N9.668). Las Pruebas usan los datos que haya en `datos` en ese momento: un rojo puede venir de lo recién entrado, no del código.

**Mensaje 577 (24-dic), N9.658:** los discos van en `data/discos/AAAA-MM.jsonl` (`almacen.por_mes`); se leen con `candidatos_io.leer`, nunca abriendo `discos.json`. No cargar 2024 si no lo pide.

**Modelo:** `data/modelo.yaml` se mira y se cambia antes de tocar una pantalla o un dato (N9.618). Lo antiguo del artista, detrás de un botón (N9.647, otra fase).
Trampa: las capturas de `aspecto` se renuevan sin nada más corriendo en la máquina.

**No subir nada a `portadas-2025` ni `portadas-2026` mientras copian**: su guardado final fallaría.
Trampa: lo que llame la primera pintada no puede vivir en `09-novedades-artistas.js`, que a veces llega después de los datos (X309).
**Mensaje 506 (23-dic)**: recarga con parpadeo, huecos y fotos borrosas en su móvil: lo miran `recarga.spec.cjs` (N9.595) y `huecos.cjs`.
Desde el mensaje 505 un año futuro que baja solo avisa; los años ya llegados siguen parando la publicación. `aceptar_menos` se usó una vez, con permiso: no repetir.
Un «1 de enero» de MusicBrainz suele significar «este año» (N9.593): no fiarse de esa fecha.
Trampa: la carga instala las librerías después de traer el código de `main`; antes usaba la lista vieja de `datos` y se caía con una librería nueva.
Decidido y medido: los datos siguen en ficheros por pantalla (N9.507, `docs/arquitectura.md`). Las dos cuentas de peticiones cumplidas ya son una (N9.103-7.10).
Trampa: en GitHub, `playwright install --with-deps` se cuelga si el servidor de Ubuntu va lento; por eso existe `scripts/instalar_chromium.sh`.
Mensaje 498: no reinventar. Mensajes 501 y 502: comparados Svelte, Preact, Pagefind y MiniSearch con lo propio (tablas en `docs/web.md`): se queda lo propio; seguir solo encadenando tareas. Antes de subir algo de la web, pasar la puerta en local (`validar --puerta`): el 22-dic paró una publicación por un texto sin usar. Al mover algo de sitio, buscar en `tests/e2e/web.mjs` quien lo mire: la página de artista salió roja por eso. Caducidad de los datos de artista repartida (ninguna semana pasa del 15 %). La base de datos (N9.101), más adelante por decisión del usuario (mensaje 489). ReGen, apagada: su robots.txt no permite leer las reseñas.
Limpieza del catálogo (22-dic), sin otra carga: `consolidar.publicables` deja fuera grabaciones de radio (N9.540), reediciones y titulares sin confirmar (N9.571), lo que solo se sostiene por etiquetas equivocadas (N9.422, `data/correcciones_etiquetas.yaml`) y títulos en otro alfabeto (N9.107), y añade críticas y notas ya leídas (`resenas.completar_resenas`).
**Aviso de seguridad (22-dic, N9.575):** la clave de Discogs se puede leer en el historial público de `datos` (hasta el 13-dic iba en la dirección de cada página guardada). Ya va en la cabecera;
falta que el usuario genere otra. No reescribir el historial sin permiso.
**Solo los años del catálogo** (22-dic, mensaje 479): no trabajar en 2019 a 2024.
Móvil del usuario: Google Pixel 9a con Chrome o Brave, 5G o WiFi. Es la medida principal.

**Mensaje 658:** la lista de géneros **no se toca ni se vuelve a preguntar**. Artistas y buena parte de la recogida salen de la copia semanal de MusicBrainz (`scraper/volcado_artistas.py`).
Trampas: un enlace guardado por nuestra propia búsqueda no es «exacto» (N9.672); y lo elegido con una regla vieja se queda en los datos si nada lo vuelve a mirar (99 carteles de DPRP como portada, `revisar_la_de_resena`).

**Al acabar un paso:** actualizar este fichero (corregir, no añadir debajo), cerrar la tarea con su prueba y subir.

## Decisiones del usuario que siguen valiendo
- Solo discos en inglés, solo álbumes: ni EP ni reediciones. Géneros cerrados: 9 familias y 54 subgéneros (5-dic); nunca crear uno, proponerlo.
- Nada de pago. Claude solo con el plan Pro; el usuario no pone el token en GitHub, así que ninguna carga usa Claude.
- La familia de una revista especializada cuenta solo si el disco no tiene un género claro de otra (29-nov).
- Estados de ánimo, fuera: solo el 1,4 % de los discos los traía (29-nov).
- La web la valora Claude contra los requisitos; las capturas son informativas.
- Sin servidor por ahora: no quiere crear una cuenta sin garantía de coste (21-dic). No volver a pedirla.
- Los datos se actualizan solos desde el 24-dic (mensaje 561): discos nuevos los sábados, reanudación y portadas cada día. No lanzar cargas largas sin avisar.
- Documentos: quedarse solo con los que valen y se usan; mover o borrar el resto (22-dic).
- El robot se identifica con la dirección del repositorio, nunca con un correo. La biografía, por la API de Wikipedia.

## Webs bloqueadas o prohibidas: no intentar saltarlo
- Con comprobación anti-robots: AOTY, Rate Your Music, AllMusic y la lista anual de Paste. Metacritic deja leer sus listas de novedades.
- Estuvieron cortadas y en la última carga figuran bien: Louder Than War (captcha, 29-nov), Americana UK (4-dic), Heavy Harmonies y Rush On Rock.
  Con páginas ya guardadas, sin comprobar en directo.
- Piden verificación al leer sus titulares (22-dic; se paró ahí): Metal Planet, The Punk Site, Blues Matters, Spectrum Culture, God Is in the TV,
  Spill, The Progressive Aspect y Angry Metal Guy (esta se sigue leyendo por su feed).
- Prohibidas por robots.txt: ReGen Magazine (desde el 21-dic), Sleaze Roxx, Rock and Blues Muse y song.link, que además cerró su acceso gratuito.
- Apagadas porque no daban discos: Holler (parada), Country Universe, Bluegrass Today, Blabbermouth, Punk Rock Theory y Folk and Tumble (dominio suspendido).
- Fallan en cada carga: PopMatters (406) y Beats Per Minute (0 discos); su lista anual da 404.
- iTunes respondió 403 (quitado el 22-dic) y Wikidata 429 al ir deprisa. Tidal bloquea que se compruebe su búsqueda.
- No se usan: Spotify (su API útil pide cuenta de pago), los filtros de New Music Tracker (robots.txt), y ReccoBeats (catálogo hasta 2024). De Wikimedia Commons, logotipos de sellos y fotos de artista (N9.684).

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
