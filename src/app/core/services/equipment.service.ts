import { computed, inject, Injectable } from '@angular/core';
import { aimHunt, breakGear, craftGear, enhanceGear, lockGear, sellGear, takeOffGear, wearGear } from '../actions/gear';
import { EquipmentInstance, EquipmentSlot, EquipmentTier, GearSet, HuntTarget, OrdinarySlot } from '../models/equipment';
import { compareGear, EquipError, growsLine } from '../rules/equipment';
import { SaveService } from './save.service';

/** the server did not do it, or nobody wanted to wait for it any longer */
export type NoAnswer = 'NO_ANSWER';

/** Equipment actions on the saved game (every rule lives in core/rules/equipment.ts) */
@Injectable({ providedIn: 'root' })
export class EquipmentService {
  private readonly save = inject(SaveService);

  readonly bag = computed(() => this.save.state().equipment ?? []);
  readonly huntTarget = computed(() => {
    const target = this.save.state().huntTarget;
    return target === 'ACCESSORY' ? 'NECKLACE' : target ?? 'ANY';
  });

  equip(heroUid: number, id: number) { return this.save.do(wearGear, { uid: heroUid, id }); }
  unequip(heroUid: number, slot: EquipmentSlot): void { this.save.do(takeOffGear, { uid: heroUid, slot }); }
  /** One level, at once; only the server knows which line of stats grows. null = done */
  async upgrade(item: EquipmentInstance): Promise<EquipError | NoAnswer | null> {
    const args = { id: item.instanceId, level: item.upgradeLevel };
    const r = growsLine(item) ? await this.save.ask(enhanceGear, args) : this.save.do(enhanceGear, args);
    return r === 'DONE' ? null : r ?? 'NO_ANSWER';
  }
  async craftTierBatch(tier: EquipmentTier, slot: OrdinarySlot, set: GearSet, count: 1 | 10): Promise<{ items: EquipmentInstance[]; error?: undefined } | { error: EquipError | NoAnswer }> {
    return await this.save.ask(craftGear, { tier, slot, set, n: count }) ?? { error: 'NO_ANSWER' };
  }
  dismantle(id: number) { return this.save.do(breakGear, { ids: [id] }); }
  dismantleMany(ids: readonly number[]) { return this.save.do(breakGear, { ids: [...ids] }); }
  sell(id: number) { return this.save.do(sellGear, { id }); }
  lock(id: number, locked: boolean) { return this.save.do(lockGear, { id, locked }); }
  setHuntTarget(target: HuntTarget): void { this.save.do(aimHunt, { target }); }

  compare(heroUid: number, item: EquipmentInstance) {
    const h = this.save.state().heroes.find(x => x.uid === heroUid);
    return h ? compareGear(h, item) : [];
  }
}
