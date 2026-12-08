# Índice de documentos (qué vale para qué)

Regla: **se lee al empezar cada sesión solo lo de la columna «Cada sesión»**. El resto se abre cuando la tarea lo pide.

| Documento | Tipo | Cada sesión | Para qué |
|---|---|---|---|
| `python -m scraper.tareas --siguiente` | orden | **sí (primero)** | Dice la tarea siguiente y sus pasos de bajo nivel (de `data/tareas.yaml`) |
| `relevo.md` | a mano | **sí** | Una página: qué pasó y qué sigue |
| `tareas.md` | generado | consulta | Orden, dependencias, bloqueos y pasos de todo lo abierto |
| `estado.md`, `validacion.md`, `informe.md`, `auditoria-mensajes.md` | generado (rama `datos`) | consulta | Qué hay hecho y medido; se escriben solos |
| `progreso.md` | a mano | solo el final | Diario largo (histórico) |
| `plan.md`, `cierre.md` | a mano | no | Plan por bloques y criterios de cierre |
| `requisitos.md`, `requisitos-web.md` | a mano | no | Qué debe cumplir los datos y la web (lo comprueba `data/requisitos.yaml`) |
| `mejoras-backlog.md` (generado), `mejoras-por-fase.md`, `auditoria-carga.md`, `alternativas-por-fase.md`, `casos-de-uso.md` | a mano | al tocar la carga | Fases, medidas, alternativas gratuitas y casos de uso |
| `arquitectura.md` | a mano | al tocar ramas/workflows | Dos carriles, workflows |
| `taxonomia.md`, `taxonomia-propuesta.md`, `fuentes.md` | mixto | al tocar géneros/fuentes | Géneros cerrados y fuentes |
| `ux.md`, `ux-heuristicas.md`, `ux-navegacion.md` | a mano | solo N9 | Análisis de diseño (se rehace en N9) |
| `estado-del-arte.md`, `estado-del-arte/`, `referencias/`, `capturas/` | referencia | no | Estudios y capturas |

## Cómo no se pierde nada
1. Cada mensaje del usuario → `data/peticiones.yaml` (comprueba P9).
2. Cada necesidad → tarea en `data/tareas.yaml` con `orden`, `depende`, `bloqueo`, `pasos`, `valida` (comprueba `tests/test_tareas.py`).
3. Al acabar un paso → `docs/relevo.md` + commit + push. Los avisos del bot en la PR despiertan la sesión.
