"""Lee un trozo cualquiera del volcado oficial de MusicBrainz (mbdump.tar.bz2, 7,9 GB) sin bajarlo entero:
los bloques de bzip2 son independientes, así que basta pedir un rango y arrancar en la siguiente marca de bloque."""
import bz2,subprocess,sys
U='https://data.metabrainz.org/pub/musicbrainz/data/fullexport/20261226-002605/mbdump.tar.bz2'
M=0x314159265359
def rango(a,n):
    return subprocess.run(['curl','-sS','-m','50','-A','genre-study/1.0','-r',f'{a}-{a+n-1}',U],capture_output=True,check=True).stdout
def texto(a,n):
    d=rango(a,n); mejor=None
    for s in range(8):
        pat=[(M>>(40-8*i))&255 for i in range(6)]
        # los 48 bits de la marca, desplazados s bits: se buscan los 5 bytes centrales
        v=(M<<(8-s))&((1<<56)-1) if s else M<<8
        b=v.to_bytes(7,'big'); medio=b[1:6]
        i=0
        while True:
            i=d.find(medio,i)
            if i<0: break
            ini=(i-1)*8+s
            if ini>=0:
                x=int.from_bytes(d[ini//8:ini//8+7],'big')>>(8-ini%8)&((1<<48)-1)
                if x==M and (mejor is None or ini<mejor): mejor=ini
            i+=1
    if mejor is None: return b''
    s=mejor%8; r=d[mejor//8:]
    if s:
        e=int.from_bytes(r,'big'); L=len(r)*8
        e=(e<<s)&((1<<L)-1); r=e.to_bytes(len(r),'big')
    z=bz2.BZ2Decompressor(); out=b''
    try: out=z.decompress(b'BZh9'+r)
    except Exception as ex: print('err',ex,file=sys.stderr)
    return out
if __name__=='__main__':
    T=7893776518
    for p in map(float,sys.argv[1:]):
        t=texto(int(T*p),1000000); l=t.split(b'\n')
        i=t.find(b'ustar')
        print(p,len(t),l[1][:110] if len(l)>1 else t[:50], b'ustar' in t and t[max(0,i-257):i-157].strip(b'\0'))
