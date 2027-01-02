import { withSwitches } from '../../../testing/switches';
import { newGameState } from '../data/starter';
import type { GameState } from '../models/game-state';
import { prepare, share } from '../rules/save';
import { Action, Unreadable } from './action';
import { ACTIONS } from './all';
import { beginFight, endFight, farmFight, towerFight } from './fights';
import { editStars } from './heroes';
import { perform } from './perform';
import { summon } from './summon';
import { fieldTeam, keepPreset } from './team';

const NOW = Date.UTC(2027, 0, 2, 5), at = { now: NOW, luck: () => .5 };
const again = <T>(x: T): T => JSON.parse(JSON.stringify(x));

describe('actions', () => {
  withSwitches('freeSummons');
  it('read only what belongs to them', () => {
    const read = <A, R>(a: Action<A, R>, raw: unknown) => { try { return a.read(raw); } catch (e) { return e instanceof Unreadable ? 'no' : e; } };
    expect(read(summon, { n: 10, rates: { 3: 1 } })).toEqual({ n: 10 });
    for (const raw of [undefined, null, [], 'x', { n: 5 }, { n: '1' }]) expect(read(summon, raw)).toBe('no');
    expect(read(editStars, { uid: 1, edit: { path: 'orion', rank: 3, free: true } })).toEqual({ uid: 1, edit: { path: 'orion', rank: 3 } });
    for (const edit of [null, {}, { page: 3 }, { path: 'sirius', rank: 1 }, { path: 'orion', rank: 99 }, { restore: { orion: 1 } }, { reset: 1 }]) expect(read(editStars, { uid: 1, edit })).toBe('no');
    expect(read(keepPreset, { i: 0, name: 'ทีมหลัก' })).toEqual({ i: 0, name: 'ทีมหลัก', team: undefined });
    expect(read(keepPreset, { i: 3 })).toBe('no');
  });

  it('change nothing in place: the state before is still the state before', () => {
    const s = newGameState(), before = again(s);
    const r = perform(s, [{ do: 'summon', args: { n: 10 } }, { do: 'island.name', args: { name: 'เกาะ' } }, { do: 'team.set', args: { team: [] } }, { do: 'mission.login', args: {} }], n => ACTIONS.get(n), at);
    expect(r.outcomes.map(o => o.done)).toEqual([true, true, true, true]);
    expect(again(s)).toEqual(before);
    expect([r.state.island!.name, r.state.team.length, r.state.missions!.daily!.counts.SUMMON]).toEqual(['เกาะ', 0, 10]);
  });

  it('a save that was played comes out of storage as it went in', () => {
    let s = newGameState();
    s = perform({ ...s, cleared: 10, guild: { id: '12345', name: 'กิลด์เรา', crest: 1, role: 'LEADER', joinedAt: NOW, coins: 5 } }, [{ do: 'guild.checkIn' }, { do: 'island.sync' }, { do: 'station.auto' }, { do: 'summon', args: { n: 10 } }, { do: 'island.name', args: { name: 'เกาะ' } }, { do: 'hero.stars', args: { uid: 1, edit: { path: 'orion', rank: 4 } } }, { do: 'merchant.seen' }], n => ACTIONS.get(n), at).state;
    const once = prepare(again(s), NOW)!, twice = prepare(again(once), NOW + 1000)!;
    expect(again(twice)).toEqual(again(once));
    expect(again(once).heroes).toEqual(again(s).heroes);
    expect([again(once).guild, again(once).guildDay, s.guild!.coins > 5]).toEqual([again(s).guild, again(s).guildDay, true]);
    const crews = (x: GameState) => Object.entries(x.island!.stations!).map(([id, st]) => [id, st.uids, st.since]);
    expect(crews(once)).toEqual(crews(s));
    expect(crews(s).some(c => (c[1] as number[]).length > 0)).toBeTrue();
  });

  it('a team holds only heroes of this player, on the field, once', () => {
    const s = newGameState();
    const team = (...t: [number, number, number][]) => fieldTeam.run(s, { team: t.map(([uid, r, c]) => ({ uid, r, c })) }, at)[0].team.map(x => x.uid);
    expect(team([1, 0, 0], [2, 1, 1])).toEqual([1, 2]);
    expect(team([1, 0, 0], [1, 1, 1], [999, 2, 2], [3, 0, 0], [4, 50, 0])).toEqual([1]);
  });

  it('a fight is paid once, and only when it began', () => {
    let s: GameState = newGameState(), ok: boolean;
    const win = { id: towerFight(1, 'normal'), win: true, deaths: 0, time: 60, mode: undefined }, later = { now: NOW + 60_000, luck: at.luck };
    expect(endFight.run(s, win, at)).toEqual([s, null]);
    [s, ok] = beginFight.run(s, { id: towerFight(2, 'normal') }, at);
    expect([ok, s.run]).withContext('the second floor is still closed').toEqual([false, undefined]);
    expect(beginFight.run(s, { id: farmFight('hunt_5') }, at)[1]).toBeFalse();
    [s, ok] = beginFight.run(s, { id: win.id }, at);
    expect([ok, s.run!.team]).toEqual([true, s.team.map(t => t.uid)]);
    const [paid, spoils] = endFight.run(s, win, later);
    expect([paid.cleared, paid.run, !!spoils!.breakdown]).toEqual([1, undefined, true]);
    expect(endFight.run(paid, win, later)[1]).toBeNull();
    const [no, nothing] = endFight.run(s, { ...win, time: .5 }, later);
    expect([no.cleared, no.run, nothing]).withContext('half a second').toEqual([0, undefined, null]);
    expect(endFight.run(s, { ...win, win: false }, later)[1]!.breakdown).toBeNull();
  });
});

describe('share', () => {
  it('keeps every part that did not change, so the page draws only what did', () => {
    const s = newGameState(), next = again({ ...s, gold: 7, heroes: s.heroes.map((h, i) => (i === 2 ? { ...h, level: 5 } : h)) }), r = share(s, next);
    expect(r).toEqual(next);
    expect([r.team === s.team, r.island === s.island, r.heroes === s.heroes, r.heroes[0] === s.heroes[0], r.heroes[2] === s.heroes[2]]).toEqual([true, true, false, true, false]);
    expect(share(s, again(s))).toBe(s);
    expect(share([1, 2, 3], [1, 2])).toEqual([1, 2]);
    expect(share({ a: 1 } as object, { b: 1 })).toEqual({ b: 1 });
  });
});
