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
| ~72 fuentes de reseñas, calendarios, listas | RSS o HTML | cada una su `robots.txt`; el código lo consulta por dominio y respeta `Disallow` (G7: falla abierto) | 2,0 s por defecto, 4 s Bandcamp | `heavyharmonies` lo prohíbe: no se lee; AOTY, AllMusic, RYM, Paste, Under the Radar: bloquean, no se intenta saltar |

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

<!-- fin N9.81-C -->

## N9.81-D. Fases informe, portadas, web, referencias, validar y auditoria + workflows

(pendiente)

<!-- fin N9.81-D -->

