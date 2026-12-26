"""Carga común: discos con sus etiquetas de origen y las listas candidatas. Ninguna lista lleva aquí alias escritos a mano."""
import json,gzip,glob,re,unicodedata,csv,os
from collections import Counter,defaultdict
S='/tmp/claude-0/s/053082893942/scratchpad/'; B=S+'aud616/g/ext/'; D='/home/user/novedades-discos/data/'
def norm(s):
    s=unicodedata.normalize('NFKD',str(s).lower()); s=''.join(c for c in s if not unicodedata.combining(c))
    s=s.replace('&',' and ').replace("'n'",' and ').replace("’",'').replace("'",'')
    return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9+]+',' ',s)).strip()
def pega(s): return norm(s).replace(' ','')          # «synth pop», «synth-pop» y «synthpop» son la misma clave
TROC=re.compile(r'\s*(?:,|;|/| and | & |\+)\s*')
def _discos():
    out=[]
    for f in sorted(glob.glob(S+'rec/data/discos/*.gz')):
        for x in gzip.open(f,'rt',encoding='utf8'):
            d=json.loads(x)
            et=[(e,'fuente') for e in d.get('etiquetas_originales') or []]
            et+=[(e,'musicbrainz_top' if i<3 else 'musicbrainz') for i,e in enumerate((d.get('etiquetas_musicbrainz_bandcamp') or [])[:8])]
            et+=[(e['etiqueta'],e['origen']) for e in d.get('etiquetas_extra') or []]
            out.append({'id':d['id'],'a':d['artista'],'t':d['titulo'],'f':d['fecha'],'et':et,'subs':d.get('subgeneros') or [],'fam':d.get('familias') or [],'mot':d.get('motivo_sin_subgenero'),'desc':d.get('descripciones') or [],'n':len(d.get('resenas') or [])})
    return out
def mb():
    d=json.load(open(B+'mb.json')); return d
def discogs():
    c=set(json.load(open(B+'dg/400.json'))['classes'])|set(json.load(open(B+'dg/519.json'))['classes'])
    p=defaultdict(set)
    for x in c: g,s=x.split('---'); p[s].add(g)
    return p
def beets():
    import yaml
    P=defaultdict(set); N=set()
    def w(o,pa):
        if isinstance(o,dict):
            for k,v in o.items():
                N.add(str(k)); 
                if pa: P[str(k)].add(pa)
                w(v,str(k))
        elif isinstance(o,list):
            for v in o: w(v,pa)
        else:
            N.add(str(o))
            if pa: P[str(o)].add(pa)
    w(yaml.safe_load(open(B+'beets/genres-tree.yaml')),None); return N,P
def tax():
    import yaml
    t=yaml.safe_load(open(D+'taxonomia.yaml')); sub={}
    for f,fd in t['familias'].items():
        for g,ss in fd['grupos'].items():
            for s,sd in ss.items(): sub[s]={'fam':f,'grupo':g,'nombre':sd['nombre'],'en':sd['nombre_en'],'alias':[str(a) for a in sd['alias']]}
    return t,sub
def discos():
    import pickle; p=S+'aud616/g/discos.pkl'
    if not os.path.exists(p): pickle.dump(_discos(),open(p,'wb'))
    ds=pickle.load(open(p,'rb'))
    for d in ds: d['et']=[('Electronic' if e=='Electro' and o=='deezer' else e,o) for e,o in d['et']]   # en Deezer «Electro» es toda la electrónica
    return ds
