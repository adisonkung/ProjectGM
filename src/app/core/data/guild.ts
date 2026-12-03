import { GuildFeedItem, GuildJoinRule, GuildListing, GuildMember } from '../models/guild';

/**
 * Guild sample data (user 2026-12-03). No server exists yet: the directory, member lists and activity below are
 * stand-ins so the screens can be played. Replace with server data later. Numbers are placeholders, not balance.
 */

/** crest colours (index saved in PlayerGuild.crest) */
export const GUILD_CRESTS = [
  { fill: '#6a1e26', name: 'แดงชาด' },
  { fill: '#1f3a5c', name: 'น้ำเงินคราม' },
  { fill: '#33224a', name: 'ม่วงราตรี' },
  { fill: '#1a3a26', name: 'เขียวมรกต' },
  { fill: '#4a3414', name: 'ทองอำพัน' },
] as const;

export const GUILD_RULES: { id: GuildJoinRule; label: string }[] = [
  { id: 'OPEN', label: 'เข้าได้ทันที' },
  { id: 'APPROVAL', label: 'ต้องอนุมัติ' },
  { id: 'CLOSED', label: 'ปิดรับ' },
];

export const GUILD_MIN_FLOORS = [0, 3, 5, 8] as const;

/** a new guild: level 1, this many seats */
export const GUILD_START_CAPACITY = 20;
/** guild coins for the daily check-in (placeholder) */
export const GUILD_CHECKIN_COINS = 20;

export const GUILD_DIRECTORY: GuildListing[] = [
  { id: 'g-dawn', name: 'ดาบรุ่งอรุณ', level: 5, crest: 0, rule: 'OPEN', minFloor: 0, members: 24, capacity: 30, note: 'ไต่หอคอยทุกวัน · ช่วยกันบริจาค' },
  { id: 'g-moon', name: 'หอเงาจันทร์', level: 3, crest: 2, rule: 'APPROVAL', minFloor: 5, members: 18, capacity: 25, note: 'ขั้นต่ำหอคอยชั้น 5' },
  { id: 'g-lion', name: 'สิงห์เหล็กทะยาน', level: 4, crest: 1, rule: 'OPEN', minFloor: 0, members: 11, capacity: 30, note: 'ผู้เล่นใหม่ยินดีต้อนรับ' },
  { id: 'g-jade', name: 'สวนมรกต', level: 2, crest: 3, rule: 'OPEN', minFloor: 0, members: 9, capacity: 20, note: 'เล่นชิล ๆ ไม่บังคับ' },
  { id: 'g-star', name: 'ดาราแห่งเกาะลอย', level: 6, crest: 4, rule: 'APPROVAL', minFloor: 8, members: 28, capacity: 30, note: 'ขั้นต่ำหอคอยชั้น 8' },
  { id: 'g-ship', name: 'เรือเหาะพเนจร', level: 1, crest: 1, rule: 'OPEN', minFloor: 0, members: 3, capacity: 20, note: 'กิลด์ใหม่ หาเพื่อนเล่น' },
];

/** sample people in a joined sample guild (the player is added on top) */
export const GUILD_SAMPLE_MEMBERS: GuildMember[] = [
  { name: 'อาเรน', role: 'LEADER', power: 28410, online: true, points: 1240 },
  { name: 'โอเวน', role: 'OFFICER', power: 25130, online: true, points: 1080 },
  { name: 'ทาเลีย', role: 'MEMBER', power: 22870, online: true, points: 960 },
  { name: 'รินเซ', role: 'MEMBER', power: 19220, online: false, points: 720 },
  { name: 'คาซิม', role: 'MEMBER', power: 18940, online: false, points: 610 },
  { name: 'มีรา', role: 'MEMBER', power: 17500, online: false, points: 540 },
];

export const GUILD_SAMPLE_FEED: GuildFeedItem[] = [
  { kind: 'gift', text: 'ทาเลีย บริจาคทอง 20,000 · EXP กิลด์ +300', time: '10:42' },
  { kind: 'join', text: 'รินเซ เข้าร่วมกิลด์', time: '09:15' },
  { kind: 'up', text: 'กิลด์เลื่อนเป็นเลเวลใหม่ · ที่นั่งเพิ่มขึ้น', time: 'เมื่อวาน' },
  { kind: 'role', text: 'โอเวน ได้เป็นรองหัวกิลด์', time: 'เมื่อวาน' },
  { kind: 'shop', text: 'ร้านค้ากิลด์เพิ่มสินค้าใหม่ 2 รายการ', time: '2 วันก่อน' },
];

export const GUILD_SAMPLE_NOTICE = 'สัปดาห์นี้ช่วยกันเช็กอินและบริจาคให้ครบ ดัน EXP กิลด์ให้ถึงเลเวลถัดไป จะได้เปิดช่องร้านค้าเพิ่ม ใครติดหอคอยทักในกิลด์ได้เลย เดี๋ยวช่วยดูทีมให้';
export const GUILD_OWN_NOTICE = 'ยินดีต้อนรับสู่กิลด์ใหม่ของเรา ชวนเพื่อนมาเข้ากิลด์ แล้วมาเช็กอินด้วยกันทุกวัน';
