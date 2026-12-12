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

(pendiente)

<!-- fin N9.81-D -->

