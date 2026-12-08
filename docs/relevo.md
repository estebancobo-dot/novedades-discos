> **7-dic 17:00 — SEPARACIÓN EN PRODUCCIÓN.** `main` solo tiene código (280 ficheros); los datos van en `datos`. La web real
> (9394 discos) se publicó bien con ese sistema. Queda N1.10: cerrar cuando la carga 47849025649 (incremental, en `datos`, desde las
> 15:02 UTC) termine en success; al acabar, `datos` tendrá las cifras del pie (N4.21) y la web las mostrará tras la publicación que pide la Action.
> Siguiente en el orden de `docs/tareas.md`: N0.4, N0.10, N8.2, N0.7, N3.3, N3.4, N3.7, N7.1…

> **7-dic 16:30 — DOS CARRILES HECHOS (N1.1–N1.3, N1.7–N1.9, N1.11):** el código (main + rama de trabajo) ya no guarda los 18 009 ficheros de
> datos generados; viven en la rama `datos`. Léelo en `docs/arquitectura.md` §0 y en `CLAUDE.md`. En local: `git fetch origin datos &&
> python -m scraper.ramas superponer`. Falta N1.10 (prueba de humo: la carga 47849025649 está en marcha en `datos` y ya se publicó
> un cambio de la web a la vez; cuando acabe en success, cerrarla).

> **7-dic 16:00 — N1.1 y N1.2 HECHAS (rama `datos`).** Las cargas de datos (semanal.yml) hacen checkout de `datos`, traen el código de
> main (`python -m scraper.ramas sincronizar`) y solo suben a `datos`. La web se publica con el código de main + los datos de
> `datos` (`publicar.yml` → `python -m scraper.ramas superponer`). Lista de «datos generados» = `data/config.yaml` →
> `publicacion.datos_de_la_rama`. Falta (N1.3, N1.7–N1.11): sacar los datos generados de main, publicar-rama solo para código,
> datos de ejemplo para las pruebas del navegador, comprobación de separación, prueba de humo real, documentación.
> Si algo falla en la carga: `datos` se puede reconstruir desde main + una recogida; la rama de trabajo ya no guarda datos nuevos.

> **7-dic 14:20 — CARGA N0.13 TERMINADA Y BUENA** (run 47827807825, continuó desde `criticas`). Ahora 9394 discos (2025 = 4085);
> metal 2025 pasó del 8-19 % al 60-67 % de discos con reseña. `validar`: 0 rojos. Quedan excepciones de dic-2025 (indiepop,
> punk/garage; tarea N0.14). Hecho: merge, web regenerada (9394 páginas), pruebas. Siguiente: subir (scripts/subir.sh), dejar que
> `publicar-rama` lo lleve a main, comprobar la web real, y luego **N8.1** (listado del año por fecha y por mes) y **N1** (rama datos).

> **7-dic 13:00 — ESTADO REAL:** la carga N0.13 (run 47803719253) terminó en fallo en la fase `criticas` por HTTP 429 de Wikipedia
> (a la primera petición: IP compartida de GitHub). Quedaron guardadas `recoger` y `enriquecer`. Arreglo: `criticas` ya NO
> tumba la ejecución si Wikipedia frena (avisa, no insiste, usa la caché y deja seguir; `tests/test_criticas_bloqueo.py`).
> También se arregló la comprobación `trabajo_largo_en_github` (rota por mi cambio de publicar.yml). Siguiente: relanzar UNA vez
> (`modo=completa` continúa desde `criticas`); al acabar → merge, validar `resenas_por_mes`, publicar, N8.1, N1.

# Relevo (una página): leer esto primero si el contexto se corta o se resume

**7-dic 12:40: N1 es lo PRIMERO (el usuario lo exige: una mejora de la web no puede esperar a las cargas). Hecho N1.4–N1.6 (`publicar.yml` con cola propia). Falta la rama `datos` (N1.1–N1.3, N1.7–N1.11) en cuanto acabe la carga N0.13.** **7-dic 11:40: LEE `docs/cierre.md` (qué es «cerrado»: 8 tareas marcadas «Para cerrar» en `docs/tareas.md`, horizonte sábado 12-dic) y sigue `docs/tareas.md` «Orden de trabajo». El usuario está muy molesto por no ver un producto cerrado: no añadir tareas nuevas ni relanzar cargas largas sin necesidad; no subir a la rama mientras corre la carga (choques con publicar-rama).**

**Actualizado: 6-dic-2026 noche.** El usuario NO quiere cambiar de sesión: se sigue en la misma. Esto es solo un seguro por si el sistema resume o corta.

## Reglas del usuario (las que más se olvidan)
- Español sencillo, sin jerga. **No preguntarle cosas técnicas**: decidir y avisar en una frase.
- No cambiar nada sin que se pueda comprobar con prueba automática; no decir «hecho» sin evidencia. «No me engañes».
- Cada mensaje suyo se contesta enseguida y se apunta en `data/peticiones.yaml` (Q0xx; último Q095, mensaje 143).
- No saltarse captchas/bloqueos. No gastar dinero. Taxonomía cerrada. Todo en `data/*.yaml`.

## Qué está corriendo
- Action «Actualización de datos y web» id 47733267325 TERMINÓ a las 07:32 (solo fase recoger guardada, 14128 candidatos con 5704 de 2025). Relanzada 07:32 y TERMINADA a las 10:01 (13 fases). 2025 ya está: 8857 discos (2025-01…2027-04). Fusionada y subida 10:19; falta que `publicar-rama` la lleve a main y se despliegue la web. 10:30: N0.11 y N0.12 hechas; N0.13 en curso (relanzada `completa` 10:30 con más páginas de Angry Metal Guy 140, Distorted Sound 110, ReGen 40 para llegar a ene-2025; mirar `resenas_por_mes` al acabar). Pendiente tras la carga: N0.11 duplicados (2), N0.12 coherencia fuentes 88,6 %, N0.13 reseñas por mes, N0.10, R44, rama `claude/discografia-country-rock-web-a98s2b`, lanzada 14:49 UTC en modo `completa`
  (carga de 2025). Límite 340 min (hasta ~20:29 UTC). Puede cortarse: si pasa, relanzar
  `gh api repos/estebancobo-dot/novedades-discos/actions/workflows/semanal.yml/dispatches -f ref=claude/discografia-country-rock-web-a98s2b -f 'inputs[modo]=completa'`.
- Mientras corre: **no subir a la rama** (la publicación automática choca y da avisos de fallo; la carga no se rompe pero se evita). Se puede trabajar en local y hacer `git commit`.
- Cuando acabe llega un aviso de la PR #30: entonces `git fetch` + merge de la rama, `python -m scraper.web`, `python -m pytest -q`, `node tests/e2e/web.mjs site`,
  `python -m scraper.validar --puerta`, subir, y comprobar la web real con `URL_WEB=https://estebancobo-dot.github.io/novedades-discos/ node tests/e2e/vivo.mjs`.

## Lista detallada de tareas
`docs/tareas.md` (se escribe con `python -m scraper.tareas` desde `data/tareas.yaml`): 53 tareas, cada una con qué cambia, dónde y cómo se comprueba sola. Al hacer una: cambiar su `estado` y comprobar que su `valida` pasa.

## Qué sigue (pasos N1–N6 en `data/plan_cierre.yaml`; detalle en `docs/plan.md`, bloque N)
1. Cuando acabe la carga: fusionar a `main`, mirar R6, R44, R13.
2. N1 separar datos y web (rama `datos` aparte + publicación con cola propia). Hoy chocan: es lo que más molesta al usuario.
3. N2 auditoría de mensajes: `python -m scraper.auditoria` → `docs/auditoria-mensajes.md`; falta revisar a mano (con capturas) que cada prueba mide lo pedido, empezando por los mensajes 85, 109, 122, 123.
4. N3 medir velocidad de listados; copiar ~237 portadas. N4 discografía con tipo/orden + puesto del año; N5 géneros + «Under the radar»; N6 «Elige tu servicio».
   Referencias de diseño: `docs/referencias/{allmusic,aoty,rym}/LEEME.md` (solo capturas; no se sacan datos).

## Trampas ya vistas
- IDs de requisitos: no reutilizar (L1–L6 son del idioma; los nuevos son N1–N6). Hay prueba de claves repetidas.
- `X25`/`X26` en `tests/e2e/web.mjs` pueden ser inestables en GitHub: si falla solo ahí, hacerlas robustas, no saltarlas.
- Un commit con pruebas rotas se sube igual si encadeno `&&` mal: comprobar `pytest` antes de `git push`.

## 6-dic noche: la carga de 2025 se cortó a los 340 min sin guardar nada
Causa: GitHub la cortó a mitad de fase y la memoria de páginas (`data/cache/http`) no se pudo guardar («file changed as we read it»).
Arreglo (N7.4): el paso usa `timeout 320m` y acepta el código 124; la reanudación diaria (04:47 UTC) sigue donde quedó. Relanzada después.

## 7-dic 02:05: la carga se paró sola a los 320 min (como estaba previsto) y guardó la memoria
Se quedó en MusicBrainz 10100/16703 (7901 consultas hechas, guardadas en la memoria de páginas). No guardó datos nuevos porque la fase «recoger» no terminó.
Relanzada a las 02:10 con esa memoria: se espera que termine con ~3-4 h más (quedan ~6600 por mirar). Si vuelve a pararse a los 320 min, repetir: cada pasada avanza.

## 7-dic 19:00 — RELEVO (sesión al 90 % de tokens)
- **Hecho hoy en la web (subido, GitHub lo prueba):** N8.1–N8.5, N4.15, N4.17, N4.18, N4.19, N4.23, N0.6. **Cerradas:** N1.10 (datos en rama `datos`).
- **En marcha:** carga `completa` 47875607915 (semanal.yml, ref main, escribe a `datos`). Al acabar: comprobar pie con cifras en la web, y hacer N0.14, N0.4, N0.10 (clasificar ~175 etiquetas con aspecto de género en `data/mapeo_etiquetas.csv`, de la rama `datos`), N0.7.
- **Regla nueva (CLAUDE.md 10):** pruebas completas solo en GitHub; en local solo `node --check` + bloque rápido.
- **Sin datos, siguen:** N7.1 (X25/X26 robustas), N3.7, N3.5, N4.1/N4.22/N4.7 (código de scraper, efecto tras carga). **Bloqueadas por fuente:** N4.20 (logos reales), N4.11 (destacados de crítica: AllMusic/RYM bloqueados), N0.8 (Americana UK/Louder Than War).
- **PRIORIDAD 1 de la próxima sesión (N9.1, mensaje 182):** análisis UX/diseño pantalla por pantalla vs referencias y guías de internet (empezar por la ficha de disco). Hoy solo existe la comparativa de FUNCIONES (`data/comparativa_referencias.csv`: 105 capturas, 35 sí/40 parcial/30 no) y la revisión N8.2 contra nuestros requisitos. Falta: diseño, jerarquía, usabilidad, guías de internet. Resultado en `docs/analisis-ux.md`.
- **Recomendación de modelo (mensaje 183):** N9.1 (análisis UX/diseño, investigación en internet, decidir qué falla) pide una sesión con modelo potente (Opus) y esfuerzo alto; lo mecánico (N0.14, N0.4, N0.10, N0.7, N4.22, tras la carga `completa`) puede ir con Sonnet medio. El cambio de modelo lo hace el usuario en la sesión.
- **7-dic 19:30 — DECISIÓN DEL USUARIO (mensaje 188):** se sigue con Sonnet en esta sesión; las N9 van la semana que viene; **N9.1 se rehace desde cero** (el borrador de hoy, `docs/analisis-ux.md` y N9.2–N9.6, se borró). No lanzar sesión nueva con Opus.
- **N4.1 (revisada 7-dic):** `tipo` ya está en el 100 % de los discos pero solo con «álbum» (9.097) y «álbum (directo)» (348). Deezer da `record_type` single/ep solo en 130 discos (118 single, 12 ep): el valor es bajo; la pipeline descarta EP/single con pocas reseñas a propósito (`clasificar.py:181`). Si se quiere EP/single/recopilatorio en la ficha, habrá que decidir si entran en la lista; no hacer sin esa decisión.
- **N4.1 cerrada (mensaje 191):** el usuario decide que solo entran «álbum» y «álbum en directo»; ya es así (100 % de discos con `tipo`).
- **7-dic 19:40 — decisión del usuario (mensaje 199):** ya solo se espera a la carga `completa` y se cierran las tareas que dependen de ella (N0.14, N0.4, N0.10, N0.7, N4.22, N4.7 y el pie con cifras). Apuntada N4.26 (exportar/importar Mi música). N9 la semana que viene.
- 2026-12-07 22:50 UTC: la carga 47875607915 se cortó a propósito a los 320 min (fase recoger a medias, sin datos nuevos en datos); relanzada la completa para reanudarla.
- 2026-12-08 04:20 UTC: N4.22 y N4.7 hechas para 10 listas de 2025 con orden comprobado (BPM, RMR ×5, Synthpop Fanatic, Rush On Rock ×2 → `con_puesto: numerado`, lee el número de la página; Country Universe → `true`). Sin verificar y SIN marcar (no se inventa orden): hh_mejores, scm_*, holler, louder (no numera), grtr, paste, shfl, yearendlists, postpunk (varias secciones numeradas). Datos subidos a `datos` (3cad8194) y publicados.

## PLAN ÚNICO (8-dic 05:00 UTC, decidido por Claude; el usuario no tiene que elegir)
Orden fijo, sin parar: (1) Pruebas verdes tras el arreglo de X3 (N7.1 empieza de cero) → (2) N0.18 pruebas de casos borde de clasificación →
(3) N0.16 synthwave: medir faltantes frente a MusicBrainz y ampliar con cuidado (503 → parar) → (4) N0.19 medir cada fase con muestra revisada
(recoger, clasificar, enriquecer…) → (5) N0.17 Tidal: leer condiciones del servicio de enlaces antes de usarlo. Nunca poner Claude: el usuario no quiere el token.
Hecho hoy: N0.4, N0.15, N4.22, N4.7, N4.26, regla de palabras sin IA (mapear), auditoría docs/auditoria-carga.md.
- 2026-12-08 04:54 UTC: Pruebas en verde (X3 arreglada) y `main` al día. Lanzada carga completa (semanal.yml, modo completa) para estrenar: regla de palabras en mapear (sin IA) y radar por etiqueta del disco (synthwave…). Al terminar (aviso del bot): mirar cuántos discos synthwave hay (antes 166 en total, 5 de 100 de 2025), cuántas etiquetas pendientes quedan (antes 2.630) y que `validar` salga sin fallos. N0.18 hecha (29 casos). Siguiente: N0.19 (medir fases), N0.17 (Tidal).

## 8-dic · Gestión del proyecto (N0.22)
Tareas con `depende`/`bloqueo`/`pasos`; `python -m scraper.tareas --siguiente` da la siguiente lista; `docs/README.md` clasifica los docs. Orden: N0.20, N0.16 (esperan la carga) → N7.1 → N0.19 → N0.21 → N0.17 → resto; N9.1 la semana que viene.

## 8-dic · N0.19 empezada
Medido (docs/auditoria-carga.md §7): 4.073 descartados sin etiquetas, enriquecimiento resuelve 3,5 %. Cambio: géneros de Deezer como etiqueta (enriquecer.py). Siguiente: tras la carga, mirar `estado_fuentes.json → etiquetas_extra`; luego probar MusicBrainz por artista para radar_deezer y revisar `DISCOGS_TOKEN` (401).

## 8-dic · Tidal con datos reales
Enlace del usuario a «The Molotovs – Wasted on Youth» daba «no existe»: tidal.com/album/ID devuelve 404 (comprobado). Muestra de 60: 57 vivos, 3 muertos (5 %). `enriquecer.tidal_vivo` comprueba y quita los muertos (máx. 1.500 por carga, caché 60/14 días). Efecto real: en la próxima carga.

## 8-dic 08:00 · Pruebas rojas por previa obsoleta
`datos` queda a medias durante una carga larga: index.html (previa) se actualizó a las 04:55 pero site/data/inicio.json es de las 01:03 → "las primeras 6 tarjetas coinciden" falla (Doomsayer/Entropy, desempate por fama). Arreglo: `python -m scraper.web` tras `superponer` en pruebas.yml (web) y publicar.yml (regenera en 12 s). También test_criticas_bloqueo ya no depende de la rama datos.
