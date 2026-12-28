"""Detalles de cada disco sacados de la copia completa de MusicBrainz (N9.653): sello, país, idioma, canciones, enlaces, créditos y si tiene portada.

La API los da disco a disco, a una petición por segundo; la copia (`mbdump.tar.bz2`, unos 8 GB, dos por semana, https://musicbrainz.org/doc/MusicBrainz_Database/Download)
los trae todos. Se sacan solo las tablas que hacen falta y se deja un fichero SQLite que `MusicBrainz` mira antes de preguntar a la API.

    python -m scraper.detalles_mb                  # baja la última copia y construye el índice (en GitHub, volcados.yml)
    python -m scraper.detalles_mb ultimo           # solo dice cuál es la última copia
    python -m scraper.detalles_mb --carpeta=RUTA   # con las tablas ya sacadas en una carpeta (pruebas)"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import zlib
from collections import Counter, defaultdict

from . import imagenes
from .config import RAIZ, cargar_config, ruta
from .musicbrainz import ROLES_CREDITOS, creditos_de, servicio_de
from .util import normalizar

FORMATO = 1
TABLAS = ("release_group", "release", "release_label", "label", "medium", "release_country", "release_unknown_country", "l_release_url", "url",
          "l_artist_release", "track", "recording", "link", "link_type", "link_attribute", "link_attribute_type", "artist", "language", "iso_3166_1", "release_status", "genre", "genre_alias")
DIGITAL = "12"             # en `medium_format`, «Digital Media»
MAX_EDICIONES = 6          # cuántas ediciones con foto se guardan de un disco
TABLAS_PORTADA = ("cover_art_archive.cover_art", "cover_art_archive.cover_art_type")


def filas(carpeta: str, tabla: str):
    """Las filas de una tabla de la copia (texto de PostgreSQL: columnas con tabulador, `\\N` = sin dato)."""
    with open(os.path.join(carpeta, tabla), encoding="utf-8", errors="replace") as f:
        for linea in f:
            yield linea.rstrip("\n").split("\t")


def _texto(s: str) -> str:
    return s.replace("\\t", "\t").replace("\\n", "\n").replace("\\\\", "\\")


def _fecha(a: str, m: str, d: str) -> str | None:
    """«2026», «2026-03» o «2026-03-01», como la da la API."""
    if a == "\\N":
        return None
    return a.zfill(4) + (f"-{int(m):02d}" + (f"-{int(d):02d}" if d != "\\N" else "") if m != "\\N" else "")


def _orden(e: dict, sellos: list[str], cuantas: Counter, numero: int) -> tuple:
    """La más antigua; con la misma fecha (una de cada siete), la API daba una cualquiera: aquí, la que dice su sello («[no label]» no es uno),
    tiene las canciones más repetidas (no la caja especial de 76) y dice su país."""
    fecha = e["fecha"] or "9999"
    return (fecha + "-99" * (2 - fecha.count("-")), not any(not s.startswith("[") for s in sellos), not e["pistas"], -cuantas[e["pistas"]], e["pistas"],
            e["pais"] is None, numero)


def leer(carpeta: str, gids: set[str]):
    """Va dando (id del disco, detalles) de los release-groups pedidos, con la misma forma que `MusicBrainz._releases`."""
    grupos = {c[0]: c[1] for c in filas(carpeta, "release_group") if c[1] in gids}
    idiomas = {c[0]: c[6] for c in filas(carpeta, "language") if c[6] != "\\N"}
    estados = {c[0]: c[1] for c in filas(carpeta, "release_status")}
    ediciones = {c[0]: {"id": c[1], "rg": c[4], "estado": estados.get(c[5]), "idioma": idiomas.get(c[7]), "fecha": None, "pais": None, "pistas": 0}
                 for c in filas(carpeta, "release") if c[4] in grupos}
    paises = {c[0]: c[1] for c in filas(carpeta, "iso_3166_1")}
    for tabla in ("release_country", "release_unknown_country"):
        for c in filas(carpeta, tabla):
            if c[0] in ediciones:
                e, con_pais = ediciones[c[0]], tabla == "release_country"
                f, pais = _fecha(*c[2:5] if con_pais else c[1:4]), paises.get(c[1]) if con_pais else None
                if (e["fecha"] is None and e["pais"] is None) or (f or "9999", pais or "ZZ") < (e["fecha"] or "9999", e["pais"] or "ZZ"):
                    e["fecha"], e["pais"] = f, pais
    medios, formatos = {}, defaultdict(set)
    for c in filas(carpeta, "medium"):
        if c[1] in ediciones:
            formatos[c[1]].add(c[3])
            medios[c[0]] = (c[1], int(c[2]))
            ediciones[c[1]]["pistas"] += int(c[7]) if c[7].isdigit() else 0
    # de cada disco cuenta la edición oficial más antigua, como en la API
    por_grupo = defaultdict(list)
    for r, e in ediciones.items():
        por_grupo[e["rg"]].append(r)
    suyos = defaultdict(list)
    for c in filas(carpeta, "release_label"):
        if c[1] in ediciones and c[2] != "\\N":
            suyos[c[1]].append((int(c[0]), c[2]))
    usados = {s for v in suyos.values() for _, s in v}
    sellos = {c[0]: _texto(c[2]) for c in filas(carpeta, "label") if c[0] in usados}
    delante = {c[0] for c in filas(carpeta, TABLAS_PORTADA[1]) if c[1] == "1"}      # 1 = portada (Front)
    con_portada = {c[1] for c in filas(carpeta, TABLAS_PORTADA[0]) if c[1] in ediciones and c[0] in delante}
    elegida, digital, varias = {}, {}, {}
    for g, rs in por_grupo.items():
        oficiales = [r for r in rs if ediciones[r]["estado"] in (None, "Official")] or rs
        cuantas = Counter(ediciones[r]["pistas"] for r in oficiales if ediciones[r]["pistas"])
        orden = lambda r, cuantas=cuantas: _orden(ediciones[r], [sellos.get(x, "[") for _, x in suyos.get(r, [])], cuantas, int(r))
        elegida[min(oficiales, key=orden)] = g
        # N9.681: si la portada está subida para el CD o el vinilo y también para la edición digital, vale la digital: la otra suele ser una foto o un escaneo del disco (9 de 9 mejores)
        digitales = [r for r in oficiales if r in con_portada and formatos[r] == {DIGITAL}]
        if digitales and any(r in con_portada and formatos[r] != {DIGITAL} for r in rs):
            digital[g] = ediciones[min(digitales, key=orden)]["id"]
        # N9.596: todas las ediciones con foto, para cuando la elegida es pequeña
        if len(con_foto := sorted((r for r in rs if r in con_portada), key=orden)) > 1:
            varias[g] = [ediciones[r]["id"] for r in con_foto[:MAX_EDICIONES]]

    medios = {m: x for m, x in medios.items() if x[0] in elegida}
    canciones = defaultdict(list)
    for c in filas(carpeta, "track"):           # 60 millones: se queda con las de la edición elegida (sin lo escondido antes de la primera ni los datos del CD)
        if c[3] in medios and c[4] != "0" and c[11] != "t":
            r, disco = medios[c[3]]
            canciones[r].append((disco, int(c[4]), _texto(c[6]), round(int(c[8]) / 1000) if c[8] != "\\N" else None, c[2]))
    grabadas = {x[4] for v in canciones.values() for x in v}
    grabadas = {c[0]: c[1] for c in filas(carpeta, "recording") if c[0] in grabadas}      # su identificador: con él se piden sus escuchas a ListenBrainz (N9.672)

    enlaces = defaultdict(list)
    for c in filas(carpeta, "l_release_url"):
        if c[2] in ediciones:
            enlaces[ediciones[c[2]]["rg"]].append((int(c[2]), int(c[0]), c[3]))
    usados = {u for v in enlaces.values() for _, _, u in v}
    urls = {c[0]: _texto(c[2]) for c in filas(carpeta, "url") if c[0] in usados}

    tipos = {c[0]: c[6] for c in filas(carpeta, "link_type") if c[4] == "artist" and c[5] == "release" and c[6] in ROLES_CREDITOS}
    rel = defaultdict(list)
    for c in filas(carpeta, "l_artist_release"):
        if c[3] in elegida:
            rel[c[3]].append((int(c[0]), c[1], c[2]))
    usados = {x[1] for v in rel.values() for x in v}
    clase = {c[0]: tipos[c[1]] for c in filas(carpeta, "link") if c[0] in usados and c[1] in tipos}
    nombres_attr = {c[0]: _texto(c[5]) for c in filas(carpeta, "link_attribute_type")}
    attrs = defaultdict(list)
    for c in filas(carpeta, "link_attribute"):
        if c[0] in clase:
            attrs[c[0]].append(nombres_attr.get(c[1]))
    usados = {x[2] for v in rel.values() for x in v if x[1] in clase}
    artistas = {c[0]: (c[1], _texto(c[2])) for c in filas(carpeta, "artist") if c[0] in usados}

    con_portada = {ediciones[r]["rg"] for r in con_portada}
    for r, g in elegida.items():
        e, gid = ediciones[r], grupos[g]
        idioma = Counter(ediciones[x]["idioma"] for x in sorted(por_grupo[g], key=int) if ediciones[x]["idioma"]).most_common(1)
        enl: dict[str, str] = {}
        for _, _, u in sorted(enlaces.get(g, [])):
            if u in urls:
                enl.setdefault(servicio_de(urls[u]), urls[u])
        relaciones = [{"type": clase[lk], "artist": dict(zip(("id", "name"), artistas[a])), "attributes": sorted(x for x in attrs.get(lk, []) if x)}
                      for _, lk, a in sorted(rel.get(r, [])) if lk in clase and a in artistas]
        yield gid, {"release": e["id"], "fecha_release": e["fecha"], "pais": e["pais"], "idioma": idioma[0][0] if idioma else None,
                    "sellos": [sellos[s] for _, s in sorted(suyos.get(r, [])) if s in sellos], "pistas": e["pistas"] or None, "enlaces": enl,
                    "creditos": creditos_de(relaciones), "portada": imagenes.url("cover_art_archive", gid) if g in con_portada else None,
                    "portada_digital": digital.get(g), "portada_varias": varias.get(g), "canciones": [[*x[2:4], grabadas.get(x[4])] for x in sorted(canciones.pop(r, []), key=lambda x: x[:2])]}


def generos(carpeta: str) -> list[str]:
    """Los nombres de género de MusicBrainz, con sus otros nombres (CC0)."""
    return sorted({_texto(c[2]).strip().lower() for t in ("genre", "genre_alias") for c in filas(carpeta, t)})


def generos_de_la_copia(config: dict) -> set[str]:
    """Los de la copia mensual ya instalada: con ellos, un género que MusicBrainz añada se reconoce sin tocar data/generos_musicbrainz.txt. Sin copia, ninguno."""
    d = Detalles.abrir(ruta((config.get("rutas") or {}).get("indice_detalles_mb") or "") or None)
    return {normalizar(x) for x in d.generos()} if d else set()


def escribir(detalles, destino: str, volcado: str, minimo: int = 1, nombres_genero: list[str] = ()) -> int:
    """El índice (SQLite: se consulta en disco, sin cargarlo en memoria). Se escribe aparte y solo sustituye al anterior si salió entero."""
    tmp = destino + ".nuevo"
    if os.path.exists(tmp):
        os.remove(tmp)
    os.makedirs(os.path.dirname(destino) or ".", exist_ok=True)
    db = sqlite3.connect(tmp)
    with db:
        db.execute("PRAGMA journal_mode=OFF")
        db.execute("CREATE TABLE detalle (rg BLOB PRIMARY KEY, v BLOB) WITHOUT ROWID")
        db.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)")
        db.execute("CREATE TABLE canciones (rg BLOB PRIMARY KEY, v BLOB) WITHOUT ROWID")       # aparte: `de` se guarda en la caché de MusicBrainz y ahí sobran
        db.execute("CREATE TABLE portada_digital (rg TEXT PRIMARY KEY, edicion TEXT) WITHOUT ROWID")
        db.execute("CREATE TABLE portada_varias (rg TEXT PRIMARY KEY, ediciones TEXT) WITHOUT ROWID")
        paquete = lambda x: zlib.compress(json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode(), 9)
        for g, d in detalles:
            clave = bytes.fromhex(g.replace("-", ""))
            db.execute("INSERT INTO detalle VALUES (?, ?)", (clave, paquete({k: v for k, v in d.items() if v and k not in ("canciones", "portada_digital", "portada_varias")})))
            if d.get("portada_digital"):
                db.execute("INSERT INTO portada_digital VALUES (?, ?)", (g, d["portada_digital"]))
            if d.get("portada_varias"):
                db.execute("INSERT INTO portada_varias VALUES (?, ?)", (g, " ".join(d["portada_varias"])))
            if d.get("canciones"):
                db.execute("INSERT INTO canciones VALUES (?, ?)", (clave, paquete(d["canciones"])))
        db.execute("CREATE TABLE genero (n TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO genero VALUES (?)", ((x,) for x in nombres_genero))
        n = db.execute("SELECT count(*) FROM detalle").fetchone()[0]
        db.executemany("INSERT INTO meta VALUES (?, ?)", (("volcado", volcado), ("formato", str(FORMATO)), ("discos", str(n))))
    db.close()
    if n < minimo:
        os.remove(tmp)
        raise ValueError(f"detalles: solo {n} discos (mínimo {minimo}): no se sustituye el índice anterior")
    os.replace(tmp, destino)
    return n


class Detalles:
    """El índice, para consultar. `de(rg)` da lo mismo que preguntaría la API, o None si ese disco no está en la copia."""

    VACIO = {"release": None, "fecha_release": None, "pais": None, "idioma": None, "sellos": [], "pistas": None, "enlaces": {}, "creditos": [], "portada": None}

    def __init__(self, camino: str):
        import threading
        self._db = sqlite3.connect(f"file:{camino}?mode=ro", uri=True, check_same_thread=False)
        self._candado = threading.Lock()
        meta = dict(self._db.execute("SELECT k, v FROM meta"))
        if int(meta.get("formato", 0)) != FORMATO:
            raise ValueError(f"índice de detalles de otro formato ({meta.get('formato')})")
        self.volcado, self.discos = meta["volcado"], int(meta["discos"])
        self.tablas = {f[0] for f in self._db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}

    @classmethod
    def abrir(cls, camino: str | None) -> "Detalles | None":
        if not camino or not os.path.exists(camino):
            return None
        try:
            return cls(camino)
        except (sqlite3.Error, ValueError, KeyError) as e:
            print(f"  (índice de detalles no usable: {type(e).__name__}: {e})", flush=True)
            return None

    def _leer(self, tabla: str, rg: str):
        try:
            clave = bytes.fromhex(rg.replace("-", ""))
        except ValueError:
            return None
        with self._candado:
            f = self._db.execute(f"SELECT v FROM {tabla} WHERE rg = ?", (clave,)).fetchone()
        return json.loads(zlib.decompress(f[0])) if f else None

    def de(self, rg: str) -> dict | None:
        v = self._leer("detalle", rg)
        return None if v is None else {**{k: type(x)() if isinstance(x, (list, dict)) else x for k, x in self.VACIO.items()}, **v}

    def canciones(self, rg: str) -> list[dict]:
        """[{"t": título, "s": segundos o None}] de la edición elegida; vacía si no las dice o si el índice es de antes de guardarlas."""
        return [{"t": x[0], "s": x[1]} for x in self._leer("canciones", rg) or []] if "canciones" in self.tablas else []

    def grabaciones(self, rg: str) -> list[str | None]:
        """El identificador de MusicBrainz de cada una de `canciones(rg)`, en el mismo orden; vacía si el índice es de antes de guardarlos."""
        x = (self._leer("canciones", rg) or []) if "canciones" in self.tablas else []
        return [c[2] for c in x] if x and len(x[0]) > 2 else []

    def portadas_digitales(self) -> dict[str, str]:
        """{disco: edición digital de la que coger la portada}, solo de los que también la tienen de una edición física; vacío si el índice es de antes."""
        return dict(self._db.execute("SELECT rg, edicion FROM portada_digital")) if "portada_digital" in self.tablas else {}

    def portadas_varias(self) -> dict[str, str]:
        """{disco: sus ediciones con foto, separadas por espacios}, solo si hay más de una; vacío si el índice es de antes."""
        return dict(self._db.execute("SELECT rg, ediciones FROM portada_varias")) if "portada_varias" in self.tablas else {}

    def generos(self) -> list[str]:
        return [f[0] for f in self._db.execute("SELECT n FROM genero")] if "genero" in self.tablas else []


def bajar(nav, url: str, tablas, carpeta: str) -> None:
    """Descomprime al vuelo y guarda solo esas tablas. `lbzip2` usa todos los núcleos (7 min para 8 GB; con `bzip2`, uno solo, unas cuatro veces más)."""
    r = nav.flujo(url)
    descomprimir = subprocess.Popen([shutil.which("lbzip2") or "bzip2", "-dc"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    sacar = subprocess.Popen(["tar", "x", "-C", carpeta, "--strip-components=1", *(f"mbdump/{t}" for t in tablas)], stdin=descomprimir.stdout)
    descomprimir.stdout.close()
    try:
        shutil.copyfileobj(r.raw, descomprimir.stdin, 1 << 20)
    finally:
        r.close()
        descomprimir.stdin.close()
        fin = (sacar.wait(), descomprimir.wait())
    if any(fin):
        raise OSError(f"{url}: descarga o descompresión incompleta (tar {fin[0]}, bzip2 {fin[1]})")


def gids_del_indice(camino: str) -> set[str]:
    """Los discos del índice semanal (`volcado_mb`): álbumes y EP desde `volcados.desde_anio`."""
    with gzip.open(camino, "rt", encoding="utf-8") as f:
        return {json.loads(ln)["id"] for ln in f if ln.strip()}


def main(args: list[str]) -> int:
    config = cargar_config()
    c = config["volcados"]["detalles"]
    ultima = lambda nav: nav.get(c["base"] + "LATEST", usar_cache=False).texto.strip()
    if args[:1] == ["ultimo"]:
        from .http import Navegador
        print(ultima(Navegador(config, RAIZ)))
        return 0
    destino, t = ruta(config["rutas"]["indice_detalles_mb"]), time.time()
    gids = gids_del_indice(ruta(config["enriquecimiento"]["musicbrainz_indice"]))
    carpeta = next((a.split("=", 1)[1] for a in args if a.startswith("--carpeta=")), None)
    if carpeta:
        n = escribir(leer(carpeta, gids), destino, "local", int(c.get("minimo", 1)), generos(carpeta))
    else:
        from .http import Navegador
        nav = Navegador(config, RAIZ)
        ultimo = ultima(nav)
        with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as tmp:
            bajar(nav, f"{c['base']}{ultimo}/mbdump-cover-art-archive.tar.bz2", TABLAS_PORTADA, tmp)
            bajar(nav, f"{c['base']}{ultimo}/mbdump.tar.bz2", TABLAS, tmp)
            peso = sum(e.stat().st_size for e in os.scandir(tmp) if e.is_file())
            print(f"tablas sacadas en {time.time() - t:.0f} s: {peso / 1e9:.1f} GB; quedan libres {shutil.disk_usage(tmp).free / 1e9:.0f} GB", flush=True)
            n = escribir(leer(tmp, gids), destino, ultimo, int(c.get("minimo", 1)), generos(tmp))
    print(f"Detalles listos: {n} de {len(gids)} discos, {os.path.getsize(destino) / 1e6:.0f} MB, {time.time() - t:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
