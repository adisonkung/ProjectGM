import type { GameState } from '../models/game-state';
import type { PlayerIsland } from '../models/island';
import { AirshipLook, normalizeAirship } from '../../island/airship-art';
import { craft } from '../rules/alchemy';
import { normalizeIsland, setMainHero, syncIsland } from '../rules/island';
import { buyOffer, markMerchantSeen } from '../rules/merchant';
import { assignHero, autoAssign, collectStations, removeHero, upgradeStation } from '../rules/stations';
import { action, count, done, list, maybe, nothing, Read, shape, text, uid, whole } from './action';

type Here = GameState & { island: PlayerIsland };
/** the island is made with the save; only a broken save has none */
const at0 = (s: GameState, now: number): Here => (s.island ? s as Here : { ...s, island: normalizeIsland(undefined, s, now) });
const building = text(40);

/** back on the island: what the tower opened meanwhile. Answers how many events wait now */
export const syncTower = action('island.sync', nothing, (s, _, at) => {
  const h = at0(s, at.now), r = syncIsland(h.island, s.cleared);
  return [r.events.length || !s.island ? { ...h, island: r.island } : s, r.events.length];
});
/** the first event was shown, or all of them */
export const seenEvents = action('island.seen', shape({ n: whole(1, 1000) }), (s, { n }) =>
  [s.island?.pendingEvents.length ? { ...s, island: { ...s.island, pendingEvents: s.island.pendingEvents.slice(n) } } : s, null]);
export const chooseMainHero = action('island.hero', shape({ uid }), (s, a, at) => {
  const h = at0(s, at.now), island = setMainHero(h.island, s.heroes, a.uid);
  return done(s, island && { ...h, island });
});

export const station = action('station.assign', shape({ id: building, uid, slot: maybe(whole(0, 9)) }), (s, a, at) => done(s, assignHero(at0(s, at.now), a.id, a.uid, at.now, a.slot)));
export const leaveStation = action('station.remove', shape({ id: building, uid }), (s, a, at) => done(s, removeHero(at0(s, at.now), a.id, a.uid, at.now)));
export const fillStations = action('station.auto', nothing, (s, _, at) => done(s, autoAssign(at0(s, at.now), at.now)));
export const raiseStation = action('station.upgrade', shape({ id: building }), (s, a, at) => done(s, upgradeStation(at0(s, at.now), a.id, at.now)));
/** one or several buildings. Answers what really landed in the bag (whole items; smaller fractions wait) */
export const collect = action('station.collect', shape({ ids: list(building, 20) }), (s, a, at) => {
  const r = collectStations(at0(s, at.now), [...new Set(a.ids)], at.now);
  const items = Object.entries(r.state.inventory).map(([itemId, n]) => ({ itemId, count: n - (s.inventory[itemId] ?? 0) })).filter(x => x.count > 0);
  const some = r.gained.length > 0 || r.gold > 0 || r.exp > 0;
  return [some ? count(r.state, 'STATION_COLLECT', at) : r.state, { items, gold: r.gold, exp: r.exp, partial: r.gained.length > 0 }];
});

export const transmute = action('alchemy', shape({ recipe: text(), times: whole(1, 1_000_000) }), (s, a, at) => {
  const next = craft(s, a.recipe, a.times);
  return done(s, next && count(next, 'ALCHEMY', at, a.times));
});
export const buy = action('merchant.buy', shape({ slot: whole(0, 20) }), (s, a, at) => {
  const next = buyOffer(at0(s, at.now), a.slot, at.now);
  return done(s, next && count(next, 'MERCHANT_BUY', at));
});
export const seenMerchant = action('merchant.seen', nothing, (s, _, at) => [markMerchantSeen(at0(s, at.now), at.now), null]);

/** the rule puts a known part in the place of an unknown one */
const look: Read<AirshipLook> = raw => normalizeAirship(raw);
export const dressAirship = action('airship', shape({ look }), (s, a, at) => { const h = at0(s, at.now); return [{ ...h, island: { ...h.island, airship: a.look } }, null]; });
