import '../../../testing/legacy-roster';
import { FARM_BY_ID } from '../data/economy';
import { HERO_BY_ID } from '../data/heroes';
import { newGameState } from '../data/starter';
import { GameState } from '../models/game-state';
import { normalizeIsland, syncIsland } from './island';
import {
  STATION_UPGRADES, upgradeStation, capHoursOf, slotsOf, isStation,
  assignHero, autoAssign, collectStations, EXP, GOLD, normalizeStations, removeHero, runYield, STATION_BY_ID, STATION_CAP_HOURS,
  stationOfHero, stationRate, stationView, suits,
} from './stations';

const H = 3_600_000;
const T0 = Date.UTC(2026, 10, 30, 0);
/** a save at floor 10 with the island synced (every station building open) */
function game(o: Partial<GameState> = {}): GameState {
  const s = { ...newGameState(), cleared: 10, ...o };
  const island = syncIsland(normalizeIsland(undefined, s, T0), s.cleared).island;
  return { ...s, island: { ...island, pendingEvents: [] } };
}
const clsOf = (s: GameState, uid: number) => HERO_BY_ID[s.heroes.find(h => h.uid === uid)!.templateId].cls;

describe('hero stations', () => {
  it('a full station makes one repeat run of the best open dungeon every 8 h', () => {
    const s = game();
    const def = STATION_BY_ID['equipment_workshop'];
    const run = runYield(def, s.cleared);
    // Hunt V repeat = base × 0.6
    expect(run['enhancement_ore']).toBeCloseTo(FARM_BY_ID['hunt_5'].baseRewards.items![0].count * 0.6);
    const off = s.heroes.filter(h => !suits(def, HERO_BY_ID[h.templateId].cls)).slice(0, 3).map(h => h.uid);
    expect(off.length).toBe(3);
    const rate = stationRate(def, s, off);
    expect(rate['enhancement_ore'] * 8).toBeCloseTo(run['enhancement_ore']);
  });

  it('a suited class adds 20 %, the store stops at 12 h', () => {
    let s = game();
    const def = STATION_BY_ID['hero_hall'];
    const uid = s.heroes[0].uid;
    s = assignHero(s, 'hero_hall', uid, T0)!;
    const base = runYield(def, s.cleared)[GOLD] / 8 / 3 * (suits(def, clsOf(s, uid)) ? 1.2 : 1);
    expect(stationView(s, 'hero_hall', T0 + 2 * H).stored[GOLD]).toBeCloseTo(base * 2);
    const full = stationView(s, 'hero_hall', T0 + 40 * H);
    expect(full.stored[GOLD]).toBeCloseTo(base * STATION_CAP_HOURS);
    expect(full.fill).toBeCloseTo(1);
    expect(full.hoursToFull).toBe(0);
  });

  it('a hero works in one building; moving pays the old building up to that moment', () => {
    let s = game();
    const uid = s.heroes[0].uid;
    s = assignHero(s, 'hero_hall', uid, T0)!;
    s = assignHero(s, 'training_ground', uid, T0 + 4 * H)!;
    expect(stationOfHero(s, uid)).toBe('training_ground');
    expect(s.island!.stations!['hero_hall'].uids).toEqual([]);
    // the 4 h in the hall are kept, nothing more is added there
    const hall = stationView(s, 'hero_hall', T0 + 10 * H).stored[GOLD];
    expect(hall).toBeGreaterThan(0);
    expect(stationView(s, 'hero_hall', T0 + 30 * H).stored[GOLD]).toBeCloseTo(hall);
    s = removeHero(s, 'training_ground', uid, T0 + 5 * H);
    expect(stationOfHero(s, uid)).toBeNull();
  });

  it('three slots per building; a locked building takes nobody', () => {
    let s = game();
    for (const h of s.heroes.slice(0, 3)) s = assignHero(s, 'skill_shrine', h.uid, T0)!;
    expect(assignHero(s, 'skill_shrine', s.heroes[3].uid, T0)).toBeNull();
    // a slot can be swapped
    const swapped = assignHero(s, 'skill_shrine', s.heroes[3].uid, T0, 1)!;
    expect(swapped.island!.stations!['skill_shrine'].uids[1]).toBe(s.heroes[3].uid);
    const early = game({ cleared: 2 });
    expect(assignHero(early, 'skill_shrine', early.heroes[0].uid, T0)).toBeNull();
    expect(assignHero(game(), 'tower', s.heroes[0].uid, T0)).toBeNull();
  });

  it('collect: items via the carry, gold keeps its fraction, hero EXP to the stationed heroes', () => {
    let s = game();
    const [a, b] = s.heroes;
    s = assignHero(s, 'training_ground', a.uid, T0)!;
    s = assignHero(s, 'training_ground', b.uid, T0)!;
    s = assignHero(s, 'hero_hall', s.heroes[2].uid, T0)!;
    const view = stationView(s, 'training_ground', T0 + 6 * H);
    const r = collectStations(s, ['training_ground', 'hero_hall'], T0 + 6 * H);
    expect(r.exp).toBe(Math.round(view.stored[EXP]));
    const lvl = (st: GameState, uid: number) => { const h = st.heroes.find(x => x.uid === uid)!; return h.level * 1e6 + (h.exp ?? 0); };
    expect(lvl(r.state, a.uid)).toBeGreaterThan(lvl(s, a.uid));
    expect(lvl(r.state, b.uid)).toBeGreaterThan(lvl(s, b.uid));
    expect(r.state.gold).toBe(s.gold + r.gold);
    const left = r.state.island!.stations!['hero_hall'].stored[GOLD] ?? 0;
    expect(left).toBeLessThan(1);
    expect(r.state.island!.stations!['training_ground'].stored).toEqual({});
    // potions: whole ones in the bag, the rest waits in the carry
    const potion = Object.keys(view.stored).find(k => k.startsWith('exp_potion'))!;
    expect((r.state.inventory[potion] ?? 0) - (s.inventory[potion] ?? 0) + (r.state.rewardCarry[potion] ?? 0) - (s.rewardCarry[potion] ?? 0))
      .toBeCloseTo(view.stored[potion]);
  });

  it('auto-assign fills open stations, suited classes first, one building per hero', () => {
    const s = autoAssign(game(), T0);
    const st = s.island!.stations!;
    const all = Object.values(st).flatMap(x => x.uids);
    expect(new Set(all).size).toBe(all.length);
    for (const [id, x] of Object.entries(st)) {
      const def = STATION_BY_ID[id];
      const suited = s.heroes.filter(h => suits(def, HERO_BY_ID[h.templateId].cls));
      if (suited.length) expect(x.uids.some(u => suits(def, clsOf(s, u)))).withContext(id).toBeTrue();
    }
  });

  it('normalize drops unknown buildings, lost heroes, doubles and bad numbers', () => {
    const s = game();
    const [a, b] = s.heroes;
    const out = normalizeStations({
      tower: { uids: [a.uid], since: T0, stored: {} },
      hero_hall: { uids: [a.uid, 99999, a.uid], since: T0 + 99 * H, stored: { gold: 12, bad: NaN, neg: -1 } },
      skill_shrine: { uids: [a.uid, b.uid], since: 'x', stored: null },
    }, s.heroes, T0)!;
    expect(Object.keys(out).sort()).toEqual(['hero_hall', 'skill_shrine']);
    expect(out['hero_hall']).toEqual({ uids: [a.uid], since: T0, stored: { gold: 12 } });
    expect(out['skill_shrine'].uids).toEqual([b.uid]);
    // the saved island keeps them
    const isl = normalizeIsland({ ...s.island!, stations: out }, s, T0);
    expect(isl.stations!['hero_hall'].uids).toEqual([a.uid]);
  });

  it('the ascension shrine is no station any more (it became the alchemy altar)', () => {
    expect(isStation('ascension_shrine')).toBeFalse();
  });

  it('upgrades: gold + ore, +10 % per level, longer store, a 4th slot from level 3', () => {
    let s = game({ gold: 100000, inventory: { ...newGameState().inventory, enhancement_ore: 1000 } });
    const def = STATION_BY_ID['hero_hall'];
    for (const h of s.heroes.slice(0, 3)) s = assignHero(s, 'hero_hall', h.uid, T0)!;
    const base = stationRate(def, s, s.island!.stations!['hero_hall'].uids)[GOLD];
    expect(assignHero(s, 'hero_hall', s.heroes[3].uid, T0)).toBeNull();
    s = upgradeStation(s, 'hero_hall', T0)!;
    expect(s.gold).toBe(100000 - STATION_UPGRADES[1].gold);
    expect(s.inventory['enhancement_ore']).toBe(1000 - STATION_UPGRADES[1].ore);
    s = upgradeStation(s, 'hero_hall', T0)!;
    const v = stationView(s, 'hero_hall', T0);
    expect(v.level).toBe(3);
    expect(v.slots).toBe(slotsOf(3));
    expect(v.slots).toBe(4);
    expect(v.capHours).toBe(capHoursOf(3));
    expect(v.capHours).toBe(16);
    expect(v.rate[GOLD]).toBeCloseTo(base * 1.2);
    s = assignHero(s, 'hero_hall', s.heroes[3].uid, T0)!;
    expect(s.island!.stations!['hero_hall'].uids.length).toBe(4);
    s = upgradeStation(s, 'hero_hall', T0)!;
    s = upgradeStation(s, 'hero_hall', T0)!;
    expect(stationView(s, 'hero_hall', T0).level).toBe(5);
    expect(upgradeStation(s, 'hero_hall', T0)).toBeNull();
    // not enough gold → nothing
    const poor = game({ gold: 10 });
    expect(upgradeStation(poor, 'hero_hall', T0)).toBeNull();
  });
});
