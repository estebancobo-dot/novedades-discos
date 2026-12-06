"""N2.5: los textos de la web no son larguísimos ni llevan jerga técnica, en español y en inglés (reglas en data/lenguaje.yaml)."""
import json
import os
import re

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGLAS = yaml.safe_load(open(os.path.join(RAIZ, "data/lenguaje.yaml"), encoding="utf-8"))


def _textos(idioma):
    d = json.load(open(os.path.join(RAIZ, f"site/i18n/{idioma}.json"), encoding="utf-8"))
    return {k: v for k, v in d.items() if isinstance(v, str) and not k.startswith("_")}


def test_ningun_texto_es_larguisimo():
    for idioma in ("es", "en"):
        largos = {k: len(v) for k, v in _textos(idioma).items() if len(v) > REGLAS["max_caracteres"] and k not in REGLAS["excepciones"]}
        assert not largos, f"{idioma}: textos de más de {REGLAS['max_caracteres']} caracteres: {largos}"


def test_ningun_texto_lleva_jerga():
    rx = re.compile(r"\b(" + "|".join(map(re.escape, REGLAS["jerga"])) + r")\b", re.I)
    for idioma in ("es", "en"):
        con = {k: rx.findall(v) for k, v in _textos(idioma).items() if rx.search(v)}
        assert not con, f"{idioma}: jerga técnica en la web: {con}"
