import sys; sys.path.insert(0,'/tmp/claude-0/s/053082893942/scratchpad/aud616/g/scripts')
from base import *
ds=discos(); print('discos',len(ds),'con alguna etiqueta',sum(bool(d['et']) for d in ds))
t,sub=tax(); M=mb(); dg=discogs(); bN,bP=beets()
fma=[r['title'] for r in csv.DictReader(open(B+'fma/genres.csv'))]
ss=[r['name'] for r in csv.DictReader(open(B+'ss/t.csv'))]
ex=json.load(open(D+'cache/etiquetas_extra.json'))
dz=set(); it=set(); wdl=set(); dgobs=Counter()
for k,v in ex.items():
    p=k.split(':')[0]
    if p=='dza' and isinstance(v,dict): dz|=set(v.get('generos') or [])
    if p=='it' and isinstance(v,dict) and v.get('genero'): it.add(v['genero'])
    if p=='wdl' and isinstance(v,str): wdl.add(v)
    if p=='wd' and isinstance(v,list): wdl|=set(v)
    if p in('dg','dga') and isinstance(v,list): dgobs.update(v)
del ex
print('estilos/géneros de Discogs vistos en nuestras respuestas',len(dgobs),'fuera de la lista publicada',[x for x in dgobs if x not in dg and x not in {g for p in dg.values() for g in p}][:60])
print('deezer',len(dz),sorted(dz)); print('itunes',len(it)); print('wikidata visto',len(wdl))
C={'MusicBrainz (nombres)':M['gen'].values(),'MusicBrainz (nombres y sus alias)':list(M['gen'].values())+[a[1] for a in M['alias']],
 'Discogs (15 géneros y estilos)':list(dg)+[g for p in dg.values() for g in p]+list(dgobs),'Wikipedia vía beets (árbol)':bN,
 'Wikidata (solo lo guardado)':wdl,'Deezer (lo guardado)':dz,'Apple Music (lo guardado)':it,'FMA':fma,'SoundStock':ss,
 'La nuestra, solo nombres':[s.replace('-',' ') for s in sub]+[g for f in t['familias'].values() for g in f.get('genericas',[])],
 'La nuestra con sus alias a mano':[s.replace('-',' ') for s in sub]+[a for s in sub.values() for a in s['alias']]+[g for f in t['familias'].values() for g in f.get('genericas',[])]}
tag=Counter(); src=Counter()
for d in ds:
    for e,o in d['et']: tag[e]+=1; src[o]+=1
tot=sum(tag.values()); dist=defaultdict(int)
for e,n in tag.items(): dist[pega(e)]+=n
print('apariciones',tot,'distintas (clave pegada)',len(dist),src)
K={k:{pega(x) for x in v}-{''} for k,v in C.items()}
alguna=set().union(*K.values()); rec=sum(n for e,n in dist.items() if e in alguna); print('reconocida por alguna',rec,round(100*rec/tot,1))
AMP={pega(x) for x in ('rock','metal','pop','folk','country','blues','electronic','electronica','jazz','punk','indie','alternative','heavy metal','hip hop','classical','world','singles','experimental')} - {pega('experimental'),pega('heavy metal')}
def claves(e):
    return {pega(e)}|{pega(p) for p in TROC.split(e) if p}
print(f"{'lista':38s} {'tam':>5s} {'apar%':>6s} {'de las reconocibles%':>8s} {'discos%':>8s} {'discos con algo más que el género grande%':>8s} fuentes%")
for k,s in K.items():
    a=sum(n for e,n in dist.items() if e in s)
    c1=sum(any(claves(e)&s for e,_ in d['et']) for d in ds); c2=sum(any((claves(e)&s)-AMP for e,_ in d['et']) for d in ds)
    fu=Counter(); ft=Counter()
    for d in ds:
        for e,o in d['et']: ft[o]+=1; fu[o]+=bool(claves(e)&s)
    print(f"{k:38s} {len(set(s)):5d} {100*a/tot:6.1f} {100*a/rec:8.1f} {100*c1/len(ds):8.1f} {100*c2/len(ds):8.1f}  rev {100*fu['fuente']/ft['fuente']:.0f} mb {100*(fu['musicbrainz']+fu['musicbrainz_top'])/(ft['musicbrainz']+ft['musicbrainz_top']):.0f} dg {100*fu['discogs']/ft['discogs']:.0f} wd {100*fu['wikidata']/ft['wikidata']:.0f} dz {100*fu['deezer']/ft['deezer']:.0f}")
mbk=K['MusicBrainz (nombres y sus alias)']
nom={}
for e,n in tag.most_common(): nom.setdefault(pega(e),e)
print('etiquetas más repetidas que MusicBrainz NO reconoce:',[(nom[e],n) for e,n in sorted(dist.items(),key=lambda x:-x[1]) if e not in mbk][:70])
print('las que MB reconoce y nuestra lista con alias NO:',[(nom[e],n) for e,n in sorted(dist.items(),key=lambda x:-x[1]) if e in mbk and e not in K['La nuestra con sus alias a mano']][:90])
