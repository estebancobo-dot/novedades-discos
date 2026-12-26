import subprocess,sys,time,os,shutil,queue
from concurrent.futures import ThreadPoolExecutor
R='/home/user/novedades-discos'; W='/tmp/claude-0/s/053082893942/scratchpad/mutd'
src=open('/tmp/claude-0/s/053082893942/scratchpad/aud616/d/mutantes.py').read(); src=src[:src.index("a=int(sys.argv[1])")]
g={'__file__':'/x/y.py'}; exec(src,g); P=g['P']; TP=['tests/test_pipeline_situaciones.py']+g['TP']
V={'P09':('            self.estado.setdefault("avisos", []).append(f"{nombre}: falló (código {r}); no es crítica y la ejecución siguió")','            pass'),
'P04':('argv.append("--incremental" if estado["modo"] == "incremental" else "--fusionar")','argv += ["--incremental"] if estado["modo"] == "incremental" else []'),
'P05':('argv.append("--incremental" if estado["modo"] == "incremental" else "--fusionar")','argv.append("--fusionar")'),
'P06':('for k in ("solo", "fechas") if','for k in ("fechas",) if'),'P07':('for k in ("solo", "fechas") if','for k in ("solo",) if'),
'P08':('if r != 0 and nombre not in fases_no_criticas(self.config):','if r != 0:'),
'P10':('        if _PARANDO.is_set():\n            return self.parcial(None)\n        if nombre == "validar"','        if nombre == "validar"'),
'P11':('if nombre == "validar" and _pers(self.config).get("se_rehace")','if False and _pers(self.config).get("se_rehace")'),
'P16':('fase["estado"], self.estado["renovada"] = "hecha", ahora()','fase["estado"] = "hecha"'),
'P17':('            git_guardar(f"Datos ({self.modo}): ejecución terminada", config=self.config)','            guardar_cierre(self.estado, f"Datos ({self.modo}): ejecución terminada", self.config)'),
'P18':('            registrar_metricas(self.estado, self.config)\n','            pass\n'),
'P20':(', ":(exclude,glob)**/*.db-wal", ":(exclude,glob)**/*.db-shm"',''),
'P24':('if r == codigo_parcial(self.config) or (_PARANDO.is_set() and r != 0):','if _PARANDO.is_set() and r != 0:'),
'P26':('                punto_de_control(f"Datos ({self.modo}): la fase {nombre} ha fallado (código {r})", self.p, self.config)','                pass'),
'V1':('for k in ("inicio", "renovada", "parada")','for k in ("inicio",)')}
M=[]
for n,f,v,x,t in g['M']:
    k=n.split()[0]
    if k in V: v,x=V[k]
    if f==P: t=TP
    M.append((n,f,v,x,t))
sel=sys.argv[1:] 
if sel: M=[m for m in M if m[0].split()[0] in sel]
C=queue.Queue(); fich=[x for x in subprocess.run(['git','ls-files','-co','--exclude-standard'],cwd=R,capture_output=True,text=True).stdout.split('\n') if x and not x.startswith(('docs/capturas','.claude'))]
for i in range(4):
    d=f'{W}/c{i}'; shutil.rmtree(d,ignore_errors=True)
    for x in fich:
        if os.path.isfile(f'{R}/{x}'): os.makedirs(os.path.dirname(f'{d}/{x}'),exist_ok=True); shutil.copy(f'{R}/{x}',f'{d}/{x}')
    for c in (['init','-q'],['add','-A'],['-c','user.name=x','-c','user.email=x@x','commit','-qm','x']): subprocess.run(['git',*c],cwd=d,check=True)
    os.makedirs(d+'/site/data',exist_ok=True); open(d+'/site/data/discos.json','w').write('{}')
    C.put(d)
def uno(m):
    n,f,v,x,t=m; d=C.get(); p=f'{d}/{f}'; s=open(p).read(); t0=time.time()
    try:
        if s.count(v)<1: return n,'NO ESTÁ',''
        open(p,'w').write(s.replace(v,x,1)) if v else 0
        r=subprocess.run([sys.executable,'-m','pytest','-q','-x','-p','no:xdist',*t],cwd=d,env={**os.environ,'PYTHONPATH':d},capture_output=True,text=True,timeout=900)
        malo=[l for l in r.stdout.splitlines() if l.startswith(('FAILED','ERROR'))]
        return n,('cazada' if r.returncode else 'ESCAPA'),(malo[:1] or r.stdout[-200:] if r.returncode else ''),round(time.time()-t0)
    except subprocess.TimeoutExpired: return n,'cazada','colgada'
    finally: open(p,'w').write(s); C.put(d)
if not sel: M.insert(0,('LIMPIO',P,'','',TP))
with ThreadPoolExecutor(4) as ex:
    for x in ex.map(uno,M): print(*x,flush=True)
