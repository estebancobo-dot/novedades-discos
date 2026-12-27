"""N9.481 y N9.681: ¿hay portadas recién copiadas que la web aún no enseña? Las copian de día los repositorios de cada año (scraper/portadas_anio.py). Lo usa
.github/workflows/portadas.yml cada noche.

    python -m scraper.portadas_diarias --lista=portadas_anio.json --estado=estado_pipeline.json     → escribe «si» o «no» y el motivo"""
from __future__ import annotations

import json
import sys

from .config import cargar_config

# desde aquí la carga reescribe la web: copiar portadas a la vez chocaría al subir (site/data)
FASES_QUE_CHOCAN_DESDE = "artistas"


def decidir(lista: dict, indices: dict, estado: dict) -> tuple[bool, str]:
    """`lista`: data/portadas_anio.json de la rama `datos` (lo que conoce la web); `indices`: {repositorio: su indice.json publicado}; `estado`: data/estado_pipeline.json."""
    nuevas = sum(len(set(ids) - set(lista.get(repo) or {})) for repo, ids in indices.items())
    if not estado.get("terminada") and ((estado.get("fases") or {}).get(FASES_QUE_CHOCAN_DESDE) or {}).get("estado") in ("en_curso", "hecha"):
        return False, "la carga grande ya va por el final y baja las listas ella misma"
    return bool(nuevas), f"{nuevas} portadas copiadas que la web aún no enseña"


def main() -> int:
    from .imagenes import repositorio
    from .portadas_anio import navegador
    op = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in sys.argv[1:] if "=" in a}
    lee = lambda p: json.load(open(p, encoding="utf-8"))
    cfg = cargar_config()
    nav, pc = navegador(cfg), cfg["portadas_anio"]
    indices = {r: json.loads(nav.get(f"{repositorio(r)}/indice.json", usar_cache=False, guardar=False).texto) for r in pc["repositorios"]}
    si, motivo = decidir(lee(op["--lista"]), indices, lee(op["--estado"]))
    print("si" if si else "no")
    print(motivo, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
