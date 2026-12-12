# Listado principal (Novedades) frente a las referencias — análisis completo (N9.53, 13-dic-2026)

Solo se compara lo que aplica. Fuentes abiertas una a una: capturas del usuario de AllMusic (`1f36b230` selector de semana, `3072cb3c`
y `f966d00c` tarjetas), AOTY (`244315cd` «New releases», `0f16a133`, `6829740b`), New Music Tracker (captura en directo
`estado-del-arte/nmt/01-movil.jpg`), y NUESTRA web real (30 capturas de `docs/capturas/n9c/` + `auditoria.json`), el código
(`tarjeta`, `pintarTabla`, `index.html`) y los datos (13.013 discos). Estándares aplicados: WCAG 2.2 (letra, 1.4.3, 2.4.7, 2.5.8),
NN/g (estado vacío, carga). Decisión: **ya** / **adoptar → tarea** / **descartar (motivo)**.

## Cada elemento del listado, uno a uno

| # | Elemento | Referencias | Nuestra web (visto en captura/código) | Decisión |
|---|---|---|---|---|
| 1 | Selector de semana | AllMusic: lista de 5 semanas + «All New Releases»; NMT: «Week of Nov 27» | ‹ Semana del 7 dic › con flechas y contador «7 discos» | ya |
| 2 | **Alternar «solo destacados»** a la vista | AllMusic: botón «Editors' Choice» junto a «All New Releases» | el botón «Destacados» está **dentro del panel de Filtros → Ordenar**, no a la vista | **adoptar → N9.58** |
| 3 | Insignia de destacado sobre la portada | AllMusic: «Editors' Choice» (icono + texto) | no hay | **adoptar → N9.47** |
| 4 | Línea de metadatos de la tarjeta | AllMusic: sello y género en líneas propias, completas; NMT: «EP · Hip Hop · Latin» completa | **se corta con «…»**: «Pop-rock y pow…», «Cantautores · 1 r…», «Country tradicio…» (capturas móvil y escritorio) | **adoptar → N9.57** |
| 5 | Nº de valoraciones junto a la nota | AOTY: «84 critic score (13)» | caja de nota; el nº solo en un `title` (invisible en móvil); «N reseñas» solo si no hay nota | **adoptar → N9.57** |
| 6 | Nota de usuarios | AOTY: segunda barra «user score» | no existe | descartar: sin dato (N9.30 mide Discogs; se reabre si ≥ 20 %) |
| 7 | Extracto de la reseña en cada tarjeta | AllMusic | solo en «Discos a seguir» | descartar: alargaría cada tarjeta de 2 columnas (14.203 px ya); el extracto está en la ficha |
| 8 | Acción rápida sobre la tarjeta («Listen later», NMT) | NMT solo en el disco principal; AllMusic/AOTY no la tienen | la tarjeta es un solo botón; guardar se hace en la ficha | descartar: un botón dentro de otro botón rompe el teclado y el lector de pantalla |
| 9 | Sello en la tarjeta | AllMusic | no (sí en lista y tabla) | descartar: no cabe a 2 columnas |
| 10 | Tipo (LP/EP/directo) | AOTY, NMT | solo «Directo» | descartar: 12.614 de 13.013 son álbumes |
| 11 | Orden | AOTY: Release / Critic / User / Popularity | Más recientes, Mejor valorados, Más reseñados | **adoptar → N9.54** (Más escuchados: `fama` en 12.683 de 13.013; Artista A–Z) |
| 12 | Filtro por medio/crítico | AOTY | no | medido (N9.55): 46 fuentes con reseña, 13 con ≥ 200 discos → **adoptar → N9.62** (necesita el dato en el índice) |
| 13 | Etiquetas de periodo coherentes | — | la barra dice «Semana», «Año»; el panel «Esta semana», «Este año», «90 días», «Próximos» | **adoptar → N9.60** |
| 14 | Tabla en móvil | AllMusic/RYM (tabla simple) | a 412 px el **título del disco queda cortado a la derecha** («End Of T», «Ears as ar»): Fecha, Artista y Sello ocupan el ancho | **adoptar → N9.59** |
| 15 | Fechas futuras arriba | — | «Más recientes» empieza en febrero de 2027 (258 discos con fecha futura) | **adoptar → N9.56** |
| 16 | Letra y controles | WCAG 2.2 | 11–12,5 px; botones de tabla 22 px; enlaces de la tabla sin anillo de foco | N9.50, N9.51, N9.52 |
| 17 | Contador y «Ver N discos» | NMT «N releases» | «Ver 3497 discos» en el panel y «N discos» en cada bloque | ya |
| 18 | Chips de filtros activos, estado vacío con sugerencias, vista guardada, filtros por sello/país/nota/subgénero | AOTY (filtro), NN/g | existen y se vieron en el panel | ya |
| 19 | Rejilla de 2 columnas móvil / 6 escritorio, «Ver más» | AllMusic, NMT, AOTY | sí | ya |
| 20 | Cabecera, familias, barra inferior | AOTY menú, AllMusic cabecera | sí; contraste correcto (5,38:1) | ya |
| 21 | Pie con fuentes, informe, copia de «Mi música» | — | sí | ya |
| 22 | Carga al recargar un artista o ficha | NN/g | «Cargando…» en vez del listado inicial (N9.46) | ya (en curso hasta ver Pruebas en verde) |
| 23 | Fechas del panel en formato del dispositivo | — | «mm/dd/yyyy» sale del navegador de la prueba, no de la web | descartar (no es defecto nuestro) |

## Ángulos que faltaban (medidos con la web real, 13-dic)

| # | Ángulo | Qué se midió | Resultado | Decisión |
|---|---|---|---|---|
| 24 | Rendimiento | La portada NO carga el `discos.json` de 5 MB: usa `data/inicio.json` (1,4 MB, **407 KB comprimido**) y el resto por año/artista/mes a demanda | Corrijo lo que dije antes («índice de 5 MB lento»): el peso de inicio es razonable | ya |
| 25 | Navegación: dirección | Cada filtro cambia la URL (`?familia=folk&desde=…&hasta=…`), la ficha añade `#disco=…` | compartible y recargable | ya |
| 26 | Navegación: «atrás» | Con una ficha abierta, «atrás» la cierra y deja el listado con sus filtros | correcto | ya |
| 27 | Navegación: recargar con filtro | Mantiene familia y periodo | correcto | ya |
| 28 | Estado vacío | «Nada para «zzzz». Se busca en todos los años… · Quitar filtros» | correcto (NN/g) | ya |
| 29 | Estado de error de carga | Texto «No se pudieron cargar los datos (404).» sin botón para reintentar; el número técnico no dice nada al usuario | **adoptar → N9.61** |
| 30 | Textos | Etiquetas de periodo distintas entre barra y panel (fila 13) | N9.60 |
| 31 | Confianza | Pie con nº de discos, fecha de actualización, fuentes, informe y RSS; aviso de error en ficha y artista, no en el listado | ya (el listado no tiene fichas que corregir) |

## Tareas nuevas de este análisis

N9.62 (filtro por medio, tras medirlo en N9.55), N9.57 (meta de la tarjeta sin cortar + nº de reseñas), N9.58 («Destacados» a la vista), N9.59 (tabla móvil con el título visible),
N9.60 (etiquetas de periodo iguales), N9.61 (error de carga con «Reintentar»). Ya existentes: N9.47, N9.50, N9.51, N9.52, N9.54, N9.55, N9.56.
