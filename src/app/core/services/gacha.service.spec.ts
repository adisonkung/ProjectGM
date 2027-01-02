import { SUMMON_SEALS } from '../data/summon-seals';
import { DEV_FLAGS } from '../data/dev-flags';
import { TestBed } from '@angular/core/testing';

import { SaveService } from './save.service';
import { GachaService } from './gacha.service';

describe('GachaService', () => {
  let service: GachaService;
  const flags = DEV_FLAGS as { freeSummons: boolean }, was = flags.freeSummons, paid = () => { flags.freeSummons = false; };
  afterEach(() => { flags.freeSummons = was; });

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({});
    service = TestBed.inject(GachaService);
  });

  it('spends ten standard seals atomically without touching gems or the other seal types', async () => {
    paid();
    const save = TestBed.inject(SaveService);
    save.update(s => ({...s,gems:1234,inventory:{...s.inventory,[SUMMON_SEALS.standard.id]:10,[SUMMON_SEALS.special.id]:3,[SUMMON_SEALS.aurora.id]:4}}));
    expect((await service.summon(10))?.length).toBe(10);
    expect(save.state().gems).toBe(1234);
    expect(save.state().inventory[SUMMON_SEALS.standard.id]).toBe(0);
    expect(save.state().inventory[SUMMON_SEALS.special.id]).toBe(3);
    expect(save.state().inventory[SUMMON_SEALS.aurora.id]).toBe(4);
    const committed=JSON.stringify(save.state());
    expect(await service.summon(1)).toBeNull();
    expect(JSON.stringify(save.state())).toBe(committed);
  });

  it('accepts a single seal at zero gems, and treats an absent seal balance as zero', async () => {
    paid();
    const save = TestBed.inject(SaveService);
    save.update(s=>({...s,gems:0}));
    const before=JSON.stringify(save.state());
    expect(await service.summon(1)).toBeNull();expect(JSON.stringify(save.state())).toBe(before);
    save.update(s=>({...s,inventory:{...s.inventory,[SUMMON_SEALS.standard.id]:1}}));
    expect((await service.summon(1))?.length).toBe(1);
    expect(save.state().inventory[SUMMON_SEALS.standard.id]).toBe(0);
    expect(save.state().gems).toBe(0);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
  it('has a free mode for testing, including at zero gems. It is off', async () => {
    expect(service.freeSummons).toBeFalse();
    flags.freeSummons = true;
    const save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, gems: 0 }));
    expect(service.freeSummons).toBeTrue();
    expect((await service.summon(10))?.length).toBe(10);
    expect(save.state().gems).toBe(0);
  });

  it('gives pages for gems: one or ten, ten a little cheaper, and nothing without the gems', () => {
    const save = TestBed.inject(SaveService), pages = () => save.state().inventory[SUMMON_SEALS.standard.id] ?? 0;
    save.update(s => ({ ...s, gems: 1050, inventory: {} }));
    expect(service.buyPages(10)).toBeTrue();
    expect([save.state().gems, pages()]).toEqual([150, 10]);
    expect(service.buyPages(10)).toBeFalse();
    expect(service.buyPages(1)).toBeTrue();
    expect([save.state().gems, pages()]).toEqual([50, 11]);
    expect(service.buyPages(1)).toBeFalse();
    expect([save.state().gems, pages()]).toEqual([50, 11]);
  });
});
