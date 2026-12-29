"""what the twelve artifacts sound like when they set off (seconds since that moment, as tools/sprites/hd/relics.py draws them), written like heroes/cues.py.
They are heard many times in a fight, on top of the skill that set them off: short, round, below everything else."""
import os,sys
sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),d) for d in ('heroes','monsters')]; from tower import CUES,TONE,DULL
TONE.update({
'rl-pearl':('',1.4),'rl-bolt':('highshelf=f=3000:g=-5',1.4),'rl-fang':('',1.5),'rl-thorn':(DULL,1.4),'rl-aegis':('highshelf=f=2500:g=-8,lowpass=f=5000',1.2,.15),'rl-heart':('',2.4),'rl-dew':('',0,.3),
'rl-bell':('lowpass=f=2500',0,.3),'rl-lamp':('highshelf=f=2500:g=-9,lowpass=f=5000',1.2),'rl-time':('highshelf=f=2500:g=-7,lowpass=f=5000',1.2),'rl-star':('lowpass=f=3000',1.1,.2),'rl-cup':('lowpass=f=3000',1.1,.15)})
RELICS={
'dragon_pearl':[('rl-pearl','!.18',.9)],
'thunder_eye':[('rl-bolt','!.04',.85),('rl-bolt','!.16',.25,1.25)],
'night_fang':[('rl-fang','!.06',1.)],
'crimson_thorn':[('rl-thorn','!.07',.7),('rl-thorn','!.22',.4,.85)],
'eternal_aegis':[('rl-aegis','!.11',.85),('ag-wall','!.2',.2,1.15)],
'jade_heart':[('gs-lock','!.1',.2,.85),('rl-heart','!.24',.9),('rl-heart','!.6',.7,.93)],
'jade_lotus':[('rl-dew',.05,.9,.9),('rl-dew','!.53',.6,1.12)],
'dawn_bell':[('rl-bell','!.12',.8,.8),('rl-bell','!.44',.6,.8)],
'soul_lantern':[('rl-lamp','!.2',.75,.85),('fire-1','!.5',.35,.8)],
'fate_hourglass':[('rl-time',.04,.8,.95),('gs-lock','!.66',.5,1.1)],
'star_core':[('rl-star',.0,.55,1.15),('tw-bolt','!.27',.75,1.1)],
'moon_chalice':[('rl-cup',.02,.75,.85),('rl-dew','!.5',.5,.68)],
}
MON={'basic-'+k:v for k,v in RELICS.items()}; CUES.update(MON)
GAME={f'{k}-relic':'basic-'+k for k in RELICS}; HITS={}
cues_of=lambda key: MON[GAME[key]]
level=lambda key: .55
