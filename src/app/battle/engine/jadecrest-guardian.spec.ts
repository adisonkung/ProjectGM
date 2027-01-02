import { withSwitches } from '../../../testing/switches';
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
  withSwitches('ascensionFreeChoice');
  it('selects the new second guardian every weekday and keeps the same kit at all three tiers',()=>{
    for(const tier of [1,2,3]){
      const d=MONSTERS[`jadecrest_guardian@${tier}`];
      expect(d.skills).toEqual(JADECREST_GUARDIAN.skills);
      expect(d.animation.sheet).toBe('enemy-jadecrest-guardian.png');
      for(let day=0;day<7;day++)expect(ascensionSelection(tier,'jadecrest_guardian',new Date(2026,10,1+day)).enemies[0].enemy).toBe(d.id);
    }
    expect(MONSTERS['moonblade_ronin@1']).toBeDefined(); // existing saved/review encounters stay valid
  });
  it('presses the paw print into the marked cells and raises the claws in the same place, in both directions',()=>{
    const b=SHEETS['enemy-jadecrest-guardian.png'].monsterFx!['stomp'];
    expect(b.activate).toEqual(['jc12-slam-back','jc12-slam-front']);
    for(const name of ['jc12-mark-back','jc12-mark-front','jc12-slam-back','jc12-slam-front']){
      const d=FX[name];
      expect(d.groundFromBodyFront).withContext(name).toBeTrue();
      expect(d.groundArea).withContext(name).toBe('FRONT_RECT_2X3');
      expect(d.attach).withContext(name).toBeFalse();
      expect(d.layer).withContext(name).toBe(name.endsWith('back')?'under':undefined);
      for(const left of [true,false]){
        const front={r:2,c:left?8:11};
        expect(groundFxCell(d,front,front,left)).toEqual({r:2,c:left?6.5:12.5});
        expect(fxPlacement(d,80,0,0,left,0).flip).toBe(left);
      }
    }
    // the claws are up within a tenth of a second of the blow
    expect(FX['jc12-slam-front'].frameMs).toBeLessThan(45);
  });
  it('ends every charge on the cast clock and keeps the scenery on the ground he stands on',()=>{
    const sh=SHEETS['enemy-jadecrest-guardian.png'];
    for(const [clip,skill] of [['stomp','jadecrest_stomp'],['pounce','jadecrest_pounce'],['roar','jadecrest_roar']]){
      const binding=sh.monsterFx![clip],def=JADECREST_SKILLS[skill];
      for(const n of binding.cast!){
        const track=binding.tracks?.[n],end=track?track.durationMs/1000:fxLength(FX[n]);
        expect(end).withContext(n).toBeLessThanOrEqual(def.castTime+1e-6);
        expect(fxPoseAt(FX[n],def.castTime,false,track).done).withContext(n).toBeTrue();
      }
      expect(castTimeline(def,JADECREST_GUARDIAN.animation).activation).toBe(def.castTime);
    }
    for(const n of ['jc12-breath-back','jc12-breath-front','jc12-roar-back','jc12-roar-front']){
      expect(FX[n].dy).toBe(27.25);expect(FX[n].attach).toBeFalse();
      expect(fxPlacement(FX[n],80,0,0,true,0).flip).toBeTrue();
    }
  });
  it('loops the pounce warning and drives the wake along the leap until the landing',()=>{
    const binding=SHEETS['enemy-jadecrest-guardian.png'].monsterFx!['pounce'];
    const trail=binding.tracks!['jc12-trail'],wake=FX['jc12-trail'];
    expect(fxPoseAt(wake,1.1,false,trail).visible).toBeFalse();
    expect(fxPoseAt(wake,1.35,false,trail).visible).toBeTrue();
    expect(fxPoseAt(wake,1.35,false,trail).frame).toBe(Math.floor(.25*wake.frames));
    expect(fxPoseAt(wake,1.35,false,trail).dy).toBeLessThan(-60);
    expect(fxPoseAt(wake,1.5,false,trail).dy).toBeCloseTo(-112.5);
    expect(fxPoseAt(wake,1.8,false,trail).done).toBeTrue();
    const mark=FX['jc12-target-front'];
    expect(mark.pair).toBe('jc12-target-back');
    expect(fxLength(mark)).toBeCloseTo(1.2);
    for(const name of binding.activate!) {
      expect(fxLength(FX[name])).toBeCloseTo(1.5);
      expect(FX[name].attach).toBeFalse();
      expect(FX[name].dy).toBe(27.25);
    }
  });
  it('follows the raised paws with jade light on the cast clock',()=>{
    const paw=SHEETS['enemy-jadecrest-guardian.png'].monsterFx!['stomp'].tracks!;
    for(const name of ['jc12-paw-near','jc12-paw-far']){
      expect(fxPoseAt(FX[name],.4,false,paw[name]).visible).toBeFalse();
      expect(fxPoseAt(FX[name],.95,false,paw[name]).dy!).toBeLessThan(-250);
      expect(fxPoseAt(FX[name],1.3,false,paw[name]).done).toBeTrue();
    }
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
