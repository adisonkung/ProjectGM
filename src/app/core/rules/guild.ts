import { GUILD_CHECKIN_COINS, GUILD_CRESTS, GUILD_DIRECTORY, GUILD_MIN_FLOORS } from '../data/guild';
import { GameState } from '../models/game-state';
import { GuildJoinRule, GuildListing, PlayerGuild } from '../models/guild';
import { nameLength, normalizeIslandName } from './account';
import { dayKey } from './rewards';
export { normalizeGuild } from './guild-save';

/** Guild rules (pure, time injected). Sample directory: core/data/guild.ts. */

export const GUILD_NAME_MIN = 2;
export const GUILD_NAME_MAX = 16;
const ALLOWED = /^[\p{L}\p{M}\p{N} '\-_.]+$/u;
const RULES: readonly GuildJoinRule[] = ['OPEN', 'APPROVAL', 'CLOSED'];

export const normalizeGuildName = normalizeIslandName;

/** null when valid, else a Thai message for the form */
export function guildNameError(raw: string): string | null {
  const n = normalizeGuildName(raw);
  if (!n) return 'ตั้งชื่อกิลด์ก่อนนะ';
  const len = nameLength(n);
  if (len < GUILD_NAME_MIN) return `ชื่อสั้นไป (อย่างน้อย ${GUILD_NAME_MIN} ตัวอักษร)`;
  if (len > GUILD_NAME_MAX) return `ชื่อยาวไป (ไม่เกิน ${GUILD_NAME_MAX} ตัวอักษร)`;
  if (!ALLOWED.test(n)) return 'ใช้ได้เฉพาะตัวอักษร ตัวเลข เว้นวรรค และ - _ . \'';
  if (!/[\p{L}\p{N}]/u.test(n)) return 'ต้องมีตัวอักษรหรือตัวเลขอย่างน้อย 1 ตัว';
  if (GUILD_DIRECTORY.some(g => g.name === n)) return 'ชื่อนี้มีกิลด์ใช้แล้ว';
  return null;
}

/** short public code shown as #12345 (stable per guild id) */
export function guildCode(id: string): string {
  let h = 7;
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 90000;
  return '#' + (10000 + h);
}

/** search the directory by name or #code; empty query = everything (open guilds first, then fuller ones) */
export function searchGuilds(query: string, openOnly = false, list: readonly GuildListing[] = GUILD_DIRECTORY): GuildListing[] {
  const q = query.trim().toLowerCase().replace(/^#/, '');
  return list
    .filter(g => !openOnly || g.rule === 'OPEN')
    .filter(g => !q || g.name.toLowerCase().includes(q) || guildCode(g.id).slice(1).startsWith(q))
    .sort((a, b) => (a.rule === 'OPEN' ? 0 : 1) - (b.rule === 'OPEN' ? 0 : 1) || b.level - a.level);
}

/** why the player cannot join (null = can join or request) */
export function joinBlocker(g: GuildListing, cleared: number): string | null {
  if (g.rule === 'CLOSED') return 'กิลด์นี้ปิดรับสมาชิก';
  if (g.members >= g.capacity) return 'กิลด์เต็มแล้ว';
  if (cleared < g.minFloor) return `ต้องผ่านหอคอยชั้น ${g.minFloor}`;
  return null;
}

export interface FoundGuildInput { name: string; crest: number; rule: GuildJoinRule; minFloor: number }

/** found a new guild — null when invalid or already in one */
export function foundGuild<S extends Pick<GameState, 'guild'>>(s: S, input: FoundGuildInput, now: number): S | null {
  if (s.guild || guildNameError(input.name)) return null;
  const guild: PlayerGuild = {
    id: `own-${now}`, name: normalizeGuildName(input.name), crest: clampCrest(input.crest), rule: RULES.includes(input.rule) ? input.rule : 'OPEN',
    minFloor: (GUILD_MIN_FLOORS as readonly number[]).includes(input.minFloor) ? input.minFloor : 0, role: 'LEADER', joinedAt: now, coins: 0,
  };
  return { ...s, guild };
}

/** join an OPEN sample guild directly (APPROVAL guilds only take a request — no server to approve it yet) */
export function joinGuild<S extends Pick<GameState, 'guild' | 'cleared'>>(s: S, id: string, now: number): S | null {
  const g = GUILD_DIRECTORY.find(x => x.id === id);
  if (s.guild || !g || g.rule !== 'OPEN' || joinBlocker(g, s.cleared)) return null;
  return { ...s, guild: { id: g.id, name: g.name, crest: g.crest, rule: g.rule, minFloor: g.minFloor, role: 'MEMBER', joinedAt: now, coins: 0 } };
}

/** leave (coins are lost, as in most gacha guilds) */
export function leaveGuild<S extends Pick<GameState, 'guild'>>(s: S): S {
  if (!s.guild) return s;
  const { guild: _g, ...rest } = s;
  return rest as S;
}

export const checkedInToday = (g: PlayerGuild | undefined, now: number) => g?.checkIn?.day === dayKey(new Date(now));

/** daily check-in: +coins, streak continues from yesterday — null when not in a guild or already done today */
export function guildCheckIn<S extends Pick<GameState, 'guild'>>(s: S, now: number): S | null {
  const g = s.guild;
  if (!g || checkedInToday(g, now)) return null;
  const d = new Date(now);
  const yesterday = dayKey(new Date(d.getFullYear(), d.getMonth(), d.getDate() - 1));
  const streak = g.checkIn?.day === yesterday ? g.checkIn.streak + 1 : 1;
  return { ...s, guild: { ...g, coins: g.coins + GUILD_CHECKIN_COINS, checkIn: { day: dayKey(d), streak } } };
}

/** current streak shown on the hub (0 once a day was missed) */
export function checkInStreak(g: PlayerGuild | undefined, now: number): number {
  if (!g?.checkIn) return 0;
  const d = new Date(now);
  const yesterday = dayKey(new Date(d.getFullYear(), d.getMonth(), d.getDate() - 1));
  return g.checkIn.day === dayKey(d) || g.checkIn.day === yesterday ? g.checkIn.streak : 0;
}

function clampCrest(n: unknown): number {
  const i = Math.floor(Number(n));
  return i >= 0 && i < GUILD_CRESTS.length ? i : 0;
}
