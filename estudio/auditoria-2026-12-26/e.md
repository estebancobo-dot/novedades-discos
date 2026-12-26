# Los datos por dentro (parte E)

Líneas según HEAD 7d37cd5 (26-dic); `consolidar.py` ha cambiado después (−14 líneas a partir de la 80). Datos: 21.158 discos y 28.057 candidatos de `origin/datos` (26-dic 05:48). Nada de lo probado ha tocado el repositorio.
«Reproducido» = ejecutado con el código real (`repro.py`) o contado en los datos (`sospechas.py`, `errores.py`).

## 1. Línea a línea

### scraper/almacen.py (653)
| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-34 | Descripción, importaciones | Fallo menor: dice «no está conectada a las fases» y sí lo está |
| 35-150 | Error de contrato y migraciones 1-5 (`PRAGMA user_version`) | Correcto. Sobra: tabla `metrica` nunca se escribe; `entidad` hoy sin uso |
| 77-100 | Columnas de cada fila | Fallo menor, reproducido: `isdigit()` acepta cifras de otros alfabetos; una fecha «２０２６-01-05» da IntegrityError y para el guardado entero |
| 152-206 | Rutas, abrir, cerrar | Correcto; `cerrar` calla errores |
| 208-215 | `checkpoint` | Fallo, reproducido: no mira la respuesta «ocupado». Con un lector abierto no da error y la copia del `.db` salió ilegible («database disk image is malformed»). Está corregido solo en `checkpoint_fichero` (624) |
| 217-300 | Migrar, transacciones, entidades, leer, huella | Correcto. `meses` y `buscar` solo los usan las pruebas |
| 302-395 | Insertar, reemplazar, sincronizar, importar, exportar | `sincronizar` correcto. `reemplazar`, `anadir`, `importar_json`, `exportar_json` solo en pruebas: sobran |
| 396-474 | Caché con caducidad y `meta` | Correcto. `cache_borrar` sobra |
| 476-507 | Contratos por fase | Fallo, reproducido: ver abajo |
| 510-553 | Contratos de módulo, `huella_tablas`, `_leer_contratos` | Sobra: `exigir`/`verificar` de módulo y `huella_tablas` solo en pruebas; el contrato se lee con dos códigos distintos (486 y 540) |
| 555-653 | Transacción, almacén compartido, vaciado al salir | Correcto; `regla` sobra |

### scraper/datos_io.py (194)
| Líneas | Qué hace | Veredicto |
|---|---|---|
| 1-104 | Interruptores y JSON | Correcto |
| 107-121 | Pone SQLite al día con el JSON | Correcto; vacía la tabla si el JSON no está (ver candidatos_io) |
| 124-160 | existe, cuántas, leer, huella | Correcto |
| 162-174 | `escribir` | Fallo, reproducido: una lista vacía borra todos los meses sin aviso |
| 178-194 | `preparar`, `terminar` | Fallo: `terminar` comprueba después de haber pisado el JSON; si falla, lo malo ya está guardado |

### Los demás
| Fichero y líneas | Qué hace | Veredicto |
|---|---|---|
| cache_almacen.py 1-67 | Abre novedades.db, importa el JSON antiguo | Correcto; 37-49 es para una migración ya hecha |
| ficheros.py 1-27 | Escritura sin dejar ficheros a medias | Correcto |
| config.py 1-54 | Rutas y YAML | Correcto. Las claves repetidas las caza una prueba (`test_yaml_sin_claves_repetidas`), no el programa |
| fusion.py 1-31 | Campos propios, fechas de relleno | Correcto |
| fusion.py 33-50 | Qué fecha manda | Duda: un 1 de enero «exacto» de MusicBrainz gana a una reseña de agosto (reproducido); luego lo arregla `fecha_por_resenas` si hay reseña |
| fusion.py 57-94 | Suma lo nuevo a lo guardado | Fallo de diseño, reproducido: solo suma. Con un mbid equivocado guardado, el artista, el mbid, los enlaces y las reseñas malas siguen aunque hoy llegue lo bueno |
| fusion.py 97-137 | Reparar con una copia anterior | Correcto |
| consolidar.py 1-56 | Fechas, unir listas | Fallo, reproducido: 48-55 compara el apunte entero; si cambia un campo queda repetido. 144 discos con reseña repetida (142 con la misma dirección) y 42 con fuente repetida |
| consolidar.py 58-80 | Unir dos fichas | Fallo, reproducido: cambia la fecha (71) y no el estado. «Graham Bonnet Band – Circuit Breaker»: 26-mar-2027 y «publicado» |
| consolidar.py 83-300 | Títulos, variantes, erratas | Correcto en lo leído |
| consolidar.py 302-409 | Fechas por reseñas y fuentes, al revés, Deezer | `fecha_por_resenas` (321) tampoco rehace el estado. `fecha_por_fuentes` hoy no actúa: 0 de 57.089 apuntes tienen `salida` |
| consolidar.py 411-469 | `unir_duplicados` | Fallo, reproducido: 424 pregunta `x not in S − {x}`, siempre verdad. «Ernest – Tubb» con dos discos pasa a «Ernest» si existe «Ernest». Afecta como mucho a 9 discos de hoy con guion en el artista |
| consolidar.py 471-486 | Ids repetidos | Duda: la huella depende de quién comparta el grupo, y la dirección de la página puede cambiar |
| consolidar.py 488-679 | Ampliaciones, versiones, publicables | Correcto en lo leído; las reglas las juzga otra parte |
| recogida/disco.py 1-113 | Fechas, mayúsculas, Bandcamp | Contradicción: «2026-09» se guarda como día 1 y modelo.yaml:20 dice el último (21 discos). 91-105 repite lógica de `_disco` |
| recogida/disco.py 115-198 | Completar, salir del catálogo, fusionar, descartados | `_fusionar` 161-171 usa un diccionario por id: ver `_slug` |
| recogida/disco.py 200-204 | `_slug` | Fallo, reproducido: corta a 90 letras. «Vol. 1/2/3» entran 3 y sale 1, antes de `ids_unicos`. Alcance real pequeño: 10 ids compartidos entre 31.000 títulos, casi todos clásica o ruido blanco |
| recogida/disco.py 207-341 | Apuntar fuente, montar disco, contrato | Duda: solo cuenta la primera entrada de cada fuente |
| candidatos_io.py 1-117 | Recuperar, leer | Fallo, reproducido: tras un corte entre los dos renombrados, `existe()` da falso durante 120 s |
| candidatos_io.py 119-160 | Escribir | Fallo, reproducido: si en esos 120 s se escribe, la carpeta buena `.viejo` se borra después. Quedó 1 candidato de 10 |
| recoger.py 446-519 | Reglas y montaje | Fallo de tiempo: 516 guarda bandcamp.json cada 25 discos aunque no cambie. 968 guardados × 0,08 s = 80 s por carga completa. Con la máquina cargada, la fase entera pasó de 260 a 56 s al quitarlo |
| contratos.yaml 1-46 | Qué lee y escribe cada fase | Fallo: `cache:artistas` (21, 30) no existe en el almacén; exigir «web» o «artistas» falla siempre (reproducido). No se nota porque solo 6 de 16 fases comprueban su contrato |
| modelo.yaml 1-125 | Forma de disco, reseña, artista | Faltan reglas (sección 3.3) y no nombra 14 campos que los discos llevan |
| validar/discos.py 19-37 | `modelo_de_datos` | Correcto, pero corre al final, con los datos ya guardados |

**Contratos (almacen.py:476-507), reproducido.** Enriquecer deja 1 candidato vacío de 28.000 y se da por cumplido. Clasificar no escribe nada y también, porque quedan los discos de la carga anterior. `fichero:` siempre vale. Una fase declarada solo en fases.yaml da KeyError, aunque N9.323 dice que funciona.

### Qué no comprueban las pruebas
Se rompió una cosa cada vez en una copia (`mutar.py`, `mutar2.py`; 35 roturas, pruebas del módulo).
| Rotura que nadie ve | Prueba que debería verla |
|---|---|
| `preparar()` o `terminar()` no comprueban el contrato | test_datos_io, test_almacen, test_recoger_fases |
| `terminar()` o `checkpoint()` no vacían el diario de SQLite | las mismas y test_cache_almacen |
| Contrato de caché siempre cumplido; contratos de fases.yaml ignorados | test_almacen, test_fases_yaml |
| Quitar la condición de consolidar.py:424 | test_consolidar |
| Al unir, mandan los enlaces del otro disco | test_consolidar |
| Huella de una sola letra en ids repetidos | test_consolidar |
| El idioma de la copia de MusicBrainz pisa el que había | test_detalles_mb |
| `a_disco` no espera al disco; sin caché devuelve None | test_ficheros, test_cache_almacen |

Tampoco se ve que `checkpoint` acepte cualquier modo. En total: 13 no se ven, 21 se cazan y una (nombre `.viejo`) no cuenta porque no cambiaba nada. La de consolidar.py:424 no se ve porque esa condición no hace nada. Tres pruebas se saltan siempre porque `data/discos.json` ya no existe (los discos van por meses): test_almacen.py:38, test_campos y test_config_y_datos.py:104 (su otra mitad mira la web si está generada).

**No leídos enteros:** recoger.py (leído casi todo), musicbrainz.py, punto_control.py, clasificar.py, validar/ (solo lo de modelo). De las pruebas, test_corte_reanudacion, test_punto_control_completo y test_lecturas_guardadas: solo títulos. No se probaron las roturas contra test_corte_reanudacion.

## 2. Alternativas por pieza
Versión y fecha vistas en PyPI el 26-dic-2026 (`https://pypi.org/project/<nombre>`).
| Pieza | Candidata | Versión · fecha · licencia | Estado |
|---|---|---|---|
| Forma del disco | Pydantic | 2.14.4 · 19-nov-2026 · MIT | Probada |
| Reglas de conjunto | Pandera | 0.37.1 · 17-dic-2026 · MIT | Probada |
| Forma del disco | jsonschema (hoy) · fastjsonschema | 4.26.0 · 7-ene-2026 · MIT — 2.22.3 · 1-nov-2026 · BSD-3 | Medidas en N9.675 |
| Forma del disco | msgspec | 0.23.0 · 28-nov-2026 · BSD-3 | Solo mirada |
| Consultas | DuckDB (sobre los .gz o Parquet) | 2.0.1 · 20-nov-2026 · MIT | Probada |
| Consultas | Polars · PyArrow | 2.2.0 · 24-nov-2026 · MIT — 27.0.0 · 21-dic-2026 · Apache-2.0 | Solo miradas |
| Capa sobre SQLite | SQLModel · SQLAlchemy | 0.0.52 · 25-dic-2026 · MIT — 2.1.10 · 4-dic-2026 · MIT | Solo miradas |
| Migraciones | Alembic · yoyo-migrations | 1.20.1 · 22-oct-2026 · MIT — 9.0.0 · 10-ago-2024 · Apache | Solo miradas |

## 3. Pruebas reales

### 3.1 Rehacer cada disco desde lo leído (`rehacer.py`, `comparar.py`, `faltan.py`, `fechas.py`)
Se ejecutó recoger → enriquecer → busqueda_inversa → clasificar con el código real, sin red y sin discos previos. Entradas: las 75 lecturas guardadas (son del 6 al 8 de diciembre) y las cachés de hoy. No se conserva la lectura completa de los radares de MusicBrainz y ListenBrainz: su lista se sacó de los propios discos, y la etiqueta de ListenBrainz también. **Esa parte es circular.**

| | Discos |
|---|---|
| Hoy | 21.158 |
| Rehechos | 18.203 |
| Emparejados | 17.286 |
| – iguales en lo que se ve (artista, título, fecha, sello, género, tipo, pistas, mbid) | 15.016 |
| – de ellos, con alguna lectura real | 8.093 de 10.263 (79 %) |
| – solo de los dos radares (circular) | 6.923 de 7.023 |
| Iguales en todos los campos | 7.812 |
| Faltan | 3.872 |
| – sus fuentes no tienen lectura guardada (titulares_revistas 978, dprp 445, heavyharmonies 84…) | 1.484 |
| – la lectura guardada es anterior a la entrada del disco | unos 1.800 |
| – resto (sobre todo sin etiqueta de género) | unos 590 |
| Sobran | 917 (715 de radar_deezer) |

**No se puede probar:** unos 3.280 discos por no tener lectura, y 7.038 solo a medias (circulares).

Diferencias en lo que se ve, entre los 17.286:
| Dato | Distintos | Cuál es el correcto |
|---|---|---|
| Subgénero | 1.277 | Sin decidir. En 1.274 cambian las entradas; con las mismas entradas solo cambian 3, así que rehacer da lo mismo |
| Sello | 540 | Sin decidir. Muchos son el mismo escrito distinto («Osmose» / «Osmose Productions») |
| Fecha | 253 | Ver abajo |
| Título | 229 | 174 solo cambian en mayúsculas |
| Pistas | 160 | La ficha de MusicBrainz guardada dos veces (ver abajo) |
| Artista · mbid · tipo | 119 · 7 · 4 | Muestra: mayúsculas casi todos los artistas |

- **Fechas de MusicBrainz que al rehacer pasan a la de las fuentes: 84.** Deezer puede arbitrar en 15: da la razón a la rehecha en 14, a la de hoy en ninguna, y a ninguna de las dos en 1. En esta comparación Deezer es a veces también fuente. Ejemplos: Militarie Gun, 17-oct-2025 y no 16; the moss, 24-abr-2026 y no 1-ene.
- **Fechas que al rehacer empeoran: unas 80** pasan de fuente o Deezer a la fecha de una reseña, porque falta la lectura. Deezer da la razón a la de hoy en 57 de las 58 que puede arbitrar (en 36 la fecha de hoy ya era la de Deezer, así que esas no prueban nada).
- **Causa nueva: la misma ficha de MusicBrainz está guardada dos veces** (por nombre, `rg:`, y por id, `gid:`) en 7.926 de 29.655 fichas, 6.564 de discos de hoy. Se contradicen: edición elegida en 1.653, sello en 687, pistas en 328, idioma en 164. Qué dato sale depende del camino. Ejemplo: Lights – A6, 21 o 13 pistas. (`mbdoble.py`)

### 3.2 Datos viejos (`viejos.py`, `viejos2.py`)
| Campo | Valores | Sin respaldo hoy |
|---|---|---|
| mbid, artistas de MusicBrainz, Deezer | 17.773 · 17.773 · 16.196 | 0 |
| Título o artista · fecha de MusicBrainz · pistas | 17.773 · 17.615 · 17.762 | 4 · 1 · 1 |
| Sello | 16.478 | 85 (0,5 %) |
| Enlaces (todos los servicios) | unos 35.800 | 102 (0,3 %) |
| Créditos | 1.388 | 148 (10,7 %) |
| Idioma | 17.017 | 1.572 no vienen de MusicBrainz; al rehacer, 1.188 salen iguales (se deducen de los títulos), 4 no y 380 no se pudo |
| Reseñas de fuentes con lectura posterior | 4.695 | 382 (8 %) como máximo |
| Fuentes apuntadas con lectura posterior | 11.487 | 2.505 (22 %) como máximo |

Las dos últimas son techo, no fallos: el apunte no guarda cuándo se vio, así que pudo entrar después de la lectura. Discos cuyas fuentes ya no los dan ninguna: 20; al menos 4 son «Self-Titled» escrito distinto. Por tanto, los datos viejos son pocos salvo créditos, y falta la fecha de «visto por última vez» para medir fuentes y reseñas.

### 3.3 Modelo único (`modelo_unico.py`, 21.158 discos)
Pydantic 4,4 s, reglas entre campos 0,6 s, Pandera 1,3 s (con la máquina cargada). Errores que hoy no se ven, comprobados:
| Error | Discos | Ejemplo |
|---|---|---|
| Reseña repetida del mismo medio | 144 | Ryoji Shinomoto: Distorted Sound dos veces, misma dirección |
| Pistas y lista de canciones no cuadran | 128 | The Weeknd – Hurry Up Tomorrow, 11 y 22 |
| Fuente repetida | 42 | Imperial Triumphant – Goldstar |
| Reseña fechada más de 4 meses antes de salir | 37 | Año mal escrito (Ringo Starr, 2015), fecha de salida dudosa, o **reseña de otro artista**: The Rose – ROSE lleva la de Rose Cousins |
| Dos discos con el mismo álbum de Deezer, Bandcamp o Spotify | 9 · 6 · 2 parejas | Volúmenes cruzados (Legacy Pilots I y II) o el mismo disco dos veces (Sweet – Live 2025 / Live 25; woob 1126). Volver a unir con el código de hoy no quita ninguna |
| Enlace de Spotify que lleva a la tienda | 10 | Lady Gaga – Mayhem |
| 6 descripciones (tope 5) · en Bandcamp no cuadra | 8 · 6 | Blondshell · Big Big Train |
| Publicado y a la vez en la lista de descartados | 6 | Bride – Lost Reels 4 |
| Estado que no cuadra con la fecha | 3 | Circuit Breaker |
| Letras rotas o códigos HTML a la vista | 1 + 2 | «Cirkus Pr��tz»; «&#124;» en una frase de Killswitch Engage |
| Canciones de 0 segundos | 2 | Amble; Kingfishr |

Saltan pero no son errores: 449 discos con dos álbumes de Deezer (en 428 las pistas coinciden, son ediciones del mismo), 248 con `deezer: {}` y 79 etiquetas con espacios (se limpian al clasificar). 841 discos tienen artista sin ficha; eso ya lo cuenta la validación.
No demuestra: que no haya más errores (solo ve lo que las reglas dicen) ni que un dato bien formado sea cierto.

### 3.4 JSON y SQLite (`almacenes.py`; repetido con la máquina libre)
| Opción | Leer 28.057 | Escribir (1 % cambia) | Un disco | Discos por sello | Disco | Memoria |
|---|---|---|---|---|---|---|
| Solo JSON por mes | 1,8 s | 2,8 s | 2,1 s | 2,2 s | 17 MB | 898 MB |
| Solo SQLite (nuestro almacén) | 2,0 s | 1,4 s | 0 s | 0,2 s | 211 MB | 1.489 MB |
| Los dos (hoy) | 1,8 s | 3,7 s | 0 s | 0,2 s | 228 MB | 1.489 MB |
| DuckDB sobre los .gz | 2,8 s | – | 1,8 s | 1,4 s | 0 añadido | 516 MB |
| Parquet con DuckDB | 2,1 s | 4,4 s (con los discos) | 0,1 s | 0,02 s | 13 MB | 971 MB |

El tamaño de SQLite incluye los discos; el de JSON y Parquet, solo candidatos. La memoria de SQLite incluye cargar los datos de partida. En Parquet vuelven iguales los 28.057, salvo que las claves ausentes vuelven como vacías. Ninguna fase hace consultas que aprovechen SQLite (`buscar` solo se usa en pruebas): leen y escriben la lista entera.

### 3.5 Por qué pesa 2,1 GB (`git/prueba.sh`, `git/prueba2.sh`, `tam.py`)
- GitHub dice 2.192.615 KB. La rama `datos` tiene 1.458 commits.
- `data/novedades.db` tiene 90 versiones distintas desde el 13-dic: 5.087 MB sin comprimir, y ya va comprimida por dentro. Le siguen discos.json (1.076 MB), cache/musicbrainz.json (968) y candidatos.json (548), que se comprimen mucho más.
- **Mecanismo, reproducido con un servidor de mentira y 4 versiones reales:** la subida manda solo lo que cambia (3 KB a 1 MB), pero git, al recibirla, guarda al lado una copia entera del fichero anterior. Cada subida suma unos 27 MB: 28, 56, 83 y 111 MB. Reempaquetado todo queda en 29 MB. Las 18 versiones que hay en local caben en 38 MB.
- 90 × 27-36 MB son de 2,4 a 3,2 GB, del orden de lo que pesa. Que GitHub guarde así es una deducción (usa git); no se puede mirar por dentro. Reempaquetar allí solo lo hace GitHub.
- Corrige N9.675: «ninguna alternativa mejora el crecimiento» se midió bien empaquetado. En el servidor cuenta el fichero entero que se toca.
- **Para que deje de crecer:** novedades.db partida en 256 ficheros de texto, con 5 versiones reales seguidas: 12, 13, 26, 26 y 39 MB en el servidor; como hoy serían unos 138. En dos de las cuatro subidas cambiaron 4 y 12 ficheros; en las otras, casi todos. Otra vía sin probar: subirla una vez por carga y no en cada fase.

## 4. Ganador por pieza
| Pieza | Ganador | Riesgo |
|---|---|---|
| Rehacer cada disco desde lo leído | Sí, pero aún no se puede cambiar | Hoy se perderían unos 3.300 discos sin lectura. Antes hay que guardar cada apunte para siempre, con fecha de «visto por última vez», y funcionar en paralelo unas semanas |
| Ficha de MusicBrainz | Una sola copia por id; el nombre solo apunta al id | Bajo; puede cambiar pistas o sello en unos 890 discos como mucho |
| Forma y reglas | Pydantic + Pandera, antes de guardar | Bajo; 0,2 s cada una según N9.675. Debe avisar primero y bloquear después |
| Contrato entre fases | Comparar filas de antes y después, y que la fase haya escrito | Bajo; umbral de pérdida por decidir |
| Dónde viven los discos | Solo JSON por mes; DuckDB para consultas sueltas | Medio: quitar el almacén de discos toca todas las fases. Ahorra 211 MB, 1 s por guardado y la parte de discos de almacen.py y datos_io.py (847 líneas entre los dos; no se ha contado cuántas quedarían para la caché) |
| Caché de MusicBrainz en git | Partida en ficheros de texto | Medio; probado solo el crecimiento, no la fase leyéndola |
| Migraciones | Lo de hoy (`user_version`) | Alembic, SQLModel y SQLAlchemy: sin probar. Si se deja el almacén de discos no hacen falta |

## Repetir
Desde `aud616/e`, con las cachés copiadas de `origin/datos`: `bash todo.sh`, `python3 comparar.py discos`, `python3 faltan.py`, `python3 viejos.py`, `python3 repro.py`, `python3 mutar.py mut.txt`. Con el entorno `venvia`: `modelo_unico.py`, `almacenes.py <opción>`. Para no pasar del disco permitido se borraron copias intermedias (`raiz/data/cache/etiquetas_extra.json`, `alm/`); hay que volver a copiarlas. La primera pasada de rehacer (sin etiquetas de ListenBrainz ni reseñas guardadas) dio 16.985 rehechos y 12.819 iguales.
