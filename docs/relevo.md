# Relevo (21-dic-2026, noche)

**Qué sigue:** `docs/tareas.md` → «Ahora» (bloques 1 a 6 de `data/tareas.yaml`). Es el único orden que vale; `data/plan_cierre.yaml` es del 5-dic.

**Dónde estamos**
- **Carga completa en marcha** (GitHub, `ref=main`): fase `recoger`, 1 de 14. Corta a los 320 min y se relanza sola con el código de `main`. No lanzar otra.
- **N9.487** (ficheros por debajo de 100 MB): probado; tiene que estar en `main` antes de ese relanzado. Después, mirar en `datos` que `novedades.db` baja de 45 MB.
- **N9.484** (13 fallos de la web): publicado y comprobado en la web. **N9.488** (Géneros, un género en todas las fechas y Mi música sin bajar 1,5 MB): hecho en la rama, falta Pruebas y la web publicada.
- **Sin servidor por ahora:** el usuario no quiere crear una cuenta sin garantía de coste. No volver a pedirla (N9.485 en pausa; medidas en `docs/arquitectura.md`, N9.492).

**Qué se revisó de las tareas (21-dic)**
- Leídos los 636 títulos abiertos, este documento, `progreso.md`, el plan de cierre, la validación y el informe `docs/pipeline/carga-2026-12-21/07-tareas-docs.md`. No releídos enteros: `arquitectura.md` y `web.md`.
- Las repetidas llevan `cubierta_por`; no se ha borrado ninguna (hace falta el visto bueno del usuario).
- «Hecho en código» no es hecho: el bloque 7 se cierra con el registro de la carga terminada o vuelve a pendiente (N9.129).

**No hacer:** lanzar cargas largas sin avisar; crear documentos nuevos; dar una tarea por hecha sin Pruebas en verde y comprobación en la web publicada.
