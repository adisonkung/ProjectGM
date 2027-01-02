import type { ModeScore } from '../../battle/engine/stage/types';
import { FARM_BY_ID } from '../data/economy';
import { HERO_BY_ID } from '../data/heroes';
import { RAID_LIMIT, RAIDS, raidStage } from '../data/regulus';
import { STAGES } from '../data/stages';
import type { RewardBreakdown } from '../models/economy';
import type { GameState } from '../models/game-state';
import type { StageDef } from '../models/stage';
import { quickestWin } from '../rules/fight-time';
import { completeRaid, raidWins } from '../rules/regulus';
import { completeFarmRun, completeTowerRun, HeroExpResult, isUnlocked, RunOutcome, sweepFarm } from '../rules/rewards';
import { heroStats } from '../rules/stats';
import { completeNightmareRun, topFloor, TowerMode, towerStage } from '../rules/tower-modes';
import { action, amount, count, flag, maybe, Moment, shape, text, whole } from './action';

/** what a fight brought. `breakdown` null = nothing (a loss) */
export interface Spoils { breakdown: RewardBreakdown | null; exp: HeroExpResult[]; rating?: number; loot?: ReturnType<typeof completeRaid>['loot'] }
type Paid = readonly [GameState, Spoils];
interface Fight { stage(): StageDef; open(s: GameState, now: number): boolean; pay(s: GameState, run: RunOutcome, at: Moment): Paid }

export const towerFight = (floor: number, mode: TowerMode): string => `${mode}:${floor}`;
export const farmFight = (id: string): string => `farm:${id}`;
export const raidFight = (id: string): string => `raid:${id}`;

/** the fight behind a name. null = there is none */
function fightOf(id: string): Fight | null {
  const [kind, what] = id.split(':');
  if (kind === 'normal' || kind === 'nightmare') {
    const floor = +what, dark = kind === 'nightmare';
    if (!Number.isInteger(floor) || floor < 1 || floor > STAGES.length) return null;
    return {
      stage: () => towerStage(floor, kind), open: s => floor <= topFloor(s, kind),
      pay: (s, run, at) => {
        const r = (dark ? completeNightmareRun : completeTowerRun)(s, floor, run);
        if (!r.breakdown) return [s, { breakdown: null, exp: [] }];
        let next = count(count(r.state, 'BATTLE_WIN', at), 'TOWER_WIN', at);
        if (dark) next = count(next, 'NIGHTMARE_WIN', at);
        return [next, { breakdown: r.breakdown, exp: r.exp }];
      },
    };
  }
  if (kind === 'farm') {
    const def = FARM_BY_ID[what];
    return def ? {
      stage: () => def.stage, open: s => isUnlocked(def, s.cleared),
      pay: (s, run, at) => {
        const r = completeFarmRun(s, def, run, at.luck, new Date(at.now));
        return [run.win ? count(count(r.state, 'BATTLE_WIN', at), 'DUNGEON_RUN', at) : r.state, { breakdown: r.breakdown, exp: r.exp, rating: r.rating }];
      },
    } : null;
  }
  const tier = kind === 'raid' && RAIDS.find(t => t.id === what);
  return tier ? {
    stage: () => raidStage(tier), open: (s, now) => raidWins(s, now) < RAID_LIMIT,
    pay: (s, run, at) => {
      const { state, loot } = completeRaid(s, tier, run.win, at.now, at.luck);
      return [loot ? count(count(state, 'BATTLE_WIN', at), 'DUNGEON_RUN', at) : s, { breakdown: null, exp: [], loot }];
    },
  } : null;
}

/** asked before a fight opens: from now on the server knows who is fighting for what, and since when. false = not open to this player */
export const beginFight = action('fight.begin', shape({ id: text() }), (s, { id }, at) => {
  const fight = fightOf(id), team = s.team.map(t => t.uid).filter(u => s.heroes.some(h => h.uid === u));
  if (!fight?.open(s, at.now) || !team.length) return [s, false];
  return [{ ...s, run: { id, at: at.now, team } }, true];
});

/** the fastest speed button of a fight */
const SPEED = 4;
const score = shape({ kills: whole(), carriersKilled: whole(0, 3), strikes: whole(0, 1000), maxStrikes: whole(0, 1000) });

/**
 * Asked when a fight is over. Every beginning is paid once. Who fought comes from the beginning; a win has to have taken as long
 * as such a win takes. null = there was no such fight, or nobody is that fast.
 */
export const endFight = action('fight.end', shape({ id: text(), win: flag, deaths: whole(0, 99), time: amount, mode: maybe(score) }), (s, a, at): readonly [GameState, Spoils | null] => {
  const { run, ...rest } = s, fight = run?.id === a.id ? fightOf(a.id) : null;
  if (!run || !fight) return [s, null];
  if (a.win) {
    const atk = run.team.reduce((sum, u) => { const h = s.heroes.find(x => x.uid === u); return sum + (h ? heroStats(HERO_BY_ID[h.templateId], h).atk : 0); }, 0);
    if (a.time < quickestWin(fight.stage(), atk) || a.time > ((at.now - run.at) / 1000) * SPEED + 1) return [rest, null];
  }
  const mode: ModeScore | undefined = a.mode && { kind: 'STORY', carriersTotal: 3, escaped: 0, enraged: false, ...a.mode };
  return fight.pay(rest, { win: a.win, deaths: a.deaths, time: a.time, participants: run.team, ...(mode ? { mode } : {}) }, at);
});

/** asked: every run has its own drops. Answers the runs that were swept */
export const sweep = action('fight.sweep', shape({ id: text(), n: whole(1, 99) }), (s, a, at) => {
  const def = FARM_BY_ID[a.id], r = def ? sweepFarm(s, def, a.n, at.luck, new Date(at.now)) : { state: s, runs: [] };
  return r.runs.length ? [count(r.state, 'DUNGEON_RUN', at, r.runs.length), r.runs] : [s, []];
});
