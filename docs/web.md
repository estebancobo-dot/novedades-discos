# La web: cómo funciona, qué se probó y cómo se mide

Rehecho el 22-dic-2026 leyendo el código entero. Lo que falta está en `docs/tareas.md`. Los análisis anteriores están en el historial de git
(`git show 1c9cdc9c5:docs/web.md`). Si algo cambia, se corrige aquí: no se añade otra sección con fecha.

### Qué es
Web estática en GitHub Pages: HTML, CSS y JavaScript sin framework ni compilación. `scraper/web/` lee el catálogo y escribe los ficheros; el navegador pide solo los que necesita. Sin cuentas ni
servidor: lo personal se guarda en el propio navegador (`localStorage`, prefijo `nd:`).

| Pieza | Qué hace |
|---|---|
| `site/index.html` | Estructura, muestra de las primeras 6 tarjetas ya escrita, y precarga de los datos que tocan |
| `site/js/01-base.js` | Estado, direcciones, textos, cómo se escribe una portada |
| `02-portadas.js` | Cuándo se pide cada foto; guardar y devolver una pantalla ya vista |
| `03-listado.js` | Novedades, tarjetas, Géneros, Mi música |
| `04-vistas.js` | Tabla, Próximos, Lo mejor, listas de fin de año |
| `05-artista.js` · `07-ficha.js` | Página de artista · ficha de disco |
| `00-tanstack-query.js` | TanStack Query 5.108.11 (MIT, sin tocar): pide cada fichero de datos una sola vez y lo guarda |
| `06-busqueda-datos.js` | Dirección ↔ filtros, buscador, panel de filtros, descarga de datos por trozos (`pedirDatos`, `tengo`) |
| `07b-destinos.js` | Adónde lleva cada cosa que se toca y cómo se prepara antes |
| `08-arranque.js` | Todos los botones, arranque, «atrás», foto de la pantalla para recargar |
| `09-novedades-artistas.js` | Avisos (datos antiguos, discos nuevos de tus artistas), pegar una lista de artistas |
| `site/sw.js` | Caché en el móvil (versión 21) |

Los 11 ficheros son scripts normales con `defer` y comparten variables globales: el orden importa (no son módulos). Al publicar, `scripts/comprimir_codigo.sh` (esbuild) les quita comentarios: 146 → 93 KB.

### Datos que pide (22-dic: 18.362 discos)
- `data/inicio.json`: 1.497 discos, 133 KB comprimido (tope 150, X160). `inicio_resto.json`: el resto de los primeros meses.
- `data/anio/<año>.json`, en un proceso aparte (Worker) y por trozos de 250 para no parar la pantalla. Solo se pide al llegar bajando o con un filtro que lo necesita.
- `data/top/<año>-<familia>.json` (Lo mejor), `data/buscar/<trozo>.json`, `data/genero/<género>-<año>.json` y `<género>-reciente.json` (sus últimos meses: lo primero que se baja), `data/listas/<año>.json` (índice), `data/listas/<año>-<lista>.json` y `<año>-suma[-<familia>].json`.
- `data/d/<id>.json`, unos 2 KB: la ficha entera con «Parecidos».
- `data/artistas/<clave>.json` + `data/base.json`: abrir un artista directo no pide el índice (antes 1.956 KB, ahora unos 145).
- También se publican `d/<id>.html` y `a/<clave>.html` (para compartir y buscadores), `sitemap.xml`, RSS y calendarios `.ics`.

### Pantallas
- Cada pantalla sirve a un caso de uso de `data/modelo.yaml` (tabla en `docs/requisitos.md`). Si no ayuda a ninguno, no se añade.
- **Cabecera** (N9.613), en móvil una fila: nombre, lupa y Filtros. En un artista, un género, un sello o una búsqueda: «←», dónde estás, lupa y Filtros (`paginaActual()`); lo que dice el título no se repite como chip.
  El campo de buscar se abre con la lupa y ocupa la fila. Debajo, géneros, número, orden y vista (`ponerMandos`). **Al bajar se esconde entera y al subir vuelve con el dedo** (`moverCab`, N9.696): nada fijo encima de una lista. En un artista, en el móvil, y en un disco queda la barra con «←». No añadir filas (`listados.spec.cjs`).
  En el ordenador cabe además el buscador. Sin pasos detrás, «←» sube: de un género a Géneros, de un sello a Sellos.
  Cinco destinos: Novedades, Lo mejor, Explorar (géneros y sellos), Próximos, Mi música. Barra inferior por debajo de 760 px; dentro de la cabecera desde ahí.
- **Navegación** (N9.616, N9.636; mensajes 545 y 546; `01-base.js`, `NAV` y `mostrar()`, la única puerta para cambiar de pantalla). Dos direcciones. *Hacia dentro*: lista → disco → otro disco → artista; cada uno es un paso y «atrás» (la flecha de la web y la del móvil) deshace
  uno, con sus filtros, el mismo disco a la misma altura y lo leído de la ficha. *Hacia los lados*: el menú, visible también en un disco y en un artista, con la sección de la que cuelgan marcada. **Cada sección guarda su lista, sus filtros y su sitio y no se los pasa a las demás**; tocar la que ya está abierta cierra lo de dentro y, si no hay nada, sube arriba. Un filtro nuevo es un paso y empieza arriba.
  Filtros, leyenda y foto ampliada son capas (`abrirCapa`): atrás las cierra. Todo sobrevive a recargar (`sessionStorage`, `nd:nav`). Sin fundidos: el cambio es en un fotograma. Lo prueba `paseo.spec.cjs`: paseos largos al azar, siempre los mismos; antes fallaban 18 de 71 vueltas.
- **Novedades**: el disco de la semana a todo el ancho y, en filas que se deslizan, tus artistas, esta semana, mejores notas del mes, imprescindibles, poco conocidos, a seguir, sellos, próximos y semanas anteriores.
  Con filtros: por meses, o por días si el tramo es de 31 días o menos, con su alto entero desde el principio (N9.688). Cuatro vistas, iguales en todas las pantallas (N9.645):
  **Rejilla**, para hojear: título, artista, nota, fecha y nº de reseñas si cabe. **Grande** y **Lista**, para decidir: además género, sello, país y la frase de la mejor reseña. **Tabla**, para comparar: columnas que se ordenan (con el puesto en «Lo mejor»); en móvil, dos líneas. Es el reparto habitual: [tarjetas, listas y tablas](https://smart-interface-design-patterns.com/articles/cards-vs-lists-vs-tables-vs-data-grids/), [Discogs](https://support.discogs.com/hc/en-us/articles/360003622014-How-To-Browse-Search-In-The-Database).
- **Lo mejor**: año (100), mes (50) y semana (20), un disco por artista. Nota = (nota × n + 7 × 2) / (n + 2), para que una sola reseña no gane. La semana y el mes abren en el último periodo con reseñas. **Listas** (N9.643): la suma de todas las del año y, debajo, cada una por su clase (`data/listas_fin_de_anio.yaml`); con un género arriba, su suma y sus listas. Cada lista es una página: los discos nuestros con portada y los demás en filas. AllMusic está cerrada a programas: de ella solo llega su lista general, por la recopilación.
  Debajo, las listas de cada medio y «tal día como hoy».
- **Próximos**: calendario o los 30 más esperados. Lo que no ha salido solo está aquí y, marcado, en artista, sello, buscador y Mi música (`conFuturos`). **Géneros**: lista con recuentos; abrir uno enseña todas las fechas sin bajar los años enteros.
- **Mi música**: primero lo guardado (para escuchar, favoritos, escuchados) y detrás los artistas seguidos y sus otros discos; copia en fichero y pegar una lista de artistas.
- **Ficha** (ventana `<dialog>`): un botón principal, «Escuchar en Tidal» (mensaje 545) o en el servicio que se elija; si no se conoce la dirección del disco, su búsqueda, con una lupa; portada ampliable, datos etiqueta → valor, nota con palabra, Escuchar y Comprar, guardar, críticas (6 visibles, con filtro si hay 3 notas), canciones con la más
  escuchada, más del artista, parecidos con su motivo, compartir, calendario y avisar de un error (abre un aviso en GitHub).
- **Artista** (N9.642): solo lo que tenemos (mensaje 552); el resto no sale ni pide fotos: un botón abre otra pantalla (`?dtipo=`) con buscador, tipos y orden; canciones, biografía, miembros, parecidos, datos y fuentes. En disco y artista cada parte sale de `parte()`: título, 40 px entre partes y nada si no hay datos (N9.641).
  Mismo esquema (N9.598): barra «← nombre», foto, nombre, botones y pestañas (`ponerSaltos`, N9.639) que se quedan arriba, marcan la parte que se lee y bajan a ella: no esconden nada, y la de una parte sin datos no sale; en el móvil el buscador se abre con la lupa.
- **Géneros y Sellos**: dos índices con un botón para cada uno (`?generos=1`, `?generos=sellos`). Los sellos salen de `data/nombres.json`; las formas de escribir el mismo se juntan con `data/sellos.yaml` (N9.490). **Página del sello** (N9.617, N9.644), con el esquema del artista: logotipo (o cuatro portadas), país, año, web; pestañas: lo mejor, próximos, artistas, datos (texto, fundadores, dueño, sus sellos, redes) y discos. Lo que no se sabe no sale. La ficha es `data/sello/<n>.json` (fase `sellos`). Ventas, no: no hay fuente gratuita.
- **Buscador** (N9.491): hasta 8 sugerencias en grupos (artistas, discos, canciones, sellos), lo más conocido primero; tolera erratas y busca en todos los años. Al tocarlo pide `data/nombres.json` (175 KB comprimido); `data/titulos.json` (157 KB) solo si nada casa. Lista fija de búsquedas: `tests/e2e/busquedas.json` (X312). Un sello se abre con su trozo de `data/buscar/`. Las canciones están en `data/canciones/<clave>.json`, las 400 más oídas por clave (N9.563); no toleran erratas.
- **Filtros** (N9.614): siete líneas plegadas (ordenar, género, fechas, nota y reseñas, sello, país, reseñado por), cada una con lo elegido al lado y una abierta cada vez; abajo, fijos, «Borrar todo» y «Ver N discos». Todo va en la dirección. La vista, solo en la barra del listado.
- **Aspecto** (N9.630; botón de la paleta): estilo (`data-estilo`: Revista, Vinilo, Escenario, Fanzine), tema, idioma, suscribirse y fecha de publicación. Cada estilo es una lista de colores (`--c-` claro, `--o-` oscuro), letra y forma al principio de `styles.css`. **Letra y color de cada dato** (mensaje 553), igual en toda la web: título, letra del estilo y `--tinta`; artista, `--tinta-media`; género, `--segundo`; fecha, reseñas y sello, `--tinta-suave`; frase de una reseña, `--cita` en cursiva; enlaces y botones, `--acento`. Cuatro fondos: `--cab`, `--fondo`, `--superficie`, `--hoja` (lo que se abre encima); ninguno blanco ni negro planos. Cabecera de disco, artista y protagonista: su foto desenfocada sobre `--cab`. Contrastes y 14 tamaños de letra: `tests/test_estilos.py`. **Controles** (N9.638): un solo aspecto para todos los desplegables, lo elegido siempre en tinta, 8 px entre controles y 16 hasta el contenido; el recuadro del foco solo con teclado (`.con-teclado`) y `:hover` solo con ratón.
- **Versión** (N9.632): `site/version.json` lo escribe `scraper.web --publicada` al publicar; la web lo mira al abrir y al volver, y si hay otra ofrece «Actualizar».

### Cómo se cargan las portadas
1. `portadaHTML` (01-base.js, `00b-imagenes.js`) pone la dirección y los tamaños: copia de Cover Art Archive 400/800, copia de revistas 200/600, Deezer 250/350/500 en WebP. Solo 4 servidores permitidos (`data/imagenes.yaml`); una portada de revista sin copia propia no se pide.
2. Cada foto se pide unas tres pantallas antes: lo avisa el navegador (`CERCA`, IntersectionObserver por bloques, `02-portadas.js`) y él decide el orden, primero las que se ven. Mientras se baja, los trozos que vienen se montan fuera de la página, una sola vez, y se piden sus fotos (`adelantar`, 15.000 px, 20 a la vez sin contar las de Deezer). Las de «por si acaso» van aparte, seis a la vez. Siempre la foto que se va a enseñar, nunca otra más pequeña (mensaje 535).
   Hasta el 1-ene se recorría la página con cada foto que llegaba y se calculaban pantallas enteras en cada pausa del dedo: eso paraba el móvil y, **aunque la foto hubiera llegado, no daba tiempo a dibujarla** (N9.705). Lo vigilan `huecos.cjs` (18 pantallas a 1.000, 3.000 y 9.000 px/s) y `movil.yml`.
3. Las tarjetas no se quitan al bajar. Hasta 400 imágenes se reutilizan entre pantallas.
4. Mientras llega se ve el color medio (`tono`), solo si hay copia propia. En la segunda visita, las propias salen de la caché del móvil (`sw.js`, tope 3.000).
5. Al recargar o volver desde otra web sigue en pantalla lo de antes hasta que la página nueva está en su sitio y con sus fotos (0,9 s como mucho): hoja `espera.css` con `blocking="render"`, que `sw.js` tarda en dar y el guion de `index.html` quita. `sw.js` guarda también las fotos de Cover Art Archive: sin eso, un solo disco sin copiar hacía esperar a toda la pantalla (136 ms en lugar de 900). Ocultar la página no sirve: deja un fotograma en blanco. Sin trabajador de la web sale la última pantalla guardada (`nd:foto`).

### Preparar antes de tocar (mensaje 693, 27-dic)
Todo `data/*.json` pasa por TanStack Query: un fichero bajado no se pide otra vez mientras la web está abierta (antes, nueve cachés a mano). `DESTINOS` (07b) es la única tabla de qué se toca y adónde lleva;
la usan el toque y la preparación. Con la pantalla quieta 0,2 s se preparan hasta 24 destinos a la vista (disco, artista, sello, género pequeño, lista, pestañas): sus datos y sus primeras fotos, hechas con las
mismas piezas que la pantalla. Lo que pesa (un género grande, un mes), al acercar el dedo. Con mala red o ahorro de datos, solo al tocar. Un enlace nuevo sin destino pone en rojo `precarga.spec.cjs`;
`enlaces.cjs` mide los 32 enlaces como una persona. Descartados: ForesightJS (en táctil da lo que ya da el navegador), quicklink e instant.page (solo páginas enteras).

### Reglas de diseño que se siguen
- Letra de 13 px o más; controles de 44 px con pantalla táctil, nunca menos de 24; contraste 4,5:1 en texto y 3:1 en bordes de campos (`--borde-campo`); foco visible de 2 px.
- Nota: verde desde 8, amarilla de 6 a 7,9, roja por debajo de 6; siempre con número y palabra, nunca solo color.
- El primer disco empieza antes del 45 % de la pantalla (X2). Título a 2 líneas con altura reservada. Portadas: lista 88 px, parecidos 112, más del artista 160, discografía 64, foto de artista 144.
- «Ver N discos» en el botón de Filtros. Una pantalla vacía dice por qué y ofrece salida. «Atrás» deshace un paso cada vez y devuelve la posición.
- Lo que cambia sin recargar se anuncia a los lectores de pantalla (`#vivo`); el foco vuelve a la tarjeta al cerrar la ficha; se respeta «menos movimiento»; títulos en inglés con `lang="en"`.
- Tema: el del móvil, o claro u oscuro elegido en Aspecto (`nd:tema`; el estilo, `nd:estilo`). `ponerTema` y `ponerEstilo` están en `index.html` para que no haya destello.

### Límites del alojamiento
GitHub Pages: 1 GB de sitio y 100 GB al mes orientativos, caché fija de 10 minutos, sin cabeceras propias. **El 22-dic la validación midió 779 MB, el 73 %** (el documento anterior anotaba 422 MB el 21-dic; no se ha mirado por qué sube tanto); la validación avisa al 70 % y
falla al 90 %. Cloudflare Pages gratis no vale: 20.000 ficheros como máximo y hay más de 75.000.

### Trampas (para no volver a caer)
- **GitHub Pages corta a quien pide demasiado seguido** (429, «Rate limit exceeded»; no publica la cifra). Le pasó a la prueba de pantallas el 22-dic tras 40 pantallas en 40 s sin guardar nada. Un visitante pide
  de 14 a 31 ficheros por pantalla. Las pruebas contra la web publicada piden cada fichero una vez (`tests/e2e/pantallas/web.cjs`).
- El indicador oficial de saltos (CLS) **no ve el parpadeo**: hay que mirar fotogramas y contar imágenes quitadas y repetidas.
- El Lighthouse simulado dice 3,0-4,1 s donde lo observado es 0,3-0,6 s: no perseguir esa cifra.
- Un artista cuyo nombre no tiene letras latinas entraba en bucle; se guarda `null` para no volver a pedirlo.
- La versión del cascarón va en `?v=<hash>`: cambiar un fichero sin regenerar deja la caché vieja.
- `HOY` es el día del móvil (N9.118); la fecha de los datos es `FECHA_DATOS`. Con más de 90 días de diferencia manda la de los datos (reloj mal puesto). En `web.mjs` el reloj se pone en el día de los datos.
- Un fichero que no baja se apunta en `FALLOS` (N9.533): cuenta como ya mirado, se avisa si afecta a lo que se ve y «Reintentar» lo borra. No guardar nunca una lista vacía por un fallo.

### Lo que se probó sobre fluidez y carga, con cifras
| Qué | Resultado | Decisión |
|---|---|---|
| Arreglar la muestra inicial (portadas `dz:` rotas, 13-dic) | Primera imagen 2,74 → 0,58 s en 4G; 8,06 → 1,98 s en 3G | Se queda; hay prueba |
| Reutilizar las imágenes al volver | De 154 recreadas a 0 | Se queda |
| Portada de la ficha reutilizada de la tarjeta | 276 → 169 ms | Se queda |
| Ficha en un solo fichero | 131 → 46 KB, luego unos 2 KB | Se queda |
| Banda de carga estrecha (40 %) + espera de 150 ms + cancelar | Bajó de 3.088 a 792 KB al deslizar deprisa, pero a ritmo normal quedaban huecos: 133-400 ms, 15-31 % sin pintar | **No sirvió**: «va peor que antes». Banda ancha sin espera → 0 ms |
| Carga perezosa del navegador sola | 6 de 6 visibles sin pintar a 250 ms; 36-46 peticiones, 2,2-2,6 MB, 83-87 % fuera de pantalla | No sirvió entonces; el 22-dic, con otras medidas, igualó a la propia y es la que se usa |
| Quitar las tarjetas lejanas («ventana») | 2.214 → 1.438 elementos | **No sirvió**: parpadeo en el móvil real. Quitada (N9.494) |
| `content-visibility` en las semanas | Reservaba 700 px y ocupan varios miles: saltos | **No sirvió**. Solo en reseñas y discografía larga |
| Prioridad baja fija en las portadas | La última visible se quedaba al final de la cola | Quitada (N9.500) |
| Bajar los años «por si acaso» al deslizar | Competía con las fotos | Quitado (N9.482) |
| Cerrar la ficha | Saltaba 355 px y rehacía 99 → 30 → 99 tarjetas, 400 ms de destello | Ya no repinta |
| Años en un proceso aparte, por trozos | Antes paraban la pantalla 54-90 ms | Se queda |
| «Todas» sin esperar a los años | Antes 5,7 s | Se queda (N9.488); falta medirlo otra vez |
| Tamaños de Deezer | JPG 250/350/500/1000 px = 24/39/68/188 KB; WebP pesa 41-46 % menos; AVIF da error 403 | WebP |
| Copia propia frente a Deezer | 252 ms frente a 688 ms de mediana | Copiar desde Cover Art Archive (N9.503): Deezer no permite copias |
| Android entero en GitHub (`movil.yml`, 1-ene): graba la pantalla y cuenta lo que queda sin dibujar | La portada publicada, más de un cuarto vacío el 7-30 % del tiempo a ritmo normal; los mismos discos sin nuestro código, 0,3-17 % según la máquina | Se usa para comparar dos versiones en la misma máquina, no como cifra suelta: no tiene tarjeta gráfica y a toda prisa se queda en blanco hasta una página vacía de código |
| Peso y formato de las fotos (AVIF, WebP, JPG, 500 y 800 px) en ese Android | Igual con todos | No era la causa: se quedan en HD |
| Pedir las fotos según lo deprisa que llegan (1-ene) | Portada, de 0-2 a 8 % sin pintar a 9.000 px/s | **No sirvió**, retirado el mismo día |
| `contain` en las filas que se deslizan | Pausas largas al bajar por la portada, de 2.613 a 925 ms (procesador ×6) | Se queda |
| JavaScript | Dibujar la lista 26-53 ms; filtrar 7.125 discos, casi 0 (móvil frenado ×4) | No es el cuello al filtrar; al bajar sí lo era (N9.705) |

**Lección**: cada mejora medida en un solo caso (deslizar a tope) estropeó el normal. Medir siempre a ritmo normal, con red lenta y también con copias propias.

### Qué se mide solo
En cada subida: `web.mjs` en tres partes, `fluidez.cjs` tres veces, `vitales.cjs` (tiempos + axe en portada, ficha y artista) y WebKit informativo. Tras publicar: `publicada.cjs` y `rendimiento.cjs` (primera visita con móvil lento y artista directo) contra la web real.
Con Playwright Test (`pantallas/`), en dos idiomas y tres tamaños: cada pantalla en sus cuatro vistas, contraste, tamaños y foco con axe-core (`accesible.spec.cjs`) y las funciones que nadie más usa (`funciones.spec.cjs`).
Un guion que no lance nadie pone `tests/test_workflow.py` en rojo.

### Decisiones: lo adoptado de otras webs
Nota en caja con palabra y barra (Metacritic); datos etiqueta → valor (AllMusic); orden por fama y listas de medios por año (AOTY); reseñas a 6 y listas a 5 plegadas; Escuchar y Comprar antes de la crítica
(de 3.500 a 1.172 px de la cabecera); canción más escuchada; artistas parecidos; reproductor de Deezer solo al pulsar; ocultar sencillos; buscar en la discografía; «hace N días»; tarjeta de lista
con sello, país y cita; calendario y RSS.

### Decisiones: lo descartado y por qué (no volver a proponer)
- **Técnica**: Astro, Qwik, módulos por pantalla, filtrar en un Worker, precarga especulativa de páginas (Safari no la tiene), miniatura borrosa en la lista, base de datos en el navegador.
- **Librerías para unir la página ya escrita con los datos** (N9.504, 22-dic; 3 repeticiones, móvil con procesador 4 veces más lento, misma pantalla final en las tres). Se queda lo propio:

  | | Fotos que siguen puestas | Igual, pero con un disco nuevo delante | Tiempo | Peso |
  |---|---|---|---|---|
  | `fusionar` (propio, 24 líneas) | 2 de 2 | 0 de 1 | 5,9 ms | 0 |
  | idiomorph 0.8.0 | 2 de 2 | 0 de 1 | 9,2 ms | 10,6 KB |
  | morphdom 2.7.8 | 0 de 2 | 0 de 1 | 6,7 ms | no medido |

- **Rehacer la web con un framework** (N9.566 y N9.635). Repetido la noche del 24-dic con la portada y «Todas las fechas» de la web real, hechas también con Preact, Svelte 5 y TanStack Virtual (la que usan muchas listas largas:
  solo deja en la página lo que se ve). Móvil con procesador 3 veces más lento, 20 Mbit/s, mediana de 3. Diferencias de menos del 20 % son ruido.

  | | Abrir con sus fotos | Con 3.000 discos recorridos: fotogramas/s al bajar | Volver a la lista | Peso del código |
  |---|---|---|---|---|
  | Lo propio, antes | 831 ms | 14 | 1.598 ms | 111 KB |
  | Preact | 852 ms | 13 | 1.814 ms | 116 KB |
  | Svelte 5 | 884 ms | 12 | 1.674 ms | 142 KB |
  | TanStack Virtual | 1.060 ms | 58 | 97 ms | 123 KB |
  | **Lo propio, en trozos** | 801 ms | 58 | 196 ms | 112 KB |

  Lo que frenaba era dibujar miles de tarjetas, y Preact y Svelte las dejan igual. TanStack lo arregla quitándolas, pero «buscar en la página» deja de encontrarlas. `content-visibility` del navegador (`enTrozos`, `medirTrozos` en
  `02-portadas.js`) da lo mismo sin quitarlas. Vale para rejilla, lista, grande y tabla, en móvil y ordenador; lo vigila el final de `huecos.cjs`.
- **Pagefind o MiniSearch en lugar del buscador propio** (N9.507, 22-dic; mismos discos, artistas y sellos). Se queda lo propio. «Azar»: 300 nombres sacados al azar, 139 con una errata puesta por un programa.

  | | Lo esperado entre los 3 primeros, lista fija | Azar | De ellos, con errata | Se baja una vez | Por búsqueda |
  |---|---|---|---|---|---|
  | Lo propio | 37 de 37 | 288 de 300 | 135 de 139 | 319 KB | 15 KB |
  | MiniSearch 7.2.0 | 29 de 30 (sin canciones) | 270 de 300 | no separado | 1.753 KB; con canciones, 7.986 KB | 0 |
  | Pagefind 1.6.0 | 18 de 30 (sin canciones) | 167 de 300 | 11 de 139 | 400 KB | 1 KB, y 39.199 ficheros más que publicar (157 MB) |

  Los fallos del propio son sobre todo sellos muy pequeños y títulos de una palabra que comparten varios discos («forever», «rage»).
- **Servidor**: avisos push, cuentas, comentarios, reseñas o notas de usuarios, boletín.
- **Derechos**: reseña completa y logotipos de medios (se usan iniciales).
- **Diseño**: pestañas o acordeones en la ficha, guardar desde la tarjeta, texto o sello en la rejilla, etiqueta EP/LP, rejilla de solo portadas, iconos de escucha en la tarjeta, filas a rayas, panel lateral
  en móvil, menú hamburguesa, selector de fecha propio, ficha como página aparte, décadas, créditos de otros discos (solo los traen 879 de 18.362), «moods», historial de búsqueda, tutorial, nube de etiquetas, mapa de géneros, precios, contadores sociales.
- **Propuesto descartar en este repaso, sin beneficio medible**: JSON-LD, partir el CSS por pantalla, resaltar la coincidencia del buscador, disco al azar, recuento en cada filtro (hoy solo en subgéneros).

### Comparativa por pantalla y aspecto (N9.634, mensajes 519 a 523 y 531)
Medido el 23-dic con `node estudio/medir.cjs estudio/medir.json CARPETA`, en móvil (390 px) y ordenador (1.280), sin frenar la red: 18 webs. Música: Pitchfork, Stereogum, Apple Music, Deezer, Tidal, Tracknack, Last.fm
(artista), Bleep, Boomkat, Rough Trade y NTS. De otros sectores: Google Play, App Store, IKEA, Goodreads, Rotten Tomatoes, Steam y Wikipedia.
De AllMusic, AOTY y RYM solo hay capturas del usuario (`docs/referencias/`). Bloquean, y no se insiste: esas tres, Metacritic, Discogs, IMDb, JustWatch, TMDB, Letterboxd, Musicboard, NPR y Qobuz.

**Aspectos comunes a toda la web**

| Aspecto | Qué hacen ellas | Antes | Decisión |
|---|---|---|---|
| Colores | Prensa: blanco, negro y un rojo. Escucha: casi negro teñido con la portada (Deezer, Tidal) | Crema y teja, una sola paleta | Cuatro estilos, claro y oscuro: azul noche, madera, morado y amarillo con verde botella; de Radix o entre dos de sus pasos |
| Letra | 2 a 10 ficheros (mediana, 4). Títulos con carácter; texto sencillo | Títulos con remate del sistema | Una letra propia de títulos por estilo (solo se baja la elegida); texto, la del aparato |
| Tamaños | Texto 12 a 16; títulos de sección 17 a 30; el mayor, 28 de mediana en móvil y 36 en ordenador | 13 a 20: todo parecido | Texto 13 a 17, sección 25 y 30, principal 35 y 48 a 64 |
| Forma | Portada con esquina recta en 12 de 16; Deezer y Google Play, 8 px | 10 px en todo | Recta en Revista y Fanzine; redondeada en Escenario |
| Filas que se deslizan | 12 de 18 en móvil | Ninguna en la portada | Una por sección, con la siguiente asomando; 12 discos como mucho; en el móvil, las fotos que no asoman se piden al tocarla |
| Cabecera | 40 a 64 px en la mayoría (IKEA, 181) | 44 + géneros | 52 + géneros; una fila de iconos |
| Barra de abajo | Apple Music, Google Play y Tidal; NN/g: 4 o 5 destinos | 5 destinos | Igual |
| Elegir aspecto | Wikipedia: panel a la vista (letra, ancho, color). Oscuro automático en 7 | Tema, escondido en Mi música | Botón de paleta en la cabecera: estilo, tema e idioma, con vista previa |
| Movimiento | Transiciones cortas | Fundido entre pantallas | Igual; se respeta «menos movimiento» |
| Velocidad, móvil | Primer contenido, mediana 1.284 ms; el mayor, 3.160; 181 a 3.281 KB | 380 a 700; 504 a 1.856; 147 a 941 KB (9 pantallas) | No perder lo ganado: topes en `data/presupuesto_rendimiento.yaml` |
| Librerías | — | Ninguna | Colores de Radix. Miradas y no montadas: Open Props, Pico, Shoelace, daisyUI, Material Web (traen su aspecto o piden compilar), Swiper, Embla, PhotoSwipe (ya lo hace el navegador) |
| Modelos de IA | — | — | No se ha probado ninguno para diseñar: los de imagen o de interfaz son de pago. Las pantallas las mira Claude, del plan que ya hay |

**Pantalla por pantalla** (velocidad: contenido mayor en móvil, ms; lo de Cara A es la web de antes)

| Pantalla y para qué | Qué hacen ellas | Información y orden aquí | Fotos | Navegación y funciones | Velocidad: ellas / Cara A |
|---|---|---|---|---|---|
| **Portada**: qué hay nuevo | Una noticia grande y filas (Pitchfork, Rough Trade, Apple) | Disco de la semana, esta semana, mejores, sellos, próximos | Una a todo el ancho; filas de 164 (ellas, 144 a 178) | «Ver todo» en cada título | 724 a 7.300 / 504 |
| **Listado**: ver uno a uno | Rejilla de 2 (Pitchfork, 163 px); una frase en AllMusic | Por meses; portada, título, artista, nota y fecha | 173; el primero de cada mes, con el texto al lado | Orden y cuatro vistas en la barra; filtros quitables | 800 a 9.072 / 1.772 |
| **Lo mejor**: qué merece la pena | AOTY: año, mes, semana y listas de medios. Boomkat: número grande y portada. Pitchfork: rejilla de 2 | Número grande, nota y reseñas; listas de cada medio | El primero, a todo el ancho; 173 | Año, mes, semana | 672 a 4.360 / 1.288 |
| **Próximos**: qué sale | Steam: fila de los más deseados. Lidarr: calendario | Fila de muy esperados y calendario | 164; 46 en el calendario | Calendario del móvil (.ics) | 1.008 a 3.544 / 1.856 |
| **Géneros** | Azulejos de 2 con foto y el nombre encima (Apple Music, NTS) | Nombre, número y qué es | 172, con el nombre encima | De cada género a sus discos y sellos | 460 a 5.576 / 1.376 |
| **Sellos** | Boomkat: letras y buscador, sin fotos. Tracknack: página y seguir. Bleep: página con sus discos | Logotipo o cuatro portadas; debajo, nombre y número | 184 | Desde portada, ficha, buscador y Explorar; seguir | 356 (Boomkat, solo letras) y 3.768 (Bleep) / 1.184 |
| **Ficha**: ¿me interesa?, escuchar | Portada, título, autor, nota y un botón grande (Google Play, Goodreads) | Ese orden; críticas, canciones, más del artista, parecidos | A todo el ancho, entera, sobre su propio color (Deezer) | Escuchar; guardar; accesos a cada parte | 652 a 7.012 / 1.296 |
| **Artista** | Foto, nombre, seguir, discos por tipo, parecidos | Igual | Entera, a todo el ancho | Seguir y ordenar discos | 748 a 5.984 / 940 |
| **Mi música**: lo mío | Listas guardadas; hace falta cuenta | Lo guardado primero; vacía, por dónde empezar | 164 | Copia en fichero, pegar artistas | piden cuenta / 840 |
| **Buscador** | Lupa o campo arriba | Artistas, discos, canciones, sellos | 40 | Tolera erratas | no se mide: es escribir, no cargar |
| **Filtros** | IKEA: líneas plegadas y «Ver 197» fijo | Siete líneas con lo elegido al lado | — (no lleva) | «Ver N discos», «Borrar todo» | no se mide: ya está cargado |

De Baymard: faltar un dato en la tarjeta hace descartar lo que interesa; una hoja, una foto ampliada o un filtro cuentan como un paso para «atrás». Avisos por correo (Tracknack, muspy): piden cuentas.

## Carga y fotos: medida del 22-dic y qué se decidió

Web publicada, móvil simulado de 412 px, 9 Mbit/s, 170 ms de red y procesador 4 veces más lento. Contenido / todas las fotos a la vista, en ms.

| Pantalla | Contenido | Fotos | Con red de 1,6 Mbit/s |
|---|---:|---:|---|
| Portada | 706 | 934 | |
| Lo mejor (desde dentro) | 92 | 883 | 2025 directo: 3.674 / 3.909 |
| Próximos (desde dentro) | 147 | 1.037 | directo: 3.504 / 4.925 |
| Próximos, enlace directo | 1.797 | 2.708 | |
| Género | 145 | 417 | |
| Ficha | 393 | 702 | |
| Artista, enlace directo | 1.532 | — | |
| Buscar | 11 | 645 | |
| Mi música, 20 artistas | 2.005 | 2.249 | 3.772 / 4.323 |
| Enlace directo a un filtro | 1.700-1.900 | | |

Al recargar, el primer contenido sale entre 0,1 y 0,27 s. Bajando por el listado llegaron las 174 fotos pedidas.

Con fotos lentas y red de 1,6 Mbit/s (`tests/e2e/pantallas.cjs`, N9.525; se mide en cada subida), antes → después de partir los años en meses (`data/mes/`) y de abrir los enlaces con `base.json`:

| Pantalla | Contenido | Todas las fotos |
|---|---:|---:|
| Un año entero | 7.655 → 1.654 | más de 9.000 → 3.408 |
| Lo mejor, enlace directo | 3.785 → 1.639 | 4.325 → 3.258 (portadas ahora de 184 px, antes 64) |
| Mi música | 3.533 → 1.751 | 3.983 → 2.199 |
| Portada · recarga · bajar rápido | sin cambio | 2.035 · 2.464 · 3.523 |

N9.573 (22-dic): una semana o un mes antiguos ya no esperan a `data/anio/` (710 KB): `mesesTramo()` baja solo sus meses (hasta cuatro, unos 65 KB cada uno).

Lo que queda es el peso de cada foto y que casi todas vienen de fuera: copias propias (N9.503).

**Tamaños (N9.554), medidos en los 105 pantallazos del usuario y 29 capturas de webs, en móvil:** listado AllMusic 160 px, AOTY 185, New Music Tracker 180, aquí 184. Ficha: casi todo el ancho en todas menos AOTY (208); aquí,
todo. Foto de artista: todo el ancho en AllMusic y RYM, círculo de 170-208 en las otras; aquí todo el ancho (antes 144). Discos del artista: AOTY 120, New Music Tracker 180; aquí 184 (antes 64). Lo mejor: aquí 184 (antes 64).
**Formas de ver (N9.555):** solo Rate Your Music deja elegir, con cuatro botones; aquí las mismas cuatro, encima del listado: cuadros 184 px, portadas grandes 380 (un disco por fila), lista 88 y compacta 44.
**Fotos por pantalla (N9.556):** Géneros lleva una portada por género (`caras` en `base.json`), los artistas parecidos su foto (`dz` en el fichero del artista) y el buscador la portada en las sugerencias.
**Todas las pantallas (N9.557):** `tests/e2e/pantallas` (Playwright Test) recorre 30 pantallas y filtros por las cuatro vistas en cuatro proyectos (móvil en español, en inglés, móvil estrecho y escritorio), con la letra de Android; con `URL=…` mira la publicada, y `publicar.yml` lo hace siempre. Topes: primer disco antes del 48 % de la pantalla.
**La web usada sola (N9.699, `tests/e2e/recorrer.cjs`):** opciones y topes en `data/recorrer.yaml`; todas las parejas en Pruebas y otras mezclas cada noche en la publicada (`recorrer.yml`). Un fallo da la línea que lo repite. **Antes de arreglar algo que se nota, tiene que fallar aquí.** Un disco y un artista salen enteros: se espera un instante a sus datos y su foto (`ESPERA_DISCO`, `ESPERA_ARTISTA`).
**Sin foto:** «Lo mejor» y las listas de 2019 a 2024 se quedan con texto (22-dic: el usuario no quiere más años); en las de 2025 y 2026, los discos que no están en la web. Cover Art Archive tardó 4,3 s por foto (N9.503).
**Móvil del usuario, medida principal:** Pixel 9a (412 × 923 px, densidad 2,625), Chrome o Brave, 5G o WiFi. La red de 1,6 Mbit/s queda como caso peor.
**No accesibles con navegador automático (22-dic), no insistir:** Bandcamp, Discogs y Tidal; Qobuz lo prohíbe en `robots.txt`.

| Opción | Antes → después | Decisión |
|---|---|---|
| La portada entera ya escrita en la página | 1.405 → 716 ms | sí, N9.500 |
| Pedir las fotos con margen desde el principio | 2.481 → 1.951 ms en tres pantallas | sí, N9.111 |
| Lo mejor directo con `base.json` y su fichero | 1.800 → 1.500 ms | sí, N9.115 |
| Copia propia de la foto en vez de pedirla fuera | 0,9 → 0,14 s | sí, N9.503 |
| Mi música pintada con lo guardado en el móvil | un fichero por artista hoy | sí, N9.115 |
| Un solo fichero de código, `inicio.json` más corto, no bajar `inicio_resto`, foto grande a 600 px | sin mejora que se note | no |

## Página de artista y sus datos

### Entradas y salidas

La fase es `python -m scraper.artistas`; va después de `clasificar` y antes de `informe` (`data/fases.yaml:16`).
Lee los discos y escribe (`data/contratos.yaml:20-24`; rutas en `data/config.yaml`):

| Fichero | Qué guarda | Hoy |
|---|---|---|
| `data/cache/artistas.json` | todo lo recogido por artista, con sus fechas | 13.162 artistas |
| `data/artistas.json` | lo que usa la web | 12.745 artistas, 29 MB |
| `data/artistas_discos.json` | qué artistas hay en cada disco, con método y confianza | 1.852 colaboraciones |
| `data/fama_artistas.json` | oyentes de ListenBrainz; número, seguidores y foto de Deezer | 11.598 con oyentes |
| `data/parecidos_artistas.json` | artistas parecidos | 6.596 con alguno |
| `data/popularidad.json` y `popularidad_estado.json` | oyentes por disco, y «preguntado sin dato» | 11.140 / 5.269 |
| `data/cache/bio_artistas.json` | biografías de Wikipedia | 2.216 con texto |
| `data/cache/artistas_busqueda.json` | nombres resueltos por búsqueda | 185 hechos, 106 encontrados |
| `data/estado_artistas.json` | estado de cada subpaso: huella, pendientes, minutos | 7 subpasos |

La web los convierte en un fichero por artista (`site/data/artistas/<clave>.json`) y una página fija para buscadores
(`site/a/<clave>.html`) en `scraper/web/artistas.py`; los pinta `site/js/05-artista.js`.

### Los siete subpasos

Popularidad, fama en ListenBrainz, fama en Deezer, nombres, fichas y discografías, parecidos y biografías. Cada uno tiene sus
minutos en `data/config.yaml:398-450`. Si se acaban, guarda lo pendiente y la siguiente ejecución sigue ahí. Si está hecho hoy y
sus datos no han cambiado, se salta. Medido el 22-dic: la primera ejecución gastó 4.077 s en fichas; la segunda, 381 s.

### De dónde sale cada dato

| Servicio | Para qué | Límite que respetamos |
|---|---|---|
| Copia semanal de MusicBrainz | ficha y discografía, **sin peticiones** (4.197 fichas y 2.484 discografías) | viernes, 06:41 UTC; caduca a 14 días |
| MusicBrainz en directo | los artistas creados después de la copia y los homónimos | 1 petición por segundo |
| ListenBrainz | oyentes (100 por petición) y parecidos (1 por artista) | 1 por segundo |
| Deezer | número, seguidores y foto del artista (se enlaza, no se copia) | 8 por segundo |
| Wikidata y Wikipedia | biografía: 300 artistas por consulta y 20 textos por petición; número de Deezer y foto libre de quien no tiene | 33 peticiones, 71 s en total |
| TheAudioDB | solo el género, en la fase enriquecer | su propio tope |

La copia (`scraper/volcado_artistas.py`, `volcados.yml`) lleva a los artistas con un disco desde 2023, los nuestros y los nombres de todos: 330.000 fichas en 355 MB. Vive
en la caché de GitHub; si falta, se pregunta en directo.

### Decisiones que hay que respetar

- **De quién es la foto** (N9.684, `scraper/artistas_deezer.py`): de cualquier disco suyo; con otra firma, solo si Deezer dice que es él, y nunca la del invitado. Quien no tiene número se busca por nombre y **se reconoce por sus discos** (5.266 de 5.290 bien).
- Mientras llega su fichero se guarda el sitio de la foto y de la discografía, sin discos (N9.508): si se pintan los conocidos, luego cambian de sitio. Quien no tiene foto (19 %) pierde ese hueco al llegar.
- La discografía se abre en «Álbumes» o en el primer tipo que haya (N9.529). Los discos nuestros de otro tipo salen siempre, detrás de ella.
- Si dos artistas se llaman igual **no se adivina**: salen por separado o no se une.
- Sin singles en la discografía (decisión del usuario, mensaje 246; `tipos_discografia` en `data/config.yaml`).
- Un 503 no se apunta como fallo del artista; un 404 sí. Ante un bloqueo se para y se avisa.
- La biografía lleva siempre su crédito: Wikipedia (CC BY-SA) o, si el artista no tiene página allí, Discogs (N9.412: volcado mensual, CC0; lo lee `scraper/discogs_artistas.py` al hacer el índice de artistas y solo se queda el texto corrido en inglés). **Apagado desde el 22-dic** (`data/volcados.yaml`): Discogs respondió 403 al proceso de GitHub, así que esos 2.120 artistas siguen sin texto.
- TheAudioDB, solo género: en 400 artistas aportó país nuevo al 4 % de los que no lo tenían y ninguna biografía.

### Trampas

- **`wd_max_por_ejecucion: 1000`** (N9.538) limita fichas releídas, no peticiones. También frena las que salen de la copia (`scraper/artistas.py:564`).
- **Contar 100 filas no dice si está cortada**: los singles se quitan después. Un artista con 183 fichas se queda en 87 y no se nota.
  Lo fiable es `rg_total` y `rg_leidos`; si no hay `rg_total`, se leyó con el método viejo.
- La copia no dice si un disco es oficial o pirata, ni si tiene portada (`data/volcados.yaml`). MusicBrainz sí marca directo o recopilatorio.
- Guiones y apóstrofos tipográficos: los igualan `norm` (web) y `norma` (`scraper/web/buscar.py`), que deben dar lo mismo (`tests/vectores_web.json`, N9.534).
- Una recarga grande pone la misma fecha a miles de fichas y salta un aviso de caducidad concentrada. Con la copia no importa.

### Probado o estudiado y descartado

| Idea | Por qué no |
|---|---|
| Wikidata para rellenar países | solo 45 de los 1.663 artistas sin país tienen Wikidata |
| MusicBrainz entero en local | 100 a 350 GB de disco para 12.500 artistas |
| Más hilos contra MusicBrainz | el límite es por dirección: solo daría bloqueos |
| Wikidata completa (97 GB) o los datos brutos de ListenBrainz | las consultas por lotes bastan |
| fanart.tv | respondió 403; no se insistió y sus condiciones no se han leído |
| Unir nombres con aprendizaje automático | ya hay identificadores; con dos candidatos se deja sin unir |
| «Aparece en» (Appears on) | no hay fuente gratuita fiable |

### Campos que usa la página (dentro de `origen`, en `data/artistas.json`)

| Campo (en `origen`) | Qué es | Fuente / límite |
|---|---|---|
| `fin` | año de fin (grupo disuelto, persona fallecida); `disuelto: true` si MusicBrainz dice «terminado» sin año | `life-span` |
| `genero[]` | hasta 3 ids de subgénero de `data/taxonomia.yaml` (los géneros de MusicBrainz traducidos con `mapear.resolver`; lo que no encaja se descarta: taxonomía cerrada) | `genres` (`artistas.genero_max`) |
| `miembros[]` | `{m: mbid, n: nombre, d: año entrada, h: año salida}`; los actuales (sin `h`) primero; varias etapas se funden | `member of band`, dirección «backward» (`max_miembros: 30`) |
| `miembro_de[]` | igual, para una persona: los grupos a los que pertenece (cada uno se puede abrir si está en la web) | `member of band`, «forward» |
| `colaboraciones[]` | `{m, n, d, h}` | `collaboration` (`max_colaboraciones: 20`) |
| `bio`, `bio_url` | biografía corta (≤ 600 caracteres, corte en frase) y enlace a Wikipedia; la web debe rotular «Wikipedia» (CC BY-SA) | Wikidata `wbgetentities` (50 ids por llamada) → Wikipedia `extracts` (20 títulos por llamada), API oficial, sin HTML; `data/cache/bio_artistas.json` (≈ 160 + 400 llamadas por 8.000 artistas, una vez; reintento 30 días si no hay artículo, refresco 180) |
| `lb` | oyentes del artista en ListenBrainz (ya estaba en `fama_artistas.json`) | volcado, sin peticiones |
| `bandcamp` | enlace del artista en Bandcamp (el que ya guardó `recoger`) | volcado, sin peticiones |
| `dz`, `commons` (fuera de `origen`) | Deezer: `{id, fans, foto}` (sin MusicBrainz, fuera de `artistas`); si no hay foto, fichero de Wikimedia Commons, con su autoría | `fama_artistas.json` |
| `alias[]` | nombres con que aparece el artista en discos sin MBID («Pretenders» → «The Pretenders»; sin «The», sin acentos, «&» = «and»); con dos candidatos no se adivina | `artistas.conciliar_nombres`. **La web debe unir esos discos al artista** por este nombre |

Los nombres que sugiere el buscador salen de `site/data/nombres.json`.

## Pruebas de navegador

| Fichero | Quién lo lanza | ¿Frena la publicación? |
|---|---|---|
| web.mjs (trozos A, B, C) | `pruebas.yml:111` en cada subida con código; `semanal.yml:246` entero tras una carga completa | Sí: si falla, Pruebas sale en rojo y `publicar-rama.yml` no arranca |
| fluidez.cjs + fluidez_imagenes.cjs | `pruebas.yml:121`, 3 veces. Con el motor del iPhone (WebKit) en `:132`, solo informa | Sí con Chromium; no con WebKit (`continue-on-error`) |
| vitales.cjs | `pruebas.yml:124` | Sí |
| web_paralelo.sh | `publicar-rama.yml:95`, solo si no puede reutilizar lo de Pruebas | No por sí solo: `|| echo` y decide `validar --puerta` |
| vivo.mjs, publicada.cjs | `publicar.yml:89` y `:93`, contra la web real | **No**: corren cuando ya está publicada; solo avisan en rojo |
| **Los otros 13** | **Nadie** | No |

- Cada comprobación lleva una clave (A1, X54…) que se guarda en `data/validacion_web.json`; la lee `scraper/validar/` y la cruza con `web:CLAVE` de `data/requisitos.yaml`.
  Hoy todas las claves pedidas tienen prueba, menos C20, que está descartada a propósito. (N9.103-7.11 habla de 82 sin prueba: es una cuenta vieja.)
- Trampa: `aceptacion()` (:61, usada 27 veces) apunta el fallo pero no pone la prueba en rojo; lo ve la puerta, y la puerta no cierra por algo que ya fallaba antes (`scraper/validar/`, `puerta`).
- Trampa: si se cae un trozo por un error, no escribe su resultado (se guarda al final, :3514): se pierden todas sus comprobaciones, no una.
- El último resultado guardado por una carga (22-dic, 01:50) tenía tres claves en rojo: U10, F5 y D4. Es lo que recoge N9.501; el arreglo en Pruebas posterior no lo he comprobado.

### Por qué salían en verde con las fotos lentas y el parpadeo a la vista

Por orden de importancia:

1. **La parte que parpadeaba estaba apagada en las pruebas.** Hasta el 22-dic la web miraba si la abría un robot (`navigator.webdriver`) y, si era así, no vaciaba ni rellenaba las tarjetas
   lejanas. Lo quitó el commit `34a065857` (línea borrada: `const VENTANA = … && (!navigator.webdriver || !!window.__VENTANA)`). web.mjs y publicada.cjs probaban otra web.
2. **Las fotos de fuera llegan al instante.** Toda imagen externa se cambia por un punto de 1×1 sin espera (:69-81; otra vez en :88, :960, :1011, :1091 y :3158). En web.mjs ninguna
   prueba retrasa una foto: solo retrasa datos (:2466, :2753, :2770, :3135, :3159).
3. **Las fotos propias salen del disco local, sin red.** `fluidez.cjs` solo las frena en la carga fría y la recarga.
4. **Se mira cuando ya ha terminado todo.** 54 veces se espera a que no haya red (`networkidle`) y 237 veces un tiempo fijo. fluidez espera entre 1,2 y 2,5 s antes de hacer scroll
   (`:164, :183, :193`); publicada, 2,5 s (`publicada.cjs:30`). La espera es justo lo que ve el usuario.
5. **Las pruebas de rapidez empiezan tarde.** X55 pone el 4G después de cargar y esperar 1,5 s (:1672-1676); X54 espera 2,5 s con los datos ya bajados (:1655).
6. **La recarga compara textos.** X299 mira si *hay* una etiqueta de imagen, no si está pintada (:2768). X300 elige a propósito una tarjeta cuya foto ya está pintada (:2777).
7. **Topes muy flojos.** Se acepta que a los 250 ms de parar solo estén pintadas el 15 % de las fotos (`data/presupuesto_rendimiento.yaml:33`), cuando se había medido un 67 %.
   La primera pantalla puede pesar 1.100 KB aunque el objetivo es 150 (`:51-54`).
8. **Se mide y no se exige.** fluidez calcula el tiempo hasta tener la lista y el LCP de la recarga, pero no tienen tope: solo cuenta el LCP de la carga fría (`fluidez.cjs:262`).
9. **Topes y casos cambiados para que pasara.** El 21-dic X53, X55 y X29 pasaron a mirar solo portadas propias o a esperar a la imagen (:1642, :1677-1678, :1807). El motivo era razonable
   (no depender de la red), pero se quedó sin probar el caso malo: la foto de fuera.
10. **La caché de la web está bloqueada** en casi todos los bloques (`serviceWorkers: 'block'`): la segunda visita la prueba `sw.cjs`.
11. **La que mira la web real llega tarde**: corre después de publicar y va con la red rápida de GitHub.

Sin comprobar: es probable que el LCP no cuente las fotos de prueba, por ser de 1×1 u 8×8 píxeles, y que por eso salga tan bajo (284-624 ms en el yaml, `:67`).

### Caminos enteros (N9.605, 23-dic)

Cada uno tiene su prueba en `tests/e2e/pantallas/recorridos.spec.cjs` (2 idiomas, móvil, móvil estrecho, escritorio e iPhone); si pide más toques, falla.

| Camino | Toques | Qué se encontró y se corrigió |
|---|---:|---|
| Buscar un disco y abrirlo | 2 | Nada |
| Filtrar por género y nota, abrir un disco y volver | 5 | Nada: vuelve a los mismos filtros y al mismo sitio |
| Guardar un disco y verlo en Mi música; quitarlo | 4 | Nada |
| Seguir a un artista desde un disco y verlo en Mi música | 4 | Nada |
| Disco → artista → otro disco → volver | 3 | «Atrás» desde el artista se saltaba el disco y la lista quedaba 50 píxeles o más fuera de su sitio: ahora vuelve paso a paso |
| Letra del teléfono al doble | — | El menú de abajo se cortaba y el buscador quedaba en dos letras |
| Disco sin críticas | — | Ofrecía un acceso «Crítica» que llevaba a un hueco |
| Hoja de Filtros | — | Casillas enormes, títulos de género de dos colores, idioma «ES» en vez de «Español» |

En iPhone toda la web se podía arrastrar unos 25 píxeles hacia un lado (el desplegable invisible de «cambiar vista» sobresalía): corregido, y desde el 23-dic
las pantallas y los caminos se prueban también con su motor en cada subida. Idioma y tema estaban al final de una
hoja de Filtros de casi ocho pantallas: ahora están en Mi música. Un disco que aún no ha salido ya no ofrece «Escuchado» ni «Ver la nota en».

### Lo que ninguna prueba mira todavía

| Situación | Qué hay hoy |
|---|---|
| Página de artista: foto y portadas de la discografía | Que existan (:695; `publicada.cjs:123-127` tras 3,5 s) |
| Primera visita con móvil lento (1,6 Mbit/s) | `rendimiento.cjs` tras cada publicación (23-dic: 3,6 s; 302 KB nuestros) |
| Recarga estando en un artista, una ficha, un filtro o Mi música | Que los datos siguen (C6, :2017), no el tiempo ni el salto |
| Volver atrás con las fotos puestas | Nodos iguales, no fotos pintadas. fluidez mira destellos al volver, sin red frenada |
| Fotos que fallan a medias o tardan 5 s | X163 prueba la foto rota; ninguna una foto lenta |
| Aviso de datos viejos, novedades de tus artistas, importar artistas (`site/js/09-novedades-artistas.js`) | Solo `novedades_artistas.cjs`, que no lanza nadie |
| iPhone (WebKit): rapidez | Solo informa, sin procesador ni red frenados (`fluidez.cjs:287`); el aspecto y los caminos sí se exigen |
