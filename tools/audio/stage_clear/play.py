import numpy as np,os,re,glob,subprocess as sp,sys,json
from scipy.signal import fftconvolve,butter,sosfilt
from orch import L,SR,KIT,table,wav
T=table(); BANK={}; R=np.random.default_rng(11)
for k,(d,_) in KIT.items():
    b={}
    for p,(m,on,lv) in T.items():
        if os.path.dirname(p)!=L+d: continue
        o=re.search(r'_([A-G]#?)(\d)(?=[_.])',os.path.basename(p)); from_name=12*(int(o[2])+(1 if k=='hp' else 2))+dict(zip('C C# D D# E F F# G G# A A# B'.split(),range(12)))[o[1]]
        cents=m-round(m); b.setdefault(from_name,[]).append((lv,p,on,from_name+(cents if abs(cents)<.45 else 0)))
    BANK[k]={m:sorted(v) for m,v in b.items()}
CACHE={}
def raw(p):
    if p not in CACHE: CACHE[p]=wav(p)
    return CACHE[p]
db=lambda x:10**(x/20)
class Mix:
    def __init__(s,secs): s.n=round(secs*SR); s.dry={}
    def bus(s,k): return s.dry.setdefault(k,np.zeros((s.n,2)))
    def add(s,k,x,t):
        i=round(t*SR); j=max(0,-i); m=min(len(x)-j,s.n-i-j)
        if m>0: s.bus(k)[i+j:i+j+m]+=x[j:j+m]
    def note(s,kind,midi,t,dur,v=.7,g=0.,pan=0.,rel=.22,soft=None,early=0.,bus=None,which=0):
        near=sorted(BANK[kind],key=lambda m:abs(m-midi)+(.01 if m<midi else 0)); m0=near[min(which,len(near)-1)]
        if abs(m0-midi)>7: m0=near[0]
        ls=BANK[kind][m0]; lv,p,on,true=ls[min(len(ls)-1,int(v*len(ls)))]; a=raw(p); r=2**((midi-true)/12); st=max(0,on-round(.012*SR)); need=int((dur+rel*4+.1)*SR*r)+2; y=a[st:st+need]
        idx=np.arange(0,int((len(y)-1)/r))*r; q=np.stack([np.interp(idx,np.arange(len(y)),y[:,c]) for c in(0,1)],1)/lv; mid=q.mean(1,keepdims=True); q=mid+(q-mid)*.6
        n=len(q); tt=np.arange(n)/SR; env=np.where(tt<dur,1,np.exp(-(tt-dur)/rel)); at=soft or .004; env*=np.minimum(1,tt/at); q=q*env[:,None]*db(g)*(.35+.65*v); ang=(pan+1)*np.pi/4; q=q*np.array([np.cos(ang),np.sin(ang)])*1.41; s.add(bus or kind,q,t-early+R.normal(0,.004))
    def shot(s,p,t,g=0.,pan=0.,peak=False,bus='perc',cut=None,rate=1.,start=None):
        a=raw(p); 
        if rate!=1: i=np.arange(0,int((len(a)-1)/rate))*rate; a=np.stack([np.interp(i,np.arange(len(a)),a[:,c]) for c in(0,1)],1)
        e=np.sqrt(np.convolve(a.mean(1)**2,np.ones(2205)/2205,'same')); w=int(np.argmax(e)) if peak else int(np.argmax(e>.25*e.max())); x=a/e.max()
        if start is not None: b=max(0,w-round(start*SR)); x=x[b:].copy(); w-=b; k=min(len(x),round(.08*SR)); x[:k]*=np.linspace(0,1,k)[:,None]
        if cut: k=w+round(cut*SR); x=x[:k].copy(); f=min(len(x),round(.12*SR)); x[-f:]*=np.linspace(1,0,f)[:,None]
        s.add(bus,x*db(g),t-w/SR)
def ir(t60,seed,lo=140,hi=6500):
    r=np.random.default_rng(seed); n=round(t60*1.15*SR); t=np.arange(n)/SR; f=np.fft.rfftfreq(n,1/SR); y=np.zeros((n,2))
    for a,b,k in ((lo,500,1.05),(500,1500,1.),(1500,3500,.8),(3500,hi,.5)): w=np.fft.rfft(r.standard_normal((n,2)),axis=0); w[(f<a)|(f>=b)]=0; y+=np.fft.irfft(w,n,axis=0)*np.exp(-6.9*t/(t60*k))[:,None]
    y*=np.minimum(1,t/.03)[:,None]; pre=np.zeros((round(.018*SR),2)); y=np.concatenate([pre,y]); 
    for d,g in ((.011,.5),(.017,-.4),(.026,.35),(.037,.3),(.049,-.22)): i=round(d*SR); c=r.uniform(.6,1.,2); y[i]+=c*g*np.sqrt((y**2).sum(0))*.35
    return y/np.sqrt((y**2).sum(0))
HALL=ir(2.3,5)
WET={'hn':.55,'hns':.5,'tb':.42,'tbs':.42,'tp':.42,'tps':.42,'tu':.35,'vln':.4,'vlns':.34,'vlnt':.42,'vla':.4,'vlas':.34,'vc':.34,'vcs':.3,'cb':.25,'fl':.5,'fls':.45,'pic':.5,'hp':.42,'gl':.5,'perc':.38,'bed':.12}
def rms(a): return float(np.sqrt(np.mean(a**2)+1e-15))
def master(mx,target=.12):
    dry=sum(mx.dry.values()); send=sum(x*WET.get(k,.4) for k,x in mx.dry.items()); y=np.stack([fftconvolve(send[:,c],HALL[:,c])[:mx.n] for c in(0,1)],1); o=dry+y
    # a little less wood in the middle, a little more air: as measured in soft film cues
    N=len(o); f=np.fft.rfftfreq(N,1/SR); c=np.interp(np.log2(np.maximum(f,20)),np.log2([20,200,330,700,1400,3000,6000,12000,22050]),[0,0,-3,-3.5,-.5,-1,-.5,1,0]); o=np.fft.irfft(np.fft.rfft(o,axis=0)*(10**(c/20))[:,None],N,axis=0)
    o=sosfilt(butter(2,38,'high',fs=SR,output='sos'),o,axis=0); return o
def save(o,p): sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-',p],input=o.astype(np.float32).tobytes(),check=True)
