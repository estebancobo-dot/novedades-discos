"""Qué artista de Deezer es cada uno de los nuestros: de ahí salen su foto y sus seguidores (N9.684). Lo usan la fase `artistas`, que pregunta, y la web,
que solo lee. A un artista se le reconoce por su número de MusicBrainz; si no lo tiene, por su nombre.

De dónde sale su número de Deezer (`data/fama_artistas.json`), por orden:
  1. sus discos (`dz_disco`): primero los que firma con el nombre de esa página y luego los que firma con el suyo;
  2. sus discos firmados de otra manera («Ozzy Osbourne & Black Sabbath»), si Deezer dice que ese número es de él (`dz[…].n`);
  3. el enlace que tiene MusicBrainz (`dz_enlace`);
  4. Wikidata (`dz_mb`);
  5. su discografía (`dz_titulos`): se llama igual en Deezer y allí están discos suyos."""
from __future__ import annotations

import datetime as dt
import re
import threading
from collections import Counter

from .artistas_ficha import caducado, principal
from .servicios.deezer import artista_principal
from .util import clave_nombre


NADA = "d41d8cd98f00b204e9800998ecf8427e"          # la huella MD5 de un fichero vacío: así escribe Deezer «sin foto»


def _clave(nombre: str | None) -> str:
    return clave_nombre(nombre) or (nombre or "").casefold().strip()          # sin letras latinas («恋人の夢»): tal cual


def quien_es(d: dict) -> str:
    """Con qué se reconoce al artista de un disco: su número de MusicBrainz o, si no está allí, su nombre."""
    return principal(d) or _clave(d.get("artista"))


def quitar_homonimos_deezer(discos: list[dict], fama: dict, fans_min: int) -> list[str]:
    """Un grupo desconocido que se llama como uno famoso (hay otro «The Beatles») salía con la foto y los seguidores del famoso, porque Deezer
    solo mira el nombre. Si MusicBrainz sabe quién es, ListenBrainz ya contestó que no lo escucha nadie y Deezer le da `fans_min` seguidores o más,
    no es el mismo: se quita su enlace con Deezer. Devuelve los nombres (22-dic: 2 de 1.030 artistas con más de 20.000)."""
    dz_disco, dz, lb, vistos = (fama.get(k) or {} for k in ("dz_disco", "dz", "lb", "lb_fecha"))
    fuera = set()
    for d in discos:
        m, k = principal(d), str((d.get("deezer") or {}).get("id"))
        if m in vistos and not lb.get(m) and ((dz.get(str(dz_disco.get(k))) or {}).get("fans") or 0) >= fans_min:
            del dz_disco[k]
            fuera.add(d.get("artista") or "")
    return sorted(fuera)


def quitar_siluetas(fama: dict, repetida: int) -> int:
    """Deezer da a veces la dirección de una silueta gris, o de una imagen en blanco, como si fuera una foto. Se la reconoce porque la llevan `repetida` artistas
    o más (27-dic: 143 con cinco imágenes, entre ellos Slash y Fishbone; dos números con la misma foto son el mismo artista con dos fichas): es «no tiene».
    Devuelve cuántas quitó."""
    fichas = [e for e in (fama.get("dz") or {}).values() if e.get("foto")]
    veces = Counter(e["foto"] for e in fichas)
    malas = [e for e in fichas if e["foto"] == NADA or veces[e["foto"]] >= repetida]
    for e in malas:
        e["foto"] = ""
    return len(malas)


_ENLACE = re.compile(r"deezer\.com/(?:[a-z]{2}/)?artist/(\d+)")


def numeros_de_musicbrainz(config: dict, discos: list[dict]) -> dict[str, dict]:
    """{mbid: {id}} de los artistas a los que MusicBrainz enlaza con Deezer: lo guardó la recogida, no se pide nada."""
    from . import cache_almacen
    cache, res = cache_almacen.musicbrainz(config) if (config.get("rutas") or {}).get("cache_musicbrainz") else {}, {}
    for m in {m for d in discos if (m := principal(d))}:
        if n := _ENLACE.search(((cache.get("art:" + m) or {}).get("enlaces") or {}).get("deezer") or ""):
            res[m] = {"id": int(n[1])}
    return res


def _de_fuera(quien: str | None, fama: dict) -> list[int]:
    return [e["id"] for k in ("dz_enlace", "dz_mb", "dz_titulos") if (e := (fama.get(k) or {}).get(quien) or {}).get("id")]


def _por_su_disco(d: dict, fama: dict) -> int | None:
    return (fama.get("dz_disco") or {}).get(str((d.get("deezer") or {}).get("id")))


def del_disco(d: dict, fama: dict) -> int | None:
    """El número del artista de un disco: por el propio disco o, si no está en Deezer, por lo que se sabe del artista."""
    return _por_su_disco(d, fama) or next(iter(_de_fuera(quien_es(d), fama)), None)


class Enlaces:
    """El número de Deezer de cada artista, mirando TODOS sus discos: hasta el 27-dic se miraba disco a disco y 135 artistas con otro disco en Deezer salían
    sin foto (Thin Lizzy, Neil Young). `nombres`: {número de MusicBrainz: nombre de su ficha}."""

    def __init__(self, discos: list[dict], fama: dict, nombres: dict[str, str | None]):
        self.fama, self.nombres = fama, nombres
        self.en_mb = {m for d in discos if (m := principal(d))}
        self.paginas = list(dict.fromkeys((quien_es(d), d.get("artista") or "") for d in discos))
        self.por: dict[str, dict[str, dict[int, set]]] = {}           # artista → firma del disco → número de Deezer → los demás artistas de esos discos
        for d in discos:
            if aid := _por_su_disco(d, fama):
                self.por.setdefault(quien_es(d), {}).setdefault(_clave(d.get("artista")), {}).setdefault(aid, set()).update((d.get("mbid_artistas") or [])[1:])

    def ficha(self, aid: int | None) -> dict:
        return (self.fama.get("dz") or {}).get(str(aid)) or {}

    def _propios(self, quien: str, nombre: str) -> set[str]:
        """Los nombres con los que Deezer puede llamarlo. De «Denzel Curry and Kenneth Blume», sin MusicBrainz, el primero que firma."""
        return {_clave(nombre), _clave(self.nombres.get(quien) or artista_principal(nombre))} - {""}

    def _es_suyo(self, aid: int, firma: str, invitados: set[str], quien: str, propios: set[str]) -> bool:
        """Mientras no se sepa cómo se llama en Deezer, solo vale el disco que firma con su nombre. Sabiéndolo, nunca el de quien firma con él (la foto de
        Tom Paxton en «John McCutcheon & Tom Paxton»)."""
        n = _clave(self.ficha(aid).get("n"))
        if not n or n in propios:
            return bool(n) or firma in propios
        return quien in self.en_mb and firma in propios and n not in {_clave(self.nombres.get(m)) for m in invitados}

    def _de_sus_discos(self, quien: str, nombre: str) -> list[int]:
        propios, pagina = self._propios(quien, nombre), _clave(nombre)
        suyos = [(firma != pagina, firma not in propios, -(self.ficha(a).get("fans") or 0), a) for firma, ids in self.por.get(quien, {}).items()
                 for a, invitados in ids.items() if self._es_suyo(a, firma, invitados, quien, propios)]
        return [x[-1] for x in sorted(suyos)]

    def opciones(self, quien: str, nombre: str) -> list[int]:
        """Sus números de Deezer, el más seguro primero. Deezer tiene páginas repetidas del mismo artista: si el disco lleva a una con menos seguidores que la que
        enlaza MusicBrainz, manda la de MusicBrainz (Danheim, 128 contra 38.330)."""
        ids, e = list(dict.fromkeys(self._de_sus_discos(quien, nombre) + _de_fuera(quien, self.fama))), self._enlazado(quien)
        fans = lambda a: self.ficha(a).get("fans") or 0
        return [e, *(a for a in ids if a != e)] if e in ids and self.ficha(e).get("foto") and fans(e) > fans(ids[0]) else ids

    def _enlazado(self, quien: str) -> int | None:
        return ((self.fama.get("dz_enlace") or {}).get(quien) or {}).get("id")

    def de_fuera(self) -> list[int]:
        """Los números que no salen de los discos, de quien por sus discos no tiene foto: hay que pedir su ficha aparte."""
        return list(dict.fromkeys(a for q, nombre in self.paginas if not any(self.ficha(x).get("foto") for x in self._de_sus_discos(q, nombre))
                                  for a in _de_fuera(q, self.fama)))

    def de(self, quien: str, nombre: str) -> int | None:
        """El primero que tenga foto; si ninguno la tiene, el más seguro."""
        ids = self.opciones(quien, nombre)
        return next((a for a in ids if self.ficha(a).get("foto")), ids[0] if ids else None)

    def sin_foto(self) -> list[str]:
        """Los números de MusicBrainz de quienes se quedarían sin foto en alguna de sus páginas."""
        return list(dict.fromkeys(q for q, nombre in self.paginas if q in self.en_mb and not self.ficha(self.de(q, nombre)).get("foto")))

    def por_confirmar(self) -> list[int]:
        """Los que solo se pueden dar por buenos sabiendo cómo se llaman en Deezer: discos con otra firma o de quien no está en MusicBrainz."""
        su = {q: _clave(self.nombres.get(q)) for q in self.por}
        otros = {e for q, firmas in self.por.items() if (e := self._enlazado(q)) and "n" not in self.ficha(e) and not any(e in ids for ids in firmas.values())}      # la otra página del mismo artista
        return sorted(otros | {a for q, firmas in self.por.items() for firma, ids in firmas.items() for a in ids
                       if (q not in self.en_mb or su[q] and firma != su[q]) and "n" not in self.ficha(a)})


def elegir(candidatos: dict[int, set[str]], suyos: set[str], veces: Counter, nombre: str, comun: int, comunes_min: int) -> tuple[int, str] | None:
    """De los que se llaman igual en Deezer ({número: sus títulos}), cuál es el nuestro, y el título que lo prueba; None si no se puede saber.
    Un título que llevan `comun` artistas o más («Live», «Greatest Hits», «Home»), o que es el nombre del grupo, no distingue a dos con el mismo nombre: hacen
    falta `comunes_min` y que no haya otro candidato. Si dos candidatos tienen títulos propios suyos, gana el que tenga más, y al menos dos."""
    from .radar import titulo_base
    raro = lambda t: veces[t] < comun and t != titulo_base(nombre)
    iguales = {a: sorted((t for t in titulos & suyos if t), key=lambda t: (not raro(t), t)) for a, titulos in candidatos.items()}
    puntos = {a: (sum(map(raro, ts)), len(ts)) for a, ts in iguales.items()}
    orden = sorted(puntos, key=puntos.get, reverse=True)
    if not orden:
        return None
    (raros, todos_), segundo = puntos[orden[0]], puntos[orden[1]][0] if len(orden) > 1 else 0
    vale = (not segundo or raros >= 2 and raros > segundo) if raros else len(orden) == 1 and todos_ >= comunes_min
    return (orden[0], iguales[orden[0]][0]) if vale else None


def _titulos(discos: list[dict], fichas: dict[str, dict]) -> tuple[dict[str, set[str]], Counter]:
    """({artista: títulos de su discografía de MusicBrainz y de sus discos nuestros}, {título: cuántos artistas tienen uno que se llama así})."""
    from .radar import titulo_base
    suyos: dict[str, set[str]] = {m: {titulo_base(x.get("t")) for x in e.get("discografia") or []} for m, e in fichas.items()}
    for d in discos:
        suyos.setdefault(quien_es(d), set()).add(titulo_base(d.get("titulo")))
    return suyos, Counter(t for ts in suyos.values() for t in ts)


def comparar_discografias(cfg: dict, discos: list[dict], fichas: dict[str, dict], fama: dict, pedir, candado: threading.Lock) -> None:
    """N9.690: un disco que MusicBrainz no tiene se unía al único artista que se llama así, y a veces es otro («Isis», indie-pop, con la ficha del grupo de metal).
    Se compara la discografía de MusicBrainz con la de quien firma el disco en Deezer: si ninguno de sus títulos coincide, no es él. Con menos de `titulos_min` en
    alguna de las dos no se decide. Queda en `fama["dz_mismo"]` {«artista:número de Deezer»: {f, si}}.
    Medido el 27-dic con 4.924 artistas ya seguros: 19 no comparten ninguno (0,4 %); de los unidos por el nombre con respuesta guardada, 4 (Isis, Suspiria, Mecano y Tony Rice), y los cuatro eran otro."""
    from .radar import titulo_base, url_discos_artista
    hoy, dias, reparto, minimo = dt.date.today(), int(cfg.get("refrescar_dias", 90)), int(cfg.get("reparto_dias", 60)), int(cfg.get("titulos_min", 3))
    hechos, nuevos, vistos = fama.setdefault("dz_mismo", {}), 0, set()
    for d in discos:
        m, aid = principal(d) or next(iter(d.get("no_es_artista") or []), None), _por_su_disco(d, fama)
        k = f"{m}:{aid}"
        if d.get("mbid") or not m or not aid or k in vistos or not caducado((hechos.get(k) or {}).get("f"), dias, k, hoy, reparto):
            continue
        vistos.add(k)
        suyos = {titulo_base(x.get("t")) for x in (fichas.get(m) or {}).get("discografia") or []} - {""}
        if len(suyos) < minimo or (r := pedir(url_discos_artista(aid))) is None:
            continue
        en_deezer = {titulo_base(x.get("title")) for x in r.get("data") or []} - {""}
        si = bool(suyos & en_deezer) or len(en_deezer) < minimo
        with candado:
            hechos[k] = {"f": hoy.isoformat(), "si": si}
        nuevos += not si
    print(f"fama: {len(vistos)} artistas unidos por su nombre, comparados con Deezer por su discografía; {nuevos} eran otro")


def ajenos(fama: dict) -> dict[str, set[str]]:
    """{disco de Deezer: los artistas de MusicBrainz que se llaman como quien lo firma y no son él}."""
    por_numero: dict[str, set[str]] = {}
    for k, v in (fama.get("dz_mismo") or {}).items():
        if not v.get("si"):
            m, _, aid = k.rpartition(":")
            por_numero.setdefault(aid, set()).add(m)
    return {alb: por_numero[str(aid)] for alb, aid in (fama.get("dz_disco") or {}).items() if str(aid) in por_numero}


def identificar(cfg: dict, discos: list[dict], fichas: dict[str, dict], enlaces: Enlaces, pedir, candado: threading.Lock) -> None:
    """Busca en Deezer a los que siguen sin número y se queda con el que tiene sus discos; que se llame igual no basta. Queda en `fama["dz_titulos"]`
    {artista: {id?, t: título que lo prueba, f}}; el que no está no se vuelve a buscar en `refrescar_dias`. Los más escuchados, primero.
    Medido el 27-dic con respuestas guardadas de 5.480 artistas ya enlazados: 5.266 salen iguales, 190 se quedan sin decidir y 24 distintos (casi todos
    tienen dos fichas en Deezer). Con la discografía de otro artista cualquiera, 0 de 5.445."""
    from .radar import titulo_base, url_buscar_artista, url_discos_artista
    fama, hoy, dias, reparto = enlaces.fama, dt.date.today(), int(cfg.get("refrescar_dias", 90)), int(cfg.get("reparto_dias", 60))
    suyos, veces = _titulos(discos, fichas)
    en_mb = {_clave(d.get("artista")) for d in discos if principal(d)}
    hechos = fama.setdefault("dz_titulos", {})
    cola = {}
    for d in discos:
        q, m = quien_es(d), principal(d)
        nombre = enlaces.nombres.get(q) or d.get("artista") or ""
        # quien aún no tiene leída su ficha de MusicBrainz espera a la próxima carga: sin su discografía saldría «no está». Y la página de un nombre es de quien está en MusicBrainz
        if q and q not in cola and (q in fichas if m else q not in en_mb) and not enlaces.opciones(q, nombre):
            cola[q] = nombre
    pendientes = [q for q in cola if caducado((hechos.get(q) or {}).get("f"), dias, q, hoy, reparto)]
    nuevos = 0
    for q in sorted(pendientes, key=lambda q: (-((fama.get("lb") or {}).get(q) or 0), q)):
        r = pedir(url_buscar_artista(cola[q]))
        if r is None:                                                 # no contestó: no es un «no está»
            continue
        candidatos = {}
        for a in r.get("data") or []:
            if a.get("id") and _clave(a.get("name")) == _clave(cola[q]):
                discos_dz = pedir(url_discos_artista(a["id"]))
                candidatos[a["id"]] = None if discos_dz is None else {titulo_base(x.get("title")) for x in discos_dz.get("data") or []}
        if None in candidatos.values():
            continue
        e = elegir(candidatos, suyos.get(q) or set(), veces, cola[q], int(cfg.get("titulo_comun", 3)), int(cfg.get("comunes_min", 2)))
        with candado:
            hechos[q] = {"f": hoy.isoformat(), **({"id": e[0], "t": e[1]} if e else {})}
        nuevos += bool(e)
    print(f"fama: {nuevos} de {len(pendientes)} artistas sin enlazar, reconocidos en Deezer por su discografía ({len(cola) - len(pendientes)} ya buscados)")
