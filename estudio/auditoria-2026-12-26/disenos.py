"""Los tres diseños con los mismos discos, los mismos pesos por fuente y la misma regla de decisión (hasta 4, con al menos la mitad de puntos que el primero)."""
from arbol import *
import math,random,copy
def nombres(ds):
    n=set()
    for d in ds: n.add(pega(d['a']))
    return n
SUF={}
def gen2(e,prop=frozenset()):
    """gen() y, si no sabe la etiqueta, el nombre de género más largo con el que TERMINA («swedish death metal» -> death metal). Regla mecánica, sin lista."""
    r=gen(e)
    if r: return r
    if e in SUF: return SUF[e]
    out=[]
    for tr in TROC.split(e):
        w=norm(tr).split()
        if pega(tr) in prop or len(w)>5: continue
        for i in range(1,len(w)):
            k=''.join(w[i:])
            if k in V: out.append(V[k]); break
    SUF[e]=out; return out
class Arbol:
    """ramas=None: todas las raíces son familias (diseño B). ramas=[...]: solo esas (diseño C); lo demás es ajeno."""
    def __init__(s,ds,U,ramas=None,abrir=None,sufijo=False,quita_abuelo=False,vagas=(),pct=0,fijos=(),grafias=False):
        s.gra=grafias_de_hoy() if grafias else {}
        s.U=U; s.suf=sufijo; s.qa=quita_abuelo; s.prop=nombres(ds)
        own=defaultdict(Counter); art=defaultdict(lambda:defaultdict(set)); s.co=defaultdict(Counter); s.base=Counter(); N=len(ds)
        sets=[]
        for d in ds:
            gs={g for e,_ in d['et'] for g in s.g(e)}; sets.append(gs)
            for g in gs:
                own[g][d['f'][:4]]+=1; art[g][d['f'][:4]].add(d['a'])
        s.own={g:sum(c.values()) for g,c in own.items()}; s.anual={g:min(len(art[g]['2025']),len(art[g]['2026'])) for g in own}   # artistas distintos: 325 discos «akishibu-kei» son de unos pocos
        grandes=ramas and list(ramas)+[r for r in ('jazz','hip hop','r&b','soul','classical','reggae','funk') if r not in ramas] or [r for r in G if not P[r] and len(desc(r))>=10 and s.own.get(r,0)>=100]
        s.grandes=set(grandes)
        for gs in sets:
            rs={g:(anc(g)|{g})&s.grandes for g in gs}
            for r in set().union(*rs.values()) if rs else (): s.base[r]+=1
            for g in gs:
                for r in set().union(*[rs[h] for h in gs if h!=g and h not in desc(g)]) if len(gs)>1 else (): s.co[g][r]+=1
        s.N=N; s.ramas=set(ramas) if ramas else None; s.pad={}
        s.shown={g for g in G if s.anual.get(g,0)>=U}-s.grandes
        if s.ramas is not None: s.shown={g for g in s.shown if s.fam(g) in s.ramas and g not in vagas}; s.vagas=set(vagas)
        s.abiertas={}
        for f in abrir or []: s.abiertas[f]=1                 # p. ej. «alternative rock» sale de «rock» y pasa a familia
        if pct:                                               # corte relativo: además de U, al menos pct % de los discos anuales de su familia
            tf=defaultdict(Counter)
            for d,gs in zip(ds,sets):
                for f in {s.fam(g) for g in gs}-{None}: tf[f][d['f'][:4]]+=1
            s.umbral={f:max(U,pct/100*min(c['2025'],c['2026'])) for f,c in tf.items()}
            s.shown={g for g in s.shown if s.anual[g]>=s.umbral.get(s.fam(g),U) or g in fijos}
    def g(s,e):
        if not s.gra: return gen2(e,s.prop) if s.suf else gen(e)
        r=gen(e)
        if r: return r
        k=pega(e)
        if k in s.gra: return s.gra[k]
        r=[x for p in TROC.split(e) for x in s.gra.get(pega(p),())]
        return r or gen2(e,s.prop)
    def wiki(s,g):
        if not hasattr(s,'_w'): N,PP=beets(); s._w=({pega(k):k for k in N},PP)
        k=s._w[0].get(pega(g)); v=0
        while k is not None and v<8:
            k=next(iter(sorted(s._w[1].get(k,()))),None); v+=1
            if k and pega(k) in V and V[pega(k)] in s.grandes: return V[pega(k)]
        return None
    def lift(s,g,r): return s.co[g][r]/max(1,s.own.get(g,0))/(max(1,s.base[r])/s.N)
    def padre(s,g):
        if g in s.pad: return s.pad[g]
        ps=sorted(P[g]); r=None
        if len(ps)==1: r=ps[0]
        elif ps:
            def raices(p): return (anc(p)|{p})&s.grandes
            r=max(ps,key=lambda p:max([s.lift(g,x) for x in raices(p)] or [0]))
        elif g not in s.grandes and s.own.get(g,0)>=20 and s.ramas is not None:   # huérfano: la familia con la que más convive, si es al menos el doble de lo normal
            r=s.wiki(g)                                            # 1.º el padre que le da el árbol de Wikipedia; 2.º la familia grande con la que más convive (mitad o más de sus discos y al menos el doble de lo normal)
            if r is None:
                c=[x for x in s.grandes if s.lift(g,x)>=2 and s.co[g][x]>=.5*s.own[g]]; r=max(c or [x for x in s.grandes if s.co[g][x]>=.667*s.own[g]] or [None],key=lambda x:s.co[g][x])
        s.pad[g]=r; return r
    def fam(s,g):
        v=0
        if g.startswith('FAM:'): return g[4:]
        while g is not None and v<12:
            if g in getattr(s,'abiertas',{}): return g
            if g in s.grandes: return g
            q=s.padre(g)
            if q is None: return g if s.ramas is None else None
            g=q; v+=1
    def cat(s,g):
        """(categoría enseñada o None, familia o None, ajeno)"""
        if g in getattr(s,'vagas',()): return None,None,False
        if g.startswith('FAM:'): return None,g[4:],False      # «Alternative» o «indie» a secas: solo dicen la familia
        f=s.fam(g); x=g; v=0
        if s.ramas is not None and f not in s.ramas and f not in s.abiertas: return None,None,(f in AJENAS if s.gra else f is not None)
        while x is not None and v<12:
            if x in s.shown and (x!=f or (s.ramas is None and f not in s.grandes)): return x,f,False
            if x in s.shown and x in s.abiertas: return x,f,False
            if x in s.grandes: break
            x=s.padre(x); v+=1
        return None,f,False
    def clasifica(s,et,desc_=()):
        p=Counter(); fam=Counter(); aj=0
        for e,o in et:
            for g in s.g(e):
                c,f,a=s.cat(g)
                if a: aj+=W[o]
                elif c: p[c]+=W[o]; fam[f]+=0
                elif f: fam[f]+=W[o]
        propio=max(max(p.values(),default=0),max(fam.values(),default=0)) if s.gra else max(p.values(),default=0) or max(fam.values(),default=0)
        if s.ramas is not None and aj>=max(4,1.5*propio): return [],[],'ajeno'
        m=max(p.values(),default=0)
        r=[c for c,n in sorted(p.items(),key=lambda x:(-x[1],x[0])) if n>=m/2]
        if s.qa: r=[c for c in r if not any(c in anc(x) or s.padre(x)==c for x in r if x!=c)]
        r=r[:4]
        fs=sorted({s.fam(c) for c in r}) if r else [f for f,_ in fam.most_common(2)]
        return r,fs,None
VAGAS=['instrumental','dance','progressive','psychedelic','gothic','avant-garde']
AJENAS={'hip hop','r&b','jazz','classical','reggae'}       # soul y funk no echan a nadie: el soul blues los lleva
PRINC={'thrash':'thrash metal','hardcore':'hardcore punk','goth-rock':'gothic rock','garage-rock':'garage rock','classic-hard-rock':'hard rock','modern-hard-rock':'hard rock','contemporary-folk':'folk','prog-rock':'progressive rock','alt-country':'alternative country','darkwave':'dark wave','glam-sleaze':'glam metal','doom-metal':'doom metal','soul-blues':'soul blues'}
def grafias_de_hoy():
    """Grafías que el proyecto ya aprendió (alias y data/mapeo_etiquetas.csv), solo para etiquetas que MusicBrainz no conoce: apuntan al género de MB con el nombre del subgénero."""
    G_={}; t,sub=tax(); al={}
    for s_,sd in sub.items():
        m=PRINC.get(s_) or (gen(s_.replace('-',' ')) or [None])[0]
        al[s_]=m
        for a in sd['alias']:
            if pega(a) not in V and m: G_[pega(a)]=[m]
    for f,fd in t['familias'].items():
        for a in fd.get('genericas',[]):
            m={'punkgarage':'punk','hardrock':'hard rock','indiepop':'FAM:alternative rock','synthdark':'electronic'}.get(f,f)
            if pega(a) not in V: G_[pega(a)]=[m]
    for r in csv.DictReader(open(D+'mapeo_etiquetas.csv',encoding='utf-8')):
        if r['tipo']=='subgenero':
            g=[al[x] for x in r['subgenero'].split('|') if al.get(x)]
            if g and not gen(r['etiqueta']): G_.setdefault(pega(r['etiqueta']),g)
    G_.pop('',None); return G_
def fijos_usuario():
    """Nombres que ya se leen en los 54 filtros aprobados el 5-dic («Symphonic, gothic & folk metal» = tres) y que existen en MusicBrainz:
    se enseñan aunque no lleguen al 3 % de su familia, si tienen 10 artistas distintos en 2025 y en 2026."""
    F_=set()
    for s_,sd in tax()[1].items():
        ps=[p.strip() for p in re.split(r' & |, | and ',re.sub(r'\(.*?\)','',sd['en']))]; cola=ps[-1].split()[-1]
        for x in [s_.replace('-',' ')]+ps+[f'{p} {cola}' for p in ps[:-1]]:
            if pega(x) in V: F_.add(V[pega(x)])
    return F_
class Nuestra:
    """La lista del proyecto (o una copia corregida) con el clasificador del proyecto tal cual."""
    def __init__(s,datos,ren=None):
        sys.path.insert(0,'/home/user/novedades-discos')
        import os; os.chdir('/home/user/novedades-discos')
        from scraper import clasificar as K
        s.K=K; s.tax=K.Taxonomia(datos); s.map=K.cargar_mapeo('/home/user/novedades-discos/data/mapeo_etiquetas.csv')
        if ren:
            for k,f in s.map.items():
                if f.get('subgenero'): f['subgenero']='|'.join(ren.get(x,x) for x in f['subgenero'].split('|'))
    def clasifica(s,et,desc_=()):
        d={'artista':'x','titulo':'y','fuentes':[],'descripciones':list(desc_),'etiquetas_originales':[e for e,o in et if o=='fuente'],'etiquetas_extra':[{'etiqueta':e,'origen':o} for e,o in et if o!='fuente']}
        r=s.K.clasificar_disco(d,s.tax,s.map,Counter(),{}); sb=r['subgeneros']
        return sb,sorted({f for x in sb for f in s.tax.sub[x]['familias']}) or r['familias_genericas'],('ajeno' if r['motivo_sin_subgenero']=='ajenos' else None)
    def fam(s,c): return s.tax.sub[c]['familia']
def corregida():
    """Diseño A: la lista de hoy con las correcciones que piden los datos (cada una se explica en el informe)."""
    import yaml
    t=yaml.safe_load(open(D+'taxonomia.yaml')); F=t['familias']
    def grupo(s):
        for f in F.values():
            for g in f['grupos'].values():
                if s in g: return g
    def nuevo(f,g,s,al,nom): F[f]['grupos'].setdefault(g,{})[s]={'nombre':nom,'nombre_en':nom,'alias':al}
    def saca(s,al):
        x=grupo(s)[s]; q={pega(a) for a in al}; x['alias']=[a for a in x['alias'] if pega(a) not in q]
    def parte(s,f,g,n,al,nom): saca(s,al+[n]); nuevo(f,g,n,al,nom)
    SY=('synthdark','Synth')
    parte('synthwave',*SY,'vaporwave',['vaporwave','barber beats','slushwave','broken transmission','mallsoft','dreampunk','signalwave','future funk'],'Vaporwave')
    parte('synthwave',*SY,'chillwave',['chillwave','chillwave synth'],'Chillwave'); parte('synthwave',*SY,'dungeon-synth',['dungeon synth'],'Dungeon synth')
    parte('ebm',*SY,'industrial',['industrial'],'Industrial')
    nuevo(*SY,'ambient',['drone','dark ambient'],'Ambient y drone'); nuevo(*SY,'electronica',['downtempo','trip hop','idm','electronica'],'Electrónica y downtempo')
    parte('experimental-rock',*SY,'experimental',['experimental','noise','avantgarde','experimental electronic'],'Experimental y noise')
    parte('experimental-rock','rock','Rock','art-rock',['art rock'],'Art rock'); parte('experimental-rock','rock','Rock','noise-rock',['noise rock'],'Noise rock')
    H=F['hardrock']['grupos']['Hard rock']; hr=H.pop('classic-hard-rock'); mo=H.pop('modern-hard-rock')
    nuevo('hardrock','Hard rock','hard-rock',hr['alias']+[a for a in mo['alias'] if a!='post grunge']+['classic hard rock','modern hard rock'],'Hard rock')
    grupo('alternative-rock')['alternative-rock']['alias'].append('post grunge')
    F['rock']['grupos']['Rock']['prog-rock']=F['hardrock']['grupos'].pop('Prog')['prog-rock']
    parte('post-hardcore','punkgarage','Punk','emo',['emo','midwest emo','emocore'],'Emo'); parte('shoegaze','indiepop','Indie','dream-pop',['dream pop'],'Dream pop')
    parte('metalcore','metal','Moderno','deathcore',['deathcore'],'Deathcore')
    parte('heavy-metal','metal','Clásico','power-metal',['power metal','melodic power metal','symphonic power metal'],'Power metal')
    parte('doom-metal','metal','Extremo','sludge-metal',['sludge','sludge metal'],'Sludge metal'); parte('doom-metal','metal','Extremo','stoner-metal',['stoner metal'],'Stoner metal')
    parte('symphonic-metal','metal','Clásico','gothic-metal',['gothic metal'],'Gothic metal'); parte('symphonic-metal','metal','Clásico','folk-metal',['folk metal','viking metal'],'Folk metal')
    parte('alternative-metal','metal','Moderno','nu-metal',['nu metal'],'Nu metal'); parte('alternative-metal','metal','Moderno','industrial-metal',['industrial metal'],'Industrial metal')
    B_=F['blues']['grupos']['Blues']; B_.pop('soul-blues'); B_['electric-blues']['alias'].append('soul blues')
    R=t['reglas']; R['alias_amplios']={k:v for k,v in R['alias_amplios'].items() if k in('soft rock','pop rock')}
    ren={'classic-hard-rock':'hard-rock','modern-hard-rock':'hard-rock','soul-blues':'ninguno'}
    return t,ren
