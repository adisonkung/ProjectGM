import { ENEMIES } from '../../core/data/enemies';
import { HEROES, HERO_BY_ID } from '../../core/data/heroes';
import { kitOf } from '../../core/data/hero-skills';
import { animOf, SHEETS, SkillKind } from '../../core/data/sprites';
import { HeroTemplate, OwnedHero } from '../../core/models/hero';
import { SemanticEvent } from '../../core/models/monster';
import { heroStats } from '../../core/rules/stats';
import { BattleEngine } from './battle-engine';

/**
 * `AnimDef.eventFeel` is played by the battle page for clip events that carry the skill `kind`. The engine never sends a
 * DAMAGE clip event for a projectile skill (the bolt's launch is PROJECTILE_SPAWN), so a feel bound to it stays silent.
 */
describe('clip feel (eventFeel) of the shipped heroes', () => {
  const KINDS: SkillKind[] = ['skill', 'skill2', 'ult'];

  /** semantic events with the skill `kind` that one real cast sends */
  function castEvents(hero: HeroTemplate, kind: SkillKind): SemanticEvent[] {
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
    const out: SemanticEvent[] = [];
    for (let t = 0; t < 5; t += 0.05) {
      e.step(0.05);
      for (const ev of e.drainEvents()) if (ev.type === 'animEvent' && ev.src === caster.id && ev.kind === kind) out.push(ev.event);
    }
    return out;
  }

  it('every bound event really fires in a cast, as often as the clip authors it', () => {
    const wrong: string[] = [];
    let checked = 0;
    for (const hero of HEROES) for (const kind of KINDS) {
      if (!hero.sprite || !SHEETS[hero.sprite]) continue;
      const clip = animOf(hero.sprite, kind);
      const bound = Object.keys(clip?.eventFeel ?? {}) as SemanticEvent[];
      if (!bound.length) continue;
      const sent = castEvents(hero, kind);
      for (const event of bound) {
        const authored = [clip!.events?.[event] ?? []].flat().length;
        const fired = sent.filter(x => x === event).length;
        checked++;
        if (!fired || fired !== authored) wrong.push(`${hero.id} ${kind} ${event}: authored ${authored}, fired ${fired}`);
      }
    }
    expect(checked).toBeGreaterThan(5);
    expect(wrong).toEqual([]);
  });
});
