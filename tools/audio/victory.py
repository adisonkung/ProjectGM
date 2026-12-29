"""the victory music, drafts: python3 tools/audio/victory.py <out folder> (needs ffmpeg and numpy) -> grand|rock|elegant.wav and loops.json
One piece per take: its own last chord + glitter when the last foe falls, a swell, the theme exactly when the victory screen opens
(BattleComponent.OUTRO_MS = 2.4 s), then eight bars that go round without a seam. Asked for with victory.prompts.json (ElevenLabs music)."""
import subprocess as sp,numpy as np,json,sys,os
SR=44100; OPEN=2.4; SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/audio/victory-drafts/')
def load(p,af=''): return np.frombuffer(sp.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR)]+(['-af',af] if af else [])+['-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()
rms=lambda a:float(np.sqrt(np.mean(a**2)))
def fade(n,up): t=np.linspace(0,np.pi/2,n)[:,None]; return np.sin(t) if up else np.cos(t)
def attack(a,t,back=.12,on=.2):
    """the sample where the blow near t really starts"""
    i0=round((t-back)*SR); h=SR//500; e=np.array([rms(a[i:i+h]) for i in range(i0,round((t+on)*SR),h)]); return i0+int(np.argmax(e>.4*e.max()))*h
S={'grand':dict(f='grand',bpm=100,h0=1.2,end=12,loop=(4,12),af='highpass=f=35'),'rock':dict(f='rock',bpm=150,h0=1.6,end=16,loop=(8,16),af='highpass=f=35,highshelf=f=5500:g=-2'),'elegant':dict(f='elegant',bpm=100,h0=2.4,end=12,loop=(4,12),af='highpass=f=35')}
G=load(SRC+'glint.mp3','highpass=f=45,highshelf=f=6000:g=-4'); G/=np.abs(G).max(); h=SR//200; e=np.array([rms(G[i:i+h]) for i in range(0,SR//2*2,h)]); boom=next(i for i,x in enumerate(e) if x>.45*np.sort(e)[-30:].mean())*h
def build(k):
    s=S[k]; a=load(f"{SRC}{s['f']}.mp3",s['af']); bar=240/s['bpm']; hook=attack(a,s['h0']); at=lambda b: hook+round(b*bar*SR); print(k,s['f'],'theme starts at',round(hook/SR,3),'asked',s['h0'])
    a*=.16/rms(a[at(0):at(8)]); o=round(OPEN*SR); L0,L1=s['loop']; n=round(.045*SR)
    out=np.zeros((o+at(L1)-at(0),2),np.float32); pre=min(hook,o); sw=a[hook-pre:hook].copy(); u=10**(np.linspace(11,3,pre)/20); sw*=u[:,None]; out[o-pre:o]=sw; k0=round(.05*SR); out[o-pre:o-pre+k0]*=fade(k0,True); out[o:]=a[at(0):at(L1)]
    # the ring closes: just before the last bar line the sound turns into what stands before the first bar of the loop
    out[-n:]=out[-n:]*fade(n,False)+a[at(L0)-n:at(L0)]*fade(n,True)
    # a little calmer once the theme has been heard
    calm=o+at(L0)-at(0); w=round(bar*SR); g=np.ones(len(out)); g[calm:]=10**(-2.5/20); g[calm-w//4:calm]=np.linspace(1,g[calm],w//4); out*=g[:,None]
    x=attack(a,s['h0']+s['end']*bar); c=a[x-round(.004*SR):x+o].copy(); q=round(1.1*SR); c[-q:]*=fade(q,False); c[:80]*=np.linspace(0,1,80)[:,None]; c*=.2/rms(c[:SR//2]); z=min(len(c),o); out[:z]+=c[:z]*.95
    # the same chord backwards draws the listener into the theme (no empty moment before it)
    m=round(1.5*SR); rv=a[x:x+m][::-1].copy(); rv*=np.linspace(0,1,m)[:,None]**1.6; rv*=.07/rms(rv[-SR//5:]); out[o-m:o]+=rv
    gl=G[boom-round(.004*SR):]; out[:len(gl)]+=gl*.28
    pk=np.abs(out).max(); out=np.tanh(out*1.05)/1.05 if pk>.95 else out
    ls,le=calm/SR,len(out)/SR; print('   length',round(le,2),'loop',round(ls,3),'to',round(le,3),'peak',round(float(np.abs(out).max()),2)); return out,calm
def seam(out,calm):
    W=1024; two=np.concatenate([out,out[calm:calm+SR*4]]).mean(1); F=np.array([np.log1p(50*np.abs(np.fft.rfft(two[i:i+W]*np.hanning(W)))) for i in range(calm,len(two)-W,W//2)]); d=np.abs(np.diff(F,axis=0)).mean(1); j=(len(out)-calm)//(W//2); bars=d[j-3:j+4].max(); print('   change at the seam',round(float(bars),3),'usual',round(float(np.median(d)),3),'strongest beats',round(float(np.percentile(d,99)),3))
if __name__=='__main__':
    R={}; D=os.path.join(sys.argv[1],''); os.makedirs(D,exist_ok=True)
    for k in S:
        out,calm=build(k); seam(out,calm); R[k]=dict(loopStart=calm/SR,loopEnd=len(out)/SR)
        sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-',f'{D}{k}.wav'],input=out.astype(np.float32).tobytes(),check=True)
    json.dump(R,open(D+'loops.json','w'))
