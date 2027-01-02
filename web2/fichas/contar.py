"""Cuenta, en los datos reales de la web, cuántos discos y artistas caen en cada caso de ficha, con un ejemplo de cada uno.
Uso: python3 web2/fichas/contar.py [carpeta site/data] [AAAA-MM-DD]   (solo lee; por defecto, los datos de la copia local y el día de esos datos)"""
import collections, json, os, re, sys, unicodedata
D = sys.argv[1] if len(sys.argv) > 1 else "/home/user/novedades-discos/site/data"
leer = lambda f: json.load(open(os.path.join(D, f), encoding="utf-8"))
base = leer("base.json"); HOY = sys.argv[2] if len(sys.argv) > 2 else base["actualizado"]
CASOS = collections.OrderedDict()


def si(grupo, caso, cumple, quien, peso=0):
    c = CASOS.setdefault((grupo, caso), [0, None, -1])
    if cumple:
        c[0] += 1
        if peso > c[2]: c[1], c[2] = quien, peso      # de ejemplo, el más conocido


origen = lambda p: "sin foto" if not p else "copia propia" if p.startswith("pa:") or "/portadas-" in p else "Cover Art Archive" if p.startswith("caa:") or "coverartarchive" in p else "Deezer" if p.startswith("dz:") or "dzcdn" in p else "Bandcamp" if "bcbits" in p else "img local" if p.startswith("img/") else "otro servidor (la web no la pide)"
LETRA = lambda s: [unicodedata.name(c, "") for c in s if unicodedata.category(c) in ("Lu", "Ll", "Lo", "Lt") and not unicodedata.name(c, "").startswith(("MICRO", "FEMININE", "MASCULINE", "MATHEMATICAL", "FULLWIDTH"))]
noLatino = lambda s: any("LATIN" not in n for n in LETRA(s))
ids = {f[:-5] for f in os.listdir(os.path.join(D, "d")) if f.endswith(".json")}
indice = {x["id"] for x in leer("discos.json")["discos"] if isinstance(x, dict) and "id" in x} if isinstance(leer("discos.json")["discos"][0], dict) else ids
print("ficheros de disco", len(ids), "· discos en el índice", len(indice), "· día de los datos", HOY)
tam, tipos, porArtista, pistasDato, avisar = [], collections.Counter(), collections.Counter(), collections.Counter(), 0
campos = collections.Counter()
for i in sorted(ids & indice or ids):
    ruta = os.path.join(D, "d", i + ".json"); tam.append(os.path.getsize(ruta)); x = json.load(open(ruta, encoding="utf-8")); r, f = x.get("r") or {}, x.get("f") or {}
    campos.update("r." + k for k in r); campos.update("f." + k for k in f); campos.update(k for k in x)
    w = r.get("fama") or 0; p, g, nit, alt = r.get("portada"), f.get("portada_grande"), f.get("portada_nitida"), f.get("portada_alt")
    op, res, can = origen(p), f.get("resenas") or [], f.get("canciones") or []; notas = [z for z in res if z.get("n") is not None]
    porArtista[r.get("artista", "")] += 1; tipos[r.get("tipo") or f.get("tipo") or "álbum (sin tipo)"] += 1
    def s(g_, c_, v): si(g_, c_, v, i, w)
    G = "Foto del disco"
    for o in ("sin foto", "copia propia", "Cover Art Archive", "Deezer", "Bandcamp", "img local", "otro servidor (la web no la pide)"): s(G, "de lista: " + o, op == o)
    s(G, "sin foto de lista pero con grande", not p and bool(g)); s(G, "de lista y grande, el mismo fichero", bool(p) and p == g)
    for o in ("copia propia", "Cover Art Archive", "Deezer", "Bandcamp", "otro servidor (la web no la pide)", "sin foto"): s(G, "grande: " + o, origen(g) == o)
    mbid = re.search(r"pa:\d{4}/([0-9a-f-]{36})$", p or ""); s(G, "copia propia con original de 1.200 (dirección en los datos)", op == "copia propia" and bool(nit)); s(G, "copia propia con original deducido del nombre", op == "copia propia" and not nit and bool(mbid)); s(G, "copia propia sin original conocido", op == "copia propia" and not nit and not mbid)
    s(G, "con foto de respaldo (portada_alt)", bool(alt)); s(G, "con color medio (tono)", bool(r.get("tono"))); s(G, "con foto y sin tono", bool(p) and not r.get("tono"))
    G = "Críticas y nota"
    s(G, "sin ninguna crítica", not res); s(G, "1 crítica", len(res) == 1); s(G, "2 a 7", 2 <= len(res) <= 7); s(G, "8 o más (se pliega)", len(res) >= 8); s(G, "20 o más", len(res) >= 20)
    s(G, "con críticas y ninguna con nota", bool(res) and not notas); s(G, "3 notas o más (sale el filtro y el reparto)", len(notas) >= 3); s(G, "con nota media", r.get("nota") is not None); s(G, "crítica sin dirección", any(not z.get("url") for z in res)); s(G, "crítica sin fecha", any(not z.get("fecha") for z in res)); s(G, "crítica solo impresa", any("Print edition only" in (z.get("frase") or "") for z in res)); s(G, "frase destacada en la cabecera (cita)", bool((r.get("cita") or f.get("cita") or {}).get("f")))
    G = "Canciones"
    s(G, "con canciones en su fichero", bool(can)); s(G, "sin canciones, se piden a Deezer", not can and bool(f.get("deezer_id") and f.get("pistas"))); s(G, "sin canciones ni manera de pedirlas", not can and not (f.get("deezer_id") and f.get("pistas")))
    n = len(can) or f.get("pistas") or 0; s(G, "50 canciones o más", n >= 50); s(G, "100 canciones o más", n >= 100); s(G, "alguna sin duración", bool(can) and any(not c.get("s") for c in can)); s(G, "con «más escuchada»", sum((c.get("r") or 0) > 0 for c in can) >= 4); pistasDato[bool(can)] += 1
    G = "Datos del disco"; t, a, fe = r.get("titulo", ""), r.get("artista", ""), r.get("fecha") or ""
    s(G, "sin fecha", not fe); s(G, "fecha aproximada", r.get("fecha_exacta") is False or f.get("fecha_exacta") is False); s(G, "aún no ha salido", fe > HOY); s(G, "aún no ha salido y ya tiene críticas", fe > HOY and bool(res))
    s(G, "sin sello", not r.get("sello")); s(G, "sin país", not r.get("pais")); s(G, "sin subgénero", not r.get("subgeneros")); s(G, "sin subgénero ni familia", not r.get("subgeneros") and not r.get("familias")); s(G, "4 subgéneros o más", len(r.get("subgeneros") or []) >= 4)
    s(G, "título de más de 60 letras", len(t) > 60); s(G, "título de más de 100 letras", len(t) > 100); s(G, "artista de más de 40 letras", len(a) > 40); s(G, "palabra de más de 20 letras en el título", any(len(z) > 20 for z in t.split())); s(G, "título o artista en otro alfabeto", noLatino(t + a)); s(G, "título igual que el artista", t.lower() == a.lower())
    s(G, "varios artistas en el nombre (, & feat with x)", bool(re.search(r"(,| & | feat\.? | with | x | / | \+ )", a, re.I))); s(G, "«Various Artists»", a.lower().startswith("various"))
    s(G, "en listas de fin de año", bool(r.get("listas") or f.get("listas"))); s(G, "en más de 6 listas (se pliega)", len(r.get("listas") or f.get("listas") or []) > 6); s(G, "con resumen de la prensa (dicen)", bool(f.get("dicen"))); s(G, "con créditos", bool(f.get("creditos"))); s(G, "con etiquetas", bool(f.get("etiquetas"))); s(G, "destacado", bool(r.get("destacado"))); s(G, "con oyentes", bool(f.get("oyentes") or r.get("oyentes"))); s(G, "con puesto del año", bool(f.get("puesto_anio")))
    s(G, "confianza baja", f.get("confianza") == "baja"); s(G, "idioma sin comprobar", not f.get("idioma")); s(G, "sin ninguna fuente", not f.get("fuentes"))
    G = "Enlaces"; en = f.get("enlaces") or {}; oir = set(en) & {"tidal", "spotify", "apple", "deezer", "youtube"}
    s(G, "ningún enlace de ningún tipo", not en); s(G, "sin enlace directo para escuchar", not oir); s(G, "con enlace directo a Tidal", "tidal" in en); s(G, "sin enlace a Tidal pero con disco en Deezer (song.link)", "tidal" not in en and bool(f.get("deezer_id"))); s(G, "sin Tidal ni Deezer (solo búsqueda)", "tidal" not in en and not f.get("deezer_id")); s(G, "con Bandcamp o Qobuz (comprar)", bool({"bandcamp", "qobuz"} & set(en))); s(G, "con Wikipedia", "wikipedia" in en)
    G = "Otros discos"; m, pa = x.get("m") or [], x.get("p") or []
    s(G, "sin «Más de este artista»", not m); s(G, "más de 12 del mismo artista", len(m) > 12); s(G, "sin parecidos", not pa); s(G, "ni parecidos ni más del artista", not m and not pa)
    G = "Ficha casi vacía"; s(G, "sin foto, sin críticas y sin canciones", not p and not res and not can)
tam.sort(); q = lambda l, a: l[min(len(l) - 1, int(len(l) * a))]
print("peso del fichero de un disco (bytes): mediana", q(tam, .5), "· 9 de cada 10 por debajo de", q(tam, .9), "· el mayor", tam[-1]); print("tipos", tipos.most_common(20)); print("campos", campos.most_common(80))

pesa, tiposA, camposA, nDisc, fans = [], collections.Counter(), collections.Counter(), [], 0
for fn in sorted(os.listdir(os.path.join(D, "artistas"))):
    ruta = os.path.join(D, "artistas", fn); pesa.append(os.path.getsize(ruta)); x = json.load(open(ruta, encoding="utf-8")); i, hs, d = fn[:-5], x.get("artistas") or [], x.get("d") or []
    camposA.update(list(x)); [camposA.update("a." + k for k in h) for h in hs]; u = hs[0] if len(hs) == 1 else None; dz = (u or {}).get("dz") if u else None if hs else x.get("dz")
    w = max([h.get("lb") or 0 for h in hs] or [0]) + len(d)
    def s(g_, c_, v): si(g_, c_, v, i, w)
    G = "Quién es"
    s(G, "sin ficha de MusicBrainz", not hs); s(G, "uno solo", len(hs) == 1); s(G, "homónimos (2 o más)", len(hs) > 1); s(G, "homónimos (4 o más)", len(hs) > 3); s(G, "nombre en otro alfabeto", noLatino(x.get("nombre") or "")); s(G, "nombre sin ninguna letra latina (clave u-…)", re.fullmatch(r"u-[0-9a-f]{16}", i) is not None); s(G, "nombre de más de 40 letras", len(x.get("nombre") or "") > 40)
    G = "Foto del artista (uno solo o sin ficha)"
    if len(hs) < 2:
        fd, co = dz and dz.get("foto"), (u or {}).get("commons"); hay = any(z.get("portada") for z in d)
        s(G, "de Deezer", bool(fd)); s(G, "Deezer sin decir cuál (se pide por su API, 1 s más)", bool(dz) and "foto" not in dz); s(G, "de Wikimedia Commons", not fd and bool(co) and not (dz and "foto" not in dz)); s(G, "portada de su último disco", not fd and not co and hay and not (dz and "foto" not in dz)); s(G, "nada: su inicial", not fd and not co and not hay and not (dz and "foto" not in dz))
    G = "Partes de su página"; A = u or {}
    if len(hs) == 1:
        ds = A.get("discografia") or []; nDisc.append(len(ds)); tiposA[A.get("tipo") or "sin tipo"] += 1
        s(G, "con biografía", bool(A.get("bio"))); s(G, "sin biografía, alias ni género (sin «Sobre»)", not (A.get("bio") or A.get("alias") or A.get("genero"))); s(G, "con miembros", bool(A.get("miembros"))); s(G, "más de 9 miembros (se pliega)", len(A.get("miembros") or []) > 9); s(G, "miembro de otros grupos", bool(A.get("miembro_de"))); s(G, "con colaboraciones", bool(A.get("colaboraciones"))); s(G, "sin país, ciudad ni año", not (A.get("pais") or A.get("ciudad") or A.get("inicio"))); s(G, "terminado o fallecido", bool(A.get("fin") or A.get("disuelto"))); s(G, "con web o redes", bool(A.get("enlaces")))
        s(G, "discografía vacía", not ds); s(G, "discografía de 1", len(ds) == 1); s(G, "discografía de 100 o más", len(ds) >= 100); s(G, "discografía de 500 o más", len(ds) >= 500); s(G, "todos sus discos son nuestros (sin botón de discografía)", bool(ds) and all(z.get("id") for z in ds)); s(G, "pendiente de consultar", bool(A.get("pendiente"))); s(G, "sin Deezer (sin «Canciones»)", not dz)
    s(G, "con artistas parecidos", bool(x.get("parecidos"))); s(G, "parecidos, alguno sin foto", any(not z.get("foto") for z in x.get("parecidos") or []))
    G = "Discos nuestros"; s(G, "ninguno", not d); s(G, "1", len(d) == 1); s(G, "2 a 5", 2 <= len(d) <= 5); s(G, "6 o más (sale «ordenar»)", len(d) >= 6); s(G, "20 o más", len(d) >= 20); s(G, "con alguno que aún no ha salido", any((z.get("fecha") or "") > HOY for z in d)); s(G, "ninguno con portada", bool(d) and not any(z.get("portada") for z in d)); s(G, "ninguno con nota", bool(d) and not any(z.get("nota") is not None for z in d))
pesa.sort(); nDisc.sort(); print("ficheros de artista", len(pesa), "· peso: mediana", q(pesa, .5), "· 9 de cada 10 por debajo de", q(pesa, .9), "· el mayor", pesa[-1], "· discografía: mediana", q(nDisc, .5), "mayor", nDisc[-1]); print("tipos", tiposA.most_common()); print("campos", camposA.most_common(60))
g0 = ""
for (g, c), (n, ej, _) in CASOS.items():
    if g != g0: print("\n## " + g); g0 = g
    print(f"{n:6}  {c}  ·  {ej or '—'}")
