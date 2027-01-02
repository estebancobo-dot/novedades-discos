"""data/modelo.yaml (mensajes 524, 688 y 695): el modelo está completo, de lo guardado hasta la pantalla, y cada caso de uso tiene requisitos y una prueba que existen."""
import glob
import os
import re

import yaml
from jsonschema import Draft202012Validator

from scraper import fotos, origenes
from scraper.validar import modelo as M

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _yaml(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
        return yaml.safe_load(f)


MODELO = _yaml("data/modelo.yaml")
ENT, WEB, PANTALLAS, CASOS = MODELO["entidades"], MODELO["ficheros_web"], MODELO["pantallas"], MODELO["casos_de_uso"]
DATOS = {f"{n}.{k}": p for n, e in ENT.items() for k, p in e["esquema"].get("properties", {}).items()}


def test_entidades_completas_y_relaciones_a_entidades_que_existen():
    for n, e in ENT.items():
        assert {"que", "guardado", "clave", "esquema"} <= set(e), n
        Draft202012Validator.check_schema(M._limpio(e["esquema"]))
        assert set(e["esquema"].get("required", [])) <= set(e["esquema"].get("properties", {})), n
        if n != "fuente":          # sus demás datos son de cada lector
            assert e["esquema"].get("type") != "object" or e["esquema"]["additionalProperties"] is False, f"{n}: un dato sin definir pasaría sin que nadie se enterara"
        for r in e.get("relaciones") or []:
            assert {"con", "por", "cuantos", "obligatoria"} <= set(r) and r["con"] in ENT, (n, r)


def test_cada_dato_guardado_dice_que_es_y_de_quien_viene():
    terminos = _yaml("data/terminos.yaml")
    for o, x in MODELO["origenes"].items():
        assert o in ("propio", "persona") or x["terminos"] == "por_defecto" or x["terminos"] in terminos["dominios"], f"{o}: sin sus condiciones en data/terminos.yaml"
    sueltos = {n: e["esquema"] for n, e in ENT.items() if "properties" not in e["esquema"]}
    for n, p in {**DATOS, **sueltos}.items():
        assert p.get("que") and p.get("de"), f"{n}: falta qué es o de quién viene"
        assert set(p["de"]) <= set(MODELO["origenes"]), n
        assert not p.get("apunta") or n.split(".")[0] + "." + p["apunta"] in DATOS, n


def test_el_origen_viaja_con_su_dato():
    con = {k.split(".")[1] for k, p in DATOS.items() if k.startswith("disco.") and p.get("apunta") == k.split(".")[1] + "_origen"}
    assert con == {*origenes.CON_ORIGEN, "fecha"}


def test_lo_que_leen_los_lectores_y_lo_que_escribe_la_recogida_esta_en_el_modelo():
    claves = _yaml("data/contratos.yaml")["claves"]
    assert set(claves["item"]) == set(ENT["lectura"]["esquema"]["properties"])
    assert not set(claves["candidato"]) - set(ENT["disco"]["esquema"]["properties"])


def test_cada_dato_que_recibe_el_navegador_dice_de_que_dato_guardado_sale():
    for n, f in WEB.items():
        assert f["que"] and f["en"], n
        Draft202012Validator.check_schema(M._limpio(f["esquema"]))
        for k, p in (f["esquema"].get("properties") or {"": f["esquema"]}).items():
            for x, q in (p["properties"].items() if k == "f" and n == "disco" else [(k, p)]):      # la ficha del disco lleva lo suyo dentro de `f`
                assert q["sale_de"] in DATOS or q["sale_de"] in ENT or q["sale_de"] == "ajuste", f"{n}.{x}: {q.get('sale_de')}"


def bloques_del_codigo() -> set[str]:
    """Los `data-seccion` que puede escribir la web. Los que se forman al vuelo se resuelven con sus listas; si aparece uno nuevo, falla y hay que añadirlo."""
    js = "\n".join(open(p, encoding="utf-8").read() for p in sorted(glob.glob(os.path.join(RAIZ, "site/js/0*.js"))))
    escritos = set(re.findall(r'data-seccion="([^"]+)"', js))
    lista = lambda nombre: re.findall(r'"([^"]+)"', re.search(nombre + r" = \[([^\]]*)\]", js)[1])
    al_vuelo = {"${clave}": {*re.findall(r'\bparte\("([^"]+)"[,)]', js), *re.findall(r'filaArtistas\((?:[^"]|"[^"]*"(?!,))*?"([\w-]+)", ', js), *(f"a-{x}" for x in re.findall(r'listaRel\("(\w+)"', js))},
                "${seccion}": set(re.findall(r'\bseccion: "([^"]+)"', js)), "lista-${st}": {f"lista-{x}" for x in lista("ESTADOS")},
                "listas-${clave}": {f"listas-{x}" for x in lista("CLASES_LISTA")}, "${clave}-discos": {f"{x}-discos" for x in re.findall(r'bloque\(\w+, "(\w+)"', js)}}
    assert {x for x in escritos if "$" in x} == set(al_vuelo), "un bloque con nombre calculado que no se sabe resolver"
    return {x for x in escritos if "$" not in x}.union(*al_vuelo.values())


def test_cada_bloque_de_cada_pantalla_esta_en_el_modelo_y_ensena_datos_que_existen():
    todos = [b for p in PANTALLAS.values() for b in p["bloques"]]
    assert len(todos) == len(set(todos))
    codigo = bloques_del_codigo()
    assert set(todos) == codigo, f"sin definir: {sorted(codigo - set(todos))} · ya no están: {sorted(set(todos) - codigo)}"
    for n, p in PANTALLAS.items():
        assert p["direccion"] and p["lee"] and set(p["lee"]) <= set(WEB), n
        for b, x in p["bloques"].items():
            assert x["que"], b
            for dato in x["ensena"]:
                f, _, k = dato.partition(".")
                assert f in p["lee"] and (not k or k in WEB[f]["esquema"]["properties"]), f"{n} · {b}: {dato}"


def test_cada_caso_de_uso_cita_requisitos_y_prueba_que_existen():
    ids = {r["id"] for r in _yaml("data/requisitos.yaml")["requisitos"]}
    titulos = []
    for p in glob.glob(os.path.join(RAIZ, "tests/e2e/pantallas/*.spec.cjs")):
        with open(p, encoding="utf-8") as f:
            titulos += re.findall(r"^test\('([^']+)'", f.read(), re.M)
    for i, c in CASOS.items():
        assert c["requisitos"] and set(c["requisitos"]) <= ids, i
        assert set(c["entidades"]) <= set(ENT) and set(c["pantallas"]) <= {*PANTALLAS, "todas"}, i
        assert sum(t.startswith(c["prueba"]) for t in titulos) == 1, f"{i}: sin prueba «{c['prueba']}»"


BIEN = {"id": "a", "artista": "A", "titulo": "T", "fecha": "2026-01-02", "fecha_exacta": True, "fecha_origen": "fuente", "estado": "publicado",
        "familias": ["rock"], "tipo": "álbum", "detectado": "2026-01-02", "fuentes": [{"id": "x", "nombre": "X", "rol": "resena", "url": "https://x.es/1"}]}


def test_cada_disco_ensena_la_primera_foto_de_su_orden():
    """Mensajes 686, 693 y 737: la nuestra antes que Deezer, salvo una pequeña; Deezer, la última; y ninguno sin foto si hay alguna."""
    caa, rg = "https://coverartarchive.org/release-group/{}/front-250", "{}8e7a1b0-0000-4000-8000-000000000000"
    d = lambda n, deezer=True: {"id": str(n), "artista": "A", "titulo": f"T{n}", "portada": caa.format(rg.format(n)), "deezer": {"portada": "https://cdn-images.dzcdn.net/images/cover/x/250x250-000000-80-0-0.jpg"} if deezer else None}
    copias = fotos.Copias({"2026": {rg.format(1): "aabbcc", rg.format(2): "aabbcc|ed", rg.format(3): "aabbcc||299", rg.format(4): "aabbcc||299"}}, pc={"lado_borroso": 300})
    bien = {"1": {"portada": "pa:1"}, "2": {"portada": "pa:2"}, "3": {"portada": "dz:3"}, "4": {"portada": "pa:4"}, "5": {"portada": "dz:5"}}
    discos = [d(1), d(2), d(3), d(4, deezer=False), d(5), d(6)]            # la 3 es pequeña y Deezer la tiene nítida; la 5 aún no tiene copia y Deezer llega antes que Cover Art Archive; el 6 no se publica
    assert M.fotos_fuera_de_orden(discos, bien, copias) == []
    mal = {"1": {"portada": "dz:1"}, "2": {}, "3": {"portada": None}, "4": {"portada": "caa:4"}, "5": {}}
    assert [x.split(":")[0] for x in M.fotos_fuera_de_orden(discos, mal, copias)] == ["A – T1", "A – T2", "A – T3", "A – T4", "A – T5"]


def test_el_modelo_encuentra_lo_que_no_cumple():
    esquema = ENT["disco"]["esquema"]
    assert M.fallos_de_modelo(esquema, [("a", BIEN)]) == (1, [])
    malo = {**BIEN, "fecha": "enero", "estado": None}
    del malo["artista"]
    assert len(M.fallos_de_modelo(esquema, [("a", malo)])[1]) == 3
    n, malos = M.fallos_de_modelo(esquema, [("a", {**BIEN, "nuevo": 1})])
    assert n == 1 and len(malos) == 1 and "'nuevo' was unexpected" in malos[0], "un dato sin definir no pasa"


def test_los_caminos_llegan_a_cada_fila(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(M, "ruta", lambda p: str(tmp_path / p))
    (tmp_path / "d").mkdir()
    for i in range(10):
        (tmp_path / "d" / f"{i}.json").write_text(json.dumps({"p": [{"id": i}, {"id": -i}], "v": None}))
    lector = M.Lector([{**BIEN, "resenas": [{"fuente": "x"}, {"fuente": "y"}]}, {**BIEN, "id": "b"}])
    assert [k for k, _ in lector.filas("disco/*")] == ["disco/a", "disco/b"]
    assert [(k, x["fuente"]) for k, x in lector.filas("disco/*/resenas/*")] == [("disco/a/0", "x"), ("disco/a/1", "y")]
    assert [x["id"] for _, x in lector.filas("d/*.json#p/*")] == [x for i in range(10) for x in (i, -i)], "todos, no una muestra"
    assert list(lector.filas("d/*.json#v")) == [] and list(lector.filas("no_esta.json#*")) == [], "lo que falta no es una fila"


def test_una_union_a_algo_que_no_existe_se_ve():
    lector = M.Lector([{**BIEN, "subgeneros": ["inventado"], "familias": ["rock"], "fuentes": []}])
    rotas = M.uniones_rotas({k: ENT[k] for k in ("subgenero", "familia", "lista", "fuente", "sello", "disco")}, lector)
    assert rotas == ["disco.subgeneros → subgenero «inventado»: no existe (en 1)"]


def test_los_discos_de_verdad_cumplen(discos_reales):
    _, malos = M.mirar({k: e for k, e in ENT.items() if e.get("en") and all(c.startswith("disco/") for c in e["en"])}, M.Lector(discos_reales))
    assert not malos, malos[:10]
