from arbol import *
ds=discos(); t,sub=tax(); dg=discogs(); bN,bP=beets()
dgk={pega(k):(k,sorted(v)) for k,v in dg.items()}
ex=json.load(open(D+'cache/etiquetas_extra.json')); dgobs={x for k,v in ex.items() if k.split(':')[0] in('dg','dga') and isinstance(v,list) for x in v}
wdset={pega(v) for k,v in ex.items() if k.startswith('wdl:') and isinstance(v,str)}|{pega(x) for k,v in ex.items() if k.startswith('wd:') for x in v}; del ex
bk={pega(k):k for k in bN}; fma={pega(r['title']) for r in csv.DictReader(open(B+'fma/genres.csv'))}
def camino(g):
    r=[g]
    while P[r[-1]]: r.append(sorted(P[r[-1]])[0]+('+' if len(P[r[-1]])>1 else '') ); r[-1]=r[-1].rstrip('+')
    return ' < '.join(r)
def bcam(g):
    r=[g]
    while bP.get(r[-1]): r.append(sorted(bP[r[-1]])[0])
    return ' < '.join(r)
cnt=Counter(); y=defaultdict(Counter); solo=Counter()
own=Counter(); oy=defaultdict(Counter)
for d in ds:
    for s in d['subs']: cnt[s]+=1; y[s][d['f'][:4]]+=1
    if len(d['subs'])==1: solo[d['subs'][0]]+=1
    gs={g for e,_ in d['et'] for g in gen(e)}
    d['g']=gs
    for g in gs: own[g]+=1
out=open('sal4_54.tsv','w')
print('id\tfamilia\tdiscos\t2025\t2026\tMusicBrainz(camino)\tDiscogs\tWikipedia/beets\tWikidata\tpiezas (géneros de MB dentro, con discos)',file=out)
for s,sd in sub.items():
    k=pega(s.replace('-',' ')); nm=[s.replace('-',' ')]
    cand=[a for a in nm+[p.strip() for p in re.split(r' & |, | y ',sd['en'])]]
    m=V.get(k) or next((V[pega(a)] for a in cand if pega(a) in V),None)
    kk=pega(m) if m else k
    dgx=dgk.get(k) or dgk.get(kk); 
    if not dgx and any(pega(x) in(k,kk) for x in dgobs): dgx=(next(x for x in dgobs if pega(x) in (k,kk)),['?'])
    bx=bk.get(k) or bk.get(kk)
    pz=Counter()
    for a in [s.replace('-',' ')]+sd['alias']:
        for g in ([V[pega(a)]] if pega(a) in V else []): pz[g]=own[g]
    print('\t'.join([s,sd['fam'],str(cnt[s]),str(y[s]['2025']),str(y[s]['2026']),(('' if V.get(k) else '(≈) ')+camino(m)) if m else 'NO',f'{dgx[0]} [{"/".join(dgx[1])}]' if dgx else 'NO',bcam(bx) if bx else 'NO','sí' if k in wdset or kk in wdset else 'no',', '.join(f'{g} {n}' for g,n in pz.most_common(12))]),file=out)
out.close()
