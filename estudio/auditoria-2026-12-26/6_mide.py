from disenos import *
import pickle
ds=discos(); I={d['id']:d for d in ds}; O=json.load(open(S+'lab/oro.json')); O3=json.load(open(S+'lab/oro3.json')); t,sub=tax()
O=[(o['id'],o['oro']) for o in O if o['id'] in I]; O3=[(k,[x for x in v if x in sub]) for k,v in O3.items() if k in I]; O3=[x for x in O3 if x[1]]
print('referencia',len(O),'a ciegas',len(O3))
RC=['rock','metal','punk','folk','country','blues','pop','electronic']
tA,ren=corregida(); import yaml
D_={'Hoy (54, clasificador de hoy)':Nuestra(t),'A lista corregida':Nuestra(tA,ren)}
for U in (50,100): D_[f'B árbol tal cual, corte {U}/año']=Arbol(ds,U)
D_['C 3 % sin más']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3)
D_['C FINAL 3 % + hoy + grafías']=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3,fijos_usuario(),True)
random.seed(7)
def trad(X):
    """cada subgénero de hoy -> categorías del diseño X (por sus nombres y alias, sin ver los discos)"""
    T={}
    for s,sd in sub.items():
        al=[s.replace('-',' ')]+sd['alias']; r=set()
        if isinstance(X,Nuestra):
            for a in al:
                r|=set(X.tax.alias.get(X.K.normalizar(a),()))
        else:
            for a in al:
                for g in gen(a):
                    c=X.cat(g)[0]
                    if c: r.add(c)
        T[s]=r
    return T
print(f"{'diseño':34s} cat  >=10 | sub%  fam%  nada% ajeno% | máx cat%  máx fam% nº/disco | ORO: resuelve, algo bien, precisión, completo, prec. descontado azar | CIEGA: igual")
RES={}
for k,X in D_.items():
    R={d['id']:X.clasifica(d['et'],d['desc']) for d in ds}; RES[k]=R
    c=Counter(x for r in R.values() for x in r[0]); y=defaultdict(Counter); f=Counter()
    for d in ds:
        for x in R[d['id']][0]: y[x][d['f'][:4]]+=1
        for x in R[d['id']][1]: f[x]+=1
    n=len(ds); T=trad(X)
    def ev(O):
        L=[(ora,R[i][0]) for i,ora in O]; res=[(ora,p) for ora,p in L if p]
        # solo cuenta lo que el diseño puede expresar
        def pr(res):
            ok=sum(any(x in T[g] for g in ora) for ora,p in res for x in p); tot=sum(len(p) for _,p in res); return ok/tot
        alg=sum(any(x in T[g] for g in ora for x in p) for ora,p in res)/len(res); comp=sum(bool(set(p)&T[g]) for ora,p in res for g in ora)/sum(len(ora) for ora,_ in res)
        a=pr(res); az=0
        for _ in range(30):
            ps=[p for _,p in res]; random.shuffle(ps); az+=pr([(ora,p) for (ora,_),p in zip(res,ps)])/30
        return f"{100*len(res)/len(O):.0f} {100*alg:.0f} {100*a:.1f} {100*comp:.0f} {100*(a-az)/(1-az):.1f}"
    m,mf=c.most_common(1)[0],f.most_common(1)[0]
    print(f"{k:34s} {len(c):3d} {sum(min(v['2025'],v['2026'])>=10 for v in y.values()):4d} | {100*sum(bool(r[0]) for r in R.values())/n:5.1f} {100*sum(bool(r[0] or r[1]) for r in R.values())/n:5.1f} {100*sum(not r[0] and not r[1] and not r[2] for r in R.values())/n:5.1f} {100*sum(r[2]=='ajeno' for r in R.values())/n:5.1f} | {m[0]} {100*m[1]/n:.1f}  {mf[0]} {100*mf[1]/n:.1f} ({len(f)} fam) {sum(len(r[0]) for r in R.values())/max(1,sum(bool(r[0]) for r in R.values())):.2f} | {ev(O)} | {ev(O3)}",flush=True)
pickle.dump({k:v for k,v in RES.items()},open('/tmp/claude-0/s/053082893942/scratchpad/aud616/g/res.pkl','wb'))
