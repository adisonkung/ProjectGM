import { JADECREST_GUARDIAN, JADECREST_SKILLS } from '../../core/data/jadecrest-guardian';
import { ascensionDuel, ascensionSelection } from '../../core/data/economy';
import { HERO_BY_ID } from '../../core/data/heroes';
import { MONSTERS, castTimeline } from '../../core/data/monsters';
import { SHEETS, FX } from '../../core/data/sprites';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { createBattle } from '../battle-session';
import { fxLength, fxPlacement, fxPoseAt, groundFxCell } from '../render/fx-clip';
import { BattleEvent, BattleUnit } from './battle-engine';
import { footprintBounds, occupiesCell } from './footprint';
import { hasStatus, modifier } from './buffs';

function duel(skill: string) {
  const h=HERO_BY_ID['garrick'];
  const ally: UnitSpec={name:h.name,cls:h.cls,heroId:h.id,heroUid:1,
    stats:{...heroStats(h,{uid:1,templateId:h.id,level:1,potential:'B'}),hp:999999,atk:1},pos:{r:2,c:1}};
  const e=createBattle({allies:[ally],seed:17,stage:ascensionDuel(1,'jadecrest_guardian')});
  const boss=e.units.find(u=>u.monster)!,hero=e.units.find(u=>!u.monster)!;
  for(const cs of boss.castSkills)cs.cd=cs.def.id === skill ? .1 : Infinity;
  for(const slot of ['skill','skill2','ult'] as const)e.setSkillMode(hero.id,slot,'MANUAL');
  const events:BattleEvent[]=[];
  const run=(seconds:number,until?:()=>boolean)=>{
    for(let i=0;i<seconds/.05;i++){e.step(.05);events.push(...e.drainEvents());if(until?.())break;}
  };
  return{e,boss,hero,events,run};
}

describe('Jadecrest Guardian integration',()=>{
  it('selects the new second guardian every weekday and keeps the same kit at all three tiers',()=>{
    for(const tier of [1,2,3]){
      const d=MONSTERS[`jadecrest_guardian@${tier}`];
      expect(d.skills).toEqual(JADECREST_GUARDIAN.skills);
      expect(d.animation.sheet).toBe('enemy-jadecrest-guardian.png');
      for(let day=0;day<7;day++)expect(ascensionSelection(tier,'jadecrest_guardian',new Date(2026,10,1+day)).enemies[0].enemy).toBe(d.id);
    }
    expect(MONSTERS['moonblade_ronin@1']).toBeDefined(); // existing saved/review encounters stay valid
  });
  it('centres the crystal fan under the targets in both directions with a short paw flash in front',()=>{
    const b=SHEETS['enemy-jadecrest-guardian.png'].monsterFx!['stomp'];
    expect(b.activate).toEqual(['jc-s1-paw','jc-s1-front']);
    const fan=FX['jc-s1-front'];
    expect(fan.groundFromBodyFront).toBeTrue();
    expect(fan.groundArea).toBe('FRONT_RECT_2X3');
    expect(fxLength(fan)).toBeCloseTo(.8);
    expect(fan.frameMs).toBeLessThan(34);
    expect(fxPoseAt(FX['jc-s1-paw'],.05).frame).toBeGreaterThan(0);
    expect(fxPoseAt(FX['jc-s1-paw'],.05).visible).toBeTrue();
    expect(fxPoseAt(FX['jc-s1-paw'],.25).done).toBeTrue();
    expect(fan.layer).toBe('under');
    expect(FX['jc-s1-paw'].layer).not.toBe('under');
    for (const left of [true, false]) {
      const front={r:2,c:left?8:11};
      expect(groundFxCell(fan,front,front,left)).toEqual({r:2,c:left?6.5:12.5});
      expect(fxPlacement(FX['jc-s1-front'],80,0,0,left,0).flip).toBe(left);
      expect(fxPlacement(FX['jc-s3-wave'],80,0,0,left,0).flip).toBe(left);
    }
  });
  it('keeps all three charge rings at the same feet anchor and cancels their flow at activation',()=>{
    const sh=SHEETS['enemy-jadecrest-guardian.png'];
    for(const [clip,skill] of [['stomp','jadecrest_stomp'],['pounce','jadecrest_pounce'],['roar','jadecrest_roar']]){
      const binding=sh.monsterFx![clip],def=JADECREST_SKILLS[skill];
      for(const n of ['jc-charge-under','jc-charge-front']){
        expect(binding.cast).toContain(n);expect(FX[n].dy).toBe(27.25);expect(FX[n].pivot).toEqual([.5,260/384]);
        const track=binding.tracks![n];expect(fxPoseAt(FX[n],track.durationMs/1000,false,track).done).toBeTrue();
      }
      expect(castTimeline(def,JADECREST_GUARDIAN.animation).activation).toBe(def.castTime);
    }
    const trail=sh.monsterFx!['pounce'].tracks!['jc-s2-trail'];
    expect(fxPoseAt(FX['jc-s2-trail'],1.1,false,trail).visible).toBeFalse();
    expect(fxPoseAt(FX['jc-s2-trail'],1.35,false,trail).visible).toBeTrue();
    expect(fxPoseAt(FX['jc-s2-trail'],1.35,false,trail).frame).toBe(6);
    expect(fxPoseAt(FX['jc-s2-trail'],1.35,false,trail).dy).toBeLessThan(-60);
    expect(FX['jc-s2-land'].pivot).toEqual(FX['jc-s2-rim'].pivot);
    expect(FX['jc-s2-land'].dy).toBe(FX['jc-s2-rim'].dy);
    expect(FX['jc-s3-charge'].anchor).toBe('roarCharge');expect(sh.anchors!['roarCharge'][0]).toBeCloseTo(131.25 * sh.displayScale! / 1.25, 5);
  });
  it('loops the pounce warning through both phases and retires the trail on landing',()=>{
    const binding=SHEETS['enemy-jadecrest-guardian.png'].monsterFx!['pounce'];
    const trail=binding.tracks!['jc-s2-trail'];
    const mark=FX['jc-pounce-warning'];
    expect(mark.file).not.toBe(FX['jc-s2-ripple'].file);
    expect(fxLength(mark)).toBeCloseTo(1.2);
    // Sample either side of the seam. In seconds, .6 / .025 rounds just below 24.
    expect(fxPoseAt(mark,.599)).toEqual(jasmine.objectContaining({visible:true,frame:23}));
    expect(fxPoseAt(mark,.601)).toEqual(jasmine.objectContaining({visible:true,frame:0}));
    expect(fxPoseAt(FX['jc-s2-trail'],1.5,false,trail).dy).toBeCloseTo(-112.5);
    expect(fxPoseAt(FX['jc-s2-trail'],1.8,false,trail).done).toBeTrue();
    for(const name of binding.activate!) {
      expect(fxLength(FX[name])).toBeCloseTo(.8);
      expect(FX[name].frameMs).toBeLessThanOrEqual(25);
      expect(FX[name].attach).toBeFalse();
      expect(FX[name].dy).toBe(27.25);
    }
    // The two halves of the painted impact meet along source row 258.
    const land=FX['jc-s2-land'],rim=FX['jc-s2-rim'];
    expect(land.pivot![1]*land.h).toBeCloseTo(258);
    expect(land.fitCells).toBe(rim.fitCells);
    expect(land.layer).toBe('under');
    expect(rim.layer).not.toBe('under');
  });
  it('follows the raised paws and draws the pearl up to the roar on the cast clock',()=>{
    const fx=SHEETS['enemy-jadecrest-guardian.png'].monsterFx!;
    const paw=fx['stomp'].tracks!;
    for(const name of ['jc-s1-near','jc-s1-far']){
      expect(fxPoseAt(FX[name],.4,false,paw[name]).visible).toBeFalse();
      expect(fxPoseAt(FX[name],.95,false,paw[name]).dy!).toBeLessThan(-250);
      expect(fxPoseAt(FX[name],1.3,false,paw[name]).done).toBeTrue();
    }
    const charge=FX['jc-s3-charge'],track=fx['roar'].tracks!['jc-s3-charge'];
    expect(fxPoseAt(charge,1.55,false,track).dy!).toBeLessThan(fxPoseAt(charge,1,false,track).dy!);
    expect(fxPoseAt(charge,1.6,false,track).done).toBeTrue();
    const wave=FX['jc-s3-wave'];
    expect(wave.anchor).toBe('mouth');
    expect(fxLength(wave)).toBeCloseTo(1.08);
    expect(wave.frameMs).toBeLessThanOrEqual(25);
    expect(wave.pivot![0]*wave.w).toBeCloseTo(49);
    expect(wave.pivot![1]*wave.h).toBeCloseTo(182);
  });
  it('commits a free full-body destination, travels for 0.6 seconds, and damages only on landing',()=>{
    const s=duel('jadecrest_pounce');
    s.run(18,()=>!!s.boss.casting);expect(s.boss.casting?.def.id).toBe('jadecrest_pounce');
    const from={...s.boss.pos};
    s.run(3,()=>!!s.boss.dashMotion);
    expect(s.boss.dashMotion).toBeDefined();expect(s.boss.pos).not.toEqual(from);
    expect(s.events.some(e=>e.type==='skillActivated'&&e.skill==='jadecrest_pounce')).toBeFalse();
    const bounds=footprintBounds(s.boss);expect(bounds.r0).toBeGreaterThanOrEqual(0);expect(bounds.r1).toBeLessThan(3);
    expect(bounds.c0).toBeGreaterThanOrEqual(0);expect(bounds.c1).toBeLessThan(16);
    expect(occupiesCell(s.boss,s.hero.pos)).toBeFalse();
    s.run(2,()=>s.events.some(e=>e.type==='skillActivated'&&e.skill==='jadecrest_pounce'));
    const activated=s.events.find(e=>e.type==='skillActivated'&&e.skill==='jadecrest_pounce');
    expect(activated).toBeDefined();expect(s.boss.dashMotion).toBeUndefined();
    const landed = footprintBounds(s.boss);
    expect(s.boss.actionFacing?.left).toBe(s.hero.pos.c < (landed.c0 + landed.c1) / 2);
    expect(s.boss.x).toBeCloseTo(s.e.formation.originPosition+s.boss.pos.c,5);
    expect(s.hero.hp).toBeLessThan(s.hero.maxHp);
  });
  for (const left of [true, false]) {
    it(`flies ${left ? 'left' : 'right'}, turns on landing, then stomps toward the target`, () => {
      const s = duel('jadecrest_pounce');
      const at = left ? 11 : 4;
      const target = left ? 5 : 10;
      const api = s.e as unknown as {
        relocate(u: BattleUnit, cell: {r: number; c: number}, how: 'blink'): void;
      };
      api.relocate(s.boss, {r: 2, c: at}, 'blink');
      api.relocate(s.hero, {r: 2, c: target}, 'blink');
      s.hero.castLock = s.hero.moveCd = 100;
      s.boss.monster!.attackCooldownRemaining = 100;
      s.boss.monster!.home = { ...s.boss.pos };
      s.run(3, () => !!s.boss.dashMotion);
      const flight = s.boss.dashMotion!;
      expect(flight.toX < flight.fromX).toBe(left);
      expect(s.boss.actionFacing?.left).toBe(left);
      const landing = { ...s.boss.pos };
      s.run(1, () => !s.boss.casting);
      expect(s.boss.pos).toEqual(landing);
      expect(s.boss.actionFacing?.left).toBe(!left);
      expect(s.boss.monster!.facingDirection).toBe(left ? 1 : -1);
      expect(s.boss.targetId).toBe(s.hero.id);
      s.run(.4);
      expect(s.boss.actionFacing?.left).toBe(!left);
      s.boss.castSkills.find(cs => cs.def.id === 'jadecrest_stomp')!.cd = 0;
      s.run(3, () => s.events.some(e => e.type === 'skillActivated' && e.skill === 'jadecrest_stomp'));
      const stomp = s.events.find(e => e.type === 'skillActivated' && e.skill === 'jadecrest_stomp');
      expect(stomp?.type === 'skillActivated' && stomp.targets).toContain(s.hero.id);
      expect(s.boss.actionFacing?.left).toBe(!left);
    });
  }
  it('requires protecting and recovering the party instead of cancelling roar with universal Break',()=>{
    const s=duel('jadecrest_roar');s.run(25,()=>s.boss.casting?.def.id==='jadecrest_roar');
    expect(s.boss.casting).not.toBeNull();
    (s.e as unknown as{tryInterrupt(a:typeof s.hero,b:typeof s.boss,n:number):void}).tryInterrupt(s.hero,s.boss,100);
    expect(hasStatus(s.boss,'broken')).toBeFalse();expect(s.boss.casting).not.toBeNull();
    s.run(2);expect(s.events.some(e=>e.type==='skillActivated'&&e.skill==='jadecrest_roar')).toBeTrue();
  });
  it('roars without hurting anybody: he is stronger for a while and every hero is shaken, however far away',()=>{
    const s=duel('jadecrest_roar');
    const activated=()=>s.events.some(e=>e.type==='skillActivated'&&e.skill==='jadecrest_roar');
    expect(JADECREST_SKILLS['jadecrest_roar'].effects.some(e=>e.type==='DAMAGE')).toBeFalse();
    s.run(25,()=>s.boss.casting?.def.id==='jadecrest_roar');
    (s.e as unknown as{relocate(u:BattleUnit,cell:{r:number;c:number},how:'blink'):void}).relocate(s.hero,{r:0,c:0},'blink');
    s.hero.castLock=s.hero.moveCd=100;
    const hp=s.hero.hp;
    s.run(3,activated);
    expect(activated()).toBeTrue();
    expect(s.hero.hp).toBe(hp);
    expect(hasStatus(s.hero,'stun')).toBeFalse();
    expect(hasStatus(s.hero,'jade_dread')).toBeTrue();expect(hasStatus(s.boss,'jade_fury')).toBeTrue();
    expect(modifier(s.boss,'attackMultiplier')).toBeGreaterThan(1);
    expect(modifier(s.hero,'defenseMultiplier')).toBeLessThan(1);
    // a debuff like any other: the healers may take it away
    (s.e as unknown as{cleanse(src:BattleUnit,dst:BattleUnit,count:number):number}).cleanse(s.hero,s.hero,1);
    expect(hasStatus(s.hero,'jade_dread')).toBeFalse();
  });
});
