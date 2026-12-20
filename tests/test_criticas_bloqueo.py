"""Si Wikipedia frena (429/bloqueo), la fase «criticas» no tumba la ejecución: avisa, no insiste y deja seguir."""
import json, os
from scraper import criticas_wikipedia as cw
from scraper.http import Bloqueado


def test_un_bloqueo_de_wikipedia_no_rompe_la_fase(tmp_path, monkeypatch, capsys):
    llamadas = []

    class Falso:
        def __init__(self, *a, **k): pass
        def get(self, url):
            llamadas.append(url)
            raise Bloqueado("en.wikipedia.org: HTTP 429")

    monkeypatch.setattr(cw, "Navegador", Falso)
    cand = tmp_path / "c.json"
    cand.write_text(json.dumps({"discos": [{"artista": "A", "titulo": "B", "fecha": "2026-01-01"}]}))
    cfg = {"criticas_wikipedia": {"activo": True, "listas": ["L_{anio}"], "api": {"activo": True, "lote": 20, "url": "https://x/api.php?titles={titulos}"}},
           "rutas": {"candidatos": str(cand), "referencia_wikipedia": str(tmp_path / "ref.json"),
                     "cache_criticas_wikipedia": str(tmp_path / "cache.json"),
                     "cache_lecturas": str(tmp_path / "lecturas")}}      # sin esto, con los datos de la rama `datos` puestos encima, la fase llega a leer la taxonomía
    monkeypatch.setattr(cw, "cargar_config", lambda: cfg)
    assert cw.main([]) == 0
    assert len(llamadas) == 1, "tras el bloqueo no se hacen más peticiones"
    assert "AVISO" in capsys.readouterr().out
