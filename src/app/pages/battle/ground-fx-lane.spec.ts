import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { BattleComponent } from './battle.component';
import { BattleEngine, BattleEvent } from '../../battle/engine/battle-engine';
import { isPlayerUnit } from '../../battle/engine/stage/party';
import { BattlePreloadService, PreloadJob } from '../../battle/render/battle-preload';
import { BoardComponent, FxView } from '../../battle/board/board.component';
import { fxGround, SHEETS } from '../../core/data/sprites';

/**
 * User 2026-12-11: area skill VFX "cast on the middle lane, popped up to the top lane". Melee bodies lean up to half a lane
 * toward a diagonal foe (meleeStandY) — a floor mark placed on the drawn body left the cells the engine really hit.
 */
describe('ground-placed skill FX stay on the logical lane', () => {
  let component: BattleComponent;
  let fixture: ComponentFixture<BattleComponent>;
  type Host = { engine: BattleEngine; handleEvents(events: BattleEvent[]): void; fx(): FxView[] };
  const host = () => component as unknown as Host;

  beforeEach(async () => {
    spyOn(BoardComponent.prototype, 'prepareBattle').and.resolveTo('dom');
    await TestBed.configureTestingModule({ imports: [BattleComponent], providers: [provideRouter([]), { provide: BattlePreloadService, useValue: { load: async (job: PreloadJob) => { job.onProgress?.(1, 1); return { loaded: 1, total: 1, failed: [], pixiAvailable: false }; } } }] }).compileComponents();
    fixture = TestBed.createComponent(BattleComponent);
    component = fixture.componentInstance;
    component.renderer.set('dom');
    fixture.detectChanges();
  });
  afterEach(() => fixture.destroy());

  function leaning() {
    component.start();
    const hero = host().engine.units.find(u => isPlayerUnit(u) && u.heroId)!;
    const foe = host().engine.units.find(u => !isPlayerUnit(u) && !u.footprint)!;
    foe.pos = { r: 1, c: foe.pos.c };
    foe.y = 0.5;           // drawn half a lane up, toward a hero on the top lane
    return { hero, foe };
  }
  const placed = (name: string) => host().fx().filter(f => f.name === name);

  it('classifies floor marks and body impacts', () => {
    expect(fxGround('mo9-ult-rise-front')).toBeTrue();     // explicit: stands on the ground
    expect(fxGround('mf5-s2-seal')).toBeTrue();       // groundArea
    expect(fxGround('kl8-ult-cross-front')).toBeTrue();     // explicit area wave
    expect(fxGround('kl3-s1-sunder')).toBeFalse();    // a hit on the body
    expect(fxGround('el6-s2-wings-front')).toBeFalse(); // attached: rides its ally
  });

  it('a floor mark on a leaning target is drawn on its lane; a body impact stays on the body', () => {
    const { hero, foe } = leaning();
    hero.sprite = 'hero-mordrienne.png';
    host().handleEvents([{ type: 'animEvent', src: hero.id, dst: foe.id, kind: 'ult', event: 'VFX_SPAWN', name: 'X' }]);
    expect(placed('mo9-ult-rise-front').map(f => f.r)).toEqual([1]);
    hero.sprite = 'hero-kael.png';
    host().handleEvents([{ type: 'impact', src: hero.id, dst: foe.id, kind: 'skill', index: 0, hits: [foe.id] }]);
    expect(placed('kl3-s1-sunder').map(f => f.r)).toEqual([0.5]);
  });

  it('an area FX on impact uses the cell the hit resolved on, even when the target died or moved', () => {
    const { hero, foe } = leaning();
    hero.sprite = 'hero-sylvara.png';
    const fx = SHEETS['hero-sylvara.png'].fx!, bound = fx.skill2;
    fx.skill2 = ['sw-s2-impact'];   // any SQUARE_2 impact strip
    host().handleEvents([{ type: 'cast', src: hero.id, skill: 's2', kind: 'skill2', dst: foe.id }]);
    foe.pos = { r: 2, c: foe.pos.c };   // walked down a lane before the arrow landed
    host().handleEvents([{ type: 'impact', src: hero.id, kind: 'skill2', index: 0, hits: [], cell: { r: 0, c: foe.pos.c } }]);
    fx.skill2 = bound;
    expect(placed('sw-s2-impact').map(f => f.r)).toEqual([0.5]);   // SQUARE_2 around lane 0 → rows 0–1
  });
});
