from disenos import *
import pickle
ds=discos(); RC=['rock','metal','punk','folk','country','blues','pop','electronic']; X=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,float(sys.argv[1]))
print({k:round(v) for k,v in X.umbral.items() if k in X.ramas|set(X.abiertas)},len(X.shown))
n=Counter(); fam=Counter(); aj=[]; R={}
for d in ds:
    r=X.clasifica(d['et']); R[d['id']]=r
    for c in r[0]: n[c]+=1
    for f in r[1]: fam[f]+=1
    if r[2]: aj.append(d)
print(len(aj),fam)
T=defaultdict(list)
for g in X.shown: T[X.fam(g)].append(g)
for f in T: print('##',f,fam[f],'·',', '.join(f'{g} {n[g]}' for g in sorted(T[f],key=lambda g:-n[g])))
print('huérfanos',{g:X.padre(g) for g in X.own if not P[g] and X.own[g]>=40})
print('géneros >=75/año fuera',sorted([(X.anual[g],g,X.fam(g)) for g in X.anual if X.anual[g]>=75 and g not in X.shown],reverse=True))
c=Counter(g for d in aj for e,_ in d['et'] for g in X.g(e)); print(c.most_common(40)); print('hoy de esos ajenos',Counter(s for d in aj for s in d['subs']).most_common(15),sum(not d['subs'] for d in aj))
random.seed(1)
for d in random.sample(aj,14): print(d['a'],'—',d['t'],[e for e,_ in d['et']][:9],'hoy',d['subs'])
