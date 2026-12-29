"""a small orchestra from the public domain recordings of VSCO 2 CE: every note is played by the nearest recorded one"""
import subprocess as sp,numpy as np,os,re,glob,json,tempfile,concurrent.futures as cf
from scipy.signal import fftconvolve,resample_poly
L=os.environ.get('VSCO','vsco-2-ce')+'/'; SR=44100; C=os.path.join(tempfile.gettempdir(),'vsco-pitch.json')
KIT={'vln':('Strings/Violin Section/susVib',1),'vlns':('Strings/Violin Section/Spic',1),'vlnt':('Strings/Violin Section/Trem',1),'vla':('Strings/Viola Section/susvib',1),'vlas':('Strings/Viola Section/spic',1),'vc':('Strings/Cello Section/susvib',1),'vcs':('Strings/Cello Section/spic',1),
 'cb':('Strings/Solo Contrabass/SusVib',1),'hn':('Brass/F Horn/sus',1),'hns':('Brass/F Horn/stac',1),'tp':('Brass/Trumpet/sus',1),'tps':('Brass/Trumpet/stac',1),'tb':('Brass/Tenor Trombone/sus',1),'tbs':('Brass/Tenor Trombone/stac',1),'tu':('Brass/Tuba/sus',1),'fl':('Woodwinds/Flute/susvib',1),'fls':('Woodwinds/Flute/stac',1),'pic':('Woodwinds/Piccolo/Stac',1),'hp':('Strings/Harp',1),'gl':('Percussion/Glock',1)}
PC=dict(zip('C C# D D# E F F# G G# A A# B'.split(),range(12)))
def wav(p): return np.frombuffer(sp.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2).astype(np.float64)
def measure(p):
    m=re.search(r'_([A-G]#?)(\d)(?=[_.])',os.path.basename(p)); a=wav(p).mean(1)
    if not m or len(a)<4000: return p,None
    e=np.sqrt(np.convolve(a**2,np.ones(441)/441,'same')); on=int(np.argmax(e>.2*e.max())); x=a[on+1500:on+1500+16384]; x=np.pad(x,(0,16384-len(x)))*np.hanning(16384); S=np.abs(np.fft.rfft(x,1<<17)); f=SR/(1<<17); best=None
    for o in range(0,9):
        for c in np.arange(-.6,.61,.05):
            hz=440*2**((12*(o+1)+PC[m[1]]+c-69)/12)
            if hz>4500: continue
            w=sum((S[int(round(hz*h/f))] if hz*h<9000 else 0)*.8**(h-1) for h in range(1,9)); d=sum((S[int(round(hz*(h+.5)/f))] if hz*h<9000 else 0)*.8**h for h in range(0,8)); s=w-1.1*d
            if best is None or s>best[0]: best=(s,12*(o+1)+PC[m[1]]+c)
    return p,[round(float(best[1]),2),on,float(e.max())]
def table():
    if os.path.exists(C): return json.load(open(C))
    ps=[p for d,_ in KIT.values() for p in sorted(glob.glob(L+d+'/*.wav'))]
    with cf.ProcessPoolExecutor(4) as ex: T={k:v for k,v in ex.map(measure,ps,chunksize=8) if v}
    json.dump(T,open(C,'w')); return T
if __name__=='__main__':
    T=table()
    for k,(d,_) in KIT.items():
        r=sorted({(round(v[0]),os.path.basename(p)) for p,v in T.items() if os.path.dirname(p)==L+d}); s={}
        for m,n in r: s.setdefault(re.search(r'_([A-G]#?\d)',n)[1],set()).add(m)
        print(k,len(r),' '.join(f"{n}={'/'.join(map(str,sorted(v)))}" for n,v in sorted(s.items(),key=lambda x:min(x[1]))))
