# Revisión visual de TODAS las pantallas (N9.49, 13-dic-2026)

Cómo se hizo: `tests/e2e/auditoria_visual.cjs` abre la web real (datos reales, sin caché) en 15 pantallas ×
móvil (412 px) y escritorio (1280 px) × claro y oscuro, y mide letra, palabras partidas, controles pequeños,
contraste, nombres accesibles, imágenes sin texto alternativo, desbordes y foco de teclado (24 pulsaciones de
Tab, solo en claro). Las 30 capturas y `auditoria.json` quedan en `docs/capturas/n9c/` (no se suben a git a propósito).
Pantallas: Novedades (tarjetas, lista, tabla), Lo mejor, Próximos (calendario, esperados), Mi música, Artista,
Buscador (sugerencias, sin resultados), Filtros, Géneros, Leyenda, Ficha, Pie.

## Lo que NO es un defecto (falso positivo de la herramienta, comprobado)

| Aviso de la herramienta | Por qué no es real |
|---|---|
| Contraste 1,20 en «Cara A», «Todo», «Buscar» (`span.sr`), título del artista, barra de la ficha | Elementos con fondo transparente o texto solo para lectores de pantalla: la herramienta cogió el fondo equivocado. Color real del texto y fondo medido a mano. |
| Contraste 3,46 en las familias («Country · Americana»…) | Color `--tinta-suave` #6b6158 sobre #f6f1ea = **5,38:1** (cumple 4,5). La herramienta midió en plena transición. |
| Contraste en oscuro: 0 fallos | Correcto. |
| `button.tarjeta` «sin foco» | El anillo de foco está en la portada (`.tarjeta:focus-visible .portada`, styles.css:143) y se ve en la captura del artista (tarjeta con borde marrón). Se mide mal por mirar el botón y no su hijo. |
| Sin nombre accesible / sin alt / desbordes horizontales | 0 en todas las pantallas. Bien. |

## Defectos reales (cada uno con su tarea)

| # | Defecto medido | Dónde | Tarea |
|---|---|---|---|
| 1 | Letra de 11–12,5 px: etiquetas de la barra inferior (12), chips «Recientes/Semana» (12,5), `r-meta` (12), «N reseñas» (11), `s-tipo` (11), contador de la barra (11), pie (12), descripciones de género (12,5), `h4` de Géneros (12) | casi todas | N9.50 |
| 2 | Botones de la tabla `abre-ficha` de 22 px de alto (100 por pantalla); en la ficha `enlace-filtro` de 20–23 px, un `select` de 113×19 y un enlace de 52×23 | Tabla, Ficha | N9.51 |
| 3 | `enlace-filtro` (géneros, etiquetas en la ficha y el artista) solo cambia de color al enfocarlo: sin anillo visible | Ficha, Artista | N9.52 |
| 4 | Controles por debajo de 44 px (recomendado, no obligatorio): 37 en Novedades, 126 en tabla, 208 en el panel de filtros | varias | N9.51 (solo los que son botones principales; en tabla se mantiene 24) |
| 5 | La herramienta da falsos positivos de contraste y foco (ver arriba): el medidor tiene que ignorar `sr-only`, fondos transparentes y medir el foco en el hijo | `auditoria_visual.cjs` | N9.24 |
| 6 | Página de Novedades en tarjetas: 14.203 px de alto en móvil (22.170 con pie) sin salto al principio visible aquí; la carga de index (5 MB) sigue lenta | Novedades | N9.46 (en curso) |
| 7 | En la tabla, la columna «Nota» sale vacía en filas sin nota y la columna «Fecha» muestra 2027 con el filtro «Recientes» | Tabla | N9.48 (revisar con datos) |
| 8 | Artista en oscuro: el script falló una vez (`DATOS` nulo) | herramienta | N9.24 |

## Lo que sí está bien (medido)

Sin texto partido en ninguna pantalla (salvo `sr-only`), sin desbordes, sin imágenes sin alt, sin controles sin
nombre, contraste correcto en oscuro, ficha y artista con letra ≥ 13 px tras N9.41/N9.42.

## Siguiente

Con este análisis cerrado (sin implementar nada más hasta que el usuario lo vea, petición del mensaje 254), el
orden de implementación es: N9.50 → N9.51 → N9.52 → N9.24 → N9.47 → N9.48 → N9.22; cada una con prueba,
Pruebas en verde en GitHub y comprobación contra la web publicada (`python -m scraper.verificacion`).
