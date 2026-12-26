from wiki_medir import *
S_='/tmp/claude-0/s/053082893942/scratchpad/gen/'
L=json.load(open(S_+'lote.json')); C={}; fam_solo={}; perd=collections.Counter()
for l in open(S_+'claude100.txt'):
    k,g=l.strip().split(' ',1); i=L[int(k)-1]; C[i]=[]; 
    for x in g.split(', '):
        if N(x) in AL: C[i].append(AL[N(x)])
        else: perd[x]+=1
print('sin sitio en la lista de hoy',perd)
print('hoy (reglas)',mide(vot(('deezer',)),L)); print('Claude      ',mide(lambda i:C[i],L))
print('max2 reglas ',mide(vot(('deezer',),maxi=2),L))
if __name__=='__main__':
    for n,P in(('Claude falla familia',lambda i:C[i]),('reglas fallan familia',vot(('deezer',)))):
        print(n)
        for i in L:
            js,jf=aj(i); pf={SUBF[x] for x in P(i)}
            if not pf&jf: print('  ',D[i]['artista'],'|',J[i],'|',P(i),'|| claude',C[i])
