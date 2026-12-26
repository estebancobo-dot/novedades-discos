"""N1.1: la rama `datos` existe y tiene los datos; la lógica de comprobación falla cuando falta algo."""
import pytest

from scraper import ramas


def test_sin_rama_o_sin_datos_falla():
    assert ramas.problemas_de_datos(None)
    assert len(ramas.problemas_de_datos(["scraper/web.py"])) == 1


def test_con_datos_pasa():
    assert not ramas.problemas_de_datos(["data/discos.json", "scraper/web.py"])


def test_la_rama_datos_real_tiene_data_json():
    rutas = ramas.ficheros_de_datos()
    if rutas is None:
        pytest.skip("la rama datos no está descargada en este entorno")
    assert not ramas.problemas_de_datos(rutas)


# ---- N1.2: sincronizar (main → datos) y superponer (datos → lo que se publica), con un repositorio de juguete ----
import subprocess


def _g(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


def _repo(tmp_path):
    r = str(tmp_path)
    _g(r, "init", "-q", "-b", "main"); _g(r, "config", "user.email", "t@t"); _g(r, "config", "user.name", "t")
    for ruta, txt in {"scraper/a.py": "v1", "scraper/vieja.py": "x", "data/fuentes.yaml": "f1", "data/discos.json": "main-viejo",
                      "site/app.js": "js1", ".github/workflows/w.yml": "w1"}.items():
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True); (tmp_path / ruta).write_text(txt)
    _g(r, "add", "-A"); _g(r, "commit", "-qm", "base")
    _g(r, "branch", "datos")
    # main sigue: cambia código y configuración, borra un fichero, toca un workflow y un dato generado
    (tmp_path / "scraper/a.py").write_text("v2"); (tmp_path / "data/fuentes.yaml").write_text("f2")
    (tmp_path / "scraper/nueva.py").write_text("n"); (tmp_path / ".github/workflows/w.yml").write_text("w2")
    (tmp_path / "data/discos.json").write_text("main-otro")
    _g(r, "rm", "-q", "scraper/vieja.py"); _g(r, "add", "-A"); _g(r, "commit", "-qm", "main avanza")
    _g(r, "checkout", "-q", "datos")
    (tmp_path / "data/discos.json").write_text("DATOS-NUEVO"); _g(r, "add", "-A"); _g(r, "commit", "-qm", "carga")
    return r


def test_sincronizar_trae_el_codigo_de_main_y_respeta_los_datos(tmp_path):
    r = _repo(tmp_path)
    res = ramas.sincronizar(r, ["data/*.json"], base="main")
    assert res["ok"] and res["commit"]
    assert (tmp_path / "scraper/a.py").read_text() == "v2"             # código nuevo
    assert (tmp_path / "scraper/nueva.py").exists()                    # fichero nuevo de main
    assert not (tmp_path / "scraper/vieja.py").exists()                # lo que main borró
    assert (tmp_path / "data/fuentes.yaml").read_text() == "f2"        # configuración (no generada): de main
    assert (tmp_path / "data/discos.json").read_text() == "DATOS-NUEVO"  # dato generado: el de `datos`
    assert (tmp_path / ".github/workflows/w.yml").read_text() == "w1"  # los workflows no se tocan
    assert not ramas.sincronizar(r, ["data/*.json"], base="main")["commit"]   # repetirlo no cambia nada


def test_superponer_pone_los_datos_de_datos_sobre_main(tmp_path):
    r = _repo(tmp_path)
    _g(r, "checkout", "-q", "main")
    assert (tmp_path / "data/discos.json").read_text() == "main-otro"
    res = ramas.superponer(r, ["data/*.json"], origen="datos")
    assert res["ok"] and res["ficheros"] == 1
    assert (tmp_path / "data/discos.json").read_text() == "DATOS-NUEVO"
    assert (tmp_path / "scraper/a.py").read_text() == "v2"             # el código sigue siendo el de main
    assert "data/discos.json" not in _g(r, "diff", "--cached", "--name-only")   # y no se guarda en git (solo en la carpeta)


def test_superponer_deja_fuera_lo_que_se_excluye_y_si_falla_sale_en_rojo(tmp_path, monkeypatch):
    r = _repo(tmp_path)
    _g(r, "checkout", "-q", "main")
    assert ramas.superponer(r, ["data/*.json"], origen="datos", excluir=("data/",))["ficheros"] == 0
    assert (tmp_path / "data/discos.json").read_text() == "main-otro"
    pedido = {}
    monkeypatch.setattr(ramas, "superponer", lambda raiz, pat, excluir=(): pedido.update(x=excluir) or {"ok": False})
    monkeypatch.setattr("sys.argv", ["ramas", "superponer", "--excluir=data/cache/http/"])
    assert ramas.main() == 1 and pedido == {"x": ("data/cache/http/",)}


def test_superponer_toma_de_datos_solo_la_previa_de_index(tmp_path):
    """N8.5: index.html es código de main; solo la previa y la precarga (que dependen de los datos) salen de `datos`."""
    r = _repo(tmp_path)
    plantilla = "<html>CODIGO-{v}<!-- previa:inicio -->{p}<!-- previa:fin --><!-- precarga:inicio -->{c}<!-- precarga:fin --></html>"
    _g(r, "checkout", "-q", "datos")
    (tmp_path / "site").mkdir(exist_ok=True)
    (tmp_path / "site/index.html").write_text(plantilla.format(v="VIEJO", p="NUEVA", c="NUEVA2"))
    _g(r, "add", "-A"); _g(r, "commit", "-qm", "index datos")
    _g(r, "checkout", "-q", "main")
    (tmp_path / "site").mkdir(exist_ok=True)
    (tmp_path / "site/index.html").write_text(plantilla.format(v="NUEVO", p="vieja", c="vieja2"))
    res = ramas.superponer(r, ["data/*.json"], origen="datos")
    assert res["index"] is True
    assert (tmp_path / "site/index.html").read_text() == plantilla.format(v="NUEVO", p="NUEVA", c="NUEVA2")


# ---- N9.300: sincronizar no borra los candidatos (.jsonl.gz) de la rama datos ----
def test_candidatos_jsonl_gz_son_dato_de_la_rama():
    pat = ramas.patrones_generados()
    assert ramas.es_generado("data/candidatos/2025-01.jsonl.gz", pat)


def test_sincronizar_no_quita_los_candidatos(tmp_path):
    r = str(tmp_path)
    _g(r, "init", "-q", "-b", "main"); _g(r, "config", "user.email", "t@t"); _g(r, "config", "user.name", "t")
    (tmp_path / "scraper").mkdir(); (tmp_path / "scraper/a.py").write_text("v1")
    _g(r, "add", "-A"); _g(r, "commit", "-qm", "base"); _g(r, "checkout", "-q", "-b", "datos")
    (tmp_path / "data/candidatos").mkdir(parents=True); (tmp_path / "data/candidatos/2025-01.jsonl.gz").write_bytes(b"x")
    _g(r, "add", "-f", "-A"); _g(r, "commit", "-qm", "candidatos")
    ramas.sincronizar(r, ramas.patrones_generados(), base="main")
    assert "data/candidatos/2025-01.jsonl.gz" in _g(r, "ls-files")


def test_en_una_copia_parcial_los_ficheros_que_faltan_se_bajan_juntos(tmp_path):
    """22-dic: `git restore` los pedía de uno en uno (horas con 38.000 ficheros)."""
    import subprocess
    from scraper import ramas
    g = lambda *a, d=tmp_path: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", *a], cwd=d, check=True, capture_output=True, text=True).stdout
    origen, copia = tmp_path / "origen", tmp_path / "copia"
    origen.mkdir()
    g("init", "-q", "-b", "datos", d=origen)
    for n in range(5):
        (origen / f"{n}.json").write_text(str(n))
    g("add", ".", d=origen), g("commit", "-qm", "x", d=origen)
    g("config", "uploadpack.allowFilter", "true", d=origen), g("config", "uploadpack.allowAnySHA1InWant", "true", d=origen)
    g("clone", "-q", "--no-checkout", "--filter=blob:none", f"file://{origen}", str(copia))
    assert ramas._bajar_juntos(str(copia), "origin/datos", ["0.json", "3.json"]) == 2
    assert ramas._bajar_juntos(str(copia), "origin/datos", ["0.json", "3.json"]) == 0
    assert ramas._bajar_juntos(str(origen), "datos", ["0.json"]) == 0


def test_una_base_que_no_existe_no_borra_el_codigo(tmp_path):
    """Se leía como «main está vacío»: borraba todo el código, lo guardaba y respondía bien."""
    r = _repo(tmp_path)
    antes = _g(r, "rev-parse", "HEAD")
    assert ramas.sincronizar(r, ["data/*.json"], base="origin/no-existe")["ok"] is False
    assert _g(r, "rev-parse", "HEAD") == antes and (tmp_path / "scraper/a.py").exists()


def test_una_orden_que_no_existe_da_error(monkeypatch, capsys):
    monkeypatch.setattr(ramas.sys, "argv", ["ramas", "sincroniza"])
    assert ramas.main() == 2 and "sincroniza" in capsys.readouterr().out
