# Plan de trabajo

Fuente de verdad del plan. Cada tarea tiene: **entradas** (de qué depende), **salida**, **cómo se
valida** (criterio comprobable), **quién** la hace y **estado**. Actualizado el 28-nov-2026.

**Plan único.** Incluye los requisitos de datos (`docs/requisitos.md`), los de la web y los procesos
(`docs/requisitos-web.md`, IDs A–K y P) y el estudio del estado del arte (`docs/estado-del-arte/README.md`).

## Estado (6-dic-2026)

El estado al día (cuánto está hecho, qué está en marcha y qué falta, con días) lo escribe solo `docs/estado.md`; el de **cada
petición del chat**, `docs/validacion.md` («Tus peticiones»). Lo que se ha cerrado en esta fase final del plan:

- **K1** reclasificar con los géneros nuevos · **K2** discos famosos (R43) y los reportados (R44) · **K3** reseñas por mes (se miden
  30 días después de acabar el mes) · **K4** respuestas ya dadas comprobadas solas (`data/respuestas.yaml`) · **K5** confianza de la
  fecha de cada disco y exactitud por fuente · **K6** fuentes candidatas probadas (`data/fuentes_candidatas.yaml`) y dos nuevas ·
  **K7** cargar 2025 (opcional, `ventana.anios_completos`).
- **W12**: confianza en la ficha (X20), lista plana al filtrar (X21), portadas lentas copiadas a la propia web (X22), «tal día como hoy» (F8).


## Bloque N · Lo que sigue (6-dic-2026, noche; pasos N1–N6 en `data/plan_cierre.yaml`)

En este orden: **N1** separar carga de datos y web (hoy chocan; no se empieza hasta que acabe la carga de 2025) · **N2** auditoría de mensajes
contra la web real (`docs/auditoria-mensajes.md` ya existe; falta revisar que cada prueba mide lo pedido) · **N3** velocidad y portadas · **N4–N6** mejoras
sacadas de AllMusic, AOTY y RYM (capturas en `docs/referencias/`). Cada una con su requisito y su prueba antes de darla por hecha.

## Lo que se hizo a mano y cómo queda automático

| Trabajo hecho en el chat | Qué queda | ¿Se repite solo? |
|---|---|---|
| Mapeo de 1.517 etiquetas | `data/mapeo_etiquetas.csv` (se reutiliza cada semana) + regla "sin palabra de género" | ✅ las nuevas: regla automática; las que tienen palabra de género esperan (Action con token o sesión) |
| Revisión de 60 discos | `data/revision_clasificacion.csv` | ❌ **solo se midió una vez** → pasa a ser el conjunto de referencia de V4 |
| 7 fallos de reglas encontrados | Código con pruebas | ✅ |
| Revisión de duplicados y descartes | Reglas nuevas con pruebas | ❌ la revisión no se repite → V2 y V3 |
| Estudio del estado del arte | `estudio/capturar.mjs` + `estudio/referencias.yaml` | ✅ repetible con un comando |
| Validación de la web | Pruebas de que funciona | ❌ **no se comprueba que se vea bien** → V7 |

## Bloque V · Validación automática de cada capa (lo primero)

Cada ejecución semanal mide cada capa contra referencias **independientes**, compara con la semana
anterior y pone un semáforo en el resumen de la Action. Si una capa cae por debajo de su umbral, la
Action lo marca en rojo y no publica en silencio.

| ID | Capa | Qué se mide, solo | Referencia | Umbral | Estado |
|---|---|---|---|---|---|
| V1 | Descubrimiento | % de discos de nuestros géneros que tenemos; **lista de los que faltan y por qué** (descartado con motivo, o nunca visto → fuente que falta) | Novedades de Metacritic, AnyDecentMusic, Wikipedia del mes (columna de género) | ≥ 90 % | ✅ `referencias` frente a Metacritic cada semana: 6,7 % perdidos (máx. 10 %), lista con el motivo |
| V2 | Duplicados | Discos con el mismo artista y título (o el mismo MusicBrainz) que siguen separados | Comparación interna | 0 | ✅ `duplicados` (0) |
| V3 | Descartes | Descartes por motivo y su cambio semanal; discos con ≥ 2 reseñas especializadas descartados como "otro género" | Semana anterior | sin saltos > 30 % | 🟡 historial y saltos ✅; falta el aviso de "descartado con ≥ 2 reseñas" |
| V4 | Clasificación | (a) acuerdo con el género de Wikipedia y de MusicBrainz/Discogs del disco; (b) acuerdo con la fuente especializada (hoy 94 %); (c) acierto sobre la muestra revisada, recalculado en cada ejecución | Wikipedia, fuentes, `revision_clasificacion.csv` | (b) ≥ 90 %, (c) ≥ 85 % | 🟡 (a) Wikipedia 98 % ✅ · (b) ✅ · (c) 79 % → regla de apoyo mínimo (41 de 45 en la simulación); se mide tras la recogida del 29-nov |
| V5 | Reseñas | % de reseñas emparejadas con su disco; notas fuera de rango; reseñas por disco frente a AnyDecentMusic | AnyDecentMusic | ≥ 80 % de las de ADM | ✅ AnyDecentMusic integrada; 52 % de discos con reseña |
| V6 | Datos por disco | Cobertura de portada, fecha, sello, idioma, enlaces | Semana anterior | portada ≥ 95 % (W4) | ✅ se mide con umbrales (portadas 80 % → W4) |
| V7 | Web | Pruebas de contenido (portada en la primera pantalla, título y artista, nota visible) + **capturas de cada pantalla en cada publicación**, guardadas para comparar | Capturas de la semana anterior | todas las pruebas | ✅ pruebas de contenido por requisito + capturas en cada ejecución, en ES y EN |
| V8 | Resumen | Semáforo por capa en la Action y en el informe; aviso si algo cae | — | — | ✅ fase `validar` y semáforo en la Action; puerta por fases (`--fase`) |

## Bloque W · Web (detalle en `docs/requisitos-web.md`)

| ID | Qué | Requisitos | Estado |
|---|---|---|---|
| W1 | Portada y tarjeta (estilo New Music Tracker); identidad propia | A1–A11, B1–B5, I1–I4 | ✅ publicada (#12); los 6 que faltaban (A3, A8, A10, B5, I2, I3) hechos en la rama: 20 de 20 |
| W1 | (añadido) Nombre propio "Cara A" / "Side A" y logo | L6 | ✅ |
| W2 | Página del disco (estilo Metacritic / AnyDecentMusic) **y web en español e inglés** | C1–C7, C13, C15–C19, J2, L1–L5 | ✅ 20 de 20, publicada (#13, 29-nov) |
| W3 | Rankings numerados, imprescindibles del mes, mejor de la semana | F1, F3, F7 | ✅ 3 de 3 (29-nov) |
| W4 | Portadas al 95 %; años por plantilla (cargar 2025 = cambiar un número) | J1, P1 | ✅ 30-nov (`validar --fase W4`: 2 de 2; portadas 95,0 %) |
| W5 | Artista, seguir, escuchados, favoritos | D1, D4, G2–G4 | ✅ 29-nov (`validar --fase W5`: 5 de 5) |
| W6 | Canciones, más del artista, semana / 30 / 90 días, tabla ordenable | C10, C11, E1, E9, J3 | ✅ 5 de 5 (29-nov) |
| W7 | Extras | D2, D3, E4, C9, F6, F8, J4–J6 (C20 fuera, decidido por el usuario) | ⏳ 8 de 9: falta F8 «tal día como hoy», que necesita otro año cargado (P1) |
| W8 | Usabilidad y velocidad (revisión del 29-nov) | U1–U10, R39, B6, E5, E10, I5, I6 | ✅ 29-nov (`validar --fase W8`: 18 de 18) |
| W9 | Navegación y usabilidad (estudio con fuentes, 4-dic) | X1–X9 | ✅ publicada (#26, 4-dic): 9 de 9 |
| W10 | Móvil Android (Pixel 9) y discos conocidos primero (peticiones del 4-dic) | X10–X14, R42, C21 | ✅ 7 de 7 en la rama; se publica con la reclasificación |
| W11 | Revisión de arriba a abajo (5-dic): idioma sin parpadeo, portadas en su sitio, «Limpiar», márgenes, ficha | X15–X19 | ✅ 5 de 5, publicada (6-dic)
| W12 | Confianza de la fecha, lista plana al filtrar, portadas propias | X20, X21, X22, P7 | ⏳ en la rama; se publica cuando la puerta cumple

**Orden:** V1–V8 y W1 a la vez → W2 → W3 → W4 → W5 → W6 → W7. Cada fase de la web se enseña con capturas
del móvil antes de publicarse.

Estados: ✅ hecha y validada · ⏳ en curso · ⬜ pendiente · 👤 necesita al usuario.

## Cómo encajan (qué va en paralelo y qué no)

```
            ┌────────────── en paralelo, sin esperar a nada ───────────────┐
            │ E1 fuentes nuevas · B3 rendimiento · documentación · pruebas  │
            └──────────────────────────────────────────────────────────────┘
A1 recoger ─► A2 etiquetas extra ─► A3 consolidar+clasificar ─► A4 mapear ─► A3' reclasificar ─► A5 informe ─► A6 web
   (fuentes en paralelo,              (servicios en paralelo)                                       │
    radar en paralelo,                                                                               ▼
    MusicBrainz en paralelo)                                   B1 muestra revisada ─► B2 ─► C1 petición a main ─► 👤 C2 Pages ─► C3 1.ª Action
```

- **Lo que no puede ser paralelo:** cada fase usa la salida de la anterior (no se puede clasificar
  un disco antes de recogerlo). Y cada web tiene un ritmo máximo: MusicBrainz 1 petición/1,1 s,
  Bandcamp 1/4 s (pedido por el usuario), iTunes 1/3,1 s.
- **Lo que sí va en paralelo:** dentro de cada fase, las webs distintas a la vez (6 fuentes, 4
  consultas a MusicBrainz, 6 discos en las etiquetas extra), y mi trabajo (pruebas, documentación,
  mejoras) mientras la máquina recoge.

## Corto plazo (esta semana): datos de 2026, calidad y publicación

### Bloque A · Datos de todo 2026

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| A1 | Recogida completa (fuentes, radares, listas anuales, MusicBrainz, Bandcamp) | `fuentes.yaml`, `config.yaml`, cachés | `data/candidatos.json`, `estado_fuentes.json`, `listas_anuales.json` | Todas las fuentes "ok" o con motivo; 0 bloqueos nuevos sin anotar; discos en cada mes de enero a diciembre | máquina (`scraper.pipeline`) | ✅ 66/67 fuentes ok (Rush On Rock: verificación anti-bots, anotada); todos los meses de 2026 y anuncios de 2027 |
| A2 | Etiquetas extra (Deezer, iTunes, Wikidata, Discogs, Last.fm) | A1 | candidatos enriquecidos | Consultas > 0 por servicio, sin bloqueos; baja el % sin subgénero | máquina | ✅ Deezer 3480, Discogs 561, Wikidata 147; 397 discos resueltos. iTunes (403) y Wikidata (429) pararon: respetado; iTunes se vuelve a probar la semana que viene a 1/4 s |
| A3 | Consolidar (duplicados, no-novedades) y clasificar | A2, `taxonomia.yaml`, `mapeo_etiquetas.csv` | `data/discos.json`, `descartados.json` | ≥ 75 % con subgénero; coherencia con fuentes especializadas ≥ 90 %; duplicados dudosos revisados uno a uno | máquina + revisión mía | ✅ 85 % con subgénero, coherencia 94 %; 15 parejas dudosas revisadas → 3 reglas nuevas (abreviaturas, título idéntico, ediciones ampliadas); quedan 9 que son discos distintos |
| A4 | Mapear etiquetas nuevas | etiquetas pendientes de A3 | `mapeo_etiquetas.csv` | 0 pendientes o justificadas; ids validados contra la taxonomía (automático) | Wikidata + yo (plan Pro, en sesión) | ✅ **0 pendientes**: 1517 revisadas en sesión (306 a subgénero), 3202 por la regla "sin palabra de género" (muestra revisada); 0 ids rechazados |
| A5 | Informe | A3–A4 | `docs/informe.md` | Todas las secciones con datos de enero a diciembre; cifras coherentes entre secciones | máquina | 🟡 generado cada semana; la parte de validación pasa a V8 |
| A6 | Web con los datos de 2026 | A5 | `site/data/*` | Pruebas de navegador en verde, 0 infracciones de accesibilidad, revisión visual en móvil | máquina + yo | ❌ publicada, pero **la revisión visual falló** (sin portadas arriba, notas y artistas poco claros) → bloque W y V7 |
| A7 | "Lo mejor del año" con 2026 | A3 + listas anuales | vista en la web | Ranking 2026 coherente (discos con más reseñas/nota/listas arriba); 2025 por listas | yo | 🟡 orden ponderado hecho; presentación → W3 |

### Bloque B · Calidad medida

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| B1 | Revisar una muestra de 60 discos (subgéneros correctos, parciales o no) | A3 | `data/revision_clasificacion.csv` + aciertos en el informe | Objetivo: ≥ 85 % correctos o parciales; cada error explicado y, si es de reglas, corregido | yo (plan Pro, en sesión) | ✅ 98 % correctos o parciales (79 % correctos); 4 causas corregidas en las reglas (ver abajo) |
| B2 | Revisar descartes por regla (muestra de cada motivo) | A3 | notas en el informe | Ningún disco nuevo descartado por error en la muestra | yo | ✅ una vez (4 fallos corregidos) → **se automatiza en V3** |
| B3 | Rendimiento de la web (Lighthouse, móvil) | web actual | cifras en `docs/requisitos.md` | Rendimiento ≥ 90 y accesibilidad ≥ 95 en móvil | yo | 🟡 hecho: 83–87 (antes 56) y accesibilidad 100; repetir con la web publicada |
| B4 | Cobertura por campo, coherencia, duplicados | A3 | informe § Calidad | Se publica cada semana | máquina | ✅ (con 5 meses) |

### Bloque C · Publicación

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| C1 | Petición para pasar los cambios a `main` | A6, B1 | petición en GitHub | Pruebas de GitHub en verde | yo | ✅ #1 fusionada |
| C2 | Aprobar la petición y activar GitHub Pages | C1 | web pública | Settings → Pages → Source: GitHub Actions | 👤 | ✅ web en https://estebancobo-dot.github.io/novedades-discos/ |
| C3 | Primera ejecución de la Action en `main` | C2 | web publicada + datos | Ejecución en verde; la web abre en el móvil; resumen sin fuentes nuevas con problemas | máquina (👤 la lanza o espera al sábado) | ✅ semanal en marcha |

### Lo que encontraron B1 y B2 (28-nov) y cómo se corrigió

| Problema | Ejemplo | Corrección | Prueba |
|---|---|---|---|
| Disco y sencillo con el mismo nombre en MusicBrainz: a veces se cogía el sencillo y el disco se descartaba | Willie Nelson – *Dream Chaser* | A igualdad, gana el disco (`musicbrainz.py`); se repiten las 338 búsquedas que dieron sencillo/EP | `test_mb_disco_y_sencillo_con_el_mismo_nombre_elige_el_disco` |
| "¿Es de nuestros géneros?" no miraba la tabla de etiquetas: screamo, bedroom pop… contaban como "otro género" | Roman Candle (screamo) | La comprobación usa también `mapeo_etiquetas.csv`; "electropop" pasa a "ninguno" (traía Pitbull y K-pop) | prueba de extremo a extremo |
| Webs especializadas marcadas como mixtas: sus discos sin etiquetas se perdían | Blues Blast (90), Loudwire (108), Blues Rock Review (15) | `familia_sin_subgenero` en `fuentes.yaml`: sin etiquetas de género, la familia de la web | `test_familia_por_defecto_de_fuente_mixta_solo_sin_genero_ajeno` |
| "Box set" en la descripción de un disco nuevo (formatos de venta) se leía como reedición | Darkthrone – *Pre-Historic Metal* | Regla estricta para descripciones largas (`reedicion_en_descripcion`) | `test_reedicion_en_descripciones_largas_...` |
| La categoría amplia de Discogs "Folk, World, & Country" daba "contemporary folk" | Morgan Myles (country) | Se ignora entera; "country"/"blues" explícitos suman su familia | `test_categoria_amplia_de_discogs_...` |
| "Experimental" o "avant-garde" a secas metían en metal discos de electrónica, clásica o hip hop | Hildur Guðnadóttir, Skrillex | Subgéneros frontera: solos no bastan en fuentes mixtas | revisados los 59 que cambian |
| Reediciones que la fuente etiqueta "Reissues"/"Box sets" | Rainbow – *In Concert 1976* | `etiquetas_no_nuevo` en `config.yaml` | `test_la_fuente_lo_etiqueta_como_reedicion_o_caja` |

Decisiones que no se tomaron (y por qué): **no** recortar subgéneros con poco peso (quitaba tantos buenos
como malos: The Jayhawks perdía "americana"); **no** poner subgénero por defecto a Heavy Harmonies (sería
inventar: mezcla hard rock, AOR, metal y glam). Errores conocidos que quedan: Blackhaine (rap) entra en
Blues por una etiqueta de MusicBrainz; Kontrast – *Imperium – Proteus* se trató como edición ampliada (dudoso).

## Medio plazo (próximas semanas): funcionamiento solo y mejora continua

| ID | Tarea | Entradas | Salida | Cómo se valida | Quién | Estado |
|---|---|---|---|---|---|---|
| D1 | Token de Claude Code (plan Pro) para mapear etiquetas en la Action | 👤 `claude setup-token` | secreto `CLAUDE_CODE_OAUTH_TOKEN` | La Action semanal aplica respuestas válidas (paso "Claude clasifica") | 👤 (opcional) | ⬜ menos necesario: desde el 28-nov la regla "sin palabra de género" resuelve sola los nombres (85 % de las etiquetas nuevas); las pocas con palabra de género esperan a la Action con token o a una sesión, sin bloquear nada (salen en "Sin subgénero") |
| D2 | Vigilancia semanal | Action | resumen de cada ejecución | Si una fuente sale "vacía", "bloqueada" o "error" dos semanas seguidas, se revisa su patrón | máquina + yo | ⬜ |
| E1 | Búsqueda continua de fuentes (synth/dark, punk, blues, cantautores) | `docs/fuentes.md` | fuentes nuevas probadas | Cada fuente nueva probada con `scraper.probar` y documentada con su motivo | yo | ⏳ continuo |
| E2 | Listas de fin de año 2026 (salen en diciembre–enero) | Year End Lists, plantillas por año | "Lo mejor de 2026" con listas | La vista muestra las listas de 2026 | máquina (automático) | ⬜ |
| F1 | Revisar AOTY, RYM y AllMusic con el navegador del usuario | 👤 navegador | `docs/estado-del-arte/README.md` | Ficha de disco y filtros de las 4 webs descritos | 👤 + yo | 🟡 Metacritic en directo ✅; AOTY/RYM/AllMusic bloquean: estudiadas por su documentación y el código abierto que las lee; verlas en directo necesita el navegador del usuario |
| F2 | Mejoras de la web que salgan de F1 y del uso real | F1, opiniones del usuario | cambios en `site/` | Pruebas de navegador y accesibilidad en verde | yo | ⬜ |

## Largo plazo (opcional, a decidir por el usuario)

| ID | Idea | Qué haría falta | Coste |
|---|---|---|---|
| G1 | Años anteriores (2025, 2024…) completos | Más ventana en `config.yaml`; más horas de recogida | 0 € |
| G2 | Recomendaciones a partir de "Mi lista" | Solo en el navegador, con subgéneros y parecidos | 0 € |
| G3 | Avisos (correo o móvil) de discos de tus artistas | RSS ya existe; avisos al móvil requieren un servicio externo | 0 € con RSS |
| G4 | Notas y listas de usuarios | Cuentas y servidor: deja de ser una web estática gratuita | coste y mantenimiento |

## Hecho y validado

| ID | Tarea | Cómo se validó |
|---|---|---|
| H1 | Fuentes verificadas (≈70) y documentadas | Cada una probada con el robot real (`docs/fuentes.md`) |
| H2 | Taxonomía con alias y mapeo de etiquetas; desde el 5-dic, **pensada para discos** (9 familias, 54 subgéneros, aprobada por el usuario) | Prueba de coherencia; `taxonomia_util` (≥ 10 discos por subgénero, ninguna familia > 30 %); `docs/taxonomia.md` |
| H3 | Web: cuadrícula, ficha, filtros, Mi lista, orden, calendario, lo mejor, RSS, .ics, app instalable | 50 comprobaciones en navegador (móvil y escritorio) |
| H4 | Robustez: reanudar, lecturas guardadas, escrituras atómicas, 429, fuentes que fallan | Pruebas unitarias y de extremo a extremo |
| H5 | Pruebas en GitHub en cada envío (cobertura ≥ 70 %, accesibilidad WCAG 2.1 AA) | Ejecuciones en verde en GitHub |
| H6 | LLM solo con el plan Pro; API de pago desactivada | Pruebas con cliente falso |
| H7 | Velocidad: fuentes, radar y etiquetas en paralelo sin pasar del ritmo de cada web | Prueba de ritmo con hilos; recogida real |
| H8 | Calidad medida en el informe y consolidación (duplicados, no-novedades) | Revisión manual de cada unión y descarte |

## Actualización 8-dic: mejoras por fase
Cada fase tiene ahora su lista de opciones gratuitas en `docs/mejoras-por-fase.md` (tarea N0.23); orden de trabajo vivo en `docs/tareas.md` (`python -m scraper.tareas --siguiente`).
