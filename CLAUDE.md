# Novedades discográficas — instrucciones para cualquier sesión

Léelo entero antes de hacer nada. El trabajo debe poder **reanudarse sin perder nada** si una sesión se
corta (límite de tokens, de sesión o semanal).

## Dónde está todo

| Qué | Dónde |
|---|---|
| **Dónde estamos, decisiones del usuario y trampas (una página)** | `docs/progreso.md` ← **empieza aquí** |
| **Siguiente tarea, qué leer antes y cómo se comprueba** | `python -m scraper.tareas --siguiente` (la lista entera, en orden: `docs/tareas.md`, que sale de `data/tareas.yaml`) |
| Tareas ya hechas, unidas o descartadas, con su motivo (mirar antes de proponer algo) | `data/tareas_cerradas.yaml` |
| Estado para el usuario: % hecho, en marcha, qué falta y qué está en rojo (se escribe solo) | `docs/estado.md` (sale de `data/tareas.yaml` y de la validación) |
| Documentos y cuándo leer cada uno | `docs/README.md` (6 escritos a mano; no crear más) |
| Cómo se usan los requisitos y preguntas ya contestadas | `docs/requisitos.md` |
| Requisitos en formato que lee la validación automática | `data/requisitos.yaml` |
| Validación automática (resultado de la última ejecución) | `docs/validacion.md`, `data/validacion.json` |
| Estudio del estado del arte (repetible) | `docs/estado-del-arte/README.md`, `estudio/` |
| Cargas, datos, publicación y validación · la web · fuentes, reseñas y géneros | `docs/arquitectura.md` · `docs/web.md` · `docs/fuentes-y-generos.md` |

> **Dos carriles (7-dic-2026, `docs/arquitectura.md`, «Visión general»):** el código vive en `main` y los datos que escribe la máquina en la rama `datos`.
> Los ficheros de `docs/estado.md`, `docs/validacion.md`, `docs/informe.md` y `docs/auditoria-mensajes.md`, `data/*.json` **no están
> en `main`**: están en `datos`. Para tenerlos en local: `git fetch origin datos && python -m scraper.ramas superponer && python -m scraper.web` (la web, `site/data`, `site/d`… no se guarda: se rehace en un minuto). Nunca subir datos a
> `main` ni a la rama de trabajo (lo comprueba `tests/test_separacion_codigo_datos.py`); las cargas largas suben solo a `datos`.

## Cómo se trabaja

1. Lee `docs/progreso.md` y sigue con `python -m scraper.tareas --siguiente`.
2. **Después de cada paso**: prueba rápida de lo cambiado (las completas corren en GitHub, regla 10), actualiza `docs/progreso.md` y sube (`git commit` + `git push`).
   Nada importante puede quedar solo en el chat.
   Para subir usa `scripts/subir.sh "mensaje"`: ejecuta pytest (y la web si tocaste `site/`), y solo entonces hace commit, fusiona y sube.
3. Lo que se valide debe quedar **automático** (una comprobación en `scraper/validar.py`, una prueba o una
   regla), nunca "lo revisé a mano en el chat". Si hace falta una revisión humana, se guarda su resultado
   como dato de referencia (p. ej. `data/revision_clasificacion.csv`) y se comprueba solo cada semana.
4. Cambios de la web: **los valora Claude contra los requisitos, no el usuario** (29-nov-2026). Cada fase W tiene su lista
   de requisitos en `data/requisitos.yaml` (`fases:`); se publica en `main` solo si `python -m scraper.validar --fase W2`
   dice que cumplen todos. Las capturas (`docs/capturas/`) se envían al usuario como información, no para pedir permiso.
5. Explica las cosas al usuario en español sencillo, sin jerga técnica.
6. **Cada mensaje del usuario se apunta en `data/peticiones.yaml`** (4-dic-2026), en el mismo paso en que se
   atiende: qué pide, con qué requisitos de `data/requisitos.yaml` se cumple (o `rechazada` y por qué), y si no
   pide nada, en `mensajes_sin_peticion`. La comprobación `peticiones_registradas` (P9) falla si falta algún
   mensaje, y `docs/validacion.md` («Tus peticiones») enseña el estado de cada una. Nada de lo que pida el usuario
   puede quedar solo en el chat. Si el mensaje pide trabajo nuevo, también se añade como tarea en `data/tareas.yaml` (cada una con `valida`; lo comprueba `tests/test_tareas.py`).
7. **Contestar primero** (5-dic-2026): cada mensaje del usuario se contesta en cuanto llega, aunque sea en dos líneas y
   aunque haya trabajo en marcha; después se sigue. Nunca se queda un mensaje horas sin respuesta.
8. **Lo largo, en GitHub y no en la sesión** (5-dic-2026, P10): recogidas completas, reclasificaciones y relecturas se
   lanzan con la Action (`gh api repos/estebancobo-dot/novedades-discos/actions/workflows/semanal.yml/dispatches -f
   ref=main -f 'inputs[modo]=incremental'`; con `recalcular`, reglas nuevas sobre lo ya leído, sin ir a las revistas; `completa` pide `motivo`); guarda los datos en `datos` y no publica. La sesión solo mira el resultado.
   Así no se gastan los tokens del plan esperando.
   **Siempre `ref=main`** (21-dic-2026, N9.303): la caché de Actions (páginas y lecturas) no se ve entre ramas (una rama lee la suya y la de
   la rama por defecto, no al revés), y el autorrelanzado y el cron corren en `main`; una carga lanzada desde otra rama empezaba «en frío» y las
   siguientes no encontraban lo guardado. La carga ya trae el código de `origin/main` (`ramas sincronizar`) y sus workflows, así que no necesita
   la rama. Para probar un cambio de workflow antes de fusionar, usar `modo=humo` con `ref=<rama>` (no guarda caché ni toca `datos`).
   La rama se fusiona sola a `main` (`publicar-rama.yml`) si pruebas y `validar --puerta` cumplen; la sesión no tiene que hacerlo.
9. **Ahorrar cuota** (5-dic-2026: 18 % de la cuota semanal en una noche). Lo que más gasta es el contexto largo: cada
   paso vuelve a enviar toda la conversación. Por eso: sesión nueva en cuanto el contexto pase de la mitad (todo está en
   `docs/progreso.md` y `docs/estado.md`); pasos grandes y pocos; nada de esperar ni de vigilar procesos desde la sesión;
   no guardar en git cada pocos minutos las cachés que escribe un proceso en marcha (se guardan al terminar).
   Si se agota el límite de 5 horas, la sesión no sigue sola: decirlo al usuario antes de que pase.

10. **Las pruebas completas se ejecutan en GitHub, no en la sesión** (7-dic-2026, mensaje 172): `Pruebas` (python y navegador, en paralelo, unos 5 min) corre al subir la rama y la puerta de `publicar-rama.yml` protege `main`. En la sesión solo: `node --check`, una prueba rápida del cambio concreto (un bloque, no `web.mjs` entero) y `python -m scraper.tareas`/`validar` si hace falta. Nunca repetir la prueba completa en local ni esperarla; se sube y se mira el resultado en GitHub.

11. **Apuntar no lanza pruebas** (13-dic-2026, mensaje 270): apuntar un mensaje en `data/peticiones.yaml`, una tarea en `data/tareas.yaml` o un texto en `docs/`
    no gasta workflows: `pruebas.yml` ignora los envíos que solo tocan `docs/**`, `*.md` y esos dos ficheros (`paths-ignore`; lo comprueba
    `tests/test_workflow.py`). Por eso: (a) apunta el mensaje y la tarea **antes de empezar** y súbelos con el primer cambio de código real, o
    solos si no hay código (corre `python -m scraper.tareas` y `python -m scraper.auditoria` antes); (b) no hagas un commit por cada apunte ni por cada
    paso pequeño: agrupa el trabajo de un mismo tema en **un solo commit** (el usuario lo pide: «no lo hagas a cachos»); (c) un envío que mezcla código y
    documentos sí lanza pruebas. Para no olvidar nada entre sesiones: lo pendiente está en `data/tareas.yaml` (`python -m scraper.tareas --siguiente`),
    lo pedido en `data/peticiones.yaml` y lo hecho en `docs/progreso.md`; una tarea solo pasa a `hecha` con Pruebas en verde **y** comprobada en la web
    publicada (el paso «Todas las pantallas» y «Medir la web publicada» de `publicar.yml`, que la usan como una persona; su resumen sale en la propia ejecución).

12. **Un documento por tema, no uno por petición** (13-dic-2026, mensaje 291): hay 6 documentos a mano (`docs/README.md`), cortos (lo limita `tests/test_docs.py`). Un análisis nuevo es una
    sección de `web.md`, `arquitectura.md`, `requisitos.md` o `fuentes-y-generos.md`; nunca un fichero nuevo en `docs/`. Antes de analizar algo, leer la sección que ya existe
    y corregirla en lugar de escribir otra (lo comprueba `tests/test_docs.py`).

## Reglas del usuario (obligatorias)

- Si aparece un captcha o un bloqueo: **parar y avisar. No intentar saltárselo** (tampoco desde otras
  máquinas, redes o servicios intermedios).
- Bandcamp ≤ 1 petición / 4 s; MusicBrainz ≤ 1 / s; respetar `robots.txt`.
- No inventar datos ni fuentes. Si algo no funciona, decirlo y seguir con el resto.
- **No gastar dinero**: nada de API de pago. El LLM es solo el del plan Pro (en sesión o con
  `CLAUDE_CODE_OAUTH_TOKEN` en la Action).
- Todo configurable (`data/*.yaml`), sin datos escritos en el código.
- Solo discos en inglés; taxonomía cerrada (`data/taxonomia.yaml`): nunca crear subgéneros, proponerlos.
- Secretos solo como secretos del repositorio; nunca pedirlos en el chat.
- Ramas: trabajar en `claude/discografia-country-rock-web-a98s2b`; `main` es lo publicado.
