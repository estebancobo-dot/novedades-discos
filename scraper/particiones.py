"""N9.324: datos y trabajo por PARTICIÓN de tiempo (mes, trimestre o año), para que nada versionado crezca con los años.

- `clave(fecha, por)`        → "2024", "2024-T1" o "2024-03" ("sin-fecha" si no hay fecha válida).
- `claves_ventana(...)`      → las particiones que cubre la ventana de años de la configuración.
- `escribir_trozos/leer_trozos` → un fichero `<clave>.jsonl.gz` por partición (atómico, como candidatos_io); ninguno crece más que su periodo.
- `huella(registros)` y el estado por partición (`pendientes`, `marcar`) → añadir 2024 ejecuta solo 2024: lo demás tiene la misma huella.
Todo se configura en data/config.yaml → `particiones` (por, anios). Aún no está conectado a discos/descartados (falta N9.324: enganchar
almacen/datos_io); candidatos_io ya parte por mes."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import shutil

SIN_FECHA = "sin-fecha"
EXT = ".jsonl.gz"
VALORES_POR = ("mes", "trimestre", "anio")
POR_DEFECTO = {"por": "mes", "anios": []}
_FECHA = re.compile(r"^(\d{4})(?:-(\d{2}))?")


def configuracion(config: dict | None = None) -> dict:
    """`particiones:` de data/config.yaml con valores por defecto. ValueError si `por` no es mes, trimestre o anio."""
    if config is None:
        from .config import cargar_config
        config = cargar_config()
    c = {**POR_DEFECTO, **(config.get("particiones") or {})}
    if c["por"] not in VALORES_POR:
        raise ValueError(f"particiones.por «{c['por']}» no válido; usa {', '.join(VALORES_POR)}")
    return c


def clave(fecha: str | None, por: str = "mes") -> str:
    m = _FECHA.match(str(fecha or ""))
    if not m:
        return SIN_FECHA
    a, mes = m.group(1), int(m.group(2) or 1)
    if not 1 <= mes <= 12:
        return SIN_FECHA
    if por == "anio":
        return a
    if por == "trimestre":
        return f"{a}-T{(mes - 1) // 3 + 1}"
    return f"{a}-{mes:02d}"


def claves_ventana(anios: list[int], por: str = "mes") -> list[str]:
    """Todas las particiones de los años dados, en orden."""
    out: list[str] = []
    for a in sorted(set(int(x) for x in anios)):
        out += [clave(f"{a}-{m:02d}", por) for m in range(1, 13)]
    return list(dict.fromkeys(out))


def partir(registros: list[dict], por: str = "mes", campo: str = "fecha") -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in registros:
        out.setdefault(clave(r.get(campo), por), []).append(r)
    return out


def _bytes(registros: list[dict]) -> bytes:
    cuerpo = "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for r in registros)
    return gzip.compress((cuerpo + "\n").encode("utf-8") if cuerpo else b"", mtime=0)


def escribir_trozos(carpeta: str, registros: list[dict], por: str = "mes", campo: str = "fecha") -> dict[str, str]:
    """Escribe un trozo por partición y quita los que ya no tienen registros. Atómico: carpeta temporal y renombrado. Devuelve {clave: huella}."""
    trozos = partir(registros, por, campo)
    tmp = carpeta.rstrip("/") + ".nuevo"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    for k, regs in trozos.items():
        with open(os.path.join(tmp, k + EXT), "wb") as f:
            f.write(_bytes(sorted(regs, key=lambda r: json.dumps(r, sort_keys=True))))
    viejo = carpeta.rstrip("/") + ".viejo"
    shutil.rmtree(viejo, ignore_errors=True)
    if os.path.isdir(carpeta):
        os.rename(carpeta, viejo)
    os.rename(tmp, carpeta)
    shutil.rmtree(viejo, ignore_errors=True)
    return {k: huella(v) for k, v in trozos.items()}


def leer_trozos(carpeta: str, claves: list[str] | None = None) -> list[dict]:
    """Lee todos los trozos (o solo las claves pedidas), en orden de clave."""
    out: list[dict] = []
    if not os.path.isdir(carpeta):
        return out
    for n in sorted(os.listdir(carpeta)):
        if not n.endswith(EXT) or (claves is not None and n[:-len(EXT)] not in claves):
            continue
        with gzip.open(os.path.join(carpeta, n), "rt", encoding="utf-8") as f:
            out += [json.loads(l) for l in f if l.strip()]
    return out


def huella(registros: list[dict]) -> str:
    h = hashlib.sha256()
    for l in sorted(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for r in registros):
        h.update(l.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()[:16]


def pendientes(estado: dict, huellas: dict[str, str]) -> list[str]:
    """Particiones por (re)hacer: las nuevas y las cuya huella de entrada cambió desde que se marcaron hechas."""
    hechas = (estado or {}).get("particiones") or {}
    return [k for k in sorted(huellas) if hechas.get(k, {}).get("huella") != huellas[k]]


def marcar(estado: dict, clave_: str, huella_: str, fin: str) -> dict:
    estado.setdefault("particiones", {})[clave_] = {"huella": huella_, "fin": fin}
    return estado
