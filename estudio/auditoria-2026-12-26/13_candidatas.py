"""Cada candidata usada sola, sin alias a mano: discos con género y a qué nivel, géneros con 10 discos en 2025 y en 2026, y concentración."""
from arbol import *
ds=discos(); dg=discogs(); bN,bP=beets()
f=list(csv.DictReader(open(B+'fma/genres.csv'))); fi={r['genre_id']:r['title'] for r in f}; fP={r['title']:({fi[r['parent']]} if r['parent'] in fi else set()) for r in f}
q=list(csv.DictReader(open(B+'ss/t.csv'))); qi={r['genre_id']:r['name'] for r in q}; qP=defaultdict(set)
for r in q: qP[r['name']]|={qi[r['parent_genre_id']]} if r['parent_genre_id'] in qi else set()
gd={g for p in dg.values() for g in p}; dP={**{s:set(p) for s,p in dg.items()},**{g:set() for g in gd}}
t,sub=tax(); nP={s.replace('-',' '):{'fam '+d['fam']} for s,d in sub.items()}; nP.update({'fam '+d['fam']:set() for d in sub.values()})
C={'MusicBrainz':dict(P)|{g:P[g] for g in G},'Discogs (lista publicada)':dP,'Wikipedia (beets)':{n:bP.get(n,set()) for n in bN},'FMA':fP,'SoundStock':dict(qP),'La nuestra (solo nombres)':nP}
for k,PP in C.items():
    vv={}
    for g in sorted(PP,key=str): vv.setdefault(pega(g),g)
    if k=='MusicBrainz':
        for a,b in V.items(): vv.setdefault(a,b)
    if 'nuestra' in k:
        for fa,fd in t['familias'].items():
            for x in fd.get('genericas',[]): vv.setdefault(pega(x),'fam '+fa)
    vv.pop('',None)
    def niv(g,v=0): return 0 if not PP.get(g) or v>9 else 1+max(niv(p,v+1) for p in PP[g] if p in PP or 1)
    def raices(g):
        s={g}; o=set(); v=0
        while s and v<10:
            n=set(); v+=1
            for x in s:
                if PP.get(x): n|=set(PP[x])
                else: o.add(x)
            s=n
        return o
    N=Counter(); y=defaultdict(Counter); R=Counter(); cu=Counter(); mx=max(niv(g) for g in PP)
    for d in ds:
        gs=set()
        for e,_ in d['et']:
            z=pega(e)
            if z in vv: gs.add(vv[z])
            else: gs|={vv[pega(p)] for p in TROC.split(e) if pega(p) in vv}
        cu['alguno']+=bool(gs); m=max([niv(g) for g in gs],default=-1); cu[m]+=1
        for g in gs: N[g]+=1; y[g][d['f'][:4]]+=1
        for r in set().union(*[raices(g) for g in gs]) if gs else (): R[r]+=1
    n=len(ds); print(f"{k}: géneros {len(PP)}, padres {sum(bool(v) for v in PP.values())}, niveles {mx+1}, raíces {sum(not v for v in PP.values())} | discos con género {100*cu['alguno']/n:.1f} %, solo de nivel 1 {100*cu[0]/n:.1f}, nivel 2 {100*cu[1]/n:.1f}, 3 o más {100*sum(v for a,v in cu.items() if isinstance(a,int) and a>=2)/n:.1f} | con >=10 en 2025 y 2026: {sum(min(c['2025'],c['2026'])>=10 for c in y.values())} | raíz mayor {R.most_common(3)} | género mayor {N.most_common(3)}",flush=True)
