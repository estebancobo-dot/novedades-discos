# Con qué hacer las listas nuevas

Paso 2 de la tarea N9.706 (2-ene-2027). Los casos y las pruebas están en `web2/CASOS.md`. Esto es una recomendación con medidas, no una lista terminada.

## Recomendación: TanStack Virtual

`@tanstack/virtual-core` 3.22.5, licencia MIT, sin dependencias. Solo están en la página las filas cercanas a lo que se ve; las demás no existen hasta que hacen falta.

**Por qué.** Es la única de las probadas a la que le da igual el largo de la lista: con 2.493 discos y con 22.002 tuvo los mismos elementos en la página (de 449 a 826) y **0 ms de paradas** en las seis medidas.
La web actual se paró unos 3 segundos en total bajando por «todas las fechas». Además es de la misma familia que TanStack Query, que la web ya usa sin problemas para pedir los datos.

**El mayor riesgo.** Quita de la página lo que queda lejos y lo vuelve a poner. Eso ya se hizo una vez, con código propio, y **parpadeaba en el móvil de verdad** (`docs/web.md`, N9.494). Aquí, al subir, no faltó ninguna foto, pero no se ha medido el parpadeo en sí y no hay móvil de verdad.
Por eso lo primero que se construya tiene que ser una sola lista, en el Android de GitHub, antes de hacer las otras 23 pantallas. Si parpadea o sale más amarillo que hoy, se pasa al plan B.

**Plan B: lo que trae el navegador** (`content-visibility` e `IntersectionObserver`), con el sitio exacto de cada trozo puesto desde el principio y sin quitar nada. En Country midió igual que TanStack; en la lista de 22.000 se para 1,9 s en total.
Es más código nuestro, que es justo lo que se quiere evitar.

## Lo medido

Mismo ordenador, mismos discos y fotos de verdad (130 copias propias repetidas; las de Deezer, sustituidas por un gris del mismo peso). Móvil simulado de 412 px, procesador 4 veces más lento, 20 Mbit/s, estilo Fanzine claro, vista Rejilla.
Cuatro bajadas y tres subidas de 9.000 px a 9.000 px/s. **Mediana de 3 vueltas**, empezadas con la máquina tranquila (menos de 2 de carga y ningún otro navegador). «Todo escrito» con 22.002 es una sola vuelta.

| Country, 2.493 discos | Web actual | TanStack | Plan B | Todo escrito |
|---|---|---|---|---|
| Elementos en la página, al abrir → al acabar | 871 → 3.990 | 449 → 826 | 23.820 | 23.820 |
| Sitios mirados con la foto sin llegar | 6,0 % | 0 % | 0 % | 0 % |
| Página parada, en total | 216 ms | 0 | 0 | 0 |
| De un salto al final, con sus fotos | 217 ms | **909 ms** | 905 ms | 905 ms |
| Fotogramas con mucho fondo a la vista | 0 % | 0 % | 0 % | 0 % |

| Todas las fechas, 22.002 discos | Web actual | TanStack | Plan B | Todo escrito |
|---|---|---|---|---|
| Elementos, al abrir → al acabar | 1.100 → 6.483 | 449 → 823 | 30.259 | 210.218 |
| Sitios mirados con la foto sin llegar | 2,8 % | 0 % | 0 % | 3,3 % |
| Página parada, en total | 3.072 ms | 0 | 1.924 ms | 15.849 ms |
| El 5 % de los fotogramas tarda más de | 83 ms | 33 ms | 67 ms | 167 ms |
| Fotogramas con mucho fondo a la vista | 0,4 % | 0 % | 0 % | 49,2 % |

**Lo que estas tablas no dicen:**

- **La comparación con la web actual no es justa del todo.** La prueba solo pinta foto, título, artista y fecha; la web actual lleva además notas, marcas, filtros y cuatro vistas. Sirve para comparar herramientas entre sí, no para prometer esas cifras.
  Por eso no pongo lo que tarda en abrir: la prueba baja un único fichero hecho a propósito.
- **El salto al final sale peor que hoy: 0,9 s contra 0,2 s**, y roza el límite de 1 s. La prueba pide a la vez las fotos de 6.000 px alrededor y las que se ven esperan en la misma cola. Adelantar menos lo mejora a costa de huecos al
  bajar: con 1.500 px, 354 ms de salto y 11,3 % de fotos sin llegar; es **una sola medida con otros programas en marcha**, vale como pista y no como dato. Pedir primero lo que se ve está escrito en la prueba, pero no se ha podido medir limpio.
- En «todas las fechas», el «final» de la web actual no es el de la lista (la página aún mide 48.665 px, y entera serían 3,3 millones), así que no se compara.
- El programa daba de un 7 a un 10 % de «sitios sin disco» a TanStack. Creo que es el aire de 26 px entre filas (26 de cada 300 px, el 8,7 %), que en las otras versiones cae dentro del trozo: en los fotogramas grabados no se ve fondo de más.
- El amarillo no se reproduce aquí con la máquina tranquila en ninguna salvo en «todo escrito». Quise repetirlo con el
  procesador 12 veces más lento para forzarlo y no hubo un rato tranquilo en la máquina: **esa comparación falta**, y es la que de verdad responde a la queja del amarillo.
- La primera versión de la prueba con TanStack se paraba 3 s en Country. Se arregló aislando cada fila (`contain: strict`): la herramienta no lo hace sola, y hay que ponerlo.
- No se ha medido: otras vistas ni estilos, filas de alto distinto (la vista Lista con frase), ordenador, red lenta, ni tirar del dedo en una pantalla de verdad.

## Cómo se usaría para no repetir los fallos de hoy

1. **El alto de cada fila se calcula, no se mide.** La foto es cuadrada y el texto tiene un número fijo de líneas: el alto total se sabe desde el principio y el final no se mueve. Lo que no es fijo (la frase de la vista Lista, la letra del móvil al
   doble) se corta a un número de líneas o se calcula al cambiar la letra. Es lo que ataca «el final se vuelve loco».
2. **Primero las fotos de lo que se ve; después, las de alrededor.** Sin eso no se cumple el segundo de límite al parar o al saltar.
3. **Una sola pieza para la foto**, con sus orígenes y sus repuestos (`CASOS.md`, apartado 4), la misma en lista y en ficha.
4. **El color de cada foto, también en los ficheros de año y de mes**: +5,5 % en Country 2025. Así, si una foto tarda, no se ve un hueco negro ni amarillo.
5. **«Buscar en la página» no encontrará lo que no se ve**, igual que hoy (36 de 2.493 discos al abrir Country). Hay que ofrecer el buscador de la web, y que el usuario diga si le vale.
6. **Teclado y lector de pantalla no vienen hechos**: hay que poner «disco N de M» y no quitar nunca la fila que tiene el foco. La herramienta tiene una opción para conservar filas (`rangeExtractor`); no la he probado.

## Cómo encaja en la ficha

- **En la ficha en sí, no hace falta.** Es una página corta: la foto, datos, críticas. Meterla ahí solo añadiría trabajo. Sí sirve para lo que dentro de ella sea largo: la discografía entera de un artista o una lista de fin de año (hasta 213 discos).
- **Puede bajar dentro de otra caja**, no solo con la página entera: la ficha de hoy es un diálogo con su propia barra. El código lo trae (`observeElementRect`, `observeElementOffset`, `horizontal` para las tiras, `scrollMargin` si hay cosas encima). Yo solo lo
  he probado con la página entera y de arriba abajo.
- **Lo que comparten de verdad es otra cosa**: los datos (TanStack Query, ya en uso), la pieza de la foto y la tabla de destinos (`07b-destinos.js`). La herramienta de la lista no obliga a ninguna para la ficha, ni al revés.
- **Al volver**, la lista sigue debajo y el disco tocado no se ha quitado, así que la foto puede hacer el viaje de vuelta. Si se ha pasado a otro disco con las flechas, primero se lleva la lista a ese disco (`scrollToIndex`) y después se anima.
- **Las flechas salen de la lista de datos**, nunca de lo que hay en la página: con esta herramienta solo habría unos 80 discos.

## Las demás

| Herramienta | Versión y fecha | Licencia | Por qué no |
|---|---|---|---|
| virtua | 0.56.1, 18-dic-2026 | MIT | Hecha para React, Vue, Solid, Svelte y Angular; sin uno de ellos no es oficial. Una sola persona la mantiene y no ha llegado a la 1.0 |
| Solo el navegador, todo escrito | — | — | Con 22.002 discos tarda 5,5 s en abrir y se para 15,8 s |
| `loading="lazy"` del navegador, solo | — | — | Empieza a 1.250 px con 4G y no se puede cambiar; ya dejó huecos aquí |
| @lit-labs/virtualizer | 2.1.1, 11-jul-2025 | BSD-3 | Experimental y sin versiones nuevas en 2026 |
| react-virtuoso · react-window | 4.18.28 · 2.5.9 | MIT | Piden React: otra forma de hacer toda la web |
| Svelte o Preact, solos | 5.64.0 · 11.3.0 | MIT | No arreglan esto: dibujan igual miles de tarjetas (medido el 24-dic, N9.635). Se pueden sumar a TanStack si se quiere; no hace falta |
| virtual-scroller | 1.16.5, 3-dic-2026 | MIT | La mantiene una sola persona; no se ha probado |
| clusterize.js · hyperlist | 2023 · 2019 | MIT | Sin mantenimiento |
| Tabulator | 6.7.1 | MIT | Solo tablas |

TanStack Virtual sacó 54 versiones en 2026 (la última, el 31-dic). Es buena señal de que se cuida y también un aviso: fijar la versión y subirla solo si pasan las pruebas.
Ojo: sin React ni parecido hay que llamar a dos funciones internas (`_didMount`, `_willUpdate`) y definir `process.env`. Funciona en la prueba, pero una versión nueva podría cambiarlas. El fichero principal son 19 KB comprimido, sin reducir.

## Lo que no se sabe

- Cómo va en un móvil de verdad: ni en el del usuario, ni en el Android de GitHub, ni en un iPhone. En el iPhone la propia herramienta retrasa sus cambios mientras el dedo está en la pantalla (lo dice su documentación).
- Si vuelve el parpadeo de N9.494.
- Cuánto crece el tiempo con la tarjeta completa (notas, marcas, las cuatro vistas).
- Cómo se comporta al llegar los años de uno en uno, que es como los sirve hoy la web.
- Si baja de 1 s al parar en un ordenador lento, buscando o filtrando por medio.

## De dónde sale

Consultado el 2-ene-2027: [TanStack Virtual, introducción](https://tanstack.com/virtual/latest/docs/introduction) y [opciones](https://tanstack.com/virtual/latest/docs/api/virtualizer) · [virtua](https://github.com/inokawa/virtua) ·
[content-visibility (MDN)](https://developer.mozilla.org/en-US/docs/Web/CSS/content-visibility) · [carga diferida de fotos (web.dev)](https://web.dev/articles/browser-level-image-lazy-loading) ·
[una lista de 40.000 elementos con content-visibility](https://nolanlawson.com/2024/09/18/improving-rendering-performance-with-css-content-visibility/) (un 45 % mejor, y dice que una lista virtual lo es más, pero pierde la búsqueda en la página) ·
versiones, fechas y licencias: registro de npm.

Para repetirlo: `node web2/prototipo/medir.cjs <actual|tanstack|huecos|nativo> DATOS FOTOS 1 <country|todas>`, y `python3 web2/prototipo/amarillo.py CARPETA` sobre los fotogramas. El prototipo es de usar y tirar.
