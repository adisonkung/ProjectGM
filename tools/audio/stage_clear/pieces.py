"""the stage clear sound, third round: three written melodies for a recorded orchestra
VSCO=<clone of github.com/sgossner/vsco-2-ce> python3 tools/audio/stage_clear/pieces.py <out folder> (needs ffmpeg, numpy, scipy) -> 1|2|3.wav
A quick run upward, a climbing tune, timpani roll and cymbal, and the big chord after 2.4 s. Piece 3 is in the game: it begins with the
victory screen. After a change: 3.wav, 6.2 s of it, to assets/audio/victory/stage-clear.flac, then export.py."""
import sys; from play import *
B=.6; ARR=4 # beats of .6 s: the arrival, beat 4, is 2.4 s
P=L+'Percussion/'; V=L+'VSCO 1 Percussion/varMetal/Cymbals/'
def gliss(m,scale,lo,hi,t0,t1,g):
    ns=[n for n in range(lo,hi+1) if n%12 in scale]; 
    for i,n in enumerate(ns): u=(i/len(ns))**.85; m.note('hp',n,(t0+(t1-t0)*u)*B,.9,.55+.35*u,g-5+6*u,-.35+.5*u,rel=.5)
TI=None
def timp():
    global TI
    if TI is None:
        TI={}
        for p in glob.glob(P+'Timpani/*Hit_v[34]_rr1*.wav')+glob.glob(P+'Timpani/Rolls/*v5*.wav')+glob.glob(P+'Timpani/Rolls/*v4*.wav'):
            a=raw(p).mean(1); e=np.sqrt(np.convolve(a**2,np.ones(882)/882,'same')); on=int(np.argmax(e>.3*e.max())); x=a[on+4000:on+4000+32768]; x=np.pad(x,(0,32768-len(x)))*np.hanning(32768); S=np.abs(np.fft.rfft(x,1<<18)); f=np.fft.rfftfreq(1<<18,1/SR); i=(f>60)&(f<220); TI[p]=69+12*np.log2(f[i][np.argmax(S[i])]/440)
    return TI
def drum(m,root,t,g,roll=None):
    c=[(abs((v-root+6)%12-6)+abs(v-root)*.05,p,v) for p,v in timp().items() if ('Roll' in p)==bool(roll)]; _,p,v=min(c); d=((root-v+6)%12)-6; r=2**(d/12)
    if not roll: return m.shot(p,t*B,g,.15,rate=r)
    a=raw(p); i=np.arange(0,int((len(a)-1)/r))*r; a=np.stack([np.interp(i,np.arange(len(a)),a[:,c]) for c in(0,1)],1); e=np.sqrt(np.convolve(a.mean(1)**2,np.ones(4410)/4410,'same')); s=int(np.argmax(e>.5*e.max())); n=round(roll*B*SR); x=a[s:s+n]/e.max(); u=np.linspace(0,1,len(x)); m.add('perc',x*(db(g)*(.12+.88*u**1.7))[:,None],t*B)
def orchestra(S,bed=None):
    m=Mix(7.2); mel=S['mel']; end=mel[-1]
    # the tune: violins in octaves with a sharp edge on every note, flute above, horns below from the second beat
    for b,n,d in mel:
        t=b*B; D=d*B; last=b>=ARR; v=.95 if last else .8
        top=n if n<=89 else n-12
        for w,pan in ((0,-.45),(1,-.2)): m.note('vln',top,t,D*1.02,v,-1 if last else 2,pan,rel=.12 if not last else .5,early=.05,which=w)
        m.note('vln',top-12,t,D*1.02,v,-5 if last else -1,-.35,rel=.12 if not last else .5,early=.05); m.note('vlns',top,t,.2,.95,1,-.3); m.note('vlns',top-12,t,.2,.95,-2,-.3)
        m.note('fl' if d>=.5 else 'fls',min(n,95),t,D,.9,-4 if last else 0,.05,rel=.15,early=.02); 
        if 1: m.note('gl',n if n>=79 else n+12,t,1.2,.8,-17 if not last else -13,.3,rel=.8)
        if b>=1: m.note('hn',n-12 if n-12<=78 else n-24,t,D,.75 if not last else .95,-7 if last else -3,.35,rel=.16 if not last else .5,early=.05)
        if b<1: m.note('hp',n,t,.8,.9,0,-.2,rel=.5); m.note('hp',n+12,t,.8,.9,-3,.1,rel=.5)
    # harmony
    for b,d,bass,low,mid,high in S['chords']:
        t=b*B; D=d*B; big=b>=ARR; v=.95 if big else .72; rel=.6 if big else .14
        for n in low: m.note('tb',n,t,D,v,-8 if big else -13,.5,rel=rel,early=.02); m.note('tbs',n,t,.25,.9,-9 if big else -11,.5)
        for i,n in enumerate(mid):
            m.note('hn',n,t,D,v,-8 if big else -15,.2+.12*i,rel=rel,early=.04); m.note('hns',n,t,.25,.85,-8 if big else -11,.2+.12*i); m.note('vla',n,t,D,v,-9 if big else -14,.1,rel=rel,early=.06)
        for n in high: m.note('tp',n,t,D*(.8 if big else 1),.9 if big else .6,-10 if big else -14,.55,rel=rel*.8,early=.02); m.note('tps',n,t,.2,.9,-12,.55)
        m.note('tu',bass+12 if bass<34 else bass,t,D,v,-9,.45,rel=rel,early=.03)
        for k,o in (('cb',0),('vc',12)): 
            x=bass+o; x=x if x>=(30 if k=='cb' else 36) else x+12; m.note(k,x,t,D,v,-5 if big else -7,.4,rel=rel,early=.06)
        if big:
            for n in mid: m.note('vln',n+12,t,D,.9,-9,-.3,rel=.6,early=.05); m.note('vlnt',n+12,t,D,.8,-13,-.4,rel=.6,early=.05)
    # motor: sixteenths of violas and cellos carry it forward
    for b in np.arange(1,ARR,.25):
        c=[x for x in S['chords'] if x[0]<=b][-1]; seq=[c[4][0],c[4][1],c[4][2],c[4][1]]; n=seq[int(round(b*4))%4]; u=(b-1)/3; m.note('vlas',n,b*B,.12,.6+.35*u,-12+5*u,.12); m.note('vcs',n-12 if n-12>=36 else n,b*B,.12,.6+.35*u,-11+5*u,.35)
    # what makes it an arrival
    m.shot(P+'susCymb1-cresc-Median_v1.wav',(ARR-.03)*B,-8,.1,peak=True,start=1.5,cut=.05); m.shot(P+'cymbal-crash1_ff_rr1.wav',ARR*B,-3,-.1); m.shot(P+'cymbal-crash1_mp_rr1.wav',0,-11,-.1); m.shot(P+'BellTree_Stroke2_v1_Sum.wav',.1,-15,.3)
    drum(m,S['chords'][0][2]+12,0,-5); drum(m,S['dom']+12,ARR-1.25,-4,roll=1.22); drum(m,S['chords'][-1][2]+12,ARR,0)
    gliss(m,S['scale'],S['gl'][0],S['gl'][1],2.9,3.97,-8)
    for i,n in enumerate(S['after']): m.note('gl',n,(ARR+.5+.25*i)*B,1.5,.6,-19,.25,rel=.9); m.note('hp',n-12,(ARR+.5+.25*i)*B,1.2,.6,-13,-.1,rel=.7)
    if bed is not None: m.add('bed',bed,0)
    o=master(m); t=np.arange(len(o))/SR; o*=(10**(np.interp(t,[0,ARR*B,ARR*B+1.3,ARR*B+2.6,ARR*B+4,7.2],[0,0,-2.5,-9,-26,-70])/20))[:,None]; return o,m
S={
 '1':dict(mel=[(0,75,.25),(.25,80,.25),(.5,82,.25),(.75,84,.25),(1,87,.75),(1.75,86,.25),(2,82,.5),(2.5,84,.25),(2.75,86,.25),(3,87,.5),(3.5,84,.25),(3.75,86,.25),(4,89,2.7)],
   chords=[(0,1.9,32,[44,51],[60,63,68],[]),(2,.92,39,[46,55],[58,63,67],[]),(3,.42,39,[51,55],[58,63,67],[]),(3.5,.42,41,[53,57],[60,65,69],[72]),(4,2.7,34,[46,53,58],[62,65,70],[74,77])],dom=41,scale={10,0,2,3,5,7,9},gl=(60,101),after=[89,94,98,101]),
 '2':dict(mel=[(0,67,.25),(.25,72,.25),(.5,74,.25),(.75,75,.25),(1,79,.75),(1.75,77,.25),(2,81,.5),(2.5,84,.5),(3,86,.5),(3.5,88,.25),(3.75,90,.25),(4,91,2.7)],
   chords=[(0,1.9,36,[48,55],[60,63,67],[]),(2,.92,41,[48,53],[60,65,69],[]),(3,.42,38,[50,57],[62,65,69],[]),(3.5,.42,38,[50,57],[60,66,69],[74]),(4,2.7,31,[43,50,59],[62,67,71],[74,79])],dom=38,scale={7,9,11,0,2,4,6},gl=(59,98),after=[91,95,98,103]),
 '3':dict(mel=[(0,72,.25),(.25,75,.25),(.5,80,.25),(.75,82,.25),(1,84,.75),(1.75,82,.25),(2,86,.5),(2.5,84,.25),(2.75,86,.25),(3,89,.5),(3.5,86,.25),(3.75,89,.25),(4,88,2.7)],
   chords=[(0,1.9,32,[44,51],[60,63,68],[]),(2,.92,34,[46,53],[62,65,70],[]),(3,.42,34,[46,53],[62,65,70],[]),(3.5,.42,43,[50,55],[62,65,71],[74]),(4,2.7,36,[48,55],[64,67,72],[76,79])],dom=43,scale={0,2,4,5,7,9,11},gl=(59,98),after=[88,91,96,100])}
def bed1():
    a=wav(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../assets/audio/victory-drafts/clear-1.mp3')); h=SR//50; e=np.array([rms(a[i:i+h]) for i in range(0,len(a)-h,h)]); a=a[int(np.where(e>e.max()*.03)[0][0])*h:]; a=a/rms(a[:SR*5]); a=a[round(.06*SR):]; t=np.arange(len(a))/SR; duck=np.interp(t,[0,2.0,2.15,2.36,2.42,9],[1,1,.35,.35,1,1]); return a*duck[:,None]
def run(k):
    o,m=orchestra(S[k]); 
    if k=='1':
        b=bed1(); n=min(len(b),len(o)); q=rms(o[round(2.5*SR):round(4*SR)]); t=np.arange(n)/SR; o[:n]+=b[:n]*q*.5*(10**(np.interp(t,[0,3.7,5,6.4,7.2],[0,-1.5,-7,-24,-70])/20))[:,None]
    t=np.arange(len(o))/SR; o*=(10**(np.interp(t,[0,.25,.5,1.5,2.3,2.39,2.41,7.2],[-1,-3,-5.5,-4.5,-2.5,-2.5,0,0])/20))[:,None]
    o*=.17/rms(o[round(2.4*SR):round(3.6*SR)]); o=np.tanh(o*1.05)/1.05; w=round(.8*SR); o[-w:]*=np.linspace(1,0,w)[:,None]; save(o,os.path.join(sys.argv[1],f'{k}.wav')); lev=[20*np.log10(rms(o[i:i+SR//5])) for i in range(0,len(o)-SR//5,SR//5)]
    print(k,'peak',round(float(np.abs(o).max()),2),' '.join(f'{x:.0f}' for x in lev)); print('   groups at the arrival, dB:',' '.join(f"{g}{20*np.log10(rms(x[round(2.4*SR):round(3.4*SR)])):.0f}" for g,x in sorted(m.dry.items())))
if __name__=='__main__':
    os.makedirs(sys.argv[1],exist_ok=True)
    import concurrent.futures as cf
    with cf.ProcessPoolExecutor(3) as ex: list(ex.map(run,S))
