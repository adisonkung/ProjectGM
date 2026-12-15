import { KINDS, STATS } from '../data/artifacts';
import { Raid, RAID_LIMIT } from '../data/regulus';
import { Relic, RelicStar } from '../models/artifact';
import { GameState } from '../models/game-state';
import { emptyVault } from './artifacts';
import { periodKey } from './missions';

export function raidWins(s: GameState, now = Date.now()): number {
  const record = s.regulus;
  return record && record.week === periodKey('weekly', now) && Number.isInteger(record.wins)
    ? Math.max(0, Math.min(RAID_LIMIT, record.wins))
    : 0;
}
export function completeRaid(s: GameState, tier: Raid, win: boolean, now = Date.now(), rng = Math.random) {
  const wins = raidWins(s, now) + 1;
  if (!win || wins > RAID_LIMIT) return { state: s, loot: null };
  const items: Relic[] = [];
  let nextItemId = s.nextItemId;
  function add(stars: RelicStar) {
    items.push({
      id: nextItemId++,
      stars,
      kind: KINDS[Math.floor(rng() * KINDS.length)],
      stat: STATS[Math.floor(rng() * STATS.length)],
      level: 0,
      locked: false,
      rolls: 0,
    });
  }
  for (let i = 0; i < tier.count; i++) {
    const roll = rng() * 100;
    add(roll < tier.rates[0] ? 3 : roll < 100 - tier.rates[2] ? 4 : 5);
  }
  let dust = tier.dust + [50, 0, 100][wins - 1],
    essence = wins === 2 ? 2 : 0;
  const bonus = rng();
  if (bonus < 0.45) dust += 50;
  else if (bonus < 0.7) dust += 100;
  else if (bonus < 0.9) add(3);
  else if (bonus < 0.98) add(4);
  else essence += 10;
  const v = s.artifacts ?? emptyVault();
  const state: GameState = {
    ...s,
    nextItemId,
    gold: s.gold + tier.gold,
    regulus: { week: periodKey('weekly', now), wins },
    artifacts: { ...v, bag: [...v.bag, ...items], dust: v.dust + dust, essence: v.essence + essence },
  };
  return { state, loot: { items, dust, essence, gold: tier.gold, wins } };
}
