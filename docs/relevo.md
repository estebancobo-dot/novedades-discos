# Relevo (20-dic-2026)

**Dónde estamos.** Tras el rediseño del 13-dic, el 19–20-dic se ejecutaron en paralelo los bloques de N9.103 y la revisión pantalla a pantalla de la web. Lo que sigue es el
estado real; el detalle técnico está en `docs/arquitectura.md` («0 bis. Estado del código a 20-dic-2026») y `docs/web.md` («N9.114-N9.124»).

**En la rama de trabajo (`claude/discografia-country-rock-web-a98s2b`), pasando por `publicar-rama.yml`; `main` sigue en el PR n.º 149**
- Datos/recogida: `recoger.main()` en 7 fases con contrato de claves versionado (`data/contratos.yaml`), aportación por fuente, referencia de Wikipedia a su módulo,
  búsqueda inversa dirigida a famosos (`--famosos N --seco`), artistas con ficha única, `artistas_discos`, métricas, estado de popularidad y Wikidata con medida de acuerdo.
- Web: `scraper/web/` (paquete) y `site/js/01..08` (en `main` desde `aa38185fb`); N9.116, 117, 121, 122, 123 hechos; N9.114, 115 y 120 parciales.
- Decisiones medidas: TheAudioDB = «solo género» (37 % encontrados, 96,5 % acuerdo de país, 0 biografías, +4 % país nuevo); lectores a escribir: Pitchfork, Consequence, Clash;
  Mojo por comprobar; AllMusic descartado (`docs/fuentes-y-generos.md`).

**Ramas SIN unir (pendientes de probar en humo; no cuentan como hechas)**: `worktree-agent-a802942c64631a144` (almacén, migraciones 3 y 4) y
`worktree-agent-a82d62c92fe758baa` (`pipeline.py`: huella de entradas por fase, intentos con espera, `ejecutar_fase`).

**Pendiente de la web** (`data/tareas.yaml`): N9.118 («Hoy» desactualizado y aviso de datos antiguos + carga incremental), N9.119 (tamaños de miniatura con `srcset`), N9.120
(espejar portadas externas), N9.124 («Todas» ~5,7 s por la red de los datos) y el resto de N9.114/115. Ninguna tarea pasa a `hecha` sin Pruebas en verde y comprobación en la web
publicada (`python -m scraper.verificacion`; para esta revisión, volver a pasar `node tests/e2e/revision_pantallas.cjs`).

**Pendiente de datos**: lectores de Pitchfork, Consequence y Clash (N9.103-3.9); términos de la clave 123 de TheAudioDB (N9.81-B-E4); carga incremental (no lanzada desde esta sesión).

**No hacer**: lanzar cargas largas sin avisar; crear documentos nuevos (regla 12); dar una tarea por hecha sin Pruebas en verde y comprobación en la web publicada; unir las dos ramas
de arriba sin la prueba de humo.

**Siguiente**: `python -m scraper.tareas --siguiente`; sesión nueva si el contexto pasa de la mitad (todo está en `docs/progreso.md` y `docs/estado.md`).
