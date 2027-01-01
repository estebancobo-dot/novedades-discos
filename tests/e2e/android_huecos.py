"""Cuánto hueco liso se ve en el vídeo de la pantalla de un móvil: un cuadro de la mitad de una portada sin nada dentro. Lo usa movil.yml.   python android_huecos.py CARPETA"""
import glob
import json
import os
import subprocess
import sys

import numpy as np

ANCHO, ALTO, LADO, LISO = 206, 458, 50, 4.0


def huecos(imagen: np.ndarray) -> float:
    """De 0 a 1: parte de las dos columnas de portadas que es un color liso. Sin la barra de Chrome ni el menú de abajo."""
    lisos = [imagen[y:y + LADO, x:x + LADO].std(axis=(0, 1)).max() < LISO for x in (28, 126) for y in range(int(ALTO * .16), int(ALTO * .86) - LADO, 12)]
    return sum(lisos) / len(lisos)


def sin_nada(imagen: np.ndarray) -> float:
    """Parte de la pantalla en la que no hay ni fotos ni letras ni bordes, de lado a lado: no es que falte la foto, es que Chrome no ha llegado a dibujar."""
    filas = range(int(ALTO * .16), int(ALTO * .86) - 30, 10)
    return sum(imagen[y:y + 30, 6:-6].std(axis=(0, 1)).max() < LISO for y in filas) / len(filas)


def mirar(video: str) -> dict:
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=30,scale={ANCHO}:{ALTO}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True, timeout=300).stdout
    fotogramas = np.frombuffer(crudo, np.uint8).reshape(-1, ALTO, ANCHO, 3).astype(np.float32)
    h = np.array([huecos(f) for f in fotogramas])
    n = np.array([sin_nada(f) for f in fotogramas])
    distintas = 1 + int((np.abs(np.diff(fotogramas, axis=0)).mean(axis=(1, 2, 3)) > .5).sum())
    return {"segundos": round(len(h) / 30, 1), "imagenes_distintas": distintas, "sin_dibujar_pct": round(100 * float(n.mean()), 1), "hueco_medio_pct": round(100 * float(h.mean()), 1), "mas_de_un_cuarto_vacio_pct": round(100 * float((h > .25).mean()), 1),
            "peor_pct": round(100 * float(h.max()), 1), "peor_segundo": round(int(h.argmax()) / 30, 2)}


if __name__ == "__main__":
    for v in sorted(glob.glob(os.path.join(sys.argv[1], "*.mp4"))):
        x = mirar(v)
        print(os.path.basename(v), json.dumps(x))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(x["peor_segundo"]), "-i", v, "-frames:v", "1", v.replace(".mp4", "-peor.png")], check=False, timeout=60)
