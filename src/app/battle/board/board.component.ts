import { ProblemService } from '../../core/services/problem.service';
import { frameDue } from '../../shared/frame-due';
import { castBarBottom } from '../render/unit-geometry';
import { visualGameClock } from '../render/visual-clock';
import { StatusIconComponent } from '../../shared/status-icon.component';
import { FxTrack } from '../../core/models/fx';
import { FxAnchors } from '../render/fx-anchor';
import { MockVisual } from '../../core/data/visuals';
import { BackgroundDef } from '../../core/data/backgrounds';
import { afterNextRender, Component, computed, DestroyRef, effect, ElementRef, inject, Injector, input, NgZone, output, signal, untracked, viewChildren } from '@angular/core';
import { HeroClass } from '../../core/models/hero';
import { Side } from '../../core/models/unit';
import type { BattleEvent } from '../engine/battle-engine';
import { BOARD_COLS, BOARD_ROWS, SCENERY_ROWS } from '../engine/grid';
import { CastBarComponent, CastView } from '../cast-bar/cast-bar.component';
import { FieldComponent } from '../field/field.component';
import { FocusMarkComponent } from '../focus-mark/focus-mark.component';
import { FxSpriteComponent } from '../fx-sprite/fx-sprite.component';
import { ProjectileComponent } from '../projectile/projectile.component';
import { SpriteAnim, UnitSpriteComponent } from '../unit-sprite/unit-sprite.component';
import { FX, SHEETS } from '../../core/data/sprites';
import type { PixiBolt, PixiFx, PixiProp, PixiUnit, PixiUnitLayer } from '../render/pixi-units';
import type { Cut, ScenePainter } from '../render/ink';
import { allSealStones, sealStone, sealStoneBox } from '../render/seal-stone';
import { FadeState, unitFade } from '../render/unit-fade';
import { unitLook } from '../render/unit-look';
import { BattleLoadToken } from '../render/battle-entry-assets';
import { PlaybackClocks, UltimatePlayback } from '../render/exclusive-playback';

/** ข้อมูลยูนิตสำหรับแสดงผล (สแนปช็อตจากเอนจินในแต่ละเฟรม) */
export interface UnitView {
  echo?: boolean;
  id: number;
  side: Side;
  name: string;
  cls: HeroClass;
  /** screen position in cells (continuous): r = lane, c = column inside the camera window */
  r: number;
  c: number;
  hpPct: number;
  /** Unrounded life totals for the boss plate, including each half of a twin-seal encounter. */
  hp?: number;
  maxHp?: number;
  seal?: { energy: boolean; remaining: number };
  manaPct: number;
  /** โล่เทียบกับเลือดสูงสุด (%) */
  shieldPct: number;
  alive: boolean;
  /** resurrection materialising (visible, untargetable) */
  reviving?: boolean;
  taunt: boolean;
  star?: number;
  level?: number;
  sprite?: string;
  boss?: boolean;
  /** หันซ้าย */
  flip?: boolean;
  /** A settled basic melee windup: use the exact contact snapshot instead of trailing interpolation. */
  planted?: boolean;
  /** เพิ่งวาร์ป: ย้ายทันทีไม่ต้องเลื่อน แล้วค่อย ๆ ปรากฏ */
  blink?: boolean;
  /** false = the clip fades the unit itself (AnimDef.opacity): no blink-in fade from the board */
  blinkFade?: boolean;
  /** ผู้เล่นกดท่าไม้ตายแล้ว รอจังหวะร่าย */
  queued?: boolean;
  /** ศัตรูกำลังร่ายสกิล (แถบร่าย) */
  cast?: CastView;
  /** ฮีโร่: ท่าไม้ตายตัดการร่ายได้ */
  interrupter?: boolean;
  /** แนวรบตามฟอร์เมชัน */
  line?: 'front' | 'back';
  /** STEP 9: เป็นเป้าโฟกัส / ถูกเลือกอยู่ (ศัตรู) · เหตุผลการเลือกเป้า (ฮีโร่) */
  focused?: boolean;
  selected?: boolean;
  intent?: string;
  /** ฮีโร่: กำลังตีเป้าโฟกัสอยู่ */
  onFocus?: boolean;
  /** ฮีโร่: id ต้นแบบ (ภาพ) + คูลดาวน์ที่เหลือ/เต็ม ของสกิล 1 และ 2 (วิ) */
  heroId?: string;
  cd1?: number;
  cd2?: number;
  cd1Max?: number;
  cd2Max?: number;
  /** monster: elite rank / seconds per step (movement tween) / buffed / token icon */
  elite?: boolean;
  /** a hero of another player's team: the same heroes may stand on both sides */
  rival?: boolean;
  moveSec?: number;
  /** walking right now (battle: from the position change per tick) — drives the looping walk cycle; unset = legacy one-shot walk */
  moving?: boolean;
  /** ground speed while walking (cells / game s) — scales the walk cycle (AnimDef.pace) */
  pace?: number;
  /** hits taken so far (battle) — the Pixi renderer flashes the unit white when it changes */
  hit?: number;
  buffed?: boolean;
  icon?: string;
  /** hero AI use modes per slot (party bar chips) */
  modes?: Partial<Record<'skill' | 'skill2' | 'ult', string>>;
  /** BOSS / FINAL_BOSS (boss bar) */
  bossRank?: string;
  /** placeholder art for monsters without a sheet (+ name / HP% label under it) */
  mock?: MockVisual;
  /** status icons over the head */
  statuses?: { id: string; icon: string; left: number }[];
  /** mist form / boss seal: can't be targeted (drawn faded) */
  untargetable?: boolean;
  /** BROKEN by a Break (boss) */
  broken?: boolean;
  /** enraged boss phase (red aura) */
  enraged?: boolean;
  /** combat debug lines (dev builds only) + current target id for the target line */
  debug?: string[];
  targetId?: number | null;
}

/** mock FX: a telegraphed / flashing area on the board (screen cells) */
export interface ZoneView {
  id: number;
  r: number;
  c: number;
  w: number;
  h: number;
  color: string;
  /** telegraph = growing outline during the cast · flash = activation burst */
  kind: 'telegraph' | 'flash';
  /** telegraph length (game s) */
  sec?: number;
}

type FloatAmountKind = 'dmg' | 'crit' | 'dot' | 'reflect' | 'soulLink' | 'heal' | 'shield' | 'revive';
type FloatMessageKind = 'skill' | 'cleanse' | 'block' | 'interrupt' | 'immune' | 'buff' | 'miss' | 'break';
/** `unit` = the unit the number belongs to (its column follows that unit's drawn body when it is alone in the cell) */
export type FloatText = { id: number; r: number; c: number; unit?: number } & (
  | { kind: FloatAmountKind; amount: number; label?: string; text?: never }
  | { kind: FloatMessageKind; text: string; amount?: never; label?: never }
);
const FLOAT_LABELS: Record<FloatAmountKind, string> = {
  dmg: '', crit: 'คริติคอล!', dot: 'ดาเมจต่อเนื่อง', reflect: 'สะท้อน!', soulLink: 'รับแทน!',
  heal: 'ฟื้นฟู', shield: 'โล่', revive: 'คืนชีพ!',
};
/** px a number pushes the older ones above it up: value only · label + value · crit (label + big value) */
const FLOAT_STEP = { plain: 22, labelled: 36, crit: 48 } as const;
/** newest numbers kept readable per unit; older ones fade, the rest are hidden */
const FLOAT_VISIBLE = 4;
/** sideways nudge (% of a cell) alternating per number, so two neighbours never sit exactly on top of each other (words stay centred) */
const FLOAT_JITTER = 7;
const FLOAT_NUMBER = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

/** which numbers the player wants to see (settings page); words like "immune" always show */
export const floatShown = (f: FloatText, numbers: 'all' | 'crit' | 'off'): boolean =>
  f.amount === undefined || numbers === 'all' || (numbers === 'crit' && f.kind === 'crit');

export function damageFloat(anchor: Pick<FloatText, 'id' | 'r' | 'c' | 'unit'>, event: Extract<BattleEvent, { type: 'damage' }>): FloatText {
  if (event.amount <= 0) return { ...anchor, kind: 'block', text: 'บล็อก' };
  return {
    ...anchor, amount: event.amount,
    kind: event.origin?.kind ?? (event.crit ? 'crit' : 'dmg'),
    label: event.origin?.kind === 'dot' ? event.origin.name : undefined,
  };
}

/** เอฟเฟกต์สกิลที่กำลังเล่นบนกระดาน */
/** who stands in front when bodies share a cell: the front line toward the foe, the back line behind it */
const FRONT_RANK: Record<HeroClass, number> = { tank: 0, fighter: 1, assassin: 2, archer: 3, mage: 4, healer: 5 };
/** a mixed cell (both teams): each team is shifted this far (% of a cell) toward its own side */
const STACK_HALF = 34;
/** teammates on neighbouring cells closer than this (cells, x and y) are eased apart sideways */
const NEAR_X = 0.56;
const NEAR_Y = 0.6;

/**
 * Same-cell stacking (% of a cell, for a team facing right): a staggered line from front (lower, toward the foe) to
 * back (higher, behind) so every body reads on its own instead of one pile (user 2026-12-10). Four or more: two rows.
 */
export function stackSlot(i: number, n: number): [number, number] {
  if (n <= 1) return [0, 0];
  if (n === 2) return i === 0 ? [24, 17] : [-24, -17];
  if (n === 3) return i === 0 ? [22, 31] : i === 1 ? [-28, 0] : [11, -31];
  // Keep the foremost body within a quarter cell of its attack point. Extra columns fan backwards.
  const row = i % 2, col = Math.floor(i / 2);
  return [24 - col * 54 - row * 12, row ? -25 : 25];
}

export interface FxView {
  /** Staged main strips must survive their semantic damage event. */
  retainOnActivate?: boolean;
  /** Requested outward vector in cells; resolved against visible bounds at the attack's actual start. */
  outward?: [number, number];
  track?: FxTrack;
  additive?: boolean;
  /** Stop following after this many visible ms; the frozen anchor then moves only with the camera. */
  lockAfterMs?: number;
  role?: string;
  /** Per-cast presentation overrides, independent of the shared FX definition. */
  delayMs?: number;
  scale?: number;
  /** width-only multiplier on top of `scale` (a stretched tether, FxDef.span) */
  stretch?: number;
  owner?: number;
  id: number;
  r: number;
  c: number;
  name: string;
  angle: number;
  flip?: boolean;
  /** resolved [dx, dy] on the owner's anchor (`fxOffset`) */
  offset?: [number, number];
  /** drawn below the units (FxDef.layer 'under') */
  under?: boolean;
  /** unit id this FX rides on (an attached aura): the frame loop moves it with that unit's drawn position */
  follow?: number;
  /** Optional independent vertical ground reference (e.g. target X, caster feet Y). */
  followY?: number;
  /** Runtime-owned field visuals stop immediately when removed; loops run until their owner ends them. */
  managed?: boolean;
  loop?: boolean;
}

/** กระสุนที่กำลังบิน: ตำแหน่งเป็นจำนวนช่องบนจอ (รวมแถวฉากแล้ว) */
export interface ProjectileView {
  id: number;
  name: string;
  from: { x: number; y: number };
  to: { x: number; y: number };
  /** ms ที่ความเร็ว x1 */
  flight: number;
}

/** debug world overlay (dev builds): formation anchors, zones, advance target, regroup radius — screen cells */
export interface WorldDebug {
  anchors: { x: number; y: number; team: 'ally' | 'enemy'; label: string; empty: boolean }[];
  neutral: { x0: number; x1: number };
  advanceTarget: number | null;
  regroupRadius: number;
}

export interface AnimState {
  anim: SpriteAnim;
  key: number;
  /** anim 'cast': cast time in game seconds */
  castTime?: number;
  /** anim 'cast': the skill's clip (sheets with several cast rows) */
  castClip?: string;
  /** play over a running attack/cast (interrupt → hurt) */
  force?: boolean;
}

@Component({
  selector: 'app-board',
  imports: [StatusIconComponent, UnitSpriteComponent, FxSpriteComponent, FieldComponent, ProjectileComponent, CastBarComponent, FocusMarkComponent],
  templateUrl: './board.component.html',
  styleUrl: './board.component.scss',
  host: { '[style.--side-bleed]': "sideBleed() + 'px'" },
})
export class BoardComponent {
  readonly units = input<UnitView[]>([]);
  readonly floats = input<FloatText[]>([]);
  /**
   * Combat numbers stack in one column per cell: the newest sits at the head, each older one is pushed up by the height
   * of the newer ones (FLOAT_STEP) and fades; beyond FLOAT_VISIBLE they are hidden. Numbers of every unit in the cell
   * share the column (two side-by-side columns would overlap — a number is wider than the same-cell stack offset); when
   * they all belong to one unit (`unit`) the column follows that unit's drawn body (`spread`).
   */
  readonly combatText = computed(() => {
    const floats = this.floats(), spread = this.spread();
    const groups = new Map<string, FloatText[]>();
    for (const f of floats) {
      const key = `${Math.round(f.r)}:${Math.round(f.c)}`;
      let g = groups.get(key);
      if (!g) groups.set(key, g = []);
      g.push(f);
    }
    const lift = new Map<number, { px: number; rank: number; sx: number; sy: number }>();
    for (const g of groups.values()) {
      g.sort((x, y) => y.id - x.id);
      const owner = g[0].unit;
      const [sx, sy] = owner != null && g.every(f => f.unit === owner) ? spread.get(owner) ?? [0, 0] : [0, 0];
      let px = 0;
      g.forEach((f, rank) => {
        lift.set(f.id, { px, rank, sx, sy });
        const labelled = f.amount !== undefined && !!(f.label ?? FLOAT_LABELS[f.kind]);
        px += f.kind === 'crit' ? FLOAT_STEP.crit : labelled ? FLOAT_STEP.labelled : FLOAT_STEP.plain;
      });
    }
    return floats.map(f => {
      const { px, rank, sx, sy } = lift.get(f.id)!;
      const dx = sx + (f.amount === undefined ? 0 : f.id % 2 ? FLOAT_JITTER : -FLOAT_JITTER);   // words stay centred
      const c = Math.max(.25, Math.min(this.cols - 1.25, f.c + dx / 100));
      const pos = this.pos(f.r, c, 0, sy);
      const stack = { translate: `0 ${-px}px`, opacity: rank >= FLOAT_VISIBLE ? 0 : rank >= 2 ? 1 - (rank - 1) * .25 : 1 };
      if (f.amount === undefined) return { f, pos, stack, label: f.text };
      const gain = f.kind === 'heal' || f.kind === 'shield' || f.kind === 'revive';
      const value = (gain ? '+' : '') + FLOAT_NUMBER.format(f.amount);
      return { f, pos, stack, label: f.label ?? FLOAT_LABELS[f.kind], value };
    });
  });
  readonly fx = input<FxView[]>([]);
  // Both renderers share the same visual priority. Leave the underlying status and its clock running.
  readonly visibleFx = computed(() => {
    const effects = this.fx();
    return effects.filter(f => {
      const replacement = FX[f.name]?.hiddenBy;
      return !replacement || f.follow == null ||
        !effects.some(other => other.follow === f.follow && other.name === replacement);
    });
  });
  readonly zones = input<ZoneView[]>([]);
  readonly projectiles = input<ProjectileView[]>([]);
  readonly anims = input<Partial<Record<number, AnimState>>>({});
  readonly featuredCast = input<CastView>();
  readonly speed = input(1);
  /** แตะศัตรู (เลือกเพื่อโฟกัส) */
  readonly pick = output<number>();
  readonly finishedFx = output<number[]>();
  private readonly zone = inject(NgZone);
  private readonly problems = inject(ProblemService);
  /** camera x in cells (background parallax follows it continuously) */
  readonly scroll = input(0);
  /** ภาพพื้นหลังของด่าน */
  readonly background = input<BackgroundDef | null | undefined>(null);
  /** combat debug overlay (states, targets) */
  readonly debug = input(false);
  /** debug: formation anchors / zones / regroup radius */
  readonly world = input<WorldDebug | null>(null);
  /** real ms between two snapshots (positions tween linearly over it) */
  readonly tickMs = input(50);
  /**
   * who draws the units: 'dom' (app-unit-sprite, a Web Animation per clip) or 'pixi' (one WebGL canvas, every frame
   * from one game clock — render/pixi-units.ts). With 'pixi' the skill FX are drawn on the same canvas and clock
   * (phase 3) and so are the projectiles (phase 4); bars / cast bars / numbers stay DOM either way.
   */
  readonly renderer = input<'dom' | 'pixi'>('dom');
  /** A loading screen lies over the board: with Pixi on the way, the DOM copies need not load their sheets first. */
  readonly covered = input(false);
  /** Extra decorative sky, in visual cell heights. Does not change rows or unit coordinates. */
  readonly sceneryExtraRows = input(0);
  /** Display-only room below the last lane for ground VFX. */
  readonly groundExtraRows = input(0);
  /**
   * Full-screen fights: px the drawing continues past each side of the 16 columns (the map does too), so a wide effect
   * on an outer column is not cut at the board edge. Display only — columns, positions and tap areas stay the same.
   */
  readonly sideBleed = input(0);
  /** battle: the game clock is frozen (paused / hit-stop) — the Pixi units hold their frame */
  readonly frozen = input<(() => boolean) | undefined>(undefined);
  readonly ultimate = input<UltimatePlayback | null>(null);
  readonly pixiLive = signal(false);
  /** A stage that paints itself (Regulus). It goes on the battle canvas; without one the stage uses canvases of its own. */
  private painter: ScenePainter | null = null;
  private paintCuts: () => Iterable<Cut> = () => [];
  setPainter(painter: ScenePainter | null, cuts: () => Iterable<Cut> = () => []): void {
    this.painter = painter;
    this.paintCuts = cuts;
  }
  /** The battle canvas is there, or on its way under the loading screen. */
  readonly paintsOnCard = computed(() => this.pixiLive() || this.covered() && this.renderer() === 'pixi');
  foregroundVisual(id: number): boolean { const focus = this.ultimate(); return !!focus && id > focus.afterId; }
  visualZ(id: number, back: number, front: number): number { return this.foregroundVisual(id) ? front : back; }
  private readonly effectClocks = new PlaybackClocks();
  private readonly heldAnimations = new Set<Animation>();
  private effectTime(id: number): number {
    const focus = this.ultimate();
    return this.effectClocks.sample(String(id), this.vclock, !!focus && id <= focus.afterId);
  }
  /** Battle engine snapshot time. Standalone views without one retain their display clock. */
  readonly gameTime = input<number | undefined>(undefined);
  readonly gameStep = input(.05);
  private lastGameTime = 0;
  private gameClockOffset = 0;
  /** debug: lines from each monster to its target (board cell coordinates incl. scenery rows) */
  readonly targetLines = computed(() => {
    if (!this.debug()) return [];
    const byId = new Map(this.units().map(u => [u.id, u]));
    return this.units()
      .filter(u => u.alive && u.debug && u.targetId != null && byId.get(u.targetId!)?.alive)
      .map(u => {
        const t = byId.get(u.targetId!)!;
        return { id: u.id, x1: u.c + 0.5, y1: u.r + SCENERY_ROWS + 0.5, x2: t.c + 0.5, y2: t.r + SCENERY_ROWS + 0.5 };
      });
  });

  readonly rows = BOARD_ROWS + SCENERY_ROWS;
  readonly cols = BOARD_COLS;

  /**
   * ตัวที่ยืนช่องเดียวกัน: เรียงเป็นแถวเฉียง หน้า (ต่ำกว่า ใกล้ศัตรู: แทงก์/นักสู้ก่อน) → หลัง (สูงกว่า) — `stackSlot`
   * สองฝ่ายในช่องเดียว: แต่ละฝ่ายอยู่ครึ่งฝั่งของตัวเอง · แสดงผลอย่างเดียว เอนจินไม่รู้
   * คืน [dx%, dy%, ลำดับชั้น, ลำดับในกอง (ยกหลอดเลือดขึ้นทีละชั้นไม่ให้ทับกัน)] ตาม id
   */
  readonly spread = computed(() => {
    // Group in world coordinates so a camera pan cannot reshuffle a stationary formation.
    const scroll = this.scroll();
    const groupOf = (u: UnitView) => Math.round(u.r * 2) * 1000 + Math.round((u.c + scroll) * 2);
    const groups = new Map<number, UnitView[]>();
    const out = new Map<number, [number, number, number, number]>();
    for (const u of this.units()) {
      if (!u.alive) continue;
      // a unit walking through (the party run between waves, a step in combat) is not shoved aside: grouping it with
      // whoever stands on the cell it crosses made both lurch sideways mid-run (user 2026-12-10). It stacks once it stops.
      if (u.moving || u.seal) {
        out.set(u.id, [0, 0, 0, 0]);
        continue;
      }
      const k = groupOf(u);
      groups.set(k, [...(groups.get(k) ?? []), u]);
    }
    for (const list of groups.values()) {
      if (list.length === 1) {
        out.set(list[0].id, [0, 0, 0, 0]);
        continue;
      }
      // two teams on one cell: each keeps its own half (allies left, foes right), then staggers within it
      const mixed = list.some(u => u.side !== list[0].side);
      for (const side of [...new Set(list.map(u => u.side))]) {
        const team = list.filter(u => u.side === side).sort((a, b) => FRONT_RANK[a.cls] - FRONT_RANK[b.cls] || a.id - b.id);
        const toward = side === 'ally' ? 1 : -1;
        team.forEach((u, i) => {
          const [dx, dy] = stackSlot(i, team.length);
          out.set(u.id, [toward * (mixed ? dx - STACK_HALF - (team.length > 1 ? 24 : 0) : dx), dy, dy > 0 ? 2 : 1, i]);
        });
      }
    }
    // teammates on neighbouring cells drawn almost on top of each other (a melee half-lane lean onto the next lane):
    // ease them apart sideways, the front line forward
    const still = this.units().filter(u => u.alive && !u.moving && !u.seal);
    for (let i = 0; i < still.length; i++) {
      for (let j = i + 1; j < still.length; j++) {
        const a = still[i], b = still[j];
        if (a.side !== b.side || groupOf(a) === groupOf(b)) continue;
        const oa = out.get(a.id)!, ob = out.get(b.id)!, toward = a.side === 'ally' ? 1 : -1;
        const ahead = (a.c + oa[0] / 100 - (b.c + ob[0] / 100)) * toward;
        const dy = Math.abs(a.r + oa[1] / 100 - (b.r + ob[1] / 100));
        const gap = Math.max(0.35, NEAR_X - dy * 0.5);
        if (Math.abs(ahead) >= gap || dy >= NEAR_Y) continue;
        // keep their order (the one already ahead stays ahead); a tie goes to the front line
        const aFront = Math.abs(ahead) > 0.02 ? ahead > 0 : (FRONT_RANK[a.cls] - FRONT_RANK[b.cls] || a.id - b.id) <= 0;
        const [front, back] = aFront ? [oa, ob] : [ob, oa];
        const push = ((gap - Math.abs(ahead)) / 2) * 100 * toward;
        front[0] += push;
        back[0] -= push;
      }
    }
    // Adjacent melee columns can be just half a cell apart. Keep a small readable gap
    // through the front line, respecting assassins already standing behind their target.
    for (const ally of still) {
      if (ally.side !== 'ally') continue;
      const a = out.get(ally.id)!;
      for (const enemy of still) {
        if (enemy.side === 'ally' || groupOf(ally) === groupOf(enemy)) continue;
        const b = out.get(enemy.id)!;
        const dy = Math.abs(ally.r - enemy.r + (a[1] - b[1]) / 100);
        if (dy >= .45 - 1e-6) continue;
        const direction = enemy.c < ally.c ? -1 : 1;
        const gap = (enemy.c - ally.c + (b[0] - a[0]) / 100) * direction;
        const push = Math.min(.24, (.78 - dy * .6 - gap) / 2);
        if (push <= 0) continue;
        a[0] -= direction * push * 100;
        b[0] += direction * push * 100;
      }
    }
    return out;
  });

  // ---------------------------------------------------------------- smooth unit motion
  /** battle: engine step counter (a new snapshot pair) — with `alpha`, positions are interpolated by game time */
  readonly tick = input<number | undefined>(undefined);
  /** battle: how far the display is between the last two engine steps (0–1), read every frame */
  readonly alpha = input<(() => number) | undefined>(undefined);
  /**
   * Units (and the camera) are moved by a requestAnimationFrame loop, never by a CSS transition per snapshot.
   * Battle (tick + alpha given): fixed-timestep interpolation — previous step → last step at alpha, i.e. exactly where
   * the game is at this display frame, independent of when change detection ran — then a short exponential follow
   * (τ 55 ms) that irons out the engine's own unevenness (a step ending mid-tick, re-targets). Elsewhere (sprite lab):
   * tween from the drawn position to the new one over the measured snapshot interval.
   * Positions are in % of a cell (the same numbers as `pos()`).
   */
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly injector = inject(Injector);
  /** live lists: no search through the page on every frame */
  private readonly unitEls = this.host.nativeElement.getElementsByClassName('unit') as HTMLCollectionOf<HTMLElement>;
  private readonly fxEls = this.host.nativeElement.getElementsByClassName('fx-wrap') as HTMLCollectionOf<HTMLElement>;
  /** Top-left of the rendered cell, including scenery rows, interpolation and formation offsets. */
  drawnCell(id: number) {
    const pos = this.st.get(id)?.draw;
    const offset = this.off.get(id)?.cur;
    return pos && { x: (pos[0] + (offset?.[0] ?? 0)) / 100, y: (pos[1] + (offset?.[1] ?? 0)) / 100 };
  }

  actorCenter(id: number) {
    const p = this.drawnCell(id);
    return p && { x: p.x + .5, y: p.y + .48 };
  }

  /** per unit: last two snapshot positions (prev → cur), the drawn position, and the tween start (no-alpha mode) */
  private readonly st = new Map<number, { prev: [number, number]; cur: [number, number]; draw: [number, number]; t0: number; from: [number, number] }>();
  /** stacking offset on a shared cell (spread): eased separately toward its target, so re-stacking never jerks the walk */
  private readonly off = new Map<number, { cur: [number, number]; to: [number, number] }>();
  private readonly drawn = new Map<number, string>();
  /** first position of each unit (static template binding → no flash at 0,0 before the loop writes it) */
  private readonly spawnAt = new Map<number, string>();
  /** camera (scroll) the same way: prev → cur by alpha, followed */
  private cam = { prev: 0, cur: 0, draw: 0, init: false };
  private lastTick?: number;
  private lastSnap = 0;
  private lastFrame = 0;
  /** measured ms between snapshots (EMA) — the tween length without alpha */
  private gap = 50;
  private raf = 0;
  /** ONE visual game clock (s): advances × battle speed, stands still while frozen · idle breath clock (real s) */
  private vclock = 0;
  private readonly fxSprites = viewChildren(FxSpriteComponent);
  private readonly fxAnchors = new FxAnchors(SCENERY_ROWS);
  private idleClock = 0;
  private pixi: PixiUnitLayer | null = null;
  private pixiPending = false;
  private pixiInit: Promise<PixiUnitLayer | null> | null = null;
  private pixiGeneration = 0;
  private destroyed = false;
  private pixiHost?: HTMLElement;
  private resizeObs?: ResizeObserver;
  private boardWidth = 0;
  private pxOn = new Set<number>();
  private fxPxOn = new Set<number>();
  private boltPxOn = new Set<number>();

  constructor() {
    effect(() => {
      const us = this.units();
      const sp = this.spread();
      const tk = this.tick();
      const sc = this.scroll(), actor = this.ultimate()?.actor;
      untracked(() => this.retarget(us, sp, tk, sc, actor));
    });
    const zone = inject(NgZone);
    afterNextRender(() => zone.runOutsideAngular(() => (this.raf = requestAnimationFrame(this.frame))));
    inject(DestroyRef).onDestroy(() => {
      this.destroyed = true;
      cancelAnimationFrame(this.raf);
      this.heldAnimations.clear();
      this.effectClocks.clear();
      this.fxAnchors.clear();
      this.stopPixi();
    });
    // the Pixi renderer: created lazily (its own chunk) when switched on, torn down when switched off
    effect(() => {
      const want = this.renderer() === 'pixi';
      untracked(() => (want ? this.startPixi() : this.stopPixi()));
    });
  }

  /**
   * Pixi draws this file from its first frame on, so the DOM copy is born hidden (`.px`). It used to show for one
   * frame, which made the browser decode the whole strip a second time.
   */
  onCard(file: string | undefined, crisp = false): boolean {
    return this.covered() && this.renderer() === 'pixi' || this.pixiLive() && !!this.pixi?.ready(file, crisp);
  }
  /** a bar's filling, 0–100 % of its width */
  fill(percent: number): string {
    return `${Math.min(100, Math.max(0, percent)) / 100} 1`;
  }
  fxFile(name: string): string | undefined {
    return FX[name]?.file;
  }

  private boardEl(): HTMLElement | null {
    return this.host.nativeElement.querySelector<HTMLElement>('.board');
  }

  private startPixi(): void {
    if (this.destroyed || this.pixi || this.pixiPending || typeof window === 'undefined') return;
    const board = this.boardEl();
    if (!board) {
      afterNextRender(() => this.startPixi(), { injector: this.injector });
      return;
    }
    this.pixiPending = true;
    const generation = ++this.pixiGeneration;
    const host = document.createElement('div');
    host.className = 'pixi-host';
    // created at runtime (no encapsulation attribute): inline styles · above the 'under' FX (z 5), below DOM FX / bars
    // expanded scenery: reach up to the board top so tall FX above the lanes are not cut at the camera layer's edge
    // side bleed: reach the window's sides so wide FX on the outer columns are not cut at the board's edge
    host.style.cssText = 'position:absolute;inset:calc(-1 * var(--scenery-extra, 0px)) calc(-1 * var(--side-bleed, 0px)) 0;z-index:6;pointer-events:none;';
    (board.querySelector<HTMLElement>(':scope > .cam') ?? board).appendChild(host);
    this.pixiHost = host;
    // chunk load failure (offline / stale deploy) = stay DOM, like a device without WebGL
    // outside Angular: Pixi keeps a clock of its own, and every beat of it would check the whole page again
    this.pixiInit = this.zone.runOutsideAngular(() => import('../render/pixi-units')
      .then(m => m.PixiUnitLayer.create(host, host.clientWidth, host.clientHeight, () => this.zone.run(() => this.restartPixi(generation))))
      .catch(() => null)).then(layer => {
      if (generation === this.pixiGeneration) this.pixiPending = false;
      if (!layer || this.destroyed || generation !== this.pixiGeneration || this.renderer() !== 'pixi') {
        layer?.destroy();
        host.remove();
        return null;
      }
      this.pixi = layer;
      this.pixiLive.set(true);
      // the host, not the board: a wider window can grow the side margins while the board keeps its size
      this.boardWidth = board.clientWidth;
      this.resizeObs = new ResizeObserver(() => {
        this.boardWidth = board.clientWidth;
        this.pixi?.resize(host.clientWidth, host.clientHeight);
      });
      this.resizeObs.observe(host);
      this.resizeObs.observe(board);
      return layer;
    });
  }

  /** The browser took the canvas away (a phone page in the background): the DOM draws until a new one is ready. */
  private restartPixi(generation: number): void {
    if (this.destroyed || generation !== this.pixiGeneration) return;
    this.problems.note('การ์ดจอทิ้งภาพของสนามรบ (webglcontextlost)');
    this.stopPixi();
    if (this.renderer() === 'pixi') this.startPixi();
  }

  /** Battle loading: puts one sheet on the graphics card. Null = no WebGL here, the DOM renderer decodes them. */
  async cardLoader(): Promise<((file: string) => Promise<boolean>) | null> {
    if (this.renderer() !== 'pixi') return null;
    this.startPixi();
    const layer = await this.pixiInit;
    if (!layer || this.destroyed) return null;
    layer.fit((this.boardEl()?.clientWidth ?? 0) / this.cols);
    return file => layer.loadForBattle(file);
  }

  private stopPixi(): void {
    this.pixiGeneration++;
    this.pixiPending = false;
    this.pixiInit = null;
    this.resizeObs?.disconnect();
    this.pixi?.destroy();
    this.pixi = null;
    this.pixiLive.set(false);
    this.pixiHost?.remove();
    this.pixiHost = undefined;
    for (const id of this.pxOn) this.host.nativeElement.querySelector(`.unit[data-uid="${id}"]`)?.classList.remove('px');
    this.pxOn.clear();
    for (const id of this.fxPxOn) this.host.nativeElement.querySelector(`.fx-wrap[data-fx="${id}"]`)?.classList.remove('px');
    this.fxPxOn.clear();
    for (const id of this.boltPxOn) this.host.nativeElement.querySelector(`app-projectile[data-proj="${id}"]`)?.classList.remove('px');
    this.boltPxOn.clear();
  }

  /** Wait for the actual mounted renderer; unavailable WebGL retains the DOM fallback. */
  async prepareBattle(files: readonly string[], token: BattleLoadToken): Promise<'pixi' | 'dom'> {
    await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
    if (token.cancelled || this.destroyed) return 'dom';
    if (this.renderer() === 'pixi') {
      this.startPixi();
      const layer = await this.pixiInit;
      if (token.cancelled || this.destroyed) return 'dom';
      if (layer) {
        layer.fit((this.boardEl()?.clientWidth ?? 0) / this.cols);
        try {
          await layer.prepareBattle(files, token);
          if (this.painter) layer.warmScene([...this.paintCuts(), ...allSealStones()]);
        }
        catch { this.stopPixi(); } // context/upload failure: decode the sheets for DOM before entry can finish
      }
    }
    // The first prepared native frame must be painted before the overlay is allowed to announce Battle Start.
    await new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));
    if (!token.cancelled && !this.destroyed) {
      try { this.pixi?.finishPreparation(); } catch { this.stopPixi(); }
    }
    return this.pixi ? 'pixi' : 'dom';
  }

  /** this frame's units for the Pixi layer (same interpolated positions as the DOM units) */
  /** FxDef.followLag: the trailing drawn position of each lagging attached FX (Pixi) */
  private lagged = new Map<number, { x: number; y: number; at: number }>();

  private drawPixi(els: HTMLElement[]): void {
    const board = this.boardEl();
    if (!this.pixi || !board) return;
    // measured by an observer: asking the page here would settle its layout in the middle of every frame
    const cell = (this.boardWidth || board.clientWidth) / this.cols;
    const byId = new Map(this.units().map(u => [u.id, u]));
    const anims = this.anims();
    const list: PixiUnit[] = [];
    const now = performance.now();
    const elOf = new Map<number, HTMLElement>();
    const props: PixiProp[] = [];
    for (const el of els) {
      const id = Number(el.dataset['uid']);
      const u = byId.get(id);
      const s = this.st.get(id);
      if (u?.seal && s) {
        // a stone among the fighters: whoever stands in front of it has to cover it
        const cut = sealStone(u.seal.energy, !u.seal.remaining ? 'spent' : u.broken && u.alive ? 'broken' : 'lit');
        if (cut) {
          const o = this.off.get(id);
          elOf.set(id, el);
          props.push({ id, cut, z: this.unitZ(u), alpha: this.opacityOf(u),
            ...sealStoneBox((s.draw[0] + (o?.cur[0] ?? 0)) / 100 * cell, (s.draw[1] + (o?.cur[1] ?? 0)) / 100 * cell, cell) });
        }
        continue;
      }
      if (!u || !s || !u.sprite || !SHEETS[u.sprite]) continue;
      elOf.set(id, el);
      const o = this.off.get(id);
      const a = anims[id] ?? { anim: 'idle' as SpriteAnim, key: 0 };
      list.push({
        id,
        sheet: u.sprite,
        x: ((s.draw[0] + (o?.cur[0] ?? 0)) / 100) * cell,
        y: ((s.draw[1] + (o?.cur[1] ?? 0)) / 100) * cell,
        flip: !!u.flip,
        z: this.unitZ(u),
        alpha: this.opacityOf(u),
        req: { anim: a.anim, castTime: a.castTime, castClip: a.castClip, force: a.force },
        key: a.key,
        moving: u.moving === undefined ? undefined : !!u.moving && u.alive,
        pace: u.pace,
        look: unitLook(u),
        hit: u.hit,
      });
    }
    // skill FX: the cell they were placed on, or (attached auras) their unit's drawn cell this frame
    const fx: PixiFx[] = this.visibleFx().map(f => {
      const anchor = this.fxAnchors.at(f.id);
      const anchored = anchor && (anchor.follow != null || anchor.axis || anchor.freezes);
      let x = (anchored ? anchor.x / 100 : f.c) * cell;
      let y = (anchored ? anchor.y / 100 : f.r + SCENERY_ROWS) * cell;
      const lag = f.follow != null ? FX[f.name]?.followLag : undefined;
      if (lag) {   // a floating companion trails its owner a little (exponential follow, snaps back after a teleport)
        const p = this.lagged.get(f.id);
        if (p && Math.hypot(x - p.x, y - p.y) < cell * 2.5) {
          const k = 1 - Math.exp(-Math.min(100, now - p.at) / lag);
          x = p.x + (x - p.x) * k;
          y = p.y + (y - p.y) * k;
        }
        this.lagged.set(f.id, { x, y, at: now });
      }
      return {
        id: f.id,
        name: f.name,
        x,
        y,
        angle: anchor?.outward && f.role === 'trail' ? anchor.outward.angle : f.angle,
        flip: anchor?.outward && f.role !== 'trail' ? anchor.outward.flip : !!f.flip,
        motionY: anchor?.outward?.dySign,
        offset: f.offset, delayMs: f.delayMs, scale: f.scale, stretch: f.stretch, track: f.track, additive: f.additive,
        under: !!f.under,
        managed: !!f.managed,
        loop: !!f.loop,
      };
    });
    if (this.lagged.size) {
      const ids = new Set(fx.map(f => f.id));
      for (const id of this.lagged.keys()) if (!ids.has(id)) this.lagged.delete(id);
    }
    const bolts: PixiBolt[] = this.projectiles().map(p => ({ id: p.id, name: p.name, from: p.from, to: p.to, flight: p.flight }));
    // the canvas starts `--scenery-extra` above and `--side-bleed` left of the camera layer
    this.pixi.setOrigin(this.sideBleed(), this.sceneryExtraRows() * cell);
    const out = this.pixi.draw(list, cell, this.vclock, this.idleClock, fx, bolts, this.ultimate(), this.painter, props);
    const drawn = out.units;
    for (const p of props) drawn.add(p.id);
    this.hideDrawn(out.fx, this.fxPxOn, id => `.fx-wrap[data-fx="${id}"]`);
    this.hideDrawn(out.bolts, this.boltPxOn, id => `app-projectile[data-proj="${id}"]`);
    // the DOM sheet of a unit Pixi draws is hidden (bars, cast bar, focus mark … stay DOM)
    for (const [id, el] of elOf) {
      const on = drawn.has(id);
      if (on !== this.pxOn.has(id)) {
        el.classList.toggle('px', on);
        if (on) this.pxOn.add(id);
        else this.pxOn.delete(id);
      }
    }
  }

  /** Per unit: the state it is in, for how long on the game clock (a held unit does not go on fading), and what it was before. */
  private readonly fades = new Map<number, { state: string; age: number; at: number; from: number; value: number }>();
  private opacityOf(u: UnitView): number {
    const now: FadeState = { alive: u.alive, reviving: !!u.reviving, blink: !!u.blink && u.blinkFade !== false && !u.echo, echo: !!u.echo, sprite: !!u.sprite, untargetable: !!u.untargetable };
    const state = `${now.alive}|${now.reviving}|${now.blink}`, focus = this.ultimate();
    let f = this.fades.get(u.id);
    if (!f || f.state !== state) this.fades.set(u.id, f = { state, age: 0, at: this.vclock, from: f?.value ?? 1, value: 1 });
    if (!focus || focus.actor === u.id) f.age += this.vclock - f.at;
    f.at = this.vclock;
    return f.value = unitFade(now, f.age, f.from);
  }

  /** the DOM copy of what Pixi drew this frame gets `.px` (hidden) — once per id */
  private hideDrawn(ids: Set<number>, on: Set<number>, sel: (id: number) => string): void {
    for (const id of ids) {
      if (on.has(id)) continue;
      const el = this.host.nativeElement.querySelector(sel(id));
      if (el) (el.classList.add('px'), on.add(id));
    }
    for (const id of on) if (!ids.has(id)) on.delete(id);
  }

  /** cell position in % of a cell (what `pos()` writes) */
  private base(u: UnitView): [number, number] {
    return [u.c * 100, (u.r + SCENERY_ROWS) * 100];
  }

  private retarget(us: UnitView[], sp: Map<number, [number, number, number, number]>, tk: number | undefined, scroll: number, actor?: number): void {
    const now = performance.now();
    const dt = now - this.lastSnap;
    if (dt > 25 && dt < 200) this.gap = Math.min(110, Math.max(this.tickMs(), this.gap * 0.8 + dt * 0.2));
    this.lastSnap = now;
    // a new engine step: what was "current" becomes "previous" (extra snapshots inside a step only update current)
    const stepped = tk !== undefined && tk !== this.lastTick;
    this.lastTick = tk;
    if (stepped) {
      for (const s of this.st.values()) s.prev = s.cur;
      this.cam.prev = this.cam.cur;
    }
    if (!this.cam.init) this.cam = { prev: scroll, cur: scroll, draw: scroll, init: true };
    this.cam.cur = scroll;
    if (Math.abs(this.cam.cur - this.cam.draw) > 3) this.cam = { prev: scroll, cur: scroll, draw: scroll, init: true };
    const live = new Set<number>();
    for (const u of us) {
      live.add(u.id);
      // A frozen body and its contact point must retain the same drawn pose throughout the cut-in.
      if (actor != null && u.id !== actor && this.drawn.has(u.id)) continue;
      const t = this.base(u);
      const [ox, oy] = sp.get(u.id) ?? [0, 0];
      const o = this.off.get(u.id);
      if (o) o.to = [ox, oy];
      else this.off.set(u.id, { cur: [ox, oy], to: [ox, oy] });
      if (!this.spawnAt.has(u.id)) this.spawnAt.set(u.id, `translate(${t[0] + ox}%, ${t[1] + oy}%)`);
      const s = this.st.get(u.id);
      // blink / teleport / first sight: jump
      const snap = !s || u.blink || Math.abs(t[0] - s.draw[0]) > 250 || Math.abs(t[1] - s.draw[1]) > 250;
      if (snap || u.planted) {
        this.st.set(u.id, { prev: t, cur: t, draw: t, t0: now, from: t });
        if (snap) this.off.get(u.id)!.cur = [ox, oy];
        continue;
      }
      if (s.cur[0] !== t[0] || s.cur[1] !== t[1]) {
        s.from = [...s.draw];
        s.t0 = now;
      }
      s.cur = t;
    }
    for (const id of [...this.st.keys()]) if (!live.has(id)) (this.st.delete(id), this.off.delete(id), this.drawn.delete(id), this.fades.delete(id));
  }

  private readonly frame = (stamp: number): void => {
    if (!frameDue(stamp)) { this.raf = requestAnimationFrame(this.frame); return; }
    const now = performance.now();
    const gap = now - (this.lastFrame || now), dt = Math.min(100, gap);
    this.lastFrame = now;
    const alphaFn = this.alpha();
    if (alphaFn && !this.covered() && !this.frozen()?.()) this.pixi?.sample(gap);
    const a = alphaFn ? alphaFn() : 0;
    const follow = 1 - Math.exp(-dt / 55);
    if (!this.frozen()?.()) {
      const snapshot = this.gameTime();
      if (snapshot == null) this.vclock += (dt / 1000) * this.speed();
      else {
        const sample = visualGameClock(snapshot, alphaFn ? a : 1, this.gameStep() * this.speed());
        // A new run may reset simulation time; existing visual instances still use a monotonic local clock.
        if (snapshot < this.lastGameTime - 1e-8) this.gameClockOffset = this.vclock - sample;
        this.lastGameTime = snapshot;
        this.vclock = Math.max(this.vclock, this.gameClockOffset + sample);
      }
      this.idleClock += dt / 1000;
    }
    const ease = 1 - Math.exp(-dt / 90);
    const els = Array.from(this.unitEls);
    for (const el of els) {
      const id = Number(el.dataset['uid']);
      const s = this.st.get(id);
      if (!s) continue;
      if (this.ultimate() && id !== this.ultimate()!.actor && this.drawn.has(id)) continue;
      if (alphaFn) {
        const tx = s.prev[0] + (s.cur[0] - s.prev[0]) * a;
        const ty = s.prev[1] + (s.cur[1] - s.prev[1]) * a;
        s.draw = [s.draw[0] + (tx - s.draw[0]) * follow, s.draw[1] + (ty - s.draw[1]) * follow];
      } else {
        const k = Math.min(1, Math.max(0, (now - s.t0) / this.gap));
        s.draw = [s.from[0] + (s.cur[0] - s.from[0]) * k, s.from[1] + (s.cur[1] - s.from[1]) * k];
      }
      const o = this.off.get(id);
      if (o) o.cur = [o.cur[0] + (o.to[0] - o.cur[0]) * ease, o.cur[1] + (o.to[1] - o.cur[1]) * ease];
      const tf = `translate(${(s.draw[0] + (o?.cur[0] ?? 0)).toFixed(2)}%, ${(s.draw[1] + (o?.cur[1] ?? 0)).toFixed(2)}%)`;
      if (this.drawn.get(id) !== tf || el.style.transform !== tf) {
        el.style.transform = tf;
        this.drawn.set(id, tf);
      }
    }
    this.fxAnchors.sync(this.fx(), id => this.effectTime(id), this.cam.draw * 100, id => {
      const p = this.drawnCell(id);
      return p && { x: p.x * 100, y: p.y * 100 };
    });
    if (this.pixi) this.drawPixi(els);
    let completed: number[] | undefined;
    for (const sprite of this.fxSprites()) {
      const track = sprite.track();
      if (!track && !sprite.def().syncFrames) continue;
      const hidden = this.fxPxOn.has(sprite.instanceId());
      const anchor = this.fxAnchors.at(sprite.instanceId());
      if (anchor) {
        const elapsed = (this.effectTime(sprite.instanceId()) - anchor.born) * 1000;
        if (!hidden) sprite.drawTrack(elapsed, anchor.outward);
        if (track && elapsed >= sprite.delayMs() + track.durationMs && this.fxAnchors.complete(sprite.instanceId())) {
          (completed ??= []).push(sprite.instanceId());
        }
      }
    }
    if (completed) this.zone.run(() => this.finishedFx.emit(completed!));
    for (const f of this.fx()) this.effectTime(f.id);
    this.effectClocks.retain(new Set(this.fx().map(f => String(f.id))));
    this.syncPlaybackAnimations();
    // attached FX (auras / guards / fields) ride on their unit: same drawn transform as the unit this frame
    for (const el of Array.from(this.fxEls)) {
      if (el.classList.contains('px')) continue;
      const anchor = this.fxAnchors.at(Number(el.dataset['fx']));
      const tf = anchor && (anchor.freezes || anchor.axis) ? `translate(${anchor.x.toFixed(2)}%, ${anchor.y.toFixed(2)}%)`
        : anchor?.follow != null ? this.drawn.get(anchor.follow) : undefined;
      if (tf && el.style.transform !== tf) el.style.transform = tf;
    }
    // camera: background parallax reads --shift from the board (FieldComponent [live])
    if (alphaFn) {
      const c = this.cam.prev + (this.cam.cur - this.cam.prev) * a;
      this.cam.draw += (c - this.cam.draw) * follow;
      const v = this.cam.draw.toFixed(4);
      if (this.host.nativeElement.style.getPropertyValue('--shift') !== v) {
        this.host.nativeElement.style.setProperty('--shift', v);
        // the full-screen painted map (a sibling of the board) pans with the same interpolated camera
        this.host.nativeElement.parentElement?.style.setProperty('--shift', v);
      }
    }
    this.raf = requestAnimationFrame(this.frame);
  };

  /** DOM fallback and decorations use the same exclusive hold as Pixi, including animations born mid-cast. */
  private syncPlaybackAnimations(): void {
    const focus = this.ultimate(), frozen = !!this.frozen()?.();
    if (!focus && !frozen && !this.heldAnimations.size) return;
    const live = new Set(this.host.nativeElement.getAnimations({ subtree: true }));
    for (const animation of live) {
      const target = (animation.effect as KeyframeEffect | null)?.target;
      if (!(target instanceof Element)) continue;
      const unit = target.closest<HTMLElement>('.unit[data-uid]');
      const visual = target.closest<HTMLElement>('[data-fx], [data-proj], [data-visual]');
      const visualId = Number(visual?.dataset['fx'] ?? visual?.dataset['proj'] ?? visual?.dataset['visual']);
      const held = frozen || (!!focus && (unit ? Number(unit.dataset['uid']) !== focus.actor
        : visual ? visualId <= focus.afterId : !!target.closest('.zone-wrap')));
      if (held) {
        if (animation.playState === 'running') { animation.pause(); this.heldAnimations.add(animation); }
      } else if (this.heldAnimations.delete(animation) && animation.playState === 'paused') animation.play();
    }
    for (const a of this.heldAnimations) if (!live.has(a)) this.heldAnimations.delete(a);
  }

  /** template: the position a unit first appeared at (afterwards the frame loop owns `transform`) */
  spawnPos(u: UnitView): string {
    return this.spawnAt.get(u.id) ?? this.unitPos(u);
  }

  pos(r: number, c: number, dx = 0, dy = 0): string {
    return `translate(${c * 100 + dx}%, ${(r + SCENERY_ROWS) * 100 + dy}%)`;
  }

  unitPos(u: UnitView): string {
    const [dx, dy] = this.spread().get(u.id) ?? [0, 0];
    return this.pos(u.r, u.c, dx, dy);
  }

  castBottom(u: UnitView): string {
    const tokenTop = u.mock
      ? 92 - 60 * u.mock.size / (u.mock.shape === 'capsule' ? .72 : 1)
      : u.boss || u.elite ? 6 : 14;
    const aboveHead = castBarBottom(u.sprite, SHEETS[u.sprite ?? ''], this.anims()[u.id]?.castClip, tokenTop);
    const floor = u.r + SCENERY_ROWS + this.sceneryExtraRows() + 1;
    return `min(${aboveHead}%, calc(${floor} * var(--cell) - 52px))`;
  }

  /** a living foe on the 16 columns can be tapped; one still walking in over the side margin is only drawn */
  pickable(u: UnitView): boolean {
    return u.side === 'enemy' && u.alive && u.c > -1 && u.c < this.cols;
  }

  /** caster standing in the outer columns: its cast bar hugs the inside of the field */
  edgeOf(u: UnitView): 'l' | 'r' | '' {
    return u.c < 1 ? 'l' : u.c > this.cols - 2 ? 'r' : '';
  }

  /** ตัวที่อยู่ต่ำกว่า (ใกล้จอ) วาดทับตัวที่อยู่สูงกว่า */
  unitZ(u: UnitView): number {
    const dy = this.spread().get(u.id)?.[1] ?? 0;
    const z = Math.round((u.r + SCENERY_ROWS + dy / 100) * 10) + (u.alive ? 3 : 0);
    return this.ultimate()?.actor === u.id ? 400 + z : z;
  }
}
