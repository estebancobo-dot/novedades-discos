# Requisitos: cómo se usan y preguntas ya contestadas

Los requisitos están en `data/requisitos.yaml` (349), cada uno con la comprobación que lo vigila. El resultado de la última carga está en `docs/validacion.md` de la rama `datos`.
Lo que pidió el usuario, mensaje a mensaje, en `data/peticiones.yaml`. La tabla antigua está en el historial (`git show 1c9cdc9c5:docs/requisitos.md`).

- Un requisito nombra comprobaciones: funciones de `scraper/validar.py` o `web:NOMBRE` de `tests/e2e/web.mjs`. Vale la peor.
- `bloquea` frena una publicación si algo que cumplía deja de cumplir; `vigila` avisa; `info` solo se cuenta.
- Un requisito nuevo entra con su comprobación. Si no se puede comprobar, es una forma de trabajar y va en `CLAUDE.md`.
- Cómo decide cada estado y sus trampas: `docs/arquitectura.md`, «Validación, requisitos y peticiones».

## Preguntas ya contestadas

| Pregunta | Respuesta |
|---|---|
| Spotify | Su API útil pide una cuenta de pago: no se usa |
| ¿Tidal tiene API gratis? | No se ha podido confirmar si el acceso de desarrollador es gratuito; lo encontrado es de terceros y usa su API privada, contra sus condiciones. No aportaría novedades que no den MusicBrainz y Deezer: no se usa |
| Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia Commons | Se usan Wikipedia, Wikidata, Discogs y MusicBrainz. Last.fm está apagado; ReccoBeats se quedó en 2024; Wikimedia Commons tiene fotos de artistas, no portadas |
| ¿Por qué no hay servidor con base de datos? | Exige abrir una cuenta y el usuario no quiere (21-dic). No volver a pedirla |
