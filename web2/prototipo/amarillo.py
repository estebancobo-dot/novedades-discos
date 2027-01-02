"""Cuánto se ve el fondo de la página (en fanzine, amarillo) en cada fotograma grabado por medir.cjs. Uso: python3 amarillo.py CARPETA…
Lo normal con todo dibujado es el último (ya parada); «de más» es lo que pasa de ahí. Cuenta igual en cualquier web: solo mira los píxeles."""
import glob, sys
from PIL import Image
def parte(f):
    im = Image.open(f).convert("RGB"); a, h = im.size; im = im.crop((0, int(h * .08), a, int(h * .88))); px = im.tobytes(); n = len(px) // 3
    return 100 * sum(abs(px[i] - 255) < 12 and abs(px[i + 1] - 247) < 12 and abs(px[i + 2] - 168) < 22 for i in range(0, len(px), 3)) / n
for d in sys.argv[1:]:
    v = [parte(f) for f in sorted(glob.glob(d + "/*.jpg"))]; u = v[-1]; mas = [max(0, x - u) for x in v]
    print(d.split("/")[-1], "fotogramas", len(v), "| parada", round(u), "% | de más, media", round(sum(mas) / len(mas), 1), "| con más de 25 puntos de más:", round(100 * sum(x > 25 for x in mas) / len(mas), 1), "% | el peor", round(max(v)), "%")
