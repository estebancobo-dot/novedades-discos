# Decisiones: qué se mantiene y qué se propone (N9.17, 12-dic-2026)

**Esto es para que lo revises tú. No se implementa nada nuevo hasta que lo veas.**
Se apoya en tres documentos: `docs/analisis-ux-capturas.md` (105 capturas tuyas + 15 webs online, una a una, con estilos medidos), `docs/analisis-ux-nuestra-web.md` (12 partes de nuestra web medidas) y `docs/analisis-ux-guias.md` (11 guías leídas, con lo que **no** se pudo leer).

## A. Los diez cambios ya hechos (N9.2–N9.11): confirmar o rehacer

Estado técnico: las Pruebas completas de GitHub están **en verde** en fb8e8a8, d364a7f y a48d80b. Esto es otra cosa: si el cambio tiene respaldo en lo estudiado.

| Cambio | Respaldo encontrado | Confianza | Decisión |
|---|---|---|---|
| **N9.2** Títulos de tarjeta a 2 líneas | Pitchfork no corta títulos (hasta 5 líneas) y genera huecos desiguales; NMT los corta a 1 línea con «…». Nuestro límite de 2 líneas con altura reservada evita los huecos | media | **Mantener** |
| **N9.3** Pestañas con difuminado y activa visible | Baymard: en móvil, recortar o difuminar el último elemento para indicar que hay más (guía parcial); NMT deja el último chip cortado como pista | media | **Mantener** |
| **N9.4** Búsqueda: vacío con salida y sin fechas rápidas | NN/g (completa): un vacío debe explicar el estado y dar camino directo a la tarea | alta | **Mantener** |
| **N9.5** Mi música vacío con botón «Ver novedades» | NN/g (completa): vacío como camino directo | alta | **Mantener** |
| **N9.6** Ficha: sin reseñas compacta, aire, control sin doble borde | Metacritic explica el vacío («tbd, tras 4 notas»); el resto es observación nuestra, sin guía que lo respalde | baja | **Mantener** (cambio pequeño y reversible); no se cuenta como «validado por estudio» |
| **N9.7** Zona de toque ≥ 44 px sin cambiar el aspecto | WCAG 2.5.8 (completa) pide 24 px y cumple por excepciones: **medido hoy con un cálculo aproximado propio (`tests/e2e/tamano_objetivo_ficha.cjs`), dentro de la ficha 0 controles fallan el criterio de espaciado** y los menores de 24 px son enlaces en línea o están separados. 44 px es nivel AAA (2.5.5); el 44 de Apple no se pudo confirmar (solo lo cita Baymard) | media | **Mantener**; no es obligatorio, es mejora |
| **N9.8** Filtros: una sola sección «Fechas» | Solo observación nuestra | baja | **Mantener** |
| **N9.9** Calendario: número del día en pastilla opaca | WCAG 1.4.3 (completa): 4,5:1; medido ≥ 14:1 en claro y oscuro. ListenBrainz es el contraejemplo (etiquetas solapadas ilegibles) | alta | **Mantener** |
| **N9.10** Géneros: saltos entre familias; barra inferior sin destino activo | Solo observación nuestra (y RYM tiene un índice de géneros) | baja | **Mantener** |
| **N9.11** Artista: casilla fusionada «Último disco y mejor valorado» | NMT muestra contador de lanzamientos y evita duplicados; resto, observación nuestra. La prueba de GitHub falló una vez por esto y se corrigió | media | **Mantener** |

Resultado: **ninguno se rehace**. Tres tienen respaldo alto o medio-alto, tres medio, cuatro solo observación propia (se dice claro).

## B0. Corrección importante (12-dic)

**N9.21 (desglose de reseñas positivas/mixtas/negativas) ya existe** en la ficha: `htmlNotaGrande` pinta la palabra de la nota («Muy favorable»), «según N reseñas» y la barra verde/amarilla/roja con porcentajes, y `htmlCritica` filtra por positivas/mixtas/negativas (comprobado en el código y con pruebas en `web.mjs`). Mi propuesta se basó en una captura de ficha sin reseñas. Queda cerrada como ya hecha. Es el motivo de la sección E: **cada idea se contrasta con el código antes de decidir**.

## B. Lo nuevo que salió de la medición (propuesta, sin implementar)

| Id | Qué | Evidencia | Validación propuesta |
|---|---|---|---|
| N9.18 | **Tabla en móvil**: la columna del sello queda de 1 carácter y el texto se parte letra a letra; cabecera cortada | Captura `02-vista-tabla-movil` (medido, 412 px) | X: a 412 px ninguna celda de la tabla tiene menos de 4 caracteres de ancho útil ni se parte por letras; sin desborde de la página |
| N9.19 | **Ficha, «Parecidos»**: la fecha se parte en 2 líneas en unas filas y en otras no | Captura `03-ficha-abajo-movil` | X: la fecha de cada fila de «Parecidos» ocupa una línea |
| N9.20 | **Discografía del artista con filtro por tipo** (álbum/EP/directo…) y contador | NMT ficha de artista (captura y móvil); tenemos el tipo en los datos del artista (`primary-type` de MusicBrainz) | X: en la página de artista hay filtro por tipo y el contador cambia; a comprobar antes que los datos de tipo llegan a la web |
| N9.21 | **Desglose de reseñas** positivas/mixtas/negativas con barra y etiqueta («Generally Favorable») | Metacritic ficha móvil | **Antes hay que comprobar** si guardamos la nota de cada reseña; si no, no se hace |
| N9.22 | **Teclado**: Escape cierra ficha y leyenda, el foco vuelve a quien abrió, las pestañas responden a flechas | APG diálogo modal y pestañas (completas) | Prueba en `web.mjs`: tras abrir y cerrar con Escape, `document.activeElement` es el botón de origen; flechas cambian de pestaña. Hoy solo hay 1 uso de ArrowLeft y no se comprueba el foco |

No propuestos (a propósito): copiar banners, vídeos, publicidad o el diseño de ninguna web; reorganizar la ficha (NMT pone las acciones bajo la carátula; tú no lo has pedido y la evidencia es de una sola web).

## C. Lo que sigue sin saberse

- Apple HIG y Material 3: no se pudieron leer; 44 pt y 48 dp **sin confirmar** en la fuente.
- Baymard sobre autocompletado: de pago, sin consejos leídos.
- Metacritic y Musicboard bloquean con pantalla de seguridad (no se evita); AnyDecentMusic y ListenBrainz sin medir en vivo.
- `metacritic/01-movil.jpg` sin abrir.
- Contraste y foco de teclado de nuestras pantallas: sin medir salvo el calendario.
- Mi música con discos solo se probó con datos de prueba (6 guardados).

## D. Qué necesito de ti

Una de estas respuestas:
1. **«Adelante con N9.18 y N9.19»** (defectos medidos, bajo riesgo).
2. Añadir también N9.20 y/o N9.22.
3. Cambiar la lista (quitar o pedir otra cosa).

## E. Ficha de disco: cada idea de las capturas → decisión (N9.23, contrastada con el código)

Columnas: **Ya** = lo que `site/app.js` hace hoy (verificado leyendo `abrirFicha`, `htmlCritica`, `htmlNotaGrande`, `htmlCanciones`, `htmlRelacionados`, `enlacesEscucha`).

| # | Idea (de dónde) | Ya | Decisión | Motivo |
|---|---|---|---|---|
| 1 | Nota agregada con palabra, «según N reseñas», barra y desglose (Metacritic, AOTY) | **sí** | ya lo tenemos | — |
| 2 | Filtrar reseñas por positivas/mixtas/negativas (Metacritic) | **sí** | ya lo tenemos | — |
| 3 | Caja de color con la nota de cada reseña (AOTY, ADM) | **sí** | ya lo tenemos | La barra bajo la cifra de AOTY no añade información |
| 4 | Nota de usuarios, «tu nota», estrellas, contadores sociales (AllMusic, AOTY, RYM) | no | **descartar** | No hay datos de usuarios y no inventamos; no somos una red social |
| 5 | Reseña completa dentro de la ficha (AllMusic, RYM) | no | **descartar** | Derechos de autor: mostramos extracto y enlace a la fuente |
| 6 | Pestañas o acordeones dentro de la ficha (AOTY, AllMusic, RYM) | no (columna única, 2516 px en móvil) | **a decidir contigo** | Tres webs la dividen; la nuestra es larga. Es decisión de producto: plegar «Ver la nota en», «Aparece en» y «Comprar» ahorraría mucho scroll, pero esconde enlaces |
| 7 | Bloque de datos etiqueta→valor: tipo, fecha, sello, duración, puesto del año (AllMusic, RYM, NMT, AOTY «Details») | parcial (línea de texto + aviso de duración + puesto aparte) | **adoptar → N9.25** | Lo hacen 4 de 4 referencias; los datos ya existen; riesgo bajo |
| 8 | Botones de servicio grandes y de igual altura (AOTY 3 botones ~45 px, RYM cuadrados ~95 px, NMT) | no | **adoptar → N9.26** | Medidos a 33 px; ahora ≥ 44 px con monograma de color |
| 9 | Logos de marca de cada servicio (RYM, AllMusic) | no | **descartar** | Uso de marcas sin licencia; el nombre en texto basta |
| 10 | Servicio sin enlace directo atenuado (NMT) | **sí** (discontinuo + lupa + nota «la lupa indica una búsqueda») | ya lo tenemos | — |
| 11 | Pistas: duración total, numeración, enlace por pista | **sí** (total «N canciones, X min», `<ol>`, enlace a Deezer o servicio elegido) | ya lo tenemos | — |
| 12 | Pistas destacadas / nota por pista / «POPULAR» (AllMusic, AOTY, NMT) | no | **adoptar → N9.29** | Deezer da el `rank` de cada pista en la petición que ya hacemos; sale cuando la carga lo guarde |
| 13 | Zebra en la lista de pistas (RYM) | no | **descartar** | Solo estilo; sin evidencia de mejora |
| 14 | Antigüedad relativa de la reseña, «4d» (AOTY) | no | **adoptar → N9.28** | Se añade «hace N d» sin quitar la fecha completa |
| 15 | «Solo edición impresa» (ADM, AOTY) | no | **adoptar → N9.32** | El texto ya llegaba en 16 de 191 reseñas de AnyDecentMusic |
| 16 | Anterior/siguiente con miniatura (RYM) | flechas ‹ › | **descartar** | Ya hay navegación; la miniatura añade peso |
| 17 | Portada ampliada (AOTY) | **sí** | ya lo tenemos | — |
| 18 | Etiquetas como chips que filtran (AOTY, NMT) | **sí** (subgéneros y etiquetas enlazadas) | ya lo tenemos | — |
| 19 | Artistas parecidos en círculos (AOTY) | no | **adoptar → N9.31** | ListenBrainz «similar-artists»; 20 de 30 artistas con resultado; van en la página del artista |
| 20 | Listas en las que aparece el disco (RYM) | **sí** («Aparece en» + listas de fin de año) | ya lo tenemos | — |
| 21 | Enviar corrección o enlace (AllMusic, AOTY) | no | **adoptar → N9.27** | Botón «Avisar de un error» que abre una incidencia de GitHub con el disco ya escrito |
| 22 | Estado vacío explicado (Metacritic «tbd»; NN/g) | **sí** («Sin reseñas encontradas todavía») | ya lo tenemos | — |
| 23 | Reproductor integrado (AllMusic, ListenBrainz) | **sí** («Escuchar aquí» con Deezer) | ya lo tenemos | — |
| 24 | Compartir, migas, guardar/escuchado/favorito (NMT, RYM, AllMusic) | **sí** | ya lo tenemos | Acciones visibles en la primera pantalla (a ~626 px de 923) |
| 25 | Boletín por correo (AllMusic) | no | **descartar** | Tenemos RSS y calendario |
| 26 | Paginación de reseñas e «incluir todos los idiomas» (RYM) | no («Ver las N reseñas» plegado) | **descartar** | Todos los discos son en inglés por regla; pocas reseñas por disco |

**Resultado de la ficha:** 12 ya lo tenemos, 9 descartar (con motivo), 1 adoptar (N9.25), 3 a comprobar, 2 a decidir contigo (6 y 21).
Pendiente de la misma forma: Novedades, Lo mejor, Próximos, Mi música, Artista, Buscador, Filtros, Géneros, Cabecera y Leyenda.

### E2. Descartes reconsiderados (a petición del usuario, mensaje 241)

Criterio: si la función tiene sentido y el dato se puede sacar con APIs gratuitas y sin saltarse límites, se hace; antes de construir se **mide** con la fuente real y, si no sirve, se cierra con el motivo.

| Idea | Antes | Ahora | Tarea |
|---|---|---|---|
| Nota de usuarios | descartar (no hay datos) | **se intenta**: Discogs y MusicBrainz tienen valoraciones públicas; se mide la cobertura primero | N9.30 |
| Pista popular | a comprobar | **se intenta**: comprobar si Deezer da la popularidad de cada pista en la respuesta que ya pedimos | N9.29 |
| Artistas parecidos | a comprobar | **se intenta** con ListenBrainz (ya lo usamos para la fama) | N9.31 |
| Solo edición impresa | descartar (no hay dato) | **se intenta**: AnyDecentMusic lo escribe en su lista; comprobar que el lector lo recibe | N9.32 |
| Antigüedad relativa | descartar | **se hace** (barato, sin datos nuevos) | N9.28 |
| Botones de servicio grandes | a comprobar | **se hace**: igual altura ≥ 44 px y monograma de color, **sin logos de marca** (licencia) | N9.26 |
| Avisar de un error | a decidir | **se hace**: botón que abre una incidencia de GitHub con el disco ya escrito | N9.27 |
| Bloque de datos etiqueta→valor | adoptar | **se hace primero** | N9.25 |
| Pestañas/acordeones en la ficha | a decidir | **no por ahora**: esconder enlaces no tiene evidencia clara de mejora; se revisa cuando la ficha esté completa | — |
| Reseña completa, logos de marca, boletín, paginación, zebra, miniatura anterior/siguiente | descartar | **siguen descartadas**: derechos, licencia o sin beneficio | — |

Orden de la ficha: N9.25 → N9.26 → N9.27 → N9.28 → N9.29 → N9.30 → N9.31 → N9.32. Cada una con su prueba, subida y resultado de GitHub antes de pasar a la siguiente.

## F. Artista: cada idea de las capturas → decisión (N9.23, contrastada con el código)

Columna **Ya** = lo que `site/app.js` hace hoy (leído en `pintarArtista`, `htmlDiscografia`, `lineaOrigen`, `resumenArtista`). Datos medidos el 13-dic en `data/artistas.json`: 8.118 artistas, mediana 6 discos en la discografía, el 10 % pasa de 26, el máximo es 100.

| # | Idea (de dónde) | Ya | Decisión | Motivo |
|---|---|---|---|---|
| 1 | Origen y año de formación en la cabecera (AllMusic «Active/Born», AOTY «Details», RYM «Born») | **sí** (`lineaOrigen`) | ya lo tenemos | Miembros y «artistas relacionados» no vienen en los datos que pedimos a MusicBrainz |
| 2 | Botón «Seguir» (AllMusic, AOTY, RYM) | **sí** (`botonSeguir`) | ya lo tenemos | Sin contador de seguidores: no somos red social |
| 3 | Nota agregada del artista (AOTY «Critic score · based on N reviews») | **sí** (media de los discos, «nota media») | ya lo tenemos | — |
| 4 | Foto del artista y biografía (AllMusic, AOTY, RYM) | no | **foto: adoptar → N9.39** · **biografía: a comprobar → N9.40** | 13-dic, a petición del usuario (mensaje 245): la foto sale de Deezer (`/artist/<id>/image`, 15 de 15 artistas medidos la tienen) con enlace a Deezer como crédito, sin guardar nada. La biografía por nombre solo existe en 2 de 20 artistas y puede confundir homónimos: antes de usarla se mide el camino fiable (enlace de Wikidata de MusicBrainz) |
| 5 | Seguidores (AOTY, RYM) y valoraciones de usuarios | no | **seguidores: adoptar → N9.35** · **valoraciones: ver N9.30** | Los seguidores de Deezer ya los guardamos (`fama_artistas.json`, 9.182 artistas); las valoraciones de usuarios dependen de la nota de Discogs (N9.30) |
| 6 | Filtro de la discografía por tipo, con contador por tipo (AOTY «Type», RYM secciones, NMT) | **sí** (chips) + contador (N9.20) | ya lo tenemos | — |
| 7 | Orden de la discografía (AOTY «Release ⌄», AllMusic selector) | **sí** (nuevo, antiguo, nota, popular) | ya lo tenemos | — |
| 8 | «Ocultar singles» (AOTY) | no | **adoptar → N9.38** | Se piden también los singles a MusicBrainz (0–41 por artista); «Todos» los deja fuera y tienen su propio filtro |
| 9 | «Mostrar 11 de 16 · ver todo» (RYM) | **sí** (12 y «Ver los N») | ya lo tenemos | — |
| 10 | Buscador dentro de la discografía (RYM «filter discography») | no | **adoptar → N9.37** | Solo aparece con más de 12 discos (el 10 % de los artistas pasa de 26) |
| 11 | Miniatura, nota y número de reseñas alineados por fila (RYM tabla) | **sí** (portada, año, reseñas, listas, tipo, nota) | ya lo tenemos | — |
| 12 | Etiqueta de tipo tras el título (RYM «[live]») | **sí** (`d-tipo`) | ya lo tenemos | — |
| 13 | Artistas parecidos en círculos (AOTY) | **sí desde N9.31** (chips con nombre, solo los que están en la web) | ya lo tenemos | Sin fotos (descartada la idea 4) |
| 14 | Carrusel «más discos» (AOTY) | no | **descartar** | Es la propia discografía, que ya está en la misma página |
| 15 | Pestañas con contador / acordeones (RYM, AllMusic) | no (página corta, 3 bloques) | **descartar** | Mediana 6 discos: no hace falta plegar nada |
| 16 | Reproductor del artista (AllMusic «Top tracks» de Spotify) | no | **adoptar → N9.36** | Widget de Deezer del artista, que solo se carga al pulsar (como el del disco) |
| 17 | «Appears on» y colaboraciones (RYM) | no | **a comprobar → N9.40** | MusicBrainz no lo trae en las peticiones que hacemos; se mide el coste antes de decidir |
| 18 | «Submit corrections» (AllMusic) | **solo en la ficha de disco** (N9.27) | **adoptar → N9.33** | Mismo botón, mismo coste (incidencia de GitHub) |
| 19 | Compartir el artista (RYM «Share this») | no, pero la página del artista ya tiene dirección propia (`?artista=`) | **adoptar → N9.33** | Se reutiliza `compartir()` de la ficha |
| 20 | Controles táctiles de la página del artista ≥ 24 px (WCAG 2.5.8) | 6 controles < 24 px medidos (pie 15 px, chips «ver ficha» 22 px) | **adoptar → N9.34** | Es medida nuestra, no de una web |

## G. Huecos que quedan (revisión del 13-dic, ficha y artista) — N9.44

Revisado con las capturas reales de la web, el código y las pruebas. **No es «todo hecho»**: esto es lo que falta.

| # | Hueco | Qué falta | Tarea |
|---|---|---|---|
| 1 | Datos reales de N9.29, N9.31, N9.35 (fans), N9.39 (foto) | Llegan con la carga completa en marcha y la publicación posterior; se comprueba con `python -m scraper.verificacion` | N9.29, N9.31, N9.35, N9.39 |
| 2 | Nota de usuarios de Discogs | Se guarda con la carga; falta medir cobertura y, si ≥ 20 %, mostrarla | N9.30 |
| 3 | Biografía y «Appears on» | Medir el camino por Wikidata y el coste de «Appears on» | N9.40 |
| 4 | Contraste y foco de teclado (WCAG 1.4.3, 2.4.7) | Contraste medido hoy en ficha y artista, claro y oscuro: fallaba el monograma de los servicios (3,6–4,1; corregido). Foco de teclado y orden de tabulación **sin medir** | N9.24 |
| 5 | Teclado según APG (ficha como diálogo, filtros) | Sin pruebas | N9.22 |
| 6 | Pestañas o acordeones en la ficha | **Sin decidir**: la ficha es larga en móvil y con la letra mayor lo es más | N9.45 |
| 7 | Comparación lado a lado con capturas de las referencias | Solo hecha a mano para la ficha publicada y el artista; falta una captura nuestra junto a cada referencia | N9.44 |
| 8 | Escritorio de la ficha (1280 px) | Sin revisar tras subir la letra | N9.44 |
| 9 | Tidal: el usuario dice que no funciona | Sin ejemplo concreto; medidas: 8 de 12 fichas con enlace directo, 4 con song.link | N0.17 |
| 10 | Metacritic y Musicboard | Devuelven una página de seguridad; no se salta | — |
| 11 | Resto de pantallas | Novedades, Lo mejor, Próximos, Mi música, Buscador, Filtros, Géneros, Cabecera y Leyenda sin decidir | N9.23 |

## H. Listado principal (Novedades, vistas tarjetas, lista y tabla): cada idea → decisión (N9.23, contrastada con el código)

Contrastado con `pintar`, `tarjeta`, `pintarTabla`, `semanaNav`, `puntosInteres`, `filaCita` de `site/app.js` y con los datos (13.013 discos: 12.614 álbumes y 399 en directo; 1.588 «destacados»). **Las capturas nuestras de este listado todavía no se han revisado una a una con medidas de letra y espacios (N9.48): esto es la decisión sobre las ideas, no el visto bueno visual.**

| # | Idea (de dónde) | Ya | Decisión | Motivo |
|---|---|---|---|---|
| 1 | Cambiar de semana con anterior/siguiente (AllMusic «<» y selector, NMT «This week») | **sí** (‹ Semana del… ›, desactivadas en los extremos) | ya lo tenemos | El selector con lista de 5 semanas de AllMusic no aporta sobre las flechas |
| 2 | Agrupar por día (ListenBrainz) | no (por semana) | **descartar** | NMT, AllMusic y AOTY agrupan por semana; la fecha va en cada tarjeta |
| 3 | Título de la tarjeta entero, en 2 líneas (NMT, Metacritic) | **sí** (N9.2) | ya lo tenemos | — |
| 4 | Nota en un cuadro de color sobre la portada (Metacritic, ADM, AOTY) | **sí** (`cajaNota`) | ya lo tenemos | — |
| 5 | Insignia «Editors' Choice» sobre la portada (AllMusic) | no en la tarjeta (solo existe la sección «Destacados» y el filtro) | **adoptar → N9.47** | 1.588 discos son «destacados» (12 %); una marca pequeña los distingue sin entrar en la ficha |
| 6 | Cita breve de la crítica con su firma (AllMusic) | **sí** («Discos a seguir», `filaCita`) | ya lo tenemos | — |
| 7 | Sello en la tarjeta (AllMusic) | no (sí en lista y tabla) | **descartar** | Espacio de la tarjeta a 2 columnas; el sello está en la ficha, la lista y la tabla |
| 8 | Contador de lanzamientos (NMT «9954 releases») | **sí** («N discos» en cada bloque y en la tabla) | ya lo tenemos | — |
| 9 | Filtro de texto rápido sobre la lista (NMT) | **sí** (buscador de la cabecera + panel de filtros) | ya lo tenemos | — |
| 10 | «Under the radar» (AOTY) | **sí** (con el mismo nombre) | ya lo tenemos | — |
| 11 | «Highly anticipated» / próximos (AOTY) | **sí** («Próximos lanzamientos», «Ver los N próximos») | ya lo tenemos | — |
| 12 | «Browse by» década, año, mes, semana (AOTY) | **sí** (fechas rápidas, filtro de año, calendario) | ya lo tenemos | — |
| 13 | «Popular now» (AOTY) | **sí, sin etiqueta** (dentro de cada semana se ordena por fama) | ya lo tenemos | No se enseña el criterio; se explica en la leyenda |
| 14 | Rejilla solo de portadas (AOTY listas) | no | **descartar** | Sin texto no se puede decidir qué abrir |
| 15 | Rejilla de 2 columnas en móvil (NMT, AOTY, AllMusic) | **sí** | ya lo tenemos | — |
| 16 | Doble nota crítica / usuarios (AOTY) | no | **descartar** | No hay nota de usuarios (N9.30 mide Discogs) |
| 17 | Fila de 7 iconos de servicio en cada tarjeta (RYM charts) | no | **descartar** | Recargaría la tarjeta; los servicios están en la ficha con botones grandes |
| 18 | Píldoras de tipo: álbum, EP, directo… (ListenBrainz, Pitchfork) | solo marca «Directo» en la portada | **descartar** | 12.614 de 13.013 son álbumes y 399 directos: un filtro casi no filtra |
| 19 | Conmutador cuadrícula / lista / tabla (AllMusic tabla, RYM tabla) | **sí** | ya lo tenemos | La tabla en móvil se arregló en N9.18 |
| 20 | Estado «sin resultados» explicado (NN/g) | **sí** («Sin resultados» con sugerencias) | ya lo tenemos | — |
| 21 | Carga: no enseñar lo que no es (NN/g, medida propia del 13-dic) | **corregido** (N9.46: «Cargando…» en vez del listado inicial al recargar un artista o ficha) | ya lo tenemos | El índice de 5 MB sigue siendo lento en red lenta |
