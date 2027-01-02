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


def fichas(carpetas: list[str]) -> list[str]:
    """Lo que tarda en abrirse un disco tocado al parar la página tras bajar deprisa, en cada máquina, con y sin nuestro código. Solo se enseña: con cuatro toques no se puede juzgar."""
    def dice(pasos: list | None) -> str:
        if not pasos:
            return "sin disco a mano"      # donde paró no había ninguno que tocar: no se ha tocado nada
        if pasos[0][1] != "nada":
            return "ya estaba abierta"
        return next((f"{t} ms" for t, que in pasos if que != "nada"), "no se abrió")

    casos: dict[str, list[str]] = {}
    for c in carpetas:
        with open(os.path.join(c, "medidas.json"), encoding="utf-8") as f:
            for r in json.load(f):
                if "disco" in r:
                    casos.setdefault(r["nombre"], []).append(dice(r["disco"]))
    return [f"{k:<14} abrir un disco: {' · '.join(v)}" for k, v in sorted(casos.items())]


def juicio(carpetas: list[str], tope: float) -> tuple[list[str], list[str]]:
    """Con las medidas de varias máquinas: cada lista, comparada con los mismos discos en una página sin nuestro código en SU máquina. Una máquina sola engaña (la misma web dio de 1 a 23 %), la media de la
    diferencia no. Devuelve lo que se dice y lo que no cumple: más de `tope` puntos por encima de la página sin código."""
    casos: dict[str, list[float]] = {}
    for c in carpetas:
        with open(os.path.join(c, "huecos.json"), encoding="utf-8") as f:
            medidas = json.load(f)
        pasadas: dict[str, list[float]] = {}
        for k, x in medidas.items():
            lista, normal, _ = k.partition("-normal")
            if normal:
                pasadas.setdefault(lista, []).append(x["sin_dibujar_pct"])
        medias = {k: sum(x) / len(x) for k, x in pasadas.items()}
        for k, x in medias.items():
            if k.startswith(("web-", "nueva-", "sin-codigo-")):
                casos.setdefault(k, []).append(x - medias["sin-codigo"])
    dice, mal = [], []
    for k, puntos in sorted(casos.items()):
        media = sum(puntos) / len(puntos)
        duda = (sum((x - media) ** 2 for x in puntos) / max(1, len(puntos) - 1) / len(puntos)) ** .5
        dice.append(f"{k:<14} {media:+.1f} ± {duda:.1f} puntos sobre la página sin código ({' · '.join(f'{x:+.1f}' for x in puntos)})")
        if media > tope and not k.startswith("sin-codigo") and (k.startswith("nueva-") or not any(x.startswith("nueva-") for x in casos)):      # al subir código juzga a la nueva; de noche, a la publicada
            mal.append(k)
    return dice, mal


if __name__ == "__main__":
    if sys.argv[1] == "--juicio":
        import yaml
        with open("data/presupuesto_rendimiento.yaml", encoding="utf-8") as f:
            tope = yaml.safe_load(f)["android_sin_dibujar_puntos_max"]
        # un emulador que no arranca no deja sin veredicto a los demás, pero con menos de tres no se juzga
        listas = [c for c in sorted(glob.glob(os.path.join(sys.argv[2], "*/"))) if all(os.path.exists(os.path.join(c, f)) for f in ("huecos.json", "medidas.json"))]
        if len(listas) < 3:
            sys.exit(f"Solo han acabado {len(listas)} móviles: con menos de tres no se puede juzgar")
        dice, mal = juicio(listas, tope)
        print("\n".join(fichas(listas)), "\n")
        print("\n".join(dice), f"\nNO CUMPLE (tope, {tope} puntos): {', '.join(mal)}" if mal else "\nEn el Android se dibuja como una página sin código")
        sys.exit(1 if mal or not dice else 0)
    todo = {}
    for v in sorted(glob.glob(os.path.join(sys.argv[1], "*.mp4"))):
        x = todo[os.path.basename(v)[:-4]] = mirar(v)
        print(os.path.basename(v), json.dumps(x))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(x["peor_segundo"]), "-i", v, "-frames:v", "1", v.replace(".mp4", "-peor.png")], check=False, timeout=60)
    with open(os.path.join(sys.argv[1], "huecos.json"), "w", encoding="utf-8") as f:
        json.dump(todo, f)
