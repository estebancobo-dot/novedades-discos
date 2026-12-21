# EA-04 — Estado del arte: clasificación de géneros y uso de IA (consultado 21-dic-2026)

Leyenda: **[V]** leído en la fuente hoy · **[M]** medido por mí con datos del repo · **[NV]** recuerdo/inferencia, sin verificar.
Solo lectura del repo. Mi experimento está en `/tmp/claude-0/s/053082893942/scratchpad/ea04/emb.py` (no toca el repo).
Base interna: `03-clasificar-mapear.md` y `docs/fuentes-y-generos.md` §N9.105 (ya estudia reglas vs voto vs supervisado vs LLM-juez vs audio; no lo repito).

## 0. Hallazgo principal
El problema de los 69-71 % es sobre todo **de medida y de datos**, no de modelo: con la misma muestra de 278 filas, conjunto exacto 69,4 %, principal 89,2 %, hF 0,880 (`03` §5). Ninguna alternativa de IA arregla una vara «conjunto exacto con listas de hasta 4» fijada por un revisor que es otro LLM. Lo que sí aporta el estado del arte: (a) una medida honesta con intervalo de confianza, (b) un filtro barato por embeddings para las ~1.200 etiquetas pendientes, (c) el volcado CC0 de Discogs como fuente sin peticiones, (d) ajustar el uso del LLM del plan a su límite real y su aviso legal.

## 1. Tabla resumen

| Módulo nuestro | Lo que usamos hoy | Mejor alternativa | Veredicto | Mejora esperada |
|---|---|---|---|---|
| Etiqueta→subgénero (`mapear.py:78-125`, `resolver` Wikidata, 3,2-3,5 s/etiqueta) | alias + Wikidata + LLM en lote | **Embeddings estáticos (Model2Vec potion-base-8M) contra los 381 alias** como filtro previo y propuesta | **PROBAR** (ya medido: 87 % de acuerdo con Claude en el 71 % de etiquetas con umbral 0,7) | Quita ~14 min de Wikidata por carga; **[M]** |
| Etiquetas dudosas/discos pobres (`etiquetas_llm.py`, `semanal.yml:145-190`) | Claude Code Action, token Pro, 300 etiquetas/semana, al final del workflow | Igual, pero **entre `mapear` y `clasificar_2`**, por lotes, y juez de disco para discos pobres | **ADOPTAR** (orden) / **PROBAR** (juez) | Evita repetir artistas (horas); +22 pts en discos pobres (estudio previo, optimista) |
| Fuente de etiquetas (solo API Discogs en 929 discos) | API cuando falta subgénero | **Volcado mensual CC0 de Discogs** (masters/artists) | **PROBAR** (cobertura) | No medido |
| Medida (`validar.py` fallos_de_fila, `clasificacion_metricas.py`) | exacta 69,4 % puerta ≥85 % | principal + hF con **intervalo Wilson**, exacta solo informativa | **ADOPTAR** (decisión del usuario) | **[M]** principal 89,2 % IC95 85,0-92,3 |
| Abstención/umbral | `apoyo_minimo_relativo` 0,5, sin confianza por disco | umbral elegido en calibración (curva cobertura-acierto); conformal solo como idea | **PROBAR** simple, **DESCARTAR** conformal ahora | no medido |
| Clasificador propio | reglas por puntos (`clasificar.py:264-366`) | SetFit / fastText / regresión sobre embeddings | **DESCARTAR** (SetFit, fastText); regresión solo como experimento | el estudio N9.105 ya mostró «igual que producción» |
| Zero-shot NLI | no hay | DeBERTa-v3 zero-shot | **DESCARTAR** | lento, 54 clases, sin ganancia esperada |
| LLM local (Qwen3, Phi, Gemma, llama.cpp) | no hay | Qwen3-1.7B GGUF Q4 | **PROBAR solo como filtro de etiquetas** | no medido; sin cifras de CPU verificadas |
| Audio (Essentia, CLAP) | descartado N9.105-8 | — | **DESCARTAR** (sin audio) | — |
| Jerarquía/estilo (beets `lastgenre`) | árbol propio en taxonomía | idea `prefer_specific` + `min_weight` | **PROBAR** idea (no dependencia) | no medido |

## 2. Detalle por alternativa

### 2.1 Embeddings estáticos Model2Vec (potion-base-8M) — PROBAR
- Fuente: https://huggingface.co/minishlab/potion-base-8M (leída 21-dic-2026). **[V]** 7,56 M parámetros, licencia MIT, MTEB media 51,08, «91,96 % del rendimiento de all-MiniLM-L6-v2»; uso `StaticModel.from_pretrained(...).encode(...)`. Fecha de publicación: la página no la da.
- Comparativa: BAAI/bge-small-en-v1.5 https://huggingface.co/BAAI/bge-small-en-v1.5 **[V]** 33,4 M params, MIT, 384 dim, MTEB 62,17, 512 tokens. MiniLM/e5-small: **[NV]** (no leídos).
- Qué resuelve: unir una etiqueta desconocida («mathcore», «jangle pop») con el alias más parecido de la taxonomía **sin red ni cuota**.
- **[M] Experimento (21-dic, `ea04/emb.py`)**: 381 alias de la taxonomía; verdad = 585 etiquetas que ya clasificó el LLM/palabras como subgénero único (y no coinciden exactas con un alias); 2.518 etiquetas «ninguno» del LLM como negativos. Coseno al alias más cercano:
  - top-1 sin umbral: **76,4 %** de acuerdo.
  - umbral 0,7: cobertura 71,3 %, acuerdo **87,1 %**, falsos positivos sobre «ninguno» 6,3 %.
  - umbral 0,8: cobertura 39,1 %, acuerdo 90,0 %, FP 2,3 %.
  - Tiempo: 585 etiquetas en **9 ms** (carga del modelo 2,7 s).
  - Límites honestos: la «verdad» es lo que dijo Claude (no una persona, y el LLM acierta ~72 % según `clasificacion.yaml`), y las etiquetas de la verdad se parecen léxicamente a los alias. No distingue entidades («Gerald McClendon» puede parecerse a algo): por eso solo propone, nunca decide solo bajo 0,8.
- Integración: función nueva `proponer_por_embedding(etiquetas)` en `scraper/mapear.py` antes del bucle Wikidata (`mapear.py:358-372`); resultado `origen=embedding`, `confianza` = coseno, solo para ≥0,8 directo y 0,7-0,8 como candidato al LLM (`etiquetas_llm.exportar`, `etiquetas_llm.py:28`). Peso `confianza_por_origen` en `data/clasificacion.yaml`. Dependencia: `model2vec` (pip, `numpy`). Modelo se baja una vez de huggingface.co (**comprobar que el runner de Actions llega a huggingface.co: [NV]**; en esta sesión sí).
- Coste: 0 €; trabajo ~½ día; Action +~5 s. Riesgo: falsos positivos como «Texas Hill Country → country»; mitigación: tipo «entidad/ruido» ya filtrado por la regla «sin palabra de género» (`mapear.py:319-345`) antes del embedding.
- Veredicto: **PROBAR** con medida de arriba, repetida contra una verdad no-LLM (las 278 filas revisadas) antes de adoptar.

### 2.2 Volcado mensual de Discogs (CC0) — PROBAR
- Fuente: https://data.discogs.com/ (21-dic-2026). **[V]** «CC0 No Rights Reserved»; descritos como volcados mensuales XML de releases, artists, labels y masters; el listado solo mostraba carpetas por año hasta 2026 (sin meses ni tamaños visibles). **[NV, fuente secundaria]** el fichero de releases pesa >100 GB descomprimido; estilos y géneros van dentro del release/master.
- Qué resuelve: estilos (taxonomía propia de Discogs, la web del propio proyecto ya usa estos estilos, `fuentes-y-generos.md:326,359`) para casi todo disco con master, sin peticiones.
- Integración: lector nuevo `scraper/volcado_discogs.py` (streaming `iterparse` sobre el `.xml.gz` de **masters** —más pequeño que releases **[NV]**— sin descomprimir a disco), índice `(artista_norm, título_norm)→géneros,estilos` en la rama `datos` (<50 MB si solo guardamos nuestros discos); origen `discogs_volcado` con peso 3 como `discogs` en `clasificacion.yaml:pesos_origen`. Ya existe `scraper/volcado_mb.py` (no revisé si sirve de plantilla).
- Coste: 0 €; trabajo 1-2 días; ejecución: descarga + parse en la Action una vez al mes, **tiempo no medido**. Riesgo: los discos del año ya en Discogs son pocos si el disco es de esta semana (los novedades aún no tienen master); cobertura puede ser <20 % **[NV]**; coincidencia por texto de artista/título.
- Veredicto: **PROBAR** midiendo solo cobertura: 3 minutos con el fichero de **artists** o masters de un mes sobre los 17.000 discos; si <10 % → **DESCARTAR**.

### 2.3 LLM del plan Pro dentro de límites — ADOPTAR el orden, vigilar el riesgo legal
- Fuentes: https://code.claude.com/docs/en/legal-and-compliance (21-dic-2026) **[V]**: «Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK»; OAuth está «intended exclusively for purchasers of … subscription plans … ordinary use»; los desarrolladores que construyen productos con el Agent SDK deben usar clave API; sí se permite que «an end user sign in to the unmodified Claude Code binary with their own Claude subscription». Soporte https://support.claude.com/en/articles/11145838-using-claude-code-with-your-pro-max-plan **[V]**: no dice nada de GitHub Actions, `claude -p` ni reserva aparte para uso programático. Búsqueda: un mensaje de LinkedIn (**[NV]**, personal, no oficial) afirma una bolsa de créditos separada para `claude -p`/Agent SDK desde el 15 de junio; un issue de GitHub (https://github.com/anthropics/claude-code-action/issues/1281) cuenta que tras pasar de Pro a Max `claude-code-action@v1` falló con «Could not resolve authentication credentials» (un caso, no confirmado). La README del action no cubre OAuth con suscripción (**[V]** que solo documenta API/Bedrock/Vertex/Foundry en la portada; el flujo `claude setup-token` es **[NV]** por mi conocimiento y por el uso que ya hace `semanal.yml:145-190`).
- Lectura práctica: usar tu propia suscripción en tu propio repo, con el binario sin modificar, parece encajar; pero **no está garantizado ni documentado para Actions** y puede cambiar. Los límites (5 h y semanales) se comparten con tu uso interactivo **[V]**.
- Qué conviene: (1) **mover el paso LLM entre `mapear` y `clasificar_2`** (hoy `semanal.yml:~145-190` va al final y relanza `--desde=clasificar_2` con `artistas` de horas; B5 de `03`); (2) **lotes pequeños y deterministas**: 300 etiquetas/semana son unas pocas decenas de miles de tokens; el juez de discos pobres (≈1.400 discos sin subgénero) en lotes de 40 = 35 turnos **[NV]**; (3) `continue-on-error` ya existe: mantenerlo y que el resultado no sea nunca crítico; (4) guardar la respuesta (`respuestas_llm.json`) en `datos` para no repetir; (5) alternativa sin dependencia del plan: la propia sesión interactiva, que ya hizo la muestra.
- Riesgo: que Anthropic limite o prohíba OAuth en CI; el diseño debe funcionar con 0 llamadas (embeddings + Wikidata + reglas como suelo).
- Veredicto: **ADOPTAR** orden y lotes; **no depender** de él para el 85 %.

### 2.4 Juez LLM por disco para discos pobres (N9.105-4) — PROBAR
Ya estudiado: 68,6 % → 91,4 % en 35 discos pobres (optimista, el juez era Claude viendo muestra contaminada). Medida concreta barata (ver §3, decisión 3). Sin API de pago; mismo riesgo legal que 2.3.

### 2.5 SetFit (few-shot) — DESCARTAR
- Fuente: https://github.com/huggingface/setfit (21-dic-2026) **[V]**: Apache-2.0; «alta precisión con pocos datos»; 8 ejemplos por clase compiten con afinar RoBERTa-large (en sentimiento). La página no menciona multi-etiqueta ni CPU **[V]**; no vi la versión.
- Por qué no: 54 clases × 8 = 432 ejemplos humanos que no tenemos (la muestra es de otro LLM); el estudio N9.105 mostró que un supervisado sobre pseudo-etiquetas «repite producción». Entrenar en CPU de Actions añade minutos y una dependencia pesada (torch). Si aparecieran ≥1.000 discos revisados por una persona, reabrir.

### 2.6 fastText — DESCARTAR
https://github.com/facebookresearch/fastText **[V]**: MIT, **repositorio archivado el 19-mar-2024**; la página lista pérdidas {ns, hs, softmax}, no `ova` (aunque el `ova` real existe en el binario **[NV]**). Sin mantenimiento; una regresión logística de scikit-learn (ya instalada, v1.10.0 **[M]** en esta sesión) sobre embeddings da lo mismo.

### 2.7 Zero-shot NLI (DeBERTa-v3-zeroshot-v2.0) — DESCARTAR
https://huggingface.co/MoritzLaurer/deberta-v3-large-zeroshot-v2.0 **[V]**: ~0,4 B parámetros, MIT para el modelo base, variantes «-c» solo con datos comerciales, `multi_label=True` posible; DeBERTa «un poco más lento». Para 54 hipótesis por disco serían 54 pasadas por texto en CPU (≈17.000×54 ≈ 900.000 inferencias **[M, aritmética]**): inviable frente a los 320 min y peor que el embedding de §2.1 en coste, sin evidencia de que supere a las reglas.

### 2.8 LLM abiertos pequeños en CPU (Qwen3, Phi, Gemma + llama.cpp) — PROBAR solo como filtro de etiquetas
- Fuente: https://huggingface.co/Qwen/Qwen3-1.7B **[V]**: 1,7 B parámetros, **Apache-2.0**, 32.768 tokens de contexto, publicado 14-may-2025, ~662 variantes cuantizadas enlazadas (se pueden usar en llama.cpp). Licencias de Phi (MIT) y Gemma (propia de Google) **[NV]**.
- Cifras de CPU: **no encontré ninguna publicada para un runner de 2-4 vCPU** (búsqueda del 21-dic); lo que apareció son otros modelos y máquinas. Sé que `llama-bench -m modelo.gguf -t 4 -p 512 -n 0 -r 3` mide el procesamiento de prompt **[V en la documentación de llama-bench, vista por búsqueda]**. No invento tokens/s.
- Viabilidad razonada **[NV]**: en 4 vCPU un 1,7 B Q4 ~ decenas de tokens/s de prompt y pocos de generación; 1.200 etiquetas con prompt de 300 tokens podrían caber en minutos, pero 17.000 discos con 600 tokens ya serían horas y menos fiable que Claude (que ya acierta solo ~72 % frente a la muestra, `clasificacion.yaml`). El modelo pequeño casi seguro queda por debajo.
- Veredicto: **PROBAR solo si el embedding de §2.1 deja demasiado ruido**; experimento: `llama-bench` en un runner (5 min) y 100 etiquetas con verdad humana. Para discos: **DESCARTAR**.

### 2.9 Taxonomías y datos abiertos de géneros
- MusicBrainz genres https://musicbrainz.org/doc/Genre **[V]**: los géneros son parte del sistema de etiquetas votadas; la página no da cifra ni jerarquía. https://musicbrainz.org/doc/MusicBrainz_Database/Download **[V]**: tags/géneros van en el **volcado derivado**, licencia **CC BY-NC-SA 3.0**; el nombre de género es CC0 (dato de N9.105, no releído). Sin jerarquía → no sustituye nuestro árbol. Ya lo usamos por API (1/s). Veredicto: **mantener**; leer del volcado derivado (en vez de 61.000 consultas) es tema del informe de `enriquecer`, no de este.
- Discogs: ver 2.2. Wikidata: ya usada; el problema es el recorrido de 3 niveles (B4: ~25 % de error en las 45 más frecuentes **[M, de `03`]**). Veredicto: **ADOPTAR** limitar a 1-2 niveles y exigir misma familia.
- Last.fm https://www.last.fm/api/tos **[V por resumen de búsqueda]**: datos para uso no comercial, sin límite numérico publicado, `tag.getTopTags` con solo clave. Sin clave en el proyecto hoy (`LASTFM_KEY` vacía en logs). Veredicto: **PROBAR** si el usuario crea la clave (0 €): pesaría 2 en `pesos_origen` y ayuda a discos pobres; no medido.
- Every Noise at Once, Rate Your Music, AllMusic: no los consulté hoy; RYM/AllMusic ya devolvieron 403/bloqueo (informe N9.105). **DESCARTAR** (regla del captcha/robots).
- AcousticBrainz/Essentia: AcousticBrainz cerrado en 2022 y modelos Essentia CC BY-NC-SA (N9.105, enlazado allí). **Audio no aplica: no hay audio.**
- beets `lastgenre` https://beets.readthedocs.io/en/stable/plugins/lastgenre.html **[V]**: lista blanca + árbol canónico (`genres-tree.yaml`), `count`, `min_weight` (0-100, defecto 10) y `prefer_specific` (con «americana» bajo «folk», elige el más específico). Idea trasladable, no la dependencia: hoy una etiqueta suelta «folk» suma `contemporary-folk` (fallos ×9 en la muestra, `03`). Una regla «el genérico no suma si ya hay un hijo del mismo grupo» ya se simuló como `sin_hermano` y **no mejoró (68,3 %)** (`03`); el `min_weight` por popularidad de etiqueta sí falta (los pesos fijos por origen no distinguen una etiqueta con 100 votos de otra con 1). Veredicto: **PROBAR** `peso × min(1, votos/N)` con datos de MusicBrainz (cuenta de votos ya disponible **[NV]**).

### 2.10 Métricas jerárquicas y multi-etiqueta
HiClass https://hiclass.readthedocs.io/en/latest/algorithms/metrics.html **[V]**: hP, hR, hF (Kiritchenko 2006); no vi multi-etiqueta. Nuestro `scraper/clasificacion_metricas.py` ya calcula F1 por nivel y hP/hR/hF, y está en `validar`. **DESCARTAR** como dependencia; opcional compararla en una prueba con 20 casos (30 min).

### 2.11 Calibración y abstención
Conformal multi-etiqueta (binary relevance + conformal inductivo, Chalmers; revisión https://arxiv.org/pdf/2405.01976 por búsqueda **[V solo títulos y resumen]**). Buena base teórica pero exige un conjunto de calibración sólido; con 278 filas de un solo revisor, **DESCARTAR ahora**. Alternativa realista: curva cobertura-acierto con los umbrales por origen (elegir en la mitad `calibracion`, comprobar en `prueba`). Hoy el 7,1 % de discos queda sin subgénero (log b); abstenerse bien es **bueno** y se mide con «acierto con abstención» que ya existe.

## 3. Medir bien (muestra ciega) — números
- **[M] Intervalos de Wilson 95 %, n = 278**: exacta 69,4 % → [63,8; 74,5]; principal 89,2 % (248/278) → **[85,0; 92,3]**; «fuera» 41/48 → [72,8; 92,8]. Con n=278 una puerta «≥ 85 %» sobre el principal está **en el borde** del intervalo: pasa por pocas filas.
- Tamaño necesario (fórmula normal): para estimar un 85 % con ±5 puntos hacen falta **196 filas**, con ±3 puntos **544**; para 90 %: 138 y 384. La muestra actual (278) sirve a ±5, no a ±3; una muestra de 300 nueva (N9.105-1) da ±4 sobre 85 %.
- Estratos: con 54 subgéneros y 300 filas hay ~5 por subgénero → **no se puede medir por subgénero**; medir por familia (9) y por «pobre/no pobre».
- Doble revisión: no hay personas; sustituto defendible = dos pasadas **independientes** de Claude (dos prompts distintos, sin ver la predicción ni la fila previa), contar acuerdo con **kappa de Cohen** y revisar solo los desacuerdos. Un solo LLM como juez y como revisor da una medida circular (ya señalado en N9.105 §5.1).
- No cambiar la vara para aprobar: poner la puerta sobre **límite inferior del IC del principal ≥ 85 % y hF ≥ 0,85** es una decisión de **usuario** (ver `03` §5); mantener la exacta como seguimiento.

## 4. Las 5 decisiones de mayor impacto y su prueba barata
1. **Medida honesta (IC, principal+hF, exacta informativa).** Prueba (10 min): añadir cálculo Wilson a `clasificacion_metricas.py` y pasar `validar --solo muestra`; esperado: principal [85,0; 92,3]. Decide el usuario cuál manda.
2. **Embeddings estáticos antes de Wikidata** (§2.1). Prueba (15 min, ya hecha en parte): repetir `ea04/emb.py` pero con verdad = filas revisadas por persona/consenso y con `bge-small` como segunda opinión; adoptar si acuerdo ≥85 % a cobertura ≥60 % y FP <5 % sobre «ninguno».
3. **LLM entre `mapear` y `clasificar_2` + juez de discos pobres.** Prueba (30 min, en sesión): los 35 discos pobres de la muestra, juez en dos pasadas independientes, medir principal y kappa; confirmar con `workflow_dispatch` de una fase (`--desde=mapear --hasta=clasificar_2`, N9.108) sin tocar `artistas`.
4. **Wikidata acotado** (1-2 niveles, misma familia) + `try/except` por etiqueta (`mapear.py:78-125, 358-372`). Prueba (10 min): re-resolver las 45 etiquetas frecuentes con el nuevo recorrido y contar los 11-12 errores de `03` B4; debe bajar a ≤3.
5. **Cobertura del volcado Discogs.** Prueba (20-30 min): bajar solo `artists` o `masters` de un mes, cruzar con 17.000 discos; si cobertura nueva <10 % **y** no baja el 7,1 % sin subgénero → descartar.

## 5. Errores aunque estén de moda
- Entrenar un modelo propio (SetFit, fastText, fine-tuning) con pseudo-etiquetas: repite lo que ya hace producción (N9.105 §4) y se mide contra un revisor que es otro LLM.
- LLM local para clasificar 17.000 discos en 2-4 vCPU: horas, peor que Claude, sin cifras de CPU verificadas.
- NLI zero-shot con 54 hipótesis por disco: ~900.000 inferencias.
- Cambiar el 85 % a «principal» sin decirlo al usuario o calibrar umbrales mirando las 278 filas de prueba (sobreajuste; el estudio ya separa `calibracion`/`prueba`).
- Conformal prediction con 278 filas de un solo revisor: da garantía formal sobre un patrón de referencia dudoso.
- Depender del token Pro como única vía: su uso en Actions no aparece documentado en lo que leí y las condiciones pueden cambiar.
- Scraping de RYM/AllMusic/Every Noise saltando 403 o robots.
- Subir `max_subgeneros`/`apoyo_minimo_relativo`: ya están en su óptimo local (`03` §5).

## 6. Tareas para `data/tareas.yaml`
| id | que | valida | cambios | prioridad |
|---|---|---|---|---|
| N9.230 | Intervalo de Wilson 95 % en principal, exacta y hF; puerta basada en límite inferior (decisión del usuario sobre cuál manda) | prueba `test_clasificacion_metricas` con n=278 → [85,0; 92,3] | `scraper/clasificacion_metricas.py`, `scraper/validar.py` | alta |
| N9.231 | Filtro por embeddings estáticos de etiquetas pendientes (origen `embedding`, umbral 0,8 directo / 0,7-0,8 al LLM) | experimento ≥85 % acuerdo, FP <5 % sobre «ninguno», 585 etiquetas en <1 s | `scraper/mapear.py`, `data/clasificacion.yaml`, `requirements` | alta |
| N9.232 | Mover el paso LLM entre `mapear` y `clasificar_2` y guardar respuestas en `datos` | la Action no relanza `artistas`; log muestra orden | `.github/workflows/semanal.yml` | alta |
| N9.233 | Acotar Wikidata (1-2 niveles, misma familia) y `try/except` por etiqueta/`Prohibido` | las 45 frecuentes: ≤3 errores; prueba con Wikidata simulado | `scraper/mapear.py` | alta |
| N9.234 | Medir cobertura del volcado CC0 de Discogs (artists/masters) sobre los discos | informe de cobertura; adoptar si ≥10 % | `scraper/volcado_discogs.py` (nuevo) | media |
| N9.235 | Muestra ciega nueva con doble pasada independiente de Claude y kappa | kappa ≥0,7 y IC publicado en `docs/validacion.md` | `data/revision_clasificacion.csv`, `scraper/validar.py` | media |
| N9.236 | Peso de etiqueta por votos (`min_weight` estilo beets) | cambio medido en las 278 filas (calibración vs prueba) sin empeorar principal | `scraper/clasificar.py:264-325`, `data/clasificacion.yaml` | baja |
| N9.237 | `llama-bench` Qwen3-1.7B Q4 en el runner (5 min) y 100 etiquetas | tokens/s reales y acuerdo con revisión | script suelto en Action manual | baja (solo si N9.231 deja ruido) |
| N9.238 | Clave Last.fm (0 €) y medir su aporte a discos pobres | cobertura y principal en los 35 discos pobres | secreto `LASTFM_KEY`, `scraper/enriquecer.py` | baja (requiere acción del usuario) |

## 7. Escala y extensión (requisito nuevo: 5-10 años de discos, módulos nuevos)

Base medida **[M]** (de `03`): hoy ~17.300 discos; reclasificar todo en local tarda **3,7 s** (+3,5 s de carga); `clasificar` entero 30 s. Extrapolación lineal **[NV, aritmética]** a 5-10 años (≈ 6-12× más discos si la ventana pasa a ~100.000-200.000): reglas 25-45 s en Action, memoria y `data/discos.json` ×6-12 (tamaño de ese fichero no medido aquí). **La clasificación por reglas escala sin problema; lo que no escala es el LLM y Wikidata** (por etiqueta, no por disco): las etiquetas únicas crecen mucho más despacio que los discos (muchos discos repiten etiquetas; hoy 15.171 filas de mapeo para ~17.000 discos, 9.230 de ellas «regla»/ruido), pero un backlog nuevo de años antiguos puede traer miles de etiquetas nuevas de golpe.

Por alternativa:
- **Embeddings estáticos (§2.1):** 585 etiquetas en 9 ms → 100.000 etiquetas ≈ 1,5 s **[NV, extrapolado]**; memoria ~30 MB de modelo. Escala perfecto; **hace que añadir años no cueste Wikidata (3,3 s × miles = horas)**. Es la mejor respuesta de escala de todo el informe. Extensión: el modelo y el umbral van en `data/clasificacion.yaml` (`embedding: {modelo, umbral_directo, umbral_candidato}`), no en código.
- **LLM del plan Pro (§2.3):** cuota semanal compartida; con 10 años el backlog inicial sería de miles de etiquetas/discos → **procesar por lotes con tope por ejecución** (`--max`, ya existe en `etiquetas_llm.py:28`), priorizando por `veces`; el resto espera semanas. Nunca poner el LLM en el camino crítico de un año nuevo.
- **Volcado Discogs (§2.2):** el volcado mensual es global y se lee en streaming: coste casi independiente de cuántos años de discos tengamos y **mejora con discos antiguos** (los masters de discos viejos sí existen, cobertura mayor que en novedades). Escala mejor con años antiguos que con novedades.
- **Wikidata:** 3,3 s/etiqueta lineal; con 10 años, tope por ejecución y caché por etiqueta (ya hay filas «ninguno» con revisión a 180 días). No ampliar.
- **Muestra ciega:** al añadir años, **estratificar también por año** (los años antiguos tienen más etiquetas de MusicBrainz/Discogs: acierto distinto); mantener ≥196 filas por estrato grande para ±5 puntos (§3). Medir el acierto por década en el informe de validación.
- **SetFit/fastText/NLI/LLM local:** peor escala (entrenar/inferir por disco) → refuerza el descarte.

Extensión sin tocar el núcleo (recomendaciones):
1. **Origen de etiquetas como plugin de datos:** hoy `pesos_origen` (`clasificacion.yaml`) ya permite un origen nuevo con solo añadir una clave y un lector; falta un **registro**: `data/fuentes_etiquetas.yaml` con `{origen, modulo, funcion, peso, licencia, limite_ritmo}` y que `clasificar.py` itere ese registro en vez de nombres fijos. Un lector nuevo (Discogs volcado, Last.fm, embeddings) = una línea de YAML + un fichero `scraper/fuentes/<nombre>.py` con contrato `etiquetas(disco) -> [(etiqueta, votos)]`. Prueba de contrato en `tests/` que recorre el registro.
2. **Entidad nueva (sellos / label companies):** reutilizar el mismo patrón que `mapear`: tabla `data/mapeo_<entidad>.csv` (etiqueta→id), taxonomía cerrada propia `data/sellos.yaml` (id, alias, país, tipo), y el mismo trío interpretar/decidir/aplicar con política en `data/clasificacion_sellos.yaml`. El **filtro de embeddings y el paso LLM son genéricos**: reciben «lista cerrada + etiquetas» por parámetro, así que sirven para sellos sin cambio. Regla del proyecto intacta: nunca se crean ids nuevos, solo se proponen.
3. **Fase nueva:** registro de fases en `data/config.yaml` (nombre, módulo, dependencias, crítica sí/no, tope de tiempo); `pipeline.py:41-48` hoy tiene el orden fijo en código (**[M]** de `03`): moverlo a YAML es el cambio de núcleo único que habilita todo lo demás. Contrato de entrada/salida por fase en `data/contratos.yaml` (ya existe) y una prueba que recorre el registro.
4. **Años nuevos:** `ventana` de años en `data/config.yaml` (no en código), carga incremental por año y por origen con huella de `version_reglas` (ya existe, `clasificar.py:452`) para que añadir 2019 solo clasifique 2019 y no repita 2020-2026; los datos por año en ficheros separados (`data/discos/<año>.json`) para que ninguno crezca sin límite (diseño, no medido; verificar tamaño real de `data/discos.json`).
5. **Fuentes con licencia NC (MusicBrainz derivado, Last.fm):** campo `licencia` en el registro y una comprobación en `validar` que avise si el sitio pasa a uso comercial.

Tareas nuevas: **N9.239** registro de fuentes de etiquetas (`data/fuentes_etiquetas.yaml`, contrato + prueba) · **N9.240** orden de fases y `ventana` de años en YAML (cambio de `pipeline.py:41-48`) · **N9.241** estratificar la muestra y la validación por año/década · **N9.242** diseño genérico «lista cerrada + etiquetas» reutilizable para sellos (`data/sellos.yaml`) · **N9.243** prueba de escala: duplicar sintéticamente los discos a 100.000 y medir tiempo/memoria de `clasificar` y de embeddings (10 min).
