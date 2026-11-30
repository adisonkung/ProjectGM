/**
 * Daily / weekly / monthly missions (user 2026-11-30, modelled on Seven Knights Re:BIRTH and Epic Seven): each
 * mission counts one game event; claiming it gives its reward plus activity points, and the period's gauge opens
 * chests at point thresholds. Definitions: core/data/missions.ts · rules: core/rules/missions.ts.
 */

export type MissionPeriod = 'daily' | 'weekly' | 'monthly';

/** game events the missions count (recorded by the services that perform them) */
export type MissionEvent =
  | 'LOGIN' // once per day (weekly / monthly count login days)
  | 'BATTLE_WIN' // any tower / dungeon win
  | 'TOWER_WIN'
  | 'NIGHTMARE_WIN'
  | 'DUNGEON_RUN' // daily-dungeon clears, sweeps included
  | 'SUMMON' // heroes summoned
  | 'POTION' // EXP potions used
  | 'GEAR_ENHANCE'
  | 'GEAR_CRAFT'
  | 'SKILL_UP'
  | 'HERO_GROWTH' // breakthrough or star-up
  | 'STATION_COLLECT'
  | 'MERCHANT_BUY'
  | 'ALCHEMY';

/** `gems` / `gold` or an item id */
export interface MissionReward { id: string; count: number }

export interface MissionDef {
  id: string;
  period: MissionPeriod;
  event: MissionEvent;
  target: number;
  title: string;
  /** activity points added to the period gauge on claim */
  points: number;
  rewards: MissionReward[];
  /** "ไป" shortcut */
  route?: string;
  /** line icon name (app-icon) */
  icon: string;
}

export interface MissionChest { at: number; rewards: MissionReward[] }

export interface MissionPeriodState {
  /** period key (day / Monday / month) — a new key resets the period */
  key: string;
  counts: Partial<Record<MissionEvent, number>>;
  /** claimed mission ids */
  claimed: string[];
  /** opened chest thresholds */
  chests: number[];
}

export type MissionsState = Partial<Record<MissionPeriod, MissionPeriodState>>;
