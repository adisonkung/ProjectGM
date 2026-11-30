/**
 * Hero stations on the sky island (pure, time injected). Heroes stationed in a building slowly make that building's
 * product; stationed heroes still fight as usual.
 *
 * Numbers (user, 2026-11-30): a FULL station (3 heroes) makes the REPEAT-run reward (base × repeatRewardMultiplier)
 * of the highest unlocked tier of the matching daily dungeon once every 8 h. Each hero adds a third of that; a hero
 * whose class suits the building adds 20 % more. The store holds 12 h of output, then production stops until collected.
 * Upgrades (user 2026-11-30, the doubled price list): 5 levels, +10 % output per level, store 12/14/16/20/24 h, a 4th
 * slot from level 3; costs gold + enhancement ore (STATION_UPGRADES).
 *   ลานฝึก → Training hero EXP (each stationed hero gets it on collect) + potions · โรงช่าง → Hunt ore + equipment fragments · ศาลวิชา → Skill Trial tomes (fragments) ·
 *   โรงเตี๊ยม → Hunt gold. (The ascension shrine became the alchemy altar — no station — user 2026-11-30.)
 */
import { FARM_DUNGEONS } from '../data/economy';
import { HERO_BY_ID } from '../data/heroes';
import { FarmDungeonDefinition, FarmDungeonType, ItemStack } from '../models/economy';
import { GameState } from '../models/game-state';
import { HeroClass, OwnedHero } from '../models/hero';
import { StationState } from '../models/island';
import { addExp } from './leveling';
import { grantItems } from './rewards';

/** slots at level 1–2 (level 3+ adds a 4th, see slotsOf); a crew of 3 = the base rate */
export const STATION_SLOTS = 3;
export const STATION_MAX_LEVEL = 5;
/** level n → [gold, enhancement ore] to reach n+1 (index = current level) */
export const STATION_UPGRADES: Record<number, { gold: number; ore: number }> = {
  1: { gold: 4000, ore: 40 }, 2: { gold: 10000, ore: 100 }, 3: { gold: 20000, ore: 200 }, 4: { gold: 40000, ore: 400 },
};
const CAP_HOURS = [12, 12, 14, 16, 20, 24];
export const levelOf = (st: { level?: number } | undefined) => Math.min(STATION_MAX_LEVEL, Math.max(1, Math.floor(st?.level ?? 1)));
export const slotsOf = (level: number) => (level >= 3 ? 4 : STATION_SLOTS);
export const capHoursOf = (level: number) => CAP_HOURS[Math.min(STATION_MAX_LEVEL, Math.max(1, level))];
export const outputMultOf = (level: number) => 1 + 0.1 * (Math.min(STATION_MAX_LEVEL, Math.max(1, level)) - 1);
/** hours a full station needs for one repeat-run reward */
export const STATION_RUN_HOURS = 8;
/** hours of output the store holds */
export const STATION_CAP_HOURS = 12;
/** extra output of a hero whose class suits the building */
export const STATION_MATCH_BONUS = 0.2;
/** keys used for gold / hero EXP in rates and stores (items use their item id) */
export const GOLD = 'gold';
export const EXP = 'exp';

export interface StationDef {
  buildingId: string;
  /** daily dungeon type whose repeat reward is the yardstick */
  source: FarmDungeonType;
  output: 'items' | 'gold';
  /** short product name (UI) */
  product: string;
  /** item / currency icon shown for the product */
  icon: string;
  /** classes that suit the building (+20 %) */
  match: HeroClass[];
  /** what to say while the source dungeon is still locked */
  needs: string;
}

export const STATION_DEFS: StationDef[] = [
  { buildingId: 'training_ground', source: 'TRAINING', output: 'items', product: 'EXP ฮีโร่ + ยาฝึกฝน', icon: 'exp_potion_s', match: ['tank', 'fighter', 'archer'], needs: 'Training Ground' },
  { buildingId: 'skill_shrine', source: 'SKILL', output: 'items', product: 'เศษ Skill Tome', icon: 'skill_tome_1', match: ['mage', 'healer'], needs: 'Skill Trial' },
  { buildingId: 'equipment_workshop', source: 'EQUIPMENT', output: 'items', product: 'แร่ & เศษอุปกรณ์', icon: 'enhancement_ore', match: ['tank'], needs: 'Equipment Hunt' },
  { buildingId: 'hero_hall', source: 'EQUIPMENT', output: 'gold', product: 'ทอง', icon: GOLD, match: ['assassin'], needs: 'Equipment Hunt' },
];
export const STATION_BY_ID: Record<string, StationDef> = Object.fromEntries(STATION_DEFS.map(d => [d.buildingId, d]));
export const isStation = (buildingId: string) => !!STATION_BY_ID[buildingId];

type StationGame = Pick<GameState, 'cleared' | 'heroes'> & { island?: { stations?: Record<string, StationState>; buildingProgression?: Record<string, { isUnlocked: boolean }> } };

/** highest daily-dungeon tier of the type the player has opened (null = none yet) */
export function sourceDungeon(def: StationDef, cleared: number): FarmDungeonDefinition | null {
  const open = FARM_DUNGEONS.filter(d => d.type === def.source && cleared >= d.unlockFloor);
  return open.length ? open.reduce((a, b) => (b.unlockFloor >= a.unlockFloor ? b : a)) : null;
}

/** one repeat run of the source dungeon, as the station's products (fractional) */
export function runYield(def: StationDef, cleared: number): Record<string, number> {
  const d = sourceDungeon(def, cleared);
  if (!d) return {};
  const k = d.repeatRewardMultiplier;
  if (def.output === 'gold') return d.baseRewards.gold ? { [GOLD]: d.baseRewards.gold * k } : {};
  const out: Record<string, number> = {};
  // Training: the run's hero EXP too (on collect every stationed hero gets it, like the heroes of a run)
  if (d.baseRewards.heroExp) out[EXP] = d.baseRewards.heroExp * k;
  for (const it of d.baseRewards.items ?? []) out[it.itemId] = (out[it.itemId] ?? 0) + it.count * k;
  return out;
}

/** share of a full station that this line-up gives (3 heroes = 1, +20 % each for a suited class) */
export function crewFactor(def: StationDef, heroes: OwnedHero[], uids: number[]): number {
  return uids.reduce((sum, uid) => {
    const h = heroes.find(x => x.uid === uid);
    const cls = h && HERO_BY_ID[h.templateId]?.cls;
    if (!cls) return sum;
    return sum + (1 / STATION_SLOTS) * (def.match.includes(cls) ? 1 + STATION_MATCH_BONUS : 1);
  }, 0);
}

export const suits = (def: StationDef, cls: HeroClass) => def.match.includes(cls);

/** output per hour of each product for a line-up (at a station level) */
export function stationRate(def: StationDef, s: Pick<GameState, 'cleared' | 'heroes'>, uids: number[], level = 1): Record<string, number> {
  const f = crewFactor(def, s.heroes, uids) * outputMultOf(level) / STATION_RUN_HOURS;
  return Object.fromEntries(Object.entries(runYield(def, s.cleared)).map(([k, v]) => [k, v * f]));
}

const emptyStation = (now: number): StationState => ({ uids: [], since: now, stored: {} });
export const stationOf = (s: StationGame, id: string, now: number): StationState => s.island?.stations?.[id] ?? emptyStation(now);
export const buildingOpen = (s: StationGame, id: string) => !!s.island?.buildingProgression?.[id]?.isUnlocked;

/** bring one station's store up to `now` (capped at 12 h of the current rate; a store above the cap is never cut) */
export function settleStation(def: StationDef, s: Pick<GameState, 'cleared' | 'heroes'>, st: StationState, now: number): StationState {
  const hours = Math.max(0, (now - st.since) / 3_600_000);
  const level = levelOf(st);
  const rate = stationRate(def, s, st.uids, level);
  const stored = { ...st.stored };
  for (const [k, r] of Object.entries(rate)) {
    const cap = r * capHoursOf(level);
    const cur = stored[k] ?? 0;
    stored[k] = Math.max(cur, Math.min(cap, cur + r * hours));
  }
  return { ...st, since: Math.max(st.since, now), stored };
}

export interface StationView {
  def: StationDef;
  open: boolean;
  level: number;
  slots: number;
  capHours: number;
  /** cost of the next level (null = max) */
  next: { gold: number; ore: number } | null;
  /** the store is full (production stopped) */
  full: boolean;
  uids: number[];
  rate: Record<string, number>;
  stored: Record<string, number>;
  /** 0–1: how full the store is (main product) */
  fill: number;
  /** hours until the store is full (0 = full, null = not producing) */
  hoursToFull: number | null;
  /** something worth collecting (≥ 1 whole unit of a product) */
  ready: boolean;
  /** source dungeon still locked */
  noSource: boolean;
}

/** what a station shows right now (pure read, nothing saved) */
export function stationView(s: StationGame, id: string, now: number): StationView {
  const def = STATION_BY_ID[id];
  const st = settleStation(def, s, stationOf(s, id, now), now);
  const level = levelOf(st);
  const rate = stationRate(def, s, st.uids, level);
  const main = Object.keys(runYield(def, s.cleared))[0];
  const r = main ? rate[main] ?? 0 : 0;
  const have = main ? st.stored[main] ?? 0 : 0;
  const cap = r * capHoursOf(level);
  const fill = cap > 0 ? Math.min(1, have / cap) : have > 0 ? 1 : 0;
  return {
    def, open: buildingOpen(s, id), level, slots: slotsOf(level), capHours: capHoursOf(level), next: STATION_UPGRADES[level] ?? null,
    full: cap > 0 && have >= cap - 1e-9, uids: st.uids, rate, stored: st.stored, fill,
    hoursToFull: r > 0 ? Math.max(0, (cap - have) / r) : null,
    ready: Object.values(st.stored).some(v => v >= 1 - 1e-9) || (def.output === 'items' && Object.values(st.stored).some(v => v >= 0.1)),
    noSource: !sourceDungeon(def, s.cleared),
  };
}

/** every station settled to `now` (call before changing a line-up, so the old rate is paid up to this moment) */
function settleAll(s: GameState, now: number): Record<string, StationState> {
  const out: Record<string, StationState> = {};
  for (const def of STATION_DEFS) {
    const st = s.island?.stations?.[def.buildingId];
    if (st) out[def.buildingId] = settleStation(def, s, st, now);
  }
  return out;
}
const withStations = (s: GameState, stations: Record<string, StationState>): GameState =>
  s.island ? { ...s, island: { ...s.island, stations } } : s;

/** station a hero (moves them out of any other building); `slot` replaces whoever sits there */
export function assignHero(s: GameState, buildingId: string, uid: number, now: number, slot?: number): GameState | null {
  if (!isStation(buildingId) || !buildingOpen(s, buildingId) || !s.heroes.some(h => h.uid === uid)) return null;
  const stations = settleAll(s, now);
  for (const [id, st] of Object.entries(stations)) if (st.uids.includes(uid)) stations[id] = { ...st, uids: st.uids.filter(u => u !== uid) };
  const cur = stations[buildingId] ?? emptyStation(now);
  const uids = [...cur.uids];
  if (slot != null && slot >= 0 && slot < uids.length) uids[slot] = uid;
  else if (uids.length < slotsOf(levelOf(cur))) uids.push(uid);
  else return null;
  stations[buildingId] = { ...cur, uids };
  return withStations(s, stations);
}

export function removeHero(s: GameState, buildingId: string, uid: number, now: number): GameState {
  const stations = settleAll(s, now);
  const st = stations[buildingId];
  if (!st) return s;
  stations[buildingId] = { ...st, uids: st.uids.filter(u => u !== uid) };
  return withStations(s, stations);
}

/** building of a stationed hero (null = free) */
export function stationOfHero(s: StationGame, uid: number): string | null {
  for (const [id, st] of Object.entries(s.island?.stations ?? {})) if (st.uids.includes(uid)) return id;
  return null;
}

/** collect one building (or every building): items go through grantItems (fractions → fragments / carry), gold keeps its fraction */
export function collectStations(s: GameState, ids: string[], now: number): { state: GameState; gained: ItemStack[]; gold: number; exp: number } {
  const stations = settleAll(s, now);
  let inventory = s.inventory, carry = s.rewardCarry ?? {}, gold = 0, exp = 0, heroes = s.heroes;
  const gained: Record<string, number> = {};
  for (const id of ids) {
    const st = stations[id];
    if (!st) continue;
    const stored: Record<string, number> = {};
    const items: ItemStack[] = [];
    for (const [k, v] of Object.entries(st.stored)) {
      if (k === EXP) {
        // hero EXP goes to whoever is stationed now; with nobody there it waits
        const crew = st.uids.filter(u => heroes.some(h => h.uid === u));
        if (!crew.length) { stored[k] = v; continue; }
        heroes = heroes.map(h => (crew.includes(h.uid) ? addExp(h, v).hero : h));
        exp = Math.max(exp, v);
      } else if (k === GOLD) {
        const whole = Math.floor(v + 1e-9);
        gold += whole;
        if (v - whole > 1e-9) stored[k] = v - whole;
      } else if (v > 1e-9) {
        items.push({ itemId: k, count: v });
        gained[k] = (gained[k] ?? 0) + v;
      }
    }
    if (items.length) ({ inventory, carry } = grantItems(inventory, carry, items));
    stations[id] = { ...st, stored };
  }
  const next = withStations({ ...s, heroes, inventory, rewardCarry: carry, gold: s.gold + gold }, stations);
  return { state: next, gained: Object.entries(gained).map(([itemId, count]) => ({ itemId, count })), gold, exp: Math.round(exp) };
}

/**
 * fill empty slots of open stations with free heroes: round by round (one slot per building) so each building gets a
 * suited hero first — specialists (suit the fewest buildings) before all-rounders — then anyone; higher level first
 */
export function autoAssign(s: GameState, now: number): GameState {
  let out = s;
  const openDefs = STATION_DEFS.filter(d => buildingOpen(s, d.buildingId) && sourceDungeon(d, s.cleared));
  const reach = (cls: HeroClass) => openDefs.filter(d => suits(d, cls)).length;
  const free = () => s.heroes.filter(h => !stationOfHero(out, h.uid));
  for (const pass of ['match', 'any'] as const) {
    for (let round = 0; round < 4; round++) {
      for (const def of openDefs) {
        const cur = stationOf(out, def.buildingId, now);
        if (cur.uids.length > round || round >= slotsOf(levelOf(cur))) continue;
        const pool = free().filter(x => pass === 'any' || suits(def, HERO_BY_ID[x.templateId]?.cls));
        pool.sort((a, b) => (pass === 'match' ? reach(HERO_BY_ID[a.templateId].cls) - reach(HERO_BY_ID[b.templateId].cls) : 0) || b.level - a.level || a.uid - b.uid);
        const next = pool[0] && assignHero(out, def.buildingId, pool[0].uid, now);
        if (next) out = next;
      }
    }
  }
  return out;
}

/** saved stations cleaned up: known buildings, owned heroes, one building per hero, ≤ 3 each, sane numbers */
export function normalizeStations(raw: unknown, heroes: OwnedHero[], now: number): Record<string, StationState> | undefined {
  if (!raw || typeof raw !== 'object') return undefined;
  const owned = new Set(heroes.map(h => h.uid));
  const seen = new Set<number>();
  const out: Record<string, StationState> = {};
  for (const [id, v] of Object.entries(raw as Record<string, Partial<StationState>>)) {
    if (!isStation(id) || !v || typeof v !== 'object') continue;
    const level = typeof v.level === 'number' ? levelOf(v) : 1;
    const uids: number[] = [];
    for (const u of Array.isArray(v.uids) ? v.uids : []) {
      if (typeof u !== 'number' || !owned.has(u) || seen.has(u) || uids.length >= slotsOf(level)) continue;
      seen.add(u);
      uids.push(u);
    }
    const since = typeof v.since === 'number' && Number.isFinite(v.since) ? Math.min(v.since, now) : now;
    const stored: Record<string, number> = {};
    for (const [k, n] of Object.entries(v.stored ?? {})) if (typeof n === 'number' && Number.isFinite(n) && n > 0) stored[k] = n;
    out[id] = { uids, since, stored, ...(level > 1 ? { level } : {}) };
  }
  return out;
}

/** upgrade a station one level (gold + enhancement ore); stores are settled at the old rate first */
export function upgradeStation(s: GameState, buildingId: string, now: number): GameState | null {
  if (!isStation(buildingId) || !buildingOpen(s, buildingId)) return null;
  const stations = settleAll(s, now);
  const cur = stations[buildingId] ?? emptyStation(now);
  const level = levelOf(cur);
  const cost = STATION_UPGRADES[level];
  if (!cost || s.gold < cost.gold || (s.inventory['enhancement_ore'] ?? 0) < cost.ore) return null;
  stations[buildingId] = { ...cur, level: level + 1 };
  return withStations({ ...s, gold: s.gold - cost.gold, inventory: { ...s.inventory, enhancement_ore: (s.inventory['enhancement_ore'] ?? 0) - cost.ore } }, stations);
}
