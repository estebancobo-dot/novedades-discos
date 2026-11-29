# Validación automática · 2026-11-29

Generado por `python -m scraper.validar` (cada semana en la Action). Cada requisito de `data/requisitos.yaml` se comprueba solo, con los datos; nada se revisa a mano.

🟢 cumple · 🟡 aviso · 🔴 no cumple · ⚪ sin datos todavía · ⚫ sin comprobación automática

## Por capa

| Capa | 🟢 | 🟡 | 🔴 | ⚪ | ⚫ |
|---|---:|---:|---:|---:|---:|
| alcance | 1 | 0 | 0 | 0 | 0 |
| clasificacion | 7 | 0 | 0 | 0 | 0 |
| datos | 2 | 0 | 3 | 0 | 3 |
| descubrimiento | 2 | 0 | 0 | 0 | 0 |
| estudio | 2 | 0 | 0 | 0 | 0 |
| fuentes | 12 | 1 | 0 | 0 | 4 |
| informe | 1 | 0 | 0 | 0 | 0 |
| procesos | 9 | 3 | 1 | 0 | 2 |
| publicacion | 1 | 0 | 0 | 0 | 0 |
| reglas | 4 | 0 | 0 | 0 | 0 |
| validacion | 4 | 0 | 0 | 0 | 1 |
| web | 59 | 0 | 1 | 0 | 24 |

**Total: 147 requisitos** · cumplen 104 · aviso 4 · no cumplen 5 · sin datos 0 · sin comprobación 34

## Cambios bruscos frente a la ejecución anterior

- fuente «americanauk»: 48 → 385
- fuente «americanahighways»: 49 → 241
- fuente «pauseandplay»: 144 → 1096
- fuente «bluesblast»: 22 → 226
- fuente «sideline»: 75 → 578
- fuente «angrymetalguy»: 51 → 587
- fuente «distortedsound»: 31 → 337
- fuente «louderthanwar»: 24 → 0
- fuente «radar_musicbrainz»: 142 → 2284
- fuente «radar_deezer»: 53 → 967
- motivo «EP»: 118 → 185
- motivo «fuera de la ventana»: 90 → 157
- motivo «no es nuevo»: 80 → 474
- motivo «otro género»: 326 → 510
- motivo «reedición o formato especial»: 206 → 296
- motivo «tipo excluido»: 42 → 106
- fuente «louderthanwar» ha dejado de dar discos (24 → 0)

## Comprobaciones que fallan o avisan

- 🔴 **cobertura_campos**: 3896 discos ya publicados — portada 87.8, fecha_exacta 84.7, sello 74.1, pistas 83.7, subgenero 80.0, enlace_escucha 79.5
    - portada: 87.8 % (mínimo 95 %)
    - fecha_exacta: 84.7 % (mínimo 85 %)
    - enlace_escucha: 79.5 % (mínimo 80 %)
- 🔴 **cobertura_portadas**: mínimo 95 % — 87.8
- 🔴 **canciones**: 0 de 4013 fichas con lista de canciones — 0.0
- 🔴 **sin_secretos**: error al comprobar: FileNotFoundError: [Errno 2] No such file or directory: '/home/user/novedades-discos/site/d/aether-realm-season-of-bloodshed.html' — None
- 🟡 **descartes_con_resenas**: descartados con 2 o más reseñas especializadas (revisar la regla) — 2
    - Laurelyn Dossett – How Many Moons?: EP según MusicBrainz
    - The Darkness – Crock of Hits: clasificación: fuente mixta y ningún subgénero de la taxonom
- 🟡 **fuentes_por_familia**: fuentes especializadas por familia (mínimo 5; además cuentan las generales y los radares) — country 21, hardrock 17, rockmetal 4, blues 5, punkgarage 1, indiepop 1, synthdark 4
    - rockmetal: 4
    - punkgarage: 1
    - indiepop: 1
    - synthdark: 4
    - cantautores: 0
- 🟡 **anios_por_plantilla**: fuentes por año con plantilla; excepciones con motivo (se añade su dirección cada año) — 5
    - countryuniverse_mejores: la dirección lleva el día de publicación: para otro año se añade aquí
    - grtr_mejores: es una entrada del blog sin el año en la dirección (?p=número): para otro año se añade aquí
    - rushonrock_blues: la dirección lleva el día de publicación: para otro año se añade aquí
    - rushonrock_mejores: la dirección lleva el día de publicación: para otro año se añade aquí
    - scm_radar: el nombre de cada artículo cambia cada año y cada semestre: para otro año se añade su dirección aquí
- 🟡 **pruebas_por_fuente**: cada disco con fuente y fecha; falta la confianza por fuente (P7) — 60.8

## Fases de la web: ¿se pueden publicar?

Una fase se publica solo si cumplen **todos** sus requisitos (`python -m scraper.validar --fase W2`).

| Fase | Cumplen | Faltan |
|---|---|---|
| W1 | 🟢 20 de 20 | — |
| W2 | 🟢 20 de 20 | — |
| W3 | 0 de 3 | F1, F3, F7 |
| W4 | 0 de 2 | J1, P1 |
| W5 | 0 de 5 | D1, D4, G2, G3, G4 |
| W6 | 0 de 5 | C10, C11, E1, E9, J3 |
| W7 | 0 de 10 | D2, D3, E4, C9, C20, F6, F8, J4, J5, J6 |

## Todos los requisitos

| ID | Requisito | Capa | Estado |
|---|---|---|---|
| R1 | Web de novedades de country/americana/folk y hard rock/AOR | alcance | 🟢 cumple |
| R2 | Solo discos en inglés | reglas | 🟢 cumple |
| R3 | "Mejor que el mercado" frente a AOTY (más discos, antes, subgénero correcto) y decirlo si  | descubrimiento | 🟢 cumple |
| R4 | Descartar EP | reglas | 🟢 cumple |
| R41 | Solo discos: nada de titulares de noticia (estrenos de canciones, fichajes, anuncios) | reglas | 🟢 cumple |
| R5 | Descartar reediciones / remasters | reglas | 🟢 cumple |
| R6 | Todo 2026 (enero–diciembre) además de los 5 últimos meses | descubrimiento | 🟢 cumple |
| R7 | "Lo mejor de cada año" | web | 🟢 cumple |
| R8 | Taxonomía cerrada del usuario con alias | clasificacion | 🟢 cumple |
| R9 | Familias "en foco" de agenda-conciertos (rock y metal, punk y garage, indie y pop-rock, bl | clasificacion | 🟢 cumple |
| R10 | Etiqueta nueva → LLM una sola vez → mapeo_etiquetas.csv | clasificacion | 🟢 cumple |
| R11 | Nunca crear subgéneros; proponerlos en el informe | clasificacion | 🟢 cumple |
| R12 | LLM solo con el plan Pro, sin pagar API | procesos | 🟢 cumple |
| R13 | Clasificación correcta | clasificacion | 🟢 cumple |
| R14 | Verificar cada fuente propuesta | fuentes | 🟢 cumple |
| R15 | 5 fuentes extra por familia | fuentes | 🟡 aviso |
| R16 | Usar todas las fuentes posibles | fuentes | 🟢 cumple |
| R17 | Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s | fuentes | 🟢 cumple |
| R18 | Captcha o bloqueo: no saltarlo, avisar | fuentes | 🟢 cumple |
| R19 | Respetar robots.txt | fuentes | 🟢 cumple |
| R20 | No inventar datos ni fuentes | datos | 🟢 cumple |
| R21 | Extensible sin código: nuevas fuentes solo con configuración | fuentes | 🟢 cumple |
| R22 | Wikipedia "List of 2026 albums" | fuentes | 🟢 cumple |
| R23 | Usar los repositorios compartidos (agenda-conciertos, radar de MusicBrainz, Deezer, UI de  | fuentes | 🟢 cumple |
| R24 | Year End Lists; evaluar Musicboard, MusicTaste, Shfl, New Music Tracker | fuentes | 🟢 cumple |
| R25 | Spotify, Tidal | fuentes | ⚫ sin comprobación automática |
| R26 | Artista, título, fecha, sello, subgéneros, etiquetas originales, portada, nº de pistas, ti | datos | 🔴 no cumple |
| R27 | Cuadrícula de portadas por semanas, lo más reciente arriba | web | 🟢 cumple |
| R28 | Ficha del disco | web | 🟢 cumple |
| R29 | Filtros: familia, subgénero múltiple, fechas (5 meses por defecto), sello, búsqueda | web | 🟢 cumple |
| R30 | Pensada para móvil | web | 🟢 cumple |
| R31 | Estática en GitHub Pages | publicacion | 🟢 cumple |
| R32 | Mejoras de UX del estudio (Mi lista, nota, orden, lista, compartir, calendario .ics, RSS,  | web | 🟢 cumple |
| R33 | Estudio de las funciones de AOTY, RYM, Metacritic, AllMusic | estudio | 🟢 cumple |
| R34 | Plan corto y OK antes de programar; un commit por fase | procesos | ⚫ sin comprobación automática |
| R35 | Action semanal | procesos | 🟢 cumple |
| R36 | Todo automático, sin sesión ni gasto | procesos | 🟢 cumple |
| R37 | Persistencia, tolerancia a fallos, reanudar | procesos | 🟢 cumple |
| R38 | Escenarios nominales, de borde, esquina y error | procesos | 🟢 cumple |
| R39 | Rendimiento | web | ⚫ sin comprobación automática |
| R40 | Secretos fuera del chat y del código | procesos | 🔴 no cumple |
| M1 | El informe debe dar: discos por familia y subgénero, % con subgénero, % en Bandcamp, disco | informe | 🟢 cumple |
| M2 | Subgéneros "frontera" (country-blues, southern-gospel, heartland-rock; melodic-metal, powe | clasificacion | 🟢 cumple |
| M3 | Un disco puede tener varios subgéneros | clasificacion | 🟢 cumple |
| M4 | Fuentes concretas de prensa, listados y sellos | fuentes | 🟢 cumple |
| M5 | Preguntas y explicaciones no técnicas | procesos | ⚫ sin comprobación automática |
| M6 | Fuentes de r/Music: Pause & Play, Hello Weimar Republic, Bandcamp Daily, Metacritic, AllMu | fuentes | 🟢 cumple |
| M7 | Repos: albumoftheyearapi, album-of-the-year-analysis, topic "allmusic", radares de Spotify | fuentes | ⚫ sin comprobación automática |
| M8 | Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBea | fuentes | ⚫ sin comprobación automática |
| M9 | Pruebas de concepto saltándose Cloudflare | fuentes | 🟢 cumple |
| M10 | ¿Tidal tiene API gratis? | fuentes | ⚫ sin comprobación automática |
| M11 | New Music Tracker | estudio | 🟢 cumple |
| A1 | Abrir en "Esta semana" (de viernes a jueves) con discos ya publicados | web | 🟢 cumple |
| A2 | Secciones: Esta semana · Destacados (mejor nota / más reseñas) · Recientes · Próximos | web | 🟢 cumple |
| A3 | Cada sección con "ver todo ›" | web | 🟢 cumple |
| A4 | Próximos lanzamientos aparte, en lista compacta por fecha (sin cuadros grandes) | web | 🟢 cumple |
| A5 | Sin cuadros de colores con el nombre: si no hay portada, un marcador neutro discreto | web | 🟢 cumple |
| A6 | Cabecera limpia: nombre, buscar, menú; la fila de meses dentro de Filtros | web | 🟢 cumple |
| A7 | "Semana del 27 de noviembre · 137 discos" visible | web | 🟢 cumple |
| A8 | Identidad propia: nombre, logo y estilo que no recuerden a la web de conciertos | web | 🟢 cumple |
| A9 | "Mejores notas recientes": lista corta con nota, artista y medio | web | 🟢 cumple |
| A10 | "Discos a seguir": portada + una frase de una reseña con su nota y medio | web | 🟢 cumple |
| A11 | Sin publicidad ni rastreo | web | 🟢 cumple |
| B1 | Portada real, cuadrada, protagonista | web | 🟢 cumple |
| B2 | Título del disco (letra con remate) y artista debajo, sin repetir el nombre | web | 🟢 cumple |
| B3 | Fecha · estilo en una línea | web | 🟢 cumple |
| B4 | Nota visible tipo Metacritic: cuadro de color (verde ≥ 8, amarillo 6–7,9, rojo < 6) + nº d | web | 🟢 cumple |
| B5 | Indicador de interés (nº de reseñas/fuentes) en puntos, como la popularidad de NMT | web | 🟢 cumple |
| B6 | Marca de tipo cuando no es estudio (Directo, Recopilatorio) | web | ⚫ sin comprobación automática |
| B7 | Guardar con un toque | web | 🟢 cumple |
| C1 | Página propia que se puede compartir (hoy es una ventana con #id) | web | 🟢 cumple |
| C2 | Migas: Artista / Disco | web | 🟢 cumple |
| C3 | Cabecera: portada + título grande + "de Artista" enlazado + tipo · fecha · sello | web | 🟢 cumple |
| C4 | Nota media grande + "según N reseñas" | web | 🟢 cumple |
| C5 | "Qué dice la crítica": medio, nota, fecha, primera frase, "leer reseña" | web | 🟢 cumple |
| C6 | Acciones: Escuchar luego · Escuchado · Favorito | web | 🟢 cumple |
| C7 | Géneros y estilos como etiquetas que filtran | web | 🟢 cumple |
| C8 | Escuchar en Qobuz, TIDAL, Apple Music, Spotify, Deezer, Bandcamp, YouTube | web | 🟢 cumple |
| C9 | Comprar en Bandcamp / Qobuz | web | ⚫ sin comprobación automática |
| C10 | Lista de canciones con duración | web | ⚫ sin comprobación automática |
| C11 | "Más de este artista" con portadas | web | ⚫ sin comprobación automática |
| C12 | Parecidos | web | 🟢 cumple |
| C13 | En qué listas de fin de año aparece | web | 🟢 cumple |
| C14 | Dónde lo vimos (fuentes) y enlace a MusicBrainz | web | 🟢 cumple |
| C15 | Nota con palabra: "Muy favorable / Favorable / Dividida / Desfavorable" + "según N reseñas | web | 🟢 cumple |
| C16 | Barra de reseñas positivas / mixtas / negativas con su número | web | 🟢 cumple |
| C17 | Filtrar las reseñas: todas, positivas, mixtas, negativas | web | 🟢 cumple |
| C18 | Cada reseña como tarjeta: fecha, nota en cuadro de color, medio, frase, "reseña completa ↗ | web | 🟢 cumple |
| C19 | Resumen del disco en 1–2 frases | web | 🟢 cumple |
| C20 | Estados de ánimo y temas | web | ⚫ sin comprobación automática |
| D1 | Página del artista con sus discos | web | ⚫ sin comprobación automática |
| D2 | Origen ("de Nashville, EE. UU.") | web | ⚫ sin comprobación automática |
| D3 | Discografía: álbumes, EP, directos | web | ⚫ sin comprobación automática |
| D4 | Seguir al artista → sus novedades arriba en la portada | web | ⚫ sin comprobación automática |
| E1 | Periodo: esta semana · 30 días · 90 días · año | web | ⚫ sin comprobación automática |
| E2 | Familia (chips) y subgénero dentro | web | 🟢 cumple |
| E3 | Orden: más nuevos · mejor nota · más reseñados | web | 🟢 cumple |
| E4 | País del artista | web | ⚫ sin comprobación automática |
| E5 | "Solo mis artistas" | web | ⚫ sin comprobación automática |
| E6 | Contador de resultados y "cargar más" | web | 🟢 cumple |
| E7 | Búsqueda por artista, disco o sello | web | 🟢 cumple |
| E8 | Vista de galería y de lista compacta | web | 🟢 cumple |
| E9 | Tabla de todos los lanzamientos, ordenable por artista, disco, sello, género y nota | web | ⚫ sin comprobación automática |
| E10 | Agrupar por día con una línea de tiempo para saltar de fecha | web | ⚫ sin comprobación automática |
| F1 | Lo mejor del año: lista numerada con portada, nota, nº de reseñas | web | 🔴 no cumple |
| F2 | Por familia | web | 🟢 cumple |
| F3 | Lo mejor del mes y de la semana | web | ⚫ sin comprobación automática |
| F4 | Listas de fin de año de la prensa (2019–2025) | web | 🟢 cumple |
| F5 | Orden ponderado por nº de reseñas (que un disco con 1 reseña no gane) | web | 🟢 cumple |
| F6 | Opción "un disco por artista" en los rankings | web | ⚫ sin comprobación automática |
| F7 | "Imprescindibles" del mes (los de mejor nota con un mínimo de reseñas) | web | ⚫ sin comprobación automática |
| F8 | "Tal día como hoy": discos que cumplen años | web | ⚫ sin comprobación automática |
| G1 | Escuchar luego | web | 🟢 cumple |
| G2 | Escuchados | web | ⚫ sin comprobación automática |
| G3 | Favoritos | web | ⚫ sin comprobación automática |
| G4 | Seguir artistas | web | ⚫ sin comprobación automática |
| G5 | RSS y calendario | web | 🟢 cumple |
| I1 | Títulos con letra con remate; datos con letra sin remate | web | 🟢 cumple |
| I2 | Paleta sobria con un color de acento | web | 🟢 cumple |
| I3 | Jerarquía y espacios: una cosa importante por bloque | web | 🟢 cumple |
| I4 | Iconos propios, sin emojis | web | 🟢 cumple |
| I5 | Escritorio: rejilla de 4–6 columnas; página del disco en dos columnas | web | ⚫ sin comprobación automática |
| I6 | Modo oscuro | web | ⚫ sin comprobación automática |
| J1 | Portadas en el 95 % de los publicados (hoy 79 %) | datos | 🔴 no cumple |
| J2 | Primera frase de cada reseña | datos | 🟢 cumple |
| J3 | Lista de canciones | datos | 🔴 no cumple |
| J4 | Origen del artista | datos | ⚫ sin comprobación automática |
| J5 | Popularidad | datos | ⚫ sin comprobación automática |
| J6 | Discografía del artista | datos | ⚫ sin comprobación automática |
| K1 | Capturas de cada pantalla en móvil y escritorio en cada ejecución; cada fase se publica so | validacion | 🟢 cumple |
| K2 | Pruebas automáticas de contenido: portada en la primera pantalla, título y artista visible | validacion | 🟢 cumple |
| K3 | Comparación lado a lado con NMT en las mismas pantallas | validacion | 🟢 cumple |
| K4 | Accesibilidad WCAG 2.1 AA | validacion | 🟢 cumple |
| K5 | Rendimiento móvil ≥ 90 | validacion | ⚫ sin comprobación automática |
| P1 | Cargar un año entero (p. ej. 2025) cambiando solo la configuración | procesos | 🟡 aviso |
| P2 | Recogida semanal automática | procesos | 🟢 cumple |
| P3 | Auditoría "¿perdemos discos?" cada semana | procesos | 🟢 cumple |
| P4 | Validación automática del procesamiento | procesos | 🟡 aviso |
| P5 | Estudio del estado del arte repetible | procesos | 🟢 cumple |
| P7 | Cada disco con sus pruebas por fuente (quién lo anunció, cuándo, con qué fecha) y una conf | procesos | 🟡 aviso |
| P6 | Webs que bloquean (AOTY, RYM, AllMusic) | procesos | 🟢 cumple |
| L1 | Web en español e inglés, con selector ES / EN en la cabecera | web | 🟢 cumple |
| L2 | Idioma inicial el del móvil; se recuerda la elección; enlace con ?lang=en | web | 🟢 cumple |
| L3 | Textos en archivos por idioma (site/i18n/es.json, en.json) | web | 🟢 cumple |
| L4 | Familias y grupos con nombre en los dos idiomas; fechas y números según el idioma | web | 🟢 cumple |
| L5 | Todos los textos existen en los dos idiomas y no queda texto sin traducir | web | 🟢 cumple |
| L6 | Nombre propio: Cara A (Side A) y logo de etiqueta de disco | web | 🟢 cumple |
