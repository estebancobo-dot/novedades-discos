from wiki_medir import *
import numpy as np, math
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
FU=['fuente','musicbrainz_top','musicbrainz','discogs','wikidata','theaudiodb','descripcion']
fams=list(T['familias'])
prior=collections.Counter(s for d in D.values() for s in {e['subgenero'] for e in d.get('evidencia') or [] if e.get('subgenero') and e['fuente']!='deezer'}); ND=len(D)
co=collections.Counter()
for k,d in D.items():
    if k in J: continue
    s=sorted({e['subgenero'] for e in d.get('evidencia') or [] if e.get('subgenero') and e['fuente'] in('musicbrainz','musicbrainz_top')})
    for a in s:
        for b in s:
            if a!=b: co[a,b]+=1
def filas(i):
    E=ev(i); c=collections.defaultdict(list)
    for n,e in enumerate(E):
        if e.get('subgenero'): c[e['subgenero']].append((n,e))
    fam=collections.Counter(e.get('familia') or SUBF.get(e.get('subgenero')) for e in E)
    mb=[N(x) for x in (D[i].get('etiquetas_musicbrainz_bandcamp') or []) if x!=GEN_[i]]
    W=collections.Counter({s:sum(e.get('peso') or 1 for _,e in v) for s,v in c.items()}); m=max(W.values(),default=1); R=[]
    for s,v in c.items():
        nom={N(e['etiqueta']) for _,e in v}; ex=N(s.replace('-',' ')) in nom
        pos=min([mb.index(x) for x in nom if x in mb] or [9])
        otros=[o for o in c if o!=s]; afin=np.mean([math.log1p(co[o,s]/max(1,prior[o])*100) for o in otros]) if otros else 1.5
        R.append((s,[sum(e['fuente']==f for _,e in v) for f in FU]+[len({e['fuente'] for _,e in v}),W[s],W[s]/m,sorted(W.values(),reverse=True).index(W[s]),len(c),pos,len(mb),ex,sum(e.get('via')=='mapeo' for _,e in v),math.log(prior[s]+1),afin,fam[SUBF[s]]/max(1,sum(fam.values())),len([o for o in c if SUBF[o]==SUBF[s]])]))
    return R
X=[];Y=[];Gp=[];S=[]
for i in con:
    js,_=aj(i)
    for s,x in filas(i): X.append(x);Y.append(s in js);Gp.append(i);S.append(s)
X=np.array(X,float);Y=np.array(Y); rng=np.random.RandomState(0); fold={i:k%10 for k,i in enumerate(rng.permutation(con))}; F=np.array([fold[g] for g in Gp]); print(X.shape,Y.mean())
from sklearn.pipeline import make_pipeline; from sklearn.preprocessing import StandardScaler
for nom,mk in {'logistica':lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.3,max_iter=500)),'bosque':lambda:RandomForestClassifier(400,min_samples_leaf=8,random_state=0,n_jobs=4),'boosting':lambda:HistGradientBoostingClassifier(max_iter=120,learning_rate=.05,max_leaf_nodes=8,min_samples_leaf=20)}.items():
    p=np.zeros(len(Y))
    for k in range(10): p[F==k]=mk().fit(X[F!=k],Y[F!=k]).predict_proba(X[F==k])[:,1]
    P=collections.defaultdict(list)
    for g,s,q in zip(Gp,S,p): P[g].append((q,s))
    for u,mx in((.35,3),(.45,3),(.5,3)):
        def f(i):
            z=sorted(P[i],reverse=True); return [s for q,s in z[:mx] if q>=u] or [s for q,s in z[:1]]
        print(f'{nom:9} {u}',mide(f,con)); 
    L=json.load(open('/tmp/claude-0/s/053082893942/scratchpad/gen/lote.json')); print('   en los 100:',mide(f,L))
print('reglas    ',mide(vot(('deezer',)),con)); 
