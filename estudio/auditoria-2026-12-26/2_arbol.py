import sys; sys.path.insert(0,'/tmp/claude-0/s/053082893942/scratchpad/aud616/g/scripts')
from base import *
M=mb(); G=set(M['gen'].values()); P=defaultdict(set); H=defaultdict(set); INF=defaultdict(set); FUS=defaultdict(set)
for t,a,b in M['rel']:
    if t=='subgenre': P[b].add(a); H[a].add(b)
    if t=='influenced by': INF[a].add(b)
    if t=='fusion of': FUS[a].add(b)
raiz=[g for g in G if not P[g]]; print('géneros',len(G),'sin padre',len(raiz),'sin padre ni hijos',sum(not H[g] for g in raiz),'con varios padres',sum(len(P[g])>1 for g in G))
def desc(g,v=None):
    v=set() if v is None else v
    for h in H[g]:
        if h not in v: v.add(h); desc(h,v)
    return v
import functools
@functools.lru_cache(None)
def prof(g): return 0 if not P[g] else 1+max(prof(p) for p in P[g])
print('profundidad',sorted(Counter(prof(g) for g in G).items()))
print('raíces con más descendientes',sorted(((len(desc(g)),g) for g in raiz),reverse=True)[:40])
for g in 'rock,metal,heavy metal,hard rock,punk,punk rock,country,americana,folk,contemporary folk,singer-songwriter,blues,electronic,ambient,pop,indie rock,indie pop,alternative rock,post-punk,emo,hardcore punk,metalcore,grindcore,stoner rock,stoner metal,sludge metal,shoegaze,dream pop,synth-pop,synthwave,vaporwave,darkwave,ebm,industrial,gothic rock,bluegrass,blues rock,southern rock,aor,arena rock,progressive rock,progressive metal,garage rock,rock and roll,rockabilly,noise rock,experimental rock,experimental,noise,post-rock,math rock,soul,r&b,rhythm and blues,roots rock,indie folk,alt-country,alternative country,country rock,outlaw country,red dirt,country pop,contemporary country,honky tonk,traditional country,western swing,new wave,power pop,post-hardcore,screamo,crossover thrash,glam rock,glam metal,psychedelic rock,space rock,krautrock,jangle pop,art rock,pop rock,soft rock,yacht rock,grunge,post-grunge,nu metal,alternative metal,industrial metal,symphonic metal,gothic metal,folk metal,viking metal,blackgaze,deathcore,post-metal,dungeon synth,neofolk,dark folk,classic rock,jazz,drone,dark ambient,electropop,art pop,bedroom pop,new age,downtempo,lo-fi,slowcore,barber beats,indietronica,electric blues,acoustic blues,soul blues,old-time,celtic,trip hop,jam band,rock opera,acoustic rock,heavy psych,electronica'.split(','):
    print(f"{'OK' if g in G else '--'} {g:22s} padres={sorted(P[g])} infl={sorted(INF[g])[:5]} fus={sorted(FUS[g])} hijos={len(H[g])}/{len(desc(g))}")
