"""N9.103-5.4 — SOLO DISEÑO: esquema de tablas del artista en el almacén (aún NO se crea en `almacen.py`; nada lo importa).

Por qué: hoy los artistas viven en 7+ JSON que se reescriben enteros (cache/artistas.json ≈ 16 MB para 10.478 artistas). Con tablas
se actualiza un campo de un artista sin tocar los demás, cada campo lleva su procedencia y su fecha (base de 5.5: caducidad por
campo y por trabajo) y la salida se exporta desde una sola función (`artistas.exportar_artistas`, 5.13).

Tablas (todas `WITHOUT ROWID` con la clave natural; fechas ISO `AAAA-MM-DD`):
- artista(mbid PK, nombre, tipo, wikidata, fecha_ficha, version_ficha, fallo, fecha_fallo)
    1 fila por artista con MBID (hoy 10.478). `version_ficha` = `wd_visto`; `fallo`/`fecha_fallo` = el reintento tras un fallo.
- artista_campo(mbid, campo, valor, fuente, fecha, PK(mbid, campo, fuente))
    «campo con procedencia»: pais, ciudad, inicio, fin, disuelto, imagen, genero… `fuente` ∈ musicbrainz | wikidata | theaudiodb
    (5.8/5.9). Varias fuentes del mismo campo conviven (el acuerdo se calcula con una consulta); la web lee la de mayor prioridad
    (`config`: musicbrainz > wikidata). `valor` es texto; las listas (genero) van JSON.
- artista_disco(mbid, rg, titulo, anio, tipo, directo, recopilatorio, PK(mbid, rg))  + artista(truncada) para las discografías cortadas a 100.
- artista_relacion(mbid, tipo, otro_mbid, nombre, desde, hasta, PK(mbid, tipo, otro_mbid, desde))
    tipo ∈ miembro | miembro_de | colaboracion (lo que hoy es origen.miembros / miembro_de / colaboraciones).
- artista_fama(mbid, fuente, valor, fecha, PK(mbid, fuente))
    fuente ∈ listenbrainz (oyentes) | deezer (seguidores). `valor` NULL con fecha = «sin dato» (se preguntó); sin fila = «no preguntado» (5.11).
- artista_parecido(mbid, otro_mbid, puntuacion, PK(mbid, otro_mbid))   (parecidos_artistas.json, `guardar` = 12 por artista).
- artista_bio(wikidata PK, texto, url, fecha)   (cache/bio_artistas.json; CC BY-SA: la web enseña el crédito `url`).
- artista_busqueda(nombre_normalizado PK, mbid, score, metodo, confianza, fecha)   (cache/artistas_busqueda.json, 5.10).
- artista_disco_artista(disco_id, mbid, posicion, metodo, confianza, colab, PK(disco_id, mbid))   (artistas_discos.json, 5.6).
- trabajo(nombre, ejecucion, segundos, peticiones, cache, errores, PK(nombre, ejecucion))   (data/metricas_artistas.json, 5.12).

Doble escritura (5.4): durante una versión la fase escribe los JSON de siempre Y las tablas; una comprobación compara fila a fila
(mismos artistas y campos) y, cuando coinciden en una carga completa, `exportar_artistas` lee de las tablas y se borran los 7 JSON.

Este módulo guarda el SQL como constantes para que una prueba demuestre que el diseño es válido (se crea en SQLite en memoria y
admite una ficha real). No toca el almacén."""
from __future__ import annotations

TABLAS: dict[str, str] = {
    "artista": "CREATE TABLE artista (mbid TEXT PRIMARY KEY, nombre TEXT, tipo TEXT, wikidata TEXT, fecha_ficha TEXT, "
               "version_ficha INTEGER, truncada INTEGER, fecha_discografia TEXT, fallo TEXT, fecha_fallo TEXT) WITHOUT ROWID",
    "artista_campo": "CREATE TABLE artista_campo (mbid TEXT NOT NULL, campo TEXT NOT NULL, valor TEXT NOT NULL, fuente TEXT NOT NULL, "
                     "fecha TEXT, PRIMARY KEY (mbid, campo, fuente)) WITHOUT ROWID",
    "artista_disco": "CREATE TABLE artista_disco (mbid TEXT NOT NULL, rg TEXT NOT NULL, titulo TEXT, anio TEXT, tipo TEXT, "
                     "directo INTEGER, recopilatorio INTEGER, PRIMARY KEY (mbid, rg)) WITHOUT ROWID",
    "artista_relacion": "CREATE TABLE artista_relacion (mbid TEXT NOT NULL, tipo TEXT NOT NULL, otro_mbid TEXT NOT NULL, nombre TEXT, "
                        "desde TEXT NOT NULL DEFAULT '', hasta TEXT, PRIMARY KEY (mbid, tipo, otro_mbid, desde)) WITHOUT ROWID",
    "artista_fama": "CREATE TABLE artista_fama (mbid TEXT NOT NULL, fuente TEXT NOT NULL, valor INTEGER, fecha TEXT NOT NULL, "
                    "PRIMARY KEY (mbid, fuente)) WITHOUT ROWID",
    "artista_parecido": "CREATE TABLE artista_parecido (mbid TEXT NOT NULL, otro_mbid TEXT NOT NULL, puntuacion REAL, "
                        "PRIMARY KEY (mbid, otro_mbid)) WITHOUT ROWID",
    "artista_bio": "CREATE TABLE artista_bio (wikidata TEXT PRIMARY KEY, texto TEXT, url TEXT, fecha TEXT) WITHOUT ROWID",
    "artista_busqueda": "CREATE TABLE artista_busqueda (nombre_normalizado TEXT PRIMARY KEY, mbid TEXT, score INTEGER, metodo TEXT, "
                        "confianza REAL, fecha TEXT) WITHOUT ROWID",
    "artista_disco_artista": "CREATE TABLE artista_disco_artista (disco_id TEXT NOT NULL, mbid TEXT NOT NULL, posicion INTEGER, "
                             "metodo TEXT, confianza REAL, colab INTEGER, PRIMARY KEY (disco_id, mbid)) WITHOUT ROWID",
    "trabajo": "CREATE TABLE trabajo (nombre TEXT NOT NULL, ejecucion TEXT NOT NULL, segundos REAL, peticiones INTEGER, cache INTEGER, "
               "errores INTEGER, PRIMARY KEY (nombre, ejecucion)) WITHOUT ROWID",
}
INDICES: list[str] = [
    "CREATE INDEX artista_campo_campo ON artista_campo(campo, fuente)",           # acuerdo y cobertura por campo
    "CREATE INDEX artista_wikidata ON artista(wikidata)",
    "CREATE INDEX artista_fecha_ficha ON artista(fecha_ficha)",                    # caducidad y reparto (5.5)
    "CREATE INDEX artista_disco_artista_mbid ON artista_disco_artista(mbid)",     # discos de un artista
]
PRIORIDAD_FUENTES = ("musicbrainz", "wikidata", "theaudiodb")        # quién gana si dos fuentes dan el mismo campo


def crear(con) -> None:
    """Crea el diseño en una conexión sqlite3 (solo lo usan las pruebas hasta que 5.4 pase a `almacen.py`)."""
    for sql in [*TABLAS.values(), *INDICES]:
        con.execute(sql)
