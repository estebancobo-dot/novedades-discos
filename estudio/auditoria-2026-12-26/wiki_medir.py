from wiki_juez import *
import io,contextlib
con=[i for i in J if aj(i)[0]]
def de_wiki(i):      # tal como lo escribe la lista: «Alternative metal, hard rock» entera y cada trozo con sus mayúsculas
    g=GEN_[i]; return {g}|{x.strip() for x in re.split(r'[,/]',g)}
GEN_={i:g for a,t,art,g,i in json.load(open('/tmp/claude-0/s/053082893942/scratchpad/juez_lista.json'))}
def ev(i,excl=('deezer',)):
    w=de_wiki(i); return [e for e in D[i].get('evidencia') or [] if not(e['fuente']=='fuente' and e['etiqueta'] in w) and e['fuente'] not in excl]
def vot(excl=(),mitad=.5,maxi=4,pesos=None):
    def f(i):
        w=collections.Counter()
        for e in ev(i,excl):
            if e.get('subgenero'): w[e['subgenero']]+=(pesos or {}).get(e['fuente'],e.get('peso') or 1)
        m=max(w.values(),default=0); return [s for s,x in w.most_common(maxi) if x>=m*mitad]
    return f
def mide(P,ids):
    h=r=p=fx=np=mal=rel=0; n=len(ids)
    for i in ids:
        js,jf=aj(i); ps=set(P(i)); pf={SUBF[x] for x in ps}
        h+=bool(ps&js); r+=len(ps&js)/len(js)
        if ps: np+=1; p+=len(ps&js)/len(ps); fx+=len(pf-jf)/len(pf); mal+=not(pf&jf)
    P_,R_=p/max(1,np),r/n
    return f'n {n} con sub {np/n:.0%} · acierta alguno {h/n:.0%} · recall {R_:.0%} · precision {P_:.0%} · F1 {2*P_*R_/(P_+R_):.0%} · familias de más {fx/max(1,np):.0%} · familia del todo mal {mal/max(1,np):.0%}'
if __name__=='__main__':
    con2=[i for i in con if ev(i)]; print(len(con),len(con2))
    for n,k in {'como hoy':{},'sin wikidata':dict(excl=('wikidata',)),'sin deezer':dict(excl=('deezer',)),'sin wd ni dz':dict(excl=('wikidata','deezer')),'corte .75':dict(mitad=.75),'max2':dict(maxi=2),'max1':dict(maxi=1),
      'solo MB':dict(pesos={'fuente':0,'deezer':0,'wikidata':0,'discogs':0,'theaudiodb':0,'descripcion':0}),'solo revistas':dict(pesos={'musicbrainz':0,'musicbrainz_top':0,'deezer':0,'wikidata':0,'discogs':0,'theaudiodb':0,'descripcion':0})}.items(): print(f'{n:14}',mide(vot(**k),con))
