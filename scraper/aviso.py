"""N9.81-A16: el texto del aviso que se deja en la petición #30 al terminar una carga (lo llama `.github/workflows/aviso.yml`).

    python -m scraper.aviso <id de la ejecución> <carpeta con los estados bajados de `datos`>

Solo usa la biblioteca estándar: el proceso de aviso no instala nada. Una carga entera y una «a la carta» (`--fases`) llevan cada una su
estado; se mira el de la ejecución que ha terminado (antes se leía siempre el de la grande y el aviso podía ser de otra carga)."""
from __future__ import annotations

import json
import os
import sys

ESTADOS = ("estado_pipeline.json", "estado_pipeline_manual.json")


def _leer(carpeta: str, nombre: str) -> dict:
    try:
        with open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def pasada_de(estado: dict, id_: str) -> dict | None:
    """La pasada de `estado` que hizo la ejecución `id_` de GitHub (el identificador lleva detrás el intento: «123-1»)."""
    return next((p for p in reversed(estado.get("pasadas") or []) if str(p.get("id") or "").split("-")[0] == str(id_)), None)


def texto(id_: str, estados: list[dict], fuentes: dict) -> str:
    st, pasada = next(((e, p) for e in estados if (p := pasada_de(e, id_))), ({}, None))
    if not pasada:
        return "No tocó ninguna carga (no había nada que hacer o se paró antes de empezar)."
    fases = st.get("fases") or {}
    out = []
    if st.get("parcial"):
        pend = ", ".join(n for n, f in fases.items() if f.get("estado") != "hecha")
        out.append(f"**CARGA PARCIAL** ({st.get('motivo_parcial') or 'sin motivo'}): no está completa; fases pendientes: {pend or 'las siguientes'}. "
                   "La próxima ejecución continúa desde ahí.")
    elif not st.get("terminada"):
        malas = ", ".join(n for n, f in fases.items() if f.get("estado") == "fallida")
        out.append(f"La carga sigue a medias{f'; ha fallado: {malas}' if malas else ''}.")
    out += [f"Aviso: {a}." for a in st.get("avisos") or []]
    rec = fases.get("recoger") or {}
    if rec.get("estado") == "hecha" and not rec.get("nota") and (rec.get("fin") or "") >= (pasada.get("fecha") or ""):       # leyó las fuentes en esta pasada
        nuevas = fuentes.get("bloqueadas_nuevas") or {}
        if nuevas:
            out.append("**Fuentes que han dejado de dejarse leer**: " + "; ".join(f"{n} ({m})" for n, m in nuevas.items())
                       + ". No se insiste: se avisa y se sigue con el resto.")
        if fuentes.get("aviso_fuentes_caidas"):
            out.append("Sin respuesta: " + ", ".join(fuentes["aviso_fuentes_caidas"]) + " (se releen en la próxima).")
    return " ".join(out)


def main(args: list[str]) -> int:
    id_, carpeta = args
    print(texto(id_, [_leer(carpeta, n) for n in ESTADOS], _leer(carpeta, "estado_fuentes.json")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
