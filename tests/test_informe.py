"""N9.626: el informe entero (docs/informe.md) con unos pocos discos inventados: cada cifra del texto esperado se ha contado a mano sobre estos datos."""
import json
import os
import shutil

import pytest
import yaml

from scraper import informe

ESPERADO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures/informe_esperado.md")
TAX = {"familias": {
    "country": {"nombre": "Country", "grupos": {"Clásico": {"honky-tonk": {"nombre": "Honky Tonk", "alias": ["honky"]}, "outlaw": {}}, "Otro": {"cow-pop": {"nombre": "Cow Pop", "frontera": True}}}},
    "rock": {"nombre": "Rock", "grupos": {"Duro": {"aor": {"nombre": "AOR"}}}}}}
FUENTES = {"fuentes": [{"id": "rev", "nombre": "Revista – reseñas", "rol": "resena", "familia": "country"}, {"id": "lis", "nombre": "Lista", "rol": "listado", "familia": "rock"},
                       {"id": "mix", "nombre": "Mezcla", "rol": "sello", "familia": "rock", "mixta": True}, {"id": "son", "nombre": "Sonda", "rol": "sonda", "familia": "todas"}]}


def d(titulo, fecha, *fuentes, artista="Ruby Hollow", fam=("country",), sub=(), res=0, **k):
    return {"artista": artista, "titulo": titulo, "fecha": fecha, "familias": list(fam), "subgeneros": list(sub), "fuentes": [{"id": f} for f in fuentes],
            "resenas": [{"fuente": f"r{i}", "nombre": f"R{i}"} for i in range(res)], **k}


DISCOS = [
    d("Long Gone", "2026-11-06", "rev", "lis", sub=["honky-tonk"], res=2, portada="p", sello="S", pistas=9, fecha_exacta=True, idioma="eng", mbid="m", en_bandcamp=True, detectado="2026-01-01",
      etiquetas_originales=["Honky", "x"]),
    d("Long Gone Too", "2026-11-20", "rev", "rev", sub=["outlaw", "honky-tonk"], res=1, deezer={"url": "u", "portada": "p"}, etiquetas_originales=["AOR", "Honky"]),
    d("Uno", "2026-10-02", "lis", artista="Bravo", fam=["rock"], sub=["aor"], enlaces={"spotify": "s"}, etiquetas_originales=["Honky", "raro", "a", "b"], detectado="2026-02-02"),
    d("Dos", "2026-12-23", "mix", "desconocida", artista="Bravo", fam=["rock", "country"], res=1),
    d("Tres", "2026-12-24", "mix", artista="Bravo", fam=["rock"], sub=["honky-tonk"], res=1, etiquetas_originales=["aor"]),
    d("Futuro", "2027-02-01", "lis", artista="Zeta", fam=["rock"], sub=["honky-tonk"], enlaces={"web": "w"}),
]
ESTADO = {"fecha": "2026-12-23", "ventana": ["2025-01-01", "2027-06-23"], "peticiones": 77, "musicbrainz": {"consultas": 5, "bloqueado": "429"}, "bandcamp": {"paginas": 6, "bloqueado": "captcha"},
          "hosts_bloqueados": {"albumoftheyear.org": "aoty: verificación", "otra.org": "otra: 403"}, "menciones": {"total": 8, "sin_pareja": 6}, "ejecucion": {"id": "123-1", "rama": "main"},
          "fuentes": {"rev": {"nombre": "Revista", "estado": "ok", "leidas": 0, "items": 4, "menciones": {"emparejadas": 2, "sin_pareja": 6}}, "son": {"nombre": "Sonda", "estado": "ok"},
                      "aoty": {"nombre": "AOTY", "estado": "bloqueada", "detalle": "403"}, "x": {"nombre": "X", "estado": "inventado", "leidas": 3}}}
DESCARTADOS = [{"motivo": m} for m in ("EP (según la fuente)", "EP según MusicBrainz", "EP (según la fuente)", "tipo excluido: Demo", "tipo excluido: Live")]
MAPEO = ("etiqueta,subgenero,origen,nota,veces,ejemplo\nhonky,honky-tonk,llm,,3,\nrara,pendiente,,,2,Ej 1\nmuy rara,pendiente,,,40,Ej 2\nsin veces,pendiente,,,,Ej 3\n"
         "p1,ninguno,llm,Propuesta: Cosmic Twang,4,\np2,ninguno,llm,propuesta: Cosmic Twang,1,\np3,ninguno,,PROPUESTA: Otro: raro,9,\n")
REVISION = ("artista,titulo,resultado,nota\nA,T1,correcto,\nA,T2,correcto,bien\nA,T3,parcial,sobra uno\nA,T4,incorrecto,\nA,T5,sin_subgenero,\nA,T6,no_verificable,\nA,T7,fuera_mal,era country\nA,T8,fuera_bien,x\n")


@pytest.fixture
def informar(raiz_temporal, capsys):
    def f(discos, estado=None, descartados=None, mapeo=None, revision=None):
        (raiz_temporal / "data").mkdir(exist_ok=True)
        shutil.copy(os.path.join(os.path.dirname(os.path.dirname(ESPERADO)), "../data/clasificacion.yaml"), raiz_temporal / "data")
        cfg = {"rutas": {k: f"data/{k}{e}" for k, e in (("taxonomia", ".yaml"), ("fuentes", ".yaml"), ("discos", ".json"), ("descartados", ".json"), ("estado_fuentes", ".json"), ("mapeo_etiquetas", ".csv"))}}
        for nombre, datos in (("config.yaml", cfg), ("taxonomia.yaml", TAX), ("fuentes.yaml", FUENTES)):
            (raiz_temporal / "data" / nombre).write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")
        for nombre, datos in (("discos.json", discos), ("estado_fuentes.json", estado), ("descartados.json", descartados)):
            if datos is not None:
                (raiz_temporal / "data" / nombre).write_text(json.dumps(datos), encoding="utf-8")
        for nombre, texto in (("mapeo_etiquetas.csv", mapeo), ("revision_clasificacion.csv", revision)):
            if texto:
                (raiz_temporal / "data" / nombre).write_text(texto, encoding="utf-8")
        informe.main()
        assert capsys.readouterr().out == "docs/informe.md escrito\n"
        return (raiz_temporal / "docs/informe.md").read_text(encoding="utf-8")
    return f


def test_el_informe_entero(informar):
    t = informar(DISCOS, ESTADO, DESCARTADOS, MAPEO, REVISION)
    assert t == open(ESPERADO, encoding="utf-8").read()


def _seccion(t, titulo):
    return t.split(titulo + "\n\n", 1)[1].split("\n#", 1)[0]


def test_sin_estado_ni_descartados_ni_mapeo_lo_dice_y_no_se_inventa_nada(informar):
    t = informar([d("Solo", "2026-01-05", "rev")])
    assert "Ventana: del **?** (5 meses atrás" in t and "| Descartados | 0 (" in t and "| Discos en la web | **1** (1 publicados · 0 próximamente) |" in t
    aoty = _seccion(t, "### Frente a Album of the Year")
    assert aoty.startswith("Album of the Year responde") and "no se puede afirmar" in aoty and "Último intento" not in aoty
    assert "en los 0 discos en los que la prensa da un género reconocible, el subgénero asignado lo incluye en **—**" in t and "Ejemplos de desacuerdo" not in t
    assert "De los 0 discos reseñados por la prensa, **0 (—)**" in t and "- 1 discos publicados (100 %) no tienen" in t
    assert "\nMusicBrainz: 0 consultas. Bandcamp: 0 páginas. Peticiones totales: 0.\n" in t
    for falta in ("Menciones (titulares", "Carga ", "Webs que respondieron", "Aciertos medidos", "propuestos**", "Las pendientes no tienen"):
        assert falta not in t
    assert "- Etiquetas en `data/mapeo_etiquetas.csv`: 0 · resueltas por el LLM: 0 · **pendientes: 0**." in t


def test_si_album_of_the_year_se_lee_no_se_dice_que_esta_bloqueada(informar):
    t = informar([d("Solo", "2026-01-05", "rev")], {"fuentes": {"albumoftheyear_x": {"nombre": "A", "estado": "ok"}}, "ejecucion": {"id": "9"}, "menciones": {"total": 4, "emparejadas": 1, "sin_pareja": 2}})
    assert _seccion(t, "### Frente a Album of the Year") == "Estado de la fuente en la última carga: **ok**. Se lee con normalidad: la comparación sale de las tablas de abajo.\n"
    assert "Carga 9 · rama —." in t and "4 leídas, 1 con pareja y 2 sin pareja (50 % descartadas)" in t
    for estado in ("prohibida", "error"):
        assert "no se puede afirmar" in informar([d("Solo", "2026-01-05", "rev")], {"fuentes": {"aoty": {"nombre": "A", "estado": estado}}})


def test_las_listas_largas_se_cortan(informar):
    """Diez desacuerdos, doce incoherencias, quince duplicados y etiquetas, seis meses, cuatro fuentes y tres etiquetas por disco."""
    discos = [d(f"Disco numero {i:02}", f"2026-{1 + i % 8:02}-01", "lis", *(f"f{j}" for j in range(min(i, 5))), sub=["honky-tonk"], etiquetas_originales=["aor"], artista="Uno" if i < 7 else f"Otro {i}") for i in range(20)]
    mapeo = "etiqueta,subgenero,origen,nota,veces\n" + "".join(f"e{i},pendiente,,,{i}\n" for i in range(20)) + "".join(f"q{i},ninguno,,propuesta: Q,1\n" for i in range(8))
    t = informar(discos, {"fecha": "2026-12-01"}, mapeo=mapeo)
    lineas = lambda s: [x for x in s.split("\n") if x.startswith(("- ", "  - "))]
    assert len(lineas(_seccion(t, "### ¿Asigna bien el subgénero?"))) == 10 and len(lineas(_seccion(t, "### Coherencia de la clasificación con fuentes especializadas"))) == 12
    dup = _seccion(t, "### Posibles duplicados para revisar")
    assert "unido: **21**" in dup and len(lineas(dup)) == 15 and lineas(dup)[0] == "- Uno: *Disco numero 00* (2026-01-01) · *Disco numero 01* (2026-02-01) — similitud 0.93"
    prensa = _seccion(t, "### Frente a cada fuente de prensa por separado")
    assert "| Mes | Web | Lista | f0 | f1 | f2 | Mejor fuente sola |" in prensa and "febrero 2026" not in prensa and prensa.count("marzo 2026") == prensa.count("agosto 2026") == 2
    etiquetas = t.split("Las más frecuentes:\n")[1]
    assert etiquetas.startswith("  - «e19» (19 veces;") and etiquetas.count("  - «") == 15 and "**Q**: 8 apariciones (etiquetas: q0, q1, q2, q3, q4, q5)" in etiquetas


def test_duplicados_desde_un_75_por_ciento_o_con_un_titulo_dentro_del_otro(informar):
    t = informar([d(x, "2026-01-05", "rev", artista="The Uno") for x in ("abcd", "abcx", "Volver a empezar", "Empezar")] + [d("abcy", "2026-01-05", "rev", artista="Otro")])
    assert [x[2:].split(" — ")[1] for x in _seccion(t, "### Posibles duplicados para revisar").split("\n") if x.startswith("- ")] == ["similitud 0.75", "similitud 0.61"]


def test_porcentajes_y_ficheros_que_faltan(tmp_path):
    assert (informe.pct(1, 3), informe.pct(2, 3), informe.pct(0, 5), informe.pct(5, 0)) == ("33 %", "67 %", "0 %", "—")
    (tmp_path / "a.json").write_text('{"ñ": 1}', encoding="utf-8")
    assert informe._leer(str(tmp_path / "a.json"), []) == {"ñ": 1} and informe._leer(str(tmp_path / "b.json"), ["x"]) == ["x"]
