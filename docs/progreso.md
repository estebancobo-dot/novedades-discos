# Progreso (se actualiza en cada paso)

Si la sesión se corta, la siguiente empieza por aquí. Cada línea de "Hecho" está subida a GitHub.

## Objetivo actual

**Validación automática y en profundidad de todas las capas y procesos frente a todos los requisitos**
(bloque V de `docs/plan.md`), y después la web nueva (W1–W7). Pedido por el usuario el 28-nov-2026:
"revisar todo automático y al 100 % en profundidad, de todas las capas y procesos; todo reanudable".

## Pasos

| # | Paso | Estado |
|---|---|---|
| 1 | `CLAUDE.md` + este archivo (reanudar sin perder nada) | ✅ |
| 2 | `data/requisitos.yaml`: los 140 requisitos (datos R1–R40, revisión de mensajes M1–M11, web A–K, procesos P) con su capa y su comprobación automática | ✅ |
| 3 | `scraper/validar.py`: motor de comprobaciones → `data/validacion.json` + `docs/validacion.md` (semáforo por capa y por requisito) | ✅ 40 comprobaciones; pruebas en `tests/test_validar.py` |
| 4 | Comprobaciones con los datos que ya hay: duplicados (V2), cobertura de campos (V6), coherencia con fuentes (V4b), formato y fechas | ✅ primer resultado: 44 cumplen, 5 no cumplen (años escritos a mano, portadas 80 %, reseñas sin frase, sin canciones, cobertura), 79 sin datos (la web aún no informa) |
| 5 | Conjunto de referencia de la clasificación (`data/revision_clasificacion.csv` con subgéneros esperados) y su comprobación semanal (V4c) | ✅ 53 discos con respuesta esperada; hoy 79,2 % exactamente bien (mínimo 85 %): sobran subgéneros de etiquetas débiles de MusicBrainz → tarea de mejora medible |
| 6 | Acuerdo con el género de Wikipedia y de MusicBrainz/Discogs (V4a) | ✅ Wikipedia: 98,1 % (155/158) |
| 7 | Historial semana a semana y saltos por fuente, familia y motivo de descarte (V3) | 🟡 historial y avisos hechos (`data/historial_validacion.json`); falta el aviso de "descartado con ≥ 2 reseñas especializadas" |
| 8 | Descubrimiento frente a referencias externas: Metacritic, AnyDecentMusic (V1) | ✅ `scraper/referencias.py` (fase `referencias`): Metacritic "All New Music" 2026 → 97 en la web, **7 perdidos (6,7 %)**, 11 sin poder saber su género; lista de perdidos en `docs/validacion.md` |
| 9 | Reseñas frente a AnyDecentMusic (V5) | ✅ `scraper/resenas.py`: cada disco con página en AnyDecentMusic recibe **todas** sus reseñas (medio, nota, frase, enlace original): U2 pasa de 3 a 21. Comprobación `resenas_cobertura`: 52,5 % de los publicados con reseña. Falta: leer el archivo de ADM (solo hay páginas de los discos actuales: 15) |
| 10 | Web: pruebas de contenido + capturas automáticas de cada pantalla en cada publicación (V7) | ✅ resultados por requisito + capturas en `docs/capturas/` (portada, ficha y lo mejor; móvil y escritorio) en cada ejecución |
| 11 | Fase `validar` en el orquestador y semáforo en el resumen de la Action (V8) | ✅ fase `validar` en `scraper/pipeline.py`; en la Action: prueba en navegador → validar → guarda y pone el semáforo en el resumen |
| 12 | W1 portada y tarjeta (con capturas al usuario) | ✅ aprobada por el usuario; nombre **Cara A** (Side A) y logo; 🟡 hecha y con todas sus comprobaciones en verde; **encontrado y corregido el fallo de "sin carátulas"**: el marcador tapaba la portada aunque cargara (nueva comprobación automática: las portadas cargadas se ven). Falta: OK del usuario con capturas y publicar |
| 13 | W2 página del disco + idiomas | 🟡 hecha: estilo Metacritic (migas, título grande, nota con palabra, barra desde 3 reseñas, reseñas como tarjetas con frase, resumen limpio, sin portada = disco pequeño) y **web en español e inglés** (selector ES/EN, idioma del móvil, se recuerda, `?lang=en`; textos en `site/i18n/`; fechas y notas según el idioma; taxonomía traducida). Validación automática: `idiomas_completos`, `taxonomia_traducida` y prueba en navegador en inglés que falla si queda texto en español (probada metiendo un fallo a propósito). L1–L6 y las 7 de W2 en verde. Falta: OK del usuario con capturas y publicar |
| 14 | W3–W7 | ⬜ |
| 16 | Listas de fin de año del año en curso también descubren discos | ✅ código y configuración (`descubrir_en_listas_anuales`); comprobándose con una recogida real |
| 17 | Fuentes que sustituyen a Heavy Harmonies | ✅ Ultimate Classic Rock y Burning Minds/Art of Melody (`docs/fuentes.md`) |
| 15 | Por qué faltan los discos perdidos | ✅ 2 eran fallos de comparación y 1 un duplicado (corregidos: mismo nombre con "&", "and", "the"); quedan 5 reales con su causa |

## Avisos abiertos (los detectó la validación automática)

- **Louder Than War** (29-nov): responde con un **captcha** (SiteGround). Regla del usuario: no se intenta saltar.
  La recogida ya lo reconoce como bloqueo (`bloqueo.textos` en `data/config.yaml`) y deja la web; aviso al usuario.
  Si sigue, buscar otra fuente de reseñas de punk/post-punk/indie.
- **Heavy Harmonies** (principal fuente de AOR) sirve a las máquinas de GitHub unas reglas (robots.txt) que no
  permiten leerla; desde otras redes sí. Se respeta (regla del usuario). Tarea: **buscar fuentes de AOR que la
  sustituyan** (E1).
- Metal Planet y Blues Rock Review: vacías dos semanas **solo desde GitHub** (desde otras redes se leen). Se respeta; si siguen, buscar sustitutas (ver `docs/fuentes.md`).
- "First Songs" (Mike Hurley, 1964): corregido en MusicBrainz (búsqueda por título y apellido); sale en la próxima ejecución.
- Punk, indie y cantautores no tienen fuentes especializadas propias (E1).
- 5 discos perdidos frente a Metacritic (28-nov): The Mary Wallopers (solo sale en listas de fin de año: usarlas
  también para descubrir), Formal Sppeedwear, Faust, Dis Fig, "Miley" (ninguna fuente los tiene: buscar fuentes de
  krautrock/experimental, indie e industrial). Editors, Los Bitchos, Echo & the Bunnymen y Neil Young sí estaban:
  eran fallos de comparación ("&", "and", "the"), ya corregidos con `util.clave_nombre`.

## Publicado en `main`

- 28-nov-2026: petición #11 fusionada. Desde ahora **cada ejecución en GitHub valida todas las capas** (fases
  `referencias` y `validar`, prueba en navegador y semáforo en el resumen de la Action).

## Último paso hecho

Pasos 3, 4 y parte del 7 (28-nov-2026). Hallazgos reales: 12 direcciones con el año escrito a mano (impide cargar 2025 cambiando un número); portadas 80 %; punk, indie y cantautores sin fuentes especializadas propias.

## Siguiente paso

**Regla nueva (29-nov):** las fases las valora Claude contra los requisitos, no el usuario. Puerta:
`python -m scraper.validar --fase W2` (sale con error si algún requisito de la fase no cumple).

1. **W2 (+ lo que faltaba de W1)**: todo hecho en código y comprobado en el navegador (C1, C6, C7, C13, C17, C19,
   A3, A8, A10, B5, I2, I3). Falta **J2** (primera frase de cada reseña, hoy 8 %): el código ya la toma del extracto
   RSS de cada medio (sin datos de ficha ni artista/título delante). Además, **portadas desde el RSS** (Blues Blast,
   Americana UK, Angry Metal Guy) y **clasificación** con apoyo mínimo relativo (muestra: de 37 a 41 de 45).
   **Está corriendo una recogida completa** (`python -m scraper.pipeline --nueva`, desde las 07:41 UTC del 29-nov;
   MusicBrainz va a menos de 1 consulta/s: unas 3 h). Si la sesión se corta: relanzar `python -m scraper.pipeline`
   (sigue donde lo dejó). Al terminar: `node tests/e2e/web.mjs site` → `python -m scraper.validar --fase W2` → si
   sale bien, petición a `main`, fusionar y comprobar la web publicada.
1 bis. **Hecho en paralelo (29-nov, 13:10):** cargar otro año = cambiar un número (P1): Wikipedia y Loudwire por
   plantilla desde el primer año de la ventana; 5 artículos sueltos con motivo (`anio_escrito`).
   La recogida se cortó por un reinicio de la sesión a las ~12:40 y se reanudó (`pipeline2.log`): va por Bandcamp.
2. Después: W1 tenía 6 requisitos sin cumplir al publicarse (ya corregidos en esta rama); clasificación al 85 %;
   MelodicRock.com y Pride & Joy; archivo de AnyDecentMusic; fuentes de krautrock/experimental, indie e industrial.
   Vigilar Louder Than War (vacía en la recogida del 29-nov).
