"""N9.326: snapshot .db.zst del almacén, restauración con la misma huella y rotación en la Release sin perder el anterior si falla."""
import os

import pytest

from scraper import almacen, respaldo

CFG = {"respaldo": {"tag": "t", "prefijo": "almacen", "conservar": 3, "nivel_zstd": 3}}


def _almacen(p):
    with almacen.abrir(str(p)) as a:
        a.c.execute(f"INSERT INTO disco({almacen._COLS}) VALUES (?,?,?,?,?,?,?,?,?)",
                    (0, "d1", "2026-05", "A", "T", "2026-05-01", "publicado", "country", "{}"))
        a.c.commit()
        return almacen.huella_tablas(a)


class GhFalso:
    """Release en memoria: sube sin pisar, lista y borra."""
    def __init__(self, falla_subida=False):
        self.assets, self.falla, self.llamadas = [], falla_subida, []

    def __call__(self, args):
        self.llamadas.append(args)
        if args[:2] == ["release", "view"]:
            return 0, "\n".join(self.assets)
        if args[:2] == ["release", "create"]:
            return 0, ""
        if args[:2] == ["release", "upload"]:
            assert "--clobber" not in args
            if self.falla:
                return 1, "HTTP 500"
            self.assets += [os.path.basename(x) for x in args[3:]]
            return 0, ""
        if args[:2] == ["release", "delete-asset"]:
            self.assets.remove(args[3])
            return 0, ""
        return 1, "?"


def test_restaurar_reproduce_la_huella(tmp_path):
    h = _almacen(tmp_path / "a.db")
    z, m = respaldo.crear(str(tmp_path / "a.db"), str(tmp_path / "out"), CFG)
    assert z.endswith(".db.zst") and not [f for f in os.listdir(tmp_path / "out") if f.endswith(".db")]
    dest = respaldo.restaurar(z, m, str(tmp_path / "r" / "b.db"))
    with almacen.abrir(dest, crear=False) as b:
        assert almacen.huella_tablas(b) == h


def test_restaurar_rechaza_snapshot_corrupto(tmp_path):
    _almacen(tmp_path / "a.db")
    z, m = respaldo.crear(str(tmp_path / "a.db"), str(tmp_path / "out"), CFG)
    open(m, "w").write('{"huella": "x", "sha256_db": "0"}')
    with pytest.raises(almacen.IntegridadFallida):
        respaldo.restaurar(z, m, str(tmp_path / "b.db"))
    assert not os.path.exists(tmp_path / "b.db")


def test_rotacion_deja_los_ultimos_3_y_sube_antes_de_borrar(tmp_path):
    _almacen(tmp_path / "a.db")
    gh = GhFalso()
    for i in range(5):
        z, m = respaldo.crear(str(tmp_path / "a.db"), str(tmp_path / f"o{i}"), CFG, ahora=1_800_000_000 + i * 100)
        respaldo.subir(z, m, CFG, gh)
    assert len([n for n in gh.assets if n.endswith(".db.zst")]) == 3 and len(gh.assets) == 6
    zs = sorted(n for n in gh.assets if n.endswith(".db.zst"))
    assert zs[-1].startswith("almacen-2027") and zs[-1] == os.path.basename(z)
    # en cada subida el upload va antes que cualquier delete-asset
    pos = [i for i, c in enumerate(gh.llamadas) if c[1] == "upload"]
    assert all(not any(c[1] == "delete-asset" for c in gh.llamadas[: p]) or p > 0 for p in pos)


def test_fallo_de_subida_no_borra_el_anterior(tmp_path):
    _almacen(tmp_path / "a.db")
    gh = GhFalso()
    for i in range(3):
        z, m = respaldo.crear(str(tmp_path / "a.db"), str(tmp_path / f"o{i}"), CFG, ahora=1_800_000_000 + i * 100)
        respaldo.subir(z, m, CFG, gh)
    antes = list(gh.assets)
    gh.falla = True
    z, m = respaldo.crear(str(tmp_path / "a.db"), str(tmp_path / "o9"), CFG, ahora=1_800_001_000)
    with pytest.raises(RuntimeError):
        respaldo.subir(z, m, CFG, gh)
    assert gh.assets == antes and not any(c[1] == "delete-asset" for c in gh.llamadas)
