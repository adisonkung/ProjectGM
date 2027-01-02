import { TestBed } from '@angular/core/testing';

import { newGameState } from '../data/starter';
import { editConstellation } from '../rules/constellation';
import { makeEnvelope } from '../rules/account';
import { SaveService } from './save.service';
import { prepare } from '../rules/save';

describe('SaveService', () => {
  let service: SaveService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(SaveService);
  });

  it('touches the device only where nobody can sign in, and leaves nothing when that changes', () => {
    const KEY = 'projectgm-save-v1', had = localStorage.getItem(KEY);
    try {
      localStorage.removeItem(KEY);
      service.update(s => ({ ...s, gems: 123 }));
      TestBed.flushEffects();
      expect(localStorage.getItem(KEY)).toBeNull();
      service.here.set(true);
      TestBed.flushEffects();
      expect(JSON.parse(localStorage.getItem(KEY)!).gems).toBe(123);
      service.forget();
      service.update(s => ({ ...s, gems: 124 }));
      TestBed.flushEffects();
      expect(localStorage.getItem(KEY)).toBeNull();
    } finally { if (had) localStorage.setItem(KEY, had); }
  });

  it('refuses a save that is too old or broken, and keeps the one it has', () => {
    service.update(s => ({ ...s, gems: 55 }));
    expect(service.adopt({ version: 2, heroes: [] }, 0)).toBeFalse();
    expect(service.adopt({ version: 6, heroes: 'nope' }, 0)).toBeFalse();
    expect(service.state().gems).toBe(55);
    expect(service.adopt({ ...newGameState(), gems: 56 }, 0)).toBeTrue();
    expect(service.state().gems).toBe(56);
  });
});

describe('Constellation saves', () => {
  it('round-trips active and inactive builds and keeps old v6 saves unallocated', () => {
    const state = newGameState();
    expect(prepare(state)!.heroes[0].constellation).toBeUndefined();
    let hero = editConstellation(state.heroes[0], { path: 'cygnus', rank: 5 });
    hero = editConstellation(hero, { page: 2 });
    hero = editConstellation(hero, { path: 'orion', rank: 4 });
    state.heroes[0] = hero;
    const saved = prepare(JSON.parse(JSON.stringify(makeEnvelope(state))).state)!;
    expect(saved.heroes[0].constellation).toEqual(hero.constellation);
    expect(saved.heroes[1].constellation).toBeUndefined();
  });

  it('refunds an invalid page on load without discarding the hero or the save', () => {
    const s = newGameState();
    const h = editConstellation(s.heroes[0], { path: 'draco', rank: 6 });
    h.constellation!.pages[1].orion = -1;
    s.heroes[0] = h;
    const loaded = prepare(s)!;
    expect(loaded.heroes.length).toBe(s.heroes.length);
    expect(loaded.heroes[0].constellation!.pages[0].draco).toBe(6);
    expect(loaded.heroes[0].constellation!.pages[1].orion).toBe(0);
  });
});
