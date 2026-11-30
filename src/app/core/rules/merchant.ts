/**
 * The airship merchant beside the sky island (user 2026-11-30): six offers — four for gold, two "special" for gems —
 * new stock every 8 h, each offer bought once. Stock is seeded from the island and the 8 h window, so nothing but the
 * bought slots is saved. Items only appear once the tower opens their tier.
 */
import { GameState } from '../models/game-state';
import { mulberry32 } from './island';
import { grantItems } from './rewards';

export const MERCHANT_WINDOW_HOURS = 8;
export const MERCHANT_GOLD_SLOTS = 4;
export const MERCHANT_GEM_SLOTS = 2;
/** one gold offer per stock is on sale */
export const MERCHANT_SALE = 0.2;

export interface MerchantGood { itemId: string; count: number; price: number; unlockFloor: number }
export interface MerchantOffer { slot: number; itemId: string; count: number; price: number; base: number; currency: 'gold' | 'gems'; sale: boolean }

export const MERCHANT_GOLD_GOODS: MerchantGood[] = [
  { itemId: 'exp_potion_s', count: 5, price: 500, unlockFloor: 0 },
  { itemId: 'exp_potion_m', count: 3, price: 900, unlockFloor: 5 },
  { itemId: 'exp_potion_l', count: 1, price: 1000, unlockFloor: 8 },
  { itemId: 'enhancement_ore', count: 20, price: 800, unlockFloor: 0 },
  { itemId: 'equip_frag_basic', count: 5, price: 150, unlockFloor: 0 },
  { itemId: 'equip_frag_refined_iron', count: 5, price: 250, unlockFloor: 2 },
  { itemId: 'equip_frag_rare', count: 5, price: 400, unlockFloor: 4 },
  { itemId: 'equip_frag_elite', count: 5, price: 700, unlockFloor: 6 },
  { itemId: 'equip_frag_epic', count: 5, price: 1100, unlockFloor: 8 },
  { itemId: 'skill_tome_frag_1', count: 5, price: 600, unlockFloor: 4 },
  { itemId: 'skill_tome_frag_2', count: 3, price: 900, unlockFloor: 6 },
  { itemId: 'skill_tome_frag_3', count: 2, price: 1200, unlockFloor: 8 },
  { itemId: 'bt_fragment_1', count: 3, price: 900, unlockFloor: 5 },
  { itemId: 'bt_fragment_2', count: 3, price: 1500, unlockFloor: 7 },
];
export const MERCHANT_GEM_GOODS: MerchantGood[] = [
  { itemId: 'exp_potion_m', count: 3, price: 40, unlockFloor: 0 },
  { itemId: 'enhancement_ore', count: 50, price: 50, unlockFloor: 0 },
  { itemId: 'bt_stone_1', count: 1, price: 60, unlockFloor: 5 },
  { itemId: 'skill_tome_2', count: 1, price: 80, unlockFloor: 6 },
  { itemId: 'bt_stone_2', count: 1, price: 100, unlockFloor: 7 },
  { itemId: 'exp_potion_l', count: 5, price: 120, unlockFloor: 8 },
  { itemId: 'skill_tome_3', count: 1, price: 140, unlockFloor: 8 },
  { itemId: 'bt_stone_3', count: 1, price: 150, unlockFloor: 8 },
];

export const merchantWindow = (now: number) => Math.floor(now / (MERCHANT_WINDOW_HOURS * 3_600_000));
/** ms until the next stock */
export const msToRestock = (now: number) => (merchantWindow(now) + 1) * MERCHANT_WINDOW_HOURS * 3_600_000 - now;

function hash(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return h >>> 0;
}

function pick(goods: MerchantGood[], n: number, rnd: () => number): MerchantGood[] {
  const pool = [...goods];
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  return pool.slice(0, n);
}

/** the six offers of a stock window (same island + window + floor → same stock) */
export function merchantStock(seedText: string, window: number, cleared: number): MerchantOffer[] {
  const rnd = mulberry32(hash(`${seedText}|${window}`));
  const gold = pick(MERCHANT_GOLD_GOODS.filter(g => cleared >= g.unlockFloor), MERCHANT_GOLD_SLOTS, rnd);
  const gems = pick(MERCHANT_GEM_GOODS.filter(g => cleared >= g.unlockFloor), MERCHANT_GEM_SLOTS, rnd);
  const saleAt = Math.floor(rnd() * gold.length);
  return [
    ...gold.map((g, i) => ({ slot: i, itemId: g.itemId, count: g.count, base: g.price, currency: 'gold' as const, sale: i === saleAt,
      price: i === saleAt ? Math.round(g.price * (1 - MERCHANT_SALE) / 10) * 10 : g.price })),
    ...gems.map((g, i) => ({ slot: MERCHANT_GOLD_SLOTS + i, itemId: g.itemId, count: g.count, base: g.price, currency: 'gems' as const, sale: false, price: g.price })),
  ];
}

export const merchantSeed = (s: Pick<GameState, 'island'>) => s.island?.name ?? 'eldervane';

/** bought slots of the current window */
export function boughtSlots(s: Pick<GameState, 'island'>, now: number): number[] {
  const m = s.island?.merchant;
  return m && m.window === merchantWindow(now) ? m.bought : [];
}

/** a new stock the player has not opened yet */
export const merchantNew = (s: Pick<GameState, 'island'>, now: number) => (s.island?.merchant?.seen ?? -1) !== merchantWindow(now);

export function markMerchantSeen(s: GameState, now: number): GameState {
  if (!s.island) return s;
  const w = merchantWindow(now);
  const m = s.island.merchant;
  return { ...s, island: { ...s.island, merchant: { window: w, bought: m && m.window === w ? m.bought : [], seen: w } } };
}

/** buy one offer of the current stock (null = sold / not enough currency) */
export function buyOffer(s: GameState, slot: number, now: number): GameState | null {
  if (!s.island) return null;
  const w = merchantWindow(now);
  const offer = merchantStock(merchantSeed(s), w, s.cleared).find(o => o.slot === slot);
  const bought = boughtSlots(s, now);
  if (!offer || bought.includes(slot)) return null;
  const wallet = offer.currency === 'gold' ? s.gold : s.gems;
  if (wallet < offer.price) return null;
  const { inventory, carry } = grantItems(s.inventory, s.rewardCarry ?? {}, [{ itemId: offer.itemId, count: offer.count }]);
  return {
    ...s, inventory, rewardCarry: carry,
    ...(offer.currency === 'gold' ? { gold: s.gold - offer.price } : { gems: s.gems - offer.price }),
    island: { ...s.island, merchant: { ...s.island.merchant, window: w, bought: [...bought, slot], seen: s.island.merchant?.seen } },
  };
}
