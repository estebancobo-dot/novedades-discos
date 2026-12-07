# Qué significa «producto cerrado» y cuánto falta (7-dic-2026)

Escrito tras la queja del usuario: «cerca de 3 semanas de trabajo, no hay un producto cerrado ni un horizonte».

## El producto hoy
La web publicada (https://estebancobo-dot.github.io/novedades-discos/) ya funciona con 8.855 discos (2025, 2026 y lo anunciado de 2027),
reseñas, listas anuales, géneros, filtros y «Elige tu servicio». Se actualiza sola cada sábado. Las pruebas pasan y la puerta de publicación está abierta.

## Cerrado = estas tareas (las 8 de abajo y el resto de N1) (columna «Para cerrar» de `docs/tareas.md`)
| Tarea | Qué | Por qué cuenta |
|---|---|---|
| N0.13 | Reseñas de metal/synthdark hasta enero de 2025 (carga en marcha) | falla la comprobación `resenas_por_mes` |
| N0.4 | Acuerdo con Wikipedia con datos | requisito R13 sin comprobar |
| N0.10 | Bajar los discos «Sin subgénero» | 535 discos sin clasificar |
| N0.7 | Listas del usuario tenidas en cuenta, comprobado en la web | petición Q039/Q069 «parcial» |
| N3.3 | Portadas externas copiadas a la web | petición Q082 «parcial» (portadas lentas) |
| N3.4 | 262 discos sin portada | petición Q048 «parcial» |
| N3.7 | Velocidad en móvil ≥ 90 se mantiene | petición Q042 «parcial» |
| N7.1 | El sábado 12-dic la actualización semanal termina en verde y publica sola | demuestra que no hace falta vigilarlo |

## Lo que NO es necesario para cerrar (se hace después, por este orden)
N1 (separar datos y web) **sí cuenta para cerrar**: es lo que hace que una mejora de la web no espere a una carga de datos. Hecho el 7-dic: la publicación de la web ya tiene su propia cola (`publicar.yml`). Falta separar los datos en su propia rama (N1.1–N1.3, N1.7–N1.11).

Se hace después:
1. Mejoras sacadas de comparar las 105 capturas (N4.11–N4.21), N4.22/N4.7/N4.1, N0.6, N0.8, N3.5.

## Horizonte honesto
Si no aparece ningún problema nuevo: **sábado 12-dic** (la semanal es la prueba final). Depende de: que acabe la carga actual, dos cargas más
cortas (portadas y subgéneros) y de la cuota del plan: a 7-dic estaba al 84 % semanal y se agota esta noche. Si se agota, lo automático sigue
(carga semanal y publicación) y el resto queda guardado en `docs/relevo.md` para retomarlo cuando se renueve (viernes 22:00).
