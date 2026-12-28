"""mixes the sounds of one hero action (cues.py) in memory; `python3 tools/audio/heroes/play.py <action> <out.wav>` writes it"""
import subprocess as sp,numpy as np,os,sys,functools
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../assets/audio/heroes/'); SR=44100
def path(n): return f'{SRC}{n}.mp3'
WHOOSH=('twirl','swift','jab','spin')
@functools.lru_cache(None)
def sound(n):
    hp=220 if n.startswith(WHOOSH) else 80
    raw=sp.run(['ffmpeg','-v','error','-i',path(n),'-af',f'highpass=f={hp}:p=2,acompressor=threshold=-20dB:ratio=3:attack=4:release=90:makeup=2','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.float32).reshape(-1,2).copy(); h=SR//50; e=np.sqrt(np.array([np.mean(a[i:i+h]**2) for i in range(0,len(a)-h,h)])+1e-12)
    a*=.2/np.sort(e)[-6:].mean(); a=np.tanh(a/.85)*.85; f=int(.12*SR); a[-f:]*=np.linspace(1,0,f)[:,None]
    h=SR//100; e=np.array([np.mean(a[i:i+h]**2) for i in range(0,len(a)-h,h)]); return a,int(np.argmax(e))/100
def pitch(a,k): i=np.arange(0,len(a)-1,k); j=i.astype(int); t=(i-j)[:,None]; return (a[j]*(1-t)+a[j+1]*t).astype(np.float32)
LEVEL=lambda n:.62 if n.startswith('basic') else 1.
def action(n,cues,dur,lead=.2):
    y=np.zeros((round(dur*SR),2),np.float32)
    for c in cues:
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
    import cues
    y=np.tanh(action(sys.argv[1],cues.CUES[sys.argv[1]],5)*.85)*.8
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-',sys.argv[2]],input=y.astype(np.float32).tobytes(),check=True)
