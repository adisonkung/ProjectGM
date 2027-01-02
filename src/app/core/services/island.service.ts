import { computed, inject, Injectable } from '@angular/core';
import { AirshipLook, normalizeAirship } from '../../island/airship-art';
import { buy, chooseMainHero, collect, dressAirship, fillStations, leaveStation, raiseStation, seenEvents, seenMerchant, station, syncTower, transmute } from '../actions/island';
import { IslandVisitView, PlayerIsland } from '../models/island';
import { islandVisitView, normalizeIsland } from '../rules/island';
import { SaveService } from './save.service';

/** Home Island state on the saved game (rules in core/rules/island.ts) */
@Injectable({ providedIn: 'root' })
export class IslandService {
  private readonly save = inject(SaveService);

  readonly island = computed<PlayerIsland>(() => {
    const s = this.save.state();
    return s.island ?? normalizeIsland(undefined, s, this.save.now());
  });
  readonly mainHeroUid = computed(() => this.island().mainIslandHeroId);
  /**
   * "Return to Island": compare the saved snapshot with tower progress, queue new progression events, persist.
   * Returns how many events were added.
   */
  sync(): number { return this.save.do(syncTower, {}); }
  /** the event on screen has been shown */
  popEvent(): void { this.save.do(seenEvents, { n: 1 }); }
  /** "skip all" — the buildings simply appear */
  clearEvents(): void { this.save.do(seenEvents, { n: Math.max(1, this.island().pendingEvents.length) }); }
  setMainHero(uid: number): boolean { return this.save.do(chooseMainHero, { uid }); }

  // ---------------------------------------------------------------- hero stations (rules: core/rules/stations.ts)
  assignStation(id: string, uid: number, slot?: number): boolean { return this.save.do(station, { id, uid, slot }); }
  removeStation(id: string, uid: number): void { this.save.do(leaveStation, { id, uid }); }
  autoAssignStations(): void { this.save.do(fillStations, {}); }
  /** collect one / several buildings → what was gained (for the toast) */
  collectStations(ids: string[]) { return this.save.do(collect, { ids }); }
  upgradeStation(id: string): boolean { return this.save.do(raiseStation, { id }); }
  /** alchemy altar (core/rules/alchemy.ts) */
  craft(recipe: string, times: number): boolean { return this.save.do(transmute, { recipe, times }); }
  /** airship merchant (core/rules/merchant.ts) */
  buyOffer(slot: number): boolean { return this.save.do(buy, { slot }); }
  markMerchantSeen(): void { this.save.do(seenMerchant, {}); }
  /** the player's airship look (สถานีเรือเหาะ) */
  setAirship(look: AirshipLook): void { this.save.do(dressAirship, { look: normalizeAirship(look) }); }

  /** what a visitor would see (future online "Visit Island") */
  visitView(): IslandVisitView {
    const s = this.save.state();
    return islandVisitView({ ...s, island: this.island() });
  }
}
