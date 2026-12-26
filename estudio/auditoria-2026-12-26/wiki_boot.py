from wiki_medir import *
import random
S_='/tmp/claude-0/s/053082893942/scratchpad/gen/'; L=json.load(open(S_+'lote.json')); C={}
for l in open(S_+'claude100.txt'):
    k,g=l.strip().split(' ',1); C[L[int(k)-1]]=list(dict.fromkeys(AL[N(x)] for x in g.split(', ') if N(x) in AL))
Rg={i:vot(('deezer',))(i) for i in con}
def f1(P,ids):
    r=p=np=0
    for i in ids:
        js,_=aj(i); ps=set(P[i]); r+=len(ps&js)/len(js)
        if ps: np+=1; p+=len(ps&js)/len(ps)
    a,b=p/np,r/len(ids); return 2*a*b/(a+b)
random.seed(1); d=sorted(f1(C,b)-f1(Rg,b) for b in ([random.choice(L) for _ in L] for _ in range(2000))); print('ventaja de Claude: %.0f puntos, entre %.0f y %.0f (95 %%)'%(100*(f1(C,L)-f1(Rg,L)),100*d[50],100*d[1950]))
def filtro(t,artista=False,maxi=4,mitad=.5):
    def f(i):
        E=ev(i); disco=[e for e in E if e['fuente']!='wikidata']; fd={e.get('familia') or SUBF.get(e.get('subgenero')) for e in disco}-{None}
        if artista and fd: E=[e for e in E if e['fuente']!='wikidata' or SUBF.get(e.get('subgenero')) in fd]
        w=collections.Counter(); F=collections.Counter()
        for e in E:
            p=e.get('peso') or 1; fa=e.get('familia') or SUBF.get(e.get('subgenero'))
            if e.get('subgenero'): w[e['subgenero']]+=p
            if fa: F[fa]+=p
        m=max(w.values(),default=0); fm=max(F.values(),default=0)
        return [s for s,x in w.most_common(maxi) if x>=m*mitad and F[SUBF[s]]>=t*fm]
    return f
print('reglas hoy        ',mide(vot(('deezer',)),con)); print('artista no abre fam',mide(filtro(0,True),con))
for t in (.25,.4,.5,.6,.75,1): print('familia >=',t,mide(filtro(t,True),con))
print('.4 max3',mide(filtro(.4,True,3),con)); print('.5 max3 .6',mide(filtro(.5,True,3,.6),con)); print('100:',mide(filtro(.5,True),L))
todo=[i for i,d in D.items() if d.get('evidencia')]; import statistics
print('discos que cambian de familia con .5:',sum({SUBF[s] for s in filtro(.5,True)(i)}!={SUBF[s] for s in filtro(0)(i)} for i in todo) if False else '-')
