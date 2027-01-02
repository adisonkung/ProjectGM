import type { ArenaTier } from '../models/arena';
import type { StageDef } from '../models/stage';

/** the ground of every arena fight: no foes of its own, the other team comes from the other player (`BattleConfig.rivals`) */
export const ARENA_STAGE: StageDef = {
  floor: 1, id: 'arena', name: 'ลานประลอง', mode: 'eliminate', rulePreset: 'arena', timeLimit: 150, enemies: [], background: 'forest-1',
  special: { kind: 'STORY', goal: 'ล้มทีมคู่แข่งให้หมดก่อนหมดเวลา', duel: { hp: 3, gauge: 30, fever: { at: 45, every: 8, status: 'arena_fever' } } },
};

// ---------------------------------------------------------------- placeholder numbers, to be settled with the rest of the economy
/** floor of the tower that opens the arena: before it a player has no team to speak of, and is nobody's opponent */
export const ARENA_FLOOR = 3;
/** fights a day */
export const ARENA_TICKETS = 10;
/** opponents to choose from */
export const ARENA_FOES = 5;
export const ARENA_START = 1000;
/** gold of every fight */
export const ARENA_GOLD = { won: 300, lost: 100 };

const week = (gems: number, gold: number) => [{ id: 'gems', count: gems }, { id: 'gold', count: gold }];
/** lowest first */
export const ARENA_TIERS: ArenaTier[] = [
  { id: 'bronze', name: 'ทองแดง', from: 0, color: '#c98a5a', reward: week(50, 3000) },
  { id: 'silver', name: 'เงิน', from: 1050, color: '#cdd6e2', reward: week(100, 5000) },
  { id: 'gold', name: 'ทอง', from: 1150, color: '#f0c766', reward: week(150, 8000) },
  { id: 'platinum', name: 'แพลทินัม', from: 1300, color: '#7fd6c8', reward: week(220, 12_000) },
  { id: 'diamond', name: 'เพชร', from: 1500, color: '#8fb8ff', reward: week(300, 16_000) },
  { id: 'legend', name: 'ตำนาน', from: 1750, color: '#e0637a', reward: week(400, 20_000) },
];

/** how strong a keeper of the arena with that many points is: profile (core/data/progression.ts) and level of the heroes */
export const ARENA_GUARDS: { from: number; profile: string; level: number }[] = [
  { from: 0, profile: 'A', level: 1 }, { from: 850, profile: 'A', level: 2 }, { from: 920, profile: 'A', level: 3 }, { from: 980, profile: 'B', level: 4 }, { from: 1040, profile: 'B', level: 5 },
  { from: 1100, profile: 'C', level: 6 }, { from: 1170, profile: 'C', level: 7 }, { from: 1250, profile: 'D', level: 8 }, { from: 1350, profile: 'E', level: 9 }, { from: 1500, profile: 'F', level: 10 }, { from: 1700, profile: 'G', level: 10 },
];
export const ARENA_GUARD_NAMES = ['ผู้เฝ้าประตูหิน', 'ผู้เฝ้าระฆังเงิน', 'ผู้เฝ้าโคมฟ้า', 'ผู้เฝ้าสะพานจันทร์', 'ผู้เฝ้าหอลม', 'ผู้เฝ้าบันไดเมฆ', 'ผู้เฝ้าตราสิงห์', 'ผู้เฝ้าสระดาว', 'ผู้เฝ้าธงแดง', 'ผู้เฝ้าเตาหลอม', 'ผู้เฝ้ารุ่งสาง', 'ผู้เฝ้าราตรี'];
