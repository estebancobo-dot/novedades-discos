"""N9.306: mapear (tope solo para Wikidata, fallo por etiqueta) y clasificar (registro dañado en la consolidación)."""
import json

from scraper import clasificar as c
from scraper import mapear as m
from scraper.http import Prohibido


def _mapeo_en(tmp_path, monkeypatch, etiquetas):
    cfg = m.cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], mapeo_etiquetas=str(tmp_path / "mapeo.csv"))
    monkeypatch.setattr(m, "cargar_config", lambda: cfg)
    monkeypatch.setattr(m, "ruta", lambda r: r if str(r).startswith("/") else m.ruta.__wrapped__(r) if hasattr(m.ruta, "__wrapped__") else r)
    monkeypatch.setattr(m, "Navegador", lambda *a, **k: None)
    filas = {c.normalizar(e): {"etiqueta": e, "subgenero": "pendiente", "origen": "", "fecha": "2026-01-01", "veces": str(100 - i)}
             for i, e in enumerate(etiquetas)}
    c.guardar_mapeo(str(tmp_path / "mapeo.csv"), filas)
    return tmp_path / "mapeo.csv"


def test_el_tope_max_solo_limita_wikidata_no_las_reglas(tmp_path, monkeypatch):
    # 6 etiquetas sin palabra de género (regla gratis) + 2 con «death metal» (palabras) + 3 que irían a Wikidata
    et = [f"Lugar{i}xyz" for i in range(6)] + ["Finnish Death Metal", "Swedish death metal", "zzqq rock", "zzqq pop", "zzqq jazz"]
    p = _mapeo_en(tmp_path, monkeypatch, et)
    llamadas = []
    monkeypatch.setattr(m, "resolver", lambda e, wd, tax: llamadas.append(e) or ("ninguno", "x"))
    m.main(["--max=2"])
    quedan = [k for k, v in c.cargar_mapeo(str(p)).items() if v["subgenero"] == "pendiente"]
    assert len(llamadas) <= 2                       # Wikidata respeta el tope
    assert not any(q.startswith("lugar") or "death metal" in q for q in quedan)   # las reglas gratuitas se aplicaron a todo


def test_un_fallo_por_etiqueta_no_para_mapear(tmp_path, monkeypatch):
    p = _mapeo_en(tmp_path, monkeypatch, ["zzqq uno rock", "zzqq dos rock", "zzqq tres rock"])
    def falso(e, wd, tax):
        if e == "zzqq uno rock":
            raise Prohibido("robots")
        if e == "zzqq dos rock":
            raise KeyError("id")
        return "ninguno", "ok"
    monkeypatch.setattr(m, "resolver", falso)
    assert m.main([]) == 0
    mp = c.cargar_mapeo(str(p))
    assert mp["zzqq tres rock"]["subgenero"] == "ninguno" and mp["zzqq uno rock"]["subgenero"] == "pendiente"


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
