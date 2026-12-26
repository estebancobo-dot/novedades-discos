import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('/tmp/claude-0/s/053082893942/scratchpad/aud616/g/scripts/11_jerarquico.py').read().split("random.seed(5)")[0])
D=list(REF); h=Z['Hoy (54)']; c=Z['C 3 %']; f=lambda x:2*x[0]/max(1,x[1]+x[2])
q=sorted(range(len(D)),key=lambda i:f(c[i])-f(h[i]))
print('gana hoy',sum(f(c[i])<f(h[i])-.01 for i in q),'gana C',sum(f(c[i])>f(h[i])+.01 for i in q),'en blanco C',sum(c[i][1]==0 for i in q),'en blanco hoy',sum(h[i][1]==0 for i in q))
H=D_['Hoy (54)'];X=D_['C 3 %']
for i in q[:45]: d=I[D[i]]; print(f"{f(h[i]):.2f}>{f(c[i]):.2f}",d['a'][:22],'| libre',ref[D[i]],'| hoy',H.clasifica(d['et'],d['desc'])[0],'| C',X.clasifica(d['et'],d['desc']),'|',[e for e,_ in d['et']][:9])
