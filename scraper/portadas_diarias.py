"""N9.481: ¿hace falta copiar portadas hoy? Lo usa .github/workflows/portadas.yml cada día, para que las portadas de los discos nuevos no dependan de
webs ajenas (Cover Art Archive tarda 6–8 s) hasta que termine la siguiente carga grande.

    python -m scraper.portadas_diarias --inicio=inicio.json --estado=estado_pipeline.json     → escribe «si» o «no» y el motivo"""
from __future__ import annotations

import json
import sys

from .config import cargar_config

# desde aquí la carga reescribe la web: copiar portadas a la vez chocaría al subir (site/data)
FASES_QUE_CHOCAN_DESDE = "clasificar_2"


def decidir(inicio: dict, estado: dict, minimo: int = 5) -> tuple[bool, str]:
    """`inicio`: el índice publicado; `estado`: data/estado_pipeline.json de la rama `datos`."""
    fuera = sum(1 for d in inicio.get("discos") or [] if d.get("portada") and not str(d["portada"]).startswith(("img/", "pa:", "dz:")))      # las de Deezer no se pueden copiar
    sin_miniaturas = not inicio.get("variantes_propias")
    if not estado.get("terminada") and ((estado.get("fases") or {}).get(FASES_QUE_CHOCAN_DESDE) or {}).get("estado") in ("en_curso", "hecha"):
        return False, "la carga grande ya va por el final y copia las portadas ella misma"
    if fuera < minimo and not sin_miniaturas:
        return False, f"solo {fuera} portadas vienen de fuera"
    return True, f"{fuera} portadas vienen de fuera" + ("; faltan las miniaturas" if sin_miniaturas else "")


def main() -> int:
    op = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in sys.argv[1:] if "=" in a}
    lee = lambda p: json.load(open(p, encoding="utf-8"))
    si, motivo = decidir(lee(op["--inicio"]), lee(op["--estado"]), int((cargar_config().get("portadas") or {}).get("diaria_minimo", 5)))
    print("si" if si else "no")
    print(motivo, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
