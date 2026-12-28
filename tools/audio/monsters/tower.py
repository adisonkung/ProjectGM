"""what the monsters and bosses of the tower sound like, written like tools/audio/heroes/cues.py (which this file adds itself to).
Skills count from the first moment of the cast, '!' = the loudest moment of the sound lands there. Commons share their sounds by what they are made of."""
import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../heroes')); from cues import CUES,TONE
DULL='highshelf=f=2500:g=-9,lowpass=f=5000'                                  # wood and vines are recorded as crackle: keep the body, drop the paper
TONE.update({
'gk-molten':('lowpass=f=2600',1.4),'gk-briar':(DULL,1.5),'gk-quake':('highshelf=f=5000:g=-4',1.2,.15),'gk-horn':('',1.2,.35),'gk-fury':('',1.3,.25),'gk-hammer':('',1.2),
'et-hit':('',1.4),'et-creak':('highshelf=f=3500:g=-6',1.2,.1),'et-slam':('',1.4,.15),'et-roots':(DULL,1.5),'et-call':('',1.4,.3),'et-bloom':('',1.4),'et-bark':('highshelf=f=4000:g=-4',1.3),'et-rage':('',1.8,.25),
'hm-paw':('',1.3),'hm-breath':('lowpass=f=1600',1.8),'hm-bellow':('',1.4,.3),'hm-spore':('highshelf=f=2000:g=-10,lowpass=f=5000',1.3),'hm-snarl':('',1.5),'hm-rend':('highshelf=f=4000:g=-6',1.2),'hm-fever':('',2,.1),
'fo-hit':('',1.7),'fo-drone':('',1.8),'fo-lock':('',1.6,.3),'fo-pulse':('',2.6,.25),'fo-break':('',1.3,.25),'fo-shards':('highshelf=f=3000:g=-9,lowpass=f=8000',0,.3),'fo-mark':('',2.2),'fo-spire':('',2,.1),
'fo-maw':('lowpass=f=800',2),'fo-bite':('',1.4,.15),'fo-crush':('highshelf=f=3000:g=-8,lowpass=f=7000',1.2),'fo-mist':('',1.3,.2),'fo-awake':('',1.6,.3),'boss-fall':('',1.4,.2),
'aw-howl':('',0,.4),'aw-pack':('',1.4),'aw-claw':('',1.7),'sh-rattle':('highshelf=f=2500:g=-10,lowpass=f=4500',0,.15),'sh-nail':('',1.6,.1),'sh-chant':('',1.3,.35),'sh-flame':('',1.7,.1),'sh-bolt':('',2),'sh-burst':('',2.2),
'st-hit':('',1.8),'st-moon':('lowpass=f=3500',1.2),'st-horns':('',1.7,.1),'st-gore':('',1.4),'wt-cast':('',1.2,.15),'wt-fog':('',1.4,.2),'wt-web':('highshelf=f=1500:g=-9,lowpass=f=4500',1.4),'wt-curse':('',0,.3),'wt-doom':('',1.7,.25),
'wr-fade':('highshelf=f=2500:g=-9,lowpass=f=5000',0,.25),'wr-form':('',1.2,.25),'wr-slash':('',2),'gb-blade':('highshelf=f=4000:g=-4',1.3),'gb-bow':('highshelf=f=3500:g=-6',1.3),'wf-bite':('',1.3),'sl-hit':('',1.4),'ms-bash':('',1.9),
'bt-bite':('highshelf=f=2500:g=-10,lowpass=f=5000',1.2),'tr-hit':('',1.6),'bb-horn':('',1.8),'bb-bite':('highshelf=f=4000:g=-5',1.2),'ss-shot':('',1.3),'ss-burst':('',2.2),'bg-ward':(DULL,1.5),
'dn-beast':('',2),'dn-slime':('',1.6),'dn-wood':('highshelf=f=4000:g=-4',1.6)})
MON={
# ---- the four bosses
'goblin-king-quake':[('gk-molten',.05,.75),('hm-snarl',.25,.4,.95),('swift-1','!1.24',.5,.7),('gk-quake','!1.4',1.25),('slam-2','!1.37',.8,.9),('gk-molten',1.7,.35,.8)],
'goblin-king-rally':[('gk-horn',.1,.85),('gk-horn',1.05,.8,1.12),('hush',1.95,.05,.4),('gk-briar','!2.2',1.),('slam-2','!2.32',.45,1.1),('gb-blade','!2.7',.35,.9)],
'king-fury':[('gk-fury','!.55',1.2,.9),('gk-briar','!.4',.6,.9),('kl-rise',.3,.6,.85),('fire-1','!.95',.45,.75)],
'elder-treant-slam':[('et-creak','!1.25',.36,.9),('et-slam','!1.55',1.3),('fo-spire','!1.62',.5,.8),('et-hit','!1.8',.4,.8)],
'elder-treant-roots':[('et-creak',.1,.45,1.1),('fo-mark',.2,.5),('fo-mark',1.1,.6,1.15),('et-roots','!2.08',1.15),('et-hit','!2.05',.45),('et-roots','!2.6',.5,.8),('et-creak',3.6,.18,1.2)],
'treant-call':[('et-call',.1,.95),('fo-mark',.05,.35,.9),*[('tr-hit',f'!{.3+.045*k:.3f}',.16,.55+.03*k) for k in range(0,9,2)],('et-call',2.0,.6,1.12),('hush',2.98,.05,.4),('et-bloom','!3.62',1.1,.9),('et-bloom','!3.72',.7,1.1),('aw-claw',3.8,.35,1.1)],
'treant-guard':[('et-creak',.05,.45,.85),('et-bark','!.95',.7,1.1),('et-bark','!1.08',1.,.85),('et-hit','!1.1',.55,.75)],
'treant-rage':[('et-rage','!.4',1.25),('et-creak',.5,.45,.8),('et-roots','!.8',.4,.75)],
'hollow-maw-bellow':[('hm-breath',.15,.95),('hush',2.1,.06,.35),('hm-bellow',2.1,1.35,.92),('hm-spore','!2.5',.55),('ss-burst','!2.35',.5,.9),('hm-spore','!2.9',.35,.85)],
'hollow-maw-rend':[('hm-snarl',.25,.7),('hm-rend','!1.3',1.25,.9),('dr-basic','!1.32',.5,.8),('hm-paw','!1.36',.5,.8)],
'maw-fever':[('hm-fever',.05,1.05),('hm-bellow',.12,.75,.8),('hm-fever',2.2,.45)],
'oblivion-pulse':[('fo-drone',.05,1.),('fo-lock','!1.5',.7,1.),('fo-lock','!2.45',.85,.9),('fo-lock','!3.4',1.,.8),('vn-return','!3.88',.7,.8),('hush',3.9,.1,.08),('fo-pulse','!4.12',1.1),('kl-braam','!4.06',.9,.8),('kl-doom',4.02,.8,.8),('kl-blast',4.0,1.,.8),('fo-crush','!4.1',.5,.7)],
'oblivion-eruption':[('fo-mark',.1,.7),('fo-mark',.8,.75,1.12),('fo-mark',1.4,.8,1.25),('fo-spire','!2.05',1.15),('et-slam','!2.08',.6,.85),('fo-spire','!2.15',.7,.85)],
'oblivion-crush':[('fo-maw',.1,.95),('fo-mark',.7,.5),('hush',1.32,.06,.35),('fo-bite','!1.45',1.1),('fo-crush','!1.46',.7,.85),('slam-2','!1.45',.75,.8)],
'oblivion-mist':[('fo-mark',.1,.5,.85),('fo-mist',.5,.55),('wt-doom','!1.6',.75,.8),('fo-mist',1.45,1.),('wt-fog',3.6,.4,.85)],
'oblivion-awake':[('fo-awake',.05,1.3),('kl-braam','!.3',.7,.75),('fo-shards','!.35',.3,.8),('fo-pulse','!1.0',.5,1.1)],
'oblivion-break':[('fo-shards','!.08',.55,.85),('fo-break','!.15',1.15),('slam-1','!.1',.5,.9),('fo-drone',.5,.25,.6)],
**{f'die-{n}':[(v,.0,g,q),('boss-fall',f'!{t}',1.1,p),('slam-2',f'!{t}',.45,p)] for n,v,g,q,t,p in (('king','gk-fury',.6,.85,.38,1.),('elder','et-creak',.6,1.,.62,.9),('maw','hm-bellow',.65,.85,.38,1.),('oblivion','fo-awake',.75,.9,.78,.8))},
# ---- the leaders of the waves
'alpha-howl':[('aw-howl',.35,1.),('hush',1.98,.02,.6),('aw-pack','!2.2',.7),('wt-doom','!2.05',.35)],
'alpha-claw':[('aw-claw',.12,.5),('swift-1','!.76',.4,.85),('hm-rend','!.84',.95,1.2),('wf-bite','!.86',.5,.85)],
'sicklehorn-snare':[('st-moon',.1,.8),('fo-mist',.7,.35,1.2),('st-horns','!1.95',1.1),('st-horns','!2.12',.6,.8),('st-horns','!4.4',.35,1.25)],
'sicklehorn-gore':[('st-moon',.1,.7,1.1),('st-gore','!1.02',1.1),('st-hit','!1.04',.8,.85),('et-slam','!1.1',.45,1.15)],
'shaman-hex':[('sh-rattle',.05,.55),*[('sh-nail',f'!{t}',.35+.1*k,1.15-.08*k) for k,t in enumerate((.2,.66,1.12))],('swift-1','!1.8',.35,.8),*[('sh-nail',f'!{t}',.8,q) for t,q in ((1.92,.85),(1.99,.75),(2.06,.8))],('wt-doom','!1.98',.6)],
'shaman-chant':[('sh-chant',.05,.75),*[('sh-flame',f'!{.2+.3*k:.2f}',.3+.05*k,.9+.06*k) for k in range(5)],('sh-flame','!2.1',1.3,.75),('sh-rattle',1.3,.3)],
'witch-fog':[('wt-cast',.1,.75),('wt-cast',.75,.6,.88),('wt-doom','!1.6',.65),('wt-fog',1.45,.9)],
'witch-veil':[('wt-web',.1,.75),('wt-cast',.5,.4,.8),('wt-web',1.1,.6,1.15),('wt-doom','!2.3',.95),('wt-curse','!2.4',.55,.85)],
'wraith-shift':[('wr-fade',.1,.75),('wr-form','!.95',.85)],
'wraith-slash':[('wr-fade',.0,.35,1.2),('swift-1','!.56',.5,.75),('wr-slash','!.64',1.)],
# ---- small skills
'briar-ward':[('bg-ward','!.45',.6),('gk-briar','!.6',.6,1.15),('et-hit','!.62',.4,1.2)],
'seer-burst':[('hm-spore',.2,.3,.8),('wt-cast',.4,.3,.75),('ss-burst','!1.55',.9),('hm-spore','!1.75',.55,1.1)],
'beetle-bite':[('bb-bite','!.8',.85),('bb-horn','!.77',.5)],
}
hit=lambda s,t,g=.8,q=1,a=.2: [('swift-1',f'!{t-.06:.2f}',a,1.05*q),(s,f'!{t}',g,q)]
bolt=lambda t,to: [('sh-bolt','!%s'%t,.6),('sh-burst','!%s'%to,.6)]
MON.update({
'b-goblin':hit('gb-blade',.41),'b-guard':hit('gb-blade',.33,.85,.85),'b-archer':[('gb-bow','!.45',.7),('pierce-2','!.86',.45,.9)],
'b-wolf':[('wf-bite','!.37',.75)],'b-cwolf':[('wf-bite','!.27',.8,.85)],'b-alpha':[('wf-bite','!.265',.8,.75),('aw-claw','!.285',.35,1.2)],
'b-slime':[('sl-hit','!.33',.75,1.08)],'b-thorn':[('sl-hit','!.31',.8,.85)],'b-mushroom':[('ms-bash','!.36',.85)],'b-bat':[('bt-bite','!.27',.65)],
'b-young':hit('tr-hit',.4,.8,1.05),'b-ctreant':hit('tr-hit',.4,.9,.85),'b-beetle':[('bb-horn','!.3',.75)],
'b-seer':[('ss-shot','!.42',.6),('ss-burst','!.86',.45,1.3)],'b-shaman':bolt(.32,.75),'b-witch':bolt(.32,.75),
'b-stag':hit('st-hit',.36,.85),'b-wraith':[('wr-slash','!.27',.7,1.25),('swift-3','!.25',.25,.8)],
'b-die-goblin':[('dn-beast','!.45',.75)],'b-die-slime':[('dn-slime','!.3',.7)],'b-die-young':[('dn-wood','!.6',.8)],'b-die-wraith':[('wr-fade',.05,.6,.9)],
'b-king':hit('gk-hammer',.46,1.05,.95,.35),'b-elder':hit('et-hit',.4,1.05,.8,.3),'b-maw':[('hm-paw','!.42',1.05)],'b-oblivion':[('fo-hit','!.5',1.1),('swift-1','!.42',.35,.7)],
})
CUES.update({('basic-'+k if k.startswith('b-') else k):v for k,v in MON.items()})
# ---- in the game: <monster>-<attack | death>, <skill>-<cast | broken>, <phase>-phase -> the action above
BASIC=dict(forest_goblin='goblin',briar_guard='guard',goblin_archer='archer',forest_wolf='wolf',corrupted_wolf='cwolf',alpha_wolf='alpha',forest_slime='slime',thorn_slime='thorn',mushroom_creature='mushroom',
mist_bat='bat',young_treant='young',corrupted_treant='ctreant',blister_beetle='beetle',spore_seer='seer',sicklehorn='stag',mist_wraith='wraith',dark_shaman='shaman',mist_witch='witch',
goblin_king='king',elder_treant='elder',hollow_maw='maw',forest_oblivion='oblivion')
BOSS={'goblin_king','elder_treant','hollow_maw','forest_oblivion'}
FALL=dict(forest_slime='slime',thorn_slime='slime',young_treant='young',corrupted_treant='young',mist_wraith='wraith',mist_witch='wraith')      # the others drop like the goblin
GAME={**{f'{m}-attack':'b-'+b for m,b in BASIC.items()},**{f'{m}-death':'die-'+b if m in BOSS else 'b-die-'+FALL.get(m,'goblin') for m,b in BASIC.items()},
'crown_quake-cast':'goblin-king-quake','crimson_rally-cast':'goblin-king-rally','thorn_fury-phase':'king-fury',
'heavy_root_slam-cast':'elder-treant-slam','entangling_roots-cast':'elder-treant-roots','call_of_the_forest-cast':'treant-call','bark_guard-cast':'treant-guard','enraged_forest-phase':'treant-rage',
'blight_bellow-cast':'hollow-maw-bellow','blood_rend-cast':'hollow-maw-rend','scarlet_fever-phase':'maw-fever',
'oblivion_pulse-cast':'oblivion-pulse','oblivion_pulse-broken':'oblivion-break','oblivion_root_crush-cast':'oblivion-crush','oblivion_awakening-phase':'oblivion-awake',
**{f'oblivion_{a}{x}-cast':b for a,b in (('root_eruption','oblivion-eruption'),('dark_mist','oblivion-mist')) for x in ('','_awakened')},
'alpha_howl-cast':'alpha-howl','charge_claw-cast':'alpha-claw','mycelium_snare-cast':'sicklehorn-snare','crescent_gore-cast':'sicklehorn-gore','weakening_hex-cast':'shaman-hex','dark_chant-cast':'shaman-chant',
'black_fog-cast':'witch-fog','veil_curse-cast':'witch-veil','mist_shift-cast':'wraith-shift','spectral_slash-cast':'wraith-slash','briar_stance-cast':'briar-ward','spore_burst-cast':'seer-burst','blister_bite-cast':'beetle-bite'}
# the second sound of a shot belongs to its landing: {action: [(when it landed in the lab, [which cues])]}
HITS={f'{m}-attack':[(t,[1])] for m,t in (('goblin_archer',.84),('spore_seer',.84),('dark_shaman',.73),('mist_witch',.73))}
cues_of=lambda key: MON[GAME[key]]
OF_BOSS={'goblin','elder','treant','hollow','oblivion','king','maw','die'}      # first word of the actions of the bosses
rank=lambda key: 'boss' if key.rsplit('-',1)[0] in BOSS else 'foe'
def level(key): return (.62 if GAME[key].startswith('b-') else 1.)*(1. if GAME[key].split('-')[0] in OF_BOSS or rank(key)=='boss' else .85)      # heroes stay in front
if __name__=='__main__':       # python3 tools/audio/monsters/tower.py <action> <out.wav> [seconds]
    import subprocess as sp,numpy as np,play
    n=sys.argv[1]; n='basic-'+n if n.startswith('b-') else n; y=np.tanh(play.action(n,CUES[n],float((sys.argv+[6])[3]))*.85)*.8
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(play.SR),'-ac','2','-i','-',sys.argv[2]],input=y.astype(np.float32).tobytes(),check=True)
