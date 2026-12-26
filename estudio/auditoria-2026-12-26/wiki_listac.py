import sys,os,json,re,collections
sys.path.insert(0,'/home/user/novedades-discos/estudio/auditoria-2026-12-26'); os.chdir('/tmp/claude-0/s/053082893942/scratchpad/aud616/g')
from disenos import *
ds=discos(); RC=['rock','metal','punk','folk','country','blues','pop','electronic']
X=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,3,fijos_usuario(),True)
JL=json.load(open('/tmp/claude-0/s/053082893942/scratchpad/juez_lista.json')); por={d['id']:d for d in ds}
LO=set(json.load(open('/tmp/claude-0/s/053082893942/scratchpad/gen/lote.json')))
use=collections.Counter(); nada=collections.Counter(); J={}
def terms(g): return [x.strip() for x in re.split(r'[,/·•\n]',g) if x.strip()]
def cats(ts):
    s=set();f=set();a=0
    for x in ts:
        gs=X.g(x)
        for g in gs[:1] if gs else []:
            c,fa,aj=X.cat(g)
            if c: s.add(c); f.add(fa)
            elif fa: f.add(fa)
            a+=bool(aj)
    return s,f,a
for a,t,art,g,i in JL:
    for x in terms(g):
        s,f,aj=cats([x]); use['sub' if s else 'familia' if f else 'ajeno' if aj else 'nada']+=1
        if not s and not f and not aj: nada[x.lower()]+=1
    J[i]=(cats(terms(g)),g)
n=sum(use.values()); print('lista nueva, usos del juez:',{k:f'{v/n:.0%}' for k,v in use.items()}); print(nada.most_common(25))
def mide(P,ids):
    h=r=p=fx=np=mal=0
    for i in ids:
        js,jf,_=J[i][0]; ps=set(P(i)); pf={X.fam(c) for c in ps}
        h+=bool(ps&js); r+=len(ps&js)/len(js)
        if ps: np+=1; p+=len(ps&js)/len(ps); fx+=len(pf-jf)/len(pf); mal+=not(pf&jf)
    n=len(ids); P_,R_=p/np,r/n; return f'n {n} con sub {np/n:.0%} · acierta alguno {h/n:.0%} · recall {R_:.0%} · precision {P_:.0%} · F1 {2*P_*R_/(P_+R_):.0%} · familias de más {fx/np:.0%} · familia del todo mal {mal/np:.0%}'
def limpio(i):
    g=J[i][1]; w={g}|{x.strip() for x in re.split(r'[,/]',g)}; return [(e,o) for e,o in por[i]['et'] if e not in w and o!='deezer']
ids=[i for i in J if J[i][0][0] and i in por]; R={i:X.clasifica(limpio(i))[0] for i in ids}
print('todos ',mide(lambda i:R[i],ids)); print('los 100',mide(lambda i:R[i],[i for i in ids if i in LO])); print('los de 100, 2 como mucho',mide(lambda i:R[i][:2],[i for i in ids if i in LO]))
L=json.load(open('/tmp/claude-0/s/053082893942/scratchpad/gen/lote.json')); C={}
for l in open('/tmp/claude-0/s/053082893942/scratchpad/gen/claude100.txt'):
    k,g=l.strip().split(' ',1); C[L[int(k)-1]]=list(cats(g.split(', '))[0])
print('Claude 100',mide(lambda i:C[i],[i for i in ids if i in LO]))
