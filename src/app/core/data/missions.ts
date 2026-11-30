import { MissionChest, MissionDef, MissionPeriod } from '../models/mission';

/**
 * Mission boards (user 2026-11-30: "อิงของรางวัลและภารกิจจากเกมอื่นๆ เช่น 7k rebirth, epic7").
 * Pattern from Seven Knights Re:BIRTH: every mission is worth 20 activity points, the gauge has chests at
 * 20 / 40 / 60 / 80 / 100, and any 5 missions fill it — so a player can skip what they do not feel like doing.
 * Epic Seven-style weekly "log in on 5 days". Each mission also pays a small reward of its own.
 *
 * ⚠ Reward amounts are a first pass scaled to this economy (merchant prices, tower first clears) — tune freely.
 * Ids are stable: the save remembers claimed missions by id.
 */
export const MISSION_GAUGE_MAX = 100;

export const MISSIONS: MissionDef[] = [
  // ---------------------------------------------------------------- daily (reset at local midnight)
  { id: 'd-login', period: 'daily', event: 'LOGIN', target: 1, title: 'เข้าสู่เกม', points: 20, rewards: [{ id: 'gold', count: 2000 }], icon: 'home' },
  { id: 'd-win', period: 'daily', event: 'BATTLE_WIN', target: 3, title: 'ชนะการต่อสู้ 3 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 3000 }], route: '/tower', icon: 'sword' },
  { id: 'd-dungeon', period: 'daily', event: 'DUNGEON_RUN', target: 2, title: 'ผ่านดันเจี้ยนรายวัน 2 ครั้ง', points: 20, rewards: [{ id: 'exp_potion_s', count: 3 }], route: '/dungeons', icon: 'scroll' },
  { id: 'd-summon', period: 'daily', event: 'SUMMON', target: 1, title: 'อัญเชิญฮีโร่ 1 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 2000 }], route: '/gacha', icon: 'summon' },
  { id: 'd-enhance', period: 'daily', event: 'GEAR_ENHANCE', target: 1, title: 'ตีบวกอุปกรณ์ 1 ครั้ง', points: 20, rewards: [{ id: 'enhancement_ore', count: 10 }], route: '/forge', icon: 'shield' },
  { id: 'd-station', period: 'daily', event: 'STATION_COLLECT', target: 1, title: 'เก็บผลผลิตจากสถานีบนเกาะ', points: 20, rewards: [{ id: 'gold', count: 2000 }], route: '/island', icon: 'home' },
  { id: 'd-potion', period: 'daily', event: 'POTION', target: 3, title: 'ใช้ยาฝึกฝน 3 ขวด', points: 20, rewards: [{ id: 'gold', count: 2000 }], route: '/heroes', icon: 'exp' },

  // ---------------------------------------------------------------- weekly (reset Monday 00:00 local)
  { id: 'w-login', period: 'weekly', event: 'LOGIN', target: 5, title: 'เข้าสู่เกม 5 วัน', points: 20, rewards: [{ id: 'gems', count: 50 }], icon: 'home' },
  { id: 'w-tower', period: 'weekly', event: 'TOWER_WIN', target: 5, title: 'ชนะในหอคอย 5 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 8000 }], route: '/tower', icon: 'tower' },
  { id: 'w-dungeon', period: 'weekly', event: 'DUNGEON_RUN', target: 15, title: 'ผ่านดันเจี้ยนรายวัน 15 ครั้ง', points: 20, rewards: [{ id: 'exp_potion_m', count: 3 }], route: '/dungeons', icon: 'scroll' },
  { id: 'w-summon', period: 'weekly', event: 'SUMMON', target: 10, title: 'อัญเชิญฮีโร่ 10 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 8000 }], route: '/gacha', icon: 'summon' },
  { id: 'w-enhance', period: 'weekly', event: 'GEAR_ENHANCE', target: 10, title: 'ตีบวกอุปกรณ์ 10 ครั้ง', points: 20, rewards: [{ id: 'enhancement_ore', count: 30 }], route: '/forge', icon: 'shield' },
  { id: 'w-craft', period: 'weekly', event: 'GEAR_CRAFT', target: 3, title: 'สร้างอุปกรณ์ 3 ชิ้น', points: 20, rewards: [{ id: 'equip_frag_basic', count: 10 }], route: '/forge', icon: 'shield' },
  { id: 'w-skill', period: 'weekly', event: 'SKILL_UP', target: 2, title: 'อัปเกรดสกิล 2 ครั้ง', points: 20, rewards: [{ id: 'skill_tome_frag_1', count: 5 }], route: '/heroes', icon: 'scroll' },
  { id: 'w-merchant', period: 'weekly', event: 'MERCHANT_BUY', target: 3, title: 'ซื้อของจากพ่อค้าเรือเหาะ 3 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 5000 }], route: '/island', icon: 'coin' },
  { id: 'w-alchemy', period: 'weekly', event: 'ALCHEMY', target: 3, title: 'แปรธาตุที่แท่นแปรธาตุ 3 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 5000 }], route: '/island', icon: 'crystal' },

  // ---------------------------------------------------------------- monthly (reset on the 1st, 00:00 local)
  { id: 'm-login', period: 'monthly', event: 'LOGIN', target: 20, title: 'เข้าสู่เกม 20 วัน', points: 20, rewards: [{ id: 'gems', count: 200 }], icon: 'home' },
  { id: 'm-win', period: 'monthly', event: 'BATTLE_WIN', target: 100, title: 'ชนะการต่อสู้ 100 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 30000 }], route: '/tower', icon: 'sword' },
  { id: 'm-dungeon', period: 'monthly', event: 'DUNGEON_RUN', target: 60, title: 'ผ่านดันเจี้ยนรายวัน 60 ครั้ง', points: 20, rewards: [{ id: 'exp_potion_l', count: 5 }], route: '/dungeons', icon: 'scroll' },
  { id: 'm-summon', period: 'monthly', event: 'SUMMON', target: 40, title: 'อัญเชิญฮีโร่ 40 ครั้ง', points: 20, rewards: [{ id: 'astral_summon_seal', count: 3 }], route: '/gacha', icon: 'summon' },
  { id: 'm-enhance', period: 'monthly', event: 'GEAR_ENHANCE', target: 40, title: 'ตีบวกอุปกรณ์ 40 ครั้ง', points: 20, rewards: [{ id: 'enhancement_ore', count: 100 }], route: '/forge', icon: 'shield' },
  { id: 'm-skill', period: 'monthly', event: 'SKILL_UP', target: 8, title: 'อัปเกรดสกิล 8 ครั้ง', points: 20, rewards: [{ id: 'skill_tome_frag_2', count: 5 }], route: '/heroes', icon: 'scroll' },
  { id: 'm-growth', period: 'monthly', event: 'HERO_GROWTH', target: 2, title: 'ทะลวงขีดจำกัดหรืออัปดาวฮีโร่ 2 ครั้ง', points: 20, rewards: [{ id: 'universal_memory', count: 10 }], route: '/heroes', icon: 'star' },
  { id: 'm-nightmare', period: 'monthly', event: 'NIGHTMARE_WIN', target: 10, title: 'ชนะหอคอยโหมดฝันร้าย 10 ครั้ง', points: 20, rewards: [{ id: 'gold', count: 30000 }], route: '/tower', icon: 'skull' },
];

/** gauge chests per period (thresholds out of MISSION_GAUGE_MAX) */
export const MISSION_CHESTS: Record<MissionPeriod, MissionChest[]> = {
  daily: [
    { at: 20, rewards: [{ id: 'gold', count: 5000 }] },
    { at: 40, rewards: [{ id: 'exp_potion_m', count: 2 }] },
    { at: 60, rewards: [{ id: 'enhancement_ore', count: 20 }] },
    { at: 80, rewards: [{ id: 'astral_summon_seal', count: 1 }] },
    { at: 100, rewards: [{ id: 'gems', count: 50 }] },
  ],
  weekly: [
    { at: 20, rewards: [{ id: 'gold', count: 15000 }] },
    { at: 40, rewards: [{ id: 'skill_tome_frag_1', count: 10 }] },
    { at: 60, rewards: [{ id: 'astral_summon_seal', count: 3 }] },
    { at: 80, rewards: [{ id: 'bt_fragment_1', count: 5 }] },
    { at: 100, rewards: [{ id: 'gems', count: 300 }] },
  ],
  monthly: [
    { at: 20, rewards: [{ id: 'gold', count: 50000 }] },
    { at: 40, rewards: [{ id: 'universal_memory', count: 30 }] },
    { at: 60, rewards: [{ id: 'golden_summon_seal', count: 1 }] },
    { at: 80, rewards: [{ id: 'bt_stone_2', count: 2 }] },
    { at: 100, rewards: [{ id: 'gems', count: 1000 }] },
  ],
};

export const MISSION_PERIODS: { id: MissionPeriod; label: string; en: string }[] = [
  { id: 'daily', label: 'รายวัน', en: 'DAILY' },
  { id: 'weekly', label: 'รายสัปดาห์', en: 'WEEKLY' },
  { id: 'monthly', label: 'รายเดือน', en: 'MONTHLY' },
];
