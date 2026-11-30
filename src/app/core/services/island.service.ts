import { computed, inject, Injectable } from '@angular/core';
import { IslandVisitView, PlayerIsland } from '../models/island';
import { islandVisitView, normalizeIsland, setMainHero, setTheme, syncIsland } from '../rules/island';
import { SaveService } from './save.service';
import { MissionService } from './mission.service';
import { assignHero, autoAssign, collectStations, removeHero, upgradeStation } from '../rules/stations';
import { craft } from '../rules/alchemy';
import { AirshipLook, normalizeAirship } from '../../island/airship-art';
import { buyOffer, markMerchantSeen } from '../rules/merchant';

/** Home Island state on the saved game (rules in core/rules/island.ts) */
@Injectable({ providedIn: 'root' })
export class IslandService {
  private readonly save = inject(SaveService);
  private readonly missions = inject(MissionService);

  readonly island = computed<PlayerIsland>(() => {
    const s = this.save.state();
    return s.island ?? normalizeIsland(undefined, s);
  });
  readonly mainHeroUid = computed(() => this.island().mainIslandHeroId);
  /** the Sky City is the default home map; 'classic' = the procedural forest island with cosmetic themes */
  readonly isCity = computed(() => this.island().map !== 'classic');

  setMap(map: 'city' | 'classic'): void {
    this.save.update(st => {
      const isl = st.island ?? this.island();
      const { map: _old, ...rest } = isl;
      return { ...st, island: map === 'classic' ? { ...rest, map: 'classic' } : rest };
    });
  }

  /**
   * "Return to Island": compare the saved snapshot with tower progress, queue new progression events, persist.
   * Returns how many events were added.
   */
  sync(): number {
    const s = this.save.state();
    const r = syncIsland(this.island(), s.cleared);
    if (r.events.length || !s.island) this.save.update(st => ({ ...st, island: r.island }));
    return r.events.length;
  }

  /** the event on screen has been shown */
  popEvent(): void {
    this.save.update(st => (st.island ? { ...st, island: { ...st.island, pendingEvents: st.island.pendingEvents.slice(1) } } : st));
  }

  /** "skip all" — the buildings simply appear */
  clearEvents(): void {
    this.save.update(st => (st.island ? { ...st, island: { ...st.island, pendingEvents: [] } } : st));
  }

  setMainHero(uid: number): boolean {
    const s = this.save.state();
    const next = setMainHero(this.island(), s.heroes, uid);
    if (next) this.save.update(st => ({ ...st, island: next }));
    return !!next;
  }

  /** a cosmetic theme belongs to the classic island — choosing one switches the map to classic */
  setTheme(themeId: string): boolean {
    const next = setTheme(this.island(), themeId);
    if (next) this.save.update(st => ({ ...st, island: { ...next, map: 'classic' } }));
    return !!next;
  }

  // ---------------------------------------------------------------- hero stations (rules: core/rules/stations.ts)
  /** island must exist in the save before a station changes */
  private ensureIsland(): void {
    if (!this.save.state().island) this.save.update(st => ({ ...st, island: this.island() }));
  }
  assignStation(buildingId: string, uid: number, slot?: number): boolean {
    this.ensureIsland();
    const next = assignHero(this.save.state(), buildingId, uid, Date.now(), slot);
    if (next) this.save.update(() => next);
    return !!next;
  }
  removeStation(buildingId: string, uid: number): void {
    this.ensureIsland();
    this.save.update(st => removeHero(st, buildingId, uid, Date.now()));
  }
  /** collect one / several buildings → what was gained (for the toast) */
  collectStations(ids: string[]): { items: { itemId: string; count: number }[]; gold: number; exp: number; partial: boolean } {
    this.ensureIsland();
    const before = this.save.state().inventory;
    const r = collectStations(this.save.state(), ids, Date.now());
    this.save.update(() => r.state);
    // what actually landed in the bag (whole items / fragments; smaller fractions wait in the carry)
    const items = Object.entries(r.state.inventory).map(([itemId, n]) => ({ itemId, count: n - (before[itemId] ?? 0) })).filter(x => x.count > 0);
    if (r.gained.length || r.gold > 0 || r.exp > 0) this.missions.record('STATION_COLLECT');
    return { items, gold: r.gold, exp: r.exp, partial: r.gained.length > 0 };
  }
  upgradeStation(buildingId: string): boolean {
    this.ensureIsland();
    const next = upgradeStation(this.save.state(), buildingId, Date.now());
    if (next) this.save.update(() => next);
    return !!next;
  }
  /** alchemy altar (core/rules/alchemy.ts) */
  craft(recipeId: string, times: number): boolean {
    const next = craft(this.save.state(), recipeId, times);
    if (next) { this.save.update(() => next); this.missions.record('ALCHEMY', times); }
    return !!next;
  }
  /** airship merchant (core/rules/merchant.ts) */
  buyOffer(slot: number): boolean {
    this.ensureIsland();
    const next = buyOffer(this.save.state(), slot, Date.now());
    if (next) { this.save.update(() => next); this.missions.record('MERCHANT_BUY'); }
    return !!next;
  }
  markMerchantSeen(): void {
    this.ensureIsland();
    this.save.update(st => markMerchantSeen(st, Date.now()));
  }
  /** the player's airship look (สถานีเรือเหาะ) */
  setAirship(look: AirshipLook): void {
    this.ensureIsland();
    this.save.update(st => (st.island ? { ...st, island: { ...st.island, airship: normalizeAirship(look) } } : st));
  }
  autoAssignStations(): void {
    this.ensureIsland();
    this.save.update(st => autoAssign(st, Date.now()));
  }

  /** what a visitor would see (future online "Visit Island") */
  visitView(): IslandVisitView {
    const s = this.save.state();
    return islandVisitView({ ...s, island: this.island() });
  }
}
