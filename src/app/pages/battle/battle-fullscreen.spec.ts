import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { BattleComponent } from './battle.component';
import { artworkViewport, fullscreenViewport } from './battle-viewport';
import { KINDS, relicFxName } from '../../core/data/artifacts';
import { FX, fxAttached, fxLayers } from '../../core/data/sprites';
import { BACKGROUNDS } from '../../core/data/backgrounds';
import { BattleEngine, BattleEvent } from '../../battle/engine/battle-engine';
import { battleSpriteFiles, stageMonsterSprites } from '../../battle/render/battle-assets';
import { isPlayerUnit } from '../../battle/engine/stage/party';
import { MONSTERS } from '../../core/data/monsters';
import { STAGES } from '../../core/data/stages';
import { StageDef } from '../../core/models/stage';
import { BattlePreloadService, PreloadJob } from '../../battle/render/battle-preload';
import { BoardComponent } from '../../battle/board/board.component';

describe('full-screen battle viewport', () => {
  it('fits three square-cell lanes on each authored clearing without overlapping the party dock', () => {
    for (const id of ['forest-1', 'twilight-1', 'misty-1', 'blight-1', 'heart-1', 'training-ground', 'equipment-hunt', 'skill-trial-library']) {
      const art = BACKGROUNDS[id];
      for (const [w, h] of [[1440, 860], [844, 390], [1920, 1080], [2560, 900]]) {
        const v = artworkViewport(w, h, art);
        const imageHeight = Math.max(w / art.w, h / art.h) * art.h;
        const horizon = Math.max(0, h - imageHeight * (1 - art.battlefieldCut!));
        const laneTop = (2 + v.extraRows) * v.cell;
        expect(laneTop).toBeGreaterThanOrEqual(horizon - 1e-6);
        expect(laneTop + 3 * v.cell).toBeLessThanOrEqual(h - v.dock);
        expect(v.width).toBeLessThanOrEqual(w);
        expect(v.foot).toBeGreaterThanOrEqual(v.dock);
        expect(v.cell * (5 + v.extraRows) + v.foot).toBeCloseTo(h, 6);
      }
    }
  });
  it('fills the window with square cells: 16 columns across, board reaches the bottom', () => {
    for (const [w, h] of [[1440, 860], [844, 390], [1920, 1080], [1280, 720]]) {
      const v = fullscreenViewport(w, h, .8, 0, .95);
      expect(v.width).toBeCloseTo(w, 4);
      expect(v.height).toBeCloseTo(h, 4);
      expect(v.cell).toBeCloseTo(w / 16, 4);
      // the party dock may only cover decorative floor / ground strip, never a lane
      expect(v.dock).toBeLessThanOrEqual(v.foot + v.cell * v.groundRows + 1e-6);
    }
  });
  it('never reveals more sky than the art allows; a very wide window centres a height-fitted board', () => {
    const tall = fullscreenViewport(1440, 1100, .8, 0, .3);
    expect(tall.extraRows).toBeCloseTo(.3, 6);
    const wide = fullscreenViewport(2560, 900, .8, 0, 0);
    expect(wide.width).toBeLessThan(2560);
    expect(wide.height).toBeCloseTo(900, 4);
    expect(wide.dock).toBeLessThanOrEqual(wide.foot + wide.cell * wide.groundRows + 1e-6);
  });
  it('lets the drawing reach both window edges beside a board narrower than the window', () => {
    const boards = [
      ...[[1440, 860], [1920, 1080], [844, 390]].map(([w, h]) => ({ w, v: artworkViewport(w, h, BACKGROUNDS['misty-1']) })),
      { w: 2560, v: fullscreenViewport(2560, 900) },
    ];
    for (const { w, v } of boards) {
      expect(v.width).withContext(`${w}`).toBeLessThan(w - 2);
      // the canvas is a whole number of px wide: even rounded down, neither window edge may show an undimmed hairline
      const left = (w - v.width) / 2 - v.sideBleed, right = left + Math.floor(v.width + 2 * v.sideBleed + .5);
      expect(left).withContext(`${w}`).toBeLessThanOrEqual(0);
      expect(right).withContext(`${w}`).toBeGreaterThanOrEqual(w);
      expect(right - left).withContext(`${w}`).toBeLessThan(w + 4);
      expect(Number.isInteger(v.sideBleed)).toBeTrue();   // whole px: the canvas origin stays on the pixel grid
    }
    expect(fullscreenViewport(1440, 860, .8, 0, .95).sideBleed).toBe(0);   // the 16 columns already fill the window
  });
  it('keeps a background\'s required sky rows', () => {
    expect(fullscreenViewport(1440, 860, .8, 1.4, 2).extraRows).toBeGreaterThanOrEqual(1.4);
  });
});

describe('full-screen board clipping', () => {
  const board = (cls: string) => {
    const app = document.createElement('div');
    app.className = 'app';
    app.innerHTML = `<app-battle><section class="lab reference-battle fighting battle-full"><div class="arena"><div class="screen">
      <app-board><div class="${cls}"></div></app-board></div></div></section></app-battle>`;
    document.body.appendChild(app);
    try { return getComputedStyle(app.querySelector('app-board > div')!).clipPath; } finally { app.remove(); }
  };
  it('drops the framed corner cut only where the drawing continues past the board', () => {
    expect(board('board')).toContain('polygon');
    expect(board('board bleeds')).toBe('none');
  });
});

describe('battle preload list', () => {
  it('preloads only equipped relic strips and keeps the meteor on the ground', () => {
    const base = new Set(battleSpriteFiles([]));
    const files = new Set<string>();
    for (const kind of KINDS) {
      const name = relicFxName(kind);
      const clip = FX[name];
      expect(clip).withContext(kind).toBeDefined();
      expect(clip.at).toBe('target');
      expect(fxAttached(name)).toBe(kind !== 'dragon_pearl');
      const additions = battleSpriteFiles([], [undefined, kind, kind]).filter(file => !base.has(file));
      // both depth layers of an effect that has them, and nothing of the other artifacts
      const layers = fxLayers(name).map(n => FX[n]);
      expect(additions.sort()).toEqual(layers.map(d => d.file).sort());
      for (const d of layers) {
        expect(d.attach).withContext(d.file).toBe(clip.attach);
        expect(d.frames * d.frameMs).withContext(d.file).toBeLessThanOrEqual(1100);
        files.add(d.file);
      }
    }
    expect(files.size).toBe(19);
  });

  it('collects every wave monster of a stage and what they summon', () => {
    const stage: StageDef = { floor: 0, mode: 'eliminate', timeLimit: 60, enemies: [{ enemy: 'elder_treant', r: 0, c: 1 }] };
    const sprites = stageMonsterSprites(stage);
    expect(sprites).toContain(MONSTERS['elder_treant'].animation.sheet!);
    expect(sprites).toContain(MONSTERS['mushroom_creature'].animation.sheet!);
    expect(sprites).toContain(MONSTERS['forest_wolf'].animation.sheet!);
  });
  it('loads the king, guard, seer, Elder Treant and their effects on the right floors', () => {
    const camp = battleSpriteFiles(stageMonsterSprites(STAGES[6]));
    const grove = battleSpriteFiles(stageMonsterSprites(STAGES[9]));
    expect(camp).toEqual(jasmine.arrayContaining(['enemy-fa-goblin-king.png', 'fx-goblin-king-gate-front.png', 'fx-goblin-king-gate-back.png',
      'fx-goblin-king-throne-back.png', 'fx-goblin-king-quake-front.png', 'fx-goblin-king-fury-on-back.png', 'fx-goblin-king-fury-front.png', 'fx-briar-ward.png', 'fx-briar-ward-hit.png']));
    expect(grove).toEqual(jasmine.arrayContaining(['enemy-fa-elder-treant.png', 'fx-elder-treant-bud-front.png', 'fx-elder-treant-bud-back.png', 'fx-elder-treant-ring-back.png', 'fx-elder-treant-guard-front.png',
      'fx-elder-treant-slam-front.png', 'fx-elder-treant-splinter.png', 'fx-elder-treant-hold-back.png', 'fx-elder-treant-hold-front.png',
      'fx-spore-seer-shot.png', 'fx-spore-seer-burst-back.png', 'fx-spore-seer-burst-front.png', 'fx-spore-seer-lantern-front.png', 'fx-spore-seer-haze-back.png']));
    expect([...camp, ...grove].some(f => f.startsWith('fx-fo-'))).toBeFalse();
  });
  it('loads the four scrolling layers and the new monsters’ effects on the correct floors', () => {
    for (const st of STAGES.slice(10)) {
      expect(st.background).toBe(st.floor <= 15 ? 'blight-1' : 'heart-1');
      const layers = BACKGROUNDS[st.background!].planes!;
      expect(layers.map(p => p.name)).toEqual(['sky', 'range', 'trees', 'ground']);
      expect(layers.map(p => p.k)).toEqual([.065, .23, .54, 1]);
      expect(layers[2].height - layers[3].top).toBe(10);
    }
    const files = (floor: number) => battleSpriteFiles(stageMonsterSprites(STAGES[floor - 1]));
    expect(files(13)).toEqual(jasmine.arrayContaining(['fx-sicklehorn-moonrise-back.png', 'fx-sicklehorn-snare-back.png', 'fx-sicklehorn-snare-front.png', 'fx-beetle-bite-back.png', 'fx-beetle-venom.png', 'fx-beetle-blight-front.png', 'fx-wraith-fade-back.png', 'fx-wraith-fade-front.png', 'fx-wraith-arrive-back.png', 'fx-wraith-arrive-front.png', 'fx-wraith-reap-front.png', 'fx-sicklehorn-gore-front.png']));
    expect(files(17)).toEqual(jasmine.arrayContaining(['fx-hollow-maw-bellow-back.png', 'fx-hollow-maw-breath-front.png', 'fx-hollow-maw-fever-on-front.png', 'fx-hollow-maw-fever-back.png',
      'fx-hollow-maw-rend-front.png', 'fx-hollow-maw-spore-back.png', 'fx-hollow-maw-spore-front.png']));
    expect(files(16)).toEqual(jasmine.arrayContaining(['fx-shaman-nails-back.png', 'fx-shaman-pinned-front.png', 'fx-shaman-chorus-front.png', 'fx-shaman-mantle-back.png',
      'fx-witch-pour-front.png', 'fx-witch-fog-back.png', 'fx-witch-fog-sink-front.png', 'fx-witch-spin-front.png', 'fx-witch-web-front.png']));
  });
  it('loads Forest Oblivion and its effects for the final floor', () => {
    const files = battleSpriteFiles(stageMonsterSprites(STAGES[19]));
    expect(files).toContain(MONSTERS['forest_oblivion'].animation.sheet!);
    expect(files).toEqual(jasmine.arrayContaining(['fx-oblivion-maw-back.png', 'fx-oblivion-maw-front.png', 'fx-oblivion-mere-back.png', 'fx-oblivion-mere-front.png']));
  });
  it('a hero sheet brings its skill VFX and impact strips; unknown sheets are skipped', () => {
    const files = battleSpriteFiles(['hero-kael.png', 'no-such-sheet.png', undefined]);
    expect(files).toContain('hero-kael.png');
    expect(files).toContain('fx-kael-ult-cross-front.png');
    expect(files).not.toContain('no-such-sheet.png');
  });
});

describe('Regulus fight', () => {
  it('draws on the graphics card like every other fight', () => {
    const snapshot = { data: {}, queryParamMap: convertToParamMap({ raid: 'normal', render: 'pixi' }) };
    TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot } }],
    });
    expect(TestBed.createComponent(BattleComponent).componentInstance.renderer()).toBe('pixi');
  });
});

describe('Regulus boss plate', () => {
  it('combines both seals and follows the remaining caster in phase two', () => {
    const snapshot = { data: {}, queryParamMap: convertToParamMap({ raid: 'normal' }) };
    TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot } }],
    });
    const battle = TestBed.createComponent(BattleComponent).componentInstance;
    const half = battle.raid!.hp / 2;
    const seal = {
      id: 1, side: 'enemy' as const, name: 'เรกูลัส', cls: 'mage' as const, r: 1, c: 12,
      hp: half, maxHp: half, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false,
      boss: true, seal: { energy: false, remaining: 100 },
    };
    battle.views.set([seal, { ...seal, id: 2 }]);
    expect(battle.bossBar()?.hpPct).toBe(100);
    expect(battle.bossBar()?.hp).toBe(half * 2);
    const cast = { label: 'RAIN', name: 'พิพากษาพันศาสตรา', left: 2, pct: 33, interruptible: false, breakPct: 20 };
    battle.phaseAt.set(2);
    battle.views.set([
      { ...seal, alive: false, hp: 0, hpPct: 0, seal: { energy: true, remaining: 0 } },
      { ...seal, id: 2, hp: half / 2, hpPct: 50, cast, seal: { energy: true, remaining: 100 } },
    ]);
    expect(battle.bossBar()?.phase).toContain('II · ศิลาพลังงาน 1/2');
    expect(battle.bossBar()?.cast).toBe(cast);
    expect(battle.bossBar()?.hpPct).toBe(25);
    battle.views.set([]);
    expect(battle.bossBar()).toBeNull();
  });
});

describe('BattleComponent full screen / loading / ultimate cut-in', () => {
  let component: BattleComponent;
  let fixture: ComponentFixture<BattleComponent>;
  type Host = { engine: BattleEngine; handleEvents(events: BattleEvent[]): void; tick(): void; hitStopUntil: number };
  const host = () => component as unknown as Host;

  beforeEach(async () => {
    spyOn(BoardComponent.prototype, 'prepareBattle').and.resolveTo('dom');
    await TestBed.configureTestingModule({ imports: [BattleComponent], providers: [provideRouter([]), { provide: BattlePreloadService, useValue: { load: async (job: PreloadJob) => { job.onProgress?.(1, 1); return { loaded: 1, total: 1, failed: [], pixiAvailable: false }; } } }] }).compileComponents();
    fixture = TestBed.createComponent(BattleComponent);
    component = fixture.componentInstance;
    component.renderer.set('dom');
    fixture.detectChanges();
  });
  afterEach(() => component.ngOnDestroy());

  it('freezes a fight in portrait without losing a manual pause', () => {
    const root = document.documentElement;
    spyOnProperty(root, 'clientWidth').and.returnValue(768);
    const height = spyOnProperty(root, 'clientHeight').and.returnValue(1024);
    window.dispatchEvent(new Event('resize'));
    expect(component.suspended()).toBeTrue();
    expect(component.boardFrozen()).toBeTrue();
    component.paused.set(true);
    height.and.returnValue(432);
    window.dispatchEvent(new Event('resize'));
    expect(component.suspended()).toBeTrue();
    component.paused.set(false);
    expect(component.suspended()).toBeFalse();
  });

  it('deduplicates only the featured cast, keeping other warnings and the interrupt cue', () => {
    component.viewport.set({ width: 1600, height: 900 });
    component.mode.set('tower');
    component.start();
    const cast = { label: 'SLASH', name: 'ฟัน', left: 1, pct: 50, interruptible: true };
    const foe = component.views().find(u => u.side === 'enemy')!;
    const boss = { ...foe, boss: true, bossRank: 'BOSS', cast };
    const other = { ...foe, id: 901, boss: false, cast: { ...cast, interruptible: false } };
    component.views.set([boss, other]);
    fixture.detectChanges();
    expect(component.cuttable()).toBeTrue();
    expect(component.castWarnings()).toEqual([other]);
    expect(fixture.nativeElement.querySelectorAll('.alerts .alert').length).toBe(1);
    expect(fixture.nativeElement.querySelector('.goal.boss .casting')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.boss-cast')?.textContent).toContain(cast.name);
    component.viewport.set({ width: 820, height: 500 });
    fixture.detectChanges();
    expect(component.castWarnings()).toEqual([boss, other]);
    expect(fixture.nativeElement.querySelector('.goal.boss')).toBeNull();
    expect(fixture.nativeElement.querySelectorAll('.alerts .alert').length).toBe(2);
  });

  it('preloads just the active tower theme and keeps the original painting outside the tower', () => {
    const load = spyOn(TestBed.inject(BattlePreloadService), 'load').and.callThrough();
    component.mode.set('lab');
    expect(component.mapPlanes()).toBeUndefined();
    component.mode.set('tower');
    for (const stage of STAGES) {
      component.floor.set(stage.floor);
      const planes = component.mapPlanes()!;
      expect(planes.map(p => p.name)).toEqual(['sky', 'range', 'trees', 'ground']);
      expect(planes[2].height).toBeGreaterThan(planes[3].top);
      expect(planes[3].top + planes[3].height).toBe(component.background()!.h);
    }
    component.floor.set(1);
    component.enter();
    const images = load.calls.mostRecent().args[0].images;
    expect(images.filter(f => f.startsWith('/backgrounds/tower/')))
      .toEqual(component.mapPlanes()!.map(p => '/' + p.file));
    component.exitStage();
  });

  it('moves the tower layers in depth order, with the floor locked to fractional camera motion', () => {
    component.mode.set('tower');
    component.start();
    fixture.detectChanges();
    const map: HTMLElement = fixture.nativeElement.querySelector('.battle-map-art');
    map.style.setProperty('--pan-cell', '80px');
    map.style.setProperty('--shift', '2.5');
    const strips = Array.from(map.querySelectorAll<HTMLElement>('.strip'));
    const offsets = strips.map(el => -new DOMMatrix(getComputedStyle(el).transform).m41);
    expect(offsets.length).toBe(4);
    expect(offsets[0]).toBeGreaterThan(0);
    expect(offsets[0]).toBeLessThan(offsets[1]);
    expect(offsets[1]).toBeLessThan(offsets[2]);
    expect(offsets[2]).toBeLessThan(offsets[3]);
    expect(offsets[3]).toBeCloseTo(200);
    const width = strips[3].firstElementChild!.getBoundingClientRect().width;
    map.style.setProperty('--shift', String(2.5 + 2 * width / 80));
    expect(-new DOMMatrix(getComputedStyle(strips[3]).transform).m41).toBeCloseTo(200);
  });

  it('the fight takes the whole window (html.battle-full) and gives it back on leaving the stage', () => {
    expect(document.documentElement.classList.contains('battle-full')).toBeFalse();
    component.start();
    fixture.detectChanges();
    expect(component.fullscreen()).toBeTrue();
    expect(document.documentElement.classList.contains('battle-full')).toBeTrue();
    expect(fixture.nativeElement.querySelector('.lab.battle-full')).not.toBeNull();
    component.exitStage();
    fixture.detectChanges();
    expect(document.documentElement.classList.contains('battle-full')).toBeFalse();
  });

  it('hands the side margins to the board in tower fights only', () => {
    const bleed = () => (fixture.debugElement.query(By.directive(BoardComponent)).componentInstance as BoardComponent).sideBleed();
    component.viewport.set({ width: 1440, height: 860 });
    component.mode.set('tower');
    component.floor.set(10);
    component.start();
    fixture.detectChanges();
    expect(bleed()).toBe(component.fieldLayout().sideBleed);
    expect(bleed()).toBeGreaterThan(40);
    component.mode.set('lab');
    fixture.detectChanges();
    expect(bleed()).toBe(0);
  });

  it('a player ultimate shows the hero cut-in and holds the field still without moving game time', () => {
    component.start();
    const hero = host().engine.units.find(u => isPlayerUnit(u) && u.heroId)!;
    const t0 = host().engine.time;
    host().handleEvents([{ type: 'cast', src: hero.id, skill: 'ทดสอบอัลติ', kind: 'ult' }]);
    fixture.detectChanges();
    expect(component.cutIn()?.name).toBe(hero.name);
    expect(component.cutIn()?.skill).toBe('ทดสอบอัลติ');
    expect(fixture.nativeElement.querySelector('.ult-cutin')).not.toBeNull();
    expect(component.boardFrozen()).toBeTrue();
    host().tick();
    expect(host().engine.time).toBe(t0);
  });

  it('enemy ultimates and ordinary skills do not cut in', () => {
    component.start();
    const foe = host().engine.units.find(u => !isPlayerUnit(u))!;
    const hero = host().engine.units.find(u => isPlayerUnit(u))!;
    host().handleEvents([{ type: 'cast', src: foe.id, skill: 'x', kind: 'ult' }, { type: 'cast', src: hero.id, skill: 'y', kind: 'skill' }]);
    expect(component.cutIn()).toBeNull();
  });

  it('replaces themed artwork on consecutive roster casts and falls back when art is unregistered', () => {
    component.start();
    const hero = host().engine.units.find(u => isPlayerUnit(u) && u.heroId)!;
    for (const id of ['bailong', 'yuezheng', 'moye', 'tangxun', 'linxue', 'garrick', 'kael', 'mirelle', 'sylvara', 'elira', 'vaelric', 'draeven', 'mordrienne', 'sylas', 'lucien']) {
      hero.heroId = id;
      host().handleEvents([{ type: 'cast', src: hero.id, skill: 'ชื่อสกิลจริง', kind: 'ult' }]);
      fixture.detectChanges();
      const image = fixture.nativeElement.querySelector('app-themed-cutin img') as HTMLImageElement;
      const group = ['vaelric', 'draeven', 'mordrienne', 'sylas', 'lucien'].includes(id) ? 'locked-final-five'
        : ['yuezheng', 'moye', 'linxue'].includes(id) ? 'locked-five' : 'locked-next-five';
      // Bai Long and Tang Xun (rework 2026-12-09) use their own baked cut-ins
      const own: Record<string, string> = { bailong: '/ui/cutins/bailong-aura-italic.webp', tangxun: '/ui/cutins/tangxun-cutin.webp', linxue: '/ui/cutins/linxue-cutin.webp', elira: '/ui/cutins/elira-cutin.webp' };
      expect(image.getAttribute('src')).toBe(own[id] ?? `/ui/cutins/${group}/${id}.webp`);
      expect(image.alt).toBe(`ชื่อสกิลจริง — ${component.cutIn()!.name}`);
      expect(fixture.nativeElement.querySelector('app-themed-cutin .label')).toBeNull();
      // the reworked Tang Xun plate has no extra aura layers (like Aren / Nyra)
      expect(fixture.nativeElement.querySelectorAll('app-themed-cutin .water-layer').length).toBe(id === 'tangxun' || id === 'linxue' || id === 'elira' ? 0 : 2);
      expect(fixture.nativeElement.querySelector('app-themed-cutin .water-burst, app-themed-cutin .water-ribbons')).toBeNull();
      // The baked name badge must never acquire a second live frame between casts.
      expect(fixture.nativeElement.querySelectorAll('app-themed-cutin .name-frame').length).toBe(0);
      expect(fixture.nativeElement.querySelectorAll('.ult-cutin').length).toBe(1);
    }
    // Aren (user 2026-12-05): baked title + name badge, no extra aura layers
    hero.heroId = 'aren';
    host().handleEvents([{ type: 'cast', src: hero.id, skill: 'ประกายดาบห้าทิศ', kind: 'ult' }]);
    fixture.detectChanges();
    const aren = fixture.nativeElement.querySelector('app-themed-cutin img') as HTMLImageElement;
    expect(aren.getAttribute('src')).toBe('/ui/cutins/aren-cutin.webp');
    expect(fixture.nativeElement.querySelector('app-themed-cutin .label')).toBeNull();
    expect(fixture.nativeElement.querySelectorAll('app-themed-cutin .name-frame').length).toBe(0);
    expect(fixture.nativeElement.querySelectorAll('app-themed-cutin .water-layer').length).toBe(0);
    hero.heroId = 'unregisteredhero'; // fixture only; all 15 shipped heroes now have themed art
    host().handleEvents([{ type: 'cast', src: hero.id, skill: 'สกิลเดิม', kind: 'ult' }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('app-themed-cutin')).toBeNull();
    expect(fixture.nativeElement.querySelector('.ci-band')).not.toBeNull();
    component.exitStage();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.ult-cutin')).toBeNull();
  });

  it('start button: black loading screen and Battle Start finish before combat begins', async () => {
    component.enter();
    fixture.detectChanges();
    expect(component.loading()).not.toBeNull();
    expect(component.running()).toBeFalse();
    expect(component.placing()).toBeFalse();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('app-battle-entry .black')).not.toBeNull();
    expect(el.querySelector('app-board')).not.toBeNull(); // the board mounts underneath while loading
    const until = performance.now() + 9000;
    while (!component.running() && performance.now() < until) { fixture.detectChanges(); await new Promise(r => setTimeout(r, 50)); }
    expect(component.running()).toBeTrue();
  }, 12000);

  it('leaving during the loading screen cancels it — the fight never starts', async () => {
    component.enter();
    component.exitStage();
    await new Promise(r => setTimeout(r, 1300));
    expect(component.loading()).toBeNull();
    expect(component.running()).toBeFalse();
  });
});
