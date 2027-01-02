import { gameTime } from '../../../testing/game-time';
import { ITEMS } from '../data/economy';
import { MISSION_CHESTS, MISSION_GAUGE_MAX, MISSIONS } from '../data/missions';
import { newGameState } from '../data/starter';
import { GameState } from '../models/game-state';
import { claimAllMissions, claimChest, claimMission, missionBoard, missionsReady, msToReset, periodKey, recordMission } from './missions';

// Wednesday 2026-12-02 14:00 in Thailand
const NOW = gameTime(2026, 11, 2, 14, 0);
const DAY = 86_400_000;
const game = (): GameState => ({ ...newGameState(), gems: 0, gold: 0 });

describe('mission rules', () => {
  it('missions and chests use real rewards; ids are unique; 5 missions fill each gauge', () => {
    const ok = (id: string) => id === 'gems' || id === 'gold' || !!ITEMS[id];
    for (const m of MISSIONS) for (const r of m.rewards) expect(ok(r.id)).withContext(m.id + ' ' + r.id).toBeTrue();
    for (const cs of Object.values(MISSION_CHESTS)) for (const c of cs) for (const r of c.rewards) expect(ok(r.id)).withContext(r.id).toBeTrue();
    expect(new Set(MISSIONS.map(m => m.id)).size).toBe(MISSIONS.length);
    for (const p of ['daily', 'weekly', 'monthly'] as const) {
      const list = MISSIONS.filter(m => m.period === p);
      expect(list.length).withContext(p).toBeGreaterThan(5);
      expect(list.slice(0, 5).reduce((a, m) => a + m.points, 0)).withContext(p).toBe(MISSION_GAUGE_MAX);
      expect(MISSION_CHESTS[p].at(-1)!.at).toBe(MISSION_GAUGE_MAX);
    }
  });

  it('period keys and resets follow the time of the game (week starts Monday)', () => {
    expect(periodKey('daily', NOW)).toBe('2026-12-02');
    expect(periodKey('weekly', NOW)).toBe('W2026-11-30');
    expect(periodKey('weekly', gameTime(2026, 11, 6, 23, 59))).toBe('W2026-11-30');
    expect(periodKey('weekly', gameTime(2026, 11, 7, 0, 0))).toBe('W2026-12-07');
    expect(periodKey('monthly', NOW)).toBe('2026-12');
    expect(msToReset('daily', NOW)).toBe(10 * 3_600_000);
    expect(msToReset('weekly', NOW)).toBe(4 * DAY + 10 * 3_600_000);
    expect(NOW + msToReset('monthly', NOW)).toBe(gameTime(2027, 0, 1, 0));
  });

  it('records events in every period; LOGIN counts once a day, so weekly counts login days', () => {
    let s = game();
    s = recordMission(s, 'LOGIN', 1, NOW);
    s = recordMission(s, 'LOGIN', 1, NOW + 1000);
    s = recordMission(s, 'BATTLE_WIN', 2, NOW);
    expect(s.missions!.daily!.counts).toEqual({ LOGIN: 1, BATTLE_WIN: 2 });
    s = recordMission(s, 'LOGIN', 1, NOW + DAY);
    expect(s.missions!.daily!.counts).toEqual({ LOGIN: 1 });
    expect(s.missions!.weekly!.counts.LOGIN).toBe(2);
    expect(s.missions!.monthly!.counts.BATTLE_WIN).toBe(2);
    expect(recordMission(s, 'SUMMON', 0, NOW)).toBe(s);
  });

  it('progress is capped at the target; finished missions sort first and claimed last', () => {
    let s = recordMission(game(), 'BATTLE_WIN', 9, NOW);
    s = recordMission(s, 'SUMMON', 1, NOW);
    const b = missionBoard(s, 'daily', NOW);
    const win = b.missions.find(m => m.id === 'd-win')!;
    expect(win.count).toBe(3);
    expect(win.claimable).toBeTrue();
    expect(b.missions.slice(0, 2).every(m => m.claimable)).toBeTrue();
    expect(b.ready).toBe(2);
    const after = missionBoard(claimMission(s, 'd-win', NOW)!.state, 'daily', NOW);
    expect(after.missions.at(-1)!.id).toBe('d-win');
    expect(after.points).toBe(20);
  });

  it('claiming pays the mission reward once and adds its points; chests open at their thresholds', () => {
    let s = recordMission(game(), 'BATTLE_WIN', 3, NOW);
    const r = claimMission(s, 'd-win', NOW)!;
    expect(r.state.gold).toBe(3000);
    expect(r.points).toBe(20);
    expect(claimMission(r.state, 'd-win', NOW)).toBeNull();
    expect(claimMission(s, 'd-summon', NOW)).toBeNull();
    s = r.state;
    const chest = claimChest(s, 'daily', 20, NOW)!;
    expect(chest.state.gold).toBe(3000 + 5000);
    expect(claimChest(chest.state, 'daily', 20, NOW)).toBeNull();
    expect(claimChest(chest.state, 'daily', 40, NOW)).toBeNull();
  });

  it('claim all takes every finished mission, then every chest the points reach', () => {
    let s = game();
    for (const e of ['LOGIN', 'SUMMON', 'GEAR_ENHANCE', 'STATION_COLLECT'] as const) s = recordMission(s, e, 1, NOW);
    s = recordMission(s, 'BATTLE_WIN', 3, NOW);
    const r = claimAllMissions(s, 'daily', NOW)!;
    expect(r.points).toBe(100);
    expect(r.chests).toEqual([20, 40, 60, 80, 100]);
    expect(r.state.gems).toBe(50);
    expect(r.state.inventory['astral_summon_seal']).toBe((s.inventory['astral_summon_seal'] ?? 0) + 1);
    const b = missionBoard(r.state, 'daily', NOW);
    expect(b.points).toBe(100);
    expect(b.ready).toBe(0);
    expect(claimAllMissions(r.state, 'daily', NOW)).toBeNull();
    expect(missionsReady(r.state, NOW)).toBe(0);
  });

  it('a new day starts the daily board over (unclaimed rewards are gone), weekly keeps going', () => {
    let s = recordMission(game(), 'SUMMON', 10, NOW);
    expect(missionBoard(s, 'daily', NOW + DAY).missions.every(m => m.count === 0)).toBeTrue();
    expect(missionBoard(s, 'weekly', NOW + DAY).missions.find(m => m.id === 'w-summon')!.claimable).toBeTrue();
    s = claimMission(s, 'w-summon', NOW)!.state;
    expect(missionBoard(s, 'weekly', NOW + 5 * DAY).missions.find(m => m.id === 'w-summon')!.claimed).toBeFalse();
  });
});
