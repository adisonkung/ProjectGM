import { GuildJoinRule, GuildRole } from '../models/guild';

/** crest colours (index saved in PlayerGuild.crest) */
export const GUILD_CRESTS = [
  { fill: '#6a1e26', name: 'แดงชาด' },
  { fill: '#1f3a5c', name: 'น้ำเงินคราม' },
  { fill: '#33224a', name: 'ม่วงราตรี' },
  { fill: '#1a3a26', name: 'เขียวมรกต' },
  { fill: '#4a3414', name: 'ทองอำพัน' },
] as const;

export const GUILD_ROLES: Record<GuildRole, string> = { LEADER: 'หัวกิลด์', OFFICER: 'รองหัวกิลด์', MEMBER: '' };
export const GUILD_RULES: { id: GuildJoinRule; label: string }[] = [
  { id: 'OPEN', label: 'เข้าได้ทันที' },
  { id: 'APPROVAL', label: 'ต้องอนุมัติ' },
  { id: 'CLOSED', label: 'ปิดรับ' },
];

export const GUILD_MIN_FLOORS = [0, 3, 5, 8] as const;

/** Placeholder numbers, not balanced: coins buy nothing yet, a level only means seats. */
export const GUILD_CHECKIN_COINS = 20;
/** what one check-in gives the guild, and the member as points */
export const GUILD_CHECKIN_EXP = 100;
/** level n → n + 1 takes n times this */
export const GUILD_LEVEL_EXP = 2000;
export const GUILD_MAX_LEVEL = 10;
export const GUILD_SEATS = { first: 20, perLevel: 2, most: 30 };
/** characters of the notice, requests of one player that may wait at the same time */
export const GUILD_NOTICE_MAX = 300;
export const GUILD_ASKS_MAX = 5;
/** the board of a new guild */
export const GUILD_FIRST_NOTICE = 'ยินดีต้อนรับสู่กิลด์ใหม่ของเรา ชวนเพื่อนมาเข้ากิลด์ แล้วมาเช็กอินด้วยกันทุกวัน';
