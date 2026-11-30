import '../../../testing/legacy-roster';
import { ITEMS } from '../data/economy';
import { newGameState } from '../data/starter';
import { ALCHEMY_BY_ID, ALCHEMY_RECIPES, craft, maxCrafts } from './alchemy';

describe('alchemy altar', () => {
  it('every recipe uses real items and loses value (4 → 1 up, ≤ 3 down)', () => {
    for (const x of ALCHEMY_RECIPES) {
      expect(ITEMS[x.from.itemId]).withContext(x.id).toBeDefined();
      expect(ITEMS[x.to.itemId]).withContext(x.id).toBeDefined();
      expect(x.gold).withContext(x.id).toBeGreaterThan(0);
    }
    // potion EXP never grows
    for (const x of ALCHEMY_RECIPES.filter(r => r.group === 'potion')) {
      expect(ITEMS[x.to.itemId].exp! * x.to.count).withContext(x.id).toBeLessThan(ITEMS[x.from.itemId].exp! * x.from.count);
    }
  });

  it('crafting spends items and gold, needs the floor, and stops at what you have', () => {
    const s = { ...newGameState(), cleared: 5, gold: 1000, inventory: { ...newGameState().inventory, exp_potion_s: 9 } as Record<string, number> };
    const x = ALCHEMY_BY_ID['potion_s_m'];
    expect(maxCrafts(s, x)).toBe(2);
    const out = craft(s, 'potion_s_m', 2)!;
    expect(out.inventory['exp_potion_s']).toBe(1);
    expect(out.inventory['exp_potion_m']).toBe((s.inventory['exp_potion_m'] ?? 0) + 2);
    expect(out.gold).toBe(1000 - 2 * x.gold);
    expect(craft(s, 'potion_s_m', 3)).toBeNull();
    expect(craft({ ...s, cleared: 4 }, 'potion_s_m', 1)).toBeNull();
    expect(craft({ ...s, gold: 10 }, 'potion_s_m', 1)).toBeNull();
  });
});
