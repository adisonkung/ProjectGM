import { withSwitches } from '../../../testing/switches';
import { newGameState } from '../data/starter';
import { HERO_BY_ID } from '../data/heroes';
import { prepare } from './save';
import { changeRelic, reconcileRelics } from './artifacts';
import { heroStats } from './stats';
import { combatModifiers } from './progression';
import { RELIC_CAP } from '../data/artifacts';

describe('Artifact vault', () => {
  withSwitches('bagTestSeed');
  function setup() {
    const s = newGameState();
    return changeRelic(s, 1, { op: 'seed' }, () => 0).state;
  }
  it('keeps old saves and rolls five stats uniformly by bucket', () => {
    expect(prepare(newGameState())?.artifacts).toBeUndefined();
    expect(
      [0, 0.2, 0.4, 0.6, 0.8].map(
        (x) => changeRelic(newGameState(), 1, { op: 'seed' }, () => x).state.artifacts!.bag[0].stat,
      ),
    ).toEqual(['atk', 'hp', 'def', 'critChance', 'critDamage']);
  });
  it('charges only successful upgrades, swaps and blocks same-kind equipment in the party', () => {
    let s = setup();
    const a = s.artifacts!.bag[0],
      h = s.heroes[0],
      t = HERO_BY_ID[h.templateId];
    const before = heroStats(t, h);
    s = changeRelic(s, 1, { op: 'equip', id: a.id }).state;
    for (let i = 0; i < 5; i++) s = changeRelic(s, 1, { op: 'enhance', id: a.id }).state;
    expect(heroStats(t, s.heroes[0]).atk - before.atk).toBe(6);
    expect(s.artifacts!.dust).toBe(1725);
    expect(changeRelic(s, 1, { op: 'enhance', id: a.id }).state).toBe(s);
    expect(changeRelic(s, 2, { op: 'equip', id: 13 }).state).toBe(s);
    expect(changeRelic(s, 1, { op: 'salvage', id: a.id }).state).toBe(s);
    s = changeRelic(s, 6, { op: 'equip', id: 13 }).state;
    s = reconcileRelics({ ...s, team: [...s.team.slice(0, 4), { uid: 6, r: 0, c: 0 }] });
    expect(s.heroes[5].artifact).toBeUndefined();
    expect(s.artifacts!.bag.some((x) => x.id === 13)).toBeTrue();
    expect(prepare(JSON.parse(JSON.stringify(s)))?.heroes[0].artifact?.level).toBe(5);
    s = changeRelic(s, 1, { op: 'equip', id: 2 }).state;
    expect(s.artifacts!.bag.some((x) => x.id === 1)).toBeTrue();
    expect(combatModifiers(s.heroes[0]).artifact?.kind).toBe('eternal_aegis');
  });
  it('persists a pending reroll and offers an explicit choice on roll 5', () => {
    let s = setup();
    for (let i = 0; i < 4; i++) {
      s = changeRelic(s, 1, { op: 'reroll', id: 25 }, () => 0).state;
      expect(changeRelic(s, 1, { op: 'reroll', id: 25 }).state).toBe(s);
      s = changeRelic(prepare(JSON.parse(JSON.stringify(s)))!, 1, { op: 'keep', id: 25 }).state;
    }
    expect(changeRelic(s, 1, { op: 'reroll', id: 25 }).state).toBe(s);
    s = changeRelic(s, 1, { op: 'reroll', id: 25, choice: 'hp' }).state;
    s = changeRelic(s, 1, { op: 'accept', id: 25 }).state;
    expect(s.artifacts!.bag[24].stat).toBe('hp');
    expect(s.artifacts!.essence).toBe(0);
  });
  it('prevents duplicate material IDs, locked salvage, invalid saves and unaffordable transactions', () => {
    let s = setup();
    expect(changeRelic(s, 1, { op: 'fuse', ids: [26, 26] }).state).toBe(s);
    s = changeRelic(s, 1, { op: 'lock', id: 26 }).state;
    expect(changeRelic(s, 1, { op: 'fuse', ids: [26, 27] }).state).toBe(s);
    expect(changeRelic(s, 1, { op: 'salvage', id: 26 }).state).toBe(s);
    s.artifacts!.dust = 0;
    expect(changeRelic(s, 1, { op: 'enhance', id: 26 }).state).toBe(s);
    s.artifacts!.bag.push(s.artifacts!.bag[0]);
    expect(prepare(s)).toBeNull();
  });
  it('uses independent pity counters, preserves misses on wish changes and shares tier 5 with reforge', () => {
    let s = setup();
    for (const item of s.artifacts!.bag) item.level = RELIC_CAP;
    s.artifacts!.pity[4] = 4;
    s = changeRelic(s, 1, { op: 'fuse', ids: [1, 2, 3] }, () => 0.99).state;
    expect(s.artifacts!.bag.at(-1)?.kind).toBe('dragon_pearl');
    expect(s.artifacts!.pity[4]).toBe(0);
    s = changeRelic(s, 1, { op: 'fuse', ids: [13, 14, 15] }, () => 0.99).state;
    expect(s.artifacts!.pity[5]).toBe(1);
    s = changeRelic(s, 1, { op: 'wish', kind: 'moon_chalice' }).state;
    expect(s.artifacts!.pity[5]).toBe(1);
    s.artifacts!.pity[5] = 7;
    s = changeRelic(s, 1, { op: 'fuse', ids: [25, 26] }, () => 0.99).state;
    expect(s.artifacts!.bag.at(-1)).toEqual(jasmine.objectContaining({ kind: 'moon_chalice', level: 0, stars: 5 }));
    expect(s.artifacts!.pity[5]).toBe(0);
  });

  it('grants each family at all tiers and uses the full-pool wish rates', () => {
    const s = setup();
    expect(s.artifacts!.bag.length).toBe(36);
    expect(new Set(s.artifacts!.bag.map((a) => a.kind + ':' + a.stars)).size).toBe(36);
    for (const a of s.artifacts!.bag) a.level = RELIC_CAP;
    const roll = (ids: number[], chance: number) =>
      changeRelic(s, 1, { op: 'fuse', ids }, () => chance).state.artifacts!.bag.at(-1)!.kind;
    expect(roll([1, 2, 3], 0.299)).toBe('dragon_pearl');
    expect(roll([1, 2, 3], 0.3)).not.toBe('dragon_pearl');
    expect(roll([26, 27], 0.249)).toBe('dragon_pearl');
    expect(roll([26, 27], 0.25)).not.toBe('dragon_pearl');
    expect(prepare(s)).toBeTruthy();
  });
});
