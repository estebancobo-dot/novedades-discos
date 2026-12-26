"""Acierto jerárquico (cada género cuenta con sus padres en MusicBrainz): mide cuánto dice bien cada diseño aunque uno sea más fino que otro.
Lo nuestro compuesto («Heavy y power metal») se puntúa con la pieza de su nombre que MEJOR encaja: lo favorece."""
from disenos import *
import pickle
RC=['rock','metal','punk','folk','country','blues','pop','electronic']
ds=discos(); I={d['id']:d for d in ds}; t,sub=tax(); tA,ren=corregida()
ids=json.load(open(S+'lab/ciego3.json')); ref={}
for l in open(S+'aud616/g/libre.txt'):
    n,r=l.strip().split(' ',1); ref[ids[int(n)]]=[x.strip() for x in r.split(',')]
faltan=Counter(e for r in ref.values() for e in r if not gen(e)); print('etiquetas libres que MB no conoce',faltan)
cl=lambda gs:set().union(*[set(anc(g))|{g} for g in gs]) if gs else set()
REF={d:cl([g for e in r for g in gen(e)]) for d,r in ref.items() if d in I}
PZ={'contemporary-folk':['folk'],'indie-folk':['indie folk','folk pop'],'doom-metal':['doom metal','sludge metal','stoner metal'],'psychedelic-rock':['psychedelic rock','space rock','krautrock'],'experimental-rock':['art rock','noise rock','experimental rock'],'symphonic-metal':['symphonic metal','gothic metal','folk metal'],
 'classic-hard-rock':['hard rock'],'modern-hard-rock':['hard rock'],'hard-rock':['hard rock'],'soul-blues':['soul blues','r&b'],'pop-rock':['pop rock','power pop'],'glam-sleaze':['glam rock','sleaze rock','glam metal'],'electronica':['electronica','downtempo'],'goth-rock':['gothic rock','deathrock'],'hardcore':['hardcore punk'],'outlaw-country':['outlaw country','red dirt'],'country-pop':['contemporary country','country pop'],'thrash':['thrash metal','groove metal'],'singer-songwriter':['singer-songwriter'],'aor':['aor'],'darkwave':['dark wave','coldwave'],'ebm':['ebm','industrial']}
FG={'country':['country'],'folk':['folk'],'blues':['blues'],'hardrock':['hard rock'],'metal':['metal'],'rock':['rock'],'punkgarage':['punk','garage rock'],'indiepop':['indie rock','indie pop'],'synthdark':['synthwave','dark wave','electronic']}
def piezas(X,c,sd):
    if c in PZ: return PZ[c]
    r=[g for p in [c.replace('-',' ')]+re.split(r' & |, | y ',sd.get('nombre_en',sd['nombre'])) for g in gen(p)]
    return r or [c.replace('-',' ')]
def pred(X,r,C):
    s=set()
    if isinstance(X,Nuestra):
        if r[2]: return s
        op=[piezas(X,c,next(g[c] for f in X.tax.datos['familias'].values() for g in f['grupos'].values() if c in g)) for c in r[0]] or [FG[f] for f in r[1]]
        if r[0]: op+=[FG[f] for f in r[1]]
        for o in op:
            b=max([cl([g]) for g in o if g in G],key=lambda z:(len(z&C)/len(z),len(z)),default=set()); s|=b
        return s
    return cl(r[0]+r[1])
D_={'Hoy (54)':Nuestra(t),'A corregida (71)':Nuestra(tA,ren)}
for U in (10,50,100): D_[f'B corte {U}/año']=Arbol(ds,U)
for p in (2,3,4): D_[f'C {p} %']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,p)
D_['C 3 % + ya aprobados']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3,fijos_usuario())
D_['C FINAL: 3 % + nombres de hoy + grafías']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3,fijos_usuario(),True)
D_['C 2 % + nombres de hoy + grafías']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,2,fijos_usuario(),True)
D_['C 5 % + nombres de hoy + grafías']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,5,fijos_usuario(),True)
def f1(L):
    i=sum(a for a,_,_ in L); p=sum(b for _,b,_ in L); c=sum(c for *_,c in L); P_,R_=i/p,i/c; return P_,R_,2*P_*R_/(P_+R_)
Z={}
for k,X in D_.items():
    L=[]
    for d,C in REF.items():
        p=pred(X,X.clasifica(I[d]['et'],I[d]['desc']),C); L.append((len(p&C),len(p),len(C)))
    Z[k]=L
DENTRO=[i for i,C in enumerate(REF.values()) if C&(set(RC)|{'alternative rock','ambient','industrial','dark wave','singer-songwriter','americana','experimental','drone','dark ambient'})]
random.seed(5); n=len(REF); B=[[random.randrange(n) for _ in range(n)] for _ in range(1500)]
h=[f1([Z['Hoy (54)'][i] for i in b])[2] for b in B]
print('referencia libre',n,'| precisión, cobertura, F1 jerárquicas | diferencia de F1 con hoy (95 %)')
for k,L in Z.items():
    a=f1(L); q=sorted(f1([L[i] for i in b])[2]-x for b,x in zip(B,h)); print(f"{k:24s} {100*a[0]:.1f} {100*a[1]:.1f} {100*a[2]:.1f} | {100*(a[2]-f1(Z['Hoy (54)'])[2]):+.1f} ({100*q[37]:+.1f} a {100*q[1462]:+.1f}) | solo los {len(DENTRO)} de nuestros géneros: {100*f1([L[i] for i in DENTRO])[2]:.1f}",flush=True)
