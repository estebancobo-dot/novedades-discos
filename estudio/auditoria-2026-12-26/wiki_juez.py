import sys,json,re,collections
sys.path.insert(0,'/home/user/novedades-discos/estudio/auditoria-2026-12-26'); sys.path.insert(0,'/home/user/novedades-discos')
import os; os.chdir('/home/user/novedades-discos')
from scraper import datos_io
from scraper.config import cargar_config, cargar_yaml
from scraper.util import normalizar as N
cfg=cargar_config(); T=cargar_yaml(cfg['rutas']['taxonomia'])
SUBF={}; AL={}
for f,fd in T['familias'].items():
    for g,ss in fd['grupos'].items():
        for s,sd in ss.items():
            SUBF[s]=f; AL[N(s.replace('-',' '))]=s
            for a in sd['alias']: AL.setdefault(N(str(a)),s)
GEN={N(str(a)):f for f,fd in T['familias'].items() for a in [f]+list(fd.get('genericas',[]))}
D={d['id']:d for d in datos_io.leer(cfg,'disco')}
J={}
for a,t,art,g,i in json.load(open('/tmp/claude-0/s/053082893942/scratchpad/juez_lista.json')):
    J[i]=[x.strip() for x in re.split(r'[,/·•\n]',g) if x.strip()]
def aj(i):
    s={AL[N(x)] for x in J[i] if N(x) in AL}; f={SUBF[x] for x in s}|{GEN[N(x)] for x in J[i] if N(x) in GEN}
    return s,f
if __name__=='__main__':
    c=collections.Counter(N(x) for i in J for x in J[i]); no=[(x,n) for x,n in c.most_common() if x not in AL and x not in GEN]
    print(len(J),'terminos',len(c),'usos',sum(c.values()),'reconocidos hoy (sub)',sum(n for x,n in c.items() if x in AL),'solo familia',sum(n for x,n in c.items() if x not in AL and x in GEN)); print('no estan',no[:60])
    con=[i for i in J if aj(i)[0]]; print('con juez en nuestros sub',len(con))
    def mide(P,ids=con):
        h=r=p=fm=fx=n=np=0
        for i in ids:
            js,jf=aj(i); ps=set(P(i)); pf={SUBF[x] for x in ps}; n+=1
            h+=bool(ps&js); r+=len(ps&js)/len(js)
            if ps: np+=1; p+=len(ps&js)/len(ps); fx+=len(pf-jf)/len(pf); fm+=not(pf&jf)
        return f'n {n} con sub {np} · acierta alguno {h/n:.0%} · recall {r/n:.0%} · precision {p/max(1,np):.0%} · familias sin apoyo {fx/max(1,np):.0%} · familia del todo mal {fm/max(1,np):.0%}'
    print('hoy',mide(lambda i:D[i]['subgeneros'])); print('solo el primero',mide(lambda i:D[i]['subgeneros'][:1])); print('dos primeros',mide(lambda i:D[i]['subgeneros'][:2]))
    def vot(excl=(),mitad=.5,maxi=4):
        def f(i):
            w=collections.Counter()
            for e in D[i].get('evidencia') or []:
                if e['fuente'] not in excl and e.get('subgenero'): w[e['subgenero']]+=e.get('peso') or 1
            m=max(w.values(),default=0); return [s for s,x in w.most_common(maxi) if x>=m*mitad]
        return f
    for n,k in {'votos':{},'sin wikidata':dict(excl=('wikidata',)),'sin deezer':dict(excl=('deezer',)),'sin wd ni dz':dict(excl=('wikidata','deezer')),'corte .75':dict(mitad=.75),'max2 sin wd':dict(excl=('wikidata',),maxi=2)}.items(): print(n,mide(vot(**k)))
if __name__=='__main__':
    print(collections.Counter(f['id'] for i in con for f in D[i]['fuentes']).most_common(12))
    i=con[3]; print(D[i]['artista'],D[i]['titulo'],J[i],D[i]['etiquetas_originales'],D[i]['etiquetas_musicbrainz_bandcamp']); print(json.dumps(D[i]['evidencia'],ensure_ascii=False)[:900])
    w=[i for i in con if any('wiki' in f['id'] for f in D[i]['fuentes'])]; print('de la lista de wikipedia como fuente',len(w))
    import math
    def sinf(i,quita):      # sin lo que dice la propia Wikipedia
        jt={N(x) for x in J[i]}; w=collections.Counter()
        for e in D[i].get('evidencia') or []:
            if e['fuente']=='fuente' and any(k in jt for k in (N(e['etiqueta']),)) and i in quita: continue
            if e.get('subgenero'): w[e['subgenero']]+=e.get('peso') or 1
        m=max(w.values(),default=0); return [s for s,x in w.most_common(4) if x>=m*.5]
    W=set(w); print('sin wikipedia (quitando las etiquetas que coinciden)',mide(lambda i:sinf(i,W))); otros=[i for i in con if i not in W]; print('los que no vienen de wikipedia, hoy',mide(lambda i:D[i]['subgeneros'],otros))
