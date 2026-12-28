"""De quién viene cada dato de un disco (N9.692): se guarda al lado, en `<dato>_origen`, y viaja siempre con él. Qué datos lo llevan lo dice data/modelo.yaml (`apunta`)."""
from __future__ import annotations

CON_ORIGEN = ("sello", "idioma", "pistas", "canciones")      # la fecha también, pero sus tres campos se mueven juntos (fusion.FECHA)


def poner(d: dict, campo: str, valor, origen: str | None) -> None:
    d[campo], d[campo + "_origen"] = valor, origen if valor else None


def deducir(d: dict, mb: dict) -> None:
    """De quién es un dato guardado antes de que se apuntara, solo si se puede demostrar (`mb`: sus detalles en la copia de MusicBrainz). Un disco sin ficha allí
    tiene el sello de su fuente (el de Deezer se apunta desde el 29-nov) y el idioma de los títulos: contado en los datos del 20-dic, antes de leerlo así, 0 de 13.071
    con idioma estaban sin ficha. Lo que no se puede saber se queda sin origen y lo cuenta `modelo_de_datos`."""
    pistas = (d.get("deezer") or {}).get("pistas")
    for campo, origen in (("sello", "musicbrainz" if d.get("sello") in ("[no label]", *(mb.get("sellos") or [])) else None if d.get("mbid") else "fuente"),
                          ("idioma", None if d.get("mbid") else "titulos"),
                          ("pistas", "deezer" if pistas and d.get("pistas") == pistas else None)):
        if d.get(campo) and not d.get(campo + "_origen") and origen:
            d[campo + "_origen"] = origen


def sin_dueno(d: dict, campo: str) -> bool:
    """Un dato que está y no se sabe de quién es: cede ante el que hoy da la copia de MusicBrainz para ese mismo disco, que sí lo dice (28-dic: 468 sellos, 274 idiomas y 92 números de canciones)."""
    return campo in CON_ORIGEN and bool(d.get(campo)) and not d.get(campo + "_origen")


def pasar(d: dict, otro: dict, campo: str) -> None:
    """El dato de otra ficha del mismo disco, con su origen."""
    d[campo] = otro.get(campo)
    if campo in CON_ORIGEN:
        d[campo + "_origen"] = otro.get(campo + "_origen")


def es_origen(campo: str) -> bool:
    """`sello_origen` no se copia suelto: diría que un sello leído hoy en una revista es de Deezer, y al quitar la ficha de Deezer se perdería."""
    return campo.endswith("_origen") and campo[:-len("_origen")] in CON_ORIGEN
