import { GuildDay, PlayerGuild } from './guild';
import { DailyState } from './economy';
import { EquipmentInstance, HuntTarget } from './equipment';
import { OwnedHero } from './hero';
import { PlayerIsland } from './island';
import { MailBoxState, NewsState } from './mail';
import { MissionsState } from './mission';

/** ตำแหน่งฮีโร่ในทีม: พิกัดในฝั่งเรา (r = ความลึก 0-4, 0 = หน้าสุด; c = เลน 0-6) */
export interface TeamSlot {
  uid: number;
  r: number;
  c: number;
}

/** a saved team + placement (Phase 4 team presets) */
export interface TeamPreset {
  name: string;
  /** empty = unused preset */
  team: TeamSlot[];
}

/** the fight a player is in: what it is for, when it began and who was sent (core/actions/fights.ts) */
export interface FightRun { id: string; at: number; team: number[] }

/** progress in one farm dungeon */
export interface FarmRecord {
  clears: number;
  firstClearDone: boolean;
  /** best clear rating 1–3 (3★ = no death + under target time) — future auto repeat / sweep unlock */
  bestRating: number;
}

export interface GameState {
  version: 6;
  /** Optional cosmetics keep existing v6 saves compatible. */
  /** cosmetics: portrait / frame, and `banner` = hero id whose banner fills the home screen (missing = automatic) */
  profile?: { portrait: string; frame: string; banner?: string };
  gems: number;
  gold: number;
  pity: number;
  nextUid: number;
  heroes: OwnedHero[];
  team: TeamSlot[];
  /** ชั้นสูงสุดที่ผ่านแล้ว (unlocks Training / Ascension difficulties) */
  cleared: number;
  /** Tower Nightmare: highest cleared floor (opens after Normal F10) — optional, missing = 0 */
  nightmareCleared?: number;
  /** EXP potions, breakthrough stones / fragments … (item id → count) */
  inventory: Record<string, number>;
  /** daily bonus usage per pool (TRAINING / ASCENSION) — reset at the local day change, nothing else resets */
  daily: DailyState;
  /** reserve heroes in Training Slots (uids) — they get a share of Training battle EXP */
  trainingSlots: number[];
  farm: Record<string, FarmRecord>;
  /** a fight that has begun and was not paid out yet */
  run?: FightRun;
  /** fractional item rewards (e.g. 0.7 potion on a repeat clear) carried to the next run — deterministic, nothing lost */
  rewardCarry: Record<string, number>;
  /** unequipped items (equipped ones live on their hero) */
  artifacts?: import('./artifact').RelicVault;
  regulus?: { week: string; wins: number };
  equipment: EquipmentInstance[];
  nextItemId: number;
  /** Equipment Hunt target pool (the favoured drop slot) */
  huntTarget: HuntTarget;
  /** who stands in the arena while the player is away (missing = the team of now) */
  arenaTeam?: TeamSlot[];
  /** saved team setups (fixed count, see TEAM_PRESET_COUNT) — optional in the type so v6 saves load; migrate fills it */
  teamPresets?: TeamPreset[];
  /** Home Island (theme, main hero, building snapshot, pending events) — optional in the type; migrate / new game fill it */
  island?: PlayerIsland;
  /** Hero Memory per hero template (duplicates) — spent on star-ups; Universal Memory lives in the inventory */
  heroMemory?: Record<string, number>;
  /** mailbox progress by mail id (the letters: core/data/mail.ts and the server) — optional, missing = nothing read */
  mail?: MailBoxState;
  /** announcements already opened (core/data/announcements.ts and the server) */
  news?: NewsState;
  /** daily / weekly / monthly mission progress (rules: core/rules/missions.ts) — optional, missing = nothing done */
  missions?: MissionsState;
  /** the player's guild (rules: core/rules/guild.ts) — optional, missing = not in a guild. The server puts it there */
  guild?: PlayerGuild;
  /** the last guild check-in */
  guildDay?: GuildDay;
}
