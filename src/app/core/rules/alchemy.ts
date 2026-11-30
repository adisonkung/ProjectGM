/**
 * Alchemy altar (the former ascension shrine, user 2026-11-30): turn spare materials into the ones you need. Every
 * recipe loses value on purpose (4 → 1 up a tier, 1 → 2 down, ore ↔ fragments round trip halves), plus a gold fee,
 * so the altar never adds items to the game — it only reshapes what the player already has and spends gold.
 * A recipe opens when its output tier normally starts dropping (tower floor).
 */
import { TIER_CONFIG } from '../data/equipment-patch-one';
import { GameState } from '../models/game-state';

export type AlchemyGroup = 'potion' | 'tome' | 'gear' | 'stone';
export interface AlchemyRecipe {
  id: string;
  group: AlchemyGroup;
  from: { itemId: string; count: number };
  to: { itemId: string; count: number };
  /** gold fee per craft */
  gold: number;
  /** cleared tower floor needed */
  unlockFloor: number;
}

export const ALCHEMY_GROUPS: { id: AlchemyGroup; name: string; icon: string }[] = [
  { id: 'potion', name: 'ยาฝึกฝน', icon: 'exp_potion_m' },
  { id: 'tome', name: 'ตำราสกิล', icon: 'skill_tome_2' },
  { id: 'gear', name: 'แร่ & เศษอุปกรณ์', icon: 'enhancement_ore' },
  { id: 'stone', name: 'หินทะลวงขีด', icon: 'bt_stone_1' },
];

const r = (id: string, group: AlchemyGroup, from: [string, number], to: [string, number], gold: number, unlockFloor: number): AlchemyRecipe =>
  ({ id, group, from: { itemId: from[0], count: from[1] }, to: { itemId: to[0], count: to[1] }, gold, unlockFloor });

const GEAR = [1, 2, 3, 4, 5] as const;
const frag = (t: (typeof GEAR)[number]) => TIER_CONFIG[t].material;

export const ALCHEMY_RECIPES: AlchemyRecipe[] = [
  // training potions (50 / 150 / 500 EXP): 4 → 1 up, 1 → 2 or 3 down
  r('potion_s_m', 'potion', ['exp_potion_s', 4], ['exp_potion_m', 1], 50, 5),
  r('potion_m_l', 'potion', ['exp_potion_m', 4], ['exp_potion_l', 1], 150, 8),
  r('potion_l_m', 'potion', ['exp_potion_l', 1], ['exp_potion_m', 3], 50, 8),
  r('potion_m_s', 'potion', ['exp_potion_m', 1], ['exp_potion_s', 2], 20, 5),
  // skill tomes
  r('tome_1_2', 'tome', ['skill_tome_1', 4], ['skill_tome_2', 1], 300, 6),
  r('tome_2_3', 'tome', ['skill_tome_2', 4], ['skill_tome_3', 1], 600, 8),
  r('tome_2_1', 'tome', ['skill_tome_2', 1], ['skill_tome_1', 2], 100, 6),
  r('tome_3_2', 'tome', ['skill_tome_3', 1], ['skill_tome_2', 2], 200, 8),
  // equipment fragments: tier up 4 → 1, tier down 1 → 2, ore ↔ fragments (20 ore → 3 · 3 → 10 ore)
  ...GEAR.slice(0, 4).map(t => r(`gear_${t}_${t + 1}`, 'gear', [frag(t), 4], [frag((t + 1) as 2), 1], 100 * t, TIER_CONFIG[(t + 1) as 2].floor)),
  ...GEAR.slice(1).map(t => r(`gear_${t}_${t - 1}`, 'gear', [frag(t), 1], [frag((t - 1) as 1), 2], 50, TIER_CONFIG[t].floor)),
  ...GEAR.map(t => r(`ore_gear_${t}`, 'gear', ['enhancement_ore', 20], [frag(t), 3], 100, TIER_CONFIG[t].floor)),
  ...GEAR.map(t => r(`gear_ore_${t}`, 'gear', [frag(t), 3], ['enhancement_ore', 10], 50, TIER_CONFIG[t].floor)),
  // breakthrough stones (Ascension I / II / III open at floors 5 / 7 / 8): up only
  r('stone_1_2', 'stone', ['bt_stone_1', 5], ['bt_stone_2', 1], 1000, 7),
  r('stone_2_3', 'stone', ['bt_stone_2', 5], ['bt_stone_3', 1], 2000, 8),
];
export const ALCHEMY_BY_ID: Record<string, AlchemyRecipe> = Object.fromEntries(ALCHEMY_RECIPES.map(x => [x.id, x]));

export const recipeOpen = (x: AlchemyRecipe, cleared: number) => cleared >= x.unlockFloor;

/** how many times the player can craft a recipe right now (items and gold) */
export function maxCrafts(s: Pick<GameState, 'inventory' | 'gold' | 'cleared'>, x: AlchemyRecipe): number {
  if (!recipeOpen(x, s.cleared)) return 0;
  const byItem = Math.floor((s.inventory[x.from.itemId] ?? 0) / x.from.count);
  const byGold = x.gold > 0 ? Math.floor(s.gold / x.gold) : Infinity;
  return Math.max(0, Math.min(byItem, byGold));
}

/** craft a recipe `times` times (null = not allowed / not enough) */
export function craft(s: GameState, recipeId: string, times: number): GameState | null {
  const x = ALCHEMY_BY_ID[recipeId];
  const n = Math.floor(times);
  if (!x || n < 1 || maxCrafts(s, x) < n) return null;
  const inv = { ...s.inventory };
  inv[x.from.itemId] = (inv[x.from.itemId] ?? 0) - x.from.count * n;
  inv[x.to.itemId] = (inv[x.to.itemId] ?? 0) + x.to.count * n;
  return { ...s, inventory: inv, gold: s.gold - x.gold * n };
}
