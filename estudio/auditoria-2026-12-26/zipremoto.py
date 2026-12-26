import io,sys,zipfile,subprocess
class R(io.RawIOBase):
    def __init__(s,u): 
        s.u=u;s.p=0;h=subprocess.run(['curl','-sSLI','-m','40',u],capture_output=True,text=True).stdout.lower()
        s.n=int([x for x in h.splitlines() if x.startswith('content-length')][-1].split(':')[1]); print('tam',s.n)
    def seekable(s): return True
    def readable(s): return True
    def seek(s,o,w=0): s.p={0:o,1:s.p+o,2:s.n+o}[w]; return s.p
    def tell(s): return s.p
    def readinto(s,b):
        n=min(len(b),s.n-s.p)
        if n<=0: return 0
        d=subprocess.run(['curl','-sSL','-m','50','-r',f'{s.p}-{s.p+n-1}',s.u],capture_output=True).stdout
        b[:len(d)]=d; s.p+=len(d); return len(d)
z=zipfile.ZipFile(io.BufferedReader(R(sys.argv[1]),1<<16))
for i in z.infolist(): print(i.filename,i.file_size,i.compress_size)
if len(sys.argv)>3: open(sys.argv[3],'wb').write(z.read(sys.argv[2]))
