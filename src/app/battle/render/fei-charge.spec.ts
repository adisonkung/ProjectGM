import { animEvents, animTiming, projectileOrigin, FX } from '../../core/data/sprites';
import { fxPlacement, projectilePlacement, projectilePath, fxLength, fxPoseAt } from './fx-clip';

describe('Fei Ultimate charge presentation', () => {
  const events = animEvents('hero-fei.png', 'ult');
  const start = events.find(e => e.event === 'CHARGE_START')!.t;
  const end = animTiming('hero-fei.png', 'ult').total;

  it('keeps both layers looping through the split release and the end of the skill, then fades', () => {
    for (const name of ['fe-ult-charge-back', 'fe-ult-charge']) {
      const d = FX[name];
      const play = d.frames * d.frameMs * (d.repeat ?? 1) / 1000;
      expect(start + (d.delayMs ?? 0) / 1000 + play).toBeCloseTo(end, 6);
      for (const shot of events.filter(e => e.event === 'DAMAGE')) {
        const pose = fxPoseAt(d, shot.t - start);
        expect(pose.visible && !pose.done).withContext(name).toBeTrue();
        expect(pose.alpha).toBe(d.opacity ?? 1);
      }
      expect(fxPoseAt(d, .4125).frame).toBe(fxPoseAt(d, 1.1625).frame);
      const fade = fxPoseAt(d, end - start + .2);
      expect(fade.alpha).toBeGreaterThan(0);
      expect(fade.alpha).toBeLessThan(d.opacity ?? 1);
      expect(fxPoseAt(d, fxLength(d) + .001).done).toBeTrue();
    }
  });
  it('all targets use the charged bow tip, including targets behind the locked facing', () => {
    const source = {x: 6, y: 3};
    for (const face of [-1, 1]) {
      const a = projectileOrigin('fe-ult-arrow-a', source, 1, face);
      const b = projectileOrigin('fe-ult-arrow-b', source, 13, face);
      expect(a).toEqual(b);
      const tip = fxPlacement(FX['fe-ult-tip-charge'], 100, source.x * 100, source.y * 100, face < 0, 0);
      const bolt = projectilePlacement(FX['fe-ult-arrow-a'], 100, a, {x:13,y:3}, 0);
      expect(bolt.x).toBeCloseTo(tip.x, 6); expect(bolt.y).toBeCloseTo(tip.y, 6);
    }
  });

  it('fans five visible paths from one bow tip and converges on the same target', () => {
    const from = {x: 3, y: 2}, to = {x: 10, y: 2};
    const middles = new Set<number>();
    for (const letter of 'abcde') {
      const d = FX[`fe-ult-arrow-${letter}`];
      const a = projectilePath(d, from, to, 0), b = projectilePath(d, from, to, 1);
      expect([a.x, a.y]).toEqual([from.x, from.y]);
      expect([b.x, b.y]).toEqual([to.x, to.y]);
      middles.add(projectilePath(d, from, to, .5).y);
    }
    expect(middles.size).toBe(5);
  });
});
