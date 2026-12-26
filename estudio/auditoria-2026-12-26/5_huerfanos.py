"""Géneros sin padre en MusicBrainz: ¿con qué familia grande conviven en nuestros discos? (fuera el propio género)"""
from arbol import *
ds=discos(); GR=['rock','metal','punk','folk','country','blues','pop','electronic','jazz','hip hop','r&b','soul','classical','reggae','funk']
own=Counter(); co=defaultdict(Counter); base=Counter()
for d in ds:
    gs={g for e,_ in d['et'] for g in gen(e)}; fs=set()
    for g in gs: fs|={r for r in GR if r in anc(g)|{g}}
    for f in fs: base[f]+=1
    for g in gs:
        own[g]+=1
        for r in GR:
            if any(r in anc(h)|{h} for h in gs if h!=g and h not in desc(g)): co[g][r]+=1
dg=discogs(); dgk={pega(k):sorted(v) for k,v in dg.items()}; bN,bP=beets(); bk={pega(k):k for k in bN}
for g,n in own.most_common():
    if n<20: break
    if not P[g] and g not in GR or len(P[g])>1:
        c=co[g]; print(f"{g:24s} {n:5d} padres={sorted(P[g])} convive: "+', '.join(f'{r} {100*v/n:.0f}%(x{v/n/(base[r]/len(ds)):.1f})' for r,v in c.most_common(4)),'| Discogs',dgk.get(pega(g)),'| Wikipedia',sorted(bP.get(bk.get(pega(g)),[])))
