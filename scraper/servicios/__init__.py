"""Los servicios que consulta `scraper.enriquecer`, uno por fichero (N9.599). `Extras` los reúne: una caché, unos contadores y un aviso por servicio."""
# ruff: noqa: F401
from __future__ import annotations

from .comun import Servicio
from .deezer import VERSION_BUSCAR_DEEZER, Deezer, artista_principal, completar_con_deezer, es_adelanto, mismo_titulo_escrito, poner_deezer, quitar_deezer, quitar_deezer_ajeno, sello_de_deezer, titulo_base
from .discogs import Discogs, aplicar_intervalo_con_clave
from .theaudiodb import TheAudioDB
from .tidal import Tidal
from .wikidata import Wikidata


class Extras(Wikidata, Discogs, Deezer, Tidal, TheAudioDB):
    pass
