# Con qué hacer las fichas nuevas

Los casos, el contrato con las listas y las pruebas que deciden están en `web2/FICHAS-CASOS.md`. Esto es una recomendación con medidas; no hay fichas terminadas.

## Recomendación: lo que ya trae el navegador, sin herramienta de páginas

Una sola página, como ahora, y dentro cuatro piezas:

1. **Una plantilla fija** para el disco y otra para el artista. Se escribe una vez al entrar y ya no se borra: al abrir un disco cambian los textos y las fotos, y cada parte se escribe una sola vez, cuando llega.
2. **No usar la ventana modal del navegador** (`showModal`). La ficha es una capa encima, ya colocada de antes. La lista se aparta del teclado y del lector justo después de pintarla.
3. **La portada viaja con Web Animations** (`element.animate`): se mueve la propia foto de la ficha, desde donde estaba en la lista.
4. **Un solo encargado de bajar datos y fotos**, compartido con las listas: lo que se toca pasa delante y corta lo demás. Para los datos sigue TanStack Query, que ya está en la web.

**La razón principal.** Con la ventana de hoy, casi todo el tiempo de abrir no es escribir la ficha: es que el navegador aparta todo lo que hay debajo, y cuanto más larga es la lista, más tarda. Una herramienta nueva no quita eso; no usar esa ventana, sí.

**El mayor riesgo.** La ventana del navegador da gratis cosas que habrá que hacer y probar a mano: que el tabulador no salga a la lista, Escape, que el lector de pantalla no lea lo de debajo, devolver el foco y el «atrás» de Android.
Si se hace mal, la ficha abre antes pero quien usa teclado o lector sale perdiendo. Por eso N9 y N10 de `FICHAS-CASOS.md` deben existir antes de sustituir nada.

## Lo medido

Móvil simulado de 412 px con el procesador cuatro veces más lento, en esta máquina. Las cifras sirven para comparar entre sí, no para prometerlas en un móvil.

### Qué cuesta cada pieza (`web2/fichas/piezas.cjs`)

La portada de la web actual debajo, y la ficha entera de «Sable, Fable» dentro. Milisegundos desde que se manda abrir hasta que está pintada, según los elementos que haya en la página. Mediana de 5 a 7 veces.

| Forma de abrir | 1.959 elementos | 2.763 | 6.505 |
|---|---|---|---|
| Ventana modal, **vacía** | 69 | 110 | 173 |
| Ventana modal, escribiendo la ficha entera (como hoy) | 91 | 125 | 217 |
| Ventana no modal, ya escrita | 54 | 59 | 71 |
| Capa encima, escribiendo la ficha entera | 54 | 56 | 72 |
| **Plantilla ya colocada: cambiar textos y enseñarla** | **33** | **36** | **50** |
| … y apartar la lista a la vez | 93 | 128 | 218 |
| … y apartar la lista **después** de pintar | 40 | 41 | 39 |

- Apartar la lista después no lo hace gratis: el trabajo cae en el fotograma siguiente (50 ms con 2.763 elementos, 126 con 6.505), y al cerrar cuesta 80 y 164. Baja si la lista tiene menos elementos.
- Esconder la lista de otras maneras (`visibility`, `content-visibility`) no salió mejor: 109 y 89 ms al cerrar con 2.763.

### Del dedo a la pantalla (`web2/fichas/medir.cjs`)

Primera visita, 60 ms de espera y 1,5 MB/s. Cinco discos de la lista por pasada y **dos pasadas** alternadas con la máquina tranquila; se dan las dos medianas. Las fotos las sirve esta máquina, con el peso y la espera de las de verdad.

| Mirando la lista 2,5 s y el disco 1,5 s | Web actual | Maqueta, sin viaje | Maqueta, viaje (Web Animations) | Maqueta, View Transitions | Maqueta, una página por disco |
|---|---|---|---|---|---|
| Disco: título y foto a la vista | 173 · 168 | 62 · 61 | 83 · 81 | 102 · 110 | 239 · 258 |
| Artista: nombre y foto a la vista | 182 · 178 | 34 · 44 | 37 · 53 | 48 · 47 | 33 · 32 |
| Fotograma más largo (0: ninguno de más de 50 ms) | 138 · 127 | 0 · 0 | 0 · 0 | 0 · 60 | 0 · 0 |
| «Atrás» a mitad del viaje, atendido | 10 de 10 (sin viaje) | 10 de 10 | 10 de 10 | 10 de 10 | sin medir |

| Tocando casi sin mirar (0,3 s y 0,15 s) | Web actual | Maqueta, viaje | … con la foto del artista en el fichero del disco | … sin cortar lo que venía de camino |
|---|---|---|---|---|
| Disco: título a la vista | 170 · 242 | @T1@ | @T2@ | @T3@ |
| Artista: **foto** a la vista | 265 · 275 | @F1@ | @F2@ | @F3@ |

**Lo que estas tablas no dicen:**

- **La comparación con la web actual no es justa.** La maqueta tiene menos elementos (838 contra 1.100) y le faltan notas, botones, enlaces, estilos y la mitad de las partes. Al completarla subirá. Sirve para comparar las cuatro maneras entre sí.
- **No se ha reproducido aquí la foto vacía del artista** en la web actual: con fotos servidas desde la misma máquina llega en menos de 0,3 s. Con el servidor de fuera y una red peor puede ser otra cosa; el código sí explica por qué pasa.
- **Meter la foto del artista en el fichero del disco no ha demostrado ganar tiempo.** Las dos columnas se solapan. Tiene sentido con redes lentas, que no se han medido.
- **Cortar lo que venía de camino sí importa**, y mucho: sin eso la foto del artista tardó más que en la web actual. Preparar por adelantado sin orden empeora las cosas.
- En la maqueta, 2 de cada 5 artistas salen sin foto: no tiene los repuestos de la web actual (portada del último disco, inicial). Sus medianas son solo de los que sí la tienen.
- La web actual medida es la de esta carpeta. La carpeta principal ya lleva una transición con View Transitions, **sin medir aquí**.
- Unas pasadas anteriores salieron con la maqueta mal colocada o con la máquina muy cargada por otros trabajos, y se han descartado.

## Por qué no las demás

Versiones y licencias, del registro de npm el 2-ene-2027.

| Opción | Versión | Licencia | Por qué no, o cuándo sí |
|---|---|---|---|
| View Transitions en la misma página | del navegador | — | **Plan B para el viaje.** Funciona en Chrome 111, Safari 18 y Firefox 144 o posteriores. Añadió unos 20-30 ms y a veces un fotograma largo. Mientras prepara el cambio, la norma manda los toques a la página entera; con la maqueta no se perdió ninguno en esta versión de Chrome, pero hay que terminarla a mano al tocar |
| View Transitions de una sola parte (`element.startViewTransition`) | del navegador | — | Solo Chrome 147 o posterior; ni Safari ni Firefox |
| Una página por disco, con transición entre páginas | del navegador | — | Chrome 126, Safari 18.2, Firefox 162. Tardó el triple en abrir, porque cada vez se carga una página nueva. Se pierde la lista que queda debajo y hay que rehacerla al volver |
| Páginas preparadas por el navegador (Speculation Rules) | del navegador | — | Chrome y, desde el 14-dic-2026, Safari 27.3, que solo baja la página y no la prepara entera. Firefox, no. En móvil, Chrome prepara enteras como mucho 2 al acercarse o tocar, y ninguna con ahorro de datos |
| Astro (páginas escritas de antemano) | 7.5.8 | MIT | Lo mismo que una página por disco. Además, la ficha de «Sable, Fable» son 40 KB escrita entera, y GitHub Pages admite 1 GB: con 22.338 discos no cabrían si todas pesaran así. Exige un paso de montaje |
| Lit | 3.3.3 (may-2026) | BSD-3 | Cambia solo lo que cambia, y no exige paso de montaje. **Sería la primera en entrar** si escribir las partes a mano se complica. No quita el coste principal y no se ha medido |
| Preact | 11.3.0 | MIT | Vale sin paso de montaje. Ya se midió aquí que solo, no mejora nada |
| Svelte | 5.64.0 | MIT | Lo mismo, y necesita compilador |
| Swup | 4.10.0 | MIT | Cambia páginas enteras pidiéndolas al servidor: no es este caso |
| Barba | 2.10.3 (ago-2024) | MIT | Sin versiones nuevas en dos años |
| Motion | 15.1.0 | MIT | Una sola foto que se mueve no necesita una biblioteca de animaciones |

`docs/web.md` ya descartaba «la ficha como página aparte», Astro y preparar páginas. Lo medido va en la misma dirección. Cambia un motivo: Safari ya tiene una parte de Speculation Rules.

## ¿Sirve para las listas y las fichas?

Sí, porque se reparten el trabajo. El documento de las listas recomienda TanStack Virtual para la lista. Para la ficha no hace falta, salvo en la discografía entera de un artista (hasta 1.957 discos).
Y se ayudan: allí la página se quedó entre 449 y 826 elementos, y aquí se ve que con menos elementos la ficha abre y cierra antes.
Lo compartido son tres piezas propias y pequeñas: el cambio de pantalla, el encargado de bajar y la foto con sus repuestos.

## Lo que no se sabe

- Cómo va en un móvil de verdad: ni en el del usuario, ni en el Android de GitHub, ni en un iPhone. Aquí no hay tarjeta gráfica, que es lo que mueve las animaciones.
- Cuánto sube al añadir todas las partes de la ficha, los cuatro estilos y el fondo de color.
- Cómo lee la capa un lector de pantalla de verdad.
- Si el trabajo de apartar la lista se nota durante el viaje en un móvil lento.
- El gesto de «atrás» de Android con la ficha sin ventana modal.
- El viaje de vuelta al cerrar: la maqueta no lo hace, así que **no está medido**.
- La foto de 1.200 px sobre la grande: la maqueta no la pide. Sus 1-4 s dependen del servidor de fuera y ninguna de estas herramientas los baja; solo se puede pedir antes o guardar más copias propias.

## El orden que propongo

1. Adaptar las pruebas para que sirvan a las dos webs, y añadir N1, N2, N4, N5 y N9.
2. La capa, el cambio de pantalla y el encargado de bajar, con **una** ficha de disco completa. Pasarla por el Android de GitHub antes de seguir.
3. Si en el Android la foto viaja peor con Web Animations que con View Transitions, se cambia solo esa pieza.
4. El resto de partes y la ficha del artista, con N7 delante para no olvidar casos.

## Repetirlo

```
NODE_PATH=$(npm root -g) node web2/fichas/piezas.cjs site --veces 7 [--quitar 0.85 | --repetir 2]
NODE_PATH=$(npm root -g) node web2/fichas/medir.cjs --web actual|nada|viaje|transicion|paginas [--espera 300 --mirar 150] [--foto_en_disco 1] [--cortar 0]
```

## De dónde sale

Consultado el 2-ene-2027.

- View Transitions: [en la misma página](https://developer.chrome.com/docs/web-platform/view-transitions/same-document) · [entre páginas](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document) · [de una parte](https://developer.chrome.com/blog/element-scoped-view-transitions) · [norma: toques mientras se prepara](https://drafts.csswg.org/css-view-transitions-1/) · [Safari](https://webkit.org/blog/16967/two-lines-of-cross-document-view-transitions-code-you-can-use-on-every-website-today/)
- Preparar páginas: [Speculation Rules](https://developer.mozilla.org/en-US/docs/Web/API/Speculation_Rules_API) · [límites de Chrome](https://developer.chrome.com/docs/web-platform/prerender-pages) · [Safari 27.3](https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes)
- [Web Animations, en todos los navegadores desde marzo de 2020](https://developer.mozilla.org/en-US/docs/Web/API/Element/animate) · [qué hace una ventana modal con lo de debajo](https://html.spec.whatwg.org/multipage/interaction.html)
- Qué navegador admite cada cosa: [datos de compatibilidad de MDN](https://github.com/mdn/browser-compat-data)
- [Lit](https://lit.dev/docs/) · [Preact sin montaje](https://preactjs.com/guide/v10/no-build-workflows/) · [Svelte](https://svelte.dev/docs/svelte/overview) · [Astro](https://docs.astro.build/en/guides/view-transitions/) · [límites de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
