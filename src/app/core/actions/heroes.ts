import type { GameState } from '../models/game-state';
import type { OwnedHero } from '../models/hero';
import { TRAINING_SLOTS } from '../data/economy';
import { SKILL_SLOTS } from '../data/skill-ranks';
import { ConstellationEdit, editConstellation, STAR_PATHS, STAR_POINTS } from '../rules/constellation';
import { breakthrough, BreakthroughFail, useAllPotionsToCap, useExpPotion } from '../rules/leveling';
import { convertTomes, upgradeSkill } from '../rules/skill-ranks';
import { starUp } from '../rules/stars';
import { action, count, done, oneOf, Read, shape, text, uid, Unreadable, whole } from './action';

const heroOf = (s: GameState, id: number): OwnedHero | undefined => s.heroes.find(h => h.uid === id);
const swap = (s: GameState, next: OwnedHero): GameState => ({ ...s, heroes: s.heroes.map(h => (h.uid === next.uid ? next : h)) });

const points = whole(0, STAR_POINTS), page = oneOf(0, 1, 2);
const edit: Read<ConstellationEdit> = raw => {
  const e = (raw ?? {}) as Record<string, unknown>;
  if ('page' in e) return { page: page(e['page']) };
  if ('path' in e) return { path: oneOf(...STAR_PATHS)(e['path']), rank: points(e['rank']) };
  if ('restore' in e) return { restore: shape({ orion: points, draco: points, scutum: points, cygnus: points })(e['restore']) };
  if (e['reset'] === true) return { reset: true };
  throw new Unreadable();
};

/** free edits: no mission, no material */
export const editStars = action('hero.stars', shape({ uid, edit }), (s, a) => {
  const h = heroOf(s, a.uid), next = h && editConstellation(h, a.edit);
  return done(s, next && next !== h ? swap(s, next) : null);
});

export const raiseStar = action('hero.star', shape({ uid }), (s, a, at) => {
  const next = starUp(s, a.uid);
  return done(s, next && count(next, 'HERO_GROWTH', at));
});

/** `count` 0 = just enough to reach the cap. Answers how many were used */
export const drink = action('hero.potion', shape({ uid, item: text(), count: whole(0, 1_000_000) }), (s, a, at) => {
  const h = heroOf(s, a.uid), r = h && useExpPotion(h, s.inventory, a.item, a.count || 'max');
  return r?.used ? [count({ ...swap(s, r.hero), inventory: r.inventory }, 'POTION', at, r.used), r.used] : [s, 0];
});

export const drinkToCap = action('hero.potions', shape({ uid }), (s, a, at) => {
  const h = heroOf(s, a.uid);
  if (!h) return [s, 0];
  const r = useAllPotionsToCap(h, s.inventory);
  const used = Object.entries(s.inventory).reduce((sum, [id, n]) => sum + Math.max(0, n - (r.inventory[id] ?? 0)), 0);
  return used ? [count({ ...swap(s, r.hero), inventory: r.inventory }, 'POTION', at, used), used] : [s, 0];
});

/** null = done */
export const breakLimit = action('hero.breakthrough', shape({ uid }), (s, a, at): readonly [GameState, BreakthroughFail | null] => {
  const h = heroOf(s, a.uid), r = h ? breakthrough(h, s.inventory) : { error: 'MAX' as const };
  return 'error' in r ? [s, r.error] : [count({ ...swap(s, r.hero), inventory: r.inventory }, 'HERO_GROWTH', at), null];
});

export const trainingSlot = action('hero.training', shape({ uid }), (s, a) => {
  const on = s.trainingSlots.includes(a.uid);
  if (!heroOf(s, a.uid) || (!on && s.trainingSlots.length >= TRAINING_SLOTS.count)) return [s, false];
  return [{ ...s, trainingSlots: on ? s.trainingSlots.filter(x => x !== a.uid) : [...s.trainingSlots, a.uid] }, true];
});

/** null = done */
export const raiseSkill = action('hero.skill', shape({ uid, slot: oneOf(...SKILL_SLOTS) }), (s, a, at) => {
  const r = upgradeSkill(s, a.uid, a.slot);
  return 'error' in r ? [s, r.error] as const : [count(r.state, 'SKILL_UP', at), null] as const;
});

export const joinTomes = action('tomes.convert', shape({ from: text() }), (s, a) => {
  const r = convertTomes(s, a.from);
  return done(s, 'error' in r ? null : r.state);
});
