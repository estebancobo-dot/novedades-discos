from arbol import *
ds=discos(); a=defaultdict(Counter)
for d in ds:
    for g in {g for e,_ in d['et'] for g in gen(e)}: a[g][d['a']]+=1
r=[(sum(c.values())/len(c),g,sum(c.values()),len(c),c.most_common(2)) for g,c in a.items() if sum(c.values())>=100]
for x in sorted(r,reverse=True)[:14]: print(x)
