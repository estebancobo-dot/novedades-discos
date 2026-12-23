"""N9.625: lo que se define una vez no se vuelve a definir en otro sitio: estilos de site/styles.css y requisitos que miran exactamente lo mismo."""
import re
from collections import Counter
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def estilos_repetidos(css):
    """Selectores definidos dos veces al mismo nivel (fuera de @media, o dentro del mismo @media escrito igual)."""
    css, dentro, ini, vistos = re.sub(r"/\*.*?\*/", "", css, flags=re.S), [], 0, Counter()
    for i, c in enumerate(css):
        if c == "{":
            sel, ini = re.sub(r"\s+", " ", css[ini:i]).strip(), i + 1
            if not sel.startswith("@") and not dentro:
                vistos[sel] += 1
            dentro.append(sel)
        elif c == "}":
            dentro.pop()
            ini = i + 1
        elif c == ";" and not dentro:
            ini = i + 1
    return sorted(s for s, n in vistos.items() if n > 1)


def test_ningun_estilo_se_define_dos_veces():
    assert estilos_repetidos(".a { color: red } /* .a { } */ @media (x) { .a { color: blue } } .b { } .a { top: 0 }") == [".a"]
    assert estilos_repetidos((RAIZ / "site/styles.css").read_text(encoding="utf-8")) == []


def test_ningun_requisito_repite_las_comprobaciones_de_otro():
    grupos = {}
    for r in yaml.safe_load((RAIZ / "data/requisitos.yaml").read_text(encoding="utf-8"))["requisitos"]:
        if r.get("comprobaciones"):
            grupos.setdefault(tuple(sorted(r["comprobaciones"])), []).append(r["id"])
    assert [v for v in grupos.values() if len(v) > 1] == []
