# Requisitos de la web y plan de rediseño

28-nov-2026. Este documento nace de la crítica del usuario a la web publicada ("sin carátulas, sin reseñas
integradas, puntuaciones poco claras, artistas poco claros, confusa, nada profesional, parece la web de
conciertos"). La crítica es correcta: la web pasaba las pruebas técnicas, pero **nunca se validó visualmente
ni se comparó con las webs de referencia**. Los requisitos de datos y fuentes siguen en `docs/requisitos.md`;
aquí van los de la web.

Estado: ✅ hecho · 🟡 a medias · ❌ falta. Prioridad: **P1** imprescindible para que la web sirva,
**P2** la hace buena, **P3** extra.

## Qué se ha revisado y cómo

Estudio completo, con capturas y fuentes: `docs/estado-del-arte/README.md` (repetible con `node estudio/capturar.mjs`).


| Web | Cómo | Qué se vio |
|---|---|---|
| **New Music Tracker** | Navegador real en móvil, 10 tipos de página | Portada (Esta semana, Destacados, Populares, Recientes), Novedades con filtros, Destacados, picks de usuarios, página de disco, página de artista, géneros, búsqueda, "About" entero |
| Pitchfork | Navegador real en móvil | Lista de reseñas: portada grande, género, título en letra con remate, nota |
| Musicboard | Navegador real | Solo la portada (lo demás es app con cuenta) |
| AOTY, Metacritic (música), RYM, AllMusic | **Bloquean** a cualquier navegador automático (Cloudflare) | Lo que se sabe por su documentación pública y por Wikipedia: nota media de la crítica con color, nº de reseñas, nota de usuarios, listas por año. Revisarlas a fondo necesita el navegador del usuario (tarea F1 del plan) |

Lo que tienen en común las buenas: **la portada manda, el título y el artista se leen al primer vistazo, la
nota se ve sin abrir nada y no hay ruido**.

## 1. Portada (lo primero que se ve)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| A1 | Abrir en **"Esta semana"** (de viernes a jueves) con discos ya publicados | NMT | ❌ abre con "Próximamente" | P1 | **Cargar un año entero** (p. ej. 2025) cambiando solo la configuración | `ventana.anios_completos: [2025, 2026]` en `data/config.yaml` y ejecutar la Action en modo "completa". Wikipedia y Loudwire ya van **por plantilla desde el primer año de la ventana** (`desde: ventana`), igual que el radar de MusicBrainz y Deezer, las listas de fin de año y los archivos paginados. Quedan 5 artículos sueltos (radares de Saving Country Music y 4 listas con la fecha en la dirección): su dirección de cada año se añade en `data/fuentes.yaml`, con el motivo anotado (`anio_escrito`). Las fuentes que solo publican RSS no llegan tan atrás: la cobertura de 2025 será menor y se medirá por mes | 🟡 casi |
| A2 | Secciones: Esta semana · Destacados (mejor nota / más reseñas) · Recientes · Próximos | NMT | ❌ | P1 |
| A3 | Cada sección con "ver todo ›" | NMT | ✅ | P2 |
| A4 | Próximos lanzamientos aparte, en lista compacta por fecha (sin cuadros grandes) | NMT | ❌ | P1 |
| A5 | Sin cuadros de colores con el nombre: si no hay portada, un marcador neutro discreto | NMT, Pitchfork | ❌ | P1 |
| A6 | Cabecera limpia: nombre, buscar, menú; la fila de meses dentro de Filtros | NMT | 🟡 | P1 |
| A7 | "Semana del 27 de noviembre · 137 discos" visible | NMT | 🟡 | P2 |
| A8 | Identidad propia: nombre, logo y estilo que no recuerden a la web de conciertos | usuario | ✅ Cara A / Side A | P1 |
| A9 | "Mejores notas recientes": lista corta con nota, artista y medio | ADM | ❌ | P1 |
| A10 | "Discos a seguir": portada + una frase de una reseña con su nota y medio | ADM | ✅ | P2 |
| A11 | Sin publicidad ni rastreo | NMT (Metacritic y ADM llenan la página de anuncios) | ✅ | — |

## 2. Tarjeta de disco

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| B1 | Portada real, cuadrada, protagonista | NMT, Pitchfork | 🟡 79 % de los publicados la tienen; no se ve en la primera pantalla | P1 |
| B2 | **Título del disco** (letra con remate) y **artista** debajo, sin repetir el nombre | NMT, Pitchfork | ❌ hoy el artista sale dos veces | P1 |
| B3 | Fecha · estilo en una línea | NMT | 🟡 | P1 |
| B4 | **Nota visible** tipo Metacritic: cuadro de color (verde ≥ 8, amarillo 6–7,9, rojo < 6) + nº de reseñas | Metacritic, AOTY | ❌ | P1 |
| B5 | Indicador de interés (nº de reseñas/fuentes) en puntos, como la popularidad de NMT | NMT | ✅ | P2 |
| B6 | Marca de tipo cuando no es estudio (Directo, Recopilatorio) | NMT | ✅ 29-nov (marca «Directo» en la tarjeta) | P3 |
| B7 | Guardar con un toque | NMT | ✅ | — |

## 3. Página del disco

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| C1 | Página propia que se puede compartir (hoy es una ventana con `#id`) | NMT | ✅ página propia `d/<id>.html` con vista previa | P2 |
| C2 | Migas: Artista / Disco | NMT | ✅ | P2 |
| C3 | Cabecera: portada + **título grande** + "de **Artista**" enlazado + tipo · fecha · sello | NMT | ✅ | P1 |
| C4 | **Nota media grande** + "según N reseñas" | Metacritic, AOTY | ✅ | P1 |
| C5 | **"Qué dice la crítica"**: medio, nota, fecha, primera frase, "leer reseña" | Metacritic, AOTY | ✅ | P1 |
| C6 | Acciones: Escuchar luego · Escuchado · Favorito | NMT | ✅ y Mi lista por estados | P2 |
| C7 | Géneros y estilos como etiquetas que filtran | NMT | ✅ los géneros de la ficha filtran | P2 |
| C8 | Escuchar en Qobuz, TIDAL, Apple Music, Spotify, Deezer, Bandcamp, YouTube | NMT | ✅ | — |
| C9 | Comprar en Bandcamp / Qobuz | NMT | ✅ 29-nov (apartado «Comprar» en la ficha: Bandcamp y Qobuz) | P3 |
| C10 | Lista de canciones con duración | NMT | ✅ desde Deezer (85 % de los discos) | P2 |
| C11 | "Más de este artista" con portadas | NMT | ✅ con portadas | P2 |
| C12 | Parecidos | — | ✅ | — |
| C13 | En qué listas de fin de año aparece | AOTY | ✅ | P2 |
| C14 | Dónde lo vimos (fuentes) y enlace a MusicBrainz | NMT | ✅ | — |
| C15 | Nota con palabra: "Muy favorable / Favorable / Dividida / Desfavorable" + "según N reseñas" | Metacritic | ✅ | P1 |
| C16 | Barra de reseñas positivas / mixtas / negativas con su número | Metacritic | ✅ (desde 3 reseñas con nota) | P1 |
| C17 | Filtrar las reseñas: todas, positivas, mixtas, negativas | Metacritic | ✅ | P2 |
| C18 | Cada reseña como tarjeta: fecha, nota en cuadro de color, medio, frase, "reseña completa ↗" | Metacritic, ADM | ✅ | P1 |
| C19 | Resumen del disco en 1–2 frases | Metacritic, AllMusic | ✅ 1–2 frases (comprobado) | P2 |
| C20 | Estados de ánimo y temas | AllMusic | ⛔ descartado (usuario, 29-nov): solo 55 de 3.982 discos (1,4 %) traen etiquetas de ánimo en las fuentes gratuitas | P3 |

## 4. Página de artista

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| D1 | Página del artista con sus discos | NMT | ✅ 29-nov (`?artista=`; desde la ficha y las sugerencias) | P2 |
| D2 | Origen ("de Nashville, EE. UU.") | NMT | ❌ | P3 |
| D3 | Discografía: álbumes, EP, directos | NMT | ❌ | P3 |
| D4 | Seguir al artista → sus novedades arriba en la portada | NMT | ✅ 29-nov («De los artistas que sigues», arriba en la portada) | P2 |

## 5. Descubrir (listado completo)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| E1 | Periodo: esta semana · 30 días · 90 días · año | NMT | ✅ atajos en Filtros | P1 |
| E2 | Familia (chips) y subgénero dentro | NMT | ✅ | — |
| E3 | Orden: más nuevos · mejor nota · más reseñados | NMT, Metacritic | ✅ | — |
| E4 | País del artista | NMT | ❌ | P3 |
| E5 | "Solo mis artistas" | NMT | ✅ 29-nov (Filtros → «Solo de mis artistas», `?mis=1`) | P2 |
| E6 | Contador de resultados y "cargar más" | NMT | ✅ | — |
| E7 | Búsqueda por artista, disco o sello | NMT | ✅ | — |
| E8 | Vista de galería y de lista compacta | RYM | ✅ | — |
| E9 | Tabla de todos los lanzamientos, ordenable por artista, disco, sello, género y nota | AllMusic | ✅ vista Tabla | P2 |
| E10 | Agrupar por día con una línea de tiempo para saltar de fecha | ListenBrainz | ✅ 29-nov (periodos de hasta 31 días por día, línea de tiempo para saltar) | P3 |

## 6. Lo mejor

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| F1 | Lo mejor del año: **lista numerada** con portada, nota, nº de reseñas | AOTY | ✅ lista numerada con portada, nota, nº de reseñas y listas | P1 |
| F2 | Por familia | AOTY | ✅ | — |
| F3 | Lo mejor del mes y de la semana | NMT (picks de semana/mes) | ✅ selector año / mes / semana | P2 |
| F4 | Listas de fin de año de la prensa (2019–2025) | — | ✅ | — |
| F5 | Orden ponderado por nº de reseñas (que un disco con 1 reseña no gane) | AOTY | ✅ media bayesiana | — |
| F6 | Opción "un disco por artista" en los rankings | RYM | ✅ 29-nov (casilla «Un disco por artista» en Lo mejor, `?uno=1`) | P3 |
| F7 | "Imprescindibles" del mes (los de mejor nota con un mínimo de reseñas) | AOTY (must-hear) | ✅ etiqueta y sección en la portada (nota ≥ 8 con ≥ 3 reseñas, configurable) | P2 |
| F8 | "Tal día como hoy": discos que cumplen años | AOTY (on this day) | ❌ | P3 |

## 7. Lo personal (sin cuentas: se guarda en el móvil)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| G1 | Escuchar luego | NMT | ✅ ("Mi lista") | — |
| G2 | Escuchados | NMT | ❌ | P2 |
| G3 | Favoritos | NMT | ❌ | P2 |
| G4 | Seguir artistas | NMT | ✅ 29-nov (botón Seguir en la ficha y en la página del artista) | P2 |
| G5 | RSS y calendario | NMT | ✅ | — |

## 8. Diseño

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| I1 | Títulos con letra con remate; datos con letra sin remate | NMT, Pitchfork | ❌ | P1 |
| I2 | Paleta sobria con un color de acento | NMT | ✅ (comprobado: un solo color de acento) | P1 |
| I3 | Jerarquía y espacios: una cosa importante por bloque | NMT | ✅ (comprobado) | P1 |
| I4 | Iconos propios, sin emojis | NMT | ✅ (comprobado en todo el código de la web) | P2 |
| I5 | Escritorio: rejilla de 4–6 columnas; página del disco en dos columnas | NMT | ✅ comprobado (29-nov) | P2 |
| I6 | Modo oscuro | — | ✅ comprobado (29-nov) | — |

## 9. Datos que necesita la web

| ID | Requisito | Fuente gratuita | Estado | Prio |
|---|---|---|---|---|
| J1 | Portadas en el 95 % de los publicados (hoy 79 %) | Deezer, Cover Art Archive, Bandcamp | ✅ 30-nov: 95,0 % (Deezer, Cover Art Archive, Bandcamp, revistas y, desde el 29-nov, Apple) | P1 |
| J2 | Primera frase de cada reseña | el propio RSS de la reseña | ❌ | P1 |
| J3 | Lista de canciones | MusicBrainz | ✅ 85 % | P2 |
| J4 | Origen del artista | MusicBrainz | ❌ | P3 |
| J5 | Popularidad | ListenBrainz (la que usa NMT) | ❌ | P3 |
| J6 | Discografía del artista | MusicBrainz | ❌ | P3 |

## 10. Validación (lo que faltó)

| ID | Requisito | Estado |
|---|---|---|
| K1 | Capturas de cada pantalla en móvil y escritorio en cada ejecución; **cada fase se publica solo si cumple todos sus requisitos** (lo valora la validación automática, no el usuario: `python -m scraper.validar --fase W2`) | ✅ |
| K2 | Pruebas automáticas de contenido: portada en la primera pantalla, título y artista visibles, nota visible si existe, sin cuadros de color | ✅ |
| K3 | Comparación lado a lado con NMT en las mismas pantallas | ❌ |
| K4 | Accesibilidad WCAG 2.1 AA | ✅ |
| K5 | Rendimiento móvil ≥ 90 | 🟡 83–87 |

## 10 bis. Idiomas (pedido el 28-nov-2026)

| ID | Requisito | Referencia | Estado | Prio |
|---|---|---|---|---|
| L1 | Web en español e inglés, con selector ES / EN en la cabecera | usuario | ✅ | P1 |
| L2 | Idioma inicial el del móvil; se recuerda la elección; enlace con `?lang=en` | NMT, buenas prácticas | ✅ | P1 |
| L3 | Textos en archivos por idioma (`site/i18n/es.json`, `en.json`); añadir otro idioma = un archivo más | buenas prácticas | ✅ | P1 |
| L4 | Familias y grupos de la taxonomía con nombre en los dos idiomas; fechas y números según el idioma | — | ✅ | P1 |
| L5 | Comprobación automática: todos los textos existen en los dos idiomas y no queda texto sin traducir | — | ✅ | P1 |
| L6 | Nombre propio: **Cara A** (en inglés **Side A**) y logo de etiqueta de disco | usuario | ✅ | P1 |

## 11. Procesos (lo que no se ve pero decide si la web es fiable)

| ID | Requisito | Cómo está hoy | Estado | Prio |
|---|---|---|---|---|
| P1 | **Cargar un año entero** (p. ej. 2025) cambiando solo la configuración | `ventana.anios_completos: [2025, 2026]` + ejecutar la Action en modo "completa". Radar de MusicBrainz y Deezer por meses, listas de fin de año y archivos paginados de las fuentes ya funcionan por año; **las listas de Wikipedia están escritas a mano para 2026** (hay que pasarlas a plantilla por año). Las fuentes que solo publican RSS no llegan tan atrás: la cobertura de 2025 será menor y se medirá por mes | 🟡 | P1 |
| P2 | **Recogida semanal** automática | Cada sábado: las ≈70 fuentes (RSS, listas, archivos), radar de MusicBrainz y Deezer de las últimas 3 semanas, MusicBrainz y Bandcamp para completar datos; cada día reanuda si algo quedó a medias; guarda y publica sola | ✅ | — |
| P3 | **Auditoría "¿perdemos discos?"** cada semana | Hoy el informe compara la web con cada fuente por mes, pero **no hay una comprobación contra listas externas completas**. Falta: tomar las listas de referencia (Wikipedia del mes con su columna de género, novedades de Metacritic, radar de MusicBrainz), quedarse con los de nuestros géneros y listar **los que no están y por qué** (descartado con motivo, o nunca visto → fuente que falta) | ❌ | P1 |
| P4 | **Validación automática del procesamiento** | (a) Pruebas de código en cada cambio ✅ (≈175 pruebas y 67 en navegador). (b) Comprobaciones de los datos en cada ejecución (formato, duplicados, fechas en la ventana, cada disco con fuente) 🟡. (c) La muestra revisada a mano como **conjunto de referencia**: en cada ejecución se recalcula el acierto y si baja, aviso ❌. (d) Comparar con la semana anterior: si una fuente o una familia cae de golpe, aviso 🟡 | 🟡 | P1 |
| P5 | **Estudio del estado del arte repetible** | `estudio/referencias.yaml` + `node estudio/capturar.mjs`: capturas y estructura de cada web de referencia (en directo o copia de archivo) | ✅ nuevo | — |
| P7 | Cada disco con sus **pruebas por fuente** (quién lo anunció, cuándo, con qué fecha) y una confianza | ArtistTrackarr | 🟡 hay fuentes y fechas, falta la confianza | P2 |
| P6 | Webs que bloquean (AOTY, RYM, AllMusic) | Bloquean a navegadores automáticos; la copia de archivo tampoco llega desde este entorno. No se salta el bloqueo (regla del usuario). Se estudian por su documentación, artículos y el código público que las lee | 🟡 | — |

## 12. Usabilidad y velocidad (revisión del 29-nov-2026)

Encontrado al revisar la web publicada en el móvil y frente al estudio (NMT, Metacritic, AOTY). Fase W8.

| ID | Requisito | Por qué | Estado | Prio |
|---|---|---|---|---|
| U1 | El botón «atrás» del móvil cierra la ficha | Antes salía de la web (la ficha no dejaba paso en el historial) | ✅ 29-nov | P1 |
| U2 | Filtros activos a la vista como etiquetas con × | Antes solo había un número en «Filtros» | ✅ 29-nov | P1 |
| U3 | Nota mínima y «solo con reseñas» | Lo primero que se filtra en Metacritic/AOTY | ✅ 29-nov | P1 |
| U4 | Buscador de subgéneros en el panel | 156 subgéneros en una lista larga | ✅ 29-nov | P2 |
| U5 | Reseñas plegadas (6 y «ver todas») | Fichas con 20–35 reseñas muy largas en el móvil | ✅ 29-nov (número en `data/config.yaml` → `web.resenas_visibles`) | P2 |
| U6 | Carga ligera | Antes: índice de 2,2 MB y la portada con ~6.800 elementos. Ahora la portada usa `data/inicio.json` (1,0 MB, 270 kB comprimido), ~2.100 elementos y el resto al bajar; el índice completo solo cuando hace falta | ✅ 29-nov | P1 |
| U7 | Reproductor de Deezer al pulsar | El reproductor se carga con cada ficha | ✅ 29-nov | P2 |
| U8 | Disco anterior / siguiente desde la ficha | Recorrer una semana sin cerrar la ficha | ✅ 29-nov (botones ‹ › y flechas del teclado) | P2 |
| U9 | Sugerencias en el buscador | Encontrar un artista sin escribirlo entero | ✅ 29-nov (artistas y discos; teclado: flechas, Intro, Esc) | P2 |
| U10 | Rendimiento móvil ≥ 90 medido solo | Se mide cada semana en la Action (`data/lighthouse.json`); 60 antes de U6, 70–77 antes del índice partido | ✅ 29-nov: 90–97 en la web publicada | P1 |
| E11 | Todos los años y meses con discos en Filtros, agrupados por año y con su número | Antes solo salían los meses de los últimos 5 meses ya publicados (pedido por el usuario, 29-nov) | ✅ 29-nov | P1 |
| E12 | Filtros rápidos de fecha a la vista: recientes, esta semana, 30 y 90 días, este mes, este año, próximos, todas | Pedido por el usuario (29-nov) | ✅ 29-nov | P1 |

Además pasan a W8 requisitos que no tenían fase: R39 (rendimiento), B6 (marca de directo/recopilatorio), E5 («solo mis
artistas»), E10 (línea de tiempo por día), I5 (escritorio en varias columnas, ya hecho; falta comprobarlo) e I6 (modo
oscuro, ya hecho; falta comprobarlo). G2 y G3 (escuchados, favoritos) ya los cubre la comprobación de C6.

## Plan, en orden

Cada fase: se construye → comprobaciones automáticas de cada requisito → `python -m scraper.validar --fase WN` en verde → se publica (al subir a `main` se publica solo). Las capturas se envían al usuario como información (29-nov: lo valora Claude contra los requisitos, no el usuario).

| Fase | Qué | Requisitos | Cómo se valida |
|---|---|---|---|
| **P-a** (a la vez que W1) | Auditoría "¿perdemos discos?" y validación automática con la muestra de referencia | P3, P4 | Sección nueva del informe con los que faltan y por qué; aviso en la Action |
| **W1** | Portada y tarjeta nuevas; identidad propia; tipografía | A1–A11, B1–B5, I1–I4 | `validar --fase W1` (prueba en navegador + capturas) |
| **W2** | Página del disco nueva, al estilo Metacritic: nota grande con palabra, barra positivas/mixtas/negativas, reseñas como tarjetas con frase; **web en español e inglés** | C1–C7, C13, C15–C19, J2, L1–L6 | `validar --fase W2` (prueba en navegador en ES y EN + datos) |
| **W3** | Lo mejor del año en lista numerada; lo mejor del mes y la semana; imprescindibles del mes | F1, F3, F7 | `validar --fase W3` |
| **W4** | Portadas al 95 % (automático en la recogida semanal); cargar otro año cambiando un número | J1, P1 | `validar --fase W4` |
| **W5** | Página de artista; seguir artistas; escuchados y favoritos | D1, D4, G2–G4 | `validar --fase W5` |
| **W6** | Canciones, más del artista, periodo semana/30/90 días, tabla ordenable | C10, C11, E1, E9, J3 | `validar --fase W6` |
| W7 | Extras: país, popularidad, discografía, comprar, estados de ánimo, un disco por artista, tal día como hoy | D2, D3, E4, C9, C20, F6, F8, J4–J6 | `validar --fase W7` |
| **W8** | Usabilidad y velocidad: atrás cierra la ficha, filtros a la vista, nota mínima, carga ligera, Lighthouse ≥ 90… | U1–U10, R39, B6, E5, E10, I5, I6 | `validar --fase W8` |

W1–W3 son las que convierten la web en algo útil y profesional; W4 en adelante la completan.
