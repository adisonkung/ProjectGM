/**
 * Patch 1 progression configuration (spec: claude/patch1-progression-spec.md).
 *
 * PROVISIONAL numbers: equipment stats / utility and skill-rank effects are first-pass values so the simulation
 * profiles can run. Hero EXP / breakthrough items / farm dungeons live in core/data/economy.ts
 * (next tasks: Equipment farming → Skill upgrade farming).
 *
 * Intended share of Patch 1 power (conceptual, not arithmetic): hero level 30–35 %, equipment 25–30 %,
 * skill ranks 15–20 %, composition + tactics on top.
 */
import { BREAKTHROUGHS } from './economy';
import { BreakthroughGate, FloorBand, PowerProfile } from '../models/progression';

export const PATCH_1 = {
  /** hero level cap of the released Patch 1 (Lv10 = a meaningful endgame milestone) */
  levelCap: 10,
  floors: 20,
  endgameFloor: 20,
  maxSkillRank: 5,
};

/** level → level + 1 needs a breakthrough first — derived from BREAKTHROUGHS (core/data/economy.ts, items + unlocks) */
export const BREAKTHROUGH_GATES: BreakthroughGate[] = BREAKTHROUGHS.map(b => ({ from: b.fromLevel, kind: b.tier === 3 ? 'MAJOR' : 'MILESTONE' }));


/**
 * Simulation power profiles (spec §13). Floor 10 design targets (AUTO / TACTICAL):
 * A fresh ≈ 0 / 0 · B early ≈ almost impossible · C mid 0–5 / 5–20 · D endgame-ready 10–25 / 40–65 ·
 * E developed 30–55 / 70–90 · F near-max 50–65 / 85–95.
 */
export const POWER_PROFILES: Record<string, PowerProfile> = {
  A: { id: 'A', label: 'Fresh', level: 1, gear: null, ranks: { skill: 1, skill2: 1, ult: 1 } },
  B: { id: 'B', label: 'Early', level: 5, gear: 'BASIC', ranks: { skill: 1, skill2: 2, ult: 1 } },
  C: { id: 'C', label: 'First wall (basic gear)', level: 7, gear: 'BASIC', ranks: { skill: 2, skill2: 2, ult: 1 } },
  D: { id: 'D', label: 'Mid', level: 8, gear: 'MID', ranks: { skill: 2, skill2: 3, ult: 2 } },
  E: { id: 'E', label: 'Endgame ready', level: 9, gear: 'GOOD', ranks: { skill: 3, skill2: 4, ult: 3 } },
  F: { id: 'F', label: 'Developed', level: 10, gear: 'VERY_GOOD', ranks: { skill: 4, skill2: 5, ult: 4 } },
  G: { id: 'G', label: 'Near-max Patch 1', level: 10, gear: 'NEAR_MAX', ranks: { skill: 5, skill2: 5, ult: 5 } },
  // diagnostics: one system alone must not guarantee late floors
  LVL: { id: 'LVL', label: 'Level only (no gear, rank 1)', level: 10, gear: null, ranks: { skill: 1, skill2: 1, ult: 1 } },
  GEAR: { id: 'GEAR', label: 'Gear only (Lv1, Very Good gear, rank 1)', level: 1, gear: 'VERY_GOOD', ranks: { skill: 1, skill2: 1, ult: 1 } },
  // equipment-only ladder (Equipment spec §56): Lv10, skill rank 1, gear profile 0–5
  EQ0: { id: 'EQ0', label: 'Lv10 SR1 · no gear', level: 10, gear: null, ranks: { skill: 1, skill2: 1, ult: 1 } },
  EQ1: { id: 'EQ1', label: 'Lv10 SR1 · Basic gear', level: 10, gear: 'BASIC', ranks: { skill: 1, skill2: 1, ult: 1 } },
  EQ2: { id: 'EQ2', label: 'Lv10 SR1 · Mid gear', level: 10, gear: 'MID', ranks: { skill: 1, skill2: 1, ult: 1 } },
  EQ3: { id: 'EQ3', label: 'Lv10 SR1 · Good gear', level: 10, gear: 'GOOD', ranks: { skill: 1, skill2: 1, ult: 1 } },
  EQ4: { id: 'EQ4', label: 'Lv10 SR1 · Very Good gear', level: 10, gear: 'VERY_GOOD', ranks: { skill: 1, skill2: 1, ult: 1 } },
  EQ5: { id: 'EQ5', label: 'Lv10 SR1 · Near-max gear', level: 10, gear: 'NEAR_MAX', ranks: { skill: 1, skill2: 1, ult: 1 } },
  // combined ladder (Skill Upgrade spec): Lv10 + gear profile + skill profile S0–S5 (ranks by hero priority)
  SA: { id: 'SA', label: 'Lv10 · no gear · S0', level: 10, gear: null, ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: 'S0' },
  SB: { id: 'SB', label: 'Lv10 · Mid gear · S0', level: 10, gear: 'MID', ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: 'S0' },
  SC: { id: 'SC', label: 'Lv10 · Mid gear · S2', level: 10, gear: 'MID', ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: 'S2' },
  SD: { id: 'SD', label: 'Lv10 · Good gear · S3', level: 10, gear: 'GOOD', ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: 'S3' },
  SE: { id: 'SE', label: 'Lv10 · Very Good gear · S4', level: 10, gear: 'VERY_GOOD', ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: 'S4' },
  SF: { id: 'SF', label: 'Lv10 · Near-max gear · S5', level: 10, gear: 'NEAR_MAX', ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: 'S5' },
  // skill-only ladder: Lv10, no gear, S1–S5 (one system alone must not carry late floors)
  ...Object.fromEntries([1, 2, 3, 4, 5].map(n => [`SK${n}`, { id: `SK${n}`, label: `Lv10 · no gear · S${n}`, level: 10, gear: null, ranks: { skill: 1, skill2: 1, ult: 1 }, skillProfile: `S${n}` }])),
};

/** Floor 10 design targets per profile (diagnostic ranges, never forced) — rebalance spec §33 */
export const FLOOR10_TARGETS: Record<string, { auto: [number, number]; tactical: [number, number] }> = {
  A: { auto: [0, 0], tactical: [0, 0] },
  B: { auto: [0, 0], tactical: [0, 2] },
  C: { auto: [0, 2], tactical: [0, 5] },
  D: { auto: [0, 5], tactical: [0, 15] },
  E: { auto: [5, 15], tactical: [25, 45] },
  F: { auto: [15, 35], tactical: [50, 75] },
  G: { auto: [35, 55], tactical: [75, 90] },
  LVL: { auto: [0, 0], tactical: [0, 5] },
  // Skill Upgrade spec: Good+S3 / VG+S4 / NearMax+S5
  SD: { auto: [5, 15], tactical: [25, 45] },
  SE: { auto: [15, 35], tactical: [50, 75] },
  SF: { auto: [35, 55], tactical: [75, 90] },
};

function infectedBand(simProfile: 'E' | 'F' | 'G', hint: string): FloorBand {
  const profile = POWER_PROFILES[simProfile];
  return { levels: [10, 10], role: 'ENDGAME', gear: profile.gear, skillRank: profile.ranks.skill2,
    simProfile, simLevel: 10, failureHints: [hint] };
}

/** the Patch 1 tower journey (recommendations, never entry locks) */
export const FLOOR_BANDS: Record<number, FloorBand> = {
  1: { levels: [1, 1], role: 'ONBOARDING', gear: null, skillRank: 1, simProfile: 'A', failureHints: ['basic combat', 'formation'] },
  2: { levels: [1, 1], role: 'ONBOARDING', gear: null, skillRank: 1, simProfile: 'A', failureHints: ['protect the backline from archers', 'Focus Target'] },
  3: { levels: [1, 2], role: 'ONBOARDING', gear: null, skillRank: 1, simProfile: 'A', failureHints: ['interrupt the Alpha Howl'] },
  4: { levels: [2, 3], role: 'EARLY', gear: null, skillRank: 1, simProfile: 'A', failureHints: ['spread out against Poison Cloud', 'HP carries between waves'] },
  5: { levels: [4, 5], role: 'EARLY', gear: 'BASIC', skillRank: 2, simProfile: 'B', simLevel: 4, failureHints: ['backline placement vs Shadow Panther'] },
  6: { levels: [5, 6], role: 'TRANSITION', gear: 'BASIC', skillRank: 2, simProfile: 'B', simLevel: 5, failureHints: ['Focus / interrupt the Goblin Shaman', 'start upgrading heroes'] },
  7: {
    levels: [6, 8], role: 'WALL', gear: 'BASIC', skillRank: 2, simProfile: 'C', simLevel: 7,
    failureHints: ['need levels', 'interrupt Crimson Rally', 'need equipment'],
  },
  8: {
    levels: [7, 8], role: 'WALL', gear: 'MID', skillRank: 3, simProfile: 'D', simLevel: 8,
    failureHints: ['backline too fragile', 'interrupt Spore Burst'],
  },
  9: {
    levels: [8, 10], role: 'WALL', gear: 'GOOD', skillRank: 3, simProfile: 'E', simLevel: 9,
    failureHints: ['support enemies not controlled', 'focus the Spore Seers', 'more burst'],
  },
  10: {
    levels: [9, 10], role: 'ENDGAME', gear: 'GOOD', skillRank: 4, simProfile: 'E', simLevel: 9,
    failureHints: ['interrupt Call of the Forest', 'interrupt Entangling Roots', 'hold ultimates for the late phases', 'team not developed enough'],
  },
  11: infectedBand('E', 'กำจัดด้วงพุพองก่อนแนวหน้าติดเชื้อ'),
  12: infectedBand('E', 'วางตัวคุ้มกันแนวหลังจากวิญญาณหมอก'),
  13: infectedBand('E', 'ขัดจังหวะบ่วงรากจันทรา'),
  14: infectedBand('E', 'เล็งหมอผีมืดก่อนที่มันจะเสริมพลังให้ฝูง'),
  15: infectedBand('F', 'แยกแนวหลังออกจากกันเพื่อหลบหมอกดำ'),
  16: infectedBand('F', 'ขัดจังหวะบทสวดมืดและกำจัดแม่มดหมอก'),
  17: infectedBand('F', 'หยุดเสียงคำรามก่อนถูกกรงเล็บโจมตีซ้ำ'),
  18: infectedBand('F', 'ป้องกันแนวหลังและขัดจังหวะบ่วงรากจันทรา'),
  19: infectedBand('G', 'กำจัดหมอผีมืดก่อนรับมือกวางเขาจันทร์'),
  20: infectedBand('G', 'ทำลายเกจ Break ตอนบอสร่ายคลื่นพลัง แล้วใช้ท่าไม้ตายเมื่อแกนเปิด'),
};
