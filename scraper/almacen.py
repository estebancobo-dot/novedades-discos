"""N9.102-P2: almacén de datos en un solo fichero SQLite (solo `sqlite3` de la biblioteca estándar).

Sustituye, poco a poco, a los JSON grandes que hoy viajan por git. Esta primera versión NO está conectada a las fases (eso es P3+):
solo da la capa de acceso y los contratos de cada fase.

- Apertura: `with abrir() as a:`; modo WAL, claves y transacciones explícitas. Ruta por defecto: `rutas.almacen` de la
  configuración o `data/novedades.db`.
- Esquema versionado con `PRAGMA user_version`; las migraciones son funciones numeradas (`MIGRACIONES`, una por versión) que se aplican
  en orden y cada una dentro de su transacción: un corte deja la versión anterior intacta.
- `cache(ns, clave, valor, creado, caduca)`: clave-valor con caducidad (valor = JSON).
- `disco`, `candidato`, `descartado`: una fila por registro con el JSON entero (de momento) y su posición, para exportar con el mismo
  orden. `clave` es el `id` si lo hay (no es única: hay un candidato sin id).
- Escritura por lotes y atómica: `reemplazar` y `anadir` van en una sola transacción; si algo falla a mitad no queda nada a medias.
- `exportar_json` escribe el JSON como lo escribe hoy el proyecto (`ensure_ascii=False, indent=1`), a un temporal y con `os.replace`.
- Contratos por fase (`data/contratos.yaml`): `exigir(fase)` antes de ejecutarla y `verificar(fase)` después.
"""
from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import time
from typing import Callable, Iterable

from scraper.config import cargar_config, cargar_yaml, ruta

TABLAS = ("disco", "candidato", "descartado")
LOTE = 5000


class ContratoIncumplido(RuntimeError):
    def __init__(self, fase: str, momento: str, faltan: list[str]):
        self.fase, self.momento, self.faltan = fase, momento, faltan
        super().__init__(f"contrato de la fase «{fase}» incumplido ({momento}): {'; '.join(faltan)}")


# ---------------------------------------------------------------- migraciones (una por versión; nunca se editan las ya publicadas)
def _m1(c: sqlite3.Connection) -> None:
    for t in TABLAS:
        c.execute(f"CREATE TABLE {t} (pos INTEGER PRIMARY KEY, clave TEXT, json TEXT NOT NULL)")
        c.execute(f"CREATE INDEX {t}_clave ON {t}(clave)")
    c.execute("CREATE TABLE cache (ns TEXT NOT NULL, clave TEXT NOT NULL, valor TEXT NOT NULL, creado REAL NOT NULL, "
              "caduca REAL, PRIMARY KEY (ns, clave)) WITHOUT ROWID")
    c.execute("CREATE INDEX cache_caduca ON cache(caduca)")
    c.execute("CREATE TABLE meta (clave TEXT PRIMARY KEY, valor TEXT NOT NULL) WITHOUT ROWID")


MIGRACIONES: list[Callable[[sqlite3.Connection], None]] = [_m1]
VERSION = len(MIGRACIONES)


def ruta_por_defecto() -> str:
    try:
        return ruta((cargar_config().get("rutas") or {}).get("almacen") or "data/novedades.db")
    except Exception:   # sin config (p. ej. pruebas sobre otra raíz)
        return ruta("data/novedades.db")


def abrir(path: str | None = None, *, crear: bool = True) -> "Almacen":
    return Almacen(path or ruta_por_defecto(), crear=crear)


def _clave(d) -> str:
    return str(d.get("id") or "") if isinstance(d, dict) else ""


def _dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


class Almacen:
    def __init__(self, path: str, crear: bool = True):
        self.path = path
        if path != ":memory:":
            if not crear and not os.path.exists(path):
                raise FileNotFoundError(path)
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.c = sqlite3.connect(path, isolation_level=None, timeout=30)   # transacciones a mano (BEGIN/COMMIT)
        self.c.execute("PRAGMA journal_mode=WAL")
        self.c.execute("PRAGMA synchronous=NORMAL")
        self.migrar()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.cerrar()

    def cerrar(self) -> None:
        try:
            self.c.close()
        except sqlite3.Error:
            pass

    # ---- esquema
    @property
    def version(self) -> int:
        return self.c.execute("PRAGMA user_version").fetchone()[0]

    def migrar(self) -> int:
        v = self.version
        if v > VERSION:
            raise RuntimeError(f"el almacén es de una versión más nueva ({v}) que este código ({VERSION})")
        for n in range(v, VERSION):
            self.c.execute("BEGIN IMMEDIATE")
            try:
                MIGRACIONES[n](self.c)
                self.c.execute(f"PRAGMA user_version={n + 1}")   # dentro de la misma transacción: o todo o nada
                self.c.execute("COMMIT")
            except BaseException:
                self.c.execute("ROLLBACK")
                raise
        return self.version

    def _tx(self):
        return _Tx(self.c)

    # ---- tablas de registros
    def _tabla(self, t: str) -> str:
        if t not in TABLAS:
            raise ValueError(f"tabla desconocida: {t} (valen {TABLAS})")
        return t

    def contar(self, t: str) -> int:
        return self.c.execute(f"SELECT COUNT(*) FROM {self._tabla(t)}").fetchone()[0]

    def leer(self, t: str) -> list:
        return [json.loads(j) for (j,) in self.c.execute(f"SELECT json FROM {self._tabla(t)} ORDER BY pos")]

    def buscar(self, t: str, clave: str) -> list:
        return [json.loads(j) for (j,) in self.c.execute(f"SELECT json FROM {self._tabla(t)} WHERE clave=? ORDER BY pos", (clave,))]

    def _insertar(self, t: str, filas: Iterable, inicio: int) -> int:
        n = inicio
        buf = []
        for d in filas:
            buf.append((n, _clave(d), _dumps(d)))
            n += 1
            if len(buf) >= LOTE:
                self.c.executemany(f"INSERT INTO {t}(pos,clave,json) VALUES (?,?,?)", buf)
                buf = []
        if buf:
            self.c.executemany(f"INSERT INTO {t}(pos,clave,json) VALUES (?,?,?)", buf)
        return n - inicio

    def reemplazar(self, t: str, filas: Iterable) -> int:
        """Sustituye toda la tabla por `filas`, en una transacción: un fallo o un corte deja la tabla como estaba."""
        self._tabla(t)
        with self._tx():
            self.c.execute(f"DELETE FROM {t}")
            return self._insertar(t, filas, 0)

    def anadir(self, t: str, filas: Iterable) -> int:
        """Añade al final, en una sola transacción."""
        self._tabla(t)
        with self._tx():
            ult = self.c.execute(f"SELECT COALESCE(MAX(pos),-1) FROM {t}").fetchone()[0]
            return self._insertar(t, filas, ult + 1)

    def importar_json(self, t: str, path: str) -> int:
        with open(path, encoding="utf-8") as f:
            datos = json.load(f)
        if isinstance(datos, dict) and "discos" in datos:
            datos = datos["discos"]
        return self.reemplazar(t, datos)

    def exportar_json(self, t: str, path: str, **kw) -> str:
        """Escribe la tabla como JSON (lista) igual que el proyecto: ensure_ascii=False, indent=1. Atómico. Devuelve la ruta."""
        kw.setdefault("ensure_ascii", False)
        kw.setdefault("indent", 1)
        return _escribir_atomico(path, json.dumps(self.leer(t), **kw))

    # ---- caché clave-valor con caducidad
    def cache_poner(self, ns: str, clave: str, valor, ttl: float | None = None) -> None:
        self.cache_poner_muchos(ns, [(clave, valor)], ttl)

    def cache_poner_muchos(self, ns: str, pares: Iterable, ttl: float | None = None) -> int:
        ahora = time.time()
        caduca = ahora + ttl if ttl is not None else None
        n = 0
        with self._tx():
            buf = []
            for k, v in (pares.items() if isinstance(pares, dict) else pares):
                buf.append((ns, k, _dumps(v), ahora, caduca))
                n += 1
                if len(buf) >= LOTE:
                    self.c.executemany("INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?)", buf)
                    buf = []
            if buf:
                self.c.executemany("INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?)", buf)
        return n

    def cache_leer(self, ns: str, clave: str, defecto=None, ahora: float | None = None):
        r = self.c.execute("SELECT valor, caduca FROM cache WHERE ns=? AND clave=?", (ns, clave)).fetchone()
        if r is None or (r[1] is not None and r[1] <= (time.time() if ahora is None else ahora)):
            return defecto
        return json.loads(r[0])

    def cache_todo(self, ns: str, ahora: float | None = None) -> dict:
        t = time.time() if ahora is None else ahora
        return {k: json.loads(v) for k, v in self.c.execute(
            "SELECT clave, valor FROM cache WHERE ns=? AND (caduca IS NULL OR caduca>?)", (ns, t))}

    def cache_contar(self, ns: str, ahora: float | None = None) -> int:
        t = time.time() if ahora is None else ahora
        return self.c.execute("SELECT COUNT(*) FROM cache WHERE ns=? AND (caduca IS NULL OR caduca>?)", (ns, t)).fetchone()[0]

    def cache_purgar(self, ahora: float | None = None) -> int:
        with self._tx():
            return self.c.execute("DELETE FROM cache WHERE caduca IS NOT NULL AND caduca<=?",
                                  (time.time() if ahora is None else ahora,)).rowcount

    def meta(self, clave: str, valor: str | None = None):
        if valor is None:
            r = self.c.execute("SELECT valor FROM meta WHERE clave=?", (clave,)).fetchone()
            return r[0] if r else None
        with self._tx():
            self.c.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (clave, valor))

    # ---- contratos por fase
    def _presente(self, elemento: str) -> bool:
        tipo, _, nombre = elemento.partition(":")
        if tipo == "tabla":
            return self.contar(nombre) > 0
        if tipo == "cache":
            return self.cache_contar(nombre) > 0
        raise ValueError(f"elemento de contrato desconocido: {elemento!r} (usa tabla:<nombre> o cache:<espacio>)")

    def _contrato(self, fase: str) -> dict:
        fases = (cargar_yaml("data/contratos.yaml") or {}).get("fases") or {}
        if fase not in fases:
            raise KeyError(f"la fase «{fase}» no tiene contrato en data/contratos.yaml")
        return fases[fase] or {}

    def exigir(self, fase: str) -> None:
        """Antes de ejecutar la fase: todo lo que `lee` debe estar en el almacén y no vacío. Si no, ContratoIncumplido."""
        faltan = [e for e in self._contrato(fase).get("lee") or [] if not self._presente(e)]
        if faltan:
            raise ContratoIncumplido(fase, "antes", faltan)

    def verificar(self, fase: str) -> None:
        """Después de la fase: todo lo que `escribe` debe haber quedado en el almacén y no vacío."""
        faltan = [e for e in self._contrato(fase).get("escribe") or [] if not self._presente(e)]
        if faltan:
            raise ContratoIncumplido(fase, "después", faltan)


def exigir(fase: str, path: str | None = None) -> None:
    with abrir(path) as a:
        a.exigir(fase)


def verificar(fase: str, path: str | None = None) -> None:
    with abrir(path) as a:
        a.verificar(fase)


class _Tx:
    def __init__(self, c):
        self.c = c

    def __enter__(self):
        self.c.execute("BEGIN IMMEDIATE")

    def __exit__(self, tipo, *a):
        self.c.execute("ROLLBACK" if tipo else "COMMIT")
        return False


def _escribir_atomico(path: str, texto: str) -> str:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return path
