"""Etiquetas extra para clasificar:  python -m scraper.enriquecer

Solo para los discos que, con lo ya recogido, no tienen ningún subgénero
(o solo subgéneros frontera). Consulta, por este orden y según data/config.yaml:
  - Wikidata: géneros del artista (P136). API pública, sin clave.
  - Discogs: estilos del disco. API pública; sin clave solo por identificador
    (el enlace sale de MusicBrainz); con DISCOGS_TOKEN también busca.
  - Deezer: el disco exacto si MusicBrainz trae su enlace; si no, por nombre. TheAudioDB: género del artista, si nada de lo anterior lo resolvió.
El resultado se guarda en cada candidato (etiquetas_extra) y en una caché."""
from __future__ import annotations

import json
import os
import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from . import cache_almacen, datos_io
from .artistas_nombres import aplicar_resueltos, nombres_resueltos
from .bandcamp import Bandcamp
from .clasificar import Taxonomia, cargar_mapeo, clasificar_disco
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Navegador, guardar_json
from .musicbrainz import artistas_conocidos
from .portada_buscada import portada_de_bandcamp, portada_de_resena
from .punto_control import registrar, volcar_unidades
from .resenas import fusionar_resenas, leer_agregador
from .servicios import Extras, aplicar_intervalo_con_clave, completar_con_deezer, poner_deezer, quitar_deezer
from .util import normalizar


def fusionar_etiquetas_extra(previas: list[dict] | None, nuevas: list[dict]) -> list[dict]:
    """N9.103-2.3: las etiquetas extra se ACUMULAN (no se rehacen de cero): lo ya guardado se conserva y se añade lo nuevo, sin repetir
    (misma etiqueta normalizada y mismo origen). Idempotente: aplicarla dos veces da lo mismo. Así un disco no pierde las de
    TheAudioDB cuando esa pasada llega a su tope de consultas."""
    salida, vistas = [], set()
    for e in list(previas or []) + list(nuevas or []):
        clave = (normalizar(e.get("etiqueta")), e.get("origen"))
        if clave in vistas:
            continue
        vistas.add(clave)
        salida.append(e)
    return salida


def procesar_seguro(procesar, errores: list):
    """N9.307: envuelve `procesar(disco)`: si falla (fecha rota, campo ausente…) el disco se aparta con su motivo y la fase sigue."""
    def f(d):
        try:
            return procesar(d)
        except Exception as e:      # noqa: BLE001 — cualquier fallo de UN disco no debe tirar la fase entera
            errores.append({"disco": f"{d.get('artista')} – {d.get('titulo')}", "motivo": f"{type(e).__name__}: {e}"[:200]})
            return 0, 0
    return f


class Enriquecedor:
    """Los pasos por los que pasa cada disco, en orden: artista, agregadores de crítica, Deezer, portada y etiquetas de género."""

    def __init__(self, config: dict):
        R = config["rutas"]
        self.config, self.cfg = config, config["enriquecimiento"].get("etiquetas_extra") or {}
        self.tax = Taxonomia(cargar_yaml(R["taxonomia"]))
        self.mapeo = cargar_mapeo(ruta(R["mapeo_etiquetas"]))
        self.nav = Navegador(config, RAIZ)
        self.ex = Extras(self.nav, self.cfg, ruta(R["cache_etiquetas_extra"]))
        registrar(self.ex.guardar)                         # N9.307: si la paran a mitad (SIGTERM) se vacía la caché (como hace recoger)
        aplicar_intervalo_con_clave(self.nav, self.cfg)
        self.mb = cache_almacen.musicbrainz(config)        # N9.102-P3: del almacén (o del JSON si está apagado)
        self.artistas_de = {v["rg"]: v.get("artistas_id", []) for k, v in self.mb.items() if k.startswith("rg:") and v.get("rg")}
        self.por_nombre = artistas_conocidos(self.mb)      # artista ya identificado por otros discos suyos (Pretenders: «Outlaw» no sale, «Alone» sí)
        self.agregadores = [(a, re.compile(a["url"])) for a in config["enriquecimiento"].get("resenas_agregadores") or []]
        self.usar_deezer = self.cfg.get("deezer", {}).get("activo")
        self.usar_canciones = self.usar_deezer and self.cfg.get("deezer", {}).get("canciones", True)
        self.roles = {f["id"]: f.get("rol") for f in (cargar_yaml(R["fuentes"]).get("fuentes") or []) if f.get("id")}
        cfg_bc = config["enriquecimiento"].get("bandcamp") or {}
        self.bc = Bandcamp(self.nav, ruta(R["cache_bandcamp"]), int(cfg_bc.get("max_paginas_por_ejecucion", 500)),
                           reintento_error_dias=int(cfg_bc.get("reintento_error_dias", 30))) if cfg_bc.get("activo") else None
        if self.bc:
            registrar(self.bc.guardar)
        self.candado_bc = threading.Lock()

    def guardar(self) -> None:
        self.ex.guardar()
        if self.bc:
            self.bc.guardar()

    def procesar(self, d: dict) -> tuple[int, int]:
        """→ (1 si estaba sin subgénero, 1 si las etiquetas extra se lo dieron)."""
        if not d.get("mbid_artistas") and self.por_nombre.get(normalizar(d.get("artista"))):
            d["mbid_artistas"] = list(self.por_nombre[normalizar(d["artista"])])      # el disco no se encontró, el artista sí
        self.poner_agregadores(d)
        if self.usar_deezer:                          # a todos: enlace, tipo, reproductor y portada
            self.poner_de_deezer(d)
        self.buscar_portada(d)
        if self.tiene_genero(d) and not self.cfg.get("todos"):
            return 0, 0
        d["etiquetas_extra"] = extra = self.etiquetas(d)
        return 1, int(bool(extra and self._clasificar(d)))

    def _clasificar(self, d: dict) -> list[str]:
        return clasificar_disco(d, self.tax, self.mapeo, Counter(), {})["subgeneros"]

    def tiene_genero(self, d: dict) -> bool:
        return any(not self.tax.sub[s]["frontera"] for s in self._clasificar(d))

    def poner_agregadores(self, d: dict) -> None:
        for ag, rx in self.agregadores:               # a todos: reseñas completas del agregador de crítica
            url = next((u for u in [r.get("url") for r in d.get("resenas", [])] + [f.get("url") for f in d.get("fuentes", [])]
                        if u and rx.search(u)), None)
            if url:
                lista = leer_agregador(self.nav, url, ag)
                if lista:
                    fusionar_resenas(d, lista, ag["id"])

    def poner_de_deezer(self, d: dict) -> None:
        ex = self.ex
        dz = ex.deezer_exacto((d.get("enlaces") or {}).get("deezer"), d["artista"], d["titulo"]) or ex.deezer(d["artista"], d["titulo"], d.get("fecha"), not d.get("portada"), d.get("pistas"))
        if not dz:
            if (fuera := ex.deezer_fuera(d["artista"], d["titulo"])) and (d.get("deezer") or {}).get("id") == fuera:
                quitar_deezer(d)
            return
        poner_deezer(d, dz)
        d.setdefault("enlaces", {}).setdefault("deezer", dz.get("url"))
        if not d.get("portada") and dz.get("portada"):
            d["portada"] = dz["portada"]
        if not d.get("pistas") and dz.get("pistas"):
            d["pistas"] = dz["pistas"]
        if self.usar_canciones and (not d.get("canciones") or not all("i" in c and "r" in c for c in d["canciones"])):   # W6/J3 (+ enlace)
            if suyas := ex.canciones_deezer(dz.get("id")):
                d["canciones"] = suyas
                d.pop("canciones_origen", None)
            d.setdefault("canciones", [])      # sin respuesta, las que tenía
        completar_con_deezer(d, ex, self.cfg.get("deezer", {}))

    def buscar_portada(self, d: dict) -> None:
        """J1: la carátula de la página de su reseña; a todos, también a los que ya tienen género (N9.576). Si no, la de Bandcamp (N9.596)."""
        if not d.get("portada") and not (d.get("deezer") or {}).get("portada") and self.cfg.get("portada_de_resena", True):
            pr = portada_de_resena(d, self.nav, self.roles, self.ex.cache, int(self.cfg.get("portada_resena_dias", 180)))
            if pr:
                d["portada"], d["portada_origen"] = pr, "resena"
        if not d.get("portada") and not (d.get("deezer") or {}).get("portada") and self.bc:
            pb = portada_de_bandcamp(d, self.bc, self.candado_bc)
            if pb:
                d["portada"], d["portada_origen"] = pb, "bandcamp"

    def etiquetas(self, d: dict) -> list[dict]:
        """Las etiquetas de género de Wikidata, Discogs, Deezer y, si con ellas no basta, TheAudioDB."""
        cfg, ex = self.cfg, self.ex
        ids = d.get("mbid_artistas") or self.artistas_de.get(d.get("mbid"), [])
        art = self.mb.get(f"art:{ids[0]}") if ids else None
        enl_art = (art or {}).get("enlaces", {}) if art else {}
        previas = d.get("etiquetas_extra") if cfg.get("acumular_etiquetas", True) else None
        extra = []
        if cfg.get("wikidata", {}).get("activo") and enl_art.get("wikidata"):
            extra += [{"etiqueta": e, "origen": "wikidata"} for e in ex.wikidata(enl_art["wikidata"])]
        if cfg.get("discogs", {}).get("activo"):
            extra += [{"etiqueta": e, "origen": "discogs"}
                      for e in ex.discogs(d.get("enlaces", {}).get("discogs"), enl_art.get("discogs"), d["titulo"])]
        u_tidal = (d.get("enlaces") or {}).get("tidal")
        if u_tidal and cfg.get("tidal", {}).get("comprobar", True) and not ex.tidal_vivo(u_tidal):
            d["enlaces"].pop("tidal", None)         # disco que Tidal ya no tiene: la web ofrece la búsqueda
        if cfg.get("deezer", {}).get("generos", True) and (d.get("deezer") or {}).get("id"):
            extra += [{"etiqueta": g, "origen": "deezer"} for g in ex.deezer_disco(d["deezer"]["id"]).get("generos", [])]
        if cfg.get("theaudiodb", {}).get("activo"):
            # E2: TheAudioDB solo si lo anterior (MusicBrainz, Wikidata, Discogs, Deezer…) no resolvió el subgénero
            d["etiquetas_extra"] = fusionar_etiquetas_extra(previas, extra)
            resuelto = bool(d["etiquetas_extra"]) and self.tiene_genero(d)
            if resuelto and cfg["theaudiodb"].get("solo_si_sin_resolver", True):
                ex.consultas_omitidas["theaudiodb"] += 1
            else:
                extra += [{"etiqueta": e, "origen": "theaudiodb"} for e in ex.theaudiodb(d["artista"], ids[0] if ids else None)]
        return fusionar_etiquetas_extra(previas, extra)

    def precargar_wikidata(self, candidatos: list[dict]) -> None:
        """E3: los géneros de Wikidata de los discos sin subgénero, de golpe y en lotes de 50 (después cada disco los encuentra en la caché)."""
        if self.cfg.get("wikidata", {}).get("activo"):
            self.ex.precargar_wikidata([((self.mb.get(f"art:{(d.get('mbid_artistas') or [None])[0]}") or {}).get("enlaces") or {}).get("wikidata")
                                        for d in candidatos if not d.get("subgeneros") and d.get("mbid_artistas")])


def recorrer(en: Enriquecedor, candidatos: list[dict], config: dict) -> tuple[int, int, list[dict]]:
    """Discos en paralelo: Deezer, Wikidata, Discogs y TheAudioDB son webs distintas y cada una conserva su ritmo (candado por web),
    así que mientras una espera avanzan las otras. → (sin subgénero, resueltos, discos apartados por error)."""
    cfg, ex = en.cfg, en.ex
    pendientes = resueltos = 0
    hilos = max(1, int(config["peticiones"].get("hilos_enriquecer", 1)))
    # E2: con tope por carga, los artistas sin consultar (o consultados hace más) van primero; la lista de candidatos no cambia de orden
    orden = sorted(range(len(candidatos)), key=lambda i: ex.tadb_fecha(candidatos[i].get("artista") or "")) \
        if cfg.get("theaudiodb", {}).get("activo") else range(len(candidatos))
    errores_disco: list[dict] = []
    seguro = procesar_seguro(en.procesar, errores_disco)
    lista = [candidatos[i] for i in orden]
    bloque = max(1, int(cfg.get("guardar_candidatos_cada", 2000)))     # N9.307: punto de control de candidatos
    n = 0
    with ThreadPoolExecutor(max_workers=hilos) as pool:
        for ini in range(0, len(lista), bloque):
            for p_, r_ in pool.map(seguro, lista[ini:ini + bloque]):    # por bloques: al escribir no hay hilos tocando los discos
                n += 1
                volcar_unidades(n, len(candidatos), forzar=n == len(candidatos))      # N9.317: ritmo para estimar el restante
                pendientes += p_
                resueltos += r_
                if n % 100 == 0:
                    ex.guardar_a_ratos()
                    print(f"  {n}/{len(candidatos)} · consultas {dict(ex.consultas)}", flush=True)
            if ini + bloque < len(lista):
                ex.guardar()
                datos_io.escribir(config, "candidato", candidatos)     # atómico; el almacén solo reescribe los meses que cambian
    return pendientes, resueltos, errores_disco


def anotar_estado(config: dict, ex: Extras, pendientes: int, resueltos: int, errores_disco: list[dict]) -> None:
    estado_p = ruta(config["rutas"]["estado_fuentes"])
    estado = json.load(open(estado_p, encoding="utf-8")) if os.path.exists(estado_p) else {}
    estado["etiquetas_extra"] = {"discos_sin_subgenero": pendientes, "con_subgenero_tras_extra": resueltos,
                                 "consultas": dict(ex.consultas), "omitidas": dict(ex.consultas_omitidas), "llamadas_reales": dict(getattr(ex, "reales", {})),
                                 "desde_cache": dict(getattr(ex, "de_cache", {})), "bloqueos": ex.bloqueos,
                                 "avisos": ex.avisos(),
                                 "discos_con_error": len(errores_disco), "errores_disco": errores_disco[:50]}
    guardar_json(estado_p, estado, ensure_ascii=False, indent=1)


def main():
    config = cargar_config()
    en = Enriquecedor(config)
    datos_io.preparar(config, "enriquecer")       # N9.102-P4: contrato (lee candidatos del almacén)
    candidatos = datos_io.leer(config, "candidato")
    print(f"artistas unidos por su nombre: {aplicar_resueltos(candidatos, *nombres_resueltos(config))}")      # N9.620: antes de enriquecer: su género y sus enlaces ya cuentan
    en.precargar_wikidata(candidatos)
    pendientes, resueltos, errores_disco = recorrer(en, candidatos, config)
    en.guardar()
    datos_io.escribir(config, "candidato", candidatos)   # atómico (R2/E5); almacén: solo los meses que cambian
    datos_io.terminar(config, "enriquecer")
    anotar_estado(config, en.ex, pendientes, resueltos, errores_disco)
    for a in en.ex.avisos():
        print(f"  ⚠ aviso (formato cambiado o servicio caído): {a}")
    if errores_disco:
        print(f"  ⚠ {len(errores_disco)} discos apartados por error (primeros: {errores_disco[:3]})")
    print(f"Sin subgénero: {pendientes} · resueltos con etiquetas extra: {resueltos} · consultas {dict(en.ex.consultas)}")


if __name__ == "__main__":
    main()
