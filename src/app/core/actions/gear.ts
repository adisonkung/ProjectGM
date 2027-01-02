import type { GameState } from '../models/game-state';
import type { EquipmentInstance } from '../models/equipment';
import { SLOTS } from '../data/equipment';
import { EQUIPMENT_TIERS, ORDINARY_SLOTS, SET_IDS } from '../data/equipment-patch-one';
import { craftTierBatch, dismantle, dismantleMany, equip, EquipError, sell, setLocked, unequipSlot, upgradeTo } from '../rules/equipment';
import { action, count, flag, list, oneOf, shape, uid, whole } from './action';

type Step = readonly [GameState, EquipError | null];
const step = (s: GameState, r: { state: GameState } | { error: EquipError }): Step => ('error' in r ? [s, r.error] : [r.state, null]);
const slot = oneOf(...SLOTS), id = uid;

/** these answer null when it was done, otherwise why not */
export const wearGear = action('gear.equip', shape({ uid, id }), (s, a) => step(s, equip(s, a.uid, a.id)));
export const takeOffGear = action('gear.unequip', shape({ uid, slot }), (s, a): Step => [unequipSlot(s, a.uid, a.slot), null]);
export const lockGear = action('gear.lock', shape({ id, locked: flag }), (s, a) => step(s, setLocked(s, a.id, a.locked)));
export const sellGear = action('gear.sell', shape({ id }), (s, a) => step(s, sell(s, a.id)));
export const breakGear = action('gear.dismantle', shape({ ids: list(id, 5000) }), (s, a) => step(s, a.ids.length === 1 ? dismantle(s, a.ids[0]) : dismantleMany(s, a.ids)));
/** One level. `level` = the one the player saw, so a tap that is sent twice counts once. Needs luck where a line of stats grows */
export const enhanceGear = action('gear.enhance', shape({ id, level: whole(0, 99) }), (s, a, at): readonly [GameState, EquipError | 'DONE'] => {
  const r = upgradeTo(s, a.id, a.level, a.level + 1, at.luck);
  return 'error' in r ? [s, r.error] : [count(r.state, 'GEAR_ENHANCE', at), 'DONE'];
});
/** asked: rarity and lines are luck */
export const craftGear = action('gear.craft', shape({ tier: oneOf(...EQUIPMENT_TIERS), slot: oneOf(...ORDINARY_SLOTS), set: oneOf(...SET_IDS), n: oneOf(1, 10) }),
  (s, a, at): readonly [GameState, { items: EquipmentInstance[] } | { error: EquipError }] => {
    const r = craftTierBatch(s, a.tier, a.slot, a.set, a.n, at.luck);
    return 'error' in r ? [s, r] : [count(r.state, 'GEAR_CRAFT', at, r.items.length), { items: r.items }];
  });
export const aimHunt = action('hunt.target', shape({ target: oneOf('ANY', ...SLOTS) }), (s, a) => [s.huntTarget === a.target ? s : { ...s, huntTarget: a.target }, null]);
