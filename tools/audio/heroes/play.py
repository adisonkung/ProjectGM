"""mixes the sounds of one hero action (cues.py) in memory; `python3 tools/audio/heroes/play.py <action> <out.wav>` writes it"""
import subprocess as sp,numpy as np,os,sys,functools
from cues import CUES,TONE
SR=44100; ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../assets/audio/')
def path(n): return next(p for p in (f'{ROOT}{d}/{n}.mp3' for d in ('heroes','monsters','relics')) if os.path.exists(p))
WHOOSH=('twirl','swift','jab','spin')
def hall(a,wet,secs=1.3):      # the room of a stone hall: noise that dies away, without its brightest part
    n=round(secs*SR); r=np.random.default_rng(7).normal(size=(n,2))*np.exp(-np.linspace(0,6.5,n))[:,None]; r=np.apply_along_axis(lambda c:np.convolve(c,np.hanning(15)/8,'same'),0,r); r[:round(.012*SR)]=0
    m=len(a)+n; w=np.fft.irfft(np.fft.rfft(a,m,axis=0)*np.fft.rfft(r,m,axis=0),m,axis=0); w*=np.sqrt((a**2).mean()/((w[:len(a)]**2).mean()+1e-12)); return (np.pad(a,((0,n),(0,0)))+w*wet).astype(np.float32)
def loud(a): h=SR//50; e=np.sqrt(np.array([np.mean(a[i:i+h]**2) for i in range(0,len(a)-h,h)])+1e-12); return np.sort(e)[-6:].mean()
@functools.lru_cache(None)
def sound(n):
    hp=220 if n.startswith(WHOOSH) else 80; tone,drive,wet=(list(TONE.get(n,()))+['',0,0][len(TONE.get(n,())):])
    raw=sp.run(['ffmpeg','-v','error','-i',path(n),'-af',(tone+',' if tone else '')+('' if drive else f'highpass=f={hp}:p=2,')+'acompressor=threshold=-20dB:ratio=3:attack=4:release=90:makeup=2','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.float32).reshape(-1,2).copy()
    if drive:                   # deep sounds get overtones, a phone speaker plays nothing below 200 Hz
        a=np.tanh(a/loud(a)*drive); X=np.fft.rfft(a,axis=0); f=np.fft.rfftfreq(len(a),1/SR); a=np.fft.irfft(X*(1/(1+(75/np.maximum(f,1))**4)*(1+.9*np.exp(-np.log2(np.maximum(f,1)/600)**2/2)))[:,None],len(a),axis=0).astype(np.float32)
    a*=.2/loud(a); a=np.tanh(a/.85)*.85; f=int(.12*SR); a[-f:]*=np.linspace(1,0,f)[:,None]
    h=SR//100; e=np.array([np.mean(a[i:i+h]**2) for i in range(0,len(a)-h,h)]); return (hall(a,wet) if wet else a),int(np.argmax(e))/100
def pitch(a,k): i=np.arange(0,len(a)-1,k); j=i.astype(int); t=(i-j)[:,None]; return (a[j]*(1-t)+a[j+1]*t).astype(np.float32)
LEVEL=lambda n:.62 if n.startswith('basic') else 1.
def action(n,cues,dur,lead=.2):
    y=np.zeros((round(dur*SR),2),np.float32)
    for c in cues:
        if c[0]=='hush':        # everything so far steps back just before the big hit: (hush, second, how long, what stays)
            i,k=round((lead+c[1])*SR),round(c[2]*SR); y[i-SR//20:i]*=np.linspace(1,c[3],SR//20)[:,None]; y[i:i+k]*=c[3]; y[i+k:]*=c[3]; continue
        s,t,g,q,skip=list(c)+[1,0][len(c)-3:]
        a,pk=sound(s); a=a[round(skip*SR):]; pk=max(0,pk-skip)
        if skip: a=a.copy(); a[:SR//100]*=np.linspace(0,1,SR//100)[:,None]
        if q!=1: a=pitch(a,q); pk/=q
        t0=float(t[1:])-pk if isinstance(t,str) else t
        i=round((lead+t0)*SR); 
        if i<0: a=a[-i:]; i=0
        m=min(len(a),len(y)-i)
        if m>0: y[i:i+m]+=a[:m]*g
    f=round(.15*SR); y[-f:]*=np.linspace(1,0,f)[:,None]; return y*LEVEL(n)
if __name__=='__main__':
    y=np.tanh(action(sys.argv[1],CUES[sys.argv[1]],5)*.85)*.8
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-',sys.argv[2]],input=y.astype(np.float32).tobytes(),check=True)
