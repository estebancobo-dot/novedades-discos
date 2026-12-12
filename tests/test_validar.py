"""Validación automática: cada requisito tiene comprobaciones que existen, y el motor corre sobre los datos."""
import yaml

from scraper import validar
from tests.conftest import RAIZ


def test_cada_comprobacion_nombrada_existe():
    reqs = yaml.safe_load(open(f"{RAIZ}/data/requisitos.yaml", encoding="utf-8"))["requisitos"]
    assert len(reqs) >= 140 and len({r["id"] for r in reqs}) == len(reqs)
    faltan = [(r["id"], n) for r in reqs for n in r["comprobaciones"]
              if not n.startswith("web:") and n not in validar.COMPROBACIONES]
    assert not faltan, faltan


def test_el_motor_da_estado_a_todos_los_requisitos():
    salida, _ = validar.ejecutar()
    assert set(salida["requisitos"]) and all(v["estado"] in validar.ORDEN for v in salida["requisitos"].values())
    assert sum(salida["totales"].values()) == len(salida["requisitos"])
    assert all("estado" in r for r in salida["comprobaciones"].values())


def test_una_comprobacion_rota_no_tumba_las_demas(monkeypatch):
    monkeypatch.setitem(validar.COMPROBACIONES, "rota", lambda c: 1 / 0)
    salida, _ = validar.ejecutar()
    assert salida["comprobaciones"]["rota"]["estado"] == "fallo" and "ZeroDivisionError" in salida["comprobaciones"]["rota"]["detalle"]
    assert salida["comprobaciones"]["taxonomia_valida"]["estado"] in validar.ORDEN


def test_clave_de_referencias_iguala_grafias():
    from scraper.referencias import clave
    assert clave("THE ROLLING STONES") == clave("the-rolling-stones")
    assert clave("o\\i") == clave("oi") and clave("Echo & the Bunnymen") == clave("echo-the-bunnymen")
    assert clave("Trentemøller") != ""


def test_descubrimiento_cuenta_perdidos_frente_a_la_referencia(monkeypatch, tmp_path):
    import json
    ref = {"referencias": {"m": {"nombre": "M", "estado": "ok", "items":
           [{"artista": "a", "titulo": "t", "resultado": "en_web"}] * 9 + [{"artista": "b", "titulo": "u", "resultado": "perdido", "generos": ["folk"]}]}}}
    real = validar._leer
    monkeypatch.setattr(validar, "_leer", lambda rel, d=None: ref if rel == "data/referencias.json" else real(rel, d))
    c = validar.Contexto()
    r = validar.descubrimiento_referencias(c)
    assert r["estado"] == "ok" and "perdidos 1 (10.0 %)" in r["detalle"] and r["ejemplos"][0].startswith("perdido: b")
    ref["referencias"]["m"]["items"] += [{"artista": "c", "titulo": "v", "resultado": "perdido"}]
    assert validar.descubrimiento_referencias(c)["estado"] == "fallo"


def test_puerta_de_publicacion():
    """La puerta abre solo si todas las fases cumplen, salvo los requisitos aceptados como pendientes."""
    salida = {"fases": {"W1": {"faltan": []}, "W7": {"faltan": ["F8"]}, "W9": {"faltan": ["X3"]}}}
    cfg = {"fases": ["W1", "W7"], "aceptados": ["F8"]}
    ok, lineas = validar.puerta(salida, cfg)
    assert ok and lineas[-1].startswith("PUERTA: abierta")
    ok, lineas = validar.puerta(salida, {"fases": ["W1", "W7", "W9"], "aceptados": ["F8"]})
    assert not ok and any("X3" in l for l in lineas)
    ok, _ = validar.puerta(salida, {"fases": ["W1", "W99"]})        # una fase que no existe cierra la puerta
    assert not ok
    ok, _ = validar.puerta(salida, {"fases": ["W7"], "aceptados": []})   # sin aceptados, F8 cierra la puerta
    assert not ok


def test_la_puerta_de_publicacion_usa_fases_que_existen():
    fases = yaml.safe_load(open(RAIZ + "/data/requisitos.yaml", encoding="utf-8"))["fases"]
    cfg = yaml.safe_load(open(RAIZ + "/data/config.yaml", encoding="utf-8"))["publicacion"]
    assert set(cfg["fases"]) <= set(fases)


def test_unir_main_resuelve_solo_datos_generados():
    from scraper.unir_main import clasificar_conflictos
    pat = yaml.safe_load(open(RAIZ + "/data/config.yaml", encoding="utf-8"))["publicacion"]["datos_de_la_rama"]
    sol, reales = clasificar_conflictos(["data/validacion.json", "docs/estado.md", "site/data/anio/2026.json", "data/cache/musicbrainz.json",
                                         "scraper/web.py", "site/app.js", "data/config.yaml", "data/requisitos.yaml"], pat)
    assert "data/validacion.json" in sol and "site/data/anio/2026.json" in sol and "docs/estado.md" in sol
    assert set(reales) == {"scraper/web.py", "site/app.js", "data/config.yaml", "data/requisitos.yaml"}   # configuración y código: a mano


def test_sin_jerga_ignora_citas_del_usuario(tmp_path, monkeypatch):
    from scraper import validar
    monkeypatch.setattr(validar, "ruta", lambda rel: str(tmp_path / rel))
    (tmp_path / "data").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "data/respuestas.yaml").write_text("sin_jerga: {docs: [docs/e.md], prohibidas: [commit]}\n")
    (tmp_path / "docs/e.md").write_text("- Q016: un commit por fase\nTodo bien\n")
    assert validar.sin_jerga(None)["estado"] == "ok"
    (tmp_path / "docs/e.md").write_text("Hice un commit\n")
    assert validar.sin_jerga(None)["estado"] == "fallo"


def test_confianza_de_la_fecha():
    from scraper.web import confianza_fecha
    base = {"fecha": "2026-05-01", "fecha_origen": "musicbrainz", "fecha_exacta": True}
    lista = lambda *f: {"id": f[0], "rol": f[1], "fecha": f[2]}
    # MusicBrainz + una fuente de lanzamientos que coincide → alta
    assert confianza_fecha({**base, "fuentes": [lista("a", "listado", "2026-05-01")]}) == ("alta", 2)
    # una reseña da la fecha de publicación: no cuenta como prueba de la salida
    assert confianza_fecha({**base, "fuentes": [lista("b", "resena", "2026-05-01")]}) == ("media", 1)
    # sin MusicBrainz ni coincidencias → baja
    assert confianza_fecha({"fecha": "2026-05-01", "fecha_origen": "fuente", "fuentes": [lista("a", "listado", "2026-05-02")]}) == ("baja", 0)


def test_portadas_pendientes_de_copiar():
    import datetime as dt
    from scraper.portadas import pendientes
    a, b, c, d = ("a" * 8 + "-aaaa-aaaa-aaaa-" + "a" * 12, "b" * 8 + "-bbbb-bbbb-bbbb-" + "b" * 12,
                  "c" * 8 + "-cccc-cccc-cccc-" + "c" * 12, "d" * 8 + "-dddd-dddd-dddd-" + "d" * 12)
    url = lambda m: f"https://coverartarchive.org/release-group/{m}/front-250"
    discos = [{"portada": url(a)}, {"portada": url(b)}, {"portada": url(c), "deezer": {"portada": "x"}}, {"portada": url(d)},
              {"portada": "https://f4.bcbits.com/img/a1_2.jpg"}]
    hoy = dt.date(2026, 12, 6)
    # b ya está copiada; c usa Deezer; d dio 404 hace 10 días (no se reintenta aún); a sí
    assert pendientes(discos, {b}, {d: "2026-11-26"}, hoy, 60) == [a]
    assert pendientes(discos, {b}, {d: "2026-01-01"}, hoy, 60) == [a, d]


def test_titular_mal_partido_se_une_al_disco_real():
    from scraper.consolidar import unir_duplicados
    a = {"artista": "Robin Trower", "titulo": "One Moment in Time: Live in the USA", "fecha": "2026-01-30", "mbid": "m1", "fuentes": [{"id": "w"}]}
    b = {"artista": "Robin Trower – One Moment In Time", "titulo": "Live In The USA", "fecha": "2026-01-27", "fuentes": [{"id": "b"}]}
    salida, n = unir_duplicados([a, b])
    assert len(salida) == 1 and n == 1 and salida[0]["artista"] == "Robin Trower"


def test_portadas_de_revista_se_copian_y_se_reducen():
    import datetime as dt
    from io import BytesIO
    from PIL import Image
    from scraper.portadas import pendientes_ext, reducir, nombre_ext
    u = "https://americana-uk.com/wp-content/uploads/x-3000px.jpg"
    discos = [{"portada": u}, {"portada": "https://coverartarchive.org/release-group/" + "a" * 36 + "/front-250"},
              {"portada": "https://x.com/y.jpg", "deezer": {"portada": "https://cdn/d.jpg"}}]
    hoy = dt.date(2026, 12, 11)
    assert pendientes_ext(discos, set(), {}, hoy, 60) == [u]
    assert pendientes_ext(discos, {nombre_ext(u)}, {}, hoy, 60) == []
    assert pendientes_ext(discos, set(), {nombre_ext(u): "2026-12-01"}, hoy, 60) == []
    b = BytesIO(); Image.new("RGB", (3000, 3000), "red").save(b, "PNG")
    assert max(Image.open(BytesIO(reducir(b.getvalue()))).size) == 500


def test_cobertura_universo_cuenta_solo_albumes_alcanzables():
    from scraper.validar import cobertura_universo_pct
    from scraper.clasificar import Taxonomia
    from scraper.config import cargar_yaml
    from scraper.validar import _clave_titulo
    from scraper.util import clave_nombre
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    u = [{"artista": "A", "titulo": "Uno", "etiquetas": ["punk", "rock"]},      # alcanzable, en la web
         {"artista": "B", "titulo": "Dos", "etiquetas": ["punk", "rock"]},      # alcanzable, descartado
         {"artista": "C", "titulo": "Tres", "etiquetas": ["punk", "rock"]},     # alcanzable, falta
         {"artista": "D", "titulo": "Cuatro", "etiquetas": ["punk"]},           # una sola etiqueta: no cuenta
         {"artista": "E", "titulo": "Cinco", "etiquetas": ["k-pop", "trap"]}]   # géneros ajenos: no cuenta
    k = lambda a, t: (clave_nombre(a), _clave_titulo(t))
    assert cobertura_universo_pct(u, tax, {k("A", "Uno")}, {k("B", "Dos")}) == (3, 1, 1)


def test_titulos_casi_iguales_no_une_volumenes():
    from scraper.validar import titulos_casi_iguales
    d = [{"artista": "A", "titulo": "Pocketry, Vol. 3"}, {"artista": "A", "titulo": "Pocketry, Vol. 4"},
         {"artista": "B", "titulo": "Cursum perficio"}, {"artista": "B", "titulo": "Cursom Perficio"},
         {"artista": "C", "titulo": "Otra cosa"}, {"artista": "D", "titulo": "Cursum perficio"}]
    p = titulos_casi_iguales(d)
    assert len(p) == 1 and p[0][0]["artista"] == "B"
