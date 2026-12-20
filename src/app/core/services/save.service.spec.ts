import { TestBed } from '@angular/core/testing';

import { newGameState } from '../data/starter';
import { editConstellation } from '../rules/constellation';
import { decodeSaveText, encodeSaveCode, makeEnvelope } from '../rules/account';
import { prepare, SaveService } from './save.service';

describe('SaveService', () => {
  let service: SaveService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(SaveService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});

describe('Constellation saves', () => {
  it('round-trips active and inactive builds and keeps old v6 saves unallocated', async () => {
    const state = newGameState();
    expect(prepare(state)!.heroes[0].constellation).toBeUndefined();
    let hero = editConstellation(state.heroes[0], { path: 'cygnus', rank: 5 });
    hero = editConstellation(hero, { page: 2 });
    hero = editConstellation(hero, { path: 'orion', rank: 4 });
    state.heroes[0] = hero;
    const decoded = await decodeSaveText(await encodeSaveCode(makeEnvelope(state)));
    expect(decoded.ok).toBeTrue();
    if (decoded.ok) {
      const saved = prepare(decoded.envelope.state)!;
      expect(saved.heroes[0].constellation).toEqual(hero.constellation);
      expect(saved.heroes[1].constellation).toBeUndefined();
    }
  });

  it('refunds an invalid page on import without discarding the hero or the save', () => {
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
