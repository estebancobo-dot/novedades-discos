import re,zlib
src=open('/tmp/claude-0/s/053082893942/scratchpad/pistas/compara.py').read().split('c=Counter();')[0]; exec(src)
from scraper.config import cargar_config
from scraper.idioma import motivo_idioma
from scraper import consolidar
cfg=cargar_config(); reg=cfg['reglas']; c=Counter(); ej=defaultdict(list); tam=[]
antes=[dict(d) for d in D]
for d in D:
    eds=P.get(d.get('mbid') or '')
    if eds:
        t=elige(eds,None); tam.append(len(zlib.compress(json.dumps([[p[2],round((p[3] or 0)/1000)] for p in t],ensure_ascii=False,separators=(',',':')).encode(),9)))
        if not d.get('canciones'):
            c['nuevos']+=1; d['canciones']=[{'t':p[2],'s':p[3] and round(p[3]/1000)} for p in t]; c['sin alguna duración']+=not all(p[3] for p in t)
            c['pistas distintas de d.pistas']+=bool(d.get('pistas') and d['pistas']!=len(t))
            m=motivo_idioma(dict(d),reg); c[m or 'se queda']+=1
            if m: ej[m].append(d['artista']+' – '+d['titulo'])
print(c); [print(k,len(v),v[:25]) for k,v in ej.items()]
import inspect; k=[x for x in reg if 'sencillo' in x or 'cancion' in x]; print(k, [x for x in cfg['consolidacion'] if 'canc' in x])
for nombre in ('cancion_suelta','canciones_sueltas'):
    z=reg.get(nombre) or cfg['consolidacion'].get(nombre)
    if z: a=consolidar.canciones_sueltas(antes,z); b=consolidar.canciones_sueltas(D,z); print('sueltas',len(a),len(b),b-a)
print('bytes por disco',sum(tam)/len(tam),'→ 523.255 discos',sum(tam)/len(tam)*523255/1e6,'MB')
