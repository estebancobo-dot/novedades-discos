# Ficha del álbum frente a las referencias — análisis completo (N9.53, 13-dic-2026)

Solo se compara lo que aplica. Fuentes: capturas del usuario de AllMusic (`74d268d8` cabecera y valoraciones, `66315629` datos y «Stream or buy»,
`9668b14d` acordeones, `fd1bbf0c` pistas, `79788500` reseña), AOTY (`82a5874d` detalles, enlaces y reseñas críticas, `9d8b872e` reseñas, `8913f68d` pistas con nota,
`5a4c2331` medios relacionados y parecidos, `06f95bdc` pestañas) y New Music Tracker; NUESTRA web real abierta con el disco con más reseñas
(Dopamine Chamber, 36 reseñas, 82 listas) en móvil 412 px y escritorio 1280 px (capturas en `/tmp/fi`, no se suben), el código de `abrirFicha` y las pruebas X68–X87.

## Qué hay en la ficha, de arriba abajo, frente a las referencias

| # | Elemento | Referencias | Nuestra web (visto) | Decisión |
|---|---|---|---|---|
| 1 | Cabecera: portada, título, artista, «Seguir» | AllMusic (portada a ancho, título, artista), AOTY | portada a ancho (móvil) o a la izquierda (escritorio), migas, título, artista con «Seguir» | ya |
| 2 | Nota grande con palabra y barra de positivas/mixtas/negativas | AOTY barra de color con nota; AllMusic estrellas; Metacritic | cuadro 8,1 «Muy favorable según 36 reseñas» + barra + porcentajes | ya |
| 3 | Nota de usuarios | AllMusic «User Rating (7)», AOTY «user score» | no hay | pendiente de dato: N9.30 (Discogs, tras la carga); no se inventa |
| 4 | Datos etiqueta → valor (fecha, duración, género, estilos, sello, formato) | AllMusic tabla, AOTY «Details» | cuadrícula Tipo, Fecha, Sello, Duración, Oyentes, Puesto del año | ya (N9.25) |
| 5 | Créditos completos, momentos y temas | AllMusic «Credits», «Moods and Themes» | no | descartar: sin dato fiable y gratuito |
| 6 | Acciones: guardar, escuchado, favorito, compartir | AllMusic «Add to Collection», AOTY «Sign in to rate» | 4 botones; «Añadir al calendario» si es próximo | ya |
| 7 | **Dónde están Escuchar y Comprar** | AllMusic y AOTY: justo debajo de los datos, antes de las reseñas | estaban DESPUÉS de crítica, listas y canciones: en el disco medido a ~3.500 px (3,8 pantallas) | **adoptar → N9.63** (hecho: ahora a 1.172 px en móvil) |
| 8 | Selector «Mi servicio de escucha» | AllMusic «Set your streaming service» (botón con estilo) | `select` nativo sin estilo (borde negro, 19 px) | **adoptar → N9.67** |
| 9 | Subgéneros y descripción | AllMusic «Styles» enlazados, AOTY géneros | chips + descripciones | ya |
| 10 | Reseñas de críticos: nota, medio, extracto, enlace, antigüedad | AOTY «Full Review · 4d», «Print Only» | tarjeta con nota, medio, extracto, «Leer la reseña», fecha y «hace N»; filtro todas/positivas/mixtas/negativas; plegado a 6 + «Ver las N» | ya; **error «hace 1 meses» → N9.69** |
| 11 | Título «Qué dice la crítica» | — | pegado a la descripción de arriba (sin margen) y con estilo distinto a los demás títulos | **adoptar → N9.66** (separación 30 px) |
| 12 | Listas de fin de año | AOTY «Lists» (enlace), AllMusic no | lista completa: en el disco medido 82 filas seguidas (una pantalla y media) | **adoptar → N9.65** (5 y «Ver las 82 listas») |
| 13 | Pistas con duración, más escuchada, total | AllMusic y AOTY pistas, AOTY nota por pista | lista con duración y total; «Más escuchada» (N9.29, necesita la carga) | ya; nota por pista descartada (no hay dato) |
| 14 | Parecidos / discos relacionados | AOTY «Similar artists», AllMusic «Similar albums» | «Parecidos» con fecha | ya |
| 15 | Medios relacionados y «ver la nota en» | AOTY «Related media» | «Ver la nota en», «Aparece en» con fuentes y fechas | ya |
| 16 | Corregir errores | AOTY «Submit correction» | «Avisar de un error en esta ficha» (incidencia GitHub) al final | ya (N9.27) |
| 17 | Pestañas o acordeones | AOTY pestañas, AllMusic 7 acordeones | una sola columna; alto medido tras los cambios: 4.887 px en móvil (caso extremo con 36 reseñas y 82 listas; antes 5.178) | **descartar pestañas (N9.45)**: ya se pliegan reseñas y listas y lo importante sube arriba; las pestañas esconderían las reseñas |

## Los demás ángulos

| Ángulo | Medido o comprobado | Decisión |
|---|---|---|
| Visual | letra ≥ 13 px (N9.41/N9.50); botones ≥ 44 px; contraste 4,5:1 en claro y oscuro | ya |
| Visual: jerarquía de títulos | «Qué dice la crítica» en serif 22 px y el resto en mayúsculas pequeñas | se deja (la crítica es la sección principal); solo se arregla la separación (N9.66) |
| Responsive | escritorio 1280 px: dos columnas (portada + datos) y cuerpo a ancho completo; móvil una columna | ya |
| Accesibilidad: títulos | las secciones eran `h3` bajo un solo `h2` («crítica») | **adoptar → N9.64** (todas a nivel 2) |
| Accesibilidad: teclado | cierre con Escape, retorno del foco, flechas: sin prueba | N9.22 (pendiente, ya en la lista) |
| Estados | sin reseñas: «Sin reseñas encontradas todavía»; sin duración: la fila no sale; sin portada: marcador | ya |
| Textos | «Fecha con una sola prueba» no se entendía | **adoptar → N9.68** («Fecha confirmada por una sola fuente») |
| Navegación | `#disco=` compartible, «atrás» cierra la ficha, anterior/siguiente | ya |
| Rendimiento | datos por mes cargados al abrir; la ficha pinta antes de llegar el año | ya |
| Confianza | fuentes, fechas, aviso de error, fecha con su nivel de confianza | ya |
| Tidal | 8 de 12 fichas con enlace directo, 4 por song.link; el usuario dice que no funciona | N0.17 (necesito un disco concreto) |
| Datos pendientes de la carga | rank por pista (N9.29), parecidos (N9.31), fans (N9.35), foto (N9.39), nota de Discogs (N9.30), Wikidata (N9.40) | se comprueban tras la carga |

## Tareas de este análisis

N9.69 (singular de «hace 1 mes»), N9.63 (Escuchar y Comprar antes de la crítica), N9.64 (títulos al mismo nivel), N9.65 (listas plegadas),
N9.66 (separación antes de la crítica), N9.67 (selector de servicio con estilo), N9.68 (texto del aviso de fecha). Cierre de N9.45 (sin pestañas).
Pruebas X96–X99 (fase W16).
