from arbol import *
ds=discos(); own=Counter(); con=Counter(); y=defaultdict(Counter); lin=Counter()
for d in ds:
    p=Counter()
    for e,o in d['et']:
        for g in gen(e): p[g]+=W[o]
    d['mb']=p
    for g in p:
        own[g]+=1; y[g][d['f'][:4]]+=1
    for g in {x for g in p for x in anc(g)|{g}}: con[g]+=1
print('discos con género de MB',sum(bool(d['mb']) for d in ds),'géneros usados',len(own))
for u in (5,10,20,50,100): print('géneros con >=',u,'discos en 2025 y en 2026 (etiqueta directa):',sum(min(y[g]['2025'],y[g]['2026'])>=u for g in y))
R=[g for g in con if not P[g]]
print('RAÍCES'); print([(g,con[g],round(100*con[g]/len(ds),1)) for g in sorted(R,key=lambda g:-con[g])[:45]])
def show(g,n=0,mn=60):
    for h in sorted(H[g],key=lambda h:-con[h]):
        if con[h]>=mn: print('  '*n+f'- {h}: {con[h]} ({own[h]} directos)'); show(h,n+1,mn)
for r in ('rock','metal','punk','pop','folk','country','blues','electronic','singer-songwriter','industrial','experimental','ambient','jazz','hip hop','r&b','soul'): print(f'# {r} {con[r]} ({own[r]})'); show(r)
