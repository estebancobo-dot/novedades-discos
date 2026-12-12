# Nuestra web, parte por parte — capturas y medidas (N9.15, 12-dic-2026)

Medido con `tests/e2e/capturas_n9b.cjs` (Playwright, datos reales, móvil 412 px ×2 y escritorio 1280 px). Las capturas se guardan en `docs/capturas/n9b/` (no se suben a git) y las medidas en `docs/capturas/n9b/medidas.json`. Complementa `tests/e2e/capturas_n9.cjs` (portada, Lo mejor, Próximos, Mi música, Géneros, artista, búsqueda, ficha, filtros). **Esto es medición y observación: aún no hay decisiones de cambio (eso es N9.17).**

| Parte | Medido | Observación (de la captura abierta) |
|---|---|---|
| Sugerencias del buscador (`#sugerencias`) | 8 filas, **44 px** de alto cada una, letra 15 px, ancho = el de la pantalla menos márgenes (380 px móvil) | Etiqueta ARTISTA/DISCO a la izquierda, nombre en negrita, nº de discos o artista a la derecha. Títulos largos se cortan con «…». Cumple 44 px. |
| Vista lista | filas de **99 px**, 185 filas pintadas, desborde 0 | — |
| Vista tabla | filas de **34 px**, 201 filas, desborde 0 | **Defecto visible en móvil**: la 4.ª columna (sello) queda de ~1 carácter de ancho y el texto se parte letra a letra («N / G», «R / P»), y la cabecera «S…» está cortada; las filas crecen hasta 4 líneas. En escritorio no ocurre. |
| Ficha, secciones de abajo | 8 secciones: Qué dice la crítica, Canciones, Escuchar, Comprar, Parecidos, Más de este artista, Ver la nota en, Aparece en; alto 2516 px móvil / 2026 px escritorio | «Parecidos»: la fecha («4 dic 2026») se parte en dos líneas en unas filas y en otras no, y queda desalineada. Los servicios sin enlace directo se muestran con borde discontinuo y lupa (ya como en NMT). «Más de este artista» pone una sola carátula pequeña con mucho blanco al lado. |
| Ficha, controles | 189 controles; **25 menores de 24 px en móvil** (28 en escritorio): enlaces de texto (migas 82×19, sello 97×18, títulos de «Parecidos» 17 px de alto) | Los enlaces en línea de texto tienen excepción en WCAG 2.5.8; los de «Parecidos» y migas son enlaces solos, no en párrafo. A valorar en N9.17. |
| Artista | 30 controles, 6 menores de 24 px (enlaces del pie 15 px, chips «ver ficha» de 22 px de alto); sin desborde | Resumen fusionado «Último disco y mejor valorado» (N9.11) en 2 líneas de etiqueta. Portada sin imagen: marcador gris con icono. |
| Mi música (con 6 guardados con estado) | 28 controles, 4 menores de 24 px (pie); sin desborde | Orden: «De tus artistas» (4) → «Para escuchar» → favoritos → escuchados. Insignia con el contador (6) sobre el icono del menú. |
| Leyenda (diálogo) | alto 477 px móvil / 456 px escritorio; título 18 px | Hoja inferior con muestras de color (8,5 / 7,0 / 5,0), puntos de fama, «Destacados» y «DIRECTO»; cada una con 1–2 líneas. Se abre desde «¿Qué significan las marcas?» de la portada. |
| Pie | texto 12 px (`rgb(107,97,88)` sobre el fondo crema), enlaces 12 px de alto 15 px; botón «Guardar copia» 13,6 px, 206×34 px | Enlaces de pie por debajo de 24 px. |
| Modo oscuro (según sistema) | fondo `rgb(20,17,15)`, texto `rgb(241,235,228)`, 15 px | La ficha oscura mantiene jerarquía (título serif, acciones en píldoras con borde); carátula a ancho completo ocupa ~465 px antes de las acciones. |
| Inglés (`?lang=en`) | 143 controles, 4 menores de 24 px, sin desborde | Navegación y calendario traducidos («Side A», «Calendar / Most anticipated»). |
| Sello (`?sello=Nettwerk Music Group`) | 62 controles, 4 menores de 24 px | — |
| Suscripción (panel de Filtros) | 2 enlaces de **33 px** de alto («RSS · all new releases», «Upcoming · all new releases») | Por debajo de 44 px, por encima de 24 px. |
| Calendario con día elegido | 32 celdas; **51×51 px** móvil / 175×175 px escritorio; día activo marcado con borde; sin desborde | Las celdas con disco muestran la carátula difuminada y el contador en círculo; la cabecera del día elegido sale debajo («DEC 12, 2026 · 1»). |

**Errores de JavaScript durante el recorrido:** ninguno (móvil y escritorio).

**Limitaciones:** las medidas son de una carga con los datos de hoy; no se midió contraste (WCAG 1.4.3) ni foco de teclado en estas pantallas, y la primera comprobación de «Mi música» salió incompleta por mi propio dato de prueba (guardados sin estado) y se repitió con estados. Los números de los controles < 24/44 px cuentan botones, enlaces, entradas y resúmenes visibles, incluidos enlaces dentro de texto.
