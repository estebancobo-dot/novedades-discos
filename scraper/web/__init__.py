"""Prepara los datos de la web:  python -m scraper.web

Lee data/discos.json y data/taxonomia.yaml y escribe en site/:
  data/discos.json   lo que la web necesita (incluida la taxonomía: los filtros se
                     construyen solos al añadir familias o subgéneros)
  rss/*.xml          un RSS por familia y por subgénero (y uno con todo)
  cal/*.ics          calendario de "próximamente" por familia (para suscribirse)

N9.110: antes un solo scraper/web.py; ahora un paquete por responsabilidad (se reexporta todo aquí, así `from scraper.web import x` sigue valiendo):
  comun       URL_WEB, claves de archivo, carpetas atómicas, avisos de entradas   confianza  confianza de fecha y exactitud de fuentes
  portadas    hosts, copias propias, abreviaturas, srcset, registro compacto      resenas    notas, resumen, destacados, medios, puesto del año
  fama        fama 0–100 y puntos                                                 idiomas    textos en varios idiomas
  artistas    data/artistas y a/<clave>.html                                      fichas     data/d/<id>.json y d/<id>.html
  feeds       sitemap, RSS y calendarios                                          previa     previa y precarga de index.html
  principal   main()
Ojo con lo que se cambia en las pruebas: URL_WEB, ruta y _ATOMICO se leen de `scraper.web.comun` (poner `web.comun.URL_WEB`, no `web.URL_WEB`).
"""
from __future__ import annotations

from .comun import (  # noqa: F401
    URL_WEB, TROZOS_FICHA, trozo_ficha, CAMPOS_FICHA, CAMPOS_ARTISTA_OPCIONALES, _ATOMICO, _PENDIENTES, _carpeta_nueva, _intercambiar_carpetas, clave_archivo, clave_respaldo, marcar_modo, exigir_entradas, _norm_artista, _absoluta,
)
from .confianza import (  # noqa: F401
    ROLES_CON_FECHA_DE_LANZAMIENTO, _SIN_LANZAMIENTO, _ids_sin_lanzamiento, _da_lanzamiento, confianza_fecha, exactitud_fuentes,
)
from .portadas import (  # noqa: F401
    hosts_imagen, portada_permitida, _portadas, _portadas_remotas, expandir_portada, _RX_CAA, _RX_DZ, DEFECTOS_INDICE, compactar_portada, compactar, TAMANOS_TARJETA, srcset_portada, tono,
)
from .resenas import (  # noqa: F401
    etiquetas_visibles, nota_10, nota_agregada_disco, medios_filtro, puestos_del_anio, cita, resumen, nombre_publico, listas_por_medio, es_destacado, puntuacion,
)
from .fama import (  # noqa: F401
    senales_fama, compartir_fama_artista, PESOS_FAMA, fama, cortes_fama, interes,
)
from .idiomas import (  # noqa: F401
    _en_idiomas, _traducciones, _sub, _idiomas_en_html,
)
from .artistas import (  # noqa: F401
    _paginas_artista, _paginas_artista_html, _CLAVES_ARTISTAS,
)
from .fichas import (  # noqa: F401
    _fichas_por_disco, _paginas_disco,
)
from .feeds import (  # noqa: F401
    escribir_sitemap, _rss, _ics, _ics_txt,
)
from .previa import (  # noqa: F401
    regenerar_previa, _versionar_shell, _RX_LIGERA, _orden_semana, MIN_VISIBLES, _previa_portada, _precargar_portadas,
)
from .entidades import (  # noqa: F401
    escribir_entidades,
)
from .principal import (  # noqa: F401
    main,
)
from .comun import ruta  # noqa: F401
