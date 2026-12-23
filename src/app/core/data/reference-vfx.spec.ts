import { battleSpriteFiles } from '../../battle/render/battle-assets';
import { MONSTER_SKILLS } from './monsters';
import { animEvents, FX, fxAim, fxFor, fxLayers, fxNames, fxSpan, projectileOf, SHEETS } from './sprites';
import { SPRITE_ATLAS } from './sprite-atlas';

const ROWS: [string, 'skill' | 'skill2' | 'ult'][] = [['raven', 'skill2'], ['sylvara', 'skill2'], ['linxue', 'skill2'], ['sylas', 'ult'],
  ['tangxun', 'skill'], ['tangxun', 'skill2'], ['raven', 'ult'], ['yuezheng', 'skill2'], ['kael', 'skill'], ['kael', 'skill2']];

describe('reference-inspired skill effects (user 2026-12-22)', () => {
  it('every bound layer exists, is optimized and is preloaded with its owner', () => {
    for (const [hero, kind] of ROWS) {
      const sheet = `hero-${hero}.png`;
      const files = battleSpriteFiles([sheet]);
      const root = SHEETS[sheet].statusFx?.['root'];
      const names = [...fxNames(sheet, kind), ...[0, 1, 2].map(i => projectileOf(sheet, kind, i)).filter((n): n is string => !!n), ...[root?.start, root?.loop, root?.end].filter((n): n is string => !!n).flatMap(fxLayers)];
      for (const n of names) {
        expect(FX[n]).withContext(n).toBeDefined();
        expect(files).withContext(n).toContain(FX[n].file);
        expect(SPRITE_ATLAS[FX[n].file]).withContext(n).toBeDefined();
      }
    }
  });

  it('units stand between the paired depth layers', () => {
    for (const n of ['rv-s2-ring', 'lx-s2-cranes', 'lx-s2-heal', 'sy-ult-rings', 'sy-ult-break']) {
      expect([FX[`${n}-back`].layer, FX[`${n}-front`].layer]).withContext(n).toEqual(['under', undefined]);
    }
    for (const n of ['sy3-s2-vine-in', 'sy3-s2-vine-loop', 'sy3-s2-vine-out']) {
      expect(fxLayers(n)).toEqual([`${n}-back`, n]);
      expect([FX[`${n}-back`].layer, FX[n].layer]).withContext(n).toEqual(['under', undefined]);
    }
    expect(fxLayers('forge-core-blast')).toEqual(['forge-core-blast-fire', 'forge-core-blast']);
    expect([FX['forge-core-blast'].layer, FX['forge-core-blast-fire'].layer]).toEqual(['under', undefined]);
  });

  it('Raven: the ring reaches the target on the hit · Sylvara: the held knot takes over exactly when growth ends', () => {
    const t = (e: string) => animEvents('hero-raven.png', 'skill2').find(x => x.event === e)!.t * 1000;
    const start = t('ANTICIPATION_PEAK') + FX['rv-s2-ring-front'].delayMs!;
    expect(start).toBeLessThan(t('DAMAGE'));
    expect(start + FX['rv-s2-ring-front'].frames * FX['rv-s2-ring-front'].frameMs).toBeGreaterThan(t('DAMAGE'));
    const grow = FX['sy3-s2-vine-in'];
    expect(FX['sy3-s2-vine-loop'].delayMs).toBeCloseTo(grow.frames * grow.frameMs, 6);
  });

  it('Forge Core: the marks fill the cast up to the blast, whose detonation is on the damage', () => {
    const s = MONSTER_SKILLS['forge_core_detonation'];
    const call = FX[s.stagedFx!.charge], blast = FX[s.stagedFx!.main];
    expect(call.frames * call.frameMs).toBeCloseTo((s.castTime - s.stagedFx!.hitLead) * 1000, 6);
    expect(blast.frames * blast.frameMs).toBeCloseTo(s.stagedFx!.mainDuration * 1000, 6);
    expect([s.groundTargets!.markFx, s.groundTargets!.impactFx]).toEqual([s.stagedFx!.charge, s.stagedFx!.main]);
  });

  it('a shot effect turns to the lane of its target, mirrored when it faces left', () => {
    const at = (c: number, r: number) => fxAim('sy-ult-rings-front', 'hero-sylas.png', { r: 1, c: 5 }, { r, c });
    expect(at(9, 1).flip).toBeFalse();
    expect(Math.abs(at(9, 1).angle)).toBeLessThan(5);
    expect(at(9, 2).angle).toBeGreaterThan(15);
    expect(at(9, 0).angle).toBeLessThan(-8);
    expect(at(1, 2).flip).toBeTrue();
    expect(at(1, 2).angle).toBeCloseTo(-at(9, 2).angle, 6);
    expect(at(5, 1)).toEqual({ angle: 0, flip: false });
  });

  it('a tether with an anchor ends on that point of the caster; without one it still ends on the cell', () => {
    const plain = fxSpan('lu-s2-link', 'hero-lucien.png', { r: 1, c: 2 }, { r: 1, c: 6 }, false);
    expect(plain.angle).toBeCloseTo(180, 6);
    expect(plain.stretch).toBeCloseTo(2, 6);
    const wake = fxSpan('sy-ult-wake', 'hero-sylas.png', { r: 1, c: 2 }, { r: 1, c: 6 }, false);
    const len = wake.stretch * 4, a = wake.angle * Math.PI / 180;
    expect(6 + len * Math.cos(a)).toBeCloseTo(2.434, 6);
    expect(-0.08 + len * Math.sin(a)).toBeCloseTo(-0.315, 6);
    expect(fxFor('hero-sylas.png', 'ult', { on: 'impact' })[0]).toBe('sy-ult-wake');
  });

  describe('six more skills (user 2026-12-22)', () => {
    const t = (hero: string, kind: 'skill' | 'skill2' | 'ult', e: string, i = 0) =>
      animEvents(`hero-${hero}.png`, kind).filter(x => x.event === e)[i].t * 1000;
    const len = (n: string) => FX[n].frames * FX[n].frameMs;

    it('Raven: the shadow axe gathers at the apex and lands on the damage', () => {
      expect(t('raven', 'ult', 'FINAL_ANTICIPATION') + len('rv3-ult-axe')).toBeCloseTo(t('raven', 'ult', 'DAMAGE'), 0);
      expect([FX['rv3-ult-crater'].layer, FX['rv3-ult-quake'].layer]).toEqual(['under', undefined]);
    });

    it('Tang Xun: each chain holds until the third blade lands, thrown at the three release beats', () => {
      expect(animEvents('hero-tangxun.png', 'skill2').filter(e => e.event === 'DAMAGE').length).toBe(3);
      // the engine sends the three PROJECTILE_SPAWN itself, on those markers (release-fx.spec.ts)
      expect(animEvents('hero-tangxun.png', 'skill2').some(e => e.event === 'PROJECTILE_SPAWN')).toBeFalse();
      const last = t('tangxun', 'skill2', 'DAMAGE', 2);
      for (const [n, i] of [['tx3-s2-chain-a', 0], ['tx3-s2-bind-a-front', 0], ['tx3-s2-chain-b', 1], ['tx3-s2-bind-b-front', 1]] as const) {
        expect(Math.abs(t('tangxun', 'skill2', 'DAMAGE', i) + len(n) - last)).withContext(n).toBeLessThan(10);
      }
      expect(Math.abs(t('tangxun', 'skill', 'ANTICIPATION_PEAK') + len('tx3-s1-coil') - t('tangxun', 'skill', 'PROJECTILE_SPAWN'))).toBeLessThan(10);
    });

    it('Kael: the first cut burns until the second closes the cross · Yue Zheng: the tiger is out before the contact', () => {
      expect(Math.abs(t('kael', 'skill2', 'DAMAGE', 0) + len('kl3-s2-cut') - t('kael', 'skill2', 'DAMAGE', 1))).toBeLessThan(20);
      expect(t('yuezheng', 'skill2', 'VFX_SPAWN')).toBeLessThan(t('yuezheng', 'skill2', 'DAMAGE'));
      expect(FX['yz3-s2-tiger'].attach).toBeTrue();
    });
  });
});
