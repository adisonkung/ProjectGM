import '../../../testing/legacy-roster';
import { ITEMS } from '../data/economy';
import { newGameState } from '../data/starter';
import { GameState } from '../models/game-state';
import { normalizeIsland, syncIsland } from './island';
import {
  boughtSlots, buyOffer, markMerchantSeen, MERCHANT_GEM_GOODS, MERCHANT_GOLD_GOODS, MERCHANT_WINDOW_HOURS, merchantNew, merchantSeed, merchantStock, merchantWindow,
} from './merchant';

const T0 = Date.UTC(2026, 10, 30, 1);
const H = 3_600_000;
function game(o: Partial<GameState> = {}): GameState {
  const s = { ...newGameState(), cleared: 10, gold: 50000, gems: 1000, ...o };
  return { ...s, island: { ...syncIsland(normalizeIsland({ name: 'ทดสอบ' }, s, T0), s.cleared).island, pendingEvents: [] } };
}

describe('airship merchant', () => {
  it('goods are real items', () => {
    for (const g of [...MERCHANT_GOLD_GOODS, ...MERCHANT_GEM_GOODS]) expect(ITEMS[g.itemId]).withContext(g.itemId).toBeDefined();
  });

  it('4 gold + 2 gem offers, one on sale, same stock for a window, new stock every 8 h, gated by floor', () => {
    const a = merchantStock('x', 100, 10);
    expect(a.filter(o => o.currency === 'gold').length).toBe(4);
    expect(a.filter(o => o.currency === 'gems').length).toBe(2);
    expect(a.filter(o => o.sale).length).toBe(1);
    expect(new Set(a.map(o => o.itemId + o.currency)).size).toBe(6);
    expect(merchantStock('x', 100, 10)).toEqual(a);
    expect(merchantWindow(T0 + MERCHANT_WINDOW_HOURS * H)).toBe(merchantWindow(T0) + 1);
    const early = merchantStock('x', 100, 0);
    for (const o of early) expect([...MERCHANT_GOLD_GOODS, ...MERCHANT_GEM_GOODS].find(g => g.itemId === o.itemId && g.price === o.base)!.unlockFloor).toBe(0);
  });

  it('buying pays, gives the item once, and resets next window', () => {
    let s = game();
    const offers = merchantStock(merchantSeed(s), merchantWindow(T0), s.cleared);
    const g = offers.find(o => o.currency === 'gold')!, gem = offers.find(o => o.currency === 'gems')!;
    s = buyOffer(s, g.slot, T0)!;
    expect(s.gold).toBe(50000 - g.price);
    expect(boughtSlots(s, T0)).toEqual([g.slot]);
    expect(buyOffer(s, g.slot, T0)).toBeNull();
    s = buyOffer(s, gem.slot, T0)!;
    expect(s.gems).toBe(1000 - gem.price);
    expect(boughtSlots(s, T0 + MERCHANT_WINDOW_HOURS * H)).toEqual([]);
    expect(buyOffer(game({ gold: 0, gems: 0 }), g.slot, T0)).toBeNull();
  });

  it('"new stock" until the shop is opened in this window', () => {
    let s = game();
    expect(merchantNew(s, T0)).toBeTrue();
    s = markMerchantSeen(s, T0);
    expect(merchantNew(s, T0)).toBeFalse();
    expect(merchantNew(s, T0 + MERCHANT_WINDOW_HOURS * H)).toBeTrue();
    // kept on load
    expect(normalizeIsland(s.island, s, T0).merchant).toEqual(s.island!.merchant);
  });
});
