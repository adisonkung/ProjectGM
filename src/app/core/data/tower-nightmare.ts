/**
 * Tower Nightmare (spec ELDERVANE_TOWER_DIFFICULTY_SPEC, user 2026-11-30): F1–F20 again on the same scenes and
 * monsters, stronger per floor. Unlocks after Normal F10. Max level stays 10.
 *
 * ⚠ PROVISIONAL — the spec locks neither the stat scale nor the gold. These are placeholders picked with a quick
 * `npm run hero-sim -- --nightmare` smoke so the curve rises floor by floor. The First Major Balance Pass must
 * replace them (and add Nightmare-only rewards — gold-only is NOT the final reward design).
 * Composition / AI / boss-mechanic changes from the spec are not in yet: Nightmare reuses the Normal waves.
 */
export interface NightmareFloor {
  /** enemy HP / ATK / DEF multipliers (StageDef.difficultyScale) */
  scale: { hp: number; atk: number; def: number };
  /** gold for the first clear (replaces the repeat gold that run) */
  firstGold: number;
  /** gold for every repeat clear */
  repeatGold: number;
}

/** Normal floor that opens Nightmare */
export const NIGHTMARE_UNLOCK_FLOOR = 10;
/** recommended level shown for every Nightmare floor (Patch 1 cap) */
export const NIGHTMARE_LEVEL = 10;

export const NIGHTMARE_FLOORS: Record<number, NightmareFloor> = {
  1: { scale: { hp: 3.6, atk: 2.2, def: 1.6 }, firstGold: 3000, repeatGold: 300 },
  2: { scale: { hp: 3.5, atk: 2.15, def: 1.6 }, firstGold: 3500, repeatGold: 340 },
  3: { scale: { hp: 3.3, atk: 2.1, def: 1.55 }, firstGold: 4000, repeatGold: 380 },
  4: { scale: { hp: 3.0, atk: 2.0, def: 1.5 }, firstGold: 5000, repeatGold: 420 },
  5: { scale: { hp: 1.9, atk: 1.5, def: 1.25 }, firstGold: 6000, repeatGold: 460 },
  6: { scale: { hp: 2.4, atk: 1.8, def: 1.4 }, firstGold: 7000, repeatGold: 520 },
  7: { scale: { hp: 1.45, atk: 1.25, def: 1.15 }, firstGold: 8000, repeatGold: 580 },
  8: { scale: { hp: 2.6, atk: 1.9, def: 1.4 }, firstGold: 9500, repeatGold: 640 },
  9: { scale: { hp: 2.3, atk: 1.8, def: 1.35 }, firstGold: 11000, repeatGold: 720 },
  10: { scale: { hp: 1.3, atk: 1.2, def: 1.1 }, firstGold: 13000, repeatGold: 800 },
  11: { scale: { hp: 1.08, atk: 1.06, def: 1.04 }, firstGold: 14000, repeatGold: 840 },
  12: { scale: { hp: 1.12, atk: 1.08, def: 1.06 }, firstGold: 15000, repeatGold: 880 },
  13: { scale: { hp: 1.14, atk: 1.12, def: 1.08 }, firstGold: 16000, repeatGold: 920 },
  14: { scale: { hp: 1.21, atk: 1.17, def: 1.11 }, firstGold: 17000, repeatGold: 960 },
  15: { scale: { hp: 1.32, atk: 1.25, def: 1.16 }, firstGold: 18000, repeatGold: 1000 },
  16: { scale: { hp: 1.26, atk: 1.21, def: 1.12 }, firstGold: 19000, repeatGold: 1040 },
  17: { scale: { hp: 1.2, atk: 1.16, def: 1.1 }, firstGold: 20000, repeatGold: 1080 },
  18: { scale: { hp: 1.23, atk: 1.17, def: 1.11 }, firstGold: 21000, repeatGold: 1120 },
  19: { scale: { hp: 1.22, atk: 1.17, def: 1.11 }, firstGold: 22000, repeatGold: 1160 },
  20: { scale: { hp: 1.1, atk: 1.08, def: 1.06 }, firstGold: 23000, repeatGold: 1200 },
};
