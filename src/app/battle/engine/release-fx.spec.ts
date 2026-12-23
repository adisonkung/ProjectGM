import { ENEMIES } from '../../core/data/enemies';
import { HEROES, HERO_BY_ID } from '../../core/data/heroes';
import { kitOf } from '../../core/data/hero-skills';
import { FX, fxFor, fxNames, SkillKind } from '../../core/data/sprites';
import { HeroTemplate, OwnedHero } from '../../core/models/hero';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine } from './battle-engine';

/**
 * The battle page shows an FX bound to a clip event for every `animEvent` that carries the skill `kind`. A single-shot
 * projectile clip has to author PROJECTILE_SPAWN itself. For a volley whose clip has one DAMAGE marker per shot the
 * engine already sends PROJECTILE_SPAWN per shot, so authoring it as well shows every release effect twice.
 */
describe('release effects of the shipped heroes', () => {
  const KINDS: SkillKind[] = ['skill', 'skill2', 'ult'];
  const isRelease = (name: string) => FX[name]?.event === 'PROJECTILE_SPAWN' || FX[name]?.event === 'DAMAGE';

  /** event-bound FX one real cast shows, picked by the battle page's rule */
  function shown(hero: HeroTemplate, kind: SkillKind): string[] {
    const owned: OwnedHero = { uid: 1, templateId: hero.id, level: 10, potential: 'B', breakthroughTier: 0 };
    const e = new BattleEngine({
      allies: [{ name: hero.name, cls: hero.cls, heroId: hero.id, heroUid: 1, sprite: hero.sprite, stats: heroStats(HERO_BY_ID[hero.id], owned), pos: { r: 1, c: 2 } }],
      stage: { floor: 1, mode: 'eliminate', timeLimit: 999, enemies: [{ enemy: 'forest_slime', r: 0, c: 1 }] }, enemyTemplates: ENEMIES, seed: 3,
    });
    e.step(0.05);
    e.drainEvents();
    const caster = e.units.find(u => u.heroId === hero.id)!;
    const foe = e.units.find(u => u.side !== 'ally')!;
    for (const u of [caster, foe]) u.hp = u.maxHp = 1e6;
    e.skills.use(caster, kind, kitOf(hero.id, hero.cls)[kind], foe);
    // nothing else may start while the cast under test plays
    caster.cd1 = caster.cd2 = 1e9;
    const out: string[] = [];
    for (let t = 0; t < 5; t += 0.05) {
      e.step(0.05);
      for (const ev of e.drainEvents()) {
        if (ev.type === 'animEvent' && ev.src === caster.id && ev.kind === kind) out.push(...fxFor(hero.sprite, kind, { on: 'event', event: ev.event, index: ev.index }));
      }
    }
    return out;
  }

  it('each one shows exactly once per cast', () => {
    const wrong: string[] = [];
    let checked = 0;
    for (const hero of HEROES) for (const kind of KINDS) {
      const bound = fxNames(hero.sprite, kind).filter(isRelease);
      if (!bound.length) continue;
      const seen = shown(hero, kind);
      for (const name of bound) {
        const times = seen.filter(n => n === name).length;
        checked++;
        if (times !== 1) wrong.push(`${hero.id} ${kind} ${name}: ${times}`);
      }
    }
    expect(checked).toBeGreaterThan(10);
    expect(wrong).toEqual([]);
  });
});
