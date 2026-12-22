# Relevo (21-dic-2026, noche)

**Qué sigue:** `docs/tareas.md` → «Ahora» (bloques 1 a 6 de `data/tareas.yaml`). Es el único orden que vale; `data/plan_cierre.yaml` es del 5-dic.

**Dónde estamos**
- **Carga completa** (GitHub): hechas todas las fases hasta `clasificar_2`; el 22-dic a las 02:58 UTC se reanudó sola en `artistas`. No lanzar otra.
- **N9.487** (ficheros grandes): en `main`; `novedades.db` bajará de 85,6 MB a unos 34 la próxima vez que corra `recoger`. Mirarlo entonces.
- **N9.484** (13 fallos de la web): publicado y comprobado en la web.
- **N9.494 y N9.488** (parpadeo al bajar; Géneros ligero): en la rama, Pruebas 50935474123 en verde, **sin publicar**. La puerta (50936625395) cerró por R51 (ReGen, N9.496), que ya está en verde en `datos`. Se ha pedido permiso al usuario para repetirla: **no repetirla ni publicar por otro camino sin su respuesta**. Después, `node tests/e2e/publicada.cjs`.
- **Sin servidor por ahora:** el usuario no quiere crear una cuenta sin garantía de coste. No volver a pedirla (N9.485 en pausa; medidas en `docs/arquitectura.md`, N9.492).

**Qué se revisó de las tareas (21-dic)**
- Leídos los 636 títulos abiertos, este documento, `progreso.md`, el plan de cierre, la validación y el informe `docs/pipeline/carga-2026-12-21/07-tareas-docs.md`. No releídos enteros: `arquitectura.md` y `web.md`.
- Las repetidas llevan `cubierta_por`; no se ha borrado ninguna (hace falta el visto bueno del usuario).
- «Hecho en código» no es hecho: el bloque 7 se cierra con el registro de la carga terminada o vuelve a pendiente (N9.129).

**No hacer:** lanzar cargas largas sin avisar; crear documentos nuevos; dar una tarea por hecha sin Pruebas en verde y comprobación en la web publicada.
