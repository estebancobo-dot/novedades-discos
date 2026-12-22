# Arquitectura, persistencia, fallos y pruebas

Este documento explica cómo está hecho el sistema, dónde se guarda cada cosa, qué pasa
cuando algo falla y qué está probado. Está escrito para quien lo mantenga, no para el
público de la web.

## 0. Dos carriles que no se estorban: el código y los datos (7-dic-2026)

Antes todo viajaba por la misma rama: un cambio de la web tenía que esperar a que acabara una carga de datos de horas, y al revés.
Ahora hay **dos carriles**:

| Carril | Rama | Qué guarda | Quién escribe |
|---|---|---|---|
| **Código** | `main` (y la rama de trabajo, que se fusiona sola a `main`) | programas, la web (`site/app.js`, estilos, textos), configuración (`data/*.yaml`), pruebas, documentos escritos a mano | la sesión de trabajo |
| **Datos** | `datos` | todo lo que escribe la máquina: discos recogidos (`data/*.json`, `site/data`, `site/d`, `site/img`, `site/rss`, `site/cal`), estado y validación (`docs/estado.md`, `docs/validacion.md`, `docs/informe.md`, `docs/auditoria-mensajes.md`, capturas) | las cargas de GitHub (`semanal.yml`) |

- La **carga de datos** (`semanal.yml`) trabaja en `datos`: antes de empezar trae el código de `main` (`python -m scraper.ramas sincronizar`)
  y solo sube a `datos`. Nunca toca `main` ni la rama de trabajo.
- La **publicación de la web** (`publicar.yml`) toma el código de `main`, le pone encima los datos de `datos`
  (`python -m scraper.ramas superponer`) y lo publica. Tiene su propia cola: no espera a ninguna carga, y una carga no espera a ella.
- **Publicar un cambio de código** (`publicar-rama.yml`): cuando las pruebas pasan, lo fusiona a `main` en el servidor de GitHub (no sube
  nada a la rama de trabajo) y pide la publicación.
- Las **pruebas** (`pruebas.yml`) y la puerta de publicación ponen encima los datos reales de `datos` antes de probar. Si una prueba
  necesita datos y no hay, se vuelve a ejecutar `python -m scraper.ramas superponer`.
- Qué es «dato generado» lo dice una sola lista: `data/config.yaml` → `publicacion.datos_de_la_rama`. Una prueba
  (`tests/test_separacion_codigo_datos.py`) falla si alguien guarda uno en el código.
- **En local**: `git fetch origin datos && python -m scraper.ramas superponer` deja los datos reales en tu copia (están ignorados por git:
  no se guardan por error). Para ver el estado del proyecto (`docs/estado.md`, `docs/validacion.md`) en GitHub hay que mirar la rama `datos`.

## 0 bis. Estado del código a 20-dic-2026 (qué cambió desde las secciones N9.81 y N9.102/103, que describen el 13-dic)

Las secciones largas de más abajo son análisis del 13-dic y siguen siendo ciertas como diagnóstico; esta lista dice **qué está ya en el código** (rama
de trabajo; lo marcado «sin unir» no está ni en la rama ni en `main`). Todo lo medido sale de `git log --since=2026-12-19` y del código; nada de esto
se ha vuelto a medir en una carga real salvo lo que se dice.

**Salida (web)**
- `scraper/web.py` **ya no existe como fichero**: es el paquete `scraper/web/` con `comun`, `principal`, `feeds`, `fichas`, `artistas`, `portadas`, `previa`,
  `resenas`, `confianza`, `fama`, `idiomas` (`python -m scraper.web` sigue valiendo: `__main__.py`). Donde las secciones D.3 y N9.102-4 dicen `scraper/web.py`,
  léase ese paquete.
- `site/app.js` **ya no existe**: son 8 scripts clásicos ordenados en `site/js/` (`01-base`, `02-portadas`, `03-listado`, `04-vistas`, `05-artista`,
  `06-busqueda-datos`, `07-ficha`, `08-arranque`), partidos por tema (commit `aa38185fb`, en `main`). `scraper/verificacion.py` y la prueba de alta densidad
  entienden «app.js» como esos scripts.
- La nota publicada sigue siendo la media de siempre; `nota_10` delega en `scraper.resenas` y existe `nota_agregada` (≥ 3 medios distintos) **lista pero sin
  publicar**: con ese mínimo solo ~700 de ~5.700 discos tendrían nota (commit `c27b5c6aa`).

**Recogida (`scraper/recoger.py`)**
- `main()` es una secuencia de **7 fases sobre un contexto común** `c`, sin cambiar la lógica (protegida por una prueba de equivalencia):
  `fase_preparar`, `fase_leer`, `fase_agrupar`, `fase_enriquecer`, `fase_reglas`, `fase_menciones`, `fase_escribir` (N9.103-1.3).
- Los números fijos de recoger están en `data/config.yaml` → `recogida.*` (N9.103-1.10) y hay una aportación por fuente (discos, únicos, reseñas, menciones) con
  aviso tras 3 cargas con 0 (N9.103-1.6; las métricas por fuente también las lee `validar`, commit `32015822c`).
- **Contrato de claves versionado** (N9.103-1.9): `data/contratos.yaml` → `claves` (`version: 1`, `versiones: {1: huella}`) lista las claves de un `Item` (lo que
  devuelven los lectores) y de un candidato. Quien añada, quite o renombre una clave debe subir `version` y apuntar la huella nueva; `tests/test_almacen.py`
  falla si cambian sin versión.

**Críticas, reseñas y búsqueda inversa**
- `scraper/referencia_wikipedia.py`: la referencia de Wikipedia (`data/referencia_wikipedia.json`, comprobación `famosos_presentes`) sale de la fase críticas a su
  módulo (N9.103-3.6). Listas y artículos van **solo por lotes de la API**, sin camino «uno a uno»; los discos de más de 240 días se refrescan con tope propio.
- Una reseña por (disco, medio) con prioridad por completitud (N9.103-3.4/3.13/3.2); búsqueda inversa por déficit (< 3 reseñas, solo reseñas, un medio una vez por
  disco: N9.103-3.7); **ejecución dirigida** `python -m scraper.busqueda_inversa --famosos N [--seco] [--fuentes ..] [--max-consultas N]` (los N discos más
  mencionados sin reseña, sin límite de fecha; `--seco` solo calcula el plan, sin red: N0.30, N9.103-3.1).
- `scraper/medios_enlaces.py` (recomprobar enlaces de reseñas: **solo la lógica con topes, sin red**; N9.103-3.14) y `scraper/medios_rendimiento.py`
  (`python -m scraper.medios_rendimiento`: estimación sin red de qué medio ganaría más discos sin reseña; vale para **ordenar**, no para prometer cifras).
  La tabla de qué lectores escribir está en `data/medios.yaml` → `lectores_pendientes` (decisión en `docs/fuentes-y-generos.md`, «Lectores de medios grandes»).

**Artistas**
- Ficheros nuevos (todos datos generados: van a la rama `datos`, nunca a `main`): `data/artistas_discos.json` (discos de cada artista, también colaboraciones,
  N9.103-5.6), `data/metricas_artistas.json` (peticiones, segundos, caché y errores por trabajo de la fase, `scraper/artistas_metricas.py`, N9.103-5.12),
  `data/popularidad_estado.json` (por disco preguntado: fecha y `dato`/`sin_dato`, N9.103-5.10) y `data/wikidata_acuerdo.json` (acuerdo de Wikidata con
  MusicBrainz, `python -m scraper.wikidata_artistas`, N9.103-5.8). Ficha única, caducidad repartida, repaginado y búsqueda de nombres: N9.103-5.2/5.3/5.5/5.6/5.7/5.11.
- `exportar_artistas` es la única función de salida de la fase (N9.103-5.13); el diseño de tablas de artista está en `scraper/artistas_esquema.py` **sin tocar
  `almacen.py`** (N9.103-5.4). `validar` mide la calidad por campo de los datos de artista (N9.103-5.14).
- TheAudioDB: medida y decisión en `docs/fuentes-y-generos.md` (resultado: se queda solo para género).

**Clasificación**: `mapear --propuestas` genera la lista de propuestas de subgénero con recuentos sin tocar la taxonomía (N9.103-4.8); el paso LLM de pago salió
(N9.103-4.12); `estado_fuentes` guarda el historial por pasada de clasificar y distingue «sin datos» de «no es nuestro» (N9.103-4.9/4.10).

**Pendiente de probar en humo (ramas SIN unir, ni en la rama de trabajo ni en `main`)**
- `worktree-agent-a802942c64631a144` — almacén (`scraper/almacen.py`): **migraciones 3 y 4** (tablas STRICT con columnas, instantánea con integridad, métricas y
  regresión, huella de idempotencia, contrato ODCS y alarmas de límites; `tests/test_almacen_n9106.py`). Escrito y con pruebas propias; **no se ha probado en humo** ni
  con el almacén real, y una migración publicada no se edita después.
- `worktree-agent-a82d62c92fe758baa` — `scraper/pipeline.py`: **huella de entradas por fase**, intentos con espera y tope, `ejecutar_fase` único y prueba de
  recorrido (N9.103-7.5, 7.6, 7.12) Misma situación: **pendiente de probar en humo**; no cuenta como hecho.

## 1. Visión general

```
           fuentes (prensa, sellos, listados, Wikipedia, radares MusicBrainz/Deezer, listas anuales)
                                         │  lectura educada: robots.txt, ritmo por web, caché
                                         ▼
 recoger ──► enriquecer ──► clasificar* ──► mapear ──► clasificar* ──► informe ──► web
                            (*consolidar: unir duplicados, apartar lo que no es disco nuevo)
 (unir,       (Deezer,       (taxonomía +   (etiquetas   (con lo      (docs/      (site/data,
  MusicBrainz, iTunes,        mapeo)         nuevas vía   mapeado)     informe.md)  RSS, .ics)
  Bandcamp,    Wikidata,                     Wikidata)
  reglas)      Discogs, Last.fm)
     │              │              │              │                        │             │
     ▼              ▼              ▼              ▼                        ▼             ▼
 data/candidatos  data/cache/   data/discos    data/mapeo_            docs/          GitHub Pages
 .json            etiquetas_    .json          etiquetas.csv          informe.md     (web estática)
                  extra.json
```

Entre `enriquecer` y `clasificar` va la fase **`criticas`** (`scraper/criticas_wikipedia.py`, 4-dic-2026): para los
discos que las listas «List of AAAA albums» de Wikipedia enlazan a su artículo, lee la tabla de críticas
(«Album ratings»: medio, nota, enlace, titular, autor, fecha) y la nota de Metacritic, y las añade como reseñas
(vía «wikipedia»). Caché `data/cache/criticas_wikipedia.json`. Después de `clasificar_2` va `artistas` (origen,
discografía y popularidad) y, al final, `referencias` y `validar`.

**Patrón:** *git scraping* (datos que un proceso programado recoge y guarda como archivos
versionados en el propio repositorio) + **web estática** (HTML, CSS y JavaScript sin
servidor) + **GitHub Actions** como ejecutor. Se eligió porque:

- no hay servidores ni base de datos que mantener ni pagar: el coste es cero;
- cada cambio de datos queda en el historial de git (se puede ver qué entró, cuándo y por qué);
- la web la sirve GitHub Pages desde su CDN: rápida y sin caídas propias;
- todo el proceso corre en GitHub, **sin depender de ninguna sesión de Claude ni gastar tokens**.

**Corregido el 21-dic-2026:** aquí ponía que «una base de datos no aporta nada que no den los archivos JSON».
No es cierto para la web: buscar llegó a bajar 1,5 MB por consulta. La comparación con un servidor y la decisión
están en «N9.485», al final de este documento.

**Tecnologías:** Python 3.12 (requests, BeautifulSoup/lxml, PyYAML, python-dateutil) en el
proceso de datos; JavaScript sin framework en la web (carga instantánea, sin paso de
compilación, nada que actualizar); service worker para uso sin conexión e instalación como
app; Playwright y pytest para las pruebas.

## 2. Todo se configura sin tocar código

| Qué | Dónde |
|---|---|
| Webs a leer y cómo (patrones, paginación, familia, si es mixta…) | `data/fuentes.yaml` |
| Familias, subgéneros, alias, descripciones, genéricas, ignoradas | `data/taxonomia.yaml` |
| Ventana de fechas, reglas (EP, reediciones, idioma), ritmos, rutas | `data/config.yaml` |
| Etiqueta → subgénero (respuestas de Wikidata, del LLM o a mano) | `data/mapeo_etiquetas.csv` |
| Idiomas de la web (`web.idiomas`, `web.idioma_por_defecto`) | `data/config.yaml` |
| Textos de la web, uno por idioma (con plurales y huecos `{n}`) | `site/i18n/es.json`, `site/i18n/en.json` |
| Familias, grupos y descripciones en otro idioma (`nombre_en`, `grupos_en`, `descripcion_en`) | `data/taxonomia.yaml` |
| Nombre del medio en la web si no vale el de la fuente (`nombre_web`) | `data/fuentes.yaml` |

## 3. Persistencia: dónde se guarda cada cosa

| Dato | Archivo | ¿En git? | Para qué |
|---|---|---|---|
| Discos recogidos, antes de clasificar | `data/candidatos.json` | Sí | Entrada de la clasificación; base de la recogida incremental |
| Discos publicados | `data/discos.json` | Sí | Lo que muestra la web |
| Descartes y su motivo | `data/descartados.json` | Sí | Auditoría ("¿por qué no sale X?") |
| Estado de cada fuente en la última recogida | `data/estado_fuentes.json` | Sí | Informe y resumen de la Action |
| Estado de las fases de la última ejecución | `data/estado_pipeline.json` | Sí | Reanudar por la fase pendiente |
| Listas de fin de año | `data/listas_anuales.json` | Sí | "Lo mejor del año" |
| Mapeo de etiquetas | `data/mapeo_etiquetas.csv` | Sí | Clasificación |
| Consultas a MusicBrainz, Bandcamp, Deezer, iTunes, Wikidata, Discogs, Last.fm | `data/cache/*.json` | Sí | No repetir consultas (semanas o meses de trabajo de red) |
| Lo leído de cada fuente | `data/cache/lecturas/` | No (caché de la Action) | Reanudar una recogida cortada sin releer las fuentes (30 h) |
| Páginas descargadas | `data/cache/http/` | No (caché de la Action) | No repetir la misma petición en 20 h |
| Web: índice ligero | `site/data/discos.json` | Sí | Cuadrícula, filtros y orden |
| Web: detalle de cada disco, por meses | `site/data/fichas/AAAA-MM.json` | Sí | Se descarga al abrir una ficha |
| "Mi lista" y preferencias de vista | `localStorage` del navegador | — | Sin cuentas ni datos personales en ningún servidor |

Todas las escrituras de archivos JSON son **atómicas** (se escribe un temporal y se renombra):
un corte a mitad de escritura deja el archivo anterior intacto.

## 4. Tolerancia a fallos

| Qué falla | Qué hace el sistema |
|---|---|
| Una web muestra una verificación anti-bots (Cloudflare…) o responde 401/403 | Se deja esa web en esa ejecución, se anota en `estado_fuentes.json` y en el informe. **Nunca se intenta saltar.** |
| `robots.txt` no permite una dirección | No se lee; queda como "prohibida" |
| 429 "demasiadas peticiones" | Se espera lo que pide la web (`Retry-After`) y se reintenta dos veces; si sigue, se trata como bloqueo |
| 503 de MusicBrainz (saturado) | Reintentos con espera creciente (5) |
| Error de red o tiempo agotado | Dos reintentos; si sigue, la fuente queda "error" y el resto continúa |
| Página vacía, RSS roto o 404 | La fuente queda "vacía"; no rompe nada |
| Una fuente cambia de formato | Sale "vacía" en el resumen de la Action y en el informe; se corrige su patrón en `fuentes.yaml` |
| El proceso se corta (reinicio, límite de 6 h de GitHub) | Lo leído de cada fuente y cada consulta ya están guardados; `scraper.pipeline` sigue por la fase pendiente. La Action diaria lo reanuda sola |
| Una fase falla | Se marca "fallida", el resto no se ejecuta con datos a medias y la siguiente ejecución empieza por ella. GitHub avisa por correo de la ejecución fallida |
| Wikidata no responde | Las etiquetas siguen "pendientes" y se intentan la próxima vez |
| Una portada no carga | Se prueba la de Deezer y, si tampoco, se muestra el nombre del artista sobre un color |
| El usuario está sin conexión | La web funciona con lo último que vio (service worker) |

**Ritmos que se respetan siempre:** MusicBrainz 1 petición cada 1,1 s (aunque haya consultas
en paralelo: un candado por web controla el inicio de cada petición), Bandcamp 1 cada 4 s,
iTunes 1 cada 3,1 s, Discogs 1 cada 2,5 s, el resto 1 cada 2 s o lo que diga su `robots.txt`.

## Cómo se completan los datos

Respuesta a la pregunta del usuario (4-dic-2026). La comprobación `doc_proceso_datos` (requisito R47) avisa si esta
sección desaparece. Todo lo hace la Action de cada sábado (`.github/workflows/semanal.yml`), sin sesión de Claude.

**Discos nuevos** (los que aparecen esa semana):

1. `recoger` relee las últimas 3 semanas de cada fuente (`recogida.dias_relectura_incremental: 21`): prensa, sellos,
   listados, radares de MusicBrainz y Deezer, listas de Wikipedia y listas de fin de año. Une repetidos, busca el disco
   en MusicBrainz y Bandcamp y aplica las reglas (EP, idioma, reediciones, fechas). Lo que se aparta queda en
   `data/descartados.json` con el motivo.
2. `enriquecer`: Deezer a todos (enlace, álbum/EP, portada, canciones); Wikidata, Discogs y Last.fm solo a los que
   aún no tienen subgénero.
3. `criticas`: si Wikipedia tiene artículo del disco, su tabla de críticas (medio, nota, autor, fecha, enlace).
4. `clasificar` → `mapear` (etiquetas nuevas: Wikidata y, si hay token, Claude del plan Pro) → `clasificar`.
5. `artistas` (origen y discografía de MusicBrainz, oyentes de ListenBrainz), `web`, `referencias` y `validar`.

**Discos que ya estaban** (de semanas anteriores):

- Se conservan con todo lo que ya tenían y se les **suman** las fuentes y reseñas nuevas (`_fusionar` en
  `scraper/recoger.py`): una reseña que sale un mes después del disco se añade a su ficha.
- Los descartes anteriores también se conservan (antes se borraban en cada lectura parcial; corregido el 4-dic).
- Lo que se guarda caduca y se vuelve a pedir: «no está en Deezer» a los 7 días (un anunciado aparece el día que
  sale), «no está en MusicBrainz» a los 10, las críticas de Wikipedia cada 14 días mientras el disco tenga menos de 8 meses, la
  discografía de cada artista cada 60.

**Años pasados:**

- La ventana es todo 2026 más los últimos 5 meses y los próximos 6 (`ventana` en `data/config.yaml`). Los discos de
  antes **no se recogen** semana a semana.
- «Lo mejor de cada año» de 2019 a 2025 sale solo de las 22 listas de fin de año (`rol: lista_anual` en
  `data/fuentes.yaml`, guardadas en `data/listas_anuales.json`): no hay catálogo completo de esos años.
- Cargar el catálogo completo de 2025 está pendiente (P1 en `docs/progreso.md`): basta con poner 2025 en
  `ventana.anios_completos` y lanzar una recogida completa (varias horas por el ritmo de MusicBrainz y Bandcamp).

## 5. Clasificación y uso de IA

1. **Reglas y alias** (`taxonomia.yaml`): la mayor parte. Deterministas, explicables.
2. **Mapeo de etiquetas** (`mapeo_etiquetas.csv`): cada etiqueta desconocida se resuelve **una sola vez**,
   sin intervención y **sin gasto**:
   - **Wikidata** (`scraper/mapear.py`), siempre y gratis: se busca el género y se sube por "subclase de"
     hasta un subgénero (p. ej. *blackgaze* → atmospheric black metal, *yacht rock* → westcoast);
   - **Claude con el plan Pro**, para lo que Wikidata no resuelva: en la Action semanal, mediante la
     Action oficial de Claude Code autenticada con el secreto `CLAUDE_CODE_OAUTH_TOKEN` (generado con
     `claude setup-token`; usa la suscripción, no la API de pago). Claude solo lee
     `data/etiquetas_pendientes.json` y escribe `data/respuestas_llm.json`; `scraper/etiquetas_llm.py`
     valida cada respuesta contra la taxonomía (un id inventado se rechaza y la etiqueta sigue pendiente)
     y la aplica. Si el plan llega a su límite o algo falla, se deja para la semana siguiente. También se
     puede hacer en una sesión de Claude Code con los mismos dos comandos (`exportar` / `aplicar`);
   - la vía de la **API de pago** (`scraper/llm.py`) existe pero está **desactivada** por decisión del
     usuario (`enriquecimiento.llm.activo: false`).
3. **Nunca se crean subgéneros automáticamente**: lo que se identifica como género sin sitio en la
   taxonomía queda como "propuesta" en el informe.

## 6. Rendimiento

- Web: el índice pesa **115 KB comprimido** con 1.267 discos (antes 243 KB); el detalle de cada
  disco se descarga por meses al abrir la ficha. Las portadas se cargan solo al verse (`loading=lazy`).
- Cuadrícula paginada por semanas ("ver semanas anteriores"), así que el navegador no pinta miles de tarjetas de golpe.
- Proceso de datos: todo lo consultado se guarda; la ejecución semanal solo relee las últimas
  semanas de cada fuente y solo consulta MusicBrainz por los discos nuevos. MusicBrainz responde
  en unos 3–4 s, así que sus consultas van en paralelo (4) sin pasar del límite de 1 por segundo.

## 7. Pruebas (se ejecutan en GitHub en cada envío: `.github/workflows/pruebas.yml`)

| Tipo de escenario | Ejemplos cubiertos | Archivo |
|---|---|---|
| Nominal | RSS y páginas con fecha, sello, nota, género y fecha de salida; disco reseñado en dos fuentes se une en uno | `test_lectores.py`, `test_extremo_a_extremo.py` |
| Reglas de negocio | EP, reedición/remaster, fuera de la ventana, fuente mixta con género ajeno, nota media, índice/fichas de la web | `test_extremo_a_extremo.py`, `test_web_y_fases.py` |
| Borde | Fechas sin año (año más cercano), "Sept.", 29 de febrero, fin de mes, fechas parciales de MusicBrainz, notas sobre 5/10/100, límite de subgéneros, ciclos en Wikidata | `test_util.py`, `test_web_y_fases.py`, `test_clasificar.py` |
| Error | Bloqueo anti-bots, robots.txt, red caída, 404, RSS vacío o roto, 429 persistente, 503, escritura fallida, lectura guardada dañada o caducada, Wikidata sin respuesta, fase que falla | `test_http.py`, `test_lectores.py`, `test_web_y_fases.py` |
| Reanudación | Relanzar la recogida sin red usa lo ya leído; el orquestador sigue por la fase fallida y no repite las hechas | `test_extremo_a_extremo.py`, `test_web_y_fases.py` |
| Concurrencia | Con 4 hilos, nunca dos peticiones a la misma web en menos del intervalo | `test_http.py` |
| Configuración y datos | Toda fuente bien definida y con patrones válidos, taxonomía coherente, mapeo apunta a subgéneros que existen, formato de los discos publicados | `test_config_y_datos.py` |
| Web (navegador real, móvil y escritorio) | Carga sin errores, familias, búsqueda vacía, ficha y su enlace, Qobuz, Mi lista y recarga, vista lista, órdenes, lo mejor del año, calendario, filtros, enlace profundo, botones con nombre accesible, imágenes con `alt`, sin desplazamiento horizontal en móvil | `tests/e2e/web.mjs` |

Las pruebas ya han encontrado y corregido dos fallos reales: el panel de filtros podía salirse
de la pantalla del móvil (la × quedaba fuera) y una escritura fallida dejaba un archivo temporal.

## 8. Qué está validado y qué no (27-nov-2026)

| | Estado |
|---|---|
| Fuentes probadas una a una con el robot real (≈70) | ✅ |
| Clasificación con los 5 últimos meses (1.267 discos, 76 % con subgénero) | ✅ |
| Web revisada con datos reales en móvil y escritorio + pruebas automáticas | ✅ |
| Pruebas automáticas en GitHub | ✅ (se ejecutan en cada envío) |
| Datos de todo 2026 | ⏳ recogida completa en curso |
| Action de datos en GitHub | ⏳ se activa al pasar a `main` |
| Web publicada | ⏳ falta pasar a `main` y activar GitHub Pages (Settings → Pages → Source: GitHub Actions) |
| Comparación de funciones con AOTY, RYM, Metacritic y AllMusic | ⏳ sus webs devuelven la verificación anti-bots de Cloudflare (no es `robots.txt`; ver «N9.106-A7»); pendiente de revisarlas con tu navegador |

## 9. Cómo se ejecuta

```
python -m scraper.pipeline                 # todo, reanudable (completa)
python -m scraper.pipeline --incremental   # la semanal
python -m scraper.pipeline --desde=enriquecer
python -m pytest                           # pruebas de Python
node tests/e2e/web.mjs site                # prueba de la web en navegador
```


---

<!-- fundido desde docs/arquitectura.md el 13-dic-2026 -->
## Procesos de datos — revisión (N9.81, empezada el 13-dic-2026)

Estado: **primera pasada, solo lo comprobado leyendo el código y la configuración o midiendo.** Lo que no está comprobado va marcado
«por medir». Falta: leer cada fase entera, medir tiempos por fase y llamadas reales por servicio, y decidir con números.
Corrección a lo que dije el 13-dic: «21.839 consultas a MusicBrainz» era el número de **discos candidatos** de la fase `recoger`; las
llamadas reales a la API son menos (la fase cuenta también las que salen de la caché). Cuántas son, por medir.

### 1. Quién lanza qué

| Workflow | Cuándo | Qué hace | Cola |
|---|---|---|---|
| `semanal.yml` «Actualización de datos y web» | cada día 04:47 UTC (reanuda lo que quedó a medias), sábados 05:23 UTC, o a mano con `modo` (incremental · completa), `fases`, `solo`, `fechas` | recoge, enriquece, clasifica y genera la web; sube a la rama `datos` | **grupo `datos`, sin cancelar**: una carga de 5 h bloquea cualquier otra (también la fase `web` de 2 min) |
| `universo.yml` | (por leer) | radar de MusicBrainz/ListenBrainz para medir cobertura | (por leer) |
| `publicar.yml` | al cambiar `site/**` en main, tras fusionar una rama, al acabar la carga | despliega Pages: código de main + datos de `datos` + `scraper.web --previa` | grupo `publicar`, propio |
| `publicar-rama.yml` | tras Pruebas en verde | fusiona la rama a main si la puerta pasa | — |
| `pruebas.yml` | cada envío (menos solo-documentos) | pytest en paralelo y navegador en 3 procesos | — |

Medido: incremental ≈ **9 min** (fases 2,3 min + validación 6 min). Completa ≈ **5 h** (la #96 va por 4 h 58 min en `recoger`).

### 2. Datos y fechas

`data/config.yaml → ventana`: últimos **5 meses**, próximos **6 meses** y los años enteros **2025 y 2026** (`anios_completos`). Los años
anteriores solo salen de las 22 listas de fin de año (`data/listas_anuales.json`). La incremental relee las **3 últimas semanas** de cada
fuente (`dias_relectura_incremental: 21`); lo ya leído hace menos de **30 h** no se vuelve a pedir (`horas_validez_lecturas`); la caché HTTP
vale **20 h** (`cache_horas`); «no está en MusicBrainz» caduca a los **10 días**, «no está en Deezer» a los **7**, la discografía del artista a los **60**.

### 3. Fases (`scraper/pipeline.py → FASES`, en este orden y una detrás de otra)

recoger → enriquecer → criticas (Wikipedia) → busqueda_inversa → clasificar → mapear (etiquetas nuevas con Wikidata y, si hay token, Claude del plan Pro)
→ clasificar_2 → artistas (MusicBrainz + ListenBrainz + Deezer) → informe → portadas → web → referencias → validar → auditoria.

Paralelismo **comprobado en el código**: `recoger` lee fuentes con `hilos_fuentes` y consulta MusicBrainz con `hilos_musicbrainz: 4`;
`enriquecer` usa `hilos_enriquecer` (valor por defecto 1); `radar` 4 hilos; el resto es secuencial. Las fases no se solapan aunque llamen a
servicios distintos.

### 4. Hallazgos comprobados

1. **Capa HTTP** (`scraper/http.py`): `requests` síncrono con un candado por servidor que **duerme mientras lo tiene**: el ritmo máximo por
   servidor es 1/intervalo (MusicBrainz 1,1 s, Bandcamp 4 s, Discogs 2,5 s, Deezer 0,25 s, Wikidata 2 s). Los hilos solo ocultan la latencia.
   Sin peticiones condicionales (ETag/If-Modified-Since), sin HTTP/2, sin reintento con retroceso exponencial salvo 503 de MusicBrainz y 429.
2. **Persistencia = git**: la caché HTTP guarda **un fichero JSON por URL con el texto entero** (127.357 ficheros de los 147.482 de `datos`),
   el historial de `datos` pesa ~1,2 GB y cada checkout o fetch lo paga. Es base de datos hecha con ficheros sueltos en git.
   (Ya se evita bajarlo entero en Pruebas: N9.70.)
3. **Tiempo total = suma de fases**, aunque el límite real es **por servidor**: mientras `recoger` espera a MusicBrainz, Deezer, Discogs o
   Wikidata no se usan. Con las fases de servidores distintos a la vez, el tiempo sería el del servidor más lento, no la suma. Por medir cuánto.
4. **Una sola cola `datos`** para todo: una carga de 5 h impide regenerar la web (2 min) tras un cambio de formato de datos (p. ej. N9.80).
5. **ListenBrainz ya se usa por lotes** (`POST /1/popularity/artist` y `/release-group`, hasta `MAX_ITEMS_PER_GET` por llamada): bien.

6. **La carga completa #96 (5,5 h) no guardó nada** (comprobado en su registro y en la rama `datos`). El proceso se paró solo a los 320 min
   («Parado a los 320 min a propósito: se reanuda en la ejecución diaria») cuando MusicBrainz iba por 20.900 de 21.839 y la fase `recoger`
   no había terminado. GitHub la marcó como **success**. Los datos se suben a git **solo al acabar cada fase** (`git_guardar`), y el estado
   de la ejecución (`data/estado_pipeline.json`) también, así que una parada a mitad de una fase pierde el estado. Solo sobreviven las
   páginas y lecturas (caché de Actions, válidas 20 h y 30 h). La promesa del comentario «se reanuda en la ejecución diaria» no se
   cumple para una parada dentro de una fase: la diaria ve el estado anterior («terminada») y dice «nada que reanudar». Dos defectos de
   diseño: (a) no hay punto de control dentro de una fase larga; (b) el resultado de una parada se marca success.
   El 12-dic a las 15:02 UTC se relanzó la completa (#97) para aprovechar la caché de lecturas; si tarda mucho menos que 5 h, se confirma que la caché sirve.

### 5. Alternativas verificadas que existen (a medir antes de adoptar)

| Qué | Dato comprobado el 13-dic | Para qué serviría |
|---|---|---|
| Volcados JSON de MusicBrainz (`data.metabrainz.org/pub/musicbrainz/data/json-dumps/`, dos veces por semana) | `release-group.tar.xz` ≈ 1 GB, `artist.tar.xz` ≈ 2 GB, `release.tar.xz` ≈ 23 GB | Resolver discos y artistas en local, sin una llamada por disco; la API solo para lo nuevo. Por medir: qué parte de las llamadas actuales se evita y cuánto cuesta bajar y filtrar 1–3 GB en Actions |
| Volcados completos (`fullexport`, `LATEST` = 20261210) | tablas en `mbdump-*.tar.bz2` (alguna de 16 GB) | Base local completa; probablemente excesiva |
| ListenBrainz `POST /1/popularity/*` por lotes | existe para artista, recording, release y release-group | ya adoptado en parte |
| Discogs volcados mensuales | el índice S3 respondió 403 desde aquí; **no verificado** | por comprobar con otra ruta |

### 5 bis. Tiempos medidos de una carga completa real (run #89 del 8-dic, 2 h 42 min de fases + 6 min de validación)

Sacados del registro de GitHub Actions (marcas de hora de cada fase). La #96 de hoy tarda ~5 h porque hay más candidatos (21.839 frente a 7.014).

| Fase | Duración | Qué ocupa ese tiempo (medido en el registro) |
|---|---|---|
| recoger · leer fuentes | **63 min** (13:01 → 14:04) | ~30 fuentes; las grandes: Wikipedia 3.564 items, Loudwire 2.096, scm_radar 716; **15.044 peticiones HTTP** |
| recoger · emparejar con MusicBrainz | 14 min | 7.014 candidatos, solo **502 llamadas reales** (el resto, caché); a 1,1 s cada una son ~9 min |
| recoger · «menciones emparejadas» | **15 min** | 4.824 menciones, 1.561 emparejadas: **no hay llamadas en ese rato**, es cálculo (por qué tarda 15 min: por medir, candidato a O(n²) en comparar nombres) |
| enriquecer | **45 min** | 17.908 discos revisados con muy pocas llamadas: Deezer 745, **TheAudioDB 1.205 (a 2,2 s = 44 min)**, Discogs 133, Tidal 84, Wikidata 4. Un solo hilo (`hilos_enriquecer` = 1): las esperas de cada servidor se suman |
| criticas | 41 s | 1.943 discos con artículo en Wikipedia |
| clasificar / clasificar_2 | 17 s / 16 s | |
| mapear | 4,6 min | «LLM: sin clave configurada; se usa solo Wikidata» (en esa carga) |
| artistas | 12 min | 8.118 artistas con identificador |
| informe | 4 s | |
| portadas | 6 min | |
| web, referencias, validar, auditoria | 15 s, 16 s, 23 s, 5 s | |
| Validación (navegador + comprobaciones) | 5,8 min | paso aparte |

Lectura: **ninguna fase está limitada por el ancho de banda**; el tiempo son esperas obligadas entre peticiones (por servidor) y cálculo en un solo hilo.
Con servidores distintos a la vez, enriquecer pasaría de ~45 min a lo que tarde el servidor más lento (TheAudioDB, ~44 min) y **solo ahí hay
que atacar**: ¿hace falta TheAudioDB en 1.205 discos, o se pide solo a los que no tienen otro dato? Eso es una decisión de negocio, no de velocidad.

### 6. Lo que falta por revisar (por hacer, en este orden)

1. Medir por fase: tiempo, nº de llamadas por servicio y cuántas salen de caché (registro de la próxima carga; hoy la fase imprime «consultas» sin separar caché).
2. Leer cada fase entera: `recoger` (lectores, `_fusionar`, reglas), `enriquecer`, `criticas_wikipedia`, `busqueda_inversa`, `clasificar`, `mapear`, `artistas`, `informe`, `portadas`, `web`, `referencias`, `validar`, `auditoria`, `universo`, `radar`.
3. Casos límite y de error de cada una: sin red, 429/503, captcha (parar y avisar, regla del usuario), respuesta vacía, fuente que cambia de formato, datos duplicados, fecha futura, disco sin artista, cortes a mitad (reanudación).
4. Alternativas de **persistencia** (SQLite/Parquet con DuckDB, caché comprimida, activos de release en vez de git) y de **concurrencia** (asyncio/httpx con un cubo de fichas por servidor y fases solapadas).
5. Alternativas de **clasificación** sin llamar a un modelo de pago: ya medidas NLI y sentimiento (N0.21/N0.23, no adoptadas); por revisar embeddings locales y reglas.
6. Separar la **cola de la fase web** de la carga (grupo de concurrencia propio) y cómo evitar dos escritores en la rama `datos`.
7. Decidir y proponer: cada mejora con su medida, riesgo y orden; una tarea por mejora.


### 7. Qué se espera hoy de una arquitectura de datos como esta (mensaje 281) — EN CURSO

Estado honesto: **todavía no está hecho**. Hasta ahora se revisó lo que existe (secciones 1–6), no se partió de lo que debería tener.
Lista de criterios que se usarán para puntuar cada fase (cada criterio, con lo que hay y lo que falta, se rellena y verifica con código y medidas; nada se da por hecho sin comprobarlo):

1. Idempotencia y reanudación dentro de cada fase (puntos de control; una parada no pierde trabajo). Visto: **falla** (hallazgo 6).
2. Estado de la ejecución visible y fiable (éxito real vs. parada parcial, que no salga «success»). Visto: **falla**.
3. Observabilidad: llamadas reales vs. caché por servicio, tiempos por fase y por servicio, errores, alertas. Parcial (tiempos por fase sí; llamadas por servicio no).
4. Límites y cortesía con cada servicio (intervalos, 429/503, robots.txt, captcha → parar y avisar). Hay intervalos por servicio; falta comprobar cada servicio contra sus condiciones actuales.
5. Rendimiento: concurrencia por servicio (hoy casi todo en un solo hilo), carga masiva (volcados) en vez de llamada a llamada, caché condicional (ETag).
6. Calidad de datos: validación de esquema en cada salida, detección de cambios de formato de una fuente, duplicados, cobertura por fuente.
7. Linaje y procedencia: de qué fuente y fecha sale cada dato (hay parte; falta comprobarlo campo a campo).
8. Evolución del esquema y reproceso: cambiar una regla no debe obligar a volver a descargar todo (separar «descargar bruto» de «interpretar»). Hoy la caché de páginas y lecturas ayuda, pero la interpretación y la descarga van juntas en `recoger`.
9. Planificación y concurrencia entre ejecuciones (grupos de concurrencia, dos escritores sobre `datos`, cancelaciones).
10. Persistencia y almacenamiento: git con JSON (histórico ~1,2 GB) frente a alternativas (SQLite/Parquet, artefactos, releases).
11. Seguridad y secretos (solo secretos del repositorio, mínimos permisos del token).
12. Coste: sin APIs de pago; minutos de Actions; límites del plan.
13. Pruebas y entornos: datos de ejemplo reproducibles, pruebas por fase sin red, simulacro de fallos (429, 503, corte).
14. Operación: qué hace una persona cuando algo falla, cuánto tarda recuperarse, documentación mínima.
15. Configurabilidad: todo en `data/*.yaml` y sin datos en el código (comprobar con búsqueda automática).

Siguiente: puntuar cada criterio por fase con evidencia, y de cada fallo sacar una tarea con su comprobación.


### 8. De dónde salen los 21.839 candidatos y por qué MusicBrainz tardó 250 min (medido el 13-dic con el registro de #96 y los datos de `datos`)

- **Entradas:** 72 fuentes leídas, 77.563 items. Tres fuentes dan 52.162: `yearendlists` 32.797, `radar_deezer` 11.001, `radar_musicbrainz` 8.364. Agrupados por (artista, título) y tras quitar menciones/EP/reediciones quedan **21.839 candidatos**; 1.908 se descartan por la fuente; 7.091 son menciones.
- **No es un error:** la ventana abarca desde el 1-ene-2025 hasta el 2027 (`anios_completos: [2025, 2026]` + 5 meses atrás + 6 adelante), unos 700–1.100 discos al mes. El resultado final de la carga #89 fue 17.908 candidatos tras reglas y 13.013 discos en la web.
- **Por qué tarda:** cada candidato sin respuesta guardada cuesta 1–3 llamadas a MusicBrainz (búsqueda, búsqueda por apellido, detalle) con ≥1,1 s entre llamadas. La caché de `musicbrainz.json` tiene 22.268 búsquedas de disco, de las cuales **7.027 (32 %) son «no encontrado»** y se vuelven a buscar a los 10 días (`dias_reintento_musicbrainz`). Todas se grabaron en dos días (5 y 13 días de edad), así que **caducan juntas**: 2.097 estaban caducadas en #96 y otras 3.190 caducan a la vez en pocos días. Es una oleada, no un ritmo constante. Con 8.409 llamadas a ~1,8 s cada una salen los ~250 min observados.
- **Corrección a lo dicho antes:** la cifra «7.014 candidatos, 502 llamadas reales» de #89 no es comparable con estas (otro momento de la caché); no la uso.
- **Hipótesis pendiente de medir:** qué parte de los no encontrados son discos que de verdad no están en MusicBrainz (novedades de Deezer sin alta) y cuáles son fallos de emparejado (nombre del artista distinto). Se mide cruzando contra el volcado de MusicBrainz.
- **Propuesta (tareas en N9.81):** (1) emparejar con el **volcado JSON de `release-group` de MusicBrainz** (~1 GB, se actualiza dos veces por semana) en local, sin llamadas ni límite de 1 s, y llamar a la API solo para lo que falte; (2) reintentos de «no encontrado» escalonados por disco, no todos a la vez; (3) guardar la caché de MusicBrainz cada N discos para que una parada no pierda trabajo.

---

<!-- fundido desde docs/arquitectura.md el 13-dic-2026 -->
## Auditoría de la carga de datos, fase por fase (8-dic-2026)

Escrita leyendo el código (`scraper/`), `data/config.yaml`, `data/fuentes.yaml` y el resultado real de la última carga completa
(7-8 dic: 13 fases «hecha», 10.185 discos). Lo que no se ha podido medir se dice como «sin medir».

### 1. Las 13 fases (`scraper/pipeline.py`, reanudable; tiempos de la última ejecución)

| # | Fase | Qué hace | Servicios y herramientas | Tiempo | Cómo se comprueba | Huecos conocidos |
|---|---|---|---|---:|---|---|
| 1 | recoger | Lee 78 fuentes (reseñas, calendarios, noticias, sellos, listas anuales), junta duplicados, identifica el disco en MusicBrainz | requests + lxml/BeautifulSoup con lectores genéricos configurados en `data/fuentes.yaml`; MusicBrainz (1 consulta/s); respeta `robots.txt` | 35 min (reanudada) | `validar`: estado por fuente, repetidos, fechas | 4 fuentes con problema: Glide (vacía), Heavy Harmonies ×2 (robots.txt lo prohíbe), Paste (bloqueada). Americana UK y Louder Than War con bloqueos puntuales |
| 2 | enriquecer | Etiquetas extra, portada y enlaces de los discos sin subgénero | Wikidata, Discogs, Last.fm (si hay clave), Deezer, iTunes (**apagado por tu regla**), Bandcamp (solo páginas ya conocidas, 1/4 s) | 22 min | cobertura de campos | Last.fm y Discogs dependen de secretos opcionales; no se ha medido cuánto aportan |
| 3 | criticas | Tabla «Album ratings» de Wikipedia de discos conocidos | Wikipedia (API) | 30 min | `acuerdo_wikipedia` 98,3 % | Solo discos con artículo propio |
| 4 | clasificar | Etiquetas → subgéneros de la taxonomía cerrada (alias) | `data/taxonomia.yaml`, `data/mapeo_etiquetas.csv` | 9 s | `tests/test_clasificar.py` (16), revisión manual guardada en `data/revision_clasificacion.csv` | Faltan casos borde (N0.18) |
| 5 | mapear | Etiquetas nuevas → Wikidata y, con token, Claude (plan Pro, una vez por etiqueta) | Wikidata; Claude vía Action | 19 min | validación de la respuesta contra la taxonomía | **Sin `CLAUDE_CODE_OAUTH_TOKEN` el paso de Claude se omite**: 2.630 etiquetas pendientes, ~1.824 discos «Sin subgénero» |
| 6 | clasificar_2 | Repite la clasificación con lo mapeado | — | 9 s | idem | — |
| 7 | artistas | País/ciudad y discografía del artista; fama | MusicBrainz, ListenBrainz | 28 min | cobertura de campos | Ficha de artista aún sin miembros ni estilos (N4.12) |
| 8 | informe | `docs/informe.md` | — | 2 s | — | — |
| 9 | portadas | Copia a la web las portadas de Cover Art Archive | Cover Art Archive (1 por 1,2 s) | 11 min | prueba X22 + comprobación de portadas | **Error corregido hoy (N0.15)**: no se guardaban las nuevas. 474 discos sin portada (428 sin id de MusicBrainz) |
| 10 | web | Genera los JSON, RSS, calendarios y páginas de disco | — | 8 s | prueba en navegador (Playwright, axe, Lighthouse) | — |
| 11 | referencias | ¿Perdemos discos? Compara con Metacritic | Metacritic (lista) | 3 s | `famosos_presentes` 96,8 % | Una sola referencia independiente |
| 12 | validar | Comprueba todos los requisitos | — | 7 s | 220 de 233 en verde | 8 sin comprobar, 4 avisos |
| 13 | auditoria | Cruza cada petición tuya con su prueba | — | 0 s | `peticiones_registradas` | — |

### 2. Servicios externos que se usan

| Servicio | Para qué | Límite que se respeta | Estado |
|---|---|---|---|
| MusicBrainz | Identificar discos, radar por fechas, artistas | 1 consulta/s; pausa en 503 | Activo (hoy dio un 503 y se paró) |
| Cover Art Archive | Portadas pequeñas | 1 por 1,2 s | Activo |
| Wikidata / Wikipedia | Géneros, críticas, listas | 1 por 2 s | Activo |
| Deezer | Enlaces, tipo, canciones, portada | 4/s (límite publicado 50 por 5 s) | Activo |
| ListenBrainz | Popularidad de discos y artistas | lotes de 100, pausa 1,5 s | Activo |
| Discogs, Last.fm | Estilos y etiquetas | 25/min; 1/s | Activos con secreto opcional |
| Bandcamp | Etiquetas de páginas conocidas | 1 por 4 s | Búsqueda prohibida por su `robots.txt`; se usa solo con enlaces ya conocidos |
| iTunes | Portadas y enlaces de Apple | 20/min | **Apagado** (403 dos veces el 28-nov) |
| Metacritic | Referencia de novedades | — | Solo la lista |
| AOTY, AllMusic, RYM | — | — | Desafío anti-bots de Cloudflare (403, «Just a moment»), no `robots.txt` (N9.106-A7): no se usan ni se intenta saltarlo |
| Claude (plan Pro) | Clasificar etiquetas raras | una vez por etiqueta | **Sin token en la Action** |

Software: Python 3.12 (requests, BeautifulSoup, lxml, PyYAML, python-dateutil), pytest, Node + Playwright + axe + Lighthouse, GitHub Actions y Pages. La web es JavaScript sin framework (PWA).

### 3. Estado del arte

- `docs/arquitectura.md` (27-nov): comparación de funciones con Metacritic, AOTY, RYM y AllMusic y decisiones por capa (almacenamiento, ejecución, lectura, identificación, clasificación, web, búsqueda, imágenes, accesibilidad, rendimiento, pruebas, IA).
- `docs/estado-del-arte/` (28-nov): capturas de Metacritic, New Music Tracker, AnyDecentMusic, ListenBrainz, Pitchfork, Bandcamp Daily y Musicboard.
- **Sin hacer**: AOTY, RYM y AllMusic solo se conocen por documentación (desafío de Cloudflare, no `robots.txt`); no hay estudio de usabilidad y UX (N9, semana que viene); no hay búsqueda sistemática de fuentes de reseñas por género, agregadores y APIs.

### 4. Huecos que esta auditoría encuentra (cada uno es una tarea)

1. Sin token de Claude: etiquetas sin clasificar (N0.10).
2. Descubrimiento de discos por etiqueta: MusicBrainz tiene 172 álbumes de 2025 etiquetados «synthwave» y la web 80 (N0.16).
3. Enlaces directos de Tidal solo en el 37 % de los discos (Spotify 42 %): al no haber enlace directo, Tidal abre el navegador (N0.17).
4. Fuentes de reseñas en blues, folk, indie y punk: una o dos por género (N0.19).
5. Faltan pruebas de casos borde de clasificación (N0.18).
6. No se mide la precisión de cada fase con una muestra revisada; solo el acuerdo con Wikipedia (98,3 %) y la presencia de discos famosos (96,8 %) (N0.19).

### 5. Qué significa «hecha» y qué está medido (corrección del 8-dic)

«Hecha» solo dice que la fase terminó sin error; **no** dice que sus resultados sean correctos ni que sea la mejor opción. Lo medido hoy:

| Fase | Medida real | Muestra | Alternativa evaluada |
|---|---|---|---|
| clasificar | `data/revision_clasificacion.csv`: 60 discos revisados a mano (muestra pequeña) | 60 de 10.185 | Solo reglas / LLM libre / híbrido (decisión del 27-nov, sin comparar con datos) |
| mapear (nuevo) | Regla de palabras: 88 % de acierto y 56 % de respuestas frente a las 3.021 respuestas de Claude | 635 etiquetas con subgénero | Claude (el usuario no quiere ponerlo), Wikidata (sigue), regla de palabras (nueva) |
| criticas | Acuerdo con Wikipedia 98,3 % | 537 discos | — |
| referencias | Discos conocidos presentes 96,8 % | 501 discos | Solo Metacritic |
| recoger | Duplicados 0; resto sin medir (precisión de fechas, discos que faltan por género) | — | No se comparó con otras fuentes por género (N0.19) |
| enriquecer, artistas, portadas, web | Sin medir | — | — |

Pendiente (N0.19): para cada fase, una medida con muestra revisada y la comparación con al menos otra opción.

### 6. Por qué está diseñado así y qué falta (preguntas del 8-dic)

**Cómo se definieron las fases.** Las definió Claude en las primeras sesiones (27-nov) como un ETL simple, no copiando una app profesional:
extraer (`recoger`) → transformar (`enriquecer`, `criticas`, `clasificar`, `mapear`, `artistas`) → servir (`web`) → comprobar (`validar`). Equivale a las
capas «bronce / plata / oro» de los almacenes de datos (crudo → limpio → servido). No se comparó con Beets, Lidarr, MusicBrainz Picard, ListenBrainz ni con
herramientas de orquestación (Airflow, Dagster, Prefect).

| Pregunta | Respuesta real |
|---|---|
| Frameworks de Python | requests, BeautifulSoup, lxml, PyYAML, python-dateutil, pytest. `anthropic` está en `requirements.txt` pero no se usa. **No** hay Scrapy, pandas, base de datos, validación de esquemas (pydantic, pandera, Great Expectations), librerías de deduplicación (rapidfuzz, dedupe) ni cliente de MusicBrainz (musicbrainzngs). La similitud de títulos usa `difflib`. |
| Proyectos de GitHub | Ninguno como dependencia. Solo ideas: `Thrasher2020/home-assistant-upcoming-music-releases` (radar de MusicBrainz por fechas), `ydniM/Music-Releases-Feed` (Deezer), `AlbumOfTheYearAPI` (referencia de funciones) y la técnica «git scraping». |
| Persistencia | Ficheros JSON y CSV en git (rama `datos`) y cachés en la caché de GitHub Actions. Sin base de datos: sin transacciones ni consultas, ficheros grandes, conflictos al fusionar. |
| Tolerancia a fallos | Fases reanudables (`data/estado_pipeline.json`, caduca a los 3 días), escritura atómica del CSV, 5 reintentos ante 503, parada ante captcha/bloqueo, estado por fuente, guardado de cachés con `if: always()`, parada propia a los 320 min. **Sin** cola de reintentos por registro ni alertas más allá del aviso en la PR. El 8-dic apareció un fallo que ninguna comprobación vio: 148 portadas bajadas y no guardadas (N0.15). |
| Modelos | Ningún modelo entrenado. Reglas + alias de la taxonomía + Wikidata + similitud de texto; Claude (plan Pro) para etiquetas raras, hoy apagado; regla de palabras sin IA desde el 8-dic. |

**Cuántos discos salen en el mundo en un día.** Hasta hoy no se medía. La fuente abierta más completa es MusicBrainz; ListenBrainz publica su lista diaria
«fresh releases» (gratis, sin clave). Medida del 8-dic, semana 20–27 nov 2026: **3.409 lanzamientos, 1.318 álbumes**. De esos álbumes solo 82 llevan alguna
etiqueta de género; 40 con etiqueta de nuestros géneros; **2 de esos 40 estaban en nuestra web** y los otros ejemplos revisados (Bad Bangs, Krake, Lizzord,
Rich'Art…) «no se habían visto nunca». Cautelas: la mayoría de los álbumes nuevos aún no tienen etiquetas en MusicBrainz, y esa semana incluye muchos
discos sin fecha exacta. Aun así confirma que el sistema parte de las fuentes que leemos (reseñas, calendarios) y no del universo completo: para los
discos poco conocidos la cobertura es baja.

**De ahí, cuáles nos aplican** (género, idioma inglés, tipo álbum/directo), **la información normal, las críticas y la información especialista**: hoy cada paso
depende de que alguna fuente nombre el disco. No hay que rehacer la app: es **una implementación más de la fase `recoger`** (la lista diaria de ListenBrainz, junto a las fuentes actuales) y una comprobación de cobertura. Se filtra con etiquetas del disco y del artista
(1 consulta/s: ~1.300 álbumes/semana = 22 min), y enriquecer solo los que aplican (N0.20).

### 7. Medidas de N0.19 (8-dic, primera pasada: recoger/enriquecer/clasificar)

- **Descartados por «fuente mixta y ningún subgénero»: 5.074** de 11.700. **4.073 no tenían ninguna etiqueta** (3.058 vienen de `radar_deezer`).
- Muestra revisada a mano de 45 de esos descartados: unos 8 eran de nuestros géneros (p. ej. Jeff Tweedy, Corey Harris, Autograph, Fleetwood Mac en directo, R.E.M.) → **cerca del 15-20 % de los sin etiquetas son pérdidas reales** (cientos de discos). Muestra pequeña: es una estimación, no una cifra firme.
- Enriquecimiento: de **8.059 discos sin subgénero solo 279 (3,5 %) se resolvieron** con etiquetas extra. Causas medidas: Discogs responde 401 (sin `DISCOGS_TOKEN` válido), Last.fm sin clave, Wikidata solo para 160 artistas, iTunes apagado.
- **Hallazgo:** Deezer ya se consultaba para cada disco pero se ignoraban sus géneros. En una muestra de 40 sin etiquetas, 39 tenían género en Deezer; con la regla actual 5 de 40 obtienen subgénero (indie-rock, folk…) y los de «Country»/«Blues» suman familia (3 de 4 «Country» acertados; «Maoli» fue un falso positivo). Pop, Electro y Dance siguen fuera, como debe ser. «Metal» y «Rock» solos no bastan (la taxonomía exige subgénero): siguen fuera, a propósito.
- **Cambio hecho:** `scraper/enriquecer.py` guarda los géneros de Deezer como etiquetas con origen `deezer` (peso 2); prueba `tests/test_deezer_generos.py`. Efecto real: se mide en la próxima carga (`etiquetas_extra.con_subgenero_tras_extra` en `data/estado_fuentes.json`, hoy 279).
- **Pendiente:** Discogs (token), probar MusicBrainz por artista para los 3.058 de `radar_deezer` sin MBID, y repetir la muestra de 45 tras la carga.

#### Fuentes de reseñas buscadas el 8-dic (N0.19, paso 4)
| Fuente | Resultado |
|---|---|
| Folk and Tumble (folk/americana/blues) | **Añadida** (`folkandtumble`): RSS limpio, robots lo permite; pocas reseñas al mes |
| American Blues Scene | Descartada: mezcla conciertos y reseñas sin patrón fiable |
| Folk Radio UK | Ya cubierta (`klof`, redirige a klofmag.com) |
| Under the Radar | Cloudflare («Just a moment», 403): no se intenta saltar |
| Brooklyn Vegan | Feed existe, pero es noticias y conciertos: sin probar para reseñas |
| Punknews | Sin feed confirmado: pendiente |
| Sputnikmusic (géneros), Metacritic por género, AOTY por género | Metacritic ya se usa como referencia; AOTY bloquea; Sputnik pendiente de probar |

#### Muestra de clasificación ampliada (8-dic, N0.19 paso K3)
Se revisaron 24 discos más (de 40 al azar; los 16 restantes no pude juzgarlos con seguridad y se dejaron fuera): **16 correctos, 5 parciales o incorrectos, 3 sin subgénero**. Errores típicos: deathcore leído como «metalcore», electrónica como «experimental-rock», álbumes de versiones country sin la familia country, y country/blues rock sin subgénero. Ya están en `data/revision_clasificacion.csv` (84 filas) y los correctos se comprueban cada semana. Objetivo siguiente: 300 filas.

### 8. Carga completa del 8-dic (04:54–08:28 UTC, 13 fases hechas): lo medido
- **Discos:** 10.185 → **10.638** (+453).
- **Synthwave:** 166 → **492** (2025: 80 → 318, MusicBrainz tiene 172 álbumes con esa etiqueta; 2026: 174). N0.16 cerrada con esta cifra.
- **Etiquetas pendientes:** 2.630 → 1.907.
- **Sin subgénero:** 1.823 (igual: esta carga corrió con el código anterior a Deezer-géneros, TheAudioDB y el rescate de Deezer; falta medirlo en la siguiente).
- **Discogs:** sigue 401 (el secreto se creó después de arrancar esta carga).
- **Validación:** el único fallo es `resenas_por_mes` (synthdark 2025-01: 7 %, 6 de 84 discos con reseña): los discos nuevos de synthwave casi no tienen reseñas en nuestras fuentes. Se anota como excepción temporal (config) y hace falta buscar fuentes de reseñas de synthwave (N0.19).

#### Fuentes de reseñas de synthwave probadas (8-dic, N0.19)
| Fuente | Resultado |
|---|---|
| NewRetroWave (reseñas de álbumes) | Descartada: robots lo permite y el RSS se lee, pero la última reseña es de nov-2024; no aporta nada de 2025-2026 |
| Vehlinggo / Synthwave.net | Descartada: titulares de noticias sin patrón «artista – título» fiable |
| Nightride.fm (blog) | Sin RSS (devuelve la web) |
| AOTY «New Synthwave Albums» | Bloquea (regla del proyecto: no se intenta saltar) |
Quedan Sideline y ReGen (ya en uso) para la familia synthdark; el hueco de reseñas de synthwave sigue abierto (excepción `synthdark 2025-01`).

### 9. Universo de MusicBrainz medido (8-dic-2026, N0.20 / R3)

Volcado completo de MusicBrainz (CC0, `universo.yml`, tercer intento): **7.737 álbumes de 2025 en adelante con alguna etiqueta que cae en nuestros géneros**. Comparados por `mbid` con `data/discos.json` (11.745 discos):

| Tramo | Álbumes en MusicBrainz | Ya en la web | Cobertura |
|---|---|---|---|
| Todo 2025-2026 | 7.737 | 2.209 | **29 %** |
| 2026-03 a 2026-10 (meses completos) | 158–230 por mes | 46–96 por mes | 25–42 % |
| 2026-11 | 110 | 39 | 35 % |

Lectura honesta: el umbral del 80 % de N0.20 **no se cumple y no se puede cumplir con esta definición**. El universo incluye muchos álbumes de autoedición con una sola etiqueta puesta por un usuario, que ninguna reseña ni calendario recoge. Antes de poner la comprobación automática hay que decidir qué subconjunto cuenta (p. ej. con ≥ 2 etiquetas o con reseña/Deezer/Bandcamp). Hoy la cifra queda medida y apuntada, no cerrada.

### 10. Más fuentes de reseñas probadas y muestra de clasificación ampliada (11-dic-2026, N0.19)

**Fuentes descartadas por sus condiciones de uso** (se respeta `robots.txt`, regla del proyecto):

| Fuente | Resultado |
|---|---|
| Punknews | Su `robots.txt` prohíbe una lista larga de agentes de IA (incluido `anthropic-ai`). No se usa. |
| Sputnikmusic | `Content-Signal: ai-train=no, use=reference` y `ClaudeBot` bloqueado. No se usa por prudencia. |
| Dying Scene | Ya está en uso. |

**Muestra de clasificación revisada: de 84 a 108 discos** (24 nuevos, elegidos al azar entre los de fuente editorial y repartidos por familias). La comprobación `muestra_de_referencia` baja de ≥ 85 % a **84,9 %** (79 de 93 con respuesta esperada). Es una bajada honesta: la muestra nueva destapó dos defectos que la anterior no tenía.

1. **Pop y K-pop dentro de nuestras familias** (Stray Kids, Ninajirachi, Reneé Rapp, Erykah Badu): una etiqueta como «electropop» o «synth-pop» los lleva a synthdark o a blues aunque sus etiquetas dicen k-pop, edm o r&b.
2. **Nombres de grupos parecidos usados como etiqueta** (Season Of Melancholy con «AFI» y «Dead or Alive») añaden subgéneros que no son del disco.

Tarea nueva: N0.26.

---

<!-- fundido desde docs/arquitectura.md el 13-dic-2026 -->
## Alternativas gratuitas por fase (8-dic-2026)

Pregunta del usuario: ¿por qué no se usan modelos de IA ya entrenados, librerías de Python, proyectos de GitHub, APIs y webs gratuitas, en cada fase?
Respuesta honesta: **no se evaluaron de forma sistemática**; las fases se montaron con lo mínimo (requests + reglas). Esto es la primera evaluación.
«Comprobado» = lo he abierto o descargado hoy desde este entorno. «Sin probar» = lo sé de documentación, no lo he ejecutado aquí.

### Wikipedia: ¿tiene los discos publicados por mes y año, a nivel mundial y completos?
No completos. Hay una página «List of AAAA albums» por año (a veces dos mitades), ordenada por mes, pero **solo incluye discos con artículo propio**:
en nuestros datos son **1.062 discos de 2025 y 791 de 2026** (≈ 80–130 por mes). Entre los 3.409 lanzamientos de una sola semana de noviembre de 2026
(1.318 álbumes) hay más de lo que Wikipedia lista en un mes. Sirve para los conocidos (referencia de «famosos», críticas), no para el universo.

### El universo completo y abierto
| Fuente | Qué da | Estado |
|---|---|---|
| **MusicBrainz, volcado completo** (`data.musicbrainz.org/pub/musicbrainz/data/fullexport/`, semanal, datos centrales CC0) | Todos los discos (release-groups) con fecha, tipo, artistas, etiquetas, país, idioma de los lanzamientos, enlaces. **Sin límite de 1 consulta/s** | Comprobado: accesible (último: 20261205; el fichero «derived» pesa 535 MB) |
| **ListenBrainz «fresh releases»** | Lanzamientos por día con etiquetas; ya usada (N0.20) | Comprobado, en uso |
| **Discogs, volcados mensuales** (`data.discogs.com`, CC0) | Todos los lanzamientos con género y **estilo** (≈ 500 estilos, el vocabulario más parecido a nuestra taxonomía) | Comprobado: el sitio responde; descarga sin probar |
| Wikidata (volcado o consultas SPARQL) | Géneros del artista y del disco | En uso por API |

### Por fase: lo que hay hoy y lo que existe
| Fase | Hoy | Alternativas gratuitas | Lo que aportarían | Estado |
|---|---|---|---|---|
| recoger (universo) | 78 fuentes + radar por artistas + etiquetas | Volcado de MusicBrainz; Discogs; ListenBrainz | Cobertura del 100 % del universo en vez de lo que nombran las fuentes | N0.20 empezada; volcado = N0.21 |
| recoger (extraer texto de páginas) | HTML a texto + patrones propios | `trafilatura`, `extruct` (JSON-LD/microdatos), Scrapy (cortesía y reintentos) | Menos patrones frágiles por fuente | Sin probar |
| recoger / enriquecer (identidad y duplicados) | `difflib` + normalización | `rapidfuzz` (rápida, mejores métricas), `recordlinkage`/`dedupe` | Menos duplicados y menos discos perdidos por títulos casi iguales | `rapidfuzz` instalable (comprobado) |
| idioma «solo discos en inglés» | Reglas | Idioma del lanzamiento en MusicBrainz; `fastText lid.176`, `lingua-py` | Filtro más exacto | Sin probar |
| clasificar / mapear (etiquetas → subgéneros) | Alias + Wikidata + regla de palabras (88 % de acierto, 56 % de respuestas) | **Embeddings** `sentence-transformers/all-MiniLM-L6-v2` (CPU, gratis; HuggingFace responde); lista oficial de géneros de MusicBrainz; estilos de Discogs; Last.fm `tag.getSimilar` | Entender variantes y jerga sin Claude | Modelo accesible (comprobado); sin medir |
| clasificar (por el sonido) | — | **Essentia** con modelos preentrenados «Discogs-EffNet» (≈ 400 estilos) sobre un fragmento de audio; los previews de Deezer son gratuitos | Género real aunque no haya etiquetas | Sin probar; hay que revisar las condiciones de Deezer |
| críticas | Wikipedia «Album ratings», AnyDecentMusic, 29 webs | Metacritic (solo lista), OpenCritic no es de música; AOTY/RYM/AllMusic bloquean | Poco más gratis | Estudio hecho el 27-nov |
| artistas / fama | MusicBrainz, ListenBrainz, Deezer | Last.fm (clave gratuita), Wikidata | Más señales de popularidad | En uso parcial |
| portadas | Cover Art Archive, Deezer | Odesli/Discogs (con token gratuito) | Menos discos sin portada | Sin probar |
| enlaces (Tidal) | MusicBrainz + búsqueda | Odesli (song.link, gratis con límite) | Enlace directo a la app | N0.17 |
| persistencia | JSON/CSV en git | SQLite/DuckDB + Parquet (gratis, sin servidor) | Consultas, integridad, ficheros más pequeños | Sin probar |
| orquestación y fallos | Orquestador propio | Prefect/Dagster (gratis), tenacity (reintentos) | Reintentos por registro y alertas | Sin probar |
| validación de datos | Comprobaciones propias | `pydantic`, `pandera`, Great Expectations | Esquemas que fallan solos | Sin probar |

### Cómo se decide (sin opiniones): medir contra una referencia
1. Clasificación de etiquetas: las 3.021 respuestas de Claude y las 60 revisadas a mano (`data/revision_clasificacion.csv`) como referencia; la alternativa entra si iguala o mejora el 88 % / 56 % de la regla de palabras.
2. Cobertura: la semana de referencia de ListenBrainz (hoy 2 de 40) y MusicBrainz por etiqueta (hoy 5 de 100 en synthwave).
3. Identidad/duplicados: pares conocidos de duplicados y de «mismo disco, título distinto».

### Resultados medidos (8-dic) — N0.21
Prueba con las 479 etiquetas que ya tienen subgénero válido (regla, Wikidata o Claude), 80 % para aprender y 20 % (95) para comprobar:

| Alternativa | Responde | Precisión | Comparada con |
|---|---:|---:|---|
| Regla de palabras (ya en uso) | 56 % | 88 % | — |
| rapidfuzz (parecido de texto ≥ 88) | 27 % (26/95) | 77 % | peor que la regla |
| Embeddings MiniLM, vecino más cercano, umbral 0,8 | 31 % (29/95) | 65 % | peor |
| Embeddings MiniLM, umbral 0,9 | 7 % | 86 % | responde casi nada |
| Embeddings MiniLM, sin umbral | 100 % | 48 % | inservible |

**Decisión: no se adoptan** para clasificar etiquetas; la regla de palabras + Wikidata + los géneros de Deezer rinden más. Sin medir todavía: volcado de MusicBrainz (para cobertura de discos por mes, requiere workflow aparte).

### Resultados medidos (12-dic) — N0.21 y N0.23

Todo con modelos gratuitos y de código abierto, ejecutados en la sesión (CPU) y sin gastar nada.

#### Sentimiento de la reseña frente a su nota real (N0.23 c)
Modelo DistilBERT-SST2 (ONNX cuantizado, Xenova/distilbert-base-uncased-finetuned-sst-2-english) sobre el titular o extracto de
2.985 reseñas con nota (convertida a escala de 10):

| Medida | Resultado |
|---|---|
| Correlación (Spearman) entre probabilidad positiva y nota | 0,23 |
| AUC notas ≥ 8 frente a ≤ 6 | 0,70 |
| Acierto positiva/no (nota ≥ 7) | 72,6 % (decir siempre «positiva» acierta el 79,4 %) |
| Probabilidad media por nota | 3→0,41 · 5→0,47 · 7→0,75 · 9→0,82 |

**Decisión: no se adopta.** Sube con la nota pero débilmente, y es peor que no hacer nada en acierto. Los titulares y extractos casi
nunca dicen la valoración; ponerle nota a una reseña sin nota con esto sería inventar un dato.

#### NLI (inferencia de lenguaje) frente a las etiquetas ya clasificadas (N0.23 d)
Modelo DeBERTa-v3-xsmall NLI (ONNX cuantizado, Xenova/nli-deberta-v3-xsmall): para cada etiqueta, «This music is <subgénero>.» con cada
uno de los subgéneros de la taxonomía; 479 etiquetas con subgénero válido, como referencia las ya clasificadas:

| Umbral de seguridad | Responde | Precisión |
|---|---:|---:|
| ninguno | 100 % | 33 % |
| 0,5 | 61 % | 47 % |
| 0,7 | 46 % | 50 % |
| 0,9 | 11 % | 57 % |
| *Regla de palabras (en uso)* | *56 %* | *88 %* |

**Decisión: no se adopta.** Con cualquier umbral la precisión es muy inferior a la de la regla de palabras.

#### Audio: Essentia + Discogs-EffNet (N0.23 b)
Modelo «Genre Discogs400» (400 estilos de Discogs) sobre 30 s de la segunda canción de cada disco (previa de Deezer), con 99 discos de la
muestra de referencia con Deezer; los estilos se pasan a nuestros subgéneros con los alias de la taxonomía:

| Medida | Resultado |
|---|---|
| Algún estilo del top-5 coincide con un subgénero esperado | 62 de 99 (63 %) |
| Solo el estilo principal | responde 87 % · acierta 35 % |
| Estilo principal con seguridad ≥ 0,3 | responde 41 % · acierta 56 % |
| Estilo principal con seguridad ≥ 0,4 | responde 29 % · acierta 59 % |
| *Regla de palabras (en uso)* | *56 % · 88 %* |

Coste: 1,5 s por disco y ≈ 600 MB de instalación (TensorFlow). **Decisión: no se adopta.** Licencia de los modelos CC BY-NC-SA 4.0
(solo uso no comercial). Reconocidos con una mezcla de familias (Kreator → heavy/death metal, no thrash; Ruthie Foster → pop rock), no
mejora a las etiquetas.

#### Títulos parecidos para detectar duplicados (N0.21, rapidfuzz)
En los 12.840 discos, pares del mismo artista con títulos casi iguales (≥ 88): 153; casi todos son «Vol. 3» frente a «Vol. 4» (volúmenes
distintos). Exigiendo además los mismos números o cifras romanas quedan 20 pares; unos 15 eran el mismo disco (erratas como
«Cursum perficio»/«Cursom Perficio», «Tanzneid»/«Tanzeid», sufijo «(Live)») y 5 no (versión nueva, «Tokyo»/«NY»).

**Decisión: se adopta solo como aviso** (`duplicados_parecidos` en `validar.py`, límite 30 pares): no se unen solos porque ≈ 25 % de los pares
no lo son. Detectado, no corregido: 15 discos duplicados de 12.840 (0,1 %).

#### Volcado de MusicBrainz como universo (N0.21 / N0.23 a)
Hecho el 8-dic (§ N0.20): universo medido en `data/universo_mb.json`; comprobación `cobertura_universo` activa (46,1 % con 2 o más etiquetas y alguna de las nuestras).

---

<!-- fundido desde docs/arquitectura.md el 13-dic-2026 -->
## Mejoras por fase: opciones gratuitas y estado (8-dic-2026)

Respuesta a: «¿has visto las mejoras fase por fase y usado todas las opciones (modelos de IA ya entrenados, frameworks, proyectos de GitHub, APIs y webs gratuitas)?».
**Hasta hoy no estaba hecho fase por fase.** Aquí está hecho, con una regla: *medido* = hay cifra en `docs/arquitectura.md` o `docs/arquitectura.md`; *candidato* = idea localizada, **sin medir** (no se adopta hasta medirla). Cada candidato es un paso de la tarea **N0.23**.

| # | Fase | Hoy usa | Ya aprovechado / medido | Candidatos gratuitos (sin medir) | Mejora concreta |
|---|---|---|---|---|---|
| 1 | recoger | 78 fuentes + radares MusicBrainz, Deezer, ListenBrainz | Radar ListenBrainz y etiquetas MB (código listo); semana 20-27 nov: 40 de 1.318 álbumes eran de nuestros géneros y 2 estaban | **Volcado completo de MusicBrainz** (libre, alcanzable), volcados de Discogs, listas mensuales de Wikipedia (≈1.062 discos 2025 con artículo), Bandcamp New & Notable, Scrapy/feedparser/trafilatura para lectores | Medir cobertura tras la carga (N0.20); volcado MB para saber cuántos discos hay por mes (N0.23-a) |
| 2 | enriquecer | MB, Wikidata, Deezer; Discogs y Last.fm sin credenciales | **Géneros de Deezer** (39 de 40 los tenían); alternativas de texto medidas y descartadas (MiniLM 48-65 %, rapidfuzz 77 %) | Token Discogs (gratis, lo crea el usuario), clave Last.fm (gratis), TheAudioDB y fanart.tv (claves gratis), **modelos de audio** Essentia/Discogs-EffNet sobre la muestra de 30 s de Deezer (clasifica género sin etiquetas) | **TheAudioDB (clave pública 123) medido 8-dic: género del artista en 14 de 40 discos sin etiquetas (35 %), a nivel de subgénero: Death Metal, Progressive Rock, Hard Rock…; por disco 0 de 40. Ya integrado** (máx. 1.200 consultas por carga). Medir el efecto de Deezer y TheAudioDB en la próxima carga; probar EffNet en 100 discos sin etiquetas (N0.23-b) |
| 3 | criticas | Tabla de notas de Wikipedia | 98,3 % de acuerdo con Wikipedia | Metacritic por género, Sputnikmusic, listas anuales (yearendlists, 2023-24), modelos de sentimiento de HuggingFace para convertir texto de reseña en nota | Buscar listas 2023/2024 (N0.7); sentimiento: medir contra notas reales (N0.23-c) |
| 4 | clasificar | Alias + mapeo + regla de palabras | Regla de palabras 88 % precisión / 56 % cobertura; 29 casos borde en pruebas | Clasificación sin ejemplos con modelos NLI (bart-mnli), Discogs-EffNet | Medir NLI contra las 479 etiquetas con subgénero (N0.23-d); ya medidos MiniLM y rapidfuzz: peores |
| 5 | mapear | Wikidata, regla de palabras (sin Claude) | 2.630 etiquetas pendientes | Modelo NLI del punto 4; Wikipedia/DBpedia para el género de cada etiqueta | Igual que 4 |
| 6 | clasificar_2 | Repite 4 | — | — | — |
| 7 | artistas | MusicBrainz, ListenBrainz | Fama de artista (96,8 % famosos presentes) | Wikidata (miembros, años), Wikipedia infobox, TheAudioDB | N4.12 (ficha de artista) |
| 8 | informe | Texto generado | — | — | — |
| 9 | portadas | Cover Art Archive, Deezer | N0.15 corregido (474 portadas) | fanart.tv, TheAudioDB, Wikimedia Commons | 428 sin MBID: probar TheAudioDB/Deezer artista (N3.4) |
| 10 | web | JavaScript propio, PWA | Pruebas de navegador, axe, Lighthouse | — (se rehace con N9) | N9.1 la semana que viene |
| 11 | referencias | Metacritic (lista) | 96,8 % famosos presentes | Wikipedia listas por mes/año, AOTY (bloquea: no), Sputnik | Comparar contra el volcado MB (N0.23-a) |
| 12 | validar | Comprobaciones propias | 220 de 233 requisitos | pandera/pydantic para validar el esquema de los JSON | Evaluar solo si falla algo que hoy no se detecte |
| 13 | auditoria | Cruce petición ↔ prueba | `peticiones_registradas` | — | — |

**Persistencia y tolerancia a fallos (pregunta anterior):** hoy JSON en git, fases reanudables (`estado_pipeline.json`), commit tras cada fase, corte a las 320 min y cola de GitHub. Candidatos: SQLite/DuckDB para consultas sobre 20.000+ discos. No hay fallo medido que lo pida; se evalúa si una consulta tarda o un fichero se corrompe.

**Lo que NO se usará:** nada de pago, nada que salte captchas o Cloudflare (AOTY, RYM, AllMusic, Under the Radar), Claude solo si el usuario pone el token (no lo hará).

### Tidal: cómo probarlo y qué opciones hay
- **Hoy:** enlace directo en 3.716 de 10.185 discos (36 %); en el resto se abre una búsqueda web, que no abre la app. Odesli ya no ofrece API sin clave (401 el 8-dic).
- **Prueba hecha para ti:** `…/novedades-discos/prueba-tidal.html` (aparece al publicarse esta rama). Siete enlaces con las variantes posibles: `tidal.com/album/ID`, `tidal.com/browse/album/ID`, `tidal://album/ID`, la búsqueda actual, `listen.tidal.com/search`, `tidal://search/…` y `song.link` con el enlace de Deezer. Dime cuáles abren la app y la web usará esos.
- **Otras opciones:** (a) `song.link/<enlace de Deezer>` para los 5.244 discos con Deezer y sin Tidal (página gratuita, no API); (b) API oficial de Tidal con clave de desarrollador gratuita (la crearía el usuario) para buscar el id exacto.

---

<!-- fundido desde docs/arquitectura.md el 13-dic-2026 -->
## Casos de uso de la carga (8-dic-2026)

Todos los casos son **la misma tubería** (13 fases) con otros parámetros. Se lanzan desde GitHub → Actions → «Actualización de datos y web» → *Run workflow*
(o con `gh api …/semanal.yml/dispatches`), o en local con `python -m scraper.pipeline …`.

| Caso de uso | Parámetros (Action / local) | Qué ejecuta |
|---|---|---|
| Semana normal (sábado, automática) | modo `incremental` / `--incremental` | Relee las últimas 3 semanas y los próximos 180 días; todas las fases |
| Reanudar lo que se cortó (diaria, automática) | `--solo-reanudar` | Continúa la ejecución a medias (caduca a los 3 días) |
| Carga completa (ventana normal) | modo `completa` | Toda la ventana de `data/config.yaml → ventana` y las 13 fases |
| Un año entero (p. ej. 2025) | modo `completa` + `fechas=2025-01-01:2025-12-31` | Recoge ese tramo conservando lo anterior; después, el resto de fases |
| Un mes concreto | `fechas=2026-10-01:2026-10-31` | Igual, para ese mes |
| La semana que viene | modo `incremental` (los próximos 180 días ya se leen) o `fechas=` con esas fechas | — |
| Solo unas fuentes (fuente nueva, fuente arreglada) | `solo=bpm_mejores,rmr_country` | Recoge solo esas fuentes; el resto de fases con todo lo guardado |
| Solo unas fases (p. ej. tras cambiar el mapeo) | `fases=mapear,clasificar_2,web` | Solo esas fases; las demás se dan por hechas |
| Fuentes + fechas + fases | combinables | — |

Las fases desconocidas se rechazan y los parámetros solo admiten letras, cifras y `, : - _`.
Comprobado por `tests/test_casos_de_uso.py`.

### Fases e implementaciones disponibles (qué hay y qué se podría poner)

| Fase | Implementaciones que existen hoy | Otras opciones evaluadas o por evaluar |
|---|---|---|
| recoger | lector `texto` (HTML a texto + patrones), `rss`, `radar_musicbrainz`, `radar_deezer`, `sonda` | ListenBrainz «fresh releases» (N0.20); volcado completo de MusicBrainz |
| enriquecer | Wikidata, Discogs, Last.fm, Deezer, Bandcamp, iTunes (apagado) | Odesli para enlaces (N0.17) |
| criticas | Wikipedia «Album ratings» | Metacritic (solo lista) |
| clasificar | alias de la taxonomía + mapeo de etiquetas | — |
| mapear | regla de palabras, Wikidata, Claude (apagado) | — |
| artistas | MusicBrainz, ListenBrainz | — |
| portadas | Cover Art Archive | Deezer, iTunes (apagado), reseñas |
| web | generador propio | — |
| validar / auditoria | comprobaciones propias, Playwright, axe, Lighthouse | — |

---

<!-- fundido desde docs/arquitectura.md el 13-dic-2026 -->
## Estado del arte y decisiones, capa por capa

Qué ofrecen las webs de referencia, qué alternativas técnicas hay en cada capa, con qué criterio
se ha elegido y qué se cambia por ello. Escrito el 27-nov-2026. Las afirmaciones sobre otras
webs llevan su fuente; lo que no se ha podido comprobar se dice.

### 1. Las webs de referencia: qué se ha podido comprobar y cómo

El robot del proyecto no las lee (verificación anti-bots). Para estudiar sus funciones —no para
sacar datos— se ha probado además un lector web distinto y fuentes que las describen:

| Web | Lector alternativo | Fuentes descriptivas usadas |
|---|---|---|
| Metacritic (música) | ✅ lista "All New Music by Release Date" legible; la ficha de un disco, 403 | — |
| Album of the Year | ❌ 403 en portada, novedades, próximos y rankings | Proyecto [AlbumOfTheYearAPI](https://github.com/JahsiasWhite/AlbumOfTheYearAPI) (su referencia de funciones refleja lo que muestran las páginas) |
| Rate Your Music | ❌ 403 | [Wikipedia: Rate Your Music](https://en.wikipedia.org/wiki/Rate_Your_Music) |
| AllMusic | ❌ 403 | [Wikipedia: AllMusic](https://en.wikipedia.org/wiki/AllMusic) (marcada como desactualizada) |

#### Funciones comprobadas y comparación

| Función | Quién la tiene (fuente) | Nuestra web |
|---|---|---|
| Lista de novedades por fecha, de la más reciente | Metacritic: lista plana con fecha por disco y anuncios intercalados | ✅ agrupada por semanas, sin anuncios, con índice de meses |
| Ordenar por nota de la crítica / de usuarios | Metacritic: "Newest", "Metascore (High–Low)", "User Score (High–Low)"… | ✅ recientes, mejor valorados, más reseñados (no hay nota de usuarios: no hay cuentas) |
| Tamaño de página | Metacritic: 25 / 50 / 100 por página | ✅ carga por tandas ("ver más") |
| Filtro por año | Metacritic: año o rango de años | ✅ rango de fechas libre |
| Filtro por género | Metacritic: sección "Genres" | ✅ familia + subgéneros múltiples, con descripción de cada uno |
| Resumen breve de cada disco en la lista | Metacritic: una o dos frases por disco | 🟡 en la ficha ("Lo que dicen"), no en la lista |
| Nota de la crítica agregada y número de reseñas | AOTY: puntuación de la crítica y número de reseñas por disco en sus rankings | ✅ nota media de las reseñas encontradas y su número |
| Nota de usuarios, valoraciones, listas, foros | AOTY (perfiles con valoraciones, listas, seguidores), RYM (valoración de 0,5 a 5, 1,6 M de listas, foros) | ⛔ requiere cuentas y servidor; fuera del alcance de una web estática sin coste. Sustituto: "Mi lista" en el móvil |
| Rankings por género y año (y década, histórico) | AOTY: por género y año/década/todo; RYM: por año, género, subgénero, formato y país | ✅ "Lo mejor del año" filtrable por familia y subgénero (solo 2025–2026: no hay décadas que ordenar) |
| Próximos lanzamientos | AOTY: lista de próximos por fecha | ✅ "Próximamente" + calendario de salidas + .ics |
| Taxonomía de géneros jerárquica | RYM: géneros y subgéneros editados por la comunidad; AllMusic: ~1.400 subgéneros (dato antiguo) | ✅ taxonomía cerrada y propia, familia → grupo → subgénero, con alias y descripciones |
| Descriptores / estados de ánimo | RYM: descriptores votados; AllMusic: estilos, tono | 🟡 no se muestran; tenemos las etiquetas de las fuentes → **se añaden a la ficha** |
| Artistas o discos parecidos | AOTY: artistas similares | 🟡 solo "Del mismo artista" → **se añade "Parecidos"** (mismo subgénero, fechas cercanas) |

Lo que **no** se ha podido comprobar: la ficha de un disco en las cuatro webs, sus apps móviles y
sus filtros exactos de RYM y AllMusic. Con el navegador del usuario se completaría.

### 2. Capas técnicas: alternativas y decisión

| Capa | Alternativas consideradas | Criterio | Decisión | Cambio que se hace ahora |
|---|---|---|---|---|
| Almacenamiento | Base de datos gestionada; SQLite (+ Datasette); JSON versionado en git ([git scraping](https://simonwillison.net/2020/Oct/9/git-scraping/)) | Coste 0, sin servidor, historial auditable, miles de discos | JSON en git | — |
| Ejecución | Servidor propio; funciones en la nube; GitHub Actions | Coste 0, programable, reanudable | GitHub Actions + orquestador reanudable | — |
| Lectura de webs | Scrapy; navegador automatizado; requests + BeautifulSoup/lxml con configuración | Respetar `robots.txt` ([RFC 9309](https://www.rfc-editor.org/rfc/rfc9309)) y no saltar protecciones; poco volumen | requests + lxml, lectores genéricos configurables | — |
| Identificación | Solo nombre; MusicBrainz (MBID) | Precisión | Normalización + similitud + MBID | Medir aciertos (tarea pendiente) |
| Clasificación | Solo reglas; modelo propio entrenado; LLM libre; híbrido | Precisión, coste 0, lista cerrada | Reglas + Wikidata + LLM (plan Pro) con respuesta validada | Medir aciertos con muestra revisada (pendiente) |
| Web | Framework con compilación (React, Svelte, Astro); JavaScript sin framework | Carga rápida en móvil, nada que mantener, sin compilación | JavaScript sin framework + PWA | — |
| Búsqueda | Índice de texto completo (Pagefind, Lunr); búsqueda difusa (Fuse.js); subcadena | Pocos miles de discos: cabe en memoria | Subcadena normalizada | **Por palabras en cualquier orden** ("price margo" encuentra "Margo Price") |
| Imágenes | Una sola resolución; `srcset` según la densidad de pantalla | Nitidez en móviles (pantallas 2x–3x) sin pesar más en las normales | Una sola resolución | **`srcset`**: 250 px y 500 px; el navegador elige |
| Accesibilidad | Revisión manual; auditoría automática ([WCAG 2.1](https://www.w3.org/TR/WCAG21/), axe) | Comprobable en cada cambio | axe en la prueba de navegador | Hecho (27-nov): 0 infracciones |
| Rendimiento | Medir peso; [Core Web Vitals](https://web.dev/articles/vitals) con Lighthouse | Experiencia en móvil | Índice ligero (115 KB) + fichas por mes | Lighthouse pendiente |
| Pruebas | Solo manuales; unitarias; + extremo a extremo + navegador | Detectar fallos antes de publicar | pytest + Playwright + axe en CI, cobertura ≥ 70 % | Hecho |
| IA | API de pago; LLM local; Claude con el plan Pro (Claude Code) | Sin gasto | Plan Pro + Wikidata | Hecho |

### 3. Cambios que salen de este estudio

1. Ficha: **"Parecidos"** (discos con algún subgénero en común y fecha cercana) y **etiquetas de las fuentes** (descriptores).
2. Búsqueda por palabras en cualquier orden.
3. Portadas nítidas en pantallas de alta densidad (`srcset`).
4. Pendiente de datos completos: medir aciertos de clasificación y de unión de duplicados, cobertura por campo, Lighthouse.

---

# Análisis de los procesos de datos (N9.81, desde cero, 13-dic-2026)

Cada sección la escribe un solo autor; no se edita la de otro. Plantilla por fase: negocio · entradas/salidas · servicios y límites · algoritmo · concurrencia · caché/idempotencia/reanudación · escenarios (nominal, borde, esquina, error) · rendimiento medido · tolerancia a fallos · configuración · librerías y alternativas · estado del arte · mejoras propuestas. Toda cifra lleva «medido» (cómo) o «sin medir».

## N9.81-A. Arquitectura general y transversales

Escrito el 12-dic-2026 leyendo el código real (`scraper/pipeline.py`, `http.py`, `ramas.py`, `config.py`, `recoger.py`, `musicbrainz.py`, los 6 workflows) y midiendo con la API de GitHub (`gh api`, ejecuciones y registros de #81, #89, #93–#96), con la rama `datos` descargada (`git ls-tree -l origin/datos`) y con descargas puntuales de los volcados (una sola petición por servicio, 20 MB como máximo). Cada cifra dice **medido** (cómo) o **sin medir**. Lo que corrige al primer pase está en A.1.7.

### A.0 Resumen: lo grave, por orden

| # | Hallazgo | Evidencia (medido) | Efecto | Tarea |
|---|---|---|---|---|
| 1 | **La caché de Actions no se guarda desde el 11-dic**: `actions/cache/save` falla con «Maximum call stack size exceeded» (el mismo fallo que ya rompió `setup-python`) y el paso sale en verde (solo avisa) | Registros #93 y #96: «Cache save failed». #89 (8-dic) sí guardó. #93 y #96 restauraron `lecturas-47827807825`, que es de #81 (7-dic) | Cada carga larga empieza con páginas de hace 5 días y lo que descarga se pierde al acabar el trabajo | A1 |
| 2 | **127.276 páginas HTTP y 25 MB de lecturas están dentro de git, en `datos`** (3,31 GB sin comprimir, el 90 % de los 3,68 GB de la rama), aunque la documentación y `.gitignore` dicen que no: `git_guardar` usa `git add -A -f data` y fuerza lo ignorado | `git ls-tree -r -l origin/datos`: 147.784 ficheros, 127.276 en `data/cache/http` | Es la causa de (1) (demasiados ficheros para el glob de la acción), de 745 commits pesados y de un checkout de ~50 s; los datos reales son 346 MB | A1, A2 |
| 3 | **Una parada a los 320 min pierde todo el trabajo de la fase en curso y GitHub la marca «success»** | #96: 5 h 20 min, MusicBrainz 20.900/21.839, nada guardado; `musicbrainz.json` solo se escribe en el disco del ejecutor (cada 50 discos) y no está en la caché de Actions ni en git hasta que acaba la fase | 5,3 h de cuota de tiempo y ~8.400 llamadas a MusicBrainz perdidas | A3, A4 |
| 4 | **El reloj de GitHub no es fiable**: la «diaria» de las 04:47 UTC arranca entre 11 h y 17 h tarde y la del sábado 12-dic (05:23) no se ha lanzado | API de ejecuciones `event=schedule`: creadas 07-dic 16:19, 08-dic 15:57, 09-dic 18:27, 10-dic 20:15, 11-dic 21:26 UTC; ninguna el 12-dic hasta las 15:45 | «Reanudar cada día» se convierte en «cuando GitHub quiera» | A5 |
| 5 | **Dos ejecuciones seguidas fallaron enteras en 1 s** (#94, #95) por `setup-python` + 147.000 ficheros; la validación (`if: always()`) siguió y subió resultados de unos datos que no se habían tocado | Registros: paso `setup-python` en rojo, resto omitido, validación de 5 min en verde. Arreglado a las 09:33 del 12-dic solo para `pip` (commit `fa25e919f`), no para la caché de datos | Ocho horas sin recoger y sin aviso claro | A1, A17 |
| 6 | **La caché HTTP caduca por la fecha del fichero (`mtime`), y `git checkout` pone «ahora» a todos** | `http.py`: `time.time() - os.path.getmtime(ruta) < cache_seg`; el JSON guardado no lleva fecha (`{url, estado, texto}`) | Las páginas que están en git pero no en la caché de Actions parecen recién descargadas (20 h) tras cada checkout: una recogida semanal puede leer páginas antiguas como nuevas. Riesgo **comprobado en el código; efecto sin medir** | A2 |
| 7 | `data/candidatos.json` pesa 52.349.304 bytes: **el 99,85 % del aviso de GitHub (50 MiB = 52.428.800)**; el bloqueo es a 100 MiB | `git ls-tree -l` | La próxima completa (21.839 candidatos frente a 17.908) lo supera; hoy solo avisaría, pero a este ritmo llega al bloqueo | A12 |
| 8 | MusicBrainz es el 80 % del tiempo de la completa: ~8.400 llamadas, 250 min, con una **oleada** de «no encontrado» que caducan todas el mismo día | #96 y §8 del primer pase | Existe el volcado `release-group` (1 GB comprimido, dos veces por semana): ~6–8 min de descarga y lectura estimados | A6, A10 |

### A.1 Mapa completo

#### A.1.1 Workflows (`.github/workflows/`)

| Workflow | Disparo | Cola (`concurrency`) | Permisos del token | Tiempo máx. | Qué escribe | Medido (API de ejecuciones, 12-dic) |
|---|---|---|---|---|---|---|
| `semanal.yml` «Actualización de datos y web» | cron `23 5 * * 6` (sábado) y `47 4 * * *` (diaria), o a mano (`modo`, `fases`, `solo`, `fechas`) | `datos`, sin cancelar | `contents`, `pages`, `id-token`, `actions`: write | 340 min (el proceso se para a los 320) | Rama `datos`: datos, estado, validación | 97 ejecuciones en 15 días: 60 success, 30 cancelled, 6 failure, 1 skipped; mediana 14 min, máx. 346; 6.044 min en total |
| `universo.yml` | día 8 de cada mes 03:17, o a mano | `universo` (propia) | `contents: write` | 150 min | `data/universo_mb.json` en `datos` (checkout de `datos` y empuje con `pull --rebase`, 4 intentos) | 3 ejecuciones: 2 success, 1 failure; mediana 15 min (lee 8 GB del volcado completo en streaming) |
| `publicar.yml` | cambios en `site/**` de main, a mano, y la piden `semanal` y `publicar-rama` | `publicar` (propia) | `contents: read`, `pages`, `id-token` | sin límite propio (defecto 360) | Pages (no escribe en git) | 79 ejecuciones: 78 success; mediana 3,2 min, máx. 6; 259 min |
| `publicar-rama.yml` | al acabar `Pruebas` en una rama `claude/**` | `publicar-rama` | `contents`, `pull-requests`, `actions`: write | 30 min | Fusiona la rama en main (servidor de GitHub) y pide `publicar.yml` | 300 consultadas: 153 success, 83 skipped, 50 cancelled, 13 failure, 1 startup_failure; 823 min |
| `pruebas.yml` | cada `push` salvo `datos` y salvo envíos solo de `docs/**`, `*.md`, `peticiones.yaml`, `tareas.yaml` | ninguna | `contents: read` | 15 min por trabajo (2 trabajos) | nada | 300 consultadas (~6,5 días): 207 success, **84 failure (28 %)**, 7 cancelled; mediana 6,8 min; 2.275 min |
| `aviso.yml` | `workflow_run` de semanal, publicar-rama y pruebas | ninguna | `pull-requests`, `issues`: write | defecto | Un comentario en la PR #30 para despertar a la sesión | 300 consultadas: 229 skipped, 71 success; 74 min |

Consumo medido de minutos: ≈ 9.500 min en la ventana consultada (semanal 15 días, el resto ~6,5 días por el tope de 300 ejecuciones), unos **800 min/día**. Con el repositorio **público** (medido: `private: false`) los ejecutores estándar no cuentan, según la documentación de GitHub (sin verificar hoy); si fuera privado, el plan gratuito da 2.000 min/mes y esto los gastaría en ~2,5 días.

#### A.1.2 `pipeline.py`: orden, estado, reanudación

- **14 fases** (`FASES`), una detrás de otra, cada una un **proceso aparte** (`python -m scraper.X`): `recoger` → `enriquecer` → `criticas` → `busqueda_inversa` → `clasificar` → `mapear` → `clasificar_2` → `artistas` → `informe` → `portadas` → `web` → `referencias` → `validar` → `auditoria`. Orden fijo en el código (la lista de fases no está en `data/`).
- **Estado** (`data/estado_pipeline.json`): por fase `en_curso` / `hecha` / `fallida` con inicio, fin y segundos; `terminada` y `modo` de toda la ejecución. Se escribe con `guardar_json` (atómico: temporal + `os.replace`) en cada cambio, **pero solo llega a git cuando acaba una fase** (`git_guardar`). Lo que se ve en `datos` es siempre el estado al cerrar la última fase terminada, nunca un `en_curso`.
- **Reanudación**: `ejecucion_vigente` exige mismo modo, `terminada = false` y menos de **3 días** (`CADUCIDAD_DIAS`, constante en el código). `--solo-reanudar` (la diaria) sin nada vigente mira `estado_fuentes.json`: si la última recogida tiene más de `datos_max_dias − 1 = 7` días lanza una semanal nueva; si no, «nada que reanudar» y sale con 0.
- **Defecto de diseño comprobado**: `--fases=…`, `--desde=…`, `--solo=…` y `--fechas=…` hacen `estado = nueva_ejecucion(modo)` y marcan «hecha (no pedida)» las demás. Una ejecución manual de solo `web` (como #93) **sobrescribe** el estado de una completa a medias y escribe `terminada: true` (así está hoy en `datos`: `inicio` 11-dic 21:19, 13 fases «no pedida» y `terminada: true`).
- **`git_guardar`**: `git add -A -f data docs site/data site/rss site/cal site/img site/index.html`, commit, `git push`; si falla, `git pull --no-rebase`, resolver a favor de lo propio los conflictos de datos generados (`unir_main.resolver_union_en_curso`) y reintentar con esperas de 2, 4, 8 y 16 s (30 s en total); al cuarto fallo lanza `RuntimeError` y la ejecución muere con esa fase **hecha en local y sin subir**.
- **Parada propia**: `timeout -s TERM 320m` en el paso (el grupo de procesos recibe TERM). No hay manejador de señal en ningún módulo (`grep signal scraper/*.py` vacío): la fase muere sin vaciar nada; el paso termina con 124 y el workflow lo convierte en aviso y sigue con éxito. **Hecho el 13-dic (N9.84):** cada fase se lanza con `scraper.punto_control` (manejador de TERM que vacía lo registrado con `registrar()` y sale con 75); `timeout` manda TERM a todo el grupo (pipeline y fase a la vez) y el pipeline marca el estado `parcial`, sube un punto de control y devuelve 75. Falta que `recoger`/`musicbrainz` llamen a `registrar()` (otro agente).
- **Escrituras de caché dentro de las fases**: `musicbrainz.json` (24 MB) se reescribe entero cada 50 candidatos (`recoger.py`, línea 361); `etiquetas_extra.json`, `bandcamp.json` análogo. Todo eso queda en el disco del ejecutor.

#### A.1.3 Ramas y sincronización

| Rama | Contenido | Quién escribe | Cómo se mueve |
|---|---|---|---|
| `main` | código, configuración, web (`site/app.js`…), documentos a mano (62 MB, 335 ficheros: medido) | la sesión, vía rama de trabajo | `publicar-rama.yml` fusiona la rama cuando `Pruebas` y `validar --puerta` pasan |
| `claude/discografia-…` | trabajo en curso | la sesión (`scripts/subir.sh`) | a `main` por PR automática |
| `datos` | datos generados + estado + validación + (por error de diseño) cachés HTTP (3,68 GB sin comprimir, 745 commits: medido con `gh api …commits?sha=datos&per_page=1`, cabecera `Link`) | `semanal.yml` (cada fase), validación (`if: always()`), `universo.yml` | **de main a datos**: `ramas sincronizar` (trae todo lo que no es dato generado ni `.github/*` ni `.gitignore`); **de datos a main/pruebas/publicar**: `ramas superponer` (solo en la carpeta, sin commit; `--excluir=data/cache/http/` en pruebas) |

La lista de qué es «dato generado» es una sola (`publicacion.datos_de_la_rama`, 16 patrones) y la comprueba `tests/test_separacion_codigo_datos.py`. `site/index.html` es mixto: sus regiones `previa` y `precarga` se toman de `datos` (`_regiones_de_index`).

#### A.1.4 Concurrencia entre ejecuciones

| Quién | Grupo | Qué pasa con una segunda ejecución |
|---|---|---|
| `semanal` (todas las variantes: sábado, diaria, manual) | `datos` | GitHub guarda **una** ejecución pendiente; si llega otra, **cancela la pendiente** (por eso 30 de 97 salen «cancelled»; parte son cancelaciones manuales: sin separar). La que está en curso no se cancela |
| `universo` | `universo` | Independiente de `datos`: **dos escritores sobre la rama `datos`** sin exclusión común. Mitigado con `pull --rebase` y 4 intentos; nunca ha coincidido con una carga larga (sin medir si el reintento lo cubre: el fichero que toca es distinto, `universo_mb.json`) |
| validación dentro de `semanal` | el mismo `datos` | Hace `git pull --rebase && git push` 3 veces |
| `publicar`, `publicar-rama` | uno cada uno | Se encolan sin cancelar |
| Regenerar la web con datos nuevos | `datos` | **Espera a una carga entera** (hasta 5,5 h), aunque la fase `web` dura 6–15 s (medido: #93 6 s; #89 15 s) |

Caché de Actions: **está acotada por rama**. #89 (en `main`) guardó `lecturas-48041991064`; #93 y #96 (en la rama de trabajo) restauraron la clave de #81 (rama de trabajo, 7-dic) y no vieron la de #89. Una misma carga lanzada desde `main` o desde la rama usa cachés distintas.

#### A.1.5 Tres capas de caché (y por qué no encajan)

| Capa | Dónde vive | Caduca por | Persistencia real hoy |
|---|---|---|---|
| Páginas HTTP (`data/cache/http/`, 127.276 ficheros, mediana 4,5 KB, p95 101 KB, máx. 3,7 MB) | disco del ejecutor; **git (`datos`)**; caché de Actions (349 MB comprimidos al restaurar #96) | `mtime` del fichero, 20 h (`cache_horas`) | git sí (forzado); Actions **rota desde el 11-dic** |
| Lecturas por fuente (`data/cache/lecturas/`, 75 ficheros, 25 MB) | ídem | fecha **interna** `leida` + `huella` (definición de la fuente + `VERSION_LECTURA`), 30 h | igual que arriba; **este diseño es el bueno** (no depende de `mtime` y se invalida solo si cambia la definición) |
| Consultas a servicios (`musicbrainz.json` 23,9 MB, `etiquetas_extra.json` 15,7 MB, `artistas.json` 12,4 MB, `bandcamp.json`, `radar_deezer.json`…) | git (`datos`), una vez por fase | caducidad por entrada (`_no`, `no_encontrado`: 7, 10, 60 días) | solo al acabar la fase |

#### A.1.6 Límites de GitHub frente a lo medido

| Límite (documentación de GitHub, **sin verificar hoy**) | Valor | Nuestro valor |
|---|---|---|
| Duración de un trabajo | 6 h | 328 min en #96 (320 + validación); margen 12 min |
| Caché de Actions por repositorio | 10 GB; se borra lo no usado en 7 días; **acotada por rama** | 349 MB por clave (medido); rota |
| Fichero en git | aviso 50 MiB, bloqueo 100 MiB | `candidatos.json` 49,93 MiB (medido) |
| Tamaño recomendado del repositorio | < 1–5 GB | API `size` = 638.349 KB (≈ 623 MiB; puede ir retrasado); copia superficial de `datos` empaquetada en local = 1,16 GiB (medido) |
| Pages | sitio ≤ 1 GB, ~100 GB de transferencia al mes | `site/` 105 MB (medido en `datos`) |
| Ejecuciones simultáneas (plan gratuito) | 20 trabajos | 2–3 (medido por la cola) |
| Cron | sin garantía de hora; se desactiva tras 60 días sin actividad | retrasos de 11–17 h (medido); actividad diaria |
| `GITHUB_TOKEN` | 1.000 peticiones a la API por hora y repositorio | sin medir (solo `gh api` de unas pocas llamadas por ejecución) |

#### A.1.7 Correcciones al primer pase

1. «Páginas descargadas: **No (caché de la Action)**» (§3, `CLAUDE.md`): **falso**. Están en git: 127.276 ficheros / 3,31 GB sin comprimir en `datos` (medido).
2. «El historial de `datos` pesa ~1,2 GB»: 1,16 GiB es el empaquetado local de una copia superficial (un solo commit), no el historial. GitHub declara 623 MiB para todo el repositorio con 745 commits de `datos` (la diferencia se explica por los deltas del servidor; ambas cifras medidas).
3. «`hilos_enriquecer` por defecto 1»: la configuración real es **6** (`data/config.yaml`, `peticiones.hilos_enriquecer: 6`), como `hilos_fuentes: 6` y `hilos_musicbrainz: 4`. El enriquecimiento de #89 (45 min) se midió con 1.
4. «Solo sobreviven las páginas y lecturas (caché de Actions)»: desde el 11-dic **ni eso** (hallazgo 1).
5. Propuesta (3) del §8 «guardar la caché de MusicBrainz cada N discos»: **ya se hace** (cada 50, `recoger.py:361`), pero en el disco del ejecutor. Lo que falta es sacarla de él (A3).
6. «La diaria dice “nada que reanudar”»: solo si la última recogida tiene ≤ 7 días; si no, lanza una semanal nueva. Y reanuda con normalidad si **al menos una fase** se llegó a subir (el estado solo llega a git al cerrar una fase). El fallo del #96 se debe a que `recoger` es la primera fase.
7. `universo.yml` (por leer en el primer pase): leído arriba; usa `urllib` directo (`universo.py`), sin pasar por `Navegador`.
8. Ritmo «centralizado en `http.py`»: **no del todo**. `artistas.py` (ListenBrainz, `urllib.request.urlopen`, pausas propias con `time.sleep`) y `portadas.py` (Cover Art Archive, `urlopen`, `intervalo` propio) y `universo.py`/`verificacion.py` saltan `Navegador`: sin robots, sin detección de bloqueo y sin el candado por servidor.

### A.2 Los 15 criterios de §7, puntuados uno a uno (0 = no existe, 5 = estado del arte para este tamaño)

| # | Criterio | Nota | Evidencia | Qué falta |
|---|---|:-:|---|---|
| 1 | Idempotencia y reanudación dentro de cada fase | **1** | Entre fases: bien (`estado_pipeline.json`, 3 días). Dentro: solo las lecturas por fuente (fecha interna) sobreviven; `musicbrainz.json` no sale del ejecutor; sin manejador de TERM; `--fases` sobrescribe el estado | A3, A4 |
| 2 | Estado de la ejecución visible y fiable | **1** | #96 «success» con la fase a medias; estado en git solo al cerrar fase; `terminada: true` tras una ejecución parcial; `Cache save failed` es solo un aviso | A4, A16 |
| 3 | Observabilidad | **2** | Hay: segundos por fase (`estado_pipeline.json`, se pierde en la ejecución siguiente), resumen en `GITHUB_STEP_SUMMARY`, estado por fuente, `aviso.yml`, `historial_validacion.json`. No hay: llamadas reales/caché/errores por servicio (`Navegador.peticiones` es un solo contador; `musicbrainz.consultas` otro; el resto nada), historial de tiempos, alertas de «caché rota» | A7 |
| 4 | Límites y cortesía con cada servicio | **3** | Intervalo por servicio en `data/config.yaml` (MusicBrainz 1,1 s, Bandcamp 4 s, Discogs 2,5 s, Wikidata 2 s, TheAudioDB 2,2 s, Deezer 0,25 s…), candado por servidor, `robots.txt` salvo APIs documentadas, 429 con `Retry-After` (máx. 120 s, 2 reintentos) y luego «bloqueo» de la web **para toda la ejecución**, detección de captcha por texto/cabecera/estado y parada sin reintentar, 503 de MusicBrainz con 5 reintentos. Fallos: cabecera `User-Agent` genérica «Mozilla/5.0 (compatible; …)» sin contacto y la de MusicBrainz «generic research client» sin contacto (las políticas de MusicBrainz y Wikimedia piden un contacto: de documentación, sin verificar hoy); tres caminos que saltan `Navegador`; 5xx de otras webs sin reintento; sin tope de presupuesto por servicio común (solo `max_por_carga` en algunos) | A8, A15 |
| 5 | Rendimiento | **2** | 6 hilos para fuentes, 4 para MusicBrainz, 6 para enriquecer; pero fases en serie, sin volcados (66 min leyendo fuentes + 250 min de MusicBrainz en #96), sin `ETag`/`If-Modified-Since`, sin HTTP/2, caché HTTP que no se guarda. La velocidad de cada servicio es el techo: MusicBrainz rindió 0,65 llamadas/s en la última hora de #96 (1.128 llamadas en 29 min) | A6, A9 |
| 6 | Calidad de datos | **3** | `validar.py` (96 funciones), `data/requisitos.yaml` (233 requisitos según el primer pase), muestra de referencia a mano (108 discos, 84,9 %), acuerdo con Wikipedia (98,3 %), cobertura por campo, fuentes «vacía/bloqueada», `duplicados_parecidos`; `jsonschema` solo en una prueba. Fallos: la validación corre **después** de subir los datos (no frena nada), sin esquema versionado de cada JSON, sin detección de «una fuente cae a la mitad de items» (solo vacía/ok) | A22 |
| 7 | Linaje y procedencia | **3** | `fuentes[]`, `resenas` (medio, nota, enlace), `fecha_origen`, `sello_origen`, `portada_origen`, `primera_mencion`, `detectado`, `unidos` (campos presentes en los 13.013 discos: medido leyendo `discos.json`). Falta: fecha de lectura y versión de las reglas por campo; enlace a la lectura bruta | A11 |
| 8 | Evolución del esquema y reproceso | **2** | Las lecturas por fuente separan algo («bruto» de la fuente → `Item`) y su `huella` las invalida al cambiar la definición; pero `recoger` (662 líneas) hace en un solo proceso leer + emparejar con MusicBrainz + reglas + fusionar, y `candidatos.json` es un monolito de 52 MB sin versión de esquema | A11 |
| 9 | Planificación y concurrencia entre ejecuciones | **2** | Cuatro grupos sensatos (`datos`, `publicar`, `publicar-rama`, `universo`) y separación en dos carriles (bien). Fallos: cron que se retrasa 11–17 h, una cola `datos` que bloquea 5 h incluso la fase de 6 s, `universo` y `semanal` escriben ambos en `datos`, cachés por rama, 30 % de ejecuciones canceladas | A5, A19 |
| 10 | Persistencia y almacenamiento | **1** | Los datos reales (346 MB sin comprimir, ~150 MB de JSON útil) caben bien en git; lo que lo rompe es meter la caché: 127.276 ficheros, 3,31 GB, 745 commits, `candidatos.json` al borde de 50 MiB, checkout de 47–52 s (medido en #94/#95/#96, `fetch-depth: 0`). Medido: `discos.json` 41,0 MB → Parquet+zstd 5,6 MB (7,3×), pero gzip ya da 6,8 MB: Parquet **no** reduce más que lo que git ya empaqueta | A1, A2, A12 |
| 11 | Seguridad y secretos | **3** | Secretos solo como secretos del repositorio (`LASTFM_KEY` vacío, `DISCOGS_TOKEN` presente y enmascarado `***`, `CLAUDE_CODE_OAUTH_TOKEN` ausente: medido en el registro de #96); sin claves en código (`os.environ` en 4 sitios, nombres en la configuración). Fallos: `semanal.yml` pide `pages` e `id-token: write` que ya no usa; acciones fijadas por etiqueta (`@v4`), no por SHA; `aviso.yml` interpola `workflow_run.head_branch` y `.name` dentro de un `run:` (inyección posible con un nombre de rama como `a$(…)`: exige poder crear ramas, es decir, el propietario o Dependabot); con el token de Claude activo, `claude-code-action` recibiría etiquetas leídas de la web (entrada no fiable) con permiso `Write` sin ruta limitada (mitigado: la respuesta se valida contra la taxonomía, pero el fichero escrito podría ser otro y `git add -A data` lo subiría) | A14 |
| 12 | Coste | **4** | 0 €: ejecutores estándar de repositorio público, sin APIs de pago (`enriquecimiento.llm.activo: false`), TheAudioDB con clave pública. ~800 min/día de Actions (medido). Riesgo: la ventaja desaparece si el repositorio pasa a privado (2.000 min/mes gratis) | A9 (reducir minutos) |
| 13 | Pruebas y entornos | **3** | 338 pruebas recogidas (`pytest --collect-only`), `test_http.py` (429, 503, bloqueo, caché, ritmo con hilos, escritura atómica), `test_workflow.py` (9 guardas: parada a 320 min, colas, ramas), extremo a extremo con datos de ejemplo, `NOVEDADES_RAIZ`. Fallos: **ninguna prueba vio** los dos fallos de producción de esta semana (setup-python con muchos ficheros, caché que no se guarda); sin prueba de TERM a mitad de fase, de red caída ni de dos escritores; 28 % de las ejecuciones de `Pruebas` en rojo (84/300) | A17 |
| 14 | Operación | **2** | `docs/relevo.md`, `progreso.md`, `estado.md` (escrito solo), §4 «Tolerancia a fallos» (qué hace el sistema, no qué hace una persona), `aviso.yml`. No hay un «si pasa X, haz Y» único; los fallos silenciosos (caché, parada parcial «success») se ven leyendo registros de 170 KB | A4, A16 |
| 15 | Configurabilidad | **3** | Fuentes, ritmos, ventana, reglas, taxonomía, patrones de ramas, límites de validación en `data/*.yaml`. En código: lista y orden de fases, `CADUCIDAD_DIAS = 3`, `GIT_RUTAS`, reintentos de red `intento < 2` y esperas de 5/3/20 s en `http.py`, reintentos de git (4, `2**n`), URLs de API (`musicbrainz.py`, `mapear.py`, `radar.py`, `universo.py`, `verificacion.py`), 340/320 min en el workflow. Sin comprobación automática de «datos en el código» más allá de revisión | A21 |

**Media: 2,3 sobre 5.** Lo que sube la nota (coste, calidad, pruebas, separación en dos carriles) es lo que ya estaba pensado; lo que la baja (1, 2, 10) son fallos de **fiabilidad del traspaso entre ejecuciones**, no de la lógica de negocio.

### A.3 Escenarios transversales: qué pasa hoy y qué debería pasar

| Escenario | Hoy (comprobado en código o registros) | Debería |
|---|---|---|
| **Sin red** | `requests` falla: 2 reintentos (5 s y 10 s) tras un `timeout` de 30 s → hasta ~105 s por URL y `ConnectionError`; `MusicBrainz._json` lo traga y devuelve `None` (no guarda: bien). **Sin cortacircuitos**: con 21.839 candidatos serían días de espera hasta el límite de 320 min; luego success | Tras N fallos de red seguidos a un servidor, darlo por caído durante la ejecución (como `Bloqueado`) y terminar la fase como «parcial» (A18, A4) |
| **429 / 503** | 429: espera `Retry-After` (tope 120 s) o 20·n s, 2 reintentos; si sigue, `es_bloqueo` (429 está en `bloqueo.estados`) y **la web queda bloqueada hasta el final de la ejecución**. 503: solo MusicBrainz (5 reintentos, 3·n s); en otras webs el 503 se devuelve sin cachear y cada módulo decide | Retroceso exponencial con aleatoriedad para 5xx en todos los servicios; 429 tratado como espera, no como captcha, salvo que la respuesta tenga marcas de verificación (A8) |
| **Captcha / bloqueo** | `Bloqueado`: no se reintenta, no se salta, se anota la web en `estado_fuentes.json`, en el informe y en el resumen de la Action (sección «Fuentes con problemas»). Cumple la regla del usuario. Aviso activo: solo el resumen y `validar`; el workflow termina en verde | Igual, más un aviso visible (comentario en #30 o PR) cuando una fuente que antes iba pasa a bloqueada (A16) |
| **Cambio de formato de una fuente** | La fuente sale «vacía» (0 items) y se anota; `validar` mira `fuentes_ok_min_pct: 90` y exactitud de fechas. No se detecta «bajó de 400 a 12 items» | Comparar con la media de las últimas lecturas y avisar por caída mayor del 70 % (A22) |
| **Corte a mitad de fase** | TERM a los 320 min: se pierden las consultas de la fase (`musicbrainz.json` solo en disco), el estado `en_curso` no se sube, el workflow sale en verde, la diaria dice «nada que reanudar» (si la última recogida tiene ≤ 7 días) | Manejador de TERM que vacía cachés y sube un punto de control; salida con código propio (parcial) y estado `en_curso` en git; la diaria continúa (A3, A4) |
| **Secretos ausentes** | `LASTFM_KEY` vacío: Last.fm omitido; `CLAUDE_CODE_OAUTH_TOKEN` ausente: el paso lo dice y sale 0; `DISCOGS_TOKEN` presente. Bien: degradación sin error | Aviso único en el resumen «secretos opcionales sin configurar: X, Y» (A7) |
| **Dos ejecuciones a la vez** | Misma cola `datos`: una espera, y de las que esperan solo vive la última. `universo` no comparte cola. Dos `git push` simultáneos: reintento con `pull --no-rebase` y «gana lo propio» en datos generados (bien para JSON generados; peligroso si dos cargas distintas recogen cosas distintas: gana la última en acabar) | Mantener, y que una ejecución parcial nunca sobrescriba el estado de otra pendiente (A4) |
| **Rama `datos` grande** | Ya ocurrió: `setup-python` y `cache/save` revientan por la pila con 147.000 ficheros; checkout de ~50 s; `candidatos.json` a 0,15 % del aviso de 50 MiB | Sacar la caché de git (A1); tamaño máximo por fichero comprobado en `validar` (A12) |
| **Caducidad de cachés** | HTTP 20 h por `mtime` (se reinicia con cada checkout), lecturas 30 h por fecha interna (bien), MusicBrainz «no encontrado» 10 días **a todos a la vez**, Deezer 7 d, discografías 60 d, críticas 14 d | Caducidad por fecha dentro del fichero y escalonada con una dispersión por clave (A2, A10) |
| **Reloj y zonas horarias** | `pipeline.ahora()` usa UTC; las cachés usan `dt.date.today()` (hora local del ejecutor = UTC en GitHub; en una sesión local puede ser otra, ±1 día en caducidades de 7–10 días, sin importancia). El cron es UTC y no admite zona; llega 11–17 h tarde | Usar UTC en todo (`dt.datetime.now(dt.timezone.utc).date()`); la planificación no debe depender de la hora exacta (A5) |
| **GitHub caído** | `checkout` falla: ejecución en rojo, sin reintento. `git push` en `git_guardar`: 30 s de reintentos y se pierde la fase. `deploy-pages` tiene un segundo intento (`publicar.yml`). `aviso.yml` tampoco puede avisar | Reintentos con retroceso de la subida (varios minutos) y, si falla, dejar el trabajo en la caché/artefacto de la ejecución para recuperarlo (A3) |
| **Límite de minutos** | Repositorio público: sin gasto; trabajo de 340 min con parada propia a 320 (margen de 12 min para validación + subida). Si la validación se alarga, GitHub corta y se pierde el guardado final de la caché | Reducir el tiempo de la completa con volcados (A6) y no depender de la validación de 6–8 min dentro del mismo trabajo (A17) |
| **Fallo de una fase** | `fallida`; las siguientes no corren; la diaria continúa desde esa fase. Bien. Salvo que la fase sea la primera y el estado no se haya subido | A4 |

### A.4 Alternativas de arquitectura, comparadas

Criterios: **coste 0** (sí/no), **complejidad** (pasos de trabajo y piezas nuevas), **riesgo**, **ganancia** (medida o estimada).

#### A.4.1 Volcados masivos en lugar de llamadas una a una

Verificado hoy con peticiones puntuales (listados y 20 MB de un fichero):

| Fuente | Dato | Licencia | Medido hoy | Uso propuesto |
|---|---|---|---|---|
| MusicBrainz `json-dumps/20261209-001001/` (dos veces por semana) | `release-group.tar.xz` **1 GB**, `artist.tar.xz` 2 GB, `release.tar.xz` 23 GB, `label` 174 MB, `work` 654 MB | CC0 (datos centrales) | De los primeros 20 MB: 42.621 registros, **6,35 KB cada uno** descomprimido (ratio 13,5×, ≈ 13,5 GB en total ⇒ unos 2 millones de registros: extrapolado), campos `title`, `artist-credit`, `first-release-date`, `primary-type`, `secondary-types`, `genres`, `tags`, `relations`, `rating`; lectura en Python 16.600 registros/s; descarga a 6,6 MB/s desde este entorno ⇒ **~6–8 min** de descarga + lectura (estimado) | Índice local artista+título → MBID/tipo/etiquetas; la API solo para lo que no esté o para pistas e idioma (están en `release`, 23 GB: no se baja) |
| MusicBrainz `fullexport/LATEST` = 20261210-162346 | Tablas SQL (`mbdump*.tar.bz2`, alguna de decenas de GB) | CC0 | Lo usa ya `universo.py` en streaming: **15 min de mediana** (3 ejecuciones) para ~8 GB en Actions | Prueba de que un volcado de ese tamaño cabe en un trabajo; no hace falta más para nuestro caso |
| ListenBrainz `fresh-releases` (API, ya usada) y volcados `listenbrainz/fullexport|incremental` | JSON por día; el incremental se publica a diario | libre | `fresh-releases` responde 200 con `release_group_mbid` y fecha; volcado incremental del 12-dic presente | Mantener API; volcados de escuchas solo si se quiere popularidad propia (sin medir) |
| Discogs `data.discogs.com/data/2026/discogs_20261201_*.xml.gz` | mensual: `masters` **609 MB**, `artists` 480 MB, `labels` 88 MB, `releases` **10,6 GB** | CC0 | Listado y tamaños medidos hoy; **sin descargar** | `masters` (equivalente a release-group, con géneros y *estilos* de ~500 valores) para los discos sin subgénero; es XML grande: lectura en streaming (`iterparse`), sin medir |

Comparación:

| Opción | Coste 0 | Complejidad | Riesgo | Ganancia |
|---|:-:|---|---|---|
| Seguir con la API de MusicBrainz | sí | ninguna | oleadas de 250 min; 1 llamada/s para siempre | — |
| **Volcado `release-group` + API para lo que falte** | sí | media (6–8 pasos): workflow aparte con su propia cola, índice normalizado (artista, título) en un fichero comprimido, emparejado local con la misma similitud (0,86) | falsos negativos si el nombre del artista difiere (hoy el 32 % de las búsquedas son «no encontrado»: **sin medir qué parte son falsos**) | La completa deja de ser de 5 h: sobre las 8.409 llamadas de #96 (≈ 250 min), solo irían a la API las que el índice no resuelva (**estimado**: decenas de minutos; sin medir) |
| Volcado completo (SQL) en base local | sí | alta | 8 GB y esquema complejo | excesiva |
| Solo ListenBrainz `fresh-releases` | sí | baja | cubre lo nuevo, no lo viejo | ya adoptado en parte |

#### A.4.2 Cómo hacer cosas a la vez sin romper los límites

El techo es **por servidor**, no por proceso (hallazgo 3 del primer pase). Medido en #96: leer fuentes 66 min (la más lenta, `radar_musicbrainz`, termina a las 10:41, 67 min después del inicio), emparejar con MusicBrainz ≥ 252 min.

| Opción | Coste 0 | Complejidad | Riesgo | Ganancia |
|---|:-:|---|---|---|
| Hilos como hoy (candado por servidor que duerme) | sí | ninguna | funciona (`test_http`: nunca bajo el intervalo) | ya aprovechado; las fases no se solapan |
| `asyncio` + `httpx` con **cubo de fichas por servidor** y varias fases a la vez | sí | alta (reescribir `http.py` y los módulos que lo llaman; antes, A8) | carreras en ficheros compartidos (`musicbrainz.json`), orden de fases | **Modesta**: enriquecer pasa de «suma de servidores» a «el más lento» (TheAudioDB, ~44 min de 45) y `recoger`/`artistas` se solapan con otros servidores. El grueso (MusicBrainz) sigue limitado a 1/s: sin volcado, la ganancia total es del orden del 10–20 % (estimado, sin medir) |
| Dos trabajos de Actions en paralelo, cada uno con sus servidores | sí | media (el estado y la rama `datos` los comparten) | dos escritores, resoluciones de conflictos | misma ganancia que lo anterior, peor control |

Conclusión: **primero volcados (quita el cuello), después centralizar HTTP (A8), y solo si sigue habiendo horas, solapar fases**.

#### A.4.3 Separar «descargar bruto» de «interpretar»

Hoy `recoger` mezcla descarga y reglas. La forma habitual (bronce → plata → oro) aquí sería: bronce = lecturas por fuente y respuestas de los servicios tal cual (ya existen como `lecturas/` y la caché HTTP); plata = candidatos interpretados (`candidatos.json`); oro = `discos.json` y `site/`. **Ganancia**: cambiar una regla (EP, reedición, idioma) o un lector solo reinterpreta, en minutos y sin red; hoy cambiar `VERSION_LECTURA` invalida las lecturas y obliga a releer fuentes (66 min + el emparejado). Coste 0; complejidad media (5 pasos: dividir `recoger` en `leer` e `interpretar`, versión de esquema en cada JSON); riesgo bajo si se hace con las pruebas de extremo a extremo actuales.

#### A.4.4 Persistencia: git + JSON, SQLite, Parquet + DuckDB

Medido hoy (DuckDB 2.0.1, `read_json_auto`): `discos.json` 13.013 filas, JSON 40.973 KB → Parquet zstd **5.608 KB** (7,3×), gzip 6.761 KB; `candidatos.json` 17.908 filas, 51.122 KB → 6.817 KB (7,5×), gzip 8.424 KB; carga de cada JSON en DuckDB ~1 s.

| Opción | Coste 0 | Complejidad | Riesgo | Ganancia |
|---|:-:|---|---|---|
| **JSON en git (hoy) para los datos finales** | sí | ninguna | ficheros grandes (52 MB), conflictos al unir | suficiente: son 346 MB sin comprimir en total; el problema es lo que NO son datos finales (cachés) |
| SQLite versionado | sí | media | binario: git no calcula bien los deltas; cada commit = fichero entero | consultas e integridad; peor historial |
| Parquet/DuckDB como **derivado** (análisis y validación) | sí | baja-media | un formato más | consultas sobre 13.000 filas sin cargar JSON enteros; **tamaño: no mejora lo que ya logra gzip/git (6–7×)** |
| Parquet/DuckDB como **fuente de verdad** | sí | alta | cambia todo el código | no justificado por ninguna medida |
| JSONL por mes comprimido (`candidatos/2026-12.jsonl.gz`) | sí | baja (2 pasos) | — | evita el límite de 50 MiB y reduce los diffs de git |

Decisión: **JSON en git para los datos finales, partido en trozos antes de pasar de 50 MiB (A12); fuera de git todo lo que sea caché; DuckDB/Parquet solo si aparece una consulta que lo pida** (no hay ninguna medida que lo justifique hoy).

#### A.4.5 Dónde guardar las cachés (en lugar de git)

| Opción | Coste 0 | Complejidad | Riesgo | Observaciones |
|---|:-:|---|---|---|
| Git `datos` (hoy) | sí | — | 3,3 GB, 127.000 ficheros, rompe acciones | **descartar** |
| Caché de Actions (hoy, rota) | sí | baja | acotada por rama, 10 GB, se borra a los 7 días sin uso, y falla con > ~120.000 ficheros | válida si se guarda **un solo fichero comprimido** por servicio y se usa siempre la misma rama de ejecución |
| **Assets de una Release** (`gh release upload --clobber`) | sí | media (token `contents: write`, que ya existe) | límite de 2 GB por fichero; versión única por etiqueta | no depende de la rama ni de los 7 días; descarga con `gh release download`; sin medir tiempos |
| Artefactos de ejecución | sí | baja | retención de 90 días, hay que localizar la ejecución anterior | útil para guardar el punto de control de una ejecución parcial, no como almacén |
| Git LFS | no (1 GB gratis) | — | — | insuficiente |
| SQLite como caché HTTP (un fichero por servicio) | sí | media | un fichero grande por servicio | evita los 127.000 ficheros y permite guardar la fecha dentro; combinable con cualquiera de las anteriores |

#### A.4.6 Orquestadores

| Opción | Coste 0 | Complejidad | Riesgo | Ganancia | Veredicto |
|---|:-:|---|---|---|---|
| Orquestador propio (hoy: `pipeline.py`, 199 líneas) | sí | — | los defectos de A.0 | entiende el repositorio | **mantener y arreglar** |
| Airflow | solo con servidor propio | alta | necesita un proceso permanente y base de datos | planificador y reintentos | **no**: no hay dónde alojarlo gratis |
| Prefect / Dagster | tiers gratuitos con cuenta externa, o ejecución local | media-alta (decoradores, dependencia pesada) | cuenta de terceros, límites del plan que cambian | reintentos por tarea, caché de resultados, interfaz | **no ahora**: el problema no es el orquestador sino que el ejecutor es efímero y el estado entre ejecuciones se traspasa mal; ellos tampoco lo resuelven sin su servicio |
| Snakemake / Make / just | sí | media | reglas por `mtime`: el mismo defecto que A.0-6 tras un checkout (Snakemake admite disparadores por contenido) | grafo de dependencias con reproceso parcial | **no**: duplicaría lo que A.4.3 resuelve con versiones de esquema |
| GitHub Actions con trabajos encadenados (`needs:`) y `workflow_dispatch` a sí mismo | sí | baja | mantenimiento de YAML | reanudación inmediata y fases en trabajos distintos | **sí, para A5** (autorrelanzado cuando queda algo a medias) |

#### A.4.7 Modelos de IA gratuitos

Ya medidos en N0.21/N0.23 y descartados: embeddings MiniLM (48–65 % de precisión), NLI DeBERTa (33–57 %), sentimiento DistilBERT (0,23 de correlación), audio Essentia/Discogs-EffNet (licencia no comercial, 600 MB, 35–59 %). La regla de palabras + Wikidata (88 % de precisión, 56 % de cobertura) sigue ganando. Los LLM con capa gratuita de terceros no se han probado ni se proponen: la regla del usuario fija el LLM al del plan Pro, y exigirían una cuenta y condiciones que cambian (**sin verificar hoy**). Sin tareas nuevas aquí; el único candidato con datos nuevos sería usar los *estilos* de Discogs `masters` como señal (A20).

### A.5 Arquitectura objetivo

```
 disparo (cron cada 6 h + autorrelanzado si queda algo a medias)       volcados.yml (2 veces por semana, cola propia)
        │                                                              MusicBrainz release-group, Discogs masters
        ▼                                                                       │  índice comprimido → Release «indices»
 semanal.yml (un solo trabajo, ramas fijas: datos)                              │
   restaura: cachés (un fichero por servicio, Release) + índices ◄──────────────┘
   fases → proceso con manejador de TERM → punto de control cada ~30 min (cachés a la Release)
   estado.json en git al EMPEZAR cada fase y al cerrarla; ejecución «parcial» con código propio
   métricas: llamadas por servicio / caché / errores / segundos → data/metricas_carga.json (histórico)
        │
        ▼
 bronce: lecturas + respuestas (fuera de git)  →  plata: candidatos por mes (JSONL.gz, con versión de esquema)
        →  oro: discos.json + site/ (git `datos`, ≈ 350 MB sin comprimir, sin cachés)
        │
        ▼
 publicar.yml: código de main + datos de `datos` + `scraper.web` completo (6–15 s), cola propia
```

Principios: (1) git guarda **datos finales**, no cachés; (2) el estado de una ejecución parcial llega a git **antes** de empezar la fase y nunca se sobrescribe por una ejecución manual parcial; (3) todo servicio externo pasa por una sola capa (límites, robots, bloqueo, métricas); (4) lo lento se resuelve con volcados, lo rápido con la API; (5) cada decisión se puede reproducir sin red (versión de esquema + bruto guardado).

### A.6 Tareas propuestas

Esfuerzo en pasos (un paso = un cambio con pruebas); prioridad P0 = pérdida de datos o trabajo hoy, P1 = fiabilidad/tiempo, P2 = mejora. Los identificadores son provisionales (`N9.81-A#`): el orden de ejecución es el de la tabla.

| ID | Prio | Qué | Por qué (medido) | Cómo se valida | Pasos | Depende de |
|---|:-:|---|---|---|:-:|---|
| A1 | P0 | **Sacar `data/cache/http` y `lecturas` de git** (`git rm --cached` en `datos`, `git_guardar` sin `-f` para esas rutas) y guardar la caché de Actions como **un solo fichero comprimido** (tar.zst) por ejecución, con la misma rama de ejecución | Hallazgos 1, 2 y 5: 127.276 ficheros en git, `Cache save failed` | Prueba: `git ls-files data/cache/http` vacío en `datos`; paso del workflow que falla si la caché no se guarda (**corregido al implementar:** `actions/cache/save` no tiene salida que comprobar; se consulta la API `actions/caches?key=` en un último paso); `validar`: `cache_fuera_de_git` (P13) en lugar de `cache_actions_ok` (la validación no ve la API de cachés) | 3 | — |
| A2 | P0 | **Caché HTTP con fecha interna** (la fecha de descarga dentro del registro) y caducidad por ella, no por `mtime`; opcional: un fichero SQLite por servicio | Hallazgo 6 (riesgo en el código) | Prueba: un fichero con `mtime` nuevo y fecha interna vieja se vuelve a pedir; medir % de aciertos de caché en la siguiente carga | 3 | A1 |
| A3 | P0 | **Manejador de TERM + punto de control**: al recibir TERM cada fase vacía sus cachés, `pipeline` sube un commit «punto de control» (solo cachés pequeñas: `musicbrainz.json` 24 MB, `etiquetas_extra.json` 16 MB) y marca la fase `en_curso`; además, subida de esas cachés cada ~30 min | Hallazgo 3: #96 perdió 5,3 h | Prueba con `SIGTERM` a un proceso de prueba; en la siguiente completa, parar a los 20 min y comprobar que la reanudación no repite las consultas | 4 | — |
| A4 | P0 | **Estado verdadero**: estado `en_curso` en git al empezar cada fase; `--fases/--desde/--solo/--fechas` no pisan una ejecución pendiente (fichero de estado aparte o fusión); salida con código propio (75) y estado `parcial` cuando se para por tiempo; el workflow lo muestra como aviso visible y no «success» silencioso. **Corregido al implementar (13-dic):** `timeout` devuelve siempre 124 si vence, así que el paso usa `timeout --preserve-status` para ver el 75 real; «fichero de estado aparte» = `data/estado_pipeline_manual.json` | Criterios 1 y 2; #93 pisó el estado | Pruebas de `pipeline`: parcial → diaria reanuda; manual no pisa; `test_workflow.py`: el paso distingue 0/75/otro | 3 | — |
| A5 | P1 | **Reloj fiable**: cron cada 6 h con comprobación barata («nada que hacer» en < 1 min) y **autorrelanzado** (`gh workflow run`) cuando una ejecución acaba en `parcial` | Hallazgo 4: retrasos de 11–17 h y sábado perdido | Medir en 2 semanas: retraso máximo entre «hay algo pendiente» y la reanudación (hoy 11–17 h) < 1 h | 2 | A4 |
| A6 | P1 | **Volcado de MusicBrainz `release-group` como índice local** para el emparejado (`workflow volcados.yml`, cola propia, resultado como asset de Release) y la API solo para lo no resuelto | Hallazgo 8: ~8.400 llamadas, 250 min; volcado estimado en 6–8 min | Muestra de 500 candidatos: coincidencia de MBID índice vs API ≥ 98 %; tiempo de `recoger` en una completa; llamadas a MusicBrainz por carga | 8 | A1, A11 |
| A7 | P1 | **Métricas de carga**: contador por servicio de llamadas reales, aciertos de caché y errores en `Navegador` y en los tres caminos que lo saltan; `data/metricas_carga.json` con histórico por ejecución y tabla en el resumen; `validar` avisa si cae el % de caché o sube el nº de llamadas | Criterio 3: hoy no se sabe cuántas llamadas hace cada fase | Prueba: la suma de llamadas por servicio coincide con el contador global; aviso con datos de ejemplo | 3 | A8 |
| A8 | P1 | **Una sola capa HTTP**: `artistas.py`, `portadas.py`, `universo.py` y `verificacion.py` pasan por `Navegador` (robots, bloqueo, candado, métricas); 5xx con retroceso exponencial y aleatoriedad en todos | A.1.7-8; criterio 4 | `grep urlopen scraper/*.py` vacío (prueba); pruebas de 429/503 también en los módulos migrados | 4 | — |
| A9 | P2 | **Solapar fases por servidor** (cubo de fichas por host, `asyncio` o hilos con semáforo global) una vez hechos A6 y A8 | Estimado 10–20 % tras volcado; hoy sin medir | Tiempo de la completa antes/después con las métricas de A7; `test_http` de ritmo sigue en verde | 6 | A6, A7, A8 |
| A10 | P1 | **Escalonar los reintentos de «no encontrado»**: a `dias_reintento_musicbrainz` se suma una dispersión fija por clave (0–`dispersion` días) | §8: 3.190 caducan juntas en pocos días | Prueba: la distribución de caducidades de 1.000 claves no concentra más del 20 % en un día | 1 | — |
| A11 | P2 | **Separar `recoger` en `leer` e `interpretar`** y poner versión de esquema en `candidatos`/`discos` | Criterios 7 y 8 | Prueba: cambiar una regla y reinterpretar sin red da el mismo resultado que la completa | 5 | A1 |
| A12 | P1 | **`candidatos.json` en trozos** (JSONL.gz por mes) y comprobación `tamano_ficheros` en `validar` (aviso al 70 % de 50 MiB, fallo al 95 %) | Hallazgo 7: 99,85 % del aviso | Prueba de `validar`; en `datos`: ningún fichero > 40 MiB | 2 | — |
| A13 | P2 | **Prototipo de DuckDB como derivado** para validar y analizar (no como fuente) y decisión escrita con medidas de consulta | A.4.4: el tamaño no mejora; la consulta sí podría | Medidas de 3 consultas de `validar` en JSON vs DuckDB | 2 | A12 |
| A14 | P2 | **Seguridad de workflows**: permisos mínimos por trabajo (quitar `pages`/`id-token` de `semanal`), acciones fijadas por SHA, valores de `workflow_run` pasados por `env` en `aviso.yml`, y limitar `Write` de Claude a una ruta | Criterio 11 | `test_workflow.py` recorre los YAML: sin `${{ github.event.* }}` dentro de `run:`, sin permisos no usados | 2 | — |
| A15 | P2 | **User-Agent con contacto** (la URL pública del repositorio) para MusicBrainz y Wikimedia | Criterio 4 | Prueba sobre la configuración | 1 | — |
| A16 | P1 | **Avisos que se ven**: `aviso.yml` y el resumen distinguen «parcial», «caché no guardada», «fuente que pasa a bloqueada»; el aviso incluye el motivo | Criterios 2 y 14 | Simulacro con un registro de ejemplo (prueba del texto del aviso) | 2 | A4 |
| A17 | P1 | **Pruebas de fallo**: TERM a mitad de fase, red caída (con cortacircuitos), dos escritores en `datos`, y análisis estático de los workflows (`actionlint`) en `Pruebas`; **no** lanzar la validación de 6–8 min con `if: always()` tras un fallo temprano | Criterio 13: dos fallos de producción no vistos | `Pruebas` falla si se reintroduce un glob sin `cache-dependency-path` | 3 | A3 |
| A18 | P2 | **Cortacircuitos de red** por servidor (tras N `ConnectionError` seguidos, caído toda la ejecución) | A.3 «Sin red» | Prueba con un servidor simulado que no responde: la fase termina `parcial` en < 2 min | 2 | A4, A8 |
| A19 | P1 | **Regenerar la web sin esperar a la carga**: `publicar.yml` ejecuta `scraper.web` completo (6–15 s medido) en vez de solo `--previa` | A.1.4: la fase `web` espera hasta 5,5 h en la cola `datos` | Un cambio en el generador llega a Pages en < 10 min con una carga en curso | 2 | — |
| A20 | P2 | **Medir el volcado de Discogs `masters`** (609 MB gz) como fuente de estilos para los discos sin subgénero | A.4.1; 1.824 discos sin subgénero (primer pase) | Cobertura y precisión frente a las 479 etiquetas con subgénero y la muestra revisada (regla: debe superar 88 % / 56 %) | 5 | A6 |
| A21 | P2 | **Constantes a `data/config.yaml`** (reintentos y esperas de `http.py`, `CADUCIDAD_DIAS`, reintentos de git) y prueba que busca URLs de API en el código | Criterio 15 | La prueba de búsqueda automática pasa | 2 | — |
| A22 | P2 | **Detectar caída de una fuente** (items frente a la media de las últimas 4 lecturas) y avisar | A.3 «Cambio de formato» | Prueba con lecturas de ejemplo | 2 | A7 |

**Estado de implementación (N9.84, 13-dic; código y pruebas en `tests/test_persistencia.py` y `tests/test_workflow.py`, sin carga real todavía):** A1, A2, A3 (salvo registrar vaciadores en `recoger`/`musicbrainz`), A4, A15, A16, A17 (TERM real, dos escritores, glob de `setup-python`), A19 (confirmado: `pruebas.yml` ya ejecuta `scraper.web` completo con los mismos datos), A21 (constantes de `http.py` y `pipeline.py`; las direcciones de API de otros módulos siguen en su código) hechos. A12: solo la comprobación `tamano_ficheros` (P12); `candidatos.json` sigue en un solo fichero (hoy fallaría al 95 %: lo parte la tarea de `recoger`). Pendientes: A5–A11, A13, A14 (parcial: `aviso.yml` ya pasa el evento por `env`), A18, A20, A22. **Efecto en la primera carga tras el cambio:** el primer `git_guardar` saca de `datos` las 127.276 páginas (un commit de borrado grande) y, como la caché de Actions antigua no se puede reutilizar (clave y formato nuevos), esa carga empieza en frío.

Orden recomendado: A1 → A4 → A3 → A2 → A19 → A12 → A5 → A8 → A7 → A10 → A16 → A17 → A6 → resto. Las cuatro primeras (A1, A4, A3, A2) quitan los fallos que hoy pierden trabajo; A6 es la que cambia el tiempo de la completa.

### A.7 Lo que queda sin medir

- Tiempo real de `git add -A -f` sobre 147.000 ficheros en cada cierre de fase y su parte en el tiempo de las fases cortas (sin medir).
- Cuántas de las 7.027 búsquedas «no encontrado» de MusicBrainz son errores de emparejado y cuántas discos que no están (requiere A6).
- Tiempo y memoria de leer el volcado `release-group` entero en Actions (medido solo con 20 MB: 16.600 registros/s; el total y el nº de registros son extrapolados).
- Descarga y lectura de Discogs `masters`; coincidencia con nuestros discos.
- Efecto real del `mtime` en la caché HTTP (hallazgo 6): habría que comparar páginas servidas desde caché con la web real en una recogida semanal.
- Qué parte de las 30 ejecuciones «cancelled» son cancelaciones manuales y cuáles sustituciones de la cola.
- Si la caché de Actions dejó de guardar exactamente entre #89 (8-dic) y #93 (11-dic): no se puede acotar sin los registros de #90–#92 (solo se vio que «guardó» en 1 s o 8 s).
- Si `universo.yml` y `semanal.yml` han chocado alguna vez al empujar a `datos`.
- Consumo de la cuota de la API de GitHub (`GITHUB_TOKEN`) y límites actuales de cada documentación (marcados «sin verificar hoy»).
- Historial real de `datos` por commit (la copia es superficial; el recuento de 745 commits sí está medido).

<!-- fin N9.81-A -->

## N9.81-B. Fases recoger, enriquecer, criticas y busqueda_inversa

Autor: línea D, 12-dic-2026. Método: leído el código entero de `scraper/recoger.py`, `lectores.py`, `musicbrainz.py`, `radar.py`, `bandcamp.py`, `enriquecer.py`, `resenas.py`,
`criticas_wikipedia.py`, `busqueda_inversa.py`, `http.py`, `pipeline.py` y `data/config.yaml`; medido con los datos de la rama `datos` (carga del 8-dic, #89) y con
`cProfile`; servicios comprobados hoy con su documentación (lo que no se pudo abrir va marcado «no verificado hoy»). Cada cifra: **medido** (cómo) o **sin medir**.

### B.0 Correcciones al primer pase y hallazgos que cruzan las cuatro fases

**Correcciones (con evidencia):**
1. «Un solo hilo en enriquecer» (§5 bis): el código tiene 1 por defecto, pero `data/config.yaml → peticiones.hilos_enriquecer` vale **6** (y `hilos_fuentes: 6`, `hilos_musicbrainz: 4`). El cuello de botella de TheAudioDB no es el hilo sino el intervalo de 2,2 s por servidor (30/min, su límite): más hilos no lo acortan. (Medido: lectura de config.)
2. «Consultas a MusicBrainz = 502 llamadas reales» (§5 bis) **no es fiable**: `MusicBrainz.consultas` y `Extras.consultas[...]` se suman también cuando la respuesta sale de la caché HTTP de 20 h (`Navegador.get` devuelve `desde_cache=True` y el contador no lo mira). Las llamadas reales solo las cuenta `nav.peticiones` (global, 15.044 en #89; sin separar por servidor, y no cuenta la lectura de `robots.txt`). Los números «745 Deezer, 1.205 TheAudioDB…» son «peticiones que llegaron a la capa HTTP», no llamadas a la red. (Medido: lectura de `http.py`, `musicbrainz.py`, `enriquecer.py`.)
3. «Menciones emparejadas tarda 15 min por O(n²)»: **confirmado y localizado** (B.1.4): el índice por primera palabra del artista se construye y **no se usa**; cada mención recorre los 17.908 discos normalizando dos textos por disco. Medido con `cProfile`: 98 % del tiempo está en `util.normalizar` (1.345.304 llamadas para solo 60 menciones). Una versión con textos normalizados una vez y un índice por palabra tarda **0,1 s** para las 4.955 menciones (frente a 10–12 min) y da las mismas parejas en la muestra de 400 comprobada (236 = 236).
4. «Caduca todo a la vez» (§8): no solo MusicBrainz. Las críticas de Wikipedia también: 872 artículos leídos el 7-dic y 525 el 4-dic (medido en `criticas_wikipedia.json`) con `refrescar_dias: 14` ⇒ otra oleada de ~1.400 lecturas a 2 s (≈ 45 min) el 18–21 dic.
5. La «reanudación» tras la parada de 320 min depende de la caché HTTP (`cache_horas: 20`), pero la ejecución diaria es 24 h después (04:47 UTC): lo pedido a MusicBrainz a las ~06:30 ya ha caducado (≈ 22 h). Es inferencia sobre `http.py` y `semanal.yml` (la #97 lo confirmará); `musicbrainz.json` no entra en la caché de Actions (solo `data/cache/http` y `data/cache/lecturas`), así que una parada a mitad de la fase pierde también esas búsquedas.

**Hallazgos graves nuevos (comprobados en el código y en los datos):**
- **G1. Cinco de las 17 revistas de la búsqueda inversa nunca se consultan.** `busqueda_inversa.py` exige `f["familia"] in d["familias"]`, pero `bluesblast`, `bluesrockreview`, `quietus`, `louderthanwar` y `psychedelicbaby` tienen `familia: todas` y `recoger` quita `todas` de las familias de cada disco (0 de 17.908 discos la llevan). Consecuencia: **los 915 discos de blues no tienen ninguna revista en la búsqueda inversa** (las dos revistas de blues son justo dos de las cinco). Medido (script sobre `candidatos.json` y `fuentes.yaml`).
- **G2. La búsqueda inversa se estanca en los mismos 250 discos.** `elegir_discos` toma los 250 primeros por nº de fuentes **antes** de mirar la caché; lo ya preguntado y no encontrado ocupa su plaza 30 días (`reintento_dias`), así que los siguientes discos no se llegan a preguntar. Hoy hay **1.441 elegibles** y solo 250 entran; los 250 primeros suponen 544 consultas de las 2.893 que harían falta (medido con la función real sobre los datos). Además `if consultas >= maximo: break` va antes de reponer lo ya hallado: al llegar al tope, los discos que quedan **pierden** su reseña ya encontrada (recoger reconstruye las reseñas cada vez). Con 544 consultas no se alcanza el tope de 1.500, pero G1 corregido lo acerca.
- **G3. Un error pasajero cuesta 30 días.** En la búsqueda inversa cualquier excepción (incluido un corte de red) se guarda como `{"url": None, "error": True}` con fecha de hoy y no se reintenta hasta `reintento_dias`; y las webs que no son WordPress (404) se vuelven a preguntar cada 30 días disco por disco. Falta distinguir «no hay reseña» de «no se pudo preguntar».
- **G4. Escritura no atómica de las salidas principales.** `recoger._escribir` (`candidatos.json`, `descartados.json`, `estado_fuentes.json`, `listas_anuales.json`) y `enriquecer.main` (`candidatos.json`, `estado_fuentes.json`) usan `open(...,"w")`; solo las cachés y `criticas`/`busqueda_inversa` usan `guardar_json` (atómico). Un corte (la parada de 320 min usa SIGTERM) durante esos 52 MB deja el JSON truncado y todas las fases siguientes fallan. Medido: `candidatos.json` 52,3 MB.
- **G5. Si una fuente se bloquea a mitad de lectura, se pierde lo ya leído de esa fuente.** `leer_fuente` sustituye el resultado por `ResultadoFuente(..., "bloqueada")` sin items (lo leído antes se descarta). Es seguro respecto a la regla (parar y avisar) pero tira trabajo y datos; podría conservar lo leído y marcar «parcial».
- **G6. Identificación ante los servicios.** `User-Agent` de MusicBrainz = `music-release-tracker/0.1 ( generic research client )` y el de las webs `Mozilla/5.0 (compatible; music-release-tracker/0.1)`: sin contacto. MusicBrainz, ListenBrainz y la política de la Fundación Wikimedia (hoy) exigen un User-Agent **con datos de contacto** (correo o URL) y avisan de que pueden bloquear sin aviso; Wikimedia además recomienda la palabra «bot». La regla del usuario prohíbe datos personales: sirve la URL pública del proyecto (no es dato personal). Necesita OK del usuario antes de cambiarlo.
- **G7. `robots.txt` falla abierto.** `_permitido` trata cualquier respuesta distinta de 200, un error de red o una página HTML como «todo permitido» y no guarda el `robots.txt` en disco (se vuelve a pedir en cada ejecución por dominio). Un 5xx o un 403 del propio `robots.txt` deberían tratarse como «no leer» (criterio de RFC 9309 para 5xx). Sin medir cuántas webs lo sufren.
- **G8. La lectura de fuentes tiene un camino crítico de un solo hilo: `radar_deezer`.** 10.348 de las 13.265 páginas guardadas en `data/cache/lecturas` (78 %) son del radar de Deezer (1 petición por artista, todas en serie dentro de una fuente) y suponen casi todo el «63 min de leer fuentes» de #89. Los otros 6 hilos de `hilos_fuentes` terminan antes y esperan. (Medido: suma de `paginas` por fuente.)
- **G9. Dos copias de lo mismo en MusicBrainz.** Cada respuesta de `musicbrainz.org` se guarda dos veces: `data/cache/musicbrainz.json` (24 MB, 22.268 búsquedas y 11.503 artistas) y un fichero por URL en `data/cache/http` (el primer pase cuenta 127.357 ficheros HTTP en `datos`). La caché de MusicBrainz sola ya evita la llamada; la HTTP añade peso a git sin ganancia para esas URLs. (Medido en la caché JSON; el recuento de ficheros HTTP viene del primer pase y no se ha repetido: `--excluir=data/cache/http/`.)

Radiografía de `data/cache/musicbrainz.json` (medido, 12-dic): 22.268 búsquedas (`rg:`): 15.231 encontradas (68 %), 7.027 «no encontrado» (32 %) y 10 vacías; 11.503 artistas (`art:`); 1.118 discos encontrados **sin completar** (sin `release`: sellos/idioma/pistas/enlaces; son los de fuente mixta, se completan solo si pasan el filtro de género) y 1.541 completados **sin idioma**. Edades de los «no encontrado»: 159 de 4 d, 3.190 de 5 d, 654 de 6 d, 353 de 7 d, 574 de 8 d y 2.097 de 13 d. Con `dias_reintento_musicbrainz: 10`, **2.097 ya están caducados y los otros 4.930 caducan entre el 14 y el 20-dic**: ≈ 7.000 búsquedas (1 llamada, 2 si el artista tiene 2 palabras o más) ≈ 7.000–12.000 llamadas ≥ 1,1 s ⇒ **2,1 a 3,7 h** de pura espera en la próxima recogida completa (estimación sobre datos medidos; sin medir en ejecución).

---

### B.1 Fase `recoger` (`scraper.recoger`, 662 líneas + `lectores.py` + `radar.py` + `musicbrainz.py` + `bandcamp.py`)

**Negocio.** Es la entrada de todo: decide **qué discos existen para la web**. Cubre las decisiones de producto «solo discos en inglés, de las familias elegidas, álbumes (no EP ni reediciones), dentro de la ventana» y «cada disco enlaza a todas las fuentes que lo mencionan». Todo lo que no entra aquí no aparece nunca (hecho medido el 8-dic: ~15-20 % de los descartados por «fuente mixta y sin subgénero» eran de nuestros géneros).

**Entradas.** `data/fuentes.yaml` (81 entradas; 75 en `estado_fuentes.json`, 72 activas), `data/config.yaml` (`ventana`, `recogida`, `reglas`, `peticiones`, `enriquecimiento`), `data/taxonomia.yaml`, `data/mapeo_etiquetas.csv`, `data/candidatos.json` y `data/discos.json` anteriores (`previos`: se conservan `subgeneros` y `detectado`), `data/descartados.json` y `data/listas_anuales.json` anteriores (fusión), `data/cache/{musicbrainz,bandcamp,radar_deezer}.json`, `data/cache/lecturas/<fuente>.json`, `data/cache/http/*.json`, `data/estado_fuentes.json` anterior (para el reintento de fuentes que dan 0).
**Salidas.** `data/candidatos.json` (lista de discos: `id, artista, titulo, fecha, fecha_exacta, fecha_origen, estado, sello, familias, subgeneros, etiquetas_originales, descripciones, etiquetas_musicbrainz_bandcamp, portada, pistas, tipo, tipo_verificado, idioma, fuentes[], resenas[], enlaces{}, mbid, mbid_artistas, requiere_subgenero, primera_mencion, detectado`), `data/descartados.json` (`artista, titulo, motivo, fuentes, fecha, familia`), `data/estado_fuentes.json` (por fuente: estado `ok|vacia|bloqueada|prohibida|error`, detalle, páginas, items; más `musicbrainz`, `bandcamp`, `peticiones`, `hosts_bloqueados`, `menciones`), `data/listas_anuales.json`, y las cachés. Medido (8-dic): 75 fuentes (69 ok, 3 vacías: `whiskeyriff`, `glide`, `blabbermouth`; 2 prohibidas por robots: `heavyharmonies`, `hh_mejores`; 1 bloqueada: `paste_mejores`, `cf-mitigated: challenge`); 50.249 items en las lecturas guardadas; 17.908 candidatos; 4.955 menciones; 15.044 peticiones HTTP.

**Servicios externos y límites vigentes** (comprobado hoy en su documentación salvo donde se dice):
| Servicio | Uso en la fase | Límite documentado | Configurado | Nota |
|---|---|---|---|---|
| MusicBrainz API | búsqueda de release-group (hasta 2 por disco), `release?release-group=` (sellos, idioma, enlaces), `artist/` (géneros, enlaces), radar por fechas | 1 petición/s de media por IP; 503 al pasarse; User-Agent con contacto obligatorio (conocimiento de su política; la página de límites devolvió 503 hoy: **no verificado hoy**) | 1,1 s por servidor, 5 reintentos en 503 | G6: User-Agent sin contacto |
| Volcados de MusicBrainz | no se usan | existen en `data.metabrainz.org/pub/musicbrainz/data/json-dumps/`; el último directorio hoy es `20261209-001001` (**verificado hoy**); tamaños de `release-group` y `artist` (~1 y ~2 GB) vienen del primer pase, no verificados hoy | — | ver «Alternativas» |
| Deezer API | radar por artista (`search/artist`, `artist/{id}/albums`, `/related`) | su página de guías no publica cuota (la cifra «50 por 5 s» del config no se pudo verificar hoy); prohíbe guardar audio, no metadatos | 0,25 s (4/s) | solo se guardan enlaces, portadas y metadatos |
| ListenBrainz | radar `fresh-releases` por semana | **verificado hoy:** «nunca más de una llamada por segundo» por aplicación, cabeceras `X-RateLimit-*`, 429 al pasarse, User-Agent con contacto | 1,0 s | exacto en el límite; sin margen |
| Bandcamp | páginas de disco ya conocidas (JSON-LD) | **robots.txt verificado hoy:** prohíbe `/search`, `/api/`, `/stream`, `/tools`…; sin `crawl-delay` para `*` | 4,0 s, tope 600 páginas/ejecución | se cumple: nunca se busca |
| Wikipedia (`en.wikipedia.org`) | fuente `wikipedia` (listas de álbumes del año) | robots.txt **verificado hoy:** `Disallow: /w/` y `/wiki/Special:`; no hay regla para `/wiki/Título?action=raw`; sin `crawl-delay`; política de User-Agent con contacto | 2,0 s | G6 |
| ~72 fuentes de reseñas, calendarios, listas | RSS o HTML | cada una su `robots.txt`; el código lo consulta por dominio y respeta `Disallow` (G7: falla abierto) | 2,0 s por defecto, 4 s Bandcamp | `heavyharmonies` lo prohíbe: no se lee; AOTY, AllMusic, RYM, Paste, Under the Radar: desafío anti-bots de Cloudflare (no consta lectura de su `robots.txt`), no se intenta saltar |

**Algoritmo paso a paso** (`recoger.main`):
1. **Ventana** (O(1)): `desde = min(hoy − meses_atras, 1-ene del menor de anios_completos)` = 2025-01-01; `hasta = hoy + 6 meses`; en incremental `lectura_desde = hoy − 21 días`; si no, `desde − margen_dias`.
2. **Leer fuentes** (`ThreadPoolExecutor(hilos_fuentes=6)`; coste = Σ páginas × intervalo de su servidor, repartido entre hilos): por fuente, `_huella(cfg, lectura_desde, VERSION_LECTURA)`; si `data/cache/lecturas/<id>.json` tiene la misma huella, estado `ok` y menos de 30 h, se reutiliza; si no, `leer_fuente` (lectores `texto`, `rss`, `sonda`, `radar_musicbrainz`, `radar_deezer`, `radar_listenbrainz`) y se guarda **al momento** (atómico). Un fallo inesperado se convierte en estado `error` sin tumbar la recogida. Después, una sola pasada de **reintento** para las fuentes que salen `vacia`/`error` cuando la recogida anterior tenía items (no reintenta `bloqueada`, bien).
3. **Limpiar y agrupar** (O(items)): listas de fin de año → `listas_anuales`; titulares sin disco (`mencion`) aparte; reglas de `config.reglas` por regex (`no_es_disco`, `artista_generico`, `titulo_homonimo`, `pistas_en_texto`); agrupa por `clave(artista, titulo)` = `normalizar(a)|normalizar(t)` (dos `normalizar` por item). Marca `ep_fuente`, `reedicion_fuente`, fechas de lanzamiento/publicación y descarta ya por motivo de fuente.
4. **MusicBrainz** (`enriquecer_mb`, `ThreadPoolExecutor(hilos_musicbrainz=4)`, pero el candado por servidor lo deja en 1 petición cada 1,1 s): para fuentes solo «mixtas» se filtra antes por la descripción (`descripcion_ajena`); luego `buscar()` → caché `rg:<artista>|<título>` (si es «no_encontrado», solo se reintenta a los 10 días) o `_buscar`: una consulta Lucene `releasegroup:"…" AND artist:"…"` (limit 8) y, si no hay pareja y el artista tiene 2+ palabras, una segunda por título y apellido; elección `_elegir` con `similitud` (difflib) ≥ 0,86 en título y artista, `p = 0,6·t + 0,4·a` + bonus por tipo; `intercambiable` repite con artista/título invertidos. `completar()` añade una llamada más (`release?...limit=50`) para sellos, pistas, idioma, enlaces y portada, **solo** si el disco no es de fuente mixta o pasa el filtro de género por las etiquetas del artista (llamada `artist/` extra, hasta 2 por disco, sin caducidad). Guarda `musicbrainz.json` cada 50 discos. Coste por disco sin caché: 1 a 4 llamadas ⇒ ≈ 1,1–4,4 s de espera.
5. **Reglas finales** (O(candidatos)): fecha (MusicBrainz exacta > fuente > MusicBrainz aproximada > reseña), descarta por ventana, «no es nuevo» (MusicBrainz lo fecha antes de `desde`), EP/single, tipos secundarios excluidos, EP probable por pistas (≤ 6), idioma ≠ `eng` (si `idioma_desconocido: descartar`), y `_disco()` construye el registro (nombre a mostrar sin MAYÚSCULAS, sello, enlaces, Bandcamp si hay enlace: máx. 600 páginas, 4 s cada una).
6. **Menciones** (titulares sin artista/título claros): para cada una busca un disco cuyo artista y título normalizados aparecen enteros en el titular. **O(M·N)** con M = 4.955 menciones y N = 17.908 discos y 2 `normalizar` por par: ver B.1.4.
7. **Fusión** (`--incremental` o `--fusionar`): `_fusionar` conserva los discos anteriores aún en ventana y suma sus fuentes y reseñas; `fusionar_descartados` conserva los descartes de fuentes no releídas; `listas_anuales` se suman. Escribe `candidatos.json`, `descartados.json`, `estado_fuentes.json`.

**B.1.4 Por qué «Menciones emparejadas» tarda ~15 min sin llamadas (medido).** Script de medición de una sola vez, no guardado en el repositorio (`cProfile` sobre `data/candidatos.json` + menciones de `data/cache/lecturas/*.json`): 60 menciones = 7,7 s sin `cProfile` (30,2 s con él); 400 menciones = 58,5 s ⇒ **4.955 menciones ≈ 10,6–12,1 min** (en el registro de #89, con 4.824 menciones y un corredor más lento: 15 min). El generador `(x for lista in indice.values() for x in lista)` recorre todos los discos; `indice` (por primera palabra del artista) se construye en la línea anterior y no se usa. Para cada par se llama a `normalizar` dos veces: 1.345.304 llamadas en 60 menciones, 28,7 s de los 30,2 s (95 %) dentro de `normalizar` (`limpiar`, `sin_acentos`, 6 `re.sub`). Solución medida: normalizar cada disco **una vez** y buscar por palabras del titular: **0,10 s** para todas las menciones (×6.000), mismas parejas en la muestra de 400 (236 de 400). Matiz: el código actual devuelve el *primer* disco que encaja; con el índice puede ser otro si hay dos discos que encajan (raro; conviene elegir el de nombre más largo). Con los datos de hoy la versión rápida empareja 2.129 de 4.955 (en #89: 1.561 de 4.824; las menciones y los candidatos no son los mismos; la versión antigua completa no se ejecutó entera, solo 400).

**Concurrencia.** Tres capas: hilos de fuentes (6), hilos de MusicBrainz (4) y los hilos del radar de MusicBrainz (`hilos: 4` dentro del lector). El candado por servidor de `Navegador._esperar` serializa el **inicio** de las peticiones al mismo servidor (correcto y comprobado por `tests/test_http.py::test_ritmo_con_hilos_nunca_baja_del_intervalo`); los hilos solo ocultan latencia. Las fases no se solapan entre sí aunque usen servidores distintos. `Navegador.peticiones += 1` y `hosts_bloqueados` no están protegidos por candado (carreras pequeñas: contadores aproximados, sin riesgo para datos).

**Caché, idempotencia y reanudación.** Cuatro niveles: HTTP por URL (20 h, solo respuestas 200, se descarta una página de verificación guardada), lecturas por fuente (30 h, con huella de la definición y de `VERSION_LECTURA`: cambiar un lector invalida solo si se sube el número), `musicbrainz.json` (encontrados sin caducidad; no encontrados 10 d; artistas sin caducidad) y `bandcamp.json`. Idempotente: relanzar con las mismas cachés da el mismo resultado; `--incremental` + `_fusionar` hace que releer no pierda discos. Reanudación: dentro de la fase solo valen las lecturas (se guardan al momento) y `musicbrainz.json` (cada 50 discos); **ni una ni otra suben a git hasta el final de la fase** (`git_guardar`) y la caché de Actions solo guarda `http` y `lecturas` (hallazgo 5 de B.0). El **estado por registro** no existe: no hay cola de reintentos por disco.

**Escenarios** (✔ comprobado en código o prueba existente; ✘ hueco):
- Nominal ✔ `tests/test_extremo_a_extremo.py::test_cadena_completa`; relanzar reutiliza lo leído ✔ `test_relanzar_reutiliza_lo_leido`.
- Fuente caída / error de red: `ConnectionError` por página se anota y se sigue (texto) o cae a estado `error` (rss); ✔ reintento si antes tenía items. ✘ (G5) lo leído antes del fallo se pierde.
- Captcha o bloqueo (`403/401/429`, cabecera `cf-mitigated`, títulos «Just a moment…», sgcaptcha): la web se marca en `hosts_bloqueados` y no se vuelve a pedir en la ejecución; queda en `estado_fuentes.json` y se arrastra a las lecturas parciales ✔ `tests/test_http.py` (4 pruebas). No hay aviso activo fuera de `validar` (sin medir si el aviso llega al usuario).
- 429: espera `Retry-After` (≤ 120 s) y reintenta 2 veces; luego se trata como bloqueo ✔.
- 503 de MusicBrainz: 5 reintentos con espera 3·n s ✔; después `_json` devuelve `None`, la búsqueda **no se guarda** (bien) y el disco queda sin identificar en esa ejecución.
- Formato cambiado: la fuente sale `vacia` con diagnóstico (`vacía: HTTP 200, N bytes, N entradas, K sin patrón`) ✔ `tests/test_fuente_vacia_detalle.py`; `validar` lo señala. Sin medir cuántas fuentes tienen patrón roto sin dar 0 items (cambio parcial no se detecta).
- Sin red: todas las fuentes `error`; con caché de 30 h vuelve lo guardado. El reintento solo salta si antes tenía items.
- Esquina: fecha sin año (`parse_fecha` elige el año más cercano a hoy), fecha MusicBrainz parcial (`2026` → aproximada), disco homónimo con fecha antigua (regla de «debut homónimo»), artista en MAYÚSCULAS, colaboraciones («&», «feat.»: sin separar en la búsqueda de MusicBrainz, solo en Deezer).
- Fecha futura: se acepta hasta `hasta` (6 meses) ✔.
- Corte a mitad: ver G4 y reanudación.

**Rendimiento medido** (registro de #89, 8-dic; los de #96 son del primer pase): leer fuentes **63 min** (15.044 peticiones; 78 % de las páginas son `radar_deezer`, G8); MusicBrainz 14 min con la caché casi llena y **250 min en #96** con 8.409 llamadas (oleada de «no encontrado» caducados); menciones 15 min. `musicbrainz.json`: cargar 0,36 s, guardar 0,17 s (24 MB) ⇒ el punto de control cada 50 discos cuesta ≈ 75 s en toda una carga de 21.839 discos: **no es un cuello de botella** y se puede adelantar a cada 25 sin coste apreciable. Total aportado por cada espera en #89: lectura 63 + MB 14 + menciones 15 = 92 min de los ~162 de la carga.

**Tolerancia a fallos.** Buena a nivel de fuente (aislada, reintentada una vez, con diagnóstico), floja a nivel de fase (G4, G5, parada de 320 min sin punto de control en git) y de identidad (G6, G7). No hay alerta activa si una fuente que daba items pasa a 0 y el reintento también falla más allá del estado en `docs/validacion.md`.

**Configuración y lo que está en el código.** Todo lo de ritmo, ventana, reglas y fuentes está en `data/config.yaml`/`fuentes.yaml` ✔. Escrito en el código y no debería: `NUMEROS` (palabras → números), el umbral 0,6/0,4 de `_elegir` y los bonus por tipo (0,02 / 0,01), `TOPE = 500` y `POR_PAGINA = 100` del radar (límites de MusicBrainz), `limit=8`/`limit=50` en las consultas, `limit=50` de Deezer (los discos de un artista con más de 50 álbumes se cortan), `CADUCIDAD_DIAS = 3` del orquestador, el nº de reintentos de red (2) y su espera (5·n s), `120` s máximo de `Retry-After`, la lista de servicios de `_servicio()` y el tamaño de `frase` (60/280). Sin medir cuántas decisiones cambian si se mueven.

**Librerías y alternativas.**
- **Menciones:** índice por palabras (medido: 0,1 s) o `pyahocorasick`/regex alternada; sin dependencia nueva alcanza el diccionario por palabra.
- **Identificación en MusicBrainz:** (a) volcado JSON de `release-group` (el último de hoy es de 9-dic): emparejar en local los ~22.000 pares con `normalizar` y el mismo `_elegir`, y llamar a la API solo para los que no estén y para `completar` (el volcado de release-group no trae sellos ni idioma: eso sigue siendo `release?release-group=`). Ganancia estimada: las ~7.000 búsquedas de «no encontrado» caducadas y las ~8.000 nuevas por candidato dejan de usar la API (≈ 2–4 h → minutos), a cambio de bajar y descomprimir ~1 GB (tamaño no verificado hoy) en Actions; (b) servidor de búsqueda local `musicbrainz-docker`: exacto pero pesa decenas de GB: descartado; (c) `musicbrainzngs`: no ayuda al límite de 1/s. Sin medir la parte de los «no encontrados» que sí existen en MusicBrainz (hipótesis abierta en §8).
- **HTTP:** `requests` síncrono + candado por servidor; `httpx`/`aiohttp` con asyncio y cubo de fichas por servidor permitirían solapar servidores distintos (ahora, `radar_deezer` espera aunque MusicBrainz esté libre) sin cambiar los intervalos; ganancia posible: el camino crítico pasa de la suma al mayor (63 → ~43 min si Deezer se pasa a 4 hilos reales; **sin medir** el aumento real). Peticiones condicionales (`ETag`/`If-Modified-Since`): en RSS de WordPress reducirían bytes, no peticiones: sin medir.
- **Lectores:** `feedparser` para RSS (hoy `BeautifulSoup(…, "xml")`); no cambia peticiones. `selectolax`/`lxml` en vez de `html_a_texto` + regex: solo velocidad de cálculo (sin medir; el cálculo de lectura es pequeño frente a la espera).
- **Dedupe de nombres:** `rapidfuzz` en lugar de `difflib.SequenceMatcher` en `similitud` (10–100× más rápido, sin medir aquí): hoy `similitud` aparece solo ~8 veces por búsqueda; no es cuello de botella.

**Estado del arte.** MusicBrainz Picard, beets y Lidarr usan el servicio web con 1 petición/s y caché local; Lidarr/Headphones usan además una réplica propia (`LidarrAPI.Metadata`) para no depender del límite. Para «novedades por fecha» la técnica del radar (`firstreleasedate:[a TO b]`, troceando) es la misma que usa la integración de Home Assistant citada en `radar.py`. El enfoque «volcado + actualización por API» (réplica ligera) es el habitual cuando hay decenas de miles de consultas.

**Mejoras propuestas / Tareas propuestas (recoger).**
| # | Qué | Por qué | Cómo se valida | Pasos | Dependencias |
|---|---|---|---|---:|---|
| R1 | Menciones con textos normalizados una vez e índice por palabra | 10–15 min de cálculo sin llamadas; medido 0,1 s | prueba nueva: mismas parejas que la función antigua en una muestra de 400; `recoger` completa baja ≥ 10 min | 1 | ninguna |
| R2 | `_escribir` y `enriquecer` escriben con `guardar_json` (atómico) | G4: un SIGTERM puede dejar `candidatos.json` truncado | prueba que corta la escritura y comprueba que queda el fichero anterior (como `test_guardar_json_es_atomico`) | 1 | ninguna |
| R3 | Reintentos de «no encontrado» escalonados: caducidad = `dias + hash(clave) % dias` y re-encolar solo los de fecha reciente | oleada de ~7.000 búsquedas en una semana (2–4 h) | simulación: reparto de caducidades a lo largo de 10 días ≤ 800/día; test sobre `buscar()` | 1 | ninguna |
| R4 | Punto de control dentro de la fase: subir `musicbrainz.json` y `lecturas` con `git_guardar` o `cache/save` al parar (y aviso en rojo, no «success», si se paró dentro de una fase) | el hallazgo 6 del primer pase y B.0-5 | prueba de `pipeline` con un `SIGTERM` simulado: la siguiente ejecución continúa en la misma fase | 2 | tarea de la sección A (estado de ejecución) |
| R5 | Identificación local con el volcado de `release-group` y la API solo para lo que falte | 2–4 h → minutos por oleada | medir en Actions: nº de pares resueltos en local frente a API y exactitud contra los 15.231 ya encontrados | 4 | R3 (medir antes); espacio y tiempo de descarga |
| R6 | `radar_deezer` con hilos propios (4) y/o aumentar el ritmo hasta el límite de Deezer, tras verificar la cuota | G8: camino crítico de 43–63 min | medir tiempo de la fuente antes/después en el registro de la Action; sin 429 | 2 | verificar cuota de Deezer en `developers.deezer.com` |
| R7 | Conservar lo leído cuando una fuente se bloquea a mitad (estado `parcial`) | G5 | prueba con servidor simulado que da 403 en la página 3 | 1 | ninguna |
| R8 | `User-Agent` con la URL pública del proyecto y la palabra «bot» (si el usuario lo acepta) | G6: política de MusicBrainz, ListenBrainz y Wikimedia | prueba de configuración: UA contiene una URL; `validar` lo comprueba | 1 | **OK del usuario** |
| R9 | `robots.txt`: guardar en disco con caducidad de 24 h y tratar 5xx/401/403 como «no leer» | G7 | prueba con `robots.txt` simulado 503 y 403 | 1 | ninguna |
| R10 | Contadores honestos: `llamadas_reales` frente a `desde_cache` por servidor, en `estado_fuentes.json` | B.0-2: hoy no se distingue | `validar` lee el contador; prueba con caché simulada | 1 | ninguna |
| R11 | Quitar la doble caché de MusicBrainz: no guardar en `cache/http` las URLs de `musicbrainz.org/ws/2/` | G9: menos ficheros en git | prueba: tras `buscar()` no hay fichero HTTP nuevo | 1 | R5 opcional |
| R12 | Mover a `config.yaml` lo que está en el código (pesos de `_elegir`, límites de página, reintentos de red) | regla «todo configurable» | prueba que lee los valores de config | 1 | ninguna |

---

### B.2 Fase `enriquecer` (`scraper.enriquecer`, 471 líneas + `resenas.py`)

**Negocio.** Completa cada candidato con lo que hace falta para mostrarlo y clasificarlo: **enlace, tipo, portada, pistas y reproductor de 30 s** (Deezer, a todos), **reseñas completas de agregadores** (AnyDecentMusic), **sello y fecha exacta** (ficha de Deezer), **comprobación de que el enlace de Tidal sigue vivo**, y, **solo a los que siguen sin subgénero útil**, **etiquetas extra** (Wikidata, Discogs, Last.fm, TheAudioDB, géneros de Deezer, iTunes apagado) para que `clasificar` pueda darles subgénero. Decisión de producto: el 37 % de los discos tenía enlace directo de Tidal, la portada es obligatoria en la ficha, y «sin subgénero» no se muestra en las listas por género.

**Entradas.** `data/candidatos.json` (52 MB), `data/cache/musicbrainz.json` (artistas y enlaces), `data/cache/etiquetas_extra.json` (16 MB: `dz:` 18.016, `dzc:` 13.556, `dza:` 7.209, `tadb:` 3.501, `dga:` 1.402, `dg:` 1.191, `it:` 952, `tidal:` 825, `wd:` 777, `wdl:` 245; medido), `data/taxonomia.yaml`, `data/mapeo_etiquetas.csv`, `data/fuentes.yaml` (roles), `config.enriquecimiento` y los secretos opcionales `DISCOGS_TOKEN` y `LASTFM_KEY`.
**Salidas.** `candidatos.json` reescrito con `deezer{}`, `canciones[]`, `enlaces.{deezer,tidal,apple}`, `portada` (+ `portada_origen`), `pistas`, `sello` (+ `sello_origen`), `fecha`/`fecha_exacta`/`fecha_origen`, `resenas` fusionadas, `etiquetas_extra[{etiqueta, origen}]`; `estado_fuentes.json → etiquetas_extra{discos_sin_subgenero, con_subgenero_tras_extra, consultas, bloqueos, lastfm_sin_clave}`; la caché `etiquetas_extra.json`.

**Servicios y límites.**
| Servicio | Llamadas por disco | Límite documentado | Configurado | Observaciones |
|---|---|---|---|---|
| Deezer | `search/album` (1–3), `album/{id}/tracks`, `album/{id}` | cuota no publicada en su página de guías (no verificado hoy); 4/s configurado | 0,25 s | encontrado = para siempre; no encontrado = 7 d o al llegar la fecha de salida |
| TheAudioDB | `search.php?s=` por artista | **verificado hoy:** gratis 30/min (429 si se pasa, espera 1 min), premium 8 USD/mes; la página **no dice** si la clave de prueba `123` vale para una web pública | 2,2 s (27/min), tope 1.200/carga | el tope se alcanzó en #89 (1.205): quedan artistas sin consultar |
| Discogs | `releases/{id}` o `masters/{id}` o `artists/{id}/releases` | 25/min sin token, 60/min con token, User-Agent obligatorio (resultado de búsqueda; su página oficial devolvió 403 hoy: no verificado en origen) | 2,5 s | `401` medido el 8-dic sin token |
| Wikidata | `Special:EntityData/Q.json` + 1 llamada `wbgetentities` por etiqueta de género (hasta 12) | etiqueta de MediaWiki: en serie, sin límite duro, `maxlag`, backoff exponencial, User-Agent con contacto (**verificado hoy**) | 2,0 s (429 a 1/s medido el 27-nov) | 13 llamadas por artista cuando podrían ser 2 |
| Tidal | `GET /album/{id}` (200/404) | sin API; página pública | 1,0 s, tope 1.500/carga, vivo 60 d, muerto 14 d | solo existencia |
| iTunes | `search?entity=album` | ~20/min; 403 dos veces el 28-nov | **apagado** | regla del usuario: no insistir |
| Last.fm | `album.gettoptags` y `artist.gettoptags` | 5 llamadas/s por clave según su política (no verificado hoy) | 1,0 s | sin clave: se omite (`lastfm_sin_clave: true`) |
| AnyDecentMusic | página `review/<id>` por disco con enlace | `robots.txt` por dominio (según `http.py`) | 2,0 s | lectura HTML con selectores de config |
| Páginas de reseñas | `portada_de_resena`: la portada `og:image` de la reseña | `robots.txt` de cada medio | 2,0 s | solo si el archivo lleva el título o «cover» |

**Algoritmo** (`procesar(d)` por disco, `ThreadPoolExecutor(hilos_enriquecer=6)`):
1. Agregadores: busca una URL de la reseña o fuente que cumpla `resenas_agregadores[].url` y fusiona sus reseñas (`fusionar_resenas`).
2. Deezer (a todos): `ex.deezer(artista, título, fecha)`: clave `dz:<artista>|<título>`; si hay entrada válida, cero llamadas; si no, búsqueda exacta y libre (`similitud ≥ 0,86` en título y artista), luego colaboraciones y «(Deluxe Edition)» (`artista_principal`, `titulo_base`); guarda `portada`, `pistas` y las canciones (`dzc:`: título, duración, id, rango) y `completar_con_deezer` (sello y fecha cercana ≤ 60 d de la de la reseña).
3. `clasificar_disco` con lo que hay; si ya tiene subgénero útil (no frontera) y `todos` no está activo, termina (17.908 − 6.403 sin subgénero = 11.505 ya clasifican y no piden etiquetas extra; derivado de `estado_fuentes.json`).
4. Solo para los sin subgénero: Wikidata del artista (enlace de MusicBrainz), Discogs (enlace del disco o del artista), Last.fm, portada de la reseña si falta portada, iTunes (apagado), Tidal vivo, TheAudioDB, géneros del álbum en Deezer. El resultado va en `etiquetas_extra` y se vuelve a clasificar para contar los «resueltos».
5. Cada 100 discos: `ex.guardar()` y una línea de progreso; al final se escribe `candidatos.json` y `estado_fuentes.json`.

**Complejidad.** O(N) discos × (llamadas por servicio con caché); la CPU de esta fase es pequeña (cargar 52 MB de JSON + dos `clasificar_disco` por disco, sin medir por separado); el tiempo es de espera. Cota inferior de espera por servicio = nº de consultas nuevas × intervalo: TheAudioDB 1.200 × 2,2 s = **44 min**; Wikidata 13 llamadas por artista × 2 s = 26 s por artista nuevo; Discogs 133 × 2,5 s = 5,5 min; Deezer 745 × 0,25 s = 3 min; Tidal 84 × 1 s. En #89 la fase tardó **45 min**: TheAudioDB explica 44 (medido: suma de consultas del registro y de `estado_fuentes.json`).

**Medidas del estado actual** (`estado_fuentes.json` de `datos`, 8-dic): 6.403 discos sin subgénero útil; **963 resueltos** con etiquetas extra (15 %; antes 279); consultas {deezer 745, discogs 133, theaudiodb 1.205, tidal 84, wikidata 4}; sin bloqueos; `lastfm_sin_clave: true`. TheAudioDB: de 3.501 artistas guardados, **994 tienen género o estilo (28 %)** y 2.507 devuelven vacío (72 %). Deezer: 18.016 búsquedas guardadas, 13.789 encontradas (77 %) y 4.227 no encontradas (23 %). Wikidata: 777 artistas y 245 etiquetas guardadas.

**Concurrencia.** 6 hilos por disco; cada servicio con su candado, así que mientras un hilo espera a TheAudioDB otros avanzan con Deezer (el diseño es correcto). Límites del diseño: `Extras.consultas` (Counter) se actualiza sin candado y se usa para topes (1.200/1.500): pueden pasarse en algunas unidades; `self.cache` se modifica desde 6 hilos (seguro bajo el GIL; `guardar()` reintenta si cambia de tamaño durante `dict(self.cache)`). El orden de discos es el del fichero: los topes por carga (TheAudioDB, Tidal) los consumen siempre los **primeros** discos de la lista (los más recientes), no un reparto.

**Caché, idempotencia, reanudación.** Cada servicio con su clave en `etiquetas_extra.json`; `recoger` rehace `candidatos.json` sin estos campos y `enriquecer` los reconstruye desde la caché (idempotente, barato). Si se corta, la caché se guarda cada 100 discos en disco, pero **no sube a git hasta acabar la fase**. Los «no» se guardan sin caducidad en TheAudioDB, Wikidata y Discogs (`[]`), con 7 días en Deezer, y con 14/60 días en Tidal. Un fallo de red devuelve `None` y no guarda (bien); un 404 de Discogs (`d is None`) tampoco, así que se vuelve a pedir en cada ejecución.

**Escenarios.** Nominal ✔ (`test_cadena_completa`, `tests/test_deezer_generos.py`, `tests/test_discogs_nota_usuarios.py`, `tests/test_origen_wikidata.py`, `tests/test_resenas.py`). Bloqueo de un servicio: `bloqueos[servicio]` y no se vuelve a pedir en la ejecución ✔; sin prueba específica de enriquecer. Servicio caído: `_json` devuelve `None`, el disco queda sin ese dato y se reintenta mañana (salvo Deezer: `return {}` sin guardar, correcto). Sin clave de Last.fm / Discogs: se omite ✔. Tope de TheAudioDB: `return []` **sin guardar** ✔ (continúa en la siguiente carga). Sin red: nada nuevo, todo de caché. Formato cambiado en Deezer o TheAudioDB: sin prueba (devuelve `{}`/`[]` sin aviso; no hay contador de «respuestas sin el campo esperado»). Esquina: título con «(Deluxe Edition)», «&» y «feat.» ✔ (`titulo_base`, `artista_principal`); «Various Artists» no se trata; discos con más de 100 canciones se cortan (`limit=100`).

**Rendimiento y tolerancia.** 45 min en #89 (ver arriba): dominado por el tope de TheAudioDB. Tolerancia: buena frente a servicios caídos (no se guarda lo que falla), mala frente a corte (G4: `candidatos.json` no atómico) y sin alertas si un servicio empieza a responder vacío.

**Configuración y lo que está en el código.** En config: activación, topes (`theaudiodb.max_por_carga`, `tidal.max_por_carga`), reintento de Deezer, tokens. En el código: umbral 0,86 de similitud en cuatro sitios, `limit=10/100`, clave pública `123` de TheAudioDB dentro de la URL, `12` géneros de Wikidata, `count >= 10` de Last.fm, 60/14 días de Tidal, `RX_COLAB` y `RX_EDICION`.

**Alternativas.**
- **TheAudioDB:** pedir solo a quien aún no tiene etiquetas y priorizar por antigüedad/popularidad en vez de por el orden del fichero; el 72 % de respuestas vacías sugiere una prueba previa barata (MusicBrainz ya trae géneros del artista para 11.503 artistas: cruzar antes de llamar). La clave `123` es de prueba: su uso en producción no está confirmado (**no verificado**); la alternativa gratuita es **no depender** de ella (ListenBrainz `popularity`/tags, MusicBrainz tags del release-group en el volcado).
- **Wikidata:** `wbgetentities&ids=Q1|Q2|…&props=labels|claims` (hasta 50 por llamada, según la documentación de la API) cambia 13 llamadas por 1–2; o consulta SPARQL en lote (un `VALUES` con todos los artistas pendientes). Ganancia estimada ×6–×13 por artista; sin medir (solo 4 consultas en #89, porque casi todos están en caché).
- **Deezer:** nada que ganar en velocidad; sí en cobertura: 23 % de «no encontrado» (hipótesis: discos que Deezer no tiene o con título distinto).
- **Last.fm / Discogs:** necesitan clave; el usuario no quiere gasto, las claves son gratuitas pero personales: no pedir en el chat (regla de secretos).
- **Asincronía:** `asyncio` + cubo de fichas por servidor (p. ej. `aiolimiter`) saca la espera del hilo; con 6 hilos la fase ya está limitada por el intervalo del servidor más lento, así que la ganancia sería sobre todo en simplificar, no en tiempo.

**Estado del arte.** Los clientes de etiquetas (beets `lastgenre`, Lidarr) toman el género de Last.fm/MusicBrainz y lo mapean con un árbol cerrado de géneros: es lo que hace aquí `clasificar`. ListenBrainz ofrece etiquetas y popularidad por lotes (ya usado en `artistas`).

**Tareas propuestas (enriquecer).**
| # | Qué | Por qué | Cómo se valida | Pasos | Dependencias |
|---|---|---|---|---:|---|
| E1 | Contadores `llamadas_reales`/`cache` por servicio | B.0-2 | `validar` lee `estado_fuentes.json` y exige ambos | 1 | R10 |
| E2 | TheAudioDB solo a los que MusicBrainz/Deezer no resolvieron y reparto equitativo del tope (orden por fecha de última consulta) | 44 min y tope agotado; 72 % vacíos | `con_subgenero_tras_extra` no baja y los minutos de TheAudioDB bajan a la mitad; prueba de reparto | 2 | ninguna |
| E3 | Wikidata por lotes (`wbgetentities` con hasta 50 ids) | 13 llamadas por artista | prueba con respuesta simulada de lote; mismas etiquetas que antes | 1 | ninguna |
| E4 | Prueba con TheAudioDB confirmando si la clave `123` puede usarse para una web pública (leer sus términos con calma) o dejarla fuera | G6 / términos | decisión anotada en `docs/arquitectura.md` | 1 | **OK del usuario** si se sustituye |
| E5 | `enriquecer` atómico y con punto de control en git cada N discos | G4, parada de 320 min | R2 + R4 | 1 | R2, R4 |
| E6 | Aviso si un servicio devuelve vacío en > X % de una carga (formato cambiado) | no hay detección | prueba con respuesta simulada vacía | 1 | E1 |
| E7 | 404 de Discogs también se guarda (`[]` con caducidad) | se repite cada día | prueba | 1 | ninguna |

---

### B.3 Fase `criticas` (`scraper.criticas_wikipedia`, 348 líneas)

**Negocio.** Da una reseña profesional a discos famosos que ninguna de las revistas leídas reseñó (caso Ella Langley – *Dandelion*): la tabla «Album ratings» del artículo de Wikipedia con medio, nota y cita. Decisión de producto: «ningún disco conocido sin crítica» y, a la vez, **referencia independiente** para medir pérdidas (`data/referencia_wikipedia.json`, comprobación `famosos_presentes`).

**Entradas.** `data/candidatos.json`, las listas «List of AAAA albums» (por año: `List_of_{anio}_albums` y sus dos mitades) y el texto de cada artículo (`https://en.wikipedia.org/wiki/<Título>?action=raw`), `data/cache/lecturas/wikipedia.json` (para la referencia), `data/cache/criticas_wikipedia.json`, `config.criticas_wikipedia`.
**Salidas.** `candidatos.json` con `wikipedia` (título del artículo), `notas_agregadas{MC, ADM, AOTY}` y reseñas con `fuente: wikipedia:<medio>` (medio, nota, url, frase solo si el titular dice algo más que artista y título, fecha, autor); `data/cache/criticas_wikipedia.json` (1.467 artículos, 1,3 MB); `data/referencia_wikipedia.json`.

**Servicios y límites.** Solo Wikipedia en inglés. `robots.txt` **verificado hoy:** `Disallow: /w/` y `/wiki/Special:`; la ruta `/wiki/Título?action=raw` no está prohibida; sin `crawl-delay`. La guía de MediaWiki (hoy): sin límite duro de lectura, pero en serie, con `maxlag`, backoff exponencial y User-Agent con contacto (G6). Configurado: 2,0 s por servidor (la regla por defecto), 1.500 artículos como máximo por carga, 3 redirecciones. No se usa la API (`/w/api.php`, bajo `/w/`), ni los volcados (decenas de GB).

**Algoritmo.**
1. Para cada año presente en los discos (2025, 2026, 2027) y cada plantilla de lista: `leer()` (nav con caché de 20 h, redirecciones `#REDIRECT`, bloqueo → parar y avisar) y `articulos_de_lista` (filas de tabla con regex; O(texto)), que da `{clave(artista|título): artículo}`: ~9 lecturas, 1.467 artículos.
2. `guardar_referencia`: escribe los discos con artículo y si son «nuestros» (alias de la taxonomía).
3. Para cada candidato con artículo: `viejo = no en caché o (edad de la caché > 14 d y disco con < 240 d)`; si `viejo` y `leidos < 1500`: leer el artículo, `criticas()` (parser propio de plantillas y `<ref>`: `_balanceado`, `_partir`, `limpiar_wiki`, `nota()` para `{{Rating|4.5|5}}` y `{{Rating-10|8}}`), guardar. Cada 50 lecturas, se guarda la caché (atómico). Se fusionan las reseñas al disco (`fusionar_resenas`).
4. Guarda caché y `candidatos.json` (atómico).
Complejidad: O(candidatos + Σ tamaño de artículos leídos); el parser es lineal por plantilla (`_balanceado` recorre caracteres en Python). Sin medir el tiempo de CPU (el registro dice 41 s en total para 1.943 discos, casi todo caché).

**Medido.** 1.467 artículos en caché, 1.003 con tabla de críticas (68 %); `candidatos.json`: 1.020 discos con `wikipedia`. Fechas de lectura: 872 el 7-dic, 525 el 4-dic, 59 y 7 (B.0-4: nueva oleada de ≈ 1.400 lecturas a 2 s ≈ 47 min). Acuerdo con Wikipedia 98,3 % (muestra de 537; medida del primer pase).

**Concurrencia.** Ninguna: bucle secuencial a 2 s por lectura (si la caché se vacía: 1.467 × 2 s = 49 min). Wikipedia permite lectura en serie sin límite duro; con ≥ 2 hilos habría que respetar `maxlag` y 429.
**Caché, idempotencia, reanudación.** Idempotente (misma caché → misma salida), se guarda cada 50 artículos y al final; no hay caducidad para artículos sin tabla (se refrescan con la misma regla de 14 días y 240 días). Un disco sin artículo enlazado en las listas **nunca** se busca (decisión de diseño: «sin búsquedas a ciegas»); sin medir cuántos discos conocidos tienen artículo pero no están en la lista por título distinto.

**Escenarios.** Nominal ✔ (`test_fuentes_wikipedia.py`, `test_cadena_completa`); bloqueo ✔ `tests/test_criticas_bloqueo.py` (el bloqueo no rompe la fase y avisa); lista que no existe (404): se salta ✔; redirección ✔; artículo sin tabla: caché vacía; plantilla con formato nuevo (`{{Music ratings}}`) ✔ en config; plantilla mal formada o `{{` sin cerrar: `_balanceado` devuelve el final del texto (no falla, puede mezclar parámetros: sin prueba); sin red: usa la caché y deja pasar; nota con formato libre (`B+`, `7.5/10`) ✔ se deja tal cual (máx. 20 caracteres). Esquina: dos discos con el mismo artículo (reediciones) comparten reseñas; mayúsculas, «&»/«and»/«the» ✔ (`clave_nombre`).

**Rendimiento y tolerancia.** Rápido en estado estable; riesgo único: la oleada de 14 días. Falla seguro (no rompe el pipeline); la información queda en la caché.

**Configuración / código.** Config ✔ (`listas`, `articulo`, `plantillas`, `refrescar_dias`, `refrescar_si_menos_de_dias`, `max_articulos`). Código: `cite web|news|magazine|journal|AV media`, `mc|adm|aoty`, `rev\d+`, el máximo de 3 redirecciones y los 20 caracteres de la nota.

**Alternativas.** (a) `mwparserfromhell` en lugar del parser propio (más robusto, dependencia nueva; sin medir); (b) la API `action=query&prop=revisions&titles=A|B|…&rvprop=content` o la REST de Wikipedia, que agrupan varios artículos por llamada (la documentación de MediaWiki da hasta 50 títulos por consulta; **sin verificar hoy**) y bajarían 1.400 lecturas a ~30; pero `/w/api.php` está bajo `Disallow: /w/` en `robots.txt`: la propia guía de MediaWiki indica la API para bots, y el proyecto ya tiene el mecanismo `apis_documentadas`, pero **es una decisión de política que corresponde al usuario**; (c) escalonar las caducidades (R3 análogo). (d) Wikidata como segunda fuente de notas (no tiene notas de crítica). **Estado del arte:** el patrón «lista del año → artículo → plantilla» es el que usa DBpedia/Wikipedia infobox extraction; los agregadores (Metacritic, AnyDecentMusic) no tienen API pública.

**Tareas propuestas (criticas).**
| # | Qué | Por qué | Cómo se valida | Pasos | Dependencias |
|---|---|---|---|---:|---|
| C1 | Caducidad de la caché con reparto: `refrescar_dias + hash(artículo) % 7` | oleada de ~1.400 lecturas cada 14 días | simulación: ≤ 250 lecturas/día; prueba | 1 | ninguna |
| C2 | Prueba de plantilla mal formada (`{{Album ratings` sin cerrar, `<ref>` sin cierre) | `_balanceado` devuelve el final del texto sin avisar | prueba que comprueba que no mezcla discos y que no cuelga | 1 | ninguna |
| C3 | Decidir y, si se acepta, usar `action=query` por lotes (declarándolo en `apis_documentadas`) | 1.400 lecturas → ~30 y menos riesgo de bloqueo | medir tiempos de la fase antes/después; mismas críticas en una muestra de 200 artículos | 3 | **OK del usuario** (robots) y R8 |
| C4 | Medir los discos conocidos con artículo que no entran por la lista (título distinto) | cobertura sin medir | cifra en `docs/validacion.md` | 2 | ninguna |

---

### B.4 Fase `busqueda_inversa` (`scraper.busqueda_inversa`, 124 líneas; N0.30, 11-dic)

**Negocio.** Cubre los discos que **ninguna revista nombró en su feed** pero que sí reseñó: se pregunta al buscador público de WordPress de cada revista de su familia (`/wp-json/wp/v2/posts?search=`). Hoy 11.602 de los 17.908 candidatos no tienen reseña (65 %; medido).

**Entradas.** `candidatos.json`, `data/fuentes.yaml` (las 17 fuentes de `busqueda_inversa.fuentes`), `data/cache/busqueda_inversa.json` (no existe en `datos` del 8-dic: la fase es posterior; sin medir ninguna ejecución real), `config.busqueda_inversa`.
**Salidas.** Reseñas con `via: busqueda_inversa`, sin nota; la caché `{disco|fuente: {fecha, url, fecha_resena | error}}`.

**Servicios y límites.** Las propias revistas (WordPress REST de lectura, `GET`), cada una con su `robots.txt` (el código lo consulta: la fase marca la fuente como «prohibida» y no vuelve a preguntar en esa ejecución) y su intervalo por servidor (2 s por defecto). No hay documentación común: depende de cada web; la regla de captcha/bloqueo se cumple vía `Navegador` (`Bloqueado` ⇒ no se pregunta más a esa web).

**Algoritmo.** (1) `elegir_discos`: sin reseña, de las familias de las fuentes, fecha entre −150 y 0 días, ordenados por nº de fuentes y fecha, primeros 250. (2) Para cada disco y cada fuente de **su** familia: si la caché tiene URL → se repone; si se preguntó hace < 30 d → se salta; si no, `buscar` (1 petición, `per_page=5`) y `coincide`: el titular normalizado contiene artista y título enteros como palabras. (3) Guarda la caché y los candidatos (atómico) al final. Complejidad O(discos × fuentes de su familia) peticiones; hasta 1.500 por ejecución.

**Medido.** Elegibles hoy: **1.441**; con el tope entran 250 (544 consultas; ≈ 18 min a 2 s si fueran todas a una web, repartidas son menos); para los 1.441 harían falta 2.893 consultas (≈ 1,6 h de espera mínima sumando todas las webs a 2 s). Fuentes de la familia `todas`: 5 de 17 (G1). La fase **no tiene concurrencia**: el bucle es secuencial aunque las webs sean distintas (sin medir el efecto: ≤ 2 s × consultas).

**Caché, idempotencia, reanudación.** Idempotente; la caché se guarda **solo al final** (sin punto de control): una parada pierde lo preguntado. Reponer la reseña hallada en cada ejecución es necesario porque `recoger` reconstruye `resenas`; pero el tope de consultas impide reponer lo ya hallado (G2).

**Escenarios.** Nominal ✔ `tests/test_busqueda_inversa.py` (3 pruebas: coincidencia, elección, `_poner`). Web que no es WordPress / bloquea `wp-json` (404, HTML): `ValueError` → error guardado 30 días (G3). Robots prohíbe: `Prohibido` ⇒ fuente fuera por la ejecución ✔. Captcha/bloqueo: `Bloqueado` ⇒ fuente fuera ✔ (regla cumplida). Titular que cita el disco de otro artista o una crítica doble («X and Y»): `coincide` exige artista y título completos; títulos de una palabra («Home») dan falsos positivos posibles (sin medir; no hay umbral mínimo de longitud). Disco con título entre comillas o con «(Deluxe)»: `normalizar` quita calificadores del título, no del titular. Fecha de reseña anterior a la salida del disco: no se comprueba. Sin red: todo `error` ⇒ **30 días de caché de error para todo** (G3).

**Rendimiento y tolerancia.** Sin medir (no hay ejecución real en `datos`). Falla seguro (reseñas añadidas, nada se pierde), pero hoy está **cojo por G1 y G2**: cinco revistas sin consultar y la ventana atascada en los mismos 250.

**Configuración / código.** Config ✔ (`fuentes`, `dias_atras`, `max_discos`, `max_consultas`, `reintento_dias`, `cache`). Código: `per_page=5`, el campo `familia` como único vínculo (G1), `[:10]` para fechas, la ruta `/wp-json/wp/v2/posts`, y que `main` abra `data/fuentes.yaml` con ruta relativa fija (no usa `ruta()`).

**Alternativas.** (a) RSS de búsqueda `?s=…&feed=rss2` (disponible en WordPress y más estable que la REST cuando la desactivan; sin medir cobertura); (b) preguntar primero al buscador de Bing/Google: **no** (términos, coste); (c) Common Crawl/GDELT: volcados abiertos, demasiado pesados para esta necesidad; (d) Metacritic/AnyDecentMusic como agregadores ya cubren los discos famosos. **Estado del arte:** la «búsqueda inversa» es el patrón de los metabuscadores de reseñas (AnyDecentMusic) pero sin coste: coincidencia de titulares.

**Tareas propuestas (busqueda_inversa).**
| # | Qué | Por qué | Cómo se valida | Pasos | Dependencias |
|---|---|---|---|---:|---|
| I1 | Fuentes con `familia: todas` valen para cualquier disco | G1: cinco revistas muertas; blues sin cobertura | prueba: un disco `blues` consulta `bluesblast`; consultas esperadas en `elegir_discos` | 1 | ninguna |
| I2 | Excluir de la elección lo ya preguntado en los últimos `reintento_dias` y reponer lo hallado **antes** del tope | G2: estancamiento y reseñas repuestas perdidas | prueba con caché simulada: la 2.ª ejecución elige discos distintos; reponer no cuenta como consulta | 1 | I1 |
| I3 | Distinguir error (red, HTTP 5xx) de «no hay»: error ⇒ reintento a 1 día; 404 de `wp-json` ⇒ marcar la web como «sin buscador» 90 días | G3 | prueba con respuestas simuladas | 1 | ninguna |
| I4 | Punto de control: guardar la caché cada 100 consultas y hilos por servidor distinto | sin reanudación y secuencial | prueba de corte; tiempo medido en una ejecución real | 2 | ninguna |
| I5 | Mínimo de longitud o de palabras del título en `coincide` y comprobación de fecha de la reseña (± 120 d del disco) | falsos positivos con títulos de una palabra | muestra revisada de 50 aciertos guardada como dato (`revision_*.csv`) | 2 | I2 |
| I6 | Medir una ejecución real (tiempo, consultas, aciertos por revista) y apuntarlo en `estado_fuentes.json` | no hay datos | `validar` lee el resumen | 1 | R10 |

---

### B.5 Resumen de tareas propuestas de la línea D

R1–R12, E1–E7, C1–C4 e I1–I6 = **29 tareas** (se detallan arriba; ninguna escrita en `data/tareas.yaml`, que no se toca desde esta línea). Orden recomendado por valor y coste: I1, I2, R1, R2 (un paso cada una, arreglan fallos reales), R3 y C1 (evitan las dos oleadas de diciembre: **antes del 14-dic**), R10/E1 (contadores honestos, base para medir el resto), R4, R6 y R5 (rendimiento), y las que necesitan decisión del usuario (R8, E4, C3).

**Lo que quedó sin medir y por qué:** tiempo real de `busqueda_inversa` (no hay ejecución en `datos`); llamadas reales frente a caché por servidor (no se registran); nº de ficheros de `data/cache/http` (excluido de la superposición por tamaño; cifra del primer pase); aciertos reales de MusicBrainz sobre el volcado (no descargado); cuota de Deezer y límites de Last.fm (la documentación no los publica o no abrió hoy); límites de MusicBrainz y Discogs en origen (503/403 hoy; se cita lo conocido y una búsqueda secundaria); tamaños de los volcados (el índice de hoy no los lista).

### B.6 Avance de N9.85 (13-dic-2026): hecho, medido y lo que queda

**Hecho con pruebas** (`tests/test_busqueda_inversa.py`, `test_menciones_rapidas.py`, `test_escalonado_y_contadores.py`, `test_criticas_lote.py`, `test_volcado_mb.py`):
I1 (familia `todas` vale para cualquier disco), I2 (la elección excluye lo ya preguntado y repone lo hallado antes del tope), I3 (error pasajero se reintenta a 1 día, web sin buscador 90 días; claves `reintento_error_dias`, `sin_buscador_dias`), I4 en parte (caché cada `guardar_cada` consultas; hilos por servidor no);
R1 (menciones: `indexar_discos`/`emparejar_mencion`), R2/E5 en parte (`_escribir` y `enriquecer` atómicos con `guardar_json`; `candidatos.json` de `busqueda_inversa` y `criticas` ya lo eran), R3/A10 (`recogida.dispersion_reintento_musicbrainz: 10`: «no encontrado» caduca a 10 + 0..10 días según su clave), C1 (`criticas_wikipedia.dispersion_dias: 7`), C3 (API de Wikipedia por lotes de 20, decisión del usuario del 13-dic; `/w/api.php` declarado en `apis_documentadas`; si el lote falla se lee uno a uno), R10/E1 (`estado_fuentes.json → musicbrainz.{llamadas_reales,desde_cache}` y `etiquetas_extra.{llamadas_reales,desde_cache}`; los topes siguen contando como antes).
**Medido.** Menciones sobre los datos reales de `datos` (17.908 discos, 4.955 menciones): **0,32 s** frente a ≈ 7,7 min extrapolados de la función antigua (5,6 s por 60 menciones); mismas parejas en la muestra de 60 (40 = 40); 2.129 emparejadas. La estimación de B.1.4 (10–12 min) era algo alta en este equipo; el orden de magnitud no cambia. Dispersión: con las edades medidas (4–13 días) el máximo de reintentos en un solo día baja de 3.190 a 755 como máximo (el día 0 incluye los ya caducados; simulación en la prueba, objetivo ≤ 800).
**Volcado de MusicBrainz (A6/R5, prototipo `scraper/volcado_mb.py`, no usado aún por `recoger`).** Índice del directorio `20261209-001001` (existe, `release-group.tar.xz` = 1 GB, `release.tar.xz` = 23 GB: no sirve). Descargados los primeros 25 MB (descarga puntual con `Range`): 53.202 release-groups en 4,3 s de lectura+indexado (≈ 3 min estimados para todo el volcado, sin guardar nada descomprimido; dentro de la estimación de A6). De los 15.231 emparejados ya conocidos, 121 caían en el trozo y **118 (97,5 %) dan el mismo MBID por pareja exacta de título y artista normalizados**; de los 7.027 «no encontrado», **30 tienen pareja exacta en solo 0,8 % del volcado**: hipótesis fuerte de que una parte importante de los «no encontrado» sí existe (falta medir con el volcado entero). Tarea precisa para R5: (1) workflow `volcados.yml` que baje y publique el índice reducido (solo título, artista, tipo, fecha, MBID: ≈ 150 MB estimados, sin medir) como asset; (2) `MusicBrainz.buscar` consulta primero el índice con `_elegir` y solo llama a la API para lo que falte y para `completar`; (3) medir en una carga real llamadas a la API antes/después y exactitud ≥ 98 % sobre 500 candidatos.
**No hecho y por qué:** R4/E5 (puntos de control en git: tocan `pipeline.py`/workflows, de otro carril), R6 (cuota de Deezer sin verificar), R7, R8 (`http.py`), R9 y R11 (`http.py`), R12 (parcial: solo los nuevos valores están en config), E2, E3, E4, E6, E7, C2, C4, I5, I6 y A11 (cinco pasos, rediseño de `recoger`). TheAudioDB no se toca (decisión del usuario); su aporte medido sigue siendo 28 % de artistas con género (B.2).


### B.9 Cierre de enriquecer: E2, E3, E4 (13-dic-2026, línea de datos)

- **E3 hecha.** `Extras.wikidata` usa `wbgetentities` (antes: ficha completa + hasta 12 llamadas de etiqueta = 13 por artista): ahora 2 como máximo (1 de géneros + 1 de etiquetas en lote) y `precargar_wikidata()` pide de golpe, en lotes de 50, los géneros de los artistas de los discos sin subgénero (120 artistas = 4 llamadas). Lee la caché antigua (`wd:`, `wdl:`).
- **E2 hecha.** TheAudioDB solo se pregunta si Deezer, Wikidata, Discogs y MusicBrainz no dieron ya un subgénero útil (`theaudiodb.solo_si_sin_resolver`); la caché guarda `{v, f}` (lee la lista antigua), caduca a `refrescar_dias: 180` y, cuando se llega al tope por carga, se empieza por los artistas nunca consultados (el orden de `candidatos.json` no cambia). El estado guarda `omitidas` por servicio.
- **E4 decidida con medida: se mantiene.** Sobre la rama `datos` (18.637 candidatos): 2.149 discos reciben etiquetas de TheAudioDB y **1.080 tienen un subgénero útil (no frontera) solo gracias a ella** (se reclasificó cada disco quitando sus etiquetas de TheAudioDB). Sigue siendo la única fuente de género por artista sin clave. Términos de la clave pública `123`: no se pudo abrir su página hoy (sin verificar); la clave solo la usa el servidor para clasificar, no sale en la web ni se publica ninguna respuesta suya tal cual. Si TheAudioDB cambiara de condiciones, se apaga con `theaudiodb.activo: false`.
<!-- fin N9.81-B -->

## N9.81-C. Fases clasificar, mapear, clasificar_2 y artistas

Medido el 12-dic-2026 (línea E) con los datos reales de la rama `datos` (commit `a3a009948`, carga incremental del 11-dic) y leyendo `scraper/clasificar.py`, `mapear.py`, `etiquetas_llm.py`, `artistas.py`, `pipeline.py`, `http.py`. No existe `scraper/taxonomia.py`: la clase `Taxonomia` vive en `clasificar.py`. Sin tocar código ni lanzar nada: lo «medido» son cálculos locales sobre los ficheros, sin red.

**Correcciones al primer pase (arriba en este documento):**
1. «Etiquetas pendientes 2.630 / ~1.824 discos sin subgénero por falta de token» **ya no vale**: `data/mapeo_etiquetas.csv` tiene **12.978 etiquetas y 0 pendientes** (medido: 12.158 «ninguno», 820 con subgénero). Las 3.021 respuestas de Claude (origen `llm`) están dentro; el paso de Claude del plan Pro ya no hace falta mientras no entren etiquetas nuevas.
2. Los tiempos de `mapear` se contradicen (4,6 min en §5 bis, 19 min en la tabla de auditoría): son cargas distintas (sin medir cuál es la normal; hoy, con 0 pendientes, sería segundos).
3. Las cifras «regla de palabras 88 % de acierto / 56 % de respuestas» **no se reproducen hoy** (medido: 71,7 % de acierto y 11,6 % de respuesta sobre las 3.021 respuestas `llm`). Causa: sesgo de selección. La regla ya se aplicó antes a las etiquetas fáciles (151 con origen `palabras`) y las que quedan con origen `llm` son justo las que la regla no sabía. Hace falta un conjunto de referencia fijo de etiquetas, no «lo que contestó Claude» (ver T-C3).
4. La carga de datos publicada está **desfasada respecto al código**: reclasificar los 13.013 discos de `discos.json` con el código y el mapeo actuales (en memoria, 1,6 s) cambia el subgénero de **227 (1,7 %)**, por ejemplo Sugababes, Slayyyter, Ariana Grande (antes `synth-pop`/`soul-blues`, ahora sin subgénero por la regla de géneros ajenos N0.26) y cambios de orden. `clasificar` recalcula todo desde `candidatos.json` en cada ejecución, así que se corrige solo en la siguiente carga; pero no hay marca de versión de reglas en cada disco para saber cuáles están al día.

### Fase `clasificar` (y `clasificar_2`, que es el mismo módulo)

**Negocio.** Convierte las etiquetas sueltas de cada disco (de la prensa, de MusicBrainz/Bandcamp, de Deezer, Discogs, TheAudioDB, Wikidata, descripciones) en 0–4 subgéneros de la taxonomía cerrada (54 subgéneros, 9 familias, 329 alias, 52 palabras ignoradas) y en familias; además decide qué discos **entran** en la web y cuáles se apartan con motivo. Es la fase que define el producto: sin subgénero y sin familia, el disco no se publica.

**Entradas y salidas.**
- Entradas: `data/candidatos.json` (campos usados: `artista`, `titulo`, `fecha`, `sello`, `etiquetas_originales`, `etiquetas_musicbrainz_bandcamp`, `etiquetas_extra[{etiqueta,origen}]`, `descripciones`, `fuentes[].id`, `resenas`, `deezer.tipo`, `tipo_verificado`, `requiere_subgenero`); `data/taxonomia.yaml`; `data/mapeo_etiquetas.csv`; `data/fuentes.yaml` (familia de cada fuente, `mixta`, `familia_sin_subgenero`); `data/config.yaml → consolidacion, reglas`; `data/estado_fuentes.json → ventana`; `data/revision_descartes.csv`; `data/descartados.json` (conserva los motivos que no empiezan por «clasificación:»).
- Salidas: `data/discos.json` (añade `subgeneros`, `familias`, `subgeneros_frontera`), `data/descartados.json` (cada descarte con `motivo`), `data/mapeo_etiquetas.csv` (etiquetas desconocidas como `pendiente`, y `veces`).

**Servicios externos.** Ninguno: es cálculo local (sin red, sin límites). Es la única de las cuatro fases sin dependencias externas.

**Algoritmo (leído en `clasificar.py`).**
1. `unir_duplicados` y `ampliaciones` (`consolidar.py`) unen repetidos y apartan «deluxe», recopilatorios, bandas sonoras, etc. (210 + 85 + 113 … descartes; en total 10.242 descartados en la rama de datos, 3.532 por «fuente mixta y ningún subgénero»).
2. Añade como «ignoradas» los nombres de artista y sello del conjunto (no dicen el género).
3. Por disco, en orden: revisado a mano → fuera de ventana → «no es un disco» (regex) → artista genérico (regex) → `clasificar_disco`.
4. `clasificar_disco`: junta `(etiqueta, origen)` (máx. 8 de MusicBrainz; las 3 primeras con más peso); si la etiqueta entera ya es conocida no se trocea, si no se trocea por `, ; / and & +`. Cada trozo suma puntos (`pesos_origen`: fuente 3, discogs 3, bandcamp/deezer/wikidata/lastfm/descripcion/musicbrainz_top 2, musicbrainz/theaudiodb/itunes/categoria 1) a cada subgénero que sea su alias o su mapeo; las genéricas («country», «blues», «rock») solo marcan familia. Los alias de 2+ palabras se buscan también dentro de las descripciones. Lo que no se reconoce (≤ 40 caracteres) se cuenta como desconocida.
5. Regla de géneros ajenos (N0.26): si el peso de etiquetas ajenas (k-pop, trap, hip hop…) ≥ max(4, 1,5 × mejor subgénero propio) el disco queda sin subgénero.
6. Se conservan los subgéneros con ≥ 50 % del apoyo del principal (`apoyo_minimo_relativo`), máximo 4; si todos son «frontera» se añade el mejor no frontera.
7. Familias = las de los subgéneros claros; la de la fuente especializada solo si no hay subgénero claro (decisión 29-nov). Si la fuente es mixta (`requiere_subgenero`) exige subgénero, o «country/blues» explícito con peso, o la familia por defecto de la fuente si no hay ninguna etiqueta de género de servicios.
8. Descarte por Deezer «EP/single» si menos de 2 medios lo reseñan como álbum.
9. Escribe el mapeo (etiquetas nuevas «pendiente»), `discos.json` y `descartados.json`.

Complejidad: O(D·E) con D discos y E etiquetas por disco (~15); búsquedas en diccionarios O(1); el regex de alias en texto es una alternancia grande por descripción. `unir_duplicados` es de otro autor (ver sección B). **Medido:** reclasificar 13.013 discos en memoria = 1,6 s. En Action, 9–17 s por fase (medido en §5 bis, 17 s / 16 s).

**Concurrencia.** Ninguna (un hilo; no hace falta: 1,6 s de cálculo puro).

**Caché, idempotencia y reanudación.** Es **idempotente y sin estado propio**: se recalcula todo desde `candidatos.json` en cada ejecución, y el resultado solo depende de entradas + taxonomía + mapeo. Medido: dos pasadas dan lo mismo salvo cambios de código (ver corrección 4). Reanudación: el orquestador la marca `hecha` al terminar; si se corta, se repite entera (segundos). `descartados.json` se reescribe quitando los «clasificación:» anteriores, así que no se acumulan. Riesgo: el CSV del mapeo y `discos.json` se escriben en pasos distintos (el CSV con renombrado atómico); un corte entre ambos deja mapeo nuevo y discos viejos, que la siguiente ejecución corrige.

**Escenarios (comprobados en código o pruebas: `tests/test_clasificar.py` 16 pruebas, `test_clasificacion_casos.py` (29 casos borde), `test_deezer_generos.py`, `test_consolidar.py` 14).**
- Nominal: etiquetas con alias → subgéneros ordenados por puntos. Medido: 89,3 % de discos con subgénero (11.622 de 13.013); 6.062 con 1, 3.498 con 2, 1.292 con 3, 770 con 4 (techo alcanzado en 5,9 %: puede estar recortando, sin medir).
- Borde: etiqueta compuesta («Folk, World, & Country» entera conocida: no se trocea); empate de puntos: orden por id (determinista); fecha en el límite de la ventana.
- Esquina: etiqueta ambigua (alias que apunta a dos subgéneros): suma a ambos; la regla de palabras de `mapear` sí rechaza la ambigüedad, pero aquí no hay desempate por contexto. Disco sin ninguna etiqueta: 117 de los 1.391 sin subgénero; con familia por defecto de la fuente si es especializada.
- Error: mapeo con id inexistente → se ignora en silencio (`if s in tax.sub`); la comprobación `mapeo_sin_pendientes` lo detecta (0 hoy). Taxonomía mal formada: excepción y fase `fallida`. Fichero `candidatos.json` ausente: excepción, fase fallida.
- Taxonomía cerrada: nunca se crea un subgénero; los 54 están en uso. `taxonomia_valida` lo comprueba cada semana.
- LLM sin clave / sin red: no aplica a esta fase.

**Calidad medida.**
- Muestra revisada a mano (`data/revision_clasificacion.csv`): 162 filas, de las que **147 tienen respuesta esperada**: correcto 107 (72,8 %), parcial 19, incorrecto 7, fuera_mal 7 (debía entrar y no entró), sin_subgénero 2, fuera_bien 5. La comprobación semanal `muestra_de_referencia` mide 62 de 69 «exactamente bien» (**89,9 %**, mínimo 85 %): usa solo las filas con campos `esperado`/`no_esperado`, las otras 78 cuentan solo como histórico. Dos cifras distintas para el mismo conjunto: conviene publicar ambas.
- Errores típicos documentados: deathcore leído como metalcore, electrónica como experimental-rock, versiones country sin familia, `post-hardcore|post-rock` sobrantes (The Notwist).
- `acuerdo_wikipedia` y `coherencia_fuentes` se calculan semanalmente (no recalculadas aquí).
- Precisión/cobertura por subgénero: **sin medir** (la muestra, 147 filas para 54 subgéneros, no da potencia; ~3 discos por subgénero).
- Cobertura: 1.391 discos sin subgénero (10,7 %), repartidos en familias por la fuente: country 953, blues 276, metal 127, hardrock 96, synthdark 2. O sea, **el 90 % de los «sin subgénero» son discos de fuentes de country y blues**, donde la etiqueta genérica «country» basta para la familia pero no para un subgénero.
- Descartes dudosos: `descartes_con_resenas` avisa de 7 con ≥ 2 reseñas; `revision_perdidos.csv`/`revision_descartes.csv` guardan lo ya revisado. Se estimó (§7, 8-dic) que 15–20 % de los 4.073 descartes «sin etiquetas» eran pérdidas reales (muestra de 45, estimación débil).

**Rendimiento.** 9–17 s en Action (medido, §5 bis); 1,6 s de núcleo en local (medido hoy). No es cuello de botella.

**Tolerancia a fallos.** Sin red no hay nada que falle. Un registro mal formado (p. ej. disco sin `fecha`) lanza `KeyError` y detiene toda la fase (no hay `try` por disco): un único disco malo bloquea la web. Sin medir con qué frecuencia ocurre; hoy no ocurre.

**Configuración y lo que está en el código.** Configurado: pesos, `max_subgeneros`, `apoyo_minimo_relativo`, `ajenos_*`, regex de no-disco, consolidación, `familia_de_la_fuente`. **Escrito en el código y no debería:** la tabla `PESOS` por defecto (duplica `pesos_origen`), el límite `len(n) <= 40` para etiquetas desconocidas, el patrón de troceo `, ; / and & +`, el umbral `puntos >= tope` y el orden de desempate; `max_etiquetas_musicbrainz` sí es de config. Los umbrales de la muestra (85 %) están en `validacion`.

**Librerías y alternativas.** Medidas ya (docs §N0.21/N0.23, sobre las 479 etiquetas con subgénero válido, no sobre discos): rapidfuzz 77 % de precisión / 27 % de respuesta, MiniLM 65 % / 31 %, NLI DeBERTa 50 % / 46 % (umbral 0,7), Essentia+Discogs-EffNet 56 % / 41 % sobre audio (licencia CC BY-NC-SA: no sirve). Sin medir: **estilos de Discogs** como vocabulario (≈ 500 estilos, volcado mensual CC0; 2.248 etiquetas de Discogs ya entran, 3,5 % del total de etiquetas por disco), la lista oficial de géneros de MusicBrainz (con relaciones «subgénero de»), y un clasificador supervisado por disco (regresión logística sobre las etiquetas, entrenado con las 11.622 clasificaciones existentes y evaluado en la muestra de 147). Estimación: el supervisado no mejora las reglas en lo que ya cubren, pero sí podría decidir el subgénero de los 953 discos country sin subgénero **si** hay etiquetas finas (sin medir cuántos las tienen: ver T-C2).

**Estado del arte.** Clasificación multietiqueta de género con taxonomías jerárquicas: lo habitual es combinar etiquetas sociales (Last.fm, MusicBrainz) con un modelo de texto o audio; el audio (Discogs-EffNet, MTG) es el que mejor generaliza pero ronda 55–60 % de acierto con 400 estilos (medido aquí: 63 % en top-5). Para listas cerradas y pocas etiquetas, las reglas con alias curados siguen siendo la línea base más difícil de batir (conclusión coherente con las medidas propias).

**Mejoras propuestas.** Marca de versión de reglas en cada disco; aislar errores por disco; sacar constantes a config; medir por subgénero; aprovechar descriptores de Discogs; evaluar los 1.391 sin subgénero por familia.

**Tareas propuestas — `clasificar`.**
| Id | Qué | Por qué | Cómo se valida | Esfuerzo | Depende |
|---|---|---|---|---|---|
| T-C1 | Un fallo por disco no debe parar la fase: `try/except` por disco que lo aparta con motivo «clasificación: registro dañado» | un disco malo hoy bloquea la web entera (sin medir frecuencia) | prueba con un disco sin `fecha` en `test_clasificar.py`; `validar` cuenta esos descartes | 1 | — |
| T-C2 | Medir cuántos de los 1.391 discos sin subgénero tienen etiquetas finas no mapeadas (listar etiquetas desconocidas por frecuencia entre ellos) y cuántos son country/blues genéricos | el 90 % de los sin subgénero son country y blues: decidir si falta alias o falta dato | informe en `data/` con tabla; objetivo: bajar 10,7 % → < 8 % | 2 | — |
| T-C3 | Ampliar la muestra de referencia a 300 filas **estratificadas por subgénero** (≥ 5 por subgénero) y publicar acierto por familia | 147 filas no miden 54 subgéneros; objetivo ya apuntado en §7 | comprobación `muestra_de_referencia` con desglose por familia | 3 (revisión humana por Claude, guardada en CSV) | — |
| T-C4 | Guardar `version_reglas` (hash de taxonomía + mapeo + config reglas) en `data/estado_fuentes.json` y en cada disco | 227 discos (1,7 %) están clasificados con reglas viejas y no hay forma de saberlo | prueba: cambiar un alias cambia el hash; `validar` avisa si hay discos con hash viejo | 1 | — |
| T-C5 | Sacar `PESOS`, `40`, el troceo y el desempate a `data/taxonomia.yaml → reglas` | regla «todo configurable» | prueba que cambiar un peso cambia el resultado | 1 | — |
| T-C6 | Medir si el tope `max_subgeneros: 4` recorta (770 discos lo alcanzan) | 5,9 % en el techo | comparar con tope 6 sobre la muestra; si no cambia el acierto, nada | 1 | T-C3 |

### Fase `mapear`

**Negocio.** Resuelve **una sola vez** cada etiqueta desconocida y la guarda en el mapeo (subgénero/«ninguno»), para que `clasificar_2` la use. Evita llamar a un servicio por disco y evita crear subgéneros.

**Entradas y salidas.** Entrada: `data/mapeo_etiquetas.csv` (columnas `etiqueta, subgenero, origen, fecha, veces, ejemplo, nota`; solo filas `pendiente`), `data/taxonomia.yaml` (alias, `reglas.palabras_de_genero`, `ninguno_sin_palabra_de_genero`), `config.enriquecimiento.llm`. Salida: el mismo CSV (con renombrado atómico; se guarda tras cada paso y cada 50 etiquetas de Wikidata). Origen por fila hoy (medido): `regla` 8.527, `llm` 3.021, `wikidata` 1.267, `palabras` 151, `taxonomia` 12. Fuera de la fase, `scraper/etiquetas_llm.py` (`exportar`/`aplicar`) lee/escribe `data/etiquetas_pendientes.json` y `data/respuestas_llm.json`.

**Servicios externos y límites.**
- **Wikidata** (`wbsearchentities` + `wbgetentities`, hasta 50 ids por lote): intervalo configurado 2,0 s por petición (`peticiones.intervalos.wikidata.org`). Documentación vigente (WDQS, verificada hoy): 5 consultas paralelas por IP, 60 s de proceso por minuto, 429 con `Retry-After`, `User-Agent` descriptivo obligatorio; el servicio v1 sigue hasta junio de 2027 y puede degradarse desde febrero de 2027 (no afecta a la API `w/api.php`, que es la que usa el código, pero conviene vigilar). El código envía el UA `music-release-tracker/0.1 (compatible…)`: genérico; Wikimedia pide contacto, **sin verificar** si basta.
- **Claude del plan Pro** (`claude-code-action` con `CLAUDE_CODE_OAUTH_TOKEN`): solo en el workflow, no en este módulo. Límites del plan: ventana de 5 h y cuota semanal compartida (sin cifra oficial fija; sin verificar hoy). `mapear.py` solo conoce la vía de **API de pago** (`MapeadorLLM`, `activo: false`): imprime «LLM: sin clave configurada» aunque lo que ocurre es que está apagada por decisión (mensaje engañoso).
- Modelos gratuitos locales (NLI, embeddings): medidos y descartados (ver `clasificar`).
- MusicBrainz, Deezer, ListenBrainz: no se usan aquí.

**Algoritmo.** Para cada etiqueta `pendiente` (máx. 1.000 por ejecución, por `veces` descendente):
1. Regla «sin palabra de género» (`tiene_palabra_de_genero`): si no contiene ninguna palabra del vocabulario de alias/genéricas/`palabras_de_genero` ni raíces pegadas (`core`, `wave`, `gaze`…) → «ninguno» (nombre, lugar, sello). Es la que más resuelve (8.527).
2. Regla de palabras (`por_palabras`): ventana deslizante de n-gramas (largo máx. 6) contra alias únicos; gana el más largo; empate o alias ambiguo → no responde.
3. LLM por API (apagado).
4. Wikidata: busca, filtra elementos cuyo nombre/alias coincide exactamente, comprueba que sea género musical (`P31` = Q188451 o Q105540327, o descripción con «genre»+«music/rock/metal/folk»), sube por `P279` hasta 3 niveles buscando un alias de la taxonomía. «Ninguno» con la cadena en la nota para poder proponer subgéneros.
Complejidad: reglas O(P·L²) con L ≤ 6; Wikidata O(P·(1 + niveles)) peticiones, ≈ 3–5 por etiqueta a 2 s = **~6–10 s por etiqueta** (estimado de la configuración; sin medir en Action).

**Concurrencia.** Ninguna (secuencial, un `Navegador` con el intervalo de 2 s por host). Wikidata permite 5 en paralelo, pero el ritmo propio es más prudente; no compensa paralelizar porque hoy hay 0 pendientes.

**Caché, idempotencia, reanudación.** El CSV es la caché permanente: una etiqueta resuelta no vuelve a consultarse (excepto que se borre la fila). Respuestas HTTP de Wikidata se guardan en `data/cache/http` 20 h. Si Wikidata no responde, la etiqueta sigue `pendiente` y se reintenta en la siguiente ejecución; tras 5 fallos seguidos sin ningún éxito la fase se corta sin error. Guarda cada 50, así que un corte pierde ≤ 50. Limitación: **una respuesta de Wikidata «ninguno» es definitiva**; si Wikidata cambia (alguien añade el elemento), la etiqueta nunca se reintenta. 1.267 filas de Wikidata: 1.104 «ninguno» (87 %) y solo 163 con subgénero; de las notas, 734 «Wikidata no tiene un elemento con ese nombre». O sea, **Wikidata aporta poco**: 163 etiquetas útiles frente a 494 de Claude y 151 de la regla de palabras.

**Escenarios (pruebas: `test_mapear_palabras.py` 2, `test_etiquetas_llm.py` 6, `test_llm.py`, `test_web_y_fases.py` para «Wikidata sin respuesta» y ciclos).**
- Nominal: «blackgaze» → black-metal|shoegaze por Wikidata. Borde: etiqueta de más de 6 palabras → la regla no responde; ciclos de `P279` (`vistos`). Esquina: etiqueta ambigua (alias con 2 subgéneros) → la regla de palabras no responde, Wikidata puede dar varios `a|b`. Error: Wikidata 429/timeout → `None` → sigue pendiente; JSON mal formado → `None`.
- Taxonomía cerrada: Wikidata solo apunta a ids existentes (sale de `tax.alias`); `etiquetas_llm.aplicar` rechaza cualquier id inventado y solo toca filas aún `pendiente` (probado), y limita a 3 subgéneros por etiqueta.
- LLM sin clave: la rama se omite; en el workflow, sin `CLAUDE_CODE_OAUTH_TOKEN` el paso «¿Hay etiquetas pendientes?» termina con n=0. Respuesta mal formada del LLM: `aplicar` imprime «formato inválido» y devuelve 1 sin aplicar nada (el paso es `continue-on-error`). Sin red: ver arriba.
- **Hallazgo:** la regla «sin palabra de género» tiene falsos «ninguno»: de las 1.829 etiquetas con origen `llm` que no tenían palabra de género, Claude asignó subgénero a 31 (**1,7 %**, medido; p. ej. `dsbm`, `jangly`, `kosmiche`, `countrypolitan`, `Canterbury Scene`). Como la regla corre antes y es definitiva, esas etiquetas se pierden sin que nadie las vea. En las 8.527 etiquetas `regla` serían ≈ 145 (extrapolación, sin medir).

**Calidad medida.** Regla de palabras: 71,7 % de acierto, 11,6 % de respuesta contra las respuestas `llm` (sesgo de selección: ver corrección 3); sobre las 151 que sí aplicó, acierto **sin medir** (no hay referencia independiente). Wikidata: sin referencia independiente. Claude: 3.021 respuestas, sin auditoría humana registrada. `mapeo_sin_pendientes` (ids válidos y pendientes) está en verde.

**Rendimiento.** 4,6 min o 19 min (dos cargas distintas en la documentación; con 0 pendientes hoy, ≈ segundos). Medido: sin tiempos de la última ejecución (`estado_pipeline.json` solo guarda la fase `web` de la ejecución parcial del 11-dic).

**Tolerancia a fallos.** Fallo de Wikidata → pendiente; fallo del LLM de pago → `llm.error` y se sigue con Wikidata; escritura atómica del CSV. Fallo no cubierto: `etiquetas_llm.aplicar` se ejecuta fuera de `pipeline.py` y fuera de `estado_pipeline.json`, así que si se corta entre `aplicar` y `--desde=clasificar_2` el estado no lo registra (la diaria reanudaría desde el estado anterior; las respuestas ya están en el CSV, sin pérdida).

**Configuración y código.** Configurable: `palabras_de_genero`, `ninguno_sin_palabra_de_genero`, `llm.*`. **En el código:** `GENERO_MUSICAL` (ids Q188451/Q105540327), `PROFUNDIDAD = 3`, el límite de 6 palabras, el vocabulario de exclusión (`the, and, new, music…`), las raíces pegadas (`core, wave, gaze…`), la regla `5 fallos y 0 éxitos`, 1.000 por defecto, 50 por lote, `limit: 7` en la búsqueda. El prompt de Claude está **en el workflow**, no en `data/`.

**Librerías y alternativas.** Wikidata por SPARQL (una consulta con `VALUES` resolvería cientos de etiquetas a la vez; `wbsearchentities` hace 1–5 peticiones por etiqueta), Discogs styles, MusicBrainz genres (las etiquetas de MB con su relación «subgénero»), Last.fm `tag.getInfo` (clave gratis, sin usar). Medido y descartado: embeddings y NLI (arriba). Ganancia estimada de Discogs/MB genres: sin medir; como Wikidata solo resolvió 163 de 1.267 (13 %), una lista curada local de géneros con sus padres podría igualarlo sin red, pero no hay prueba.

**Estado del arte.** Normalización de etiquetas sociales a una ontología (Last.fm → géneros) se hace con coincidencia de cadenas, embeddings o enlazado a bases de conocimiento (Wikidata/DBpedia); con vocabulario cerrado y pocas etiquetas, la coincidencia curada más un LLM ocasional con salida restringida a la lista (como aquí) es el estándar práctico; el enlazado a Wikidata rinde poco en jerga de escena.

**Mejoras propuestas.** Auditar los 31 falsos «ninguno»; reintentos escalonados de los «ninguno» de Wikidata (p. ej. a los 180 días); incorporar `etiquetas_llm` al orquestador; sacar constantes y el prompt a `data/`.

**Tareas propuestas — `mapear`.**
| Id | Qué | Por qué | Cómo se valida | Esfuerzo | Depende |
|---|---|---|---|---|---|
| T-M1 | Auditar la regla «sin palabra de género»: pasar las 8.527 etiquetas `regla` por la regla de palabras y por Wikidata (solo lecturas, 2 s) o por Claude y listar discrepancias; añadir al vocabulario las raíces que falten (`dsbm`, `jangly`, `kosmiche`, `countrypolitan`…) | 1,7 % de falsos «ninguno» medido; se pierden en silencio | prueba que las 31 etiquetas conocidas ya no caen en «ninguno» | 2 | — |
| T-M2 | Conjunto de referencia fijo de etiquetas (300, revisadas por Claude y guardadas en CSV) para medir regla de palabras, Wikidata y alternativas sin sesgo | las cifras 88/56 no se reproducen (71,7/11,6) | comprobación semanal `mapeo_referencia` en `validar.py` | 2 | — |
| T-M3 | Reintento escalonado de los «ninguno» de origen `wikidata` (no `regla`) a los 180 días y con tope por ejecución | una respuesta negativa es definitiva hoy | prueba con fecha vieja; contador en la salida | 1 | — |
| T-M4 | Corregir el mensaje «LLM: sin clave» (distinguir apagado de sin clave) y documentar que Claude entra por el workflow | mensaje engañoso | prueba de texto | 1 | — |
| T-M5 | Meter `etiquetas_llm exportar/aplicar` como fase opcional del orquestador, con su estado | hoy queda fuera de `estado_pipeline.json` | prueba de `--fases=` | 2 | — |
| T-M6 | Medir cuánto aporta Wikidata (163 útiles de 1.267) frente a su coste y decidir si se mantiene | ~6–10 s por etiqueta por 13 % de utilidad | informe de coste/beneficio | 1 | T-M2 |

### Fase `clasificar_2`

**Negocio.** Vuelve a ejecutar `clasificar` para que las etiquetas que `mapear` acaba de resolver cuenten en los discos. Sin ella, cada etiqueta nueva tardaría una semana en reflejarse.

**Entradas y salidas.** Las mismas que `clasificar` (módulo idéntico: `("clasificar_2", "scraper.clasificar", [])`); lee el mapeo ya actualizado y reescribe `discos.json`, `descartados.json` y el mapeo (las desconocidas nuevas quedan `pendiente` para la **siguiente** ejecución). Servicios externos: ninguno.

**Algoritmo, complejidad y concurrencia:** idénticos a `clasificar` (1,6 s de núcleo; 16 s en Action, medido). **Idempotencia:** total; si el mapeo no cambió, el resultado es byte a byte el de `clasificar` (no comprobado byte a byte; sí por diseño: función pura de las entradas). **Reanudación:** como cualquier fase, se repite entera si falla; el workflow la usa de punto de entrada (`--desde=clasificar_2`) tras aplicar las respuestas de Claude.

**Escenarios.** Nominal: etiqueta resuelta por Wikidata pasa a contar. Borde: si `mapear` no resolvió nada, el trabajo es redundante (gasto de 16 s, no de red). Error: si `mapear` falla, el orquestador se para antes (la fase no se ejecuta con datos a medias). Esquina: etiquetas que `clasificar_2` descubre como desconocidas **no se mapean en esa misma carga**; solo en la siguiente (retraso de una semana; medido hoy: 39 etiquetas desconocidas, p. ej. `girl group`, `sacred bones`, al reclasificar; no son pendientes todavía).

**Calidad medida.** Igual que `clasificar`; el efecto propio de la segunda pasada (discos que ganan subgénero por lo que mapeó `mapear`) **sin medir**: el orquestador no guarda el antes/después. Con 0 pendientes en el CSV el efecto esperado hoy es ≈ 0.

**Rendimiento.** 16 s (medido, §5 bis). **Tolerancia a fallos y configuración:** las de `clasificar`. **Librerías/alternativas:** sustituirla por una sola pasada que llame a `mapear` en memoria (función `resolver` sobre las desconocidas y reclasificar en el mismo proceso) ahorraría una lectura/escritura de 13.000 discos y un commit de la fase en la Action; ganancia ≈ 16 s y un commit (estimada). **Estado del arte:** no aplica.

**Mejoras propuestas.** Medir el efecto real y, si es ≈ 0 en carga normal, ejecutarla solo cuando `mapear` haya cambiado el CSV (comparar hash del mapeo antes/después y saltar con «sin cambios»).

**Tareas propuestas — `clasificar_2`.**
| Id | Qué | Por qué | Cómo se valida | Esfuerzo | Depende |
|---|---|---|---|---|---|
| T-D1 | Registrar en `estado_pipeline.json` cuántos discos cambian de subgénero entre `clasificar` y `clasificar_2` y cuántas etiquetas resolvió `mapear` | no se sabe si la segunda pasada sirve | número visible en `docs/estado.md` tras una carga | 1 | — |
| T-D2 | Saltar `clasificar_2` si el hash del mapeo no cambió | ahorra 16 s y un commit | prueba con mapeo igual (nota «sin cambios») | 1 | T-D1 |

### Fase `artistas`

**Negocio.** Para cada artista principal de los discos publicados guarda **origen** (ciudad, país, tipo, año de inicio, enlace a Wikidata), **discografía** (álbumes y EP de MusicBrainz), **popularidad del disco** (oyentes y escuchas, ListenBrainz) y **fama del artista** (oyentes en ListenBrainz y seguidores en Deezer), con la que la web ordena los discos conocidos primero. Alimenta la ficha de artista y el orden por fama.

**Entradas y salidas.**
- Entradas: `data/discos.json` (campos `mbid_artistas[0]`, `mbid`, `deezer.id`, `artista`), `data/cache/artistas.json` (caché), `data/cache/http` (si está), `data/fama_artistas.json`, `data/popularidad.json`.
- Salidas: `data/cache/artistas.json` (`{mbid: {nombre, origen{ciudad,pais,tipo,inicio,wikidata}, wd_visto, discografia[{t,a,tipo,sec,rg}], fecha_discografia}}`, 12,1 MB); `data/artistas.json` (solo los de los discos actuales, 12,1 MB); `data/popularidad.json` (`{mbid_disco: {oyentes, escuchas}}`, 7.463); `data/fama_artistas.json` (`{lb:{mbid:oyentes}, dz:{id:{fans,fecha}}, dz_disco:{id_album:id_artista}}`, 8.149 / 9.182 / 10.748 entradas). `parecidos_artistas.json` **no se produce** en la carga (ver hallazgo).

**Servicios externos y límites.**
- **MusicBrainz** `artist/{mbid}?inc=genres+tags+url-rels` y `release-group?artist=…&limit=100`: 1 petición/s de media y `User-Agent` identificable (regla del proyecto y del servicio; la página de límites no respondió hoy, **sin verificar** la redacción actual); el código usa 1,1 s y reintenta 503 hasta 5 veces. Limitación real: `limit=100` **sin paginar** → artistas con más de 100 release-groups quedan con la discografía truncada (sin medir cuántos).
- **ListenBrainz** (`/1/popularity/artist`, `/1/popularity/release-group`, `labs…/similar-artists`): documentación vigente (verificada hoy): **una llamada por segundo**, cabeceras `X-RateLimit-*` (`Reset-In` recomendado), 429 si se excede, límites mayores con token de usuario; el máximo de MBIDs por POST depende de `MAX_ITEMS_PER_GET` y **no está documentado** (el código usa lotes de 100, que funcionan). Las respuestas incluyen `null` para los sin datos.
- **Deezer** `album/{id}/tracks` y `artist/{id}`: ritmo configurado 0,25 s; su cuota oficial no figura en la página que probé (**sin verificar**; otras fuentes citan 50 consultas por 5 s).
- Wikidata, Claude, modelos locales: no se usan aquí (el enlace `wikidata` del artista se guarda para la biografía de Wikipedia, N9.40).

**Algoritmo (`artistas.py`).**
1. Lee los discos; cuenta artistas por número de discos (8.118 artistas en 9.587 discos con `mbid_artistas`, de 13.013).
2. Para cada MBID, de más a menos discos: si falta `origen` o `wd_visto`, pide la ficha (primero la caché HTTP sin mirar edad, si no, la API); si la discografía no existe o tiene más de 60 días, pide los release-groups. Corta al llegar a `max_consultas` (4.000) o ante un bloqueo (`Bloqueado` → parar y avisar). Guarda cada 100 artistas y al final.
3. Popularidad: POST en lotes de 100 de **todos** los `mbid` de disco, pausa 1,5 s; borra del fichero los que ahora no tienen oyentes.
4. Fama: ListenBrainz en lotes de 100 (todos los artistas, cada vez), Deezer: id del artista a partir de las canciones del disco (`album/{id}/tracks`) y ficha `artist/{id}`; refresco a 90 días, tope 4.000 por ejecución, guarda cada 200.
Complejidad: O(A) peticiones a MusicBrainz (hasta 2 por artista), O(D/100) a ListenBrainz, O(D + A) a Deezer; el tiempo es el de las esperas: 8.118 × 2 × 1,1 s ≈ **4,9 h** si hubiera que pedirlo todo, 4.000 consultas ≈ 73 min por ejecución.

**Concurrencia.** Ninguna: todo en un hilo (`hilos_musicbrainz: 4` existe para `recoger`, no para esta fase). Las esperas de ListenBrainz y Deezer se suman a las de MusicBrainz. Ganancia posible: lanzar MusicBrainz, ListenBrainz y Deezer en 3 hilos (hosts distintos con límites independientes) bajaría el total al del más lento (**estimado**, sin medir).

**Caché, idempotencia, reanudación.** Idempotente: salvo caducidades, una segunda pasada no hace peticiones (el origen se guarda con `wd_visto` y la discografía con fecha). Reanudación **por contenido**: lo hecho tiene entrada en `cache/artistas.json`, así que la siguiente ejecución sigue por los artistas aún sin datos, ordenados siempre igual; el tope de 4.000 se gasta solo en lo pendiente. Medido: caché con 8.162 entradas (44 artistas ya no están en los discos), discografía consultada en 8.109, **fechas de discografía en 6 días distintos (29-nov a 8-dic)**: todo caducará a la vez entre el 28-ene y el 6-feb-2027 (ráfaga de ≈ 8.100 consultas = 2 ejecuciones; sin escalonar). Popularidad y fama de ListenBrainz **no tienen caché ni caducidad**: se piden las 9.587 + 8.118 cada ejecución (≈ 96 + 82 llamadas × 1,5 s ≈ **4,5 min** por ejecución, estimado). Deezer de fama sí caduca a 90 días (fechas 4–8 dic: caducan 4-mar-2027).

**Hallazgos graves (medidos).**
1. **`wd_visto` = falso en las 8.162 entradas** (y `wikidata` ausente en todas): el código actual (N9.40) exige `wd_visto` y pide otra vez la ficha de **todos** los artistas. En la próxima carga se gastan ≈ 8.118 consultas a MusicBrainz (≈ 2 ejecuciones de tope 4.000, ≈ 2,5 h solo de fichas) además de las discografías. El enlace a Wikidata (para biografías) llegará solo cuando termine esa recarga. Si la caché HTTP de la Action contiene aún la ficha con la URL anterior no sirve (la URL cambió a `…inc=genres+tags+url-rels`).
2. **`parecidos_artistas` (N9.31) solo se ejecuta con `--solo-fama`**; el orquestador llama a `artistas` sin argumentos, así que `data/parecidos_artistas.json` no existe en `datos` y la web no tiene «artistas parecidos». `scraper/web.py` lo lee solo si existe (no falla).
3. **Fallos de ficha no se recuerdan:** si MusicBrainz devuelve 404/500 para un artista (MBID fusionado), `e` queda vacío, no se guarda nada y se reintenta (2 consultas) en cada ejecución para siempre. Hoy no hay ninguno (todos los artistas de los discos están en la caché), pero el riesgo es una fuga de cuota a largo plazo.
4. `limit=100` sin paginar: discografías truncadas en artistas prolíficos (sin medir cuántos).
5. ListenBrainz y Deezer-fama se llaman con `urllib` directo, **fuera de `Navegador`**: sin `robots.txt`, sin detección de bloqueo/captcha y sin el intervalo común; el 429 de ListenBrainz solo duerme 10 s y sigue con el siguiente lote.

**Escenarios.**
- Nominal: artista con MBID → origen, país, discografía (medido: país en 7.400 de 8.118 artistas = 91,2 %; ciudad en 4.086 = 50,3 %; discografía 8.109 = 99,9 %, de ellas 9 vacías).
- Borde: artista sin MBID (3.426 discos sin `mbid_artistas`, 26 %): no se pone nada (regla del proyecto: no inventar). Esquina: dos artistas con el mismo nombre → no se mezclan porque todo va por MBID; Deezer: varios artistas en las canciones → se elige el más repetido y parecido al nombre (`artista_deezer`, 0,85). Error: sin red → `ConnectionError` → se guarda lo ya pedido y la fase termina con éxito (la cobertura baja; la comprobación `origen_artistas` ≥ 80 % lo vigila); bloqueo (captcha, 403) → se para, se imprime el aviso, **pero la fase termina con código 0**: no queda estado «fallida» ni aviso distinto del texto del registro. Lote de ListenBrainz sin respuesta → reintento 3 veces (2 s, 6 s), si no se salta el lote.
- Taxonomía, LLM: no aplican.
- Pruebas existentes: `test_parecidos_artistas.py`; para el resto de la fase, **no hay prueba directa de `main()`** (se cubre con `test_web_y_fases.py` solo la orquestación): sin verificar a fondo.

**Calidad medida.** `origen_artistas` 91,5 % (≥ 80 %), `discografia_artistas` 100 %, `popularidad_discos` 77,4 % (≥ 5 %), `fama_cobertura` 96,6 % (12.299 de 12.727, ≥ 95 %: margen de solo 1,6 puntos). Precisión del país/ciudad: **sin medir** contra una referencia independiente (se confía en MusicBrainz). 220 artistas con MBID sin oyentes en ListenBrainz.

**Rendimiento.** 12 min en la carga completa del 8-dic y 28 min en otra (dos cargas distintas, medido en docs); con la recarga forzada por `wd_visto` será mucho más (≈ 2,5–5 h repartidas en 2 ejecuciones, estimado). `estado_pipeline.json` solo guarda segundos por fase; no separa ni las llamadas ni la caché (§6 punto 1).

**Tolerancia a fallos.** Escrituras atómicas (`guardar_json`); guardado cada 100 artistas (un corte pierde ≤ 100 fichas); un fallo de red no rompe nada; MusicBrainz 503 con 5 reintentos; bloqueo → parar. Fuga: el bloqueo no marca la fase como fallida y el corte a 320 min de la Action puede llegar en mitad del bucle (se pierden ≤ 100 artistas).

**Configuración y código.** En `data/config.yaml → artistas`: `max_consultas`, `refrescar_discografia_dias`, `tipos_discografia`, `popularidad.*`, `fama.*`, `parecidos.*`. **En el código:** `API_MB`, `limit=100`, reintentos (3) y esperas (2/6/10 s) de `_abrir_con_reintentos`, umbral 0,85 de nombre de artista en Deezer, `i % 100`, `consultas % 200`, URLs de Deezer.

**Librerías y alternativas.**
- **Volcado de MusicBrainz** (`artist.tar.xz` ≈ 2 GB, JSON, dos veces por semana): origen, tipo, inicio, enlaces a Wikidata de los 8.118 artistas sin una sola petición; coste: descarga y filtrado en Action (sin medir). Es la alternativa más rentable a la recarga forzada del hallazgo 1 (~2,5 h de MusicBrainz).
- **Wikidata por SPARQL** (lotes de cientos de MBIDs `P434` → país, fecha de formación, miembros): cubre ficha de artista sin tocar MusicBrainz; límite WDQS 5 paralelas y 60 s/min (verificado hoy).
- **ListenBrainz** ya en uso; **Last.fm** (`artist.getInfo`, clave gratuita) para oyentes y artistas parecidos; **TheAudioDB** para biografía/género del artista (ya integrado en `enriquecer`).
- Reducir llamadas: pedir release-groups con `inc=` y filtrar por `type` en la propia consulta (`type=album|ep`) ahorra tamaño, no peticiones.

**Estado del arte.** Los catálogos abiertos (MusicBrainz, Wikidata, Discogs) se explotan hoy por volcados periódicos y APIs solo para lo nuevo; la popularidad abierta es ListenBrainz (no hay equivalente a Spotify gratuito). Es el patrón que propone el primer pase de este documento (§ volcado MB).

**Mejoras propuestas.** Ver tareas.

**Tareas propuestas — `artistas`.**
| Id | Qué | Por qué | Cómo se valida | Esfuerzo | Depende |
|---|---|---|---|---|---|
| T-A1 | Escalonar la recarga forzada por `wd_visto`: limitarla a ≈ 1.000 fichas por ejecución (los de más discos primero), sin bloquear la discografía ni la popularidad | evitar 8.118 consultas de golpe en la próxima carga | recuento de consultas de la fase ≤ tope; `wikidata` presente en ≥ 90 % de artistas con enlace | 2 | — |
| T-A2 | Llamar a `parecidos_artistas` desde `main()` (o fase propia) con su tope `maximo: 9000` | N9.31: el fichero no existe en `datos` | `data/parecidos_artistas.json` con ≥ 60 % de artistas; prueba de `main` que la llama | 1 | — |
| T-A3 | Guardar fallos de ficha (`origen: {}` + `fecha` de intento) con reintento a 30 días | evitar fuga de cuota | prueba con 404 simulado: no se repite en la segunda pasada | 1 | — |
| T-A4 | Escalonar caducidades: `refrescar_discografia_dias` + desplazamiento por MBID (hash 0–14 días) | todo caduca del 28-ene al 6-feb (≈ 8.100 consultas) | histograma de `fecha_discografia`: ninguna semana > 15 % | 1 | — |
| T-A5 | Caducidad y reutilización para popularidad y fama de ListenBrainz (guardar fecha; pedir solo nuevos o > 14 días) | ≈ 4,5 min y ≈ 180 llamadas inútiles por ejecución | número de llamadas en el registro | 1 | — |
| T-A6 | Usar `Navegador` (o un envoltorio común) también para ListenBrainz y Deezer-fama: `robots.txt`, bloqueo→parar, `X-RateLimit-Reset-In` | regla del usuario de parar ante bloqueo; hoy es `urllib` directo | prueba con 429/403 simulados que marca la fase | 2 | — |
| T-A7 | Que un bloqueo deje la fase en estado «aviso/fallida» en `estado_pipeline.json` y en `docs/estado.md` | hoy sale con 0 | prueba con `Bloqueado` | 1 | — |
| T-A8 | Paginar release-groups (`offset`) cuando haya ≥ 100 y medir cuántos artistas se truncan | datos truncados, sin medir | recuento antes/después | 1 | — |
| T-A9 | Probar el volcado `artist.tar.xz` de MusicBrainz: tiempo de descarga/filtrado en Action y % de los 8.118 artistas que resuelve | quitar ≈ 2,5–5 h de MusicBrainz por recarga | comparar origen del volcado con `artistas.json` (≥ 99 % coincidencia de país) | 3 | — |
| T-A10 | Ejecutar ListenBrainz, Deezer y MusicBrainz en paralelo (3 hilos, uno por host) | el tiempo pasa de la suma al máximo (estimado) | tiempo de la fase en `estado_pipeline.json` antes/después | 2 | T-A6 |
| T-A11 | Prueba de `artistas.main()` con red simulada (nominal, bloqueo, 429, corte a mitad, reanudación) | no hay prueba directa | `pytest tests/test_artistas.py` | 2 | — |

### Resumen de esta sección (línea E)
Lo que **no se pudo medir** y por qué: tiempos y llamadas por fase de la última carga (`estado_pipeline.json` solo guarda la ejecución parcial del 11-dic), precisión por subgénero (muestra pequeña), calidad de país/ciudad (sin referencia independiente), límites oficiales de Deezer y la redacción actual de los de MusicBrainz (la página no respondió), límites del plan Pro (no hay cifra pública verificable desde aquí), efecto de la segunda pasada de clasificar. **25 tareas propuestas** (T-C1…T-C6, T-M1…T-M6, T-D1…T-D2, T-A1…T-A11), en las tablas de cada fase.


### C.9 Mediciones y decisiones de cierre (13-dic-2026, línea de datos)

Medido sobre la rama `datos` (18.637 candidatos, mapeo de 12.978 etiquetas), reclasificando en memoria con `clasificar_disco`:

- **T-C6 (tope `max_subgeneros`): se queda en 4.** 909 discos (4,9 %) llegan al tope de 4; con tope 6 solo cambia el resultado de 328 (1,8 %) y la media pasa de 1,237 a 1,260 subgéneros por disco. No compensa ensuciar las fichas: sin cambio.
- **T-C2 (discos sin subgénero): la causa no son etiquetas finas sin mapear.** De 5.281 candidatos sin subgénero (incluye los que luego se descartan como ajenos), 3.239 traen etiquetas no genéricas, pero las más repetidas son ruido o fuera de alcance: `reviews` 809, `electro` 577, `album reviews` 501, `electronic` 465, `hip hop` 388, `jazz` 373, `metal` 276, `dance` 235, `r&b` 227+187, `news` 212. Lo que sí sería nuestro y se queda sin subgénero es `country music` (97), `folk, world, & country` (130), `soul` (120) y `funk / soul` (100): son géneros genéricos de familia (country/folk), no un subgénero. Cifra a perseguir: no está en el vocabulario, sino en el filtro de ajenos y en las etiquetas de ruido de las revistas (`reviews`, `news`, `albums`) que podrían ir a `ignorar` de `data/taxonomia.yaml` (propuesta, no se ha tocado: la taxonomía es cerrada y la decide el usuario). Los 2.042 sin ninguna etiqueta útil dependen de las fuentes de etiquetas, no del clasificador.
- **T-M6 (Wikidata en `mapear`): se mantiene.** Del mapeo, `wikidata` resolvió 163 etiquetas con subgénero y 1.104 con «ninguno» (12,9 % útiles); `palabras` resolvió 151 y `llm` 494 útiles. Es una respuesta que se guarda para siempre (no se repite) y T-M3 ya limita los reintentos de los «ninguno» (180 días, ≤ 200 por ejecución), así que el coste (~6–10 s por etiqueta) es una vez por etiqueta. Orden recomendado (ya es el del código): regla de palabras primero, Wikidata después.
- **T-M5 (`etiquetas_llm exportar/aplicar` como fase opcional): descrita, sin tocar `pipeline.py`.** Añadir en `pipeline.py` una fase `etiquetas_llm` (opcional, `fases_no_criticas`) tras `mapear`: `python -m scraper.etiquetas_llm exportar` escribe `data/cache/etiquetas_pendientes.json` (≤ 300) y, si `CLAUDE_CODE_OAUTH_TOKEN` está presente, el workflow deja a Claude responder y `aplicar` las vuelca con origen `llm`; sin token, la fase se marca «omitida» (no fallida) en `estado_pipeline.json`. Prueba: fase presente en `FASES` y orden `mapear < etiquetas_llm < clasificar_2`.
- **Sin hacer en esta pasada:** T-A9 (probar el volcado `artist.tar.xz`: es una descarga de cientos de MB, se mide en una Action, no en la sesión), T-C3/T-M2 (muestras de 300 filas revisadas por Claude: necesitan una revisión de etiquetas que no se puede dar por hecha sin mirarlas una a una) y T-M1 (auditoría de las 8.527 etiquetas `regla`, ídem).
<!-- fin N9.81-C -->

## N9.81-D. Fases informe, portadas, web, referencias, validar y auditoria + workflows

Autor: línea F (14-dic-2026). Todo lo de abajo sale de leer `scraper/{pipeline,informe,portadas,web,referencias,validar,auditoria}.py`, los seis workflows, las
ejecuciones reales de GitHub (`gh api …/actions/runs`, registros de #89, #93, #94, #95, #96, #97) y de ejecutar el código real en local sobre los datos de la rama `datos`
(4 núcleos, Python 3.13; `python -m scraper.ramas superponer --excluir=data/cache/http/`). «Medido» = con esas fuentes; «sin medir» = no se pudo.

### D.0 Hallazgos graves de esta parte (ordenados por gravedad)

1. **La caché de páginas y lecturas ya no se guarda** (medido, registro de #96): el paso `actions/cache/save` acaba con `Maximum call stack size exceeded` → «Cache save failed»
   y el paso sigue en verde. Última vez que guardó: #92 (10-dic, 370 MB). Causa probable (sin confirmar): `data/cache/http` tiene ~127.000 ficheros y la librería de
   GitHub revienta la pila al listarlos (es el mismo error que ya tumbó `setup-python` en #94 y #95, arreglado con `cache-dependency-path`). Consecuencia: la relanzada #97
   que «aprovecha la caché» no tiene nada nuevo que aprovechar.
2. **La caché de Actions está acotada por rama** (medido: #96 restauró `lecturas-47827807825`, la #81 del 7-dic, y no la #92 más reciente de `main`). GitHub busca primero en la
   rama que lanza la ejecución y luego en la predeterminada; las cargas lanzadas desde `claude/…` solo ven cachés de esa rama. Cada rama arranca «en frío» y las cachés caducan a los 7 días.
3. **Una parada a los 320 min deja el paso de validación sin guardar nada** (medido en #96): el árbol de trabajo queda con ficheros modificados de la fase cortada y
   `git pull --rebase` falla 3 veces con «You have unstaged changes»; el `for` termina con éxito, así que **ni la validación ni nada se sube y todo sale verde**. Se suma al hallazgo 6 de §4 de arriba.
4. **El `estado_pipeline.json` se pisa**: una ejecución con `--fases=web` (como #93) crea un estado nuevo con las demás fases «hecha · no pedida» y **borra los tiempos de la última carga completa** (el fichero actual solo conserva `web: 6 s`). No hay histórico de tiempos por fase (solo el registro de GitHub, que caduca).
5. **Las fases `validar` y `auditoria` del pipeline usan resultados del navegador viejos**: la prueba en navegador (`web.mjs`) se ejecuta *después* del pipeline, en el paso «Validación automática». Dentro del pipeline `validar` lee `data/validacion_web.json` de la ejecución anterior; luego el paso final vuelve a ejecutar `validar` pero **no** `auditoria`, y no sube `docs/auditoria-mensajes.md`.
6. **El paso de validación estuvo roto del 8 al 11-dic sin que nadie lo viese** (medido en el registro de #89): `git add` sin `-f` sobre `docs/capturas` (ignorada) acabó con código 1; como el paso es `continue-on-error`, la ejecución salió verde y la validación no se guardó. Corregido el 11-dic (`abad38751`).
7. **Programación `schedule` con retrasos de 11–17 h** (medido: el cron de las 04:47 UTC arrancó a las 15:57, 18:27, 20:15 y 21:26 los días 8–11). «Reanudar cada día» no es «cada 24 h exactas»; además cada día vacío cuesta 8 min de Actions (6 min son el navegador sobre datos que no han cambiado).
8. **La web (`scraper.web`, 7,5 s) no se puede publicar sola**: `publicar.yml` solo regenera la previa (`--previa`); para que un cambio de `web.py` llegue al sitio hay que pasar por la cola `datos` (`semanal.yml --fases=web`: ≥ 9 min con el navegador, ~2 min de commit a git y bloqueada si hay una carga larga). Ver §D.3 y §D.9.
9. `scraper.portadas` (copia de portadas de revistas) **no respeta la regla de parar ante un bloqueo** (403/429/503: marca la portada y sigue con la siguiente) y no consulta `robots.txt` ni usa la capa común `scraper/http.py`. Nunca se ha ejecutado en Actions todavía (no existe `site/img/ext`, 235 pendientes).
10. `site/data/discos.json` (5,0 MB; 1,36 MB comprimido) **ya no lo pide la web** (`site/app.js` solo lo nombra en un comentario); lo usan las pruebas y `validar`. Se genera, se sube a `datos` y se publica en cada carga.

### D.1 Fase `informe` (`scraper/informe.py`, 291 líneas)

**Negocio.** Escribe `docs/informe.md`: resumen de cobertura, comparación con el «mercado» (cuántos discos de la web salen en cada fuente por mes), antelación, acierto del subgénero,
calidad de datos, duplicados sin unir, muestra revisada a mano, discos por familia, estado de fuentes, descartes y etiquetas pendientes. Lo lee una persona y `validar` (`informe_secciones`).

**Entradas/salidas.** Lee `discos.json` (42 MB), `descartados.json`, `estado_fuentes.json`, `mapeo_etiquetas.csv`, `taxonomia.yaml`, `fuentes.yaml`, `revision_clasificacion.csv`. Escribe solo `docs/informe.md`. Sin red, sin servicios externos.

**Algoritmo.** Una pasada por `discos` para cada tabla: contadores por familia y fuente O(N·F); por mes/familia/fuente O(N·f); acuerdo de subgénero con alias de la taxonomía O(N·e);
coherencia con fuentes especializadas O(N·f); **duplicados**: agrupa por artista normalizado y compara títulos de dos en dos con `similitud` → O(Σ kₐ²) por artista (k = discos del artista; el peor caso real es un artista con decenas de discos; en total <1 s); el resto es formateo. Memoria: 379 MB (medido), dominada por cargar `discos.json`.

**Concurrencia / caché / reanudación.** Secuencial. Idempotente (sobrescribe) pero **no atómico**: se abre el fichero y se escribe de golpe; una muerte a mitad deja un informe truncado. No hay caché ni reanudación (no hace falta: 2 s).

**Escenarios (leyendo el código).**
- Nominal: 1,9 s (medido en local; 2–4 s en Actions, medido en #89).
- Borde: sin `revision_clasificacion.csv` o sin mapeo → omite la sección (comprobado en el código: `os.path.exists`).
- **Fase anterior incompleta o fichero ausente**: `_leer` devuelve `[]`/`{}` y el informe se escribe **vacío y con éxito** (0 discos, «—» en los porcentajes). No hay protección contra «cero discos». Es la forma de que un `recoger` roto pase desapercibido aquí.
- Fichero corrupto (JSON truncado): `json.load` lanza `ValueError` → fase `fallida` (código 1) y el pipeline para; correcto.
- Disco sin las claves `familias`, `resenas`, `fuentes` o `subgeneros` → `KeyError` (se usan con `d["…"]` en lugar de `.get`); no pasa hoy porque `consolidar` las escribe siempre, pero no hay prueba de esquema aquí.
- Sin red: no usa red.

**Rendimiento.** 1,9 s y 379 MB en local; 2–4 s en Actions (#89). No es cuello de botella.

**Tolerancia a fallos.** Si falla, el pipeline marca `fallida`, y como `informe` va antes de `portadas` y `web`, **un fallo del informe (un adorno) impide publicar la web** hasta que se arregle o se relance con `--fases`. Debería ser una fase «no crítica».

**Configuración / lo escrito en el código.** Texto fijo que debería salir de datos: «Ventana … (5 meses atrás)» (cifra de `config.yaml → ventana`), la frase «Frente a Album of the Year: No se puede hacer» (estado de una fuente que está en `estado_fuentes`), el aviso «en esta primera carga no sé cuándo anunció cada web…» (obsoleto: ya existe `detectado`), `MESES` en español, los límites `[:10]`, `[:12]`, `[:15]`, `[-6:]`, `[:4]` y el umbral de similitud 0,75. Ningún dato de negocio, pero sí frases que envejecen.

**Librerías y alternativas.** Solo la biblioteca estándar y `util.similitud` (**corregido el 12-dic en N9.81-E: usa `difflib`, no rapidfuzz**). Alternativa: generarlo como JSON y pintarlo con una plantilla; no compensa.

**Estado del arte.** Los equivalentes (Great Expectations, dbt docs, Soda) generan «informes de calidad de datos» con umbrales y tendencias; aquí `validar` + `historial_validacion.json` ya hace lo medible. El informe hoy mezcla narrativa y métricas: lo medible duplica lo de `validar` (acuerdo de subgénero, coherencia, duplicados).

**Tareas propuestas.**
1. *Informe no crítico*: que un fallo de `informe` no pare la tubería (se anota «fallida · no crítica») → una prueba que fuerza el fallo y comprueba que `web` se ejecuta; 1 paso; sin dependencias.
2. *Protección «cero datos»*: `informe`, `portadas`, `web` y `referencias` salen con error claro si `discos.json` no existe o tiene 0 discos (y `web` si cae >30 % respecto al `historial`) → prueba con fichero vacío/ausente; 1 paso.
3. *Escritura atómica* de los ficheros de salida (escribir a `.tmp` y `os.replace`) en `informe`, `web`, `referencias`, `validar`, `auditoria` con una función común en `http.guardar_json` ya existente → prueba que simula muerte a mitad; 1 paso.
4. *Textos fijos del informe a datos* (ventana, AOTY, aviso de primera carga) → `test_docs`/prueba de que el informe no contiene «primera carga»; 1 paso.

### D.2 Fase `portadas` (`scraper/portadas.py`, 149 líneas)

**Negocio.** La web enseña la portada de Deezer si el disco la tiene (10.613 de 13.013, medido). Para el resto, Cover Art Archive (CAA) encadena redirecciones (coverartarchive → archive.org → servidor) y tarda 1–2 s; esta fase **copia la miniatura de 250 px a `site/img/caa/<mbid>.jpg`** para que la sirva GitHub Pages en un paso (mejor LCP). Desde N3.3 también copia a `site/img/ext/<sha1[:16]>.jpg` las portadas de revistas (hosts que no son Deezer, CAA, Bandcamp ni Apple), reducidas a 500 px.

**Entradas/salidas.** Entra `discos.json` (campo `portada`, `deezer.portada`), `data/portadas_sin.json` y `data/portadas_ext_sin.json` (404/bloqueadas con fecha), `config.yaml → portadas` (`max_por_ejecucion: 600`, `intervalo: 3`, `reintento_dias: 60`; `max_ext_por_ejecucion` 400 por defecto en el código, **no está en `config.yaml`**). Sale: JPG en `site/img/caa` y `site/img/ext`, y los dos JSON de «sin». Estado medido: 1.349 copias CAA (46,1 MB; media 34 KB), 3 pendientes, 0 en «sin», **0 copias de revistas y 235 pendientes**, 700 discos sin portada, 318 con portada de revista, 30 Bandcamp, 3 Apple.

**Servicios y límites (verificado el 14-dic en la documentación de MusicBrainz).**
- *Cover Art Archive*: «no hay reglas de límite de peticiones» en este momento, pero varios endpoints documentan 503 para quien se pasa; las miniaturas existen en 250, 500 y 1200 px; las peticiones devuelven 307 a archive.org y la miniatura inexistente da 404 tras la redirección. La documentación no exige `User-Agent`, pero MusicBrainz sí lo pide en su API. El config recuerda que a 1,2 s respondió 429 tras 124 peticiones; por eso `intervalo: 3`.
- *Deezer, iTunes*: aquí **no se llaman**; las portadas de Deezer van por URL directa del CDN (`cdn-images.dzcdn.net`) y las de Apple (`mzstatic.com`) también. Su documentación pública de API no pude leerla (la página de Deezer exige iniciar sesión): el límite publicado de 50 peticiones/5 s sigue «sin verificar hoy».
- *Revistas*: cada sitio es distinto; no hay límite conocido y no se lee `robots.txt` (ver abajo).

**Algoritmo.** (1) `pendientes`: recorre los discos en orden, descarta los que tienen portada Deezer, extrae el MBID con `RX_CAA`, quita los ya copiados (conjunto de nombres de fichero), repetidos en la misma cola (`m.group(1) in ids`: **lista, O(n²)** en el peor caso; con ≤ 600 es despreciable) y los de «sin» recientes; corta a `max_por_ejecucion`. (2) Bucle secuencial: `urllib.request.urlopen(.../front-250, timeout 30)`, comprueba tipo `image/jpeg|png` y ≥ 500 bytes, escribe el fichero y duerme `intervalo`. 404/400 → «sin» (60 días); 403/429/503 → **para** (`break`) sin apuntar; error de red → sigue. (3) Igual para revistas con `reducir()` (Pillow: `thumbnail(500)`, JPEG calidad 82), pero aquí 403/429/503 y **cualquier excepción** se apuntan como «sin» y **el bucle sigue**. (4) Escribe los JSON de «sin».
Complejidad O(N + C) con C ≤ 600 + 400 peticiones secuenciales; tiempo dominado por la espera: 600 × (3 s + latencia).

**Concurrencia.** Ninguna (un hilo; ritmo fijo). Los límites de `scraper/http.py` (candado por servidor) **no se aplican** porque usa `urllib` propio: si otra fase llamase a `coverartarchive.org` a la vez no habría coordinación (hoy no se solapan).

**Caché / idempotencia / reanudación.** Idempotente por nombre de fichero (si existe, no se vuelve a pedir). Sin punto de control: los JSON de «sin» se escriben **solo al final**; si la fase muere (límite de 320 min), se pierde lo apuntado y se repiten los 404. Los JPG sí quedan, pero **la escritura no es atómica** y `existentes` solo mira el nombre: un fichero truncado por una muerte a mitad se daría por bueno para siempre. Cada ejecución solo copia hasta el tope; el resto, a la siguiente.

**Escenarios.**
- Nominal: «Portadas: 1278 copiadas, 74 por copiar» → 71 copiadas en **5 min 45 s** (medido en #89, con `intervalo` 1,2 s ⇒ ~4,9 s por portada ⇒ ~3,7 s de latencia real de la cadena de redirecciones). Con `intervalo: 3` se estima ~6,7 s por portada (sin medir).
- Borde: 404 de CAA → «sin»; MBID repetido → una sola petición.
- Esquina: `deezer.portada` presente → no se copia aunque CAA la tenga; `portada` vacía → ignorada; fecha mal escrita en «sin» → `ValueError` y se cae toda la fase (sin protección).
- Error: CAA 503/429 → `break` sin apuntar nada (correcto, regla del usuario). Revistas: 403/429/503 → se apunta y **se sigue pidiendo al mismo sitio** (incumple «parar y avisar»; hasta 400 peticiones por ejecución a un host que ya bloqueó). Cualquier excepción (también un fallo de red pasajero o una imagen corrupta) bloquea esa portada **60 días**.
- Sin red: todas las peticiones fallan; CAA no apunta nada; revistas apunta **las 400** como «sin» y las bloquea 60 días por un fallo que era de la red.
- Fichero corrupto (`portadas_sin.json` truncado): `json.load` lanza y la fase falla.
- Fase anterior incompleta: si `discos.json` es parcial, copia menos; no daña.
- Contenido: el mayor fichero CAA pesa 2,8 MB (medido): los 20 más grandes suman 11,5 MB = **25 % de los 46 MB** con el 1,5 % de los ficheros (son JPEG con mucho EXIF); la rama `datos` guarda cada uno en git para siempre. Las de CAA no pasan por `reducir()`.

**Rendimiento.** Fase de 6 min en #89 (medido en el registro: 15:36:55 → 15:42:44), casi todo esperas. Pendiente estable de 3 + 235 portadas (medido): la primera ejecución con `ext` tardará del orden de 235 × 6,7 s ≈ 26 min (estimación, sin medir).

**Tolerancia a fallos.** CAA bien (para ante 429/503). Revistas mal (ver arriba). Sin alerta si la cobertura baja. No hay validación de que el JPG se pueda abrir.

**Librerías y alternativas.** `urllib` (alternativa: la capa `scraper/http.py` con `robots.txt`, candado por servidor y caché), Pillow 13.0.0. Alternativas gratuitas: pedir `front-250` por la API `…/release/{mbid}/` en lote no existe; servir la imagen desde `https://archive.org` directamente sin copiar (el problema es la latencia); generar WebP/AVIF con Pillow (30–40 % menos), `srcset` ya existe para CAA 250/500. Servir las portadas desde un CDN gratuito de imágenes (Cloudflare) no cabe en la regla «solo GitHub».

**Estado del arte.** Agregadores (Metacritic, AOTY, RYM) alojan sus propias portadas con varias resoluciones y las precalientan; lo habitual es copiar y normalizar a 2–3 tamaños WebP al ingerir, que es lo que se hace aquí a medias.

**Configuración / código.** Sin dato escrito en el código salvo: `500` px, calidad `82`, el límite de 8 MB de lectura, los códigos HTTP y `HOST_PROPIO` (lista de CDNs) y la carpeta; `max_ext_por_ejecucion` falta en `config.yaml`.

**Tareas propuestas.**
1. *Revistas: parar ante bloqueo y respetar robots* — pasar `copiar_ext` por `scraper/http.py` (o replicar `Bloqueado/Prohibido`): 403/429/503 detiene ese host en la ejecución; los fallos de red no se apuntan como «sin» → prueba con servidor falso que devuelve 403 y comprueba que no se piden más; 2 pasos; sin dependencias.
2. *Escritura atómica y comprobación de imagen* (`.tmp` + `os.replace`, abrir con Pillow antes de guardar) y puntos de control de los JSON de «sin» cada 50 portadas → prueba de muerte a mitad; 1 paso.
3. *Reducir las portadas CAA >100 KB* con `reducir()` y guardar WebP opcional → medir MB de `site/img/caa` antes/después (esperable −20 % de los 46 MB); 1 paso. Depende de 2.
4. *Primera ejecución de `ext` controlada*: lanzar `--fases=portadas` una vez y medir tiempo y bloqueos (registro) → 1 paso (cuando las pruebas de 1 estén).
5. *Tiempos por servicio*: registrar peticiones reales y espera por host de esta fase en `estado_pipeline.json` (ver D.9) → 1 paso.

### D.3 Fase `web` (`scraper/web.py`, 817 líneas)

**Negocio.** Convierte `data/discos.json` y la taxonomía en todo lo que lee la web estática: índice por año, índice de inicio, fichas, páginas de artista, listas, RSS, calendarios, páginas compartibles y la previa de `index.html`.

**Entradas.** `discos.json`, `taxonomia.yaml`, `fuentes.yaml`, `mapeo_etiquetas.csv`, `listas_anuales.json`, `artistas.json` (12,3 MB), `popularidad.json`, `fama_artistas.json`, `parecidos_artistas.json`, `estado_fuentes.json` (de ahí sale «hoy» = `actualizado`, **no la fecha real**: hoy `2026-12-08`), `config.yaml → web`, y `site/index.html`, `site/img/caa`, `site/img/ext` (para decidir copias propias).

**Salidas (medido, tras ejecutarla en local, 13.013 discos).**

| Salida | Ficheros | Tamaño | Notas |
|---|---:|---:|---|
| `site/data/discos.json` (índice completo) | 1 | 5,0 MB (1,36 MB gz) | 384 B por disco; **ya no lo pide la web** |
| `site/data/inicio.json` | 1 | 1,45 MB (405 KB gz) | 3.734 discos (desde `2026-06-24`) + total, años, meses |
| `site/data/anio/AAAA.json` | 3 | 2,31 + 2,59 + 0,08 MB (gz 633 / 716 KB) | 2025: 5.888, 2026: 6.907, 2027: 218 discos |
| `site/data/fichas/AAAA-MM-NN.json` | 867 | 19,5 MB (media 22,5 KB, máx. 68 KB; 18 KB gz el mayor) | 32 trozos por mes con hash FNV-1a; la nota del comentario «~10 KB» está desfasada |
| `site/data/artistas/<clave>.json` | 8.240 | 12,7 MB (media 1,5 KB) | por artista; homónimos en un mismo fichero |
| `site/d/<id>.html` | 13.013 | 13,2 MB (media 1 KB) | redirección con etiquetas OG |
| `site/rss/*.xml`, `site/cal/*.ics` | 173 + 12 | 3,7 MB + 0,2 MB | uno por familia y subgénero |
| `site/data/mejores`, `listas` | 7 + 8 | 0,6 + 0,8 MB | |
| Sitio completo publicado | 23.684 | **108,6 MB** | límite de GitHub Pages: 1 GB |

**Puesto del año** (`puestos_del_anio`, N9.80): para cada año ordena por (−puntos, fecha descendente) y guarda `puesto_anio` solo para los 100 primeros con puntos > 0 (`web.ranking_max.anio`); va en la ficha (no en el índice), así abrir un disco no baja el archivo del año (633–716 KB gz). O(N log N).

**Algoritmo.** 1) Carga de todo (≈1,2 s). 2) Árbol de taxonomía en memoria (`familias`, `prestados`). 3) Un bucle sobre los discos (O(N·r), r = reseñas) que calcula: nota media por reseña (`nota_10`), nota ponderada bayesiana (`media_global`, `peso_prior`), `destacado`, `puntos`, señales de fama, etiquetas visibles, portadas (`_portadas` comprueba con `os.path.exists` si existe la copia propia: **2 llamadas al sistema por disco**, 26.000 en total) y arma el registro. 4) `compartir_fama_artista` O(N) y `fama` (posición por `bisect` en listas ordenadas, O(N log N)); `interes` por quintiles; `cortes_fama`. 5) Reparto en índice/ficha (`CAMPOS_FICHA`), `compactar` (portada abreviada `caa:`/`dz:` y sin valores por defecto), `puestos_del_anio`. 6) `_paginas_artista`: agrupa por clave de nombre; **`setdefault` construye la discografía del artista en cada disco aunque el artista ya exista** (trabajo de más proporcional a discos×discografía; despreciable hoy). 7) Escribe fichas, mejores, listas, `discos.json`, **vuelve a leer ese mismo fichero** para trocearlo en `anio/` e `inicio.json`. 8) `_precargar_portadas`, `_idiomas_en_html`, `_previa_portada` reescriben trozos de `index.html` con expresiones regulares; `_rss`, `_ics`, `_paginas_disco`. Complejidad total O(N log N); memoria 382 MB.

**Concurrencia.** Ninguna. Tampoco hace falta: **7,5 s medidos en local** (15 s en Actions, #89) frente a 2 min 10 s que cuesta después subir sus ficheros a git (ver D.9).

**Caché / idempotencia / reanudación.** Reconstruye todo desde cero y **borra y rehace** `fichas/`, `anio/`, `artistas/`, `d/` (`shutil.rmtree`). Idempotente: dos ejecuciones seguidas dan los mismos bytes **salvo los 12 `.ics`** (medido con md5 de 22.335 ficheros: `DTSTAMP` lleva la hora actual, así que cada carga cambia 12 ficheros aunque no haya datos nuevos). **No es atómica**: un corte entre `rmtree` y la última escritura deja la web sin fichas o sin artistas; si lo cortado fuese `publicar.yml`, el sitio se publicaría roto (el despliegue parte de lo que haya en `datos`, que solo se sube al terminar la fase, así que el riesgo real está en el árbol de trabajo, no en lo publicado). Sin reanudación.

**Escenarios.**
- Nominal: 13.013 discos, 23.684 ficheros, 7,5 s (medido).
- Borde: años con <20 discos pasan a «Lo mejor» por listas; una fecha de 2027 tiene su propio `anio`.
- Esquina: `descripciones` vacías, `resenas` sin nota, portada ausente (`None`), artista sin MBID (no tiene página), dos artistas con la misma clave (homónimos); `confianza_fecha` y `puntuacion` con listas vacías → todos con valor por defecto, comprobado en pruebas (`tests/test_web*.py`, no releídas una a una: sin medir su cobertura).
- Error: JSON corrupto → `ValueError` y fase `fallida`. `artistas.json`, `popularidad.json`, `fama_artistas.json` **ausentes se tratan como `{}` sin aviso**: la web se genera con fama 0 y sin país/discografía y la fase da éxito (la comprobación `fama_cobertura`, `origen_artistas` de `validar` lo detectaría después).
- Sin red: no la usa.
- Fase anterior incompleta (p. ej. `artistas` parada): se publica lo que haya; el campo `actualizado` toma la fecha de `estado_fuentes.json`, que solo la escribe `recoger`.
- **`site/index.html` no existe o le faltan los marcadores `<!-- previa:inicio -->`**: las funciones de previa **salen sin hacer nada y sin avisar**.

**Rendimiento.** 7,5 s y 382 MB (medido). Lo caro no es generar, es **guardarlo**: ~24.000 ficheros por fase en un repositorio de 1,2 GB (hallazgo de §4.2), y 108,6 MB que viajan en cada despliegue de Pages.

**Tolerancia a fallos.** Un fallo detiene el pipeline (la fase es crítica, correcto). No hay validación de salida dentro de la fase (la hace `validar`/navegador después). La fase `web` se puede relanzar sola con `--fases=web` (así se hizo en #93), pero ver D.0.4 y D.0.8.

**Configuración / código.** En `config.yaml`: `web.*`, `ranking_max`, `previa_tarjetas`, `inicio_meses`, `citas_dias`. Escrito en el código: `TROZOS_FICHA = 32`, tope de 150 entradas de «Lo mejor» por listas, `20` discos mínimos para un año «con datos», tamaños de `srcset` (250/350/500, 350/700), el `sizes` de la rejilla, `max 10` etiquetas, `len(n)>30`, `"https://f\d.bcbits.com"` y las listas de hosts, y el código de FNV-1a duplicado en `app.js` (deben coincidir: hay prueba).

**Librerías y alternativas.** Biblioteca estándar. Alternativas: plantillas Jinja2 para el HTML (hoy cadenas f), generar en **un solo fichero SQLite/Parquet** y servirlo con `sql.js`/DuckDB-WASM (descarga de un fichero único por consulta en lugar de 867 trozos; requiere reescribir `app.js`), o un generador estático (Eleventy, Astro) que ya implementan «build incremental» por contenido; no compensa con 8 s de build. Lo valioso: **no escribir lo que no cambia** (comparar hash antes de escribir) para que git guarde solo diferencias, y **dejar de versionar los 24.000 ficheros derivados** (regenerarlos en `publicar.yml`).

**Estado del arte.** Los sitios estáticos de datos (p. ej. Datasette Lite, Observable Framework) publican el dato en un formato columnar y generan páginas al construir; GitHub Pages admite hasta 1 GB y 10 min de despliegue. Con 108 MB y 7,5 s, la arquitectura actual está bien dimensionada para la web; el coste está en git y en el acoplamiento con la cola de datos.

**Tareas propuestas.**
1. *Publicar sin repetir la recogida*: en `publicar.yml`, tras `superponer`, ejecutar `python -m scraper.web` completo (en lugar de `--previa`); la prueba `pruebas.yml → web` ya lo hace y funciona. Se valida comparando el sitio generado con el de `datos` (md5) y con la comprobación `web_publicada`; 1 paso; riesgo: los datos de `datos` deben ser coherentes (hoy lo son); depende de nada.
2. *Dejar de guardar en `datos` lo que se regenera* (`site/d`, `site/data/{anio,fichas,artistas}`, `rss`, `cal`, `discos.json`): quitar de `datos_de_la_rama`/`GIT_RUTAS` y generarlos en publicar/pruebas → mide el tamaño del repositorio y el tiempo de `git_guardar` (hoy 2 min 10 s para la fase `web`); 3 pasos; depende de 1.
3. *ICS estables*: `DTSTAMP` = `actualizado` a las 00:00Z en lugar de «ahora» → md5 idéntico en dos ejecuciones; 1 paso.
4. *Escritura atómica por directorio* (generar en `site/.nuevo` y renombrar) → prueba de corte; 1 paso.
5. *Dejar de generar `site/data/discos.json`* o convertirlo en un fichero de prueba (`tests/` y `validar` lo leen): 5 MB menos por despliegue y por commit; 2 pasos.
6. *Avisos en lugar de silencio* cuando faltan `artistas/popularidad/fama` o los marcadores de `index.html` (fallo si faltan y el modo no es `--previa`) → 1 paso; ligado a la tarea 2 de D.1.
7. *Medir la cobertura de pruebas de `web.py`* (`pytest --cov=scraper.web`) y completar esquina → 1 paso.

### D.4 Fase `referencias` (`scraper/referencias.py`, 116 líneas)

**Negocio.** «¿Perdemos discos?»: lee la lista de novedades de una referencia independiente (hoy **solo Metacritic**, 3 páginas de «current-year/new») y, para cada disco, decide si está en la web, es reedición/caja, lo vimos y descartamos (y por qué), es de otro género o es **perdido**. Alimenta `validar` (`perdidos_reportados`, `famosos_presentes`).

**Entradas/salidas.** `config.yaml → validacion.referencias`, `discos.json`, `descartados.json`, `mapeo_etiquetas.csv`, taxonomía, `data/cache/musicbrainz.json`. Escribe `data/referencias.json` y actualiza la caché de MusicBrainz. Resultado medido (8-dic): 151 discos → 113 en la web, 23 descartados, 7 no nuevos, 3 perdidos, 4 sin género, 1 fuera de género.

**Servicios y límites.** *Metacritic* (HTML; 3 peticiones, vía `Navegador` que respeta `robots.txt`, intervalo por servidor y bloqueos → «parar y avisar»); *MusicBrainz* (hasta 2 llamadas por disco no encontrado: disco y artista; 1,1 s entre llamadas, caché propia con caducidad). **No usa Wikipedia** (el enunciado de esta línea la daba por posible; no es así). No se ha verificado hoy `robots.txt` de Metacritic (sin medir).

**Algoritmo.** Para cada página: expresión regular `ref.enlace` sobre el HTML, claves normalizadas `clave_nombre`; cada elemento se clasifica por orden: `en_web` (diccionario por clave, O(1)) → reedición/caja (regex de config + regex fija `rx_extra` + `motivo_no_nuevo`) → `descartado` (diccionario) → consulta MusicBrainz: `buscar(completar=False)`, si no hay artista `buscar_artista`, y géneros del artista (`generos` o `etiquetas`); decide `de_las_nuestras` mirando el primer género o ≥ mitad de los cuatro primeros. Complejidad O(R) con R ≈ 150 y como mucho 3 llamadas por elemento.

**Concurrencia / caché / reanudación.** Secuencial. Caché de MusicBrainz con `mb.guardar()` después de cada referencia; no hay caché de la lista (la capa HTTP guarda la página 20 h). Idempotente (sobrescribe el JSON; **no atómico** salvo que `guardar_json` lo sea: **sin comprobar**).

**Escenarios.**
- Nominal: 16 s (medido en #89: 15:42:59 → 15:43:15).
- Borde: la página 2 o 3 devuelve ≠ 200 → devuelve los items ya leídos con el estado «HTTP n en la página k» (parcial pero no falla).
- Esquina: Metacritic cambia el formato de enlace → 0 items y estado «ok»: **el resultado es «sin discos perdidos» y sale verde** (la comprobación debería exigir ≥ N items). Año nuevo: `current-year` cambia solo el 1-ene y deja en 0 los discos del año anterior que sí cuentan en nuestra ventana.
- Error: bloqueo/captcha → `Bloqueado`, estado «bloqueada», se escribe el JSON con 0 items y se sigue (cumple la regla). Un `KeyError` en un config mal escrito sí tumba la fase.
- Sin red: `leer_referencia` captura solo `Bloqueado`/`Prohibido`; un error de conexión de `requests` **se propaga y la fase falla** (comprobado en el código: no hay `except` para `ConnectionError`; **sin probar**).
- Fase anterior incompleta: si `clasificar`/`mapear` no corrió, `nuestra()` solo usa alias y genéricas → más «fuera_de_genero» falsos; si `discos.json` es parcial, aparecen falsos «perdidos».

**Rendimiento.** 16 s (medido, #89); casi toda la espera son las 3 páginas y las llamadas a MusicBrainz no cacheadas.

**Tolerancia a fallos.** Fase de control: si falla, **impide `validar`, `auditoria` y el aviso**. Debería ser no crítica (misma tarea que D.1.1).

**Configuración / código.** `rx_extra` (`box set|super deluxe|…`) y los umbrales 0,9 de similitud, `[:4]` géneros, `[:8]` etiquetas están en el código y deberían ir a `config.yaml` (el resto de reglas ya está).

**Librerías y alternativas.** `requests` vía `Navegador`. Alternativas gratuitas para una segunda referencia independiente: listas de novedades de **ListenBrainz** (`/1/explore/fresh-releases`) y **MusicBrainz** (ya cubierta por `radar_musicbrainz`), Bandcamp Daily/Pitchfork (HTML), AOTY/RYM/AllMusic devuelven el **desafío de Cloudflare** (no usar; no es un veto de `robots.txt`). Verificar términos de uso de cada una antes de adoptarlas.

**Estado del arte.** Medir «recall» frente a una fuente de verdad externa es la práctica estándar en agregadores; una sola referencia con 151 discos da un intervalo de confianza amplio (±8 puntos con 3 perdidos de ~130 relevantes; cálculo propio, sin medir con más datos).

**Tareas propuestas.**
1. *Exigir un mínimo de elementos y capturar errores de red* (si leyó < N, estado «aviso»; `ConnectionError` → estado «error» sin tumbar la fase) → prueba con respuesta vacía y con red caída; 1 paso.
2. *Segunda referencia independiente* (ListenBrainz `fresh-releases`, ya usado en `radar`): reduce la dependencia de Metacritic → comprobación `perdidos_reportados` con 2 fuentes; 2 pasos; depende de 1.
3. *`current-year` → ventana de fechas de `config.yaml`* (leer también el año anterior hasta mediados de año) → prueba con fecha simulada del 3-ene; 1 paso.
4. *Reglas fijas de `rx_extra` a configuración*; 1 paso (trivial).

### D.5 Fase `validar` (`scraper/validar.py`, 1.510 líneas)

**Negocio.** Comprueba cada requisito de `data/requisitos.yaml` (233+ con 78 comprobaciones de código y resultados de la prueba en navegador), escribe `data/validacion.json`, `docs/validacion.md`, `data/historial_validacion.json` y `docs/estado.md`; sirve de **puerta de publicación** (`--puerta`, `--fase W2`) y avisa de saltos bruscos frente a la ejecución anterior.

**Aclaración importante sobre «los ~6 min».** **`validar.py` no tarda 6 min: tarda 5,7 s** (medido en local: contexto 1,2 s + 78 comprobaciones 5,0 s; 23 s en Actions, #89). Lo que tarda ~6 min es el **paso «Validación automática» de `semanal.yml`**, que incluye (medido en #89): `npm install` 8 s, `playwright install --with-deps chromium` ~0,5 min, **`web.mjs` ≈ 4 min 54 s**, Lighthouse ~34 s y `validar` ~0,5 min. La mayor parte es el navegador, no la validación de datos.

**Entradas/salidas.** Todos los `data/*.json`, `site/data/discos.json`, `data/validacion_web.json` (resultado del navegador), `peticiones.yaml`, `tareas.yaml`, `docs/*`. Salidas: los 3 ficheros + `estado.md`. Código de salida: 0 siempre salvo `--puerta`/`--fase` (1) y `--estricto`.

**Algoritmo.** `Contexto` carga una vez los datos principales (1,2 s; 393 MB). `ejecutar()` llama una a una a las 78 funciones decoradas con `@comprobacion` (cada una captura sus excepciones y las convierte en «fallo»: una rota no tumba las demás); luego, por requisito, toma el **peor** estado de sus comprobaciones (`ORDEN`), agrupa por capa y por fase (`fases:` de `requisitos.yaml`) y calcula el estado de cada petición. `historial` compara cifras por familia/fuente/motivo con la última ejecución **del mismo modo** (umbral `salto_max_pct: 30`, solo si el valor anterior ≥ 20) y guarda las últimas 104. `puerta` exige que cumplan todas las fases de `publicacion.fases` (W1–W12) salvo `aceptados` (vacío hoy). Complejidad: lineal por comprobación; las más lentas: `duplicados_parecidos` 0,79 s, `famosos_presentes` 0,56 s, `cobertura_universo` 0,46 s (medido). Nada es cuadrático de forma relevante.

**¿Se puede paralelizar?** La parte Python **no hace falta** (5 s). La del navegador **sí**: `web.mjs` ya admite `WEB_PARTE=A|B|C` y `tests/e2e/web_paralelo.sh` lo lanza en 3 procesos; **`semanal.yml` no lo usa** (ejecuta `web.mjs` entero, una sola vez, en serie). En Pruebas la versión paralela tarda 4 min 47 s (medido: `La web en móvil y escritorio` 15:32:14 → 15:37:01), frente a 4 min 54 s en serie en #89: **la ganancia medida es prácticamente nula**, por lo que o las tres partes están muy desiguales o el cuello es la carga de datos (sin medir por parte; hace falta registrar el tiempo de A, B y C).

**Concurrencia / caché / reanudación.** Sin concurrencia. Idempotente. **No atómico** (se escribe `validacion.json`, luego `validacion.md`, luego `estado.md`). Sin reanudación (no la necesita).

**Escenarios.**
- Nominal: 219 ok, 5 aviso, 1 fallo, 54 sin comprobar (medido hoy en local, sin `validacion_web.json` de esta carga).
- Borde: sin `validacion_web.json` (primera vez) → `sin_datos`; con fichero pero sin la clave → `sin_comprobar`.
- Esquina: una comprobación que lanza → «fallo» con el texto del error; un requisito sin comprobaciones → `sin_comprobar`.
- Error: `requisitos.yaml` o `config.yaml` corrupto → la fase falla (no hay `try`). Datos ausentes → muchas comprobaciones salen «sin_datos» y la **puerta puede abrirse si esas fases no figuran en `publicacion.fases`** (sin comprobar caso a caso).
- Sin red: no usa red.
- Fase anterior incompleta: refleja los fallos (es su función); **pero el navegador que lee es el de la ejecución anterior** (D.0.5).

**Rendimiento.** Python 5,7 s (medido). Todo el paso 5,1–6,2 min (medido en #89, #93, #96). Coste en Actions: ~6 min × cada ejecución diaria aunque no haya cambios (8,0–8,6 min por día vacío, medido en #90–#92).

**Tolerancia a fallos.** El paso está en `continue-on-error: true` y todos los comandos con `|| echo`: **cualquier fallo se vuelve verde**, incluidos los dos mortales de D.0 (3 y 6). El resumen de la ejecución sí lista los 🔴.

**Configuración / código.** Umbrales en `config.yaml → validacion`; en el código quedan números sueltos (`[:10]` ejemplos, `104` entradas de historial, `>= 20`, 30 %). El módulo mezcla 78 comprobaciones de dominios distintos en un solo fichero de 1.510 líneas.

**Librerías y alternativas.** PyYAML y `json`; `jsonschema` está en `requirements-dev.txt` pero **no se usa** para validar el esquema de `discos.json`. Alternativas: Great Expectations / Pandera (esquemas y expectativas declarativas), Soda Core; para la web, Playwright test runner con `--shard=1/3` (reparte pruebas entre procesos o máquinas sin script propio) y Lighthouse CI.

**Estado del arte.** «Validar el dato antes de publicarlo» (contratos de datos, data tests de dbt) con umbrales y tendencias; aquí existe, con la ventaja de que cada requisito del usuario está enlazado a su prueba. Falta una **validación de esquema** estricta (tipos y claves obligatorias) como primera barrera, que habría detectado antes los casos de «cero datos».

**Tareas propuestas.**
1. *Orden correcto*: mover la prueba en navegador antes de `validar` y `auditoria`, o ejecutar `auditoria` también al final del paso y subir `docs/auditoria-mensajes.md` → comprobar que `auditoria` refleja el resultado de la misma ejecución; 1 paso.
2. *El paso de validación no puede dar verde si no subió*: usar `git stash`/`git add -A && git commit` sobre un árbol limpio (o `git pull --rebase --autostash`) y `exit 1` si los 3 intentos fallan → prueba simulando un árbol sucio; 1 paso. Soluciona D.0.3.
3. *Partes del navegador en paralelo en `semanal.yml`* y registrar tiempo de A, B y C → medir la reducción (objetivo < 3 min); 1 paso.
4. *No repetir el navegador si los datos no cambiaron* (hash de `site/data/*.json`+`index.html` guardado en `data/`): las ejecuciones diarias vacías pasan de 8 a ~2 min → medir minutos mensuales; 1 paso.
5. *Esquema de `discos.json`* (jsonschema, ya instalado) como comprobación P0 con mínimos (≥ N discos, claves obligatorias) → prueba con fichero vacío; 1 paso.
6. *Dividir `validar.py`* por capas (sin cambiar resultados; hay `COMPROBACIONES` por decorador) → misma salida md5 antes/después; 2 pasos (bajo valor, al final).

### D.6 Fase `auditoria` (`scraper/auditoria.py`, 125 líneas)

**Negocio.** Cruza cada petición del usuario (`peticiones.yaml`) con sus requisitos y con la evidencia real: «navegador» (pasa una prueba en navegador), «datos», «sin prueba», «fallo», «pendiente del plan», «rechazada». Escribe `docs/auditoria-mensajes.md` y `data/auditoria_mensajes.json`. Alimenta la comprobación `peticiones_registradas` (P9).

**Entradas/salidas.** `peticiones.yaml`, `requisitos.yaml`, `plan_cierre.yaml`, `validacion.json`, `validacion_web.json`. **No usa `scraper.config`**: las rutas están escritas en el código (`RAIZ / "data/…"`); lee `validacion_web.json` con `json.loads` directo (si falta, **`FileNotFoundError` y la fase falla**).

**Algoritmo.** Para cada petición y cada requisito, `evidencia_requisito` recorre sus comprobaciones y toma el peor nivel (`ORDEN`). **`pendientes_del_plan()` relee y parsea `plan_cierre.yaml` por cada requisito sin comprobaciones** (O(P·R) lecturas de disco; hoy despreciable). Complejidad O(P·R·c). Escribe el md y el json no atómicamente.

**Concurrencia / caché / reanudación.** Ninguna; idempotente.

**Escenarios.** Nominal 0,4 s (medido). Falta `validacion.json` o `validacion_web.json` (primera ejecución, o una `--fases=auditoria` suelta): **la fase falla** y, al ser la última, deja la ejecución en «fallida» aunque todo lo demás esté bien. Petición con un requisito inexistente → «sin_prueba» (no cae). `requisitos` vacío → nivel «sin_prueba». Es una fase de documentación: **si falla no debería marcar la carga como fallida**. `tests/test_*` y `pruebas.yml` la ejecutan antes de las pruebas (`python -m scraper.auditoria > /dev/null`).

**Rendimiento.** 0,4 s local; 5 s en #89 (incluye arranque).

**Configuración / código.** Rutas y la lista de niveles (`ORDEN`, `ETIQ`) fijas en el código; el mensaje «lo ha dicho el usuario» está bien.

**Alternativas / estado del arte.** Es una «matriz de trazabilidad requisito→prueba» (como en ISO 26262/DO-178): lo habitual es generarla en CI y fallar si hay requisitos sin prueba; aquí informa pero no bloquea (la puerta usa `validar`, no la auditoría).

**Tareas propuestas.**
1. *Rutas por `config.yaml` y tolerancia a ficheros ausentes* (tratar `validacion_web.json` ausente como `{}`) → prueba sin el fichero; 1 paso.
2. *Fase no crítica* (misma que D.1.1) y ejecutar al final del paso de validación (D.5.1); 1 paso.
3. *Leer `plan_cierre.yaml` una sola vez*; 1 paso (trivial).

### D.7 Workflows

**D.7.1 `semanal.yml` — «Actualización de datos y web» (224 líneas)**

- *Negocio.* La carga de datos: recoger → … → auditoria, validación en navegador y publicación. Una sola tarea (`datos`) con 14 pasos.
- *Disparadores.* `schedule` 04:47 UTC diario (reanudar) y sábados 05:23 UTC (semanal incremental); `workflow_dispatch` con `modo` (incremental · completa · publicar), `fases`, `solo`, `fechas`. Los parámetros se validan con un `case` (solo letras, cifras y `_,:-`). **Nota**: la hora del cron real no se respeta (11–17 h de retraso medido en 4 de 4 ejecuciones del 8 al 11-dic).
- *Permisos.* `contents: write, pages: write, id-token: write, actions: write` (los dos primeros ya no hacen falta: la semanal no despliega; `actions: write` sirve para lanzar `publicar.yml`). Principio de mínimos privilegios: sobrantes `pages` e `id-token`.
- *Concurrencia.* Grupo `datos`, `cancel-in-progress: false`. **GitHub guarda como mucho UNA ejecución en espera por grupo y cancela las anteriores en espera** (documentación actual de GitHub, verificada el 14-dic; opción `queue: max` hasta 100). Medido: **30 de 97 ejecuciones acabaron «cancelled»** (29 `workflow_dispatch` + 1 `schedule`), muchas por esto o por cancelaciones manuales; tiempo perdido por cancelaciones: sin medir con exactitud.
- *Tiempos.* `timeout-minutes: 340` (máximo de GitHub 360); el paso de fases lleva `timeout -s TERM 320m` (código 124 → aviso, no error). Medido: #96 duró 327,9 min (320,0 de fases + 6,2 de validación + 1,3 de preparación).
- *Preparación (medido #96).* `checkout` (`ref: datos`, `fetch-depth: 0`, historial de 1,2 GB) **47 s**; `pip` 7 s; sincronizar código 2 s; restaurar caché 27 s (365 MB).
- *Cachés.* `lecturas-${run_id}` con `data/cache/http` (127.000 ficheros) y `data/cache/lecturas`; `restore-keys: lecturas-`. Ver D.0.1 y D.0.2. Tamaño medido 349–371 MB. Caduca a los 7 días y el límite por repositorio es de 10 GB (no se pudo leer el uso real: el proxy rechaza `/actions/cache/usage`).
- *Qué sube y dónde.* `pipeline --git` hace `git add -A -f data docs site/data site/rss site/cal site/img site/index.html` y `push` a **`datos`** al acabar **cada fase** (4 reintentos con `pull --no-rebase` y resolución de uniones). El paso de validación sube 6 ficheros y `docs/capturas` con `-f`. **No sube nunca a `main`.**
- *Si falla / se cancela.* Un fallo de fase: el pipeline devuelve 1, el paso falla, pero `Validación`, `Guardar caché` y `Resumen` llevan `if: always()`. **Una cancelación manual (como #97) mata el trabajo: los pasos con `always()` no llegaron a ejecutarse** (medido: `Validación` y `Guardar caché` con `started_at` nulo), así que se pierden la caché y la validación. Un `timeout` de GitHub a los 340 min sería igual (sin medir). La parada a los 320 min: ver D.0.3 y el hallazgo 6 de §4 (la fase cortada no guarda nada y el estado queda «en_curso»).
- *`Pedir la publicación`* se ejecuta con `if: success()` también tras una parada parcial, y dispara `publicar.yml` sobre `main` (inofensivo: publica lo ya guardado).
- *Claude (plan Pro).* Pasos condicionados a `CLAUDE_CODE_OAUTH_TOKEN`; hoy sin token (saltados en #89 y #96).
- *Minutos.* Suma medida de las 97 ejecuciones (`updated_at − run_started_at`): **4.253 min** (≈71 h) en 15 días; repositorio público (`private: false`): minutos gratuitos. Diaria vacía: 8,0–8,6 min (medido).
- *¿Se puede publicar la fase `web` sin repetir la recogida?* **Sí, técnicamente ya se hace**: `modo=incremental`/`fases=web` ejecuta solo `web` en 2,3 min (#93, medido) y luego 6 min de navegador; pero **cuesta el viaje completo** (checkout 47 s + validación 6 min + commit 2 min 10 s) y **espera en la cola `datos`** si hay una carga larga. La salida buena es D.3.1: `publicar.yml` regenera la web con `scraper.web` (7,5 s).
- *Librerías y alternativas.* `actions/cache@v4`, `anthropics/claude-code-action@v1`; no hay `fail-fast`/matriz. Alternativas: caché por **artefacto de release** (`gh release upload`, sin límite de 10 GB ni de ramas) o `actions/upload-artifact` entre trabajos; dividir el trabajo en **varios jobs** (recoger | enriquecer… | web+validar) con `needs`, guardando el estado intermedio como artefacto; `queue: max` en `concurrency`.
- *Tareas propuestas.*
  1. *Arreglar el guardado de la caché*: comprimir antes (`tar` con un único `.tar.zst` de `data/cache/http` y cachear ese fichero) o dividir en trozos y pasar al fichero único → comprobar «Cache saved» y que #N+1 restaura lo de #N; 1 paso. **Prioritaria.**
  2. *Cache entre ramas*: guardar siempre con clave de `main` (lanzar la carga desde `main`/`datos`, no desde `claude/…`) o usar el release como almacén → medir que una completa desde `claude/…` restaura la última; 1 paso (depende de 1).
  3. *Parada a los 320 min con guardado*: tratar SIGTERM en el pipeline (`signal.signal`) y subir lo hecho de la fase en curso (`git_guardar`), resultado «parcial» (no «success»); 3 pasos (necesita el punto de control de cada fase, línea B/C).
  4. *Validación y guardado sin árbol sucio* (D.5.2) y que el paso falle si no se sube.
  5. *Minutos*: ejecutar el navegador solo si cambian los datos (D.5.4) y no hacer la «diaria vacía» si no hay estado a medias (solo un `curl` al cron, o un `if` con `git diff` previo) → ahorro esperado ≈ 7 min × 30 días; 1 paso.
  6. *Permisos mínimos*: quitar `pages` e `id-token` de `semanal.yml`; 1 paso (trivial).
  7. *`queue: max`* y/o nombre de grupo distinto para la fase `web` (N9.81-A decide) → no se cancelan peticiones en espera; 1 paso.
  8. *Histórico de tiempos por fase* en `data/historial_fases.json` que no pise `estado_pipeline.json` (D.0.4); 1 paso.

**D.7.2 `universo.yml` — «Universo de discos» (43 líneas)**

- *Negocio.* Cuenta cuántos álbumes se publican en el mundo cada mes y cuáles llevan etiquetas de nuestros géneros (`data/universo_mb.json`, 1,6 MB), para medir cobertura (`cobertura_universo`).
- *Disparador.* `schedule` día 8 de cada mes 03:17 UTC y a mano. **Nunca ha corrido por `schedule`** (solo las 3 manuales del 8-dic; el cron cayó en el 8-dic y era el mismo día).
- *Permisos / concurrencia.* `contents: write`; grupo propio `universo` (no bloquea la carga). Timeout 150 min.
- *Tiempos medidos.* Leer el volcado: 13 min 44 s (#1) y 21 min 47 s (#3); `Guardar en datos` 43–46 s. Una de las tres falló a los 1,4 min (sin causa visible en el registro del paso; sin determinar).
- *Qué sube.* Solo `data/universo_mb.json` a `datos` (checkout de `main`, `git checkout -B datos origin/datos` con historial completo, 4 reintentos con `pull --rebase`). Si se cancela, no guarda nada (no hace falta: no hay estado). Conflicto con `semanal.yml`: ambos empujan a `datos`; el reintento `pull --rebase` lo resuelve si tocan ficheros distintos (sí).
- *Servicio.* `data.metabrainz.org` (volcado completo, ~8 GB bzip2 en streaming, un hilo). El volcado se publica dos veces por semana; el día 8 siempre hay uno nuevo.
- *Alternativas.* El volcado JSON de `release-group` (~1 GB) sería ~8 veces menor y se podría reutilizar para el emparejado de `recoger` (N9.81-B); `bz2` en un hilo es el cuello (sin medir con `pbzip2`/`lbzip2`, que paralelizan).
- *Tareas propuestas.* (1) Cambiar a `release-group.tar.xz`/JSON (si N9.81-B lo adopta, compartir la descarga) → tiempo < 8 min y cobertura igual; 2 pasos. (2) Primera ejecución por `schedule` observada y registro de fallos (la fallida del 8-dic) → 1 paso.

**D.7.3 `publicar.yml` — «Publicar la web» (82 líneas)**

- *Negocio.* Despliega en GitHub Pages: código de `main` + datos de `datos` encima (`scraper.ramas superponer`) + previa regenerada (`scraper.web --previa`).
- *Disparadores.* `push` a `main` con cambios en `site/**`, `workflow_dispatch` (lo llaman `semanal.yml` y `publicar-rama.yml`). Permisos `contents: read, pages: write, id-token: write, actions: read`. Concurrencia: grupo `publicar`, sin cancelar.
- *Tiempos.* 79 ejecuciones, mediana **3,2 min**, máximo 6,5 min (medido, `updated_at − run_started_at`); 77 con éxito, 1 en curso, **0 fallos**. Total 259 min.
- *Pasos y duración.* checkout con `fetch-depth: 0` de `main` (historial de código), `pip install`, `fetch datos`, `superponer` (5,9 s con la caché HTTP excluida; **sin `--excluir`, trae la caché HTTP también**: comprobar), `--previa`, subida del paquete, espera a que aparezca (hasta 2 min), despliegue con **un segundo intento** si falla, 30 s de espera y prueba en vivo (`vivo.mjs`, Playwright, es y en).
- *Qué sube.* Nada a git; solo el paquete de Pages (**108,6 MB**, 23.684 ficheros; límite 1 GB).
- *Si falla / se cancela.* El sitio sigue siendo el anterior (despliegue atómico de Pages). Si la prueba en vivo falla, la ejecución sale roja, pero **el sitio ya está publicado** (la prueba es posterior al despliegue): no hay «revertir».
- *Idempotencia.* Se puede relanzar siempre. Dos publicaciones simultáneas se encolan (grupo).
- *¿Publicar la fase `web` sin la recogida?* Aquí es donde cabe: cambiar `--previa` por `python -m scraper.web` (D.3.1). Hay un matiz: `web.py` usa `estado_fuentes.json` para la fecha «hoy» (la de la última recogida), por lo que el sitio no cambiaría de día sin recogida; es el comportamiento actual.
- *Tareas propuestas.* (1) D.3.1. (2) Subir `superponer --excluir=data/cache/http/` también aquí si hoy no lo lleva (ahorra descargar 127.000 ficheros): medir segundos del paso; 1 paso. (3) Prueba en vivo **antes** de «publicar a todos» (entorno de previsualización o despliegue a una URL previa) y revertir si falla; 3 pasos, bajo valor con 0 fallos medidos.

**D.7.4 `publicar-rama.yml` — «Publicar la rama de trabajo» (96 líneas)**

- *Negocio.* Tras un `Pruebas` en verde en una rama `claude/**`, une `main` (solo en la copia de prueba), pasa la prueba en navegador y la puerta de validación y, si cumple, abre PR, fusiona en el servidor y pide la publicación.
- *Disparadores.* `workflow_run` de «Pruebas» (rama `claude/**`) y `workflow_dispatch`. Permisos `contents: write, pull-requests: write, actions: write`. Concurrencia `publicar-rama`, sin cancelar. Timeout 30 min.
- *Medido (322 ejecuciones del 5 al 12-dic).* 166 con éxito, **83 saltadas** (Pruebas en rojo o nada que fusionar), **50 canceladas** (la cola de un solo hueco pendiente: cada envío nuevo cancela el pendiente anterior; correcto en este caso), 20 fallidas, 1 `startup_failure`. Mediana 4,0 min, máx 11,2; total 767 min.
- *Pasos.* `unir_main` (resuelve conflictos de datos a favor de la rama; un conflicto de código para), `superponer --excluir=data/cache/http/`, `web_paralelo.sh` (3 procesos; fallos del navegador **no paran** el paso; decide `validar --puerta`), fusión por API con 8 reintentos y, si no hay PR, `merges`.
- *Qué sube.* A `main` por fusión de servidor; **nada a la rama de trabajo ni a `datos`**.
- *Si falla.* No toca `main`. Un fallo a mitad entre «fusionar» y «pedir publicación» deja `main` actualizado sin publicar hasta el siguiente envío (la publicación también se dispara con `push` a `site/**`).
- *Riesgos.* La puerta confía en `validacion_web.json` generada en este mismo paso, por lo que aquí el orden **sí** es correcto (navegador → validar). La condición «fusionar si hay commits por delante» fusiona también cambios solo de documentos (por eso `main` se publica con cada apunte; consume 4 min cada vez).
- *Tareas propuestas.* (1) Comprobar que `publicar-rama` no se ejecuta para envíos solo-documentos (`paths-ignore` en `pruebas.yml` ya evita `Pruebas`, así que `workflow_run` no se dispara: verificado en el código, **sin medir** en ejecuciones). (2) Registrar la causa de las 20 fallidas (sin clasificar en esta pasada) → 1 paso.

**D.7.5 `pruebas.yml` — «Pruebas» (68 líneas)**

- *Negocio.* En cada envío (menos `datos` y solo-documentos): trabajo `python` (pytest en paralelo con cobertura mínima 70 %) y trabajo `web` (web regenerada con el código de la rama y navegador en 3 procesos).
- *Medido (644 ejecuciones).* 432 `push` con éxito, 148 con fallo (**23 %**), 7 canceladas; `pull_request` 48 éxitos y 6 fallos (de cuando existía ese disparador). Mediana de la ejecución completa 3,3 min; trabajo `python` ≈ 2 min (de ellos «Datos reales» 68 s + pytest 38 s; pip 9 s); trabajo `web` ≈ 6,5 min (pip 7 s, datos 78 s incluida `scraper.web`, Playwright 23 s, navegador 4 min 47 s). Total 2.910 min en 15 días; ejecutados en paralelo, los **minutos facturables son la suma de ambos trabajos** (≈ 8,5 min por envío).
- *Permisos.* `contents: read`. Sin concurrencia definida: **dos envíos seguidos ejecutan dos veces todo** (7 canceladas hacen pensar que alguien cancela a mano; añadir `concurrency` con `cancel-in-progress: true` por rama ahorraría minutos; sin medir cuánto).
- *Caché.* Solo `pip`. `superponer` trae `datos` con `--depth=1` (N9.70).
- *Si falla.* Impide `publicar-rama`. `aviso.yml` avisa solo de fallos.
- *Alternativas.* `playwright test --shard`, `pytest-xdist` (ya), `actions/cache` de los navegadores de Playwright (~23 s hoy), reutilizar `site` ya generado entre `publicar-rama` y `pruebas`: **`publicar-rama` repite el navegador entero** (~5 min) justo después de que `Pruebas` lo pasó (con los mismos datos y la misma rama): minutos duplicados (≈ 5 min por publicación; 166 publicaciones ⇒ ≈ 14 h; sin medir exactamente).
- *Tareas propuestas.* (1) `concurrency: group: pruebas-${{ github.ref }}, cancel-in-progress: true` → medir minutos semanales; 1 paso. (2) `publicar-rama` reutiliza el resultado de `Pruebas` para el navegador y solo corre `validar --puerta` (necesita el `validacion_web.json` como artefacto de `Pruebas`) → ahorro ~5 min por fusión; 2 pasos. (3) Clasificar los 148 fallos por causa (código, datos de `datos`, red) → 1 paso.

**D.7.6 `aviso.yml` — «Aviso de ejecuciones terminadas» (30 líneas)**

- *Negocio.* Comenta en la PR #30 para despertar a la sesión cuando termina la carga, o cuando fallan Pruebas o la publicación de rama.
- *Disparador.* `workflow_run` de tres workflows (completed). Permisos `pull-requests: write, issues: write, contents: read`. Sin concurrencia ni timeout (por defecto 360 min; el trabajo dura segundos).
- *Medido.* 647 ejecuciones: 519 «skipped» (la condición `if` las salta) y 128 comentarios; medio minuto de media (≈ 72 min en total, casi todo de los 128 reales: 5,9 min el máximo — una espera de la API).
- *Comportamiento.* Interpolar `${{ github.event.workflow_run.head_branch }}` **dentro de una orden de shell** es una vía de inyección si un nombre de rama contuviese comillas o backticks (la rama la crea quien tenga acceso de escritura; riesgo bajo, pero la práctica recomendada por GitHub es pasar el valor por `env:`). Además, **«Actualización de datos y web» avisa siempre**, también en las 8 min diarias vacías (ruido).
- *Tareas propuestas.* (1) Pasar `head_branch`/`name`/`conclusion` por `env:` en vez de interpolarlos → `actionlint`/`zizmor` sin avisos; 1 paso. (2) Avisar de la diaria solo si no es una ejecución vacía (leer `data/estado_pipeline.json` o usar el código de salida 78/«neutral») → menos comentarios; 1 paso.

### D.8 Servicios externos de esta parte

| Servicio | Quién lo usa | Límite verificado/medido | Estado |
|---|---|---|---|
| Cover Art Archive / archive.org | `portadas` | «sin reglas de límite» pero 503 documentado; 429 medido a 1,2 s (config); redirección 307 | Respetado (`break` ante 403/429/503 en CAA) |
| Sitios de revistas | `portadas` (ext) | Desconocido, sin `robots.txt` | **Incumple «parar ante bloqueo»**; sin ejecutar aún |
| Metacritic | `referencias` | Vía `Navegador` (robots.txt, ritmo por host) | Funciona (151 discos) |
| MusicBrainz | `referencias` | 1,1 s entre llamadas | Con caché |
| GitHub Actions / Pages | workflows | Trabajo máx. 360 min; 1 trabajo en espera por grupo; Pages 1 GB; caché 10 GB y 7 días; repositorio público = minutos gratuitos | Cuota de caché no legible desde la sesión |
| data.metabrainz.org | `universo` | Volcado completo ~8 GB | Funciona (15–22 min) |
| Deezer | `web` (solo enlaza URLs del CDN) | Límite de 50/5 s **sin verificar hoy** | — |

### D.9 Rendimiento y tiempos de esta parte (resumen)

| Fase / paso | Tiempo | Cómo se midió |
|---|---:|---|
| informe | 1,9 s (Actions 2–4 s) | local y #89 |
| portadas | 5,8 min por 71 copias (1,2 s de intervalo) | registro #89; hoy `intervalo: 3` ⇒ sin medir |
| web (generar) | 7,5 s local · 15 s Actions | local y #89 |
| web (subir a git: `git add -A -f` + commit + push de ~24.000 ficheros) | **≈ 2 min 10 s** | `estado_pipeline.json`: fin de la fase `web` 21:20:04 → fin de ejecución 21:22:14 (#93); no se separó el `git add` del `push` |
| referencias | 16 s | #89 |
| validar (Python) | 5,7 s local · 23 s Actions | local y #89 |
| auditoria | 0,4 s local · 5 s Actions | local y #89 |
| navegador de validación (`web.mjs` en serie) | 4 min 54 s | #89 |
| paso «Validación automática» completo | 5,1–6,2 min | #89, #93, #96 |
| Pruebas (python + web) | ≈ 2 + 6,5 min | #1 de la lista de ejecuciones |
| Preparación de `semanal.yml` (checkout 47 s, pip 7 s, caché 27 s) | ≈ 1,5 min | #96 |

Lo que **no** se pudo medir y por qué: llamadas reales por servicio y caché de `portadas`/`referencias` (el registro no las separa); tiempo del `git add` frente al `push`; el tiempo de cada parte A/B/C del navegador; el uso real de la caché de Actions (el proxy de la sesión rechaza `/actions/cache`); `referencias` y `portadas` contra la red (no se lanzaron: no corresponden y respetan límites de terceros); los registros de #89 son de hace 4 días y la mayoría de las ejecuciones anteriores ya no tienen registro.

### D.10 Resumen de tareas propuestas (para `data/tareas.yaml`; las crea quien tenga la lista, no esta sección)

Prioridad alta: **D.7.1-1** (guardar la caché), **D.5.2/D.7.1-4** (validación no puede ocultar que no subió), **D.3.1** (publicar la web con `scraper.web` en `publicar.yml`), **D.2.1** (revistas: parar ante bloqueo), **D.7.1-3** (parada a 320 min con guardado, ligada a línea B/C).
Prioridad media: D.1.1/D.6.2 (fases no críticas), D.1.2 (protección «cero datos»), D.1.3 (escrituras atómicas), D.3.2 (no versionar lo regenerable), D.5.1 (orden navegador→validar→auditoría), D.5.4/D.7.1-5 (no repetir el navegador si no hay cambios), D.7.1-8 (histórico de tiempos), D.7.5-1/2 (concurrencia de Pruebas y navegador duplicado en `publicar-rama`), D.7.1-2 (caché entre ramas).
Prioridad baja: ICS estables (D.3.3), `discos.json` (D.3.5), reducción de portadas (D.2.3), `aviso.yml` por `env:` (D.7.6-1), permisos mínimos (D.7.1-6), `validar.py` por capas (D.5.6), segunda referencia (D.4.2).
Total propuestas: 49 puntos agrupados en las 6 fases y 6 workflows (detalle en cada subsección).

**Validación sin subir (D.5.2 / D.7.1-4, 20-dic).** El paso «Validación automática» lleva `continue-on-error` (un fallo de validación no borra datos), por lo que su `exit 1` por no poder subir no ponía la ejecución en rojo. Ahora escribe `sin_subir=si` y el paso «Comprobar que la validación se subió» falla a la vista (prueba estática en `tests/test_workflow.py`). Pendiente: confirmarlo en una carga real.

<!-- fin N9.81-D -->

## N9.81-E. Alternativas ampliadas por fase y para la arquitectura global

Escrito el 12-dic-2026 a petición del usuario («¿se han mirado de verdad otros frameworks, librerías, modelos, servicios, lotes, caché, multihilo…?»). Las secciones A–D citaban muchas alternativas en una línea; aquí cada una se **verifica** (versión, fecha y licencia salen de la API JSON de PyPI consultada hoy; compatibilidad = `requires_python` publicado, probado en Python 3.13 del entorno, **no** en el 3.12 de las Actions: sin verificar en 3.12) y, donde se podía, se **mide en local**. Reglas aplicadas: coste 0, ≤ 1 petición/s a MusicBrainz, robots.txt, y parar si hay bloqueo (Wikipedia contestó 429 al ritmo normal desde esta IP compartida: se dejó de pedirle). No se instaló nada en el repositorio (entorno virtual temporal). **Estrellas y actividad en GitHub: sin verificar** (la API de GitHub no está disponible en esta sesión); «actividad» = fecha de la última versión en PyPI. Corrección a A–D: la sección D.1 dice que `util.similitud` usa rapidfuzz; **es falso**: usa `difflib.SequenceMatcher` (`scraper/util.py:73`); `rapidfuzz` está en `requirements.txt` pero solo lo usa `validar.py`. Corregido en D.1.

### E.1 Lo que se midió hoy (todo reproducible; scripts en el scratchpad de la sesión, no en el repositorio)

| # | Qué | Cómo | Resultado |
|---|---|---|---|
| M1 | **Emparejar «artista–título» con MusicBrainz**: 200 pares reales (100 con la entrada distinta del nombre de MusicBrainz, 100 al azar) buscados entre 14.791 discos de `data/cache/musicbrainz.json` (rama `datos`) | La «verdad» es el `rg` que ya devolvió la API; **ojo: la elige nuestro propio emparejador, así que mide acuerdo con él, no verdad externa** | Ver tabla E.1.1 |
| M2 | **Caché condicional (ETag / If-None-Match)** con 20 URLs reales de las fuentes RSS del proyecto (`savingcountrymusic.com/feed/?paged=2..11` y `whiskeyriff.com/feed/?paged=2..11`), 1 petición cada 2 s | Dos pasadas: la segunda con `If-None-Match` | **20/20 con ETag y Last-Modified; la segunda pasada: 20 × 304 y 0 KB** frente a 2.437 KB de la primera. El tiempo no baja (el límite por servidor manda), baja el ancho de banda, la carga del servidor y el análisis del XML |
| M2b | Lo mismo con Wikipedia REST (`/api/rest_v1/page/html/…`, 20 páginas) | idem | Solo 7/20 se descargaron (el resto, **429**); esas 7 dieron 304. No concluyente: Wikipedia limita esta IP compartida |
| M2c | `requests-cache` 1.3.3 (SQLite) y a mano, 20 JSON de PyPI | idem | A mano: 20 × 304, 0 KB (frente a 43 MB). `requests-cache` con `cache_control=True`: la 2.ª pasada salió de la caché en 0,05 s por el `Cache-Control` del servidor |
| M3 | **httpx / aiohttp / hilos** contra un servidor local simulado (aiohttp, 50 ms de latencia, 20 KB por respuesta, 200 peticiones) | `127.0.0.1`, sin proxy | Ver tabla E.1.2 |
| M4 | **Extraer texto de páginas**: `trafilatura` 2.4.0 y `readability-lxml` 0.9 frente a `html_a_texto` propio, sobre 30 páginas HTML de la caché HTTP de `datos` (muestra de 797 ficheros; las 30 son Bandcamp, listas de fin de año y Tidal; **solo 1–2 son reseñas**) | Se cuenta si el resultado no está vacío y si conserva el título (`h1`) de la página | Ver tabla E.1.3 |
| M5 | **Clasificar géneros con embeddings estáticos** (`model2vec` 0.12.1, modelo `potion-base-8M`, 8 M parámetros, CPU) sobre la muestra revisada `data/revision_clasificacion.csv` (97 discos con etiquetas y subgénero esperado), 54 subgéneros de la taxonomía (sin alias) | Subgénero con mayor suma de similitudes de las etiquetas | **62/97** aciertan en el primer puesto; la regla actual acierta **95/97** con «al menos un subgénero esperado» (**medida no idéntica**: la regla puede dar hasta 4; aun así la diferencia es grande) |
| M6 | **Validar el esquema**: `jsonschema` 4.26.0 (ya en `requirements-dev.txt`) y `pandera` 0.36.0 sobre las 13.013 filas de `discos.json` | Esquema de 6 campos | jsonschema **0,35 s**, 0 inválidas; pandera **0,12 s** (con pandas), todo correcto |
| M7 | **Leer los JSON grandes**: `json` / `orjson` 3.13.0 / DuckDB 2.0.1 (`read_json_auto`) | `discos.json` 40 MB, `candidatos.json` 49 MB | json 0,40 / 0,55 s; **orjson 0,21 / 0,26 s**; DuckDB 1,01 / 1,22 s (sin ganancia: A.4.4 ya concluía que no hace falta) |
| M8 | **Mismo resultado con `rapidfuzz` que con `difflib` en el umbral 0,86?** | 3.000 pares de títulos con las mismas dos primeras letras | 0 decisiones distintas; diferencia máxima del valor 0,26 (los algoritmos no son idénticos). Prueba **pobre** (casi todos los pares son muy distintos): hay que repetirla con los 22.268 casos reales antes de cambiar |

**E.1.1 Emparejar (M1).** 200 consultas contra 14.791 candidatos.

| Método | Versión · fecha · licencia | Acierta | Tiempo (200 consultas) | Lectura |
|---|---|:-:|---|---|
| `difflib.SequenceMatcher` (**actual**, `util.similitud`), fuerza bruta con filtro de título | biblioteca estándar | 197/200 (difíciles 97/100) | **42,1 s** | referencia |
| `rapidfuzz` `process.cdist` (ratio, 0,6 título + 0,4 artista, igual que `_elegir`) | 3.14.7 · 1-dic-2026 · MIT | 197/200 (97/100) | **0,38 s** (≈ 110 × menos) | mismo acuerdo, mismo criterio: **adoptar** para el índice local |
| `rapidfuzz` `token_set_ratio` sobre «artista título» | idem | 190/200 (96/100) | 1,1 s | peor: ignora el orden |
| `rapidfuzz` `WRatio` sobre «artista título» | idem | 167/200 (67/100) | 3,0 s | **descartar** (se pasa de permisivo) |
| `recordlinkage` Jaro-Winkler, índice completo | 0.16 · **jul-2023** · BSD-3 | 195/200 (95/100) | 12,8 s | proyecto sin versión nueva en 3,4 años; descartar |
| `model2vec` potion-base-8M, coseno sobre «artista título» | 0.12.1 · dic-2026 · MIT; modelo de Hugging Face (alcanzable desde aquí) | 192/200 (92/100) | 0,16 s + 2,3 s de cargar el modelo | bueno sin reglas; sirve como **segunda opinión** para los «no encontrado», no para decidir; sin medir su tasa de falsos positivos |
| `splink` (Fellegi-Sunter, DuckDB), EM sin supervisión, bloqueo por 3 letras del título y artista exacto, **sin afinar** | 5.0.0 · 28-sep-2026 · MIT; 2,1 MB | 173/200 (77/100) | 1,0 s | su fuerte es enlazar millones de registros sin referencia; aquí hay una referencia y reglas finas (apellido+inicial); descartar, o probar con etiquetas |
| `dedupe` | 3.0.3 · **ago-2024** · MIT | sin medir | — | requiere entrenar con ejemplos etiquetados; sin versión en 2,3 años; descartar |

**E.1.2 Hilos frente a asíncrono (M3).** 200 peticiones, 50 ms cada una.

| Variante | Tiempo | Peticiones/s |
|---|---|---|
| `requests` secuencial | 10,39 s | 19 |
| `requests` + 4 hilos | 2,69 s | 74 |
| `requests` + 16 hilos | 0,70 s | 285 |
| `httpx` 0.29.0 async, 4 / 16 conexiones | 2,71 / 0,71 s | 74 / 281 |
| `aiohttp` 3.14.5 async, 4 / 16 | 2,59 / 0,69 s | 77 / 289 |
| **`requests` + 4 hilos + candado que duerme 50 ms (como `http.py`)** | **10,25 s** | **20** |
| `httpx` async + cubo a 20/s | 10,02 s | 20 |

Conclusión **medida**: con la misma concurrencia, hilos y asíncrono dan lo mismo (±3 %); y en cuanto hay un límite de ritmo por servidor (siempre en nuestro caso: MusicBrainz 1/s, Bandcamp 1/4 s) **el límite manda y la tecnología no importa**. Pasar a `asyncio` no acelera nada por sí mismo. Lo que sí mejora es repartir el límite **entre servidores** (que un candado por servidor no bloquee a los demás), y eso se logra igual con hilos (ya se hace con `hilos_fuentes`).

**E.1.3 Extraer texto (M4).** 30 páginas.

| Extractor | Tiempo | No vacías | Texto mediano | Conservan el título |
|---|---|---|---|---|
| `html_a_texto` propio (cuerpo entero) | 0,72 s | 26/30 | 5.075 car. | 26/30 |
| `trafilatura` 2.4.0 (`favor_recall`) | 0,78 s | 26/30 | 2.846 | 21/30 |
| `trafilatura` por defecto | 1,06 s | 26/30 | 1.756 | 19/30 |
| `readability-lxml` 0.9 | 0,88 s | 17/30 | 427 | 8/30 |

Muestra **mala** para juzgar reseñas (casi no hay reseñas); aun así `trafilatura` quita cosas que nuestros lectores necesitan (títulos, tablas) y los lectores del proyecto ya usan **selectores CSS por fuente** (`data/fuentes.yaml`), que son más precisos que un extractor general para páginas conocidas. Queda como opción solo para la **frase de reseñas de fuentes nuevas sin selector** (sin medir con reseñas reales).

### E.2 Arquitectura global: alternativas, por tema

Criterios: **coste 0** · **complejidad** (pasos) · **riesgo** · **ganancia** (medida = M# de E.1; estimada = razonada; sin medir) · **decisión**. Versiones: PyPI, 12-dic-2026.

#### E.2.1 Orquestación, planificación y CI

| Alternativa | Dato verificado | Coste 0 y compatibilidad | Ganancia | Decisión |
|---|---|---|---|---|
| **GitHub Actions + `needs:` + autorrelanzado** (A.4.6, A5) | Ya en uso; límite de 6 h por trabajo y cron sin hora garantizada (medido en A.0-4) | sí | resuelve el reloj y la reanudación | **adoptar** (A5; ya decidido) |
| **Prefect** 3.9.8 (10-dic-2026, Apache-2.0, Python ≥ 3.11, rueda 6,9 MB) | Reintentos, caché de tareas, interfaz; la nube gratuita es un servicio externo con cuenta | sí, solo ejecutado en local; **la interfaz y el estado persistente piden servidor** | No resuelve que el ejecutor de Actions sea efímero. Sin medir | descartar (igual que A.4.6) |
| **Dagster** 1.13.33 (10-dic-2026, Apache-2.0, ≥ 3.11, 2 MB + dependencias) | Activos con versión y «backfills»; ver su servidor `dagster-webserver` | sí en local | Ideal para bronce/plata/oro, pero mismo problema del ejecutor efímero | descartar ahora; **revisar si se sale de Actions** |
| **Kestra** | Orquestador en Java con servidor propio; en PyPI `kestra` 2.1.0 es solo el cliente (12 KB). Detalles del servidor: **sin verificar** | requiere servidor | — | descartar |
| **dlt** 1.33.0 (2-dic-2026, Apache-2.0, ≥ 3.10, 1,6 MB) | Carga incremental con estado (`dlt.sources.incremental`), esquema inferido y versionado, destinos DuckDB/Parquet/filesystem | sí | Daría estado incremental y esquema «de serie» a los lectores REST; pero el estado se guarda en su propia carpeta/destino y habría que persistirla (misma pregunta que hoy). Sin medir | **probar en una sola fuente** (E10); no migrar el pipeline |
| **Snakemake** 9.27.2 (15-nov-2026, MIT, ≥ 3.11) | Grafo de ficheros, reproceso parcial; admite disparadores por contenido | sí | Duplica A11 (versión de esquema) con otra herramienta | descartar |
| **DVC** 3.67.1 (31-mar-2026, Apache-2.0) | Datos versionados fuera de git con almacén remoto; necesita un remoto (S3, etc.) | **no** sin un almacén gratuito aparte; GitHub Releases no es un remoto DVC | — | descartar: las Releases (A.4.5) cubren el caso sin dependencia |
| **Make / just** | Orden de comandos; `just` se instala aparte (sin verificar versión) | sí | Ya hay `pipeline.py` | descartar |
| `actionlint` (paquete `actionlint-py` 1.7.12.25, sep-2026) | Análisis estático de los YAML | sí | evita fallos como el de `setup-python` + glob (A17) | **adoptar** (A17 ya lo prevé) |

#### E.2.2 Persistencia y caché

| Alternativa | Dato verificado | Coste 0 | Ganancia | Decisión |
|---|---|:-:|---|---|
| JSON en git `datos` para datos finales (A.4.4) | 346 MB; `json` 0,40 s, `orjson` 0,21 s (M7) | sí | suficiente | **mantener**; `orjson` 3.13.0 (MPL-2.0 AND Apache-2.0/MIT, 133 KB) es un cambio de 1 línea con ≈ 2 × en lectura: ganancia de ~0,2 s por fichero (**no justifica una dependencia** por sí sola; sí si `validar`/`web` leen muchos) |
| Parquet + DuckDB 2.0.1 como derivado | 7,3 × menos que JSON (A.4.4), lectura 1,0–1,2 s (M7) | sí (21 MB de rueda) | análisis; no tamaño | **probar** solo para `validar` (A13) |
| SQLite por servicio para la caché HTTP | `requests-cache` 1.3.3 (3-jul-2026, BSD-2, 69 KB) guarda en SQLite y respeta `Cache-Control`/ETag | sí | Sustituye 127.000 ficheros por 6–8 ficheros y guarda la fecha dentro (A2) | **probar** como implementación de A2; ojo: `Navegador` ya tiene robots, candado y bloqueo propios, y `requests-cache` solo aportaría la parte de almacenamiento y validadores. Alternativa: 60 líneas propias sobre `sqlite3` (biblioteca estándar, 0 dependencias). **Preferir la propia**: la librería no sabe de «Bloqueado» ni de caducidad por servicio |
| `hishel` 2.1.0 (5-dic-2026) | Caché HTTP para `httpx`/`requests`, cumple RFC 9111; **licencia no figura en PyPI** (sin verificar) | sí | Igual que arriba, pero atado a httpx | descartar |
| Release de GitHub (`gh release upload --clobber`) / caché de Actions (A.4.5) | Ver A.4.5 | sí | decidido en A1/A3 | **adoptar** (ya decidido) |
| Almacén de Hugging Face (`huggingface-hub` 2.7.0, `datasets` 5.2.0) | Repositorios de datos gratuitos con LFS; **límites de tamaño y términos: sin verificar** | sí, con cuenta y token propio | Alternativa a las Releases (2 GB por fichero) si se queda corto | **no ahora** (otra cuenta externa) |
| Compresión **Zstandard** (`zstandard` 0.26.0 o `pyzstd` 0.20.1, BSD-3, ≥ 3.11) para las cachés guardadas | `tar.zst` ya previsto en A1 | sí | Parquet+zstd dio 7,3 × (A.4.4); sin medir `zstd` sobre las páginas | **adoptar** en A1 (sin medir ganancia exacta) |

#### E.2.3 Capa HTTP, concurrencia y descargas masivas

| Alternativa | Dato verificado | Coste 0 y compatibilidad | Ganancia | Decisión |
|---|---|---|---|---|
| **Caché condicional a mano** en `Navegador` (guardar `ETag`/`Last-Modified` con el registro; reenviar `If-None-Match`/`If-Modified-Since`; 304 = renovar fecha) | **M2: 20/20 URLs de nuestras fuentes RSS dan 304 y 0 KB** | sí; 30 líneas; encaja con A2 (fecha interna) | −100 % de bytes y de análisis en lo no modificado; el tiempo sigue limitado por el ritmo. Wikipedia REST también da ETag (M2b) | **adoptar** (E1) |
| `requests-cache` 1.3.3 / `hishel` 2.1.0 | M2c | sí | ver E.2.2 | probar solo el almacenamiento; preferir implementación propia |
| `httpx` 0.29.0 (BSD-3, 71 KB, HTTP/2 opcional) | M3: igual que hilos | sí | HTTP/2 no aporta con un servidor y 1 petición cada 1–4 s; sin medir con servidores reales | **descartar** como cambio de diseño |
| `aiohttp` 3.14.5 (1,3 MB) | M3: igual que hilos | sí | idem | descartar |
| **Scrapy** 2.20.0 (6-nov-2026, BSD-3, ≥ 3.11) | `AUTOTHROTTLE`, `HTTPCACHE`, reintentos, `robots.txt`, `DOWNLOAD_DELAY` por dominio | sí; marco entero (Twisted) | Reescribir los 30+ lectores YAML y el candado de `http.py` por un marco que ya hace lo mismo; sin medir | **descartar** (no hay ganancia sobre M3; coste de reescritura alto) |
| **Crawlee for Python** 1.11.6 (11-dic-2026, Apache-2.0, ≥ 3.10) | Cola de peticiones persistente, reintentos, sesiones; orientado a navegadores y a Apify | sí | Su cola persistente resolvería «reanudable» dentro de una fuente, pero estado propio | descartar; **leer su cola como idea** para E4 |
| `feedparser` 6.0.14 (30-jul-2026, BSD-2, ≥ 3.10) | Parser RSS/Atom tolerante | sí | Nuestro lector `rss` ya funciona sobre 3+ feeds; `feedparser` da `etag`/`modified` en su API, pero ya se hace a mano | **opcional**: no hay medida que lo pida |
| `tenacity` 9.2.1 (7-oct-2026, Apache-2.0) / `aiolimiter` 1.3.0 / `pyrate-limiter` 4.6.0 | Reintentos con retroceso / cubo de fichas | sí | `http.py` ya tiene candado y `Retry-After`; falta retroceso exponencial en 5xx (A8) | **adoptar la idea** (retroceso con aleatoriedad); implementarla en `http.py` sin dependencia |
| **Volcados masivos** (A.4.1) | MusicBrainz JSON 1 GB (`release-group`); Discogs `masters` 609 MB; **Wikidata `latest-all.json.bz2` 104.284.183.510 bytes ≈ 97 GB (medido hoy con HEAD, Last-Modified 8-dic)**; `enwiki-latest-pages-articles.xml.bz2` 26.008.885.529 bytes ≈ 24 GB; ListenBrainz: dos completos al mes y los incrementales (la documentación se contradice sobre la frecuencia, **sin verificar**); Common Crawl: gratis por HTTP en `data.commoncrawl.org` y por índice, **cientos de TB**, sin límites publicados (su guía pide leer desde AWS us-east-1) | sí | Solo MusicBrainz y Discogs caben en una Action; Wikidata y Wikipedia completos **no** (97 y 24 GB) | MusicBrainz **adoptar** (A6); Discogs probar (A20); Wikipedia/Wikidata/Common Crawl **descartar** (tamaño) |
| Alimentadores por servicio (RSS/Atom de revistas, mapas de sitio, feeds de Bandcamp) | Medido hoy: `pitchfork.com/feed/feed-album-reviews/rss` 200, 21.895 bytes; `consequence.net/feed/` con ETag y Last-Modified; `stereogum.com/feed/` responde 308; **robots.txt y términos de cada uno: sin comprobar** | sí | Reseñas recientes baratas, con 304; pero solo lo reciente | **probar** (E8): añadir feeds a `fuentes.yaml` es solo configuración |

#### E.2.4 Observabilidad, configuración y calidad de datos

| Alternativa | Dato verificado | Coste 0 | Ganancia | Decisión |
|---|---|:-:|---|---|
| Métricas propias en JSON (A7) | — | sí | decidido | **adoptar** |
| `jsonschema` 4.26.0 (ene-2026, MIT, 88 KB) **ya en `requirements-dev.txt`, sin usar** | M6: 13.013 filas en 0,35 s | sí | Esquemas por fichero de salida con versión (A11): un cambio de formato falla en la fase que lo produce, no 3 fases después | **adoptar** (E2) |
| `pandera` 0.36.0 (10-nov-2026, MIT, 590 KB) | M6: 0,12 s, pero exige pandas (~15 MB más) | sí | Más cómodo para comprobaciones estadísticas (rangos, únicos); duplica `validar.py` | probar solo si se acepta pandas; si no, descartar |
| `great-expectations` 1.25.0 (12-nov-2026, Apache-2.0, 5,6 MB + muchas dependencias) | Expectativas + informe HTML | sí | Pesado para 15 comprobaciones; `validar.py` ya las cubre | descartar |
| `pydantic` 2.14.4 (MIT) | Modelos tipados y validación al leer | sí | Frontera tipada por fase; migración larga | descartar ahora |
| `ruff` 0.17.7 / `uv` 0.13.15 (12-dic-2026, MIT/Apache) | Formateo y análisis; `uv pip compile` genera un bloqueo con sumas de comprobación | sí | Reproducibilidad (hoy versiones fijas a mano + Dependabot): ganancia pequeña | opcional (E9) |
| Configuración en `data/*.yaml` (hoy) | `data/config.yaml` 25 KB | sí | ya cumple; faltan A21 y las URLs de API en el código | **mantener** y terminar A21 |

### E.3 Por fase (14): alternativas comparadas

La columna «Decisión» usa: **adoptar** (hay medida o decisión previa), **probar** (hay indicio, falta medir), **descartar** (con motivo). Las cifras de A–D se citan sin repetir su medición.

#### E.3.1 `recoger`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Emparejado local con el volcado `release-group` + `rapidfuzz.process.cdist` (en bloques por primera letra para no pasar de la memoria) | M1: 197/200 como `difflib` (la referencia), 0,38 s frente a 42 s en 200 consultas; MB `release-group.tar.xz` ≈ 1 GB (A.4.1) | La fase de 250 min en MusicBrainz → decenas de minutos (estimado, A6); el emparejador es 110 × más rápido en cálculo | **adoptar** (A6 con `rapidfuzz`, no `difflib`) |
| Segunda opinión con embeddings (`model2vec`) para los 7.027 «no encontrado» | M1: 92/100 en los difíciles, 0,16 s por 200 | Detectar falsos negativos (hipótesis de A.7: ¿cuántos de los 32 % lo son?); **sin medir** sobre los «no encontrado» (no tienen verdad) | **probar** en E3 como informe, no como decisor |
| `splink` 5.0.0 / `recordlinkage` 0.16 / `dedupe` 3.0.3 | M1: 173 / 195 / sin medir | Peor o igual, más dependencias (2 MB + DuckDB) | **descartar** (`dedupe` y `recordlinkage` sin versión desde 2024 y 2023) |
| Scrapy 2.20.0 / Crawlee 1.11.6 para leer las ~72 fuentes | M3: sin ganancia con límite por servidor | Reescritura de lectores | **descartar** |
| `feedparser` 6.0.14 para los lectores `rss` | Ya funciona; M2: ETag en las dos fuentes RSS reales | Marginal | opcional |
| Caché condicional (ETag) en lecturas de fuentes | M2: 20/20 × 304 | Ahorra ancho de banda y análisis de las 3 semanas releídas (`dias_relectura_incremental: 21`) | **adoptar** (E1) |
| Escalonar reintentos y radar_deezer en paralelo | A10 y G8 de B | Ya propuestas | ya decidido |
| Fuente masiva abierta: Discogs `masters` (609 MB), ListenBrainz `fresh-releases` | A.4.1 | Más cobertura, no más velocidad | A20 / mantener |

#### E.3.2 `enriquecer`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Pedir a TheAudioDB solo a quien no tiene etiquetas (B.2) | 1.205 llamadas a 2,2 s = 44 min (§5 bis); 72 % vacías (B.2) | −40 min (estimado) | **adoptar** (ya propuesto en B) |
| Lotes de ListenBrainz (`/1/popularity/*`) | Ya adoptado | — | mantener |
| Volcado de MusicBrainz `artist` (2 GB) para etiquetas y enlaces | A.4.1; B.2 | evita llamadas por artista; sin medir descarga + filtro | **probar** (junto con A6) |
| Última.fm (`pylast` 7.3.0, nov-2026, Apache-2.0): **requiere clave gratuita; condiciones de uso y límite: sin verificar** | Etiquetas sociales útiles para subgéneros | Aporta señal; riesgo de términos | **probar** solo tras leer sus términos; el usuario debe aprobar cualquier clave (regla de secretos) |
| Cola con prioridades por servidor (cubo de fichas con hilos) | M3 | Reparte el límite entre servidores; la tecnología da igual | **adoptar** la idea con hilos (E4) |
| `httpx`/asyncio | M3 | 0 | descartar |

#### E.3.3 `criticas` (Wikipedia)

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Parser propio de plantillas | Hoy | — | mantener |
| `mwparserfromhell` 0.7.3 (9-dic-2026, MIT, ≥ 3.11) | Parser de wikitexto de la comunidad de Wikipedia | Más robusto ante plantillas anidadas; sin medir sobre los 1.400 artículos | **probar** con 30 artículos de `criticas_wikipedia.json` |
| API de varios títulos por llamada (hasta 50, **sin verificar hoy**) | `/w/api.php` bajo `Disallow` en robots (B.3) | 1.400 lecturas → ~30 | **decisión del usuario** (política); no se prueba hoy: Wikipedia ya devolvió 429 a esta IP (M2b) |
| Volcado de Wikipedia (24 GB) / Wikidata (97 GB) | Medido hoy (HEAD) | No cabe en una Action | **descartar** |
| Caché condicional | Wikipedia REST da ETag (M2b, 7 páginas) | 304 sin cuerpo | **adoptar** con E1 |
| Escalonar la caducidad (B.0-4) | — | evita la ola del 18–21 dic | ya propuesto |

#### E.3.4 `busqueda_inversa`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| RSS de búsqueda `?s=…&feed=rss2` de WordPress | B.4 (a); `feedparser` | Más estable que la REST; sin medir cobertura | **probar** |
| `trafilatura` 2.4.0 para extraer la frase de la reseña hallada | M4: pierde el título en 30 % de las páginas y no hay muestra de reseñas | Solo para fuentes sin selector | **probar** con 20 reseñas reales (E7) |
| Feeds de revistas con ETag (Pitchfork, Consequence: M2/E.2.3) | Medido hoy | Reseñas nuevas sin buscar disco a disco | **probar** (E8) |
| Common Crawl (índice + WARC) | Gratis, TB; sin límites publicados | «demasiado pesado» (B.4) | **descartar** |
| Buscadores web | B.4: términos y coste | — | **descartar** (regla de no gastar) |

#### E.3.5 `clasificar` y `clasificar_2`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Regla de palabras + Wikidata (**actual**) | 88 % precisión, 56 % cobertura (A.4.7) | referencia | mantener |
| Embeddings estáticos `model2vec` (8 M) | M5: 62/97 en primer puesto frente a 95/97 de la regla (no idéntico) | peor | **descartar** como clasificador; **probar** como sugeridor de alias para la taxonomía propuesta |
| MiniLM / NLI DeBERTa / Essentia + Discogs-EffNet | 48–65 %, 33–57 %, 35–59 % (A.4.7); Essentia en PyPI: `essentia-tensorflow` **AGPL-3.0**, rueda de 167 MB | peor, más pesado | **descartar** (confirmado) |
| Regresión logística sobre etiquetas con las 11.622 clasificaciones (C) | Sin medir | Posible para los 953 country sin subgénero | **probar** (T-C2) |
| `clasificar_2` fundida en `mapear` (C) | 16 s y un commit | trivial | ya propuesto |
| LLM del plan Pro para dudosos | Regla del usuario: solo ese LLM | Calidad; coste de cuota | mantener solo con token (ya) |

#### E.3.6 `mapear`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Wikidata `wbsearchentities` por etiqueta (**actual**) | 163 de 1.267 resueltas (13 %) | referencia | mantener |
| **SPARQL con `VALUES`** (cientos de etiquetas por consulta) | C; sin medir en esta sesión | De miles de llamadas a decenas | **probar** (T de C; no repetido aquí) |
| Géneros de MusicBrainz (lista con «subgénero de») y estilos de Discogs `masters` | A20 | Vocabulario ~500 estilos, sin red por etiqueta | **probar** |
| Embeddings (`model2vec`) para proponer **alias** (no para decidir) | M5 | Reduce trabajo humano de revisión | **probar** (E3b) |
| `rapidfuzz` sobre la lista curada | 77 % precisión, 27 % respuesta (N0.21) | bajo | descartar |

#### E.3.7 `artistas`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Volcado `artist` de MusicBrainz (≈ 2 GB) | A.4.1; C | Quita ~2,5 h de MusicBrainz de la recarga forzada | **adoptar** (junto con A6; reutiliza la descarga) |
| `musicbrainzngs` 0.7.1 | **última versión ene-2020** | — | **descartar** (abandonada) |
| ListenBrainz por lotes | Ya adoptado | — | mantener |
| Deezer por lotes | No hay endpoint de lotes **verificado**; 0,25 s/petición | — | sin cambio |
| Wikidata dump / SPARQL de enlaces | 97 GB / SPARQL por lotes | SPARQL sí posible, dump no | **probar** SPARQL; dump descartado |
| Última.fm (`pylast`) | términos sin verificar | Señal de popularidad | **probar** solo con aprobación |

#### E.3.8 `informe`

| Alternativa | Dato | Decisión |
|---|---|---|
| Biblioteca estándar y `difflib` (corregido en D.1) | 4 s; D.1 | **mantener**; cambio a `rapidfuzz` solo si se mide con los 22.268 casos (M8) |
| Plantillas Jinja2 | D.1: no compensa | descartar |
| DuckDB (consultas sobre `discos.json`) | M7: 1 s de carga | descartar (los 4 s no lo piden) |

#### E.3.9 `portadas`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Cover Art Archive vía redirección (**actual**; medido hoy: `coverartarchive.org/release-group/…` responde 307 hacia el almacén) | D.2 | — | mantener |
| WebP/AVIF con Pillow 13.0.0 | D.2: 30–40 % menos (**estimado**) | Menos peso en Pages | **probar** (1 paso) |
| Caché condicional de la imagen | Las portadas son inmutables por URL; ETag no aporta | — | no hace falta |
| CDN externo | Incumple «solo GitHub» (D.2) | — | descartar |
| Modelo de visión para elegir portada | Sin medir; no hay necesidad | — | descartar |

#### E.3.10 `web`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| Generador propio (**actual**, 8 s) | D.3 | — | mantener |
| Jinja2 / Eleventy / Astro | D.3: no compensa con 8 s | — | descartar |
| Un fichero SQLite/Parquet servido a DuckDB-WASM o `sql.js` | D.3; sin medir | Menos trozos (867); reescribir `app.js` | **descartar ahora** |
| No escribir lo que no cambia (hash) | D.3 | Menos diferencias en git | **adoptar** (ya propuesto) |
| `orjson` para volcar JSON | M7: 2 × en lectura | ~0,2 s | opcional |

#### E.3.11 `referencias`

| Alternativa | Dato | Decisión |
|---|---|---|
| Lista propia de referencia (Wikipedia/MusicBrainz/ListenBrainz) | D.4 | mantener |
| ListenBrainz `fresh-releases` como segunda referencia | Medido en A.4.1 (200 con `release_group_mbid`) | **adoptar** si D.4 lo pide |
| Feeds de revistas (Pitchfork/Consequence) como señal | Medido hoy: Pitchfork 200 (21,9 KB), Consequence con ETag | **probar** |
| Scrapy/Crawlee | Sin ganancia (M3) | descartar |
| Servicios con desafío de Cloudflare (AOTY, RYM, AllMusic) | D.4: desafío anti-bots (no `robots.txt`) | **no usar** |

#### E.3.12 `validar`

| Alternativa | Dato | Ganancia | Decisión |
|---|---|---|---|
| `validar.py` propio (1.510 líneas) | D.5 | — | mantener |
| `jsonschema` 4.26.0 | M6: 0,35 s en 13.013 filas | Un esquema por fichero, versión del esquema, fallo en origen | **adoptar** (E2) |
| `pandera` 0.36.0 | M6: 0,12 s; añade pandas | cómodo, duplica | probar solo si se acepta pandas |
| Great Expectations 1.25.0 | 5,6 MB + dependencias | pesado | descartar |
| Playwright `--shard`, `actionlint` | D.5, A17 | tiempo de pruebas | **adoptar** `actionlint`; shard ya medido en D |

#### E.3.13 `auditoria`

| Alternativa | Dato | Decisión |
|---|---|---|
| Matriz requisito→prueba propia | D.6 | mantener |
| Informe con `pytest --cov` (ya en `requirements-dev.txt`) | `pytest-cov` 7.1.0 | **probar**: unir cobertura de código a la matriz (sin medir) |
| Great Expectations / Soda | duplican | descartar |

#### E.3.14 Arquitectura de `pipeline` y workflows (global; ver E.2.1–E.2.4)

Resumen: **ninguna herramienta externa de orquestación aporta lo que falta** (el problema es el ejecutor efímero y el estado, no el grafo). Lo que sí aporta valor es: caché condicional (M2), emparejado con `rapidfuzz` sobre volcado (M1), esquemas con `jsonschema` (M6), `actionlint`, y un cubo de fichas por servidor **con hilos** (M3).

### E.4 Veredicto: ¿es la arquitectura (actual + objetivo A.5) moderna, extensible, escalable, configurable y reanudable?

| Propiedad | Actual | Objetivo A.5 | Lo que falta |
|---|---|---|---|
| **Moderna** | Parcial. Piezas actuales (Python 3.12, versiones fijas, Dependabot, pruebas en paralelo, Pages) son estándar; pero HTTP sin caché condicional ni retroceso, JSON sin esquema declarado y estado entre ejecuciones en git | Sí en lo grueso (volcados, bronce/plata/oro, Releases, métricas) | Caché condicional (E1), esquemas por fichero (E2), `actionlint` (A17). **No** hace falta migrar a asyncio, Scrapy, un orquestador ni DuckDB (medido o razonado arriba) |
| **Extensible** | Sí para fuentes: 72 lectores declarados en `data/fuentes.yaml` (`texto`, `rss`, `sonda`, radares). No para fases: `FASES` es una lista en código, cada fase conoce ficheros concretos | Mejora con A11 (leer/interpretar) | Un **contrato de fase** (entradas, salidas, versión de esquema) para añadir una fase sin tocar `pipeline.py`; sin él, cada fase nueva repite el patrón de estado |
| **Escalable** | Hasta 13.013 discos y 72 fuentes sí; el límite es por servidor (M3), no de CPU. `candidatos.json` a 99,85 % del aviso de 50 MiB; 127.000 ficheros en git (A1) | Sí con volcados y trozos mensuales (A6, A12) | Una **segunda medida de escala**: simular 5 × los discos (3 años de ventana) y ver tiempo y tamaño de cada fase (sin medir). El emparejado a 14.791 candidatos ya es lineal y rápido (M1) |
| **Configurable** | Casi: `data/*.yaml`, hilos, intervalos, ventana. Quedan constantes y URLs de API en el código (A21 parcial) | Igual | Terminar A21; prueba que busque URLs en el código |
| **Reanudable** | A3, A4 hechos y probados con TERM, pero **sin carga real** (N9.84); `recoger` y MusicBrainz sin punto de control interno hasta que se registre su vaciador | Sí con A3 completo, estado `en_curso`, Releases | (1) Punto de control dentro de `recoger`; (2) la caché condicional hace que reintentar una lectura cueste 0 KB; (3) idempotencia **probada** fase a fase con una prueba «cortar en cada punto y reanudar» (hoy solo TERM a mitad de fase) |

Conclusión honesta: **la arquitectura objetivo A.5 es la adecuada para este tamaño**; lo que añade esta sección no la cambia en lo grueso: afina la capa HTTP (validadores condicionales), fija el motor de emparejado (`rapidfuzz` en bloques) y añade contratos de datos. Tres alternativas que parecían «modernas» salen **peor o igual en la medida** (asyncio/httpx, `splink`/embeddings para decidir, `trafilatura` para sustituir selectores) y se descartan con cifras.

### E.5 Tareas propuestas

Pasos = un cambio con pruebas. Las identifica la sesión que apunte `data/tareas.yaml` (no se tocan aquí).

**I. Cambian el diseño objetivo A.5**

| ID | Qué | Por qué (medido) | Cómo se valida | Pasos | Depende de |
|---|---|---|---|---|---|
| E2 | **Contratos de datos**: un esquema `jsonschema` por fichero de salida (`candidatos`, `discos`, `artistas`, lecturas) con campo `version_esquema`; cada fase valida lo que escribe y falla en origen. Añadir a A.5 un principio 6: «cada frontera bronce/plata/oro tiene esquema» | `jsonschema` ya está en `requirements-dev.txt` sin uso; M6: 0,35 s para 13.013 filas | Prueba: un campo mal formado detiene la fase que lo escribe; `validar` ya no tiene que descubrirlo; cambiar el esquema sube la versión | 4 | A11 (se hace a la vez) |
| E4 | **Cubo de fichas por servidor con hilos** (no `asyncio`): sustituye la formulación de A9 («`asyncio` o hilos con semáforo global») por «hilos con límite por host; fases de servidores distintos se solapan». Anotar en A.4.2 que `httpx`/`aiohttp` se midieron y no aportan | M3: hilos = asíncrono (±3 %); con límite por servidor, 20 peticiones/s en ambos | Prueba: dos servidores simulados con ritmos distintos; el total es el del más lento y ninguno baja de su intervalo (`test_http`) | 4 | A8 |

**II. No cambian el diseño (refinan tareas existentes o son independientes)**

| ID | Qué | Por qué | Cómo se valida | Pasos | Depende de |
|---|---|---|---|---|---|
| E1 | **Caché condicional en `Navegador`**: guardar `etag`/`last_modified` en el registro HTTP (con la fecha interna de A2), reenviar `If-None-Match`/`If-Modified-Since` cuando caduca la caché, tratar 304 como renovación; contadores «304» en las métricas (A7) | M2: 20/20 fuentes reales → 304 y 0 KB (frente a 2.437 KB); Wikipedia REST también da ETag (M2b) | Prueba con servidor local que devuelve 304; en la siguiente completa, % de 304 en las fuentes con ETag | 3 | A2 |
| E3 | **Emparejador con `rapidfuzz.process.cdist` en bloques** para el índice local del volcado (en A6) y para «menciones emparejadas» (B.0-3); medir con los 22.268 casos, no 3.000 | M1: 197/200 con 0,38 s frente a 42 s; M8 pobre | Muestra de 500 candidatos: ≥ 98 % de acuerdo con la API (la condición de A6) **y** mismas decisiones que `difflib` en los 22.268 casos reales (la tarea falla si > 0,5 % cambian) | 3 | A6 |
| E3b | **Informe de falsos negativos** de los 7.027 «no encontrado» con `model2vec` (segunda opinión, solo informe, nunca decide) | M1: 92/100 en los difíciles; la hipótesis de A.7 sigue sin medirse | Un fichero con los pares dudosos y una revisión de 50 por Claude guardada como referencia | 2 | A6 |
| E5 | **Retroceso exponencial con aleatoriedad** en `http.py` para 5xx y de red (hoy solo 503 de MusicBrainz y 429), sin dependencia nueva | A.1.7-8 y criterio 4 | Pruebas con 500/502/503 simulados | 1 | A8 |
| E6 | **`zstd` en los ficheros de A1** y medir tamaño y tiempo frente a gzip con la caché real de 349 MB | A.4.4: 7,3 × con zstd en Parquet; sin medir en páginas | Tabla de tamaños y tiempos en el resumen de la carga | 1 | A1 |
| E7 | **Medir `trafilatura` con 20 reseñas reales** (de `criticas_wikipedia` y de la búsqueda inversa) frente a selectores | M4 inconcluyente por muestra | Resultado guardado en `docs/arquitectura.md`; solo se adopta si recupera ≥ 90 % de las frases | 1 | — |
| E8 | **Feeds de revistas con ETag** (Pitchfork `feed-album-reviews`, Consequence) en `data/fuentes.yaml`; antes, leer su `robots.txt` y términos (**sin comprobar**) | M2 y comprobación de hoy | Fuente nueva con `activa: true` solo si el rastreo de prueba da ≥ 1 disco nuevo y 0 bloqueos | 2 | E1 |
| E9 | `uv pip compile` con sumas de comprobación y `ruff` en `Pruebas` (opcional) | Reproducibilidad | `Pruebas` falla si cambia una versión sin actualizar el bloqueo | 2 | — |
| E10 | **Prueba de `dlt` 1.33.0 en una sola fuente** (p. ej. `radar_deezer`, 78 % de las páginas, G8 de B): medir si su estado incremental evita releer y dónde guarda su estado | Idea de ingesta incremental estándar; sin medir | Misma salida que el lector actual y menos peticiones en la 2.ª pasada | 3 | A1 |
| E11 | **Prueba «cortar en cada punto»**: para cada fase, matar el proceso en 3 puntos y comprobar que la reanudación da el mismo resultado | E.4 «reanudable»: solo se probó TERM a mitad de fase | Prueba parametrizada sobre datos de ejemplo | 4 | A3 |
| E12 | **Medida de escala**: ejecutar `recoger`/`clasificar`/`web` con 5 × los discos (datos sintéticos) y registrar tiempo y memoria | E.4 «escalable»: sin medir | Tabla en el resumen de métricas; aviso si una fase crece más que lineal | 2 | A7 |
| E13 | Corregir D.1 («`util.similitud` usa rapidfuzz») — **hecho en esta sección** | `util.py:73` usa `difflib` | — | 0 | — |

### E.6 Lo que queda sin verificar

- Estrellas, issues y actividad de los repositorios de GitHub (API no disponible en la sesión): solo hay fechas de versión de PyPI.
- Compatibilidad real con Python 3.12 de las Actions (probado en 3.13); `requires_python` de todas las candidatas admite 3.12.
- Límites de Hugging Face, Last.fm (`pylast`), términos de Discogs/ListenBrainz, `robots.txt` de Pitchfork y Consequence, y límites actuales de Actions (A.1.6 sigue «sin verificar hoy»; la página de uso de GitHub solo confirma que es gratis en repositorios públicos).
- M1 usa como «verdad» al propio emparejador; falta una muestra de 100 pares revisados a mano (E3).
- M4: no hay reseñas en la muestra de 30 páginas; M5 compara dos medidas distintas (primer puesto frente a «alguno esperado»).
- Wikipedia (429) y Common Crawl (índice) no se midieron con carga: sin medir su caché condicional ni su acceso real.
- Tiempo y memoria del volcado `release-group` completo (~2 millones de registros, extrapolado) con `rapidfuzz`: M1 midió 3 millones de comparaciones en 0,38 s (≈ 8 millones/s); sin bloqueo, 22.000 consultas × 2 millones serían ≈ 90 min, por eso E3 exige **bloques** (primera palabra del artista o del título) y medir. Sin medir.

<!-- fin N9.81-E -->

---

## N9.81-F. Auditoría fuente por fuente (las ~81 fuentes de data/fuentes.yaml)

Cada subsección la escribe un solo autor. Por fuente: qué publica y cómo se lee (HTML, RSS, API, sitemap), parser exacto en `scraper/lectores.py`, robots y términos, cuántos items da por carga (medido en `lecturas/` y `estado_fuentes.json`), cuántos acaban en la web, solapes con otras fuentes, fragilidad (qué rompe el parser), cadencia real de publicación frente a cada cuánto se lee, qué se pierde, mejoras (feed/API mejor, sitemap, ETag) y riesgo legal. Cada cifra: «medido» (cómo) o «sin medir».

### F.1 Fuentes 1–27 del listado

Auditoría hecha el 12-dic-2026 sobre las 27 primeras entradas de `fuentes:` en `data/fuentes.yaml` (orden del fichero). **Cómo se midió** (todo repetible):
(a) *carga completa del 6-dic* = `data/cache/lecturas/<id>.json` (campos `items`, `paginas`, `leida`); (b) *incremental del 8-dic* = `data/estado_fuentes.json` (`paginas`, `items`); (c) *discos* = `data/discos.json` (13.013 discos: 12.728 publicados y 285 próximamente) cruzando por `fuentes[].id`; «únicos» = discos cuya lista de fuentes tiene solo esa fuente; (d) *en vivo* = una petición puntual el 12-dic con el User-Agent del proyecto (`identificacion.user_agent`), separadas ≥ 3 s, aplicando los patrones reales de `scraper/lectores.py`; (e) `robots.txt` leído una vez por web. Ninguna petición a Bandcamp ni a MusicBrainz. PopMatters devolvió 406 al pedir `robots.txt` (ver ficha 6): se paró ahí y no se probó nada más en ese sitio. «Sin medir» = no se pudo medir sin lanzar una carga o sin saltarse un límite.

**Hallazgos graves de este tramo** (detalle en cada ficha y tarea):
1. **Louder (25) lee 400 páginas por carga y 391 son la misma página repetida.** Medido: `/reviews/page/9` es la última (sin «next»); de la 10 en adelante la web devuelve la página 1 (1,38 MB cada una). Los 4.000 items de la lectura son **90 menciones distintas** (392 copias de cada una). Coste: ≈ 391 peticiones inútiles ≈ 540 MB por carga y por incremental, y la fuente da 24 discos, 0 únicos. Además no tiene fecha (4.000 sin fecha), por eso el corte por antigüedad nunca actúa.
2. **Whiskey Riff (5) se queda a 400 páginas y solo llega al 15-mar-2026** (medido: la página 400 del feed acaba el 15-mar-2026 y la 401 existe): faltan 14,5 meses de la ventana (desde 1-ene-2025). Su `robots.txt` pide `Crawl-delay: 10` y `scraper/http.py` no lo lee (medido con `grep`): se le pide cada 2 s.
3. **Heavy Harmonies (16) está «prohibida» desde el 7-dic pero conserva 96 discos (85 únicos).** Hoy su `robots.txt` (medido) tiene dos grupos `*` contradictorios (uno con `Allow: /` de Cloudflare, otro antiguo con `Disallow: /`); con el lector estándar de Python sale «permitido» hoy y la Action dijo «no permite» el 7-dic.
4. **PopMatters (6) está activada pero su servidor (ModSecurity) responde 406 incluso a `/robots.txt`**; el comentario del YAML dice «robots.txt permite el feed». No aparece en `estado_fuentes.json` ni en `lecturas/` (nunca se ha leído en la Action). 406 no está en `bloqueo.estados`.
5. **Glide (14) sale «vacía» en la Action (7-dic, 0 items, 0 discos en toda la historia) pero hoy en local sus patrones casan 42 titulares** en la primera página. Causa sin explicar: hace falta guardar qué recibió la Action.
6. **Holler (4) está parada desde el 11-nov-2025** (medido: la página solo enlaza 3 «First Listen»: uno del 28-oct y dos del 11-nov-2025): lo único que da son 12 discos de otoño de 2025.
7. **Twangville (8): 41 de 284 items (14 %) son falsos** («a Premiere from X» como título); 0 llegan a `discos.json` (medido), pero gastan emparejado con MusicBrainz.

#### Fichas

**1. `scm_radar` — Saving Country Music, Release Radar** (listado, `texto`, `fecha_es: lanzamiento`)
- *Qué publica y cadencia:* tres artículos fijos de «discos más esperados» (2026 entero, 2.ª mitad, tramo final), cada uno editado en el sitio durante meses. Medido: `Last-Modified` de los dos últimos = 12-dic-2026 17:55 (se editan casi a diario); fechas de salida de 14-sep-2025 a 18-dic-2026 en la lectura (100 fechas distintas).
- *Cómo se lee:* HTML; `lectores.leer_texto` → `html_a_texto` con `selector: article`, marcas `em,i→«»` y `strong,b→**`; recorta entre «OTHER ANTICIPATED/CONFIRMED RELEASES» y «THE RUMOR MILL» (`recortar`); fecha por `cabecera_fecha` (`**Month d**`), año de la fecha de publicación de la página (`anio_desde_publicacion` → `fecha_de_pagina`); un patrón `artista – «título» (EP)? (fecha|género)`. Direcciones escritas a mano por año/semestre (`anio_escrito`).
- *Robots/términos:* `robots.txt` solo veta `/wp-admin/`; ofrece `sitemap.xml` y `sitemap.rss`. Términos: sin medir (no se hallaron por las rutas estándar).
- *Items y discos:* completa 716 items (3 páginas; en vivo 235+282+202 = 719); incremental 716 (3 páginas). 476 discos en `discos.json`, 144 únicos, 28 próximamente, 201 con fecha tomada de esta fuente. Duplicados dentro de la lectura: 134 de 716 (18,7 %, medido por artista+título).
- *Solapes:* con `radar_deezer` 224 discos, `radar_musicbrainz` 204, `americanauk` 113 (medido).
- *Fragilidad:* (i) si cambian los marcadores «OTHER ANTICIPATED…»/«THE RUMOR MILL», `recortar` no corta nada y el patrón se aplica a todo el artículo sin aviso (hoy los tres marcadores están: comprobado en vivo); (ii) solo existen las 3 URL de 2026: en enero hay que añadir las de 2027 a mano o la fuente deja de dar próximos; (iii) depende de `<article>`, `<strong>` y `<em>`; (iv) el patrón exige `–` o `-` y `«título»` en cursiva.
- *Relectura frente a publicación:* se relee cada semana (incremental fuerza las 3 páginas porque no tiene paginación por fecha); la página cambia a diario pero lo que cambia por semana son pocas líneas. Cabe `If-Modified-Since` (la página manda `Last-Modified`).
- *Qué se pierde:* líneas del artículo anteriores a «OTHER ANTICIPATED» (los destacados de cabecera) quedan fuera por diseño; no se lee el género salvo el paréntesis `(género)`; sin sello.
- *Mejoras:* F1-25, F1-27, F1-28, F1-29.

**2. `scm_resenas` — Saving Country Music, reseñas** (resena, `rss`)
- *Cadencia:* feed único del sitio con 38 entradas por página (medido; mezcla noticias, reseñas y «Random Notes»); reseñas de disco: 0,5 por semana en 2026 (medido: 25 en 365 días en la lectura, 6 en los últimos 90).
- *Lectura:* `lectores.leer_rss` sobre `https://savingcountrymusic.com/feed/?paged={n}` (n 2…400; para al llegar a lo anterior a `desde`); `filtro: ^Album Review`; patrón `^Album Review – (artista) – “título”`; abre la página de cada reseña (`detalle.max: 80`, `selector: article`, campo `nota` por `\d{1,2}(\.\d)?/10`).
- *Robots:* igual que la 1. WordPress REST abierto (medido: `/wp-json/wp/v2/posts` responde 200 y 10.161 entradas totales); hay también `…/category/reviews/feed/` (38 entradas, de 25-sep a 11-dic-2026).
- *Items y discos:* completa 35 páginas → 47 items (3,5 % de las 1.330 entradas leídas; cálculo 35×38); incremental 2 páginas → 4. 40 discos, 9 únicos, 0 próximos. `nota` en 44 de 47 items (medido).
- *Solapes:* `radar_deezer` 22, `radar_musicbrainz` 17, `wikipedia` 9.
- *Fragilidad:* el titular debe empezar por «Album Review –»; si el medio cambia a «Review:» el filtro descarta todo sin error (la fuente saldría «vacía»). La nota depende de «X/10» en el cuerpo.
- *Relectura:* 35 páginas por carga completa para 47 reseñas; la categoría `reviews` (feed) cubre el mismo periodo en menos páginas (F1-22) y la REST con `after=` y `per_page=100` en ≈ 14 peticiones (cálculo 1.330 entradas ÷ 100; F1-11).
- *Se pierde:* reseñas anteriores a 15-nov-2024 (no hace falta); nada dentro de la ventana según la lectura (llega a 2024-11-15).
- *Mejoras:* F1-10, F1-11, F1-22, F1-25.

**3. `scm_noticias` — Saving Country Music, noticias** (noticia, `rss`)
- *Lectura:* mismo feed que la 2 (la caché HTTP de 20 h evita pedirlo dos veces); `excluir: ^Album Review`; `patrones_noticias` («X announces new album “Y”»…). 25 páginas (`hasta: 25`).
- *Items y discos:* completa 25 páginas → 26 items; incremental 2 páginas → 1. 26 discos, 4 únicos, 1 próximamente. Fecha de publicación de 27-jul-2025 a 20-nov-2026; 0,4 por semana.
- *Solapes:* `radar_deezer` 20, `radar_musicbrainz` 12, `scm_radar` 11.
- *Fragilidad:* depende de que el titular lleve verbo de la lista `VERBO` y comillas curvas/rectas; un anuncio titulado «…new LP out Feb. 5» sin comillas no entra.
- *Se pierde:* anuncios sin título entre comillas; tope de 25 páginas (≈ 950 entradas, cálculo 25×38): la fecha más antigua con item es 27-jul-2025 y la ventana pide desde 1-ene-2025; hasta dónde llega la página 25 está sin medir.
- *Mejoras:* F1-12, F1-22, F1-25.

**4. `holler` — Holler, First Listen** (resena, `texto`, `fecha_es: publicacion`)
- *Qué publica:* una columna semanal «First Listen» (los discos de la semana). **Parada**: medido en vivo que la portada solo enlaza 3 artículos (28-oct y dos del 11-nov-2025); lo más reciente es del 11-nov-2025.
- *Lectura:* `leer_texto` sobre `/` y `/reviews/album-review` con `texto.enlaces: true`; el patrón solo recoge los enlaces `first-listen…`; luego `detalle` (max 20) abre cada uno con `selector: "h2, h3"` y el patrón `^artista - título$` saca varios discos por artículo.
- *Robots/términos:* `Allow: /`, veta `/search*`; ofrece `sitemap_index.xml` y `feed/rss.xml` (medido: 200, 20 entradas de noticias, no de First Listen). Términos en `/terms` (200; sin menciones a robots/scraping en la muestra).
- *Items y discos:* completa 2 páginas → 12 items; incremental 12. 12 discos, 1 único, 0 próximos. Todas las fechas son de 2025.
- *Fragilidad:* depende de los `h2/h3` del artículo y del texto «artista - título» con guion; títulos en minúscula («ace», medido) no se normalizan.
- *Relectura/pérdida:* se relee cada semana una página que no cambia desde hace 13 meses.
- *Mejoras:* F1-35, F1-36.

**5. `whiskeyriff` — Whiskey Riff** (noticia, `rss`)
- *Cadencia:* feed de 10 entradas por página (medido), de ≈ 15 al día (cálculo: 400 páginas llegan de 12-dic-2026 a 15-mar-2026, 272 días → 4.000/272 ≈ 14,7); solo 1,3 % son anuncios de disco con título entre comillas (52/4.000).
- *Lectura:* `leer_rss` sobre `https://www.whiskeyriff.com/feed/?paged={n}` hasta 400; `patrones_noticias`.
- *Robots:* `User-agent: *` con **`Crawl-delay: 10`** (medido) y vetos nominales a `anthropic-ai`, `Claude-Web`, `GPTBot`, `CCbot`, etc. (nuestro UA no es ninguno de ellos). `scraper/http.py` no lee `crawl-delay` (grep sin resultados): se pide cada 2 s. Ofrece `news-sitemap.xml`. WP REST abierto (medido: 200, 31.582 entradas).
- *Items y discos:* completa 400 páginas → 52 items; incremental 30 páginas → 0 items (estado «vacia»). 45 discos, 12 únicos, 2 próximos. Fechas: 11-mar-2026 a 16-nov-2026; 0,4/semana.
- *Fragilidad:* el estado «vacía» del incremental es legítimo (21 días sin anuncio con comillas), pero la web de estado lo muestra como fallo. Si el titular cambia de «X Announces New Album, “Y”» a otra forma, pasa lo mismo.
- *Se pierde:* **todo lo anterior al 15-mar-2026** (tope de 400 páginas: la ventana empieza 1-ene-2025); 400 peticiones × 2 s ≥ 13 min por carga completa; a 10 s serían 67 min.
- *Mejoras:* F1-06, F1-09, F1-10, F1-37, F1-45.

**6. `popmatters` — PopMatters, reseñas** (resena, `rss`, familia `todas`; activada el 11-dic)
- *Qué publica:* reseñas de todos los géneros; según el comentario del YAML ≈ 80 «Music Reviews» en 2 meses (no verificado ahora).
- *Lectura prevista:* `leer_rss` sobre `/feed?paged={n}` (n hasta 40) con `categorias_requeridas: ["Music Reviews"]`, `excluir` de listas/EP/festivales y `patrones: ^(?P<mencion>.+)$` (todo el titular como mención).
- *Robots:* **medido: `GET /robots.txt` devuelve 406 «Not Acceptable … blocked by Mod Security»**, tanto con el UA del proyecto como con el UA completo de `config.yaml`. Es una señal de bloqueo. Por la regla del usuario se paró ahí: no se probó el feed ni otro UA.
- *Items y discos:* sin lectura en `data/cache/lecturas/` ni en `estado_fuentes.json` (activada después de la última carga); 0 discos.
- *Fragilidad:* en `http._permitido` un `robots.txt` que no da 200 (o que parece HTML) se trata como «sin robots = permitido»; 406 no está en `bloqueo.estados` [401, 403, 429], así que el 406 saldría como error genérico en lugar de «bloqueada» y la nota del YAML («robots.txt permite el feed») es falsa hoy.
- *Mejoras:* F1-07.

**7. `americanauk` — Americana UK** (resena, `rss`, `portada_rss: cuadrada`)
- *Cadencia:* 9,6 reseñas por semana (medido: 500 en 365 días), 11,7 en los últimos 90 días; feed de la categoría `album-reviews` (10 por página; en vivo 10 entradas del 8 al 11-dic, 8 casan).
- *Lectura:* `leer_rss` con `…/category/reviews/album-reviews/feed?paged={n}`; patrón `^artista “título”$`; `detalle.max: 400` abre cada reseña para la `nota`; `portada_rss: cuadrada` coge la primera imagen cuadrada del contenido.
- *Robots:* sin veto relevante (3 KB; bots de SEO). ETag débil y `Last-Modified` en el feed (medido). REST abierto (19.252 entradas).
- *Items y discos:* completa 104 páginas → 994 items; incremental 4 páginas → 39. **927 discos, 310 únicos** (segunda mayor aportación única de las 27, tras `americanahighways`), 0 próximos, 56 con fecha de esta fuente. Portada 925/994, nota 399/994 (medido).
- *Solapes:* `radar_deezer` 404, `radar_musicbrainz` 334, `americanahighways` 224.
- *Fragilidad:* el patrón exige comillas en el título; `detalle.max: 400` deja **sin nota 595 reseñas** (994 − 399; abre solo las 400 primeras del orden de lectura: las más recientes) y cada carga completa hace 400 peticiones más.
- *Relectura:* semanal y suficiente (9,6/semana, el incremental lee 4 páginas = 40 entradas, 21 días). Sin conditional GET.
- *Mejoras:* F1-13, F1-25, F1-44.

**8. `twangville` — Twangville** (resena, `rss`)
- *Cadencia:* 2,7 por semana (141 en 365 días, medido); feed de 10 por página; en vivo 10 entradas de 29-nov a 10-dic, 3 casan.
- *Lectura:* `leer_rss`, `excluir` `^(Monday Morning Video|Now & Then|Videos?|Playlist|Podcast)`, patrón `^(Readers’ Pick: )?artista – título$` (sin comillas).
- *Robots:* 5,8 KB, sin veto de nuestro UA; `Last-Modified` en el feed; sin ETag. REST abierto (5.070 entradas). Hay `…/category/reviews/feed/` (200, 10 entradas, 1-nov a 2-dic).
- *Items y discos:* completa 67 páginas → 284 items; incremental 3 → 9. 215 discos, 34 únicos, 0 próximos. **41 de 284 items (14 %) son falsos** (medido por palabras): «Mine to Love – a Premiere from Ever More Nest», «Prinz Grizzley Premiere – …»; ninguno llegó a `discos.json` (medido: 0 títulos con «premiere»).
- *Solapes:* `radar_deezer` 116, `americanahighways` 107, `radar_musicbrainz` 102.
- *Fragilidad:* el patrón sin comillas acepta cualquier «A – B» (estrenos, entrevistas, vídeos); `excluir` no incluye «Premiere». Cualquier sección nueva con guion se cuela.
- *Mejoras:* F1-14, F1-18, F1-19.

**9. `countryuniverse` — Country Universe** (apagada, `activa: false`; 0 discos en 5 meses el 22-nov)
- Robots (medido): solo veta `/wp-admin/`, `/wp-includes/` y bots de SEO. Sin lectura ni items. No se midió el feed hoy (apagada): sin medir. Mejora: F1-48.

**10. `cst` — Country Standard Time, CD releases** (listado, `texto`, `fecha_es: lanzamiento`)
- *Qué publica:* una sola página `cdreleases.asp` (IIS/ASP) con los próximos CD por fecha; se va vaciando a medida que pasan las fechas (en vivo 19 items, 13-oct-2026 a 12-mar-2027; la lectura del 6-dic tenía 25).
- *Lectura:* `leer_texto`, marcas `span.italic→«»`, `cabecera_fecha` = línea con «Month d, yyyy» (viene de un `<h2>`), patrón `artista – «título» (sello) – extra`.
- *Robots:* veta `/files/` pero **permite `/files/rss/`** (medido), donde hay `news.xml` y `cdreviews.xml` (200, 20 reseñas, 7-dic-2026). Sin `ETag` ni `Last-Modified` (`Cache-Control: private`).
- *Items y discos:* completa 1 página → 25; incremental 25. 17 discos, 4 únicos, 2 próximos, 4 con fecha de esta fuente.
- *Solapes:* `radar_deezer` 11, `wikipedia` 7, `radar_musicbrainz` 7.
- *Fragilidad:* depende de las clases CSS `bold`/`italic` (`span.italic`), de `<h2>` para la fecha y del guion `–` (`&ndash;`) entre artista y título.
- *Se pierde:* el sello y el texto promocional van a `sello`/`extra`; los discos sin fecha concreta («2027») no entran; las reseñas de `cdreviews.xml` no se leen.
- *Mejoras:* F1-41, F1-42, F1-43.

**11. `nodepression` — No Depression** (resena, `texto`, `fecha_es: publicacion`)
- *Cadencia:* 2,7 reseñas por semana (142 en 365 días). Su RSS solo trae 15 entradas (medido: 15, de 9-nov a 11-dic; `/rss/2/` da 404), por eso se lee la etiqueta HTML `…/tag/album-reviews/page/{n}/` (24 páginas).
- *Lectura:* `leer_texto` con `enlaces: true`; dos patrones sobre «⟦url⟧ ALBUM REVIEW: Artista’s “Título”…» y fecha `d Mon yyyy`; el segundo deja la cadena entera como `mencion`.
- *Robots:* veta rutas de Ghost (`/ghost/`, `/members/…`), no la etiqueta. ETag en la página.
- *Items y discos:* completa 24 páginas → 142 items, **130 son solo «mención»** (sin artista/título separados; solo 12 con ambos); 97 discos (68 % de los items), 3 únicos, 7 con fecha de esta fuente.
- *Solapes:* `radar_deezer` 74, `radar_musicbrainz` 68, `scm_radar` 54.
- *Fragilidad:* el primer patrón exige `Artista’s “Título”`; casi todo cae en el segundo (mención) y el emparejado depende de MusicBrainz (sin medir cuántas menciones no emparejan). La lista depende de los textos «ALBUM REVIEW:» y de la forma de fecha.
- *Mejoras:* F1-25, F1-36, F1-38.

**12. `bluegrasstoday` — Bluegrass Today** (apagada: 0 discos en 5 meses)
- Robots (medido): `Content-Signal: search=yes, ai-input=no, ai-train=no`, veta `ClaudeBot`, `GPTBot`, etc.; el UA del proyecto no es ninguno. Sin lectura. Mejora: F1-45, F1-48.

**13. `klof` — KLOF Mag (antes Folk Radio UK)** (resena, `rss`, `familia_sin_subgenero: country`)
- *Cadencia:* 4,8 por semana en la lectura (251 en 365 días); en vivo 14 entradas de 3 a 12-dic, 7 casan.
- *Lectura:* `leer_rss` sobre `https://klofmag.com/feed/?paged={n}`; `excluir` largo (interview, premiere, reissue, live at…); dos patrones: `artista – título` y el de noticias.
- *Robots:* 788 B, solo rutas internas y bots de SEO. `Last-Modified` en el feed. REST abierto (17.073 entradas). `…/category/albums/feed/` existe (200, 14 entradas, 24-nov a 11-dic).
- *Items y discos:* completa 120 páginas → 542 items; incremental 4 → 17. 440 discos, 127 únicos, 3 próximos, 11 con fecha de esta fuente; **sin portada 45**.
- *Solapes:* `radar_deezer` 256, `radar_musicbrainz` 210, `wikipedia` 93.
- *Fragilidad:* el primer patrón acepta cualquier «A – B» (medido: 15 de 542 items parecen directos/sesiones/singles: «new single ‘Cafe in the Valley…’», «Spontaneous Music Live»).
- *Relectura:* 120 páginas por carga; el feed de la categoría `albums` reduce las páginas leídas (F1-20) y la REST con `after` aún más (F1-15).
- *Mejoras:* F1-15, F1-20, F1-25.

**14. `glide` — Glide Magazine** (resena, `texto`, `fecha_es: publicacion`)
- *Lectura:* `leer_texto` sobre `/category/reviews/albumreviews/page/{n}/` (hasta 60) con `enlaces: true`; patrón `⟦url …-album-review/⟧mención (ALBUM REVIEW)\nfecha`.
- *Robots/términos:* 5,5 KB, sin veto de nuestro UA. Alojado en Netlify (ETag con sufijo `-ssl`). Sin feed útil (según el YAML el RSS solo trae 10 entradas; `…/category/reviews/albumreviews/feed/` da 404, medido).
- *Items y discos:* **la Action del 7-dic leyó 1 página y 0 items («vacía», detalle vacío); 0 discos en `discos.json`.** En vivo hoy (local, 12-dic) la página 1 da 42 items con fecha (15-oct a 4-dic-2026). Lo que recibió la Action no está guardado.
- *Fragilidad:* hipótesis sin medir: la Action recibió otra página (Netlify/Cloudflare sirve HTML distinto a algunas IP) o el formato cambió y volvió; `leer_texto` no deja diagnóstico como el de `detalle_vacia` de RSS.
- *Mejoras:* F1-08, F1-25, F1-37.

**15. `americanahighways` — Americana Highways** (resena, `rss`, `portada_rss: titulo`)
- *Cadencia:* 10,2 reseñas por semana (533 en 365 días); en vivo 12 entradas de 7 a 10-dic (5 casan; el resto vídeos, listas).
- *Lectura:* `leer_rss` sobre `/feed/?paged={n}` (hasta 400), `filtro ^REVIEW:`, patrón `^REVIEW: artista “título”$`.
- *Robots:* sin veto; sitemaps y `news-sitemap.xml`. `ETag` y `Last-Modified` (medido). REST abierto (9.729 entradas). `…/category/reviews/feed/` existe (200, 12 entradas, 29-nov a 10-dic).
- *Items y discos:* completa **191 páginas** → 1.059 items; incremental 7 → 35. **957 discos, 408 únicos (la primera aportación única de las 27)**, 57 con fecha de esta fuente; sin portada 76; portada del RSS 323/1.059.
- *Solapes:* `radar_deezer` 304, `radar_musicbrainz` 229, `americanauk` 224.
- *Fragilidad:* el patrón exige el prefijo `REVIEW:` y comillas; un titular con subtítulo largo («REVIEW: Coming Home Without Going Back: Adeem the Artist’s “Christians for Goliath”») funciona porque el artista es lazy; si el medio cambia el prefijo, vacía.
- *Se pierde:* 5 de 12 entradas casan; 191 páginas por carga completa (1.910 entradas) para 1.059 reseñas (55 %): la categoría `reviews` es casi todo reseña.
- *Mejoras:* F1-16, F1-21, F1-25.

**16. `heavyharmonies` — Heavy Harmonies, New Additions** (listado, `texto`, `fecha_es: alta`)
- *Lectura:* `cgi-bin/newcds.cgi`, `texto.desde: "Date Added"`, patrón `artista | ⟦…glamcd.cgi⟧título | fecha`; `detalle.max: 500` abre cada ficha (año, sello, nº de pistas).
- *Robots:* 8,6 KB. **Medido hoy**: primer bloque `User-agent: *` con `Allow: /` (Cloudflare managed); más abajo un bloque antiguo `User-agent: *` + `Oracle Ultra Search` con `Disallow: /`, y al final otro `User-agent: * Disallow:` vacío; `urllib.robotparser` (que usa el primer grupo `*`) da «permitido» hoy; la Action el 7-dic dio «robots.txt de heavyharmonies.com no permite /cgi-bin/newcds.cgi». El archivo cambia o es ambiguo; el criterio RFC 9309 (juntar los grupos y ganar la regla más específica) no está aplicado de forma explícita.
- *Items y discos:* completa y incremental: 0 páginas, 0 items («prohibida»). Pero **96 discos en `discos.json`, 85 únicos, todos detectados en 2026-11** (de una carga anterior); 4 con fecha de esta fuente; 30 sin portada.
- *Solapes:* `radar_musicbrainz` 8, `radar_deezer` 2, `radar_listenbrainz` 2 (el 88 % no está en otra fuente).
- *Fragilidad:* la lectura depende del CGI y de que `Date Added` exista; el permiso depende de un archivo que oscila.
- *Mejoras:* F1-04, F1-05, F1-46.

**17. `melodicrock` — MelodicRock.com** (resena, `rss`)
- *Lectura:* `leer_rss` sobre `rss.xml` (sin paginación); patrón `^artista - título (Album Review)$`.
- *Robots:* `/robots.txt` da 404 (sin restricciones). `ETag` y `Last-Modified`; `Cache-Control: max-age=86400`. Feed fijo de 10 entradas.
- *Cadencia:* en vivo 10 entradas de 9-abr a 9-dic-2026 (≈ 1 por mes); 6 casan.
- *Items y discos:* completa 1 página → 7 items (abr–jun); incremental 7. 7 discos, 1 único, 0 próximos.
- *Fragilidad:* el sufijo «(Album Review)» exacto; el feed solo guarda 10 entradas: si el sitio sube la frecuencia, se pierde lo que no cabe entre dos lecturas (hoy 8 meses de margen).
- *Se pierde:* sin medir si el sitio tiene archivo paginado o sitemap.
- *Mejoras:* F1-25, F1-40.

**18. `fireworks` — Fireworks Magazine, número actual** (resena, `texto`)
- *Lectura:* `/albumreviewsnew` (Wix, 1,1 MB por petición, medido), patrón de 4–5 líneas + «Read Review»; `detalle.max: 40` abre cada reseña para «Release Date».
- *Robots:* 200; permite todo salvo `*?lightbox=` (medido); sitemap de 2 KB (200).
- *Items y discos:* 9 items (completa e incremental), fechas 10-jul a 6-nov-2026. 8 discos, 1 único, 0 próximos. Cadencia de números de la revista: sin medir.
- *Fragilidad:* depende de que cada reseña tenga el bloque de líneas «artista\ntítulo\nextra\ngénero\nRead Review»; si Wix cambia a `<div>` con otro orden, vacía. Solo el número actual: al salir el siguiente, las reseñas anteriores se pierden si no se leyeron.
- *Mejoras:* F1-25, F1-39.

**19. `angelicwarlord` — Angelic Warlord, Release Dates** (listado, `texto`, `mixta`)
- *Lectura:* una página estática (`releasedates.html`, Apache, 76 KB); marcas `em,i→«»`; patrón `artista (- NEW)? | «título» (extra) | fecha`.
- *Robots:* `/robots.txt` 404 (sin restricciones). **`Last-Modified: 23-nov-2026`** (medido) → la página no ha cambiado en 19 días y se relee cada semana.
- *Items y discos:* 183 items (completa e incremental), fechas de 15-ene-2025 a 22-ene-2027 (103 distintas); 6 en el futuro. 23 discos, 10 únicos, 0 próximos, 9 con fecha de esta fuente; duplicados en la lectura 28 de 183 (15 %).
- *Fragilidad:* el patrón exige las barras `|` y `«título»` en cursiva; si el autor pasa a otra estructura, vacía.
- *Mejoras:* F1-25, F1-26.

**20. `getreadytorock` — Get Ready to ROCK!** (resena, `rss`, `portada_rss: titulo`)
- *Cadencia:* 5,7 reseñas por semana (294 en 365 días); en vivo 5 entradas de 8 a 10-dic, 2 casan.
- *Lectura:* `leer_rss` sobre `/blog/feed/?paged={n}`; `filtro ^album review`; patrón `album review : artista – título (extra)`; `nota` por `X/10` o `X/5` en el contenido.
- *Robots:* `Disallow:` vacío (todo permitido). `ETag` (con `-gzip`) y `Last-Modified`. **REST da 404** (medido) y la categoría `/blog/category/album-reviews/feed/` también.
- *Items y discos:* completa 178 páginas → 531 items; incremental 8 → 24. 407 discos, 108 únicos, 1 próximo, 32 con fecha de esta fuente. **Nota en 0 de 531 items** (el feed solo trae el extracto: `cont_completo` falso en vivo), aunque `nota:` está configurada; portada 237.
- *Solapes:* `radar_deezer` 206, `loudwire` 121 (medido).
- *Fragilidad:* el prefijo «Album review :» con espacio antes de los dos puntos; sufijo `(…)` opcional.
- *Se pierde:* la nota; solo 3 de cada 10 entradas del feed son reseñas de disco (531 items / 178 páginas × 10 ≈ 30 %).
- *Mejoras:* F1-23, F1-24, F1-25.

**21. `loudwire` — Loudwire, Hard Rock + Metal Release Calendar** (listado, `texto`, `mixta`, `familia_sin_subgenero: metal`)
- *Lectura:* un artículo por año (`…/{anio}-hard-rock-metal-album-release-calendar/`, de la ventana al año siguiente); marcas `em,i→«»`, `strong,b→**`; `cabecera_fecha` `**Month d, yyyy**`; patrón `artista - «título» extra (sello)`.
- *Robots:* veta `/rest/*`, `/search/`, etc.; no el calendario. **Términos (`/terms/`, medido): «(h) Any automated use of the system, such as using scripts, is prohibited»** (dentro de las reglas de uso de la cuenta de usuario; ambiguo para lectura de páginas públicas).
- *Items y discos:* completa 3 páginas → 2.094 items (2025: 1.065 en vivo; 2026; 2027 da 404 = «aún no publicado»); incremental 2.096. **1.602 discos, 202 únicos, 23 próximos, 195 con fecha de esta fuente**; sin portada 79. 102 fechas distintas (casi un viernes por semana). Fechas hasta 25-dic-2026.
- *Solapes:* `radar_deezer` 1.123, `radar_musicbrainz` 981, `wikipedia` 476.
- *Fragilidad:* el patrón de la dirección anual cambia con el año; si el nombre cambia («2027-hard-rock-metal-…») la fuente pierde ese año con un 404 sin aviso; depende de `strong` para la fecha y de `em` para el título. Sin `ETag`; `Cache-Control: max-age=300`.
- *Relectura:* cada semana se relee el calendario de 2025 (632 KB, 1.065 items), cerrado desde hace un año.
- *Mejoras:* F1-33, F1-34, F1-42.

**22. `sleazeroxx` — Sleaze Roxx** (apagada: robots)
- Medido: `User-agent: * Disallow: /` (solo Googlebot y otros nominales tienen permiso). Correcto mantenerla apagada. Mejora: F1-48.

**23. `metalplanet` — Metal Planet Music** (resena, `rss`, `mixta`)
- *Cadencia:* 2,3 por semana (118 en 365 días); en vivo 10 entradas de 8 a 12-dic, **0 casan** (el filtro `^(album|ep) review` es estricto; las 10 son noticias/conciertos).
- *Lectura:* `leer_rss` sobre `/feed/?paged={n}` (hasta 400), patrón `(Album|EP) Review : artista – título (extra)`, `nota` `X/10` (el feed trae el contenido completo).
- *Robots:* 121 B (solo `wp-admin`), `ETag`/`Last-Modified`, REST abierto (3.174 entradas).
- *Items y discos:* completa **228 páginas → 253 items (11 % de las ≈ 2.280 entradas leídas, cálculo)**; incremental 10 → 11. 197 discos, 16 únicos, 1 próximo, 10 con fecha propia. **Nota en 50 de 253 items** (20 %).
- *Solapes:* `radar_deezer` 144, `loudwire` 127, `wikipedia` 110.
- *Fragilidad:* depende del prefijo «Album Review:»; los demás (`Reviews`) no entran. El feed no ofrece categoría «Reviews» propia (categorías vistas: `News`, `Gigs`, `Up & Coming`).
- *Mejoras:* F1-17, F1-25.

**24. `rockandbluesmuse` — Rock & Blues Muse** (apagada: robots)
- Medido: `User-agent: * Disallow: /` (y `Crawl-delay: 10`; solo bots nominales permitidos). Correcto apagada. Mejora: F1-48.

**25. `louder` — Louder (Classic Rock / Prog), reseñas** (resena, `texto`, `fecha_es: publicacion`, `mixta`)
- *Lectura:* `/reviews/page/{n}` (n 2…400), `texto.marcas: {".article-name": «»}`, patrón `«(?P<mencion>[^»]{8,})»` (el titular es la mención, p. ej. «Trouble rope in Rick Rubin for cult favourite fourth album»; no hay artista/título).
- *Robots:* 1,5 KB sin veto de `/reviews/`; veta `*/comments/*`, `*sortBy=*`, etc. y bots de IA nominales. `feeds/articletype/reviews` (medido) existe pero **devuelve un RSS válido con 0 entradas**.
- ***Defecto medido:*** páginas 1–9 distintas (la 9 no tiene «next», llega al 27-jul-2026); **de la 10 a la 400 la web devuelve la página 1** (1.382.213 bytes idénticos, `rel=next` a la 2). 4.000 items = 90 menciones distintas × ≈ 44 copias (la más repetida, 392). Ninguno tiene fecha (4.000 sin fecha), así que `_todo_antiguo` no corta y `leer_texto` solo corta si la página no da items (siempre da).
- *Items y discos:* completa 400 páginas → 4.000 items; incremental 400 → 4.000 (el 80 % de las páginas de todo este tramo en un incremental: 400 de 498). **24 discos, 0 únicos**, 1 próximo, 5 con fecha de esta fuente (0,6 % de los 4.000).
- *Solapes:* `radar_deezer` 19, `wikipedia` 16, `loudwire` 12.
- *Fragilidad:* depende de la clase `.article-name`; mención sin artista ni título: el emparejado depende de MusicBrainz.
- *Se pierde:* lo anterior al 27-jul-2026 (no hay más páginas) y el 2025 entero.
- *Mejoras:* F1-01, F1-02, F1-03, F1-30.

**26. `pauseandplay` — Pause & Play, On the CD Front** (listado, `texto`, `mixta`)
- *Qué publica:* una página por semana (viernes) «New Releases (CDs + Vinyl)». Dirección `new-releases-{mes}-{d}-{año}`.
- *Lectura:* `leer_texto` con `paginacion.fechas` (`dia_semana: 4`, `semanas: 56`), `fecha_pagina` por «New Music Friday: Mon d, yyyy», `texto.desde/hasta` entre «New Releases (CDs + Vinyl)» y «Reissues (CDs + Vinyl)»; patrón `artista | “título” (extra) | sello`.
- *Robots:* veta `/feed/` (**no usar su RSS**), `/wp-admin/`, `/trackback/`; permite las páginas semanales; sitemap 906 B.
- *Items y discos:* completa 57 páginas → 1.281 items; incremental 4 → 101. 846 discos, 55 únicos, 0 próximos, 79 con fecha de esta fuente. **33 fechas distintas para 56 semanas pedidas** y la más antigua es 7-nov-2025: la ventana pide desde el 1-ene-2025 y se leen semanas desde 7-nov-2025; 23 semanas sin items (causa sin medir: 404 o patrón).
- *Solapes:* `radar_deezer` 649, `radar_musicbrainz` 559, `wikipedia` 394.
- *Fragilidad:* depende de los textos «New Releases (CDs + Vinyl)» y «Reissues (CDs + Vinyl)»; si se renombran, el recorte falla y se lee todo (incluye reediciones). Una semana nueva sin página (404) se salta sin error.
- *Mejoras:* F1-32, F1-42.

**27. `wikipedia` — Wikipedia, List of albums** (listado, `texto`, `mixta`)
- *Qué publica:* «List of {año} albums» (una página o dos mitades), editada por voluntarios continuamente (`Last-Modified: 12-dic-2026 15:39`).
- *Lectura:* `leer_texto`, `paginacion.anios` (3 plantillas × años de la ventana a +1: 9 URL, las que no existen dan 404 sin error), `texto.selector: .mw-parser-output`, `quitar: sup.reference, .reflist, .navbox, .mw-editsection`, `marcas i→«»`, `cabecera_fecha` «Month d |»; patrón de tabla `fecha | artista | «título» | género | sello`. La fecha sin año se toma de la URL (`anio_desde_url`).
- *Robots/términos:* 28 KB, permite `/wiki/`; el proyecto usa su UA con contacto (política de la API de Wikimedia). Pide 3,5 MB por página 2025 (medido, 3.489.698 bytes descomprimidos).
- *Items y discos:* completa 6 páginas → 1.793 items (cache 6-dic); incremental 8-dic 9 páginas → **3.564 items** (tras el arreglo del 7-dic que lee también 2025 y 2027). **2.399 discos (18 % del total), 169 únicos, 138 próximos (48 % de los 285 próximos), 161 con fecha de esta fuente**.
- *Solapes:* `radar_deezer` 1.813, `radar_musicbrainz` 1.531, `loudwire` 476.
- *Fragilidad:* depende del orden de columnas de la tabla (cualquier editor puede insertar una columna); los títulos entre `«»` vienen de `<i>`; un álbum sin cursiva no entra.
- *Relectura:* cada semana se descargan ≈ 15–20 MB de HTML para detectar cambios que suelen ser decenas de filas. La API de Wikimedia (`api.php`, ya en `apis_documentadas`) da la versión (`revid`/`touched`) por página sin descargar el contenido.
- *Mejoras:* F1-25, F1-31, F1-42.

#### Tabla resumen

| # | Fuente | Items (completa 6-dic / incr. 8-dic) | Discos en `discos.json` (únicos) | Riesgo | Acción principal |
|---|---|---|---|---|---|
| 1 | scm_radar | 716 / 716 | 476 (144) | medio: URL por año a mano, marcadores | F1-27, F1-28, F1-29 |
| 2 | scm_resenas | 47 / 4 | 40 (9) | bajo | F1-11, F1-22 |
| 3 | scm_noticias | 26 / 1 | 26 (4) | bajo | F1-12 |
| 4 | holler | 12 / 12 | 12 (1) | alto: parada desde nov-2025 | F1-35 |
| 5 | whiskeyriff | 52 / 0 | 45 (12) | alto: tope 400 págs, crawl-delay | F1-06, F1-09 |
| 6 | popmatters | sin lectura | 0 | alto: 406 (bloqueo) | F1-07 |
| 7 | americanauk | 994 / 39 | 927 (310) | bajo; 595 sin nota | F1-13, F1-44 |
| 8 | twangville | 284 / 9 | 215 (34) | medio: 14 % falsos | F1-14, F1-18, F1-19 |
| 9 | countryuniverse | apagada | 0 | n/a | F1-48 |
| 10 | cst | 25 / 25 | 17 (4) | medio: clases CSS | F1-41, F1-42 |
| 11 | nodepression | 142 / 12 | 97 (3) | medio: 130/142 solo mención | F1-38 |
| 12 | bluegrasstoday | apagada | 0 | n/a | F1-48 |
| 13 | klof | 542 / 17 | 440 (127) | bajo | F1-15, F1-20 |
| 14 | glide | 0 / 0 | 0 | alto: vacía en la Action | F1-08 |
| 15 | americanahighways | 1.059 / 35 | 957 (408) | bajo; 191 págs/carga | F1-16, F1-21 |
| 16 | heavyharmonies | 0 / 0 (prohibida) | 96 (85) | alto: robots ambiguo | F1-04, F1-05 |
| 17 | melodicrock | 7 / 7 | 7 (1) | bajo | F1-40 |
| 18 | fireworks | 9 / 9 | 8 (1) | medio: solo el número actual | F1-39 |
| 19 | angelicwarlord | 183 / 183 | 23 (10) | bajo | F1-26 |
| 20 | getreadytorock | 531 / 24 | 407 (108) | bajo; sin nota | F1-23, F1-24 |
| 21 | loudwire | 2.094 / 2.096 | 1.602 (202) | medio: cláusula de términos | F1-33, F1-34 |
| 22 | sleazeroxx | apagada (robots) | 0 | n/a | F1-48 |
| 23 | metalplanet | 253 / 11 | 197 (16) | bajo; 228 págs/carga | F1-17 |
| 24 | rockandbluesmuse | apagada (robots) | 0 | n/a | F1-48 |
| 25 | louder | 4.000 / 4.000 (90 únicas) | 24 (0) | muy alto: 391 de 400 págs repetidas | F1-01, F1-02, F1-03 |
| 26 | pauseandplay | 1.281 / 101 | 846 (55) | medio: 56 semanas no llegan a ene-2025 | F1-32 |
| 27 | wikipedia | 1.793 / 3.564 | 2.399 (169) | medio: tabla editable | F1-31 |

Páginas leídas: 1.848 en la carga completa del 6-dic y 498 en el incremental del 8-dic para estas 22 fuentes con lectura (medido sumando `paginas`); Louder aporta 400 y Whiskey Riff 400 de las 1.848.

#### Tareas propuestas

Esfuerzo en pasos (un paso = un cambio con pruebas). Identificadores `F1-nn` provisionales; ninguna está en `data/tareas.yaml` (la auditoría no la toca).

**Graves**
- **F1-01 Louder: cortar la paginación cuando la página se repite.** *Por qué:* 391 de 400 peticiones devuelven la página 1 (≈ 540 MB por carga y por incremental). *Cómo:* en `leer_texto`, si el conjunto de `mencion`/url de una página ya se vio entero, parar; o seguir `rel="next"` y fijar `hasta` (9). *Valida:* prueba con 3 páginas simuladas (la 3 repetida) y `estado_fuentes.json` con `paginas ≤ 12` para `louder`. *Esfuerzo:* 1 paso.
- **F1-02 Louder: leer la fecha de publicación de cada reseña.** *Por qué:* 4.000 items sin fecha impiden `desde` y `fecha_publicacion`. *Cómo:* `time[datetime]` junto a `.article-name` en el conversor de texto (o patrón con `datetime`). *Valida:* prueba con la muestra guardada: fechas ≥ 27-jul-2026 y 0 sin fecha. *Esfuerzo:* 1 paso (depende de F1-01).
- **F1-03 Louder: medir la utilidad tras F1-01/F1-02.** *Por qué:* 24 discos, 0 únicos, 90 reseñas distintas. *Cómo:* contar cuántas de las 90 menciones emparejan y cuántos discos sin otra fuente; decidir mantener o apagar. *Valida:* cifra guardada en la sección y comprobación `validar` de «fuente sin aporte único en 90 días». *Esfuerzo:* 1 paso.
- **F1-04 Heavy Harmonies: robots.txt ambiguo.** *Por qué:* grupos `*` contradictorios; Python da «permitido», la Action «no permite». *Cómo:* guardar en `estado_fuentes` el grupo y la regla que decidió y el hash del `robots.txt` recibido; aplicar RFC 9309 (unir grupos, gana la regla más específica; empate = `Allow`); mientras haya contradicción, no leer (decisión de prudencia). *Valida:* prueba con el archivo de muestra de hoy y con una versión sin `Allow`. *Esfuerzo:* 2 pasos.
- **F1-05 Heavy Harmonies: discos que solo vienen de una fuente prohibida.** *Por qué:* 96 discos (85 únicos) siguen en la web con origen vetado. *Cómo:* decidir (y documentar en `fuentes-y-generos.md`) si se retiran o se conservan hasta salir de la ventana; añadir comprobación en `validar`. *Valida:* `validar` falla si hay discos cuyo único origen está `prohibida`. *Esfuerzo:* 1 paso.
- **F1-06 `http.py`: respetar `Crawl-delay` del robots.txt.** *Por qué:* Whiskey Riff pide 10 s y se le pide cada 2 s. *Cómo:* `rp.crawl_delay(ua)` como suelo del intervalo por host (con tope en `config.yaml`). *Valida:* prueba con robots de muestra y con `peticiones.intervalos`. *Esfuerzo:* 1 paso.
- **F1-07 PopMatters: tratar 406 como bloqueo y corregir la nota del YAML.** *Por qué:* `/robots.txt` da 406 ModSecurity; `bloqueo.estados` no lo incluye. *Cómo:* añadir 406 a `bloqueo.estados` y que `_permitido` marque bloqueo cuando `robots.txt` da 406/403; si la próxima carga sale bloqueada, apagar la fuente con el motivo (sin intentar otro UA ni salto). *Valida:* prueba de `es_bloqueo(406, …)` y estado «bloqueada» en la carga. *Esfuerzo:* 1 paso.
- **F1-08 Glide: guardar qué recibió la Action y averiguar por qué sale vacía.** *Por qué:* 0 items el 7-dic y 0 discos nunca; en local da 42. *Cómo:* añadir a `leer_texto` un diagnóstico como `detalle_vacia` (HTTP, bytes, nº de enlaces, primeros 200 caracteres); relanzar solo esta fuente con la Action y comparar. *Valida:* `estado_fuentes.detalle` de `glide` no vacío si hay 0 items. *Esfuerzo:* 2 pasos.
- **F1-09 Whiskey Riff: leer por REST con fecha y filtro.** *Por qué:* el feed llega solo a 15-mar-2026 (faltan 14,5 meses) con 400 peticiones. *Cómo:* `/wp-json/wp/v2/posts?after=2025-01-01T00:00:00&per_page=100&search=album&_fields=id,date,title,link` (con `Crawl-delay` 10); ver F1-10. *Valida:* items con fecha < 15-mar-2026 > 0 y peticiones ≤ 60 (cálculo: 14,7 entradas/día × 711 días de ventana ≈ 10.450 entradas ⇒ ≈ 105 peticiones sin `search`; con `search=album` bastantes menos, sin medir). *Esfuerzo:* 2 pasos (depende de F1-10 y F1-06).

**Lector REST de WordPress (7 sitios con REST abierto, medido)**
- **F1-10 Lector `wp_rest` genérico.** *Qué:* nuevo lector en `lectores.py` que pide `posts?after=<desde>&per_page=100&page=n&_fields=id,date,title,link,excerpt,categories` y cabeceras `X-WP-TotalPages`; mismos patrones y filtros que `rss`. *Por qué:* 10 entradas por página en RSS frente a 100 y `after` (medido en vivo: 264 B para 2 entradas). *Valida:* prueba con respuesta guardada y paridad con el lector RSS sobre 100 titulares. *Esfuerzo:* 3 pasos.
- **F1-11 `scm_resenas` por REST** (35 páginas → ≈ 14 peticiones, cálculo). 1 paso; valida que los 47 items siguen y las notas (`detalle`) no cambian.
- **F1-12 `scm_noticias` por REST** (25 → ≈ 10, cálculo). 1 paso.
- **F1-13 `americanauk` por REST** (104 → ≈ 11, cálculo 104×10÷100). 1 paso.
- **F1-14 `twangville` por REST** (67 → ≈ 7). 1 paso.
- **F1-15 `klof` por REST** (120 → ≈ 17, cálculo 120×14÷100). 1 paso.
- **F1-16 `americanahighways` por REST** (191 → ≈ 20). 1 paso.
- **F1-17 `metalplanet` por REST** (228 → ≈ 23; con `search=review` menos). 1 paso. Todas validan igual: ≥ el 95 % de los items previos y menos peticiones en `estado_fuentes`.

**Alternativa solo de YAML (feed de categoría, medido 200 en vivo)**
- **F1-18 `twangville`: `urls` → `/category/reviews/feed/`.** Quita vídeos y entrevistas. 1 paso; valida que items falsos bajen y los 215 discos no pierdan.
- **F1-19 `twangville`: añadir `Premiere` al `excluir`** (41 de 284 items falsos). 1 paso; valida 0 items con «Premiere» en título.
- **F1-20 `klof`: `urls` → `/category/albums/feed/`.** 1 paso.
- **F1-21 `americanahighways`: `urls` → `/category/reviews/feed/`.** 1 paso.
- **F1-22 `scm_resenas`: `urls` → `/category/reviews/feed/`** (38 entradas por página). 1 paso.
- **F1-23 `getreadytorock`: leer la nota abriendo la reseña** (0 de 531 hoy). `detalle` con `max` y `solo_si`; valida nota > 40 % de los items recientes. 1 paso.
- **F1-24 `getreadytorock`: probar un feed filtrado** (`/blog/?s=album+review&feed=rss2` o la etiqueta «ALBUM REVIEWS») porque REST y categoría dan 404. 1 paso exploratorio (puede acabar en «no hay»).

**Transversales de lectura**
- **F1-25 Peticiones condicionales en `http.py`.** Guardar `ETag`/`Last-Modified` y pedir `If-None-Match`/`If-Modified-Since`; 304 = usar la caché. Sirve a: `scm_radar`, `angelicwarlord`, `wikipedia`, `fireworks`, `glide`, `nodepression`, `melodicrock` y la página 1 de todos los feeds (medido que mandan una de las dos cabeceras). Valida: prueba con servidor simulado que da 304 y registro de «304» en `estado_fuentes`. 2 pasos.
- **F1-26 Angelic Warlord: saltar si no cambió** (`Last-Modified 23-nov`, 19 días sin cambios). Depende de F1-25; valida «0 bytes» en incrementales sin cambio. 1 paso.
- **F1-27 `scm_radar`: descubrir la URL del año siguiente.** Hoy las 3 URL son de 2026; en enero hará falta una nueva. *Cómo:* buscar por REST/sitemap «release radar … 2027» y añadirlas a `urls`. *Valida:* prueba con año simulado; aviso en `validar` si falta la URL del año en curso. 2 pasos.
- **F1-28 `scm_radar`: avisar si falta un marcador `desde`/`hasta`.** Hoy `recortar` lee todo sin avisar. *Valida:* prueba con página sin marcador: estado «aviso». 1 paso (aplicable a `pauseandplay`, `heavyharmonies`).
- **F1-29 `scm_radar`: quitar duplicados entre sus 3 páginas** (134 de 716, 18,7 %). 1 paso; valida items únicos = discos.
- **F1-30 `estado_fuentes`: guardar items únicos y duplicados.** Louder muestra 4.000 «items» siendo 90. 1 paso; valida `items_unicos ≤ items`.
- **F1-31 Wikipedia: saltar páginas sin cambios con `revid` de la API.** `api.php?action=query&prop=info&titles=…` (≤ 1 consulta con 9 títulos). Ahorro: ≈ 15–20 MB por semana. *Valida:* prueba con mismo `revid` = 0 descargas. 2 pasos.
- **F1-32 Pause & Play: semanas hasta el inicio de la ventana.** `semanas: 56` no llega a 1-ene-2025 (la más antigua es 7-nov-2025) y 23 semanas dan 0 items. *Cómo:* calcular `semanas` desde `desde`; medir cuántas semanas dan 404. *Valida:* fecha mínima ≤ ventana o motivo documentado. 2 pasos.
- **F1-33 Loudwire: no releer el calendario del año cerrado en el incremental.** 2025 (632 KB, 1.065 items) cerrado. *Valida:* incremental con 2 páginas y mismos discos. 1 paso.
- **F1-34 Loudwire: decidir sobre la cláusula de términos «(h) automated use … prohibited».** Registrar la decisión y, si se mantiene, la frecuencia (3 páginas/semana). 1 paso (documento).

**Salud de fuentes**
- **F1-35 Holler: tratar como obsoleta** (último First Listen 11-nov-2025). *Cómo:* mantener lectura mínima pero marcar «obsoleta» y excluirla de la lectura semanal si no hay novedades en 90 días. 1 paso.
- **F1-36 Comprobación `frescura_fuente` en `validar`:** fecha más reciente de cada fuente frente a su cadencia (holler: 13 meses; melodicrock: 0 en 90 días con 1/mes). *Valida:* falla con holler hoy. 2 pasos.
- **F1-37 `estado_fuentes`: distinguir «vacía» de «sin coincidencias».** Whiskey Riff incremental lee 30 páginas y marca «vacía». *Cómo:* nuevo estado `sin_novedades` si hay entradas leídas y ninguna casa. 1 paso.
- **F1-38 No Depression: medir y mejorar las 130 menciones sin artista/título.** Primero contar cuántas emparejan en MusicBrainz; luego abrir la reseña (`detalle`) o ajustar el patrón `Artista’s “Título”`. 2 pasos.
- **F1-39 Fireworks: leer números anteriores.** Medir si el sitio tiene archivo (sitemap de 2 KB) y leerlo. 2 pasos.
- **F1-40 MelodicRock: medir si hay archivo paginado.** El feed da 10 entradas fijas (8 meses). 1 paso.
- **F1-41 CST: añadir `files/rss/cdreviews.xml` como fuente de reseñas** (robots lo permite explícitamente; 20 reseñas, 7-dic). Fuente nueva `cst_resenas`; valida patrón «Artista: Título» con 20/20. 2 pasos.
- **F1-42 Muestras guardadas de HTML y prueba de patrón para las fuentes `texto`** (`scm_radar`, `cst`, `angelicwarlord`, `loudwire`, `pauseandplay`, `wikipedia`, `nodepression`, `holler`, `fireworks`, `glide`): una prueba por fuente con su patrón y número mínimo de items. Valida el parser frente a cambios de la web (hoy solo se ve en la carga). 3 pasos.
- **F1-43 Alerta por caída de items respecto a la carga anterior** (p. ej. −50 %); CST bajó de 25 a 19 por caducidad normal (umbral por fuente en el YAML). 1 paso.
- **F1-44 `americanauk`: abrir solo las reseñas sin nota** (595 de 994 sin nota; hoy se abren las 400 primeras). 1 paso; valida nota ≥ 70 %.

**Legal y apagadas**
- **F1-45 Documentar los vetos de IA en `robots.txt`** (Whiskey Riff nombra `anthropic-ai`/`Claude-Web`; Bluegrass Today `ClaudeBot`; Heavy Harmonies señal `ai-train=no`): nuestro UA es otro y el uso no es entrenamiento; registrar la decisión en `fuentes-y-generos.md`. 1 paso.
- **F1-46 Guardar los términos de uso de cada fuente.** Medido solo para Holler (`/terms`), Loudwire (`/terms/`) y Wikimedia; el resto (≈ 18 fuentes) sin medir. *Cómo:* `data/revision_terminos.csv` (fuente, URL, fecha, cláusula) y comprobación semanal de que la URL sigue. 2 pasos.
- **F1-47 `robots.txt` por fuente en `estado_fuentes`** (hash y fecha de lectura, grupo aplicado) para ver cambios entre cargas. 1 paso.
- **F1-48 Revisión trimestral de las apagadas** (9, 12, 22, 24): robots y feed con una petición cada una. *Valida:* la comprobación falla si una apagada por robots pasa a permitir. 1 paso.

<!-- fin F.1 -->

### F.2 Fuentes 28–54 del listado

Tramo: las posiciones 28 a 54 de la lista `fuentes:` de `data/fuentes.yaml` (27 fuentes, en el orden del fichero): 3 calendarios y 2 listas de críticas leídas como texto, 15 canales RSS de revistas, 3 radares por API, 3 tiendas de sellos, 1 RSS de sello y 1 fuente apagada. Medido el 12-dic-2026. Los datos de «cuántos discos acaban en la web» no cuentan cuántos discos hay que **lo merecen**, solo cuántos pasaron los filtros (`data/discos.json`: 13.013 discos).

**Cómo se ha medido (las cifras de abajo dicen cuál usan).**
- **M-cache**: `data/cache/lecturas/<id>.json` (lo último que guardó la carga; fechas de lectura 6, 7 y 8-dic). Es acumulado: conserva lo leído dentro de la ventana 2025-01-01 → 2027-06-08.
- **M-estado**: `data/estado_fuentes.json` (8-dic). Su «items» es lo que dio la **última lectura**, que casi siempre es incremental (solo los últimos 21 días, `dias_relectura_incremental`), por eso es mucho menor que M-cache.
- **M-discos**: cruce por `fuentes[].id` en `data/discos.json`, `data/candidatos.json` (17.908) y `data/descartados.json` (10.242, con motivo). «Único» = disco cuya única fuente es esa.
- **M-vivo**: el 12-dic ejecuté el lector real (`scraper/lectores.py`) sobre la primera página de cada fuente (con un navegador simulado, ≥ 3 s entre peticiones a cada web; en Bandcamp, 5 s). Para las que usan `{{ART}}`/`{{T}}`/`{{VERBO}}` cargué antes las macros (sin ellas el resultado salía falso; lo detecté y repetí).
- **M-robots**: `GET /robots.txt` de cada web el 12-dic, analizado con `urllib.robotparser` y el user-agent de `data/config.yaml`. **Términos de uso: no leídos en ninguna fuente de este tramo** (solo robots.txt); se anota en la tarea F2-21.

**Comunes a todas las fuentes de este tramo (no se repite en cada ficha).**
- Lectura: `scraper/http.py` `Navegador.get()`: una petición cada 2 s por web (`peticiones.intervalo_por_defecto`), 1,1 s MusicBrainz, 1,0 s `api.listenbrainz.org`, 0,25 s `api.deezer.com`, 4 s todo `bandcamp.com` (incluye `daily.bandcamp.com`). Caché en disco de 20 h (`cache_horas`). Reintentos: 2 de red, 2 tras 429, 5 tras 503 de MusicBrainz. Captcha o bloqueo (`es_bloqueo`) → el host se marca bloqueado y se deja. **No hay `ETag`, `If-None-Match` ni `If-Modified-Since`** (comprobado en `http.py`: solo guarda `url/estado/fecha/texto`) y **no se lee `Crawl-delay`** de robots.txt (`grep crawl` en `scraper/` no da nada).
- Cadencia de lectura: `semanal.yml` corre los sábados 05:23 UTC y cada día 04:47 UTC solo para reanudar lo que quedó a medias. Es decir, **cada fuente se lee una vez por semana**; con ventana incremental de 21 días, cada entrada de un RSS se relee unas 3 veces antes de salir de la ventana.
- Lector RSS `leer_rss` (`lectores.py` líneas 294-368): pide la URL y luego `?paged=N` hasta `paginacion.hasta`; en cada `<item>/<entry>` aplica `filtro` y `excluir` sobre el título, `categorias_requeridas` (no lo usa ninguna de estas), y la lista `patrones` (regex sobre el título, macros `{{ART}} {{T}} {{VERBO}}`); el primer patrón que acierta crea el `Item`. Para en cuanto una página entera es anterior a `desde` (`_todo_antiguo`). Lector de texto `leer_texto` (241-287): `html_a_texto` + regex multilínea (`patrones`) y `cabecera_fecha`.
- Después de leer, `data/candidatos.json` → clasificación → `discos.json`. Motivo de descarte dominante en casi todas las revistas generalistas: «clasificación: fuente mixta y ningún subgénero» (el disco existe pero no cae en la taxonomía cerrada); es el filtro de género, no un fallo del lector.

#### Calendarios y críticas leídas como texto

**28. `pitchfork_proximos` — Pitchfork, guía de próximos discos** (`https://pitchfork.com/news/new-album-releases/`).
- Publica: un artículo único que se actualiza a mano con los discos de las próximas semanas, agrupados por día. Cadencia de edición: sin medir.
- Lectura: `leer_texto`, `lector: texto`, marcas `em,i → «»` y `h2,h3,h4 → ##`; `cabecera_fecha` = `^##\s*(MES d[, aaaa])$`; patrón `^(artista):\s*«(titulo)»\s*(?:\[(sello)\])?`. `fecha_es: lanzamiento`.
- Robots (M-robots): `User-agent: *` con `Disallow: /*?` (consultas con `?` prohibidas; nuestra URL no lleva `?`), permite `*rss?`; publica 8 sitemaps y `https://pitchfork.com/feed/rss`. Sin crawl-delay.
- Items: M-cache 48 (M-vivo 43 hoy; 41 en M-estado), 1 petición por carga. 100 % con sello (48/48). M-discos: 45 candidatos, **33 discos, 2 únicos, 14 descartados** (12 por «fuente mixta y ningún subgénero»).
- Solapes: `radar_listenbrainz` 25, `radar_musicbrainz` 24, `wikipedia` 23 de los 33.
- Fragilidad: depende de que el título siga como `<h2>Fecha` y la línea como `Artista: <i>Título</i> [Sello]`; si Pitchfork cambia a otra maqueta o mete un `?` en la URL, 0 items y estado «vacia» (se vería). Hay un único patrón, sin alternativa. Sin medir con qué frecuencia cambia su formato.
- Relectura/publicación: 1 lectura/semana de una página que se edita; coste ínfimo. Qué se pierde: nada conocido; M-vivo incluye entradas que no son álbumes («PB Band Live 25 at Power Station», «Steloken/Circulation» como álbum de dos artistas) que la clasificación filtra después.
- Mejoras: ninguna de transporte (1 petición). Ver F2-22 (contador de aciertos).

**29. `lineofbestfit` — The Line of Best Fit, calendario de lanzamientos** (`/album-release-schedule`).
- Publica: calendario por días, ~70 discos (futuros hasta abril de 2027). Cadencia: sin medir.
- Lectura: `leer_texto`; `cabecera_fecha` = `^##\s*d MES aaaa`; patrón `^(artista) – «(titulo)» (?:EP)?$`. 1 petición.
- Robots: `User-agent: *` solo prohíbe `/cpresources/ /vendor/ /.env /cache/`; sitemap `sitemaps-2-sitemap.xml`. Sin crawl-delay. Su RSS `/feed` existe pero solo trae noticias (10 `<item>`, M-vivo), no el calendario.
- Items: M-cache 71 (M-vivo 80; M-estado 71). Sello 0/71. M-discos: 62 candidatos, **39 discos, 2 únicos, 32 descartados** (21 mixta sin subgénero, 5 «EP (según la fuente)», 2 «SINGLE según Deezer»).
- Solapes: `radar_musicbrainz` 32, `wikipedia` 26, `radar_listenbrainz` 25.
- Fragilidad: el patrón exige exactamente « – « » »; M-vivo muestra «Robbie Bennett [The War on Drugs]» como artista (el corchete es el grupo de procedencia y ensucia el nombre → peor emparejado con MusicBrainz). Cambios de maqueta del `<h2>` rompen todo.
- Qué se pierde: los EP (se marcan con `EP` y se descartan, correcto) y el nombre limpio de artista.
- Mejoras: F2-23 (limpiar `[...]` del artista).

**30. `anydecentmusic` — Any Decent Music, agregador de crítica** (`http://www.anydecentmusic.com/`, `/chart/JustOut.aspx`, `/chart/Unlisted.aspx`; solo `http`, por `https` no responde: curl devuelve código 000).
- Publica: tabla de notas de críticos por disco (`(8/10 - musicOMH)`). Cadencia: sin medir.
- Lectura: `leer_texto` con `texto.enlaces: true`; patrón `^⟦url …/review/\d+/…⟧artista⟦…⟧titulo\n…extra`; `resenas_en_texto` extrae `(nota/10 - medio)` → `resenas_extra`. 3 páginas.
- Robots: solo prohíbe `/aspnet_client/ /bin/ /config/ /data/ /umbraco*/ /usercontrols/ /xslt/`. Sin crawl-delay.
- Items: M-cache 48 items de **16 reseñas distintas** (cada una sale 3 veces: una por página; 32 duplicados), M-vivo 16 en la portada. **Fecha: 0/48** (la página no la trae en la lista). M-discos: 15 candidatos, **15 discos, 0 únicos** (todos los que tiene están en otras fuentes: `pauseandplay` 14, `wikipedia` 14, `yearendlists` 13), 1 descartado por «sin fecha conocida».
- Fragilidad: depende del orden de enlaces `⟦…⟧` dentro de cada bloque (`html_a_texto` con `enlaces`); ASP.NET antiguo, estable pero un cambio de maqueta deja 0. 
- Qué se pierde: la fecha (el disco tarda en tenerla hasta que otra fuente la da); notas de varios medios ya están (`resenas_extra`).
- Relectura/publicación: 3 páginas por semana, con 16 discos distintos: demasiado ruido. Mejoras: F2-14 (fecha), F2-15 (duplicados por URL).

**31. `bandcampdaily` — Bandcamp Daily, Essential Releases** (`https://daily.bandcamp.com/essential-releases`).
- Publica: una edición «Essential Releases» por semana (día sin verificar) con ≈ 6 discos con texto de crítico (179 items / 30 ediciones, calculado). Cadencia medida (M-cache): 10-25 items por mes.
- Lectura: `leer_texto` sobre el índice (patrón de URL de edición) + `detalle` (`_seguir_detalles`, **máx. 30 ediciones**, 1 petición cada una; patrón `^artista\n⟦url…/album/…⟧titulo`). Fecha = publicación de la edición.
- Robots: `User-agent: *` prohíbe `/tools /checkout /api/ /search`…; no prohíbe `/essential-releases`. Sitemap `https://daily.bandcamp.com/sitemap.xml`. Bandcamp: ≤ 1 petición/4 s ya aplicado (host `bandcamp.com`).
- Items: M-cache 179 (M-estado 179), 1 página de índice + hasta 30 de detalle = 31 peticiones × 4 s ≈ 2 min. Fechas entre 2026-03-13 y 2026-11-20. M-discos: 132 candidatos, **91 discos (91 con reseña), 5 únicos, 88 descartados** (39 mixta sin subgénero, 9 «EP según MusicBrainz», 5 «otro género»).
- Solapes: `radar_musicbrainz` 72, `radar_deezer` 68, `yearendlists` 32.
- Fragilidad: M-vivo con el lector sin `detalle` da 0 (el patrón del índice solo extrae URLs): depende de que el detalle de cada edición conserve `artista\n⟦enlace de álbum⟧título`. Un cambio en la maqueta de la edición deja 0 items y estado «vacia».
- Qué se pierde: **la ventana empieza el 2025-01-01 pero los items empiezan el 2026-03-13** (el tope `max: 30` ediciones solo llega a marzo de 2026): ≈ 14 meses de ediciones pasadas no leídas (extrapolado de 16-25 items/mes: ~250-300 items; sin medir cuántos serían de nuestros géneros). 
- Mejoras: F2-24 (usar el sitemap para llegar al inicio de la ventana).

**32. `stereogum_aotw` — Stereogum, Album of the Week** (RSS de la categoría, `https://www.stereogum.com/category/reviews/album-of-the-week/feed/`).
- Publica: 1 disco por semana (M-cache: 4-5 por mes). Cadencia coherente con la carga semanal.
- Lectura: `leer_rss`; `filtro` `^Album Of The Week`, patrón `^Album Of The Week:\s*(?P<mencion>.+)$` → solo **mención** («Roc Marciano Mount Marci II»: artista y título sin separador), que se resuelve después buscando en MusicBrainz.
- Robots: `www.stereogum.com/robots.txt` responde 301 a `stereogum.com`; el robots final es `User-agent: *` / `Disallow:` vacío (todo permitido). `https://www.stereogum.com/feed/` (la raíz) responde 308 al dominio sin www; si el feed de categoría que usamos también redirige: sin medir (`requests` lo sigue sin avisar).
- Items: M-cache 40 (40/40 menciones; fechas 2026-03-03 → 2026-12-01), M-estado 40. M-discos: 32 candidatos, **32 discos, 0 únicos, 0 descartados**; los 8 restantes no llegan a candidato (causa sin medir).
- Solapes: `radar_deezer` 25, `yearendlists` 24, `wikipedia` 21.
- Fragilidad: depende de que el título siga empezando por «Album Of The Week:»; no hay separador artista/título (el emparejado lo adivina). 
- Mejoras: F2-19 (URL canónica, si se confirma la redirección; investigar por qué 8 de 40 no llegan a candidato).

#### Revistas (RSS y HTML)

**33. `bluesblast` — Blues Blast Magazine** (`/feed/`, `?paged=2..40`).
- Publica: ~20 reseñas por mes (M-cache: 21, 23, 19, 22, 22, 8 de junio a noviembre; diciembre 4 en 12 días), con título fijo «Artista – Título | Album Review».
- Lectura: `leer_rss`; `filtro` `\|\s*Album Review`; patrón `^(artista) [–-] (titulo)\s*\|\s*Album Review$`; `portada_rss: cuadrada`; `familia_sin_subgenero: blues`.
- Robots: solo `Disallow: /wp-admin/` (+ uploads wpforms). Sin crawl-delay. API de WordPress abierta: `/wp-json/wp/v2/posts` responde 200 con JSON (M-vivo).
- Items: M-cache 294, **40 páginas** (el tope), de **2025-08-30** a 2026-12-05; M-estado 15 (2 páginas, incremental). M-discos: 293 candidatos, **284 discos (284 reseñas), 145 únicos**, 14 descartados (3 «EP según Deezer», 2 «no es nuevo», 2 «recopilatorio»).
- Solapes: `americanahighways` 83, `radar_deezer` 67, `bluesrockreview` 42.
- Fragilidad: patrón rígido (si el título deja de acabar en «| Album Review» se pierde todo, y el `filtro` lo esconde sin dejar rastro: ni cuenta como «sin_patron»). M-vivo: 8 items de 10 entradas.
- **Qué se pierde**: la ventana empieza el 2025-01-01 y el primer item es del 2025-08-30: `hasta: 40` corta ≈ 8 meses (comprobado: `?paged=41` responde 200 con entradas del 19-25-ago-2025, es decir sigue habiendo). Extrapolado a ~20 reseñas/mes: ~160 reseñas de blues sin leer (sin medir exactamente). Es la fuente con más únicos relativos (145 de 284).
- Mejoras: F2-02 (subir tope y parar por fecha), F2-03 (REST con `after=` y `per_page=100`: 40 peticiones → ~4).

**34. `bluesrockreview` — Blues Rock Review** (`/feed`, `?paged=2..400`).
- Publica: ~8-13 reseñas por mes (M-cache 7, 10, 8, 8, 10, 13; diciembre 0).
- Lectura: `leer_rss`; patrones `^(artista):\s*(titulo)\s+Review$`, `^(mencion)\s+Review$`, y uno de noticias `{{ART}} {{VERBO}} … album`.
- Robots: `User-agent: *` prohíbe `/wp-admin/` y `/xmlrpc.php`; sitemap `https://www.bluesrockreview.com/sitemap.xml`. Sin crawl-delay. REST de WordPress abierta (M-vivo, 200).
- Items: M-cache 204 (11 menciones sin separador), **112 páginas leídas de 400 permitidas** (llega a 2024-12-12, antes del inicio de ventana: bien). M-estado 11. M-discos: 189 candidatos, **181 discos, 39 únicos**, 9 descartados.
- Solapes: `radar_deezer` 110, `radar_musicbrainz` 65, `bluesblast` 42.
- Fragilidad: patrón de reseña estricto; el feed mezcla noticias, entrevistas, conciertos: **112 peticiones para 204 items** (≈ 1,8 items por página). M-vivo: 1 item de la primera página.
- Mejoras: F2-03 (REST con filtro de categoría reduce 112 peticiones a ~3), F2-04 (ETag).

**35. `dyingscene` — Dying Scene (punk)** (`/feed/`, `?paged=2..30`).
- Publica: muchos formatos («DS Show Review», «DS Premiere», «DS Book Club», «Cleaning Out The Inbox»…); reseñas de álbum **muy escasas**: en las 3 primeras páginas del feed (30 entradas, M-vivo, 12-dic) hay 2 títulos de reseña de álbum (≈ 6 semanas de feed) y solo uno con el formato que reconocemos.
- Lectura: `leer_rss`; único patrón `^Dying Scene Album Review:\s*(artista)\s+[–-]\s+{{T}}`.
- Robots: el fichero solo nombra `facebookexternalhit`, `Twitterbot`, `Googlebot` con `Disallow:` vacío; para el resto no hay regla → permitido. Sin crawl-delay. REST abierta (200).
- Items: M-cache **2** (30 páginas leídas, 30 peticiones × 2 s para 2 items), M-estado 1. M-discos: 1 candidato, **1 disco, 0 únicos, 1 descartado** («SINGLE según MusicBrainz»). M-vivo primera página: 10 entradas, 0 reconocidas.
- Fragilidad: **ya cambió**: el medio pasó a «DS Album Review: The Brickbats Are Back To Let The Good Times Rot» (sin separador artista/título; título de la entrada = frase libre) y solo conserva el prefijo antiguo «Dying Scene Album Review: Pulley – “Rise of the Underdog”» de forma esporádica. El patrón actual solo acierta el segundo.
- Qué se pierde: las reseñas «DS Album Review» (2 en unas 6 semanas en las 3 páginas medidas). Existe un feed de categoría (`/category/reviews/feed/`, 200) que mezcla «Show Review» y «Book Club», o sea, no filtra.
- Mejoras: F2-07 (patrón «DS Album Review: <mención>»), F2-02, F2-22 (alarma de ratio).

**36. `punktastic` — Punktastic (punk, emo, hardcore)** (`/feed/`, `?paged=2..60`).
- Publica: ~6-14 reseñas/mes (M-cache 11, 6, 13, 14, 7, 9).
- Lectura: `leer_rss`; `excluir` `(?i)^live:|@|\b(interview|announce|tour|festival|premiere|video)\b`; patrón `^(artista)\s*[–-]\s*[‘'"“](titulo)[’'"”]\s*$`; `familia: punkgarage`.
- Robots: `User-agent: *` solo `/wp-admin/`; sitemap `wp-sitemap.xml`. Sin crawl-delay. La REST de WordPress responde `[]` (cerrada o sin posts públicos): no es una alternativa aquí (M-vivo).
- Items: M-cache 205, **43 páginas de 60 permitidas** (llega a 2024-11-25: bien), M-estado 13. M-discos: 170 candidatos, **143 discos, 3 únicos, 46 descartados** (19 «EP según MusicBrainz», 7 «EP según Deezer», 16 mixta sin subgénero).
- Solapes: `radar_deezer` 126, `radar_musicbrainz` 101, `distortedsound` 94.
- Fragilidad: el patrón no distingue álbum, EP y sencillo (los 26 EP descartados llegan hasta MusicBrainz/Deezer: gasto de consultas). Si cambian las comillas tipográficas por otro carácter, 0 items.
- Mejoras: F2-04 y F2-22. Los 26 EP y sencillos se descartan tarde (tras consultar MusicBrainz o Deezer); sin tarea propia porque el titular no distingue el tipo.

**37. `tlobf` — The Line of Best Fit, reseñas (indie)** (`/albums`, `?page=2..20`).
- Publica: reseñas de álbum; el índice no trae fecha y la cadencia queda sin medir.
- Lectura: `leer_texto`, `texto.selector: a[href*='/albums/']`, `enlaces: true`; patrón `⟦url …/albums/<slug>⟧(mencion 12-200 car.)` → **solo menciones** («Robbie Bennett trades precision for play on Circulation»): el titular, sin separar artista y título.
- Robots: igual que `lineofbestfit` (solo `/cpresources/ /vendor/ /.env /cache/`). Sin crawl-delay.
- Items: M-cache 774 (**537 URLs distintas: 237 duplicados**), **0 con fecha**, 774/774 menciones; M-estado 774 (siempre lee las 20 páginas: 20 peticiones). M-discos: 282 candidatos, **264 discos (264 reseñas), 0 únicos**, 15 descartados. Es decir, **sólo ~53 % de las 537 reseñas distintas (282/537) se convierte en candidato**; lo demás son menciones que el emparejado no resuelve (causa sin medir).
- Solapes: `radar_deezer` 217, `wikipedia` 210, `radar_musicbrainz` 147.
- Fragilidad: el titular es prosa libre; cualquier cambio de redacción lo rompe sin que el patrón falle. Sin fecha → el lector no sabe cuándo parar y siempre lee las 20 páginas.
- Mejoras: F2-16 (deduplicar por URL), F2-17 (leer cada página nueva para sacar artista/título/fecha exactos), F2-18 (parar al llegar a páginas ya vistas).

**38. `quietus` — The Quietus** (`/feed/`, `?paged=2..30`).
- Publica: 32 entradas por página del feed (M-vivo): reseñas de disco como «Tom Mudd – Cord Collisions» (categoría `Reviews`), «Album of the Week» («Fixer Uppers Music: Worst Man in America by Slayyyter»), noticias, listas, libros, conciertos.
- Lectura: `leer_rss`; `excluir` `reissue|anniversary|interview|festival|live album`; **solo patrones de noticia** («X announce/share … album, ‘Título’»). No lee ni las reseñas ni «Album of the Week».
- Robots: `User-agent: *`, `Content-Signal: search=yes, ai-train=no, use=reference`, `Allow: /`; bloquea por nombre a GPTBot, CCBot, ClaudeBot, anthropic-ai, etc. (nuestro user-agent es otro, pero la señal «ai-train=no» obliga a usar sus titulares solo como referencia, sin entrenar modelos: es lo que hacemos). Sin crawl-delay.
- Items: M-cache 62 (30 páginas × 32 = 960 entradas, **6,5 %**), de 2026-03-26 a 2026-12-02; M-estado 3. M-vivo página 1: 32 entradas, solo 1 reconocida («Divide And Dissolve Details New Classical Album, ‘For When I Forget To Breathe’»). M-discos: 53 candidatos, **45 discos, 3 únicos**, 11 descartados.
- Solapes: `wikipedia` 36, `radar_musicbrainz` 32, `radar_deezer` 28.
- Fragilidad: patrones de titular de noticia en inglés; la sección con más valor (13 de 32 entradas de la primera página son `Reviews`) no se lee.
- Qué se pierde: las reseñas (`category = Reviews`, formato «Artista – Título»; el feed trae la categoría) y el «Album of the Week»: ≈ 40 % de la primera página, medido en esa sola página. Además `hasta: 30` solo llega a **2026-03-18** (comprobado: `?paged=31` responde 200 con entradas de marzo 2026): ≈ 15 meses de la ventana sin leer.
- Mejoras: F2-05, F2-06, F2-02.

**39. `sideline` — Side-Line (dark electrónico, EBM, synth, goth)** (`/feed/`, `?paged=2..75`).
- Publica: 40-86 items por mes (M-cache 59, 66, 42, 50, 86, 80), de 953 items 570 son `Reviews` y 383 `News`.
- Lectura: `leer_rss`; `excluir` (reissue, single, EP, interview, tour…); primer patrón `^(artista) – (titulo) \((tipo … Album …) – (sello)\)$` (titular de reseña con sello), más 3 patrones de noticia. Clasificación: `familia: synthdark`.
- Robots: `User-agent: *` prohíbe `/wp-admin/ /?s= /search/`; sitemap `sitemap_index.xml`. Sin crawl-delay. REST abierta (200).
- Items: M-cache 953 (sello en 570), **75 páginas** (el tope, llega a 2024-12-06: bien), M-estado 68. M-vivo página 1: 10 items. M-discos: **708 candidatos, 380 discos, 55 únicos, 472 descartados** (310 «fuente mixta y ningún subgénero», 46 «no es nuevo: MusicBrainz lo fecha…», 20 «otro género»). Solo 380 de 708 candidatos (54 %) son discos; el recuento de descartados (472) incluye también lo que no llegó a candidato. Es la fuente con más descarte de las revistas.
- Solapes: `radar_musicbrainz` 266, `radar_deezer` 230, `regen` 63.
- Fragilidad: patrón principal sensible a «(Album – Sello)» exacto; cualquier cambio de plantilla de titular vuelve a los 3 patrones de noticia (menos fiables).
- Mejoras: F2-03 (REST con `after=` para la carga completa), F2-22.

**40. `regen` — ReGen Magazine, reseñas** (`/category/reviews/feed/`, `?paged=2..40`).
- Publica: en lotes. M-cache: `fecha_publicacion` es la misma para decenas de reseñas (2026-10-31: 48; 2026-08: 43; 2026-06: 27) y solo hay lotes en jun, ago y oct 2026 (antes salía todos los meses). **Sin lote nuevo desde el 31-oct (6 semanas)**; M-vivo: la primera entrada del feed sigue siendo la misma que M-cache (lanzamiento 2026-10-23).
- Lectura: `leer_rss`; patrón `^ReView:\s*(artista)\s+[–-]\s+(titulo)$`; `campos_contenido` saca género, sello y fecha de lanzamiento del cuerpo (`Category: … Label: … Release Date: aaaa-mm-dd`); `frase_quitar`, `portada_rss: titulo`.
- Robots: `User-agent: *` con `Allow: /`, `Content-Signal: ai-train=no`, **Crawl-delay: 1** (cumplido con 2 s); bloquea a bots de entrenamiento por nombre.
- Items: M-cache 397 (sello 373; género 396; fecha de lanzamiento tomada del cuerpo en 374), **40 páginas** (llega a 2024-11-04: bien), M-estado 10. M-discos: 282 candidatos, **263 discos (263 reseñas), 78 únicos, 123 descartados** (60 «EP (según la fuente)», 10 «otro género», 7 mixta sin subgénero).
- Solapes: `radar_deezer` 145, `radar_musicbrainz` 136, `sideline` 63.
- Fragilidad: el cuerpo debe mantener «Category: … Label: … Release Date:». Si el texto cambia, se pierden fecha, género y sello a la vez (el item se conserva con `pubDate`, que aquí es la fecha del lote y no la de la reseña).
- Qué se pierde: nada visible; la caída de reseñas (de enero a junio ≈ 20 por mes de lanzamiento, de julio a octubre 12, 15, 7 y 5; causa sin medir) y las 6 semanas sin lote no lanzan ninguna alerta.
- Mejoras: F2-30 (alarma de frescura).

**41. `angrymetalguy` — Angry Metal Guy, reseñas** (`/feed/`, `?paged=2..140`).
- Publica: 47-56 reseñas por mes (constante, medido en M-cache). Es la fuente con más discos de mi tramo.
- Lectura: `leer_rss`; `excluir` de secciones que no son reseña; patrón `^(artista)\s+[–-]\s+(titulo)\s+Review$`; `nota`: `Rating:\s*(\d(?:\.\d)?\s*/\s*5)` sobre el cuerpo; `portada_rss: cuadrada`.
- Robots: `User-agent: *` con `Allow: /`, `ai-train=no`, **Crawl-delay: 2** (cumplido con 2 s, sin margen); bloquea a ClaudeBot, GPTBot, etc. por nombre.
- Items: M-cache 1.177 (portada 1.125), **139 páginas de 140** (llega a 2024-12-10; **sin margen**: si publicara un 1 % más de entradas el tope cortaría antes de la ventana), M-estado 50. M-discos: 1.112 candidatos, **1.107 discos (1.107 reseñas), 90 únicos**, 50 descartados (13 idioma fra/nor…, 6 «no es nuevo»).
- Solapes: `radar_deezer` 830, `radar_musicbrainz` 794, `loudwire` 401.
- Fragilidad: patrón «… Review» estable. **Nota mal leída**: 440 de 1.177 items traen `nota` (37 %); en los otros 737 la puntuación no sale en el cuerpo pero **sí viene como etiqueta** del feed (726 de esos 737 llevan una categoría «3.0», «3.5»…, M-cache). En `discos.json` solo 411 de 1.107 reseñas de AMG tienen nota.
- Qué se pierde: ≈ 700 notas de reseña (las etiquetas ya están guardadas en `etiquetas`).
- Mejoras: F2-20 (nota desde la etiqueta numérica), F2-02 (margen del tope), F2-03.

**42. `distortedsound` — Distorted Sound** (`/category/reviews/feed/`, `?paged=2..110`).
- Publica: 21-39 reseñas/mes (M-cache).
- Lectura: `leer_rss`; patrón `^ALBUM REVIEW:\s*(titulo)\s+[–-]\s+(artista)$` (título primero); `nota`: `Rating:\s*(\d{1,2}(?:\.\d)?\s*/\s*10)`.
- Robots: `Disallow: /wp-admin/` (+ un json de plugin); sitemap `sitemap_index.xml`. Sin crawl-delay. REST abierta (200).
- Items: M-cache 738 (nota 724: 98 %), 102 páginas de 110 (llega a 2024-12-10: bien), M-estado 27. M-discos: 713 candidatos, **702 discos (690 con nota), 24 únicos**, 17 descartados (4 idioma deu, 3 «no es nuevo», 2 «Compilation»).
- Solapes: `radar_deezer` 548, `radar_musicbrainz` 478, `loudwire` 383.
- Fragilidad: «Artista» y «Título» separados por «–» o «-» y títulos con guiones (p. ej. «Mother - Father») pueden partirse mal (sin medir cuántos).
- Mejoras: F2-03 (REST), F2-04.

**43. `blabbermouth` — Blabbermouth (noticias de metal y hard rock)** (`/feed`, sin paginación).
- Publica: 30 titulares por carga del feed (M-vivo), la mayoría entrevistas, giras, noticias de personas y conciertos; los de disco no suelen decir el título («DARK FUNERAL Completes Recording Eighth Studio Album»).
- Lectura: `leer_rss`; `excluir` amplio; patrones de «To Release/Will Release/Sets» y de «share … from upcoming album» con `{{T}}` (título entre comillas).
- Robots: `https://blabbermouth.net/robots.txt` responde **302 a un fichero en `cloudfront.net`** (mi petición sin seguir redirecciones recibió un HTML con `meta refresh`; el `Navegador` usa `requests`, que sigue el 302; el contenido del robots final: sin medir). El feed responde 200 con `Last-Modified` y `cache-control: private, max-age=1800`.
- Items: M-cache 1, **M-estado 0 (estado «vacia»)**; M-vivo: 30 entradas, 21 sin patrón y 9 excluidas por filtro → 0. M-discos: 4 candidatos, **2 discos, 0 únicos**, 2 descartados.
- Fragilidad: estructural, no de selector: el titular rara vez contiene el título del álbum.
- Qué se pierde: nada recuperable con el feed; sí con el cuerpo de cada noticia (sin medir si el texto trae el título entre comillas).
- Mejoras: F2-08 (medir y decidir: leer el cuerpo o apagar la fuente).

**44. `louderthanwar` — Louder Than War (punk, post-punk, indie)** (`/feed/`, `?paged=2..110`).
- Publica: 22-29 reseñas/mes (M-cache), más noticias y directos.
- Lectura: `leer_rss`; `excluir` (reissue, live review, single review, EP review…); patrón de reseña `^(artista):\s*(titulo)\s+[–-]\s+album review` + 3 de noticia.
- Robots: `User-agent: *`: `Disallow: /wp-admin/`, `Allow: /wp-admin/admin-ajax.php` y **`Crawl-delay: 10`** (M-robots). **Incumplido hoy**: 110 páginas a 2 s en vez de 10 s (a 10 s serían 18 min en lugar de 3,7 min). Es la regla del usuario («respetar robots.txt»).
- Items: M-cache 263 (de 2026-02-21 a 2026-12-03), **110 páginas = el tope**; comprobado `?paged=111` responde 200 con entradas del 21-22-feb-2026, o sea que **el tope corta unos 13 meses de la ventana** (extrapolado ≈ 25 reseñas/mes: ~330, sin medir). M-estado 17. M-discos: 249 candidatos, **168 discos, 38 únicos, 91 descartados** (79 mixta sin subgénero).
- Solapes: `radar_deezer` 97, `radar_musicbrainz` 95, `yearendlists` 60.
- Fragilidad: 263 items en 110 páginas (2,4 por página); un cambio de título de reseña («Album Review:» por «Review:») deja 0 reseñas y quedan solo noticias.
- Mejoras: F2-01 (crawl-delay), F2-02, F2-03.

**45. `psychedelicbaby` — Psychedelic Baby Magazine (psicodelia, garage, prog)** (`/feed`, `?paged=2..90`).
- Publica: ~3-10 items por mes con título de disco; la mayoría de entradas son entrevistas, anuncios de canciones y vídeos.
- Lectura: `leer_rss`; `excluir` (…single, EP, compilation, interview); 3 patrones de noticia («X shares ‘Y’ from forthcoming album ‘Z’»). No hay patrón de reseña.
- Robots: `User-agent: *` / **`Crawl-Delay: 20`** (M-robots). **Incumplido**: 90 páginas a 2 s (3 min); a 20 s serían 30 min.
- Items: M-cache 82 (de 2025-09-24 a 2026-11-30), 90 páginas = el tope (`?paged=91` responde 200 con entradas del 23-25-sep-2025: se pierden ≈ 8 meses de la ventana), M-estado 2. M-vivo: 10 entradas, 3 excluidas, 1 reconocida. M-discos: 78 candidatos, **49 discos, 18 únicos, 33 descartados** (29 mixta sin subgénero).
- Solapes: `radar_musicbrainz` 29, `radar_deezer` 24, `wikipedia` 2 (es la fuente con menos solapes de mi tramo: 18 de 49 son únicos).
- Fragilidad: no se reconocen «Head Wound Shares ‘Wallah’ Video Ahead of New Album ‘The Sound’» ni «BÖ.SENBERG … Announces New Album and 2027 Tour» (esta no trae título, no recuperable). El patrón 3 exige `from … album ‘T’`.
- Mejoras: F2-01, F2-02, F2-32 (patrón «Ahead of New Album ‘T’»).

**46. `punkrocktheory` — Punk Rock Theory (noticias)** (`/feed`, `?paged=2..60`). **Apagada** (`activa: false`).
- No se lee: sin entrada en `data/cache/lecturas/`, ni en M-estado, 0 discos. El motivo del apagado no está escrito en `fuentes.yaml` ni en `docs/` (comprobado con `grep`).
- Robots: `User-agent: *` solo `/wp-admin/` y un json de plugin; sitemap `sitemap_index.xml`. Sin crawl-delay.
- M-vivo (lector real, solo para medir): 10 entradas en la primera página, 8 sin patrón, 0 items (casi todo «shares … new single»); la fuente no aportaría álbumes con este patrón.
- Mejoras: F2-31 (documentar el motivo y decidir quitarla o activarla con otro patrón).

#### Radares (APIs, `scraper/radar.py`)

**47. `radar_musicbrainz` — Radar de artistas (MusicBrainz)** (`https://musicbrainz.org/ws/2/release-group`).
- Publica: lanzamientos con fecha (`firstreleasedate`) de todos los álbumes del mundo; actualización continua.
- Lectura: `leer_radar` (`radar.py` 106-135): consulta Lucene `firstreleasedate:[lo TO hi] AND primarytype:album AND NOT firstreleasedate:[1000-01-01 TO lo-1]`, por **meses**, partidos a la mitad si pasan de 500 (tope de MusicBrainz) y paginados de 100 en 100; 4 hilos con candado por web (1,1 s). Solo se queda con álbumes cuyo artista está en la lista de «artistas de interés» (8.943 por id y 10.129 por nombre, M-estado) o cuyo disco lleva una etiqueta de `etiquetas_disco` (8 de synthwave). `hi = hoy + 180 días`.
- Robots/términos: la API `ws/2/` figura en `peticiones.apis_documentadas` (se exime del robots.txt por ser API pública documentada: 1 petición/s, user-agent con contacto). Se cumple 1,1 s.
- Items: M-cache 3.200 (fechas 2024-12-18 → 2027-04-09), M-estado **318 en la última lectura**, 31 peticiones. M-discos: 7.242 candidatos, **6.453 discos, 940 únicos**, 1.868 descartados (721 mixta sin subgénero, 678 «no es un disco de un artista: recopilatorio…», 44 idioma fra).
- Solapes: `radar_deezer` 4.489, `wikipedia` 1.530, `loudwire` 980.
- Fragilidad: sintaxis de consulta Lucene, versión `ws/2` estable. El filtro depende de que el artista ya esté en `data/cache/musicbrainz.json` con etiquetas de nuestra taxonomía: **no descubre artistas nuevos** de nuestros géneros (solo las 8 etiquetas de synthwave lo hacen).
- Qué se pierde: álbumes de artistas todavía desconocidos para nosotros (el 8-dic MusicBrainz tenía 100 álbumes de synthwave de 2025 y solo 5 en la web, según el comentario de `radar.py`). Cuántos más en los demás géneros: sin medir.
- Mejoras: F2-28 (medir y, si compensa, consultar también `tag:` por género de la taxonomía).

**48. `radar_listenbrainz` — Lanzamientos del mundo por semana (ListenBrainz)** (`https://api.listenbrainz.org/1/explore/fresh-releases/`).
- Publica: lanzamientos de la semana (`days=7`), con `release_tags`. 
- Lectura: `leer_radar_listenbrainz` (`radar.py` 226-269): 1 petición por semana desde `hoy-28` hasta `hoy+90` (16 peticiones); solo álbumes, sin recopilatorios ni «aaaa-mm-dd: concierto»; se queda con los que tienen etiqueta de la taxonomía o artista conocido.
- Robots/términos: `https://api.listenbrainz.org/1/explore/` figura en `apis_documentadas` (API pública documentada, sin clave); intervalo 1 s.
- Items: M-cache 469 (2026-11-17 → 2027-03-05), M-estado 469, 16 peticiones. M-vivo: **la semana del 5-dic trae 2.285 lanzamientos, 909 álbumes, y solo 77 álbumes (8,5 %) con alguna `release_tags`**; cada petición pesa ≈ 1 MB. M-discos: 390 candidatos, **374 discos, 71 únicos**, 94 descartados (20 «Compilation», 12 mixta, 9 «otro género»).
- Solapes: `radar_musicbrainz` 267, `radar_deezer` 153, `wikipedia` 111.
- Fragilidad: depende de que ListenBrainz etiquete; un disco sin etiqueta y de artista no conocido nunca entra.
- Qué se pierde: lo no etiquetado de artistas desconocidos (hasta 91 % de los álbumes de la semana medida carecen de etiqueta); no se guarda cuántos álbumes se miraron y cuántos se descartaron, así que la pérdida no se puede seguir en el tiempo.
- Mejoras: F2-27 (guardar el embudo semanal).

**49. `radar_deezer` — Radar de artistas (Deezer)** (`https://api.deezer.com/artist/<id>/albums?limit=50`, `/search/artist`, `/artist/<id>/related`).
- Publica: discografía al día de cada artista (campo `release_date`, `record_type`).
- Lectura: `leer_radar_deezer` (`radar.py` 137-224): para cada uno de hasta **6.000 artistas de interés** busca su id (una vez; caché `data/cache/radar_deezer.json`: 7.620 búsquedas, 6.546 con id único), pide sus álbumes (`limit=50`, una página), guarda los de tipo `album` con fecha entre `hoy-45` y `hoy+180`; además pide los «relacionados» (`related`, refresco cada 30 días, 6.549 guardados) y lee los álbumes de los vecinos con ≥ 2 coincidencias (hasta 6.000).
- Robots/términos: `https://api.deezer.com/` en `apis_documentadas` (límite publicado: 50 peticiones cada 5 s; aquí 4/s).
- Items: M-cache 10.767 (2024-12-18 → 2027-05-14; portada 10.676), **M-estado 355 items en la última lectura con 12.968 peticiones**. M-discos: 10.717 candidatos, **8.050 discos, 2.108 únicos** (la fuente que más únicos aporta), 4.565 descartados (1.846 mixta sin subgénero, 491 «no es nuevo», 483 «reedición o formato especial»). Tiempo calculado: 12.968 × 0,25 s ≈ 54 min como mínimo.
- Solapes: `radar_musicbrainz` 4.489, `wikipedia` 1.807, `loudwire` 1.121.
- Fragilidad: emparejado por nombre exacto normalizado (homónimos se descartan: de 7.620 búsquedas guardadas, 1.074 no dieron un id único (calculado: 7.620 − 6.546)); sin cambio de formato conocido. Medido en 1 artista (Willie Nelson, 141 álbumes en total): la respuesta de `albums?limit=50` viene de **más nuevo a más antiguo**, así que los 50 primeros bastan para fechas recientes; en otros artistas sin medir.
- Relectura/publicación: ≈ 13.000 peticiones para 355 items útiles (0,03 por petición), cada semana, para artistas cuya discografía casi nunca cambia.
- Mejoras: F2-25 (pedir menos por respuesta), F2-26 (priorizar artistas por rendimiento).

#### Sellos y tiendas de sellos

**50. `newwest` — New West Records, Recent Releases** (Shopify: `/collections/recent-releases`, `/collections/new-from-new-west`).
- Publica: tienda del sello; cada disco aparece varias veces (vinilo, CD, firmado, «Year's End Exclusive»).
- Lectura: `leer_texto`, `texto.enlaces: true`; patrón `^(artista) - (titulo)\s*(?:\[(extra)\]?)?$`; `excluir` de merchandising (koozie, sticker, tote, hat, poster…); `fecha_es: ninguna`.
- Robots: `User-agent: *` con las rutas de Shopify (`/admin /cart /checkout /orders /account …`); colecciones y `products.json` no están prohibidas (M-vivo: 200). Sin crawl-delay.
- Items: M-cache 64 en 1 sola URL, **43 duplicados (21 discos distintos)**, **sin fecha 64/64**, M-estado 64. M-discos: 9 candidatos, **9 discos, 0 únicos**, 12 descartados (6 «no es nuevo» y 6 «sin fecha conocida»).
- Solapes: `radar_deezer` 8, `radar_musicbrainz` 6, `scm_radar` 5.
- Fragilidad: el patrón depende del título del producto «Artista - Título [formato]»; si el sello cambia la tienda de plantilla, 0. `/products.json` da, por cada producto: `published_at`, `created_at`, `product_type` (Vinyl/CD), `tags`, `vendor`, imágenes (M-vivo, 3 productos).
- Mejoras: F2-11 (leer `products.json`), F2-12 (deduplicar variantes).

**51. `ohboy` — Oh Boy Records, New Releases** (`/collections/new-releases-from-oh-boy-records`).
- Publica: tienda Shopify (~11 discos; resto, formatos).
- Lectura: `leer_texto`, patrón `^(artista) - (titulo) - (extra)$`; `intercambiable: true`; `fecha_es: ninguna`.
- Robots: igual que `newwest` (plantilla Shopify); `products.json` responde 200 (M-vivo: `published_at`, `product_type`).
- Items: M-cache 30 con **19 duplicados (11 discos distintos)**, sin fecha 30/30, M-estado 30. M-discos: 7 candidatos, **6 discos, 1 único**, 4 descartados (2 «no es nuevo», 1 «reedición o formato especial»).
- Solapes: `radar_musicbrainz` 4, `radar_deezer` 3, `scm_radar` 3.
- Fragilidad: M-vivo muestra «Arlo McKinley - Untitled - CD (Pre-Order)» con título «Untitled» (el patrón no sabe sacar «(Pre-Order)» del formato).
- Mejoras: F2-11, F2-12.

**52. `frontiers` — Frontiers Music, New Releases** (`https://frontiers-us.shop/collections/new-releases`, `?page=2..6`).
- Publica: tienda Shopify del sello (rock melódico/AOR, hard rock). La colección «New Releases» **incluye discos de hace años** (W.E.T. «Apex», `published_at` 2025-01-31).
- Lectura: `leer_texto`; patrón `^⟦…/products/…⟧(artista) - (titulo) - (extra)$`; se leen hasta la página 6, para en cuanto una página no da items (M-estado: 2 páginas).
- Robots: Shopify estándar, sin crawl-delay; `products.json` 200 (M-vivo).
- Items: M-cache 49 con **19 duplicados (30 distintos)**, sin fecha 49/49, M-estado 49. M-discos: 4 candidatos, **4 discos, 0 únicos**, **26 descartados (22 «no es nuevo: MusicBrainz lo fecha en 2…», 3 «sin fecha conocida»)**: el 87 % (26 de 30) se tira tras consultar MusicBrainz.
- Solapes: `loudwire` 4, `getreadytorock` 3, `radar_musicbrainz` 3.
- Fragilidad: igual que las otras tiendas; la fecha de publicación del producto (`published_at`) existe en el JSON y se ignora.
- Mejoras: F2-11, F2-12, F2-13 (descartar en origen lo anterior a la ventana usando `published_at`).

**53. `roar` — ROAR / Reigning Phoenix Music, Releases** (`https://www.reigningphoenixmusic.com/releases`).
- Publica: discografía completa del sello (no solo novedades): 64 items con fechas de 2024-02-23 a 2026-10-30.
- Lectura: `leer_texto`, marcas `strong,b → **`; patrón `^\*\*(artista)\*\*\n(titulo)\n\((dd/mm/aaaa)\)`; `fecha_es: lanzamiento`.
- Robots: `https://www.reigningphoenixmusic.com/robots.txt` responde **404** (equivale a «todo permitido»). Sin crawl-delay.
- Items: M-cache 64 (M-vivo 64; M-estado 64), 1 petición. M-discos: 25 candidatos, **24 discos, 0 únicos**, 39 descartados (9 «fuera de la ventana», 4 «EP (según la fuente)», el resto sin medir por motivo). Es decir, 61 % (39 de 64) de descarte.
- Solapes: `loudwire` 23, `radar_deezer` 15, `radar_musicbrainz` 14.
- Fragilidad: patrón multilínea con `**…**` seguido de salto de línea, el título y `(dd/mm/aaaa)`. Un cambio de maquetación deja 0 (se vería como «vacia»).
- Mejoras: ninguna de transporte; ver F2-22.

**54. `silverlining` — Silver Lining Music, noticias** (`https://silverliningmusic.co.uk/blogs/news-stories.rss`).
- Publica: notas de prensa del sello (Shopify): 54 entradas en el feed (M-vivo), de las que 17 hablan de un álbum nuevo.
- Lectura: `leer_rss`; 4 patrones de noticia que exigen el título **entre comillas** («X announce new album ‘Y’»).
- Robots: `User-Agent: *` con **`Crawl-delay: 10`** y rutas Shopify (`/api/cart/ /purchases/ …`). Con 1 sola petición por carga no se llega a notar, pero si se añadieran páginas se incumpliría.
- Items: M-cache 7, M-estado 7, M-vivo 7 de 54 (13 %). M-discos: 7 candidatos, **5 discos, 0 únicos**, 2 descartados. `data/confianza_fuentes.json`: 5 con fecha, **0 coinciden** con otras fuentes (exactitud 0,0): la `fecha` es la de la nota de prensa, no la de salida.
- Solapes: `radar_musicbrainz` 5, `radar_deezer` 4, `loudwire` 4.
- Fragilidad: 10 de los 17 titulares de álbum no llevan comillas («SAXON RETURN WITH 25TH STUDIO ALBUM  GODS OF THUNDER  ARRIVING JANUARY 22», «Michael Monroe Announces New Studio Album Outerstellar»): se pierden por el patrón, y varios sí traen la fecha de salida en el propio titular.
- Mejoras: F2-09 (patrones sin comillas), F2-10 (fecha de salida desde el titular).

#### Tabla resumen del tramo

Items = M-cache (acumulado) / M-estado (última lectura). «Únicos» = discos cuya única fuente es esa (M-discos). Riesgo: A alto (pierde datos hoy o infringe una regla), M medio, B bajo.

| Nº | Fuente | Items cache / estado | Discos en la web | Únicos | Riesgo | Acción principal |
|---|---|---|---|---|---|---|
| 28 | pitchfork_proximos | 48 / 41 | 33 | 2 | B | contador de aciertos (F2-22) |
| 29 | lineofbestfit | 71 / 71 | 39 | 2 | B | limpiar `[...]` (F2-23) |
| 30 | anydecentmusic | 48 / 48 (16 reales) | 15 | 0 | M | duplicados y fecha (F2-14, F2-15) |
| 31 | bandcampdaily | 179 / 179 | 91 | 5 | M | sitemap para toda la ventana (F2-24) |
| 32 | stereogum_aotw | 40 / 40 | 32 | 0 | B | URL canónica (F2-19) |
| 33 | bluesblast | 294 / 15 | 284 | 145 | A | tope 40 págs. pierde 8 meses (F2-02, F2-03) |
| 34 | bluesrockreview | 204 / 11 | 181 | 39 | M | 112 peticiones para 204 items (F2-03) |
| 35 | dyingscene | 2 / 1 | 1 | 0 | A | cambió el titular (F2-07) |
| 36 | punktastic | 205 / 13 | 143 | 3 | B | ETag (F2-04) |
| 37 | tlobf | 774 / 774 (537 reales) | 264 | 0 | M | duplicados, detalle, parada (F2-16, F2-17, F2-18) |
| 38 | quietus | 62 / 3 | 45 | 3 | A | no lee reseñas ni tope (F2-05, F2-06, F2-02) |
| 39 | sideline | 953 / 68 | 380 | 55 | M | REST con fecha (F2-03) |
| 40 | regen | 397 / 10 | 263 | 78 | M | alarma de frescura (F2-30) |
| 41 | angrymetalguy | 1.177 / 50 | 1.107 | 90 | A | 700 notas perdidas (F2-20) |
| 42 | distortedsound | 738 / 27 | 702 | 24 | B | REST (F2-03) |
| 43 | blabbermouth | 1 / 0 | 2 | 0 | M | medir cuerpo o apagar (F2-08) |
| 44 | louderthanwar | 263 / 17 | 168 | 38 | A | Crawl-delay 10 incumplido y tope (F2-01, F2-02) |
| 45 | psychedelicbaby | 82 / 2 | 49 | 18 | A | Crawl-delay 20 incumplido y tope (F2-01, F2-02, F2-32) |
| 46 | punkrocktheory | sin lectura | 0 | 0 | B | documentar o quitar (F2-31) |
| 47 | radar_musicbrainz | 3.200 / 318 | 6.453 | 940 | M | no descubre artistas nuevos (F2-28) |
| 48 | radar_listenbrainz | 469 / 469 | 374 | 71 | M | seguir el embudo (F2-27) |
| 49 | radar_deezer | 10.767 / 355 | 8.050 | 2.108 | M | 12.968 peticiones por 355 items (F2-25, F2-26) |
| 50 | newwest | 64 / 64 (21 reales) | 9 | 0 | M | `products.json` y duplicados (F2-11, F2-12) |
| 51 | ohboy | 30 / 30 (11 reales) | 6 | 1 | B | idem (F2-11, F2-12) |
| 52 | frontiers | 49 / 49 (30 reales) | 4 | 0 | M | 85 % descarte por antiguo (F2-13) |
| 53 | roar | 64 / 64 | 24 | 0 | B | contador (F2-22) |
| 54 | silverlining | 7 / 7 | 5 | 0 | M | patrones y fecha (F2-09, F2-10) |

Transversal a las 27: **ninguna avisa si baja su tasa de aciertos** (quietus lee 1 de 32 entradas, dyingscene 0 de 10, blabbermouth 0 de 30 y todas figuran «ok»/«vacia» sin más), y **ninguna usa peticiones condicionales**.

### Tareas propuestas (F.2)

Prioridad: P0 = infringe una regla del usuario o pierde datos hoy; P1 = fiabilidad o tiempo; P2 = mejora. Esfuerzo en pasos (un paso = un cambio con pruebas). Los identificadores `F2-nn` son provisionales; ninguna tarea está en `data/tareas.yaml`.

**F2-01 · P0 · Respetar `Crawl-delay` de robots.txt.** Qué: en `scraper/http.py`, `_permitido` ya analiza robots con `RobotFileParser`; guardar `rp.crawl_delay(ua)` y usar `max(intervalo, crawl_delay)` en `_esperar` para esa web. Por qué: hoy se pide a 2 s a `louderthanwar.com` (pide 10 s, 110 páginas), `psychedelicbaby` (20 s, 90 páginas) y `silverliningmusic.co.uk` (10 s), contra la regla «respetar robots.txt». Cómo se valida: prueba con un robots simulado que exige 10 s (el intervalo efectivo es 10), `python -m scraper.validar` comprueba que el intervalo medido en `estado_fuentes` ≥ crawl-delay. Esfuerzo: 2 pasos. Consecuencia: la carga de esas dos fuentes pasa de 3-4 min a 18-30 min si no se hace F2-02/F2-03 con menos páginas.

**F2-02 · P0 · Quitar los topes que cortan la ventana y parar por fecha.** Qué: poner `hasta` suficiente y que la carga completa pare solo cuando la última página es anterior a `ventana.desde` (hoy sí para por fecha si se le pasa `desde`; el tope manda antes en `bluesblast` 40, `quietus` 30, `louderthanwar` 110, `psychedelicbaby` 90, `dyingscene` 30; `angrymetalguy` 139 de 140 casi lo alcanza). Por qué: M-cache muestra primeros items en 2025-08-30, 2026-03-26, 2026-02-21, 2025-09-24 y 2026-09-07, y `?paged=N+1` sigue dando entradas dentro de la ventana (comprobado en 4). Valida: comprobación en `validar.py` «cada fuente RSS paginada llega a una entrada anterior al inicio de la ventana o a una página sin entradas»; resultado: la fecha mínima de cada `lecturas/*.json` ≤ 2025-01-01. Esfuerzo: 2 pasos (cambio de topes + comprobación); combinar con F2-01.

**F2-03 · P1 · Lector `wp` (API REST de WordPress) para las fuentes WordPress.** Qué: nuevo lector que pida `/wp-json/wp/v2/posts?after=<fecha>&per_page=100&categories=<id>&_fields=id,date,link,title,excerpt,categories` en vez de `feed/?paged=N`. Por qué: M-vivo 12-dic: REST responde 200 en bluesblast, bluesrockreview, sideline, angrymetalguy, distortedsound, regen, dyingscene, quietus y psychedelicbaby (punktastic devuelve `[]`; louderthanwar no probada); 100 por página y filtro por fecha y categoría cambian, por ejemplo, 112 peticiones en bluesrockreview, 75 en sideline, 140 en AMG a unas decenas (extrapolado, sin medir). Antes: leer su robots (`/wp-json` no está prohibido en las que probé; verificarlo por fuente en el paso 1). Valida: el lector `wp` y el RSS sobre las mismas fechas dan el mismo conjunto de títulos (test con respuestas guardadas) y el nº de peticiones baja un 80 %. Esfuerzo: 4 pasos (lector, prueba comparada, migrar 2 fuentes, migrar el resto).

**F2-04 · P2 · Peticiones condicionales (`ETag` / `If-Modified-Since`) en `http.py`.** Qué: guardar `etag` y `last-modified` con cada respuesta y mandarlos al volver a pedir; con 304 se reutiliza el texto guardado. Por qué: los feeds de louderthanwar y angrymetalguy los envían (M-vivo) y no se usan; ganancia real solo en las reanudaciones del día y en feeds sin cambios (en la carga semanal casi siempre hay cambios: **ganancia esperada baja, sin medir**). Valida: prueba con servidor simulado que responde 304; contador de «304» en `estado_pipeline.json`. Esfuerzo: 3 pasos.

**F2-05 · P1 · Leer las reseñas de The Quietus.** Qué: añadir a `quietus` un patrón `^(artista)\s+[–-]\s+(titulo)$` con `categorias_requeridas: [Reviews]` (el soporte ya existe en `leer_rss`). Por qué: 13 de 32 entradas de la primera página son reseñas y hoy se leen 0 (M-vivo). Valida: lector real sobre la página guardada da ≥ 10 items con artista y título correctos, 0 en «Books»/«Live Reviews»; los items sin datos no crecen. Esfuerzo: 1 paso.

**F2-06 · P2 · «Album of the Week» de The Quietus.** Qué: patrón `^(sello)[: ]…: (titulo) by (artista)$` con `categorias_requeridas: [Album of the Week]`. Por qué: el titular «Fixer Uppers Music: Worst Man in America by Slayyyter» no trae separador común. Valida: test con 3 titulares reales guardados. Esfuerzo: 1 paso.

**F2-07 · P1 · Dying Scene: titular actual.** Qué: añadir `^DS Album Review:\s*(?P<mencion>.+)$` y conservar el patrón antiguo; apuntar la categoría `reviews` si el feed `…/category/reviews/feed/` baja el número de páginas. Por qué: hoy 0 de 10 entradas reconocidas, 2 items en 30 páginas. Valida: sobre las 3 páginas guardadas el patrón da 2 items y 0 falsos (los «DS Show Review»/«Book Club» no entran). Esfuerzo: 2 pasos.

**F2-08 · P1 · Blabbermouth: medir y decidir.** Qué: medir en 20 noticias de álbum si el cuerpo del artículo (o la `description` del feed) trae el título entre comillas; si ≥ 50 % sí, leerlo con `detalle`; si no, apagar la fuente (`activa: false`) y quitarla del estado esperado. Por qué: 1 item en M-cache, 0 en la última lectura, 2 discos. Valida: informe con las 20 muestras y la decisión en `fuentes.yaml`. Esfuerzo: 2 pasos.

**F2-09 · P2 · Silver Lining: titulares sin comillas.** Qué: patrones para «ANNOUNCE NEW STUDIO ALBUM <TÍTULO> (OUT|ARRIVING|…)» y «New Album ‘T’ Out Now». Por qué: 10 de los 17 titulares de álbum de la página medida no se reconocen. Valida: sobre los 54 titulares guardados da ≥ 14 de 17 correctos y 0 falsos positivos. Esfuerzo: 2 pasos. Riesgo de falsos positivos con títulos en mayúsculas; por eso la prueba lleva casos negativos.

**F2-10 · P2 · Silver Lining: fecha de salida desde el titular.** Qué: `campos_contenido`/regex que lea «ARRIVING MARCH 19», «OUT ON SEPTEMBER 18», «Out January 16» como `fecha` de lanzamiento. Por qué: `confianza_fuentes.json` da 0 coincidencias de 5; la fecha actual es la de la nota. Valida: `exactitud` de `silverlining` ≥ 0,5 en la siguiente carga. Esfuerzo: 1 paso.

**F2-11 · P1 · Leer las tiendas Shopify por `products.json`.** Qué: lector `shopify` que pida `/collections/<c>/products.json?limit=250&page=N` en `newwest`, `ohboy` y `frontiers`, agrupe por título limpio y use `published_at`, `product_type` y `tags`. Por qué: el HTML da 64/30/49 items sin fecha y con duplicados; el JSON trae fecha de publicación y formato (M-vivo, 3 productos por tienda). Valida: mismos discos distintos que hoy (21/11/30) más fecha en todos; sin merchandising. Esfuerzo: 3 pasos.

**F2-12 · P1 · Deduplicar variantes de un mismo disco en el lector.** Qué: en `leer_texto`, unir items con el mismo (artista, título normalizado sin «[SIGNED …]», «- CD», «- LP», «(Pre-Order)»). Por qué: 43 de 64, 19 de 30 y 19 de 49 son variantes (M-cache). Valida: 64→21, 30→11, 49→30. Esfuerzo: 1 paso.

**F2-13 · P1 · Frontiers y otras tiendas: descartar en origen lo anterior a la ventana.** Qué: con `published_at` (de F2-11) o `created_at`, no emitir items cuyo producto es anterior a la ventana. Por qué: 22 de 26 descartes de Frontiers son «no es nuevo: MusicBrainz lo fecha en 2…» (consulta a MusicBrainz tirada). Valida: descartes «no es nuevo» de `frontiers` ≤ 3 en la siguiente carga. Esfuerzo: 1 paso (depende de F2-11).

**F2-14 · P1 · Any Decent Music: fecha.** Qué: medir si la página de cada reseña trae fecha; si sí, leerla con `detalle`; si no, usar la fecha en que se vio por primera vez. Por qué: 0 de 48 items con fecha; 1 descartado por «sin fecha conocida». Valida: ≥ 90 % con fecha. Esfuerzo: 2 pasos.

**F2-15 · P2 · Any Decent Music: duplicados por URL.** Qué: deduplicar por URL de reseña dentro del lector. Por qué: 48 items para 16 reseñas (cada una sale en las 3 páginas). Valida: 16 items. Esfuerzo: 1 paso.

**F2-16 · P1 · The Line of Best Fit (reseñas): duplicados.** Qué: deduplicar por URL en `leer_texto` (el mismo mecanismo que F2-15). Por qué: 774 items para 537 URLs distintas. Valida: 537 items. Esfuerzo: 1 paso (puede compartir código con F2-15).

**F2-17 · P1 · The Line of Best Fit (reseñas): artista y título exactos.** Qué: para las URLs nuevas, leer la página (`og:title` o `<h1>`) y extraer artista, título y fecha (`detalle`). Por qué: 774/774 menciones sin fecha; solo 282 de 537 llegan a candidatos. Primero medir en 30 páginas cuántas traen los tres datos. Valida: ≥ 80 % de las 537 como candidato con artista, título y fecha. Esfuerzo: 3 pasos (medida, lector, prueba). Coste de red: 537 peticiones la primera vez a 2 s ≈ 18 min; luego solo las nuevas.

**F2-18 · P2 · The Line of Best Fit (reseñas): parar al llegar a lo ya visto.** Qué: en cargas incrementales, cortar la paginación al encontrar una página cuyas URLs ya están todas en `lecturas/tlobf.json`. Por qué: siempre lee las 20 páginas (sin fecha, `_todo_antiguo` no puede decidir). Valida: peticiones medidas por carga ≤ 3 en una semana normal. Esfuerzo: 1 paso.

**F2-19 · P2 · Stereogum: URL canónica y menciones perdidas.** Qué: cambiar `www.stereogum.com` por `stereogum.com` en `urls` (ahorra una redirección 308 por petición) y averiguar por qué 8 de 40 menciones no llegan a candidato. Por qué: M-vivo (308/301) y 32 de 40. Valida: sin redirecciones en el registro de peticiones; lista de los 8 con su causa. Esfuerzo: 2 pasos.

**F2-20 · P1 · Angry Metal Guy: nota desde la etiqueta numérica.** Qué: si `nota` queda vacía, tomar la categoría con forma `^\d(\.\d)?$` (y `3.0?` limpiando el `?`) como `nota` «x/5». Por qué: 726 de 737 items sin nota llevan esa etiqueta (M-cache); en `discos.json` solo 411 de 1.107 reseñas con nota. Valida: ≥ 1.050 de 1.107 reseñas de AMG con nota; prueba con 5 casos reales. Esfuerzo: 1 paso.

**F2-21 · P1 · Revisar los términos de uso de las 27 webs y guardarlo como dato.** Qué: leer las condiciones de uso de cada web del tramo (hoy solo se ha mirado robots.txt), guardar el resultado en `data/revision_terminos.csv` (fuente, fecha, conclusión: permitido / solo referencia / prohibido) y comprobar cada semana que existe una fila por fuente activa. Por qué: regla del usuario «respetar robots.txt y términos»; Quietus, ReGen y Angry Metal Guy ya declaran `ai-train=no`. Valida: comprobación en `validar.py` que falla si falta una fuente. Esfuerzo: 2 pasos.

**F2-22 · P1 · Contadores de acierto por fuente y alarma.** Qué: en `leer_rss` y `leer_texto` guardar siempre `entradas`, `excluidas`, `sin_patron` e `items` en `estado_fuentes.json` (hoy el diagnóstico `diag` solo se escribe si la fuente sale vacía) y avisar en `validar.py` si el acierto cae por debajo de la mitad de su mediana. Por qué: quietus acierta 1 de 32, dyingscene 0 de 10, blabbermouth 0 de 30 y psychedelicbaby 1 de 10, y todas pasan por «ok»; el `filtro` de bluesblast descarta sin rastro. Valida: comprobación nueva en `docs/validacion.md`; con las páginas guardadas hoy debe señalar a esas 4. Esfuerzo: 3 pasos.

**F2-23 · P2 · Line of Best Fit calendario: nombre limpio.** Qué: quitar `[...]` del artista y guardar su contenido como `grupo`/mención. Por qué: «Robbie Bennett [The War on Drugs]» ensucia el emparejado. Valida: 0 items con `[` en `artista` en `lecturas/lineofbestfit.json`. Esfuerzo: 1 paso.

**F2-24 · P1 · Bandcamp Daily: llegar al inicio de la ventana.** Qué: sustituir `detalle.max: 30` por la lista de ediciones de `https://daily.bandcamp.com/sitemap.xml` (o de la paginación del índice) hasta `ventana.desde`, a 1 petición/4 s. Por qué: los items empiezan el 2026-03-13 y la ventana, el 2025-01-01. Valida: fecha mínima de `lecturas/bandcampdaily.json` ≤ 2025-01-15; la carga larga se hace una sola vez y luego es incremental. Esfuerzo: 2 pasos. Coste: ~60 ediciones × 4 s ≈ 4 min.

**F2-25 · P2 · Radar Deezer: respuestas más pequeñas.** Qué: probar `albums?limit=10` en lugar de 50 (los álbumes vienen del más nuevo al más antiguo en el artista medido). Por qué: se descartan todos los que están fuera de `hoy-45…hoy+180`. Primero comprobar el orden en 30 artistas. Valida: mismos items que con `limit=50` en esos 30 artistas. Esfuerzo: 2 pasos.

**F2-26 · P1 · Radar Deezer: priorizar artistas por rendimiento.** Qué: guardar por artista cuántas veces dio un álbum dentro de la ventana y visitar cada semana solo a los que lo dieron en los últimos 12 meses o a los nuevos; el resto cada 4 semanas. Por qué: 12.968 peticiones por 355 items. Medir primero cuántos de los 6.546 artistas han dado alguna novedad en 12 meses. Valida: peticiones por carga −50 % sin perder discos (comparación con una carga completa). Esfuerzo: 3 pasos.

**F2-27 · P2 · Radar ListenBrainz: guardar el embudo.** Qué: en `res.detalle`/`estado_fuentes` guardar, por semana, total, álbumes, con etiqueta y aceptados. Por qué: medido a mano una semana (2.285 / 909 / 77); sin serie no se ve si la pérdida crece. Valida: campo presente y gráfica en `docs/informe.md`. Esfuerzo: 1 paso.

**F2-28 · P1 · Radar MusicBrainz: descubrir artistas por etiqueta.** Qué: medir, para 3 meses, cuántos release-groups con `tag:` de nuestra taxonomía no están en la web; si ≥ 100, añadir consulta por etiqueta (respetando 1,1 s). Por qué: hoy solo entran artistas ya conocidos. Valida: informe de la medición y, si procede, aumento de discos nuevos con 0 falsos de otro género. Esfuerzo: 3 pasos.

**F2-29 · P1 · Comprobar robots.txt cada semana.** Qué: comprobación en `validar.py`: para cada fuente activa, descargar robots.txt, y exigir que la URL esté permitida y que el intervalo ≥ crawl-delay; registrar la fecha de la comprobación (los términos de uso van en F2-21). Por qué: no hay forma automática de enterarse de un cambio (quietus ya añadió `ai-train=no`). Valida: informe en `docs/validacion.md`, falla si alguna URL queda prohibida. Esfuerzo: 3 pasos.

**F2-30 · P1 · Alarma de frescura.** Qué: por fuente, comparar la fecha del último item con la mediana de su intervalo; avisar si pasa 3 veces ese intervalo. Por qué: `regen` lleva 5 semanas sin entradas (último lote 31-oct), nadie lo ve. Valida: la alarma salta hoy para `regen`, `dyingscene` y `silverlining`. Esfuerzo: 2 pasos.

**F2-31 · P2 · `punkrocktheory`: decidir.** Qué: dejar escrito el motivo en `fuentes.yaml` (o borrarla). Por qué: apagada sin motivo y M-vivo da 0 álbumes (8 de 10 titulares son sencillos). Valida: test que exige `nota` en toda fuente con `activa: false`. Esfuerzo: 1 paso.

**F2-32 · P2 · Psychedelic Baby: patrón «Ahead of New Album».** Qué: añadir «… Video Ahead of New Album ‘T’» y «… Ahead of Forthcoming LP ‘T’». Por qué: 1 caso real no reconocido en 10 entradas. Valida: test con 3 titulares reales (2 positivos, 1 negativo). Esfuerzo: 1 paso.

<!-- fin F.2 -->

### F.3 Fuentes 55–81 del listado (y los servicios que más items dan: yearendlists, Deezer, MusicBrainz, ListenBrainz, Wikipedia)

Auditado el 12-dic-2026 por una sola sesión. **Cómo se midió (todo lo de abajo sale de aquí):**
«lect.» = `data/cache/lecturas/<id>.json` (lecturas guardadas del 6 al 8-dic; la recogida completa) · «estado» = `data/estado_fuentes.json` (8-dic, incremental) ·
«disc.» = `data/discos.json` (13.013 discos), contando cuántos llevan la fuente en `fuentes[].id`; «solo» = discos cuya **única** fuente es esa ·
«vivo» = una petición puntual el 12-dic con el User-Agent del proyecto y ≥3 s entre peticiones a la misma web (nada de captchas ni bloqueos saltados) ·
«código» = leído en `scraper/lectores.py`, `scraper/radar.py`, `scraper/http.py`. Lo que no se pudo medir lo dice «sin medir».
Peticiones vivas que **fallaron desde esta sesión** (proxy del entorno, no necesariamente la web): `burningmindsgroup.com` (13 s y corte), `countryuniverse.net` (corte del túnel). Por eso esas dos fichas se apoyan solo en lo guardado.

**Un lector para casi todo.** Las 20 fuentes de lista anual, `ucr`, `burningminds`, `escape` y `yearendlists` pasan por `leer_texto` (`lectores.py:241`): baja cada URL de `_urls` (`:192`; con `paginacion.anios` genera una URL por año de `desde` a `hasta`), convierte el HTML en texto con marcas (`html_a_texto`, selector CSS + marcas `**`, `«»`, `##`) y aplica los regex de `patrones` línea a línea (`_items_de_texto`, `:98`). El año sale de la URL (`anio_desde_url`). Las tres reseñas RSS usan `leer_rss` (`:294`): `filtro` y `patrones` sobre el `<title>`. `bandcamp` usa `leer_sonda` (`:501`). Efecto común: **un cambio de maquetación que alter el texto (un `<h2>` que pasa a `<h3>`, un `<strong>` que desaparece, un guion largo por uno corto) no da error: da 0 items o items de menos, y `estado` sigue en «ok»** (medido: `countryuniverse_mejores` 10 de 40 y `louder_mejores` 34 de 50 con estado ok). Ninguna fuente de este tramo envía `If-None-Match`/`If-Modified-Since` (`http.py` no los usa; caché de disco de 20 h por URL solo para respuestas 200, así que **cada 404 se vuelve a pedir en cada ejecución**: 36 peticiones 404 por lectura en este tramo, 24 de ellas de `yearendlists`; medido contando «HTTP 404» en `detalle`).
**Cadencia de relectura.** Recogida semanal (sábado 05:23 UTC, `semanal.yml`) y reanudación diaria (04:47 UTC); `recoger` guarda cada lectura 30 h (`horas_validez_lecturas`) y la clave incluye el tramo `lectura_desde` (hoy − 21 días en incremental), de modo que **cambia cada día y las listas anuales, que se publican una vez al año, se releen en cada ejecución** (sin medir cuántas peticiones reales: la caché HTTP de 20 h absorbe parte).

#### Listas de fin de año (rol `lista_anual`; publican 1 vez al año, entre diciembre y febrero)

**55 · `escape` (Escape Music – News, rol sello, hardrock).** *Publica:* novedades de un sello AOR/rock melódico; la página `news.htm` es una página única y antigua (302 KB, `Last-Modified` 9-dic y `ETag`; vivo), con cabeceras «COMING 19th FEBRUARY». *Lectura:* HTML, `leer_texto`, una URL, patrón `^COMING <fecha>\n<artista>\n-?<título>$`. *robots:* `/robots.txt` da 404 (sin reglas). *Items:* 1 por lectura (lect.; estado 1), 1 disco en web, 1 solo (disc.). *Solapes:* no medido, pero Burning Minds/Art of Melody y UCR cubren el mismo nicho. *Fragilidad:* alta; el patrón exige fecha, artista y título en tres líneas consecutivas y la página mezcla «COMING IN JUNE», «COMING 25th SEPTEMBER» sin año y párrafos de texto libre; vivo: ~36 apariciones de «COMING» y solo 1 acaba como item (el resto son fechas sin año de años pasados o sin título en la línea siguiente; no se midió cuántas son recuperables). *Se pierde:* los anuncios sin año y los «IN JUNE». *Mejora:* mirar si la web tiene feed o `/new.htm` por disco; mientras, usar `If-Modified-Since` (la web lo ofrece) para leerla solo cuando cambie; 1 item por semana no justifica más.

**56 · `hh_mejores` (Heavy Harmonies – Best CDs).** *Publica:* lista anual de discos de hard rock/AOR, un `.cgi` por año (`/cgi-bin/{año}best.cgi`). *Lectura:* HTML, `anios` 2016–actual, patrón `**Artista – Título.**` (negrita). *robots:* **desde la Action da «prohibida»** (lect. 7-dic: «no permite …/2016best.cgi», 0 páginas, 0 items). Vivo desde esta sesión el `robots.txt` (200) permite todo a `*` y prohíbe a ClaudeBot, GPTBot, anthropic-ai y a una lista larga de agentes antiguos, entre ellos `Mozilla`; el proyecto se identifica como «Mozilla/5.0 (compatible; music-release-tracker…)», y `urllib.robotparser` en local dice *permitido* para ese texto con el archivo de hoy. Que desde la Action diga «prohibida» y desde aquí «permitido» sugiere reglas distintas según la IP (hipótesis, sin demostrar); no se prueba más ni se intenta saltar. *Items:* 0; 0 discos. *Fragilidad:* aunque se abriera, `fuentes-y-generos.md` ya dice que 2016–2018 tienen otro formato (desde 2016 se pediría 3 años que dan 0). *Mejora:* ninguna técnica; es una decisión: dejarla `prohibida` (se respeta) y quitar de `desde` 2016–2018.

**57 · `scm_esenciales` (Saving Country Music – Essential Albums).** *Publica:* «Essential Albums» de country, una entrada por año a final de año (la de 2026 todavía da 404 el 8-dic). *Lectura:* HTML WordPress, `anios` 2020–actual, selector `article`, patrón `^**(MOST ESSENTIAL –)?Artista – «Título»**`. *robots:* permite todo salvo `/wp-admin/`; sitemap en `/sitemap.xml` y `/sitemap.rss` (vivo). *Items:* 170 (lect.): 2020→94, 2021→13, 2022→8, 2023→16, 2024→19, 2025→20; 7 páginas, 1 de ellas 404 (2026). *Web:* 17 discos, 0 solos. *Solapes:* alto con `scm_nominados` y con `scm_radar`/`scm_resenas` (mismo medio). *Fragilidad:* la lista de 2020 da 94 items contra 8–20 de los demás años: otro formato (sin medir si son «menciones»); el patrón depende de `«»` (cursiva) y `**` (negrita) con el guion largo `–`; si el medio pasa a guion corto o a `<h3>`, 0 items. *Se pierde:* los años 2021–2022 con solo 13 y 8 (una lista «Essential» de 8 es sospechosa; sin medir). *Relectura:* 1 vez al año de publicación, se lee cada ejecución. *Mejora:* usar `/sitemap.xml` para descubrir la dirección del año en vez de la plantilla fija; no pedir la URL del año en curso antes del 1-dic.

**58 · `scm_nominados` (SCM – Album of the Year nominees).** *Publica:* nominados al «álbum del año» (un artículo por año, finales de año). *Lectura:* igual que la anterior, patrón `^**Artista – «Título»**` sin el prefijo. *Items:* 36 (lect.): 2025→15, 2026→21; **5 de las 7 URLs (2020–2024) dan 404 en cada ejecución** (la dirección con ese patrón no existe antes de 2025; sin medir si hay otra). *Web:* 34 discos, 2 solos. *Fragilidad:* la de 2026 ya está publicada y leída (21), mientras `scm_esenciales` 2026 aún no: señal de que los nominados salen antes. *Mejora:* `desde: 2025` (quita 5 peticiones inútiles por ejecución) o descubrir URLs por sitemap.

**59 · `holler_mejores` (Holler – Best Country Music Albums).** *Publica:* lista anual de country (`/lists/essentials/best-country-music-albums-{año}/`). *Lectura:* HTML, patrón sobre `<h2-h4>` convertido a `##`: `^#+ (n.)? Artista - Título$`. *robots:* `Allow: /`, `Disallow: /search*`; sitemap y RSS en `/feed/rss.xml` (vivo). *Items:* 25 (lect.), solo 2025; 2024 y 2026 dan 404. *Web:* 25 discos (todos), 1 solo. *Fragilidad:* media; el título del encabezado debe llevar `-` o `–` entre artista y título; un álbum con guion en el título parte mal (sin medir cuántos). *Mejora:* `desde: 2025`; el RSS de la web sirve para saber cuándo sale la edición 2026.

**60 · `countryuniverse_mejores` (Country Universe – The Forty Best Country Albums).** *Publica:* 40 mejores discos de country, una entrada al año (31-ene-2026 para los de 2025), **URL fija escrita a mano** (`anio_escrito`). *Lectura:* HTML, selector `article`, patrón `^**Artista**\n«Título»`. *robots:* permite todo salvo `/wp-admin/`, `/wp-includes/`. *Items:* **10 de 40** (lect.), 8 en web, 0 solos. *Fragilidad:* **perdemos 30 de los 40 con estado «ok»**; causa sin diagnosticar (la petición viva falló desde esta sesión): probablemente solo los diez primeros llevan el formato `**Artista**\n«Título»` y el resto otra marca. *Mejora:* diagnosticar con la página guardada; descubrir la URL de cada año con el sitemap de WordPress en vez de editarla a mano.

**61 · `rushonrock_mejores` (Rush On Rock – best melodic rock albums).** *Publica:* lista anual (21-dic-2025 para 2025), URL fija a mano. *Lectura:* patrón `^## n. Artista – «Título»`, con `puesto`. *robots:* permite todo salvo `/wp-admin/`. *Items:* 10 (lect.), 10 en web, 0 solos. *Fragilidad:* el medio titula «the best melodic rock albums»: no sabemos si son 10 o más; sin medir. *Mejora:* igual que 60 (sitemap).

**62 · `louder_mejores` (Classic Rock/Louder – 50 best rock albums).** *Publica:* 50 mejores discos de rock del año, una página por año (`classic-rock-50-best-albums-{año}`; 2026 aún 404). *Lectura:* patrón `^**Artista - Título (Sello)**`. *robots:* permite casi todo (`Disallow` de rutas técnicas). *Items:* **34 de 50** (lect.; 2 páginas, 1 de ellas 404), 32 en web, 0 solos. *Fragilidad:* faltan 16 con estado ok: el patrón no admite títulos con paréntesis (`[^*\n(]`) ni guiones largos ni sello vacío (sin medir cuáles). *Mejora:* reescribir con regex tolerante y medir contra el número 50.

**63 · `grtr_mejores` (Get Ready to ROCK! – Reviewer Selections).** *Publica:* selecciones de los reseñadores, una entrada de blog por año (`?p=105829`, número de entrada, **URL fija**). *Lectura:* patrón con mayúsculas: `^Reseñador: **ARTISTA Título**`. *robots:* `Disallow:` vacío; sitemap en `/blog/sitemap.xml` (vivo). *Items:* 5 (lect.), 5 en web, 0 solos. *Fragilidad:* muy alta; depende de que el nombre del artista esté en MAYÚSCULAS y el título en minúsculas. *Mejora:* descubrir la entrada del año por sitemap; probar un patrón menos rígido.

**64 · `paste_mejores` (Paste – The 50 best albums).** *Estado:* **bloqueada** (`cf-mitigated: challenge`, Cloudflare; lect. 7-dic, 0 items). Su `robots.txt` además prohíbe `anthropic-ai`, `GPTBot` y `ChatGPT-User`. Regla del proyecto: parar y no saltarlo. *Efecto:* una petición por ejecución que acaba en bloqueo y marca el host `hosts_bloqueados`. *Mejora:* apagar (`activa: false`, con el motivo) y comprobar una vez al mes con una sonda; así no consume la ejecución ni ensucia `validar`.

**65 · `bpm_mejores` (Beats Per Minute – Top 50 albums).** *Publica:* top 50 del año (2026 aún 404). *Lectura:* dos patrones sobre encabezados `## n.` + `## Artista – «Título»`, con `puesto`. *robots:* permite todo salvo `/wp-admin/`, `/wp-includes/`, plugins. *Items:* 48 de 50 (lect.), 40 en web, 0 solos. *Fragilidad:* 2 de 50 no se leen (sin diagnosticar). *Mejora:* medir cuáles y ajustar el segundo patrón.

**66 · `yearendlists` (Year End Lists – agregador de listas de discos del año: Mojo, Uncut, Decibel, AllMusic, Clash…).** Ficha profunda más abajo («Servicios no listados como fuente… yearendlists»).

**67 · `shfl` (Shfl – selección de músicos y críticos).** *Publica:* discos elegidos por músicos y críticos, página `/year/{año}`. *Lectura:* HTML con enlaces, patrón `⟦…/album/…⟧Título\nArtista`. *robots:* permite `/`; prohíbe `/list/`, `/lists/`, `/best-of`, `/search`; las rutas `/year/` y `/album/` no están prohibidas. *Items:* 40 (lect.): 20 de 2025 y 20 de 2026; 32 en web, 0 solos. *Fragilidad:* media (depende de que cada álbum sea un enlace `/album/`). *Cadencia:* es una selección, se actualiza a lo largo del año (sin medir cuándo). *Mejora:* `sitemap.xml` (lo anuncia el robots) para ver fechas de cambio y no releer si no cambió.

**68–72 · `rmr_blues`, `rmr_country`, `rmr_folk`, `rmr_bluegrass`, `rmr_bluesrock` (Roots Music Report – Top Album Chart del año).** *Publican:* ranking anual de 50 discos por género a partir de las listas de las radios que informan; `hasta: anterior` = solo años cerrados (hoy 2025; 2026 en enero). *Lectura:* página `print_chart/.../yearly/{año}` convertida a celdas `|`, patrón `puesto | título | artista | sello | género`. *robots:* `/charts/` permitido expresamente («we allow /articles/, /bands/, /charts/»). *Items (lect.):* 50 cada una; *web:* blues 35, country 23, folk 17, bluegrass 22, blues-rock 23 discos; *solos:* 0, 0, 0, 1, 3. *Solapes:* `rmr_bluegrass` y `rmr_country` marcadas ambas «country» comparten discos; `rmr_blues` y `rmr_bluesrock` también (sin medir el cruce). *Fragilidad:* media; la última columna `género` falta en `rmr_bluesrock` (el patrón es distinto). *Pierde:* un ranking de año cerrado llega 1 vez al año, **no sirve como detector de novedades**; las listas semanales/mensuales del mismo sitio (`/charts/` está permitido) no se han probado (sin medir si existen con esa ruta). *Mejora:* probar las listas mensuales de `print_chart` como señal de lanzamientos recientes.

**73 · `rushonrock_blues` (Rush On Rock – best blues albums).** Igual que 61: URL fija (10-ene-2026), 10 items (lect.), 6 en web, 2 solos; dos patrones (con y sin `##`). Mismas mejoras.

**74 · `synthpopfanatic_mejores` (Synthpop Fanatic – 25 best synthpop albums).** *Publica:* top 25 anual (enero). *Lectura:* patrón multilínea `^NN\nArtista\nTítulo\n`. *robots:* `Disallow:` vacío; sitemap `sitemap_index.xml`. *Items:* 25 de 25 (lect.), 22 en web, 1 solo; 2026 da 404. *Fragilidad:* media-alta: depende de que cada ficha sea tres líneas seguidas sin línea intermedia (un «Label:» entre medias rompe todo).

**75 · `postpunk_mejores` (Post-Punk.com – The best of the year).** *Publica:* lista anual (enero). *Lectura:* patrón `^\d{1,2}\. Artista – Título$`. *robots:* `Disallow:` vacío; sitemap `sitemap_index.xml`. *Items:* 35 (lect.), 24 en web, 0 solos; 2026 da 404. *Fragilidad:* el patrón admite hasta dos cifras; si la lista pasa a 3 cifras o cambia de guion, se pierde sin aviso.

**76 · `bandcamp` (sonda, rol `sonda`).** *Qué hace:* una petición sin caché a `newwestrecords.bandcamp.com/music`; devuelve 0 items a propósito, solo guarda «responde HTTP 200» (estado ok, lect. 6-dic). *Coste:* 1 petición cada ejecución. Sirve para que `validar` avise cuando Bandcamp bloquee. Sin medir hoy (regla: ≤1 petición cada 4 s).

#### Listados y reseñas

**77 · `ucr_lanzamientos` (Ultimate Classic Rock – New Music Releases, calendario anual).** *Publica:* **una sola página por año** con el calendario completo de lanzamientos de rock y metal (662 KB; `dateModified` 7-dic; vivo). *Lectura:* HTML, recorta desde «Who's Releasing New Rock Records», `cabecera_fecha` = «Jan 2» etc., patrón `Artista, Título (extra)`; `excluir` quita libros, DVD, reediciones, box. *robots:* permite casi todo; **`Crawl-delay` solo para WOXABot**; sitemap oficial. *Items:* 686 (lect.): 658 pares únicos, fechas 2-ene a 18-dic-2026. *Web:* 280 discos, **145 solos** (la mayor aportación única del tramo de listados). *Solapes:* con Wikipedia, MusicBrainz y Deezer; 135 ya están en otras. *Fragilidad:* media; `texto.desde` es el literal «Who's Releasing New Rock Records»: si cambia el entradilla, se lee la página desde el principio (más basura) o no se lee nada; `fecha` sin año se completa con `anio_desde_url`. *Relectura:* cada cuánto cambia: sin medir (solo se sabe que se modificó el 7-dic); se lee en cada ejecución diaria. *Se pierde:* el año 2027 no se pide hasta que exista (`hasta: actual`); en diciembre ya anuncian lanzamientos de enero y no se leen. *Mejora:* pedir también `{año+1}` si la fecha es ≥ 1-nov; `If-Modified-Since`/`ETag` (no devuelve cabecera `ETag` en vivo: la comprobación sería por `dateModified` del JSON-LD).

**78 · `burningminds_aor` (Burning Minds / Art of Melody Music – lanzamientos).** *Publica:* ficha de lanzamientos de su sello (AOR/melodic rock/westcoast): «Artista - Título\nRelease date: dd-mm-aaaa». *Lectura:* HTML, `dia_primero: true`, una URL. *robots:* `/robots.txt` devuelve una página HTML (no hay reglas; el lector lo trata como sin restricciones). *Items:* 4 (lect.; fechas 30-ene-2026 a 22-ene-2027), 4 en web, 3 solos. *Fragilidad:* vivo no medible hoy (la conexión falló); lo guardado dice que la página enseña pocos discos. *Mejora:* mirar si hay lista histórica o RSS; con 4 items por carga, relectura semanal basta.

**79 · `beatsperminute` (BPM – reseñas, RSS).** *Publica:* ~30 entradas cada 6 semanas en el feed (vivo: 30 `<item>` entre 20-oct y 4-dic); solo «Album Review: …» interesan (355 de unas 900 entradas leídas (30 páginas × 30, estimado)). *Lectura:* RSS `…/feed/?paged=2…40`; filtro `^Album Review`; patrón `Artista – Título`; se corta cuando la página entera es anterior a `desde`. *robots:* permite todo salvo admin/plugins. *Items:* 355 (lect., 30 páginas, desde 15-oct-2024) / 41 (estado, incremental). *Web:* 251 discos, 13 solos. *Fragilidad:* alta en el patrón (títulos con «Various Artists» o con «&» / paréntesis, p. ej. «Original Motion Picture Score» se incluye; no se filtran bandas sonoras). **`www.beatsperminute.com` responde 301 a `beatsperminute.com`**: cada una de las ~30 páginas son 2 peticiones y dos «hosts» distintos para el candado. *Soporte HTTP:* `ETag` y `Last-Modified` (vivo), sin usar. *Mejora:* URL final sin `www`; condicional por `If-None-Match`; probar el feed por categoría de reseñas (`/category/reviews/feed/`; sin probar).

**80 · `folkandtumble` (Folk and Tumble – reseñas folk/americana/blues, RSS).** **Hallazgo: el dominio está suspendido hoy.** Vivo 12-dic: `GET /robots.txt` y el feed devuelven `302 → /cgi-sys/suspendedpage.cgi` (página de cuenta suspendida de cPanel). La lectura del 8-dic (18 items, 2026-09-09 a 2026-12-08) **está en la caché y por eso sigue figurando «ok»**; estado 18 items (lect.), 15 discos en web, 2 solos. *Efecto:* la fuente dejará de aportar y el sistema no se entera hasta que caduquen las lecturas guardadas. *Mejora:* apagar la fuente y detectar una redirección a `suspendedpage` o a otro dominio como estado «caída».

**81 · `folking` (Folking.com – reseñas folk, RSS).** *Publica:* ~1 reseña cada 2–3 días. **Su feed solo trae 1 entrada por página** (vivo: `/feed/` 1 `<item>`, fecha 9-dic; `?paged=2` otra, 7-dic), así que 40 páginas = 40 peticiones = 40 entradas, 36 de ellas reseñas (lect.: 36 items, desde 6-oct-2026 solamente; la ventana pide desde 2025-01). *robots:* permite todo salvo `wp-admin` y rutas de calendario. `www.folking.com` responde 301 a `folking.com`. *Web:* 21 discos, 5 solos. *Se pierde:* todo lo anterior al 6-oct-2026 (el RSS no llega). *Mejora medida:* **la API REST de WordPress responde** (`/wp-json/wp/v2/posts?per_page=100`, vivo: 100 entradas en 1 petición, desde 6-jul-2026): 1 petición en lugar de 40 y más historia (`?page=2…` para atrás; `?after=` para incremental).

### Servicios más grandes (los que dan más items): ficha profunda

**Aviso de cifras.** `docs/arquitectura.md` §8 dice 77.563 items, de ellos 32.797 de `yearendlists`, 11.001 de `radar_deezer` y 8.364 de `radar_musicbrainz` (carga #96, que **no está en la rama `datos`**). Las lecturas guardadas que sí pude medir suman **50.249 items** (6–8 dic): `yearendlists` 14.213, `radar_deezer` 10.767, `radar_musicbrainz` 3.200, `wikipedia` 1.793, `radar_listenbrainz` 469. La diferencia de `yearendlists` (18.584 items = 57 %) tiene explicación medible, más abajo; la de los radares (sin medir) es otra carga con otra ventana.

**`radar_deezer` (fuente 49; 10.767 items → 10.666 pares únicos → 8.050 discos en web, 2.108 solos).**
- *Qué publica:* discografía de cada artista (`/artist/{id}/albums?limit=50`), por artista conocido y por «vecinos» (artistas relacionados que salen en ≥2 de los nuestros).
- *Cómo se lee:* `leer_radar_deezer` (`radar.py`), API JSON pública sin clave; identifica el artista por nombre normalizado (`/search/artist?limit=5`, solo si hay un único candidato exacto), guarda `ids` y `relacionados` en `data/cache/radar_deezer.json` (7.620 nombres, 6.546 con id: **1.074 sin id por homónimos, 14 %**), y se queda con `record_type == album` en la ventana.
- *robots:* `api.deezer.com/robots.txt` = `Disallow: /*` (solo permite `/robots.txt` y `/status.txt`); el proyecto la trata como API documentada (`apis_documentadas`, `developers.deezer.com`). Es un **riesgo de términos a decidir**, no técnico: la regla del usuario es «respetar robots.txt»; hoy se salta por la excepción de APIs.
- *Carga:* 10.348 peticiones por lectura (lect., `paginas`): 4.428 artistas propios + 6.000 vecinos (tope `vecinos.max: 6000` alcanzado: es el techo). Latencia medida vivo: **0,28–0,34 s por petición**; con el candado de 0,25 s entre inicios, **una fuente en serie rinde ~3,4 peticiones/s → ~50 min** (10.348 × 0,3 s) en una lectura que ocupa un solo hilo (de los 6 de `hilos_fuentes`). *¿Por qué en serie?* porque todo está dentro de **una sola fuente**: `hilos_fuentes` reparte *fuentes distintas*, no peticiones dentro de una (`recoger.py:194`), y `leer_radar_deezer` hace un `for` normal; en MusicBrainz sí se paraleliza dentro de la fuente (`hilos: 4` en `leer_radar`). Como el candado impone 0,25 s por host, paralelizar con 4 hilos solo ahorraría la latencia (~15 %, 50→43 min); **para ganar de verdad hay que bajar el intervalo**: el límite publicado es 50 peticiones/5 s (10/s), el proyecto usa 4/s; a 0,12 s con 4 hilos serían ~21 min (sin medir en vivo con carga).
- *Rendimiento por petición (medido cruzando con `discos.json` por artista+título normalizados):* artistas propios 9.172 items → 6.211 en web (1.568 solos); **vecinos 1.595 items (1.014 artistas) → solo 155 en web (88 solos) con 6.000 peticiones = 58 % del gasto de la fuente**. Cada disco que solo aporta un vecino cuesta ~68 peticiones (6.000 / 88), frente a ~0,7 por disco en web de un artista propio (4.428 / 6.211); nombres de interés tomados del estado de hoy, por lo que es aproximado.
- *Se pierde:* `limit=50` sin paginar: 2 artistas tienen exactamente 50 items en la lectura (`Felt`, `Phyllomedusa`) y 3 ≥ 40: **hay artistas truncados** (sin medir cuántos más con >50 álbumes: Deezer no ordena por fecha; vivo: el artista de prueba con id 27 devolvió 38 álbumes en orden no cronológico). Las lecturas con 50 items se deberían repetir con `index=50`. Los 1.074 homónimos sin id no se resuelven. `tipo` solo «album»: EP y sencillos se ignoran por diseño.
- *Relectura:* `relacionados` se refresca cada 30 días, pero todos se rellenaron entre el 4 y el 8-dic (2.782 el 4-dic, 2.170 el 7-dic…): **vuelven a caducar en oleada** el 3–7 de enero (4.428 peticiones extra de golpe).
- *Solapes:* con MusicBrainz y ListenBrainz en discos de artistas conocidos (5.520 discos de la web tienen 1 sola fuente; 2.108 de ellos son de Deezer).
- *Mejoras:* paginar artistas con 50; paralelizar (bajar el intervalo a lo permitido); `/editorial/{genre}/releases` y `/chart` de Deezer como lista general (sin probar); no pedir vecinos si ya hay discos por artista; escalonar el refresco de `relacionados`.

**`radar_musicbrainz` (fuente 47; 3.200 items → 3.196 pares → 6.453 discos con la etiqueta en `fuentes`; 940 solos).**
- *Qué es:* lanzamientos de `release-group` con `firstreleasedate` en la ventana (consulta Lucene `firstreleasedate:[a TO b] AND primarytype:album`), troceados por meses y partidos por la mitad si superan el tope de 500.
- *Lectura:* `leer_radar` (`radar.py`), API JSON; filtro: artista con id/nombre de géneros nuestros o `etiquetas_disco` (synthwave…); 4 hilos pero el candado de MusicBrainz (1,1 s) lo limita.
- *Carga:* 31 tramos mensuales (lect.), ~3.200 items y «4.608 artistas por id y 4.900 por nombre»; estado: 502 consultas MusicBrainz de todo el sistema en la lectura incremental. Peticiones reales del radar: sin medir (`paginas` cuenta tramos, no peticiones).
- *Aviso de medición:* 6.453 discos llevan `radar_musicbrainz` pero solo 2.495 tienen su `mbid` entre los 3.200 items guardados: los otros 3.958 la llevan por otra carga u otra vía (sin diagnosticar), así que los «940 solos» no son una medida limpia del aporte.
- *Pierde:* el filtro por artista conocido deja fuera artistas nuevos sin etiquetas (documentado en el docstring: de 100 álbumes de synthwave solo 5 estaban); la mejora ya aplicada `etiquetas_disco` solo cubre synthwave. *Mejora:* el volcado JSON de `release-group` (propuesto en §8) en vez de 31+ consultas con tope de 500; filtro por etiqueta del disco para todos los géneros de la taxonomía, no solo los 8 de synthwave.

**`radar_listenbrainz` (fuente 48; 469 items → 468 pares → 374 discos, 71 solos).**
- *Qué es:* `GET api.listenbrainz.org/1/explore/fresh-releases/?release_date=…&days=7&past=true&future=…&sort=release_date`, una petición por semana de `-28` a `+90` días: 16 peticiones. `robots.txt` = 410 (sin reglas); es API documentada. Límite medido vivo: 30 peticiones por ventana (`x-ratelimit-limit: 30`); el proyecto usa 1 s entre peticiones.
- *Medido vivo:* una semana trae **1.189 lanzamientos (515 KB, 2 s)**; con `days=90` una sola respuesta trae 38.720 (16,7 MB, 2,4 s) — o sea que el filtro (`release_tags`/artistas conocidos) se hace en el cliente: de unos 19.000 lanzamientos de 16 semanas (estimado: 1.189 × 16) se guardan 469 (≈2,5 %). `cache-control: s-maxage=300`.
- *Se pierde:* lo que no lleva etiqueta de género de nuestra taxonomía en `release_tags` y cuyo artista no conocemos. *Mejora:* ninguna para el filtrado en origen (la API no filtra por etiqueta); sí leer menos: `days=7` de las semanas ya leídas no cambia mucho; 16 MB por lectura es el coste.

**`wikipedia` (fuente 27; 1.793 items → 1.792 pares → 2.399 discos, 169 solos).**
- *Qué publica:* las páginas «List of {año} albums» (por año o por mitades); `leer_texto`, selector `.mw-parser-output`, `cabecera_fecha` por mes, patrón `Artista | «Título» | Género | Sello`. *robots:* la API `w/api.php` está en `apis_documentadas`; las páginas HTML no; las lee con el candado por defecto (2 s).
- *Items:* 6 páginas (lect.): las páginas 2025 y 2027 en dos mitades dan 404 (el año 2025 es de una sola página). *Web:* 2.399 discos llevan la etiqueta (más que items: llegan de cargas previas con más años). *Fragilidad:* alta; la tabla depende de columnas fijas; si Wikipedia reordena columnas o añade «Notas», 0 items. Wikipedia ofrece `action=parse&prop=wikitext` y `ETag`: sin probar. Tiene otra ficha en F.2; aquí solo las cifras medidas.

**`yearendlists` (fuente 66; 14.213 items → 4.315 pares únicos → 572 discos en web, 20 solos).**
- *Qué publica:* agregador con ~400 listas de «mejores discos» de medios (Mojo, Uncut, Decibel, AllMusic, Clash, Aquarium Drunkard…); cada lista tiene su propia ficha con enlaces `/artists/<slug>-<uuid>` y `/albums/<slug>-<uuid>`.
- *Cómo se lee:* `leer_texto` + `detalle` (`lista_por_item`): índice por año `category/{año}-albums` (+ `/page/n` hasta 8), 64 peticiones; después abre **cada lista** (tope `max: 1100`) y saca `artista`/`título` por los enlaces de la ficha. *robots:* `Disallow: /search`; nada contra el resto. *Tiempo:* si se abrieran 400 listas a 2 s, ~13 min solo de listas ya cerradas.
- *Reparto:* 400 listas distintas, 35,5 items por lista de media (máx. 213: «Aquarium Drunkard: 2022 Year in Review»). **Los 14.213 items son solo de los años 2019–2022** (3.102, 3.875, 3.824, 3.412). **No hay ni una lista de 2023, 2024, 2025 ni 2026** en la lectura guardada, aunque el índice de esos años tiene 2–6 páginas (detalle: solo 404 a partir de las páginas 3–8). Los 572 discos de la web con esta fuente son **todos de 2026**: llegan de una carga anterior (#96, 32.797 items) y se mantienen por fusión; la lectura actual ya no los refresca. Pares repetidos: 1.110 aparecen en ≥3 listas (Fiona Apple *Fetch the Bolt Cutters* 77 listas); es información útil («coincidencia de críticos») y barata.
- *¿Por qué 14.213 items para 4.315 discos?* Cada lista cuenta por separado (`lista_por_item`): el mismo disco sale tantas veces como listas lo incluyan (media 3,3 por par). No es duplicado, es señal; pero todo lo leído es de listas de 2019–2022, fuera de la ventana (2025–2027).
- *Fragilidad (vivo, 12-dic):* **las páginas HTML `category/{año}-albums` y `/page/n` devuelven hoy una página idéntica para cualquier año** (28 listas de 2026 de cine, series y libros; ninguna de álbumes; con y sin el User-Agent del proyecto). El lector ya no encuentra tarjetas de álbumes: es la explicación más probable de las listas 2023–2026 perdidas, aunque el 6-dic había páginas 2019–2022 válidas (sin diagnosticar cuándo cambió). En cambio **sí funcionan el RSS por categoría** `category/{año}-albums.rss` (50 items, `ETag` débil, vivo, fechas desde 17-dic-2025 hasta 17-jul-2026 para 2025) **y la ficha de lista** (`/2025/robert-christgau-dean-s-list-2025`: 66 enlaces `/albums/`, formato igual al esperado por el patrón de `detalle`).
- *Dato nuevo:* cada álbum de la ficha va como `/albums/<slug>-<uuid>`; el uuid podría ser el id de MusicBrainz del álbum (mis dos consultas a MusicBrainz dieron 404 como `release-group` y 503 de saturación para `release`; sin confirmar). Si lo fuera, ahorraría la búsqueda del disco en MusicBrainz.

**Servicios con robots y términos (resumen):** Deezer `Disallow: /*` (riesgo); MusicBrainz API documentada (≤1 petición/s, UA con contacto); ListenBrainz sin robots (410), límite 30 por ventana; Wikipedia HTML con candado de 2 s; yearendlists `Disallow: /search`.

### Tabla resumen de F.3

| Fuente | Items (lect.) | Discos en web / solos | Riesgo | Acción principal |
|---|---:|---:|---|---|
| escape | 1 | 1 / 1 | Alto (patrón rígido) | revisar patrón; `If-Modified-Since` |
| hh_mejores | 0 | 0 / 0 | Prohibida por robots en la Action | dejarla; quitar 2016–2018 |
| scm_esenciales | 170 | 17 / 0 | Medio (2020 = 94 items) | revisar 2020; sitemap |
| scm_nominados | 36 | 34 / 2 | Bajo; 5 404 por carga | `desde: 2025` |
| holler_mejores | 25 | 25 / 1 | Bajo; 2 404 | `desde: 2025` |
| countryuniverse_mejores | 10 | 8 / 0 | **Alto: 10 de 40** | diagnosticar; sitemap |
| rushonrock_mejores | 10 | 10 / 0 | Medio (URL a mano) | sitemap |
| louder_mejores | 34 | 32 / 0 | **Alto: 34 de 50** | regex tolerante |
| grtr_mejores | 5 | 5 / 0 | Alto (URL a mano + mayúsculas) | sitemap |
| paste_mejores | 0 | 0 / 0 | Bloqueada (Cloudflare) | apagar + sonda mensual |
| bpm_mejores | 48 | 40 / 0 | Bajo (48 de 50) | medir 2 que faltan |
| yearendlists | 14.213 | 572 / 20 | **Alto: sin listas 2023–2026; HTML índice roto hoy** | pasar a RSS por categoría |
| shfl | 40 | 32 / 0 | Medio | sitemap |
| rmr ×5 | 250 | 120 / 4 | Bajo (anual, no novedades) | probar listas mensuales |
| rushonrock_blues | 10 | 6 / 2 | Medio (URL a mano) | sitemap |
| synthpopfanatic_mejores | 25 | 22 / 1 | Medio | `desde` correcto |
| postpunk_mejores | 35 | 24 / 0 | Medio | revisar patrón |
| bandcamp (sonda) | 0 | 0 / 0 | n/a | mantener |
| ucr_lanzamientos | 686 | 280 / 145 | Medio (`texto.desde`) | pedir año+1 en nov-dic |
| burningminds_aor | 4 | 4 / 3 | Medio (sin medir hoy) | revisar página |
| beatsperminute | 355 | 251 / 13 | Medio; 301 www | URL final; ETag |
| folkandtumble | 18 | 15 / 2 | **Dominio suspendido** | apagar; detectar «caída» |
| folking | 36 | 21 / 5 | **Alto: 1 entrada por página** | API REST de WordPress |
| radar_deezer | 10.767 | 8.050 / 2.108 | Medio (robots `Disallow: /*`; truncado a 50) | paralelizar + paginar |
| radar_musicbrainz | 3.200 | 6.453* / 940* | Medio (tope 500) | volcado JSON |
| radar_listenbrainz | 469 | 374 / 71 | Bajo | ninguna |
| wikipedia | 1.793 | 2.399 / 169 | Medio (columnas fijas) | probar `wikitext` |

\* La etiqueta de MusicBrainz también viene de cargas anteriores (ver ficha).

### Tareas propuestas F.3 (una por cambio; esfuerzo en pasos = cambios con pruebas)

Los identificadores son provisionales (`N9.81-F3-nn`). Prioridad: P0 = pérdida de datos hoy; P1 = fiabilidad o tiempo; P2 = mejora.

1. **F3-01 (P0) Apagar `folkandtumble`.** Qué: `activa: false` con el motivo (dominio suspendido, 12-dic). Por qué: sigue «ok» con la lectura guardada y dejará de aportar sin avisar. Validación: `python -m scraper.validar` sin esa fuente; prueba de que ninguna fuente activa responde 302 a `suspendedpage`. Esfuerzo: 1 paso.
2. **F3-02 (P0) Estado «caída» para dominio suspendido o redirigido.** Qué: en `http.py`/`leer_fuente`, tratar un 3xx hacia `cgi-sys/suspendedpage.cgi` u otro dominio como `error`, y no reutilizar la lectura guardada cuando una fuente que antes daba items ahora está caída. Validación: prueba unitaria con respuesta simulada. Esfuerzo: 2 pasos.
3. **F3-03 (P0) `yearendlists`: leer por RSS de categoría.** Qué: sustituir las 64 páginas HTML por `category/{año}-albums.rss` (50 items, `ETag`) y abrir solo las fichas de lista nuevas. Por qué: el HTML índice devuelve hoy una página genérica de cine y no hay listas de 2023–2026 en la lectura. Validación: items de 2025 y 2026 > 0 en la lectura; test con una muestra del RSS guardada. Esfuerzo: 3 pasos.
4. **F3-04 (P0) `yearendlists`: alerta de caída de items.** Qué: `validar` compara items con la lectura anterior y avisa si bajan >30 % o si faltan años de la ventana. Por qué: se perdió el 57 % sin ningún aviso. Validación: prueba con lecturas simuladas. Esfuerzo: 2 pasos.
5. **F3-05 (P1) `yearendlists`: caché permanente de listas cerradas.** Qué: guardar la lista de un año pasado una vez y no volver a abrirla (400 peticiones de ~2 s evitadas por lectura). Validación: segunda lectura sin peticiones a esas URLs. Esfuerzo: 2 pasos.
6. **F3-06 (P1) `yearendlists`: limitar años a la ventana + 1 año de contexto.** Qué: `desde: ventana` en vez de 2019 (82 % de los items son de 2019–2022, fuera de ventana). Por qué: tiempo; valor para «Lo mejor del año» por decidir. Validación: `listas_anuales.json` conserva los años históricos que ya tenga (no borra). Esfuerzo: 1 paso.
7. **F3-07 (P2) `yearendlists`: aprovechar el uuid de `/albums/`.** Qué: guardar `/albums/<slug>-<uuid>` como candidato de `mbid` tras comprobar con una muestra de 20 si es id de MusicBrainz. Por qué: ahorra búsquedas de MusicBrainz. Validación: porcentaje de aciertos medido y guardado en un test. Esfuerzo: 2 pasos.
8. **F3-08 (P2) `yearendlists`: usar la señal «número de listas».** Qué: guardar el nº de listas por disco (1.110 pares en ≥3 listas) como campo de popularidad. Validación: `validar` comprueba que se rellena. Esfuerzo: 2 pasos.
9. **F3-09 (P0) `folking`: leer por la API REST de WordPress.** Qué: `/wp-json/wp/v2/posts?per_page=100&after=<fecha>` en lugar de 40 páginas de RSS de 1 entrada. Por qué: 1 petición contra 40; hoy solo llega al 6-oct-2026 y la ventana pide desde 2025. Validación: items desde 2025-01 > los 36 actuales. Esfuerzo: 3 pasos (lector JSON genérico para WordPress, que también sirve a otras revistas).
10. **F3-10 (P1) `folking` y `beatsperminute`: URL final sin `www`.** Qué: cambiar a `folking.com` y `beatsperminute.com` (301 hoy). Por qué: cada página son 2 peticiones y 2 candados. Validación: `estado_fuentes` sin redirecciones. Esfuerzo: 1 paso cada una (2 en total).
11. **F3-11 (P1) Peticiones condicionales (`ETag`/`If-Modified-Since`) en `http.py`.** Qué: guardar `ETag`/`Last-Modified` por URL y enviar `If-None-Match`; si es 304 reutilizar. Por qué: ninguna fuente lo usa; `beatsperminute`, `escape`, `yearendlists.rss` y `folking` lo ofrecen (vivo). Validación: test con servidor simulado. Esfuerzo: 3 pasos.
12. **F3-12 (P1) Cachear los 404 de años aún no publicados.** Qué: guardar el 404 de una URL de año 7 días. Por qué: 36 peticiones 404 por lectura en este tramo. Validación: segunda lectura sin repetirlas. Esfuerzo: 1 paso.
13. **F3-13 (P1) `scm_nominados`: `desde: 2025`.** Qué: quitar 2020–2024 (404). Validación: 0 404 en `detalle`. Esfuerzo: 1 paso.
14. **F3-14 (P1) `holler_mejores`: `desde: 2025`.** Mismo cambio; 2 peticiones 404 menos. Esfuerzo: 1 paso.
15. **F3-15 (P1) `scm_esenciales`: revisar el año 2020 (94 items) y no pedir 2026 antes del 1-dic.** Validación: máximo 25 items por año en `validar` o se justifica. Esfuerzo: 2 pasos.
16. **F3-16 (P0) `countryuniverse_mejores`: leer los 40.** Qué: diagnosticar con la página guardada por qué solo salen 10 y ajustar el patrón. Validación: 40 items (el título dice «forty»). Esfuerzo: 2 pasos.
17. **F3-17 (P0) `louder_mejores`: leer los 50.** Qué: regex tolerante (paréntesis, guiones largos). Validación: 50 items. Esfuerzo: 2 pasos.
18. **F3-18 (P1) `bpm_mejores`: recuperar los 2 que faltan.** Validación: 50 items. Esfuerzo: 1 paso.
19. **F3-19 (P1) Validar el tamaño esperado de cada lista.** Qué: campo `esperados:` (50, 40, 25…) en `fuentes.yaml` y comprobación de que se leen ≥90 %. Por qué: estado «ok» con 20 % de los items. Validación: `validar`. Esfuerzo: 2 pasos.
20. **F3-20 (P1) Descubrir la URL anual por sitemap** en `countryuniverse_mejores`, `rushonrock_mejores`, `rushonrock_blues` y `grtr_mejores` (hoy a mano cada año). Qué: opción `descubrir: {sitemap, patron}` en `_urls`. Validación: encuentra la entrada de 2025 sin URL escrita. Esfuerzo: 3 pasos.
21. **F3-21 (P1) `scm_esenciales`, `scm_nominados`, `holler_mejores` y demás con plantilla de año: no pedir el año en curso antes de su mes de publicación.** Qué: `desde_mes` en `paginacion.anios`. Validación: sin 404 del año en curso. Esfuerzo: 1 paso.
22. **F3-22 (P1) `paste_mejores`: apagar y sonda mensual.** Qué: `activa: false` con motivo y una sonda mensual sin saltarse el bloqueo. Validación: `validar` sin «bloqueada» permanente. Esfuerzo: 1 paso.
23. **F3-23 (P2) `hh_mejores`: quitar 2016–2018 y documentar la decisión.** Validación: sin «prohibida» por años que ni dan datos. Esfuerzo: 1 paso.
24. **F3-24 (P2) Comprobar la regla de robots con la «token» del producto.** Qué: probar si `user-agent` «Mozilla/…» contra reglas heredadas (`User-agent: Mozilla`) causa los «prohibida»; decisión del usuario sobre si afinar la comprobación. Validación: informe de qué webs cambian de estado, sin cambiarlas. Esfuerzo: 1 paso (informe) + decisión.
25. **F3-25 (P1) `ucr_lanzamientos`: pedir `{año+1}` desde el 1-nov.** Validación: aparecen items de enero del año siguiente cuando exista la página. Esfuerzo: 1 paso.
26. **F3-26 (P1) `ucr_lanzamientos`: no depender de la frase `texto.desde`.** Qué: cortar por la primera cabecera de mes si la frase no está; avisar. Validación: prueba con la página sin la frase. Esfuerzo: 1 paso.
27. **F3-27 (P2) `escape`: revisar el patrón y usar `If-Modified-Since`.** Validación: items recuperables medidos (1 de ~36 «COMING» hoy). Esfuerzo: 2 pasos.
28. **F3-28 (P2) `burningminds_aor`: medir la página y buscar histórico/RSS.** Validación: items por carga > 4 o justificación. Esfuerzo: 1 paso (cuando la conexión funcione).
29. **F3-29 (P2) `rmr_*`: probar listas mensuales de `print_chart`.** Qué: ver si existen y sirven de señal de lanzamientos recientes. Validación: una muestra guardada y un `lector` nuevo si compensa. Esfuerzo: 2 pasos.
30. **F3-30 (P2) `rmr_bluesrock`: añadir la columna género al patrón.** Validación: `genero` relleno. Esfuerzo: 1 paso.
31. **F3-31 (P2) `shfl`, `synthpopfanatic_mejores`, `postpunk_mejores`: tests con muestra guardada.** Una muestra de la página por fuente en `tests/` y prueba de que el patrón saca N items (detecta el cambio de maquetación antes que la recogida). Esfuerzo: 3 pasos (uno por fuente).
32. **F3-32 (P0) `radar_deezer`: paginar los artistas con 50 álbumes.** Qué: si `len(data) == 50`, pedir `index=50…`. Validación: ningún artista con exactamente 50 items. Esfuerzo: 2 pasos.
33. **F3-33 (P1) `radar_deezer`: paralelizar y bajar el intervalo a lo permitido.** Qué: pool de 4 hilos dentro de la fuente e intervalo 0,12 s (límite 50/5 s). Por qué: ~50 min en serie. Validación: tiempo medido de la lectura, 0 respuestas 429. Esfuerzo: 3 pasos.
34. **F3-34 (P1) `radar_deezer`: no gastar 58 % de las peticiones en vecinos de bajo rendimiento.** Qué: pedir vecinos con ≥3 coincidencias primero y cortar cuando el rendimiento baje; medir cuántos de los 155 vecinos útiles tienen ≥3. Validación: mismo número de discos nuevos con menos peticiones. Esfuerzo: 2 pasos.
35. **F3-35 (P1) `radar_deezer`: escalonar el refresco de `relacionados`.** Qué: caducidad con dispersión (como la de MusicBrainz) para que no vuelvan a caducar 4.428 a la vez. Validación: ninguna ejecución renueva más del 15 %. Esfuerzo: 1 paso.
36. **F3-36 (P1) `radar_deezer`: homónimos.** Qué: resolver los 1.074 artistas sin id con el id de MusicBrainz/Deezer cruzado por un álbum en común. Validación: baja del 14 % medido. Esfuerzo: 2 pasos.
37. **F3-37 (P2) `radar_deezer`: probar `/editorial/{genre}/releases` y `/chart`.** Qué: lista general de novedades por género como alternativa barata. Validación: muestra guardada y discos nuevos medidos. Esfuerzo: 1 paso.
38. **F3-38 (P0) `radar_deezer`: decisión sobre el robots `Disallow: /*`.** Qué: documentar la excepción de APIs en `docs/fuentes-y-generos.md` con la ruta de términos de Deezer, y dejar a `validar` una comprobación de que sigue en `apis_documentadas`. Por qué: la regla del usuario dice respetar `robots.txt`. Validación: test de que el host está declarado. Esfuerzo: 1 paso.
39. **F3-39 (P1) `radar_musicbrainz`: contar peticiones reales y no solo tramos.** Qué: sumar las peticiones de `_paginas` en `res.paginas`. Validación: `estado_fuentes` con cifra real. Esfuerzo: 1 paso.
40. **F3-40 (P1) `radar_musicbrainz`: volcado JSON de release-group.** Qué: leer el volcado en lugar de 31+ consultas con tope de 500 (propuesto en §8). Validación: mismos discos o más con 0 llamadas. Esfuerzo: 4 pasos.
41. **F3-41 (P1) `radar_musicbrainz`: etiquetas de disco para todos los géneros.** Qué: ampliar `etiquetas_disco` más allá de synthwave con los alias de la taxonomía. Validación: discos nuevos medidos en una semana. Esfuerzo: 2 pasos.
42. **F3-42 (P2) Separar el origen real de la etiqueta `radar_musicbrainz`.** Qué: no marcar con esa fuente los discos que solo se enlazan a MusicBrainz por el emparejado (3.958 sin el item en la lectura). Validación: `solo` por fuente coherente con las lecturas. Esfuerzo: 2 pasos.
43. **F3-43 (P2) `radar_listenbrainz`: leer solo las semanas nuevas.** Qué: cachear la respuesta de semanas cerradas (`s-maxage` 300; 515 KB por semana). Validación: la segunda lectura pide 2–3 semanas, no 16. Esfuerzo: 1 paso.
44. **F3-44 (P2) `wikipedia`: no pedir las páginas que dan 404 cada vez** (mitades de 2025 y 2027). Validación: 0 404. Esfuerzo: 1 paso.
45. **F3-45 (P2) `wikipedia`: probar la API de `wikitext`** como alternativa estable a las columnas de la tabla HTML. Validación: mismo número de discos. Esfuerzo: 2 pasos.
46. **F3-46 (P1) Cifras de `docs/arquitectura.md` §8 sin respaldo.** Qué: guardar en `datos` el registro de items por fuente de cada carga completa (77.563, 32.797…), hoy no recuperable. Validación: un fichero por carga. Esfuerzo: 1 paso.
47. **F3-47 (P1) Listas anuales: no releer cada día** lo que se publica una vez al año. Qué: la clave de lectura de `lista_anual` no debe incluir `lectura_desde`; validez 30 días. Validación: segunda ejecución del día no pide esas páginas. Esfuerzo: 1 paso.

<!-- fin F.3 -->


## N9.81-G Capas y lotes de implementación (13-dic-2026)

Las tareas se mantienen **sueltas** en `data/tareas.yaml` (cada una con `capa`, `fase`, `prioridad`, `valida`); se **implementan por lotes**: lo que toca el mismo código o la misma carga va en un solo commit y un solo workflow. Capas: *transversal* (transporte, persistencia, orquestación, configuración, CI), *fase* (lógica de negocio de cada fase), *salida* (informe/web), *calidad* (validación y auditoría). Tabla de tareas abiertas `N9.81-*` por capa y fase (generada con los datos de `tareas.yaml`; las 127 de fuentes F1–F3 cuentan como capa *fase* de `recoger`):

| Fase | transversal | fase | salida | calidad | Total |
|---|---|---|---|---|---|
| todas | 47 | 0 | 0 | 0 | 47 |
| recoger | 0 | 150 | 0 | 0 | 150 |
| enriquecer | 0 | 8 | 0 | 0 | 8 |
| criticas | 0 | 5 | 0 | 0 | 5 |
| busqueda_inversa | 0 | 6 | 0 | 0 | 6 |
| clasificar | 0 | 8 | 0 | 0 | 8 |
| mapear | 0 | 6 | 0 | 0 | 6 |
| artistas | 0 | 12 | 0 | 0 | 12 |
| informe | 0 | 0 | 4 | 0 | 4 |
| portadas | 0 | 0 | 5 | 0 | 5 |
| web | 0 | 0 | 5 | 0 | 5 |
| referencias | 0 | 0 | 4 | 0 | 4 |
| validar | 0 | 0 | 0 | 3 | 3 |
| auditoria | 0 | 0 | 0 | 3 | 3 |
| **Total** | 47 | 195 | 18 | 6 | 266 |

Lotes (en este orden; dentro de cada lote, el orden de `tareas.yaml`; un lote se cierra con Pruebas en verde y, si toca datos, **una sola carga** avisada al usuario):

- **L1 · Transversal P0 (orquestación, persistencia, transporte, robots)** (10): A1, A2, A3, A4, D-D.3.1, D-D.5.2, D-D.7.1-1, D-D.7.1-3, D-D.7.1-4, D-D.7.3-1
- **L2 · Transversal P1–P2 (CI, métricas, configuración, caché)** (37): A5, A7, A16, A17, A19, E1, E5, E11, D-D.3.2, D-D.5.1, D-D.5.4, D-D.7.1-2, D-D.7.1-5, D-D.7.1-8, D-D.7.5-1, D-D.7.5-2, A9, A14, A15, A18, A21, E4, E6, E9, E13, D-D.5.3, D-D.7.1-6, D-D.7.1-7, D-D.7.2-1, D-D.7.2-2, D-D.7.3-2, D-D.7.3-3, D-D.7.4-1, D-D.7.4-2, D-D.7.5-3, D-D.7.6-1, D-D.7.6-2
- **L · Fase recoger** (150): B-R1, B-R2, B-R3, A10, A12, B-R4, B-R5, B-R6, B-R8, B-R10, A11, A6, E2, E3, A22, E3b, E8, E10, E12, B-R7, B-R9, B-R11, B-R12, F2-01, F2-02, F3-01, F3-02, F3-03, F3-04, F3-09, F3-16, F3-17, F3-32, F3-38, F1-01, F1-02, F1-03, F1-04, F1-05, F1-06, F1-07, F1-08, F1-10, F1-09, F1-11, F1-12, F1-13, F1-14, F1-15, F1-16, F1-17, F1-18, F1-19, F1-20, F1-21, F1-22, F1-23, F1-24, F1-25, F1-26, F1-27, F1-28, F1-29, F1-30, F1-31, F1-32, F1-33, F1-34, F1-35, F1-36, F1-37, F1-38, F1-39, F1-40, F1-41, F1-42, F1-43, F1-44, F1-45, F1-46, F1-47, F1-48, F2-03, F2-05, F2-07, F2-08, F2-11, F2-12, F2-13, F2-14, F2-16, F2-17, F2-20, F2-21, F2-22, F2-24, F2-26, F2-28, F2-29, F2-30, F3-05, F3-06, F3-10, F3-11, F3-12, F3-13, F3-14, F3-15, F3-18, F3-19, F3-20, F3-21, F3-22, F3-25, F3-26, F3-33, F3-34, F3-35, F3-36, F3-39, F3-40, F3-41, F3-46, F3-47, F2-04, F2-06, F2-09, F2-10, F2-15, F2-18, F2-19, F2-23, F2-25, F2-27, F2-31, F2-32, F3-07, F3-08, F3-23, F3-24, F3-27, F3-28, F3-29, F3-30, F3-31, F3-37, F3-42, F3-43, F3-44, F3-45
- **L · Fase enriquecer** (8): B-E1, B-E5, A20, B-E2, B-E3, B-E4, B-E6, B-E7
- **L · Fase criticas** (5): B-C1, B-C3, E7, B-C2, B-C4
- **L · Fase busqueda_inversa** (6): B-I1, B-I2, B-I3, B-I4, B-I6, B-I5
- **L · Fase clasificar** (8): C-T-C1, C-T-C3, C-T-C4, C-T-C5, C-T-D1, C-T-C2, C-T-C6, C-T-D2
- **L · Fase mapear** (6): C-T-M1, C-T-M2, C-T-M3, C-T-M4, C-T-M5, C-T-M6
- **L · Fase artistas** (12): C-T-A2, C-T-A6, C-T-A7, A8, C-T-A1, C-T-A3, C-T-A4, C-T-A5, C-T-A11, C-T-A8, C-T-A9, C-T-A10
- **L · Salida (informe, portadas, web, referencias)** (18): D-D.2.1, D-D.1.1, D-D.1.2, D-D.1.3, D-D.2.2, D-D.3.6, D-D.4.1, D-D.1.4, D-D.2.3, D-D.2.4, D-D.2.5, D-D.3.3, D-D.3.4, D-D.3.5, D-D.3.7, D-D.4.2, D-D.4.3, D-D.4.4
- **L · Calidad (validar, auditoría)** (6): D-D.5.5, D-D.6.1, D-D.6.2, A13, D-D.5.6, D-D.6.3

## N9.102-3. Persistencia en un almacén SQLite de un fichero (13-dic-2026)

**Por qué:** el usuario exige persistencia real. Hoy los datos viajan como JSON dentro de git: `candidatos.json` 58 MB (ya partido por mes
por el aviso de 50 MiB de GitHub), `discos.json` 42 MB, cachés de 12–26 MB; 185 MB de JSON en `data/` (26 ficheros), y cada fase lo lee y
lo reescribe entero. **P1 mide si un solo fichero SQLite lo resuelve; P2 deja hecha la capa de acceso (sin conectar las fases: eso es P3+).**

### P1. Medidas con los datos reales de la rama `datos` (ejecutado el 13-dic-2026, Python 3.13, sqlite3 de la biblioteca estándar)

Se importaron discos (13.013), candidatos (18.637), descartados (6.158), las tres cachés grandes (MusicBrainz 38.291 claves, etiquetas extra
54.385, Bandcamp 6.030), cachés de artistas y críticas, `artistas.json` (8.118), popularidad, fama, listas anuales y universo (como
espacios de la tabla `cache`; discos/candidatos/descartados como JSON por fila).

| Medida | JSON actual | Almacén SQLite |
|---|---|---|
| Tamaño bruto | 185 MB (JSON con sangría, 26 ficheros) | **247 MB** (un fichero; JSON compacto + índices) |
| Comprimido zstd nivel 3 | — | **41,6 MB** (0,2 s; descomprimir 0,26 s) |
| Comprimido zstd nivel 19 | — | **32,0 MB** (37 s; descomprimir 0,38 s) |
| Comprimido gzip 6 (para comparar) | — | 46,1 MB (3,4 s) |
| Importar todo desde los JSON | — | 6,2 s |
| Cargar los 13.013 discos enteros | 720 ms | 402 ms |
| Cargar los 18.637 candidatos enteros | 998 ms | 672 ms |
| Consulta 1: contar discos por estado | 699 ms (cargar + contar) | 99 ms (`json_extract` en SQL); 245 ms si se cuenta en Python |
| Consulta 2: un disco por id | 662 ms | **< 0,1 ms** (índice) |
| Consulta 3: una entrada de la caché de MusicBrainz | 402 ms | **< 0,1 ms** |
| Consulta 4: discos de un mes (validar la ventana) | 706 ms | 56 ms |
| Añadir 200 candidatos / poner 500 entradas de caché | reescribir el fichero entero | 1,5 ms / 1,9 ms |
| Reemplazar la tabla `disco` entera / exportarla a JSON | — | 1,0 s / 0,9 s |

Lectura honesta de los números:
- **No es más pequeño en bruto** (247 MB frente a 185 MB). La ganancia está en comprimido (32–42 MB frente a ~185 MB) y, sobre todo, en que
  una fase deja de leer y reescribir todo: consultas por clave y escrituras incrementales pasan de cientos de ms a décimas de ms.
- **Cargar la tabla entera solo mejora ~1,5–1,8 veces**: sigue siendo `json.loads` de cada fila. La mejora grande llega cuando las fases
  piden lo que necesitan (por id, por mes, por estado) en vez de cargarlo todo; hacerlo es trabajo de P3+.
- zstd nivel 3 basta (42 MB en 0,2 s); el nivel 19 ahorra 10 MB más pero tarda 37 s, solo merece la pena al publicar.
- Mediciones en esta máquina de sesión; no se midió la descarga desde GitHub. El módulo `zstandard` de pip se usó solo para medir (no es
  dependencia del proyecto; en la Action se usa el `zstd` de la línea de órdenes).

### P1. Dónde vive (decisión)

| Opción | Límites de GitHub (documentados, no probados aquí) | Veredicto |
|---|---|---|
| Dentro de git (cualquier rama) | 100 MB por fichero, aviso a 50 MB; cada versión nueva de 40 MB se suma al historial para siempre | **No**: es el problema que se quiere quitar |
| Rama huérfana con un solo fichero comprimido | cabe (42 MB), pero cada subida añade ~40 MB al repositorio (recomendado < 1 GB: ~25 cargas) salvo reescribir el historial | Solo como copia de emergencia |
| Caché de Actions | 10 GB por repositorio, **se borra a los 7 días sin uso** | **No como único sitio** (se pierde); útil como capa de velocidad |
| **Release de GitHub (una etiqueta fija, p. ej. `datos-almacen`, con el activo `novedades.db.zst`)** | activos de hasta 2 GiB, sin límite total, no engordan git; se sustituye cada ejecución | **Elegida** |

**Decisión:** el almacén vive como activo de una Release fija (`novedades.db.zst`, zstd nivel 3 en las cargas y 19 al publicar). Cada
ejecución de la Action lo descarga (≈ 40 MB, segundos), trabaja con él en local y, si todo va bien, lo sube de nuevo con un nombre
temporal y lo renombra (la subida no es atómica: nunca se borra el bueno antes de tener el nuevo). La caché de Actions guarda la copia
descomprimida de la última ejecución para no descargarla si no cambió. Un único escritor: el grupo de concurrencia ya existente de
`semanal.yml`; `meta('version_datos')` dentro del almacén detecta quien llegue tarde. El resultado legible (`discos.json` para la web y
`docs/`) sigue saliendo a git con `exportar_json`, que da el mismo fichero byte a byte. Riesgo abierto: si la Release se borra a mano se
pierden las cachés; mitigación en P3+: copia mensual en la rama huérfana.

### P2. Lo que se construyó

- `scraper/almacen.py` (solo `sqlite3`): `abrir()`; esquema versionado con `PRAGMA user_version` y migraciones numeradas (`MIGRACIONES`,
  cada una en su transacción junto con el cambio de versión; un almacén más nuevo que el código se rechaza); tabla `cache(ns, clave,
  valor, creado, caduca)`; tablas `disco`, `candidato`, `descartado` con el JSON de cada registro y su posición; `reemplazar` y `anadir` por
  lotes en una transacción (un fallo o un `kill -9` a mitad deja la tabla como estaba); `exportar_json` atómico (temporal + `os.replace`)
  con el formato actual del proyecto.
- `data/contratos.yaml`: por cada fase del pipeline, qué **lee** y qué **escribe** (`tabla:…` o `cache:…`). `exigir(fase)` falla con
  `ContratoIncumplido` si falta algo de lo que lee; `verificar(fase)`, si no dejó lo que debía escribir. Es un **borrador** sacado de
  las rutas de `data/config.yaml`; se afina al conectar cada fase.
- `tests/test_almacen.py`: ida y vuelta de `discos.json` con el mismo hash (también con el fichero real cuando está superpuesto),
  corte a mitad de una inserción (excepción y proceso muerto con `os._exit`) y reapertura sin pérdida, migración fallida, exportación atómica,
  caché con caducidad, contrato incumplido antes y después, y que cada fase del pipeline tiene contrato.
- Pendiente (P3+): conectar las fases, mover las cachés a `cache`, workflow de descarga/subida de la Release, sustituir
  `candidatos_io` y partir el JSON por fila en columnas donde convenga (estado, fecha, familia).

### P3. Cachés de HTTP y MusicBrainz en el almacén (13-dic-2026)

**Qué cambia.** `Navegador.get` (`scraper/http.py`) guarda cada página como una fila de la tabla `cache` (espacio `http`, clave = sha1 de la
URL, valor = el mismo registro `{url, estado, fecha, texto, etag, last_modified}`); `MusicBrainz` (`scraper/musicbrainz.py`) guarda su caché en
el espacio `musicbrainz`. Las firmas públicas no cambian (`get(url, usar_cache, acepta, cache_horas)`, `MusicBrainz(nav, ruta_cache, …)`,
`.buscar/.artista/.guardar`, `.cache` sigue siendo un `dict`). Lo nuevo es público y pequeño: `Navegador.registro_guardado(url)` (lo usan
`artistas.py` y `enriquecer.py` en vez de abrir el fichero) y `cache_almacen.musicbrainz(config)` (lo usan `radar.py` y `enriquecer.py`).

| Pieza | Dónde | Notas |
|---|---|---|
| Interruptor | `almacen: {activo: true, caches: [http, musicbrainz]}` | `activo: false` = ficheros como antes (las pruebas lo comprueban). Solo estas dos cachés |
| Páginas | `rutas.almacen_http` (`data/cache/http/almacen.db`) | Aparte porque son GB y no van a git (la carpeta ya está en `fuera_de_git` y en la caché de Actions) |
| MusicBrainz | `rutas.almacen` (`data/novedades.db`) | Entra en git (rama `datos`) por el punto de control; `.gitignore` de código lo excluye |
| Caducidad | `caducidad:` en `config.yaml` (una regla por servicio) | `http.horas`, `http.horas_404`, `musicbrainz.no_encontrado_dias/dispersion_dias/factor_max`. `peticiones.cache_horas`/`cache_404_horas` se quitaron; `recogida.*_reintento_musicbrainz` son alias YAML de la misma regla (los lee `recoger.py`, que no se tocó) |
| «No encontrado» frente al volcado | clave `volcado` en la entrada | Si se buscó con el índice del volcado cargado (`Indice.version` = tamaño-fecha del fichero), no caduca por días: vale hasta que cambie el volcado. Sin índice cargado, la regla de días de siempre |
| Migración | automática, una vez | MusicBrainz: al abrir, si no consta `migrado_musicbrainz` se importa el JSON (`INSERT OR IGNORE`, nunca pisa) y luego no se lee. Páginas: se importa cada fichero al pedirlo por primera vez (con su `mtime` como fecha si no traía); `python -m scraper.cache_almacen importar-http` las pasa todas. Los ficheros viejos no se borran |
| Corte a mitad | transacciones de SQLite (WAL) | `guardar()` escribe solo lo que cambió en una transacción; un `os._exit` en plena escritura deja lo anterior intacto (prueba con un proceso hijo) |
| Punto de control | `punto_control.py` y `pipeline.punto_de_control` | Al recibir TERM, tras los vaciadores, `checkpoint_todos()`; antes de cada commit del orquestador, `preparar_copia()` (checkpoint TRUNCATE desde otra conexión). Los `.db-wal`/`.db-shm` nunca van a git. El almacén de MusicBrainz abre con `wal_autocheckpoint=0` y solo `guardar()` pasa el WAL al principal |

**Medido con la caché real (local, 33.789 entradas de MusicBrainz y 5.000 páginas):** importar el JSON y cargar 1,4 s; `guardar()` sin cambios
0,3 s y con un cambio 0,2 s (antes: reescribir 22–26 MB cada 2 min); reabrir 0,5 s. Tamaño: **42 MB en SQLite frente a 22 MB de JSON**
(más grande, no más pequeño; solo gana al comprimir y al no reescribirse entero). 5.000 páginas: 1,8 s y 129 MB frente a 121 MB en ficheros;
extrapolado a las 127.357 páginas (3,5 GB) serían ≈ 50 s de importación completa, sin medir entera.

**Límites honestos.** (1) La caducidad se evalúa al leer con `fecha` (necesario para las revalidaciones 304 con ETag), así que la columna
`caduca` de la tabla va vacía en estas dos cachés. (2) Quedan fuera de la regla única los relojes de Deezer (7 días), discografía de artistas
(60) y biografías (180): otras cachés, otra tarea. (3) Una copia a git mientras la fase escribe tiene una ventana mínima de carrera
(el checkpoint del dueño en `guardar()`); el `.db` por sí solo siempre es consistente, pero puede no incluir lo último. (4) El JSON
antiguo `musicbrainz.json` sigue en la rama `datos` (ya no se reescribe) hasta que se limpie. (5) No se corrió ninguna carga real ni la
suite completa: solo las pruebas de los módulos tocados.

### P4. Candidatos, discos y descartados en el almacén, con doble escritura (13-dic-2026)

`scraper/datos_io.py` sustituye a `candidatos_io` en `recoger`, `enriquecer`, `criticas`, `busqueda_inversa` y `clasificar` (`candidatos_io` queda solo
como escritor de los trozos por mes de la doble escritura, `git_guardar` y el humo). Tablas `candidato`, `disco`, `descartado` en `rutas.almacen_datos`
(`data/almacen_datos.db`, **fichero aparte del de las cachés y fuera de git**: pesa ~100 MB y juntarlo con `novedades.db` pasaría el límite de 100 MB de
GitHub en `datos`). Migración 2 del almacén: columna `mes` (índice). Escritura: primero el JSON (atómico) y luego el almacén en una transacción con la huella del
JSON; candidatos reescribe solo los meses que cambian, discos y descartados solo las filas que cambian (`Almacen.sincronizar`). Interruptor
`almacen.doble_escritura` (true): mientras haya fases que lean el JSON (mapear, artistas, web…) no se puede poner false; con true el JSON manda: si cambia por
fuera (o desaparece) se reimporta. Contratos (`data/contratos.yaml`) ajustados: `preparar` al empezar y `terminar` al acabar cada fase; `descartado` no se exige y
clasificar con 0 discos avisa en vez de fallar. Pruebas: `tests/test_datos_io.py` (discos y descartados con el mismo hash por las dos vías, corte a mitad de la
transacción y reanudación sin pérdida ni duplicados). No se midió con los datos reales ni se corrió la suite completa.

## N9.81-H2. Prueba de humo (modo `humo`) y volcado de MusicBrainz (13-dic-2026)

**Para qué.** Validar en pocos minutos que la arquitectura nueva funciona de punta a punta (todas las fases, la persistencia, la capa HTTP, los límites por web) antes de lanzar la carga completa, que tarda horas. Es una carga normal con el volumen recortado, no un simulacro: sale a las webs reales, con su ritmo y sus `robots.txt`.

**Cómo se lanza.** `gh api repos/estebancobo-dot/novedades-discos/actions/workflows/semanal.yml/dispatches -f ref=<rama> -f 'inputs[modo]=humo'` (o Actions → «Actualización de datos y web» → Run workflow → modo `humo`). Tiene su propia cola (`humo`): no espera a una carga larga ni la bloquea. Dura menos de 25 min (la prueba falla si pasa de `humo.max_minutos`; el trabajo tiene un tope duro de 40 min y el paso, de 32).

**Qué hace** (código: `scraper/humo.py`, orden `python -m scraper.pipeline --humo --subir-humo`; ajustes en `data/config.yaml` → `humo`):
1. Parte de `datos` (código de la rama que se prueba, cachés de Actions en solo lectura) y quita las salidas anteriores (candidatos, discos…) para empezar de cero con poco volumen.
2. Mezcla `humo.config` y `humo.fuentes_ajustes` sobre `data/config.yaml` y `data/fuentes.yaml` **solo mientras dura la ejecución** (se restauran siempre; si el proceso muere quedan copias `data/.humo_original_*` que la siguiente ejecución recupera).
3. `recoger` lee solo las `humo.fuentes` (una de cada lector: rss, texto —una revista y la lista de Wikipedia—, wp_rest, radar de Deezer, de ListenBrainz y de MusicBrainz, y la sonda de Bandcamp), los últimos 14 días; MusicBrainz solo para los primeros 150 discos (y 600 llamadas), Bandcamp 5 páginas, artistas 40 consultas, portadas 30, críticas de Wikipedia 40 artículos.
4. Corre las 14 fases (de `recoger` a `auditoria`), cada una con su tope de tiempo (`humo.max_segundos_fase`); si una lo pasa se para con TERM y cuenta como fallo. **Si una fase falla, las demás siguen** (para ver el panorama entero) y la ejecución termina con código 1.
5. Su estado va aparte (`data/estado_pipeline_humo.json`) y no toca el de la carga real. No guarda la caché de Actions, no llama a `publicar.yml`, no sube a `datos` ni a `main`: con `--subir-humo` guarda `data/`, `docs/` y `site/data` (sin las cachés de páginas) en la rama **`datos-humo`** con push forzado (`humo.rama` debe empezar por `datos-humo`; `datos`, `main` y `master` están prohibidos en el código). `pruebas.yml` ignora esa rama.

**Qué código prueba (13-dic-2026, run 49112199416).** La primera prueba corrió con el código viejo: el trabajo parte de `datos`, y el `scraper/ramas.py` de `datos` era una copia anterior que no conocía `--base`, así que `sincronizar --base=FETCH_HEAD` trajo el código de **main** (sin `humo`) y la carga corrió como una normal (≈ 80 fuentes, ventana completa, 32 min). Ahora el paso pone primero en el árbol `scraper/`, `data/config.yaml` y `data/fuentes.yaml` del SHA exacto de la rama (`git checkout $SHA -- …`), sincroniza con ese SHA y **falla en segundos** si falta `scraper/humo.py`, la sección `humo` o si el árbol difiere del SHA; pasa el SHA como `HUMO_CODIGO_SHA` y `humo.ejecutar` lo imprime y lo vuelve a comprobar antes de leer nada (código 2). Lo vigilan `tests/test_workflow.py` y `tests/test_humo.py`.

**Cómo se lee el resultado.**
- En el resumen de la ejecución en GitHub (y en el registro): una tabla por fase con **estado, tiempo, nº de peticiones, % de caché y errores**, las comprobaciones de salida y la lista de problemas (🔴) y avisos (🟡). También en `data/resumen_humo.json` de la rama `datos-humo`. El aviso en #30 dice «PRUEBA DE HUMO».
- Los contadores salen de la propia capa HTTP: cada fase, lanzada con `scraper.punto_control`, vuelca al terminar los contadores de sus `Navegador` (red, caché, 304, errores por web). «Peticiones» = red + caché + 304; «% caché» = caché / peticiones. Una fase que no usa esa capa (p. ej. `web`, `validar`) sale con 0 y un aviso.
- **Falla (código 1, ejecución en rojo)** si: alguna fase termina con código distinto de 0 o parcial; una fase pasa de su tope; la ejecución pasa de 25 min; o falta una salida mínima: ≥ 5 candidatos tras `recoger`, ≥ 1 disco tras `clasificar`, ≥ 5 de las 8 fuentes en «ok» (una web caída un día no debe tumbar la prueba), `site/data` con ficheros, `data/validacion.json` escrito. Un ritmo sospechoso (más peticiones de red a una web de las que caben en el tiempo de la fase a su intervalo) sale como **aviso** 🟡, no como fallo: el ritmo lo impone la capa HTTP (MusicBrainz ≥ 1,1 s, Bandcamp 4 s, `robots.txt` y `Crawl-delay`) igual que en la carga real.
- Qué **no** comprueba: la prueba en navegador y Lighthouse de la validación completa (se pasan en `Pruebas` y en la carga completa), la publicación en Pages, el guardado de la caché de Actions ni las llamadas a Claude. Las salidas y el aviso de caché fría sirven solo de orientación: en humo la caché de páginas está caliente y el % de caché es alto.

**Volcado de MusicBrainz (A6).** `volcados.yml` (domingos, o a demanda; cola `volcados`; permisos de solo lectura) baja el último `release-group.tar.xz` (~1 GB) en streaming con `Navegador.flujo` (ritmo, robots y bloqueo de la capa común), lo descomprime al vuelo, se queda con los álbumes y EP de 2023 en adelante (o sin fecha) y escribe el índice reducido `data/cache/volcado_mb.jsonl.gz` (atómico; falla si salen menos de `volcados.minimo_guardados` filas o si el flujo se corta antes del final, y no sustituye un índice bueno por uno malo). Lo guarda en la **caché de Actions** (clave `volcado-mb-<fecha del volcado>`), nunca en git (`persistencia.fuera_de_git` incluye `indice_volcado_mb`). `semanal.yml` (y el humo) lo restauran con `restore-keys: volcado-mb-`; `recoger` lo carga (`enriquecimiento.musicbrainz_indice`, `volcado_mb.Indice`, que lee la lista JSON de antes y este JSONL) y `MusicBrainz` lo consulta **antes** de la API: pareja exacta de título y artista y la misma `_elegir` de siempre; sin pareja se llama a la API, y el índice **nunca** produce «no encontrado» (el volcado puede tener días de retraso). Contador: `estado_fuentes.json → musicbrainz.desde_volcado`. Matiz de alcance de la caché de Actions: una caché creada desde una rama solo la ven esa rama y las que salen de ella; la del `schedule` (rama por defecto) la ven todas.

**Formatos que cambian y siguen leyendo lo viejo.** `candidatos_io` escribe ahora un trozo por mes en `AAAA-MM.jsonl.gz` (una línea por disco; 52 MB → ~6 MB) y sigue leyendo los trozos `AAAA-MM.json` y el fichero único antiguo (si un mes está en los dos formatos, gana el `.jsonl.gz`); el contenido comprimido es determinista (misma lista, mismos bytes: la huella de `clasificar` no cambia sin motivo).

**Pendiente o no seguro hoy (con motivo).**
- **A9 (solapar fases por servidor):** no es seguro todavía: las fases leen y reescriben los mismos ficheros (`candidatos`, `discos`, cachés) y solo `A6`/`A8` están a medias; solapar sin un dueño por fichero daría escrituras cruzadas. Se mide antes con el nº de peticiones por fase de este modo humo.
- **A11 (separar leer de interpretar en `recoger`, versión de esquema):** refactor grande de `recoger.py` y `lectores.py` (este último no es del carril de orquestación); queda para cuando `lectores.py` esté libre.
- **A20 (Discogs masters):** toca `enriquecer.py` y hace falta descargar 609 MB para medir; no es solo código.
- **D.7.1-7 (`queue: max`):** no se aplica: no he podido comprobar que GitHub ofrezca esa opción de concurrencia (sin comprobarlo, un YAML inválido rompería el workflow); la fase `web` ya tiene su cola propia en `publicar.yml`.
- **D.7.5-2, D.7.1-5/D.5.4 (reutilizar el navegador de `Pruebas`, saltarlo si no cambian los datos), D.7.1-2 (caché entre ramas), D.7.3-3, D.7.4-2, D.7.5-3, D.7.6-2, D.7.2-1/2 (`universo.yml` al volcado JSON; toca `universo.py`):** cambios de CI que solo se pueden comprobar con ejecuciones reales de varias ramas; se dejan para después del humo.
- Hechas en este lote: D.7.5-1 (concurrencia de `Pruebas`), D.7.1-6 (permisos de `semanal.yml` ya son `contents`+`actions`), D.7.3-2 (`publicar.yml` excluye la caché HTTP), A12 (JSONL.gz), A6 (volcado e índice).
## N9.81-H. Dónde se va el tiempo de `recoger` (medido el 13-dic-2026 con las cargas #96, #100 y #101) y qué se arregló

Método: registros de GitHub Actions (`gh api …/actions/jobs/<id>/logs`: #96 `48958297425`, #100 `49025023006`, #101 `49048478303`), commits «punto de control» de la rama `datos` y `data/cache/musicbrainz.json` de esa rama (38.291 entradas). No se lanzó ninguna carga. Lo que **no** se puede saber con los registros actuales (reintentos 503, tiempo por llamada) ahora se escribe en cada carga (ver «Medir la próxima vez»).

**Tiempo por fase de `recoger` y por servicio**

| Tramo | #96 (12-dic, completa) | #100 (12-dic noche, «diaria») | #101 (13-dic, completa, parada a los 320 min) |
|---|---|---|---|
| Preparación (checkout 27 s, descomprimir caché 19 s) | 1 min | 1 min | 1 min |
| Leer ~72 fuentes | 67 min | 59 min | **82 min** |
| de ellas: `radar_musicbrainz` (MusicBrainz, la última en acabar) | 67 min | 59 min | **82 min** (≈ 4.500 llamadas × 1,1 s: va **al tope** del intervalo) |
| de ellas: las otras 71 fuentes (webs de prensa, Wikipedia, Deezer, ListenBrainz…) | ≈ 20 min | ≈ 20 min | **35 min** (la última, `psychedelicbaby`, a las 02:59) |
| Emparejar con MusicBrainz | ≈ 260 min (21.839 discos, 8.400 consultas) | 103 min (8.396 discos, 2.894) | **≥ 237 min y sin acabar** (22.111 discos, 5.930 consultas hasta los 22.100/22.111) |
| Bandcamp (≈ 525–600 páginas × 4 s) | no llegó | 39 min | no llegó (se habría añadido tras MusicBrainz) |
| Menciones, escribir ficheros | — | ≈ 0 + 40 min hasta el siguiente commit (subida de la primera carga sin `data/cache` en git: 127.359 ficheros borrados del índice, solo ocurre una vez) | — |

Reparto de la fase de MusicBrainz de #101 (237 min = 14.220 s): consultas 5.930 → **2,4 s por consulta**; el intervalo obligatorio (1,1 s) explica 109 min (46 %); los otros ~128 min (54 %) son huecos: con 4 hilos y una búsqueda que tarde 8–10 s (**deducido** de 4 hilos ÷ 0,42 llamadas/s, no medido: el registro no guardaba la latencia) (las búsquedas Lucene `releasegroup:"…" AND artist:"…"` son lentas, a diferencia de las de rango de fechas del radar, que sí llenan el cupo con los mismos 4 hilos) los hilos esperan respuesta y el servidor se queda sin pedir. Rendimiento: #96 0,6 llamadas/s, #100 0,47, #101 0,42 (el máximo permitido es 0,9).

**Cuántas llamadas por disco (caché de #101: 25.493 `rg:` + 12.780 `art:`).** Un disco nuevo y encontrado cuesta 1 búsqueda + 1 detalle (`release`) + hasta 2 artistas (casi siempre ya guardados: 12.776 de 12.776) = 2–3; uno **no encontrado** con artista de 2 palabras o más (69 % de los 7.974 no encontrados) cuesta **2** (búsqueda + búsqueda por apellido) cada vez que caduca. El «intercambiable» casi no pesa (4 pares invertidos en toda la caché). 7.974 no encontrados × 1,7 = ≈ 13.500 llamadas por ciclo de reintento = 3,6 h al ritmo real.

**¿Funciona el escalonado de caducidad?** Sí. Con los `no_encontrado` de la rama `datos` y la fórmula real (`dias_escalonados(10, 10, clave)`), los que caducan cada día de los próximos 14 son 238–725 (antes: 3.190 el mismo día); hoy solo quedan 125 ya caducados. La oleada de #96 ya se absorbió; el coste que queda es estructural (cada disco inexistente se busca cada 10–20 días para siempre).

**¿Es peor que la carga anterior?** No en MusicBrainz por disco (#96: 1,85 s por llamada; #101: 2,4 s, un 30 % más lento por llamada pero con un 30 % menos de llamadas porque #100 ya había guardado 2.894 resultados), y sí en leer fuentes (+15 min: más páginas de `americanauk`/`louderthanwar`/`psychedelicbaby` con intervalo y crawl-delay). Lo que lo hace parecer mucho peor es otra cosa: **#96 no guardó nada (5,5 h perdidas), #100 volvió a hacer el trabajo (5,5 h) y #101 una tercera vez (5,3 h y parada)**: 16 h para un mismo resultado. Descartado con datos: la clave de la caché HTTP no cambió (`sha1(url)`) y el tar.zst se restauró en 19 s; el cambio de User-Agent (`music-release-tracker/0.1 ( URL )`) no es «bot» y el radar de MusicBrainz sigue yendo al tope; `wp_rest` no entra en la fase de MusicBrainz. Sí hay una caída real de la caché HTTP: los registros guardados antes de N9.84 no llevan `fecha` y contaban como caducados (se arregla abajo).

**Migración de candidatos a trozos por mes (A12/A13):** `candidatos_io.escribir` es atómica pero solo corre al final de `recoger`; en #101 (parada) el fichero único de `datos` seguía al 111 % de 50 MiB. Coste de la migración: sin medir (leer y volver a escribir ~50 MiB de JSON, del orden de segundos; unos 30 trozos por mes de la ventana); se hace una sola vez porque `migrar` borra el fichero único.

**Arreglos hechos (cambio mínimo; todo lee lo ya guardado)**

| # | Cambio | Efecto medido (red simulada, `tests/test_n981h_rendimiento.py`) |
|---|---|---|
| 1 | `hilos_musicbrainz` 4 → 8 (el cubo de fichas de `http.py` mantiene ≤ 1 petición/1,1 s con cualquier número de hilos) | Hasta −120 min en una carga como #101 si la causa es la latencia (estimado; la línea de progreso nueva dice «s por llamada» y lo confirma) |
| 2 | «No encontrado» con espera progresiva: `intentos` en la entrada (clave nueva, opcional; sin ella cuenta 1) y espera ×2, ×4 (`factor_reintento_musicbrainz_max: 4`) | 100 discos inexistentes durante 120 días: **15,1 → 7,3 llamadas por disco (−51 %)** |
| 3 | Índice local del volcado: `volcado_mb.Indice` (JSON comprimido, se construye con `python -m scraper.volcado_mb volcado.tar.xz indice.json.gz 2025`) y `MusicBrainz` lo mira antes de la API; solo aciertos, un fallo local sigue yendo a la API y nunca marca «no encontrado». Se activa con `enriquecimiento.musicbrainz_indice: <ruta>` (hoy sin fichero: no cambia nada) | 50 discos presentes en el índice: **0 llamadas** (antes 50 búsquedas ≈ 55 s) |
| 4 | Bandcamp se lee **mientras** MusicBrainz empareja (1 hilo, su propio ritmo de 4 s; misma clave de caché que `_disco`) | −39 min en una carga completa (las ≈ 600 páginas ya no van al final) |
| 5 | `mb.guardar()` cada 2 min en vez de cada 50 discos (26 MB cada 0,6 s mientras todo venía de caché) | ≈ 3–4 min de CPU; los puntos de control siguen subiendo la caché cada 30 min |
| 6 | Cortacircuitos por servidor (A18: 5 fallos seguidos → se salta el resto de sus URLs; MusicBrainz 30) y tope del retroceso total por petición (`espera_total_max_seg: 60`, antes 5 reintentos ≈ 105 s) | Un servidor muerto con 40 páginas: de > 1 h a ≤ 5 min |
| 7 | `_vigente`: si el registro no trae `fecha`, se usa la fecha del fichero | Evita volver a pedir las ≈ 127.000 páginas guardadas antes de N9.84 |
| 8 | ≥ 3 fuentes «caída» ya no devuelven 75: se avisa (`##[warning]`, `aviso_fuentes_caidas` en `estado_fuentes.json`) y la ejecución sigue; el 75 es solo la parada por tiempo | Se acaba el bucle de 4 relanzamientos y fases saltadas |
| 9 | `git_guardar` parte `candidatos.json` en trozos antes de subir (también en paradas parciales) y excluye `*.nuevo`/`*.viejo`; `candidatos_io.leer` recupera la carpeta si un corte la dejó como `.viejo` | Fichero único de 111 % → trozos por mes |

**Medir la próxima vez.** `estado_fuentes.json → musicbrainz` lleva ahora `segundos_por_llamada`, `segundos_fase`, `hilos` y `desde_volcado`, y cada 50 discos el registro dice «N (red R, caché C, volcado V) · X s por llamada con 8 hilos · Bandcamp P páginas». Si con 8 hilos «s por llamada» sigue > 4, la causa son 503/429 del servidor (no latencia) y habrá que bajar el ritmo en vez de subir hilos.

**Pendiente (no hecho).** (a) El índice del volcado necesita un workflow que baje el `release-group.tar.xz` (~1 GB) y lo convierta; el código y las pruebas están, no el workflow ni el fichero. (b) **A12 «JSONL.gz» no está hecha**: solo está hecho el troceado por mes. (c) Persistir `musicbrainz.json` en la caché de Actions además de git no se tocó.


## N9.128-M. Dónde se fue el tiempo en las dos ejecuciones del 20-dic-2026 (medido con los registros completos)

Método: registros completos de las dos ejecuciones de la carga incremental del 20-dic (la 1.ª de 12:46 a 18:10 solo hizo `recoger` parcial; la 2.ª de 18:10 a 23:34 hizo `recoger`, `enriquecer`, `criticas`, `busqueda_inversa`, `clasificar`, `mapear`, `clasificar_2` y `artistas` parcial; las dos pararon a los 320 min con código 75), más `data/estado_pipeline.json` (rama `datos`, contadores de la 2.ª ejecución) y `data/metricas_carga.json` (la carga completa del 13-dic como comparación). No se lanzó nada. Convención: **intento** = cada petición que sale a la red (cuenta `red`, también los reintentos); **final** = cada consulta lógica (la respuesta con la que se queda el programa, una por `llamadas_reales`).

**Dato clave que el contador no enseña a primera vista.** En `http.py` el estado (200, 404, 5xx) se anota una sola vez por consulta, pero `red` cuenta cada intento. En la fase `recoger` de la 2.ª ejecución: `hallados` 2.859 + `5xx` 406 = **3.265 finales** (coincide con `consultas` del registro), y `red` = **7.819 intentos**. Es decir, 4.554 intentos fueron reintentos de una consulta que ya había fallado (el contador no dice el estado de cada reintento; con `4xx` = 0 y `errores` = 0 casi seguro son 503 de MusicBrainz, pero eso es una **deducción**, no un dato). Con los 406 que se rindieron, **unos 4.960 de 7.819 intentos (63 %) no dieron una respuesta buena**. Además `ms` mide todo `_pedir`: espera del cubo de fichas + red + pausas de reintento, así que los «21,5 s por llamada» son 8 hilos ÷ 0,37 finales/s (ley de Little: 21,5 s = 2,39 intentos × 9 s por intento), **no** la latencia de MusicBrainz.

**1. Tiempo por fase (segundos)**

| Tramo | Ejecución 1 (12:46→18:10, 19.426 s) | Ejecución 2 (18:10→23:34, 19.439 s) |
|---|---|---|
| Preparación (checkout, caché 796 MB, pip) | 77 | 97 |
| Leer ~72 fuentes | **4.964** (83 min; la última, `radar_musicbrainz`; antes `louderthanwar` 13:45 y `psychedelicbaby` 13:47, con crawl-delay; el resto acabó a las 13:06) | ≈ 7 (todas desde `lecturas` guardadas por la ejecución 1) |
| Emparejar MusicBrainz (+ Bandcamp en paralelo) | **14.235** (hasta la parada; 20.150 de 28.922 menciones) | **8.935** (acaba las 28.922) |
| `enriquecer` | — | 2.588 |
| `criticas` / `busqueda_inversa` | — | 16 / 272 |
| `clasificar` / `mapear` / `clasificar_2` | — | 17 / **926** / 20 |
| `artistas` (parcial, parada por tiempo) | — | **6.361**: fama y popularidad 66; `parecidos` 2.891; **un paso sin ninguna línea de registro 3.404 (57 min)** con unos 880 intentos a MusicBrainz (`contadores` 8.699 − `recoger` 7.819; ninguna otra fase usó MusicBrainz) |
| Huecos entre fases | < 10 cada uno | < 10 cada uno |
| Subidas a git de punto de control (5 de 64-66 MB de `novedades.db` en `recoger`) | sin medir: los huecos de hasta 172 s del registro son el propio emparejado en la cola (una línea cada 50 discos, 3 s por disco), no se pueden atribuir a git | sin medir |

Lo que **no** se puede saber con estos registros: cuántas llamadas hizo `radar_musicbrainz` (el número de la 1.ª ejecución no se guardó; la 2.ª lo leyó de `lecturas`; `por_fuente` del 13-dic le suma todo MusicBrainz), cuánto duró cada subida a git, y qué hizo el paso silencioso de `artistas`.

**2. Por servicio (ejecución 2, `estado_pipeline.json`) y ritmo frente al límite**

| Servicio (fase) | Intentos red | Caché | 304 | Fallos finales | ms por intento (incluye espera) | Ritmo real | Límite configurado (publicado) |
|---|---|---|---|---|---|---|---|
| MusicBrainz (`recoger`) | 7.819 (3.265 finales) | 4 | 0 | 406 × 5xx, 0 × 4xx, 0 errores | 8.986 (21.500 por final) | **0,875/s** (intentos), 0,365/s (finales) | 0,909/s (1,1 s; MusicBrainz ≤ 1/s): al **96 %** del tope propio |
| MusicBrainz (`artistas`, deducido) | ≈ 880 (≈ 282 finales) | — | 0 | 67 × 5xx, 4 errores | ≈ 6.900 | ≈ 0,26/s | 0,909/s |
| Bandcamp (`recoger`) | 589 | 10 | 0 | 0 (33 «no hay» 404) | 3.681 | 0,066/s | 0,25/s (≤ 1 cada 4 s); la lectura se detuvo en el tope de **600 páginas** (alcanzado antes de las 19:31), no por tiempo |
| TheAudioDB (`enriquecer`) | 1.099 | 0 | 0 | 0 | 8.705 | 0,42/s | 0,5/s (30/min): 1.099 × 2,0 s = **2.198 s = 85 % de la fase** |
| Deezer (`enriquecer`) | 5.765 | 3 | 0 | 0 | 558 | 2,2/s | 4/s (publicado: 10/s) |
| Discogs (`enriquecer`) | 492 | 351 (42 %) | 0 | 0 | 3.357 | 0,19/s | 0,4/s (2,5 s; sin clave) |
| Wikidata (`mapear`) | 463 | 0 | 0 | 0 | 1.994 | **0,50/s** | 0,5/s (2,0 s): al 100 % |
| ListenBrainz labs (`artistas`, parecidos) | 2.893 | 0 | 0 | 0 | 1.000 | **1,0/s** | 1,0/s: al 100 % |
| Búsqueda inversa (8 webs) | 300 | 0 | 0 | 0 | `psychedelicbaby` 20.521 (13 × crawl-delay), `thequietus` 3.675 (72), `bluesblast` 2.008 (131) | 1,1/s en total | cada web a su ritmo; las 3 webs lentas tardan 263-267 s cada una y la fase 272 s: manda la más lenta |
| **Total (ejecución 2 hasta las 23:32)** | **21.138** | **637 (2,9 %)** | **0** | 475 × 5xx (473 MusicBrainz), 0 × 4xx, 4 errores, 40 × 404 | | | |

Nunca se superó un límite: MusicBrainz arranca como mucho 1 petición cada 1,1 s (cubo de fichas de `http.py`), y no hubo 4xx ni 429 finales. `304` = 0 en las 21.138 peticiones: la caché condicional (ETag) **no se ha podido medir todavía** (hace falta una segunda ejecución diaria seguida con las páginas ya caducadas; N9.106-A5).

**3. Trabajo repetido por caché vacía (primera carga) frente a estado estable**

- Caché global de la ejecución 2: **2,9 %** de aciertos (637 de 21.775 consultas). La carga completa del 13-dic: 4.386 de 45.497 (9,6 %). Una carga así es «primera carga» en casi todo: solo Discogs (42 %), `folking` (47 %) y `getreadytorock` (50 %) reutilizaron algo.
- MusicBrainz: 4 aciertos de caché en 3.269 consultas de la ejecución 2, aunque la 1.ª había hecho 4.887 finales cuatro horas antes (se restauró la caché de 6,1 GB). En el mismo tramo de discos (los primeros 20.000) la 1.ª hizo 1.550 finales hasta el disco 5.000 y la 2.ª solo 513, o sea que **la 2.ª no repitió casi todo** (los ya emparejados se saltan antes de preguntar), pero sí **1.053 finales (21 % de los 4.887)** en el tramo que la 1.ª ya había recorrido. No se puede separar si eran fallos 5xx que no se guardan o caché perdida.
- El **índice del volcado de MusicBrainz** no estaba en la ejecución 1 (`Cache not found for input keys: volcado-mb-no-existe, volcado-mb-`) y sí en la 2 (`volcado-mb-20261219-001001`): resolvió **1.262 de 4.531 búsquedas (27,9 %) sin red**. Ahorro medido en la 2: 1.262 × 2,39 intentos × 1,1 s ≈ **55 min**; lo que costó no tenerlo en la 1: (4.887 × 0,279) × 2,65 × 1,1 s ≈ **66 min** (estimado con la misma proporción).
- Estado estable (no hay registro propio todavía: las ejecuciones incrementales del 19 y 20-dic de `metricas_carga.json` son solo `portadas`/`web`): cada «no encontrado» de MusicBrainz se vuelve a buscar cada 10-20-40 días; con los 7.974 de la caché del 13-dic (dato del texto de N9.81-H, no de estos registros) son ≈ 900 finales al día ≈ 40 min con la proporción actual de reintentos.

**4. Qué fracción de las consultas dio resultado**

| Consulta | Resultado | Fuente del dato |
|---|---|---|
| MusicBrainz, respuesta final buena (200) | 2.859 de 3.265 = **87,6 %**; 12,4 % se rindió tras 5 intentos (no se guarda, se vuelve a pedir) | contadores |
| MusicBrainz, intentos que no fueron una respuesta buena | ≈ **63 %** (deducido) | `red` − finales |
| MusicBrainz, de las búsquedas, atendidas por el volcado local | 27,9 % | registro de `recoger` |
| Menciones emparejadas con un disco | 1.087 de 1.956 = 55,6 % | registro |
| Discos sin subgénero resueltos con etiquetas extra (Deezer, TheAudioDB, Discogs, Tidal, Wikidata: 7.912 consultas) | 2.921 de 8.341 = 35 % | registro |
| Tidal: el disco existe | 170 de 177 = 96 % | contadores |
| Popularidad ListenBrainz, discos preguntados con dato | 427 de 5.204 = **8,2 %** | registro |
| Búsqueda inversa: reseñas nuevas por consulta | 40 de 300 = 13,3 % | registro |
| `mapear` (Wikidata): etiquetas resueltas / a un subgénero | 270 de 270 / **28 (10 %)**, con 463 llamadas (16,5 llamadas por subgénero ganado; 33 s de pared cada una) | registro |
| Críticas de Wikipedia | 6 peticiones → 4.719 reseñas nuevas | registro |

«Hallado» en los contadores es solo «HTTP 200»; no dice si la búsqueda encontró algo útil.

**5. Las 5 acciones con más ahorro de tiempo sin tocar ningún límite ni robots**

| # | Acción | Evidencia numérica | Ahorro posible | Tarea |
|---|---|---|---|---|
| 1 | **Averiguar por qué el 63 % de los intentos a MusicBrainz no sirven** y ajustar (intervalo 1,1 → 1,6 o 2,2 s, hilos 8 → 3-4, respetar `Retry-After`, repartir los reintentos). El ritmo de intentos ya está al 96 % del tope: **subirlo no es posible**; lo que se pierde es el rendimiento por intento. Primer paso: guardar el estado de **cada intento** y separar espera/red/pausa en `ms` (hoy no se sabe si es limitación por IP compartida de los runners, saturación de la búsqueda Lucene o un fallo nuestro) | 7.819 intentos para 3.265 finales (2,39 por final); 1.ª ejecución ≈ 2,65 (inferido de 14.235 s ÷ 1,1 s ÷ 4.887); intentos no válidos ≈ 4.960 × 1,1 s = **91 min** en la 2.ª y ≈ 148 min en la 1.ª | **0 a ≈ 4 h entre las dos ejecuciones (hasta ≈ 37 % de las 10,8 h)**; si el límite real fuera del servidor, 0 pero con menos reintentos inútiles | **N9.128** (reformular `valida`: el ritmo de intentos ya cumple ≥ 0,8/s; hay que medir finales buenos/s) |
| 2 | **Tener siempre el índice del volcado de MusicBrainz antes de emparejar** (fallar o esperar si falta) y dejarlo en la caché de Actions con una clave que el `restore-keys` encuentre | 27,9 % de las búsquedas sin red; la 1.ª no lo encontró | 55 min ya ganados en la 2.ª; **≈ 66 min** que perdió la 1.ª; más si se usa el volcado también para «no encontrado» firme | **N9.103-1.11** (+ N9.81-A6 / B-R5) |
| 3 | **Solapar fases que usan servidores distintos** (hoy cada servidor está parado casi todo el tiempo: MusicBrainz ocupó ≈ 9.570 s de 19.139 s de fases) y sacar `parecidos` (ListenBrainz labs, 2.891 s) y `mapear` (Wikidata, 926 s) a un trabajo paralelo | `enriquecer` no hizo ninguna llamada a MusicBrainz en 2.588 s; `parecidos` y `mapear` no usan MusicBrainz ni Deezer; cada uno va al 100 % de su intervalo, así que solo se acortan en paralelo | ≈ 48 min (parecidos) + 15 min (mapear) por ejecución completa; hasta ≈ 40 min más si TheAudioDB corre durante el emparejado | **N9.81-A9** (pendiente, «hoy sin medir»: estos son los números) |
| 4 | **Leer solo lo nuevo en las fuentes con crawl-delay y el radar de MusicBrainz**: parar al llegar a lo ya visto en `louderthanwar` (286 páginas) y `psychedelicbaby` (149 páginas, ≈ 20 s cada una), y ventana delta en `radar_musicbrainz` | La lectura de fuentes tardó 83 min: 4 fuentes eran el camino crítico (radar_deezer 13:18, louderthanwar 13:45, psychedelicbaby 13:47, radar_musicbrainz 14:10); las otras 68 acabaron en 19 min | hasta ≈ 23 min quitando solo el radar, ≈ 50 min si además las dos con crawl-delay y `radar_deezer` (N9.81-B-R6) dejan de ser críticas; solo cuando las lecturas hayan caducado (20 h) | **Tarea nueva (no añadida)**: «Lectura incremental con parada en lo ya visto para `louderthanwar`, `psychedelicbaby` y ventana delta de `radar_musicbrainz` (hoy 83 min con las lecturas caducadas)»; valida: tiempo de la fase de fuentes ≤ 30 min en una carga con lecturas de ayer; relacionadas N9.81-F2-18, N9.81-B-R6 |
| 5 | **`mapear`: no volver a preguntar a Wikidata lo ya preguntado** y medir si compensa; arreglar además la clave `www.theaudiodb.com` de `peticiones.intervalos` (nunca se aplica: `_host` quita el «www.», así que cae en el defecto de 2,0 s) | `mapear` 926 s = 463 llamadas × 2,0 s (100 % del intervalo) para 28 subgéneros (10 % de las etiquetas); quedan 392 pendientes que se volverían a preguntar. TheAudioDB: 85 % de `enriquecer` con el mismo intervalo al límite | ≈ 15 min por ejecución en estado estable (mapear) y 0 en TheAudioDB (su intervalo es el publicado; solo se quita el tope de 1.200/carga si ya no hay deuda) | N9.81-C-T-M6 (coste/beneficio de Wikidata, ahora con dato: 33 s de pared por subgénero), N9.81-C-T-M3 (reintento escalonado), N9.81-B-E2 (TheAudioDB solo a los que hace falta) |

Fuera de la lista porque no ahorran tiempo (o no con certeza): Bandcamp (se para en 600 páginas, en paralelo), `busqueda_inversa` (272 s; la más lenta fija la fase), `criticas`, `clasificar` y las subidas a git (no medidas, pero sin parón visible fuera del emparejado).

**6. Estimaciones (con las suposiciones a la vista)**

*Cuántas ejecuciones de 320 min faltan para cerrar la primera carga.* La 2.ª ejecución dejó hechas hasta `clasificar_2` y la parte de `artistas` con `parecidos`. Falta: el resto de `artistas`, `informe`, `portadas`, `web`, `referencias`, `validar`, `auditoria`. Suposiciones: (a) resto de `artistas` ≤ 60 min (el paso silencioso ya lleva 57 min; en la completa del 13-dic todo `artistas` salvo `parecidos` fue de 2.087 s); si hubiera que rehacerlo entero serían 185 min (11.087 s del 13-dic); (b) `portadas`: 92-170 s en las ejecuciones del 20-dic con caché (4.645 s la primera vez, 13-dic); tomo ≤ 20 min por los discos nuevos; (c) `referencias` 2.016 s (13-dic; sin dato posterior) ≈ 34 min; (d) `web`+`informe`+`validar`+`auditoria` ≈ 1 min. Total ≈ 115 min (≤ 240 min en el peor caso de (a)), con 320 de tope: **falta 1 ejecución** (la diaria de las 04:47 UTC «reanudar»); **2 solo si** los 503 de MusicBrainz o `referencias` se comportan peor que el 13-dic. No hay dato posterior a `artistas` en los registros.

*Cuánto durará una incremental en estado estable* (**no medida**: no hay ninguna incremental con `recoger` en `metricas_carga.json`; estimación por piezas): preparación 2 min; fuentes 30-83 min (83 si las lecturas caducan cada día, 20 h); emparejado MusicBrainz ≈ 30-45 min (≈ 900 reintentos de «no encontrado» + discos nuevos ≈ 26 netos al día, 17.908 → 18.091 en una semana, con 2,39 intentos por final y 28 % del volcado); `enriquecer` 5-45 min (TheAudioDB tiene tope de 1.200/carga = 40 min mientras haya deuda); `criticas`+`busqueda_inversa`+`clasificar` ≈ 6 min; `mapear` 0-15 min (hasta vaciar los 392 pendientes); `artistas` ≈ 5-20 min (`parecidos` 90 días ≈ 131 artistas/día ≈ 2 min; el paso silencioso es la incógnita); `portadas`+`web` ≈ 3-4 min; `referencias` incierto (34 min el 13-dic). **Hoy: entre 1,3 y 3,5 h (central ≈ 2,5 h); con las acciones 1-4: ≈ 1-1,5 h.** En ningún caso se acerca a los 320 min mientras las cachés estén llenas; la primera carga es la que se parte en varias ejecuciones.

**7. Medidas que faltan (para que la próxima vez no haya que deducir).** (1) Estado de cada intento (503/429/red) y `ms` separado en espera de ficha / red / pausa de reintento, por servidor (`http.py`; N9.103-1.1). (2) `metricas_carga.json` no tiene todavía las dos ejecuciones del 20-dic (quedan «parciales») y `por_fuente` mezcla emparejado y radar bajo `radar_musicbrainz`. (3) Líneas de avance en el paso de `artistas` posterior a `parecidos`. (4) El contador de la 1.ª ejecución se pierde al reanudar.

---

## N9.102-1 Auditoría y rediseño: recogida (13-dic-2026)

Bloque: fases `recoger`, `busqueda_inversa`, `criticas` y sus apoyos (`http`, `lectores`, `radar`, `musicbrainz`, `volcado_mb`, `candidatos_io`, `punto_control`, `data/fuentes.yaml`, `data/config.yaml`). Leído línea a línea el 13-dic sobre `main` + los datos reales de la rama `datos` (superpuestos). Lo no medido va marcado «por medir». Las secciones «Procesos de datos — revisión» y «N9.81-A» de más arriba son anteriores: **varios hallazgos suyos ya no valen** (ver «Correcciones» al final).

### 1. Qué hace hoy cada pieza, qué lee y qué escribe

| Fase / módulo | Lee | Escribe |
|---|---|---|
| `recoger` (`recoger.py::main`, un solo bloque de ~330 líneas) | `fuentes.yaml` (81 fuentes, 74 activas), `config.yaml`, `taxonomia`, `mapeo_etiquetas.csv`, `candidatos` y `discos` previos, `estado_fuentes` previo, `cache/musicbrainz.json`, `cache/bandcamp.json`, `cache/lecturas/*`, `cache/http/*` | `candidatos` (a trozos por mes), `descartados.json`, `estado_fuentes.json`, `listas_anuales.json`, `cache/musicbrainz.json`, `cache/bandcamp.json`, `cache/lecturas/*`, `cache/http/*` |
| `lectores.py` (5 lectores: texto 41 fuentes, rss 24, wp_rest 9, shopify 3, sonda 1) | páginas vía `Navegador` | `Item` en memoria (+ `lecturas/<id>.json`) |
| `radar.py` (3 radares: MusicBrainz, Deezer, ListenBrainz) | `cache/musicbrainz.json` (artistas «de interés»), `discos.json`, `taxonomia` | `cache/radar_deezer.json`; items |
| `musicbrainz.py` | API `ws/2` vía `Navegador`; `cache/musicbrainz.json` | `cache/musicbrainz.json` (26 MB: 25.493 `rg:`, 12.780 `art:`; **7.974 `rg:` = 31 % «no encontrado»**) |
| `criticas` (`criticas_wikipedia.py`) | `candidatos`, listas «List of … albums» y artículos de Wikipedia (API por lotes de 20) | `candidatos` **entero otra vez**, `cache/criticas_wikipedia.json` (1,3 MB), `referencia_wikipedia.json` |
| `busqueda_inversa` | `candidatos`, `fuentes.yaml` (17 revistas), `cache/busqueda_inversa.json` | `candidatos` **entero otra vez**, `estado_fuentes.json → busqueda_inversa` |
| `http.py::Navegador` | `cache/http/<sha1>.json` | un fichero JSON por URL con el texto entero |
| `candidatos_io`, `punto_control`, `volcado_mb` | ver tabla de abajo | |

### 2. Hechos medidos con los datos reales (rama `datos`, 13-dic)

1. **Hay dos cachés del mismo dato de MusicBrainz**: cada respuesta se guarda entera en `cache/http/` (un fichero por URL, parte de los 127.357 ficheros) **y** un resumen en `cache/musicbrainz.json` (26 MB, reescrito entero cada 2 min y al parar). Lo mismo con Deezer (`http` + `radar_deezer.json` 2,9 MB), Wikipedia (`http` + `criticas_wikipedia.json`) y Bandcamp (`http` + `bandcamp.json` 2,3 MB). Son **cuatro «bases de datos» hechas con JSON** más la caché de URLs.
2. **El último `estado_fuentes.json` (de una ejecución parcial) dice: 2.904 consultas a MusicBrainz, 2.903 reales, 1 de caché; 19.063 peticiones HTTP totales.** Es decir, la caché HTTP de MusicBrainz **no funcionó esa vez** (caducó o no estaba) y todo dependió de `musicbrainz.json`. La caché HTTP duplicada no aporta en MusicBrainz y sí cuesta espacio en git y en la caché de Actions.
3. **Menciones (titulares de noticias): 5.008, sin pareja 3.763 (75 %)**. Tres de cada cuatro menciones se leen, se normalizan y se tiran. Sirven solo para añadir una fuente a un disco que ya existe. Coste de leerlas: parte de los ~63 min de lectura de fuentes. Por medir: cuántas de esas fuentes (noticia) aportan algo más que menciones.
4. **`busqueda_inversa` no deja rastro en `datos`**: no existe `data/cache/busqueda_inversa.json` y `estado_fuentes.json` no tiene la clave `busqueda_inversa`. La fase está en `FASES` pero, en los datos publicados, **o nunca se ha ejecutado o su salida no se guarda** (no está en la lista de datos de la rama). Hasta comprobarlo, no se puede decir que aporte reseñas (por medir en la próxima completa; es la primera tarea de abajo).
5. **El índice local del volcado de MusicBrainz está apagado en producción**: `recoger._indice_local` lee `enriquecimiento.musicbrainz_indice`, y esa clave **no existe en `data/config.yaml`**; además ningún workflow construye el fichero. Es ~160 líneas (`volcado_mb.py`) + 30 de `musicbrainz.py` + pruebas que no se ejecutan nunca de verdad.
6. **`volcado_mb.py` está roto por dentro**: tiene dos bloques `if __name__ == "__main__"`; el primero siempre sale con `sys.exit`, así que `construir()` (el modo que `Indice` necesita) **no se puede lanzar desde la línea de órdenes**; `import gzip` está repetido; hay dos formatos de índice (`guardar_indice` JSONL.gz y `Indice.guardar` JSON.gz) y solo el segundo se lee.
7. **El 31 % de «no encontrado» se reintenta a los 10 días** (`dias_reintento_musicbrainz`), con dispersión y duplicación opcionales (`dispersion_…`, `factor_…`): tres mandos para un problema que desaparecería con el volcado (un «no encontrado» frente a un universo completo es definitivo).
8. **Tiempo** (de `docs/arquitectura.md` §5 bis y §8, carga #89 y #96; `data/metricas_carga.json` **no existe aún en `datos`**, así que no hay medida por servicio): leer fuentes 63 min, MusicBrainz 14–250 min según cuántas caduquen a la vez, menciones 15 min (ya corregido a < 1 s con `indexar_discos`). Todo dentro de `recoger`, **en serie**: primero todas las fuentes, luego MusicBrainz, luego reglas. MusicBrainz, Bandcamp y Deezer son servidores distintos y ya solo Bandcamp se solapa (`en_paralelo`).
9. **`criticas` y `busqueda_inversa` reescriben el fichero de candidatos entero** (58 MB en `datos`; en la web 13.013 discos) para añadir unas decenas de reseñas, cada una sin saber de la otra. Tres fases escriben el mismo fichero: `recoger` → `criticas` → `busqueda_inversa`; el orden importa pero no está declarado.
10. **`candidatos.json` en `datos` sigue siendo un fichero único de 58 MB** aunque `candidatos_io` los trocea por mes: el troceado existe en código, pero lo publicado es el fichero antiguo (el troceo ocurre al subir; comprobar en la próxima carga). Pasa del aviso de 50 MiB de GitHub.

### 3. Línea a línea: módulo | líneas | se usa | problema | decisión

| Módulo | Líneas | Se usa | Problema (comprobado) | Decisión |
|---|---|---|---|---|
| `recoger.py` | 816 | Sí, es el corazón | `main()` hace **8 cosas** (leer, caché de lecturas, aviso de caída, limpiar/agrupar, reglas por fuente, MusicBrainz+Bandcamp, reglas por MB, menciones, listas anuales, descartados, estado) en una sola función imposible de probar por partes; lectura y escritura de JSON repetidas 6 veces con rutas a mano (`json.load(open(...))` sin cerrar); `_codigo_parcial` sin uso; `_slug` duplicado con `lectores._slug`; reglas de fecha/EP/idioma mezcladas con la red | **Reescribir** en tres etapas con contrato (§5): `leer` → `unir` → `decidir`. Mantener las reglas (`_disco`, `_fusionar`, `emparejar_mencion`) como funciones puras |
| `lectores.py` | 856 | Sí (5 lectores) | Mezcla en cada lector la **descarga** (red, paginación, ventana de fechas) y la **interpretación** (regex, campos, portada, frase). Cambiar un regex obliga a subir `VERSION_LECTURA` y releer **toda** la fuente (la huella incluye la definición entera y la versión). `leer_sonda`, `fecha_de_pagina`: sin pruebas propias; 7 de 81 fuentes inactivas (`countryuniverse`, `bluegrasstoday`, `sleazeroxx`, `rockandbluesmuse`, `punkrocktheory`, `paste_mejores`, `folkandtumble`) | **Reescribir** separando `descargar(fuente)` (guarda páginas en bruto) de `interpretar(página, regla)` (puro); **borrar** las 7 fuentes inactivas de `fuentes.yaml` (pasan a `fuentes_candidatas.yaml`, que ya existe) |
| `http.py` | 413 | Sí, todo pasa por él | Bien resuelto y ya corregido: ETag/If-Modified-Since (E1), retroceso exponencial con aleatoriedad, tope de espera, cortacircuitos por servidor, contadores por host, bloqueo/captcha sin saltar. **Problemas**: la caché es un fichero JSON por URL con el texto entero (127.357 ficheros, ~1,2 GB de historial en git); la edad se guarda dentro del JSON (bien) pero se lee el fichero entero para saber si caducó; `get` y `_pedir` mezclan caché, robots, bloqueo, caída y retroceso en ~150 líneas; contadores se pierden al acabar el proceso (no hay `metricas_carga.json` real) | **Mantener** la lógica de cortesía (ritmo, robots, bloqueo, retroceso, ETag); **reescribir solo el almacén**: la caché pasa a la tabla `http_cache` del almacén (§4). `Navegador.get` no cambia de firma |
| `musicbrainz.py` | 297 | Sí | Cache propia `musicbrainz.json` encima de la caché HTTP (duplicada, hecho 1); se reescribe entera (26 MB) cada 2 min; `buscar` mezcla política de reintento (3 parámetros), búsqueda local, búsqueda API y completar; recursión `buscar(titulo, artista)` para «intercambiable» | **Reescribir** sobre el almacén: tabla `mb_rg` y `mb_artista`, una fila por clave, escritura incremental; la política de reintento pasa a una sola regla (§4). Mantener `_elegir`, `creditos_de`, `_servicio` |
| `volcado_mb.py` | 163 | **No en producción** (hecho 5); solo pruebas | Doble `__main__`, `import gzip` repetido, dos formatos de índice, `construir` inalcanzable desde consola, ningún workflow lo alimenta | **Borrar** tal cual; el volcado entra como carga a la tabla `mb_universo` del almacén (§4), con su propio paso de carga y un único formato |
| `radar.py` | 269 | Sí (3 radares = 3 de las 81 fuentes, pero 52.000 de los 77.563 items: `radar_deezer` 11.001, `radar_musicbrainz` 8.364) | Leen `cache/musicbrainz.json` y `discos.json` para decidir «artistas de interés» (**acoplamiento circular**: la recogida depende de lo que la recogida clasificó la vez anterior); `artistas_de_interes` se recalcula 3 veces por ejecución leyendo 26 MB cada vez; Deezer reescribe su caché con `open(..., "w")` sin atomicidad; `leer_radar_deezer` pide 1 búsqueda + 1 álbumes + 1 relacionados por artista (hasta ~3.000 llamadas a 0,25 s) | **Reescribir**: «artistas de interés» sale de **una consulta** a la tabla `artista`; el radar de MusicBrainz sale del volcado (`mb_universo` filtrado por fecha y etiquetas) y deja de pedir 12 meses × 5 páginas a la API; mantener Deezer y ListenBrainz (datos que el volcado no tiene) |
| `busqueda_inversa.py` | 223 | Sí, en `FASES`; **sin rastro en `datos`** (hecho 4) | Lee y reescribe todos los candidatos; una caché más (`busqueda_inversa.json`) con otra política de reintento (30 días/1 día/90 días: 3 números más); `coincide` es útil y probado | **Mantener la lógica** (`coincide`, `elegir_discos`, `pendiente`); **mover** su caché a la tabla `consulta_inversa` y que **escriba reseñas** en la tabla `resena`, no en el fichero de candidatos |
| `criticas_wikipedia.py` | 420 | Sí | Analizador de plantillas wiki propio (`_balanceado`, `_partir`, `parametros`: ~120 líneas) probado por 3 ficheros; reescribe candidatos enteros (hecho 9); lee una tabla de una página y luego otra por lotes: dos caminos para lo mismo (`leer` uno a uno, API por lotes) | **Mantener el analizador** (`criticas`, `nota`, `cita`); **reescribir `main`**: misma tabla `resena` que el resto; **borrar el camino uno a uno** cuando la API por lotes sea la norma (decidido el 13-dic) |
| `candidatos_io.py` | 127 | Sí (todos pasan por él) | Es un **almacén hecho a mano** (carpeta temporal, renombrados, `.viejo`/`.nuevo`, recuperación) para suplir lo que una base de datos da gratis; aun así la carpeta no se publica troceada (hecho 10); se lee todo para cambiar un disco | **Borrar al final** (paso M7): la tabla `disco` lo sustituye. Hasta entonces, mantener |
| `punto_control.py` | 84 | Sí (pipeline lanza cada fase con él) | Útil pero **frágil**: solo vacía lo que cada fase `registrar`; `os._exit` sin cerrar; con una base de datos cada escritura ya es un punto de control y no hace falta vaciar nada | **Mantener hoy; reducir a «SIGTERM → cerrar y salir con 75»** cuando exista el almacén (M5) |
| `data/fuentes.yaml` | 1.315 | Sí | 81 fuentes: 41 `texto`, 24 `rss`, 9 `wp_rest`, 3 `shopify`, 1 `sonda`, 3 radares; roles: 31 reseña, 20 lista anual, 14 listado, 9 noticia, 6 sello; 7 inactivas; cada fuente repite regex largos; una fuente cambia de formato y nadie se entera salvo `evaluar_caida` | **Mantener** (es la configuración correcta); borrar inactivas; añadir por fuente `ultima_vez_ok`/`items_medios` en el almacén, no en el yaml |
| `data/config.yaml` | 470 | Sí | Claves duplicadas por la historia: reintentos de MusicBrainz (3), de búsqueda inversa (3), de lecturas (30 h), de HTTP (20 h), `cache_404_horas`, `horas_validez_lecturas`… = **cinco relojes de caducidad distintos** para la misma pregunta («¿lo vuelvo a pedir?»); `enriquecimiento.musicbrainz_indice` ausente | **Reducir** a una sección `caducidad:` con un valor por servicio (§4) |

### 4. Qué debería hacer esta fase (de `docs/requisitos.md` y `docs/arquitectura.md`) y rediseño

**Debería** (requisitos P y criterios 1–10 de §7): (a) recoger **todo** lo publicado en el mundo en inglés que encaje en la taxonomía, no solo lo que alguien reseña; (b) no repetir peticiones; (c) que una parada no pierda trabajo; (d) saber de dónde sale cada dato; (e) que cambiar una regla no obligue a volver a descargar; (f) respetar a cada servidor. Hoy **(e) y (c) fallan**, **(a)** depende de 3 radares con tope y de 74 fuentes de texto, y **(d)** está repartido en `fuentes` por disco.

**Principio del rediseño (decisión):** un único fichero **DuckDB** `almacen.duckdb` (no SQLite: lee Parquet/JSON/`tar.xz` en columnas, consultas analíticas de `validar` en milisegundos, y escribe un solo fichero). Vive **fuera de git** (caché de Actions + artefacto de release `almacen-AAAA-MM-DD`; git de `datos` solo guarda lo que la web necesita). `git` deja de guardar candidatos, cachés HTTP, cachés de MusicBrainz/Deezer/Bandcamp/Wikipedia, lecturas y búsqueda inversa: **9 de los 15 ficheros/carpetas de trabajo**.

**Tablas (solo las de esta fase):**

| Tabla | Clave | Columnas | Sustituye a |
|---|---|---|---|
| `pagina` | `url` | `servicio`, `estado`, `fecha`, `etag`, `last_modified`, `cuerpo` (comprimido) | `cache/http/*` (127.357 ficheros) |
| `item` | `fuente`, `url`, `artista`, `titulo` | los campos de `Item`, `leido_en`, `version_lector` | `cache/lecturas/*` + parte de `candidatos` |
| `fuente_estado` | `fuente` | `estado`, `items`, `paginas`, `ultima_ok`, `historial_items`, `aviso` | `estado_fuentes.json` |
| `mb_universo` | `rg_id` | título, artistas, tipo, fecha, etiquetas, `volcado` (fecha del volcado) | `volcado_mb`, `radar_musicbrainz`, la mayor parte de las 8.409 llamadas |
| `mb_rg`, `mb_artista` | `clave`, `mbid` | resumen actual de `musicbrainz.json` | `cache/musicbrainz.json` |
| `consulta` | `servicio`, `clave` | `resultado` (hallado/no/error), `fecha`, `intentos` | cachés de «no encontrado» de MB, Deezer, Bandcamp, búsqueda inversa |
| `disco` | `id` | campos de candidato, `fecha`, `origen_fecha`, `mbid`, `motivo_descarte` (NULL = aceptado) | `candidatos`, `descartados.json` |
| `resena` | `disco_id`, `fuente`, `medio` | `nota`, `url`, `frase`, `via` (feed / wikipedia / inversa) | reseñas dentro de cada candidato |
| `llamada` | `ejecucion`, `servicio` | `reales`, `de_cache`, `errores`, `segundos` | `metricas_carga.json` (inexistente) |

**Contratos entre fases (una tabla de entrada, una de salida, un número de versión):**
`leer` produce `item` (+ `pagina`) · `unir` lee `item`, produce `disco` y `descartes` provisionales · `emparejar` lee `disco` + `mb_universo`, rellena `mbid` · `decidir` aplica las reglas de fecha/EP/idioma y marca `motivo_descarte` · `criticas` y `busqueda_inversa` **solo insertan en `resena`** (nadie reescribe `disco`). Cada fase guarda `(fase, version_codigo, filas_entrada, filas_salida, fin)` en `llamada`/`ejecucion`: una parada deja las filas ya insertadas y la siguiente continúa donde quedó; `punto_control` deja de vaciar cachés.

**Solapamiento por servicio** (ahora las fases van en serie aunque usen servidores distintos): se ejecutan **por servicio**, no por fase, con el cubo de fichas de `Navegador` que ya existe: `leer` fuentes (cada web, su ritmo) ∥ MusicBrainz (volcado local + API solo para lo que falte) ∥ Deezer/ListenBrainz ∥ Bandcamp ∥ Wikipedia (`criticas`) ∥ revistas (`busqueda_inversa`). `criticas` solo necesita `disco` ya unido y `busqueda_inversa` solo los discos sin reseña; ambas pueden empezar en cuanto `unir` termina y correr mientras `emparejar` espera a MusicBrainz. Tiempo objetivo: el del servidor más lento (hoy MusicBrainz, 14–250 min), que baja a **minutos** si el 69 % de aciertos se resuelve en local y solo el 31 % «no encontrado» se vuelve a mirar al llegar un volcado nuevo (no cada 10 días).

**Caducidad única:** `caducidad: {servicio: {hallado_dias, no_hallado_dias, error_horas}}` en `config.yaml`; sustituye los 5 relojes actuales. «No encontrado» frente al volcado completo no caduca hasta el volcado siguiente.

### 5. Qué se borra, qué se reescribe, orden de migración

**Se borra:** `volcado_mb.py` (163 líneas) y sus 2 ficheros de prueba, `candidatos_io.py` (127, al final), `cache/http/` + `cache/lecturas/` + los 5 `.json` de caché del repositorio de datos, 7 fuentes inactivas, las 3 claves de reintento de MusicBrainz y las 3 de búsqueda inversa, `_codigo_parcial`, el camino «un artículo cada vez» de `criticas`, `_slug` duplicado.
**Se reescribe:** `recoger.py` (en 3 etapas puras), la separación `descargar`/`interpretar` de `lectores.py`, el almacén de `http.py`, `musicbrainz.py` y `radar.py` (sobre tablas).
**Se mantiene:** reglas de `_disco/_fusionar/emparejar_mencion`, `coincide`, el analizador de plantillas, `creditos_de`, `_elegir`, toda la política de cortesía de `Navegador`, `fuentes.yaml`.

Orden en pasos pequeños, cada uno con su prueba y sin romper el anterior (los JSON se siguen escribiendo como **exportación** hasta M7):

| Paso | Qué | Prueba que lo valida |
|---|---|---|
| M0 | Medir sin cambiar nada: `metricas_carga.json` real, `busqueda_inversa` rastreada, % de caché HTTP de MusicBrainz | La próxima carga deja `llamada` con reales/caché por servicio y la fase `busqueda_inversa` deja filas |
| M1 | `scraper/almacen.py` (DuckDB, `abrir()`, esquema versionado, escritura por lotes) | Prueba: crear, insertar 10.000 filas, cortar a mitad y reabrir sin pérdida |
| M2 | Caché HTTP en `pagina` (misma firma de `Navegador.get`) | `tests/test_http.py` pasa sin cambios; 1 fichero en vez de 127.357 |
| M3 | `musicbrainz.py` sobre `mb_rg`/`mb_artista`/`consulta`; una sola caducidad | Misma salida que con JSON sobre 500 discos de muestra |
| M4 | Volcado de release-group → `mb_universo` (workflow mensual, un único formato) y emparejado local primero; borrar `volcado_mb.py` | Medida: % de discos resueltos en local y mismo MBID (la prueba `medir` actual, ahora sobre datos reales) |
| M5 | `criticas` y `busqueda_inversa` escriben en `resena`; `punto_control` se reduce | Dos fases en paralelo sobre la misma tabla sin pisarse |
| M6 | `recoger` en `leer`/`unir`/`decidir` sobre tablas; lectores separados en descargar/interpretar | Cambiar un regex relee 0 páginas (se reinterpreta desde `pagina`) |
| M7 | Sale `candidatos_io`, `cache/*` de git; git de `datos` solo exporta lo de la web | `tests/test_separacion_codigo_datos.py` actualizado; `datos` no crece |

### 6. Correcciones a lo escrito antes (para no repetir errores)

- «Sin peticiones condicionales (ETag/If-Modified-Since)» (hallazgo 1 de «Procesos de datos») **ya no es cierto**: `Navegador.get` las envía y acepta 304 (E1).
- «Sin reintento con retroceso exponencial» **ya no es cierto**: `_retroceso` con aleatoriedad, tope y cortacircuitos están hechos.
- «21.839 consultas» vs llamadas reales: la última medida disponible en `datos` (2.904 / 2.903 reales / 19.063 peticiones) es de una ejecución parcial y **no es comparable** con las de #96.
- «Las fases no se solapan»: dentro de `recoger` sí hay solape (Bandcamp ∥ MusicBrainz, 8 hilos, fuentes con `hilos_fuentes`); entre fases no.
- `data/metricas_carga.json` figura como hecho (N9.81-A7 en código) pero **no existe en `datos`**: falta una carga que la escriba y se publique.

## N9.102-2 Auditoría y rediseño: clasificación y reseñas (13-dic-2026)

Medido el 13-dic-2026 sobre `data/discos.json` (13.013 discos; 12.728 publicados), `candidatos.json` (18.637), `mapeo_etiquetas.csv` (12.978 etiquetas) y `validacion.json`, rama `datos` (`4195d846d`). Cálculos locales, sin red ni cargas. Complementa N9.81-C (que ya describe el algoritmo): aquí solo lo que cambia el rumbo.

### 1. Cómo funciona hoy, en corto

1. **Obtener etiquetas.** Cuatro canales: (a) las de la propia web que anuncia el disco (`etiquetas_originales`, origen «fuente», peso 3); (b) MusicBrainz y Bandcamp (`etiquetas_musicbrainz_bandcamp`, las 3 primeras pesan 2, el resto 1); (c) `etiquetas_extra` de `enriquecer.py`: Deezer, Discogs, TheAudioDB, Wikidata; (d) descripciones (alias de 2+ palabras en texto libre).
2. **Normalizar.** `normalizar` + alias de la taxonomía (329) + mapeo CSV (una etiqueta se resuelve una vez: regla, Wikidata, palabras, Claude).
3. **Decidir.** Suma de puntos por subgénero según el origen; máximo 4; secundarios con ≥ 50 % del principal; regla de géneros ajenos; familia por subgéneros claros y, si no hay, por la fuente.
4. **Mostrar.** `subgeneros`, `familias`, `subgeneros_frontera` en `discos.json`; la web filtra por ellos.

### 2. Medidas reales (lo que el usuario preguntó)

| Qué | Medido hoy | Mínimo / objetivo | Lectura honesta |
|---|---|---|---|
| Discos con alguna reseña | **5.736 de 13.013 = 44,1 %** (5.727 de 12.728 publicados = 45,0 %) | 50 % | El «46 %» de N0.24 era del 8-dic; hoy no llega. Pero la comprobación `resenas_cobertura` mide otra cosa (**67,1 %** de los 8.513 discos «con fuente editorial») y por eso sale «ok». Hay **dos cifras para la misma idea**; el usuario ve la mala. |
| Reseñas por disco | 0: 7.277 · 1: 3.918 · 2: 793 · 3: 270 · 4: 182 · 5: 118 · 6+: 455. Media validada 2,1 (solo entre los que tienen). | ≥ 3 en conocidos | El 68 % de los discos con reseña tiene **una sola**: no se puede hablar de nota ni de «según N reseñas». Solo 1.025 discos tienen ≥ 3. |
| Discos que son solo «listado» (sin ninguna fuente de reseña) | 6.882 (52,9 %) | ≤ 40 % (`solo_radar`) | La web publica la mitad de los discos sin una sola crítica. La comprobación mide 33,3 % porque cuenta distinto. |
| Cobertura por familia | country 63 %, metal 57 %, blues 54 %, folk 51 %, hardrock 40 %, punkgarage 39 %, rock 27 %, indiepop 26 %, synthdark 15 % | 50 % | El hueco está en **indie, synth y rock**: las familias que más discos tienen (indiepop 2.224) son las menos reseñadas. Las webs que sí tenemos son de country/metal/blues. |
| Origen de las 11.885 reseñas | 6.874 directas (webs propias), 4.820 vía Wikipedia (plantilla «Album ratings»), **191 de AnyDecentMusic** | — | El agregador aporta 1,6 %. 918 discos tienen «agregador integrado» pero el lector solo extrae 191 reseñas: infrautilizado. Wikipedia es la mayor fuente de medios grandes (AllMusic, Pitchfork, Clash, Paste…) pero solo para discos que ya tienen artículo. |
| Reseñas con nota / con frase | 2.186 discos con alguna nota; 67,2 % de reseñas con frase | — | La nota numérica solo la tienen 2.186 discos (16,8 %). |
| Acierto de la muestra de referencia | **115 de 147 = 78,2 %** (`muestra_de_referencia`: **fallo**) | 85 % | En N9.81-C figuraba 89,9 %: era con otra muestra o con otro código; hoy cae por fallos concretos (ver 4). Solo 147 filas para 54 subgéneros: ~3 por subgénero, no mide nada por subgénero. |
| Sin subgénero | **1.391 (10,7 %)**: country 899, blues 276, metal 127, hardrock 87, synthdark 2. 117 no tienen ninguna etiqueta; 944 tienen etiquetas de servicios. 815 de ellos sí tienen reseñas. | < 8 % | El «535» citado no se reproduce: hoy son 1.391 (el 535 sería otra definición, p. ej. los que además no tienen familia por defecto). Hay que fijar **una** definición en `validar`. |
| Mapeo | 12.978 etiquetas, 0 pendientes; **12.158 = «ninguno» (93,7 %)**, 820 con subgénero | — | El mapeo es sobre todo un **cubo de basura**: nombres de grupos, meses («Oct25», «Mar25»), notas («3.0», «3.5»), secciones («Bands & Artists», «Blogs», «Self Release»). |
| Etiquetas de ruido en discos | De 164.500 usos de etiqueta en discos: 33.635 «ninguno» (20 %), 20.102 desconocidas (12 %), 3.114 ignoradas. Origen «fuente»: **43.866 usos y solo 4.416 (10 %) son alias; 36.000 (82 %) son ruido o desconocidas**. MusicBrainz: 24.759 usos, 9.099 «ninguno» (37 %). | — | La etiqueta de la web de la fuente sirve de poco y, aun así, tiene el **peso más alto (3)**. Hoy no daña porque casi nunca coincide con un alias, pero es un peso sin evidencia. |
| Etiquetas «ninguno» que deberían ser genéricas | En discos sin subgénero y con etiqueta de servicio: «blues» 235, «metal» 56, «alternative» 45, «jazz» 42, «pop» 36, «country music» 26, «American Metal» 133 (mapeo) | — | `blues` y `country music` son **genéricas que no llegan a familia** porque el mapeo las marcó «ninguno» antes de ser genéricas; «metal» y «alternative» tampoco. Es un error de datos, no de modelo. |
| Origen de las etiquetas extra | Deezer 9.345, Discogs 4.956, TheAudioDB 3.378, Wikidata 3.312; **Last.fm 0, iTunes 0** | — | Last.fm y iTunes están en código, config y pesos, pero no producen nada (sin clave `LASTFM_KEY`; iTunes sin activar). |
| Discos con etiquetas de servicio por origen en un disco | Discogs en 2.248 usos (1,4 %) | — | Discogs tiene los **estilos** (≈ 500, vocabulario muy cercano a nuestra taxonomía) pero solo entran para un 17 % de los discos. |

### 3. Qué se usa de verdad, qué es código muerto, qué dato nadie lee

| Módulo / dato | Líneas | Se usa | Problema | Decisión |
|---|---|---|---|---|
| `scraper/clasificar.py` | 406 | Sí (fases `clasificar`, `clasificar_2`) | Mezcla en un solo sitio: leer etiquetas, normalizar, puntuar, decidir entrada/descarte y escribir ficheros. La evidencia de cada decisión (`puntos`) se calcula pero **no se guarda por disco**: no se puede responder «¿por qué este disco tiene este subgénero?». Un fallo en un disco para todo. | **Reescribir en tres capas** (ver 5): `evidencias` → `decidir` → `aplicar`. Guardar `evidencia` por disco. |
| `scraper/mapear.py` | 275 | Sí (fase `mapear`) | Resuelve la etiqueta una vez, pero sin confianza ni sin fecha de caducidad: una respuesta errónea del LLM (72 % de acierto medido, 71,7 %) vive para siempre; «ninguno» sin distinguir «ruido» de «genérica» de «otro género». | Mantener; **ampliar el valor del mapeo** a `{tipo, subgenero, confianza}` (tipo: subgénero / genérica / ajeno / ruido / persona-lugar). |
| `scraper/etiquetas_llm.py` + `llm.py` | 92 + 143 | `etiquetas_llm` sí (Action semanal, 3.021 respuestas); `llm.py` (API de pago) **desactivado por decisión del usuario** | `llm.py` es código muerto por regla del usuario («no gastar dinero»); sus pruebas siguen costando mantenimiento. | **Borrar `llm.py`** y su prueba (el usuario ya lo descartó); dejar `etiquetas_llm`. |
| `scraper/migrar_taxonomia.py` | 289 | **Solo sus pruebas** (`tests/test_taxonomia_propuesta.py`); nadie lo llama en el pipeline | Migración puntual ya hecha (taxonomía de 9 familias aplicada). | **Archivar/borrar** con su prueba; la lección queda en este documento. |
| `scraper/simular_taxonomia.py` | 184 | Sí, pero solo desde `validar` (`taxonomia_util`) | Sirve para decidir una taxonomía nueva; hoy compara con `taxonomia_propuesta.yaml`. | Mantener como herramienta de «proponer subgéneros» (la regla «nunca crear, solo proponer») pero **fuera de `scraper/` común**; ejecutar solo bajo demanda. |
| `data/taxonomia_propuesta.yaml` | 281 | Solo la simulación | Duplica la taxonomía y envejece. | Mantener hasta que el usuario decida; no se lee en el pipeline. |
| `scraper/consolidar.py` | 203 | Sí (unir duplicados, «no es nuevo») | Es de otro bloque (duplicados); aquí solo: apartar «deluxe»/recopilatorio es **decidir contenido**, no clasificar. | Fuera de este bloque (ver bloque de datos/duplicados). |
| `scraper/enriquecer.py` (parte etiquetas) | 527 (~250 de etiquetas) | Sí: Deezer, Discogs, TheAudioDB, Wikidata. **Last.fm e iTunes: sin efecto** | Cuatro «Extras» con cuota propia; Last.fm necesita clave que no existe; Discogs entra poco; ninguna fuente tiene **peso aprendido**. | Quitar Last.fm/iTunes del flujo de etiquetas (o conseguir clave); aprender el peso de cada fuente (ver 5). |
| `scraper/resenas.py` | 76 | Sí (agregador) | Un único agregador y un único selector; extrae 191 reseñas con 918 discos que lo tienen. | Ampliar a más agregadores (ver 6). |
| `scraper/criticas_wikipedia.py` | 420 | Sí (4.820 reseñas) | Solo para discos con artículo. | Mantener; ampliar con Wikidata → enlaces. |
| `data/taxonomia.yaml` | 539 | Sí | 54 subgéneros, 9 familias, 329 alias; **los pesos, las listas de ajenos y las palabras de género están dentro de la taxonomía** (mezcla contenido con política). | Separar en `data/clasificacion.yaml` (política: pesos, umbrales) y dejar la taxonomía solo con lo musical. |
| `data/mapeo_etiquetas.csv` | 12.979 | Sí | 93,7 % «ninguno»: ruido guardado para siempre; sin tipo ni confianza. | Añadir columnas `tipo` y `confianza`; ver 5. |
| `data/revision_clasificacion.csv` | 163 | Sí (`muestra_de_referencia`) | 162 filas; columna `resultado` sin uso (veredicto vacío); solo 69 cuentan para la nota. | Ampliar a 300 estratificadas (T-C3 de N9.81-C, aún sin hacer). |

### 4. Por qué falla la muestra (78,2 % frente a 85 %)

Los 32 fallos son de tres tipos, todos con causa conocida y arreglable con evidencia, no con más reglas:
- **Falta un subgénero que existe en la etiqueta** («le falta synthwave», «glam-sleaze»): la etiqueta llega de un servicio con peso 1 y el filtro `apoyo_minimo_relativo` (0,5) la elimina frente a una de peso 3.
- **Sobra uno** («sobra classic-rock», «sobra punk», «sobra post-rock|post-hardcore»): una sola etiqueta de peso 1–2 basta para entrar, sin segunda fuente que la confirme.
- **Falta la familia** («falta la familia synthdark»).

Raíz común: se suman **puntos de etiquetas** sin pedir **acuerdo entre fuentes independientes**. Dos etiquetas del mismo origen (p. ej. dos de MusicBrainz) cuentan como dos; dos fuentes distintas que dicen lo mismo no cuentan más que eso. Y los pesos (3, 2, 1) son una opinión, no una medida.

### 5. Rediseño propuesto: evidencias ponderadas por fuente, con confianza y rastro

**Principio.** Un disco no «tiene puntos»: tiene una **lista de evidencias**, cada una con *quién lo dice*, *qué dice*, *cuánto se fía de quien lo dice* y *a qué subgénero apunta*. La decisión es una función pura de esa lista y de una política en yaml. Todo queda guardado por disco.

**Contrato de datos (por disco, en `discos.json`):**
```
evidencia: [ {fuente: musicbrainz, etiqueta: "synthwave", rama: "subgenero", id: synthwave, peso: 0.7} , ... ]
decision:  {subgeneros: [{id, confianza: 0.0-1.0, apoyos: ["musicbrainz","deezer"]}], familias: [...], version_reglas: "…"}
motivo_sin_subgenero: "solo_genericas" | "sin_etiquetas" | "ajeno" | "baja_confianza" | null
```
Reglas del contrato: toda etiqueta usada por una decisión aparece en `evidencia`; `confianza` ∈ [0,1]; un subgénero con `apoyos` de una sola fuente tiene tope de confianza (por defecto 0,5); `motivo_sin_subgenero` es obligatorio cuando `subgeneros` está vacío (hoy 1.391 discos sin motivo).

**Puntuación.** `confianza(sub) = 1 − Π(1 − peso_fuente × peso_etiqueta)` sobre fuentes **distintas** (una fuente cuenta una vez por subgénero, con su mejor etiqueta). Entra con `confianza ≥ umbral_entra` (0,45); secundario con ≥ `umbral_secundario` (0,6 × la del principal). Dos fuentes independientes de peso medio suman más que una de peso alto: eso corrige los «sobra X» y los «falta X».

**Pesos aprendidos, no inventados.** Hoy 3/2/1 a mano. Se miden sobre la muestra de referencia: peso de cada fuente = su precisión (cuando la fuente dice X, ¿el esperado incluye X?). Guardar en `data/clasificacion.yaml → fuentes: {musicbrainz_top: 0.75, discogs: 0.8, fuente_web: 0.25, …}`; una prueba de calibración recalcula y avisa si el peso se aleja más de 0,15. La fuente web (origen «fuente»), con 10 % de etiquetas útiles, baja de 3 a ~0,25 salvo que sea especializada (country, metal).

**Mapeo con tipo y confianza.** `mapeo_etiquetas.csv` pasa a `etiqueta, tipo, subgenero, confianza, origen, fecha`. `tipo` ∈ {subgenero, generica(familia), ajeno, ruido, entidad(persona/lugar/sello)}. Con esto «blues»/«country music»/«metal» dejan de ser «ninguno»: son `generica` de su familia, y los 1.391 sin subgénero se reparten en motivos medibles. Las de origen `llm` con confianza < 0,6 se rehacen en la siguiente pasada de la Action.

**Taxonomía cerrada, intacta.** Ningún cambio crea subgéneros. Cuando evidencias fuertes apuntan a algo que no existe (p. ej. Discogs «Ska» sin sitio), se guarda como `propuesta` con su recuento, no como subgénero.

**Familia sin subgénero.** Hoy 1.391 discos reciben familia por la fuente. En el diseño nuevo la familia sale de `generica` con confianza y se marca `familia_por: fuente|generica|subgenero`; el filtro de la web puede mostrarlos (están en su familia) sin inventar un subgénero.

**Estilos de Discogs como vocabulario.** Discogs es la fuente con mejor tasa de acierto relativa (Discogs: 849 de 2.248 usos son alias, 38 %; MusicBrainz 40 %; fuente web 10 %) pero solo cubre el 17 % de los discos. Priorizar su cobertura (volcado mensual CC0) antes que Last.fm.

### 6. Reseñas: cómo llegar de 44 % a ≥ 55 % y a ≥ 3 por disco

1. **Una sola cifra.** `validar` publica `discos_con_resena_pct` (hoy 44,1 %) como la medida del requisito; `resenas_cobertura` pasa a ser un desglose. Se acaba la contradicción 44 % / 67 %.
2. **Dónde están las reseñas que faltan** (indie, synth, rock, 26 %/15 %/27 %): las fuentes de `fuentes.yaml` son de country/metal/blues. Añadir fuentes de reseña de indie/rock/synth con lector ya existente (WordPress/RSS): se miden primero con una **prueba de rendimiento**: de los 7.277 discos sin reseña, cuántos tendrían reseña si la fuente X tuviera lector (cruce por artista+título sobre los candidatos ya recogidos; sin red).
3. **Agregadores** (más rendimiento que webs sueltas). AnyDecentMusic ya está; pasa de 191 a todas las páginas que enlaza (918 discos con agregador integrado). Candidatos sin API de pago: Album of the Year y Metacritic (solo enlaces/medios, **respetando robots.txt y sin saltar bloqueos**), Wikipedia/Wikidata «Album ratings» (ya, 4.820). Si un agregador pide captcha: parar y avisar.
4. **Reseñas por Wikipedia más amplias.** Hoy solo discos con artículo; añadir los artículos de **lista anual** (`lista_anual`: 947 fuentes) como reseña de «lista» con peso propio.
5. **Mínimo de 3 solo para «Destacados»**; para el resto, mostrar «1 reseña» sin nota agregada (hoy el 68 % tiene una).
6. **Medir por familia y por mes** (ya existe `resenas_por_mes`): objetivo por familia ≥ 40 %.

### 7. Migración en pasos pequeños (cada uno se sube solo y no rompe la web)

| Paso | Qué | Prueba |
|---|---|---|
| 1 | Corregir el mapeo: «blues», «country music», «American Metal», «metal», «alternative» pasan de «ninguno» a genérica de su familia | `mapeo_sin_pendientes` + prueba: ninguna genérica nuestra queda «ninguno» |
| 2 | Añadir columnas `tipo`/`confianza` al CSV (leer los dos formatos) | prueba de lectura retrocompatible |
| 3 | Guardar `evidencia` y `motivo_sin_subgenero` en cada disco (sin cambiar la decisión) | prueba: mismos subgéneros que antes en los 13.013 discos |
| 4 | Contrato en `validar`: todo disco sin subgénero tiene motivo; todo subgénero tiene evidencia | comprobación nueva |
| 5 | Sacar pesos y umbrales a `data/clasificacion.yaml`; calibrar los pesos con la muestra | prueba de calibración |
| 6 | Cambiar la puntuación a «fuentes distintas» detrás de un interruptor (`modelo: puntos|evidencias`) | comparar los dos modelos sobre la muestra; el nuevo ≥ 85 % |
| 7 | Activar el modelo nuevo si gana en la muestra ampliada (300 filas) | `muestra_de_referencia` ≥ 85 % |
| 8 | Borrar `llm.py`, `migrar_taxonomia.py` y sus pruebas | `pytest` de GitHub verde |

### 8. Tareas nuevas propuestas (ids N9.102-2.x)

Ids propuestos (el coordinador los apunta en `data/tareas.yaml`, cada una con `valida`):

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.102-2.1 | Mapeo: genéricas nuestras que están «ninguno» pasan a genérica de familia | `mapeo_etiquetas.csv`, `mapear.py` | prueba: ninguna genérica queda «ninguno»; baja el nº de sin subgénero |
| N9.102-2.2 | Mapeo con `tipo` y `confianza` | `clasificar.py`, `mapear.py`, `etiquetas_llm.py`, CSV | lectura retrocompatible; LLM < 0,6 se rehace |
| N9.102-2.3 | Guardar `evidencia` y `motivo_sin_subgenero` por disco | `clasificar.py` | mismos subgéneros que antes en los 13.013 |
| N9.102-2.4 | Contrato en `validar` (motivo y evidencia obligatorios) | `validar.py` | comprobación nueva en verde |
| N9.102-2.5 | Política a `data/clasificacion.yaml` y calibración de pesos con la muestra | yaml, `clasificar.py`, prueba | cambiar un peso cambia el resultado; calibración sin desvío > 0,15 |
| N9.102-2.6 | Modelo de fuentes distintas (interruptor) y comparación | `clasificar.py` | nuevo ≥ 85 % en la muestra |
| N9.102-2.7 | Ampliar la muestra a 300 filas estratificadas | `revision_clasificacion.csv`, `validar.py` | ≥ 5 por subgénero; acierto por familia |
| N9.102-2.8 | Una sola cifra de reseñas por disco y desglose por familia | `validar.py` | `discos_con_resena_pct` = 44,1 % hoy; objetivo ≥ 55 % |
| N9.102-2.9 | Prueba de rendimiento de fuentes de reseña (sin red) sobre los 7.277 sin reseña | script en `scraper/`, informe | tabla fuente → discos ganados |
| N9.102-2.10 | Agregadores: leer los 918 discos con agregador y añadir otros (con robots.txt) | `resenas.py`, `config.yaml` | reseñas de agregador > 191, sin bloqueos |
| N9.102-2.11 | Quitar Last.fm/iTunes inertes y subir la cobertura de Discogs | `enriquecer.py`, config | etiquetas Discogs en > 17 % de discos |
| N9.102-2.12 | Borrar `llm.py` y `migrar_taxonomia.py` con sus pruebas | scraper, tests | Pruebas verdes en GitHub |


### 9. Hecho el 13-dic-2026: pasos 1, 2, 3 y 5 de la migración (N9.102-2.1, 2.2, 2.3, 2.5)

- **Política fuera del código (2.5).** `data/clasificacion.yaml` guarda `modelo`, pesos por origen, umbrales (`apoyo_minimo_relativo`, `ajenos_*`, `max_subgeneros`, `generica_fuerte_min_peso`…), troceo, desempate, límite de evidencia y los motivos de «sin subgénero». En `clasificar.py` ya no hay cifras de estas: si falta una clave, `KeyError` con su nombre. `taxonomia.yaml` queda con lo musical; lo que se escriba en su `reglas` gana (pruebas). La huella `version_reglas` incluye la política. Prueba: cambiar un peso o un umbral cambia el resultado (`tests/test_clasificacion_politica.py`).
- **Interruptor `modelo: puntos|evidencias`.** Por defecto `puntos` (el de producción). `evidencias` está reservado para N9.102-2.6 y pedirlo falla a propósito. No se cambió el comportamiento de producción.
- **Evidencia y motivo por disco (2.3).** Cada disco guarda `evidencia` (`fuente`, `etiqueta`, `peso`, `subgenero`, `via`: alias/mapeo/generica/mapeo_generica/descripcion/ajeno, `usada`; hasta 12) y `motivo_sin_subgenero` (`null` si tiene subgénero; si no: `ajenos`, `solo_genericas`, `sin_etiquetas`, `sin_reconocer`). Cuesta peso: `discos.json` de 41,9 a 55,7 MB en local (13.692 discos).
- **Mapeo con `tipo`, `familia` y `confianza` (2.2).** Columnas nuevas al final; un CSV antiguo se lee igual. `mapear.completar_mapeo` las rellena sola (idempotente; la ejecutan `clasificar`, `mapear` y `etiquetas_llm aplicar`). `confianza` solo donde está medida (llm 0,72; palabras 0,88; genérica exacta 1,0); el resto queda vacío, no inventado. Lo del LLM con confianza < 0,6 vuelve a «pendiente» (`mapear`); `etiquetas_llm` acepta una tercera cifra por respuesta.
- **Genéricas ya no son «ninguno» (2.1).** `tipo = generica` (con `familia`) si la etiqueta es una genérica de la taxonomía, lo es sin «music» («country music») o su primer antepasado en la cadena de Wikidata lo es («American metal → metal music»). El valor de `subgenero` sigue «ninguno» para que los demás lectores no cambien. Son 27 etiquetas.
- **Medida antes/después** (misma carga local de 13.692 discos; la publicada, 13.013, da 78,2 % en la muestra):

| | Antes | Después |
|---|---|---|
| Discos con subgéneros distintos (2.3, 2.5) | — | **0 de 13.692** cambian |
| Muestra de referencia (`muestra_de_referencia`) | 119 de 147 = 81,0 % | 119 de 147 = 81,0 % |
| Discos | 13.692 | 13.694 (2 rescatados por «country music») |
| Sin subgénero | 1.318 | 1.320 (+2 de esos) |
| Discos que ganan la familia country | — | 18 |
| Motivos de los sin subgénero | — | solo_genericas 877 · sin_reconocer 345 · sin_etiquetas 97 · ajenos 1 |

Lectura honesta: una genérica da **familia**, no subgénero, así que «sin subgénero» no baja (lo que mejora es que 877 de ellos tienen ya motivo y familia explicables) y la muestra no se mueve. 2.1 corrige datos, no el acierto; el 81,0 % solo subirá con 2.6/2.7.


## N9.102-3 Auditoría y rediseño: artistas, salida y persistencia (13-dic-2026)

Alcance: `artistas`, `portadas`, `informe`, `web`, `referencias`, `validar`, `auditoria`, `pipeline`, `util`, `ramas`, los cuatro workflows (`semanal`, `publicar`, `publicar-rama`, `pruebas`) y **cómo se guardan y suben los datos**. Sustituye a las tareas A12/A13 por la decisión de fondo N9.101 (almacén único). Medido el 13-dic-2026 sobre la rama `datos` (`git ls-tree -r -l origin/datos`) y sobre la copia local (`scraper.ramas superponer`: 20.132 ficheros).

### 1. Qué hay realmente guardado (medido)

La rama `datos` tiene **20.474 ficheros y 359,6 MB**. Por partes:

| Qué | Ficheros | MB | ¿Hace falta guardarlo? |
|---|---:|---:|---|
| `data/candidatos.json` (17.908 candidatos) | 1 | 58,0 | Sí, pero como tabla, no como un JSON que se reescribe entero cada fase |
| `data/discos.json` (13.013 discos) | 1 | 42,0 | Sí (es el resultado), como tabla |
| `data/artistas.json` | 1 | 12,3 | **Duplicado**: es una copia reducida de `data/cache/artistas.json` (12,4 MB) |
| `data/cache/*.json` (MusicBrainz 26,4, etiquetas extra 18,7, artistas 12,4, Deezer 2,9, Bandcamp 2,3, críticas 1,3) | 6 | 64,1 | Sí (semanas de red), como tabla `cache` |
| `data/*.json` restantes (listas anuales 3,5, mapeo 2,1, descartados 1,4, universo 1,6, fama 1,1, popularidad 0,6…) | ~30 | ~12 | Sí, pequeñas |
| `site/data/**` (fichas por mes 19,5; **8.240** ficheros por artista 12,5; anio 5,0; discos.json 5,0; inicio 1,4…) | 9.127 | ~44 | **No: se regenera** con `python -m scraper.web` (7,5 s; `publicar.yml` ya lo hace entero en cada publicación) |
| `site/d/*.html` (una página por disco) | 9.394 | 9,5 (38 en disco por bloques de 4 KB) | **No: se regenera** |
| `site/rss`, `site/cal` | 185 | 4,1 | **No: se regenera** |
| `site/img/` (portadas copiadas de Cover Art Archive) | 1.349 | 46,1 | Sí: rehacerlas cuesta ~1.350 peticiones a 3 s = ~70 min y la fuente limita (429) |
| `docs/referencias/` (HTML de referencias externas) | 108 | 47,7 | Revisar (no es de mi bloque): es otra capa de datos en la rama |
| `docs/estado-del-arte/`, `docs/capturas/` | 93 | 16,5 | Capturas y estudio: de bajo valor en git de datos |
| `data/cache/http` y `data/cache/lecturas` | ~127.000 | no medido | Ya **fuera de git** (caché de Actions, un `.tar.zst`; solo dura 7 días sin uso y 10 GB por repositorio) |

Conclusiones con números:

1. **~18.700 de los 20.474 ficheros (91 %) no son datos: son salida derivada** (`site/data`, `site/d`, `rss`, `cal`) y se guardan en git en cada fase. Cada `git add -A` los recorre y cada commit de datos puede cambiar miles. Es el origen de «~10.000 ficheros de web».
2. **Los mismos 13.013 discos existen en 6 formas**: `candidatos.json` (58 MB), `discos.json` (42), `site/data/discos.json` (5), `site/data/fichas` (19,5), `site/data/inicio.json` (1,4) y `site/data/anio` (5). Y los artistas en 3: `cache/artistas.json` (12,4), `artistas.json` (12,3), `site/data/artistas/*` (12,5).
3. Dentro de `discos.json`, 5 campos pesan casi todo: `canciones` 6,4 MB, `fuentes` 5,0, `reseñas` 3,6, `deezer` 3,6, `enlaces` 3,4 (de 42 MB). La lista de canciones y los enlaces se podrían guardar en tablas aparte y leer solo cuando la web los pide.
4. Cada fase de la carga (`pipeline.git_guardar`) hace `git add -A -f data docs site/...` y empuja: se vuelven a comprimir hasta ~100 MB de JSON por fase y el historial de `datos` crece sin límite (el clon que usé es superficial: no puedo medir el historial real del servidor; hay que medirlo en el paso M0). `unir_main.py` y `ramas.py` existen **solo** para gestionar que datos y código viajen por ramas de git.
5. `site/index.html` mezcla código (se edita a mano) y datos (previa y precarga de portadas): por eso existe `_regiones_de_index` en `ramas.py`, un parche de 20 líneas.
6. `data/config.yaml` dice que `data/candidatos/AAAA-MM.json` (partido por mes) existe, pero la carpeta no existe: comentario obsoleto de una idea a medias (`candidatos_io.py`).

### 2. Módulo por módulo

| Módulo | Líneas | Se usa | Problema | Decisión |
|---|---:|---|---|---|
| `artistas.py` | 433 | Fase `artistas` (pipeline) y 7 pruebas | Lee `discos.json` entero; escribe 3 JSON (`artistas`, `popularidad`, `fama_artistas`) más `cache/artistas.json` (duplica a `artistas.json`); mezcla 4 trabajos (origen, discografía, popularidad, fama/parecidos) con sus propias cachés y bloqueos | Pasa a tablas `artista`, `discografia`, `popularidad`, `fama`; una función por trabajo con contrato de entrada/salida; `artistas.json` deja de existir (la web lo exporta) |
| `portadas.py` | 180 | Fase `portadas` | Escribe 1.349 ficheros en git (46 MB) y `portadas_sin.json` (2 bytes); mezcla descarga, reducción y registro | Portadas en tabla `portada(rg, bytes, fecha)` + `portada_sin`; la exportación las escribe a `site/img` al publicar. Si pesa demasiado, se queda en un asset de Releases |
| `informe.py` | 310 | Fase `informe` (no crítica) | Lee 4 JSON enteros para escribir `docs/informe.md`; `escribir_atomico` lo importan `auditoria` y otros (acoplamiento por una utilidad) | Consultas SQL; mover `escribir_atomico` a `util.py` |
| `web.py` | 1.035 | Fase `web`, `publicar.yml`, 30 pruebas | Hace 6 cosas en `main()` (fichas, índice, artistas, listas, RSS, calendario, HTML por disco, sitemap, previa); regenera todo siempre; reparte en 5 formas los mismos discos; parchea `index.html` | Dividir en `exportar/` (módulos pequeños por salida) que lee solo del almacén y escribe en una carpeta de construcción, nunca en git; `previa`/`precarga` se inyectan al empaquetar, no se guardan |
| `referencias.py` | 127 | Fase `referencias` (no crítica) | Pregunta a MusicBrainz otra vez por los no vistos (sin compartir la caché con `musicbrainz.py`); escribe `referencias.json` que solo lee `validar` | Misma tabla `cache`; el resultado va a la tabla `referencia`; `validar` la consulta |
| `validar.py` | 1.704 | Fase `validar`, Action, `--puerta`, `--fase` | 107 funciones, ~30 lecturas de ficheros; cada comprobación vuelve a cargar JSON enteros (42 MB); mezcla comprobar, formatear markdown y decidir la puerta; es el fichero más grande del proyecto | Comprobaciones como consultas SQL sobre el almacén; partir en `validar/` por capa (datos, web, proceso, peticiones); mismo resultado en `validacion.json` (formato estable) |
| `auditoria.py` | 135 | Fase `auditoria`, `subir.sh`, `pruebas.yml` | Lee `peticiones.yaml`, `requisitos.yaml` y 2 JSON; nada que cambiar de fondo | Se queda; solo cambia dónde lee `validacion` (tabla) |
| `pipeline.py` | 445 | Corazón de la carga | Mezcla orquestación y git (`git_guardar`, `punto_de_control`, `SubidaPeriodica`, reintentos de `push`, `pull --no-rebase`, resolución de conflictos); el estado de fases es un JSON que se sube a git antes y después de cada fase | Solo orquesta: lanza fases, anota estado en la tabla `ejecucion`, y llama a `almacen.subir()` en los puntos de control; sin git |
| `util.py` | 150 | 22 módulos | Bien (normalizar, similitud con rapidfuzz, fechas, `dias_escalonados`) | Se queda; recibe `escribir_atomico` |
| `ramas.py` | 141 | Workflows, pruebas | Existe por el doble carril de git; `sincronizar`/`superponer`/`_regiones_de_index` | Desaparece casi entero: sin datos en git no hay nada que superponer. Queda solo la comprobación de que la rama `datos`/`almacen` existe |
| `unir_main.py` | 66 | `pipeline`, `publicar-rama.yml` | Resuelve conflictos de datos entre ramas | Se borra (sin datos en git no hay conflictos de datos) |
| `punto_control.py` | 84 | `pipeline`, `recoger` | Vacía cachés JSON al recibir TERM | Se reescribe: al recibir TERM, `COMMIT` de la transacción y `almacen.subir()` |
| `candidatos_io.py` | 91 | 5 módulos | Idea de dividir por mes que no se llegó a usar | Se borra con la migración de candidatos a tabla |
| `probar.py` | 47 | **Nadie** (0 referencias) | Código muerto | Borrar |
| `mejoras.py` / `verificacion.py` | 47 / 58 | Solo pruebas y la herramienta de tareas | Utilidades de gestión, no de la carga | Se quedan, fuera de la carga; revisar si `mejoras` aún se usa |
| `semanal.yml` | 300 | Carga | Restaura/guarda un `.tar.zst` de caché (7 días de vida), pasos de validación con Playwright dentro de la carga, empuja a `datos` por cada fase | Restaurar/guardar el almacén desde Releases; la validación pasa a un workflow aparte que lee el almacén |
| `publicar.yml` | 84 | Publicación | Clona `main` entero, hace `fetch` de `datos` y superpone 20.000 ficheros antes de regenerar | Baja el almacén (un fichero), ejecuta `scraper.web` y publica; sin `superponer` |
| `publicar-rama.yml` | 96 | Fusión automática | Funciona; depende de `unir_main` | Quitar `unir_main`; resto igual |
| `pruebas.yml` | 77 | Pruebas en GitHub | Cada ejecución hace `fetch` + `superponer` de ~20.000 ficheros | Usa una base de muestra pequeña (`tests/fixtures/almacen_muestra.db`) y solo pruebas «reales» con el almacén de Releases cuando haga falta |

Código muerto o sin lector: `probar.py` (0 referencias), `candidatos_io.py` (idea sin uso), `portadas_sin.json` y `confianza_fuentes.json` (80 bytes, ficheros enteros para guardar nada), `docs/referencias/` (47,7 MB que ningún módulo de mi bloque lee). El resto de módulos de mi bloque sí se usa.

### 3. Rediseño de la persistencia (N9.101)

**Principio:** una sola copia de la verdad, en un fichero; git guarda código y textos, no datos de trabajo; la web es una exportación que se construye, no se versiona.

**3.1 El almacén.** Un fichero `almacen.db` con **SQLite** (viene con Python: sin dependencia nueva; 13.013 discos y 17.908 candidatos son muy pocos para necesitar DuckDB; consultas con `json_extract`). Si una consulta de `validar` resultara lenta, DuckDB puede leer el mismo fichero SQLite, así que no se cierra esa puerta. Tablas (todas con `clave` estable, `json` solo en lo que cambia a menudo de forma):

| Tabla | Sustituye a | Notas |
|---|---|---|
| `candidato`, `disco`, `descartado` | `candidatos.json`, `discos.json`, `descartados.json` | columnas para lo que se filtra (clave, artista, titulo, fecha, familia, estado) + `json` para el resto; `cancion`, `enlace`, `resena` en tablas hijas |
| `cache(espacio, clave, valor, fecha)` | `cache/*.json` (6 ficheros, 64 MB) y `cache/http` (127.000 ficheros) | `espacio` = musicbrainz, bandcamp, deezer, wikipedia, http…; `valor` comprimido; caducidad por `fecha` |
| `lectura(fuente, fecha, json)` | `cache/lecturas/` | reanudar una recogida |
| `artista`, `discografia`, `popularidad`, `fama`, `parecido` | `artistas.json`, `popularidad.json`, `fama_artistas.json`, `parecidos_artistas.json`, `cache/artistas.json` | una sola copia por artista |
| `portada`, `portada_sin` | `site/img/caa`, `portadas_sin.json` | 46 MB de binarios |
| `ejecucion`, `fase`, `metrica` | `estado_pipeline*.json`, `metricas_carga.json`, `estado_fuentes.json` | |
| `validacion`, `referencia` | `validacion.json`, `historial_validacion.json`, `referencias.json` | `docs/validacion.md` se sigue escribiendo como texto |
| `meta(clave, valor)` | — | versión de esquema (`PRAGMA user_version`), fecha del último volcado |

**3.2 Dónde vive, sin gastar dinero.** Por orden de preferencia:

1. **Release de GitHub** (gratis en repositorio público; un asset admite hasta 2 GB y no hay límite de total): etiqueta `almacen` con `almacen.db.zst`. La carga hace `gh release download` al empezar y `gh release upload --clobber` en cada punto de control (cada 30 min y al parar). Para que un corte durante la subida no destruya el único ejemplar, se sube primero como `almacen-nuevo.db.zst` y luego se renombra, y se conservan los 3 últimos con fecha.
2. **Caché de Actions** como acelerador (restaurar más rápido), nunca como único sitio (7 días sin uso y 10 GB).
3. **Rama huérfana `almacen`** como mínimo si Releases fallara: un solo commit, `git push --force`, en trozos de ≤ 50 MB (límite de GitHub 100 MB por fichero). Sin historial: no crece.

No he medido cuánto pesa comprimido (JSON de texto + páginas: probable 60–150 MB). **Primer paso M0**: importar y medir; si pasara de 2 GB (no lo hará) se separaría `cache_http` en otro asset.

**3.3 Qué queda en git.** `main`: código, `data/*.yaml`, textos. `datos` (se reduce, sin historial acumulado): solo estado legible (`docs/estado.md`, `docs/validacion.md`, `docs/informe.md`, `docs/auditoria-mensajes.md`) y, si no van al almacén, `site/img`. Los 20.474 ficheros pasan a ~20–1.400. La web (`site/data`, `site/d`, `rss`, `cal`) **se construye** en `publicar.yml` desde el almacén y no se versiona; la exportación de datos del navegador es JSON por necesidad, pero efímero.

**3.4 Contratos entre fases.** Cada fase declara en `data/contratos.yaml` qué tablas lee y escribe y con qué columnas obligatorias y tipos (en SQL: `NOT NULL` y `CHECK`). `almacen.exigir(fase)` comprueba las entradas antes de empezar (sustituye a `informe.exigir_discos` y a las comprobaciones sueltas) y `almacen.verificar(fase)` comprueba las salidas al terminar (nº de filas ≠ 0, claves únicas, fechas válidas). Si falla, la fase queda `fallida` con el motivo en `fase` y la siguiente no arranca. El esquema lleva versión (`user_version`) y una lista de migraciones numeradas.

**3.5 Qué se borra, qué se reescribe.**

- Se borra: `unir_main.py`, `candidatos_io.py`, `probar.py`, `ramas.sincronizar/superponer/_regiones_de_index`, `pipeline.git_guardar`/`SubidaPeriodica`/`punto_de_control` por git, `FUERA_DE_GIT`, `GIT_RUTAS`, `publicacion.datos_de_la_rama`, la prueba `test_separacion_codigo_datos.py` (se cambia por «el repositorio no contiene datos»), los ~19.000 ficheros de `site/` derivados, `artistas.json` y `cache/artistas.json` duplicados, 30 JSON de `data/`.
- Se reescribe: acceso a datos en `artistas`, `portadas`, `informe`, `referencias`, `validar`, `auditoria`, `web` (los tres últimos con más trabajo), `pipeline` (solo orquesta), los 4 workflows.
- No se toca: la lógica de clasificación, fuentes y taxonomía (otros bloques), `util.py`.

### 4. Migración en pasos pequeños, cada uno con su prueba

Cada paso se puede subir solo y deja el sistema funcionando (los JSON se siguen generando hasta M7: **doble escritura** mientras se comprueba).

| Paso | Qué | Prueba |
|---|---|---|
| M0 | Importar los JSON actuales a SQLite en local y **medir**: tamaño comprimido, tiempo de carga, tiempo de las consultas de `validar` | Informe con números; decide Releases vs rama `almacen` |
| M1 | `scraper/almacen.py` (abrir, esquema, migraciones, `kv`, exportar a JSON) + `scraper/contratos` | Ida y vuelta: importar `discos.json` y exportarlo da el mismo fichero (hash) |
| M2 | Cachés (`cache/*.json`, `http`) a la tabla `cache`; `http.py` y `musicbrainz.py` leen y escriben ahí | Prueba con servidor falso: segunda llamada no sale a la red; caducidad |
| M3 | `candidato`/`disco`/`descartado` en tablas (con doble escritura al JSON) | `discos` de ambas formas idénticos en una carga de humo |
| M4 | `artistas`, `portadas`, `informe`, `referencias`, `auditoria` leen/escriben el almacén | Resultados iguales a los de JSON sobre la muestra |
| M5 | `web.py` → `exportar/` desde el almacén a una carpeta de construcción; `publicar.yml` baja el almacén y construye | `node tests/e2e/web.mjs` y `vivo.mjs` verdes; diff de `site/` frente al actual |
| M6 | `pipeline.py` sin git: estado en tabla `ejecucion`; subida a Releases en puntos de control; `semanal.yml` restaura/sube | **Prueba de corte y reanudación** (abajo) |
| M7 | Quitar la doble escritura; borrar JSON y `site/` derivados de `datos`; reiniciar `datos` huérfana (sin historial) | `test_sin_datos_en_git`: ningún `*.json` de datos ni `site/data` en ningún commit nuevo |
| M8 | `validar` partido en `validar/` y pasado a consultas | Mismo `validacion.json` (campos de cada requisito) antes y después |

**Prueba «cortar en cada fase y reanudar»** (`tests/test_reanudar.py`, sobre una base de muestra de ~200 discos y fuentes simuladas): para cada fase F de las 14 y para tres puntos (antes de empezar, a mitad, justo al terminar) se corta el proceso (variable `NOVEDADES_CORTAR=F:punto` que lanza `SIGTERM` o `SIGKILL`), se vuelve a lanzar `pipeline --solo-reanudar` y se comprueba que **el almacén final es idéntico (hash de tablas) al de una ejecución sin cortes**, que ninguna fase se repite si estaba `hecha` y que ninguna tabla queda a medias (cada fase escribe en una transacción). Son 14 × 3 = 42 casos; en la muestra pequeña cada uno dura segundos y corre en GitHub, no en la sesión.

### 5. Riesgos honestos

- No he medido el tamaño comprimido ni el historial real de `datos` (clon superficial): M0 existe para eso, antes de decidir nada.
- Releases tiene un límite práctico por velocidad, no por tamaño; si `gh release upload` falla en una carga, el punto de control cae a la rama `almacen`. Hay que probar el corte durante la subida.
- Dejar de versionar los datos quita el historial «¿qué cambió ayer?». Se compensa con la tabla `metrica` y con `data/historial_validacion.json` (que sí se queda como texto pequeño en `datos`).
- Es un cambio grande: por eso la doble escritura hasta M7 y los pasos pequeños; no se mezcla con cambios de lógica de otras capas.

## N9.103-7 Auditoría y rediseño: validación, orquestación, workflows y pruebas (13-dic-2026)

Sustituye y corrige las secciones **N9.81-H2** (prueba de humo; solo contaba lo que hace, no sus fallos de diseño) y **N9.81-H** (dónde se va el tiempo) en lo que toca a orquestación; N9.102-3 §4 ya reparte el trabajo de `validar` en un paquete (P11) pero no mide qué comprueba cada cosa. Aquí sí. Alcance leído línea a línea: `scraper/validar.py` (1.899 líneas, no 1.704: crece cada día), `auditoria.py` (161), `pipeline.py` (514), `punto_control.py` (138), `ramas.py` (145), `humo.py` (421), `tareas.py` (81), `verificacion.py` (58), `mejoras.py` (47), los 7 workflows (703 líneas), `data/requisitos.yaml` (1.976 líneas, 318 requisitos) y las 87 ficheros de `tests/` (588 pruebas). Medido con los datos reales de la rama `datos` y con `gh api` (solo lectura).

### 1. Lo que hay de verdad en la validación (medido hoy)

**Cifras.** Ejecutando `validar.ejecutar()` con el código de la rama y los datos de `datos` (5,9 s en total; el resto de los 6-8 min del paso de GitHub es navegador y Lighthouse):

| Estado | Requisitos (318) | Comprobaciones de datos (95 funciones registradas) |
|---|---:|---:|
| 🟢 cumple | 215 (67,6 %) | 74 |
| 🟡 aviso | 7 | 10 |
| 🔴 no cumple | 7 | 8 |
| ⚪ sin datos | 0 | 3 |
| ⚫ sin comprobación | **89** (28,0 %) | — |

- **Los 89 ⚫ no son «cosas por medir al azar»**: son **82 requisitos web** cuya prueba `web:Xnn` está escrita en `data/requisitos.yaml` pero **no existe en `tests/e2e/web.mjs`** (224 referencias `web:` en el YAML; la prueba produce 143 resultados y todos son `true`/`false`; faltan 82 nombres: C20, X58-X104, X120-X143, X150-X153, X250-X253, X270-X272) **más 7 requisitos N1-N7 sin ninguna comprobación** (lista vacía). Es decir: son requisitos **aprobados antes de tener la prueba** (las fases W13-W26, 81 requisitos, tienen 0 de 81 en verde). El «⚫» es en realidad una cola de pruebas por escribir, y hoy **ninguna puerta la mira**: `publicacion.fases` solo cubre W1-W12 y `aceptados: []`.
- **La copia que hay en `datos` está atrasada**: `data/validacion.json` de `datos` (07:50 UTC de hoy) tiene 307 requisitos y 78 ⚫; el YAML de la rama ya tiene 318. Esto es normal (la validación corre al final de la carga) pero significa que `docs/validacion.md` de `datos` miente en 11 requisitos hasta la siguiente carga. `auditoria` y `estado.md` leen ese fichero atrasado.
- **La puerta está cerrada hoy**: W2 no cumple (C1 «páginas de disco» 9.338 de 13.013, L3 y L5 idiomas) y W8 tampoco (R39 y U10: Lighthouse 87 < 90). Con `aceptados: []`, `publicar-rama.yml` no fusionaría nada a `main` con los datos actuales. Los fallos de código/datos y los de rendimiento web bloquean la misma puerta sin distinguirse.
- **Fallos reales de hoy (8 comprobaciones)**: `muestra_de_referencia` 78,2 % (mínimo 85), `disco_solo_de_fuente_prohibida` 85 discos (!), `terminos_de_uso_revisados` (falta `data/revision_terminos.csv`), `robots_por_fuente` 2 fuentes, `rendimiento_movil` 87, `paginas_de_disco` (faltan 3.675), `peticiones_registradas` (164 peticiones de 332 mensajes: hay mensajes sin apuntar), `cobertura_universo` 33,1 % frente a 40 (36,5 % con descartados).
- **Dos fallos son invisibles para la puerta y para el recuento por requisito**: `disco_solo_de_fuente_prohibida` (85 discos sin otra fuente que una web que prohíbe su lectura: es un problema legal de las reglas del usuario) y `cobertura_universo` están registradas pero **no las usa ningún requisito**. Igual `reglas_y_cache_al_dia`, `duplicados`, `duplicados_parecidos` y `fuente_apagada_con_nota` (6 de 95). Solo salen en la lista de «comprobaciones que fallan». El semáforo por capa dice «procesos: 1 fallo» y no lo cuenta.
- `tamano_ficheros` avisa al 92,5 % de 50 MiB (fallo al 95 %): un fichero está a 2,5 puntos de romper la subida a git (ya lo cubre N9.102-1h).

**Qué mide cada una (tras leer las 95 funciones).** Clasificación propia, no automática:

| Tipo | Nº aprox. | Ejemplos | Veredicto |
|---|---:|---|---|
| Mide un dato de verdad (cuenta discos, cruza con referencias, mira ficheros publicados) | ~55 | `familias_presentes`, `solo_ingles`, `duplicados`, `muestra_de_referencia`, `cobertura_campos`, `paginas_de_disco`, `descubrimiento_referencias`, `famosos_presentes`, `resenas_por_mes`, `tamano_ficheros` | Mantener; mover a consultas del almacén (P11) |
| Mide el estado operativo de la carga (frescura, caídas de items, robots) | ~20 | `frescura_fuente`, `caida_de_items`, `lectura_llega_al_inicio_de_ventana`, `ritmo_peticiones`, `robots_por_fuente`, `datos_al_dia`, `ejecucion_sin_parar` | Mantener, pero son **alertas**, no requisitos: deben avisar a #30 sin esperar a una carga |
| **Falsa seguridad**: comprueba que existe un fichero, una palabra o una clave de configuración | ~20 | ver tabla siguiente | Borrar o sustituir por una prueba que ejecute lo que dice proteger |

**Falsas seguridades concretas** (cada una está en verde y no demuestra lo que dice su requisito):

| Comprobación | Línea | Qué hace de verdad | Por qué es falsa |
|---|---:|---|---|
| `validacion_automatica` | 1355 | `return R("ok", len(COMPROBACIONES))` | Siempre verde, por construcción: «la validación existe» porque se está ejecutando |
| `pruebas_existentes` | 1088 | Cuenta `def test_` ≥ 100 | 588 pruebas; no dice si pasan ni qué protegen |
| `action_semanal` | 1074 | Regex sobre el texto de `semanal.yml` (`* * 6`) | Mira el cron, no que se ejecute: el sábado 12-dic empezó a las 20:08 en vez de a las 05:23 (ver §3) |
| `reanudacion` | 1081 | Comprueba que existen 2 claves de config y 2 ficheros | No reanuda nada; no hay prueba de corte-y-reanudar (es P8) |
| `fases_definidas` | 1057 | Los ids de `fases:` existen en el YAML | Es coherencia interna del YAML, no una propiedad del sistema; mejor como prueba unitaria |
| `llm_sin_pago` | 1068 | `llm.activo` es falso en config | Valor de config, no gasto real (nada impide otro código con API de pago); aceptable pero débil |
| `informe_secciones`, `doc_taxonomia`, `doc_proceso_datos`, `estado_al_dia` | 1116, 1422, 1432, 1638 | Buscan frases en un .md | Un doc puede decir la frase y estar equivocado; ya lo vigila `tests/test_docs.py` |
| `configuracion_valida`, `fuente_wikipedia`, `radares_activos`, `robots_activo`, `bloqueos_respetados` | 784-780 | Claves de config o estado de 1-2 fuentes | `bloqueos_respetados` es «ok» si hay lista de textos de bloqueo: no mide que se respeten |
| `plan_y_commits_de_fase` | 1519 | Cuenta commits cuyo mensaje contiene «fase» | Proxy histórico de R34; con 5 commits cumple para siempre |
| `trabajo_largo_en_github` | 1612 | Mira texto de dos workflows | P10 pide que lo largo no dependa de la sesión; esto no lo comprueba (hoy el 8 % de las cargas falla y las relanza una sesión) |
| `peticiones_registradas` | 1391 | Cada mensaje del chat tiene petición | Es proceso humano; sirve, pero **hoy falla** (164/332) y bloquea P9 |

**Hecho en N9.103-7.3 (20-dic-2026):** las de arriba que quedaban ya no existen (`test_las_falsas_seguridades_ya_no_existen`); la última clase, la *verdad vacía* (0 fallos de 0 discos = «ok»: `solo_ingles`, `sin_ep`, `sin_reediciones`, `taxonomia_valida`, `fuente_por_disco`, `duplicados`, `web_publicada`, `duplicados_parecidos`), pasa a «sin datos» con el decorador `sobre_discos`. Con los datos locales (0 discos) el total 🟢 baja de 40 a 31 y la lista de bloqueos de `validar --puerta` no cambia. N9.105-2 añade `acierto_jerarquico` (R57, `vigila`): acierto del principal y F1 jerárquica en `docs/validacion.md`.

Efecto: de los 215 requisitos 🟢, **unos 30 están en verde por una de estas** (los requisitos de proceso P/K/M/N). El «67,6 % cumple» sobrestima ~10 puntos. Los requisitos **duplicados**: 3 comprobaciones sirven a 4 requisitos cada una (`taxonomia_valida`, `fuentes_estado`, `estudio_repetible`) y un requisito agrupa 9; 288 de 318 requisitos tienen exactamente una comprobación (la relación es casi 1:1, así que **el YAML repite el código**: hay 95 funciones y 318 filas).

**Defectos del motor (`ejecutar`, `estado_peticiones`, `historial`, `puerta`):**
1. `ejecutar` abre `data/requisitos.yaml` dos veces y no valida su forma (un `comprobaciones:` mal escrito sale como ⚫, no como error).
2. Un resultado `web:` que no sea booleano cuenta como «ok» (`"ok" if v else "fallo"`) mientras `auditoria.evidencia_requisito` sí acepta `{"ok": …}`: dos reglas distintas para el mismo fichero.
3. Todos los requisitos pesan igual: un fallo de Lighthouse (87 frente a 90) y una fuente prohibida (85 discos) son «un 🔴». Falta **severidad** (bloqueante / vigilar / informativo) y **dueño** (qué fase lo produce).
4. `historial` compara solo recuentos por familia, fuente y motivo (≥ 20 y > 30 %); no guarda el resultado de cada comprobación en el tiempo, así que no sabe si un 🔴 es nuevo o lleva 20 días. Hoy hay 29 avisos de salto en `avisos_historial` (p. ej. `whiskeyriff 52 → 0`, `americanauk 1003 → 38`): señal de **cambio de modo** (humo/incremental), no de avería, y nadie distingue.
5. Una comprobación rota se convierte en «fallo» con el texto del error (bien), pero también una **dependencia ausente** (`git`, un `.csv`) se mezcla con un fallo de calidad.
6. `validar` escribe tres sitios (JSON, `docs/validacion.md`, `estado.md`) y `auditoria` recalcula el mismo cruce petición→requisito con otros niveles: dos fuentes de verdad del estado de una petición (`estado_peticiones` frente a `auditoria.auditar`).

### 2. Tabla función a función (todo lo ejecutable del bloque)

«Quién la llama» está comprobado con `grep`. «Corre» = se ejecuta en cada carga.

| Módulo | Función / grupo | Qué hace | Quién la llama | Lee → escribe | Veredicto |
|---|---|---|---|---|---|
| `validar` | `ejecutar` | Corre las 95 funciones y agrega por requisito/capa/fase | `main`, tests | `data/*.json`, `requisitos.yaml` → dict | Reescribir: leer YAML una vez, validar su forma, severidad |
| `validar` | 91+4 `@comprobacion` | Ver §1 | `ejecutar` | datos, config, ficheros, git | ~55 mantener, ~20 pasar a alertas, ~20 borrar/sustituir |
| `validar` | `estado_peticiones` | Estado de cada petición por sus requisitos | `ejecutar` | `peticiones.yaml` | Fusionar con `auditoria` (una sola) |
| `validar` | `historial` | Foto + saltos vs. ejecución anterior del mismo modo | `main` | `historial_validacion.json` (104 entradas) | Reescribir: guardar estado por comprobación |
| `validar` | `escribir_md` | `docs/validacion.md` | `main` | → md | Mantener (en `datos`); es lo que lee el usuario |
| `validar` | `puerta` / `--fase` | Fases `publicacion.fases` con todos sus requisitos 🟢 | `publicar-rama.yml`, a mano | `validacion.json` | Mantener; añadir severidad y W13+ |
| `validar` | `resumir_lighthouse` | Resume el informe | `main --lighthouse` | → `data/lighthouse.json` | Mantener |
| `validar` | `cobertura_universo_pct`, `titulos_casi_iguales`, `_mediana` y otros 20 ayudantes | Cálculo | comprobaciones | — | Mantener; irán a consultas |
| `auditoria` | `auditar`, `evidencia_requisito` | Petición → nivel (navegador/datos/sin_prueba/fallo/pendiente) | fase `auditoria`, tests | `peticiones`, `requisitos`, `validacion*.json` → `auditoria_mensajes.json/.md` | Fusionar con `estado_peticiones` y eliminar `pendientes_del_plan` (estado global `_PLAN` por módulo) |
| `pipeline` | `FASES` (14) | Lista lineal sin entradas/salidas declaradas | `_main`, `mejoras`, `humo` | — | Reescribir como grafo con contratos (§5) |
| `pipeline` | `_main` (~190 líneas) | Estado, reanudación, bucle de fases, TERM, git | CLI | `estado_pipeline*.json`, git | Reescribir partiendo en `plan()` y `ejecutar_fase()` |
| `pipeline` | `git_guardar`, `punto_de_control`, `SubidaPeriodica` | Commit+push tras cada fase y cada 30 min | `_main`, `_cerrar_parcial` | git | Borrar con P7 (almacén en Releases) |
| `pipeline` | `registrar_metricas`, `sumar_servicios`, `contar_ficheros_nuevos` | Histórico de tiempos y llamadas | fin de `_main` | → `metricas_carga.json` | Mantener; es la observabilidad que falta |
| `pipeline` | `_cerrar_parcial`, `_correr`, `_al_recibir_term` | Parada por tiempo (código 75) | `_main` | estado | Mantener (bien pensado); probar con SIGKILL |
| `pipeline` | `ejecucion_vigente`, `--solo-reanudar` | Reanudación hasta 3 días; la diaria hace la semanal si hay >7 días sin datos | workflow | estado | Mantener la idea; ver §3 sobre el reloj de GitHub |
| `punto_control` | `ejecutar`, `instalar_manejador`, `vaciar_todo`, `instalar_metricas` | Lanza la fase con SIGTERM→vaciar→75, cuenta peticiones de `Navegador` (monkeypatch de `__init__`) | `pipeline`, `humo` | memoria → disco | Reducir: con el almacén basta «SIGTERM → cerrar → 75»; las métricas deben salir de `http.py` por un API, no por monkeypatch |
| `punto_control` | `preparar_copia` | Checkpoint WAL antes de commit | `punto_de_control` | `novedades.db` | Mantener hasta P7 |
| `ramas` | `sincronizar`, `superponer`, `_regiones_de_index` | Código de main → `datos`; datos → copia de main | 4 workflows | git | Borrar con P10 (rama datos sin código); `index.html` mezclado código/datos es la causa del parche de regiones |
| `humo` | `ejecutar` (130 líneas) | **Segundo orquestador**: repite el bucle de `_main` | `pipeline --humo` | config → resumen | Reescribir: llamar a `ejecutar_fase()` común |
| `humo` | `Superposicion` | **Reescribe `data/config.yaml` y `fuentes.yaml` en disco** y los restaura (copias `.humo_original_*`) | `ejecutar` | config | Borrar: sustituir por `NOVEDADES_CONFIG_EXTRA=<yaml>` que lee `cargar_config()` |
| `humo` | `guardar_en_rama` (push forzado a `datos-humo`) | Publica el resultado | `ejecutar` | git | Cambiar a artefacto del workflow (no necesita rama) |
| `humo` | `comprobar_salidas`, `avisos_de_ritmo`, `tabla`, `markdown` | Contratos mínimos y resumen | `ejecutar` | — | Mantener; son el germen de `contratos.yaml` |
| `tareas` | `problemas`, `listas`, `siguiente`, `escribir` | Valida `tareas.yaml`, orden y dependencias | CLI, `tests/test_tareas.py` | → `docs/tareas.md` | Mantener; añadir comprobación de que `valida` cita una prueba existente |
| `verificacion` | `comprobar` | ¿Está en la web publicada la «marca» de cada cambio? | CLI | web viva → `docs/verificacion.md` | Mantener; incluir en la puerta de «hecha» (hoy es manual) |
| `mejoras` | `problemas`, `escribir` | Valida `data/mejoras.yaml` → backlog | CLI, tests | → `docs/mejoras-backlog.md` | **Borrar**: duplica `tareas.yaml` (N9.102-P12 ya lo propone); un tercer sitio de pendientes |

**Código sin dueño detectado:** `NO_CRITICAS` y `CODIGO_PARCIAL` repetidos como valores por defecto en `pipeline.py` y `punto_control.py` (dos constantes del 75); `FUERA_DE_GIT` duplica `config.persistencia.fuera_de_git`; `humo` y `pipeline` repiten el bucle. La regla «todo configurable, sin datos en el código» se cumple a medias: el 75, las 14 fases, los 3 días de caducidad y las rutas de git están también en Python.

### 3. Orquestación y workflows: qué pasa de verdad

**Reanudación, puntos de control y salidas.**

- Una fase está «hecha» si su estado lo dice; **no hay huella de entradas**. Si cambia el código de `clasificar` y se relanza la ejecución a medias de hace 2 días, no se repite lo ya «hecho». Solo `--desde=` (que crea un estado nuevo) lo evita; el humo y el resto lo hacen a mano.
- Tras un fallo de fase crítica el estado queda `fallida`; cada reanudación diaria **repite esa fase durante 3 días** (caducidad) sin contador de intentos ni espera creciente; si el fallo es determinista se gastan 3 ejecuciones.
- Un módulo ausente se marca `hecha` con una nota (`módulo no disponible`): un `scraper/portadas.py` borrado por error pasaría en verde.
- `validar` es una fase **crítica** pero devuelve 0 aunque haya fallos (solo `--estricto` falla): la validación nunca para nada. Bien en la carga, pero entonces el «código de salida 1 = fase falló» no avisa de que la validación se rompió con una excepción en vez de resultados.
- **Códigos**: 0 / 1 / 2 / 75; el shell añade 124 y 143 como «parcial». Coherente. La orden de `workflow` sale con el código de la última fase, no con «qué pasó» (parcial se ve como aviso amarillo, fallo como rojo).
- **Commits**: `git_guardar` al empezar y acabar cada fase y cada 30 min (`punto_de_control`): ≈ 30-45 commits de datos por carga completa. Es la causa de que `datos` tenga 20.519 ficheros y de las 4 reintentos de `push`; lo resuelve P7 (almacén como un solo fichero en Releases).
- **Solapamiento posible de fases**: ninguno dentro de una carga (secuencial: 100 % de la ruta crítica es la suma de las 14 fases). Entre workflows sí hay: `universo.yml` (grupo `universo`) y `semanal.yml` (grupo `datos`) **escriben ambos en la rama `datos`** sin exclusión mutua; solo el reintento `pull --no-rebase` + `resolver_union_en_curso` evita perder datos.

**Los 7 workflows** (repositorio público: los minutos no cuestan dinero; el límite relevante es el de 6 h por trabajo y la concurrencia):

| Workflow | Disparo | Cola (`concurrency`) | Permisos | Tope | Ejecuciones reales (muestra) | Observación |
|---|---|---|---|---|---|---|
| `semanal.yml` (datos y humo) | cron sáb 05:23 y diario 04:47; manual | `datos` (humo: `humo`), sin cancelar | contents+actions: write | 340 min (paso 320) | **100 desde el 29-nov: 64 ok, 8 fallo, 32 cancelada**; las completas duran 326-329 min (a 11-14 min del tope); 413 min una (sin explicar: ¿reintento?); incrementales 4-10 min | Un solo fichero de 370 líneas con dos trabajos; 3 fallos seguidos hoy (12:55-14:11) en la rama de trabajo |
| `publicar.yml` | `push` a main con `site/**`; manual | `publicar` | pages: write, contents: read | — | 4 de 4 ok, mediana 2,3 min | Bien |
| `publicar-rama.yml` | `workflow_run` de `Pruebas` | `publicar-rama` | contents+actions: write | 30 min | 22: 6 ok, 12 omitidas, 4 canceladas; mediana 5,7 min | Repite la prueba en navegador que ya hizo `Pruebas` |
| `pruebas.yml` | push a cualquier rama (salvo docs) | `pruebas-<ref>`, cancela la anterior | contents: read | 15 min | 18: 6 ok, 4 fallo, 8 canceladas; mediana 6,7 min | Dos trabajos en paralelo; el de navegador baja los datos |
| `universo.yml` | cron día 8 de cada mes; manual | `universo` | contents: write | 150 min | 3 ejecuciones en total (08-dic: 2 ok, 1 fallo) | Escribe en `datos` sin la cola `datos` |
| `volcados.yml` | cron domingo 06:41; manual | `volcados` | contents: read | 90 min | **0 ejecuciones desde que existe** | El índice de MusicBrainz (A6) **nunca se ha construido en GitHub**; `restore-keys: volcado-mb-` no encuentra nada y A6 no ha medido nada |
| `aviso.yml` | `workflow_run` de todos | — | contents: read | — | 50: 12 ok, **38 omitidas (76 %)** | Ruido: cada envío dispara otra ejecución para no hacer nada |

**Hallazgos de GitHub medidos (no teoría):**
1. **Los cron llegan tarde 10-16 h**: el diario nominal de 04:47 empezó a las 20:53, 20:08, 21:26, 20:15, 18:27, 15:57 y 16:19 UTC; la semanal del sábado 12-dic, a las 20:08 en vez de las 05:23. `action_semanal` mira el texto del cron y no el hecho. El parche A5 (autorrelanzado, tope 4) compensa solo la parada parcial, no un cron que no llega.
2. **No hay vigilante independiente.** Si no se lanza ninguna ejecución, nadie lo ve: `datos_al_dia` está dentro de la validación, que va dentro de la misma Action. El aviso (#30) solo salta con una ejecución terminada.
3. **El 32 % de las ejecuciones de `semanal` acaban canceladas.** Con `cancel-in-progress: false` y un solo hueco pendiente por cola, GitHub **sustituye** (cancela) el pendiente anterior cuando entra otro: lanzar dos cargas seguidas pierde la primera sin avisar. Hoy hay que mirar la lista a mano.
4. **La rama `main` es la que vale para los cron y la relanzada** (`--ref main`): una carga lanzada desde la rama de trabajo se relanza con el workflow de `main`, que puede ser otro código. Es la causa probable de parte de los fallos de hoy (humo se verifica con SHA exacto; la carga completa no).
5. `Pruebas` y `publicar-rama` ejecutan `web_paralelo.sh` dos veces por cada envío fusionable (≈ 7 + 6 min); la segunda es redundante si el SHA es el mismo.
6. La validación y la caché se hacen después de las 320 min de carga: una completa deja ≈ 20 min, y un fallo del paso de la caché (documentado: «Cache save failed» en verde) ya cuesta toda la carga siguiente.

### 4. Brechas frente a los requisitos P y K y frente a un sistema profesional

| Requisito / práctica | Estado hoy | Brecha |
|---|---|---|
| P1-P8 (procesos reanudables, sin pérdidas) | Reanudar y parada parcial sí; **no hay prueba de corte** | P8 (tests de corte en cada fase) es la única prueba que demostraría P-reanudación |
| P9 (todo mensaje apuntado) | 🔴 hoy: 164 de 332 | Los mensajes sin apuntar no se pueden apuntar solos; una regla «el hook de sesión lo apunta» o se baja la exigencia |
| P10 (lo largo en GitHub) | Se lanza con `gh`, pero los reintentos y la vigilancia dependen de una sesión | Vigilante + relanzado sin sesión |
| P11 (`estado.md` solo) | Se escribe al final de la carga y tras cada fase | Bien; depende de datos atrasados (§1) |
| K5 (rendimiento) | Lighthouse 87 con LCP 4,1 s, 3.525 elementos; lo mide el domingo la carga | Debe medirse **en cada cambio de la web** (hoy solo en la carga), no en el paso largo |
| Orquestador con DAG | Lista lineal; sin declaración de entradas/salidas | Contratos (`data/contratos.yaml`, P2) y huella por fase |
| Idempotencia | Por cachés y fusión; no verificada | Prueba «dos veces = una» sobre muestra (hash del almacén) |
| Observabilidad | `metricas_carga.json` (histórico de 52), tabla del humo, #30 | Panel único: tiempo por fase en el tiempo, % de caché, tasa de fallo de cada fuente |
| Alertas | Solo al terminar una ejecución | Vigilante diario independiente (`datos` obsoleto > 8 días, ejecución parada, caché no guardada, 🔴 nuevo) |
| Contratos de datos | `humo.comprobar_salidas` (5 líneas) y la validación al final | Contrato por fase al entrar y salir; una fase que incumple **para** la carga (hoy solo se ve en `validar`, horas después) |
| Entornos | Una sola rama `datos` productiva; humo en `datos-humo` | Entorno de pruebas = base de muestra versionada (P9) |
| Humo/regresión | Humo: 14 fases en < 25 min, pero con su propio bucle | Humo debe ser el mismo orquestador con otra configuración |
| Coste cero | Cumple (público; minutos gratis; LLM solo con token del plan) | Riesgo: `semanal` a 326 min usa casi todo el tope de 6 h de un solo trabajo; si crece, parar sin paralelizar |

### 5. Qué protegen de verdad las pruebas

588 pruebas en 87 ficheros (`pytest` en GitHub, 6,7 min). Por la mención de nombre en `tests/`: **70 de las 91 comprobaciones de `validar` no aparecen ni una vez** (77 %); `tests/test_validar.py` tiene 15 pruebas y `test_validar_fuentes.py` otras 11. O sea, la validación **se prueba en producción con datos reales**, no con casos conocidos: un error en una comprobación (por ejemplo `puerta` al ignorar `aceptados`) lo descubre una fusión que no ocurre. Tampoco hay prueba del bucle `_main` (reanudar, parcial, no crítica, `--desde`): lo tocan `test_persistencia` (28), `test_workflow` (22, miran el texto del YAML) y `test_humo` (13); el recorrido «matar → reanudar» no existe (P8). `tests/e2e/web.mjs` (3.190 líneas, 143 resultados) no cubre 82 `web:` que el YAML da por escritos. Las pruebas protegen bien: `http`, `clasificar`, `candidatos_io`, `almacen`, la separación código/datos. Protegen mal: orquestación, validación y los flujos de GitHub (solo verificables ejecutándolos).

### 6. Rediseño

**R1. Una sola definición de requisito ejecutable.** En vez de 318 filas que apuntan a 95 funciones, **una función = una regla con id, severidad, fase dueña y texto**, registrada con un decorador `@regla(id="R13", severidad="bloquea", fase="clasificar", capa=…)`; el YAML solo guarda texto, origen y fase W. `validar` falla si un id del YAML no tiene regla o si una regla no tiene id (hoy se descubre por ⚫). La lista de ⚫ pasa a ser «pruebas por escribir» con dueño, y la puerta decide por severidad:

| Severidad | Significado | Efecto |
|---|---|---|
| `bloquea` | Rompe una promesa al usuario o a una regla suya (`solo_ingles`, fuente prohibida, secretos) | Cierra la puerta |
| `vigila` | Calidad medida (Lighthouse, muestra 85 %) | Aviso en #30, no cierra; cierra si empeora respecto al histórico |
| `info` | Contexto | Solo en el informe |

**R2. Estado por comprobación en el tiempo** (tabla `validacion(fecha, modo, id, estado, valor)` en el almacén): permite «nuevo desde ayer», tendencia y que `auditoria` y `estado_peticiones` sean **una consulta** en vez de dos módulos.

**R3. Un solo ejecutor de fases** (`ejecutar_fase(nombre, argv, topes, entorno)` en `pipeline.py`) usado por la carga, el humo y las pruebas. El humo pasa a ser una carga con `NOVEDADES_CONFIG_EXTRA` (sin tocar `config.yaml` en disco) y con el resumen en un artefacto, no una rama.

**R4. Grafo de fases con contratos.** Cada fase declara qué consume y produce y **una huella** de las entradas; «hecha» solo vale si la huella no cambió. Una fase que incumple su contrato de salida (por ejemplo `recoger` < 5 candidatos, `clasificar` con 0 discos) **para** la carga. Intentos con contador y espera creciente.

**R5. Vigilante.** `vigilante.yml` diario y barato (solo lectura de `datos`), independiente: abre/actualiza un único aviso si hay datos de más de 8 días, estado `a medias` de más de 12 h, caché de Actions sin guardar, volcado sin construir > 14 días o 🔴 nuevo. Mismo canal (#30).

**R6. CI sin repeticiones.** `Pruebas` es la única que ejecuta el navegador; `publicar-rama` la reutiliza si el SHA coincide (artefacto o `check-runs`), `publicar.yml` conserva la comprobación de la web viva. `aviso.yml` pasa a un paso final de cada workflow (sin ejecución propia que se omite el 76 % de las veces). `semanal.yml` se divide en `carga.yml` (solo cron/dispatch) y `humo.yml`.

**Diagrama del sistema (14 fases) con contratos.** Entradas y salidas actuales (medidas en N9.102-1…3) y las que habría con el almacén:

```
fuentes.yaml, config.yaml, cachés HTTP (Actions)
   │
 1 recoger ──► candidatos (jsonl.gz por mes) ·· estado_fuentes · cache_mb      [cuello: red, horas; N9.81-H]
   │  contrato: ≥ 1 candidato por fuente activa o fuente marcada caída
 2 enriquecer ─► candidatos+etiquetas (Discogs, MusicBrainz, Deezer)             [cuello: MB 1 petición/s]
 3 criticas ──► reseñas (Wikipedia)      ┐  independientes entre sí → posible solape (sin escritura común)
 4 busqueda_inversa ─► reseñas (revistas)┘
 5 clasificar ─► discos.json, descartados.json (con evidencia y motivo)
 6 mapear ──► mapeo_etiquetas.csv (etiquetas nuevas)
 7 clasificar_2 ─► discos.json (con el mapeo nuevo)           ← 5 y 7 son la misma fase dos veces
 8 artistas ──► artistas.json, popularidad, discografía (MB, ListenBrainz)       [cuello: MB]
 9 informe ──► docs/informe.md                         (no crítica)
10 portadas ─► site/img (CAA)                           (lenta)
11 web ──────► site/data, site/d, site/a, rss, cal      [~19.000 ficheros derivados; N9.102-P6]
12 referencias ─► comparativa (¿perdemos discos?)        (no crítica)
13 validar ──► validacion.json, docs/validacion.md, estado.md     [lee todo; 5,9 s + navegador 6-8 min]
14 auditoria ─► auditoria_mensajes.json                 (no crítica)
   │
   ▼   (workflows separados) Pruebas → publicar-rama (puerta) → main → publicar.yml → Pages
```

**Cuellos de botella (por orden de coste):** (1) `recoger` + `enriquecer` ≈ 70-80 % de las ~5,4 h de una carga completa (red a ritmos fijos: MB 1,1 s, Bandcamp 4 s); (2) el hecho de que `completa` y `diaria` caben en un solo trabajo de 340 min a 11-14 min del tope; (3) `web` + git de ~19.000 ficheros por fase; (4) 6-8 min de navegador en `validar` (solo una vez, en la carga) y otros 13 min en cada envío fusionable; (5) los cron con 10-16 h de retraso, que pone el techo real de frescura en «un día sin garantías».

**Orden de implementación recomendado de N9.101/N9.102/N9.103** (cada paso deja el sistema usable; entre paréntesis lo que lo desbloquea):

| Paso | Qué | Por qué en este punto |
|---|---|---|
| 0 | **N9.103-7.1** (vigilante) y **7.2** (volcados: primera ejecución real) | Barato, sin riesgo; hoy no se sabe si la carga llega a ejecutarse ni si A6 funciona |
| 1 | **N9.103-7.3** (limpiar validación: falsas seguridades, pruebas de las 6 sueltas) y **7.4** (reglas con id) | Antes de migrar datos, que la medida sea honesta: si no, no se ve si P4 «sale igual» |
| 2 | **N9.102-1a** (métricas reales) y **N9.103-7.5** (ejecutor único y config por entorno) | Base común del humo y de la carga; sin esto P7/P8 se prueban dos veces |
| 3 | **N9.102-P1 → P2** (medir y crear `almacen.py` + `contratos.yaml`) + **N9.103-7.6** (huella por fase) | El contrato y la huella nacen juntos |
| 4 | **N9.102-P3, 1c, 1d** (cachés al almacén) | Mayor ganancia: 127.357 ficheros → 1 |
| 5 | **N9.102-P4 → 1f → 2.3** (candidatos y discos a tablas; criticas solo insertan) | Con esto 3 y 4 pueden solaparse (**N9.103-7.7**) |
| 6 | **N9.102-P5, 2.1, 2.2, 2.4-2.8, 4.1-4.2, 1e, 1g, 1h, 1i** (en paralelo por carril: clasificación, web, fuentes) | Independientes entre sí |
| 7 | **N9.102-P6** (web desde el almacén) → **P7** (orquestador) → **P8** (corte y reanudar) | P8 es la prueba que valida el resto |
| 8 | **N9.102-P9, P10, P11, P12** + **N9.103-7.8-7.10** (CI sin repeticiones, borrar `ramas`, `humo` y `mejoras`, validar en paquete) | Limpieza; solo con P8 en verde |
| 9 | **N9.101** (cerrar: «git no contiene datos de trabajo») | Es el resultado, no un paso |
| ⚫ | **N9.103-7.11** (escribir las 82 pruebas `web:`) corre en paralelo con el carril web; **N9.102-4.x** las necesita para no regresar | |

### 7. Tareas nuevas (para `data/tareas.yaml`; no las he añadido)

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-7.1 | Vigilante diario independiente (datos obsoletos, ejecución a medias, caché sin guardar, volcado sin construir, 🔴 nuevo) | `.github/workflows/vigilante.yml`, `scraper/vigilante.py`, `tests/test_vigilante.py` | Prueba con 3 estados simulados; el aviso aparece en #30 con un `datos` forzado a 9 días |
| N9.103-7.2 | Primera ejecución real de `volcados.yml` y medida de A6 (% de discos resueltos en local) | `.github/workflows/volcados.yml`, `docs/arquitectura.md` | `gh run list` muestra ≥ 1 ejecución ok; `estado_fuentes.json → musicbrainz.desde_volcado` > 0 |
| N9.103-7.3 | Quitar las ~20 falsas seguridades de `validar` o sustituirlas por pruebas que ejecuten lo que dicen; dar requisito a las 6 comprobaciones sueltas | `scraper/validar.py`, `data/requisitos.yaml`, `tests/test_validar.py` | Ninguna comprobación devuelve «ok» constante; `disco_solo_de_fuente_prohibida` y `cobertura_universo` cuentan en la capa; el total 🟢 baja de forma explicada |
| N9.103-7.4 | Regla ejecutable única con id, severidad y fase dueña; la puerta decide por severidad; W13+ entran con severidad `vigila` | `scraper/validar.py`, `data/requisitos.yaml`, `data/config.yaml` | Un id sin regla (o una regla sin id) falla en `pytest`; `--puerta` ignora `vigila` y para con `bloquea`; ⚫ pasa a «pruebas por escribir» con dueño |
| N9.103-7.5 | Un solo `ejecutar_fase` para carga, humo y pruebas; `NOVEDADES_CONFIG_EXTRA` en lugar de reescribir `config.yaml`; resumen del humo como artefacto | `scraper/pipeline.py`, `scraper/humo.py`, `scraper/config.py` | `test_humo` y una prueba nueva «misma orden con y sin humo recorre las mismas fases»; el humo no deja `.humo_original_*` |
| N9.103-7.6 | Huella de entradas por fase en el estado y contrato de salida que para la carga; intentos con espera y tope | `scraper/pipeline.py`, `data/contratos.yaml` | Cambiar el código de `clasificar` y reanudar repite solo `clasificar` y las siguientes; 3 fallos seguidos no repiten la fase 3 días |
| N9.103-7.7 | Solapar `criticas` y `busqueda_inversa` (sin ficheros comunes) tras P4 | `scraper/pipeline.py` | Tiempo de la carga baja en lo medido por `metricas_carga.json`; hash del almacén igual |
| N9.103-7.8 | CI sin repeticiones: `publicar-rama` reutiliza el resultado de `Pruebas` si el SHA coincide; `aviso.yml` se integra en cada workflow | `.github/workflows/publicar-rama.yml`, `aviso.yml` | `gh run list`: ya no hay ejecuciones omitidas de `aviso`; el tiempo de fusión baja ≥ 5 min |
| N9.103-7.9 | Cola y rama coherentes: la relanzada usa la rama de origen; `universo.yml` usa la cola `datos`; aviso si una ejecución pendiente se sustituyó | `.github/workflows/semanal.yml`, `universo.yml` | Prueba de texto en `test_workflow.py` y una ejecución real por rama |
| N9.103-7.10 | Borrar `mejoras.py` y `data/mejoras.yaml` (ya cubiertos por `tareas`); `verificacion` entra en la puerta de «hecha»; `auditoria` y `estado_peticiones` en una sola | `scraper/mejoras.py`, `scraper/auditoria.py`, `scraper/validar.py`, `tests/` | `pytest` verde; una sola cifra de peticiones cumplidas |
| N9.103-7.11 | Escribir las 82 pruebas `web:` que faltan (o retirar el requisito con motivo), empezando por W13-W16 | `tests/e2e/web.mjs`, `data/requisitos.yaml` | `validacion_web.json` tiene los 224 nombres; ⚫ baja de 89 a 7 |
| N9.103-7.12 | Prueba de recorrido de la orquestación con base de muestra: reanudar, parcial, no crítica, `--desde`, fase fallida repetida | `tests/test_pipeline_recorrido.py` | Las 5 rutas con SIGTERM y SIGKILL (solapa con P8; se hace antes con un `FASES` falso de 3 fases) |
| N9.103-7.13 | Dividir `semanal.yml`: `carga.yml` y `humo.yml`; margen de la completa (326 de 340 min) con corte por fases y vuelta a lanzar | `.github/workflows/` | La completa termina con ≥ 30 min de margen o se parte en dos ejecuciones encadenadas sin pérdida |

**Estado de 7.1, 7.4, 7.10 y 7.11 (20-dic-2026).**
- **7.1 · vigilante y carga en curso.** `vigilante.yml` pregunta a la API si `semanal.yml` tiene ejecuciones `in_progress`/`queued`/`waiting`/`pending` y lo deja en `ejecucion.json` (`carga_en_curso`); `vigilante.en_curso` también lo da por cierto si `estado_pipeline` está sin terminar con latido de menos de `ejecucion_a_medias_horas` (una carga muerta no se esconde: la avisa `ejecucion_a_medias`). Con carga viva no se avisa de `rojo_nuevo` (las comprobaciones de `validacion.json` dependen de datos y web de antes de la carga: así saltó `paginas_de_disco`) y esa pasada deja intacta la base de rojos de la anterior, de modo que al acabar la carga se compara contra una base limpia. Datos viejos, a medias, caché y volcado siguen avisando. Probado con estados simulados (`tests/test_vigilante.py`); sin ejecución real todavía.
- **7.4 · regla única.** Ya estaba hecho en `validar.py` (`problemas_de_forma`, `reglas_sin_requisito`, `severidades`, `puerta` solo por `bloquea`; `tests/test_validar.py`). No se ha cambiado nada.
- **7.10 · `mejoras`: NO se borra todavía.** `data/mejoras.yaml` lo sigue usando la tarea viva N0.32 («las que siguen pendiente») y guarda los límites y las descartadas con su medida, que no están en `tareas.yaml`. Antes de borrar hay que pasar las pendientes a tareas y las descartadas a `docs/fuentes-y-generos.md`. Tampoco se ha tocado `verificacion` ni `auditoria` (fuera de la zona de este paso).
- **7.11 · pruebas web que faltan.** La comprobación `pruebas_web_que_faltan` (requisito P16, severidad `vigila`, nunca cierra la puerta) cuenta los nombres `web:` de `data/requisitos.yaml` que no aparecen como texto en `tests/e2e/*` y no son de un requisito `descartado`. Medido hoy: **0 de 227** (la cifra «82 faltan» de la auditoría ya no es cierta: se escribieron las pruebas). Es una comprobación estática de que la prueba existe, no de que pase ni de que mida lo pedido.

### 8. Riesgos honestos

- La medida de ejecuciones es una muestra (100 de `semanal` desde el 29-nov y ~100 del resto de hoy); no hay histórico más largo y la API de cachés no está permitida desde esta sesión (HTTP 403), así que no he podido medir el tamaño real de la caché de Actions.
- Los 413 min de una ejecución de `semanal` superan el tope del trabajo (340): no lo he explicado; puede ser un reintento o una espera de cola contada como tiempo.
- La clasificación «~55 / ~20 / ~20» de las comprobaciones es mía, a mano, tras leerlas; no es una medida automática. La cifra de «≈ 30 requisitos 🟢 por falsa seguridad» sale de contar los requisitos que dependen solo de esas funciones (estimación).
- El humo cumple su función hoy; lo que propongo no lo arregla, lo simplifica. Tocar `pipeline.py` es de alto riesgo (es lo que corre 5 h): por eso los pasos 7.5 y 7.12 van **antes** de P7.

## N9.103-2 Enriquecer y emparejado con MusicBrainz (13-dic-2026)

Segunda revisión a fondo (corrige y profundiza `N9.102-1` §2-§4 y `N9.102-2` punto 11). Leídos línea a línea `enriquecer.py` (576), `musicbrainz.py` (350), `volcado_mb.py` (276), `cache_almacen.py` (122), `bandcamp.py` (109) y, de `recoger.py`, el bloque 3 «enriquecer» (líneas 355-430) y `_indice_local`/`_args_bandcamp`; también `referencias.py` (usa `MusicBrainz`). Datos reales: rama `datos` superpuesta (`musicbrainz.json` 38.291 entradas, `etiquetas_extra.json` 54.385, `bandcamp.json` 6.030, `discos.json` 13.013, `estado_fuentes.json` del 12-dic). **`data/metricas_carga.json` no existe en `datos`** (nunca se ha subido): no hay tiempos por servicio medidos; los que cito vienen de §5 bis/§8 y del contador de `estado_fuentes.json`. Lo no medido va como «por medir».

### 1. Importante: la fase «enriquecer» son DOS cosas con el mismo nombre

| Qué | Dónde corre | Qué hace | Servicios |
|---|---|---|---|
| **A. Emparejado con MusicBrainz** | **dentro de `recoger`** (bloque 3, `enriquecer_mb`) | `buscar` el disco → `completar` (sellos, pistas, idioma, enlaces, portada CAA, créditos) → `artista` (géneros, etiquetas, enlaces) ; Bandcamp se lee en paralelo con los enlaces que sale de MB | MusicBrainz, Cover Art Archive, Bandcamp |
| **B. «Etiquetas extra»** | fase propia `enriquecer` (`python -m scraper.enriquecer`), **después** de `recoger` | para **todos** los discos: reseñas de agregador, Deezer (enlace, tipo, portada, pistas, lista de canciones, sello/fecha); solo para los que siguen sin subgénero útil: Wikidata, Discogs, Last.fm, TheAudioDB, iTunes, Tidal | Deezer, Wikidata, Discogs, TheAudioDB, Tidal (Last.fm e iTunes apagados), páginas de reseñas |

Lo que **no** dice ningún documento: B hace *tres trabajos distintos* (completar datos de todos los discos con Deezer; buscar etiquetas para los sin subgénero; comprobar enlaces de Tidal) y A escribe en la caché de MB pero **el resultado del emparejado vive repartido en 4 sitios** (`musicbrainz.json`/tabla `cache`, campos `mb`/`mb_artistas` en memoria de `recoger`, `mbid*`/`sello`/`enlaces` en el candidato, `etiquetas_musicbrainz_bandcamp`). `enriquecer` vuelve a leer toda la caché de MB (`cache_almacen.musicbrainz`, 38.291 entradas en memoria) solo para sacar `artistas_de` y `por_nombre`.

### 2. Tabla función a función

| Función | Qué hace | Quién la llama | ¿Producción? | Lee / escribe | Veredicto |
|---|---|---|---|---|---|
| `MusicBrainz.__init__/guardar/_guardar_almacen` | abre caché (almacén SQLite espacio `musicbrainz`, o JSON), guarda solo lo cambiado por huella `hash(json)` | `recoger`, `referencias` | Sí | lee/escribe `cache` (clave `rg:`, `art:`, `artnom:`) | **Mantener**; la huella en memoria (`hash` de 38.291 JSON) se recalcula entera cada guardado (cada 2 min): cambiar a «sucio» por clave |
| `_json` | GET con tope `max_llamadas`, cuenta consultas/reales/caché | `buscar`,`_releases`,`artista` | Sí | `nav.get(usar_cache=True)` | Mantener; **no distingue 404/5xx/red** (todo = `None` = «no guardar»), sin contador de fallos |
| `buscar` | clave `rg:<artista>|<título>`; reintento de «no encontrado»; si `intercambiable`, recursión con artista↔título | `recoger`, `referencias` | Sí | cache `rg:` | **Reescribir**: mezcla política de caducidad, búsqueda y completado; la clave solo usa nombres normalizados (dos discos distintos con mismo artista y título, p. ej. un homónimo de otro año, comparten fila) |
| `_no_encontrado_vigente` | vale «no encontrado» o caduca (10-20 días × duplicación hasta ×4; si hay `volcado`, hasta cambiar el volcado) | `buscar` | Sí | `res["volcado"]`, `intentos` | **Reescribir** (una sola regla, ver §6) |
| `completar` / `_releases` | una llamada `release?release-group=…&inc=labels+media+url-rels+artist-rels&limit=50`; elige la edición «oficial» más antigua | `buscar`, `recoger` | Sí | escribe `release, fecha_release, pais, idioma, sellos, pistas, enlaces, creditos, portada` | Mantener la lógica; **bug de datos: `creditos` existe en 0 de 16.128 entradas completadas** (ver §3) |
| `_elegir` / `_resultado` | puntúa candidatos: 0,6·título + 0,4·artista (+0,02 álbum, +0,01 EP), umbral 0,86 en ambos; regla «Mike/Michael» | `_buscar`, `_buscar_local` | Sí | – | **Mantener** (pero ver §4: el umbral no mira año, tipo ni pistas); `puntuacion` guardada: mín 0,919, **18 de 17.509 < 0,95** (sin zona gris: todo lo aceptado es casi exacto) |
| `_buscar_local` | resuelve con el índice del volcado si hay acierto exacto (artista y título normalizados) | `_buscar` | **Cableado, no demostrado** (§3) | `Indice.candidatos` | Mantener la idea; reescribir el índice (§6) |
| `_buscar` | local → API `release-group` (limit 8) → 2.ª consulta por apellido | `buscar` | Sí | – | Mantener; 2.ª consulta solo si hay ≥ 2 palabras |
| `artista` | `artist/<mbid>?inc=genres+tags+url-rels` | `recoger` (hasta 2 por disco), `referencias`, `enriquecer` (lee) | Sí | cache `art:`; no guarda «sin respuesta» | Mantener; **no hay «no encontrado» para artistas** (`{}` sin guardar: se repite) |
| `creditos_de`, `_servicio`, `artistas_conocidos` | utilidades puras | `_releases`, `artista`, `enriquecer` | Sí | – | **Mantener** (con pruebas) |
| `volcado_mb.lineas_flujo/lineas_volcado/nombre_credito/_credito_corto/indexar/escribir_reducido/pasa_filtro/descargar/ultimo_volcado/Indice.*` | volcado `release-group.tar.xz` (~1 GB) en streaming → índice JSONL.gz filtrado (2023+, Album/EP) | `volcados.yml` (domingos 06:41), `recoger._indice_local` | Cableado (workflow + cache de Actions + config `musicbrainz_indice`) | `data/cache/volcado_mb.jsonl.gz` + `.meta.json` | **Mantener y simplificar**: ver §3 y §6 |
| `volcado_mb.guardar_indice/cargar_indice/buscar_local/construir/reducir/medir` | **segundo formato y segundo camino** de índice | solo `main` y pruebas | **No** | – | **Borrar** (≈110 líneas); el doble `__main__` que decía `N9.102-1` ya no existe (hay uno) |
| `cache_almacen.*` (`abrir_mb`, `musicbrainz`, `registro_guardado`, `importar_http`) | puente caché ↔ almacén | MB, `enriquecer`, `Extras._guardada` | Sí | espacios `musicbrainz`, `http` | Mantener; `musicbrainz()` carga **toda** la caché en un dict (38.291 entradas ≈ 26 MB) cada vez que arranca `enriquecer` |
| `Bandcamp.disco/_buscar_en_artista/_leer_disco` | página del disco o `/music` del artista → JSON-LD (pistas, etiquetas, portada, fecha, sello) | `recoger` (hilo aparte) | Sí | `bandcamp.json` entero cada guardado (2,3 MB) | Mantener, mover a almacén; 5.246 de 6.030 con datos (**87 %**), 784 «nada»; 4 s por página |
| `Extras._json/_contar/avisos/_no_existe/_recordar_404` | GET JSON de cualquier servicio con contadores y avisos E6/E7 | todo `Extras` | Sí | `etiquetas_extra.json` (18,7 MB, reescrito entero cada 100 discos) | Mantener la idea de contadores y avisos; **mover a almacén y a una capa común con MB** |
| `Extras.wikidata/precargar_wikidata/_generos_wd/_etiquetas_wd` | géneros P136 del artista por lotes de 50 | `procesar` | Sí | `wd:`, `wdp:`, `wdl:` | Mantener; **`wdp:` está en 0 entradas en la caché publicada** (se guarda solo en memoria si todo fue bien; por medir) |
| `Extras.discogs/_discogs_estilos` | estilos+géneros del disco por enlace de MB, o búsqueda en discografía del artista (necesita token); nota de usuarios | `procesar` | Sí | `dg:`,`dga:`,`dgr:` | Mantener, ver §3 (rendimiento bajo) |
| `Extras.deezer/canciones_deezer/deezer_disco` | búsqueda exacta y libre, rescate por artista principal y título sin «(Deluxe)», pistas, ficha | `procesar` | Sí | `dz:`,`dzc:`,`dza:` | Mantener; **condición de relectura rota** (§3) |
| `Extras.itunes` | búsqueda de Apple | `procesar` si `itunes.activo` | **No** (apagado, 403 del 28-nov) | `it:` 952 entradas | **Borrar** (con `Last.fm`) |
| `Extras.lastfm` | etiquetas de oyentes | `procesar` si hay clave | **No** (`lastfm_sin_clave: true`; 0 entradas `lfm:`) | – | **Borrar** |
| `Extras.tidal_vivo` | GET a la página de Tidal para ver si existe (95 por carga, tope 1.500) | `procesar` | Sí | `tidal:` 961 (917 vivas = 95 %) | **Reescribir** como comprobación de enlaces aparte (no es enriquecimiento) |
| `Extras.theaudiodb/tadb_fecha` | género/estilo del artista con la clave pública `123`; tope 1.200 por carga | `procesar`, ordenación | Sí | `tadb:` | Mantener (E4 midió que aporta), ver §3 |
| `portada_de_resena`, `completar_con_deezer` | portada desde página de reseña; sello y fecha desde Deezer | `procesar` | Sí | – | Mantener (pocas: `portada_origen` solo 39 discos) |
| `enriquecer.main/procesar` | orquesta todo, **una sola función de 70 líneas con 11 `if`** | pipeline | Sí | `candidatos` entero, `etiquetas_extra.json`, `estado_fuentes.json` | **Reescribir** en pasos con contrato (§6) |
| `referencias.py` (uso de MB) | lee MB para saber por qué no están discos de listas de referencia | pipeline | Sí | cache `rg:`/`art:` | Mantener, usará la misma API |

### 3. Medidas con datos reales (13-dic, rama `datos`)

**3.1 Emparejado con MusicBrainz (`musicbrainz.json`)**

| Medida | Valor |
|---|---|
| Entradas | 38.291 (`rg:` 25.493, `art:` 12.780, `artnom:` 18) |
| `rg:` encontrados | 17.509 (**68,7 %**) · no encontrados 7.974 (**31,3 %**) |
| Encontrados y completados (`release`) | 16.128 (92 %) |
| Con sellos / país / idioma / pistas / enlaces / portada CAA | 13.404 / 14.128 / 14.284 / 16.099 / 15.398 / 14.955 (de 16.128) |
| `creditos` (N9.100) | **0 de 16.128**: la clave no existe en ninguna entrada. El código la pide con tope 300 por carga (`creditos_por_ejecucion`); o ninguna carga larga ha llegado a guardarla, o el tope no se aplica. La web (`web.py` línea 43/369) tiene el campo y el candidato lo copia (`recoger.py:810`): **función construida y nunca alimentada** (por medir en la próxima carga) |
| «No encontrado» con campo `volcado` | **0 de 7.974**; con `intentos` | **0** → **ninguna entrada se ha guardado todavía con el índice del volcado cargado**. El cableado existe (`volcados.yml` domingo 06:41, `semanal.yml` restaura la caché con `restore-keys: volcado-mb-`, `config.enriquecimiento.musicbrainz_indice` está puesta; **el N9.102-1 hecho 5 decía que faltaba la clave: ya no es cierto**), pero ningún dato demuestra que haya llegado a usarse (`estado_fuentes.musicbrainz` no cuenta `desde_local`) |
| Último contador publicado (parcial, 12-dic) | 2.904 consultas, **2.903 reales, 1 de caché**; 19.063 peticiones HTTP totales. A ~1,1 s por llamada son **≈ 53 min solo de espera de MB** |
| Puntuación de lo aceptado | mediana 1,02 (con bonus); ninguna < 0,919; 18 < 0,95. Es decir, el umbral 0,86 nunca se roza: **no hay zona gris** que revisar |
| Artistas `art:` con género o etiqueta | 7.925 de 12.780 (**62 %**) → 4.855 artistas (38 %) sin ninguna etiqueta MB |
| Discos finales con `mbid` | 9.587 de 13.013 (**73,7 %**) → **3.426 discos sin MBID** (sin identificador estable, sin idioma verificado: `idioma` falta en 4.608) |
| Servicios que MB aporta como enlace del disco | apple 8.332, bandcamp 8.120, spotify 7.308, deezer 7.128, tidal 6.355, discogs 3.938, qobuz 3.619 |

**3.2 Fase B «etiquetas extra» (`etiquetas_extra.json` 54.385 claves; `estado_fuentes.etiquetas_extra` del 12-dic)**

| Servicio | Entradas en caché | Acierto | Llamadas reales (último estado) | Aporta de verdad |
|---|---|---|---|---|
| Deezer `dz:` | 18.730 | 14.346 hallados (**76,6 %**); 4.297 «no está» (4.101 de diciembre: **se reintentan cada 7 días**, 5.801 llamadas reales por carga) | **5.801** | portada en 2.399 discos finales, enlace en 10.994, tipo en 10.723; **tipo desconocido (`None`) en 2.290 discos finales (17,6 %)**; etiquetas de género en 5.401 etiquetas → **3.314 discos** |
| Deezer canciones `dzc:` | 13.556 | – | – | lista de pistas en 10.723 discos. **0 de 13.556 listas tiene la clave `r`** (popularidad), y el código relee si falta: `canciones_deezer` y `procesar` repiten la comprobación `all("i" in c and "r" in c)` para todos los discos con canciones en cada carga; la «canción más escuchada» de la web no tiene dato (por medir si Deezer devuelve `rank`) |
| Deezer ficha `dza:` | 7.710 | 7.710 con sello y fecha, 6.581 con géneros | – | `sello_origen: deezer` en 3.196 discos finales; `fecha_origen: deezer` en 767 |
| Discogs `dg:`/`dga:`/`dgr:` | 1.765 + 2.922 + 574 | por enlace directo 100 %; por búsqueda del artista (`dga:`) **1.418 de 2.922 = 48,5 %**; nota de usuarios solo 169 de 574 (29 %) | 1.160 reales (+135 caché) | 2.248 etiquetas en 724 discos (**5,6 % de los discos finales**) |
| Wikidata `wd:` | 1.441 | 1.029 con géneros (**71 %**) | 564 | 647 etiquetas en 311 discos |
| TheAudioDB `tadb:` | 4.739 | **1.334 con datos (28 %)** | 1.205 (tope 1.200 alcanzado) | 1.951 etiquetas en 1.184 discos; con tope 1.200 y ~6.700 pendientes, tarda ~6 cargas en cubrir |
| Tidal `tidal:` | 961 | 917 vivas (95 %) | 95 | quita enlaces muertos (no etiquetas) |
| iTunes `it:` | 952 | 422 con datos (44 %) | **0 (apagado)** | 0 |
| Last.fm `lfm:` | 0 | – | **0 (sin clave)** | 0 |

Resultado de B sobre los 13.013 discos finales: **4.021 con `etiquetas_extra`** (31 %); de ellos 3.083 acaban con subgénero. Aproximación (solo discos sin etiquetas de MB/Bandcamp ni originales): el subgénero depende **solo** de Deezer en 1.558, TheAudioDB en 913, Discogs en 369 y Wikidata en 93 discos (se solapan). Hoy **1.391 discos siguen sin subgénero**. Última ejecución registrada: 6.718 candidatos sin subgénero útil antes de B, 1.437 resueltos (21 %).

**3.3 Hallazgos que cambian el diseño**

1. **Deezer pesa casi todo** (5.801 de ~8.800 llamadas reales de B, 66 %) y su rendimiento neto es medio: 23 % de las búsquedas fallan y se repiten semanalmente. Fallan sobre todo discos *anunciados* (aún no salen), así que repetir cada 7 días es razonable, pero **sin saber la fecha de salida del disco la regla es ciega**: debería reintentar solo entre fecha-7 d y fecha+14 d.
2. **El emparejado MB busca por texto, no por identificador.** Un disco que ya viene con enlace de MB, Deezer, Bandcamp o Apple (p. ej. el radar de MusicBrainz y de Deezer son 19.000 de 77.563 items y ya traen su MBID/ID de Deezer) igualmente se re-busca por nombre en el otro servicio. Con el MBID conocido se resolvería con 1 llamada de `completar` sin puntuar.
3. **No hay procedencia por campo.** `sello_origen`, `fecha_origen`, `portada_origen` existen para 3 campos de ~25 y no son uniformes (`portada_origen` solo en 39 discos mientras 8.961 portadas son de CAA y 2.399 de Deezer sin marcar). No se puede responder «¿de dónde sale este sello?», ni «¿qué fuente discrepa?».
4. **Orden y cobertura no declarados.** A (MB) corre antes que B; B mezcla `d["deezer"]` y `etiquetas_extra` en el propio candidato y depende de `mbid_artistas` que escribió A. Un `--sin-mb` o el modo humo (MB solo para 30-40 discos) deja a B sin `mbid_artistas` y ninguna comprobación avisa.
5. **`d["etiquetas_extra"]` se reescribe de cero** en cada carga para los que siguen sin subgénero: si TheAudioDB está en tope no se consulta y el disco **pierde** las etiquetas que consiguió antes (porque `extra` se construye solo con lo de esta pasada, no con la caché). Por medir cuántos discos oscilan; es una pérdida silenciosa de datos entre cargas.
6. **La caché de Deezer, Discogs, etc. es otro JSON de 18,7 MB reescrito entero** cada 100 discos, con claves en un solo diccionario con prefijos (`dz:`, `wd:`…): sin caducidad uniforme (siete reglas: 7 días Deezer, 180 días TADB, 60 días 404 Discogs, 14/60 Tidal, nunca MB «hallado»…).
7. **Cuatro cachés con el mismo dato**: respuestas HTTP (almacén `http`), `musicbrainz` (almacén), `etiquetas_extra.json` (JSON) y `bandcamp.json` (JSON). Solo dos están en el almacén.
8. **Tiempos**: no medidos por servicio (`metricas_carga.json` ausente). Cotas: MB ≈ 53 min en la parcial del 12-dic; B: Deezer 5.801 × 0,25-1 s, TADB 1.205 × 2,2 s ≈ 44 min, Discogs 1.160 × 1 s; Bandcamp 525 páginas × 4 s = **35 min** (el mayor, ya en paralelo).
9. **Pruebas**: hay 6 ficheros de pruebas del bloque (`test_enriquecer_*`, `test_deezer_generos`, `test_discogs_nota_usuarios`, `test_cache_almacen`, `test_volcado_mb`, `test_artistas_datos`), todas con navegador simulado; **ninguna prueba toma discos reales y comprueba un resultado esperado de emparejado** (precisión/cobertura). El `medir` del volcado (`mismo MBID`) no se ha ejecutado en datos reales y nadie guarda su salida.

### 4. Brechas frente a los requisitos

| Requisito | Estado hoy | Brecha |
|---|---|---|
| Solo discos en inglés (regla del usuario; criterio de idioma `idiomas_permitidos`) | MB da el idioma de la edición; **4.608 discos (35 %) sin idioma** | Sin MBID no hay idioma; no hay segunda fuente (Deezer/Bandcamp/Discogs no dan idioma). Los que `idioma_desconocido` no descarta son «inglés por presunción» |
| Cobertura de portada ≥ 95 % (mensaje 795 de requisitos; hoy 700 sin portada = 94,6 %) | CAA 8.961 · Deezer 2.399 · Bandcamp 170 · otra 780 · reseña 36 · Apple 3 | cadena de respaldo correcta, **la regla de iTunes (apagada) y la de reseña (39 discos) casi no aportan**; falta Bandcamp como respaldo para los 700 |
| Enlaces directos Tidal/Spotify/Apple (35 %, 35 %, 45 % no bajar) | tidal 3.974, spotify 4.509, apple 5.289 (30,5 %, 34,6 %, 40,6 % de 13.013) | **los porcentajes están justo en el límite**; Spotify y Tidal solo vienen de MB (no hay otra fuente): el 26 % de discos sin MBID no puede tenerlos |
| Reproductor/lista de canciones Deezer (W6/J3, N9.29) | `canciones` en 10.723 discos (82 %) | la popularidad de cada canción (`r`) **no llega** (0 de 13.556) → «Más escuchada» (requisito 1562) queda sin dato |
| Créditos del disco (N9.100) | 0 | función entera sin datos |
| Subgénero para todos (base de la web) | 1.391 sin subgénero (10,7 %) | las 4 fuentes de B resuelven 21-35 % de los pendientes; faltan Bandcamp (etiquetas ya leídas) y MB artista (38 % sin etiquetas) |
| Respeto a servidores (MB ≤ 1/s, Bandcamp ≤ 1/4 s, `robots.txt`, captchas no se saltan) | `Navegador` + `Bloqueado`/`bloqueos` por servicio | cumple; **`Extras` no lleva cortacircuitos por servicio más que ante `Bloqueado`**: 5xx repetidos de Deezer cuentan como `fallos` y siguen llamando hasta el final |
| No gastar dinero | todas gratis; Discogs sin token solo por enlace | OK; TADB usa la clave pública de prueba `123` (no es un contrato: puede cerrarse y no hay aviso salvo `avisos` si > 80 % vacías) |

### 5. Frente a un sistema profesional de enriquecimiento

| Capacidad | Profesional | Aquí hoy |
|---|---|---|
| **Resolución de entidades** | tabla de entidades (artista, disco) con identificadores cruzados (MBID, Deezer id, Discogs id, Bandcamp url, Wikidata Q) y decisión por *puntuación con razones* y zona de revisión | cada servicio busca por texto por su cuenta; la «pareja» es una puntuación 0,6/0,4 de similitud de texto; **sin año, tipo, nº de pistas ni país como pruebas**; sin identificadores cruzados guardados salvo enlaces dentro de `enlaces` |
| **Confianza** | cada vínculo con puntuación y umbral doble (acepta / revisa / rechaza) | un solo umbral 0,86; la `puntuacion` se guarda pero nada la lee |
| **Procedencia por campo** | `valor, fuente, fecha, confianza` por campo; reglas de prioridad configurables | 3 campos con `*_origen`; prioridad escrita en el código (`if not d.get("sello")`, CAA antes que Deezer…) |
| **Idempotencia** | repetir la fase da el mismo resultado; las entradas no dependen del orden | `etiquetas_extra` se rehace de cero (pérdida silenciosa con topes); tope TADB hace que dos cargas sucesivas den resultados distintos |
| **Reanudación** | cada unidad (disco, servicio) marcada como hecha; la parada sigue donde quedó | MB guarda cada 2 min; B guarda cada 100 discos y **vuelve a recorrer todos los discos desde el principio** (solo la caché evita llamadas, pero relee candidatos y recalcula `clasificar_disco` 2-3 veces por disco) |
| **Observabilidad** | métricas por servicio: llamadas, aciertos, tasa de «no encontrado», latencia, errores 4xx/5xx, discos mejorados | contadores en memoria → `estado_fuentes.json` (se pisan en cada carga), `metricas_carga.json` no existe; **no se registra la tasa de acierto por servicio ni el número de campos mejorados** |
| **Pruebas** | conjunto dorado (100-300 pares conocidos con su resultado) y regresión de precisión | solo unitarias con simulaciones; sin conjunto dorado |
| **Configuración** | una tabla por servicio: intervalo, tope, caducidad hallado/no-hallado/error, prioridad por campo | repartida: `enriquecimiento.etiquetas_extra.*`, `caducidad.musicbrainz`, `recogida.*reintento*`, constantes 60/14/7/0,86/40/12/15 en el código |
| **Calidad / auditoría** | informe de coherencia entre fuentes (fecha MB ≠ fecha Deezer) | no existe |

### 6. Rediseño

**Idea:** separar *emparejar* (resolver identidad) de *completar* (traer campos), guardar **identidades y campos con procedencia** en el almacén, y que cada servicio sea una **línea de una tabla de configuración**, no un método de 40 líneas.

**Tablas nuevas en `novedades.db` (SQLite, coherente con `almacen.py` y `data/contratos.yaml`):**

| Tabla | Clave | Columnas | Sustituye a |
|---|---|---|---|
| `entidad_id` | `(disco_id, servicio)` | `id_externo`, `url`, `puntuacion`, `razon` (texto: «título 1,0 · artista 1,0 · año ±0 · pistas 11/11»), `estado` (`hallado`/`no`/`revisar`), `fecha`, `intentos`, `version_volcado` | `rg:`, `dz:`, `bandcamp.json`, `dga:`, enlaces sueltos |
| `campo` | `(disco_id, campo, fuente)` | `valor`, `fecha`, `confianza` | `sello_origen`, `fecha_origen`, `portada_origen`; reglas de prioridad en `data/enriquecimiento.yaml` |
| `etiqueta_externa` | `(entidad, fuente, etiqueta)` | `peso`, `fecha` | `etiquetas_extra` (se **acumula**, no se rehace) |
| `servicio_estado` | `(ejecucion, servicio)` | `llamadas_red`, `de_cache`, `hallados`, `no_hallados`, `errores_4xx`, `errores_5xx`, `segundos`, `campos_mejorados` | contadores en memoria, `metricas_carga.json` |

**Config `data/enriquecimiento.yaml`** (un bloque por servicio): `intervalo_s`, `max_por_carga`, `caducidad: {hallado_dias, no_hallado_dias, error_horas}`, `campos: [...]`, `prioridad`, `activo`. Sustituye las 7 reglas dispersas y el bloque `caducidad.musicbrainz` + 3 claves `recogida.*`.

**Orden del emparejado (de más a menos barato y fiable):**
1. Identificador ya conocido por la fuente (radar MB/Deezer, enlace de Bandcamp/Apple/Discogs en la propia noticia) → sin puntuar.
2. Índice del volcado (`mb_universo`, un solo formato) por (artista, título) normalizados → puntuar con `_elegir` **y año (±1), tipo y nº de pistas** si los hay.
3. API de MB solo para lo que no está y solo si el volcado es anterior a la fecha del disco; «no encontrado» frente al volcado completo vale hasta el volcado siguiente.
4. Desde el MBID: `completar` trae enlaces (Deezer, Bandcamp, Discogs, Apple, Tidal, Spotify) → **esos identificadores se usan antes de buscar por texto** en Deezer/Discogs/Bandcamp (hoy Deezer se busca por texto aun cuando MB ya dio su enlace en 7.128 discos).
5. Texto (Deezer, Discogs) solo como respaldo, con `razon` guardada y zona gris 0,80-0,86 → estado `revisar` (no se acepta, se cuenta).

**Qué se borra:** `Extras.itunes`, `Extras.lastfm`, claves `itunes`/`lastfm` de config, `volcado_mb.guardar_indice/cargar_indice/buscar_local/construir/reducir/medir`, `Indice.guardar` (JSON lista) (~170 líneas), las tres claves de reintento de MB, `etiquetas_extra.json`, `bandcamp.json` (tras migrar). **Se reescribe:** `enriquecer.main/procesar` (en pasos `identificar → completar → etiquetar → comprobar_enlaces`), `MusicBrainz.buscar` y la política de caducidad. **Se mantiene:** `_elegir`, `creditos_de`, `_servicio`, `artistas_conocidos`, `Extras._json/avisos`, lotes de Wikidata, cortesía de `Navegador`.

### 7. Orden de migración en pasos pequeños (cada uno con su prueba; JSON se sigue escribiendo hasta el último)

| Paso | Qué | Prueba |
|---|---|---|
| 1 | Medir: contar en `estado_fuentes` por servicio hallados/no/errores y `desde_local` de MB; subir `metricas_carga.json` a `datos`; registrar `discos_sin_mbid`, `sin_idioma` | tras la próxima carga el fichero existe y `servicio_estado` tiene 8 filas |
| 2 | Quitar iTunes y Last.fm (código, config y 2 pruebas) | Pruebas verdes; `enriquecer` no importa nada de ellos |
| 3 | Arreglar `etiquetas_extra` idempotente: unir lo nuevo con lo guardado por disco | prueba: dos pasadas con tope TADB=0 en la segunda dan las mismas etiquetas |
| 4 | Arreglar la condición de `canciones_deezer` (la clave `r` ausente no obliga a repetir) y medir si Deezer da `rank` | prueba: segunda pasada = 0 llamadas; la web recibe `r` o se documenta que no existe |
| 5 | Comprobar `creditos`: ejecutar `completar` con tope sobre 300 discos (carga de rama) | prueba: ≥ 90 % de esos 300 con la clave `creditos` (lista, aunque vacía) |
| 6 | Medir el volcado: guardar la salida de `medir` y el `desde_local` de una carga con índice; si el acierto local < 40 %, no seguir con el paso 9 | número publicado en `docs/validacion.md` |
| 7 | Conjunto dorado `data/revision_emparejado.csv` (300 pares: 100 MB, 100 Deezer, 100 Bandcamp/Discogs) con la pareja correcta o «ninguna»; chequeo semanal | prueba: precisión ≥ 98 %, cobertura registrada |
| 8 | `entidad_id` y `campo` en el almacén, doble escritura con los JSON; procedencia de `sello`, `fecha`, `portada`, `idioma`, `pistas` | prueba: cada `campo` publicado tiene su fila `campo` |
| 9 | Emparejado por identificador antes que por texto (Deezer, Discogs, Bandcamp desde `enlaces` de MB y de la fuente) | prueba: baja el nº de llamadas de búsqueda por texto en ≥ 30 % con los mismos aciertos |
| 10 | Caducidad única y `data/enriquecimiento.yaml` | prueba: cambiar un valor cambia el comportamiento (sin tocar código) |
| 11 | Zona gris y año/tipo/pistas como pruebas en `_elegir` | conjunto dorado: sin bajada de precisión; ≥ 1 falso positivo corregido |
| 12 | Borrar `etiquetas_extra.json`, `bandcamp.json` y `volcado_mb` duplicado | `tests/test_separacion_codigo_datos.py` y `validar --puerta` en verde |

### 8. Tareas nuevas propuestas (ids N9.103-2.x)

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-2.1 | Métricas reales por servicio de emparejado y enriquecimiento (hallados/no/4xx/5xx, `desde_local`, tiempo) y `metricas_carga.json` subido a `datos` | `musicbrainz.py`, `enriquecer.py`, `bandcamp.py`, `pipeline.py`, `estado_fuentes` | prueba de contadores; el fichero existe en `datos` tras una carga |
| N9.103-2.2 | Quitar iTunes y Last.fm | `enriquecer.py`, `config.yaml`, pruebas | Pruebas verdes; ni rastro de ambos |
| N9.103-2.3 | `etiquetas_extra` acumulativa (idempotente con topes) | `enriquecer.py` | dos pasadas con tope distinto dan el mismo resultado |
| N9.103-2.4 | Arreglar la relectura de canciones de Deezer y comprobar `rank` | `enriquecer.py` | segunda pasada sin llamadas; dato `r` o aviso documentado |
| N9.103-2.5 | Alimentar y comprobar `creditos` (N9.100) | `musicbrainz.py`, carga de rama | ≥ 90 % de 300 discos con la clave |
| N9.103-2.6 | Medir el volcado en datos reales (`medir`, `desde_local`) y decidir si se mantiene el índice | `volcado_mb.py`, `volcados.yml`, `validar` | cifra en `docs/validacion.md` |
| N9.103-2.7 | Conjunto dorado de emparejado de 300 pares y comprobación semanal | `data/revision_emparejado.csv`, `validar.py` | precisión ≥ 98 % |
| N9.103-2.8 | Procedencia por campo (`campo`) en el almacén; `sello`, `fecha`, `portada`, `idioma`, `pistas` | `almacen.py`, `contratos.yaml`, `enriquecer.py`, `recoger.py` | cada campo publicado tiene origen |
| N9.103-2.9 | Emparejar por identificador antes que por texto (Deezer, Discogs, Bandcamp) | `enriquecer.py`, `bandcamp.py` | -30 % de búsquedas por texto, mismos aciertos |
| N9.103-2.10 | `data/enriquecimiento.yaml` con caducidad y topes por servicio; borrar las claves dispersas | config, `musicbrainz.py`, `enriquecer.py` | un cambio de valor cambia el resultado |
| N9.103-2.11 | Deezer: reintentar «no está» solo entre fecha-7 d y fecha+14 d | `enriquecer.py` | baja de ~5.800 a < 2.500 llamadas por carga, sin perder portadas |
| N9.103-2.12 | Zona gris 0,80-0,86 y año/tipo/pistas en `_elegir` | `musicbrainz.py`, conjunto dorado | sin bajar precisión; informe de `revisar` |
| N9.103-2.13 | Cuarta vía de idioma para los 4.608 discos sin idioma (Bandcamp/Discogs/texto de reseña) | `recoger.py`, `enriquecer.py` | sin idioma < 2.000 |
| N9.103-2.14 | Cortacircuitos por servicio en `Extras` (5xx repetidos) y aviso por TheAudioDB cerrada | `enriquecer.py` | prueba con 5xx simulados: para tras N fallos |
| N9.103-2.15 | Mover `etiquetas_extra.json` y `bandcamp.json` al almacén y borrar el volcado duplicado | `cache_almacen.py`, `enriquecer.py`, `bandcamp.py`, `volcado_mb.py` | Pruebas verdes; ficheros fuera de `datos` |

### 9. Qué no he podido medir (honestidad)

- Tiempos por servicio: no existen (`metricas_carga.json` ausente); sólo cotas.
- Si el índice del volcado se ha usado alguna vez en producción: ninguna entrada de `musicbrainz.json` lo registra. Puede ser que las cargas largas aún no lo hayan tenido; el paso 6 lo decide.
- Si `wdp:` y `creditos` faltan por caché antigua (rama `datos` por detrás del código) o por fallo: la próxima carga lo dirá.
- Cuántos discos pierden etiquetas entre cargas (hallazgo 5): es razonado del código, no medido.


## N9.103-5 Auditoría y rediseño: fase artistas (13-dic-2026)

Corrige y profundiza lo escrito en «Fase `artistas`» (N9.81-C, ya desfasada: la mayoría de sus hallazgos T-A1…T-A8 están ya en el código) y en N9.102-3 (que solo trata los ficheros). Alcance: `scraper/artistas.py` (650 líneas, leído entero), lo que lo alimenta (`recoger`/`musicbrainz.artista`, `enriquecer` TheAudioDB/Wikidata, `discos.json`) y lo que lo consume (`web._paginas_artista`, `senales_fama`, `site/app.js`, `validar`). Medido el 13-dic-2026 sobre la rama `datos` superpuesta (`scraper.ramas superponer`: 20.132 ficheros) y sobre el código de `main`. **Sin medir:** tiempos reales de la fase (`estado_pipeline.json` solo conserva la carga en curso: `recoger` «en_curso», sin una sola fase terminada) y precisión de país/ciudad frente a una referencia independiente.

### 1. Hallazgo principal: el código va por delante de los datos y de la web

| Pieza | Código de `main` | Datos en `datos` (13-dic) | Web (`app.js`) |
|---|---|---|---|
| Origen: país / ciudad / tipo / inicio | sí | 7.400 / 4.086 / 7.712 / 5.153 de 8.118 (91,2 / 50,3 / 95,0 / 63,5 %) | se pinta |
| `fin`, `disuelto`, `genero`, `miembros`, `miembro_de`, `colaboraciones` (N9.100) | sí | **0 de 8.118** (`wd_visto` vacío en las 8.162 entradas: la recarga escalonada aún no ha empezado) | **no se pinta nada** (solo aparece `a.fin` una vez, línea 1669) |
| `wikidata` + biografía (`bio`, `bio_url`) | sí | **0**; `data/cache/bio_artistas.json` no existe | no se pinta |
| `lb`, `bandcamp`, `alias` en la ficha | sí | **0** (`artistas.json` sigue con 4 claves: `nombre`, `origen`, `discografia`, `fecha_discografia`) | `bandcamp` se pinta si llega; `lb` y `alias` no |
| `data/artistas_indice.json`, `data/parecidos_artistas.json` | sí | **no existen** (0 artistas con parecidos) | `parecidos` listo, sin dato |
| Discografía paginada (hasta 500) | sí | 62 artistas con exactamente 100 filas (cortados por la versión vieja); `truncada` = 0; no se rehará hasta que caduquen (28-ene-2027) | aviso «tope 100» |

Es decir: se ha escrito mucho código de datos (N9.100) que **todavía no produjo un solo dato** y que la web **todavía no sabe mostrar** (miembros, biografía, género, fin, oyentes, alias). Cualquier rediseño debe cerrar el circuito completo (dato → almacén → exportación → pantalla → prueba) por campo, no ampliar más la recogida.

### 2. Tabla función a función (`scraper/artistas.py`)

| Función | Qué hace | Quién la llama | Producción | Lee / escribe | Veredicto |
|---|---|---|---|---|---|
| `_json_lb` | POST/GET de ListenBrainz por `Navegador` | `_popularidad`, `_fama_lb`, `parecidos_artistas` | sí | red | mantener (pasa a cliente común) |
| `_leer_json`, `_cache_http` | leer JSON / respuesta HTTP guardada | todas | sí | ficheros / almacén | `_leer_json` borrar (almacén); `_cache_http` mantener |
| `_anio`, `generos_de`, `relaciones`, `origen` | convertir la ficha cruda de MusicBrainz en campos | `_discografias` | sí | ficha cruda (no se guarda) | reescribir: se guarda la ficha cruda reducida y estas funciones corren sobre ella (hoy, cambiar una regla obliga a **volver a pedir 8.118 fichas**) |
| `discografia` | filtra release-groups a Album/EP | `_discografias` | sí | — | reescribir: guardar **todos** los tipos (singles incluidos, N9.38) y filtrar al exportar |
| `desplazamiento`, `caducado` | caducidad con reparto estable | `_discografias`, `_fama_lb`, `biografias` | sí | — | mantener (generalizar a caducidad por campo) |
| `principal` | `mbid_artistas[0]` | varias | sí | — | **borrar**: pierde el 2.º artista (418 discos con >1 MBID); sustituir por tabla `disco_artista` |
| `artista_deezer` | elige el artista de Deezer entre las canciones | `_fama_dz` | sí | — | mantener, con umbral en config y guardando la decisión (ver §5) |
| `_guardar_fama` | escribe `fama_artistas.json` | `_fama_dz`, `main`, `fama_artistas` | sí | JSON | borrar (almacén) |
| `_fama_lb` | oyentes por artista, lotes de 100, caducidad 14 d | `main` | sí | `fama.lb`, `lb_fecha` | mantener lógica, mover a almacén |
| `_fama_dz` | id de artista Deezer desde `album/{id}/tracks` y seguidores de `artist/{id}`, caducidad 90 d | `main` | sí | `dz_disco`, `dz` | reescribir: clave por artista, no por disco |
| `fama_artistas` | versión «solo fama» de lo anterior | solo `main --solo-fama` y pruebas | **no** en la carga | — | **borrar** (duplica `main`) |
| `parecidos_artistas` | similares de ListenBrainz labs, tope 9.000 | `main` y `--solo-fama` | sí, pero sin dato en `datos` | `parecidos_artistas.json` | mantener; comprobar por qué no hay fichero |
| `_discografias` | bucle principal MusicBrainz (ficha + discografía), tope 4.000 | `main` | sí | `cache/artistas.json` | reescribir (dos trabajos distintos en un bucle, con la ficha duplicada de `recoger`) |
| `_taxonomia` | carga la taxonomía | `_discografias` | sí | yaml | mantener |
| `_recortar`, `biografias` | Wikidata → Wikipedia por lotes | `main` | sí, sin efecto aún | `bio_artistas.json` | mantener (API por lotes bien hecha) pero ampliar a Wikidata completo (§6) |
| `conciliar_nombres` | alias: discos sin MBID cuyo nombre coincide con un artista conocido | `componer_salida` | sí | — | mantener como **regla de identidad** con confianza, no como campo suelto |
| `bandcamp_de` | enlace Bandcamp por artista | `componer_salida` | sí | `discos.json` | mantener |
| `indice_artistas`, `componer_salida` | escriben `artistas.json` y `artistas_indice.json` | `main` | sí | caches → JSON | reescribir: la exportación vive en `exportar/`, no en la fase |
| `_popularidad` | oyentes/escuchas de cada disco, **todos** los 9.587 `mbid` cada vez, sin fecha | `main` | sí | `popularidad.json` | reescribir: caducidad y distinguir «sin dato» de «no preguntado» |
| `main` | tres hilos (MB, LB, Deezer), `finally` guarda | pipeline | sí | todo | reescribir como orquestador de trabajos independientes |

Código muerto o a medias: `fama_artistas()`; `web.CAMPOS_ARTISTA_OPCIONALES` busca `fin/genero/miembros/colaboraciones/bio` en el nivel raíz de la ficha, donde nunca están (viven dentro de `origen`; llegan por el `**origen`), así que esa lista no hace nada. Tests: 410 líneas en 5 ficheros (`test_artistas*.py`, `test_parecidos_artistas.py`); `test_artistas_fase.py` cubre `main`, el bloqueo y la reanudación.

### 3. Datos reales: qué hay por artista y de dónde viene

Universo: 13.013 discos; 9.587 con MBID de artista (73,7 %); **8.118 artistas con MBID**; 10.741 nombres distintos, de ellos 2.920 sin MBID (3.426 discos, 26,3 %). 47 nombres con más de un MBID (homónimos, bien separados por clave+MBID); 418 discos con más de un artista en MusicBrainz (solo se usa el primero); 758 nombres compuestos («A & B», «A, B», «A feat. B») tratados como un artista.

| Campo | Fuente | Cobertura medida (de 8.118) | Caducidad hoy | Se usa en la web |
|---|---|---|---|---|
| nombre | MusicBrainz | 8.118 | nunca | sí (clave por nombre del disco, no por este) |
| país | MusicBrainz `country`/`area` | 7.400 (91,2 %); sin país 718 | nunca | sí |
| ciudad | `begin-area` | 4.086 (50,3 %) | nunca | sí, con enlace al mapa |
| tipo (grupo/persona) | MusicBrainz | 7.712 (95,0 %); sin tipo 407 | nunca | sí |
| año de inicio | `life-span` | 5.153 (63,5 %) | nunca | sí |
| fin, género, miembros, colaboraciones, wikidata | MusicBrainz (N9.100) | 0 (por recoger) | `wd_visto` | **no** |
| biografía | Wikidata → Wikipedia | 0 (por recoger) | 180 d / 30 d | **no** |
| discografía (Álbum, EP) | MusicBrainz `release-group` | 8.118 con fecha; 8.109 con filas, 9 vacías; 95.076 filas; mediana 6, máximo 100 | 60 d + 0–13 d de reparto; **fechas en 6 días (29-nov a 8-dic)** → ráfaga de ≈ 8.100 peticiones 28-ene a 6-feb | sí |
| oyentes del artista (`lb`) | ListenBrainz | 8.149 en el fichero; 7.898 de los 8.118 con valor > 0 (97,3 %) | 14 d en código; **sin fecha en los datos** actuales | solo en la fama de ordenación; no se muestra |
| seguidores y foto (`dz`) | Deezer | 9.182 artistas Deezer; 10.720 de 10.723 discos con id Deezer resueltos; fechas en 5 días | 90 d | sí |
| oyentes del disco | ListenBrainz | 7.463 en el fichero (7.425 de 9.587 discos = 77,4 %; 38 sobran) | **ninguna** (se piden los 9.587 cada vez) | solo en la fama |
| parecidos | ListenBrainz labs | 0 | 90 d | listo, sin dato |
| Bandcamp | `recoger` | 4.672 artistas con MBID (5.690 discos) | — | solo si llega |

Cobertura de país por tipo: grupos 4.578 de 4.841 (94,6 %), personas 2.638 de 2.861 (92,2 %), sin tipo 178 de 406 (43,8 %). Los 718 artistas sin país son el techo que Wikidata o el volcado podrían subir (**sin medir**).

Tres copias del mismo dato: `cache/artistas.json` 12,4 MB (8.162 entradas; 44 ya sin discos), `artistas.json` 12,3 MB y `site/data/artistas/*` 12,5 MB (8.240 ficheros, 8.306 artistas). `fama_artistas.json` 1,1 MB, `popularidad.json` 0,57 MB.

### 4. Duplicación entre fases (el desperdicio más caro)

1. **La ficha de artista de MusicBrainz se pide dos veces.** `recoger` (`musicbrainz.artista`) la pide con `inc=genres+tags+url-rels` y guarda un resumen (`art:<mbid>`): **11.503 fichas, incluidas las 8.118 de nuestros artistas (100 %)**; de ellas 7.935 traen enlaces, **3.841 ya traen el enlace a Wikidata (47,3 %)**, 5.238 géneros y 7.400 país. `artistas.py` pide la misma ficha con `inc=genres+tags+url-rels+artist-rels` (otra URL, otra caché) → la recarga de N9.100 cuesta **8.118 peticiones a 1,1 s ≈ 2,5 h** que se evitan si una sola petición (con `artist-rels`) sirve a las dos fases y se guarda la ficha reducida una vez.
2. **Wikidata se consulta por tres caminos**: `enriquecer` (géneros P136, por lotes), `mapear` (etiquetas) y `biografias` (sitelinks). Ninguno guarda las propiedades que describen al artista (inicio P571, fin P576, país P495/P27, miembros P527, imagen P18, enlaces).
3. **TheAudioDB** (clave pública de prueba) se usa solo para etiquetas de género, solo si lo demás no resolvió, ≤ 1.200 por carga, y guarda el resultado como etiqueta del disco. Su ficha trae biografía, país, año de formación, miembros y fotos que no se guardan. (**Sin medir** su acierto: la clave pública `123` tiene límites propios y condiciones de uso; no se debe basar en ella la ficha.)
4. **Deezer** se pide en `enriquecer` (búsqueda del disco) y otra vez en `artistas` (`album/{id}/tracks` + `artist/{id}`): el id del artista de Deezer podría salir de la primera sin la segunda.

### 5. Brechas frente a los requisitos y frente a las webs de referencia

Requisitos de `data/requisitos.yaml`: `origen_artistas` (J4, ≥ 80 %: 91,5 %), `discografia_artistas` (J6: 100 %), `popularidad_discos` (J5: 77,4 %), `fama_cobertura` (≥ 95 %: 96,6 %, margen 1,6 puntos), W19/W22/W23/W25 (X123–X143, X250–X253: página de artista), N9.82 (parecidos, foto y fans, biografía, singles, miembros). Se cumplen los umbrales, pero **ninguno mide calidad ni frescura**, solo presencia.

| Elemento (AllMusic / RYM / AOTY / MusicBrainz / Last.fm, según `docs/web.md` §5 y las capturas de `docs/referencias/`) | Estado | Causa |
|---|---|---|
| Biografía con crédito | falta | dato sin recoger y sin pintar |
| Miembros, «miembro de», colaboraciones | falta | idem (código listo desde N9.100) |
| Años activos completos (fin) | falta | idem |
| Géneros propios del artista | falta | idem; hoy solo estilos de sus discos |
| Artistas parecidos | falta | `parecidos_artistas.json` no existe en `datos` |
| Singles, EP, directos por separado | parcial | solo Álbum y EP (74.300 y 20.316 filas) |
| Discografía completa de prolíficos | parcial | 62 cortados a 100 |
| Colaboraciones como varios artistas | falta | 758 nombres compuestos; solo se usa el primer MBID |
| Artistas sin MBID | falta | 2.920 nombres (26 %) sin origen ni discografía; `alias` solo cubre coincidencias exactas |
| Frescura visible («datos de MusicBrainz, 8-dic») | falta | no hay procedencia por campo |
| Oyentes ListenBrainz | guardado, sin mostrar | `lb` no se exporta ni se pinta |

### 6. Contra un sistema profesional de perfiles de artista

| Principio | Hoy | Falta |
|---|---|---|
| Resolución de identidad | MBID del primer artista del disco; alias por nombre exacto; Deezer por el id más repetido en las canciones | tabla `artista` con identificadores externos (`mbid`, `wikidata`, `deezer`, `bandcamp`, `discogs`, `audiodb`) y su **método y confianza**; `disco_artista` con rol y orden (todos los artistas del disco); redirección de MBID fusionados; separar «A & B» |
| Procedencia por campo | ninguna (el origen es «MusicBrainz» implícito; `fama` mezcla dos fuentes) | cada campo = `(valor, fuente, fecha_leída, versión_regla)`; la web puede decir de dónde sale cada dato |
| Caducidad por campo | discografía, `lb`, `dz`, bio la tienen, **origen no** (solo versión) y popularidad no | política en `config` por campo (origen 365 d, discografía 60 d, oyentes 14 d, bio 180 d) y reparto estable por MBID |
| Fusión de fuentes por campo | el primero que responde | orden de prioridad por campo (país: MusicBrainz → Wikidata → TheAudioDB), con el valor perdedor guardado y las discrepancias contadas |
| Idempotencia y reanudación | buena por contenido (entrada con fecha), guardado cada 100 | por trabajo y por artista en una tabla de trabajos (`pendiente/hecho/fallo`, intentos, `reintentar_desde`); el fallo se guarda **ya** (T-A3) |
| Separar crudo de derivado | se guarda lo ya interpretado | guardar la respuesta cruda reducida; reinterpretar sin red |
| Calidad medida | presencia ≥ umbral | tasa de discrepancia entre fuentes, % de campos caducados, % de artistas con ≥ N campos |

### 7. Rediseño (coherente con el almacén SQLite, N9.101–N9.102-3)

Tablas nuevas (`data/novedades.db`, hoy con `disco`, `candidato`, `descartado`, `cache`, `meta`):

| Tabla | Clave | Columnas principales |
|---|---|---|
| `artista` | `id` interno | `nombre`, `clave_web`, `mbid`, `wikidata`, `deezer_id`, `bandcamp_url`, `discogs_id`, `audiodb_id`, `metodo_id` (`mbid_disco`, `nombre_exacto`, `deezer_canciones`…), `confianza_id` |
| `disco_artista` | (`disco`, `orden`) | `artista_id`, `rol` (principal, invitado), `nombre_en_disco` |
| `artista_campo` | (`artista_id`, `campo`, `fuente`) | `valor` (JSON), `leido_el`, `caduca_el`, `version` |
| `discografia` | `rg` (MBID de grupo de lanzamientos) | `artista_id`, `titulo`, `anio`, `tipo`, `secundarios`, `disco_nuestro` |
| `fama` | (`artista_id`, `fuente`) | `valor`, `leido_el`; para discos `popularidad(disco, fuente, oyentes, escuchas, leido_el, consultado)` |
| `parecido` | (`artista_id`, `otro_mbid`) | `nombre`, `puntos`, `leido_el` |
| `trabajo_artista` | (`artista_id`, `tarea`) | `estado`, `intentos`, `error`, `reintentar_desde` |

Los 8 trabajos (`ficha_mb`, `discografia_mb`, `wikidata`, `bio_wikipedia`, `deezer`, `lb_artista`, `lb_disco`, `parecidos`) son funciones independientes con contrato `pendientes(almacen, hoy) -> lista` y `ejecutar(lote) -> resultados`; el orquestador solo reparte tiempo por servidor (un hilo por servidor, ya hecho). `artistas.json`, `artistas_indice.json`, `cache/artistas.json`, `fama_artistas.json`, `popularidad.json`, `parecidos_artistas.json` y `bio_artistas.json` **dejan de existir**: la exportación (`exportar/artistas.py`) lee del almacén y escribe `site/data/artistas/*`, con la regla «si un campo no tiene dato, no se escribe».

**Orden de migración en pasos pequeños (cada uno con su prueba, sin cambiar lo que ve el usuario hasta el 7):**
1. Cerrar el circuito de lo ya escrito: que la web **pinte** `miembros`, `miembro_de`, `bio` (con «Wikipedia, CC BY-SA»), `fin`, `genero`, `lb` y `alias` cuando existan (y nada si no) y que la carga produzca `parecidos_artistas.json`. Prueba: ficha de ejemplo con cada campo en `tests/e2e/web.mjs` y `test_web_artista.py`.
2. Unificar la ficha de MusicBrainz: `musicbrainz.artista` pide con `+artist-rels`, guarda la ficha reducida (campos que usan `recoger`, `enriquecer` y `artistas`) y `artistas._discografias` la **lee** en vez de pedirla. Prueba: contador de peticiones a `artist/` = 0 para los 8.118 ya guardados; los 11.503 siguen válidos para `art:` (no se invalida la caché: la recarga de miembros se reparte en el mismo tope escalonado).
3. Tablas `artista`, `artista_campo`, `discografia`, `fama`, `popularidad`, `parecido`, `trabajo_artista` y doble escritura (almacén + JSON) con la comprobación «mismos 8.118 artistas, mismos campos». Prueba: comparación fila a fila sobre `datos`.
4. Caducidad y fallo por campo y por trabajo (origen, popularidad, oyentes del artista y del disco); pedir solo lo caducado. Prueba: segunda pasada = 0 peticiones; histograma de `leido_el` con ninguna semana > 15 %.
5. Identidad: `disco_artista` con todos los artistas del disco (418 discos con > 1 MBID), `metodo_id` y `confianza_id`; separar «A & B» solo cuando cada nombre resuelve a un MBID. Prueba: 3 colaboraciones conocidas («Elton John & Brandi Carlile») unen sus discos con cada integrante; 0 mezclas entre homónimos.
6. Wikidata como fuente de campos (una consulta por lotes de 50 por MBID/`Q`: inicio, fin, país, miembros, imagen, enlaces) y TheAudioDB como segunda opinión opcional; guardar discrepancias. Prueba: país de Wikidata frente a MusicBrainz en una muestra de 300 (acuerdo ≥ 95 %; los 718 sin país se miden).
7. Exportación desde el almacén (`exportar/artistas.py`) y borrado de los 7 JSON y de `fama_artistas()`, `principal()`, `_leer_json`, `_guardar_fama`, `CAMPOS_ARTISTA_OPCIONALES`. Prueba: `site/data/artistas/*` idénticos al de la doble escritura.
8. Calidad: comprobación en `validar` por campo (cobertura, % caducado, discrepancia) y «procedencia» visible en la ficha. Prueba: la comprobación falla si un campo supera su caducidad en > 10 %.

### 8. Riesgos y no resuelto
- Wikipedia/Wikidata: texto CC BY-SA, hay que acreditar; TheAudioDB con clave pública de prueba: no depender de él (límites y condiciones **sin verificar**).
- El volcado `artist.tar.xz` de MusicBrainz (T-A9) sigue **sin probar**: solo tiene sentido si, tras el paso 2, aún quedan fichas por pedir (miembros de los 8.118: ≈ 8 ejecuciones a 1.000).
- Tiempo real de la fase: no hay medida; el paso 4 debe añadir `metrica` (peticiones, segundos, caché) por trabajo.

### 9. Tareas nuevas (ids N9.103-5.x)

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-5.1 | Pintar en la página del artista los campos que ya produce el código (miembros, miembro de, biografía con crédito, fin, género, oyentes, alias) | `site/app.js`, `styles.css`, `i18n`, `web.py` | `tests/e2e/web.mjs`: cada bloque aparece con dato y no existe sin dato |
| N9.103-5.2 | Que la carga produzca `parecidos_artistas.json`, `artistas_indice.json` y `bio_artistas.json` en `datos` y que `validar` falle si faltan | `artistas.py`, `validar.py` | los tres ficheros existen tras una carga; comprobación en verde |
| N9.103-5.3 | Una sola petición de ficha de MusicBrainz para `recoger` y `artistas` (con `artist-rels`) | `musicbrainz.py`, `artistas.py` | contador de peticiones a `artist/` = 0 para los 8.118 ya guardados |
| N9.103-5.4 | Tablas de artista, campo con procedencia, discografía, fama, parecido y trabajo, con doble escritura | `almacen.py`, `artistas.py` | mismos 8.118 artistas y campos que los JSON, prueba fila a fila |
| N9.103-5.5 | Caducidad y fallo por campo y por trabajo (origen, popularidad, oyentes de artista y disco) y reparto de fechas | `artistas.py`, `config.yaml` | segunda pasada sin peticiones; ninguna semana > 15 % |
| N9.103-5.6 | Identidad: todos los artistas del disco, método y confianza, separar colaboraciones | `artistas.py`, `web.py`, almacén | colaboraciones unen discos con cada integrante; 0 mezclas de homónimos |
| N9.103-5.7 | Discografía completa: todos los tipos (singles incluidos), repaginar los 62 cortados a 100 y marcar `truncada` | `artistas.py`, `web.py`, app | 0 artistas con exactamente 100 filas sin `truncada`; filtro de singles en la web |
| N9.103-5.8 | Wikidata como fuente de campos de artista (inicio, fin, país, miembros, imagen) y medida de acuerdo con MusicBrainz | `artistas.py`, `config.yaml` | acuerdo de país ≥ 95 % en 300 artistas; sube la cobertura de los 718 sin país |
| N9.103-5.9 | Decidir TheAudioDB: medir su acierto y guardar biografía, país y año como segunda opinión, o quitarlo | `enriquecer.py`, `artistas.py` | tabla acierto/cobertura sobre 300 artistas; decisión escrita |
| N9.103-5.10 | Resolver los 2.920 nombres sin MBID: búsqueda por nombre en MusicBrainz con umbral y revisión de muestra | `artistas.py`, `revision_*.csv` | precisión ≥ 95 % en 100 casos; sube el 73,7 % de discos con artista identificado |
| N9.103-5.11 | Popularidad con fecha y distinción «sin dato» / «no preguntado»; fama de Deezer por artista, no por disco | `artistas.py`, almacén | segunda pasada = 0 llamadas a ListenBrainz de disco; `fama_cobertura` sin los 38 sobrantes |
| N9.103-5.12 | Medidas por trabajo (peticiones, segundos, caché, errores) en `metrica` y en `docs/estado.md` | `artistas.py`, `estado.py` | cada trabajo aparece con segundos y llamadas tras una carga; además, cada fuente (MusicBrainz, ListenBrainz, Deezer, Wikidata, TheAudioDB) enseña aportación y tasa de aciertos en `docs/estado.md` («Fuentes de artistas») y en `validar` (`aportacion_fuentes_artistas`, aviso `aviso_aportacion`) |
| N9.103-5.13 | Exportación de artistas desde el almacén y borrado de los 7 JSON y del código muerto | `exportar/artistas.py`, `web.py` | `site/data/artistas/*` idéntico; `test_separacion_codigo_datos` en verde |
| N9.103-5.14 | Comprobación de calidad por campo en `validar` (cobertura, caducado, discrepancia) y procedencia visible | `validar.py`, `requisitos.yaml`, app | falla si un campo supera su caducidad en > 10 % |

## N9.103-6 Auditoría y rediseño: informe, portadas, web y referencias (13-dic-2026)

Alcance: `scraper/informe.py` (324 líneas), `portadas.py` (248), `web.py` (1061), `referencias.py` (181) y lo que la web consume (`site/data`, `site/d`, `site/a`, `rss`, `cal`, `sitemap`). Leído entero, línea a línea. Medido con los datos reales de la rama `datos` (13.013 discos, carga del 8-dic para la web; `data/discos.json` 42 MB). **Límite honesto:** el sistema me denegó ejecutar `python -m scraper.web` en local (escribe en `site/`), así que **no he cronometrado la generación**; el único tiempo que consta es el del comentario de `publicar.yml` («7,5 s» para regenerar toda la web). Los tamaños son de los ficheros que ya estaban en `datos` (que son anteriores a N9.95: no traen `a/`, `base.json`, `sitemap.xml`; esos los crea la publicación).

### 1. Qué hace cada fase y quién la usa

| Fase | Lee | Escribe | La lee alguien en producción |
|---|---|---|---|
| `informe` | discos, descartados, estado_fuentes, taxonomía, mapeo, `revision_clasificacion.csv` | `docs/informe.md` (26 KB, 6 secciones) | Nadie en la web. `validar.informe_secciones` solo comprueba que existan 2 títulos. Lo lee el usuario (poco). |
| `portadas` | discos, `portadas_sin.json` | `site/img/caa/*.jpg` (1.349), `site/img/ext/` (**no existe**), `portadas_sin.json` | La web (copias propias de CAA) |
| `web` | discos, taxonomía, fuentes, mapeo, listas_anuales, artistas, popularidad, fama_artistas, parecidos, config | todo `site/` salvo app.js/styles/sw; además `data/confianza_fuentes.json` y `site/data/generado.json` | Sí, es la salida |
| `referencias` | discos, descartados, config, MusicBrainz (red, 1 consulta por disco desconocido) | `data/referencias.json` | `validar.descubrimiento_referencias` |

### 2. Función a función

| Módulo | Función | Qué hace | Quién la llama | Veredicto |
|---|---|---|---|---|
| informe | `main` (todo en una función de ~270 líneas) | Resumen, comparación con fuentes, calidad, subgéneros, fuentes, descartes, etiquetas | pipeline | **Reescribir** como consulta sobre el almacén; ver §6 |
| informe | `exigir_discos`, `escribir_atomico`, `pct`, `_leer` | utilidades | `referencias` importa `exigir_discos` de informe (acoplamiento raro) | Mover a `util` |
| informe | sección «Frente a Album of the Year» | Texto fijo según estado de la fuente (Cloudflare) | — | **Borrar**: es una frase, no una medida |
| informe | «Posibles duplicados» | Comparación por artista, O(n²) dentro del artista | solo informe | Mover a la consolidación (es una comprobación de datos) |
| informe | tabla por mes y familia («¿mejor que el mercado?») | Web frente a mejor fuente sola; «Web» es la unión, así que **siempre ≥ cualquier fuente**: la cifra no demuestra nada | solo informe | Reescribir: cobertura *independiente* (referencias) |
| portadas | `pendientes`, `pendientes_ext` | Qué portadas faltan | `main`, `copiar_ext` | Mantener (lógica sobre una tabla `portada`) |
| portadas | `reducir`, `preparar_caa`, `preparar_retina`, `reducir_existentes` | Recompresión | `main` | `preparar_retina` **muerto** (retina=false por defecto, 0 ficheros `@2x`); `reducir_existentes` recorre la carpeta cada ejecución: borrar tras una pasada |
| portadas | `copiar_ext` | Copia portadas de revistas (americana-uk…) | `main` | **Nunca ha producido nada** (no existe `site/img/ext`); ver §4 |
| portadas | `main` | Baja CAA a 1 por 1,2 s, máx. 600 por ejecución | pipeline (tope 180 s por fase) | Reescribir: 600 × 1,2 s = 12 min > 180 s; en una ejecución caben ~150 |
| web | `main` | Construye todo: portadas, notas, fama, índice, fichas, años, artistas, RSS, ICS, páginas `d/` y `a/`, sitemap | pipeline, publicar, pruebas | **Partir** en módulos: modelo → vistas → exportadores |
| web | `_carpeta_nueva`/`_intercambiar_carpetas` + globales `_ATOMICO`, `_PENDIENTES`, `_SIN_LANZAMIENTO` | Escritura atómica de carpetas | main | Mantener la idea, quitar el estado global (clase `Salida`) |
| web | `confianza_fecha`, `exactitud_fuentes`, `es_destacado`, `puntuacion`, `fama`, `interes`, `cortes_fama`, `cita`, `resumen`, `listas_por_medio`, `medios_filtro`, `puestos_del_anio`, `etiquetas_visibles` | **Lógica de negocio** (qué es «destacado», cuánta fama) metida en el exportador | main | **Mover a una capa de «vistas»** (SQL o módulo `metricas`), el exportador solo serializa |
| web | `trozo_ficha`, `clave_archivo`, `clave_respaldo`, `expandir_portada`, `srcset_portada`, `_orden_semana`, `puestos_del_anio`, `TAMANOS_TARJETA` | **Gemelas de funciones de `app.js`** (7 pares) «debe coincidir con…» | main, previa | Mantener, pero con vectores de prueba compartidos (§6, W6.4) |
| web | `_portadas`, `portada_permitida`, `compactar_portada`, `hosts_imagen` | Elegir portada; cierre de hosts; abreviar | main, previa | Reescribir: una sola función que lee la tabla de portadas |
| web | `_paginas_artista` | 1 JSON por artista (+ `d` con sus discos) y `a/<clave>.html` | main | Mantener, hacer incremental |
| web | `_paginas_disco` | 13.013 HTML de redirección | main | **Reescribir** (hay un fallo, §3) |
| web | `_rss`, `_ics`, `escribir_sitemap`, `marcar_modo` | Salidas pequeñas | main | Mantener (con arreglos §3) |
| web | `_precargar_portadas`, `_previa_portada`, `_versionar_shell`, `_idiomas_en_html`, `regenerar_previa` | **Edita `index.html` con expresiones regulares** (previa y precarga) | main, `--previa`, publicar | Mantener de momento; es lo más frágil: sustituir por plantilla (§6) |
| web | `exigir_entradas` | Falla si faltan artistas/popularidad/fama | main | Mantener |
| referencias | `leer_referencia`, `leer_listenbrainz`, `urls_base` | Lee Metacritic (regex sobre HTML) y ListenBrainz | main | Mantener; la regex es la parte frágil (`minimo_items` ya avisa) |
| referencias | `main` | Para cada disco ajeno desconocido pide a MusicBrainz sus géneros | pipeline | Mantener, pasar a la caché del almacén |
| referencias | `buscar_artista` | Búsqueda de artista por nombre | main | Mantener |

### 3. Hechos medidos y fallos hallados

**Qué sale y cuánto pesa** (bytes sin comprimir / comprimidos con gzip nivel 6; GitHub Pages sirve gzip):

| Salida | Ficheros | Bruto | gzip | Quién lo pide |
|---|---:|---:|---:|---|
| `site/d/<id>.html` | 9.394 (los datos de la rama son viejos; hoy 13.013) | 9,5 MB (~1 KB c/u) | 4,4 MB | Solo robots y quien comparte un enlace |
| `data/fichas/AAAA-MM-NN.json` | 867 | 19,5 MB | 5,6 MB | Al abrir una ficha (~10 KB) |
| `data/anio/AAAA.json` | 3 | 5,0 MB | 1,4 MB | La web, en segundo plano |
| `data/discos.json` (índice completo) | 1 | 5,0 MB | 1,4 MB | **Nadie en producción**: `app.js` no lo pide (solo lo nombra un comentario); lo leen `validar`, pruebas y `--previa` |
| `data/inicio.json` | 1 | 1,4 MB | 0,4 MB | Arranque |
| `data/artistas/*.json` | 8.240 de 10.741 artistas | 12,5 MB (mediana 869 B, máx. 21 KB) | 6,0 MB | Al abrir un artista |
| `data/listas`, `data/mejores` | 8 + 7 | 1,4 MB | 0,26 MB | Al abrir «Lo mejor» |
| `rss/*.xml` | 173 (1 todo + 9 familias + ~163 subgéneros) | 3,9 MB | 0,8 MB | Casi nadie fuera de la primera de la lista |
| `cal/*.ics` | 12 | 0,18 MB | 0,04 MB | Suscripciones |
| `img/caa/*.jpg` | 1.349 | 46 MB (34 KB de media) | sin ganancia | Tarjetas |

Total de `site/`: ~158 MB en disco, **~24.000 ficheros pequeños** (13.013 `d/` + 10.741 `a/` + 8.240 `artistas/` + fichas…), que es lo que hace lenta la subida del paquete de Pages (tar), no el peso.

**Dónde está el peso del índice (4,9 MB):** portada 0,63 MB, **`portada_alt` 0,58 MB (12 %)**, id 0,49, subgéneros 0,49, título 0,38, familias 0,34. **De las fichas (19,5 MB):** canciones 5,8 MB (30 %), fuentes 3,7, **enlaces 3,5**, reseñas 2,9, **`portada_grande` 1,5 MB (derivable del campo `portada` con la regla de `srcset_portada`: no hace falta guardarla)**, etiquetas 0,56.

**Redundancias:** (a) el mismo registro del disco vive en `discos.json`, `anio/AAAA.json`, `inicio.json` y, con N9.95, dentro de cada `artistas/<k>.json` (`d`) : cuatro copias; (b) `portada_grande` y `portada_alt` se calculan, no se guardan; (c) 163 RSS de subgénero repiten items de la familia.

**Portadas (13.013 discos):**

| Origen final | Discos | % |
|---|---:|---:|
| Deezer (CDN, enlace directo) | 10.695 | 82,2 |
| Cover Art Archive, copia propia | 1.346 | 10,3 |
| Bandcamp / Apple | 33 | 0,3 |
| CAA sin copia | 3 | 0,02 |
| **Con portada** | **12.077** | **92,8** |
| Sin portada (nadie la tiene) | 700 | 5,4 |
| **Bloqueadas por el cierre de hosts** (revistas: americana-uk 75, bluesblast 49, getreadytorock 32, americanahighways 31, klof 23, angrymetalguy 17, otras 9) | 236 | 1,8 |

Hallazgos: (1) las 236 revistas bloqueadas **se perderían para siempre**: `copiar_ext` las rescataría, pero no se ha ejecutado nunca (no hay `data/portadas_ext_sin.json` ni `site/img/ext`); además solo se copian si la fase `portadas` termina, y su tope es 180 s. (2) **El 82 % de las portadas depende de Deezer** sin copia ni plan B: si cambian la URL o bloquean el acceso desde navegadores, la web pierde el 82 % de las imágenes. (3) `portadas_sin.json` está vacío (`{}`): nunca se ha registrado una portada inexistente, lo que cuadra con que `portada` de CAA solo se pone si MusicBrainz ya confirmó imagen; se puede quitar esa maquinaria o conservarla como red. (4) No se guardan ancho y alto de ninguna portada: el hueco de la tarjeta se reserva por CSS, no por dato.

**Fallos reales (a corregir):**
- `_paginas_disco`: `og:image` lleva la portada *relativa* (`img/caa/x.jpg`) en un HTML que está en `d/`: **rota para el 10 % de los discos** (1.346 con copia propia) y nunca lleva `URL_WEB`. En `a/` sí se antepone. Además las páginas `d/` no llevan `canonical` y usan `meta refresh` + JS: para buscadores son páginas casi vacías (13.013 páginas de ~1 KB sin contenido), y **no están en el sitemap** (solo la portada y `a/`).
- RSS: `<img src="img/caa/…">` relativo dentro de un lector externo: imagen rota en las mismas 1.346 entradas. Sin `atom:link rel=self` ni `enclosure`, `language` fijo `es`.
- `web.main` escribe `site/data/discos.json` y **lo vuelve a leer** de disco (5 MB) para trocearlo.
- `confianza_fuentes.json` (en `data/`) se escribe desde la fase web: una salida de datos metida en un exportador.
- `informe`: `from .util import normalizar` repetido; la tabla «Web vs fuente» no puede perder nunca (es la unión); la comparación con AOTY es texto fijo; secciones nunca leídas.
- `referencias`: la lectura guardada (`data/referencias.json`) es del **8-dic y solo trae Metacritic** (151 discos: 113 en la web, 3 perdidos, 23 descartados con motivo, 7 no son novedad, 1 otro género, 4 sin género); aunque `config.yaml` ya declara ListenBrainz, no consta que se haya ejecutado. La base comparable real es **116 discos** (113 + 3): 97,4 % cubierto. Es una muestra pequeña; el límite `perdidos_max_pct: 10` con 116 discos tiene un margen de ±3 puntos. Consulta a MusicBrainz a ~3,6 s por disco: con 240 s de tope, ~65 discos por ejecución; el resto queda «sin_comprobar».

### 4. Brechas frente a los requisitos

| Requisito | Estado |
|---|---|
| Portada para el disco (W: tarjeta con imagen) | 92,8 %; 7,2 % sin imagen (5,4 % inevitable, 1,8 % recuperable con `copiar_ext`) |
| Rendimiento (`presupuesto_rendimiento.yaml`: hosts cerrados) | Cumplido por cierre de hosts, a costa de perder 236 portadas que no se han copiado |
| Compartir un disco (og) | Roto en el 10 % (imagen relativa) |
| SEO / páginas indexables | `a/` sí; `d/` no (redirección sin contenido ni canonical ni sitemap) |
| Suscripciones RSS/ICS | Existen; imágenes relativas rotas; 163 RSS que casi nadie usa |
| «¿Perdemos discos?» (P/D.4) | Una referencia real (Metacritic, 116 comparables) |
| Informe útil para el usuario | 26 KB de tablas que ninguna salida lee; no hay un «qué cambió desde la semana pasada» |

### 5. Frente a un generador de sitios estáticos profesional

| Práctica | Hoy | Falta |
|---|---|---|
| Un modelo de datos y varias exportaciones | Cada exportación recalcula lo suyo dentro de `main` (fama, destacado, citas, puestos) | Capa «vistas» única; los exportadores solo serializan |
| Versión de esquema en cada fichero | Ninguna (`puesto_en_detalle: true` es un parche) | `esquema: N` en cada JSON; la web lo comprueba y avisa |
| Salida incremental/caché de contenido | Se borra y reescribe todo (24.000 ficheros) | Manifiesto con hash por fichero: no escribir lo que no cambió; permite medir qué cambia cada día |
| Imágenes responsivas | srcset por reglas de URL (Deezer, CAA, Bandcamp, Apple); local sin srcset | Tabla de portadas con tamaños; local 250/500 en webp |
| Plantillas | HTML por f-strings y parches con regex a `index.html` | Plantillas (Jinja o `string.Template`) con zonas fijas |
| Paridad Python/JS | 7 funciones gemelas con comentario «debe coincidir» | Fichero de vectores `tests/vectores_web.json` que leen las dos pruebas (Python y Node) |
| Enlace permanente y SEO | `d/` sin canonical ni sitemap | Página `d/` con contenido real (título, autor, fecha, nota, 3 reseñas) y canonical |
| Presupuesto de tamaño | Hay para rendimiento, no para la salida | Tope de bytes por clase de fichero, que falle la generación |

### 6. Rediseño y orden de migración (coherente con el almacén SQLite de N9.102-3)

Principio: el almacén es la verdad; **web = una exportación** que lee vistas y escribe ficheros con esquema versionado. El informe es otra exportación (a Markdown) de las mismas vistas.

1. **Tabla `portada`** en el almacén: `(disco, origen, url, copia_local, bytes, ancho, alto, estado, comprobada)`. `web._portadas`, `portada_permitida`, `portadas.pendientes*` pasan a leer/escribir ahí. `portada_alt` y `portada_grande` se derivan al exportar (se quitan de índice y fichas).
2. **Vistas SQL** (`v_indice`, `v_ficha`, `v_artista`, `v_fama`, `v_destacado`): la lógica de `fama`, `puntuacion`, `es_destacado`, `cita`, `puestos_del_anio` pasa de `web.py` a `scraper/metricas.py` (puro, probado) que las vistas alimentan.
3. **Exportadores pequeños** en `scraper/exportar/`: `indice.py`, `fichas.py`, `artistas.py`, `paginas.py`, `feeds.py` (RSS+ICS), `sitemap.py`; `web.main` queda como orquestador de ~30 líneas y una clase `Salida` (sin globales) que escribe en `.nuevo/` y cambia al final, y un `manifiesto.json` con sha de cada fichero.
4. **Páginas `d/` reales**: contenido en el HTML (artista, título, fecha, sello, nota, reseñas con enlace, portada), `canonical`, `og:image` absoluta, entrada en el sitemap (que parte en `sitemap-d.xml` + `sitemap-a.xml` y un índice).
5. **Quitar lo que nadie pide**: `data/discos.json` no se despliega (las pruebas y `validar` lo leen de `datos` o de una opción `--completo`); RSS por subgénero → solo `todo`, familia y los 20 subgéneros con más discos (el resto se genera bajo demanda si el usuario lo pide); `d` dentro de `artistas/<k>.json` se mantiene (evita bajar `inicio.json`) pero sin repetir los campos derivados.
6. **Portadas**: la fase `portadas` pasa a trabajar por lotes con tope de tiempo real (no de cantidad) y reanuda; `copiar_ext` se ejecuta una vez a mano (236 portadas, ~5 min) y se registra su resultado; opcional, decisión del usuario: espejo de Deezer solo de los discos de las últimas 6 semanas (~600 imágenes de 12 KB), con el enlace directo como respaldo.
7. **Informe**: dejar 4 secciones leídas por alguien (resumen y cobertura, cambios desde la semana pasada, descartes por motivo, etiquetas pendientes). El resto vive ya en `validacion.md` y `estado.md`; «¿mejor que el mercado?» se sustituye por la tasa de pérdidas de `referencias` (cobertura independiente).
8. **Referencias**: una tabla `referencia(fuente, artista, titulo, resultado, motivo, generos, comprobada)` con caché de MusicBrainz del almacén; leer ambas referencias (Metacritic y ListenBrainz) y aumentar la base comparable, que hoy son 116 discos.

### 7. Tareas nuevas

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-6.1 | Arreglar `og:image` relativa en `d/` y RSS | `_paginas_disco` y `_rss` anteponen `URL_WEB` (o `../`) a `img/…`; añadir `canonical` a `d/` | Prueba: ningún `og:image` ni `<img>` de RSS que no empiece por `http`; lo mide `validar` sobre `site/` |
| N9.103-6.2 | Ejecutar `copiar_ext` y cerrar las 236 portadas de revistas | Una pasada con tope de tiempo, `portadas_ext_sin.json`; el informe cuenta «sin portada recuperable» | `% con portada` ≥ 94,5 en `validacion.md` (hoy 92,8) |
| N9.103-6.3 | Fase `portadas` con tope de tiempo y reanudación | Cortar por segundos (config), no por cantidad; borrar `preparar_retina` y `reducir_existentes` tras una pasada | Prueba: con 10 s de tope no pasa de 10 s y deja el resto pendiente |
| N9.103-6.4 | Tabla `portada` en el almacén (con ancho/alto/bytes) | Migrar `portadas_sin.json`; `web._portadas` lee de ahí | Prueba: mismos 12.077 discos con portada antes y después |
| N9.103-6.5 | Dejar de guardar `portada_alt`/`portada_grande`; derivarlas | Quitar del índice y fichas; la web las calcula (ya tiene `srcsetPortada`) | Índice −12 %; prueba e2e de portada de respaldo sigue en verde |
| N9.103-6.6 | No desplegar `data/discos.json` | Sacarlo de `site/` (queda en `datos`); `validar` y pruebas leen otro origen | `site/` −5 MB; `web.mjs` en verde |
| N9.103-6.7 | Páginas `d/` con contenido y en el sitemap | Plantilla con artista, título, fecha, sello, nota y reseñas; `sitemap-d.xml` | Prueba: cada `d/` tiene `<h1>`, canonical y está en el sitemap |
| N9.103-6.8 | Vectores compartidos Python/JS | `tests/vectores_web.json` con casos de `trozo_ficha`, `clave_archivo`, `clave_respaldo`, `expandir_portada`, `srcset_portada`, orden de la semana; los leen `pytest` y `node` | Falla si una de las dos implementaciones se aparta |
| N9.103-6.9 | Partir `web.main` y sacar las métricas | `scraper/metricas.py` (fama, destacado, puntuación, cita, puestos) y exportadores; clase `Salida` sin globales | Salida **idéntica byte a byte** (comparar sha de todos los ficheros antes y después) |
| N9.103-6.10 | `esquema` en cada JSON y manifiesto de salida | `{"esquema": 1}` y `site/data/manifiesto.json` (sha, tamaño); presupuesto de bytes por clase | La generación falla si un tipo de fichero pasa su presupuesto |
| N9.103-6.11 | RSS reducido y correcto | Solo `todo`, familias y subgéneros grandes; `atom:link self`; fecha de construcción real | `site/rss` ≤ 40 ficheros; validador de RSS en prueba |
| N9.103-6.12 | Informe a 4 secciones leídas, desde el almacén | Quitar AOTY, tabla «Web vs fuente» y duplicados (van a consolidación); añadir «cambios desde la semana pasada» | `informe.md` ≤ 8 KB; `validar.informe_secciones` comprueba las 4 |
| N9.103-6.13 | Referencias: leer las dos fuentes y subir la base | Ejecutar ListenBrainz y Metacritic; caché de MusicBrainz del almacén; tabla `referencia` | `validacion.md` muestra ≥ 300 discos comparables y su tasa de pérdidas |
| N9.103-6.14 | Decisión del usuario: espejo de portadas de Deezer | Solo discos de las últimas 6 semanas, webp 250 px, con enlace directo de respaldo | Medir cuántas portadas se ven si Deezer falla (prueba con ese host bloqueado) |

Orden: 6.1 (arreglo hoy, 1 paso) → 6.2 → 6.6 → 6.5 → 6.3 → 6.8 → 6.9 → 6.4 → 6.7 → 6.10 → 6.11 → 6.12 → 6.13 → 6.14. Los tres primeros no tocan el almacén y se pueden hacer ya; 6.9 es el único de riesgo (se protege con la comparación byte a byte).

### 8. Riesgos y lo que no sé

- No he medido el tiempo de generación ni de `portadas` (el entorno denegó ejecutar `web.py`); la cifra «7,5 s» es la del flujo de publicación. 6.9 debe empezar midiéndolo con `cProfile`.
- Los ficheros de `datos` son de antes de N9.95: el recuento de `a/` (10.741 páginas) es el esperado por la lógica, no una medida.
- Quitar `data/discos.json` del despliegue (6.6) exige comprobar que `tests/e2e/web.mjs` (que lo pide en el navegador) lo lea de otro sitio; por eso va después de 6.1 y 6.2.
- El espejo de Deezer (6.14) puede chocar con sus condiciones de uso; no lo propongo como hecho, es una decisión que toca al usuario.


---

## N9.103-1 Segunda auditoría a fondo: fase `recoger` (13-dic-2026)

Corrige y profundiza **N9.102-1** (que era superficial y en parte ya no es cierto). Leído línea a línea: `recoger.py` (858 líneas), `lectores.py` (865), `http.py` (569), `radar.py` (275), `util.py` (150), `consolidar.py` (203, solo la unión de candidatos), `data/fuentes.yaml` (81 fuentes, 1.323 líneas) y las claves `ventana`, `recogida`, `peticiones`, `caducidad`, `almacen` de `config.yaml`. Datos reales de la rama `datos` (`estado_fuentes.json` de la carga del 12-dic, 30 trozos de `data/candidatos/`, `discos.json`, `descartados.json`, `novedades.db`). **No hay medida de tiempo por fuente: `data/metricas_carga.json` sigue sin existir en `datos`**; lo que no se pudo medir va marcado «por medir».

### 0. Correcciones a N9.102-1 (comprobadas hoy)

| N9.102-1 decía | Realidad medida el 13-dic |
|---|---|
| El almacén será DuckDB | **Es SQLite** (`almacen.py`, decidido en N9.102-3). Toda propuesta de abajo usa SQLite |
| `candidatos.json` en `datos` pesa 58 MB en un solo fichero | Ya está troceado: **30 trozos `AAAA-MM.jsonl.gz`, 9,6 MB en total** (18.637 candidatos). El hallazgo 10 ya no vale |
| La caché HTTP son 127.357 ficheros | `http.py` ya guarda las páginas en la tabla `cache` de `data/cache/http/almacen.db` (N9.102-P3). Queda el JSON viejo de MusicBrainz en `datos` (26 MB) sin reescribirse |
| `musicbrainz_indice` no existe en `config.yaml` | **Sí existe** (`data/cache/volcado_mb.jsonl.gz`) y hay `volcados.yml`; pero el fichero **no está en `datos` ni en el clon** (solo en la caché de Actions): no se puede decir si alguna carga lo usó. `estado_fuentes.musicbrainz.desde_volcado` no consta en el `estado` publicado (es anterior a esa clave) |
| `volcado_mb.py` tiene dos `__main__` y `import gzip` repetido | Ahora un solo `__main__`, un `import gzip`; **el hallazgo ya no vale**. Sigue sin haber prueba de que construya el índice sobre un volcado real |
| 7 fuentes inactivas | **9 inactivas** (`holler`, `countryuniverse`, `bluegrasstoday`, `sleazeroxx`, `rockandbluesmuse`, `blabbermouth`, `punkrocktheory`, `paste_mejores`, `folkandtumble`) y 72 activas, no 74 |
| «77.563 items» en la lectura | El `estado_fuentes.json` publicado (12-dic, 76 fuentes) suma **48.010 items** (es una lectura con ventana distinta). No se mezclan las dos cifras |
| `busqueda_inversa`/`criticas` forman parte del bloque | Son de otro bloque; aquí solo se nombran cuando tocan a `recoger` |

### 1. Tabla función a función (producción comprobada con `grep` y con los datos)

`recoger.py`

| Función | Qué hace | Quién la llama | Lee / escribe | Veredicto |
|---|---|---|---|---|
| `main()` (l. 166–610, **445 líneas**) | Todo: parámetros, lectura, caché de lecturas, reintento de vacías, estado por fuente, listas anuales, descartes por fuente, agrupar, reglas por grupo, MusicBrainz+Bandcamp, reglas finales, menciones, escritura de 5 ficheros y aviso de caídas | `pipeline.py` (`("recoger","scraper.recoger",[])`) | Lee: `config`, `fuentes.yaml`, `estado_fuentes.json` (2 veces), `candidatos`, `discos`, `listas_anuales`, `taxonomia`, `mapeo`; escribe `candidatos`, `descartados`, `estado_fuentes`, `listas_anuales`, cachés de lecturas, MB y Bandcamp | **Reescribir** troceada (§6). No es probable por partes: la única prueba es `test_recoger_cierre.py` (109 líneas, comprueba con texto del fuente que no hay `return _codigo_parcial`) |
| `_huella`, `guardar_lectura`, `cargar_lectura` | Una lectura por fuente en `data/cache/lecturas/<id>.json` con la huella de (definición, `lectura_desde`, `VERSION_LECTURA`); vale 30 h y solo si `estado == "ok"` | `leer_una` | `cache/lecturas/*` (fuera de git) | **Reescribir** sobre la tabla `cache` (ns `lectura`) y con huella partida en dos: definición de descarga y definición de interpretación (§5) |
| `evaluar_caida` | Compara items con la media de las últimas 4 lecturas **del mismo modo** y avisa si hay < 50 % (mínimo 10) | `main` | `estado_fuentes → fuentes.<id>.historial_items` | **Mantener** (es la mejor idea del módulo; la trasladan las tareas a la tabla `fuente_estado`) |
| `artista_desde_etiquetas`, `robots_de`, `_mayusculas` | Reparan «artista» leído como titular, devuelven lo que dijo robots.txt, detectan MAYÚSCULAS | `main`, `_disco`, `_args_bandcamp` | — | Mantener (puras) |
| `_fecha_mb`, `_fin_periodo` | Fecha de MB (año/mes/día) y último día que cubre | `main` (reglas finales) | — | Mantener |
| `_indice_local` | Carga `volcado_mb.Indice` si existe `enriquecimiento.musicbrainz_indice` | `main` | `data/cache/volcado_mb.jsonl.gz` (no está en `datos`) | Mantener; **medir** si alguna carga lo usó (§2.7) |
| `_args_bandcamp`, `_bc_seguro` | Prepara y lanza la lectura anticipada de Bandcamp (1 hilo) | `enriquecer_mb` | `cache/bandcamp.json` | Mantener |
| `caidas_para_parcial` | ≥ 3 fuentes caídas → aviso, no parada | `main` | `estado_fuentes → aviso_fuentes_caidas` | Mantener |
| `_codigo_parcial` | Devuelve 75 | **nadie** (solo la prueba lo menciona para comprobar que no se usa) | — | **Borrar** (3 líneas) y ajustar `test_recoger_cierre.py` |
| `_fusionar` | Modo incremental: conserva lo previo en ventana y suma `fuentes`/`resenas`/`etiquetas_originales`/`primera_mencion` | `main` | — | Mantener (pura; se prueba contra la tabla `disco`) |
| `fusionar_descartados` | Conserva descartes anteriores en lecturas parciales | `main` | — | Mantener |
| `_leer`, `_escribir`, `_cargar_previos` | Leen/escriben JSON; `_cargar_previos` lee **todos** los candidatos y luego todos los discos para pasar el `id` y `subgeneros` previos | `main` | `candidatos/*`, `discos.json` | **Reescribir**: leer solo por `id` desde el almacén; `_escribir` pasa a ser `guardar_json` de `http.py` (hay dos funciones iguales) |
| `_descartado`, `_mixta`, `_slug`, `_anadir_fuente`, `_disco` | Registro de descarte; fuente mixta; id; añadir fuente/reseña/etiquetas/primera mención; construcción del candidato (30 campos) | `main` | — | Mantener como funciones puras; `_slug` duplica `lectores._slug` (distinto: uno conserva guiones y el otro no; se deja con nombre distinto) |
| `indexar_discos`, `emparejar_mencion` | Índice por primera palabra y emparejado de titulares | `main` | — | Mantener (1,3 millones de `normalizar` → < 1 s, ya medido) |

`lectores.py`

| Función | Qué hace | Se usa | Veredicto |
|---|---|---|---|
| `Item`, `ResultadoFuente` | Contrato entre lectura y agrupado (18 campos y 11) | todas | Mantener, **y ponerles versión**: hoy el contrato vive en `dataclasses.asdict` + `Item(**x)`; un campo nuevo rompe silenciosamente las lecturas guardadas (el `except` devuelve `None` y se relee) |
| `expandir`, `_compilar`, `_rx`, `_grupos`, `MACROS` | Macros `{{X}}` y grupos con nombre (`fecha_2`→`fecha`) | todas | Mantener. `MACROS` es un global que alguien debe llenar antes de leer: no hay prueba que falle si se olvida |
| `_items_de_texto` | Regex sobre texto de página → `Item` | `leer_texto`, `_detalle` | Mantener; **separar** de la descarga (§5) |
| `leer_texto` (77 líneas), `leer_rss` (41), `leer_wp_rest` (80), `leer_shopify` (66), `leer_sonda` (7) | Cada lector mezcla descarga, paginación, parada por fecha, interpretación y estado | `LECTORES` | **Reescribir** en `descargar_paginas` (genérico) + `interpretar` por tipo. 41 fuentes `texto`, 24 `rss`, 9 `wp_rest`, 3 `shopify`, 3 radares y 1 sonda |
| `_urls`, `recortar`, `horas_cache`, `_get`, `_todo_antiguo`, `_anotar_fechas`, `fecha_de_pagina`, `_fechas_por_enlace` | Direcciones, recorte, caché larga de años cerrados, parada por fecha | varios | Mantener |
| `_seguir_detalles`, `_detalle`, `_entrada`, `_comp` | Abrir la ficha de cada item (hasta `max` 100); entrada RSS/REST → `Item` | | Mantener |
| `primera_frase`, `portada_de_rss`, `portada_de_pagina` | Extracto de reseña y carátula | `_anadir_fuente`, otros | `portada_de_pagina`: **no lo llama `recoger`**; comprobar con `grep` y borrar si solo vive en pruebas |
| `deduplicar_variantes`, `clave_variante` | Una ficha por formato en tiendas | `leer_shopify`, `dedup_variantes` | Mantener |
| `leer_fuente` | Despacha por `cfg["lector"]` y fija el estado `vacia`/`sin_novedades`/`aviso`/`bloqueada`/`prohibida`/`error` | `recoger.leer_una` | Mantener; **los radares se importan dentro de la función** y `leer_radar*` vuelven a llamar a `cargar_config()`: dos lecturas del `config.yaml` por radar |

`http.py` (`Navegador`)

| Pieza | Veredicto |
|---|---|
| Ritmo por web (cubo de fichas, `_esperar`), `crawl-delay` (tope 30 s), robots.txt con fusión de grupos RFC 9309, detección de bloqueo (`es_bloqueo`) sin saltarlo, ETag/`If-Modified-Since`, retroceso exponencial con aleatoriedad y tope total 60 s, cortacircuitos por servidor (5; MusicBrainz 30), caídas por redirección a otro dominio | **Mantener tal cual**: es la parte más sólida del proyecto (cumple las reglas del usuario) |
| Caché: `_leer_guardada`, `_guardar_registro`, `_vigente`, `_borrar_registro` | Mantener; ya van a SQLite. Pendiente: `get()` sigue calculando `_ruta_cache(url)` (un `sha1`) en cada llamada aunque el almacén esté activo; el camino «fichero» (interruptor `almacen.activo: false`) se puede quitar cuando el almacén lleve 2 cargas sin fallos |
| `post_json`, `flujo` | Mantener (ListenBrainz y volcados) |
| `contadores` por web: `red`, `cache`, `304`, `404_cache`, `errores` | **Se calculan y no se guardan**: `recoger` escribe solo `nav.peticiones` (19.063, total sin desglose). Es la causa de que no haya medida por servicio. Arreglo en la tarea 1.1 |

`radar.py`

| Función | Aporta (datos 12-dic) | Veredicto |
|---|---|---|
| `leer_radar` (MusicBrainz) | 356 items en la lectura; **6.433 discos publicados lo citan, 936 solo ellos** | Mantener; cuando exista el volcado, sustituir la consulta por rango de fechas |
| `leer_radar_listenbrainz` | 468 items; 374 discos (71 solo ellos); 16 peticiones | Mantener (barato) |
| `leer_radar_deezer` | 348 items para **11.262 peticiones** (94 % de todas las páginas de fuentes, 12.968 en la lectura del 8-dic con 6.000 artistas y 6.000 relacionados); 7.737 discos lo citan, **1.902 solo ellos** (con subgénero) | Mantener pero **acotar** (tarea 1.5): se pide `albums` de cada artista cada vez, aunque no haya lanzado nada |
| `artistas_de_interes` | Se llama en los 3 radares (3 veces): lee `musicbrainz` del almacén y **`discos.json` entero** (42 MB) cada vez | Reescribir: se calcula una vez y se pasa a los radares |
| `etiqueta_de_interes`, `_trozos_mensuales`, `_paginas`, `_consulta` | Mantener |

`util.py`: `normalizar`, `clave`, `similitud` (rapidfuzz), `parse_fecha`, `restar_meses`, `clave_nombre`, `dias_escalonados`, `limpiar`: todas se usan. `sin_acentos` y `CALIFICADORES` se usan dentro. **Mantener**; es la base de todo el emparejado y tiene la regla que más cambia resultados (qué entra en `normalizar`): cualquier cambio exige reabrir todas las claves `artista|título` (ver §5, tarea 1.8). `consolidar.py` (unión de candidatos): `unir_duplicados`, `fusionar`, `canon`, `_solo_cambia_el_numero`, `_mismo_titulo`, `ampliaciones`, `motivo_no_nuevo` se usan en `clasificar`; **la unión corre en otra fase (antes de clasificar), no dentro de `recoger`**: `recoger` ya agrupa por `clave(artista, título)` y `consolidar` repara después lo que el agrupado dejó partido (258 candidatos tienen `unidos`). Mantener, con una nota: dos agrupadores con reglas distintas es la causa de las 258 uniones; no se unifican hasta tener la tabla `disco` (§6, paso 5).

### 2. Qué entra, qué sale y cuánto se pierde (datos reales)

1. **Candidatos: 18.637 → 13.013 discos → 11.622 con subgénero** (los 6.158 descartados salen de `descartados.json`). De los candidatos, **10.626 (57 %) tienen una sola fuente**, 3.090 dos, 2.522 tres, 1.192 cuatro; 11.617 (62 %) tienen MBID.
2. **Origen de la fecha**: 11.519 de MusicBrainz, 4.791 de la fuente, 1.366 de reseña, 961 de Deezer (la última la pone otra fase). Un 7,5 % (1.407) tiene fecha no exacta.
3. **Descartes (6.158)**: «otro género» 1.561, reedición o formato especial 877, recopilatorio de varios artistas 795, EP 336 + 253 «EP según MusicBrainz», tipo excluido 303 + 107 + 73 + 28, sin fecha conocida 135, idioma (fra 98, deu 80, spa 65, jpn 42, ita 28), single 58. **Ninguna de estas reglas se prueba contra una muestra de lo que descarta**: `revision_descartes.csv` existe pero no se comprueba cuántos descartes eran correctos.
4. **Peso de cada fuente en la lectura (48.010 items, 12-dic)**: `yearendlists` 32.895 (**68 %**; son listas de fin de año de todos los años: solo los del año de la ventana crean discos; 565 discos y 554 descartes), `louder` 4.000 (400 páginas, **24 discos**, ninguno único), `wikipedia` 3.590, `loudwire` 2.096, `tlobf` 777; las 5 suman el 89 %. Las 49 fuentes de reseña, prensa y sellos más pequeñas suman en conjunto unos 1.900 items.
5. **Peticiones**: 19.063 en total en esa carga; **11.983 son «páginas» de fuentes, de ellas 11.262 de Deezer**; el resto de fuentes web son **721 páginas**; MusicBrainz 2.903; Bandcamp 525; las demás fases de enriquecimiento (Deezer 5.801, Discogs 1.160, TheAudioDB 1.205…) cuentan aparte en `etiquetas_extra`. Es decir, **lo que hace lenta a `recoger` no son las ~70 webs, sino tres APIs**: Deezer (≥ 47 min solo de intervalo 0,25 s si fuera en serie; va en un hilo), MusicBrainz y Bandcamp (525 × 4 s = 35 min en paralelo).
6. **Menciones (titulares sin artista/título): 5.008, emparejadas 1.245 (25 %), sin pareja 3.763 (75 %)**. Solo sirven para añadir una fuente o reseña a un disco que ya existe; `popmatters` (94 items, todo menciones) y `glide` (87 items; estado `vacia` en otra carga) **aportan 0 discos y 0 reseñas** en los 13.013.
7. **MusicBrainz**: 2.904 consultas, 2.903 reales, 1 de caché (carga parcial del 12-dic). **El 31 % de lo buscado no se encuentra** (7.974 de 25.493 `rg:`), con espera ×2/×4 desde N9.81-H. **No consta ninguna carga con el índice del volcado** (`desde_volcado` no está en el `estado` publicado).
8. **Campos del candidato que nadie fuera de `recoger` lee o que la web no usa**: ninguno de `descripciones`, `etiquetas_musicbrainz_bandcamp`, `enlace_artista_bandcamp`, `tipo_verificado`, `primera_mencion`, `detectado`, `requiere_subgenero`, `en_bandcamp`, `creditos`, `fecha_origen` aparece en `site/*.js`; sí lo leen 3–11 módulos de Python (clasificar, validar, artistas, informe). No hay campos huérfanos de verdad: lo huérfano es que **no hay contrato escrito** de qué campo escribe cada fase (ver §5).

### 3. Qué aporta cada fuente: tabla de las 81 (lectura 12-dic; discos = de los 13.013 publicados; «solo» = el disco no tiene otra fuente)

| Grupo | Fuentes | Items leídos | Discos | Solo ellas | Lectura |
|---|---|---|---|---|---|
| Radares (3) | `radar_deezer`, `radar_musicbrainz`, `radar_listenbrainz` | 1.172 | 8.050 / 6.453 / 374 | 2.108 / 940 / 71 | Dan **el 24 % de los discos únicos**; Deezer es el más caro. Ver 1.5 |
| Reseña (31) | 24 activas con items; `americanahighways` 957 discos (408 solo), `americanauk` 927 (310), `angrymetalguy` 1.107 (90), `getreadytorock` 407 (108), `klof` 440 (127), `bluesblast` 284 (145), `regen` 263 (78) | ≈ 6.800 | ≈ 7.000 | ≈ 1.600 | Aportan **reseñas** (el `solo` es lo secundario). `louder` (400 págs.) 24 discos; `tlobf` 264 discos, 0 solo, 20 págs. |
| Listado (14) | `wikipedia` 2.399 (169 solo), `loudwire` 1.602 (202), `pauseandplay` 846 (55), `scm_radar` 476 (144), `ucr_lanzamientos` 280 (145), `angelicwarlord` 23 (10), `heavyharmonies` 96 (85, **prohibida hoy**) | ≈ 7.500 | ≈ 5.800 | ≈ 850 | Fuentes de descubrimiento |
| Lista anual (20) | `yearendlists` 572 (20), `rmr_*` (5), `scm_*` (3), … | 33.800 | ≈ 1.000 | ≈ 40 | 99 % del volumen se descarta en origen; su valor es `listas_anuales.json` (3,4 MB), no los discos |
| Noticia (9) | `sideline` 380 (55), `whiskeyriff` 45, `psychedelicbaby` 49 (18), `quietus` 45, `scm_noticias` 26 | ≈ 70 | ≈ 550 | ≈ 95 | Pocos discos únicos; `whiskeyriff` **27 páginas con 0 items** (crawl-delay 10 s: ≥ 4,5 min) |
| Sello (6) | `newwest` 9, `ohboy` 6, `frontiers` 4, `roar` 24, `silverlining` 5, `escape` 1 | 215 | ≈ 50 | 2 | **Casi no aportan** (2 discos únicos entre 6 fuentes) |
| Sonda (1) | `bandcamp` | 0 | — | — | Solo comprueba que responde |

**Fuentes que dan cero** (en los 13.013 y en los datos 12-dic): `popmatters` (rss, 94 items-mención, 0 emparejados), `glide` (0), `hh_mejores` (prohibida), `countryuniverse`, `bluegrasstoday`, `sleazeroxx`, `rockandbluesmuse`, `punkrocktheory`, `paste_mejores` (bloqueada por Cloudflare, ya inactiva), `dyingscene` (1 item). **Prohibidas hoy**: `heavyharmonies` y `hh_mejores` (el robots.txt se contradice, regla F1-04: no se lee; se respeta). `heavyharmonies` mantiene 96 discos de lecturas anteriores: **al estar prohibida, esa fuente ya no se renueva y sus discos se quedan con una sola fuente vieja**.
**Solapes**: 57 % de los candidatos tienen una sola fuente y 43 % dos o más; entre los radares y las reseñas el solape es la norma (un disco de Deezer + MusicBrainz + una reseña). **Medir qué fuente es redundante exige** calcular por fuente «discos que se perderían si se quitara» = columna «solo» (arriba): ≥ 20 fuentes tienen 0 o 1 (`tlobf`, `louder`, `stereogum_aotw`, `popmatters`, `glide`, 6 sellos…).

### 4. Brechas frente a los requisitos del bloque

| Requisito | ¿Se cumple? | Por qué |
|---|---|---|
| Recoger todo lo publicado en inglés que encaje (P, criterios 1–10) | **Parcial** | Dependen de 3 radares con tope (`max_artistas` 6.000; `vecinos.max` 3.000) y de ~50 webs; no hay estimación de lo que se pierde (un lanzamiento sin reseña y de un artista sin etiquetas MB no entra) |
| No repetir peticiones | Sí en webs (caché 20 h + ETag); **no en Deezer** (las 6.000 consultas de álbumes se repiten cada carga) ni en el 31 % de «no encontrado» de MB (sube a ×4 en 40 días pero sigue siendo 7.974 claves) |
| Una parada no pierde trabajo (c) | **Parcial** | Las lecturas se guardan al acabar cada fuente (bien); las decisiones (agrupar, reglas, descartes) se rehacen enteras y se escriben **al final**; si la parada ocurre durante MB, no hay candidatos nuevos |
| Cambiar una regla no obliga a descargar (e) | **No** | La huella de la lectura incluye la definición de la fuente y `VERSION_LECTURA`; cambiar un regex de `fuentes.yaml` invalida esa fuente y la relee de la red (la caché HTTP la salvaría solo si las páginas tienen < 20 h) |
| Saber de dónde sale cada dato (d) | Parcial | `fuentes[]` por disco y `fecha_origen` sí; no hay origen para `sello`, `portada`, `pistas`, `tipo` (campo `sello_origen` existe en 5.268 de 18.637) |
| Respetar cada servidor | **Sí** | `Navegador` (robots, ritmo, bloqueo sin saltar, cortacircuitos) con pruebas |
| Ventana de fechas | Sí, pero **tres relojes** | `ventana.meses_atras: 5`, `anios_completos: [2025, 2026]` (hace que la ventana empiece el 1-ene-2025: ≈ 23 meses, no 5), `dias_relectura_incremental: 21`, `margen_dias`; no hay prueba que diga qué rango de fechas cubre cada modo |
| Configurable sin tocar código | Casi | Quedan en el código: `NUMEROS` (cifras en inglés), el umbral 60 días de «mencionado antes de la ventana», `n % 50` y 120 s de guardado, 25 discos para guardar Bandcamp, 4 lecturas de historial |
| Medición (observabilidad) | **No** | `metricas_carga.json` no existe; los contadores de `Navegador` no se guardan |

### 5. Frente a un sistema profesional de ingesta: qué falta

| Pieza | Hoy | Falta |
|---|---|---|
| Contrato de datos | `Item` y `ResultadoFuente` en memoria; el candidato son 30 claves escritas a mano en `_disco`; `data/contratos.yaml` solo dice «lee/escribe tabla» | Esquema versionado del `Item` leído y del candidato; prueba que falla si una fase añade una clave sin declararla |
| Separación bruto / interpretado | Las páginas están en la caché (20 h), la interpretación no se guarda | `descargar` guarda páginas con la política de la fuente; `interpretar` es pura y se puede relanzar sobre lo guardado |
| Idempotencia | `recoger` reescribe todo; correr dos veces da lo mismo salvo `detectado` (fecha de hoy) y lo que cambia la web | Prueba «dos ejecuciones sobre las mismas páginas dan los mismos candidatos» con `detectado` fijado |
| Reanudación | Por fuente (lecturas), no por disco | Estado por fase en el almacén (hecho = filas escritas), decisiones guardadas por lotes |
| Observabilidad | Una línea por fuente en el registro; `estado_fuentes.json` con `historial_items` | Tabla `fuente_estado` + `metricas_carga.json` con segundos, peticiones (red/caché/304) y bytes por servicio y por fuente |
| Calidad de datos | `evaluar_caida` (cae a < 50 %) | Pruebas de dominio sobre la muestra: tasa de descartes razonable (hoy 6.158 de 24.795 = 25 %), % de items sin fecha por fuente, % sin MBID por fuente |
| Control de esquema de la fuente | Huella de la definición | Huella del **HTML** (estructura) para avisar «cambió el formato» antes de que el número de items caiga |
| Pruebas | `test_lectores.py`, `test_http.py`, `test_menciones_rapidas.py`, `test_consolidar.py`, `test_under_radar.py`… sobre fragmentos | Prueba de **equivalencia** del flujo entero sobre una muestra de páginas guardadas (salida byte a byte); sin ella no se puede partir `main()` con seguridad |
| Configuración | `config.yaml` + `fuentes.yaml` (macros; 80 bloques `patrones`) | Validar `fuentes.yaml` con un esquema (campos desconocidos: hoy 50 claves distintas sin lista oficial) |

### 6. Rediseño y orden de migración (pasos pequeños, cada uno con su prueba)

Principio: **no se cambia lo que sale** hasta el paso 5; antes se añade medición y una prueba de equivalencia que lo garantice.

1. **Medir y proteger** (tareas 1.1, 1.2): `metricas_carga.json` por servicio y fuente; prueba de equivalencia con 15 fuentes de muestra (páginas guardadas) y su salida congelada.
2. **Partir `main()`** (1.3) en `leer_fuentes` → `agrupar` → `decidir_grupo` → `enriquecer` → `reglas_finales` → `menciones` → `escribir`, sin cambiar lógica; la prueba del paso 1 pasa idéntica.
3. **Lecturas al almacén y huella partida** (1.4): tabla `cache` ns `lectura` con `huella_descarga` y `huella_interpretacion`; un cambio de regex relee 0 páginas de la red.
4. **Acotar lo caro** (1.5, 1.6, 1.7): Deezer con presupuesto y escalonado; fuentes con aportación 0; inactivas fuera.
5. **Candidatos en la tabla `candidato`** (1.8) leyendo por `id`; `consolidar` y `recoger` comparten un único agrupador; se borra `candidatos_io` cuando N9.102-3 lo permita.
6. **Contrato** (1.9) en `data/contratos.yaml`: claves de `Item` y de candidato con versión.

### 7. Tareas nuevas (ids N9.103-1.x)

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-1.1 | Guardar `data/metricas_carga.json`: por servicio (`musicbrainz`, `deezer`, `bandcamp`, `wikipedia`, webs) y por fuente: peticiones red/caché/304/404/errores (de `Navegador.contadores`), segundos y bytes; por fase de `recoger`: segundos de lectura, agrupado, MB, Bandcamp, menciones | `recoger.py`, `http.py` (sumar bytes y segundos), `pipeline.py` | prueba con red simulada: el fichero tiene las 3 claves y suma las peticiones de `estado_fuentes.peticiones`; `validar` falla si falta tras una completa |
| N9.103-1.2 | Prueba de equivalencia del flujo: 15 fuentes con páginas guardadas en `tests/datos/recoger/`, `detectado` fijado; salida congelada (candidatos y descartes) | `tests/test_recoger_equivalencia.py` | falla si cambia una sola clave de la salida; pasa antes y después de cada paso 2–5 |
| N9.103-1.3 | Partir `main()` en 7 funciones puras sin cambiar lógica; borrar `_codigo_parcial` y ajustar `test_recoger_cierre.py` | `recoger.py`, test | 1.2 en verde; `main()` < 60 líneas |
| N9.103-1.4 | Lecturas guardadas en la tabla `cache` (ns `lectura`) con huella de descarga y de interpretación separadas; versión del contrato de `Item` | `recoger.py`, `lectores.py`, `cache_almacen.py` | prueba: cambiar un regex relee 0 páginas de la red (contador de `Navegador` = 0) y da items distintos; cambiar `urls` sí relee |
| N9.103-1.5 | Deezer acotado: presupuesto por carga (`radar.deezer.max_peticiones`, hoy sin tope en peticiones), «sin lanzamientos recientes» recordado por artista (ns `consulta`, escalonado 7–28 días) y comprobar con una muestra que se retiene ≥ 95 % de los 1.902 discos de solo-Deezer | `radar.py`, `config.yaml` | peticiones Deezer ≤ 4.000 por completa (hoy 11.262–12.968) y ≥ 95 % de discos retenidos sobre una carga de comparación |
| N9.103-1.6 | Aportación por fuente en `estado_fuentes`/`validar`: por fuente, items, discos que aporta, **discos únicos**, reseñas y menciones emparejadas; aviso `fuente_sin_aportacion` tras 3 cargas con 0 y propuesta (no automática) de `activa: false` | `recoger.py`, `validar.py`, `docs/validacion.md` | comprobación nueva en verde; hoy marcaría `popmatters`, `glide`, `dyingscene` y varios de los 6 sellos |
| N9.103-1.7 | Limpiar `fuentes.yaml`: mover las 9 inactivas a `fuentes_candidatas.yaml`; decidir `heavyharmonies`/`hh_mejores` (prohibidas: o inactivas o con robots.txt revisado); `louder` limitada por fecha (400 págs. → las de la ventana; ahora 24 discos por 400 págs.); `whiskeyriff` (27 págs., 0 items) revisada o apagada | `data/fuentes.yaml`, `fuentes_candidatas.yaml` | `tests/test_fuentes_configuracion_f.py` + nueva: ninguna fuente activa con 0 items en las 3 últimas cargas |
| N9.103-1.8 | Candidatos por `id` desde la tabla `candidato`; `_cargar_previos` deja de leer 18.637 candidatos + 13.013 discos; un solo agrupador para `recoger` y `consolidar` | `recoger.py`, `consolidar.py`, `almacen.py` | 1.2 en verde y `unidos` baja de 258 hacia 0 sin perder discos (comparación) |
| N9.103-1.9 | Contrato escrito: claves de `Item` y de candidato con versión y fase que las escribe; prueba que falla si falta o sobra una | `data/contratos.yaml`, `tests/test_contratos.py` | la prueba falla al añadir una clave sin declarar |
| N9.103-1.10 | Reglas de ventana y de descarte parametrizadas y probadas: `NUMEROS`, 60 días, 50/120 s, 25 discos pasan a `config.yaml`; prueba por modo (completa/incremental/fechas) del rango leído; muestra de 100 descartes de `revision_descartes.csv` con veredicto y tasa de acierto en `validar` | `recoger.py`, `config.yaml`, `validar.py` | acierto de descartes ≥ 90 % en la muestra; ningún número mágico en `recoger.py` (prueba por regex) |
| N9.103-1.11 | Comprobar el índice del volcado: ¿existe en la caché de Actions?, ¿cuántos discos resolvió (`desde_volcado`)?; si no se usa, ponerlo en el informe de la próxima carga y decidir | `volcados.yml`, `estado_fuentes` | la carga siguiente publica `desde_volcado` > 0 o la tarea queda `rechazada` con motivo |
| N9.103-1.12 | Radares: `artistas_de_interes` una sola vez por ejecución (hoy 3 veces, con 42 MB de `discos.json` cada una) y un solo `cargar_config()` | `radar.py`, `lectores.py` | prueba con contador de lecturas del fichero: 1 |

### 8. Honestidad sobre lo no medido

- **Tiempo por fuente y por servicio: sin datos** (`metricas_carga.json` no existe). Las cifras de minutos de este bloque salen de N9.81-H (cargas #96/#100/#101) y de multiplicar páginas por el intervalo de `config.yaml`; la 1.1 las sustituye por medidas.
- El `estado_fuentes.json` publicado es de una lectura parcial (12-dic, 76 fuentes, 48.010 items); la columna «discos» de §3 usa los 13.013 publicados (acumulado de varias cargas), así que **no son el mismo periodo** y el cociente items/discos no es un rendimiento.
- No se lanzó ninguna carga ni la suite completa; solo lectura de código y de datos.


## N9.103-3 Auditoría profunda y rediseño: críticas, búsqueda inversa y agregadores (13-dic-2026)

Alcance: `scraper/criticas_wikipedia.py` (420 líneas), `scraper/busqueda_inversa.py` (234), `scraper/resenas.py` (76), la parte de agregadores de `enriquecer.py` (líneas 467-483), `validar.resenas_*`, `web.nota_10` y cómo `site/app.js` usa los campos. Leído línea a línea; medido el 13-dic-2026 sobre la rama `datos` superpuesta (`discos.json` 13.013 discos; `cache/criticas_wikipedia.json`; `estado_fuentes.json`; `validacion.json`) y con consultas de solo lectura a los `robots.txt` públicos. **Corrige N9.102-2 §2/§6** (ver 2.5): allí se dijo que 918 discos tenían agregador y solo se leían 191 reseñas; es falso.

### 1. Función a función

| Módulo · función | Qué hace | Quién la llama | En producción | Lee → escribe | Veredicto |
|---|---|---|---|---|---|
| `resenas.leer_agregador` | Descarga una página de AnyDecentMusic y saca medio, nota (0-10), frase y enlace con selectores de `config.yaml` | `enriquecer.procesar` (una vez por disco con URL de ADM) | Sí; 15 discos | web → lista | **Mantener**; generalizar (otro agregador = otra entrada de config) |
| `resenas.fusionar_resenas` | Añade al disco las reseñas; si el medio ya está, completa frase/nota/fecha/url. Compara medio por `_medio()` (quita «(vía …)» y «the ») | ADM y `criticas` | Sí | disco → disco (muta) | **Reescribir**: la clave de medio falla (2.4); la política «gana el primero» pierde datos |
| `resenas._medio` | Normaliza el nombre del medio | `fusionar_resenas` | Sí | — | **Reescribir** como tabla `medio` con alias |
| `criticas._balanceado/plantilla/_partir/parametros` | Analizador de plantillas wiki (~120 líneas) | `criticas()` | Sí, probado (3 ficheros) | texto → dict | **Mantener** (puro, bien probado) |
| `criticas.limpiar_wiki/nota/cita/referencias_con_nombre/criticas` | De la plantilla «Album ratings» saca medio, nota, cita (url, título, autor, fecha) y notas agregadas MC/ADM/AOTY | `main` | Sí | texto → listas | **Mantener**; `nota()` devuelve texto crudo si no es plantilla (`«1.5/5 4.0/5»`, `«A–»`, `«Positive»`): **mover la normalización a un solo sitio** (2.3) |
| `criticas.articulos_de_lista` + `clave_disco` | De «List of AAAA albums» saca artista+título → artículo | `main` | Sí | texto → dict | **Mantener** (único puente disco→artículo; sin búsquedas a ciegas) |
| `criticas._frase` | Usa el titular de la cita como frase si tiene ≥ 4 palabras nuevas | `main` | Sí | — | Mantener; solo 1.457 de 4.820 reseñas de Wikipedia tienen frase |
| `criticas.es_de_nuestras_familias`, `guardar_referencia` | Escriben `referencia_wikipedia.json` (1.881 discos, 528 «nuestros») para `famosos_presentes` | `main` | Sí | lecturas → json | **Sacar** de esta fase: no es una reseña, es una referencia (va con `referencias.py`) |
| `criticas.textos_de_lote/lotes` | Lectura por lotes de la API de MediaWiki (20 títulos) | `main` | Sí | — | Mantener; es el camino normal |
| `criticas.main` → `leer()` (uno a uno) | Camino antiguo: `?action=raw` con redirecciones | `main` (listas anuales y lo que el lote no trae) | Sí | — | **Borrar** el «uno a uno» para artículos (se queda solo para las listas) |
| `criticas.main` (resto) | Lee TODO `candidatos`, une artículo, refresca caché 14+0..7 días si el disco tiene < 240 días, mete reseñas, **reescribe todos los candidatos** | `pipeline` fase `criticas` | Sí | candidatos+caché → candidatos+caché+referencia | **Reescribir** (3 etapas, escribe solo en `resena`) |
| `busqueda_inversa.coincide` | El titular nombra artista y título enteros; título ≥ 3 letras; fecha ± 120 días | `main` | **No hay prueba de que corra** | — | **Mantener** (probada) |
| `busqueda_inversa.vale/_dias/pendiente/elegir_discos` | Elige discos **sin ninguna reseña**, de los últimos 150 días, con revista de su familia o `todas` | `main` | idem | — | **Mantener** `pendiente`; **reescribir** `elegir_discos` (solo atiende a 0 reseñas: no sube a ≥ 3) |
| `busqueda_inversa.buscar` | `GET /wp-json/wp/v2/posts?search=…&_fields=link,title,date` | hilos | idem | web → lista | **Reescribir**: pedir también `categories`/`excerpt` para distinguir reseña de noticia y obtener frase |
| `busqueda_inversa._poner` | Mete reseña sin nota ni frase, `nombre` = nombre de la fuente | `main` | idem | — | **Reescribir** (usa `resena`) |
| `busqueda_inversa._resumen`, `main` | Estado por revista; reescribe todos los candidatos si hay nuevas | pipeline | **Sin rastro en `datos`** (2.2) | — | **Reescribir** sobre el almacén |
| `enriquecer.procesar` (bloque de agregadores) | Para cada disco busca una URL de ADM en sus reseñas/fuentes y la lee | `enriquecer.main` | Sí | — | **Sacar** a una fase `agregadores` propia: hoy vive dentro de una función que además hace Deezer, Discogs y portadas |
| `validar.resenas_cobertura` | Mide % de discos «con fuente editorial» con reseña, `solo_radar`, media, `≥3` y «agregador integrado» | validación | Sí | — | **Reescribir**: la cifra «agregador integrado» (918) cuenta cualquier reseña con `via`, incluida la de Wikipedia |
| `validar.resenas_discos_conocidos` | ≥ 3 reseñas en el 90 % de discos con nota MC (98,8 %) | validación | Sí | — | Mantener, pero mide solo discos con artículo de Wikipedia: es un autoexamen (2.5) |
| `web.nota_10` y `app.js notaDe` | Convierten texto a 0-10. Python entiende `x/5`, `x/10`, `x/100`, `%`; **JS solo `x/y`** | web, ficha | Sí | — | **Unificar** en el dato (`nota_10` por reseña) |

### 2. Datos reales (13-dic-2026)

**2.1 Cuántas reseñas, de dónde.** 13.013 discos, **11.885 reseñas**: 6.874 directas (28 fuentes), 4.820 de Wikipedia (332 medios distintos), 191 de AnyDecentMusic, **0 de búsqueda inversa**. Con alguna reseña: **5.736 = 44,1 %** (50 % mínimo; R26 pide «reseñas (web + nota)»). Una sola reseña: 3.918 discos (68 % de los reseñados). Con ≥ 3 reseñas: 1.025. Con ≥ 3 reseñas **con nota**: 791.

| Fuente (id) | Reseñas | Con nota | Con frase |
|---|---|---|---|
| wikipedia (332 medios; AllMusic 444, Pitchfork 340, Clash 252, Paste 184, Mojo 165…) | 4.820 | 4.813 | 1.457 |
| angrymetalguy | 1.107 | 411 | 1.107 |
| americanahighways | 957 | 1 | 956 |
| americanauk | 927 | 375 | 927 |
| distortedsound | 702 | 690 | 701 |
| klof / getreadytorock / bluesblast / regen / beatsperminute / twangville | 441 / 407 / 284 / 263 / 251 / 215 | 0 | casi todas |
| anydecentmusic | 210 (191 «vía») | 210 | 210 |
| tlobf, nodepression, bandcampdaily, stereogum_aotw, louder | 264, 97, 91, 32, 24 | 0 | casi ninguna |

**2.2 Búsqueda inversa: no hay evidencia de que haya producido una sola reseña.** 0 reseñas con `via: busqueda_inversa`; no existe `data/cache/busqueda_inversa.json` ni `data/busqueda_inversa.json`; `estado_fuentes.json` no tiene la clave. La fase está en `FASES` y la caché sí figura en `datos_de_la_rama`, así que lo más probable es que **nunca haya corrido en una carga completa**. Cuánto trabajo tendría: con la ventana actual (150 días) hay **1.934 discos sin reseña con alguna revista que les valga = 12.930 pares disco–revista**; a 1.500 consultas por ejecución, **9 ejecuciones** solo para preguntar una vez. Con ventana de 365 días: 4.058 discos, 27.104 pares. Los 17 ids de `busqueda_inversa.fuentes` existen en `fuentes.yaml` y ninguno está apagado. Distribución de esas 17: country 5, `todas` 5, synthdark 2, hardrock 1, punkgarage 1, metal 1, indiepop 1, folk 1; **ninguna de rock ni de blues** (solo les llega por `todas`).

**2.3 Notas: seis escalas y una conversión duplicada.** De 6.573 notas: `x/5` 3.145, `x/10` 3.122, `x/100` 15, escalas raras (`/6`, `/7`, `/4`, `/15`, `/3`) 22, **letras** (A–, B+…) ≥ 77, **porcentajes** (`88%`) ~ 100, palabras («Positive», «Mildly Positive», «NOT GOOD») ~ 30, y casos rotos («1.5/5 4.0/5», «7+/10», «–»). `web.nota_10` convierte 6.319; **254 notas (3,9 %) no entran en ninguna media** (letras, palabras, escalas raras). El JS tiene su propia `notaDe` que **no entiende `%`**: la ficha y el índice pueden dar medias distintas. Solo 2.186 discos (16,8 %) tienen alguna nota; las 6.874 directas aportan 1.566 notas (23 %): la mayoría de revistas no puntúan, y la nota que sí hay viene de Wikipedia.

**2.4 Duplicados y nombres.** 266 medios repetidos dentro de un mismo disco (240 discos) y 276 URLs repetidas, porque la misma crítica entra por la web directa (nombre «Beats Per Minute – reseñas», «Angry Metal Guy – reseñas», «The Line of Best Fit – reseñas (indie)») y por Wikipedia («Beats Per Minute»): `_medio()` no quita «– reseñas» ni «(…)». **3.732 de las 6.874 reseñas directas llevan en el nombre un sufijo de la fuente** que sale tal cual en la ficha. Wikipedia usa `fuente: wikipedia:<medio>`, las directas el id de la fuente: **no existe un identificador de medio común**, así que no se puede decir «reseñado por Pitchfork» de forma fiable (el filtro «Reseñado por» de la web usa el nombre).

**2.5 Corrección a N9.102-2.** «918 discos con agregador integrado» = **908 con reseñas de Wikipedia + 15 de ADM** (la comprobación cuenta cualquier `via`). **Solo 15 discos tienen enlace a una página de ADM y los 15 ya están completos** (191 reseñas, entre 9 y 23 por disco; los 15 con ≥ 3). El lector de ADM funciona; el límite es que la fuente `anydecentmusic` solo entrega **48 elementos en 3 páginas** (lo más reciente). La tarea N9.102-2.10 («leer los 918») no tiene objeto: lo que falta es **otra fuente de descubrimiento**, no otro lector.

**2.6 Wikipedia.** 910 discos con artículo enlazado, 908 con reseñas de la plantilla. Caché: 1.467 artículos, 1.003 con tabla de críticas, **431 de los 1.881 de la referencia sin tabla** (artículo sin «Album ratings»: casi siempre discos recientes o menores). 457 con nota de Metacritic (409 en discos nuestros). 591 entradas de la caché tienen menos de una semana y 876 entre 1 y 2 semanas: el ciclo de 14 días funciona. Límite estructural: **solo discos que están en una lista «List of AAAA albums» con enlace**; el resto (la mayoría de indie/synth/metal pequeños) no tiene artículo. Wikidata (propiedad «review score» P444) no ayuda: **42 álbumes de 2025+ la tienen**.

**2.7 Cobertura por familia (disco con alguna reseña / con ≥ 3 / con nota).**

| Familia | Discos | Con reseña | % | ≥ 3 | Con nota |
|---|---|---|---|---|---|
| country | 2.107 | 1.361 | 65 | 175 | 331 |
| metal | 2.643 | 1.511 | 57 | 198 | 826 |
| folk | 2.190 | 1.215 | 55 | 218 | 358 |
| blues | 1.229 | 668 | 54 | 133 | 128 |
| hardrock | 1.326 | 559 | 42 | 89 | 201 |
| punkgarage | 1.416 | 583 | 41 | 167 | 345 |
| rock | 2.469 | 887 | 36 | 257 | 411 |
| indiepop | 3.011 | 900 | 30 | 316 | 469 |
| synthdark | 1.533 | 338 | 22 | 89 | 118 |

Por edad: disco de menos de 30 días 24 % con reseña (102 de 433; normal, aún no se han escrito), de 30 a 90 días 38 %, de 90 a 240 días 45 %, más de 240 días 47 %: **no mejora con el tiempo** (la búsqueda inversa, que debía llenar ese hueco, no corre). 285 discos «próximamente» (251 con fecha futura) no pueden tener reseña y entran en el total; el 44,1 % real de lo publicado es 45,0 %.

**2.8 Dos cifras para lo mismo.** `resenas_cobertura` dice 67,1 % (solo discos «con fuente editorial», 8.513) y pasa; el requisito del usuario es «el 50 % de los discos». Hoy: 44,1 % (todos), 45,0 % (publicados). Esta comprobación **no puede fallar mientras el 33 % «solo radar» no reseñado quede fuera del denominador**.

**2.9 Contrato con el almacén (`data/contratos.yaml`).** `criticas` declara `escribe: [cache:criticas_wikipedia]`, pero el código también reescribe `candidato` y `referencia_wikipedia.json`: contrato incompleto. `busqueda_inversa` declara `lee/escribe tabla:candidato` (entera) para añadir unas decenas de reseñas. Tres fases (`recoger`, `criticas`, `busqueda_inversa`) reescriben los 17.908 candidatos en orden implícito; `enriquecer` también lo hace para ADM.

### 3. Fuentes de reseña del mundo que no usamos (solo lectura de páginas públicas; no se salta ningún bloqueo)

Comprobado el 13-dic con una sola petición a `robots.txt` por sitio (los que responden con la pantalla «Just a moment…» de Cloudflare se dan por **bloqueados: parar y no insistir**, regla del usuario).

| Fuente | Qué aporta | `robots.txt` / acceso hoy | Viabilidad |
|---|---|---|---|
| Album of the Year | Nota crítica y de usuarios, reseñas enlazadas | `robots.txt` 200 (las fichas no están vetadas; `/search.php` y `/feed/` sí); documentado antes: Cloudflare «Just a moment» | **No** (bloqueo). No reintentar |
| Metacritic | Nota media crítica, nº de reseñas, enlaces | `robots.txt` 200; `*` solo veta `/search`, `/login`, `/user`; **el listado «new» se lee hoy** (`referencias.json`: 151 elementos) | **Probar** 3 fichas (`/music/<titulo>/<artista>/`) con `Navegador`; si hay desafío, parar. Aportaría la nota agregada pública de 400+ discos sin depender de Wikipedia |
| AllMusic | Estrellas y reseña | `robots.txt` 403 con Cloudflare | **No** |
| Rate Your Music | Nota de usuarios | 403 | **No** (además son usuarios) |
| Pitchfork | Reseñas con nota 0-10 | `robots.txt` 200 con sitemaps; hoy solo entra por Wikipedia (340) y como noticia (`pitchfork_proximos`) | **Sí**: sitemap de reseñas; falta un lector de la ficha (nota en JSON incrustado). Gran retorno en indie/rock/synth |
| Sputnikmusic | Reseñas de staff y usuarios, 0-5 | `robots.txt` 200 con «content signals» | Probable; leer sus condiciones antes. Cubre metal, indie, rock |
| Metal Archives | Reseñas de usuarios por disco | `robots.txt` 200 con «content signals» | Dudosa: son reseñas de usuarios, no de medios; solo para metal |
| Consequence | Reseñas con nota (letra) | `robots.txt` 200; vetado el buscador `?s=`, `/search/*` | **Sí** por sitemap/feed; no por búsqueda inversa (`?s=` vetado) |
| NME | Reseñas con estrellas | `robots.txt` 200; **veta `/wp-json/`** y `?s=` | No por inversa; sí por feed/sitemap |
| Clash | Reseñas con nota 0-10 | `robots.txt` 200; **`Crawl-delay: 20`**; veta `?s=` | Sí, a 20 s por petición (hoy 252 reseñas vía Wikipedia) |
| Rolling Stone | Reseñas con estrellas | `robots.txt` 200; veta `?s=`, `/search/` | Sí por sitemap |
| BrooklynVegan | Reseñas y listas | `robots.txt` 200 | Posible |
| The Line of Best Fit | Reseñas | 200; ya es fuente (`tlobf`: 264 reseñas, sin nota) | Mejorar el lector: **sí hay nota** en la ficha |
| Stereogum | Álbum de la semana | `robots.txt` redirige a `stereogum.com` | Ya usada (`stereogum_aotw`, 32) |
| The Guardian, Exclaim!, PopMatters, Spin | Reseñas con estrellas/nota | Guardian y Exclaim! 403; PopMatters 406 (ModSecurity) pese a ser fuente `popmatters` (94 items); Spin redirige | No insistir; PopMatters ya falla a veces |
| Punknews, MetalSucks, Metal Injection | Reseñas de punk y metal | `robots.txt` 200 (MetalSucks y MI con «content signals»); Punknews y MetalSucks **ya descartadas** en `fuentes_candidatas.yaml` | Reabrir solo si el rendimiento (2.9 / T-3.2) lo justifica |
| AnyDecentMusic | Agregador de 50+ medios | Sin `Disallow` visible; ya se usa (15 discos) | Mantener; ver 2.5 |
| Wikidata P444 | Nota estructurada CC0 | API pública | **Descartada**: 42 álbumes de 2025+ |

Lo que **sí** da un salto: no es «más agregadores» (la mayoría están bloqueados), sino **leer directamente cinco o seis medios grandes que ya aparecen en Wikipedia** (Pitchfork, Clash, Consequence, Rolling Stone, Sputnikmusic, NME), que permiten sitemap/feed, y las revistas de **rock, indie y synth**, que son las familias bajas (36 %, 30 %, 22 %).

### 4. Brechas frente a los requisitos

| Requisito | Estado | Brecha |
|---|---|---|
| R26 (reseñas web + nota) y «≥ 50 % de discos con reseña» | 44,1 % de todos; 45,0 % publicados | −5 puntos ≈ **640 discos**; la cifra que pasa (67,1 %) es otra |
| `resenas_discos_conocidos` (≥ 3 reseñas en el 90 % de los que tienen MC) | 98,8 % | Cumple, pero solo cuenta discos de Wikipedia. Un disco famoso **sin** artículo (indie reciente) no se mide |
| C4/C15/C16 (nota media, palabra, barra positivas/mixtas/negativas «desde 3 reseñas con nota») | OK en la web | Solo **791** discos (6 %) tienen ≥ 3 notas: casi toda la sección de crítica agregada queda vacía |
| F5/F7 (orden ponderado, «Imprescindibles») | Bayesiana con prior 2 | Un único prior global (media de todas las notas): no distingue medio ni escala; las 254 notas no convertibles no cuentan |
| J2 (primera frase) | 67,2 % de reseñas con frase | Wikipedia 30 % (1.457/4.820); tlobf, nodepression, bandcampdaily y las de inversa 0 % |
| N0.30 (búsqueda inversa a 500 discos famosos) | `en_curso` desde el 11-dic | 0 reseñas, sin rastro, sin prueba de rendimiento |
| P (no repetir peticiones, reanudar) | `criticas` y `busqueda_inversa` reescriben los candidatos enteros | Un corte pierde reseñas hasta la siguiente ejecución completa |
| Procedencia (d) | `fuente` + `via` por reseña | Sin fecha de lectura ni de última comprobación; sin forma de saber si un enlace murió |
| Reseña «por medio» | 28 ids directos + 332 nombres de Wikipedia | Sin identificador común de medio; 266 duplicados |

### 5. Frente a un agregador profesional (Metacritic, AOTY, OpenCritic)

| Práctica | Ellos | Nosotros hoy |
|---|---|---|
| **Normalización de notas** a una escala común, con tabla por medio | Sí (letras → 0-100, estrellas → 0-100, reseñas sin nota se transforman a mano) | Cuatro escalas convertidas en un sitio (Python), una de ellas **no** en el otro (JS); 3,9 % de notas descartadas |
| **Identidad de medio** (un registro por publicación, con alias) | Sí | Nombre libre; sufijos de fuente; 266 duplicados |
| **Deduplicación** por (disco, medio) con prioridad por completitud | Sí | «gana el primero que llega» (`fusionar_resenas`) |
| **Procedencia**: enlace original, quién lo recogió, cuándo | Sí | `url` y `via`, sin fechas |
| **Frescura**: revisar nota y enlaces periódicamente | Sí (las críticas se añaden semanas) | Wikipedia 14 días solo si el disco tiene < 240; el resto nunca; sin comprobación de enlaces |
| **Ponderación por medio** (los grandes pesan más; Metacritic publica pesos) | Sí, no publicados | No (todas pesan 1); un prior global único |
| **Umbral de publicación** («tbd» hasta N reseñas) | Sí | Barra desde 3 notas; nota media desde 1 reseña con aviso |
| **Separar crítica de usuarios y de listas** | Sí | `resenas` mezcla reseña, lista anual, noticia («tlobf» 264 sin nota ni frase, `bandcampdaily`, `stereogum_aotw`); las inversas son «titulares» no verificados como reseña |
| **Nota categórica** (positivo/mixto/negativo) para los medios sin número | Metacritic cuenta «positive/mixed/negative» | «Positive» (30) y letras quedan fuera |

### 6. Rediseño

**Principio.** La reseña es una **fila propia con su propio rastro**, no un adorno dentro del disco. Cada fase que la produce solo **inserta o actualiza filas** en la tabla `resena` del almacén (SQLite, N9.101/N9.102-3); nadie reescribe discos para añadirlas; y la normalización, la deduplicación y la ponderación se hacen **en una etapa propia** que lee `resena` y escribe el resumen que usa la web.

**6.1 Tablas** (migración `_m2` de `scraper/almacen.py`; la actual `_m1` tiene `disco`, `candidato`, `descartado`, `cache`, `meta` y **no tiene aún `resena`**: hoy es un campo del JSON de cada disco):

| Tabla | Clave | Columnas |
|---|---|---|
| `medio` | `medio_id` | `nombre`, `alias` (JSON), `tipo` (`revista`/`web`/`agregador`/`lista`), `familias`, `peso` (por defecto 1,0), `escala_defecto`, `activo`; se llena desde `data/medios.yaml` |
| `resena` | `disco_clave`, `medio_id`, `url_canonica` | `via` (`feed`/`wikipedia`/`agregador:<id>`/`inversa`), `fuente_id`, `tipo` (`resena`/`lista`/`titular`), `nota_texto`, `nota_10` (REAL, NULL si no convertible), `escala`, `categoria` (`positiva`/`mixta`/`negativa`/NULL), `frase`, `autor`, `fecha_publicacion`, `leida_en`, `comprobada_en`, `estado` (`ok`/`enlace_roto`/`dudosa`) |
| `consulta_inversa` | `disco_clave`, `fuente_id` | `resultado` (`hallada`/`no`/`error`/`sin_buscador`), `fecha`, `intentos` (sustituye la caché JSON y sus 3 relojes) |
| `agregada` | `disco_clave`, `agregador` | `nota_10`, `n`, `url`, `leida_en` (MC/ADM/AOTY de Wikipedia o de lectura directa) |

Reglas del contrato (en `data/contratos.yaml` y `validar`): toda reseña tiene `medio_id` conocido o `medio_id = 'otro:<slug>'` con aviso; `(disco_clave, medio_id)` es **único** (si dos fuentes traen el mismo medio gana la que tiene más campos y la otra se anota en `via_extra`); `nota_10 ∈ [0,10]` o NULL; `tipo = titular` **no cuenta** para el 50 %, solo para «mencionado por».

**6.2 Normalización de notas, un solo sitio.** Una función `nota_10(texto, medio)` en `scraper/` (la de `web.py` se reduce a llamarla; el JS lee `nota_10` del dato): `x/5, x/10, x/100, %, x/6…` por la escala, **letras** (A+ = 9,7 … F = 1,0, tabla en yaml), **palabras** → `categoria` (no `nota_10`), medios con escala propia en `medios.yaml` (p. ej. Sputnik 0-5). Las dobles («1.5/5 4.0/5») se marcan `dudosa`. Meta: **0 notas no convertibles sin motivo** (hoy 254).

**6.3 Ponderación.** Nota agregada = media ponderada por `peso` de `medio` (tabla en `data/medios.yaml`: 1,0 por defecto; 1,2 para medios con ≥ 200 reseñas en la base y escala completa; 0,5 para reseñas de usuario) y, para ordenar, la bayesiana de hoy con **prior por familia** (hoy es global). Se publica nota agregada solo con ≥ 3 notas de medios distintos; con 1-2 se muestra «1 reseña» y la nota de la propia reseña, sin «media».

**6.4 Fases nuevas (en lugar de las tres de hoy).**

1. `resenas_wikipedia` (hoy `criticas`): lee del almacén `disco` ya unido; refresca por edad en la caché del almacén; **inserta** en `resena` y `agregada`. Saca `referencia_wikipedia` a `referencias`.
2. `resenas_directas`: las reseñas que ya salen del feed de cada fuente pasan por `medio` (hoy van en el candidato).
3. `resenas_inversa`: selecciona **por déficit**, no por «cero reseñas»: discos con < 3 reseñas, en orden de fama, hasta `max_consultas`; pide `categories` y `excerpt` y solo acepta `tipo = resena`; guarda `consulta_inversa`; deja una fila en `llamada` por ejecución.
4. `resenas_agregadores`: lee ADM y, si la prueba lo permite, fichas de Metacritic; se activa por disco con enlace; sin Cloudflare: parar y avisar.
5. `resenas_resumen`: normaliza, deduplica, calcula `nota agregada`, `n`, `categoria` y escribe en `disco` solo el resumen; es la única que toca `disco`.

**6.5 Medición en la validación.** Una sola cifra: `discos_con_resena_pct` sobre **publicados** (objetivo ≥ 50 %, hoy 45,0 %), más: por familia (objetivo ≥ 40 % cada una; hoy synthdark 22, indiepop 30, rock 36), `con_3_o_mas_pct`, `notas_convertibles_pct` (≥ 99 %), `medios_duplicados` (0), `enlaces_rotos`. `resenas_cobertura` pasa a desglose.

### 7. Orden de migración (pasos pequeños, cada uno con su prueba)

| Paso | Qué | Prueba |
|---|---|---|
| 1 | **Medir sin cambiar nada**: ejecutar `busqueda_inversa` en la Action con `max_consultas: 60` y dejar su resumen en `datos` | `data/busqueda_inversa.json` aparece con `por_revista` (consultas/aciertos/errores por cada una de las 17) |
| 2 | Unificar normalización de notas (Python + dato `nota_10`; el JS lo lee) | tabla de casos (letras, %, escalas, dobles): 254 notas hoy no convertibles → ≤ 10 con motivo; media de la ficha = media del índice |
| 3 | `data/medios.yaml` + `medio_id` en cada reseña (sin cambiar la web) y quitar sufijos «– reseñas» | 0 medios duplicados en un disco; cada reseña con `medio_id` |
| 4 | `fusionar_resenas` por `(disco, medio)` con prioridad por completitud | prueba: Beats Per Minute directa + Wikipedia → una reseña con nota y frase |
| 5 | Migración `_m2`: tabla `resena`, `consulta_inversa`, `agregada` (doble escritura: sigue el JSON) | los 11.885 en tabla = los de `discos.json`, y a la inversa |
| 6 | `resenas_wikipedia` e `resenas_inversa` escriben en `resena` (no en candidatos); contrato de fase corregido | cortar a la mitad y reabrir: filas ya escritas siguen; dos fases en paralelo sin pisarse |
| 7 | Inversa por déficit y con `categories`/`excerpt` | de una muestra de 100 hallazgos, ≥ 90 % son reseñas (revisión guardada en `data/revision_inversa.csv`) |
| 8 | Lectores directos de grandes medios (Pitchfork, Consequence, Clash a 20 s, Sputnik) tras la prueba de rendimiento sin red | `% de discos sin reseña` baja ≥ 3 puntos por medio añadido, o se descarta |
| 9 | Fase `resenas_resumen` y nueva medida en `validar` (una cifra, por familia) | la comprobación falla hoy con 45,0 % (< 50 %) y pasa tras 8 |

### 8. Tareas nuevas (ids N9.103-3.x; el coordinador las apunta en `data/tareas.yaml`)

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-3.1 | Hacer que la búsqueda inversa corra de verdad y deje rastro: lanzarla en la Action con tope bajo y guardar `data/busqueda_inversa.json` | `semanal.yml` (modo), `data/config.yaml` (`humo`), `busqueda_inversa.py` | existe `busqueda_inversa.json` con las 17 revistas; nuevas ≥ 0 y errores explicados; sin bloqueos |
| N9.103-3.2 | Normalizar notas en un solo sitio (letras, %, escalas, dobles, categorías) y exportar `nota_10` por reseña | `scraper/resenas.py`, `web.py`, `site/app.js`, `data/medios.yaml` | prueba con tabla de casos; notas no convertibles < 1 % (hoy 3,9 %); misma media en ficha e índice |
| N9.103-3.3 | Registro de medios (`data/medios.yaml`) con alias y pesos; quitar sufijos «– reseñas»; `medio_id` en cada reseña | `resenas.py`, `data/medios.yaml`, `validar.py` | 0 duplicados medio-disco (hoy 266); filtro «Reseñado por» usa `medio_id` |
| N9.103-3.4 | Fusión por `(disco, medio)`: gana la reseña más completa y se anotan las demás vías | `resenas.fusionar_resenas` | prueba: BPM directa + Wikipedia = una |
| N9.103-3.5 | Tabla `resena` (+ `consulta_inversa`, `agregada`) en el almacén y doble escritura | `almacen.py` (`_m2`), `contratos.yaml`, `criticas_wikipedia.py`, `busqueda_inversa.py` | 11.885 reseñas iguales en tabla y JSON; dos fases a la vez sin pisarse; contrato de `criticas` declara lo que escribe |
| N9.103-3.6 | Quitar de `criticas` la referencia de Wikipedia y el camino «uno a uno» para artículos | `criticas_wikipedia.py`, `referencias.py` | `famosos_presentes` igual (97,2 %); test del lote en verde |
| N9.103-3.7 | Búsqueda inversa por déficit (< 3 reseñas, por fama) con `categories`/`excerpt` y aceptar solo reseñas | `busqueda_inversa.py`, `config.yaml` | muestra revisada de 100 hallazgos con ≥ 90 % de reseñas (`data/revision_inversa.csv`) |
| N9.103-3.8 | Prueba de rendimiento sin red de fuentes de reseña (por cruce con candidatos): cuántos de los 7.277 sin reseña ganaría cada medio | `scraper/`, `docs/arquitectura.md` | tabla medio → discos ganados; orden de prioridad para 3.9 |
| N9.103-3.9 | Lectores de grandes medios (Pitchfork, Consequence, Clash a 20 s, Sputnik, NME por sitemap) en `fuentes.yaml`, respetando robots.txt | `fuentes.yaml`, `lectores.py` | cada medio añade ≥ 3 puntos de cobertura de su familia, o se descarta; sin bloqueos |
| N9.103-3.10 | Prueba de Metacritic: leer 3 fichas con `Navegador`; si hay desafío, parar y anotar; si no, añadir lector de nota agregada | `resenas.py`, `config.yaml` | 3 fichas leídas o bloqueo anotado en `docs/fuentes-y-generos.md`; nunca saltar |
| N9.103-3.11 | Una sola cifra de cobertura y sus desgloses (publicados, por familia, ≥ 3, notas convertibles, duplicados, enlaces rotos) | `validar.py`, `config.yaml` | falla hoy (45,0 %) y pasa con 3.8–3.10; reemplaza `resenas_cobertura` («67,1 %») |
| N9.103-3.12 | Anular N9.102-2.10 («leer los 918»): lo cierra N9.103-3.10/3.9 | `data/tareas.yaml` | 15 discos con ADM, 0 pendientes (comprobación de `con_agregador` sin contar Wikipedia) |
| N9.103-3.13 | Ponderación por medio y prior por familia; «nota agregada» solo con ≥ 3 notas de medios distintos | `web.py`, `medios.yaml`, `app.js` | prueba: 1 reseña de 10 no supera a 3 de 8,5; 791 discos con nota agregada hoy |
| N9.103-3.14 | Comprobación de frescura: recomprobar enlaces (HEAD, cortés) y refrescar Wikipedia a los discos de hasta 18 meses | `criticas_wikipedia.py`, `resenas.py` | `enlaces_rotos` publicado; las reseñas de Wikipedia de discos entre 240 y 540 días se refrescan una vez |

Límites honestos de esta auditoría: no se pudo abrir ninguna ficha de Metacritic ni de Pitchfork (solo `robots.txt`), así que 3.9 y 3.10 son propuestas, no resultados; el rendimiento por medio (3.8) no está medido; la cifra de falsos positivos de la búsqueda inversa es desconocida porque nunca ha producido nada.


## N9.103-4 Auditoría y rediseño: clasificación, mapeo y géneros (13-dic-2026)

Alcance: `clasificar.py` (485 líneas), `mapear.py` (360), `etiquetas_llm.py` (101), `simular_taxonomia.py` (184), `migrar_taxonomia.py` (289), `data/taxonomia.yaml` (523), `data/clasificacion.yaml` (59), `data/mapeo_etiquetas.csv` (12.978 filas, 2,1 MB) y `data/revision_clasificacion.csv` (162 filas). Leídos línea a línea. Todo se midió el 13-dic-2026 en local, sin red, con los datos de la rama `datos` (`71dde2f6f`: 13.013 discos publicados) y el código de la rama de trabajo. Los guiones de medida (recalcular `clasificar_disco` sobre los 13.013 discos y sobre la muestra) están hechos con el propio código; no se cambió nada del código. **Esta sección corrige y sustituye lo que decía N9.102-2 sobre este bloque** (ver 1).

### 1. Correcciones a N9.102-2 (lo que estaba flojo o mal)

| N9.102-2 decía | Lo medido hoy | Consecuencia |
|---|---|---|
| «El 78,2 % se debe a 3 tipos de fallo: falta, sobra, familia» | De los 31 fallos que da el código actual sobre los discos publicados: **sobra un subgénero 19** (en 11 es lo único que falla), **sobra una familia 12**, **debía quedar fuera 7** (pop de listas generalistas), **desaparecidos 3**, falta un subgénero 2, falta una familia 1. Es un problema de **precisión** (se asigna de más), no de recuerdo (solo 3 de 147 fallan por faltar algo). | Añadir más etiquetas o más reglas de «falta» no ayuda. |
| «La etiqueta de la web de la fuente tiene un 10 % de útiles; su peso 3 es una opinión sin evidencia; bajarla a ~0,25» | El 10 % mide **cobertura** (cuántas etiquetas reconoce el diccionario), no acierto. Cuando se reconoce, coincide con otra fuente el **73,6 %** de las veces (MusicBrainz 47,8 %, Discogs 39 %, Deezer 40 %, TheAudioDB 51 %). No hay base para bajarla en bloque; lo que sí falla son **fuentes concretas** (ver 4.3). | La calibración será **por fuente concreta**, no por origen. |
| «El modelo de fuentes distintas llega al 85 %» (paso 6/7) | Prototipo (ruido-O de fuentes distintas, mismos 147): **118 de 147 = 80,3 %** en el mejor ajuste y **108 de 147 = 73 %** con validación cruzada de 2 mitades; el modelo de puntos actual da 116 (78,9 %). | El 85 % **no sale solo** del cambio de modelo (ver 5). |
| «Borrar `llm.py` es borrar un fichero muerto» | `mapear.py` lo importa (línea 24, `MapeadorLLM`) y tiene un paso entero (paso 1, LLM con clave) que depende de él; `tests/test_llm.py` y `config.yaml → enriquecimiento.llm` también. Y `validar.taxonomia_util` importa `_subgeneros_actuales` y `metricas` de `simular_taxonomia.py`. | Borrar exige antes mover esas dos funciones y quitar el paso 1 de `mapear` (tarea 4.12). |
| «Los 1.391 sin subgénero se reparten en motivos medibles» | El código actual da 1.565 sin subgénero (los 174 de más son los «ajenos» que la regla del 11-dic dejaría sin subgéneros y que la carga publicada todavía conserva): solo_genericas 903 · sin_reconocer 373 · ajenos 175 · sin_etiquetas 114. **Las genéricas no se arreglan con mapeo**: un disco que solo dice «country» no sabe de qué subgénero es. | «Sin subgénero» es una medida de **falta de información**, no de error. Ver 6. |
| Cifras de tamaño (`clasificar.py` 406 líneas, taxonomía 539 líneas, 329 alias) | Hoy 485 líneas, 523 líneas, 383 pares alias/subgénero (382 alias distintos; **1 solo ambiguo**: «southern or blues rock»). | Solo orden de magnitud. |

### 2. Qué hace cada pieza, quién la llama y si corre en producción

Flujo en producción (`pipeline.FASES`): `clasificar` → `mapear` → `clasificar_2` (el mismo módulo otra vez). `etiquetas_llm` solo lo llama el workflow `semanal.yml` (líneas 159 y 187: exportar → Claude con el plan Pro → aplicar).

| Función | Qué hace | Quién la llama | ¿Corre en producción? | Lee / escribe | Veredicto |
|---|---|---|---|---|---|
| `clasificar.cargar_politica` | lee `clasificacion.yaml` | `Taxonomia`, `version_reglas` | Sí | lee yaml | Mantener |
| `Taxonomia.__init__` | construye índices: alias → subgéneros, genéricas, ignorar, ajenos, regex de texto | **14 módulos** (`artistas`, `radar`, `enriquecer`, `recoger`, `informe`, `web`, `validar`…) | Sí | lee yaml | **Reescribir**: separar «vocabulario» (qué significa una etiqueta) de «política» (pesos); hoy cada módulo reconstruye todo |
| `Taxonomia.regla` | falla en voz alta si falta una clave | interno | Sí | — | Mantener |
| `_trocear` | parte «A, B / C» en trozos | `clasificar_disco` | Sí | — | Mantener |
| `cargar_mapeo` / `guardar_mapeo` / `es_generica_mapeada` | lee/escribe el CSV (atómico) | clasificar, mapear, etiquetas_llm, validar | Sí | `mapeo_etiquetas.csv` | Mantener; el formato cambia (4.7) |
| `etiquetas_de` | lista (etiqueta, origen) de un disco: fuente, MusicBrainz/Bandcamp (3 primeras = «top»), extras | `clasificar_disco`, `validar` | Sí | lee el disco | Mantener; devolver también el **id de la fuente web** (hoy se pierde: todas valen 3) |
| `_conocida_entera` | decide si una etiqueta se trocea | `clasificar_disco` | Sí | — | Mantener |
| `_sin_genero_ajeno` | «¿solo hay etiquetas de la fuente o genéricas nuestras?» (para dar la familia por defecto de la fuente) | `main` | Sí | — | Mantener, pero va en la capa «aplicar» |
| `clasificar_disco` | suma puntos por subgénero, regla de ajenos, tope, secundarios ≥ 50 %, frontera, motivo, evidencia | `main`, 4 sitios de `enriquecer`, 5 pruebas | Sí | lee disco, mapeo; escribe contadores | **Reescribir en dos** (reunir evidencias / decidir), función pura sobre una lista de evidencias |
| `_evidencia_final` | recorta a 12 evidencias (`max_por_disco`) | `clasificar_disco` | Sí | — | Mantener; **no recortar** si se va a calibrar (la calibración necesita todas) |
| `familias_de` | familia por subgéneros claros; si no, por la fuente | `main`, `validar` | Sí | — | Mantener (regla decidida por el usuario el 29-nov) |
| `descarta_tipo_deezer` | descarta EP/single de Deezer | `main` | Sí | — | **Mover**: no es clasificación (es tipo de disco), va en `consolidar` |
| `version_reglas` | huella de taxonomía + mapeo + política | `main`, `validar` | Sí | — | Mantener; guardar **qué discos cambian** al cambiar la huella (4.9) |
| `_huella_entradas`, `_sha`, `_bytes`, `_leer_json_o` | si nada cambió, no se repite la pasada | `main` | Sí | lee varios ficheros | Mantener |
| `clasificar.main` + `procesar` (≈ 200 líneas) | une duplicados, aparta no-discos, clasifica, decide familia, descarta con motivo, escribe `discos.json`, `descartados.json`, mapeo y estado | pipeline | Sí | lee candidatos, fuentes, descartados, revisiones; escribe discos, descartados, mapeo, estado | **Reescribir en 3 capas** (consolidar / decidir / aplicar). Hoy mezcla seis responsabilidades en una función con 14 estados |
| `mapear.Wikidata`, `resolver`, `es_genero`, `subgeneros_de`, `_ids`, `_nombres` | pregunta a Wikidata si la etiqueta es un género y sube 3 niveles hasta un alias de la taxonomía | `main` | Sí (1.267 respuestas guardadas) | red (Wikidata) | Mantener |
| `tiene_palabra_de_genero` | regla «sin palabra de género → ninguno» | `main`, `auditar_regla_ninguno` | Sí (8.527 etiquetas = **65,7 % del CSV**) | — | Mantener la regla, **dejar de guardar su resultado** (4.7) |
| `auditar_regla_ninguno` | devuelve a pendiente los «ninguno» de la regla que hoy llevan palabra de género | `main --auditar` (a mano) | **No** (opción manual) | — | Hoy detecta **16 falsos «ninguno»** («cybergrind», «kosmische», «blackened», «new orleans r and b»…). Desaparece si la regla se calcula en caliente |
| `por_palabras` | alias de la taxonomía como palabras dentro de la etiqueta | `main`, `artistas` | Sí (151) | — | Mantener |
| `generica_de`, `tipo_de`, `completar_mapeo` | marcan tipo/familia/confianza (N9.102-2.1/2.2) | clasificar, mapear, etiquetas_llm | Sí desde la próxima carga: **en la rama `datos` el CSV aún no tiene las tres columnas** (12.978 filas con `tipo` vacío); al aplicarlas dan ruido 8.527 · ninguno 3.253 · subgénero 820 · entidad 206 · ajeno 145 · genérica 27 | — | Mantener |
| `reabrir_baja_confianza`, `reabrir_ninguno_wikidata` | rehacen lo dudoso | `main` | Sí | — | Mantener |
| `mapear.main` (paso 1 LLM con clave, paso 2 Wikidata) | orden: regla → palabras → LLM con API de pago → Wikidata | pipeline | Pasos regla/palabras/Wikidata sí; **el paso LLM con clave: nunca** (no hay clave, el usuario lo prohibió) | — | Quitar el paso LLM (4.12) |
| `etiquetas_llm.exportar/aplicar/main` | el flujo de Claude (plan Pro) sobre las pendientes | `semanal.yml` | Sí (3.021 respuestas) | `data/etiquetas_pendientes.json`, `respuestas_llm.json` | Mantener |
| `simular_taxonomia._subgeneros_actuales`, `metricas` | contar subgéneros por familia | `validar.taxonomia_util` | Sí | — | **Mover a `validar`** |
| `simular_taxonomia` (resto: `genericas`, `indice_propuesta`, `asignar`, `informe`, `main`) | simular una taxonomía propuesta | solo pruebas | **No** | lee `taxonomia_propuesta.yaml`; escribe `docs/taxonomia-propuesta.md` (que no existe en `main`) | Dejar como herramienta bajo demanda, fuera de la ruta de producción |
| `migrar_taxonomia.py` (289 líneas) | aplicó la taxonomía de 9 familias | solo `tests/test_taxonomia_propuesta.py` | **No** | — | **Borrar** con su prueba |

### 3. Cómo se decide un disco, con datos reales

**3.1 De dónde vienen las etiquetas.** 101.423 usos de etiqueta en los 13.013 discos; por qué camino se resuelven hoy:

| Camino | Usos | % | Qué significa |
|---|---|---|---|
| Alias de la taxonomía | 29.626 | 29,2 % | Reconocida: da subgénero |
| Genérica de familia («rock», «country»…) | 10.165 | 10,0 % | Da familia, no subgénero |
| Mapeo → subgénero | 4.916 | 4,8 % | Resuelta por Wikidata/LLM/palabras |
| Mapeo → genérica | 611 | 0,6 % | Genérica «escondida» (N9.102-2.1) |
| Mapeo → «ruido» | 11.295 | 11,1 % | Nombres, meses, secciones |
| Mapeo → «ninguno» sin tipo | 19.714 | 19,4 % | Género de fuera (hip hop, jazz…), sin decidir si es ajeno |
| Mapeo → entidad / ajeno | 1.801 / 214 | 1,8 % / 0,2 % | Sellos, lugares, géneros claramente ajenos |
| No está en el mapeo (se trocea o se ignora) | 23.081 | 22,8 % | «Reviews», «News», `ignorar_regex`, artistas y sellos del propio disco |

Solo **un 45 %** de las etiquetas dice algo útil para decidir; el resto es ruido que se aparta bien. El mapeo en sí: 12.978 etiquetas; **12.158 «ninguno» (93,7 %)** y 820 con subgénero; por origen: regla 8.527, LLM 3.021 (494 con subgénero), Wikidata 1.267 (163), palabras 151, taxonomía 12.

**3.2 Cuántas fuentes sostienen cada disco** (fuentes distintas de las que sale algún subgénero que se queda): 0 → 1.565 discos · 1 → 6.299 · 2 → 3.846 · 3 → 1.294 · 4 → 9. **El 48 % de los discos con subgénero depende de una sola fuente**, y 6.992 discos (54 %) tienen etiquetas de un solo origen. Por eso «acuerdo entre fuentes» no se puede exigir a todos: se usaría como **confianza**, no como filtro.

**3.3 Acuerdo entre fuentes (proxy de calidad sin revisión humana).** Entre discos con al menos dos orígenes, fracción de subgéneros que otro origen también apoya: web de la fuente 73,6 % (3.930 casos) · MusicBrainz 47,8 % (6.193) · TheAudioDB 51 % · Wikidata 48 % · Deezer 40 % · Discogs 39 % (164) · descripciones 80 %. Por web concreta: louderthanwar 86 %, sideline 81 %, angrymetalguy 75 %, loudwire 75 %, radar_deezer/musicbrainz 73-74 %, **bluesrockreview 46 %, twangville 53 %, americanahighways 55 %, getreadytorock 58 %, klof 59 %, scm_radar 60 %**. Es la primera medida disponible de qué web de reseñas ensucia (las que sirven la etiqueta de la **página** y no la del disco: Royale Lynn queda «alternative-metal|metalcore» porque Loudwire pone las etiquetas del artículo).

**3.4 Subgéneros que dependen de un alias dudoso** (alias que sostiene la mayoría de los discos del subgénero y que, mirado fila a fila, no significa lo mismo):

| Subgénero | Discos | Alias que lo sostiene | Problema |
|---|---|---|---|
| soul-blues | 519 | «R&B» en **478 discos (92 %)** y solo ese; además «R&B» está en `generos_ajenos` | En 2026 «R&B» es R&B contemporáneo (Ariana Grande, Tori Kelly, Maroon 5). Hay **~41 soul-blues reales**. Es el error de datos más grande del bloque |
| ebm | 411 | «industrial» en 303 (74 %) | «industrial» también es industrial metal y noise rock (Gilla Band) |
| synthwave | 627 | «vaporwave» en 365 (58 %) | vaporwave y synthwave son escenas distintas |
| experimental-rock | 1.211 | «experimental» en 777 (64 %) | «experimental» sirve a la electrónica y al jazz |
| pop-rock | 866 | «rock pop» en 502 (58 %) | arrastra pop de listas (Miley Cyrus) |
| aor | 180 | «soft rock» | Wikipedia lo pone a Wolf Alice, HAIM, Bon Iver |
| glam-sleaze | 71 | «glam rock» | Suede, Sleigh Bells |
| country-pop | 146 | «nashville» | es un lugar (Minute After Midnight, un grupo de hard rock) |
| symphonic-metal | 153 | «gothic metal» | Katatonia es doom |

Quitar solo el alias «R&B»: 87 discos pierden soul-blues y **284 discos más quedarían sin familia y fuera de la web** (R&B de listas generalistas que hoy entran como «blues»); 66 pierden la familia blues. Quitar también «industrial», «glam rock», «soft rock» y «nashville» sube la muestra de 116 a 122 de 147 (83 %); esas cuatro las elegí mirando los fallos, así que **ese 83 % está sobreajustado** y solo vale como cota; la decisión de quitar «R&B» sí se sostiene sola (92 %).

**3.5 Cómo se decide y qué falla en el algoritmo.** `puntos[sub] += peso(origen)` por **cada** etiqueta; entran los que tengan ≥ 50 % del principal (máx. 4). Defectos medidos:
1. Dos etiquetas del mismo origen suman como dos («classic rock» + «rock» de Discogs, 3 + 3). No se pide acuerdo entre orígenes distintos.
2. Una etiqueta de peso 3 de la web de la fuente basta para meter un subgénero (HAIM: «Soft rock» → aor).
3. La regla de ajenos **compara con los puntos que ella misma da**: «R&B» da 3 puntos a soul-blues y 3 a «ajeno»; no llega a 1,5 veces, así que no actúa. Por eso Ariana Grande entra como blues.
4. Una etiqueta que es a la vez alias y ajeno (`r and b`; hay 1) no está prevista.
5. El peso es el mismo (3) para Discogs, que es la fuente con mejor vocabulario, y para cualquier web de reseñas; el desempate (alfabético) puede decidir quién es «principal».
6. La **familia** sale de la fuente si no hay subgéneros claros; eso es lo que mete en «country» discos de jazz de KLOF o en «synthdark» el pop de Madonna.

### 4. Análisis de errores de la muestra, fila a fila

La muestra tiene 162 filas; **147 «medibles»** (las que tienen alguna columna esperada). Estado hoy: la validación publicada dice **115 de 147 = 78,2 %**; sobre los discos de la rama `datos` da 112 (76,2 %); con el código actual (que ya aplica la regla de ajenos del 11-dic) **116 (78,9 %)**. Los 31 fallos del código actual, agrupados por causa (cada uno con su porqué): (un fallo puede tener dos causas, por eso las filas suman más de 31)

| Causa | Casos | Discos | Porqué |
|---|---|---|---|
| **R&B = soul-blues + familia blues** | 6 | Ariana Grande «Petal», Tori Kelly, Maroon 5, Renee Rapp, Justin Bieber, Bon Iver (R&B + soft rock) | Alias «R&B» (3.4). |
| **Alias demasiado amplio de una sola etiqueta de peso 3** | 9 | HAIM y Wolf Alice (soft rock → aor), Suede y Sleigh Bells (glam), Gilla Band (industrial → ebm), Katatonia (gothic metal), Minute After Midnight (nashville → country-pop), Linda Perry (Discogs «Classic Rock»), My Pet Rocket («punk» de la web) | 3.4 y defecto 2 de 3.5 |
| **Etiquetas de página, no de disco** | 3 | Royale Lynn (Loudwire), U.S. Girls («Country» de la web), Season of Melancholy (nombres de grupos como etiquetas) | 3.3 |
| **Pop de listas generalistas que debía quedar fuera** | 7 (3 se solapan con R&B) | Madonna, Miley Cyrus, Alex Warren, Maroon 5, Ariana Grande, Kahil El'Zabar (jazz), Hildur Guðnadóttir (clásica); Stray Kids y Ninajirachi ya no fallan con la regla del 11-dic | Falta una señal de **alcance**; la regla de ajenos solo conoce una lista de etiquetas. Solo 12 de 147 filas de la muestra son «fuera»: **no mide esto**. |
| **Subgénero de más por una segunda fuente débil** | 4 | The Notwist (post-rock, post-hardcore), Van Morrison (indie-folk), Blood Orange, Kiss | MusicBrainz peso 1 pasa el filtro del 50 % con 2 puntos |
| **Desaparecidos** | 3 | Ethan Setiawan, Aether Realm, … | Cambio de título/artista; no son fallo de clasificación (la comprobación debería marcarlos aparte) |
| Falta un subgénero | 2 | Onasander («Experimental» solo; «dark ambient» no está en la taxonomía) y Art d'Ecco (glam vs garage) | Información insuficiente / taxonomía cerrada |

**Lo que dice la muestra de sí misma.** 17 de 54 subgéneros tienen ≥ 5 filas esperadas; **4 no tienen ninguna** (traditional-country 39 discos, outlaw-country 73, post-metal 90, new-wave 136) y otros 33 tienen entre 1 y 4. Los fallos se eligieron mirando casos dudosos, así que la muestra sobrerrepresenta los errores (no es aleatoria) y mezcla «para calibrar» y «para comprobar». Con 147 filas el intervalo del 78 % es de ±7 puntos: no distingue entre 78 % y 85 %.

### 5. Brechas y comparación con un sistema profesional

| Requisito / práctica | Estado | Brecha |
|---|---|---|
| Taxonomía cerrada, nunca crear subgéneros (regla del usuario) | Cumple: 54 subgéneros, 0 sin asignar, 0 con < 10 discos | Faltan **propuestas con recuento**: 24 notas del LLM («neofolk / dark folk» 6, «jam band» 3, «folk punk» 2…), «dark ambient» (20 descartados) y «drone» (26) no tienen sitio y no se cuentan en ningún informe |
| Modelo de evidencias (quién, qué, cuánto se fía) | Guardado desde 2.3 (`evidencia`, `motivo_sin_subgenero`) | Se guarda pero **no se usa**: no hay calibración ni fiabilidad por fuente concreta |
| Calibración | Pesos 3/2/1 a mano | Sin conjunto de calibración separado del de comprobación |
| Evaluación por subgénero | Solo «exactamente bien» global | Sin precisión/recuerdo por subgénero ni por familia; sin intervalo |
| Aprendizaje con revisión humana guardada como dato | `revision_clasificacion.csv` | Solo 147 filas medibles, sesgadas; **no hay revisión de alias** (los 9 de 3.4) ni de las 3.021 respuestas del LLM (el «71,7 %» es acuerdo con otra regla, no con un humano) |
| Versionado de reglas | `version_reglas` por disco | No se guarda cuántos discos cambian al cambiar la huella ni el acierto de cada versión; `estado_fuentes.json` de `datos` no trae el bloque `clasificacion` (no se puede medir si `clasificar_2` sirve) |
| Alcance (qué entra en la web) | Lista de ajenos + «fuente mixta sin subgénero» | 3.532 descartados por «fuente mixta y ningún subgénero»; **2.790 (79 %) no tenían ninguna etiqueta**: se descartan por falta de información y no por no ser nuestros, y nunca se reintentan |
| Separar datos de política | `clasificacion.yaml` (hecho en 2.5) | `taxonomia.yaml` aún lleva `generos_ajenos` y `palabras_de_genero` (contenido musical, está bien); **el CSV guarda 8.527 decisiones que son una regla** y `veces` cambia cada carga (ruido en git) |

Lo que haría un sistema profesional y aquí falta: (1) **tratar la etiqueta como evidencia con fiabilidad medida por fuente concreta**, no por origen; (2) **conjunto de prueba ciego** aleatorio y estratificado; (3) **métricas por clase** y umbral por clase; (4) **cola de revisión humana** de los casos de baja confianza, cuyo resultado queda guardado como dato y se vuelve a medir cada semana; (5) **regresión** al cambiar reglas (lista de discos que cambian, con su efecto en la muestra).

### 6. Los discos sin subgénero (1.391 publicados; 1.565 con el código actual)

| Motivo (código actual) | Discos | Qué hacer |
|---|---|---|
| solo_genericas | 903 | Sin información: solo dicen «country», «blues», «metal»… No es un error. Se resuelve con **más fuentes de etiquetas**, no con mapeo (Discogs 17 % de cobertura; Last.fm/iTunes producen 0) |
| sin_reconocer | 373 | Hay etiquetas que no son nuestras: candidatos a propuesta de subgénero o a «ajeno» |
| ajenos | 175 | La regla del 11-dic los deja sin subgéneros; **la carga publicada aún los tiene con subgénero** (Sugababes, Slayyyter, Ariana Grande): se corrige al volver a clasificar, y 284 más saldrían al quitar «R&B» |
| sin_etiquetas | 114 | Sin dato |

Por familia: country 953, blues 276, metal 127, hardrock 96, synthdark 2 (un disco puede contar en dos). Con reseña: 815 de los 1.391. La definición para `validar` será **una**: «con familia y sin subgénero, por motivo»; el 8 % de umbral deja de tener sentido para `solo_genericas` (es falta de dato). Se propone medir **«sin subgénero evitable» = sin_reconocer + ajenos mal asignados** (hoy ~550, 4,2 %).

### 7. Rediseño (cuatro capas, la taxonomía no se toca)

```
etiquetas (fuente_id, texto) ──► interpretar ──► evidencias ──► decidir ──► aplicar
        data/mapeo (decidido)       alias/mapeo/regla     lista por disco   función pura    familias, descartes
        reglas en caliente          + tipo y confianza    (guardada)        + política yaml  motivo, versión
```

1. **Interpretar** (`scraper/etiquetas.py`, nuevo, pequeño): `etiqueta → {tipo, subgenero, familia, confianza}`. Orden: manual → alias **no ambiguo** → mapeo guardado (solo lo decidido por Wikidata/LLM/manual) → reglas en caliente («sin palabra de género», palabras). El CSV deja de guardar el «ruido de regla» (8.527 filas, 66 %): queda ≈ 4.450 filas, y `veces`/`ejemplo` pasan a `data/etiquetas_vistas.json` (generado). Así desaparece `auditar_regla_ninguno` y los 16 falsos «ninguno».
2. **Alias con calificador.** En `taxonomia.yaml` un alias puede llevar condición (`{alias: "r&b", solo_con: [soul, blues]}`) o marcarse `amplio: true` (cuenta 0,5). Primer caso: «R&B». No se crean subgéneros.
3. **Decidir** (`scraper/decidir.py`): función pura `decidir(evidencias, politica) → {subgeneros, confianza, motivo}`. Primero se conserva el modelo de puntos (producción); el modelo «evidencias» se prueba **con validación cruzada** y solo sustituye si gana **3 puntos** en la prueba ciega (el prototipo de hoy pierde: 73 % frente a 78,9 %).
4. **Fiabilidad por fuente concreta** en `fuentes.yaml` (`etiquetas: {fiabilidad: 0.46}`) calculada con el acuerdo entre fuentes (3.3) y la muestra ciega; aviso si se aleja de la medida más de 0,15. Sustituye al peso 3 global para la web.
5. **Alcance**: señal propia (¿el disco entra en nuestra escena?) con peso de géneros generalistas («pop», «dance-pop», «teen pop», «contemporary r&b»), independiente de los subgéneros; medida con ≥ 40 filas «fuera» en la muestra ciega.
6. **Aplicar** (lo que hoy es `procesar`): familias, descartes con motivo, y una nueva categoría de descarte **`sin_datos`** (reintentable cuando llegan etiquetas) distinta de «no es nuestro».
7. **Versionado**: cada pasada guarda `{version_reglas, acierto en muestra, discos que cambian, familias que cambian}` en `data/historial_clasificacion.json`.

**Orden de migración (cada paso se sube solo y no cambia la web salvo el 1 y el 5):**

| Paso | Qué | Prueba | Efecto esperado |
|---|---|---|---|
| 1 | Quitar el alias «R&B» de soul-blues (3.4) y registrar la decisión | «R&B» sola no da soul-blues; muestra no baja de 116 | −87 soul-blues; −284 discos de la web (R&B de listas) |
| 2 | Muestra ciega de 330 filas + «fuera» ≥ 40 + columna `conjunto` | `validar`: ≥ 6 filas por subgénero | La cifra deja de ser sesgada |
| 3 | Métricas por subgénero y por familia, y los «desaparecidos» aparte | `validacion.json` trae la tabla | Se ve qué subgénero falla |
| 4 | `etiquetas_de` con `fuente_id` y fiabilidad por web | misma salida con fiabilidad = 3 | Base de la calibración |
| 5 | Fiabilidad calibrada de las 6 webs flojas | muestra y acuerdo no empeoran | −3 a −6 «sobra» |
| 6 | Revisión de los 9 alias dudosos (3.4) con 10 discos cada uno → `data/revision_alias.csv` | cada alias con veredicto guardado | decide quitar/calificar |
| 7 | Mapeo: dejar de guardar lo que es regla (−8.527 filas) | mismas decisiones en los 13.013 | CSV de 2,1 MB a ~0,7 MB |
| 8 | Capas `interpretar` / `decidir` / `aplicar` sin cambiar la salida | hash idéntico de `subgeneros`/`familias` | refactor sin riesgo |
| 9 | Señal de alcance y descarte `sin_datos` | muestra «fuera» ≥ 85 % | pop de listas fuera |
| 10 | Modelo «evidencias» con validación cruzada | gana ≥ 3 puntos en la prueba ciega | solo entonces se activa |
| 11 | Borrar `llm.py`, `migrar_taxonomia.py` y sus pruebas (antes: mover `metricas`) | pytest de GitHub | −430 líneas |

### 8. Tareas nuevas propuestas (ids N9.103-4.x; no están en `data/tareas.yaml`)

| Id | Qué | Cambios | Valida |
|---|---|---|---|
| N9.103-4.1 | Quitar el alias «R&B» de `soul-blues` y medir el efecto | `data/taxonomia.yaml`, `tests/test_clasificar.py` | prueba: «R&B» sola no da subgénero; muestra ≥ 116/147; informar discos que salen (~284) |
| N9.103-4.2 | Muestra ciega: 330 filas aleatorias estratificadas (≥ 6 por subgénero, ≥ 40 «fuera»), columna `conjunto` (calibración/prueba) | `data/revision_clasificacion.csv`, `scraper/validar.py` | `validar` falla si un subgénero tiene < 6 filas; el acierto se calcula solo sobre `prueba` |
| N9.103-4.3 | Métricas por subgénero y familia (precisión, recuerdo, intervalo) y «desaparecidos» como categoría aparte | `scraper/validar.py` | `validacion.json` incluye la tabla; los 3 desaparecidos dejan de contar como fallo de clasificación |
| N9.103-4.4 | Informe de acuerdo entre fuentes por web (3.3) y fiabilidad por fuente concreta en `fuentes.yaml`; `etiquetas_de` devuelve `fuente_id` | `scraper/clasificar.py`, `data/fuentes.yaml`, `data/clasificacion.yaml` | misma salida con todo a 3; con la calibración la muestra no empeora; aviso si desvío > 0,15 |
| N9.103-4.5 | Revisión de los 9 alias dudosos: 10 discos al azar por alias y veredicto guardado | `data/revision_alias.csv`, `scraper/validar.py` | comprobación semanal: alias con acierto < 70 % en la revisión → aviso |
| N9.103-4.6 | Alias con calificador o `amplio` en la taxonomía | `scraper/clasificar.py`, `data/taxonomia.yaml` | prueba de caso; ningún subgénero nuevo (`test_taxonomia`) |
| N9.103-4.7 | Mapeo: no guardar las decisiones de regla (8.527 filas) y mover `veces`/`ejemplo` a un fichero generado; calcular la regla en caliente | `scraper/mapear.py`, `scraper/clasificar.py`, `data/mapeo_etiquetas.csv` | mismas decisiones en los 13.013 discos; desaparece `auditar_regla_ninguno` (16 falsos) |
| N9.103-4.8 | `data/propuestas_subgenero.yaml` generado: etiquetas fuera de la taxonomía con recuento (notas del LLM, cadenas de Wikidata, descartados) | `scraper/mapear.py`, `scraper/validar.py` | la lista existe, con recuentos; nunca crea subgéneros |
| N9.103-4.9 | Historial por pasada (`version_reglas`, acierto, discos y familias que cambian); medir si `clasificar_2` cambia algo | `scraper/clasificar.py`, `data/historial_clasificacion.json` | el bloque `clasificacion` aparece en `estado_fuentes.json`; prueba de que se guarda |
| N9.103-4.10 | Descarte `sin_datos` distinto de «no es nuestro» y reintento cuando llegan etiquetas (2.790 casos hoy) | `scraper/clasificar.py`, `scraper/validar.py` | recuento por motivo; reintento probado |
| N9.103-4.11 | Señal de alcance para el pop de listas generalistas | `scraper/clasificar.py`, `data/clasificacion.yaml`, `data/taxonomia.yaml` | de 7 «debía fuera» a ≤ 2 en la muestra ciega sin perder aciertos |
| N9.103-4.12 | Quitar el paso LLM de pago de `mapear.main`; mover `_subgeneros_actuales` y `metricas` a `validar`; borrar `llm.py`, `migrar_taxonomia.py` y sus pruebas (sustituye a N9.102-2.12) | `scraper/mapear.py`, `scraper/validar.py`, `scraper/simular_taxonomia.py`, `tests/` | pytest de GitHub verde |
| N9.103-4.13 | Capas `interpretar` / `decidir` / `aplicar` (refactor, misma salida) | `scraper/etiquetas.py`, `scraper/decidir.py`, `scraper/clasificar.py` | hash idéntico de `subgeneros` y `familias` en los 13.013; `main` < 80 líneas |
| N9.103-4.14 | Modelo «evidencias» con validación cruzada (sustituye a N9.102-2.6) | `scraper/decidir.py`, `data/clasificacion.yaml` | solo se activa si gana ≥ 3 puntos en la prueba ciega |
| N9.103-4.15 | Medir el LLM contra un humano: 200 de las 3.021 respuestas revisadas y guardadas | `data/revision_mapeo.csv`, `data/clasificacion.yaml` | la `confianza` del LLM sale de esa revisión y no de otra regla |

Límites de esta auditoría: el prototipo del modelo de «evidencias» es mínimo (ruido-O con pesos por origen, sin calibrar); no concluye que el modelo sea malo, solo que **no llega al 85 % por sí solo** y que con 147 filas no se puede decidir. Los ajustes de alias sobre la muestra están sobreajustados. No se midió la velocidad de la fase; no se ha ejecutado ninguna carga ni workflow; en `datos` el CSV aún no tiene `tipo`/`confianza` porque la rama no ha pasado por la fase nueva.

## N9.106-B Estado del arte: persistencia, orquestación y calidad de datos (14-dic-2026)

**Alcance y método.** Estudio hecho desde cero con búsqueda y lectura de las páginas oficiales entre el 13 y el 14-dic-2026 (fuentes al final de cada tabla). No repite
N9.102-3 (almacén SQLite, Releases, contratos) ni E.2/D.7 (orquestación y workflows); las contrasta y corrige donde hace falta. **Nota:** no existe una sección «N9.103-7» en
`docs/`; lo más cercano es N9.102-3 (aparece dos veces: «Persistencia en un almacén SQLite» y «Auditoría y rediseño: artistas, salida y persistencia»), que es lo que se leyó.
Cada dato lleva su origen; lo que no pude comprobar está marcado «sin verificar».

### B.1 Límites y hechos verificados hoy (los que condicionan las decisiones)

| Tema | Hecho verificado | Fuente (leída 13/14-dic-2026) |
|---|---|---|
| Trabajo de Actions | 6 h por trabajo; 35 días por ejecución; 20 trabajos a la vez (plan Free); 256 trabajos por matriz | docs.github.com «Actions limits» |
| API con `GITHUB_TOKEN` | **1.000 peticiones/hora por repositorio** (cuentan `gh release upload`, `dispatch`, sondeos) | idem |
| Caché de Actions | 10 GB por repositorio; se borra lo no usado en 7 días; al pasar el límite se expulsa lo más antiguo; **una ejecución solo restaura cachés de su rama o de la rama por defecto**; una caché no se modifica | docs.github.com «Dependency caching» |
| `schedule` | «puede retrasarse en horas de mucha carga»; mínimo 5 min; **solo corre en la rama por defecto**; en repos públicos se desactiva tras 60 días sin actividad | docs.github.com «Events that trigger workflows» |
| Concurrencia | por defecto **una sola ejecución en espera** por grupo (la anterior en espera se cancela); `queue: max` admite hasta 100; no se combina con `cancel-in-progress: true` | docs.github.com «Using concurrency» |
| Reintentos | `gh run rerun --failed`; hasta 30 días y 50 reintentos por ejecución | docs.github.com «Re-run workflows» |
| Artefactos | retención por defecto 90 días | docs.github.com «Download workflow artifacts» |
| Minutos | gratis en repositorios públicos con ejecutores estándar | docs.github.com «Billing and usage» |
| Releases | cada fichero < 2 GiB; sin límite del total ni del ancho de banda; hasta 1.000 ficheros por release | docs.github.com «About releases» |
| Git LFS (cuenta Free) | **10 GiB de almacenamiento y 10 GiB de descarga al mes** | docs.github.com «Storage and bandwidth usage» |
| GitHub Packages / ghcr.io | gratis para paquetes públicos; GitHub avisa con ≥ 1 mes antes de cambiarlo; límite de capa: **no figura** (sin verificar) | docs.github.com «GitHub Packages billing» |
| GitHub Pages | sitio publicado ≤ 1 GB; despliegue ≤ 10 min; 100 GB/mes y 10 despliegues/hora (límites «blandos») | docs.github.com «Pages limits» |
| Pages sirve rangos | Medido con `curl -H 'Range'` sobre la web publicada: responde con `accept-ranges: bytes` y `access-control-allow-origin: *`; `discos.json` ≈ 4,99 MB (por el tamaño en el ETag) | prueba propia, sesión |
| Hugging Face Hub | almacenamiento público gratuito «best-effort»; piden que lo subido sea útil a la comunidad; < 100.000 ficheros por repositorio, < 10.000 por carpeta | huggingface.co/docs/hub/storage-limits |
| SQLite | `STRICT` desde 3.37.0 (nov-2021): tipos obligatorios y `integrity_check` los revisa; `sqlite3_rsync` (sincroniza solo diferencias, instantánea consistente) **exige ssh** | sqlite.org `stricttables`, `rsync` |
| Litestream 0.5.x | réplicas a S3, GCS, Azure, SFTP, WebDAV…; **no a Releases ni a git**; su VFS de lectura es de solo lectura, pide CGO y «no sirve para lecturas de baja latencia y alta concurrencia» | litestream.io/guides/vfs |
| DuckLake 1.0 | 13-abr-2026; catálogo SQL (SQLite, PostgreSQL o DuckDB) + ficheros Parquet; compatibilidad hacia atrás garantizada; las inserciones pequeñas se guardan en el catálogo (umbral 10 filas) | ducklake.select/2026/04/13/ducklake-10 |
| DuckDB-Wasm 2.0.1 | memoria máx. 4 GB; un hilo por defecto (varios, «experimental»); el `httpfs` integrado puede bajarse el fichero entero (incidencia 2153); la vía JavaScript sí usa rangos | duckdb.org/docs/2.0/clients/wasm |
| sql.js-httpvfs | rangos HTTP sobre SQLite; el autor lo declara «para proyectos personales», sin expulsión de caché (más datos leídos = más RAM), sin pruebas del VFS | github.com/phiresky/sql.js-httpvfs |
| Comparativa en navegador | 1 M filas (Parquet zstd 74 MB; SQLite 100 MB gzip): 10 filas al azar con índice **0,002 s en SQLite frente a 0,032 s en DuckDB** en memoria y 7,3 s con DuckDB por HTTPFS; agregaciones: DuckDB 0,16 s frente a 0,64 s SQLite sin índice | github.com/timlrx/browser-data-processing-benchmarks (un solo autor, 2023) |
| Calidad de datos | Great Expectations: GX Cloud vendido a FICO (sin acceso público desde 1-jun-2026) y Fivetran anuncia (13-may-2026) que será custodio de GX Core, «planeado», cierre sin confirmar. Soda Core pasa a licencia Elastic 2.0 (anuncio propio; fecha contradictoria entre fuentes). Pandera 0.36.0, MIT, mantenida por Union.ai. ODCS (contratos YAML) tiene secciones de esquema, calidad y SLA | greatexpectations.io blog; fivetran.com prensa; soda.io blog; pandera.readthedocs.io; bitol-io.github.io |
| Vigilancia de silencio | Healthchecks.io plan gratis: 20 controles, 100 entradas de registro por control (cuenta externa) | healthchecks.io/pricing |

### B.2 Lo ya decidido que se corrige o se precisa

1. **El almacén no tiene esquema, y por tanto los «contratos» no contratan nada.** `almacen.py` crea `disco/candidato/descartado` como `(pos, clave, json TEXT NOT NULL, mes)`
   y `contratos.yaml` solo exige «la tabla no está vacía». N9.102-3 §3.4 prometía columnas obligatorias, `NOT NULL` y `CHECK`; no está hecho. Es el hueco más barato de cerrar:
   medido en una tabla sintética de 31.000 filas (python 3.13, SQLite 3.53.1 local; la primera pasada incluye calentamiento y no es comparable): insertar con `STRICT` 0,16 s, con `STRICT` + 2 `CHECK` (estado en lista, fecha con forma `AAAA-MM-DD`) 0,21 s;
   `PRAGMA integrity_check` 0,06–0,08 s; `VACUUM INTO` (instantánea consistente) 0,14 s sobre 128 MB. **Coste despreciable.** Falta comprobar que el SQLite del ejecutor de Actions es ≥ 3.37 (sin verificar; en el local sí).
2. **Releases como único sitio, con `--clobber`, no deja volver atrás.** Si una carga corrompe el almacén y lo sube, el bueno se pierde. N9.102-3 dice «se conservan los 3 últimos con fecha», pero P1 solo decide «un activo, se sustituye cada ejecución». Hay que escribir la política (B2).
   Con esto la caché de Actions queda correctamente como acelerador: como solo se restaura desde la propia rama o desde la rama por defecto, una carga lanzada desde `claude/…` nunca vería la caché de `datos` (ya observado en D.7.1); la Release no tiene ese defecto.
3. **El cron diario «para reanudar» es la herramienta equivocada.** La documentación oficial solo promete «puede retrasarse»; aquí se midieron 11–17 h (D.7.1). El proyecto ya se auto-relanza (A5), que es lo correcto. Lo que falta no es otro cron sino **saber que algo calló**: ningún mecanismo de GitHub detecta su propio silencio.
4. **Git LFS queda definitivamente descartado** con un cálculo: 10 GiB de descarga al mes ÷ 42 MB del almacén comprimido ≈ 243 descargas al mes; solo `Pruebas` y `publicar-rama` hacen decenas por día. (Dato nuevo: antes se creía 1 GB.)
5. **Hugging Face deja de ser «sin verificar»: no encaja.** Pide que lo subido sea útil a la comunidad y su almacenamiento público es «best-effort»; el estado interno de una carga no lo es. Descartado también como espejo de emergencia.
6. **Litestream no aplica** (vuelve a salir al preguntar por «réplica continua»): no tiene destino GitHub y está pensado para una base abierta todo el día; la nuestra se escribe por lotes y se sube como un fichero. `sqlite3_rsync` tampoco (exige ssh). La instantánea correcta es `VACUUM INTO`/API de copia de SQLite, que ya cubre el requisito de consistencia.
7. **Servir la web:** la decisión de mantener JSON es correcta, pero estaba justificada con «no hay medida». Aquí va la medida que faltaba y el umbral que la haría cambiar (B.3, tabla 2): hoy `discos.json` pesa ≈ 5 MB y el paquete entero 108,6 MB (10 % del límite de 1 GB de Pages).
8. **Validación:** descartar Great Expectations se mantiene y gana otro motivo (custodia en transición, sin cerrar); Soda Core queda fuera por licencia no abierta. Pandera exigiría pandas. La recomendación de E.2.4 (`jsonschema`) se mantiene y se complementa con restricciones dentro del propio almacén (punto 1), que es donde un dato inválido debe rechazarse.

### B.3 Alternativas con criterio medible

**Tabla 1. Dónde vive el estado de la carga** (criterio: sobrevive a un fallo; permite volver atrás; coste 0; tamaño máximo; riesgo)

| Alternativa | Vuelta atrás | Máximo | Riesgo / observación | Decisión |
|---|---|---|---|---|
| Release de GitHub con **una etiqueta por ejecución** (`almacen-AAAA-MM-DD-N`) + etiqueta móvil `almacen-ultimo` | sí (se conservan N) | 2 GiB por fichero | 1.000 ficheros por release; 1.000 peticiones/h de API | **Elegida** (B2) |
| Release de un solo activo con `--clobber` (hoy) | no | 2 GiB | una carga mala destruye el bueno | **Sustituir** |
| ghcr.io (OCI, etiquetas inmutables por resumen) | sí | límite de capa sin verificar | gratis «por ahora»; herramienta extra (`oras`) y otro permiso | Plan B si Releases limita |
| Caché de Actions | no (inmutable, 7 días) | 10 GB | solo rama propia o por defecto | Solo acelerador |
| Rama huérfana `almacen` | sí si no se reescribe | 100 MB por fichero (git) | crece 40 MB por subida | Solo emergencia mensual |
| Git LFS | sí | 10 GiB cuota | ≈ 243 descargas/mes | Descartado |
| Hugging Face Hub | sí | «best-effort» | exige utilidad pública | Descartado |
| Litestream / `sqlite3_rsync` | n/a | n/a | sin destino GitHub / exige ssh | Descartado |
| DuckLake 1.0 (catálogo SQLite + Parquet) | sí (instantáneas) | sin tope práctico | cambia el modelo (ficheros + catálogo) para 13.000 filas | No ahora; **revisar si** filas × 100 |

**Tabla 2. Cómo se sirve a la web estática** (criterio: bytes de la primera carga; latencia de una consulta por id/filtro; mantenimiento)

| Alternativa | Medida o dato | Encaje aquí | Decisión |
|---|---|---|---|
| JSON troceado (hoy: inicio, fichas por mes, 8.240 por artista) | `discos.json` ≈ 4,99 MB; paquete 108,6 MB, 23.684 ficheros | funciona; navegación por id = 1 petición pequeña | **Mantener** |
| SQLite en el navegador con rangos (`sql.js-httpvfs`) | Pages admite rangos y CORS (medido); el autor lo da por no apto para producción; sin expulsión de caché | punto fuerte: consulta por clave (0,002 s en la comparativa) | Solo si se supera el umbral |
| Parquet + DuckDB-Wasm | 4 GB de memoria, un hilo; `httpfs` integrado puede bajar el fichero entero; mejor en agregaciones | la web no agrega: filtra y ordena | Descartar para la web; válido para análisis en local |
| Umbral para reabrir la decisión | `discos.json` comprimido (gzip) de la primera carga **> 10 MB** o filtros que necesiten leer **> 30 %** de los trozos | hoy ≈ 5 MB sin comprimir (menos con gzip) | Vigilarlo con una comprobación (B8) |

**Tabla 3. Orquestación y ejecución** (criterio: reanuda sin pérdida; detecta silencio; coste 0; piezas nuevas)

| Alternativa | Reanuda | Detecta silencio | Piezas nuevas | Decisión |
|---|---|---|---|---|
| Actions + `pipeline.py` + auto-relanzado (hoy) | sí (por fase) | no | ninguna | **Mantener**; añadir B4–B6 |
| Cron diario de reanudar | sí, pero con retrasos de 11–17 h medidos | no | — | Reducir a uno semanal (B6) |
| `queue: max` en el grupo `datos` | evita perder la petición en espera | no | 1 línea | **Adoptar** (ya en D.7.1 tarea 7) |
| Dagster / Prefect (locales) | sí | no, sin servidor | servidor y estado persistente; el ejecutor de Actions es efímero | Descartar (se confirma E.2.1). La noticia de que Prefect compraría Dagster viene de una sola fuente: **sin verificar**, sin efecto en la decisión |
| dbt (Core) | no es su fin | no | adaptador SQLite comunitario (sin verificar); fusión Fivetran–dbt Labs cerrada el 1-jun-2026 (solo titular; la nota completa dio 403) | Descartar; copiar la idea de sus pruebas (`unique`, `not_null`, `accepted_values`, `relationships`) como consultas SQL |
| Make / Task en local | no | no | un fichero | Opcional: da nombre a comandos; no resuelve nada de lo anterior |
| Monitor de silencio externo (Healthchecks.io, 20 controles gratis) | n/a | **sí** | cuenta externa y una URL secreta | Proponer; **decide el usuario** (regla de secretos y de no depender de terceros) |

**Tabla 4. Validación y calidad** (criterio: dónde se rechaza el dato; dependencias; coste medido)

| Alternativa | Dónde actúa | Dependencias / licencia | Medida | Decisión |
|---|---|---|---|---|
| `STRICT` + `CHECK` + `NOT NULL` en el almacén | al escribir | ninguna (SQLite ≥ 3.37) | +0,05 s por 31.000 filas | **Adoptar** (B1) |
| `PRAGMA integrity_check` antes de subir y tras bajar | al mover el fichero | ninguna | 0,06–0,08 s | **Adoptar** (B3) |
| `jsonschema` sobre las salidas JSON | al exportar | ya en `requirements-dev.txt` | 0,35 s por 13.013 filas (E.1) | **Adoptar** (ya E2) |
| Comprobaciones SQL de `validar.py` (invariantes, `relationships`) | al validar | ninguna | por medir (B5) | Mantener y migrar a SQL (M8) |
| Regresión de datos entre ejecuciones (tabla `metrica`) | en la puerta | ninguna | por medir | **Adoptar** (B4) |
| Pandera 0.36.0 (MIT) | tras cargar en pandas | pandas (~15 MB) | 0,12 s (E.1) | Descartar |
| Great Expectations 1.x | informe de expectativas | muchas dependencias; custodia en transición | — | Descartar |
| Soda Core 4 | contratos + comprobaciones | licencia Elastic 2.0 (no abierta) | — | Descartar |
| Vocabulario ODCS para `contratos.yaml` | documental | solo nombres de campos (esquema, calidad, SLA); sin herramienta | — | Copiar el vocabulario (B7) |

### B.4 Brecha frente al estado del arte

| Práctica habitual | Lo que hay hoy | Brecha |
|---|---|---|
| Esquema con tipos y restricciones donde se guarda | JSON en una columna; contrato = «no vacío» | Alta |
| Instantáneas versionadas y recuperables | un activo sustituido | Alta (riesgo de pérdida) |
| Copia consistente (no copiar el fichero con WAL abierto) | prevista `exportar_json` atómico; la subida de la Release aún no existe | Media |
| Regresión de datos entre ejecuciones | `historial_validacion.json` guarda cifras; **no hay regla que falle** si una cifra cae | Media-alta |
| Alerta de silencio (dead-man switch) | `aviso.yml` avisa de fallos, no de ausencia | Media |
| Idempotencia demostrada (repetir una fase = mismo resultado) | prueba de corte y reanudación prevista (N9.102-3 §4), sin prueba de «dos veces seguidas» | Media |
| Presupuesto de límites vigilado | solo se midió a mano (cuota de caché no legible por el proxy) | Media |
| Linaje (de dónde sale cada campo) | `fuentes` por disco ya lo da a nivel de registro | Baja: suficiente |
| Catálogo de datos / herramientas de linaje | ninguno | **Sin brecha real**: para 13.000 filas y un autor no compensa |

### B.5 Recomendación

1. **Mantener**: SQLite de un fichero, Releases, JSON troceado en la web, Actions con auto-relanzado, `jsonschema`, sin orquestador ni herramienta de calidad externa.
2. **Cambiar**: dar esquema real al almacén (STRICT, columnas, CHECK); una etiqueta de Release por ejecución con retención; instantánea con `VACUUM INTO` y `integrity_check` antes de subir; puerta de regresión de datos; cron diario fuera.
3. **Añadir con permiso del usuario**: un monitor de silencio externo gratuito (única pieza con cuenta de terceros).
4. **Dejar escrito cuándo cambiaría la decisión**: web con SQLite/DuckDB si la primera carga supera 10 MB gzip; DuckLake/Parquet si las filas se multiplican por 100; ghcr.io si Releases pone trabas.

### B.6 Tareas derivadas (ids sugeridos; las crea quien tenga `data/tareas.yaml`, esta sección no las escribe)

| Id | Qué cambia | Cómo se valida | Pasos | Depende |
|---|---|---|---|---|
| N9.106-B1 | Migración 3 de `almacen.py`: tablas `STRICT` con columnas (`clave`, `artista`, `titulo`, `fecha`, `estado`, `familia`) + `CHECK` de estado y fecha, `json` solo para el resto; `contratos.yaml` pasa a listar columnas obligatorias | prueba: insertar fila sin `estado` o con fecha mala falla; ida y vuelta de `discos.json` sigue dando el mismo hash; `integrity_check` = ok; `sqlite_version` ≥ 3.37 comprobada en `pruebas.yml` | 2 | N9.102-3 P4 |
| N9.106-B2 | Política de Releases: una etiqueta por ejecución (`almacen-AAAA-MM-DD-N`), etiqueta móvil `almacen-ultimo`, se conservan las 5 últimas + 1 al mes; subida con nombre temporal y renombrado | prueba con `gh` simulado: corte durante la subida deja `almacen-ultimo` intacto; `gh release list` no pasa de la retención; contador de peticiones < 1.000/h | 2 | B3 |
| N9.106-B3 | Instantánea consistente antes de subir (`VACUUM INTO`) y `integrity_check` antes de subir y tras bajar; si falla, no se sube | prueba: escribir desde otro hilo mientras se hace la instantánea → `integrity_check` ok y filas = las del momento de empezar | 1 | — |
| N9.106-B4 | Regresión de datos: tabla `metrica` (filas por estado, fuente y familia, medianas de campos rellenos) y regla de puerta «ninguna cifra baja más de X % frente a la ejecución anterior» con X en `config.yaml` y excepciones anotadas con motivo | prueba con datos sintéticos: caída de 10 % → la puerta falla; caída anotada → pasa; la comprobación aparece en `validacion.md` | 2 | B1 |
| N9.106-B5 | Medir las comprobaciones de `validar.py` contra el almacén (SQL) frente a cargar JSON, para decidir el orden de M8 | cifras en esta sección (sustituyendo «por medir»); mismo `validacion.json` | 1 | B1 |
| N9.106-B6 | Reducir el cron diario de reanudar a uno semanal y registrar cada vez el retraso real (`started_at` − hora programada) en `metrica` | tras 4 semanas, mediana y máximo de retraso en `docs/validacion.md`; ninguna ejecución pendiente queda sin relanzar | 1 | B4 |
| N9.106-B7 | Monitor de silencio: ping al terminar una carga correcta y alerta si pasan > 36 h; **requiere cuenta externa y la decide el usuario**; el secreto va como secreto del repositorio | prueba: sin ping, el monitor avisa (comprobación manual una vez, registrada como dato) | 1 | decisión del usuario |
| N9.106-B8 | Comprobación en `validar`: peso de la primera carga de la web (gzip de `inicio` + `discos.json`) y de los trozos que lee un filtro; umbral 10 MB / 30 % | falla en una prueba con un fichero inflado; hoy ≈ 5 MB sin comprimir | 1 | — |
| N9.106-B9 | Prueba de idempotencia: ejecutar cada fase dos veces seguidas sobre la muestra y comparar el hash de las tablas | 14 fases × 2 = 28 casos en GitHub, no en la sesión | 2 | N9.102-3 M6 |
| N9.106-B10 | Alarmas de límites en `validar`: tamaño del almacén frente a 2 GiB (aviso al 70 %), paquete de Pages frente a 1 GB (aviso al 70 %), peticiones de API por ejecución frente a 1.000/h | prueba con tamaños simulados; hoy 108,6 MB de 1 GB | 1 | — |
| N9.106-B11 | `contratos.yaml` con el vocabulario de ODCS (esquema, calidad, SLA) sin dependencia nueva | `tests/test_almacen.py` comprueba que cada fase tiene contrato con esos campos | 1 | B1 |

Orden sugerido: B3 → B1 → B2 → B4 (protegen los datos), luego B8, B10, B9, B5, B6, B11; B7 solo con permiso.

### B.7 Límites de este estudio

- Las **comparativas de rendimiento en navegador** son de un solo autor, con 1 M filas de otro dominio y navegadores de 2023; no se midió nada con nuestros datos en el navegador. Los números de `STRICT`/`CHECK` y de `VACUUM INTO` son **sintéticos** (31.000 filas de ~4 KB, una pasada de calentamiento descartada), no de la rama `datos`.
- **No se leyó**: el estado real del SQLite del ejecutor de Actions, el uso real de la caché (el proxy rechaza esa consulta), el límite de capa de ghcr.io, ni la nota completa de la fusión Fivetran–dbt Labs (403). La fecha exacta del cambio de licencia de Soda y el cierre de la custodia de Great Expectations por Fivetran aparecen contradictorios o sin confirmar.
- Varias fuentes son páginas de comparación de proveedores (Dagster, Prefect, Kestra, Soda, GX): se usaron solo para licencia y propiedad, no para rendimiento.
- Los retrasos del cron (11–17 h) son los medidos en D.7.1 sobre 4 ejecuciones: muestra pequeña; B6 existe para ampliarla.
- No se ejecutó nada de esto en la carga real: es un estudio, no una migración.


## N9.106-A Estado del arte: recogida, enriquecimiento y reseñas (13/14-dic-2026)

Estudio desde cero con consultas reales el 13-dic-2026 (las URLs van en cada fila; «cons.» = fecha de consulta). **No repite** N9.102-1/2/3, N9.103-1/2/3 ni `docs/estado-del-arte/resenas.md`: las cita y añade lo nuevo. Etiquetas: **[V]** verificado hoy en la fuente oficial o midiendo; **[T]** solo lo dice un tercero (hay que medirlo); **[P]** propuesta mía, sin fuente. Lo que no pude comprobar está dicho. Reglas del usuario respetadas: sin pago, sin saltar bloqueos ni captchas, `robots.txt`, 100 % GitHub Actions.

### 0. Lo más nuevo que cambia decisiones (todo [V], cons. 13-dic-2026)

1. **Spotify ya no es una opción ni «de reserva»**: su changelog de febrero de 2026 dice que `GET /browse/new-releases` y `GET /albums` fueron **eliminados**, que en `/search` el máximo bajó de 50 a 10 y que se quitaron campos de álbum (`label`, `popularity`, `album_group`) ([changelog](https://developer.spotify.com/documentation/web-api/references/changes/february-2026)). Antes (27-nov-2024) ya habían cerrado Recomendaciones, Audio Features y Related Artists a apps nuevas ([blog](https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api)). Conclusión: el diseño «sin Spotify» es el único posible, no una preferencia.
2. **MetaBrainz cierra la mano con las API** por los rastreadores de IA: el 11-dic-2025 exige token en `/metadata/lookup` de ListenBrainz y retira los endpoints de Labs `mbid-mapping*` ([post](https://blog.musicbrainz.org/author/ruaok/)). MusicBrainz mantiene 1 petición/s por IP, `User-Agent` con contacto obligatorio y pide **no consultar a horas fijas ni sondear cambios** ([reglas](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting)). Riesgo para nosotros: que el 1/s pase a exigir clave; lo gratuito y estable son los **volcados**.
3. **Los volcados son frescos y enormes**: `json-dumps/20261212-001002/` (publicado el 12-dic; el anterior, 9-dic, es decir **dos por semana**) trae `release-group.tar.xz` ≈ **1 GB**, `release.tar.xz` ≈ 21 GB, `artist.tar.xz` ≈ 2 GB ([listado](https://data.musicbrainz.org/pub/musicbrainz/data/json-dumps/20261212-001002/)); el `fullexport` más reciente es de 10-dic. Núcleo en CC0; `mbdump-cover-art-archive`, `-derived`, etc. son CC BY-NC-SA ([licencias](https://musicbrainz.org/doc/MusicBrainz_Database/Download)). El `release-group` de 1 GB cabe en un runner de Actions; el de 21 GB de releases, no sin cuidado.
4. **Wikidata medido (SPARQL en vivo, 13/14-dic)**: 3.080 elementos con `P436` (MBID de release-group) y fecha de publicación ≥ 2025; **12.355** con `P436`+`P1712` (Metacritic) en total pero solo **89** son de 2025+; **43.246** con `P1729` (AllMusic), **408** de 2025+; **7.711** con puntuación de reseña `P444`, solo **91** de 2025+. Consecuencia: Wikidata **sirve para identificadores, no para notas ni para novedades** (cierra la hipótesis A2 de `resenas.md`, que decía «medir»: confirmado, se descarta como vía de notas).
5. **CritiqueBrainz** tiene 15.000 reseñas en total y 123.429 usuarios ([sitio](https://critiquebrainz.org/)): no puede cubrir 13.000 discos de 2025-26. Confirma el ✘ de A3.
6. **`robots.txt` de Metacritic y AOTY, leídos hoy, NO prohíben las páginas de álbum** ([Metacritic](https://www.metacritic.com/robots.txt) solo `/search`, `/login`…; [AOTY](https://www.albumoftheyear.org/robots.txt) bloquea `/search`, `/feed/`, `/week/*`, no fichas). Lo que impide usarlas es otra cosa: **condiciones de uso** que prohíben el rastreo (Metacritic, cláusula citada por terceros como 11.13: [T], no pude leer su página de términos) y un desafío anti-bot (mi `WebFetch` a AOTY dio 403; ese cliente no es el del proyecto, así que **no concluye nada** y no se insiste). `resenas.md` y N9.103-3 §3 dicen «bloquea robots»: la causa correcta es **términos/Cloudflare**; la decisión (no usar) se mantiene pero hay que corregir el motivo.
7. **Bandcamp**: `robots.txt` bloquea `/api/` **salvo** `discover_web`, `discover_mobile_web`, `tag_search/2/related_tags` y `currency_data`; sin crawl-delay para `*`; **bloquea por completo a ClaudeBot, GPTBot, CCBot, Google-Extended** y otros ([robots](https://bandcamp.com/robots.txt)). El lector del proyecto usa su propio `User-Agent` (`config.identificacion`), que no debe contener ni imitar esos nombres: añadir comprobación (A12). La lectura de «discover» es legal por robots; los términos de Bandcamp **no los leí** (no verificado).
8. **Discogs**: volcados mensuales CC0 de releases, masters, artists y labels, XML, carpetas 2008–2026 ([data.discogs.com](https://data.discogs.com/)) [V]. La API: 60 peticiones/min con token y 25 sin él, límite en ventana de 60 s [T: solo terceros; `discogs.com/developers` y los términos dieron 403 al leerlos]; términos actualizados el 27-may-2025, con «datos restringidos» distintos de los CC0 [T, vía [Discogs](https://support.discogs.com/hc/en-us/articles/360009334593), no pude abrir el texto]. Recomendación: **volcado, no API**, y no guardar imágenes ni datos restringidos.
9. **Deezer**: la ruta editorial `api.deezer.com/editorial/0/releases` devolvió `data: []` en la prueba de hoy (una sola petición) [V]; el límite de «50 peticiones/5 s» solo lo citan terceros [T]. La documentación oficial no lo dice.
10. **GitHub Actions**: minutos gratis en repos públicos con runners estándar; caché 10 GB por repositorio y **se puede superar, pero se cobra** (0,07 USD/GiB/mes) desde nov-2025 ([aviso](https://github.blog/changelog/2025-11-20-github-actions-cache-size-can-now-exceed-10-gb-per-repository/), [límites](https://docs.github.com/en/actions/reference/limits)); artefactos entre 1 y 90 días. **Regla [P]: nunca activar el exceso de caché** (rompería «no gastar dinero»); el límite de assets de Releases (2 GiB) no lo pude confirmar hoy: N9.102-3 lo da por bueno, hay que medirlo en M0.

### Nivel 1. Descubrimiento y recogida

**Qué se hace hoy** (N9.103-1): 74 fuentes activas (41 texto, 24 RSS, 9 WordPress REST, 3 Shopify) + 3 radares (MusicBrainz, Deezer, ListenBrainz `fresh-releases`, ya implementado en `scraper/radar.py`) + volcado de MusicBrainz a medias (N9.103-2.6); 31 % de `rg:` «no encontrado». **Cómo lo hacen otros**: los agregadores de calendario (Spotify «Release Radar», Apple, Bandcamp Discover) parten de **entregas directas de sellos/distribuidores** que nosotros no tenemos; los proyectos abiertos (MusicBrainz Picard, ListenBrainz «Fresh Releases») parten de **una base abierta + eventos de usuario**. ListenBrainz `GET /1/explore/fresh-releases/` da hasta **90 días**, con `release_mbid`, `release_group_mbid`, tipo primario y fecha, **sin géneros** y sin límite documentado ([docs](https://listenbrainz.readthedocs.io/en/latest/users/api/misc.html)) [V]; el hilo de MetaBrainz sobre «todas las novedades» (2021) recomienda volcado + tablas `release*` o servidor espejo, y avisa de que «añadido» ≠ «publicado» ([hilo](https://community.metabrainz.org/t/easiest-way-to-find-all-new-releases/560530)) [V].

| Vía | Cobertura de novedades | Coste/límite | Estabilidad | Criterio medible | Veredicto |
|---|---|---|---|---|---|
| Volcado MusicBrainz `release-group` (1 GB, 2/semana) | Todo lo dado de alta; **retraso** de alta (no medido) | 0 peticiones; ~1 GB por carga | Alta (CC0) | % de nuestros 13.013 discos con MBID desde volcado; días de retraso entre fecha de salida y fecha de alta | **Base** del universo y del emparejado |
| ListenBrainz `fresh-releases` (90 d) | Lo que MB tiene con fecha (pasado y futuro) | 1 petición por ventana | Media (cambios 2025) | discos nuevos/día que no estaban en MB-volcado | Mantener; es el «calendario futuro» gratis |
| Spotify new-releases | — | — | **Eliminado feb-2026** | — | Descartado |
| Apple/iTunes RSS (generador de marketing) | Top y «recientes» por tienda; el feed antiguo se congeló en 2016 [T] | sin clave | Dudosa: no pude confirmar el estado actual | discos únicos por semana frente al universo | Medir 1 semana (A2); no depender |
| Deezer `editorial/releases` | 0 resultados hoy [V] | límite oficial no hallado | Baja | — | Seguir con búsqueda por artista (radar actual) y recortarla (N9.103-1.5) |
| Bandcamp discover (permitido por robots) | Solo catálogo Bandcamp; sesgo indie | ≤ 1/4 s (regla del usuario) | Media (ruta interna sin contrato) | discos únicos no vistos en otras fuentes | Probar con 3 géneros; sin saltar nada |
| Discogs volcado mensual CC0 | Muy completo en estilos; retraso hasta ~1 mes | 0 peticiones; XML grande (tamaño no verificado) | Alta | % de discos con estilo Discogs (hoy 17 %) | **Prioridad** para etiquetas, no para novedades |
| Feeds de sellos y medios (lo que ya hay) | Lo anunciado/reseñado | ≤ 1 req/s por servidor | Media (cambian) | discos únicos por fuente (N9.103-1.6) | Mantener, con retirada medida |
| Rastreo de buscadores/agregadores prohibidos | — | — | Prohibido | — | Descartado |

**Detección de novedades**: hoy `recoger` relee ventanas y compara con `candidatos`. Lo que hacen los sistemas serios: **huella de contenido + condicional HTTP (ETag/If-Modified-Since)** y «solo lo nuevo desde la última marca» [P, patrón estándar]. MusicBrainz pide además no sondear por cambios: la entrada correcta es el volcado + `fresh-releases`, no repetir búsquedas. **Entidades e identificadores**: orden de prioridad [P]: (1) MBID de release-group ← volcado; (2) enlaces cruzados MB→Wikidata (`P436`) y MB→Discogs/Bandcamp ya contenidos en las relaciones del volcado; (3) texto normalizado con `rapidfuzz` y bloqueo por artista (hoy); (4) solo si el conjunto dorado (N9.103-2.7) queda < 98 %, un modelo probabilístico tipo **Splink** (MIT, Fellegi-Sunter, funciona sobre DuckDB, v5.0.0 en PyPI, sin datos etiquetados: [PyPI](https://pypi.org/project/splink)) [V la existencia, T el rendimiento en nuestro caso]. Hoy el repo usa SQLite (N9.102-3), así que Splink exigiría añadir DuckDB: coste real, no adoptarlo antes de medir.

**Brecha**: (a) el volcado no está en producción: no se sabe cuántos discos resuelve (N9.103-1.11 lo pide); (b) no hay medida de **retraso de alta** (cuántos días tarda un disco en estar en MB), que decide cuándo reintentar «no encontrado»; (c) Bandcamp discover y Discogs-volcado sin probar; (d) sin comprobación de que nuestro `User-Agent` no choca con los bloqueos de `robots`.

**Recomendación**: universo = volcado MB (release-group) + `fresh-releases`; Discogs volcado para estilos; Bandcamp discover como radar indie con tope; fuentes de texto solo para lo que no llegue por ahí; «no encontrado» caduca por **retraso de alta medido**, no por días fijos.

### Nivel 2. Enriquecimiento

**Qué se hace hoy** (N9.103-2): MusicBrainz API + caché de 26 MB, Deezer, Discogs (poco), TheAudioDB, Wikidata, Bandcamp, Cover Art Archive (1.349 portadas, 46 MB en git); Last.fm/iTunes inertes; sin procedencia por campo (3 de ~25). **Cómo lo hacen otros**: MusicBrainz y Wikidata guardan cada afirmación **con su referencia y fecha de consulta** (el modelo «afirmación + referencia» de Wikidata; lo conozco de antes, no lo reverifiqué hoy) y los proyectos de metadatos serios aplican una **jerarquía de fuentes por campo** con la fecha del dato.

| Fuente | Qué aporta | Criterio medible | Límite/licencia (cons. 13-dic) | Veredicto |
|---|---|---|---|---|
| MusicBrainz volcado | MBID, tipo, fecha, artistas, etiquetas, enlaces | % discos resueltos sin llamada | CC0 núcleo [V] | Fuente principal de identidad |
| Wikidata SPARQL/volcado | Identificadores cruzados (`P436`, `P1712`, `P1729`); 3.080 álbumes 2025+ con MBID [V] | enlaces útiles por disco | CC0; consultas con tiempo límite | Para **identificadores**, no notas |
| Discogs volcado | Estilos, sello, país, formato | % de discos con estilo | CC0 volcado [V] | Sustituir API por volcado |
| Cover Art Archive | Portadas 250/500/1200 px por release o release-group, redirige a archive.org (307) [V] | portadas con licencia clara | «sin límite» pero algunos endpoints listan 503 [V, incoherente]; imágenes con derechos de sus dueños | Guardar solo miniaturas necesarias; ya hecho; no hotlink masivo |
| Deezer | Portada, canciones, fecha | portadas aportadas que otras no dan | límite no documentado [T] | Mantener acotado (N9.103-2.11) |
| Wikipedia | Texto/infobox | — | `User-Agent` descriptivo con «bot» y contacto, o 403 ([política](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy)) [V] | Comprobar que nuestro UA cumple (A12) |
| Last.fm, iTunes, TheAudioDB | Etiquetas de usuarios | aportación real = 0 | Last.fm sin cuenta | Quitar (N9.103-2.2) |

**Idempotencia y caché**: lo correcto, y lo que ya describe N9.103-2.3/2.10, es que repetir una pasada dé el mismo resultado y que cada respuesta guarde `fecha`, `etag`, `version_lector`. Lo que **no** está medido es qué parte del tiempo actual se ahorra: ver A5.

**Brecha**: procedencia por campo sin esquema común; sin **reglas de prioridad y de conflicto por campo** (¿gana la fecha de MB o la de la fuente?); sin comprobación de caducidad de datos del volcado (un dato del volcado de hace 6 semanas se trata igual que uno de ayer); sin regla de licencias por fuente (qué se puede republicar en la web: CC0 sí; Discogs «restringidos» y portadas, no sin cuidado).

**Recomendación**: tabla `campo(disco, campo, valor, fuente, version, fecha, confianza)` única (ya prevista en N9.103-2.8) y un `data/campos.yaml` con **orden de fuentes por campo**, licencia y caducidad; el volcado MB+Discogs sustituye a las llamadas; la API solo para lo que falte y con tope.

### Nivel 3. Reseñas y críticas

**Qué se hace hoy** (N9.102-2, N9.103-3): 11.885 reseñas (6.874 webs propias, 4.820 Wikipedia, 191 AnyDecentMusic); 44,1 % de discos con alguna; 68 % de los que tienen, solo una; notas numéricas en 16,8 %. **Cómo lo hacen los agregadores**: Metacritic publica que su nota es un **promedio ponderado**, no revela los pesos y, según su propia respuesta a un estudio, los medios de más peso cuentan hasta ~6 veces más que los de menos [T: fuente secundaria, [Metacritic Help](https://metacritichelp.zendesk.com/hc/en-us/articles/15456539457175-Why-does-the-term-weighted-average-matter), [Game Developer](https://www.gamedeveloper.com/business/full-sail-study-attempts-to-shed-light-on-metacritic-s-weighting-system)]; OpenCritic usa la **media de «Top Critics»** con notas pasadas a 0-100, y sus fuentes discrepan sobre si pondera ([aviso](https://opencritic.com/news/1286/important-updates-to-opencritics-scoring-algorithm)) [T]. Un trabajo académico estima el peso implícito por precisión y ruido de cada crítico ([Swisher](https://s3.amazonaws.com/sswisher_econ/Swisher_InfoAgg_Summary_7-12-2013.pdf)) [T].

| Vía | Cobertura de 2025-26 | Legal/estable | Criterio medible | Veredicto |
|---|---|---|---|---|
| Tabla «Album ratings» de Wikipedia (por Wikidata/MB) | Solo discos con artículo | Sí, con UA correcto | discos con tabla antes/después de resolver por `P436` (3.080 álbumes 2025+ enlazables) | **Mejor vía abierta**; crecer por identificadores |
| Wikidata `P444` | 91 de 3.080 álbumes 2025+ [V] | Sí | — | Descartada como vía de notas |
| CritiqueBrainz | 15.000 reseñas totales [V] | Sí (CC) | — | Descartada para novedades |
| AnyDecentMusic | 191 reseñas extraídas hoy; 918 discos con enlace [medido en N9.102-2] | Sí hasta ahora | reseñas por página leída | Terminar (N9.103-3.12) |
| Metacritic, AOTY, RYM, AllMusic | Alta | **Términos/desafío**, no `robots` [V/T] | — | Seguir sin usar; documentar el motivo real |
| Revistas con JSON-LD `Review`/WordPress REST | Alta en medios que lo traen | Sí (según su robots) | % de las 74 fuentes con JSON-LD (N0.27/C2) | Medir antes de escribir lectores |
| Búsqueda inversa por revista | Para los discos importantes | Cortés, con tope | hallazgos que son reseñas ≥ 90 % (N9.103-3.7) | Mantener por déficit |
| LLM sobre página | Rescate | Sin coste solo en plan | precisión contra muestra humana | Solo rescate, con muestra |

**Normalización y ponderación** (lo que falta tras N9.103-3.2/3.3/3.13): hoy una reseña de 10 puede superar a tres de 8,5. Recomendación [P, estadística estándar]: (1) todas las notas a 0-100 con tabla de casos; (2) **contracción hacia un prior por familia** (media bayesiana: `nota = (n·media + k·prior)/(n+k)`, con `k` ≈ 3, calibrado en datos); (3) **peso por medio medido, no inventado**: correlación «dejar uno fuera» de cada medio con el consenso de los demás en discos con ≥ 4 notas (los 455 con 6+ ya dan base); (4) no mostrar «nota agregada» con < 3 medios distintos (ya N9.103-3.13); (5) mostrar siempre «según N reseñas». **Límite honesto**: con 68 % de discos de una sola reseña, ningún método da una nota fiable; la mejora real es **más reseñas**, no más matemáticas.

**Brecha**: la única vía abierta que escala (Wikipedia) se resuelve por la lista del año, no por identificador; los motivos de rechazo de Metacritic/AOTY están mal escritos en los documentos; no hay medición por medio (ni pesos) ni número de medios con JSON-LD.

### Tareas derivadas (ids sugeridos; las apunta el coordinador, no las he escrito en `tareas.yaml`)

| Id | Qué cambia | Cómo se valida |
|---|---|---|
| N9.106-A1 | **Retraso de alta**: con dos volcados `release-group` consecutivos y `fresh-releases`, medir días entre fecha de salida y alta en MB; fijar `caducidad.no_hallado_dias` por ese dato (`scraper/volcado_mb.py`, informe) | tabla en este documento; la caducidad sale de `config.yaml` y una prueba lo comprueba |
| N9.106-A2 | Probar una semana el feed de novedades de Apple y `discover_web` de Bandcamp (≤ 1/4 s, con `robots`): cuántos discos únicos aportan frente al universo | informe con discos únicos/semana; si < 1 %, se descartan por escrito |
| N9.106-A3 | Volcado de Discogs (CC0) en lugar de la API para estilos, sello y país; sin imágenes ni «datos restringidos» | etiquetas Discogs en > 17 % de discos; prueba de que no se copian campos restringidos |
| N9.106-A4 | Resolver el artículo de Wikipedia por `P436`/enlaces de MB y no solo por la lista del año (3.080 álbumes 2025+ enlazables) | discos con tabla de críticas antes/después; objetivo +X puntos medido, sin cifra prometida |
| N9.106-A5 | Medir el ahorro real de la caché condicional (ETag/If-Modified-Since): peticiones y segundos por servicio antes y después | `metricas_carga.json` (N9.103-1.1); baja el nº de peticiones a red en la segunda pasada |
| N9.106-A6 | `data/campos.yaml`: orden de fuentes por campo, licencia, caducidad y qué se puede publicar; la tabla `campo` guarda la procedencia | prueba: cada campo de `discos.json` tiene fuente y licencia; falla si falta |
| N9.106-A7 | Corregir el motivo del rechazo de Metacritic/AOTY en `resenas.md`, N9.103-3 y `fuentes-y-generos.md` («términos/desafío», no `robots`); mantener «no usar» | prueba de docs: ninguna ficha dice «bloquea robots» sin `robots` que lo diga; `robots_por_fuente` lee el real |
| N9.106-A8 | Pesos por medio medidos («dejar uno fuera») y contracción bayesiana por familia; `k` en `config.yaml` | prueba: 1 reseña de 10 < 3 de 8,5; los pesos se recalculan solos cada semana y avisan si cambian > 0,15 |
| N9.106-A9 | Medir cuántas de las 74 fuentes traen JSON-LD `Review` o REST con reseñas, sin red nueva si hay caché | tabla fuente → sí/no; decide el orden de lectores (N9.103-3.9) |
| N9.106-A10 | Conjunto dorado de emparejado (N9.103-2.7) como **condición** para probar Splink; si precisión ≥ 98 % con reglas, no se adopta | informe con precisión por método; sin DuckDB nuevo si no gana |
| N9.106-A11 | Regla de tope de gasto: prohibir en CI activar exceso de caché de Actions y comprobar que no hay almacenamiento de pago | prueba de workflow + `gh api` de uso de caché ≤ 10 GB en `vigilante` |
| N9.106-A12 | Comprobar que el `User-Agent` del `Navegador` cumple: contacto, sin nombres bloqueados por `robots` (ClaudeBot, GPTBot, CCBot…), «bot» para Wikimedia | `tests/test_http.py`: falla si el UA coincide con un bloqueo conocido o no lleva contacto |
| N9.106-A13 | Probar `fresh-releases` con y sin token y registrar el cambio de reglas de MetaBrainz | `estado_fuentes` marca `listenbrainz: sin_token|con_token`; aviso si pasa a 401 |

### Límites de este estudio

No pude abrir `discogs.com/developers` ni los términos de Discogs (403), ni la página de términos de Metacritic; AOTY dio 403 a mi cliente (no es el del proyecto: no concluye). El límite de Deezer, el estado actual del feed de Apple y el límite de 2 GiB de Releases **no** están verificados. Todas las cifras de Wikidata son de una consulta en vivo (pueden cambiar). No medí el retraso de alta de MusicBrainz, ni el rendimiento de Splink, ni cuántas fuentes traen JSON-LD: son las tareas A1, A10 y A9. Las comparaciones con servicios comerciales (Spotify, Apple, Metacritic) se basan en documentación pública y fuentes secundarias; sus procesos internos no se ven.

## N9.106-A7 Motivo del rechazo de Metacritic, AOTY, AllMusic y RYM (20-dic-2026)

Corrección de redacción hecha **sin ninguna petición nueva**, solo con lo que ya consta por escrito en el repo:

| Web | Qué consta | Dónde | Qué NO consta |
|---|---|---|---|
| Album of the Year | Toda la web (géneros y RSS) devuelve «Just a moment…», la verificación anti-bots de Cloudflare | `docs/fuentes-y-generos.md` (tabla de fuentes) | Su `robots.txt` y sus términos de uso: no están leídos en el repo |
| Metacritic (música) | La lista «All New Music by Release Date» se lee (referencia `referencias`); la ficha de un disco da 403; `docs/fuentes-y-generos.md` anota verificación de Cloudflare | `docs/arquitectura.md` (tabla de comparación), `fuentes-y-generos.md` | `docs/arquitectura.md` dice que `robots.txt` de Metacritic **no se ha verificado** («sin medir»); no hay entrada suya en `data/medios.yaml` |
| AllMusic | 403 con Cloudflare («Just a moment») | `data/medios.yaml` (`lectores_pendientes.allmusic.robots`) | `robots.txt` |
| RYM | Solo «bloquea» por documentación | `docs/arquitectura.md` | Medición propia |

Conclusión: el motivo escrito es **desafío anti-bots de Cloudflare**, no `robots.txt`. «Términos de uso» no tiene evidencia escrita para ninguna de las cuatro: se deja como «por comprobar». La decisión **«no usar»** se mantiene (regla del usuario: ante un captcha o un bloqueo, parar y no saltarlo). No existe `docs/resenas.md`: las fichas de reseñas están en esta sección y en N9.103-3. `tests/test_docs_robots.py` falla si una línea de los documentos dice que AOTY, Metacritic, AllMusic o RYM «bloquean a los robots» sin nombrar Cloudflare o `robots.txt`. `validar.robots_por_fuente` lee el `robots` real registrado en la carga (`estado_fuentes`), no el texto de estos documentos.

## N9.106-A11 Regla de tope de gasto de Actions (20-dic-2026)

**Regla (regla del usuario «no gastar dinero»):** el CI no puede activar nada que cueste. Concretamente: (1) no se sube el límite de caché por encima de los 10 GB gratuitos por repositorio (ni se llama a los puntos de la API de política de caché: `storage-limit`, `retention-limit`, `usage-policy`); (2) no se usan runners de pago (`larger`, `N-core`, `gpu`): solo `ubuntu-*`; (3) no se toca facturación, presupuestos ni «spending limit». La caché que ya se usa (`actions/cache/restore|save`) queda dentro del tope porque `semanal.yml` solo empaqueta `data/cache/http` y `data/cache/lecturas`.

**Comprobación automática (solo lectura de `.github/workflows/`):** `tests/test_tope_gasto.py` falla si un workflow (sin contar comentarios) contiene alguno de esos ajustes. **Pendiente, no hecho aquí:** la mitad «`gh api` de uso de caché ≤ 10 GB en `vigilante`» exige tocar `vigilante.yml`/`scraper/vigilante.py` (fuera de esta zona) y red; queda como paso de la tarea N9.106-A11 hasta que se haga con Pruebas en verde.

## N9.106-A6 Procedencia por campo: `data/campos.yaml` (20-dic-2026)

`data/campos.yaml` lista, para cada campo de un `Item` y de un candidato (las claves de `data/contratos.yaml`), sus **fuentes en orden**, la **licencia**, la **caducidad** (con la clave de `config.yaml` que la fija) y si se **puede publicar**. Se derivó solo de lo que ya consta (contratos, `config.yaml`, `consolidar.fusionar`, la tabla de licencias de `docs/fuentes-y-generos.md`); lo que no consta por escrito está como `por comprobar` (la mayoría de revistas, Bandcamp, Deezer, Wikipedia y Cover Art Archive) y no se ha inventado ninguna licencia. Solo constan CC0 (Wikidata, nombres y datos principales de MusicBrainz, volcado de Discogs) y CC BY-NC-SA 3.0 (etiquetas de MusicBrainz: no comercial, con atribución; por eso `publicar: por comprobar` en ellas). `tests/test_campos.py` falla si falta un campo, una fuente sin licencia declarada o una licencia inventada, y también lee `data/discos.json` cuando existe (rama `datos`). **Pendiente:** la tabla `campo` del almacén que guarda la procedencia por valor exige tocar `scraper/almacen.py`; no se hizo aquí.

## N9.106-B11 Contrato ODCS (comprobado el 20-dic-2026)

El bloque `odcs:` de `data/contratos.yaml` (esquema de `disco`, `candidato` y `descartado`; `quality`: filas > 0 y sin duplicados; `slaProperties`: carga semanal y 36 h de latencia máxima) y su lectura (`almacen.validar_contrato_odcs`, `almacen.verificar_esquema`) ya existían desde el commit del almacén N9.106. Sin dependencia nueva. Se añadió `tests/test_contratos_odcs.py`: comprueba las tres partes ODCS y que lo anterior (`fases`, `claves`, `metricas`, `limites`) se sigue leyendo igual.

## N9.135 Plan de cierre de la carga de datos (21-dic-2026)

Resultado de 15 análisis en paralelo (7 internos de código, docs, tareas y workflows; 8 de estado del arte con búsqueda en internet). Los informes completos, con fichero:línea, fuentes y fechas, están en `docs/pipeline/carga-2026-12-21/` (`01`–`07` internos, `ea-01`–`ea-08` estado del arte). Las cifras marcadas «estimado» no están medidas.

### Por qué la carga no acaba (causas comprobadas)
1. **Los 7 ficheros de `artistas` no se suben a `datos` en una parada por tiempo** (`punto_control.py` sale con `os._exit(75)`; la lista de cachés del punto de control es manual y olvidó 11 ficheros). Cada reanudación repite fama, popularidad (5.204 preguntados), nombres y parecidos.
2. **`ramas.sincronizar` borra `data/candidatos/*` en cada arranque** y `recoger --incremental` sin candidatos pasa en silencio a carga completa (`recoger.py:228`).
3. **La ejecución a medias caduca a los 3 días y no se renueva** (`pipeline.py:57`).
4. **Ritmo real de MusicBrainz en `artistas`: 6,9 s por petición** (1,1 s permitido); la primera carga necesita ≈29.000 peticiones en artistas y ≈61.000 en total.
5. **`enriquecer` no vacía cachés con SIGTERM** y un error en un disco tumba la fase.
6. Tareas «hechas en código» que no lo estaban, tests que escriben en `data/` real y estimaciones sin medir.

### Orden de trabajo (cada bloque se prueba en minutos; nada se da por hecho sin Pruebas verdes y comprobación en la web publicada)
- **Bloque A, persistencia (N9.300–N9.309, N9.326):** que ninguna parada pierda trabajo. Prueba de corte y reanudación de las 14 fases (N9.304) como puerta antes de cualquier carga larga.
- **Bloque B, volcado de MusicBrainz (N9.310–N9.316):** índice de release-group ampliado (construcción medida: 8 min 44 s, 41 MB), mbid de radares, índice de artistas desde `artist.tar.xz` (1,78 GB). Es la única vía legítima para las 29.000 consultas de artistas: dividir `artistas` en varios runners se descarta porque el proyecto haría varias peticiones por segundo con el mismo User-Agent (regla del usuario: ≤1/s, tampoco desde otras máquinas).
- **Bloque C, medir (N9.317–N9.318):** estimador medido, humo con el mismo SHA, campo `prueba:` en las tareas.
- **Bloque D, calidad (N9.319–N9.322):** medida con intervalo, embeddings antes de Wikidata, LLM fuera del camino crítico, reseñas por índice local, términos de uso.
- **Bloque E, escala y extensión (N9.323–N9.328):** fases en `data/fases.yaml`, particiones por año, entidades en `data/entidades.yaml` (sellos), respaldo del almacén en Release, nivel de detalle por antigüedad, web en WebKit.

### Tiempos esperados (estimados, por medir)
Sin el volcado, solo con el bloque A: primera carga ≈5 ejecuciones de `artistas` y después incremental de 35-45 min. Con el volcado: `artistas` ≈1-1,5 h y `recoger` ≈1-3 h con la caché intacta; salidas (`portadas`, `web`, `referencias`, `validar`) ≈70-85 min la primera vez (80 % portadas de Cover Art Archive). El tiempo real se mide en un workflow corto antes de lanzar nada.

### Decisiones del usuario pendientes (no se deciden en su nombre)
1. Vara del 85 % en la muestra ciega: exacta (69,4 %) o principal (89,2 %) + F1 jerárquica (0,88). Intervalos de Wilson: exacta [63,8; 74,5], principal [85,0; 92,3].
2. Denominador de la cobertura de reseñas (hoy 33-35 % sobre todo el catálogo; 45,9 % sobre los 8.008 discos «con señal»).
3. Alias dudosos (nashville, vaporwave, experimental, soft rock) y quién etiqueta la muestra ciega (hoy Claude).
4. Términos de Deezer: `radar_deezer.json` llega a la web y sus términos prohíben una copia local.
5. Uso del LLM del plan Pro en las Actions (no documentado para Actions): el diseño debe funcionar con 0 llamadas.
6. Las 10 actualizaciones de `dependabot` (PR #2–#10 y #27).

### Qué no se adopta (y por qué)
Orquestadores externos (Dagster, Prefect, Airflow, Kestra, Luigi, Hamilton, Snakemake, dlt, DVC, Dagger), frameworks web, virtualización de listas, Git LFS, R2/B2/Litestream, Common Crawl/Wayback para saltar bloqueos, Great Expectations/Soda (licencia propietaria en PyPI), musicbrainz-docker (100-350 GB). Detalle y fuentes en `ea-01` a `ea-08`.

### Importación de las propuestas de los informes (N9.329, 21-dic-2026)
Los 15 informes proponían tareas con ids que se repiten entre ellos (N9.201 es una cosa distinta en cada informe), así que ninguna se importó con su id: cada una recibió un id nuevo **N9.401–N9.465** en `data/tareas.yaml` (65 tareas, todas `pendiente`, con `valida`, `cambios` que existen o `nuevo:`/`datos:`, dependencias ya ordenadas y el informe de origen en `pasos`). Se comparó por contenido, no por id.
- **Importadas (65):** recoger y fuentes N9.401–N9.412 (Deezer en hilos, `wp_rest`, puerta del índice del volcado, `completar`, fuentes vetadas, escala del volcado, Discogs de artistas); enriquecer, críticas y reseñas N9.413–N9.421; clasificar y mapear N9.422–N9.429 (Wikidata acotado, `--simular`, muestra y alias pendientes del usuario, `min_weight`, `llama-bench`, Last.fm); artistas N9.430–N9.433 (incluye guiones Unicode); salidas y web N9.434–N9.445 (`web.mjs` en tres partes, presupuesto del año, escala sintética, color dominante, AVIF, TTFB, bfcache, portadas que faltan); infraestructura y calidad N9.446–N9.465 (acciones por SHA, métricas parciales, atómicas, SHA del código de la carga, la carga terminada bloquea publicar, Hypothesis, golden por lector, mutmut, Issues del vigilante, `pytest-randomly`, limpieza de `tareas.yaml`).
- **Ya cubiertas (123 propuestas por informe):** las de N9.300–N9.328 (persistencia, volcado, artistas por subpasos, robustez de mapear/enriquecer, portadas, estimador, `prueba:`, muestra, reseñas, términos, escala y entidades). No se duplicaron: cada una está enlazada, con su origen, en `pasos` de la tarea que la cubre.
- **Sin importar a propósito:** lo que ya tiene id propio en `tareas.yaml` (N9.81-D-D.1.2 «cero datos», D.3.2 «dejar de versionar lo regenerado», N9.102-P10 doble escritura, N9.105-3 Discogs, N9.108, N9.128 y las «hechas en código» que cierra N9.318/N9.465).

## N9.301 / N9.302 Punto de control completo y ejecución que no caduca (21-dic-2026)

**Causa comprobada** (informes 04-artistas §1 y 06-infra H4/H5): una parada por tiempo (SIGTERM → `os._exit(75)`, que no corre los `finally`) solo subía a `datos` las cinco cachés de `persistencia.punto_control.caches`; la fase `artistas` no registraba nada, así que fama, parecidos, popularidad, fichas y nombres resueltos se repetían en cada reanudación. Además la ejecución a medias caducaba a los 3 días contados desde el primer arranque.

**Cómo funciona ahora**
- Cada fase declara en `data/contratos.yaml` → `escribe` los ficheros que escribe a mano como `fichero:<clave de rutas>` (el almacén los ignora). `pipeline.rutas_punto_control` = esas rutas + la lista manual de `config.yaml` − `fuera_de_git`. Una fase nueva entra sola; `tests/test_punto_control_completo.py` comprueba que toda ruta que usa `artistas.py` está declarada y existe en `rutas`.
- `punto_control.registrar_guardado(ruta, objeto, candado=None)`: la fase dice qué objeto en memoria va a qué fichero; al recibir SIGTERM se guarda una copia atómica (con reintentos si otro hilo cambia el diccionario) **antes** de salir. `punto_control.registrar(f)` sirve para lo que antes hacía un `finally` (p. ej. `componer_salida`). Se llama dentro de la función que carga el fichero, justo tras leerlo.
- `artistas` registra sus 8 ficheros y guarda además cada `parecidos.guardar_cada` consultas y cada `popularidad.guardar_cada_lotes` lotes, para que la subida periódica (30 min) tenga algo que subir.
- `caducidad_ejecucion_dias: 7` y cada reanudación apunta `renovada` en el estado: el plazo cuenta desde la última pasada.

**Pendiente para otras fases** (no tocado aquí): `enriquecer` (y `mapear`, `busqueda_inversa`, `criticas`, `portadas`) deben llamar a `registrar_guardado(ruta, cache)` tras cargar cada caché y añadir `fichero:<clave>` a su `escribe` en `contratos.yaml`. Ojo con el tamaño: `cache_artistas` ronda 16 MB por commit de punto de control; si crece, pasarla a `.zst` o al almacén antes de los 85 MB.

## N9.325 Entidades nuevas sin tocar el núcleo: plantilla «añadir una entidad» (21-dic-2026)
- Qué hay: `data/entidades.yaml` declara las entidades (hoy `sello`, sin datos); `scraper/almacen.py` migración 5 crea la tabla genérica `entidad(tipo, clave, mes, json)` (STRICT, solo añade; `TABLAS` no cambia) con `escribir_entidad / leer_entidad / contar_entidad`; `scraper/web/entidades.py` escribe índice, ficha, `data/entidades/<tipo>.json` y sitemap, y avisa si una página pasa de `max_kb_*`. Sin registros no sale nada.
- Pasos para una entidad nueva: (1) un bloque en `data/entidades.yaml` (`clave`, `titulo`, `campos_ficha`, `carpeta`, presupuestos, `fuentes`); (2) un lector que llame a `Almacen.escribir_entidad(tipo, filas)`; (3) nada más en la web. Si necesita columnas propias: migración numerada nueva (las publicadas no se editan). Prueba de la plantilla: `tests/test_entidades.py` (entidad de juguete solo con YAML).
- Pendiente: lectores de `label.tar.xz` (MusicBrainz, 177 MB) y `labels.xml.gz` (Discogs, 88 MB; revisar sus condiciones antes de publicar), entrada en `data/contratos.yaml` y enlace desde la web (menú/buscador).


## N9.485 ¿Web estática o con servidor y base de datos? (21-dic-2026)

**Por qué era estática.** El primer encargo (Q014) pedía «estática en GitHub Pages» y después se mantuvo por el coste cero. Los estudios posteriores (A.4, E.2, N9.106-B, `ea-06-web.md`)
compararon formatos de fichero, alojamiento y el proceso de datos, pero **no una web que pregunte a un servidor con base de datos**. Era un hueco del análisis.

**Lo que ha costado.** El navegador hace el trabajo de la base de datos: hay que preparar un fichero para cada pregunta posible. Hoy son 79.830 ficheros (37.379 de datos y 32.212 páginas de disco y artista)
y cada pregunta nueva pide otro juego. De ahí salen fallos como bajar el año entero (N9.482) o buscar solo en lo ya bajado (N9.483).

**Cómo lo hacen webs parecidas** (solo lo publicado por ellas):

| Web | Cómo está hecha | Fuente |
|---|---|---|
| MusicBrainz | PostgreSQL + buscador Solr + caché Redis/Valkey; la web pregunta al servidor | sir.readthedocs.io, blog.metabrainz.org, musicbrainz-docker |
| ListenBrainz | PostgreSQL/TimescaleDB + Typesense (búsqueda con erratas) + Redis; páginas de servidor con React | listenbrainz.readthedocs.io/en/latest/developers/architecture.html |
| Open Library (catálogo de libros) | PostgreSQL + buscador Solr + caché memcached | docs.openlibrary.org/developers/backend, docs.openlibrary.org/advanced/solr.html |
| Muspy (avisos de discos nuevos) | servidor en Python (Django); mira MusicBrainz una vez al día | muspy.com/about, muspy.com/faq |
| TrackWatch (novedades, proyecto pequeño) | servidor en Python (Django), base PostgreSQL y un proceso programado aparte | github.com/emlopezr/trackwatch |
| Rate Your Music, Album of the Year, Discogs, Letterboxd | no encontrado nada fiable sobre su interior: no se supone | — |

El patrón es base de datos + servidor + proceso programado y, en los grandes, buscador y caché aparte. Las guías de Next.js y Astro van en la misma línea: páginas que cambian poco, preparadas de antemano;
listas filtradas y búsquedas, contestadas al pedirlas (nextjs.org/docs/app/guides/rendering-philosophy, astro.build/blog/hybrid-rendering). Un Solr o un Typesense aparte sobra con 18.000 discos: el buscador de texto de SQLite (FTS5) basta.

**Medido** con los 18.056 discos y 14.157 artistas de la web, en SQLite en local (sin red; el tiempo real suma la ida y vuelta y está por medir):
la base ocupa 75,4 MB; buscar «wilco» 0,01 ms y 0,5 KB; «live» (990 coincidencias) 1,3 ms y 3,8 KB; un género entero 0,02 ms y 2,6 KB; lo mejor de metal de 2026 2,3 ms y 10,4 KB; una ficha 0,8 KB.

**Opciones gratuitas**

| Opción | Límite gratis | Para nosotros |
|---|---|---|
| Seguir estática | GitHub Pages: 1 GB | funciona, pero cada pregunta nueva es otro juego de ficheros |
| **Cloudflare Workers + D1** (SQLite con FTS5) | 500 MB por base, 5 millones de filas leídas y 100.000 escritas al día, 100.000 peticiones al día; al pasarse da error, no cobra | **elegida**: es SQLite, como el almacén de `scraper/almacen.py`, y no se duerme |
| Supabase (PostgreSQL) | 500 MB; **se pausa tras una semana con poca actividad** | descartada: la web se quedaría sin datos |
| Turso (SQLite) | 5 GB, 500 millones de filas leídas al mes; su web dice que no pide tarjeta; al pasarse hay que cambiar de plan | **segunda opción**: valdría el mismo prototipo, pero solo es la base (falta el servidor) y acaba de unirse a Supabase |
| Neon (PostgreSQL) | 1 GB y 100 horas de proceso al mes; no pide tarjeta ni cobra excesos en el plan gratuito | posible, pero la base se duerme a los 5 minutos sin uso y la primera consulta tendría que despertarla |
| Vercel Hobby (solo servidor) | gratis; al pasarse, en la mayoría de casos se espera 30 días | peor que un límite que se renueva cada día |
| Netlify, Deno Deploy | sin estudiar a fondo | — |

**Decisión:** pasar las consultas a Workers + D1, empezando por un piloto de búsqueda y géneros. El proceso de datos sigue en GitHub Actions y los ficheros actuales quedan de respaldo si el servidor falla o se agota el límite.
Si el piloto cumple, después van fichas, artistas y páginas para buscadores. Entonces sobran unos 69.000 ficheros y lo que queda (unos 9.900 de imágenes y 330 de la web) cabe en el límite de 20.000 de Cloudflare.

**Estado:** prototipo sin conectar a la web en `servidor/` (consulta y tablas) y `scraper/servidor.py` (carga entera o solo cambios); comparación con la web en `tests/e2e/servidor.mjs`.

**Dónde se nota** (medido en la web publicada el 21-dic-2026, datos que baja cada acción tras abrir la portada): pantalla Géneros, filtrar un género en todas las fechas y Mi música, **1.537 KB cada una** (los años enteros);
buscar 7 KB; «Lo mejor» 15 KB; un disco 2 KB (6 con los que prepara); un artista 3 KB; género en lo reciente y Próximos 0 KB (ya cargado). Orden: primero Géneros, filtros, búsqueda y Mi música (pedir por identificadores: falta en el prototipo);
fichas y artistas ya van ligeros y pasarlos solo quita ficheros.

**Riesgos que mide el piloto**
- Filas escritas: los índices también cuentan. La primera subida pasará de 100.000 (estimación: más de 190.000) y tardará 2 o 3 días; después solo se suben los discos que cambian.
- Filas leídas (medido en local, 121 consultas): mediana 37, pero el catálogo entero sin filtros lee 54.168; de esas solo caben unas 92 al día. Por eso la portada sigue con sus ficheros, lo repetido sale de la caché y hay que abaratar el recuento de las listas grandes.
- Mismo resultado: 120 de 121 consultas dan lo mismo que la web. La distinta es buscar solo `"`: la web enseña títulos con comillas y el servidor, nada.
- Tiempo real desde el móvil: objetivo menos de 300 ms en el percentil 75. Si no lo cumple, no se cambia.
- Hace falta una cuenta gratuita de Cloudflare del usuario y su clave como secreto del repositorio. No se activa ningún plan de pago (Workers Paid: 5 $ al mes, hay que contratarlo). Al pasar el límite gratuito D1 da error y Workers también (error 1027): lo dice su documentación. Que no pida tarjeta al crear la cuenta lo dicen guías de terceros, no una página oficial: regla, no poner tarjeta; si la pide, parar.

Límites consultados el 21-dic-2026: developers.cloudflare.com/d1/platform/limits, /d1/platform/pricing, /workers/platform/limits, /d1/sql-api/sql-statements; supabase.com/pricing y supabase.com/kb/faqs/platform/free-project-pausing.

### N9.488 y N9.492 · Qué aguanta sin servidor y qué no (21-dic-2026)

- **El usuario no quiere crear una cuenta** sin garantía de coste y de resultado: el prototipo de `servidor/` queda parado (N9.485).
- **Hecho sin servidor (N9.488):** recuento por género y año dentro de `inicio.json`, `data/genero/<clave>-<año>.json` y Mi música con los ficheros de sus artistas. Un género de un año pesa lo mismo con 2 años que con 20.
- **Medido con 180.000 discos simulados** en una SQLite publicada como fichero y leída a trozos: las listas con el orden preparado piden 200–470 KB, pero en 50–120 lecturas; la búsqueda (1,8 MB) y combinar filtros (1 MB) no salen bien.
- **Conclusión:** género, año, orden y sellos caben sin servidor. Una búsqueda como la de Spotify y cualquier combinación de filtros sobre 20 años piden un servidor con base de datos. Se decide antes de cargar años viejos (N9.492).
