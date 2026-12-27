import { KINDS } from './artifacts';
import type { RelicKind } from '../models/artifact';
import { approvedMonsterScale } from './monster-display-sizes';
import { DAILY_PATCH_FX } from './daily-dungeon-presentation';
import { bossPoint } from './boss-presentation-scale';
import { SOLAR_FX, SOLAR_PRESENTATION } from './solar-presentation';
/**
 * ข้อมูลแผ่น sprite และเอฟเฟกต์สกิล
 * ทุกแผ่นใช้ช่องกว้าง 132 px สูง 100 px (หรือ cellH), เท้าอยู่ 14 px เหนือขอบล่างช่อง, ตัวละครอยู่กลาง x=66 และหันขวา
 * เอฟเฟกต์ใช้สเกลพิกเซลเดียวกับตัวละคร (1 px ต้นฉบับ = 1.25% ของความกว้างช่องกระดาน)
 */

import { JADECREST_FX, JADECREST_PRESENTATION } from './jadecrest-presentation';
import type { FxTrack } from '../models/fx';
import { AEGIS_S3_TIP_ANCHOR, AEGIS_S3_TIP_MOTION } from './aegis-s3-presentation';
import type { ParticleRef } from './particles';
import { AnimationConfig, SemanticEvent } from '../models/monster';
import { FOREST_ARC_FX } from './forest-arc-art.generated';
import { MONSTER_SKILLS, MONSTERS, PROJECTILES } from './monsters';

/** `cast` = a monster's cast clip, driven by the cast time (see AnimDef.castStart / activate) */
export type SpriteAnim = 'idle' | 'walk' | 'attack' | 'skill' | 'skill2' | 'ult' | 'hurt' | 'die' | 'cast';
export type SkillKind = 'skill' | 'skill2' | 'ult';

/** หนึ่งท่าในแผ่น */
export interface AnimDef {
  row: number;
  frames: number;
  /** เวลาต่อเฟรม (ms) ค่าเริ่มต้น FRAME_MS (ท่ายืน IDLE_FRAME_MS) */
  ms?: number;
  /**
   * walk row: the ground speed (board cells / s) the drawn cycle matches at its `ms` — the battle board scales the cycle
   * by the unit's real speed / pace so the feet keep up with the ground (no moonwalk, no skating). None = fixed rate.
   */
  pace?: number;
  /** walk rows: how many full stride cycles (2 steps each) the row's frames contain — default 1. Vaelric's run row
   *  holds 4 cycles in 25 frames, so one pass of the row covers 4 × RUN_STRIDE of ground */
  cycles?: number;
  /** เฟรมที่ดาเมจเข้า (ตัวเลขดาเมจ/เอฟเฟกต์ที่เป้าขึ้นตรงนี้) */
  hit?: number;
  /** เฟรมที่ตัวละครย้ายตำแหน่ง (วาร์ป) */
  move?: number;
  /** ลำดับเฟรมที่เล่นจริง (ใช้กับท่ายืน: ตัดเฟรมที่กระตุกออกและเรียงให้ต่อเนื่อง) */
  seq?: number[];
  /**
   * choreography of an action clip: ms per `seq` step (hold key poses, drop odd art frames). With it, `events`
   * and `hit` count `seq` steps, not sheet frames, and the clip lasts the sum of `steps`.
   */
  steps?: number[];
  /** ท่าร่าย (castDriven): เฟรม CAST_START / SKILL_ACTIVATE (0-based) — เฟรมระหว่างนั้นยืดให้พอดีเวลาร่าย */
  castStart?: number;
  activate?: number;
  /**
   * Semantic events of a hero clip, as 0-based frames of THIS row (data only — gameplay listens to the events,
   * never to frame numbers): CAST_START, SKILL_ACTIVATE, VFX_SPAWN, PROJECTILE_SPAWN, DAMAGE (= `hit`), IMPACT,
   * RECOVERY_START, ANIMATION_END (default = the clip length). The engine turns them into seconds with `animEvents()`.
   * Projectile skills: a single shot authors PROJECTILE_SPAWN beside DAMAGE. A volley with one DAMAGE marker per shot must
   * not: the engine sends PROJECTILE_SPAWN on each marker, and a second one shows every release FX twice.
   */
  /** one frame (or step; fractions = inside a held step) per event, or a list for repeated events (multi-hit) */
  events?: Partial<Record<SemanticEvent, number | number[]>>;
  /** contact feel when this clip's skill lands (battle page + sprite lab): hit-stop + screen shake — a list = per hit */
  impact?: ImpactFeel | ImpactFeel[];
  /**
   * feel played when one of this clip's events fires (battle page + sprite lab), independent of a hit landing — e.g. a
   * sword slamming the ground on the release of a travelling wave whose damage only lands later
   */
  eventFeel?: Partial<Record<SemanticEvent, ImpactFeel>>;
  /**
   * runtime opacity of the character while this clip plays: [step (fractions ok, same unit as `events`), opacity 0–1]
   * keys, linear between them (e.g. Phantom Step vanishing / reappearing). A blink inside such a clip skips the
   * board's own blink-in fade — the clip draws it.
   */
  opacity?: [number, number][];
  /**
   * runtime root motion of the character while this clip plays: [step, dx, dy] keys in atlas px (dx = forward along
   * the facing, dy = down, so a leap is negative), linear between keys (sample a curve densely for a smooth arc).
   * Moves the drawn sprite only — the unit's cell / the engine never see it (e.g. Thousand Petal leap + dive).
   */
  root?: [number, number, number][];
}

/** hit-stop (the whole board freezes for `hitStopMs` real ms) + a small screen shake */
export interface ImpactFeel {
  hitStopMs?: number;
  shakePx?: number;
  shakeMs?: number;
  /** brief white flash over the board (ms) */
  flashMs?: number;
  /** camera punch-in on the hit (% larger at the peak, eases back over shakeMs) */
  zoomPct?: number;
}

/** Authored presentation cues; per-cast visual RNG never consumes combat randomness. */
export interface SequenceFxCue {
  at: number;
  names: string[];
  /** Optional review variant; omitted in combat. */
  variants?: Record<string, string[]>;
  offset?: [number, number];
  scale?: [number, number];
  track?: FxTrack;
  role?: string;
  floor?: 'source';
  freezeAtStart?: boolean;
  outward?: { cells: number; peak: number; fadeMs: number; attackMs: number; trails: string[] };
}

export interface SheetDef {
  /** Visual size multiplier around the feet; never changes logical range or collision. */
  displayScale?: number;
  /** Monster clip presentation; combat events own cast cancellation and activation, never PNG frame checks. */
  monsterFx?: Record<string, { cast?: string[]; activate?: string[]; tracks?: Record<string,FxTrack> }>;
  /** Contact sparks while the holder actually has a guarding status (rate-limited by the view). */
  damageFx?: Record<string, string>;
  deathFx?: string;
  /** Extra contact strips to warm before the first short-lived effect. */
  preloadFx?: string[];
  /** Optional cap for a large actor’s white contact flash; default .85. */
  hitFlashStrength?: number;

  sequenceFx?: Partial<Record<SkillKind, SequenceFxCue[]>>;
  /** Event-owned dash visuals; both layers follow the caster and stop on actual DASH_END or cancellation. */
  motionFx?: Partial<Record<SkillKind, { start?: string; loop: string }>>;
  /** A weapon that floats beside its owner instead of being drawn in the sheet (Nyra's crystal): the generic companion
   *  controller (battle/render/companion.ts) keeps its idle loop on the owner and takes it away during the clip windows. */
  companion?: CompanionDef;
  cols: number;
  rows: number;
  anims: Partial<Record<SpriteAnim, AnimDef>>;
  /** เอฟเฟกต์ที่เล่นตอนใช้สกิลแต่ละแบบ (คีย์ของ FX) — หลายชั้นได้ (ชาร์จ / VFX หลัก / กระทบ) แต่ละอันบอกเองว่าเกิดตอนไหน */
  fx?: Partial<Record<SkillKind, string | string[]>>;
  /** FX on the caster when a basic attack starts (e.g. a staff glint before the bolt leaves) — FxDef.delayMs times it */
  attackFx?: string[];
  /**
   * named anchors on the hero, [dx, dy] in % of a board cell from the cell centre (same units as FX dx/dy; dx is
   * mirrored with the facing) — e.g. bodyCenter, weaponTip, skillOrigin. FX pick one with `FxDef.anchor`.
   */
  anchors?: Record<string, [number, number]>;
  /** เอฟเฟกต์ที่ตัวเพื่อนตอนได้โล่จากตัวนี้ */
  shieldFx?: string;
  /** เอฟเฟกต์ที่ตัวเพื่อนตอนได้รับฮีลจากตัวนี้ */
  healFx?: string;
  /** One-shot visual when a status applied by this caster succeeds (buff event, after immunity/conditions). */
  appliedStatusFx?: Record<string, string>;
  /** One-shot burst on the holder when this caster's retaliation status erupts (`retaliateStart`), keyed by status id. */
  retaliateFx?: Record<string, string>;
  /** One-shot where this unit appears again after a blink (`blink` event). */
  blinkFx?: string;
  /** FX on this unit when it revives itself (HeroKit.emergencyRevive) — played at its position on the `revive` event */
  selfReviveFx?: string[];
  /** Persistent status visuals, owned by real status presence rather than fixed VFX duration. */
  statusFx?: Record<string, { start?: string; loop: string; /** one-shot when the status ends */ end?: string; accent?: { fx: string; interval: number } }>;
  /** Presentation of this caster's fixed fields. Engine lifecycle events, not animation end, own their lifetime. */
  fieldFx?: { start?: string; loop: string; end?: string; residual?: string;
    /** Defer loop playback until the formation finishes; default preserves existing overlays. */
    loopAfterStart?: boolean;
    wave?: { rain: string; impact: string; leadMs: number; impactCells?: boolean;
      /** rain loops for the whole field (one shower) instead of one wave per pulse */ loop?: boolean;
      /** impact bursts per pulse (rotating cells); default all cells */ impactPerPulse?: number } };
  /** กระสุน (คีย์ของ FX) ของการยิงแต่ละแบบ · an array = one per shot of a multi-shot skill (repeat hit i; the last
   * entry repeats) — e.g. two rapid bolts then the final piercing shot */
  projectile?: Partial<Record<'attack' | SkillKind, string | string[]>>;
  /** ความสูงช่อง (ค่าเริ่มต้น 100) — แผ่นที่มีท่ายกอาวุธสูงใช้ 120 */
  cellH?: number;
  /** ความกว้างช่อง (ค่าเริ่มต้น 132) — บอสตัวใหญ่ใช้ช่องกว้างกว่า สเกลพิกเซลเท่าเดิม */
  cellW?: number;
  /** ท่าร่ายแยกตาม clip ของสกิล (มอนสเตอร์ที่มีหลายสกิล) — ไม่มี = ใช้ anims.cast */
  casts?: Record<string, AnimDef>;
  /** nearest-neighbour rendering (pixel-art sheets) */
  pixelated?: boolean;
}

/** Controller states of a floating companion (debug / tests; the renderer only needs shown vs hidden). */
export type CompanionState = 'Idle' | 'Following' | 'Charging' | 'Aligning' | 'Rushing' | 'Impact' | 'Vanishing' | 'Hidden'
  | 'Manifesting' | 'Descending' | 'Returning' | 'Disabled';
/** What a clip does to the companion. `hide` takes it off its owner (a clip event, or 'cast' = the clip start); `show`
 *  brings it back (a clip event, or 'impact' = the skill's hit landed) after `delay` s; `max` s after hiding it comes
 *  back anyway (interrupt / cancelled event = never stuck hidden). `states` names the controller state per trigger. */
export interface CompanionClip {
  hide: SemanticEvent | 'cast';
  show: SemanticEvent | 'impact';
  delay?: number;
  max: number;
  /** play the vanish FX where the companion was (default true) — off when it turns into a projectile */
  vanish?: boolean;
  states?: Partial<Record<SemanticEvent | 'cast' | 'impact', CompanionState>>;
}
export interface CompanionDef {
  /** idle loop (attached to the owner; bob / rock / glow baked in the strip) */
  loop: string;
  /** one-shot where it dissolves (VANISH) / reforms (REAPPEAR) */
  vanish?: string;
  reappear?: string;
  clips?: Partial<Record<SkillKind, CompanionClip>>;
}

export interface FxDef {
  /** Pixi: an attached FX trails its owner by this time constant (ms) instead of copying the drawn position. */
  followLag?: number;
  /** Visible lower alpha edge for each source frame (pixels); use as the ground pivot. */
  ground?: number[];
  file: string;
  frames: number;
  /** ขนาดช่องของเอฟเฟกต์ในแผ่น (px ต้นฉบับ) */
  w: number;
  h: number;
  frameMs: number;
  /** เล่นที่ตัวผู้ใช้ หรือที่เป้าหมาย (หมุนตามทิศที่พุ่งไป) */
  /** 'allies' = centre of the caster's living team formation (team-wide field, e.g. a healer's ritual) */
  at: 'self' | 'target' | 'allies';
  /** Place a ground effect at the logical footprint centre, independent of its PNG dimensions. */
  groundArea?: 'SQUARE_2' | 'FRONT_3X3' | 'FRONT_RECT_2X3' | 'FRONT_RECT_3X2';
  /** Forward ground shape begins at the leading occupied column, not the authored anchor. */
  groundFromBodyFront?: boolean;
  /** เลื่อนจากกลางช่อง เป็น % ของช่อง (+x ขวา, +y ลง) */
  dx?: number;
  dy?: number;
  /** ขยายเพิ่มจากสเกลปกติ */
  scale?: number;
  /** เอฟเฟกต์ที่เป้าหมาย: หมุนตามทิศ (ค่าเริ่มต้น) หรือแค่กลับซ้าย/ขวาตามทิศผู้ใช้ */
  orient?: 'rotate' | 'flip';
  /** เริ่มเล่นตอนเริ่มท่า (cast), ตอนดาเมจเข้า (impact, ค่าเริ่มต้น) หรือตอน event VFX_SPAWN ของท่า (vfx) */
  on?: 'cast' | 'impact' | 'vfx';
  /**
   * จุดหมุน/จุดยึดของภาพ เป็นสัดส่วนของเฟรม [x, y] (ค่าเริ่มต้น [0.5, 0.5] = กลาง) — จุดนี้วางตรง anchor (dx/dy)
   * และการกลับซ้าย-ขวา/หมุนทำรอบจุดนี้ (เช่น ลำมังกรของไป๋หลง = หางซ้ายกลาง [0.06, 0.5] เกาะปลายทวน)
   */
  pivot?: [number, number];
  /** Layer opacity multiplier, shared by both renderers. */
  opacity?: number;
  /** nearest-neighbour rendering (pixel-art FX) */
  pixelated?: boolean;
  /** the art faces left (e.g. a dragon head looking back at the caster): drawn mirrored so it faces the way the caster faces */
  mirror?: boolean;
  /** An attached effect can track its actor's facing after it spawns. */
  followFacing?: boolean;
  /** spawn on a semantic clip event instead (e.g. CHARGE_START, STRIKE_START) — `eventIndex` for repeated events */
  event?: SemanticEvent;
  eventIndex?: number;
  /** on 'impact': only the n-th hit of a multi-hit skill (0-based) */
  hitIndex?: number;
  /** on 'impact' at 'target': one copy on each unit the hit damaged, at most this many (primary first) */
  perHit?: number | 'all';
  /** Contact layers may require actual affected recipients, without an extra aimed primary. */
  hitsOnly?: boolean;
  /** on 'impact': only on the units this hit struck with a `bonusVsStatus` bonus (e.g. a burst on a marked target) */
  bonusOnly?: boolean;
  /** on 'impact': the opposite — only on the units this hit struck WITHOUT a bonus (the light version of a bonusOnly burst) */
  noBonusOnly?: boolean;
  /** with perHit: leave the primary out (e.g. the light splash heal around the healed ally — the primary has its own FX) */
  exceptPrimary?: boolean;
  /** placed on the owner's named anchor (SheetDef.anchors) + dx/dy */
  anchor?: string;
  /** a segment of a longer strip: first frame + total frames in the file (`frames` = this segment's length) */
  from?: number;
  stripFrames?: number;
  /** release-and-vanish: after the last frame, hold it and fade out over this many ms (no collapse frames) */
  fadeOutMs?: number;
  /** start this many ms after its trigger (hidden until then) — e.g. a contact burst that follows the bash pose */
  delayMs?: number;
  /** play the strip this many times back to back (a looping field, e.g. a bastion that lasts as long as its taunt) */
  repeat?: number;
  /** Presentation-only perpendicular flight bow, in cells; zero at both endpoints. */
  flightArc?: number;
  /** Use the caster's locked facing for the muzzle, even when a split arrow targets behind them. */
  muzzleFacing?: 'caster';
  /**
   * stays on the unit it was placed on and moves with it (an aura / guard / field that lasts while the unit walks).
   * Default: on for a lingering layer on a unit (`repeat` or `fadeOutMs`, at 'self' / 'target'), off otherwise —
   * a slash, wave or burst stays where it happened.
   */
  attach?: boolean;
  /** Hide this loop while the named effect follows the same unit. Status timing stays independent. */
  hiddenBy?: string;
  /**
   * A floor mark of the skill's area (a slam, a field, a rune circle): placed on the unit's LOGICAL lane (`pos.r`), where
   * the engine resolves the area, never on its drawn body — a melee body leans up to half a lane toward a diagonal foe
   * (meleeStandY) and stacked bodies are staggered, so a mark on the body landed a lane off the cells really hit.
   * Default (`fxGround`): `groundArea`, or an `under` layer that does not ride a unit. Body impacts stay on the body.
   */
  onLane?: boolean;
  /** size the frame to this many board cells wide (e.g. an area burst matching the skill's hit area), instead of w × scale */
  fitCells?: number;
  /** Optional independent height in board cells for a rectangular area layer. */
  fitRows?: number;
  /**
   * a link / tether at 'target': drawn from the target back to the caster — pivot on the target end (use pivot [0, y]),
   * rotated toward the caster and stretched lengthwise to their distance (height kept) — e.g. Lucien's Burden Link.
   * With `anchor`, the far end is that point on the caster (a weapon tip) instead of the caster's cell
   */
  span?: boolean;
  /** at 'self': turned from its anchor toward the cast target, along the line the shot will fly (a target may be on another lane) */
  aim?: boolean;
  /** The other depth layer of this effect: spawned and removed together with it (status, field and monster ground effects). */
  pair?: string;
  /** Straight beam shaft: stretch only its length from the anchor to the visible battlefield edge. */
  toBoardEdge?: boolean;
  /** A board-wide effect is vertically centred across the playable lanes. */
  centerOnLanes?: boolean;
  /**
   * per-hit copies (perHit) start when a wave from the caster reaches each unit: extra delay =
   * max(0, distance in cells − `from`) / `speed` (cells/s) — e.g. a pulse on each ally as a heal wave sweeps over it
   */
  arrival?: { from: number; speed: number };
  /** 'under' = drawn below the units (ground aura), default above them */
  layer?: 'under' | 'over';
  /** Pixi renderer: particle presets spawned at the FX's pivot when it starts (data/particles.ts) */
  particles?: ParticleRef[];
  /** 'add' = additive light (glows brighten what is behind instead of covering it) — Pixi blendMode 'add', DOM plus-lighter */
  blend?: 'add';
  /** The strip contains its own bloom. Keep painted details out of Pixi’s second glow pass. */
  bakedBloom?: boolean;
  /** Sample paired strips together on the battle clock, including cut-ins and hit-stop. */
  syncFrames?: boolean;
  /** กระสุน: ทิศที่ภาพวาดชี้อยู่ (องศา, 0 = ขวา, 90 = ลง) — เฟรมสุดท้ายคือตอนกระทบ */
  angle0?: number;
  /** กระสุน: ไม่หมุนตามทิศที่บิน (ดอกบัวลอยตั้งตรงเสมอ) */
  noRotate?: boolean;
  /** กระสุน: เอฟเฟกต์ที่เล่นเพิ่มตรงเป้าเมื่อกระทบ */
  hitFx?: string;
  /**
   * กระสุน: บินเลยเป้าไปอีกกี่ช่องด้วยความเร็วเดิม (ภาพเท่านั้น — ดาเมจยังลงตอนถึงเป้า) เช่นมีดทะลวงแนว
   * ที่ทะลุไปหาตัวหลัง · เฟรมสุดท้าย (จาง) แสดงที่ปลายทาง
   */
  overshoot?: number;
  /**
   * projectiles: where the shot leaves the shooter, as [dx, dy] in % of a cell from the default origin (cell centre,
   * 42 % height) — dx mirrored with the shooter's facing (e.g. a wand tip; Mordrienne S1 Hex Bolt)
   */
  muzzle?: [number, number];
}

/** an FX's drawn width in board cells (before any per-cast scale) */
export const fxWidthCells = (d: FxDef): number => d.fitCells ?? (d.w * PX_TO_CELL * (d.scale ?? 1) * FX_SCALE) / 100;

/** a projectile's start point (board cells): the shooter's cell, moved by the FX `muzzle` mirrored with the facing */
export function projectileOrigin(name: string, from: { x: number; y: number }, toX: number, fallbackFace = 1): { x: number; y: number } {
  const mz = FX[name]?.muzzle;
  if (!mz) return from;
  const face = FX[name]?.muzzleFacing === 'caster' ? fallbackFace : Math.sign(toX - from.x) || fallbackFace;
  return { x: from.x + (face * mz[0]) / 100, y: from.y + mz[1] / 100 };
}

/** เวลาต่อเฟรมปกติ และของท่ายืน (ช้ากว่า ไม่เร่งตามความเร็วการต่อสู้) */
export const FRAME_MS = 85;
export const IDLE_FRAME_MS = 150;

/** สเกลแสดงผล: ความกว้าง 1 px ต้นฉบับ เทียบกับความกว้างช่องกระดาน (%) */
export const PX_TO_CELL = 165 / 132;
/** ขยายเอฟเฟกต์สกิลทั้งหมด และกระสุน (ลูกธนู/ลูกแสง) ให้เห็นชัดบนสนาม */
export const FX_SCALE = 1.5;
export const PROJECTILE_SCALE = 1.3;

// Mirelle painted rework: point with the open grimoire, crystal at 0.34 s, the point played backwards to stance (0.595 s)
const MIRELLE_BASIC_ATTACK: AnimDef = {
  row: 4, frames: 15, ms: 40, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 12, 10, 8, 6, 4, 2, 0],
  steps: [26, 26, 26, 27, 26, 26, 26, 26, 26, 27, 26, 26, 26, 28, 29, 28, 28, 29, 28, 28, 29, 28],
  events: { PROJECTILE_SPAWN: 13, DAMAGE: 13, RECOVERY_START: 16 },
};

// Elira: supplied base and individual skill clips; all skill timings remain provisional review data.
const ELIRA_BASIC_ATTACK: AnimDef = {
  row: 4, frames: 13, ms: 34, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 9, 8, 6, 4, 3, 12, 0],
  steps: [34, 34, 34, 34, 34, 34, 34, 34, 34, 34, 28, 29, 28, 28, 29, 28, 28, 29, 28],
  events: { PROJECTILE_SPAWN: 10, DAMAGE: 10, RECOVERY_START: 13 },
};
/**
 * Shared run cadence (user 2026-10-22: every hero runs with Draeven's rhythm). One walk cycle covers RUN_STRIDE cells of
 * ground, so at the same ground speed every hero completes a cycle in the same time (Draeven: 8 × 85 ms at 1.7 cells/s
 * = 1.156 cells per cycle). `pace` = the ground speed at which the clip plays at its authored rate; the battle page sets
 * playbackRate = measured ground speed / pace (clamped 0.55–1.7). A row holding several stride cycles passes `cycles`, and
 * its frame time is set so the rate stays inside that clamp (Vaelric: 25 frames = 4 cycles at 92 ms → pace ≈ 2).
 */
export const RUN_STRIDE = 1.156;
export const runPace = (frames: number, ms: number, cycles = 1): number =>
  Math.round((RUN_STRIDE * cycles / (frames * ms / 1000)) * 100) / 100;
export const SHEETS: Record<string, SheetDef> = {
  // Draeven Morcant Phase A (user 2026-10-22, tools/sprites/draeven.py): Autosprite sheets mapped to one body scale
  // (idle 80 px), soft alpha (painted art, not pixelated). Skill VFX not supplied yet — all skill timings provisional.
  // Mordrienne Vale Phase A (user 2026-10-26, tools/sprites/mordrienne.py from assets/heroes/Mordrienne): painted art
  // (not pixelated) · idle 78 px · attack / hurt provisional (S1 point → release / death stagger) · S1 / S2 / Ult
  // character clips from the user's sheets (the Ult keeps its baked green wand trail + ground splash) · S1 + S2
  // Timeline Sync done (user 2026-10-26) · Ult VFX (curse field, snake / skull) + sync still to come
  // Sylas Veyrn — The Dusk Reaver (user 2026-10-27, tools/sprites/sylas.py from assets/heroes/Sylas): 23 × 8 cells
  // 260 × 170 (root 130,155, idle body 78 px), painted (not pixelated) · crossbow tips measured on the release frames
  'hero-sylas.png': {
    cols: 23, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -21.5], tipS1: [54, -50.9], tipS2: [53.1, -43.6], tipUlt: [43.4, -31.5] },
    attackFx: ['sy15-atk-loose'],
    projectile: { attack: 'sy15-atk-bolt', skill: 'sy5-s1-moonbolt', skill2: ['sy4-s2-bolt', 'sy4-s2-bolt', 'sy4-s2-final'], ult: 'sy-ult-lance' },
    fx: {
      skill: ['sy5-s1-eclipse', 'sy5-s1-brand'],
      skill2: ['sy4-s2-muzzle1', 'sy4-s2-muzzle2', 'sy4-s2-muzzle3', 'sy4-s2-pin-a', 'sy4-s2-pin-b', 'sy4-s2-burst', 'sy-s2-burst'],
      ult: ['sy-ult-lock', 'sy-ult-aura', 'sy-ult-rings-back', 'sy-ult-rings-front', 'sy-ult-break-back', 'sy-ult-break-front', 'sy-ult-wake',
        'sy-ult-impact', 'sy-ult-flash', 'sy-ult-marked'],
    },
    // Dusk Mark: appears on the hit, lives exactly as long as the status
    statusFx: { dusk_mark: { start: 'sy5-s1-mark-in', loop: 'sy5-s1-mark' } },
    anims: {
      // idle: every 3rd of the 55-frame breathing loop · run: one 16-frame cycle, every 2nd
      idle: { row: 0, frames: 18, ms: 125 }, walk: { row: 1, frames: 8, ms: 85, pace: runPace(8, 85) },
      // hurt: hit → recoil → crouch → rise (source F13–F44) · 0.44 s
      hurt: { row: 2, frames: 11, ms: 40 },
      // basic attack (user: the S1 sprite): aim → release F17 = DAMAGE (the bolt leaves the tip) 0.245 s → lower · 0.635 s
      attack: { row: 3, frames: 12, ms: 50, seq: Array.from({ length: 12 }, (_, i) => i),
        steps: [45, 45, 45, 50, 60, 70, 50, 50, 50, 55, 55, 60], events: { DAMAGE: 5, RECOVERY_START: 7 } },
      die: { row: 4, frames: 19, ms: 70 },
      // S1 Dusk Mark: draw 0–0.20 → aim + AimCharge at the crossbow tip (CHARGE_START 0.20, peak 0.42) → RELEASE
      // 0.51 = DAMAGE (the Dusk Bolt leaves the tip) → flight → hit = damage + Dusk Mark → recovery 0.86 → idle 1.10
      skill: { row: 5, frames: 19, ms: 55, seq: Array.from({ length: 19 }, (_, i) => i),
        steps: [40, 40, 40, 40, 40, 70, 70, 80, 90, 80, 55, 55, 55, 60, 60, 60, 55, 55, 55],
        events: { CAST_START: 0, CHARGE_START: 5, CHARGE_PEAK: 8, DAMAGE: 9, RECOVERY_START: 13 },
        impact: { hitStopMs: 30, shakePx: 2, shakeMs: 100 } },
      // S2 Reaver Volley: draw → aim 0.27 → SHOT 1 0.27 · SHOT 2 0.495 · (a beat longer, user 2026-10-27) SHOT 3 =
      // Final Piercing Shot 0.835 (each DAMAGE = a bolt leaves the tip + its muzzle flash ahead of it) → hold →
      // recovery 0.99 → idle 1.28 · shots 1–2 spark on the target · Marked Burst on the final bolt's hit when the target
      // carries Dusk Mark
      skill2: { row: 6, frames: 21, ms: 55, seq: Array.from({ length: 21 }, (_, i) => i),
        steps: [40, 40, 40, 45, 50, 55, 60, 55, 55, 55, 70, 75, 85, 110, 90, 60, 60, 60, 55, 55, 60],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 5, DAMAGE: [6, 10, 14], RECOVERY_START: 17 },
        impact: [
          { hitStopMs: 0, shakePx: 1, shakeMs: 70 },
          { hitStopMs: 0, shakePx: 1, shakeMs: 70 },
          { hitStopMs: 50, shakePx: 4, shakeMs: 140 },
        ] },
      // Ult Nightfall Execution: draw → kneel → aim (TargetLock on the target from CAST_START) → CHARGE HOLD 0.56–1.76
      // (CrossbowCharge at the tip + ChargeAura around him, peak 1.52) → RELEASE 1.76 = DAMAGE (Execution Bolt) →
      // flight → vortex Impact Burst (+ Marked Execution on a Dusk-Marked target) → re-aim → stand up · idle 2.50
      ult: { row: 7, frames: 23, ms: 60, seq: Array.from({ length: 23 }, (_, i) => i),
        steps: [50, 50, 50, 50, 50, 60, 60, 60, 60, 70, 1200, 90, 70, 70, 70, 80, 50, 50, 50, 50, 50, 50, 60],
        events: { CAST_START: 0, CHARGE_START: 10, CHARGE_PEAK: 10.8, PROJECTILE_SPAWN: 11, DAMAGE: 11, RECOVERY_START: 12 },
        // recoil (user 2026-10-27): the release kicks him back 0.7 cell (56 atlas px, ease-out over ~0.2 s), he holds
        // there, then eases back while standing up (visual root motion — his board cell does not change)
        root: [[0, 0, 0], [11, 0, 0], [11.25, -15.2, 0], [11.5, -27.3, 0], [11.75, -36.8, 0], [12, -43.9, 0], [12.25, -49, 0], [12.5, -52.4, 0], [12.75, -54.5, 0], [13, -55.6, 0], [13.25, -55.9, 0], [13.5, -56, 0], [15.5, -56, 0], [16.2, -54.4, 0], [16.9, -50.2, 0], [17.6, -43.9, 0], [18.3, -36.3, 0], [19, -28, 0], [19.7, -19.7, 0], [20.4, -12.1, 0], [21.1, -5.8, 0], [21.8, -1.6, 0], [22.5, 0, 0]],
        // the release itself shakes the screen (PROJECTILE_SPAWN: a projectile skill never sends a DAMAGE clip event);
        // the hit lands harder and longer
        eventFeel: { CHARGE_PEAK: { zoomPct: 2, shakeMs: 240 }, PROJECTILE_SPAWN: { shakePx: 7, shakeMs: 220, flashMs: 70 } },
        impact: { hitStopMs: 130, shakePx: 12, shakeMs: 420, flashMs: 180, zoomPct: 6 } },
    },
  },
  'hero-mordrienne.png': {
    cols: 31, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    attackFx: ['mo15-atk-flick'],
    projectile: { attack: 'mo15-atk-ember', skill: 'mo5-s1-skull' },
    fx: { skill: ['mo5-s1-gather', 'mo5-s1-brand'], skill2: ['mo6-s2-eye', 'mo6-s2-gaze-back', 'mo6-s2-gaze-front', 'mo-s2-tip1', 'mo-s2-tip2'],
      ult: ['mo9-ult-conjure-back', 'mo9-ult-conjure-front', 'mo9-ult-rise-back', 'mo9-ult-rise-front'] },
    // House of Ashes field: the loop + end fade are owned by the engine FIELD (start = activation peak, 6 s)
    fieldFx: { loop: 'mo9-ult-hold-front', end: 'mo9-ult-fall-front' },
    // Hex Mark: appears on the hit and lives exactly as long as the status
    statusFx: { hex_mark: { start: 'mo5-s1-mark-in', loop: 'mo5-s1-mark' } },
    anims: {
      // idle (user 2026-10-27): the new wand-forward sheet, 18 frames (every 2nd of 36) — one loop 2.16 s
      idle: { row: 0, frames: 18, ms: 120 }, walk: { row: 1, frames: 8, ms: 85, pace: runPace(8, 85) },
      // hurt (user 2026-10-27, own sheet): hit → recoil → recover to standing · 0.45 s
      hurt: { row: 2, frames: 8, ms: 60, seq: Array.from({ length: 8 }, (_, i) => i), steps: [50, 60, 70, 60, 50, 50, 50, 60] },
      // provisional: S1 point → raise → thrust → spark F14 (bolt released) → recover · 0.74 s
      attack: { row: 3, frames: 10, ms: 70, seq: Array.from({ length: 10 }, (_, i) => i),
        steps: [70, 80, 70, 60, 70, 90, 80, 70, 70, 80], events: { DAMAGE: 4, RECOVERY_START: 6 } },
      die: { row: 4, frames: 14, ms: 80 },
      // S1 Ashen Mark — Timeline Sync (user 2026-10-26): idle 0.00 → aim + CastCharge at the wand tip 0.05 (CAST_START)
      // → wand-release frame (source F13) 0.30 s = DAMAGE → the Hex Bolt leaves the tip (muzzle) → flight → hit =
      // magic damage + Hex Mark status + HexMark VFX → recovery 0.71 s → idle 1.11 s
      skill: { row: 5, frames: 17, ms: 60, seq: Array.from({ length: 17 }, (_, i) => i),
        steps: [50, 45, 45, 45, 55, 60, 120, 80, 70, 70, 70, 60, 60, 60, 60, 70, 90],
        events: { CAST_START: 1, ANTICIPATION_PEAK: 5, STRIKE_START: 6, DAMAGE: 6, RECOVERY_START: 11 } },
      // S2 Cinderbind Hex — Timeline Sync (user 2026-10-26): idle 0.00 → 0.05 animation begins → STRIKE 1 (source
      // F13) 0.40 s = GroundHexSpawn under the target area (VFX_SPAWN #0) → wand spin 0.65 s = GroundHexLoop charging
      // on the same ground point (CHARGE_START, no damage) → STRIKE 2 (source F32) 1.27 s = the loop ends and the
      // HexActivationBurst erupts on the same centre (VFX_SPAWN #1) → burst peak 1.37 s = MAIN HIT (DAMAGE: magic AoE +
      // Slow + ATK / Cast Speed down, Root if already Hex Marked) → burst decays (no second impact VFX) → recovery
      // 1.46 s → idle 1.89 s
      skill2: { row: 6, frames: 30, ms: 60, seq: Array.from({ length: 30 }, (_, i) => i),
        steps: [50, ...Array(7).fill(50), 100, 50, 50, 50, ...Array(6).fill(70), 50, 50, 50, 50, 100, 90,
          70, 70, 70, 70, 70, 80],
        events: { CAST_START: 1, STRIKE_START: [7, 21], VFX_SPAWN: [8, 22], CHARGE_START: 12, DAMAGE: 23, IMPACT: 23,
          RECOVERY_START: 24 },
        impact: { hitStopMs: 40, shakePx: 3, shakeMs: 120 } },
      // Ult House of Ashes — Timeline Sync (user 2026-10-27): idle 0.00 → 0.05 draw the circle (CAST_START, MagicCircleDraw
      // at the drawn circle) → raise 1.03 (CHARGE_START, ChargeHold at the wand tip) → HOLD 1.21–1.66 → over the head =
      // charge peak (CHARGE_PEAK 1.96, hold +0.3 s in revision #2) → wand down 2.14 (STRIKE_START, the charge collapses)
      // → wand on the ground 2.32 = activation (VFX_SPAWN: FieldActivationBurst on the target field, the cast aura
      // fades) → burst peak 2.57 = DAMAGE: the field opens (opening pulse = initial damage + Ash Curse, + Hex Mark bonus
      // burst) → the burst settles into the House of Ashes loop (fieldFx, owned by the FIELD) · recovery from 2.41,
      // idle 2.73 — the field stays on its own
      ult: { row: 7, frames: 31, ms: 70, seq: Array.from({ length: 31 }, (_, i) => i),
        steps: [50, ...Array(14).fill(70), 60, 60, 60, 750, 60, 60, 60, 45, 45, 45, 45, 90, 80, 80, 80, 80],
        events: { CAST_START: 1, CHARGE_START: 15, CHARGE_PEAK: 19, STRIKE_START: 22, VFX_SPAWN: 26, RECOVERY_START: 27,
          DAMAGE: 29, IMPACT: 29 },
        eventFeel: { VFX_SPAWN: { hitStopMs: 0, shakePx: 3, shakeMs: 100 } },
        impact: { hitStopMs: 80, shakePx: 6, shakeMs: 200, flashMs: 100 } },
    },
  },
  // Lucien Valthorne — The Black Saint (user 2026-10-28, tools/sprites/lucien.py + lucien_vfx.py from
  // assets/heroes/Lucien): painted art (not pixelated) · idle 78 px · 28 × 8 cells · the S1 / S2 / Ult rows come from the
  // user's own staff-raise sheets · VFX from hearth_miracle.py for skills and lucien_vfx.py for basics · timings provisional (no
  // Timeline Sync yet) · normal attack = staff glint + dark-sacred bolt (procedural `lu-bolt`)
  'hero-lucien.png': {
    cols: 28, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    projectile: { attack: 'lu15-atk-bead' },
    attackFx: ['lu15-atk-crown'],
    fx: { skill: ['lu-s1-cross', 'lu6-s1-chalice-back', 'lu6-s1-chalice-front', 'lu6-s1-thorns-back', 'lu6-s1-thorns-front'],
      skill2: ['lu7-s2-veil-back', 'lu7-s2-veil-front', 'lu7-s2-thread', 'lu7-s2-heart'],
      ult: ['lu7-ult-wings', 'lu-ult-staff', 'lu7-ult-dawn', 'lu7-ult-tide', 'lu7-ult-feather'] },
    anims: {
      idle: { row: 0, frames: 16, ms: 125 }, walk: { row: 1, frames: 15, ms: 60, pace: runPace(15, 60) },
      hurt: { row: 2, frames: 13, ms: 35 },
      // staff push: the glint gathers on the staff head (CAST_START + 120 ms) → the bolt leaves it at F8 (0.32 s)
      attack: { row: 3, frames: 19, ms: 40, events: { CAST_START: 0, DAMAGE: 8, RECOVERY_START: 11 } },
      die: { row: 4, frames: 22, ms: 70 },
      // S1 Black Benediction: raise the staff (StaffCross grows on its head) → staff up = the heal lands on the ally
      // (0.27 s, DAMAGE) + Burden gain on Lucien → the cross stays until the staff is planted · 1.22 s
      skill: { row: 5, frames: 27, ms: 45, events: { CAST_START: 0, ANTICIPATION_PEAK: 6, DAMAGE: 6, IMPACT: 6, RECOVERY_START: 14 } },
      // S2 Martyr's Veil: the link reaches out as he lifts the staff (CHARGE_START 0.19 s: LinkSource on the ally +
      // the Burden Link tether ally → Lucien) → staff upright = the link holds (DAMAGE 0.58 s: veil + 2 Burden,
      // BurdenAbsorb on Lucien) → lower → 1.79 s
      skill2: { row: 6, frames: 28, ms: 64, events: { CAST_START: 0, CHARGE_START: 3, DAMAGE: 9, IMPACT: 9, RECOVERY_START: 20 } },
      // Ult Black Miracle: entry 0–0.40 → raise (CHARGE_START: sacred ash aura under him, StaffCharge on the staff
      // head) → staff up 1.00 (CHARGE_PEAK) → hold / prayer → release 2.30 = DAMAGE (all Burden consumed: team heal +
      // ward + recovery · BurdenRelease on him → at its peak (frame 10, +0.30 s) ONE healing wave expands from him over
      // the allied side · each healed ally gets BurdenRelease when the wave reaches it) → lower → 3.60
      ult: { row: 7, frames: 26, ms: 100, seq: Array.from({ length: 26 }, (_, i) => i),
        steps: [...Array(4).fill(100), ...Array(7).fill(86), ...Array(5).fill(260), ...Array(8).fill(100), 250, 250],
        events: { CAST_START: 0, CHARGE_START: 4, CHARGE_PEAK: 11, FINAL_ANTICIPATION: 15, DAMAGE: 16, IMPACT: 16,
          RECOVERY_START: 24 },
        impact: { hitStopMs: 0, shakePx: 3, shakeMs: 150, flashMs: 120 } },
    },
  },
  'hero-draeven.png': {
    // cell 290 wide (root 145, 155): the S2 burst / impact disc reach 140 px ahead of the feet
    cols: 28, rows: 8, cellW: 290, cellH: 170,
    fx: { skill: ['dr7-s1-lead-back', 'dr7-s1-lead-front'], skill2: ['dr6-s2-well-back', 'dr6-s2-well-front', 'dr6-s2-claw'],
      ult: ['dr6-ult-oath-back', 'dr6-ult-oath-front', 'dr-ult-sword', 'dr6-ult-crown-back', 'dr6-ult-crown-front'] },
    // S1 Blood Debt (user 2026-10-26): the loop follows the real status; the eruption starts on the threshold hit
    statusFx: { blood_debt: { loop: 'dr7-s1-debt-front' }, sovereign_dominion: { loop: 'dr-ult-dominion' } },
    retaliateFx: { blood_debt: 'dr7-s1-reprisal-front' },
    attackFx: ['dr15-atk-spill'],
    anims: {
      idle: { row: 0, frames: 12, ms: 160 }, walk: { row: 1, frames: 8, ms: 85, pace: runPace(8, 85) },
      // provisional: the stagger at the start of the death sheet (no hurt clip supplied)
      hurt: { row: 2, frames: 3, ms: 90, seq: [0, 1, 2, 1, 0], steps: [60, 80, 140, 80, 80] },
      // 19 of the 21 attack frames (the held thrust 12 / 14 skipped) = 0.8 s · damage on the slash F9 (0.34 s)
      attack: { row: 3, frames: 21, ms: 40, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 17, 18, 19, 20],
        steps: [45, 40, 40, 40, 40, 40, 35, 30, 30, 35, 60, 55, 45, 45, 40, 40, 40, 40, 60],
        events: { DAMAGE: 9, IMPACT: 9, RECOVERY_START: 12 } },
      die: { row: 4, frames: 14, ms: 80 },
      // S1 Blood Debt: open-hand beckon taunt (28 frames × 57 ms = 1.6 s); the taunt lands at the full beckon F12
      skill: { row: 5, frames: 28, ms: 57, events: { CAST_START: 0, SKILL_ACTIVATE: 12, DAMAGE: 12, RECOVERY_START: 21 } },
      // S2 Sovereign's Reprisal (user sheet 2026-10-22, baked slash / burst kept — user 2026-10-26 review: use the
      // original S2 clip, hold the charge at F12): raise → sword drawn back = source frame 12 (row step 5) HELD 450 ms
      // under the charge swirl → forward release F9 (STRIKE) → the baked burst + Crimson Wave F1 + DAMAGE at step 11
      // (0.98 s) → crouched follow-through → back to stance. 1.83 s
      skill2: { row: 6, frames: 27, ms: 50, seq: Array.from({ length: 27 }, (_, i) => i),
        steps: [50, 50, 50, 50, 50, 450, 50, 60, 90, 40, 40, 50, 60, 60, 50, 50, 50, 50, 55, 55, 55, 55, 55, 55, 55, 55, 60],
        events: { CAST_START: 0, CHARGE_START: 5, STRIKE_START: 9, VFX_SPAWN: 11, DAMAGE: 11, IMPACT: 11, RECOVERY_START: 16 },
        impact: { hitStopMs: 50, shakePx: 4, shakeMs: 140 } },
      // Ult Blood Dominion (user 2026-10-26): Ready → momentum swing (wind-up, NO hit) → sword raised to the horizontal
      // wind-up F15 = CHARGE 0.60 s, held 0.35 s (body + sword aura build) → STRIKE 0.95 s → heavy downward slam, ground
      // contact F18 = FINAL DAMAGE 1.10 s (Final Impact F1 at max size) → recovery to 1.80 s → Blood Dominion buff
      ult: { row: 7, frames: 28, ms: 50, seq: Array.from({ length: 28 }, (_, i) => i),
        steps: [53, 53, 53, 34, 34, 34, 34, 34, 34, 34, 34, 34, 45, 45, 45, 350, 75, 75, 70, 70, 70, 70, 70, 70, 70, 70, 70, 70],
        events: { CAST_START: 0, CHARGE_START: 15, CHARGE_PEAK: 15.99, STRIKE_START: 16, DAMAGE: 18, IMPACT: 18, RECOVERY_START: 20 },
        impact: { hitStopMs: 90, shakePx: 8, shakeMs: 240, flashMs: 120 } },
    },
  },
  // Supplied base clips, S1, S2 and Ultimate; original baked normal-attack FX remain intact.
  // User 2026-10-20: retain the original baked basic slash/flash, no destructive separation.
  'hero-vaelric.png': {
    cols: 28, rows: 8, cellW: 260, cellH: 170, pixelated: true,
    attackFx: ['vn15-atk-ink'],
    anims: {
      idle: { row: 0, frames: 28, ms: 85 }, walk: { row: 1, frames: 25, ms: 92, cycles: 4, pace: runPace(25, 92, 4) },
      hurt: { row: 2, frames: 25, ms: 25 }, die: { row: 4, frames: 25, ms: 65 },
      attack: { row: 3, frames: 25, ms: 35, events: { DAMAGE: 8, IMPACT: 8, RECOVERY_START: 15 } },
      // Supplied S1, provisional review: F8 is held for the complete 300ms timed dash; F9 starts on arrival.
      skill: { row: 5, frames: 25, ms: 30, seq: Array.from({ length: 25 }, (_, i) => i),
        steps: [40, 40, 40, 40, 40, 50, 50, 300, ...Array(17).fill(30)], move: 7,
        events: { CAST_START: 0, DASH_START: 7, DASH_END: 8, DAMAGE: 8, IMPACT: 8, RECOVERY_START: 15 } },
      skill2: { row: 6, frames: 25, ms: 50,
        events: { CAST_START: 0, STRIKE_START: 7, DAMAGE: [8, 13, 18], IMPACT: [8, 13, 18], RECOVERY_START: 19 } },
      // User 2026-10-21: prepare during the reverse retreat; charge immediately at its800ms end.
      // F10 silence is exactly 300 ms. Recovery and the 12-frame final impact run independently.
      ult: { row: 7, frames: 17, ms: 50, seq: Array.from({ length: 17 }, (_, i) => i),
        steps: [450, ...Array(6).fill(50), 2570, 150, 300, ...Array(7).fill(50)],
        opacity: [[0,1],[.319999/.45,1],[.32/.45,0],[.399999/.45,0],[.4/.45,.12],[6.4,1],
          [7+.77/2.57,1],[7+.93/2.57,0],[7.999999,0],[8,1],[17,1]],
        // Stage the one finishing turn before F9 so the50ms engine cannot reveal it facing inward.
        events: { CAST_START: 0, VANISH_START: .32/.45, REAPPEAR_START: [.4/.45,7+2.52/2.57],
          CHARGE_START: 7+.05/2.57, VFX_SPAWN: 10, DAMAGE: 13.2, IMPACT: 13.2, RECOVERY_START: 10 } },
    },
    sequenceFx: { ult: [
      { at: 0, names: ['vn-ult-retreat'], role: 'retreat', freezeAtStart: true,
        track: { durationMs: 400, alpha: [[0,1],[400,1]] } },
      { at: .4, names: ['vn-ult-retreat'], role: 'retreat', freezeAtStart: true,
        track: { durationMs: 400, frames: Array.from({ length: 10 }, (_, i): [number, number] => [40*i, 9-i]), alpha: [[0,1],[400,1]] } },
      { at: .8, names: ['vn9-ult-surge-back'], role: 'charge', track: { durationMs: 1120, alpha: [[0,1],[1120,1]] } },
      { at: .8, names: ['vn9-ult-surge-front'], role: 'charge', track: { durationMs: 1120, alpha: [[0,1],[1120,1]] } },
      { at: 1.92, names: ['vn9-ult-eclipse-back'], role: 'aura', track: { durationMs: 2010, alpha: [[0,1],[2010,1]] } },
      { at: 1.92, names: ['vn9-ult-eclipse-front'], role: 'aura', track: { durationMs: 2010, alpha: [[0,1],[2010,1]] } },
      ...[0,.18,.36,.58,.82,1.05].map(beat => ({ at: 1.92+beat,
        names: Array.from({ length: 6 }, (_, n) => `vn-ult-phantom-${n+1}`),
        scale: [.9,1] as [number,number],
        outward: { cells: 2, peak: 3.93, fadeMs: 400, attackMs: 120,
          trails: Array.from({length:5},(_,n)=>`vn-ult-dash-${n+1}`) },
      })),
      { at: 3.32, names: ['vn-ult-return-full'], variants: { short: ['vn-ult-return-short'] }, role: 'return',
        track: { durationMs: 240, alpha: [[0,.9],[160,.85],[240,0]] } },
      { at: 3.93, names: ['vn9-ult-burial-back'], role: 'impact', track: { durationMs: 1400, alpha: [[0,1],[1400,1]] } },
      { at: 3.93, names: ['vn9-ult-burial-front'], role: 'impact', track: { durationMs: 1400, alpha: [[0,1],[1400,1]] } },
    ] },
    motionFx: { skill: { start: 'vn-s1-main', loop: 'vn-s1-loop' } },
    fx: { skill: ['vn5-s1-mirror'], skill2: ['vn7-s2-requiem-back', 'vn7-s2-requiem-front'] },
  },
  // Elira painted rework (user 2026-12-11, tools/sprites/elira_v2.py): old event times kept so the el-* VFX stay in sync
  'hero-elira.png': {
    cols: 21, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    anims: {
      idle: { row: 0, frames: 14, ms: 140 },
      walk: { row: 1, frames: 8, ms: 75, pace: runPace(8, 75) },
      hurt: { row: 2, frames: 14, ms: 30 },
      // Light bolt leaves the staff gem at 0.34 s (staff raised → pointed), the raise played backwards to come down.
      attack: ELIRA_BASIC_ATTACK,
      die: { row: 3, frames: 21, ms: 60 },
      // S1: staff drawn in to pray, ring 0.167 s, heal 0.50 s, recovery 0.667 s, end 0.833 s.
      skill: { row: 5, frames: 14, ms: 42, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 9, 5, 3, 0],
        steps: [42, 42, 41, 42, 42, 41, 42, 42, 41, 42, 41, 42, 84, 83, 41, 42, 42, 41],
        events: { CAST_START: 0, VFX_SPAWN: 4, SKILL_ACTIVATE: 12, DAMAGE: 12, RECOVERY_START: 14 } },
      // S2: hand forward, shield 0.50 s, recovery 0.667 s, end 0.833 s.
      skill2: { row: 6, frames: 11, ms: 63, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 5, 3, 10, 0],
        steps: [62, 63, 63, 62, 62, 63, 63, 62, 84, 83, 41, 42, 42, 41],
        events: { CAST_START: 0, SKILL_ACTIVATE: 8, DAMAGE: 8, RECOVERY_START: 10 } },
      // Ult: kneels in prayer, charge 0.083 s, sanctuary 0.50 s, recovery 0.667 s, end 0.833 s.
      ult: { row: 7, frames: 12, ms: 52, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 7, 5, 3, 0],
        steps: [42, 41, 52, 52, 52, 53, 52, 52, 52, 52, 84, 83, 41, 42, 42, 41],
        events: { CAST_START: 0, CHARGE_START: 2, SKILL_ACTIVATE: 10, DAMAGE: 10, RECOVERY_START: 12 } },
    },
    attackFx: ['el15-atk-kindle'],
    projectile: { attack: 'el15-atk-star' },
    fx: { skill: ['el6-s1-wick', 'el6-s1-lantern-back', 'el6-s1-lantern-front'], skill2: ['el6-s2-wings-back', 'el6-s2-wings-front'], ult: 'el9-ult-gather' },
    fieldFx: { start: 'el9-ult-rise-front', loop: 'el9-ult-hold-front', end: 'el9-ult-leave-front', loopAfterStart: true },
  },
  // Sylvara painted rework (user 2026-12-10, assets/heroes/SylvaraV2): tools/sprites/sylvara_v2.py. Old event times kept.
  // S1 uses the basic-attack sheet with a longer held draw + its own emerald charge VFX; S2 kneels (own sheet) + leaf aura.
  'hero-sylvara.png': {
    cols: 35, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22], ultNock: [26.25, -70.25], arrowTip: [50, -47.75], s2Grip: [35, -26.5] },
    anims: {
      idle: { row: 0, frames: 28, ms: 120 },
      walk: { row: 1, frames: 16, ms: 45, pace: runPace(16, 45) },
      hurt: { row: 2, frames: 14, ms: 35 },
      die: { row: 3, frames: 23, ms: 60 },
      // draw → release 0.34 s → settle
      attack: { row: 4, frames: 28, seq: Array.from({ length: 28 }, (_, i) => i),
        steps: [23, 22, 23, 23, 22, 23, 23, 22, 23, 23, 22, 23, 23, 22, 23, 20, 19, 20, 19, 20, 20, 19, 20, 20, 19, 20, 19, 20],
        events: { PROJECTILE_SPAWN: 15.0, DAMAGE: 15.0, RECOVERY_START: 19.333 } },
      // S1 Emerald Piercer: slower draw, charge 0.12 → peak 0.43 → release 0.50 s (as before)
      skill: { row: 5, frames: 32, seq: Array.from({ length: 32 }, (_, i) => i),
        steps: [21, 21, 21, 21, 21, 20, 21, 21, 21, 21, 21, 34, 34, 33, 34, 34, 33, 34, 34, 26, 25, 26, 25, 26, 26, 25, 26, 26, 25, 26, 25, 26],
        events: { CAST_START: 0, CHARGE_START: 5.739, CHARGE_PEAK: 16.926, PROJECTILE_SPAWN: 19.0, DAMAGE: 19.0, IMPACT: 19.0, RECOVERY_START: 25.52 } },
      // S2 Verdant Snare: kneel + deep draw, release 0.333 s (as before) → rise
      skill2: { row: 6, frames: 29, seq: Array.from({ length: 29 }, (_, i) => i),
        steps: [24, 24, 23, 24, 24, 24, 23, 24, 24, 24, 24, 23, 24, 24, 33, 34, 33, 33, 34, 33, 33, 34, 33, 33, 34, 33, 33, 34, 33],
        events: { CAST_START: 0, CHARGE_START: 2.523, PROJECTILE_SPAWN: 14.0, DAMAGE: 14.0, IMPACT: 14.0, RECOVERY_START: 21.5 } },
      // Ult: aim up, release 0.70 s, field 1.20 s (as before); the painted flying arrow is removed (sw-ult-ascent draws it)
      ult: { row: 7, frames: 35, seq: Array.from({ length: 35 }, (_, i) => i),
        steps: [80, 41, 42, 41, 41, 42, 41, 41, 42, 41, 41, 42, 41, 41, 42, 41, 17, 16, 17, 17, 16, 17, 50, 50, 50, 50, 50, 50, 50, 50, 40, 40, 40, 40, 40],
        events: { CAST_START: 0, CHARGE_START: 1.0, PROJECTILE_SPAWN: 16.0, SKILL_ACTIVATE: 30.0, DAMAGE: 30.0, RECOVERY_START: 30.0 } },
    },
    attackFx: ['sw9-atk-loose'],
    projectile: { attack: 'sw9-atk-shaft', skill: 'sw5-s1-thorn', skill2: 'sw-s2-projectile' },
    fx: { skill: ['sw5-s1-nock', 'sw5-s1-tree-back', 'sw5-s1-tree-front'], skill2: ['sy2-s2-aura', 'sy2-s2-release', 'sy3-s2-whip'],
      ult: ['sw-ult-charge', 'sw6-ult-loose'] },
    fieldFx: { start: 'sw6-ult-meadow-in', loop: 'sw6-ult-meadow', residual: 'sw6-ult-meadow-out',
      wave: { rain: 'sw6-ult-skyfall', impact: 'sw6-ult-strike', leadMs: 0, impactCells: true, loop: true, impactPerPulse: 2 } },
    statusFx: { root: { start: 'sy3-s2-vine-in', loop: 'sy3-s2-vine-loop', end: 'sy3-s2-vine-out' } },
  },
  // ศัตรู: แผ่นของมอนสเตอร์สร้างจาก MONSTERS[*].animation ด้านล่าง (monsterSheet) ไม่ต้องเขียนซ้ำที่นี่
  // ไป๋หลง (ทวนมังกรขาว) — tools/sprites/bailong.py จากภาพของผู้ใช้ (แผ่นตัวละคร ≠ แผ่น VFX)
  // ช่อง 220 × 132 (ทวนยื่นเกินตัวได้, สเกลพิกเซลเท่าเดิม) · root = เท้ากลางล่าง (110, 117) · หันขวา · ตัวใหญ่ขึ้น 10 % จากรอบแรก
  // แถว: 0 idle 6 · 1 walk 8 · 2 hurt 4 · 3 attack 6 (แทงทวน) · 4 die 7 · 5 Dragon Thrust 10
  //      6 Sweeping Moon 12 · 7 Nine Dragon Sequence 20 (ไอปราณรอบทวนวาดติดมากับตัว — เก็บแบบโปร่งแสง)
  // Mirelle painted rework (user 2026-12-10, assets/heroes/MirelleV2 → tools/sprites/mirelle_v2.py): cell 260 × 170,
  // root (130, 155), idle body 78 px, not pixelated. Rows: idle 0 · walk 1 · hurt 2 · die 3 · attack 4 · S1 5 · S2 6 ·
  // Ult 7. Final Sync event times are preserved; the new ice strips keep the same semantic triggers.
  'hero-mirelle.png': {
    cols: 28, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    anims: {
      idle: { row: 0, frames: 16, ms: 140 },
      walk: { row: 1, frames: 8, ms: 75, pace: runPace(8, 75) },
      hurt: { row: 2, frames: 14, ms: 30 },
      // Normal attack only: crystal released from the pointing hand at 0.34 s; contact is projectile arrival.
      attack: MIRELLE_BASIC_ATTACK,
      die: { row: 3, frames: 21, ms: 60 },
      // S1 Frost Needle: raise the hand → throw forward, release 0.5 s, recovery 0.665 s, end 0.9 s.
      skill: { row: 5, frames: 26, ms: 40, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25],
        steps: [33, 34, 33, 33, 34, 33, 33, 34, 33, 33, 34, 33, 33, 34, 33, 36, 37, 36, 36, 37, 36, 37, 36, 36, 37, 36],
        events: { CAST_START: 0, PROJECTILE_SPAWN: 15, DAMAGE: 15, IMPACT: 15, RECOVERY_START: 19.538 } },
      // S2 Glassbind: book thrust → hand raised, activation 1.0 s, recovery 1.36 s, end 1.8 s (the raise played backwards).
      skill2: { row: 6, frames: 28, ms: 40, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 19, 17, 15, 13, 10, 7, 4, 0],
        steps: [58, 58, 57, 58, 58, 58, 57, 58, 58, 38, 39, 38, 38, 39, 38, 50, 50, 50, 50, 50, 60, 60, 60, 60, 60, 60, 44, 44, 44, 44, 44, 44, 44, 44, 44, 44],
        events: { CAST_START: 0, SKILL_ACTIVATE: 20, VFX_SPAWN: 20, DAMAGE: 20, IMPACT: 20, RECOVERY_START: 26 } },
      // Ult Winterglass Field: the grimoire floats up, charge 0.16 s, activation 1.2 s, recovery 1.49 s, end 1.8 s.
      ult: { row: 7, frames: 27, ms: 40, seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 18, 14, 10, 6, 3, 0],
        steps: [53, 54, 53, 61, 61, 62, 61, 61, 61, 61, 61, 62, 61, 61, 61, 61, 61, 62, 61, 61, 48, 49, 48, 48, 49, 48, 44, 45, 44, 44, 44, 45, 44],
        events: { CAST_START: 0, CHARGE_START: 3, SKILL_ACTIVATE: 20, VFX_SPAWN: 20, DAMAGE: 20, RECOVERY_START: 26 } },
    },
    attackFx: ['mf9-atk-flick'],
    projectile: { attack: 'mf9-atk-shard', skill: 'mf4-s1-spear' },
    fx: { skill: ['mf4-s1-gather', 'mf4-s1-bloom'], skill2: ['mf5-s2-seal', 'mf5-s2-cage-back', 'mf5-s2-cage-front'], ult: 'mf8-ult-gather' },
    appliedStatusFx: { root: 'mf5-s2-cuff' },
    fieldFx: { start: 'mf8-ult-rise-front', loop: 'mf8-ult-hold-front', end: 'mf8-ult-shatter-front', loopAfterStart: true },
  },
  // Yue Zheng — Iron Mountain Bastion, painted rework (user 2026-12-09, assets/heroes/YueZheng → tools/sprites/yuezheng_v2.py):
  // cell 260 × 170, root (130, 155), idle body 78 px, not pixelated · the old VFX strips (yuezheng_s1/s2/ult.py) are
  // kept and re-timed; S1 / S2 offsets moved to the new shield (S1 +22 px forward, 11 px up; S2 +5 px)
  'hero-yuezheng.png': {
    cols: 28, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -20] },
    attackFx: ['yz15-atk-breath'],
    anims: {
      idle: { row: 0, frames: 18, ms: 120 },
      walk: { row: 1, frames: 17, ms: 45, pace: runPace(17, 45) },
      hurt: { row: 2, frames: 14, ms: 35 },
      die: { row: 3, frames: 26, ms: 60 },
      // stance → wind-up → thrust = damage (0.20 s) → pull back → stance · 0.65 s
      attack: { row: 4, frames: 19, ms: 34, events: { DAMAGE: 6, RECOVERY_START: 10 } },
      // S1 Iron Wall Taunt: brace → shield thrust (VFX 0.24 s) → shield out = taunt + damage reduction (0.27 s) → held →
      // stance · 0.92 s (was 1.00 s)
      skill: {
        row: 5, frames: 24,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23],
        steps: [34, 34, 34, 34, 34, 34, 34, 34, 45, 45, 45, 45, 45, 45, 45, 45, 45, 34, 34, 34, 34, 34, 34, 34],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 6, SKILL_ACTIVATE: 7, VFX_SPAWN: 7, DAMAGE: 8, IMPACT: 8, RECOVERY_START: 17 },
        impact: { hitStopMs: 0, shakePx: 2, shakeMs: 50 },
      },
      // S2 Tiger Gate Ram: stance → wind-up → bash (VFX 0.16 s, the engine dashes at cast start) → shield out = contact
      // 0.28 s (damage + interrupt + knockback + stun) → stance · 0.64 s (was 0.87 s)
      skill2: {
        row: 6, frames: 15, move: 4,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14],
        steps: [40, 40, 40, 40, 60, 60, 40, 40, 40, 40, 40, 40, 40, 40, 40],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 3, STRIKE_START: 4, VFX_SPAWN: 4, DAMAGE: 6, IMPACT: 6, RECOVERY_START: 10 },
        impact: { hitStopMs: 0, shakePx: 7, shakeMs: 130 },
      },
      // Ult Mountain Seal Bastion: shield up → overhead charge (0.40 s) → slam (1.45 s master sync for interrupt,
      // shield, taunt, dragon and field) →
      // planted → rise · 2.09 s (was 2.20 s)
      ult: {
        row: 7, frames: 28,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27],
        steps: [133, 134, 133, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 50, 50, 50, 50, 50, 50, 50, 50, 50, 40, 40, 40, 40, 40, 40],
        events: { CAST_START: 0, CHARGE_START: 3, CHARGE_PEAK: 7, STRIKE_START: 13, DAMAGE: 14, IMPACT: 14, RECOVERY_START: 22 },
        impact: { hitStopMs: 0, shakePx: 10, shakeMs: 200, flashMs: 120 },
      },
    },
    statusFx: { taunt_guard: { loop: 'yz8-s1-guard-front' } },
    shieldFx: 'yz-ult-ward',
    fx: {
      skill: ['yz8-s1-call-back', 'yz8-s1-call-front'],
      skill2: ['yz3-s2-tiger', 'yz3-s2-burst'],
      ult: ['yz7-ult-gather-back', 'yz7-ult-gather-front', 'yz7-ult-bastion-back', 'yz7-ult-bastion-front', 'yz-ult-field-back', 'yz-ult-field-front'],
    },
  },
  // Mo Ye — Shadow Orchid Blade, rework (user 2026-12-09, assets/heroes/MoYe → tools/sprites/moye_v2.py): painted,
  // 260 × 200 cells, feet 15 px above the cell bottom, idle body 76 px. The attack and Ultimate retain their painted
  // highlights. Shadow butterflies and orchid petals use the original motion cues.
  // S1 hits 0.20 / 0.45 s · S2 damage 0.60 s · Ult hits 0.56 / 0.78 / 1.05 / 1.55 s.
  'hero-moye.png': {
    cols: 33, rows: 8, cellW: 260, cellH: 200,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -20] },
    attackFx: ['my15-atk-orchid'],
    anims: {
      idle: { row: 0, frames: 18 },
      walk: { row: 1, frames: 17, ms: 45, pace: runPace(17, 45) },
      hurt: { row: 2, frames: 12, ms: 40 },
      // ready → overhead swing → cut F14 (idx 6) = damage → crouch → rise
      attack: { row: 4, frames: 17, ms: 40, events: { DAMAGE: 6, RECOVERY_START: 9 } },
      die: { row: 3, frames: 20, ms: 70 },
      // S1 Orchid Sever: thrust 1 (idx 4, 0.20 s) → retract → thrust 2 (idx 11, 0.45 s) → retract · 0.76 s
      skill: {
        row: 5, frames: 16,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
        steps: [50, 50, 50, 50, 50, 33, 33, 33, 33, 33, 35, 50, 60, 60, 70, 70],
        events: {
          CAST_START: 0, ANTICIPATION_PEAK: 2, STRIKE_START: [3, 10], VFX_SPAWN: 4,
          DAMAGE: [4, 11], IMPACT: [4, 11], RECOVERY_START: 12,
        },
        impact: [{ hitStopMs: 17, shakePx: 2, shakeMs: 50 }, { hitStopMs: 33, shakePx: 3, shakeMs: 50 }],
      },
      // S2 Phantom Step: crouch with the blades up = VANISH (idx 3, 0.17 s) → blink behind the target (idx 6.5) →
      // REAPPEAR in the same crouch (idx 7, 0.48 s) → low lunge = damage (idx 9, 0.60 s) → short hold → retract · 1.07 s
      skill2: {
        row: 6, frames: 18,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17],
        steps: [67, 50, 50, 50, 67, 100, 100, 50, 67, 50, 60, 60, 60, 40, 40, 40, 60, 60],
        move: 6.5,
        events: {
          CAST_START: 0, ANTICIPATION_PEAK: 2, VANISH_START: 3, VFX_SPAWN: 3.5, REAPPEAR_START: 7,
          STRIKE_START: 8, DAMAGE: 9, IMPACT: 9, RECOVERY_START: 13,
        },
        opacity: [[0, 1], [3, 1], [3.5, 0.5], [4, 0.12], [6.5, 0.06], [6.6, 0.25], [7, 0.6], [7.5, 0.9], [8, 1]],
        impact: { hitStopMs: 50, shakePx: 5, shakeMs: 70 },
      },
      // Ult Thousand Petal Execution: ready → vanish (idx 1) → blink to the target (idx 3.5) → reappear (idx 4) →
      // spinning slashes, hits idx 8 / 13 / 19 (F9 / F19 / F31) → petal charge (idx 23) → wind back, held (idx 25) →
      // thrust = final hit idx 27 (F47) → held → ready · 2.0 s
      ult: {
        row: 7, frames: 33,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32],
        steps: [120, 70, 70, 90, 70, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 50, 50, 50, 60, 80, 120, 40, 60, 80, 100, 70, 70, 70],
        move: 3.5,
        events: {
          CAST_START: 0, ANTICIPATION_PEAK: 0.5, VANISH_START: 1, VFX_SPAWN: 1.25, REAPPEAR_START: 4,
          STRIKE_START: [6, 11, 17, 26], DAMAGE: [8, 13, 19, 27], IMPACT: [8, 13, 19, 27],
          CHARGE_START: 23, FINAL_ANTICIPATION: 25, RECOVERY_START: 29,
        },
        opacity: [[0, 1], [1, 1], [1.5, 0.5], [2, 0.1], [3.5, 0.05], [3.6, 0.3], [4, 0.8], [4.5, 1]],
        impact: [{ hitStopMs: 33, shakePx: 2, shakeMs: 50 }, { hitStopMs: 33, shakePx: 2, shakeMs: 50 }, { hitStopMs: 50, shakePx: 3, shakeMs: 60 }, { hitStopMs: 100, shakePx: 9, shakeMs: 200 }],
      },
    },
    fx: {
      skill: ['my5-s1-orchid'],
      skill2: ['my7-s2-flight', 'my7-s2-wings', 'my7-s2-wound'],
      ult: ['my-ult-trail', 'my6-ult-cut1', 'my6-ult-cut2', 'my6-ult-cut3', 'my-ult-aura', 'my6-ult-lance', 'my6-ult-pierce'],
    },
  },
  // ถังซวิ่น — Whispering Blade (painted rework, user 2026-12-09, tools/sprites/tangxun_v2.py): cell 260 × 170, root
  // (130, 155), idle body 78 px · the old VFX strips (tangxun_s1/s2/ult.py) are kept and re-timed to these motions ·
  // the knife in flight is the projectile (fx-tangxun-knife)
  'hero-tangxun.png': {
    cols: 63, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22], handS1: [36.25, -52.75], handS2: [63, -52.75] },
    anims: {
      idle: { row: 0, frames: 16, ms: 130 },
      walk: { row: 1, frames: 16, ms: 45, pace: runPace(16, 45) },
      hurt: { row: 2, frames: 14, ms: 35 },
      die: { row: 3, frames: 24, ms: 65 },
      // fast wind-up → arm out (the knife leaves = projectile, 0.22 s) → held → arm down · 0.63 s
      attack: { row: 4, frames: 17, ms: 37, events: { DAMAGE: 6, RECOVERY_START: 10 } },
      // S1 Piercing Fang (user 2026-12-09): fast draw → arm forward → the last frame held 0.28 s → the one blade leaves
      // (DAMAGE 0.70 s, projectile 'tx3-s1-drill' pierces the line) → back to idle · 0.97 s
      skill: {
        row: 5, frames: 14, ms: 32,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 13, 11, 9, 6, 3, 1, 0],
        steps: [32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 280, 60, 35, 35, 35, 35, 35, 35],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 8, STRIKE_START: 13, PROJECTILE_SPAWN: 14, DAMAGE: 14, RECOVERY_START: 15 },
        // target 1: 2-frame hit-stop + 3 px · pierced targets 2 / 3: no hit-stop, 1 px
        impact: [{ hitStopMs: 33, shakePx: 3, shakeMs: 50 }, { shakePx: 1, shakeMs: 40 }, { shakePx: 1, shakeMs: 40 }],
      },
      // S2 Severing Chain: three fast throws of ONE blade each (arm out 0.23 / 0.46 / 0.73 s = DAMAGE, one
      // projectile per throw: two chained blades, then the cutter) → arm down · 1.02 s
      skill2: {
        row: 6, frames: 31, ms: 33,
        events: { CAST_START: 0, ANTICIPATION_PEAK: 4, STRIKE_START: [5, 12, 20], DAMAGE: [7, 14, 22], RECOVERY_START: 24 },
        // hit-stop 1 / 1 / 3 frames · shake 1 / 1 / 4 px (throw 3 = interrupt + Open Wound)
        impact: [{ hitStopMs: 17, shakePx: 1, shakeMs: 40 }, { hitStopMs: 17, shakePx: 1, shakeMs: 50 }, { hitStopMs: 50, shakePx: 4, shakeMs: 90 }],
      },
      // Ult Heaven-Snaring Blade Array — approved timeline v7 (docs/timelines/tangxun/ult-v2-sync.md, 3.335 s, the
      // original VFX times): arms cross fast and hold through the charge → at the throw (VFX_SPAWN 1.227 s) they open and
      // flow into the press, palms meeting on hit 1 (2.529 s) → the press holds through the finisher (2.951 s) → idle.
      // The storm tx-ult-main starts 200 ms after the throw (delayMs).
      ult: {
        row: 7, frames: 63, ms: 50,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 5, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 60, 59, 60, 61, 60, 62, 39, 0],
        steps: [33, 34, 33, 33, 34, 33, 32, 32, 32, 32, 32, 33, 32, 32, 32, 32, 32, 32, 32, 32, 32, 33, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 33, 32, 32, 32, 32, 32, 30, 30, 30, 67, 68, 67, 67, 68, 67, 67, 68, 67, 67, 68, 67, 67, 68, 67, 67, 68, 67, 67, 79, 78, 78, 79, 78, 78, 79, 78, 37, 38, 37],
        events: {
          CAST_START: 0, ANTICIPATION_PEAK: 5.76, CHARGE_START: 10.518, CHARGE_PEAK: 35.601, VFX_SPAWN: 38.0,
          FINAL_ANTICIPATION: 63.06, STRIKE_START: 64.043, DAMAGE: [59.0, 60.123, 61.094, 62.077, 64.528], IMPACT: [59.0, 60.123, 61.094, 62.077, 64.528], RECOVERY_START: 68.937,
        },
        // minor cuts: 1-frame hit-stop, 1–2 px · finisher: 6 frames, 8 px + flash
        impact: [{ hitStopMs: 17, shakePx: 2, shakeMs: 50 }, { hitStopMs: 17, shakePx: 2, shakeMs: 50 }, { hitStopMs: 17, shakePx: 2, shakeMs: 50 }, { hitStopMs: 25, shakePx: 3, shakeMs: 60 }, { hitStopMs: 120, shakePx: 10, shakeMs: 300, flashMs: 200, zoomPct: 6 }],
        // the charge gathers with a slow push-in; the blades leave the hand with a small kick
        eventFeel: { CHARGE_PEAK: { zoomPct: 3, shakeMs: 320 }, VFX_SPAWN: { shakePx: 3, shakeMs: 120 } },
      },
    },
    attackFx: ['tx15-atk-sleeve'],
    projectile: { attack: 'tx15-atk-knife', skill: 'tx3-s1-drill', skill2: ['tx3-s2-nail', 'tx3-s2-nail', 'tx3-s2-cutter'] },
    fx: {
      skill: ['tx3-s1-coil', 'tx3-s1-blast', 'tx3-s1-wake', 'tx3-s1-bite', 'tx3-s1-bite2', 'tx3-s1-bite3'],
      skill2: ['tx-s2-release0', 'tx-s2-release1', 'tx-s2-release2', 'tx3-s2-chain-a', 'tx3-s2-bind-a-back', 'tx3-s2-bind-a-front',
        'tx3-s2-chain-b', 'tx3-s2-bind-b-back', 'tx3-s2-bind-b-front', 'tx3-s2-snap-a', 'tx3-s2-snap-b', 'tx3-s2-sever'],
      ult: ['tx8-ult-halo-back', 'tx8-ult-halo-front', 'tx8-ult-tempest-back', 'tx8-ult-tempest-front', 'tx8-ult-cut1', 'tx8-ult-cut2', 'tx8-ult-cut3', 'tx8-ult-cut4', 'tx8-ult-snare-back', 'tx8-ult-snare-front'],
    },
  },
  'hero-garrick.png': {
    // Garrick painted rework (user 2026-12-10, assets/heroes/GarrickV2 → tools/sprites/garrick_v2.py). Every skill keeps
    // the old event times in ms (S1 activation 0.50 s · S2 contact 0.517 s · Ult activation 0.80 s), so the old VFX
    // stay in sync. The basic attack is now a forward swing (hit 0.34 s, as before). The S2 dust is painted in.
    cols: 35, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    attackFx: ['gr15-atk-toll'],
    anims: {
      idle: {
        row: 0, frames: 27, ms: 120,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26],
        steps: [120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120],
      },
      walk: {
        row: 1, frames: 32, ms: 30, cycles: 2, pace: runPace(32, 30, 2),
      },
      hurt: {
        row: 2, frames: 15, ms: 30,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14],
        steps: [30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
      },
      attack: {
        row: 4, frames: 22, ms: 29,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
        steps: [42, 43, 43, 42, 42, 43, 43, 42, 20, 20, 20, 20, 20, 20, 20, 20, 23, 24, 23, 23, 24, 23],
        events: { DAMAGE: 8.0, RECOVERY_START: 16.0 },
      },
      die: {
        row: 3, frames: 23, ms: 45,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22],
        steps: [45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45],
      },
      // S1 Brace for Impact: raise the hammer upright → activation 0.50 s → held → lower · 1.10 s
      skill: {
        row: 5, frames: 31, ms: 35,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30],
        steps: [38, 39, 38, 39, 38, 39, 38, 39, 38, 39, 38, 39, 38, 42, 41, 42, 41, 42, 42, 41, 42, 27, 26, 27, 27, 27, 26, 27, 27, 26, 27],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 5.2, STRIKE_START: 7.8, VFX_SPAWN: 8.658, SKILL_ACTIVATE: 13.0, DAMAGE: 13.0, RECOVERY_START: 21.0 },
      },
      // S2 Hammerfall: raise → slam, contact + damage 0.517 s (painted dust) → rise · 1.02 s
      skill2: {
        row: 6, frames: 35, ms: 29,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34],
        steps: [29, 28, 29, 28, 29, 28, 29, 29, 28, 29, 28, 29, 28, 29, 117, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 5.845, STRIKE_START: 14.0, VFX_SPAWN: 14.0, DAMAGE: 15.0, IMPACT: 15.0, RECOVERY_START: 18.333 },
        impact: { hitStopMs: 50, shakePx: 4, shakeMs: 120 },
      },
      // Ult Hold the Gate: raise the hammer overhead → peak 0.60 s → activation 0.80 s → held → the raise backwards · 1.60 s
      ult: {
        row: 7, frames: 20, ms: 53,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
        steps: [100, 56, 55, 56, 55, 56, 55, 56, 55, 56, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40],
        events: { CAST_START: 0, CHARGE_START: 4.6, VFX_SPAWN: 4.6, CHARGE_PEAK: 10.0, SKILL_ACTIVATE: 13.333, DAMAGE: 13.333, RECOVERY_START: 22.5 },
        impact: { hitStopMs: 60, shakePx: 2, shakeMs: 120 },
      },
    },
    statusFx: {
      brace_counter: { loop: 'gr7-s1-guard-front' },
      gate_stance: { loop: 'gr-ult-aura' },
      gate_ward: { loop: 'gr-ult-ward' },
    },
    fx: {
      skill: ['gr7-s1-wall-back', 'gr7-s1-wall-front'], skill2: ['gr4-s2-hammer', 'gr4-s2-quake'],
      ult: ['gr7-ult-gate-back', 'gr7-ult-gate-front'],
    },
  },
  'hero-kael.png': {
    // Kael painted rework (user 2026-12-10, assets/heroes/KaelV2 → tools/sprites/kael_v2.py). The painted slash arcs
    // stay in the frames (they are the trails), so the old S1 / S2 main slash VFX are no longer bound; the impacts
    // keep the old timeline (S1 hit 0.50 s, S2 hits 0.33 / 0.75 s, basic 0.24 s).
    cols: 42, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    attackFx: ['kl15-atk-cinder'],
    anims: {
      idle: { row: 0, frames: 23, ms: 120 },
      walk: { row: 1, frames: 32, ms: 30, cycles: 2, pace: runPace(32, 30, 2) },
      hurt: { row: 2, frames: 14, ms: 32 },
      die: { row: 3, frames: 23, ms: 45 },
      // raise → cut (painted arc) → blade forward = the hit 0.24 s → held → stance · 0.56 s
      attack: {
        row: 4, frames: 17,
        seq: [0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  10,  11,  12,  13,  14,  15,  16],
        steps: [30,  30,  30,  30,  30,  30,  30,  30,  32,  32,  32,  32,  32,  40,  40,  40,  40],
        events: {DAMAGE:  8.0,  RECOVERY_START:  13.0},
      },
      // S1 Sundering Edge: raise → draw back → cut (painted arc, 0.42 s) → hit 0.50 s → stance · 0.83 s
      skill: {
        row: 5, frames: 23,
        seq: [0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  10,  11,  12,  13,  14,  15,  16,  17,  18,  19,  20,  21,  22],
        steps: [35,  34,  35,  34,  35,  34,  35,  34,  35,  34,  35,  35,  42,  41,  102,  29,  29,  28,  29,  29,  29,  28,  29],
        events: {CAST_START:  0,  ANTICIPATION_PEAK:  8.684,  STRIKE_START:  12.0,  VFX_SPAWN:  12.0,  DAMAGE:  14.0,  IMPACT:  14.0,  RECOVERY_START:  17.226},
        impact: { hitStopMs: 0, shakePx: 2, shakeMs: 90 },
      },
      // S2 Relentless Cross: cut 1 (painted arc) hit 0.33 s → rise → cut 2 overhead (painted arc) hit 0.75 s → stance
      // · 1.17 s — two DAMAGE events = kit repeat 2
      skill2: {
        row: 6, frames: 36,
        seq: [0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  10,  11,  12,  13,  14,  15,  16,  17,  18,  19,  20,  21,  22,  23,  24,  25,  26,  27,  28,  29,  30,  31,  32,  33,  34,  35],
        steps: [35,  35,  35,  35,  35,  35,  35,  35,  35,  31,  31,  31,  31,  31,  32,  33,  33,  32,  32,  33,  33,  32,  27,  26,  27,  27,  26,  27,  27,  26,  27,  40,  40,  40,  40,  40],
        events: {CAST_START:  0,  ANTICIPATION_PEAK:  7.143,  STRIKE_START:  [8.286,  21.077],  DAMAGE:  [9.548,  22.637],  IMPACT:  [9.548,  22.637],  RECOVERY_START:  31.65},
        impact: [{ hitStopMs: 0, shakePx: 2, shakeMs: 80 }, { hitStopMs: 0, shakePx: 3, shakeMs: 110 }],
      },
      // Ult Ashen Rupture (user 2026-12-10): ready → sword raised = charge (CHARGE_START 0.26 s, held 0.45 s) → slash 1
      // with its painted arc (0.80 s) → back → slash 2, a full circle: the blade passes the front at 1.40 s = the X wave
      // leaves (VFX_SPAWN) and the travelling damage starts (kit `travel` 12 cells / s: cell 1 → 4, one hit per unit
      // as the X reaches it, the last one hardest) → stance · 1.86 s
      ult: {
        row: 7, frames: 42,
        seq: [0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  10,  11,  12,  13,  14,  15,  16,  17,  18,  19,  20,  21,  22,  23,  24,  25,  26,  27,  28,  29,  30,  31,  32,  33,  34,  35,  36,  37,  38,  39,  40,  41],
        steps: [80,  30,  30,  30,  30,  30,  30,  30,  30,  30,  450,  35,  35,  40,  40,  40,  40,  30,  30,  30,  30,  30,  30,  30,  40,  40,  40,  40,  40,  40,  40,  40,  30,  30,  30,  30,  30,  30,  30,  30,  30,  30],
        events: {CAST_START:  0,  CHARGE_START:  7.0,  CHARGE_PEAK:  10.667,  STRIKE_START:  [11.0,  24.0],  FINAL_ANTICIPATION:  24.0,  VFX_SPAWN:  28.0,  DAMAGE:  28.0,  RECOVERY_START:  32.0},
        eventFeel: { VFX_SPAWN: { hitStopMs: 50, shakePx: 8, shakeMs: 200, zoomPct: 5 } },
        impact: [
          { hitStopMs: 0, shakePx: 4, shakeMs: 120 }, { hitStopMs: 0, shakePx: 4, shakeMs: 120 },
          { hitStopMs: 0, shakePx: 5, shakeMs: 140 }, { hitStopMs: 60, shakePx: 9, shakeMs: 240, flashMs: 120 },
        ],
      },
    },
    fx: {
      skill: ['kl3-s1-sunder'], skill2: ['kl3-s2-cut', 'kl3-s2-cross'],
      ult: ['kl8-ult-oath-back', 'kl8-ult-oath-front', 'kl8-ult-sweep', 'kl8-ult-cross-back', 'kl8-ult-cross-front', 'kl8-ult-crush'],
    },
  },
  'hero-linxue.png': {
    // Lin Xue painted rework (tools/sprites/linxue_v2.py, user 2026-12-10). The lotus and crane effects keep the original event timings.
    cols: 27, rows: 8, cellW: 260, cellH: 170,
    anchors: { feet: [0, 27.25], bodyCenter: [0, -22] },
    anims: {
      idle: { row: 0, frames: 18, ms: 120,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17],
        steps: [120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120],
      },
      walk: { row: 1, frames: 27, ms: 40, cycles: 2, pace: runPace(27, 40, 2),
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26],
        steps: [40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40],
      },
      hurt: { row: 2, frames: 14, ms: 35,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
        steps: [35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35, 35],
      },
      die: { row: 3, frames: 27, ms: 60,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26],
        steps: [60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60],
      },
      // raise → staff points forward = lotus released 0.25 s → held → the raise played back
      attack: { row: 4, frames: 11, ms: 31,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 6, 5, 4, 3, 2, 1, 0],
        steps: [32, 31, 31, 32, 32, 31, 31, 32, 40, 40, 40, 26, 26, 26, 26, 26, 26, 26],
        events: { DAMAGE: 8.0, RECOVERY_START: 11.0 },
      },
      // S1 Lotus Prayer, old timeline kept (VFX 0.40 s, heals 0.417 / 0.517 s, 0.75 s): lotus raised → held → played back
      skill: { row: 5, frames: 14, ms: 39,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 9, 7, 5, 3, 13, 0],
        steps: [40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 67, 66, 67, 25, 25, 25, 25, 25, 25],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 5.85, STRIKE_START: 7.525, SKILL_ACTIVATE: 9.175, VFX_SPAWN: 10.0, DAMAGE: [10.255, 11.755], RECOVERY_START: 13.0 },
      },
      // S2 Spirit Mend, old timeline kept (VFX 0.334 s, cleanse / heal / guard 0.50 / 0.63 / 0.80 s, 1.05 s)
      skill2: { row: 6, frames: 27, ms: 39,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26],
        steps: [33, 34, 33, 34, 33, 33, 34, 33, 34, 33, 52, 51, 52, 51, 52, 51, 52, 51, 52, 51, 52, 25, 25, 24, 25, 25, 25],
        events: { CAST_START: 0, STRIKE_START: 5.0, ANTICIPATION_PEAK: 8.503, SKILL_ACTIVATE: 10.0, VFX_SPAWN: 10.0, DAMAGE: [13.24, 15.82, 19.06], RECOVERY_START: 21.0 },
      },
      // Ult Returning Spring Rite, old timeline kept (release 1.07 s, heal / cleanse / revive 1.53 / 1.73 / 1.90 s,
      // 2.40 s). The motion is shorter, so the staff-planted, arms-raised frame is held still (no loop) to the recovery
      ult: { row: 7, frames: 21, ms: 89,
        seq: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 18, 15, 12, 10, 5, 0],
        steps: [60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 47, 46, 47, 46, 47, 47, 46, 47, 46, 47, 1167, 28, 28, 28, 27, 28, 28],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 2.217, CHARGE_START: 4.983, CHARGE_PEAK: 15.708, FINAL_ANTICIPATION: 18.562, SKILL_ACTIVATE: 20.0, VFX_SPAWN: 20.086, DAMAGE: [20.4, 20.572, 20.715], RECOVERY_START: 21.0 },
      },
    },
    attackFx: ['lx15-atk-dew'],
    projectile: { attack: 'lx15-atk-bud' },
    fx: { skill: ['lx8-s1-lamp', 'lx8-s1-school-back', 'lx8-s1-school-front', 'lx8-s1-ripple-back', 'lx8-s1-ripple-front'], skill2: ['lx-s2-cranes-back', 'lx-s2-cranes-front', 'lx-s2-heal-back', 'lx-s2-heal-front', 'lx-s2-guard'], ult: ['lx9-ult-gather-back', 'lx9-ult-gather-front', 'lx9-ult-spring-back', 'lx9-ult-spring-front', 'lx9-ult-wake-back', 'lx9-ult-wake-front'] },
  },
  'hero-aren.png': {
    // Aren (user 2026-12-05, assets/heroes/Aren → tools/sprites/aren.py): painted, 240 × 200 cells, feet 15 px above the
    // cell bottom. Trails painted into the motion sheets stay in the frames. The strike rows (8–13) are baked in the
    // golden form: gold body, gold trails with bloom, flame aura + sparks behind (user 2026-12-05, the preview video).
    cols: 25, rows: 14, cellW: 240, cellH: 200,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -20] },
    // S1 / S2 VFX (user 2026-12-05, tools/sprites/aren_vfx.py): gold halo + hit burst · activation pillar + aura loop
    fx: { skill: ['ar-s1-glow', 'ar6-s1-sun', 'ar6-s1-cut'], skill2: ['ar5-s2-swords', 'ar5-s2-flash'],
      // Ult (user 2026-12-05): charge circle + peak burst · gold flare on Aren + hit on the target per strike · finisher column · return
      ult: ['ar8-ult-oath-back', 'ar8-ult-oath-front', 'ar8-ult-cut1', 'ar8-ult-cut2', 'ar8-ult-cut3', 'ar8-ult-cut4', 'ar8-ult-cut5', 'ar8-ult-judgement-back', 'ar8-ult-judgement-front', 'ar8-ult-return', 'ar8-ult-vanish', 'ar8-ult-arrive'] },
    statusFx: { battle_spirit: { loop: 'ar5-s2-aura' } },
    attackFx: ['ar15-atk-gilt'],
    anims: {
      idle: { row: 0, frames: 19, ms: 110 },
      walk: { row: 1, frames: 16, ms: 50, pace: runPace(16, 50) },
      hurt: { row: 2, frames: 12, ms: 35 },
      // Sword Slash: raise → slash (baked arc, source F8) = DAMAGE 0.24 s → low follow-through → return · 0.56 s
      attack: { row: 3, frames: 14, ms: 40, events: { DAMAGE: 6, RECOVERY_START: 9 } },
      die: { row: 4, frames: 17, ms: 70 },
      // S1 Rising Slash: crouch → upward slash (baked crescent, source F14) = DAMAGE 0.315 s → airborne spin → land · 1.125 s
      skill: {
        row: 5, frames: 25, ms: 45,
        events: { CAST_START: 0, ANTICIPATION_PEAK: 5, STRIKE_START: 6, DAMAGE: 7, IMPACT: 7, RECOVERY_START: 17 },
        impact: { hitStopMs: 50, shakePx: 3, shakeMs: 130 },
      },
      // S2 Battle Spirit: raise the sword upright → buff on (source F16) 0.40 s → hold → lower · 1.05 s
      skill2: { row: 6, frames: 21, ms: 50, events: { CAST_START: 0, SKILL_ACTIVATE: 8, DAMAGE: 8, RECOVERY_START: 15 } },
      // Golden Omnislash charge: stance → sword raised overhead, held → vanish into the first strike (0.765 s). The five
      // strikes play the `omni*` casts below (one at random per teleport strike, SkillDefinition.teleportStrikes).
      ult: {
        row: 7, frames: 10, ms: 60, seq: Array.from({ length: 10 }, (_, i) => i),
        steps: [55, 50, 40, 40, 40, 40, 40, 55, 230, 175],
        events: { CAST_START: 0, CHARGE_START: 1, CHARGE_PEAK: 8 },
        impact: [...Array.from({ length: 4 }, () => ({ hitStopMs: 30, shakePx: 3, shakeMs: 100 })),
          { hitStopMs: 90, shakePx: 7, shakeMs: 240, zoomPct: 4 }],
      },
    },
    // Golden Omnislash strike moves cut from ultimat_1 / ultimate_2 (DAMAGE = the blade's widest arc); strikes 1–4 pick
    // one of omni1/2/3/5 at random, strike 5 = omniFinal
    casts: {
      omni1: { row: 8, frames: 12, ms: 30, events: { DAMAGE: 6 } },   // back-sweep arc
      omni2: { row: 9, frames: 8, ms: 30, events: { DAMAGE: 4 } },    // rising crescent
      omni3: { row: 10, frames: 10, ms: 30, events: { DAMAGE: 6 } },  // overhead arc into the ground
      omni4: { row: 11, frames: 13, ms: 30, events: { DAMAGE: 5 } },  // draw-back thrust (out of the Ultimate pool, user 2026-12-05)
      omni5: { row: 12, frames: 10, ms: 30, events: { DAMAGE: 6 } },  // blue crescent sweep
      // finisher (user 2026-12-05): the S1 Rising Slash picks played faster as the 5th strike — upward slash (source F14)
      // = DAMAGE 0.224 s → airborne spin → land · 0.8 s. Its own golden copy (row 13), so S1 can change freely.
      omniFinal: { row: 13, frames: 25, ms: 32, events: { DAMAGE: 7 } },
    },
  },
  'hero-lysa.png': {
    // Lysa (user 2026-12-06, assets/heroes/Lysa → tools/sprites/lysa.py): painted, 220 × 190 cells, feet 15 px above the
    // cell bottom, body centred. VFX drawn in code (tools/sprites/lysa_vfx.py, emerald / teal / gold).
    cols: 22, rows: 8, cellW: 220, cellH: 190,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -25] },
    projectile: { attack: 'ly15-atk-spark' },
    attackFx: ['ly15-atk-bless'],
    fx: { skill: ['ly6-s1-staff', 'ly6-s1-laurel-back', 'ly6-s1-laurel-front'], skill2: ['ly5-s2-spark', 'ly5-s2-rose-back', 'ly5-s2-rose-front'],
      ult: ['ly4-ult-prayer', 'ly-ult-flash', 'ly4-ult-revive-back', 'ly4-ult-revive-front'] },
    statusFx: { guard_blessing: { loop: 'ly5-s2-halo' } },
    // Emergency Self-Revival (user 2026-12-06): no recovery pose — a light burst covers her at once and she is back
    selfReviveFx: ['ly-revive-cover', 'ly-ult-circle'],
    anims: {
      idle: { row: 0, frames: 19, ms: 110 },
      walk: { row: 1, frames: 16, ms: 50, pace: runPace(16, 50) },
      hurt: { row: 2, frames: 12, ms: 35 },
      // Magic Bolt: swing → staff thrust (source F16) = the bolt leaves 0.32 s → hold → return · 0.72 s
      attack: { row: 3, frames: 18, ms: 40, events: { DAMAGE: 8, RECOVERY_START: 13 } },
      // the sheet's back-turned opening (F0–F9) is cut: side-on stumble → kneel → collapse
      die: { row: 4, frames: 14, ms: 70 },
      // S1 Mend: raise the staff → heal (source F4) 0.22 s → lower · 0.715 s
      skill: { row: 5, frames: 13, ms: 55, events: { CAST_START: 0, VFX_SPAWN: 1, SKILL_ACTIVATE: 4, DAMAGE: 4, RECOVERY_START: 8 } },
      // S2 Guard Blessing: gather → hand extended (source F19) = DEF up 0.55 s → hold → return · 1.1 s
      skill2: { row: 6, frames: 22, ms: 50, events: { CAST_START: 0, VFX_SPAWN: 4, SKILL_ACTIVATE: 11, DAMAGE: 11, RECOVERY_START: 17 } },
      // Ult Second Prayer: arms spread → staff raised (source F14) = the prayer 0.72 s (REVIVE picks the ally, it comes
      // back 0.55 s later on the pillar burst) → held high · 1.32 s
      ult: { row: 7, frames: 22, ms: 60, events: { CAST_START: 0, CHARGE_START: 2, CHARGE_PEAK: 10, SKILL_ACTIVATE: 12, DAMAGE: 12, RECOVERY_START: 18 } },
    },
  },
  'hero-fei.png': {
    // Fei — The Wandering Bow (user 2026-12-07, assets/heroes/Fei → tools/sprites/fei.py): painted, 220 × 190 cells, feet
    // 15 px above the cell bottom. Flying arrows / glow painted into the sheets are cut out; arrows + VFX drawn in code
    // (tools/sprites/fei_vfx.py, ivory / jade / pale gold). Bow tip: standing draw +30, −59 · kneeling +28, −45 atlas px.
    cols: 43, rows: 8, cellW: 220, cellH: 190,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -25], bowTip: [36, -46.25], bowTipKneel: [35, -28.75] },
    attackFx: ['fe15-atk-pluck'],
    projectile: { attack: 'fe15-atk-arrow', skill: 'fe5-s1-swallow', skill2: 'fe4-s2-shot', ult: ['fe8-ult-arrow-a', 'fe8-ult-arrow-b', 'fe8-ult-arrow-c', 'fe8-ult-arrow-d', 'fe8-ult-arrow-e'] },
    fx: { skill: ['fe5-s1-loose', 'fe5-s1-plume'], skill2: ['fe4-s2-draw', 'fe4-s2-wake', 'fe4-s2-pierce'], ult: ['fe8-ult-phoenix-back', 'fe8-ult-phoenix-front', 'fe8-ult-bloom'] },
    anims: {
      idle: { row: 0, frames: 18, ms: 120 },
      walk: { row: 1, frames: 16, ms: 50, pace: runPace(16, 50) },
      hurt: { row: 2, frames: 14, ms: 35 },
      // Arrow Shot (user 2026-12-07: the sheet's several shots cut to ONE): draw → release (source F14) = the arrow
      // leaves 0.36 s → settle · 0.63 s
      attack: { row: 3, frames: 14, ms: 45, events: { DAMAGE: 8, RECOVERY_START: 10 } },
      die: { row: 4, frames: 19, ms: 65 },
      // S1 Swift Volley: the same draw / release three times, fast — shots 0.20 / 0.44 / 0.68 s, each arrow at its own
      // random enemy · 0.92 s
      skill: { row: 5, frames: 23, ms: 40, events: { CAST_START: 0, DAMAGE: [5, 11, 17], RECOVERY_START: 19 },
        impact: { hitStopMs: 0, shakePx: 1, shakeMs: 60 } },
      // S2 Piercing Shot: deep draw → concentration hold (charge at the arrowhead) → release 0.66 s → recoil → lower · 1.24 s
      skill2: { row: 6, frames: 19, ms: 60, seq: Array.from({ length: 19 }, (_, i) => i),
        steps: [50, 50, 55, 60, 70, 80, 90, 100, 110, 60, 55, 55, 55, 60, 60, 65, 65, 70, 70],
        events: { CAST_START: 0, CHARGE_START: 4, CHARGE_PEAK: 8, DAMAGE: 9, RECOVERY_START: 12 },
        impact: { hitStopMs: 50, shakePx: 4, shakeMs: 140 } },
      // One release at 1.60 s. Reuse the existing kneel/hold poses, then ONE recoil and rise.
      // Total cast lock remains 2.15 s; the extra hold replaces the old four redraw/release motions.
      ult: { row: 7, frames: 43, ms: 50,
        seq: [...Array.from({ length: 16 }, (_, i) => i), ...Array.from({ length: 16 }, (_, i) => 12 + i % 4),
          16, 17, ...Array.from({ length: 9 }, (_, i) => 34 + i)],
        events: { CAST_START: 0, CHARGE_START: 7, CHARGE_PEAK: 31, PROJECTILE_SPAWN: 32, DAMAGE: 32, RECOVERY_START: 34 },
        eventFeel: { CHARGE_PEAK: { zoomPct: 2, shakeMs: 200 } },
        impact: { hitStopMs: 0, shakePx: 2, shakeMs: 80 } },
    },
  },
  'hero-han.png': {
    // Han — The Iron Wanderer (user 2026-12-07, assets/heroes/Han → tools/sprites/han.py): painted, 260 × 200 cells, feet
    // 15 px above the cell bottom, idle body 80 px. Painted white sweep arcs keyed out of the frames; VFX drawn in code
    // (tools/sprites/han_vfx.py, amber / gold / bronze). Staff foot at the Ult plant: +28 atlas px ahead of the root.
    cols: 29, rows: 8, cellW: 260, cellH: 200,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -25], staffFoot: [35, 27.5] },
    attackFx: ['hn9-atk-sweep-back', 'hn9-atk-sweep-front'],
    fx: { skill: ['hn4-s1-staff', 'hn4-s1-mountain'], skill2: ['hn5-s2-bell-back', 'hn5-s2-bell-front'], ult: ['hn8-ult-gather', 'hn8-ult-peaks-back', 'hn8-ult-peaks-front'] },
    statusFx: { iron_body: { loop: 'hn-s2-aura' }, unshakable_mountain: { loop: 'hn8-ult-ward-front' } },
    // the taunt pulse shows only on enemies that really received the taunt (immune foes never get a buff event)
    appliedStatusFx: { taunted: 'hn-ult-taunt' },
    anims: {
      idle: { row: 0, frames: 17, ms: 120 },
      walk: { row: 1, frames: 10, ms: 60, pace: runPace(10, 60) },
      hurt: { row: 2, frames: 14, ms: 35 },
      // Staff Strike: wind-up → one sweep (source F6–F8) → the hit 0.36 s → hold → return · 0.81 s
      attack: { row: 3, frames: 18, ms: 45, events: { DAMAGE: 8, RECOVERY_START: 10 } },
      die: { row: 4, frames: 21, ms: 65 },
      // Mountain Breaker: grip → staff overhead (anticipation hold) → fast downward smash → ground contact 0.81 s =
      // damage + interrupt → heavy follow-through → back to stance · 1.56 s
      skill: { row: 5, frames: 25, ms: 60, seq: Array.from({ length: 25 }, (_, i) => i),
        steps: [60, 60, 55, 50, 50, 50, 70, 90, 110, 35, 35, 35, 35, 35, 40, 110, 70, 70, 70, 70, 70, 70, 70, 70, 80],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 8, STRIKE_START: 9, DAMAGE: 15, RECOVERY_START: 18 },
        impact: { hitStopMs: 60, shakePx: 5, shakeMs: 150 } },
      // Iron Body: guard → clench → tense = DEF buff 0.33 s → hold → relax · 1.1 s
      skill2: { row: 6, frames: 20, ms: 55, events: { CAST_START: 0, CHARGE_START: 3, SKILL_ACTIVATE: 6, DAMAGE: 6, RECOVERY_START: 15 } },
      // Unshakable Mountain: raise the staff → overhead hold (charge) → plant 0.82 s = taunt all + damage reduction →
      // defensive hold → lift the staff → stance · 2.3 s (the buffs outlast the clip)
      ult: { row: 7, frames: 29, ms: 70, seq: Array.from({ length: 29 }, (_, i) => i),
        steps: [70, 70, 70, 70, 70, 70, 70, 70, 260, 120, 80, 90, 90, 90, 90, 90, 90, 90, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60],
        events: { CAST_START: 0, CHARGE_START: 2, CHARGE_PEAK: 8, SKILL_ACTIVATE: 9, DAMAGE: 9, RECOVERY_START: 18 },
        eventFeel: { SKILL_ACTIVATE: { shakePx: 6, shakeMs: 220, zoomPct: 3 } } },
    },
  },
  'hero-raven.png': {
    // Raven — The Forsaken Mercenary (user 2026-12-09, assets/heroes/Raven → tools/sprites/raven.py): painted, 260 × 200
    // cells, feet 15 px above the cell bottom, idle body 80 px. Painted swing arcs keyed out of the frames; VFX drawn in
    // code (tools/sprites/raven_vfx.py, shadow black / blood crimson / scarlet). Axe head at the basic contact ≈ +65
    // atlas px ahead of the root.
    cols: 33, rows: 8, cellW: 260, cellH: 200,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -25], axeContact: [81, 20] },
    attackFx: ['rv15-atk-chop'],
    fx: { skill: ['rv4-s1-one', 'rv4-s1-two'], skill2: ['rv-s2-gather-back', 'rv-s2-gather-front', 'rv-s2-ring-back', 'rv-s2-ring-front', 'rv-s2-burst'], ult: ['rv-ult-charge', 'rv3-ult-axe', 'rv3-ult-crater', 'rv3-ult-quake'] },
    anims: {
      idle: { row: 0, frames: 19, ms: 120 },
      walk: { row: 1, frames: 16, ms: 50, pace: runPace(16, 50) },
      hurt: { row: 2, frames: 12, ms: 35 },
      // Axe Strike: raise overhead → one downward chop, the axe bites the ground = DAMAGE_01 0.36 s → hold → return · 0.72 s
      attack: { row: 3, frames: 18, ms: 40, events: { DAMAGE: 9, RECOVERY_START: 11 } },
      die: { row: 4, frames: 22, ms: 65 },
      // Crimson Double Cleave: raise → chop 1 (DAMAGE_01 0.41 s) → re-raise → chop 2 (DAMAGE_02 0.77 s) → recover · 1.27 s
      skill: { row: 5, frames: 26, ms: 45, seq: Array.from({ length: 26 }, (_, i) => i),
        steps: [50, 50, 45, 45, 45, 45, 45, 45, 40, 70, 40, 40, 40, 40, 40, 40, 45, 70, 50, 50, 50, 50, 50, 50, 50, 50],
        events: { CAST_START: 0, STRIKE_START: [8, 16], DAMAGE: [9, 17], IMPACT: [9, 17], RECOVERY_START: 18 },
        impact: [{ hitStopMs: 35, shakePx: 3, shakeMs: 110 }, { hitStopMs: 50, shakePx: 4, shakeMs: 140 }] },
      // Crimson Sweep: wind the axe back → one heavy horizontal swing, blade fully out = DAMAGE_01 0.53 s → recover · 1.3 s
      skill2: { row: 6, frames: 24, ms: 50, seq: Array.from({ length: 24 }, (_, i) => i),
        steps: [50, 50, 50, 50, 50, 60, 70, 80, 35, 80, 50, 50, 50, 50, 50, 50, 50, 50, 50, 50, 50, 50, 50, 50],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 7, STRIKE_START: 8, DAMAGE: 9, IMPACT: 9, RECOVERY_START: 12 },
        impact: { hitStopMs: 60, shakePx: 4, shakeMs: 150 } },
      // Executioner's Descent: crouch + axe charge (CHARGE_START) → JUMP_START 0.76 s (ANTICIPATION_PEAK) → rise → apex
      // held (JUMP_APEX = FINAL_ANTICIPATION 1.05 s) → DESCENT_START 1.33 s (STRIKE_START) → FINAL_IMPACT + DAMAGE_01
      // 1.51 s (one damage event) → LANDING_RECOVERY 1.66 s (RECOVERY_START) · 2.46 s. The jump is the runtime root
      // (frames baked on the ground line): the unit's cell never moves, so the displacement is applied exactly once.
      ult: { row: 7, frames: 33, ms: 60, seq: Array.from({ length: 33 }, (_, i) => i),
        steps: [70, 70, 70, 70, 90, 110, 130, 150, 70, 55, 55, 55, 55, 220, 60, 45, 45, 45, 45, 150,
          70, 70, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60],
        events: { CAST_START: 0, CHARGE_START: 1, CHARGE_PEAK: 7, ANTICIPATION_PEAK: 8, FINAL_ANTICIPATION: 13,
          STRIKE_START: 15, DAMAGE: 19, IMPACT: 19, RECOVERY_START: 20 },
        root: [[0, 0, 0], [8, 0, -3.7], [9, 0, -31.9], [10, 0, -50.8], [11, 0, -72.2], [12, 0, -88.5], [13, 0, -92.9],
          [14, 0, -89.8], [15, 0, -80], [16, 0, -72.2], [17, 0, -56.3], [18, 0, -34.9], [19, 0, 0]],
        impact: { hitStopMs: 120, shakePx: 10, shakeMs: 320, zoomPct: 5 },
        eventFeel: { ANTICIPATION_PEAK: { shakePx: 3, shakeMs: 120 }, FINAL_ANTICIPATION: { zoomPct: 3, shakeMs: 260 } } },
    },
  },
  'hero-nyra.png': {
    // Nyra — The Ashen Apprentice (user 2026-12-09, assets/heroes/Nyra → tools/sprites/nyra.py): painted, 260 × 200
    // cells, feet 15 px above the cell bottom, idle body 78 px. Her weapon is NOT in the sheets: the Amethyst Arcane
    // Crystal floats ahead of her (≈ 40 px forward, 56 px up = 50 % / 72 % of her height, 25 px tall = 32 %), drawn in code
    // (tools/sprites/nyra_vfx.py) and played by the generic companion controller (battle/render/companion.ts).
    cols: 30, rows: 8, cellW: 260, cellH: 200,
    anchors: { feet: [0, 27.5], bodyCenter: [0, -22], crystal: [50, -42.5] },
    attackFx: ['ny15-atk-gleam'],
    projectile: { attack: 'ny15-atk-splinter', skill: 'ny4-s1-comet' },
    fx: { skill: ['ny4-s1-focus', 'ny-s1-charge', 'ny4-s1-geode'], skill2: ['ny-s2-rune', 'ny7-s2-crystals-back', 'ny7-s2-crystals-front', 'ny-s2-hit'],
      ult: ['ny-ult-circle', 'ny-ult-aura-back', 'ny-ult-aura-front', 'ny-ult-charge', 'ny-ult-vanish', 'ny6-ult-gate', 'ny6-ult-fall', 'ny6-ult-crash-back', 'ny6-ult-crash-front', 'ny-ult-hit'] },
    companion: {
      loop: 'ny-crystal', vanish: 'ny-warp-out', reappear: 'ny-warp-in',
      clips: {
        // S1: the charge strip draws the crystal (brighten → aim), then the crystal IS the projectile; one hit; it
        // dissolves on contact (the rush hit FX) and reforms beside her — no return flight, never two crystals
        skill: { hide: 'CHARGE_START', show: 'impact', delay: 0.15, max: 2.5, vanish: false,
          states: { CHARGE_START: 'Charging', STRIKE_START: 'Aligning', DAMAGE: 'Rushing', impact: 'Impact' } },
        // S2: it dissolves (warp out), the eruption happens under the target, it reforms (REAPPEAR_START)
        skill2: { hide: 'VANISH_START', show: 'REAPPEAR_START', max: 2.0,
          states: { VANISH_START: 'Vanishing', CHARGE_START: 'Hidden', DAMAGE: 'Impact', REAPPEAR_START: 'Manifesting' } },
        // Ult: the charge strip draws it charging → it dissolves (VANISH_START) → the giant crystal descends
        // (STRIKE_START) → impact → the normal crystal reforms (REAPPEAR_START)
        ult: { hide: 'CHARGE_START', show: 'REAPPEAR_START', max: 3.2, vanish: false,
          states: { CHARGE_START: 'Charging', VANISH_START: 'Vanishing', STRIKE_START: 'Descending', DAMAGE: 'Impact',
            REAPPEAR_START: 'Manifesting' } },
      },
    },
    anims: {
      idle: { row: 0, frames: 18, ms: 120 },
      walk: { row: 1, frames: 17, ms: 50, pace: runPace(17, 50) },
      hurt: { row: 2, frames: 15, ms: 35 },
      die: { row: 3, frames: 23, ms: 65 },
      // Arcane Bolt: palm up → the arm sweeps forward → release (PROJECTILE_SPAWN = DAMAGE 0.32 s, the bolt leaves the
      // crystal: FX muzzle) → held → withdraw · 0.76 s
      attack: { row: 4, frames: 19, ms: 40, events: { DAMAGE: 8, RECOVERY_START: 14 } },
      // Amethyst Rush: gather (CRYSTAL_CHARGE = CHARGE_START 0.05 s) → aim (CRYSTAL_ALIGN = STRIKE_START 0.55 s) →
      // release (CRYSTAL_LAUNCH = DAMAGE 0.595 s: the crystal flies; its hit lands on arrival) → held → withdraw · 1.15 s
      skill: { row: 5, frames: 23, ms: 50, seq: Array.from({ length: 23 }, (_, i) => i),
        steps: [50, 50, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 55, 55, 55, 55, 55, 55, 55, 55, 55, 55],
        events: { CAST_START: 0, CHARGE_START: 1, STRIKE_START: 12, DAMAGE: 13, RECOVERY_START: 17 },
        impact: { hitStopMs: 50, shakePx: 4, shakeMs: 130 } },
      // Amethyst Eruption: hand to chest (CRYSTAL_VANISH = VANISH_START 0.20 s) → ground formation under the target
      // (GROUND_FORMATION = CHARGE_START 0.26 s) → raise (STRIKE_START 0.78 s) → eruption (VFX_SPAWN 0.88 s, ERUPTION
      // = DAMAGE 0.93 s) → crystal reforms (REAPPEAR_START 1.11 s) → arm comes down · 1.59 s
      skill2: { row: 6, frames: 30, ms: 50, seq: Array.from({ length: 30 }, (_, i) => i),
        steps: [50, 50, 50, 50, 60, 60, 60, 60, 60, 60, 60, 60, 50, 50, 50, 50, 50, 60, 60, 60, 60, 60,
          45, 45, 45, 45, 45, 45, 45, 45],
        events: { CAST_START: 0, VANISH_START: 4, CHARGE_START: 5, STRIKE_START: 14, VFX_SPAWN: 16, DAMAGE: 17, IMPACT: 17,
          REAPPEAR_START: 20, RECOVERY_START: 22 },
        impact: { hitStopMs: 60, shakePx: 5, shakeMs: 160 } },
      // Arcane Catastrophe: turn → hands gather (CRYSTAL_CHARGE = CHARGE_START 0.35 s, peak 1.12 s) → crystal dissolves
      // (VANISH_START 1.34 s) → the giant crystal manifests above the area (GIANT_MANIFEST = STRIKE_START 1.42 s) →
      // descends (no damage) → FINAL_IMPACT = DAMAGE 1.875 s (one hit per enemy) → crystal reforms (REAPPEAR_START
      // 2.195 s) · 2.60 s
      ult: { row: 7, frames: 29, ms: 80, seq: Array.from({ length: 29 }, (_, i) => i),
        steps: [70, 70, 70, 70, 70, 110, 110, 110, 110, 110, 110, 110, 110, 110, 80, 91, 91, 91, 91, 91,
          80, 80, 80, 80, 80, 80, 80, 80, 80],
        events: { CAST_START: 0, CHARGE_START: 5, CHARGE_PEAK: 12, VANISH_START: 14, STRIKE_START: 15, DAMAGE: 20,
          IMPACT: 20, RECOVERY_START: 23, REAPPEAR_START: 24 },
        impact: { hitStopMs: 120, shakePx: 10, shakeMs: 320, zoomPct: 5 },
        eventFeel: { CHARGE_PEAK: { zoomPct: 2, shakeMs: 200 }, STRIKE_START: { shakePx: 3, shakeMs: 150 } } },
    },
  },
  'hero-bailong.png': {
    // v4 rework (user 2026-12-04, assets/heroes/BaiLong/v4 → tools/sprites/bailong_v4.py): painted, motions only (no VFX
    // layer yet — trails / crescent / dust painted into the motion sheets stay in the frames). 240 × 230 cells, feet
    // 15 px above the cell bottom (bottom-anchored like every hero sheet) — the tall cell holds the Ultimate leap.
    cols: 59, rows: 8, cellW: 240, cellH: 230,
    // spearTip = S1 release frame (row 5 F10: +96 px ahead, 37 px above the feet) · skillOrigin = S2 chest at the sweep
    anchors: { feet: [0, 27.25], bodyCenter: [0, -21], spearTip: [120, -19], skillOrigin: [15, -35] },
    attackFx: ['bl15-atk-tide'],
    anims: {
      // idle: every 3rd of the 54-frame breathing loop · run: one 16-frame stride
      idle: { row: 0, frames: 18, ms: 125 },
      walk: { row: 1, frames: 16, ms: 50, pace: runPace(16, 50) },
      hurt: { row: 2, frames: 10, ms: 45 },
      // basic thrust: stance → wind-up → spear fully out (source F8) = DAMAGE 0.24 s → return · 0.56 s
      attack: { row: 3, frames: 14, ms: 40, events: { DAMAGE: 6, RECOVERY_START: 8 } },
      die: { row: 4, frames: 20, ms: 70 },
      // S1 lunge: crouch → LUNGE (baked forward slide) → full extension = DAMAGE 0.50 s → hold → recoil · 1.08 s
      skill: {
        row: 5, frames: 24, ms: 45, seq: Array.from({ length: 24 }, (_, i) => i),
        steps: [50, 50, 50, 50, 50, 50, 50, 35, 35, 35, 60, 60, 60, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 6, STRIKE_START: 7, VFX_SPAWN: 10, DAMAGE: 10, RECOVERY_START: 13 },
        // the bolt reports one impact per cell it reaches (DAMAGE.travel)
        impact: [{ hitStopMs: 40, shakePx: 3, shakeMs: 130 }, { shakePx: 2, shakeMs: 110 }, { shakePx: 2, shakeMs: 110 }],
      },
      // S2 crescent sweep: raise overhead → sweep (baked blue crescent) → arc complete = DAMAGE 0.505 s → slide in the
      // dust → recover · 1.28 s
      skill2: {
        row: 6, frames: 27, ms: 45, seq: Array.from({ length: 27 }, (_, i) => i),
        steps: [50, 50, 50, 50, 55, 55, 55, 35, 35, 35, 35, 70, 70, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45],
        events: { CAST_START: 0, ANTICIPATION_PEAK: 6, STRIKE_START: 7, VFX_SPAWN: 10, DAMAGE: 11, IMPACT: 11, RECOVERY_START: 15 },
        impact: { hitStopMs: 60, shakePx: 3, shakeMs: 150 },
      },
      // Ultimate — one continuous combo from the two ult sheets (user 2026-12-04): CHARGE crouch held 0.38 s → rise →
      // TWIRL (hits 1–2, 1.13 / 1.37 s) → THRUST + dragon fire breath (hits 3–4, 1.81 / 2.03 s) → crouch → LEAP (apex
      // held) → SLAM the ground (hit 5, 2.855 s) → dust → recover · 3.43 s · 5 hits (user 2026-12-05), kit weights
      // 10 / 12 / 15 / 18 / 45 % (same total)
      ult: {
        row: 7, frames: 59, ms: 45, seq: Array.from({ length: 59 }, (_, i) => i),
        steps: [
          80, 70, 70, 70, 380, 50, 50,                                        // charge crouch → hold → rise
          50, 50, 50, 50,                                                     // raise the spear
          40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40, 40,  // twirl
          40, 90, 60, 70, 90,                                                 // thrust → hold
          60, 90,                                                             // crouch for the leap
          45, 45, 45, 45, 45, 45, 90, 45, 45, 45, 45, 45,                     // leap (apex held) → dive
          120, 70, 60, 60, 60, 60, 60, 60, 60,                                // slam → dust → recover
        ],
        events: {
          CAST_START: 0, CHARGE_START: 1, CHARGE_PEAK: 4, ANTICIPATION_PEAK: 9, STRIKE_START: [11, 18, 31, 34, 38],
          FINAL_ANTICIPATION: 44, DAMAGE: [15, 21, 32, 35, 50], IMPACT: [15, 21, 32, 35, 50], RECOVERY_START: 53,
        },
        impact: [
          { hitStopMs: 25, shakePx: 2, shakeMs: 100 },
          { hitStopMs: 30, shakePx: 3, shakeMs: 110 },
          { hitStopMs: 40, shakePx: 4, shakeMs: 140 },
          { hitStopMs: 50, shakePx: 5, shakeMs: 160 },
          { hitStopMs: 120, shakePx: 10, shakeMs: 320, zoomPct: 6 },
        ],
        eventFeel: { CHARGE_PEAK: { zoomPct: 2, shakeMs: 220 }, FINAL_ANTICIPATION: { zoomPct: 3, shakeMs: 260 } },
      },
    },
    // S1 dragon bolt · S2 the old Sweeping Moon wave · Ult the baked hybrid dragon (user 2026-12-05)
    fx: {
      skill: ['bl5-s1-dragon', 'bl5-s1-splash'],
      skill2: ['bl6-s2-moon', 'bl6-s2-cut'],
      ult: [
        'bl9-ult-charge-back', 'bl9-ult-charge-front', 'bl9-ult-breath-back', 'bl9-ult-breath-front',
        'bl9-ult-climb-back', 'bl9-ult-climb-front', 'bl9-ult-slam-back', 'bl9-ult-slam-front',
      ],
    },
  },
};

/** ชื่อ clip ในข้อมูลมอนสเตอร์ → ท่าของ unit-sprite */
const CLIP_ANIM: Record<string, SpriteAnim> = { idle: 'idle', move: 'walk', hurt: 'hurt', death: 'die', attack: 'attack' };

/**
 * แผ่น sprite ของมอนสเตอร์จาก AnimationConfig (แถว/เฟรมเลขบนแผ่นอาร์ต เริ่ม 1 → 0-based)
 * attack.hit = เฟรมของ event ที่ตัดสินการโจมตี · clip ร่าย (castDriven) → ท่า `cast` พร้อม castStart/activate
 */
export function monsterSheet(anim: AnimationConfig, attackEvent?: string, projectile?: string): SheetDef {
  const anims: SheetDef['anims'] = {};
  const casts: Record<string, AnimDef> = {};
  let cols = 0, rows = 0;
  for (const [name, c] of Object.entries(anim.clips)) {
    cols = Math.max(cols, c.frames);
    rows = Math.max(rows, c.row);
    const ev = (e: string) => c.events?.find(m => m.event === e)?.frame;
    if (c.castDriven) {
      const a: AnimDef = { row: c.row - 1, frames: c.frames, ms: c.frameMs, castStart: (ev('CAST_START') ?? 1) - 1, activate: (ev('SKILL_ACTIVATE') ?? c.frames) - 1 };
      anims.cast ??= a;
      (casts[name] = a);
      continue;
    }
    const key = CLIP_ANIM[name];
    if (!key) continue;
    const hitFrame = name === 'attack' && attackEvent ? ev(attackEvent) : undefined;
    anims[key] = {
      row: c.row - 1,
      frames: c.frames,
      ...(c.frameMs !== FRAME_MS && key !== 'idle' ? { ms: c.frameMs } : {}),
      ...(hitFrame ? { hit: hitFrame - 1 } : {}),
    };
  }
  return {
    cols, rows, anims, ...(anim.cellH ? { cellH: anim.cellH } : {}), ...(anim.cellW ? { cellW: anim.cellW } : {}),
    ...(anim.displayScale ? { displayScale: anim.displayScale } : {}),
    ...(Object.keys(casts).length > 1 ? { casts } : {}), ...(projectile ? { projectile: { attack: projectile } } : {}),
  };
}

for (const m of Object.values(MONSTERS)) {
  const sheet = m.animation.sheet;
  if (!sheet || SHEETS[sheet]) continue;
  const proj = m.attack.projectileId ? PROJECTILES[m.attack.projectileId]?.fx : undefined;
  SHEETS[sheet] = monsterSheet(m.animation, m.attack.event, proj);
}

for (const name of ['wooden-disciple','training-wisp','spirit-examiner','grand-training-sentinel','ore-beetle','cave-gnawer','relic-scavenger','ancient-forge-guardian']) {
  const sheet = SHEETS[`enemy-${name}.png`], monster = MONSTERS[name.replaceAll('-', '_')];
  sheet.pixelated = true;
  sheet.preloadFx = [...new Set(monster.skills.flatMap(id => {
    const skill = MONSTER_SKILLS[id], stage = skill.stagedFx;
    return [skill.fx?.id, skill.hitFx, stage?.charge, stage?.main, stage?.residual,
      skill.groundTargets?.markFx, skill.groundTargets?.impactFx,
      ...skill.effects.flatMap(e => e.type === 'PROJECTILE' ? [PROJECTILES[e.projectileId]?.fx] : [])]
      .filter((n): n is string => !!n);
  }))];
}

SHEETS['enemy-grand-training-sentinel.png'].monsterFx = {
  slam: { cast: ['ts11-raise-back', 'ts11-raise-front'], activate: ['ts11-slam-back', 'ts11-slam-front'] },
  stomp: { cast: ['ts11-gate-back', 'ts11-gate-front'], activate: ['ts11-burst-back', 'ts11-burst-front'] },
};
SHEETS['enemy-spirit-examiner.png'].monsterFx = {
  chant: { cast: ['se13-scroll-back', 'se13-scroll-front'], activate: ['se13-decree-back', 'se13-decree-front'] },
};
SHEETS['enemy-spirit-examiner.png'].statusFx = { rally_haste: { start: 'se13-band-on-front', loop: 'se13-band-front', end: 'se13-band-off-front' } };
SHEETS['enemy-ancient-forge-guardian.png'].monsterFx = {
  core: { cast: ['forge-core-body-charge', 'forge-core-vent-rear', 'forge-core-vent-mid', 'forge-core-vent-front'] },
};

for (const name of ['young-treant', 'elder-treant', 'dark-shaman', 'corrupted-treant', 'mist-witch'] as const) {
  const sheet = `enemy-fa-${name}.png` as const;
  SHEETS[sheet].displayScale = approvedMonsterScale(sheet);
}
Object.assign(SHEETS['enemy-fa-alpha-wolf.png'], {
  monsterFx: { howl: { cast: ['aw11-gather-back', 'aw11-gather-front'], activate: ['aw11-howl-back', 'aw11-howl-front'] } },
  statusFx: { alpha_pack_command: { start: 'aw11-mantle-on-front', loop: 'aw11-mantle-front', end: 'aw11-mantle-off-front' } },
  preloadFx: ['aw11-claw'],
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-jadecrest-guardian.png'], JADECREST_PRESENTATION);
// Phase glow and shield follow their actual statuses. Cast FX are cancelled by interrupts.
Object.assign(SHEETS['enemy-fa-goblin-king.png'], {
  pixelated: true,
  monsterFx: {
    quake: { cast: ['gk10-quake-charge-back', 'gk10-quake-charge-front'], activate: ['gk10-quake-back', 'gk10-quake-front'] },
    rally: { cast: ['gk10-throne-back', 'gk10-throne-front'], activate: ['gk10-decree-back', 'gk10-decree-front'] },
  },
  statusFx: { thorn_fury: { start: 'gk13-fury-on-front', loop: 'gk13-fury-front' } },
  preloadFx: ['gk10-gate-front'],
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-briar-guard.png'], {
  pixelated: true, statusFx: { briar_stance: { start: 'bg13-ward-on', loop: 'bg13-ward', end: 'bg13-ward-off' } },
  damageFx: { briar_stance: 'bg13-ward-hit' },
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-spore-seer.png'], {
  pixelated: true, monsterFx: { bloom: { cast: ['ss13-lantern-back', 'ss13-lantern-front'] } },
  statusFx: { spore_haze: { loop: 'ss13-haze-front' } }, preloadFx: ['ss13-burst-front'],
} satisfies Partial<SheetDef>);
// Infected forest. Cast-bound motes are cancelled on interrupt. Contact strips follow actual hit recipients.
Object.assign(SHEETS['enemy-fa-blister-beetle.png'], {
  pixelated: true, monsterFx: { venom: { cast: ['bb13-venom'] } }, statusFx: { blight: { loop: 'bb13-blight-front' } }, preloadFx: ['bb13-bite-front'],
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-sicklehorn.png'], {
  pixelated: true, statusFx: { root: { start: 'sh11-snare-on-front', loop: 'sh11-snare-front', end: 'sh11-snare-off-front' } },
  monsterFx: { snare: { cast: ['sh11-moonrise-back', 'sh11-moonrise-front'] }, gore: { cast: ['sh11-lower-back', 'sh11-lower-front'], activate: ['sh11-gore-back', 'sh11-gore-front'] } },
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-hollow-maw.png'], {
  pixelated: true, preloadFx: ['hm10-spore-front'],
  monsterFx: { bellow: { cast: ['hm10-breath-back', 'hm10-breath-front'], activate: ['hm10-bellow-back', 'hm10-bellow-front'] },
    rend: { cast: ['hm10-claw-back', 'hm10-claw-front'], activate: ['hm10-rend-back', 'hm10-rend-front'] } },
  statusFx: { scarlet_fever: { start: 'hm13-fever-on-front', loop: 'hm13-fever-front' } },
} satisfies Partial<SheetDef>);
// The Enraged Forest burst and aura both belong to the phase status.
Object.assign(SHEETS['enemy-fa-elder-treant.png'], {
  statusFx: {
    enraged_forest: { start: 'fa-enraged', loop: 'fa-enraged-aura' },
    root: { start: 'et10-grasp-front', loop: 'et10-hold-front', end: 'et10-wither-front' },
    bark_guard: { start: 'et11-guard-on-front', loop: 'et11-guard-front', end: 'et11-guard-off-front' },
  },
  monsterFx: { slam: { cast: ['et10-slam-gather-back', 'et10-slam-gather-front'], activate: ['et10-slam-back', 'et10-slam-front'] },
    roots: { cast: ['et10-roots-call-back', 'et10-roots-call-front'] },
    call: { cast: ['et11-ring-back', 'et11-ring-front'], activate: ['et11-ring-open-back', 'et11-ring-open-front'] }, bark: { cast: ['et11-guard-gather-back', 'et11-guard-gather-front'] } },
  preloadFx: ['et11-bud-front', 'et10-splinter'],
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-mist-wraith.png'], {
  monsterFx: { slash: { cast: ['mw13-scythe'] } }, blinkFx: 'mw13-arrive-front', preloadFx: ['mw13-fade-front', 'mw13-reap-front'],
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-dark-shaman.png'], {
  monsterFx: { hex: { cast: ['ds13-nails-back', 'ds13-nails-front'] },
    chant: { cast: ['ds13-chant-back', 'ds13-chant-front'], activate: ['ds13-chorus-back', 'ds13-chorus-front'] } },
  statusFx: { weakened: { start: 'ds13-pin-on-front', loop: 'ds13-pin-front', end: 'ds13-pin-off-front' },
    dark_chant_buff: { start: 'ds13-mantle-on-front', loop: 'ds13-mantle-front', end: 'ds13-mantle-off-front' } },
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-fa-mist-witch.png'], {
  monsterFx: { fog: { cast: ['wt13-pour-back', 'wt13-pour-front'] }, veil: { cast: ['wt13-spin-back', 'wt13-spin-front'] } },
  fieldFx: { start: 'wt13-fog-rise-front', loop: 'wt13-fog-front', end: 'wt13-fog-sink-front', loopAfterStart: true },
  statusFx: { veil_curse: { start: 'wt13-web-on-front', loop: 'wt13-web-front', end: 'wt13-web-off-front' } },
} satisfies Partial<SheetDef>);
// Forest Oblivion (user forest_oblivion.zip 2026-11-08): the Core / phase / death states own their VFX; skill casts bind
// theirs through monsterFx (Pulse charge on the Core during the cast → wave on release; Root Crush ground impact on
// release). Root Eruption warning / roots come from `groundTargets`, the Dark Mist zone from `fieldFx` (Formation, then
// the loop for the zone's life). Core = the chest crystal of the idle pose (atlas 106,103 in a 200 × 198 cell, feet 184).
Object.assign(SHEETS['enemy-fa-forest-oblivion.png'], {
  displayScale: approvedMonsterScale('enemy-fa-forest-oblivion.png'),
  anchors: { core: bossPoint([7.5, -72.75], approvedMonsterScale('enemy-fa-forest-oblivion.png')) },
  statusFx: {
    exposed_core: { start: 'fo-core-open', loop: 'fo-core-loop' },
    oblivion_awakening: { start: 'fo-p2-activate', loop: 'fo-p2-loop' },
  },
  damageFx: { exposed_core: 'fo-core-hit' },
  deathFx: 'fo-death',
  monsterFx: {
    crush: { cast: ['fo11-maw-warn-back', 'fo11-maw-warn-front'], activate: ['fo11-maw-back', 'fo11-maw-front'] },
    mist: { cast: ['fo11-pour-back', 'fo11-pour-front'] },
    pulse: { cast: ['fo10-pulse-gather-back', 'fo10-pulse-gather-front'],
      activate: ['fo10-pulse-tide-back', 'fo10-pulse-burst-back', 'fo10-pulse-tide-front', 'fo10-pulse-burst-front'] },
  },
  fieldFx: { start: 'fo11-mere-rise-front', loop: 'fo11-mere-front', end: 'fo11-mere-sink-front', loopAfterStart: true },
  preloadFx: ['fo10-root-mark', 'fo10-root-spire-front'],
} satisfies Partial<SheetDef>);
Object.assign(SHEETS['enemy-solar-oculus.png'], SOLAR_PRESENTATION);
SHEETS['enemy-solar-oculus.png'].anims.idle!.ms=125;
// Floating physical body sits lower; source pixels and the 3x2 logical body are unchanged.
for (const clip of new Set([...Object.values(SHEETS['enemy-solar-oculus.png'].anims), ...Object.values(SHEETS['enemy-solar-oculus.png'].casts ?? {})])) {
  if (clip) clip.root=[[0,0,16]];
}

const AEGIS_VISUAL_SCALE = approvedMonsterScale('enemy-aegis-sentinel.png');
const AEGIS_BARRIER_RATIO = AEGIS_VISUAL_SCALE / 1.6;
// The source tip curve holds each body pose then jumps in 1 ms. Blend the
// light across pose changes and let it descend to the contact point on release.
const judgementLight: NonNullable<FxTrack['motion']> = AEGIS_S3_TIP_MOTION.map(([t,x,y],i) =>
  [t * .6 + (i === 0 ? 0 : i % 2 ? -33 : 33), x * AEGIS_VISUAL_SCALE, y * AEGIS_VISUAL_SCALE]);
judgementLight.push([1800, (117.5 - AEGIS_S3_TIP_ANCHOR[0]) * AEGIS_VISUAL_SCALE,
  (11 - AEGIS_S3_TIP_ANCHOR[1]) * AEGIS_VISUAL_SCALE]);

// Aegis: all tiers share one source-pixel sheet, status-owned barrier and core effects.
Object.assign(SHEETS['enemy-aegis-sentinel.png'], {
  displayScale:AEGIS_VISUAL_SCALE,pixelated: true, hitFlashStrength: .35,
  attackFx: ['ae-attack-thrust'], preloadFx: ['ae12-struck'],
  anchors: { weaponTip: bossPoint([186,-110],AEGIS_VISUAL_SCALE), judgementTip: bossPoint(AEGIS_S3_TIP_ANCHOR,AEGIS_VISUAL_SCALE), judgementImpact: bossPoint([117.5,11],AEGIS_VISUAL_SCALE), shieldCore: bossPoint([0,-44],AEGIS_VISUAL_SCALE) },
  statusFx: { aegis_guard: { start: 'ae12-wall-on-front', loop: 'ae12-wall-front', end: 'ae12-wall-off-front' }, broken: { loop: 'ae-core' }, aegis_exposed: {loop:'ae-core'} },
  damageFx: { aegis_guard: 'ae12-wall-hit' }, deathFx: 'ae-death',
  monsterFx: {
    guard: { cast: ['ae12-call-back', 'ae12-call-front'] },
    lance: { cast: ['ae12-forge-back', 'ae12-forge-front'], activate: ['ae12-recoil-back', 'ae12-river-back', 'ae12-river-front', 'ae12-recoil-front'] },
    judgement: { cast: ['ae12-seal-back', 'ae12-seal-front', 'ae12-tip'], activate: ['ae12-doors-back', 'ae12-doors-front'], tracks: {
      'ae12-tip': { durationMs: 1800, alpha: [[0,0],[72,.8],[600,1],[1800,1]], motion: judgementLight },
    } },
  },
} satisfies Partial<SheetDef>);
// Release pose held for the full beam; returning walk is presentation-only.
SHEETS['enemy-aegis-sentinel.png'].casts!['lance_firing']={row:6,frames:13,ms:2550,castStart:12,activate:12};
// The supplied death settles in place: fade with the shutdown VFX rather than leaving a standing corpse.
Object.assign(SHEETS['enemy-aegis-sentinel.png'].anims.die!, {
  seq: Array.from({ length: 20 }, (_, i) => i), steps: Array(20).fill(70),
  opacity: [[0, 1], [10, .9], [19, 0]],
} satisfies Partial<AnimDef>);


// The artifact effects before 2026-12-27 (tools/sprites/relics.cjs), kept but no longer bound: `relicFxName` points at 'rl16-*'.
const relicTiming: Record<RelicKind, [fitCells: number, frameMs: number, dy: number]> = {
  dragon_pearl: [2.65, 31, -9],
  thunder_eye: [2.45, 26, -6],
  night_fang: [1.95, 24, -12],
  crimson_thorn: [1.67, 28, -8],
  eternal_aegis: [1.92, 39, -10],
  jade_heart: [1.88, 38, -10],
  jade_lotus: [1.8, 39, -6],
  dawn_bell: [1.92, 40, -18],
  soul_lantern: [1.8, 37, -45],
  fate_hourglass: [1.58, 39, -86],
  star_core: [1.55, 32, -93],
  moon_chalice: [1.68, 38, -79],
};
const relicBursts: Record<string, FxDef> = {};
for (const kind of KINDS) {
  const name = 'relic-' + kind.replace('_', '-');
  const [fitCells, frameMs, dy] = relicTiming[kind];
  relicBursts[name] = {
    file: 'fx-' + name + '.png', frames: 24, w: 200, h: 200, frameMs, fitCells, dy,
    at: 'target', on: 'impact', attach: kind !== 'dragon_pearl',
  };
}

export const FX: Record<string, FxDef> = {
  // Artifacts (user 2026-12-27, tools/sprites/hd: relics.py, small models from b_charms.py). At the feet of the one the proc happens to; the
  // pearl stays where it fell, everything else goes with them.
  'rl16-dragon-pearl-back': { file: 'fx-artifact-pearl-back.png', frames: 21, w: 376, h: 132, frameMs: 1000 / 30, pivot: [0.5, 0.54545], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: false, layer: 'under', bakedBloom: true },
  'rl16-dragon-pearl': { file: 'fx-artifact-pearl-front.png', frames: 21, w: 348, h: 356, frameMs: 1000 / 30, pivot: [0.51437, 0.84551], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: false, pair: 'rl16-dragon-pearl-back', bakedBloom: true },
  'rl16-thunder-eye-back': { file: 'fx-artifact-eye-back.png', frames: 20, w: 252, h: 94, frameMs: 1000 / 30, pivot: [0.50198, 0.53191], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'rl16-thunder-eye': { file: 'fx-artifact-eye-front.png', frames: 20, w: 283, h: 326, frameMs: 1000 / 30, pivot: [0.5, 0.84969], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, pair: 'rl16-thunder-eye-back', bakedBloom: true },
  'rl16-night-fang': { file: 'fx-artifact-fang.png', frames: 17, w: 253, h: 324, frameMs: 1000 / 30, pivot: [0.50593, 0.80247], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, bakedBloom: true },
  'rl16-crimson-thorn-back': { file: 'fx-artifact-thorn-back.png', frames: 22, w: 104, h: 81, frameMs: 1000 / 30, pivot: [0.51442, 1.2963], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'rl16-crimson-thorn': { file: 'fx-artifact-thorn-front.png', frames: 22, w: 229, h: 199, frameMs: 1000 / 30, pivot: [0.5, 0.75879], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, pair: 'rl16-crimson-thorn-back', bakedBloom: true },
  'rl16-eternal-aegis-back': { file: 'fx-artifact-aegis-back.png', frames: 29, w: 254, h: 256, frameMs: 1000 / 30, pivot: [0.50197, 0.79688], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'rl16-eternal-aegis': { file: 'fx-artifact-aegis-front.png', frames: 29, w: 285, h: 280, frameMs: 1000 / 30, pivot: [0.5, 0.85714], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, pair: 'rl16-eternal-aegis-back', bakedBloom: true },
  'rl16-jade-heart-back': { file: 'fx-artifact-heart-back.png', frames: 30, w: 356, h: 168, frameMs: 1000 / 30, pivot: [0.5, 0.67857], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'rl16-jade-heart': { file: 'fx-artifact-heart-front.png', frames: 30, w: 304, h: 203, frameMs: 1000 / 30, pivot: [0.5, 0.75369], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, pair: 'rl16-jade-heart-back', bakedBloom: true },
  'rl16-jade-lotus-back': { file: 'fx-artifact-lotus-back.png', frames: 30, w: 261, h: 225, frameMs: 1000 / 30, pivot: [0.5, 0.79556], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'rl16-jade-lotus': { file: 'fx-artifact-lotus-front.png', frames: 30, w: 255, h: 256, frameMs: 1000 / 30, pivot: [0.5, 0.82812], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, pair: 'rl16-jade-lotus-back', bakedBloom: true },
  'rl16-dawn-bell-back': { file: 'fx-artifact-toll-back.png', frames: 31, w: 217, h: 266, frameMs: 1000 / 30, pivot: [0.5, 0.94361], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'rl16-dawn-bell': { file: 'fx-artifact-toll-front.png', frames: 31, w: 257, h: 287, frameMs: 1000 / 30, pivot: [0.49611, 0.8676], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, pair: 'rl16-dawn-bell-back', bakedBloom: true },
  'rl16-soul-lantern': { file: 'fx-artifact-lamp.png', frames: 32, w: 256, h: 320, frameMs: 1000 / 30, pivot: [0.50195, 0.87188], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, bakedBloom: true },
  'rl16-fate-hourglass': { file: 'fx-artifact-glass.png', frames: 28, w: 237, h: 266, frameMs: 1000 / 30, pivot: [0.5, 0.9812], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, bakedBloom: true },
  'rl16-star-core': { file: 'fx-artifact-star.png', frames: 23, w: 283, h: 295, frameMs: 1000 / 30, pivot: [0.49647, 0.95593], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, bakedBloom: true },
  'rl16-moon-chalice': { file: 'fx-artifact-cup.png', frames: 31, w: 265, h: 310, frameMs: 1000 / 30, pivot: [0.5, 0.90968], scale: 4 / 9, at: 'target', on: 'impact', dy: 27.25, attach: true, bakedBloom: true },
  // Round 6 (user 2026-12-22, tools/sprites/hd: solids from Blender). Sizes and pivots come from apply.py
  'el6-s1-wick': { file: 'fx-elira-s1-wick.png', frames: 17, w: 160, h: 130, frameMs: 1000 / 30,
    pivot: [0.5, 0.52308], scale: 4 / 9, at: 'self', on: 'vfx', orient: 'flip', dx: 30, dy: -62.75, attach: true, bakedBloom: true },
  'el6-s1-lantern-back': { file: 'fx-elira-s1-lantern-back.png', frames: 35, w: 187, h: 199, frameMs: 1000 / 30,
    pivot: [0.5, 0.84422], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'el6-s1-lantern-front': { file: 'fx-elira-s1-lantern-front.png', frames: 35, w: 203, h: 288, frameMs: 1000 / 30,
    pivot: [0.5, 0.88542], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'el6-s2-wings-back': { file: 'fx-elira-s2-wings-back.png', frames: 38, w: 426, h: 323, frameMs: 1000 / 30,
    pivot: [0.5, 0.86378], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'el6-s2-wings-front': { file: 'fx-elira-s2-wings-front.png', frames: 38, w: 375, h: 280, frameMs: 1000 / 30,
    pivot: [0.49867, 0.83214], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'lu6-s1-chalice-back': { file: 'fx-lucien-s1-chalice-back.png', frames: 33, w: 197, h: 200, frameMs: 1000 / 30,
    pivot: [0.5, 0.835], scale: 4 / 9, at: 'target', on: 'impact', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'lu6-s1-chalice-front': { file: 'fx-lucien-s1-chalice-front.png', frames: 33, w: 176, h: 258, frameMs: 1000 / 30,
    pivot: [0.64489, 0.94186], scale: 4 / 9, at: 'target', on: 'impact', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'lu6-s1-thorns-back': { file: 'fx-lucien-s1-thorns-back.png', frames: 21, w: 108, h: 89, frameMs: 1000 / 30,
    pivot: [0.50463, 1.97753], scale: 4 / 9, at: 'self', on: 'impact', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'lu6-s1-thorns-front': { file: 'fx-lucien-s1-thorns-front.png', frames: 21, w: 145, h: 92, frameMs: 1000 / 30,
    pivot: [0.5, 1.71739], scale: 4 / 9, at: 'self', on: 'impact', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'dr6-s2-well-back': { file: 'fx-draeven-s2-well-back.png', frames: 26, w: 201, h: 169, frameMs: 1000 / 30,
    pivot: [0.49751, 0.78107], scale: 4 / 9, at: 'self', event: 'CHARGE_START', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'dr6-s2-well-front': { file: 'fx-draeven-s2-well-front.png', frames: 26, w: 190, h: 173, frameMs: 1000 / 30,
    pivot: [0.63684, 0.85549], scale: 4 / 9, at: 'self', event: 'CHARGE_START', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'dr6-s2-claw': { file: 'fx-draeven-s2-claw.png', frames: 34, w: 263, h: 365, frameMs: 1000 / 40,
    pivot: [0.11787, 0.70274], scale: 8 / 15, onLane: true, at: 'self', event: 'STRIKE_START', orient: 'flip', dy: 27.25, attach: false, bakedBloom: true },
  'dr6-ult-oath-back': { file: 'fx-draeven-ult-oath-back.png', frames: 33, w: 160, h: 268, frameMs: 1000 / 30,
    pivot: [0.51562, 0.89925], scale: 4 / 9, at: 'self', on: 'cast', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'dr6-ult-oath-front': { file: 'fx-draeven-ult-oath-front.png', frames: 33, w: 139, h: 250, frameMs: 1000 / 30,
    pivot: [0.49281, 0.912], scale: 4 / 9, at: 'self', on: 'cast', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'dr6-ult-crown-back': { file: 'fx-draeven-ult-crown-back.png', frames: 39, w: 389, h: 314, frameMs: 1000 / 30,
    pivot: [0.49936, 0.71178], scale: 8 / 15, onLane: true, at: 'self', on: 'impact', orient: 'flip', dx: 150, dy: 27.25, attach: false, layer: 'under', bakedBloom: true },
  'dr6-ult-crown-front': { file: 'fx-draeven-ult-crown-front.png', frames: 39, w: 392, h: 238, frameMs: 1000 / 30,
    pivot: [0.50064, 0.64496], scale: 8 / 15, onLane: true, at: 'self', on: 'impact', orient: 'flip', dx: 150, dy: 27.25, attach: false, bakedBloom: true },
  'mo6-s2-eye': { file: 'fx-mordrienne-s2-eye.png', frames: 47, w: 375, h: 252, frameMs: 1000 / 30,
    pivot: [0.49733, 0.54762], scale: 4 / 9, at: 'target', groundArea: 'SQUARE_2', event: 'VFX_SPAWN', eventIndex: 0, orient: 'flip', dy: 27.25, layer: 'under', attach: false, bakedBloom: true },
  'mo6-s2-gaze-back': { file: 'fx-mordrienne-s2-gaze-back.png', frames: 23, w: 384, h: 354, frameMs: 1000 / 30,
    pivot: [0.50456, 0.78531], scale: 8 / 15, at: 'target', groundArea: 'SQUARE_2', event: 'VFX_SPAWN', eventIndex: 1, orient: 'flip', dy: 27.25, attach: false, layer: 'under', bakedBloom: true },
  'mo6-s2-gaze-front': { file: 'fx-mordrienne-s2-gaze-front.png', frames: 23, w: 363, h: 187, frameMs: 1000 / 30,
    pivot: [0.5062, 0.57219], scale: 8 / 15, at: 'target', groundArea: 'SQUARE_2', event: 'VFX_SPAWN', eventIndex: 1, orient: 'flip', dy: 27.25, attach: false, bakedBloom: true },
  'ny7-s2-crystals-back': { file: 'fx-nyra-s2-crystals-back.png', frames: 32, w: 333, h: 306, frameMs: 1000 / 30,
    pivot: [0.50225, 0.78758], scale: 8 / 15, at: 'target', groundArea: 'SQUARE_2', event: 'VFX_SPAWN', orient: 'flip', dy: 27.25, attach: false, layer: 'under', bakedBloom: true },
  'ny7-s2-crystals-front': { file: 'fx-nyra-s2-crystals-front.png', frames: 32, w: 362, h: 249, frameMs: 1000 / 30,
    pivot: [0.50069, 0.73896], scale: 8 / 15, at: 'target', groundArea: 'SQUARE_2', event: 'VFX_SPAWN', orient: 'flip', dy: 27.25, attach: false, bakedBloom: true },
  'my6-ult-cut1': { file: 'fx-moye-ult-cut1.png', frames: 28, w: 226, h: 227, frameMs: 1000 / 30,
    pivot: [0.5354, 0.4141], scale: 4 / 9, at: 'target', orient: 'flip', event: 'STRIKE_START', eventIndex: 0, dy: -22.75, attach: false, bakedBloom: true },
  'my6-ult-cut2': { file: 'fx-moye-ult-cut2.png', frames: 21, w: 281, h: 238, frameMs: 1000 / 30,
    pivot: [0.47331, 0.5042], scale: 4 / 9, at: 'target', orient: 'flip', event: 'STRIKE_START', eventIndex: 1, dy: -22.75, attach: false, bakedBloom: true },
  'my6-ult-cut3': { file: 'fx-moye-ult-cut3.png', frames: 14, w: 308, h: 270, frameMs: 1000 / 30,
    pivot: [0.37662, 0.52963], scale: 4 / 9, at: 'target', orient: 'flip', event: 'STRIKE_START', eventIndex: 2, dy: -22.75, attach: false, bakedBloom: true },
  'my6-ult-lance': { file: 'fx-moye-ult-lance.png', frames: 15, w: 560, h: 333, frameMs: 1000 / 40,
    pivot: [0.44464, 0.66667], scale: 8 / 15, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'my6-ult-pierce': { file: 'fx-moye-ult-pierce.png', frames: 40, w: 528, h: 345, frameMs: 1000 / 40,
    pivot: [0.37784, 0.44058], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', hitIndex: 3, dy: -22.75, attach: false, bakedBloom: true },
  ...relicBursts,
  // Aren S1 / S2 (user 2026-12-05, tools/sprites/aren_vfx.py — drawn at 1 atlas px, so scale 1 / FX_SCALE)
  // S1: bright amber halo behind the baked crescent (crescent centre +24 / −97 atlas px from the feet) + an upward hit burst
  'ar-s1-glow': {
    file: 'fx-aren-s1-glow.png', frames: 14, w: 260, h: 260, frameMs: 40, at: 'self', on: 'impact',
    dx: 30, dy: -93.75, scale: 2 / 3, layer: 'under', attach: true,
  },
  // the hit burst is drawn at 1 atlas px but shown 1.5× (user 2026-12-05: bigger, brighter)
  'ar-s1-hit': {
    file: 'fx-aren-s1-hit.png', frames: 14, w: 160, h: 160, frameMs: 34, at: 'target', on: 'impact', perHit: 1,
    pivot: [0.5, 84 / 160], dy: -22, scale: 1, orient: 'flip',
  },
  // S2 (user 2026-12-05): no ring under the feet — rising gold particles centred on the body (body centre = 15 atlas px
  // left of the cell centre and 40 px above the feet → dx −18.75, dy 27.5 − 50), behind the character; a flare on
  // activation, then a loop with the buff
  'ar-s2-burst': {
    file: 'fx-aren-s2-burst.png', frames: 20, w: 180, h: 220, frameMs: 35, at: 'self', event: 'SKILL_ACTIVATE',
    pivot: [0.5, 120 / 220], dx: -18.75, dy: -22.5, scale: 2 / 3, layer: 'under', attach: true,
  },
  'ar-s2-aura': {
    file: 'fx-aren-s2-aura.png', frames: 24, w: 180, h: 220, frameMs: 50, at: 'self',
    pivot: [0.5, 120 / 220], dx: -18.75, dy: -22.5, scale: 2 / 3, attach: true, opacity: 0.9,
  },
  // Golden Omnislash (tools/sprites/aren_vfx.py): Aren's body sits 15 atlas px left of the cell centre, feet +22 px
  // Lysa VFX (user 2026-12-06, tools/sprites/lysa_vfx.py): drawn at 1.5 × atlas px (scale 2 / 3), normal blending
  // Fei VFX (user 2026-12-07, tools/sprites/fei_vfx.py): drawn at 1.5 × atlas px (scale 2 / 3), normal blending.
  // One reusable arrow per skill, spawned once per shot; its last frame is the impact.
  'fe-arrow': { file: 'fx-fei-arrow.png', frames: 5, w: 72, h: 24, frameMs: 60, at: 'target', angle0: 0, scale: 2 / 3,
    muzzle: [37.5, -38.25] },
  'fe-s1-arrow': { file: 'fx-fei-s1-arrow.png', frames: 5, w: 96, h: 28, frameMs: 50, at: 'target', angle0: 0, scale: 2 / 3,
    muzzle: [37.5, -38.25] },
  'fe-s1-hit': { file: 'fx-fei-s1-hit.png', frames: 9, w: 72, h: 72, frameMs: 35, at: 'target', on: 'impact', perHit: 1,
    dy: -25, scale: 2 / 3, particles: [{ name: 'sparks', colors: [0xf5f5dc, 0xb4f5b4], count: 6, scale: 0.6 }] },
  'fe-s2-charge': { file: 'fx-fei-s2-charge.png', frames: 16, w: 72, h: 72, frameMs: 40, at: 'self', event: 'CHARGE_START',
    dx: 36, dy: -46.25, scale: 2 / 3, attach: true },
  'fe-s2-arrow': { file: 'fx-fei-s2-arrow.png', frames: 5, w: 140, h: 32, frameMs: 45, at: 'target', angle0: 0, scale: 2 / 3,
    muzzle: [37.5, -38.25] },
  'fe-s2-hit': { file: 'fx-fei-s2-hit.png', frames: 12, w: 110, h: 110, frameMs: 35, at: 'target', on: 'impact', perHit: 1,
    dy: -25, scale: 2 / 3, particles: [{ name: 'sparks', colors: [0x78ebaa, 0xffd76e], count: 14 }] },
  // Aura rises .35–.65 s, loops until the skill ends at 2.15 s, then fades for 400 ms.
  'fe-ult-aura-rise-back': { file: 'fx-fei-ult-aura-rise-back.png', frames: 12, w: 240, h: 320, frameMs: 25,
    at: 'self', event: 'CHARGE_START', layer: 'under', pivot: [0.5, 269 / 320], dy: 27.5, scale: 0.5, attach: true },
  'fe-ult-aura-rise-front': { file: 'fx-fei-ult-aura-rise-front.png', frames: 12, w: 240, h: 320, frameMs: 25,
    at: 'self', event: 'CHARGE_START', pivot: [0.5, 269 / 320], dy: 27.5, scale: 0.5, attach: true, opacity: 0.85 },
  'fe-ult-charge-back': { file: 'fx-fei-ult-charge-loop-back.png', frames: 8, w: 240, h: 320, frameMs: 93.75,
    repeat: 2, delayMs: 300, fadeOutMs: 400, at: 'self', event: 'CHARGE_START', layer: 'under',
    pivot: [0.5, 269 / 320], dy: 27.5, scale: 0.5, attach: true },
  'fe-ult-charge': { file: 'fx-fei-ult-charge-loop-front.png', frames: 8, w: 240, h: 320, frameMs: 93.75,
    repeat: 2, delayMs: 300, fadeOutMs: 400, at: 'self', event: 'CHARGE_START',
    pivot: [0.5, 269 / 320], dy: 27.5, scale: 0.5, attach: true, opacity: 0.85, particles: [{ name: 'jade-qi', duration: 1.5 }] },
  'fe-ult-tip-charge': { file: 'fx-fei-ult-tip-charge.png', frames: 25, w: 120, h: 120, frameMs: 50,
    fadeOutMs: 120, at: 'self', event: 'CHARGE_START', dx: 35, dy: -28.75, scale: 2 / 3, attach: true },
  'fe-ult-flash': { file: 'fx-fei-ult-split-release.png', frames: 12, w: 200, h: 180, frameMs: 35,
    at: 'self', event: 'PROJECTILE_SPAWN', dx: 35, dy: -28.75, scale: 2 / 3, attach: true },
  ...Object.fromEntries([-0.7, -0.35, 0, 0.35, 0.7].map((flightArc, i) => [`fe-ult-arrow-${'abcde'[i]}`, {
    file: 'fx-fei-ult-split-arrow.png', frames: 6, w: 150, h: 36, frameMs: 45,
    at: 'target', angle0: 0, scale: 2 / 3, flightArc, muzzleFacing: 'caster', muzzle: [35, -20.75],
  } satisfies FxDef])),
  'fe-ult-hit': { file: 'fx-fei-ult-hit.png', frames: 12, w: 100, h: 100, frameMs: 35, at: 'target', on: 'impact', perHit: 1,
    dy: -25, scale: 2 / 3, particles: [{ name: 'sparks', colors: [0x78ebaa, 0xfaf8e1, 0xffd76e], count: 10 }] },
  // Raven VFX (user 2026-12-09, tools/sprites/raven_vfx.py): drawn at 1.5 × atlas px (scale 4 / 9), normal blending
  // with a shadow-black rim; self canvases pivot on Raven's feet
  'rv-atk-slash': { file: 'fx-raven-atk-slash.png', frames: 10, w: 200, h: 200, frameMs: 30, at: 'self', delayMs: 230,
    pivot: [60 / 200, 185 / 200], dy: 27.5, scale: 4 / 9, attach: true },
  // the small impact where the axe bites (DAMAGE_01 0.36 s) — on the caster's reach, the basic attack has no target FX
  'rv-atk-hit': { file: 'fx-raven-atk-hit.png', frames: 10, w: 120, h: 120, frameMs: 35, at: 'self', delayMs: 350,
    dx: 92, dy: -5, scale: 4 / 9, attach: true },
  // S1: one Downward Slash reused for each hit + one impact per hit (both on impact, so a dead target never shows a
  // second cut)
  'rv-s1-slash': { file: 'fx-raven-s1-slash.png', frames: 10, w: 140, h: 200, frameMs: 26, at: 'target', on: 'impact', perHit: 1,
    pivot: [0.5, 150 / 200], dx: -15, dy: 0, scale: 4 / 9 },
  'rv-s1-hit': { file: 'fx-raven-s1-hit.png', frames: 12, w: 120, h: 120, frameMs: 35, at: 'target', on: 'impact', perHit: 1,
    dx: -12, dy: -20, scale: 4 / 9, particles: [{ name: 'sparks', colors: [0xeb232d, 0xffbebe, 0x7d0a16], count: 10 }] },
  'rv-s2-slash': { file: 'fx-raven-s2-slash.png', frames: 12, w: 300, h: 160, frameMs: 25, at: 'self', event: 'STRIKE_START',
    pivot: [90 / 300, 145 / 160], dy: 27.5, scale: 4 / 9, attach: true },
  'rv-s2-hit': { file: 'fx-raven-s2-hit.png', frames: 10, w: 120, h: 80, frameMs: 35, at: 'target', on: 'impact', perHit: 3,
    dy: -25, scale: 4 / 9 },
  // Ult A: crimson-black energy at the low axe head during the crouch (ends before JUMP_START)
  'rv-ult-charge': { file: 'fx-raven-ult-charge.png', frames: 20, w: 200, h: 180, frameMs: 38, at: 'self', event: 'CHARGE_START',
    pivot: [80 / 200, 165 / 180], dy: 27.5, scale: 4 / 9, attach: true,
    particles: [{ name: 'ember-rise', colors: [0x7d0a16, 0xeb232d, 0x16080c] }] },
  // Ult B: the downward slam crescent from above the apex to the ground in front (DESCENT_START)
  'rv-ult-slam': { file: 'fx-raven-ult-slam.png', frames: 14, w: 240, h: 300, frameMs: 22, at: 'self', event: 'STRIKE_START',
    pivot: [80 / 240, 285 / 300], dy: 27.5, scale: 4 / 9, attach: true },
  // Ult C: heavy ground impact on the target at FINAL_IMPACT (radial shockwave, cracks, stone fragments)
  // Reference-inspired set (user 2026-12-22 "ใส่ทั้ง 5 สกิล", tools/sprites/hd): HDR-lit frames whose light carries its own
  // alpha, normal blending; tools/sprites/hd/apply.py writes frames, w, h, pivot and scale.
  // A unit stands between a `-back` (under) and a `-front` strip. The effects they replace stay defined above / below.
  'rv-s2-gather-back': { file: 'fx-raven-s2-gather-back.png', frames: 10, w: 263, h: 68, frameMs: 1000 / 30,
    pivot: [0.60456, 1.44118], scale: 4 / 9, at: 'self', dy: 27.5, attach: true, event: 'CAST_START', delayMs: 80, layer: 'under' },
  'rv-s2-gather-front': { file: 'fx-raven-s2-gather-front.png', frames: 10, w: 302, h: 70, frameMs: 1000 / 30,
    pivot: [0.56291, 0.82857], scale: 4 / 9, at: 'self', dy: 27.5, attach: true, event: 'CAST_START', delayMs: 80, bakedBloom: true },
  'rv-s2-ring-back': { file: 'fx-raven-s2-ring-back.png', frames: 21, w: 408, h: 198, frameMs: 1000 / 30,
    pivot: [0.46078, 0.65152], scale: 4 / 9, at: 'self', dy: 27.5, attach: true, event: 'ANTICIPATION_PEAK', delayMs: 20, layer: 'under' },
  'rv-s2-ring-front': { file: 'fx-raven-s2-ring-front.png', frames: 21, w: 369, h: 145, frameMs: 1000 / 30,
    pivot: [0.49593, 0.46207], scale: 4 / 9, at: 'self', dy: 27.5, attach: true, event: 'ANTICIPATION_PEAK', delayMs: 20, bakedBloom: true },
  'rv-s2-burst': { file: 'fx-raven-s2-burst.png', frames: 24, w: 495, h: 336, frameMs: 1000 / 30,
    pivot: [0.48485, 0.55357], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 3, dy: -17.5, bakedBloom: true },
  // Verdant Snare: the lash on the hit, then the knot belongs to the root status (grow → held loop → petals when it ends)
  'sy3-s2-whip': { file: 'fx-sylvara-s2-whip.png', frames: 14, w: 428, h: 272, frameMs: 1000 / 30,
    pivot: [0.59287, 0.71967], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', dy: 27.25, bakedBloom: true },
  'sy3-s2-vine-in-back': { file: 'fx-sylvara-s2-vine-in-back.png', frames: 25, w: 456, h: 259, frameMs: 400 * Math.PI / 25,
    pivot: [0.48246, 0.73552], scale: 4 / 9, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'sy3-s2-vine-in': { file: 'fx-sylvara-s2-vine-in-front.png', frames: 25, w: 241, h: 246, frameMs: 400 * Math.PI / 25,
    pivot: [0.51452, 0.87195], scale: 4 / 9, at: 'target', dy: 27.25, attach: true, bakedBloom: true, pair: 'sy3-s2-vine-in-back' },
  'sy3-s2-vine-loop-back': { file: 'fx-sylvara-s2-vine-back.png', frames: 25, w: 416, h: 255, frameMs: 400 * Math.PI / 25,
    pivot: [0.49279, 0.74706], scale: 4 / 9, at: 'target', dy: 27.25, attach: true, delayMs: 400 * Math.PI, layer: 'under' },
  'sy3-s2-vine-loop': { file: 'fx-sylvara-s2-vine-front.png', frames: 25, w: 232, h: 246, frameMs: 400 * Math.PI / 25,
    pivot: [0.52586, 0.87195], scale: 4 / 9, at: 'target', dy: 27.25, attach: true, delayMs: 400 * Math.PI, bakedBloom: true, pair: 'sy3-s2-vine-loop-back' },
  'sy3-s2-vine-out-back': { file: 'fx-sylvara-s2-vine-out-back.png', frames: 16, w: 409, h: 253, frameMs: 1000 / 30,
    pivot: [0.489, 0.74901], scale: 4 / 9, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'sy3-s2-vine-out': { file: 'fx-sylvara-s2-vine-out-front.png', frames: 26, w: 397, h: 262, frameMs: 1000 / 30,
    pivot: [0.44081, 0.87977], scale: 4 / 9, at: 'target', dy: 27.25, attach: true, bakedBloom: true, pair: 'sy3-s2-vine-out-back' },
  // Spirit Mend: cranes circle the ally from the cast, gather on the heal beat, a jade pillar and three cranes rise
  'lx-s2-cranes-back': { file: 'fx-linxue-s2-cranes-back.png', frames: 17, w: 367, h: 242, frameMs: 1000 / 30,
    pivot: [0.49728, 0.74793], scale: 4 / 9, at: 'target', orient: 'flip', dy: 27.25, attach: true, event: 'CAST_START', delayMs: 60, fadeOutMs: 110, layer: 'under' },
  'lx-s2-heal-back': { file: 'fx-linxue-s2-heal-back.png', frames: 22, w: 340, h: 363, frameMs: 1000 / 30,
    pivot: [0.50368, 0.83333], scale: 8 / 15, at: 'target', orient: 'flip', dy: 27.25, attach: true, on: 'impact', hitIndex: 1, layer: 'under' },
  'lx-s2-cranes-front': { file: 'fx-linxue-s2-cranes-front.png', frames: 17, w: 363, h: 280, frameMs: 1000 / 30,
    pivot: [0.49449, 0.89286], scale: 4 / 9, at: 'target', orient: 'flip', dy: 27.25, attach: true, event: 'CAST_START', delayMs: 60, fadeOutMs: 110, bakedBloom: true },
  'lx-s2-heal-front': { file: 'fx-linxue-s2-heal-front.png', frames: 32, w: 336, h: 355, frameMs: 1000 / 30,
    pivot: [0.50074, 0.82958], scale: 8 / 15, at: 'target', orient: 'flip', dy: 27.25, attach: true, on: 'impact', hitIndex: 1, bakedBloom: true },
  // Nightfall Execution: three rune rings open along the shot during the hold; the release breaks them
  'sy-ult-rings-back': { file: 'fx-sylas-ult-rings-back.png', frames: 29, w: 336, h: 206, frameMs: 1200 / 29,
    pivot: [0.15179, 0.49757], scale: 4 / 9, at: 'self', anchor: 'tipUlt', aim: true, attach: false, event: 'CHARGE_START', layer: 'under', onLane: false },
  'sy-ult-break-back': { file: 'fx-sylas-ult-break-back.png', frames: 19, w: 355, h: 303, frameMs: 1000 / 30,
    pivot: [0.2, 0.48597], scale: 8 / 15, at: 'self', anchor: 'tipUlt', aim: true, attach: false, event: 'PROJECTILE_SPAWN', layer: 'under', onLane: false },
  'sy-ult-rings-front': { file: 'fx-sylas-ult-rings-front.png', frames: 29, w: 325, h: 271, frameMs: 1200 / 29,
    pivot: [0.24308, 0.5], scale: 4 / 9, at: 'self', anchor: 'tipUlt', aim: true, attach: false, event: 'CHARGE_START', bakedBloom: true },
  'sy-ult-break-front': { file: 'fx-sylas-ult-break-front.png', frames: 19, w: 400, h: 301, frameMs: 1000 / 30,
    pivot: [0.2225, 0.48256], scale: 8 / 15, at: 'self', anchor: 'tipUlt', aim: true, attach: false, event: 'PROJECTILE_SPAWN', bakedBloom: true },
  'sy-ult-lance': { file: 'fx-sylas-ult-lance.png', frames: 9, w: 806, h: 146, frameMs: 50, at: 'target', angle0: 0,
    scale: 0.3846, muzzle: [43.4, -23.5], bakedBloom: true },
  'sy-ult-wake': { file: 'fx-sylas-ult-wake.png', frames: 12, w: 480, h: 174, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', on: 'impact', span: true, anchor: 'tipUlt', dy: -8, fitCells: 4, attach: false, bakedBloom: true },
  // Six more skills in the same style (user 2026-12-22 "ทำทั้ง 6 สกิล", tools/sprites/hd). The effects they
  // replace stay defined. Tang Xun S1: wind winds into a fang at the hand → it drills the line → every pierced unit is bitten
  'tx3-s1-coil': { file: 'fx-tangxun-s1-coil.png', frames: 13, w: 192, h: 142, frameMs: 1000 / 30,
    pivot: [0.48958, 0.5], scale: 1 / 3, at: 'self', anchor: 'handS1', attach: true, event: 'ANTICIPATION_PEAK', bakedBloom: true },
  'tx3-s1-blast': { file: 'fx-tangxun-s1-blast.png', frames: 12, w: 292, h: 199, frameMs: 1000 / 30,
    pivot: [0.33562, 0.49749], scale: 1 / 3, at: 'self', anchor: 'handS1', aim: true, attach: false, event: 'PROJECTILE_SPAWN', bakedBloom: true },
  'tx3-s1-drill': { file: 'fx-tangxun-s1-drill.png', frames: 9, w: 598, h: 114, frameMs: 50,
    scale: 0.3846, at: 'target', angle0: 0, overshoot: 2.2, muzzle: [36.25, -44.75], bakedBloom: true },
  'tx3-s1-wake': { file: 'fx-tangxun-s1-wake.png', frames: 15, w: 480, h: 128, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', on: 'impact', perHit: 1, span: true, dy: -8, fitCells: 4, attach: false, bakedBloom: true, hitIndex: 0, anchor: 'handS1' },
  'tx3-s1-bite': { file: 'fx-tangxun-s1-bite.png', frames: 18, w: 367, h: 313, frameMs: 1000 / 30,
    pivot: [0.36785, 0.5], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 0, dy: -12, bakedBloom: true },
  'tx3-s1-bite2': { file: 'fx-tangxun-s1-bite.png', frames: 18, w: 367, h: 313, frameMs: 1000 / 30,
    pivot: [0.36785, 0.5], scale: 0.36, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 1, dy: -12, bakedBloom: true },
  'tx3-s1-bite3': { file: 'fx-tangxun-s1-bite.png', frames: 18, w: 367, h: 313, frameMs: 1000 / 30,
    pivot: [0.36785, 0.5], scale: 0.32, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 2, dy: -12, bakedBloom: true },
  // Tang Xun S2: blades 1 and 2 nail a chain to the target and tie it (each held until throw 3 lands), blade 3 cuts everything
  'tx3-s2-nail': { file: 'fx-tangxun-s2-nail.png', frames: 9, w: 548, h: 64, frameMs: 50,
    scale: 0.3846, at: 'target', angle0: 0, muzzle: [63, -45], bakedBloom: true },
  'tx3-s2-cutter': { file: 'fx-tangxun-s2-cutter.png', frames: 9, w: 434, h: 154, frameMs: 50,
    scale: 0.3846, at: 'target', angle0: 0, muzzle: [63, -45], bakedBloom: true },
  'tx3-s2-chain-a': { file: 'fx-tangxun-s2-chain-a.png', frames: 15, w: 640, h: 132, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', on: 'impact', perHit: 1, span: true, dy: -8, fitCells: 4, attach: false, bakedBloom: true, hitIndex: 0, anchor: 'handS2' },
  'tx3-s2-chain-b': { file: 'fx-tangxun-s2-chain-b.png', frames: 8, w: 640, h: 122, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', on: 'impact', perHit: 1, span: true, dy: -8, fitCells: 4, attach: false, bakedBloom: true, hitIndex: 1, anchor: 'handS2' },
  'tx3-s2-snap-a': { file: 'fx-tangxun-s2-snap-a.png', frames: 15, w: 480, h: 202, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', on: 'impact', perHit: 1, span: true, dy: -8, fitCells: 4, attach: false, bakedBloom: true, hitIndex: 2, anchor: 'handS2' },
  'tx3-s2-snap-b': { file: 'fx-tangxun-s2-snap-b.png', frames: 15, w: 480, h: 242, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', on: 'impact', perHit: 1, span: true, dy: -8, fitCells: 4, attach: false, bakedBloom: true, hitIndex: 2, anchor: 'handS2' },
  'tx3-s2-bind-a-back': { file: 'fx-tangxun-s2-bind-a-back.png', frames: 15, w: 314, h: 115, frameMs: 1000 / 30,
    pivot: [0.49363, 0.51304], scale: 1 / 3, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 0, dy: -8, attach: true, layer: 'under' },
  'tx3-s2-bind-a-front': { file: 'fx-tangxun-s2-bind-a-front.png', frames: 15, w: 341, h: 248, frameMs: 1000 / 30,
    pivot: [0.54839, 0.33468], scale: 1 / 3, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 0, dy: -8, attach: true, bakedBloom: true },
  'tx3-s2-bind-b-back': { file: 'fx-tangxun-s2-bind-b-back.png', frames: 8, w: 310, h: 116, frameMs: 1000 / 30,
    pivot: [0.50645, 0.80172], scale: 1 / 3, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 1, dy: -8, attach: true, layer: 'under' },
  'tx3-s2-bind-b-front': { file: 'fx-tangxun-s2-bind-b-front.png', frames: 8, w: 339, h: 198, frameMs: 1000 / 30,
    pivot: [0.45133, 0.58081], scale: 1 / 3, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 1, dy: -8, attach: true, bakedBloom: true },
  'tx3-s2-sever': { file: 'fx-tangxun-s2-sever.png', frames: 22, w: 483, h: 358, frameMs: 1000 / 30,
    pivot: [0.49896, 0.45531], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 2, dy: -8, bakedBloom: true },
  // Raven Ult: the shadow axe gathers at the apex and lands on the damage, the floor splits, blood blades and stone fly up
  'rv3-ult-axe': { file: 'fx-raven-ult-axe.png', frames: 14, w: 502, h: 383, frameMs: 460 / 14,
    pivot: [0.54432, 1.02807], scale: 8 / 15, at: 'self', dy: 27.5, attach: true, event: 'FINAL_ANTICIPATION', fadeOutMs: 90, bakedBloom: true },
  'rv3-ult-crater': { file: 'fx-raven-ult-crater.png', frames: 21, w: 609, h: 257, frameMs: 1000 / 15,
    pivot: [0.50082, 0.5], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, layer: 'under' },
  'rv3-ult-quake': { file: 'fx-raven-ult-quake.png', frames: 24, w: 598, h: 307, frameMs: 1000 / 30,
    pivot: [0.49122, 0.77117], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, bakedBloom: true },
  // Yue Zheng S2: the flame tiger rides the shield through the dash and bites on the contact
  'yz3-s2-tiger': { file: 'fx-yuezheng-s2-tiger.png', frames: 21, w: 455, h: 327, frameMs: 1000 / 45,
    pivot: [0.43297, 0.47706], scale: 4 / 9, at: 'self', on: 'vfx', dx: 65, dy: -35.25, attach: true, bakedBloom: true },
  'yz3-s2-burst': { file: 'fx-yuezheng-s2-burst.png', frames: 22, w: 456, h: 260, frameMs: 1000 / 30,
    pivot: [0.41009, 0.71731], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.25, bakedBloom: true },
  // Kael S1: an armour plate splits along the cut · S2: cut 1 burns on until cut 2 closes the cross, which then bursts
  'kl3-s1-sunder': { file: 'fx-kael-s1-sunder.png', frames: 24, w: 465, h: 440, frameMs: 1000 / 30,
    pivot: [0.48602, 0.48864], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -14, bakedBloom: true },
  'kl3-s2-cut': { file: 'fx-kael-s2-cut.png', frames: 13, w: 326, h: 267, frameMs: 1000 / 30,
    pivot: [0.49847, 0.47566], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 0, dy: -14, attach: true, bakedBloom: true },
  'kl3-s2-cross': { file: 'fx-kael-s2-cross.png', frames: 24, w: 416, h: 329, frameMs: 1000 / 30,
    pivot: [0.5018, 0.49392], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 1, dy: -14, attach: true, bakedBloom: true },
  // eight more skills (user 2026-12-22 "ทำ Blender ทั้ง 8 สกิล"): solids ray-traced by tools/sprites/hd/blend.py, light by the matching module
  'sy4-s2-muzzle1': { file: 'fx-sylas-s2-muzzle3.png', frames: 8, w: 165, h: 118, frameMs: 1000 / 30,
    pivot: [0.33576, 0.5], scale: 4 / 9, at: 'self', anchor: 'tipS2', aim: true, attach: false, event: 'PROJECTILE_SPAWN', eventIndex: 0, bakedBloom: true },
  'sy4-s2-muzzle2': { file: 'fx-sylas-s2-muzzle3.png', frames: 8, w: 165, h: 118, frameMs: 1000 / 30,
    pivot: [0.33576, 0.5], scale: 4 / 9, at: 'self', anchor: 'tipS2', aim: true, attach: false, event: 'PROJECTILE_SPAWN', eventIndex: 1, bakedBloom: true },
  'sy4-s2-muzzle3': { file: 'fx-sylas-s2-muzzle3.png', frames: 8, w: 165, h: 118, frameMs: 1000 / 30,
    pivot: [0.33576, 0.5], scale: 4 / 9, at: 'self', anchor: 'tipS2', aim: true, attach: false, event: 'PROJECTILE_SPAWN', eventIndex: 2, bakedBloom: true },
  'sy4-s2-bolt': { file: 'fx-sylas-s2-bolt3.png', frames: 8, w: 222, h: 54, frameMs: 1000 / 20,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [53.1, -35.6], bakedBloom: true },
  'sy4-s2-final': { file: 'fx-sylas-s2-final3.png', frames: 8, w: 545, h: 88, frameMs: 1000 / 20,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [53.1, -35.6], overshoot: 2, bakedBloom: true },
  'sy4-s2-pin-a': { file: 'fx-sylas-s2-pin-a.png', frames: 17, w: 230, h: 184, frameMs: 1000 / 30,
    pivot: [0.53043, 0.48098], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 0, dy: -14, attach: true, bakedBloom: true },
  'sy4-s2-pin-b': { file: 'fx-sylas-s2-pin-b.png', frames: 11, w: 229, h: 162, frameMs: 1000 / 30,
    pivot: [0.52838, 0.35494], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 1, dy: -14, attach: true, bakedBloom: true },
  'sy4-s2-burst': { file: 'fx-sylas-s2-detonate.png', frames: 19, w: 575, h: 351, frameMs: 1000 / 30,
    pivot: [0.39304, 0.47009], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 2, dy: -14, bakedBloom: true },
  'gr4-s2-hammer': { file: 'fx-garrick-s2-hammer.png', frames: 11, w: 550, h: 380, frameMs: 347 / 11,
    pivot: [0.64091, 1.14474], scale: 4 / 9, at: 'self', event: 'ANTICIPATION_PEAK', dy: 27.25, attach: true, bakedBloom: true },
  'gr4-s2-quake': { file: 'fx-garrick-s2-quake.png', frames: 25, w: 617, h: 496, frameMs: 1000 / 30,
    pivot: [0.47407, 0.56855], scale: 4 / 9, at: 'self', orient: 'flip', on: 'impact', hitIndex: 0, dx: 97.5, dy: 27.25, onLane: true, bakedBloom: true },
  'mf4-s1-gather': { file: 'fx-mirelle-s1-gather.png', frames: 15, w: 162, h: 131, frameMs: 1000 / 30,
    pivot: [0.44444, 0.50382], scale: 4 / 9, at: 'self', event: 'CAST_START', dx: 30, dy: -59, attach: true, bakedBloom: true },
  'mf4-s1-spear': { file: 'fx-mirelle-s1-spear.png', frames: 8, w: 363, h: 83, frameMs: 1000 / 20,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [30, -51], bakedBloom: true },
  'mf4-s1-bloom': { file: 'fx-mirelle-s1-bloom.png', frames: 25, w: 484, h: 412, frameMs: 1000 / 30,
    pivot: [0.4876, 0.50607], scale: 0.3556, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -14, bakedBloom: true },
  'ny4-s1-focus': { file: 'fx-nyra-s1-focus.png', frames: 16, w: 212, h: 184, frameMs: 1000 / 30,
    pivot: [0.5, 0.49457], scale: 4 / 9, at: 'self', event: 'CHARGE_START', dx: 50, dy: -42.5, attach: true, followFacing: true, layer: 'under', bakedBloom: true },
  'ny4-s1-comet': { file: 'fx-nyra-s1-comet.png', frames: 8, w: 440, h: 93, frameMs: 1000 / 20,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [50, -34.5], bakedBloom: true },
  'ny4-s1-geode': { file: 'fx-nyra-s1-geode.png', frames: 25, w: 540, h: 450, frameMs: 1000 / 30,
    pivot: [0.47407, 0.50889], scale: 0.3556, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -14, bakedBloom: true },
  'rv4-s1-one': { file: 'fx-raven-s1-one.png', frames: 16, w: 392, h: 353, frameMs: 1000 / 30,
    pivot: [0.45663, 0.44759], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 0, dy: -14, bakedBloom: true },
  'rv4-s1-two': { file: 'fx-raven-s1-two.png', frames: 23, w: 558, h: 510, frameMs: 1000 / 30,
    pivot: [0.48925, 0.55882], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, hitIndex: 1, dy: -14, bakedBloom: true },
  'hn4-s1-staff': { file: 'fx-han-s1-staff.png', frames: 11, w: 564, h: 446, frameMs: 325 / 11,
    pivot: [0.45213, 0.93161], scale: 4 / 9, at: 'self', event: 'ANTICIPATION_PEAK', dy: 27.5, attach: true, bakedBloom: true },
  'hn4-s1-mountain': { file: 'fx-han-s1-mountain.png', frames: 26, w: 660, h: 413, frameMs: 1000 / 30,
    pivot: [0.48864, 0.75666], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, bakedBloom: true },
  'fe4-s2-draw': { file: 'fx-fei-s2-draw.png', frames: 22, w: 227, h: 225, frameMs: 1000 / 30,
    pivot: [0.47137, 0.5], scale: 1 / 3, at: 'self', event: 'CHARGE_START', dx: 14, dy: -46.25, attach: true, bakedBloom: true },
  'fe4-s2-shot': { file: 'fx-fei-s2-shot.png', frames: 8, w: 400, h: 104, frameMs: 1000 / 20,
    scale: 0.3846, at: 'target', angle0: 0, muzzle: [37.5, -38.25], overshoot: 2.2, bakedBloom: true },
  'fe4-s2-wake': { file: 'fx-fei-s2-wake.png', frames: 15, w: 480, h: 160, frameMs: 1000 / 30,
    pivot: [0, 0.5], fitCells: 4, at: 'target', on: 'impact', perHit: 1, span: true, dy: -8, attach: false, anchor: 'bowTip', bakedBloom: true },
  'fe4-s2-pierce': { file: 'fx-fei-s2-pierce.png', frames: 20, w: 401, h: 263, frameMs: 1000 / 30,
    pivot: [0.3404, 0.50048], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -14, bakedBloom: true },
  'ly4-ult-prayer': { file: 'fx-lysa-ult-prayer.png', frames: 34, w: 285, h: 290, frameMs: 1000 / 30,
    pivot: [0.5, 0.83448], scale: 4 / 9, at: 'self', event: 'CHARGE_START', dy: 27.5, layer: 'under', attach: true, bakedBloom: true },
  'ly4-ult-revive-back': { file: 'fx-lysa-ult-revive-back.png', frames: 41, w: 498, h: 465, frameMs: 1000 / 30,
    pivot: [0.50201, 0.83871], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, exceptPrimary: true, dy: 27.5, attach: true, layer: 'under', bakedBloom: true },
  'ly4-ult-revive-front': { file: 'fx-lysa-ult-revive-front.png', frames: 41, w: 511, h: 380, frameMs: 1000 / 30,
    pivot: [0.49902, 0.80789], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, exceptPrimary: true, dy: 27.5, attach: true, bakedBloom: true },
  // Fourth set (user 2026-12-22: "ทำ Blender ครบทั้ง 8 สกิล"): light layers in tools/sprites/hd/{fei1,sylvara1,sylas1,mordrienne1,lysa2,han2,
  // aren2,bailong1}.py, solids ray-traced by b_beasts / b_relics / b_thorn.py, sizes / pivots written by apply.py. The effects they
  // replace stay defined but unbound.
  'fe5-s1-loose': { file: 'fx-fei-s1-loose.png', frames: 11, w: 200, h: 140, frameMs: 1000 / 40,
    pivot: [0.38, 0.5], scale: 4 / 9, at: 'self', event: 'PROJECTILE_SPAWN', anchor: 'bowTip', attach: false, bakedBloom: true },
  'fe5-s1-swallow': { file: 'fx-fei-s1-swallow.png', frames: 8, w: 300, h: 159, frameMs: 1000 / 20,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [37.5, -38.25], bakedBloom: true },
  'fe5-s1-plume': { file: 'fx-fei-s1-plume.png', frames: 23, w: 328, h: 246, frameMs: 1000 / 40,
    pivot: [0.42988, 0.48374], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, dy: -14, attach: false, bakedBloom: true },
  'sw5-s1-nock': { file: 'fx-sylvara-s1-nock.png', frames: 21, w: 189, h: 153, frameMs: 1000 / 40,
    pivot: [0.5037, 0.5098], scale: 4 / 9, at: 'self', event: 'CHARGE_START', anchor: 'arrowTip', attach: true, bakedBloom: true },
  'sw5-s1-thorn': { file: 'fx-sylvara-s1-thorn.png', frames: 8, w: 390, h: 83, frameMs: 1000 / 20,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [35, -39.75], bakedBloom: true },
  'sw5-s1-tree-back': { file: 'fx-sylvara-s1-tree-back.png', frames: 35, w: 376, h: 367, frameMs: 1000 / 30,
    pivot: [0.45479, 0.88283], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, attach: false, layer: 'under', bakedBloom: true },
  'sw5-s1-tree-front': { file: 'fx-sylvara-s1-tree-front.png', frames: 35, w: 415, h: 317, frameMs: 1000 / 30,
    pivot: [0.45301, 0.82019], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, attach: false, onLane: true, bakedBloom: true },
  'sy5-s1-eclipse': { file: 'fx-sylas-s1-eclipse.png', frames: 20, w: 174, h: 137, frameMs: 1000 / 40,
    pivot: [0.44828, 0.49635], scale: 4 / 9, at: 'self', event: 'CHARGE_START', anchor: 'tipS1', attach: true, bakedBloom: true },
  'sy5-s1-moonbolt': { file: 'fx-sylas-s1-moonbolt.png', frames: 8, w: 432, h: 90, frameMs: 480 / 8,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [54, -42.9], bakedBloom: true },
  'sy5-s1-brand': { file: 'fx-sylas-s1-brand.png', frames: 23, w: 435, h: 405, frameMs: 1000 / 30,
    pivot: [0.5, 0.53704], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -14, attach: true, bakedBloom: true },
  'sy5-s1-mark-in': { file: 'fx-sylas-s1-mark-in-hd.png', frames: 14, w: 161, h: 161, frameMs: 1000 / 40,
    pivot: [0.5, 0.5], scale: 4 / 9, at: 'target', dy: -14, attach: true, bakedBloom: true },
  'sy5-s1-mark': { file: 'fx-sylas-s1-mark-hd.png', frames: 22, w: 122, h: 123, frameMs: 1000 / 10,
    pivot: [0.5, 0.50407], scale: 1 / 3, at: 'target', delayMs: 350, dy: -14, attach: true, bakedBloom: true },
  'mo5-s1-gather': { file: 'fx-mordrienne-s1-gather.png', frames: 14, w: 163, h: 147, frameMs: 1000 / 30,
    pivot: [0.47975, 0.49932], scale: 4 / 9, at: 'self', on: 'cast', delayMs: 50, dx: 91.25, dy: -46.5, attach: true, bakedBloom: true },
  'mo5-s1-skull': { file: 'fx-mordrienne-s1-skull.png', frames: 8, w: 393, h: 112, frameMs: 480 / 8,
    scale: 0.5128, at: 'target', angle0: 0, muzzle: [91.25, -38.5], bakedBloom: true },
  'mo5-s1-brand': { file: 'fx-mordrienne-s1-brand.png', frames: 25, w: 419, h: 378, frameMs: 1000 / 30,
    pivot: [0.48329, 0.62831], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -14, attach: true, bakedBloom: true },
  'mo5-s1-mark-in': { file: 'fx-mordrienne-s1-mark-in-hd.png', frames: 12, w: 177, h: 176, frameMs: 1000 / 30,
    pivot: [0.5, 0.50284], scale: 4 / 9, at: 'target', dy: -10.25, attach: true, bakedBloom: true },
  'mo5-s1-mark': { file: 'fx-mordrienne-s1-mark-hd.png', frames: 30, w: 122, h: 127, frameMs: 1000 / 15,
    pivot: [0.5, 0.53543], scale: 1 / 3, at: 'target', delayMs: 400, dy: -10.25, attach: true, bakedBloom: true },
  'ly5-s2-spark': { file: 'fx-lysa-s2-spark.png', frames: 16, w: 188, h: 131, frameMs: 1000 / 30,
    pivot: [0.50266, 0.5], scale: 4 / 9, at: 'self', on: 'vfx', dx: 27.5, dy: -41, attach: true, bakedBloom: true },
  'ly5-s2-rose-back': { file: 'fx-lysa-s2-rose-back.png', frames: 36, w: 352, h: 369, frameMs: 1000 / 30,
    pivot: [0.50142, 0.70461], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, attach: true, layer: 'under', bakedBloom: true },
  'ly5-s2-rose-front': { file: 'fx-lysa-s2-rose-front.png', frames: 36, w: 349, h: 303, frameMs: 1000 / 30,
    pivot: [0.5, 0.70627], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: 27.5, attach: true, bakedBloom: true },
  'ly5-s2-halo': { file: 'fx-lysa-s2-halo.png', frames: 40, w: 202, h: 204, frameMs: 1000 / 10,
    pivot: [0.5, 0.82353], scale: 1 / 3, at: 'self', delayMs: 1100, dy: 27.5, attach: true, layer: 'under', bakedBloom: true },
  'hn5-s2-bell-back': { file: 'fx-han-s2-bell-back.png', frames: 33, w: 438, h: 480, frameMs: 1000 / 30,
    pivot: [0.50228, 0.81875], scale: 4 / 9, at: 'self', event: 'CHARGE_START', dy: 27.5, attach: true, layer: 'under', bakedBloom: true },
  'hn5-s2-bell-front': { file: 'fx-han-s2-bell-front.png', frames: 33, w: 459, h: 483, frameMs: 1000 / 30,
    pivot: [0.5098, 0.81366], scale: 4 / 9, at: 'self', event: 'CHARGE_START', dy: 27.5, attach: true, bakedBloom: true },
  'ar5-s2-swords': { file: 'fx-aren-s2-swords.png', frames: 33, w: 425, h: 441, frameMs: 1000 / 30,
    pivot: [0.48941, 0.67234], scale: 4 / 9, at: 'self', event: 'SKILL_ACTIVATE', dx: -18.75, dy: -22.5, attach: true, layer: 'under', bakedBloom: true },
  'ar5-s2-flash': { file: 'fx-aren-s2-flash.png', frames: 27, w: 329, h: 324, frameMs: 1000 / 30,
    pivot: [0.5, 0.75154], scale: 4 / 9, at: 'self', event: 'SKILL_ACTIVATE', dx: -18.75, dy: -22.5, attach: true, bakedBloom: true },
  // the aura that stays with Battle Spirit: fire behind him, thin licks and embers in front (user 2026-12-22: no floating swords)
  'ar5-s2-aura-back': { file: 'fx-aren-s2-aura-back.png', frames: 64, w: 158, h: 230, frameMs: 1000 / 20,
    pivot: [0.5, 0.50435], scale: 1 / 3, at: 'self', delayMs: 700, dx: -18.75, dy: -22.5, attach: true, layer: 'under', bakedBloom: true },
  'ar5-s2-aura': { file: 'fx-aren-s2-aura-front.png', frames: 64, w: 127, h: 192, frameMs: 1000 / 20,
    pivot: [0.45669, 0.51562], scale: 1 / 3, at: 'self', delayMs: 700, dx: -18.75, dy: -22.5, attach: true, bakedBloom: true, pair: 'ar5-s2-aura-back' },
  // Eight more skills with ray-traced Blender models (user 2026-12-22, tools/sprites/hd). Sizes and pivots come from apply.py
  'bl6-s2-moon': { file: 'fx-bailong-s2-moon.png', frames: 25, w: 306, h: 426, frameMs: 1000 / 40,
    pivot: [0.17647, 0.46009], scale: 4 / 9, at: 'self', orient: 'flip', on: 'vfx', anchor: 'skillOrigin', attach: false, bakedBloom: true },
  'bl6-s2-cut': { file: 'fx-bailong-s2-cut.png', frames: 14, w: 233, h: 216, frameMs: 1000 / 40,
    pivot: [0.4721, 0.46296], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 3, dy: -14, attach: false, bakedBloom: true },
  'my5-s1-orchid': { file: 'fx-moye-s1-orchid.png', frames: 32, w: 309, h: 277, frameMs: 1000 / 40,
    pivot: [0.46764, 0.51625], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, dy: -22, attach: false, bakedBloom: true },
  'vn5-s1-mirror': { file: 'fx-vaelric-s1-mirror.png', frames: 28, w: 405, h: 316, frameMs: 1000 / 40,
    pivot: [0.43704, 0.51582], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, perHit: 'all', hitsOnly: true, dy: -25, attach: false, bakedBloom: true },
  'ly6-s1-staff': { file: 'fx-lysa-s1-staff.png', frames: 13, w: 147, h: 126, frameMs: 1000 / 30,
    pivot: [0.5034, 0.5], scale: 4 / 9, at: 'self', on: 'cast', delayMs: 60, dx: 15, dy: -90, attach: true, bakedBloom: true },
  'ly6-s1-laurel-back': { file: 'fx-lysa-s1-laurel-back.png', frames: 31, w: 181, h: 261, frameMs: 1000 / 30,
    pivot: [0.48343, 0.89655], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, dy: 27.5, attach: true, layer: 'under', bakedBloom: true },
  'ly6-s1-laurel-front': { file: 'fx-lysa-s1-laurel-front.png', frames: 31, w: 211, h: 261, frameMs: 1000 / 30,
    pivot: [0.5, 0.91954], scale: 4 / 9, at: 'target', on: 'impact', perHit: 1, dy: 27.5, attach: true, bakedBloom: true },
  'mf5-s2-seal': { file: 'fx-mirelle-s2-seal.png', frames: 36, w: 277, h: 169, frameMs: 1000 / 30,
    pivot: [0.5, 0.59172], scale: 4 / 9, at: 'target', groundArea: 'SQUARE_2', event: 'CAST_START', orient: 'flip', dy: 27.25, layer: 'under', attach: false, bakedBloom: true },
  'mf5-s2-cage-back': { file: 'fx-mirelle-s2-cage-back.png', frames: 28, w: 334, h: 298, frameMs: 1000 / 30,
    pivot: [0.51497, 0.73826], scale: 8 / 15, at: 'target', groundArea: 'SQUARE_2', on: 'vfx', orient: 'flip', dy: 27.25, layer: 'under', attach: false, bakedBloom: true },
  'mf5-s2-cage-front': { file: 'fx-mirelle-s2-cage-front.png', frames: 28, w: 340, h: 295, frameMs: 1000 / 30,
    pivot: [0.49412, 0.74576], scale: 8 / 15, at: 'target', groundArea: 'SQUARE_2', on: 'vfx', orient: 'flip', dy: 27.25, attach: false, bakedBloom: true },
  'mf5-s2-cuff': { file: 'fx-mirelle-s2-cuff.png', frames: 30, w: 152, h: 94, frameMs: 1000 / 30,
    pivot: [0.5, 0.58511], scale: 4 / 9, at: 'target', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'ar6-s1-sun': { file: 'fx-aren-s1-sun.png', frames: 30, w: 368, h: 293, frameMs: 1000 / 40,
    pivot: [0.5, 0.85324], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, dy: 27.25, layer: 'under', attach: false, bakedBloom: true },
  'ar6-s1-cut': { file: 'fx-aren-s1-cut.png', frames: 17, w: 300, h: 284, frameMs: 1000 / 40,
    pivot: [0.45667, 0.63028], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, dy: -20, attach: false, bakedBloom: true },
  'ny6-ult-gate': { file: 'fx-nyra-ult-gate.png', frames: 30, w: 301, h: 141, frameMs: 1000 / 30,
    pivot: [0.5, 2.79078], scale: 8 / 15, onLane: true, at: 'target', orient: 'flip', event: 'CHARGE_PEAK', dy: 27.5, attach: false, bakedBloom: true },
  'ny6-ult-fall': { file: 'fx-nyra-ult-fall.png', frames: 13, w: 284, h: 380, frameMs: 455 / 13,
    pivot: [0.49912, 0.90658], scale: 8 / 15, onLane: true, at: 'target', orient: 'flip', event: 'STRIKE_START', dy: 27.5, attach: false, bakedBloom: true },
  'ny6-ult-crash-back': { file: 'fx-nyra-ult-crash-back.png', frames: 27, w: 420, h: 332, frameMs: 1000 / 30,
    pivot: [0.49881, 0.75904], scale: 8 / 15, onLane: true, at: 'target', orient: 'flip', on: 'impact', dy: 27.5, layer: 'under', attach: false, bakedBloom: true },
  'ny6-ult-crash-front': { file: 'fx-nyra-ult-crash-front.png', frames: 27, w: 463, h: 418, frameMs: 1000 / 30,
    pivot: [0.48704, 0.80383], scale: 8 / 15, onLane: true, at: 'target', orient: 'flip', on: 'impact', dy: 27.5, attach: false, bakedBloom: true },
  'sw6-ult-loose': { file: 'fx-sylvara-ult-loose.png', frames: 15, w: 335, h: 475, frameMs: 1000 / 30,
    pivot: [0.21045, 0.86842], scale: 8 / 15, at: 'self', event: 'PROJECTILE_SPAWN', anchor: 'ultNock', orient: 'flip', attach: false, bakedBloom: true },
  // the field: ring + crown open (0.3 s), the shower loops, both close together
  'sw6-ult-meadow-in': { file: 'fx-sylvara-ult-meadow-in.png', frames: 9, w: 428, h: 231, frameMs: 1000 / 30,
    pivot: [0.51986, 0.5974], scale: 4 / 9, at: 'target', dy: 27.25, layer: 'under', attach: false, fadeOutMs: 50, pair: 'sw6-ult-open', bakedBloom: true },
  'sw6-ult-meadow': { file: 'fx-sylvara-ult-meadow.png', frames: 12, w: 432, h: 232, frameMs: 1000 / 15,
    pivot: [0.51505, 0.59483], scale: 4 / 9, at: 'target', dy: 27.25, delayMs: 300, layer: 'under', attach: false, bakedBloom: true },
  'sw6-ult-meadow-out': { file: 'fx-sylvara-ult-meadow.png', frames: 1, w: 432, h: 232, frameMs: 1000 / 15,
    pivot: [0.51505, 0.59483], scale: 4 / 9, at: 'target', dy: 27.25, from: 4, stripFrames: 12, fadeOutMs: 400, layer: 'under', attach: false, pair: 'sw6-ult-close', bakedBloom: true },
  'sw6-ult-open': { file: 'fx-sylvara-ult-open.png', frames: 9, w: 358, h: 428, frameMs: 1000 / 30,
    pivot: [0.49511, 0.87734], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true },
  'sw6-ult-skyfall': { file: 'fx-sylvara-ult-skyfall.png', frames: 24, w: 357, h: 468, frameMs: 1000 / 30,
    pivot: [0.4993, 0.83226], scale: 8 / 15, at: 'target', dy: 27.25, delayMs: 300, attach: false, bakedBloom: true },
  'sw6-ult-close': { file: 'fx-sylvara-ult-close.png', frames: 15, w: 349, h: 445, frameMs: 1000 / 30,
    pivot: [0.51361, 0.8191], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true },
  'sw6-ult-strike': { file: 'fx-sylvara-ult-strike.png', frames: 13, w: 181, h: 139, frameMs: 1000 / 30,
    pivot: [0.48343, 0.66906], scale: 4 / 9, at: 'target', dy: 27.25, attach: false, bakedBloom: true },
  'bl5-s1-dragon': { file: 'fx-bailong-s1-dragon.png', frames: 24, w: 465, h: 168, frameMs: 1000 / 40,
    pivot: [0.15277, 0.47929], scale: 4 / 9, at: 'self', orient: 'flip', on: 'vfx', anchor: 'spearTip', attach: false, bakedBloom: true },
  'bl5-s1-splash': { file: 'fx-bailong-s1-splash.png', frames: 14, w: 272, h: 202, frameMs: 1000 / 40,
    pivot: [0.47059, 0.4703], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 4, dy: -14, attach: false, bakedBloom: true },
  // Nyra (user 2026-12-09, tools/sprites/nyra_vfx.py): the crystal companion + amethyst VFX, drawn at 1.5 × atlas px
  // (scale 4/9, projectiles 0.5128), normal blending with obsidian rims. Crystal layers sit on the crystal (anchor
  // [50, −42.5] — mirrored with her facing).
  'ny-crystal': { file: 'fx-nyra-crystal.png', frames: 48, w: 84, h: 104, frameMs: 45, at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true, followLag: 90 },
  'ny-warp-out': { file: 'fx-nyra-warp-out.png', frames: 12, w: 84, h: 104, frameMs: 35, at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true },
  'ny-warp-in': { file: 'fx-nyra-warp-in.png', frames: 12, w: 84, h: 104, frameMs: 40, at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true },
  'ny-atk-flare': { file: 'fx-nyra-atk-flare.png', frames: 10, w: 84, h: 104, frameMs: 30, delayMs: 230, at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true },
  'ny-bolt': { file: 'fx-nyra-bolt.png', frames: 7, w: 96, h: 40, frameMs: 50, at: 'target', angle0: 0, scale: 0.5128,
    muzzle: [50, -34.5], hitFx: 'ny-bolt-hit' },
  'ny-bolt-hit': { file: 'fx-nyra-bolt-hit.png', frames: 12, w: 120, h: 120, frameMs: 35, at: 'target', dy: -22, scale: 4 / 9,
    attach: false },
  'ny-s1-charge': { file: 'fx-nyra-s1-charge.png', frames: 16, w: 84, h: 104, frameMs: 35, event: 'CHARGE_START', at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true },
  'ny-rush': { file: 'fx-nyra-rush.png', frames: 7, w: 150, h: 64, frameMs: 45, at: 'target', angle0: 0, scale: 0.5128,
    muzzle: [50, -34.5], hitFx: 'ny-rush-hit' },
  'ny-rush-hit': { file: 'fx-nyra-rush-hit.png', frames: 16, w: 140, h: 140, frameMs: 35, at: 'target', dy: -22, scale: 4 / 9,
    attach: false, particles: [{ name: 'sparks', colors: [0x9451d6, 0xf4deff], count: 14 }] },
  'ny-s2-rune': { file: 'fx-nyra-s2-rune.png', frames: 20, w: 260, h: 120, frameMs: 41, at: 'target', groundArea: 'SQUARE_2',
    event: 'CHARGE_START', orient: 'flip', scale: 4 / 9, layer: 'under', attach: false },
  // ImageGen rune-carved stones, seven staggered sizes; the approved S2 floor rune above is unchanged.
  // tools/sprites/nyra_arcane_vfx.py assembles the stones, monolith and matching shatter from transparent plates.
  'ny-s2-erupt': { file: 'fx-nyra-s2-stones.png', frames: 18, w: 384, h: 320, frameMs: 40, at: 'target', groundArea: 'SQUARE_2',
    event: 'VFX_SPAWN', orient: 'flip', pivot: [0.5, 250 / 320], fitCells: 2.4, attach: false,
    particles: [{ name: 'debris', colors: [0x6030a0, 0x9451d6], count: 12 }] },
  'ny-s2-hit': { file: 'fx-nyra-bolt-hit.png', frames: 12, w: 120, h: 120, frameMs: 35, at: 'target', on: 'impact', perHit: 6,
    dy: -22, scale: 4 / 9, attach: false },
  'ny-ult-charge': { file: 'fx-nyra-ult-charge.png', frames: 25, w: 140, h: 150, frameMs: 40, event: 'CHARGE_START', at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true,
    particles: [{ name: 'ember-rise', colors: [0x9451d6, 0xe0a2ff, 0x351458] }] },
  // Three complete loops from CHARGE_START (.35) to clip end (2.595), then a soft release.
  // The companion charge above still owns the floating crystal; these are feet/body layers only.
  'ny-ult-circle': { file: 'fx-nyra-ult-circle.png', frames: 16, w: 256, h: 128, frameMs: 2245 / 48, repeat: 3, fadeOutMs: 350,
    event: 'CHARGE_START', at: 'self', pivot: [.5, 68 / 128], dy: 27.5, fitCells: 1.7, attach: true, layer: 'under' },
  'ny-ult-aura-back': { file: 'fx-nyra-ult-aura-back.png', frames: 16, w: 200, h: 240, frameMs: 2245 / 48, repeat: 3, fadeOutMs: 350,
    event: 'CHARGE_START', at: 'self', pivot: [.5, 210 / 240], dy: 27.5, fitCells: 1.5, attach: true, layer: 'under' },
  'ny-ult-aura-front': { file: 'fx-nyra-ult-aura-front.png', frames: 16, w: 200, h: 240, frameMs: 2245 / 48, repeat: 3, fadeOutMs: 350,
    event: 'CHARGE_START', at: 'self', pivot: [.5, 210 / 240], dy: 27.5, fitCells: 1.5, attach: true },
  'ny-ult-vanish': { file: 'fx-nyra-warp-out.png', frames: 12, w: 84, h: 104, frameMs: 35, event: 'VANISH_START', at: 'self', dx: 50, dy: -42.5, scale: 4 / 9, attach: true, followFacing: true },
  // the giant crystal: manifest high above the area → hang → plunge; its tip touches the ground on the last frame =
  // DAMAGE (13 × 35 ms = STRIKE_START → DAMAGE 0.455 s). No damage during the descent
  'ny-ult-giant': { onLane: true, file: 'fx-nyra-ult-monolith.png', frames: 13, w: 320, h: 720, frameMs: 35, at: 'target', event: 'STRIKE_START',
    orient: 'flip', pivot: [0.5, 680 / 720], dy: 27.5, scale: .5, attach: false },
  'ny-ult-impact': { onLane: true, file: 'fx-nyra-ult-shatter.png', frames: 22, w: 384, h: 480, frameMs: 40, at: 'target', on: 'impact',
    orient: 'flip', pivot: [0.5, 420 / 480], dy: 27.5, scale: .5, attach: false,
    particles: [{ name: 'debris', colors: [0x6030a0, 0x9451d6], count: 18 }, { name: 'sparks', colors: [0xc48af5, 0xf4deff], count: 20 },
      { name: 'dust', colors: [0x8a6aa8], count: 10 }] },
  'ny-ult-hit': { file: 'fx-nyra-rush-hit.png', frames: 16, w: 140, h: 140, frameMs: 35, at: 'target', on: 'impact', perHit: 9,
    exceptPrimary: true, dy: -22, scale: 0.35, attach: false },
  'rv-ult-impact': { file: 'fx-raven-ult-impact.png', frames: 18, w: 300, h: 200, frameMs: 40, at: 'target', on: 'impact', perHit: 1,
    pivot: [0.5, 150 / 200], dx: -20, dy: 27.5, scale: 5 / 9, layer: 'under',
    particles: [{ name: 'debris', colors: [0x605250, 0x2a1418], count: 14 }, { name: 'sparks', colors: [0xeb232d, 0xffbebe], count: 14 },
      { name: 'dust', colors: [0x3a2226], count: 10 }] },
  // Han VFX (user 2026-12-07, tools/sprites/han_vfx.py): drawn at 1.5 × atlas px (scale 4 / 9 — width = w × PX_TO_CELL × scale × FX_SCALE), normal blending, the
  // canvas pivot = Han's feet (or the ground point of a hit)
  'hn-atk-arc': { file: 'fx-han-atk-arc.png', frames: 10, w: 210, h: 150, frameMs: 35, at: 'self', delayMs: 225,
    pivot: [60 / 210, 140 / 150], dy: 27.5, scale: 2 / 3, attach: true },
  'hn-s1-trail': { file: 'fx-han-s1-trail.png', frames: 12, w: 210, h: 240, frameMs: 30, at: 'self', event: 'STRIKE_START',
    pivot: [70 / 210, 225 / 240], dy: 27.5, scale: 2 / 3, attach: true },
  'hn-s1-hit': { file: 'fx-han-s1-hit.png', frames: 14, w: 180, h: 150, frameMs: 40, at: 'target', on: 'impact', perHit: 1,
    pivot: [0.5, 120 / 150], dx: -20, dy: 27.5, scale: 5 / 9,
    particles: [{ name: 'debris', colors: [0x96805f, 0x6e4b2d], count: 8, scale: 0.7 }, { name: 'sparks', colors: [0xffd25f, 0xffa528], count: 10 }] },
  'hn-s2-burst': { file: 'fx-han-s2-burst.png', frames: 16, w: 140, h: 190, frameMs: 40, at: 'self', event: 'CHARGE_START',
    pivot: [0.5, 175 / 190], dy: 27.5, scale: 5 / 9, attach: true },
  // Physical orbiting fragments and earth dust persist exactly while Iron Body is active.
  'hn-s2-aura': { file: 'fx-han-s2-stone-orbit.png', frames: 32, w: 220, h: 240, frameMs: 50, at: 'self',
    pivot: [0.5, 208 / 240], dy: 27.5, scale: 0.5, attach: true, opacity: 0.95 },
  'hn-ult-charge': { file: 'fx-han-ult-charge.png', frames: 20, w: 200, h: 210, frameMs: 40, at: 'self', event: 'CHARGE_START',
    layer: 'under', pivot: [0.5, 190 / 210], dy: 27.5, scale: 4 / 9, attach: true, particles: ['ember-rise'] },
  'hn-ult-mountain': { onLane: false, file: 'fx-han-ult-stone-rise.png', frames: 20, w: 384, h: 384, frameMs: 50, at: 'self', event: 'SKILL_ACTIVATE',
    layer: 'under', pivot: [0.5, 300 / 384], dy: 27.5, fitCells: 3.2, attach: false },
  // the outward pulse = the taunt going out (no damage), from the staff foot
  'hn-ult-pulse': { onLane: false, file: 'fx-han-ult-pulse.png', frames: 18, w: 420, h: 170, frameMs: 40, at: 'self', event: 'SKILL_ACTIVATE',
    layer: 'under', pivot: [0.5, 140 / 170], dx: 35, dy: 27.5, scale: 4 / 9,
    particles: [{ name: 'debris', colors: [0x96805f, 0x6e4b2d], count: 12 }, { name: 'dust', colors: [0xb48c5a], count: 8 }] },
  'hn-ult-taunt': { file: 'fx-han-ult-taunt.png', frames: 14, w: 90, h: 90, frameMs: 40, at: 'target',
    dy: -40, scale: 4 / 9, attach: true },
  // The stone manifestation settles into a breathing ward; the status still owns its entire lifetime.
  'hn-ult-aura': { file: 'fx-han-ult-stone-ward.png', frames: 12, w: 384, h: 384, frameMs: 90, delayMs: 650, at: 'self',
    layer: 'under', pivot: [0.5, 300 / 384], dy: 27.5, fitCells: 3.2, attach: true, opacity: 0.78 },
  'ly-bolt': { file: 'fx-lysa-bolt.png', frames: 6, w: 66, h: 40, frameMs: 60, at: 'target', angle0: 0, scale: 2 / 3,
    muzzle: [112.5, -29.75] },
  'ly-atk-flare': { file: 'fx-lysa-atk-flare.png', frames: 8, w: 48, h: 48, frameMs: 35, at: 'self', delayMs: 280,
    dx: 112.5, dy: -37.75, scale: 2 / 3, attach: true },
  'ly-s1-cast': { file: 'fx-lysa-s1-cast.png', frames: 14, w: 96, h: 96, frameMs: 40, at: 'self', on: 'cast', delayMs: 60,
    dx: 15, dy: -90, scale: 2 / 3, attach: true },
  'ly-s1-heal': { file: 'fx-lysa-s1-heal.png', frames: 18, w: 150, h: 240, frameMs: 40, at: 'target', on: 'impact', perHit: 1,
    pivot: [0.5, 200 / 240], dy: 27.5, scale: 2 / 3, attach: true },
  'ly-s2-cast': { file: 'fx-lysa-s2-cast.png', frames: 14, w: 96, h: 96, frameMs: 40, at: 'self', on: 'vfx',
    dx: 27.5, dy: -41, scale: 2 / 3, attach: true },
  'ly-s2-crest': { file: 'fx-lysa-s2-crest.png', frames: 16, w: 120, h: 120, frameMs: 45, at: 'target', on: 'impact', perHit: 1,
    dy: -32, scale: 2 / 3, attach: true },
  // loops while guard_blessing lasts (statusFx), drawn over the character, the body shows through
  'ly-s2-aura': { file: 'fx-lysa-s2-aura.png', frames: 24, w: 120, h: 150, frameMs: 70, at: 'self',
    pivot: [0.5, 130 / 150], dy: 27.5, scale: 2 / 3, attach: true, opacity: 0.8 },
  'ly-revive-cover': { file: 'fx-lysa-revive-cover.png', frames: 16, w: 150, h: 230, frameMs: 40, at: 'self',
    pivot: [0.5, 200 / 230], dy: 27.5, scale: 2 / 3, attach: true },
  'ly-ult-charge': { file: 'fx-lysa-ult-charge.png', frames: 24, w: 180, h: 90, frameMs: 40, at: 'self', event: 'CHARGE_START',
    dy: 27.5, scale: 2 / 3, layer: 'under', attach: true },
  'ly-ult-flash': { file: 'fx-lysa-ult-flash.png', frames: 12, w: 96, h: 96, frameMs: 35, at: 'self', event: 'CHARGE_PEAK',
    dx: -6, dy: -73, scale: 2 / 3, attach: true },
  // resurrection circle + rising light on the revived ally (the REVIVE delay = the pillar burst, frame 12)
  'ly-ult-circle': { file: 'fx-lysa-ult-circle.png', frames: 30, w: 190, h: 96, frameMs: 45, at: 'target', on: 'impact',
    perHit: 1, exceptPrimary: true, dy: 27.5, scale: 2 / 3, layer: 'under' },
  'ly-ult-pillar': { file: 'fx-lysa-ult-pillar.png', frames: 28, w: 160, h: 300, frameMs: 45, at: 'target', on: 'impact',
    perHit: 1, exceptPrimary: true, pivot: [0.5, 270 / 300], dy: 27.5, scale: 2 / 3 },
  'ar-ult-charge': {
    file: 'fx-aren-ult-charge.png', frames: 22, w: 240, h: 270, frameMs: 32, at: 'self', event: 'CHARGE_START',
    pivot: [0.5, 210 / 270], dx: -18.75, dy: 27.5, scale: 2 / 3, layer: 'under', attach: true,
  },
  'ar-ult-peak': {
    file: 'fx-aren-ult-peak.png', frames: 12, w: 240, h: 240, frameMs: 35, at: 'self', event: 'CHARGE_PEAK',
    pivot: [0.5, 0.5], dx: -18.75, dy: -22.5, scale: 2 / 3, attach: true,
  },
  'ar-ult-flare': {
    file: 'fx-aren-ult-flare.png', frames: 10, w: 160, h: 200, frameMs: 35, at: 'self', on: 'impact',
    pivot: [0.5, 110 / 200], dx: -18.75, dy: -22.5, scale: 2 / 3, layer: 'under', attach: true,
  },
  'ar-ult-hit': {
    file: 'fx-aren-ult-hit.png', frames: 12, w: 180, h: 180, frameMs: 32, at: 'target', on: 'impact', perHit: 1,
    pivot: [0.5, 0.5], dy: -22, scale: 0.85, orient: 'flip',
  },
  'ar-ult-final': {
    file: 'fx-aren-ult-final.png', frames: 20, w: 261, h: 417, frameMs: 35, at: 'target', on: 'impact', hitIndex: 4,
    perHit: 1, pivot: [0.5, 286.5 / 417], dy: -22, scale: 0.8, orient: 'flip',
  },
  'ar-ult-return': { onLane: false,
    file: 'fx-aren-ult-return.png', frames: 14, w: 180, h: 220, frameMs: 35, at: 'self', event: 'RECOVERY_START',
    pivot: [0.5, 170 / 220], dx: -18.75, dy: 27.5, scale: 2 / 3, layer: 'under',
  },
  // every blink of the chain (user 2026-12-05, "like the preview"): a slit of light + rising afterimage where he leaves
  // (VANISH_START carries the departure spot) · a small gold ring where he lands (REAPPEAR_START, the return strip, faster)
  'ar-ult-vanish': {
    file: 'fx-aren-ult-vanish.png', frames: 12, w: 160, h: 240, frameMs: 30, at: 'self', event: 'VANISH_START',
    pivot: [0.5, 200 / 240], dx: -18.75, dy: 27.5, scale: 2 / 3, attach: false,
  },
  'ar-ult-arrive': { onLane: false,
    file: 'fx-aren-ult-return.png', frames: 14, w: 180, h: 220, frameMs: 22, at: 'self', event: 'REAPPEAR_START',
    pivot: [0.5, 170 / 220], dx: -18.75, dy: 27.5, scale: 0.55, layer: 'under', attach: false,
  },
  ...DAILY_PATCH_FX,
  ...SOLAR_FX,
  ...JADECREST_FX,
  'ae-attack-thrust': { file: 'fx-aegis-thrust.png', frames: 6, w: 120, h: 48, frameMs: 35,
    at: 'self', anchor: 'weaponTip', delayMs: 270, scale: .55, pivot: [.15,.5], attach: true, blend: 'add' },
  // tools/sprites/aegis_vfx.cjs. Prayer and shell use the same foot pivot.
  'ae-s1-prayer': { file: 'fx-aegis-s1-prayer.png', frames: 60, w: 340, h: 280, frameMs: 2500/60,
    at: 'self', fitCells: 7.38 * AEGIS_BARRIER_RATIO, pivot: [.5,217/280], dy: 28.5, attach: true, layer: 'under' },
  'ae-s1-in': { file: 'fx-aegis-barrier-in.png', frames: 14, w: 340, h: 280, frameMs: 25,
    at: 'self', fitCells: 7.38 * AEGIS_BARRIER_RATIO, pivot: [.5,217/280], dy: 28.5, opacity: .8, attach: true },
  'ae-s1-loop': { file: 'fx-aegis-barrier-loop.png', frames: 64, w: 340, h: 280, frameMs: 40,
    at: 'self', fitCells: 7.38 * AEGIS_BARRIER_RATIO, pivot: [.5,217/280], dy: 28.5, delayMs: 350, opacity: .8, attach: true },
  'ae-s1-hit': { file: 'fx-aegis-barrier-hit.png', frames: 12, w: 160, h: 128, frameMs: 30,
    at: 'self', fitCells: 1.65, dy: bossPoint([0,-65],AEGIS_VISUAL_SCALE)[1], dx: 120 * AEGIS_BARRIER_RATIO, attach: true, blend: 'add' },
  'ae-astrolabe': { file: 'fx-aegis-s3-astrolabe.png', frames: 60, w: 256, h: 256, frameMs: 50,
    at: 'self', fitCells: 4.15, dy: -196, attach: true, layer: 'under' },
  'ae-s2-charge': { file: 'fx-aegis-s2-charge.png', frames: 56, w: 224, h: 224, frameMs: 1750/56,
    at: 'self', anchor: 'weaponTip', delayMs: 1250, fitCells: 2.75, opacity: .76, attach: true },
  'ae-s2-muzzle': { file: 'fx-aegis-beam-muzzle.png', frames: 32, w: 320, h: 320, frameMs: 25, repeat: 3,
    at: 'self', anchor: 'weaponTip', fitCells: 4.4, attach: true, fadeOutMs: 150 },
  'ae-s2-beam': { file: 'fx-aegis-beam.png', frames: 32, w: 480, h: 216, frameMs: 25,
    at: 'self', anchor: 'weaponTip', fitCells: 1, fitRows: 5, pivot: [0,.5], toBoardEdge: true,
    orient: 'flip', attach: true, repeat: 3, fadeOutMs: 150 },
  'ae-s2-impact': { file: 'fx-aegis-impact.png', frames: 12, w: 160, h: 128, frameMs: 30,
    at: 'target', fitCells: 1.25, dy: -20 },
  'ae-s3-charge': { file: 'fx-aegis-s3-tip-charge.png', frames: 54, w: 176, h: 176, frameMs: 1800/54,
    at: 'self', anchor: 'judgementTip', fitCells: 1.95, attach: true },
  'ae-s3-ground-charge': { file: 'fx-aegis-s3-ground-charge.png', frames: 54, w: 320, h: 240, frameMs: 1800/54,
    at: 'self', fitCells: 4.65, pivot: [.5,153/240], dy: 27.25, attach: true, layer: 'under' },
  'ae-s3-wave': { file: 'fx-aegis-s3-slam.png', frames: 26, w: 420, h: 280, frameMs: 30,
    at: 'self', anchor: 'judgementImpact', fitCells: 4.2, fitRows: 2.8,
    pivot: [.5,.76], attach: false, layer: 'under' },
  'ae-judgement-gate': { file: 'fx-aegis-judgement-gate.png', frames: 26, w: 360, h: 520, frameMs: 30,
    at: 'self', groundArea: 'FRONT_RECT_3X2', groundFromBodyFront: true, fitCells: 3.72,
    pivot: [.5,430/520], dy: -18, attach: false, layer: 'under' },
  'ae-s3-impact': { file: 'fx-aegis-judgement-hit.png', frames: 12, w: 160, h: 128, frameMs: 30,
    at: 'target', fitCells: 1.2, dy: -20 },
  'ae-core': { file: 'fx-aegis-core.png', frames: 75, w: 320, h: 260, frameMs: 40,
    at: 'self', anchor: 'shieldCore', fitCells: 3.2, attach: true, blend: 'add' },
  'ae-death': { file: 'fx-aegis-death.png', frames: 10, w: 210, h: 180, frameMs: 65,
    at: 'self', fitCells: 1.6, dy: -75, delayMs: 350 },

  // V5 ink artwork with animated particles. Both halves of the orbit follow the same pose.
  // Phantom Crossing and Funeral of a Thousand Cuts (tools/sprites/phantom_dominion.py).
  // The retreat reverses on the second cue. All charge phases share one ground pivot.
  'vn-ult-retreat': { file: 'fx-vaelric-ult-retreat.png', frames: 10, w: 228, h: 216,
    frameMs: 40, at: 'self', fitCells: 2.48, pivot: [.5, 181/216], dy: 27.25, attach: true },
  'vn-ult-cuts': { file: 'fx-vaelric-ult-cuts.png', frames: 128, w: 240, h: 240,
    frameMs: 1000/60, at: 'target', fitCells: 5.45, pivot: [.5,.5], dy: -18, attach: true },
  ...Object.fromEntries(Array.from({ length: 5 }, (_, i) => [`vn-ult-dash-${i+1}`, {
    file: `fx-vaelric-ult-dash-${i+1}.png`, frames: 8, w: 232, h: 78, frameMs: 30, repeat: 11,
    at: 'target' as const, fitCells: 2/(1-.05625), pivot: [.05625,.5] as [number,number],
    dy: -18, attach: true,
  }])),
  'vn-ult-cut': { file: 'fx-vaelric-s1-impact.png', frames: 1, from: 5, stripFrames: 16,
    w: 154, h: 184, frameMs: 40, at: 'target', fitCells: 1.28, pivot: [.5,.5], dy: -22.125, attach: true },
  'vn-ult-residual': { file: 'fx-vaelric-ult-vanish.png', frames: 6, from: 28, stripFrames: 34,
    w: 250, h: 212, frameMs: 60, at: 'target', fitCells: 1.66, pivot: [.5,.5], attach: true, blend: 'add' },
  'vn-ult-aura': { file: 'fx-vaelric-ult-vanish.png', frames: 12, from: 6, stripFrames: 34, repeat: 6,
    w: 250, h: 212, frameMs: 40, at: 'target', fitCells: 2.95,
    pivot: [.5,174/212], dy: 27.25, attach: true, layer: 'under' },
  'vn-ult-return-full': { file: 'fx-vaelric-ult-vanish.png', frames: 6, stripFrames: 34, from: 28,
    w: 250, h: 212, frameMs: 40, at: 'self', fitCells: 2.7, pivot: [.5,174/212], dy: 27.25, attach: true },
  'vn-ult-return-short': { file: 'fx-vaelric-ult-vanish.png', frames: 4, stripFrames: 34, from: 30,
    w: 250, h: 212, frameMs: 40, at: 'self', fitCells: 2.7, pivot: [.5,174/212], dy: 27.25, attach: true },
  'vn-ult-charge': { file: 'fx-vaelric-ult-vanish.png', frames: 18, stripFrames: 34, from: 0,
    w: 250, h: 212, frameMs: 40, at: 'self', fitCells: 2.7, pivot: [.5,174/212], dy: 27.25, attach: true, layer: 'under' },
  'vn-ult-orbit': { file: 'fx-vaelric-ult-orbit.png', frames: 18,
    w: 250, h: 212, frameMs: 40, at: 'self', fitCells: 2.7, pivot: [.5,174/212], dy: 27.25, attach: true },
  'vn-ult-vanish': { file: 'fx-vaelric-ult-vanish.png', frames: 10, stripFrames: 34, from: 18,
    w: 250, h: 212, frameMs: 40, at: 'self', fitCells: 2.7, pivot: [.5,174/212], dy: 27.25, attach: true },
  'vn-ult-impact': { file: 'fx-vaelric-ult-impact.png', frames: 12,
    w: 308, h: 248, frameMs: 40, at: 'target', scale: .8, pivot: [.5, 208/248], dy: 27.25, attach: true },
  ...Object.fromEntries(Array.from({ length: 6 }, (_, i) => [`vn-ult-phantom-${i + 1}`, {
    file: `fx-vaelric-ult-phantom-${i + 1}.png`, frames: 1, w: 300, h: 220,
    frameMs: 80, fadeOutMs: 40, at: 'target' as const, scale: 2/3,
    pivot: [.5, 190/220] as [number, number], dy: 27.25, attach: true,
  }])),

  // Three moving cuts on one locked rectangle. The 250 ms beat overlaps the fading tail.
  'vn-s2-impact-1': { file: 'fx-vaelric-s2-impact-1.png', frames: 16, w: 276, h: 184, frameMs: 25,
    at: 'self', groundArea: 'FRONT_RECT_2X3', on: 'impact', hitIndex: 0, attach: false, orient: 'flip',
    pivot: [0.5, 120 / 184], fitCells: 3.68, dy: 27.25 },
  'vn-s2-impact-2': { file: 'fx-vaelric-s2-impact-2.png', frames: 16, w: 276, h: 184, frameMs: 25,
    at: 'self', groundArea: 'FRONT_RECT_2X3', on: 'impact', hitIndex: 1, attach: false, orient: 'flip',
    pivot: [0.5, 120 / 184], fitCells: 3.68, dy: 27.25 },
  'vn-s2-impact-3': { file: 'fx-vaelric-s2-impact-3.png', frames: 16, w: 276, h: 184, frameMs: 25,
    at: 'self', groundArea: 'FRONT_RECT_2X3', on: 'impact', hitIndex: 2, attach: false, orient: 'flip',
    pivot: [0.5, 120 / 184], fitCells: 3.68, dy: 27.25 },
  // Attached shadow wake ends at DASH_END. Each recipient gets one three-stroke burst.
  'vn-s1-main': { file: 'fx-vaelric-s1-main.png', frames: 8, w: 160, h: 164, frameMs: 20,
    at: 'self', dy: -22.125, fitCells: 1.8, attach: true },
  'vn-s1-loop': { file: 'fx-vaelric-s1-loop.png', frames: 12, w: 262, h: 177, frameMs: 25,
    at: 'self', dy: -22.125, pivot: [.7,.5], fitCells: 2.85, attach: true },
  'vn-s1-impact': { file: 'fx-vaelric-s1-impact.png', frames: 16, w: 154, h: 184, frameMs: 25,
    at: 'target', on: 'impact', hitIndex: 0, perHit: 'all', hitsOnly: true, dy: -22.125,
    fitCells: 1.68, attach: true, orient: 'flip' },
  // Hearthlight Sanctuary (tools/sprites/hearth_miracle.py): 800 ms formation + four 1300 ms loops.
  'el-ult-charge': { attach: true, file: 'fx-elira-ult-charge.png', frames: 18, w: 208, h: 234, frameMs: 30,
    at: 'self', event: 'CHARGE_START', pivot: [0.5, 202 / 234], dy: 27.25, fitCells: 2.06, orient: 'flip', layer: 'under' },
  'el-ult-main': { file: 'fx-elira-ult-main.png', frames: 20, w: 432, h: 360, frameMs: 40,
    at: 'target', pivot: [0.5, 270 / 360], dy: 27.25, fitCells: 6, orient: 'flip', layer: 'under' },
  'el-ult-field': { file: 'fx-elira-ult-field.png', frames: 26, w: 432, h: 360, frameMs: 50,
    at: 'target', pivot: [0.5, 270 / 360], dy: 27.25, fitCells: 6, orient: 'flip', layer: 'under' },
  'el-ult-dissolve': { file: 'fx-elira-ult-dissolve.png', frames: 20, w: 432, h: 360, frameMs: 40,
    at: 'target', pivot: [0.5, 270 / 360], dy: 27.25, fitCells: 6, orient: 'flip', layer: 'under' },
  'el-s2-main': { file: 'fx-elira-s2-main.png', frames: 36, w: 204, h: 218, frameMs: 37,
    at: 'target', on: 'impact', perHit: 1, pivot: [0.5, 180 / 218], dy: 27.25, fitCells: 1.96, orient: 'flip', attach: true, layer: 'under' },
  'el-s2-impact': { file: 'fx-elira-s2-impact.png', frames: 20, w: 152, h: 168, frameMs: 32,
    at: 'target', on: 'impact', perHit: 1, pivot: [0.5, 0.5], dy: -22, fitCells: 1.48, orient: 'flip', attach: true },
  'el-s1-main': { file: 'fx-elira-s1-main.png', frames: 18, w: 172, h: 208, frameMs: 30,
    at: 'self', on: 'vfx', pivot: [0.5, 176 / 208], dy: 27.25, fitCells: 1.78, orient: 'flip', layer: 'under' },
  'el-s1-impact': { file: 'fx-elira-s1-impact.png', frames: 24, w: 172, h: 196, frameMs: 32,
    at: 'target', on: 'impact', perHit: 1, attach: true, pivot: [0.5, 164 / 196], dy: 27.25, fitCells: 1.74, orient: 'flip' },
  'el-basic-light': { file: 'fx-elira-basic-light.png', frames: 1, w: 16, h: 16, frameMs: 85, at: 'target', scale: 0.4,
    muzzle: [23.5, -18] },
  // Sylvara painted rework VFX (tools/sprites/sylvara_v2_vfx.py, drawn at 1 atlas px → scale 2/3)
  'sy2-s1-charge': {
    file: 'fx-sylvara-v2-s1-charge.png', frames: 20, w: 150, h: 150, frameMs: 25,
    at: 'self', event: 'CHARGE_START', anchor: 'arrowTip', scale: 2 / 3, attach: true,
  },
  'sy2-s2-aura': {
    file: 'fx-sylvara-v2-s2-aura.png', frames: 24, w: 220, h: 200, frameMs: 30,
    at: 'self', event: 'CHARGE_START', pivot: [0.5, 0.8], dy: 27.25, scale: 2 / 3, layer: 'under', attach: true,
  },
  'sy2-s2-release': {
    file: 'fx-sylvara-v2-s2-release.png', frames: 14, w: 160, h: 160, frameMs: 35,
    at: 'self', event: 'PROJECTILE_SPAWN', anchor: 's2Grip', scale: 2 / 3, attach: true,
  },
  'sw-ult-charge': {
    file: 'fx-sylvara-ult-charge.png', frames: 8, w: 124, h: 172, frameMs: 77.5,
    pivot: [0.5, 0.837209], at: 'self', event: 'CHARGE_START', dy: 27.25, fitCells: 1.45, layer: 'under', attach: true,
  },
  'sw-ult-ascent': {
    file: 'fx-sylvara-ult-ascent.png', frames: 8, w: 440, h: 390, frameMs: 62.5,
    pivot: [0.14772727272727273, 0.7435897435897436], at: 'self', event: 'PROJECTILE_SPAWN', anchor: 'ultNock', fitCells: 5, attach: false,
  },
  'sw-ult-field-start': {
    file: 'fx-sylvara-ult-field.png', frames: 3, w: 244, h: 157, frameMs: 100,
    pivot: [0.5, 0.828025], at: 'target', stripFrames: 6, from: 0, fitCells: 3, dy: 27.25, layer: 'under', attach: false,
  },
  'sw-ult-field-loop': {
    file: 'fx-sylvara-ult-field.png', frames: 3, w: 244, h: 157, frameMs: 100,
    pivot: [0.5, 0.828025], at: 'target', stripFrames: 6, from: 3, delayMs: 300, fitCells: 3, dy: 27.25, layer: 'under', attach: false,
  },
  'sw-ult-residual': {
    file: 'fx-sylvara-ult-field.png', frames: 1, w: 244, h: 157, frameMs: 100,
    pivot: [0.5, 0.828025], at: 'target', stripFrames: 6, from: 5, fitCells: 3, dy: 27.25, layer: 'under', fadeOutMs: 400, attach: false,
  },
  'sw-ult-rain': {
    file: 'fx-sylvara-ult-rain.png', frames: 48, w: 300, h: 500, frameMs: 1000 / 60,
    pivot: [0.5, 0.8], at: 'target', fitCells: 3, dy: 27.25, attach: false,
  },
  'sw-ult-impact': {
    file: 'fx-sylvara-ult-impact.png', frames: 8, w: 100, h: 106, frameMs: 50,
    pivot: [0.5, 0.867925], at: 'target', fitCells: 1, dy: 27.25, attach: false,
  },
  'sw-s2-projectile': {
    file: 'fx-sylvara-s2-projectile.png', frames: 8, w: 148, h: 31, frameMs: 50, scale: 0.85, at: 'self', muzzle: [35, -18.5],
  },
  'sw-s2-impact': {
    file: 'fx-sylvara-s2-impact.png', frames: 8, w: 116, h: 116, frameMs: 65,
    at: 'target', on: 'impact', groundArea: 'SQUARE_2', fitCells: 2, orient: 'flip', attach: false,
  },
  'sw-s2-root-start': {
    file: 'fx-sylvara-s2-root.png', stripFrames: 10, from: 0, frames: 5, w: 84, h: 100, frameMs: 100,
    at: 'target', fitCells: 1.05, dy: 27.25, pivot: [0.5, 0.92], attach: true,
  },
  'sw-s2-root-loop': {
    file: 'fx-sylvara-s2-root.png', stripFrames: 10, from: 5, frames: 5, w: 84, h: 100, frameMs: 100, delayMs: 500,
    at: 'target', fitCells: 1.05, dy: 27.25, pivot: [0.5, 0.92], attach: true,
  },
  'sw-s1-projectile': {
    file: 'fx-sylvara-s1-projectile.png', frames: 8, w: 132, h: 33, frameMs: 50,
    at: 'self', muzzle: [35, -39.75],
  },
  'sw-s1-impact': {
    file: 'fx-sylvara-s1-impact.png', frames: 8, w: 68, h: 70, frameMs: 50,
    at: 'target', on: 'impact',
  },
  'sw-basic-arrow': {
    file: 'fx-sylvara-basic-arrow.png', frames: 1, w: 18, h: 5, frameMs: 100,
    at: 'self', pixelated: true, muzzle: [35, -39.75],
  },
  'mf-ult-charge': { attach: true,
    file: 'fx-mirelle-ult-charge.png', frames: 8, w: 166, h: 214, frameMs: 125,
    at: 'self', event: 'CHARGE_START', pivot: [0.5, 174 / 214], dy: 27.25, fitCells: 1.3, layer: 'under',
  },
  // New ice-domain plates: tools/sprites/mirelle_ice_vfx.py. Fixed ground pivot in every phase.
  'mf-ult-main': {
    file: 'fx-mirelle-ult-rise.png', frames: 16, w: 512, h: 400, frameMs: 50,
    at: 'target', fitCells: 3.8, pivot: [0.5, 0.72], dy: 27.25, layer: 'under', attach: false,
    particles: ['frost-eruption'],
  },
  'mf-ult-field': {
    file: 'fx-mirelle-ult-domain.png', frames: 24, w: 512, h: 400, frameMs: 75,
    at: 'target', fitCells: 3.8, pivot: [0.5, 0.72], dy: 27.25, layer: 'under', attach: false,
    particles: ['frost-drift', 'frost-mist'],
  },
  'mf-ult-shatter': {
    file: 'fx-mirelle-ult-collapse.png', frames: 20, w: 512, h: 400, frameMs: 40,
    at: 'target', fitCells: 3.8, pivot: [0.5, 0.72], dy: 27.25, attach: false,
    particles: ['frost-shatter'],
  },
  'mf-ult-residual': {
    file: 'fx-mirelle-ult-frostfade.png', frames: 12, w: 512, h: 400, frameMs: 65,
    at: 'target', fitCells: 3.8, pivot: [0.5, 0.72], dy: 27.25, layer: 'under', attach: false,
  },
  'mf-s2-main': {
    file: 'fx-mirelle-s2-eruption.png', frames: 24, w: 512, h: 400, frameMs: 45,
    at: 'target', groundArea: 'SQUARE_2', on: 'vfx', fitCells: 2.5,
    orient: 'flip', pivot: [0.5, 0.72], dy: 27.25, layer: 'under', attach: false,
    particles: ['frost-eruption'],
  },
  'mf-s2-bind': {
    file: 'fx-mirelle-s2-bind.png', frames: 8, w: 96, h: 82, frameMs: 100,
    at: 'target', orient: 'flip', pivot: [0.5, 61 / 82], dy: 27.25, scale: 0.58, attach: true,
  },
  // Mirelle S1 final Sync: reviewed source cuts/sizes; impact starts on actual contact, never on release.
  'mf-s1-projectile': {
    file: 'fx-mirelle-s1-projectile.png', frames: 7, w: 116, h: 50, frameMs: 50,
    at: 'target', scale: 1, angle0: 0, muzzle: [30, -51],
  },
  'mf-s1-impact': {
    file: 'fx-mirelle-s1-impact.png', frames: 8, w: 68, h: 68, frameMs: 50,
    at: 'target', on: 'impact', dy: -8, scale: 0.7,
  },
  'mf-basic-crystal': {
    file: 'fx-mirelle-basic-crystal.png', frames: 1, w: 25, h: 10, frameMs: 100,
    at: 'target', pixelated: true, scale: 0.65, muzzle: [35, -44.75],
  },
  // ---- special-dungeon monsters (tools/sprites/dungeon/fx.py: 6 frames × 64 px, directional ones point right)
  'triple-volley': { file: 'fx-triple-volley.png', frames: 6, w: 64, h: 64, frameMs: 60, at: 'target', orient: 'flip', dy: -10, scale: 0.9 },
  'rally-whistle': { file: 'fx-rally-whistle.png', frames: 6, w: 64, h: 64, frameMs: 90, at: 'self', dx: 22, dy: -30, scale: 1.2 },
  'jade-quake': { file: 'fx-jade-quake.png', frames: 6, w: 192, h: 96, frameMs: 90, at: 'self', dy: -16, scale: 1.1 },
  'lions-roar': { file: 'fx-lions-roar.png', frames: 6, w: 160, h: 96, frameMs: 90, at: 'self', dx: 128, dy: -34, scale: 0.94 },
  'crescent-iaido': { file: 'fx-crescent-iaido.png', frames: 6, w: 223, h: 72, frameMs: 70, at: 'target', orient: 'flip', dy: -20, scale: 0.75 },
  'mirror-stance': { file: 'fx-mirror-stance.png', frames: 6, w: 152, h: 96, frameMs: 110, at: 'self', dy: -47, scale: 1.02 },
  starfall: { file: 'fx-starfall.png', frames: 6, w: 121, h: 192, frameMs: 80, at: 'target', dy: -65, scale: 0.9 },
  'judgement-beam': { file: 'fx-judgement-beam.png', frames: 6, w: 140, h: 192, frameMs: 90, at: 'target', dy: -63, scale: 0.6 },
  'crystal-shell': { file: 'fx-crystal-shell.png', frames: 6, w: 64, h: 64, frameMs: 90, at: 'self', dy: -14, scale: 1 },
  devour: { file: 'fx-devour.png', frames: 6, w: 64, h: 64, frameMs: 70, at: 'target', dy: -18, scale: 1 },
  'smoke-pouch': { file: 'fx-smoke-pouch.png', frames: 6, w: 64, h: 64, frameMs: 80, at: 'self', dy: -14, scale: 1.1 },
  'rune-bolt': { file: 'fx-rune-bolt.png', frames: 6, w: 64, h: 64, frameMs: 60, at: 'target', orient: 'flip', dy: -18, scale: 0.9 },
  'page-barrier': { file: 'fx-page-barrier.png', frames: 6, w: 64, h: 64, frameMs: 100, at: 'self', dy: -22, scale: 1.2 },
  'arcane-seal': { file: 'fx-arcane-seal.png', frames: 6, w: 64, h: 64, frameMs: 90, at: 'target', dy: -28, scale: 1 },
  'dummy-bolt': { file: 'fx-dummy-bolt.png', frames: 1, w: 22, h: 7, frameMs: 60, at: 'target', angle0: 0, scale: 1 },
  'star-bolt': { file: 'fx-star-bolt.png', frames: 1, w: 18, h: 14, frameMs: 60, at: 'target', angle0: 0, scale: 1.2 },
  'rune-orb': { file: 'fx-rune-orb.png', frames: 1, w: 14, h: 14, frameMs: 60, at: 'target', angle0: 0, scale: 1.1 },
  'chalk-bolt': { file: 'fx-chalk-bolt.png', frames: 1, w: 14, h: 8, frameMs: 60, at: 'target', angle0: 0, scale: 1.1 },
  'arrow-normal': { file: 'fx-arrow-normal.png', frames: 6, w: 92, h: 52, frameMs: 60, at: 'target', angle0: 0, scale: 0.7 },
  // Tang Xun S1 Piercing Fang (tools/sprites/tangxun_s1.py): the ONE flying blade = projectile sprite (tip on the frame
  // centre, 8 frames: release flash → blade + narrow jade trail → wind ring → fade) flying past the target (`overshoot`)
  // · impact on each pierced unit at its contact point: target 1 full, 2 / 3 smaller + fainter (hitIndex 1 / 2)
  'tx-s1-fang': { file: 'fx-tangxun-s1-fang.png', frames: 8, w: 188, h: 26, frameMs: 33, at: 'target', angle0: 0, scale: 1 / 1.3, overshoot: 2.2, pixelated: true, muzzle: [36.25, -44.75] },
  'tx-s1-impact1': {
    particles: [{ name: 'sparks', colors: [0xe6fbff, 0x9fd8ff, 0x5ab0ff], count: 8 }],
    file: 'fx-tangxun-s1-impact1.png', frames: 4, w: 72, h: 49, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, delayMs: 17,
    pivot: [0.4998, 0.5018], dx: -17.5, dy: -25.25, scale: 1 / 1.5, pixelated: true,
  },
  'tx-s1-impact2': {
    file: 'fx-tangxun-s1-impact2.png', frames: 3, w: 48, h: 33, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1, delayMs: 17,
    pivot: [0.4946, 0.4949], dx: -17.5, dy: -25.25, scale: 1 / 1.5, pixelated: true,
  },
  'tx-s1-impact3': {
    file: 'fx-tangxun-s1-impact3.png', frames: 3, w: 37, h: 26, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2, delayMs: 17,
    pivot: [0.4998, 0.4921], dx: -17.5, dy: -25.25, scale: 1 / 1.5, pixelated: true,
  },
  // Tang Xun S2 Severing Chain: ONE blade per throw (spawned three times) — f1 spawn sparkle … f7 trail · f8 contact sparkle
  'tx-s2-blade': { file: 'fx-tangxun-s2-blade.png', frames: 8, w: 152, h: 36, frameMs: 33, at: 'target', angle0: 0, scale: 1 / 1.3, pixelated: true, muzzle: [63, -45] },
  // Tang Xun hand VFX (tools/sprites/tangxun_hand_vfx.py, user 2026-12-09: S1 / S2 must not look like the basic attack):
  // S1 jade energy gathers in his raised hand from ANTICIPATION_PEAK through the hold, then a release flash when the
  // blade leaves · S2 a smaller flash at the hand on each of the three throws. Hand = the muzzle (atlas px → % of a cell)
  'tx-s1-charge': {
    file: 'fx-tangxun-s1-charge.png', frames: 15, w: 72, h: 72, frameMs: 30, at: 'self', orient: 'flip', event: 'ANTICIPATION_PEAK',
    dx: 36.25, dy: -52.75, scale: 1.2 / 1.5, attach: true,
    particles: [{ name: 'spirit-rise', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], duration: 0.45 }],
  },
  'tx-s1-release': {
    file: 'fx-tangxun-release.png', frames: 9, w: 96, h: 96, frameMs: 30, at: 'self', orient: 'flip', event: 'DAMAGE',
    dx: 40, dy: -52.75, scale: 1.3 / 1.5,
    particles: [{ name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 12 }],
  },
  ...Object.fromEntries([0, 1, 2].map(i => [`tx-s2-release${i}`, {
    file: 'fx-tangxun-release.png', frames: 9, w: 96, h: 96, frameMs: 28, at: 'self', orient: 'flip', event: 'PROJECTILE_SPAWN', eventIndex: i,
    dx: 63, dy: -52.75, scale: (0.84 + 0.12 * i) / 1.5,
    particles: [{ name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 6 + 3 * i }],
  } satisfies FxDef])),
  'tx-s2-impact1': {
    particles: [{ name: 'sparks', colors: [0xe6fbff, 0x9fd8ff, 0x5ab0ff], count: 8 }],
    file: 'fx-tangxun-s2-impact1.png', frames: 5, w: 43, h: 93, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0,
    pivot: [0.6409, 0.5355], dx: -12.5, dy: -27.75, scale: 1 / 1.5,
  },
  'tx-s2-impact2': {
    file: 'fx-tangxun-s2-impact2.png', frames: 5, w: 49, h: 105, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1,
    pivot: [0.6302, 0.5324], dx: -12.5, dy: -27.75, scale: 1 / 1.5,
  },
  'tx-s2-impact3': {
    file: 'fx-tangxun-s2-impact3.png', frames: 6, w: 54, h: 116, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2,
    pivot: [0.6333, 0.5345], dx: -12.5, dy: -27.75, scale: 1 / 1.5,
  },
  // Tang Xun Ult Heaven-Snaring Blade Array (painted VFX, 30 FPS strips in timeline order — not pixelated):
  // Charge stays with Tang Xun. The wind and knives start together at T064. The knives spiral down while the wind holds its size.
  // The separate ground-level burst and shockwave fire only on the fifth hit (T154).
  'tx-ult-charge': { attach: true,
    file: 'fx-tangxun-ult-charge.png', frames: 26, w: 155, h: 152, frameMs: 38.33, at: 'self', orient: 'flip', event: 'CHARGE_START', layer: 'under',
    pivot: [0.4981, 0.7945], dy: 27.25, scale: 1.35 / 1.5,
    blend: 'add',
    particles: [{ name: 'spirit-rise', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a] }, { name: 'ember-rise', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], scale: 0.9 }],
  },
  'tx-ult-main': { onLane: true,
    file: 'fx-tangxun-ult-main.png', frames: 45, w: 248, h: 244, frameMs: 115 / 3, at: 'target', orient: 'flip', on: 'vfx',
    delayMs: 200, // ult v7 (user 2026-12-09): the storm forms a moment after the throw
    pivot: [0.5, 203 / 244], dy: 24.75, fitCells: 3.3,
    particles: [{ name: 'spirit-rise', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], duration: 1.6 }],
  },
  // Both halves trace one continuous orbit from the release cue through the inward collapse.
  'tx-ult-blades-rear': {
    file: 'fx-tangxun-ult-blades-rear.png', frames: 90, w: 248, h: 244, frameMs: 115 / 6, at: 'target',
    orient: 'flip', on: 'vfx', pivot: [0.5, 203 / 244], dy: 24.75, fitCells: 3, layer: 'under',
  },
  'tx-ult-blades-front': { onLane: true,
    file: 'fx-tangxun-ult-blades-front.png', frames: 90, w: 248, h: 244, frameMs: 115 / 6, at: 'target',
    orient: 'flip', on: 'vfx', pivot: [0.5, 203 / 244], dy: 24.75, fitCells: 3,
  },
  'tx-ult-spark0': {
    file: 'fx-tangxun-s1-impact3.png', frames: 3, w: 37, h: 26, frameMs: 38.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0,
    dx: -12.5, dy: -40.25, scale: 1.3 / 1.5, pixelated: true,
    particles: [{ name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 9, scale: 0.85 }],
  },
  'tx-ult-spark1': {
    file: 'fx-tangxun-s1-impact3.png', frames: 3, w: 37, h: 26, frameMs: 38.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1,
    dx: 7.5, dy: -55.25, scale: 1.3 / 1.5, pixelated: true,
    particles: [{ name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 9, scale: 0.85 }],
  },
  'tx-ult-spark2': {
    file: 'fx-tangxun-s1-impact3.png', frames: 3, w: 37, h: 26, frameMs: 38.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2,
    dx: -5.0, dy: -20.25, scale: 1.3 / 1.5, pixelated: true,
    particles: [{ name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 9, scale: 0.85 }],
  },
  'tx-ult-spark3': {
    file: 'fx-tangxun-s1-impact3.png', frames: 3, w: 37, h: 26, frameMs: 38.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 3,
    dx: 12.5, dy: -32.75, scale: 1.3 / 1.5, pixelated: true,
    particles: [{ name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 9, scale: 0.85 }],
  },
  // Jade ground shockwave under the finisher burst.
  'tx-ult-shock': {
    file: 'fx-tangxun-ult-shock.png', frames: 6, w: 296, h: 115, frameMs: 38.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4, layer: 'under',
    pivot: [0.5, 0.5], dy: 24.75, scale: 1.5 / 1.5,
    particles: [{ name: 'dust', colors: [0xcfe8d8, 0x9cc4ac], count: 14, scale: 1.3 }],
  },
  'tx-ult-impact': { onLane: true,
    file: 'fx-tangxun-ult-impact.png', frames: 12, w: 280, h: 264, frameMs: 115 / 3, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4,
    pivot: [0.5, 225 / 264], dy: 24.75, fitCells: 3.45,
    particles: [
      { name: 'sparks', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 36, scale: 1.35 },
      { name: 'embers', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], count: 26 },
      { name: 'petals', colors: [0xf3d58a, 0xd9b464, 0xbfe8c8], count: 16 },
    ],
  },
  'tx-ult-residual': {
    file: 'fx-tangxun-ult-residual.png', frames: 9, w: 134, h: 90, frameMs: 38.33, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4,
    delayMs: 192, pivot: [0.4998, 0.5019], dy: -22.75, scale: 1.3 / 1.5,
    particles: [{ name: 'spirit-rise', colors: [0xeafff4, 0x8ff0c8, 0x2fbf8a], duration: 0.6 }],
  },
  // Tang Xun's throwing knife (reference sheet, tools/sprites/tangxun.py) — points right, 1 frame (no impact frame)
  'tangxun-knife': { file: 'fx-tangxun-knife.png', frames: 1, w: 28, h: 4, frameMs: 60, at: 'target', angle0: 0, scale: 0.9, pixelated: true, muzzle: [42.5, -43.5] },
  // Lin Xue S1 Lotus Prayer (tools/sprites/linxue_s1.py): the bloom on the healed ally (spark → bud → peak at the heal →
  // petals scatter, 12 fr 30 FPS from VFX_SPAWN) · the same lotus at 55 % on each ally the splash heal reached
  // Lin Xue S1 Lotus Prayer (tools/sprites/linxue_s1.py, 60 FPS strips): the Heal Burst on the primary at 100 % (spawn
  // T024 → peak T027 → petals → gone T043) · the same asset from the bud (f3) at 65 % scale / 60 % opacity on each
  // ally the splash heal reached (hit 1 = T031), never on the primary
  // Garrick S1 Brace for Impact (tools/sprites/garrick_s1.py): the Main VFX once at his feet (F20 rune ring → F30 peak
  // crystal guard + golden sword crest → breaks → fades F53) · the Guard Aura from the activation (F30): 8 frames ×
  // 93.75 ms, 4 loops = the 3 s guard, then fades · both drawn IN FRONT of him (user 2026-10; the dome is see-through)
  // Kael S1 Sundering Edge (tools/sprites/kael_s1.py, 60 FPS strips): Main VFX = the slash arc at the sword swing, F6 →
  // peak at the hit F7 · Impact VFX = burst at the target's contact side, F7 (after the damage resolved)
  'kl-s1-main': {
    file: 'fx-kael-s1-main.png', frames: 23, w: 138, h: 92, frameMs: 16.67, at: 'self', orient: 'flip', on: 'vfx',
    pivot: [0.5768, 0.9792], dx: 70, dy: 27.25, scale: 1 / 1.5,
  },
  'kl-s1-impact': {
    particles: ['sparks'],
    file: 'fx-kael-s1-impact.png', frames: 22, w: 113, h: 91, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact',
    hitIndex: 0, pivot: [0.4665, 0.9731], dx: -12.5, dy: 27.25, scale: 1 / 1.5,
  },
  // Kael S2 Relentless Cross (tools/sprites/kael_s2.py, 60 FPS strips): main 1 = horizontal arc at blade height F4 → peak (S2 VFX ×1.35 of the drawn scale, user 2026-10)
  // on hit 1 · main 2 = rising diagonal arc scooping up off the ground F9 → peak on hit 2 · impact 1 / 2 at the target's contact side
  'kl-s2-main1': {
    file: 'fx-kael-s2-main1.png', frames: 17, w: 175, h: 64, frameMs: 16.67, at: 'self', orient: 'flip',
    event: 'VFX_SPAWN', eventIndex: 0, dx: 65, dy: 12.25, scale: 1 / 1.5,
    pivot: [0.5231, 0.9606],
  },
  'kl-s2-main2': {
    file: 'fx-kael-s2-main2.png', frames: 17, w: 139, h: 110, frameMs: 16.67, at: 'self', orient: 'flip',
    event: 'VFX_SPAWN', eventIndex: 1, dx: 65, dy: 27.25, scale: 1 / 1.5,
    pivot: [0.5778, 0.9799],
  },
  'kl-s2-impact1': {
    particles: ['sparks'],
    file: 'fx-kael-s2-impact1.png', frames: 16, w: 114, h: 92, frameMs: 16.67, at: 'target', orient: 'flip',
    on: 'impact', hitIndex: 0, dx: -12.5, dy: 27.25, scale: 1 / 1.5,
    pivot: [0.4499, 0.9763],
  },
  'kl-s2-impact2': {
    particles: [{ name: 'sparks', count: 18 }],
    file: 'fx-kael-s2-impact2.png', frames: 16, w: 121, h: 106, frameMs: 16.67, at: 'target', orient: 'flip',
    on: 'impact', hitIndex: 1, dx: -12.5, dy: 27.25, scale: 1 / 1.5,
    pivot: [0.481, 0.981],
  },
  // Draeven (tools/sprites/phantom_dominion.py). The rising mist loops once in 684 ms before Blood Debt takes over.
  'dr-s1-loop-lead': {
    file: 'fx-draeven-s1-loop.png', frames: 27, w: 222, h: 208, frameMs: 684/27, at: 'self', on: 'cast', attach: true,
    layer: 'under', pivot: [.5, 168/208], dy: 27.25, fitCells: 2.16,
  },
  'dr-s1-loop': {
    file: 'fx-draeven-s1-loop.png', frames: 27, w: 222, h: 208, frameMs: 684/27, at: 'self',
    layer: 'under', pivot: [.5, 168/208], dy: 27.25, fitCells: 2.16,
  },
  // Counter burst grows for six frames before the 160 ms retaliation hit.
  'dr-s1-eruption': {
    file: 'fx-draeven-s1-eruption.png', frames: 24, w: 302, h: 274, frameMs: 160/6, at: 'self',
    orient: 'flip', pivot: [.5, 209/274], dy: 27.25, fitCells: 2.86,
  },
  // Draeven S2 (draeven_s2_vfx.py). The original swirl crosses the caster until the swing.
  'dr-s2-charge': {
    file: 'fx-draeven-s2-charge.png', frames: 8, w: 260, h: 231, frameMs: 81.25, delayMs: 50, fadeOutMs: 220,
    at: 'self', on: 'cast', attach: true, orient: 'flip', pivot: [0.5, 0.8745], dy: 27.25, scale: 1 / 3,
  },
  // The painted wave holds its largest pose for three frames, one cell ahead on the damage lane.
  'dr-s2-wave': { onLane: true,
    file: 'fx-draeven-s2-wave.png', frames: 10, w: 362, h: 395, frameMs: 37.5, fadeOutMs: 200, at: 'self',
    event: 'VFX_SPAWN', attach: false, orient: 'flip', pivot: [0.058, 0.6101], dy: 27.25, scale: 1 / 3,
  },
  // Blood Dominion (draeven_ult_vfx.py). The aura builds for 400 ms and breathes until contact.
  'dr-ult-body': {
    file: 'fx-draeven-ult-body.png', frames: 22, w: 228, h: 275, frameMs: 50, fadeOutMs: 60, at: 'self',
    on: 'cast', attach: true, layer: 'under', pivot: [0.5, 0.8873], dy: 27.25, scale: 1 / 3,
  },
  // Align the coil with the held blade between charge and strike.
  'dr-ult-sword': {
    file: 'fx-draeven-ult-sword.png', frames: 8, w: 156, h: 88, frameMs: 37.5, delayMs: 50, fadeOutMs: 150, at: 'self',
    event: 'CHARGE_START', attach: true, orient: 'flip', pivot: [0.5, 0.5], dx: 2.5, dy: 27.25 - 91.5 * 1.25, scale: 1 / 3,
  },
  // The ground burst opens at full size at 1.10 s, centred on the two columns ahead.
  'dr-ult-impact': { onLane: true,
    file: 'fx-draeven-ult-impact.png', frames: 14, w: 446, h: 535, frameMs: 50, fadeOutMs: 100, at: 'self',
    attach: false, orient: 'flip', pivot: [0.5, 0.871], dx: 150, dy: 27.25, scale: 1 / 3,
  },
  // The painted loop follows the status from 600 ms after impact.
  'dr-ult-dominion': {
    file: 'fx-draeven-ult-dominion.png', frames: 8, w: 222, h: 283, frameMs: 100, delayMs: 600, at: 'self',
    layer: 'under', pivot: [0.5, 0.788], dy: 27.25, scale: 1 / 3,
  },
  // Kael Ashen Rupture (tools/sprites/kael_ult_charge.py). The back pass feeds the blade
  // from CHARGE_START until the first painted arc at STRIKE_START + 60 ms.
  'kl-ult-charge': {
    particles: ['ember-rise'],
    file: 'fx-kael-ult-charge.png', frames: 36, w: 304, h: 320, frameMs: 1000 / 60, at: 'self', orient: 'flip',
    event: 'CHARGE_START', layer: 'under', pivot: [0.5, 278 / 320], dy: 27.25, fitCells: 304 / 80, blend: 'add', attach: true,
  },
  // Two 225 ms circuits during the held pose (350–800 ms). Fade as the sword moves.
  'kl-ult-orbit': {
    file: 'fx-kael-ult-orbit.png', frames: 15, w: 244, h: 182, frameMs: 15, at: 'self', orient: 'flip',
    event: 'CHARGE_START', delayMs: 90, repeat: 2, fadeOutMs: 60, pivot: [0.5, 146 / 182], dy: 27.25,
    fitCells: 244 / 80, blend: 'add', attach: true,
  },
  // the X wave's launch: the S1 impact burst at the blade as it passes the front (VFX_SPAWN), under the X
  'kl-ult-slam': { onLane: true,
    particles: ['embers', 'debris', 'dust'],
    file: 'fx-kael-ult-slam.png', frames: 27, w: 170, h: 141, frameMs: 16.67, at: 'self', orient: 'flip', on: 'vfx',
    pivot: [0.472, 0.8996], dx: 65, dy: 27.25, scale: 1 / 1.25,
  },
  // slash 1 (user 2026-12-10: the first cut leaves a slash trail): the S1 ember arc, bigger, on the painted arc of
  // the cut (STRIKE_START #0 + 60 ms = the arc frame F18)
  'kl-ult-slash1': {
    particles: [{ name: 'embers', count: 14 }],
    file: 'fx-kael-s1-main.png', frames: 23, w: 138, h: 92, frameMs: 16.67, delayMs: 60, at: 'self', orient: 'flip',
    event: 'STRIKE_START', eventIndex: 0, pivot: [0.5768, 0.9792], dx: 55, dy: 27.25, scale: 1 / 1.1, blend: 'add',
  },
  // the old ground wave (no longer bound since the X wave; kept as a test fixture of a long travelling strip)
  'kl-ult-wave': { onLane: true,
    file: 'fx-kael-ult-wave.png', frames: 20, w: 446, h: 175, frameMs: 33.33, at: 'self', orient: 'flip', on: 'vfx',
    pivot: [0.1081, 0.9211], dx: 50, dy: 27.25, scale: 1 / 1.5,
  },
  // Ashen Rupture wave (tools/sprites/kael_ult_xwave.py). Its crossing travels 16 atlas px per
  // frame at 60 fps, starting half a cell ahead of Kael. The red edges use normal compositing.
  'kl-ult-xwave': { onLane: true,
    file: 'fx-kael-ult-xwave.png', frames: 32, w: 816, h: 280, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'vfx',
    attach: false, pivot: [120 / 816, 216 / 280], dy: 27.25, scale: 1 / 1.5,
  },
  'kl-ult-impact': {
    particles: ['sparks'],
    file: 'fx-kael-ult-impact.png', frames: 8, w: 156, h: 177, frameMs: 50, at: 'target', orient: 'flip', on: 'impact',
    perHit: 6, pivot: [0.5013, 0.5009], dx: -7.5, dy: -12.75, scale: 1 / 1.2,
  },
  // Winged silver shield behind the pose. The blue fire follows Brace Counter.
  'gr-s1-main': {
    file: 'fx-garrick-s1-brace.png', frames: 24, w: 184, h: 176, frameMs: 24, at: 'self', on: 'vfx',
    layer: 'under', pivot: [.5, 145 / 176], dy: 7, fitCells: 2.55, attach: true,
  },
  'gr-s1-aura': {
    file: 'fx-garrick-s1-guard.png', frames: 24, w: 176, h: 156, frameMs: 40, at: 'self', layer: 'under',
    pivot: [.5, 128 / 156], dy: 27.25, fitCells: 2, attach: true,
  },
  // Garrick S2 Hammerfall (tools/sprites/garrick_s2.py, 60 FPS): the Main VFX 20 px ahead of the hammer's ground contact
  // (+50 px in front of his feet — user: the swing + first burst read too close to him; F24 dust → swing arc → STONE BURST F31 → shock ring → fades F53, over him) · the Impact VFX
  // at the primary's feet (F31 → peak F33 → dust ring F52) · the shock = the impact at 55 % / 60 % on every other unit hit
  'gr-s2-main': { onLane: true,
    file: 'fx-garrick-s2-main.png', frames: 30, w: 141, h: 113, frameMs: 16.67, at: 'self', orient: 'flip', on: 'vfx',
    pivot: [0.4526, 0.8015], dx: 76.25, dy: 27.25, scale: 1 / 1.5,
  },
  'gr-s2-impact': {
    file: 'fx-garrick-s2-impact.png', frames: 22, w: 99, h: 131, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact',
    hitIndex: 0, pivot: [0.5089, 0.8149], dy: 27.25, scale: 1 / 1.5,
  },
  'gr-s2-shock': {
    particles: [{ name: 'dust', count: 12 }, { name: 'sparks', colors: [0xfff6d0, 0xffd76a, 0xe0a83a] }],
    file: 'fx-garrick-s2-shock.png', frames: 15, w: 55, h: 73, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact',
    hitIndex: 0, perHit: 6, exceptPrimary: true, pivot: [0.512, 0.8104], dy: 27.25, scale: 1 / 1.5,
  },
  // Hold the Gate: raise the iron keep, then launch four shields (garrick_bastion.cjs).
  'gr-ult-main': {
    file: 'fx-garrick-ult-fortress.png', frames: 54, w: 448, h: 326, frameMs: 28, at: 'self', on: 'vfx',
    layer: 'under', pivot: [.5, 284 / 326], dy: 27.25, fitCells: 5.85, attach: true,
  },
  'gr-ult-wave': {
    file: 'fx-garrick-ult-shock.png', frames: 36, w: 480, h: 202, frameMs: 28, at: 'self', on: 'impact',
    layer: 'under', pivot: [.5, 145 / 202], dy: 27.25, fitCells: 6.8, attach: false, onLane: false,
  },
  'gr-ult-aura': {
    file: 'fx-garrick-ult-bastion.png', frames: 40, w: 168, h: 146, frameMs: 36, at: 'self', layer: 'under',
    pivot: [.5, 118 / 146], dy: 27.25, fitCells: 1.5, attach: true,
  },
  'gr-ult-ward': {
    file: 'fx-garrick-ult-guardians.png', frames: 40, w: 160, h: 132, frameMs: 36, at: 'target', layer: 'over',
    pivot: [.5, 108 / 132], anchor: 'feet', fitCells: 1.1, attach: true,
  },
  // Lotus Prayer (tools/sprites/orchid_lotus.py). Smaller blossoms mark adjacent heals.
  'lx-s1-bloom': {
    file: 'fx-linxue-s1-bloom.png', frames: 35, w: 176, h: 188, frameMs: 16.67, at: 'target', orient: 'flip', on: 'vfx', layer: 'under',
    pivot: [.5, .82], dy: 27.25, attach: true, fitCells: 2.35,
  },
  'lx-s1-splash': {
    file: 'fx-linxue-s1-splash.png', frames: 24, w: 112, h: 124, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1, perHit: 8, exceptPrimary: true,
    pivot: [.5, .82], dy: 27.25, layer: 'under', attach: true, fitCells: 1.5,
  },
  // Spirit Mend. T020 water surge hands off to the phase-matched glass shell at T058.
  'lx-s2-main': {
    file: 'fx-linxue-s2-main.png', frames: 48, w: 180, h: 180, frameMs: 16.67, at: 'target', orient: 'flip', on: 'vfx', layer: 'under',
    pivot: [.5, 154 / 180], dy: 27.25, attach: true, fitCells: 2.14,
  },
  'lx-s2-guard': {
    file: 'fx-linxue-s2-guard.png', frames: 30, w: 180, h: 180, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2,
    pivot: [.5, 154 / 180], dy: 27.25, delayMs: 167, repeat: 7, fadeOutMs: 330, fitCells: 2.14,
  },
  // Returning Spring Rite. Charge at the caster, bloom at the formation centre, crane at the revive recipient.
  'lx-ult-charge': {
    file: 'fx-linxue-ult-charge.png', frames: 66, w: 244, h: 224, frameMs: 16.67, at: 'self', orient: 'flip', event: 'CHARGE_START', layer: 'under',
    pivot: [.5, 186 / 224], dy: 27.25, attach: true, fitCells: 3.18,
  },
  'lx-ult-main': {
    file: 'fx-linxue-ult-main.png', frames: 74, w: 416, h: 304, frameMs: 16.67, at: 'allies', orient: 'flip', on: 'vfx', layer: 'under',
    pivot: [.5, 243 / 304], dy: 27.25, fitCells: 5.66,
  },
  'lx-ult-revive': {
    file: 'fx-linxue-ult-revive.png', frames: 26, w: 200, h: 246, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2, perHit: 1, exceptPrimary: true,
    pivot: [.5, 208 / 246], dy: 27.25, layer: 'under', onLane: false, fitCells: 2.38,
  },
  'linxue-lotus': { file: 'fx-linxue-lotus.png', frames: 1, w: 22, h: 14, frameMs: 60, at: 'target', angle0: 0, scale: 1.3, noRotate: true, pixelated: true,
    muzzle: [30, -58.5] },
  // Mordrienne S1 Ashen Mark (tools/sprites/mordrienne_s1_vfx.py, baked at 2 × atlas px, pixelated). CastCharge: baked
  // along the clip's wand tip on a canvas anchored at her feet — grows f1 → f5 from 0.05 s to the release (0.30 s),
  // collapses in 75 ms
  'mo-s1-charge': {
    file: 'fx-mordrienne-s1-charge.png', frames: 13, w: 186, h: 226, frameMs: 25, delayMs: 50, at: 'self', on: 'cast',
    pivot: [0.0269, 0.9956], dy: 27.25, scale: 1 / 3, pixelated: true,
  },
  // Hex Bolt: f1 spawn orb at the wand tip (muzzle = release tip, atlas (203, 96)) → f6 full bolt, tip leading;
  // last frame = ash-rune dispersal at the target
  'mo-s1-bolt': {
    file: 'fx-mordrienne-s1-bolt.png', frames: 7, w: 248, h: 82, frameMs: 60, at: 'target', angle0: 0,
    scale: 1 / 2.6, pixelated: true, muzzle: [91.25, -38.5],
  },
  // Hex Mark on the target's upper body: appear (f1 → f5 burst → settle) then a breathing loop while the status lasts
  'mo-s1-mark-in': {
    file: 'fx-mordrienne-s1-mark-in.png', frames: 9, w: 88, h: 118, frameMs: 40, at: 'target',
    dy: -10.25, scale: 1 / 3, pixelated: true, attach: true,
  },
  'mo-s1-mark': {
    file: 'fx-mordrienne-s1-mark.png', frames: 4, w: 88, h: 118, frameMs: 100, delayMs: 360, at: 'target',
    dy: -10.25, scale: 1 / 3, pixelated: true, attach: true,
  },
  // Mordrienne S2 Cinderbind Hex (tools/sprites/mordrienne_s2_vfx.py, the artist's pixels unresampled, pixelated): all
  // three on the SAME ground point = the centre of the 2 × 2 hex area (groundArea SQUARE_2, at the feet line), pivot =
  // the hex-ring centre, ring ≈ 150 atlas px (1.9 cells) in every sheet. Spawn on STRIKE 1 (9 × 27.8 ms = ends at the
  // spin) → Loop from the spin (one cycle 8 × 77.5 ms = ends exactly at STRIKE 2, no damage) → Burst on STRIKE 2
  // (peak f3 = DAMAGE, full decay + fade; the ground hex is gone with it) — all on the ground layer, under the units
  'mo-s2-spawn': {
    file: 'fx-mordrienne-s2-spawn.png', frames: 9, w: 274, h: 336, frameMs: 27.78, at: 'target', groundArea: 'SQUARE_2',
    event: 'VFX_SPAWN', eventIndex: 0, orient: 'flip', pivot: [0.5, 0.723214], dy: 27.25, scale: 0.5, layer: 'under', attach: false,
    pixelated: true,
  },
  'mo-s2-loop': {
    file: 'fx-mordrienne-s2-loop.png', frames: 8, w: 286, h: 291, frameMs: 77.5, at: 'target', groundArea: 'SQUARE_2',
    event: 'CHARGE_START', orient: 'flip', pivot: [0.5, 0.67354], dy: 27.25, scale: 0.5, layer: 'under', attach: false, pixelated: true,
  },
  'mo-s2-burst': {
    file: 'fx-mordrienne-s2-burst.png', frames: 8, w: 384, h: 457, frameMs: 50, fadeOutMs: 150, at: 'target',
    groundArea: 'SQUARE_2', event: 'VFX_SPAWN', eventIndex: 1, orient: 'flip', pivot: [0.5, 0.85558], dy: 27.25, scale: 0.4,
    layer: 'under', attach: false, pixelated: true,
  },
  // S2 wand-tip strike flash (user 2026-10-27: green light on the wand tip, the skill's emerald): the S1 CastCharge
  // sigil f3 → f5 peak → collapse, 36 px, on each strike (VFX_SPAWN #0 / #1) at the strike pose's tip (atlas 181, 101)
  'mo-s2-tip1': {
    file: 'fx-mordrienne-s2-tip.png', frames: 7, w: 80, h: 104, frameMs: 35, fadeOutMs: 80, at: 'self',
    event: 'VFX_SPAWN', eventIndex: 0, dx: 63.75, dy: -40.25, scale: 1 / 3, blend: 'add', attach: true, pixelated: true,
  },
  'mo-s2-tip2': {
    file: 'fx-mordrienne-s2-tip.png', frames: 7, w: 80, h: 104, frameMs: 35, fadeOutMs: 80, at: 'self',
    event: 'VFX_SPAWN', eventIndex: 1, dx: 63.75, dy: -40.25, scale: 1 / 3, blend: 'add', attach: true, pixelated: true,
  },
  // Mordrienne Ult House of Ashes (tools/sprites/mordrienne_ult_vfx.py). MagicCircleDraw: on the circle she draws
  // (atlas 166, 107), f1 → f8 with the drawing, fades as she raises the wand · ChargeHold: at the raised wand tip
  // (atlas 136, 48), spins, grows f1 → f5 over 0.42 s, loops f5 → f6 → f5 → f4 over the hold, collapses at the
  // wand-down frame · revision #2: the circle 5 px further forward
  'mo-ult-circle': {
    file: 'fx-mordrienne-ult-circle.png', frames: 10, w: 126, h: 210, frameMs: 98, fadeOutMs: 120, at: 'self',
    event: 'CAST_START', dx: 51.25, dy: -32.75, scale: 1 / 3, attach: true, pixelated: true,
  },
  // Cast aura (user 2026-10-27, Mordrienne_ULT_CastAura_VFX.png): behind her from the moment the ult is pressed,
  // rises f1 → f4, loops f5 → f8 (cyclic cross-fade), fades f9 → f12 when the wand hits the ground (VFX_SPAWN) ·
  // pivot = ground-ring centre at her feet, ring 120 atlas px (1.5 cells)
  'mo-ult-aura': {
    file: 'fx-mordrienne-ult-aura.png', frames: 49, w: 310, h: 276, frameMs: 50, fadeOutMs: 80, at: 'self',
    event: 'CAST_START', pivot: [0.5, 0.851449], dy: 27.25, scale: 1 / 3, layer: 'under', attach: true, pixelated: true,
  },
  'mo-ult-charge': {
    file: 'fx-mordrienne-ult-charge.png', frames: 40, w: 154, h: 154, frameMs: 30, at: 'self',
    event: 'CHARGE_START', dx: 7.5, dy: -106.5, scale: 1 / 3, attach: true, pixelated: true,
  },
  // House of Ashes: the upright castle rises on activation and shares its ground pivot with the serpent loop and expiry.
  // The opening peaks as FIELD_STARTED fires. The loop waits for the remaining 250 ms of the opening, then circles six times.
  'mo-ult-burst': {
    file: 'fx-mordrienne-ult-burst.png', frames: 10, w: 260, h: 338, frameMs: 50, at: 'target', event: 'VFX_SPAWN',
    orient: 'flip', pivot: [0.5, 212 / 338], dy: 27.25, scale: 0.914286, layer: 'under', attach: false,
  },
  'mo-ult-field': {
    file: 'fx-mordrienne-ult-field.png', frames: 24, w: 260, h: 338, frameMs: 5750 / 144, delayMs: 250, at: 'target',
    pivot: [0.5, 212 / 338], dy: 27.25, scale: 0.914286, layer: 'under', attach: false,
  },
  'mo-ult-field-end': {
    file: 'fx-mordrienne-ult-field-end.png', frames: 8, w: 260, h: 338, frameMs: 90, fadeOutMs: 120, at: 'target',
    pivot: [0.5, 212 / 338], dy: 27.25, scale: 0.914286, layer: 'under', attach: false,
  },
  // Lucien Valthorne (tools/sprites/hearth_miracle.py). Staff tracks baked at 2 × atlas px → scale 1/3.
  // Staff-tracked strips (s1-cross, ult-staff, atk-glow) sit on a canvas anchored on his feet (pivot = root) and carry
  // the staff head of every clip frame, so they follow the staff while he moves it.
  'lu-s1-cross': {
    file: 'fx-lucien-s1-cross.png', frames: 27, w: 162, h: 280, frameMs: 45, at: 'self', on: 'cast',
    pivot: [62 / 162, 274 / 280], dy: 27.25, scale: 1 / 3, attach: true,
  },
  'lu-s1-heal': {
    file: 'fx-lucien-s1-heal.png', frames: 20, w: 206, h: 222, frameMs: 36, at: 'target',
    pivot: [0.5, 190 / 222], dy: 27.25, fitCells: 1.75, orient: 'flip', attach: true,
  },
  'lu-s1-gain': {
    file: 'fx-lucien-s1-gain.png', frames: 18, w: 206, h: 222, frameMs: 35, at: 'self',
    pivot: [0.5, 190 / 222], dy: 27.25, fitCells: 1.62, layer: 'under', attach: true,
  },
  // round 8 (tools/sprites/hd/): Blender models
  'ar8-ult-oath-back': { file: 'fx-aren-ult-oath-back.png', frames: 20, w: 400, h: 465, frameMs: 1000 / 24,
    pivot: [0.5, 0.86882], scale: 4 / 9, at: 'self', event: 'CHARGE_START', dx: -18.75, dy: 27.5, attach: true, bakedBloom: true, layer: 'under' },
  'ar8-ult-oath-front': { file: 'fx-aren-ult-oath-front.png', frames: 20, w: 323, h: 451, frameMs: 1000 / 24,
    pivot: [0.51084, 0.85144], scale: 4 / 9, at: 'self', event: 'CHARGE_START', dx: -18.75, dy: 27.5, attach: true, bakedBloom: true },
  'ar8-ult-cut1': { file: 'fx-aren-ult-cuts.png', frames: 14, w: 343, h: 332, frameMs: 2300 / 70,
    pivot: [0.5, 0.50452], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, perHit: 1, dy: -22, attach: false, from: 0, stripFrames: 70, bakedBloom: true },
  'ar8-ult-cut2': { file: 'fx-aren-ult-cuts.png', frames: 14, w: 343, h: 332, frameMs: 2300 / 70,
    pivot: [0.5, 0.50452], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1, perHit: 1, dy: -22, attach: false, from: 14, stripFrames: 70, bakedBloom: true },
  'ar8-ult-cut3': { file: 'fx-aren-ult-cuts.png', frames: 14, w: 343, h: 332, frameMs: 2300 / 70,
    pivot: [0.5, 0.50452], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2, perHit: 1, dy: -22, attach: false, from: 28, stripFrames: 70, bakedBloom: true },
  'ar8-ult-cut4': { file: 'fx-aren-ult-cuts.png', frames: 14, w: 343, h: 332, frameMs: 2300 / 70,
    pivot: [0.5, 0.50452], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 3, perHit: 1, dy: -22, attach: false, from: 42, stripFrames: 70, bakedBloom: true },
  'ar8-ult-cut5': { file: 'fx-aren-ult-cuts.png', frames: 14, w: 343, h: 332, frameMs: 2300 / 70,
    pivot: [0.5, 0.50452], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4, perHit: 1, dy: -22, attach: false, from: 56, stripFrames: 70, bakedBloom: true },
  'ar8-ult-judgement-back': { file: 'fx-aren-ult-judgement-back.png', frames: 23, w: 402, h: 427, frameMs: 42.029,
    pivot: [0.49627, 0.83372], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4, perHit: 1, dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'ar8-ult-judgement-front': { file: 'fx-aren-ult-judgement-front.png', frames: 23, w: 422, h: 431, frameMs: 42.029,
    pivot: [0.49645, 0.83527], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4, perHit: 1, dy: 27.25, attach: false, bakedBloom: true },
  'ar8-ult-vanish': { file: 'fx-aren-ult-blink.png', frames: 10, w: 119, h: 247, frameMs: 1000 / 30,
    pivot: [0.5, 0.84211], scale: 4 / 9, at: 'self', event: 'VANISH_START', dx: -18.75, dy: 27.5, attach: false, bakedBloom: true },
  'ar8-ult-arrive': { file: 'fx-aren-ult-blink.png', frames: 10, w: 119, h: 247, frameMs: 1000 / 30,
    pivot: [0.5, 0.84211], scale: 4 / 9, at: 'self', event: 'REAPPEAR_START', dx: -18.75, dy: 27.5, attach: false, bakedBloom: true },
  'ar8-ult-return': { file: 'fx-aren-ult-blink.png', frames: 10, w: 119, h: 247, frameMs: 1000 / 30,
    pivot: [0.5, 0.84211], scale: 4 / 9, at: 'self', event: 'RECOVERY_START', dx: -18.75, dy: 27.5, attach: false, bakedBloom: true },
  'yz8-s1-call-back': { file: 'fx-yuezheng-s1-call-back.png', frames: 28, w: 510, h: 309, frameMs: 1000 / 24,
    pivot: [0.49951, 0.77994], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'yz8-s1-call-front': { file: 'fx-yuezheng-s1-call-front.png', frames: 28, w: 376, h: 271, frameMs: 1000 / 24,
    pivot: [0.51263, 0.89299], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', dy: 27.25, attach: true, bakedBloom: true },
  'yz8-s1-guard-back': { file: 'fx-yuezheng-s1-guard-back.png', frames: 32, w: 420, h: 244, frameMs: 1000 / 20,
    pivot: [0.53095, 0.95082], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, hiddenBy: 'yz-ult-field-back', bakedBloom: true, layer: 'under' },
  'yz8-s1-guard-front': { file: 'fx-yuezheng-s1-guard-front.png', frames: 32, w: 212, h: 111, frameMs: 1000 / 20,
    pivot: [0.49528, 0.7027], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, hiddenBy: 'yz-ult-field-back', bakedBloom: true, pair: 'yz8-s1-guard-back' },
  'lx8-s1-lamp': { file: 'fx-linxue-s1-lamp.png', frames: 20, w: 251, h: 251, frameMs: 1000 / 30,
    pivot: [0.40637, 0.91235], scale: 4 / 9, at: 'self', orient: 'flip', on: 'cast', dy: 27.25, attach: true, bakedBloom: true },
  'lx8-s1-school-back': { file: 'fx-linxue-s1-school-back.png', frames: 36, w: 240, h: 291, frameMs: 1000 / 30,
    pivot: [0.49792, 0.84021], scale: 4 / 9, at: 'target', orient: 'flip', on: 'vfx', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'lx8-s1-school-front': { file: 'fx-linxue-s1-school-front.png', frames: 36, w: 305, h: 330, frameMs: 1000 / 30,
    pivot: [0.5, 0.89545], scale: 4 / 9, at: 'target', orient: 'flip', on: 'vfx', dy: 27.25, attach: true, bakedBloom: true },
  'lx8-s1-ripple-back': { file: 'fx-linxue-s1-ripple-back.png', frames: 23, w: 144, h: 178, frameMs: 1000 / 30,
    pivot: [0.5, 0.85393], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1, perHit: 8, exceptPrimary: true, dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'lx8-s1-ripple-front': { file: 'fx-linxue-s1-ripple-front.png', frames: 23, w: 181, h: 183, frameMs: 1000 / 30,
    pivot: [0.50276, 0.91803], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1, perHit: 8, exceptPrimary: true, dy: 27.25, attach: true, bakedBloom: true },
  'mf8-ult-gather': { file: 'fx-mirelle-ult-gather.png', frames: 30, w: 296, h: 337, frameMs: 42.222,
    pivot: [0.45608, 0.90504], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true },
  'mf8-ult-rise-back': { file: 'fx-mirelle-ult-rise-back.png', frames: 19, w: 417, h: 376, frameMs: 800 / 19,
    pivot: [0.5006, 0.80186], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'mf8-ult-rise-front': { file: 'fx-mirelle-ult-rise-front.png', frames: 19, w: 416, h: 368, frameMs: 800 / 19,
    pivot: [0.4994, 0.79212], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'mf8-ult-rise-back' },
  'mf8-ult-hold-back': { file: 'fx-mirelle-ult-hold-back.png', frames: 40, w: 417, h: 352, frameMs: 2400 / 40,
    pivot: [0.5006, 0.83097], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'mf8-ult-hold-front': { file: 'fx-mirelle-ult-hold-front.png', frames: 40, w: 416, h: 364, frameMs: 2400 / 40,
    pivot: [0.4994, 0.80082], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'mf8-ult-hold-back' },
  'mf8-ult-shatter-back': { file: 'fx-mirelle-ult-shatter-back.png', frames: 21, w: 415, h: 376, frameMs: 41.27,
    pivot: [0.50301, 0.80452], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'mf8-ult-shatter-front': { file: 'fx-mirelle-ult-shatter-front.png', frames: 21, w: 415, h: 360, frameMs: 41.27,
    pivot: [0.49819, 0.78194], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'mf8-ult-shatter-back' },
  'hn8-ult-gather': { file: 'fx-han-ult-gather.png', frames: 19, w: 462, h: 373, frameMs: 800 / 19,
    pivot: [0.49784, 0.7882], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.5, attach: true, bakedBloom: true, layer: 'under' },
  'hn8-ult-peaks-back': { file: 'fx-han-ult-peaks-back.png', frames: 38, w: 504, h: 337, frameMs: 1600 / 38,
    pivot: [0.49504, 0.88279], scale: 8 / 15, at: 'self', orient: 'flip', event: 'SKILL_ACTIVATE', dy: 27.5, attach: false, bakedBloom: true, layer: 'under' },
  'hn8-ult-peaks-front': { file: 'fx-han-ult-peaks-front.png', frames: 38, w: 525, h: 235, frameMs: 1600 / 38,
    pivot: [0.5, 0.71277], scale: 8 / 15, at: 'self', orient: 'flip', event: 'SKILL_ACTIVATE', dy: 27.5, attach: false, bakedBloom: true },
  'hn8-ult-ward-back': { file: 'fx-han-ult-ward-back.png', frames: 32, w: 282, h: 103, frameMs: 2400 / 32,
    pivot: [0.5, 0.85437], scale: 4 / 9, at: 'self', delayMs: 1200, dy: 27.5, attach: true, bakedBloom: true, layer: 'under' },
  'hn8-ult-ward-front': { file: 'fx-han-ult-ward-front.png', frames: 32, w: 282, h: 67, frameMs: 2400 / 32,
    pivot: [0.5, 0.26866], scale: 4 / 9, at: 'self', delayMs: 1200, dy: 27.5, attach: true, bakedBloom: true, pair: 'hn8-ult-ward-back' },
  'fe8-ult-phoenix-back': { file: 'fx-fei-ult-phoenix-back.png', frames: 36, w: 450, h: 377, frameMs: 1000 / 24,
    pivot: [0.54667, 0.89125], scale: 8 / 15, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.5, attach: true, bakedBloom: true, layer: 'under' },
  'fe8-ult-phoenix-front': { file: 'fx-fei-ult-phoenix-front.png', frames: 36, w: 415, h: 362, frameMs: 1000 / 24,
    pivot: [0.49639, 0.85635], scale: 8 / 15, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.5, attach: true, bakedBloom: true },
  'fe8-ult-arrow-a': { file: 'fx-fei-ult-plume.png', frames: 8, w: 253, h: 76, frameMs: 50,
    pivot: [0.8664, 0.48947], scale: 0.5128, at: 'target', angle0: 0, flightArc: -0.7, muzzleFacing: 'caster', muzzle: [35, -20.75], bakedBloom: true },
  'fe8-ult-arrow-b': { file: 'fx-fei-ult-plume.png', frames: 8, w: 253, h: 76, frameMs: 50,
    pivot: [0.8664, 0.48947], scale: 0.5128, at: 'target', angle0: 0, flightArc: -0.35, muzzleFacing: 'caster', muzzle: [35, -20.75], bakedBloom: true },
  'fe8-ult-arrow-c': { file: 'fx-fei-ult-plume.png', frames: 8, w: 253, h: 76, frameMs: 50,
    pivot: [0.8664, 0.48947], scale: 0.5128, at: 'target', angle0: 0, flightArc: 0, muzzleFacing: 'caster', muzzle: [35, -20.75], bakedBloom: true },
  'fe8-ult-arrow-d': { file: 'fx-fei-ult-plume.png', frames: 8, w: 253, h: 76, frameMs: 50,
    pivot: [0.8664, 0.48947], scale: 0.5128, at: 'target', angle0: 0, flightArc: 0.35, muzzleFacing: 'caster', muzzle: [35, -20.75], bakedBloom: true },
  'fe8-ult-arrow-e': { file: 'fx-fei-ult-plume.png', frames: 8, w: 253, h: 76, frameMs: 50,
    pivot: [0.8664, 0.48947], scale: 0.5128, at: 'target', angle0: 0, flightArc: 0.7, muzzleFacing: 'caster', muzzle: [35, -20.75], bakedBloom: true },
  'fe8-ult-bloom': { file: 'fx-fei-ult-bloom.png', frames: 14, w: 306, h: 281, frameMs: 1000 / 30,
    pivot: [0.40523, 0.49822], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 1, dy: -22, attach: false, bakedBloom: true },
  'kl8-ult-oath-back': { file: 'fx-kael-ult-oath-back.png', frames: 21, w: 414, h: 473, frameMs: 1000 / 30,
    pivot: [0.51208, 0.89429], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'kl8-ult-oath-front': { file: 'fx-kael-ult-oath-front.png', frames: 21, w: 374, h: 512, frameMs: 1000 / 30,
    pivot: [0.51337, 0.89062], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true },
  'kl8-ult-sweep': { file: 'fx-kael-ult-sweep.png', frames: 14, w: 454, h: 328, frameMs: 1000 / 40,
    pivot: [0.37665, 0.75305], scale: 4 / 9, at: 'self', orient: 'flip', event: 'STRIKE_START', eventIndex: 0, dy: 27.25, attach: false, bakedBloom: true },
  'kl8-ult-cross-back': { file: 'fx-kael-ult-cross-back.png', frames: 40, w: 611, h: 103, frameMs: 1000 / 40,
    pivot: [0.10065, 0.63107], scale: 8 / 15, at: 'self', orient: 'flip', on: 'vfx', onLane: true, dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'kl8-ult-cross-front': { file: 'fx-kael-ult-cross-front.png', frames: 40, w: 612, h: 342, frameMs: 1000 / 40,
    pivot: [0.09886, 0.79825], scale: 8 / 15, at: 'self', orient: 'flip', on: 'vfx', onLane: true, dy: 27.25, attach: false, bakedBloom: true },
  'kl8-ult-crush': { file: 'fx-kael-ult-crush.png', frames: 15, w: 325, h: 297, frameMs: 1000 / 30,
    pivot: [0.44923, 0.52189], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 6, dy: -22, attach: false, bakedBloom: true },
  'tx8-ult-halo-back': { file: 'fx-tangxun-ult-halo-back.png', frames: 31, w: 406, h: 351, frameMs: 1000 / 30,
    pivot: [0.46429, 0.80057], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'tx8-ult-halo-front': { file: 'fx-tangxun-ult-halo-front.png', frames: 31, w: 398, h: 299, frameMs: 1000 / 30,
    pivot: [0.47864, 0.89298], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true },
  'tx8-ult-tempest-back': { file: 'fx-tangxun-ult-tempest-back.png', frames: 54, w: 398, h: 358, frameMs: 1000 / 30,
    pivot: [0.54962, 0.85475], scale: 8 / 15, at: 'target', orient: 'flip', on: 'vfx', onLane: true, dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'tx8-ult-tempest-front': { file: 'fx-tangxun-ult-tempest-front.png', frames: 54, w: 391, h: 335, frameMs: 1000 / 30,
    pivot: [0.55946, 0.80896], scale: 8 / 15, at: 'target', orient: 'flip', on: 'vfx', onLane: true, dy: 27.25, attach: false, bakedBloom: true },
  'tx8-ult-cut1': { file: 'fx-tangxun-ult-cuts.png', frames: 7, w: 207, h: 208, frameMs: 1000 / 35,
    pivot: [0.50483, 0.48798], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0, dy: -22, attach: false, from: 0, stripFrames: 28, bakedBloom: true },
  'tx8-ult-cut2': { file: 'fx-tangxun-ult-cuts.png', frames: 7, w: 207, h: 208, frameMs: 1000 / 35,
    pivot: [0.50483, 0.48798], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1, dy: -22, attach: false, from: 7, stripFrames: 28, bakedBloom: true },
  'tx8-ult-cut3': { file: 'fx-tangxun-ult-cuts.png', frames: 7, w: 207, h: 208, frameMs: 1000 / 35,
    pivot: [0.50483, 0.48798], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2, dy: -22, attach: false, from: 14, stripFrames: 28, bakedBloom: true },
  'tx8-ult-cut4': { file: 'fx-tangxun-ult-cuts.png', frames: 7, w: 207, h: 208, frameMs: 1000 / 35,
    pivot: [0.50483, 0.48798], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 3, dy: -22, attach: false, from: 21, stripFrames: 28, bakedBloom: true },
  'tx8-ult-snare-back': { file: 'fx-tangxun-ult-snare-back.png', frames: 22, w: 479, h: 399, frameMs: 900 / 22,
    pivot: [0.4953, 0.71679], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4, onLane: true, dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'tx8-ult-snare-front': { file: 'fx-tangxun-ult-snare-front.png', frames: 22, w: 483, h: 381, frameMs: 900 / 22,
    pivot: [0.49948, 0.70866], scale: 8 / 15, at: 'target', orient: 'flip', on: 'impact', hitIndex: 4, onLane: true, dy: 27.25, attach: false, bakedBloom: true },
  // round 9 (tools/sprites/hd/): Blender solids in drawn light
  'el9-ult-gather': { file: 'fx-elira-ult-gather.png', frames: 17, w: 281, h: 435, frameMs: 700 / 17, pivot: [0.49822, 0.82759], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'el9-ult-rise-back': { file: 'fx-elira-ult-rise-back.png', frames: 19, w: 606, h: 423, frameMs: 800 / 19, pivot: [0.5, 0.71395], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'el9-ult-rise-front': { file: 'fx-elira-ult-rise-front.png', frames: 19, w: 590, h: 488, frameMs: 800 / 19, pivot: [0.50169, 0.7541], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'el9-ult-rise-back' },
  'el9-ult-hold-back': { file: 'fx-elira-ult-hold-back.png', frames: 36, w: 595, h: 404, frameMs: 2600 / 36, pivot: [0.50084, 0.7401], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'el9-ult-hold-front': { file: 'fx-elira-ult-hold-front.png', frames: 36, w: 595, h: 487, frameMs: 2600 / 36, pivot: [0.49916, 0.75359], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'el9-ult-hold-back' },
  'el9-ult-leave-back': { file: 'fx-elira-ult-leave-back.png', frames: 19, w: 620, h: 463, frameMs: 800 / 19, pivot: [0.5, 0.77322], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'el9-ult-leave-front': { file: 'fx-elira-ult-leave-front.png', frames: 19, w: 620, h: 505, frameMs: 800 / 19, pivot: [0.5, 0.75248], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'el9-ult-leave-back' },
  'mo9-ult-conjure-back': { file: 'fx-mordrienne-ult-conjure-back.png', frames: 65, w: 417, h: 245, frameMs: 2700 / 65, pivot: [0.31415, 0.8], scale: 8 / 15, at: 'self', orient: 'flip', event: 'CAST_START', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'mo9-ult-conjure-front': { file: 'fx-mordrienne-ult-conjure-front.png', frames: 65, w: 408, h: 320, frameMs: 2700 / 65, pivot: [0.29167, 0.825], scale: 8 / 15, at: 'self', orient: 'flip', event: 'CAST_START', dy: 27.25, attach: true, bakedBloom: true },
  'mo9-ult-rise-back': { file: 'fx-mordrienne-ult-rise-back.png', frames: 20, w: 411, h: 404, frameMs: 850 / 20, pivot: [0.49939, 0.86015], scale: 8 / 15, at: 'target', event: 'VFX_SPAWN', orient: 'flip', onLane: true, dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'mo9-ult-rise-front': { file: 'fx-mordrienne-ult-rise-front.png', frames: 20, w: 412, h: 427, frameMs: 850 / 20, pivot: [0.50061, 0.80913], scale: 8 / 15, at: 'target', event: 'VFX_SPAWN', orient: 'flip', onLane: true, dy: 27.25, attach: false, bakedBloom: true },
  'mo9-ult-hold-back': { file: 'fx-mordrienne-ult-hold-back.png', frames: 45, w: 412, h: 403, frameMs: 2700 / 45, pivot: [0.50061, 0.86228], scale: 8 / 15, delayMs: 600, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'mo9-ult-hold-front': { file: 'fx-mordrienne-ult-hold-front.png', frames: 45, w: 311, h: 417, frameMs: 2700 / 45, pivot: [0.51206, 0.83333], scale: 8 / 15, delayMs: 600, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'mo9-ult-hold-back' },
  'mo9-ult-fall-back': { file: 'fx-mordrienne-ult-fall-back.png', frames: 21, w: 380, h: 438, frameMs: 41.27, pivot: [0.46118, 0.79338], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, layer: 'under' },
  'mo9-ult-fall-front': { file: 'fx-mordrienne-ult-fall-front.png', frames: 21, w: 303, h: 438, frameMs: 41.27, pivot: [0.49917, 0.79338], scale: 8 / 15, at: 'target', dy: 27.25, attach: false, bakedBloom: true, pair: 'mo9-ult-fall-back' },
  'vn9-ult-surge-back': { file: 'fx-vaelric-ult-surge-back.png', frames: 34, w: 425, h: 274, frameMs: 1120 / 34, pivot: [0.49882, 0.80657], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'vn9-ult-surge-front': { file: 'fx-vaelric-ult-surge-front.png', frames: 34, w: 422, h: 391, frameMs: 1120 / 34, pivot: [0.49763, 0.8133], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, bakedBloom: true },
  'vn9-ult-eclipse-back': { file: 'fx-vaelric-ult-eclipse-back.png', frames: 48, w: 590, h: 457, frameMs: 2010 / 48, pivot: [0.5, 0.78337], scale: 8 / 15, at: 'target', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'vn9-ult-eclipse-front': { file: 'fx-vaelric-ult-eclipse-front.png', frames: 48, w: 674, h: 499, frameMs: 2010 / 48, pivot: [0.5, 0.71142], scale: 8 / 15, at: 'target', dy: 27.25, attach: true, bakedBloom: true },
  'vn9-ult-burial-back': { file: 'fx-vaelric-ult-burial-back.png', frames: 42, w: 607, h: 479, frameMs: 1000 / 30, pivot: [0.49918, 0.74739], scale: 8 / 15, at: 'target', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'vn9-ult-burial-front': { file: 'fx-vaelric-ult-burial-front.png', frames: 42, w: 685, h: 514, frameMs: 1000 / 30, pivot: [0.50073, 0.71012], scale: 8 / 15, at: 'target', dy: 27.25, attach: true, bakedBloom: true },
  'lx9-ult-gather-back': { file: 'fx-linxue-ult-gather-back.png', frames: 29, w: 297, h: 246, frameMs: 1200 / 29, pivot: [0.50842, 0.78455], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true, layer: 'under' },
  'lx9-ult-gather-front': { file: 'fx-linxue-ult-gather-front.png', frames: 29, w: 279, h: 391, frameMs: 1200 / 29, pivot: [0.48387, 0.84143], scale: 4 / 9, at: 'self', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true },
  'lx9-ult-spring-back': { file: 'fx-linxue-ult-spring-back.png', frames: 50, w: 561, h: 464, frameMs: 41.333, pivot: [0.49955, 0.78448], scale: 8 / 15, at: 'allies', orient: 'flip', on: 'vfx', dy: 27.25, bakedBloom: true, layer: 'under' },
  'lx9-ult-spring-front': { file: 'fx-linxue-ult-spring-front.png', frames: 50, w: 554, h: 458, frameMs: 41.333, pivot: [0.50045, 0.80131], scale: 8 / 15, at: 'allies', orient: 'flip', on: 'vfx', dy: 27.25, bakedBloom: true },
  'lx9-ult-wake-back': { file: 'fx-linxue-ult-wake-back.png', frames: 23, w: 257, h: 394, frameMs: 42.029, pivot: [0.5, 0.83503], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2, perHit: 1, exceptPrimary: true, onLane: false, dy: 27.25, bakedBloom: true, layer: 'under' },
  'lx9-ult-wake-front': { file: 'fx-linxue-ult-wake-front.png', frames: 23, w: 253, h: 321, frameMs: 42.029, pivot: [0.5, 0.86293], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', hitIndex: 2, perHit: 1, exceptPrimary: true, onLane: false, dy: 27.25, bakedBloom: true },
  'bl9-ult-charge-back': { file: 'fx-bailong-ult-charge9-back.png', frames: 60, w: 398, h: 336, frameMs: 1750 / 60, pivot: [0.50126, 0.85417], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 0, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true, layer: 'under' },
  'bl9-ult-charge-front': { file: 'fx-bailong-ult-charge9-front.png', frames: 60, w: 505, h: 339, frameMs: 1750 / 60, pivot: [0.42079, 0.74926], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 0, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true },
  'bl9-ult-breath-back': { file: 'fx-bailong-ult-breath9-back.png', frames: 16, w: 404, h: 326, frameMs: 1000 / 40, pivot: [0.53589, 0.8681], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 1750, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true, layer: 'under' },
  'bl9-ult-breath-front': { file: 'fx-bailong-ult-breath9-front.png', frames: 16, w: 559, h: 309, frameMs: 1000 / 40, pivot: [0.38551, 0.72168], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 1750, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true },
  'bl9-ult-climb-back': { file: 'fx-bailong-ult-climb9-back.png', frames: 28, w: 365, h: 373, frameMs: 1000 / 40, pivot: [0.58219, 0.97587], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 2150, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true, layer: 'under' },
  'bl9-ult-climb-front': { file: 'fx-bailong-ult-climb9-front.png', frames: 28, w: 361, h: 435, frameMs: 1000 / 40, pivot: [0.5554, 0.97241], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 2150, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true },
  'bl9-ult-slam-back': { file: 'fx-bailong-ult-slam9-back.png', frames: 30, w: 653, h: 520, frameMs: 1000 / 30, pivot: [0.39127, 0.81731], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 2850, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true, layer: 'under' },
  'bl9-ult-slam-front': { file: 'fx-bailong-ult-slam9-front.png', frames: 30, w: 700, h: 494, frameMs: 1000 / 30, pivot: [0.41071, 0.79555], scale: 8 / 15, at: 'self', orient: 'flip', on: 'cast', delayMs: 2850, anchor: 'feet', attach: true, syncFrames: true, bakedBloom: true },
  'hn9-atk-sweep-back': { file: 'fx-han-atk-sweep-back.png', frames: 22, w: 303, h: 151, frameMs: 1000 / 40, pivot: [0.52475, 0.92053], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 200, dy: 27.5, attach: true, bakedBloom: true, layer: 'under' },
  'hn9-atk-sweep-front': { file: 'fx-han-atk-sweep-front.png', frames: 22, w: 376, h: 200, frameMs: 1000 / 40, pivot: [0.41223, 0.77], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 200, dy: 27.5, attach: true, bakedBloom: true },
  'mf9-atk-flick': { file: 'fx-mirelle-atk-flick.png', frames: 16, w: 122, h: 92, frameMs: 1000 / 40, pivot: [0.4918, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 140, dx: 35, dy: -44.75, attach: true, bakedBloom: true },
  'mf9-atk-shard': { file: 'fx-mirelle-atk-shard.png', frames: 8, w: 304, h: 62, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [35, -44.75], hitFx: 'mf9-atk-chip', bakedBloom: true },
  'mf9-atk-chip': { file: 'fx-mirelle-atk-chip.png', frames: 14, w: 206, h: 174, frameMs: 1000 / 40, pivot: [0.46117, 0.44253], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'sw9-atk-loose': { file: 'fx-sylvara-atk-loose.png', frames: 11, w: 143, h: 107, frameMs: 1000 / 40, pivot: [0.34266, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 320, dx: 35, dy: -39.75, attach: true, bakedBloom: true },
  'sw9-atk-shaft': { file: 'fx-sylvara-atk-shaft.png', frames: 8, w: 334, h: 60, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [35, -39.75], hitFx: 'sw9-atk-pluck', bakedBloom: true },
  'sw9-atk-pluck': { file: 'fx-sylvara-atk-pluck.png', frames: 16, w: 221, h: 172, frameMs: 1000 / 40, pivot: [0.41176, 0.48256], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  // round 15 (tools/sprites/hd/basicmelee.py, basicshot.py): the basic attacks of eighteen heroes. Melee: one stroke on the way of the weapon, delayMs = its start in
  // the clip. Ranged: what leaves the hand, the shot, what it does at the target
  'bl15-atk-tide': { file: 'fx-bailong-atk-tide.png', frames: 13, w: 269, h: 150, frameMs: 1000 / 40, pivot: [0.09294, 1], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 130, dy: 27.5, attach: true, bakedBloom: true },
  'yz15-atk-breath': { file: 'fx-yuezheng-atk-breath.png', frames: 14, w: 241, h: 170, frameMs: 1000 / 40, pivot: [0.07884, 0.91176], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 110, dy: 27.5, attach: true, bakedBloom: true },
  'my15-atk-orchid': { file: 'fx-moye-atk-orchid.png', frames: 15, w: 261, h: 181, frameMs: 1000 / 40, pivot: [0.37165, 0.97238], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 120, dy: 27.5, attach: true, bakedBloom: true },
  'gr15-atk-toll': { file: 'fx-garrick-atk-toll.png', frames: 15, w: 301, h: 217, frameMs: 1000 / 40, pivot: [0.28904, 0.8894], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 250, dy: 27.5, attach: true, bakedBloom: true },
  'kl15-atk-cinder': { file: 'fx-kael-atk-cinder.png', frames: 14, w: 245, h: 212, frameMs: 1000 / 40, pivot: [0.22041, 0.83962], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 140, dy: 27.5, attach: true, bakedBloom: true },
  'vn15-atk-ink': { file: 'fx-vaelric-atk-ink.png', frames: 14, w: 260, h: 179, frameMs: 1000 / 40, pivot: [0.31154, 0.82123], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 235, dy: 27.5, attach: true, bakedBloom: true },
  'dr15-atk-spill': { file: 'fx-draeven-atk-spill.png', frames: 15, w: 277, h: 226, frameMs: 1000 / 40, pivot: [0.23827, 0.82743], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 255, dy: 27.5, attach: true, bakedBloom: true },
  'ar15-atk-gilt': { file: 'fx-aren-atk-gilt.png', frames: 14, w: 254, h: 198, frameMs: 1000 / 40, pivot: [0.22441, 0.89899], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 160, dy: 27.5, attach: true, bakedBloom: true },
  'rv15-atk-chop': { file: 'fx-raven-atk-chop.png', frames: 17, w: 273, h: 222, frameMs: 1000 / 40, pivot: [0.21612, 0.82432], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 270, dy: 27.5, attach: true, bakedBloom: true },
  'sy15-atk-loose': { file: 'fx-sylas-atk-loose.png', frames: 10, w: 132, h: 92, frameMs: 1000 / 40, pivot: [0.37121, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 225, dx: 53.75, dy: -50.25, attach: true, bakedBloom: true },
  'sy15-atk-bolt': { file: 'fx-sylas-atk-bolt.png', frames: 8, w: 232, h: 44, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [53.75, -42.25], hitFx: 'sy15-atk-shard', bakedBloom: true },
  'sy15-atk-shard': { file: 'fx-sylas-atk-shard.png', frames: 13, w: 188, h: 153, frameMs: 1000 / 40, pivot: [0.43617, 0.40523], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'mo15-atk-flick': { file: 'fx-mordrienne-atk-flick.png', frames: 10, w: 108, h: 84, frameMs: 1000 / 40, pivot: [0.4537, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 220, dx: 91.25, dy: -46.5, attach: true, bakedBloom: true },
  'mo15-atk-ember': { file: 'fx-mordrienne-atk-ember.png', frames: 8, w: 222, h: 60, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [91.25, -38.5], hitFx: 'mo15-atk-hexed', bakedBloom: true },
  'mo15-atk-hexed': { file: 'fx-mordrienne-atk-hexed.png', frames: 14, w: 185, h: 147, frameMs: 1000 / 40, pivot: [0.48649, 0.5102], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'lu15-atk-crown': { file: 'fx-lucien-atk-crown.png', frames: 16, w: 118, h: 98, frameMs: 1000 / 40, pivot: [0.5, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 120, dx: 13.75, dy: -67.75, attach: true, bakedBloom: true },
  'lu15-atk-bead': { file: 'fx-lucien-atk-bead.png', frames: 8, w: 218, h: 60, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [13.75, -59.75], hitFx: 'lu15-atk-cross', bakedBloom: true },
  'lu15-atk-cross': { file: 'fx-lucien-atk-cross.png', frames: 14, w: 180, h: 157, frameMs: 1000 / 40, pivot: [0.48889, 0.50318], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'el15-atk-kindle': { file: 'fx-elira-atk-kindle.png', frames: 11, w: 130, h: 117, frameMs: 1000 / 40, pivot: [0.5, 0.49573], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 260, dx: 48.75, dy: -69, attach: true, bakedBloom: true },
  'el15-atk-star': { file: 'fx-elira-atk-star.png', frames: 8, w: 214, h: 68, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [48.75, -61], hitFx: 'el15-atk-dawn', bakedBloom: true },
  'el15-atk-dawn': { file: 'fx-elira-atk-dawn.png', frames: 14, w: 204, h: 178, frameMs: 1000 / 40, pivot: [0.5, 0.51685], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'tx15-atk-sleeve': { file: 'fx-tangxun-atk-sleeve.png', frames: 10, w: 142, h: 82, frameMs: 1000 / 40, pivot: [0.33099, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 202, dx: 42.5, dy: -51.5, attach: true, bakedBloom: true },
  'tx15-atk-knife': { file: 'fx-tangxun-atk-knife.png', frames: 8, w: 228, h: 48, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [42.5, -43.5], hitFx: 'tx15-atk-gust', bakedBloom: true },
  'tx15-atk-gust': { file: 'fx-tangxun-atk-gust.png', frames: 14, w: 186, h: 117, frameMs: 1000 / 40, pivot: [0.3871, 0.48718], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'lx15-atk-dew': { file: 'fx-linxue-atk-dew.png', frames: 10, w: 118, h: 81, frameMs: 1000 / 40, pivot: [0.45763, 0.50617], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 192, dx: 34.38, dy: -65.25, attach: true, bakedBloom: true },
  'lx15-atk-bud': { file: 'fx-linxue-atk-bud.png', frames: 8, w: 192, h: 42, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [34.38, -57.25], hitFx: 'lx15-atk-bloom', bakedBloom: true },
  'lx15-atk-bloom': { file: 'fx-linxue-atk-bloom.png', frames: 14, w: 186, h: 138, frameMs: 1000 / 40, pivot: [0.49731, 0.52174], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'ly15-atk-bless': { file: 'fx-lysa-atk-bless.png', frames: 10, w: 137, h: 100, frameMs: 1000 / 40, pivot: [0.40146, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 305, dx: 112.5, dy: -36.5, attach: true, bakedBloom: true },
  'ly15-atk-spark': { file: 'fx-lysa-atk-spark.png', frames: 8, w: 190, h: 62, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [112.5, -28.5], hitFx: 'ly15-atk-laurel', bakedBloom: true },
  'ly15-atk-laurel': { file: 'fx-lysa-atk-laurel.png', frames: 14, w: 190, h: 158, frameMs: 1000 / 40, pivot: [0.5, 0.5], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'fe15-atk-pluck': { file: 'fx-fei-atk-pluck.png', frames: 11, w: 158, h: 109, frameMs: 1000 / 40, pivot: [0.36709, 0.49541], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 340, dx: 45, dy: -45.25, attach: true, bakedBloom: true },
  'fe15-atk-arrow': { file: 'fx-fei-atk-arrow.png', frames: 8, w: 246, h: 44, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [45, -37.25], hitFx: 'fe15-atk-pierce', bakedBloom: true },
  'fe15-atk-pierce': { file: 'fx-fei-atk-pierce.png', frames: 14, w: 215, h: 152, frameMs: 1000 / 40, pivot: [0.4, 0.5], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  'ny15-atk-gleam': { file: 'fx-nyra-atk-gleam.png', frames: 12, w: 134, h: 110, frameMs: 1000 / 40, pivot: [0.45522, 0.5], scale: 4 / 9, at: 'self', orient: 'flip', delayMs: 220, dx: 50, dy: -42.5, attach: true, bakedBloom: true },
  'ny15-atk-splinter': { file: 'fx-nyra-atk-splinter.png', frames: 8, w: 234, h: 52, frameMs: 1000 / 20, scale: 0.5128, at: 'target', angle0: 0, muzzle: [50, -34.5], hitFx: 'ny15-atk-cluster', bakedBloom: true },
  'ny15-atk-cluster': { file: 'fx-nyra-atk-cluster.png', frames: 13, w: 192, h: 175, frameMs: 1000 / 40, pivot: [0.49479, 0.44571], scale: 4 / 9, at: 'target', orient: 'flip', dy: -14, bakedBloom: true },
  // round 7 (tools/sprites/hd/): Blender solids in drawn light
  'my7-s2-flight': { file: 'fx-moye-s2-flight.png', frames: 22, w: 540, h: 242, frameMs: 1000 / 40,
    pivot: [0.11296, 0.58264], scale: 4 / 9, at: 'self', orient: 'flip', on: 'vfx', dy: -22, attach: false, onLane: false, bakedBloom: true },
  'my7-s2-wings': { file: 'fx-moye-s2-wings.png', frames: 30, w: 515, h: 400, frameMs: 1000 / 40,
    pivot: [0.50583, 0.6525], scale: 4 / 9, at: 'self', orient: 'flip', event: 'REAPPEAR_START', dx: 40, dy: -22, attach: true, layer: 'under', bakedBloom: true },
  'my7-s2-wound': { file: 'fx-moye-s2-wound.png', frames: 24, w: 356, h: 363, frameMs: 1000 / 40,
    pivot: [0.47753, 0.53168], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', dy: -22, attach: false, onLane: false, bakedBloom: true },
  'vn7-s2-requiem-back': { file: 'fx-vaelric-s2-requiem-back.png', frames: 34, w: 574, h: 442, frameMs: 1000 / 30,
    pivot: [0.52265, 0.55317], scale: 8 / 15, at: 'self', orient: 'flip', groundArea: 'FRONT_RECT_2X3', on: 'impact', hitIndex: 0, dy: 27.25, attach: false, layer: 'under', bakedBloom: true },
  'vn7-s2-requiem-front': { file: 'fx-vaelric-s2-requiem-front.png', frames: 34, w: 589, h: 377, frameMs: 1000 / 30,
    pivot: [0.49066, 0.47613], scale: 8 / 15, at: 'self', orient: 'flip', groundArea: 'FRONT_RECT_2X3', on: 'impact', hitIndex: 0, dy: 27.25, attach: false, bakedBloom: true },
  'dr7-s1-lead-back': { file: 'fx-draeven-s1-lead-back.png', frames: 18, w: 181, h: 154, frameMs: 684 / 18,
    pivot: [0.49448, 0.78571], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, on: 'cast', attach: true, layer: 'under', bakedBloom: true },
  'dr7-s1-lead-front': { file: 'fx-draeven-s1-lead-front.png', frames: 18, w: 164, h: 131, frameMs: 684 / 18,
    pivot: [0.52134, 0.70992], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, on: 'cast', attach: true, bakedBloom: true },
  'dr7-s1-debt-back': { file: 'fx-draeven-s1-debt-back.png', frames: 36, w: 181, h: 151, frameMs: 1368 / 36,
    pivot: [0.49448, 0.78808], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'dr7-s1-debt-front': { file: 'fx-draeven-s1-debt-front.png', frames: 36, w: 167, h: 121, frameMs: 1368 / 36,
    pivot: [0.5, 0.75207], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, pair: 'dr7-s1-debt-back', bakedBloom: true },
  'dr7-s1-reprisal-back': { file: 'fx-draeven-s1-reprisal-back.png', frames: 24, w: 405, h: 286, frameMs: 1000 / 30,
    pivot: [0.5, 0.68531], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'dr7-s1-reprisal-front': { file: 'fx-draeven-s1-reprisal-front.png', frames: 24, w: 382, h: 207, frameMs: 1000 / 30,
    pivot: [0.50393, 0.60386], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, pair: 'dr7-s1-reprisal-back', bakedBloom: true },
  'gr7-s1-wall-back': { file: 'fx-garrick-s1-wall-back.png', frames: 30, w: 413, h: 427, frameMs: 1000 / 30,
    pivot: [0.49637, 0.86417], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, on: 'vfx', attach: true, layer: 'under', bakedBloom: true },
  'gr7-s1-wall-front': { file: 'fx-garrick-s1-wall-front.png', frames: 30, w: 406, h: 127, frameMs: 1000 / 30,
    pivot: [0.5, 0.59843], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, on: 'vfx', attach: true, bakedBloom: true },
  'gr7-s1-guard-back': { file: 'fx-garrick-s1-guard-back.png', frames: 36, w: 192, h: 241, frameMs: 1000 / 25,
    pivot: [0.4974, 0.9668], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'gr7-s1-guard-front': { file: 'fx-garrick-s1-guard-front.png', frames: 36, w: 189, h: 127, frameMs: 1000 / 25,
    pivot: [0.5, 0.70079], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, attach: true, pair: 'gr7-s1-guard-back', bakedBloom: true },
  'gr7-ult-gate-back': { file: 'fx-garrick-ult-gate-back.png', frames: 39, w: 699, h: 407, frameMs: 1000 / 24,
    pivot: [0.50536, 0.83292], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, event: 'CHARGE_START', attach: false, onLane: false, layer: 'under', bakedBloom: true },
  'gr7-ult-gate-front': { file: 'fx-garrick-ult-gate-front.png', frames: 39, w: 590, h: 270, frameMs: 1000 / 24,
    pivot: [0.50042, 0.75556], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, event: 'CHARGE_START', attach: false, onLane: false, bakedBloom: true },
  'yz7-ult-gather-back': { file: 'fx-yuezheng-ult-gather-back.png', frames: 31, w: 377, h: 398, frameMs: 1050 / 31,
    pivot: [0.49934, 0.87437], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, event: 'CHARGE_START', attach: false, onLane: false, layer: 'under', bakedBloom: true },
  'yz7-ult-gather-front': { file: 'fx-yuezheng-ult-gather-front.png', frames: 31, w: 347, h: 286, frameMs: 1050 / 31,
    pivot: [0.48487, 0.81469], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, event: 'CHARGE_START', attach: false, onLane: false, bakedBloom: true },
  'yz7-ult-bastion-back': { file: 'fx-yuezheng-ult-bastion-back.png', frames: 34, w: 542, h: 401, frameMs: 1000 / 30,
    pivot: [0.5, 0.79426], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, on: 'impact', attach: false, onLane: false, layer: 'under', bakedBloom: true },
  'yz7-ult-bastion-front': { file: 'fx-yuezheng-ult-bastion-front.png', frames: 34, w: 549, h: 403, frameMs: 1000 / 30,
    pivot: [0.49909, 0.80025], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, on: 'impact', attach: false, onLane: false, bakedBloom: true },
  'lu7-s2-veil-back': { file: 'fx-lucien-s2-veil-back.png', frames: 43, w: 241, h: 272, frameMs: 1000 / 30,
    pivot: [0.50207, 0.86765], scale: 4 / 9, at: 'target', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, layer: 'under', bakedBloom: true },
  'lu7-s2-veil-front': { file: 'fx-lucien-s2-veil-front.png', frames: 43, w: 222, h: 235, frameMs: 1000 / 30,
    pivot: [0.5, 0.91915], scale: 4 / 9, at: 'target', orient: 'flip', event: 'CHARGE_START', dy: 27.25, attach: true, bakedBloom: true },
  'lu7-s2-thread': { file: 'fx-lucien-s2-thread.png', frames: 39, w: 480, h: 110, frameMs: 1000 / 30,
    pivot: [0, 0.5], at: 'target', event: 'CHARGE_START', span: true, dy: -22, fitCells: 4, attach: false, bakedBloom: true },
  'lu7-s2-heart': { file: 'fx-lucien-s2-heart.png', frames: 29, w: 211, h: 286, frameMs: 1000 / 30,
    pivot: [0.49526, 0.9021], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, on: 'impact', attach: true, bakedBloom: true },
  'lu7-ult-wings': { file: 'fx-lucien-ult-wings.png', frames: 64, w: 554, h: 408, frameMs: 1000 / 25,
    pivot: [0.4991, 0.79044], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, event: 'CHARGE_START', attach: true, layer: 'under', bakedBloom: true },
  'lu7-ult-dawn': { file: 'fx-lucien-ult-dawn.png', frames: 17, w: 422, h: 395, frameMs: 1000 / 30,
    pivot: [0.5, 0.82532], scale: 4 / 9, at: 'self', orient: 'flip', dy: 27.25, on: 'impact', attach: true, bakedBloom: true },
  'lu7-ult-tide': { file: 'fx-lucien-ult-tide.png', frames: 25, w: 677, h: 340, frameMs: 1000 / 30,
    pivot: [0.50369, 0.57353], scale: 8 / 15, at: 'self', orient: 'flip', dy: 27.25, on: 'impact', delayMs: 300, attach: false, layer: 'under', bakedBloom: true },
  'lu7-ult-feather': { file: 'fx-lucien-ult-feather.png', frames: 25, w: 212, h: 282, frameMs: 1000 / 30,
    pivot: [0.49764, 0.85106], scale: 4 / 9, at: 'target', orient: 'flip', on: 'impact', perHit: 'all', exceptPrimary: true, arrival: { from: 0.54, speed: 5.86 }, delayMs: 300, dy: 27.25, attach: true, bakedBloom: true },
  'lu-s2-source': {
    file: 'fx-lucien-s2-source.png', frames: 32, w: 252, h: 238, frameMs: 40, at: 'target',
    event: 'CHARGE_START', pivot: [0.5, 200 / 238], dy: 27.25, fitCells: 2.03, orient: 'flip', attach: true,
  },
  // Burden Link grows from the ally to Lucien over the 384 ms raise.
  'lu-s2-link': {
    file: 'fx-lucien-s2-link.png', frames: 32, w: 256, h: 84, frameMs: 40, at: 'target',
    event: 'CHARGE_START', span: true, pivot: [0, 0.5], dy: -22, fitCells: 2, attach: false,
  },
  'lu-s2-absorb': {
    file: 'fx-lucien-s2-absorb.png', frames: 24, w: 252, h: 238, frameMs: 35, at: 'self',
    pivot: [0.5, 200 / 238], dy: 27.25, fitCells: 2.13, layer: 'under', attach: true,
  },
  // sacred ash aura under him from the raise (user 2026-10-28: replaces Ult_Charge): build → breathe → dissolve
  'lu-ult-aura': {
    file: 'fx-lucien-ult-aura.png', frames: 63, w: 350, h: 292, frameMs: 40, at: 'self', event: 'CHARGE_START',
    pivot: [0.5, 245 / 292], dy: 27.25, fitCells: 3.98, layer: 'under', attach: true,
  },
  'lu-ult-staff': {
    file: 'fx-lucien-ult-staff.png', frames: 62, w: 162, h: 280, frameMs: 40, at: 'self', event: 'CHARGE_START',
    pivot: [62 / 162, 274 / 280], dy: 27.25, scale: 1 / 3, attach: true,
  },
  'lu-ult-release': {
    file: 'fx-lucien-ult-release.png', frames: 22, w: 244, h: 254, frameMs: 100 / 3, at: 'self',
    pivot: [0.5, 217 / 254], dy: 27.25, fitCells: 2.28, attach: true,
  },
  // ONE team-heal wave from his feet over the allied side (user 2026-10-28): starts once BurdenRelease reaches its
  // peak (frame 10 = +300 ms). The crest grows from .54 to 3 cells over 10 × 42 ms, then fades in place.
  'lu-ult-wave': { onLane: false,
    file: 'fx-lucien-ult-wave.png', frames: 21, w: 540, h: 360, frameMs: 42, delayMs: 300, at: 'self',
    pivot: [0.5, 215 / 360], dy: 27.25, fitCells: 540 / 81, layer: 'under', attach: false,
  },
  // each healed ally (not Lucien — he has his own) gets the same BurdenRelease when the wave reaches it
  'lu-ult-ally-release': {
    file: 'fx-lucien-ult-release.png', frames: 22, w: 244, h: 254, frameMs: 100 / 3, delayMs: 300, at: 'target',
    perHit: 'all', exceptPrimary: true, arrival: { from: 0.54, speed: 5.86 },
    pivot: [0.5, 217 / 254], dy: 27.25, fitCells: 2.28, orient: 'flip', attach: true,
  },
  'lu-atk-glow': {
    file: 'fx-lucien-atk-glow.png', frames: 6, w: 52, h: 178, frameMs: 50, fadeOutMs: 100, delayMs: 120, at: 'self',
    on: 'cast', pivot: [0.07692, 0.99438], dy: 27.25, scale: 1 / 3, blend: 'add', attach: true,
  },
  // dark-sacred bolt (procedural): gold-white core, dark ash trail; last frame = burst · muzzle = the attack staff
  // head at the release (atlas 141.2, 79.1)
  'lu-bolt': {
    file: 'fx-lucien-bolt.png', frames: 5, w: 72, h: 40, frameMs: 60, at: 'target', angle0: 0, scale: 1 / 1.8,
    muzzle: [14, -59.6],
  },
  // Mordrienne provisional hex bolt (procedural, tools/sprites/mordrienne.py): 4 flight frames + impact ring
  'mo-hex-bolt': { file: 'fx-mordrienne-hex-bolt.png', frames: 5, w: 48, h: 48, frameMs: 60, at: 'target', angle0: 0, scale: 0.6 },
  'lumina-orb': { file: 'fx-lumina-orb.png', frames: 5, w: 57, h: 63, frameMs: 60, at: 'target', angle0: 0, scale: 0.8 },
  // Alpha Howl (tools/sprites/fx_alpha_howl.py จากแผ่น 8 เฟรมของผู้ใช้): frame 5 = FX PEAK = SKILL_ACTIVATE,
  // started early by the engine's 'fx' event · wave origin sits at the wolf's raised mouth and travels forward
  'alpha-howl': { file: 'fx-alpha-howl.png', frames: 8, w: 141, h: 158, frameMs: 90, at: 'self', dx: 109, dy: -52, scale: 0.65 },
  // ลูกธนูก็อบลิน (ตัดจากเฟรมปล่อยสายในแผ่นก็อบลินพลธนู, tools/sprites/monster_sheet.py) · 1 เฟรม หัวชี้ขวา
  'goblin-arrow': { file: 'fx-goblin-arrow.png', frames: 1, w: 39, h: 12, frameMs: 60, at: 'target', angle0: 0, scale: 1.1 },
  // ลำมังกรของ Dragon Thrust (ภาพที่ 4: 2 คอลัมน์ × 7 แถว อ่านซ้าย→ขวา ทีละแถว = 14 เฟรม) — ชั้น VFX แยกจากตัวละคร
  // เกิดตอน event VFX_SPAWN ที่ปลายทวน (anchor weaponTip ของเฟรม 6)
  // pivot = หางมังกรซ้ายกลาง, พุ่งซ้าย→ขวา, กลับด้านตามผู้ใช้ · ไม่ถูกตัดด้วยกรอบตัวละคร (วาดบนชั้น fx ของกระดาน)
  'bailong-dragon-thrust': {
    file: 'fx-bailong-dragon-thrust.png', frames: 14, w: 401, h: 75, frameMs: 45, at: 'self', orient: 'flip', on: 'vfx',
    anchor: 'weaponTip', pivot: [0.06, 0.493], scale: 0.68, pixelated: true,
  },
  // Sweeping Moon — จันทร์เสี้ยวปราณ (13 เฟรม: โตขึ้น 7 แล้วสลาย 6) เกิดตอน VFX_SPAWN หน้าอก, pivot ขอบซ้ายกลาง พุ่ง/กวาดไปทางขวา
  'bailong-sweeping-moon': {
    file: 'fx-bailong-sweeping-moon.png', frames: 13, w: 171, h: 202, frameMs: 35, at: 'self', orient: 'flip', on: 'vfx',
    anchor: 'skillOrigin', pivot: [0.012, 0.5], scale: 0.6, pixelated: true,
  },
  // ประกายกระทบของ Sweeping Moon — บนตัวที่โดนจริง (สูงสุด 3 ตัว ตัวหลักก่อน) ไม่ใช่ตัวทำดาเมจ
  'bailong-sweeping-moon-hit': {
    particles: [{ name: 'sparks', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 8 }],
    file: 'fx-bailong-sweeping-moon-hit.png', frames: 8, w: 160, h: 145, frameMs: 55, at: 'target', orient: 'flip', on: 'impact',
    perHit: 3, dy: -16.5, scale: 0.43, pixelated: true,
  },
  // ---- Bai Long Ultimate v4 (tools/sprites/bailong_ult_vfx_bake.json). Each phase shares
  // one 60 fps clock for the two depth layers. The dragon uses 80 atlas pixels per cell.
  'bl-ult4-charge-back': {
    file: 'fx-bailong-ult-v4-charge-back.png', frames: 59, w: 314, h: 210, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 0, anchor: 'feet', pivot: [0.4904, 0.7857], scale: 1 / 1.5, attach: true, syncFrames: true, layer: 'under',
  },
  'bl-ult4-charge-front': {
    file: 'fx-bailong-ult-v4-charge-front.png', frames: 59, w: 308, h: 177, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 0, anchor: 'feet', pivot: [0.3961, 0.8475], scale: 1 / 1.5, attach: true, syncFrames: true, bakedBloom: true,
  },
  'bl-ult4-twirl-back': {
    file: 'fx-bailong-ult-v4-twirl-back.png', frames: 46, w: 322, h: 231, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 59 * 1000 / 60, anchor: 'feet', pivot: [0.5963, 0.8745], scale: 1 / 1.5, attach: true, syncFrames: true, layer: 'under',
  },
  'bl-ult4-twirl-front': {
    file: 'fx-bailong-ult-v4-twirl-front.png', frames: 46, w: 336, h: 236, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 59 * 1000 / 60, anchor: 'feet', pivot: [0.4435, 0.7458], scale: 1 / 1.5, attach: true, syncFrames: true, bakedBloom: true,
  },
  'bl-ult4-breath-back': {
    file: 'fx-bailong-ult-v4-breath-back.png', frames: 23, w: 262, h: 175, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 105 * 1000 / 60, anchor: 'feet', pivot: [0.6183, 1.3029], scale: 1 / 1.5, attach: true, syncFrames: true, layer: 'under',
  },
  'bl-ult4-breath-front': {
    file: 'fx-bailong-ult-v4-breath-front.png', frames: 23, w: 370, h: 267, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 105 * 1000 / 60, anchor: 'feet', pivot: [0.3757, 0.7378], scale: 1 / 1.5, attach: true, syncFrames: true, bakedBloom: true,
  },
  'bl-ult4-dive-back': {
    file: 'fx-bailong-ult-v4-dive-back.png', frames: 44, w: 312, h: 365, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 128 * 1000 / 60, anchor: 'feet', pivot: [0.625, 0.9205], scale: 1 / 1.5, attach: true, syncFrames: true, layer: 'under',
  },
  'bl-ult4-dive-front': {
    file: 'fx-bailong-ult-v4-dive-front.png', frames: 44, w: 390, h: 410, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 128 * 1000 / 60, anchor: 'feet', pivot: [0.3897, 0.8268], scale: 1 / 1.5, attach: true, syncFrames: true, bakedBloom: true,
  },
  'bl-ult4-slam-back': {
    file: 'fx-bailong-ult-v4-slam-back.png', frames: 41, w: 425, h: 335, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 172 * 1000 / 60, anchor: 'feet', pivot: [0.2753, 0.9552], scale: 1 / 1.5, attach: true, syncFrames: true, layer: 'under',
  },
  'bl-ult4-slam-front': {
    file: 'fx-bailong-ult-v4-slam-front.png', frames: 41, w: 489, h: 416, frameMs: 1000 / 60, at: 'self', orient: 'flip', on: 'cast',
    delayMs: 172 * 1000 / 60, anchor: 'feet', pivot: [0.3231, 0.8293], scale: 1 / 1.5, attach: true, syncFrames: true, bakedBloom: true,
  },
  // ---- Bai Long S1 Dragon Thrust (user 2026-12-05, tools/sprites/bailong_s1_vfx.py from assets/heroes/BaiLong/v4/vfx,
  //      black background unmixed; baked at 2 × board size = 160 px per cell → scale 1/3) ----
  // spark burst at the spear tip on release
  'bl-s1-flare': {
    particles: [{ name: 'sparks', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 10 }],
    file: 'fx-bailong-s1-flare.png', frames: 8, w: 272, h: 272, frameMs: 35, at: 'self', orient: 'flip', on: 'vfx',
    anchor: 'spearTip', pivot: [0.5, 0.5], scale: 1 / 3, blend: 'add',
  },
  // the bolt: emerges from the spear tip, races 9 cells / s through cells 1–3 (= DAMAGE.travel 9 of the kit) and fades
  // out over cells 4–5 · pivot = left edge (the spear tip) on the bolt's centreline · stays where it was cast
  'bl-s1-bolt': {
    file: 'fx-bailong-s1-bolt.png', frames: 24, w: 720, h: 150, frameMs: 25, at: 'self', orient: 'flip', on: 'vfx',
    anchor: 'spearTip', pivot: [0, 0.5], scale: 1 / 3, blend: 'add', attach: false,
  },
  // smaller burst on every unit the bolt strikes (one impact per cell it reaches)
  'bl-s1-hit': {
    particles: [{ name: 'sparks', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 6 }],
    file: 'fx-bailong-s1-hit.png', frames: 8, w: 176, h: 176, frameMs: 40, at: 'target', orient: 'flip', on: 'impact',
    perHit: 4, dy: -16.5, scale: 1 / 3, blend: 'add',
  },
  // muzzle = the crossbow tip of the release frame (projectile origin is drawn at 42 % of the cell → anchor dy + 8)
  // ---- Sylas Veyrn (tools/sprites/sylas_vfx.py from assets/heroes/Sylas/vfx, magenta unmixed, Dusk Teal; baked at
  //      2 × board size: FX scale 1/3, projectiles 1/2.6) ----
  // S1 AimCharge: spiral gathers just AHEAD of the crossbow tip (user 2026-10-27: tip → orb, dx = its radius) from
  // CHARGE_START, peaks just before the release, collapses with it
  'sy-s1-charge': {
    file: 'fx-sylas-s1-charge.png', frames: 8, w: 73, h: 85, pivot: [0.494942, 0.494299], frameMs: 40, at: 'self', event: 'CHARGE_START', anchor: 'tipS1', dx: 24, scale: 1 / 3, blend: 'add',
  },
  // Dusk Bolt (S1): grows in flight (f2 → f6), last frame = the bolt bursting into motes on the target
  'sy-s1-bolt': {
    file: 'fx-sylas-s1-bolt.png', frames: 6, w: 235, h: 59, pivot: [0.499904, 0.494427], frameMs: 60, at: 'target', angle0: 0, scale: 1 / 2.6, muzzle: [54, -42.9],
  },
  // basic attack: the same Dusk Bolt, smaller
  'sy-bolt': {
    file: 'fx-sylas-bolt.png', frames: 5, w: 145, h: 36, pivot: [0.497794, 0.464464], frameMs: 60, at: 'target', angle0: 0, scale: 1 / 2.6, muzzle: [54, -42.9],
  },
  // Dusk Mark on the target's upper body: appear f1 → f5 crosshair burst, then a slow pulse while the status lasts
  'sy-s1-mark-in': {
    file: 'fx-sylas-s1-mark-in.png', frames: 5, w: 93, h: 93, pivot: [0.496222, 0.49782], frameMs: 45, at: 'target', dy: -14, scale: 1 / 3, attach: true,
  },
  'sy-s1-mark': {
    file: 'fx-sylas-s1-mark.png', frames: 4, w: 78, h: 82, pivot: [0.494456, 0.495715], frameMs: 110, delayMs: 225, at: 'target', dy: -14, scale: 1 / 3, attach: true,
  },
  // S2 muzzle flash just AHEAD of the crossbow tip on each shot (user 2026-10-27: dx ≈ its radius, like the charges;
  // the final, piercing shot flashes bigger)
  'sy-s2-muzzle1': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 28, at: 'self', event: 'DAMAGE', eventIndex: 0, anchor: 'tipS2', dx: 22, scale: 1 / 3, blend: 'add',
  },
  'sy-s2-muzzle2': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 28, at: 'self', event: 'DAMAGE', eventIndex: 1, anchor: 'tipS2', dx: 22, scale: 1 / 3, blend: 'add',
  },
  'sy-s2-muzzle3': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 32, at: 'self', event: 'DAMAGE', eventIndex: 2, anchor: 'tipS2', dx: 30, scale: 0.47, blend: 'add',
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 10 }],
  },
  // shots 1–2: a small burst on the target as each rapid bolt lands (user 2026-10-27; the muzzle-flash burst, smaller)
  'sy-s2-hit1': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 30, at: 'target', on: 'impact', hitIndex: 0, dy: -14, scale: 0.27, blend: 'add',
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 5 }],
  },
  'sy-s2-hit2': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 30, at: 'target', on: 'impact', hitIndex: 1, dy: -14, scale: 0.27, blend: 'add',
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 5 }],
  },
  // S2 projectiles: two rapid bolts, then the Final Piercing Shot (keeps flying through the line)
  'sy-s2-bolt': {
    file: 'fx-sylas-s2-bolt.png', frames: 6, w: 188, h: 55, pivot: [0.498466, 0.48994], frameMs: 45, at: 'target', angle0: 0, scale: 1 / 2.6, muzzle: [53.1, -35.6],
  },
  'sy-s2-final': {
    file: 'fx-sylas-s2-final.png', frames: 6, w: 332, h: 135, pivot: [0.498746, 0.486558], frameMs: 45, at: 'target', angle0: 0, scale: 1 / 2.6, muzzle: [53.1, -35.6], overshoot: 2,
  },
  // shot 3 (user 2026-10-27): an unmarked target gets the same light spark as shots 1–2 (a touch bigger) · a Dusk-Marked
  // target gets the heavy version: a big additive blast + the Marked Burst at its feet
  'sy-s2-hit3': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 30, at: 'target', on: 'impact', hitIndex: 2, noBonusOnly: true, dy: -14, scale: 0.32, blend: 'add',
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 6 }],
  },
  'sy-s2-hit3-marked': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 40, at: 'target', on: 'impact', hitIndex: 2, bonusOnly: true, dy: -14, scale: 0.6, blend: 'add',
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 18, scale: 1.2 }],
  },
  // Marked Burst: on the final bolt's hit, only on a target struck with the Dusk Mark bonus (ground burst at its feet)
  'sy-s2-burst': {
    file: 'fx-sylas-s2-burst.png', frames: 8, w: 160, h: 154, pivot: [0.498514, 0.982737], frameMs: 50, at: 'target', on: 'impact', hitIndex: 2, bonusOnly: true, dy: 27.25, scale: 1 / 3,
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 14 }],
  },
  // Ult TargetLock on the target from CAST_START: locks on f1–f5, pulses through the charge, dissolves as the bolt lands
  'sy-ult-lock': {
    file: 'fx-sylas-ult-lock.png', frames: 26, w: 125, h: 136, pivot: [0.497433, 0.496708], frameMs: 75, at: 'target', event: 'CAST_START', dy: -14, scale: 1 / 3, attach: true,
  },
  // ChargeAura v2 (user 2026-10-27): ground ring → a swirling sphere builds around him → swirls through the hold → thins
  // and fades (16 × 75 ms = the 1.2 s hold, once), drawn IN FRONT of him (user: aura in front of the hero) · CrossbowCharge just ahead of the tip (dx = its radius, 2 × 8 × 75 ms)
  'sy-ult-aura': {
    file: 'fx-sylas-ult-aura.png', frames: 16, w: 229, h: 267, pivot: [0.499838, 0.988578], frameMs: 75, fadeOutMs: 120, at: 'self', event: 'CHARGE_START', anchor: 'feet', scale: 1 / 3,
    particles: [{ name: 'spirit-rise', colors: [0xd8fbff, 0x63e6f0], duration: 1.2 }],
  },
  'sy-ult-charge': {
    file: 'fx-sylas-ult-charge.png', frames: 8, w: 89, h: 103, pivot: [0.496285, 0.496242], frameMs: 75, repeat: 2, fadeOutMs: 80, at: 'self', event: 'CHARGE_START', anchor: 'tipUlt', dx: 26, scale: 1 / 3,
    blend: 'add',
  },
  // Execution Bolt: grows as it flies (7 frames), heavy · bigger (150 atlas px) and 1.8 × faster (kit projectileSpeed)
  'sy-ult-bolt': {
    file: 'fx-sylas-ult-bolt.png', frames: 8, w: 603, h: 263, pivot: [0.499424, 0.505516], frameMs: 50, at: 'target', angle0: 0, scale: 1 / 2.6, muzzle: [43.4, -23.5],
  },
  // Impact Burst (user 2026-10-27: bigger, longer; then a little smaller): the vortex bursts open f7 → f1 (0.2 s) →
  // spins at full size (baked 170, shown at 150 atlas px ≈ 1.9 cells, 0.55 s) → collapses slowly into its centre (0.35 s) + fade · Marked Execution on a
  // Dusk-Marked target
  'sy-ult-impact': {
    file: 'fx-sylas-ult-impact.png', frames: 22, w: 351, h: 356, pivot: [0.498744, 0.499105], frameMs: 50, fadeOutMs: 220, at: 'target', on: 'impact', dy: -14, scale: 150 / 170 / 3,
    particles: [{ name: 'sparks', colors: [0xd8fbff, 0x63e6f0, 0x1c8e98], count: 40, scale: 1.4 }, { name: 'debris', count: 18 },
      { name: 'dust', count: 12 }, { name: 'spirit-rise', colors: [0xd8fbff, 0x63e6f0], duration: 1 }],
  },
  // white-teal blast flash at the heart of the impact (the muzzle-flash burst, ~120 atlas px, additive)
  'sy-ult-flash': {
    file: 'fx-sylas-s2-muzzle.png', frames: 8, w: 85, h: 88, pivot: [0.495531, 0.496383], frameMs: 40, at: 'target', on: 'impact', dy: -14, scale: 1, blend: 'add',
  },
  // Marked Execution on a Dusk-Marked target (user 2026-10-27: it must read): 130 atlas px, bursts over the vortex once
  // it is fully open (+200 ms), normal blend so its dark shards + cyan cross read on top of the vortex, extra sparks
  'sy-ult-marked': {
    file: 'fx-sylas-ult-marked.png', frames: 8, w: 265, h: 327, pivot: [0.499259, 0.499343], frameMs: 60, delayMs: 200, fadeOutMs: 150, at: 'target', on: 'impact', bonusOnly: true, dy: -14, scale: 1 / 3,
    particles: [{ name: 'sparks', colors: [0xffffff, 0xd8fbff, 0x63e6f0], count: 28, scale: 1.3 }],
  },
  // ---- Bai Long ult charge aura (user 2026-10-27, tools/sprites/bailong_ult_charge.py from
  // assets/heroes/BaiLong/vfx/Bailong_ULT_ChargeAura_VFX.png): ground ring + white dragon rising F1 → F10 around his
  // feet while he holds the charge stance. The rising dragon fades as the dash starts.
  'bl-ult-charge': {
    file: 'fx-bailong-ult-charge-dragon.png', frames: 12, w: 362, h: 362, frameMs: 80, fadeOutMs: 170, at: 'self',
    event: 'CHARGE_START', anchor: 'feet', pivot: [0.5, 311 / 362], fitCells: 1.75, layer: 'under',
    particles: [{ name: 'spirit-rise', duration: 0.95 }],
  },
  // Nine Dragon Sequence ImageGen layers from tools/sprites/bailong_ult.py.
  'bl3-hint': {
    file: 'fx-bailong-ult-thrust.png', frames: 9, w: 480, h: 220, frameMs: 30, at: 'self', orient: 'flip',
    event: 'STRIKE_START', eventIndex: 0, anchor: 'ultTip1', pivot: [44 / 480, 0.5], dy: -6, fitCells: 2.03,
    particles: [{ name: 'sparks', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 8, scale: 0.8 }],
  },
  // sweep: swirl unfurls into the S dragon ahead of the sweep
  'bl3-emerge': {
    file: 'fx-bailong-ult-sweep.png', frames: 10, w: 440, h: 340, frameMs: 40, at: 'self', orient: 'flip',
    event: 'STRIKE_START', eventIndex: 1, anchor: 'ultTip2', pivot: [70 / 440, 230 / 340], fitCells: 2.03, layer: 'under',
    particles: [{ name: 'sparks', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 10 }],
  },
  // leap: dragon spirals up from his feet, under the unit
  'bl3-ascent': {
    file: 'fx-bailong-ult-ascent.png', frames: 12, w: 392, h: 428, frameMs: 440 / 12, at: 'self', orient: 'flip',
    event: 'STRIKE_START', eventIndex: 2, anchor: 'feet', pivot: [0.5, 363 / 428], fitCells: 1.96, layer: 'under',
    particles: [{ name: 'dust', count: 8 }, { name: 'spirit-rise', duration: 0.5 }],
  },
  // air: the dragon coils around the airborne body
  'bl3-coil': {
    file: 'fx-bailong-ult-coil-rear.png', frames: 16, w: 380, h: 310, frameMs: 540 / 16, at: 'self', orient: 'flip',
    event: 'VFX_SPAWN', eventIndex: 0, anchor: 'ultAir', fitCells: 2.14, layer: 'under',
    particles: ['spirit-rise'],
  },
  'bl3-coil-front': {
    file: 'fx-bailong-ult-coil-front.png', frames: 16, w: 380, h: 310, frameMs: 540 / 16, at: 'self', orient: 'flip',
    event: 'VFX_SPAWN', eventIndex: 0, anchor: 'ultAir', fitCells: 2.14,
  },
  // ground-targeted (the ult hits fixed cells): dive / impact / residual land on the cell in front (dx 100 % = 1 cell)
  // dive: dragon plunges head-first onto the front cell, lands with the spear (F15 → F17)
  'bl3-dive': {
    file: 'fx-bailong-ult-dive.png', frames: 12, w: 520, h: 500, frameMs: 200 / 12, at: 'self', orient: 'flip',
    event: 'VFX_SPAWN', eventIndex: 1, pivot: [320 / 520, 330 / 500], dx: 100, dy: 27.25, fitCells: 520 / 128, layer: 'under',
  },
  // Final hit: water erupts at the dive's ground pivot on the third strike.
  'bl3-impact': {
    particles: [
      { name: 'sparks', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 36, scale: 1.35 },
      { name: 'embers', colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], count: 30 },
      { name: 'debris', count: 20, scale: 1.3 },
      { name: 'dust', count: 16, scale: 1.4 },
    ],
    file: 'fx-bailong-ult-impact.png', frames: 16, w: 392, h: 320, frameMs: 550 / 16, at: 'self', orient: 'flip', on: 'impact',
    hitIndex: 2, pivot: [0.5, 274 / 320], dx: 100, dy: 27.25, fitCells: 2.94,
    // Keep the dominant side of the water crest aimed in the caster's direction.
    mirror: true,
  },
  // Iron Wall Taunt: raise the dragon crest behind the caster. Only the leaves reach the target.
  'yz-s1-main': {
    file: 'fx-yuezheng-s1-wall.png', frames: 24, w: 144, h: 144, frameMs: 23, at: 'self', orient: 'flip', on: 'vfx',
    layer: 'under', dx: 0, dy: -72, fitCells: 2.2, attach: true,
  },
  'yz-s1-impact': {
    file: 'fx-yuezheng-s1-pulse.png', frames: 20, w: 128, h: 128, frameMs: 20, at: 'self', orient: 'flip', on: 'vfx',
    dx: 98.75, dy: -23.37, fitCells: 1.55, attach: true,
  },
  'yz-s1-aura': {
    hiddenBy: 'yz-ult-field-back',
    file: 'fx-yuezheng-s1-guard.png', frames: 24, w: 176, h: 156, frameMs: 40, at: 'self', layer: 'under',
    pivot: [.5, 128 / 156], dy: 27.25, fitCells: 1.5, attach: true,
  },
  // Yue Zheng S2 Tiger Gate Ram (tools/sprites/yuezheng_s2.py), sync-sheet order at 30 FPS, atlas px: the shield wave
  // rides with Yue Zheng in front of him (pivot = feet; the engine's CHARGE relocation happens at cast start) · the
  // collision burst plays on the target, on the side Yue Zheng hits from (−0.25 cell)
  // painted rework (user 2026-12-09): 1.5× larger, centred on the shield (contact pose: shield ≈ 52 px ahead, 50 px up)
  // and attached so it rides the dash
  'yz-s2-main': {
    file: 'fx-yuezheng-s2-main.png', frames: 15, w: 119, h: 96, frameMs: 33.33, at: 'self', orient: 'flip', on: 'vfx',
    pivot: [0.62, 0.62], dx: 65, dy: -35.25, scale: 1.5 / 1.5, pixelated: true, attach: true,
  },
  // Orchid Sever (tools/sprites/orchid_lotus.py). Both cuts cross on the target, 250 ms apart.
  'my-s1-main': {
    file: 'fx-moye-s1-main.png', frames: 33, w: 182, h: 182, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0,
    pivot: [.5, .5], dy: -22.75, fitCells: 2.22,
  },
  'my-s1-impact1': {
    file: 'fx-moye-s1-impact1.png', frames: 15, w: 118, h: 118, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact', hitIndex: 0,
    pivot: [.5, .5], dy: -22.75, fitCells: 1.53,
  },
  'my-s1-impact2': {
    file: 'fx-moye-s1-impact2.png', frames: 21, w: 154, h: 154, frameMs: 16.67, at: 'target', orient: 'flip', on: 'impact', hitIndex: 1,
    pivot: [.5, .5], dy: -22.75, fitCells: 1.96,
  },
  // Phantom Step. Smoke stays at the origin. Wings unfold at the actual blink destination.
  'my-s2-main': {
    file: 'fx-moye-s2-main.png', frames: 23, w: 280, h: 138, frameMs: 20, at: 'self', orient: 'flip', on: 'vfx', layer: 'under',
    pivot: [54 / 280, .5], dy: -20.25, attach: false, onLane: false, fitCells: 3.4,
  },
  'my-s2-reappear': {
    file: 'fx-moye-s2-reappear.png', frames: 18, w: 184, h: 160, frameMs: 20, at: 'self', orient: 'flip', event: 'REAPPEAR_START', layer: 'under',
    pivot: [.5, .5], dy: -20.25, attach: true, fitCells: 2.5,
  },
  'my-s2-impact': {
    file: 'fx-moye-s2-impact.png', frames: 22, w: 220, h: 210, frameMs: 20, at: 'target', orient: 'flip', on: 'impact',
    pivot: [.5, .5], dy: -22.75, fitCells: 2.73,
  },
  // Thousand Petal Execution. The opening cuts each have 90 ms of wind-up. Wings span the final thrust.
  'my-ult-trail': {
    file: 'fx-moye-ult-trail.png', frames: 19, w: 280, h: 138, frameMs: 20, at: 'self', orient: 'flip', on: 'vfx', layer: 'under',
    pivot: [54 / 280, .5], dy: -20.25, attach: false, onLane: false, fitCells: 3.4,
  },
  'my-ult-arc1': {
    file: 'fx-moye-ult-arc1.png', frames: 19, w: 254, h: 220, frameMs: 16.67, at: 'target', orient: 'flip', event: 'STRIKE_START', eventIndex: 0,
    pivot: [.5, .5], dy: -22.75, fitCells: 2.75,
  },
  'my-ult-arc2': {
    file: 'fx-moye-ult-arc2.png', frames: 19, w: 254, h: 220, frameMs: 16.67, at: 'target', orient: 'flip', event: 'STRIKE_START', eventIndex: 1,
    pivot: [.5, .5], dy: -22.75, fitCells: 3.05,
  },
  'my-ult-arc3': {
    file: 'fx-moye-ult-arc3.png', frames: 19, w: 254, h: 220, frameMs: 16.67, at: 'target', orient: 'flip', event: 'STRIKE_START', eventIndex: 2,
    pivot: [.5, .5], dy: -22.75, fitCells: 3.35,
  },
  'my-ult-aura': {
    file: 'fx-moye-ult-aura.png', frames: 24, w: 316, h: 230, frameMs: 24, at: 'self', orient: 'flip', event: 'CHARGE_START', layer: 'under',
    pivot: [.5, .65], dy: -20.25, attach: true, fitCells: 4.36,
  },
  // The horizontal finisher travels beyond contact. The last orchid disperses behind the target.
  'my-ult-impact': {
    file: 'fx-moye-ult-impact-h.png', frames: 22, w: 400, h: 200, frameMs: 20, at: 'target', orient: 'flip', on: 'impact', hitIndex: 3,
    pivot: [138 / 400, .5], dy: -22.75, fitCells: 4.85,
  },
  'my-ult-residual': {
    file: 'fx-moye-ult-residual.png', frames: 28, w: 322, h: 224, frameMs: 25, at: 'target', orient: 'flip', on: 'impact', hitIndex: 3, delayMs: 105,
    pivot: [.5, .5], dy: -22.75, layer: 'under', onLane: false, fitCells: 3.9,
  },
  'yz-s2-impact': {
    file: 'fx-yuezheng-s2-impact.png', frames: 9, w: 96, h: 92, frameMs: 33.33, at: 'target', orient: 'flip', on: 'impact',
    pivot: [0.501, 0.7375], dx: -25, dy: 27.25, scale: 1.4 / 1.5, pixelated: true,
  },
  // Mountain Seal Bastion: crimson blast stays at contact. The two armor layers follow the caster.
  'yz-ult-charge': {
    file: 'fx-yuezheng-ult-focus.png', frames: 35, w: 288, h: 220, frameMs: 30, at: 'self',
    event: 'CHARGE_START', layer: 'under', pivot: [.5, 182 / 220], dy: 27.25, fitCells: 3.75, attach: true,
  },
  'yz-ult-impact': {
    file: 'fx-yuezheng-ult-eruption.png', frames: 42, w: 480, h: 296, frameMs: 30, at: 'self', on: 'impact',
    layer: 'under', pivot: [.5, 246 / 296], dy: 27.25, fitCells: 5.45, attach: false, onLane: false,
  },
  'yz-ult-wave': {
    file: 'fx-yuezheng-ult-embers.png', frames: 36, w: 448, h: 264, frameMs: 30, at: 'self', on: 'impact',
    pivot: [.5, 212 / 264], dy: 27.25, fitCells: 5.8, attach: false, onLane: false,
  },
  'yz-ult-field-back': {
    file: 'fx-yuezheng-ult-armor-back.png', frames: 48, w: 304, h: 208, frameMs: 30, at: 'self',
    on: 'impact', layer: 'under', delayMs: 320, repeat: 2, fadeOutMs: 380,
    pivot: [.5, 162 / 208], dy: 27.25, fitCells: 1.5, attach: true,
  },
  'yz-ult-field-front': {
    file: 'fx-yuezheng-ult-armor-front.png', frames: 48, w: 304, h: 208, frameMs: 30, at: 'self',
    on: 'impact', delayMs: 320, repeat: 2, fadeOutMs: 380,
    pivot: [.5, 162 / 208], dy: 27.25, fitCells: 1.5, attach: true,
  },
  'yz-ult-ward': {
    file: 'fx-yuezheng-ult-ward.png', frames: 24, w: 128, h: 128, frameMs: 25, at: 'target',
    anchor: 'bodyCenter', fitCells: 1.15, attach: true,
  },
  'bl3-residual': {
    file: 'fx-bailong-v3-residual.png', frames: 6, w: 190, h: 270, frameMs: 70, at: 'self', orient: 'flip', on: 'impact',
    hitIndex: 2, dx: 100, dy: -40, scale: 0.46, delayMs: 420, pixelated: true,
    particles: [{ name: 'spirit-rise', duration: 0.6 }],
  },
};
// Forest Arc skill VFX strips (generated by tools/sprites/forest_arc/art.py)
// Thorncrown. Pivots in the ground strips coincide with the centre of the painted ellipse.
const fury = { file: 'fx-fa-thorn-fury.png', frames: 20, w: 168, h: 168, frameMs: 68,
  at: 'self', fitCells: 2.45, layer: 'under', attach: true, pivot: [.5, .845], dy: 28.5, blend: 'add' } satisfies FxDef;
const seal = { file: 'fx-fa-royal-seal.png', frames: 14, w: 180, h: 140, frameMs: 50,
  at: 'self', fitCells: 1.9, pivot: [.5, .76], dy: 28.5 } satisfies FxDef;
Object.assign(FX, {
  'fa-crown-quake': { file: 'fx-fa-crown-quake.png', frames: 15, w: 320, h: 176, frameMs: 50,
    groundArea: 'FRONT_3X3', at: 'self', fitCells: 4.25, pivot: [.5, .69], dy: 28.5 },
  'fa-king-windup': fury,
  'fa-thorn-fury': { ...fury, at: 'target', frameMs: 92, fitCells: 2.15 },
  'fa-royal-call': { ...fury, frameMs: 100, fitCells: 2.95 },
  'fa-royal-banner': { ...seal, fitCells: 3.1 },
  'fa-royal-seal': seal,
  'fa-briar-ward': { file: 'fx-fa-briar-ward.png', frames: 16, w: 104, h: 112, frameMs: 80,
    at: 'target', dx: 32, dy: -12, fitCells: .94, attach: true },
  'fa-spore-motes': { file: 'fx-fa-spore-motes.png', frames: 20, w: 160, h: 152, frameMs: 75,
    at: 'self', fitCells: 1.45, dx: 31, dy: -30, attach: true, blend: 'add' },
  'fa-spore-burst': { file: 'fx-fa-spore-burst.png', frames: 14, w: 160, h: 152, frameMs: 55,
    at: 'target', fitCells: 1.68, dy: -12 },
  'fa-lantern-spore': { file: 'fx-fa-lantern-spore.png', frames: 8, w: 52, h: 32, frameMs: 65,
    at: 'target', scale: .7, angle0: 0 },
} satisfies Record<string, FxDef>);
// Rage forms and monster skills (tools/sprites/hd: kingfury, mawfever, briarguard, sporeseer, blisterbeetle, mistwraith, darkshaman, mistwitch, examiner)
Object.assign(FX, {
  'gk13-fury-on-back': { file: 'fx-goblin-king-fury-on-back.png', frames: 24, w: 423, h: 314, frameMs: 1000 / 20,
    pivot: [0.50118, 0.80892], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'gk13-fury-on-front': { file: 'fx-goblin-king-fury-on-front.png', frames: 24, w: 432, h: 293, frameMs: 1000 / 20,
    pivot: [0.51157, 0.77474], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'gk13-fury-on-back' },
  'gk13-fury-back': { file: 'fx-goblin-king-fury-back.png', frames: 24, w: 350, h: 296, frameMs: 1000 / 15,
    pivot: [0.50071, 0.77872], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 1200, attach: true, layer: 'under' },
  'gk13-fury-front': { file: 'fx-goblin-king-fury-front.png', frames: 24, w: 288, h: 297, frameMs: 1000 / 15,
    pivot: [0.50087, 0.78956], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 1200, attach: true, pair: 'gk13-fury-back' },
  'hm13-fever-on-back': { file: 'fx-hollow-maw-fever-on-back.png', frames: 25, w: 464, h: 352, frameMs: 1000 / 20,
    pivot: [0.50216, 0.76989], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'hm13-fever-on-front': { file: 'fx-hollow-maw-fever-on-front.png', frames: 25, w: 469, h: 343, frameMs: 1000 / 20,
    pivot: [0.5032, 0.76093], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'hm13-fever-on-back' },
  'hm13-fever-back': { file: 'fx-hollow-maw-fever-back.png', frames: 24, w: 428, h: 358, frameMs: 1000 / 15,
    pivot: [0.50117, 0.75559], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 1250, attach: true, layer: 'under' },
  'hm13-fever-front': { file: 'fx-hollow-maw-fever-front.png', frames: 24, w: 246, h: 214, frameMs: 1000 / 15,
    pivot: [0.61585, 1.46028], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 1250, attach: true, pair: 'hm13-fever-back' },
  'bg13-ward-on': { file: 'fx-briar-ward-on.png', frames: 14, w: 144, h: 150, frameMs: 450 / 14,
    pivot: [0.30208, 0.82333], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true },
  'bg13-ward': { file: 'fx-briar-ward.png', frames: 30, w: 118, h: 149, frameMs: 1000 / 20,
    pivot: [0.24153, 0.82886], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 450, attach: true },
  'bg13-ward-off': { file: 'fx-briar-ward-off.png', frames: 14, w: 150, h: 174, frameMs: 450 / 14,
    pivot: [0.23, 0.72701], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true },
  'bg13-ward-hit': { file: 'fx-briar-ward-hit.png', frames: 10, w: 116, h: 151, frameMs: 340 / 10,
    pivot: [0.18966, 0.78808], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ss13-lantern-back': { file: 'fx-spore-seer-lantern-back.png', frames: 22, w: 233, h: 78, frameMs: 1500 / 22,
    pivot: [0.48176, 0.61218], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ss13-lantern-front': { file: 'fx-spore-seer-lantern-front.png', frames: 22, w: 302, h: 230, frameMs: 1500 / 22,
    pivot: [0.48096, 0.9163], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ss13-burst-back': { file: 'fx-spore-seer-burst-back.png', frames: 17, w: 290, h: 272, frameMs: 1100 / 17,
    pivot: [0.51724, 0.80423], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: false, layer: 'under' },
  'ss13-burst-front': { file: 'fx-spore-seer-burst-front.png', frames: 17, w: 259, h: 276, frameMs: 1100 / 17,
    pivot: [0.48649, 0.81069], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: false, pair: 'ss13-burst-back' },
  'ss13-haze-back': { file: 'fx-spore-seer-haze-back.png', frames: 19, w: 122, h: 118, frameMs: 1600 / 19,
    pivot: [0.50205, 0.80085], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'ss13-haze-front': { file: 'fx-spore-seer-haze-front.png', frames: 19, w: 108, h: 134, frameMs: 1600 / 19,
    pivot: [0.4838, 0.89925], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, pair: 'ss13-haze-back' },
  'ss13-shot': { file: 'fx-spore-seer-shot.png', frames: 8, w: 288, h: 74, frameMs: 50,
    scale: 0.5128, at: 'target', angle0: 0, bakedBloom: true },
  'bb13-venom': { file: 'fx-beetle-venom.png', frames: 18, w: 176, h: 155, frameMs: 1000 / 24,
    pivot: [0.46591, 0.86452], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'bb13-bite-back': { file: 'fx-beetle-bite-back.png', frames: 22, w: 252, h: 228, frameMs: 1000 / 20,
    pivot: [0.49306, 0.7807], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: false, layer: 'under' },
  'bb13-bite-front': { file: 'fx-beetle-bite-front.png', frames: 22, w: 262, h: 205, frameMs: 1000 / 20,
    pivot: [0.50095, 0.71707], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: false, pair: 'bb13-bite-back' },
  'bb13-blight-back': { file: 'fx-beetle-blight-back.png', frames: 17, w: 82, h: 125, frameMs: 1400 / 17,
    pivot: [0.46341, 0.848], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'bb13-blight-front': { file: 'fx-beetle-blight-front.png', frames: 17, w: 59, h: 118, frameMs: 1400 / 17,
    pivot: [0.54237, 0.99153], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, pair: 'bb13-blight-back' },
  'mw13-fade-back': { file: 'fx-wraith-fade-back.png', frames: 16, w: 198, h: 201, frameMs: 820 / 16,
    pivot: [0.5, 0.77736], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'mw13-fade-front': { file: 'fx-wraith-fade-front.png', frames: 16, w: 204, h: 211, frameMs: 820 / 16,
    pivot: [0.5, 0.78791], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, pair: 'mw13-fade-back' },
  'mw13-arrive-back': { file: 'fx-wraith-arrive-back.png', frames: 13, w: 229, h: 215, frameMs: 640 / 13,
    pivot: [0.50218, 0.77326], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'mw13-arrive-front': { file: 'fx-wraith-arrive-front.png', frames: 13, w: 231, h: 210, frameMs: 640 / 13,
    pivot: [0.50649, 0.78214], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, pair: 'mw13-arrive-back' },
  'mw13-scythe': { file: 'fx-wraith-scythe.png', frames: 14, w: 195, h: 162, frameMs: 600 / 14,
    pivot: [0.34615, 0.98457], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'mw13-reap-back': { file: 'fx-wraith-reap-back.png', frames: 26, w: 221, h: 209, frameMs: 920 / 26,
    pivot: [0.47285, 0.78947], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: false, layer: 'under' },
  'mw13-reap-front': { file: 'fx-wraith-reap-front.png', frames: 26, w: 216, h: 239, frameMs: 920 / 26,
    pivot: [0.42361, 0.74477], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: false, pair: 'mw13-reap-back' },
  'ds13-nails-back': { file: 'fx-shaman-nails-back.png', frames: 29, w: 199, h: 239, frameMs: 1800 / 29,
    pivot: [0.45226, 0.8682], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ds13-nails-front': { file: 'fx-shaman-nails-front.png', frames: 29, w: 274, h: 245, frameMs: 1800 / 29,
    pivot: [0.42701, 0.9449], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ds13-pin-on-back': { file: 'fx-shaman-pin-back.png', frames: 16, w: 165, h: 201, frameMs: 550 / 16,
    pivot: [0.81818, 0.85821], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'ds13-pin-on-front': { file: 'fx-shaman-pin-front.png', frames: 16, w: 286, h: 208, frameMs: 550 / 16,
    pivot: [0.6993, 0.8149], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'ds13-pin-on-back' },
  'ds13-pin-back': { file: 'fx-shaman-pinned-back.png', frames: 19, w: 170, h: 101, frameMs: 1600 / 19,
    pivot: [0.81765, 0.79703], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 550, attach: true, layer: 'under' },
  'ds13-pin-front': { file: 'fx-shaman-pinned-front.png', frames: 19, w: 172, h: 119, frameMs: 1600 / 19,
    pivot: [0.77326, 0.72689], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 550, attach: true, pair: 'ds13-pin-back' },
  'ds13-pin-off-back': { file: 'fx-shaman-free-back.png', frames: 12, w: 167, h: 133, frameMs: 1000 / 24,
    pivot: [0.81437, 0.85338], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'ds13-pin-off-front': { file: 'fx-shaman-free-front.png', frames: 12, w: 216, h: 118, frameMs: 1000 / 24,
    pivot: [0.61111, 0.7161], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'ds13-pin-off-back' },
  'ds13-chant-back': { file: 'fx-shaman-chant-back.png', frames: 30, w: 221, h: 194, frameMs: 1000 / 15,
    pivot: [0.5, 0.76804], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'ds13-chant-front': { file: 'fx-shaman-chant-front.png', frames: 30, w: 253, h: 198, frameMs: 1000 / 15,
    pivot: [0.5, 0.74747], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'ds13-chorus-back': { file: 'fx-shaman-chorus-back.png', frames: 22, w: 310, h: 273, frameMs: 900 / 22,
    pivot: [0.5, 0.80586], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'ds13-chorus-front': { file: 'fx-shaman-chorus-front.png', frames: 22, w: 310, h: 254, frameMs: 900 / 22,
    pivot: [0.5, 0.7874], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'ds13-mantle-on-back': { file: 'fx-shaman-mantle-on-back.png', frames: 8, w: 126, h: 140, frameMs: 350 / 8,
    pivot: [0.49802, 0.81786], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'ds13-mantle-on-front': { file: 'fx-shaman-mantle-on-front.png', frames: 8, w: 154, h: 157, frameMs: 350 / 8,
    pivot: [0.49838, 0.8121], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'ds13-mantle-on-back' },
  'ds13-mantle-back': { file: 'fx-shaman-mantle-back.png', frames: 17, w: 130, h: 142, frameMs: 1400 / 17,
    pivot: [0.49808, 0.82042], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 350, attach: true, layer: 'under' },
  'ds13-mantle-front': { file: 'fx-shaman-mantle-front.png', frames: 17, w: 97, h: 108, frameMs: 1400 / 17,
    pivot: [0.5232, 0.95833], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 350, attach: true, pair: 'ds13-mantle-back' },
  'ds13-mantle-off-back': { file: 'fx-shaman-mantle-off-back.png', frames: 10, w: 124, h: 140, frameMs: 1000 / 25,
    pivot: [0.49798, 0.81786], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'ds13-mantle-off-front': { file: 'fx-shaman-mantle-off-front.png', frames: 10, w: 93, h: 104, frameMs: 1000 / 25,
    pivot: [0.53495, 0.97596], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'ds13-mantle-off-back' },
  'wt13-pour-back': { file: 'fx-witch-pour-back.png', frames: 27, w: 232, h: 183, frameMs: 1000 / 18,
    pivot: [0.46983, 0.7459], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'wt13-pour-front': { file: 'fx-witch-pour-front.png', frames: 27, w: 199, h: 168, frameMs: 1000 / 18,
    pivot: [0.48744, 0.81845], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'wt13-fog-rise-back': { file: 'fx-witch-fog-rise-back.png', frames: 12, w: 298, h: 209, frameMs: 1000 / 20,
    pivot: [0.5, 0.59569], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'wt13-fog-rise-front': { file: 'fx-witch-fog-rise-front.png', frames: 12, w: 278, h: 158, frameMs: 1000 / 20,
    pivot: [0.5, 0.49684], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, pair: 'wt13-fog-rise-back' },
  'wt13-fog-back': { file: 'fx-witch-fog-back.png', frames: 22, w: 302, h: 216, frameMs: 1800 / 22,
    pivot: [0.5, 0.56713], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'wt13-fog-front': { file: 'fx-witch-fog-front.png', frames: 22, w: 278, h: 160, frameMs: 1800 / 22,
    pivot: [0.5, 0.50313], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, pair: 'wt13-fog-back' },
  'wt13-fog-sink-back': { file: 'fx-witch-fog-sink-back.png', frames: 11, w: 298, h: 214, frameMs: 600 / 11,
    pivot: [0.5, 0.56776], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'wt13-fog-sink-front': { file: 'fx-witch-fog-sink-front.png', frames: 11, w: 278, h: 157, frameMs: 600 / 11,
    pivot: [0.5, 0.49363], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, pair: 'wt13-fog-sink-back' },
  'wt13-spin-back': { file: 'fx-witch-spin-back.png', frames: 35, w: 145, h: 150, frameMs: 2200 / 35,
    pivot: [0.22069, 1.36333], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'wt13-spin-front': { file: 'fx-witch-spin-front.png', frames: 35, w: 164, h: 138, frameMs: 2200 / 35,
    pivot: [0.2439, 1.53261], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'wt13-web-on-back': { file: 'fx-witch-web-on-back.png', frames: 14, w: 253, h: 268, frameMs: 1000 / 28,
    pivot: [0.49605, 0.8041], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'wt13-web-on-front': { file: 'fx-witch-web-on-front.png', frames: 14, w: 203, h: 211, frameMs: 1000 / 28,
    pivot: [0.5, 0.8128], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'wt13-web-on-back' },
  'wt13-web-back': { file: 'fx-witch-web-back.png', frames: 22, w: 191, h: 218, frameMs: 1800 / 22,
    pivot: [0.5, 0.81422], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'wt13-web-front': { file: 'fx-witch-web-front.png', frames: 22, w: 168, h: 168, frameMs: 1800 / 22,
    pivot: [0.49702, 0.8006], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, pair: 'wt13-web-back' },
  'wt13-web-off-back': { file: 'fx-witch-web-off-back.png', frames: 12, w: 194, h: 220, frameMs: 550 / 12,
    pivot: [0.50258, 0.78864], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'wt13-web-off-front': { file: 'fx-witch-web-off-front.png', frames: 12, w: 168, h: 187, frameMs: 550 / 12,
    pivot: [0.49702, 0.82086], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'wt13-web-off-back' },
  'se13-scroll-back': { file: 'fx-examiner-scroll-back.png', frames: 30, w: 240, h: 153, frameMs: 1000 / 15,
    pivot: [0.53125, 0.7451], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'se13-scroll-front': { file: 'fx-examiner-scroll-front.png', frames: 30, w: 274, h: 241, frameMs: 1000 / 15,
    pivot: [0.46898, 0.96266], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'se13-decree-back': { file: 'fx-examiner-decree-back.png', frames: 20, w: 328, h: 266, frameMs: 820 / 20,
    pivot: [0.49695, 0.78571], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'se13-decree-front': { file: 'fx-examiner-decree-front.png', frames: 20, w: 327, h: 262, frameMs: 820 / 20,
    pivot: [0.49541, 0.77863], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'se13-band-on-back': { file: 'fx-examiner-band-on-back.png', frames: 9, w: 123, h: 119, frameMs: 1000 / 25,
    pivot: [0.5, 0.78151], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'se13-band-on-front': { file: 'fx-examiner-band-on-front.png', frames: 9, w: 175, h: 146, frameMs: 1000 / 25,
    pivot: [0.5, 0.79452], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'se13-band-on-back' },
  'se13-band-back': { file: 'fx-examiner-band-back.png', frames: 36, w: 121, h: 147, frameMs: 1000 / 12,
    pivot: [0.5, 0.82313], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 360, attach: true, layer: 'under' },
  'se13-band-front': { file: 'fx-examiner-band-front.png', frames: 36, w: 107, h: 124, frameMs: 1000 / 12,
    pivot: [0.5, 0.84677], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 360, attach: true, pair: 'se13-band-back' },
  'se13-band-off-back': { file: 'fx-examiner-band-off-back.png', frames: 9, w: 122, h: 117, frameMs: 1000 / 25,
    pivot: [0.5041, 0.77778], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'se13-band-off-front': { file: 'fx-examiner-band-off-front.png', frames: 9, w: 121, h: 109, frameMs: 1000 / 25,
    pivot: [0.50826, 0.88991], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'se13-band-off-back' },
  // Regulus, the weekly boss: painted by his own scene (pages/battle/regulus-strips.ts), not by the FX layer. Drawn 2026-12-27 (tools/sprites/hd/regulus.py, regulushit.py)
  'rg14-verdict-back': { file: 'fx-regulus-verdict-back.png', frames: 30, w: 263, h: 214, frameMs: 1000 / 30,
    pivot: [0.5, 0.76694], scale: 8 / 15, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-verdict-front': { file: 'fx-regulus-verdict-front.png', frames: 30, w: 226, h: 148, frameMs: 1000 / 30,
    pivot: [0.47566, 0.69679], scale: 8 / 15, bakedBloom: true, at: 'target', pair: 'rg14-verdict-back' },
  'rg14-doom-back': { file: 'fx-regulus-doom-back.png', frames: 30, w: 186, h: 168, frameMs: 1000 / 30,
    pivot: [0.49933, 0.78274], scale: 8 / 15, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-doom-front': { file: 'fx-regulus-doom-front.png', frames: 30, w: 160, h: 106, frameMs: 1000 / 30,
    pivot: [0.51797, 0.6934], scale: 8 / 15, bakedBloom: true, at: 'target', pair: 'rg14-doom-back' },
  'rg14-lance-fall-back': { file: 'fx-regulus-lance-fall-back.png', frames: 23, w: 450, h: 333, frameMs: 50,
    pivot: [0.5, 0.75976], scale: 2 / 3, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-lance-fall-front': { file: 'fx-regulus-lance-fall-front.png', frames: 23, w: 480, h: 329, frameMs: 50,
    pivot: [0.5, 0.75684], scale: 2 / 3, bakedBloom: true, at: 'target', pair: 'rg14-lance-fall-back' },
  'rg14-doom-fall-back': { file: 'fx-regulus-doom-fall-back.png', frames: 17, w: 345, h: 292, frameMs: 50,
    pivot: [0.49928, 0.73116], scale: 8 / 15, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-doom-fall-front': { file: 'fx-regulus-doom-fall-front.png', frames: 17, w: 388, h: 189, frameMs: 50,
    pivot: [0.50322, 0.71693], scale: 8 / 15, bakedBloom: true, at: 'target', pair: 'rg14-doom-fall-back' },
  'rg14-cut-back': { file: 'fx-regulus-cut-back.png', frames: 14, w: 204, h: 199, frameMs: 40,
    pivot: [0.51103, 0.69849], scale: 8 / 15, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-cut-front': { file: 'fx-regulus-cut-front.png', frames: 14, w: 245, h: 172, frameMs: 40,
    pivot: [0.54796, 0.79651], scale: 8 / 15, bakedBloom: true, at: 'target', pair: 'rg14-cut-back' },
  'rg14-stake-back': { file: 'fx-regulus-stake-back.png', frames: 15, w: 331, h: 287, frameMs: 760 / 15,
    pivot: [0.50982, 0.82056], scale: 8 / 15, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-stake-front': { file: 'fx-regulus-stake-front.png', frames: 15, w: 313, h: 172, frameMs: 760 / 15,
    pivot: [0.53594, 0.75291], scale: 8 / 15, bakedBloom: true, at: 'target', pair: 'rg14-stake-back' },
  'rg14-awaken-back': { file: 'fx-regulus-awaken-back.png', frames: 23, w: 597, h: 483, frameMs: 1300 / 23,
    pivot: [0.50084, 0.51863], scale: 8 / 9, bakedBloom: true, at: 'target', layer: 'under' },
  'rg14-awaken-front': { file: 'fx-regulus-awaken-front.png', frames: 23, w: 574, h: 326, frameMs: 1300 / 23,
    pivot: [0.47561, 0.28681], scale: 8 / 9, bakedBloom: true, at: 'target', pair: 'rg14-awaken-back' },
  'rg14-base-ruby': { file: 'fx-regulus-base-ruby.png', frames: 29, w: 235, h: 113, frameMs: 2400 / 29,
    pivot: [0.49894, 0.59735], scale: 8 / 15, bakedBloom: true, at: 'target' },
  'rg14-base-gold': { file: 'fx-regulus-base-gold.png', frames: 29, w: 235, h: 116, frameMs: 2400 / 29,
    pivot: [0.49894, 0.60776], scale: 8 / 15, bakedBloom: true, at: 'target' },
  'rg14-runway': { file: 'fx-regulus-runway.png', frames: 18, w: 200, h: 112, frameMs: 1200 / 18,
    pivot: [-0.0025, 0.50223], scale: 8 / 15, bakedBloom: true, at: 'target' },
  'rg14-trail-gold': { file: 'fx-regulus-trail-gold.png', frames: 10, w: 338, h: 84, frameMs: 50,
    pivot: [0.88609, 0.5], scale: 8 / 15, bakedBloom: true, at: 'target' },
  'rg14-trail-ruby': { file: 'fx-regulus-trail-ruby.png', frames: 10, w: 339, h: 84, frameMs: 50,
    pivot: [0.88348, 0.5], scale: 8 / 15, bakedBloom: true, at: 'target' },
  'rg14-corona': { file: 'fx-regulus-corona.png', frames: 24, w: 438, h: 469, frameMs: 1600 / 24,
    pivot: [0.50913, 0.5032], scale: 2 / 3, bakedBloom: true, at: 'target' },
  'rg14-aureole': { file: 'fx-regulus-aureole.png', frames: 1, w: 560, h: 559, frameMs: 100,
    pivot: [0.5, 0.50089], scale: 4 / 9, bakedBloom: true, at: 'self' },
  'rg14-muzzle': { file: 'fx-regulus-muzzle.png', frames: 13, w: 203, h: 187, frameMs: 420 / 13,
    pivot: [0.46305, 0.50802], scale: 2 / 3, bakedBloom: true, at: 'target' },
  'rg14-break-ruby': { file: 'fx-regulus-break-ruby.png', frames: 20, w: 380, h: 359, frameMs: 50,
    pivot: [0.49737, 0.61003], scale: 2 / 3, bakedBloom: true, at: 'target' },
  'rg14-break-gold': { file: 'fx-regulus-break-gold.png', frames: 20, w: 380, h: 361, frameMs: 50,
    pivot: [0.49737, 0.61219], scale: 2 / 3, bakedBloom: true, at: 'target' },
} satisfies Record<string, FxDef>);

Object.assign(FX, {
  'cf-blister': { file: 'fx-fa-blister.png', frames: 14, w: 160, h: 160, frameMs: 45,
    at: 'target', fitCells: 1.38, dy: -12 },
  'cf-moon-charge': { file: 'fx-fa-moon-charge.png', frames: 24, w: 192, h: 192, frameMs: 75,
    at: 'self', attach: true, fitCells: 1.85, dx: 20, dy: -65, blend: 'add' },
  'cf-snare': { file: 'fx-fa-snare.png', frames: 20, w: 176, h: 176, frameMs: 59,
    at: 'target', fitCells: 1.38, pivot: [.5, .85], dy: 28.5 },
  'cf-gore': { file: 'fx-fa-gore.png', frames: 16, w: 280, h: 192, frameMs: 34,
    at: 'self', groundArea: 'FRONT_3X3', fitCells: 3.25, dy: -24 },
  'cf-red-charge': { file: 'fx-fa-red-charge.png', frames: 22, w: 192, h: 192, frameMs: 100,
    at: 'self', attach: true, fitCells: 2.45, dx: 33, dy: -96, blend: 'add' },
  'cf-bellow': { file: 'fx-fa-bellow.png', frames: 21, w: 300, h: 224, frameMs: 44,
    at: 'self', fitCells: 5.35, dx: 33, dy: -76 },
  'cf-rend': { file: 'fx-fa-rend.png', frames: 16, w: 280, h: 192, frameMs: 36,
    at: 'self', groundArea: 'FRONT_3X3', fitCells: 3.65, dy: -34 },
  'cf-fever': { file: 'fx-fa-fever.png', frames: 24, w: 220, h: 220, frameMs: 65,
    at: 'target', fitCells: 2.52, attach: true, layer: 'under', pivot: [.5, .81], dy: 28.5, blend: 'add' },
} satisfies Record<string, FxDef>);

// Boss skills with real light, round 12 (tools/sprites/hd/): the three ascension guardians
Object.assign(FX, {
  'ae12-call-back': { file: 'fx-aegis-wall-call-back.png', frames: 40, w: 432, h: 537, frameMs: 1000 / 16,
    pivot: [0.50231, 0.81937], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ae12-call-front': { file: 'fx-aegis-wall-call-front.png', frames: 40, w: 401, h: 522, frameMs: 1000 / 16,
    pivot: [0.51122, 0.84291], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ae12-wall-on-back': { file: 'fx-aegis-wall-on-back.png', frames: 12, w: 581, h: 495, frameMs: 1000 / 24,
    pivot: [0.49914, 0.78586], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ae12-wall-on-front': { file: 'fx-aegis-wall-on-front.png', frames: 12, w: 390, h: 264, frameMs: 1000 / 24,
    pivot: [0.54103, 0.71212], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, pair: 'ae12-wall-on-back' },
  'ae12-wall-back': { file: 'fx-aegis-wall-hold-back.png', frames: 24, w: 362, h: 457, frameMs: 1000 / 10,
    pivot: [0.49724, 0.83807], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'ae12-wall-front': { file: 'fx-aegis-wall-hold-front.png', frames: 24, w: 357, h: 329, frameMs: 1000 / 10,
    pivot: [0.5042, 0.769], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, delayMs: 500, attach: true, pair: 'ae12-wall-back' },
  'ae12-wall-off-back': { file: 'fx-aegis-wall-off-back.png', frames: 16, w: 362, h: 469, frameMs: 1000 / 20,
    pivot: [0.5, 0.84222], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ae12-wall-off-front': { file: 'fx-aegis-wall-off-front.png', frames: 16, w: 363, h: 276, frameMs: 1000 / 20,
    pivot: [0.50138, 0.72464], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, pair: 'ae12-wall-off-back' },
  'ae12-wall-hit': { file: 'fx-aegis-wall-hit.png', frames: 11, w: 168, h: 185, frameMs: 400 / 11,
    pivot: [0.42262, 0.46216], scale: 4 / 9, bakedBloom: true, at: 'self', dx: 165, dy: -40, attach: true },
  'ae12-seal-back': { file: 'fx-aegis-doors-seal-back.png', frames: 32, w: 268, h: 188, frameMs: 1800 / 32,
    pivot: [0.5, 0.70745], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_3X2', groundFromBodyFront: true, dy: 27.25, attach: false, layer: 'under' },
  'ae12-seal-front': { file: 'fx-aegis-doors-seal-front.png', frames: 32, w: 123, h: 319, frameMs: 1800 / 32,
    pivot: [0.5122, 0.89655], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_3X2', groundFromBodyFront: true, dy: 27.25, attach: false },
  'ae12-doors-back': { file: 'fx-aegis-doors-open-back.png', frames: 31, w: 493, h: 561, frameMs: 1300 / 31,
    pivot: [0.49899, 0.8057], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_3X2', groundFromBodyFront: true, dy: 27.25, attach: false, layer: 'under' },
  'ae12-doors-front': { file: 'fx-aegis-doors-open-front.png', frames: 31, w: 489, h: 266, frameMs: 1300 / 31,
    pivot: [0.50511, 0.73684], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_3X2', groundFromBodyFront: true, dy: 27.25, attach: false },
  'ae12-tip': { file: 'fx-aegis-doors-tip.png', frames: 36, w: 250, h: 229, frameMs: 1000 / 20,
    pivot: [0.5, 0.50655], scale: 4 / 9, bakedBloom: true, at: 'self', anchor: 'judgementTip', attach: true },
  'ae12-forge-back': { file: 'fx-aegis-lance-forge-back.png', frames: 45, w: 645, h: 311, frameMs: 1000 / 15,
    pivot: [0.13643, 0.86174], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ae12-forge-front': { file: 'fx-aegis-lance-forge-front.png', frames: 45, w: 650, h: 313, frameMs: 1000 / 15,
    pivot: [0.13846, 1.01278], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ae12-river-back': { file: 'fx-aegis-lance-river-back.png', frames: 48, w: 720, h: 493, frameMs: 1000 / 20,
    pivot: [0, 0.49493], scale: 2 / 3, bakedBloom: true, at: 'self', dx: 282.5, dy: -180.25, toBoardEdge: true, attach: true, layer: 'under' },
  'ae12-river-front': { file: 'fx-aegis-lance-river-front.png', frames: 48, w: 720, h: 476, frameMs: 1000 / 20,
    pivot: [0, 0.5], scale: 2 / 3, bakedBloom: true, at: 'self', dx: 282.5, dy: -180.25, toBoardEdge: true, attach: true },
  'ae12-recoil-back': { file: 'fx-aegis-lance-recoil-back.png', frames: 36, w: 445, h: 390, frameMs: 1000 / 15,
    pivot: [0.40674, 0.67436], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ae12-recoil-front': { file: 'fx-aegis-lance-recoil-front.png', frames: 36, w: 613, h: 489, frameMs: 1000 / 15,
    pivot: [0.28059, 0.82004], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ae12-struck': { file: 'fx-aegis-struck.png', frames: 13, w: 212, h: 203, frameMs: 450 / 13,
    pivot: [0.45283, 0.5], scale: 4 / 9, bakedBloom: true, at: 'target', dy: -18 },
  'jc12-mark-back': { file: 'fx-jade-paw-mark-back.png', frames: 26, w: 222, h: 225, frameMs: 1000 / 20,
    pivot: [0.53604, 0.50222], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', groundFromBodyFront: true, dy: 27.25, attach: false, layer: 'under' },
  'jc12-mark-front': { file: 'fx-jade-paw-mark-front.png', frames: 26, w: 307, h: 229, frameMs: 1000 / 20,
    pivot: [0.50163, 0.49782], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', groundFromBodyFront: true, dy: 27.25, attach: false },
  'jc12-slam-back': { file: 'fx-jade-paw-slam-back.png', frames: 31, w: 446, h: 381, frameMs: 1300 / 31,
    pivot: [0.47982, 0.51706], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', groundFromBodyFront: true, dy: 27.25, attach: false, layer: 'under' },
  'jc12-slam-front': { file: 'fx-jade-paw-slam-front.png', frames: 31, w: 462, h: 289, frameMs: 1300 / 31,
    pivot: [0.48485, 0.51211], scale: 2 / 3, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', groundFromBodyFront: true, dy: 27.25, attach: false },
  'jc12-paw-near': { file: 'fx-jade-paw-glow.png', frames: 26, w: 138, h: 149, frameMs: 1000 / 20,
    pivot: [0.47101, 0.48993], scale: 4 / 9, bakedBloom: true, at: 'self', attach: true },
  'jc12-paw-far': { file: 'fx-jade-paw-glow.png', frames: 26, w: 138, h: 149, frameMs: 1000 / 20,
    pivot: [0.47101, 0.48993], scale: 4 / 9, bakedBloom: true, at: 'self', attach: true },
  'jc12-crouch-back': { file: 'fx-jade-pounce-crouch-back.png', frames: 24, w: 501, h: 275, frameMs: 1000 / 20,
    pivot: [0.51297, 0.62182], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'jc12-crouch-front': { file: 'fx-jade-pounce-crouch-front.png', frames: 24, w: 481, h: 189, frameMs: 1000 / 20,
    pivot: [0.51559, 0.48677], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'jc12-target-back': { file: 'fx-jade-pounce-mark-back.png', frames: 24, w: 370, h: 199, frameMs: 1000 / 20,
    pivot: [0.5, 0.56784], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'jc12-target-front': { file: 'fx-jade-pounce-mark-front.png', frames: 24, w: 330, h: 95, frameMs: 1000 / 20,
    pivot: [0.48485, 0.14737], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, pair: 'jc12-target-back' },
  'jc12-trail': { file: 'fx-jade-pounce-trail.png', frames: 14, w: 509, h: 189, frameMs: 600 / 14,
    pivot: [0.84283, 0.50265], scale: 2 / 3, bakedBloom: true, at: 'self', dy: -113, attach: true, followFacing: true, layer: 'under' },
  'jc12-land-back': { file: 'fx-jade-pounce-land-back.png', frames: 30, w: 800, h: 561, frameMs: 1000 / 20,
    pivot: [0.5, 0.74332], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'jc12-land-front': { file: 'fx-jade-pounce-land-front.png', frames: 30, w: 782, h: 351, frameMs: 1000 / 20,
    pivot: [0.48849, 0.5584], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'jc12-breath-back': { file: 'fx-jade-roar-gather-back.png', frames: 24, w: 786, h: 470, frameMs: 1000 / 15,
    pivot: [0.50763, 0.85106], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'jc12-breath-front': { file: 'fx-jade-roar-gather-front.png', frames: 24, w: 642, h: 359, frameMs: 1000 / 15,
    pivot: [0.37695, 0.87465], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'jc12-roar-back': { file: 'fx-jade-roar-call-back.png', frames: 33, w: 1032, h: 527, frameMs: 1000 / 20,
    pivot: [0.39922, 0.77799], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'jc12-roar-front': { file: 'fx-jade-roar-call-front.png', frames: 33, w: 862, h: 539, frameMs: 1000 / 20,
    pivot: [0.28074, 0.76067], scale: 2 / 3, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'jc12-fury-on-back': { file: 'fx-jade-fury-on-back.png', frames: 12, w: 427, h: 422, frameMs: 1000 / 24,
    pivot: [0.50117, 0.79858], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'jc12-fury-on-front': { file: 'fx-jade-fury-on-front.png', frames: 12, w: 372, h: 373, frameMs: 1000 / 24,
    pivot: [0.5, 0.80161], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'jc12-fury-on-back' },
  'jc12-fury-back': { file: 'fx-jade-fury-back.png', frames: 24, w: 385, h: 367, frameMs: 1000 / 20,
    pivot: [0.48571, 0.91826], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'jc12-fury-front': { file: 'fx-jade-fury-front.png', frames: 24, w: 374, h: 374, frameMs: 1000 / 20,
    pivot: [0.5, 0.79947], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, pair: 'jc12-fury-back' },
  'jc12-fury-off-back': { file: 'fx-jade-fury-off-back.png', frames: 10, w: 383, h: 341, frameMs: 1000 / 20,
    pivot: [0.48303, 0.98534], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'jc12-fury-off-front': { file: 'fx-jade-fury-off-front.png', frames: 10, w: 370, h: 373, frameMs: 1000 / 20,
    pivot: [0.5027, 0.79893], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'jc12-fury-off-back' },
  'jc12-dread-on-back': { file: 'fx-jade-dread-on-back.png', frames: 12, w: 186, h: 212, frameMs: 1000 / 24,
    pivot: [0.50269, 0.80896], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'jc12-dread-on-front': { file: 'fx-jade-dread-on-front.png', frames: 12, w: 135, h: 178, frameMs: 1000 / 24,
    pivot: [0.5, 0.85674], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'jc12-dread-on-back' },
  'jc12-dread-back': { file: 'fx-jade-dread-back.png', frames: 18, w: 165, h: 129, frameMs: 1000 / 15,
    pivot: [0.5, 0.74031], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'jc12-dread-front': { file: 'fx-jade-dread-front.png', frames: 18, w: 135, h: 115, frameMs: 1000 / 15,
    pivot: [0.5, 0.79565], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, pair: 'jc12-dread-back' },
  'jc12-dread-off-back': { file: 'fx-jade-dread-off-back.png', frames: 8, w: 164, h: 117, frameMs: 1000 / 20,
    pivot: [0.49695, 0.71368], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'jc12-dread-off-front': { file: 'fx-jade-dread-off-front.png', frames: 8, w: 144, h: 105, frameMs: 1000 / 20,
    pivot: [0.49653, 0.76667], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'jc12-dread-off-back' },
  'jc12-struck': { file: 'fx-jade-struck.png', frames: 13, w: 204, h: 188, frameMs: 450 / 13,
    pivot: [0.45098, 0.49202], scale: 4 / 9, bakedBloom: true, at: 'target', dy: -18 },
  'so12-gaze': { file: 'fx-solar-gaze.png', frames: 48, w: 454, h: 452, frameMs: 1000 / 16,
    pivot: [0.5, 0.5], scale: 2 / 3, bakedBloom: true, at: 'self', anchor: 'eye', attach: true },
  'so12-seal-back': { file: 'fx-solar-dial-seal-back.png', frames: 38, w: 337, h: 166, frameMs: 1000 / 20,
    pivot: [0.5, 0.54819], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'so12-seal-front': { file: 'fx-solar-dial-seal-front.png', frames: 38, w: 173, h: 363, frameMs: 1000 / 20,
    pivot: [0.48844, 0.91185], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, pair: 'so12-seal-back' },
  'so12-noon-back': { file: 'fx-solar-dial-noon-back.png', frames: 26, w: 288, h: 411, frameMs: 1100 / 26,
    pivot: [0.5, 0.83698], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'so12-noon-front': { file: 'fx-solar-dial-noon-front.png', frames: 26, w: 306, h: 414, frameMs: 1100 / 26,
    pivot: [0.50327, 0.8285], scale: 2 / 3, bakedBloom: true, at: 'target', dy: 27.25, pair: 'so12-noon-back' },
  'so12-rod': { file: 'fx-solar-rod.png', frames: 18, w: 900, h: 170, frameMs: 650 / 18,
    pivot: [0, 0.5], bakedBloom: true, at: 'self', anchor: 'eye', fitCells: 11.25, attach: false },
  'so12-lens': { file: 'fx-solar-lens.png', frames: 18, w: 379, h: 315, frameMs: 650 / 18,
    pivot: [0.46174, 0.50794], scale: 2 / 3, bakedBloom: true, at: 'self', anchor: 'eye', attach: false },
  'so12-furrow-back': { file: 'fx-solar-furrow-back.png', frames: 29, w: 760, h: 147, frameMs: 1300 / 29,
    pivot: [0, 0.72109], scale: 2 / 3, bakedBloom: true, at: 'self', dx: 150, dy: 27.25, toBoardEdge: true, attach: false, layer: 'under' },
  'so12-furrow-front': { file: 'fx-solar-furrow-front.png', frames: 29, w: 760, h: 124, frameMs: 1300 / 29,
    pivot: [0, 0.82258], scale: 2 / 3, bakedBloom: true, at: 'self', dx: 150, dy: 27.25, toBoardEdge: true, attach: false, pair: 'so12-furrow-back' },
  'so12-eclipse-back': { file: 'fx-solar-eclipse-rise-back.png', frames: 45, w: 760, h: 700, frameMs: 1000 / 15,
    pivot: [0.5, 0.5], scale: 2 / 3, bakedBloom: true, at: 'self', anchor: 'eye', attach: true, layer: 'under' },
  'so12-eclipse-front': { file: 'fx-solar-eclipse-rise-front.png', frames: 45, w: 354, h: 203, frameMs: 1000 / 15,
    pivot: [0.92655, 0.18719], scale: 2 / 3, bakedBloom: true, at: 'self', anchor: 'eye', attach: true },
  'so12-total-back': { file: 'fx-solar-eclipse-total-back.png', frames: 43, w: 856, h: 760, frameMs: 2700 / 43,
    pivot: [0.5, 0.5], scale: 2 / 3, bakedBloom: true, at: 'self', anchor: 'eye', attach: true, layer: 'under' },
  'so12-total-front': { file: 'fx-solar-eclipse-total-front.png', frames: 43, w: 486, h: 465, frameMs: 2700 / 43,
    pivot: [0.5, 0.49032], scale: 2 / 3, bakedBloom: true, at: 'self', anchor: 'eye', attach: true },
  'so12-sentence-back': { file: 'fx-solar-sentence-back.png', frames: 23, w: 289, h: 483, frameMs: 950 / 23,
    pivot: [0.5, 0.86128], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'so12-sentence-front': { file: 'fx-solar-sentence-front.png', frames: 23, w: 269, h: 472, frameMs: 950 / 23,
    pivot: [0.54461, 0.87924], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, pair: 'so12-sentence-back' },
} satisfies Record<string, FxDef>);

// Boss skills with real light, round 11 (tools/sprites/hd/): the skills round 10 left
Object.assign(FX, {
  'aw11-gather-back': { file: 'fx-alpha-howl-gather-back.png', frames: 30, w: 596, h: 425, frameMs: 1000 / 15,
    pivot: [0.5, 0.78824], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'aw11-gather-front': { file: 'fx-alpha-howl-gather-front.png', frames: 30, w: 525, h: 277, frameMs: 1000 / 15,
    pivot: [0.49905, 0.84116], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'aw11-howl-back': { file: 'fx-alpha-howl-call-back.png', frames: 30, w: 740, h: 488, frameMs: 1000 / 20,
    pivot: [0.43716, 0.76844], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'aw11-howl-front': { file: 'fx-alpha-howl-call-front.png', frames: 30, w: 535, h: 392, frameMs: 1000 / 20,
    pivot: [0.4215, 0.74235], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'aw11-mantle-on-back': { file: 'fx-alpha-mantle-on-back.png', frames: 10, w: 216, h: 204, frameMs: 1000 / 25,
    pivot: [0.5625, 0.81863], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'aw11-mantle-on-front': { file: 'fx-alpha-mantle-on-front.png', frames: 10, w: 158, h: 93, frameMs: 1000 / 25,
    pivot: [0.76266, 1.33333], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'aw11-mantle-on-back' },
  'aw11-mantle-back': { file: 'fx-alpha-mantle-back.png', frames: 24, w: 216, h: 195, frameMs: 1000 / 20,
    pivot: [0.5625, 0.85641], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 400, attach: true, layer: 'under' },
  'aw11-mantle-front': { file: 'fx-alpha-mantle-front.png', frames: 24, w: 158, h: 92, frameMs: 1000 / 20,
    pivot: [0.75633, 1.32609], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 400, attach: true, pair: 'aw11-mantle-back' },
  'aw11-mantle-off-back': { file: 'fx-alpha-mantle-off-back.png', frames: 11, w: 215, h: 194, frameMs: 450 / 11,
    pivot: [0.56512, 0.85567], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'aw11-mantle-off-front': { file: 'fx-alpha-mantle-off-front.png', frames: 11, w: 151, h: 94, frameMs: 450 / 11,
    pivot: [0.75166, 1.32979], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'aw11-mantle-off-back' },
  'aw11-claw': { file: 'fx-alpha-claw.png', frames: 22, w: 568, h: 327, frameMs: 750 / 22,
    pivot: [0.63908, 0.62997], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25 },
  'et11-ring-back': { file: 'fx-elder-treant-ring-back.png', frames: 45, w: 422, h: 429, frameMs: 1000 / 15,
    pivot: [0.5, 0.7704], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'et11-ring-front': { file: 'fx-elder-treant-ring-front.png', frames: 45, w: 434, h: 317, frameMs: 1000 / 15,
    pivot: [0.5, 0.70505], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'et11-ring-open-back': { file: 'fx-elder-treant-ring-open-back.png', frames: 22, w: 559, h: 458, frameMs: 1000 / 20,
    pivot: [0.49911, 0.75], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'et11-ring-open-front': { file: 'fx-elder-treant-ring-open-front.png', frames: 22, w: 540, h: 374, frameMs: 1000 / 20,
    pivot: [0.53148, 0.70187], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'et11-bud-back': { file: 'fx-elder-treant-bud-back.png', frames: 36, w: 313, h: 305, frameMs: 1000 / 24,
    pivot: [0.5, 0.74098], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, layer: 'under' },
  'et11-bud-front': { file: 'fx-elder-treant-bud-front.png', frames: 36, w: 317, h: 219, frameMs: 1000 / 24,
    pivot: [0.48107, 0.71689], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, pair: 'et11-bud-back' },
  'et11-guard-gather-back': { file: 'fx-elder-treant-guard-gather-back.png', frames: 20, w: 473, h: 230, frameMs: 1000 / 20,
    pivot: [0.52643, 0.69565], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'et11-guard-gather-front': { file: 'fx-elder-treant-guard-gather-front.png', frames: 20, w: 442, h: 176, frameMs: 1000 / 20,
    pivot: [0.44344, 0.5], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'et11-guard-on-back': { file: 'fx-elder-treant-guard-on-back.png', frames: 12, w: 382, h: 358, frameMs: 1000 / 24,
    pivot: [0.4928, 0.82263], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'et11-guard-on-front': { file: 'fx-elder-treant-guard-on-front.png', frames: 12, w: 333, h: 228, frameMs: 1000 / 24,
    pivot: [0.42417, 0.71711], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'et11-guard-on-back' },
  'et11-guard-back': { file: 'fx-elder-treant-guard-back.png', frames: 20, w: 386, h: 354, frameMs: 1600 / 20,
    pivot: [0.49547, 0.83192], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, layer: 'under' },
  'et11-guard-front': { file: 'fx-elder-treant-guard-front.png', frames: 20, w: 303, h: 241, frameMs: 1600 / 20,
    pivot: [0.46287, 0.73237], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 500, attach: true, pair: 'et11-guard-back' },
  'et11-guard-off-back': { file: 'fx-elder-treant-guard-off-back.png', frames: 16, w: 389, h: 356, frameMs: 1000 / 20,
    pivot: [0.49165, 0.82444], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'et11-guard-off-front': { file: 'fx-elder-treant-guard-off-front.png', frames: 16, w: 447, h: 320, frameMs: 1000 / 20,
    pivot: [0.51734, 0.77656], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'et11-guard-off-back' },
  'sh11-moonrise-back': { file: 'fx-sicklehorn-moonrise-back.png', frames: 27, w: 506, h: 388, frameMs: 1000 / 15,
    pivot: [0.5, 0.78737], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'sh11-moonrise-front': { file: 'fx-sicklehorn-moonrise-front.png', frames: 27, w: 420, h: 360, frameMs: 1000 / 15,
    pivot: [0.48571, 0.82639], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'sh11-snare-on-back': { file: 'fx-sicklehorn-snare-on-back.png', frames: 11, w: 323, h: 317, frameMs: 450 / 11,
    pivot: [0.50155, 0.76656], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'sh11-snare-on-front': { file: 'fx-sicklehorn-snare-on-front.png', frames: 11, w: 339, h: 320, frameMs: 450 / 11,
    pivot: [0.47493, 0.8], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'sh11-snare-on-back' },
  'sh11-snare-back': { file: 'fx-sicklehorn-snare-back.png', frames: 24, w: 323, h: 316, frameMs: 1000 / 16,
    pivot: [0.50155, 0.76582], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 450, attach: true, layer: 'under' },
  'sh11-snare-front': { file: 'fx-sicklehorn-snare-front.png', frames: 24, w: 268, h: 299, frameMs: 1000 / 16,
    pivot: [0.47761, 0.79264], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25, delayMs: 450, attach: true, pair: 'sh11-snare-back' },
  'sh11-snare-off-back': { file: 'fx-sicklehorn-snare-off-back.png', frames: 14, w: 323, h: 315, frameMs: 600 / 14,
    pivot: [0.50155, 0.76508], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'sh11-snare-off-front': { file: 'fx-sicklehorn-snare-off-front.png', frames: 14, w: 353, h: 303, frameMs: 600 / 14,
    pivot: [0.49575, 0.78878], scale: 1 / 3, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'sh11-snare-off-back' },
  'sh11-lower-back': { file: 'fx-sicklehorn-gore-lower-back.png', frames: 20, w: 307, h: 269, frameMs: 1000 / 20,
    pivot: [0.37459, 0.74721], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'sh11-lower-front': { file: 'fx-sicklehorn-gore-lower-front.png', frames: 20, w: 378, h: 266, frameMs: 1000 / 20,
    pivot: [0.43651, 0.81579], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'sh11-gore-back': { file: 'fx-sicklehorn-gore-back.png', frames: 28, w: 389, h: 403, frameMs: 1150 / 28,
    pivot: [0.47237, 0.634], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25, layer: 'under' },
  'sh11-gore-front': { file: 'fx-sicklehorn-gore-front.png', frames: 28, w: 557, h: 391, frameMs: 1150 / 28,
    pivot: [0.45018, 0.6867], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25 },
  'fo11-maw-warn-back': { file: 'fx-oblivion-maw-warn-back.png', frames: 25, w: 301, h: 347, frameMs: 1400 / 25,
    pivot: [0.49003, 0.5072], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', dy: 27.25, layer: 'under' },
  'fo11-maw-warn-front': { file: 'fx-oblivion-maw-warn-front.png', frames: 25, w: 285, h: 305, frameMs: 1400 / 25,
    pivot: [0.5, 0.46885], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', dy: 27.25 },
  'fo11-maw-back': { file: 'fx-oblivion-maw-back.png', frames: 29, w: 559, h: 477, frameMs: 1200 / 29,
    pivot: [0.49911, 0.58071], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', dy: 27.25, layer: 'under' },
  'fo11-maw-front': { file: 'fx-oblivion-maw-front.png', frames: 29, w: 598, h: 417, frameMs: 1200 / 29,
    pivot: [0.50167, 0.58993], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_RECT_2X3', dy: 27.25 },
  'fo11-pour-back': { file: 'fx-oblivion-mere-pour-back.png', frames: 30, w: 497, h: 300, frameMs: 1000 / 20,
    pivot: [0.36318, 0.85333], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'fo11-pour-front': { file: 'fx-oblivion-mere-pour-front.png', frames: 30, w: 308, h: 138, frameMs: 1000 / 20,
    pivot: [0.32305, 0.84058], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'fo11-mere-rise-back': { file: 'fx-oblivion-mere-rise-back.png', frames: 18, w: 492, h: 395, frameMs: 1000 / 20,
    pivot: [0.5, 0.6962], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'fo11-mere-rise-front': { file: 'fx-oblivion-mere-rise-front.png', frames: 18, w: 490, h: 318, frameMs: 1000 / 20,
    pivot: [0.49796, 0.55975], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, pair: 'fo11-mere-rise-back' },
  'fo11-mere-back': { file: 'fx-oblivion-mere-back.png', frames: 30, w: 492, h: 395, frameMs: 1000 / 10,
    pivot: [0.5, 0.6962], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'fo11-mere-front': { file: 'fx-oblivion-mere-front.png', frames: 30, w: 492, h: 333, frameMs: 1000 / 10,
    pivot: [0.5, 0.57958], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, pair: 'fo11-mere-back' },
  'fo11-mere-sink-back': { file: 'fx-oblivion-mere-sink-back.png', frames: 17, w: 492, h: 394, frameMs: 1000 / 20,
    pivot: [0.5, 0.69797], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'fo11-mere-sink-front': { file: 'fx-oblivion-mere-sink-front.png', frames: 17, w: 491, h: 318, frameMs: 1000 / 20,
    pivot: [0.50102, 0.55975], scale: 8 / 15, bakedBloom: true, at: 'target', dy: 27.25, pair: 'fo11-mere-sink-back' },
  'ts11-raise-back': { file: 'fx-sentinel-slam-raise-back.png', frames: 19, w: 498, h: 327, frameMs: 1200 / 19,
    pivot: [0.499, 0.51453], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'ts11-raise-front': { file: 'fx-sentinel-slam-raise-front.png', frames: 19, w: 474, h: 335, frameMs: 1200 / 19,
    pivot: [0.49684, 0.58881], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'ts11-slam-back': { file: 'fx-sentinel-slam-back.png', frames: 29, w: 584, h: 443, frameMs: 1200 / 29,
    pivot: [0.5, 0.58352], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'ts11-slam-front': { file: 'fx-sentinel-slam-front.png', frames: 29, w: 658, h: 375, frameMs: 1200 / 29,
    pivot: [0.5, 0.55067], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'ts11-gate-back': { file: 'fx-sentinel-gate-back.png', frames: 20, w: 498, h: 405, frameMs: 1000 / 20,
    pivot: [0.47691, 0.85926], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'ts11-gate-front': { file: 'fx-sentinel-gate-front.png', frames: 20, w: 442, h: 395, frameMs: 1000 / 20,
    pivot: [0.48982, 0.85316], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'ts11-burst-back': { file: 'fx-sentinel-gate-burst-back.png', frames: 19, w: 590, h: 575, frameMs: 800 / 19,
    pivot: [0.5, 0.75652], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'ts11-burst-front': { file: 'fx-sentinel-gate-burst-front.png', frames: 19, w: 496, h: 424, frameMs: 800 / 19,
    pivot: [0.47782, 0.84434], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'ts11-breaker-back': { file: 'fx-sentinel-breaker-back.png', frames: 12, w: 417, h: 252, frameMs: 1000 / 24,
    pivot: [0.7446, 0.71627], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, repeat: 5, layer: 'under' },
  'ts11-breaker-front': { file: 'fx-sentinel-breaker-front.png', frames: 12, w: 273, h: 137, frameMs: 1000 / 24,
    pivot: [0.63553, 0.94526], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, repeat: 5, pair: 'ts11-breaker-back' },
  'af11-draw-back': { file: 'fx-furnace-draw-back.png', frames: 19, w: 297, h: 305, frameMs: 800 / 19,
    pivot: [0.00673, 0.50164], scale: 4 / 9, bakedBloom: true, at: 'self', dx: 118.75, dy: -52.75, attach: true, layer: 'under' },
  'af11-draw-front': { file: 'fx-furnace-draw-front.png', frames: 19, w: 477, h: 344, frameMs: 800 / 19,
    pivot: [0.27673, 0.5], scale: 4 / 9, bakedBloom: true, at: 'self', dx: 118.75, dy: -52.75, attach: true, pair: 'af11-draw-back' },
  'af11-blast-back': { file: 'fx-furnace-blast-back.png', frames: 19, w: 550, h: 456, frameMs: 800 / 19,
    pivot: [0, 0.41118], scale: 8 / 15, bakedBloom: true, at: 'self', dx: 118.75, dy: -52.75, toBoardEdge: true, layer: 'under' },
  'af11-blast-front': { file: 'fx-furnace-blast-front.png', frames: 19, w: 550, h: 344, frameMs: 800 / 19,
    pivot: [0, 0.40552], scale: 8 / 15, bakedBloom: true, at: 'self', dx: 118.75, dy: -52.75, toBoardEdge: true, pair: 'af11-blast-back' },
  'af11-slag-back': { file: 'fx-furnace-slag-back.png', frames: 27, w: 281, h: 130, frameMs: 1000 / 15,
    pivot: [0.5, 0.53077], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, layer: 'under' },
  'af11-slag-front': { file: 'fx-furnace-slag-front.png', frames: 27, w: 188, h: 162, frameMs: 1000 / 15,
    pivot: [0.49734, 0.7963], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, pair: 'af11-slag-back' },
} satisfies Record<string, FxDef>);

// Boss skills with real light, round 10 (tools/sprites/hd/): Goblin King, Elder Treant, Hollow Maw, Forest Oblivion
Object.assign(FX, {
  'gk10-quake-charge-back': { file: 'fx-goblin-king-quake-charge-back.png', frames: 32, w: 411, h: 348, frameMs: 1350 / 32,
    pivot: [0.49392, 0.80603], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'gk10-quake-charge-front': { file: 'fx-goblin-king-quake-charge-front.png', frames: 32, w: 378, h: 300, frameMs: 1350 / 32,
    pivot: [0.48148, 0.86167], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'gk10-quake-back': { file: 'fx-goblin-king-quake-back.png', frames: 35, w: 475, h: 355, frameMs: 41.905,
    pivot: [0.49053, 0.72183], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25, layer: 'under' },
  'gk10-quake-front': { file: 'fx-goblin-king-quake-front.png', frames: 35, w: 500, h: 336, frameMs: 41.905,
    pivot: [0.5, 0.68527], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25 },
  'gk10-throne-back': { file: 'fx-goblin-king-throne-back.png', frames: 40, w: 490, h: 365, frameMs: 1000 / 20,
    pivot: [0.49898, 0.84932], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'gk10-throne-front': { file: 'fx-goblin-king-throne-front.png', frames: 40, w: 344, h: 218, frameMs: 1000 / 20,
    pivot: [0.50436, 0.90826], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'gk10-decree-back': { file: 'fx-goblin-king-decree-back.png', frames: 22, w: 499, h: 366, frameMs: 900 / 22,
    pivot: [0.5, 0.84973], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'gk10-decree-front': { file: 'fx-goblin-king-decree-front.png', frames: 22, w: 494, h: 354, frameMs: 900 / 22,
    pivot: [0.49696, 0.86723], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'gk10-gate-back': { file: 'fx-goblin-king-gate-back.png', frames: 21, w: 254, h: 239, frameMs: 41.27,
    pivot: [0.50787, 0.82845], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, layer: 'under' },
  'gk10-gate-front': { file: 'fx-goblin-king-gate-front.png', frames: 21, w: 275, h: 167, frameMs: 41.27,
    pivot: [0.54182, 0.67665], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, pair: 'gk10-gate-back' },
  'et10-slam-gather-back': { file: 'fx-elder-treant-slam-gather-back.png', frames: 30, w: 455, h: 209, frameMs: 1000 / 20,
    pivot: [0.43297, 0.56938], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'et10-slam-gather-front': { file: 'fx-elder-treant-slam-gather-front.png', frames: 30, w: 395, h: 131, frameMs: 1000 / 20,
    pivot: [0.4962, 0.67939], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'et10-slam-back': { file: 'fx-elder-treant-slam-back.png', frames: 38, w: 458, h: 363, frameMs: 41.228,
    pivot: [0.50655, 0.67493], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25, layer: 'under' },
  'et10-slam-front': { file: 'fx-elder-treant-slam-front.png', frames: 38, w: 525, h: 299, frameMs: 41.228,
    pivot: [0.47619, 0.59532], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25 },
  'et10-splinter': { file: 'fx-elder-treant-splinter.png', frames: 14, w: 253, h: 152, frameMs: 40.476,
    pivot: [0.49605, 0.70395], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25 },
  'et10-roots-call-back': { file: 'fx-elder-treant-roots-call-back.png', frames: 32, w: 432, h: 379, frameMs: 1000 / 16,
    pivot: [0.5, 0.78694], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'et10-roots-call-front': { file: 'fx-elder-treant-roots-call-front.png', frames: 32, w: 330, h: 302, frameMs: 1000 / 16,
    pivot: [0.50606, 0.88825], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'et10-grasp-back': { file: 'fx-elder-treant-grasp-back.png', frames: 24, w: 262, h: 297, frameMs: 1000 / 24,
    pivot: [0.50191, 0.81818], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'et10-grasp-front': { file: 'fx-elder-treant-grasp-front.png', frames: 24, w: 345, h: 210, frameMs: 1000 / 24,
    pivot: [0.5, 0.67619], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'et10-grasp-back' },
  'et10-hold-back': { file: 'fx-elder-treant-hold-back.png', frames: 24, w: 223, h: 259, frameMs: 1000 / 10,
    pivot: [0.50448, 0.79151], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, delayMs: 1000, layer: 'under' },
  'et10-hold-front': { file: 'fx-elder-treant-hold-front.png', frames: 24, w: 175, h: 236, frameMs: 1000 / 10,
    pivot: [0.48857, 0.71186], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, delayMs: 1000, pair: 'et10-hold-back' },
  'et10-wither-back': { file: 'fx-elder-treant-wither-back.png', frames: 17, w: 224, h: 283, frameMs: 700 / 17,
    pivot: [0.5067, 0.80919], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'et10-wither-front': { file: 'fx-elder-treant-wither-front.png', frames: 17, w: 184, h: 224, frameMs: 700 / 17,
    pivot: [0.46467, 0.69643], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'et10-wither-back' },
  'hm10-breath-back': { file: 'fx-hollow-maw-breath-back.png', frames: 44, w: 443, h: 309, frameMs: 1000 / 20,
    pivot: [0.5, 0.72896], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'hm10-breath-front': { file: 'fx-hollow-maw-breath-front.png', frames: 44, w: 537, h: 328, frameMs: 1000 / 20,
    pivot: [0.49814, 0.82698], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'hm10-bellow-back': { file: 'fx-hollow-maw-bellow-back.png', frames: 34, w: 642, h: 413, frameMs: 1400 / 34,
    pivot: [0.45639, 0.69734], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false, layer: 'under' },
  'hm10-bellow-front': { file: 'fx-hollow-maw-bellow-front.png', frames: 34, w: 616, h: 414, frameMs: 1400 / 34,
    pivot: [0.45942, 0.70048], scale: 8 / 15, bakedBloom: true, at: 'self', dy: 27.25, attach: false },
  'hm10-spore-back': { file: 'fx-hollow-maw-spore-back.png', frames: 24, w: 153, h: 161, frameMs: 1000 / 24,
    pivot: [0.45752, 0.74845], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, layer: 'under' },
  'hm10-spore-front': { file: 'fx-hollow-maw-spore-front.png', frames: 24, w: 244, h: 203, frameMs: 1000 / 24,
    pivot: [0.53689, 0.71675], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, attach: true, pair: 'hm10-spore-back' },
  'hm10-claw-back': { file: 'fx-hollow-maw-claw-back.png', frames: 25, w: 321, h: 365, frameMs: 1000 / 20,
    pivot: [0.41433, 0.81507], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true, layer: 'under' },
  'hm10-claw-front': { file: 'fx-hollow-maw-claw-front.png', frames: 25, w: 296, h: 320, frameMs: 1000 / 20,
    pivot: [0.30743, 0.89844], scale: 4 / 9, bakedBloom: true, at: 'self', dy: 27.25, attach: true },
  'hm10-rend-back': { file: 'fx-hollow-maw-rend-back.png', frames: 27, w: 420, h: 347, frameMs: 41.975,
    pivot: [0.43333, 0.73415], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25, layer: 'under' },
  'hm10-rend-front': { file: 'fx-hollow-maw-rend-front.png', frames: 27, w: 442, h: 388, frameMs: 41.975,
    pivot: [0.37783, 0.69781], scale: 8 / 15, bakedBloom: true, at: 'self', groundArea: 'FRONT_3X3', dy: 27.25 },
  'fo10-pulse-gather-back': { file: 'fx-oblivion-pulse-gather-back.png', frames: 64, w: 548, h: 412, frameMs: 1000 / 16,
    pivot: [0.5, 0.57646], scale: 8 / 15, bakedBloom: true, at: 'self', anchor: 'core', attach: true, layer: 'under' },
  'fo10-pulse-gather-front': { file: 'fx-oblivion-pulse-gather-front.png', frames: 64, w: 521, h: 393, frameMs: 1000 / 16,
    pivot: [0.49904, 0.57888], scale: 8 / 15, bakedBloom: true, at: 'self', anchor: 'core', attach: true },
  'fo10-pulse-tide-back': { file: 'fx-oblivion-pulse-tide-back.png', frames: 26, w: 591, h: 382, frameMs: 41.026,
    pivot: [-0.01523, 0.49018], scale: 8 / 15, bakedBloom: true, at: 'self', dx: 55, dy: 0, toBoardEdge: true, centerOnLanes: true, layer: 'under' },
  'fo10-pulse-tide-front': { file: 'fx-oblivion-pulse-tide-front.png', frames: 26, w: 600, h: 390, frameMs: 41.026,
    pivot: [0, 0.49808], scale: 8 / 15, bakedBloom: true, at: 'self', dx: 55, dy: 0, toBoardEdge: true, centerOnLanes: true },
  'fo10-pulse-burst-back': { file: 'fx-oblivion-pulse-burst-back.png', frames: 23, w: 548, h: 412, frameMs: 42.029,
    pivot: [0.5, 0.57646], scale: 8 / 15, bakedBloom: true, at: 'self', anchor: 'core', attach: true, layer: 'under' },
  'fo10-pulse-burst-front': { file: 'fx-oblivion-pulse-burst-front.png', frames: 23, w: 536, h: 407, frameMs: 42.029,
    pivot: [0.5, 0.57125], scale: 8 / 15, bakedBloom: true, at: 'self', anchor: 'core', attach: true },
  'fo10-root-mark': { file: 'fx-oblivion-root-mark.png', frames: 24, w: 275, h: 191, frameMs: 1000 / 16,
    pivot: [0.5, 0.65183], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'fo10-root-spire-back': { file: 'fx-oblivion-root-spire-back.png', frames: 28, w: 334, h: 419, frameMs: 1000 / 24,
    pivot: [0.50299, 0.8222], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, layer: 'under' },
  'fo10-root-spire-front': { file: 'fx-oblivion-root-spire-front.png', frames: 28, w: 360, h: 371, frameMs: 1000 / 24,
    pivot: [0.5, 0.80997], scale: 4 / 9, bakedBloom: true, at: 'target', dy: 27.25, pair: 'fo10-root-spire-back' },
} satisfies Record<string, FxDef>);

const forestFog = { ...FOREST_ARC_FX['fa-black-fog'], fitCells: 2.75, fitRows: .72, dy: 27.25, pivot: [.5, .72], stripFrames: 8 } satisfies FxDef;
Object.assign(FX, FOREST_ARC_FX, {
  'fo-pulse-wave': {
    ...FOREST_ARC_FX['fo-pulse-wave'], fitCells: 1, fitRows: 3.4, pivot: [0, .5], dx: 55, dy: 0,
    toBoardEdge: true, centerOnLanes: true, frameMs: 85, fadeOutMs: 100,
  },
  'fo-erupt-warn': { ...FOREST_ARC_FX['fo-erupt-warn'], fitCells: 1.2 },
  'fo-erupt': { ...FOREST_ARC_FX['fo-erupt'], fitCells: 1.85 },
  // The two source rows were painted at different heights. Align the dense ground edge in every frame.
  'fo-mist-form': {
    ...FOREST_ARC_FX['fo-mist-form'], fitCells: 4.3, fitRows: 2.2, dy: 32.5,
    ground: [282, 284, 291, 291, 248, 248, 248, 248],
  },
  'fo-mist-loop': {
    ...FOREST_ARC_FX['fo-mist-loop'], fitCells: 4.3, fitRows: 2.2, dy: 32.5,
    ground: [268, 268, 269, 218, 218, 218],
  },
  'fo-crush': {
    ...FOREST_ARC_FX['fo-crush'], groundArea: 'FRONT_RECT_2X3', fitCells: 4.15, fitRows: 2, dx: 0,
  },
  'fo-crush-hit': { ...FOREST_ARC_FX['fo-crush-hit'], fitCells: 1.4 },
  'fo-p2-activate': { ...FOREST_ARC_FX['fo-p2-activate'], fitCells: 4.1 },
  'fo-p2-loop': {
    ...FOREST_ARC_FX['fo-p2-activate'], stripFrames: 8, from: 4, frames: 3, frameMs: 155, delayMs: 320,
    fitCells: 5, fitRows: 3.85, attach: true, layer: 'under',
  },
  'fa-howl': { ...FOREST_ARC_FX['fa-howl'], fitCells: 1.4 },
  'fa-claw': { ...FOREST_ARC_FX['fa-claw'], fitCells: 1.35 },
  'fa-x-slash': { ...FOREST_ARC_FX['fa-x-slash'], fitCells: 1.4 },
  'fa-black-fog': { ...forestFog, frames: 3 },
  'fa-black-fog-loop': { ...forestFog, from: 3, frames: 3 },
  'fa-root-slam': { ...FOREST_ARC_FX['fa-root-slam'], groundArea: 'FRONT_3X3', fitCells: 4.8, dx: 0 },
  'fa-roots': { ...FOREST_ARC_FX['fa-roots'], fitCells: 1.5, frameMs: 125 },
  'fa-call-summon': { ...FOREST_ARC_FX['fa-call-summon'], dx: 0 },
  'fa-enraged': { ...FOREST_ARC_FX['fa-enraged'], fitCells: 2.75, attach: true },
  'fa-enraged-aura': {
    ...FOREST_ARC_FX['fa-enraged'], stripFrames: 8, from: 3, frames: 3, frameMs: 155, delayMs: 360,
    fitCells: 3.65, fitRows: 2.9, attach: true, layer: 'under',
  },
  'fa-bark-guard-start': { ...FOREST_ARC_FX['fa-bark-guard'], stripFrames: 8, frames: 4, opacity: .82, attach: true },
  'fa-bark-guard-hold': { ...FOREST_ARC_FX['fa-bark-guard'], stripFrames: 8, frames: 1, from: 4, delayMs: 280, opacity: .82, attach: true },
  'fa-bark-guard-glint': {
    file: 'fx-tangxun-s1-impact3.png', frames: 3, w: 37, h: 26, frameMs: 50, fadeOutMs: 45,
    at: 'target', dx: -36, dy: -72, fitCells: .34, opacity: .9, blend: 'add', attach: true,
  },
} satisfies Record<string, FxDef>);

/** กระสุนของสายระยะไกลที่ไม่มีแผ่น sprite (ศัตรู/ฮีโร่โทเคน) */
export const CLASS_PROJECTILE: Partial<Record<string, string>> = {
  archer: 'arrow-normal',
  mage: 'lumina-orb',
  healer: 'lumina-orb',
};

/** ท่าที่แผ่นไม่มี ให้ใช้ท่าไหนแทน (null = ข้ามไปเลย) */
export const ANIM_FALLBACK: Record<SpriteAnim, SpriteAnim | null> = {
  idle: null,
  walk: null,
  attack: 'idle',
  skill: 'attack',
  skill2: 'skill',
  ult: 'skill',
  hurt: null,
  die: 'idle',
  cast: 'skill',
};

/** ท่าที่ไม่มีแผ่น sprite (โทเคน): ความยาวท่า และจุดที่ดาเมจเข้า (วินาที) */
const TOKEN_TIMING: Record<'attack' | SkillKind, { total: number; hit: number }> = {
  attack: { total: 0.3, hit: 0.15 },
  skill: { total: 0.45, hit: 0.2 },
  skill2: { total: 0.45, hit: 0.2 },
  ult: { total: 0.6, hit: 0.3 },
};

/**
 * จังหวะของท่า (วินาที ที่ความเร็ว x1) ให้เอนจินรอดาเมจเข้าตรงเฟรม hit และล็อกตัวจนท่าจบ
 * total = ความยาวท่า, hit = เวลาที่ดาเมจเข้า, move = เวลาที่ย้ายตำแหน่ง (วาร์ป)
 */
export function animTiming(sprite: string | undefined, anim: 'attack' | SkillKind): { total: number; hit: number; move: number; hits: number[] } {
  const a = animOf(sprite, anim);
  if (!a) {
    const t = TOKEN_TIMING[anim];
    return { ...t, move: t.hit / 2, hits: [t.hit] };
  }
  const clk = clipClock(a);
  const dmg = a.events?.DAMAGE;
  const hits = (dmg == null ? [a.hit ?? Math.floor(clk.count / 2)] : Array.isArray(dmg) ? dmg : [dmg]).map(clk.at);
  const end = a.events?.ANIMATION_END;
  return { total: typeof end === 'number' ? clk.at(end) : clk.total, hit: hits[0], move: clk.at(a.move ?? 0), hits };
}

/**
 * When the recovery of a basic attack clip begins (s, speed ×1) = its last hit. A unit that walks on after that point
 * drops the rest of the clip for its walk cycle (the follow-through never plays on a travelling body).
 */
export function attackRecoveryAt(a: AnimDef): number {
  const clk = clipClock(a);
  const dmg = a.events?.DAMAGE;
  const hits = dmg == null ? [a.hit ?? Math.floor(clk.count / 2)] : Array.isArray(dmg) ? dmg : [dmg];
  return clk.at(Math.max(...hits));
}

/**
 * clock of an action clip: start time (s, speed ×1) of each step — authored choreography (`seq` + `steps` ms)
 * or one sheet frame per step at `ms`. `art(step)` = the sheet frame shown (for logs).
 */
export function clipClock(a: AnimDef): { at: (step: number) => number; count: number; total: number; art: (step: number) => number } {
  if (a.seq && a.steps) {
    const starts = [0];
    for (const ms of a.steps) starts.push(starts[starts.length - 1] + ms / 1000);
    const seq = a.seq;
    // fractional steps = a point inside a held pose (e.g. a flurry of hits while the final lunge is held)
    const at = (i: number) => {
      const k = Math.min(Math.max(Math.floor(i), 0), starts.length - 1);
      return starts[k] + (k < a.steps!.length ? (i - k) * (a.steps![k] / 1000) : 0);
    };
    return { at, count: seq.length, total: starts[starts.length - 1], art: i => seq[Math.min(Math.floor(i), seq.length - 1)] };
  }
  const ms = (a.ms ?? FRAME_MS) / 1000;
  return { at: i => i * ms, count: a.frames, total: a.frames * ms, art: i => i };
}

/** the clip a sheet really plays for this action (ANIM_FALLBACK walked) */
export function animOf(sprite: string | undefined, anim: SpriteAnim): AnimDef | undefined {
  const sheet = sprite ? SHEETS[sprite] : undefined;
  let name: SpriteAnim | null = anim;
  while (sheet && name && !sheet.anims[name]) name = ANIM_FALLBACK[name];
  return name ? sheet?.anims[name] : undefined;
}

/** timing (s, speed ×1) of a named cast clip (SheetDef.casts): length + its first DAMAGE / hit */
export function castClipTiming(sprite: string | undefined, clip: string): { total: number; hit: number } {
  const a = sprite ? SHEETS[sprite]?.casts?.[clip] : undefined;
  if (!a) return { total: 0.5, hit: 0.25 };
  const clk = clipClock(a);
  const dmg = a.events?.DAMAGE;
  const first = dmg == null ? a.hit ?? Math.floor(clk.count / 2) : Array.isArray(dmg) ? dmg[0] : dmg;
  return { total: clk.total, hit: clk.at(first) };
}

export interface ClipEvent {
  event: SemanticEvent;
  /** seconds at speed ×1 */
  t: number;
  frame: number;
  /** n-th occurrence of a repeated event (0-based) */
  index: number;
  /** sheet frame on screen at this event (0-based; differs from `frame` for choreographed clips) */
  art?: number;
}

/**
 * Semantic events of a hero clip in seconds (speed ×1), sorted by time — [] when the clip has no `events`
 * (every sheet without them keeps the old hit-frame timing). ANIMATION_END defaults to the clip length.
 * Same-time events keep their authored order (DAMAGE → IMPACT → RECOVERY_START).
 */
export function animEvents(sprite: string | undefined, anim: 'attack' | SkillKind): ClipEvent[] {
  const a = animOf(sprite, anim);
  if (!a?.events) return [];
  const clk = clipClock(a);
  const out: ClipEvent[] = [];
  for (const [event, v] of Object.entries(a.events) as [SemanticEvent, number | number[]][])
    (Array.isArray(v) ? v : [v]).forEach((frame, index) => out.push({ event, frame, index, t: clk.at(frame), art: clk.art(frame) }));
  if (!a.events.ANIMATION_END) out.push({ event: 'ANIMATION_END', frame: clk.count, index: 0, t: clk.total, art: -1 });
  return out.sort((x, y) => x.t - y.t);
}

/** hit-stop / shake of the clip a unit plays for this skill (per hit for multi-hit clips; none = no contact feel) */
export function impactFeelOf(sprite: string | undefined, anim: 'attack' | SkillKind, hit = 0): ImpactFeel | undefined {
  const f = animOf(sprite, anim)?.impact;
  return Array.isArray(f) ? f[Math.min(hit, f.length - 1)] : f;
}

/** does this FX follow the unit it was placed on (`FxDef.attach`, default = a lingering aura on a unit)? */
/** the burst a retaliation status of this caster plays when it erupts (`SheetDef.retaliateFx`) */
/** the FX a unit plays when it revives itself (`SheetDef.selfReviveFx`) */
export function selfReviveFx(sprite: string | undefined): string[] {
  return (sprite ? SHEETS[sprite]?.selfReviveFx ?? [] : []).filter(n => !!FX[n]);
}

export function retaliateFx(sprite: string | undefined, status: string): string | undefined {
  const name = sprite ? SHEETS[sprite]?.retaliateFx?.[status] : undefined;
  return name && FX[name] ? name : undefined;
}

/** a floor mark: drawn on the unit's logical lane, not its drawn body (FxDef.onLane) */
export function fxGround(name: string): boolean {
  const d = FX[name];
  if (!d || d.at === 'allies') return false;
  return d.onLane ?? (!!d.groundArea || (d.layer === 'under' && !fxAttached(name)));
}

export function fxAttached(name: string): boolean {
  const d = FX[name];
  if (!d || d.at === 'allies') return false;
  return d.attach ?? (d.repeat != null || d.fadeOutMs != null);
}

/** the feel bound to a clip event (`AnimDef.eventFeel`), if any */
export function eventFeelOf(sprite: string | undefined, anim: 'attack' | SkillKind, event: SemanticEvent): ImpactFeel | undefined {
  return animOf(sprite, anim)?.eventFeel?.[event];
}

/** every FX layer a sheet lists for a skill */
export function fxNames(sprite: string | undefined, kind: SkillKind): string[] {
  const v = sprite ? SHEETS[sprite]?.fx?.[kind] : undefined;
  return v == null ? [] : Array.isArray(v) ? v : [v];
}

/** The caller must supply a successful buff event; merely being hit or already holding a status is insufficient. */
export function appliedStatusFx(sprite: string | undefined, status: string): string | undefined {
  const name = sprite ? SHEETS[sprite]?.appliedStatusFx?.[status] : undefined;
  return name && FX[name] ? name : undefined;
}

/** the projectile FX of a sheet for a shot (`index` = repeat hit of a multi-shot skill) */
export function projectileOf(sprite: string | undefined, kind: 'attack' | SkillKind, index = 0): string | undefined {
  const p = SHEETS[sprite ?? '']?.projectile?.[kind];
  return Array.isArray(p) ? p[Math.min(index, p.length - 1)] : p;
}

export type FxTrigger = { on: 'cast' } | { on: 'impact'; hit?: number } | { on: 'event'; event: SemanticEvent; index?: number };

/**
 * FX layers of a skill that start on this trigger (shared by the battle page and the sprite lab).
 * 'cast' = the skill starts · 'impact' = a hit lands (`hitIndex` picks one hit) · 'event' = a clip event
 * (`on: 'vfx'` is VFX_SPAWN, or any `event`). Missing FX entries are skipped — never an error.
 */
export function fxFor(sprite: string | undefined, kind: SkillKind, trig: FxTrigger): string[] {
  return fxNames(sprite, kind).filter(name => {
    const d = FX[name];
    if (!d) return false;
    const ev = d.event ?? (d.on === 'vfx' ? 'VFX_SPAWN' : undefined);
    if (trig.on === 'event') return ev === trig.event && (d.eventIndex ?? 0) === (trig.index ?? 0);
    if (ev) return false;
    if (trig.on === 'cast') return d.on === 'cast';
    return (d.on ?? 'impact') === 'impact' && (d.hitIndex == null || d.hitIndex === (trig.hit ?? 0));
  });
}

/** where an FX sits on its owner: the named anchor (if any) + its own dx / dy, in % of a cell from the cell centre */
export function fxOffset(name: string, sprite?: string): [number, number] {
  const d = FX[name];
  if (!d) return [0, 0];
  const a = d.anchor && sprite ? SHEETS[sprite]?.anchors?.[d.anchor] : undefined;
  return [(a?.[0] ?? 0) + (d.dx ?? 0), (a?.[1] ?? 0) + (d.dy ?? 0)];
}

/** an effect with its paired depth layer, back layer first */
export function fxLayers(name: string): string[] {
  const pair = FX[name]?.pair;
  return pair && FX[pair] ? [pair, name] : [name];
}

type BoardPoint = { r: number; c: number };

/** A tether (`FxDef.span`) from the target back to the caster: its angle and stretch between the two real end points. */
export function fxSpan(name: string, sprite: string | undefined, caster: BoardPoint, target: BoardPoint, casterLeft: boolean): { angle: number; stretch: number } {
  const d = FX[name];
  const a = d.anchor ? SHEETS[sprite ?? '']?.anchors?.[d.anchor] : undefined;
  const end = a ? { x: (casterLeft ? -a[0] : a[0]) - (d.dx ?? 0), y: a[1] - (d.dy ?? 0) } : { x: 0, y: 0 };
  const x = caster.c - target.c + end.x / 100, y = caster.r - target.r + end.y / 100;
  return { angle: (Math.atan2(y, x) * 180) / Math.PI, stretch: Math.hypot(x, y) / fxWidthCells(d) };
}

/** projectiles fly to 42 % of the cell height: 8 % above its centre */
const PROJECTILE_LINE = -8;

/** `FxDef.aim`: the turn (degrees, applied after mirroring) from the effect's anchor to where a shot at the target arrives. */
export function fxAim(name: string, sprite: string | undefined, caster: BoardPoint, target: BoardPoint): { angle: number; flip: boolean } {
  const flip = target.c < caster.c;
  const [ox, oy] = fxOffset(name, sprite);
  const x = target.c - caster.c - (flip ? -ox : ox) / 100;
  const y = target.r - caster.r + (PROJECTILE_LINE - oy) / 100;
  // closer than the weapon tip: keep the shot level instead of turning it around
  if (flip ? x >= 0 : x <= 0) return { angle: 0, flip };
  return { angle: (Math.atan2(flip ? -y : y, Math.abs(x)) * 180) / Math.PI, flip };
}
