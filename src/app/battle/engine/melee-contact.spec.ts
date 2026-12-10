import '../../../testing/legacy-monsters';
import { CLASS_BASE } from '../../core/data/classes';
import { ENEMIES } from '../../core/data/enemies';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { StageDef } from '../../core/models/stage';
import { BattleEngine, BattleEvent, BattleUnit } from './battle-engine';
import { applyBuff } from './buffs';
import { ContactBody, inBasicAttackRange, MELEE_STEP_IN, meleeStanceOffset, meleeStandY } from './melee-contact';

const body = (r: number, c: number): ContactBody => ({ pos: { r, c }, x: c, y: r });

describe('Fractional melee contact geometry', () => {
  it('requires half-lane contact, even though diagonal logical cells are adjacent', () => {
    const a = body(1, 6), b = body(2, 7);
    expect(inBasicAttackRange(a, b, 1)).toBeFalse();
    a.y += .25; b.y -= .25;
    expect(inBasicAttackRange(a, b, 1)).toBeTrue();
    a.y -= .1;
    expect(inBasicAttackRange(a, b, 1)).toBeFalse();
  });
  it('allows one mover to close half a cell, up or down; never changes the logical lane', () => {
    const a = body(1, 6);
    expect(meleeStandY(a, body(2, 7))).toBe(1.5);
    expect(meleeStandY(a, body(0, 7))).toBe(.5);
    expect(meleeStandY(a, body(1, 7))).toBe(1);
    expect(a.pos).toEqual({ r: 1, c: 6 });
  });
  it('does not hit early while the bodies are still gliding into adjacent columns', () => {
    const a = body(1, 6), b = body(1, 7);
    a.x = 5.5;
    expect(inBasicAttackRange(a, b, 1)).toBeFalse();
    a.x = 6;
    expect(inBasicAttackRange(a, b, 1)).toBeTrue();
  });
  it('approaches a large boss by the nearest occupied lane rather than its anchor', () => {
    const boss = { ...body(2, 10), footprint: { rows: 3, cols: 2, anchorR: 2, anchorC: 0 } };
    for (const r of [0, 1, 2]) {
      const a = body(r, 9);
      expect(meleeStandY(a, boss)).toBe(r);
      expect(inBasicAttackRange(a, boss, 1)).toBeTrue();
    }
  });
  it('keeps ranged logical reach and monster horizontal swing tolerance', () => {
    const a = body(0, 2), b = body(2, 7);
    expect(inBasicAttackRange(a, b, 5)).toBeTrue();
    expect(inBasicAttackRange(a, b, 4)).toBeFalse();
    const near = body(0, 3); near.x = 3.2;
    expect(inBasicAttackRange(a, near, 1)).toBeFalse();
    expect(inBasicAttackRange(a, near, 1, .25)).toBeTrue();
    near.y = 1;
    expect(inBasicAttackRange(a, near, 1, .25)).toBeFalse();
  });
});

function encounter(heroLane = 1, foeLane = 2) {
  const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies: [{ enemy: 'legacy_forest_wolf', r: 0, c: 1 }] };
  const e = new BattleEngine({ allies: [{ name: 'Melee', cls: 'fighter', heroId: 'bailong',
    stats: { ...CLASS_BASE.fighter, hp: 99999 }, pos: { r: 0, c: 1 } }], stage, enemyTemplates: ENEMIES, seed: 7 });
  e.step(.05);
  const h = e.units.find(u => u.side === 'ally')!, f = e.units.find(u => u.side !== 'ally')!;
  const place = (u: BattleUnit, r: number, c: number) => (e as any).relocate(u, { r, c }, 'blink');
  place(h, heroLane, 6); place(f, foeLane, 7);
  h.cd1 = h.cd2 = 999; h.mana = 0; h.atkCd = 0; h.castLock = 0;
  f.maxHp = f.hp = 99999; f.castSkills = []; f.monster!.state = 'IDLE'; f.monster!.attackCooldownRemaining = 0;
  e.drainEvents();
  const events: BattleEvent[] = [];
  const tick = () => { e.step(.05); const out = e.drainEvents(); events.push(...out); return out; };
  const run = (n = 40) => { for (let i = 0; i < n; i++) tick(); };
  const stop = (u: BattleUnit, kind: 'root' | 'stun') => applyBuff(u, STATUS_EFFECTS[kind], 0, { duration: 999 });
  return { e, h, f, place, events, tick, run, stop };
}

describe('Melee contact during real combat', () => {
  for (const lane of [0, 2]) it(`walks half a lane toward a stationary foe in lane ${lane} before swinging`, () => {
    const b = encounter(1, lane); b.stop(b.f, 'stun');
    let started = false;
    for (let i = 0; i < 60 && !started; i++) {
      started = b.tick().some(e => e.type === 'attack' && e.src === b.h.id);
      if (started) {
        expect(Math.abs(b.h.y - b.f.y)).toBeLessThanOrEqual(.51);
        expect(Math.abs(b.h.y - 1)).toBeGreaterThanOrEqual(.49);
      }
    }
    expect(started).toBeTrue();
    expect(b.h.pos).toEqual({ r: 1, c: 6 });
  });
  it('both melee sides close fractionally without changing cells before their first attack', () => {
    const b = encounter(); let started = false;
    for (let i = 0; i < 60 && !started; i++) started = b.tick().some(e => e.type === 'attack');
    expect(started).toBeTrue();
    expect(b.h.y).toBeGreaterThan(1.1);
    expect(b.f.y).toBeLessThan(1.9);
    expect(Math.abs(b.h.y - b.f.y)).toBeLessThanOrEqual(.51);
    expect(b.h.pos).toEqual({ r: 1, c: 6 });
    expect(b.f.pos).toEqual({ r: 2, c: 7 });
  });
  it('rooted opponents in diagonal cells cannot close or exchange melee hits', () => {
    const b = encounter(); b.stop(b.h, 'root'); b.stop(b.f, 'root'); b.run();
    expect(b.events.filter(e => e.type === 'attack')).toEqual([]);
    expect(b.h.y).toBe(1); expect(b.f.y).toBe(2);
  });
  it('same-lane contact still attacks without a vertical detour', () => {
    const b = encounter(1, 1); b.stop(b.f, 'stun'); b.run(12);   // after its short step-in
    expect(b.events.some(e => e.type === 'attack' && e.src === b.h.id)).toBeTrue();
    expect(b.h.y).toBe(1);
  });
  it('a hero misses when its target leaves physical reach during the windup', () => {
    const b = encounter(); b.h.y = 1.5; b.stop(b.h, 'root'); b.stop(b.f, 'stun');
    expect(b.e.skills.basic(b.h, b.f)).toBeTrue();
    b.place(b.f, 0, 7); const hp = b.f.hp;
    b.run(20);
    expect(b.f.hp).toBe(hp);
    expect(b.events.some(e => e.type === 'miss' && e.src === b.h.id)).toBeTrue();
  });
  it('a monster also misses when its target leaves contact during the windup', () => {
    const b = encounter(); b.f.y = 1.5; b.h.castLock = 999;
    let started = false;
    for (let i = 0; i < 30 && !started; i++) started = b.tick().some(e => e.type === 'attack' && e.src === b.f.id);
    expect(started).toBeTrue(); b.place(b.h, 0, 6); const hp = b.h.hp;
    b.run(20);
    expect(b.h.hp).toBe(hp);
    expect(b.events.some(e => e.type === 'miss' && e.src === b.f.id)).toBeTrue();
  });
});


describe('Melee arrival before basic windup',()=>{
 it('does not start a hero swing while already in reach but still sliding into its column',()=>{
  const b=encounter(1,1);b.stop(b.f,'stun');b.h.range=1.5;b.h.x=5.75;
  let first:{x:number;y:number}|undefined;
  const off=b.e.subscribe(e=>{if(e.type==='attack'&&e.src===b.h.id&&!first)first={x:b.h.x,y:b.h.y};});
  b.run(20);off();expect(first).toBeDefined();expect(first!.x).toBeCloseTo(6+MELEE_STEP_IN,8);expect(first!.y).toBe(1);
 });
 it('also plants a moving melee monster before emitting its attack event',()=>{
  const b=encounter(1,1);b.h.castLock=999;b.f.x=7.15;
  let first:number|undefined;const off=b.e.subscribe(e=>{if(e.type==='attack'&&e.src===b.f.id&&first==null)first=b.f.x;});
  b.run(20);off();expect(first).toBeDefined();expect(first!).toBeCloseTo(7-MELEE_STEP_IN,8);
 });
 it('finishes exact-duration dash displacement before starting a normal melee swing',()=>{
  const b=encounter(1,1);b.stop(b.f,'stun');b.h.range=1.5;b.h.x=5.6;const start=b.e.time;
  b.h.dashMotion={fromX:5,fromY:1,toX:6,toY:1,start,duration:.5};
  let first:number|undefined;const off=b.e.subscribe(e=>{if(e.type==='attack'&&e.src===b.h.id&&first==null)first=b.e.time;});
  b.run(25);off();expect(first).toBeDefined();expect(first!).toBeGreaterThanOrEqual(start+.5-1e-8);
 });
 it('does not swing if planting the last fraction would leave the target outside real reach',()=>{
  // planted on its stance (6 + step) the foe, pushed past its own band, is still out of reach
  const b=encounter(1,1);b.h.range=1;b.h.x=6+MELEE_STEP_IN-.04;b.f.x=7+MELEE_STEP_IN+.05;
  expect(b.e.skills.basic(b.h,b.f)).toBeFalse();
 });
 it('keeps ranged basic actions available while the shooter is repositioning',()=>{
  const b=encounter(1,1);b.h.range=5;b.h.x=5.6;b.stop(b.f,'stun');
  expect(b.e.skills.basic(b.h,b.f)).toBeTrue();
 });
});


describe('Melee step-in stance (user 2026-12-10: no swing from a full cell away)', () => {
  it('steps toward the foe column, beside a foe in its own column, never moves the logical cell', () => {
    const a = body(1, 6);
    expect(meleeStanceOffset(a, body(1, 7), -1)).toBe(MELEE_STEP_IN);
    expect(meleeStanceOffset(a, body(2, 5), -1)).toBe(-MELEE_STEP_IN);
    expect(meleeStanceOffset(a, body(2, 6), -1)).toBe(-MELEE_STEP_IN); // a hero stands on its own (left) side
    expect(meleeStanceOffset(a, body(2, 6), 1)).toBe(MELEE_STEP_IN);
    expect(meleeStanceOffset({ ...a, footprint: { rows: 2, cols: 2, anchorR: 0, anchorC: 0 } }, body(1, 8), 1)).toBe(0);
    expect(a.pos).toEqual({ r: 1, c: 6 });
  });
  it('closes in on a stunned foe before the first swing, then swings from there', () => {
    const b = encounter(1, 1); b.stop(b.f, 'stun');
    let at: number | undefined;
    const off = b.e.subscribe(e => { if (e.type === 'attack' && e.src === b.h.id && at == null) at = b.h.x; });
    b.run(40); off();
    expect(at).toBeCloseTo(6 + MELEE_STEP_IN, 8);
    expect(b.f.x).toBe(7);
    expect(b.h.pos).toEqual({ r: 1, c: 6 });
  });
  it('two melee bodies trading blows end about half a cell apart', () => {
    const b = encounter(1, 1);
    const firsts = new Map<number, number>();
    const off = b.e.subscribe(e => { if (e.type === 'attack' && !firsts.has(e.src)) firsts.set(e.src, e.src === b.h.id ? b.h.x : b.f.x); });
    b.run(60); off();
    expect(firsts.get(b.h.id)).toBeCloseTo(6 + MELEE_STEP_IN, 8);
    expect(firsts.get(b.f.id)).toBeCloseTo(7 - MELEE_STEP_IN, 8);
  });
  it('stands beside a foe in its own column instead of on top of it', () => {
    const b = encounter(1, 2); b.place(b.f, 2, 6); b.stop(b.f, 'stun');
    let at: number | undefined;
    const off = b.e.subscribe(e => { if (e.type === 'attack' && e.src === b.h.id && at == null) at = b.h.x; });
    b.run(40); off();
    expect(at).toBeCloseTo(6 - MELEE_STEP_IN, 8);
  });
  it('a stance shift of the target during the windup never turns the hit into a miss', () => {
    const b = encounter(1, 1); b.stop(b.f, 'stun');
    for (let i = 0; i < 40 && Math.abs(b.h.x - (6 + MELEE_STEP_IN)) > 1e-6; i++) b.tick();
    b.stop(b.h, 'root');
    expect(b.e.skills.basic(b.h, b.f)).toBeTrue();
    b.f.x = 7 + MELEE_STEP_IN; const hp = b.f.hp; // the foe leaned away toward another hero
    b.run(20);
    expect(b.f.hp).toBeLessThan(hp);
    expect(b.events.some(e => e.type === 'miss' && e.src === b.h.id)).toBeFalse();
  });
  it('keeps its stance once the foe is gone (no shuffle back to the cell centre)', () => {
    const b = encounter(1, 1); b.stop(b.f, 'stun');
    for (let i = 0; i < 40 && Math.abs(b.h.x - (6 + MELEE_STEP_IN)) > 1e-6; i++) b.tick();
    b.stop(b.h, 'root');
    b.f.hp = 0; b.f.alive = false; b.f.life = 'DEAD_VISIBLE';
    b.run(4);
    expect(b.h.x).toBeCloseTo(6 + MELEE_STEP_IN, 8);
  });
});
