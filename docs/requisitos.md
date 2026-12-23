# Requisitos: cómo se usan y preguntas ya contestadas

Los requisitos están en `data/requisitos.yaml`, cada uno con la comprobación que lo vigila. El resultado de la última carga está en `docs/validacion.md` de la rama `datos`.
Lo que pidió el usuario, mensaje a mensaje, en `data/peticiones.yaml`. La tabla antigua está en el historial (`git show 1c9cdc9c5:docs/requisitos.md`).

- Un requisito nombra comprobaciones: funciones de `scraper/validar.py` o `web:NOMBRE` de `tests/e2e/web.mjs`. Vale la peor.
- `bloquea` frena una publicación si algo que cumplía deja de cumplir; `vigila` avisa; `info` solo se cuenta.
- Un requisito nuevo entra con su comprobación. Si no se puede comprobar, es una forma de trabajar y va en `CLAUDE.md`.
- Cómo decide cada estado y sus trampas: `docs/arquitectura.md`, «Validación, requisitos y peticiones».

## Casos de uso y caminos (mensaje 524)

Para qué usa la web una persona. La definición está en `data/modelo.yaml`; cada caso tiene una prueba que hace el camino entero en móvil, ordenador e iPhone
(`casos.spec.cjs` y `recorridos.spec.cjs`), y `tests/test_modelo.py` falla si a uno le falta la prueba o el requisito. Un cambio de pantalla se decide mirando a qué caso ayuda.

| | Quiero… | Camino | Toques, como mucho | Requisitos |
|---|---|---|---:|---|
| C1 | Ver qué ha salido esta semana | Novedades → disco | 1 | A7 |
| C2 | Encontrar un disco o un artista que ya conozco | lupa → escribir → sugerencia | 2 | X312 |
| C3 | Descubrir música de un género | Explorar → género → disco | 3 | X41 |
| C4 | Ver lo que publica un sello | Explorar → Sellos → sello → disco | 4 | X313 · falta seguir a un sello (N9.617) |
| C5 | Acotar una lista por género, fecha, nota, país, sello o revista | Filtros → una línea → valor → Ver discos | 4 | U3, X5 |
| C6 | Decidir si un disco me interesa y escucharlo | disco → Escuchar | 2 | X29 |
| C7 | Guardar discos y llevar la cuenta de lo escuchado | disco → Guardar → Mi música | 4 | R32 |
| C8 | Seguir a un artista y ver lo nuevo suyo | disco → artista → Seguir → Mi música | 4 | R32 |
| C9 | Saber qué va a salir y cuándo | Próximos → día → disco | 3 | X3 |
| C10 | Ver lo mejor del año, del mes o de la semana | Lo mejor → disco | 2 | X3, F5 |
| C11 | Volver a donde estaba | atrás, con la flecha de la web o la del móvil | 1 | X6 |
| C12 | Enseñar un disco a otra persona | disco → Compartir | 2 | R32 |
| C13 | Cambiar idioma o tema | Mi música → Ajustes | 1 | X310, L5 |

## Preguntas ya contestadas

| Pregunta | Respuesta |
|---|---|
| Spotify | Su API útil pide una cuenta de pago: no se usa |
| ¿Tidal tiene API gratis? | No se ha podido confirmar si el acceso de desarrollador es gratuito; lo encontrado es de terceros y usa su API privada, contra sus condiciones. No aportaría novedades que no den MusicBrainz y Deezer: no se usa |
| Fuentes de agenda-conciertos: Wikipedia, Wikidata, Discogs, MusicBrainz, Last.fm, ReccoBeats, Wikimedia Commons | Se usan Wikipedia, Wikidata, Discogs y MusicBrainz. Last.fm está apagado; ReccoBeats se quedó en 2024; Wikimedia Commons tiene fotos de artistas, no portadas |
| ¿Por qué no hay servidor con base de datos? | Exige abrir una cuenta y el usuario no quiere (21-dic). No volver a pedirla |
