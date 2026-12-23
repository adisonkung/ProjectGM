import { SHIPPED_HERO_IDS, SHIPPED_STARTER_BENCH, SHIPPED_STARTER_TEAM } from '../../../testing/legacy-roster';
import { HERO_ART } from './hero-art';
import { CLASS_KITS, kitOf } from './hero-skills';
import { HERO_BY_ID } from './heroes';
import { animEvents, animTiming, clipClock, FX, fxFor, SHEETS } from './sprites';
import { fxDuration } from '../../battle/fx-sprite/fx-sprite.component';
import { dropRemovedHeroes, prepare } from '../services/save.service';
import { GameState } from '../models/game-state';
import { newGameState } from './starter';
import { VAELRIC_PRODUCTION } from './vaelric-production';
import { SYLVARA_PRODUCTION } from './sylvara-production';

/** 2026-10 roster remodel: the old roster left the game — Bai Long is the only hero and the template for the new ones */
describe('Roster remodel — Bai Long lead + new heroes', () => {
  it('ships the remodelled roster, keeps the starter team/bench and registers only supplied hero art', () => {
    expect(SHIPPED_HERO_IDS).toEqual(['bailong', 'yuezheng', 'moye', 'tangxun', 'linxue', 'garrick', 'kael', 'mirelle', 'sylvara', 'elira', 'vaelric', 'draeven', 'mordrienne', 'sylas', 'lucien', 'aren', 'lysa', 'fei', 'han', 'raven', 'nyra']);
    expect(SHIPPED_STARTER_TEAM).toEqual(['bailong', 'yuezheng', 'moye', 'tangxun', 'linxue']);
    expect(SHIPPED_STARTER_BENCH).toEqual(['garrick', 'kael', 'aren', 'lysa', 'fei', 'han', 'raven', 'nyra']);
    expect(Object.keys(SHEETS).filter(k => k.startsWith('hero-')).sort()).toEqual(['hero-aren.png', 'hero-bailong.png', 'hero-draeven.png', 'hero-elira.png', 'hero-fei.png', 'hero-garrick.png', 'hero-han.png', 'hero-kael.png', 'hero-linxue.png', 'hero-lucien.png', 'hero-lysa.png', 'hero-mirelle.png', 'hero-mordrienne.png', 'hero-moye.png', 'hero-nyra.png', 'hero-raven.png', 'hero-sylas.png', 'hero-sylvara.png', 'hero-tangxun.png', 'hero-vaelric.png', 'hero-yuezheng.png']);
    expect(Object.keys(HERO_ART).sort()).toEqual(['aren', 'bailong', 'draeven', 'elira', 'fei', 'garrick', 'han', 'kael', 'linxue', 'lucien', 'lysa', 'mirelle', 'mordrienne', 'moye', 'nyra', 'raven', 'sylas', 'sylvara', 'tangxun', 'vaelric', 'yuezheng']);
  });

  it('an old save drops heroes whose template is gone: gear back to the bag, team / slots / memory forget them', () => {
    const s = newGameState();
    const gone = { uid: 900, templateId: 'removed_hero', level: 7, potential: 'B' as const,
      gear: { WEAPON: { instanceId: 5, equippedHeroId: 900 } as never } };
    s.heroes.push(gone);
    s.team = [{ uid: 900, r: 0, c: 1 }];
    s.trainingSlots = [900];
    s.heroMemory = { removed_hero: 30, bailong: 10 };
    dropRemovedHeroes(s);
    expect(s.heroes.some(h => h.uid === 900)).toBeFalse();
    expect(s.equipment.map(i => [i.instanceId, i.equippedHeroId])).toEqual([[5, null]]);
    expect(s.team).toEqual([]);
    expect(s.trainingSlots).toEqual([]);
    expect(s.heroMemory).toEqual({ bailong: 10 });
  });

  it('loading a save whose whole team was removed fields the heroes left (and adds Bai Long if missing)', () => {
    const raw = JSON.parse(JSON.stringify(newGameState())) as GameState;
    raw.heroes = [{ uid: 1, templateId: 'removed_hero', level: 3, potential: 'B' }];
    raw.team = [{ uid: 1, r: 0, c: 1 }];
    raw.nextUid = 2;
    const s = prepare(raw)!;
    expect(s.heroes.map(h => h.templateId)).toContain('bailong');
    expect(s.heroes.some(h => h.templateId === 'removed_hero')).toBeFalse();
    expect(s.team.length).toBeGreaterThan(0);
    expect(s.team.every(t => s.heroes.some(h => h.uid === t.uid))).toBeTrue();
    expect(s.heroes.some(h => h.uid === s.island!.mainIslandHeroId)).toBeTrue();
  });
});

describe('Sylvara painted rework (2026-12-10) and provisional skill slots', () => {
  it('35 × 8 painted atlas: idle 28 · run 16 · hurt 14 · die 23 · attack 28 · S1 32 · S2 29 · Ult 35', () => {
    const sh = SHEETS['hero-sylvara.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH, sh.pixelated]).toEqual([35, 8, 260, 170, undefined]);
    expect((['idle', 'walk', 'hurt', 'die', 'attack', 'skill', 'skill2', 'ult'] as const).map(k => [sh.anims[k]!.row, sh.anims[k]!.frames]))
      .toEqual([[0, 28], [1, 16], [2, 14], [3, 23], [4, 28], [5, 32], [6, 29], [7, 35]]);
    expect(animEvents('hero-sylvara.png', 'ult').filter(e => e.event === 'PROJECTILE_SPAWN').length).toBe(1);
    expect(SYLVARA_PRODUCTION.timing).toBe('PROVISIONAL_REVIEW');
    expect(SYLVARA_PRODUCTION.clips.skill.state).toBe('PROVISIONAL_REVIEW');
    expect(SYLVARA_PRODUCTION.clips.skill.finalSync).toBe('AWAITING_REVIEW');
    expect(SYLVARA_PRODUCTION.clips.skill2.state).toBe('PROVISIONAL_REVIEW');
    for (const slot of ['ult'] as const) {
      expect(SYLVARA_PRODUCTION.clips[slot].state).toBe('PROVISIONAL_REVIEW');
    }
    expect(HERO_ART['sylvara']).toEqual({ portrait: 'portraits/sylvara.webp', s1: 'skills/sylvara-s1.webp',
      s2: 'skills/sylvara-s2.webp', ult: 'skills/sylvara-ult.webp', banner: 'banners/sylvara.webp' });
    expect(sh.projectile!.attack).toBe('sw9-atk-shaft');
    expect(sh.projectile!.skill).toBe('sw5-s1-thorn');
    expect(sh.fx!.skill).toEqual(['sw5-s1-nock', 'sw5-s1-tree-back', 'sw5-s1-tree-front']);
    expect(sh.fx!.skill2).toEqual(['sy2-s2-aura', 'sy2-s2-release', 'sy3-s2-whip']);
    expect(sh.fieldFx!.wave).toEqual(jasmine.objectContaining({ rain: 'sw6-ult-skyfall', loop: true, impactPerPulse: 2 }));
    expect(Object.keys(FX).filter(k => k.startsWith('sw-')).sort()).toEqual(['sw-basic-arrow', 'sw-s1-impact', 'sw-s1-projectile',
      'sw-s2-impact', 'sw-s2-projectile', 'sw-s2-root-loop', 'sw-s2-root-start',
      'sw-ult-ascent', 'sw-ult-charge', 'sw-ult-field-loop', 'sw-ult-field-start', 'sw-ult-impact', 'sw-ult-rain', 'sw-ult-residual']);
  });

  it('S1 has one release/contact marker and arrival-only impact; basic timing stays unchanged', () => {
    const events = animEvents('hero-sylvara.png', 'skill');
    expect(events.filter(e => e.event === 'PROJECTILE_SPAWN').length).toBe(1);
    expect(events.filter(e => e.event === 'DAMAGE').length).toBe(1);
    expect(animTiming('hero-sylvara.png', 'skill').hit).toBeCloseTo(0.5, 3);
    expect(animTiming('hero-sylvara.png', 'skill').total).toBeCloseTo(0.833, 3);
    for (const slot of ['attack'] as const) {
      expect(animTiming('hero-sylvara.png', slot).hit).toBeCloseTo(0.34, 3);
      expect(animTiming('hero-sylvara.png', slot).total).toBeCloseTo(0.595, 3);
    }
    // S1 reuses the basic-attack pose, so its own charge VFX (arrowhead, CHARGE_START → release) sets it apart
    expect(fxFor('hero-sylvara.png', 'skill', { on: 'cast' })).toEqual([]);
    expect(fxFor('hero-sylvara.png', 'skill', { on: 'event', event: 'CHARGE_START' })).toEqual(['sw5-s1-nock']);
    const charge = animEvents('hero-sylvara.png', 'skill').find(e => e.event === 'CHARGE_START')!.t;
    expect(charge * 1000 + 15 * FX['sw5-s1-nock'].frameMs).toBeCloseTo(500, -1);
    // the tree stands upright on the target's lane: trunk behind it, leaves in front (user 2026-12-22)
    expect(fxFor('hero-sylvara.png', 'skill', { on: 'impact' })).toEqual(['sw5-s1-tree-back', 'sw5-s1-tree-front']);
    expect([FX['sw5-s1-tree-back'].layer, FX['sw5-s1-tree-front'].onLane]).toEqual(['under', true]);
  });

  it('Ult releases one arrow before field activation, with no impact burst or damaging projectile', () => {
    const events = animEvents('hero-sylvara.png', 'ult');
    expect(events.find(e => e.event === 'PROJECTILE_SPAWN')!.t).toBeCloseTo(0.7, 8);
    expect(animTiming('hero-sylvara.png', 'ult').hit).toBeCloseTo(1.2, 3);
    expect(animTiming('hero-sylvara.png', 'ult').total).toBeCloseTo(1.4, 3);
    expect(fxFor('hero-sylvara.png', 'ult', { on: 'event', event: 'PROJECTILE_SPAWN' })).toEqual(['sw6-ult-loose']);
    expect(fxFor('hero-sylvara.png', 'ult', { on: 'impact' })).toEqual([]);
    expect(SHEETS['hero-sylvara.png'].projectile!.ult).toBeUndefined();
    expect(SYLVARA_PRODUCTION.clips.ult.finalSync).toBe('AWAITING_REVIEW');
  });

  it('S2 kneels and releases at 0.333 s with its own leaf aura / release burst, keeps arrival-only 2×2 impact and a status-owned stable Root loop', () => {
    const tm = animTiming('hero-sylvara.png', 'skill2');
    expect(tm.hit).toBeCloseTo(0.333, 3);
    expect(tm.total).toBeCloseTo(0.833, 3);
    expect(animEvents('hero-sylvara.png', 'skill2').filter(e => e.event === 'PROJECTILE_SPAWN').length).toBe(1);
    expect(fxFor('hero-sylvara.png', 'skill2', { on: 'cast' })).toEqual([]);
    expect(fxFor('hero-sylvara.png', 'skill2', { on: 'event', event: 'CHARGE_START' })).toEqual(['sy2-s2-aura']);
    expect(fxFor('hero-sylvara.png', 'skill2', { on: 'event', event: 'PROJECTILE_SPAWN' })).toEqual(['sy2-s2-release']);
    expect(fxFor('hero-sylvara.png', 'skill2', { on: 'impact' })).toEqual(['sy3-s2-whip']);
    expect(FX['sw-s2-impact'].groundArea).toBe('SQUARE_2');
    expect(SHEETS['hero-sylvara.png'].statusFx!['root']).toEqual({ start: 'sy3-s2-vine-in', loop: 'sy3-s2-vine-loop', end: 'sy3-s2-vine-out' });
    expect([FX['sw-s2-root-loop'].from, FX['sw-s2-root-loop'].frames]).toEqual([5, 5]);
  });
});

/** Yue Zheng — Iron Mountain Bastion (painted rework 2026-12-09, tools/sprites/yuezheng_v2.py): Tank kit, old VFX re-timed */
describe('Yue Zheng (3★ Tank, painted motions)', () => {
  it('keeps both crimson armor layers attached and synchronized for the original field lifetime', () => {
    expect(FX['yz-s1-aura'].fitCells).toBe(1.5);
    for (const side of ['back', 'front']) {
      const key = 'yz-ult-field-' + side;
      const field = FX[key];
      expect(field.file).toBe('fx-yuezheng-ult-armor-' + side + '.png');
      expect(field.layer === 'under').toBe(side === 'back');
      expect(field.attach).toBeTrue();
      expect(field.fitCells).toBe(1.5);
      expect(field.h).toBe(208);
      expect(field.pivot).toEqual([.5, 162 / 208]);
      expect([field.delayMs, field.frames, field.frameMs, field.repeat]).toEqual([320, 48, 30, 2]);
      expect(fxDuration(key)).toBe(3580);
    }
  });

  it('28 × 8 painted atlas 260 × 170: idle 18 · run 17 · hurt 14 · die 26 · attack 19 · S1 24 · S2 15 · Ult 28, old VFX re-timed', () => {
    const sh = SHEETS['hero-yuezheng.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH, sh.pixelated]).toEqual([28, 8, 260, 170, undefined]);
    const a = sh.anims;
    expect((['idle', 'walk', 'hurt', 'die', 'attack', 'skill', 'skill2', 'ult'] as const).map(k => [a[k]!.row, a[k]!.frames]))
      .toEqual([[0, 18], [1, 17], [2, 14], [3, 26], [4, 19], [5, 24], [6, 15], [7, 28]]);
    const ms = (anim: 'attack' | 'skill' | 'skill2' | 'ult', e: string) =>
      animEvents('hero-yuezheng.png', anim).filter(x => x.event === e).map(x => Math.round(x.t * 1000));
    expect(ms('attack', 'DAMAGE')).toEqual([204]);
    // S1 Iron Wall Taunt: shield thrust (VFX) 0.24 s → taunt + damage reduction 0.27 s → recovery 0.68 s · 0.92 s
    expect(ms('skill', 'VFX_SPAWN')).toEqual([238]);
    expect(ms('skill', 'DAMAGE')).toEqual([272]);
    expect(ms('skill', 'RECOVERY_START')).toEqual([677]);
    expect(clipClock(a.skill!).total).toBeCloseTo(0.915, 3);
    // the war drum stands behind him from the cast on; its banners stay for as long as he guards (user 2026-12-23)
    expect(fxFor('hero-yuezheng.png', 'skill', { on: 'cast' })).toEqual(['yz8-s1-call-back', 'yz8-s1-call-front']);
    expect(FX['yz8-s1-call-back'].layer).toBe('under');
    expect(sh.statusFx!['taunt_guard'].loop).toBe('yz8-s1-guard-front');
    expect(FX['yz8-s1-guard-front'].pair).toBe('yz8-s1-guard-back');
    // S2 Tiger Gate Ram: dash + wave 0.16 s → contact (damage / interrupt / stun / impact) 0.28 s · 0.64 s
    expect(ms('skill2', 'VFX_SPAWN')).toEqual([160]);
    expect(ms('skill2', 'DAMAGE')).toEqual([280]);
    expect(clipClock(a.skill2!).total).toBeCloseTo(0.64, 3);
    expect(fxFor('hero-yuezheng.png', 'skill2', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['yz3-s2-tiger']);
    expect(fxFor('hero-yuezheng.png', 'skill2', { on: 'impact' })).toEqual(['yz3-s2-burst']);
    // Ult Mountain Seal Bastion: the charge runs from 0.40 s through ground contact at 1.45 s.
    expect(ms('ult', 'CHARGE_START')).toEqual([400]);
    expect(ms('ult', 'STRIKE_START')).toEqual([1400]);
    expect(ms('ult', 'DAMAGE')).toEqual([1450]);
    expect(ms('ult', 'RECOVERY_START')).toEqual([1850]);
    expect(clipClock(a.ult!).total).toBeCloseTo(2.09, 3);
    expect(400 + fxDuration('yz7-ult-gather-front')).toBeCloseTo(1450, 3);
    expect(animEvents('hero-yuezheng.png', 'ult').some(x => x.event === 'VFX_SPAWN')).toBeFalse();
    expect(fxFor('hero-yuezheng.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['yz7-ult-gather-back', 'yz7-ult-gather-front']);
    expect(fxFor('hero-yuezheng.png', 'ult', { on: 'impact' })).toEqual(['yz7-ult-bastion-back', 'yz7-ult-bastion-front', 'yz-ult-field-back', 'yz-ult-field-front']);
    expect(fxDuration('yz-ult-field-back')).toBeGreaterThan(3000);
    expect(HERO_BY_ID['yuezheng']).toEqual(jasmine.objectContaining({ cls: 'tank', star: 3, sprite: 'hero-yuezheng.png' }));
  });

  it('fights with the Tank kit (ids / numbers / cooldowns unchanged) under its own skill names', () => {
    const k = kitOf('yuezheng', 'tank');
    for (const slot of ['skill', 'skill2', 'ult'] as const) {
      const { name: _n, label: _l, ...rest } = k[slot];
      const { name: _tn, label: _tl, ...base } = CLASS_KITS.tank[slot];
      expect(rest).toEqual(base);
    }
    expect([k.skill.label, k.skill2.label, k.ult.label]).toEqual(['Iron Wall Taunt', 'Tiger Gate Ram', 'Mountain Seal Bastion']);
    expect(HERO_ART['yuezheng']).toEqual({
      portrait: 'portraits/yuezheng.webp', s1: 'skills/yuezheng-s1.webp', s2: 'skills/yuezheng-s2.webp',
      ult: 'skills/yuezheng-ult.webp', banner: 'banners/yuezheng.webp',
    });
  });
});

/** Mo Ye — Shadow Orchid Blade (remodel #3): base sheet only, Assassin class ids / numbers arranged to her skills */
describe('Mo Ye (3★ Assassin, base sheet)', () => {
  it('rework atlas 33 × 8 of 260 × 200: idle 18 · walk 17 · hurt 12 · attack 17 (damage idx 6) · die 20 · S1 16 · S2 18 · Ult 33', () => {
    const sh = SHEETS['hero-moye.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH]).toEqual([33, 8, 260, 200]);
    const a = sh.anims;
    expect((['idle', 'walk', 'hurt', 'attack', 'die'] as const).map(k => [a[k]!.row, a[k]!.frames])).toEqual([[0, 18], [1, 17], [2, 12], [4, 17], [3, 20]]);
    expect(a.attack!.events!.DAMAGE).toBe(6);
    expect(animTiming('hero-moye.png', 'attack').hit).toBeCloseTo(0.24, 2);
    expect([a.skill!.row, a.skill!.frames, a.skill2!.row, a.skill2!.frames, a.ult!.row, a.ult!.frames]).toEqual([5, 16, 6, 18, 7, 33]);
    expect(HERO_BY_ID['moye']).toEqual(jasmine.objectContaining({ name: 'โม่เย่', cls: 'assassin', star: 3, sprite: 'hero-moye.png' }));
    expect(HERO_ART['moye']).toEqual(jasmine.objectContaining({ portrait: 'portraits/moye.webp', banner: 'banners/moye.webp' }));
  });

  it('Orchid Sever = 2 cuts on the current target · Phantom Step = blink behind + strike · Thousand Petal Execution = flurry + final hit', () => {
    const k = kitOf('moye', 'assassin');
    const c = CLASS_KITS.assassin;
    expect([k.skill.label, k.skill2.label, k.ult.label]).toEqual(['Orchid Sever', 'Phantom Step', 'Thousand Petal Execution']);
    // class ids + cooldowns → the skill rank tables / costs apply unchanged
    expect([k.skill.id, k.skill2.id, k.ult.id]).toEqual([c.skill.id, c.skill2.id, c.ult.id]);
    expect([k.skill.cooldown, k.skill2.cooldown]).toEqual([c.skill.cooldown, c.skill2.cooldown]);
    expect(k.skill.movement).toBeUndefined();
    expect(k.skill.repeat!.count).toBe(2);
    expect(k.skill.effects).toEqual(c.skill.effects);
    expect(k.skill2.movement).toEqual({ type: 'BLINK_BEHIND' });
    expect(k.skill2.effects.some(e => e.type === 'APPLY_STATUS')).toBeFalse();
    expect(k.ult.repeat!.count).toBe(4);
    expect(k.ult.repeat!.weights).toEqual([0.15, 0.15, 0.2, 0.5]);
    expect(k.ult.repeat!.weights!.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 6);
    expect(k.ult.effects).toEqual(c.ult.effects);
  });

  const ms = (anim: 'skill' | 'skill2' | 'ult', e: string) =>
    animEvents('hero-moye.png', anim).filter(x => x.event === e).map(x => Math.round(x.t * 1000));

  it('S1 Orchid Sever (rework): two thrusts, hits 200 / 450 ms, 0.76 s, an orchid that opens and is cut in two', () => {
    expect(clipClock(SHEETS['hero-moye.png'].anims.skill!).total).toBeCloseTo(0.762, 2);
    expect(ms('skill', 'DAMAGE')).toEqual([200, 450]);
    expect(ms('skill', 'STRIKE_START')).toEqual([150, 415]);
    expect(kitOf('moye', 'assassin').skill.repeat!.count).toBe(2);
    expect(fxFor('hero-moye.png', 'skill', { on: 'impact', hit: 0 })).toEqual(['my5-s1-orchid']);
    expect(fxFor('hero-moye.png', 'skill', { on: 'impact', hit: 1 })).toEqual([]);
    // one strip on the target: the flower opens on the first hit and is cut in two on its tenth frame, the second hit
    expect(10 * FX['my5-s1-orchid'].frameMs).toBeCloseTo(ms('skill', 'DAMAGE')[1] - ms('skill', 'DAMAGE')[0], 6);
    expect(FX['my5-s1-orchid'].at).toBe('target');
  });

  it('S2 Phantom Step (rework): vanish in the crouch · blink · reappear · lunge damage 601 ms, opacity runtime', () => {
    const clip = SHEETS['hero-moye.png'].anims.skill2!;
    const c = clipClock(clip);
    expect(c.total).toBeCloseTo(1.071, 2);
    expect(ms('skill2', 'VANISH_START')).toEqual([167]);
    expect(ms('skill2', 'REAPPEAR_START')).toEqual([484]);
    expect(ms('skill2', 'DAMAGE')).toEqual([601]);
    const tm = animTiming('hero-moye.png', 'skill2');
    expect(tm.move).toBeGreaterThan(ms('skill2', 'VANISH_START')[0] / 1000);
    expect(tm.move).toBeLessThan(ms('skill2', 'REAPPEAR_START')[0] / 1000);
    // hidden (≤ 12 %) while travelling, fully back before the lunge
    expect(Math.max(...clip.opacity!.filter(([s]) => s >= 4 && s <= 6.5).map(k => k[1]))).toBeLessThanOrEqual(0.12);
    expect(clip.opacity![clip.opacity!.length - 1]).toEqual([8, 1]);
    expect(fxFor('hero-moye.png', 'skill2', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['my7-s2-flight']);
    expect(fxFor('hero-moye.png', 'skill2', { on: 'event', event: 'REAPPEAR_START' })).toEqual(['my7-s2-wings']);
    expect(fxFor('hero-moye.png', 'skill2', { on: 'impact' })).toEqual(['my7-s2-wound']);
  });

  it('keeps blink smoke at the departure point and opens the wings through the finishing hit', () => {
    for (const key of ['my7-s2-flight', 'my-ult-trail']) expect(FX[key].attach).toBeFalse();
    expect(FX['my7-s2-wings'].attach).toBeTrue();
    expect(FX['my-ult-aura'].attach).toBeTrue();
    expect(FX['my-ult-aura'].layer).toBe('under');
    const hits = ms('ult', 'DAMAGE');
    const starts = ms('ult', 'STRIKE_START');
    for (const index of [0, 1, 2]) {
      const key = 'my6-ult-cut' + (index + 1);
      expect(fxFor('hero-moye.png', 'ult', { on: 'event', event: 'STRIKE_START', index })).toEqual([key]);
      expect(starts[index] + fxDuration(key)).toBeGreaterThan(hits[index]);
    }
    expect(ms('ult', 'CHARGE_START')[0] + fxDuration('my-ult-aura')).toBeGreaterThan(hits[3]);
  });

  it('Ult Thousand Petal Execution (rework): blink · spinning slashes 555 / 780 / 1050 ms · thrust FINAL 1545 ms heaviest, ≈ 2.0 s', () => {
    const clip = SHEETS['hero-moye.png'].anims.ult!;
    expect(clipClock(clip).total).toBeCloseTo(1.995, 2);
    expect(ms('ult', 'VANISH_START')).toEqual([120]);
    expect(ms('ult', 'REAPPEAR_START')).toEqual([350]);
    expect(ms('ult', 'DAMAGE')).toEqual([555, 780, 1050, 1545]);
    expect(ms('ult', 'CHARGE_START')).toEqual([1245]);
    const tm = animTiming('hero-moye.png', 'ult');
    expect(tm.move).toBeLessThan(0.35);
    expect(tm.hits.length).toBe(kitOf('moye', 'assassin').ult.repeat!.count);
    expect(clip.root).toBeUndefined();                // no leap in the new motion
    const imp = clip.impact as { hitStopMs: number; shakePx: number }[];
    expect(imp[3].hitStopMs).toBeGreaterThan(Math.max(...imp.slice(0, 3).map(i => i.hitStopMs)));
    expect(fxFor('hero-moye.png', 'ult', { on: 'impact', hit: 3 }).sort()).toEqual(['my6-ult-pierce']);
    expect(fxFor('hero-moye.png', 'ult', { on: 'event', event: 'STRIKE_START', index: 3 })).toEqual([]);
    expect(fxFor('hero-moye.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['my-ult-aura', 'my6-ult-lance']);
    expect(ms('ult', 'CHARGE_START')[0] + fxDuration('my6-ult-lance')).toBeGreaterThan(1545);   // the lance flies until the thrust lands
    expect(FX['my-ult-aura'].dy).toBeGreaterThan(-30);   // the petal charge sits around her body, on the ground
  });
});

/** Tang Xun — Whispering Blade (painted rework 2026-12-09, tools/sprites/tangxun_v2.py): Archer class ids, old VFX re-timed */
describe('Tang Xun (3★ ranged hidden-weapon specialist, painted motions)', () => {
  const ms = (anim: 'skill' | 'skill2' | 'ult', e: string) =>
    animEvents('hero-tangxun.png', anim).filter(x => x.event === e).map(x => x.t * 1000);
  const near = (got: number[], want: number[]) => {
    expect(got.length).toBe(want.length);
    got.forEach((g, i) => expect(Math.abs(g - want[i])).toBeLessThanOrEqual(2));
  };

  it('63 × 8 painted atlas 260 × 170: idle 16 · run 16 · hurt 14 · die 24 · throw 17 (knife 0.22 s) · S1 14 · S2 31 · Ult 63 · knife projectile', () => {
    const sh = SHEETS['hero-tangxun.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH, sh.pixelated]).toEqual([63, 8, 260, 170, undefined]);
    const a = sh.anims;
    expect((['idle', 'walk', 'hurt', 'die', 'attack', 'skill', 'skill2', 'ult'] as const).map(k => [a[k]!.row, a[k]!.frames]))
      .toEqual([[0, 16], [1, 16], [2, 14], [3, 24], [4, 17], [5, 14], [6, 31], [7, 63]]);
    expect(animEvents('hero-tangxun.png', 'attack').find(x => x.event === 'DAMAGE')!.t).toBeCloseTo(0.222, 3);
    expect(clipClock(a.attack!).total).toBeLessThan(0.65);
    expect(sh.projectile!.attack).toBe('tangxun-knife');
    expect(FX['tangxun-knife'].angle0).toBe(0);
    expect(HERO_BY_ID['tangxun']).toEqual(jasmine.objectContaining({ name: 'ถังซวิ่น', cls: 'archer', star: 3, sprite: 'hero-tangxun.png' }));
    expect(HERO_ART['tangxun']).toEqual(jasmine.objectContaining({ portrait: 'portraits/tangxun.webp', banner: 'banners/tangxun.webp' }));
  });

  it('Piercing Fang = 1×3 line, first target hardest · Severing Chain = anti-cast · Blade Array = focused, not full-screen', () => {
    const k = kitOf('tangxun', 'archer');
    const c = CLASS_KITS.archer;
    expect([k.skill.label, k.skill2.label, k.ult.label]).toEqual(['Piercing Fang', 'Severing Chain', 'Heaven-Snaring Blade Array']);
    expect([k.skill.id, k.skill2.id, k.ult.id]).toEqual([c.skill.id, c.skill2.id, c.ult.id]);
    expect([k.skill.cooldown, k.skill2.cooldown]).toEqual([c.skill.cooldown, c.skill2.cooldown]);
    const s1 = k.skill.effects[0] as { area: string; primary: number; secondary: number };
    expect(s1.area).toBe('LINE_3');
    expect(s1.primary).toBeGreaterThan(s1.secondary);
    expect(k.skill2.effects.some(e => e.type === 'INTERRUPT')).toBeTrue();
    expect(k.skill2.target).toBe('CASTING_INTERRUPTIBLE');
    expect(k.ult.effects.every(e => e.type !== 'DAMAGE' || e.area !== 'ALL_ENEMIES')).toBeTrue();
    expect([k.ult.target, ...(k.ult.fallback ?? [])].slice(0, 2)).toEqual(['FOCUS', 'MARKED']);
  });

  it('S1 Piercing Fang: fast draw, last frame held 0.28 s, then the one blade leaves (0.70 s) and pierces the line', () => {
    const clip = SHEETS['hero-tangxun.png'].anims.skill!;
    expect(clipClock(clip).total).toBeCloseTo(0.966, 3);
    near(ms('skill', 'STRIKE_START'), [416]);
    near(ms('skill', 'DAMAGE'), [696]);
    near(ms('skill', 'RECOVERY_START'), [756]);
    // the held pose is the frame the knife leaves from
    expect(clip.seq![13]).toBe(clip.seq![14]);
    expect(clip.steps![13]).toBe(280);
    expect(SHEETS['hero-tangxun.png'].projectile!.skill).toBe('tx3-s1-drill');
    expect(FX['tx3-s1-drill'].overshoot).toBeGreaterThanOrEqual(2);
    // user 2026-12-09: the knives leave his hand (not his belly), and S1 charges jade energy in the hand, then flashes
    for (const p of ['tangxun-knife', 'tx3-s1-drill', 'tx3-s2-nail', 'tx3-s2-cutter']) expect(FX[p].muzzle![1]).toBeLessThan(-40);
    expect(fxFor('hero-tangxun.png', 'skill', { on: 'event', event: 'ANTICIPATION_PEAK' })).toEqual(['tx3-s1-coil']);
    expect(fxFor('hero-tangxun.png', 'skill', { on: 'event', event: 'PROJECTILE_SPAWN' })).toEqual(['tx3-s1-blast']);
    const dmg = kitOf('tangxun', 'archer').skill.effects[0] as { pierceDelays?: number[] };
    expect(dmg.pierceDelays!.map(d => Math.round(d * 60))).toEqual([4, 6]);
    expect([0, 1, 2].map(i => fxFor('hero-tangxun.png', 'skill', { on: 'impact', hit: i }))).toEqual([['tx3-s1-wake', 'tx3-s1-bite'], ['tx3-s1-bite2'], ['tx3-s1-bite3']]);
    const imp = clip.impact as { hitStopMs?: number }[];
    expect(imp[0].hitStopMs).toBeCloseTo(33, 0);
    expect(imp.slice(1).every(i => !i.hitStopMs)).toBeTrue();
  });

  it('S2 Severing Chain: three fast throws (0.23 / 0.46 / 0.73 s), 25 / 30 / 45 %, interrupt + Open Wound on throw 3', () => {
    const clip = SHEETS['hero-tangxun.png'].anims.skill2!;
    expect(clipClock(clip).total).toBeCloseTo(1.023, 3);
    near(ms('skill2', 'STRIKE_START'), [165, 396, 660]);
    near(ms('skill2', 'DAMAGE'), [231, 462, 726]);
    near(ms('skill2', 'RECOVERY_START'), [792]);
    expect(SHEETS['hero-tangxun.png'].projectile!.skill2).toEqual(['tx3-s2-nail', 'tx3-s2-nail', 'tx3-s2-cutter']);
    for (const i of [0, 1, 2]) expect(fxFor('hero-tangxun.png', 'skill2', { on: 'event', event: 'PROJECTILE_SPAWN', index: i })).toEqual([`tx-s2-release${i}`]);
    const s2 = kitOf('tangxun', 'archer').skill2;
    expect(s2.repeat).toEqual(jasmine.objectContaining({ count: 3, weights: [0.25, 0.3, 0.45] }));
    expect(s2.delivery).toBe('PROJECTILE');
    const gated = s2.effects.filter(e => e.onHits);
    expect(gated.map(e => e.type).sort()).toEqual(['APPLY_STATUS', 'INTERRUPT']);
    expect(gated.every(e => e.onHits!.join() === '2')).toBeTrue();
    expect([0, 1, 2].map(i => fxFor('hero-tangxun.png', 'skill2', { on: 'impact', hit: i }))).toEqual([
      ['tx3-s2-chain-a', 'tx3-s2-bind-a-back', 'tx3-s2-bind-a-front'], ['tx3-s2-chain-b', 'tx3-s2-bind-b-back', 'tx3-s2-bind-b-front'],
      ['tx3-s2-snap-a', 'tx3-s2-snap-b', 'tx3-s2-sever']]);
    expect((clip.impact as { hitStopMs?: number; shakePx?: number }[]).map(i => [i.hitStopMs, i.shakePx])).toEqual([[17, 1], [17, 1], [50, 4]]);
  });

  it('Ult Heaven-Snaring Blade Array on the approved v7 timeline: original VFX times kept, storm 200 ms after the throw', () => {
    const clip = SHEETS['hero-tangxun.png'].anims.ult!;
    expect(clipClock(clip).total).toBeCloseTo(3.335, 3);
    near(ms('ult', 'CHARGE_START'), [345]);
    near(ms('ult', 'CHARGE_PEAK'), [1150]);
    near(ms('ult', 'VFX_SPAWN'), [1227]);
    near(ms('ult', 'DAMAGE'), [2529, 2606, 2682, 2759, 2951]);
    near(ms('ult', 'FINAL_ANTICIPATION'), [2836]);
    near(ms('ult', 'RECOVERY_START'), [3258]);
    const ult = kitOf('tangxun', 'archer').ult;
    expect(ult.repeat).toEqual(jasmine.objectContaining({ count: 5, weights: [0.1, 0.1, 0.1, 0.15, 0.55] }));
    expect(fxFor('hero-tangxun.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['tx8-ult-halo-back', 'tx8-ult-halo-front']);
    expect(fxFor('hero-tangxun.png', 'ult', { on: 'event', event: 'VFX_SPAWN' }))
      .toEqual(['tx8-ult-tempest-back', 'tx8-ult-tempest-front']);
    for (const i of [0, 1, 2, 3]) expect(fxFor('hero-tangxun.png', 'ult', { on: 'impact', hit: i })).toEqual([`tx8-ult-cut${i + 1}`]);
    expect(fxFor('hero-tangxun.png', 'ult', { on: 'impact', hit: 4 })).toEqual(['tx8-ult-snare-back', 'tx8-ult-snare-front']);
    const imp = clip.impact as { hitStopMs?: number; shakePx?: number; zoomPct?: number }[];
    expect(imp[4].hitStopMs!).toBeGreaterThanOrEqual(100);
  });
});

/** Lin Xue — Lotus Spirit Physician: painted rework (user 2026-12-10, tools/sprites/linxue_v2.py), old VFX timeline */
describe('Lin Xue (3★ Healer / Support, painted rework)', () => {
  it('27 × 8 painted atlas 260 × 170: idle 18 · walk 27 · hurt 14 · die 27 · cast (lotus released 0.25 s) · upright lotus from the staff', () => {
    const sh = SHEETS['hero-linxue.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH]).toEqual([27, 8, 260, 170]);
    expect(sh.pixelated).toBeFalsy();
    const a = sh.anims;
    expect((['idle', 'walk', 'hurt', 'die', 'attack', 'skill', 'skill2', 'ult'] as const).map(k => a[k]!.row)).toEqual([0, 1, 2, 3, 4, 5, 6, 7]);
    expect((['idle', 'walk', 'hurt', 'die'] as const).map(k => a[k]!.frames)).toEqual([18, 27, 14, 27]);
    const dmg = animEvents('hero-linxue.png', 'attack').find(x => x.event === 'DAMAGE')!.t;
    expect(dmg).toBeCloseTo(0.25, 1);
    expect(FX['linxue-lotus'].muzzle).toBeDefined();
    expect(sh.projectile!.attack).toBe('linxue-lotus');
    expect(FX['linxue-lotus'].noRotate).toBeTrue();
    expect(HERO_BY_ID['linxue']).toEqual(jasmine.objectContaining({ name: 'หลินเสวี่ย', cls: 'healer', star: 3, sprite: 'hero-linxue.png' }));
    expect(HERO_ART['linxue']).toEqual(jasmine.objectContaining({
      portrait: 'portraits/linxue.webp', s1: 'skills/linxue-s1.webp', s2: 'skills/linxue-s2.webp', ult: 'skills/linxue-ult.webp',
      banner: 'banners/linxue.webp',
    }));
  });

  it('Lotus Prayer = targeted heal + splash · Spirit Mend = heal + cleanse 1 + Qi Guard · Returning Spring Rite = team heal + cleanse + revive', () => {
    const k = kitOf('linxue', 'healer');
    const c = CLASS_KITS.healer;
    expect([k.skill.label, k.skill2.label, k.ult.label]).toEqual(['Lotus Prayer', 'Spirit Mend', 'Returning Spring Rite']);
    expect([k.skill.id, k.skill2.id, k.ult.id]).toEqual([c.skill.id, c.skill2.id, c.ult.id]);
    expect([k.skill.cooldown, k.skill2.cooldown]).toEqual([c.skill.cooldown, c.skill2.cooldown]);
    expect(k.skill.target).toBe('LOWEST_HP_ALLY');
    expect(k.skill2.effects.map(e => e.type)).toEqual(['CLEANSE', 'HEAL', 'SHIELD']);
    expect(k.skill2.effects).toContain(jasmine.objectContaining({ type: 'CLEANSE', to: 'PRIMARY', count: 1 }));
    expect(k.ult.effects.map(e => e.type)).toEqual(['HEAL', 'CLEANSE', 'REVIVE']);
    expect(k.ult.effects.map(e => e.onHits)).toEqual([[0], [1], [2]]);
    expect(k.healBolt).toEqual(c.healBolt);
  });

  it('S1 Lotus Prayer on its production Timeline Sync Sheet: 45 frames, burst T024, primary heal T025, splash heal T031, recovery T036', () => {
    const clip = SHEETS['hero-linxue.png'].anims.skill!;
    expect(clipClock(clip).total * 60).toBeCloseTo(45, 0);
    const ev = (e: string) => animEvents('hero-linxue.png', 'skill').filter(x => x.event === e).map(x => Math.round(x.t * 60));
    expect(ev('ANTICIPATION_PEAK')).toEqual([14]);
    expect(ev('STRIKE_START')).toEqual([18]);
    expect(ev('SKILL_ACTIVATE')).toEqual([22]);
    expect(ev('VFX_SPAWN')).toEqual([24]);
    expect(ev('DAMAGE')).toEqual([25, 31]);
    expect(ev('RECOVERY_START')).toEqual([36]);
    expect(clip.root).toBeUndefined();
    expect(clip.impact).toBeUndefined();
    expect(fxFor('hero-linxue.png', 'skill', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['lx8-s1-school-back', 'lx8-s1-school-front']);
    expect(fxFor('hero-linxue.png', 'skill', { on: 'impact', hit: 0 })).toEqual([]);
    expect(fxFor('hero-linxue.png', 'skill', { on: 'impact', hit: 1 })).toEqual(['lx8-s1-ripple-back', 'lx8-s1-ripple-front']);
    for (const side of ['back', 'front']) {
      expect(FX['lx8-s1-ripple-' + side].exceptPrimary).toBeTrue();
      // the pond of a nearby ally is smaller than the one of the healed ally
      expect(FX['lx8-s1-ripple-' + side].w).toBeLessThan(FX['lx8-s1-school-' + side].w * .7);
    }
    const k = kitOf('linxue', 'healer').skill;
    expect(k.repeat!.count).toBe(2);
    expect(k.effects.map(e => e.onHits)).toEqual([[0], [1]]);
  });

  it('S2 Spirit Mend on its production Timeline Sync Sheet: 63 frames, Main VFX on the ally T020, cleanse T030 > heal T038 > Qi Guard T048, no impact VFX', () => {
    const clip = SHEETS['hero-linxue.png'].anims.skill2!;
    expect(clipClock(clip).total * 60).toBeCloseTo(63, 0);
    const ev = (e: string) => animEvents('hero-linxue.png', 'skill2').filter(x => x.event === e).map(x => Math.round(x.t * 60));
    expect(ev('STRIKE_START')).toEqual([10]);
    expect(ev('ANTICIPATION_PEAK')).toEqual([17]);
    expect(ev('VFX_SPAWN')).toEqual([20]);
    expect(ev('DAMAGE')).toEqual([30, 38, 48]);
    expect(ev('RECOVERY_START')).toEqual([54]);
    expect(clip.root).toBeUndefined();
    expect(clip.impact).toBeUndefined();
    // cranes circle from the cast and gather exactly on the heal beat; the pillar belongs to the real heal (user 2026-12-22)
    expect(fxFor('hero-linxue.png', 'skill2', { on: 'event', event: 'CAST_START' })).toEqual(['lx-s2-cranes-back', 'lx-s2-cranes-front']);
    const cranes = FX['lx-s2-cranes-front'];
    expect(Math.abs(cranes.delayMs! + cranes.frames * cranes.frameMs - 634)).toBeLessThan(17);
    expect(fxFor('hero-linxue.png', 'skill2', { on: 'event', event: 'VFX_SPAWN' })).toEqual([]);
    expect(FX['lx-s2-main'].at).toBe('target');
    // nothing on the cleanse beat · the pillar on the heal · the persistent guard shell when the Qi Guard lands
    expect(fxFor('hero-linxue.png', 'skill2', { on: 'impact', hit: 0 })).toEqual([]);
    expect(fxFor('hero-linxue.png', 'skill2', { on: 'impact', hit: 1 })).toEqual(['lx-s2-heal-back', 'lx-s2-heal-front']);
    expect(fxFor('hero-linxue.png', 'skill2', { on: 'impact', hit: 2 })).toEqual(['lx-s2-guard']);
    // the Main VFX runs T020–T067; the guard shell starts T058 and covers the 4 s Qi Guard
    expect(FX['lx-s2-main'].frames).toBe(48);
    const g = FX['lx-s2-guard'];
    const wash = FX['lx-s2-main'];
    expect([g.pivot, g.dy, g.fitCells]).toEqual([wash.pivot, wash.dy, wash.fitCells]);
    expect(wash.attach).toBeTrue();
    expect(Math.abs(fxDuration('lx-s2-guard') - 4000)).toBeLessThan(5);
    expect(48 + Math.round(g.delayMs! / (1000 / 60))).toBe(58);
    expect(20 + wash.frames).toBeGreaterThan(48 + g.delayMs! / (1000 / 60));
    const k = kitOf('linxue', 'healer').skill2;
    expect(k.repeat!.count).toBe(3);
    expect(k.effects.map(e => [e.type, e.onHits])).toEqual([['CLEANSE', [0]], ['HEAL', [1]], ['SHIELD', [2]]]);
  });

  it('Ult Returning Spring Rite on its production Timeline Sync Sheet: 144 frames, charge T018, field on the team T070, heal T092 > cleanse T104 > revival T114 / T118', () => {
    const clip = SHEETS['hero-linxue.png'].anims.ult!;
    expect(clipClock(clip).total * 60).toBeCloseTo(144, 0);
    const ev = (e: string) => animEvents('hero-linxue.png', 'ult').filter(x => x.event === e).map(x => Math.round(x.t * 60));
    expect(ev('CHARGE_START')).toEqual([18]);
    expect(ev('CHARGE_PEAK')).toEqual([52]);
    expect(ev('FINAL_ANTICIPATION')).toEqual([60]);
    expect(ev('SKILL_ACTIVATE')).toEqual([64]);
    expect(ev('VFX_SPAWN')).toEqual([70]);
    expect(ev('DAMAGE')).toEqual([92, 104, 114]);
    expect(ev('RECOVERY_START')).toEqual([134]);
    expect(clip.root).toBeUndefined();
    expect(clip.impact).toBeUndefined();
    // the motion is shorter than the old Ult: the staff-planted frame is held still (one step > 1 s), never looped
    expect(Math.max(...clip.steps!)).toBeGreaterThan(1000);
    const held = clip.seq![clip.steps!.indexOf(Math.max(...clip.steps!))];
    expect(clip.seq!.filter(f => f === held).length).toBe(1);
    const both = (n: string) => [`lx9-ult-${n}-back`, `lx9-ult-${n}-front`];
    expect(fxFor('hero-linxue.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(both('gather'));
    expect(fxFor('hero-linxue.png', 'ult', { on: 'event', event: 'VFX_SPAWN' })).toEqual(both('spring'));
    for (const n of both('gather')) expect(FX[n].at).toBe('self');
    for (const n of both('spring')) expect(FX[n].at).toBe('allies');
    // no impact VFX / per-ally heal pulse on the heal / cleanse beats — only the localized revival cue
    expect(fxFor('hero-linxue.png', 'ult', { on: 'impact', hit: 0 })).toEqual([]);
    expect(fxFor('hero-linxue.png', 'ult', { on: 'impact', hit: 1 })).toEqual([]);
    expect(fxFor('hero-linxue.png', 'ult', { on: 'impact', hit: 2 })).toEqual(both('wake'));
    for (const n of both('wake')) expect(FX[n].exceptPrimary).toBeTrue();
    // the water round her still runs while the great flower opens, and the flower stands through the revival
    const overlap = ev('CHARGE_START')[0] + fxDuration('lx9-ult-gather-front') * .06 - ev('VFX_SPAWN')[0];
    expect(overlap).toBeGreaterThan(14);
    expect(70 + fxDuration('lx9-ult-spring-front') * .06).toBeGreaterThan(144);
    const rev = kitOf('linxue', 'healer').ult.effects[2] as { delay?: number };
    expect(Math.round(rev.delay! * 60)).toBe(4);
  });
});

describe('Elira painted rework', () => {
  it('bakes the painted rows and keeps the old skill event times so the el-* VFX stay in sync', () => {
    const sh = SHEETS['hero-elira.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH, !!sh.pixelated]).toEqual([21, 8, 260, 170, false]);
    expect((['idle', 'walk', 'hurt', 'die', 'attack'] as const).map(k => sh.anims[k]!.row)).toEqual([0, 1, 2, 3, 4]);
    expect(animTiming('hero-elira.png', 'attack').hit).toBeCloseTo(0.34, 2);
    expect(animTiming('hero-elira.png', 'attack').total).toBeCloseTo(0.595, 2);
    expect(sh.anims.ult!.row).toBe(7);
    expect(animTiming('hero-elira.png', 'ult').hit).toBeCloseTo(0.5, 6);
    expect(animTiming('hero-elira.png', 'ult').total).toBeCloseTo(10 / 12, 2);
    expect(sh.fieldFx!.loopAfterStart).toBeTrue();
    expect(fxFor('hero-elira.png', 'ult', { on: 'event', event: 'CHARGE_START' })).toEqual(['el9-ult-gather']);
    expect(sh.fx!.skill).toEqual(['el6-s1-wick', 'el6-s1-lantern-back', 'el6-s1-lantern-front']);
    expect(sh.anims.skill2!.row).toBe(6);
    expect(animTiming('hero-elira.png', 'skill2').hit).toBeCloseTo(0.5, 6);
    expect(fxFor('hero-elira.png', 'skill2', { on: 'impact' })).toEqual(['el6-s2-wings-back', 'el6-s2-wings-front']);
    expect(sh.anims.skill!.row).toBe(5);
    expect(animTiming('hero-elira.png', 'skill').hit).toBeCloseTo(0.5, 6);
    expect(animTiming('hero-elira.png', 'skill').total).toBeCloseTo(10 / 12, 2);
    expect(fxFor('hero-elira.png', 'skill', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['el6-s1-wick']);
    expect(fxFor('hero-elira.png', 'skill', { on: 'impact' })).toEqual(['el6-s1-lantern-back', 'el6-s1-lantern-front']);
    expect(HERO_ART['elira']).toEqual({ portrait: 'portraits/elira.webp', s1: 'skills/elira-s1.webp',
      s2: 'skills/elira-s2.webp', ult: 'skills/elira-ult.webp', banner: 'banners/elira.webp' });
    expect(sh.projectile!.attack).toBe('el-basic-light');
  });
});


describe('Vaelric supplied base art and pending skill production', () => {
  it('keeps the 28-frame idle (user 2026-12-10), all 25 other base poses and explicit user-approved baked basic FX, without registering missing assets', () => {
    const sh = SHEETS['hero-vaelric.png'];
    expect([sh.cols, sh.rows, sh.cellW, sh.cellH]).toEqual([28, 8, 260, 170]);
    expect((['idle', 'walk', 'hurt', 'attack', 'die'] as const).map(k => sh.anims[k]!.frames)).toEqual([28,25,25,25,25]);
    expect(HERO_ART['vaelric']).toEqual({ portrait: 'portraits/vaelric.webp', s1: 'skills/vaelric-s1.webp',
      s2: 'skills/vaelric-s2.webp', ult: 'skills/vaelric-ult.webp', banner: 'banners/vaelric.webp' });
    expect(Object.keys(FX).filter(k => k.startsWith('vn-s')).sort()).toEqual(['vn-s1-impact', 'vn-s1-loop', 'vn-s1-main', 'vn-s2-impact-1', 'vn-s2-impact-2', 'vn-s2-impact-3']);
    expect(VAELRIC_PRODUCTION.base.bakedBasicFx).toBe('PRESERVE_USER_APPROVED_2026_10_20');
    expect(sh.anims.skill2!.row).toBe(6);
    expect(animTiming('hero-vaelric.png', 'skill2').hits).toEqual([.4, .65, .9]);
    expect(sh.anims.skill!.row).toBe(5);
    expect(VAELRIC_PRODUCTION.clips.skill.state).toBe('PROVISIONAL_REVIEW');
    expect(animTiming('hero-vaelric.png', 'skill').hits).toEqual([0.6]);
    for (const k of ['ult'] as const) {
      expect(sh.anims[k]!.row).toBe(7);
      expect(VAELRIC_PRODUCTION.clips[k].state).toBe('SUPPLIED_TIMELINE_REVIEW');
      expect(animEvents('hero-vaelric.png', k).filter(e => e.event === 'DAMAGE').length).toBe(1);
    }
  });
});
