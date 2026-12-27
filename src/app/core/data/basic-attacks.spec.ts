import { SHIPPED_HERO_IDS } from '../../../testing/legacy-roster';
import { HERO_BY_ID } from './heroes';
import { FX, SHEETS, animTiming } from './sprites';

/** Every hero's basic attack has its own light: a stroke on the way of the weapon, or a flash, a shot and a hit. */
describe('basic attack effects', () => {
  const end = (n: string) => (FX[n].delayMs ?? 0) + FX[n].frames * FX[n].frameMs;

  for (const hero of SHIPPED_HERO_IDS.map(id => HERO_BY_ID[id])) {
    const sheet = SHEETS[hero.sprite!], hit = animTiming(hero.sprite, 'attack').hit * 1000;

    it(`${hero.id}: starts with the clip, plays across the moment of the hit and is soon over`, () => {
      expect(sheet.attackFx?.length).toBeGreaterThan(0);
      for (const name of sheet.attackFx!) {
        const fx = FX[name];
        expect(fx).withContext(name).toBeDefined();
        expect([fx.at, fx.orient, fx.attach]).withContext(name).toEqual(['self', 'flip', true]);
        expect(fx.delayMs!).withContext(name).toBeLessThan(hit);
        expect(end(name)).withContext(name).toBeGreaterThan(hit + 60);
        expect(end(name)).withContext(name).toBeLessThan(hit + 450);
      }
    });

    const shot = sheet.projectile?.attack;
    if (shot) it(`${hero.id}: the shot leaves where the flash is and leaves something at the target`, () => {
      const fx = FX[shot as string], flash = FX[sheet.attackFx![0]], burst = FX[fx.hitFx!];
      expect(fx.angle0).toBe(0);
      expect(fx.muzzle![0]).toBeCloseTo(flash.dx!, 1);
      expect(Math.abs(fx.muzzle![1] - flash.dy!)).toBeLessThan(8.1);          // shots fly at 42 % of the cell, effects sit at 50 %
      expect(burst.at).toBe('target');
      expect(burst.frames * burst.frameMs).toBeLessThan(450);
    });
  }
});
