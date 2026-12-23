"""La web generada: versión de los ficheros, calendarios repetibles y corte a mitad."""
import os
import re
import pytest


def test_versionar_shell_pone_el_hash_de_los_scripts_y_estilos(tmp_path):
    """N9.94 (F8) y N9.110: index.html pide js/<tema>.js?v=<hash> y styles.css?v=<hash> (el service worker puede servir la página guardada sin mezclar versiones)."""
    from scraper import web
    (tmp_path / "js").mkdir()
    (tmp_path / "js/01-base.js").write_text("a", encoding="utf-8")
    (tmp_path / "js/02-ficha.js").write_text("c", encoding="utf-8")
    (tmp_path / "styles.css").write_text("b", encoding="utf-8")
    (tmp_path / "index.html").write_text('<link rel="stylesheet" href="styles.css"><script src="js/01-base.js" defer></script><script src="js/02-ficha.js" defer></script>', encoding="utf-8")
    web._versionar_shell(str(tmp_path))
    h = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert re.search(r'href="styles\.css\?v=[0-9a-f]{8}"', h) and re.search(r'src="js/01-base\.js\?v=[0-9a-f]{8}"', h) and re.search(r'src="js/02-ficha\.js\?v=[0-9a-f]{8}"', h)
    web._versionar_shell(str(tmp_path))                                  # repetirlo no cambia nada
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == h
    (tmp_path / "js/01-base.js").write_text("otro", encoding="utf-8")
    web._versionar_shell(str(tmp_path))
    assert (tmp_path / "index.html").read_text(encoding="utf-8") != h and h.count("?v=") == 3


def test_ics_dos_generaciones_dan_el_mismo_md5(tmp_path):
    """N9.81-D-D.3.3: el DTSTAMP sale de la fecha de actualización (00:00Z), no de la hora actual."""
    import hashlib
    import time
    from scraper import web
    discos = [{"id": "a", "fecha": "2099-01-01", "artista": "A", "titulo": "T", "familias": ["country"], "sello": None}]
    fam = {"country": {"nombre": "C"}}

    def md5s(carpeta):
        web._ics(str(carpeta), discos, fam, "2026-12-13")
        return {str(p.relative_to(carpeta)): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted((carpeta / "cal").rglob("*.ics"))}
    a = md5s(tmp_path / "uno")
    time.sleep(1.1)
    b = md5s(tmp_path / "dos")
    assert a and a == b


def test_corte_a_mitad_deja_el_sitio_anterior_intacto(tmp_path):
    """N9.81-D-D.3.4: si la generación falla antes de intercambiar, fichas/, anio/, artistas/ y d/ anteriores siguen igual."""
    from scraper import web
    base = str(tmp_path)
    carpetas = ("anio", "mes", "artistas", "d")
    for c in carpetas:
        os.makedirs(tmp_path / c)
        (tmp_path / c / "viejo.html").write_text("v")
    web.comun._ATOMICO = True
    web.comun._PENDIENTES.clear()
    try:
        with pytest.raises(RuntimeError):
            for c in carpetas:
                nueva = web._carpeta_nueva(base, c)
                open(os.path.join(nueva, "n.html"), "w").write("n")
                if c == "anio":
                    raise RuntimeError("corte")
    finally:
        web.comun._ATOMICO = False
        web.comun._PENDIENTES.clear()
    for c in carpetas:
        assert (tmp_path / c / "viejo.html").read_text() == "v" and not (tmp_path / c / "n.html").exists()
