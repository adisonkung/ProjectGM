import { newGameState } from '../data/starter';
import { POWER_PROFILES } from '../data/progression';
import { StarBuild } from '../models/constellation';
import { OwnedHero } from '../models/hero';
import { editConstellation, emptyBuild, readConstellation, spent, starBonuses, STAR_PATHS, STAR_POINTS } from './constellation';
import { applyProfile, combatModifiers } from './progression';
import { teamToUnits } from './team';

describe('Constellation', () => {
  const base: OwnedHero = { uid: 1, templateId: 'bailong', level: 1, potential: 'B' };

  it('supports all 84 full allocations, with six points shared across the four paths', () => {
    let count = 0;
    for (let orion = 0; orion <= 6; orion++) {
      for (let draco = 0; draco <= 6 - orion; draco++) {
        for (let scutum = 0; scutum <= 6 - orion - draco; scutum++) {
          const b = { orion, draco, scutum, cygnus: 6 - orion - draco - scutum };
          let hero = base;
          for (const path of STAR_PATHS) hero = editConstellation(hero, { path, rank: b[path] });
          expect(hero.constellation!.pages[0]).toEqual(b);
          expect(spent(b)).toBe(STAR_POINTS);
          expect(editConstellation(hero, { path: 'cygnus', rank: b.cygnus + 1 })).toBe(hero);
          count++;
        }
      }
    }
    expect(count).toBe(84);
  });

  it('rejects malformed ranks, unknown paths and over-budget restores without changing the last build', () => {
    const hero = editConstellation(base, { path: 'draco', rank: 4 });
    for (const rank of [-1, .5, NaN, Infinity, 3]) {
      expect(editConstellation(hero, { path: 'orion', rank })).toBe(hero);
    }
    expect(editConstellation(hero, { path: 'invalid' as 'orion', rank: 1 })).toBe(hero);
    expect(editConstellation(hero, { restore: { ...emptyBuild(), orion: 7 } })).toBe(hero);
    expect(hero.constellation!.pages[0].draco).toBe(4);
  });

  it('ignores empty and inactive pages and keeps the same gear, relic, stars and gauge', () => {
    const hero = applyProfile({ ...base, star: 6, artifact: {
      id: 8, level: 1, stars: 5, kind: 'thunder_eye', stat: 'hp', locked: true, rolls: 0,
    } }, POWER_PROFILES['F']);
    const before = combatModifiers(hero);
    const a = editConstellation(hero, { path: 'orion', rank: 6 });
    const b = editConstellation(a, { page: 1 });
    expect(combatModifiers(b)).toEqual(before);
    expect(combatModifiers(a).critChance - before.critChance).toBeCloseTo(.03);
    expect(combatModifiers(a).basicPower).toBeCloseTo(1.09);
    expect(combatModifiers(a).startGauge).toBe(before.startGauge);
    expect(a.gear).toBe(hero.gear);
    expect(a.artifact).toBe(hero.artifact);
    const team = newGameState().team.slice(0, 1);
    expect(teamToUnits(team, [a])[0].stats).toEqual(teamToUnits(team, [hero])[0].stats);
    const c = editConstellation(b, { path: 'scutum', rank: 6 });
    const reset = editConstellation(c, { reset: true });
    expect(combatModifiers(reset)).toEqual(before);
    expect(combatModifiers(editConstellation(reset, { page: 0 }))).toEqual(combatModifiers(a));
    expect(c.constellation!.pages[1].scutum).toBe(6);
  });

  it('gives meaningful early bonuses, preserves the highest ceiling for specialists, and never accelerates ultimates', () => {
    const mixed = { orion: 2, draco: 2, scutum: 1, cygnus: 1 };
    const mods = combatModifiers(editConstellation(base, { restore: mixed }));
    expect(mods.basicPower).toBeCloseTo(1.042);
    expect(mods.skillPower.ult).toBeCloseTo(1.028);
    expect(mods.breakBonus.skill).toBe(1);
    expect(mods.cooldown.ult).toBe(1);
    expect(mods.cooldown.skill).toBeCloseTo(.993);
    expect(mods.healing).toBeCloseTo(1.0175);
    expect(mods.shieldPower).toBeCloseTo(mods.healing);
    expect(mods.damageReduction).toBeCloseTo(.0105);
    expect(mods.healingReceived).toBeCloseTo(1.014);
    const full = (b: Partial<StarBuild>) => starBonuses({ ...emptyBuild(), ...b });
    expect(full({ draco: 6 }).breakPower).toBe(3);
    expect(full({ draco: 6 }).skill).toBeCloseTo(.06);
    expect(full({ cygnus: 6 }).support).toBeCloseTo(.075);
    expect(full({ scutum: 6 }).guard).toBeCloseTo(.045);
    expect(full({ orion: 2 }).basic).toBeGreaterThan(full({ orion: 6 }).basic / 3);
  });

  it('repairs only invalid pages, with independent blank pages for older heroes', () => {
    const selected = { ...emptyBuild(), draco: 3, orion: 3 };
    const v = readConstellation({ active: 1, pages: [null, selected, { ...selected, scutum: 1 }] });
    expect(v.pages).toEqual([emptyBuild(), selected, emptyBuild()]);
    expect(v.pages[0]).not.toBe(v.pages[2]);
    expect(v.active).toBe(1);
    expect(readConstellation({ active: 5, pages: [] })).toEqual(readConstellation());
  });
});
