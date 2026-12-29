"""what the weekly boss Regulus sounds like, written like tower.py: heavy gold, marble and fire. One set of sounds for his three difficulties.
Skills count from the first moment of the cast, the awakening and the stones from the event of the fight. His weapons fly as regulus-attacks.ts paints them."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from tower import CUES,TONE,DULL
TONE.update({
'rg-gate':('',1.4),'rg-fly':('',1.5),'rg-cut':('highshelf=f=3500:g=-5',1.3),'rg-sword':('highshelf=f=2000:g=-10,lowpass=f=4000',1.3),'rg-decree':('',1.7,.2),
'rg-lance':('highshelf=f=4000:g=-4',1.7,.2),'rg-ruby':('',1.7),'rg-salvo':('',1.3),'rg-rain':(DULL,1.5,.15),'rg-eclipse':('',2.4,.25),'rg-lane':('',1.5),'rg-stake':('',1.8),'rg-axe':('',1.4),
'rg-shut':('highshelf=f=3000:g=-5',1.3),'rg-shatter':('highshelf=f=3500:g=-5',1.3,.1),'rg-core':('',1.6,.2),'rg-hush':('',2.4),'rg-awake':('',1.9,.3),'rg-coins':('highpass=f=300,lowpass=f=3500',1.3),
'rg-roar':('',1.3,.35),'rg-burst':('highshelf=f=3000:g=-6',1.5,.15)})
# the sixteen weapons of the Imperial Barrage: a sword or an axe in every cell, the later ones louder; each sounds when it really lands
LANDED=2.4; EVERY=.15
STRIKE=[[('rg-axe' if i%3==1 else 'rg-stake',f'!{LANDED+EVERY*i+.02:.2f}',.5+.015*i,(.95,1.05,.88,1.,.92)[i%5])]+([('rg-fly',f'!{LANDED+EVERY*i+.32:.2f}',.28,(1.1,.95,1.2)[i%3])] if i%2==0 and i<13 else [])
    +([('slam-2',f'!{LANDED+EVERY*i+.02:.2f}',.55,.9),('rg-shut',f'!{LANDED+EVERY*i+.62:.2f}',.45,1.05),('rg-gate',f'!{LANDED+EVERY*i+.95:.2f}',.3,1.15)] if i==15 else []) for i in range(16)]
CHARGE=[('rg-shut','!.36',.45,1.25),('rg-lane',.08,.5,1.05),('rg-eclipse','!.5',1.),('rg-gate','!1.0',.45,.8),('rg-decree',.6,.55,1.12),('hush',1.85,.04,.5),('rg-salvo','!2.12',.75)]
MON={
'regulus-lance':[('rg-decree',.05,.8),*[('rg-sword',f'!{.24+.228*k:.2f}',.2+.035*k,1.2-.06*k) for k in range(6)],('rg-gate','!.38',.4,1.1),('rg-fly','!1.5',.6,.75),('hush',1.72,.05,.3),('rg-lance','!1.82',1.3),('slam-1','!1.81',.65,.85),('rg-cut','!1.83',.5,.75)],
'regulus-rain':[('rg-ruby',.05,.8),('rg-ruby',1.2,.5,1.22),*[('rg-sword',f'!{t}',g,q) for t,g,q in ((.5,.2,1.1),(1.05,.24,1.),(1.5,.28,.92),(1.85,.32,.85))],('rg-gate','!2.25',.4,.95),('rg-salvo','!2.72',.95,.95),('hush',2.92,.05,.3),
 ('rg-rain','!3.03',1.1),('slam-2','!3.02',.8,.9),('rg-shatter','!3.08',.3,1.2),('rg-stake','!3.1',.5,.9),('rg-axe','!3.16',.45),('rg-stake','!3.22',.45,1.05),('rg-axe','!3.3',.35,.88)],
'regulus-rain-break':[('rg-burst','!.1',1.15),('rg-axe','!.34',.3,.9),('rg-stake','!.5',.3,.85),('rg-axe','!.62',.2,.8)],
'regulus-barrage':CHARGE+[c for s in STRIKE for c in s],
# "ถึงกับทำให้ข้าต้องเอาจริง…" for a second and a half, then the vault bursts open and four more gates with it
'regulus-wake':[('rg-shatter','!.08',.95),('slam-2','!.08',.4),('rg-hush',.25,.9),('hush',1.46,.04,.15),('rg-awake','!1.57',1.3),('rg-roar','!1.98',1.),('rg-coins','!1.95',.3,.6),*[('rg-gate',f'!{1.95+.1*i:.2f}',.25,1.2-.07*i) for i in range(4)]],
# the stones of the pact: ruby first, gold at the end; with the last one his gates close, the power runs out of him and he slumps on the throne
'regulus-stone':[('rg-shatter','!.08',1.),('slam-2','!.08',.4)],
'regulus-core':[('rg-core','!.08',1.15),('rg-shatter','!.12',.3,1.15)],
'die-regulus':[('rg-core','!.08',1.1),('rg-shatter','!.12',.3,1.15),('rg-shut','!.6',.75,.85),('rg-ruby',.3,.6,.75),('boss-fall','!.9',.6,.95)],
'b-regulus':[('rg-gate','!.32',.22,1.25),('rg-fly','!.62',.5),('rg-cut','!.86',1.)],
}
CUES.update({('basic-'+k if k.startswith('b-') else k):v for k,v in MON.items()})
TIERS=[f'regulus_{t}' for t in ('normal','hard','nightmare')]
GAME={**{f'{r}-{slot}':k for r in TIERS for slot,k in (('attack','b-regulus'),('stone','regulus-stone'),('core','regulus-core'),('death','die-regulus'))},
'royal_lance-cast':'regulus-lance','treasury_rain-cast':'regulus-rain','treasury_rain-broken':'regulus-rain-break','imperial_barrage-cast':'regulus-barrage','open_vault-phase':'regulus-wake'}
_n=len(CHARGE); HITS={'imperial_barrage-cast':[(LANDED+EVERY*i,[_n+sum(map(len,STRIKE[:i]))+j for j in range(len(s))]) for i,s in enumerate(STRIKE)]}
cues_of=lambda key: MON[GAME[key]]
rank=lambda key: 'boss'
level=lambda key: .62 if GAME[key].startswith('b-') else 1.
