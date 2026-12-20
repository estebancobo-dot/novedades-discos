# Relevo (20-dic-2026)

**Dónde estamos.** Tras el rediseño del 13-dic, el 19–20-dic se ejecutaron en paralelo los bloques de N9.103 y la revisión pantalla a pantalla de la web. Lo que sigue es el
estado real; el detalle técnico está en `docs/arquitectura.md` («0 bis. Estado del código a 20-dic-2026») y `docs/web.md` («N9.114-N9.124»).

**En la rama de trabajo (`claude/discografia-country-rock-web-a98s2b`), pasando por `publicar-rama.yml`; `main` llega hasta el PR n.º 158**
- Datos/recogida: `recoger.main()` en 7 fases con contrato de claves versionado (`data/contratos.yaml`), aportación por fuente, referencia de Wikipedia a su módulo,
  búsqueda inversa dirigida a famosos (`--famosos N --seco`), artistas con ficha única, `artistas_discos`, métricas, estado de popularidad y Wikidata con medida de acuerdo.
- Web: `scraper/web/` (paquete) y `site/js/01..08` (en `main` desde `aa38185fb`); N9.116, 117, 121, 122, 123 hechos; N9.114, 115 y 120 parciales.
- Decisiones medidas: TheAudioDB = «solo género» (37 % encontrados, 96,5 % acuerdo de país, 0 biografías, +4 % país nuevo); lectores: Pitchfork y Consequence escritos, Clash descartado (403);
  Mojo por comprobar; AllMusic descartado (`docs/fuentes-y-generos.md`).

**Ramas antes sin unir**: la migración del almacén y la huella/pausa del pipeline se unieron a la rama de trabajo el 20-dic (commit `6e947bc8c`); las ramas `worktree-agent-*` ya no son
pendientes de unir.

**Estado de hoy 20-dic (según los avisos de la sesión coordinadora; la comprobación definitiva es GitHub)**
- Pruebas en verde en `24ab81f2` (`campos.yaml` con los 12 campos que faltaban; dos de ellos por comprobar donde no consta licencia).
- La carga incremental de `recoger` está en marcha y corta por tiempo: acaba «parcial» y la reanudación automática (hasta 4) sigue sola (`docs/progreso.md`, «Lo largo»). No se mira con esperas.
- Publicado en `main` hoy: PR n.º 154–158 (entre otros, `site/js/` en trozos, service worker con stale-while-revalidate v17 para `data/*.json` (N9.74, aún `en_curso`), presupuesto de bytes de la web, `.ics` con
  REFRESH-INTERVAL y por artista). En la rama de trabajo, aún sin PR: métricas de clasificación y muestra ciega (N9.105), `campos.yaml` y regla de tope de gasto (N9.106), esta corrección de docs y la alarma de caché de Actions.
- Lectores de Pitchfork y Consequence escritos (sin red, con fixtures); Clash descartado por 403 de Cloudflare.
- AOTY, AllMusic y RYM: lo que consta es el desafío anti-bots de Cloudflare (403); de `robots.txt` no consta nada (prueba `tests/test_docs_robots.py`).
- El vigilante diario avisa también si la caché de Actions pasa del 70 % de 10 GB (N9.106-A11; `cache_actions_*` en `data/config.yaml`).

**Pendiente de la web** (`data/tareas.yaml`): N9.118 («Hoy» desactualizado y aviso de datos antiguos + carga incremental), N9.119 (tamaños de miniatura con `srcset`), N9.120
(espejar portadas externas), N9.124 («Todas» ~5,7 s por la red de los datos) y el resto de N9.114/115. Ninguna tarea pasa a `hecha` sin Pruebas en verde y comprobación en la web
publicada (`python -m scraper.verificacion`; para esta revisión, volver a pasar `node tests/e2e/revision_pantallas.cjs`).

**Pendiente de datos**: comprobar con datos reales los lectores de Pitchfork y Consequence (N9.103-3.9); términos de la clave 123 de TheAudioDB (N9.81-B-E4); terminar la carga incremental en marcha.

**No hacer**: lanzar cargas largas sin avisar; crear documentos nuevos (regla 12); dar una tarea por hecha sin Pruebas en verde y comprobación en la web publicada; dar por unida una rama sin que Pruebas esté en verde.

**Siguiente**: `python -m scraper.tareas --siguiente`; sesión nueva si el contexto pasa de la mitad (todo está en `docs/progreso.md` y `docs/estado.md`).
