"""Muestras reales de las fuentes para tests/test_muestras_reales.py (N9.460):  python scripts/muestras_lectores.py [--pedir] [id …]

Recorta la primera página guardada de cada fuente (data/cache/http, o, con --pedir, una petición a la web con su ritmo y su robots.txt) a unas pocas entradas y apunta lo que el lector saca de ella
en tests/muestras/<id>.json. Se lanza a mano cuando una web cambia de diseño o cuando se cambian a propósito los patrones de una fuente; el cambio de lo
esperado se ve en el diff."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys

from scraper.config import RAIZ, cargar_config, cargar_yaml, ruta
from scraper.ficheros import escribir
from scraper.http import Navegador, Respuesta
from scraper.lectores import MACROS, leer_fuente

CARPETA = os.path.join(RAIZ, "tests", "muestras")
ATAJOS = cargar_yaml("data/fuentes.yaml").get("macros") or {}
ENTRADAS, MAXIMO = 4, 30_000
CAMPOS = ("artista", "titulo", "fecha", "fecha_tipo", "nota", "sello", "genero", "url", "anio", "posicion", "mencion")


class NavUna:
    """Sirve una sola página (la primera que se pide) y 404 para lo demás."""
    def __init__(self, pagina):
        self.pagina, self.url = pagina, None

    def get(self, url, **_):
        if self.url is None:
            self.url = url
        return Respuesta(url, 200, self.pagina) if url == self.url else Respuesta(url, 404, "")


def _solo_lista(cfg: dict) -> dict:
    """La fuente sin lo que pide otras páginas: la ficha de cada disco y el número de sus categorías."""
    cfg = {k: v for k, v in cfg.items() if k != "detalle" or not (v or {}).get("patrones")}
    if (cfg.get("wp_rest") or {}).get("categorias_nombre"):
        cfg["wp_rest"] = {k: v for k, v in cfg["wp_rest"].items() if k != "categorias_nombre"}
    return cfg


def leer(cfg: dict, pagina: str, hoy: dt.date) -> list[dict]:
    MACROS.update(ATAJOS)
    cfg = _solo_lista(cfg)
    items = leer_fuente(NavUna(pagina), cfg, hoy).items
    return [{c: str(v) for c in CAMPOS if (v := getattr(i, c, None)) not in (None, "", [])} for i in items]


def _corto(x, tope=300):
    """Lo que hace falta para leer una entrada, sin el texto completo del artículo."""
    if isinstance(x, dict):
        return {k: _corto(v, tope) for k, v in x.items() if k not in ("_links", "body_html", "variants", "options", "yoast_head", "yoast_head_json")}
    if isinstance(x, list):
        return [_corto(v, tope) for v in x[:30]]
    return re.sub(r"<[^>]*$", "", x[:tope]) if isinstance(x, str) else x


def recortar(cfg: dict, texto: str, hoy: dt.date) -> str | None:
    """La página más corta que sigue dando las primeras entradas."""
    if cfg["lector"] in ("wp_rest", "shopify"):
        d = json.loads(texto)
        lista = d if isinstance(d, list) else d["products"]
        n = next((n for n in range(1, len(lista) + 1) if len(leer(cfg, json.dumps(lista[:n] if d is lista else {"products": lista[:n]}), hoy)) >= ENTRADAS), len(lista))
        corta = [_corto(p) for p in lista[:n]]
        return json.dumps(corta if d is lista else {"products": corta}, ensure_ascii=False, indent=0)
    if cfg["lector"] == "rss":
        # sin el artículo: solo título, enlace, fecha, categorías y el principio del extracto
        entradas = re.findall(r"<(item|entry)\b.*?</\1>", texto, re.S) and [m[0] for m in re.finditer(r"<(item|entry)\b.*?</\1>", texto, re.S)]
        entradas = [re.sub(r"<(content(?::encoded)?|media:\w+|enclosure)\b[^>]*?(/>|>.*?</\1>)", "", e, flags=re.S) for e in entradas]
        entradas = [re.sub(r"(?s)<!\[CDATA\[(.{500}).*?\]\]>", lambda m: f"<![CDATA[{m[1]}]]>", e) for e in entradas]
        cab = texto[:texto.index("<item")] if "<item" in texto else texto[:texto.index("<entry")]
        cab, fin = re.sub(r"<image>.*?</image>", "", cab, flags=re.S), "</channel></rss>" if "<item" in texto else "</feed>"
        for n in range(1, len(entradas) + 1):
            t = cab + "\n".join(entradas[:n]) + fin
            if len(leer(cfg, t, hoy)) >= ENTRADAS or n == len(entradas):
                return t
        return None
    t = re.sub(r"(?s)<(script|style|svg|noscript|iframe)\b.*?</\1>|<!--.*?-->|<link\b[^>]*>", "", texto)
    if len(leer(cfg, t, hoy)) != len(leer(cfg, texto, hoy)):
        t = texto
    total = leer(cfg, t, hoy)
    if not total:
        return None
    meta, a, b = min(ENTRADAS, len(total)), 0, len(t)
    while b - a > 50:
        m = (a + b) // 2
        a, b = (a, m) if leer(cfg, t[:m], hoy)[:meta] == total[:meta] else (m, b)
    t, paso = t[:b], max(200, b // 40)
    i = 0
    while i < len(t):                                   # quita a trozos lo que sobra por delante (menús, cabeceras)
        u = t[:i] + t[i + paso:]
        if leer(cfg, u, hoy)[:meta] == total[:meta]:
            t = u
        else:
            i += paso
    return t


def main(args: list[str]) -> int:
    ids, config = [a for a in args if a != "--pedir"], cargar_config()
    nav = Navegador(config, RAIZ) if "--pedir" in args else None
    carpeta = ruta(config["rutas"]["cache_http"])
    os.makedirs(CARPETA, exist_ok=True)
    for cfg in cargar_yaml("data/fuentes.yaml")["fuentes"]:
        if ids and cfg["id"] not in ids or cfg.get("activa", True) is False or cfg["lector"] not in ("texto", "rss", "wp_rest", "shopify"):
            continue
        pagina = _primera(cfg, carpeta, nav)
        if not pagina:
            print(f"{cfg['id']}: sin página guardada")
            continue
        url, texto, hoy = pagina
        corta = recortar(cfg, texto, hoy)
        items = leer(cfg, corta, hoy) if corta else []
        if not items or len(corta) > MAXIMO:
            print(f"{cfg['id']}: no vale ({len(items)} entradas, {len(corta or '')} caracteres)")
            continue
        with escribir(os.path.join(CARPETA, f"{cfg['id']}.json")) as f:
            f.write(json.dumps({"url": url, "hoy": hoy.isoformat(), "espera": items, "pagina": corta}, ensure_ascii=False, indent=1) + "\n")
        print(f"{cfg['id']}: {len(items)} entradas, {len(corta)} caracteres")
    return 0


def _primera(cfg: dict, carpeta: str, real: Navegador | None):
    """La primera página de la fuente que esté en la caché (o se pueda pedir) y dé alguna entrada."""
    class Nav:
        hallada = None

        def get(self, url, **_):
            p = os.path.join(carpeta, hashlib.sha1(url.encode()).hexdigest() + ".json")
            if real and not self.hallada:
                self.hallada = (url, real.get(url, usar_cache=False, guardar=False).texto, dt.date.today())
            if self.hallada or not os.path.exists(p):
                return Respuesta(url, 404, "")
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            dia = dt.date.fromtimestamp(os.path.getmtime(p))
            if leer(cfg, d["texto"], dia):
                self.hallada = (url, d["texto"], dia)
            return Respuesta(url, 404, "")
    nav = Nav()
    leer_fuente(nav, _solo_lista(cfg), dt.date.today())
    return nav.hallada


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
