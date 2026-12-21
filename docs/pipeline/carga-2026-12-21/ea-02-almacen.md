# EA-02 · Estado del arte: almacén de datos y persistencia (21-dic-2026)

Leyenda: **[V]** verificado en la fuente o medido por mí en este repo · **[NV]** no verificado (recuerdo o inferencia).
Mediciones propias con los ficheros locales de `data/` (no se ha modificado nada del repo).

## 0. Hechos medidos en nuestro repo [V]
- `data/novedades.db` 65 MB (4096 B/página, 15 888 páginas, 0 libres; tabla `cache` 49 391 filas, 29,7 MB de JSON útil; solo 2 días distintos de `creado`). Es la caché de MusicBrainz = lo que cuesta ≈45 h rehacer (`01-recoger.md`).
- `data/discos.json` 68,8 MB; `data/candidatos.json` 52 MB (hoy troceado `.jsonl.gz`); `data/almacen_datos.db` **129 MB: ya supera los 100 MB, nunca podría ir a git** (`datos_io.py` docstring).
- Compresión real: `novedades.db` → gzip‑6 10,3 MB, xz‑6 7,1 MB; `discos.json` → gzip 10,6 MB, xz 6,95 MB; `almacen_datos.db` → xz 14,6 MB; tabla `disco` en Parquet+zstd‑9 (DuckDB 2.0.1 local) 8,4 MB; filas de caché en JSONL+zlib 19,6 MB. Un `.db` de 100 MB pesa 7‑15 MB comprimido (6‑10×).
- Coste real en git: cada versión de `novedades.db` en el pack ocupa 10,4‑12,5 MB y la de `discos.json` ≈ 11 MB (`git cat-file --batch-check='%(objectsize:disk)'`): **git no hace delta útil**. 17 commits de `datos` tocan alguno ⇒ ≈180 MB de historia; `.git` local 1,64 GiB, 10 189 packs. GitHub recomienda repos < 1 GB ideal y < 5 GB máximo [V, docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github, sin fecha].
- Límite de fichero: aviso 50 MiB, **bloqueo 100 MiB** (misma página) [V], sobre el blob sin comprimir.
- Volumen por año (`almacen_datos.db`, columna `mes`): disco 2025 = 8 875, 2026 = 8 184 (≈8,5 k/año); candidatos 8 144 / 9 460. `ventana.anios_completos: [2025, 2026]` (`config.yaml:8`).

## 1. Tabla resumen
| Módulo nuestro | Hoy | Mejor alternativa | Veredicto | Mejora esperada |
|---|---|---|---|---|
| `novedades.db` (caché MB; `almacen.py`, `cache_almacen.py:abrir_mb`) | .db binario 65 MB en git | `VACUUM INTO` + zstd → asset de **GitHub Release**; puente: `.db.zst` en git | **ADOPTAR** | 65 MB → 7‑10 MB; fuera del límite; sin historia nueva en git |
| `almacen_datos.db` 129 MB (no viaja: H3) | fuera de git y de la caché | mismo Release (o reconstruir de los trozos mensuales) | **ADOPTAR** | reanudar = bajar ~15 MB |
| `candidatos_io.py` `AAAA-MM.jsonl.gz` | bien diseñado (determinista); lo borra `ramas.sincronizar` | mantener; arreglar `datos_de_la_rama` (`config.yaml:570`) | **ADOPTAR (arreglo)** | evita la completa silenciosa |
| `discos.json` 69 MB / `descartados.json` | JSON único indent=1 | JSONL gz por mes (misma regla `mes_de`) | **ADOPTAR** | 69 → ~11 MB; diffs mensuales |
| Historia de `datos` (`semanal.yml:57` `fetch-depth: 0`) | 1,64 GiB | squash/orphan periódico + clon superficial | **PROBAR** | clon de GB a MB (medir) |
| Caché de Actions (`semanal.yml:235`) | tar zstd‑3 de `cache/http`+`lecturas` | solo como acelerador | **MANTENER** | — |
| Réplica continua | punto de control = `git push` | Litestream 0.5.x | **DESCARTAR** | — |
| Delta de `.db` | copia entera | `sqlite3_rsync` | **DESCARTAR** hoy | — |
| Analítica sobre volcados | JSON/sqlite | DuckDB 2.0.1 / Parquet | **PROBAR** (solo lectura) | 8,4 MB vs ~17 MB |
| Git LFS | no | — | **DESCARTAR** | 10 GiB ancho de banda/mes |
| Hugging Face Datasets | no | — | **DESCARTAR** | — |
| R2 / B2 | no | — | **DESCARTAR** | — |

## 2. Detalle por alternativa
### 2.1 GitHub Releases como almacén — ADOPTAR
- Fuente: docs.github.com/en/repositories/releasing-projects-on-github/about-releases (leída 21‑dic‑2026, sin fecha): «Each file included in a release must be under 2 GiB. There is no limit on the total size of a release, nor bandwidth usage.» [V]
- Resuelve: snapshot consistente sin ámbito de rama (la caché de Actions sí lo tiene: solo ve su rama y la por defecto [V]) y sin crecer git.
- Integración: `almacen.subir_snapshot()` / `bajar_snapshot()` en `scraper/almacen.py` (ya existen `instantanea` con `VACUUM INTO`+`integrity_check` y `verificar_descarga`, que nadie llama: `06-infra.md` §5). Bajar al inicio de `semanal.yml` tras el checkout (`gh release download`); subir desde `SubidaPeriodica` (`pipeline.py:226-248`) y `_cerrar_parcial`. Config: `almacen.release: {tag, activos, conservar: 3}` en `data/config.yaml`.
- Coste: 0 € (repo público, `GITHUB_TOKEN` con `contents: write`). Trabajo 2‑3 días. Ejecución: ~10 MB cada 30 min = segundos.
- Riesgos: `gh release upload --clobber` borra el asset antes de subir y si falla se pierde [V, manual gh vía búsqueda]: subir con nombre sellado y borrar el antiguo después. «Immutable releases» podrían dar 422 [NV: lo dice un tercero]: usar borrador o comprobar. Límites de descarga anónima [NV]. «Sin límite de ancho de banda» es lo que dice la doc hoy, no un contrato: conservar el plan B de 2.2.
- Licencia: n/a.

### 2.2 Puente: `.db.zst` en git — ADOPTAR (1 día)
- Guardar `novedades.db.zst` (medido xz 7,1 MB / gzip 10,3 MB). Cambios: `pipeline.py:60-61,195` (`git_guardar`), `config.yaml:570`, `cache_almacen.abrir_mb` (descomprimir si falta el `.db`), `.gitattributes -diff`.
- Historia: ~10 MB por versión (igual que hoy [V]) pero sin riesgo de los 100 MiB; commit solo al acabar fase/parcial.
- Riesgo: el `.db` debe salir de `VACUUM INTO`, no de copiar con WAL a medias (`checkpoint_fichero` devuelve True aunque esté ocupado).

### 2.3 Historia de `datos` desechable + clon superficial — PROBAR
- `datos` es rama de máquina. Prueba: `git clone --depth 1 -b datos` y comparar con `fetch-depth: 0`. Riesgo [NV]: push desde clon superficial con `pull --no-rebase` (`pipeline.py:174-209`). HF recomienda lo mismo: «a git repository is not meant to work as a database with a lot of writes» y ofrece `super_squash_history` [V, huggingface.co/docs/hub/storage-limits].

### 2.4 JSONL gz troceado por mes — ADOPTAR y extender
- Patrón del git‑scraping (Simon Willison, 9‑oct‑2020, simonwillison.net/2020/Oct/9/git-scraping/ [V]): commit solo si cambia, texto, historia = changelog; su ejemplo pesa 241 KB: no escala a 60 MB sin trocear.
- `candidatos_io.escribir` ya es determinista (`mtime=0`, nivel 6): un mes sin cambios no crea blob. Extender a `discos` (columna `mes` ya existe, `almacen.columnas`) y `descartados`. El fallo no es el formato sino H1.

### 2.5 Git LFS — DESCARTAR
- docs.github.com/en/billing/concepts/product-billing/git-lfs [V]: Free = 10 GiB almacenamiento y 10 GiB ancho de banda; al pasarse sin método de pago LFS se desactiva hasta el mes siguiente y no se puede empujar. Fichero máx. 2 GB en Free [V].

### 2.6 Hugging Face Datasets — DESCARTAR como almacén operativo
- huggingface.co/docs/hub/storage-limits [V]: gratis público «Best‑effort», pide utilidad para la comunidad; recomienda Parquet; degradación tras unos miles de commits. No es almacén de trabajo con escrituras cada 30 min; añade secreto y dependencia.

### 2.7 Cloudflare R2 / Backblaze B2 — DESCARTAR
- R2: 10 GB‑mes, 1 M ops A, 10 M ops B, salida gratis [V, developers.cloudflare.com/r2/pricing]; la página no dice si exige método de pago; recuerdo que sí [NV] → posible incumplimiento de «sin tarjeta». B2: «First 10GB storage is always free» [V, backblaze.com/cloud-storage/pricing]; la página no aclara tarjeta [V: no lo dice]. Ambos: secretos, red externa y riesgo de salir de 0 €. Retirar «política B2» (N9.106‑B2).

### 2.8 Litestream 0.5.x — DESCARTAR
- litestream.io [V, sin fecha]: replica continua de SQLite a la nube o ficheros, «v0.5.x Latest». No pude confirmar backends ni GitHub [NV]. Proceso residente + destino S3‑like → cae en 2.7. Nuestra carga es batch.

### 2.9 `sqlite3_rsync` — DESCARTAR hoy
- sqlite.org/rsync.html [V]: delta de páginas («500MB … about 20KB»), sin exigir WAL ni mismo tamaño de página desde 3.50.0 (2025‑05‑29); un extremo local y el otro por SSH. Sin SSH ni destino persistente en Actions; no sirve con assets. Nuestro SQLite local es 3.53.1 [V].

### 2.10 SQLite (WAL/STRICT/FTS5) — YA ADOPTADO; ajustes
- Ya: WAL, `synchronous=NORMAL`, STRICT (`_m3`), `user_version`, migraciones. Ajustes: `VACUUM INTO` en el snapshot (65 MB para 29,7 MB útiles [medido]); no comprimir por fila (pierde inspección; comprimir el fichero basta); FTS5 no hace falta en el pipeline.

### 2.11 DuckDB / Parquet — PROBAR (solo lectura)
- DuckDB 2.0.1 y `zstandard` ya instalados localmente [V]; `disco` en Parquet zstd‑9 = 8,4 MB [medido]. Para `validar.py`/informes sobre varios años; no como almacén de escritura. Prueba: una comprobación pesada de `validar` con `duckdb` sobre Parquet vs JSON de 69 MB. P1b dice «DuckDB» y el código usa SQLite: unificar (SQLite escribe, DuckDB lee).

### 2.12 Caché de Actions — solo acelerador
- docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching [V]: 10 GB por repo; sin acceso 7 días ⇒ se borra; al llenarse se borran las más antiguas; solo rama actual o por defecto. Lo irreemplazable no puede vivir ahí (H6).

### 2.13 GitHub Packages/ghcr y Artefactos — DESCARTAR
- «Container image storage and bandwidth for the Container registry is currently free» con un mes de aviso [V, docs billing github-packages]; usar `oras` sería [NV] y más pieza que Releases. La página de artefactos consultada no da retención ni tamaño [V: no lo dice].

### 2.14 `git-history`, Datasette, `sql.js-httpvfs` — solo auditoría / DESCARTAR
- `git-history` (simonw, Apache‑2.0): historial git de JSON/CSV → SQLite; la página no da versión ni fecha [V]. Útil para auditar cambios si `datos` guardase trozos pequeños; no resuelve almacenamiento. `sql.js-httpvfs`: SQLite de solo lectura en navegador por HTTP Range, 3,7 k estrellas, «mainly small personal projects» [V]; la web ya es estática y troceada: DESCARTAR.

## 3. Diseño mínimo y robusto
1. **Verdad en ejecución: SQLite local** (`novedades.db` + `almacen_datos.db`, WAL).
2. **Respaldo: Release `almacen` con snapshots `VACUUM INTO` + zstd** sellados, 3 conservados, borrar el viejo solo tras subir y verificar. Bajar el último al empezar cualquier carga.
3. **Git `datos` = texto pequeño y troceado por mes** (candidatos, discos, descartados en `.jsonl.gz`); nada > 20 MB; los `.db` fuera de git.
4. **Caché de Actions solo para `cache/http` y `lecturas`.**
5. **Plan B:** `novedades.db.zst` en git (2.2) + squash periódico de `datos`.

## 4. Las 5 decisiones de mayor impacto (orden) y prueba barata
1. **Arreglar H1/H3: `data/candidatos/*` en `datos_de_la_rama`.** Prueba (2 min): caso en `tests/test_ramas.py` con `.jsonl.gz`; tras la siguiente ejecución `git ls-tree origin/datos data/candidatos` no vacío.
2. **Snapshot comprimido `.db.zst` (puente en git).** Prueba (5 min): `instantanea` → zstd → descomprimir → `integrity_check` y `count(*)` iguales; tamaño 7‑15 MB.
3. **Release de respaldo con rotación.** Prueba (10 min): release de prueba en borrador, subir 2 assets de 10 MB, bajar, borrar el viejo; comprobar 422 de «immutable» y `--clobber`; bajada < 30 s.
4. **Trocear `discos`/`descartados` por mes.** Prueba (5 min): trocear `data/discos.json` local; dos ejecuciones seguidas dan los mismos bytes en los meses sin cambios.
5. **Historia de `datos` desechable + `fetch-depth: 1`.** Prueba (10 min): clon `--depth 1` + `--humo` + `git push --dry-run`.

## 5. Errores aunque estén de moda
- Git LFS (10 GiB/mes de ancho de banda, bloquea). - Litestream / S3 / R2 / B2 (secreto + posible tarjeta por algo que resuelve un asset). - Meter lo irreemplazable en la caché de Actions. - DuckDB/Parquet como almacén de escritura o cambiar el motor. - Comprimir cada fila. - `--clobber` sobre un único asset. - Subir un `.db` con WAL a medias. - Doble escritura JSON+SQLite indefinida (129 MB + 69 MB, el JSON manda).

## 6. Escala y extensión (requisito del usuario: escalable, extensible, configurable)
**Escala con 5‑10 años** (extrapolación lineal de ≈8,5 k discos/año [medido]; las cifras de abajo son estimación, NO medida):
| | hoy (2 años) | 5 años | 10 años | consecuencia |
|---|---|---|---|---|
| discos / candidatos | 17 k / 18 k | ≈43 k / 45 k | ≈85 k / 90 k | trocear por mes: 120 ficheros de ~0,1‑0,3 MB gz |
| `almacen_datos.db` | 129 MB | ≈320 MB | ≈650 MB | solo cabe en Release (< 2 GiB) comprimido ≈ 35‑75 MB |
| `novedades.db` (caché MB) | 65 MB | ≈160 MB | ≈325 MB | ídem; comprimido ≈ 20‑45 MB |
| `discos.json` único | 69 MB | ≈170 MB | ≈345 MB | **imposible en git** a partir de ~100 MB (≈3 años) |
| consultas MB en frío | ≈61 k (≈19‑45 h) | ≈150 k | ≈300 k (≈100‑220 h) | **no se repite nunca**: la caché MB es el activo; carga histórica por años en tandas de 320 min |
- Regla de diseño: **ningún fichero versionado crece con los años**; solo se añaden ficheros por mes. Con meses `AAAA-MM` los años antiguos quedan congelados (huella estable ⇒ cero commits nuevos) y solo cambian los últimos 21 días (`recogida.dias_relectura_incremental`).
- Añadir años: ya es configuración (`ventana.anios_completos`, `config.yaml:8`). Para que sea seguro: (a) carga por año como unidad reanudable (cada año = un lote con su propio snapshot de caché MB); (b) el snapshot incluye un `meta` con los años cubiertos; (c) test que compruebe que ningún fichero versionado supera 25 MB aunque haya 10 años (con datos sintéticos).
- Particionado: la clave de trozo (`mes_de`) debe ser configurable (`almacen.particion: mes|trimestre|anio`) para que el tamaño por trozo se mantenga estable cuando haya más volumen por mes.
**Extensión (entidades y módulos nuevos sin tocar el núcleo)**:
- Hoy las tablas son fijas: `TABLAS = ("disco","candidato","descartado")` en `almacen.py` y las migraciones `_m1.._m4` las crean por código. Para una entidad nueva (p. ej. **sellos / label companies**) hay que editar el código. Propuesta: tablas declaradas en `data/entidades.yaml` (`nombre, clave, columnas, particion, tipo`) y una tabla genérica `entidad(tipo, clave, mes, json)` STRICT para lo que no necesite columnas propias (el patrón actual `clave + json` ya lo es). Una entidad nueva = una línea en el YAML + una función lectora; las columnas propias llegan por una migración numerada nueva (las publicadas no se editan: regla ya vigente).
- Contratos: `data/contratos.yaml` ya describe `lee/escribe` por fase con `tabla:` y `cache:`. Extender para que una fase nueva se registre solo con su entrada en el YAML (lo comprueba `tests/test_almacen.py`: «cada fase tiene contrato»). Mover la lista de fases a un registro (`fases:` en config) en lugar de código es tarea aparte del área de orquestación.
- Cachés de servicios: `cache(ns, clave, valor, creado, caduca)` ya admite espacios de nombres nuevos sin migración; añadir una fuente = nuevo `ns` + regla en `caducidad:` del config (`cache_almacen.py` docstring). Es el punto de extensión que mejor funciona hoy: mantenerlo.
- Persistencia por configuración: `persistencia.punto_control.caches` (`config.yaml:420`) debe derivarse de `contratos.yaml.escribe` (hoy es una lista manual y por eso H4 olvidó 11 ficheros). Test: todo lo que una fase declara que escribe está en el punto de control o en `git_rutas`.
- Release/snapshot: lista de `activos` y `conservar` en config; añadir un `.db` nuevo no toca código.
- Alternativas valoradas con módulos nuevos: DuckDB/Parquet añade columnas con facilidad pero es solo lectura; Releases no depende del esquema; HF/R2/B2 no mejoran la extensibilidad.

## 7. Tareas nuevas para `data/tareas.yaml`
| id | que | valida | cambios | prio |
|---|---|---|---|---|
| N9.201 | `ramas.sincronizar` conserva `data/candidatos/*` y `data/*.db.zst` en `datos` | caso `.jsonl.gz` en `tests/test_ramas.py`; `git ls-tree origin/datos data/candidatos` no vacío | `config.yaml:570`, `scraper/ramas.py` | alta |
| N9.202 | Snapshot comprimido del almacén (`instantanea`→`.db.zst`→`verificar_descarga`) conectado al pipeline | ida y vuelta: `integrity_check` y conteos iguales; < 20 MB | `scraper/almacen.py`, `pipeline.py` (SubidaPeriodica, `_cerrar_parcial`), `cache_almacen.abrir_mb` | alta |
| N9.203 | Sacar `novedades.db` y `almacen_datos.db` de git | `validar` falla si un fichero versionado > 25 MB; `tests/test_separacion_codigo_datos.py` | `datos_de_la_rama`, `git_guardar`, `.gitattributes` | alta |
| N9.204 | Respaldo en Release `almacen` (subir sellado, borrar el viejo tras subir, conservar 3; bajar al inicio) | release de prueba en borrador; reanudar tras borrar `data/` no repite consultas MB (`metricas_carga.json`) | `almacen.py` (`subir_snapshot/bajar_snapshot`), `semanal.yml`, `config.yaml: almacen.release` | alta |
| N9.205 | Trocear `discos` y `descartados` por mes y dejar de versionar el JSON único | hash estable de meses sin cambios; `web.py` misma salida | `datos_io.py`, `candidatos_io.py`, `web.py` | media |
| N9.206 | Historia de `datos` desechable (squash > 1 GB) y `fetch-depth: 1` | clon `--depth 1` + `--humo` + push de prueba | `semanal.yml:57`, `pipeline.py:174-209` | media |
| N9.207 | `validar` falla a 85 MB por fichero versionado y a 70 % de caché | prueba con fichero simulado de 86 MB | `validar.py` (`tamano_ficheros`) | media |
| N9.210 | Escala: prueba sintética de 10 años (120 meses, 85 k discos) sin fichero versionado > 25 MB y con tiempo de `preparar/terminar` medido | `tests/test_escala_almacen.py` | `datos_io.py`, `almacen.py` | media |
| N9.211 | `almacen.particion` configurable (mes/trimestre/año) | cambiar a trimestre reproduce los mismos registros | `almacen.mes_de`, `candidatos_io._mes`, config | media |
| N9.212 | Entidades declaradas en `data/entidades.yaml` (tabla genérica `entidad`; p. ej. sellos) sin editar `TABLAS` | añadir entidad de prueba solo con YAML + lector pasa contratos | `almacen.py` (`TABLAS`, migración nueva), `contratos.yaml` | media |
| N9.213 | `punto_control.caches` derivado de `contratos.yaml.escribe` | test: todo lo escrito por una fase está en el punto de control | `config.yaml:420`, `pipeline.rutas_punto_control` | alta |
| N9.208 | Quitar doble escritura JSON+SQLite (P10) y retirar «B2» de las tareas | `doble_escritura: false` pasa `tests/test_extremo_a_extremo.py` | `config.yaml:31`, `datos_io.py` | baja |
| N9.209 | DuckDB sobre Parquet para `validar` (opcional) | tiempo ≤ al actual con mismo resultado | `validar.py` | baja |
