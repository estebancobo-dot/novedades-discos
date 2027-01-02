# Las dos fichas desde cero: casos, contrato con las listas y cómo se decide

La ficha del disco y la del artista. Aquí no se ha hecho la web nueva: esto es la lista de lo que tiene que aguantar.

- **Las cantidades** son cuentas sobre los datos de la web del 27-dic-2026 (22.338 discos y 17.515 artistas). Se repiten con `python3 web2/fichas/contar.py` (tarda unos 10 s).
- **Los ejemplos** son el disco o artista más conocido de cada caso. Se abren con `#disco=<ejemplo>` o `?artista=<nombre>`.
- **«Prueba hoy»** dice fichero y línea en `tests/e2e/` (sin `.spec.cjs`; `web:` es `web.mjs`). **«Sin prueba»** quiere decir que no se ha encontrado ninguna que mire justo eso. «Parcial» cuenta como prueba a medias.
- El código leído es el de esta carpeta (`f492e954`). Mientras tanto, en la carpeta principal se ha añadido a la web actual una transición entre pantallas; donde cambia algo, se dice.

## 0. Por qué hoy tarda y llega a trozos (leído en el código)

1. **La ficha del disco se escribe dos veces.** Primero con lo que sabe la lista; al llegar `data/d/<id>.json` se borra y se vuelve a escribir entera (`07-ficha.js:457`). Solo se salva la portada.
2. **La del artista también**, y mientras tanto enseña 12 discos falsos (`esperaDiscos`, `05-artista.js`) que luego se cambian por los suyos.
3. **La foto del artista hace dos viajes, uno detrás de otro.** La dirección de su foto solo está en el fichero del artista: hay que bajar el fichero, leerlo y entonces pedir la foto. Es lo que explica, leyendo el código, que la primera vez salga el hueco vacío.
4. **La foto grande del disco espera a su fichero sin necesidad.** La dirección (`portada_grande`) está en `data/d/<id>.json`, pero siempre se puede deducir de la foto de la lista.
5. **Lo que se prepara antes se queda a medias si se toca pronto.** Espera a que estén todas las fotos de la lista, un segundo más si se ha bajado, y se abandona al volver a moverse (`07b-destinos.js`).
6. **Abrir la ventana cuesta más que escribirla, y más cuanto más larga es la lista de debajo.** Medido aquí con el procesador cuatro veces más lento: 110-125 ms con la ventana de hoy, aunque esté vacía, y 173-217 con una lista larga; con una plantilla ya colocada, 36 y 50. Está en `FICHAS-HERRAMIENTA.md`.
7. **El cambio de pantalla era un corte seco**, a propósito, porque los fundidos anteriores tapaban los toques.

**Resumen:** 179 casos numerados en las secciones 1 a 9. 45 no tienen hoy ninguna prueba y 26 la tienen a medias. Las pruebas grandes que mezclan pantallas al azar pueden pasar por alguno de ellos, pero ninguna lo busca.

## 1. Ficha del disco: sus partes

| N.º | Parte | Cuándo está | Cuándo no, o cambia | Prueba hoy |
|---|---|---|---|---|
| D1 | Barra con «←» y el título | siempre | el título no puede moverse ni tapar más de 56 px | `navegacion:61`, `web:2633` |
| D2 | Anterior y siguiente ‹ › | el disco está en la lista de debajo | abierto por enlace, por buscador o desde otra ficha: no salen | `web:1677`, `recarga:94` |
| D3 | Portada | 21.557 discos | sin ella, el dibujo de un disco (781) | `fichas:5`, `web:1845` |
| D4 | Portada ampliada al tocarla | hay portada | es un paso más para «atrás» | `recorridos:137`, `web:2855` |
| D5 | Título y copiar | siempre | el icono va tras la última palabra | `navegacion:179` |
| D6 | Artista (enlace) y seguir | siempre | | `recorridos:38`, `web:679` |
| D7 | Nota | 4.670 discos | «N reseñas sin número» (5.203), «sin reseñas» (12.465) o nada si aún no ha salido | `web:2235`; con reseñas y sin nota, **sin prueba** |
| D8 | Botón de escuchar | siempre que haya salido | directo o con lupa (búsqueda); si no ha salido, solo con enlace propio | `web:1537`, `fichas:146` |
| D9 | Guardar, favorito, compartir | siempre | se recuerda al volver | `navegacion:47`, `recorridos:27` |
| D10 | Escuchado | ya ha salido | no en los futuros | `recorridos:99` |
| D11 | Añadir al calendario | futuro con día exacto | `web:2063` |
| D12 | Tipo, fecha y sello | siempre la fecha | sin sello (4.271); fecha aproximada (876) | `web:2302`; fecha aproximada, **sin prueba** |
| D13 | Insignias y frase | 2.960 destacados, 3.335 en listas, 542 con frase | | `web:3513` |
| D14 | Accesos a las partes | más de una parte | solo los de las partes que existen | `fichas:21`, `recorridos:76` |
| D15 | Sobre el disco | «qué dicen» (3.229) o géneros con su explicación | ninguna de las dos (2.189 sin género) | `fichas:127` |
| D16 | Crítica | 9.873 discos | falla el fichero: aviso y «Reintentar» | `web:1262`; con el fichero cortado, **sin prueba** propia |
| D17 | Filtro y barra de notas | 3 notas o más (1.194) | `web:551` |
| D18 | Reseñas plegadas | más de 7 (589) | se abren al tocar | `web:568` |
| D19 | Listas de fin de año | 3.335 discos | se pliegan con más de 6 (315) | `web:2633`, `recorridos:67` |
| D20 | Canciones propias | 18.227 | la más escuchada, marcada (10.827) | `web:802`, `web:2351` |
| D21 | Canciones pedidas a Deezer al acercarse | 3.064 | hueco guardado; si en 8 s no llegan, un enlace | `web:2941` (también si Deezer contesta algo raro) |
| D22 | Elegir servicio, enlaces y comprar | 21.337 con algún enlace | sin ninguno (1.001), todo son búsquedas | `web:1545`, `web:2314` |
| D23 | Reproductor | al tocar, si está en Deezer | nunca antes | `web:583` |
| D24 | Más del artista | 7.423 | sin otros discos (14.915) | `web:808` |
| D25 | Parecidos | 20.149 | ninguno (2.189) | `web:2869`, `funciones:29` |
| D26 | Datos (duración, país, oyentes, puesto, créditos) | los que haya | sin país (3.955); con créditos (1.433); con puesto (300) | `web:3743`, `web:2997` |
| D27 | Fuentes, confianza, Wikipedia y avisar de un error | siempre las fuentes | confianza baja (2.121), idioma sin comprobar (2.342) | `web:2326`, `fichas:79`; avisos, parcial en `web:2646` |
| D28 | Menú de abajo dentro de la ficha | en móvil | | `paseo:13` |

## 2. Ficha del disco: cómo pueden venir sus datos

| N.º | Caso | Cuántos | Ejemplo | Prueba hoy |
|---|---|---|---|---|
| V1 | Sin portada | 781 | `weezer-weezer-gold-album` | `web:1606` (parcial: no busca discos sin portada) |
| V2 | Portada propia 400/800 | 18.661 | `bon-iver-sable-fable` | `fichas:5`, `web:2837` |
| V3 | Solo en Deezer | 2.895 | `amaarae-black-star` | `fichas:35` |
| V4 | Solo en Cover Art Archive | 1 | `gbsr-duo-and-taylor-maclennan-morton-feldman-trios` | **sin prueba** |
| V5 | Propia, con la de 1.200 px escrita en los datos | 2.977 | `bon-iver-sable-fable` | `web:2855` |
| V6 | Propia, con la de 1.200 px deducida | 14.475 | `beabadoobee-pylon` | `web:2855` |
| V7 | Propia, sin original más grande conocido | 1.209 | `coheed-and-cambria-vaxis-act-iii-the-father-of-make-believe` | **sin prueba** |
| V8 | Propia menor de 800 (apuntadas: 570 a 600 px) | 570 | `doug-kolmar-well-be-fine` | **sin prueba** |
| V9 | No es cuadrada | 1 de 120 miradas | `phyllomedusa-autumn-champion` (600 × 800) | **sin prueba** |
| V10 | Con foto de repuesto | 56 | `amaarae-black-star` | `web:2932` |
| V11 | Sin reseñas, ya publicado | 12.465 (con los futuros) | `karol-g-no-me-arrepiento-de-sentir-tanto` | `recorridos:76`, `web:2235` |
| V12 | Una sola reseña | 5.393 | `wale-everything-is-a-lot` | **sin prueba** |
| V13 | 20 reseñas o más | 23 | `deftones-private-music` | `web:1262` (parcial) |
| V14 | Reseñas sin ninguna nota | 5.203 | `amine-13-months-of-sunshine` | **sin prueba** |
| V15 | Reseña sin enlace, o solo en papel | 261 y 10 | `gorillaz-mountain`, `orville-peck-mule` | `web:2372` (solo reconocer «en papel») |
| V16 | Sin canciones en ningún sitio | 1.047 | `weezer-weezer-gold-album` | **sin prueba** |
| V17 | 50 canciones o más; 100 o más | 45; 9 | `nightwish-greatest-30-years-on-earth`, `ween-boognish-provides` | **sin prueba** |
| V18 | Alguna canción sin duración | 1.281 | `lady-gaga-mayhem` | **sin prueba** |
| V19 | Título de más de 60 letras; más de 100 | 191; 10 | `joshua-idehen-i-know-youre-hurting-…` | **sin prueba** con los de verdad |
| V20 | Artista de más de 40 letras | 187 | `robert-plant-with-suzi-dian-saving-grace` | **sin prueba** |
| V21 | Palabra de más de 20 letras | 22 | `heads-yourprettyplaceisgoingtohell` | `web:1255` (en una reseña), `fichas:98` |
| V22 | En otro alfabeto o con símbolos no latinos | 384 | `ziq-1979` | **sin prueba** |
| V23 | Título igual que el artista | 614 | | **sin prueba** |
| V24 | Varios artistas en el nombre | hasta 1.266 (cuenta «&» y «feat.», con falsos) | | **sin prueba**: el enlace va a un solo nombre |
| V25 | Sin fecha | 0 | | no hace falta hoy |
| V26 | Fecha aproximada | 876 | `vince-gill-50-years-from-home` | **sin prueba** |
| V27 | Aún no ha salido | 336 | `damon-albarn-artificial` | `fichas:146`, `futuros:29` |
| V28 | No ha salido y ya tiene reseñas | 11 | `damon-albarn-artificial` | **sin prueba** |
| V29 | Sale hoy con la web abierta | | | `futuros:35` (listas) |
| V30 | Directo | 1.080 | | **sin prueba** en la ficha |
| V31 | Recopilatorio, mixtape o EP | 0 marcados: los datos no lo dicen | | no se puede enseñar; no se inventa |
| V32 | Sin subgénero; sin ningún género | 3.866; 2.189 | `madonna-confessions-ii` | `fichas:127` (parcial) |
| V33 | Sin sello | 4.271 | | **sin prueba** |
| V34 | Sin ningún enlace | 1.001 | `vince-gill-50-years-from-home` | **sin prueba** |
| V35 | Solo enlaces de búsqueda | 4.660 | `leroy-status-update-music` | `web:1537` (parcial) |
| V36 | Más de 12 discos del mismo artista | 589 | `king-gizzard-and-the-lizard-wizard-alien-metal` | **sin prueba** |
| V37 | Casi vacía: sin foto, reseñas ni canciones | 392 | `trueno-turrazo` | **sin prueba** |
| V38 | La ficha más pesada (19 KB) | 1 | | **sin prueba** |
| V39 | Disco que ya no existe (enlace viejo) | | | `web:2733` |

## 3. Ficha del artista: sus partes

| N.º | Parte | Cuándo está | Cuándo no, o cambia | Prueba hoy |
|---|---|---|---|---|
| A1 | Foto | Deezer, Commons o portada de su último disco | solo la inicial (279) | `fichas:66`, `fichas:87` |
| A2 | Nombre, un solo título | siempre | no se mueve al llegar lo demás | `web:3640`, `web:3105` |
| A3 | Origen y años | 15.745 | sin nada (1.770), lo dice | `web:3217`, `web:3185` |
| A4 | Tres datos (en la web, nota, seguidores) | los que haya | | `web:2445` |
| A5 | Seguir y compartir | siempre | seguir no rehace las fotos | `navegacion:37`, `web:2412` |
| A6 | Accesos a las partes | más de una parte | no con varios del mismo nombre | `fichas:21` |
| A7 | Sus discos en la web | casi siempre 1 (14.579) | desde 6, con orden (165) | `fichas:153`, `recarga:64` |
| A8 | Botón de toda la discografía | hay discos que no son de la web | no en 2.202 artistas | `fichas:138` |
| A9 | Discografía entera (otra pantalla) | al pulsar | tipos, orden, buscador si hay más de 12, de 60 en 60 | `web:3656`, `web:2447`, `web:3148` |
| A10 | Canciones | está en Deezer | sin Deezer (1.254) | `web:2446` |
| A11 | Biografía | 5.160 | sin biografía, alias ni género (7.001) | `web:2913`, `fichas:127` |
| A12 | Miembros | 4.553 | plegados con más de 9 (454) | `web:2914`; el plegado, **sin prueba** |
| A13 | Fue miembro de; colaboraciones | 2.200; 385 | `web:2914` |
| A14 | Artistas parecidos con foto | 9.527 | alguno sin foto (1.547) | `web:2365` |
| A15 | Datos y línea del tiempo | 5 discos y 2 años | | `web:2287` |
| A16 | En la red | 13.522 | | `fichas:79` |
| A17 | Fuentes y avisar de un error | siempre | | `web:2412` |
| A18 | Aviso «sin MusicBrainz» | 1.142 | no si está pendiente de recoger (3) | `fichas:87`, `publicada.cjs:158` |

## 4. Ficha del artista: cómo pueden venir sus datos

| N.º | Caso | Cuántos | Ejemplo | Prueba hoy |
|---|---|---|---|---|
| B1 | Foto de Deezer | 14.915 | Muse | `fichas:66` |
| B2 | En Deezer, sin dirección de foto | 2 | `tommy-castro-the-painkillers` | **sin prueba** |
| B3 | Foto de Wikimedia Commons, con autor | 53 | Caspian | `fichas:87` |
| B4 | Portada de su último disco | 2.131 | Only Child | `fichas:66` |
| B5 | Solo la inicial | 279 | Eric Turner | `fichas:66` |
| B6 | Foto muy vertical u horizontal | sin contar: los datos no dicen su tamaño | | **sin prueba** |
| B7 | Varios con el mismo nombre | 135 | The Rolling Stones | `web:3130`, `precarga:111` |
| B8 | Cuatro o más con el mismo nombre | 1 | Hydra | **sin prueba** |
| B9 | Sin MusicBrainz | 1.142 | Leech | `fichas:87` |
| B10 | Discografía vacía | 362 | Moelogo | **sin prueba** |
| B11 | Un solo disco en total | 2.342 | | **sin prueba** |
| B12 | 100 discos o más | 269 | Queen | `web:3656` |
| B13 | 500 o más | 41 (el mayor, 1.957) | Pink Floyd | `web:3656` (928, inventados) |
| B14 | El fichero más pesado | 276 KB (lo normal, 1,8 KB) | | **sin prueba** de lo que tarda |
| B15 | 20 discos o más en la web | 17 | Grateful Dead | **sin prueba** |
| B16 | Ningún disco suyo con portada | 469 | R.E.M. | `fichas:66` (parcial) |
| B17 | Con un disco por salir | 334 | U2 | `futuros:29` |
| B18 | Nombre en otro alfabeto, o con símbolos | 149 | µ-Ziq | **sin prueba** |
| B19 | Nombre sin ninguna letra latina (dirección con clave) | 46 | `u-4cc88cbbaeb5f117` | `precarga:42` (sellos); artista, **sin prueba** |
| B20 | Nombre de más de 40 letras | 180 | | **sin prueba** |
| B21 | Ya no existe (grupo acabado o persona fallecida) | 406 | Queen | `web:3185` (parcial) |
| B22 | Artista que no está | | | `publicada.cjs:150`, `web:3412` |

## 5. Desde dónde se abre

| N.º | Desde | Qué se sabe ya | Prueba hoy |
|---|---|---|---|
| O1 | Portada: disco grande y filas que se deslizan | foto y datos cortos | `enlaces.cjs:11`, `navegacion:61` |
| O2 | Lista en cuadrícula | igual | `enlaces.cjs:12`, `recorrer.cjs` |
| O3 | Vista lista y portadas grandes | igual, otro tamaño de foto | `recorrer.cjs` |
| O4 | Tabla | **puede no haber foto en la fila** | `enlaces.cjs:13`, `navegacion:88` |
| O5 | Lo mejor, listas del año | igual | `enlaces.cjs:18`, `recorridos:57` |
| O6 | Próximos | fecha futura | `recorrer.cjs` |
| O7 | Sugerencia del buscador | foto pequeña; no hay vecinos | `enlaces.cjs:21`, `recorridos:7` |
| O8 | Más del artista y parecidos, en otra ficha | foto pequeña | `enlaces.cjs:14` |
| O9 | Página del artista | foto de la cuadrícula | `enlaces.cjs:16`, `recorridos:46` |
| O10 | Página de un sello | igual | `estilos:36` |
| O11 | Mi música | lo guardado, aunque el disco ya no esté en los datos | `navegacion:47`, `web:2724` |
| O12 | Anterior y siguiente | preparado de antes | `web:1677`, `enlaces.cjs:15` |
| O13 | Enlace compartido `#disco=` o `d/<id>.html` | **nada**: ni foto ni título | `web:2504`, `casos` |
| O14 | Recargar con la ficha abierta | nada en memoria; puede estar guardado | `recarga:9` |
| O15 | Artista desde una ficha de disco | el nombre; **no su foto** | `precarga:139`, `navegacion:61` |
| O16 | Artista desde el buscador, parecidos o miembros | nombre, y a veces su foto pequeña | `enlaces.cjs:16`, `:21` |
| O17 | Artista por enlace `?artista=` o `a/<clave>.html` | nada | `web:3388`, `rendimiento.cjs:39` |
| O18 | Abrir en otra pestaña (toque largo) | nada | **sin prueba** |

## 6. Cómo se sale

| N.º | Caso | Qué debe pasar | Prueba hoy |
|---|---|---|---|
| S1 | «←» de la web, o atrás del móvil | lo mismo los dos | `recorridos:111` |
| S2 | Volver a la lista | mismo disco, mismo sitio (12 px) | `navegacion:12` |
| S3 | Adelante | la misma ficha, a la misma altura | `paseo:13` |
| S4 | Dos atrás seguidos | ninguno se pierde | `navegacion:136` |
| S5 | Disco → artista → disco → atrás ×3 | paso a paso | `recorridos:46` |
| S6 | Diez fichas encadenadas y volver | la memoria no crece sin fin | `paseo:13` (sitio); memoria, **sin prueba** |
| S7 | Siguiente varias veces y volver | la lista enseña el último visto | `web:1897` |
| S8 | Cerrar con la foto ampliada abierta | primero la foto | `recorridos:137` |
| S9 | Menú de abajo desde la ficha | va a la sección, sin pasos repetidos | `paseo:13` |
| S10 | Tocar género, sello o lista en la ficha | se cierra y abre esa lista; atrás vuelve al disco | `recorridos:67`, `estilos:36` |
| S11 | Atrás sin nada detrás (enlace compartido) | no sale de la web con «←» | `casos` (parcial) |
| S12 | Salir antes de que llegue el fichero | lo que llega tarde no pinta encima | `navegacion:28` (listas); ficha, **sin prueba** |
| S13 | Gesto de atrás de Android, a medias y cancelado | no se queda a medio cerrar | **sin prueba** |

## 7. Lo que llega tarde o no llega

| N.º | Caso | Qué se ve | Prueba hoy |
|---|---|---|---|
| T1 | `d/<id>.json` tarda 2 s | foto, título y datos cortos ya; el resto entra una vez, sin mover nada | `navegacion:61`, `web:2835` |
| T2 | `d/<id>.json` no llega | aviso y «Reintentar», con lo que ya se ve intacto | `navegacion:145` (al volver a tocar); el aviso, **sin prueba** |
| T3 | El fichero del artista tarda 2 s | el nombre no se mueve | `web:2809`, `web:3640` |
| T4 | El del artista no llega | aviso y reintentar | `web:3224`, `cortes.cjs` |
| T5 | La foto de la lista aún no ha llegado al tocar | la mediana y luego la grande | `precarga:117` |
| T6 | La grande tarda o falla | se queda la de la lista, sin hueco | `web:2835`, `web:2932` |
| T7 | La de 1.200 px tarda de 1 a 4 s | no se nota que falta; entra sin parpadeo | `web:2855` (con servidor de mentira) |
| T8 | La de 1.200 px no es la misma portada | no se pone | `web:2855` |
| T9 | La foto del artista tarda | hueco de su color, nunca media foto | `precarga:145` |
| T10 | La foto del artista falla | la portada de su último disco, o la inicial | `fichas:66` |
| T11 | Canciones de Deezer que no llegan | enlace, y el hueco se cierra sin saltar | `web:2941`; que el hueco no salte, **sin prueba** |
| T12 | El sitio de fotos corta por ir deprisa (429) | se reintenta más tarde | **sin prueba** |
| T13 | Red lenta o ahorro de datos | nada por adelantado; la foto mediana | `precarga:58`, `precarga:98` |
| T14 | Sin red, disco ya visto | sale entero | `navegacion:110` (lista); ficha, **sin prueba** |
| T15 | Sin red, disco nuevo | lo que sabe la lista y un aviso | **sin prueba** |
| T16 | Primera y segunda visita | la segunda, sin pedir nada | `recorrer.cjs`, `sw.cjs` |
| T17 | Se publica una versión con la ficha abierta | no se mezclan datos | `estilos:62` (aviso) |
| T18 | Guardado del móvil lleno o modo privado | funciona igual | **sin prueba** en fichas |

## 8. Ritmo de los toques

| N.º | Caso | Qué debe pasar | Prueba hoy |
|---|---|---|---|
| R1 | Tocar nada más parar de bajar | abre ese disco, con su foto | `recorrer.cjs` (ritmo rápido) |
| R2 | Tocar durante la transición de abrir | la transición acaba y el toque cuenta | **sin prueba** en esta carpeta |
| R3 | Tocar dos veces el mismo disco | una ficha, un paso | **sin prueba** |
| R4 | Tocar un disco y enseguida otro | gana el último | **sin prueba** |
| R5 | Siguiente cinco veces muy seguidas | acaba en el quinto, sin quedarse a medias | **sin prueba** |
| R6 | Atrás mientras aún se abre | vuelve a la lista | `navegacion:136` (parcial) |
| R7 | Tocar al artista en cuanto sale la ficha | su foto ya está o llega en un solo viaje | `navegacion:61` (parcial: no mide la foto) |
| R8 | Bajar por la ficha mientras entran las partes | lo que se lee no se mueve | `web:3640` (arriba); a media página, **sin prueba** |
| R9 | Ir a una parte con los accesos antes de que llegue el resto | se queda en esa parte | **sin prueba** |

## 9. Aparatos, estilos y accesibilidad

| N.º | Caso | Prueba hoy |
|---|---|---|
| X1 | 4 tamaños | `fichas:98`, `recorrer.cjs` |
| X2 | En ordenador: ventana centrada, con la lista a los lados; en móvil, pantalla entera | `web:3159` (artista); disco, `fichas:98` |
| X3 | 4 estilos y 2 temas | `estilos:20` |
| X4 | 2 idiomas | `recorrer.cjs` |
| X5 | Girar el móvil con la ficha abierta | **sin prueba** |
| X6 | Letra del móvil al 200 % | `recorridos:85` (menú y botones); las fichas, **sin prueba** |
| X7 | Con teclado: Escape, tabulador que no sale a la lista, foco de vuelta | `web:3023`, `accesible:22`; que no salga, **sin prueba** |
| X8 | Flechas del teclado para anterior y siguiente | `web:594` |
| X9 | Lector de pantalla: dice el título al abrir, y la lista no se lee debajo | `accesible:16` (automática); con un lector de verdad, **sin prueba** |
| X10 | Menos movimiento | **sin prueba** de las fichas |
| X11 | Navegador sin transiciones (Safari 17, Firefox anteriores a 144) | **sin prueba** |
| X12 | Chrome y Brave en un Android de verdad | `android.cjs` (listas); fichas, **sin prueba** |
| X13 | Safari de iPhone | proyecto `iphone` (motor de Safari, no un iPhone) |
| X14 | Imprimir o guardar la ficha | **sin prueba**; no se ha pedido |

Las combinaciones de verdad son miles: por eso no se escriben una a una. Se mezclan por parejas como ya hace `recorrer.cjs`, añadiendo una opción nueva: **qué tipo de disco o artista** (secciones 2 y 4).

## 10. Contrato con las listas (la parte de la ficha)

**Una sola pieza, «el cambio de pantalla», abre y cierra.** La lista y la ficha no se conocen entre sí. Se pasan esto:

### Lo que la lista da al tocar

| Dato | Qué es | Si falta |
|---|---|---|
| `id` | el disco, o el artista (nombre y clave) | no se abre |
| `corto` | título, artista, fecha, sello, nota, número de reseñas, géneros | por enlace directo no lo hay: la ficha enseña sus huecos |
| `foto.puesta` | la dirección que el navegador **tiene pintada** (`currentSrc`), también si es la de repuesto | la ficha pide la mediana |
| `foto.origen` | de dónde sale (propia, Deezer, CAA), para deducir la grande | se espera a `d/<id>.json` |
| `foto.color` | su color medio, para el hueco | un gris del tema |
| `foto.nodo` | la imagen que viaja, solo mientras dura el cambio | se abre sin viaje |
| `vecinos` | una función que da el anterior y el siguiente, sacados de **los datos** | sin ‹ › |

### Lo que la ficha da a cambio

| Aviso | Qué hace la lista |
|---|---|
| «voy por el disco X» (tras ‹ ›) | al cerrar, lo enseña, aunque no estuviera escrito |
| «ha cambiado la marca de X» | la pone sin rehacer la tarjeta |
| «cerrada» | devuelve el foco a la tarjeta de X |

### Las reglas

| N.º | Regla |
|---|---|
| K1 | La lista **no se quita, no se rehace y no se mueve** al abrir. La ficha va encima. Si la lista solo escribe lo cercano, se queda congelada hasta cerrar. |
| K1b | Antes de cerrar, la lista se coloca en el último disco visto y dice si su tarjeta está escrita y a la vista; entonces se decide si la foto viaja de vuelta. |
| K2 | El viaje de la foto lo empieza el cambio de pantalla. Solo la foto que viaja lleva nombre de transición, y solo mientras dura. |
| K3 | La ficha está entera en su sitio **antes** de empezar el viaje. Dentro del cambio no se espera a la red nunca. |
| K4 | Un toque durante el viaje lo termina y **se atiende**. Con «menos movimiento», o sin esa función en el navegador, se abre igual, sin viaje. |
| K5 | Al volver, la foto regresa a su tarjeta solo si esa tarjeta está a la vista. Si no, se cierra sin viaje. |
| K6 | Dejar la lista fuera del teclado y del lector se hace **después** de pintar la ficha, y deshacerlo, después de pintar la lista. Hacerlo a la vez añadió de 90 a 170 ms al toque (procesador ×4). Ese trabajo no desaparece: se hace justo después. |
| K7 | Ese coste depende de **cuántos elementos tiene la página**. Ventana de hoy: 69-91 ms con 1.959 elementos, 110-125 con 2.763 y 173-217 con 6.505. La lista debe tener pocos escritos: con TanStack Virtual, que es lo que recomienda el documento de las listas, allí midieron 449-826. |
| K8 | Un solo encargado de bajar fotos y datos para las dos. Quien pide dice su prioridad: 1, lo que se acaba de tocar; 2, las fotos a la vista; 3, lo que puede tocarse después. |
| K9 | Tocar algo lo pasa a prioridad 1 y aparta lo demás; no se vuelve a pedir lo que ya viene. |

### Qué se prepara y cuándo

| Momento | Se prepara |
|---|---|
| Lista quieta 0,2 s | los datos de los discos a la vista (unos 4 KB cada uno) |
| Con las fotos de la lista a la vista ya puestas | la foto grande de esos discos, de dos en dos |
| Dedo apoyado en un disco | sus datos y su foto grande, por delante de todo |
| Ficha de disco abierta | foto y datos del artista; anterior y siguiente |
| Ficha de artista abierta | datos y foto grande de sus discos a la vista |
| Mientras se baja, con red lenta o ahorro de datos | nada; solo al tocar |

### Lo que hace falta en los datos (para las dos partes)

1. **La foto del artista, dentro del fichero del disco** (`d/<id>.json`): su número de Deezer y el código de la foto, o la dirección de Commons. Así no hay dos viajes. Son unas 60 letras por disco: algo más de 1 MB en total. La mejora en tiempo **no está demostrada** (medida en `FICHAS-HERRAMIENTA.md`).
2. **El color de la foto en las listas y en el fichero del disco.** Hoy el fichero del disco no lo lleva nunca; en `data/portadas_anio.json` ya está calculado para las 18.661 copias propias.
3. **El tamaño de la portada cuando no es cuadrada o mide menos de 800.** Hoy solo se sabe de 570, y ninguna dice si es cuadrada.

### Diferencias con lo que propone el documento de las listas

- **Foto grande.** Allí, solo cuando están todas las de la lista. Aquí igual, salvo al apoyar el dedo: entonces va la primera.
- **«La lista pide los datos y la foto grande; la ficha no vuelve a pedirlos».** Aquí lo pide el encargado común (K8): por enlace directo o al recargar no hay lista que pida nada.
- **Lo que queda debajo.** Allí se dice que la lista sigue debajo. Aquí se añade que tenga pocos elementos (K7), que se congele (K1) y que se aparte después de pintar (K6).
- **Herramienta.** Allí, TanStack Virtual para la lista, y dicen que la ficha no la necesita. De acuerdo, salvo para la discografía entera de un artista (hasta 1.957 discos). No se estorban: lo común es el cambio de pantalla, el encargado de bajar y la pieza de la foto.

## 11. Con qué se decide

Las mismas pruebas para la web de hoy y la nueva, en la misma máquina y seguidas. Las pruebas que deciden no usan nombres internos (`DATOS`, `#ficha`, `abrirFicha`): cada web dice en un fichero pequeño cómo se encuentra el título, la portada, el artista y «atrás».
Muchas de hoy sí los usan y habría que adaptarlas antes de comparar.

Los límites marcados «propuesto» no salen de ninguna medida: los decide quien coordina. Los demás ya existen en `data/recorrer.yaml` o `data/presupuesto_rendimiento.yaml`.

| Queja o grupo | Prueba | Qué mide | Límite | ¿Sirve ya? |
|---|---|---|---|---|
| Abrir tarda | `fluidez.cjs` | del toque a la portada de la ficha pintada | 500 ms; **propuesto 200** si la foto estaba en la lista | sí, adaptando nombres |
| Abrir tarda | `vitales.cjs` | respuesta al toque (INP) | 200 ms | sí |
| Abrir tarda | `pantallas.cjs` | ficha y artista: contenido y fotos | 400 y 3.900 ms; 2.500 y 4.500 ms. La nueva tiene que **bajar** de lo que salga hoy | sí |
| Carga a trozos | `recorrer.cjs` | veces que cambia al abrir | 1 | sí; **N1** |
| La foto del disco llega tarde | `recorrer.cjs` | tiempo a la vista sin foto | 300 ms | sí |
| La foto del artista sale vacía la primera vez | `recorrer.cjs`, primera visita | tiempo a la vista sin foto | 300 ms tras mirar la ficha 1,5 s; **propuesto 1.000** al tocar enseguida | **N2** |
| Las cargas dan saltos | `recorrer.cjs`, `web:3640` | lo que se mueve solo | 0,02; 0,010 en el artista | sí; **N3** |
| Transiciones poco suaves | nueva | fotogramas de más de 50 ms durante el viaje (procesador ×4) y la foto siempre a la vista | **propuesto** 1 y 0 huecos | **N4** |
| Transiciones que tapan toques | nueva | toques atendidos durante el viaje | todos | **N5** |
| Preparar desde la pantalla anterior | `precarga:22`, `:49`, `:65` | peticiones al abrir tras mirar | 0 | sí, adaptando |
| Siguiente y anterior | `web:1677` | hasta ver el nuevo con su foto | 600 ms | sí |
| Fotos en alta calidad | `web:2855`, `tamanos:7` | puntos de la foto frente a los de la pantalla | la de 1.200 entra cuando existe; nunca menos que hoy | sí; **N6** |
| Volver | `recorrer.cjs`, `navegacion:12`, `paseo:13` | sitio | 12 px | sí |
| Cada tipo de disco y artista (secciones 2 y 4) | nueva | nada vacío, cortado, repetido ni montado | 0 fallos | **N7** |
| Ficheros que no llegan | `cortes.cjs` | sale igual, o avisa y se arregla | 0 fallos | sin ficha de disco: **N8** |
| Accesibilidad | `accesible`, `estilos:20` | axe en 4 estilos y 2 temas | 0 | sí; **N9** |
| Abrir por enlace | `web:1715`, `rendimiento.cjs` | 4G, título y portada; peso | 1.500 ms; 210 KB el artista | sí |
| En el móvil de verdad | `android.cjs` con fichas | lo mismo que N4 | igual | **N10** |

### Pruebas nuevas

| N.º | Qué hace |
|---|---|
| N1 | Cuenta cuántas veces se escribe de nuevo algo que ya se veía, por partes, no solo la pantalla entera |
| N2 | Foto del artista: desde una ficha mirada 1,5 s y desde una tocada al instante; primera visita, 4G |
| N3 | Con la ficha a media altura, llega el resto: lo que se lee no se mueve |
| N4 | Graba el viaje de abrir y de cerrar: duración, fotogramas largos y que la foto no desaparezca |
| N5 | Toca a los 50, 150 y 250 ms del viaje: «atrás», otro disco y el artista |
| N6 | Tras 5 s quieta, la foto que se ve es la mejor que existe para ese disco |
| N7 | Abre un ejemplo de cada caso de las secciones 2 y 4, sacado de los datos del día por `contar.py`, en los 4 tamaños |
| N8 | Ficha de disco con cada fichero y cada foto cortados o a 2 s; y sin red |
| N9 | El tabulador no sale a la lista; Escape; foco de vuelta; menos movimiento; letra al 200 % |
| N10 | Abrir, pasar cinco y volver en el emulador de Android que ya usan las listas |
| N11 | Cinco «siguiente» seguidos, doble toque, dos discos seguidos, salir antes de que llegue el fichero |
| N12 | 30 fichas encadenadas: memoria y elementos escritos, al principio y al final |

**Regla para cambiar una por otra:** la nueva sustituye a la de hoy solo si, en las mismas pasadas, cumple todos los límites y no empeora ninguna cifra. Si una cifra mejora y otra empeora, se dicen las dos.
