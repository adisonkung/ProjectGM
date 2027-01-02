import { GameViewport, currentViewport } from '../../core/game-viewport';
import { Volley } from './regulus-fx';
import { RegulusScene } from './regulus-scene';
import { loadStrips, REGULUS_STRIPS } from './regulus-strips';
import { RAIDS, RAID_LIMIT, RAID_WINDUP, raidStage } from '../../core/data/regulus';
import { raidWins } from '../../core/rules/regulus';
import { relicArt, relicFxName, RELICS } from '../../core/data/artifacts';
import { LabHeaderComponent } from '../../shared/lab-header.component';
import { waveSong } from '../../core/data/music';
import { Song } from '../../core/data/music.generated';
import { MusicService } from '../../core/services/music.service';
import { SOLAR_SOUNDS, SoundService } from '../../core/services/sound.service';
import { HeroStarsComponent } from '../../shared/hero-stars.component';
import { DecimalPipe, NgTemplateOutlet } from '@angular/common';
import { ThemedCutinComponent } from '../../shared/themed-cutin.component';
import { ULTIMATE_CUTINS, UltimateCutinArt } from '../../core/data/ultimate-cutins';
import { isMeleeRange } from '../../battle/engine/melee-contact';
import { guardianOffsetX, guardianPose, AEGIS_BEAM_MOTION } from '../../battle/render/guardian-motion';
import { bodyFrontCell } from '../../battle/engine/footprint';
import { artworkViewport, battleViewport, fullscreenViewport } from './battle-viewport';
import { heroArt } from '../../core/data/hero-art';
import { cardFace } from '../../core/data/small-art';
import { spriteUrl } from '../../core/data/sprite-files';
import { battleSpriteFiles, stageMonsters, stageMonsterSprites, teamPictures } from '../../battle/render/battle-assets';
import { BattlePreloadService } from '../../battle/render/battle-preload';
import { BATTLE_ENTRY_ART, BattleEntryState, BattleLoadToken } from '../../battle/render/battle-entry-assets';
import { BattleEntryComponent } from './battle-entry.component';
import { UltimatePlayback } from '../../battle/render/exclusive-playback';
import { FightSound } from '../../battle/sound/fight-sound';
import { BattleEmblemComponent } from './battle-emblem.component';
import { TowerOrnamentComponent } from '../tower/tower-ornament.component';
import { A11yModule } from '@angular/cdk/a11y';
import { CitadelIconComponent } from '../../shared/citadel-icon.component';
import { CitadelFrameComponent } from '../../shared/citadel-frame.component';
import { sequenceFx } from '../../battle/render/sequence-fx';
import { itemName as itemNameOf } from '../../core/rules/equipment';
import { BACKGROUNDS } from '../../core/data/backgrounds';
import { Component, computed, effect, ElementRef, HostListener, inject, isDevMode, NgZone, OnDestroy, signal, untracked, viewChild } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { TeamPresetsComponent } from '../../shared/team-presets.component';
import { DUNGEON_TYPES } from '../dungeons/dungeons.component';
import { IconComponent } from '../../shared/icon.component';
import { STAGES } from '../../core/data/stages';
import { ascensionSelection, FARM_BY_ID } from '../../core/data/economy';
import { ITEMS } from '../../core/data/economy';
import { ProblemService } from '../../core/services/problem.service';
import { ProgressionService } from '../../core/services/progression.service';
import { SaveService } from '../../core/services/save.service';
import { farmFight, raidFight, Spoils, towerFight } from '../../core/actions/fights';
import { isTowerMode, nightmareStage, topFloor, TowerMode } from '../../core/rules/tower-modes';
import { power } from '../../core/rules/stats';
import { TeamService } from '../../core/services/team.service';
import { AnimState, BoardComponent, damageFloat, floatShown, FloatText, FxView, ProjectileView, UnitView, WorldDebug, ZoneView } from '../../battle/board/board.component';
import { PanArtComponent } from '../../battle/field/pan-art.component';
import { projectileLife } from '../../battle/projectile/projectile.component';
import { BOARD_COLS, ENEMY_ZONE_START, LANES, SCENERY_ROWS, SIDE_DEPTH } from '../../battle/engine/grid';
import { BattlePhase } from '../../battle/engine/stage/types';
import { PartyBarComponent } from '../../battle/party-bar/party-bar.component';
import { DEV_FLAGS } from '../../core/data/dev-flags';
import { kitInterrupts, kitOf } from '../../core/data/hero-skills';
import { hasStatus } from '../../battle/engine/buffs';
import { StatusFxPlayback } from '../../battle/render/status-fx';
import { CompanionPlayback } from '../../battle/render/companion';
import { MotionFxPlayback } from '../../battle/render/motion-fx';
import { PlacementComponent } from '../../battle/placement/placement.component';
import { fxDuration } from '../../battle/fx-sprite/fx-sprite.component';
import { playImpactFeel } from '../../battle/impact-feel/impact-feel';
import { buzz, settings } from '../../core/settings';
import { frameDue } from '../../shared/frame-due';
import { BoardRenderer, savedRenderer, saveRenderer } from '../../battle/render/renderer-pref';
import { animOf, appliedStatusFx, retaliateFx, selfReviveFx, CLASS_PROJECTILE, FX, fxFor, eventFeelOf, fxAim, fxAttached, fxGround, fxLayers, fxSpan, fxOffset, FxTrigger, fxWidthCells, impactFeelOf, projectileOf, projectileOrigin, SHEETS, SkillKind } from '../../core/data/sprites';
import { edgeBeamStretch, groundFxCell } from '../../battle/render/fx-clip';
import { FieldFxPlayback } from '../../battle/render/field-fx';
import { BattleEngine, BattleEvent, BattleResult, BattleUnit } from '../../battle/engine/battle-engine';
import { BattleOutcome, createBattle, modeStatus, outcomeOf } from '../../battle/battle-session';
import { Router } from '@angular/router';
import { monsterSnapshot } from '../../battle/engine/monster-controller';
import { MONSTER_SKILLS, MONSTERS } from '../../core/data/monsters';
import { mockVisualOf, STATUS_ICONS } from '../../core/data/visuals';
import { isBossRank, MonsterSkillDefinition } from '../../core/models/monster';
import { AreaPattern } from '../../core/models/combat';
import { hasFlag } from '../../battle/engine/buffs';
import { isPlayerUnit, PLAYER_TEAM, playsHero } from '../../battle/engine/stage/party';
import { ARENA_STAGE } from '../../core/data/arena';
import { ArenaSpoils } from '../../core/models/arena';
import { signed, tierOf } from '../../core/rules/arena';
import { ArenaCrestComponent } from '../arena/arena-crest.component';
import { ArenaService } from '../../core/services/arena.service';
import { RingHudComponent } from '../../battle/ring-hud/ring-hud.component';
import { expToNext } from '../../core/rules/leveling';
import { SlashTraceComponent } from '../../battle/slash-trace/slash-trace.component';
import { SlashGrade } from '../../core/data/special-skills';
import { strokeMultipliers } from '../../core/rules/slash-trace';

const TICK = 0.05;

/**
 * ห้องทดลองต่อสู้: เลือกชั้น จัดตำแหน่งบนกระดาน แล้วดูทีมปัจจุบันสู้กับศัตรูบนกระดาน 5×16 (สองแถวบนเป็นฉาก)
 * ผลการต่อสู้ไม่มีผลกับเซฟ (แต่การจัดตำแหน่งบันทึกลงทีม) ใช้ทดสอบเอนจินและปรับสมดุล
 */
import { DungeonRewardIconComponent } from '../dungeons/dungeon-reward-icon.component';
import { EquipmentArtComponent } from '../../shared/equipment-art.component';
import { RARITY_NAME } from '../../core/data/equipment';
@Component({
  selector: 'app-battle',
  host: { '[class.lab-page]': "mode() === 'lab'" },
  providers: [FightSound],
  imports: [ArenaCrestComponent, RegulusScene, LabHeaderComponent, HeroStarsComponent, BattleEntryComponent, ThemedCutinComponent, DecimalPipe, NgTemplateOutlet, BattleEmblemComponent, A11yModule, TowerOrnamentComponent, CitadelIconComponent, CitadelFrameComponent, BoardComponent, PanArtComponent, PlacementComponent, PartyBarComponent, TeamPresetsComponent, IconComponent, RouterLink, SlashTraceComponent, DungeonRewardIconComponent, EquipmentArtComponent, RingHudComponent],
  templateUrl: './battle.component.html',
  styleUrls: ['./battle.component.scss', './battle-slash.scss', './battle-nightmare.scss'],
})
export class BattleComponent implements OnDestroy {
  onFxFinished(ids: number[]): void {
    const done = new Set(ids);
    this.fx.update(list => list.filter(f => !done.has(f.id)));
  }

  private readonly sound = inject(SoundService);
  private readonly music = inject(MusicService);
  private solarAudio = new AbortController();
  /** the music of the victory screen, ends with it */
  private cheer = new AbortController();
  /** attack and skill sounds of the heroes, on the clock of the fight */
  private readonly fightSound = inject(FightSound);
  private readonly team = inject(TeamService);
  readonly progression = inject(ProgressionService);
  private readonly save = inject(SaveService);
  /** sandbox (no rewards), a tower run (clear EXP), a farm dungeon run (?farm=training_1) or a fight in the arena (?arena=1, against `ArenaService.bout`) */
  readonly mode = signal<'lab' | 'tower' | 'farm' | 'arena'>('lab');
  private readonly arena = inject(ArenaService);
  /** what an arena fight was worth, once the server has said so */
  readonly arenaSpoils = signal<ArenaSpoils | null>(null);
  readonly tierOf = tierOf;
  readonly signed = signed;
  /** tower difficulty (`?difficulty=nightmare`), Normal unless Nightmare is open */
  readonly towerMode = signal<TowerMode>('normal');
  readonly nightmare = computed(() => this.mode() === 'tower' && this.towerMode() === 'nightmare');
  private readonly routeSnapshot = inject(ActivatedRoute).snapshot;
  /** the other team of an arena fight */
  readonly rival = this.routeSnapshot.queryParamMap.has('arena') ? this.arena.bout()?.bout : undefined;
  readonly raid = this.routeSnapshot.data['lab'] ? undefined : RAIDS.find(t => t.id === this.routeSnapshot.queryParamMap.get('raid'));
  /** what the fight brought, once the server has counted it */
  readonly reward = signal<Spoils | null>(null);
  readonly raidLoot = computed(() => this.reward()?.loot ?? null);
  /** a won fight: still being counted, or not counted at all */
  readonly counting = signal<'wait' | 'refused' | null>(null);
  readonly relicArt = relicArt;
  readonly relics = RELICS;
  readonly raidLimit = RAID_LIMIT;
  readonly volley = signal<Volley|null>(null);
  readonly phaseAt = signal(-100);
  readonly hurtAt = signal(-100);
  readonly struckSeal = signal<number | null>(null);
  readonly farmId = signal<string | null>(null);
  readonly guardianChoice = signal<string | null>(null);
  /** finished tower / farm run (result card) · live special-mode HUD */
  readonly outcome = signal<BattleOutcome | null>(null);
  readonly modeHud = signal<{ goal: string; line: string } | null>(null);
  private readonly router = inject(Router);
  /** tower: the next floor exists and is now reachable */
  readonly nextFloor = computed(() => {
    const n = this.floor() + 1;
    return this.mode() === 'tower' && n <= STAGES.length && this.progression.clearedIn(this.towerMode()) >= n - 1 ? n : null;
  });
  /** dungeon name / floor name for the result card */
  readonly runTitle = computed(() => this.rival ? `ประลองกับ ${this.rival.foe.name}` : this.raid ? this.stage().name! : (this.farmId() ? FARM_BY_ID[this.farmId()!].name : `${this.nightmare() ? 'ฝันร้าย · ' : ''}ชั้น ${this.floor()} · ${this.stage().name ?? ''}`));
  /** hero uid → name (EXP lines on the result card) */
  heroName(uid: number): string {
    return this.engine?.units.find(u => u.heroUid === uid)?.name ?? `#${uid}`;
  }
  readonly itemName = (id: string) => ITEMS[id]?.name ?? id;
  readonly itemIcon = (id: string) => id.startsWith('bt_') ? 'crystal' : id;
  /** result popup: one tile per hero (team order, left → right) with the EXP bar before / after this run */
  readonly expStrip = computed(() => {
    const rw = this.reward();
    if (!rw?.exp.length) return [];
    const order = (uid: number) => {
      const i = this.engine?.units.findIndex(u => isPlayerUnit(u) && u.heroUid === uid) ?? -1;
      return i < 0 ? 999 : i;
    };
    return [...rw.exp].sort((a, b) => order(a.uid) - order(b.uid)).map(x => {
      const u = this.engine?.units.find(v => v.heroUid === x.uid);
      const up = x.after.level > x.before.level;
      const need = expToNext(x.after.level);
      const pct = (e: number) => (need > 0 ? Math.min(100, (e / need) * 100) : 100);
      return {
        uid: x.uid, heroId: u?.heroId ?? '', name: u?.name ?? `#${x.uid}`, up, gained: x.gained, share: x.share,
        before: x.before.level, after: x.after.level, max: need === 0,
        from: up ? 0 : pct(x.before.exp), to: pct(x.after.exp),
        exp: x.after.exp, need,
      };
    });
  });
  readonly totalHeroExp = computed(() => this.expStrip().reduce((n,x) => n + x.gained,0));
  readonly gearName = itemNameOf;

  readonly stages = STAGES;
  readonly floor = signal(1);
  readonly viewport = signal<{ width: number; height: number }>(currentViewport());
  readonly fieldLayout = computed(() => {
    const lab=this.mode()==='lab',bg=this.background(),{width,height}=this.viewport();
    const ground=lab ? 0 : (bg?.groundRows ?? .8),sky=lab ? 0 : (bg?.skyRows ?? 0);
    if (!this.fullscreen()) return { ...battleViewport(width,height,ground,sky), dock: 0, partyCell: 0, sideBleed: 0 };
    if (bg?.battlefieldCut != null) return artworkViewport(width, height, bg);
    // full-screen fight: extra sky only as far as the art reaches (arena images cover the whole field)
    const maxExtra=lab ? 0 : bg?.arena ? 2 : Math.max(0,((bg?.zoom ?? 1)-1)*5);
    return fullscreenViewport(width,height,ground,sky,maxExtra);
  });
  readonly sceneryExtraRows = computed(() => {
    if (this.mode() === 'lab') return 0;
    if (this.fullscreen()) return this.fieldLayout().extraRows;
    // Fixed arena images cover the full field, so extra sky does not expose an empty tiled band.
    if (this.background()?.arena) return this.fieldLayout().extraRows;
    const requested = this.placing() ? (this.viewport().width >= 900 ? .65 : 0) : this.fieldLayout().extraRows;
    // Reveal only pixels already cropped above the map; never expose an empty image band.
    return Math.min(requested, Math.max(0, ((this.background()?.zoom ?? 1) - 1) * 5));
  });
  readonly problems = inject(ProblemService);
  @HostListener('window:resize') onViewportResize(): void { this.viewport.set(currentViewport()); }
  readonly speed = signal<number>(settings().speed);
  readonly running = signal(false);
  /** settings popup open → the fight is paused (engine not stepped, board animations frozen) */
  readonly paused = signal(false);
  readonly menuOpen = signal(false);
  /** who draws the battle units: DOM (Web Animations) or Pixi (WebGL, one game clock) — `?render=pixi|dom`, remembered */
  readonly renderer = signal<BoardRenderer>(savedRenderer());
  /** the board's game clock stands still (paused / hit-stop) */
  readonly boardFrozen = (): boolean => !!this.loading() || this.suspended() || performance.now() < this.hitStopUntil;
  toggleRenderer(): void {
    this.renderer.update(r => (r === 'pixi' ? 'dom' : 'pixi'));
    saveRenderer(this.renderer());
  }
  readonly result = signal<BattleResult | null>(null);
  readonly time = signal(0);
  readonly gameClock = signal(0);
  readonly views = signal<UnitView[]>([]);
  readonly floats = signal<FloatText[]>([]);
  readonly fx = signal<FxView[]>([]);
  /** mock FX: telegraphed cast areas / activation flashes */
  readonly zones = signal<ZoneView[]>([]);
  /** boss bar (BOSS / FINAL_BOSS on the field): name, HP%, phase label, state */
  readonly bossBar = computed(() => {
    if (this.raid) {
      const seals = this.views().filter(v => v.seal);
      if (!seals.length || !seals.some(v => v.alive)) return null;
      const energy = this.phaseAt() >= 0;
      const left = seals.filter(v => v.seal!.remaining > 0).length;
      // Only the active seal casts. The caster can change when its twin shatters.
      const hp = seals.reduce((sum, v) => sum + (v.alive ? v.hp ?? 0 : 0), 0);
      const maxHp = this.raid.hp;
      return {
        name: seals[0].name, hp, maxHp, hpPct: 100 * hp / maxHp,
        cast: seals.find(v => v.alive && v.cast)?.cast, barrageLane: this.volley()?.barrage?.lane,
        phase: (energy ? 'II · ศิลาพลังงาน ' : 'I · ศิลาทับทิม ') + left + '/2',
        final: false, sealed: false, broken: seals.some(v => v.broken), enraged: seals.some(v => v.enraged),
      };
    }
    if (this.rival) {
      // the whole team of the other player as one bar
      const team = this.views().filter(v => v.side === 'enemy'), left = team.filter(v => v.alive).length, hp = team.reduce((sum, v) => sum + (v.alive ? v.hp ?? 0 : 0), 0), maxHp = team.reduce((sum, v) => sum + (v.maxHp ?? 0), 0);
      return left ? { name: this.rival.foe.name, hp, maxHp, hpPct: 100 * hp / maxHp, cast: undefined, phase: `เหลือ ${left} คน · ${this.modeHud()?.line ?? ''}`, team: true, final: false, sealed: false, broken: false, enraged: false } : null;
    }
    const v = this.views().find(x => x.side === 'enemy' && x.alive && x.boss && x.bossRank);
    return v ? {
      name: v.name, hp: v.hp, maxHp: v.maxHp, hpPct: v.hpPct, cast: v.cast, phase: this.bossPhase(),
      final: v.bossRank === 'FINAL_BOSS', sealed: !!v.untargetable, broken: !!v.broken, enraged: !!v.enraged,
    } : null;
  });
  readonly bossPhase = signal<string | null>(null);
  readonly projectiles = signal<ProjectileView[]>([]);
  readonly anims = signal<Record<number, AnimState>>({});
  readonly simReport = signal<string | null>(null);
  readonly simStats = signal<{ floor: number; runs: number; wins: number; seconds: number } | null>(null);
  /** เวฟปัจจุบัน (เริ่ม 0) / ทั้งหมด · ช่วงของการต่อสู้ (BattlePhase) */
  readonly wave = signal(0);
  readonly totalWaves = signal(1);
  readonly wavePips = computed(() => Array.from({ length: this.totalWaves() }, (_, i) => i));
  readonly phase = signal<BattlePhase>(BattlePhase.PREPARATION);
  /** ตำแหน่งกล้องในโลก (ช่อง) — ฉากเลื่อนตามอย่างต่อเนื่องตอน Advance */
  readonly scroll = signal(0);
  readonly tickMs = TICK * 1000;
  /** debug: stage header + every hero (incl. DEAD_HIDDEN ones that aren't on the board) */
  readonly stageDebug = signal<{ header: string; heroes: { id: number; lines: string[] }[] } | null>(null);
  readonly worldDebug = signal<WorldDebug | null>(null);
  /** สรุปผลด่าน (ฮีโร่ที่รอด/ล้ม/ถูกชุบ) */
  readonly summary = signal<string | null>(null);
  /** ป้ายกลางจอ เช่น "เวฟ 2/3" */
  readonly banner = signal<string | null>(null);
  /** ฝั่งเราร่ายท่าไม้ตายเองเมื่อเกจเต็ม */
  readonly autoUlt = signal(settings().autoUlt);
  /** player special skill (separate button, not a hero skill): charge 0–1 · usable now · mini-game open */
  readonly specialCharge = signal(0);
  readonly specialReady = signal(false);
  readonly tracing = signal(false);
  readonly traceSeed = signal(1);
  /** impact flash after the mini-game (key re-triggers the CSS animation) */
  readonly specialFlash = signal<number | null>(null);
  get specialDef() {
    return this.engine.special;
  }
  /** combat debug overlay (dev builds only): ?debug=1 or key D */
  readonly debug = signal(false);
  /** running cast FX per unit (removed on fxStop) */
  private castFx = new Map<number, number[]>();
  private guardHitAt = new Map<number, number>();
  private beamReleases = new Map<number, {at:number;left:boolean}>();
  /** Original target for clip events without dst and floor marks placed after a target dies. */
  private castAim = new Map<number, { kind: SkillKind; id: number; at: { r: number; c: number } }>();
  /** ground footprint of the current cast per caster: every ground FX layer of one cast (spawn → loop → burst) lands
   *  on the cell the first one used, even if the target steps away meanwhile (cleared on the next cast) */
  private groundLock = new Map<number, { r: number; c: number }>();
  private fieldVisuals = new FieldFxPlayback({
    spawn: (name, world, loop) => {
      const id = ++this.floatId;
      this.fx.update(l => [...l, { id, name, r: world.r, c: world.c - this.engine.cameraX, angle: 0,
        offset: fxOffset(name), under: FX[name].layer === 'under', managed: true, loop }]);
      return id;
    },
    remove: ids => this.fx.update(l => l.filter(f => !ids.includes(f.id))),
  });
  private statusVisuals = new StatusFxPlayback({
    spawn: (name, target, at, loop, sprite) => {
      const id = ++this.floatId;
      this.fx.update(l => [...l, { id, name, ...at, angle: 0, flip: this.facing.get(target), offset: fxOffset(name, sprite),
        under: FX[name].layer === 'under', follow: target, managed: true, loop }]);
      return id;
    },
    remove: ids => this.fx.update(l => l.filter(f => !ids.includes(f.id))),
  });
  /** floating companions (Nyra's crystal): the idle loop rides on its owner, clip windows take it away and back */
  private companionVisuals = new CompanionPlayback({
    spawn: (name, owner, loop, sprite) => {
      const u = this.engine.units.find(u => u.id === owner)!;
      const id = ++this.floatId;
      this.fx.update(l => [...l, { id, name, ...this.actorScreenOf(u), angle: 0, flip: this.facing.get(owner),
        offset: fxOffset(name, sprite), under: FX[name].layer === 'under', follow: owner, managed: true, loop }]);
      return id;
    },
    remove: ids => this.fx.update(l => l.filter(f => !ids.includes(f.id))),
  });
  private motionVisuals = new MotionFxPlayback({
    spawn: (name, source, loop) => {
      const u = this.engine.units.find(u => u.id === source)!;
      const id = ++this.floatId;
      this.fx.update(l => [...l, { id, name, ...this.screenOf(u), angle: 0,
        flip: u.actionFacing?.left ?? this.facing.get(source), offset: fxOffset(name),
        under: FX[name].layer === 'under', follow: source, managed: true, loop }]);
      return id;
    },
    remove: ids => this.fx.update(l => l.filter(f => !ids.includes(f.id))),
  });
  /** ฮีโร่ของเรา เรียงตามทีม (ซ้าย→ขวาในแถบด้านล่าง) */
  readonly party = computed(() => this.views().filter(v => isPlayerUnit(v)));
  /** STEP 9: ศัตรูที่แตะเลือกไว้ และเป้าโฟกัสของทีม */
  readonly selectedId = signal<number | null>(null);
  readonly focusId = signal<number | null>(null);
  /** การ์ดข้อมูลศัตรู: เป้าโฟกัส หรือตัวที่เลือกอยู่ */
  readonly focusCard = computed(() => {
    const id = this.selectedId() ?? this.focusId();
    const v = this.views().find(x => x.id === id && x.alive && x.side === 'enemy');
    return v ? { ...v, isFocus: v.id === this.focusId() } : null;
  });
  /** ฮีโร่ที่ตีเป้าโฟกัสอยู่ / ทั้งหมด */
  readonly focusCount = computed(() => {
    const p = this.party().filter(v => v.alive);
    return { on: p.filter(v => v.onFocus).length, total: p.length };
  });
  /** debug: can at least one hero engage the Focus Target safely right now? */
  readonly focusSafe = signal(true);
  /** ศัตรูที่กำลังร่ายสกิล (แสดงแถบเตือนเหนือสนาม) */
  readonly casts = computed(() => this.views().filter(v => v.alive && v.cast));
  /** Keep every other warning, even if a second enemy is casting the same skill. */
  readonly castWarnings = computed(() => {
    const featured = this.ringHud() ? this.bossBar()?.cast : undefined;
    return this.casts().filter(v => v.cast !== featured);
  });
  /** มีสกิลร่ายที่ตัดได้อยู่ตอนนี้ → ไฮไลต์ฮีโร่ที่ท่าไม้ตายตัดได้ */
  readonly cuttable = computed(() => this.casts().some(v => v.cast!.interruptible));

  readonly stage = computed(() => {
    if (this.rival) return ARENA_STAGE;
    if (this.raid) return raidStage(this.raid);
    const d = this.farmId() ? FARM_BY_ID[this.farmId()!] : null;
    return d?.type === 'ASCENSION' ? ascensionSelection(Number(d.id.split('_')[1]), this.guardianChoice(), new Date(this.save.now()))
      : d?.stage ?? (this.nightmare() ? nightmareStage(this.floor()) : STAGES[this.floor() - 1]);
  });
  readonly background = computed(() => BACKGROUNDS[this.stage().background ?? ''] ?? null);
  readonly mapPlanes = computed(() => this.mode() === 'tower' ? this.background()?.planes : undefined);
  /** ก่อนกดเริ่ม: แสดงกระดานจัดตำแหน่ง */
  readonly placing = computed(() => !this.running() && !this.result() && !this.loading() && !this.directEntry());
  /**
   * Entered from the tower or a daily dungeon (`?go=1`): skip the placement screen and go straight to the loading screen with the saved
   * team and positions (user 2026-11-30). Cleared once loading starts; with no usable team the placement screen shows.
   */
  readonly directEntry = signal(false);
  /**
   * The fight owns the whole window (mobile-landscape style on every screen): from the loading screen through the
   * result popup. The app's menu bar is covered and the page does not scroll. (The lab keeps its tool layout — it gets
   * the loading screen and cut-in only.)
   */
  readonly fullscreen = computed(() => !this.placing() && this.mode() !== 'lab');
  /** desktop tower / dungeon fights use the "C · Cinematic Ring" HUD (user 2026-11-30); phones and the lab keep the card dock */
  readonly ringHud = computed(() => this.fullscreen() && this.viewport().width >= 1024 && this.viewport().height >= 600);
  /** ring portrait diameter, from the party dock height */
  readonly ringSize = computed(() => Math.round(Math.max(64, Math.min(96, this.fieldLayout().foot - 52))));
  readonly floorTag = computed(() => this.rival ? 'ARENA' : this.raid ? 'WEEKLY BOSS' : (this.farmId() ? 'DUNGEON' : `${this.nightmare() ? 'NIGHTMARE · ' : ''}FLOOR ${this.floor()}`));
  /** Nightmare embers (fixed scatter) */
  readonly embers = Array.from({ length: 22 }, (_, i) => ({ x: (i * 37 + 5) % 100, delay: -((i * 7) % 13) * .7, dur: 6 + (i % 5) * 1.3, size: 2 + (i % 3) }));
  readonly enemiesLeft = computed(() => this.views().filter(v => v.side === 'enemy' && v.alive).length);

  // ---------------------------------------------------------------- pre-battle loading screen
  readonly loading = signal<BattleEntryState | null>(null);
  /** A retry owns fresh DOM images and animation callbacks, including when an earlier image failed. */
  readonly entryStates = computed(() => { const entry = this.loading(); return entry ? [entry] : []; });
  readonly entryMapName = computed(() => this.rival ? this.rival.foe.name : this.farmId() ? FARM_BY_ID[this.farmId()!].name : this.stage().name ?? 'สนามรบ');
  readonly entryStageLabel = computed(() => this.rival ? 'ลานประลอง' : this.raid ? 'บอสรายสัปดาห์' : `${this.mode() === 'lab' ? 'ห้องทดลอง · ' : this.mode() === 'farm' ? 'ดันเจี้ยน · ' : this.nightmare() ? 'ฝันร้าย · ' : ''}ชั้นที่ ${this.stage().floor}`);
  private readonly preload = inject(BattlePreloadService);
  private readonly battleBoard = viewChild(BoardComponent);
  private loadToken: BattleLoadToken | null = null;
  private loadId = 0;
  private loadTimers: ReturnType<typeof setTimeout>[] = [];
  static readonly LOAD_MIN_MS = 500;
  static readonly LOAD_COMPLETE_MS = 180;
  private readonly reducedMotion = (): boolean => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

  /** Download to 100% on black, prepare the mounted renderer under a dark backdrop, then announce Battle Start. */
  enter(): void {
    if (this.raid && raidWins(this.progression.state(), this.save.now()) >= RAID_LIMIT) {
      void this.router.navigate(['/regulus']);
      return;
    }
    if (this.running() || this.loading()) return;
    if (this.result()) this.prepare();
    if (!this.engine.alive(PLAYER_TEAM).length) return;
    if (matchMedia('(pointer: coarse)').matches) void this.screen.landscape(true);
    const team = this.engine.units.filter(u => playsHero(u) && u.heroId);
    const id = ++this.loadId;
    this.loading.set({ id, phase: 'loading', done: 0, total: 0 });
    this.score(0);
    const token = (this.loadToken = { cancelled: false });
    const t0 = performance.now();
    void this.fightSound.prepare(team.flatMap(u => [u.heroId!, ...(u.mods?.artifact ? [u.mods.artifact.kind] : [])]), stageMonsters(this.stage())); // small files: a fight never waits for its sounds
    const files = [...battleSpriteFiles(
      [...this.engine.units.map(u => u.sprite), ...stageMonsterSprites(this.stage())],
      team.map(u => u.mods?.artifact?.kind),
    ), ...(this.raid ? REGULUS_STRIPS.map(n => FX[n].file) : [])];
    const sprites = files.map(f => spriteUrl(f)), fileOf = new Map(files.map(f => [spriteUrl(f), f]));
    const card = this.renderer() === 'pixi' ? async () => {
      await new Promise<void>(resolve => requestAnimationFrame(() => resolve())); // the board mounts under the loading screen
      const load = await this.battleBoard()?.cardLoader();
      return load ? (url: string) => load(fileOf.get(url)!) : null;
    } : undefined;
    // the stage art, and every team member's cut-in (its key art when the hero has none)
    const images = [this.background()?.file, ...(this.raid ? ['regulus/regulus.png','regulus/dais.webp','regulus/eclipse.webp','regulus/arms.webp','regulus/cutin.webp','regulus/seal.webp','regulus/energy.webp','regulus/gate.webp'] : []), ...(this.mapPlanes() ?? []).map(p => p.file),
      ].filter((f): f is string => !!f).map(f => '/' + f).concat(teamPictures(team.map(u => u.heroId!)), Object.values(BATTLE_ENTRY_ART));
    const current = () => !token.cancelled && this.loadToken === token;
    const fight = this.fightId(), open = fight ? this.progression.begin(fight) : Promise.resolve(true);
    void (async () => {
      try {
        const result = await this.preload.load({ sprites, images, card, token,
          onProgress: (done, total) => { if (current()) this.loading.update(l => l && { ...l, done, total }); } });
        if (!current()) return;
        if (result.failed.length || result.loaded !== result.total) throw new Error('Required battle images are not ready: ' + result.failed.slice(0, 3).join(', '));
        this.loading.update(l => l && { ...l, done: result.loaded, total: result.total });
        if (this.renderer() === 'pixi' && !result.pixiAvailable) this.renderer.set('dom');
        await this.loadDelay(Math.max(BattleComponent.LOAD_COMPLETE_MS, BattleComponent.LOAD_MIN_MS - (performance.now() - t0)));
        if (!current()) return;
        this.loading.update(l => l && { ...l, phase: 'preparing' });
        await new Promise<void>(resolve => requestAnimationFrame(() => resolve()));
        if (!current()) return;
        const board = this.battleBoard();
        if (!board) throw new Error('Battle board is not mounted');
        const renderer = await board.prepareBattle(files, token);
        if (!current()) return;
        if (renderer === 'dom' && this.renderer() === 'pixi') {
          this.renderer.set('dom');
          const fallback = await this.preload.load({ sprites, images: [], token });
          if (!current()) return;
          if (fallback.failed.length || fallback.loaded !== fallback.total) throw new Error('DOM sheets are not ready');
        }
        if (this.raid && this.renderer() === 'dom') await loadStrips(); // his own canvases
        await document.fonts.ready;
        // a fight the server does not know about would bring nothing
        if (!(await open) && current()) throw new Error('The server did not open this fight');
        // last of all: from here on leaving costs the fight
        if (current() && this.rival && !(await this.arena.begin())) throw new Error('The arena did not open');
        if (!current()) return;
        this.loading.update(l => l && { ...l, phase: 'intro' });
      } catch (e) {
        if (!current()) return;
        this.problems.note(e);
        this.loading.update(l => l && { ...l, phase: 'error' });
      }
    })();
  }
  private loadDelay(ms: number): Promise<void> { return new Promise(resolve => this.loadTimers.push(setTimeout(resolve, ms))); }
  retryEntry(): void { this.cancelLoading(); this.enter(); }
  cancelEntry(): void { this.prepare(); if (this.rival) this.backToTower(); }
  entryFinished(id: number): void {
    if (!this.loadToken || this.loadToken.cancelled || this.loading()?.id !== id || this.loading()?.phase !== 'intro') return;
    this.cancelLoading();
    this.start();
  }
  private cancelLoading(): void {
    if (this.loadToken) this.loadToken.cancelled = true;
    this.loadToken = null;
    this.loadTimers.forEach(clearTimeout);
    this.loadTimers = [];
    this.loading.set(null);
  }

  // ---------------------------------------------------------------- ultimate cut-in
  /** hero key art sweeping across the field while the field holds still for a beat (player ultimates only) */
  readonly cutIn = signal<{ key: number; art: string; name: string; skill: string; theme?: UltimateCutinArt; rival?: boolean } | null>(null);
  readonly ultimate = signal<UltimatePlayback | null>(null);
  readonly ultimateLocked = computed(() => !!this.ultimate() || !!this.cutIn() || this.party().some(u => u.alive && u.queued));
  private visualTasks: { left: number; id: number; run: () => void }[] = [];
  private laterVisual(ms: number, id: number, run: () => void): void { this.visualTasks.push({ left: ms, id, run }); }
  private advanceVisualTasks(ms: number): void {
    const focus = this.ultimate();
    for (const task of this.visualTasks) if (!focus || task.id > focus.afterId) task.left -= ms;
    const due = this.visualTasks.filter(task => task.left <= 0);
    this.visualTasks = this.visualTasks.filter(task => task.left > 0);
    for (const task of due) task.run();
  }
  private cutInTimer?: ReturnType<typeof setTimeout>;
  static readonly ULT_FREEZE_MS = 650;
  /** heroes whose picture has been across the screen in this fight */
  private readonly introduced = new Set<string>();
  private ultCutIn(u: BattleUnit, skill: string): void {
    buzz(30);
    const { cutIn } = settings(), who = (u.rival ? 'rival ' : '') + (u.heroId ?? u.name);
    if (cutIn === 'off' || (cutIn === 'first' && this.introduced.has(who))) return;
    this.introduced.add(who);
    const art = u.heroId ? heroArt(u.heroId) : undefined;
    const reduced = this.reducedMotion();
    const theme = u.heroId ? ULTIMATE_CUTINS[u.heroId] : undefined;
    this.cutIn.set({ key: ++this.animKey, art: art ? '/' + (art.banner ?? art.portrait) : '', name: u.name, skill, theme, rival: u.rival });
    // Brief reveal hold first; the engine then advances only the committed ultimate until it finishes.
    const freeze = reduced ? 300 : BattleComponent.ULT_FREEZE_MS;
    playImpactFeel(this.boardEl()?.nativeElement, { hitStopMs: freeze });
    this.hitStopUntil = Math.max(this.hitStopUntil, performance.now() + freeze);
    clearTimeout(this.cutInTimer);
    this.cutInTimer = setTimeout(() => this.cutIn.set(null), theme ? (reduced ? 700 : 1250) : (reduced ? 650 : 950));
  }
  readonly teamPower = computed(() => this.team.units().reduce((a, u) => a + power(u.stats), 0));
  readonly timeLeft = computed(() => Math.max(0, Math.ceil(this.stage().timeLimit - this.time())));

  private engine!: BattleEngine;
  /**
   * Game loop on requestAnimationFrame with a fixed 50 ms step (accumulator): ticks land on display frames at an even
   * cadence (setInterval drifted against the frames → units stopped and jumped). The loop runs outside Angular; only
   * frames that actually step the engine enter the zone (change detection ~20×/s as before). Board tweens between ticks.
   */
  private raf = 0;
  private lastFrame = 0;
  private acc = 0;
  private readonly zone = inject(NgZone);
  private startLoop(): void {
    this.stopLoop();
    this.acc = 0;
    this.lastFrame = performance.now();
    this.zone.runOutsideAngular(() => (this.raf = requestAnimationFrame(this.frame)));
  }
  private stopLoop(): void {
    if (this.raf) cancelAnimationFrame(this.raf);
    this.raf = 0;
  }
  private readonly frame = (now: number): void => {
    if (!frameDue(now)) { this.raf = requestAnimationFrame(this.frame); return; }
    // a hidden tab / long frame: never fast-forward more than a few ticks at once · paused / hit-stop: time stands
    // still (the board holds its in-between position instead of drifting to the next snapshot)
    const frozen = this.suspended() || now < this.hitStopUntil;
    const passed = Math.min(now - this.lastFrame, 4 * TICK * 1000);
    if (!frozen) this.acc += passed;
    this.lastFrame = now;
    const step = TICK * 1000;
    if (this.acc >= step) {
      this.zone.run(() => {
        while (this.acc >= step && this.raf) {
          this.acc -= step;
          this.tick();
        }
      });
    }
    // whatever sounds before the next frame, on the same clock as the picture; a blow that just stopped it (hit-stop) sounds now
    if (!frozen && this.raf) {
      const ahead = Math.min(0.12, passed * 0.0016 + 0.01);
      this.fightSound.flush(this.speed(), performance.now() < this.hitStopUntil ? Math.max(0.07, ahead) : ahead,
        (this.acc / 1000) * this.speed(), this.engine.ultimateActor ?? undefined);
    }
    if (this.raf) this.raf = requestAnimationFrame(this.frame);
  };
  /** engine steps so far (board: a new snapshot pair starts) · how far the display is into the next step (0–1) */
  readonly simTick = signal(0);
  readonly alpha = (): number => (this.raf ? Math.min(1, Math.max(0, this.acc / (TICK * 1000))) : 1);
  /** movement → walk cycle: last world position seen per tick and the tick until which the unit counts as moving */
  private lastPos = new Map<number, [number, number]>();
  private movingUntil = new Map<number, number>();
  /** smoothed ground speed (cells / game s) while walking — the walk cycle runs at pace / AnimDef.pace */
  private paces = new Map<number, number>();
  /** hits taken per unit (white hit flash on the Pixi board) */
  private hits = new Map<number, number>();
  private tickNo = 0;
  private trackMovement(): void {
    this.tickNo++;
    for (const u of this.engine.units) {
      const prev = this.lastPos.get(u.id);
      this.lastPos.set(u.id, [u.x, u.y]);
      const d = prev ? Math.hypot(u.x - prev[0], u.y - prev[1]) : 0;
      // ~0.2 cell/s or faster = walking · 3 ticks of grace so a stop-and-go between cells keeps the cycle running
      if (d > 0.01) {
        this.movingUntil.set(u.id, this.tickNo + 3);
        // a blink / knock-back jump is not walking: keep the pace it had
        const v = d / TICK;
        const p = this.paces.get(u.id);
        if (v <= 6) this.paces.set(u.id, p == null ? v : p + (v - p) * 0.35);
      }
    }
  }
  private planted(u:BattleUnit):boolean {
    if(u.dashMotion)return false;
    // the engine holds the body for an action clip (attack / skill / cast): no walk cycle on the spot
    if(u.plant && !u.plant.off)return true;
    return u.monster ? MONSTERS[u.monster.definitionId]?.attack.delivery==='MELEE' && u.monster.state==='ATTACKING'
      : isMeleeRange(u.range) && u.castLock>0 && this.anims()[u.id]?.anim==='attack';
  }
  private isMoving(u: BattleUnit): boolean {
    return u.alive && (this.movingUntil.get(u.id) ?? 0) > this.tickNo;
  }
  private floatId = 0;
  /** ทิศที่แต่ละตัวหันอยู่ (true = ซ้าย) คงไว้เมื่อเป้าอยู่คอลัมน์เดียวกัน */
  private facing = new Map<number, boolean>();
  /** ตัวที่เพิ่งวาร์ป: ปิดการเลื่อนตัวบนจอชั่วครู่ (เวลาเอนจินที่หมดผล) */
  private blinkUntil = new Map<number, number>();
  /** units whose current blink fades through its clip's own opacity curve */
  private ownFade = new Set<number>();
  private animKey = 0;
  private bannerTimer?: ReturnType<typeof setTimeout>;

  constructor() {
    const route = this.routeSnapshot;
    const qp = route.queryParamMap;
    const q = Number(qp.get('floor'));
    if (isDevMode() && qp.get('debug') === '1') this.debug.set(true);
    const render = qp.get('render');
    if (render === 'pixi' || render === 'dom') this.renderer.set(render);
    if (q >= 1 && q <= STAGES.length) this.floor.set(q);
    const farm = qp.get('farm');
    if (route.queryParamMap.has('arena')) {
      this.mode.set('arena');
      // a page that was loaded again knows nobody to fight
      if (!this.rival) void this.router.navigate(['/arena']);
    } else if (this.raid) {
      this.mode.set('farm');
      if (raidWins(this.progression.state(), this.save.now()) >= RAID_LIMIT) void this.router.navigate(['/regulus']);
    } else if (farm && FARM_BY_ID[farm]) {
      this.farmId.set(farm);
      this.guardianChoice.set(qp.get('boss'));
      this.mode.set('farm');
    } else if (qp.get('mode') === 'tower' || !route.data['lab']) this.mode.set('tower');
    // real tower runs: never past the next unlocked floor of the mode (default = the next floor to clear)
    if (this.mode() === 'tower') {
      const want = qp.get('difficulty');
      const state = this.progression.state();
      if (isTowerMode(want) && topFloor(state, want) > 0) this.towerMode.set(want);
      const top = topFloor(state, this.towerMode());
      if (!(q >= 1) || q > top) this.floor.set(top);
    }
    if (this.rival || ((this.mode() === 'tower' || this.mode() === 'farm') && qp.get('go') === '1')) {
      this.directEntry.set(true);
      // the board must be mounted before enter() can prepare its renderer
      effect(() => {
        if (!this.directEntry() || !this.battleBoard()) return;
        untracked(() => setTimeout(() => {
          if (!this.directEntry()) return;
          this.enter();
          // no usable team yet: build one on the team page instead of the old placement screen (user 2026-11-30)
          if (!this.loading()) { void this.router.navigate(['/team']); return; }
          this.skippedPlacement.set(true);
          this.directEntry.set(false);
        }));
      });
    }
    effect(() => this.fightSound.hold(this.suspended()));
    // placing the team is still the lobby
    effect(() => { if (this.placing() && this.mode() !== 'lab') untracked(() => this.music.play('lobby')); });
    // full-screen fight: the window belongs to the battle (no page scroll, menu bar covered)
    effect(() => { const on = this.fullscreen(); if (typeof document !== 'undefined') document.documentElement.classList.toggle('battle-full', on); });
    // จัดทีมใหม่ระหว่างรอเริ่ม: สร้างการต่อสู้ใหม่ให้ตรงกับตำแหน่งล่าสุด
    effect(() => {
      this.team.units();
      untracked(() => {
        // (not while a result card is up: rewards change the heroes — the next start() rebuilds with them)
        if (this.running() || this.result()) return;
        // the rewards of the fight before may arrive while the next one is loading already
        const loading = !!this.loading();
        this.prepare();
        if (loading) this.enter();
      });
    });
  }

  ngOnDestroy(): void {
    // who walks away gives up
    if (this.rival && !this.outcome()) void this.arena.end(false, this.engine?.fightTime ?? 0);
    this.solarAudio.abort();
    this.cheer.abort();
    this.stopLoop();
    this.engine?.dispose();

    this.cancelLoading();
    clearTimeout(this.cutInTimer);
    this.visualTasks = [];
    this.ultimate.set(null);
    if (typeof document !== 'undefined') document.documentElement.classList.remove('battle-full');
    this.endTimers.forEach(clearTimeout);
  }

  // Rotation suspends the simulation independently of the player's pause menu.
  private readonly screen = inject(GameViewport);
  readonly suspended = computed(() => this.paused() || this.screen.portrait());

  selectFloor(n: number): void {
    this.floor.set(n);
    this.farmId.set(null);
    if (this.mode() === 'farm') this.mode.set('lab');
    this.prepare();
  }

  /** สร้างการต่อสู้ใหม่และแสดงตำแหน่งเริ่มต้น */
  prepare(): void {
    this.volley.set(null);
    this.phaseAt.set(-100);
    this.hurtAt.set(-100);
    this.struckSeal.set(null);
    this.solarAudio.abort();
    this.solarAudio = new AbortController();
    this.cheer.abort();
    this.cheer = new AbortController();
    this.fightSound.stop();
    this.stopLoop();
    this.cancelLoading();
    clearTimeout(this.cutInTimer);
    this.cutIn.set(null);
    this.ultimate.set(null);
    this.visualTasks = [];
    this.hitStopUntil = 0;
    this.endTimers.forEach(clearTimeout);
    this.endTimers = [];
    this.ending.set(false);
    this.running.set(false);
    this.paused.set(false);
    this.menuOpen.set(false);
    this.tracing.set(false);
    this.result.set(null);
    this.reward.set(null);
    this.arenaSpoils.set(null);
    this.counting.set(null);
    this.simReport.set(null);
    this.simStats.set(null);
    this.floats.set([]);
    this.introduced.clear();
    this.fx.set([]);
    this.zones.set([]);
    this.bossPhase.set(null);
    this.projectiles.set([]);
    this.anims.set({});
    this.engine?.dispose();
    this.engine = createBattle({ allies: this.team.units(), rivals: this.rival?.rivals, stage: this.stage(), autoUlt: this.autoUlt(), exclusiveUltimates: true });
    // testing a hero: ultimate ready from the first second, in the lab or with the switch of core/data/dev-flags.ts
    if ((DEV_FLAGS.fullUltAtStart || this.mode() === 'lab') && !this.rival) for (const u of this.engine.units) if (isPlayerUnit(u)) u.mana = u.maxMana;
    this.outcome.set(null);
    this.modeHud.set(modeStatus(this.engine));
    this.time.set(0);
    this.gameClock.set(0);
    this.wave.set(0);
    this.totalWaves.set(this.engine.totalWaves);
    this.phase.set(this.engine.phase);
    this.scroll.set(this.engine.cameraX);
    this.summary.set(null);
    this.banner.set(null);
    this.lastPos.clear();
    this.movingUntil.clear();
    this.paces.clear();
    this.hits.clear();
    this.guardHitAt.clear();
    this.beamReleases.clear();
    this.selectedId.set(null);
    this.focusId.set(null);
    this.facing.clear();
    this.castAim.clear();
    this.groundLock.clear();
    this.fieldVisuals.clear();
    this.statusVisuals.clear();
    this.companionVisuals.clear();
    this.motionVisuals.clear();
    this.blinkUntil.clear();
    this.ownFade.clear();
    this.snapshot();
  }

  start(): void {
    if (this.running() || this.loading()) return;
    if (this.result()) this.prepare();
    if (!this.engine.alive(PLAYER_TEAM).length) return;
    if (this.engine.units.some(u => u.sprite === 'enemy-solar-oculus.png')) this.sound.preload(SOLAR_SOUNDS);
    this.running.set(true);
    if (this.mode() !== 'lab' && typeof window !== 'undefined') window.scrollTo({ top: 0, behavior: 'instant' });
    this.startLoop();
  }

  /** แตะรูปตัวละคร (หรือกดปุ่ม 1–5): ใช้ท่าไม้ตายเมื่อเกจเต็ม */
  useUlt(id: number): void {
    if (this.running() && !this.suspended() && !this.ultimateLocked() && this.engine.requestUlt(id)) this.snapshot();
  }

  /** แตะไอคอนสกิลที่พร้อม: ใช้ทันที (สั่งเอง ใช้ได้แม้สกิลตั้งเป็น เก็บไว้ / กดเอง) */
  useSkill(ev: { id: number; slot: 'skill' | 'skill2' }): void {
    if (this.running() && !this.suspended() && !this.ultimateLocked() && this.engine.requestSkill(ev.id, ev.slot)) this.snapshot();
  }

  /** แตะชิปโหมด: AUTO → RESERVE (เก็บไว้) → MANUAL (กดเอง) → AUTO */
  cycleMode(ev: { id: number; slot: 'skill' | 'skill2' | 'ult' }): void {
    const u = this.engine?.units.find(x => x.id === ev.id);
    if (!u) return;
    const order = ['AUTO', 'RESERVE', 'MANUAL'] as const;
    const cur = this.engine.skills.mode(u, ev.slot);
    const next = order[(order.indexOf(cur as (typeof order)[number]) + 1) % order.length];
    this.engine.setSkillMode(ev.id, ev.slot, next);
    this.snapshot();
  }

  /** แตะศัตรู: ครั้งแรก = เลือก (ขึ้นการ์ด) · แตะซ้ำ = 🎯 โฟกัส · แตะเป้าโฟกัส = ยกเลิก */
  pickEnemy(id: number): void {
    if (!this.running()) return;
    if (id === this.focusId()) return this.cancelFocus();
    if (id === this.selectedId()) return this.setFocus(id);
    this.selectedId.set(id);
  }

  setFocus(id: number | null): void {
    if (!this.engine || id == null) return this.cancelFocus();
    if (id !== this.engine.focusTargetId) this.engine.setFocus(id);
    this.selectedId.set(null);
    this.focusId.set(this.engine.focusTargetId);
    this.snapshot();
  }

  cancelFocus(): void {
    if (this.engine?.focusTargetId != null) this.engine.setFocus(this.engine.focusTargetId);
    this.selectedId.set(null);
    this.focusId.set(null);
    this.snapshot();
  }

  @HostListener('document:keydown', ['$event'])
  onKey(e: KeyboardEvent): void {
    if (this.tracing() || this.problems.open()) return;
    if (e.key === 'Escape') return this.menuOpen() ? this.resume() : this.cancelFocus();
    if (this.suspended()) return;
    if ((e.key === 'd' || e.key === 'D') && isDevMode()) {
      this.debug.update(v => !v);
      return this.snapshot();
    }
    if ((e.key === 'f' || e.key === 'F') && this.selectedId() != null) return this.setFocus(this.selectedId());
    if ((e.key === 's' || e.key === 'S' || e.key === ' ') && this.specialReady()) return this.useSpecial();
    const n = Number(e.key);
    if (!this.running() || !Number.isInteger(n) || n < 1) return;
    const u = this.party()[n - 1];
    if (u) this.useUlt(u.id);
  }

  /** special skill button: pause the fight and open the Blade Trace mini-game */
  useSpecial(): void {
    if (!this.running() || this.rival || this.suspended() || this.ending() || this.ultimateLocked() || !this.engine.canUseSpecial()) return;
    this.traceSeed.update(v => v + 1);
    this.tracing.set(true);
    this.paused.set(true);
  }

  /** mini-game over: grades → trail multipliers → the engine deals the hits, the fight goes on */
  specialDone(grades: SlashGrade[]): void {
    this.tracing.set(false);
    this.paused.set(false);
    if (this.engine.useSpecial(strokeMultipliers(grades, this.engine.special))) {
      this.handleEvents(this.engine.drainEvents());
      this.snapshot();
    }
  }

  toggleAuto(): void {
    this.autoUlt.update(v => !v);
    if (this.engine) this.engine.autoUlt = this.autoUlt();
  }

  setSpeed(v: number): void {
    this.speed.set(v);
  }

  /** one speed button: x1 → x2 → x4 → x1 */
  cycleSpeed(): void {
    const order = [1, 2, 4];
    this.speed.set(order[(order.indexOf(this.speed()) + 1) % order.length]);
  }

  /** settings popup: pauses the fight while open */
  openMenu(): void {
    if (!this.running() || this.ending() || this.tracing()) return;
    this.menuOpen.set(true);
    this.paused.set(true);
  }
  resume(): void {
    this.menuOpen.set(false);
    this.paused.set(false);
  }
  /** start the same stage over (same team / placement) */
  restart(): void {
    this.prepare();
    this.enter();
  }
  /** entered straight from the tower / a dungeon: leaving goes back there, not to a placement screen the player never saw */
  readonly skippedPlacement = signal(false);
  /** leave the stage → back to the pre-fight placement screen, or the tower after a direct entry (no rewards, nothing saved) */
  exitStage(): void {
    if (this.rival) void this.arena.end(false, this.engine?.fightTime ?? 0);
    if (this.rival || this.skippedPlacement()) { this.backToTower(); return; }
    this.prepare();
  }

  /** จำลอง 100 รอบแบบไม่แสดงผล เพื่อดูอัตราชนะ */
  simulate(runs = 100): void {
    let wins = 0;
    let t = 0;
    for (let seed = 1; seed <= runs; seed++) {
      const e = createBattle({ allies: this.team.units(), stage: this.stage(), seed, autoUlt: true });
      if (e.run() === 'win') wins++;
      t += e.time;
    }
    this.simStats.set({ floor: this.floor(), runs, wins, seconds: t / runs });
    this.simReport.set(`จำลอง ${runs} รอบ: ชนะ ${Math.round((wins / runs) * 100)}% · เฉลี่ย ${(t / runs).toFixed(1)} วินาที`);
  }

  /** board element (hit-stop / screen shake) */
  private readonly boardEl = viewChild(BoardComponent, { read: ElementRef });
  /** hit-stop: the engine holds until this real time (performance.now ms) — presentation only, game time just waits */
  private hitStopUntil = 0;

  /** seconds of its cast a unit has behind it (a slowed one takes longer for them) */
  private readonly castAt = (id: number): number | undefined => {
    const c = this.engine.units.find(u => u.id === id)?.casting;
    return c ? c.def.castTime - Math.max(0, c.left) : undefined;
  };

  private tick(): void {
    if (this.suspended()) return;
    if (performance.now() < this.hitStopUntil) return;
    for (let i = 0; i < this.speed() && !this.engine.result; i++) {
      const before = this.engine.ultimateActor;
      this.engine.step(TICK);
      const actor = this.engine.ultimateActor;
      if (actor != null && this.ultimate()?.actor !== actor) this.ultimate.set({ actor, afterId: this.floatId });
      if (before != null && this.ultimate()) {
        this.fieldVisuals.hold(TICK, this.ultimate()!.afterId);
        this.statusVisuals.hold(TICK, this.ultimate()!.afterId);
        this.companionVisuals.hold(TICK, before);
        for (const [id, release] of this.beamReleases) if (id !== before) release.at += TICK;
        for (const [id, until] of this.blinkUntil) if (id !== before) this.blinkUntil.set(id, until + TICK);
      }
      this.advanceVisualTasks(TICK * 1000);
      this.fightSound.advance(TICK, this.ultimate()?.actor, this.castAt);
      this.handleEvents(this.engine.drainEvents());
      if (actor == null) {
        this.ultimate.set(null);
        if (before != null) { clearTimeout(this.cutInTimer); this.cutIn.set(null); }
      }
      // Never start another action in a speed/catch-up batch before the current presentation is painted.
      if (actor !== before || performance.now() < this.hitStopUntil) break;
    }
    this.trackMovement();
    this.simTick.update(n => n + 1);
    this.time.set(this.engine.fightTime);
    this.gameClock.set(this.engine.time);
    this.phase.set(this.engine.phase);
    this.scroll.set(this.engine.cameraX);
    this.snapshot();
    this.modeHud.set(modeStatus(this.engine));
    if (this.engine.result) {
      this.stopLoop();
      this.finishSoon();
    }
  }

  /** stage over: a short outro on the battle screen (winners swing once more, banner) before the result popup */
  readonly ending = signal(false);
  private endTimers: ReturnType<typeof setTimeout>[] = [];
  static readonly OUTRO_MS = 2400;
  private finishSoon(): void {
    // the game loop stops here: loops driven by the battle clock (buff auras, fields, motion trails) would freeze on
    // their last frame, so they go now; projectiles / one-shot FX still in flight finish on a real-time clock
    this.statusVisuals.clear();
    this.fieldVisuals.clear();
    this.motionVisuals.clear();
    this.fx.update(list => list.filter(f => f.owner == null && !f.managed));
    const step = 50;
    const pump = setInterval(() => {
      const s = this.speed();
      this.advanceVisualTasks(step * s);
      this.fightSound.advance(step * s / 1000);
      this.fightSound.flush(s, step / 1000);
      if (!this.visualTasks.length && this.fightSound.idle) clearInterval(pump);
    }, step);
    this.endTimers.push(pump);
    const win = this.engine.result === 'win';
    if (this.mode() !== 'lab') this.music.play(null, { fade: .8 });
    if (win && this.mode() !== 'lab') this.sound.preload(['victory']);
    this.ending.set(true);
    // the server hears of it right away (leaving during the outro loses nothing); only the popup waits
    this.grantRewards();
    const r = this.engine.stageResult;
    if (r) {
      const names = (ids: number[]) => this.engine.units.filter(u => isPlayerUnit(u) && ids.includes(u.heroUid ?? u.id)).map(u => u.name).join(', ') || '-';
      this.summary.set(`เคลียร์ ${r.wavesCleared}/${r.totalWaves} เวฟ · รอด: ${names(r.survivingHeroIds)} · ล้ม: ${names(r.deadHeroIds)}${r.revivedHeroIds.length ? ' · ถูกชุบ: ' + names(r.revivedHeroIds) : ''} · ดาเมจที่รับ ${r.damageTaken}`);
    }

    this.showBanner(win ? 'ชนะ!' : this.engine.result === 'timeout' ? 'หมดเวลา' : 'พ่ายแพ้…', BattleComponent.OUTRO_MS * this.speed());
    if (win) {
      // stage cleared: the survivors simply stand in idle facing forward (user 2026-12-10: no victory swings)
      const anims = { ...this.anims() };
      for (const u of this.engine.units) {
        if (!isPlayerUnit(u) || !u.alive || !u.visible) continue;
        this.facing.set(u.id, false);
        this.movingUntil.delete(u.id); // the loop stops here: a walk still flagged would run on the spot
        anims[u.id] = { anim: 'idle', key: ++this.animKey, force: true };
      }
      this.anims.set(anims);
      this.snapshot();
    }
    this.endTimers.push(setTimeout(() => this.finish(), BattleComponent.OUTRO_MS));
  }

  /** the song under a wave of this fight; dungeons and the weekly boss have none yet */
  private songOf(wave: number): Song | null { return this.mode() === 'tower' ? waveSong(this.stage(), wave) : null; }
  /** the music of a wave, with the next different song of this fight loaded ahead */
  private score(wave: number): void {
    if (this.mode() === 'lab') return;
    const song = this.songOf(wave), later = Array.from({ length: this.totalWaves() }, (_, i) => this.songOf(i)).slice(wave + 1);
    this.music.play(song, { fade: song === 'boss' ? .1 : undefined, next: this.running() ? later.find(s => s !== song) : null });
  }

  private finish(): void {
    this.ending.set(false);
    this.running.set(false);
    this.result.set(this.engine.result);
    // the music begins with the victory screen, not with the last foe (user 2026-12-29)
    if (this.engine.result === 'win' && this.mode() !== 'lab') this.sound.play('victory', this.cheer.signal, .2);
  }

  /** the name of this fight for the server. null = the lab, nothing to win */
  private fightId(): string | null {
    if (this.mode() === 'lab' || this.mode() === 'arena') return null;
    return this.raid ? raidFight(this.raid.id) : this.mode() === 'tower' ? towerFight(this.floor(), this.towerMode()) : this.farmId() ? farmFight(this.farmId()!) : null;
  }

  /** tower / farm runs: rewards on a win (no penalty for heroes that fell) */
  private grantRewards(): void {
    const out = outcomeOf(this.engine), fight = this.fightId();
    this.outcome.set(out);
    if (this.rival) {
      this.counting.set('wait');
      void this.arena.end(out.win, out.time).then(spoils => {
        if (this.outcome() !== out) return;
        this.arenaSpoils.set(spoils);
        this.counting.set(spoils ? null : 'refused');
      });
      return;
    }
    if (!fight) return;
    if (out.win) this.counting.set('wait');
    void this.progression.end(fight, out).then(spoils => {
      if (this.outcome() !== out) return;   // the player is somewhere else already
      this.reward.set(spoils);
      this.counting.set(out.win && !spoils ? 'refused' : null);
    });
  }

  /** result card: go to the next tower floor */
  goNext(): void {
    const n = this.nextFloor();
    if (n == null) return;
    this.router.navigate([], { queryParams: { floor: n, mode: 'tower', difficulty: this.nightmare() ? 'nightmare' : null, go: this.skippedPlacement() ? 1 : null } });
    this.selectFloorKeepMode(n);
    // came straight from the tower: the next floor starts straight away too
    if (this.skippedPlacement()) this.enter();
  }

  /** where "back" goes: the tower, or this dungeon's own menu */
  readonly backLink = computed(() => {
    if (this.raid) return ['/regulus'];
    const f = this.farmId();
    if (this.mode() === 'arena') return ['/arena'];
    const t = f ? DUNGEON_TYPES.find(x => x.pool === FARM_BY_ID[f].dailyBonusPool) : null;
    return t ? ['/dungeons', t.id] : ['/tower'];
  });

  readonly backLabel = computed(() => (this.mode() === 'arena' ? 'กลับลานประลอง' : this.mode() === 'farm' ? 'กลับดันเจี้ยน' : 'กลับหอคอย'));
  /** back to the tower keeps the difficulty it came from */
  readonly backQuery = computed(() => (this.nightmare() ? { difficulty: 'nightmare' } : {}));
  /** result card: back to the tower / dungeon screen */
  backToTower(): void {
    this.router.navigate(this.backLink(), { queryParams: this.backQuery() });
  }

  private selectFloorKeepMode(n: number): void {
    this.floor.set(n);
    this.prepare();
  }

  /** screen position (cells) of a unit: continuous world position minus the camera */
  private screenOf(u: BattleUnit): { r: number; c: number } {
    return { r: u.y, c: u.x - this.engine.cameraX };
  }

  /** Actor art and attached effects only; screenOf remains the logical warning/grid origin. */
  private actorPose(u: BattleUnit) {
    const release=this.beamReleases.get(u.id);
    const age=release ? this.engine.time-release.at : undefined;
    const active=age!=null && age<AEGIS_BEAM_MOTION.returnUntil && u.alive && !hasFlag(u,'broken');
    const left = u.monster && this.engine.phase === BattlePhase.COMBAT
      ? u.monster.facingDirection < 0 : this.facing.get(u.id) ?? u.side === 'enemy';
    return {...guardianPose(u.sprite,active?age:undefined),left:active?release!.left:(u.actionFacing?.left??left)};
  }
  private actorScreenOf(u: BattleUnit): {r:number;c:number} {
    const p=this.screenOf(u),pose=this.actorPose(u);
    return {r:p.r,c:p.c+guardianOffsetX(u.sprite,pose.left,pose)};
  }

  private snapshot(): void {
    const e = this.engine;
    this.fieldVisuals.advance(e.time);
    // The shaft follows recoil while its far end stays on the board edge.
    this.fx.update(list=>list.map(f=>{
      const d=FX[f.name],u=f.follow!=null?e.units.find(u=>u.id===f.follow):undefined;
      if (!u || !d) return f;
      if (d.followFacing) {
        const flip = this.actorPose(u).left;
        if (flip !== f.flip) f = { ...f, flip };
      }
      return d.toBoardEdge ? {...f,stretch:edgeBeamStretch(d,this.actorScreenOf(u).c,!!f.flip,f.offset??[0,0])}:f;
    }));
    const fieldPositions = this.fieldVisuals.positions(e.cameraX);
    if (fieldPositions.size) this.fx.update(l => l.map(f => fieldPositions.has(f.id) ? { ...f, ...fieldPositions.get(f.id)! } : f));
    this.specialCharge.set(e.specialCharge);
    this.specialReady.set(this.running() && !this.rival && e.canUseSpecial());
    const byId = new Map(e.units.map(u => [u.id, u]));
    if (!this.ending() && !this.result()) this.statusVisuals.sync(e.units.filter(u => u.alive && u.visible).flatMap(u => u.buffs.filter(b => b.remaining > 0).map(b => ({
      target: u.id, source: b.sourceId, status: b.def.id, sprite: SHEETS[u.sprite ?? '']?.statusFx?.[b.def.id] ? u.sprite : byId.get(b.sourceId)?.sprite, at: this.actorScreenOf(u),
    }))), e.time);
    this.companionVisuals.sync(e.units.filter(u => u.visible || !u.alive).map(u => ({ id: u.id, sprite: u.sprite,
      alive: u.alive && u.visible })), e.time);
    const combat = e.phase === BattlePhase.COMBAT;
    for (const u of e.units) {
      if (this.ultimate() && u.id !== this.ultimate()!.actor) continue;
      const t = u.targetId != null ? byId.get(u.targetId) : undefined;
      const dx = u.x - (this.lastFacingX.get(u.id) ?? u.x);
      this.lastFacingX.set(u.id, u.x);
      // transitions: face where you walk (heroes default forward) · combat: face the target
      if (u.actionFacing) this.facing.set(u.id, u.actionFacing.left);
      else if (combat && u.monster) this.facing.set(u.id, u.monster.facingDirection < 0);
      else if (!combat && Math.abs(dx) > 1e-3) this.facing.set(u.id, dx < 0);
      else if (!combat && isPlayerUnit(u) && u.life === 'ALIVE' && e.phase !== BattlePhase.REGROUPING) this.facing.set(u.id, false);
      else if (t && t.pos.c !== u.pos.c) this.facing.set(u.id, t.pos.c < u.pos.c);
      else if (!this.facing.has(u.id)) this.facing.set(u.id, u.side === 'enemy');
    }
    const dbg = this.debug() ? e.flow.debugInfo() : null;
    const chosen = this.selectedId();
    if (this.raid && chosen != null && !byId.get(chosen)?.targetable) this.selectedId.set(null);
    const focus = e.focusTargetId != null ? byId.get(e.focusTargetId) : undefined;
    this.focusSafe.set(!focus || e.units.some(h => isPlayerUnit(h) && h.alive && e.canEngage(h, focus)));
    this.stageDebug.set(dbg);
    this.worldDebug.set(this.debug() ? this.buildWorldDebug() : null);
    const returning=e.units.filter(u=>this.actorPose(u).walking);
    const returned=e.units.filter(u=>{const r=this.beamReleases.get(u.id),a=this.anims()[u.id];return r&&e.time-r.at>=AEGIS_BEAM_MOTION.returnUntil&&a?.anim==='walk'&&a.key===r.at;});
    if (returning.length || returned.length) this.anims.update(anims=>{
      const next={...anims};
      for (const u of returning) next[u.id]={anim:'walk',key:this.beamReleases.get(u.id)!.at};
      for (const u of returned) next[u.id]={anim:'idle',key:++this.animKey};
      return next;
    });
    const heroDbg = new Map(dbg?.heroes.map(h => [h.id, h.lines]) ?? []);
    this.views.set(
      // only what is physically on the battlefield: DEAD_HIDDEN heroes and old waves' corpses are not rendered
      e.units.filter(u => u.visible).map(u => {
        const pose = this.actorPose(u), at = this.screenOf(u), planted = this.planted(u);
        // written out, no `...`: a spread among this many fields is rebuilt field by field, twenty times a second for everybody on
        // the field (a megabyte a second), and the phone stops to clear it away
        return {
        id: u.id,
        side: u.side,
        name: u.name,
        echo: !!u.echo,
        cls: u.cls,
        r: at.r, c: at.c + guardianOffsetX(u.sprite, pose.left, pose),
        hpPct: (u.hp / u.maxHp) * 100,
        hp: u.hp, maxHp: u.maxHp,
        seal: this.raid && u.boss ? {
          energy: !!u.monster?.phaseIndex,
          remaining: u.targetable ? Math.max(0, 200 * u.hp / u.maxHp - (u.monster?.phaseIndex ? 0 : 100)) : 0,
        } : undefined,
        manaPct: u.maxMana > 0 ? (u.mana / u.maxMana) * 100 : 0,
        shieldPct: (u.shield / u.maxHp) * 100,
        alive: u.alive,
        reviving: u.life === 'REVIVING',
        taunt: hasStatus(u, 'taunt_guard'),
        star: u.star,
        level: u.level,
        sprite: u.sprite,
        boss: u.boss,
        flip: pose.left,
        blink: (this.blinkUntil.get(u.id) ?? 0) > this.engine.time,
        blinkFade: !this.ownFade.has(u.id),
        queued: u.ultQueued,
        focused: u.id === e.focusTargetId,
        selected: u.id === this.selectedId(),
        intent: isPlayerUnit(u) ? u.intent : undefined,
        heroId: u.heroId,
        cd1: Math.max(0, u.cd1),
        cd2: Math.max(0, u.cd2),
        cd1Max: (u.kit ?? kitOf(u.heroId, u.cls)).skill.cooldown ?? 1,
        cd2Max: (u.kit ?? kitOf(u.heroId, u.cls)).skill2.cooldown ?? 1,
        onFocus: isPlayerUnit(u) && e.focusTargetId != null && u.targetId === e.focusTargetId,
        elite: u.elite,
        rival: u.rival,
        moveSec: u.monster ? Math.min(0.6, 1 / u.moveSpeed) : undefined,
        planted,
        moving: pose.walking || (!planted && this.isMoving(u)),
        pace: this.paces.get(u.id),
        hit: this.hits.get(u.id),
        buffed: u.buffs.some(b => (b.def.modifiers.attackMultiplier ?? 1) > 1),
        icon: u.monster ? MONSTERS[u.monster.definitionId]?.animation.tokenIcon : undefined,
        mock: u.sprite ? undefined : mockVisualOf(u.monster ? MONSTERS[u.monster.definitionId]?.visual : undefined),
        bossRank: u.monster && isBossRank(MONSTERS[u.monster.definitionId]?.rank ?? 'COMMON') ? MONSTERS[u.monster.definitionId].rank : undefined,
        statuses: u.buffs.filter(b => STATUS_ICONS[b.def.id]).map(b => ({ id: b.def.id, icon: STATUS_ICONS[b.def.id], left: b.remaining })),
        untargetable: hasFlag(u, 'untargetable'),
        broken: hasFlag(u, 'broken'),
        enraged: u.buffs.some(b => b.def.id === 'guardian_enrage' || b.def.id === 'ancient_rage' || b.def.id === 'duel_enrage'),
        debug: this.debug() ? (u.monster ? this.debugLines(u, byId) : heroDbg.get(u.id)) : undefined,
        targetId: u.targetId,
        line: u.line,
        interrupter: isPlayerUnit(u) && kitInterrupts((u.kit ?? kitOf(u.heroId, u.cls)), 'ult'),
        modes: isPlayerUnit(u) ? { skill: e.skills.mode(u, 'skill'), skill2: e.skills.mode(u, 'skill2'), ult: e.skills.mode(u, 'ult') } : undefined,
        cast: u.casting && !(u.casting.def as MonsterSkillDefinition).untargetableWhileCasting
          ? {
              label: u.casting.def.label,
              name: u.casting.def.name,
              pct: (1 - u.casting.left / u.casting.def.castTime) * 100,
              left: Math.max(0, u.casting.left),
              interruptible: u.casting.def.interruptible,
              breakPct: (u.casting.def as MonsterSkillDefinition).breakRequired
                ? (u.casting.breakDamage / (u.casting.def as MonsterSkillDefinition).breakRequired!) * 100
                : undefined,
            }
          : undefined,
        };
      }),
    );
  }

  /** debug overlay text for a monster: name, state, target, HP, cooldowns, skill / cast */
  private debugLines(u: BattleUnit, byId: Map<number, BattleUnit>): string[] {
    const m = monsterSnapshot(u)!;
    const t = m.currentTargetId != null ? byId.get(m.currentTargetId) : undefined;
    const lines = [
      `${u.name} · ${m.state}`,
      `→ ${t ? t.name : '-'} · HP ${Math.ceil(u.hp)}/${u.maxHp}`,
      `atkCD ${m.attackCooldownRemaining.toFixed(1)}`,
    ];
    for (const [id, cd] of Object.entries(m.skillCooldowns)) {
      const casting = u.casting?.def.id === id;
      const tag = casting ? `CASTING ${m.castTimer.toFixed(1)}s` : m.state === 'RECOVERING' && cd > 0 && this.interrupted.has(u.id) ? `INTERRUPTED ${cd.toFixed(1)}` : cd > 0 ? `COOLDOWN ${cd.toFixed(1)}` : 'READY';
      lines.push(`${id}: ${tag}`);
    }
    if (u.buffs.length) lines.push(u.buffs.map(b => `${b.def.id} ${b.remaining.toFixed(1)}s`).join(', '));
    return lines;
  }

  /** units whose last cast was interrupted (debug label) */
  private interrupted = new Set<number>();

  /** last world x seen by the facing (movement direction outside combat) */
  private lastFacingX = new Map<number, number>();



  /** debug overlay in screen cells: anchors (both formations), neutral zone, advance target, regroup radius */
  private buildWorldDebug(): WorldDebug {
    const e = this.engine;
    const cam = e.cameraX;
    const f = e.flow;
    const anchors: WorldDebug['anchors'] = [];
    for (const [form, team] of [[f.formation, 'ally'], [f.enemyFormation, 'enemy']] as const) {
      for (const s of form.slots) {
        anchors.push({
          x: form.originPosition + s.localOffset.x - cam,
          y: s.localOffset.y,
          team,
          label: s.slotId.replace(/_\d+_\d+$/, '') + (s.activeOccupant == null ? ' ∅' : ''),
          empty: s.activeOccupant == null,
        });
      }
    }
    const origin = f.formation.originPosition;
    return {
      anchors,
      neutral: { x0: origin + SIDE_DEPTH - cam, x1: origin + ENEMY_ZONE_START - cam },
      advanceTarget: e.phase === BattlePhase.ADVANCING ? origin + SIDE_DEPTH - cam : null,
      regroupRadius: e.rules.regroupTolerance,
    };
  }

  private showBanner(text: string, ms: number): void {
    clearTimeout(this.bannerTimer);
    this.banner.set(text);
    this.bannerTimer = setTimeout(() => this.banner.set(null), ms / this.speed());
  }

  // ---------------------------------------------------------------- mock FX (independent of the skill data)

  /** screen rectangle of a skill area around a unit (approximation for telegraphs) */
  private areaRect(area: AreaPattern, center: BattleUnit, caster: BattleUnit): { r: number; c: number; w: number; h: number } {
    const p = this.screenOf(center);
    const k = area === 'ADJACENT_8' || area === 'CROSS_1' ? 1 : area === 'RADIUS_2' ? 2 : area === 'RADIUS_3' ? 3 : 0;
    if (area === 'ALL_ENEMIES' || area === 'ALL_ALLIES') {
      const team = this.engine.units.filter(u => u.alive && u.visible && u.side === center.side).map(u => this.screenOf(u));
      if (!team.length) return { r: p.r, c: p.c, w: 1, h: 1 };
      const c0 = Math.min(...team.map(q => q.c)), c1 = Math.max(...team.map(q => q.c));
      return { r: 0, c: c0 - 0.2, w: c1 - c0 + 1.4, h: 3 };
    }
    if (area === 'FRONT_ARC') {
      const q = this.screenOf(caster);
      const dir = this.facing.get(caster.id) ? -1 : 1;
      return { r: q.r - 1, c: dir > 0 ? q.c : q.c - 2, w: 3, h: 3 };
    }
    if (area === 'FRONT_BEAM_3') {
      const q = this.screenOf(caster);
      const left = caster.actionFacing?.left ?? !!this.facing.get(caster.id);
      return { r: 0, c: left ? 0 : q.c + .5, w: Math.max(0, left ? q.c + .5 : BOARD_COLS - q.c - .5), h: 3 };
    }
    if (area === 'FRONT_RECT_2X3') {
      const q=this.screenOf(caster),left=caster.actionFacing?.left??!!this.facing.get(caster.id);
      const r=Math.max(0,q.r-1);
      return {r,c:q.c+(left?-2:1),w:2,h:Math.min(3,q.r+2)-r};
    }
    if (area === 'FRONT_RECT_3X2') {
      const q = this.screenOf(caster),left = caster.actionFacing?.left ?? !!this.facing.get(caster.id);
      return { r: q.r-1,c: q.c+(left ? -3 : 1),w: 3,h: 2 };
    }
    return { r: p.r - k, c: p.c - k, w: 2 * k + 1, h: 2 * k + 1 };
  }

  private skillByName(u: BattleUnit, name: string): MonsterSkillDefinition | undefined {
    return Object.values(MONSTER_SKILLS).find(s => s.name === name || s.id === name) as MonsterSkillDefinition | undefined;
  }

  private zoneOwner = new Map<number, number[]>();

  private telegraph(src: number, skillName: string, castTime: number, dst?: number): void {
    const u = this.engine.units.find(x => x.id === src);
    const sk = u ? this.skillByName(u, skillName) : undefined;
    if (!u || !sk?.mockFx) return;
    const center = dst != null ? this.engine.units.find(x => x.id === dst) ?? u : sk.target.type === 'ALL_HEROES' ? this.engine.alive(PLAYER_TEAM)[0] ?? u : u;
    const left=u.actionFacing?.left??!!this.facing.get(u.id);
    const front=sk.effects.some(e=>e.type==='DAMAGE'&&e.center==='BODY_FRONT')?bodyFrontCell(u,left):u.pos;
    const caster={...u,pos:front,x:u.x+front.c-u.pos.c};
    const { area, color } = sk.mockFx;
    const rects = area === 'FRONT_BACK_RECT_2X3'
      ? [true, false].map(left => this.areaRect('FRONT_RECT_2X3', center, { ...caster, actionFacing: { left } }))
      : [this.areaRect(area, center, caster)];
    const zones: ZoneView[] = rects.map(rect => ({ id: ++this.floatId, ...rect, color,
      kind: 'telegraph', sec: castTime / this.speed() }));
    this.zones.update(l => [...l, ...zones]);
    this.zoneOwner.set(src, [...(this.zoneOwner.get(src) ?? []), ...zones.map(z => z.id)]);
  }

  private dropZones(src: number): void {
    const ids = new Set(this.zoneOwner.get(src) ?? []);
    if (!ids.size) return;
    this.zoneOwner.delete(src);
    this.zones.update(l => l.filter(z => !ids.has(z.id)));
  }

  private flash(src: number, skillId: string): void {
    const u = this.engine.units.find(x => x.id === src);
    const sk = u ? this.skillByName(u, skillId) : undefined;
    const rects = this.zoneOwner.get(src) ?? [];
    const last = this.zones().find(z => z.id === rects[rects.length - 1]);
    this.dropZones(src);
    if (!sk?.mockFx || sk.mockFx.flash === false || !last) return;
    const z: ZoneView = { ...last, id: ++this.floatId, kind: 'flash' };
    this.zones.update(l => [...l, z]);
    setTimeout(() => this.zones.update(l => l.filter(x => x.id !== z.id)), 500);
  }

  private flashHeroes(color: string): void {
    const hero = this.engine.alive(PLAYER_TEAM)[0];
    if (!hero) return;
    const z: ZoneView = { id: ++this.floatId, ...this.areaRect('ALL_ALLIES', hero, hero), color, kind: 'flash' };
    this.zones.update(l => [...l, z]);
    setTimeout(() => this.zones.update(l => l.filter(x => x.id !== z.id)), 500);
  }

  private handleEvents(events: BattleEvent[]): void {
    if (!events.length) return;
    const anims = { ...this.anims() };
    const floats: FloatText[] = [];
    const fx: FxView[] = [];
    const unitOf = (id: number) => this.engine.units.find(u => u.id === id)!;
    const posOf = (id: number) => this.actorScreenOf(unitOf(id));
    const set = (id: number, anim: AnimState['anim'], extra: Partial<AnimState> = {}) => (anims[id] = { anim, key: ++this.animKey, ...extra });
    /** FX layers of this skill that start on this trigger (data: FxDef.on / event / hitIndex / perHit / anchor / layer) */
    const addFx = (src: number, dst: number | undefined, kind: SkillKind, trig: FxTrigger, hits?: number[], bonus?: number[],
      from?: { x: number; y: number }, hitCell?: { r: number; c: number }) => {
      const sprite = unitOf(src).sprite;
      for (const name of fxFor(sprite, kind, trig)) {
        const def = FX[name];
        // a blink-out event carries where the unit stood: its FX stays there, not on the landing cell
        const p = from ? { r: from.y, c: from.x - this.engine.cameraX } : posOf(src);
        // Some clip events omit dst. A contact belongs to the victim, even if the caster has dashed away.
        const cast = dst == null ? this.castAim.get(src) : undefined;
        const aim = cast?.kind === kind ? cast : undefined;
        const target = dst ?? (def.groundArea || def.exceptPrimary ? aim?.id : hits?.[0] ?? aim?.id);
        // contact FX on every unit the hit damaged (capped, primary first) — or the primary only
        const at = def.at === 'target'
          ? (def.perHit ? [...new Set([...(def.hitsOnly ? [] : [target]), ...(hits ?? [])].filter((x): x is number => x != null && !(def.exceptPrimary && x === target) && !!this.engine.units.find(u => u.id === x)))].slice(0, def.perHit === 'all' ? undefined : def.perHit) : target != null ? [target] : [src])
          : [src];
        // marked-target bursts: only on the units this hit struck with a status bonus
        if (def.bonusOnly) at.splice(0, at.length, ...at.filter(id => bonus?.includes(id)));
        if (def.noBonusOnly) at.splice(0, at.length, ...at.filter(id => !bonus?.includes(id)));
        if (def.at === 'allies') {
          // team field: the centre of the caster's living formation (lanes / columns averaged), never rotated
          const team = this.engine.units.filter(u => u.side === unitOf(src).side && u.alive).map(u => posOf(u.id));
          const r = team.reduce((s, q) => s + q.r, 0) / Math.max(1, team.length);
          const c = team.reduce((s, q) => s + q.c, 0) / Math.max(1, team.length);
          fx.push({ id: ++this.floatId, r: team.length ? r : p.r, c: team.length ? c : p.c, name, angle: 0, flip: !!this.facing.get(src),
            offset: fxOffset(name), under: def.layer === 'under' });
          continue;
        }
        for (const id of at) {
          const body = this.engine.units.find(u => u.id === id);
          if (!body && !(def.groundArea && aim)) continue;
          const q = id === src || !body ? p : this.actorScreenOf(body);
          if (def.span && q === p) continue; // a tether to himself (no ally to link) draws nothing
          const casterCell = def.groundFromBodyFront ? bodyFrontCell(unitOf(src), unitOf(src).actionFacing?.left ?? !!this.facing.get(src)) : unitOf(src).pos;
          const casterLeft = unitOf(src).actionFacing?.left ?? this.facing.get(src);
          // the hit reports where its area really resolved: that wins over the cast-start aim / an earlier lock
          const landed = def.groundArea && hitCell ? groundFxCell(def, casterCell, hitCell, casterLeft) : undefined;
          const areaCell = landed ?? ((def.groundArea && this.groundLock.get(src)) || groundFxCell(def, casterCell, aim?.at ?? unitOf(id).pos, casterLeft));
          if (def.groundArea && (landed || !this.groundLock.has(src))) this.groundLock.set(src, areaCell);
          // a floor mark sits on the unit's logical lane (where the area is resolved), not on its leaning / stacked body
          const onLane = !def.groundArea && fxGround(name) && !!body && !body.footprint && !(id === src && from);
          const cell = def.groundArea
            ? { r: areaCell.r, c: areaCell.c + this.engine.formation.originPosition - this.engine.cameraX }
            : onLane ? { r: body!.pos.r, c: q.c } : q;
          const rotate = q !== p && def.orient !== 'flip';
          let angle = rotate ? (Math.atan2(q.r - p.r, q.c - p.c) * 180) / Math.PI : 0;
          // หันตามผู้ใช้ (หรือตามทิศไปหาเป้าหมาย ถ้าเป้าไม่ได้อยู่คอลัมน์เดียวกัน)
          let flip = rotate ? false : q.c !== p.c ? q.c < p.c : !!casterLeft;
          // tether (FxDef.span): from the target back to the caster, stretched to their distance
          let stretch: number | undefined;
          if (def.span && def.at === 'target' && q !== p) {
            ({ angle, stretch } = fxSpan(name, sprite, p, q, !!casterLeft));
            flip = false;
          }
          // a self effect laid along the coming shot (FxDef.aim)
          // release events carry no target: the one locked at the cast start gives the line
          const shotAt = def.aim ? target ?? this.castAim.get(src)?.id : undefined;
          if (shotAt != null && shotAt !== src && this.engine.units.some(u => u.id === shotAt)) {
            ({ angle, flip } = fxAim(name, sprite, p, posOf(shotAt)));
          }
          // wave arrival (FxDef.arrival): the copy on this unit waits until a wave from the caster reaches it
          const delayMs = def.arrival && q !== p
            ? Math.max(0, Math.hypot(q.c - p.c, q.r - p.r) - def.arrival.from) / def.arrival.speed * 1000 : undefined;
          // Impact strips take one sample of the interpolated, staggered body and stay in world space.
          // Floor effects, stretched beams and explicit departure points already have their own coordinates.
          const attached = fxAttached(name);
          const contact = !attached && !def.groundArea && !fxGround(name) && !def.span && !(id === src && from);
          fx.push({ id: ++this.floatId, r: cell.r, c: cell.c, name, angle, flip, stretch, delayMs, offset: fxOffset(name, def.at === 'self' ? sprite : undefined), under: def.layer === 'under',
            follow: attached || contact ? id : undefined, lockAfterMs: contact ? 0 : undefined });
        }
      }
    };

    const monsterFx = (src: number, clip: string | undefined, phase: 'cast' | 'activate') => {
      const u = unitOf(src);
      const sheet = SHEETS[u?.sprite ?? ''];
      const binding = sheet?.monsterFx?.[clip ?? ''];
      for (const name of binding?.[phase] ?? []) {
        const d = FX[name];
        if (!d) continue;
        const flip = this.actorPose(u).left;
        const offset = fxOffset(name, u.sprite);
        // An edge beam is horizontal and starts at the weapon tip; only its separate shaft changes length.
        const p = d.groundFromBodyFront ? this.screenOf(u) : posOf(src);
        const origin=d.groundFromBodyFront?bodyFrontCell(u,flip):u.pos;
        const at = d.groundArea ? groundFxCell(d,origin,origin,flip) : origin;
        const position = d.groundArea && !d.groundFromBodyFront
          ? { r: at.r, c: at.c + this.engine.formation.originPosition - this.engine.cameraX }
          : { r: d.centerOnLanes ? (LANES - 1) / 2 : fxGround(name) && !u.footprint ? at.r : p.r + at.r - u.pos.r, c: p.c + at.c - u.pos.c };
        const stretch = d.toBoardEdge ? edgeBeamStretch(d, position.c, flip, offset) : undefined;
        const angle = d.at === 'self' && d.orient === 'rotate'
          ? Math.atan2(-.25 - offset[1] / 100, fxWidthCells(d) * (flip ? -1 : 1)) * 180 / Math.PI - (flip ? 180 : 0) : 0;
        const durationMs = fxDuration(name);
        fx.push({ id: ++this.floatId, ...position, name, angle, flip, stretch,
          offset, under: d.layer === 'under', follow: fxAttached(name) ? src : undefined,
          owner: src, managed: true,
          // Reuse the existing game-clock track lifecycle; pause/hit-stop must not consume a short release FX.
          ...(phase === 'cast' && binding?.tracks?.[name] ? { track: binding.tracks[name] }
            : phase === 'activate' ? { track: { durationMs,
            alpha: [[0,1],[durationMs - (d.fadeOutMs ?? 0),1],[durationMs,0]] as [number,number][] } } : {}) });
      }
    };
    for (const e of events) {
      this.fightSound.hear(e, unitOf, this.speed());
      switch (e.type) {
        case 'FIELD_STARTED':
        case 'FIELD_PULSED':
        case 'FIELD_ENDED':
          this.fieldVisuals.handle(e, unitOf(e.src)?.sprite, this.engine.formation.originPosition, this.engine.time);
          break;
        case 'WAVE_STARTED':
          this.wave.set(e.wave);
          this.score(e.wave);
          if (e.wave > 0) this.showBanner(`เวฟ ${e.wave + 1}/${e.totalWaves} ศัตรูบุก!`, 1200);
          break;
        case 'special':
          this.showBanner(`⚔ ${this.engine.special.name} · ${e.total.toLocaleString()} ดาเมจ`, 1300);
          {
            const key = Date.now();
            this.specialFlash.set(key);
            setTimeout(() => this.specialFlash() === key && this.specialFlash.set(null), 700);
          }
          break;
        case 'WAVE_CLEARED':
          if (!e.final) this.showBanner(`เคลียร์เวฟ ${e.wave + 1}/${e.totalWaves}!`, 900);
          // the way to a boss is quiet, his song starts when he walks in
          if (!e.final && this.songOf(e.wave + 1) !== this.songOf(e.wave) && this.mode() !== 'lab') this.music.play(null, { fade: 1.5, next: this.songOf(e.wave + 1) });
          break;
        case 'ADVANCE_STARTED':
          fx.length = 0;
          this.motionVisuals.clear();
          this.companionVisuals.clear();
          // a clip still playing (a leap, a held swing) would slide across the run frozen in its pose: cut it, the
          // walk cycle takes over from the movement
          this.anims.update(anims => {
            const next = { ...anims };
            for (const u of this.engine.units) if (isPlayerUnit(u) && u.alive) next[u.id] = { anim: 'idle', key: ++this.animKey, force: true };
            return next;
          });
          this.fx.set([]);
          this.floats.set([]);
          this.projectiles.set([]);
          this.showBanner(`เดินหน้า… ไปเวฟ ${this.wave() + 2}/${this.totalWaves()}`, e.duration * 1000);
          break;
        case 'REGROUP_STARTED':
          fx.length = 0;
          this.motionVisuals.clear();
          this.companionVisuals.clear();
          this.fx.set([]);
          this.projectiles.set([]);
          break;
        case 'HERO_HIDDEN_AFTER_DEATH':
          this.castFx.delete(e.unit);
          break;
        case 'HERO_REVIVED':
          set(e.unit, 'idle');
          break;
        case 'attack': {
          if (this.raid && unitOf(e.src).boss) this.volley.set({ start: this.engine.fightTime, duration: RAID_WINDUP, kind: 'blade', target: e.dst });
          set(e.src, 'attack');
          const sheet = SHEETS[unitOf(e.src).sprite ?? ''];
          if (sheet?.attackFx) {
            const p = posOf(e.src);
            for (const name of sheet.attackFx) {
              if (!FX[name]) continue;
              fx.push({ id: ++this.floatId, r: p.r, c: p.c, name, angle: 0, flip: this.actorPose(unitOf(e.src)).left,
                offset: fxOffset(name, unitOf(e.src).sprite), under: FX[name].layer === 'under',
                follow: fxAttached(name) ? e.src : undefined });
            }
          }
          break;
        }
        case 'move':
          if (!unitOf(e.src)?.casting && anims[e.src]?.anim !== 'die') set(e.src, 'walk');
          break;
        case 'cast': {
          this.groundLock.delete(e.src);
          if (e.dst != null) this.castAim.set(e.src, { kind: e.kind, id: e.dst, at: { ...unitOf(e.dst).pos } });
          else this.castAim.delete(e.src);
          set(e.src, e.kind);
          const p = posOf(e.src);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.src, text: e.skill, kind: 'skill' });
          if (e.kind === 'ult' && playsHero(unitOf(e.src))) this.ultCutIn(unitOf(e.src), e.skill);
          addFx(e.src, e.dst, e.kind, { on: 'cast' });
          this.companionVisuals.handle(e.src, unitOf(e.src)?.sprite, e.kind, 'cast', this.engine.time);
          fx.push(...sequenceFx(unitOf(e.src).sprite, e.kind, e.src, e.dst, this.animKey, posOf, unitOf(e.src).actionFacing?.left ?? !!this.facing.get(e.src))
            .map(f => ({ ...f, id: ++this.floatId })));
          break;
        }
        case 'impact': {
          addFx(e.src, e.dst, e.kind, { on: 'impact', hit: e.index }, e.hits, e.bonus, undefined, e.cell);
          this.companionVisuals.handle(e.src, unitOf(e.src)?.sprite, e.kind, 'impact', this.engine.time);
          // contact feel authored on the clip (AnimDef.impact, per hit): hit-stop + shake (+ flash) — only on a real hit
          if (e.hits?.length !== 0) {
            const ip = posOf(e.dst != null && this.engine.units.some(u => u.id === e.dst) ? e.dst : e.src);
            const stop = playImpactFeel(this.boardEl()?.nativeElement, impactFeelOf(unitOf(e.src).sprite, e.kind, e.index ?? 0), { c: ip.c, r: ip.r + SCENERY_ROWS });
            if (stop) this.hitStopUntil = Math.max(this.hitStopUntil, performance.now() + stop);
          }
          break;
        }
        case 'animEvent':
          if (e.event === 'ANIMATION_END') {
            this.fx.update(list => list.filter(f => f.owner !== e.src || !!f.track));
            fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.src || !!f.track));
          }
          this.motionVisuals.handle(e.src, unitOf(e.src)?.sprite, e.kind, e.event);
          this.companionVisuals.handle(e.src, unitOf(e.src)?.sprite, e.kind, e.event, this.engine.time);
          // hero clip events (VFX_SPAWN, CHARGE_START, STRIKE_START …): the FX layers bound to them; missing FX = no-op
          if (e.kind) {
            addFx(e.src, e.dst, e.kind, { on: 'event', event: e.event, index: e.index }, undefined, undefined, e.at);
            const fp = posOf(e.dst != null && this.engine.units.some(u => u.id === e.dst) ? e.dst : e.src);
            const stop = playImpactFeel(this.boardEl()?.nativeElement, eventFeelOf(unitOf(e.src).sprite, e.kind, e.event), { c: fp.c, r: fp.r + SCENERY_ROWS });
            if (stop) this.hitStopUntil = Math.max(this.hitStopUntil, performance.now() + stop);
          }
          break;
        case 'clip':
          // one strike of a teleport chain: the named cast clip, restarted on the new spot
          set(e.src, 'cast', { castTime: 0, castClip: e.clip, force: true });
          break;
        case 'blink':
          // วาร์ป: ย้ายทันที + ค่อย ๆ ปรากฏ (ไม่ไถลข้ามสนาม)
          this.blinkUntil.set(e.src, this.engine.time + 0.3);
          // a clip that draws its own vanish / reappear (AnimDef.opacity) → no board blink-in fade on top of it
          if (animOf(unitOf(e.src).sprite, anims[e.src]?.anim ?? 'idle')?.opacity) this.ownFade.add(e.src);
          else this.ownFade.delete(e.src);
          for (const name of fxLayers(SHEETS[unitOf(e.src).sprite ?? '']?.blinkFx ?? '')) if (FX[name]) {
            const p = posOf(e.src);
            fx.push({ id: ++this.floatId, r: p.r, c: p.c, name, angle: 0, flip: !!this.facing.get(e.src), under: FX[name].layer === 'under', offset: fxOffset(name) });
          }
          break;
        case 'damage': {
          if (this.raid && unitOf(e.dst).boss && this.engine.fightTime - this.hurtAt() > .75) {
            this.hurtAt.set(this.engine.fightTime);
            this.struckSeal.set(e.dst);
          }
          // Preserve the status-owned break pose even when damage arrives before its first rendered frame.
          const breakPose = anims[e.dst]?.castClip === 'broken' && hasFlag(unitOf(e.dst), 'broken');
          if (!e.poison && e.hurt !== false && !breakPose && anims[e.dst]?.anim !== 'die') set(e.dst, 'hurt');
          // white hit flash (Pixi renderer): every real, non-poison hit
          if (e.amount > 0 && !e.poison) this.hits.set(e.dst, (this.hits.get(e.dst) ?? 0) + 1);
          const p = posOf(e.dst);
          const hitUnit = unitOf(e.dst);
          if (e.amount > 0 && !e.poison && this.engine.time - (this.guardHitAt.get(e.dst) ?? -Infinity) >= .15) {
            const name = Object.entries(SHEETS[hitUnit.sprite ?? '']?.damageFx ?? {}).find(([status]) => hasStatus(hitUnit, status))?.[1];
            if (name && FX[name]) {
              this.guardHitAt.set(e.dst, this.engine.time);
              fx.push({ id: ++this.floatId, ...p, name, angle: 0, flip: !!this.facing.get(e.dst), offset: fxOffset(name), follow: e.dst });
            }
          }
          floats.push(damageFloat({ id: ++this.floatId, ...p, unit: e.dst }, e));
          break;
        }
        case 'artifact': {
          for (const name of fxLayers(relicFxName(e.kind))) {
            fx.push({ id: ++this.floatId, ...posOf(e.dst), name, angle: 0, offset: fxOffset(name),
              under: FX[name].layer === 'under', follow: fxAttached(name) ? e.dst : undefined });
          }
          break;
        }
        case 'shield': {
          const p = posOf(e.dst);
          floats.push({ id: ++this.floatId, ...p, unit: e.dst, amount: e.amount, kind: 'shield' });
          // ตัวผู้ให้มีเอฟเฟกต์ท่าไม้ตายอยู่แล้ว ส่วนเพื่อนได้โดมโล่เล็ก
          const ward = SHEETS[unitOf(e.src).sprite ?? '']?.shieldFx;
          if (e.src !== e.dst && ward && FX[ward]) {
            fx.push({ id: ++this.floatId, ...p, name: ward, angle: 0, offset: fxOffset(ward, unitOf(e.dst).sprite),
              under: FX[ward].layer === 'under', follow: fxAttached(ward) ? e.dst : undefined });
          }
          break;
        }
        case 'cleanse': {
          const p = posOf(e.dst);
          floats.push({ id: ++this.floatId, ...p, unit: e.dst, text: 'ชำระล้าง', kind: 'cleanse' });
          break;
        }
        case 'projectile': {
          const src = unitOf(e.src);
          const name = projectileOf(src.sprite, e.kind, e.index) ?? CLASS_PROJECTILE[src.cls];
          if (name === 'so-bolt') this.sound.play('solar-bolt', this.solarAudio.signal);
          if (!name || !FX[name]) break;
          const p = posOf(e.src), q = posOf(e.dst);
          const board = this.battleBoard();
          const origin = board?.drawnCell(e.src) ?? { x: p.c, y: p.r + SCENERY_ROWS };
          const to = board?.drawnCell(e.dst) ?? { x: q.c, y: q.r + SCENERY_ROWS };
          // ตกจากฟ้า: เริ่มเหนือเป้า 3 ช่อง เยื้องมาทางฝั่งผู้ยิง
          const dir = isPlayerUnit(src) ? -1 : 1;
          const from = e.sky ? { x: to.x + dir * 1.2, y: to.y - 3.2 }
            : projectileOrigin(name, origin, to.x, (src.actionFacing?.left ?? this.facing.get(src.id) ?? dir > 0) ? -1 : 1);
          // piercing blade: keeps flying past the target at the same speed (visual only — damage already timed)
          let end = to, flight = e.flight * 1000;
          const over = FX[name].overshoot;
          if (over && !e.sky) {
            const len = Math.hypot(to.x - from.x, to.y - from.y) || 1;
            end = { x: to.x + ((to.x - from.x) / len) * over, y: to.y + ((to.y - from.y) / len) * over };
            flight *= (len + over) / len;
          }
          const pv: ProjectileView = { id: ++this.floatId, name, from, to: end, flight };
          this.projectiles.update(l => [...l, pv]);
          this.laterVisual(projectileLife(pv.flight, 1), pv.id, () => this.projectiles.update(l => l.filter(x => x.id !== pv.id)));
          const hit = FX[name].hitFx;
          if (hit && FX[hit]) {
            this.laterVisual(pv.flight, pv.id, () => {
              const f: FxView = { id: ++this.floatId, r: to.y - SCENERY_ROWS, c: to.x, name: hit, angle: 0 };
              this.fx.update(l => [...l, f]);
              this.laterVisual(fxDuration(hit, 1) + 50, f.id, () => this.fx.update(l => l.filter(x => x.id !== f.id)));
            });
          }
          break;
        }
        case 'revive': {
          const p = posOf(e.dst);
          // a self-revival (HeroKit.emergencyRevive): its revival FX where it stands (+ a `revive` cast clip if the sheet has one)
          if (e.src === e.dst && SHEETS[unitOf(e.dst).sprite ?? '']?.casts?.['revive']) {
            set(e.dst, 'cast', { castTime: 0, castClip: 'revive', force: true });
          } else set(e.dst, 'idle');
          if (e.src === e.dst) for (const name of selfReviveFx(unitOf(e.dst).sprite))
            fx.push({ id: ++this.floatId, r: p.r, c: p.c, name, angle: 0, offset: fxOffset(name),
              under: FX[name].layer === 'under', follow: fxAttached(name) ? e.dst : undefined });
          floats.push({ id: ++this.floatId, ...p, unit: e.dst, amount: e.amount, kind: 'revive' });
          break;
        }
        case 'heal': {
          const p = posOf(e.dst);
          floats.push({ id: ++this.floatId, ...p, unit: e.dst, amount: e.amount, kind: 'heal' });
          // เอฟเฟกต์ฮีลของผู้รักษา (ถ้าแผ่นกำหนดไว้)
          const hf = e.src != null ? SHEETS[unitOf(e.src).sprite ?? '']?.healFx : undefined;
          if (hf && FX[hf]) fx.push({ id: ++this.floatId, r: p.r, c: p.c, name: hf, angle: 0 });
          break;
        }
        case 'focus':
          this.focusId.set(e.dst);
          if (e.dst == null && e.reason === 'dead') this.showBanner('🎯 เป้าโฟกัสล้มแล้ว — ทีมกลับไปใช้ AI ปกติ', 1400);
          break;
        case 'breakGauge': {
          const p = posOf(e.dst);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.dst, text: `BREAK ${e.value}/${e.max}`, kind: 'break' });
          break;
        }
        case 'broken': {
          if (this.raid && unitOf(e.dst).boss) this.volley.set(null);
          if (e.skill === 'solar_eclipse') {
            this.solarAudio.abort();
            this.solarAudio = new AbortController();
            this.sound.play('solar-break', this.solarAudio.signal);
          }
          this.fx.update(list => list.filter(f => f.owner !== e.dst));
          fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.dst));
          const p = posOf(e.dst);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.dst, text: 'BREAK!!', kind: 'break' });
          this.dropZones(e.dst);
          const exposed=unitOf(e.dst).buffs.find(b=>b.def.flags?.includes('broken'));
          this.showBanner(`💥 BREAK! ${exposed?.def.name??'บอสเสียหลัก'} ${Math.ceil(exposed?.remaining??3)} วิ — รับดาเมจ +${Math.round(((exposed?.def.modifiers.damageTakenMultiplier??1.25)-1)*100)}%`,1600);
          const sh = SHEETS[unitOf(e.dst).sprite ?? ''];
          if (sh?.casts?.['broken']) set(e.dst, 'cast', { castTime: 0, castClip: 'broken', force: true });
          else set(e.dst, 'hurt', { force: true });
          break;
        }
        case 'bossPhase':
          if (this.raid) { this.phaseAt.set(this.engine.fightTime); this.volley.set(null); }
          this.bossPhase.set(e.label);
          this.dropZones(e.src);
          this.showBanner(`⚠ ${unitOf(e.src).name}: ${e.label}`, 1800);
          break;
        case 'sealBroken':
          this.showBanner('🔓 ผนึกแตก! โจมตีบอสได้แล้ว', 1400);
          break;
        case 'pulse': {
          const p = posOf(e.src);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.src, text: e.name, kind: 'skill' });
          this.flashHeroes('#6b2bd6');
          break;
        }
        case 'castStart': {
          this.telegraph(e.src, e.skill, e.castTime, e.dst);
          const sk = this.skillByName(unitOf(e.src), e.skill);
          if (this.raid && unitOf(e.src).boss && sk) {
            this.volley.set({ start: this.engine.fightTime, duration: e.castTime, target: e.dst,
              kind: e.barrage ? 'barrage' : sk.id === 'treasury_rain' ? 'rain' : 'lance', barrage: e.barrage });
          }
          if (sk?.id === 'solar_seals') this.sound.play('solar-charge', this.solarAudio.signal);
          if (sk?.id === 'solar_sweep') this.sound.play('solar-focus', this.solarAudio.signal);
          if (sk?.id === 'solar_eclipse') this.sound.play('solar-eclipse', this.solarAudio.signal);
          monsterFx(e.src, sk?.clip, 'cast');
          // monster cast clip (e.g. Alpha Howl): frames stretched over the cast time; sheets without one fall back
          if (e.hidden && !sk?.clip) set(e.src, 'idle');
          else if (SHEETS[unitOf(e.src).sprite ?? '']?.anims.cast) {
            set(e.src, 'cast', { castTime: e.castTime, castClip: sk?.clip });
          }
          const p = posOf(e.src);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.src, text: e.skill, kind: 'skill' });
          break;
        }
        case 'fx': {
          // cast FX (e.g. Alpha Howl) — started by the engine so its activation frame lands on SKILL_ACTIVATE
          const p = posOf(e.src);
          const layers = fxLayers(e.name).map((name): FxView => ({ id: ++this.floatId, r: p.r, c: p.c, name, angle: 0, flip: !!this.facing.get(e.src),
            under: FX[name]?.layer === 'under', offset: fxOffset(name) }));
          this.castFx.set(e.src, layers.map(f => f.id));
          fx.push(...layers);
          break;
        }
        case 'fxStop': {
          const ids = this.castFx.get(e.src);
          if (ids) this.fx.update(l => l.filter(x => !ids.includes(x.id)));
          this.castFx.delete(e.src);
          break;
        }
        case 'groundWave': {
          const p = posOf(e.src), durationMs = e.duration * 1000;
          for (const name of fxLayers(e.fx)) fx.push({ id: ++this.floatId, r: p.r, c: p.c, name, angle: 0, flip: e.left,
            owner: e.src, managed: true, retainOnActivate: true, under: !FX[e.fx].pair || FX[name].layer === 'under', offset: fxOffset(name),
            track: { durationMs, alpha: [[0,1],[durationMs-80,1],[durationMs,0]],
              motion: [[0,0,0],[durationMs,e.speed*e.duration*100,0]] } });
          break;
        }
        case 'monsterGround': {
          // The event covers the whole salvo. Never stack one sound per target.
          if (e.cells.length) {
            if (e.fx === 'so12-seal-front') this.sound.play('solar-mark', this.solarAudio.signal);
            if (e.fx === 'so12-noon-front') this.sound.play('solar-seal', this.solarAudio.signal);
            if (e.fx === 'so12-sentence-front') this.sound.play('solar-judgement', this.solarAudio.signal);
          }
          if(!FX[e.fx])break;
          if (e.replace) {
            this.fx.update(list => list.filter(f => f.owner !== e.src));
            fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.src));
          }
          for(const cell of e.cells) for(const name of fxLayers(e.fx)){
            const d=FX[name];
            const duration=e.durationMs??fxDuration(e.fx),target=e.followTarget!=null?posOf(e.followTarget):null;
            const c = target?.c ?? cell.c + this.engine.formation.originPosition - this.engine.cameraX;
            const offset = fxOffset(name, unitOf(e.src).sprite);
            fx.push({id:++this.floatId,r:target?.r??cell.r,c,name,angle:0,follow:e.followTarget,
              offset, stretch: d.toBoardEdge ? edgeBeamStretch(d, c, !!e.flip, offset) : undefined,
              under:d.layer==='under',owner:e.src,managed:true,flip:e.flip,loop:e.loop,retainOnActivate:e.retainOnActivate,
              track:{durationMs:duration,alpha:[[0,1],[Math.max(0,duration-90),1],[duration,0]]}});
          }
          break;
        }
        case 'monsterBeam': {
          if (e.fx === 'so12-rod') this.sound.play('solar-beam', this.solarAudio.signal);
          const u=unitOf(e.src),p=posOf(e.src),left=u.actionFacing?.left??true;
          const offset=fxOffset(e.fx,u.sprite);
          const x=p.c+.5+offset[0]/100*(left?-1:1),y=p.r+.5+offset[1]/100;
          // Aim through this lane, extending beyond the visible edge. Emitter and shaft share one origin.
          const tx=left?-1.5:17.5,ty=e.lane+.2;
          const angle=Math.atan2(ty-y,tx-x)*180/Math.PI;
          const duration=e.durationMs,track={durationMs:duration,alpha:[[0,0],[70,1],[440,1],[duration,0]] as [number,number][]};
          fx.push({id:++this.floatId,r:y-.5,c:x-.5,name:e.fx,angle,flip:false,offset:[0,0],
            stretch:Math.hypot(tx-x,ty-y)/fxWidthCells(FX[e.fx]),owner:e.src,managed:true,track});
          fx.push({id:++this.floatId,r:y-.5,c:x-.5,name:e.emitterFx,angle,flip:false,offset:[0,0],owner:e.src,managed:true,track});
          for (const name of e.groundFx ? fxLayers(e.groundFx) : []) {
            const d = FX[name], at = fxOffset(name, u.sprite), durationMs = fxDuration(name);
            fx.push({ id: ++this.floatId, r: e.lane, c: p.c, name, angle: 0, flip: left, offset: at, under: d.layer === 'under', owner: e.src, managed: true,
              stretch: d.toBoardEdge ? edgeBeamStretch(d, p.c, left, at) : undefined, track: { durationMs, alpha: [[0,1],[durationMs,1]] } });
          }
          break;
        }
        case 'skillActivated': {
          const caster = unitOf(e.src);
          const skill = this.skillByName(caster, e.skill);
          if (this.raid && caster.boss) {
            this.volley.update(v => v && { ...v, hits: e.targets, duration: this.engine.fightTime - v.start });
          }
          const lance = caster.sprite === 'enemy-aegis-sentinel.png' && skill?.clip === 'lance';
          if (lance) this.beamReleases.set(e.src, { at: this.engine.time, left: this.actorPose(caster).left });
          this.fx.update(list => list.filter(f => f.owner !== e.src || f.retainOnActivate));
          fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.src || f.retainOnActivate));
          // Start the grounded pose on the impact tick, even if the visual clock is a frame behind.
          const judgement = caster.sprite === 'enemy-aegis-sentinel.png' && skill?.clip === 'judgement';
          if (skill?.leapTravel || judgement) set(e.src, 'cast', { castTime: 0, castClip: skill.clip, force: true });
          if (lance) set(e.src, 'cast', { castTime: 0, castClip: 'lance_firing', force: true });
          monsterFx(e.src, skill?.clip, 'activate');
          this.flash(e.src, e.skill);
          // sprite FX on every unit the skill landed on (Starfall, Devour, Arcane Seal …)
          const hitFx = skill?.hitFx;
          if (hitFx && FX[hitFx]) {
            for (const id of e.targets) {
              const q = posOf(id);
              for (const name of fxLayers(hitFx))
                fx.push({ id: ++this.floatId, r: q.r, c: q.c, name, angle: 0, flip: !!this.facing.get(e.src), under: FX[name].layer === 'under' });
            }
          }
          const p = posOf(e.src);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.src, text: e.name + '!', kind: 'skill' });
          this.castFx.delete(e.src);
          this.interrupted.delete(e.src);
          break;
        }
        case 'buff': {
          if(unitOf(e.dst).buffs.some(b=>b.def.id===e.buff && b.def.flags?.includes('broken')) && SHEETS[unitOf(e.dst).sprite??'']?.casts?.['broken'])
            set(e.dst,'cast',{castTime:0,castClip:'broken',force:true});
          const p = posOf(e.dst);
          const name = appliedStatusFx(unitOf(e.src).sprite, e.buff);
          if (name) fx.push({ id: ++this.floatId, r: p.r, c: p.c, name, angle: 0,
            offset: fxOffset(name), under: FX[name].layer === 'under', follow: fxAttached(name) ? e.dst : undefined });
          const text = e.buff === 'alpha_howl_buff' ? (e.refreshed ? 'ATK↑ ต่อเวลา' : 'ATK +25%') : e.refreshed ? '' : e.name;
          if (text) floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.dst, text, kind: 'buff' });
          break;
        }
        case 'retaliateStart': {
          // Blood Reprisal: the burst (Crimson Spike Eruption) starts on the threshold hit; damage lands at its peak
          const name = retaliateFx(unitOf(e.src).sprite, e.status);
          const p = posOf(e.src);
          if (name) for (const layer of fxLayers(name)) fx.push({ id: ++this.floatId, r: p.r, c: p.c, name: layer, angle: 0, offset: fxOffset(layer),
            under: FX[layer].layer === 'under', follow: fxAttached(layer) ? e.src : undefined });
          break;
        }
        case 'retaliate': {
          // Blood Reprisal peak: label the eruption on the holder
          const p = posOf(e.src);
          floats.push({ id: ++this.floatId, ...p, unit: e.src, text: 'โลหิตตอบแทน', kind: 'skill' });
          break;
        }
        case 'miss': {
          const p = posOf(e.src);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.src, text: 'MISS', kind: 'miss' });
          break;
        }
        case 'interrupt': {
          if (this.raid && unitOf(e.dst).boss) this.volley.set(null);
          this.fx.update(list => list.filter(f => f.owner !== e.dst));
          fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.dst));
          this.dropZones(e.dst);
          this.interrupted.add(e.dst);
          const p = posOf(e.dst);
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.dst, text: 'INTERRUPTED!', kind: 'interrupt' });
          set(e.dst, 'hurt', { force: true });
          break;
        }
        case 'immune': {
          const p = posOf(e.dst);
          const casting = unitOf(e.dst).casting?.def.name === e.skill;
          floats.push({ id: ++this.floatId, r: p.r, c: p.c, unit: e.dst, text: casting ? 'UNINTERRUPTIBLE' : `IMMUNE ${e.skill}`, kind: 'immune' });
          break;
        }
        case 'castCancel':
          if (this.raid && unitOf(e.src).boss) this.volley.set(null);
          this.fx.update(list => list.filter(f => f.owner !== e.src));
          fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.src));
          this.dropZones(e.src);
          break;
        case 'death': {
          if (unitOf(e.dst).sprite === 'enemy-solar-oculus.png') this.solarAudio.abort();
          const name = SHEETS[unitOf(e.dst).sprite ?? '']?.deathFx;
          if (name && FX[name]) fx.push({ id: ++this.floatId, ...posOf(e.dst), name, angle: 0,
            offset: fxOffset(name, unitOf(e.dst).sprite), flip: !!this.facing.get(e.dst) });
          this.fx.update(list => list.filter(f => f.owner !== e.dst));
          fx.splice(0, fx.length, ...fx.filter(f => f.owner !== e.dst));
          this.dropZones(e.dst);
          set(e.dst, 'die');
          break;
        }
      }
    }
    this.anims.set(anims);
    for (const f of fx) {
      this.fx.update(list => [...list, f]);
      if (f.owner == null) this.laterVisual(fxDuration(f.name, 1) + (f.delayMs ?? 0) + 50, f.id, () => this.fx.update(list => list.filter(x => x.id !== f.id)));
    }
    const shown = floats.filter(f => floatShown(f, settings().numbers));
    if (shown.length) {
      this.floats.update(f => [...f, ...shown].slice(-40));
      const ids = new Set(shown.map(f => f.id));
      this.laterVisual(900, Math.max(...ids), () => this.floats.update(f => f.filter(x => !ids.has(x.id))));
    }
  }

  // ---------------------------------------------------------------- Phantom Slash (crimson) pause / victory / defeat — design 2026-11-30
  /** the 1440×900 composition scaled to fit the window */
  readonly slashScale = computed(() => Math.min(this.viewport().width / 1440, this.viewport().height / 900));
  readonly rarityName = RARITY_NAME;
  readonly portraitOf = (heroId: string | undefined) => { const picture = cardFace(heroId); return picture ? '/' + picture : ''; };
  readonly clockText = (sec: number) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;
  readonly slashTag = computed(() => (this.mode() === 'arena' ? 'ARENA' : this.mode() === 'farm' ? 'DUNGEON' : `${this.nightmare() ? 'NIGHTMARE ' : ''}FLOOR ${this.floor()}`));
  readonly rewardLabel = computed(() => {
    const b = this.reward()?.breakdown;
    if (!b) return '';
    return b.kind === 'DAILY_BONUS' ? 'โบนัสรายวัน ×' + b.multiplier : b.kind === 'REPEAT' ? 'รอบซ้ำ ×' + b.multiplier
      : b.kind === 'TOWER_FIRST' || b.kind === 'NIGHTMARE_FIRST' ? 'ครั้งแรก' : 'เคลียร์ซ้ำ';
  });
  /** the mode's own score line (kills / carriers / strikes / enrage) */
  readonly modeFact = computed(() => {
    const m = this.outcome()?.mode;
    if (!m) return '';
    switch (m.kind) {
      case 'SURVIVAL': return `ฆ่า ${m.kills} ตัว`;
      case 'TREASURE': return `จับก็อบลินขนสมบัติ ${m.carriersKilled}/${m.carriersTotal}`;
      case 'CHALLENGE': return m.maxStrikes ? `ร่ายสำเร็จ ${m.strikes}/${m.maxStrikes}` : '';
      case 'BOSS_DUEL': return m.enraged ? 'บอสคลั่งแล้ว' : 'ล้มก่อนบอสคลั่ง';
      default: return '';
    }
  });
}
