"""what each action sounds like: (sound, second, level, pitch, skip) ; '!' in front of the second = its loudest moment lands there"""
def bow(t,hit,b='bow-3',w='swift-1',p='pierce-1',g=1,q=1): return [(b,t-.08,.75*g,q),(w,t+.02,.5*g,q),(p,f'!{hit}',.8*g,q)]
CUES={
'aren-s1':[('sword-2','!.36',1)],
'bailong-s1':[('jab-2','!.5',.5),('bl-s1','!.68',1)],
'bailong-s2':[('bl-s2',.42,1),('jab-2','!.57',.55)],
'bailong-ult':[('charge-2',.1,.42),('swift-3',.775,.4,.9),('twirl-2',.93,.65),('swift-3',.975,.6,.85),('jab-2','!1.14',.5),('twirl-2',1.205,.78,1.08),('swift-3',1.247,.72,.92),('jab-2','!1.4',.6,1.08),('jab-2','!1.85',.8),('dragon-1',1.74,.9),('jab-2','!2.06',.5,1.1),('swift-1',2.24,.7,.9),('slam-2',2.8,1.3)],
'fei-s1':[c for t,q in ((.2,1),(.45,1.06),(.7,.95)) for c in bow(t,round(t+.35,2),q=q)],
'fei-s2':[('fe-draw',.2,.6),('fe-s2','!.74',1.1),('pierce-1','!.97',.8,.92)],
'garrick-s2':[('swift-1','!.5',.5,.75),('gr-s2','!.57',1.15)],
'han-s1':[('swift-1','!.74',.5,.8),('hn-s1','!.87',1.15)],
'kael-s1':[('fire-1',.38,1.1)],
'kael-s2':[('kl-cross','!.36',1),('kl-cross','!.8',1.15,1.08)],
'linxue-s1':[('heal-1',.33,.6)],
'mirelle-s1':[('mf-s1','!.52',1),('ice-2',.78,.5)],
'mirelle-s2':[('ice-1',.97,.75)],
'moye-s1':[('my-cut','!.21',.9,1.05,.14),('my-petals',.3,.3),('my-cut','!.46',1,1.15,.14)],
'moye-s2':[('my-blink',.17,.8),('my-petals',.45,.35,1.1),('my-cut','!.66',1,.95,.14),('vn-glass','!.68',.45)],
'raven-s1':[('rv-cut','!.46',1),('rv-cut','!.86',1.15,.92)],
'raven-s2':[('rv-s2','!.52',1.1)],
'raven-ult':[('dr-gather',.1,.4),('rv-leap',.76,.65),('swift-1','!1.45',.6,.7),('rv-ult','!1.58',1.3)],
'sylas-s1':[('sy-aim',.15,.4,1.2),('sy-s1','!.57',1),('sy-shot','!.9',.5,.9)],
'sylas-s2':[('sy-shot','!.3',.85),('pierce-2','!.6',.45),('sy-shot','!.56',.85,1.06),('pierce-2','!.86',.45,1.06),('sy-pierce','!.95',1),('pierce-1','!1.2',.7)],
'sylas-ult':[('sy-aim',.1,.45),('sy-aim',.95,.65,1.15),('sy-ult','!1.84',1.25),('slam-1',1.85,.5,1.1)],
'tangxun-s1':[('tx-coil',.3,.6),('swift-3','!.74',.5,1.1),('tx-drill',.7,1.05,1,.42)],
'tangxun-s2':[('swift-3','!.3',.5,1.15),('tx-chain',.52,.7),('swift-3','!.54',.5,1.2),('tx-chain',.77,.75,1.07),('swift-3','!.8',.55,1.1),('tx-snap',.92,1,1,.4)],
'vaelric-s1':[('vn-draw','!.33',.95),('vn-glass','!.72',.75)],
'vaelric-s2':[('vn-cut','!.41',.85,1,.18),('vn-cut','!.66',.92,1.06,.18),('vn-cut','!.91',1,.94,.18),('vn-glass','!1.05',1)],
'yuezheng-s2':[('yz-s2','!.31',1.1)],
'draeven-s2':[('dr-gather',.22,.55),('dr-s2','!1.0',1.15)],
'draeven-ult':[('dr-gather',.1,.4,.9),('kl-rise',.35,.35,.9),('swift-1','!1.0',.5,.7),('dr-ult','!1.12',1.25)],
}
CUES.update({
'draeven-s1':[('dr-s1',.15,.85),('dr-burst','!2.36',1.1)],
'garrick-s1':[('gr-s1',.38,1)],
'garrick-ult':[('gr-ult',.28,1.1),('slam-2','!.83',.5)],
'moye-ult':[('my-blink',.12,.7),('my-cut','!.6',.85,1,.14),('my-cut','!.85',.92,1.08,.14),('my-cut','!1.1',1,.94,.14),('my-petals',1.12,.7),('my-lance','!1.61',1.2),('vn-glass','!1.68',.35)],
'tangxun-ult':[('ar-rise',.35,.4,1.1),('tx-storm',1.2,.85),*[('jab-2',f'!{t}',.45,q) for t,q in ((2.56,1),(2.66,1.08),(2.76,.95),(2.83,1.12))],('tx-end','!3.01',1.25)],
'yuezheng-ult':[('yz-ult-rise',.38,.7),('yz-ult','!1.47',1.3)],
})
CUES.update({
'yuezheng-s1':[('yz-s1','!.3',1.05)],
'han-ult':[('sy-aim',.15,.25,.8),('hn-ult',.55,1.25)],
})
CUES.update({
'mirelle-ult':[('lx-rise',.2,.35,.9),('mf-ult',1.1,1.2),('ice-2','!7.22',1.05)],
})
CUES.update({
'aren-ult':[('ar-rise',.1,.7),*[c for t,q in ((1.0,1),(1.3,1.08),(1.6,.94),(1.86,1.13)) for c in (('ar-strike',f'!{t}',.8,q),('sword-2',f'!{t+.02:.2f}',.4,q))],('ar-ult','!2.22',1.35),('my-blink','!2.77',.35,1.2)],
'linxue-ult':[('lx-rise',.3,.65),('lx-ult',1.18,1.15),('heal-1',1.95,.4)],
'basic-han':[('swift-1','!.33',.4,.9),('hn-basic','!.41',1)],
'basic-mirelle':[('mf-basic',.35,.9),('mf-basic','!.64',.6,.85)],
'basic-moye':[('my-basic','!.26',1)],
'basic-yuezheng':[('sword-2','!.27',.6,1.1),('yz-basic','!.28',.75)],
})
def shot(s,t,hit,g=.95,q=.88): return [(s,t-.02,g),(s,f'!{hit}',.55*g,q,.02)]   # leaves the hand, then a lower echo of itself where it lands
CUES.update({
'basic-aren':[('ar-basic','!.27',1)],
'basic-bailong':[('jab-2','!.26',.8),('swift-3','!.24',.5,1.05),('bl-basic','!.28',.5)],
'basic-draeven':[('dr-basic','!.36',1)],
'basic-garrick':[('swift-1','!.29',.45,.8),('gr-basic','!.36',1)],
'basic-kael':[('kl-basic','!.27',1),('fire-1','!.3',.3,1.25)],
'basic-raven':[('rv-basic','!.41',1)],
'basic-vaelric':[('vn-basic','!.31',1)],
'basic-linxue':shot('lx-basic',.31,.62),
'basic-sylas':[('sy-basic',.25,1),('pierce-2','!.55',.6)],
'basic-tangxun':[('swift-3','!.29',.5,1.25),('tx-basic','!.54',.95)],
})
CUES.update({
'basic-fei':bow(0.4,0.7),
})

# real struck crystals; a cluster of them, thinning out, always on the notes of one scale (E minor pentatonic) so that it rings instead of rattling
GLASS={'ny-ring':1487,'ny-ring2':832,'ny-clink':1718,'ny-clink2':1150,'ny-clink3':1459}; NOTES=(659,784,988,1175,1319,1568,1760,1976,2349)
def shards(t,n,span,g=.6,lo=0,hi=9,seed=1,rise=False):
    out=[]; r=seed
    for k in range(n):
        r=(r*1103515245+12345)%2**31; u=(r>>8)%1000/1000; f=NOTES[lo+(k*(hi-lo)//n if rise else int(u*(hi-lo)))]
        near=sorted(GLASS,key=lambda q:abs(f/GLASS[q]-.92))[:3]; q=near[(r>>4)%3]; at=span*(k/n if rise else (k/n)**1.6)+(0 if rise else .03*u)
        out.append((q,f'!{t+at:.3f}',round(g*(.75+.4*u)*(1 if rise else 1-.65*k/n),3),round(f/GLASS[q],4)))
    return out
# after the user's first notes: twelve heroes redone, deeper and softer
SOFT='highshelf=f=2800:g=-11,lowpass=f=8500'       # takes the sharp edge off a sound that keeps its character
# sound: (ffmpeg filters, overtones for deep sounds, how much stone hall)
TONE={
**{n:(SOFT,) for n in 'ar-s2 el-s1 el-s2 lu-s1 lu-ult lu-chalice lu-veil ly-ult ny-basic ny-warp sw-s2 ly-petal el-heal2'.split()},
'lx-paper':('highpass=f=420:p=2',),'lx-paper2':('highpass=f=420:p=2,highshelf=f=5000:g=-4',),'lx-ching':('highshelf=f=4500:g=-10',0,.25),'lx-bowl':('',0,.2),
'kl-oath':('',1.2),'kl-braam':('',2.2,.2),'kl-doom':('',2.6),'kl-blast':('',1.3,.25),'kl-fire':('',1.6),
'sw-draw':('lowpass=f=4000',),'sw-loose':('lowpass=f=6000',1.6),'sw-boom':('',1.5,.15),'sw-burst':('',2),'sw-burst2':('',1.6),
'el-heal':('',0,.25),'el-bless':('',0,.35),'el-sanct':('',0,.35),'el-spark':('',0,.2),
'vn-void':('highshelf=f=4000:g=-5',1.4,.25),'vn-void2':('highshelf=f=4000:g=-5',1.3,.2),'vn-dash':('highshelf=f=4000:g=-4',1.6),'vn-dash2':('highshelf=f=4000:g=-4',1.4),'vn-return':('',2.4),
'mo-swish':('',1.2),'mo-cast':('highshelf=f=4000:g=-4',0,.35),'mo-hit':('highshelf=f=4000:g=-4',1.3,.3),'mo-zap':('highshelf=f=4000:g=-5',1.2,.3),
'ar-might':('',1.7,.1),'ly-bolt':('',1.3),'ly-bolt2':('',1.3),'ly-guard':('',1.2,.25),'ly-mend':('highshelf=f=2500:g=-6',0,.3),'ly-mend2':('highshelf=f=2500:g=-8',0,.3),'ly-rebirth':('',0,.3),
'fe-cry':('highshelf=f=3000:g=-6',0,.35),'fe-cry2':('highshelf=f=2500:g=-8',0,.4),'fe-phoenix':('',1.5),'fe-volley':('',1.5,.15),
'ny-ring':('highshelf=f=4500:g=-7',0,.3),'ny-ring2':('highshelf=f=4500:g=-7',0,.3),'ny-clink':('highshelf=f=4500:g=-7',0,.3),'ny-clink2':('highshelf=f=4500:g=-7',0,.3),'ny-clink3':('highshelf=f=4500:g=-7',0,.3),'ny-crash':('lowpass=f=600',2.2,.2),'ny-shatter':('highshelf=f=3500:g=-8,lowpass=f=9000',0,.25),'mo-hiss':('afade=t=out:st=0.55:d=1:curve=qsin,highshelf=f=7000:g=-6,equalizer=f=2800:t=o:w=1.5:g=4',0,.3),'mo-hiss2':('highshelf=f=7000:g=-5,equalizer=f=2800:t=o:w=1.5:g=4',0,.3),'mo-rattle':('highshelf=f=7000:g=-6',0,.2),'mo-strike':('highshelf=f=6000:g=-5',0,.3),'mo-dark':('',1.8,.3),'mo-dark2':('',1.8,.3),'hn-bell':('tremolo=f=4.6:d=.3',1.1,.3),
'lu-bead':('highpass=f=300',0,.2),'lu-bead2':('highpass=f=300',0,.1),'lu-wings':('',0,.3),'lu-wings2':('',0,.3),
'ny-knock':('',2),
}
CUES.update({
# paper cranes, then a ching and the healing glow behind it
'linxue-s2':[('lx-paper',.0,.85),('lx-paper2',.3,.5),('lx-ching','!.7',.55,.825),('lx-bowl',.7,.45,1.127),('heal-1',.68,.55)],
'kael-ult':[('kl-oath','!.32',.9),('kl-rise',.2,.8),('kl-fire','!.72',.5),('kl-cross','!.84',.9,.95),('kl-braam','!.86',.6,1.1),('kl-cross','!1.27',.5,1.15),('hush',1.28,.1,.12),('kl-blast',1.38,1.4),('kl-doom',1.37,1.05),('kl-ult','!1.42',.85),('kl-braam',1.38,.95,.85),('kl-fire','!1.95',.8,.9),('kl-blast','!1.62',.5,.75)],
'basic-sylvara':[('sw-loose','!.37',.9),('sw-burst','!.65',.95)],
'sylvara-s1':[('sw-draw',.12,.45),('hush',.44,.05,.3),('sw-loose','!.5',1.05,.92),('sw-boom','!.88',1.2),('sw-s2',.88,.4,.9)],
'sylvara-s2':[('sw-draw',.08,.35),('sw-loose','!.37',.95),('sw-burst2','!.7',.75),('sw-s2',.66,.95)],
'sylvara-ult':[('sw-draw',.1,.5,.9),('hush',.63,.06,.3),('sw-loose','!.7',1.2,.8),('sw-boom','!1.2',.9,.8),*[(('sw-burst','sw-burst2')[k%2],f'!{1.47+.25*k:.2f}',(.62,.5,.56)[k%3],(1,.92,1.1,.85,1.04)[k%5]) for k in range(11)],('sw-boom','!4.22',1.05,.85)],
# everything of hers sounds in F major
'basic-elira':[('el-s2','!.37',.5,1.15),('el-spark','!.38',.2,1.122),('el-spark','!.65',.6,.75)],
'elira-s1':[('el-s1',.18,.3,.8),('el-heal','!.5',1),('el-heal2','!.56',.35,.75)],
'elira-s2':[('el-s2','!.5',.65,.85),('el-bless','!.55',.95,1.0595),('el-bless','!1.05',.4,1.0595)],
'elira-ult':[('el-s1',.08,.3,.8),('el-sanct','!.5',1.),('el-ult',.45,.95),('el-heal','!1.3',.45,.75),('el-heal','!2.5',.25,.75),('el-sanct','!3.5',.4),('el-heal','!5.0',.25,.75),('el-heal','!6.5',.5,.75)],
'vaelric-ult':[('vn-void','!.38',1.15),('kl-braam','!.39',.8,.9),('vn-sun',.8,.4),('vn-return','!1.66',.85),('hush',1.7,.05,.2),('vn-void2','!1.78',.9),('kl-braam','!1.8',.55,1.1),
 *[c for i,(t,q) in enumerate(((1.94,1),(2.12,1.08),(2.3,.92),(2.52,1.12),(2.76,.98),(2.99,.85))) for c in ((('vn-dash','vn-dash2')[i%2],f'!{t}',.75+.05*i,q),('vn-cut',f'!{t+.01:.2f}',.6+.04*i,q,.18))],
 ('vn-dash','!3.3',.9,.75),('vn-return','!3.7',1.1,.9),('hush',3.72,.09,.08),('vn-cut','!3.82',.9,.8,.18),('vn-ult',3.86,1.05),('slam-2',3.9,1.3),('kl-blast',3.93,1.,.85),('kl-braam',3.92,.8,.8),('vn-glass','!4.08',.6,.85)],
# a duel with wands
'basic-mordrienne':[('mo-swish','!.26',.5),('mo-cast','!.32',.85),('mo-hit','!.63',.8)],
'mordrienne-s1':[('mo-swish','!.25',.6),('mo-cast','!.31',.85,.88),('mo-zap','!.34',.5),('mo-dark2','!.67',1.1,.9),('mo-strike','!.69',.7,.72)],
'mordrienne-s2':[('mo-swish','!.35',.5),('mo-cast','!.4',.35,.7),('mo-rattle',.42,.42,.62),('hush',1.24,.05,.25),('mo-swish','!1.24',.6),('mo-cast','!1.31',.7,.8),('mo-dark','!1.4',1.2,.85),('mo-hiss',1.36,.65,.66)],
'mordrienne-ult':[('mo-swish','!.12',.4),('mo-rattle',.1,.4,.6),('mo-hiss2',.95,.55,.72),('mo-zap','!1.1',.3,.8),('mo-zap','!1.6',.4,.9),('hush',2.1,.08,.2),('mo-swish','!2.2',.7,.9),('mo-cast','!2.35',.9,.75),('mo-dark','!2.6',1.35,.72),('mo-dark2','!2.63',.8,.6),('mo-hiss',2.5,.78,.5),('mo-strike','!2.62',.6,.6),('mo-rattle',4.4,.22,.55),('mo-hiss2',5.6,.3,.6),('mo-rattle',7.0,.2,.6),('mo-hiss2',8.45,.4,.62)],
'basic-lucien':[('lu-bead2','!.36',.6,1.1),('lu-bead','!.65',.7)],
'lucien-s1':[('lu-chalice','!.3',.6,.85),('lu-s1',.12,.35,.7),('lu-wings2',.2,.75)],
'lucien-s2':[('lu-veil','!.6',.95),('lu-wings2',.5,.45,.75),('lu-bead2','!.62',.35,.8)],
'lucien-ult':[('lu-wings',.35,.75),('lu-ult',.45,.45,.75),('lu-wings','!2.4',.9,1.),('el-sanct','!2.37',.55,.749),('ly-ult',2.1,.3,.7)],
'aren-s2':[('ar-might','!.42',1.25),('kl-rise',.3,.45,.8),('ar-s2',.34,.3,.65)],
'basic-lysa':[('ly-bolt','!.37',.75),('ly-bolt2','!.65',.6,1.1),('ly-mend2','!.65',.25)],
'lysa-s1':[('ly-petal',.02,.18,.8),('ly-mend','!.28',.95,.9),('ly-rebirth',.1,.35)],
'lysa-s2':[('ly-petal',.2,.15,.8),('ly-guard','!.56',.85,.944),('ly-mend2','!.58',.55)],
'lysa-ult':[('ly-rebirth','!1.2',1.1),('ly-guard','!.77',.7,.944),('ly-ult',.7,.25,.7),('ly-mend','!1.32',.5,.9)],
'fei-ult':[('fe-phoenix','!.7',.85),('fe-cry','!.62',.8,.72),('fe-draw',.95,.4,.9),('hush',1.52,.05,.35),('bow-3','!1.6',.75,.85),('fe-volley','!1.66',1.2),('fe-cry2','!1.95',.5,.55),('pierce-1','!1.83',.65,.95),('pierce-2','!1.9',.6,.9)],
'han-s2':[('hn-basic','!.35',.35,.6),('hn-bell','!.37',1.5)],
'basic-nyra':[('ny-basic','!.37',.2,.7),('ny-clink','!.37',.55,.92),*shards(.64,5,.22,.62,1,7,3),('ny-knock','!.65',.35,1.1)],
'nyra-s1':[('ny-ult-sky',.05,.35),*shards(.1,5,.45,.42,1,7,5,True),('ny-basic','!.6',.22,.7),('ny-clink3','!.6',.6,.8),('ny-knock','!.81',.7),('ny-shatter','!.82',.4,.6),*shards(.82,12,.6,.75,0,8,7)],
'nyra-s2':[('ny-warp','!.22',.25,.85),('ny-ult-sky',.3,.35),*[c for k in range(6) for c in (('ny-knock',f'!{.86+.06*k:.2f}',.4,.8+.07*k),*shards(.86+.06*k,2,.03,.75,k//2,k//2+4,11+k))],('ny-shatter','!.98',.4,.62),('ny-crash','!.98',.6),*shards(1.2,7,.5,.42,2,9,23),('ny-warp','!1.2',.15,.9)],
'nyra-ult':[('ny-ult-sky',.4,.6),*shards(.45,7,.75,.4,0,8,31,True),('ny-warp','!1.38',.25,.85),('ny-ult-sky',1.17,.6,.85),('hush',1.82,.07,.25),('ny-crash','!1.92',1.3),('kl-braam','!1.93',.7),('ny-shatter','!1.93',.65,.5),*shards(1.91,24,1.3,.82,0,9,41),('ny-shatter','!2.2',.3,.62)],
})
