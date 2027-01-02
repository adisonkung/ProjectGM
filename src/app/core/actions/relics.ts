import { KINDS, STATS } from '../data/artifacts';
import { changeRelic } from '../rules/artifacts';
import { action, list, maybe, oneOf, Read, shape, uid } from './action';

export type RelicStep = Parameters<typeof changeRelic>[2];
/** What only the server may do, because it is luck. `seed` (test items) is not read from anybody: it works in `ng serve` alone */
export const relicLuck = (act: RelicStep): boolean => act.op === 'seed' || act.op === 'fuse' || act.op === 'reroll';

const one = shape({ op: oneOf('equip', 'remove', 'lock', 'enhance', 'salvage', 'reroll', 'keep', 'accept'), id: uid, choice: maybe(oneOf(...STATS)) });
const act: Read<RelicStep> = raw => {
  switch ((raw as { op?: unknown } | null)?.op) {
    case 'wish': return { op: 'wish', kind: shape({ kind: oneOf(...KINDS) })(raw).kind };
    case 'fuse': return { op: 'fuse', ids: shape({ ids: list(uid, 3) })(raw).ids };
    default: return one(raw);
  }
};

export const relic = action('relic', shape({ uid, act }), (s, a, at) => {
  const { state, ...out } = changeRelic(s, a.uid, a.act, at.luck);
  return [state, out];
});
