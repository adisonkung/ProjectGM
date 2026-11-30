import { computed, inject, Injectable } from '@angular/core';
import { EquipmentInstance, EquipmentSlot, EquipmentTier, EquipStat, GearSet, HuntTarget, OrdinarySlot, Rarity } from '../models/equipment';
import {
  compareGear, craft, craftRandom, craftTierBatch, dismantle, dismantleMany, EquipError, equip, sell, setLocked, unequipSlot, upgrade, upgradeTo,
} from '../rules/equipment';
import { SaveService } from './save.service';
import { MissionService } from './mission.service';

/** Equipment actions on the saved game (every rule lives in core/rules/equipment.ts) */
@Injectable({ providedIn: 'root' })
export class EquipmentService {
  private readonly save = inject(SaveService);
  private readonly missions = inject(MissionService);

  readonly bag = computed(() => this.save.state().equipment ?? []);
  readonly huntTarget = computed(() => {
    const target = this.save.state().huntTarget;
    return target === 'ACCESSORY' ? 'NECKLACE' : target ?? 'ANY';
  });

  private apply(r: { state: import('../models/game-state').GameState } | { error: EquipError }): EquipError | null {
    if ('error' in r) return r.error;
    this.save.update(() => r.state);
    return null;
  }

  equip(heroUid: number, id: number) { return this.apply(equip(this.save.state(), heroUid, id)); }
  unequip(heroUid: number, slot: EquipmentSlot) { this.save.update(s => unequipSlot(s, heroUid, slot)); }
  upgrade(id: number, expected?: number) {
    const state = this.save.state();
    const err = this.apply(expected === undefined ? upgrade(state, id) : upgradeTo(state, id, expected, expected + 1, Math.random));
    if (!err) this.missions.record('GEAR_ENHANCE');
    return err;
  }
  craftTierBatch(tier: EquipmentTier, slot: OrdinarySlot, set: GearSet, count: 1 | 10) {
    const result = craftTierBatch(this.save.state(), tier, slot, set, count, Math.random);
    if ('error' in result) return { error: result.error };
    this.save.update(() => result.state);
    this.missions.record('GEAR_CRAFT', result.items.length);
    return { items: result.items };
  }
  dismantle(id: number) { return this.apply(dismantle(this.save.state(), id)); }
  sell(id: number) { return this.apply(sell(this.save.state(), id)); }
  lock(id: number, locked: boolean) { return this.apply(setLocked(this.save.state(), id, locked)); }
  craft(rarity: Rarity, defId: string, main: EquipStat, rng = Math.random) {
    return this.crafted(this.apply(craft(this.save.state(), rarity, defId, main, rng)));
  }
  craftRandom(rarity: Rarity, slot: EquipmentSlot, rng = Math.random) { return this.crafted(this.apply(craftRandom(this.save.state(), rarity, slot, rng))); }
  private crafted(err: EquipError | null): EquipError | null {
    if (!err) this.missions.record('GEAR_CRAFT');
    return err;
  }
  dismantleMany(ids: readonly number[]) { return this.apply(dismantleMany(this.save.state(), ids)); }
  setHuntTarget(t: HuntTarget) { this.save.update(s => ({ ...s, huntTarget: t })); }

  compare(heroUid: number, item: EquipmentInstance) {
    const h = this.save.state().heroes.find(x => x.uid === heroUid);
    return h ? compareGear(h, item) : [];
  }
}
