/**
 * Mission rules (pure, time injected). Periods roll over on local time: daily at midnight, weekly on Monday 00:00,
 * monthly on the 1st. A rolled period forgets its counts, claims and chests — unclaimed rewards are lost, as in the
 * games this copies. LOGIN counts once per day; weekly / monthly LOGIN therefore count login days.
 */
import { MISSION_CHESTS, MISSION_GAUGE_MAX, MISSIONS } from '../data/missions';
import { GameState } from '../models/game-state';
import { MissionChest, MissionDef, MissionEvent, MissionPeriod, MissionPeriodState, MissionReward, MissionsState } from '../models/mission';
import { grantMailRewards, sumRewards } from './mail';
import { dayKey } from './rewards';

export const PERIODS: MissionPeriod[] = ['daily', 'weekly', 'monthly'];

/** period key for a local time */
export function periodKey(period: MissionPeriod, now: number): string {
  const d = new Date(now);
  if (period === 'daily') return dayKey(d);
  if (period === 'monthly') return dayKey(d).slice(0, 7);
  const monday = new Date(d.getFullYear(), d.getMonth(), d.getDate() - ((d.getDay() + 6) % 7));
  return 'W' + dayKey(monday);
}

/** ms until the period rolls over */
export function msToReset(period: MissionPeriod, now: number): number {
  const d = new Date(now);
  const next = period === 'daily' ? new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1)
    : period === 'monthly' ? new Date(d.getFullYear(), d.getMonth() + 1, 1)
      : new Date(d.getFullYear(), d.getMonth(), d.getDate() - ((d.getDay() + 6) % 7) + 7);
  return next.getTime() - now;
}

const fresh = (key: string): MissionPeriodState => ({ key, counts: {}, claimed: [], chests: [] });

/** the period's state for `now` (a stale key starts over) */
export function periodState(m: MissionsState | undefined, period: MissionPeriod, now: number): MissionPeriodState {
  const key = periodKey(period, now);
  const p = m?.[period];
  return p && p.key === key ? p : fresh(key);
}

type MissionGame = Pick<GameState, 'missions'>;

/** count `n` of an event in every period (LOGIN: once per day) */
export function recordMission<S extends MissionGame>(s: S, event: MissionEvent, n: number, now: number): S {
  if (!(n > 0)) return s;
  const daily = periodState(s.missions, 'daily', now);
  if (event === 'LOGIN' && (daily.counts.LOGIN ?? 0) >= 1) return s;
  const step = event === 'LOGIN' ? 1 : n;
  const out: MissionsState = {};
  for (const p of PERIODS) {
    const st = p === 'daily' ? daily : periodState(s.missions, p, now);
    out[p] = { ...st, counts: { ...st.counts, [event]: (st.counts[event] ?? 0) + step } };
  }
  return { ...s, missions: out };
}

export interface MissionView extends MissionDef { count: number; done: boolean; claimed: boolean; claimable: boolean }
export interface ChestView extends MissionChest { reached: boolean; opened: boolean; claimable: boolean }
export interface MissionBoard {
  period: MissionPeriod;
  missions: MissionView[];
  points: number;
  max: number;
  chests: ChestView[];
  /** missions + chests ready to claim */
  ready: number;
}

/** activity points of a period = points of its claimed missions (capped at the gauge) */
const pointsOf = (st: MissionPeriodState, period: MissionPeriod) =>
  Math.min(MISSION_GAUGE_MAX, MISSIONS.filter(m => m.period === period && st.claimed.includes(m.id)).reduce((a, m) => a + m.points, 0));

export function missionBoard(s: MissionGame, period: MissionPeriod, now: number): MissionBoard {
  const st = periodState(s.missions, period, now);
  const missions = MISSIONS.filter(m => m.period === period).map(m => {
    const count = Math.min(m.target, st.counts[m.event] ?? 0);
    const done = count >= m.target, claimed = st.claimed.includes(m.id);
    return { ...m, count, done, claimed, claimable: done && !claimed };
  })
    // ready first, then in progress, claimed last (stable inside each group)
    .map((m, i) => ({ m, i, rank: m.claimable ? 0 : m.claimed ? 2 : 1 }))
    .sort((a, b) => a.rank - b.rank || a.i - b.i).map(x => x.m);
  const points = pointsOf(st, period);
  const chests = MISSION_CHESTS[period].map(c => {
    const reached = points >= c.at, opened = st.chests.includes(c.at);
    return { ...c, reached, opened, claimable: reached && !opened };
  });
  return { period, missions, points, max: MISSION_GAUGE_MAX, chests, ready: missions.filter(m => m.claimable).length + chests.filter(c => c.claimable).length };
}

export interface MissionClaim { state: GameState; rewards: MissionReward[]; points: number; chests: number[] }

function withPeriod(s: GameState, period: MissionPeriod, st: MissionPeriodState): GameState {
  return { ...s, missions: { ...s.missions, [period]: st } };
}

/** claim finished missions (ids) and then every chest their points reach */
function claim(s: GameState, period: MissionPeriod, ids: string[] | 'all', now: number, chestsToo: boolean): MissionClaim | null {
  const board = missionBoard(s, period, now);
  const ready = board.missions.filter(m => m.claimable && (ids === 'all' || ids.includes(m.id)));
  let st = periodState(s.missions, period, now);
  st = { ...st, claimed: [...st.claimed, ...ready.map(m => m.id)] };
  const rewards: MissionReward[] = ready.flatMap(m => m.rewards);
  const opened: number[] = [];
  if (chestsToo) {
    const pts = pointsOf(st, period);
    for (const c of MISSION_CHESTS[period]) if (pts >= c.at && !st.chests.includes(c.at)) { opened.push(c.at); rewards.push(...c.rewards); }
    st = { ...st, chests: [...st.chests, ...opened] };
  }
  if (!ready.length && !opened.length) return null;
  const total = sumRewards(rewards);
  return { state: withPeriod(grantMailRewards(s, total), period, st), rewards: total, points: ready.reduce((a, m) => a + m.points, 0), chests: opened };
}

export function claimMission(s: GameState, id: string, now: number): MissionClaim | null {
  const def = MISSIONS.find(m => m.id === id);
  return def ? claim(s, def.period, [id], now, false) : null;
}

/** "รับทั้งหมด": every finished mission of the period, then every chest reached */
export const claimAllMissions = (s: GameState, period: MissionPeriod, now: number) => claim(s, period, 'all', now, true);

export function claimChest(s: GameState, period: MissionPeriod, at: number, now: number): MissionClaim | null {
  const c = missionBoard(s, period, now).chests.find(x => x.at === at);
  if (!c?.claimable) return null;
  const st = periodState(s.missions, period, now);
  return { state: withPeriod(grantMailRewards(s, c.rewards), period, { ...st, chests: [...st.chests, at] }), rewards: c.rewards.map(r => ({ ...r })), points: 0, chests: [at] };
}

/** missions + chests ready in every period (badge) */
export const missionsReady = (s: MissionGame, now: number) => PERIODS.reduce((a, p) => a + missionBoard(s, p, now).ready, 0);
