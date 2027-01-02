import '../../../testing/legacy-roster';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router, UrlTree } from '@angular/router';
import { signal } from '@angular/core';
import { islandNamedGuard, welcomeGuard } from '../../app.routes';
import { CloudService } from '../services/cloud.service';
import { newGameState } from '../data/starter';
import { GameState } from '../models/game-state';
import { AccountService } from '../services/account.service';
import { SaveService } from '../services/save.service';
import { migrate } from './save';
import { normalizeIsland } from './island';
import {
  checksum, ISLAND_NAME_MAX, islandNameError, makeEnvelope, nameLength, needsIslandName,
  normalizeIslandName, setIslandName, suggestIslandName,
} from './account';

const named = (name = 'เกาะดารา'): GameState => {
  const s = newGameState();
  return setIslandName(s, name)!;
};

describe('Account — island name', () => {
  it('normalizes whitespace / invisible characters and counts Thai marks with their letter', () => {
    expect(normalizeIslandName('  เกาะ   ดารา ​ ')).toBe('เกาะ ดารา');
    expect(nameLength('ดาวน้ำ')).toBe(4); // ด า ว น้ำ — tone mark + sara am ride on น (one grapheme)
    expect(nameLength('Sky')).toBe(3);
  });

  it('validates length (2–16 visible characters), allowed characters and at least one letter/digit', () => {
    expect(islandNameError('')).toBeTruthy();
    expect(islandNameError('ก')).toContain('สั้น');
    expect(islandNameError('ก'.repeat(ISLAND_NAME_MAX))).toBeNull();
    expect(islandNameError('ก'.repeat(ISLAND_NAME_MAX + 1))).toContain('ยาว');
    expect(islandNameError('<script>')).toBeTruthy();
    expect(islandNameError('--__')).toBeTruthy();
    expect(islandNameError("Moon's Isle-2")).toBeNull();
    expect(islandNameError('เกาะมรกตลอยฟ้า')).toBeNull();
  });

  it('a new game has no name → needs naming; setIslandName stores the normalized name', () => {
    const s = newGameState();
    expect(needsIslandName(s)).toBeTrue();
    expect(setIslandName(s, 'x')).toBeNull();
    const n = setIslandName(s, '  เกาะ  ดารา ')!;
    expect(n.island!.name).toBe('เกาะ ดารา');
    expect(needsIslandName(n)).toBeFalse();
  });

  it('suggestions are always valid names', () => {
    for (let i = 0; i < 50; i++) expect(islandNameError(suggestIslandName())).withContext(suggestIslandName()).toBeNull();
  });

  it('the name survives save → load (migrate / normalizeIsland); an invalid stored name is dropped', () => {
    const s = named('Sky Haven');
    const back = migrate(JSON.parse(JSON.stringify(s)))!;
    expect(back.island!.name).toBe('Sky Haven');
    const bad = normalizeIsland({ ...s.island!, name: '<<>>' }, s);
    expect(bad.name).toBeUndefined();
  });
});

describe('Account — the save on its way to the server', () => {
  it('carries the name, the whole state and the legacy save id', () => {
    const s = named(), env = makeEnvelope(s, new Date('2026-09-28T10:00:00Z'));
    expect(env).toEqual({ app: 'summon-tower', format: 1, exportedAt: '2026-09-28T10:00:00.000Z', islandName: 'เกาะดารา', state: s });
    expect(checksum(JSON.stringify(s))).toBe(checksum(JSON.stringify(s)));
    expect(checksum('a')).not.toBe(checksum('b'));
  });
});

describe('Account — service / guards', () => {
  let save: SaveService;
  let account: AccountService;
  const mayPlay = signal(true);
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: CloudService, useValue: { ready: () => Promise.resolve(), mayPlay } }] });
    mayPlay.set(true);
    save = TestBed.inject(SaveService);
    account = TestBed.inject(AccountService);
    save.reset();
  });

  const run = (g: typeof islandNamedGuard) => TestBed.runInInjectionContext(() => g({} as never, {} as never)) as Promise<boolean | UrlTree>;
  const url = (r: boolean | UrlTree) => (r instanceof UrlTree ? TestBed.inject(Router).serializeUrl(r) : r);

  it('unnamed island → every game route goes to /welcome; named → /welcome goes home', async () => {
    expect(url(await run(islandNamedGuard))).toBe('/welcome');
    expect(url(await run(welcomeGuard))).toBeTrue();
    expect(account.setName('เกาะดารา')).toBeTrue();
    expect(url(await run(islandNamedGuard))).toBeTrue();
    expect(url(await run(welcomeGuard))).toBe('/home');
  });

  it('a server that wants a code first: every page leads to the title, which asks for it', async () => {
    mayPlay.set(false);
    for (const guard of [islandNamedGuard, welcomeGuard]) expect(url(await run(guard))).toBe('/');
  });
});
