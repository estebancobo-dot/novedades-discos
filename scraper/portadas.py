"""Portadas: de dónde sale cada una y cómo se abre. Las copias las hace una sola vía, scraper/portadas_anio.py, en el repositorio de su año (N9.503 y N9.681); la fase
`portadas` de la carga (`python -m scraper.portadas`) no copia nada: baja las listas de las que ya hay."""
from __future__ import annotations

import hashlib
import io
import re
import urllib.parse

from .config import cargar_config
from .ficheros import escribir

def guardar_atomico(destino: str, datos: bytes) -> None:
    with escribir(destino, "wb") as f:
        f.write(datos)


def es_de_deezer(url: str | None) -> bool:
    return "dzcdn.net/" in (url or "")


def fuente_pequena(portada: str | None, deezer: dict | None) -> str | None:
    """La dirección de la portada de un disco, la que da nombre a su copia: la de Bandcamp o la de su reseña y, si no hay otra, la de Deezer, que no se puede copiar (mensajes 686 y
    693: la nuestra siempre que exista, Deezer la última). Las de Cover Art Archive van antes que todas y se llaman como el disco (portadas_anio.origen)."""
    if not portada or not portada.startswith("http") or es_de_deezer(portada):
        return (deezer or {}).get("portada") or (portada if es_de_deezer(portada) else None)
    m = re.match(r"(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.(jpg|png)", portada)
    return f"{m.group(1)}_2.{m.group(2)}" if m else portada


def nombre_propia(fuente: str) -> str:
    # 14-dic: «v2» = copias de 400 px (las de 250 px se veían borrosas en móviles de alta densidad); al cambiar la etiqueta se rehacen todas
    return hashlib.sha1((fuente + "|v2").encode()).hexdigest()[:16]


def se_puede_copiar(fuente: str | None, no_copiar) -> bool:
    """N9.503: hay servicios cuyas condiciones prohíben guardar copia (Deezer): sus fotos se enseñan desde su sitio."""
    host = urllib.parse.urlparse(fuente or "").netloc
    return bool(fuente) and not any(host == h or host.endswith("." + h) for h in no_copiar or [])


def url_de_descarga(fuente: str) -> str:
    """De dónde bajar la imagen: Bandcamp tiene una mayor (_10 = 1.200 px y entera; _16 = 700 y recortada a un cuadrado) y WordPress guarda la original sin el «-250x250» (N9.596) ni el «cropped-» (N9.681: la tira de 1.200 × 630 que recorta KLOF) del nombre; reducir desde ahí sale más nítido."""
    if "bcbits.com" in fuente:
        return re.sub(r"^(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.", r"\1_10.", fuente)
    return re.sub(r"-\d{2,4}x\d{2,4}(\.\w{3,4})$", r"\1", fuente).replace("/cropped-", "/")


def abrir_srgb(datos: bytes):
    """La imagen en los colores de pantalla (sRGB) y sin el perfil de color dentro: Cover Art Archive deja en algunas el de
    imprenta (CMYK, de 0,5 a 2,7 MB) aunque la foto ya sea RGB (24-dic: 64 portadas de 10-30 KB pesaban medio mega y llegaban tarde)."""
    from PIL import Image, ImageCms
    im = Image.open(io.BytesIO(datos))
    perfil = im.info.get("icc_profile")
    if perfil:
        try:
            im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(perfil)), ImageCms.createProfile("sRGB"), outputMode="RGB")
        except (ImageCms.PyCMSError, OSError, ValueError):      # perfil roto o que no es del tipo de la imagen: sin él
            pass
    im = im.convert("RGB")
    im.info.pop("icc_profile", None)
    return im


def main() -> int:
    from .portadas_anio import apuntar_digitales, bajar_listas, navegador
    cfg = cargar_config()
    print(f"Discos con la portada de su edición digital: {apuntar_digitales(cfg)}")
    print(f"Portadas en los repositorios de cada año: {bajar_listas(cfg, navegador(cfg))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
