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

Para este volumen (unos miles de discos al año) una base de datos no aporta nada que no den
los archivos JSON. Si algún día hicieran falta búsquedas complejas en el servidor o cuentas de
usuario, el siguiente paso natural sería SQLite (archivo único, también versionable) o una
base gestionada, sin cambiar el resto.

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
| Comparación de funciones con AOTY, RYM, Metacritic y AllMusic | ⏳ sus webs bloquean a los robots; pendiente de revisarlas con tu navegador |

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
| AOTY, AllMusic, RYM | — | — | Bloquean a robots (403, Cloudflare): no se usan ni se intenta saltarlo |
| Claude (plan Pro) | Clasificar etiquetas raras | una vez por etiqueta | **Sin token en la Action** |

Software: Python 3.12 (requests, BeautifulSoup, lxml, PyYAML, python-dateutil), pytest, Node + Playwright + axe + Lighthouse, GitHub Actions y Pages. La web es JavaScript sin framework (PWA).

### 3. Estado del arte

- `docs/arquitectura.md` (27-nov): comparación de funciones con Metacritic, AOTY, RYM y AllMusic y decisiones por capa (almacenamiento, ejecución, lectura, identificación, clasificación, web, búsqueda, imágenes, accesibilidad, rendimiento, pruebas, IA).
- `docs/estado-del-arte/` (28-nov): capturas de Metacritic, New Music Tracker, AnyDecentMusic, ListenBrainz, Pitchfork, Bandcamp Daily y Musicboard.
- **Sin hacer**: AOTY, RYM y AllMusic solo se conocen por documentación (bloquean); no hay estudio de usabilidad y UX (N9, semana que viene); no hay búsqueda sistemática de fuentes de reseñas por género, agregadores y APIs.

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

(pendiente)

<!-- fin N9.81-A -->

## N9.81-B. Fases recoger, enriquecer, criticas y busqueda_inversa

(pendiente)

<!-- fin N9.81-B -->

## N9.81-C. Fases clasificar, mapear, clasificar_2 y artistas

(pendiente)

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

**Librerías y alternativas.** Solo la biblioteca estándar y `util.similitud` (rapidfuzz). Alternativa: generarlo como JSON y pintarlo con una plantilla; no compensa.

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

**Librerías y alternativas.** `requests` vía `Navegador`. Alternativas gratuitas para una segunda referencia independiente: listas de novedades de **ListenBrainz** (`/1/explore/fresh-releases`) y **MusicBrainz** (ya cubierta por `radar_musicbrainz`), Bandcamp Daily/Pitchfork (HTML), AOTY/RYM/AllMusic **bloquean** (no usar). Verificar términos de uso de cada una antes de adoptarlas.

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

<!-- fin N9.81-D -->

