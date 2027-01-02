# Listas nuevas: todos los casos y cómo se decide si van bien

Paso 1 de la tarea N9.706. Solo las **listas**; las fichas de disco y de artista las lleva otro agente; aquí está lo que comparten (apartado 9).
Aquí no hay nada hecho de la web nueva: es la lista de lo que tiene que cumplir y con qué se mide.

**De dónde salen los números.** Contados el 2-ene-2027 con un programa sobre los datos de la web (`site/data`, recogida del 27-dic-2026: 22.338 discos).
«Hoy» es el 2-ene-2027. Lo que sale de una muestra lo dice.
**De dónde sale «prueba hoy».** De leer las pruebas, no de ejecutarlas. Tres valores: la prueba (fichero:línea) · **parcial** (mira algo parecido, y se dice qué le falta) · **sin prueba**.
Los ficheros están en `tests/e2e/`; `listados`, `navegacion`… son `tests/e2e/pantallas/<nombre>.spec.cjs`.

**En total: 164 casos.** 34 sin ninguna prueba, 30 con prueba parcial, 5 con prueba salvo una parte, 92 con prueba, 2 que hoy no se dan y 1 fuera de este trabajo. «Con prueba» quiere decir que una prueba lo mira, no que hoy vaya bien.

## 0. Lo que se ha encontrado al mirar el código y los datos

1. **El amarillo y la foto que falta son dos problemas distintos.** En «fanzine» claro, el hueco de una foto que aún no llega es **casi negro** (`#14130a`, `styles.css:28` y `:410`); el amarillo (`#fff7a8`) es el
   fondo de la página: ahí no falta la foto, falta **la tarjeta entera por dibujar**. En «fanzine» oscuro es al revés: el hueco de la foto es amarillo (`#ffe629`). Las pruebas que cuentan fotos no ven el primer problema.
2. **Ese amarillo ha salido aquí una vez y no de forma fija.** Bajando a 9.000 px/s por Country en la web actual: en una medida suelta, el 4,5 % de los fotogramas grabados tenían mucho más fondo del normal (el peor, el 97 % de la
   pantalla) mientras que lo que se pregunta a la página decía «0 % sin disco». En tres medidas más, con la máquina tranquila, no salió (0,0 %). O sea: las preguntas a la página pueden no verlo, y una sola medida no vale ni para decir
   que está ni para decir que se ha quitado. En un ordenador sin tarjeta gráfica no se reproduce a voluntad: esto lo decide el Android.
3. **El color de cada foto se conoce para las 18.661 copias propias, pero casi no se usa.** Solo va en los ficheros de entrada, «Lo mejor» y las listas de fin de año. Los de año, mes y género, los que se ven al bajar,
   llevan 0. Ponerlo en Country 2025 (1.172 discos) pasa el fichero de 96,0 a 101,2 KB comprimido.
4. **«Buscar en la página» ya no encuentra casi nada hoy.** Al abrir Country (2.493 discos), en la página hay 36. El resto se escribe al acercarse. Es el motivo por el que se descartó una herramienta en N9.635.
5. **La prueba principal de huecos no cuenta las fotos de Deezer** (`huecos.cjs:20`, solo mira `/portadas-`): son 2.895 discos, el 13 %. Solo las cuenta la de «20 s seguidos», y solo en Country.
6. **Las fotos de «800» no siempre tienen 800.** En una muestra al azar de 130 copias propias, 11 medían menos (la menor, 431 × 436). La web le dice al navegador que tienen 800.

## 1. Pantallas que llevan una lista

Cada pantalla tiene que salir con las 4 vistas donde las haya, los 4 estilos, claro y oscuro, 2 idiomas y los 4 tamaños de `data/recorrer.yaml`. Solo eso son 24 × 4 × 2 × 4 × 2 × 4 = 6.144 mezclas; con ritmo, visita y red, 49.152.
`recorrer.cjs` prueba todas las parejas de opciones, no todas las mezclas.

| N.º | Pantalla | Qué lleva | Cuánto hay de verdad | Prueba hoy |
|---|---|---|---|---|
| P1 | Portada | disco grande, tiras de hasta 12 y una tira por semana | 105 semanas; de 3 a 305 discos (mediana 217) | `listados:5`, `listados:282`, `huecos.cjs:14`, `gestos.cjs:111` |
| P2 | Todas las fechas | rejilla por meses | 22.005 ya publicados, 25 meses | parcial: `listados:180`, `huecos.cjs:14`; nadie baja por los 22.005 |
| P3 | Una familia | rejilla por meses | 9 familias, de 920 (blues) a 4.514 (indie pop) | `listados:5`, `gestos.cjs:67`; solo country, metal, blues y rock |
| P4 | Un subgénero | cabecera, tira de mejores y rejilla | 54, de 33 (`modern-hard-rock`) a 2.526 (`indie-rock`) | `listados:198`, `listados:211` |
| P5 | Dos géneros a la vez | rejilla | cualquier pareja de 54 | `listados:5` |
| P6 | Lo mejor del año | 1 grande + 99, con puesto | 100 (2025 y 2026) | `listados:227`, `listados:64` |
| P7 | Lo mejor del mes o la semana | igual, 50 o 20 | 25 meses; 2027-01 tiene 1 disco publicado | parcial: `listados:324` solo el mes, y sin bajar; la semana, sin bajar |
| P8 | Listas de fin de año (índice) | fichas con 4 fotos | 1.018 listas, 2019 a 2026 | `listados:5`, `casos:38` |
| P9 | Una lista de fin de año | rejilla y, debajo, filas de texto | de 5 a 213 discos; 691 listas sin ninguno nuestro (todas anteriores a 2025) | `fichas:49`; sin prueba de la lista sin ninguno nuestro |
| P10 | Próximos, calendario | casillas de 7 columnas con foto | 333 discos en 37 días; el peor, 37 (29-ene-2027) | `casos:69`, `listados:5` |
| P11 | Los 30 más esperados | 1 grande + 29 | 30 | `listados:5`, `estilos:84` |
| P12 | Géneros | fichas con foto y nombre encima | 54 con foto propia, más «sin subgénero» | `casos:13`, `huecos.cjs:14` |
| P13 | Sellos | fichas con logotipo o 4 fotos, botón «Más» | 8.309; con alguna foto o logotipo, 300 | parcial: `huecos.cjs:14` abre; nadie pasa de los 60 primeros mirando fotos |
| P14 | Un sello | cabecera, tiras y rejilla por años | 8.309: 6.003 con un solo disco; el mayor, 161 (`Frontiers Music Srl`) | `casos:20`, `estilos:45` |
| P15 | Buscar | artistas y sellos en tira, y rejilla | «love» 416, «live» 1.249, «the» unos 6.000 (artista y título) | parcial: `recorridos:7`, `listados:211`; nadie con 6.000 |
| P16 | Por nota, fama, reseñas o artista | rejilla seguida, sin grupos | 22.005 | `listados:180` (nota); las otras, solo abrir |
| P17 | Por país | rejilla | 110 países: 17 con un disco, EE. UU. 8.115 | `listados:5` con el mayor |
| P18 | Reseñados por un medio | rejilla | 43 medios, de 203 a 1.111 | `listados:5` |
| P19 | Nota mínima, con críticas, destacados | rejilla | nota 8: 1.901 · críticas: 9.873 · destacados: 2.960 | `listados:5` |
| P20 | Un año, un mes, una semana, un día | por meses o por días | mes: hasta 1.295 · día: hasta 229 (25-abr-2025) | `listados:236`, `funciones:35` |
| P21 | Mi música | varias rejillas y tiras | lo del usuario: de 0 a lo que guarde | parcial: con 6 a 30 discos (`listados:5`, `huecos.cjs`); nadie con cientos |
| P22 | «Menos conocidos» desplegados | rejilla plegada que se abre | cientos en una semana normal | `listados:302` |
| P23 | Tiras que se deslizan de lado | hasta 12 discos | en portada, género, sello y Próximos | `gestos.cjs:52`, `estilos:30` |
| P24 | Discos dentro de la página de artista | rejilla | 17.675 artistas: 15.120 con uno; el mayor, 96 (`Magoo`) | fuera de este trabajo; su rejilla comparte código y no puede empeorar |

## 2. Formas de ver, estilos y aparatos

| N.º | Caso | Qué cambia en la lista | Prueba hoy |
|---|---|---|---|
| V1 | Rejilla | 2, 3, 4 o 6 columnas según el ancho; título hasta 2 líneas | `listados:5` |
| V2 | Grande | 1 a 3 por fila; foto de unos 995 puntos en el móvil: pide la de 800 o 1.000 | `listados:5`, `tamanos:33` |
| V3 | Lista | foto de 88 y frase de una reseña: filas de alto distinto | `listados:5`, `gestos.cjs:88` |
| V4 | Tabla | el triple de discos por pantalla; 8 columnas, 2 líneas en móvil | `listados:5`, `huecos.cjs:119` |
| V5 | Cambiar de vista a mitad de una lista | tendría que quedarse en el mismo disco | parcial: `listados:256` mira que cambie, no el sitio |
| V6 | Estilo Revista | el primero de cada mes, grande | `estilos:77`, `gestos.cjs:67` |
| V7 | Estilo Vinilo | cada disco en su marco | igual |
| V8 | Estilo Escenario | uno por fila, sobre el color de su foto: sin color guardado sale liso (ver 0.3) | parcial: que se lea (`estilos:20`), no el color que falta |
| V9 | Estilo Fanzine claro | fondo amarillo; hueco de foto casi negro | parcial: `android.cjs` cuenta los huecos en vídeo, en GitHub |
| V10 | Estilo Fanzine oscuro | hueco de foto amarillo | **sin prueba** de huecos |
| V11 | Cambiar de estilo con la lista bajada | cambian columnas y altos | **sin prueba** de que quede en el mismo sitio |
| V12 | Móvil de 412 y de 360 | | `playwright.config.cjs:16-18` |
| V13 | Tableta de 820 | 3 o 4 columnas | `recorrer.cjs`, `tamanos:33` |
| V14 | Ordenador | ratón y rueda; 4 a 6 columnas | proyecto `escritorio`, `huecos.cjs:55` |
| V15 | Girar el móvil con la lista bajada | otras columnas, otro alto | **sin prueba** |
| V16 | Letra del teléfono al doble | filas más altas de lo calculado | parcial: `recorridos:83` mira menús, no la lista |
| V17 | iPhone | otro motor; sin tope de tiempos | parcial: aspecto y caminos sí, rapidez solo informa (`fluidez.cjs:287`) |
| V18 | Idioma español e inglés | textos de otro largo | `movil-es` y `movil-en` |

## 3. Cuántos discos

| N.º | Caso | Cuántas veces pasa | Ejemplo | Prueba hoy |
|---|---|---|---|---|
| L1 | 0 discos | 7 de las 945 mezclas de familia y semana; 4.410 de las 5.940 de subgénero y país | buscar «zzzz» | parcial: el vacío sí, no en cada pantalla |
| L2 | 1 disco | 6.003 sellos, 17 países, 481 mezclas de subgénero y país | sello `Label Of Goods`; `stoner-rock` + `RO` | **sin prueba** |
| L3 | Una fila a medias (impar) | la mitad de las listas | `modern-hard-rock`, 33 | **sin prueba** |
| L4 | Unos 30 | 2.269 sellos entre 2 y 30 | `indie-folk` + `CA`, 30 | parcial: «esperados» |
| L5 | 31 a 500 | 34 subgéneros, 37 sellos, 31 medios | `modern-hard-rock` | `listados:5` |
| L6 | 501 a 1.500 | 16 subgéneros, 12 medios, blues | `blues`, 920 | `huecos.cjs:55` |
| L7 | 1.501 a 4.500 | 8 familias, 4 subgéneros | `indiepop`, 4.514 | `gestos.cjs:67` (country) |
| L8 | Más de 10.000 | todas las fechas y los cuatro órdenes | 22.005 | **sin prueba** de bajar, saltar al final y volver |
| L9 | La lista crece mientras se baja | siempre: los años llegan después | country, todos los años | `gestos.cjs:67` |
| L10 | Un fichero de año no llega y la lista queda a medias | — | cortar `f-country-2025.json` | `cortes.cjs` |

## 4. De dónde sale cada foto y qué puede pasarle

| N.º | Caso | Cuántos | Ejemplo | Prueba hoy |
|---|---|---|---|---|
| F1 | Copia propia 2025 (400 y 800 puntos) | 9.684 | `9-lagoons-of-death-it-never-seems-to-end` | `huecos.cjs` |
| F2 | Copia propia 2026 | 8.977 | `smalltape-tangram` | `huecos.cjs` |
| F3 | Copia propia sin original en Cover Art Archive | 1.743 de las anteriores | `hildur-afturabak` | parcial: no se mira su repuesto si falla |
| F4 | Deezer (250, 350, 500; 800 y 1.000 en Grande) | 2.895 | `cabane-comme-on-murmure` | parcial: solo Country, 20 s (`huecos.cjs:93`) |
| F5 | Cover Art Archive directa (250 y 500) | 1 | `gbsr-duo-and-taylor-maclennan-morton-feldman-trios` | `sw.cjs` |
| F6 | Bandcamp en un disco | 0 | — | no hace falta hoy; el código lo admite |
| F7 | Logotipo de sello en Bandcamp | 120 | `Napalm Records` | `estilos:45` |
| F8 | Logotipo de sello en la propia web | 46 | `Atlantic` | `estilos:45` |
| F9 | Mosaico de 4 fotos | 299 sellos, más las listas de fin de año | `Frontiers Music Srl` | parcial: que esté, no que llegue a la vez |
| F10 | Sin foto | 781 (133 son de los 333 que aún no han salido) | `akiko-suwanai-and-evgeni-bozhanov-brahms-the-sonatas-for-piano-and-violin` | `listados:5` |
| F11 | Varios seguidos sin foto | hasta 16 en «todas», 5 en `hardrock` (orden aproximado) | — | **sin prueba** |
| F12 | Foto no cuadrada | 4 de 130 en la muestra (3 %; en el total, entre un 1 y un 8 %) | `hog-eyed-man-across-the-sea`, 800 × 701 | **sin prueba** en listas |
| F13 | La copia de «800» mide menos | 11 de 130 en la muestra; 168 discos apuntados con menos de 800 | `delta-by-the-beach-cold-night-rainy-day`, 431 × 436 | `recorrer/sonda.cjs` la aparta como «solo tenemos una pequeña» |
| F14 | Copia muy pequeña (menos de 400) | 33 | `jingle-jangle-morning-1960-s-us-folk-rock-explosion`, 128 | igual |
| F15 | La misma foto en varios discos | 9 fotos, 20 discos | `dz:85f3652f…`, en 3 | **sin prueba** |
| F16 | La foto da error | no se sabe cuántas hoy | — | `listados:136`, `web.mjs:2919` |
| F17 | Deezer ha retirado la foto y da un dibujo gris | no se sabe | — | parcial: solo en la ficha (`fichas:35`) |
| F18 | La foto tarda mucho o no contesta nunca | — | — | parcial: 1,5 s de Deezer (`huecos.cjs:93`) y 300 ms (`pantallas.cjs`); «nunca», **sin prueba** |
| F19 | Color de la foto mientras llega | lo tienen 18.661; llega a las listas largas en 0 | — | parcial: `web.mjs:2814`, solo al abrir la portada |
| F20 | Foto nítida según la pantalla | rejilla de 190 px × 2,625 = 499 puntos: la de 800 | — | `tamanos:7`, `recarga:45` |
| F21 | Peso de una foto | muestra de 130: la de 400, 12,7 KB de media; la de 800, 39,5 (la mayor, 118) | — | `fluidez.cjs` (simuladas) |
| F22 | El navegador no abre AVIF | — | — | **sin prueba** |

## 5. Lo que dice cada disco

| N.º | Caso | Cuántos | Ejemplo | Prueba hoy |
|---|---|---|---|---|
| D1 | Título de más de 40, 60, 80 y 120 letras | 958 · 191 · 30 · 6 | `sky-fisher-i-hope-you-see-what-i-see-in-you`, 267 letras | **sin prueba** con los de verdad |
| D2 | Una palabra de más de 20 letras (no se puede partir) | 22 | `regretful-lover-gopha-how-to-bypass-the-veil-of-reality-appimage`, 42 | **sin prueba** |
| D3 | Artista de más de 40 letras | 187 (9 de más de 80) | `rufus-wainwright-meryl-streep-…`, 150 | **sin prueba** |
| D4 | Título de 1 o 2 letras | 97 | `natsuki-tamura-and-satoko-fujii-ki` | **sin prueba** |
| D5 | Otros alfabetos | 402 | `ju-sei-mousu` | **sin prueba** en listas |
| D6 | De derecha a izquierda | 14 | `maurice-louca-bariy-fera` | **sin prueba** |
| D7 | Símbolos o emojis | 87 (8 títulos sin ninguna letra ni número) | `crying-chiyo-vs-dont-you-dare-touch-my-galaxy` | **sin prueba** |
| D8 | Sin nota | 17.668, el 79 % | `9-lagoons-of-death-it-never-seems-to-end` | `listados:44` |
| D9 | Nota verde, amarilla, roja | 1.901 · 2.340 · 429 | `lab-rat-lab-rat` | `listados:44` |
| D10 | Nota 10 (dos cifras) | 31 | `greentea-peng-tell-dem-its-sunny` | **sin prueba** |
| D11 | Sin reseñas | 12.465 | `9-lagoons-of-death-it-never-seems-to-end` | `listados:44` |
| D12 | Solo se sabe el mes | 876 | `cigarette-stereo-reikai-avalanche` | `casos:69`, `web.mjs:2737` |
| D13 | Sin ninguna fecha | 0 | — | no hace falta |
| D14 | Aún no ha salido | 333 | `seeker-james-seeker-james-and-the-family-vol-1` | `futuros:8` |
| D15 | Sin sello · sin país · sin subgénero | 4.271 · 3.955 · 3.866 | `akiko-suwanai-and-evgeni-bozhanov-…` | `listados:44` |
| D16 | Con todos los datos (la tarjeta más llena) | 3.362 | `am-i-in-trouble-spectrum` | `listados:44` |
| D17 | Sin foto, nota, sello, país ni género (la más vacía) | 159 | `akiko-suwanai-and-evgeni-bozhanov-…` | **sin prueba** |
| D18 | Directo | 1.080 | `needtobreathe-best-of-the-insiders-4th-edition` | parcial: la marca, no que tape algo |
| D19 | Destacado | 2.960 | `ellen-fullman-and-the-living-earth-show-elemental-view` | `web.mjs:1993` |
| D20 | Con frase de una reseña (cambia el alto en Lista y Grande) | 542 en el índice | `zoe-fitzgerald-carter-chaos-by-design` | `listados:44` |
| D21 | Guardado, con su marca, mientras se baja | lo del usuario | — | `listados:346`, `navegacion:126` |

## 6. Grupos, filtros, orden y búsqueda

| N.º | Caso | Dato real | Prueba hoy |
|---|---|---|---|
| G1 | Por meses, con su título | 25; de 1 a 1.295 | `gestos.cjs:88`, `web.mjs:1750` |
| G2 | Por semanas | 105; de 3 a 305 | `listados:302` |
| G3 | Por días, y los que no tienen día | 726 días; 24 con 3 discos o menos; el 24-dic-2026, uno | `listados:236` |
| G4 | Por años, en un sello | hasta 3 | `casos:20` |
| G5 | Un grupo con un solo disco | 2027-01, `texas-night-crawlers-chasing-the-wind` | **sin prueba** |
| G6 | El primer disco del mes, grande | uno por mes | `estilos:77` |
| G7 | Poner y quitar filtros | miles de mezclas | `combinaciones:27`, al azar |
| G8 | Filtrar con la lista bajada: empieza arriba | | `recorridos:15`, `recorridos:137` |
| G9 | Ordenar la tabla por cada columna | 8 columnas | `navegacion:101`, `listados:64` |
| G10 | Buscar y abrir | | `combinaciones:48`, `recorridos:7` |
| G11 | Tocar tres filtros seguidos antes de que conteste el primero | | parcial: `navegacion:28`, `paseo:46` |

## 7. Lo que se hace con el dedo

| N.º | Caso | Prueba hoy |
|---|---|---|
| M1 | Bajar despacio (1.000 px/s) | `huecos.cjs` |
| M2 | Bajar normal (3.000) | `huecos.cjs`, `fluidez.cjs` |
| M3 | Bajar deprisa (9.000): que no se vea el fondo | parcial: `huecos.cjs` pregunta a la página y no ve el fondo (ver 0.2); `android.cjs` sí, solo en GitHub |
| M4 | **Subir** deprisa | parcial: `gestos.cjs:67` mira alto y trozos, no las fotos |
| M5 | Bajar 20 s seguidos | `huecos.cjs:93` (Country) |
| M6 | Parar en seco tras ir deprisa | parcial: `fluidez.cjs`, a 250 ms, 1 s y 3 s; tope flojo (15 % a 250 ms) |
| M7 | Cambiar de sentido sin levantar el dedo | `gestos.cjs:67` |
| M8 | De un salto al final | `gestos.cjs:97-108`, `listados:282`; sin mirar las fotos |
| M9 | Del final, subir | `gestos.cjs:106`; sin mirar las fotos |
| M10 | Arrastrar la barra lateral | **sin prueba** |
| M11 | Tocar la barra de arriba del iPhone para subir | **sin prueba** |
| M12 | El final de verdad: pie debajo del último disco | `gestos.cjs:97` |
| M13 | Insistir en el final (rebote) 10 s | **sin prueba** |
| M14 | Tocar un disco mientras aún se mueve | parcial: `android.cjs` apunta si se abre sin querer |
| M15 | Deslizar una tira de lado y de arriba abajo | `gestos.cjs:52`; en diagonal, **sin prueba** |
| M16 | Nada se mueve solo | `listados:211`, `gestos.cjs:84-85` |

## 8. Irse, volver y otras formas de usarla

| N.º | Caso | Prueba hoy |
|---|---|---|
| R1 | Abrir un disco y volver: mismo sitio | `navegacion:12`, `recorrer.cjs` |
| R2 | Volver con las fotos ya puestas | `fluidez.cjs`, `pantallas.cjs` |
| R3 | Volver a una lista con 1.500 discos recorridos | `huecos.cjs:55` |
| R4 | Cambiar de sección y volver | `paseo:54` |
| R5 | Recargar arriba | `recarga:9` |
| R6 | Recargar con la lista bajada | `listados:316` (portada); una familia a mitad, **sin prueba** |
| R7 | Volver desde otra web o con el móvil bloqueado un rato | parcial: `recarga:9` |
| R8 | Abrir un enlace directo a una lista filtrada | `pantallas.cjs` |
| R9 | Dejarla abierta y que se publique otra versión | `estilos:62` |
| A1 | Buscar en la página un disco que no se ve | **sin prueba**; hoy no lo encuentra (ver 0.4) |
| A2 | Teclado: tabulador por la lista | `accesible:22`, `web.mjs:2522` |
| A3 | Teclado: Fin, Inicio, avanzar y retroceder página | **sin prueba** |
| A4 | Lector de pantalla: cuántos discos hay y por cuál se va | parcial: el número se anuncia (`web.mjs:3060`); la posición, **sin prueba** |
| A5 | El foco no se pierde si su disco se quita de la página | **sin prueba** (hoy no se quitan) |
| A6 | Contraste y tamaños | `accesible:12`, `estilos:20` |
| A7 | Menos movimiento | parcial: hay pruebas con la opción puesta, ninguna mira la lista |
| A8 | Ampliar con dos dedos | **sin prueba** |
| N1 | Red de 1,6 Mbit/s con fotos lentas | `pantallas.cjs` |
| N2 | Ahorro de datos | `precarga:58`; que la foto siga nítida o no, `web.mjs:2840` |
| N3 | 3G anunciado por el móvil | `precarga:98` |
| N4 | Sin red, con algo guardado | `navegacion:110`, `sw.cjs` |
| N5 | Se va la red mientras se baja, y vuelve | **sin prueba** |
| N6 | Primera visita | `fluidez.cjs`, `huecos.cjs` |
| N7 | Segunda visita, con fotos guardadas | `sw.cjs`, `recorrer.cjs`; bajar deprisa con el guardado puesto, **sin prueba** |
| N8 | Más de 3.000 fotos guardadas (se tiran las viejas) | **sin prueba** |
| N9 | El sitio de las fotos corta por exceso de peticiones (429) | **sin prueba**; en las pruebas ya ha pasado |
| N10 | Memoria del móvil tras recorrer miles de discos | **sin prueba** |

## 9. Lo que comparten lista y ficha

La ficha la escribe otro agente (`web2/FICHAS-CASOS.md`, en su carpeta). Aquí solo lo que la lista le da. «Hoy» es lo que se ha leído en el código.

| N.º | Qué pasa de la lista a la ficha | Hoy | En la nueva | Prueba hoy |
|---|---|---|---|---|
| S1 | La foto que ya se ve | la ficha la pinta otra vez con las mismas direcciones (`portadaHTML`) y la grande entra encima | la lista da la dirección **elegida de verdad** (`currentSrc`), no la teórica: si en la lista salió el repuesto, la ficha empieza por el repuesto | `navegacion:61`, `web.mjs:2814`; con foto de repuesto, **sin prueba** |
| S2 | Los datos ya cargados | título, artista, nota, sello y fecha salen en el acto; falta su fichero (`data/d/<id>.json`) | igual: un objeto con lo que sabe la lista; la ficha no lee la página de la lista | `navegacion:61` |
| S3 | El color de la foto | casi nunca lo hay (ver 0.3) | en los ficheros de las listas, y de ahí a la ficha | **sin prueba** |
| S4 | El sitio de la lista | la lista sigue debajo; se guarda el sitio y solo se mueve si el último disco visto quedó fuera | igual; la lista no se quita ni se rehace al abrir | `navegacion:12`, `web.mjs:1874` |
| S5 | Anterior y siguiente | los ids se sacan de la página (`idsLista()`), también los que aún no se han escrito | salen de **los datos**, en el orden de la lista; también los años que llegan después | `recarga:94`, `web.mjs:591`; pasar del último cargado al año siguiente, **sin prueba** |
| S6 | Pasar 50 discos con las flechas y cerrar | busca la tarjeta del último y la centra | la lista ofrece «ir al disco X» aunque no esté escrito | parcial: `web.mjs:1874`, con pocos pasos |
| S7 | Marcas (guardado, escuchado) puestas en la ficha | se ponen en la tarjeta sin rehacerla | igual | `navegacion:126` |
| S8 | El foco | vuelve a la tarjeta que abrió la ficha | igual; esa tarjeta tiene que existir al cerrar | `web.mjs:3016` |

**Quién hace qué (propuesta).**

- **La animación de abrir y cerrar la empieza una sola pieza: la que cambia de pantalla.** Ni la lista ni la ficha. La lista solo dice cuál es la foto que viaja, y solo esa lleva nombre de animación, en el momento de tocar.
  En el código de esta carpeta no hay ninguna animación de este tipo. Dato que pasa el coordinador, no medido aquí: durante una «View Transition», Chrome entrega los toques a la página entera y no a lo que se toca.
  Por eso: la ficha abre igual sin animación, un toque durante la animación no se pierde (se termina la animación y se atiende) y con «menos movimiento» no hay.
- **La lista pide los datos y la foto grande; la ficha no vuelve a pedirlos.** Cuándo, como hoy (`07b-destinos.js`): con la pantalla quieta 0,2 s, los datos de lo que se ve, hasta 24; al apoyar el dedo, los de ese disco;
  la foto grande, **solo cuando ya están todas las de la lista a la vista**; con mala red o ahorro de datos, solo al tocar. Nunca mientras se baja.
- **La ficha prepara a sus vecinos** (anterior, siguiente y el de después), a los 0,25 s, como hoy.

| N.º | Caso al pasar de una a otra | Prueba hoy |
|---|---|---|
| S9 | Tocar un disco cuya foto de la lista aún no ha llegado | `precarga:117` |
| S10 | Tocar durante la animación de abrir o de cerrar | parcial: `navegacion:136`, `paseo:88`, sin animación |
| S11 | Abrir, girar el móvil y volver | **sin prueba** |
| S12 | Abrir mientras llegan más discos a la lista | **sin prueba** |
| S13 | Recargar con la ficha abierta y volver a la lista | `recarga:94` |
| S14 | Parar tras ir deprisa: todas las fotos a la vista en menos de 1 s | `recorrer.cjs` (`fotos_malas: 0`) |
| S15 | Parar y tocar enseguida: lo que se prepara para la ficha no retrasa las fotos de la lista | parcial: `precarga:65` |

**S14, el límite de 1 s, lo tiene que cumplir la lista nueva.** Datos del coordinador, no medidos aquí: hoy, al parar, las fotos que pasaban se cortan a los 150 ms y las que se ven llegan a los 600-800 ms con 1,5 MB/s;
en máquinas lentas falla en 2 de 480 pasadas (buscar y filtrar por medio, en ordenador, con toque rápido). Con 600-800 ms de 1.000 no queda margen: hay que bajar esa cifra, no subir el límite.
De dónde puede salir el tiempo: no esperar 150 ms para cortar y pedir primero lo que se ve. Ninguna de las dos cosas está probada aquí. Se mide repitiendo justo esos dos casos muchas veces, no una.

## 10. Con qué se decide

La misma prueba, en la misma máquina y seguida, para la web actual y para la nueva. La nueva tiene que cumplir el tope **y** no ser peor que la actual. Manda el Android de GitHub (`movil.yml`); al final, el móvil del usuario.
Los topes que ya existen están en `data/presupuesto_rendimiento.yaml`. Los marcados «propuesto» **no están medidos**: se fijan midiendo primero la web actual.

| Queja o grupo | Con qué se mide | Qué y hasta cuánto | ¿Existe? |
|---|---|---|---|
| Las fotos tardan al abrir | `huecos.cjs`, 18 pantallas | todas las fotos a la vista: `huecos_fotos_al_abrir_ms_max`, 2.500 ms | sí; falta contar las de Deezer |
| … con red mala | `pantallas.cjs` | `pantalla_*_fotos_ms_max`, de 600 a 5.000 ms según la pantalla | sí |
| … en todas las vistas y estilos | `recorrer.cjs` | una foto sin llegar un segundo después de parar: 0 (`fotos_malas`) | sí, por parejas |
| Faltan fotos al bajar | `huecos.cjs` | 2 %, 3 % y 5 % a 1.000, 3.000 y 9.000 px/s; 10 % en 20 s seguidos | sí; falta Deezer en las 18 pantallas |
| Faltan fotos al **subir** | lo mismo, hacia arriba | los mismos topes (propuesto) | **nueva T1** |
| Se ve el fondo amarillo | `android.cjs` (vídeo en un Android) | `android_sin_dibujar_puntos_max`, 5 puntos sobre la misma lista sin código | sí; pide la lista nueva en la misma ejecución |
| … antes de subir nada | contar el fondo en los fotogramas grabados (`web2/prototipo/amarillo.py`) | fotogramas con más de 25 puntos de fondo de más: 0 (propuesto). Hoy no distingue una web de otra con la máquina tranquila: hace falta un aparato lento | **nueva T2**, con borrador |
| El final se vuelve loco | `gestos.cjs:97`, 4 estilos × 4 vistas | 0 finales falsos, 0 saltos en blanco, todos los discos; el alto difiere 15 % como mucho | sí; la nueva, con alto calculado, debería exigir 1 % (propuesto) |
| … insistiendo en el final | 10 s de rebote | 0 cambios de alto y de sitio (propuesto) | **nueva T3** |
| La página cambia de alto o salta | `gestos.cjs:84-85`, `listados:211` | 0 veces; 3 px | sí; `listados:211` usa funciones internas de la web actual: hay que escribirla mirando solo la pantalla |
| El móvil se para | `huecos.cjs`, pausas | `pausas_al_bajar_ms_max`, 500 ms | sí |
| Listas muy largas | `huecos.cjs:55` | 30 fotogramas/s; volver en 700 ms; 4 px | sí, con 1.500; **nueva T4** con 22.005 |
| Fotos en HD | `tamanos:7`, `recarga:45`, `recorrer/sonda.cjs` | la foto elegida tiene al menos los puntos de la pantalla, si existe; 0 borrosas | sí |
| Cada origen de foto | un disco de cada fila del apartado 4 | sale su foto o su repuesto; el que no contesta no retrasa a los demás | **nueva T5** |
| Textos difíciles | los ejemplos del apartado 5, en 4 vistas y 4 estilos | nada se sale, nada se monta, fila del mismo alto | **nueva T6** |
| 0, 1, impar y 33 discos | los ejemplos del apartado 3 | sin huecos ni aire de más | **nueva T7** |
| Volver y recargar | `navegacion:12`, `listados:316`, `recorrer.cjs` | el mismo disco, 12 px como mucho | sí; **nueva T8**, recargar a mitad de una familia |
| Parar y que estén las fotos | `recorrer.cjs`; buscar y filtrar por medio, en ordenador, con toque rápido, repetidos | 1 s, 0 fotos malas en todas las pasadas; se apunta también la peor | sí; **nueva T13**: repetir solo esos dos casos |
| Lista y ficha | `navegacion:12`, `:61`, `:126`, `recarga:94` | sale en el dibujo siguiente; mismo sitio; las flechas siguen toda la lista | sí; **nueva T14**: animación, repuesto, 50 pasos, girar |
| Buscar en la página, teclado, lector | el navegador de verdad | encuentra un disco que no se ve; Fin llega al último; dice «N de M» | **nueva T9**; decide el usuario si «buscar en la página» es obligatorio |
| Girar, cambiar de vista o de estilo | sitio antes y después | el mismo disco a la vista (propuesto) | **nueva T10** |
| Red que se va, fotos cortadas (429), guardado lleno | red apagada a mitad de bajada | al volver la red salen solas; nada queda roto | **nueva T11** |
| Memoria | 20 s seguidos, en el Android | no más que la web actual (propuesto) | **nueva T12** |

**Trampa a evitar.** Muchas pruebas de hoy usan nombres internos de la web actual (`SIN_ESCRIBIR`, `escribirHueco`, `DATOS`, `.hueco`, `#mas`). Con la web nueva no darían un resultado malo: no funcionarían.
Las que decidan tienen que mirar solo lo que ve la persona: discos (`data-id`), fotos y píxeles.
