import { RELICS } from '../../core/data/artifacts';
import { RelicKind } from '../../core/models/artifact';
import { echoSpec, echoKit } from '../../core/rules/echo-trial';
import { inBasicAttackRange, isMeleeRange, MELEE_STANCE_SLACK, meleeStanceOffset, meleeStandY } from './melee-contact';
import { BLADE_TRACE, SlashTraceDefinition } from '../../core/data/special-skills';
import { CombatModifiers, ResistableStatus } from '../../core/models/progression';
import { MANA_PER_ATTACK, MANA_PER_HIT, RECEIVE_GAUGE_ICD, START_CD } from '../../core/data/classes';
import { kitInterrupts, kitOf } from '../../core/data/hero-skills';
import { rankedKit } from '../../core/rules/skill-ranks';
import { ENEMY_SKILL_START_CD, ENEMY_SKILLS, EnemySkillDef } from '../../core/data/enemy-skills';
import { animTiming, SkillKind } from '../../core/data/sprites';
import { HeroClass } from '../../core/models/hero';
import { EnemyTemplate, StageDef } from '../../core/models/stage';
import { Cell, Side, UnitSpec, UnitFootprint } from '../../core/models/unit';
import { bodyFrontCell, facingTowards, occupiesCell, unitDistance } from './footprint';
import { BUFFS, castTimeline, MONSTER_SKILLS, MONSTERS, PROJECTILES } from '../../core/data/monsters';
import { AttackDefinition, isBossRank, MonsterDefinition, MonsterSkillDefinition, SemanticEvent, SkillEffect } from '../../core/models/monster';
import { enemyStats } from '../../core/rules/stats';
import { resolveArea, square2Center } from './area';
import { ActiveBuff, applyBuff, dodgeChance, effectiveMoveSpeed, hasFlag, hasStatus, modifier, tauntSource, tickStatuses, walkCadence } from './buffs';
import { breakRequiredOf, canStopCast, priorityOf, rankOf, SkillHost, SkillSystem, StatusApplyOptions } from './skill-system';
import type { AreaPattern, DamageKind, InterruptPriority, SkillSlot, SkillUseMode } from '../../core/models/combat';
import { fieldAnchor, FieldLifecycleEvent, FieldSystem } from './fields';
import { BattleMetrics } from './metrics';
import { isRanged, Positioning, SAFE_DANGER } from './positioning';
import { FormationRuntime } from './stage/formation';
import {
  getActiveBattlefieldHeroes, getAliveHeroes, getAllPartyHeroes, getDeadHiddenHeroes, getDeadVisibleHeroes, isDead, PLAYER_TEAM,
} from './stage/party';
import { resolveRules, StageBattleRules } from './stage/rules';
import { StageFlow, StageHost } from './stage/stage-flow';
import { BattlePhase, CombatActivity, LifeState, ReviveHeroCommand, ReviveResult, StageEvent, StageResult } from './stage/types';
import { CRIT_CHANCE, DamageResolver, effectiveAttack } from './damage-resolver';
import { BOARD_COLS, distance, Grid, LANES, Line, lineOf, SIDE_DEPTH, STACK_CAP, toBoard } from './grid';
import { CombatContext, isBigMonster, MonsterCombatState, MonsterController } from './monster-controller';
import { greedyStep, laneStep, nextStep } from './pathfinding';
import { createRng } from './rng';
import { foeSideOf, forward, isPlayerUnit, playsHero } from './stage/party';

/** Mist Hunter window after an enemy stops being untargetable (s) */
const MIST_HUNTER_WINDOW = 3;

export type BattleResult = 'win' | 'lose' | 'timeout';

type DamageOrigin = { kind: 'dot'; name: string } | { kind: 'reflect' | 'soulLink' };

export interface LaneBarrage {
  lane: number;
  interval: number;
  weapons: number[];
}

export type BattleEvent =
  | FieldLifecycleEvent
  | { type: 'attack'; src: number; dst: number }
  | { type: 'cast'; src: number; skill: string; kind: SkillKind; dst?: number }
  | { type: 'move'; src: number }
  /** one unique live enemy intersected by a committed path dash; not a status or a damage event */
  | { type: 'dashMark'; src: number; dst: number }
  /** จังหวะที่สกิลโดนจริง (ตรงเฟรม hit ของท่า) — ใช้เล่นเอฟเฟกต์ที่เป้าหมาย */
  /** `cell` = the logical cell the area of this hit resolved around (ground-placed FX are drawn there) */
  | { type: 'impact'; src: number; dst?: number; kind: SkillKind; index?: number; hits?: number[]; bonus?: number[]; cell?: Cell }
  /** ย้ายตัวแบบวาร์ป (ไม่ต้องเลื่อนตัวบนจอ) */
  | { type: 'blink'; src: number }
  /** hurt = play the hit reaction (monsters: rate-limited, never while attacking/casting) */
  | { type: 'damage'; dst: number; amount: number; crit: boolean; blocked: number; poison?: boolean; hurt?: boolean; origin?: DamageOrigin }
  | { type: 'heal'; dst: number; amount: number; src?: number }
  /** player special skill (Blade Trace): trails landed with their multipliers, total damage dealt */
  | { type: 'special'; skill: string; multipliers: number[]; targets: number; total: number }
  /** ลูกธนู/ลูกแสงที่บินไปหาเป้า (sky = ตกจากฟ้า) ดาเมจเข้าเมื่อถึง */
  | { type: 'projectile'; src: number; dst: number; kind: 'attack' | SkillKind; flight: number; sky?: boolean; pid?: number; index?: number }
  /** a real (colliding) projectile hit a unit / ran out of lifetime */
  | { type: 'projectileHit'; pid: number; dst: number }
  | { type: 'projectileExpire'; pid: number }
  | { type: 'groundWave'; src: number; at: Cell; fx: string; speed: number; duration: number; left: boolean }
  /** semantic animation event reached (DAMAGE, PROJECTILE_SPAWN, SKILL_ACTIVATE …) */
  | { type: 'animEvent'; src: number; event: SemanticEvent; name: string; kind?: SkillKind; index?: number; dst?: number;
      /** world position of `src` when the event fired (a blink-out: the FX stays where the unit left) */
      at?: { x: number; y: number } }
  /** play a named cast clip (SheetDef.casts) on the unit now — one strike of a teleport strike chain */
  | { type: 'clip'; src: number; clip: string; kind?: SkillKind; dst?: number }
  /** melee hit event fired but the target had moved out of reach */
  | { type: 'miss'; src: number; dst: number }
  /** MIRROR STANCE: `src` (the stance holder) sent `amount` back to `dst` */
  | { type: 'reflect'; src: number; dst: number; amount: number }
  /** a counter stance fired: `dst` (the attacker) gets `status` */
  | { type: 'counter'; src: number; dst: number; status: string }
  /** RETALIATION stack gained (`stacks` / `hits`) on `src` from `dst`'s hit */
  | { type: 'retaliateStack'; src: number; dst: number; stacks: number; hits: number; status: string }
  /** RETALIATION erupted around `src`: `targets` hit, `healed` HP restored */
  | { type: 'retaliateStart'; src: number; status: string; stacks: number }
  | { type: 'retaliate'; src: number; status: string; stacks: number; targets: number[]; healed: number }
  /** ฟื้นคืนชีพ */
  | { type: 'revive'; src: number; dst: number; amount: number }
  /** ได้โล่ (src = ผู้ให้) */
  /** the artifact of `src` set off, seen on `dst` */
  | { type: 'artifact'; src: number; dst: number; kind: RelicKind }
  | { type: 'shield'; src: number; dst: number; amount: number }
  /** ล้างดีบัฟ */
  | { type: 'cleanse'; src: number; dst: number; count: number }
  /** `part`: one of a pair, what they belong to fights on */
  | { type: 'death'; dst: number; part?: true }
  /** one of the twin stones broke while the other stands · `core`: already the bare core, it falls for good */
  | { type: 'stoneBroken'; src: number; core: boolean }
  | { type: 'spawn'; dst: number }
  /** ศัตรูเริ่มร่ายสกิล (มีแถบร่าย) */
  | {
      type: 'castStart'; src: number; /** id of the skill */ id?: string; skill: string; label: string; castTime: number; interruptible: boolean; dst?: number;
      /** no cast bar (e.g. Mist Form: the caster turns to mist instead) */
      hidden?: boolean;
      barrage?: LaneBarrage;
      /** Break Gauge size of a non-interruptible but breakable cast */
      breakRequired?: number;
    }
  /** CAST_PROGRESS: every 25% of the cast */
  | { type: 'castProgress'; src: number; skill: string; pct: number }
  /** Event-owned fixed ground warnings/releases; no sprite-frame gameplay checks. */
  | { type: 'monsterGround'; src: number; skill: string; cells: Cell[]; fx: string; durationMs?: number; warning?: boolean; followTarget?: number; retainOnActivate?: boolean; replace?: boolean; flip?: boolean; loop?: boolean }
  | { type: 'barrageImpact'; src: number; skill: string; index: number; cell: Cell; targets: number[] }
  | { type: 'monsterBeam'; src: number; skill: string; lane: number; fx: string; emitterFx: string; groundFx?: string; durationMs: number }
  /** SKILL_ACTIVATED: the cast reached its activation point (effects applied now). */
  | { type: 'skillActivated'; src: number; skill: string; name: string; targets: number[] }
  /** ร่ายสำเร็จ สกิลออกผล (CAST_COMPLETED) */
  | { type: 'castDone'; src: number; skill: string }
  /** cast stopped without an interrupt (caster died / battle ended) — hide the cast bar */
  | { type: 'castCancel'; src: number; skill: string; reason: 'death' | 'end' | 'phase' }
  /** buff applied (refreshed = an existing instance got its duration reset) / expired */
  | { type: 'buff'; src: number; dst: number; buff: string; name: string; refreshed: boolean }
  | { type: 'buffEnd'; dst: number; buff: string }
  /** play / stop a skill FX on a unit (cast FX synced to activation) */
  | { type: 'fx'; src: number; name: string }
  | { type: 'fxStop'; src: number; name: string }
  /** ตัดการร่ายสำเร็จ (src = ผู้ตัด) */
  | { type: 'interrupt'; src: number; dst: number; skill: string }
  /** dedicated interrupt landed (InterruptSystem) — skill = the cancelled skill id */
  | { type: 'CAST_INTERRUPTED'; src: number; dst: number; skill: string }
  /** พยายามตัดแต่สกิลนี้ตัดไม่ได้ / สถานะที่เป้าต้านทาน (skill = ชื่อสกิลหรือสถานะ) */
  | { type: 'immune'; src: number; dst: number; skill: string }
  /** BREAK_GAUGE: break damage dealt to a breakable cast (value / max) */
  | { type: 'breakGauge'; src: number; dst: number; skill: string; value: number; max: number }
  /** BOSS_BROKEN: the gauge filled — cast cancelled, BROKEN applied, skill on full cooldown */
  | { type: 'broken'; src: number; dst: number; skill: string }
  /** BOSS_PHASE_CHANGED */
  | { type: 'bossPhase'; src: number; phase: string; label: string; index: number }
  /** boss seal (untargetable phase) ended — every add of the phase is dead */
  | { type: 'sealBroken'; src: number }
  /** periodic boss pulse (Dark Pulse) hitting every hero */
  | { type: 'pulse'; src: number; name: string }
  /** a monster summoned another (skill / phase) */
  | { type: 'summon'; src: number; dst: number; skill: string }
  /** SOUL LINK moved part of the carrier's damage to its protector */
  | { type: 'soulLink'; src: number; dst: number; amount: number }
  /** เปลี่ยนเป้าโฟกัส (null = ยกเลิก; reason บอกว่ายกเลิกเพราะอะไร) */
  | { type: 'focus'; dst: number | null; reason?: 'player' | 'dead' | 'advance' | 'end' }
  /** Stage / Wave / transition events (PHASE_CHANGED, WAVE_CLEARED, ADVANCE_STARTED, HERO_REVIVED …) */
  | StageEvent;

/** เหตุผลที่ฮีโร่เลือกเป้าตอนนี้ (แสดงใต้รูปในแถบตัวละคร) */
export type Intent = 'normal' | 'focus' | 'hold' | 'blocked' | 'heal' | 'interrupt' | 'taunted';

/** Anything the generic cast system can cast (legacy enemy skills and data-driven monster skills) */
export type CastSkillDef = EnemySkillDef | MonsterSkillDefinition;
export const isMonsterSkill = (d: CastSkillDef): d is MonsterSkillDefinition => 'effects' in d;

/** A real projectile in flight (board cell coordinates, x = column, y = lane) */
export interface RuntimeProjectile {
  id: number;
  defId: string;
  attackerId: number;
  side: Side;
  targetId: number;
  x: number;
  y: number;
  vx: number;
  vy: number;
  age: number;
  /** pre-mitigation damage snapshot at spawn */
  damage: number;
  sourceId: string;
  hitIds?: Set<number>;
  wave?: number;
}

export interface BattleUnit {
  /** one of a rival team: a whole hero on the other side (BattleConfig.rivals) */
  rival?: boolean;
  echo?: import('../../core/data/echo-trial').EchoCombatProfile;
  id: number;
  side: Side;
  name: string;
  cls: HeroClass;
  star?: number;
  level?: number;
  sprite?: string;
  boss?: boolean;
  heroUid?: number;
  heroId?: string;
  /** hero progression: skill ranks + equipment utility (undefined = rank 1, no gear) */
  mods?: CombatModifiers;
  /** the kit this unit fights with (skill ranks applied to a copy; undefined = authored kit) */
  kit?: import('../../core/models/combat').HeroKit;
  /** last time this unit was untargetable (Mist Hunter: +damage for 3 s after it returns) */
  lastUntargetableAt?: number;
  /** logical combat cell on the current encounter grid (column 0–15 × lane 0–2) */
  pos: Cell;
  /**
   * continuous world position (x = world column, y = lane) — what the battlefield renders.
   * During COMBAT it glides toward its logical cell plus a fractional melee contact stance; transitions drive it directly.
   */
  x: number;
  y: number;
  /**
   * melee step-in (x offset from the centre of cell c, r) toward the latest foe it engaged. Kept while the unit stays
   * in that cell, so it does not shuffle back to the centre between two foes; dropped at a wave change.
   */
  stance?: { c: number; r: number; x: number };
  /** head start (cells) a walk out of a stance has on the next cell — the glide slows by it, so it does not arrive early */
  stanceLead?: number;
  /** แนวรบตามฟอร์เมชัน (แถวหน้า/หลัง) ใช้เลือกเป้า */
  line: Line;
  /** wave this unit belongs to (0-based); -1 = not wave-bound (the player team) */
  wave: number;
  /** counts toward "wave cleared" (false = disposable summons / scenery) */
  required: boolean;
  /** logical life state (source of truth) — `alive` mirrors life === 'ALIVE' */
  life: LifeState;
  /** what it is doing now (debug / UI) */
  activity: CombatActivity;
  /** battlefield visual presence (renderer / hitbox / selection) — separate from the logical state */
  visible: boolean;
  diedOnWave: number | null;
  revivedCount: number;
  /** order of this unit's latest death in the battle (revive priority ties: the earliest defeated first) */
  deathOrder?: number;
  /** HeroKit.emergencyRevive already spent in this battle instance (kept across waves) */
  emergencyReviveUsed?: boolean;
  /** REVIVING: seconds until ALIVE (untargetable while materialising) */
  reviveTimer: number;
  maxHp: number;
  hp: number;
  atk: number;
  def: number;
  atkSpeed: number;
  moveSpeed: number;
  range: number;
  maxMana: number;
  mana: number;
  alive: boolean;
  targetId: number | null;
  atkCd: number;
  moveCd: number;
  /** เวลาที่ยังค้างท่าร่ายสกิล (ขยับ/ตีไม่ได้) */
  castLock: number;
  /** คูลดาวน์ที่เหลือของสกิล 1 / สกิล 2 (วิ) */
  cd1: number;
  cd2: number;
  /** ผู้เล่นสั่งท่าไม้ตายแล้ว รอจังหวะร่าย */
  ultQueued: boolean;
  /** ศัตรู: สกิลร่ายที่มี + คูลดาวน์ที่เหลือ */
  castSkills: { def: CastSkillDef; cd: number; followTargetId?: number }[];
  /** ล็อกเป้าถึงเวลานี้ (กันเปลี่ยนเป้าทุกเฟรม) และรอบคิดของ AI (ทุก THINK วิ) */
  lockUntil: number;
  thinkCd: number;
  /** เหตุผลของการเลือกเป้าล่าสุด */
  intent: Intent;
  /** กำลังร่าย (state = CASTING): ยืนนิ่ง ทำอย่างอื่นไม่ได้ */
  casting: {
    def: CastSkillDef; left: number; target: number | null; token: number; nextProgress: number;
    /** Break Gauge filled so far (breakable casts) */
    breakDamage: number;
    /** Opt-in LEAP_BEHIND destination was committed at takeoff; never reselect it on landing. */
    leapStarted?: boolean;
    groundCells?: Cell[];
    mainFxStarted?: boolean;
    fxCells?: Cell[];
    /** interrupt / break commitments of heroes whose skills are on the way (InterruptReservation) */
    commits?: { by: number; breakPower: number; until: number }[];
  } | null;
  /** เตรียมไว้สำหรับบอสในอนาคต (Break Gauge) — ยังไม่ใช้ */
  interruptResistance: number;
  /** โล่ดูดซับดาเมจ และเวลาที่เหลือ */
  shield: number;
  shieldTime: number;
  artifactCd?: number;
  relicHits?: number;
  jadeGuard?: { ratio: number; remaining: number };
  bellWard?: { amount: number; remaining: number };
  aegis?: { amount: number; remaining: number };
  /** runtime status effects: buffs, debuffs, DoT/HoT, stun/root/taunted (base stats are never modified) */
  buffs: ActiveBuff[];
  auraModifiers?: () => readonly import('../../core/models/combat').StatusModifiers[];
  /** battle time of the last receive-hit gauge gain (+2, internal cooldown RECEIVE_GAUGE_ICD) */
  lastGaugeHitAt: number;
  /** charge / dash / knock-back: the visual position slides fast until this time */
  dashUntil: number;
  /** Exact-duration visual motion; combat contact waits for its destination. */
  dashMotion?: { fromX: number; fromY: number; toX: number; toY: number; start: number; duration: number };
  /**
   * feet planted for an action clip (attack / skill / cast): the body does not travel until `until` — unless its
   * logical cell changes meanwhile (the skill's own movement, a knockback), which is shown at once.
   */
  plant?: { until: number; c: number; r: number; cast?: boolean; off?: boolean };
  /** speed of the walk glide last tick (cells / s) — a walk starts with a short ramp instead of at full speed */
  glideSpeed?: number;
  /** A committed action keeps its facing through the final recovery frame. */
  actionFacing?: { left: boolean; kind?: SkillKind; motion?: boolean };
  /** Identity also serves as the cancellation token for an opt-in stationary hero action. */
  skillAction?: { id: string; name: string; kind: SkillKind; interruptible: boolean };
  /** false while dead / reviving (future: untargetable phases) */
  targetable: boolean;
  /** cells — projectile collision */
  collisionRadius: number;
  elite?: boolean;
  /** fraction of the target's DEF ignored by this unit's damage (Forest Spirit 0.2) */
  defenseIgnore?: number;
  /** heavy body: hostile units can't walk through its cell (Corrupted Treant) */
  bodyBlock?: boolean;
  footprint?: UnitFootprint;
  /** summoned by this unit (skill / boss phase) */
  summonedBy?: number;
  /** hero AI use mode per slot (player / tactical override; default = the skill's useMode or AUTO) */
  skillModes: Partial<Record<SkillSlot, SkillUseMode>>;
  /** interrupt skills ignore casts below this priority (tactical setting; default LOW = any) */
  interruptMinPriority: InterruptPriority;
  /** player ordered skill 1 / 2 (manual activation, also for RESERVE / MANUAL skills) */
  skillQueued: 'skill' | 'skill2' | null;
  /** assassin dive override: battle time it ends + the unit it dove onto */
  diveUntil?: number;
  diveTargetId?: number | null;
  /** data-driven monster: runtime state (definition in MONSTERS) */
  monster?: MonsterCombatState;
}

export interface BattleConfig {
  allies: UnitSpec[];
  /** a whole hero team instead of the foes of the stage: it thinks, casts and is revived like the player's own on AUTO */
  rivals?: UnitSpec[];
  stage: StageDef;
  enemyTemplates: Record<string, EnemyTemplate>;
  seed?: number;
  /** ฝั่งเราร่ายท่าไม้ตายเองเมื่อเกจเต็ม (จำลอง/โหมดออโต้) · ศัตรูร่ายเองเสมอ */
  autoUlt?: boolean;
  /** Battle presentation: one party ultimate plays while the rest of combat waits. */
  exclusiveUltimates?: boolean;
  /** data-driven monsters (default MONSTERS) — stage enemy ids are looked up here first */
  monsters?: Record<string, MonsterDefinition>;
  /** override the stage's battle rules (tests / special modes) */
  rules?: Partial<StageBattleRules>;
}

/** stage stat tuning may only nudge monsters: difficulty must come from mechanics (HP +40%, ATK +25%, DEF +30% max) */
export const MONSTER_TUNING_LIMITS = { hp: 1.4, atk: 1.25, def: 1.3 };

/**
 * A stage asking for more than the tuning ceilings is flagged, never silently applied beyond them (the engine clamps):
 * that stage needs a mechanic / composition / hero power review, not bigger numbers. [] = within limits.
 */
export function monsterTuningReview(stage: StageDef): string[] {
  const t = stage.monsterTuning ?? {};
  const out: string[] = [];
  for (const k of ['hp', 'atk', 'def'] as const) {
    const v = t[k];
    if (v != null && v > MONSTER_TUNING_LIMITS[k] + 1e-9) out.push(`${k.toUpperCase()} ×${v} > ×${MONSTER_TUNING_LIMITS[k]}`);
  }
  return out;
}

/** difficulty-mode scale (Nightmare) on a legacy template's stats */
function scaled<T extends { hp: number; atk: number; def: number }>(s: T, d: StageDef['difficultyScale']): T {
  return d ? { ...s, hp: Math.round(s.hp * (d.hp ?? 1)), atk: Math.round(s.atk * (d.atk ?? 1)), def: Math.round(s.def * (d.def ?? 1)) } : s;
}

/** CAST_PROGRESS granularity */
const CAST_PROGRESS_STEP = 0.25;
/** hero collision radius (cells) for projectiles */
const HERO_RADIUS = 0.35;

const CAST_LOCK = 0.4;
/** hero projectiles: flight = base + per cell · sky volleys fall in a fixed time */
const PROJ_BASE = 0.1;
const PROJ_PER_CELL = 0.06;
const PROJ_SKY = 0.35;
/** fast visible slide for charges / dashes (cells per second) */
const DASH_SPEED = 14;
/** STEP 9: AI คิดเลือกเป้าทุก 0.25 วิ · เปลี่ยนเป้าแล้วล็อกอย่างน้อย 0.6 วิ (ยกเว้นเป้าตาย/โฟกัสเปลี่ยน) */
const THINK = 0.25;
const TARGET_LOCK = 0.6;
/** a unit counts as arrived in its cell when the glide is within this distance (cells) — skills wait for it */
const SETTLE_EPS = 0.05;
/**
 * a walk reaches its full speed after this long (s). The body then trails the logical step by about half a tick of
 * travel (< SETTLE_EPS at normal walking speeds): still moving when the next step arrives, yet "arrived" on time.
 */
const GLIDE_RAMP = 0.1;
/** distance (cells) the body may trail its cell before it hurries (keeps that small lag instead of closing it) */
const GLIDE_SLACK = 0.05;
/**
 * Assassin post-dive safety (encounter spec §22): after a blink the hero may stay on its dive target for the skill
 * lock + DIVE_WINDOW (one follow-up hit); more than ASSASSIN_SAFE_THREAT hostile melee threat zones on its cell
 * (without a kill in reach: target ≤ ASSASSIN_KILL_HP) end the dive and it falls back toward the allied frontline.
 * Without an active dive an assassin never walks through the enemy line for a backline target, and the AI only
 * blinks into a spot that is safe or onto a kill.
 */
export const DIVE_WINDOW = 1.5;
export const ASSASSIN_SAFE_THREAT = 1;
export const ASSASSIN_KILL_HP = 0.3;
export const ASSASSIN_ESCAPE_HP = 0.45;

/**
 * เอนจินต่อสู้อัตโนมัติบนสนาม 3 เลน x 12 (TypeScript ล้วน ไม่ผูกกับ Angular)
 * ด่านกำจัดมีหลายเวฟได้ (stage.rounds): เคลียร์แล้วทีมเดินไปจุดถัดไป ADVANCE_TIME วินาที แล้วศัตรูเวฟใหม่เกิด
 * เรียก step(dt) ซ้ำ ๆ จนกว่า result จะไม่เป็น null
 */
export class BattleEngine {
  readonly units: BattleUnit[] = [];
  readonly grid = new Grid(STACK_CAP);
  /** colliding projectiles currently flying */
  readonly projectiles: RuntimeProjectile[] = [];
  readonly fields = new FieldSystem((f, state, reason) => {
    const base = { fieldId: f.id, src: f.sourceId, at: { ...f.center }, area: f.definition.area, duration: f.definition.duration, interval: f.definition.interval };
    this.events.push(state === 'start' ? { ...base, type: 'FIELD_STARTED' }
      : { ...base, type: 'FIELD_ENDED', reason: reason ?? 'CLEARED' });
  }, (f, index) => this.events.push({ type: 'FIELD_PULSED', fieldId: f.id, src: f.sourceId,
    at: { ...f.center }, area: f.definition.area, duration: f.definition.duration, interval: f.definition.interval, index }));
  /** runs every data-driven monster (one shared state machine) */
  readonly monsterAI: MonsterController;
  /** hero skills: targeting, AI tiers, effects (data in core/data/hero-skills.ts) */
  readonly skills: SkillSystem;
  /** hero positioning: leash, threat zones, danger score, safe engagement */
  readonly positioning: Positioning;
  /** simulation metrics (decisions vs stats) */
  readonly metrics = new BattleMetrics();
  private readonly monsterDefs: Record<string, MonsterDefinition>;
  private seq = 1;
  /** เวลารวม (รวมช่วงเปลี่ยนเวฟ) */
  time = 0;
  /** เวลาที่ต่อสู้จริง (ใช้กับเวลาจำกัดของด่าน) */
  fightTime = 0;
  /** player special skill (separate button, not a hero skill): charge 0–1, fills during COMBAT only */
  readonly special: SlashTraceDefinition = BLADE_TRACE;
  specialCharge = BLADE_TRACE.startCharge;
  /** Stage / Wave / transition state machine of this battle session */
  readonly flow: StageFlow;
  readonly rules: StageBattleRules;
  private listeners: ((e: BattleEvent) => void)[] = [];

  private readonly rng: () => number;
  private readonly visualRng: () => number;
  private readonly stage: StageDef;
  private readonly templates: Record<string, EnemyTemplate>;
  private events = new EventQueue(e => this.listeners.forEach(l => l(e)));
  /** การกระทำที่รอให้ท่าถึงเฟรม hit/move ก่อน (เรียงตามเวลาที่ใส่) */
  private pending: { at: number; fn: () => void; ultimate?: number }[] = [];
  private readonly exclusiveUltimates: boolean;
  private ultimateSequence = 0;
  private solo: { id: number; key: number; end: number } | null = null;
  get ultimateActor(): number | null { return this.solo?.id ?? null; }
  private nextId = 1;
  private nextWaveAt: number;
  private reinforcementIndex = 0;
  private readonly enemyCap: number;
  /** STEP 9: เป้าโฟกัสที่ผู้เล่นเลือก (ศัตรู) — เป็นการเพิ่มลำดับความสำคัญ ไม่ใช่คำสั่งบังคับ */
  focusTargetId: number | null = null;
  /** death counter: BattleUnit.deathOrder (revive priority ties go to the earliest defeated) */
  private deathSeq = 0;
  /** ฝั่งเราร่ายท่าไม้ตายเองเมื่อเกจเต็ม (สลับได้ระหว่างสู้) */
  autoUlt: boolean;

  private readonly echoSources = new Map<string, UnitSpec>();
  private readonly rivalSources = new Map<string, UnitSpec>();

  constructor(cfg: BattleConfig) {
    this.exclusiveUltimates = !!cfg.exclusiveUltimates;
    if (cfg.stage.special?.echo) {
      const spawns = cfg.allies.map((source, i) => {
        const id = `echo_${i}`;
        this.echoSources.set(id, source);
        return { monsterId: id, formationSlot: { depth: source.pos.r, lane: source.pos.c } };
      });
      cfg = { ...cfg, stage: { ...cfg.stage, enemies: [], rounds: undefined,
        waveEvery: undefined, waves: undefined, waveDefs: [{ spawns }] } };
    }
    if (cfg.rivals) {
      const spawns = cfg.rivals.map((source, i) => {
        const id = `rival_${i}`;
        this.rivalSources.set(id, source);
        return { monsterId: id, formationSlot: { depth: source.pos.r, lane: source.pos.c } };
      });
      cfg = { ...cfg, stage: { ...cfg.stage, enemies: [], rounds: undefined, waveEvery: undefined, waves: undefined, waveDefs: [{ spawns }] } };
    }
    const seed = cfg.seed ?? Date.now();
    this.rng = createRng(seed);
    this.visualRng = createRng(seed ^ 0x9e3779b9);
    this.stage = cfg.stage;
    this.templates = cfg.enemyTemplates;
    this.autoUlt = cfg.autoUlt ?? false;
    this.monsterDefs = cfg.monsters ?? MONSTERS;
    this.monsterAI = new MonsterController(this.combatContext(), this.monsterDefs, MONSTER_SKILLS);
    this.skills = new SkillSystem(this.skillHost());
    this.positioning = new Positioning({
      grid: this.grid,
      units: this.units,
      isValidTarget: (u, t) => this.isValidTarget(u, t),
      anchorOf: u => this.anchorOf(u),
      bodyBlocked: u => this.bodyBlocked(u),
      attackRangeOf: t => (t.monster ? this.monsterDefs[t.monster.definitionId]?.stats.attackRange ?? t.range : t.range),
    });
    this.nextWaveAt = cfg.stage.waveEvery ?? Infinity;
    this.enemyCap = cfg.stage.enemies.length;
    this.rules = { ...resolveRules(cfg.stage), ...(cfg.rules ?? {}) };
    this.flow = new StageFlow(this.stageHost(), cfg.stage, this.rules);

    for (const spec of cfg.allies) {
      const u = this.addUnit(PLAYER_TEAM, spec);
      if (u) this.flow.assignPlayer(u, spec.pos.r, spec.pos.c);
    }
    this.flow.spawnWave(0, false);
  }

  /** the cell a hero belongs to in the formation of its team */
  private anchorOf(u: BattleUnit): Cell | null {
    return isPlayerUnit(u) ? this.flow?.formation.localAnchorOf(u.id) ?? null : u.rival ? this.flow?.enemyFormation.localAnchorOf(u.id) ?? null : null;
  }

  // ---------------------------------------------------------------- stage API

  get phase(): BattlePhase {
    return this.flow.phase;
  }
  /** current wave (0-based) / number of waves */
  get waveIndex(): number {
    return this.flow.waveIndex;
  }
  get totalWaves(): number {
    return this.flow.totalWaves;
  }
  get formation(): FormationRuntime {
    return this.flow.formation;
  }
  /** world x of the camera (left edge of the encounter window) */
  get cameraX(): number {
    return this.flow.cameraX;
  }
  get result(): BattleResult | null {
    return this.flow.outcome;
  }
  /** the stage's time limit (s of combat) */
  get timeLimit(): number {
    return this.stage.timeLimit;
  }

  get stageResult(): StageResult | null {
    return this.flow.stageResult;
  }
  /** a wave transition is running (no combat) */
  get inTransition(): boolean {
    const p = this.flow.phase;
    return p === BattlePhase.WAVE_CLEAR || p === BattlePhase.ADVANCING || p === BattlePhase.REGROUPING || p === BattlePhase.NEXT_WAVE_READY || p === BattlePhase.WAVE_START;
  }

  /** generic resurrection command (skills, items, shrines, events …) */
  reviveHero(cmd: ReviveHeroCommand): ReviveResult {
    const r = this.flow.revive(cmd);
    if (r.ok) {
      this.metrics.revives++;
      this.metrics.unit(cmd.unitId).revives++;
    }
    return r;
  }

  getAllPartyHeroes(): BattleUnit[] {
    return getAllPartyHeroes(this.units);
  }
  getAliveHeroes(): BattleUnit[] {
    return getAliveHeroes(this.units);
  }
  getDeadVisibleHeroes(): BattleUnit[] {
    return getDeadVisibleHeroes(this.units);
  }
  getDeadHiddenHeroes(): BattleUnit[] {
    return getDeadHiddenHeroes(this.units);
  }
  getActiveBattlefieldHeroes(): BattleUnit[] {
    return getActiveBattlefieldHeroes(this.units);
  }

  /** subscribe to every event as it happens (UI / audio / camera / quests / analytics); returns unsubscribe */
  subscribe(listener: (e: BattleEvent) => void): () => void {
    this.listeners.push(listener);
    return () => (this.listeners = this.listeners.filter(l => l !== listener));
  }

  /** ดึงเหตุการณ์ที่เกิดขึ้นตั้งแต่ครั้งก่อน (ใช้ทำแอนิเมชัน) */
  drainEvents(): BattleEvent[] {
    return this.events.drain();
  }

  alive(side: Side): BattleUnit[] {
    return this.units.filter(u => u.alive && u.side === side);
  }

  /** ฮีโร่ของเราที่ล้มในการต่อสู้นี้ (ยังตายอยู่) */
  fallenHeroUids(): number[] {
    return this.units.filter(u => isPlayerUnit(u) && !u.alive && u.life !== 'REVIVING' && u.heroUid != null).map(u => u.heroUid!);
  }

  private released = false;
  get disposed(): boolean { return this.released; }

  /** Release a finished/replaced session after its result presentation; never persist runtime enemies. */
  dispose(): void {
    if (this.released) return;
    this.released = true;
    this.listeners = [];
    this.pending = [];
    this.grid.clearReservations();
    this.solo = null;
    this.fields.clear();
    this.skills.dispose();
    this.projectiles.length = 0;
    for (const u of this.units) this.grid.remove(u.id, u.pos);
    this.units.length = 0;
    this.echoSources.clear();
    this.rivalSources.clear();
    this.statusVariants.clear();
    this.events.drain();
  }

  step(dt: number): void {
    if (this.released || this.result) return;
    if (this.solo) { this.stepUltimate(dt); return; }
    this.time += dt;
    this.flow.update(dt);
    if (this.flow.stageResult) this.flow.stageResult.battleDuration = this.time;
  }

  /** Only this committed action advances. Timers, fields, enemy bolts and stage time stand still. */
  private stepUltimate(dt: number): void {
    const solo = this.solo!;
    const u = this.units.find(x => x.id === solo.id);
    if (!u?.alive) { this.solo = null; return; }
    this.time += dt;
    for (const p of this.pending) if (p.ultimate !== solo.key) p.at += dt;
    // Absolute deadlines must retain their remaining time while the shared action clock advances.
    for (const v of this.units) {
      v.lockUntil += dt;
      v.lastGaugeHitAt += dt;
      if (v.lastUntargetableAt != null) v.lastUntargetableAt += dt;
      if (v.diveUntil != null) v.diveUntil += dt;
      for (const c of v.casting?.commits ?? []) c.until += dt;
      if (v.monster) v.monster.targetLockUntil += dt;
      if (v.id === solo.id) continue;
      v.dashUntil += dt;
      if (v.dashMotion) v.dashMotion.start += dt;
      if (v.plant) v.plant.until += dt;
    }
    u.castLock = Math.max(0, u.castLock - dt);
    this.runPending(solo.key);
    this.glide(dt, solo.id);
    // Delayed ultimate hits/projectiles finish too; persistent fields/buffs resume with normal combat.
    if (!u.alive || (this.time >= solo.end - 1e-9 && !this.pending.some(p => p.ultimate === solo.key))) this.solo = null;
  }

  /** one COMBAT tick: pending hits, projectiles, every unit's timers + AI, reinforcements, glide */
  private combatStep(dt: number): void {
    this.fields.tick(dt);
    this.runPending();
    this.updateProjectiles(dt);
    this.fightTime += dt;
    this.specialCharge = Math.min(1, this.specialCharge + dt / this.special.chargeTime);
    // all units act; wave clear / wipe is evaluated by the flow after the whole tick (no update-order effects)
    for (const u of this.units) {
      if (!u.alive) continue;
      this.updateUnit(u, dt);
      if (this.solo) break;
    }
    this.sampleMetrics(dt);
    if (this.stage.mode === 'survive' && this.fightTime >= this.nextWaveAt) {
      this.nextWaveAt += this.stage.waveEvery!;
      this.spawnReinforcements();
    }
    this.glide(dt, this.solo?.id);
  }

  /** per-tick metrics: Focus uptime, distance from the formation anchors */
  private sampleMetrics(dt: number): void {
    const m = this.metrics;
    const heroes = this.units.filter(u => isPlayerUnit(u) && u.alive);
    for (const h of heroes) {
      const a = this.flow.formation.localAnchorOf(h.id);
      if (a) {
        m.anchorDistanceSum += distance(h.pos, a);
        m.anchorSamples++;
      }
    }
    if (this.focusTargetId != null && heroes.length) {
      m.focusTime += dt;
      m.focusHeroTime += dt * heroes.length;
      m.focusOnTargetHeroTime += dt * heroes.filter(h => h.targetId === this.focusTargetId).length;
    }
    for (const x of this.units) if (x.alive && hasFlag(x, 'untargetable')) x.lastUntargetableAt = this.time;
    for (const b of this.units) {
      if (!b.boss || !b.alive) continue;
      for (const st of b.buffs) if (st.def.buff) m.bossStatusTime[st.def.id] = (m.bossStatusTime[st.def.id] ?? 0) + dt;
    }
  }

  /** roots, stuns and active clips never cause a new approach: the body holds its stance */
  private stanceHeld(u: BattleUnit): boolean {
    return hasFlag(u, 'root') || hasFlag(u, 'stun') || !!u.casting || u.castLock > 0 || u.monster?.state === 'ATTACKING';
  }

  /** the melee foe a unit closes in on: its current target while that is valid and in (logical) reach */
  private engagedFoe(u: BattleUnit, target?: BattleUnit): BattleUnit | undefined {
    if (!isMeleeRange(u.range)) return undefined;
    const t = target ?? this.units.find(t => t.id === u.targetId);
    return t && this.isValidTarget(u, t) && unitDistance(u, t) <= u.range ? t : undefined;
  }

  /** Fractional close-combat stance; roots/stuns and active clips never cause a new approach. */
  private glideTargetY(u: BattleUnit): number {
    if (!isMeleeRange(u.range)) return u.pos.r;
    if (this.stanceHeld(u)) return u.y;
    const t = this.engagedFoe(u);
    return t ? meleeStandY(u, t) : u.pos.r;
  }

  /**
   * Melee step-in in x (meleeStanceOffset): toward the engaged foe, held between foes while the unit keeps its cell.
   * `target` = the foe of the swing about to start (prepareMeleeAttack); default = the unit's current target.
   */
  private glideTargetX(u: BattleUnit, target?: BattleUnit): number {
    const centre = this.flow.formation.originPosition + u.pos.c;
    if (!isMeleeRange(u.range) || u.footprint) return centre;
    const s = u.stance, here = !!s && s.c === u.pos.c && s.r === u.pos.r;
    // held while it stands in a stance of this cell: freeze where it is (a walk into a new cell still finishes as before)
    if (this.stanceHeld(u)) return here && Math.abs(u.x - centre) <= MELEE_STANCE_SLACK + SETTLE_EPS ? u.x : centre;
    const t = this.engagedFoe(u, target);
    if (t) {
      const x = meleeStanceOffset(u, t, isPlayerUnit(u) ? -1 : 1);
      if (!target) u.stance = { c: u.pos.c, r: u.pos.r, x };
      return centre + x;
    }
    return here ? centre + s!.x : centre;
  }

  /** still travelling into its logical cell / stance (not a dash, which is part of a skill clip) */
  private gliding(u: BattleUnit): boolean {
    if (u.dashMotion) return false;
    const centre = this.flow.formation.originPosition + u.pos.c, tx = this.glideTargetX(u);
    // between its cell centre and its stance counts as arrived: a re-target never holds a ready skill back
    const lo = Math.min(centre, tx), hi = Math.max(centre, tx);
    const dx = u.x < lo ? lo - u.x : u.x > hi ? u.x - hi : 0;
    return Math.hypot(dx, this.glideTargetY(u) - u.y) > SETTLE_EPS;
  }

  /**
   * An action clip starts: the feet stay where they are for `seconds` (walk → stop → act → walk).
   * Presentation only — the logic is never held: a unit may take its next step once the hit of a basic attack is out
   * (as before); that step frees the body (walkStep) and the view drops the recovery frames for the walk cycle.
   * Forced / skill movement (charge, blink, knockback) changes the logical cell and is shown at once.
   */
  private plantFor(u: BattleUnit, seconds: number): void {
    u.plant = { until: this.time + seconds, c: u.pos.c, r: u.pos.r };
    u.glideSpeed = 0;
  }

  /** one voluntary step on the grid (walking) — ends the stand of a clip that is past its hit */
  private walkStep(u: BattleUnit, cell: Cell): void {
    const st = u.stance, dir = Math.sign(cell.c - u.pos.c);
    u.stanceLead = st && st.c === u.pos.c && st.r === u.pos.r ? Math.max(0, st.x * dir) : 0;
    this.grid.move(u.id, u.pos, cell);
    u.pos = cell;
    if (u.plant && !u.plant.cast) delete u.plant;
    this.events.push({ type: 'move', src: u.id });
  }

  /** feet planted by an action clip / a cast in progress (see `plantFor`) */
  private planted(u: BattleUnit): boolean {
    let p = u.plant;
    if (p && (p.cast ? !u.casting : this.time >= p.until - 1e-9)) p = u.plant = undefined;
    // a cast bar (hero channel / monster cast): stand still where the cast began, for as long as it runs
    if (!p && u.casting) p = u.plant = { until: Infinity, c: u.pos.c, r: u.pos.r, cast: true };
    if (!p) return false;
    if (u.pos.c !== p.c || u.pos.r !== p.r) p.off = true;
    return !p.off;
  }

  /** Plant the feet at the approached stance before an ordinary melee windup. No grid move or extra reach. */
  private prepareMeleeAttack(u:BattleUnit,target:BattleUnit):boolean {
    if(u.dashMotion)return false;
    // stepped in toward this foe first (glideTargetX): the swing never starts a full cell away
    const tx=this.glideTargetX(u,target);
    if(Math.abs(tx-u.x)>SETTLE_EPS)return false;
    // Remove the tiny sampling remainder, so glide() cannot move the body after attack has been emitted.
    // Vertical contact already defines a valid stop. Do not chase a moving opponent's new stance after contact.
    u.x=tx;
    return inBasicAttackRange(u,target,u.range);
  }

  /** Physical positions follow cell/stance destinations continuously; melee contact uses these same positions. */
  private glide(dt: number, only?: number): void {
    const origin = this.flow.formation.originPosition;
    const ys = new Map(this.units.map(u => [u.id, this.glideTargetY(u)]));
    const xs = new Map(this.units.map(u => [u.id, this.glideTargetX(u)]));
    for (const u of this.units) {
      if (only != null && u.id !== only) continue;
      // dead units stop where they fell (movement cancelled)
      if (!u.visible || (u.life !== 'ALIVE' && u.life !== 'REVIVING')) continue;
      if (u.dashMotion) {
        const m = u.dashMotion, t = Math.min(1, Math.max(0, (this.time - m.start) / m.duration));
        u.x = m.fromX + (m.toX - m.fromX) * t; u.y = m.fromY + (m.toY - m.fromY) * t;
        if (t >= 1) delete u.dashMotion;
        u.glideSpeed = 0;
        continue;
      }
      // an action clip is playing: the body stands still (no sliding attack / skill)
      if (this.planted(u)) { u.glideSpeed = 0; continue; }
      const tx = xs.get(u.id)!;
      const ty = ys.get(u.id)!;
      const d = Math.hypot(tx - u.x, ty - u.y);
      if (d < 1e-4) { u.glideSpeed = 0; u.stanceLead = 0; continue; }
      // Cruise at the unit's real step cadence (one cell per step, steps are counted in whole ticks). A walk ramps up
      // over GLIDE_RAMP, so the body trails the logical step a little and is still travelling when the next step
      // arrives — one steady speed across cell borders instead of stop-and-go. Further behind than GLIDE_SLACK
      // (diagonals, knock-backs) → catches up proportionally. A unit that never walks is pushed at 1 cell / s.
      const base = u.moveSpeed > 0 ? walkCadence(effectiveMoveSpeed(u), dt) : 1;
      // a melee step-in (glideTargetX) is covered in the time the walk into the cell centre took: no later swing
      const lean = Math.abs(tx - (origin + u.pos.c));
      // … and a walk that starts ahead, out of the stance of its previous cell, is slower by that head start
      const pace = Math.max(0.5, 1 + lean - (u.stanceLead ?? 0));
      const speed = Math.min(base * Math.max(pace, d - GLIDE_SLACK), (u.glideSpeed ?? 0) + (base * dt) / GLIDE_RAMP);
      u.glideSpeed = speed;
      let step = Math.min(d, speed * dt);
      // walk speeds are whole steps per tick count, so a plain walk lands on the cell centre exactly; a stance / head start
      // breaks that — land on it rather than leave a sliver for the swing to snap away
      if ((lean > 0 || u.stanceLead) && d - step < SETTLE_EPS) step = d;
      u.x += ((tx - u.x) / d) * step;
      u.y += ((ty - u.y) / d) * step;
    }
  }

  /** the StageHost the flow drives (the flow never runs AI; the engine never decides phases) */
  private stageHost(): StageHost {
    const self = this;
    return {
      units: this.units,
      grid: this.grid,
      get fightTime() {
        return self.fightTime;
      },
      emit: e => self.events.push(e),
      spawnEnemy: (id, cell) => {
        const u = self.spawnEnemy(id, cell);
        if (u && self.flow && self.flow.phase !== BattlePhase.PREPARATION) self.events.push({ type: 'spawn', dst: u.id });
        return u;
      },
      combatStep: dt => self.combatStep(dt),
      actionInProgress: () => self.solo != null,
      tickTimers: (u, dt, cooldowns, statuses) => self.tickTimers(u, dt, cooldowns, statuses, true),
      runPending: () => self.runPending(),
      quiesce: reason => self.quiesce(reason),
      heal: (u, amount) => self.heal(u, amount),
      applyStageStatus: (u, status) => self.applyStatus(u, status, u),
      tagsOf: u => (u.monster ? (self.monsterDefs[u.monster.definitionId]?.tags ?? []) : []),
      definitionOf: u => u.monster?.definitionId,
    };
  }

  /** drop everything in flight: pending hits, projectiles, casts, focus */
  private quiesce(reason: 'advance' | 'end'): void {
    this.pending = [];
    this.grid.clearReservations();
    this.projectiles.length = 0;
    this.fields.clear();
    for (const u of this.units) {
      if (u.casting) this.cancelCast(u, 'end');
      for (const slot of u.castSkills) delete slot.followTargetId;
      if (u.dashMotion || u.actionFacing?.motion) this.events.push({ type: 'animEvent', src: u.id, kind: u.actionFacing?.kind, event: 'DASH_END', name: 'DASH_CANCELLED' });
      delete u.skillAction;
      delete u.dashMotion;
      delete u.stance;
      delete u.stanceLead;
      delete u.actionFacing;
      delete u.plant; // feet held for a clip that no longer plays
      u.castLock = 0;
    }
    this.clearFocus(reason);
  }

  /** mana (ultimate gauge) only grows in COMBAT unless the stage rules say otherwise */
  private gainMana(u: BattleUnit, amount: number): void {
    if (u.echo || u.maxMana <= 0) return;
    if (this.flow.phase !== BattlePhase.COMBAT && !this.rules.ultimateGaugeGenerationDuringTransition) return;
    u.mana = Math.min(u.maxMana, u.mana + amount);
  }

  /** รันจนจบโดยไม่แสดงผล (ใช้จำลอง/ปรับสมดุล) */
  run(dt = 0.05, maxTime = 300): BattleResult {
    while (!this.result && this.time < maxTime) this.step(dt);
    return this.result ?? 'timeout';
  }

  /** ทำสิ่งที่ถึงเวลาแล้ว (ดาเมจตรงเฟรม hit, วาร์ปตรงเฟรม move) */
  private runPending(ultimate?: number): void {
    if (!this.pending.length) return;
    const due = this.pending.filter(p => p.at <= this.time + 1e-9 && (ultimate == null || p.ultimate === ultimate));
    if (!due.length) return;
    const done = new Set(due);
    this.pending = this.pending.filter(p => !done.has(p));
    for (const p of due) p.fn();
  }

  /** รอ `delay` วินาทีแล้วค่อยทำ (ยกเลิกถ้าผู้ใช้ล้มไปก่อน) */
  later(delay: number, u: BattleUnit, fn: () => void): void {
    const run = () => {
      if (u.alive) fn();
    };
    if (delay <= 0) run();
    else this.pending.push({ at: this.time + delay, fn: run, ultimate: this.solo?.id === u.id ? this.solo.key : undefined });
  }

  /** (unused helper kept for reference) เป้าเดิมถ้ายังอยู่ ไม่งั้นศัตรูที่ใกล้ที่สุดในระยะ */
  private liveTarget(u: BattleUnit, t: BattleUnit): BattleUnit | null {
    if (t.alive) return t;
    return (
      this.alive(foeSideOf(u.side))
        .filter(f => unitDistance(f, u) <= u.range + 1)
        .sort((a, b) => unitDistance(a, u) - unitDistance(b, u) || a.id - b.id)[0] ?? null
    );
  }

  // ---------------------------------------------------------------- setup

  private addUnit(side: Side, spec: UnitSpec, boardPos?: Cell): BattleUnit | null {
    let pos = boardPos ?? toBoard(side, spec.pos);
    if (!this.grid.isFree(pos)) {
      const alt = this.freeCellOnSide(side, spec.cls);
      if (!alt) return null;
      pos = alt;
    }
    const duel = this.stage.special?.duel, s = duel ? { ...spec.stats, hp: Math.round(spec.stats.hp * duel.hp) } : spec.stats;
    const u: BattleUnit = {
      id: this.nextId++,
      side,
      name: spec.name,
      cls: spec.cls,
      star: spec.star,
      level: spec.level,
      sprite: spec.sprite,
      boss: spec.boss,
      heroUid: spec.heroUid,
      heroId: spec.heroId,
      mods: spec.mods,
      kit: spec.skillRanks ? rankedKit(spec.heroId, spec.cls, spec.skillRanks) : undefined,
      pos,
      x: (this.flow?.formation.originPosition ?? 0) + pos.c,
      y: pos.r,
      wave: side === PLAYER_TEAM ? -1 : this.flow?.waveIndex ?? 0,
      required: true,
      life: 'ALIVE',
      activity: 'IDLE',
      visible: true,
      diedOnWave: null,
      revivedCount: 0,
      reviveTimer: 0,
      maxHp: s.hp,
      hp: s.hp,
      atk: s.atk,
      def: s.def,
      atkSpeed: s.atkSpeed,
      moveSpeed: s.moveSpeed,
      range: s.range,
      maxMana: s.maxMana,
      mana: Math.min(s.maxMana, (spec.mods?.startGauge ?? 0) + (duel?.gauge ?? 0)),
      alive: true,
      targetId: null,
      atkCd: this.rng() * 0.3,
      moveCd: 0,
      castLock: 0,
      // skills start at 50% of their cooldown
      cd1: (rankedKit(spec.heroId, spec.cls, spec.skillRanks).skill.cooldown ?? 0) * START_CD,
      cd2: (rankedKit(spec.heroId, spec.cls, spec.skillRanks).skill2.cooldown ?? 0) * START_CD,
      ultQueued: false,
      castSkills: [],
      lockUntil: 0,
      thinkCd: 0,
      intent: 'normal',
      casting: null,
      interruptResistance: 0,
      line: lineOf(spec.pos.r),
      shield: 0,
      shieldTime: 0,
      buffs: [],
      lastGaugeHitAt: -Infinity,
      dashUntil: 0,
      targetable: true,
      collisionRadius: HERO_RADIUS,
      skillModes: {},
      interruptMinPriority: 'LOW',
      skillQueued: null,
    };
    u.auraModifiers = () => this.fields.modifiersAt(u);
    this.grid.place(u.id, pos);
    this.units.push(u);
    return u;
  }

  private spawnEnemy(enemyId: string, local?: Cell): BattleUnit | null {
    const rival = this.rivalSources.get(enemyId);
    if (rival) {
      const unit = this.addUnit('enemy', { ...rival, heroUid: undefined });
      if (unit) unit.rival = true;
      return unit;
    }
    const source = this.echoSources.get(enemyId), profile = this.stage.special?.echo;
    if (source && profile) {
      const unit = this.addUnit('enemy', echoSpec(source, profile));
      if (unit) {
        unit.echo = profile;
        unit.kit = echoKit(source, profile);
        unit.cd1 = (unit.kit.skill.cooldown ?? 0) * START_CD;
        unit.cd2 = (unit.kit.skill2.cooldown ?? 0) * START_CD;
      }
      return unit;
    }
    const m = this.monsterDefs[enemyId];
    if (m) return this.spawnMonster(m, local);
    const t = this.templates[enemyId];
    if (!t) throw new Error(`Unknown enemy: ${enemyId}`);
    const pos = local ?? { r: SIDE_DEPTH - 1, c: Math.floor(this.rng() * LANES) };
    const u = this.addUnit('enemy', {
      name: t.name,
      cls: t.cls,
      boss: t.boss,
      sprite: t.sprite,
      stats: scaled(enemyStats(t, this.stage), this.stage.difficultyScale),
      pos,
    });
    if (u) {
      u.interruptResistance = t.interruptResistance ?? 0;
      u.castSkills = (t.castSkills ?? [])
        .map(id => ENEMY_SKILLS[id])
        .filter(Boolean)
        .map(def => ({ def, cd: def.cooldown * ENEMY_SKILL_START_CD }));
    }
    return u;
  }

  /** Spawn a data-driven monster: stats/skills from its definition, runtime state separate */
  private spawnMonster(def: MonsterDefinition, local?: Cell, boardPos?: Cell): BattleUnit | null {
    const pos = local ?? { r: SIDE_DEPTH - 1, c: Math.floor(this.rng() * LANES) };
    const t = this.stage.monsterTuning ?? {};
    const clamp = (v: number | undefined, max: number) => Math.min(max, Math.max(1, v ?? 1));
    const kHp = clamp(t.hp, MONSTER_TUNING_LIMITS.hp);
    const kAtk = clamp(t.atk, MONSTER_TUNING_LIMITS.atk);
    const kDef = clamp(t.def, MONSTER_TUNING_LIMITS.def);
    const d = this.stage.difficultyScale ?? {};
    const st = def.stats;
    const u = this.addUnit('enemy', {
      name: def.name,
      cls: def.displayClass,
      boss: isBossRank(def.rank),
      sprite: def.animation.sheet,
      stats: {
        hp: Math.round(st.maxHp * kHp * (d.hp ?? 1)),
        atk: Math.round(st.attack * kAtk * (d.atk ?? 1)),
        def: Math.round(st.defense * kDef * (d.def ?? 1)),
        atkSpeed: 1 / st.attackCooldown,
        moveSpeed: st.moveSpeed,
        range: st.attackRange,
        maxMana: 0,
      },
      pos,
    }, boardPos);
    if (!u) return null;
    u.elite = def.rank === 'ELITE';
    u.collisionRadius = st.collisionRadius;
    u.defenseIgnore = st.defenseIgnore;
    u.bodyBlock = st.bodyBlock;
    u.footprint = st.footprint;
    u.moveCd = 0;
    // first cast: firstCastDelay (default cooldown × 0.5) ± initialDelayRandom (casters of one kind don't sync)
    u.castSkills = def.skills
      .map(id => MONSTER_SKILLS[id])
      .filter(Boolean)
      .map(sk => ({
        def: sk,
        cd: Math.max(0, (sk.firstCastDelay ?? sk.cooldown * ENEMY_SKILL_START_CD) + (sk.initialDelayRandom ? (this.rng() * 2 - 1) * sk.initialDelayRandom : 0)),
      }));
    u.monster = MonsterController.createState(u.id, def);
    if (this.stage.special?.twinSeals && u.boss) this.sealCaster ??= u;
    if (u.boss && this.metrics.bossSpawnedAt == null) this.metrics.bossSpawnedAt = this.time;
    return u;
  }

  /** survive mode: explicitly configured reinforcements (part of the current wave) */
  private spawnReinforcements(): void {
    const pool = this.stage.waves ?? this.stage.enemies.map(e => e.enemy);
    let need = this.enemyCap - this.alive('enemy').length;
    while (need-- > 0) {
      const u = this.spawnEnemy(pool[this.reinforcementIndex++ % pool.length]);
      if (u) this.events.push({ type: 'spawn', dst: u.id });
    }
  }

  /** หาช่องว่างในครึ่งกระดานของฝั่งนั้น แถวหน้าก่อนสำหรับสายประชิด แถวหลังก่อนสำหรับสายระยะไกล */
  private freeCellOnSide(side: Side, cls: HeroClass): Cell | null {
    const depth = Array.from({ length: SIDE_DEPTH }, (_, i) => i);
    const rows = cls === 'tank' || cls === 'fighter' || cls === 'assassin' ? depth : depth.reverse();
    const cols = [1, 0, 2];
    for (const r of rows) {
      for (const c of cols) {
        const cell = toBoard(side, { r, c });
        if (this.grid.isFree(cell)) return cell;
      }
    }
    return null;
  }

  // ---------------------------------------------------------------- per-unit logic

  /**
   * Timers of one unit. `cooldowns` = skill / attack cooldowns, `statuses` = buffs, debuffs, shields, poison …
   * During wave transitions the flow calls this with the stage rules' flags (battle time keeps running).
   */
  private tickTimers(u: BattleUnit, dt: number, cooldowns: boolean, statuses: boolean, transition = false): void {
    if (cooldowns) {
      if (u.artifactCd) u.artifactCd = Math.max(0, u.artifactCd - dt);
      u.atkCd -= dt;
      u.moveCd -= dt;
      // คูลดาวน์ติดลบได้ = สกิลพร้อมมานานแค่ไหนแล้ว (ใช้ตัดสินว่ารอ AoE นานเกินไปหรือยัง)
      u.cd1 = Math.max(-10, u.cd1 - dt);
      u.cd2 = Math.max(-10, u.cd2 - dt);
      if (u.thinkCd > 0) u.thinkCd -= dt;
      for (const cs of u.castSkills) if (cs.cd > 0) cs.cd -= dt;
    }
    if (transition && u.castLock > 0) u.castLock = Math.max(0, u.castLock - dt);
    if (!statuses) return;
    if (u.shieldTime > 0 && (u.shieldTime -= dt) <= 0) u.shield = (u.aegis?.amount ?? 0) + (u.bellWard?.amount ?? 0);
    if (u.jadeGuard && (u.jadeGuard.remaining -= dt) <= 0) u.jadeGuard = undefined;
    if (u.bellWard && (u.bellWard.remaining -= dt) <= 0) {
      u.shield = Math.max(0, u.shield - u.bellWard.amount);
      u.bellWard = undefined;
    }
    if (u.aegis && (u.aegis.remaining -= dt) <= 0) {
      u.shield = Math.max(0, u.shield - u.aegis.amount);
      u.aegis = undefined;
    }
    const st = tickStatuses(u, dt, transition);
    for (const t of st.ticks) {
      if (!u.alive) break;
      // DoT (poison): direct damage from the source's ATK snapshot · HoT: heal
      if (t.kind === 'DAMAGE') {
        // an untargetable unit (mist form, boss seal) can't be hurt — its DoTs keep running but deal nothing
        // equipment Bleed Guard: bleed ticks × (1 − bleedReduction)
        const bleedCut = t.buff.def.id === 'bleed' ? (u.mods?.bleedReduction ?? 0) : 0;
        if (bleedCut > 0) this.metrics.gearProcs['bleedReduced'] = (this.metrics.gearProcs['bleedReduced'] ?? 0) + 1;
        if (!hasFlag(u, 'untargetable')) {
          this.applyDamage(u, Math.max(1, Math.round(t.amount * (1 - bleedCut))), false, true, undefined,
            { kind: 'dot', name: t.buff.def.name });
        }
      }
      else this.heal(u, t.amount, this.units.find(x => x.id === t.buff.sourceId));
    }
    for (const b of st.expired) this.events.push({ type: 'buffEnd', dst: u.id, buff: b.def.id });
  }

  private updateUnit(u: BattleUnit, dt: number): void {
    this.tickTimers(u, dt, true, true);
    if (!u.alive) return;
    // data-driven monsters: shared state machine (targeting / movement / attack / cast from their definition)
    if (u.monster) {
      if (this.sealCaster && u.boss && u !== this.sealCaster) return;
      // sealed boss (Dark Mist Dominion): untargetable, pulses until its adds are dead — no other action
      if (u.monster.seal) return this.updateSeal(u, dt);
      this.monsterAI.update(u, dt);
      return;
    }
    // กำลังร่าย (CASTING): ยืนนิ่งจนร่ายเสร็จ หรือถูกตัด
    if (u.casting) {
      this.updateCast(u, dt);
      return;
    }
    if (u.castLock > 0) {
      u.castLock -= dt;
      return;
    }

    // stunned: no actions and no movement (timers keep running)
    if (hasFlag(u, 'stun')) return;

    // legacy token enemies with cast skills (floors 4–10): start a cast when ready
    if (u.castSkills.length && this.tryStartCast(u)) return;

    const current = this.acquireTarget(u);
    // healers show ✚ while someone needs healing (their basic action is a Heal Bolt then)
    if (playsHero(u) && this.skills.healBoltTarget(u)) u.intent = 'heal';

    // SILENCE (Arcane Seal): no skills / ultimates — basic attacks and movement only
    const silenced = hasFlag(u, 'silence');
    // SETTLE BEFORE CASTING: a skill / ultimate that is ready while the body is still gliding into its cell waits until
    // it has arrived (no new step is taken meanwhile) — the clip never plays while the unit slides across the ground.
    // Interrupts are exempt: a cast bar won't wait (and interrupt reservations between heroes depend on reacting now)
    const settling = this.gliding(u);
    // player-ordered skill (any mode): fire at the skill's own target rules
    if (!silenced && u.skillQueued && (u.skillQueued === 'skill' ? u.cd1 : u.cd2) <= 0) {
      const slot = u.skillQueued;
      const s = this.skills.kit(u)[slot];
      const t = this.skills.pickTarget(u, s, current);
      if (t && settling) return;
      if (t) {
        u.skillQueued = null;
        this.skills.use(u, slot, s, t);
        u.atkCd = Math.max(u.atkCd, 0) + 1 / (u.atkSpeed * modifier(u, 'attackSpeedMultiplier'));
        return;
      }
    }

    // ultimate: full gauge + (player tap / AUTO per UltimateUseMode / enemy) → fires once a suitable target exists
    const ultMode = this.skills.mode(u, 'ult');
    const autoOk = this.autoUlt && ultMode !== 'MANUAL' && (ultMode !== 'RESERVE' || this.skills.reserveUltReady(u));
    const wantsUlt = !u.echo && (u.ultQueued || !isPlayerUnit(u) || autoOk);
    if (!silenced && u.mana >= u.maxMana && wantsUlt && settling
      && this.skills.chooseUltimate(u, this.units.find(x => x.id === u.targetId) ?? null, u.ultQueued)) return;
    if (!silenced && u.mana >= u.maxMana && wantsUlt && this.tryUltimate(u, u.ultQueued)) {
      u.ultQueued = false;
      return;
    }

    const aspd = u.atkSpeed * modifier(u, 'attackSpeedMultiplier');
    // player assassin, no dive, badly hurt inside several threat zones: step out of the pile instead of trading
    if (this.assassinEscape(u)) return;
    // interrupt opportunity: react right away (a cast bar won't wait for the attack timer)
    const intr = silenced ? null : this.skills.chooseInterrupt(u, current);
    if (intr) {
      u.intent = 'interrupt';
      u.lockUntil = this.time + TARGET_LOCK;
      this.skills.use(u, intr.slot, intr.skill, intr.target);
      u.atkCd = Math.max(u.atkCd, 0) + 1 / aspd;
      return;
    }
    // an interruptible cast just out of reach of a ready interrupt: walk into range first
    const chase = playsHero(u) ? this.skills.interruptChase(u) : null;
    if (chase) u.intent = 'interrupt';
    if (u.atkCd <= 0 && !chase) {
      // skill AI tiers: emergency → interrupt → heal → high value → normal (SkillSystem), else the basic action
      const pick = silenced ? null : this.skills.chooseSkill(u, current);
      if (pick && settling) return;
      if (pick) {
        // an interrupt skill spent on damage (AUTO fallback) is not an interrupt: no intent / target lock for it
        const stopping = pick.tier === 'INTERRUPT' && pick.target.side !== u.side && !!pick.target.casting && canStopCast(pick.target.casting.def);
        if (stopping) u.intent = 'interrupt';
        else if (pick.tier === 'EMERGENCY' || pick.tier === 'HEAL') u.intent = 'heal';
        if (stopping) u.lockUntil = this.time + TARGET_LOCK;
        this.skills.use(u, pick.slot, pick.skill, pick.target);
        u.atkCd = Math.max(u.atkCd, 0) + 1 / aspd;
        return;
      }
      // ARRIVE BEFORE SHOOTING: a ranged basic action (shot / heal bolt) that is ready while the body still travels
      // into its cell waits there — no new step meanwhile (melee plants its feet in prepareMeleeAttack)
      if (settling && !isMeleeRange(u.range) && this.skills.basicReady(u, current)) return;
      if (this.skills.basic(u, current)) {
        u.atkCd = Math.max(u.atkCd, 0) + 1 / aspd;
        return;
      }
    }
    const goal = chase ?? current;
    // ranged heroes: safe positioning (leash, threat zones, preferred range, frontline) instead of walking to max range
    if (playsHero(u) && isRanged(u)) return this.rangedMove(u, goal, !!chase);
    if (!goal) return;
    if (!chase && unitDistance(u, goal) <= u.range) {
      // ranged: keep distance while reloading — step back once when a foe is adjacent
      if (u.range >= 3 && u.moveCd <= 0) this.kite(u, goal);
      return;
    }

    // ROOT: cannot move (may still attack / cast when a target is in range)
    if (u.moveCd <= 0 && !hasFlag(u, 'root')) {
      const blocked = this.bodyBlocked(u);
      // advance straight down the placed lane first; turn toward the target only when close (not while chasing an interrupt)
      const step =
        (chase ? null : laneStep(this.grid, u.pos, goal.pos, blocked)) ??
        nextStep(this.grid, u.pos, c => unitDistance({ pos: c }, goal) <= (chase ? this.skills.interruptReach(u) : u.range), blocked) ??
        greedyStep(this.grid, u.pos, goal.pos, blocked);
      // assassin without an active dive: never the first to make contact — no step past the allied frontline
      if (step && this.assassinHeldBack(u, step)) {
        u.moveCd = 1 / effectiveMoveSpeed(u);
        return;
      }
      if (step) this.walkStep(u, step);
      u.moveCd = 1 / effectiveMoveSpeed(u);
    }
  }

  // ---------------------------------------------------------------- target resolver (STEP 8 + 9)

  /**
   * เลือกเป้า — Target Resolver กลาง (คิดทุก THINK วิ ไม่ใช่ทุกเฟรม)
   *   1. ถูกยั่วยุ → ต้องตีแทงก์ที่ยั่วยุ (บังคับ)
   *   2. หน้าที่สำคัญของสาย (critical role): แทงก์ที่กำลังถือแนวหน้าไม่ทิ้งศัตรูที่ประชิดอยู่
   *   3. โฟกัสของผู้เล่น — เฉพาะเมื่อ canEngage() (ยิงถึง / เดินถึงโดยไม่ต้องทะลุแนวหน้าศัตรู / นักฆ่าวาร์ปข้ามได้)
   *   4. AI ปกติตามสาย (normalTarget)
   * เปลี่ยนเป้าแล้วล็อก TARGET_LOCK วิ (กันกระพริบ) ยกเว้นเป้าเดิมตาย/หายไป หรือผู้เล่นเปลี่ยนโฟกัส
   * (ฮีลฉุกเฉินของฮีลเลอร์ และโอกาสตัดการร่าย จัดการใน updateUnit ก่อนมาถึงตรงนี้)
   */
  private acquireTarget(u: BattleUnit): BattleUnit | null {
    const foes = this.alive(foeSideOf(u.side)).filter(f => f.targetable && !hasFlag(f, 'untargetable'));
    if (!foes.length) return null;

    // taunted (status from a tank): must attack that tank while it is valid
    const src = tauntSource(u);
    const taunter = src != null ? foes.find(f => f.id === src) : undefined;
    if (taunter) {
      u.targetId = taunter.id;
      u.intent = 'taunted';
      return taunter;
    }

    const current = foes.find(f => f.id === u.targetId) ?? null;
    if (current && u.thinkCd > 0) return current;
    u.thinkCd = THINK;

    const focus = isPlayerUnit(u) ? this.focusUnit() : null;
    const hold = this.holdTarget(u, foes, current);
    let pick: BattleUnit;
    let intent: Intent = 'normal';
    if (hold) {
      pick = hold;
      intent = focus && focus !== hold ? 'hold' : 'normal';
    } else if (focus && this.canEngage(u, focus, foes) && this.assassinMayTakeFocus(u, focus)) {
      // soft Focus: only when this hero can engage it safely (else keep fighting normally; Focus stays stored)
      pick = focus;
      intent = 'focus';
    } else {
      pick = this.normalTarget(u, foes, current);
      if (focus) intent = 'blocked';
    }

    // ล็อกเป้า: ยังไม่หมดเวลาล็อก + เป้าเดิมยังตีได้อยู่ → ไม่เปลี่ยน (โฟกัสใหม่รีเซ็ตล็อกให้แล้ว)
    if (current && pick !== current && this.time < u.lockUntil && unitDistance(current, u) <= u.range) {
      return current;
    }
    if (pick !== current) u.lockUntil = this.time + TARGET_LOCK;
    u.targetId = pick.id;
    u.intent = intent;
    return pick;
  }

  /** AI ปกติตามสาย (STEP 8) */
  private normalTarget(u: BattleUnit, foes: BattleUnit[], current: BattleUnit | null): BattleUnit {
    const d = (f: BattleUnit) => unitDistance(f, u);
    const inRange = foes.filter(f => d(f) <= u.range);
    if (current && (d(current) <= u.range || !inRange.length) && u.cls !== 'assassin') return current;
    const front = (f: BattleUnit) => (f.line === 'front' ? 0 : 1);
    if (u.cls === 'assassin' && playsHero(u)) return this.assassinTarget(u, foes, current);
    if (u.cls === 'assassin') {
      // นักฆ่า: แถวหลังก่อน ฮีลเลอร์ > นักเวท > นักธนู > เลือดน้อย
      const order: Partial<Record<HeroClass, number>> = { healer: 0, mage: 1, archer: 2 };
      const backs = foes.filter(f => f.line === 'back');
      const pool = backs.length ? backs : foes;
      if (current && pool.includes(current)) return current;
      return [...pool].sort((a, b) => (order[a.cls] ?? 3) - (order[b.cls] ?? 3) || a.hp / a.maxHp - b.hp / b.maxHp || d(a) - d(b))[0];
    }
    if (u.range >= 3) {
      // สายระยะไกล: ในระยะยิง นักเวท > นักธนู > เลือดน้อย > ใกล้ · ไม่มีในระยะ → ใกล้สุด
      const order: Partial<Record<HeroClass, number>> = { mage: 0, archer: 1 };
      if (inRange.length) {
        // a treasure carrier running for the edge is shot first (TREASURE CHASE) — only while it flees
        const rank = (f: BattleUnit) => (f.monster?.fleeing ? -1 : (order[f.cls] ?? 2));
        return [...inRange].sort((a, b) => rank(a) - rank(b) || a.hp / a.maxHp - b.hp / b.maxHp || d(a) - d(b))[0];
      }
      if (playsHero(u)) {
        // nothing in range: the enemy with the safest firing position inside the leash (nearest as a tie-break)
        const scored = foes
          .map(f => ({ f, spot: this.positioning.firingCell(u, f, { respectLeash: true, safeOnly: true }) }))
          .filter(x => x.spot)
          .sort((a, b) => a.spot!.danger - b.spot!.danger || d(a.f) - d(b.f));
        if (scored.length) return scored[0].f;
      }
      return [...foes].sort((a, b) => d(a) - d(b) || a.id - b.id)[0];
    }
    if (u.cls === 'tank') {
      // แทงก์: ศัตรูที่กำลังตีแถวหลังของเรา → บอส/อีลิท → ใกล้สุด
      const mine = new Set(this.alive(u.side).filter(a => a.line === 'back').map(a => a.id));
      const diving = (f: BattleUnit) => (f.targetId != null && mine.has(f.targetId) ? 0 : 1);
      const big = (f: BattleUnit) => Number(!!f.boss || !!f.elite);
      return [...foes].sort((a, b) => diving(a) - diving(b) || big(b) - big(a) || d(a) - d(b) || a.id - b.id)[0];
    }
    // สายประชิด: แถวหน้าก่อน (ในระยะถ้ามี) แล้วค่อยแถวหลัง
    const pool = inRange.length ? inRange : foes;
    return [...pool].sort((a, b) => front(a) - front(b) || d(a) - d(b) || a.id - b.id)[0];
  }

  /**
   * Player assassin (encounter spec §22): stays on its dive target during the dive window unless the landing spot is
   * unsafe without a kill in reach; otherwise hits what it can reach now (back row first) and never walks through the
   * enemy line — with nothing in reach it rejoins the fight at the allied frontline (the enemy nearest our heroes).
   */
  private assassinTarget(u: BattleUnit, foes: BattleUnit[], current: BattleUnit | null): BattleUnit {
    const d = (f: BattleUnit) => unitDistance(f, u);
    const threat = this.localThreat(u, u.pos);
    const dive = (u.diveUntil ?? 0) > this.time ? foes.find(f => f.id === u.diveTargetId) : undefined;
    if (dive) {
      const kill = dive.hp / dive.maxHp <= ASSASSIN_KILL_HP && d(dive) <= u.range + 1;
      if (threat <= ASSASSIN_SAFE_THREAT || kill) return dive;
      u.diveUntil = 0;
      this.metrics.assassinRetreats++;
    }
    const order: Partial<Record<HeroClass, number>> = { healer: 0, mage: 1, archer: 2 };
    const back = (f: BattleUnit) => (f.line === 'back' ? 0 : 1);
    const inReach = foes.filter(f => d(f) <= u.range);
    if (inReach.length) {
      if (current && inReach.includes(current) && threat <= ASSASSIN_SAFE_THREAT) return current;
      return [...inReach].sort((a, b) => back(a) - back(b) || (order[a.cls] ?? 3) - (order[b.cls] ?? 3) || a.hp / a.maxHp - b.hp / b.maxHp || a.id - b.id)[0];
    }
    const mates = this.alive(u.side).filter(a => a !== u);
    const toTeam = (f: BattleUnit) => (mates.length ? Math.min(...mates.map(a => unitDistance(a, f))) : d(f));
    return [...foes].sort((a, b) => toTeam(a) - toTeam(b) || d(a) - d(b) || a.id - b.id)[0];
  }

  /** hurt (< ASSASSIN_ESCAPE_HP) player assassin inside > ASSASSIN_SAFE_THREAT threat zones steps to a safer cell behind */
  private assassinEscape(u: BattleUnit): boolean {
    if (!playsHero(u) || u.cls !== 'assassin' || (u.diveUntil ?? 0) > this.time) return false;
    if (u.moveCd > 0 || hasFlag(u, 'root') || u.hp / u.maxHp >= ASSASSIN_ESCAPE_HP) return false;
    const here = this.localThreat(u, u.pos), dir = forward(u);
    if (here <= ASSASSIN_SAFE_THREAT) return false;
    const step = Grid.neighbors(u.pos)
      .filter(c => this.grid.canEnter(c) && !this.bodyBlocked(u)?.(c) && (c.c - u.pos.c) * dir <= 0)
      .map(c => ({ c, t: this.localThreat(u, c) }))
      .filter(x => x.t < here)
      .sort((a, b) => a.t - b.t || (a.c.c - b.c.c) * dir)[0];
    if (!step) return false;
    this.walkStep(u, step.c);
    u.moveCd = 1 / effectiveMoveSpeed(u);
    this.metrics.assassinRetreats++;
    return true;
  }

  /** assassin: a far Focus is reached by blinking (when safe), never by walking through the enemy line */
  private assassinMayTakeFocus(u: BattleUnit, focus: BattleUnit): boolean {
    if (!playsHero(u) || u.cls !== 'assassin') return true;
    if ((u.diveUntil ?? 0) > this.time && u.diveTargetId === focus.id) return true;
    return unitDistance(u, focus) <= u.range + 1;
  }

  /** player assassin (no dive): a step beyond the furthest-forward other melee hero is refused */
  private assassinHeldBack(u: BattleUnit, step: Cell): boolean {
    if (!playsHero(u) || u.cls !== 'assassin' || (u.diveUntil ?? 0) > this.time) return false;
    const dir = forward(u);
    if ((step.c - u.pos.c) * dir <= 0) return false;
    const melee = this.alive(u.side).filter(a => a !== u && !isRanged(a) && a.cls !== 'assassin');
    if (!melee.length || step.c * dir <= Math.max(...melee.map(a => a.pos.c * dir))) return false;
    // only before contact: once an allied melee hero is engaged the assassin joins in; never into an unthreatened cell
    const foes = this.alive(foeSideOf(u.side));
    if (melee.some(m => foes.some(f => unitDistance(f, m) <= 1))) return false;
    return this.localThreat(u, step) > 0;
  }

  /** hostile melee threat zones covering a cell (Positioning) */
  private localThreat(u: BattleUnit, cell: Cell, except?: BattleUnit): number {
    const zones = this.positioning.threats(u).filter(z => z.unitId !== except?.id);
    return this.positioning.threatCount(cell, zones);
  }

  /**
   * หน้าที่สำคัญของแทงก์: กำลังถือแนวหน้า (มีศัตรูประชิดตัว) → ตีตัวที่ประชิดต่อ ไม่วิ่งไปหาโฟกัส
   * (ศัตรูที่หลุดไปตีแถวหลังมาก่อน ถ้าอยู่ใกล้)
   */
  private holdTarget(u: BattleUnit, foes: BattleUnit[], current: BattleUnit | null): BattleUnit | null {
    if (u.cls !== 'tank') return null;
    const engaged = foes.filter(f => unitDistance(f, u) <= 1);
    if (!engaged.length) return null;
    if (current && engaged.includes(current)) return current;
    const mine = new Set(this.alive(u.side).filter(a => a.line === 'back').map(a => a.id));
    return [...engaged].sort((a, b) => Number(!mine.has(a.targetId ?? -1)) - Number(!mine.has(b.targetId ?? -1)) || a.id - b.id)[0];
  }

  /**
   * ไปตีเป้านี้ได้อย่างสมเหตุสมผลไหม (STEP 9 canEngage)
   * - เป้าต้องยังอยู่ในสนามรอบนี้ และไม่ได้กำลังเดินไปเวฟถัดไป
   * - (ฮีโร่) ใช้ Positioning.canSafelyEngage: ระยะยิง/ตำแหน่งยิงที่ปลอดภัยในสายจูง/ระยะไล่โฟกัสของบทบาท
   * - นักฆ่า: วาร์ป/พุ่งข้ามแนวหน้าได้เสมอ
   * - สายประชิด: ใกล้ (≤ 2 ช่อง) หรือไม่มีศัตรูยืนขวางระหว่างทาง (คอลัมน์ระหว่างเรากับเป้า เลนติดกัน)
   */
  canEngage(u: BattleUnit, t: BattleUnit, _foes?: BattleUnit[]): boolean {
    if (!playsHero(u)) {
      if (!this.isValidTarget(u, t)) return false;
      if (u.range >= 3 || u.cls === 'assassin' || unitDistance(u, t) <= 2) return true;
    }
    const r = this.positioning.canSafelyEngage(u, t);
    return r.canAttackNow || r.canRepositionSafely;
  }

  // ---------------------------------------------------------------- focus (STEP 9)

  /** ผู้เล่นเลือก/ยกเลิกเป้าโฟกัส (เลือกตัวเดิมซ้ำ = ยกเลิก) */
  setFocus(id: number | null): number | null {
    const t = id == null ? null : this.units.find(x => x.id === id && x.side === 'enemy' && x.alive && x.targetable) ?? null;
    const next = !t || t.id === this.focusTargetId ? null : t.id;
    if (next === this.focusTargetId) return next;
    this.focusTargetId = next;
    // โฟกัสเปลี่ยน = เหตุการณ์ที่ให้ทุกคนคิดใหม่ทันที (ไม่ต้องรอหมดล็อก)
    for (const a of this.alive(PLAYER_TEAM)) {
      a.thinkCd = 0;
      a.lockUntil = 0;
    }
    this.events.push({ type: 'focus', dst: next, reason: 'player' });
    return next;
  }

  /** เป้าโฟกัสที่ยังใช้ได้ (ตาย/หลุดสนาม = ยกเลิกอัตโนมัติ) */
  private focusUnit(): BattleUnit | null {
    if (this.focusTargetId == null) return null;
    const t = this.units.find(x => x.id === this.focusTargetId);
    if (t && t.alive && t.visible && (t.wave < 0 || t.wave === this.flow.waveIndex)) return t;
    this.clearFocus(t && !t.alive ? 'dead' : 'advance');
    return null;
  }

  private clearFocus(reason: 'dead' | 'advance' | 'end'): void {
    if (this.focusTargetId == null) return;
    this.focusTargetId = null;
    for (const a of this.alive(PLAYER_TEAM)) {
      a.thinkCd = 0;
      a.lockUntil = 0;
    }
    this.events.push({ type: 'focus', dst: null, reason });
  }

  // ---------------------------------------------------------------- smart ultimates / kiting

  /**
   * Ranged hero movement: stay near the formation anchor, outside hostile melee threat zones, behind the allied frontline,
   * around the preferred range. In range → only small safer steps; out of range → walk to the best firing cell
   * (inside the leash first); nothing to shoot → drift back toward the anchor. Never snaps / teleports.
   */
  private rangedMove(u: BattleUnit, goal: BattleUnit | null, chase: boolean): void {
    const ally = () => !!goal && goal.side === u.side;
    if (u.moveCd > 0 || hasFlag(u, 'root')) return;
    const P = this.positioning;
    // healers: allied survival first — walk (safely) back into heal range of a hurt ally that drifted away
    const hb = this.skills.kit(u).healBolt;
    if (hb) {
      // never into the enemy line after a diver: only allies at or behind the allied frontline (encounter pass)
      const front = this.positioning.frontlineX(u);
      const hurt = this.units
        .filter(a => a !== u && a.alive && a.side === u.side && a.visible && a.hp < a.maxHp * hb.allyHpBelow && unitDistance(a, u) > u.range)
        .filter(a => a.cls !== 'assassin' || front == null || a.pos.c * forward(u) <= Math.max(...this.alive(u.side).filter(m => !isRanged(m) && m.cls !== 'assassin').map(m => m.pos.c * forward(u)), -Infinity))
        .sort((a, b) => a.hp / a.maxHp - b.hp / b.maxHp)[0];
      if (hurt) goal = hurt;
    }
    const zones = P.threats(u);
    const frontX = P.frontlineX(u);
    const here = P.danger(u, u.pos, zones, frontX);
    const blocked = this.bodyBlocked(u);
    // voluntary moves never path through hostile melee threat zones (unless already standing in one)
    const avoid = (c: { r: number; c: number }) => !!blocked?.(c) || (P.threatCount(c, zones) > 0 && here < SAFE_DANGER);
    const stepTo = (cell: { r: number; c: number }) => {
      if (cell.r === u.pos.r && cell.c === u.pos.c) return;
      const step = nextStep(this.grid, u.pos, c => c.r === cell.r && c.c === cell.c, avoid) ?? greedyStep(this.grid, u.pos, cell, avoid);
      if (!step) return;
      this.walkStep(u, step);
      u.moveCd = 1 / effectiveMoveSpeed(u);
      if (u.intent === 'focus' && here < SAFE_DANGER && P.threatCount(step, zones) > 0) this.metrics.unsafeFocusChaseCount++;
    };
    if (goal && unitDistance(u, goal) <= u.range) {
      // already firing: only step if a clearly safer cell still keeps the target in range
      const alt = [u.pos, ...Grid.neighbors(u.pos)]
        .filter(c => (c === u.pos || (this.grid.canEnter(c) && !blocked?.(c))) && unitDistance({ pos: c },goal) <= u.range)
        .map(c => ({ c, d: P.danger(u, c, zones, frontX) }))
        .sort((a, b) => a.d - b.d)[0];
      if (alt && alt.d < here - 2) stepTo(alt.c);
      return;
    }
    if (goal) {
      const maxMove = chase ? 3 : undefined;
      const spot =
        P.firingCell(u, goal, { respectLeash: true, maxMove, safeOnly: true }) ??
        // leaving the leash only to save an ally, or when no allied melee hero is left to bring the fight closer
        (chase || (frontX != null && !ally()) ? null : P.firingCell(u, goal, { respectLeash: false, safeOnly: true })) ??
        (chase || (frontX != null && !ally()) ? null : P.firingCell(u, goal, { respectLeash: false }));
      if (spot) return stepTo(spot.cell);
    }
    // nothing safe to shoot: drift back toward the (fight-following) formation anchor
    const anchor = P.anchorOf(u);
    if (anchor && distance(u.pos, anchor) > 0.5 && this.grid.canEnter(anchor) && !blocked?.(anchor)) stepTo(anchor);
  }

  /** สายระยะไกลถอยหนีศัตรูที่ประชิดตัว 1 ก้าว ไปทางฝั่งตัวเอง (ต้องยังยิงเป้าถึง) — ROOT ห้ามขยับ */
  private kite(u: BattleUnit, target: BattleUnit): void {
    if (hasFlag(u, 'root')) return;
    const foes = this.alive(foeSideOf(u.side));
    const nearest = (c: Cell) => Math.min(...foes.map(f => unitDistance(f,{ pos: c })));
    if (nearest(u.pos) > 1) return;
    const back = isPlayerUnit(u) ? -1 : 1;
    const step = Grid.neighbors(u.pos)
      .filter(c => this.grid.canEnter(c) && !this.bodyBlocked(u)?.(c) && Math.sign(c.c - u.pos.c) !== -back && unitDistance({ pos: c },target) <= u.range)
      .sort((a, b) => nearest(b) - nearest(a) || Math.abs(a.r - u.pos.r) - Math.abs(b.r - u.pos.r))[0];
    if (!step || nearest(step) <= nearest(u.pos)) return;
    this.walkStep(u, step);
    u.moveCd = 1 / effectiveMoveSpeed(u);
  }

  // ---------------------------------------------------------------- casting / interrupt (STEP 7)

  /** เริ่มร่ายสกิลที่พร้อมตัวแรกที่มีเป้า */
  private tryStartCast(u: BattleUnit): boolean {
    const foes = this.alive(foeSideOf(u.side));
    if (!foes.length) return false;
    const near = Math.min(...foes.map(f => unitDistance(f, u)));
    for (const cs of u.castSkills) {
      if (cs.cd > 0 || isMonsterSkill(cs.def)) continue;
      const def = cs.def;
      let target: BattleUnit | null = null;
      if (def.effect === 'meteor') {
        const inRange = foes.filter(f => unitDistance(f, u) <= u.range);
        if (!inRange.length) continue;
        target = [...inRange].sort((a, b) => Number(a.line !== 'back') - Number(b.line !== 'back') || a.hp / a.maxHp - b.hp / b.maxHp)[0];
      } else if (def.effect === 'berserk') {
        if (near > 2) continue;
      } else if (def.effect === 'massHeal') {
        if (!this.alive(u.side).some(a => a.hp < a.maxHp * 0.75)) continue;
      } else if (near > Math.max(u.range, 3)) {
        continue; // แผ่นดินไหว/คลื่นมรณะ: ร่ายเมื่อเข้าปะทะแล้ว
      }
      this.beginCast(u, def, target);
      return true;
    }
    return false;
  }

  // ---------------------------------------------------------------- generic cast system
  // CAST_STARTED (castStart) → CAST_PROGRESS (castProgress) → SKILL_ACTIVATED (skillActivated) → CAST_COMPLETED (castDone)
  // or → CAST_INTERRUPTED (interrupt) / castCancel (death, battle end). Damage never interrupts; only interrupt skills do.

  private beginCast(u: BattleUnit, def: CastSkillDef, target: BattleUnit | null = null): void {
    const cs = u.castSkills.find(c => c.def === def);
    const mdef = isMonsterSkill(def) ? def : null;
    if (cs) cs.cd = mdef?.once ? Infinity : this.monsterAI.cooldownOf(u, def);
    const token = this.seq++;
    if (u.monster) u.actionFacing = { left: u.monster.facingDirection < 0 };
    u.casting = { def, left: def.castTime, target: target?.id ?? null, token, nextProgress: CAST_PROGRESS_STEP, breakDamage: 0 };
    if (!isPlayerUnit(u) && canStopCast(def)) this.metrics.interruptOpportunities++;
    if (u.monster) this.metrics.cast(def.id, 'started');
    let barrage: LaneBarrage | undefined;
    if (mdef?.laneBarrage) {
      const counts = Array<number>(LANES).fill(0);
      for (const hero of this.units) {
        if (isPlayerUnit(hero) && this.isValidTarget(u, hero)) counts[hero.pos.r]++;
      }
      const max = Math.max(...counts);
      const tied = counts.map((_, i) => i).filter(i => counts[i] === max);
      const lane = tied.length === 1 ? tied[0] : tied[Math.floor(this.rng() * tied.length)];
      const { interval, variants } = mdef.laneBarrage;
      u.casting.groundCells = Array.from({ length: BOARD_COLS }, (_, i) => ({ r: lane, c: BOARD_COLS - 1 - i }));
      // Cosmetic rolls never change damage or AI randomness.
      barrage = { lane, interval, weapons: u.casting.groundCells.map(() => Math.floor(this.visualRng() * variants)) };
    }
    if (mdef?.groundTargets) {
      u.casting.groundCells = [];
      const pattern = mdef.groundTargets;
      this.later(pattern.lockAfter, u, () => {
        if (u.casting?.token !== token) return;
        const cells: Cell[] = [];
        const marks = u.monster ? (u.monster.groundMarks ??= {}) : {};
        const pool = this.units.filter(t => this.isValidTarget(u,t));
        pool.sort(pattern.selection === 'ROTATING_THREAT'
          ? (a,b) => (marks[a.id]??0)-(marks[b.id]??0) || effectiveAttack(b)-effectiveAttack(a) || a.pos.r-b.pos.r || a.pos.c-b.pos.c || a.id-b.id
          : (a,b) => a.id-b.id);
        for (const enemy of pool) {
          if (cells.some(c=>c.r===enemy.pos.r&&c.c===enemy.pos.c)) continue;
          cells.push({...enemy.pos});
          if (pattern.selection === 'ROTATING_THREAT') marks[enemy.id]=(marks[enemy.id]??0)+1;
          if (cells.length >= pattern.count) break;
        }
        u.casting.groundCells = cells;
        this.events.push({type:'monsterGround',src:u.id,skill:def.id,cells:cells.map(c=>({...c})),fx:pattern.markFx,
          durationMs:Math.max(0,u.casting.left*1000),warning:true});
      });
    }
    if (mdef?.targetWarningFx && target) {
      this.events.push({type:'monsterGround',src:u.id,skill:def.id,cells:[{...target.pos}],
        fx:mdef.targetWarningFx,durationMs:(def.castTime-(mdef.leapTravel??0))*1000,warning:true,followTarget:target.id});
    }
    // Mist Form: the caster turns to mist for the whole cast (no cast bar)
    if (mdef?.stagedFx) {
      u.casting.fxCells = [{ ...u.pos }];
      if (!mdef.groundTargets) this.events.push({ type: 'monsterGround', src: u.id, skill: def.id, cells: u.casting.fxCells,
        fx: mdef.stagedFx.charge, durationMs: (def.castTime - mdef.stagedFx.hitLead) * 1000, warning: true, followTarget: u.id, flip: u.actionFacing?.left });
    }
    const hidden = !!mdef?.untargetableWhileCasting;
    if (hidden) this.applyStatus(u, 'untargetable', u, def.castTime + 0.05);
    this.events.push({
      type: 'castStart', src: u.id, id: def.id, skill: def.name, label: def.label,
      castTime: def.castTime, interruptible: def.interruptible, ...(target ? { dst: target.id } : {}),
      ...(barrage ? { barrage } : {}), ...(hidden ? { hidden } : {}), ...(mdef?.breakRequired ? { breakRequired: mdef.breakRequired } : {}),
    });
    // cast FX starts early so its activation frame lands exactly on SKILL_ACTIVATE
    const md = u.monster ? this.monsterDefs[u.monster.definitionId] : undefined;
    if (isMonsterSkill(def) && def.fx && md) {
      const fx = def.fx.id;
      const at = castTimeline(def, md.animation).fxStart ?? 0;
      this.later(Math.max(0, at), u, () => {
        if (u.casting?.token === token) this.events.push({ type: 'fx', src: u.id, name: fx });
      });
    }
  }

  private updateCast(u: BattleUnit, dt: number): void {
    const c = u.casting;
    if (!c) return;
    c.left -= dt * modifier(u, 'castSpeedMultiplier');
    const pct = 1 - Math.max(0, c.left) / c.def.castTime;
    while (c.nextProgress < 1 - 1e-9 && pct >= c.nextProgress - 1e-9) {
      this.events.push({ type: 'castProgress', src: u.id, skill: c.def.id, pct: c.nextProgress });
      c.nextProgress += CAST_PROGRESS_STEP;
    }
    if (isMonsterSkill(c.def) && c.def.leapTravel && !c.leapStarted && c.left <= c.def.leapTravel + 1e-9) {
      c.leapStarted = true;
      const aim = this.units.find(t => t.id === c.target && this.isValidTarget(u,t));
      if (aim && c.def.effects.some(e => e.type === 'LEAP_BEHIND')) {
        const cell = this.freeCellNear(aim.pos,u.pos,u);
        if (cell) {
          const landingX = this.flow.formation.originPosition + cell.c;
          if (u.monster && Math.abs(landingX - u.x) > 1e-9) {
            u.monster.facingDirection = landingX < u.x ? -1 : 1;
            u.actionFacing = { left: u.monster.facingDirection < 0 };
          }
          this.relocate(u,cell,'dash',Math.max(dt,c.left / modifier(u,'castSpeedMultiplier')));
          if(c.def.targetWarningFx)this.events.push({type:'monsterGround',src:u.id,skill:c.def.id,cells:[{...cell}],
            fx:c.def.targetWarningFx,durationMs:c.left*1000,warning:true});
        }
      }
    }
    if (isMonsterSkill(c.def) && c.def.stagedFx && !c.mainFxStarted && c.left <= c.def.stagedFx.hitLead + 1e-9) {
      c.mainFxStarted = true;
      const v = c.def.stagedFx;
      this.events.push({ type: 'monsterGround', src: u.id, skill: c.def.id, cells: c.groundCells ?? c.fxCells ?? [{ ...u.pos }],
        fx: v.main, durationMs: v.mainDuration * 1000, replace: true, retainOnActivate: true,
        ...(!c.def.groundTargets ? { followTarget: u.id } : {}), flip: u.actionFacing?.left });
    }
    if (c.left <= 1e-9) this.finishCast(u);
  }

  /** Stop a cast without interrupt (caster died / battle over) */
  private cancelCast(u: BattleUnit, reason: 'death' | 'end' | 'phase'): void {
    const c = u.casting;
    if (!c) return;
    u.casting = null;
    if (u.monster) this.metrics.cast(c.def.id, 'cancelled');
    this.events.push({ type: 'castCancel', src: u.id, skill: c.def.id, reason });
    if (isMonsterSkill(c.def) && c.def.fx) this.events.push({ type: 'fxStop', src: u.id, name: c.def.fx.id });
    if (isMonsterSkill(c.def) && c.def.untargetableWhileCasting) this.removeStatus(u, 'untargetable');
    if (u.monster) this.monsterAI.onCastEnd(u, 'cancelled');
  }

  /**
   * SKILL_ACTIVATE of a data-driven skill — the MonsterSkill executor. Effects run in order on the units valid right now
   * (the aimed unit is re-validated; team-wide skills re-collect their targets). Everything comes from the skill data.
   */
  /** push `dst` straight back along its row, away from `src` (stops at an occupied / off-board cell) */
  private knockback(src: BattleUnit, dst: BattleUnit, cells: number): void {
    if (hasFlag(dst, 'unstoppable')) return;
    this.breakStances(dst);
    if (dst.monster && this.monsterDefs[dst.monster.definitionId]?.immune?.includes('KNOCKBACK')) return;
    for (let i = 0; i < cells; i++) {
      const back = { r: dst.pos.r, c: dst.pos.c + (Math.sign(dst.pos.c - src.pos.c) || (isPlayerUnit(src) ? 1 : -1)) };
      if (!this.grid.canEnter(back) || this.reservedBodyCell(back,dst)) break;
      this.grid.move(dst.id, dst.pos, back);
      dst.pos = back;
      dst.dashUntil = this.time + 0.3;
    }
  }

  private activateMonsterSkill(u: BattleUnit, def: MonsterSkillDefinition, aimedId: number | null, leaped = false, groundCells?: Cell[]): void {
    const aimedUnit = aimedId != null ? this.units.find(x => x.id === aimedId) ?? null : null;
    // an aimed hero must still be a valid target; an aimed ally must still be alive
    let aim: BattleUnit | null = null;
    if (aimedUnit) aim = aimedUnit.side === u.side ? (aimedUnit.alive ? aimedUnit : null) : this.isValidTarget(u, aimedUnit) ? aimedUnit : null;
    const targets = this.monsterAI.skillTargets(u, def, aim);

    // exposure: how often a status-hunting skill (Mist Strike vs bleed) lands on a marked target
    for (const eff of def.effects) {
      if (eff.type !== 'DAMAGE' || !eff.bonusVsStatus || !aim) continue;
      const a = (this.metrics.skillAims[def.id] ??= { total: 0, marked: 0 });
      a.total++;
      if (aim.buffs.some(b => b.def.id === eff.bonusVsStatus!.status)) a.marked++;
    }
    const foes = () => this.units.filter(t => this.isValidTarget(u, t));
    const allies = () => this.units.filter(a => a.alive && a.side === u.side && (a.wave < 0 || a.wave === this.flow.waveIndex));
    const isDive = def.effects.some(e => e.type === 'LEAP_BEHIND');
    const multiAim = def.target.type === 'HERO_PRIORITY' && (def.target.maxTargets ?? 1) > 1;
    let landed = leaped;
    let hits: BattleUnit[] = [];
    for (const eff of def.effects) {
      if (!u.alive && eff.type !== 'SACRIFICE') break;
      switch (eff.type) {
        case 'APPLY_BUFF': {
          const b = BUFFS[eff.buffId];
          if (!b) break;
          for (const t of targets.filter(t => !eff.monstersOnly || !!t.monster)) {
            const r = applyBuff(t, b, u.id);
            this.events.push({ type: 'buff', src: u.id, dst: t.id, buff: b.id, name: b.name, refreshed: r === 'refreshed' });
          }
          break;
        }
        case 'DAMAGE': {
          const pool = foes();
          const single = eff.area === 'SINGLE';
          if (eff.center === 'TARGET' && !aim && !multiAim && !def.groundTargets && !def.laneSweep) {
            hits = [];
            break;
          }
          if (def.laneBarrage) {
            const { interval } = def.laneBarrage;
            const wave = this.flow.waveIndex;
            const phase = u.monster?.phaseIndex;
            const struck = new Set<number>();
            // A released barrage belongs to the throne. Breaking one seal hands it to the other.
            const impact = (cell: Cell, index: number) => {
              const source = this.sealCaster ?? u;
              if (this.result || !source.alive || this.flow.waveIndex !== wave || source.monster?.phaseIndex !== phase) return;
              const targets: number[] = [];
              for (const t of this.units) {
                if (struck.has(t.id) || !this.isValidTarget(source, t) || !occupiesCell(t, cell)) continue;
                struck.add(t.id);
                targets.push(t.id);
                const res = DamageResolver.resolve({ attacker: source, target: t, multiplier: eff.mul,
                  damageType: eff.damageType ?? 'PHYSICAL', sourceId: def.id });
                this.applyDamage(t, res.amount, false, false, source);
              }
              this.events.push({ type: 'barrageImpact', src: source.id, skill: def.id, index, cell, targets });
            };
            groundCells?.forEach((cell, i) => {
              if (i === 0) impact(cell, i);
              else this.pending.push({ at: this.time + i * interval, fn: () => impact(cell, i) });
            });
            break;
          }
          if (def.laneSweep) {
            const sequence=def.laneSweep;
            const counts=u.monster ? (u.monster.sequenceCasts??={}) : {};
            const turn=counts[def.id]??0; counts[def.id]=turn+1;
            const order=sequence.reverseAlternate && turn%2 ? [2,1,0] : [0,1,2];
            if (sequence.repeatFirst) order.push(order[0]);
            const wave=this.flow.waveIndex;
            order.forEach((lane,index)=>this.later(Math.max(.001,index*sequence.interval),u,()=>{
              if (this.flow.waveIndex!==wave || this.result) return;
              const struck=this.units.filter(t=>this.isValidTarget(u,t)&&occupiesCell(t,{r:lane,c:t.pos.c}));
              for(const t of struck){
                const res=DamageResolver.resolve({attacker:u,target:t,multiplier:eff.mul,damageType:eff.damageType??'MAGIC',sourceId:def.id});
                this.applyDamage(t,res.amount,false,false,u);
              }
              this.events.push({type:'monsterBeam',src:u.id,skill:def.id,lane,fx:sequence.beamFx,emitterFx:sequence.emitterFx,groundFx:sequence.groundFx,durationMs:sequence.durationMs});
            }));
            hits=[];break;
          }
          if (def.damagePulses) {
            const pulses=def.damagePulses,wave=this.flow.waveIndex;
            for(let index=0;index<pulses.count;index++)this.later(Math.max(.001,index*pulses.interval),u,()=>{
              if(this.flow.waveIndex!==wave||this.result)return;
              const recipients=this.units.filter(t=>this.isValidTarget(u,t));
              for(const t of recipients){
                const res=DamageResolver.resolve({attacker:u,target:t,multiplier:eff.mul,damageType:eff.damageType??'MAGIC',sourceId:def.id});
                this.applyDamage(t,res.amount,false,false,u);
              }
              this.events.push({type:'monsterGround',src:u.id,skill:def.id,cells:recipients.map(t=>({...t.pos})),fx:pulses.impactFx});
            });
            hits=[];break;
          }
          const areaCaster=eff.center==='BODY_FRONT'
            ? {...u,pos:bodyFrontCell(u,u.actionFacing?.left??u.side==='enemy'),footprint:undefined} : u;
          const bodyRadius=eff.center==='BODY'?(eff.area==='RADIUS_3'?3:2):null;
          const list = bodyRadius!=null ? pool.filter(t=>unitDistance(u,t)<=bodyRadius)
            : def.groundTargets ? pool.filter(t=>(groundCells??[]).some(c=>occupiesCell(t,c)))
            : single && multiAim ? targets
            : eff.area === 'ALL_ENEMIES' ? pool : resolveArea({ pattern: eff.area, caster: areaCaster, primary: aim, center: eff.center==='BODY_FRONT'||eff.center==='BODY'?'SELF':eff.center, candidates: pool });
          hits = [];
          for (const t of list) {
            if (single && this.dodged(u, t)) continue;
            let bonus = eff.bonusVsStatus && t.buffs.some(b => b.def.id === eff.bonusVsStatus!.status) ? eff.bonusVsStatus.mul : 1;
            // equipment Backline Guard: teleport / dive skills (LEAP_BEHIND) deal less to the wearer
            if (isDive && t.mods?.diveReduction) {
              bonus *= 1 - t.mods.diveReduction;
              this.metrics.gearProcs['diveReduced'] = (this.metrics.gearProcs['diveReduced'] ?? 0) + 1;
            }
            if (eff.bonusVsStatus && t.buffs.some(b => b.def.id === eff.bonusVsStatus!.status)) this.metrics.bonusHits[def.id] = (this.metrics.bonusHits[def.id] ?? 0) + 1;
            const res = DamageResolver.resolve({ attacker: u, target: t, multiplier: eff.mul * bonus, damageType: eff.damageType ?? 'PHYSICAL', sourceId: def.id });
            this.applyDamage(t, res.amount, false, false, u);
            hits.push(t);
          }
          break;
        }
        case 'PROJECTILE': {
          const projectile = PROJECTILES[eff.projectileId];
          if (!projectile) break;
          const left = u.actionFacing?.left ?? u.side === 'enemy';
          const t = aim ?? foes()[0];
          if (!t) break;
          const attack: AttackDefinition = { id: def.id, projectileId: eff.projectileId, delivery: 'PROJECTILE',
            damageMultiplier: eff.mul, damageType: projectile.damageType, clip: def.clip ?? '', event: 'SKILL_ACTIVATE', hitTolerance: 0 };
          if (!eff.straight) {
            this.fireProjectile(u, t, attack);
            break;
          }
          const sides = eff.bothDirections ? [left ? -1 : 1, left ? 1 : -1] : [left ? -1 : 1];
          const hitIds = eff.bothDirections ? new Set<number>() : undefined;
          for (const side of sides) {
            const endpoint = { ...t, pos: { r: u.pos.r, c: u.pos.c + side * projectile.speed * projectile.maxLifetime } };
            this.fireProjectile(u, endpoint, attack, true, hitIds);
          }
          break;
        }
        case 'KNOCKBACK':
          for (const t of hits) if (t.alive) this.knockback(u, t, eff.cells);
          break;
        case 'FIELD': {
          // monster zone: occupancy aura on the aimed cell; no pulse effects (see MonsterSkillEffect FIELD)
          if (eff.field.area === 'SQUARE_2' && !aim) break;
          let at = aim?.pos ?? u.pos;
          if (eff.field.area === 'SQUARE_2') {
            const pool = foes();
            const facing = !pool.length || pool.some(t => t.pos.c > u.pos.c) ? 1 : -1;
            at = square2Center(u.pos, at, facing);
          }
          this.fields.add(u.id, fieldAnchor(u.side, eff.field, at), eff.field, () => undefined, () => u.alive, u.side);
          break;
        }
        case 'APPLY_STATUS': {
          const to =
            eff.to === 'HIT' ? hits : eff.to === 'TARGET' ? (aim ? [aim] : []) : eff.to === 'SELF' ? [u]
            : eff.to === 'AREA' ? (eff.center === 'SELF' || aim
              ? resolveArea({ pattern: eff.area ?? 'SINGLE', caster: u, primary: aim, center: eff.center ?? 'TARGET', candidates: foes() })
              : [])
            : foes();
          for (const t of to) if (t.alive) this.applyStatus(t, eff.status, u, eff.duration);
          break;
        }
        case 'HEAL_PCT': {
          const to = eff.to === 'TARGET' ? (aim && aim.side === u.side ? [aim] : []) : allies().filter(a => !eff.excludeSummons || a.summonedBy == null);
          for (const a of to) this.heal(a, a.maxHp * eff.pct, u);
          break;
        }
        case 'LEAP_BEHIND': {
          if (!aim) break;
          // never overlap: land on a free cell next to the target, on its far side from the caster
          const cell = leaped ? null : this.freeCellNear(aim.pos, u.pos, u);
          if (cell) {
            this.relocate(u, cell, eff.motion ?? 'dash');
            landed = u.pos === cell;
          }
          if (u.monster) {
            if (leaped) {
              u.monster.facingDirection = facingTowards(u, aim, u.monster.facingDirection);
              u.actionFacing = { left: u.monster.facingDirection < 0 };
            }
            u.monster.currentTargetId = aim.id;
            u.monster.targetLockUntil = this.time + 1.5;
          }
          u.targetId = aim.id;
          break;
        }
        case 'SUMMON': {
          if (eff.arrival) {
            this.stageSummons(u, def.id, eff, eff.arrival);
            break;
          }
          const adds = this.summon(u, def.id, eff.monsters, eff.maxActive);
          // Ancient Protection: while any add of this skill lives (never stacks)
          if (eff.grantWhileAlive && adds.length) this.applyStatus(u, eff.grantWhileAlive, u);
          break;
        }
        case 'SOUL_LINK': {
          if (!aim || aim.side !== u.side) break;
          const st = SkillSystem.status(eff.status);
          const r = applyBuff(u, st, aim.id);
          this.events.push({ type: 'buff', src: aim.id, dst: u.id, buff: st.id, name: st.name, refreshed: r !== 'applied' });
          break;
        }
        case 'SHIELD_PCT': {
          const to = eff.to === 'SELF' ? [u] : allies();
          for (const a of to) {
            if (!a.alive) continue;
            const amount = Math.round(a.maxHp * eff.pct);
            a.shield += amount;
            a.shieldTime = eff.duration;
            this.events.push({ type: 'shield', src: u.id, dst: a.id, amount });
          }
          break;
        }
        case 'BLINK_AWAY': {
          // toward the side's escape edge (enemies flee right), nearest free cell up to `cells` columns away
          const dir = isPlayerUnit(u) ? -1 : 1;
          for (let k = eff.cells; k >= 1; k--) {
            const cell = { r: u.pos.r, c: Math.max(0, Math.min(BOARD_COLS - 1, u.pos.c + dir * k)) };
            if (cell.c !== u.pos.c && Grid.inBounds(cell) && this.grid.isFree(cell)) {
              this.relocate(u, cell, 'blink');
              break;
            }
          }
          break;
        }
        case 'SACRIFICE': {
          const bosses = allies().filter(a => a !== u && a.monster && isBossRank(this.monsterDefs[a.monster.definitionId]?.rank ?? 'COMMON'));
          const b = SkillSystem.status(eff.buffId);
          for (const boss of bosses) {
            this.heal(boss, boss.maxHp * eff.bossHealPct, u);
            const r = applyBuff(boss, b, u.id);
            this.events.push({ type: 'buff', src: u.id, dst: boss.id, buff: b.id, name: b.name, refreshed: r !== 'applied' });
          }
          // the shaman gives its life for it
          if (u.alive) this.applyDamage(u, u.hp, false, true);
          break;
        }
      }
    }
    const md = this.monsterDefs[u.monster?.definitionId ?? ''];
    const mark = def.clip ? md?.animation.clips[def.clip]?.events?.find(e => e.event === 'SKILL_ACTIVATE') : undefined;
    this.events.push({ type: 'animEvent', src: u.id, event: 'SKILL_ACTIVATE', name: mark?.name ?? def.id });
    this.events.push({
      type: 'skillActivated', src: u.id, skill: def.id, name: def.name,
      // A missed damage area has no contact recipients; a SELF aim must not create an impact on its caster.
      targets: (def.effects.some(e => e.type === 'DAMAGE') ? hits : targets).map(t => t.id),
    });
    if (def.followUp) {
      const next=u.castSkills.find(cs=>cs.def.id===def.followUp!.skill);
      if (next && def.followUp.afterLanding) {
        if (landed && aim) {
          next.cd = def.followUp.delay;
          next.followTargetId = aim.id;
          this.plantFor(u, def.followUp.delay);
        }
      } else if (next && next.cd !== Infinity) {
        next.cd = Math.min(next.cd, def.followUp.delay);
      }
    }
    if (def.groundTargets && !def.stagedFx) this.events.push({type:'monsterGround',src:u.id,skill:def.id,cells:groundCells??[],fx:def.groundTargets.impactFx});
  }

  /** a summoned add died: its summoner loses a `grantWhileAlive` status once none of that skill's adds remain */
  private onSummonDied(dead: BattleUnit): void {
    const owner = this.units.find(x => x.id === dead.summonedBy);
    if (!owner?.monster || !owner.alive) return;
    for (const [skillId, ids] of Object.entries(owner.monster.summons)) {
      if (!ids.includes(dead.id)) continue;
      const grant = MONSTER_SKILLS[skillId]?.effects.find(e => e.type === 'SUMMON' && e.grantWhileAlive);
      if (grant?.type === 'SUMMON' && grant.grantWhileAlive && !this.monsterAI.liveSummons(owner, skillId).length) {
        this.removeStatus(owner, grant.grantWhileAlive);
      }
    }
  }

  /** summon monsters next to the caster (never more than `maxActive` alive from this skill) */
  private summon(u: BattleUnit, skillId: string, list: { id: string; count: number }[], maxActive: number): BattleUnit[] {
    const out: BattleUnit[] = [];
    let room = maxActive - (u.monster ? this.monsterAI.liveSummons(u, skillId).length : 0);
    for (const m of list) {
      for (let i = 0; i < m.count && room > 0; i++) {
        const cell = this.summonCell(u);
        if (!cell) return out;
        const s = this.summonAt(u, skillId, m.id, cell);
        if (!s) continue;
        room--;
        out.push(s);
      }
    }
    return out;
  }

  /** Play an arrival at each reserved cell; adds only enter combat once those effects end. */
  private stageSummons(u: BattleUnit, skill: string, effect: Extract<SkillEffect, { type: 'SUMMON' }>,
    arrival: NonNullable<Extract<SkillEffect, { type: 'SUMMON' }>['arrival']>): void {
    const placements: { id: string; cell: Cell }[] = [];
    const room = effect.maxActive - this.monsterAI.liveSummons(u, skill).length;
    for (const monster of effect.monsters) {
      for (let i = 0; i < monster.count && placements.length < room; i++) {
        const cell = this.summonCell(u, true);
        if (!cell) break;
        this.grid.reserve(cell);
        placements.push({ id: monster.id, cell });
      }
    }
    if (!placements.length) return;
    this.events.push({ type: 'monsterGround', src: u.id, skill, cells: placements.map(p => p.cell),
      fx: arrival.fx, durationMs: (arrival.play ?? arrival.delay) * 1000, retainOnActivate: true });
    const wave = this.flow.waveIndex;
    this.pending.push({ at: this.time + arrival.delay, fn: () => {
      for (const { cell } of placements) this.grid.release(cell);
      if (!u.alive || this.result || this.flow.waveIndex !== wave) return;
      const slots = effect.maxActive - this.monsterAI.liveSummons(u, skill).length;
      for (const { id, cell } of placements.slice(0, Math.max(0, slots))) {
        const spawned = this.summonAt(u, skill, id, cell, arrival.settle);
        if (spawned && effect.grantWhileAlive) this.applyStatus(u, effect.grantWhileAlive, u);
      }
    } });
  }

  private summonAt(u: BattleUnit, skill: string, id: string, cell: Cell, settle = 0): BattleUnit | null {
    const spawned = this.spawnMonsterAt(id, cell, u);
    if (!spawned) return null;
    if (settle > 0 && spawned.monster) {
      spawned.monster.state = 'RECOVERING';
      spawned.monster.recoverTimer = settle;
      this.plantFor(spawned, settle);
    }
    if (u.monster) (u.monster.summons[skill] ??= []).push(spawned.id);
    this.events.push({ type: 'spawn', dst: spawned.id });
    this.events.push({ type: 'summon', src: u.id, dst: spawned.id, skill });
    return spawned;
  }

  /** A free cell near the caster, preferring the chosen side so staged arrivals are visible in front. */
  private summonCell(u: BattleUnit, faceFront = false): Cell | null {
    const back = u.side === 'enemy' ? 1 : -1;
    const preferred = faceFront ? ((u.actionFacing?.left ?? u.side === 'enemy') ? -1 : 1) : back;
    for (let r = 1; r <= 4; r++) {
      const ring: Cell[] = [];
      for (let dr = -r; dr <= r; dr++) {
        for (let dc = -r; dc <= r; dc++) {
          if (Math.max(Math.abs(dr), Math.abs(dc)) !== r) continue;
          const c = { r: u.pos.r + dr, c: u.pos.c + dc };
          if (this.grid.isFree(c) && !this.reservedBodyCell(c)) ring.push(c);
        }
      }
      ring.sort((a, b) => Math.sign(b.c - u.pos.c) * preferred - Math.sign(a.c - u.pos.c) * preferred || Math.abs(a.r - u.pos.r) - Math.abs(b.r - u.pos.r) || a.c - b.c);
      if (ring.length) return ring[0];
    }
    return null;
  }

  /** spawn a data-driven monster on a board cell in the middle of combat (summons / phase adds) */
  private spawnMonsterAt(id: string, cell: Cell, by: BattleUnit): BattleUnit | null {
    const def = this.monsterDefs[id];
    if (!def) return null;
    const u = this.spawnMonster(def, { r: 0, c: 0 }, cell);
    if (!u) return null;
    u.wave = by.wave;
    u.summonedBy = by.id;
    u.x = this.flow.formation.originPosition + cell.c;
    u.y = cell.r;
    return u;
  }

  private finishCast(u: BattleUnit): void {
    const c = u.casting!;
    u.casting = null;
    if (!isPlayerUnit(u) && canStopCast(c.def)) {
      if (rankOf(priorityOf(c.def)) >= rankOf('HIGH')) this.metrics.criticalCastsCompleted++;
      if (breakRequiredOf(c.def) > 0) this.metrics.breakFailure++;
    }
    if (isMonsterSkill(c.def)) {
      if (u.monster) this.metrics.cast(c.def.id, 'completed');
      // CHALLENGE strikes: only casts the heroes could have stopped (interruptible or breakable)
      if (!isPlayerUnit(u) && canStopCast(c.def)) this.flow.onEnemyCastCompleted(c.def.id);
      if (c.def.untargetableWhileCasting) this.removeStatus(u, 'untargetable');
      this.activateMonsterSkill(u, c.def, c.target, c.leapStarted, c.groundCells);
      const v = c.def.stagedFx;
      if (v?.residual) {
        const heroes = v.residualAtRandomHero ? this.units.filter(target => isPlayerUnit(target) && this.isValidTarget(u, target)) : [];
        const chosen = heroes.length ? heroes[Math.floor(this.visualRng() * heroes.length)] : undefined;
        const cells = v.residualAtRandomHero ? (chosen ? [{ ...chosen.pos }] : []) : c.groundCells ?? [{ ...u.pos }];
        const wave = this.flow.waveIndex, flip = u.actionFacing?.left;
        this.later(v.mainDuration - v.hitLead, u, () => {
          if (!cells.length || !u.alive || this.result || this.flow.waveIndex !== wave) return;
          this.events.push({ type: 'monsterGround', src: u.id, skill: c.def.id, cells, fx: v.residual!,
            durationMs: (v.residualDuration ?? 1) * 1000, retainOnActivate: true, flip, loop: v.residualAtRandomHero });
        });
      }
      this.events.push({ type: 'castDone', src: u.id, skill: c.def.name });
      if (u.monster) this.monsterAI.onCastEnd(u, 'completed');
      return;
    }
    u.castLock = CAST_LOCK;
    this.events.push({ type: 'castDone', src: u.id, skill: c.def.name });
    this.events.push({ type: 'cast', src: u.id, skill: c.def.name, kind: 'ult', ...(c.target != null ? { dst: c.target } : {}) });
    const foes = this.alive(foeSideOf(u.side));
    switch (c.def.effect) {
      case 'quake':
        for (const f of foes) this.applyDamage(f, Math.max(1, Math.round(f.maxHp * c.def.power)), false);
        break;
      case 'meteor': {
        const t = foes.find(f => f.id === c.target) ?? foes[0];
        if (!t) break;
        for (const f of foes.filter(f => unitDistance(f, t) <= 1)) this.damage(u, f, f === t ? c.def.power : c.def.power * 0.6);
        break;
      }
      case 'massHeal':
        for (const a of this.alive(u.side)) this.heal(a, a.maxHp * c.def.power, u);
        break;
      case 'berserk':
        this.applyStatus(u, 'berserk', u, c.def.duration ?? 8);
        break;
    }
  }

  /** สกิลที่ตัดได้โดนตัวที่กำลังร่าย → ยกเลิกการร่าย สกิลนั้นเข้าคูลดาวน์เต็ม */
  private tryInterrupt(src: BattleUnit, dst: BattleUnit, breakPower = 0): void {
    if (this.sealCaster && dst.boss && dst.targetable && dst.side === this.sealCaster.side) dst = this.sealCaster;
    const action = dst.skillAction;
    if (action && dst.alive) {
      if (!action.interruptible) {
        this.events.push({ type: 'immune', src: src.id, dst: dst.id, skill: action.name });
        return;
      }
      delete dst.skillAction;
      delete dst.actionFacing;
      dst.castLock = CAST_LOCK;
      this.metrics.interruptSuccesses++;
      this.events.push({ type: 'interrupt', src: src.id, dst: dst.id, skill: action.name });
      this.events.push({ type: 'CAST_INTERRUPTED', src: src.id, dst: dst.id, skill: action.id });
      return;
    }
    const c = dst.casting;
    if (!c || !dst.alive) return;
    if (!isPlayerUnit(dst) && canStopCast(c.def)) this.metrics.interruptAttempts++;
    if (!c.def.interruptible) {
      const need = isMonsterSkill(c.def) ? c.def.breakRequired ?? 0 : 0;
      if (need > 0 && breakPower > 0) return this.addBreak(src, dst, breakPower, need);
      this.events.push({ type: 'immune', src: src.id, dst: dst.id, skill: c.def.name });
      return;
    }
    dst.casting = null;
    this.metrics.interruptSuccesses++;
    if (dst.monster) this.metrics.cast(c.def.id, 'interrupted');
    const cs = dst.castSkills.find(x => x.def === c.def);
    // the skill still goes on (full) cooldown — a successful interrupt is a big win
    if (cs && cs.cd !== Infinity) cs.cd = (isMonsterSkill(c.def) ? c.def.interruptedCooldown : undefined) ?? this.monsterAI.cooldownOf(dst, c.def);
    this.events.push({ type: 'interrupt', src: src.id, dst: dst.id, skill: c.def.name });
    this.events.push({ type: 'CAST_INTERRUPTED', src: src.id, dst: dst.id, skill: c.def.id });
    if (isMonsterSkill(c.def) && c.def.fx) this.events.push({ type: 'fxStop', src: dst.id, name: c.def.fx.id });
    if (dst.monster) this.monsterAI.onCastEnd(dst, 'interrupted');
    else dst.castLock = CAST_LOCK;
    if (isMonsterSkill(c.def)) this.stoppedSkill(dst,c.def,src);
  }

  /**
   * Break Gauge: approved interrupt skills deal break damage to a breakable (non-interruptible) cast.
   * Full gauge → the cast is cancelled (no effect), BROKEN (can't act, takes ×1.25), the skill goes on full cooldown.
   * The gauge belongs to that one cast — it resets with the next cast.
   */
  private addBreak(src: BattleUnit, dst: BattleUnit, power: number, need: number): void {
    const c = dst.casting!;
    c.breakDamage = Math.min(need, c.breakDamage + power);
    this.events.push({ type: 'breakGauge', src: src.id, dst: dst.id, skill: c.def.id, value: c.breakDamage, max: need });
    if (c.breakDamage < need) return;
    const def = c.def as MonsterSkillDefinition;
    dst.casting = null;
    const cs = dst.castSkills.find(x => x.def === c.def);
    if (cs) cs.cd = this.monsterAI.cooldownOf(dst, def);
    this.events.push({ type: 'broken', src: src.id, dst: dst.id, skill: def.id });
    this.metrics.interruptSuccesses++;
    this.metrics.breakSuccess++;
    this.metrics.cast(def.id, 'broken');
    this.events.push({ type: 'CAST_INTERRUPTED', src: src.id, dst: dst.id, skill: def.id });
    if (def.fx) this.events.push({ type: 'fxStop', src: dst.id, name: def.fx.id });
    if (dst.monster) this.monsterAI.onCastEnd(dst, 'interrupted');
    this.applyStatus(dst, def.brokenStatus ?? 'broken', src);
    this.stoppedSkill(dst,def,src);
  }

  private stoppedSkill(dst:BattleUnit,def:MonsterSkillDefinition,src:BattleUnit):void {
    for(const id of def.onStopped?.removeStatuses??[]) this.removeStatus(dst,id);
    if(def.onStopped?.status) this.applyStatus(dst,def.onStopped.status,src);
  }

  /** player / tactical setting: AI use mode of one hero slot (skill / skill2 / ult) */
  setSkillMode(id: number, slot: 'skill' | 'skill2' | 'ult', mode: SkillUseMode): void {
    const u = this.units.find(x => x.id === id);
    if (u) u.skillModes[slot] = mode;
  }

  /** player / tactical setting: this hero's interrupt skills ignore casts below `p` */
  setInterruptMinPriority(id: number, p: InterruptPriority): void {
    const u = this.units.find(x => x.id === id);
    if (u) u.interruptMinPriority = p;
  }

  /** could hero `id`'s skill 1 / 2 reach `targetId` now (in range, or a short allowed chase)? — used by the tactical bot */
  canReachWithSkill(id: number, slot: 'skill' | 'skill2', targetId: number): boolean {
    const u = this.units.find(x => x.id === id);
    const t = this.units.find(x => x.id === targetId);
    if (!u || !t || !u.alive || !t.alive) return false;
    const range = this.skills.rangeOf(u, this.skills.kit(u)[slot]);
    const d = unitDistance(u, t);
    if (d <= range) return true;
    return d <= range + 3 && (this.skillHost().chaseAllowed?.(u, t) ?? true);
  }

  /** player orders skill 1 / 2 now (works for RESERVE / MANUAL skills too) — false = on cooldown / not possible */
  requestSkill(id: number, slot: 'skill' | 'skill2'): boolean {
    if (this.solo) return false;
    const u = this.units.find(x => x.id === id);
    if (!u || !u.alive || !isPlayerUnit(u) || this.result) return false;
    if ((slot === 'skill' ? u.cd1 : u.cd2) > 0) return false;
    u.skillQueued = slot;
    return true;
  }

  /** Manual data-driven monster cast for isolated review tools. Normal AI never calls this API. */
  requestMonsterSkill(id: number, skillId: string): boolean {
    const u=this.units.find(x=>x.id===id),cs=u?.castSkills.find(c=>c.def.id===skillId);
    if(!u?.monster || !u.alive || u.casting || this.result || !cs || cs.cd>0) return false;
    const def=MONSTER_SKILLS[skillId];
    if(!def) return false;
    const target=this.monsterAI.aimTarget(u,def);
    if(!target) return false;
    u.monster.state='CASTING';u.monster.currentSkillId=skillId;
    this.beginCast(u,def,target===u?null:target);
    return true;
  }

  /** enemies the special skill can hit now (alive, on the field, targetable) */
  private specialTargets(): BattleUnit[] {
    return this.units.filter(t => t.alive && t.visible && t.targetable && !isPlayerUnit(t) && !hasFlag(t, 'untargetable'));
  }

  /** the special skill button is live: charged, fighting, something to hit */
  canUseSpecial(): boolean {
    return !this.solo && !this.result && this.specialCharge >= 1 && this.phase === BattlePhase.COMBAT && this.specialTargets().length > 0;
  }

  /**
   * Player special skill (Blade Trace), after the mini-game: one hit per trail on every enemy on the field.
   * Trail damage = team average final ATK × strokeAtkPct × that trail's grade multiplier (fixed base damage: no hero
   * crit / gear / skill rank, no gauge for heroes, never reflected). Uses the whole charge. false = not usable now.
   */
  useSpecial(multipliers: number[]): boolean {
    if (!this.canUseSpecial()) return false;
    const heroes = this.units.filter(u => isPlayerUnit(u) && u.heroId);
    const avgAtk = heroes.reduce((a, u) => a + effectiveAttack(u), 0) / Math.max(1, heroes.length);
    const striker = { id: -1, atk: avgAtk, buffs: [] as ActiveBuff[] };
    const targets = this.specialTargets();
    let total = 0;
    for (const m of multipliers.slice(0, this.special.strokes)) {
      for (const t of targets) {
        if (!t.alive) continue;
        const res = DamageResolver.resolve({
          attacker: striker, target: t, baseDamage: avgAtk * this.special.strokeAtkPct * Math.max(0, m),
          damageType: this.special.damageType, sourceId: this.special.id,
        });
        const before = t.hp + t.shield;
        this.applyDamage(t, res.amount, false);
        total += Math.max(0, before - Math.max(0, t.hp) - t.shield);
      }
    }
    this.specialCharge = 0;
    this.metrics.specialUses++;
    this.metrics.specialDamage += total;
    this.metrics.damageDealt += total;
    this.events.push({ type: 'special', skill: this.special.id, multipliers: [...multipliers], targets: targets.length, total });
    return true;
  }

  /** ผู้เล่นกดใช้ท่าไม้ตาย (คืน false ถ้ายังใช้ไม่ได้) */
  requestUlt(id: number): boolean {
    if (this.solo || (this.exclusiveUltimates && this.units.some(v => isPlayerUnit(v) && v.alive && v.ultQueued))) return false;
    const u = this.units.find(x => x.id === id);
    if (!u || !u.alive || !isPlayerUnit(u) || u.mana < u.maxMana || this.result) return false;
    u.ultQueued = true;
    return true;
  }

  /** ท่าไม้ตาย: ใช้เกจเต็ม (ผู้เล่นสั่ง = ขอแค่มีเป้า · ออโต้/ศัตรู = ต้องผ่านเงื่อนไข AI ด้วย) · เกจ = 0 */
  private tryUltimate(u: BattleUnit, manual: boolean): boolean {
    if (u.echo || this.solo) return false;
    if (this.exclusiveUltimates && isPlayerUnit(u) && !u.ultQueued && this.units.some(v => isPlayerUnit(v) && v.alive && v.ultQueued)) return false;
    const t = this.skills.chooseUltimate(u, this.units.find(x => x.id === u.targetId) ?? null, manual);
    if (!t) return false;
    if (this.exclusiveUltimates && playsHero(u)) {
      this.solo = { id: u.id, key: ++this.ultimateSequence, end: this.time + animTiming(u.sprite, 'ult').total };
    }
    u.mana = 0;
    this.skills.use(u, 'ult', this.skills.kit(u).ult, t);
    if (this.solo?.id === u.id) this.solo.end = Math.max(this.solo.end, this.time + u.castLock);
    return true;
  }

  private readonly relicCasts = new WeakSet<object>();

  private procRelic(u: BattleUnit, kind: RelicKind, dst = u): number {
    if (!u.alive || u.echo || (u.artifactCd ?? 0) > 1e-9 || u.mods?.artifact?.kind !== kind) return 0;
    u.artifactCd = RELICS[kind].cd;
    this.events.push({ type: 'artifact', src: u.id, kind, dst: dst.id });
    return RELICS[kind].value[u.mods.artifact.stars - 3] / 100;
  }

  private relicReady(u: BattleUnit, count: number): boolean {
    if (!u.alive || u.echo || (u.artifactCd ?? 0) > 1e-9) return false;
    u.relicHits = (u.relicHits ?? 0) + 1;
    if (u.relicHits < count) return false;
    u.relicHits = 0;
    return true;
  }

  private relicStrike(src: BattleUnit, dst: BattleUnit, kind: 'night_fang' | 'thunder_eye' | 'crimson_thorn', ratio: number): void {
    if (!ratio || !this.isValidTarget(src, dst)) return;
    const hit = DamageResolver.resolve({
      attacker: src, target: dst, sourceId: kind, multiplier: ratio,
      damageType: kind === 'thunder_eye' ? 'MAGIC' : 'PHYSICAL',
      baseDamage: kind === 'crimson_thorn' ? src.def * ratio : undefined,
    });
    this.applyDamage(dst, hit.amount, false, false, src, undefined, true);
  }

  private relicOnDamage(u: BattleUnit): void {
    const kind = u.mods?.artifact?.kind;
    if (kind === 'jade_heart' && this.relicReady(u, 6)) {
      u.jadeGuard = { ratio: this.procRelic(u, kind), remaining: 4 };
    } else if (kind === 'crimson_thorn' && this.relicReady(u, 4)) {
      const foes = this.units.filter(t => this.isValidTarget(u, t))
        .sort((a, b) => distance(u.pos, a.pos) - distance(u.pos, b.pos)).slice(0, 3);
      if (!foes.length) return;
      const ratio = this.procRelic(u, kind, foes[0]);
      for (const foe of foes) {
        if (foe !== foes[0]) this.events.push({ type: 'artifact', src: u.id, kind, dst: foe.id });
        this.relicStrike(u, foe, kind, ratio);
      }
    }
  }

  private relicOnCast(u: BattleUnit, slot: SkillSlot): void {
    const kind = u.mods?.artifact?.kind;
    if (!kind || u.echo || !u.alive || (u.artifactCd ?? 0) > 1e-9 || slot === 'attack') return;
    if (slot === 'ult') {
      if (kind === 'fate_hourglass' && Math.max(u.cd1, u.cd2) > 0) {
        const key = u.cd1 >= u.cd2 ? 'cd1' : 'cd2';
        u[key] -= Math.min(3, u[key] * this.procRelic(u, kind));
      }
      return;
    }
    if (kind === 'star_core' && u.mana < Math.min(u.maxMana, 95)) {
      this.gainMana(u, Math.min(95 - u.mana, Math.round(this.procRelic(u, kind) * 100)));
    }
    if (kind !== 'jade_lotus' && kind !== 'dawn_bell') return;
    const dst = this.alive(u.side).filter(a => !a.echo && (kind === 'jade_lotus' ? a.hp < a.maxHp : a !== u))
      .sort((a, b) => a.hp / a.maxHp - b.hp / b.maxHp)[0];
    if (!dst) return;
    const amount = Math.round(dst.maxHp * this.procRelic(u, kind, dst));
    if (kind === 'jade_lotus') this.heal(dst, amount, u);
    else {
      dst.shield += amount - (dst.bellWard?.amount ?? 0);
      dst.bellWard = { amount, remaining: 5 };
      this.events.push({ type: 'shield', src: u.id, dst: dst.id, amount });
    }
  }

  private pearlHit(src: BattleUnit, dst: BattleUnit, cast: object): void {
    if (this.relicCasts.has(cast)) return;
    const multiplier = this.procRelic(src, 'dragon_pearl', dst);
    if (!multiplier) return;
    this.relicCasts.add(cast);
    const at = { ...dst.pos };
    this.later(0.16, src, () => {
      for (const target of this.alive(foeSideOf(src.side))) {
        if (!this.isValidTarget(src, target) || distance(at, target.pos) > 1) continue;
        const hit = DamageResolver.resolve({ attacker: src, target, multiplier, damageType: 'MAGIC', sourceId: 'dragon_pearl' });
        this.applyDamage(target, hit.amount, false, false, src, undefined, true);
      }
    });
  }

  /**
   * One hit through the DamageResolver (±10% variance, crit ×1.5, statuses) — false = dodged / target gone.
   * Plain damage never interrupts: interrupts are a separate, explicit effect (SkillSystem → interrupt()).
   */
  private hit(
    src: BattleUnit, dst: BattleUnit, mul: number, o: { crit?: boolean; damageType?: DamageKind; sourceId: string; slot?: SkillSlot },
  ): boolean {
    if (!dst.alive || hasFlag(dst, 'untargetable')) return false;
    if (this.dodged(src, dst)) return false;
    // DARK FOG: ranged units only — basic attacks ×0.75, skills / ultimates ×0.85 (melee and healing unaffected)
    if (src.range > 1.5 && o.slot) {
      mul *= modifier(src, o.slot === 'attack' ? 'rangedAttackMultiplier' : 'rangedSkillMultiplier');
    }
    // equipment: Execution (target below 30 % HP) · Mist Hunter (target back from untargetable within 3 s)
    if (src.mods) {
      if (src.mods.execution > 0 && dst.hp < dst.maxHp * 0.3) {
        mul *= 1 + src.mods.execution;
        this.metrics.gearProcs['execution'] = (this.metrics.gearProcs['execution'] ?? 0) + 1;
      }
      if (src.mods.mistHunter > 0 && dst.lastUntargetableAt != null && this.time - dst.lastUntargetableAt <= MIST_HUNTER_WINDOW) {
        mul *= 1 + src.mods.mistHunter;
        this.metrics.gearProcs['mistHunter'] = (this.metrics.gearProcs['mistHunter'] ?? 0) + 1;
      }
    }
    const res = DamageResolver.resolve({
      attacker: src, target: dst, multiplier: mul, damageType: o.damageType ?? 'PHYSICAL',
      sourceId: o.sourceId, variance: this.rng(), crit: !!o.crit, critMultiplier: src.mods?.critMultiplier,
    });
    this.applyDamage(dst, res.amount, res.crit, false, src);
    const kind = src.mods?.artifact?.kind;
    if (kind === 'night_fang' && dst.alive && dst.hp < dst.maxHp * .3 && this.isValidTarget(src, dst)) {
      this.relicStrike(src, dst, kind, this.procRelic(src, kind, dst));
    }
    return true;
  }

  /** evasion (e.g. Nox Shadow Evasion 30%): the attack misses entirely */
  private dodged(src: BattleUnit, dst: BattleUnit): boolean {
    const chance = dodgeChance(dst);
    if (chance <= 0 || this.rng() >= chance) return false;
    this.events.push({ type: 'miss', src: src.id, dst: dst.id });
    return true;
  }

  /** legacy enemy cast skills (meteor) */
  private damage(src: BattleUnit, dst: BattleUnit, mul: number): void {
    this.hit(src, dst, mul, { crit: this.rng() < CRIT_CHANCE, sourceId: 'cast' });
  }

  private applyStatus(dst: BattleUnit, id: string, src: BattleUnit, duration?: number, opts?: StatusApplyOptions): void {
    if (!dst.alive) return;
    let def = this.rankedStatus(SkillSystem.status(id), opts?.modifiers);
    if (src.echo) {
      if (!Number.isFinite(duration ?? def.duration)) duration = 3;
      if (def.stackPolicy === 'STACK_DURATION') def = { ...def, stackPolicy: 'REFRESH_DURATION' };
      if (def.stackPolicy === 'STACK_MAGNITUDE' && !Number.isFinite(def.maxStacks)) def = { ...def, maxStacks: 5 };
    }
    if (src.echo && def.flags?.some(f => ['stun', 'root', 'taunted', 'silence', 'broken'].includes(f)))
      duration = Math.min(duration ?? def.duration, src.echo.maxCrowdControlDuration);
    if (this.resists(dst, def)) {
      this.events.push({ type: 'immune', src: src.id, dst: dst.id, skill: def.name });
      return;
    }
    // equipment resistances shorten harmful statuses on heroes (bleed / poison / root / corruption / stun)
    const resist = dst.mods?.statusResist[def.id as ResistableStatus] ?? 0;
    if (resist > 0) {
      const base = duration ?? def.duration;
      if (Number.isFinite(base)) duration = base * (1 - resist);
    }
    const r = applyBuff(dst, def, src.id, { magnitude: effectiveAttack(src) * (opts?.potency ?? 1), duration });
    // a (re)applied counter stance is armed again
    if (def.counterStatus) for (const b of dst.buffs) if (b.def.id === def.id) b.counterUsed = false;
    // a stun breaks stances (Mirror Stance)
    if (def.flags?.includes('stun')) this.breakStances(dst);
    this.metrics.statusApplied[def.id] = (this.metrics.statusApplied[def.id] ?? 0) + 1;
    this.events.push({ type: 'buff', src: src.id, dst: dst.id, buff: def.id, name: def.name, refreshed: r !== 'applied' });
    if (def.flags?.includes('taunted')) {
      dst.targetId = src.id;
      if (dst.monster) dst.monster.currentTargetId = src.id;
    }
    if (dst.mods?.artifact?.kind === 'soul_lantern' && src.side !== dst.side && !def.buff &&
        !def.flags?.includes('untargetable') && !dst.echo && (dst.artifactCd ?? 0) <= 1e-9) {
      const count = RELICS.soul_lantern.value[dst.mods.artifact.stars - 3] || Infinity;
      if (this.cleanse(dst, dst, count)) this.procRelic(dst, 'soul_lantern');
    }
  }

  /** stun / knockback end every `endOnControl` status of the unit */
  private breakStances(u: BattleUnit): void {
    for (const b of u.buffs.filter(x => x.def.endOnControl)) this.removeStatus(u, b.def.id);
  }

  /** a skill rank's status modifiers (taunt_guard 45 % DR …) → a derived definition with the same id (cached) */
  private statusVariants = new Map<string, import('../../core/models/combat').StatusEffectDefinition>();
  private rankedStatus(def: import('../../core/models/combat').StatusEffectDefinition, mods?: StatusApplyOptions['modifiers']) {
    if (!mods) return def;
    const key = `${def.id}|${JSON.stringify(mods)}`;
    let v = this.statusVariants.get(key);
    if (!v) this.statusVariants.set(key, (v = { ...def, modifiers: { ...def.modifiers, ...mods } }));
    return v;
  }

  /** boss immunities (definition `immune`): STUN (unless the status is boss-valid, e.g. BROKEN) / ROOT / TAUNT */
  private resists(dst: BattleUnit, def: import('../../core/models/combat').StatusEffectDefinition): boolean {
    // stagger resistance (Garrick Hold the Gate): no stun / root while UNSTOPPABLE
    if (hasFlag(dst, 'unstoppable') && (def.flags ?? []).some(f => f === 'stun' || f === 'root')) return true;
    const immune = dst.monster ? this.monsterDefs[dst.monster.definitionId]?.immune : undefined;
    if (!immune?.length || def.bossValid) return false;
    const f = def.flags ?? [];
    return (f.includes('stun') && immune.includes('STUN')) || (f.includes('root') && immune.includes('ROOT')) ||
      (f.includes('taunted') && immune.includes('TAUNT'));
  }

  /** dispel up to `count` debuffs (not buffs, not untargetable seals), newest first */
  private cleanse(src: BattleUnit, dst: BattleUnit, count: number): number {
    if (!dst.alive) return 0;
    const ids = [...new Set(dst.buffs.filter(b => !b.def.buff && !(b.def.flags ?? []).includes('untargetable')).map(b => b.def.id))].reverse();
    const gone = ids.slice(0, count);
    for (const id of gone) this.removeStatus(dst, id);
    if (gone.length) this.events.push({ type: 'cleanse', src: src.id, dst: dst.id, count: gone.length });
    return gone.length;
  }

  private removeStatus(u: BattleUnit, id: string): void {
    if (!hasStatus(u, id)) return;
    u.buffs = u.buffs.filter(b => b.def.id !== id);
    this.events.push({ type: 'buffEnd', dst: u.id, buff: id });
  }

  /** cells a hero can't walk through: hostile heavy bodies (Corrupted Treant) */
  private bodyBlocked(u: BattleUnit): ((c: Cell) => boolean) | undefined {
    const blockers = this.units.filter(b => b !== u && b.alive && b.bodyBlock && (b.side !== u.side || b.footprint));
    if (!blockers.length) return undefined;
    return c => blockers.some(b => occupiesCell(b,c));
  }

  /** Multi-cell bodies reserve all their cells for both teams; the owner may occupy its own anchor. */
  private reservedBodyCell(cell: Cell, owner?: BattleUnit): boolean {
    return this.grid.isReserved(cell) || this.units.some(b => b !== owner && b.alive && b.bodyBlock && b.footprint && occupiesCell(b,cell));
  }

  // Both throne seals are real targets. Only one drives the emperor's attacks and cast gauge.
  private sealCaster?: BattleUnit;

  private shatterSeal(seal: BattleUnit): void {
    const peer = this.units.find(u => u !== seal && u.boss && u.side === seal.side && u.alive);
    if (!peer) return; // last energy seal takes the normal death path
    const state = seal.monster!;
    if (seal.hp > 0 && !peer.targetable) {
      // Both ruby shells are gone. Emit one cut-in and restore both targets on the same hit.
      peer.targetable = true;
      peer.monster!.isTargetable = true;
      this.enterPhase(seal);
      peer.monster!.phaseIndex = state.phaseIndex;
      peer.monster!.cooldownOverride = { ...state.cooldownOverride };
      const transition = this.monsterDefs[state.definitionId].phases![state.phaseIndex - 1].transition;
      if (transition) this.applyStatus(peer, 'phase_shift', peer, transition);
      return;
    }
    seal.targetable = false;
    state.isTargetable = false;
    this.events.push({ type: 'stoneBroken', src: seal.id, core: seal.hp <= 0 });
    if (seal.id === this.focusTargetId) this.clearFocus('dead');
    if (seal !== this.sealCaster) return;
    this.cancelCast(seal, 'phase');
    state.attackToken++;
    if (state.state === 'RECOVERING') {
      peer.monster!.state = 'RECOVERING';
      peer.monster!.recoverTimer = state.recoverTimer;
      peer.monster!.stateTime = state.stateTime;
    }
    state.state = 'SEARCHING';
    state.stateTime = 0;
    state.animationState = 'idle';
    peer.castSkills = seal.castSkills.map(c => ({ ...c }));
    peer.monster!.attackCooldownRemaining = state.attackCooldownRemaining;
    this.sealCaster = peer;
  }

  // ---------------------------------------------------------------- boss phases

  /** HP crossed the next phase threshold: enter it (thresholds in order, once each, never skipped) */
  private enterPhase(u: BattleUnit): void {
    const s = u.monster!;
    const def = this.monsterDefs[s.definitionId];
    const ph = def.phases![s.phaseIndex];
    s.phaseIndex++;
    this.metrics.bossPhaseReached = Math.max(this.metrics.bossPhaseReached, s.phaseIndex);
    this.metrics.bossPhases.push({ index: s.phaseIndex, id: ph.id, at: this.time });
    this.events.push({ type: 'bossPhase', src: u.id, phase: ph.id, label: ph.label, index: s.phaseIndex });
    if (ph.interruptSelf) {
      // immediately clear any cast / idle delay (recovery, hit reaction, pending swing)
      if (u.casting) this.cancelCast(u, 'phase');
      s.recoverTimer = 0;
      s.hurtTimer = 0;
      s.attackToken++;
      s.attackCooldownRemaining = 0;
      if (s.state === 'RECOVERING' || s.state === 'HURT' || s.state === 'ATTACKING' || s.state === 'CASTING') {
        s.state = 'SEARCHING';
        s.stateTime = 0;
        s.animationState = 'idle';
      }
    }
    for (const id of ph.statuses ?? []) this.applyStatus(u, id, u);
    if (ph.transition) this.applyStatus(u, 'phase_shift', u, ph.transition);
    if (ph.cooldownScale != null) {
      s.cooldownScale = ph.cooldownScale;
      for (const cs of u.castSkills) if (cs.cd !== Infinity) cs.cd = Math.min(cs.cd, this.monsterAI.cooldownOf(u, cs.def as MonsterSkillDefinition));
    }
    for (const [id, cd] of Object.entries(ph.cooldownOverride ?? {})) {
      s.cooldownOverride[id] = cd;
      const cs = u.castSkills.find(c => c.def.id === id);
      if (cs) cs.cd = Math.min(cs.cd, cd);
    }
    for (const [from, to] of Object.entries(ph.replaceSkills ?? {})) {
      const cs = u.castSkills.find(c => c.def.id === from), sk = MONSTER_SKILLS[to];
      if (cs && sk) cs.def = sk;
    }
    for (const e of ph.enableSkills ?? []) {
      const sk = MONSTER_SKILLS[e.id];
      if (sk && !u.castSkills.some(c => c.def.id === e.id)) u.castSkills.push({ def: sk, cd: e.firstDelay });
    }
    const adds = ph.summon ? this.summon(u, `phase:${ph.id}`, ph.summon, Infinity) : [];
    if (ph.seal && adds.length) {
      s.seal = { adds: adds.map(a => a.id), ...ph.seal, timer: ph.seal.pulseEvery };
      if (u.casting) this.cancelCast(u, 'phase');
      this.applyStatus(u, 'boss_seal', u);
      s.currentTargetId = null;
      u.targetId = null;
    }
  }

  /** sealed boss: pulse every `pulseEvery` s (pulseAtkPct × ATK to every hero) until the phase adds are dead */
  private updateSeal(u: BattleUnit, dt: number): void {
    const s = u.monster!;
    const seal = s.seal!;
    if (seal.adds.every(id => !this.units.find(x => x.id === id)?.alive)) {
      s.seal = null;
      this.metrics.sealBrokenAt ??= this.time;
      this.removeStatus(u, 'boss_seal');
      this.events.push({ type: 'sealBroken', src: u.id });
      return;
    }
    s.animationState = 'cast';
    if ((seal.timer -= dt) > 0) return;
    seal.timer += seal.pulseEvery;
    this.events.push({ type: 'pulse', src: u.id, name: seal.pulseName });
    for (const h of this.units.filter(t => this.isValidTarget(u, t))) {
      const res = DamageResolver.resolve({ attacker: u, target: h, multiplier: seal.pulseAtkPct, damageType: 'MAGIC', sourceId: 'dark_pulse' });
      this.applyDamage(h, res.amount, false, false, u);
    }
  }

  /** ช่องว่างรอบ ๆ ตำแหน่ง ที่อยู่ไกลจาก `from` ที่สุด (= ด้านหลังเป้าหมาย) */
  private freeCellNear(at: Cell, from: Cell, owner?: BattleUnit): Cell | null {
    const body = this.units.find(b => b.alive && b.footprint && b.pos.r === at.r && b.pos.c === at.c);
    const radius = Math.max(body?.footprint?.cols ?? 1,body?.footprint?.rows ?? 1,owner?.footprint?.cols ?? 1,owner?.footprint?.rows ?? 1);
    const free: Cell[] = [];
    for (let r = at.r-radius; r <= at.r+radius; r++) for (let c = at.c-radius; c <= at.c+radius; c++) {
      const cell = { r,c };
      const fp = owner?.footprint;
      if (fp) {
        let fits = true;
        for (let rr=r-fp.anchorR; rr<r-fp.anchorR+fp.rows; rr++) for (let cc=c-fp.anchorC; cc<c-fp.anchorC+fp.cols; cc++) {
          const part={r:rr,c:cc};
          if (!Grid.inBounds(part) || this.grid.occupants(part).some(id=>id!==owner!.id) || this.reservedBodyCell(part,owner)) fits=false;
        }
        if (!fits || unitDistance({ pos: cell, footprint: fp }, { pos: at }) !== 1) continue;
      }
      if ((r !== at.r || c !== at.c) && this.grid.isFree(cell) && !this.reservedBodyCell(cell) &&
        (!body || unitDistance({ pos: cell },body) === 1)) free.push(cell);
    }
    free.sort((a, b) => distance(b, from) - distance(a, from) || Math.abs(a.r - at.r) - Math.abs(b.r - at.r));
    return free[0] ?? null;
  }

  /** move a unit on the combat grid: blink = instant (fade in), dash = fast visible slide */
  private relocate(u: BattleUnit, cell: Cell, how: 'blink' | 'dash', duration?: number): void {
    if (!this.grid.canEnter(cell) || this.reservedBodyCell(cell,u)) return;
    this.grid.move(u.id, u.pos, cell);
    u.pos = cell;
    if (how === 'blink') {
      u.x = this.flow.formation.originPosition + cell.c;
      u.y = cell.r;
      this.events.push({ type: 'blink', src: u.id });
    } else {
      if (duration != null && duration > 0) u.dashMotion = { fromX: u.x, fromY: u.y,
        toX: this.flow.formation.originPosition + cell.c, toY: cell.r, start: this.time, duration };
      u.dashUntil = this.time + 0.4;
      this.events.push({ type: 'move', src: u.id });
    }
  }

  /** the SkillHost the SkillSystem drives */
  private skillHost(): SkillHost {
    const self = this;
    const foesOf = (u: BattleUnit) => self.units.filter(t => self.isValidTarget(u, t));
    return {
      get time() {
        return self.time;
      },
      rng: () => self.rng(),
      prepareMeleeAttack: (u,t) => self.prepareMeleeAttack(u,t),
      plant: (u, seconds) => self.plantFor(u, seconds),
      emit: e => self.events.push(e),
      foes: u => (self.flow.phase === BattlePhase.COMBAT || self.flow.phase === BattlePhase.WAVE_CLEAR ? foesOf(u) : []),
      allies: u => self.units.filter(a => a.alive && a.side === u.side && a.visible && (a.wave < 0 || a.wave === self.flow.waveIndex)),
      deadAllies: u => {
        const dead = self.units.filter(a => a.side === u.side && a !== u && (a.life === 'DEAD_VISIBLE' || a.life === 'DEAD_HIDDEN') && (a.wave < 0 || a.rival));
        return [...dead.filter(a => a.life === 'DEAD_VISIBLE'), ...dead.filter(a => a.life === 'DEAD_HIDDEN')];
      },
      focus: u => (isPlayerUnit(u) ? self.focusUnit() : null),
      unitById: id => self.units.find(x => x.id === id),
      blinkAllowed: (u, _s, t) => {
        if (!playsHero(u) || u.cls !== 'assassin') return true;
        if (t.hp / t.maxHp <= ASSASSIN_KILL_HP) return true;
        const ok = self.localThreat(u, t.pos, t) <= ASSASSIN_SAFE_THREAT;
        if (!ok) self.metrics.unsafeBlinksSkipped++;
        return ok;
      },
      onDive: (u, t, lock) => {
        if (!playsHero(u)) return;
        u.diveUntil = self.time + lock + DIVE_WINDOW;
        u.diveTargetId = t.id;
      },
      chaseAllowed: (u, f) => {
        if (!playsHero(u)) return true;
        const P = self.positioning;
        if (isRanged(u)) return !!P.firingCell(u, f, { respectLeash: true, maxMove: 3, safeOnly: true });
        const anchor = self.anchorOf(u);
        if (anchor && distance(anchor, f.pos) > P.leashOf(u) + u.range + 1e-9) return false;
        // the tank does not abandon a held frontline to chase a caster
        return u.cls !== 'tank' || !self.units.some(o => o.side !== u.side && self.isValidTarget(u, o) && unitDistance(o, u) <= 1);
      },
      onSkillUse: (u, slot, s) => {
        self.relicOnCast(u, slot);
        if (isPlayerUnit(u) && slot !== 'attack') {
          if (slot === 'ult') self.metrics.unit(u.id).ults++;
          else self.metrics.unit(u.id).skills++;
        }
        if (!isPlayerUnit(u) || slot === 'attack' || self.skills.mode(u, slot) !== 'RESERVE') return;
        if (s.effects.some(e => (e.type === 'DAMAGE' && e.interrupt) || e.type === 'INTERRUPT') &&
          self.units.some(f => f.side !== u.side && f.alive && f.casting && canStopCast(f.casting.def))) self.metrics.reservedSkillHits++;
        else self.metrics.reservedSkillMisses++;
      },
      later: (d, u, fn) => self.later(d, u, fn),
      createField: (u, center, definition, pulse) => self.fields.add(u.id, center, definition, pulse, () => u.alive, u.side),
      shoot: (u, t, slot, sky, onArrive, index, speed) => {
        const flight = (sky ? PROJ_SKY : PROJ_BASE + PROJ_PER_CELL * distance(u.pos, t.pos)) / (speed && speed > 0 ? speed : 1);
        self.events.push({ type: 'projectile', src: u.id, dst: t.id, kind: slot, flight, ...(sky ? { sky } : {}), ...(index ? { index } : {}) });
        self.pending.push({ at: self.time + flight, fn: onArrive, ultimate: self.solo?.id === u.id ? self.solo.key : undefined });
      },
      thunderHit: (src, cast) => {
        if (self.relicCasts.has(cast)) return;
        self.relicCasts.add(cast);
        if (!self.relicReady(src, 5)) return;
        const foes = foesOf(src);
        if (!foes.length) return;
        const dst = foes[Math.floor(self.rng() * foes.length)];
        self.relicStrike(src, dst, 'thunder_eye', self.procRelic(src, 'thunder_eye', dst));
      },
      pearlHit: (src, dst, cast) => self.pearlHit(src, dst, cast),
      hit: (src, dst, mul, o) => self.hit(src, dst, mul, o),
      heal: (dst, amount, src) => self.heal(dst, amount, src),
      applyStatus: (dst, id, src, duration, opts) => self.applyStatus(dst, id, src, duration, opts),
      interrupt: (src, dst, breakPower) => self.tryInterrupt(src, dst, breakPower),
      breakCast: (src, dst, breakPower) => {
        // break-only (Kael Sundering Edge): feeds a breakable cast's gauge, an interruptible cast is not touched
        const c = dst.casting;
        const need = c && !c.def.interruptible && isMonsterSkill(c.def) ? c.def.breakRequired ?? 0 : 0;
        if (need > 0 && dst.alive && breakPower > 0) self.addBreak(src, dst, breakPower, need);
      },
      guarded: u => u.shield > 0 || modifier(u, 'damageTakenMultiplier') < 1,
      knockback: (src, dst, cells) => self.knockback(src, dst, cells),
      shield: (src, dst, amount, duration) => {
        amount = Math.round(amount * (src.echo?.shieldMultiplier ?? 1));
        dst.shield += amount;
        dst.shieldTime = duration;
        self.events.push({ type: 'shield', src: src.id, dst: dst.id, amount });
      },
      cleanse: (src, dst, count) => self.cleanse(src, dst, count),
      removeStatus: (u, id) => self.removeStatus(u, id),
      canRevive: dead =>
        !self.flow.outcome && self.flow.rules.allowRevive && isDead(dead) && self.flow.limitedRevives[dead.side] < self.flow.rules.partyReviveLimit,
      revive: (src, dead, hpPct) =>
        !src.echo && self.reviveHero({ unitId: dead.id, reviveHpPercent: hpPct, sourceUnitId: src.id, sourceId: `ult:${src.heroId ?? src.cls}`, countsTowardLimit: true }).ok,
      freeCellNear: (at, from) => self.freeCellNear(at, from),
      relocate: (u, cell, how, duration) => self.relocate(u, cell, how, duration),
      releaseAction: (u, hold = 0) => {
        u.castLock = hold;
        if (hold > 0) self.plantFor(u, hold);
        else delete u.plant;
        if (self.solo?.id === u.id) self.solo.end = self.time + hold;
      },
      canLand: cell => Grid.inBounds(cell) && self.grid.isFree(cell) && !self.reservedBodyCell(cell),
      basicGauge: u => self.gainMana(u, MANA_PER_ATTACK),
    };
  }

  /**
   * หักโล่ก่อนแล้วค่อยหักเลือด (ดาเมจพิษไม่เพิ่มมานา)
   * - SOUL LINK: `damageTransfer` of the carrier's final damage goes to the link source (no crit / on-hit / chain)
   * - boss phases: a hit never carries the boss past its next phase threshold (phases are never skipped)
   */
  private applyDamage(dst: BattleUnit, total: number, crit: boolean, poison = false, src?: BattleUnit, origin?: DamageOrigin, fromRelic = false): void {
    if (!dst.alive) return;
    const twin = this.sealCaster && dst.boss && dst.side === this.sealCaster.side;
    // Includes delayed hits, DoT and reflect, even if the skill selected both stones before transition.
    if (twin && (!dst.targetable || hasStatus(dst, 'phase_shift'))) return;
    const noTransfer = fromRelic || origin?.kind === 'soulLink' || origin?.kind === 'reflect';
    // equipment Damage Reduction (heroes): every incoming hit / tick
    if (dst.mods?.damageReduction && total > 0) total = Math.max(1, Math.round(total * (1 - dst.mods.damageReduction)));
    if (dst.jadeGuard && total > 0) total = Math.max(1, Math.round(total * (1 - dst.jadeGuard.ratio)));
    if (!noTransfer) {
      const link = dst.buffs.find(b => b.def.damageTransfer);
      const protector = link ? this.units.find(x => x.id === link.sourceId && x.alive) : undefined;
      if (link && protector && protector !== dst) {
        const share = Math.round(total * link.def.damageTransfer!);
        if (share > 0) {
          total -= share;
          // what the protector actually takes of the share (opt-in: Martyr's Veil × 0.85 × his own DR statuses)
          const taken = link.def.damageTransferTaken;
          const landed = taken
            ? Math.max(1, Math.round(share * (taken.mul ?? 1) * (taken.protectorModifiers ? modifier(protector, 'damageTakenMultiplier') : 1)))
            : share;
          this.events.push({ type: 'soulLink', src: dst.id, dst: protector.id, amount: landed });
          this.applyDamage(protector, landed, false, false, src, { kind: 'soulLink' });
        }
        if (total <= 0) return;
      }
    }
    const blocked = Math.min(dst.shield, total);
    let amount = total - blocked;
    dst.shield -= blocked;
    let absorbed = blocked;
    for (const layer of [dst.aegis, dst.bellWard]) {
      if (!layer || !absorbed) continue;
      const spent = Math.min(layer.amount, absorbed);
      layer.amount -= spent;
      absorbed -= spent;
    }
    // the gauge as it stood when the hit landed (the receive-hit gauge below must not complete an emergency revive)
    const gaugeFull = dst.maxMana > 0 && dst.mana >= dst.maxMana;
    const ms = dst.monster;
    const phases = ms ? this.monsterDefs[ms.definitionId]?.phases : undefined;
    if (phases && ms!.phaseIndex < phases.length) {
      const floor = Math.ceil(phases[ms!.phaseIndex].hpBelow * dst.maxHp);
      if (dst.hp > floor && dst.hp - amount < floor) amount = dst.hp - floor;
    }
    dst.hp -= amount;
    if (twin && phases) {
      const next = phases[ms!.phaseIndex];
      if (dst.hp <= (next ? Math.ceil(next.hpBelow * dst.maxHp) : 0)) this.shatterSeal(dst);
    } else if (phases && dst.hp > 0) {
      while (ms!.phaseIndex < phases.length && dst.hp <= phases[ms!.phaseIndex].hpBelow * dst.maxHp + 1e-9) this.enterPhase(dst);
    }
    // receive-hit gauge: +2, at most once per RECEIVE_GAUGE_ICD s (multi-hits can't farm it); DoT gives none
    if (!fromRelic && !poison && amount + blocked > 0 && this.time - dst.lastGaugeHitAt >= RECEIVE_GAUGE_ICD - 1e-9 && dst.maxMana > 0) {
      dst.lastGaugeHitAt = this.time;
      this.gainMana(dst, MANA_PER_HIT);
    }
    if (isPlayerUnit(dst)) {
      this.flow.damageTaken += amount;
      this.metrics.damageTaken += amount;
    } else if ((src != null && isPlayerUnit(src))) {
      this.metrics.damageDealt += amount;
      this.metrics.unit(src.id).dealt += amount;
    }
    // hit reaction: heroes always flinch visually; monsters go through their anti stun-lock rule
    // MIRROR STANCE: part of each direct hit goes back to the attacker as TRUE damage (never reflected again)
    const reflect = Math.max(0, ...dst.buffs.map(b => b.def.modifiers.reflectDamage ?? 0));
    if (reflect > 0 && !poison && !noTransfer && src && src.alive && src !== dst && src.side !== dst.side && amount + blocked > 0) {
      const back = Math.max(1, Math.round((amount + blocked) * reflect));
      this.events.push({ type: 'reflect', src: dst.id, dst: src.id, amount: back });
      this.applyDamage(src, back, false, false, dst, { kind: 'reflect' });
    }
    // COUNTER STANCE (Brace for Impact): the first direct hit from a foe staggers the attacker
    if (!poison && !noTransfer && src && src.alive && src !== dst && src.side !== dst.side && amount + blocked > 0 && dst.hp > 0) {
      const c = dst.buffs.find(b => b.def.counterStatus && !b.counterUsed);
      if (c) {
        c.counterUsed = true;
        this.events.push({ type: 'counter', src: dst.id, dst: src.id, status: c.def.counterStatus!.status });
        this.applyStatus(src, c.def.counterStatus!.status, dst, c.def.counterStatus!.duration);
      }
    }
    // DRAIN (Blood Brand): the status source heals for a share of what it dealt to the carrier
    if (!fromRelic && src && src.alive && src !== dst && amount > 0) {
      const d = dst.buffs.find(b => b.def.drainToSource && b.sourceId === src.id);
      if (d) this.heal(src, amount * d.def.drainToSource!, src);
    }
    // RETALIATION (Blood Debt): each direct foe hit adds a stack; the threshold erupts once and ends the status
    if (!poison && !noTransfer && src && src !== dst && src.side !== dst.side && amount + blocked > 0 && dst.hp > 0) {
      const r = dst.buffs.find(b => b.def.retaliation);
      if (r) {
        const rt = r.def.retaliation!;
        r.debt = (r.debt ?? 0) + 1;
        this.events.push({ type: 'retaliateStack', src: dst.id, dst: src.id, stacks: r.debt, hits: rt.hits, status: r.def.id });
        if (r.debt >= rt.hits) this.retaliate(dst, r);
      }
    }
    const hurt = !poison && dst.hp > 0 && (dst.monster ? this.monsterAI.onHit(dst) : true);
    this.events.push({ type: 'damage', dst: dst.id, amount, crit, blocked, hurt,
      ...(poison ? { poison } : {}), ...(origin ? { origin } : {}) });
    if (!poison && !noTransfer && amount + blocked > 0 && dst.hp > 0 && src && src.side !== dst.side && dst.mods?.artifact) {
      this.relicOnDamage(dst);
    }
    if (!fromRelic && amount > 0 && dst.hp > 0 && dst.hp < dst.maxHp * .4 && dst.mods?.artifact?.kind === 'eternal_aegis') {
      const shield = Math.round(this.procRelic(dst, 'eternal_aegis') * dst.maxHp * (dst.echo?.shieldMultiplier ?? 1));
      if (shield) {
        dst.aegis = { amount: shield, remaining: 5 };
        dst.shield += shield;
        this.events.push({ type: 'shield', src: dst.id, dst: dst.id, amount: shield });
      }
    }
    if (dst.hp <= 0 && gaugeFull && this.emergencyRevive(dst)) return;
    if (dst.hp <= 0) {
      if (!fromRelic && !origin && !poison && src && src.side !== dst.side && src.mods?.artifact?.kind === 'moon_chalice') {
        const ratio = this.procRelic(src, 'moon_chalice');
        if (ratio) {
          this.heal(src, ratio * src.maxHp, src);
          this.gainMana(src, RELICS.moon_chalice.gauge[src.mods.artifact.stars - 3]);
        }
      }
      dst.deathOrder = ++this.deathSeq;
      // death: no targeting / moving / attacking / casting; channel + ult cancelled; out of the targeting pools
      dst.hp = 0;
      dst.alive = false;
      dst.ultQueued = false;
      if (dst.dashMotion || dst.actionFacing?.motion) this.events.push({ type: 'animEvent', src: dst.id, kind: dst.actionFacing?.kind, event: 'DASH_END', name: 'DASH_CANCELLED' });
      delete dst.skillAction;
      delete dst.dashMotion;
      delete dst.actionFacing;
      dst.targetable = false;
      this.cancelCast(dst, 'death');
      if (dst.monster) this.monsterAI.markDead(dst);
      if (dst.id === this.focusTargetId) this.clearFocus('dead');
      for (const o of this.units) if (o.targetId === dst.id) o.targetId = null;
      if (isPlayerUnit(dst)) {
        this.metrics.deaths++;
        this.metrics.unit(dst.id).deaths++;
        if (isRanged(dst) && this.positioning.threatCount(dst.pos, this.positioning.threats(dst)) > 0) this.metrics.rangedDeathsInThreat++;
      }
      this.grid.remove(dst.id, dst.pos);
      if (dst.echo) this.pending.push({ at: this.time + .65, fn: () => { dst.visible = false; dst.life = 'DEAD_HIDDEN'; } });
      if (dst.boss && !isPlayerUnit(dst) && this.metrics.bossDiedAt == null && (!twin || !this.sealCaster?.alive)) {
        this.metrics.bossDiedAt = this.time;
      }
      this.events.push({ type: 'death', dst: dst.id, ...(twin && this.sealCaster?.alive ? { part: true } : {}) });
      this.flow.onDeath(dst);
      if (dst.summonedBy != null) this.onSummonDied(dst);
      // links end with their protector; a fallen boss takes its summons with it
      for (const o of this.units) {
        const links = o.buffs.filter(b => b.def.damageTransfer && b.sourceId === dst.id);
        for (const b of links) this.removeStatus(o, b.def.id);
        // a fallen taunter releases the foes it forced (only its own taunts: another living taunter keeps its hold)
        const taunts = o.buffs.filter(b => b.def.flags?.includes('taunted') && b.sourceId === dst.id);
        if (taunts.length) {
          o.buffs = o.buffs.filter(b => !taunts.includes(b));
          if (!hasStatus(o, taunts[0].def.id)) this.events.push({ type: 'buffEnd', dst: o.id, buff: taunts[0].def.id });
        }
      }
      if (dst.boss) for (const o of this.units.filter(x => x.alive && x.summonedBy === dst.id)) this.applyDamage(o, o.hp, false, true);
    }
  }

  /**
   * EMERGENCY SELF-REVIVAL (`HeroKit.emergencyRevive`): lethal damage on a player hero whose ultimate gauge was full
   * when the hit landed (the caller checks it)
   * consumes the whole gauge and brings it straight back at the configured HP — it never dies, so defeat can't be
   * declared first and nothing leaves the targeting pools for good. Once per battle instance; any action in progress
   * is dropped and the unit stays locked + untargetable for `recovery` s while it gets back up.
   */
  private emergencyRevive(u: BattleUnit): boolean {
    const er = this.skills.kit(u).emergencyRevive;
    if (!er || u.emergencyReviveUsed || !playsHero(u) || u.echo || this.flow.outcome) return false;
    u.emergencyReviveUsed = true;
    u.mana = 0;
    u.ultQueued = false;
    u.hp = Math.max(1, Math.round(u.maxHp * er.hpPct));
    if (u.casting) this.cancelCast(u, 'end');
    delete u.skillAction;
    u.castLock = er.recovery;
    this.plantFor(u, er.recovery);
    this.applyStatus(u, 'untargetable', u, er.recovery);
    this.metrics.revives++;
    this.metrics.unit(u.id).revives++;
    this.events.push({ type: 'revive', src: u.id, dst: u.id, amount: u.hp });
    return true;
  }

  /**
   * RETALIATION eruption: the status ends on the threshold hit (`retaliateStart`, the burst VFX starts); after
   * `retaliation.delay` (its peak) foes around the holder take damage and the holder heals (capped). A holder who falls
   * in between never erupts.
   */
  private retaliate(u: BattleUnit, b: ActiveBuff): void {
    const rt = b.def.retaliation!;
    const stacks = b.debt ?? 0;
    const def = b.def;
    this.removeStatus(u, def.id);
    this.events.push({ type: 'retaliateStart', src: u.id, status: def.id, stacks });
    this.later(rt.delay ?? 0, u, () => {
      const foes = this.units.filter(t => this.isValidTarget(u, t) && unitDistance(t, u) <= rt.radius);
      // status modifiers on the holder (Blood Dominion) scale the eruption and its capped self-heal
      const dmg = rt.damage * modifier(u, 'retaliationDamageMultiplier');
      const healMul = modifier(u, 'retaliationHealMultiplier');
      for (const t of foes) this.hit(u, t, dmg, { damageType: rt.damageType ?? 'PHYSICAL', sourceId: def.id });
      const before = u.hp;
      this.heal(u, u.maxHp * Math.min(rt.healCap * healMul, rt.healPerStack * stacks * healMul), u);
      this.events.push({ type: 'retaliate', src: u.id, status: def.id, stacks, targets: foes.map(t => t.id), healed: u.hp - before });
    });
  }

  private heal(dst: BattleUnit, amount: number, src?: BattleUnit): void {
    if (!dst.alive) return;
    amount *= src?.echo?.healingMultiplier ?? 1;
    // Forest Oblivion: healing received −50% · equipment Healing Received
    amount *= modifier(dst, 'healingReceivedMultiplier') * (dst.mods?.healingReceived ?? 1);
    const a = Math.round(Math.min(amount, dst.maxHp - dst.hp));
    if (a <= 0) return;
    dst.hp += a;
    if (isPlayerUnit(dst)) {
      this.metrics.healing += a;
      if ((src != null && isPlayerUnit(src))) this.metrics.unit(src.id).healed += a;
    }
    this.events.push({ type: 'heal', dst: dst.id, amount: a, ...(src ? { src: src.id } : {}) });
  }

  // ---------------------------------------------------------------- projectiles (colliding)

  private fireProjectile(u: BattleUnit, t: BattleUnit, attack: AttackDefinition, groundWave = false, hitIds?: Set<number>): void {
    const def = PROJECTILES[attack.projectileId ?? ''];
    if (!def) return;
    const dx = t.pos.c - u.pos.c;
    const dy = t.pos.r - u.pos.r;
    const len = Math.hypot(dx, dy) || 1;
    const p: RuntimeProjectile = {
      id: this.seq++,
      defId: def.id,
      attackerId: u.id,
      side: u.side,
      targetId: t.id,
      x: u.pos.c,
      y: u.pos.r,
      vx: (dx / len) * def.speed,
      vy: (dy / len) * def.speed,
      age: 0,
      damage: effectiveAttack(u) * attack.damageMultiplier * def.damageMultiplier,
      sourceId: attack.id,
      ...(def.hits === 'PIERCING' ? { hitIds: hitIds ?? new Set<number>(), wave: this.flow.waveIndex } : {}),
    };
    this.projectiles.push(p);
    if (groundWave) this.events.push({ type: 'groundWave', src: u.id, at: { ...u.pos }, fx: def.fx, speed: def.speed, duration: def.maxLifetime, left: dx < 0 });
    else this.events.push({ type: 'projectile', src: u.id, dst: t.id, kind: 'attack', flight: len / def.speed, pid: p.id });
  }

  /** Swept collision: ordinary bolts stop on first contact; piercing waves hit each eligible target once. */
  private updateProjectiles(dt: number): void {
    if (!this.projectiles.length) return;
    for (const p of [...this.projectiles]) {
      const def = PROJECTILES[p.defId];
      const x0 = p.x, y0 = p.y;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.age += dt;
      const owner = this.units.find(v => v.id === p.attackerId);
      if (!owner || (p.hitIds && (!owner.alive || p.wave !== this.flow.waveIndex))) {
        this.projectiles.splice(this.projectiles.indexOf(p), 1);
        this.events.push({ type: 'projectileExpire', pid: p.id });
        continue;
      }
      const candidates = this.units.filter(v => (p.hitIds ? this.isValidTarget(owner, v) : v.alive && v.targetable && !hasFlag(v, 'untargetable') && v.side !== p.side) && !p.hitIds?.has(v.id) &&
        (def.hits !== 'TARGET' || v.id === p.targetId));
      const struck = candidates.map(v => ({ v, d: segDist(x0, y0, p.x, p.y, v.pos.c, v.pos.r) }))
        .filter(h => h.d <= def.collisionRadius + h.v.collisionRadius).sort((a, b) => a.d - b.d);
      for (const { v: hit } of def.hits === 'PIERCING' ? struck : struck.slice(0, 1)) {
        p.hitIds?.add(hit.id);
        if (def.hits !== 'PIERCING') this.projectiles.splice(this.projectiles.indexOf(p), 1);
        if (!this.dodged(owner, hit)) {
          const res = DamageResolver.resolve({ attacker: owner, target: hit, baseDamage: p.damage, damageType: def.damageType, sourceId: p.sourceId });
          this.events.push({ type: 'projectileHit', pid: p.id, dst: hit.id });
          this.applyDamage(hit, res.amount, false, false, owner);
        }
      }
      if (struck.length && def.hits !== 'PIERCING') continue;
      if (p.age >= def.maxLifetime || p.x < -1 || p.x > BOARD_COLS || p.y < -1 || p.y > LANES) {
        this.projectiles.splice(this.projectiles.indexOf(p), 1);
        this.events.push({ type: 'projectileExpire', pid: p.id });
      }
    }
  }

  // ---------------------------------------------------------------- monster combat context

  /**
   * Target Resolver validity: ALIVE + targetable + hostile + visible on the battlefield + part of the current wave,
   * and only while COMBAT runs. DEAD_VISIBLE / DEAD_HIDDEN / REVIVING are never valid.
   */
  isValidTarget(u: BattleUnit, t: BattleUnit): boolean {
    return (
      t.life === 'ALIVE' && t.alive && t.targetable && t.visible && t.side !== u.side && !hasFlag(t, 'untargetable') &&
      this.flow.phase === BattlePhase.COMBAT && Grid.inBounds(t.pos) &&
      (t.wave < 0 || t.wave === this.flow.waveIndex)
    );
  }

  private combatContext(): CombatContext {
    const self = this;
    return {
      get time() {
        return self.time;
      },
      unit: id => self.units.find(x => x.id === id),
      opponentsOf: u => self.units.filter(t => self.isValidTarget(u, t)),
      alliesOf: u => self.units.filter(a => a.alive && a.side === u.side && (a.wave < 0 || a.wave === self.flow.waveIndex)),
      isValidTarget: (u, t) => self.isValidTarget(u, t),
      prepareMeleeAttack: (u,t) => self.prepareMeleeAttack(u,t),
      plant: (u, seconds) => self.plantFor(u, seconds),
      stepToward: (u, target, goal) => {
        const blocked = self.bodyBlocked(u);
        const step = laneStep(self.grid, u.pos, target, blocked) ?? nextStep(self.grid, u.pos, goal, blocked) ?? greedyStep(self.grid, u.pos, target, blocked);
        if (!step) return false;
        self.walkStep(u, step);
        return true;
      },
      stepAway: (u, threat, keep, range) => {
        const back = isPlayerUnit(u) ? -1 : 1;
        const step = Grid.neighbors(u.pos)
          .filter(c => self.grid.canEnter(c) && !self.bodyBlocked(u)?.(c) && Math.sign(c.c - u.pos.c) === back && distance(c, threat) > distance(u.pos, threat) && distance(c, keep) <= range)
          .sort((a, b) => Math.abs(a.r - u.pos.r) - Math.abs(b.r - u.pos.r))[0];
        if (!step) return false;
        self.walkStep(u, step);
        return true;
      },
      later: (delay, u, fn) => self.later(delay, u, fn),
      meleeHit: (u, t, a) => {
        if (self.dodged(u, t)) return;
        const res = DamageResolver.resolve({ attacker: u, target: t, multiplier: a.damageMultiplier, damageType: a.damageType, sourceId: a.id });
        self.applyDamage(t, res.amount, false, false, u);
        // every Nth successful hit on the same target applies a status (Corrupted Wolf: BLEED on the 3rd bite)
        const n = a.onHitEveryN;
        const st = u.monster;
        if (!n || !st || !t.alive) return;
        if (st.hitStreak.targetId !== t.id) st.hitStreak = { targetId: t.id, count: 0 };
        if (++st.hitStreak.count % n.n === 0) self.applyStatus(t, n.status, u);
      },
      fireProjectile: (u, t, a) => self.fireProjectile(u, t, a),
      startCast: (u, skill, target) => self.beginCast(u, skill, target),
      updateCast: (u, dt) => self.updateCast(u, dt),
      emit: e => self.events.push(e),
      escape: u => {
        if (!u.alive) return;
        self.cancelCast(u, 'end');
        self.grid.remove(u.id, u.pos);
        for (const o of self.units) if (o.targetId === u.id) o.targetId = null;
        if (u.id === self.focusTargetId) self.clearFocus('dead');
        if (u.monster) self.monsterAI.markDead(u);
        self.flow.onEscaped(u);
      },
    };
  }
}

/** distance from point (px,py) to segment (x0,y0)-(x1,y1) */
function segDist(x0: number, y0: number, x1: number, y1: number, px: number, py: number): number {
  const dx = x1 - x0, dy = y1 - y0;
  const len2 = dx * dx + dy * dy;
  const t = len2 ? Math.max(0, Math.min(1, ((px - x0) * dx + (py - y0) * dy) / len2)) : 0;
  return Math.hypot(x0 + t * dx - px, y0 + t * dy - py);
}

/** event list that also notifies subscribers as events happen */
class EventQueue {
  private list: BattleEvent[] = [];
  constructor(private readonly notify: (e: BattleEvent) => void) {}
  push(...events: BattleEvent[]): number {
    for (const e of events) {
      this.list.push(e);
      this.notify(e);
    }
    return this.list.length;
  }
  drain(): BattleEvent[] {
    const out = this.list;
    this.list = [];
    return out;
  }
}
