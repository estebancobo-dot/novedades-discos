# Análisis de UX y diseño, pantalla por pantalla (N9.1)

Estado: **1 de 9 pantallas** (ficha de disco, 7-dic-2026). Pendientes: Novedades, Lo mejor, Próximos, Mi música, artista, Géneros, filtros, buscador.
Método por pantalla: qué hacen las referencias (capturas en `docs/estado-del-arte/` y `docs/capturas/`) · qué piden las guías de usabilidad · qué tenemos (captura propia en `docs/capturas/ux/`) · fallos · tarea.
Guías usadas (de conocimiento general, **sin buscar de nuevo en internet en esta pasada; queda pendiente contrastarlas con fuentes citadas**): las 10 heurísticas de Nielsen (visibilidad del estado, control del usuario, reconocer antes que recordar, diseño minimalista), «la acción principal a la vista» y «lo importante antes del primer scroll» en móvil, objetivos táctiles ≥ 44 px (WCAG 2.5.8/Apple/Material), una jerarquía de un solo foco por pantalla.

## 1. Ficha de disco (móvil 412×923 y escritorio 1280×900)

Capturas: `docs/capturas/ux/ficha-movil.png`, `ficha-movil-2.png`, `ficha-escritorio.png`, `ficha-escritorio-2.png`.
Medidas: la ficha mide **4.485 px en móvil (casi 5 pantallas)** y 3.490 en escritorio. Orden de bloques en móvil (posición desde arriba): reseñas @997 · listas de fin de año @2302 · canciones @2894 · **Escuchar @3286 (73 %)** · Comprar @3557 · etiquetas @3631 · parecidos @3733 · fuentes @4112.

**Qué hacen las referencias** (README del estudio y capturas): Metacritic pone arriba portada pequeña, título y artista, el cuadro de nota con su veredicto y la barra positivas/mixtas/negativas, y debajo las reseñas en tarjetas con pestañas. AllMusic y RYM ponen en la cabecera portada, nota y datos clave a la vez y dejan reseñas, listas de temas y enlaces en pestañas o secciones plegadas. En todas, **ver el disco = nota + título + dónde escucharlo, sin bajar**.

**Qué tenemos y falla**
1. **La portada ocupa el 50 % de la primera pantalla** (467 de 923 px): título, nota y botones quedan debajo del pliegue. El usuario ve una foto grande y ningún dato.
2. **La acción principal está enterrada.** «Escuchar» está al 73 % de la página, tras 37 reseñas y las listas. Arriba hay cuatro botones del mismo peso (Escuchar luego, Escuchado, Favorito, Compartir) y ninguno es «escuchar ahora». Incumple «la acción principal a la vista».
3. **Demasiado largo y sin pliegues.** Las reseñas (37) van todas desplegadas en tarjetas grandes antes de canciones y enlaces: se pierde la estructura (heurística de diseño minimalista). Las referencias plegan o paginan.
4. **Cabecera de navegación poco clara:** el «‹ ›» de disco anterior/siguiente aparece recortado en el borde y el botón de volver lleva un aro negro grueso que parece un error de foco; los dos son el único control de navegación y no se entienden de un vistazo.
5. **Datos que parecen mal:** en la captura, *The Independent, Dork, Rolling Stone UK y NME* salen todos con **10,0** y la nota media es 8,1 con 83 % positivas y 17 % mixtas. Hay que comprobar si es un fallo de conversión de las notas (p. ej. de 5 estrellas a 10) antes de mostrar nada más. **Posible fallo de datos, no solo de diseño.**
6. **Línea de datos demasiado densa** (ÁLBUM · fecha · sello · oyentes en mayúsculas pequeñas) y subrayados de enlace en casi todo: cuesta distinguir qué es pulsable.
7. **Bien resuelto:** cuadro de nota con veredicto y barra (como Metacritic), pestañas Todas/Positivas/Mixtas, estados en un toque, subgéneros como etiquetas.

**Tareas que salen:** N9.2 (cabecera compacta: portada ≤ 30 % de la pantalla, nota y título visibles sin bajar), N9.3 («Escuchar» como botón principal arriba y «Comprar» agrupado; guardar/escuchado/favorito pasan a iconos), N9.4 (reseñas: 5 a la vista y «ver las N»; listas y canciones plegadas), N9.5 (navegación anterior/siguiente: botones completos y sin aro), N9.6 (comprobar y arreglar las notas 10,0 de las reseñas).

## Pendiente (en este orden)
Novedades · Lo mejor · Próximos · Mi música · artista · Géneros · filtros · buscador. Cada una con las mismas seis preguntas y su tarea.
