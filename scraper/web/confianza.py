"""Confianza de la fecha de cada disco y exactitud de cada fuente (K5 / P7)."""
from __future__ import annotations

from ..config import cargar_yaml



ROLES_CON_FECHA_DE_LANZAMIENTO = ("listado", "sello")    # una reseña o una noticia dan la fecha en que se publicó, no la del disco


_SIN_LANZAMIENTO: set | None = None
_COPIAN: set | None = None


def _ids_sin_lanzamiento() -> set:
    """Fuentes cuya fecha no es la de salida del disco (fecha_es: alta, publicacion o ninguna en data/fuentes.yaml)."""
    global _SIN_LANZAMIENTO
    if _SIN_LANZAMIENTO is None:
        try:
            f = cargar_yaml("data/fuentes.yaml") or {}
            lista = f.get("fuentes", []) if isinstance(f, dict) else f
            _SIN_LANZAMIENTO = {x["id"] for x in lista if x.get("fecha_es") in ("alta", "publicacion", "ninguna")}
        except Exception:
            _SIN_LANZAMIENTO = set()
    return _SIN_LANZAMIENTO


def _salida(x: dict) -> str | None:
    return x.get("salida") or x.get("fecha")


def _copia_la_fecha() -> set:
    """Fuentes que toman la fecha de MusicBrainz (`fecha_de` en data/fuentes.yaml): no son otra prueba."""
    global _COPIAN
    if _COPIAN is None:
        _COPIAN = {x["id"] for x in (cargar_yaml("data/fuentes.yaml") or {}).get("fuentes") or [] if x.get("fecha_de")}
    return _COPIAN


def _da_lanzamiento(x: dict) -> bool:
    return bool(_salida(x)) and x.get("rol") in ROLES_CON_FECHA_DE_LANZAMIENTO and x.get("id") not in _ids_sin_lanzamiento()


def confianza_fecha(d: dict) -> tuple[str, int]:
    """K5 / P7: cuánto se fía uno de la fecha de un disco, según cuántas pruebas independientes coinciden con ella:
    las fuentes que la dan y coinciden con la fecha publicada, y MusicBrainz si la fecha es suya y exacta.
    2 o más → «alta»; 1 → «media»; ninguna → «baja»."""
    coinciden = {x.get("id") for x in d.get("fuentes", []) if _da_lanzamiento(x) and _salida(x) == d.get("fecha") and x.get("id") not in _copia_la_fecha()}
    n = len(coinciden) + (1 if d.get("fecha_origen") == "musicbrainz" and d.get("fecha_exacta", True) else 0)
    return ("alta" if n >= 2 else "media" if n == 1 else "baja"), n


def exactitud_fuentes(discos: list[dict]) -> dict:
    """Por fuente: de los discos en que da fecha, en cuántos coincide con la publicada (se guarda en
    data/confianza_fuentes.json cada vez que se construye la web)."""
    cuenta: dict = {}
    for d in discos:
        for x in d.get("fuentes", []):
            if _da_lanzamiento(x):
                c = cuenta.setdefault(x["id"], [0, 0])
                c[0] += 1
                c[1] += 1 if _salida(x) == d.get("fecha") else 0
    return {k: {"con_fecha": v[0], "coinciden": v[1], "exactitud": round(100 * v[1] / v[0], 1)} for k, v in sorted(cuenta.items())}
