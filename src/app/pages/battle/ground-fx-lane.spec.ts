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
    expect(placed('mo9-ult-rise-front')[0].follow).toBeUndefined();
    hero.sprite = 'hero-kael.png';
    host().handleEvents([{ type: 'impact', src: hero.id, dst: foe.id, kind: 'skill', index: 0, hits: [foe.id] }]);
    expect(placed('kl3-s1-sunder').map(f => f.r)).toEqual([0.5]);
    expect(placed('kl3-s1-sunder')[0]).toEqual(jasmine.objectContaining({ follow: foe.id, lockAfterMs: 0 }));
  });

  it('an engine-started cast effect draws both depth layers and stops with the cast; a blink plays the arrival where the unit lands', () => {
    const { foe } = leaning();
    foe.sprite = 'enemy-fa-mist-wraith.png';
    host().handleEvents([{ type: 'fx', src: foe.id, name: 'mw13-fade-front' }]);
    expect(host().fx().map(f => [f.name, !!f.under])).toEqual([['mw13-fade-back', true], ['mw13-fade-front', false]]);
    host().handleEvents([{ type: 'fxStop', src: foe.id, name: 'mw13-fade-front' }]);
    expect(host().fx()).toEqual([]);
    foe.pos = { r: 2, c: 5 };
    foe.x = 5;
    foe.y = 2;
    host().handleEvents([{ type: 'blink', src: foe.id }]);
    expect(host().fx().map(f => [f.name, f.r, f.c])).toEqual([['mw13-arrive-back', 2, 5], ['mw13-arrive-front', 2, 5]]);
  });

  it('anchors an unaddressed Mo Ye strike to the cast target and prioritizes actual hits at impact', () => {
    const { hero, foe } = leaning();
    hero.sprite = 'hero-moye.png';
    const other = host().engine.units.find(u => !isPlayerUnit(u) && u.id !== foe.id)!;
    host().handleEvents([
      { type: 'cast', src: hero.id, dst: foe.id, kind: 'ult', skill: 'ult' },
      { type: 'animEvent', src: hero.id, kind: 'ult', event: 'STRIKE_START', index: 0, name: 'CUT' },
      { type: 'impact', src: hero.id, kind: 'ult', index: 3, hits: [other.id] },
    ]);
    expect(placed('my6-ult-cut1')[0]).toEqual(jasmine.objectContaining({ follow: foe.id, lockAfterMs: 0 }));
    expect(placed('my6-ult-pierce')[0]).toEqual(jasmine.objectContaining({ follow: other.id, lockAfterMs: 0 }));
  });

  it('keeps Fei’s five arrows on the drawn bow and targets the actual victim of a split shot', () => {
    const { hero, foe } = leaning();
    hero.sprite = 'hero-fei.png';
    const other = host().engine.units.find(u => !isPlayerUnit(u) && u.id !== foe.id)!;
    fixture.detectChanges();
    const source = { x: 4.24, y: 2.17 }, destination = { x: 9.76, y: 2.83 };
    spyOn(BoardComponent.prototype, 'drawnCell').and.callFake(id => id === hero.id ? source : destination);
    host().handleEvents([{ type: 'cast', src: hero.id, dst: foe.id, kind: 'ult', skill: 'ult' }]);
    for (let index = 0; index < 5; index++) {
      host().handleEvents([{ type: 'projectile', src: hero.id, dst: other.id, kind: 'ult', index, flight: .3 }]);
    }
    const arrows = component.projectiles().filter(p => p.name.startsWith('fe8-ult-arrow-'));
    expect(arrows.length).toBe(5);
    for (const arrow of arrows) {
      expect(Math.abs(arrow.from.x - source.x)).toBeCloseTo(.35);
      expect(arrow.from.y).toBeCloseTo(source.y - .2075);
      expect(arrow.to).toEqual(destination);
    }
    host().handleEvents([{ type: 'impact', src: hero.id, kind: 'ult', index: 0, hits: [other.id] }]);
    expect(placed('fe8-ult-bloom').map(f => f.follow)).toEqual([other.id]);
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
