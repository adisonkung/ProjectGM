import { AccountService } from '../../core/services/account.service';
import { Component, computed, effect, ElementRef, HostListener, inject, NgZone, OnDestroy, OnInit, signal, untracked, viewChild } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { BUILDING_BY_ID, ISLAND_BUILDINGS, PLOT_BY_ID } from '../../core/data/island-layout';
import { ISLAND_THEMES, themeOf } from '../../core/data/island-themes';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_NAME } from '../../core/data/classes';
import { STAGES } from '../../core/data/stages';
import { IslandBuildingState, IslandEvent, IslandThemeDefinition } from '../../core/models/island';
import { actionUnlockFloor, islandStageName, unlockFloorOf } from '../../core/rules/island';
import { EXP, GOLD, isStation, STATION_BY_ID, STATION_CAP_HOURS, STATION_DEFS, STATION_SLOTS, stationOfHero, stationRate, stationView, StationView, suits } from '../../core/rules/stations';
import { itemNameTh } from '../../core/rules/bag';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { DungeonRewardIconComponent } from '../dungeons/dungeon-reward-icon.component';
import { CITY_SPOTS, CLASSIC_SPOTS, StationHero, StationSim } from '../../island/station-sim';
import { IslandService } from '../../core/services/island.service';
import { RosterService } from '../../core/services/roster.service';
import { SaveService } from '../../core/services/save.service';
import { IslandHeroView } from '../../island/island-hero.component';
import { IslandSceneComponent } from '../../island/island-scene.component';
import { SkyCityComponent } from '../../island/sky-city.component';
import { SKY_PLOTS } from '../../core/data/sky-city';
import { HeroPortraitComponent } from '../../shared/hero-portrait.component';
import { HeroStarsComponent } from '../../shared/hero-stars.component';
import { IconComponent } from '../../shared/icon.component';
import { CitadelFrameComponent } from '../../shared/citadel-frame.component';
import { CitadelIconComponent } from '../../shared/citadel-icon.component';
import { heroArt } from '../../core/data/hero-art';
import { A11yModule } from '@angular/cdk/a11y';
import { TowerOrnamentComponent } from '../tower/tower-ornament.component';
import { IslandDetailArtComponent } from './island-detail-art.component';

/** state a building showed before an event (pending events are revealed on screen one at a time) */
function priorState(ev: IslandEvent): IslandBuildingState {
  const def = BUILDING_BY_ID[ev.buildingId!];
  if (ev.type === 'BUILDING_UNLOCKED' || ev.type === 'STRUCTURE_REVEALED') return { buildingId: def.id, isUnlocked: false, progressionLevel: 0, visualStage: 0 };
  const prev = [...def.visualStages].filter(s => s.stage < ev.stage).pop() ?? def.visualStages[0];
  return { buildingId: def.id, isUnlocked: true, progressionLevel: prev.level, visualStage: prev.stage };
}
function stateAt(ev: IslandEvent): IslandBuildingState {
  const def = BUILDING_BY_ID[ev.buildingId!];
  const s = def.visualStages.find(x => x.stage === ev.stage) ?? def.visualStages[0];
  return { buildingId: def.id, isUnlocked: true, progressionLevel: s.level, visualStage: s.stage };
}

const EVENT_TITLE: Record<IslandEvent['type'], string> = {
  BUILDING_UNLOCKED: 'สิ่งก่อสร้างใหม่!', BUILDING_UPGRADED: 'สิ่งก่อสร้างพัฒนาขึ้น', TOWER_STAGE: 'หอคอยเปลี่ยนแปลง',
  STRUCTURE_REVEALED: 'สิ่งปริศนาปรากฏ', ISLAND_STAGE: 'เกาะของคุณเติบโต',
};

/**
 * Home Island (Patch 1 main lobby): the island itself is the menu — tap buildings / heroes.
 * Runtime only: hero roaming sim + event playback. Persistent state lives in PlayerIsland (IslandService).
 */
@Component({
  selector: 'app-island',
  imports: [HeroStarsComponent, CollectionHeaderComponent, DungeonRewardIconComponent, A11yModule, TowerOrnamentComponent, IslandDetailArtComponent, IslandSceneComponent, SkyCityComponent, HeroPortraitComponent, IconComponent, CitadelFrameComponent, CitadelIconComponent, RouterLink],
  templateUrl: './island.component.html',
  styleUrl: './island.component.scss',
  host: { '[style.--k]': 'uiScale()' },
})
export class IslandComponent implements OnInit, OnDestroy {
  private readonly save = inject(SaveService);
  readonly account = inject(AccountService);
  readonly isl = inject(IslandService);
  private readonly roster = inject(RosterService);
  private readonly router = inject(Router);
  private readonly zone = inject(NgZone);

  readonly island = this.isl.island;
  /** header / dock / station screens are authored at 1440 × 900 and shrink with the window (never grow) */
  readonly uiScale = signal(this.measureScale());
  private measureScale(): number {
    if (typeof window === 'undefined') return 1;
    return Math.max(0.5, Math.min(1, window.innerWidth / 1440, window.innerHeight / 900));
  }
  @HostListener('window:resize')
  onResize(): void { this.uiScale.set(this.measureScale()); }
  /** browser full screen for the island view (desktop / Android; iPhone Safari has no element full screen) */
  private readonly stageEl = viewChild<ElementRef<HTMLElement>>('stage');
  readonly canFullscreen = typeof document !== 'undefined' && !!document.fullscreenEnabled;
  readonly isFull = signal(false);
  toggleFullscreen(): void {
    if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
    else void this.stageEl()?.nativeElement.requestFullscreen?.().catch(() => {});
  }
  @HostListener('document:fullscreenchange')
  onFullscreenChange(): void {
    this.isFull.set(!!document.fullscreenElement);
  }
  readonly theme = computed(() => themeOf(this.island().themeId));
  /** cosmetic themes the player can switch between (visual only) */
  readonly themes = Object.values(ISLAND_THEMES);
  setTheme(id: string): void {
    this.isl.setTheme(id);
  }
  /** Sky City (default) or the classic island */
  readonly isCity = this.isl.isCity;
  readonly towerStage = computed(() => this.island().towerVisualStage);
  setMap(m: 'city' | 'classic'): void {
    this.isl.setMap(m);
  }
  readonly themeSheet = signal(false);
  readonly sheetsOpen = computed(() => !!this.selectedBuilding() || this.selectedHero() !== null || this.themeSheet());
  @HostListener('document:keydown.escape')
  onSheetEscape(): void {
    if (this.picker()) this.closePicker();
    else if (this.sheetsOpen() || this.drawer() || this.board()) this.closeSheets();
  }
  openThemes(): void {
    this.closeSheets();
    this.themeSheet.set(true);
  }
  /** picker preview: the theme's own sky + tower art */
  previewOf(t: IslandThemeDefinition): string {
    const sky = t.assets['bg.sky'];
    return sky ? `url(${sky.src})` : 'none';
  }
  towerOf(t: IslandThemeDefinition): string | null {
    return t.assets['building.tower.base.active']?.src ?? null;
  }
  readonly cleared = computed(() => this.save.state().cleared);
  readonly totalFloors = STAGES.length;
  readonly stageName = computed(() => islandStageName(this.island().islandProgressionStage));
  readonly enteringTower = signal(false);
  private entranceTimer?: ReturnType<typeof setTimeout>;
  readonly partySlots = [0, 1, 2, 3, 4];
  readonly party = computed(() => {
    const s = this.save.state();
    return s.team.flatMap(slot => {
      const h = s.heroes.find(hero => hero.uid === slot.uid);
      const t = h && HERO_BY_ID[h.templateId];
      if (!h || !t) return [];
      return [{ uid: h.uid, id: t.id, name: t.name, shortName: t.name.split(' ')[0], cls: t.cls, className: CLASS_NAME[t.cls], level: this.roster.progress(h).level,
        star: this.roster.star(h), power: this.roster.power(h), portrait: heroArt(t.id)?.portrait,
        icon: ({ tank: 'class-tank', fighter: 'class-fighter', assassin: 'class-assassin', archer: 'class-archer', mage: 'class-mage', healer: 'class-healer' })[t.cls] }];
    });
  });
  readonly partyPower = computed(() => this.party().reduce((sum, h) => sum + h.power, 0).toLocaleString('en-US'));
  readonly nextStage = computed(() => STAGES.find(stage => stage.floor === this.nextFloor()));

  // ---------------------------------------------------------------- progression events (one at a time)
  readonly events = computed(() => this.island().pendingEvents);
  readonly current = computed(() => this.events()[0] ?? null);
  /** 'focus' = camera moving, old look · 'reveal' = new look + FX + banner */
  readonly phase = signal<'focus' | 'reveal'>('focus');
  private eventTimer?: ReturnType<typeof setTimeout>;
  readonly eventTitle = (e: IslandEvent) => EVENT_TITLE[e.type];
  readonly eventText = (e: IslandEvent) => {
    if (e.type === 'ISLAND_STAGE') return `เกาะเข้าสู่ขั้น "${islandStageName(e.stage)}"`;
    const def = BUILDING_BY_ID[e.buildingId!];
    const label = def.visualStages.find(s => s.stage === e.stage)?.label ?? def.name;
    return e.type === 'BUILDING_UNLOCKED' ? `${def.name} เปิดใช้งานแล้ว` : e.type === 'STRUCTURE_REVEALED' ? `${label} — ${def.description}` : label;
  };

  /** building looks as the player should currently see them (pending events hold their building back) */
  readonly display = computed<Record<string, IslandBuildingState>>(() => {
    const out = { ...this.island().buildingProgression };
    const evs = this.events();
    const held = new Set<string>();
    evs.forEach((ev, i) => {
      if (!ev.buildingId || held.has(ev.buildingId)) return;
      held.add(ev.buildingId);
      out[ev.buildingId] = i === 0 && this.phase() === 'reveal' ? stateAt(ev) : priorState(ev);
    });
    // once the first event is revealed, later events of other buildings still hold theirs
    return out;
  });
  readonly focus = computed(() => {
    if (this.enteringTower()) return SKY_PLOTS['tower'].focus;
    const ev = this.current();
    if (!ev?.buildingId) return null;
    if (this.isCity()) return SKY_PLOTS[ev.buildingId]?.focus ?? null;
    const p = PLOT_BY_ID[BUILDING_BY_ID[ev.buildingId].plotId];
    return { x: p.position.x, y: p.position.y - p.buildingBounds.h / 2 };
  });
  readonly fxBuilding = computed(() => (this.phase() === 'reveal' ? this.current()?.buildingId ?? null : null));

  // ---------------------------------------------------------------- heroes
  readonly mainUid = this.isl.mainHeroUid;
  readonly heroViews = signal<IslandHeroView[]>([]);
  private sim: StationSim | null = null;
  private raf = 0;
  private last = 0;
  private acc = 0;
  private cycle = 0;

  // ---------------------------------------------------------------- sheets
  readonly selectedBuilding = signal<string | null>(null);
  readonly selectedHero = signal<number | null>(null);
  readonly buildingSheet = computed(() => {
    const id = this.selectedBuilding();
    if (!id) return null;
    const def = BUILDING_BY_ID[id];
    const st = this.display()[id];
    const stage = def.visualStages.find(s => s.stage === st.visualStage) ?? def.visualStages[0];
    const next = def.visualStages.find(s => s.stage > st.visualStage);
    const cleared = this.cleared();
    // the island is the hub: a feature opens on its own floor, even while the building is still a ruin
    const actions = def.actions.map(a => ({ ...a, floor: actionUnlockFloor(def, a), open: cleared >= actionUnlockFloor(def, a) }));
    return { def, st, stageLabel: stage.label, unlockFloor: unlockFloorOf(def), next, actions, anyOpen: actions.some(a => a.open) };
  });
  readonly heroSheet = computed(() => {
    const uid = this.selectedHero();
    const h = this.save.state().heroes.find(x => x.uid === uid);
    if (!h) return null;
    const t = HERO_BY_ID[h.templateId];
    return { h, t, cls: CLASS_NAME[t.cls], power: this.roster.power(h), isMain: this.mainUid() === h.uid,
      level: this.roster.progress(h).level, star: this.roster.star(h), art: heroArt(t.id), skills: this.roster.skills(h),
      station: stationOfHero({ ...this.save.state(), island: this.island() }, h.uid) };
  });

  // ---------------------------------------------------------------- HUD
  readonly nextGoal = computed(() => {
    const c = this.cleared();
    return ISLAND_BUILDINGS.filter(b => unlockFloorOf(b) > c).sort((a, b) => unlockFloorOf(a) - unlockFloorOf(b))[0] ?? null;
  });
  readonly unlockFloorOf = unlockFloorOf;
  /** ruins whose feature already opened (e.g. Training I at F0 while the training yard is rebuilt at F3) */
  readonly usableRuins = computed(() => {
    const c = this.cleared(), d = this.display();
    return ISLAND_BUILDINGS.filter(b => !b.future && !d[b.id]?.isUnlocked && b.actions.some(a => c >= actionUnlockFloor(b, a))).map(b => b.id);
  });
  readonly nextFloor = computed(() => Math.min(this.cleared() + 1, this.totalFloors));
  readonly readyCount = computed(() => this.save.state().heroes.filter(h => {
    const p = this.roster.progress(h);
    return p.state === 'BREAKTHROUGH_READY' || this.roster.skills(h).some(v => v.next && !v.blocked);
  }).length);
  readonly buildingTotal = ISLAND_BUILDINGS.length - 1;
  readonly builtCount = computed(() => Object.values(this.display()).filter(b => b.isUnlocked && b.buildingId !== 'tower').length);

  constructor() {
    // new event on top of the queue → focus first, reveal shortly after
    effect(() => {
      const ev = this.current();
      untracked(() => {
        clearTimeout(this.eventTimer);
        this.phase.set('focus');
        if (ev) this.eventTimer = setTimeout(() => this.phase.set('reveal'), ev.buildingId ? 750 : 50);
      });
    });
    // island heroes = the stationed heroes only, each by its own building (rebuilt when a line-up changes)
    effect(() => {
      const crew = this.crewKey();
      this.isCity();
      untracked(() => this.buildSim(crew));
    });
    // produce ticks on screen
    effect(onCleanup => {
      const id = setInterval(() => this.clock.set(Date.now()), 5000);
      onCleanup(() => clearInterval(id));
    });
    effect(() => {
      const unlocked = Object.values(this.display()).filter(b => b.isUnlocked).map(b => b.buildingId);
      untracked(() => this.sim?.setUnlocked(unlocked));
    });
  }

  ngOnInit(): void {
    this.isl.sync();
    this.zone.runOutsideAngular(() => (this.raf = requestAnimationFrame(t => this.frame(t))));
  }

  ngOnDestroy(): void {
    cancelAnimationFrame(this.raf);
    clearTimeout(this.eventTimer);
    clearTimeout(this.entranceTimer);
    clearTimeout(this.toastTimer);
  }

  /** who works where, as a stable key (the sim is rebuilt only when this changes) */
  private readonly crewKey = computed(() => JSON.stringify(Object.entries(this.island().stations ?? {}).map(([id, st]) => [id, st.uids])));
  private buildSim(key: string): void {
    const heroes = this.save.state().heroes;
    const crew = (JSON.parse(key) as [string, number[]][]).flatMap(([buildingId, uids]) => uids.flatMap((uid, slot) => {
      const h = heroes.find(x => x.uid === uid);
      const t = h && HERO_BY_ID[h.templateId];
      return t ? [{ uid, templateId: t.id, cls: t.cls, buildingId, slot }] : [];
    }));
    this.sim = new StationSim(crew, this.isCity() ? CITY_SPOTS : CLASSIC_SPOTS);
    this.publish();
  }

  /** render the sim every animation frame (heroes move with a GPU transform, so 60 fps is cheap and smooth) */
  private frame(t: number): void {
    const dt = this.last ? Math.min(0.1, (t - this.last) / 1000) : 0;
    this.last = t;
    if (this.sim && dt > 0 && document.visibilityState !== 'hidden') {
      this.sim.step(dt);
      this.cycle += dt;
      this.acc += dt;
      if (this.acc >= 1 / 75) {
        this.acc = 0;
        this.publish();
      }
    }
    this.raf = requestAnimationFrame(x => this.frame(x));
  }

  private publish(): void {
    if (!this.sim) return;
    const views = (this.sim.heroes as StationHero[]).map((h, i) => ({
      uid: h.heroId, templateId: h.templateId, name: HERO_BY_ID[h.templateId]?.name ?? '', cls: h.cls,
      x: h.currentPosition.x, y: h.currentPosition.y, walking: h.walking, facingLeft: h.facingLeft, isMain: h.isMainHero,
      phase: (this.cycle * (h.walking ? 2.4 : 0.5) + i * 0.37) % 1, interacting: h.currentState === 'BUILDING_IDLE',
      // in front of its own building even when standing inside the landmark's art box (training yard, forge yard)
      ...(this.isCity() && SKY_PLOTS[h.buildingId]?.art ? { z: Math.max(10 + Math.round(h.currentPosition.y), 11 + SKY_PLOTS[h.buildingId].art!.z) } : {}),
    }));
    this.zone.run(() => this.heroViews.set(views));
  }


  // ---------------------------------------------------------------- hero stations (rules: core/rules/stations.ts)
  readonly clock = signal(Date.now());
  readonly slotsPerStation = STATION_SLOTS;
  readonly capHours = STATION_CAP_HOURS;
  private readonly stationGame = computed(() => ({ ...this.save.state(), island: this.island() }));
  readonly stations = computed<Record<string, StationView>>(() => {
    const g = this.stationGame(), now = this.clock();
    return Object.fromEntries(STATION_DEFS.map(d => [d.buildingId, stationView(g, d.buildingId, now)]));
  });
  /** open stations with something to collect */
  readonly readyIds = computed(() => Object.values(this.stations()).filter(v => v.open && v.ready).map(v => v.def.buildingId));
  readonly stationedCount = computed(() => Object.values(this.stations()).reduce((n, v) => n + v.uids.length, 0));
  readonly openSlots = computed(() => Object.values(this.stations()).filter(v => v.open).length * STATION_SLOTS);
  readonly drawer = signal<string | null>(null);
  readonly board = signal(false);
  readonly picker = signal<{ buildingId: string; slot: number } | null>(null);
  readonly pickFilter = signal<string>('suited');
  readonly picked = signal<number | null>(null);
  readonly toast = signal('');
  private toastTimer?: ReturnType<typeof setTimeout>;

  heroCard(uid: number) {
    const h = this.save.state().heroes.find(x => x.uid === uid);
    const t = h && HERO_BY_ID[h.templateId];
    if (!h || !t) return null;
    return { uid, id: t.id, name: t.name, cls: t.cls, className: CLASS_NAME[t.cls], level: this.roster.progress(h).level, portrait: heroArt(t.id)?.portrait };
  }
  bdef = (id: string) => BUILDING_BY_ID[id];
  className = (c: string) => CLASS_NAME[c as keyof typeof CLASS_NAME];
  pct = (f: number) => Math.round(f * 100) + '%';
  buildingName = (id: string) => BUILDING_BY_ID[id]?.name ?? id;
  thumb = (id: string) => SKY_PLOTS[id]?.art?.src ?? null;
  matchNames = (id: string) => STATION_BY_ID[id].match.map(c => CLASS_NAME[c]).join(' · ');
  suited = (id: string, uid: number) => {
    const h = this.save.state().heroes.find(x => x.uid === uid);
    return !!h && suits(STATION_BY_ID[id], HERO_BY_ID[h.templateId].cls);
  };
  /** product lines of a rate / store record (main product first) */
  products(rec: Record<string, number>): { key: string; name: string; amount: number }[] {
    return Object.entries(rec).filter(([, v]) => v > 1e-9).map(([key, amount]) => ({
      key, amount, name: key === GOLD ? 'ทอง' : key === EXP ? 'EXP ฮีโร่' : itemNameTh(key),
    }));
  }
  /** 1,234 · 12.5 · 1.25 · 0.042 */
  num(v: number): string {
    const trim = (t: string) => t.replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '');
    return v >= 100 ? Math.floor(v).toLocaleString('en-US') : v >= 10 ? trim(v.toFixed(1)) : v >= 1 ? trim(v.toFixed(2)) : v > 0 ? trim(v.toFixed(3)) : '0';
  }
  /** h:mm */
  hm(hours: number | null): string {
    if (hours == null) return '—';
    const m = Math.round(hours * 60);
    return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;
  }
  /** main product rate per hour as text (e.g. "EXP 24.5") */
  mainRate(v: StationView): string {
    const p = this.products(v.rate)[0];
    return p ? this.num(p.amount) : '0';
  }
  collectLabel(v: StationView): string {
    const p = this.products(v.stored)[0];
    return p ? `${p.key === GOLD ? 'ทอง' : p.key === EXP ? 'EXP' : ''} ${this.num(p.amount)}`.trim() + (this.products(v.stored).length > 1 ? ' +' : '') : '';
  }

  // the C4 building dock (grouped like the design board)
  private readonly dockGroups: [string, string[]][] = [
    ['ฝึกฝน', ['training_ground', 'skill_shrine', 'ascension_shrine']],
    ['ผลิต & พักผ่อน', ['equipment_workshop', 'hero_hall']],
    ['ผจญภัย', ['challenge_board', 'expedition_dock', 'endgame_facility']],
  ];
  readonly dock = computed(() => {
    const d = this.display(), c = this.cleared(), st = this.stations(), ruins = new Set(this.usableRuins());
    return this.dockGroups.map(([title, ids]) => ({
      title,
      cards: ids.map(id => {
        const def = BUILDING_BY_ID[id];
        const open = !!d[id]?.isUnlocked;
        const v = st[id];
        let tag = '', sub = '';
        if (!open && !ruins.has(id)) { tag = 'ล็อก'; sub = `ปลดที่ชั้น ${unlockFloorOf(def)}`; }
        else if (def.future) { sub = 'เร็ว ๆ นี้'; }
        else if (v && open) {
          if (v.ready) { tag = 'เก็บได้'; sub = this.collectLabel(v) + ' พร้อมเก็บ'; }
          else if (v.noSource) sub = `ปลด ${v.def.needs} ก่อน`;
          else sub = `ประจำการ ${v.uids.length}/${STATION_SLOTS} · ${v.def.product}`;
        } else sub = def.actions.find(a => c >= actionUnlockFloor(def, a))?.label ?? def.description;
        return { id, name: def.name, thumb: this.thumb(id), tag, sub, locked: tag === 'ล็อก' };
      }),
    }));
  });

  readonly drawerView = computed(() => {
    const id = this.drawer();
    if (!id) return null;
    const v = this.stations()[id];
    const st = this.display()[id];
    return { id, v, level: st?.progressionLevel ?? 0, name: this.buildingName(id), crew: v.uids.map(u => this.heroCard(u)).filter(x => !!x),
      stored: this.products(v.stored), rate: this.products(v.rate), capMain: (this.products(v.rate)[0]?.amount ?? 0) * STATION_CAP_HOURS };
  }
  );
  readonly boardRows = computed(() => STATION_DEFS.map(d => {
    const v = this.stations()[d.buildingId];
    return { id: d.buildingId, name: this.buildingName(d.buildingId), level: this.display()[d.buildingId]?.progressionLevel ?? 0, v,
      crew: v.uids.map(u => this.heroCard(u)), rate: this.products(v.rate)[0] ?? null };
  }));

  readonly pickerView = computed(() => {
    const p = this.picker();
    if (!p) return null;
    const g = this.stationGame();
    const v = this.stations()[p.buildingId];
    const def = STATION_BY_ID[p.buildingId];
    const filter = this.pickFilter();
    const all = g.heroes.map(h => {
      const card = this.heroCard(h.uid)!;
      const at = stationOfHero(g, h.uid);
      return { ...card, at, here: at === p.buildingId, suits: suits(def, card.cls) };
    });
    const list = all.filter(h => filter === 'all' ? true : filter === 'suited' ? h.suits : filter === 'free' ? !h.at : h.cls === filter)
      .sort((a, b) => Number(!!a.at) - Number(!!b.at) || Number(b.suits) - Number(a.suits) || b.level - a.level);
    const uid = this.picked();
    const cur = v.uids[p.slot] ?? null;
    const next = uid == null ? null : (() => {
      const uids = [...v.uids];
      if (p.slot < uids.length) uids[p.slot] = uid; else uids.push(uid);
      return [...new Set(uids)];
    })();
    const before = this.products(v.rate)[0]?.amount ?? 0;
    const after = next ? this.products(stationRate(def, g, next))[0]?.amount ?? 0 : before;
    const classes = [...new Set(all.map(h => h.cls))];
    return { ...p, name: this.buildingName(p.buildingId), list, classes, chosen: uid == null ? null : all.find(h => h.uid === uid) ?? null,
      current: cur == null ? null : this.heroCard(cur), before, after, product: v.def.product,
      fullBefore: before > 0 ? STATION_CAP_HOURS : null, fullAfter: after > 0 ? STATION_CAP_HOURS * (before / after) : null };
  });

  openDrawer(id: string): void {
    this.closeSheets();
    this.drawer.set(id);
  }
  openBoard(): void {
    this.closeSheets();
    this.board.set(true);
  }
  openPicker(buildingId: string, slot: number): void {
    this.picked.set(this.stations()[buildingId].uids[slot] ?? null);
    this.pickFilter.set(this.save.state().heroes.some(h => suits(STATION_BY_ID[buildingId], HERO_BY_ID[h.templateId].cls)) ? 'suited' : 'all');
    this.picker.set({ buildingId, slot });
  }
  closePicker(): void {
    this.picker.set(null);
    this.picked.set(null);
  }
  confirmPick(): void {
    const p = this.picker(), uid = this.picked();
    if (!p || uid == null) return;
    const v = this.stations()[p.buildingId];
    if (v.uids[p.slot] !== uid) this.isl.assignStation(p.buildingId, uid, p.slot < v.uids.length ? p.slot : undefined);
    this.clock.set(Date.now());
    this.closePicker();
  }
  unstation(buildingId: string, uid: number): void {
    this.isl.removeStation(buildingId, uid);
    this.clock.set(Date.now());
  }
  autoStation(): void {
    this.isl.autoAssignStations();
    this.clock.set(Date.now());
  }
  collect(ids: string[]): void {
    if (!ids.length) return;
    const r = this.isl.collectStations(ids);
    this.clock.set(Date.now());
    const parts = [
      ...(r.exp ? [`EXP ${r.exp.toLocaleString('en-US')} (ฮีโร่ประจำการ)`] : []),
      ...(r.gold ? [`ทอง ${r.gold.toLocaleString('en-US')}`] : []),
      ...r.items.map(i => `${itemNameTh(i.itemId)} ×${i.count.toLocaleString('en-US')}`),
    ];
    // item fractions below one piece wait in the carry and join the next collection
    const carry = r.partial && !r.items.length ? 'ของชิ้นย่อยสะสมไว้รวมกับรอบหน้า' : '';
    this.toast.set(parts.length ? 'ได้รับ ' + parts.join(' · ') : carry || 'ยังไม่มีของให้เก็บ');
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => this.toast.set(''), 3600);
  }

  // ---------------------------------------------------------------- interactions
  tapBuilding(id: string): void {
    if (this.current()) return; // an event is playing
    if (isStation(id) && this.display()[id]?.isUnlocked) return this.openDrawer(id);
    this.drawer.set(null);
    this.board.set(false);
    this.selectedHero.set(null);
    this.themeSheet.set(false);
    this.selectedBuilding.set(id);
  }
  tapHero(uid: number): void {
    if (this.current()) return;
    this.closeSheets();
    this.selectedHero.set(uid);
  }
  /** the building's own menu (its features), from the station drawer */
  buildingMenu(id: string): void {
    this.closeSheets();
    this.selectedBuilding.set(id);
  }
  closeSheets(): void {
    this.drawer.set(null);
    this.board.set(false);
    this.closePicker();
    this.selectedBuilding.set(null);
    this.selectedHero.set(null);
    this.themeSheet.set(false);
  }
  go(route: string, query?: Record<string, string | number>): void {
    this.router.navigate([route], { queryParams: query });
  }
  /** Cosmetic gate acknowledgement, then the existing tower route; cancel it when leaving Home. */
  enterTower(): void {
    if (this.enteringTower() || this.current()) return;
    const floor = this.nextFloor();
    this.closeSheets();
    this.enteringTower.set(true);
    const enter = () => {
      void this.router.navigate(['/battle'], { queryParams: { floor, mode: 'tower', go: 1 } })
        .then(ok => { if (!ok) this.enteringTower.set(false); }, () => this.enteringTower.set(false));
    };
    const reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced || !this.isCity()) enter();
    else this.entranceTimer = setTimeout(enter, 480);
  }
  setMain(uid: number): void {
    this.isl.setMainHero(uid);
  }
  /** banner "continue" → next event */
  nextEvent(): void {
    clearTimeout(this.eventTimer);
    this.isl.popEvent();
  }
  skipEvents(): void {
    clearTimeout(this.eventTimer);
    this.isl.clearEvents();
  }
}
