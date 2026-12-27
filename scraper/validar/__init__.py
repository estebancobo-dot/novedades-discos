"""Validación automática de todas las capas: python -m scraper.validar

Para cada requisito de data/requisitos.yaml ejecuta sus comprobaciones (funciones de este paquete, un fichero por tema, o
resultados de la prueba en navegador "web:NOMBRE" leídos de data/validacion_web.json) y escribe:
  - data/validacion.json: estado de cada comprobación, requisito y capa;
  - docs/validacion.md: el mismo resultado para leer (semáforo por capa, fallos y por qué);
  - data/historial_validacion.json: cifras de cada ejecución, para ver saltos semana a semana.
Estados: ok · aviso · fallo · sin_datos (no se puede medir todavía) · sin_comprobar (no hay comprobación).
Umbrales en data/config.yaml → validacion. Nada se revisa a mano: todo sale de los datos."""
# ruff: noqa: F401
from . import comun, reglas, clasificacion, fuentes, discos, modelo, artistas, web, procesos, motor      # al importarse, cada tema apunta sus comprobaciones
from .comun import COMPROBACIONES, Contexto, ORDEN, _clave_titulo, _leer, leer_csv
from .reglas import registros_danados
from .clasificacion import (
    _indices, _sp, alias_dudosos, construir_muestra_ciega, disco_de_fila, etiquetas_dominantes, leer_muestra, medir_muestra,
    metricas_por_clase, muestra_ciega_cobertura, muestra_de_referencia, subgeneros_de_taxonomia, verdad_de_fila, wilson,
)
from .fuentes import (
    aciertos_bajos, caidas_de_items, descubrimiento_referencias, fechas_amontonadas, fuentes_sin_aportacion, fuentes_sin_frescura,
    intervalo_y_crawl_delay, lecturas_que_no_llegan, meses_perdidos, metricas_sin_por_fuente, sin_url_del_anio, terminos_de,
    terminos_pendientes,
)
from .discos import cobertura_universo_pct, ids_unicos, resenas_enlazan_a_su_disco, titulos_casi_iguales
from .artistas import aportacion_fuentes_artistas, calidad_artistas
from .web import estado_presupuesto, idiomas_completos, portadas_de_casa, ranking_orden_bayesiano, tamano_ficheros, tamano_sitio
from .procesos import cache_fuera_de_git, ejecucion_sin_parar, peticiones_registradas, pruebas_web_que_faltan, sin_jerga
from .motor import (
    SEVERIDADES, apuntar_rojos, cargar_requisitos, ejecutar, escribir_md, estado_peticiones, historial, main, problemas_de_forma, puerta,
    reglas_sin_requisito, rojos_sin_tarea, severidades,
)
