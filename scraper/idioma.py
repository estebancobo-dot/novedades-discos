"""N9.103-2.13: el idioma de un disco por los títulos de sus canciones, cuando MusicBrainz no lo dice (config `reglas.idioma_canciones`)."""
from __future__ import annotations

import re
from functools import lru_cache

from . import origenes

# lo que no es el título: paréntesis, « - Live at…» y los invitados
_RX_SOBRA = re.compile(r"\s*[(\[].*?[)\]]|\s+-\s+.*$|\b(feat|ft)\..*$", re.I)


@lru_cache(maxsize=1)
def _detector(idiomas: tuple):
    from py3langid.langid import MODEL_DIR, MODEL_FILE, LanguageIdentifier
    d = LanguageIdentifier.from_modelpath(f"{MODEL_DIR}/{MODEL_FILE}", norm_probs=True)
    d.set_languages(list(idiomas))
    return d


def idioma_de_titulos(titulos: list[str], cfg: dict) -> str | None:
    """Código de tres letras, o None si no está claro: pocos títulos, partes numeradas de una misma pieza («Arles 75 Eins», «Arles 75 Zwei») o mezcla."""
    limpios = [t for t in dict.fromkeys(_RX_SOBRA.sub("", str(x or "")).strip().lower() for x in titulos) if t]
    if len(limpios) < int(cfg.get("titulos_min", 3)) or len({t.split()[0] for t in limpios}) == 1:
        return None
    d = _detector(tuple(cfg["idiomas"]))
    idioma, seguro = d.classify(" . ".join(limpios))
    if seguro < float(cfg["confianza"]):
        return None
    if idioma != "en" and sum(d.classify(t)[0] != "en" for t in limpios) < float(cfg["parte_titulos"]) * len(limpios):
        return None
    return cfg["idiomas"][idioma]


def motivo_idioma(d: dict, reglas: dict) -> str:
    """Apunta el idioma en el disco si no lo tenía y devuelve el motivo para apartarlo si no es uno de los permitidos ('' si se queda)."""
    cfg = reglas.get("idioma_canciones")
    if cfg and d.get("idioma") and not d.get("idioma_origen") and idioma_de_titulos([c.get("t") for c in d.get("canciones") or []], cfg) == d["idioma"]:      # se leyó así antes de apuntarlo
        d["idioma_origen"] = "titulos"
    if not cfg or d.get("idioma") or (d.get("canciones_origen") == "musicbrainz" and not d.get("titulos_dicen_idioma")):      # 26-dic: sacarían 41 discos que ya estaban, algunos instrumentales
        return ""
    idioma = idioma_de_titulos([c.get("t") for c in d.get("canciones") or []], cfg)
    if not idioma:
        return ""
    if idioma not in (reglas.get("idiomas_permitidos") or ["eng"]):
        return f"idioma {idioma} (por los títulos de sus canciones)"
    origenes.poner(d, "idioma", idioma, "titulos")
    return ""
