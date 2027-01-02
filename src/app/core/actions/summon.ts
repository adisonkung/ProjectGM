import { DEV_FLAGS } from '../data/dev-flags';
import { PAGE_PACKS, SUMMON_SEALS, SUMMON_SEAL_COST } from '../data/summon-seals';
import { pull } from '../rules/stars';
import { action, count, done, oneOf, shape } from './action';

/** standard summon, asked: new heroes join, duplicates become Hero Memory. null = not enough seals */
export const summon = action('summon', shape({ n: oneOf(1, 10) }), (s, { n }, at) => {
  const r = pull(s, n, at.luck, { free: DEV_FLAGS.freeSummons, itemCost: { itemId: SUMMON_SEALS.standard.id, count: n === 10 ? SUMMON_SEAL_COST.multi : SUMMON_SEAL_COST.single } });
  return r ? [count(r.state, 'SUMMON', at, r.results.length), r.results] : [s, null];
});

/** gems for pages of the standard summon */
export const buyPages = action('summon.pages', shape({ pages: oneOf(1, 10) }), (s, { pages }) => {
  const { id } = SUMMON_SEALS.standard, price = PAGE_PACKS.find(p => p.pages === pages)!.gems;
  return done(s, s.gems < price ? null : { ...s, gems: s.gems - price, inventory: { ...s.inventory, [id]: (s.inventory[id] ?? 0) + pages } });
});
