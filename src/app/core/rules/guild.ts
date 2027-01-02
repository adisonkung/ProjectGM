import { GUILD_CHECKIN_COINS, GUILD_LEVEL_EXP, GUILD_MAX_LEVEL, GUILD_SEATS } from '../data/guild';
import { GameState } from '../models/game-state';
import { GuildDay, GuildListing, GuildRole } from '../models/guild';
import { nameLength, normalizeIslandName } from './account';
import { dayKey, yesterday } from './clock';
export { normalizeGuild } from './guild-save';

/** Guild rules (pure, time injected), the same for the page and for the server, which keeps the guilds (server/src/guild.ts). */

export const GUILD_NAME_MIN = 2;
export const GUILD_NAME_MAX = 16;
const ALLOWED = /^[\p{L}\p{M}\p{N} '\-_.]+$/u;

export const normalizeGuildName = normalizeIslandName;
/** two names are the same name when only the size of the letters differs */
export const guildNameKey = (name: string): string => normalizeGuildName(name).toLowerCase();

/** null when valid, else a Thai message for the form. Whether the name is taken only the server knows */
export function guildNameError(raw: string): string | null {
  const n = normalizeGuildName(raw);
  if (!n) return 'ตั้งชื่อกิลด์ก่อนนะ';
  const len = nameLength(n);
  if (len < GUILD_NAME_MIN) return `ชื่อสั้นไป (อย่างน้อย ${GUILD_NAME_MIN} ตัวอักษร)`;
  if (len > GUILD_NAME_MAX) return `ชื่อยาวไป (ไม่เกิน ${GUILD_NAME_MAX} ตัวอักษร)`;
  if (!ALLOWED.test(n)) return 'ใช้ได้เฉพาะตัวอักษร ตัวเลข เว้นวรรค และ - _ . \'';
  if (!/[\p{L}\p{N}]/u.test(n)) return 'ต้องมีตัวอักษรหรือตัวเลขอย่างน้อย 1 ตัว';
  return null;
}

/** the level an amount of EXP stands for, and how far it is to the next. `max` 0 = the highest level */
export function guildLevel(exp: number): { level: number; now: number; max: number } {
  let level = 1, now = exp;
  while (level < GUILD_MAX_LEVEL && now >= level * GUILD_LEVEL_EXP) now -= level++ * GUILD_LEVEL_EXP;
  return { level, now, max: level < GUILD_MAX_LEVEL ? level * GUILD_LEVEL_EXP : 0 };
}
export const guildSeats = (exp: number): number => Math.min(GUILD_SEATS.most, GUILD_SEATS.first + (guildLevel(exp).level - 1) * GUILD_SEATS.perLevel);

/** why the player cannot join or ask (null = they can) */
export function joinBlocker(g: Omit<GuildListing, 'leader'>, cleared: number): string | null {
  if (g.rule === 'CLOSED') return 'กิลด์นี้ปิดรับสมาชิก';
  if (g.members >= guildSeats(g.exp)) return 'กิลด์เต็มแล้ว';
  if (cleared < g.minFloor) return `ต้องผ่านหอคอยชั้น ${g.minFloor}`;
  return null;
}

/** who may send whom away: the leader everybody, an officer the members */
export const mayRemove = (me: GuildRole, them: GuildRole): boolean => them !== 'LEADER' && (me === 'LEADER' || (me === 'OFFICER' && them === 'MEMBER'));

// ---------------------------------------------------------------- the daily check-in
type Game = Pick<GameState, 'guild' | 'guildDay'>;
export const checkedInToday = (d: GuildDay | undefined, now: number): boolean => d?.day === dayKey(now);

/** +coins, the streak goes on from yesterday — null when not in a guild or already done today */
export function guildCheckIn<S extends Game>(s: S, now: number): S | null {
  const g = s.guild, last = s.guildDay;
  if (!g || checkedInToday(last, now)) return null;
  return { ...s, guild: { ...g, coins: g.coins + GUILD_CHECKIN_COINS }, guildDay: { day: dayKey(now), streak: last?.day === yesterday(now) ? last.streak + 1 : 1 } };
}

/** current streak shown on the hub (0 once a day was missed) */
export const checkInStreak = (d: GuildDay | undefined, now: number): number => (d && (d.day === dayKey(now) || d.day === yesterday(now)) ? d.streak : 0);
