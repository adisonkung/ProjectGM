import { SPRITE_ATLAS } from '../../core/data/sprite-atlas';
import { FX } from '../../core/data/sprites';
import { SPRITE_TRIM } from '../../core/data/sprite-trim';
import { FEET, flightPath, rainShots } from './regulus-attacks';
import { barrageLength } from './regulus-barrage';
import { CELL, REGULUS_STRIPS, stripLength } from './regulus-strips';
import { REGULUS_SKILLS } from '../../core/data/regulus';

describe('Regulus attacks', () => {
  const targets = [{ x: 300, y: 500 }, { x: 640, y: 610 }, { x: 420, y: 400 }];

  it('sends one weapon to every hero at the moment of the hit, the others only later and beside them', () => {
    const shots = rainShots(targets, 8, 12.5);
    expect(shots.length).toBeGreaterThanOrEqual(18);
    targets.forEach((p, i) => expect(shots[i]).toEqual({ gate: i, to: { x: p.x, y: p.y + FEET }, offset: 0 }));
    for (const shot of shots.slice(targets.length)) {
      expect(shot.offset).toBeGreaterThan(0);
      expect(shot.offset).toBeLessThanOrEqual(.3);
      const near = Math.min(...targets.map(p => Math.abs(p.x - shot.to.x) + Math.abs(p.y + FEET - shot.to.y)));
      expect(near).toBeLessThan(135);
    }
    expect(rainShots(targets, 8, 12.5)).toEqual(shots);           // the flight and the impact ask for the same salvo
    expect(rainShots([], 8, 1)).toEqual([]);
  });

  it('ends every flight on its target, coming down', () => {
    for (const kind of ['blade', 'lance', 'rain'] as const) {
      const { path, slope } = flightPath(kind, { x: 1200, y: 90 }, targets[0]);
      expect(path(0)).toEqual({ x: 1200, y: 90 });
      expect(path(1).x).toBeCloseTo(300, 6);
      expect(path(1).y).toBeCloseTo(500, 6);
      expect(slope(1).y).toBeGreaterThan(0);
    }
  });

  it('has every strip packed, with the rectangles of its frames', () => {
    expect(REGULUS_STRIPS.length).toBe(23);
    for (const name of REGULUS_STRIPS) {
      expect(SPRITE_ATLAS[FX[name].file]).withContext(name).toBeDefined();
      expect(SPRITE_TRIM[FX[name].file].length).withContext(name).toBe(FX[name].frames * 8);
      if (name.endsWith('-front')) expect(FX[name].frames * FX[name].frameMs).withContext(name).toBeCloseTo(FX[name.replace('-front', '-back')].frames * FX[name.replace('-front', '-back')].frameMs, 3);
    }
    // the tile of the lane is two cells wide
    expect(FX['rg14-runway'].w / 2 * 1.045).toBeCloseTo(CELL, 1);
  });

  it('clears the barrage before he may act again', () => {
    const skill = REGULUS_SKILLS['imperial_barrage'];
    const end = barrageLength({ lane: 0, interval: skill.laneBarrage!.interval, weapons: Array.from({ length: 16 }, () => 0) });
    expect(end).toBeLessThanOrEqual(skill.recovery);
    expect(15 * skill.laneBarrage!.interval + stripLength('rg14-stake-back')).toBeLessThan(end + .1);
  });
});
