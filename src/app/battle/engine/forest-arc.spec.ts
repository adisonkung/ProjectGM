import '../../../testing/legacy-roster';
import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { LEGACY_TOWER_MONSTERS } from '../../core/data/legacy-tower-monsters';
import { BUFFS, MONSTER_SKILLS, MONSTERS } from '../../core/data/monsters';
import { FOREST_ARC_MONSTERS, FOREST_ARC_SKILLS } from '../../core/data/monsters-forest-arc';
import { FX, FX_SCALE, PX_TO_CELL, SHEETS } from '../../core/data/sprites';
import { attackWindupOf } from '../../core/data/monsters';
import { STAGES } from '../../core/data/stages';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { mockVisualOf } from '../../core/data/visuals';
import { EnemyPlacement, StageDef, wavesOf } from '../../core/models/stage';
import { UnitSpec } from '../../core/models/unit';
import { heroStats } from '../../core/rules/stats';
import { fxDuration } from '../fx-sprite/fx-sprite.component';
import { unitGeometry } from '../render/unit-geometry';
import { BattleEngine, BattleEvent, BattleUnit } from './battle-engine';
import { hasStatus } from './buffs';
import { MELEE_STEP_IN } from './melee-contact';

const INFECTED = ['sicklehorn', 'blister_beetle', 'hollow_maw', 'mist_wraith', 'corrupted_wolf', 'corrupted_treant', 'dark_shaman', 'mist_witch', 'forest_oblivion'];
const ROSTER = ['forest_slime', 'forest_goblin', 'goblin_archer', 'forest_wolf', 'alpha_wolf', 'mushroom_creature', 'thorn_slime',
  'mist_bat', 'young_treant', 'goblin_king', 'briar_guard', 'spore_seer', 'elder_treant'];

const DT = 0.05;
const H = (id: string, depth: number, lane: number, o: Partial<UnitSpec['stats']> = {}): UnitSpec => {
  const t = HERO_BY_ID[id];
  return {
    name: t.name, cls: t.cls, heroId: id, heroUid: 2000 + depth * 10 + lane, sprite: t.sprite,
    stats: { ...heroStats(t, { uid: 0, templateId: id, level: 1, potential: 'B' }), ...o }, pos: { r: depth, c: lane },
  };
};
const mon = (enemy: string, r: number, c: number): EnemyPlacement => ({ enemy, r, c });
const TOUGH = { hp: 99999 };

function battle(allies: UnitSpec[], enemies: EnemyPlacement[]) {
  const stage: StageDef = { floor: 1, mode: 'eliminate', timeLimit: 999, enemies };
  const e = new BattleEngine({ allies, stage, enemyTemplates: ENEMIES, seed: 11 });
  const log: BattleEvent[] = [];
  const step = () => { e.step(DT); log.push(...e.drainEvents()); };
  step();
  const x = e as any;
  return {
    e, log, step,
    run: (sec: number) => { for (let i = 0; i < Math.round(sec / DT) && !e.result; i++) step(); },
    hero: (id: string) => e.units.find(u => u.heroId === id)!,
    monsters: (id: string) => e.units.filter(u => u.monster?.definitionId === id),
    cast: (u: BattleUnit, skill: string, target: BattleUnit | null = null) => {
      u.monster!.state = 'CASTING'; u.monster!.currentSkillId = skill; x.beginCast(u, MONSTER_SKILLS[skill], target);
    },
    lockHeroes: () => { for (const u of e.units) if (u.side === 'ally') u.castLock = 1e9; },
  };
}

describe('Forest Arc — roster and stages', () => {
  const rosterOf = (stages: StageDef[]) => new Set(stages.flatMap(st => wavesOf(st).flatMap(w => w.spawns.map(s => s.monsterId))));
  const spawned = rosterOf(STAGES);

  it('keeps the second forest roster registered but unreachable through the first ten floors or their summons', () => {
    const reachable = rosterOf(STAGES.slice(0, 10));
    for (const id of reachable) {
      const m = MONSTERS[id];
      for (const skill of m.skills) for (const effect of MONSTER_SKILLS[skill].effects) {
        if (effect.type === 'SUMMON') for (const add of effect.monsters) reachable.add(add.id);
      }
      for (const phase of m.phases ?? []) for (const add of phase.summon ?? []) reachable.add(add.id);
    }
    expect([...reachable].sort()).toEqual([...ROSTER].sort());
    expect([...rosterOf(STAGES.slice(10))].sort()).toEqual([...INFECTED].sort());
    for (const id of INFECTED) expect(MONSTERS[id]).withContext(id).toBeDefined();
    expect(STAGES.map(s => s.floor)).toEqual(Array.from({ length: 20 }, (_, i) => i + 1));
    for (const stage of STAGES) {
      const waves = wavesOf(stage);
      expect(waves.length).toBe(3);
      for (const wave of waves) {
        const cells = new Set(wave.spawns.map(s => JSON.stringify(s.formationSlot)));
        expect(cells.size).withContext(stage.name ?? '').toBe(wave.spawns.length);
      }
    }
  });

  it('legacy-only monsters are gone from the tower (the registry only sees them through the test fixture)', () => {
    for (const id of ['goblin_fighter', 'magic_mushroom', 'forest_spirit', 'shadow_panther', 'goblin_guard', 'goblin_shaman', 'fallen_forest_guardian', 'dark_shaman_ritual']) {
      expect(FOREST_ARC_MONSTERS[id]).withContext(id).toBeUndefined();
      expect(spawned.has(id)).withContext(id).toBeFalse();
    }
  });

  it('introduces the Alpha Wolf at 3 and ends floors 7 and 10 with the king and the Elder Treant', () => {
    const first = STAGES.find(st => wavesOf(st).some(w => w.spawns.some(s => s.monsterId === 'alpha_wolf')))!;
    expect(first.floor).toBe(3);
    const last = (floor: number) => wavesOf(STAGES[floor - 1]).at(-1)!.spawns.map(s => s.monsterId);
    expect(last(7)).toEqual(['goblin_king']);
    expect(last(10)).toEqual(['elder_treant']);
    expect(last(13)).toContain('sicklehorn');
    expect(MONSTERS['sicklehorn'].rank).toBe('ELITE');
    expect(last(17)).toEqual(['hollow_maw']);
    expect(MONSTERS['hollow_maw'].rank).toBe('BOSS');
    expect(last(20)).toEqual(['forest_oblivion']);
    expect(MONSTERS['goblin_king'].rank).toBe('BOSS');
    expect(MONSTERS['elder_treant'].rank).toBe('BOSS');
    expect(MONSTERS['forest_oblivion'].rank).toBe('FINAL_BOSS');
    expect(MONSTERS['young_treant'].rank).toBe('COMMON');
  });

  it('every Forest Arc monster but the slime is a round mock; references (skills / statuses / buffs / summons) all exist', () => {
    for (const m of Object.values(FOREST_ARC_MONSTERS)) {
      expect(mockVisualOf(m.visual)?.shape).withContext(m.id).toBe('circle');
      expect(m.tags).toContain('forest_arc');
      for (const id of m.skills) expect(MONSTER_SKILLS[id]).withContext(`${m.id}.${id}`).toBe(FOREST_ARC_SKILLS[id]);
      for (const ph of m.phases ?? []) for (const st of ph.statuses ?? []) expect(STATUS_EFFECTS[st]).withContext(st).toBeDefined();
    }
    for (const s of Object.values(FOREST_ARC_SKILLS)) for (const e of s.effects) {
      if (e.type === 'APPLY_STATUS') expect(STATUS_EFFECTS[e.status]).withContext(`${s.id} ${e.status}`).toBeDefined();
      if (e.type === 'APPLY_BUFF') expect(BUFFS[e.buffId]).withContext(`${s.id} ${e.buffId}`).toBeDefined();
      if (e.type === 'SUMMON') for (const m of e.monsters) expect(MONSTERS[m.id]).withContext(m.id).toBeDefined();
    }
    const withSkills = Object.values(FOREST_ARC_MONSTERS).filter(m => m.skills.length).map(m => m.id).sort();
    expect(withSkills).toEqual(['alpha_wolf', 'blister_beetle', 'briar_guard', 'dark_shaman', 'elder_treant', 'forest_oblivion',
      'goblin_king', 'hollow_maw', 'mist_witch', 'mist_wraith', 'sicklehorn', 'spore_seer']);
  });

  it('art (user monster1–4.zip + forest_oblivion.zip): every Forest Arc monster has a sheet with its base clips; skill clips and VFX are wired', () => {
    for (const m of Object.values(FOREST_ARC_MONSTERS)) {
      expect(m.animation.sheet).withContext(m.id).toBe(`enemy-fa-${m.id.replace(/_/g, '-')}.png`);
      expect(SHEETS[m.animation.sheet!]).withContext(m.id).toBeDefined();
      // the stationary boss (holdArena leash 0) has no move clip
      const stationary = m.ai.holdArena?.leash === 0;
      for (const c of ['idle', ...(stationary ? [] : ['move']), 'hurt', 'death', 'attack']) expect(m.animation.clips[c]).withContext(`${m.id}.${c}`).toBeDefined();
      expect(m.animation.clips['attack'].events!.some(e => e.event === m.attack.event)).withContext(m.id).toBeTrue();
      expect(m.animation.clips['death'].events!.some(e => e.event === 'DEATH_COMPLETE')).toBeTrue();
      // the gameplay wind-up comes from the sheet now — kept within 0.2 s of the stat
      expect(Math.abs(attackWindupOf(m) - m.stats.attackWindup)).withContext(m.id).toBeLessThan(0.2);
      for (const id of m.skills) {
        const sk = FOREST_ARC_SKILLS[id];
        if (sk.clip) {
          const c = m.animation.clips[sk.clip];
          expect(c?.castDriven).withContext(`${m.id}.${sk.clip}`).toBeTrue();
          expect(c.events!.map(e => e.event)).toEqual(jasmine.arrayContaining(['CAST_START', 'SKILL_ACTIVATE']));
        }
        if (sk.fx) expect(FX[sk.fx.id]).withContext(sk.fx.id).toBeDefined();
        if (sk.hitFx) expect(FX[sk.hitFx]).withContext(sk.hitFx).toBeDefined();
      }
    }
    const enrage = SHEETS['enemy-fa-elder-treant.png'].statusFx?.['enraged_forest'];
    expect(enrage).toEqual({ start: 'fa-enraged', loop: 'fa-enraged-aura' });
    expect(FX[enrage!.loop].layer).toBe('under');
  });

  it('Forest Oblivion: every VFX is wired to their gameplay hooks', () => {
    const def = SHEETS['enemy-fa-forest-oblivion.png'];
    const used = [
      ...def.monsterFx!['crush'].cast!, ...def.monsterFx!['crush'].activate!, ...def.monsterFx!['mist'].cast!,
      MONSTER_SKILLS['oblivion_root_eruption'].groundTargets!.markFx, MONSTER_SKILLS['oblivion_root_eruption'].groundTargets!.impactFx,
      def.fieldFx!.start!, def.fieldFx!.loop, def.fieldFx!.end!,
      ...def.monsterFx!['pulse'].cast!, ...def.monsterFx!['pulse'].activate!,
      def.statusFx!['exposed_core'].start!, def.statusFx!['exposed_core'].loop, def.damageFx!['exposed_core'],
      def.statusFx!['oblivion_awakening'].start!, def.statusFx!['oblivion_awakening'].loop, def.deathFx!,
    ];
    expect(new Set(used).size).toBe(23);
    for (const n of used) expect(FX[n]).withContext(n).toBeDefined();
    // persistent loops never cover the telegraphs: the phase loop is drawn under the units, the mist zone too
    expect(FX['fo-p2-loop'].layer).toBe('under');
    expect(FX['fo11-mere-back'].layer).toBe('under');
    // the night of the pulse is three lanes high and is drawn out to the edge of the board, both of its layers alike
    for (const n of ['fo10-pulse-tide-back', 'fo10-pulse-tide-front']) {
      const wave = FX[n];
      expect(wave.toBoardEdge && wave.centerOnLanes).withContext(n).toBeTrue();
      expect(wave.h * PX_TO_CELL * (wave.scale ?? 1) * FX_SCALE / 100).withContext(n).toBeGreaterThanOrEqual(3);
    }
    // the mouth opens and bites on the marked ground, and the mere keeps its size from its rise to its end
    for (const n of [...def.monsterFx!['crush'].cast!, ...def.monsterFx!['crush'].activate!]) expect(FX[n].groundArea).withContext(n).toBe('FRONT_RECT_2X3');
    expect(new Set([def.fieldFx!.start!, def.fieldFx!.loop, def.fieldFx!.end!].map(n => FX[n].scale)).size).toBe(1);
    expect(def.anchors?.['core']).toBeDefined();
  });

  it('Forest Slime keeps its existing sheet and stats, drawn smaller (displayScale 0.8, feet unchanged)', () => {
    const slime = MONSTERS['forest_slime'];
    expect(slime.animation.sheet).toBe('enemy-slime.png');
    expect([slime.stats.maxHp, slime.stats.attack, slime.stats.defense]).toEqual([100, 18, 5]);
    const def = SHEETS['enemy-slime.png'];
    expect(def.displayScale).toBe(0.8);
    const g = unitGeometry(def, 100), base = unitGeometry({ ...def, displayScale: 1 }, 100);
    expect(g.width).toBeCloseTo(base.width * 0.8, 5);
    // feet stay on the same line (14 px above the cell bottom scaled with the sprite)
    expect(g.bottomY - 14 * g.k).toBeCloseTo(base.bottomY - 14 * base.k, 5);
  });

  it('dungeons keep the legacy power (user 2026-11-05): role variants read the legacy tower stats', () => {
    const v = MONSTERS['straw_recruit@goblin_fighter'];
    expect(v).toBeDefined();
    expect(v.stats.maxHp).toBe(LEGACY_TOWER_MONSTERS['goblin_fighter'].stats.maxHp);
    expect(MONSTERS['gem_beetle@shadow_panther'].stats.maxHp).toBe(LEGACY_TOWER_MONSTERS['shadow_panther'].stats.maxHp);
    expect(MONSTERS['rune_wisp@corrupted_treant'].stats.defense).toBe(LEGACY_TOWER_MONSTERS['corrupted_treant'].stats.defense);
  });
});

describe('Forest Arc — mechanics', () => {
  it('Sicklehorn only binds its two backline targets when Moon Snare finishes', () => {
    for (const interrupt of [true, false]) {
      const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 1, TOUGH), H('bron', 5, 2, TOUGH)], [mon('sicklehorn', 1, 1)]);
      b.lockHeroes();
      const deer = b.monsters('sicklehorn')[0];
      for (const slot of deer.castSkills) slot.cd = slot.def.id === 'mycelium_snare' ? 0 : Infinity;
      expect(b.e.requestMonsterSkill(deer.id, 'mycelium_snare')).toBeTrue();
      b.run(.5);
      if (interrupt) (b.e as any).tryInterrupt(b.hero('aurel'), deer);
      b.run(1.4);
      expect(hasStatus(b.hero('aurel'), 'root')).toBeFalse();
      expect(hasStatus(b.hero('sylvie'), 'root')).toBe(!interrupt);
      expect(hasStatus(b.hero('bron'), 'root')).toBe(!interrupt);
    }
  });

  it('Blight Bellow infects all heroes on release, amplifies Rend, and can be interrupted', () => {
    for (const interrupt of [true, false]) {
      const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 5, 1, TOUGH)], [mon('hollow_maw', 0, 1)]);
      b.lockHeroes();
      const bear = b.monsters('hollow_maw')[0], front = b.hero('aurel');
      bear.monster!.attackCooldownRemaining = Infinity;
      for (const slot of bear.castSkills) slot.cd = Infinity;
      b.run(3);
      b.cast(bear, 'blight_bellow');
      b.run(2);
      expect(hasStatus(front, 'blight')).toBeFalse();
      if (interrupt) (b.e as any).tryInterrupt(front, bear);
      b.run(.9);
      expect(hasStatus(front, 'blight')).toBe(!interrupt);
      expect(hasStatus(b.hero('sylvie'), 'blight')).toBe(!interrupt);
      b.cast(bear, 'blood_rend', front);
      b.run(1.4);
      expect(b.e.metrics.bonusHits['blood_rend'] ?? 0).toBe(interrupt ? 0 : 1);
      (b.e as any).applyDamage(bear, bear.maxHp * .55, false, false, front);
      expect(hasStatus(bear, 'scarlet_fever')).toBeTrue();
      b.run(3.2);
      expect(hasStatus(front, 'blight')).toBeFalse();
    }
  });

  it('Crown Quake resolves once at contact, and the half-health phase accelerates further casts', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 5, 1, TOUGH)], [mon('goblin_king', 0, 1)]);
    b.lockHeroes();
    const king = b.monsters('goblin_king')[0], front = b.hero('aurel'), rear = b.hero('sylvie');
    king.monster!.attackCooldownRemaining = Infinity;
    for (const slot of king.castSkills) slot.cd = Infinity;
    (b.e as any).applyDamage(king, king.maxHp * .51, false, false, front);
    b.run(4);
    expect(hasStatus(king, 'thorn_fury')).toBeTrue();
    expect(king.monster!.cooldownScale).toBe(.8);
    const hp = front.hp;
    b.cast(king, 'crown_quake', front);
    b.run(1.3);
    expect(front.hp).toBe(hp);
    b.run(.1);
    expect(front.hp).toBeLessThan(hp);
    expect(rear.hp).toBe(rear.maxHp);
    expect(b.log.filter(e => e.type === 'skillActivated' && e.skill === 'crown_quake').length).toBe(1);
  });

  it('a completed royal call brings a shield guard and archer, interrupting it prevents both', () => {
    for (const interrupt of [true, false]) {
      const b = battle([H('aurel', 0, 1, TOUGH)], [mon('goblin_king', 1, 1)]);
      b.lockHeroes();
      const king = b.monsters('goblin_king')[0];
      b.cast(king, 'crimson_rally');
      if (interrupt) (b.e as any).tryInterrupt(b.hero('aurel'), king);
      b.run(2.1);
      const adds = () => b.e.units.filter(u => u.summonedBy === king.id).map(u => u.monster!.definitionId);
      expect(adds()).toEqual([]);
      expect(b.log.some(e => e.type === 'monsterGround' && e.fx === 'gk10-gate-front')).toBe(!interrupt);
      b.run(.4);
      expect(adds()).toEqual(interrupt ? [] : ['briar_guard', 'goblin_archer']);
    }
  });

  it('the guard stance expires and the spore cast only slows the backliner it hits', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 1, TOUGH)], [mon('briar_guard', 0, 1), mon('spore_seer', 3, 1)]);
    b.lockHeroes();
    const guard = b.monsters('briar_guard')[0], seer = b.monsters('spore_seer')[0];
    b.cast(guard, 'briar_stance');
    b.cast(seer, 'spore_burst', b.hero('sylvie'));
    b.run(1);
    expect(hasStatus(guard, 'briar_stance')).toBeTrue();
    expect(hasStatus(b.hero('sylvie'), 'spore_haze')).toBeFalse();
    b.run(.6);
    expect(hasStatus(b.hero('aurel'), 'spore_haze')).toBeFalse();
    expect(hasStatus(b.hero('sylvie'), 'spore_haze')).toBeTrue();
    b.run(2.6);
    expect(hasStatus(guard, 'briar_stance')).toBeFalse();
    expect(hasStatus(b.hero('sylvie'), 'spore_haze')).toBeFalse();
  });

  it('Mist Wraith lands and finishes reappearing before casting Slash on its original backline target', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 1, TOUGH)], [mon('mist_wraith', 0, 1)]);
    b.lockHeroes();
    const wraith = b.monsters('mist_wraith')[0], target = b.hero('sylvie');
    wraith.monster!.attackCooldownRemaining = Infinity;
    const order: { key: string; at: number }[] = [];
    b.e.subscribe(e => {
      if (e.type === 'blink' && e.src === wraith.id) order.push({key: 'blink', at: b.e.time});
      if (e.type === 'castStart' && e.label === 'SPECTRAL SLASH') {
        expect(e.dst).toBe(target.id);
        // landed in its cell (within its melee step-in band — a blink in flight would be far away)
        expect(Math.abs(wraith.x - (b.e.formation.originPosition + wraith.pos.c))).toBeLessThanOrEqual(MELEE_STEP_IN + 1e-9);
        order.push({key: 'slash', at: b.e.time});
      }
    });
    b.cast(wraith, 'mist_shift', target);
    b.run(2.0);
    expect(order.map(e => e.key)).toEqual(['blink', 'slash']);
    expect(order[1].at - order[0].at).toBeGreaterThanOrEqual(0.39);
    expect(wraith.pos.c).toBeLessThan(target.pos.c);
    expect(target.hp).toBeLessThan(target.maxHp);
    expect(b.hero('aurel').hp).toBe(b.hero('aurel').maxHp);
  });

  it('Call of the Forest reserves one entrance per add and spawns both after the effects play', () => {
    const b = battle([H('aurel', 0, 1, TOUGH)], [mon('elder_treant', 0, 1)]);
    b.lockHeroes();
    const treant = b.monsters('elder_treant')[0];
    treant.monster!.attackCooldownRemaining = Infinity;
    for (const slot of treant.castSkills) slot.cd = Infinity;
    b.cast(treant, 'call_of_the_forest');
    b.run(3.0);
    const cue = b.log.find(e => e.type === 'monsterGround' && e.fx === 'et11-bud-front');
    expect(cue?.type).toBe('monsterGround');
    if (cue?.type !== 'monsterGround') return;
    expect(cue.cells.length).toBe(2);
    expect(cue.durationMs).toBeCloseTo(fxDuration('et11-bud-front'), -1);      // the bud plays on after the beast has stepped out
    expect(cue.cells.every(cell => cell.c < treant.pos.c)).toBeTrue();
    expect(cue.cells.every(cell => !b.e.grid.canEnter(cell))).toBeTrue();
    b.run(.6);
    expect(b.e.units.filter(u => u.summonedBy === treant.id)).toEqual([]);
    b.run(.05);
    const adds = b.e.units.filter(u => u.summonedBy === treant.id);
    expect(adds.map(u => u.monster?.definitionId)).toEqual(['forest_wolf', 'mushroom_creature']);
    expect(adds.map(u => u.pos)).toEqual(cue.cells);
    b.run(.45);
    expect(adds.map(u => ({ r: u.y, c: u.x - b.e.formation.originPosition }))).toEqual(cue.cells);
    expect(adds.every(u => u.monster?.animationState === 'idle')).toBeTrue();
    b.run(.3);
    expect(adds.some((u, i) => u.pos.c < cue.cells[i].c)).toBeTrue();
  });

  it('Entangling Roots prefers two backline heroes and reports only those recipients to the VFX', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 1, TOUGH), H('bron', 5, 2, TOUGH)], [mon('elder_treant', 0, 1)]);
    b.lockHeroes();
    const boss = b.monsters('elder_treant')[0];
    boss.monster!.attackCooldownRemaining = Infinity;
    for (const slot of boss.castSkills) slot.cd = Infinity;
    const roots = boss.castSkills.find(slot => slot.def.id === 'entangling_roots')!;
    roots.cd = 0;
    expect(b.e.requestMonsterSkill(boss.id, 'entangling_roots')).toBeTrue();
    b.run(2.1);
    expect(hasStatus(b.hero('sylvie'), 'root')).toBeTrue();
    expect(hasStatus(b.hero('bron'), 'root')).toBeTrue();
    expect(hasStatus(b.hero('aurel'), 'root')).toBeFalse();
    const hit = b.log.find(e => e.type === 'skillActivated' && e.skill === 'entangling_roots');
    if (hit?.type === 'skillActivated') expect(hit.targets).toEqual([b.hero('sylvie').id, b.hero('bron').id]);
    else fail('Entangling Roots never activated');
    b.run(4.1);
    expect(hasStatus(b.hero('sylvie'), 'root')).toBeTrue();
    expect(hasStatus(b.hero('bron'), 'root')).toBeTrue();
    b.run(.4);
    expect(hasStatus(b.hero('sylvie'), 'root')).toBeFalse();
    expect(hasStatus(b.hero('bron'), 'root')).toBeFalse();
  });

  it('boss skill effects last as long as their casts, and the wooden hand holds from its grasp to the end of the root', () => {
    const casts: [string, string, string][] = [
      ['enemy-fa-goblin-king.png', 'quake', 'crown_quake'], ['enemy-fa-goblin-king.png', 'rally', 'crimson_rally'],
      ['enemy-fa-elder-treant.png', 'slam', 'heavy_root_slam'], ['enemy-fa-elder-treant.png', 'roots', 'entangling_roots'],
      ['enemy-fa-hollow-maw.png', 'bellow', 'blight_bellow'], ['enemy-fa-hollow-maw.png', 'rend', 'blood_rend'],
      ['enemy-fa-forest-oblivion.png', 'pulse', 'oblivion_pulse'],
      ['enemy-fa-alpha-wolf.png', 'howl', 'alpha_howl'],
      ['enemy-fa-elder-treant.png', 'call', 'call_of_the_forest'], ['enemy-fa-elder-treant.png', 'bark', 'bark_guard'],
      ['enemy-fa-sicklehorn.png', 'snare', 'mycelium_snare'], ['enemy-fa-sicklehorn.png', 'gore', 'crescent_gore'],
      ['enemy-fa-forest-oblivion.png', 'crush', 'oblivion_root_crush'], ['enemy-fa-forest-oblivion.png', 'mist', 'oblivion_dark_mist'],
      ['enemy-grand-training-sentinel.png', 'slam', 'training_slam'], ['enemy-grand-training-sentinel.png', 'stomp', 'trial_pulse'],
    ];
    for (const [sheet, clip, skill] of casts) {
      const cast = SHEETS[sheet].monsterFx![clip].cast!;
      expect(cast.length).withContext(skill).toBe(2);
      for (const n of cast) expect(fxDuration(n)).withContext(n).toBeCloseTo(MONSTER_SKILLS[skill].castTime! * 1000, -1);
      expect(MONSTER_SKILLS[skill].mockFx ? MONSTER_SKILLS[skill].mockFx!.flash : false).withContext(skill + ': no placeholder over the release').toBeFalse();
    }
    const mark = MONSTER_SKILLS['oblivion_root_eruption'];
    expect(fxDuration(mark.groundTargets!.markFx)).toBeCloseTo((mark.castTime! - mark.groundTargets!.lockAfter) * 1000, -1);
    const hand = SHEETS['enemy-fa-elder-treant.png'].statusFx!['root'];
    expect(FX[hand.loop!].delayMs).toBeCloseTo(fxDuration(hand.start!), -1);
    for (const n of [hand.start!, hand.loop!, hand.end!]) expect(FX[FX[n].pair!].layer).withContext(n).toBe('under');
  });

  it('the monsters’ cast effects last as long as their casts, and every status loop starts when its opening ends', () => {
    const casts: [string, string, string][] = [
      ['enemy-fa-spore-seer.png', 'bloom', 'spore_burst'], ['enemy-fa-blister-beetle.png', 'venom', 'blister_bite'],
      ['enemy-fa-mist-wraith.png', 'slash', 'spectral_slash'],
      ['enemy-fa-dark-shaman.png', 'hex', 'weakening_hex'], ['enemy-fa-dark-shaman.png', 'chant', 'dark_chant'],
      ['enemy-fa-mist-witch.png', 'fog', 'black_fog'], ['enemy-fa-mist-witch.png', 'veil', 'veil_curse'],
      ['enemy-spirit-examiner.png', 'chant', 'training_chant'],
    ];
    for (const [sheet, clip, skill] of casts) {
      const at = MONSTER_SKILLS[skill].castTime! * 1000;
      expect(MONSTER_SKILLS[skill].clip).withContext(skill).toBe(clip);
      for (const n of SHEETS[sheet].monsterFx![clip].cast!) expect(fxDuration(n)).withContext(n).toBeCloseTo(at, -1);
      expect(MONSTER_SKILLS[skill].mockFx ? MONSTER_SKILLS[skill].mockFx!.flash : false).withContext(skill + ': no placeholder over the release').toBeFalse();
    }
    const states: [string, string, boolean][] = [
      ['enemy-fa-goblin-king.png', 'thorn_fury', false], ['enemy-fa-hollow-maw.png', 'scarlet_fever', false], ['enemy-fa-briar-guard.png', 'briar_stance', true],
      ['enemy-fa-dark-shaman.png', 'weakened', true], ['enemy-fa-dark-shaman.png', 'dark_chant_buff', true],
      ['enemy-fa-mist-witch.png', 'veil_curse', true], ['enemy-spirit-examiner.png', 'rally_haste', true],
    ];
    for (const [sheet, status, ends] of states) {
      const cue = SHEETS[sheet].statusFx![status];
      expect(FX[cue.loop].delayMs).withContext(status).toBeCloseTo(fxDuration(cue.start!), -1);
      expect(!!cue.end).withContext(status).toBe(ends);
      for (const n of [cue.start!, cue.loop, ...(cue.end ? [cue.end] : [])]) {
        expect(FX[n].attach).withContext(n).toBeTrue();
        if (FX[n].pair) expect(FX[FX[n].pair!].layer).withContext(n).toBe('under');
      }
    }
    // Mist Shift: gone when the blink comes, and gathered again before the slash is over
    const fade = MONSTER_SKILLS['mist_shift'];
    expect(fxDuration(fade.fx!.id)).toBeCloseTo(fade.castTime! * 1000 + 20, -1);
    expect(FX[SHEETS['enemy-fa-mist-wraith.png'].blinkFx!].pair).toBe('mw13-arrive-back');
  });

  it('Heavy Root Slam hits the existing 3×3 centred one cell in front of the Treant', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 0, TOUGH), H('bron', 4, 2, TOUGH)], [mon('elder_treant', 0, 1)]);
    b.lockHeroes();
    const boss = b.monsters('elder_treant')[0];
    boss.monster!.attackCooldownRemaining = Infinity;
    for (const slot of boss.castSkills) slot.cd = Infinity;
    const center = b.hero('aurel'), corner = b.hero('sylvie'), outside = b.hero('bron');
    for (const [hero, dc] of [[center, -1], [corner, -2], [outside, -3]] as const) {
      const pos = {r: hero.pos.r, c: boss.pos.c + dc};
      b.e.grid.move(hero.id, hero.pos, pos);
      hero.pos = pos;
    }
    b.cast(boss, 'heavy_root_slam', center);
    b.run(1.6);
    expect(center.hp).toBeLessThan(center.maxHp);
    expect(corner.hp).toBeLessThan(corner.maxHp);
    expect(outside.hp).toBe(outside.maxHp);
  });

  it('Forest Oblivion never moves: no chase, knockback refused, position fixed through a fight', () => {
    const b = battle([H('aurel', 1, 1, TOUGH), H('sylvie', 4, 0, TOUGH)], [mon('forest_oblivion', 1, 1)]);
    const boss = b.monsters('forest_oblivion')[0];
    const home = { ...boss.pos }, x0 = boss.x, y0 = boss.y;
    (b.e as any).skillHost().knockback(b.hero('aurel'), boss, 2);
    for (let t = 0; t < 400 && !b.e.result; t++) {
      b.step();
      expect(boss.pos).withContext(`t=${t}`).toEqual(home);
    }
    expect(boss.x).toBeCloseTo(x0, 5);
    expect(boss.y).toBeCloseTo(y0, 5);
  });

  it('Oblivion Pulse: not interruptible, BREAK 150 opens the Core (exposed_core: no actions, +50 % damage taken)', () => {
    const b = battle([H('aurel', 0, 1, TOUGH)], [mon('forest_oblivion', 1, 1)]);
    b.lockHeroes();
    const boss = b.monsters('forest_oblivion')[0];
    b.cast(boss, 'oblivion_pulse');
    (b.e as any).tryInterrupt(b.hero('aurel'), boss);
    expect(boss.casting?.def.id).toBe('oblivion_pulse');
    (b.e as any).tryInterrupt(b.hero('aurel'), boss, 100);
    expect(boss.casting?.def.id).toBe('oblivion_pulse');
    (b.e as any).tryInterrupt(b.hero('aurel'), boss, 60);
    expect(boss.casting).toBeNull();
    expect(hasStatus(boss, 'exposed_core')).toBeTrue();
  });

  it('Oblivion Pulse: no damage during the 4 s Core charge — the wave hits every hero on release + corrodes DEF', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 0, TOUGH)], [mon('forest_oblivion', 5, 1)]);
    b.lockHeroes();
    const boss = b.monsters('forest_oblivion')[0], heroes = [b.hero('aurel'), b.hero('sylvie')];
    boss.monster!.attackCooldownRemaining = 1e9;
    b.cast(boss, 'oblivion_pulse');
    const hp = heroes.map(h => h.hp);
    b.run(3.9);
    expect(heroes.map(h => h.hp)).toEqual(hp);
    b.run(0.3);
    for (const h of heroes) {
      expect(h.hp).withContext(h.name).toBeLessThan(hp[heroes.indexOf(h)]);
      expect(hasStatus(h, 'oblivion_corrosion')).withContext(h.name).toBeTrue();
    }
  });

  it('Oblivion Root Crush: hits the 2 × 3 cells in front only and knocks those heroes back — the boss itself stays', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 5, 0, TOUGH)], [mon('forest_oblivion', 0, 1)]);
    b.lockHeroes();
    const boss = b.monsters('forest_oblivion')[0], tank = b.hero('aurel'), far = b.hero('sylvie');
    // the boss never comes to the heroes: put the tank in the cell right in front of it
    const front = { r: boss.pos.r, c: boss.pos.c - 1 };
    b.e.grid.move(tank.id, tank.pos, front); tank.pos = { ...front }; tank.x = front.c; tank.y = front.r;
    const home = { ...boss.pos }, c0 = tank.pos.c, farHp = far.hp, tankHp = tank.hp;
    b.cast(boss, 'oblivion_root_crush', tank);
    b.run(1.5);
    expect(tank.hp).toBeLessThan(tankHp);
    expect(Math.abs(tank.pos.c - boss.pos.c)).toBeGreaterThan(Math.abs(c0 - boss.pos.c));
    expect(far.hp).toBe(farHp);
    expect(boss.pos).toEqual(home);
  });

  it('Root Eruption: warns the locked cells first, then hits only whoever stands there (Slow + short Root)', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('sylvie', 4, 0, TOUGH)], [mon('forest_oblivion', 3, 1)]);
    b.lockHeroes();
    const boss = b.monsters('forest_oblivion')[0];
    boss.monster!.attackCooldownRemaining = 1e9;
    b.cast(boss, 'oblivion_root_eruption', b.hero('sylvie'));
    b.run(0.6);
    const warn = b.log.find(ev => ev.type === 'monsterGround' && ev.warning);
    expect(warn).toBeDefined();
    const hp = b.e.units.filter(u => u.side === 'ally').map(u => u.hp);
    b.run(1.2);
    expect(b.e.units.filter(u => u.side === 'ally').map(u => u.hp)).toEqual(hp);   // nothing before the eruption
    b.run(0.4);
    const hit = b.e.units.filter(u => u.side === 'ally' && hasStatus(u, 'slow'));
    expect(hit.length).toBeGreaterThan(0);
    for (const u of hit) expect((warn as any).cells.some((c: { r: number; c: number }) => c.r === u.pos.r && c.c === u.pos.c)).toBeTrue();
    expect(b.log.some(ev => ev.type === 'monsterGround' && !ev.warning && ev.fx === 'fo10-root-spire-front')).toBeTrue();
  });

  it('Dark Mist Collapse: a persistent 3 × 2 zone — slows only the heroes standing inside, ends with its duration and with the boss', () => {
    // a second enemy keeps the wave going after the boss falls
    const b = battle([H('aurel', 0, 1, TOUGH), H('bron', 0, 2, TOUGH), H('sylvie', 5, 0, TOUGH)], [mon('forest_oblivion', 5, 1), mon('forest_slime', 5, 2)]);
    b.lockHeroes();
    const boss = b.monsters('forest_oblivion')[0], tank = b.hero('aurel'), far = b.hero('sylvie');
    for (const m of b.e.units.filter(u => u.monster)) { m.monster!.attackCooldownRemaining = 1e9; m.moveCd = 1e9; }
    for (const cs of boss.castSkills) cs.cd = 1e9;
    b.cast(boss, 'oblivion_dark_mist', tank);
    b.run(1.6);
    expect(b.log.some(ev => ev.type === 'FIELD_STARTED')).toBeTrue();
    const m = (u: BattleUnit) => u.auraModifiers?.().map(x => x.moveSpeedMultiplier ?? 1).reduce((a, x) => a * x, 1) ?? 1;
    expect(m(tank)).toBeCloseTo(0.6, 5);
    expect(m(far)).toBe(1);
    b.run(7.2);
    expect(b.log.some(ev => ev.type === 'FIELD_ENDED' && ev.reason === 'EXPIRED')).toBeTrue();
    expect(m(tank)).toBe(1);
    // a new zone dies with the boss
    b.cast(boss, 'oblivion_dark_mist', tank);
    b.run(1.6);
    boss.monster!.phaseIndex = MONSTERS['forest_oblivion'].phases!.length;   // past Phase 2 — a phase threshold can't be skipped
    (b.e as any).applyDamage(boss, boss.hp + 1, false, false, tank);
    b.run(0.2);
    expect(boss.alive).toBeFalse();
    expect(b.log.some(ev => ev.type === 'FIELD_ENDED' && ev.reason === 'SOURCE_DIED')).toBeTrue();
  });

  it('Phase 2 — Oblivion Awakening at 50 %: permanent marker, faster cadence, the stronger Eruption / Mist replace the base ones', () => {
    const b = battle([H('aurel', 0, 1, TOUGH)], [mon('forest_oblivion', 3, 1)]);
    b.lockHeroes();
    const boss = b.monsters('forest_oblivion')[0];
    (b.e as any).applyDamage(boss, boss.maxHp * 0.55, false, false, b.hero('aurel'));
    b.run(0.1);
    expect(hasStatus(boss, 'oblivion_awakening')).toBeTrue();
    const ids = boss.castSkills.map(c => c.def.id);
    expect(ids).toContain('oblivion_root_eruption_awakened');
    expect(ids).toContain('oblivion_dark_mist_awakened');
    expect(ids).not.toContain('oblivion_root_eruption');
    expect(boss.monster!.cooldownScale).toBe(0.8);
    expect((MONSTER_SKILLS['oblivion_root_eruption_awakened'].groundTargets!.count)).toBeGreaterThan(MONSTER_SKILLS['oblivion_root_eruption'].groundTargets!.count);
  });

  it('Weakening Hex applies only on completion — an interrupted hex leaves nothing', () => {
    const b = battle([H('aurel', 0, 1, TOUGH)], [mon('dark_shaman', 3, 1)]);
    b.lockHeroes();
    const sh = b.monsters('dark_shaman')[0], tank = b.hero('aurel');
    b.cast(sh, 'weakening_hex', tank);
    (b.e as any).tryInterrupt(tank, sh);
    b.run(2.5);
    expect(hasStatus(tank, 'weakened')).toBeFalse();
    b.cast(sh, 'weakening_hex', tank);
    b.run(2.2);
    expect(hasStatus(tank, 'weakened')).toBeTrue();
  });

  it('Black Fog applies its 2×2 debuff once and holds the visual at the cast footprint for three seconds', () => {
    const b = battle([H('aurel', 0, 1, TOUGH), H('bron', 1, 1, TOUGH), H('sylvie', 5, 2, TOUGH)], [mon('mist_witch', 3, 1)]);
    b.lockHeroes();
    const w = b.monsters('mist_witch')[0], tank = b.hero('aurel');
    w.monster!.attackCooldownRemaining = Infinity;
    for (const slot of w.castSkills) slot.cd = Infinity;
    const hp = b.e.units.filter(u => u.side === 'ally').map(u => u.hp);
    const targetCell = { ...tank.pos };
    b.cast(w, 'black_fog', tank);
    b.run(1.6);
    expect(hasStatus(tank, 'black_fog')).toBeTrue();
    expect(hasStatus(b.hero('sylvie'), 'black_fog')).toBeFalse();
    expect(b.log.some(ev => ev.type === 'skillActivated' && ev.skill === 'black_fog')).toBeTrue();
    expect(b.e.units.filter(u => u.side === 'ally').map(u => u.hp)).toEqual(hp);
    const field = b.log.find(ev => ev.type === 'FIELD_STARTED' && ev.src === w.id);
    expect(field?.type).toBe('FIELD_STARTED');
    if (field?.type !== 'FIELD_STARTED') return;
    expect(field.at).toEqual({ r: 1.5, c: targetCell.c - .5 });
    expect(field.duration).toBe(3);
    const outside = b.hero('sylvie');
    b.e.grid.move(outside.id, outside.pos, targetCell);
    outside.pos = targetCell;
    b.run(2.8);
    expect(hasStatus(outside, 'black_fog')).toBeFalse();
    expect(b.log.some(ev => ev.type === 'FIELD_ENDED' && ev.fieldId === field.fieldId)).toBeFalse();
    b.run(.15);
    expect(b.log.some(ev => ev.type === 'FIELD_ENDED' && ev.fieldId === field.fieldId && ev.reason === 'EXPIRED')).toBeTrue();
    expect(hasStatus(tank, 'black_fog')).toBeTrue();
  });

  it('Alpha Howl buffs the pack (ATK +25 %, attack speed +20 %) while a Forest Wolf lives', () => {
    const b = battle([H('aurel', 0, 1, TOUGH)], [mon('alpha_wolf', 1, 1), mon('forest_wolf', 0, 0)]);
    b.lockHeroes();
    const a = b.monsters('alpha_wolf')[0], wolf = b.monsters('forest_wolf')[0];
    b.cast(a, 'alpha_howl', a);
    b.run(2.2);
    expect(hasStatus(wolf, 'alpha_pack_command')).toBeTrue();
    expect(STATUS_EFFECTS['alpha_pack_command'].modifiers).toEqual({ attackMultiplier: 1.25, attackSpeedMultiplier: 1.2 });
  });
});
