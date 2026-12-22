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
- `exportar_json` escribe el JSON como lo escribe hoy el proyecto (un registro por línea), a un temporal y con `os.replace`.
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
import zlib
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


# N9.106-B1: vocabulario cerrado de `estado` y forma de `fecha` que admiten los CHECK de la migración 3 (una migración publicada no se
# edita: si el vocabulario cambia, va otra migración). `desconocido` recoge lo que no es ninguno de los otros (y `metrica` lo cuenta).
ESTADOS = ("publicado", "proximamente", "descartado", "desconocido")
_CHECK_ESTADO = "estado IN (" + ",".join(f"'{e}'" for e in ESTADOS) + ")"
_CHECK_FECHA = ("(fecha = '' OR fecha GLOB '[0-9][0-9][0-9][0-9]' OR fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]' "
                "OR fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')")


def _texto(x) -> str:
    return x.strip() if isinstance(x, str) else ("" if x is None else str(x))


def columnas(d) -> tuple:
    """(clave, mes, artista, titulo, fecha, estado, familia) de un registro: lo que va a las columnas; el resto se queda en `json`.
    Tolerante a propósito: una fecha que no es AAAA[-MM[-DD]] queda como '' y un estado fuera de `ESTADOS` como `desconocido` (el JSON
    conserva el valor original y `metrica` cuenta los `desconocido`); así un dato raro no tumba una carga de horas."""
    if not isinstance(d, dict):
        d = {}
    fecha = _texto(d.get("fecha"))
    if not (len(fecha) in (4, 7, 10) and fecha[:4].isdigit() and (len(fecha) == 4 or (fecha[4] == "-" and fecha[5:7].isdigit()
            and (len(fecha) == 7 or (fecha[7] == "-" and fecha[8:10].isdigit()))))):
        fecha = ""
    estado = _texto(d.get("estado")) or "desconocido"
    fam = d.get("familia")
    if not fam:
        fs = d.get("familias")
        fam = fs[0] if isinstance(fs, list) and fs else ""
    return (_clave(d), mes_de(d), _texto(d.get("artista")), _texto(d.get("titulo")), fecha,
            estado if estado in ESTADOS else "desconocido", _texto(fam))


_COLS = "pos,clave,mes,artista,titulo,fecha,estado,familia,json"


def _m3(c: sqlite3.Connection) -> None:
    """N9.106-B1: tablas `STRICT` con columnas (clave, mes, artista, titulo, fecha, estado, familia) y CHECK de estado y fecha; `json` solo
    para el resto. Se recrean y se copian (SQLite no convierte una tabla a STRICT con ALTER). Exige SQLite >= 3.37."""
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise RuntimeError(f"hace falta SQLite >= 3.37 para tablas STRICT (hay {sqlite3.sqlite_version})")
    for t in TABLAS:
        filas = c.execute(f"SELECT pos, json FROM {t} ORDER BY pos").fetchall()
        c.execute(f"DROP TABLE {t}")
        c.execute(f"CREATE TABLE {t} (pos INTEGER PRIMARY KEY, clave TEXT NOT NULL, mes TEXT NOT NULL, artista TEXT NOT NULL, "
                  f"titulo TEXT NOT NULL, fecha TEXT NOT NULL CHECK {_CHECK_FECHA}, estado TEXT NOT NULL CHECK ({_CHECK_ESTADO}), "
                  f"familia TEXT NOT NULL, json TEXT NOT NULL) STRICT")
        c.execute(f"CREATE INDEX {t}_clave ON {t}(clave)")
        c.execute(f"CREATE INDEX {t}_mes ON {t}(mes)")
        c.executemany(f"INSERT INTO {t}({_COLS}) VALUES (?,?,?,?,?,?,?,?,?)",
                      [(p, *columnas(json.loads(j)), j) for p, j in filas])


def _m4(c: sqlite3.Connection) -> None:
    """N9.106-B4: `metrica` (una fila por ejecución, tipo y clave) para detectar regresiones de datos entre ejecuciones."""
    c.execute("CREATE TABLE metrica (ejecucion TEXT NOT NULL, tipo TEXT NOT NULL, clave TEXT NOT NULL, valor REAL NOT NULL, "
              "PRIMARY KEY (ejecucion, tipo, clave)) WITHOUT ROWID, STRICT")


def _m5(c: sqlite3.Connection) -> None:
    """N9.325: tabla genérica `entidad` (tipo, clave, mes, json) para entidades nuevas declaradas en data/entidades.yaml (p. ej. sellos). Solo AÑADE:
    no toca las tablas de discos. Una entidad que necesite columnas propias llegará con una migración numerada nueva."""
    c.execute("CREATE TABLE entidad (tipo TEXT NOT NULL, clave TEXT NOT NULL, mes TEXT NOT NULL, json TEXT NOT NULL, "
              "PRIMARY KEY (tipo, clave)) WITHOUT ROWID, STRICT")
    c.execute("CREATE INDEX entidad_mes ON entidad(tipo, mes)")


MIGRACIONES: list[Callable[[sqlite3.Connection], None]] = [_m1, _m2, _m3, _m4, _m5]
VERSION = len(MIGRACIONES)


def entidades_declaradas(rel: str = "data/entidades.yaml") -> dict:
    """N9.325: entidades declaradas (nombre → definición). Sin fichero, ninguna. Se exige que cada una tenga `clave` y `carpeta` y que no choque con las tablas fijas."""
    try:
        d = (cargar_yaml(rel) or {}).get("entidades") or {}
    except FileNotFoundError:
        return {}
    for n, e in d.items():
        if not isinstance(e, dict) or not e.get("clave") or not e.get("carpeta"):
            raise ValueError(f"entidad {n}: falta `clave` o `carpeta` en {rel}")
        if n in TABLAS:
            raise ValueError(f"entidad {n}: el nombre ya es una tabla del núcleo")
    return d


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


def _valor(v) -> str:
    """El JSON de una entrada de la caché, esté guardada como texto o comprimida (N9.487)."""
    return zlib.decompress(v).decode("utf-8") if isinstance(v, (bytes, memoryview)) else v


class Almacen:
    def __init__(self, path: str, crear: bool = True):
        self.path = path
        self.comprimir = False          # N9.487: solo la caché que va a git (MusicBrainz); la de páginas ya viaja comprimida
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

    # ---- entidades genéricas (N9.325)
    def _tipo_entidad(self, tipo: str, declaradas: dict | None = None) -> dict:
        d = entidades_declaradas() if declaradas is None else declaradas
        if tipo not in d:
            raise ValueError(f"entidad no declarada en data/entidades.yaml: {tipo} (valen {sorted(d)})")
        return d[tipo]

    def escribir_entidad(self, tipo: str, filas: Iterable, declaradas: dict | None = None) -> int:
        """Sustituye TODOS los registros del tipo por `filas` (una transacción: o todo o nada). La clave de cada registro es el campo
        que declara la entidad (`clave`); un registro sin clave o repetido es un error, no se guarda a medias. Devuelve cuántos guardó."""
        campo = self._tipo_entidad(tipo, declaradas).get("clave") or "id"
        vistos, nuevas = set(), []
        for f in filas:
            k = _texto(f.get(campo) if isinstance(f, dict) else None)
            if not k or k in vistos:
                raise ValueError(f"entidad {tipo}: registro sin «{campo}» o repetido ({k!r})")
            vistos.add(k)
            nuevas.append((tipo, k, mes_de(f), _dumps(f)))
        with self._tx():
            self.c.execute("DELETE FROM entidad WHERE tipo=?", (tipo,))
            self.c.executemany("INSERT INTO entidad(tipo, clave, mes, json) VALUES (?,?,?,?)", nuevas)
        return len(nuevas)

    def leer_entidad(self, tipo: str, declaradas: dict | None = None) -> list:
        self._tipo_entidad(tipo, declaradas)
        with self.cerrojo:
            filas = self.c.execute("SELECT json FROM entidad WHERE tipo=? ORDER BY clave", (tipo,)).fetchall()
        return [json.loads(j) for (j,) in filas]

    def contar_entidad(self, tipo: str) -> int:
        return self.c.execute("SELECT COUNT(*) FROM entidad WHERE tipo=?", (tipo,)).fetchone()[0]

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
            buf.append((n, *columnas(d), _dumps(d, default)))
            n += 1
            if len(buf) >= LOTE:
                self.c.executemany(f"INSERT INTO {t}({_COLS}) VALUES (?,?,?,?,?,?,?,?,?)", buf)
                buf = []
        if buf:
            self.c.executemany(f"INSERT INTO {t}({_COLS}) VALUES (?,?,?,?,?,?,?,?,?)", buf)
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
        nuevas = [(columnas(d), _dumps(d, default)) for d in filas]
        with self._tx():
            if por_mes:
                por = {}
                for cols, j in nuevas:
                    por.setdefault(cols[1], []).append((cols, j))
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
                        self.c.executemany(f"INSERT INTO {t}({_COLS}) VALUES (?,?,?,?,?,?,?,?,?)",
                                           [(sig + i, *cols, j) for i, (cols, j) in enumerate(nuevo)])
                        sig += len(nuevo)
                        cambiadas += len(nuevo)
            else:
                viejos = dict(self.c.execute(f"SELECT pos, json FROM {t}").fetchall())
                cambios = [(i, *cols, j) for i, (cols, j) in enumerate(nuevas) if viejos.get(i) != j]
                for k in range(0, len(cambios), LOTE):
                    self.c.executemany(f"INSERT OR REPLACE INTO {t}({_COLS}) VALUES (?,?,?,?,?,?,?,?,?)", cambios[k:k + LOTE])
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
        """Escribe la tabla como JSON (lista) igual que `datos_io`: un registro por línea (N9.487). Atómico. Devuelve la ruta."""
        if not kw:
            from .http import guardar_lineas
            guardar_lineas(path, self.leer(t))
            return path
        kw.setdefault("ensure_ascii", False)
        kw.setdefault("indent", 1)
        return _escribir_atomico(path, json.dumps(self.leer(t), **kw))

    # ---- caché clave-valor con caducidad
    def _empaquetar(self, texto: str):
        if not self.comprimir or len(texto) < 200:
            return texto
        z = zlib.compress(texto.encode("utf-8"), 9)
        return z if len(z) < len(texto) else texto

    def comprimir_cache(self) -> int:
        """N9.487: a partir de ahora los valores nuevos se guardan comprimidos y, la primera vez, también los que ya hay (con VACUUM: el
        fichero encoge de verdad). El 21-dic-2026 eran 37 MB de texto en un fichero de 81,5 MB, y GitHub rechaza los de más de 100."""
        self.comprimir = True
        if self.meta("cache_comprimida"):
            return 0
        n = 0
        with self._tx():
            filas = self.c.execute("SELECT ns, clave, valor FROM cache WHERE typeof(valor)='text'").fetchall()
            for ns, k, v in filas:
                z = self._empaquetar(v)
                if z is not v:
                    self.c.execute("UPDATE cache SET valor=? WHERE ns=? AND clave=?", (z, ns, k))
                    n += 1
            self.c.execute("INSERT OR REPLACE INTO meta VALUES ('cache_comprimida', 'zlib')")
        with self.cerrojo:
            try:
                self.c.execute("VACUUM")
            except sqlite3.Error as e:      # otro proceso lo tiene abierto: los datos ya están bien; el hueco se reutiliza
                print(f"(almacén: sin compactar: {e})", flush=True)
        return n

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
                buf.append((ns, k, self._empaquetar(_dumps(v)), ahora, caduca))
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
        return json.loads(_valor(r[0]))

    def cache_todo(self, ns: str, ahora: float | None = None) -> dict:
        t = time.time() if ahora is None else ahora
        with self.cerrojo:
            filas = self.c.execute("SELECT clave, valor FROM cache WHERE ns=? AND (caduca IS NULL OR caduca>?)", (ns, t)).fetchall()
        return {k: json.loads(_valor(v)) for k, v in filas}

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
        if tipo == "fichero":                       # N9.301: un fichero de data/ (lo sube el punto de control); no vive en el almacén
            return True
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


# ---------------------------------------------------------------- N9.106-B3: instantánea consistente e integridad
class IntegridadFallida(RuntimeError):
    pass


def comprobar_integridad(path: str) -> None:
    """`PRAGMA integrity_check` (y `foreign_key_check`) sobre un fichero ya cerrado o una copia. Lanza `IntegridadFallida` si no da «ok»."""
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
    try:
        r = [f[0] for f in c.execute("PRAGMA integrity_check").fetchall()]
        fk = c.execute("PRAGMA foreign_key_check").fetchall()
    except sqlite3.DatabaseError as e:      # fichero que no es SQLite o está dañado
        raise IntegridadFallida(f"{path}: {e}") from e
    finally:
        c.close()
    if r != ["ok"] or fk:
        raise IntegridadFallida(f"{path}: integrity_check={r[:5]} foreign_key_check={len(fk)} filas")


def instantanea(origen: Almacen, destino: str) -> str:
    """Copia consistente del almacén con `VACUUM INTO` (una sola lectura: ve la base tal como estaba al empezar aunque otro proceso escriba
    después) y `integrity_check` de la copia. Si falla, la copia se borra y se lanza `IntegridadFallida`: lo que no pasa no se sube.
    Escribe en un temporal y renombra, así `destino` nunca queda a medias. Devuelve `destino`."""
    tmp = destino + ".tmp"
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    try:
        with origen.cerrojo:
            origen.c.execute("VACUUM INTO ?", (tmp,))
        comprobar_integridad(tmp)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.replace(tmp, destino)
    return destino


def verificar_descarga(path: str) -> int:
    """Tras bajar el almacén de la Release: integridad y versión de esquema aceptable. Devuelve `user_version`; lanza si no sirve."""
    comprobar_integridad(path)
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        v = c.execute("PRAGMA user_version").fetchone()[0]
    finally:
        c.close()
    if v > VERSION:
        raise IntegridadFallida(f"{path}: esquema {v} más nuevo que el código ({VERSION})")
    return v


# ---------------------------------------------------------------- N9.106-B4: métricas por ejecución y regresión de datos
_CAMPOS_RELLENOS = ("artista", "titulo", "fecha", "familia", "portada", "sello", "pistas", "mbid", "tipo", "idioma")


def _vacio(x) -> bool:
    return x is None or x == "" or x == [] or x == {}


def _nombre_fuente(f) -> str:
    if isinstance(f, dict):
        return _texto(f.get("fuente") or f.get("id") or f.get("nombre"))
    return _texto(f)


def calcular_metricas(a: "Almacen") -> dict:
    """{(tipo, clave): valor} del almacén ahora: `filas` por tabla; `estado` (tabla|estado); `familia` (tabla|familia); `fuente`
    (tabla|fuente, de la lista `fuentes` de cada registro); `relleno` (tabla|campo: % de filas con el campo informado, 0–100)."""
    m: dict = {}
    for t in TABLAS:
        n = a.contar(t)
        m[("filas", t)] = float(n)
        for est, k in a.c.execute(f"SELECT estado, COUNT(*) FROM {t} GROUP BY estado"):
            m[("estado", f"{t}|{est}")] = float(k)
        for fam, k in a.c.execute(f"SELECT familia, COUNT(*) FROM {t} GROUP BY familia"):
            m[("familia", f"{t}|{fam or '(sin)'}")] = float(k)
        if not n:
            continue
        llenos = dict.fromkeys(_CAMPOS_RELLENOS, 0)
        fuentes: dict = {}
        for (j,) in a.c.execute(f"SELECT json FROM {t}"):
            d = json.loads(j)
            for c in _CAMPOS_RELLENOS:
                if not _vacio(d.get(c)):
                    llenos[c] += 1
            for f in {_nombre_fuente(x) for x in (d.get("fuentes") or []) if _nombre_fuente(x)}:
                fuentes[f] = fuentes.get(f, 0) + 1
        for c, k in llenos.items():
            m[("relleno", f"{t}|{c}")] = round(100.0 * k / n, 2)
        for f, k in fuentes.items():
            m[("fuente", f"{t}|{f}")] = float(k)
    return m


def registrar_metricas(a: "Almacen", ejecucion: str) -> int:
    """Guarda las métricas de esta ejecución en `metrica` (sustituye las de la misma `ejecucion`). Devuelve cuántas."""
    m = calcular_metricas(a)
    with a._tx():
        a.c.execute("DELETE FROM metrica WHERE ejecucion=?", (ejecucion,))
        a.c.executemany("INSERT INTO metrica VALUES (?,?,?,?)", [(ejecucion, t, k, v) for (t, k), v in m.items()])
    return len(m)


def metricas_de(a: "Almacen", ejecucion: str) -> dict:
    return {(t, k): v for t, k, v in a.c.execute("SELECT tipo, clave, valor FROM metrica WHERE ejecucion=?", (ejecucion,))}


def ejecucion_previa(a: "Almacen", ejecucion: str) -> str | None:
    """La ejecución anterior a `ejecucion` (por orden de nombre: usar ids que ordenen, p. ej. `AAAA-MM-DDTHH:MM`)."""
    r = a.c.execute("SELECT MAX(ejecucion) FROM metrica WHERE ejecucion<?", (ejecucion,)).fetchone()
    return r[0] if r else None


def regresiones(previa: dict, actual: dict, caida_max_pct: float = 10.0, excepciones: Iterable = (), minimo: float = 20.0) -> list[dict]:
    """Cifras que bajan más de `caida_max_pct` % frente a la ejecución anterior. Ignora las previas < `minimo` (ruido de cifras pequeñas) y
    las `excepciones` (lista de `{"tipo","clave","motivo"}`; el motivo es obligatorio, sin él no vale). Cada una: {tipo, clave, antes, ahora,
    caida_pct}. Una clave que desaparece cuenta como caída del 100 %. No mira los `relleno` que suben ni las cifras que suben."""
    ok = {(e.get("tipo"), e.get("clave")) for e in excepciones if isinstance(e, dict) and _texto(e.get("motivo"))}
    out = []
    for (t, k), antes in sorted(previa.items()):
        if antes < minimo or (t, k) in ok or t == "estado" and k.endswith("|desconocido"):
            continue
        ahora = actual.get((t, k), 0.0)
        caida = 100.0 * (antes - ahora) / antes
        if caida > caida_max_pct:
            out.append({"tipo": t, "clave": k, "antes": antes, "ahora": ahora, "caida_pct": round(caida, 1)})
    return out


def comprobar_regresion(a: "Almacen", ejecucion: str, contrato: dict | None = None) -> list[dict]:
    """Para `validar`: compara `ejecucion` con la anterior según `metricas:` de contratos.yaml (`caida_maxima_pct`, `excepciones`). [] si no
    hay anterior (primera ejecución) o no hay regresiones."""
    prev = ejecucion_previa(a, ejecucion)
    if prev is None:
        return []
    cfg = ((_leer_contratos() if contrato is None else contrato).get("metricas") or {})
    return regresiones(metricas_de(a, prev), metricas_de(a, ejecucion), float(cfg.get("caida_maxima_pct", 10)), cfg.get("excepciones") or [],
                       float(cfg.get("minimo_previo", 20)))


# ---------------------------------------------------------------- N9.106-B9: huella de las tablas (idempotencia de las fases)
def huella_tablas(a: "Almacen", incluir_cache: bool = True) -> str:
    """sha1 del contenido de todas las tablas de datos (y de la caché si `incluir_cache`; sin `creado`/`caduca`, que cambian con el reloj).
    Dos ejecuciones seguidas de una fase idempotente dan la misma huella. No incluye `meta` ni `metrica`."""
    h = hashlib.sha1()
    with a.cerrojo:
        for t in TABLAS:
            h.update(f"#{t}\n".encode())
            for fila in a.c.execute(f"SELECT {_COLS} FROM {t} ORDER BY pos"):
                h.update(_dumps(list(fila)).encode("utf-8"))
                h.update(b"\n")
        if incluir_cache:
            h.update(b"#cache\n")
            for fila in a.c.execute("SELECT ns, clave, valor FROM cache ORDER BY ns, clave"):
                h.update(_dumps([fila[0], fila[1], _valor(fila[2])]).encode("utf-8"))
                h.update(b"\n")
    return h.hexdigest()


def comprobar_idempotencia(a: "Almacen", fase: Callable[[], object], incluir_cache: bool = True) -> tuple[str, str, str]:
    """Ejecuta `fase()` dos veces seguidas y devuelve (huella tras la 1.ª, huella tras la 2.ª, veredicto «idempotente»/«cambia»)."""
    fase()
    h1 = huella_tablas(a, incluir_cache)
    fase()
    h2 = huella_tablas(a, incluir_cache)
    return h1, h2, "idempotente" if h1 == h2 else "cambia"


# ---------------------------------------------------------------- N9.106-B10: alarmas de límites
GIB = 1024 ** 3


def alarmas_limites(path: str | None = None, contrato: dict | None = None, medidas: dict | None = None) -> list[dict]:
    """Para que `validar` la llame. Compara tamaños con los límites de `limites:` en contratos.yaml (`almacen_bytes` = 2 GiB, `aviso_pct` =
    70). `medidas` permite pasar otras cifras ya medidas {nombre: valor} (p. ej. `pages_bytes`, `peticiones_api_hora`) si el contrato
    declara su límite. Devuelve [{limite, valor, tope, pct, nivel}] de lo que pasa del aviso (`aviso`) o del tope (`error`); [] si todo bien.
    El tamaño del almacén es el del `.db` más su `-wal` (el WAL también va a la Release si no se ha pasado)."""
    cfg = (_leer_contratos() if contrato is None else contrato).get("limites") or {}
    aviso = float(cfg.get("aviso_pct", 70))
    valores = dict(medidas or {})
    p = path or ruta_por_defecto()
    if "almacen_bytes" not in valores and os.path.exists(p):
        valores["almacen_bytes"] = sum(os.path.getsize(f) for f in (p, p + "-wal") if os.path.exists(f))
    out = []
    for nombre, tope in (cfg.get("topes") or {}).items():
        if nombre not in valores or not tope:
            continue
        pct = 100.0 * valores[nombre] / tope
        if pct >= 100:
            out.append({"limite": nombre, "valor": valores[nombre], "tope": tope, "pct": round(pct, 1), "nivel": "error"})
        elif pct >= aviso:
            out.append({"limite": nombre, "valor": valores[nombre], "tope": tope, "pct": round(pct, 1), "nivel": "aviso"})
    return out


# ---------------------------------------------------------------- N9.106-B11: contrato de datos con el vocabulario de ODCS
_ODCS_CLAVES = {"apiVersion", "kind", "id", "name", "version", "status", "description", "schema", "quality", "slaProperties"}
_PROP_CLAVES = {"name", "logicalType", "physicalType", "required", "unique", "description", "enum", "pattern", "quality"}
_LOGICOS = {"string", "integer", "number", "boolean", "date", "timestamp", "array", "object"}


def _leer_contratos() -> dict:
    try:
        c = cargar_yaml("data/contratos.yaml") or {}
    except FileNotFoundError:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/contratos.yaml"), encoding="utf-8") as f:
            c = __import__("yaml").safe_load(f) or {}
    # N9.323: una fase nueva puede declarar `lee`/`escribe` en data/fases.yaml; el contrato de contratos.yaml manda si está en los dos
    from .fases import contratos_extra
    fases = c.setdefault("fases", {})
    for n, d in contratos_extra().items():
        if n not in fases:
            fases[n] = {"lee": d.get("lee", []), "escribe": d.get("escribe", [])}
    return c


def validar_contrato_odcs(contrato: dict | None = None) -> list[str]:
    """Errores del bloque `odcs:` de contratos.yaml respecto al vocabulario de ODCS que usamos (sin dependencia: es solo una comprobación
    de forma, no el validador oficial). [] si está bien."""
    d = (_leer_contratos() if contrato is None else contrato).get("odcs")
    if not isinstance(d, dict):
        return ["falta el bloque `odcs`"]
    err = [f"clave desconocida en odcs: {k}" for k in d if k not in _ODCS_CLAVES]
    err += [f"falta odcs.{k}" for k in ("apiVersion", "kind", "version", "status", "schema") if k not in d]
    if d.get("kind") not in (None, "DataContract"):
        err.append("odcs.kind debe ser DataContract")
    for t in d.get("schema") or []:
        if not isinstance(t, dict) or not t.get("name"):
            err.append("cada tabla de odcs.schema necesita name")
            continue
        for p in t.get("properties") or []:
            if not isinstance(p, dict) or not p.get("name"):
                err.append(f"{t['name']}: propiedad sin name")
                continue
            err += [f"{t['name']}.{p['name']}: clave desconocida {k}" for k in p if k not in _PROP_CLAVES]
            if p.get("logicalType") not in _LOGICOS:
                err.append(f"{t['name']}.{p['name']}: logicalType {p.get('logicalType')!r} no vale")
    for q in d.get("quality") or []:
        if not isinstance(q, dict) or not q.get("rule"):
            err.append("cada elemento de odcs.quality necesita rule")
    for s_ in d.get("slaProperties") or []:
        if not isinstance(s_, dict) or not s_.get("property") or "value" not in s_:
            err.append("cada slaProperty necesita property y value")
    return err


def verificar_esquema(a: "Almacen", contrato: dict | None = None) -> list[str]:
    """El esquema ODCS declarado coincide con las tablas reales: columnas, tipo físico y NOT NULL de las `required`. [] si coincide."""
    err = []
    for t in ((_leer_contratos() if contrato is None else contrato).get("odcs") or {}).get("schema") or []:
        reales = {r[1]: r for r in a.c.execute(f"PRAGMA table_info({t['name']})")}
        if not reales:
            err.append(f"tabla {t['name']} no existe")
            continue
        for p in t.get("properties") or []:
            r = reales.get(p["name"])
            if r is None:
                err.append(f"{t['name']}.{p['name']}: columna no existe")
                continue
            if p.get("physicalType") and r[2].upper() != str(p["physicalType"]).upper():
                err.append(f"{t['name']}.{p['name']}: tipo {r[2]} != {p['physicalType']}")
            if p.get("required") and not (r[3] or r[5]):
                err.append(f"{t['name']}.{p['name']}: declarada required pero admite NULL")
    return err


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
    """Desde OTRO proceso (el orquestador antes de subir el fichero a git): pasa el WAL al principal. False si no hay fichero o está ocupado
    (N9.452: `wal_checkpoint` no da error si otro lo tiene cogido, lo dice en su primera columna; antes se daba por hecha una copia sin lo último)."""
    if not os.path.exists(path):
        return False
    try:
        c = sqlite3.connect(path, isolation_level=None, timeout=30)
        try:
            ocupado = c.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]
        finally:
            c.close()
        return not ocupado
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
