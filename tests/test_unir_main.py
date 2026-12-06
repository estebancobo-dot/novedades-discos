"""scraper/unir_main.py: al unir main, los conflictos de datos generados se resuelven solos y los demás no."""
import subprocess
from types import SimpleNamespace

from scraper import unir_main


def _falso_git(monkeypatch, conflictos, merge_rc=1):
    llamadas = []

    def git(*a, ok=False):
        llamadas.append(a)
        if a[0] == "merge" and a[1] == "origin/main":
            return SimpleNamespace(returncode=merge_rc, stdout="", stderr="")
        if a[0] == "diff":
            return SimpleNamespace(returncode=0, stdout="\n".join(conflictos), stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(unir_main, "git", git)
    monkeypatch.setattr(unir_main, "cargar_config", lambda: {"publicacion": {"datos_de_la_rama": ["data/*.json", "site/data/*"]}})
    return llamadas


def test_clasificar_conflictos():
    sol, reales = unir_main.clasificar_conflictos(["data/a.json", "scraper/web.py"], ["data/*.json"])
    assert sol == ["data/a.json"] and reales == ["scraper/web.py"]


def test_resolver_union_sin_conflictos(monkeypatch):
    _falso_git(monkeypatch, [])
    assert unir_main.resolver_union_en_curso() is True


def test_resolver_union_con_datos_gana_la_rama(monkeypatch):
    ll = _falso_git(monkeypatch, ["data/discos.json"])
    assert unir_main.resolver_union_en_curso() is True
    assert ("checkout", "--ours", "--", "data/discos.json") in ll and any(a[0] == "commit" for a in ll)


def test_resolver_union_con_codigo_aborta(monkeypatch):
    ll = _falso_git(monkeypatch, ["data/discos.json", "scraper/web.py"])
    assert unir_main.resolver_union_en_curso() is False
    assert ("merge", "--abort") in ll


def test_main_sin_conflicto_y_con_conflictos(monkeypatch, capsys):
    _falso_git(monkeypatch, [], merge_rc=0)
    assert unir_main.main() == 0
    ll = _falso_git(monkeypatch, ["site/data/x.json"], merge_rc=1)
    assert unir_main.main() == 0 and any(a[0] == "commit" for a in ll)
    _falso_git(monkeypatch, ["scraper/web.py"], merge_rc=1)
    assert unir_main.main() == 1
    assert "resolverlos a mano" in capsys.readouterr().out


def test_git_ejecuta_git_de_verdad():
    assert subprocess.run(["git", "--version"], capture_output=True).returncode == 0
    assert unir_main.git("--version").returncode == 0
