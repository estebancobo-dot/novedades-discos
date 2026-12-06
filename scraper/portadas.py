"""Copia a site/img/caa/ las portadas pequeñas de Cover Art Archive:  python -m scraper.portadas

Cover Art Archive encadena redirecciones (coverartarchive → archive.org → servidor) y cada portada tarda 1–2 s en llegar
(medido con Lighthouse y con el navegador). Con la miniatura (250 px) en la propia web, que sirve GitHub Pages, la
tarjeta aparece de golpe. Solo se copian las que la web usaría (sin portada de Deezer). Una ejecución baja como mucho
`portadas.max_por_ejecucion` y a un ritmo de una por `portadas.intervalo` segundos; el resto, en la siguiente. Las que
Cover Art Archive no tiene (404) se apuntan en data/portadas_sin.json y no se piden más hasta pasados `reintento_dias`."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request

from .config import cargar_config, ruta

RX_CAA = re.compile(r"https://coverartarchive\.org/release-group/([0-9a-f-]{36})/front-250$")
CARPETA = "site/img/caa"


def pendientes(discos: list[dict], existentes: set[str], sin: dict, hoy: dt.date, reintento_dias: int) -> list[str]:
    """Identificadores de MusicBrainz cuya portada pequeña conviene copiar y aún no está copiada."""
    ids = []
    for d in discos:
        if (d.get("deezer") or {}).get("portada"):
            continue                                  # la web usa la de Deezer (su CDN responde en un paso)
        m = RX_CAA.match(d.get("portada") or "")
        if not m or m.group(1) in existentes or m.group(1) in ids:
            continue
        ultimo = sin.get(m.group(1))
        if ultimo and (hoy - dt.date.fromisoformat(ultimo)).days < reintento_dias:
            continue
        ids.append(m.group(1))
    return ids


def main() -> int:
    cfg = cargar_config()
    pc = cfg.get("portadas") or {}
    hoy = dt.date.today()
    discos = json.load(open(ruta(cfg["rutas"]["discos"]), encoding="utf-8"))
    os.makedirs(ruta(CARPETA), exist_ok=True)
    existentes = {f[:-4] for f in os.listdir(ruta(CARPETA)) if f.endswith(".jpg")}
    p_sin = ruta("data/portadas_sin.json")
    sin = json.load(open(p_sin, encoding="utf-8")) if os.path.exists(p_sin) else {}
    cola = pendientes(discos, existentes, sin, hoy, int(pc.get("reintento_dias", 60)))[: int(pc.get("max_por_ejecucion", 600))]
    print(f"Portadas: {len(existentes)} copiadas, {len(cola)} por copiar en esta ejecución")
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"
    bajadas = 0
    for mbid in cola:
        url = f"https://coverartarchive.org/release-group/{mbid}/front-250"
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=30)
            datos = r.read()
            if r.headers.get_content_type() not in ("image/jpeg", "image/png") or len(datos) < 500:
                raise ValueError("no es una imagen")
            with open(ruta(f"{CARPETA}/{mbid}.jpg"), "wb") as f:
                f.write(datos)
            bajadas += 1
        except urllib.error.HTTPError as e:
            if e.code in (404, 400):
                sin[mbid] = hoy.isoformat()
            elif e.code in (403, 429, 503):
                print(f"Cover Art Archive responde {e.code}: se para (se sigue en la próxima ejecución)")
                break
        except (urllib.error.URLError, ValueError, TimeoutError):
            pass
        time.sleep(float(pc.get("intervalo", 1.2)))
    with open(p_sin, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(sin.items())), f, indent=0)
    print(f"Portadas copiadas ahora: {bajadas}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
