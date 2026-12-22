"""N9.81-A16: el aviso de fin de carga habla de la carga que ha terminado y dice qué fuentes se han bloqueado."""
import json

from scraper import aviso
from scraper.recoger import bloqueadas_nuevas

P = {"id": "77-1", "codigo": "abc", "fecha": "2026-12-22T10:00:00+00:00"}
GRANDE = {"parcial": True, "motivo_parcial": "tiempo", "pasadas": [{**P, "id": "50-1"}], "fases": {"recoger": {"estado": "hecha"}, "web": {"estado": "en_curso"}}}
CARTA = {"terminada": True, "pasadas": [P], "fases": {"recoger": {"estado": "hecha", "nota": "no pedida (--fases)", "fin": "2026-12-22T10:00:01+00:00"}}}
FUENTES = {"bloqueadas_nuevas": {"PopMatters": "bloqueada: 403"}}


def test_una_carga_de_unas_fases_no_cuenta_lo_de_la_grande():
    assert aviso.texto("77", [GRANDE, CARTA], FUENTES) == ""
    t = aviso.texto("50", [GRANDE, CARTA], FUENTES)
    assert "CARGA PARCIAL" in t and "(tiempo)" in t and "pendientes: web" in t
    assert "No tocó ninguna carga" in aviso.texto("99", [GRANDE, CARTA], FUENTES)


def test_dice_las_fuentes_que_se_han_bloqueado_solo_si_esa_pasada_las_leyo():
    st = {"terminada": True, "pasadas": [P], "avisos": ["informe: falló (código 1)"], "fases": {"recoger": {"estado": "hecha", "fin": "2026-12-22T11:00:00+00:00"}}}
    t = aviso.texto("77", [{}, st], {**FUENTES, "aviso_fuentes_caidas": ["klof"]})
    assert "PopMatters (bloqueada: 403)" in t and "klof" in t and "informe: falló" in t
    st["pasadas"].append({"id": "78-1", "fecha": "2026-12-22T12:00:00+00:00"})
    assert "PopMatters" not in aviso.texto("78", [st], FUENTES)


def test_bloqueadas_nuevas_no_repite_las_que_ya_lo_estaban():
    ahora = {"a": {"nombre": "A", "estado": "bloqueada", "detalle": " 403 "}, "b": {"nombre": "B", "estado": "prohibida", "detalle": "robots"}, "c": {"estado": "ok"}}
    assert bloqueadas_nuevas(ahora, {"a": {"estado": "ok"}, "b": {"estado": "prohibida"}}) == {"A": "bloqueada: 403"}


def test_se_ejecuta_sin_estados_o_con_ficheros_rotos(tmp_path, capsys):
    (tmp_path / "estado_pipeline.json").write_text("no es json")
    (tmp_path / "estado_pipeline_manual.json").write_text(json.dumps(GRANDE))
    assert aviso.main(["50", str(tmp_path)]) == 0 and "CARGA PARCIAL" in capsys.readouterr().out


def test_cada_pasada_apunta_con_que_codigo_se_hizo(monkeypatch, capsys):
    """N9.454: para explicar un resultado raro hay que saber qué versión del código lo hizo."""
    from scraper import pipeline
    monkeypatch.setenv("GITHUB_RUN_ID", "77")
    estado = {}
    for sha in ("aaa", "aaa", "bbb"):
        monkeypatch.setattr(pipeline, "sha_del_codigo", lambda sha=sha: sha)
        pipeline.apuntar_pasada(estado)
    assert [p["codigo"] for p in estado["pasadas"]] == ["aaa", "aaa", "bbb"] and aviso.pasada_de(estado, "77")["codigo"] == "bbb"
    assert capsys.readouterr().out.count("El código ha cambiado") == 1


def test_el_codigo_de_la_accion_es_el_de_main_y_no_el_de_los_datos(tmp_path, monkeypatch):
    import subprocess

    from scraper import pipeline
    g = lambda *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()
    g("init", "-q")
    g("commit", "-q", "--allow-empty", "-m", "codigo")
    g("update-ref", "refs/remotes/origin/main", "HEAD")
    codigo = g("rev-parse", "--short=10", "HEAD")
    g("commit", "-q", "--allow-empty", "-m", "datos")
    monkeypatch.setattr(pipeline, "RAIZ", str(tmp_path))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert pipeline.sha_del_codigo() == codigo
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert pipeline.sha_del_codigo() == g("rev-parse", "--short=10", "HEAD") != codigo


def test_sin_el_indice_de_musicbrainz_la_carga_lo_dice(capsys):
    """N9.404: sin él una carga pasa de horas a días y nadie lo sabía."""
    from scraper.recoger import _indice_local
    assert _indice_local({"enriquecimiento": {"musicbrainz_indice": "data/cache/no_existe.gz"}}) is None
    assert "::warning title=Falta el índice de MusicBrainz" in capsys.readouterr().out
    assert _indice_local({}) is None and capsys.readouterr().out == ""
