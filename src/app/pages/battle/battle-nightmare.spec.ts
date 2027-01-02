import { towerFight } from '../../core/actions/fights';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { NIGHTMARE_FLOORS } from '../../core/data/tower-nightmare';
import { ProgressionService } from '../../core/services/progression.service';
import { SaveService } from '../../core/services/save.service';
import { BattleComponent } from './battle.component';

describe('battle: Tower Nightmare', () => {
  function make(query: Record<string, string>, cleared: number, nightmareCleared = 0) {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap(query), data: {} } } }],
    });
    TestBed.inject(SaveService).update(s => ({ ...s, cleared, nightmareCleared }));
    const f = TestBed.createComponent(BattleComponent);
    return f.componentInstance;
  }

  it('?difficulty=nightmare runs the scaled floor with Nightmare labels', () => {
    const c = make({ mode: 'tower', floor: '3', difficulty: 'nightmare' }, 10, 2);
    expect(c.nightmare()).toBeTrue();
    expect(c.floor()).toBe(3);
    expect(c.stage().id).toBe('nightmare-3');
    expect(c.stage().difficultyScale).toEqual(NIGHTMARE_FLOORS[3].scale);
    expect(c.runTitle()).toContain('ฝันร้าย');
    expect(c.slashTag()).toBe('NIGHTMARE FLOOR 3');
    expect(c.backQuery()).toEqual({ difficulty: 'nightmare' });
  });

  it('never starts past the next Nightmare floor', () => {
    const c = make({ mode: 'tower', floor: '9', difficulty: 'nightmare' }, 10, 2);
    expect(c.floor()).toBe(3);
  });

  it('a locked Nightmare falls back to Normal', () => {
    const c = make({ mode: 'tower', floor: '3', difficulty: 'nightmare' }, 6);
    expect(c.nightmare()).toBeFalse();
    expect(c.stage().difficultyScale).toBeUndefined();
    expect(c.backQuery()).toEqual({});
  });

  it('a Nightmare win pays gold and advances only Nightmare progress', async () => {
    make({ mode: 'tower', floor: '1', difficulty: 'nightmare' }, 10, 0);
    const save = TestBed.inject(SaveService);
    const gold = save.state().gold;
    const fights = TestBed.inject(ProgressionService), fight = towerFight(1, 'nightmare');
    save.clock = () => 1000;
    expect(await fights.begin(fight)).toBeTrue();
    save.clock = () => 31_000;
    const r = await fights.end(fight, { win: true, deaths: 0, time: 90 });
    expect(r!.breakdown!.final.gold).toBe(NIGHTMARE_FLOORS[1].firstGold);
    expect(save.state().gold).toBe(gold + NIGHTMARE_FLOORS[1].firstGold);
    expect(save.state().nightmareCleared).toBe(1);
    expect(save.state().cleared).toBe(10);
  });

  it('desktop fights use the ring HUD; Nightmare adds the red field layers', () => {
    const c = make({ mode: 'tower', floor: '3', difficulty: 'nightmare' }, 10, 2);
    c.viewport.set({ width: 1440, height: 900 });
    expect(c.fullscreen()).toBeFalse(); // still on the entry screen until the fight starts
    expect(c.floorTag()).toBe('NIGHTMARE · FLOOR 3');
    expect(c.embers.length).toBeGreaterThan(10);
    c.viewport.set({ width: 800, height: 600 });
    expect(c.ringHud()).toBeFalse();
  });
});
