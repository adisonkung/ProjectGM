import { LabHeaderComponent } from '../../shared/lab-header.component';
import { guardianOffsetX, guardianPose, AEGIS_BEAM_MOTION } from '../../battle/render/guardian-motion';
import { bodyFrontCell } from '../../battle/engine/footprint';
import { monsterReview } from './monster-review';
import { Cell } from '../../core/models/unit';
import { footprintBounds } from '../../battle/engine/footprint';
import { isBossRank } from '../../core/models/monster';
import { UnitFootprint } from '../../core/models/unit';
import { MONSTER_SKILLS, PROJECTILES } from '../../core/data/monsters';
import { edgeBeamStretch } from '../../battle/render/fx-clip';
import { GameAccessService } from '../../core/services/game-access.service';
import { TowerOrnamentComponent } from '../tower/tower-ornament.component';
import { CitadelIconComponent } from '../../shared/citadel-icon.component';
import { heroArt } from '../../core/data/hero-art';
import { CitadelFrameComponent } from '../../shared/citadel-frame.component';
import { sequenceFx } from '../../battle/render/sequence-fx';
import { Component, computed, effect, ElementRef, inject, OnDestroy, signal, viewChild } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AnimState, BoardComponent, damageFloat, FloatText, FxView, ProjectileView, UnitView } from '../../battle/board/board.component';
import { fxDuration } from '../../battle/fx-sprite/fx-sprite.component';
import { projectileLife } from '../../battle/projectile/projectile.component';
import { playImpactFeel } from '../../battle/impact-feel/impact-feel';
import { BoardRenderer, savedRenderer, saveRenderer } from '../../battle/render/renderer-pref';
import { LANES, SCENERY_ROWS } from '../../battle/engine/grid';
import { BACKGROUNDS } from '../../core/data/backgrounds';
import { MONSTERS } from '../../core/data/monsters';
import { HEROES } from '../../core/data/heroes';
import { CLASS_PROJECTILE, animOf, clipClock, eventFeelOf, FX, fxAttached, fxFor, fxOffset, FxTrigger, FRAME_MS, IDLE_FRAME_MS, impactFeelOf, SHEETS, SkillKind, SpriteAnim } from '../../core/data/sprites';
import { kitOf } from '../../core/data/hero-skills';
import { appliedStatusFx, fxAim, fxLayers, fxSpan, projectileOf, projectileOrigin } from '../../core/data/sprites';
import { STATUS_ICONS } from '../../core/data/visuals';
import { groundFxCell } from '../../battle/render/fx-clip';
import { FieldFxPlayback } from '../../battle/render/field-fx';
import { StatusFxPlayback } from '../../battle/render/status-fx';
import { CompanionPlayback } from '../../battle/render/companion';
import { MotionFxPlayback } from '../../battle/render/motion-fx';
import { FightSound } from '../../battle/sound/fight-sound';
import { TRAINING_ALLY, ReviewSlot, skillReview, trialSlot, usesTrainingAllies } from './skill-review';
import { Relic, RelicKind, RelicStar, RelicStat } from '../../core/models/artifact';
import { KINDS, RELICS, RELIC_STATS, STATS, relicArt, relicFxName, relicValue } from '../../core/data/artifacts';

/** `m<i>` = the monster actor's i-th skill (every skill gets a button — bosses have 4–5) */
type MonsterSkillAction = `m${number}`;
type Action = 'broken' | 'idle' | 'walk' | 'attack' | 'hurt' | 'die' | SkillKind | MonsterSkillAction;
/** monster skill index of an action (-1 = not a monster skill button) */
const monsterSlot = (a: Action): number => /^m\d+$/.test(a) ? +a.slice(1) : -1;
/** scenery rows added above the lanes so tall boss casts / summon FX are not cut by the board's top edge */
export const LAB_SCENERY_EXTRA_ROWS = 3;

const HERO_ID = 1;
const DUMMY_IDS = [2, 3];
const DUMMY_SPRITE = 'enemy-straw-recruit.png';

/** Hero actions replay isolated BattleEngine samples on the same board as combat. */
@Component({
  selector: 'app-sprite-lab',
  providers: [FightSound],
  imports: [LabHeaderComponent, TowerOrnamentComponent, CitadelIconComponent, CitadelFrameComponent, BoardComponent, RouterLink],
  templateUrl: './sprite-lab.component.html',
  styles: `
    .lab {
      container-type: inline-size;
      padding: 12px;
      display: grid;
      gap: 10px;
      max-width: 1500px;
      margin: 0 auto;
    }
    header {
      display: flex;
      gap: 12px;
      align-items: center;
      flex-wrap: wrap;
    }
    h1 {
      font-size: 18px;
      margin: 0;
      flex: 1;
    }
    .comparison {
      margin: 0;
      text-align: center;
      font-size: 13px;
      color: #b9cee2;
    }
    .stage {
      position: relative;
      --cell: min(56px, 6.25cqw);
      width: calc(16 * var(--cell));
      max-width: 100%;
      margin: 0 auto;
    }
    .stage app-board {
      --cell: min(56px, 6.25cqw);
    }
    .lab-setup {
      position: relative;
      isolation: isolate;
      padding: 16px;
      display: flex;
      gap: 14px;
      flex-wrap: wrap;
      align-items: center;
    }
    .lab-setup label {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      min-width: 0;
    }
    .lab-setup select,
    .position-row input {
      background: #101922;
      color: #f4e1bb;
      border: 1px solid #b89653;
      padding: 8px;
      max-width: 100%;
      min-width: 0;
    }
    .position-settings {
      width: 100%;
    }
    .position-settings p {
      font-size: 13px;
      color: #cdbb94;
      margin: 6px 0;
    }
    .position-row {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-top: 8px;
    }
    .position-row button {
      min-width: 180px;
      text-align: left;
      max-width: 100%;
    }
    .position-row button.selected {
      border-color: #ffcc75;
      background: #503819;
    }
    .position-row input {
      width: 65px;
    }
    .placement-error {
      color: #ffb6a0 !important;
    }
    .placement-grid {
      position: absolute;
      left: 0;
      top: calc(var(--cell) * (2 + var(--lab-extra)));
      width: calc(var(--cell) * 16);
      height: calc(var(--cell) * 3);
      display: grid;
      grid-template-columns: repeat(16, 1fr);
      grid-template-rows: repeat(3, 1fr);
      z-index: 80;
    }
    .placement-grid button {
      position: relative;
      border: 1px solid #ffe6aa44;
      border-radius: 0;
      padding: 0;
      background: transparent;
      color: #ffe6b4;
      min-width: 0;
      overflow: hidden;
    }
    .placement-grid button.occupied {
      background: #c88d1b20;
      border-color: #f1c97588;
    }
    .placement-grid small {
      position: absolute;
      top: 2px;
      left: 2px;
      font: 10px monospace;
      text-shadow: 0 1px 3px #000;
    }
    .placement-grid span {
      font: 9px sans-serif;
      text-shadow: 0 1px 3px #000;
    }
    .mark {
      position: absolute;
      width: 9px;
      height: 9px;
      margin: -4.5px 0 0 -4.5px;
      border-radius: 50%;
      z-index: 300;
      pointer-events: none;
    }
    .mark.root {
      background: #ff3b3b;
      box-shadow: 0 0 0 2px #fff;
    }
    .mark.tip {
      background: #3bd1ff;
      box-shadow: 0 0 0 2px #fff;
    }
    .mark b {
      position: absolute;
      left: 10px;
      top: -4px;
      font: 600 9px monospace;
      color: #fff;
      text-shadow: 0 0 2px #000;
      white-space: nowrap;
    }
    .controls {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: center;
    }
    button {
      padding: 8px 14px;
      border-radius: 8px;
      border: 1px solid var(--line, #555);
      background: var(--panel2, #222);
      color: inherit;
    }
    button.on {
      outline: 2px solid var(--accent, #7cf);
    }
    .log {
      font: 12px/1.5 monospace;
      max-height: 180px;
      overflow: auto;
      margin: 0;
      padding-left: 20px;
    }
  `,
})
export class SpriteLabComponent implements OnDestroy {
  readonly access = inject(GameAccessService);
  readonly sceneryExtraRows = LAB_SCENERY_EXTRA_ROWS;
  readonly spriteHeroes = HEROES.filter((h) => h.sprite && SHEETS[h.sprite]);
  onFxFinished(ids: number[]): void {
    const done = new Set(ids);
    this.fx.update((list) => list.filter((f) => !done.has(f.id)));
  }

  private readonly qp = inject(ActivatedRoute).snapshot.queryParamMap;
  /** Optional lab-only comparison uses real roster sheets, never changes saves or combat. */
  readonly comparisonHeroes = HEROES.filter(
    (h) => (this.qp.get('compare') ?? '').split(',').includes(h.id) && h.sprite && SHEETS[h.sprite],
  ).slice(0, 2);
  readonly comparisonNames = this.comparisonHeroes.map((h) => h.name).join(' / ');
  readonly targetId = signal(this.qp.get('enemy') ?? 'dummy');
  readonly targetMonster = computed(() => MONSTERS[this.targetId()]);
  readonly actorMonsterId = signal(this.access.isGm() ? (this.qp.get('monster') ?? '') : '');
  readonly actorMonster = computed(() => MONSTERS[this.actorMonsterId()]);
  readonly spriteMonsters = Object.values(MONSTERS).filter((m) => !!SHEETS[m.animation.sheet ?? '']);
  readonly ordinaryMonsters = this.spriteMonsters.filter((m) => !isBossRank(m.rank));
  readonly bosses = this.spriteMonsters.filter((m) => isBossRank(m.rank));
  readonly targetCount = signal<number | null>(null);
  readonly cells = signal<Partial<Record<number, Cell>>>({});
  readonly selectedUnit = signal(1);
  readonly placementMessage = signal('');
  readonly showGrid = signal(false);
  readonly gridCells = Array.from({ length: 48 }, (_, i) => ({ r: Math.floor(i / 16), c: i % 16 }));
  readonly backgroundId = signal(this.qp.get('bg') ?? 'forest-1');
  readonly backgrounds = Object.keys(BACKGROUNDS);
  readonly previewBackground = computed(() => BACKGROUNDS[this.backgroundId()] ?? BACKGROUNDS['forest-1']);

  private get targetDistance(): number {
    const h = this.hero();
    const ranged = !this.actorMonster() && kitOf(h.id, h.cls).attack.delivery === 'PROJECTILE';
    return Math.min(5, Math.max(1, Number(this.qp.get('distance')) || (ranged ? 4 : 1)));
  }
  readonly targetTotal = computed(() => this.dummyIds.length);
  readonly initialStatus = this.qp.get('status') ?? '';
  private get dummyIds(): number[] {
    if (this.targetCount() != null) return Array.from({ length: this.targetCount()! }, (_, i) => i + 2);
    return this.qp.get('formation') === 'front2x3'
      ? [2, 3, 4, 5, 6, 7]
      : ['square', 'home', 'field'].includes(this.qp.get('formation') ?? '')
        ? [2, 3, 4, 5]
        : DUMMY_IDS;
  }
  private readonly reviewVitals = signal<Record<number, { hpPct: number; shieldPct: number }>>({});
  private readonly reviewLogicalPositions = signal<Partial<Record<number, Cell>>>({});
  private readonly reviewPositions = signal<Partial<Record<number, { r: number; c: number; flip?: boolean }>>>({});
  private readonly motionVisuals = new MotionFxPlayback({
    spawn: (name, source, loop) => {
      const u = this.units().find((u) => u.id === source)!;
      const id = ++this.id;
      this.fx.update((l) => [
        ...l,
        {
          id,
          name,
          r: u.r,
          c: u.c,
          angle: 0,
          flip: u.flip,
          offset: fxOffset(name),
          under: FX[name].layer === 'under',
          follow: source,
          managed: true,
          loop,
        },
      ]);
      return id;
    },
    remove: (ids) => this.fx.update((l) => l.filter((f) => !ids.includes(f.id))),
  });
  private readonly reviewStatuses = signal<Record<number, { id: string; left: number }[]>>({});
  /** units a monster review spawned (Call of the Forest summons …): lab id → monster definition id */
  private readonly reviewExtras = signal<Map<number, string>>(new Map());
  readonly heroId = signal(this.qp.get('hero') ?? 'bailong');
  readonly hero = computed(() => this.spriteHeroes.find((h) => h.id === this.heroId()) ?? this.spriteHeroes[0]);
  /** the same sounds as in a fight, loaded for the hero or monster on show */
  private readonly fightSound = inject(FightSound);
  private readonly loadSounds = effect(() => {
    const monster = this.actorMonster();
    void this.fightSound.prepare(monster ? [] : [this.hero().id, ...(this.artifact() ? [this.artifact()!.kind] : [])], monster ? [monster.id] : []);
  });
  readonly heroName = computed(() => this.actorMonster()?.name ?? this.hero()?.name ?? '');
  readonly heroPortrait = computed(() => heroArt(this.hero()?.id)?.portrait);
  readonly actionLabels: Record<Action, string> = {
    broken: 'Break',
    idle: 'Idle',
    walk: 'Walk',
    attack: 'Attack',
    hurt: 'Hurt',
    die: 'Die',
    skill: 'S1',
    skill2: 'S2',
    ult: 'ULT',
  };
  readonly animationInfo = computed(() => {
    const sheet = this.sheet();
    const m = this.actorMonster(),
      sk = m?.skills[monsterSlot(this.last())];
    const clip = m
      ? sk
        ? this.sheet()?.casts?.[MONSTER_SKILLS[sk]?.clip ?? '']
        : this.last() === 'broken'
          ? this.sheet()?.casts?.['broken']
          : this.sheet()?.anims[this.last() as SpriteAnim]
      : animOf(this.hero()?.sprite, this.last() as SpriteAnim);
    if (!sheet || !clip) return null;
    const clock = clipClock(this.last() === 'idle' ? { ...clip, ms: clip.ms ?? IDLE_FRAME_MS } : clip);
    return {
      frames: clock.count,
      fps: (clock.count / clock.total).toFixed(1),
      seconds: clock.total.toFixed(2),
      size: `${sheet.cellW} × ${sheet.cellH}`,
    };
  });
  readonly sheet = computed(() => SHEETS[this.actorMonster()?.animation.sheet ?? this.hero()?.sprite ?? '']);

  readonly speed = signal(1);
  /** same renderer switch as the battle (`?render=pixi|dom`, remembered) — check a clip exactly as the battle draws it */
  readonly renderer = signal<BoardRenderer>(
    this.qp.get('render') === 'pixi' ? 'pixi' : this.qp.get('render') === 'dom' ? 'dom' : savedRenderer(),
  );
  /** Pixi board clock stands still during the authored hit-stop (DOM animations are paused by playImpactFeel) */
  private hitStopUntil = 0;
  readonly frozen = (): boolean => performance.now() < this.hitStopUntil;
  readonly loop = signal(false);
  readonly faceLeft = signal(!!this.actorMonster());
  readonly showAnchors = signal(false);
  readonly last = signal<Action>('idle');
  /** blink clips (AnimDef.move): columns the hero is relocated by until the clip ends · own-fade = clip opacity */
  readonly blinked = signal<{ dc: number; ownFade: boolean } | null>(null);
  readonly anims = signal<Partial<Record<number, AnimState>>>({});
  readonly fx = signal<FxView[]>([]);
  private fieldVisuals = new FieldFxPlayback({
    spawn: (name, world, loop) => {
      const id = ++this.id;
      this.fx.update((l) => [
        ...l,
        {
          id,
          name,
          r: world.r,
          c: world.c,
          angle: 0,
          offset: fxOffset(name),
          under: FX[name].layer === 'under',
          managed: true,
          loop,
        },
      ]);
      return id;
    },
    remove: (ids) => this.fx.update((l) => l.filter((f) => !ids.includes(f.id))),
  });
  private statusVisuals = new StatusFxPlayback({
    spawn: (name, target, at, loop) => {
      const id = ++this.id;
      this.fx.update((l) => [
        ...l,
        {
          id,
          name,
          ...at,
          angle: 0,
          offset: fxOffset(name, this.units().find((u) => u.id === target)?.sprite),
          under: FX[name].layer === 'under',
          follow: target,
          managed: true,
          loop,
        },
      ]);
      return id;
    },
    remove: (ids) => this.fx.update((l) => l.filter((f) => !ids.includes(f.id))),
  });
  /** the floating companion (Nyra's crystal) — same controller as the battle page, on a lab clock (× speed) */
  private companionVisuals = new CompanionPlayback({
    spawn: (name, owner, loop, sprite) => {
      const u = this.units().find((u) => u.id === owner)!;
      const id = ++this.id;
      this.fx.update((l) => [
        ...l,
        {
          id,
          name,
          r: u.r,
          c: u.c,
          angle: 0,
          flip: !!u.flip,
          offset: fxOffset(name, sprite),
          under: FX[name].layer === 'under',
          follow: owner,
          managed: true,
          loop,
        },
      ]);
      return id;
    },
    remove: (ids) => this.fx.update((l) => l.filter((f) => !ids.includes(f.id))),
  });
  private labClock = 0;
  private readonly companionTimer = setInterval(() => {
    this.labClock += 0.05 * this.speed();
    this.syncCompanion();
  }, 50);
  private syncCompanion(): void {
    const sprite = this.actorMonster() ? undefined : this.hero()?.sprite;
    this.companionVisuals.sync(sprite ? [{ id: HERO_ID, sprite, alive: this.last() !== 'die' }] : [], this.labClock);
  }
  private companion(kind: SkillKind | null, event: Parameters<CompanionPlayback['handle']>[3]): void {
    if (kind) this.companionVisuals.handle(HERO_ID, this.hero().sprite, kind, event, this.labClock);
  }
  readonly projectiles = signal<ProjectileView[]>([]);
  readonly floats = signal<FloatText[]>([]);
  readonly log = signal<{ t: string; text: string }[]>([]);

  private readonly boardEl = viewChild(BoardComponent, { read: ElementRef });

  readonly relics = RELICS;
  readonly kinds = KINDS;
  readonly stats = STATS;
  readonly statNames = RELIC_STATS;
  readonly relicArt = relicArt;
  readonly kind = signal<RelicKind | ''>('');
  readonly stars = signal<RelicStar>(5);
  readonly stat = signal<RelicStat>('atk');
  readonly level = signal(0);
  readonly artifact = computed<Relic | undefined>(() => {
    const kind = this.kind();
    return kind
      ? { id: 1, kind, stars: this.stars(), stat: this.stat(), level: this.level(), locked: false, rolls: 0 }
      : undefined;
  });
  readonly bonus = computed(() => {
    const v = relicValue(this.artifact(), this.stat());
    return this.stat().startsWith('crit') ? +(v * 100).toFixed(1) + '%' : String(v);
  });
  readonly trialAction = computed(() => {
    const kind = this.kind();
    return kind ? trialSlot(this.hero().id, kind) : undefined;
  });
  readonly trialHint: Record<RelicKind, string> = {
    dragon_pearl: 'ใช้สกิลโจมตีที่เรียกอุกกาบาตได้',
    thunder_eye: 'เริ่มที่ 4 ครั้ง แล้วโจมตีปกติอีกครั้ง',
    night_fang: 'โจมตีเป้าที่เหลือ HP 20%',
    moon_chalice: 'ตั้งเป้าให้เหลือ 1 HP และลด HP ผู้สวมใส่',
    jade_heart: 'รับการโจมตีครั้งที่ 6',
    crimson_thorn: 'รับการโจมตีครั้งที่ 4',
    eternal_aegis: 'เริ่มที่ HP 35% แล้วรับการโจมตี',
    jade_lotus: 'ลด HP ผู้สวมใส่ แล้วใช้สกิล 1',
    dawn_bell: 'ใช้สกิล 1 ขณะมีพันธมิตรในสนาม',
    soul_lantern: 'ให้เป้าทดสอบโจมตีด้วยพิษ',
    fate_hourglass: 'ใช้ท่าไม้ตายขณะ S1 และ S2 เหลือ 9 และ 6 วิ',
    star_core: 'เริ่มที่เกจ 0 แล้วใช้สกิล 1',
  };
  readonly detail = signal('');
  readonly result = signal({ hits: 0, damage: 0, heal: 0, shield: 0 });
  readonly feedback = signal('');
  readonly activated = signal(false);
  readonly trial = signal(false);
  readonly mainActions = computed(() =>
    this.actions().filter((a) => ['attack', 'skill', 'skill2', 'ult'].includes(a.id) || monsterSlot(a.id) >= 0),
  );
  readonly poses = computed(() => this.actions().filter((a) => !this.mainActions().includes(a)));
  readonly currentLabel = computed(() =>
    this.last() === 'attack' ? 'โจมตีปกติ' : this.actions().find((a) => a.id === this.last())?.label,
  );
  replay(): void {
    if (this.last() !== 'idle') this.play(this.last(), this.trial());
  }
  testArtifact(): void {
    const action = this.trialAction();
    if (action) this.play(action, true);
  }
  private recordDamage(amount: number): void {
    this.result.update((r) => ({ ...r, hits: r.hits + 1, damage: r.damage + amount }));
  }

  selectActor(value: string): void {
    if (value.startsWith('monster:')) {
      if (!this.access.isGm() || !MONSTERS[value.slice(8)]) return;
      this.actorMonsterId.set(value.slice(8));
      this.faceLeft.set(true);
      this.cells.set({ 1: { r: 2, c: 11 }, 2: { r: 1, c: 6 }, 3: { r: 2, c: 6 } });
      this.backgroundId.set(
        value.includes('aegis')
          ? 'ascension-aegis'
          : value.includes('jadecrest')
            ? 'ascension-jadecrest'
            : value.includes('solar')
              ? 'ascension-solar'
              : 'forest-1',
      );
    } else {
      if (!this.spriteHeroes.some((h) => h.id === value)) return;
      this.actorMonsterId.set('');
      this.heroId.set(value);
      this.faceLeft.set(false);
      this.cells.set({});
    }
    this.targetCount.set(null);
    this.selectedUnit.set(1);
    this.placementMessage.set('');
    if (this.targetMonster()?.stats.footprint) this.selectTarget(this.targetId());
    else this.reset();
  }
  selectTarget(value: string): void {
    if (value !== 'dummy' && !MONSTERS[value]) return;
    this.targetId.set(value);
    if (MONSTERS[value]?.stats.footprint) {
      this.targetCount.set(1);
      this.cells.update((c) => ({ ...c, 2: { r: 2, c: this.actorMonster() ? 4 : 12 } }));
    }
    this.reset();
  }
  setTargetCount(value: number): void {
    const requested = Math.max(1, Math.min(6, Math.round(value) || 1)),
      positions = this.nearestTargetCells(requested);
    this.targetCount.set(positions.length);
    this.cells.set({ 1: this.logicalCell(1), ...Object.fromEntries(positions.map((p, i) => [i + 2, p])) });
    this.selectedUnit.set(1);
    this.placementMessage.set(
      positions.length < requested ? 'พื้นที่สนามวางเป้าขนาดนี้ได้ ' + positions.length + ' ตัว' : '',
    );
    this.reset();
  }
  /** the `requested` free cells nearest in front of the actor (footprints respected) */
  private nearestTargetCells(requested: number): Cell[] {
    const fp = this.targetMonster()?.stats.footprint;
    const actor = this.logicalCell(1),
      a = footprintBounds({ pos: actor, footprint: this.actorMonster()?.stats.footprint }),
      positions: Cell[] = [];
    const overlaps = (b: ReturnType<typeof footprintBounds>, q: ReturnType<typeof footprintBounds>) =>
      b.r0 <= q.r1 && b.r1 >= q.r0 && b.c0 <= q.c1 && b.c1 >= q.c0;
    const direction = this.faceLeft() ? -1 : 1;
    const score = (c: number) => {
      const d = (c - actor.c) * direction;
      return d > 0 ? d : 32 + Math.abs(d);
    };
    const columns = Array.from({ length: 16 }, (_, i) => i).sort((a, b) => score(a) - score(b));
    const rows = [actor.r, ...[0, 1, 2].filter((r) => r !== actor.r)];
    for (const r of rows)
      for (const c of columns) {
        const p = { r, c },
          b = footprintBounds({ pos: p, footprint: fp });
        if (
          b.r0 < 0 ||
          b.r1 > 2 ||
          b.c0 < 0 ||
          b.c1 > 15 ||
          overlaps(b, a) ||
          positions.some((q) => overlaps(b, footprintBounds({ pos: q, footprint: fp })))
        )
          continue;
        if (positions.length < requested) positions.push(p);
      }
    return positions;
  }
  /** move the current dummies next to the actor (monster skills out of range) · false = already there / no room */
  private targetsInFront(count: number): boolean {
    const positions = this.nearestTargetCells(count);
    if (
      positions.length < count ||
      positions.every((p, i) => {
        const c = this.logicalCell(i + 2);
        return c.r === p.r && c.c === p.c;
      })
    )
      return false;
    this.cells.update((c) => ({ ...c, ...Object.fromEntries(positions.map((p, i) => [i + 2, p])) }));
    return true;
  }
  logicalCell(id: number): Cell {
    const u = this.units().find((u) => u.id === id);
    return this.cells()[id] ?? { r: Math.round(u?.r ?? 1), c: Math.round(u?.c ?? 5) };
  }
  setCell(id: number, axis: 'r' | 'c', human: number): void {
    const u = this.units().find((u) => u.id === id);
    if (!u || !Number.isFinite(human)) return;
    this.place(id, { ...this.logicalCell(id), [axis]: Math.round(human) - 1 });
  }
  place(id: number, at: Cell): void {
    const def = id === 1 ? this.actorMonster() : this.targetMonster(),
      fp = def?.stats.footprint;
    const b = footprintBounds({ pos: at, footprint: fp });
    if (b.r0 < 0 || b.r1 > 2 || b.c0 < 0 || b.c1 > 15) {
      this.placementMessage.set('พื้นที่ยืนของตัวนี้ต้องอยู่ในสนามครบทุกช่อง');
      return;
    }
    for (const u of this.placeable().filter((u) => u.id !== id)) {
      const other = u.id === 1 ? this.actorMonster() : this.targetMonster(),
        of = other?.stats.footprint;
      if (!fp && !of) continue;
      const q = footprintBounds({ pos: this.logicalCell(u.id), footprint: of });
      if (b.r0 <= q.r1 && b.r1 >= q.r0 && b.c0 <= q.c1 && b.c1 >= q.c0) {
        this.placementMessage.set('ช่องนี้ทับพื้นที่ยืนของอีกตัว เลือกช่องข้างกันได้เลย');
        return;
      }
    }
    this.cells.update((c) => ({ ...c, [id]: { ...at } }));
    this.placementMessage.set('');
    this.reset();
  }
  cellOwner(cell: Cell): string {
    return this.placeable()
      .filter((u) => {
        const d = u.id === 1 ? this.actorMonster() : this.targetMonster(),
          b = footprintBounds({
            pos: this.reviewLogicalPositions()[u.id] ?? this.logicalCell(u.id),
            footprint: d?.stats.footprint,
          });
        return cell.r >= b.r0 && cell.r <= b.r1 && cell.c >= b.c0 && cell.c <= b.c1;
      })
      .map((u) => (u.id === 1 ? 'ตัวทดสอบ' : 'เป้า ' + (u.id - 1)))
      .join(' / ');
  }

  setRenderer(r: BoardRenderer): void {
    this.renderer.set(r);
    saveRenderer(r);
  }

  /** impact feel + hold the Pixi clock for its hit-stop */
  private feel(f: Parameters<typeof playImpactFeel>[1]): void {
    const stop = playImpactFeel(this.boardEl()?.nativeElement, f);
    if (stop) this.hitStopUntil = Math.max(this.hitStopUntil, performance.now() + stop);
  }
  private timers: ReturnType<typeof setTimeout>[] = [];
  private key = 0;
  private id = 0;

  /** hero in lane 1, column 5 · dummies right in front (column 6) and one behind it (7) — LINE_2 */
  readonly units = computed<UnitView[]>(() => {
    const h = this.hero();
    const left = this.faceLeft();
    const action = this.last();
    const fieldSupport =
      (action === 'skill' || action === 'skill2' || action === 'ult') &&
      kitOf(h.id, h.cls)[action].effects.some((e) => e.type === 'FIELD' && e.field.aura?.team === 'ALLY');
    const centeredField =
      fieldSupport &&
      (action === 'skill' || action === 'skill2' || action === 'ult') &&
      kitOf(h.id, h.cls)[action].effects.some((e) => e.type === 'FIELD' && e.field.area === 'RECT_6X3_CENTERED');
    const support =
      (action === 'skill' || action === 'skill2' || action === 'ult') && usesTrainingAllies(kitOf(h.id, h.cls)[action]);
    const base = { hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    const hc = fieldSupport ? (left ? 12 : 3) : left ? 8 : 5;
    const b = this.blinked();
    const main: UnitView[] = [
      {
        ...base,
        id: HERO_ID,
        side: 'ally' as const,
        name: h.name,
        cls: h.cls,
        r: 1,
        c: hc + (b ? b.dc * (left ? -1 : 1) : 0),
        sprite: h.sprite,
        star: h.star,
        heroId: h.id,
        flip: left,
        ...(this.reviewVitals()[HERO_ID] ?? {}),
        blink: !!b,
        blinkFade: !b?.ownFade,
        ...(this.reviewPositions()[HERO_ID] ?? {}),
        statuses: (this.reviewStatuses()[HERO_ID] ?? [])
          .filter((s) => STATUS_ICONS[s.id])
          .map((s) => ({ ...s, icon: STATUS_ICONS[s.id] })),
      },
      ...this.comparisonHeroes
        .filter((other) => other.id !== h.id)
        .map((other, i) => ({
          ...base,
          id: 100 + i,
          side: 'ally' as const,
          name: other.name,
          cls: other.cls,
          r: 1,
          c: hc - (i + 1) * 2 * (left ? -1 : 1),
          sprite: other.sprite,
          star: other.star,
          heroId: other.id,
          flip: left,
        })),
      ...this.dummyIds.map((id, i) => ({
        ...base,
        id,
        side: support ? ('ally' as const) : ('enemy' as const),
        hpPct: this.reviewVitals()[id]?.hpPct ?? (support ? (i === 0 ? 40 : 70) : 100),
        shieldPct: this.reviewVitals()[id]?.shieldPct ?? 0,
        name: support ? 'พันธมิตรฝึก' : (this.targetMonster()?.name ?? 'หุ่นฝึก'),
        cls: 'tank' as const,
        r:
          this.dummyIds.length === 6
            ? Math.floor(i / 2)
            : centeredField
              ? [1, 0, 2, 2][i]
              : fieldSupport
                ? [0, 1, 2, 2][i]
                : this.dummyIds.length === 4
                  ? 1 + Math.floor(i / 2)
                  : 1,
        c:
          (centeredField || fieldSupport) && i >= 4
            ? left
              ? 15 - i
              : i
            : centeredField
              ? left
                ? 15 - [7, 6, 8, 3][i]
                : [7, 6, 8, 3][i]
              : fieldSupport
                ? left
                  ? 15 - [1, 2, 4, 1][i]
                  : [1, 2, 4, 1][i]
                : hc + (this.targetDistance + (this.dummyIds.length >= 4 ? i % 2 : i)) * (left ? -1 : 1),
        sprite: support ? 'hero-bailong.png' : (this.targetMonster()?.animation.sheet ?? DUMMY_SPRITE),
        boss: !support && !!this.targetMonster() && isBossRank(this.targetMonster()!.rank),
        flip: support ? left : !left,
        statuses: (this.reviewStatuses()[id] ?? [])
          .filter((b) => STATUS_ICONS[b.id])
          .map((b) => ({ ...b, icon: STATUS_ICONS[b.id] })),
      })),
    ]
      .filter((u) => !this.actorMonster() || u.id < 100)
      .map((u) => {
        const monster = u.id === HERO_ID ? this.actorMonster() : this.targetMonster();
        const result = {
          ...u,
          ...(u.id === HERO_ID && monster
            ? {
                name: monster.name,
                sprite: monster.animation.sheet,
                boss: isBossRank(monster.rank),
                cls: monster.displayClass ?? ('tank' as const),
                heroId: undefined,
              }
            : {}),
          ...(this.cells()[u.id] ?? {}),
          ...(this.reviewPositions()[u.id] ?? {}),
        };
        if (u.id === 1 && this.actorMonster() && !this.reviewPositions()[1])
          result.c += guardianOffsetX(result.sprite, left, guardianPose(result.sprite));
        return result;
      });
    const helper = this.reviewPositions()[TRAINING_ALLY];
    if (helper)
      main.push({
        ...base,
        id: TRAINING_ALLY,
        side: 'ally',
        name: 'พันธมิตรฝึก',
        cls: 'tank',
        sprite: 'hero-bailong.png',
        ...helper,
        ...this.reviewVitals()[TRAINING_ALLY],
        statuses: (this.reviewStatuses()[TRAINING_ALLY] ?? [])
          .filter((b) => STATUS_ICONS[b.id])
          .map((b) => ({ ...b, icon: STATUS_ICONS[b.id] })),
      });
    return [...main, ...this.extraUnits()];
  });
  /** units the placement grid / row-column inputs move (review summons are engine-placed) */
  readonly placeable = computed(() => this.units().filter((u) => u.id < TRAINING_ALLY));
  /** summoned units of a monster review — drawn only once the engine has placed them */
  private extraUnits(): UnitView[] {
    const out: UnitView[] = [];
    for (const [id, monsterId] of this.reviewExtras()) {
      const at = this.reviewPositions()[id],
        def = MONSTERS[monsterId];
      if (!at || !def) continue;
      out.push({
        id,
        side: 'enemy',
        name: def.name,
        cls: def.displayClass ?? 'tank',
        r: at.r,
        c: at.c,
        flip: at.flip ?? this.faceLeft(),
        sprite: def.animation.sheet,
        hpPct: this.reviewVitals()[id]?.hpPct ?? 100,
        manaPct: 0,
        shieldPct: this.reviewVitals()[id]?.shieldPct ?? 0,
        alive: true,
        taunt: false,
        boss: isBossRank(def.rank),
      });
    }
    return out;
  }

  readonly actions = computed(() => {
    const monster = this.actorMonster();
    if (monster) {
      const basic: { id: Action; label: string }[] = [
        { id: 'idle', label: 'Idle' },
        { id: 'walk', label: 'Walk' },
        { id: 'attack', label: 'Attack' },
        { id: 'hurt', label: 'Hurt' },
        { id: 'die', label: 'Die' },
      ];
      if (this.sheet()?.casts?.['broken']) basic.push({ id: 'broken', label: 'Break' });
      return this.access.isGm()
        ? [
            ...basic.filter((a) => a.id === 'broken' || !!this.sheet()?.anims[a.id as SpriteAnim]),
            ...monster.skills.map((id, i) => ({ id: `m${i}` as Action, label: MONSTER_SKILLS[id]?.name ?? id })),
          ]
        : [];
    }
    const h = this.hero();
    const kit = kitOf(h.id, h.cls);
    const skills: { id: Action; label: string }[] = [
      { id: 'skill', label: kit.skill.label ?? 'S1' },
      { id: 'skill2', label: kit.skill2.label ?? 'S2' },
      { id: 'ult', label: kit.ult.label ?? 'Ultimate' },
    ];
    return this.access.isGm()
      ? [
          { id: 'idle' as Action, label: 'Idle' },
          { id: 'walk' as Action, label: 'Walk' },
          { id: 'attack' as Action, label: 'Attack' },
          { id: 'hurt' as Action, label: 'Hurt' },
          { id: 'die' as Action, label: 'Die' },
          ...skills,
        ]
      : [{ id: 'attack' as Action, label: 'Attack' }, ...skills];
  });

  /** root (feet) and the sheet's named anchors in board px — the same maths the board / FX layer use */
  readonly mark = computed(() => {
    const u = this.units()[0];
    const cell = (k: number) => `calc(var(--cell) * ${k})`;
    const root = { x: cell(u.c + 0.5), y: cell(u.r + SCENERY_ROWS + LAB_SCENERY_EXTRA_ROWS + 0.7725) };
    const anchors = Object.entries(this.sheet()?.anchors ?? {})
      .filter(([n]) => n !== 'feet')
      .map(([name, [dx, dy]]) => ({
        name,
        x: cell(u.c + 0.5 + (dx / 100) * (u.flip ? -1 : 1)),
        y: cell(u.r + SCENERY_ROWS + LAB_SCENERY_EXTRA_ROWS + 0.5 + dy / 100),
      }));
    return { root, anchors };
  });

  ngOnDestroy(): void {
    clearInterval(this.companionTimer);
    this.clear();
  }

  reset(): void {
    this.clear();
    this.last.set('idle');
    this.blinked.set(null);
    this.fx.set([]);
    this.set(HERO_ID, 'idle');
    this.dummyIds.forEach((id) => this.set(id, 'idle'));
  }

  play(a: Action, trial = false): void {
    if (!this.actions().some((x) => x.id === a)) return;
    if (this.actorMonster()) {
      if (this.access.isGm()) this.playMonster(a);
      return;
    }
    this.clear();
    this.trial.set(trial);
    this.last.set(a);
    this.log.set([]);
    if (a === 'idle') {
      this.dummyIds.forEach((id) => this.set(id, 'idle'));
      this.set(HERO_ID, 'idle');
      return;
    }
    const sprite = this.hero().sprite;
    this.set(HERO_ID, a as SpriteAnim, { force: true });
    const clip = animOf(sprite, a as 'attack' | SkillKind) ?? this.sheet()?.anims[a as SpriteAnim];
    const clk = clip ? clipClock(clip) : null;
    const len = clk ? clk.total : 0.5;
    this.note(
      0,
      `${a} start · ${clip?.steps ? `${clk!.count} key poses (choreographed)` : `${clip?.frames ?? '?'} frames × ${clip?.ms ?? FRAME_MS} ms`} = ${len.toFixed(2)} s`,
    );

    if (a === 'attack' || a === 'skill' || a === 'skill2' || a === 'ult') {
      const duration = this.playEngineReview(a);
      if (this.loop())
        this.at(duration + 0.4, () => {
          if (this.loop()) this.play(a, trial);
        });
      return;
    }
    if (this.loop() && a !== 'die') this.at(len + 0.6, () => this.loop() && this.play(a));
    if (this.loop() && a === 'die') this.at(len + 1.2, () => this.loop() && this.play('die'));
  }

  private monsterEffect(
    name: string,
    at: { r: number; c: number },
    owner?: number,
    track?: FxView['track'],
    pose?: Pick<FxView, 'flip' | 'follow' | 'loop'>,
  ): void {
    const d = FX[name],
      m = this.actorMonster();
    if (!d) return;
    const offset = fxOffset(name, owner === 1 ? (m?.animation.sheet ?? this.hero().sprite) : undefined);
    const flip = pose?.flip ?? (owner === 1 ? (this.units()[0]?.flip ?? this.faceLeft()) : this.faceLeft());
    const f: FxView = {
      id: ++this.id,
      r: at.r,
      c: at.c,
      name,
      angle: 0,
      flip,
      offset,
      under: d.layer === 'under',
      owner,
      managed: !!track,
      track,
      follow: pose?.follow ?? (fxAttached(name) ? owner : undefined),
      loop: pose?.loop,
      stretch: d.toBoardEdge ? edgeBeamStretch(d, at.c, flip, offset) : undefined,
    };
    this.fx.update((l) => [...l, f]);
    if (!track) this.at((fxDuration(name) + 50) / 1000, () => this.fx.update((l) => l.filter((x) => x.id !== f.id)));
  }

  /** where a floor mark of the caster lies: the same cells the engine hits */
  private markedCell(d: (typeof FX)[string] | undefined, at: { r: number; c: number }, m: { stats: { footprint?: UnitFootprint } }, left: boolean): { r: number; c: number } | undefined {
    if (!d?.groundArea) return undefined;
    const origin = d.groundFromBodyFront
      ? bodyFrontCell({ pos: { r: Math.round(at.r), c: Math.round(at.c) }, footprint: m.stats.footprint }, left)
      : at;
    return groundFxCell(d, origin, origin, left);
  }

  private playMonster(action: Action): void {
    this.clear();
    this.last.set(action);
    this.log.set([]);
    const m = this.actorMonster()!,
      sheet = this.sheet(),
      me = this.units()[0],
      targets = this.units().filter((u) => this.dummyIds.includes(u.id));
    const slot = monsterSlot(action),
      skillId = m.skills[slot],
      def = MONSTER_SKILLS[skillId];
    if (slot < 0) {
      if (action === 'broken') {
        this.set(1, 'cast', { castTime: 0, castClip: 'broken', force: true });
        const name = sheet?.statusFx?.['broken']?.loop;
        if (name) this.monsterEffect(name, me, 1);
      } else this.set(1, action as SpriteAnim, { force: true });
      const clip = sheet?.anims[action as SpriteAnim],
        duration = clip ? clipClock(clip).total : 1;
      const speaker = { id: 1, monster: { definitionId: m.id } };
      if (action === 'attack' || action === 'die') {
        this.fightSound.hear(action === 'die' ? { type: 'death', dst: 1 } : { type: 'attack', src: 1, dst: 2 }, () => speaker, this.speed());
        for (let t = 0; t < 3; t += 0.05) this.at(t, () => {
          this.fightSound.flush(this.speed(), 0.08);
          this.fightSound.advance(0.05);
        });
      }
      if (action === 'attack') {
        for (const name of sheet?.attackFx ?? []) this.monsterEffect(name, me, 1);
        const projectile = PROJECTILES[m.attack.projectileId ?? ''],
          name = projectile?.fx,
          target = targets[0];
        if (name && target) {
          const hit = m.animation.clips['attack']?.events?.find((e) => e.event === 'PROJECTILE_SPAWN')?.frame ?? 1;
          this.at(((hit - 1) * (m.animation.clips['attack']?.frameMs ?? 80)) / 1000, () => {
            const flight = 0.1 + 0.06 * Math.max(Math.abs(target.c - me.c), Math.abs(target.r - me.r));
            const p: ProjectileView = {
              id: ++this.id,
              name,
              from: projectileOrigin(name, { x: me.c, y: me.r + SCENERY_ROWS }, target.c),
              to: { x: target.c, y: target.r + SCENERY_ROWS },
              flight: flight * 1000,
            };
            this.projectiles.update((l) => [...l, p]);
            this.fightSound.hear({ type: 'projectile', src: 1, dst: target.id, kind: 'attack', flight }, () => speaker, this.speed());
            this.at(projectileLife(p.flight) / 1000, () =>
              this.projectiles.update((l) => l.filter((x) => x.id !== p.id)),
            );
          });
        }
      }
      if (action === 'die' && sheet?.deathFx) this.monsterEffect(sheet.deathFx, me, 1);
      this.note(0, 'ดูท่าทาง ' + action + ' · ไม่คำนวณดาเมจ');
      if (this.loop() && action !== 'idle') this.at(duration + 0.6, () => this.loop() && this.play(action));
      return;
    }
    if (!def) return;
    const runReview = () =>
      monsterReview(
        m.id,
        skillId,
        this.logicalCell(1),
        this.units()
          .filter((u) => this.dummyIds.includes(u.id))
          .map((u) => ({ id: u.id, pos: { r: u.r, c: u.c } })),
        this.faceLeft(),
        this.targetId(),
      );
    let review = runReview();
    // out of range (melee claw / slam …): bring the dummies to the nearest cells in front of the caster and try again
    if (!review.ok) {
      const moved = this.targetsInFront(this.dummyIds.length);
      if (moved) {
        review = runReview();
        if (review.ok) this.note(0, 'ย้ายเป้ามาอยู่หน้าตัวทดสอบให้อยู่ในระยะสกิล');
      }
    }
    if (!review.ok) {
      this.note(0, 'ยังไม่มีเป้าที่ตรงเงื่อนไขหรืออยู่ในระยะ ลองขยับช่องเป้าหมาย');
      return;
    }
    this.reviewExtras.set(review.extras);
    const id = (n: number) => review.ids.get(n),
      binding = sheet?.monsterFx?.[def.clip ?? ''];
    let released: number | undefined;
    const speaker = (n: number) => {
      const definitionId = id(n) === 1 ? m.id : review.extras.get(id(n)!);
      return definitionId ? { id: n, monster: { definitionId } } : undefined;
    };
    let heard = 0;
    for (const sample of review.samples)
      this.at(sample.t, () => {
        this.fightSound.advance(sample.t - heard);
        heard = sample.t;
        for (const e of sample.events) this.fightSound.hear(e, speaker, this.speed());
        this.fightSound.flush(this.speed(), 0.06 / this.speed());
        this.reviewLogicalPositions.set(sample.positions);
        this.fieldVisuals.advance(sample.t);
        const actor = sample.positions[1],
          pose = guardianPose(m.animation.sheet, released == null ? undefined : sample.t - released);
        const left = actor?.flip ?? this.faceLeft();
        const pos = { ...sample.positions };
        if (actor) pos[1] = { ...actor, c: actor.c + guardianOffsetX(m.animation.sheet, left, pose) };
        this.reviewPositions.set(pos);
        this.reviewVitals.set(sample.vitals);
        this.reviewStatuses.set(sample.statuses);
        const current = this.units()[0];
        if (released != null && m.id.startsWith('aegis')) {
          const age = sample.t - released;
          if (age >= AEGIS_BEAM_MOTION.holdUntil && age < AEGIS_BEAM_MOTION.returnUntil) this.setWalkingPose(released);
          if (age >= AEGIS_BEAM_MOTION.returnUntil && this.anims()[1]?.anim === 'walk') this.set(1, 'idle');
        }
        this.fx.update((list) =>
          list.map((f) => {
            const d = FX[f.name];
            if (d?.followFacing && f.follow === 1 && f.flip !== left) f = { ...f, flip: left };
            return d?.toBoardEdge ? { ...f, stretch: edgeBeamStretch(d, current.c, !!f.flip, f.offset ?? [0, 0]) } : f;
          }),
        );
        this.statusVisuals.sync(
          Object.entries(sample.statuses).flatMap(([target, buffs]) =>
            buffs
              .filter((b) => b.left > 0)
              .map((b) => ({
                target: +target,
                source: b.sourceId,
                status: b.id,
                sprite: ((own) => (SHEETS[own ?? '']?.statusFx?.[b.id] ? own : m.animation.sheet))(
                  +target === 1 ? m.animation.sheet : this.units().find((u) => u.id === +target)?.sprite,
                ),
                at: pos[+target] ?? current,
              })),
          ),
          sample.t,
        );
        for (const e of sample.events) {
          if (e.type === 'castStart') {
            const cast = m.skills.map((key) => MONSTER_SKILLS[key]).find((s) => s.label === e.label) ?? def;
            if (e.hidden && !cast.clip) this.set(1, 'idle', { force: true });
            else this.set(1, 'cast', { castTime: e.castTime, castClip: cast.clip, force: true });
            this.note(sample.t, cast.name + ' · เริ่มร่าย');
            const castBinding = sheet?.monsterFx?.[cast.clip ?? ''];
            for (const name of castBinding?.cast ?? [])
              this.monsterEffect(name, this.markedCell(FX[name], actor ?? current, m, left) ?? current, 1, castBinding?.tracks?.[name]);
          } else if (e.type === 'skillActivated') {
            const active = MONSTER_SKILLS[e.skill] ?? def;
            if (!active.untargetableWhileCasting || active.clip)
              this.set(1, 'cast', { castTime: 0, castClip: active.clip, force: true });
            if (def.clip === 'lance' && m.id.startsWith('aegis')) {
              released = sample.t;
              this.set(1, 'cast', { castTime: 0, castClip: 'lance_firing', force: true });
            }
            this.fx.update((l) => l.filter((f) => !(binding?.cast ?? []).includes(f.name)));
            for (const name of binding?.activate ?? []) {
              const d = FX[name],
                logical = actor ?? me,
                origin = d.groundFromBodyFront
                  ? bodyFrontCell(
                      { pos: { r: Math.round(logical.r), c: Math.round(logical.c) }, footprint: m.stats.footprint },
                      left,
                    )
                  : logical;
              const p = d.groundArea
                ? groundFxCell(d, origin, origin, left)
                : d.centerOnLanes
                  ? { ...current, r: (LANES - 1) / 2 }
                  : current;
              this.monsterEffect(name, p, 1);
            }
            for (const target of e.targets) {
              const u = this.units().find((u) => u.id === id(target));
              if (u && active.hitFx) for (const layer of fxLayers(active.hitFx)) this.monsterEffect(layer, u);
            }
            this.note(sample.t, active.name + ' · ออกสกิลจริง');
          } else if (e.type === 'FIELD_STARTED' || e.type === 'FIELD_ENDED' || e.type === 'FIELD_PULSED') {
            // monster zones (Forest Oblivion Dark Mist): the same FieldFxPlayback as hero fields, keyed by the caster's sheet
            if (id(e.src) === 1) this.fieldVisuals.handle(e, m.animation.sheet, 0, sample.t);
            if (e.type !== 'FIELD_PULSED') this.note(sample.t, e.type);
          } else if (e.type === 'fx' && id(e.src) === 1) {
            // cast FX (Alpha Howl, Mist Shift, Call of the Forest charge …) — the engine starts it so its activation frame lands on SKILL_ACTIVATE
            for (const layer of fxLayers(e.name)) this.monsterEffect(layer, current, 1);
          } else if (e.type === 'blink' && id(e.src) === 1) {
            for (const layer of fxLayers(sheet?.blinkFx ?? '')) this.monsterEffect(layer, current, 1);
          } else if (e.type === 'buff') {
            const target = this.units().find((u) => u.id === id(e.dst));
            const name = appliedStatusFx(
              id(e.src) === 1 ? m.animation.sheet : this.units().find((u) => u.id === id(e.src))?.sprite,
              e.buff,
            );
            if (name && target)
              this.monsterEffect(name, target, undefined, undefined, {
                follow: fxAttached(name) ? target.id : undefined,
              });
          } else if (e.type === 'summon') {
            this.note(
              sample.t,
              'อัญเชิญ ' + (MONSTERS[this.reviewExtras().get(id(e.dst) ?? -1) ?? '']?.name ?? 'มอนสเตอร์'),
            );
          } else if (e.type === 'groundWave') {
            const durationMs = e.duration * 1000;
            for (const layer of fxLayers(e.fx)) this.monsterEffect(
              layer,
              e.at,
              1,
              {
                durationMs,
                alpha: [
                  [0, 1],
                  [durationMs - 80, 1],
                  [durationMs, 0],
                ],
                motion: [
                  [0, 0, 0],
                  [durationMs, e.speed * e.duration * 100, 0],
                ],
              },
              { flip: e.left },
            );
          } else if (e.type === 'monsterGround') {
            if (e.replace) this.fx.update((l) => l.filter((f) => f.owner !== 1));
            for (const at of e.cells) for (const layer of fxLayers(e.fx)) {
              const follow = e.followTarget != null ? id(e.followTarget) : undefined;
              const point = follow != null ? pos[follow] : at,
                duration = e.durationMs ?? fxDuration(e.fx);
              this.monsterEffect(
                layer,
                point ?? at,
                1,
                {
                  durationMs: duration,
                  alpha: [
                    [0, 1],
                    [Math.max(0, duration - 90), 1],
                    [duration, 0],
                  ],
                },
                { flip: e.flip, follow, loop: e.loop },
              );
            }
          } else if (e.type === 'monsterBeam') {
            const d = FX[e.fx],
              offset = fxOffset(e.fx, m.animation.sheet),
              x = current.c + 0.5 + (offset[0] / 100) * (this.faceLeft() ? -1 : 1),
              y = current.r + 0.5 + offset[1] / 100;
            const tx = this.faceLeft() ? -1.5 : 17.5,
              ty = e.lane + 0.2,
              angle = (Math.atan2(ty - y, tx - x) * 180) / Math.PI;
            for (const name of [e.fx, e.emitterFx]) {
              const duration = e.durationMs;
              this.fx.update((l) => [
                ...l,
                {
                  id: ++this.id,
                  r: y - 0.5,
                  c: x - 0.5,
                  name,
                  angle,
                  flip: false,
                  offset: [0, 0],
                  stretch: name === e.fx ? Math.hypot(tx - x, ty - y) / (d.fitCells ?? 1) : undefined,
                  managed: true,
                  track: {
                    durationMs: duration,
                    alpha: [
                      [0, 0],
                      [70, 1],
                      [Math.max(70, duration - 80), 1],
                      [duration, 0],
                    ],
                  },
                },
              ]);
            }
            for (const name of e.groundFx ? fxLayers(e.groundFx) : []) this.monsterEffect(name, { r: e.lane, c: current.c }, 1);
          } else if (e.type === 'damage') {
            const u = this.units().find((u) => u.id === id(e.dst));
            if (!u) continue;
            this.recordDamage(e.amount);
            const f = damageFloat({ id: ++this.id, r: u.r, c: u.c }, e);
            this.floats.update((l) => [...l, f]);
            this.set(u.id, 'hurt', { force: true });
            this.at(0.9, () => this.floats.update((l) => l.filter((x) => x.id !== f.id)));
          } else if (e.type === 'move' && id(e.src) !== 1) {
            const u = id(e.src);
            if (u) this.set(u, 'walk');
          }
        }
      });
    const duration = review.samples.at(-1)?.t ?? 1;
    if (this.loop()) this.at(duration + 0.4, () => this.loop() && this.play(action));
  }
  private setWalkingPose(key: number): void {
    if (this.anims()[1]?.anim !== 'walk') this.anims.update((a) => ({ ...a, 1: { anim: 'walk', key } }));
  }

  /** `bonus` (engine-driven runs) = units struck with a status bonus — `bonusOnly` FX only there; the demo shows them */
  private spawn(
    kind: SkillKind,
    trig: FxTrigger,
    hits: number[] = [],
    bonus?: number[],
    from?: { x: number; y: number },
    dst?: number,
  ): void {
    const sprite = this.hero().sprite;
    const names = fxFor(sprite, kind, trig);
    if (
      !names.length &&
      !SHEETS[sprite ?? '']?.sequenceFx?.[kind]?.length &&
      trig.on === 'event' &&
      trig.event === 'VFX_SPAWN'
    )
      this.note(-1, 'no VFX for VFX_SPAWN → skipped (combat unaffected)');
    const units = this.units();
    const me = units[0];
    const aimed = units.find((u) => u.id === this.dummyIds[0]);
    for (const name of names) {
      const def = FX[name];
      const at =
        def.at === 'target'
          ? (trig.on === 'event' ? this.dummyIds.slice(0, 1) : [...new Set([...(def.hitsOnly || dst == null ? [] : [dst]), ...hits])])
              .filter((id) => !(def.exceptPrimary && id === dst))
              .slice(0, def.perHit === 'all' ? undefined : (def.perHit ?? 1))
              .map((id) => units.find((x) => x.id === id)!)
          : [me];
      for (const u of at) {
        if (!u) continue;
        if (def.bonusOnly && bonus && !bonus.includes(u.id)) continue;
        if (def.noBonusOnly && bonus?.includes(u.id)) continue;
        // a blink-out event (animEvent.at): the FX stays where the hero left (review positions = world x / lane y)
        const cell =
          from && u === me
            ? { r: from.y, c: from.x }
            : groundFxCell(def, { r: me.r, c: me.c }, { r: u.r, c: u.c }, !!me.flip);
        // Match the battle page's ally-to-caster tether and distance-based wave arrivals.
        const distance = Math.hypot(me.c - u.c, me.r - u.r);
        if (def.span && !distance) continue;
        const delayMs = def.arrival ? (Math.max(0, distance - def.arrival.from) / def.arrival.speed) * 1000 : undefined;
        const f: FxView = {
          id: ++this.id,
          r: cell.r,
          c: cell.c,
          name,
          delayMs,
          angle: 0,
          flip: !def.span && !!me.flip,
          ...(def.span ? fxSpan(name, sprite, me, u, !!me.flip) : {}),
          ...(def.aim && aimed ? fxAim(name, sprite, me, aimed) : {}),
          offset: fxOffset(name, def.at === 'self' ? sprite : undefined),
          under: def.layer === 'under',
          follow: fxAttached(name) ? u.id : undefined,
        };
        this.fx.update((l) => [...l, f]);
        this.at((fxDuration(name) + (delayMs ?? 0) + 50) / 1000, () =>
          this.fx.update((l) => l.filter((x) => x.id !== f.id)),
        );
      }
    }
  }

  private set(id: number, anim: SpriteAnim, extra: Partial<AnimState> = {}): void {
    this.anims.update((m) => ({ ...m, [id]: { anim, key: ++this.key, ...extra } }));
  }

  /** Isolated actual-engine review; damage, projectiles and status lifetime all come from engine samples. */
  private playEngineReview(kind: ReviewSlot): number {
    const units = this.units();
    const me = units[0];
    const targets = units.filter((u) => this.dummyIds.includes(u.id));
    const sequence =
      kind === 'attack'
        ? []
        : sequenceFx(
            this.hero().sprite,
            kind,
            me.id,
            this.dummyIds[0],
            this.key,
            (id) => {
              const u = units.find((x) => x.id === id)!;
              return { r: u.r, c: u.c };
            },
            !!me.flip,
            this.qp.get('fxVariant') ?? undefined,
          ).map((f) => ({ ...f, id: ++this.id }));
    this.fx.update((list) => [...list, ...sequence]);
    for (const f of sequence)
      if (!f.track)
        this.at((fxDuration(f.name) + (f.delayMs ?? 0) + 50) / 1000, () =>
          this.fx.update((list) => list.filter((x) => x.id !== f.id)),
        );
    const review = skillReview(
      this.hero().id,
      kind,
      { r: me.r, c: me.c },
      targets.map((u, i) => ({
        id: u.id,
        pos: { r: u.r, c: u.c },
        statuses: i === 0 && this.initialStatus ? [this.initialStatus] : [],
      })),
      this.targetId() === 'dummy' ? 'forest_slime' : this.targetId(),
      this.faceLeft() &&
        kitOf(this.hero().id, this.hero().cls)[kind].effects.some(
          (e) => e.type === 'FIELD' && e.field.aura?.team === 'ALLY',
        )
        ? 'enemy'
        : 'ally',
      this.artifact(),
      this.trial(),
    );
    const id = (n: number) => review.ids.get(n)!;
    if (review.samples[0].vitals[2]?.hpPct === 0) this.set(2, 'die', { force: true });
    if (this.trial() && review.samples.some((s) => s.events.some((e) => e.type === 'attack' && id(e.src) !== HERO_ID)))
      this.set(HERO_ID, 'idle');
    const speaker = (n: number) => (id(n) === HERO_ID ? { id: n, heroId: this.hero().id, sprite: this.hero().sprite } : undefined);
    let heard = 0;
    for (const sample of review.samples)
      this.at(sample.t, () => {
        this.fightSound.advance(sample.t - heard);
        heard = sample.t;
        for (const e of sample.events) this.fightSound.hear(e, speaker, this.speed());
        this.fightSound.flush(this.speed(), 0.06 / this.speed());
        this.reviewStatuses.set(sample.statuses);
        this.reviewLogicalPositions.set(sample.positions);
        this.reviewPositions.set(sample.positions);
        this.reviewVitals.set(sample.vitals);
        const units = this.units();
        this.fieldVisuals.advance(sample.t);
        this.statusVisuals.sync(
          Object.entries(sample.statuses).flatMap(([target, buffs]) =>
            buffs
              .filter((b) => b.left > 0)
              .map((b) => ({
                target: Number(target),
                source: b.sourceId,
                status: b.id,
                sprite: units.find((u) => u.id === b.sourceId)?.sprite,
                at: {
                  r: units.find((u) => u.id === Number(target))!.r,
                  c: units.find((u) => u.id === Number(target))!.c,
                },
              })),
          ),
          sample.t,
        );
        const markers = new Set<string>();
        for (const e of sample.events) {
          if (
            'dst' in e &&
            e.dst != null &&
            !review.ids.has(e.dst) &&
            e.type !== 'impact' &&
            e.type !== 'cast' &&
            e.type !== 'animEvent'
          )
            continue;
          if (e.type === 'miss') {
            this.feedback.set('โจมตีไม่ถึงเป้า · ลองขยับเป้าเข้ามาใกล้ขึ้น');
          } else if (e.type === 'artifact') {
            const target = units.find((u) => u.id === id(e.dst))!;
            this.activated.set(true);
            if (sample.caster) {
              const { mana, cd1, cd2 } = sample.caster;
              if (e.kind === 'fate_hourglass')
                this.detail.set('S1 ' + cd1.toFixed(1) + ' วิ · S2 ' + cd2.toFixed(1) + ' วิ');
              if (e.kind === 'star_core' || e.kind === 'moon_chalice') this.detail.set('เกจ ' + Math.round(mana));
            }
            this.note(sample.t, RELICS[e.kind].passive + ' → ' + target.name);
            for (const name of fxLayers(relicFxName(e.kind)))
              this.monsterEffect(name, target, undefined, undefined, {
                follow: fxAttached(name) ? target.id : undefined,
              });
          } else if (e.type === 'attack') {
            const attacker = id(e.src);
            if (attacker !== HERO_ID) this.set(attacker, 'attack', { force: true });
            else for (const name of this.sheet()?.attackFx ?? []) this.monsterEffect(name, me, HERO_ID);
          } else if (e.type === 'FIELD_STARTED' || e.type === 'FIELD_ENDED' || e.type === 'FIELD_PULSED') {
            this.note(
              sample.t,
              `${e.type}${e.type === 'FIELD_ENDED' ? ' · ' + e.reason : e.type === 'FIELD_PULSED' ? ' · ' + (e.index + 1) : ''}`,
            );
            this.fieldVisuals.handle(e, this.hero().sprite, 0, sample.t);
          } else if (e.type === 'animEvent') {
            this.motionVisuals.handle(id(e.src), this.hero().sprite, e.kind, e.event);
            if (id(e.src) === HERO_ID && kind !== 'attack') {
              this.companion(kind, e.event);
              // same rule as the battle page: only events that carry the skill `kind` (not the bare engine launch marker,
              // which would play an authored PROJECTILE_SPAWN feel twice)
              if (e.kind) this.feel(eventFeelOf(this.hero().sprite, e.kind, e.event));
            }
            // Engine launch + authored clip may describe the same marker in one step; present it only once.
            const marker = `${e.event}:${e.kind ?? kind}:${e.index ?? 0}`;
            if (markers.has(marker)) continue;
            markers.add(marker);
            this.note(sample.t, e.event);
            if (kind !== 'attack' && e.event !== 'DAMAGE' && e.event !== 'IMPACT')
              this.spawn(kind, { on: 'event', event: e.event, index: e.index }, [], undefined, e.at);
          } else if (e.type === 'cast' && id(e.src) === HERO_ID) {
            // cast-triggered layers (`FxDef.on: 'cast'`), exactly as the battle page spawns them
            this.spawn(e.kind, { on: 'cast' });
            this.companion(e.kind, 'cast');
          } else if (e.type === 'blink' && id(e.src) === HERO_ID) {
            this.blinked.set({ dc: 0, ownFade: !!SHEETS[this.hero().sprite ?? '']?.anims[kind]?.opacity });
            this.at(0.1, () => this.blinked.set(null));
            this.note(sample.t, 'BLINK');
          } else if (e.type === 'clip' && id(e.src) === HERO_ID) {
            this.set(HERO_ID, 'cast', { castTime: 0, castClip: e.clip, force: true });
            this.note(sample.t, `CLIP ${e.clip}`);
          } else if (e.type === 'dashMark') {
            this.note(sample.t, `MARK ${id(e.dst)}`);
          } else if (e.type === 'projectile') {
            const from = units.find((u) => u.id === id(e.src))!;
            const to = units.find((u) => u.id === id(e.dst))!;
            if (!from || !to) continue;
            const name = projectileOf(from.sprite, e.kind, e.index) ?? CLASS_PROJECTILE[from.cls];
            if (name && FX[name]) {
              const p: ProjectileView = {
                id: ++this.id,
                name,
                flight: e.flight * 1000,
                from: e.sky
                  ? { x: to.c + (from.c < to.c ? -1.2 : 1.2), y: to.r + SCENERY_ROWS - 3.2 }
                  : projectileOrigin(name, { x: from.c, y: from.r + SCENERY_ROWS }, to.c, from.flip ? -1 : 1),
                to: { x: to.c, y: to.r + SCENERY_ROWS },
              };
              const over = FX[name].overshoot;
              if (over && !e.sky) {
                const dx = p.to.x - p.from.x,
                  dy = p.to.y - p.from.y,
                  len = Math.hypot(dx, dy) || 1;
                p.to = { x: p.to.x + (dx * over) / len, y: p.to.y + (dy * over) / len };
                p.flight *= 1 + over / len;
              }
              this.projectiles.update((l) => [...l, p]);
              this.at(projectileLife(p.flight) / 1000, () =>
                this.projectiles.update((l) => l.filter((x) => x.id !== p.id)),
              );
              const hit = FX[name].hitFx;                // as on the battle page
              if (hit) this.at(e.flight, () => this.monsterEffect(hit, to, undefined, undefined, { flip: false }));
            }
          } else if (e.type === 'impact') {
            if (e.hits?.length !== 0) this.feel(impactFeelOf(this.hero().sprite, e.kind, e.index ?? 0));
            this.spawn(e.kind, { on: 'impact', hit: e.index }, (e.hits ?? []).map(id), e.bonus?.map(id), undefined, e.dst == null ? undefined : id(e.dst));
            if (id(e.src) === HERO_ID) this.companion(e.kind, 'impact');
          } else if (e.type === 'shield') {
            this.result.update((r) => ({ ...r, shield: r.shield + e.amount }));
            const target = units.find((u) => u.id === id(e.dst))!;
            const f: FloatText = { id: ++this.id, r: target.r, c: target.c, amount: e.amount, kind: 'shield' };
            this.floats.update((l) => [...l, f]);
            const ward = this.sheet()?.shieldFx;
            if (ward && e.src !== e.dst && id(e.src) === HERO_ID) this.monsterEffect(ward, target, target.id);
            this.note(sample.t, `PROTECTION_APPLY → ${target.id} (+${e.amount})`);
            this.at(0.9, () => this.floats.update((l) => l.filter((x) => x.id !== f.id)));
          } else if (e.type === 'heal' || e.type === 'revive') {
            this.result.update((r) => ({ ...r, heal: r.heal + e.amount }));
            if (e.type === 'revive') this.set(id(e.dst), 'idle', { force: true });
            const target = units.find((u) => u.id === id(e.dst))!;
            const f: FloatText = { id: ++this.id, r: target.r, c: target.c, amount: e.amount, kind: e.type };
            this.floats.update((l) => [...l, f]);
            this.note(sample.t, `HEAL_APPLY → ${target.id} (+${e.amount})`);
            this.at(0.9, () => this.floats.update((l) => l.filter((x) => x.id !== f.id)));
          } else if (e.type === 'damage' || e.type === 'buff') {
            const target = units.find((u) => u.id === id(e.dst))!;
            const anchor = { id: ++this.id, r: target.r, c: target.c };
            const f: FloatText =
              e.type === 'damage' ? damageFloat(anchor, e) : { ...anchor, text: e.name, kind: 'buff' };
            this.floats.update((l) => [...l, f]);
            this.at(0.9, () => this.floats.update((l) => l.filter((x) => x.id !== f.id)));
            if (e.type === 'damage') {
              this.recordDamage(e.amount);
              if (target.id !== HERO_ID || this.trial()) this.set(target.id, 'hurt', { force: true });
            } else {
              this.note(sample.t, `${e.buff} → ${target.id} (applied)`);
              const name = appliedStatusFx(this.hero().sprite, e.buff);
              if (name) {
                const effect: FxView = {
                  id: ++this.id,
                  r: target.r,
                  c: target.c,
                  name,
                  angle: 0,
                  offset: fxOffset(name),
                  under: FX[name].layer === 'under',
                  follow: fxAttached(name) ? target.id : undefined,
                };
                this.fx.update((l) => [...l, effect]);
                this.at((fxDuration(name) + 50) / 1000, () =>
                  this.fx.update((l) => l.filter((x) => x.id !== effect.id)),
                );
              }
            }
          }
        }
      });
    const duration = review.samples.at(-1)?.t ?? 0;
    if (this.trial())
      this.at(duration + 0.05, () => {
        if (!this.activated() && !this.feedback()) this.feedback.set('ยังไม่เข้าเงื่อนไข ลองเปลี่ยนเป้าหมายหรือฮีโร่');
      });
    return duration;
  }

  /** game seconds → real ms at the lab speed */
  private at(t: number, fn: () => void): void {
    this.timers.push(setTimeout(fn, (t * 1000) / this.speed()));
  }

  private note(t: number, text: string): void {
    this.log.update((l) => [...l, { t: t < 0 ? '  !  ' : `${t.toFixed(3)}s`, text }]);
  }

  private clear(): void {
    this.fightSound.stop();
    this.trial.set(false);
    this.detail.set('');
    this.feedback.set('');
    this.activated.set(false);
    this.result.set({ hits: 0, damage: 0, heal: 0, shield: 0 });
    this.log.set([]);
    this.blinked.set(null);
    this.hitStopUntil = 0;
    this.anims.set({});
    this.timers.forEach(clearTimeout);
    this.timers = [];
    this.fieldVisuals.clear();
    this.statusVisuals.clear();
    this.motionVisuals.clear();
    this.companionVisuals.clear();
    this.projectiles.set([]);
    this.fx.set([]);
    this.floats.set([]);
    this.reviewStatuses.set({});
    this.reviewVitals.set({});
    this.reviewPositions.set({});
    this.reviewLogicalPositions.set({});
    this.reviewExtras.set(new Map());
    this.syncCompanion(); // the idle crystal is back on its owner before the next clip's first event
  }
}
