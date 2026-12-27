"""Oyentes en ListenBrainz y seguidores y foto en Deezer de cada artista, y popularidad de cada disco (N9.559)."""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from .config import ruta
from .artistas_estado import Plazo, agotado
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from . import wikidata_artistas as W
from .punto_control import registrar_guardado     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria
from .artistas_deezer import NADA, Enlaces, comparar_discografias, identificar, numeros_de_musicbrainz, quitar_homonimos_deezer, quitar_siluetas
from .artistas_ficha import _cache_http, _json_lb, _leer_json, caducado, fecha_repartida


def artista_deezer(canciones: list[dict], artista: str) -> int | None:
    """El número de Deezer del artista del disco: el que más se repite en sus canciones, prefiriendo el que se
    llama como el artista del disco (en una canción con invitados, el primero puede ser otro)."""
    from .util import similitud
    ids = Counter()
    nombres = {}
    for c in canciones or []:
        a = c.get("artist") or {}
        if a.get("id"):
            ids[a["id"]] += 1
            nombres[a["id"]] = a.get("name") or ""
    if not ids:
        return None
    iguales = [i for i in ids if similitud(nombres[i], artista) >= 0.85]
    return max(iguales or ids, key=lambda i: ids[i])


def _guardar_fama(p: str, fama: dict, candado: threading.Lock) -> None:
    with candado:
        guardar_json(p, fama, ensure_ascii=False, indent=0, sort_keys=True)


def _fama_lb(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, plazo: Plazo | None = None) -> str | None:
    """ListenBrainz: oyentes de cada artista, en lotes (sin clave). Devuelve el motivo si la web bloquea."""
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    hoy = dt.date.today()
    fama.setdefault("lb_fecha", {})
    dias_lb = int(cfg.get("refrescar_lb_dias", 14))               # T-A5: pedir solo nuevos o con dato de más de N días
    mbids_pedir = [m for m in mbids if caducado(fama["lb_fecha"].get(m), dias_lb, m, hoy, dias_lb)]
    lote = int(cfg.get("lote", 100))
    url = cfg.get("url_listenbrainz", "https://api.listenbrainz.org/1/popularity/artist")
    hechos = 0
    for j in range(0, len(mbids_pedir), lote):
        if agotado(plazo):
            print("  fama: se acabó el presupuesto de minutos; lo que falta sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"artist_mbids": mbids_pedir[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # regla del usuario: parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            return str(e)
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue
            print(f"  fama: lote {j // lote + 1} de ListenBrainz sin respuesta ({e})")
            continue
        hechos += len(mbids_pedir[j:j + lote])
        with candado:
            for x in datos:
                if x.get("artist_mbid"):
                    fama["lb"][x["artist_mbid"]] = x.get("total_user_count") or 0
                    fama["lb_fecha"][x["artist_mbid"]] = hoy.isoformat()
    if plazo:
        plazo.pendientes = len(mbids_pedir) - hechos
    print(f"fama: {sum(1 for m in mbids if fama['lb'].get(m))} artistas con oyentes en ListenBrainz (de {len(mbids)}; {len(mbids_pedir)} pedidos)")
    return None


def enlazar_deezer(cfg: dict, nav: Navegador, enlaces: Enlaces, candado: threading.Lock) -> None:
    """A quien se quedaría sin foto se le busca en Wikidata por su número de MusicBrainz, en lotes: su número de Deezer (N9.568: Queen y Metallica entre ellos) y,
    por si allí tampoco hay foto, el nombre de la que tenga en Wikimedia Commons (P18; libre, y la web la enlaza con su autoría). Queda en `fama["dz_mb"]`
    {mbid: {id?, img ("" = no tiene), f}}. Hasta el 27-dic no se preguntaba por quien tuviera cualquier otro disco en Deezer, aunque ese no le valiera
    (Thin Lizzy)."""
    fama, hoy, dias, lote = enlaces.fama, dt.date.today(), int(cfg.get("refrescar_enlace_dias", 180)), int(cfg.get("lote_enlace", 400))
    guardado = fama.setdefault("dz_mb", {})
    sin = enlaces.sin_foto()
    pedir = [m for m in sin if "img" not in (guardado.get(m) or {}) or caducado(guardado[m].get("f"), dias, m, hoy, 60)]
    for j in range(0, len(pedir), lote):
        try:
            r = W.deezer_y_foto_por_mbid(nav, pedir[j:j + lote])
        except (Bloqueado, Prohibido) as e:              # regla del usuario: parar y avisar; Deezer sigue con lo que ya sabe
            print(f"  ⚠ Wikidata bloquea: {e}. Se para y se avisa.")
            break
        except ConnectionError as e:
            print(f"  fama Deezer: Wikidata sin respuesta ({e}); se pide en la próxima ejecución")
            break
        if r is None:
            print(f"  fama Deezer: falló la consulta a Wikidata de {len(pedir[j:j + lote])} artistas; se repite en la próxima ejecución")
            continue
        with candado:
            for m in pedir[j:j + lote]:
                guardado[m] = {"f": hoy.isoformat(), "img": "", **r.get(m, {})}
    de = [guardado.get(m) or {} for m in sin]
    if sin:
        print(f"fama: de {len(sin)} artistas sin foto en Deezer, Wikidata da el número de {sum(1 for e in de if e.get('id'))} y una foto libre de {sum(1 for e in de if e.get('img'))}")


def foto_deezer(info: dict) -> str:
    """El identificador de la foto en el servidor de imágenes de Deezer ('' = no tiene): la web la pide directamente (medido el 22-dic: 0,2 s en vez
    de 1 s pasando por api.deezer.com, que contesta con otra dirección). Es un enlace, no una copia: sus condiciones no dejan copiarla."""
    m = re.search(r"/artist/([0-9a-f]{32})/", info.get("picture_big") or "")
    return m[1] if m and m[1] != NADA else ""


class _SinCupo(Exception):
    """Se acabaron los minutos o las peticiones a Deezer de esta carga."""


class _Deezer:
    """Las peticiones a Deezer de una carga, con su cupo y su plazo. Un bloqueo (`Bloqueado`, `Prohibido`) sube: quien llama para y avisa."""

    def __init__(self, cfg: dict, nav: Navegador, fama: dict, candado: threading.Lock, p: str, plazo: Plazo | None):
        self.nav, self.fama, self.candado, self.p, self.plazo = nav, fama, candado, p, plazo
        self.refrescar, self.maximo = int(cfg.get("refrescar_dias", 90)), int(cfg.get("max_consultas_deezer", 4000))
        self.repetida, self.consultas = int(cfg.get("silueta_repetida", 3)), 0

    def pedir(self, url: str) -> dict | None:
        """La respuesta, o None si no contestó bien (no se apunta nada y se pide otro día)."""
        if agotado(self.plazo) or self.consultas >= self.maximo:
            raise _SinCupo("los minutos" if agotado(self.plazo) else "las peticiones")
        try:
            pag = self.nav.get(url, usar_cache=True, acepta="application/json")
            self.consultas += 0 if getattr(pag, "desde_cache", False) else 1
            r = json.loads(pag.texto) if pag.estado == 200 else None
            return r if isinstance(r, dict) else None
        except (ConnectionError, ValueError):
            return None

    def artista_del_disco(self, d: dict) -> int | None:
        """El número del artista sale de las canciones del disco (casi siempre ya guardadas)."""
        if not (alb := (d.get("deezer") or {}).get("id")):
            return None
        k = str(alb)
        if k not in self.fama["dz_disco"]:
            url = f"https://api.deezer.com/album/{alb}/tracks?limit=100"
            aid = artista_deezer((_cache_http(self.nav, url) or self.pedir(url) or {}).get("data") or [], d.get("artista") or "")
            if aid:
                with self.candado:
                    self.fama["dz_disco"][k] = aid
        return self.fama["dz_disco"].get(k)

    def ficha(self, aid: int, con_nombre: bool = False) -> None:
        """Seguidores, foto y cómo se llama en Deezer; no se repite hasta pasados `refrescar_dias`."""
        e = self.fama["dz"].get(str(aid)) or {}
        if e.get("fecha") and "foto" in e and ("n" in e or not con_nombre) and (dt.date.today() - dt.date.fromisoformat(e["fecha"])).days <= self.refrescar:
            return
        antes = self.consultas
        info = self.pedir(f"https://api.deezer.com/artist/{aid}") or {}
        if "nb_fan" in info:
            with self.candado:
                self.fama["dz"][str(aid)] = {"fans": info["nb_fan"], "foto": foto_deezer(info), "n": info.get("name") or "", "fecha": dt.date.today().isoformat()}
        if self.consultas > antes and self.consultas % 200 == 0:
            _guardar_fama(self.p, self.fama, self.candado)
            print(f"  fama: {self.consultas} consultas a Deezer", flush=True)


def _fama_dz(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, p: str, plazo: Plazo | None = None,
             fichas: dict[str, dict] | None = None) -> str | None:
    """Deezer: el número de cada artista (`artistas_deezer`), sus seguidores y su foto. `fichas`: las de MusicBrainz ya leídas ({mbid: {nombre, discografia}}).
    Devuelve el motivo si la web bloquea."""
    fichas, dz, bloqueo, cortado = fichas or {}, _Deezer(cfg, nav, fama, candado, p, plazo), None, False
    with candado:
        quitar_siluetas(fama, dz.repetida)
    try:
        for d in discos:
            if aid := dz.artista_del_disco(d):
                dz.ficha(aid)
        if (cfg.get("homonimos") or {}).get("activo"):
            comparar_discografias(cfg["homonimos"], discos, fichas, fama, dz.pedir, candado)
        limpia = {**fama, "dz_disco": dict(fama["dz_disco"])}         # la web no usa los enlaces de los homónimos: aquí tampoco cuentan como «ya tiene foto»
        for k in ("dz_mb", "dz_titulos"):
            limpia[k] = fama.setdefault(k, {})
        quitar_homonimos_deezer(discos, limpia, int(cfg.get("homonimo_fans_min", 20000)))
        enlaces = Enlaces(discos, limpia, {m: e.get("nombre") for m, e in fichas.items()})
        for aid in enlaces.por_confirmar():
            dz.ficha(aid, con_nombre=True)
        buscar = cfg.get("identificar") or {}
        pasos = [lambda: None,                                        # lo que ya se sabía y lo que enlaza MusicBrainz
                 lambda: enlazar_deezer(cfg, nav, enlaces, candado) if cfg.get("enlazar_wikidata", True) else None,
                 lambda: identificar(buscar, discos, fichas, enlaces, dz.pedir, candado) if buscar.get("activo") else None]
        for paso in pasos:                                            # cada uno, solo con los que el anterior dejó sin foto
            paso()
            for aid in enlaces.de_fuera():
                dz.ficha(aid)
    except _SinCupo as e:
        cortado = True
        print(f"  fama Deezer: se acabaron {e} de esta carga; el resto sigue en la próxima ejecución")
    except (Bloqueado, Prohibido) as e:                               # regla del usuario: parar y avisar
        bloqueo = str(e)
        print(f"  ⚠ Deezer bloquea: {e}. Se para y se avisa.")
    print(f"fama: {len(fama['dz'])} artistas con seguidores en Deezer · {dz.consultas} consultas")
    if plazo and not bloqueo:
        plazo.pendientes = 1 if cortado else 0
    return bloqueo


def fama_artistas(config: dict, discos: list[dict], nav: Navegador) -> dict:
    """Oyentes de cada artista en ListenBrainz y seguidores en Deezer → data/fama_artistas.json
    {lb: {mbid: oyentes}, dz: {id_deezer: {fans, foto, n: nombre, fecha}}, dz_disco: {id_album_deezer: id_artista_deezer}, dz_enlace, dz_mb y dz_titulos: `artistas_deezer`}.
    T-A10: ListenBrainz y Deezer van a la vez (un hilo por servidor)."""
    cfg = (config.get("artistas") or {}).get("fama") or {}
    p = ruta(config["rutas"].get("fama_artistas", "data/fama_artistas.json"))
    fama = _leer_json(p, {})
    fama.setdefault("lb", {}), fama.setdefault("dz", {}), fama.setdefault("dz_disco", {})
    if not cfg.get("activo", True):
        return fama
    candado = threading.Lock()
    fama["dz_enlace"] = numeros_de_musicbrainz(config, discos)
    fichas = _leer_json(ruta(config["rutas"].get("cache_artistas", "data/cache/artistas.json")), {})
    with ThreadPoolExecutor(2) as ex:
        f1 = ex.submit(_fama_lb, cfg, discos, nav, fama, candado)
        f2 = ex.submit(_fama_dz, cfg, discos, nav, fama, candado, p, None, fichas)
        f1.result(), f2.result()
    _guardar_fama(p, fama, candado)
    return fama


def _escuchas_de_canciones(pop_cfg: dict, R: dict, rgs: list[str], nav: Navegador, pop: dict, est: dict, plazo: Plazo | None) -> str | None:
    """N9.672: las escuchas de cada canción («la más escuchada» de la ficha y el orden del buscador), que antes eran el puesto de Deezer. Lo que no dé
    tiempo sigue otro día. Devuelve el motivo si la web bloquea."""
    from . import popularidad as P
    from .detalles_mb import Detalles
    copia = Detalles.abrir(ruta(R["indice_detalles_mb"]) if R.get("indice_detalles_mb") else None)
    if not copia:
        print("  escuchas por canción: sin la copia de MusicBrainz no se sabe qué canciones preguntar; se dejan las que había")
        return None
    url, con, discos = pop_cfg.get("url_canciones", "https://api.listenbrainz.org/1/popularity/recording"), 0, 0
    for lote in P.lotes_de_canciones(pop, est, rgs, copia.grabaciones, int(pop_cfg.get("lote_canciones", 1000))):
        if agotado(plazo):
            print("  escuchas por canción: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"recording_mbids": list(dict.fromkeys(i for ids in lote.values() for i in ids if i))})
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            return str(e)
        except ConnectionError as e:
            print(f"  escuchas por canción: un lote sin respuesta ({e})")
            continue
        con += P.registrar_canciones(pop, est, lote, datos)
        discos += len(lote)
    print(f"  escuchas por canción: {con} discos con dato de {discos} preguntados")
    return None


def _popularidad(cfg: dict, R: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """Popularidad (ListenBrainz): oyentes y escuchas de cada disco, en lotes. Devuelve el motivo si la web bloquea."""
    pop_cfg = cfg.get("popularidad") or {}
    if not pop_cfg.get("activo", True):
        return None
    from . import popularidad as P
    p_pop = ruta(R.get("popularidad", "data/popularidad.json"))
    p_est = ruta(R.get("popularidad_estado", "data/popularidad_estado.json"))
    pop, est = _leer_json(p_pop, {}), _leer_json(p_est, {})
    registrar_guardado(p_est, est)
    registrar_guardado(p_pop, pop)
    hoy = dt.date.today()
    rgs = [d["mbid"] for d in discos if d.get("mbid")]
    # N9.103-5.11: los que ya traían oyentes antes de existir el estado se anotan hoy repartidos (no se vuelven a pedir todos a la vez)
    for m in pop:
        est.setdefault(m, {"f": fecha_repartida(m, int(pop_cfg.get("refrescar_dias", 30)), hoy), "r": P.DATO})
    pend = [m for m in dict.fromkeys(rgs) if P.toca_preguntar(est, m, hoy, int(pop_cfg.get("refrescar_dias", 30)),
                                                              int(pop_cfg.get("sin_dato_dias", 90)), int(pop_cfg.get("reparto_caducidad_dias", 30)))]
    lote = int(pop_cfg.get("lote", 100))
    url = pop_cfg.get("url", "https://api.listenbrainz.org/1/popularity/release-group")
    ok, bloq, preguntados = 0, None, 0
    for j in range(0, len(pend), lote):
        if agotado(plazo):
            print("  popularidad: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"release_group_mbids": pend[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            bloq = str(e)
            break
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue con el resto
            print(f"  popularidad: lote {j // lote + 1} sin respuesta ({e})")
            continue
        ok += P.registrar_lote(pop, est, pend[j:j + lote], datos, hoy)[0]
        preguntados += len(pend[j:j + lote])
        cada = int(pop_cfg.get("guardar_cada_lotes", 10))
        if cada and (j // lote + 1) % cada == 0:        # N9.301: el punto de control periódico sube lo que haya en disco
            guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
            guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
    guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    if not bloq and preguntados == len(pend):
        bloq = _escuchas_de_canciones(pop_cfg, R, rgs, nav, pop, est, plazo)
        guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
        guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(pend) - preguntados
    print(f"popularidad: {len(pop)} discos con oyentes en ListenBrainz (de {len(rgs)} con identificador; {len(pend)} preguntados ahora, {ok} con dato)")
    return bloq
