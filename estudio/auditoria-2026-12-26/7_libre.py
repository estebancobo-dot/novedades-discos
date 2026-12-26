"""Referencia libre: 203 discos etiquetados por Claude con palabras normales, sin lista delante, a partir de la frase de la reseña; y acuerdo entre fuentes (no necesita referencia)."""
from disenos import *
import pickle
RES=pickle.load(open(S+'aud616/g/res.pkl','rb')); ids=json.load(open(S+'lab/ciego3.json')); ds=discos(); t,sub=tax(); tA,ren=corregida()
ref={}
for l in open(S+'aud616/g/libre.txt'):
    n,r=l.strip().split(' ',1); ref[ids[int(n)]]=[x.strip() for x in r.split(',')]
RC=['rock','metal','punk','folk','country','blues','pop','electronic']; random.seed(3)
D_={'Hoy (54, clasificador de hoy)':Nuestra(t),'A lista corregida':Nuestra(tA,ren)}
for U in (50,100): D_[f'B árbol tal cual, corte {U}/año']=Arbol(ds,U)
D_['C 3 % sin más']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3)
D_['C FINAL 3 % + hoy + grafías']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3,fijos_usuario(),True)
def nom(X,e):
    if isinstance(X,Nuestra): return set(X.tax.alias.get(X.K.normalizar(e),()))
    return {c for g in gen(e) for c in [X.cat(g)[0]] if c}
def famnom(X,e):
    if isinstance(X,Nuestra):
        n=X.K.normalizar(e); return {X.tax.sub[s]['familia'] for s in X.tax.alias.get(n,())}|({X.tax.genericas[n]} if n in X.tax.genericas else set())
    return {f for g in gen(e) for f in [X.cat(g)[1]] if f}
A=[d for d in ds if len({o for _,o in d['et'] if o=='fuente'})and any(o.startswith('musicbrainz') for _,o in d['et'])]
random.shuffle(A); A=A[:1500]
print('discos con referencia libre',len(ref),'· pares revista/MusicBrainz',len(A))
print('diseño | etiquetas libres que sabe nombrar % | discos resueltos % | algo bien % | precisión % (descontado azar) | completo sobre TODAS las etiquetas libres % | F1 | familia bien % || acuerdo revista-MusicBrainz: pares con género en las dos, coincide algo %, descontado azar %')
for k,X in D_.items():
    R=RES[k]; L=[(d,[nom(X,e) for e in ls],R[d][0]) for d,ls in ref.items() if d in R]
    tot=sum(len(x[1]) for x in L); sabe=sum(bool(s) for x in L for s in x[1]); res=[x for x in L if x[2]]
    def pr(z): return sum(any(c in s for s in ss) for ss,p in z for c in p)/sum(len(p) for _,p in z)
    z=[(ss,p) for _,ss,p in res]; a=pr(z); az=0
    for _ in range(30):
        q=[p for _,p in z]; random.shuffle(q); az+=pr([(s,p) for (s,_),p in zip(z,q)])/30
    alg=sum(any(c in s for s in ss for c in p) for ss,p in z)/len(z); comp=sum(bool(s&set(p)) for _,ss,p in L for s in ss)/tot
    fa=[(set().union(*[famnom(X,e) for e in ref[d]]),set(R[d][1])) for d,_,_ in L]; fb=sum(bool(x&y) for x,y in fa)/len(fa)
    B2=[]
    for d in A:
        r1=X.clasifica([x for x in d['et'] if x[1]=='fuente'])[0]; r2=X.clasifica([x for x in d['et'] if x[1].startswith('musicbrainz')])[0]
        if r1 and r2: B2.append((set(r1),set(r2)))
    ac=sum(bool(x&y) for x,y in B2)/len(B2); ca=0
    for _ in range(10):
        q=[y for _,y in B2]; random.shuffle(q); ca+=sum(bool(x&y) for (x,_),y in zip(B2,q))/len(B2)/10
    print(f"{k:34s} {100*sabe/tot:.0f} | {100*len(res)/len(L):.0f} | {100*alg:.0f} | {100*a:.1f} ({100*(a-az)/(1-az):.1f}) | {100*comp:.1f} | {200*a*comp/(a+comp):.1f} | {100*fb:.0f} || {len(B2)} {100*ac:.0f} {100*(ac-ca)/(1-ca):.0f}",flush=True)
