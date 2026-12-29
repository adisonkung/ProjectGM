"""what the monsters and guardians of the daily dungeons sound like (Training Ground, Equipment Hunt, Ascension), written like tower.py.
The Skill Trial is fought against the team's own Echoes: nothing here. Solar Oculus has the sounds of tools/audio/solar_sfx.py, only his fall is added."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from tower import CUES,TONE,DULL,hit
TONE.update({
# training ground: hardwood, spirit fire, stone
'wd-hit':('',1.5),'wd-fall':('highshelf=f=3000:g=-6',1.2),'tw-bolt':('lowpass=f=5000',1.5),'tw-pop':('highshelf=f=2500:g=-9,lowpass=f=5000',1.6),'tw-fade':('',1.5,.25),
'se-rod':('highshelf=f=2000:g=-6',1.7),'se-chant':('',1.5,.35),'se-seal':('',0,.3),'gs-fist':('highshelf=f=4000:g=-4',1.3),'gs-charge':('lowpass=f=1500',1.9),'gs-slam':('',1.5,.12),
'gs-lock':('',1.2,.1),'gs-wave':('highshelf=f=3000:g=-6',1.6,.15),'gs-fall':('highshelf=f=2500:g=-7',1.2,.1),
# equipment hunt: teeth, ore, old iron, furnace
'cg-bite':('highshelf=f=3000:g=-6',1.6),'ob-ram':('',1.4),'rs-shot':('highshelf=f=3000:g=-6',1.5),'rs-fall':('lowpass=f=3000',1.9),
'fg-claw':('highshelf=f=3000:g=-6',1.3),'fg-draw':('',1.4),'fg-blast':('',1.8),'fg-roar':('lowpass=f=1600',1.5),'fg-core':('',2.2),'fg-bomb':('',1.7,.15),'fg-fall':('',1.4,.2),
# aegis sentinel: steel and light
'ag-thrust':('highshelf=f=3000:g=-6',1.3),'ag-light':('',1.8,.35),'ag-shield':('lowpass=f=3500',1.2,.25),'ag-wall':('',2.4,.3),'ag-doors':('',2.2,.25),'ag-lock':('highshelf=f=3000:g=-5',1.7,.2),
'ag-charge':('lowpass=f=1800',1.5,.15),'ag-beam':('',1.9,.2),'ag-break':(DULL,1.2,.2),'ag-fall':('highshelf=f=2500:g=-7,lowpass=f=6000',1.2,.15),
# jadecrest guardian: tiger, stone, bamboo
'jc-claw':('',1.6),'jc-growl':('highshelf=f=4000:g=-4',1.3),'jc-stomp':('',1.9,.15),'jc-leap':('highshelf=f=3000:g=-5',1.2),'jc-land':('',1.9,.15),'jc-roar':('highshelf=f=4000:g=-4',1.2,.35),'jc-gong':('',1.3,.3),'jc-fall':('',1.4,.2)})
MON={
# ---- Grand Training Sentinel, Spirit Examiner
'trainer-slam':[('gs-charge',.05,.75),('gs-lock','!.35',.25,.8),('gs-lock','!.72',.3,.75),('swift-1','!1.08',.4,.7),('hush',1.14,.04,.4),('gs-slam','!1.24',1.25),('slam-2','!1.21',.7,.9),('gs-lock','!1.36',.45,.7),('gs-lock','!1.5',.35,.8)],
'trainer-pulse':[('gs-charge',.05,.7,1.15),*[('gs-lock',f'!{.24+.15*k:.2f}',.28+.06*k,.95+.05*k) for k in range(4)],('gs-lock','!.9',.6,.8),('hush',.95,.03,.4),('gs-fist','!1.03',.95,.85),('slam-2','!1.02',.5,.9),('gs-wave',.98,1.05)],
'examiner-chant':[('se-chant',.05,.8),('tw-bolt',.05,.35,.8),('hush',1.92,.05,.5),('se-seal','!2.03',.8),('tw-bolt','!2.08',.7,.85)],
# ---- Ancient Forge Guardian
'forge-breath':[('fg-roar',.05,.5),('fg-draw',.1,.95),('hush',.76,.03,.4),('fire-1','!.88',.6,.8),('fg-blast',.79,1.15),('slam-2','!1.11',.5,.85),('gk-molten',1.75,.3,.8)],
'forge-detonation':[('fg-roar',.05,.45,.85),('fg-core',.05,1.),('fg-draw',.3,.45,1.2),('hush',.95,.03,.3),('slam-1','!1.03',.6,.85),('fg-bomb',.98,1.3),('gk-molten',1.8,.25,.75)],
# ---- Aegis Sentinel
'aegis-guard':[('ag-light',.05,.45),*[('ag-shield',f'!{.1+.25*k:.2f}',.44+.03*k,q) for k,q in enumerate((.95,.88,1.,.84,.92,.8,.96,.85,.76))],('hush',2.42,.04,.4),('ag-lock','!2.52',.7,.8),('ag-wall',2.48,1.05)],
'aegis-judgement':[('ag-light',.05,.75,1.1),('ag-lock','!.2',.35,.9),('ag-lock','!1.15',.4,.75),('hush',1.72,.04,.35),('ag-doors',1.77,1.25),('slam-1','!1.83',.6,.85),('ag-beam',1.86,.5,1.15),('ag-lock','!2.9',.35,.65)],
'aegis-lance':[('ag-charge',.1,.8,.95),('ag-lock','!.85',.5,.95),('ag-lock','!1.65',.65,.87),('ag-lock','!2.45',.8,.8),('ag-light',1.7,.5,1.2),('hush',2.9,.06,.12),('ag-beam',2.98,1.3,.85),('kl-blast',2.97,.7,.8),('slam-1','!3.03',.5,.8),('ag-beam',4.05,.55,.8)],
'aegis-break':[('ag-lock','!.06',.8,1.1),('ag-break','!.12',1.),('ag-light',.2,.35,.7)],
# ---- Jadecrest Guardian
'jade-stomp':[('jc-growl',.1,.65),('jc-leap','!.62',.35,.8),('hush',1.2,.04,.4),('jc-stomp','!1.33',1.25),('slam-2','!1.31',.75,.85),('fo-spire','!1.45',.5,.95)],
'jade-pounce':[('jc-growl',.1,.75,.9),('swift-1','!1.2',.4,.7),('jc-leap',1.16,.85),('hush',1.72,.04,.3),('jc-land',1.77,1.3),('slam-1','!1.83',.6,.85),('et-slam','!1.95',.5,.95)],
'jade-roar':[('jc-growl',.15,.7,.8),('jc-gong',.4,.35,.8),('hush',1.42,.05,.3),('jc-roar',1.38,1.3),('jc-gong','!1.62',.7,.9),('fire-1','!1.85',.35,.7),('wt-doom','!1.8',.45,.85)],
# ---- the falls of the bosses
'die-trainer':[('gs-lock','!.06',.5,.8),('gs-fall',.05,1.),('boss-fall','!.4',.8,1.)],
'die-forge':[('fg-fall',.0,.95),('boss-fall','!.35',1.,.9),('slam-2','!.35',.4,.85)],
'die-aegis':[('ag-lock','!.12',.4,.8),('ag-light',.3,.25,.95),('ag-fall','!.72',1.),('boss-fall','!.74',.7,.9)],
'die-jade':[('jc-fall',.35,.9),('boss-fall','!1.35',1.,.85),('slam-2','!1.35',.4,.85)],
'die-solar':[('ag-light',.05,.4,.8),('fo-break','!.42',.8,.95),('fo-shards','!.5',.25,.85),('boss-fall','!.95',.7,1.05)],
# ---- basic attacks and falls
'b-disciple':[('swift-3','!.2',.25,1.1),('wd-hit','!.255',.8)],'b-wisp':[('tw-bolt','!.27',.6,1.1),('tw-pop','!.66',.5)],'b-examiner':[('swift-3','!.2',.2,.8),('se-rod','!.255',.75)],
'b-trainer':hit('gs-fist',.255,1.,.95,.3),
'b-gnawer':[('cg-bite','!.255',.75)],'b-ore':[('ob-ram','!.255',.75)],'b-scavenger':[('rs-shot','!.13',.65),('pierce-2','!.53',.45,.95)],'b-forge':[('fg-claw','!.255',1.)],
'b-aegis':hit('ag-thrust',.3,1.05,.95,.3),'b-jade':[('swift-1','!.34',.3,.8),('jc-claw','!.4',1.1),('jc-growl',.1,.35,1.15)],
'b-die-disciple':[('wd-fall','!.35',.7)],'b-die-wisp':[('tw-fade',.05,.65,1.1)],'b-die-examiner':[('tw-fade',.05,.7,.8),('se-chant',.0,.3,.8)],
'b-die-gnawer':[('dn-beast','!.4',.7,1.15)],'b-die-ore':[('ob-ram','!.3',.45,.8),('gs-lock','!.34',.5,.8),('gs-lock','!.47',.35,.7)],'b-die-scavenger':[('rs-fall','!.35',.75)],
}
CUES.update({('basic-'+k if k.startswith('b-') else k):v for k,v in MON.items()})
BASIC=dict(wooden_disciple='disciple',training_wisp='wisp',spirit_examiner='examiner',grand_training_sentinel='trainer',cave_gnawer='gnawer',ore_beetle='ore',relic_scavenger='scavenger',ancient_forge_guardian='forge',
aegis_sentinel='aegis',jadecrest_guardian='jade')
BOSS={'grand_training_sentinel','ancient_forge_guardian','aegis_sentinel','jadecrest_guardian','solar_oculus'}
GAME={**{f'{m}-attack':'b-'+b for m,b in BASIC.items()},**{f'{m}-death':('die-' if m in BOSS else 'b-die-')+b for m,b in BASIC.items()},'solar_oculus-death':'die-solar',
'training_slam-cast':'trainer-slam','trial_pulse-cast':'trainer-pulse','training_chant-cast':'examiner-chant','furnace_breath-cast':'forge-breath','forge_core_detonation-cast':'forge-detonation',
'aegis_guard-cast':'aegis-guard','aegis_judgement-cast':'aegis-judgement','aegis_lance-cast':'aegis-lance','aegis_lance-broken':'aegis-break',
'jadecrest_stomp-cast':'jade-stomp','jadecrest_pounce-cast':'jade-pounce','jadecrest_roar-cast':'jade-roar'}
# the second sound of a shot belongs to its landing (see tower.py)
HITS={'training_wisp-attack':[(.64,[1])],'relic_scavenger-attack':[(.51,[1])]}
cues_of=lambda key: MON[GAME[key]]
rank=lambda key: 'boss' if key.rsplit('-',1)[0] in BOSS else 'foe'
def level(key): return (.62 if GAME[key].startswith('b-') else 1.)*(.85 if rank(key)=='foe' and GAME[key].startswith(('b-','examiner')) else 1.)
