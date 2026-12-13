"""Run from the repository root with numpy, scipy and ffmpeg."""
import subprocess
import numpy as np
from scipy.signal import butter,sosfilt
sr=48000
t=np.arange(int(sr*2.96))/sr
rng=np.random.default_rng(803)
def osc(f):
 return np.sin(np.cumsum(2*np.pi*(f+0*t)/sr))
def env(time,a,d):
 u=np.maximum(0,t-time)
 return (1-np.exp(-u/a))*np.exp(-u/d)
def peak(time,length):
 return np.exp(-((t-time)/length)**2)
def air(l,h):
 v=sosfilt(butter(3,[l,h],btype='bandpass',fs=sr,output='sos'),rng.standard_normal(len(t)))
 return v/v.std()
def bell(freq,pos,decay):
 return sum((1/k)*osc(freq*k)*env(pos,.007,decay/k) for k in [1,2.002,3.017,5.13])
def ss(x):
 x=np.clip(x,0,1)
 return x*x*(3-2*x)
click=(.32*osc(846)+.2*osc(1650)+.33*air(500,5100))*env(.00,.0008,.036)
charge=.16*bell(554.36,.04,.5)+.13*bell(830.61,.14,.65)+.1*bell(1108.73,.35,.55)
freq=110+320*ss((t-.15)/1.34)**2
swell=peak(1.05,.46)*(.12*osc(freq)+.07*osc(freq*1.502)+.08*air(300,730))
swoosh=peak(.52,.19)*(.07*air(220,570)+.025*air(990,2500))+peak(1.41,.21)*(.24*air(95,360)+.087*air(300,1740)+.025*air(2900,6000))
arrival=env(1.423,.009,.24)*(.5*osc(63+134*np.exp(-np.maximum(0,t-1.42)*25))+.055*air(1900,6600))
arrival+=.21*bell(329.63,1.47,.53)+.17*bell(493.88,1.49,.55)+.11*bell(659.26,1.53,.47)+.065*bell(987.76,1.6,.4)
v=click+charge+swell+swoosh+arrival
pan=.37*np.sin(4.3*t)*peak(.64,.7)
stereo=np.array([v+s*pan*(charge+swell+swoosh) for s in (1,-1)])
for i,lag in enumerate([.037,.068,.095,.145,.19,.231,.29,.344]):
 for j in range(2):
  n=int(sr*(lag+.004*((i+j)%2)))
  stereo[j,n:]+=v[:-n]*.115*.81**i
stereo*=ss((t+.13)/.135)*ss((2.96-t)/.35)
v=np.tanh(1.18*stereo/np.max(abs(stereo)))*.84
for ext, codec in [('webm', 'libopus'), ('mp3', 'libmp3lame')]:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(sr),
                    '-ac', '2', '-i', '-', '-c:a', codec, '-b:a', '128k',
                    f'public/sfx/tower-warp.{ext}'], check=True,
                   input=(v.T*32767).astype('<i2').tobytes())
