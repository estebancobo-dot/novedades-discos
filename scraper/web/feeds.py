"""Sitemap, robots.txt, RSS y calendarios (.ics)."""
from __future__ import annotations

import datetime as dt
import os
from email.utils import format_datetime
from xml.sax.saxutils import escape
from ..ficheros import escribir
from . import comun
from .comun import _absoluta


def escribir_sitemap(base: str, claves: list[str], ids_disco: list[str] | None = None) -> int:
    """N9.97: `site/sitemap.xml` con la portada y todas las páginas `a/<clave>.html` y `d/<id>.html` (las direcciones llevan URL_WEB: un sitemap pide direcciones
    completas), y `robots.txt` que lo señala. Devuelve cuántas direcciones lista."""
    raiz = comun.URL_WEB or ""
    urls = [raiz or "./"] + [f"{raiz}a/{k}.html" for k in sorted(claves)] + [f"{raiz}d/{i}.html" for i in sorted(ids_disco or [])]          # N9.103-6.7: también las fichas
    with escribir(os.path.join(base, "sitemap.xml")) as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    if raiz:
        with escribir(os.path.join(base, "robots.txt")) as f:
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
        with escribir(os.path.join(base, "rss", f"{clave}.xml")) as f:
            f.write(xml)


# --------------------------------------------------------------- ICS
REFRESCO_ICS = "PT6H"                  # N9.106-C10: cada cuánto deben releer el calendario los clientes (RFC 7986 / Microsoft)


def _plegar(linea: str, maximo: int = 75) -> str:
    """RFC 5545 §3.1: líneas de ≤ 75 octetos, continuadas con CRLF + espacio (sin partir un carácter UTF-8)."""
    if len(linea.encode("utf-8")) <= maximo:
        return linea
    partes, actual, n = [], "", 0
    for c in linea:
        t = len(c.encode("utf-8"))
        if n + t > maximo:
            partes.append(actual)
            actual, n = " " + c, 1 + t
        else:
            actual += c
            n += t
    partes.append(actual)
    return "\r\n".join(partes)


def _calendario(nombre: str, discos: list[dict], actualizado: str, sello: str) -> str:
    sec = dt.date.fromisoformat(actualizado[:10]).toordinal()      # SEQUENCE creciente con cada generación: los clientes reemplazan el evento
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//novedades-discos//ES", "CALSCALE:GREGORIAN",
              "X-WR-CALNAME:" + _ics_txt(nombre),
              f"REFRESH-INTERVAL;VALUE=DURATION:{REFRESCO_ICS}", f"X-PUBLISHED-TTL:{REFRESCO_ICS}"]
    for d in discos:
        if d["fecha"] < actualizado or d.get("fecha_exacta") is False:      # sin día conocido no hay cita que poner (N9.704)
            continue
        dia = d["fecha"].replace("-", "")
        fin = (dt.date.fromisoformat(d["fecha"]) + dt.timedelta(days=1)).strftime("%Y%m%d")
        lineas += ["BEGIN:VEVENT", f"UID:{d['id']}@novedades-discos", f"DTSTAMP:{sello}", f"LAST-MODIFIED:{sello}",
                   f"SEQUENCE:{sec}", f"DTSTART;VALUE=DATE:{dia}", f"DTEND;VALUE=DATE:{fin}",
                   "SUMMARY:" + _ics_txt(f"{d['artista']} – {d['titulo']}"),
                   "DESCRIPTION:" + _ics_txt(d.get("sello") or ""), "END:VEVENT"]
    lineas.append("END:VCALENDAR")
    return "\r\n".join(_plegar(x) for x in lineas) + "\r\n"


def _ics(base, discos, familias, actualizado):
    os.makedirs(os.path.join(base, "cal"), exist_ok=True)
    sello = actualizado.replace("-", "")[:8] + "T000000Z"        # D.3.3: estable (dos ejecuciones dan el mismo fichero)
    grupos = {"todo": discos, **{fk: [d for d in discos if fk in d["familias"]] for fk in familias}}
    for clave, lista in grupos.items():
        txt = _calendario(f"Próximos discos · {familias.get(clave, {}).get('nombre', 'todo')}", lista, actualizado, sello)
        with escribir(os.path.join(base, "cal", f"{clave}.ics"), newline="") as f:
            f.write(txt)
    # N9.106-C10: un calendario por artista, solo si tiene algún disco por salir (`cal/a/<clave>.ics`)
    por_artista: dict[str, list[dict]] = {}
    for d in discos:
        if d["fecha"] >= actualizado and d.get("artista") and d.get("fecha_exacta") is not False:
            por_artista.setdefault(comun.clave_archivo(d["artista"]), []).append(d)
    carpeta = comun._carpeta_nueva(base, "cal/a")          # N9.548: nueva cada vez; el artista que ya no tiene nada por salir pierde su calendario
    for clave, lista in sorted(por_artista.items()):
        txt = _calendario(f"Próximos discos · {lista[0]['artista']}", sorted(lista, key=lambda x: x["fecha"]), actualizado, sello)
        with escribir(os.path.join(carpeta, f"{clave}.ics"), newline="") as f:
            f.write(txt)


def _ics_txt(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
