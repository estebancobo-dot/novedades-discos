"""Prepara los datos de la web:  python -m scraper.web

Lee data/discos.json y data/taxonomia.yaml y escribe en site/:
  data/discos.json   lo que la web necesita (incluida la taxonomía: los filtros se
                     construyen solos al añadir familias o subgéneros)
  rss/*.xml          un RSS por familia y por subgénero (y uno con todo)
  cal/*.ics          calendario de "próximamente" por familia (para suscribirse)
"""
from __future__ import annotations

import datetime as dt
import json
import hashlib
import heapq
import os
import sys
import shutil
import unicodedata
import re
from email.utils import format_datetime
from urllib.parse import quote
from xml.sax.saxutils import escape

from .clasificar import Taxonomia, cargar_mapeo
from .util import normalizar
from .config import cargar_config, cargar_yaml, ruta
from .portadas import fuente_pequena, ruta_propia, ventana_desde

URL_WEB = os.environ.get("URL_WEB", "")
TROZOS_FICHA = 32      # N3.2: los detalles de cada mes se reparten en 32 archivos pequeños (site/data/fichas/AAAA-MM-NN.json): abrir un disco baja ~10 KB, no 0,3 MB


def trozo_ficha(id_: str) -> int:
    """FNV-1a de 32 bits sobre las unidades UTF-16 del id; debe coincidir con trozoFicha() de site/app.js."""
    h = 0x811C9DC5
    datos = id_.encode("utf-16-le")
    for i in range(0, len(datos), 2):
        h ^= datos[i] | (datos[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h % TROZOS_FICHA


# Campos que solo usa la ficha: van en site/data/fichas/AAAA-MM-NN.json, no en el índice.
CAMPOS_FICHA = ("confianza", "confianza_n", "portada_grande", "pistas", "idioma", "deezer_id", "dicen", "resenas", "fuentes", "enlaces", "etiquetas",
                "canciones", "oyentes", "puesto_anio", "creditos", "portada_alt")          # N9.103-6.5: el respaldo de la portada ya no va en el índice (−8 %): la web lo pide solo si la portada falla


# Datos opcionales del artista que añade otro agente (artistas.py): si están se llevan al fichero del artista, si no no pasa nada
CAMPOS_ARTISTA_OPCIONALES = ("fin", "genero", "miembros", "colaboraciones", "bio")


ROLES_CON_FECHA_DE_LANZAMIENTO = ("listado", "sello")    # una reseña o una noticia dan la fecha en que se publicó, no la del disco


_SIN_LANZAMIENTO: set | None = None


def _ids_sin_lanzamiento() -> set:
    """Fuentes cuya fecha no es la de salida del disco (fecha_es: alta, publicacion o ninguna en data/fuentes.yaml)."""
    global _SIN_LANZAMIENTO
    if _SIN_LANZAMIENTO is None:
        try:
            f = cargar_yaml("data/fuentes.yaml") or {}
            lista = f.get("fuentes", []) if isinstance(f, dict) else f
            _SIN_LANZAMIENTO = {x["id"] for x in lista if x.get("fecha_es") in ("alta", "publicacion", "ninguna")}
        except Exception:
            _SIN_LANZAMIENTO = set()
    return _SIN_LANZAMIENTO


def _da_lanzamiento(x: dict) -> bool:
    return bool(x.get("fecha")) and x.get("rol") in ROLES_CON_FECHA_DE_LANZAMIENTO and x.get("id") not in _ids_sin_lanzamiento()


def confianza_fecha(d: dict) -> tuple[str, int]:
    """K5 / P7: cuánto se fía uno de la fecha de un disco, según cuántas pruebas independientes coinciden con ella:
    las fuentes que la dan y coinciden con la fecha publicada, y MusicBrainz si la fecha es suya y exacta.
    2 o más → «alta»; 1 → «media»; ninguna → «baja»."""
    coinciden = {x.get("id") for x in d.get("fuentes", []) if _da_lanzamiento(x) and x["fecha"] == d.get("fecha")}
    n = len(coinciden) + (1 if d.get("fecha_origen") == "musicbrainz" and d.get("fecha_exacta", True) else 0)
    return ("alta" if n >= 2 else "media" if n == 1 else "baja"), n


def exactitud_fuentes(discos: list[dict]) -> dict:
    """Por fuente: de los discos en que da fecha, en cuántos coincide con la publicada (se guarda en
    data/confianza_fuentes.json cada vez que se construye la web)."""
    cuenta: dict = {}
    for d in discos:
        for x in d.get("fuentes", []):
            if _da_lanzamiento(x):
                c = cuenta.setdefault(x["id"], [0, 0])
                c[0] += 1
                c[1] += 1 if x["fecha"] == d.get("fecha") else 0
    return {k: {"con_fecha": v[0], "coinciden": v[1], "exactitud": round(100 * v[1] / v[0], 1)} for k, v in sorted(cuenta.items())}


# D.3.4: con `_ATOMICO` (lo activa main) cada carpeta generada se escribe en site/.nuevo/ y se cambia por la anterior al terminar todo:
# si la generación se corta a mitad, fichas/, anio/, artistas/, a/ y d/ anteriores siguen intactos.
_ATOMICO = False
_PENDIENTES: list[tuple[str, str]] = []


def _carpeta_nueva(base: str, rel: str) -> str:
    destino = os.path.join(base, rel)
    if _ATOMICO:
        tmp = os.path.join(base, ".nuevo", rel.replace("/", "__"))
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        _PENDIENTES.append((tmp, destino))
        return tmp
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    os.makedirs(destino)
    return destino


def _intercambiar_carpetas(base: str) -> None:
    for tmp, destino in _PENDIENTES:
        if os.path.isdir(destino):
            shutil.rmtree(destino)
        os.replace(tmp, destino)
    _PENDIENTES.clear()
    shutil.rmtree(os.path.join(base, ".nuevo"), ignore_errors=True)


def clave_archivo(nombre: str | None) -> str:
    """Nombre del archivo de un artista (site/data/artistas/<clave>.json). Debe coincidir con claveArtista() de
    site/app.js: sin acentos, en minúsculas y con guiones."""
    s = unicodedata.normalize("NFD", nombre or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    k = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return k or clave_respaldo(nombre)


def clave_respaldo(nombre: str | None) -> str:
    """Clave de los nombres sin letras latinas (japonés, cirílico, árabe…: antes quedaban en «» y sin página). «u-» y dos
    sumas (FNV-1a y djb2, 32 bits) del nombre en NFC y minúsculas, sobre sus unidades UTF-16: debe coincidir con claveRespaldo() de site/app.js."""
    t = unicodedata.normalize("NFC", nombre or "").strip().lower()
    if not t:
        return ""
    import struct
    u = struct.unpack(f"<{len(t.encode('utf-16-le')) // 2}H", t.encode("utf-16-le"))
    a, b = 0x811C9DC5, 5381
    for c in u:
        a = ((a ^ c) * 0x01000193) & 0xFFFFFFFF
        b = (b * 33 + c) & 0xFFFFFFFF
    return f"u-{a:08x}{b:08x}"


def etiquetas_visibles(d: dict, tax_obj, mapeo: dict, maximo: int = 10) -> list[str]:
    """Etiquetas de estilo que las fuentes dan al disco (como los descriptores de RYM o los estilos
    de AllMusic). Solo las que se sabe que son estilos musicales: alias de la taxonomía, genéricas
    o etiquetas ya mapeadas a un subgénero. Fuera lugares, personas, sellos y ruido de los feeds."""
    vistas, out = set(), []
    for e in d.get("etiquetas_originales", []) + d.get("etiquetas_musicbrainz_bandcamp", [])[:8]:
        n = normalizar(e)
        if not n or n in vistas or len(n) > 30:
            continue
        m = mapeo.get(n) or {}
        if not (n in tax_obj.alias or n in tax_obj.genericas or m.get("subgenero") not in (None, "", "ninguno", "pendiente")):
            continue
        vistas.add(n)
        out.append(e.strip().lower() if e.isupper() else e.strip())
        if len(out) >= maximo:
            break
    return out     # p. ej. https://usuario.github.io/novedades-discos/


def hosts_imagen() -> list[str]:
    """N9.102-4.2 (W2): hosts de los que se aceptan portadas (data/presupuesto_rendimiento.yaml → imagen_hosts). Una entrada con «.» delante vale para todo el dominio.
    Sin fichero o sin la clave no se cierra nada (carpetas de prueba)."""
    try:
        return [str(h).lower() for h in (cargar_yaml("data/presupuesto_rendimiento.yaml") or {}).get("imagen_hosts") or []]
    except OSError:
        return []


def portada_permitida(url: str | None, hosts: list[str] | None = None) -> str | None:
    """La dirección si se puede enseñar tal cual: una copia propia (img/…), una abreviada (dz:, caa:) o de un host de la lista cerrada; si no, None."""
    if not url:
        return None
    hosts = hosts_imagen() if hosts is None else hosts
    if not hosts or not re.match(r"https?://", url):
        return url
    h = (re.match(r"https?://([^/:?#]+)", url) or [None, ""])[1].lower()
    return url if any(h.endswith(x) if x.startswith(".") else h == x for x in hosts) else None


def _portadas(url: str | None, deezer: dict | None) -> tuple[str | None, str | None]:
    """(pequeña, grande). N9.104: si hay copia propia en webp (site/img/p/<hash>.webp, scraper/portadas.py) la pequeña es esa: sale de nuestro dominio."""
    peq, gra = _portadas_remotas(url, deezer)
    propia = ruta_propia(fuente_pequena(url, deezer))
    if propia and os.path.exists(ruta("site/" + propia)):
        return propia, gra or peq
    return peq, gra


def _portadas_remotas(url: str | None, deezer: dict | None) -> tuple[str | None, str | None]:
    # Deezer primero si la tiene: su CDN la sirve en un paso; Cover Art Archive encadena redirecciones
    # (coverartarchive → archive.org → servidor), lo que retrasa la primera imagen (medido con Lighthouse).
    if deezer and deezer.get("portada"):
        return deezer["portada"], deezer.get("portada_grande") or deezer["portada"]
    if not url:
        return None, None
    if "coverartarchive.org" in url:
        m = re.search(r"release-group/([0-9a-f-]{36})/front-250$", url)
        if m and os.path.exists(ruta(f"site/img/caa/{m.group(1)}.jpg")):       # copia propia (scraper/portadas.py)
            return f"img/caa/{m.group(1)}.jpg", url.replace("front-250", "front-500")
        return url, url.replace("front-250", "front-500")
    m = re.match(r"(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.(jpg|png)", url)
    if m:  # Bandcamp: _2 = 350 px, _16 = 700 px
        return f"{m.group(1)}_2.{m.group(2)}", f"{m.group(1)}_16.{m.group(2)}"
    if url.startswith("http") and not re.match(r"https://(is\d-ssl\.mzstatic\.com|cdn-images\.dzcdn\.net)/", url):
        n = hashlib.sha1(url.encode()).hexdigest()[:16]                       # portada de revista copiada (scraper/portadas.py)
        if os.path.exists(ruta(f"site/img/ext/{n}.jpg")):
            return f"img/ext/{n}.jpg", f"img/ext/{n}.jpg"
    return url, url


def nota_10(texto: str | None) -> float | None:
    """'7.5/10' → 7.5 · '4/5' → 8.0 · '85%' → 8.5 · '9' → None (sin escala)."""
    if not texto:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*/\s*(\d+)", texto)
    if m:
        v, escala = float(m.group(1).replace(",", ".")), float(m.group(2))
        return round(v * 10 / escala, 1) if escala in (5, 10, 100) and v <= escala else None
    m = re.search(r"(\d{1,3})\s*%", texto)
    return round(int(m.group(1)) / 10, 1) if m else None


def expandir_portada(u: str | None) -> str | None:
    """Lo contrario de compactar_portada(): "dz:<id>" / "caa:<id>" → dirección completa. Debe coincidir con expandirPortada() de site/app.js.
    N9.94 (F1): discos.json lleva las portadas abreviadas y la previa de index.html las escribía tal cual (src="dz:…", que ningún navegador entiende)."""
    if not u:
        return u
    if u.startswith("caa:"):
        return f"https://coverartarchive.org/release-group/{u[4:]}/front-250"
    if u.startswith("dz:"):
        return f"https://cdn-images.dzcdn.net/images/cover/{u[3:]}/250x250-000000-80-0-0.jpg"
    return u


def marcar_modo(base: str, modo: str, **extra) -> None:
    """site/data/generado.json: qué se generó la última vez («completa» o «previa»). La validación en vivo lo lee para comprobar solo lo que ese
    modo genera (la previa no escribe las páginas de disco: no tiene sentido decir que «faltan»)."""
    os.makedirs(os.path.join(base, "data"), exist_ok=True)
    with open(os.path.join(base, "data/generado.json"), "w", encoding="utf-8") as f:
        json.dump({"modo": modo, **extra}, f, ensure_ascii=False)


def regenerar_previa():
    """Solo la previa y la precarga de index.html, a partir de site/data/discos.json (los datos con los que se publica).
    Durante una carga larga la rama `datos` puede traer el index.html de otra fase; esto lo deja coherente con los datos
    sin recalcular nada más (python -m scraper.web --previa; lo usan Pruebas y Publicar)."""
    base = ruta("site")
    with open(os.path.join(base, "data/discos.json"), encoding="utf-8") as f:
        datos = json.load(f)
    discos = datos["discos"]
    niveles = interes({d["id"]: d.get("fama") or 0 for d in discos})        # los puntos no van en el índice: se recalculan igual que en main()
    for d in discos:
        d["interes"] = niveles[d["id"]]
        d.setdefault("resenas", [0] * int(d.get("n_resenas") or 0))
        for k in ("portada", "portada_alt"):        # N9.94 (F1): discos.json las lleva abreviadas; la previa necesita direcciones completas
            if d.get(k):
                d[k] = expandir_portada(d[k])
    _precargar_portadas(base, discos, datos["actualizado"])
    _previa_portada(base, discos, datos["actualizado"], int(((cargar_config().get("web") or {}).get("previa_tarjetas", 6))))
    _versionar_shell(base)
    if not os.path.isdir(os.path.join(base, "d")):
        marcar_modo(base, "previa")                 # sin páginas de disco: la validación no las exige
    print("previa de index.html regenerada con", len(discos), "discos")


def exigir_entradas(rutas: list[str], permitir: bool) -> None:
    """D.3.6: avisos en lugar de silencio. Sin artistas.json, popularidad.json o fama_artistas.json la web saldría sin origen, sin oyentes y sin
    fama (y se publicaría igual): falla con un mensaje claro. `--permitir-ausentes` (pruebas con datos mínimos) lo deja en aviso."""
    faltan = [r for r in rutas if not os.path.exists(r)]
    if not faltan:
        return
    msg = "Faltan datos de entrada de la web: " + ", ".join(os.path.relpath(r, ruta("")) for r in faltan)
    if permitir:
        print("AVISO: " + msg, file=sys.stderr)
        return
    raise SystemExit(msg + " (¿falta superponer la rama datos? python -m scraper.ramas superponer)")


def main():
    if "--previa" in sys.argv:
        return regenerar_previa()
    global _ATOMICO
    config = cargar_config()
    _ATOMICO = True
    _PENDIENTES.clear()
    shutil.rmtree(ruta("site/.nuevo"), ignore_errors=True)
    tax = cargar_yaml(config["rutas"]["taxonomia"])
    with open(ruta(config["rutas"]["discos"]), encoding="utf-8") as f:
        discos = json.load(f)
    estado_p = ruta(config["rutas"]["estado_fuentes"])
    actualizado = dt.date.today().isoformat()
    if os.path.exists(estado_p):
        with open(estado_p, encoding="utf-8") as f:
            actualizado = json.load(f).get("fecha", actualizado)
    tax_obj = Taxonomia(tax)
    cfg_fuentes = {f["id"]: f for f in (cargar_yaml(config["rutas"]["fuentes"]).get("fuentes") or []) if f.get("id")}
    mapeo = cargar_mapeo(ruta(config["rutas"]["mapeo_etiquetas"]))
    idiomas = (config.get("web") or {}).get("idiomas") or ["es"]
    familias, nombres_sub, prestados = {}, {}, {}
    for fk, fd in tax["familias"].items():
        familias[fk] = {"nombre": fd["nombre"], "corto": fd.get("nombre_corto", fd["nombre"]),
                        **_traducciones(idiomas, nombre=_en_idiomas(fd, "nombre", idiomas),
                                        corto=_en_idiomas(fd, "nombre_corto", idiomas)),
                        "grupos": [
            {"nombre": g, **_traducciones(idiomas, nombre={i: (fd.get(f"grupos_{i}") or {}).get(g) for i in idiomas[1:]}),
             "subs": [_sub(sid, sd, fk, idiomas) for sid, sd in subs.items()]}
            for g, subs in fd["grupos"].items()]}
        for subs in fd["grupos"].values():
            for sid, sd in subs.items():
                nombres_sub[sid] = sd.get("nombre", sid)
                for otra in sd.get("tambien_en", []) or []:
                    prestados.setdefault(str(otra), []).append({**_sub(sid, sd, fk, idiomas), "frontera": False})
    for fk, subs in prestados.items():     # subgéneros que también cuentan en otra familia (la web pone el nombre)
        if fk in familias:
            familias[fk]["grupos"].append({"nombre": "De otras familias", "otras": True, "subs": subs})
    p_listas = ruta(config["rutas"].get("listas_anuales", "data/listas_anuales.json"))
    listas = json.load(open(p_listas, encoding="utf-8")) if os.path.exists(p_listas) else {}
    reglas = (tax.get("reglas") or {})
    cfg_dest = ((config.get("web") or {}).get("destacado") or {})
    umbral_dest_nota, umbral_dest_listas = float(cfg_dest.get("nota_ponderada", 7.5)), int(cfg_dest.get("listas", 2))
    # Para ordenar "lo mejor", nota media ponderada (bayesiana, como IMDb): con pocas reseñas se
    # acerca a la media de todas; una sola reseña de 10 no gana a cinco de 8,5. La nota que se
    # muestra sigue siendo la media real.
    todas = [n for d in discos for n in (nota_10(r.get("nota")) for r in d.get("resenas", [])) if n is not None]
    media_global = sum(todas) / len(todas) if todas else 7.0
    peso_prior = float(reglas.get("peso_media_global", 2))
    # W7: origen y discografía de cada artista (scraper/artistas.py) y popularidad de cada disco (ListenBrainz)
    p_art, p_pop = ruta(config["rutas"].get("artistas", "data/artistas.json")), ruta(config["rutas"].get("popularidad", "data/popularidad.json"))
    p_fama = ruta(config["rutas"].get("fama_artistas", "data/fama_artistas.json"))
    exigir_entradas([p_art, p_pop, p_fama], "--permitir-ausentes" in sys.argv)               # D.3.6
    artistas = json.load(open(p_art, encoding="utf-8")) if os.path.exists(p_art) else {}
    popularidad = json.load(open(p_pop, encoding="utf-8")) if os.path.exists(p_pop) else {}
    fama_art = json.load(open(p_fama, encoding="utf-8")) if os.path.exists(p_fama) else {}
    p_par = ruta(config["rutas"].get("parecidos_artistas", "data/parecidos_artistas.json"))
    parecidos = json.load(open(p_par, encoding="utf-8")) if os.path.exists(p_par) else {}     # N9.31
    senales = {}            # señales de fama de cada disco (se convierten en la fama 0–100 al final)
    principal = lambda d: (d.get("mbid_artistas") or [None])[0]
    salida = []
    hosts_img = hosts_imagen()
    ids_fuentes: set = set()       # N4.21: cuántas fuentes distintas aparecen en los discos (cifra del pie de la web)
    for d in discos:
        ids_fuentes.update(x["id"] for x in d.get("fuentes", []))
        peq, gra = _portadas(d.get("portada"), d.get("deezer"))
        peq, gra = portada_permitida(peq, hosts_img), portada_permitida(gra, hosts_img)       # N9.102-4.2: host cerrado (o copia propia); si no, sin portada
        alt = [u for u in (portada_permitida(x, hosts_img) for x in (d.get("portada"), (d.get("deezer") or {}).get("portada"))) if u and u != peq]
        if peq and peq.startswith("img/p/"):
            alt = []                              # N9.103-6.5: la copia propia existe (se comprobó al generar): no hace falta respaldo en el índice
        if not peq and alt:                       # la principal no es de un host permitido: la alternativa (p. ej. Deezer) pasa a principal
            peq, gra, alt = alt[0], gra or alt[0], alt[1:]
        notas = [n for n in (nota_10(r.get("nota")) for r in d.get("resenas", [])) if n is not None]
        media = round(sum(notas) / len(notas), 1) if notas else None
        en_listas = d.get("listas_anuales", [])
        # N4.11 (7-dic, mensajes 191-195): «destacado» con la misma regla para todos los años (data/config.yaml → web.destacado):
        # nota ponderada (la de «Lo mejor») ≥ umbral, o estar en N o más listas de fin de año
        destacado = es_destacado(notas, len(en_listas), media_global, peso_prior, umbral_dest_nota, umbral_dest_listas)
        puntos = puntuacion(notas, len(en_listas), len(d.get("resenas", [])), len({x["id"] for x in d.get("fuentes", [])}),
                            destacado, media_global, peso_prior)
        senales[d["id"]] = senales_fama(d, fama_art, popularidad)
        salida.append({
            "id": d["id"], "artista": d["artista"], "titulo": d["titulo"],
            "fecha": d["fecha"], "fecha_exacta": d.get("fecha_exacta", True),
            "sello": d.get("sello"), "familias": d.get("familias", []), "subgeneros": d.get("subgeneros", []),
            "portada": peq, "portada_grande": gra,
            # si la portada principal no carga (p. ej. Cover Art Archive sin imagen), la de Deezer
            "portada_alt": alt[0] if alt else None,
            "pistas": d.get("pistas"), "tipo": d.get("tipo"),
            "pais": ((artistas.get(principal(d)) or {}).get("origen") or {}).get("pais"),        # E4
            "oyentes": (popularidad.get(d.get("mbid")) or {}).get("oyentes"),                    # J5
            "idioma": d.get("idioma"), "nota": media, "n_notas": len(notas), "destacado": destacado,
            "puntos": puntos, "listas": en_listas,
            "deezer_id": (d.get("deezer") or {}).get("id"),
            "canciones": d.get("canciones") or None,
            "creditos": d.get("creditos") or None,                  # créditos del disco (si la fase de artistas los trae)
            "dicen": resumen(d.get("descripciones", []), config.get("web") or {}),
            "resenas": [{"nombre": nombre_publico(r["nombre"], cfg_fuentes.get(r.get("fuente"))), "url": r.get("url"), "nota": r.get("nota"), "fecha": r.get("fecha"),
                         **({"frase": r["frase"]} if r.get("frase") else {}), **({"autor": r["autor"]} if r.get("autor") else {})}
                        for r in d.get("resenas", [])],
            "fuentes": [{"nombre": nombre_publico(x["nombre"], cfg_fuentes.get(x.get("id"))), "url": x.get("url"), "fecha": x.get("fecha"), "rol": x.get("rol"),
                         **({"coincide": x["fecha"] == d["fecha"]} if _da_lanzamiento(x) else {})}
                        for x in d.get("fuentes", [])],
            "confianza": confianza_fecha(d)[0], "confianza_n": confianza_fecha(d)[1],
            "enlaces": {k: v for k, v in (d.get("enlaces") or {}).items() if v},
            "etiquetas": etiquetas_visibles(d, tax_obj, mapeo),
        })
    base = ruta("site")
    os.makedirs(os.path.join(base, "data"), exist_ok=True)
    with open(ruta("data/confianza_fuentes.json"), "w", encoding="utf-8") as fc:      # K5
        json.dump(exactitud_fuentes(discos), fc, ensure_ascii=False, indent=1)
    # "Lo mejor de cada año": con nuestros discos si el año tiene datos; si no, con las listas de fin de año
    mejores = {}
    anios_discos = {}
    for d in salida:
        anios_discos[d["fecha"][:4]] = anios_discos.get(d["fecha"][:4], 0) + 1
    for anio in sorted(set(anios_discos) | set(listas), reverse=True):
        if anios_discos.get(anio, 0) >= 20:
            mejores[anio] = {"tipo": "discos"}
        elif listas.get(anio):
            entradas = sorted(listas[anio].values(), key=lambda e: (-len(e["listas"]), e["artista"].lower()))
            mejores[anio] = {"tipo": "listas", "lista": entradas[:150]}
    # La web carga primero un índice ligero (lo que necesitan la cuadrícula, los filtros y el orden)
    # y los detalles de la ficha (enlaces, fuentes, reseñas…) por meses, solo al abrir un disco.
    indice, fichas = [], {}
    cfg_web = config.get("web") or {}
    compartir_fama_artista(senales, {d["id"]: d["artista"] for d in salida})
    famas = fama(senales, (cfg_web.get("fama") or {}).get("pesos"))
    niveles = interes(famas)
    hoy_d = dt.date.fromisoformat(actualizado)
    desde_citas = (hoy_d - dt.timedelta(days=int(cfg_web.get("citas_dias", 60)))).isoformat()
    for d in salida:
        d["interes"], d["fama"] = niveles[d["id"]], famas[d["id"]]
        if d["fecha"] >= desde_citas:          # "Discos a seguir": la frase de su mejor reseña
            c = cita(d, int(cfg_web.get("cita_max", 200)))
            if c:
                d["cita"] = c
    puestos_del_anio(salida, int(((cfg_web.get("ranking_max") or {}).get("anio")) or 100))
    medios = medios_filtro(discos, salida, cfg_fuentes, int((cfg_web.get("filtro_medios") or {}).get("minimo_discos", 200)))     # N9.62
    for d in salida:
        det = {k: d[k] for k in CAMPOS_FICHA if d.get(k) not in (None, [], {})}
        if det.get("portada_alt"):
            det["portada_alt"] = compactar_portada(det["portada_alt"])
        fichas.setdefault(f'{d["fecha"][:7]}-{trozo_ficha(d["id"]):02d}', {})[d["id"]] = det
        # los puntos (interes) no van en el índice: la web los calcula con la fama y los cortes de cada nivel
        indice.append(compactar({**{k: v for k, v in d.items() if k not in CAMPOS_FICHA and k != "interes"}, "n_resenas": len(d["resenas"])}))
    _paginas_artista(base, discos, salida, artistas, parecidos, fama_art, indice)
    _fichas_por_disco(base, salida, indice, fichas, int((cfg_web.get("ficha_relacionados") or {}).get("parecidos", 6)),
                      int((cfg_web.get("ficha_relacionados") or {}).get("mismo_artista", 20)))
    dir_fichas = _carpeta_nueva(base, "data/fichas")
    for mes, dets in fichas.items():
        with open(os.path.join(dir_fichas, f"{mes}.json"), "w", encoding="utf-8") as f:
            json.dump(dets, f, ensure_ascii=False, separators=(",", ":"))
    # "Lo mejor" de años solo con listas de fin de año: en su propio archivo, que la web pide al abrirlo (U6)
    dir_mejores = os.path.join(base, "data/mejores")
    os.makedirs(dir_mejores, exist_ok=True)
    for anio, info in mejores.items():
        if info.get("lista") is not None:
            with open(os.path.join(dir_mejores, f"{anio}.json"), "w", encoding="utf-8") as f:
                json.dump(info["lista"], f, ensure_ascii=False, separators=(",", ":"))
    # X28: las listas de fin de año completas, una por medio, con sus discos (se piden al desplegarlas)
    dir_listas = os.path.join(base, "data/listas")
    os.makedirs(dir_listas, exist_ok=True)
    for anio, entradas in listas.items():
        por_lista = listas_por_medio(entradas)
        if por_lista:
            with open(os.path.join(dir_listas, f"{anio}.json"), "w", encoding="utf-8") as f:
                json.dump(por_lista, f, ensure_ascii=False, separators=(",", ":"))
            mejores.setdefault(anio, {"tipo": "discos"})["n_listas"] = len(por_lista)
    mejores_ligero = {a: {k: v for k, v in i.items() if k != "lista"} for a, i in mejores.items()}
    with open(os.path.join(base, "data/discos.json"), "w", encoding="utf-8") as f:
        json.dump({"actualizado": actualizado, "familias": familias, "mejores": mejores_ligero,
                   "cifras": {"fuentes": len(ids_fuentes), "listas": sum(i.get("n_listas", 0) for i in mejores_ligero.values())},
                   "ponderacion": {"media": round(media_global, 2), "peso": peso_prior},
                   "imprescindible": cfg_web.get("imprescindible") or {"nota": 8.0, "resenas": 3},
                   "under_radar": cfg_web.get("under_radar") or {"resenas": 2, "fama_max": 31, "max": 8},
                   **({"medios": medios} if medios else {}),
                   "ranking_max": cfg_web.get("ranking_max") or {"anio": 100, "mes": 50, "semana": 20}, "puesto_en_detalle": True,
                   "resenas_visibles": int(cfg_web.get("resenas_visibles", 6)),
                   **({"hosts_imagen": hosts_img} if hosts_img else {}),          # N9.102-4.2: la web también cierra los hosts de portada
                   "fama_cortes": cortes_fama(famas, niveles),
                   "discos": indice}, f,
                  ensure_ascii=False, separators=(",", ":"))
    # U10: índice de inicio con lo que enseña la portada (desde un poco antes de los últimos 5 meses, y los próximos);
    # el completo (data/discos.json) se pide después, solo cuando hace falta. Debe cubrir el filtro por defecto de app.js.
    desde_inicio = ventana_desde(dt.date.fromisoformat(actualizado), int(cfg_web.get("inicio_meses", 5)))
    with open(os.path.join(base, "data/discos.json"), encoding="utf-8") as f:
        completo = json.load(f)
    # P1: el resto, un archivo por año (data/anio/AAAA.json); la web pide solo los años que necesita lo que se ve
    por_anio, meses = {}, {}
    for x in completo["discos"]:
        por_anio.setdefault(x["fecha"][:4], []).append(x)
        meses[x["fecha"][:7]] = meses.get(x["fecha"][:7], 0) + 1
    dir_anios = _carpeta_nueva(base, "data/anio")
    for anio, xs in por_anio.items():
        with open(os.path.join(dir_anios, f"{anio}.json"), "w", encoding="utf-8") as f:
            json.dump({"discos": xs}, f, ensure_ascii=False, separators=(",", ":"))
    # N9.102-4.9: la primera pantalla baja solo lo de las últimas semanas y lo próximo (`inicio.json`, ≤ 150 KB comprimidos); el resto de la
    # ventana de inicio va en `inicio_resto.json`, que la web pide ya con la portada pintada (o antes, si lo que se abre lo necesita)
    hoy_i = dt.date.fromisoformat(actualizado)
    h0 = min(hoy_i - dt.timedelta(days=int(cfg_web.get("inicio_primera_dias", 45))),
             (hoy_i.replace(day=1) - dt.timedelta(days=1)).replace(day=1))          # y, como poco, desde el principio del mes anterior («Imprescindibles» cae a él)
    desde_primera = max(desde_inicio, (h0 - dt.timedelta(days=h0.weekday())).isoformat())          # lunes: las semanas salen enteras
    with open(os.path.join(base, "data/inicio_resto.json"), "w", encoding="utf-8") as f:
        json.dump({"discos": [x for x in completo["discos"] if desde_inicio <= x["fecha"] < desde_primera]}, f, ensure_ascii=False, separators=(",", ":"))
    # «Under the radar» se calcula sobre toda la ventana de inicio, no solo sobre `inicio.json`: sus discos (el criterio de `under_radar`) van aparte en
    # `radar_discos`, así la portada los pinta ya y no cambia cuando llega `inicio_resto.json` (que se pide en silencio)
    ur = completo.get("under_radar") or {}
    radar = sorted((x for x in completo["discos"] if desde_inicio <= x["fecha"] <= actualizado and x.get("n_resenas", 0) >= ur.get("resenas", 2)
                    and (x.get("fama") or 0) < ur.get("fama_max", 31)), key=lambda x: -x.get("puntos", 0))[:int(ur.get("max", 8))]
    inicio = {**completo, "desde_inicio": desde_inicio, "desde_primera": desde_primera, "total": len(completo["discos"]),
              "anios": {a: len(xs) for a, xs in sorted(por_anio.items())}, "meses": dict(sorted(meses.items())),
              "discos": [x for x in completo["discos"] if x["fecha"] >= desde_primera], "radar_discos": [x for x in radar if x["fecha"] < desde_primera]}
    with open(os.path.join(base, "data/inicio.json"), "w", encoding="utf-8") as f:
        json.dump(inicio, f, ensure_ascii=False, separators=(",", ":"))
    # N9.95 (B2): lo mismo sin discos (7 KB comprimidos): con él y el fichero del artista se abre `?artista=` sin bajar `inicio.json` (400 KB)
    with open(os.path.join(base, "data/base.json"), "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in inicio.items() if k not in ("discos", "radar_discos")}, f, ensure_ascii=False, separators=(",", ":"))
    _precargar_portadas(base, salida, actualizado)
    _idiomas_en_html(base, idiomas, (config.get("web") or {}).get("idioma_por_defecto") or idiomas[0])
    _previa_portada(base, salida, actualizado, int(cfg_web.get("previa_tarjetas", 6)))
    _versionar_shell(base)
    _rss(base, salida, familias, nombres_sub, actualizado)
    _ics(base, salida, familias, actualizado)
    n_pag = _paginas_disco(base, salida, idiomas[0])
    _intercambiar_carpetas(base)
    marcar_modo(base, "completa", paginas_disco=n_pag)
    print(f"site/data/discos.json: {len(salida)} discos · {n_pag} páginas de disco · RSS y calendarios generados")


def _norm_artista(x: str | None) -> str:
    """Igual que norm() de site/app.js: sin acentos y en minúsculas."""
    return "".join(c for c in unicodedata.normalize("NFD", x or "") if not unicodedata.combining(c)).lower()


def _fichas_por_disco(base: str, salida: list[dict], indice: list[dict], fichas: dict, n_parecidos: int = 6, n_mismo: int = 20) -> int:
    """N9.102-4.5: `site/data/d/<id>.json`, lo único que pide la web al abrir una ficha (antes: un trozo de mes de ~7 KB, y para «Parecidos» y «Más de este
    artista» los años enteros de discos, 2,3 MB cada uno). Lleva `r` (el registro ligero del disco, por si se abre desde un enlace sin el índice cargado),
    `f` (su detalle: reseñas, canciones, enlaces…), `p` (los parecidos: otro artista con algún subgénero en común, por nº de subgéneros en común y cercanía
    de fecha) y `m` (más discos del mismo artista, el más reciente primero), los dos en el formato del índice, con sus portadas. Debe dar lo mismo que
    htmlRelacionados() de site/app.js."""
    carpeta = _carpeta_nueva(base, "data/d")
    reg = {x["id"]: x for x in indice}
    det = {i: v for mes in fichas.values() for i, v in mes.items()}
    claves = [_norm_artista(d["artista"]) for d in salida]
    dias = [dt.date.fromisoformat(d["fecha"]).toordinal() for d in salida]
    por_sub: dict[str, list[int]] = {}
    por_artista: dict[str, list[int]] = {}
    for i, d in enumerate(salida):
        for sg in set(d.get("subgeneros") or []):
            por_sub.setdefault(sg, []).append(i)
        por_artista.setdefault(claves[i], []).append(i)
    for i, d in enumerate(salida):
        cuenta: dict[int, int] = {}
        for sg in set(d.get("subgeneros") or []):
            for j in por_sub[sg]:
                cuenta[j] = cuenta.get(j, 0) + 1
        cands = ((-n, abs(dias[j] - dias[i]), j) for j, n in cuenta.items() if claves[j] != claves[i])
        par = [salida[j]["id"] for _, _, j in heapq.nsmallest(n_parecidos, cands)]
        mismos = sorted((j for j in por_artista[claves[i]] if j != i), key=lambda j: (salida[j]["fecha"], j), reverse=True)[:n_mismo]
        x = {"r": reg[d["id"]], "f": det.get(d["id"]) or {}}
        if par:
            x["p"] = [reg[k] for k in par]
        if mismos:
            x["m"] = [reg[salida[j]["id"]] for j in mismos]
        with open(os.path.join(carpeta, f'{d["id"]}.json'), "w", encoding="utf-8") as f:
            json.dump(x, f, ensure_ascii=False, separators=(",", ":"))
    return len(salida)


# ------------------------------------------------------------------ índice ligero (U6)
_RX_CAA = re.compile(r"^https://coverartarchive\.org/release-group/([0-9a-f-]{36})/front-250$")
_RX_DZ = re.compile(r"^https://cdn-images\.dzcdn\.net/images/cover/([0-9a-f]{32})/250x250-000000-80-0-0\.jpg$")
DEFECTOS_INDICE = {"fecha_exacta": True, "destacado": False, "tipo": "álbum", "listas": [], "nota": None,
                   "portada_alt": None, "cita": None, "sello": None, "pais": None}


def _paginas_artista(base: str, discos: list[dict], salida: list[dict], artistas: dict, parecidos: dict | None = None, fama_art: dict | None = None,
                     indice: list[dict] | None = None) -> None:
    """D1–D3 (W7): site/data/artistas/<clave>.json con el origen y la discografía de cada artista. Varios artistas
    con el mismo nombre (homónimos) van por separado, cada uno con sus discos (por su identificador de MusicBrainz).
    N9.95 (B2): con `indice` (los registros ligeros que lleva `data/anio/AAAA.json`), cada fichero lleva además `d`: los discos de Cara A de ese
    nombre, en el mismo formato. Así `?artista=` se abre con este solo fichero (sin `inicio.json` ni los años enteros de discos). También se
    escribe para los artistas sin ficha de MusicBrainz (`artistas: []`): para la web tienen discos aunque no tengan origen ni discografía.
    N9.95 (B1): además, una página estática `a/<clave>.html` por artista (título, `og:*` y `canonical`; ver `_paginas_artista_html`)."""
    parecidos = parecidos or {}
    fama_art = fama_art or {}
    carpeta = _carpeta_nueva(base, "data/artistas")
    nuestros = {d.get("mbid"): d["id"] for d in discos if d.get("mbid")}
    publicados = {d["id"] for d in salida}
    grupos: dict[str, dict] = {}
    for d in discos:
        m = (d.get("mbid_artistas") or [None])[0]
        k = clave_archivo(d["artista"])
        if not m or m not in artistas or not k or d["id"] not in publicados:
            continue
        g = grupos.setdefault(k, {"nombre": d["artista"], "artistas": {}})
        a = g["artistas"].setdefault(m, {"mbid": m, **(artistas[m].get("origen") or {}),
                                         **{c: artistas[m][c] for c in CAMPOS_ARTISTA_OPCIONALES if artistas[m].get(c) not in (None, "", [], {})},
                                         **({"lb": fama_art["lb"][m]} if (fama_art.get("lb") or {}).get(m) else {}), "discos": [],
                                         "discografia": [{**x, **({"id": nuestros[x["rg"]]} if x.get("rg") in nuestros else {})}
                                                         for x in artistas[m].get("discografia") or []]})
        a["discos"].append(d["id"])
        if d.get("enlace_artista_bandcamp") and not a.get("bandcamp"):
            a["bandcamp"] = d["enlace_artista_bandcamp"]
        # N9.35: artista y seguidores en Deezer (datos de fama_artistas.json, sin peticiones nuevas)
        dz = (fama_art.get("dz_disco") or {}).get(str((d.get("deezer") or {}).get("id")))
        fans = ((fama_art.get("dz") or {}).get(str(dz)) or {}).get("fans") or 0
        if dz and fans >= (a.get("dz") or {}).get("fans", 0):
            a["dz"] = {"id": dz, "fans": fans}
    clave_de = {m: k for k, g in grupos.items() for m in g["artistas"]}
    por_clave: dict[str, list[dict]] = {}
    for x in indice or []:
        k = clave_archivo(x["artista"])
        if k:
            por_clave.setdefault(k, []).append(x)
    for k, xs in por_clave.items():                 # artistas sin ficha de MusicBrainz: solo con sus discos
        grupos.setdefault(k, {"nombre": xs[0]["artista"], "artistas": {}})
    for k, g in grupos.items():
        # N9.31: solo los parecidos que también están en la web (así cada uno se puede abrir)
        par = []
        for m in g["artistas"]:
            for x in (parecidos.get(m) or {}).get("p", []):
                kk = clave_de.get(x["m"])
                if kk and kk != k and all(y["k"] != kk for y in par):
                    par.append({"k": kk, "n": grupos[kk]["nombre"]})
        with open(os.path.join(carpeta, f"{k}.json"), "w", encoding="utf-8") as f:
            json.dump({"nombre": g["nombre"], "artistas": list(g["artistas"].values()), **({"parecidos": par[:6]} if par else {}),
                       **({"d": sorted(por_clave[k], key=lambda x: (x["fecha"], x["id"]), reverse=True)} if k in por_clave else {})},
                      f, ensure_ascii=False, separators=(",", ":"))
    # Índice de artistas (site/data/artistas/indice.json): clave, nombre y número de discos de Cara A; lo usan el buscador y las páginas de artista
    with open(os.path.join(carpeta, "indice.json"), "w", encoding="utf-8") as f:
        json.dump([{"k": k, "n": g["nombre"], "d": len(por_clave.get(k) or []) or len({i for a in g["artistas"].values() for i in a["discos"]})}
                   for k, g in sorted(grupos.items())], f, ensure_ascii=False, separators=(",", ":"))
    if indice is not None:
        _paginas_artista_html(base, grupos, por_clave)


def _paginas_artista_html(base: str, grupos: dict, por_clave: dict, maximo_lista: int = 40, idioma: str | None = None) -> int:
    """N9.95 (B1): una página estática por artista, `site/a/<clave>.html`, como las de disco (`d/<id>.html`) pero indexable: lleva título, `og:*`,
    `canonical` (con URL_WEB) y la lista de sus discos en el propio HTML; el navegador pasa a `?artista=<nombre>` con JavaScript (sin `meta refresh`,
    para que quien rastrea la página vea su contenido). Devuelve cuántas escribió."""
    carpeta = _carpeta_nueva(base, "a")
    q = {chr(34): "&quot;"}
    n = 0
    claves: list[str] = []
    for k, g in grupos.items():
        xs = sorted(por_clave.get(k) or [], key=lambda x: (x["fecha"], x["id"]), reverse=True)
        if not xs:
            continue
        nombre = g["nombre"]
        desc = f"{nombre}: {len(xs)} disco{'s' if len(xs) != 1 else ''} en Cara A. " + " · ".join(f"{x['titulo']} ({x['fecha'][:4]})" for x in xs[:5])
        img = next((expandir_portada(x.get("portada_grande") or x.get("portada")) for x in xs if x.get("portada") or x.get("portada_grande")), None)
        meta = ['<meta property="og:type" content="music.musician">',
                f'<meta property="og:title" content="{escape(nombre, q)} · Cara A">',
                f'<meta property="og:description" content="{escape(desc, q)}">',
                f'<meta name="description" content="{escape(desc, q)}">',
                '<meta property="og:site_name" content="Cara A">']
        if img and not img.startswith("http") and URL_WEB:
            img = URL_WEB + img                      # copia propia (img/caa/…): og:image necesita la dirección completa
        if img and img.startswith("http"):
            meta += [f'<meta property="og:image" content="{escape(img, q)}">', '<meta name="twitter:card" content="summary">']
        if URL_WEB:
            meta += [f'<link rel="canonical" href="{escape(URL_WEB)}a/{k}.html">', f'<meta property="og:url" content="{escape(URL_WEB)}a/{k}.html">']
        destino = "../?artista=" + quote(nombre, safe="")
        lista = "".join(f'<li><a href="../d/{x["id"]}.html">{escape(x["titulo"])}</a> ({x["fecha"][:4]})</li>' for x in xs[:maximo_lista])
        html_a = (f'<!doctype html><html lang="{idioma or "es"}"><head><meta charset="utf-8">'
                  f'<meta name="viewport" content="width=device-width, initial-scale=1">'
                  f'<title>{escape(nombre)} · Cara A</title>{"".join(meta)}'
                  f'<script>var p=new URLSearchParams(location.search);p.set("artista",{json.dumps(nombre, ensure_ascii=False).replace("<", chr(92) + "u003c")});location.replace("../?"+p)</script>'
                  f'</head><body><h1>{escape(nombre)}</h1><p>{escape(desc)}</p><ul>{lista}</ul>'
                  f'<p><a href="{destino}">{escape(nombre)} · Cara A</a></p></body></html>')
        with open(os.path.join(carpeta, f"{k}.html"), "w", encoding="utf-8") as f:
            f.write(html_a)
        claves.append(k)
        n += 1
    _CLAVES_ARTISTAS[:] = claves
    escribir_sitemap(base, claves)
    return n


_CLAVES_ARTISTAS: list[str] = []          # las páginas a/<clave>.html de la última generación: _paginas_disco las repite al escribir el sitemap con las de disco


def escribir_sitemap(base: str, claves: list[str], ids_disco: list[str] | None = None) -> int:
    """N9.97: `site/sitemap.xml` con la portada y todas las páginas `a/<clave>.html` y `d/<id>.html` (las direcciones llevan URL_WEB: un sitemap pide direcciones
    completas), y `robots.txt` que lo señala. Devuelve cuántas direcciones lista."""
    raiz = URL_WEB or ""
    urls = [raiz or "./"] + [f"{raiz}a/{k}.html" for k in sorted(claves)] + [f"{raiz}d/{i}.html" for i in sorted(ids_disco or [])]          # N9.103-6.7: también las fichas
    with open(os.path.join(base, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    if raiz:
        with open(os.path.join(base, "robots.txt"), "w", encoding="utf-8") as f:
            f.write(f"User-agent: *\nAllow: /\n\nSitemap: {raiz}sitemap.xml\n")
    return len(urls)


def medios_filtro(discos: list[dict], salida: list[dict], cfg_fuentes: dict, minimo: int) -> list[dict]:
    """N9.62: los medios que reseñaron al menos `minimo` discos (data/config.yaml → web.filtro_medios.minimo_discos) para el filtro «Reseñado por».
    Devuelve [{"id", "n", "d"}] (más discos primero) y pone en cada disco de `salida` «medios»: los números de esa lista, que van en el índice."""
    por_medio: dict[str, set] = {}
    for d in discos:
        for r in d.get("resenas", []):
            if r.get("fuente"):
                por_medio.setdefault(r["fuente"], set()).add(d["id"])
    elegidos = sorted((m for m, ids in por_medio.items() if len(ids) >= minimo), key=lambda m: (-len(por_medio[m]), m))
    nombres = {}
    for d in discos:
        for r in d.get("resenas", []):
            if r.get("fuente") in elegidos and r["fuente"] not in nombres:
                nombres[r["fuente"]] = nombre_publico(r["nombre"], cfg_fuentes.get(r["fuente"]))
    posicion = {m: i for i, m in enumerate(elegidos)}
    por_id = {d["id"]: sorted(posicion[r["fuente"]] for r in d.get("resenas", []) if r.get("fuente") in posicion) for d in discos}
    for x in salida:
        if por_id.get(x["id"]):
            x["medios"] = sorted(set(por_id[x["id"]]))
    return [{"id": m, "n": nombres[m], "d": len(por_medio[m])} for m in elegidos]


def puestos_del_anio(discos: list[dict], maximo: int) -> None:
    """«n.º X de AAAA» de cada disco (N9.80): puesto por puntos y, a igual puntuación, el más reciente primero; solo los `maximo`
    primeros de cada año. Va en el detalle del disco: así la ficha no baja el archivo del año entero (722 KB) para calcularlo.
    Debe coincidir con puestoAnio() de site/app.js (que lo calcula con el año cargado si el detalle no lo trae)."""
    por_anio: dict[str, list[dict]] = {}
    for d in discos:
        por_anio.setdefault(d["fecha"][:4], []).append(d)
    for ds in por_anio.values():
        orden = sorted(sorted(ds, key=lambda x: x["fecha"], reverse=True), key=lambda x: -(x.get("puntos") or 0))
        for i, x in enumerate(orden[:maximo]):
            if (x.get("puntos") or 0) > 0:
                x["puesto_anio"] = i + 1


def compactar_portada(url: str | None) -> str | None:
    """Portada abreviada en el índice: "caa:<id>" (Cover Art Archive) o "dz:<id>" (Deezer); la web la reconstruye.
    Debe coincidir con expandirPortada() de site/app.js."""
    if not url:
        return url
    m = _RX_CAA.match(url) or _RX_DZ.match(url)
    if not m:
        return url
    return ("caa:" if url.startswith("https://coverartarchive") else "dz:") + m.group(1)


def compactar(d: dict) -> dict:
    """El disco en el índice de la web: portadas abreviadas y sin los valores por defecto (los pone la web)."""
    x = {k: v for k, v in d.items() if not (k in DEFECTOS_INDICE and v == DEFECTOS_INDICE[k])}
    for k in ("portada", "portada_alt"):
        if x.get(k):
            x[k] = compactar_portada(x[k])
    return x


def senales_fama(d: dict, fama_art: dict, popularidad: dict) -> dict:
    """Lo que dice lo conocido que es un disco (4-dic): seguidores del artista en Deezer, oyentes del artista y del
    disco en ListenBrainz, reseñas de prensa, listas de fin de año y si tiene artículo en Wikipedia."""
    mb = (d.get("mbid_artistas") or [None])[0]
    dz = (fama_art.get("dz_disco") or {}).get(str((d.get("deezer") or {}).get("id")))
    return {"fans": ((fama_art.get("dz") or {}).get(str(dz)) or {}).get("fans") or 0,
            "oyentes_artista": (fama_art.get("lb") or {}).get(mb) or 0,
            "oyentes_disco": (popularidad.get(d.get("mbid")) or {}).get("oyentes") or 0,
            "resenas": len(d.get("resenas", [])),
            "listas": len(d.get("listas_anuales") or []),
            "wikipedia": 1 if d.get("wikipedia") else 0}


def compartir_fama_artista(senales: dict, artistas: dict) -> None:
    """Lo conocido que es un artista vale para todos sus discos: si uno no se encontró en Deezer ni en MusicBrainz
    (p. ej. Miranda Lambert – Songline, aún sin ficha), toma los seguidores y oyentes de otro disco del mismo artista."""
    from .util import clave_nombre
    mejor = {}
    for i, v in senales.items():
        k = clave_nombre(artistas.get(i) or "")
        m = mejor.setdefault(k, {"fans": 0, "oyentes_artista": 0})
        m["fans"], m["oyentes_artista"] = max(m["fans"], v["fans"]), max(m["oyentes_artista"], v["oyentes_artista"])
    for i, v in senales.items():
        m = mejor.get(clave_nombre(artistas.get(i) or ""))
        if m:
            v["fans"], v["oyentes_artista"] = max(v["fans"], m["fans"]), max(v["oyentes_artista"], m["oyentes_artista"])


PESOS_FAMA = {"artista": 3, "disco": 1, "resenas": 2, "listas": 1, "wikipedia": 1}


def fama(senales: dict, pesos: dict | None = None) -> dict:
    """Fama de 0 a 100 de cada disco: cada señal se pasa a su posición entre todos los discos (0 = el que menos,
    1 = el que más; sin dato = 0) y se suman con los pesos de data/config.yaml (web.fama.pesos). Del artista cuenta
    la mejor de sus dos medidas (Deezer o ListenBrainz): cada una tiene un público distinto (el country comercial
    está en Deezer y casi nada en ListenBrainz)."""
    import bisect
    pesos = {**PESOS_FAMA, **(pesos or {})}
    claves = ["fans", "oyentes_artista", "oyentes_disco", "resenas", "listas", "wikipedia"]
    ordenados = {k: sorted(v[k] for v in senales.values()) for k in claves}
    n = len(senales) or 1

    def pos(k, v):
        return bisect.bisect_left(ordenados[k], v) / n if v else 0.0

    total = sum(pesos.values()) or 1
    res = {}
    for i, v in senales.items():
        p = {"artista": max(pos("fans", v["fans"]), pos("oyentes_artista", v["oyentes_artista"])),
             "disco": pos("oyentes_disco", v["oyentes_disco"]), "resenas": pos("resenas", v["resenas"]),
             "listas": pos("listas", v["listas"]), "wikipedia": float(v["wikipedia"])}
        res[i] = round(100 * sum(pesos[k] * p[k] for k in pesos if k in p) / total)
    return res


def cortes_fama(famas: dict, niveles: dict) -> list[int]:
    """La fama mínima de cada nivel de puntos, del 2 al 5 (la web calcula los puntos con ellos: así el índice no
    lleva los dos números)."""
    return [min((famas[k] for k, n in niveles.items() if n >= nivel), default=101) for nivel in (2, 3, 4, 5)]


def interes(famas: dict) -> dict:
    """Los puntos de la tarjeta (1 a 5): la fama del disco por quintiles (el 20 % más conocido tiene 5)."""
    import bisect
    orden = sorted(famas.values())
    n = len(orden) or 1
    return {k: min(5, 1 + int(5 * bisect.bisect_left(orden, v) / n)) for k, v in famas.items()}


def cita(d: dict, maximo: int = 200) -> dict | None:
    """La reseña con frase y mejor nota del disco: {f: frase, m: medio, n: nota de 10}."""
    con = [r for r in d.get("resenas", []) if r.get("frase")]
    if not con:
        return None
    r = max(con, key=lambda r: (nota_10(r.get("nota")) or -1, bool(r.get("url"))))
    f = r["frase"] if len(r["frase"]) <= maximo else r["frase"][:maximo].rsplit(" ", 1)[0] + "…"
    n = nota_10(r.get("nota"))
    return {"f": f, "m": r["nombre"], **({"n": round(n, 1)} if n is not None else {})}


def _absoluta(u: str | None) -> str | None:
    """N9.103-6.1: og:image y las imágenes del RSS necesitan la dirección completa: una copia propia (img/…) lleva delante la de la web; sin ella (carpeta de prueba) no se usa."""
    if not u:
        return None
    if re.match(r"https?://", u):
        return u
    return URL_WEB + u if URL_WEB else None


def _paginas_disco(base: str, discos: list[dict], idioma: str) -> int:
    """Una página por disco (site/d/<id>.html) para compartirla: lleva el título, la nota y la portada para
    la vista previa de WhatsApp, Telegram o las redes, y abre la ficha del disco en la web. N9.103-6.7: con contenido propio (h1, artista, fecha, sello,
    nota y una frase del resumen), `canonical` (con URL_WEB) y entrada en el sitemap; sin `meta refresh` (quien rastrea la página ve su contenido; el
    navegador pasa a la ficha con JavaScript, y sin él queda el enlace)."""
    carpeta = _carpeta_nueva(base, "d")
    for d in discos:
        nombre = f"{d['artista']} – {d['titulo']}"
        partes = [f"{d['nota']}/10 ({d['n_notas']})" if d.get("nota") is not None else "",
                  d["fecha"], d.get("sello") or ""]
        desc = " · ".join(p for p in partes if p)
        img = _absoluta(d.get("portada_grande") or d.get("portada"))
        destino = f"../#disco={d['id']}"
        k_art = clave_archivo(d["artista"])
        frase = next(iter(d.get("dicen") or []), "")
        cuerpo = (f'<p>{escape(d["artista"])} · {escape(desc)}</p>' + (f'<p>{escape(frase)}</p>' if frase else "")
                  + (f'<p><a href="../a/{k_art}.html">{escape(d["artista"])}</a></p>' if k_art else ""))
        meta = [f'<meta property="og:type" content="music.album">',
                f'<meta property="og:title" content="{escape(nombre, {chr(34): "&quot;"})}">',
                f'<meta property="og:description" content="{escape(desc, {chr(34): "&quot;"})}">',
                f'<meta name="description" content="{escape(nombre + " · " + desc, {chr(34): "&quot;"})}">',
                f'<meta property="og:site_name" content="Cara A">']
        if img:
            meta += [f'<meta property="og:image" content="{escape(img, {chr(34): "&quot;"})}">',
                     '<meta name="twitter:card" content="summary_large_image">']
        if URL_WEB:
            meta.append(f'<link rel="canonical" href="{escape(URL_WEB)}d/{d["id"]}.html">')
            meta.append(f'<meta property="og:url" content="{escape(URL_WEB)}d/{d["id"]}.html">')
        html_d = (f'<!doctype html><html lang="{idioma}"><head><meta charset="utf-8">'
                  f'<meta name="viewport" content="width=device-width, initial-scale=1">'
                  f'<title>{escape(nombre)} · Cara A</title>{"".join(meta)}'
                  f'<script>location.replace("../" + location.search + "#disco={d["id"]}")</script>'
                  f'</head><body><h1>{escape(d["titulo"])}</h1>{cuerpo}'
                  f'<p><a href="{destino}">{escape(nombre)} · Cara A</a></p></body></html>')
        with open(os.path.join(carpeta, f"{d['id']}.html"), "w", encoding="utf-8") as f:
            f.write(html_d)
    escribir_sitemap(base, _CLAVES_ARTISTAS, [d["id"] for d in discos])
    return len(discos)


# ------------------------------------------------------------------ RSS
def resumen(textos: list[str], cfg: dict) -> list[str]:
    """Frases limpias para el "Resumen" de la ficha: fuera las citas de reseñas y la parte de tienda."""
    cita = re.compile(cfg["resumen_cita_resena"]) if cfg.get("resumen_cita_resena") else None
    corte = re.compile(cfg["resumen_corte"]) if cfg.get("resumen_corte") else None
    out = []
    for t in textos:
        if len(t) <= 30 or (cita and cita.search(t)):
            continue
        trozos = []
        for p in (x.strip() for x in t.split(";")):
            if corte and corte.search(p):
                break
            if p:
                trozos.append(p)
        txt = "; ".join(trozos[: int(cfg.get("resumen_max_trozos", 3))]).strip(" ;,")
        if len(txt) > 20:
            out.append(txt[0].upper() + txt[1:])
    return out[: int(cfg.get("resumen_max", 2))]


def nombre_publico(nombre: str | None, fuente: dict | None = None) -> str:
    """Nombre del medio para la web, sin la descripción interna de data/fuentes.yaml
    ("Angry Metal Guy – reseñas" → "Angry Metal Guy", "Dying Scene (punk)" → "Dying Scene").
    Si la fuente tiene `nombre_web`, se usa ese."""
    if fuente and fuente.get("nombre_web"):
        return str(fuente["nombre_web"])
    n = re.split(r"\s+[–—]\s+", nombre or "", maxsplit=1)[0]
    return re.sub(r"\s*\([^)]*\)\s*$", "", n).strip() or (nombre or "")


def listas_por_medio(entradas: dict) -> list[dict]:
    """X28: de «disco → listas en las que sale» a «lista → discos»: [{"n": nombre, "d": [[artista, título], …]}], las más largas primero.
    N4.7: si la fuente da el puesto de todos sus discos, la lista sale en ese orden y lleva "o": 1 (los números son reales);
    si no, sale por orden alfabético y sin numerar."""
    por, puestos = {}, {}
    for e in entradas.values():
        for nombre in e.get("listas", []):
            por.setdefault(nombre, []).append([e["artista"], e["titulo"]])
            puestos.setdefault(nombre, []).append((e.get("puestos") or {}).get(nombre))
    salida = []
    for n, ds in sorted(por.items(), key=lambda kv: (-len(kv[1]), kv[0].lower())):
        con_puesto = all(p is not None for p in puestos[n])
        if con_puesto:
            ds = [d for _, d in sorted(zip(puestos[n], ds), key=lambda x: x[0])]
            salida.append({"n": n, "o": 1, "d": ds})
        else:
            salida.append({"n": n, "d": sorted(ds, key=lambda x: (x[0].lower(), x[1].lower()))})
    return salida


def es_destacado(notas: list[float], n_listas: int, media_global: float, peso: float, nota_min: float, listas_min: int) -> bool:
    """N4.11: la misma regla para todos los años: nota ponderada (bayesiana, como «Lo mejor») ≥ nota_min, o en listas_min o más listas."""
    ponderada = (sum(notas) + media_global * peso) / (len(notas) + peso) if notas else None
    return bool((ponderada is not None and ponderada >= nota_min) or n_listas >= listas_min)


def puntuacion(notas: list[float], n_listas: int, n_resenas: int, n_fuentes: int, destacado: bool,
               media_global: float = 7.0, peso_prior: float = 2.0) -> float:
    """Puntos para "lo mejor del año": nota media ponderada (bayesiana) + listas de fin de año
    + reseñas y fuentes (con tope) + destacado."""
    ponderada = (sum(notas) + peso_prior * media_global) / (len(notas) + peso_prior) if notas else 0
    # 11-dic: con una sola nota (o ninguna) las reseñas sin nota suman como mucho 2: «The Rub» (1 nota y 4 reseñas) pasaba por delante
    # de «O My Beloved» (11 notas de nota parecida) y rompía la prueba F5
    tope_resenas = 5 if len(notas) >= 2 else 2
    return round(ponderada + 1.5 * n_listas + 0.3 * min(n_resenas, tope_resenas) + 0.2 * min(n_fuentes, 5) + (1 if destacado else 0), 2)


# Anchos en pantalla de la portada de una tarjeta (la rejilla de styles.css: 2, 3 o 4 columnas y, desde 900 px, de
# unos 190 px). Debe coincidir con TAMANOS de site/app.js.
TAMANOS_TARJETA = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw"


def srcset_portada(url: str | None) -> str | None:
    """Las versiones de la portada con su ancho, para que el navegador elija la que necesita la pantalla (en móvil,
    una más ligera que la doble). Debe coincidir con srcsetPortada() de site/app.js."""
    if not url:
        return None
    if "coverartarchive.org" in url and url.endswith("front-250"):
        return f"{url} 250w, {url[:-3]}500 500w"
    if "dzcdn.net" in url and "/250x250-" in url:
        # N9.94 (F6): en webp (el mismo servidor la sirve cambiando la extensión): −41 a −46 % de bytes con la misma imagen
        return ", ".join(f"{url.replace('/250x250-', f'/{n}x{n}-').removesuffix('.jpg')}.webp {n}w" for n in (250, 350, 500))
    if "mzstatic.com" in url and "/250x250bb" in url:
        return ", ".join(f"{url.replace('/250x250bb', f'/{n}x{n}bb')} {n}w" for n in (250, 350, 500))
    m = re.search(r"(bcbits\.com/img/.*)_2\.(jpg|png)$", url)
    return f"{url} 350w, {url[: m.start()] + m.group(1)}_16.{m.group(2)} 700w" if m else None


def _en_idiomas(d: dict, campo: str, idiomas: list[str]) -> dict:
    """{idioma: texto} de los idiomas distintos del principal (campo_en, campo_fr…, de la taxonomía)."""
    return {i: d.get(f"{campo}_{i}") for i in idiomas[1:]}


def _traducciones(idiomas: list[str], **campos: dict) -> dict:
    """{"i18n": {"en": {"nombre": …}}} con solo los textos que existen (si falta, la web usa el principal)."""
    t = {i: {k: v[i] for k, v in campos.items() if v.get(i)} for i in idiomas[1:]}
    t = {i: x for i, x in t.items() if x}
    return {"i18n": t} if t else {}


def _sub(sid: str, sd: dict, fk: str, idiomas: list[str]) -> dict:
    return {"id": sid, "nombre": sd.get("nombre", sid), "frontera": bool(sd.get("frontera")),
            "descripcion": sd.get("descripcion", ""), "familia": fk,
            "alias": sorted({normalizar(x) for x in (sd.get("alias") or [])} - {""}),      # N4.18: las etiquetas de la ficha que son de este subgénero filtran por él
            **_traducciones(idiomas, nombre=_en_idiomas(sd, "nombre", idiomas),
                            descripcion=_en_idiomas(sd, "descripcion", idiomas))}


def _idiomas_en_html(base: str, idiomas: list[str], defecto: str) -> None:
    """Pone en index.html los idiomas de la web (data/config.yaml → web.idiomas): la web los lee al empezar."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = re.sub(r"<html[^>]*>", f'<html lang="{idiomas[0]}" data-idiomas="{" ".join(idiomas)}" data-defecto="{defecto}">',
                   html, count=1)
    if nuevo != html:
        with open(p, "w", encoding="utf-8") as f:
            f.write(nuevo)


def _versionar_shell(base: str) -> None:
    """N9.94 (F8): app.js y styles.css llevan en index.html su versión por contenido (app.js?v=<hash>). GitHub Pages no deja cambiar cabeceras;
    así el service worker puede servir index.html «de lo guardado y actualizar detrás» sin que una página vieja pida un app.js nuevo:
    cada index.html pide exactamente los archivos con los que se publicó."""
    import hashlib
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = html
    for nombre, patron in (("app.js", r'(<script src=")app\.js(?:\?v=[0-9a-f]+)?(")'), ("styles.css", r'(<link rel="stylesheet" href=")styles\.css(?:\?v=[0-9a-f]+)?(")')):
        f = os.path.join(base, nombre)
        if os.path.exists(f):
            h = hashlib.sha1(open(f, "rb").read()).hexdigest()[:8]
            nuevo = re.sub(patron, lambda m: f"{m.group(1)}{nombre}?v={h}{m.group(2)}", nuevo)
    if nuevo != html:
        with open(p, "w", encoding="utf-8") as f:
            f.write(nuevo)


_RX_LIGERA = re.compile(r"^img/|dzcdn\.net|coverartarchive\.org|bcbits\.com|mzstatic\.com")


def _orden_semana(d: dict) -> tuple:
    """Orden de cada semana (igual que ordenFama en site/app.js, R42): más puntos de fama primero; dentro de cada
    nivel, con portada antes, por fama, las portadas de tamaño de tarjeta antes que las grandes (la primera imagen
    llega antes), más reseñas y, para desempatar, el id (igual en Python y en JavaScript: antes era el nombre del
    artista, que Python y localeCompare ordenan distinto y hacía que la previa de la página no coincidiera con la web)."""
    return (-(d.get("interes") or 0), not d.get("portada"), -(d.get("fama") or 0),
            not _RX_LIGERA.search(d.get("portada") or ""), -len(d.get("resenas", [])), d["id"])


MIN_VISIBLES = 8        # debe coincidir con MIN_VISIBLES de site/app.js (rejillaFama)


def _previa_portada(base: str, discos: list[dict], hoy: str, n: int = 6) -> None:
    """U10: las primeras tarjetas de "Esta semana" ya escritas en index.html, para que la primera portada se vea
    sin esperar a descargar y leer los datos. Misma estructura que tarjeta() y mismo orden que site/app.js: la web
    las transforma al cargar sin volver a crear la imagen (así la portada que ya se ve no se vuelve a pintar)."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    lunes = lambda f: (dt.date.fromisoformat(f) - dt.timedelta(days=dt.date.fromisoformat(f).weekday())).isoformat()
    publ = [d for d in discos if d["fecha"] <= hoy]
    semana = max((lunes(d["fecha"]) for d in publ), default=None)
    esta = sorted((d for d in publ if lunes(d["fecha"]) == semana), key=_orden_semana)
    tarjetas = []
    visibles = max(MIN_VISIBLES, sum(1 for d in esta if (d.get("interes") or 0) >= 3))      # la web pliega el resto tras «menos conocidos» (rejillaFama): la previa solo lleva lo que se ve
    for i, d in enumerate(esta[:min(n, visibles)]):
        img = ""
        if d.get("portada"):
            juego = srcset_portada(d["portada"])
            srcset = f' srcset="{escape(juego)}" sizes="{TAMANOS_TARJETA}"' if juego else ""
            carga = ' loading="eager" fetchpriority="high"' if i < 4 else ' loading="lazy"'
            img = f'<img src="{escape(d["portada"])}"{srcset} alt=""{carga} decoding="async" data-previa="1">'
        nota = ""
        if d.get("nota") is not None:
            clase = "verde" if d["nota"] >= 8 else "amarillo" if d["nota"] >= 6 else "rojo"
            nota = f'<span class="nota-caja {clase}">{str(d["nota"]).replace(".", ",")}</span>'
        # N9.94 (F4): la tarjeta de la previa mide lo mismo que la final (con la línea de estilos si el disco los tiene): al llegar los datos nada se mueve
        estilo = '<div class="t-estilo">&nbsp;</div>' if d.get("subgeneros") else ""
        tarjetas.append(f'<button class="tarjeta" data-id="{escape(d["id"])}" tabindex="-1"><div class="t-img"><div class="portada"><div class="vacia" aria-hidden="true"></div>{img}</div>'
                        f'{nota}</div><div class="t-texto"><div class="t-titulo">{escape(d["titulo"])}</div>'
                        f'<div class="t-artista">{escape(d["artista"])}</div><div class="t-meta">&nbsp;</div>{estilo}</div></button>')
    previa = (f'<section class="semana previa" aria-hidden="true"><h2><span>&nbsp;</span></h2><p class="sub-semana"><span class="fantasma">Semana del 30 de noviembre de 2026 · 158 discos</span> '
              f'<button class="abre-leyenda fantasma" tabindex="-1">¿Qué significan las marcas?</button></p>'
              f'<div class="rejilla">{"".join(tarjetas)}</div></section>') if tarjetas else ""
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = re.sub(r"<!-- previa:inicio -->.*?<!-- previa:fin -->",
                   lambda m: f"<!-- previa:inicio -->{previa}<!-- previa:fin -->", html, flags=re.S)
    if nuevo != html:
        with open(p, "w", encoding="utf-8") as f:
            f.write(nuevo)


def _precargar_portadas(base: str, discos: list[dict], hoy: str, n: int = 2) -> None:
    """Escribe en index.html la precarga de las primeras portadas que verá quien abra la web (las primeras
    de "Esta semana"), para que se descarguen a la vez que el código y los datos y no después (mejor LCP).
    Debe seguir el orden de "Esta semana" en site/app.js (pintar → ordenSemana)."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    lunes = lambda f: (dt.date.fromisoformat(f) - dt.timedelta(days=dt.date.fromisoformat(f).weekday())).isoformat()
    publ = [d for d in discos if d["fecha"] <= hoy]
    semana = max((lunes(d["fecha"]) for d in publ), default=None)
    esta = [d for d in publ if lunes(d["fecha"]) == semana]
    esta.sort(key=_orden_semana)
    primeras = [d["portada"] for d in esta if d.get("portada")][:n]

    def enlace(u: str) -> str:
        juego = srcset_portada(u)
        srcset = f' imagesrcset="{escape(juego)}" imagesizes="{TAMANOS_TARJETA}"' if juego else ""
        return f'<link rel="preload" as="image" href="{escape(u)}"{srcset} fetchpriority="high">'
    enlaces = "".join(enlace(u) for u in primeras)
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = re.sub(r"<!-- precarga:inicio -->.*?<!-- precarga:fin -->",
                   lambda m: f"<!-- precarga:inicio -->{enlaces}<!-- precarga:fin -->", html, flags=re.S)
    if nuevo != html:
        with open(p, "w", encoding="utf-8") as f:
            f.write(nuevo)


def _rss(base, discos, familias, nombres_sub, actualizado):
    os.makedirs(os.path.join(base, "rss"), exist_ok=True)
    grupos = {"todo": ("Todas las novedades", discos)}
    for fk, fd in familias.items():
        grupos[fk] = (fd["nombre"], [d for d in discos if fk in d["familias"]])
    for sid, nombre in nombres_sub.items():
        grupos[sid] = (nombre, [d for d in discos if sid in d["subgeneros"]])
    for clave, (titulo, lista) in grupos.items():
        items = []
        for d in sorted(lista, key=lambda x: x["fecha"], reverse=True)[:100]:
            enlace = f"{URL_WEB}#disco={d['id']}" if URL_WEB else d["enlaces"].get("musicbrainz", "")
            fecha = dt.datetime.fromisoformat(d["fecha"] + "T12:00:00+00:00")
            subs = ", ".join(nombres_sub.get(s, s) for s in d["subgeneros"])
            desc = f"{d['fecha']} · {d.get('sello') or ''} · {subs}"
            foto = _absoluta(d.get("portada"))
            img = f'<img src="{escape(foto)}" alt=""/><br/>' if foto else ""
            items.append(f"<item><title>{escape(d['artista'])} – {escape(d['titulo'])}</title>"
                         f"<link>{escape(enlace)}</link><guid isPermaLink=\"false\">{escape(d['id'])}</guid>"
                         f"<pubDate>{format_datetime(fecha)}</pubDate>"
                         f"<description><![CDATA[{img}{escape(desc)}]]></description></item>")
        xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
               f"<title>Cara A · {escape(titulo)}</title><link>{escape(URL_WEB)}</link>"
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


if __name__ == "__main__":
    main()
