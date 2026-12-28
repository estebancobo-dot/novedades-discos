"""main(): orquesta todo lo anterior."""
from __future__ import annotations

from collections import Counter
import datetime as dt
import json
import os
import sys
import shutil
from urllib.parse import quote
from .. import candidatos_io
from ..ficheros import escribir
from ..clasificar import Taxonomia
from ..config import cargar_config
from ..clasificar import cargar_mapeo
from ..config import cargar_yaml
from ..consolidar import publicables
from ..musicbrainz import enlaces_buenos
from . import comun
from .artistas import _paginas_artista
from .buscar import fichero_sellos, ficheros_buscar, ficheros_canciones, ficheros_nombres
from .sellos import ficheros_sellos, finales_de, nombres_de_sello
from .generos import ficheros_genero, futuros
from .comun import CAMPOS_FICHA, _carpeta_nueva, _intercambiar_carpetas, exigir_entradas, marcar_modo
from .confianza import _da_lanzamiento, confianza_fecha, exactitud_fuentes
from .fama import compartir_fama_artista, con_escuchas, cortes_fama, fama, interes, quitar_homonimos_deezer, senales_fama
from .feeds import _ics, _rss
from .fichas import _fichas_por_disco, _paginas_disco
from .niveles import ids_con, normalizar
from .manifiesto import ESQUEMA, con_esquema, escribir_manifiesto
from .idiomas import _en_idiomas, _idiomas_en_html, _sub, _traducciones
from .portadas import _portadas, compactar, compactar_portada, con_tono, es_nuestra, portada_nitida, portada_permitida, sin_lo_que_se_calcula
from .previa import _precargar_portadas, _previa_portada, _versionar_shell, marcar_publicada, regenerar_previa
from ..resenas import cargar_medios, deduplicar_medios
from .listas import apuntar_en_discos, ficheros_listas, listas_de_otro_anio, quitar_repetidas, titulos_propios
from .semanas import ficheros_semanas
from .resenas import cita, es_destacado, etiquetas_visibles, medios_filtro, nombre_publico, nota_10, puestos_del_anio, puntuacion, resumen


def primera_pantalla_desde(hoy: dt.date, dias: int) -> str:
    """Desde qué lunes lleva discos `inicio.json`: los últimos `dias`, con las semanas enteras. Hasta el 25-dic llevaba además el mes anterior entero, por si
    «Imprescindibles» caía a él (170 KB, tope 150): esos pocos discos van ahora aparte, como los de «Under the radar»."""
    desde = hoy - dt.timedelta(days=dias)
    return (desde - dt.timedelta(days=desde.weekday())).isoformat()



def ventana_desde(hoy: dt.date, meses: int) -> str:
    """Fecha desde la que el índice de inicio lleva discos: un poco antes de los últimos `meses` meses."""
    m = hoy.month - meses - 1
    return (dt.date(hoy.year + m // 12, m % 12 + 1, 1) - dt.timedelta(days=7)).isoformat()



def caras_genero(indice: list[dict]) -> dict:
    """N9.556: una portada por subgénero para la pantalla de Géneros (como Rate Your Music): la del disco con más puntos que no represente ya a otro."""
    caras, usadas = {}, set()
    for x in sorted((x for x in indice if x.get("portada")), key=lambda x: (-(x.get("puntos") or 0), x["id"])):
        for s in x.get("subgeneros") or []:
            if s not in caras and x["portada"] not in usadas:
                caras[s] = x["portada"]
                usadas.add(x["portada"])
    return caras


def sin_familias(discos: list[dict], familias: dict) -> list[dict]:
    """Los géneros grandes de un disco se saben por sus subgéneros: solo se escriben si no son justo esos (eran 100 KB de `inicio_resto.json` y 25 de `inicio.json`).
    La web los vuelve a poner al leerlo (`normalizar`, site/js/06-busqueda-datos.js)."""
    de: dict[str, set] = {}
    for clave, f in familias.items():
        for g in f["grupos"]:
            for s in g["subs"]:
                de.setdefault(s["id"], set()).add(clave)
    def sobran(d: dict) -> bool:
        subs = d.get("subgeneros") or []
        return bool(subs) and set().union(*(de.get(s, set()) for s in subs)) == set(d.get("familias") or [])
    return [{k: v for k, v in d.items() if k != "familias"} if sobran(d) else d for d in discos]


def ficheros_por_fecha(base: str, indice: list[dict], familias: dict, corto: bool = False) -> tuple[dict, dict]:
    """data/anio/AAAA.json y data/mes/AAAA-MM.json. N9.115: por meses (unos 60 KB comprimidos), un año por fechas se ve con el último mes, sin bajar los 700 KB del año.
    Sin los géneros grandes que ya dicen los subgéneros y, con `corto` (web.datos_cortos_desde), sin nada de lo que la web sabe calcular: 2025 iba al 88 % de su tope (27-dic)."""
    por_anio, por_mes = {}, {}
    for x in indice:
        por_anio.setdefault(x["fecha"][:4], []).append(x)
        por_mes.setdefault(x["fecha"][:7], []).append(x)
    for rel, trozos in (("data/anio", por_anio), ("data/mes", por_mes)):
        carpeta = _carpeta_nueva(base, rel)
        for clave, xs in trozos.items():
            with escribir(os.path.join(carpeta, f"{clave}.json")) as f:
                f.write(json.dumps(con_esquema({"discos": [sin_lo_que_se_calcula(x) if corto else x for x in sin_familias(xs, familias)]}), ensure_ascii=False, separators=(",", ":")))
    return por_anio, por_mes


def anio_corto(discos: list[dict], anio: str, hoy: str, minimo: int) -> bool:
    """N9.579: un año que aún no llena su lista de «Lo mejor» con discos ya salidos y con reseña. En enero la sección abre el anterior."""
    return sum(d["fecha"][:4] == anio and d["fecha"] <= hoy and bool(d["resenas"]) for d in discos) < minimo


def ficheros_top(base: str, indice: list[dict], familias, anios: list[str], maximo: int) -> int:
    """N9.482: «Lo mejor» de un año enseña `maximo` discos; `data/top/<año>-<familia>.json` lleva solo esos, ya ordenados (mismo orden que pintarRanking), para
    no bajar el año entero (722 KB). Con otros filtros, por mes o por semana la web sigue pidiendo el año. Devuelve cuántos escribió."""
    carpeta = _carpeta_nueva(base, "data/top")
    n = 0
    for anio in anios:
        del_anio = comun.por_puntos([x for x in indice if x["fecha"].startswith(anio)])
        for fam in ["todas", *familias]:
            elegidos = [x for x in del_anio if fam == "todas" or fam in x["familias"]][:maximo]
            with escribir(os.path.join(carpeta, f"{anio}-{fam}.json")) as f:
                f.write(json.dumps(con_tono(elegidos), ensure_ascii=False, separators=(",", ":")))
            n += 1
    return n


def no_se_da_por_salido(d: dict, hoy: str) -> dict:
    """N9.704: un disco que MusicBrainz anuncia solo como «2027» se guarda como 1 de enero y ese día la web lo daba por publicado. Mientras no acabe el año y nadie lo
    haya reseñado ni puesto en una lista, sale «a más tardar» el 31 de diciembre; se sigue enseñando solo el año.
    En noviembre y diciembre ya no: el 31 caería en «Esta semana» sin saberse que salió esos días."""
    solo_anio = d.get("fecha_exacta") is False and d.get("fecha_origen") == "musicbrainz" and d["fecha"].endswith("-01-01")
    fin = d["fecha"][:4] + "-12-31"
    return {**d, "fecha": fin} if solo_anio and hoy < fin[:4] + "-11" and not d.get("resenas") and not d.get("listas_anuales") else d


def main():
    if "--publicada" in sys.argv:
        return print("web publicada:", marcar_publicada())
    if "--previa" in sys.argv:
        return regenerar_previa()
    config = cargar_config()
    tax = cargar_yaml(config["rutas"]["taxonomia"])
    discos = candidatos_io.leer(comun.ruta(config["rutas"]["discos"]))
    if not discos:                                     # N9.106-B4: con cero discos la web anterior se queda como está
        raise SystemExit("Web: data/discos.json no tiene ningún disco; no se toca la web")
    discos = [no_se_da_por_salido(d, dt.date.today().isoformat()) for d in discos]
    discos.sort(key=lambda d: (d["fecha"], d["id"]))      # N9.658: el mismo resultado venga el fichero en el orden que venga
    comun._ATOMICO = True
    comun._PENDIENTES.clear()
    shutil.rmtree(comun.ruta("site/.nuevo"), ignore_errors=True)
    discos, fuera = publicables(discos, config)       # N9.478: una regla nueva vale ya, sin esperar a que otra carga reclasifique
    if fuera:
        print(f"Web: {len(fuera)} se quedan fuera (no son discos o repiten identificador): " + " · ".join(f"{d['artista']} – {d['titulo']}" for d in fuera[:12]))
    estado_p = comun.ruta(config["rutas"]["estado_fuentes"])
    actualizado = dt.date.today().isoformat()
    if os.path.exists(estado_p):
        with open(estado_p, encoding="utf-8") as f:
            actualizado = json.load(f).get("fecha", actualizado)
    tax_obj = Taxonomia(tax)
    cfg_fuentes = {f["id"]: f for f in (cargar_yaml(config["rutas"]["fuentes"]).get("fuentes") or []) if f.get("id")}
    mapeo = cargar_mapeo(comun.ruta(config["rutas"]["mapeo_etiquetas"]))
    idiomas = (config.get("web") or {}).get("idiomas") or ["es"]
    familias, nombres_sub = {}, {}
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
    p_listas = comun.ruta(config["rutas"].get("listas_anuales", "data/listas_anuales.json"))
    listas = json.load(open(p_listas, encoding="utf-8")) if os.path.exists(p_listas) else {}
    cfg_listas = cargar_yaml("data/listas_fin_de_anio.yaml")
    titulos_propios(listas, discos, cfg_listas)
    sobran = quitar_repetidas(listas, discos, cfg_listas)          # N9.643
    if sobran:
        print(f"  listas de fin de año leídas por dos sitios, unidas: {sobran}")
    ganan = apuntar_en_discos(listas, discos)
    if ganan:
        print(f"  discos con alguna lista de fin de año que los escribe de otra manera: {ganan}")
    nombres_listas = ({n for por_clave in listas.values() if isinstance(por_clave, dict) for e in por_clave.values() if isinstance(e, dict) for n in e.get("listas") or []}
                      | {n for d in discos for n in d.get("listas_anuales") or []})
    reglas = (tax.get("reglas") or {})
    cfg_dest = ((config.get("web") or {}).get("destacado") or {})
    umbral_dest_nota, umbral_dest_listas = float(cfg_dest.get("nota_ponderada", 7.5)), int(cfg_dest.get("listas", 2))
    # Para ordenar "lo mejor", nota media ponderada (bayesiana, como IMDb): con pocas reseñas se
    # acerca a la media de todas; una sola reseña de 10 no gana a cinco de 8,5. La nota que se
    # muestra sigue siendo la media real.
    registro_medios = cargar_medios()
    for d in discos:
        deduplicar_medios(d, registro_medios)             # N9.560: el mismo medio, directo y por Wikipedia, cuenta y sale una sola vez
    todas = [n for d in discos for n in (nota_10(r.get("nota")) for r in d.get("resenas", [])) if n is not None]
    media_global = sum(todas) / len(todas) if todas else 7.0
    peso_prior = float(reglas.get("peso_media_global", 2))
    # W7: origen y discografía de cada artista (scraper/artistas.py) y popularidad de cada disco (ListenBrainz)
    p_art, p_pop = comun.ruta(config["rutas"].get("artistas", "data/artistas.json")), comun.ruta(config["rutas"].get("popularidad", "data/popularidad.json"))
    p_fama = comun.ruta(config["rutas"].get("fama_artistas", "data/fama_artistas.json"))
    exigir_entradas([p_art, p_pop, p_fama], "--permitir-ausentes" in sys.argv)               # D.3.6
    artistas = json.load(open(p_art, encoding="utf-8")) if os.path.exists(p_art) else {}
    popularidad = json.load(open(p_pop, encoding="utf-8")) if os.path.exists(p_pop) else {}
    fama_art = json.load(open(p_fama, encoding="utf-8")) if os.path.exists(p_fama) else {}
    homonimos = quitar_homonimos_deezer(discos, fama_art, int(((config.get("web") or {}).get("fama") or {}).get("homonimo_fans_min", 20000)))
    if homonimos:
        print(f"  sin foto ni seguidores de Deezer (se llaman como un famoso y nadie los escucha): {', '.join(homonimos)}")
    p_par = comun.ruta(config["rutas"].get("parecidos_artistas", "data/parecidos_artistas.json"))
    parecidos = json.load(open(p_par, encoding="utf-8")) if os.path.exists(p_par) else {}     # N9.31
    cfg_sellos = cargar_yaml("data/sellos.yaml")
    sellos = nombres_de_sello(discos, cfg_sellos)          # N9.490
    senales = {}            # señales de fama de cada disco (se convierten en la fama 0–100 al final)
    principal = lambda d: (d.get("mbid_artistas") or [None])[0]
    salida = []
    ids_fuentes: set = set()       # N4.21: cuántas fuentes distintas aparecen en los discos (cifra del pie de la web)
    for d in discos:
        ids_fuentes.update(x["id"] for x in d.get("fuentes", []))
        peq, gra = _portadas(d.get("portada"), d.get("deezer"))
        peq, gra = portada_permitida(peq), portada_permitida(gra)       # N9.102-4.2: host cerrado (o copia propia); si no, sin portada
        alt = [u for u in (portada_permitida(x) for x in (d.get("portada"), (d.get("deezer") or {}).get("portada"))) if u and u != peq]
        if es_nuestra(peq):
            alt = []                              # N9.103-6.5: la copia propia existe (está en su lista): no hace falta respaldo en el índice
        if not peq and alt:                       # la principal no es de un host permitido: la alternativa (p. ej. Deezer) pasa a principal
            peq, gra, alt = alt[0], gra or alt[0], alt[1:]
        notas = [n for n in (nota_10(r.get("nota")) for r in d.get("resenas", [])) if n is not None]
        # N9.103-3.13 (pendiente de decidir): nota_agregada_disco() existe pero NO se publica aún: con ≥ 3 medios solo quedarían ~700 de ~5.700 discos con nota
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
            "sello": sellos.get(d.get("sello")), "familias": d.get("familias", []), "subgeneros": d.get("subgeneros", []),
            "portada": peq, "portada_grande": gra, "portada_nitida": portada_nitida(d.get("portada"), d.get("deezer")),
            # si la portada principal no carga (p. ej. Cover Art Archive sin imagen), la de Deezer
            "portada_alt": alt[0] if alt else None,
            "pistas": d.get("pistas"), "tipo": d.get("tipo"),
            "pais": ((artistas.get(principal(d)) or {}).get("origen") or {}).get("pais"),        # E4
            "oyentes": (popularidad.get(d.get("mbid")) or {}).get("oyentes"),                    # J5
            "idioma": d.get("idioma"), "nota": media, "n_notas": len(notas), "destacado": destacado,
            "puntos": puntos, "listas": en_listas,
            "deezer_id": (d.get("deezer") or {}).get("id"),
            "canciones": con_escuchas(d.get("canciones"), popularidad.get(d.get("mbid")), int((config.get("web") or {}).get("canciones_escuchas_min", 20))),
            "creditos": d.get("creditos") or None,                  # créditos del disco (si la fase de artistas los trae)
            "dicen": resumen(d.get("descripciones", []), config.get("web") or {}, nombres_listas),
            "resenas": [{"nombre": nombre_publico(r["nombre"], cfg_fuentes.get(r.get("fuente"))), "url": r.get("url"), "nota": r.get("nota"), "fecha": r.get("fecha"),
                         **({"n": n10} if (n10 := nota_10(r.get("nota"))) is not None else {}),       # N9.125: la única conversión a 0-10; la web no la repite
                         **({"frase": r["frase"]} if r.get("frase") else {}), **({"autor": r["autor"]} if r.get("autor") else {})}
                        for r in d.get("resenas", [])],
            "fuentes": [{"nombre": nombre_publico(x["nombre"], cfg_fuentes.get(x.get("id"))), "url": x.get("url"), "fecha": x.get("fecha"), "rol": x.get("rol"),
                         **({"coincide": x["fecha"] == d["fecha"]} if x.get("fecha") and _da_lanzamiento(x) else {})}
                        for x in d.get("fuentes", [])],
            "confianza": confianza_fecha(d)[0], "confianza_n": confianza_fecha(d)[1],
            "enlaces": {**enlaces_buenos(d.get("enlaces")), **({"wikipedia": "https://en.wikipedia.org/wiki/" + quote(d["wikipedia"].replace(" ", "_"))} if d.get("wikipedia") else {})},      # N9.686: su artículo
            "etiquetas": etiquetas_visibles(d, tax_obj, mapeo),
        })
    base = comun.ruta("site")
    os.makedirs(os.path.join(base, "data"), exist_ok=True)
    with escribir(comun.ruta("data/confianza_fuentes.json")) as fc:      # K5
        fc.write(json.dumps(exactitud_fuentes(discos), ensure_ascii=False, indent=1))
    # "Lo mejor de cada año": con nuestros discos si el año tiene datos; si no, con las listas de fin de año
    mejores, cfg_ranking = {}, (config.get("web") or {}).get("ranking_max")
    anios_discos = {}
    for d in salida:
        anios_discos[d["fecha"][:4]] = anios_discos.get(d["fecha"][:4], 0) + 1
    for anio in sorted(set(anios_discos) | set(listas), reverse=True):
        if anios_discos.get(anio, 0) >= 20:
            mejores[anio] = {"tipo": "discos", **({"corto": True} if anio_corto(salida, anio, actualizado, int((cfg_ranking or {}).get("anio") or 100)) else {})}
        elif listas.get(anio):
            mejores[anio] = {"tipo": "listas"}
    # La web carga primero un índice ligero (lo que necesitan la cuadrícula, los filtros y el orden)
    # y el detalle de la ficha (enlaces, fuentes, reseñas…) en un fichero por disco, solo al abrirlo.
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
    # Las listas de fin de año van en el índice como números de `nombres_listas`: escritas con su nombre ocupaban 193 KB solo en 2025 (la web las pone al leer)
    nombres_indice = [n for n, _ in Counter(n for d in salida for n in d["listas"]).most_common()]
    numero, otro_anio = {n: i for i, n in enumerate(nombres_indice)}, listas_de_otro_anio(listas, salida)
    for d in salida:
        det = {k: d[k] for k in CAMPOS_FICHA if d.get(k) not in (None, [], {})}
        if det.get("portada_alt"):
            det["portada_alt"] = compactar_portada(det["portada_alt"])
        fichas[d["id"]] = det
        # los puntos (interes) no van en el índice: la web los calcula con la fama y los cortes de cada nivel
        indice.append(compactar({**{k: v for k, v in d.items() if k not in CAMPOS_FICHA and k != "interes"}, "n_resenas": len(d["resenas"]), "listas": [numero[n] for n in d["listas"]],
                                 **({"listas_anio": otro_anio[d["id"]]} if d["id"] in otro_anio else {})}))
    p_ad = comun.ruta(config["rutas"].get("artistas_discos", "data/artistas_discos.json"))
    artistas_discos = json.load(open(p_ad, encoding="utf-8")) if os.path.exists(p_ad) else None      # N9.103-5.6: sin el fichero, páginas como hasta ahora
    _paginas_artista(base, discos, salida, artistas, parecidos, fama_art, indice, artistas_discos,
                     float(((cfg_web.get("artistas_colaboraciones") or {}).get("confianza_min", 0.7))))
    niv = normalizar(cfg_web.get("niveles"))          # N9.327: qué se publica de cada disco según su antigüedad (por defecto, todo)
    hoy_n = dt.date.fromisoformat(actualizado)
    _fichas_por_disco(base, salida, indice, fichas, int((cfg_web.get("ficha_relacionados") or {}).get("parecidos", 6)),
                      int((cfg_web.get("ficha_relacionados") or {}).get("mismo_artista", 20)), ids_con(salida, hoy_n, niv, "ficha_json"))
    corto = actualizado >= str(cfg_web.get("datos_cortos_desde") or "9999")
    buscador = ficheros_buscar(base, [sin_lo_que_se_calcula(x) for x in sin_familias(indice, familias)] if corto else indice, cfg_web.get("buscar"))
    ficheros_nombres(base, salida, senales, famas, buscador["letras"])          # N9.491
    p_si = comun.ruta(config["rutas"].get("sellos_info", "data/sellos_info.json"))
    logos = ficheros_sellos(base, json.load(open(p_si, encoding="utf-8")) if os.path.exists(p_si) else {}, sellos, finales_de(cfg_sellos))      # N9.644
    fichero_sellos(base, indice, int(cfg_web.get("sellos_con_fotos", 300)), logos)
    buscador["canciones"] = ficheros_canciones(base, salida, buscador["letras"], int((cfg_web.get("buscar") or {}).get("canciones_max", 400)))          # N9.563
    cuentas = ficheros_genero(base, indice, actualizado, ponderacion={"media": round(media_global, 2), "peso": peso_prior}, **(cfg_web.get("genero_reciente") or {}))
    ficheros_top(base, indice, familias, [a for a, i in mejores.items() if i["tipo"] == "discos"], int((cfg_web.get("ranking_max") or {}).get("anio") or 100))
    # X28: las listas de fin de año completas, cada una en su fichero, y la suma de todas (N9.643)
    dir_listas = _carpeta_nueva(base, "data/listas")
    for anio, n in ficheros_listas(dir_listas, listas, indice, cfg_listas).items():
        mejores.setdefault(anio, {"tipo": "discos"})["n_listas"] = n
    with escribir(os.path.join(base, "data/discos.json")) as f:
        f.write(json.dumps({"esquema": ESQUEMA, "actualizado": actualizado, "familias": familias, "mejores": mejores,
                   "cifras": {"fuentes": len(ids_fuentes), "listas": sum(i.get("n_listas", 0) for i in mejores.values())},
                   "ponderacion": {"media": round(media_global, 2), "peso": peso_prior},
                   "imprescindible": cfg_web.get("imprescindible") or {"nota": 8.0, "resenas": 3},
                   "under_radar": cfg_web.get("under_radar") or {"resenas": 2, "fama_max": 31, "max": 8},
                   **({"medios": medios} if medios else {}), "nombres_listas": nombres_indice,
                   "ranking_max": cfg_web.get("ranking_max") or {"anio": 100, "mes": 50, "semana": 20}, "puesto_en_detalle": True, "top_por_anio": True, "buscar": buscador,
                   "cuentas": cuentas, "caras": caras_genero(indice), "mi_musica_artistas": int(cfg_web.get("mi_musica_artistas", 60)),
                   "resenas_visibles": int(cfg_web.get("resenas_visibles", 6)),
                   "fama_cortes": cortes_fama(famas, niveles),
                   "discos": indice},
                  ensure_ascii=False, separators=(",", ":")))
    # U10: índice de inicio con lo que enseña la portada (desde un poco antes de los últimos 5 meses, y los próximos);
    # el completo (data/discos.json) se pide después, solo cuando hace falta. Debe cubrir el filtro por defecto de app.js.
    desde_inicio = ventana_desde(dt.date.fromisoformat(actualizado), int(cfg_web.get("inicio_meses", 5)))
    with open(os.path.join(base, "data/discos.json"), encoding="utf-8") as f:
        completo = json.load(f)
    # P1: el resto, un archivo por año (data/anio/AAAA.json); la web pide solo los años que necesita lo que se ve
    por_anio, por_mes = ficheros_por_fecha(base, completo["discos"], completo["familias"], corto)
    # N9.102-4.9: la primera pantalla baja solo lo de las últimas semanas y lo próximo (`inicio.json`, ≤ 150 KB comprimidos); el resto de la
    # ventana de inicio va en `inicio_resto.json`, que la web pide ya con la portada pintada (o antes, si lo que se abre lo necesita)
    hoy_i = dt.date.fromisoformat(actualizado)
    desde_primera = max(desde_inicio, primera_pantalla_desde(hoy_i, int(cfg_web.get("inicio_primera_dias", 45))))
    with escribir(os.path.join(base, "data/inicio_resto.json")) as f:
        f.write(json.dumps(con_esquema({"discos": sin_familias([x for x in completo["discos"] if desde_inicio <= x["fecha"] < desde_primera], completo["familias"])}), ensure_ascii=False, separators=(",", ":")))
    # «Under the radar» se calcula sobre toda la ventana de inicio, no solo sobre `inicio.json`: sus discos (el criterio de `under_radar`) van aparte en
    # `radar_discos`, así la portada los pinta ya y no cambia cuando llega `inicio_resto.json` (que se pide en silencio). Igual con los «Imprescindibles» del mes anterior
    ur = completo.get("under_radar") or {}
    radar = sorted((x for x in completo["discos"] if desde_inicio <= x["fecha"] <= actualizado and x.get("n_resenas", 0) >= ur.get("resenas", 2)
                    and (x.get("fama") or 0) < ur.get("fama_max", 31)), key=lambda x: -x.get("puntos", 0))[:int(ur.get("max", 8))]
    impr, mes_antes = completo.get("imprescindible") or {}, (hoy_i.replace(day=1) - dt.timedelta(days=1)).isoformat()[:7]
    ids_radar = {x["id"] for x in radar}
    radar += [x for x in completo["discos"] if x["id"] not in ids_radar and x["fecha"][:7] == mes_antes and (x.get("nota") or 0) >= impr.get("nota", 8) and x.get("n_notas", 0) >= impr.get("resenas", 3)]
    semanas = ficheros_semanas(base, [d for d in salida if d["fecha"] <= actualizado], {x["id"]: x for x in sin_familias(completo["discos"], completo["familias"])}, desde_primera)
    inicio = {**completo, "semanas": semanas, "desde_inicio": desde_inicio, "aviso_datos_dias": int(cfg_web.get("aviso_datos_dias", 0)), "sellos_finales": finales_de(cfg_sellos), "desde_primera": desde_primera, "total": len(completo["discos"]),
              "anios": {a: len(xs) for a, xs in sorted(por_anio.items())}, "meses": {m: len(xs) for m, xs in sorted(por_mes.items())}, "por_meses": True,
              "discos": [x for x in completo["discos"] if x["fecha"] >= desde_primera], "radar_discos": [x for x in radar if x["fecha"] < desde_primera]}
    # N9.500: color medio de cada portada, solo en lo que enseña la primera pantalla (unos 8 KB comprimidos): el hueco no se ve gris mientras llega la foto
    for clave in ("discos", "radar_discos"):
        inicio[clave] = con_tono(sin_familias(inicio[clave], completo["familias"]))
    with escribir(os.path.join(base, "data/inicio.json")) as f:
        f.write(json.dumps(con_esquema(inicio), ensure_ascii=False, separators=(",", ":")))
    # N9.95 (B2): lo mismo sin discos (7 KB comprimidos): con él y el fichero del artista se abre `?artista=` sin bajar `inicio.json` (400 KB)
    with escribir(os.path.join(base, "data/base.json")) as f:
        f.write(json.dumps(con_esquema({**{k: v for k, v in inicio.items() if k not in ("discos", "radar_discos")}, "futuros": futuros(completo["discos"], actualizado)}), ensure_ascii=False, separators=(",", ":")))
    _precargar_portadas(base, salida, actualizado)
    _idiomas_en_html(base, idiomas, (config.get("web") or {}).get("idioma_por_defecto") or idiomas[0])
    _previa_portada(base, salida, actualizado, int(cfg_web.get("previa_tarjetas", 6)), familias)
    _versionar_shell(base)
    _rss(base, salida, familias, nombres_sub, actualizado, (cfg_web.get("rss") or {}).get("max_ficheros", 40), (cfg_web.get("rss") or {}).get("subgeneros_min_discos", 0))
    _ics(base, salida, familias, actualizado)
    con_d = ids_con(salida, hoy_n, niv, "pagina_d")
    n_pag = _paginas_disco(base, [d for d in salida if d["id"] in con_d], idiomas[0])
    _intercambiar_carpetas(base)
    escribir_manifiesto(base, actualizado, cfg_web.get("presupuesto_bytes"), discos)          # N9.103-6.10: falla si un tipo de fichero se pasa de su presupuesto
    marcar_modo(base, "completa", paginas_disco=n_pag)
    print(f"site/data/discos.json: {len(salida)} discos · {n_pag} páginas de disco · RSS y calendarios generados")
