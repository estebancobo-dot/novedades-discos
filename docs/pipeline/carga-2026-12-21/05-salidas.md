# 05 · Fases de salida (informe, portadas, web, referencias, validar, auditoría, verificación, estado, publicar)

Fecha del análisis: 21-dic-2026. Solo lectura sobre el repo; todo lo medido se hizo en una copia de la rama `datos`
(`git worktree add --detach /tmp/claude-0/s/053082893942/scratchpad/copia origin/datos`, commit `9ea4d1817`; su código es idéntico al de `origin/main` `78af9f6ee`).
Para quitarla: `git -C /home/user/novedades-discos worktree remove --force /tmp/claude-0/s/053082893942/scratchpad/copia`.
Salidas de las pruebas: `/tmp/claude-0/s/053082893942/scratchpad/analisis/{web_mjs.log,validar.log,fluidez.log,fluidez.json,tareas_salida.txt}`.

## 0. Resumen en diez líneas

1. Todas estas fases **funcionan hoy con los 18.091 discos reales** de `datos`. Medido: informe 3,8 s · web 28,8 s · validar 15,7 s · auditoría 0,6 s · estado 1 s · `web.mjs` entero 8 min 12 s (496 ✓, 1 ✗) · `fluidez.cjs` 40 s (todos los presupuestos dentro).
2. La única comprobación en rojo de `web.mjs` (**X132**) es **falsa**: lee `.github/workflows/pruebas.yml` y la rama `datos` tiene los workflows viejos (`NO_SINCRONIZAR` incluye `.github/*`). Lo mismo afecta a las tres comprobaciones de `validar` que leen `semanal.yml`/`publicar.yml` (`validar.py:1486, 2009, 2018`). Arreglo de 1 línea en `semanal.yml`.
3. **El cuello de botella no es el tiempo, es el tamaño**: con la configuración actual (`propias_variantes: [200, 1000]`) el sitio pasaría de 458 MB a **1,1–1,6 GB**, por encima del 1 GB de Pages. Nadie lo vigila (`alarmas_limites` existe en `almacen.py:608` pero `validar` no la llama).
4. Portadas con el tope actual: **1 ejecución** para CAA (383 ≤ 600) y ext (28 ≤ 400), **12 ejecuciones** para las copias propias base (5.502 ÷ 500) y **≈ 50 ejecuciones** para las variantes (19.756 ÷ 400). Con topes subidos y paralelismo, **1 sola ejecución de ≈ 45–60 min**.
5. `portadas` y `web` son fases **críticas**: si fallan (o `web` rompe un presupuesto) la carga se para y `validar`/`auditoría` no corren. `portadas` no debería ser crítica.
6. `auditoría` corre dentro del pipeline **antes** de `web.mjs` y de la validación final: `docs/auditoria-mensajes.md` sale siempre con la prueba de navegador de la ejecución anterior (tarea existente D.5.1).
7. `web.mjs` en `semanal.yml` va en un solo proceso (8 min aquí); `Pruebas` lo parte en A/B/C (`tests/e2e/web_paralelo.sh`).
8. 3 ids de disco duplicados (`discos.json` 18.091 → 18.088 páginas `d/` y `data/d/`).
9. `tamano_ficheros` ya da 🔴: `discos.json` = 71,5 MB = 136 % de 50 MiB. `novedades.db` 69,6 MB sube con cada punto de control (aviso GH001 en los logs). El límite duro de GitHub es 100 MB.
10. Tiempo total de estas fases tras terminar `artistas`: **≈ 1 h 20 min la primera vez** (50 min son portadas CAA) y **≈ 35–40 min** en las siguientes (sin portadas). Más 2 min 37 s de `publicar.yml` (medido).

## 1. Qué hace cada fase hoy (dónde, cómo, cuánto tarda)

Orden real (`scraper/pipeline.py:40-55`): … `artistas` → `informe` → `portadas` → `web` → `referencias` → `validar` → `auditoria`.
No críticas (`config.yaml:persistencia.fases_no_criticas`, `pipeline.py:91`): informe, referencias, auditoria. **Críticas: portadas, web, validar.**
Después, en `semanal.yml` (pasos tras el pipeline, líneas ~170-215): playwright + `python -m scraper.web --previa` + `web.mjs` (solo si `resultado=ok`) + Lighthouse (sobre la web **publicada**, no la nueva) + `validar` + commit/push + caché + pedir `publicar.yml`.

| Fase | Fichero:línea | Qué hace | Entradas → salidas | Tiempo |
|---|---|---|---|---|
| informe | `scraper/informe.py:56` `main` (325 líneas) | Tablas de cobertura, duplicados por artista (O(k²) por artista), fuentes, descartes | `data/discos.json`, descartados, estado_fuentes, mapeo → `docs/informe.md` (atómico, `:34`) | **3,8 s** medido (Actions ≈ 5-10 s) |
| portadas | `scraper/portadas.py:488` `main` | (1) CAA 250/500 px a `site/img/caa` serial, 1 cada `intervalo: 3` s, tope 600 (`:496-526`); (2) revistas a `img/ext` (`copiar_ext :113`, tope 400, 1,2 s); (3) copia propia webp 400 px a `img/p/<hash>.webp` (`copiar_propias :295`, tope 500 y 1500 s, 8 hilos para no-CAA); (4) variantes `-200` (local) y `-1000` (descarga) (`copiar_variantes :413`, tope 400 y 600 s, **en serie**) | `discos.json`, `portadas_sin.json`, `portadas_ext_sin.json`, `portadas_propias_sin.json` → `site/img/{caa,ext,p}` | CAA: ≈ 6,7 s por imagen (el registro #89 dio 5,8 min por 71 con 1,2 s → 4,9 s/imagen, +1,8 s del intervalo nuevo) → 383 ≈ **43 min** (no medido con intervalo 3); ext 28 ≈ 1-2 min; propias 500 ≈ 2-10 min; variantes 400 ≈ 10 s (-200) o 6 min (-1000) |
| web | `scraper/web/principal.py:30` `main` + `fichas.py`, `artistas.py`, `feeds.py`, `manifiesto.py`, `previa.py` | Genera `site/data/{discos,inicio,inicio_resto,base,anio/,fichas/,d/,artistas/,mejores,listas}`, `site/d/*.html`, `site/a/*.html`, RSS (40), ICS (12), sitemap, previa de `index.html`; escritura atómica por carpeta (`comun.py:48`); falla si falta artistas/popularidad/fama (`exigir_entradas`) o si un tipo pasa su presupuesto (`manifiesto.py:47`) | `data/*.json` + `site/img` → `site/` | **28,8 s** medido (75.641 ficheros, 458 MB reales) |
| referencias | `scraper/referencias.py:119` `main` | Lee Metacritic y ListenBrainz «fresh releases»; por cada disco que no está en la web/descartes pregunta a MusicBrainz (1 búsqueda + 1 artista ≈ 2-3 llamadas × 1,1 s) | → `data/referencias.json` | Última vez 14-dic: 148 + 232 items, ≈ 104 con consulta a MB → **≈ 5-8 min** (no medido; lo hace la red) |
| referencia_wikipedia | `scraper/referencia_wikipedia.py:36` | Solo escribe `data/referencia_wikipedia.json` desde la caché de lecturas; **no es una fase**: la llama `criticas` (ya hecha) | — | < 1 s |
| validar | `scraper/validar.py:2282` `main` (2.483 líneas, ~330 comprobaciones) | Evalúa `data/requisitos.yaml` + `validacion_web.json` → `data/validacion.json`, `docs/validacion.md`, historial, `docs/estado.md`; `--puerta` (`:2252`) decide la fusión a main | todo `data/` | **15,7 s** medido (Actions: 6-8 min con npm+Chromium+web.mjs+Lighthouse según el comentario del workflow) |
| auditoría | `scraper/auditoria.py:75` | Cruza peticiones ↔ requisitos ↔ validación | → `docs/auditoria-mensajes.md`, `data/auditoria_mensajes.json` | **0,6 s** |
| verificación | `scraper/verificacion.py` | Comprueba marcas en la web **publicada** (red); no es fase del pipeline | `data/verificacion.yaml` → `docs/verificacion.md` | no medido (red) |
| estado | `scraper/estado.py:77` | `docs/estado.md` a partir de validación + plan_cierre | | 1 s |
| web.mjs | `tests/e2e/web.mjs` (3.295 líneas) | 497 comprobaciones en Chromium móvil/escritorio/inglés | `site/` → `data/validacion_web.json` | **8 min 12 s** serie (aquí). `web_paralelo.sh` lo parte en 3 |
| publicar.yml | `.github/workflows/publicar.yml` | superponer `datos` sobre `main`, `python -m scraper.web`, `rm site/data/discos.json`, subir artefacto, desplegar, `vivo.mjs` | | **2 min 37 s** (run 50731688040, 21-dic); artefacto `github-pages` **318,6 MB** |

Mediciones de la prueba de navegador de la carga (log `a.log`, parcial): checkout de `datos` 42 s, pip 9 s, restaurar caché 13 s, npm 9 s, Chromium ≈ 22 s.

### Qué dijo la validación real (sobre los 18.091 discos, sin esperar a `artistas`)
`python -m scraper.validar`: 332 requisitos · 🟢 292 · 🟡 15 · 🔴 12 · ⚫ 13. Rojos relacionados con la salida: `tamano_ficheros` (136 %), `resenas_cobertura` 34,7 % (<50), `muestra_de_referencia` 71 % (<85), `origen_artistas`, `calidad_artistas`, `fama_cobertura` 93,3 % (<95) — estos tres dependen de que `artistas` termine —, `peticiones_registradas`, `terminos_de_uso_revisados`, `robots_por_fuente`, `frescura_fuente`, `sin_reediciones`, `perdidos_reportados`, `resenas_por_mes`. Puerta de main: **cerrada** (W2: L3/L5 por 2 textos i18n «sin usar»; W7: J4/J6 y W10: R42, de `artistas`).

## 2. Cuántas portadas y cuántas ejecuciones (cálculo exacto, datos 21-dic)

Medido con las propias funciones del repo (`pendientes`, `pendientes_ext`, `pendientes_propias`) sobre `data/discos.json` y las carpetas reales:

| Concepto | Total necesario | Ya hecho | **Por hacer** | Tope por ejecución | **Ejecuciones** |
|---|---:|---:|---:|---:|---:|
| CAA `.jpg` (disco sin portada Deezer y con portada CAA) | 3.445 | 3.285 | **383** | 600 | **1** (≈ 43 min a 6,7 s) |
| Revistas `img/ext` | — | 311 | **28** | 400 | **1** |
| Propias base webp 400 px (política actual: ventana + «fuera» con reseñas) | 9.317 distintas | 4.376 | **5.502** | 500 | **12** (11 llenas + 1) |
| – de ellas: Deezer 4.901 · CAA 336 · revistas 265 (americanahighways 77, bluesblast 60, americana-uk 55, getreadytorock 25, klof 20, bcbits 13, angrymetal 13, otros 2) | | | | | |
| Si se copiasen **todas** las portadas (sin ventana) | 17.052 distintas | | 12.676 | | 26 |
| Si solo la ventana de inicio (desde 2026-06-24) | 4.117 | | 303 | | 1 |
| Variante `-200` (sale de la base, sin red) | 9.878 (tras las bases) | **0** | 9.878 | 400 (compartido) | 25 |
| Variante `-1000` (descarga) | 9.878 | **0** | 9.878 | 400 (compartido) | 25 |
| **Variantes juntas** (el contador `hechas` es común y `-200` va primero) | 19.756 | 0 | 19.756 | 400 | **≈ 50** |

Hechos: 18.091 discos (2025: 9.220 · 2026: 8.637 · 2027: 234); 13.212 con portada Deezer; 981 sin ninguna portada (5,4 %). `site/img/p` hoy: 4.376 base (media 16 KB, 70,3 MB) y **ninguna variante**. En `site/img/caa`: 3.285 `.jpg` + 1.936 `@2x.jpg` = 204 MB.
Cada ejecución son ≈ 50 min la primera (por CAA) y de ≈ 5-15 min las siguientes; **12-50 ejecuciones separadas** (cada una con su checkout, caché y commit) es inaceptable → ver §5.

## 3. Riesgos reales

### 3.1 Tamaño de Pages (el más serio)
- Hoy `site/` = 458 MB reales (apariencia en disco 642 MB), 75.641 ficheros; artefacto publicado 318,6 MB (medido).
- Proyección con la configuración actual: base +5.502 × 16 KB = **+88 MB**; `-200` (media medida 6,1 KB sobre 200 muestras) = **+60 MB**; `-1000` (tope 100 KB/fichero, media **no medida**; 50-100 KB) = **+0,5-1,0 GB**. Total **1,1-1,6 GB > 1 GB**.
- Cuánto aporta cada bloque a 458 MB: img/caa 206 · data/d 110 (en disco) · img/p 76 · data/artistas 64 · site/a 56 · site/d 72 · fichas 29 · img/ext 9,6.
- No hay comprobación: `data/contratos.yaml:84` declara `pages_bytes: 1073741824` y `almacen.alarmas_limites()` lo sabe usar, pero `validar.py` nunca la llama (`grep alarmas_limites scraper/validar.py` → vacío). Tarea N9.106-B10 sigue pendiente.

### 3.2 Ficheros cerca de 100 MB en git (rama `datos`)
| Fichero | Hoy | Límite | Nota |
|---|---:|---|---|
| `data/discos.json` | 71,5 MB (68,2 MiB; era 68,18 MB en los logs) | aviso 50, bloqueo 100 | ≈ 3,95 KB por disco → se bloquea a ≈ 25.000 discos. `validar.tamano_ficheros` ya da 🔴 (136 % de 50 MiB; `validar.py:748`, umbral `config.yaml:452`) |
| `data/novedades.db` | 69,6 MB (62,07 → 66,41 MB en los logs, +≈ 3 MB por carga de 5 h) | idem | Se vuelve a commitear entera en cada punto de control (cada 30 min, `pipeline.py:212`); GH001 en cada push (visto 14 veces en los logs) |
| `data/almacen_datos.db` (70,9 MB según el encargo) | no está en git ni en el paquete de caché | — | `persistencia.fuera_de_git` lo lista pero `semanal.yml` «Empaquetar» solo guarda `data/cache/http` y `data/cache/lecturas`: **no viaja entre cargas**; con `doble_escritura: true` se reconstruye desde los JSON (no medido) |
| candidatos | trocitos JSONL (`candidatos_io.migrar`, `pipeline.py:178`) | — | resuelto; no existe `data/candidatos.json` en `datos` |
| paquete `datos` | pack local 1,35 GiB, 10.108 packs | recomendado < 1 GB (límite blando 5 GB) | cada `fase web` regenera **29.887 ficheros** de `site/data` (55 MB comprimidos con gzip -1, medido) y los commitea (`GIT_RUTAS` incluye `site/data`, `site/rss`, `site/cal`, `site/img`) |
Más imágenes en git (img/p `-1000` ≈ 0,5-1 GB incompresibles) multiplicarían ese pack.

### 3.3 Fallos en cargas parciales / orden
- `web.mjs` ya no se cae en parcial (N9.126: en `semanal.yml` solo corre si `resultado=ok`). **Pero** en `ok` corre en un solo proceso (≈ 8-12 min) dentro del mismo job con límite 340 min: si el pipeline termina en el minuto 319 (tope `timeout 320m`) caben justo 21 min; cualquier retraso mata el paso de validación y la caché (los pasos `always()` tienen poco margen en una cancelación por tiempo).
- `.github/workflows` de `datos` es viejo (último cambio 19-dic; main tiene 547 líneas más): X132 y 3 comprobaciones de `validar` (`:1486, :2009, :2018`) se evalúan contra workflows antiguos en la carga de datos. Resultado hoy: `validacion_web.json` con `X132=false`.
- `auditoría` (fase del pipeline) usa el `validacion_web.json` anterior: `semanal.yml` hace `git add … docs/validacion.md …` pero **no** `docs/auditoria-mensajes.md` ni `data/auditoria_mensajes.json` tras `web.mjs`.
- `portadas` crítica: una excepción (`json.load` de `portadas_sin.json` truncado, `Image` ausente, fecha mal formada en `pendientes_propias`) para la carga después de 5 h de `artistas`.
- `web` crítica y con presupuesto: `anio/2025.json` ya pesa 3,14 MB de 4,0 MB (78 %); `artistas` 0,68 de 1,0 MB (68 %). Con ≈ 12.000 discos de 2025 o un artista con mucha discografía, `escribir_manifiesto` hace `SystemExit` y la fase queda `fallida`. Ver margen: inicio 0,51/1,5 MB, inicio_resto 1,02/3, base 27/100 KB, fichas 75/400 KB, páginas_disco 3,7/60 KB, rss 52/120 KB.
- `copiar_propias` usa 8 hilos contra revistas (americanahighways, bluesblast…) con `urlopen` directo, sin `robots.txt` ni pausa por host (tareas A8, D.2.1, N9.129): contradice «respetar robots.txt».
- `copiar_variantes` baja `-1000` **en serie** con 0,3 s + descarga y el tope compartido de 400: es el motivo de las 50 ejecuciones.
- Datos: 3 ids duplicados en `discos.json` (p. ej. `white-noise-radiance-…`, `afton-wolfe-and-the-snake-hunters-live-from-the-fallout-shelter`) → 18.091 discos y 18.088 páginas.
- Web: `web.mjs` y `fluidez.cjs` sobre los 18.091 reales **pasan** (fluidez: primera pantalla 564 KB, tope exigido 1.100, objetivo 150). N9.109 (nodos 4.195, 26 peticiones) no se reproduce en estas pruebas: hoy `inicio.json` lleva 1.372 discos (509 KB) y `inicio_resto` 3.064 (1,0 MB).
- Lighthouse de la Action mide la web **publicada anterior**, no la recién generada (la nueva aún no está desplegada).

## 4. Tareas existentes, duplicadas o que faltan
(`data/tareas.yaml`, 110 no hechas con fase relacionada; lista completa en `analisis/tareas_salida.txt`)

**Duplicadas / ya hechas en código aunque figuren pendientes o en curso** (cerrarlas con prueba, no reescribir):
- N9.81-D-D.3.1 = D.7.3-1 = N9.81-A19 (publicar.yml regenera la web completa): hecho (`publicar.yml` líneas con `python -m scraper.web`, 2 min 37 s).
- N9.81-D-D.3.5 = N9.103-6.6 (no desplegar `discos.json`): hecho (`rm -f site/data/discos.json`, comprobado por `test_portadas_propias.py:119`).
- N9.81-D-D.2.4 = N9.103-6.2 (primera ejecución de `copiar_ext`): son la misma; hoy 28 por copiar, 5 en `portadas_ext_sin`.
- N9.81-D-D.3.4 (escritura atómica de web): hecho (`comun._carpeta_nueva/_intercambiar_carpetas`); D.3.6 (`exigir_entradas`): hecho (`comun.py:99`).
- N9.81-D-D.2.2 y D.1.3: casi hechas (`guardar_atomico`, `informe.escribir_atomico`); falta lo de `referencias`/`validar`.
- N9.81-D-D.2.3 (reducir CAA >100 KB): hecho (`max_kb_caa`).
- N9.103-6.3 (tope de tiempo de portadas): hecho en lo esencial (`propias_max_seg`); falta «borrar `preparar_retina`/`reducir_existentes`» (siguen en uso con `retina: true`).
- N9.119 / N9.120 (variantes, portadas antiguas con reseña): hechas en código (`copiar_variantes`, `propias_fuera_ventana`), **sin ejecutar nunca en `datos`** (0 variantes).
- N9.126: queda solo «comprobar en la próxima carga completa» (ver §6: ya probado en copia).
- N9.81-D-D.5.1 (orden navegador→validar→auditoría) y D.6.2: el mismo defecto.

**Pendientes que sí bloquean cerrar la fase de datos de forma real:** D.1.2 (cero datos: falta en `web` y `portadas`), D.4.1 (referencias sin mínimo/red caída: tiene `minimo_items` pero no estado «error» si ConnectionError… `leer_referencia` ya devuelve aviso; falta test), N9.106-B10 (alarma Pages 1 GB), D.3.2 (dejar de versionar lo regenerado), D.5.1, N9.103-6.12 (informe), N9.129 (auditoría de «hechas en código»).

**Faltan (propongo crearlas):**
1. Alarma de tamaño de Pages en `validar` (llamar a `almacen.alarmas_limites(medidas={"pages_bytes": …})` con el tamaño de `site/` tras `web`; aviso 70 %, fallo 90 %) y un tope de `site/img` en `config.yaml`.
2. Política de variantes: `-1000` solo ventana y en paralelo, o quitarla; topes por ejecución coherentes con el volumen (§5).
3. Sincronizar `.github/` en el árbol de la carga (sin commitear) para que X132 y las tres comprobaciones de workflows lean los actuales.
4. `portadas` en `fases_no_criticas` y comprobación «cero datos» en `portadas`/`web`.
5. `web.mjs` en tres partes dentro de `semanal.yml` (como `Pruebas`) y `auditoria` + `git add docs/auditoria-mensajes.md data/auditoria_mensajes.json` después de la validación final.
6. Ids duplicados de `discos.json` (3) y comprobación `ids_unicos` en `validar`.
7. `portadas --seco` (solo contar colas) y un script `scripts/comprobar_salidas.sh` que haga lo de §6.
8. Subir `tamano_ficheros.limite_mib` a 100 con aviso 70/fallo 90 (hoy el 🔴 es permanente y oculta otros) o dejar de versionar `discos.json` (ya vive en el almacén).
9. `copiar_propias`: robots.txt + pausa por host (cierra A8/D.2.1 de verdad).
10. Presupuesto `anio` (78 %) con alarma temprana y no `SystemExit` durante la carga (aviso en carga, fallo en puerta).

## 5. Mejores opciones (pros / contras / coste)

**Variantes de portada y tamaño**
- A. `propias_variantes: [200]` (quitar `-1000`). +60 MB; 25 ejecuciones → 1 (400 × 25 = lo que cabe en pocos minutos si se sube el tope a 12.000, local, ≈ 3-5 min). Contra: ficha a 400 px estirada (queja N9.119). Coste: 1 línea de config. **Recomendada ahora.**
- B. `-1000` solo para la ventana (4.117 + las ≥ 2 listas), 800 px y ≤ 60 KB, en paralelo (8 hilos, como `rapidas`): ≈ +180-250 MB, ≈ 15-20 min en total. Contra: ~25 líneas en `portadas.py`, hay que medir la media real. Coste: medio. Después de A, si el tamaño total queda < 700 MB.
- C. No copiar y servir `-1000` de Deezer directamente (ya es lo que hace `gra`): 0 MB. Contra: latencia (688 ms mediana medida el 13-dic) y términos de uso aún sin registrar (N9.106-C8).
- D. Quitar `site/img/caa` del paquete de Pages cuando todos los discos tengan copia propia: −206 MB. Contra: solo vale tras terminar `propias` (hoy 336 CAA dependen de `@2x`). Coste: 3 líneas en `publicar.yml` + condición. Buena segunda palanca.
- E. Imágenes fuera de git (Release de GitHub ≤ 2 GiB por fichero, ya previsto en `contratos.yaml`) o `tar.zst` en la caché de Actions: evita +0,5-1 GB de blobs incompresibles en `datos`. Contra: infraestructura nueva; coste alto. Solo si se mantiene `-1000`.

**Topes de ejecución (para acabar en 1-2 ejecuciones)**
- `portadas.max_por_ejecucion` 600 (basta), `propias_max_por_ejecucion` 500 → 6.000, `propias_max_seg` 1500 → 3000, `variantes_max_por_ejecucion` 400 → 12.000, `variantes_max_seg` 600 → 1800. Con 8 hilos Deezer 4.901 ≈ 8-10 min. Contra: una sola ejecución larga que `SIGTERM` puede cortar (es reanudable: lo hecho queda). Coste: 5 líneas de config.
- Alternativa: lanzar solo `fases=portadas,web` (cola propia `portadas` de `semanal.yml`) en una ejecución aparte para no bloquear `validar`.

**Qué no guardar en git** (D.3.2): sacar `site/data`, `site/rss`, `site/cal`, `site/d`, `site/a` de `GIT_RUTAS` y de `datos_de_la_rama`. Pros: −55 MB comprimidos y −30.000 ficheros por commit de la fase `web`; `publicar.yml` ya lo regenera (28 s). Contras: `vivo.mjs`/otros que lean `site/data` de `datos` hay que repasarlos; tests `test_separacion_codigo_datos.py` y `test_ramas.py`. Coste: medio (config + 2 pruebas).

**Orden de la validación**: poner `auditoria` y el `git add` de su salida tras la validación final; ejecutar `web.mjs` en 3 procesos con `web_paralelo.sh` (≈ 3-4 min). Coste: 6 líneas de YAML.

## 6. Cómo comprobar en minutos que estas fases funcionan sobre los datos reales

Receta que usé (≈ 2 min la primera vez por el worktree; después ≈ 9 min con web.mjs serie, ≈ 1,5 min sin él):
```
cd /home/user/novedades-discos && git fetch origin datos
git worktree add --detach /tmp/…/copia origin/datos        # datos + site + código sincronizado de main (2 min)
cd /tmp/…/copia && export URL_WEB=https://estebancobo-dot.github.io/novedades-discos/
python -m scraper.informe                                   # 4 s
python -m scraper.web                                       # 29 s: genera site/ entero y comprueba presupuestos (falla si se pasa)
# colas de portadas sin red: usar scraper.portadas.pendientes / pendientes_ext / pendientes_propias (ver §2; hoy no hay --seco)
python -m scraper.validar --puerta ; python -m scraper.auditoria ; python -m scraper.estado   # 17 s
npm i --no-save --no-package-lock playwright@1.63.0 axe-core@4.10.2 && node tests/e2e/web.mjs site   # 8 min (o WEB_PARTE=A|B|C en paralelo)
node tests/e2e/fluidez.cjs site --veces 1                   # 40 s
```
(En esta máquina `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers` ya trae Chromium 1243; si no, `npx playwright install chromium`.)
`python -m scraper.ramas superponer` en una copia de `main` da lo mismo pero no trae `site/img` de `datos` más de `site/data` si no se hace `git fetch`; el worktree de `datos` es más directo.

**Qué pruebas hay en `tests/`:** `test_portadas.py`, `test_portadas_propias.py`, `test_portadas_variantes.py` (sin red, muestras), `test_web_salida.py` (RSS, manifiesto, presupuesto), `test_fichas_por_disco.py`, `test_web_artista.py`, `test_ics.py`, `test_hosts_imagen.py`, `test_web_y_fases.py`, `test_extremo_a_extremo.py` (cadena completa sintética), `test_humo.py` (+ modo `humo` de la Action: todas las fases con volumen pequeño, <25 min, rama `datos-humo`), `test_validar*.py`, `test_auditoria.py`, `test_verificacion.py`, `test_workflow.py`, `tests/e2e/{web.mjs,fluidez.cjs,vivo.mjs,…}` y `tests/vectores_web.json`. **Huecos:** ninguna prueba ejecuta las fases de salida con el volumen real (18k) ni mide el tamaño de `site/`; el humo usa ~14 días y no ejercita variantes ni presupuestos; `test_campos`/`test_config_y_datos` leen `data/discos.json` real solo si existe.

## 7. Lista ordenada de cambios mínimos (y tiempo)

| # | Cambio | Dónde | Esfuerzo | Efecto |
|---|---|---|---|---|
| 1 | `portadas` a `fases_no_criticas` | `config.yaml:persistencia.fases_no_criticas` | 1 línea | una portada rota no para `web`/`validar` |
| 2 | Variantes: `propias_variantes: [200]` y topes `propias_max_por_ejecucion 6000`, `propias_max_seg 3000`, `variantes_max_por_ejecucion 12000`, `variantes_max_seg 1800` | `config.yaml:575-595` | 6 líneas | portadas en 1 ejecución, sitio ≈ 0,6 GB en vez de 1,1-1,6 |
| 3 | Sincronizar `.github` (sin commit) en el paso «Traer a la rama de datos el código de main» | `semanal.yml` | 2 líneas (`git checkout origin/main -- .github`) | quita el X132 falso y 3 falsos de `validar` |
| 4 | Tras la validación final: `python -m scraper.auditoria` y añadir sus dos ficheros al `git add` | `semanal.yml` | 3 líneas | auditoría con la prueba de navegador de esta carga |
| 5 | `web.mjs` en tres partes (`tests/e2e/web_paralelo.sh site`) | `semanal.yml` | 2 líneas | 8 → ≈ 3-4 min; margen contra los 340 min |
| 6 | `validar`: llamar a `alarmas_limites` con `pages_bytes` (tamaño de `site/`) y `tamano_ficheros.limite_mib: 100` | `validar.py` + `config.yaml:452` | ≈ 25 líneas | alarma real de Pages; deja de ocultar el resto |
| 7 | Ids duplicados: deduplicar en `consolidar` y comprobación `ids_unicos` | `consolidar.py`, `validar.py` | ≈ 20 líneas | 18.091 = páginas |
| 8 | `copiar_propias`: respetar `robots.txt` y pausa por host en revistas | `portadas.py:295` | ≈ 30 líneas | cierra A8/D.2.1 |
| 9 | `portadas --seco` (solo contar) | `portadas.py` | ≈ 15 líneas | comprobar colas en 1 s |
| 10 | Dejar de versionar lo regenerado (D.3.2) | `config.yaml` (`git_rutas`, `datos_de_la_rama`) + 2 pruebas | medio | −55 MB y −30.000 ficheros por fase web |

**Estimación de tiempo de estas fases tras terminar `artistas`** (Actions, con los cambios 1-5):
informe 0,1 min · portadas ≈ 45-60 min (CAA 383 ≈ 43 min es el 80 %; propias 5.502 + variantes -200 ≈ 10 min) · web ≈ 1-2 min (con commit/push de 55 MB ≈ 2-3 min más) · referencias ≈ 5-8 min · validar+auditoría+estado < 1 min · post-pasos (npm+Chromium 0,5 min, web.mjs en 3 partes ≈ 4 min, Lighthouse 1,5 min, push 1 min, empaquetar caché 0,5 min) ≈ 8 min · `publicar.yml` 2,6 min (medido). **Total primera vez ≈ 70-85 min; repeticiones sin portadas ≈ 20-25 min.** Con la configuración actual (sin 1-5) serían ≈ 80 min + 11 ejecuciones de portadas + ≈ 49 de variantes.

## 8. Qué NO pude medir
- Tiempo real de CAA con `intervalo: 3` (solo el registro antiguo 5,8 min/71 a 1,2 s), peso medio de `-1000` (cap 100 KB), tiempo de `referencias` con MusicBrainz, duración del `git push` de 55 MB + imágenes, y si Pages cuenta el 1 GB en bytes sin comprimir (la documentación de GitHub dice «sitio publicado ≤ 1 GB»: asumo sin comprimir).
- `artistas` sigue sin terminar (la ejecución 50731685971 se canceló a las 06:55 del 21-dic): `origen_artistas`, `calidad_artistas`, `fama_cobertura` y las páginas de artista dependen de ello; la prueba de `web` se hizo con `artistas.json` parcial (16 MB, 14.165 páginas `a/`).
