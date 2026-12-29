"""Lin Xue's basic attack: small glass bells in G, the key of her Spirit Mend
VSCO=<clone of github.com/sgossner/vsco-2-ce> python3 tools/audio/heroes/lotus_bell.py [folder] (needs ffmpeg, numpy, scipy) -> lx-wing, lx-fring, lx-ping .mp3
wing: one soft bell with its fifth; fring: four of them run up in a tenth of a second; ping: the light one where the lotus lands."""
import os,sys,subprocess as sp,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/../stage_clear')
from play import Mix,L,SR,HALL,rms; from scipy.signal import fftconvolve,butter,sosfilt
CHIMES=L+'VSCO 1 Percussion/varMetal/various/windchimes_fastAsc1.wav'
def glass(m,n,t,g,dur=.16):          # glockenspiel, the harp an octave below gives it a body, a breath of attack so it never clicks
    m.note('gl',n,t,dur,.5,g,.1,rel=.15,soft=.005); m.note('hp',n-12,t,dur*.6,.45,g-3,-.1,rel=.09,soft=.008)
def finish(m,name,out,secs,top=5200):
    x=sum(m.dry.values()); y=np.stack([fftconvolve(x[:,c],HALL[:,c])[:len(x)] for c in(0,1)],1); x=x+.22*y
    x=sosfilt(butter(1,top,'low',fs=SR,output='sos'),x,axis=0); x=sosfilt(butter(2,260,'high',fs=SR,output='sos'),x,axis=0); x=x[:round(secs*SR)]; w=round(.3*SR); x[-w:]*=(np.cos(np.linspace(0,np.pi/2,w))**2)[:,None]; x*=.5/np.abs(x).max()
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a','192k',os.path.join(out,name+'.mp3')],input=x.astype(np.float32).tobytes(),check=True)
if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../assets/audio/heroes'; os.makedirs(out,exist_ok=True)
    m=Mix(1.4); glass(m,86,.02,-1); glass(m,91,.055,-3); m.shot(CHIMES,.045,-15,.2,cut=.22,bus='gl'); finish(m,'lx-wing',out,.8)
    m=Mix(1.4); [glass(m,n,.02+.034*i,g) for i,(n,g) in enumerate(((79,-5),(83,-4),(86,-3),(91,-1)))]; m.shot(CHIMES,.04,-13,.2,cut=.28,bus='gl'); finish(m,'lx-fring',out,.85)
    m=Mix(1.4); glass(m,91,.02,-1,.12); glass(m,95,.02,-9,.1); finish(m,'lx-ping',out,.6,3000)
