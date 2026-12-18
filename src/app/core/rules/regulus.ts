import { KINDS, STATS } from '../data/artifacts';
import { Raid, RAID_BONUSES, RAID_LIMIT, RAID_MILESTONES } from '../data/regulus';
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
  const materials = { dust: tier.dust, essence: 0 };
  const gift = RAID_MILESTONES[wins - 1];
  materials[gift.kind] += gift.amount;
  const roll = rng();
  let threshold = 0;
  for (const bonus of RAID_BONUSES) {
    threshold += bonus.chance;
    if (roll >= threshold / 100) continue;
    if (bonus.kind === 'relic') add(bonus.stars);
    else materials[bonus.kind] += bonus.amount;
    break;
  }
  const { dust, essence } = materials;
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
