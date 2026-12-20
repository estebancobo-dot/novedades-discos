"""Sitemap, robots.txt, RSS y calendarios (.ics)."""
from __future__ import annotations

import datetime as dt
import os
from email.utils import format_datetime
from xml.sax.saxutils import escape
from . import comun
from .comun import _absoluta


def escribir_sitemap(base: str, claves: list[str], ids_disco: list[str] | None = None) -> int:
    """N9.97: `site/sitemap.xml` con la portada y todas las páginas `a/<clave>.html` y `d/<id>.html` (las direcciones llevan URL_WEB: un sitemap pide direcciones
    completas), y `robots.txt` que lo señala. Devuelve cuántas direcciones lista."""
    raiz = comun.URL_WEB or ""
    urls = [raiz or "./"] + [f"{raiz}a/{k}.html" for k in sorted(claves)] + [f"{raiz}d/{i}.html" for i in sorted(ids_disco or [])]          # N9.103-6.7: también las fichas
    with open(os.path.join(base, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    if raiz:
        with open(os.path.join(base, "robots.txt"), "w", encoding="utf-8") as f:
            f.write(f"User-agent: *\nAllow: /\n\nSitemap: {raiz}sitemap.xml\n")
    return len(urls)


def _rss(base, discos, familias, nombres_sub, actualizado, max_ficheros=40, subgeneros_min_discos=0):
    """N9.103-6.11: un RSS de «todo», uno por familia y los de los subgéneros más grandes (con al menos `subgeneros_min_discos` discos y, en total, no más de
    `max_ficheros` ficheros; web.rss en data/config.yaml). Los subgéneros pequeños no tienen RSS (sus discos están en el de su familia). Los RSS que sobran de
    una generación anterior se borran. Cada uno lleva `atom:link rel=self` cuando hay URL_WEB."""
    carpeta = os.path.join(base, "rss")
    os.makedirs(carpeta, exist_ok=True)
    grupos = {"todo": ("Todas las novedades", discos)}
    for fk, fd in familias.items():
        grupos[fk] = (fd["nombre"], [d for d in discos if fk in d["familias"]])
    subs = {sid: (nombre, [d for d in discos if sid in d["subgeneros"]]) for sid, nombre in nombres_sub.items()}
    grandes = sorted((s for s in subs if len(subs[s][1]) >= subgeneros_min_discos and subs[s][1] and s not in grupos), key=lambda s: (-len(subs[s][1]), s))
    for sid in grandes[:max(0, int(max_ficheros) - len(grupos))]:
        grupos[sid] = subs[sid]
    for f in os.listdir(carpeta):
        if f.endswith(".xml") and f[:-4] not in grupos:
            os.remove(os.path.join(carpeta, f))
    for clave, (titulo, lista) in grupos.items():
        items = []
        for d in sorted(lista, key=lambda x: x["fecha"], reverse=True)[:100]:
            enlace = f"{comun.URL_WEB}#disco={d['id']}" if comun.URL_WEB else d["enlaces"].get("musicbrainz", "")
            fecha = dt.datetime.fromisoformat(d["fecha"] + "T12:00:00+00:00")
            subs = ", ".join(nombres_sub.get(s, s) for s in d["subgeneros"])
            desc = f"{d['fecha']} · {d.get('sello') or ''} · {subs}"
            foto = _absoluta(d.get("portada"))
            img = f'<img src="{escape(foto)}" alt=""/><br/>' if foto else ""
            items.append(f"<item><title>{escape(d['artista'])} – {escape(d['titulo'])}</title>"
                         f"<link>{escape(enlace)}</link><guid isPermaLink=\"false\">{escape(d['id'])}</guid>"
                         f"<pubDate>{format_datetime(fecha)}</pubDate>"
                         f"<description><![CDATA[{img}{escape(desc)}]]></description></item>")
        propio = f'<atom:link href="{escape(comun.URL_WEB)}rss/{clave}.xml" rel="self" type="application/rss+xml"/>' if comun.URL_WEB else ""
        xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>' + propio +
               f"<title>Cara A · {escape(titulo)}</title><link>{escape(comun.URL_WEB)}</link>"
               f"<description>Álbumes nuevos: {escape(titulo)}</description><language>es</language>"
               f"<lastBuildDate>{format_datetime(dt.datetime.fromisoformat(actualizado + 'T06:00:00+00:00'))}</lastBuildDate>"
               + "".join(items) + "</channel></rss>")
        with open(os.path.join(base, "rss", f"{clave}.xml"), "w", encoding="utf-8") as f:
            f.write(xml)


# --------------------------------------------------------------- ICS
def _ics(base, discos, familias, actualizado):
    os.makedirs(os.path.join(base, "cal"), exist_ok=True)
    sello = actualizado.replace("-", "")[:8] + "T000000Z"        # D.3.3: estable (dos ejecuciones dan el mismo fichero)
    grupos = {"todo": discos, **{fk: [d for d in discos if fk in d["familias"]] for fk in familias}}
    for clave, lista in grupos.items():
        lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//novedades-discos//ES", "CALSCALE:GREGORIAN",
                  f"X-WR-CALNAME:Próximos discos · {familias.get(clave, {}).get('nombre', 'todo')}"]
        for d in lista:
            if d["fecha"] < actualizado:
                continue
            dia = d["fecha"].replace("-", "")
            fin = (dt.date.fromisoformat(d["fecha"]) + dt.timedelta(days=1)).strftime("%Y%m%d")
            lineas += ["BEGIN:VEVENT", f"UID:{d['id']}@novedades-discos", f"DTSTAMP:{sello}",
                       f"DTSTART;VALUE=DATE:{dia}", f"DTEND;VALUE=DATE:{fin}",
                       "SUMMARY:" + _ics_txt(f"{d['artista']} – {d['titulo']}"),
                       "DESCRIPTION:" + _ics_txt(d.get("sello") or ""), "END:VEVENT"]
        lineas.append("END:VCALENDAR")
        with open(os.path.join(base, "cal", f"{clave}.ics"), "w", encoding="utf-8", newline="") as f:
            f.write("\r\n".join(lineas) + "\r\n")


def _ics_txt(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
