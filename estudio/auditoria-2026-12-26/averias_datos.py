# Rompe UNA cosa cada vez en copia/ y corre solo las pruebas del módulo. «VIVE» = nadie se entera.
import subprocess,sys,os,time
B='/tmp/claude-0/s/053082893942/scratchpad/aud616/e/copia/'
T={'almacen':'test_almacen.py test_almacen_n9106.py test_datos_io.py test_cache_almacen.py test_entidades.py test_fases_yaml.py','datos_io':'test_datos_io.py test_almacen.py test_almacen_n9106.py test_n9_306.py','cache_almacen':'test_cache_almacen.py test_punto_control_completo.py',
 'ficheros':'test_ficheros.py','config':'test_config_y_datos.py test_campos.py','fusion':'test_fusion.py test_consolidar.py test_recogida_disco.py','consolidar':'test_consolidar.py test_fusion.py','recogida/disco':'test_recogida_disco.py test_consolidar.py test_config_y_datos.py','candidatos_io':'test_candidatos_io.py test_datos_io.py','validar/discos':'test_modelo.py','recoger':'test_recoger_conserva.py test_recoger_fases.py test_recogida_disco.py'}
M=eval(open(sys.argv[1]).read()); sel=sys.argv[2:] 
for n,(mod,a,b,q) in enumerate(M):
    if sel and str(n) not in sel: continue
    p=B+'scraper/'+mod+'.py'; s=open(p,encoding='utf-8').read()
    if s.count(a)<1: print(n,'NO CASA',mod,q,flush=True); continue
    open(p,'w',encoding='utf-8').write(s.replace(a,b,1)); t=time.time()
    try: r=subprocess.run([sys.executable,'-m','pytest','-q','-x','-p','no:cacheprovider','--no-header',*['tests/'+x for x in T[mod].split()]],cwd=B,capture_output=True,text=True,timeout=200,env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'}); u=r.stdout.strip().splitlines()[-1:]; f=[l for l in r.stdout.splitlines() if l.startswith('FAILED')][:1]
    except subprocess.TimeoutExpired: r=None; u=['tiempo']; f=[]
    finally: open(p,'w',encoding='utf-8').write(s)
    print(n,'VIVE ' if r and r.returncode==0 else 'cazada',mod,'|',q,'|',(f or u)[0][:110] if (f or u) else '',round(time.time()-t),'s',flush=True)
