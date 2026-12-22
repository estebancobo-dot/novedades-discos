# Documentos: qué es cada uno y cuándo se lee

| Documento | Para qué | Cuándo |
|---|---|---|
| `python -m scraper.tareas --siguiente` | La tarea siguiente, qué leer y cómo se comprueba | **al empezar, siempre** |
| `docs/progreso.md` | Dónde estamos, decisiones del usuario, webs bloqueadas, trampas de los datos | al empezar o si se corta el contexto |
| `docs/tareas.md` | Todo lo que falta, en orden (se escribe solo desde `data/tareas.yaml`) | para ver el conjunto |
| `docs/web.md` | La web, sus pantallas, artistas, fotos en el navegador y sus pruebas | antes de tocar `site/`, `scraper/web/` o `tests/e2e/` |
| `docs/arquitectura.md` | Cargas, datos, portadas, publicación y validación | antes de tocar el resto de `scraper/` o `.github/` |
| `docs/fuentes-y-generos.md` | Recogida, reseñas y géneros | antes de tocar fuentes, reseñas o clasificación |
| `docs/requisitos.md` | Cómo se usan los requisitos y preguntas ya contestadas | antes de añadir uno o de volver a preguntar algo |

Los escribe la máquina: `docs/tareas.md`, `docs/verificacion.md`, `docs/mejoras-backlog.md` y, en la rama `datos`, `docs/estado.md`, `docs/validacion.md`, `docs/informe.md` y `docs/auditoria-mensajes.md`.
`docs/referencias/` son las capturas que mandó el usuario; `docs/estado-del-arte/`, las que saca `estudio/capturar.mjs`.

## Reglas
1. Cada tema se explica **una vez**. Si algo cambia, se corrige en su sitio; no se añade otra sección con fecha.
2. Un análisis termina en tareas y en dos líneas de «se probó y no sirvió». El análisis no se guarda.
3. Cada mensaje del usuario va a `data/peticiones.yaml`; cada necesidad, a `data/tareas.yaml`.
