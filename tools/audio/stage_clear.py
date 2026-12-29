"""the stage clear sound, drafts of the second round: python3 tools/audio/stage_clear.py <out folder> (needs ffmpeg and numpy) -> 1|2|3.wav
One breath of orchestra. Its last, open chord falls on the victory screen (BattleComponent.OUTRO_MS = 2.4 s) and rings away; no loop."""
import subprocess as sp,numpy as np,sys,os
SR=44100; OPEN=2.4; SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/audio/victory-drafts/'); G=SRC+'glint.mp3'
def load(p,*x): return np.frombuffer(sp.run(['ffmpeg','-v','error',*x,'-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()
rms=lambda a:float(np.sqrt(np.mean(a**2)+1e-15))
def fade(n,up): t=np.linspace(0,np.pi/2,n)[:,None]; return np.sin(t) if up else np.cos(t)
def bands(a):
    m=a.mean(1); W=4096; S=np.mean([np.abs(np.fft.rfft(m[i:i+W]*np.hanning(W)))**2 for i in range(0,len(m)-W,W//2)],0); f=np.fft.rfftfreq(W,1/SR); c=np.geomspace(110,9000,17); return c,np.array([10*np.log10(S[(f>=x/1.17)&(f<x*1.17)].mean()+1e-12) for x in c])
# dB per band from 110 to 9000 Hz: how low and high are balanced in a soft film cue (balance only)
WANT=np.array([6.0,11.7,7.5,9.4,9.1,9.4,5.1,1.4,0.6,-4.2,-2.9,-3.5,-5.5,-6.7,-6.2,-13.8,-8.9])
def tone(a,s=.6):
    """the balance of low and high a little towards WANT"""
    c,b=bands(a); d=WANT-b; d-=d.mean(); d=np.convolve(np.pad(d,2,'edge'),np.array([1,2,3,2,1])/9,'valid'); d=np.clip(d*s,-4,5); n=len(a); f=np.fft.rfftfreq(n,1/SR); g=10**(np.interp(np.log(np.maximum(f,20)),np.log(c),d)/20)[:,None]; print('   tone, dB per band',' '.join(f'{x:+.0f}' for x in d)); return np.fft.irfft(np.fft.rfft(a,axis=0)*g,n,axis=0)
def hall(a,wet=.22,t60=2.6):
    r=np.random.default_rng(7); n=round(t60*SR); t=np.arange(n)/SR; ir=np.zeros((n,2))
    for lo,hi,k in ((120,600,1.),(600,2500,.75),(2500,7000,.45)):
        w=np.fft.rfft(r.standard_normal((n,2)),axis=0); f=np.fft.rfftfreq(n,1/SR); w[(f<lo)|(f>=hi)]=0; ir+=np.fft.irfft(w,n,axis=0)*np.exp(-6.9*t/(t60*k))[:,None]
    ir=np.concatenate([np.zeros((round(.022*SR),2)),ir]); ir/=np.sqrt((ir**2).sum(0)); m=len(a)+len(ir); y=np.fft.irfft(np.fft.rfft(a,m,axis=0)*np.fft.rfft(ir,m,axis=0),m,axis=0); o=np.zeros((m,2)); o[:len(a)]=a; return o+wet*y
def ping(hz,at,out,lev):
    n=round(1.6*SR); t=np.arange(n)/SR; x=sum(k*np.sin(2*np.pi*hz*q*t)*np.exp(-t*z) for q,k,z in ((1,1,3.6),(2.01,.32,6),(2.99,.12,10)))*np.minimum(1,t/.004); i=round(at*SR); p=.5+.18*np.sin(hz); m=min(n,len(out)-i); out[i:i+m]+=(x[:m,None]*np.array([[1-p,p]])*2*lev)
def start(a): h=SR//50; e=np.array([rms(a[i:i+h]) for i in range(0,len(a)-h,h)]); return int(np.where(e>e.max()*.03)[0][0])*h
def lay(out,x,at): i=round(at*SR); j=max(0,-i); m=min(len(x)-j,len(out)-i-j); out[i+j:i+j+m]+=x[j:j+m]
def take(n): a=load(f'{SRC}{n}.mp3'); return a[start(a):]
HZ=lambda m:440*2**((m-69)/12)
def finish(x,notes,name):
    # grows into the open chord, which then rings away by itself
    t=np.arange(len(x))/SR; x=x*(10**(np.interp(t,[0,OPEN-.1,OPEN+.05,OPEN+.7,OPEN+1.6,OPEN+2.6,OPEN+3.4],[-4.5,-1,1,0,-6,-17,-40])/20))[:,None]
    x=tone(x); x=hall(x); x=x[:round(6.4*SR)]; w=round(1.2*SR); x[-w:]*=fade(w,False); x*=.13/rms(x[:round(5*SR)])
    g=load(G); g/=np.abs(g).max(); f=np.fft.rfftfreq(len(g),1/SR); F=np.fft.rfft(g,axis=0); F*=(1/(1+(1400/np.maximum(f,1))**4))[:,None]*(1/(1+(f/8500)**4))[:,None]; g=np.fft.irfft(F,len(g),axis=0) # only the glitter of it, no boom
    lay(x,g*.5,-.05); lay(x,g*.32,OPEN-.12)
    for k,m in enumerate(notes): ping(HZ(m),OPEN+.24+.12*k,x,.028)
    p=np.abs(x).max(); x=x*min(1,.89/p); x[:200]*=np.linspace(0,1,200)[:,None]; sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-',os.path.join(sys.argv[1],name+'.wav')],input=x.astype(np.float32).tobytes(),check=True)
    e=[20*np.log10(rms(x[i:i+SR//10])) for i in range(0,len(x)-SR//10,SR//5)]; print(name,round(len(x)/SR,2),'s peak',round(float(np.abs(x).max()),2),'|',' '.join(f'{v:.0f}' for v in e))
def piece(n,turn): # the moment its last chord begins -> 2.4 s
    a=take(n); o=np.zeros((round(6.6*SR),2)); lay(o,a,OPEN-turn); return o
if __name__=='__main__':
    os.makedirs(sys.argv[1],exist_ok=True)
    # 1: A flat - E flat - B flat
    finish(piece('clear-1',2.46),(89,94,98),'1')
    # 2: a dark C minor swell, then C minor - F - D minor - G; the open G of both together
    m,x=take('clear-2a'),take('clear-2b'); m=m/rms(m[:round(5*SR)]); x=x/rms(x[:round(3*SR)]); o=np.zeros((round(7*SR),2)); t0=OPEN-1.22; n=round(.45*SR); a=m[round(.45*SR):round((.45+t0+.45)*SR)].copy(); a[-n:]*=fade(n,False); a[:round(.2*SR)]*=fade(round(.2*SR),True); lay(o,a*.9,0)
    b=x.copy(); b[:n]*=fade(n,True); lay(o,b,t0); c=m[round(2.38*SR):].copy(); k=round(.12*SR); c[:k]*=fade(k,True); lay(o,c*.75,OPEN-.02); finish(o,(91,95,98),'2')
    # 3: G - D
    finish(piece('clear-3',2.42),(90,93,98),'3')
