import { attackRecoveryAt, SHEETS, SheetDef } from '../../core/data/sprites';
import { clipTimeline, UnitClip } from './unit-clip';

/** the Pixi renderer's clip logic: one clock in, a pose out — the same rules as the DOM unit sprite */
describe('UnitClip (one-clock character animation)', () => {
  // a painted hero with plain per-frame clips (attack / walk on `ms`), as the shared fixture
  const kael = SHEETS['hero-yuezheng.png'];
  const a = kael.anims;

  it('idle breathes on the real-time clock (never sped up by x2 / x4) and is frozen when the clock is', () => {
    const c = new UnitClip(kael, 0);
    const ms = (a.idle!.ms ?? 150) / 1000;
    const p0 = c.pose(0, 0, false);
    expect(p0.row).toBe(a.idle!.row);
    expect(c.pose(5, 0, false).col).toBe(p0.col);                                 // game clock ran, idle clock did not
    expect(c.pose(5, ms * 1.01, false).col).not.toBe(p0.col);
  });

  it('an action clip runs on the game clock, then falls back to idle (or walk while moving)', () => {
    const c = new UnitClip(kael, 0);
    c.request({ anim: 'attack' }, 1, 10, false);
    const ms = (a.attack!.ms ?? 85) / 1000;
    expect(c.pose(10, 0, false)).toEqual(jasmine.objectContaining({ row: a.attack!.row, col: 0 }));
    expect(c.pose(10 + 2.5 * ms, 0, false).col).toBe(2);
    expect(c.pose(10 + 2.5 * ms, 0, false).col).toBe(2);                         // same clock = same frame (frozen)
    c.pose(10 + a.attack!.frames * ms + 0.001, 0, false);
    expect(c.name).toBe('idle');
    c.request({ anim: 'attack' }, 2, 20, true);
    c.pose(20 + a.attack!.frames * ms + 0.001, 0, true);
    expect(c.name).toBe('walk');
  });

  it('walking on after the hit of a basic attack drops the recovery frames for the walk cycle (no sliding attack pose)', () => {
    const hit = attackRecoveryAt(a.attack!);
    const c = new UnitClip(kael, 0);
    c.request({ anim: 'attack' }, 1, 10, false);
    // the wind-up is never cut (the engine plants the body until the hit; a grace-period `moving` must not cancel it)
    c.pose(10 + hit * 0.5, 0, true);
    expect(c.name).toBe('attack');
    // standing still: the whole clip plays, recovery included
    c.pose(10 + hit + 0.05, 0, false);
    expect(c.name).toBe('attack');
    // the unit steps away after the hit → walk at once
    const p = c.pose(10 + hit + 0.1, 0, true);
    expect(c.name).toBe('walk');
    expect(p.row).toBe(a.walk!.row);
    // skills are never cut by movement (their own dashes / charges are part of the clip)
    const s = new UnitClip(kael, 0);
    s.request({ anim: 'skill' }, 1, 0, false);
    s.pose(0.6, 0, true);
    expect(s.name).toBe('skill');
  });

  it('hurt never cuts an attack or a skill, unless forced (interrupted cast); death holds its last frame', () => {
    const c = new UnitClip(kael, 0);
    c.request({ anim: 'skill' }, 1, 0, false);
    c.request({ anim: 'hurt' }, 2, 0.1, false);
    expect(c.name).toBe('skill');
    c.request({ anim: 'hurt', force: true }, 3, 0.2, false);
    expect(c.name).toBe('hurt');
    c.request({ anim: 'die' }, 4, 1, false);
    const end = c.pose(99, 0, false);
    expect([end.row, end.col]).toEqual([a.die!.row, a.die!.frames - 1]);
    c.request({ anim: 'attack' }, 5, 100, false);
    expect(c.name).toBe('die');
  });

  it('choreographed clips follow seq + steps (Kael Ult holds the raised sword for 450 ms)', () => {
    const ult = SHEETS['hero-kael.png'].anims.ult!;
    const tl = clipTimeline(ult, 'ult', { anim: 'ult' });
    const steps = ult.steps!;
    expect(tl.duration).toBeCloseTo(steps.reduce((x, y) => x + y, 0) / 1000, 6);
    const hold = steps.indexOf(450);
    const start = steps.slice(0, hold).reduce((x, y) => x + y, 0) / 1000;
    expect(tl.frameAt(start + 0.01)).toBe(ult.seq![hold]);
    expect(tl.frameAt(start + 0.44)).toBe(ult.seq![hold]);
    expect(tl.frameAt(start + 0.46)).toBe(ult.seq![hold + 1]);
  });

  it('Phantom Crossing holds F8 throughout movement and preserves every recovery pose before Idle', () => {
    const sheet = SHEETS['hero-vaelric.png'];
    const tl = clipTimeline(sheet.anims.skill!, 'skill', { anim: 'skill' });
    expect(tl.frameAt(.30 + 1e-7)).toBe(7);
    expect(tl.frameAt(.599999)).toBe(7);
    expect(tl.frameAt(.600001)).toBe(8);
    for (let frame = 9; frame <= 25; frame++) {
      expect(tl.frameAt(.6 + (frame - 9) * .03 + .015)).toBe(frame - 1);
    }
    const c = new UnitClip(sheet, 0);
    c.request({ anim: 'skill' }, 1, 0, false);
    c.request({ anim: 'hurt' }, 2, .7, false);
    expect(c.pose(1.109, 0, false)).toEqual(jasmine.objectContaining({ row: 5, col: 24 }));
    c.pose(1.111, 0, false);
    expect(c.name).toBe('idle');
  });

  it('Hollow Requiem plays all25 poses at20FPS without hit pauses, then returns to Idle', () => {
    const sheet = SHEETS['hero-vaelric.png'];
    const c = new UnitClip(sheet,0); c.request({anim:'skill2'},1,0,false);
    for (let frame=0;frame<25;frame++) expect(c.pose(frame*.05+.025,0,false)).toEqual(jasmine.objectContaining({row:6,col:frame}));
    c.pose(1.251,0,false);expect(c.name).toBe('idle');
  });

  it('root motion and opacity curves are sampled on the clip clock (Mo Ye Phantom Step)', () => {
    const s2 = SHEETS['hero-moye.png'].anims.skill2!;
    const tl = clipTimeline(s2, 'skill2', { anim: 'skill2' });
    expect(tl.opacityAt(0)).toBe(1);
    const mid = tl.duration * 0.4;
    expect(tl.opacityAt(mid)).toBeLessThan(0.5);
    expect(tl.opacityAt(tl.duration)).toBeCloseTo(1, 3);
  });

  it('the walk loop advances with the ground speed (pace) — slower legs at a slower walk, no restart', () => {
    const P = a.walk!.pace!;
    const fast = new UnitClip(kael, 0);
    const slow = new UnitClip(kael, 0);
    fast.pose(0, 0, true, P);
    slow.pose(0, 0, true, P / 2);
    const frames = a.walk!.frames;
    const cycle = (frames * (a.walk!.ms ?? 85)) / 1000;
    for (let t = 1 / 60; t < cycle * 0.5; t += 1 / 60) {
      fast.pose(t, 0, true, P);
      slow.pose(t, 0, true, P / 2);
    }
    const f = fast.pose(cycle * 0.5, 0, true, P).col;
    const s = slow.pose(cycle * 0.5, 0, true, P / 2).col;
    expect(f).toBeGreaterThan(s);
    expect(f).toBe(Math.floor(frames * 0.5));
  });

  it('monster cast stretches CAST_START → SKILL_ACTIVATE over the cast time', () => {
    const def = Object.values(SHEETS).find(d => d.anims.cast?.castStart != null && d.anims.cast?.activate != null) as SheetDef;
    const cast = def.anims.cast!;
    const tl = clipTimeline(cast, 'cast', { anim: 'cast', castTime: 2 });
    const ms = (cast.ms ?? 85) / 1000;
    expect(tl.duration).toBeCloseTo(2 + (cast.frames - cast.activate!) * ms, 6);
    expect(tl.frameAt(0)).toBe(cast.castStart!);
    expect(tl.frameAt(1.999)).toBe(cast.activate! - 1);
    expect(tl.frameAt(2.001)).toBe(cast.activate!);
  });

  it('a named cast clip plays on a hero sheet that has no generic cast row (Aren Golden Omnislash strikes)', () => {
    const aren = SHEETS['hero-aren.png'];
    expect(aren.anims.cast).toBeUndefined();
    const c = new UnitClip(aren, 0);
    c.request({ anim: 'cast', castClip: 'omni2', castTime: 0, force: true }, 1, 0, false);
    expect(c.pose(0.01, 0, false).row).toBe(aren.casts!['omni2']!.row);
    c.request({ anim: 'cast', castClip: 'omniFinal', castTime: 0, force: true }, 2, 1, false);
    expect(c.pose(1.01, 0, false).row).toBe(13);
    // an unknown clip still falls back to the skill row
    c.request({ anim: 'cast', castClip: 'nope', castTime: 0, force: true }, 3, 2, false);
    expect(c.pose(2.01, 0, false).row).toBe(aren.anims.skill!.row);
  });
});
