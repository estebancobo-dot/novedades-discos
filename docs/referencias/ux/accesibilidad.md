# 05 · Accesibilidad, navegación, contenido y microtextos — estado del arte para «Cara A»

Fecha: 21-dic-2026. Solo lectura (no se tocó código ni git).

**Cómo leer las marcas de evidencia**
- **[L]** = leído hoy en la fuente (WebFetch, con su URL).
- **[M]** = de memoria / conocimiento general, **no comprobado hoy**. Hay que verificarlo antes de darlo por bueno.
- **[C]** = comprobado hoy en nuestro código (`site/…`).
- En `docs/web.md` ya hay un estudio previo de WCAG (G3, G4, G9, G10, N9.7, N9.24, 2.12). Aquí no se repite lo ya medido; se completa y se señalan huecos.

**Fuentes leídas hoy [L]**
| Id | URL | Qué se leyó |
|---|---|---|
| S1 | https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/ | Los 9 criterios nuevos de WCAG 2.2 con nivel; 4.1.1 eliminado |
| S2 | https://www.w3.org/WAI/ARIA/apg/patterns/combobox/examples/combobox-autocomplete-list/ | Teclado y roles del combobox con lista (APG). Nada sobre aviso del número de resultados |
| S3 | https://web.dev/articles/prefers-color-scheme | `prefers-color-scheme`, `color-scheme`, interruptor manual, `theme-color` doble |
| S4 | https://www.nngroup.com/articles/mobile-navigation-patterns/ | Barra de pestañas 4-5 destinos, iconos con texto, menú oculto = menos descubrible |
| S5 | https://schema.org/MusicAlbum | Jerarquía y propiedades de MusicAlbum |
| S6 | https://developers.google.com/search/docs/appearance/structured-data/sd-policies | El marcado debe reflejar lo visible; no marcar lo que el lector no ve. No habla de MusicAlbum |
| S7 | https://design-system.service.gov.uk/patterns/question-pages/ | **No** da guía sobre enlace «saltar», estados vacíos ni mensajes de «sin resultados» (solo muestra un «Skip to main content» en la cabecera). No sirve de evidencia para esos puntos |
| S8 (ya en el repo, W3C) | WCAG 2.2 Understanding 2.5.8, 2.4.11, 1.4.3, 1.4.11 | Leídos en estudios anteriores (`docs/web.md` G3, G4, G9, G10) |

**No leídos hoy** (criterios por memoria [M]): Understanding de 2.4.1, 1.4.10, 1.4.4, 1.4.12, 2.3.3, 4.1.3, 1.3.1, 2.4.3, 2.4.7, 3.1.1/3.1.2, 3.2.3/3.2.4, 2.4.13; guías GOV.UK de enlace «saltar»; Google Search Central sobre sitemaps y Open Graph; reglas de cita (derecho de cita). Ninguna búsqueda tropezó con captcha ni bloqueo.

---

## 1. Estado actual (leído en el código) [C]

| Área | Qué hay hoy |
|---|---|
| Idioma de página | `<html lang="es">`, `data-idiomas="es en"`; selector ES/EN en el pie (`#idioma`), `lang` en las opciones; textos en `site/i18n/{es,en}.json` (427 claves cada uno); fechas y números con `Intl` (`01-base.js` L173-183) |
| Navegación móvil | `<nav class="secciones">` con 4 botones con icono + texto (Novedades, Lo mejor, Próximos, Mi lista), `aria-current="page"`; en pantallas anchas pasa a fila. Barra de artista con «←» (`#volver`, `aria-label="Atrás"`) |
| Pestañas | Familias, Próximos, Listas por año: `role="tablist/tab"`, `aria-selected`, flechas en `08-arranque.js` L147-153 |
| Buscador | `<input type=search role=combobox aria-autocomplete=list aria-controls aria-expanded>` + `aria-activedescendant` + `role=listbox/option` (`06-busqueda-datos.js` L134-158, `08-arranque.js` L38-42). Tab cierra la lista (B3 en `web.md`) |
| Filtros | Panel `role="dialog" aria-modal`, `aria-expanded` en el botón, foco devuelto al cerrar |
| Ficha | `<dialog id="ficha">` nativo; Escape y «atrás» la cierran; `#disco=<id>` compartible; `pushState` por paso |
| URLs | Filtros en la dirección (`?familia=&desde=&hasta=`), `?artista=`, `?lang=en`; `document.title` se actualiza (L117/L200) |
| Avisos a lectores | `#vivo` (`role=status aria-live=polite`), toast `role=status`, estados vacíos `role=status` |
| Foco | Regla global `:where(a,button,select,input,summary):focus-visible {outline:2px solid var(--acento); offset 2px}` (styles L923); la tarjeta lo dibuja en la portada; `dialog#ficha :focus:not(:focus-visible) {outline:none}` |
| Tamaños táctiles | Mínimos 34–48 px en casi todo (`min-height` 34/36/40/44/48); medido en `web.md`: pocos <24 px, casi todos enlaces en línea |
| Contraste | Medido: texto ≥4,5; bordes de campos 3,7–3,8 (arreglado X138); número del día ≥14:1 |
| Movimiento | `prefers-reduced-motion` cubierto en: cabecera, `aria-busy`, View Transitions (L343, 1038, 1039, 1095 «no-preference» para la ficha) y JS (`01-base.js` L74, `02-portadas.js` L197) |
| Tema | Solo sigue al sistema (`prefers-color-scheme`) con `color-scheme` claro/oscuro. Existen reglas `[data-theme=…]` pero **ningún JS las pone** (sin interruptor manual) |
| Compartir/SEO | Páginas estáticas `a/<artista>.html` (18 k en `d/`, también `a/`) con `og:type`, `og:title`, `og:description`, `og:image` (disco), `twitter:card`; después hacen `location.replace` por JS a la web. **Sin JSON-LD, sin `sitemap.xml`, sin `robots.txt`, sin `<link rel=canonical>` visible en la muestra de `d/` y `a/`** |
| Privacidad | Solo `localStorage` (`nd:*`: idioma, lista, visita, avisos). Sin cookies, sin analítica; sin texto de aviso en el pie. Copia de «Mi música» en fichero JSON |
| Reseñas | Ficha: una cita breve (`<figure><blockquote>` + `figcaption` con medio y nota) y enlaces «Leer la reseña»; lista «Ver las N reseñas» plegada |
| No hay | enlace «Saltar al contenido»; `<meta name=color-scheme>`; `theme-color` por esquema (hay uno fijo oscuro `#14110f`); `maximum-scale` (bien: no bloquea el zoom) |

---

## 2. WCAG 2.2 AA, criterio por criterio aplicado a nuestras pantallas

Pantallas: **Novedades** (listado semanal), **Lo mejor** (listas anuales), **Próximos** (calendario/esperados), **Mi lista**, **Artista**, **Ficha** (diálogo), **Filtros** (diálogo), **Leyenda** (diálogo), **Pie** (idioma, copia).

| Criterio (nivel) | Evidencia | Cómo está hoy | Brecha | Arreglo / esfuerzo |
|---|---|---|---|---|
| **1.1.1** Texto alternativo (A) | [M] | Medido: 0 imágenes sin `alt` (`web.md` L1012) | Sin brecha. Falta decidir si la portada decorativa en tarjeta lleva `alt=""` o «Portada de X» (duplica el título) | Mantener; revisar que la tarjeta no repita título dos veces. **Bajo** |
| **1.3.1** Información y relaciones (A) | [M] | Títulos corregidos a h2 (N9.64); tablist; `dl` en leyenda | Calendario: ¿cada celda tiene nombre «lunes 5, 3 discos»? **No comprobado** | Auditar el calendario con lector. **Medio** |
| **1.3.4 / 1.3.5** Orientación, propósito de campos (AA) | [M] | Sin bloqueo de orientación (no se vio) | Sin brecha conocida | — |
| **1.4.1** Uso del color (A) | [M] | Nota media verde/amarilla/roja: además lleva número | Bien (el número va dentro) | Mantener |
| **1.4.3** Contraste de texto (AA) | S8 [L] | Medido ficha/artista claro y oscuro | Falta medir **todas** las pantallas sistemáticamente (se hizo parcial) | Barrido axe en 8 pantallas × 2 temas × 2 idiomas, ya existe base en `tests/e2e`. **Bajo** |
| **1.4.4** Cambiar tamaño del texto 200 % (AA) | [M] | Viewport sin `maximum-scale`; tamaños en px (11–13 px en secundarios) | **No probado** con zoom del navegador al 200 % ni con texto grande de iOS/Android; textos de 11–12,5 px (`web.md` fila 16) | Prueba e2e con zoom 200 % y comprobar que no se solapa/recorta. Subir mínimos a 12-13 px. **Medio** |
| **1.4.10** Reflow 320 px (AA) | [M] | Se midió «sin desborde» en 15 pantallas | Probado a ancho móvil; falta 320 px exacto y zoom 400 % | Añadir 320 px al test de desbordes. **Bajo** |
| **1.4.11** Contraste no textual (AA) | S8 [L parcial] | Bordes de campo ya a 3,7:1; foco en acento | Revisar los iconos de la barra inferior (estado inactivo vs activo) y las estrellas/puntos de «interés» (¿3:1?) | Medir esos 2 componentes. **Bajo** |
| **1.4.12** Espaciado del texto (AA) | [M] | **No probado** | Riesgo en botones con `min-height` fijo y chips de una línea | Probar con el marcador de espaciado WCAG (inyectar CSS en e2e). **Medio** |
| **1.4.13** Contenido al pasar el ratón (AA) | [M] | Tooltips: `title`? **No comprobado** | Si hay `title` como único aviso, no es accesible por teclado | Grep de `title=` y pasarlo a texto visible. **Bajo** |
| **2.1.1 / 2.1.2** Teclado, sin trampas (A) | [M] | Tablist con flechas, combobox, `<dialog>` nativo (atrapa foco y Escape cierra) | Sin prueba automática de ciclo de foco en ficha/filtros (N9.22 pendiente en `web.md`) | Cerrar N9.22: test Tab×30 dentro de ficha y filtros. **Medio** |
| **2.4.1** Evitar bloques (A) | [M] (GOV.UK S7 [L] no da guía) | **No hay «Saltar al contenido»**. Hay 2 `nav` y cabecera fija antes de `<main id=contenido>` | Brecha real para teclado: 6-10 tabulaciones antes del contenido | Enlace «Saltar al contenido» (visible al enfocar) → `#contenido`. **Bajo (≈15 líneas)** |
| **2.4.2** Título de página (A) | [C] | `document.title` se actualiza por artista y por defecto | Falta título distinto por pantalla (Lo mejor, Próximos, Mi lista) y con ficha abierta | `document.title = «<Pantalla> · Cara A»` y con ficha «Disco – Artista · Cara A». **Bajo** |
| **2.4.3** Orden del foco (A) | [M] | Ficha: foco al abrir y retorno al cerrar (B3) | Tras cambiar de sección con la barra, ¿a dónde va el foco? **No comprobado** | Mover el foco al `h2` de la sección o a `#contenido` (tabindex=-1). **Bajo** |
| **2.4.4/2.4.6** Propósito de enlaces, encabezados (A/AA) | [M] | «Leer la reseña» repetido N veces en una ficha | Enlaces iguales sin contexto para lector de pantalla | `aria-label="Leer la reseña de <medio>"`. **Bajo** |
| **2.4.7** Foco visible (AA) | S8 [L] | Regla global 2 px acento; medido: 0 pasos sin contorno | OK. Tarjeta: contorno en portada, no en la tarjeta (falso positivo ya explicado) | Mantener |
| **2.4.11** Foco no oculto, mín. (AA, nuevo) | S1 [L], G4 | Cabecera/barra fijas; medido tabulando 24× en 15 pantallas: nada tapado (C4) | Falta `scroll-padding-top/bottom` explícito (técnica C43) como red de seguridad **no comprobado** | Añadir `scroll-padding` = alto cabecera + barra. **Bajo** |
| **2.4.13** Aspecto del foco (AAA, nuevo) | S1 [L] | 2 px, offset 2, acento 4,7:1 claro / sobre fondo oscuro «e08a45» | Probablemente cumple; no es obligatorio | Medir y dejar constancia. **Bajo** |
| **2.5.1** Gestos de puntero (A) | [M] | Sin gestos multitoque/deslizar obligatorios que se vean | — | — |
| **2.5.3** Etiqueta en el nombre (A) | [M] | Botón «Filtros» con contador: nombre accesible puede incluir el número | Posible desajuste texto visible/nombre | Revisar `aria-label` de botones con contador. **Bajo** |
| **2.5.7** Movimientos de arrastre (AA, nuevo) | S1 [L] | Sin arrastre en la interfaz (no se vio en el JS) | Sin brecha | Si un día se añade reordenar «Mi lista», dar botones ↑↓ |
| **2.5.8** Tamaño del objetivo, mín. (AA, nuevo) | S8 [L] | Controles ≥34 px casi todos; <24 px restantes son enlaces en línea (exentos) | Miga/«Parecidos» 17-19 px como enlaces solos (`web.md` L977) | N9.34: dar `min-height: 24px` o separación. **Bajo** |
| **3.1.1 / 3.1.2** Idioma de la página y de partes (A/AA) | [M] | `lang` del documento: ¿cambia a `en` al elegir inglés? **No comprobado**; las opciones del selector llevan `lang` | Títulos de discos en inglés dentro de página en español sin `lang="en"` | `lang="en"` en títulos y citas de reseñas (que son en inglés). Con la regla «solo discos en inglés» es sistemático. **Medio** |
| **3.2.3 / 3.2.4** Navegación y identificación consistentes (AA) | [M] | Barra siempre en el mismo sitio | OK | — |
| **3.2.6** Ayuda consistente (A, nuevo) | S1 [L] | No hay ayuda/contacto repetido | No aplica (solo la leyenda, siempre en el mismo sitio) | — |
| **3.3.x** Entrada de datos | S1 [L] | Solo buscador, fechas, importar artistas. Sin cuentas | 3.3.7/3.3.8 no aplican (sin registro ni login) | — |
| **4.1.2** Nombre, función, valor (A) | [M] | Pestañas, combobox con `aria-*` | `role=tablist` en `<nav>` de familias: **un `nav` con `role=tablist` pierde la semántica de navegación**; son filtros, no pestañas de panel (no hay `tabpanel`) | Cambiar a `role=group` + `aria-pressed`, o dejar y documentar. **Medio** |
| **4.1.3** Mensajes de estado (AA) | [M] | `#vivo`, toast, `role=status` | Falta anunciar «N discos» al filtrar/buscar (APG S2 no lo cubre; práctica habitual) | Escribir el recuento en `#vivo` tras filtrar. **Bajo** |
| **2.3.3 / movimiento** (AAA) y `prefers-reduced-motion` | [M] | Bien cubierto (ver §1) | Falta cubrir `scroll-behavior` y animaciones de carga si las hubiera (L714 `transition` de portada y L197 JS ya OK) | Reglas globales `@media (prefers-reduced-motion: reduce) {*{animation-duration:.01ms!important; transition-duration:.01ms!important; scroll-behavior:auto!important}}`. **Bajo** |

**4.1.1 Parsing** fue eliminado en 2.2 [L, S1]: no hay que preocuparse por ello.

---

## 3. Arquitectura de la información y navegación móvil

| Punto | Requisito / práctica | Evidencia | Hoy | Brecha | Arreglo y esfuerzo |
|---|---|---|---|---|---|
| Barra inferior vs menú | 4-5 destinos, iconos con texto, siempre visible; el menú oculto se descubre menos | S4 [L] | 4 destinos con icono + texto, siempre visibles | Bien alineado con NN/g. Falta destino «Buscar» como pestaña propia (hoy está en cabecera) | Mantener; opcional. **Nulo** |
| Estado actual visible | La pestaña activa se marca | [M] | `aria-current=page` | OK | — |
| «Atrás» | El botón del navegador debe volver a lo anterior; la ficha como paso de historial | [M] | Ficha: `pushState`, «atrás» la cierra; barra con «←» en artista | Probar en e2e el caso ficha → artista → atrás → atrás (dos saltos) | Test de historial. **Medio** |
| Migas | En fichas profundas, ayudar a situarse | [M] | Hay migas (82×19 px) en ficha | Pequeñas; ya anotado en N9.17/N9.34 | Mantener y agrandar (§2, 2.5.8). **Bajo** |
| Enlaces profundos | Cada estado importante tiene URL | [M] | Filtros, artista, ficha, idioma en la URL | Falta URL propia para las secciones («Lo mejor», «Próximos», «Mi lista») si no están: **no comprobado** | Verificar `?vista=`; si no, añadir. **Medio** |
| URLs compartibles | Compartir da una vista previa decente | [M] | Páginas estáticas `d/` y `a/` con Open Graph | Ver §4: faltan canonical y que la URL compartida sea la estática | Ver D5. **Bajo** |
| Filtro persistente | Filtros aplicados visibles y quitables | G2 (`web.md`) | Contador en «Filtros» y chips | OK | — |

---

## 4. Buscador y filtros accesibles, SEO, compartir

| Punto | Requisito | Evidencia | Hoy | Brecha | Arreglo / esfuerzo |
|---|---|---|---|---|---|
| Combobox | Down/Up recorren, Enter elige, Escape cierra o limpia, `aria-activedescendant` | S2 [L] | Implementado igual (roles y atributos coinciden) | Comprobar: Escape con la lista cerrada **limpia** el campo (APG); Alt+↓ abre | Test de teclado del combobox. **Bajo** |
| Resultados anunciados | Decir cuántas sugerencias hay | [M] (S2 no lo cubre) | Hay `#vivo` | No se vio que anuncie «5 sugerencias» | Escribir recuento en `#vivo` al abrir lista. **Bajo** |
| Panel de filtros | Diálogo modal con título, foco atrapado y retorno | [M] | Hecho (`aria-labelledby`, foco al botón) | OK | Mantener |
| Sin resultados | Texto claro, acción, parecidos | N9.4 `web.md` | «Nada para «x»» + «Quitar filtros» + «¿Quisiste decir…?» | OK; GOV.UK no da guía (S7 [L]); la práctica es [M] | Mantener |
| JSON-LD | Marcado debe coincidir con lo visible | S6 [L], S5 [L] | **No hay JSON-LD** | Las páginas estáticas `d/` solo tienen OG y redirigen por JS: un robot que no ejecute JS ve poco | Añadir en `d/*.html` un `<script type="application/ld+json">` `MusicAlbum` (`name`, `byArtist` → `MusicGroup`, `datePublished`, `image`) solo con datos visibles en esa página. Google no promete rich result para MusicAlbum (S6 no lo menciona; **no comprobado**) → valor modesto. **Medio** |
| Sitemap y robots | Descubrimiento de las 18 k páginas | [M] (Google Search Central no leído) | No existen `sitemap.xml` ni `robots.txt` | Brecha clara de SEO | Generar `sitemap.xml` (con los límites de 50.000 URL/50 MB [M]) y `robots.txt` apuntándolo desde el script de publicación. **Bajo-Medio** |
| `canonical` y descripción | Una URL canónica por página | [M] | No visto en `d/`/`a/` | Duplicidad `?artista=` vs `a/<clave>.html` | `<link rel=canonical>` en las estáticas y en `index.html`. **Bajo** |
| Contenido sin JS | Las estáticas muestran h1 y lista | [C] | Sí (h1, enlaces), pero redirigen con `location.replace` inmediatamente | Un usuario que comparte y abre llega a la web (bien); los robots ven la versión mínima | Aceptable; mejorar solo si el SEO importa. — |
| Vista previa | `og:image` 1000×1000 del disco; `twitter:card summary_large_image` | [C] | Hecho en `d/`. En `a/` no hay `og:image` | Artistas sin imagen en compartir | Usar portada del disco más reciente en `a/`. **Bajo** |

---

## 5. i18n, tema, microcopy, privacidad, reseñas

| Punto | Requisito | Evidencia | Hoy | Brecha | Arreglo / esfuerzo |
|---|---|---|---|---|---|
| Idioma ES/EN | Detectar, permitir cambiar, recordar; `lang` coherente | [M] | `?lang=en`, `nd:idioma`, selector en el pie, `data-defecto="en"` | El selector está en el **pie** (lejos); la detección por navegador existe | Mantener; opcional acceso rápido. **Bajo** |
| Fechas/números | `Intl` por idioma | [C] | `Intl.DateTimeFormat/NumberFormat/PluralRules` con `LANG` | Bien. Notas con coma en ES (8,5) y punto en EN: viene de `Intl` | Mantener. Revisar fechas ISO crudas en páginas estáticas (`2026-10-16`, §`d/`) | Formatear en la estática. **Bajo** |
| Tono | Tú, cercano, frases cortas | [C] | «Nada para «x»», «Ver las N reseñas», «¿Qué significan las marcas?» | Coherente | — |
| Modo oscuro/claro | Seguir al sistema **y** dejar elegir; `color-scheme`; `theme-color` por esquema | S3 [L] | Sigue al sistema; CSS de `[data-theme]` listo pero sin interruptor; un solo `theme-color` oscuro | (a) sin interruptor, (b) barra del navegador siempre oscura aunque el tema sea claro | Añadir interruptor Auto/Claro/Oscuro en el pie guardado en `nd:tema`; dos `<meta theme-color media=…>`; `<meta name=color-scheme content="light dark">`. **Bajo-Medio** |
| Contraste forzado | `forced-colors: active` (Windows) | [M] | Sin reglas | Los iconos SVG con `currentColor` ya ayudan; bordes de campos pueden perderse | Probar con emulación `forced-colors` en Playwright. **Bajo** |
| Estados vacíos | Decir qué pasa y qué hacer | [M] (GOV.UK S7 sin guía) | Mensajes para búsqueda, artista, subgénero, Mi lista | Mi lista vacía: ¿explica cómo añadir? **No comprobado** | Revisar el texto de «Mi lista» vacía con paso concreto. **Bajo** |
| Errores de red | Reintento visible | [C] | `artista.ficha_error` con botón reintentar | OK | — |
| Privacidad y cookies | Sin cookies no requiere banner (la ley europea ePrivacy afecta a *almacenamiento* no esencial) [M] | Sin leer fuente oficial hoy | Solo `localStorage` funcional (idioma, lista); sin analítica | **No hay frase de privacidad** y `localStorage` de preferencia/lista es «estrictamente necesario» según la práctica habitual [M] | Una línea en el pie «Sin cookies ni seguimiento. Tu lista se guarda solo en este dispositivo.» y página/`details` con detalle. Revisión legal: no comprobado. **Bajo** |
| Reseñas con atribución | Cita breve, medio visible, enlace a la fuente, nota atribuida | [M] (derecho de cita: no leído; no es asesoría legal) | `blockquote` + `figcaption` con medio y nota; enlace «Leer la reseña» | La cita puede lleer larga en móvil; falta `lang="en"` y `cite=` URL en el `blockquote` | `cite="url"`, `lang="en"`, límite ~25 palabras (ya hay lógica `SOLO_IMPRESA`). **Bajo** |
| Legibilidad de citas | Anchura de línea 45-75 caracteres, interlineado ≥1,5 | [M] (WCAG 1.4.8 AAA, no obligatorio) | **No medido** | — | Medir `line-height` y ancho de `.f-cita`. **Bajo** |

---

## 6. Qué NO conviene hacer (y por qué)

- No añadir banner de cookies: no hay cookies ni analítica; un banner empeora la UX [M].
- No sustituir la barra inferior por hamburguesa: NN/g lo desaconseja con 4-5 destinos [L, S4].
- No marcar con JSON-LD cosas no visibles (puntuaciones o reseñas que no se ven) [L, S6].
- No añadir `maximum-scale`/`user-scalable=no` (violaría 1.4.4) [M].

---

## 7. Quince decisiones propuestas, priorizadas

Prioridad = (beneficio a usuarios + riesgo de incumplimiento) / esfuerzo. Esfuerzo: B = <½ día, M = ½-2 días, A = >2 días.

| # | Decisión | Por qué | Criterio / fuente | Esfuerzo |
|---|---|---|---|---|
| **D1** | Añadir enlace **«Saltar al contenido»** (visible solo al enfocar) antes de la barra y la cabecera | Único fallo AA claro sin cubrir: 2.4.1 | WCAG 2.4.1 [M]; S7 [L] solo lo muestra | **B** |
| **D2** | **Escribir `sitemap.xml` y `robots.txt`** al publicar y enlazarlos | 18 k páginas estáticas sin descubrimiento | Google Search Central [M, no leído] | **B-M** |
| **D3** | **`<link rel=canonical>`** y `og:image` en `a/*.html`; fechas legibles en las estáticas | Evita duplicados y mejora compartir | OG/Google [M] | **B** |
| **D4** | **Título de página por pantalla** y con ficha abierta; mover el foco al encabezado al cambiar de sección | 2.4.2 / 2.4.3; lectores y pestañas del navegador | WCAG [M] | **B** |
| **D5** | **Anunciar el recuento** («37 discos», «5 sugerencias») en `#vivo` al filtrar y buscar | 4.1.3; la búsqueda es la función central | WCAG 4.1.3 [M]; S2 [L] no lo trae | **B** |
| **D6** | **Interruptor de tema Auto / Claro / Oscuro** (guardado local) + `color-scheme` + dos `theme-color` | Ya hay CSS `[data-theme]`; la barra del navegador no cambia con el tema | S3 [L] | **B-M** |
| **D7** | **`lang="en"`** en títulos de disco, artista y citas de reseñas (página ES) | 3.1.2; los lectores pronuncian mal el inglés dentro de español; todos los discos son en inglés | WCAG 3.1.2 [M] | **M** |
| **D8** | **Pruebas automáticas faltantes**: zoom 200 %/320 px (1.4.4, 1.4.10), espaciado de texto (1.4.12), `forced-colors`, ciclo de foco en ficha y filtros (N9.22), historial atrás | Hoy se mide contraste y tamaño, no estos | WCAG [M]; `web.md` N9.22 | **M** |
| **D9** | **`scroll-padding`** = altura de cabecera + barra, y regla global de `prefers-reduced-motion` | Red de seguridad para 2.4.11 y movimiento; hoy solo se cubren casos sueltos | S1 [L]; C43 [M] | **B** |
| **D10** | **Decidir los `role=tablist` en `nav` de familias**: pasar a botones con `aria-pressed` (o añadir `tabpanel`) | Un `nav` con `role=tablist` pierde la semántica de navegación y no hay paneles | ARIA APG pestañas [M, no leído] | **M** |
| **D11** | **Enlaces «Leer la reseña» con nombre propio** (`aria-label` con el medio) y `cite`/`lang` en las citas; límite de longitud | Varios enlaces iguales no se distinguen; atribución más clara | WCAG 2.4.4 [M] | **B** |
| **D12** | **JSON-LD `MusicAlbum`** (+ `MusicGroup` en `byArtist`) en `d/*.html`, solo con datos visibles | Rich results de Google para MusicAlbum no confirmados: valor modesto, bajo coste | S5, S6 [L] | **M** |
| **D13** | **Frase de privacidad en el pie** («Sin cookies ni seguimiento; tu lista se guarda en este dispositivo») | Transparencia; evita banner. Revisión legal: **no comprobada** | [M] | **B** |
| **D14** | **Subir tamaños mínimos secundarios** (11-12,5 px → 13 px) y cerrar los 25 controles <24 px (migas, «Parecidos») | 1.4.4 / 2.5.8; coherente con N9.34 | S8 [L] | **B-M** |
| **D15** | **Texto de ayuda en estados vacíos** (Mi lista, calendario sin discos, sin conexión) con una acción concreta; revisar tono ES/EN con una pasada de revisión de claves i18n | Microcopy; GOV.UK no da guía (S7 [L]), práctica general [M] | — | **B** |

**Orden sugerido:** D1, D4, D5, D9, D11, D13, D15 (todas baratas) → D2, D3, D6, D14 → D7, D8, D10, D12.

---

## 8. Limitaciones y honestidad

- Leído hoy: 6 URLs (S1-S7, ver tabla de fuentes); lo demás es memoria y está marcado [M].
- No se ejecutó la web ni lectores de pantalla: las marcas «no comprobado» son huecos reales a medir.
- No se consultó ninguna fuente legal sobre cookies ni derecho de cita; D13 y la parte de reseñas no son asesoría jurídica.
- Google Search Central (sitemaps, canonical) y la documentación de OG no se leyeron hoy; D2/D3 se apoyan en conocimiento general.
- GOV.UK (S7): la página consultada no trae guía de enlaces «saltar» ni estados vacíos, así que no se cita como respaldo.
- Ninguna web consultada impuso captcha ni bloqueo.
