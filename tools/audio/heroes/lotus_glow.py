"""Lin Xue's basic attack: a soft glow that swells and fades, nothing is struck. In G, the key of her Spirit Mend
python3 tools/audio/heroes/lotus_glow.py [folder] (needs ffmpeg and numpy) -> lx-glow, lx-breath, lx-bloom .mp3
glow: round tones that slide up a little and open; breath: more air than tone (alternative); bloom: the low puff where the lotus lands."""
import os,sys,subprocess as sp,numpy as np
SR=44100; HERE=os.path.dirname(os.path.abspath(__file__)); R=np.random.default_rng(3)
HZ=lambda m:440*2**((m-69)/12)
def tone(n,t,secs,rise,fall,g,slide=1.,pan=0.):   # a round tone: no overtone above the second, two voices a hair apart, soft in and out
    k=round(secs*SR); x=np.arange(k)/SR; u=x-t; env=np.where(u<0,0,np.where(u<rise,np.sin(np.clip(u/rise,0,1)*np.pi/2)**2,np.exp(-np.maximum(0,u-rise)/fall))); out=np.zeros((k,2))
    for c,d in ((0,-.035),(1,.035)):
        f=HZ(n+d-slide*np.exp(-np.maximum(0,u)/.05)); p=2*np.pi*np.cumsum(f)/SR; out[:,c]=(np.sin(p)+.12*np.sin(2*p+.6))*env*(1+(pan if c else -pan))
    return out*g
def air(t,secs,rise,fall,g,lo,hi):                 # breath: noise between two soft edges
    k=round(secs*SR); x=np.arange(k)/SR; u=x-t; f=np.fft.rfftfreq(k,1/SR); w=np.fft.rfft(R.standard_normal((k,2)),axis=0)*(1/(1+(lo/np.maximum(f,1))**6)/(1+(f/hi)**6))[:,None]; y=np.fft.irfft(w,k,axis=0); y/=np.sqrt(np.mean(y**2))
    return y*(np.where(u<0,0,np.where(u<rise,np.sin(np.clip(u/rise,0,1)*np.pi/2)**2,np.exp(-np.maximum(0,u-rise)/fall))))[:,None]*g
def room(x,wet=.3,secs=.9):
    n=round(secs*SR); r=np.random.default_rng(9).standard_normal((n,2))*np.exp(-6.9*np.arange(n)/n)[:,None]*np.minimum(1,np.arange(n)/(.02*SR))[:,None]; f=np.fft.rfftfreq(n,1/SR); r=np.fft.irfft(np.fft.rfft(r,axis=0)*(1/(1+(f/2200)**4))[:,None],n,axis=0); r/=np.sqrt((r**2).sum(0)); m=len(x)+n
    return x+wet*np.fft.irfft(np.fft.rfft(x,m,axis=0)*np.fft.rfft(r,m,axis=0),m,axis=0)[:len(x)]
def save(x,name,out):
    x=room(x); w=round(.25*SR); x[-w:]*=(np.cos(np.linspace(0,np.pi/2,w))**2)[:,None]; x*=.5/np.abs(x).max(); sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a','192k',os.path.join(out,name+'.mp3')],input=x.astype(np.float32).tobytes(),check=True)
if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../assets/audio/heroes'; os.makedirs(out,exist_ok=True)
    save(tone(67,.01,.9,.07,.13,.55,1.5)+tone(74,.03,.9,.08,.14,.6,1.2,.15)+tone(79,.06,.9,.09,.13,.32,1.,-.2)+tone(83,.08,.9,.1,.12,.1,1.,.3)+tone(86,.1,.9,.1,.13,.07,.8,-.3)+air(.01,.9,.09,.09,.1,500,1800),'lx-glow',out)
    save(tone(74,.03,.9,.1,.12,.3,2.)+tone(79,.06,.9,.1,.12,.2,2.,.2)+tone(86,.09,.9,.1,.12,.06,1.5,-.2)+air(0,.9,.11,.1,.26,450,1700),'lx-breath',out)
    save(tone(62,.0,.7,.035,.1,.5,-1.)+tone(67,.01,.7,.045,.12,.5)+tone(74,.03,.7,.05,.11,.22)+air(0,.7,.03,.07,.16,300,1200),'lx-bloom',out)
