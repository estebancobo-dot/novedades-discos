"""N9.306: clasificar aparta un registro dañado antes de la consolidación."""
import json

from scraper import clasificar as c


def test_candidato_sin_artista_o_fecha_se_aparta_antes_de_consolidar():
    buenos, malos = c._apartar_dañados([{"artista": "A", "titulo": "T", "fecha": "2026-01-01", "fuentes": []},
                                       {"titulo": "T", "fecha": "2026-01-01"}, {"artista": "B", "titulo": "T"}])
    assert len(buenos) == 1 and len(malos) == 2
    assert all(x["motivo"] == "clasificación: registro dañado" for x in malos)


def test_fase_no_para_con_disco_sin_fecha_ni_artista(tmp_path, monkeypatch, capsys):
    cfg = c.cargar_config()
    for k in ("candidatos", "descartados", "discos", "mapeo_etiquetas", "estado_fuentes"):
        cfg["rutas"][k] = str(tmp_path / (k + ".json" if k != "mapeo_etiquetas" else "mapeo.yaml"))
    monkeypatch.setattr(c, "cargar_config", lambda: cfg)
    monkeypatch.setattr(c, "ruta", lambda r: r if str(r).startswith("/") else __import__("os").path.join(str(__import__("scraper.config", fromlist=["RAIZ"]).RAIZ), r))
    base = {"artista": "A", "titulo": "T", "fecha": "2026-01-01", "fuentes": [{"id": "x"}]}
    sin_fecha = {"artista": "B", "titulo": "T2", "fuentes": [{"id": "x"}]}
    sin_artista = {"titulo": "T3", "fecha": "2026-01-01", "fuentes": [{"id": "x"}]}
    (tmp_path / "candidatos.json").write_text(json.dumps([base, sin_fecha, sin_artista]))
    (tmp_path / "descartados.json").write_text("[]")
    c.main()
    desc = json.load(open(tmp_path / "descartados.json"))
    assert sum(x["motivo"] == "clasificación: registro dañado" for x in desc) == 2
    assert "registros dañados apartados: 2" in capsys.readouterr().out


def test_validar_cuenta_registros_danados():
    from scraper import validar as v
    class Ctx:
        descartados = [{"artista": "B", "titulo": "T", "motivo": "clasificación: registro dañado", "error": "KeyError"}]
    r = v.registros_danados(Ctx())
    assert r["estado"] == "aviso" and r["valor"] == 1
    Ctx.descartados = []
    assert v.registros_danados(Ctx())["estado"] == "ok"
