# Cómo funciona por dentro: cargas, datos, publicación y validación

Rehecho el 22-dic-2026 leyendo el código entero. Lo que falta está en `docs/tareas.md`. Los análisis anteriores están en el historial de git
(`git show 1c9cdc9c5:docs/arquitectura.md`). Si algo cambia, se corrige aquí: no se añade otra sección con fecha.

## Visión general
- Es una **web estática** en GitHub Pages. No hay servidor: un proceso en Python recoge datos en GitHub Actions, los guarda en git y genera los ficheros de la web.
- **Dos ramas** (`scraper/ramas.py`):
  - `main`: código y configuración. Es lo publicado.
  - `datos`: lo que escribe la máquina. La carga trabaja ahí y nunca sube a `main`.
  - `ramas sincronizar` (al empezar la carga) copia el código de `main` a `datos`, salvo los datos generados y `.github/`.
  - `ramas superponer` (al probar y publicar) pone los datos de `datos` encima del código, sin guardarlos en git.
  - Qué es «dato generado» lo dice `config.yaml → publicacion.datos_de_la_rama`. **Trampa**: un tipo de fichero que no esté en esa lista se borra al sincronizar; así se perdieron los candidatos el 20-dic (corregido, `tests/test_ramas.py`).
- En `datos` hay 76.040 ficheros; la gran mayoría es web generada (20.494 miniaturas, 18.362 fichas de disco, 14.164 de artista, 9.394 páginas).

### Fases, en orden (`data/fases.yaml`, orden calculado por `scraper/fases.py`)

| Fase | Qué hace | Segundos, larga del 21-dic (última pasada) | Segundos, corta del 24-dic |
|---|---|---:|---:|
| titulares | baja los titulares nuevos de las revistas (de ellos salen discos) | — | — |
| recoger | lee las fuentes, une repetidos, busca en MusicBrainz y Bandcamp | 8.763 | 678 |
| enriquecer | Deezer, Wikidata, Discogs, TheAudioDB | 3.429 | 97 |
| criticas | tabla de críticas de Wikipedia | 17 | 15 |
| busqueda_inversa | busca cada disco en esos titulares | — | 43 |
| clasificar | subgéneros | 25 | 47 |
| mapear | etiquetas nuevas con Wikidata | 393 | 1 |
| clasificar_2 | repite con las etiquetas nuevas | 28 | 1 |
| artistas | origen, discografía, fama, parecidos, biografía | 2.283 | 247 |
| sellos | ficha de cada sello (país, años, dueño, logotipo) | — | 3 |
| informe | `docs/informe.md` | 4 | 5 |
| portadas | copia imágenes a la web | 3.134 | 117 |
| web | genera `site/` | 35 | 56 |
| referencias | compara con otras webs | 646 | 31 |
| validar | comprobaciones | 21 | 41 |
| auditoria | cruza mensajes y requisitos | 1 | 1 |

- `titulares`, `artistas`, `sellos`, `informe`, `portadas`, `referencias` y `auditoria` no son críticas: si fallan se apunta un aviso, la carga sigue y **no se reintentan** al reanudar.
- Añadir una fase = un módulo con `main()` + una entrada en `data/fases.yaml` + su contrato en `data/contratos.yaml`.
- Añadir una entidad (por ejemplo, sellos) = una entrada en `data/entidades.yaml`; usa la tabla genérica `entidad` del almacén. Hoy no hay ninguna.

### El orquestador (`python -m scraper.pipeline`)
- Opciones: `--incremental`, `--nueva`, `--git`, `--solo-reanudar`, `--recalcular`, `--con-motivo`, `--desde=`, `--fases=`, `--solo=` (fuentes), `--fechas=`, `--humo`.
- Códigos de salida: 0 terminó, 1 falló una fase, 2 parámetro malo, **75 parada parcial** (a propósito, se reanuda).
- Estado en `data/estado_pipeline.json`. Las ejecuciones a la carta (`--fases`, `--desde`, `--solo`, `--fechas`) usan `data/estado_pipeline_manual.json` y no pisan una carga a medias. La semanal aparta la completa a medias (`…_completa.json`) y luego sigue.
- `--solo-reanudar` (la diaria) sigue la carga a medias, la «a la carta» cortada o la apartada. Plazo: 7 días desde la última fase que avanzó; si una fase falla 3 veces, se empieza otra.
- «Hecha» significa solo que el estado lo dice: el código nuevo no la repite. Una fase nueva a mitad sí obliga a repetir las de detrás.
- Qué hace cuando algo se tuerce (git muerto o colgado, estado roto, fase colgada…): `tests/test_pipeline_situaciones.py`. Luigi, Kedro, Hamilton y DBOS se probaron en 21 situaciones y ninguno mejora esto (N9.675).
- **Saltarse una fase** (analizado el 24-dic, N9.651): se nombran las que sí se quieren con `fases=` (las demás se dan por hechas y se usa lo guardado); en la línea de órdenes, `--desde=` sigue desde una. `modo=recalcular` son las 7 fases que no salen a internet a leer revistas. Todas menos una: `fases=-portadas` (N9.655).

### Cortes y reanudación (`scraper/punto_control.py`)
1. GitHub corta un trabajo a las 6 h; el nuestro tiene 355 min y la carga se para sola a los 310 (`persistencia.limite_carga_min`).
2. El orquestador recibe TERM y lo pasa a la fase. La fase vacía lo que haya **registrado** (`registrar`, `registrar_guardado`; tope 20 s) y sale con 75. Si en 90 s no sale, se la mata.
3. **Trampa**: sale con `os._exit`, así que ni `finally` ni `atexit` corren. Lo que no esté registrado se pierde.
4. Se sube un punto de control: estado, `docs/estado.md` y dos grupos de ficheros: `persistencia.punto_control.caches` y lo que cada fase declara como `fichero:` en `contratos.yaml` (hoy solo `artistas`, 12 ficheros).
5. El mismo punto de control se sube cada 30 min y al empezar cada fase. Al cerrar una fase se sube todo.
6. El workflow se relanza solo, hasta 4 veces, con los mismos parámetros. En la carga real tardó 3-4 minutos en volver a empezar.
- **Regla al tocar una fase**: fichero nuevo que cueste rehacer → `registrar_guardado` en el código **y** `fichero:<clave>` en `contratos.yaml`.
- Prueba de referencia: `tests/test_corte_reanudacion.py` (TERM y KILL en todas las fases, de juguete).

### Dónde se guarda cada cosa de verdad

| Qué | Dónde | ¿Sobrevive a la máquina? |
|---|---|---|
| Discos, artistas, estado, métricas | `data/*.json` en la rama `datos` | sí |
| Candidatos | `data/candidatos/AAAA-MM.jsonl` en `datos` (32 ficheros) | sí |
| Lo consultado a MusicBrainz | `data/cache/musicbrainz/*.jsonl` en `datos`; al abrirlo se monta `data/novedades.db` (SQLite, fuera de git) | sí |
| Páginas y lecturas de fuentes | `data/cache/http/paginas.sqlite` (requests-cache) y `data/cache/lecturas`, un solo tar.zst en la caché de Actions | sí, 7 días sin uso y tope de 10 GB |
| Índices de MusicBrainz | caché de Actions (`volcado-mb-f2-*`, `volcado-artistas-*`, `volcado-detalles-*`) | sí, igual |
| Tablas de discos, candidatos y descartados | `data/almacen_datos.db` | **no**: se rehace desde los JSON en cada máquina |
| Web generada | `site/` en `datos`; se vuelve a generar al publicar | sí |

- Doble escritura (`almacen.doble_escritura: true`): manda el JSON. Usan el almacén recoger, enriquecer, criticas, busqueda_inversa y clasificar; las demás leen JSON.
- Migraciones numeradas en `almacen.py` (versión 5). Una migración publicada no se edita: se añade otra.
- Los `.db-wal`, `.nuevo` y `.viejo` nunca van a git. Un fichero de más de 95 MB se aparta y se sube el resto.
- Hoy el fichero más grande ocupa el 56 % del tope de 100 MB; la web, 779 MB, el 73 % del tope de Pages.
- Caducidades (`config.yaml → caducidad` y cercanas): páginas 20 h; «no encontrado» en MusicBrainz 10 a 20 días, hasta ×4, o hasta el volcado siguiente; discografía 60 días; ficha y biografía 180; parecidos 90.

### Workflows y horarios (hora UTC)

| Workflow | Cuándo | Qué |
|---|---|---|
| `semanal.yml` | sábados 05:23 (recogida); cada día 04:47 (reanudar) | `incremental` (lo normal), `recalcular` (reglas nuevas sobre lo ya leído, sin ir a las revistas), `reanudar`, `humo` y `completa` (pide `motivo` si ya hay discos), con `fases`, `solo`, `fechas` |
| `portadas.yml` | cada día 02:19 | si faltan portadas propias, lanza `semanal` con `fases=portadas,web` |
| `vigilante.yml` | cada día 07:23 | datos viejos (8 días), carga a medias (36 h), volcado viejo (14 días), caché (70 %) o repositorio (50 % de 10 GB) llenos, fallos nuevos; comenta en la petición #30 |
| `volcados.yml` | viernes 06:41 | construye los índices del volcado de MusicBrainz |
| `universo.yml` | día 8, 03:17 | cuenta cuántos discos existen de nuestros géneros |
| `pruebas.yml` | al subir código | pytest (cobertura mínima 70 %), análisis de workflows, web en 4 trozos |
| `publicar-rama.yml` | tras Pruebas en verde | puerta de validación y fusión a `main` |
| `publicar.yml` | cambios de `site/` en `main`, tras una carga o a mano | datos + web + despliegue + prueba en vivo |
| `aviso.yml` | cuando termina un workflow | comentario en la petición #30 |
| `respaldo.yml` | al acabar una carga y a mano | copia de `data/` y `docs/` de `datos` en una Release; quedan las 3 últimas |

- La recogida es sola, los sábados (repuesta el 24-dic, mensaje 561). El vigilante avisa a los 8 días.
- Colas: `datos` (una carga detrás de otra, hasta 100 esperando), `portadas`, `humo`, `publicar`.
- Lanzar siempre con `ref=main`: la caché de Actions solo se ve desde la misma rama o la principal.
- `modo=humo` prueba todas las fases con pocos datos en menos de 25 min y guarda en `datos-humo`.

### Cómo se completan los datos
**Quién lo hace.** El workflow `semanal.yml` de GitHub, sin sesión de Claude. La carga con discos nuevos sale sola cada sábado; cada día se reanuda sola la que quede a medias y cada noche se copian las portadas que falten.

**Discos nuevos:**
1. `recoger` lee las fuentes. En modo incremental relee 3 semanas (`dias_relectura_incremental: 21`), o desde la última lectura buena de cada fuente (`leida_bien`) si es más vieja; en la completa, toda la ventana. Une repetidos, busca el disco en MusicBrainz y Bandcamp y aplica las reglas. Lo apartado queda en `data/descartados.json` con su motivo.
2. `enriquecer` añade enlace, portada, canciones y etiquetas de otros servicios.
3. `criticas` y `busqueda_inversa` buscan notas y reseñas.
4. `clasificar`, `mapear` y otra vez `clasificar` ponen familia y subgénero.
5. `artistas`, `portadas`, `web`, `referencias` y `validar` completan y comprueban.

**Discos que ya estaban:** se conservan y se les suma lo nuevo sin pisar lo que se sabía (`scraper/fusion.py`: una fecha solo cambia por otra más segura), también en la carga completa (`--fusionar`). Lo consultado caduca y se vuelve a pedir según los plazos de arriba. Una incremental sin candidatos guardados falla con un aviso.

**Años pasados:** la ventana son 5 meses atrás, 6 adelante y los años enteros 2025 y 2026 (`ventana` en `config.yaml`). De 2019 a 2024 solo hay las listas de fin de año. Otro año (N9.658): añadirlo a `anios_completos`, crear `portadas-AAAA` y lanzar `fechas=`.

### Cifras reales de la última carga completa
- Del 21-dic 15:23 al 22-dic 04:43: **13 h 20 min**, con tres reanudaciones. 30.207 unidades en recoger; 12.065 llamadas de red y 1.040 de caché **en las últimas pasadas**; 41 respuestas 304.

### Decisiones tomadas y lo que se probó y no sirvió
- **Orquestador propio, en revisión (N9.675).** Airflow y Kestra piden servidor. Luigi, Snakemake, DVC y Dagster no, y reanudan bien (probado el 26-dic).
- **asyncio, httpx, aiohttp**: mismo tiempo que con hilos (±3 %).
- **No repartir MusicBrainz entre varias máquinas**: el límite de 1 petición por segundo es del proyecto. Lo legítimo es el volcado.
- **SQLite sí**: 247 MB en bruto, 42 MB comprimido, consulta en menos de 0,1 ms, copia segura con `VACUUM INTO` en 0,14 s. **DuckDB no**: las comprobaciones de datos ya tardan unos 6 s.
- **Copia de seguridad: Release de GitHub** (menos de 2 GB por fichero), subiendo antes de borrar; nunca `--clobber`. Descartados Git LFS (10 GB de descarga al mes), Hugging Face, R2, B2 y Litestream.
- **trafilatura no**: conserva el título en 21 de 30 páginas; lo nuestro, en 26 de 30. **model2vec no**: 62 aciertos de 97 frente a 95. **rapidfuzz sí**: 0,015 s frente a 0,54 s y mismas decisiones.
- **Límites de GitHub**: trabajo 6 h, caché 10 GB, fichero 100 MB, Pages 1 GB, 1.000 llamadas de API por hora. El reloj programado llegó a retrasarse 11-17 h y se apaga tras 60 días sin actividad.
- **Tope de gasto cero**: solo máquinas `ubuntu-*`, sin caché de pago (`tests/test_tope_gasto.py`).
- **Errores que no hay que repetir**: 127.000 páginas en git (rompían las acciones); caducidad por fecha del fichero; todo lo «no encontrado» caducando el mismo día; `orden | tee` sin `pipefail` (la puerta no frenó nada del 5 al 21-dic); lista a mano de ficheros que guardar (olvidó 11).

## Modelo de datos (mensaje 524)
La definición completa (tipo de cada campo, obligatorio u opcional, relaciones) está en `data/modelo.yaml`. **Una pantalla o un dato nuevo se define ahí antes de programarlo.**
Lo comprueba solo `modelo_de_datos` en cada carga. Medido el 23-dic con la última carga (18.642 discos, 17.094 reseñas y 13.962 artistas): todos lo cumplen.
Lo completan `data/campos.yaml` (fuente y licencia de cada campo), `data/contratos.yaml` (qué lee y deja cada fase) y `data/entidades.yaml` (molde para entidades nuevas, sin usar).

```mermaid
erDiagram
  FAMILIA ||--o{ GENERO : agrupa
  DISCO }o--|{ FAMILIA : "es de"
  DISCO }o--o{ GENERO : "tiene"
  DISCO }o--o{ ARTISTA : "firmado por"
  DISCO }o--o| SELLO : "publicado por"
  DISCO ||--o{ RESENA : recibe
  RESENA }o--|| MEDIO : "publicada en"
  BIBLIOTECA }o--o{ DISCO : guarda
  BIBLIOTECA }o--o{ ARTISTA : sigue
```

| Entidad | Qué es | Dónde se guarda | Campos obligatorios |
|---|---|---|---|
| **disco** | Un álbum de estudio o en directo, en inglés, de 2025 en adelante. Es la entidad central. | data/discos/AAAA-MM.jsonl | id, artista, titulo, fecha, fecha_exacta, fecha_origen, estado, familias, tipo, fuentes, detectado |
| **resena** | La crítica de un disco en una revista o web. | dentro de cada disco (`resenas`) | fuente, nombre |
| **artista** | Persona o grupo con ficha propia. | data/artistas.json | fecha_discografia |
| **medio** | Revista o web que publica críticas. | data/medios.yaml | id |
| **familia** | Cada una de las 9 pestañas de género (Country, Folk, Blues…). | data/taxonomia.yaml | id |
| **genero** | Subgénero de una familia. La lista es cerrada y solo la cambia el usuario. | data/taxonomia.yaml | id |
| **sello** | Discográfica. En el disco, su nombre; la ficha, con el número de MusicBrainz, sale de sus propios discos (`scraper/sellos.py`). | disco (`sello`) y `sellos_info.json` | nombre junto (`clave_sello`) |
| **biblioteca** | Lo que guarda cada persona (Mi música). Vive en su teléfono; la web no lo ve. | navegador (`milista`, `siguiendo`) | id del disco o nombre del artista |

Lo que el modelo dejó a la vista: 2.172 discos (12 %) sin unir a su artista (N9.620).

## Prueba de humo (`modo=humo`)

`gh api repos/estebancobo-dot/novedades-discos/actions/workflows/semanal.yml/dispatches -f ref=<rama> -f 'inputs[modo]=humo'`. Es una carga normal con poco volumen, contra las webs reales y a su
ritmo; ajustes en `data/config.yaml` → `humo`. No guarda caché ni toca `datos`: deja el resultado en `datos-humo`.

- Los contadores salen de la propia capa HTTP: cada fase, lanzada con `scraper.punto_control`, vuelca al terminar los contadores de sus `Navegador` (red, caché, 304, errores por web). «Peticiones» = red + caché + 304; «% caché» = caché / peticiones. Una fase que no usa esa capa (p. ej. `web`, `validar`) sale con 0 y un aviso.
- **Falla (código 1, ejecución en rojo)** si: alguna fase termina con código distinto de 0 o parcial; una fase pasa de su tope; la ejecución pasa de 25 min; o falta una salida mínima: ≥ 5 candidatos tras `recoger`, ≥ 1 disco tras `clasificar`, ≥ 5 de las 8 fuentes en «ok» (una web caída un día no debe tumbar la prueba), `site/data` con ficheros, `data/validacion.json` escrito. Un ritmo sospechoso (más peticiones de red a una web de las que caben en el tiempo de la fase a su intervalo) sale como **aviso** 🟡, no como fallo: el ritmo lo impone la capa HTTP (MusicBrainz ≥ 1,1 s, Bandcamp 4 s, `robots.txt` y `Crawl-delay`) igual que en la carga real.
- Qué **no** comprueba: la prueba en navegador y Lighthouse de la validación completa (se pasan en `Pruebas` y en la carga completa), la publicación en Pages, el guardado de la caché de Actions ni las llamadas a Claude. Las salidas y el aviso de caché fría sirven solo de orientación: en humo la caché de páginas está caliente y el % de caché es alto.

**Volcado de MusicBrainz (A6).** `volcados.yml` (viernes, o a demanda; cola `volcados`; permisos de solo lectura) baja el último `release-group.tar.xz` (~1 GB) en streaming con `Navegador.flujo` (ritmo, robots y bloqueo de la capa común), lo descomprime al vuelo, se queda con los álbumes y EP de 2023 en adelante (o sin fecha) y escribe el índice reducido `data/cache/volcado_mb.jsonl.gz` (atómico; falla si salen menos de `volcados.minimo_guardados` filas o si el flujo se corta antes del final, y no sustituye un índice bueno por uno malo). Lo guarda en la **caché de Actions** (clave `volcado-mb-<fecha del volcado>`), nunca en git (`persistencia.fuera_de_git` incluye `indice_volcado_mb`). `semanal.yml` (y el humo) lo restauran con `restore-keys: volcado-mb-`; `recoger` lo carga (`enriquecimiento.musicbrainz_indice`, `volcado_mb.Indice`, que lee la lista JSON de antes y este JSONL) y `MusicBrainz` lo consulta **antes** de la API: pareja exacta de título y artista y la misma `_elegir` de siempre; sin pareja se llama a la API una vez; lo que ya no estaba se mira gratis en cada copia nueva y solo 100 por carga se repreguntan. Contador: `estado_fuentes.json → musicbrainz.desde_volcado`. Matiz de alcance de la caché de Actions: una caché creada desde una rama solo la ven esa rama y las que salen de ella; la del `schedule` (rama por defecto) la ven todas.

## Portadas y ficheros de la web

### Las portadas en una frase
Cada disco trae una dirección de foto. Un repositorio por año guarda nuestra copia y la web la enseña al momento; si no hay copia, la pide a su sitio.

### De dónde sale la foto de cada disco (26-dic, 21.557 discos)
| Origen | Discos | Cómo se ve |
|---|---:|---|
| Nuestra copia (`portadas-2025`, `portadas-2026`): Cover Art Archive | 15.301 | al momento; en la ficha y al ampliar, 1.200 px |
| Nuestra copia: Bandcamp y revistas | 528 | igual; las de revistas, hasta 800 px |
| Deezer, enlazada (sus condiciones no dejan copiar) | 4.827 | nítida; algo más lenta |
| Cover Art Archive directa, aún sin copiar | 88 | más lenta |
| Sin foto en ninguna fuente | 813 | dibujo con el nombre |

### Cómo se copian (`scraper/portadas_anio.py`, N9.503 y N9.681)
- La lanza cada repositorio, una vez al día y por turnos: 1 petición cada 5 s a Cover Art Archive y cada 4 a Bandcamp, 5 h como mucho. Primero lo nuevo, luego lo que hay que rehacer.
- De una descarga de 1.200 px salen dos AVIF **enteros**, de 400 y 800 px (13 y 41 KB); las de Bandcamp y revistas, también un JPG de 500 para WhatsApp y RSS.
- **Edición digital**: si Cover Art Archive tiene la portada del CD o del vinilo y la digital, se copia la digital (2.214 discos). La otra suele ser una foto del disco: oscura, torcida o con
  pegatina; en 9 de 9 la digital era la limpia. Lo dice la copia de MusicBrainz (`data/discos_portada_digital.json`), sin preguntar a nadie.
- `indice.json` (cuáles hay), `sin.json` (no existen; se reintentan a los 60 días), `enteras.json` (no recortadas), `ediciones.json` (de qué edición) y `tonos.json` (color mientras llega).
- Un 403, 429 o 503: se para y se sigue otro día. Las webs de revistas que nos bloquean no se piden.
- Deezer nunca se copia. En `site/img` quedan copias viejas que la web ya no usa; no se borran sin permiso.
- La carga no copia nada: las listas se bajan cada vez que se monta la web. `portadas.yml`, cada noche, lanza `fases=portadas,web` si hay copias nuevas que la web no conoce.

### Por qué así (medido el 26-dic con las mismas fotos)
| Opción | Resultado |
|---|---|
| Copia de 800 px | 0,12 s con 4G buena y 0,36 con lenta; en listas no pierde nada, en la ficha sí (54 puntos de 100 frente a 65) |
| Original de 1.200 en Cover Art Archive | 1,3 y 2,3 s: por eso entra por detrás, sin esperarla |
| Guardar también 1.080 px | 890-1.030 MB solo 2025: GitHub Pages admite 1.000 |
| WebP, JPEG XL | WebP pesa más; JPEG XL no está en todos los móviles |
| wsrv.nl, jsDelivr | 0,5-0,8 s y sin garantías; jsDelivr no admite repositorios de más de 50 MB |
| Comparar con otra fuente para hallar equivocadas | 400 discos: ninguna de otro disco; 24 distintas, casi todas por la edición |

### En el navegador (`site/js/01-base.js`, `02-portadas.js`, `site/sw.js`)
- La ficha pinta la foto que ya se veía, encima la de 800 y, cuando no queda otra foto en camino, la de 1.200 (`masNitida`). No la pide con mala conexión o ahorro de datos, ni la pone si no es la misma foto.
- Una sola reserva de fotos (`pedirFotos`): primero lo que se ve, luego lo que viene al bajar. Las portadas guardadas en el móvil: hasta 3.000.
- Hosts cerrados (`imagen_hosts` en `data/presupuesto_rendimiento.yaml`): nuestras copias, Deezer, Cover Art Archive, Bandcamp y Apple.

### Los ficheros de la web (`scraper/web/`, unos 35 s)
`python -m scraper.web` lee `data/*.json` y escribe: `inicio.json` (lo que se ve al abrir) e `inicio_resto.json`; `anio/`; `genero/`; `artistas/`;
`buscar/`; `d/` (un fichero por disco); `fichas/` (lo mismo por mes); `top/`, `mejores/`, `listas/`; páginas `d/` y `a/`; 40 RSS; calendarios; mapa del sitio.
- Si falta artistas, popularidad o fama, se para (`exigir_entradas`). Si un fichero pasa de su tope, se para (`manifiesto.py:58`): el de 2025 va al 78 %.
- Las carpetas se cambian de golpe al terminar; los ficheros sueltos, no.
- Pesos: por disco 82 MB, artistas 44, buscar 37, fichas 29, género 20, años 6. Cada disco está en 8 clases de fichero.
- `publicar.yml` genera la web entera otra vez, borra `discos.json`, publica y comprueba la web real en un móvil simulado. Antes compara con la web puesta y no publica si faltan más del 10 % de discos o reseñas, en total o en un año (`web.caida_maxima_pct`; un año futuro solo avisa; a propósito: «aceptar_menos»).
- `discos.json` (6 MB) solo sirve a las pruebas y a la validación.
- Las entidades nuevas se declaran en `data/entidades.yaml` (probado con una de juguete; los sellos aún no lo usan).

### Límites
- GitHub Pages: 1 GiB por sitio y 100 GB al mes (orientativo). El 22-dic, unos 490 MB en local (aviso al 70 %, fallo al 90 %).
- ≈25 KB y 4 ficheros por disco. A 5 años ≈1,1 GB y a 10 ≈2,3 GB si no se recorta; por eso los 20 años son decisión aparte (N9.492).
- Git: 100 MB por fichero; el mayor va al 56 %.

### Informe y referencias
- `informe.py` escribe `docs/informe.md` en 4 s. Nadie lo lee: ni la web ni la validación. Su tabla «web frente a cada fuente» no puede salir
  mal, porque la web es la suma de todas (lo dice él mismo).
- `referencias.py` sí es útil: compara con Metacritic (148 discos, 98 en la web, 2 perdidos) y ListenBrainz (225, 85 y 2). 646 s y 144 peticiones.

### Decisiones tomadas: no volver a abrirlas sin datos nuevos
| Idea | Por qué no |
|---|---|
| wsrv.nl, Cloudflare Images | intermediario sin garantías; tope de 5.000 fotos al mes y pide cuenta |
| Cloudflare Pages y Workers | mirado el 23-dic: 20.000 ficheros gratis y 100.000 de pago ([límites](https://developers.cloudflare.com/pages/platform/limits/)); la web tiene más de 75.000 y pide cuenta |
| Netlify, Vercel | 100 GB al mes gratis, como GitHub Pages; no arreglan nada que falle y piden cuenta |
| Blacksmith, Depot, Namespace, RunsOn (máquinas de CI) | de pago por minuto; las de GitHub son gratis y sin tope en un repositorio público ([precios](https://docs.github.com/billing/managing-billing-for-github-actions/about-billing-for-github-actions)) |
| AVIF | Deezer no lo sirve (403) y nuestras copias ya pesan 16 KB |
| Copia propia de 1.000 px | llevaba el sitio a 1,1-1,6 GB |
| Astro, Svelte y similares; Workbox | reescribir sin ganancia medida; el tiempo se iba en fotos y maquetado (`docs/web.md`, comparación del 24-dic) |
| TheAudioDB, fanart.tv para las que faltan | 2 de 40 |
| SQLite leída a trozos para buscar | 1,8 MB por búsqueda; para listas ordenadas sí sirve (200-470 KB, 50-120 lecturas) |
| D1, Turso, Supabase, Neon | piden cuenta; el usuario no quiere abrirla sin garantías |

### Comparado con lo que hay hoy (23-dic-2026, N9.600, mensaje 511)
Lo medido antes sigue en «Decisiones tomadas y lo que se probó» de cada parte; en `docs/web.md` (Svelte, Preact, MiniSearch, Pagefind) y en `docs/fuentes-y-generos.md` (Scrapy, Splink, embeddings).
| Pieza | Lo nuestro | Mirado (gratis, de pago y de GitHub) | Decisión |
|---|---|---|---|
| Alojamiento | GitHub Pages, 1 GB | Cloudflare, Netlify, Vercel (tabla de arriba) | Se queda. Vigilar el tamaño: 75 % |
| Máquinas y procesos | GitHub Actions | Blacksmith, Depot, Namespace, RunsOn: de pago. BuildJet y Cirrus CI han cerrado | Se queda: gratis y sin tope en público |
| Fusión a `main` | `publicar-rama.yml` | [cola de fusión de GitHub](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) | Se queda: la cola es solo para organizaciones, no para una cuenta personal |
| Orquestación | `pipeline.py` | Luigi, Snakemake, DVC, Dagster, Prefect, doit, Kestra | En revisión: cuatro reanudan igual de bien sin servidor (N9.675) |
| Datos de la máquina | rama `datos`, SQLite y Releases | [Hugging Face](https://huggingface.co/docs/hub/storage-limits): público gratis, menos de 100.000 ficheros | Se queda: pide cuenta. Es la mejor salida si GitHub se queda corto |
| Fotos | un repositorio por año | Cloudflare R2 (10 GB gratis), ImageKit (20 GB al mes), Bunny y Cloudinary (de pago al crecer) | Se queda: piden cuenta |
| Vigilancia | `vigilante.yml` | [Healthchecks.io](https://healthchecks.io) (20 avisos gratis, pide cuenta), Uptime Kuma (pide servidor), Upptime (usa el mismo reloj de GitHub que falla) | Se queda |
| Comprobar datos | `validar.py` | Soda Core (licencia restrictiva desde enero de 2026), Great Expectations, Pandera | Se queda; hay que partir `validar.py` (N9.599) |
| Leer la nota de una reseña | 1 función con BeautifulSoup | [extruct](https://pypi.org/project/extruct/): última versión de noviembre de 2024 | Se queda |
| Recoger de revistas y tiendas | `navegador.py` y `lectores.py` | [Scrapy y Crawlee](https://dev.to/crawlee/scrapy-vs-crawlee-3omi) (gratis; su ventaja es rastrear a gran escala o con navegador). `feedparser`, medido el 23-dic con los 12 feeds activos: 251 de 251 entradas con el mismo título, enlace y fecha, y tarda más | Se queda: aquí se piden pocas páginas, despacio y con `robots.txt` |
| Discos nuevos del mundo | MusicBrainz, ListenBrainz y Deezer | [«Fresh releases» de ListenBrainz](https://listenbrainz.readthedocs.io/en/latest/users/api/misc.html) (hasta 90 días por petición) | Ya es una de nuestras fuentes (`radar_listenbrainz`) |
| Completar la ficha del disco | `enriquecer.py`: primero el identificador, luego el texto con rapidfuzz | [beets](https://pypi.org/p/beets) (ordena archivos de música propios: compara canción a canción, y no tenemos archivos), [MusicMetaLinker](https://awesome.ecosyste.ms/projects/github.com%2Fandreamust%2FMusicMetaLinker) (enlaza canciones, 5 estrellas) | Se queda; hay que partirlo (N9.599) |
| Fichas de artista | volcado semanal de MusicBrainz, Wikidata y Wikipedia | [copia en directo de MusicBrainz](https://musicbrainz-docs-development.readthedocs.io/en/latest/products/live_data_feed.html) (cada hora, pide cuenta y un servidor PostgreSQL), [Last.fm](https://www.last.fm/api/tos) (pide clave, solo uso no comercial), TheAudioDB (2 de 40) | Se queda |
| Pruebas de imagen | capturas miradas a mano | [`toHaveScreenshot` de Playwright](https://playwright.dev/docs/test-snapshots) (gratis, ya instalado), Argos y Percy (5.000 capturas al mes, piden cuenta), Lost Pixel (cierra) | **Cambiado** el 23-dic: la de Playwright (N9.602) |
| Hacer las páginas | Python: 18.377 páginas de disco en 0,7 s | Eleventy: 1,6 s las mismas | Se queda (N9.623) |
| Aplicaciones parecidas | — | MusicHarbor, Opus, AlbumsRadar, MusicDrops (iPhone); albumz, Trackly, MusicReleaseTracker (GitHub) | Ninguna junta críticas por género. Avisan al móvil cuando sale un disco de tus artistas; nosotros solo al abrir la web |
| Spotify como fuente | descartada | en 2026 [pide cuenta Premium y 5 usuarios como máximo](https://developer.spotify.com/blog/2026-02-06-update-on-developer-access-and-platform-security) | Sigue descartada |

### Historia de los arreglos de las portadas
| Fecha y commit | Qué se probó | Qué pasó |
|---|---|---|
| 6-dic `75fc0e028` | copiar las de Cover Art Archive a 250 px | arregló las más lentas, pero quedaron borrosas; hasta el 8-dic (`ead835c2f`) ni se guardaban |
| 11-dic `bec0245fc` | copiar las de revistas | bien, pero tardó días en ejecutarse |
| 12-dic `3fb7e4027` | cargador de fotos propio y webp de Deezer | llegaban tarde: ajustado el 13-dic (`6d9ec7a6f`) |
| 13-dic `60bb5b7fd` | cerrar webs ajenas (una foto pesaba 836 KB) | bien; 236 discos sin foto hasta copiarlas |
| 13-dic `d3405c92e` | copia de 500 px de Cover Art Archive | **la web nunca la usó**; se sigue publicando (≈208 MB) |
| 13-dic `32563925a` | copia propia de 250 px, solo discos recientes | rápida (252 ms frente a 688) pero borrosa |
| 14-dic `5d4d8e318` | rehacerlas todas a 400 px | nítidas; el tope de 500 por ejecución las dejó a medias una semana |
| 19-dic `b35f01406` | copiar en paralelo | en serie, 500 tardaban más de una hora |
| 20-dic `467c5fbbc`, `ebeed72a7` | vaciar tarjetas lejanas y cancelar descargas | **provocó el parpadeo**; quitado el 22-dic |
| 20-dic `e077a2cfa` | miniatura de 200 px | bien, pero la web las pedía antes de existir: 404 y doble petición (corregido el 21-dic, `67d2d0aee`) |
| 21-dic `839f20fb8` | subir los topes a 6.000 | se copiaron por fin las recientes y las que tienen reseñas |
| 21-dic `31826867f` | proceso cada noche | solo vigila la portada de inicio |
| 22-dic `34a065857`, `d2fac574c` | cargador simple que nunca cancela, color medio | arregló el parpadeo; las pruebas no lo habían visto porque ahí el cargador se apagaba |

**Por qué no se acababa de arreglar**: (1) cada arreglo añadió un sistema encima del anterior en vez de sustituirlo; (2) siempre se midió la
portada de inicio, no los listados; (3) las pruebas sirven las fotos al instante, así que nunca ven una foto lenta; (4) la regla «solo recientes o con
reseñas» se puso cuando el tope era de 500 y no se quitó al subirlo a 6.000.

### Decisión del 22-dic: un solo sistema (N9.503)

- **Deezer no permite copiar** («not authorised … to make any local copy of any Content», condiciones leídas el 22-dic). No se copia nada más de Deezer y lo copiado se sustituye.
- **Cover Art Archive** no prohíbe copiar ni limita el ritmo; los derechos de cada portada son de su dueño. 14.796 de 18.362 discos ya tienen esa dirección; en una muestra de 24 existían las 24 a 500 px (2-8 s cada una).
- De los 5.271 discos que hoy piden la foto a Deezer, 4.649 la tienen en Cover Art Archive, 73 en Bandcamp y 549 solo en Deezer: esos se enseñan desde Deezer sin copiarlos.
- Peso: de 779 a unos 656 MB (estimado).

## Validación, requisitos y peticiones

**Qué comprueba qué**

| Pieza | Qué hace | Cuándo corre |
|---|---|---|
| `tests/` (pytest) y `tests/e2e/web.mjs` (navegador) | que el código y la web funcionen, con datos reales guardados | cada envío con código (`pruebas.yml`) |
| `scraper/validar/` (97 comprobaciones) | que los **datos** y la web cumplan `data/requisitos.yaml` | al acabar una carga (`semanal.yml`) y antes de fusionar (`publicar-rama.yml`) |
| `scraper/auditoria.py` | por cada petición del usuario, qué prueba la respalda | tras la validación de la carga |
| `tests/e2e/vivo.mjs` y `publicada.cjs` | la web **publicada**, en móvil: saltos, peso, letra, buscar, género, artista, recarga | tras cada publicación (`publicar.yml:89-93`) |
| `scraper/vigilante.py` | datos viejos, carga a medias, caché llena, rojos nuevos | cada día; comenta en la petición #30 |
| `scraper/tareas.py` | orden de trabajo; una tarea hecha sin prueba hace fallar Pruebas | a mano y en pytest |

**Entradas y salidas**
- Entra: `data/requisitos.yaml` (349 requisitos), umbrales en `data/config.yaml` → `validacion`, los datos de la rama `datos` y `data/validacion_web.json` (lo escribe `web.mjs`).
- Sale, siempre a la rama `datos`: `data/validacion.json`, `docs/validacion.md`, `data/historial_validacion.json`, `data/lighthouse.json`, `docs/auditoria-mensajes.md`, `docs/estado.md` y capturas.
- Tiempos: validar en Python, unos 6 s; la prueba en navegador, unos 5 min; el paso entero de la carga, 5-6 min (tope 12).

**Cómo se decide un estado**
- Cada requisito nombra comprobaciones: funciones de `validar.py` o `web:NOMBRE`. Vale la peor. Estados: bien, aviso, fallo, sin datos, sin comprobar.
- Severidad: `bloquea` (fases W1-W12 de `publicacion.fases` y las marcadas a mano), `vigila` o `info` (`validar.py:2192-2215`).
- Los requisitos nuevos de la web (W13 en adelante) solo «vigilan» en los datos, pero sí frenan: en `web.mjs` usan `comprobar`, que rompe Pruebas. Solo 17 usan
  `aceptacion` (`web.mjs:61`), que no rompe Pruebas; esos 17 frenan en la puerta.
- **Puerta** (`validar.py:2364`, `publicar-rama.yml:99`): cierra solo si algo que cumplía deja de cumplir. Lo que ya estaba en rojo en `datos` no cierra (decisión N9.479, para que
  un arreglo de la web no espere a una carga).
- **Peticiones** (`validar.py:2262`): salen «cumplida» si todos sus requisitos están en verde. No mira sus tareas.
- Comparación con la carga anterior del mismo tipo: avisa si algo cambia más del 30 % (`validar.py:2274`).

El resultado de la última carga está en `docs/validacion.md` (se escribe solo).


**Trampas conocidas**
- Un aviso no es un verde: una petición con un requisito en aviso sale «pendiente».
- `modulos_con_prueba` (`validar.py:1629`) solo busca el nombre del módulo en las pruebas.
- `web.mjs` cambia toda imagen externa por un punto de 1×1 (`:69-80`): ahí nunca se verán portadas lentas.
- `capturas_al_dia` mira la fecha del fichero en disco, que en GitHub es la de la descarga: siempre da 0 días.
- El 1 de enero, `mejores_del_anio` (`validar.py:1508`) mira el año nuevo, casi vacío: puede dar un falso rojo (sin comprobar).
- Con `| tee` se pierde el código de salida: del 5 al 21-dic la puerta no frenó nada por eso.
- `git add` sin `-f` de algo ignorado hace fallar el paso; con `continue-on-error` queda en verde. Pasó del 8 al 11-dic.

**Decisiones tomadas**
- Muestra revisada: mínimo 65 % (usuario, 21-dic: «lo más laxo y sencillo»; antes 85). Reseñas: mínimo 30 %.
- Una mejora de la web no espera a la carga de datos (mensaje 161).
- Las pruebas completas, en GitHub y no en la sesión (mensaje 172).
- Lo que se valide queda como prueba o regla, no como revisión a mano.

**Lo que se miró y no sirve**
- Great Expectations: obligaría a reescribir las 97 comprobaciones. Soda Core: licencia propietaria.
- Pandera o Pydantic: solo mejorarían el mensaje de error. OpenTelemetry: no hay dónde alojarlo gratis.
- Grabar peticiones reales para las pruebas: pediría páginas a terceros. testmon: Pruebas de Python ya tarda unos 2 min.
- whylogs, Evidently, Frictionless: pesados para lo que ya se mide. Pasar las tareas a GitHub Issues: se pierden orden y dependencias.
- Partir la prueba del navegador en tres procesos en la misma máquina no la aceleró (4 min 47 s frente a 4 min 54 s). Sí ayudó repartirla en máquinas distintas.
- Ya adoptado: pytest-socket, guardia de escritura, revisión de workflows (actionlint y zizmor) y campo `prueba:` en las tareas.

## Cuántos años caben sin servidor

- **El usuario no quiere crear una cuenta** sin garantía de coste y de resultado: el prototipo se borró el 22-dic (N9.547; está en el historial de git, N9.485).
- **Hecho sin servidor (N9.488):** recuento por género y año dentro de `inicio.json`, `data/genero/<clave>-<año>.json` y Mi música con los ficheros de sus artistas. Un género de un año pesa lo mismo con 2 años que con 20.
- **Medido con 180.000 discos simulados** en una SQLite publicada como fichero y leída a trozos: las listas con el orden preparado piden 200–470 KB, pero en 50–120 lecturas; la búsqueda (1,8 MB) y combinar filtros (1 MB) no salen bien.
- **Decisión del 22-dic (N9.507): los datos siguen en ficheros por pantalla, no en una sola base SQLite.** Medido con los 17.711 discos:

  | Pantalla | Hoy (comprimido, en 1 petición) | SQLite a trozos (N9.492) |
  |---|---|---|
  | ficha de un disco | 2 KB | varias lecturas |
  | género y año | 11 KB la mediana, 198 KB la mayor | 280 KB en 70 lecturas |
  | artista | 1 KB la mediana | varias lecturas |
  | búsqueda | menos de 1 KB por trozo, 537 KB si entra una palabra corriente | 1.824 KB |

  Pesan 178 MB los datos y 34 MB las páginas para compartir; las fotos copiadas, 277 MB: lo que hay que quitar son las copias viejas (N9.548).
- **Conclusión:** género, año, orden y sellos caben sin servidor. Una búsqueda como la de Spotify y cualquier combinación de filtros sobre 20 años piden un servidor con base de datos. Se decide antes de cargar años viejos (N9.492).
