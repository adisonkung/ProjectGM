import type { Constellation, StarBuild, StarPage, StarPath } from '../models/constellation';
import type { OwnedHero } from '../models/hero';

export const STAR_POINTS = 6;
export const STAR_PATHS: readonly StarPath[] = ['orion', 'draco', 'scutum', 'cygnus'];
export const STAR_PAGES = ['A', 'B', 'C'] as const;
export const emptyBuild = (): StarBuild => ({ orion: 0, draco: 0, scutum: 0, cygnus: 0 });
export const spent = (build: StarBuild) => STAR_PATHS.reduce((sum, path) => sum + build[path], 0);

function validBuild(value: unknown): value is StarBuild {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
  const b = value as StarBuild;
  return STAR_PATHS.every(k => Number.isInteger(b[k]) && b[k] >= 0) && spent(b) <= STAR_POINTS;
}

const isPage = (n: unknown): n is StarPage => n === 0 || n === 1 || n === 2;

/** Rebuild only known keys. An invalid page is refunded without losing the other pages or the hero. */
export function readConstellation(raw?: unknown): Constellation {
  const data = raw as Partial<Constellation> | null;
  const read = (index: StarPage) => {
    const b = Array.isArray(data?.pages) && data.pages[index];
    if (!validBuild(b)) return emptyBuild();
    const { orion, draco, scutum, cygnus } = b;
    return { orion, draco, scutum, cygnus };
  };
  return { active: isPage(data?.active) ? data.active : 0, pages: [read(0), read(1), read(2)] };
}

export type ConstellationEdit =
  | { page: StarPage }
  | { path: StarPath; rank: number }
  | { reset: true }
  | { restore: StarBuild };

export function editConstellation(hero: OwnedHero, edit: ConstellationEdit): OwnedHero {
  const next = readConstellation(hero.constellation);
  if ('page' in edit) {
    if (!isPage(edit.page) || next.active === edit.page) return hero;
    next.active = edit.page;
  } else {
    const b = next.pages[next.active];
    if ('path' in edit && !STAR_PATHS.includes(edit.path)) return hero;
    const draft = 'reset' in edit ? emptyBuild() : 'restore' in edit ? edit.restore : { ...b, [edit.path]: edit.rank };
    if (!validBuild(draft) || STAR_PATHS.every(k => b[k] === draft[k])) return hero;
    for (const k of STAR_PATHS) b[k] = draft[k];
  }
  return { ...hero, constellation: next };
}

/** The first pair earns 2.8 of the six units of power. The remaining four add 0.8 each.
 * BREAK follows actual points and the engine's existing cap, never fractional weights. */
const strength = (rank: number) => (14 * Math.min(rank, 2) + 8 * Math.max(0, rank - 2)) / 10;

export function starBonuses(b: StarBuild) {
  return {
    basic: strength(b.orion) * .015,
    crit: strength(b.orion) * .005,
    skill: strength(b.draco) * .01,
    breakPower: Math.floor(b.draco / 2),
    guard: strength(b.scutum) * .0075,
    received: strength(b.scutum) * .01,
    support: strength(b.cygnus) * .0125,
    haste: strength(b.cygnus) * .005,
  };
}

export function constellationBonuses(hero: OwnedHero) {
  const data = hero.constellation;
  const b = data && isPage(data.active) ? data.pages?.[data.active] : undefined;
  return starBonuses(validBuild(b) ? b : emptyBuild());
}
