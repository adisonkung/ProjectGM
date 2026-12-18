import { MonsterDefinition, MonsterSkillDefinition } from '../models/monster';
import { StageDef } from '../models/stage';

export const RAID_WINDUP = 0.85;
export const RAID_LIMIT = 3;
// Provisional fight tuning. All three difficulties share the weekly reward counter.
export const RAIDS = [
  { id: 'normal', name: 'Normal', hp: 12000, atk: 65, def: 18, count: 2, rates: [97, 3, 0], dust: 150, gold: 10000 },
  { id: 'hard', name: 'Hard', hp: 20500, atk: 88, def: 27, count: 3, rates: [92, 7.5, 0.5], dust: 250, gold: 20000 },
  {
    id: 'nightmare',
    name: 'Nightmare',
    hp: 30500,
    atk: 110,
    def: 38,
    count: 4,
    rates: [87, 12, 1],
    dust: 350,
    gold: 30000,
  },
] as const;
export type Raid = (typeof RAIDS)[number];
export const REGULUS_SKILLS: Record<string, MonsterSkillDefinition> = {
  royal_lance: {
    id: 'royal_lance',
    name: 'หอกสั่งตาย',
    label: 'ROYAL LANCE',
    type: 'ATTACK',
    castTime: 1.8,
    cooldown: 10,
    firstCastDelay: 4,
    interruptible: true,
    interruptPriority: 'HIGH',
    range: 16,
    target: { type: 'HERO_PRIORITY', classes: ['healer', 'mage', 'archer'], backRowOnly: false },
    effects: [{ type: 'DAMAGE', mul: 1.65, area: 'SINGLE', center: 'TARGET' }],
    conditions: [],
    recovery: 0.55,
    interruptRecovery: 1,
  },
  treasury_rain: {
    id: 'treasury_rain',
    name: 'พิพากษาพันศาสตรา',
    label: 'TREASURY RAIN',
    type: 'ATTACK',
    castTime: 3,
    cooldown: 17,
    firstCastDelay: 10,
    interruptible: false,
    breakRequired: 100,
    brokenStatus: 'broken',
    target: { type: 'ALL_HEROES' },
    effects: [{ type: 'DAMAGE', mul: 2, area: 'ALL_ENEMIES', center: 'SELF', damageType: 'MAGIC' }],
    conditions: [{ type: 'ENEMY_WITHIN', range: 16 }],
    recovery: 0.8,
    interruptRecovery: 1,
  },
};
const monsterId = (tier: Raid) => 'regulus_' + tier.id;
function emperor(tier: Raid): MonsterDefinition {
  return {
    id: monsterId(tier),
    name: 'เรกูลัส จักรพรรดิแห่งคลังสมบัติ',
    rank: 'BOSS',
    role: 'STATIONARY / BREAK',
    tags: ['royal'],
    displayClass: 'mage',
    immune: ['KNOCKBACK', 'ROOT', 'STUN'],
    stats: {
      maxHp: tier.hp / 2,
      attack: tier.atk,
      defense: tier.def,
      moveSpeed: 1,
      attackRange: 16,
      preferredRange: 16,
      attackCooldown: 2.1,
      attackWindup: RAID_WINDUP,
      attackRecovery: 0.3,
      targetThinkInterval: 0.3,
      hitReactionDuration: 0.1,
      minHitReactionInterval: 3,
      collisionRadius: 0.65,
      minComfortableRange: 0,
      bodyBlock: true,
    },
    ai: {
      targeting: { strategy: 'NEAREST_REACHABLE_FRONT', targetLockDuration: 2 },
      movement: 'RANGED_HOLD',
      maxRetreatSteps: 0,
      holdArena: { leash: 0, returnAfter: 0 },
      skillPriority: ['treasury_rain', 'royal_lance'],
    },
    // Direct contact at the end of the windup. Flying weapons are rendered separately from the ground seal.
    attack: {
      id: 'royal_blade',
      damageType: 'PHYSICAL',
      damageMultiplier: 1,
      delivery: 'MELEE',
      clip: 'attack',
      event: 'DAMAGE',
      hitTolerance: 0.5,
    },
    skills: ['royal_lance', 'treasury_rain'],
    animation: { clips: {} },
    phases: [
      {
        id: 'open_vault',
        label: 'เปิดคลังศาสตรา',
        hpBelow: 0.5,
        transition: 2.25,
        holdDuringTransition: true,
        interruptSelf: true,
        cooldownOverride: { royal_lance: 7, treasury_rain: 12 },
      },
    ],
  };
}
export const REGULUS_MONSTERS = Object.fromEntries(RAIDS.map((t) => [monsterId(t), emperor(t)]));
export function raidStage(tier: Raid): StageDef {
  const enemy = monsterId(tier);
  const steps = [0, 2];
  return {
    floor: 0,
    id: enemy,
    name: 'Regulus · ' + tier.name,
    mode: 'eliminate',
    rulePreset: 'arena',
    timeLimit: 180,
    background: 'regulus',
    enemies: steps.map(r => ({ enemy, r, c: 1 })),
    waveDefs: [{ spawns: steps.map(depth => ({ monsterId: enemy, formationSlot: { depth, lane: 1 } })) }],
    special: {
      kind: 'BOSS_DUEL',
      twinSeals: true,
      enrage: { at: 120, status: 'duel_enrage' },
      goal: 'ทำลายศิลาคู่ แล้วทำลายศิลาพลังงานทั้งสอง',
    },
  };
}
