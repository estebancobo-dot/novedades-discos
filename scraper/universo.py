"""N0.20/N0.23: el universo de discos del mundo, del volcado completo de MusicBrainz (libre).
Lee en streaming `mbdump.tar.bz2` (~8 GB; no se guarda en disco), se queda con los álbumes (tipo principal «Album», sin tipo
secundario) publicados desde `universo.desde`, cuenta por mes y apunta cuáles llevan etiquetas de NUESTROS géneros.
Escribe data/universo_mb.json, con el que se mide cuántos de esos discos tiene la web (validar: cobertura_universo).

    python -m scraper.universo               # descarga y procesa el último volcado (en GitHub, workflow universo.yml)
    python -m scraper.universo --archivo X   # procesa un .tar.bz2 local (pruebas)
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tarfile
from collections import Counter, defaultdict

from .ficheros import escribir
from .clasificar import Taxonomia
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Navegador
from .util import normalizar

BASE = "https://data.metabrainz.org/pub/musicbrainz/data/fullexport/"
TABLAS = {"release_group", "release_group_meta", "release_group_secondary_type_join", "release_group_tag", "tag", "artist_credit"}


def filas(f):
    for linea in f:
        yield linea.decode("utf-8", "replace").rstrip("\n").split("\t")


def leer(tars, desde_anio: int):
    """tars: uno o varios tarfile abiertos en modo streaming (las tablas se reparten entre `mbdump-derived` —meta, etiquetas— y
    `mbdump` —release_group, tipos, créditos—). → tablas ya filtradas."""
    if isinstance(tars, tarfile.TarFile):
        tars = [tars]
    rg, meta, sec, tags, tag_nombre, ac = {}, {}, set(), defaultdict(list), {}, {}
    for t in tars:
        tar = t() if callable(t) else t           # se abre justo antes de leerlo: una conexión abierta y parada la corta el servidor
        _leer_uno(tar, desde_anio, rg, meta, sec, tags, tag_nombre, ac)
    print(f"  release_group (álbumes) {len(rg)} · meta desde {desde_anio}: {len(meta)} · con tipo secundario {len(sec)} · "
          f"discos con etiquetas {len(tags)} · etiquetas {len(tag_nombre)} · créditos {len(ac)}", flush=True)
    return rg, meta, sec, tags, tag_nombre, ac


def _leer_uno(tar, desde_anio, rg, meta, sec, tags, tag_nombre, ac):
    for m in tar:
        nombre = m.name.rsplit("/", 1)[-1]
        if nombre not in TABLAS or not m.isfile():
            continue
        f = tar.extractfile(m)
        if nombre == "release_group":          # id, gid, name, artist_credit, type, comment, edits_pending, last_updated
            for c in filas(f):
                if len(c) > 4 and c[4] == "1":          # 1 = Album
                    rg[c[0]] = (c[1], c[2], c[3])
        elif nombre == "release_group_meta":     # id, release_count, año, mes, día, rating, rating_count
            for c in filas(f):
                if len(c) > 4 and c[2].isdigit() and int(c[2]) >= desde_anio:
                    meta[c[0]] = (int(c[2]), int(c[3]) if c[3].isdigit() else 0, int(c[4]) if c[4].isdigit() else 0)
        elif nombre == "release_group_secondary_type_join":     # release_group, secondary_type, created
            sec.update(c[0] for c in filas(f))
        elif nombre == "release_group_tag":      # release_group, tag, count, last_updated
            for c in filas(f):
                if len(c) > 2 and c[2].lstrip("-").isdigit() and int(c[2]) > 0 and (not meta or c[0] in meta):
                    tags[c[0]].append(c[1])
        elif nombre == "tag":                    # id, name, ref_count
            tag_nombre.update({c[0]: c[1] for c in filas(f) if len(c) > 1})
        elif nombre == "artist_credit":          # id, name, ...
            ac.update({c[0]: c[1] for c in filas(f) if len(c) > 1})


def resumen(rg, meta, sec, tags, tag_nombre, ac, es_nuestra) -> dict:
    meses, discos = Counter(), []
    con = Counter()
    for i, (gid, titulo, cred) in rg.items():
        if i not in meta or i in sec:
            continue
        a, m, d = meta[i]
        mes = f"{a}-{m:02d}" if m else f"{a}-00"
        meses[mes] += 1
        etq = [tag_nombre[t] for t in tags.get(i, []) if t in tag_nombre]
        nuestras = [e for e in etq if es_nuestra(e)]
        if nuestras:
            con[mes] += 1
            discos.append({"mbid": gid, "artista": ac.get(cred, ""), "titulo": titulo, "fecha": f"{a}-{m:02d}-{d:02d}" if m and d else mes,
                           "etiquetas": nuestras[:6]})
    return {"generado": dt.date.today().isoformat(),
            "meses": {k: {"albumes": meses[k], "con_etiquetas_nuestras": con[k]} for k in sorted(meses)},
            "discos": sorted(discos, key=lambda x: x["fecha"])}


def _leer_con_reintento(tar, desde: int, veces: int = 3):
    """La descarga (8 GB al vuelo, sin guardarla) se corta a veces: el 8-dic acabó en «unexpected end of data» y hubo que relanzarla a mano. Se empieza otra vez."""
    for intento in range(1, veces + 1):
        try:
            return leer(tar, desde)
        except (tarfile.ReadError, EOFError, OSError) as e:
            if intento == veces or not callable(tar[0]):      # un fichero local cortado no se arregla repitiendo
                raise
            print(f"  descarga cortada ({type(e).__name__}: {e}); intento {intento + 1} de {veces}", flush=True)


def main():
    cfg = cargar_config()
    u = cfg.get("universo") or {}
    desde = int(str(u.get("desde", "2025-01-01"))[:4])
    tax = Taxonomia(cargar_yaml(cfg["rutas"]["taxonomia"]))
    nuestras = lambda e: normalizar(e) in tax.alias or normalizar(e) in tax.genericas
    args = sys.argv[1:]
    if "--archivo" in args:
        tar = [tarfile.open(a, mode="r|bz2") for a in args[args.index("--archivo") + 1:] if not a.startswith("--")]
    else:
        nav = Navegador(cfg, RAIZ)         # N9.81-A8: una sola capa HTTP (ritmo, robots, bloqueo, reintentos)
        ultimo = nav.get(BASE + "LATEST", usar_cache=False).texto.strip()
        abrir = lambda n: tarfile.open(fileobj=nav.flujo(f"{BASE}{ultimo}/{n}").raw, mode="r|bz2")
        tar = [lambda: abrir("mbdump-derived.tar.bz2"), lambda: abrir("mbdump.tar.bz2")]      # el segundo pesa ~8 GB: va en streaming
    datos = resumen(*_leer_con_reintento(tar, desde), nuestras)
    with escribir(ruta(u.get("salida", "data/universo_mb.json"))) as f:
        f.write(json.dumps(datos, ensure_ascii=False, indent=1))
    print(sum(m["albumes"] for m in datos["meses"].values()), "álbumes,", len(datos["discos"]), "con etiquetas de nuestros géneros")


if __name__ == "__main__":
    main()
