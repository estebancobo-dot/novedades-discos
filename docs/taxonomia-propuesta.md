# Propuesta de géneros pensada para discos (estimación con los discos reales)

> **Aprobada por el usuario el 5-dic-2026 y aplicada** (`python -m scraper.migrar_taxonomia`). Números calculados con la
> clasificación anterior, antes del cambio.

Generado por `python -m scraper.simular_taxonomia` con `data/taxonomia_propuesta.yaml` y los 3980 discos de `data/discos.json`.
La lista en uso sigue siendo `data/taxonomia.yaml`: esta es una **propuesta** para que la decida el usuario.

## Comparación

| | Actual | Propuesta |
|---|---|---|
| Familias | 8 | 9 |
| Subgéneros | 156 | 54 |
| Subgéneros con menos de 10 discos | 69 | 0 |
| Familia más grande | Rock y metal (47 %) | Metal (24 %) |
| Familias con más del 30 % de los discos | country, rockmetal | ninguna |
| Discos sin subgénero | 795 (20 %) | 792 (20 %) |

## La propuesta, con los discos que tendría cada parte

### Country y americana — 946 discos (24 %)

- *Country*: **Country actual (pop, Nashville)** 43 · **Country-rock** 40 · **Outlaw y red dirt** 25 · **Country tradicional y honky-tonk** 15
- *Americana*: **Americana y roots** 331 · **Alt-country** 73
- *Bluegrass*: **Bluegrass y old-time** 56

### Folk y cantautores — 584 discos (15 %)

- *Folk*: **Folk** 355 · **Indie folk y folk-pop** 131 · **Folk-rock** 99
- *Cantautores*: **Cantautores** 194

### Blues — 277 discos (7 %)

- *Blues*: **Blues-rock** 91 · **Blues acústico y tradicional** 28 · **Blues eléctrico** 26 · **Soul-blues y R&B** 23

### Hard rock y AOR — 570 discos (14 %)

- *AOR y melodic*: **AOR y melodic rock** 59
- *Hard rock*: **Hard rock clásico** 205 · **Stoner y desert rock** 70 · **Glam y sleaze** 31 · **Southern rock** 23 · **Hard rock actual** 10
- *Prog*: **Rock progresivo** 129

### Metal — 964 discos (24 %)

- *Clásico*: **Heavy y power metal** 276 · **Thrash y groove** 119 · **Sinfónico, gótico y folk metal** 75
- *Extremo*: **Death metal** 255 · **Black metal** 221 · **Doom, sludge y stoner metal** 167 · **Grindcore** 28
- *Moderno*: **Metalcore y deathcore** 121 · **Metal progresivo** 98 · **Metal alternativo y nu metal** 59 · **Post-metal** 35

### Rock — 828 discos (21 %)

- *Rock*: **Rock alternativo y grunge** 297 · **Art rock, noise rock y experimental** 247 · **Psicodélico, space rock y krautrock** 165 · **Post-rock y math rock** 55 · **Rock clásico** 42

### Punk y garage — 526 discos (13 %)

- *Punk*: **Punk** 178 · **Post-punk** 142 · **Post-hardcore y emo** 106 · **Hardcore** 80 · **Pop-punk** 52
- *Garage*: **Garage y rock and roll** 92

### Indie y pop-rock — 659 discos (17 %)

- *Indie*: **Indie rock** 317 · **Indie pop** 249 · **Pop-rock y power pop** 148 · **Shoegaze y dream pop** 95 · **New wave** 44

### Synthwave y dark wave — 327 discos (8 %)

- *Synth*: **EBM e industrial** 145 · **Darkwave y coldwave** 95 · **Synth-pop y electropop** 84 · **Rock gótico y deathrock** 64 · **Synthwave y retrowave** 45

## De dónde viene cada subgénero nuevo

Cada subgénero actual pasa a uno nuevo (ninguno se pierde: su nombre queda como forma de reconocerlo).

| Nuevo | Junta los actuales | Y las etiquetas de las fuentes |
|---|---|---|
| Country actual (pop, Nashville) | country-pop | nashville, contemporary country, modern country, bro country |
| Country tradicional y honky-tonk | traditional-country, honky-tonk, bakersfield, western-swing, western | — |
| Outlaw y red dirt | outlaw-country, texas-red-dirt | — |
| Country-rock | country-rock, cowpunk | — |
| Americana y roots | americana, roots-rock, heartland-rock, country-soul, southern-gothic, cosmic-country, southern-gospel | roots |
| Alt-country | alt-country | alternative country |
| Bluegrass y old-time | bluegrass, newgrass, old-time | — |
| Folk | contemporary-folk, traditional-folk | — |
| Indie folk y folk-pop | indie-folk, folk-pop, psych-folk | — |
| Folk-rock | folk-rock | — |
| Cantautores | singer-songwriter, cantautor | singer songwriter, acoustic |
| Blues-rock | blues-rock | — |
| Blues eléctrico | electric-blues, modern-electric-blues, chicago-blues, texas-blues, jump-blues | — |
| Blues acústico y tradicional | country-blues, hill-country-blues, piano-blues, harmonica-blues, boogie-woogie, east-coast-blues, memphis-blues, louisiana-blues | — |
| Soul-blues y R&B | rhythm-and-blues | soul blues, r and b |
| AOR y melodic rock | aor, melodic-rock, westcoast, arena-rock, melodic-hard-rock, soft-rock | — |
| Hard rock clásico | classic-hard-rock, 80s-hard-rock, hard-rock, retro-rock | — |
| Hard rock actual | modern-hard-rock | post grunge, active rock |
| Glam y sleaze | glam-sleaze, glam | — |
| Southern rock | southern-rock | — |
| Stoner y desert rock | stoner-rock | stoner, desert rock |
| Rock progresivo | prog-rock, prog-aor | progressive rock |
| Heavy y power metal | heavy-metal, power-metal, speed-metal, melodic-metal | nwobhm |
| Thrash y groove | thrash, groove-metal | thrash metal |
| Sinfónico, gótico y folk metal | gothic-metal, folk-metal, viking-metal | symphonic metal |
| Death metal | death-metal, melodic-death-metal, technical-death-metal | blackened death metal, brutal death metal |
| Black metal | black-metal, atmospheric-black-metal, depressive-black-metal | melodic black metal |
| Doom, sludge y stoner metal | doom-metal, funeral-doom-metal, sludge-metal | stoner metal, sludge, doom |
| Grindcore | grindcore, goregrind, pornogrind, noisecore, power-violence | — |
| Metal progresivo | progressive-metal | — |
| Metalcore y deathcore | metalcore, deathcore | — |
| Metal alternativo y nu metal | nu-metal, funk-metal, industrial-metal | alternative metal |
| Post-metal | post-metal | — |
| Rock alternativo y grunge | alternative-rock, grunge | — |
| Rock clásico | classic-rock, rock-opera | — |
| Psicodélico, space rock y krautrock | psychedelic-rock, acid-rock, space-rock, krautrock | neo psychedelia |
| Post-rock y math rock | post-rock, math-rock, instrumental | — |
| Art rock, noise rock y experimental | experimental, noise, avantgarde | art rock, noise rock, experimental rock |
| Punk | punk, oi, pub-rock | punk rock |
| Hardcore | hardcore, melodic-hardcore, crust | hardcore punk |
| Post-hardcore y emo | post-hardcore, emo | — |
| Pop-punk | pop-punk, ska | — |
| Post-punk | post-punk, no-wave | — |
| Garage y rock and roll | garage-rock, rock-and-roll, beat, mod, surf, rockabilly, psychobilly | — |
| Indie rock | indie-rock, lo-fi | — |
| Indie pop | indie-pop, jangle-pop | bedroom pop, art pop, alternative pop |
| Shoegaze y dream pop | shoegaze, dream-pop | — |
| Pop-rock y power pop | pop-rock, power-pop, brit-pop | — |
| New wave | new-wave | — |
| Synth-pop y electropop | synth-pop, electroclash, italo-disco | synthpop, electropop |
| Synthwave y retrowave | synthwave, chillwave, vaporwave, dungeon-synth | — |
| Darkwave y coldwave | darkwave, coldwave, ethereal, witch-house | dark wave |
| EBM e industrial | ebm, industrial | — |
| Rock gótico y deathrock | goth-rock, deathrock | gothic rock, goth |

Fuera de foco (estilos de Discogs sin discos nuevos en inglés en 2026): j-rock, ye-ye, twist, doo-wop, lounge, swamp-pop, skiffle.

⚠ = menos de 10 discos en 2026: se puede juntar con otro o dejar si se espera que crezca.
