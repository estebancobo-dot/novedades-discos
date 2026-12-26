import sys; sys.path.insert(0,'/tmp/claude-0/s/053082893942/scratchpad/aud616/g/scripts')
from rango_mb import texto
import re
lt={}
for l in open('/tmp/claude-0/s/053082893942/scratchpad/mbd/link_type',encoding='utf8'):
    c=l.rstrip('\n').split('\t'); lt[c[0]]=(c[4],c[5],c[6])
ls={}
vistos=[]
for p in map(float,sys.argv[1:]):
    t=texto(int(7893776518*p),1000000).split(b'\n')
    hs=[x for x in re.findall(rb'mbdump/[a-z_0-9]+',b'\n'.join(t))]
    vistos.append((p,t[1].split(b'\t')[1].decode() if b'\t' in t[1] else '',hs))
q={v[1] for v in vistos}
for l in open('/tmp/claude-0/s/053082893942/scratchpad/mbd/link'):
    a,b,_=l.split('\t',2)
    if a in q: ls[a]=b
for p,k,h in vistos: print(p,lt.get(ls.get(k)),h)
