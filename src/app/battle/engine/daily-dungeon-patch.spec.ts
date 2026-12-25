import { battleSpriteFiles, stageMonsterSprites } from '../render/battle-assets';
import { FARM_DUNGEONS } from '../../core/data/economy';
import { ENEMIES } from '../../core/data/enemies';
import { MONSTERS, MONSTER_SKILLS, PROJECTILES, attackWindupOf } from '../../core/data/monsters';
import { FX, SHEETS } from '../../core/data/sprites';
import { CLASS_BASE } from '../../core/data/classes';
import { wavesOf } from '../../core/models/stage';
import { BattleEngine, BattleEvent, BattleUnit } from './battle-engine';

const DT = .05;
const roster = {
  TRAINING: ['training_wisp','wooden_disciple','spirit_examiner','grand_training_sentinel'],
  EQUIPMENT: ['ore_beetle','cave_gnawer','relic_scavenger','ancient_forge_guardian'],
};
function fixture(id: string, extra: string[] = []) {
  const e = new BattleEngine({ seed: 7, enemyTemplates: ENEMIES, monsters: MONSTERS,
    allies: [0,1,2].map(i => ({ name: 'target', cls: 'tank', heroId: 'bailong', heroUid: i+1,
      stats: { ...CLASS_BASE.tank, hp: 100000, atk: 1 }, pos: {r:0,c:i} })),
    stage: { floor: 0, mode: 'eliminate', rulePreset: 'arena', timeLimit: 300,
      enemies: [id,...extra].map((enemy,i)=>({enemy,r:0,c:i})) } });
  const freeze = () => e.units.forEach(u => {
    u.castLock=1e6;u.moveCd=1e6;u.cd1=u.cd2=1e6;
    if(u.monster){u.monster.attackCooldownRemaining=1e6;for(const c of u.castSkills)c.cd=Infinity;}
  });
  freeze(); e.step(DT); freeze();
  const caster=e.units.find(u=>u.monster?.definitionId===id)!;
  caster.monster!.state='IDLE';caster.monster!.facingDirection=-1;
  const heroes=e.units.filter(u=>!u.monster);
  const place=(u:BattleUnit,r:number,c:number)=>{e.grid.move(u.id,u.pos,{r,c});u.pos={r,c};u.x=c;u.y=r;};
  place(caster,1,8);heroes.forEach((h,i)=>place(h,1,6-i*2));
  const log: (BattleEvent & {t:number})[]=[];
  const drain=()=>e.drainEvents().forEach(ev=>log.push({...ev,t:e.time}));
  e.drainEvents();
  const run=(seconds:number)=>{for(let i=0;i<Math.round(seconds/DT);i++){freeze();e.step(DT);drain();}};
  const cast=(skill:string)=>{caster.castSkills.find(c=>c.def.id===skill)!.cd=0;expect(e.requestMonsterSkill(caster.id,skill)).toBeTrue();drain();};
  return {e,caster,heroes,place,log,run,cast,freeze,drain};
}

describe('Daily dungeon Patch 1',()=>{
  it('uses all four intended types at every existing tier; preserves three loot carriers with no elite',()=>{
    for(const d of FARM_DUNGEONS.filter(d=>d.type==='TRAINING'||d.type==='EQUIPMENT')){
      const ids=[...wavesOf(d.stage).flatMap(w=>[...w.spawns,...(w.reinforcements??[]).flatMap(g=>g.spawns)]),...(d.stage.special?.horde?.groups.flat()??[])].map(s=>s.monsterId);
      expect([...new Set(ids.map(id=>id.split('@')[0]))].sort()).withContext(d.id).toEqual([...roster[d.type as keyof typeof roster]].sort());
      for(const id of ids)expect(MONSTERS[id]).withContext(id).toBeDefined();
      if(d.type==='EQUIPMENT'){
        expect(ids.filter(id=>MONSTERS[id].tags.includes('treasure')).length).toBe(3);
        expect(ids.every(id=>MONSTERS[id].rank!=='ELITE')).toBeTrue();
      }
    }
  });
  it('has the exact skill counts and approved native frames, facing convention and projectile separation',()=>{
    for(const [id,count] of Object.entries({training_wisp:0,wooden_disciple:0,spirit_examiner:1,grand_training_sentinel:2,ore_beetle:0,cave_gnawer:0,relic_scavenger:0,ancient_forge_guardian:2})){
      const m=MONSTERS[id],sh=SHEETS[m.animation.sheet!];expect(m.skills.length).withContext(id).toBe(count);
      expect(sh.cellW).toBe(256);expect(sh.cellH).toBe(272);expect(sh.pixelated).toBeTrue();
      expect(sh.anims.die!.frames).toBe(8);expect(sh.anims.attack!.frames).toBe(8);
      expect(m.animation.clips['death'].events?.at(-1)?.event).toBe('DEATH_COMPLETE');
    }
    expect(PROJECTILES['relic_bolt'].fx).toBe('relic-bolt');
    expect(attackWindupOf(MONSTERS['relic_scavenger'])).toBeCloseTo(.1275);
    expect(attackWindupOf(MONSTERS['training_wisp'])).toBeCloseTo(.255);
  });
  it('ranged basics spawn exactly one separate projectile and one damage hit at their semantic event',()=>{
    for(const id of ['training_wisp','relic_scavenger']){
      const f=fixture(id);const m=f.caster.monster!;
      f.caster.castLock=0;m.state='IDLE';m.hurtTimer=0;m.attackCooldownRemaining=0;m.thinkTimer=0;
      for(let i=0;i<16;i++){f.e.step(DT);f.drain();}
      const shots=f.log.filter(e=>e.type==='projectile');
      expect(shots.length).withContext(id).toBe(1);
      expect(f.log.filter(e=>e.type==='damage').length).withContext(id).toBe(1);
      const spawn=f.log.find(e=>e.type==='animEvent'&&e.event==='PROJECTILE_SPAWN');
      expect(spawn).withContext(id).toBeDefined();expect(spawn?.t).toBe(shots[0]?.t);
    }
  });
  it('preloads every staged VFX, ground wave and separate projectile before dungeon entry',()=>{
    const files=battleSpriteFiles(FARM_DUNGEONS.filter(d=>d.type==='TRAINING'||d.type==='EQUIPMENT').flatMap(d=>stageMonsterSprites(d.stage)));
    for(const name of ['ts11-gate-back','ts11-gate-front','ts11-burst-back','ts11-slam-back','ts11-slam-front','ts11-breaker-back','ts11-breaker-front','af11-draw-front','af11-blast-back','af11-blast-front','af11-slag-back','af11-slag-front','forge-core-call','forge-core-call-rock','forge-core-blast','forge-core-blast-fire','relic-bolt']){
      expect(files).withContext(name).toContain(FX[name].file);
    }
  });
  it('Training Chant buffs living allied monsters at activation, never heroes or dead allies',()=>{
    const f=fixture('spirit_examiner',['wooden_disciple','training_wisp']);
    const ally=f.e.units.find(u=>u.monster?.definitionId==='wooden_disciple')!;
    const dead=f.e.units.find(u=>u.monster?.definitionId==='training_wisp')!;dead.alive=false;
    f.cast('training_chant');f.run(1.9);expect(ally.buffs.length).toBe(0);
    f.run(.2);expect(ally.buffs.some(b=>b.def.id==='rally_haste')).toBeTrue();
    expect(f.heroes.every(h=>h.buffs.length===0)).toBeTrue();expect(dead.buffs.length).toBe(0);
    expect(f.log.filter(e=>e.type==='skillActivated').length).toBe(1);
  });
  it('Training Slam hits both 2×3 sides at once and skips enemies outside the footprint',()=>{
    const f=fixture('grand_training_sentinel');f.place(f.heroes[1],1,9);
    f.cast('training_slam');f.run(1.15);expect(f.heroes[0].hp).toBe(f.heroes[0].maxHp);
    f.run(.1);expect(f.heroes[0].hp).toBeLessThan(f.heroes[0].maxHp);expect(f.heroes[1].hp).toBeLessThan(f.heroes[1].maxHp);
    expect(f.heroes[2].hp).toBe(f.heroes[2].maxHp);
    expect(f.e.projectiles.length).toBe(0);expect(f.log.filter(e=>e.type==='damage').length).toBe(2);
  });
  it('Trial Pulse sweeps toward the heroes and hits near/far targets at different actual travel times, once each',()=>{
    const f=fixture('grand_training_sentinel');f.cast('trial_pulse');f.run(1.05);
    expect(f.heroes.every(h=>h.hp===h.maxHp)).toBeTrue();expect(f.e.projectiles[0].vx).toBeLessThan(0);
    f.run(1.5);
    const hits=f.log.filter((e): e is Extract<typeof e,{type:'damage'}>=>e.type==='damage');
    expect(hits.map(h=>h.dst)).toEqual(f.heroes.map(h=>h.id));
    expect(hits[1].t-hits[0].t).toBeGreaterThan(.2);expect(hits[2].t-hits[1].t).toBeGreaterThan(.2);
    expect(f.log.flatMap(e=>e.type==='groundWave'?[e.left]:[])).toEqual([true,false]);
  });
  it('Trial Pulse hits behind the boss and deals one hit to a target in both waves at the origin',()=>{
    const f=fixture('grand_training_sentinel');
    f.place(f.heroes[1],1,10);f.place(f.heroes[2],1,8);
    f.cast('trial_pulse');f.run(2.5);
    const hits=f.log.filter(e=>e.type==='damage');
    for(const hero of f.heroes)expect(hits.filter(e=>e.dst===hero.id).length).toBe(1);
  });
  it('a released wave skips allies, dead/untargetable units and targets that move out of its lane',()=>{
    const f=fixture('grand_training_sentinel',['wooden_disciple']);
    const ally=f.e.units.find(u=>u.monster?.definitionId==='wooden_disciple')!;f.place(ally,1,7);
    f.cast('trial_pulse');f.run(1.05);f.place(f.heroes[1],0,4);f.heroes[2].targetable=false;f.run(1.6);
    expect(ally.hp).toBe(ally.maxHp);expect(f.heroes[0].hp).toBeLessThan(f.heroes[0].maxHp);
    expect(f.heroes[1].hp).toBe(f.heroes[1].maxHp);expect(f.heroes[2].hp).toBe(f.heroes[2].maxHp);
  });
  it('Furnace Breath has a nondamaging charge, Main F4 hit and visual-only residue',()=>{
    const f=fixture('ancient_forge_guardian');f.cast('furnace_breath');f.run(1.05);
    expect(f.heroes.every(h=>h.hp===h.maxHp)).toBeTrue();f.run(.1);
    const after=f.heroes.map(h=>h.hp);expect(after[0]).toBeLessThan(f.heroes[0].maxHp);
    const heroCells=f.heroes.map(h=>({...h.pos})); f.heroes.forEach((h,i)=>f.place(h,0,i));
    f.run(3);expect(f.heroes.map(h=>h.hp)).toEqual(after);expect(f.e.fields.active.length).toBe(0);
    const main=f.log.find(e=>e.type==='monsterGround'&&e.fx==='af11-blast-front')!;
    const hit=f.log.find(e=>e.type==='skillActivated')!;expect(hit.t-main.t).toBeCloseTo(.3,4);
    const residual=f.log.find(e=>e.type==='monsterGround'&&e.fx==='af11-slag-front');
    if(residual?.type!=='monsterGround')throw new Error('Missing Furnace Breath residual');
    expect(residual.cells.length).toBe(1);expect(heroCells).toContain(residual.cells[0]);
    expect(residual.loop).toBeTrue();expect(residual.durationMs).toBe(1800);
  });
  it('Core warning and explosion share frozen cells; Main F3 hits all occupied warned nodes simultaneously',()=>{
    const f=fixture('ancient_forge_guardian');f.cast('forge_core_detonation');f.run(.95);
    expect(f.heroes.every(h=>h.hp===h.maxHp)).toBeTrue();f.run(.1);
    const warning=f.log.find((e):e is Extract<typeof e,{type:'monsterGround'}>=>e.type==='monsterGround'&&e.fx==='forge-core-call')!;
    const main=f.log.find((e):e is Extract<typeof e,{type:'monsterGround'}>=>e.type==='monsterGround'&&e.fx==='forge-core-blast')!;
    expect(main.cells).toEqual(warning.cells);expect(FX[main.fx].pivot).toEqual(FX[warning.fx].pivot);
    expect(FX[main.fx].fitCells!).toBeGreaterThan(FX[warning.fx].fitCells!);
    const hits=f.log.filter(e=>e.type==='damage');expect(hits.length).toBe(3);expect(new Set(hits.map(e=>e.t)).size).toBe(1);
    expect(hits[0].t-main.t).toBeCloseTo(.2,4);expect(f.e.projectiles.length).toBe(0);
  });
  it('Core hits the occupants of the warned area rather than following a hero who leaves it',()=>{
    const f=fixture('ancient_forge_guardian');f.cast('forge_core_detonation');f.place(f.heroes[0],0,0);f.run(1.1);
    expect(f.heroes[0].hp).toBe(f.heroes[0].maxHp);expect(f.heroes[1].hp).toBeLessThan(f.heroes[1].maxHp);
  });
  it('all Training/Hunt tiers complete, defeat and restart through the existing stage/wave lifecycle',()=>{
    for(const d of FARM_DUNGEONS.filter(d=>d.type==='TRAINING'||d.type==='EQUIPMENT')){
      const make=(strong:boolean)=>new BattleEngine({seed:3,enemyTemplates:ENEMIES,monsters:MONSTERS,autoUlt:false,
        allies:[0,1,2].map(i=>({name:'lifecycle fixture',cls:'archer',stats:{...CLASS_BASE.archer,hp:strong?1e8:1,atk:strong?1e7:0,def:0,range:strong?16:1,moveSpeed:5,atkSpeed:3},pos:{r:0,c:i}})),stage:d.stage});
      const win=make(true);expect(win.run(DT,400)).withContext(d.id+' completion').toBe('win');
      if(d.type==='EQUIPMENT'){
        expect(win.stageResult!.mode!.carriersTotal).withContext(d.id).toBe(3);
        expect(win.stageResult!.mode!.carriersKilled).withContext(d.id).toBe(3);
      }
      expect(make(false).run(DT,400)).withContext(d.id+' defeat').toBe('lose');
      const restart=make(true);expect(restart.time).toBe(0);expect(restart.projectiles.length).toBe(0);
      expect(restart.run(DT,400)).withContext(d.id+' restart').toBe('win');
    }
  });
  it('interrupted/dead casters cannot produce the delayed skill hit or residue',()=>{
    for(const skill of ['furnace_breath','forge_core_detonation']) for (const stop of ['death','interrupt']){
      const f=fixture('ancient_forge_guardian');f.cast(skill);f.run(.85);
      if (stop==='death') f.caster.alive=false;
      else (f.e as any).tryInterrupt(f.heroes[0],f.caster);
      f.run(3);
      expect(f.log.some(e=>e.type==='skillActivated')).toBeFalse();expect(f.heroes.every(h=>h.hp===h.maxHp)).toBeTrue();
      expect(f.log.some(e=>e.type==='monsterGround'&&e.fx==='af11-slag-front')).toBeFalse();
    }
  });
});
