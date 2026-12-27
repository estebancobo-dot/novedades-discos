"""De quién viene cada dato de un disco (N9.692): se guarda al lado, en `<dato>_origen`, y viaja siempre con él. Qué datos lo llevan lo dice data/modelo.yaml (`apunta`)."""
from __future__ import annotations

CON_ORIGEN = ("sello", "idioma", "pistas", "canciones")      # la fecha también, pero sus tres campos se mueven juntos (fusion.FECHA)


def poner(d: dict, campo: str, valor, origen: str | None) -> None:
    d[campo], d[campo + "_origen"] = valor, origen if valor else None


def pasar(d: dict, otro: dict, campo: str) -> None:
    """El dato de otra ficha del mismo disco, con su origen."""
    d[campo] = otro.get(campo)
    if campo in CON_ORIGEN:
        d[campo + "_origen"] = otro.get(campo + "_origen")


def es_origen(campo: str) -> bool:
    """`sello_origen` no se copia suelto: diría que un sello leído hoy en una revista es de Deezer, y al quitar la ficha de Deezer se perdería."""
    return campo.endswith("_origen") and campo[:-len("_origen")] in CON_ORIGEN
