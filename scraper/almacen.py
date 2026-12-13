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

import hashlib
import json
import os
import sqlite3
import tempfile
import threading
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


SIN_FECHA = "sin-fecha"


def mes_de(d) -> str:
    """Mes de un registro (`AAAA-MM` de su `fecha`) o `sin-fecha`: la misma regla con la que se partían los candidatos en trozos."""
    f = str((d.get("fecha") if isinstance(d, dict) else "") or "")
    return f[:7] if len(f) >= 7 and f[4] == "-" and f[:4].isdigit() and f[5:7].isdigit() else SIN_FECHA


def _m2(c: sqlite3.Connection) -> None:
    """N9.102-P4: columna `mes` para leer y reescribir solo un mes de candidatos (y poder consultar discos por mes)."""
    for t in TABLAS:
        c.execute(f"ALTER TABLE {t} ADD COLUMN mes TEXT")
        c.execute(f"CREATE INDEX {t}_mes ON {t}(mes)")
        c.executemany(f"UPDATE {t} SET mes=? WHERE pos=?", [(mes_de(json.loads(j)), p) for p, j in c.execute(f"SELECT pos, json FROM {t}").fetchall()])


MIGRACIONES: list[Callable[[sqlite3.Connection], None]] = [_m1, _m2]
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


def _dumps(x, default=None) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=default)


class Almacen:
    def __init__(self, path: str, crear: bool = True):
        self.path = path
        if path != ":memory:":
            if not crear and not os.path.exists(path):
                raise FileNotFoundError(path)
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        # P3: varios hilos comparten la conexión (Navegador con 8 hilos); `cerrojo` serializa cada transacción y cada lectura
        self.cerrojo = threading.RLock()
        self.c = sqlite3.connect(path, isolation_level=None, timeout=30, check_same_thread=False)   # transacciones a mano (BEGIN/COMMIT)
        self.c.execute("PRAGMA journal_mode=WAL")
        self.c.execute("PRAGMA synchronous=NORMAL")
        self.migrar()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.cerrar()

    def cerrar(self) -> None:
        with self.cerrojo:
            try:
                self.c.execute("PRAGMA wal_checkpoint(TRUNCATE)")      # el fichero principal queda completo (se puede copiar solo)
            except sqlite3.Error:
                pass
            try:
                self.c.close()
            except sqlite3.Error:
                pass

    def checkpoint(self, modo: str = "TRUNCATE") -> None:
        """Pasa el WAL al fichero principal: después de esto el `.db` por sí solo tiene todo lo confirmado (para copiarlo o subirlo)."""
        if modo not in ("PASSIVE", "FULL", "RESTART", "TRUNCATE"):
            raise ValueError(modo)
        with self.cerrojo:
            self.c.execute(f"PRAGMA wal_checkpoint({modo})")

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
        return _Tx(self.c, self.cerrojo)

    # ---- tablas de registros
    def _tabla(self, t: str) -> str:
        if t not in TABLAS:
            raise ValueError(f"tabla desconocida: {t} (valen {TABLAS})")
        return t

    def contar(self, t: str) -> int:
        return self.c.execute(f"SELECT COUNT(*) FROM {self._tabla(t)}").fetchone()[0]

    def leer(self, t: str, por_mes: bool = False) -> list:
        """Todos los registros en orden de posición; con `por_mes`, por mes y dentro del mes por posición (como los trozos de candidatos)."""
        orden = "mes, pos" if por_mes else "pos"
        with self.cerrojo:
            filas = self.c.execute(f"SELECT json FROM {self._tabla(t)} ORDER BY {orden}").fetchall()
        return [json.loads(j) for (j,) in filas]

    def leer_mes(self, t: str, mes: str) -> list:
        with self.cerrojo:
            filas = self.c.execute(f"SELECT json FROM {self._tabla(t)} WHERE mes=? ORDER BY pos", (mes,)).fetchall()
        return [json.loads(j) for (j,) in filas]

    def meses(self, t: str) -> dict:
        """{mes: nº de registros}"""
        with self.cerrojo:
            return dict(self.c.execute(f"SELECT mes, COUNT(*) FROM {self._tabla(t)} GROUP BY mes ORDER BY mes").fetchall())

    def huella(self, t: str, por_mes: bool = False) -> str:
        """Resumen del contenido de la tabla (sha1 de los JSON en orden); '' si está vacía."""
        orden = "mes, pos" if por_mes else "pos"
        h, n = hashlib.sha1(), 0
        with self.cerrojo:
            for (j,) in self.c.execute(f"SELECT json FROM {self._tabla(t)} ORDER BY {orden}"):
                h.update(j.encode("utf-8"))
                h.update(b"\n")
                n += 1
        return h.hexdigest() if n else ""

    def buscar(self, t: str, clave: str) -> list:
        return [json.loads(j) for (j,) in self.c.execute(f"SELECT json FROM {self._tabla(t)} WHERE clave=? ORDER BY pos", (clave,))]

    def _insertar(self, t: str, filas: Iterable, inicio: int, default=None) -> int:
        n = inicio
        buf = []
        for d in filas:
            buf.append((n, _clave(d), mes_de(d), _dumps(d, default)))
            n += 1
            if len(buf) >= LOTE:
                self.c.executemany(f"INSERT INTO {t}(pos,clave,mes,json) VALUES (?,?,?,?)", buf)
                buf = []
        if buf:
            self.c.executemany(f"INSERT INTO {t}(pos,clave,mes,json) VALUES (?,?,?,?)", buf)
        return n - inicio

    def reemplazar(self, t: str, filas: Iterable, default=None) -> int:
        """Sustituye toda la tabla por `filas`, en una transacción: un fallo o un corte deja la tabla como estaba."""
        self._tabla(t)
        with self._tx():
            self.c.execute(f"DELETE FROM {t}")
            return self._insertar(t, filas, 0, default)

    def anadir(self, t: str, filas: Iterable, default=None) -> int:
        """Añade al final, en una sola transacción."""
        self._tabla(t)
        with self._tx():
            ult = self.c.execute(f"SELECT COALESCE(MAX(pos),-1) FROM {t}").fetchone()[0]
            return self._insertar(t, filas, ult + 1, default)

    def vaciar(self, t: str, meta: dict | None = None) -> None:
        self._tabla(t)
        with self._tx():
            self.c.execute(f"DELETE FROM {t}")
            self._poner_meta(meta)

    def _poner_meta(self, meta: dict | None) -> None:
        for k, v in (meta or {}).items():
            self.c.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, str(v)))

    def sincronizar(self, t: str, filas: Iterable, default=None, por_mes: bool = False, meta: dict | None = None) -> dict:
        """N9.102-P4: deja la tabla igual a `filas` TOCANDO SOLO LO QUE CAMBIA, todo en una transacción (con `meta`, que se guarda en la
        misma: o todo o nada). Un corte a mitad deja la tabla como estaba.
        - `por_mes=True` (candidatos): se compara mes a mes y solo se reescriben los meses distintos; el orden de lectura es mes y posición.
        - si no: se compara posición a posición (discos, descartados: el orden de la lista es el del fichero) y solo se escriben las distintas.
        Devuelve {"filas": total, "cambiadas": filas escritas, "meses_tocados": [...]}."""
        self._tabla(t)
        nuevas = [(_clave(d), mes_de(d), _dumps(d, default)) for d in filas]
        with self._tx():
            if por_mes:
                por = {}
                for clave, mes, j in nuevas:
                    por.setdefault(mes, []).append((clave, j))
                viejos = {}
                for mes, j in self.c.execute(f"SELECT mes, json FROM {t} ORDER BY pos"):
                    viejos.setdefault(mes, []).append(j)
                tocados, cambiadas = [], 0
                sig = self.c.execute(f"SELECT COALESCE(MAX(pos),-1) FROM {t}").fetchone()[0] + 1
                for mes in sorted(set(por) | set(viejos), key=lambda m: (m is None, m)):
                    nuevo = por.get(mes)
                    if nuevo is not None and [j for _, j in nuevo] == viejos.get(mes):
                        continue
                    self.c.execute(f"DELETE FROM {t} WHERE mes IS ?", (mes,))
                    tocados.append(mes)
                    if nuevo:
                        self.c.executemany(f"INSERT INTO {t}(pos,clave,mes,json) VALUES (?,?,?,?)",
                                           [(sig + i, c, mes, j) for i, (c, j) in enumerate(nuevo)])
                        sig += len(nuevo)
                        cambiadas += len(nuevo)
            else:
                viejos = dict(self.c.execute(f"SELECT pos, json FROM {t}").fetchall())
                cambios = [(i, c, m, j) for i, (c, m, j) in enumerate(nuevas) if viejos.get(i) != j]
                for k in range(0, len(cambios), LOTE):
                    self.c.executemany(f"INSERT OR REPLACE INTO {t}(pos,clave,mes,json) VALUES (?,?,?,?)", cambios[k:k + LOTE])
                self.c.execute(f"DELETE FROM {t} WHERE pos>=?", (len(nuevas),))
                tocados, cambiadas = [], len(cambios)
            self._poner_meta(meta)
        return {"filas": len(nuevas), "cambiadas": cambiadas, "meses_tocados": tocados}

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

    def cache_poner_muchos(self, ns: str, pares: Iterable, ttl: float | None = None, ignorar_existentes: bool = False) -> int:
        """Pone varias entradas en una transacción. `ignorar_existentes`: no pisa las que ya están (importar una caché antigua)."""
        orden = "INSERT OR IGNORE" if ignorar_existentes else "INSERT OR REPLACE"
        ahora = time.time()
        caduca = ahora + ttl if ttl is not None else None
        n = 0
        with self._tx():
            buf = []
            for k, v in (pares.items() if isinstance(pares, dict) else pares):
                buf.append((ns, k, _dumps(v), ahora, caduca))
                n += 1
                if len(buf) >= LOTE:
                    self.c.executemany(f"{orden} INTO cache VALUES (?,?,?,?,?)", buf)
                    buf = []
            if buf:
                self.c.executemany(f"{orden} INTO cache VALUES (?,?,?,?,?)", buf)
        return n

    def cache_leer(self, ns: str, clave: str, defecto=None, ahora: float | None = None):
        with self.cerrojo:
            r = self.c.execute("SELECT valor, caduca FROM cache WHERE ns=? AND clave=?", (ns, clave)).fetchone()
        if r is None or (r[1] is not None and r[1] <= (time.time() if ahora is None else ahora)):
            return defecto
        return json.loads(r[0])

    def cache_todo(self, ns: str, ahora: float | None = None) -> dict:
        t = time.time() if ahora is None else ahora
        with self.cerrojo:
            filas = self.c.execute("SELECT clave, valor FROM cache WHERE ns=? AND (caduca IS NULL OR caduca>?)", (ns, t)).fetchall()
        return {k: json.loads(v) for k, v in filas}

    def cache_borrar(self, ns: str, clave: str) -> None:
        with self._tx():
            self.c.execute("DELETE FROM cache WHERE ns=? AND clave=?", (ns, clave))

    def cache_contar(self, ns: str, ahora: float | None = None) -> int:
        t = time.time() if ahora is None else ahora
        with self.cerrojo:
            return self.c.execute("SELECT COUNT(*) FROM cache WHERE ns=? AND (caduca IS NULL OR caduca>?)", (ns, t)).fetchone()[0]

    def cache_purgar(self, ahora: float | None = None) -> int:
        with self._tx():
            return self.c.execute("DELETE FROM cache WHERE caduca IS NOT NULL AND caduca<=?",
                                  (time.time() if ahora is None else ahora,)).rowcount

    def meta(self, clave: str, valor: str | None = None):
        if valor is None:
            with self.cerrojo:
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
        try:
            datos = cargar_yaml("data/contratos.yaml")
        except FileNotFoundError:           # raíz de pruebas sin copia: vale el contrato del código
            with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/contratos.yaml"), encoding="utf-8") as f:
                datos = __import__("yaml").safe_load(f)
        fases = (datos or {}).get("fases") or {}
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
    def __init__(self, c, cerrojo=None):
        self.c, self.cerrojo = c, cerrojo or threading.RLock()

    def __enter__(self):
        self.cerrojo.acquire()
        try:
            self.c.execute("BEGIN IMMEDIATE")
        except BaseException:
            self.cerrojo.release()
            raise

    def __exit__(self, tipo, *a):
        try:
            self.c.execute("ROLLBACK" if tipo else "COMMIT")
        finally:
            self.cerrojo.release()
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


# ---------------------------------------------------------------- N9.102-P3: almacén compartido por proceso y caducidad por servicio
_ABIERTOS: dict[str, Almacen] = {}
_CANDADO_ABIERTOS = threading.Lock()


def compartido(path: str, crear: bool = True, autocheckpoint: bool = True) -> "Almacen | None":
    """Una sola conexión por fichero y proceso (los hilos la comparten, con cerrojo). Con `crear=False` y sin fichero: None.
    `autocheckpoint=False`: el fichero principal solo cambia cuando el dueño llama a `checkpoint()` (así se puede copiar sin sorpresas)."""
    path = os.path.abspath(path)
    with _CANDADO_ABIERTOS:
        a = _ABIERTOS.get(path)
        if a is None:
            if not crear and not os.path.exists(path):
                return None
            a = Almacen(path)
            if not autocheckpoint:
                a.c.execute("PRAGMA wal_autocheckpoint=0")
            _ABIERTOS[path] = a
        return a


def checkpoint_todos() -> int:
    """Checkpoint de todos los almacenes abiertos en este proceso (parada ordenada de una fase). Devuelve cuántos."""
    n = 0
    for a in list(_ABIERTOS.values()):
        try:
            a.checkpoint()
            n += 1
        except sqlite3.Error:
            pass
    return n


def cerrar_todos() -> None:
    with _CANDADO_ABIERTOS:
        abiertos = list(_ABIERTOS.values())
        _ABIERTOS.clear()
    for a in abiertos:
        a.cerrar()


def checkpoint_fichero(path: str) -> bool:
    """Desde OTRO proceso (el orquestador antes de subir el fichero a git): pasa el WAL al principal. False si no hay fichero o está ocupado."""
    if not os.path.exists(path):
        return False
    try:
        c = sqlite3.connect(path, isolation_level=None, timeout=30)
        try:
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            c.close()
        return True
    except sqlite3.Error:
        return False


def activo(config: dict | None, cache: str) -> bool:
    """`almacen.activo` (interruptor) y `almacen.caches` (por defecto solo las dos cachés de P3: http y musicbrainz)."""
    a = (config or {}).get("almacen") or {}
    return bool(a.get("activo", True)) and cache in (a.get("caches") or ["http", "musicbrainz"])


def regla(config: dict | None, servicio: str) -> dict:
    """La regla de caducidad de un servicio (`caducidad:` en data/config.yaml). Una sola por servicio."""
    return dict(((config or {}).get("caducidad") or {}).get(servicio) or {})


def registrar_atexit() -> None:
    import atexit
    atexit.register(cerrar_todos)
