# Relevo (13-dic-2026)

**Dónde estamos.** El usuario pidió (mensajes 278–291) rehacer desde cero el análisis de los procesos de datos y de la web. Nada de código de datos se toca hasta que apruebe el diseño.

**Tres frentes** (orden del usuario, mensaje 287):
1. Pendientes de listado, ficha de álbum, rendimiento, navegación y usabilidad → tareas N9.* de `data/tareas.yaml`; cierre real en N9.83 (columna «visto en vivo»).
2. Detalle de artista, comparado con los tres estados del arte → N9.82 (sin análisis hecho todavía).
3. Recogida y actualización de datos → N9.81, análisis en `arquitectura.md` (secciones «Procesos de datos», §6–§8 de lo medido el 13-dic).

**Hechos clave comprobados**
- La carga completa #96 se paró a los 320 min dentro de `recoger` y **no guardó nada** (los datos solo se suben al acabar cada fase). La #97 se canceló a propósito. No hay ninguna carga en marcha.
- Los 21.839 candidatos son reales (ventana 2025–2027, 72 fuentes); lo que tarda es MusicBrainz: 32 % de «no encontrado» que caducan a la vez cada 10 días.
- Código de `main` con N9.80 (puesto del año en el detalle) publicado; los datos publicados aún no lo traen.

**No hacer**: lanzar cargas largas sin avisar; crear documentos nuevos (regla 12); dar una tarea por hecha sin Pruebas en verde y comprobación en la web publicada.

**Siguiente**: `python -m scraper.tareas --siguiente`. Seis agentes dejaron (13-dic) el análisis de datos (arquitectura.md §N9.81-A..D) y del artista (web.md); sus tareas están agrupadas en N9.84–N9.90. Nada de código de datos se toca sin aprobación del usuario (N9.90 recoge las decisiones).

**N9.94 (fluidez de la web)**: F1–F8 hechas en código (`docs/web.md` §N9.91 (e)); medida `tests/e2e/fluidez.cjs`, presupuesto `fluidez_*`, requisitos X131–X137 (fase W20). Falta: Pruebas en verde, medir la web publicada con `node tests/e2e/fluidez.cjs site --url <web> --real` y `python -m scraper.verificacion`; solo entonces pasa a `hecha`.
