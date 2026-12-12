# Índice de documentos

Hay **7 documentos escritos a mano** y unos pocos que escribe la máquina. Antes de crear otro, añade una sección a uno de estos.

| Documento | Para qué | Cuándo se lee |
|---|---|---|
| `python -m scraper.tareas --siguiente` | La tarea siguiente y sus pasos (de `data/tareas.yaml`) | **al empezar, siempre** |
| `relevo.md` | Una página: dónde estamos y qué sigue | **al empezar, siempre** |
| `progreso.md` | Diario (solo se añade al final) + plan y criterios de cierre históricos | solo el final |
| `requisitos.md` | Qué debe cumplir los datos (1–40) y la web (A–K, P) — lo comprueba `data/requisitos.yaml` | al tocar un requisito |
| `arquitectura.md` | Dos carriles, workflows, fases de la carga, casos de uso, auditoría de la carga, alternativas y mejoras por fase, análisis de los procesos de datos (N9.81) | al tocar datos o workflows |
| `web.md` | Todo el análisis de la web: UX, ficha, listado, artista, capturas, guías, decisiones, rendimiento | al tocar la web |
| `fuentes-y-generos.md` | Fuentes de datos y taxonomía cerrada de géneros | al tocar fuentes o géneros |

**Generados por la máquina (no se editan):** `tareas.md`, `mejoras-backlog.md`, `verificacion.md`, `taxonomia-propuesta.md` (en `main`); `estado.md`, `validacion.md`, `informe.md`, `auditoria-mensajes.md` (rama `datos`). Capturas y estudios de otras webs: `docs/capturas/`, `docs/referencias/`, `docs/estado-del-arte/`.

## Cómo no se pierde nada
1. Cada mensaje del usuario → `data/peticiones.yaml`.
2. Cada necesidad → tarea en `data/tareas.yaml` (con `orden`, `depende`, `pasos`, `valida`).
3. Al acabar un paso → `docs/relevo.md` + commit + push.
