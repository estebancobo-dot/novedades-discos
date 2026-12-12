# Decisiones: qué se mantiene y qué se propone (N9.17, 12-dic-2026)

**Esto es para que lo revises tú. No se implementa nada nuevo hasta que lo veas.**
Se apoya en tres documentos: `docs/analisis-ux-capturas.md` (105 capturas tuyas + 15 webs online, una a una, con estilos medidos), `docs/analisis-ux-nuestra-web.md` (12 partes de nuestra web medidas) y `docs/analisis-ux-guias.md` (11 guías leídas, con lo que **no** se pudo leer).

## A. Los diez cambios ya hechos (N9.2–N9.11): confirmar o rehacer

Estado técnico: las Pruebas completas de GitHub están **en verde** en fb8e8a8, d364a7f y a48d80b. Esto es otra cosa: si el cambio tiene respaldo en lo estudiado.

| Cambio | Respaldo encontrado | Confianza | Decisión |
|---|---|---|---|
| **N9.2** Títulos de tarjeta a 2 líneas | Pitchfork no corta títulos (hasta 5 líneas) y genera huecos desiguales; NMT los corta a 1 línea con «…». Nuestro límite de 2 líneas con altura reservada evita los huecos | media | **Mantener** |
| **N9.3** Pestañas con difuminado y activa visible | Baymard: en móvil, recortar o difuminar el último elemento para indicar que hay más (guía parcial); NMT deja el último chip cortado como pista | media | **Mantener** |
| **N9.4** Búsqueda: vacío con salida y sin fechas rápidas | NN/g (completa): un vacío debe explicar el estado y dar camino directo a la tarea | alta | **Mantener** |
| **N9.5** Mi música vacío con botón «Ver novedades» | NN/g (completa): vacío como camino directo | alta | **Mantener** |
| **N9.6** Ficha: sin reseñas compacta, aire, control sin doble borde | Metacritic explica el vacío («tbd, tras 4 notas»); el resto es observación nuestra, sin guía que lo respalde | baja | **Mantener** (cambio pequeño y reversible); no se cuenta como «validado por estudio» |
| **N9.7** Zona de toque ≥ 44 px sin cambiar el aspecto | WCAG 2.5.8 (completa) pide 24 px y cumple por excepciones: **medido hoy con un cálculo aproximado propio (`tests/e2e/tamano_objetivo_ficha.cjs`), dentro de la ficha 0 controles fallan el criterio de espaciado** y los menores de 24 px son enlaces en línea o están separados. 44 px es nivel AAA (2.5.5); el 44 de Apple no se pudo confirmar (solo lo cita Baymard) | media | **Mantener**; no es obligatorio, es mejora |
| **N9.8** Filtros: una sola sección «Fechas» | Solo observación nuestra | baja | **Mantener** |
| **N9.9** Calendario: número del día en pastilla opaca | WCAG 1.4.3 (completa): 4,5:1; medido ≥ 14:1 en claro y oscuro. ListenBrainz es el contraejemplo (etiquetas solapadas ilegibles) | alta | **Mantener** |
| **N9.10** Géneros: saltos entre familias; barra inferior sin destino activo | Solo observación nuestra (y RYM tiene un índice de géneros) | baja | **Mantener** |
| **N9.11** Artista: casilla fusionada «Último disco y mejor valorado» | NMT muestra contador de lanzamientos y evita duplicados; resto, observación nuestra. La prueba de GitHub falló una vez por esto y se corrigió | media | **Mantener** |

Resultado: **ninguno se rehace**. Tres tienen respaldo alto o medio-alto, tres medio, cuatro solo observación propia (se dice claro).

## B. Lo nuevo que salió de la medición (propuesta, sin implementar)

| Id | Qué | Evidencia | Validación propuesta |
|---|---|---|---|
| N9.18 | **Tabla en móvil**: la columna del sello queda de 1 carácter y el texto se parte letra a letra; cabecera cortada | Captura `02-vista-tabla-movil` (medido, 412 px) | X: a 412 px ninguna celda de la tabla tiene menos de 4 caracteres de ancho útil ni se parte por letras; sin desborde de la página |
| N9.19 | **Ficha, «Parecidos»**: la fecha se parte en 2 líneas en unas filas y en otras no | Captura `03-ficha-abajo-movil` | X: la fecha de cada fila de «Parecidos» ocupa una línea |
| N9.20 | **Discografía del artista con filtro por tipo** (álbum/EP/directo…) y contador | NMT ficha de artista (captura y móvil); tenemos el tipo en los datos del artista (`primary-type` de MusicBrainz) | X: en la página de artista hay filtro por tipo y el contador cambia; a comprobar antes que los datos de tipo llegan a la web |
| N9.21 | **Desglose de reseñas** positivas/mixtas/negativas con barra y etiqueta («Generally Favorable») | Metacritic ficha móvil | **Antes hay que comprobar** si guardamos la nota de cada reseña; si no, no se hace |
| N9.22 | **Teclado**: Escape cierra ficha y leyenda, el foco vuelve a quien abrió, las pestañas responden a flechas | APG diálogo modal y pestañas (completas) | Prueba en `web.mjs`: tras abrir y cerrar con Escape, `document.activeElement` es el botón de origen; flechas cambian de pestaña. Hoy solo hay 1 uso de ArrowLeft y no se comprueba el foco |

No propuestos (a propósito): copiar banners, vídeos, publicidad o el diseño de ninguna web; reorganizar la ficha (NMT pone las acciones bajo la carátula; tú no lo has pedido y la evidencia es de una sola web).

## C. Lo que sigue sin saberse

- Apple HIG y Material 3: no se pudieron leer; 44 pt y 48 dp **sin confirmar** en la fuente.
- Baymard sobre autocompletado: de pago, sin consejos leídos.
- Metacritic y Musicboard bloquean con pantalla de seguridad (no se evita); AnyDecentMusic y ListenBrainz sin medir en vivo.
- `metacritic/01-movil.jpg` sin abrir.
- Contraste y foco de teclado de nuestras pantallas: sin medir salvo el calendario.
- Mi música con discos solo se probó con datos de prueba (6 guardados).

## D. Qué necesito de ti

Una de estas respuestas:
1. **«Adelante con N9.18 y N9.19»** (defectos medidos, bajo riesgo).
2. Añadir también N9.20 y/o N9.22.
3. Cambiar la lista (quitar o pedir otra cosa).
