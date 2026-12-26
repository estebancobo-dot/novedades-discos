"""Lista propuesta completa (diseño C, 3 %), de dónde sale cada nombre y padre, y qué discos cambian de sitio."""
from disenos import *
import pickle
ds=discos(); RC=['rock','metal','punk','folk','country','blues','pop','electronic']; pc=float(sys.argv[1]) if len(sys.argv)>1 else 3
X=Arbol(ds,10,RC,['alternative rock'],True,False,VAGAS,pc,fijos_usuario(),True); t,sub=tax()
dg=discogs(); dgk={pega(k):k for k in dg}; bN,bP=beets(); bk={pega(k) for k in bN}; ex=json.load(open(D+'cache/etiquetas_extra.json'))
obs={pega(x) for k,v in ex.items() if k.split(':')[0] in('dg','dga') and isinstance(v,list) for x in v}; dzk={pega(x) for k,v in ex.items() if k.startswith('dza:') and isinstance(v,dict) for x in v.get('generos') or []}; del ex
qmb={g for t_,g,u in M['url'] if t_=='wikidata'}
nues={pega(a):s for s,sd in sub.items() for a in [s.replace('-',' ')]+sd['alias']}
n=Counter(); y=defaultdict(Counter); art=defaultdict(set); f=Counter(); R={}; solo=Counter(); fy=defaultdict(Counter)
for d in ds:
    r=X.clasifica(d['et'],d['desc']); R[d['id']]=r
    for c in r[0]: n[c]+=1; y[c][d['f'][:4]]+=1; art[c].add(d['a'])
    for c in r[1]: f[c]+=1; fy[c][d['f'][:4]]+=1
    if not r[0]:
        for c in r[1]: solo[c]+=1
bajo=defaultdict(list)
for g in X.own:
    c=X.cat(g)[0]
    if c and c!=g and X.own[g]>=15: bajo[c].append((X.own[g],g))
o=open('lista_propuesta.tsv','w'); print('familia\tsubgénero\tdiscos\t2025\t2026\tartistas\tpadre\tde dónde sale el padre\ttambién existe en\ten la lista de hoy\tincluye (por el árbol)',file=o)
for fa in sorted(f,key=lambda x:-f[x]):
    print(f'{fa}\t(familia)\t{f[fa]}\t{fy[fa]["2025"]}\t{fy[fa]["2026"]}\t\t{"rock" if fa in X.abiertas else ""}\tMusicBrainz\t\t\tsolo familia: {solo[fa]}',file=o)
    for c in sorted([c for c in X.shown if X.fam(c)==fa],key=lambda c:-n[c]):
        k=pega(c); ps=P[c]; src='MusicBrainz' if len(ps)==1 else ('MusicBrainz ('+' + '.join(sorted(ps))+'); de los dos, el que más convive en nuestros discos' if ps else ('sin padre en MusicBrainz; '+('árbol de Wikipedia' if X.wiki(c) else 'convivencia en nuestros discos')))
        tb=[a for a,b in(('Discogs',k in dgk or k in obs),('Wikipedia',k in bk),('Wikidata',c in qmb),('Deezer',k in dzk)) if b]
        h=nues.get(k); hf=(sub[h]['fam']+'/'+h) if h else 'no estaba'
        print('\t'.join(map(str,[fa,c,n[c],y[c]['2025'],y[c]['2026'],len(art[c]),X.padre(c),src,', '.join(tb),hf,', '.join(g for _,g in sorted(bajo[c],reverse=True)[:10])])),file=o)
o.close(); print(len(X.shown),dict(f))
# cambios
FM={'rock':{'rock','hardrock'},'metal':{'metal'},'punk':{'punkgarage'},'folk':{'folk'},'country':{'country'},'blues':{'blues'},'pop':{'indiepop'},'electronic':{'synthdark'},'alternative rock':{'indiepop','rock'}}
ig=0;ca=0;mv=Counter(); ej=defaultdict(list); aj=[]; nuevo=0; pierde=[]
for d in ds:
    r=R[d['id']]
    if r[2]: aj.append(d); continue
    a=set(d['fam']); b=set(r[1])
    if not b or not a: continue
    ok=set().union(*[FM[x] for x in b])
    if a&ok: ig+=1
    else: ca+=1; mv[tuple(sorted(a))[:1]+('→',)+tuple(sorted(b))[:1]]+=1; ej[tuple(sorted(a))[:1]+('→',)+tuple(sorted(b))[:1]].append(d)
print('alguna familia equivalente',ig,'cambian de familia del todo',ca,'fuera por ajenos',len(aj),'de ellos hoy con subgénero',sum(bool(d['subs']) for d in aj))
random.seed(4)
for k,v in mv.most_common(14): print(' '.join(k),v,'·',' | '.join(f"{d['a']} — {d['t'][:40]} ({'/'.join(d['subs'][:3])} → {'/'.join(R[d['id']][0][:3]) or 'solo familia'})" for d in random.sample(ej[k],min(4,len(ej[k])))))
print('AJENOS',' | '.join(f"{d['a']} — {d['t'][:30]} (hoy {'/'.join(d['subs'][:2])}; {', '.join(sorted({e for e,_ in d['et']})[:4])})" for d in random.sample([d for d in aj if d['subs']],16)))
for s in ('synthwave','experimental-rock','soul-blues','contemporary-folk','classic-hard-rock','modern-hard-rock','ebm','synth-pop','shoegaze','post-hardcore','country-pop','traditional-country','outlaw-country','prog-rock','goth-rock','aor','glam-sleaze','acoustic-blues','post-rock','punk'):
    c=Counter(); q=[d for d in ds if s in d['subs']]
    for d in q:
        r=R[d['id']]
        for z in r[0] or [('AJENO' if r[2] else 'solo '+'/'.join(r[1]) if r[1] else 'nada')]: c[z]+=1
    print(s,len(q),c.most_common(8))
pickle.dump(R,open('propuesta.pkl','wb'))
rz=Counter()
for d in aj:
    c=Counter()
    for e,o in d['et']:
        for g in X.g(e):
            f_=X.fam(g)
            if f_ in AJENAS: c[f_]+=W[o]
    rz[c.most_common(1)[0][0]]+=1
print('ajenos por rama',rz)
q=[d for d in ds if 'soul-blues' in d['subs']]; print('soul-blues sin ninguna etiqueta de blues',sum(not any('blues' in e.lower() for e,_ in d['et']) for d in q),'de',len(q))
q=[d for d in ds if 'synthwave' in d['subs']]; sw={'synthwave','retrowave','outrun','darksynth','dreamwave','chillsynth','spacesynth','sovietwave'}
print('synthwave sin ninguna etiqueta synthwave/retrowave…',sum(not any(pega(e) in sw or 'synthwave' in pega(e) or 'retrowave' in pega(e) for e,_ in d['et']) for d in q),'de',len(q))
q=[d for d in ds if 'experimental-rock' in d['subs']]; print('experimental-rock sin ninguna etiqueta que diga rock',sum(not any('rock' in e.lower() for e,_ in d['et']) for d in q),'de',len(q))
print('aprobados que no llegan',[s for s in sub if (V.get(pega(s.replace('-',' '))) or PRINC.get(s)) not in X.shown and (V.get(pega(s.replace('-',' '))) or PRINC.get(s)) not in X.ramas])
