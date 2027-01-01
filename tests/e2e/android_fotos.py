"""Las mismas portadas en varios formatos, para saber cuál tarda menos en dibujarse en el móvil. Lo usa movil.yml.   python android_fotos.py https://…/portadas-AAAA/ CARPETA"""
import io
import json
import os
import sys
import time
import urllib.request

from PIL import Image

FORMATOS = {"avif-800": None, "avif-500": (500, "AVIF", {"quality": 60}), "jpg-800": (800, "JPEG", {"quality": 88}), "webp-800": (800, "WEBP", {"quality": 86})}

CUANTAS = 150


def bajar(u: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; generic-reader)"}), timeout=30) as r:      # noqa: S310
        return r.read()


if __name__ == "__main__":
    grandes = [i for i, lado in sorted(json.loads(bajar(sys.argv[1] + "indice.json")).items()) if lado >= 800]
    for n, i in enumerate(grandes[:CUANTAS]):
        datos = bajar(f"{sys.argv[1]}p/{i[:2]}/{i}-800.avif")
        im = Image.open(io.BytesIO(datos)).convert("RGB")
        for nombre, f in FORMATOS.items():
            os.makedirs(os.path.join(sys.argv[2], nombre), exist_ok=True)
            destino = os.path.join(sys.argv[2], nombre, f"{n:03}.{nombre.split('-')[0]}")
            if f is None:
                with open(destino, "wb") as s:
                    s.write(datos)
            else:
                im.resize((f[0], f[0]), Image.Resampling.LANCZOS).save(destino, f[1], **f[2])
        time.sleep(.1)
