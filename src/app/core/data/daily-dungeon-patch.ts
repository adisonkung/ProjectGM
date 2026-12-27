import { approvedMonsterScale } from './monster-display-sizes';
import { AnimationConfig, AnimClip, MonsterDefinition, MonsterSkillDefinition } from '../models/monster';
import { LEGACY_TOWER_MONSTERS } from './legacy-tower-monsters';
import { FARM_SKILLS } from './monsters-farm';

/** User Patch 1 (2026-11-29). Borrow old role values; missing boss/skill values below are PROVISIONAL.
 * No global balance pass: stage role variants continue to preserve the replaced HP/DEF/basic DPS.
 */
export const DAILY_PATCH_TBD = { waveSpeed: 6, waveRadius: .45, waveLifetime: 2.5,
  breathCast: 1.1, breathCooldown: 13, breathMultiplier: 1.2,
  coreCast: 1, coreCooldown: 16, coreMultiplier: 2, coreTargets: 3, residualSeconds: 1.8 };
const mark = (frame: number, event: 'DAMAGE' | 'PROJECTILE_SPAWN' | 'CAST_START' | 'SKILL_ACTIVATE' | 'DEATH_COMPLETE') => ({ frame, event, name: event });
function art(id: string, ranged: boolean, extra: string[] = []): AnimationConfig {
  const clip = (row: number, frames: number, frameMs: number, events: AnimClip['events'] = []): AnimClip => ({ row, frames, frameMs, events });
  const clips: AnimationConfig['clips'] = {
    idle: clip(1, 4, 180), move: clip(2, 8, 110), hurt: clip(3, 4, 63.75),
    death: clip(4, 8, 63.75, [mark(8, 'DEATH_COMPLETE')]),
    // Preserve the old six-frame attack's 255ms wind-up and 510ms total duration.
    attack: clip(5, 8, 63.75, [mark(5, ranged ? 'PROJECTILE_SPAWN' : 'DAMAGE')]),
  };
  extra.forEach((name, i) => clips[name] = { ...clip(6 + i, 8, 90, [mark(1, 'CAST_START'), mark(name === 'stomp' ? 6 : 5, 'SKILL_ACTIVATE')]), castDriven: true });
  if (id === 'relic_scavenger') {
    // Approved separated bolt leaves on source frame index 2; keep the same 255ms spawn time.
    clips['attack'].events = [mark(3, 'PROJECTILE_SPAWN')];
    // 8 source poses retain the old total lock; the approved bolt frame is earlier (127.5ms).
  }
  const scale = {
    spirit_examiner: approvedMonsterScale('enemy-spirit-examiner.png'),
    grand_training_sentinel: approvedMonsterScale('enemy-grand-training-sentinel.png'),
    ancient_forge_guardian: approvedMonsterScale('enemy-ancient-forge-guardian.png'),
  } as Record<string, number>;
  return { sheet: `enemy-${id.replaceAll('_', '-')}.png`, cellW: 256, cellH: 272,
    displayScale: scale[id] ?? .36, clips };
}

export function dailyPatchMonsters(old: Record<string, MonsterDefinition>): Record<string, MonsterDefinition> {
  const make = (id: string, name: string, source: MonsterDefinition, skills: string[], extra: string[] = []): MonsterDefinition => ({
    ...source, id, name, skills, phases: undefined, visual: undefined,
    ai: { ...source.ai, skillPriority: skills, dormant: undefined, flee: undefined, holdArena: undefined },
    animation: art(id, source.attack.delivery === 'PROJECTILE', extra),
  });
  const wooden = make('wooden_disciple', 'Wooden Disciple', old['straw_recruit'], []);
  const wisp = make('training_wisp', 'Training Wisp', old['crossbow_dummy'], []);
  wisp.tags = ['spirit', 'training'];
  wisp.attack = { ...wisp.attack, id: 'training_spark', projectileId: 'training_spark' };
  const examiner = make('spirit_examiner', 'Spirit Examiner', old['drill_sergeant'], ['training_chant'], ['chant']);
  examiner.tags = ['spirit', 'training']; examiner.role = 'SUPPORT';
  const sentinel = make('grand_training_sentinel', 'Grand Training Sentinel', old['drill_sergeant'], ['training_slam', 'trial_pulse'], ['slam', 'stomp']);
  sentinel.rank = 'BOSS'; sentinel.role = 'MELEE / AOE';
  const ore = make('ore_beetle', 'Ore Beetle', old['gem_beetle'], []);
  const cave = make('cave_gnawer', 'Cave Gnawer', LEGACY_TOWER_MONSTERS['forest_wolf'], []);
  cave.tags = ['beast', 'hunt'];
  const relic = make('relic_scavenger', 'Relic Scavenger', old['crossbow_dummy'], []);
  relic.tags = ['scavenger', 'hunt']; relic.attack = { ...relic.attack, id: 'relic_shot', projectileId: 'relic_bolt' };
  const guardian = make('ancient_forge_guardian', 'Ancient Forge Guardian', old['gem_beetle'], ['furnace_breath', 'forge_core_detonation'], ['roar', 'vent_charge']);
  guardian.rank = 'BOSS'; guardian.role = 'HEAVY MELEE / AOE'; guardian.tags = ['beast', 'hunt'];
  guardian.animation.clips['breath'] = { row: 8, frames: 16, frameMs: 100, castDriven: true, events: [mark(1, 'CAST_START'), mark(12, 'SKILL_ACTIVATE')] };
  guardian.animation.clips['core'] = { row: 9, frames: 16, frameMs: 100, castDriven: true, events: [mark(1, 'CAST_START'), mark(11, 'SKILL_ACTIVATE')] };
  // Same three loot-bearing slots and carrier HP/DEF, now a normal ranged monster with no elite/FLEE skills.
  const carrier = { ...relic, id: 'relic_scavenger@coin_kobold', baseId: relic.id,
    tags: [...relic.tags, 'treasure'], stats: { ...relic.stats, maxHp: old['coin_kobold'].stats.maxHp, defense: old['coin_kobold'].stats.defense } };
  return Object.fromEntries([wooden, wisp, examiner, sentinel, ore, cave, relic, guardian, carrier].map(m => [m.id, m]));
}

export function dailyPatchSkills(old: Record<string, MonsterSkillDefinition>): Record<string, MonsterSkillDefinition> {
  const v = DAILY_PATCH_TBD;
  return {
    training_chant: { ...old['rally_whistle'], id: 'training_chant', name: 'Training Chant', label: 'TRAINING CHANT', type: 'BUFF',
      clip: 'chant', fx: undefined, mockFx: { ...old['rally_whistle'].mockFx!, flash: false }, target: { type: 'ALL_ALLIES' }, effects: [{ type: 'APPLY_BUFF', buffId: 'rally_haste', monstersOnly: true }] },
    training_slam: { ...FARM_SKILLS['sentinel_slam'], id: 'training_slam', name: 'Training Slam', label: 'TRAINING SLAM', clip: 'slam',
      mockFx: { color: '#7fe8ff', area: 'FRONT_BACK_RECT_2X3', flash: false },
      effects: [{ type: 'DAMAGE', mul: 1.5, area: 'FRONT_BACK_RECT_2X3', center: 'SELF', damageType: 'PHYSICAL' }] },
    trial_pulse: { ...FARM_SKILLS['quake_stomp'], id: 'trial_pulse', name: 'Trial Pulse', label: 'TRIAL PULSE', clip: 'stomp',
      conditions: [], target: { type: 'SELF' }, fx: undefined, mockFx: { ...FARM_SKILLS['quake_stomp'].mockFx!, flash: false },
      effects: [{ type: 'PROJECTILE', projectileId: 'trial_ground_wave', mul: 1.2, straight: true, bothDirections: true }] },
    furnace_breath: { id: 'furnace_breath', name: 'Furnace Breath', label: 'FURNACE BREATH', type: 'ATTACK', clip: 'breath',
      castTime: v.breathCast, cooldown: v.breathCooldown, interruptible: true, range: 3, firstCastDelay: 4,
      target: { type: 'CURRENT_TARGET' }, conditions: [{ type: 'ENEMY_WITHIN', range: 3 }],
      effects: [{ type: 'DAMAGE', mul: v.breathMultiplier, area: 'FRONT_RECT_2X3', center: 'SELF', damageType: 'MAGIC' }],
      stagedFx: { charge: 'af11-draw-front', main: 'af11-blast-front', hitLead: .3, mainDuration: .8, residual: 'af11-slag-front', residualDuration: v.residualSeconds, residualAtRandomHero: true },
      recovery: .6, interruptRecovery: .5 },
    forge_core_detonation: { id: 'forge_core_detonation', name: 'Forge Core Detonation', label: 'FORGE CORE DETONATION', type: 'ATTACK', clip: 'core',
      castTime: v.coreCast, cooldown: v.coreCooldown, interruptible: true, firstCastDelay: 8,
      target: { type: 'ALL_HEROES' }, conditions: [],
      groundTargets: { count: v.coreTargets, lockAfter: 0, markFx: 'forge-core-call', impactFx: 'forge-core-blast' },
      stagedFx: { charge: 'forge-core-call', main: 'forge-core-blast', hitLead: .2, mainDuration: 1.3 },
      effects: [{ type: 'DAMAGE', mul: v.coreMultiplier, area: 'SINGLE', center: 'TARGET', damageType: 'MAGIC' }], recovery: .7, interruptRecovery: .5 },
  };
}
