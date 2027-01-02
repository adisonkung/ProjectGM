import { gameTime } from '../../../testing/game-time';
import { newGameState } from '../data/starter';
import { RAID_BONUSES, RAIDS } from '../data/regulus';
import { completeRaid, raidWins } from './regulus';
import { prepare } from './save';

describe('Regulus weekly vault', () => {
  const sunday = gameTime(2026, 11, 6, 23, 59);
  it('shares three wins across tiers and resets Monday without charging losses', () => {
    let s = newGameState();
    expect(completeRaid(s, RAIDS[2], false, sunday).state).toBe(s);
    const gold = s.gold,
      first = s.nextItemId;
    for (const tier of RAIDS) s = completeRaid(s, tier, true, sunday, () => 0).state;
    expect(raidWins(s, sunday)).toBe(3);
    expect(s.gold).toBe(gold + 60000);
    expect(s.artifacts!.dust).toBe(1050);
    expect(s.artifacts!.essence).toBe(2);
    expect(s.artifacts!.bag.map((a) => a.id)).toEqual(Array.from({ length: 9 }, (_, i) => first + i));
    const loaded = prepare(JSON.parse(JSON.stringify(s)))!;
    expect(completeRaid(loaded, RAIDS[0], true, sunday).state).toBe(loaded);
    expect(raidWins(loaded, sunday + 60000)).toBe(0);
    expect(completeRaid(loaded, RAIDS[0], true, sunday + 60000).loot?.wins).toBe(1);
  });
  it('pays exactly one listed bonus at the original roll boundaries', () => {
    expect(RAID_BONUSES.reduce((sum, item) => sum + item.chance, 0)).toBe(100);
    const reward = (roll: number) => {
      const loot = completeRaid(newGameState(), RAIDS[0], true, sunday, () => roll).loot!;
      return [loot.dust, loot.essence, ...loot.items.slice(2).map(item => item.stars)];
    };
    // One Normal clear gives 150 base dust and 50 from the first milestone.
    expect(reward(.44999)).toEqual([250, 0]);
    expect(reward(.45)).toEqual([300, 0]);
    expect(reward(.7)).toEqual([200, 0, 3]);
    expect(reward(.9)).toEqual([200, 0, 4]);
    expect(reward(.98)).toEqual([200, 10]);
  });
  it('rolls each base item plus only one bonus, and never rolls five stars on normal', () => {
    for (const tier of RAIDS) {
      const loot = completeRaid(newGameState(), tier, true, sunday, () => 0.9999).loot!;
      expect(loot.items.length).toBe(tier.count);
      expect(loot.items.every((a) => a.stars === (tier.id === 'normal' ? 4 : 5))).toBeTrue();
      expect(loot.essence).toBe(10);
    }
    expect(completeRaid(newGameState(), RAIDS[1], true, sunday, () => 0.95).loot?.items.map((a) => a.stars)).toEqual([
      4, 4, 4, 4,
    ]);
  });
});
