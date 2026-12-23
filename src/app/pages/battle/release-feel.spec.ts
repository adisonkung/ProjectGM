import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { BoardComponent } from '../../battle/board/board.component';
import { BattleEngine, BattleEvent } from '../../battle/engine/battle-engine';
import { isPlayerUnit } from '../../battle/engine/stage/party';
import { BattlePreloadService, PreloadJob } from '../../battle/render/battle-preload';
import { kitOf } from '../../core/data/hero-skills';
import { SHEETS } from '../../core/data/sprites';
import { BattleComponent } from './battle.component';

/** Sylas's Ultimate is a projectile: its release feel hangs on PROJECTILE_SPAWN and must reach the board in a real fight. */
describe('battle page: release shake of a projectile Ultimate', () => {
  let fixture: ComponentFixture<BattleComponent>;
  type Host = { engine: BattleEngine; handleEvents(events: BattleEvent[]): void };

  beforeEach(async () => {
    spyOn(BoardComponent.prototype, 'prepareBattle').and.resolveTo('dom');
    await TestBed.configureTestingModule({ imports: [BattleComponent], providers: [provideRouter([]), { provide: BattlePreloadService, useValue: { load: async (job: PreloadJob) => { job.onProgress?.(1, 1); return { loaded: 1, total: 1, failed: [], pixiAvailable: false }; } } }] }).compileComponents();
    fixture = TestBed.createComponent(BattleComponent);
    fixture.componentInstance.renderer.set('dom');
    fixture.detectChanges();
  });
  afterEach(() => fixture.destroy());

  it('shakes the board once when the bolt leaves the crossbow, before it lands', () => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return pending('reduced motion: no shake by design');
    fixture.componentInstance.start();
    fixture.detectChanges();
    const { engine } = fixture.componentInstance as unknown as Host;
    const hero = engine.units.find(u => isPlayerUnit(u) && u.heroId)!;
    const foe = engine.units.find(u => !isPlayerUnit(u))!;
    hero.sprite = 'hero-sylas.png';
    for (const u of engine.units) u.hp = u.maxHp = 1e6;
    const board = (fixture.nativeElement as HTMLElement).querySelector('app-board')!;
    const animate = spyOn(board, 'animate').and.callThrough();
    const shakes = () => animate.calls.allArgs().map(a => (a[0] as Keyframe[])[1]['translate']);

    engine.skills.use(hero, 'ult', kitOf('sylas', 'archer').ult, foe);
    const px = SHEETS['hero-sylas.png'].anims.ult!.eventFeel!.PROJECTILE_SPAWN!.shakePx!;
    const release = `${-px}px ${px * 0.5}px`;
    let landed = false;
    for (let t = 0; t < 4 && !landed; t += 0.05) {
      engine.step(0.05);
      const events = engine.drainEvents();
      landed = events.some(e => e.type === 'impact' && e.src === hero.id && e.kind === 'ult');
      if (landed) expect(shakes().filter(s => s === release).length).withContext('before the hit').toBe(1);
      (fixture.componentInstance as unknown as Host).handleEvents(events);
    }
    expect(landed).toBeTrue();
    expect(shakes().filter(s => s === release).length).toBe(1);
  });
});
