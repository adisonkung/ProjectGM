import { BUILDING_BY_ID, NAV_BY_ID, PLOT_BY_ID } from '../core/data/island-layout';
import { SKY_NODES, SKY_PLOTS } from '../core/data/sky-city';
import { HeroClass } from '../core/models/hero';

/**
 * Island heroes = only the heroes stationed in a building (user 2026-11-30: no roaming across the map — heroes used to
 * cross the sky and walk off the island). Each one has a work spot in front of its building and only potters about
 * a few steps around it: stand, take a short walk, come back. Pure TS (rng injected); same output shape as the old
 * roaming sims so the island page and both scenes draw it unchanged.
 */
export interface StationHeroInput { uid: number; templateId: string; cls: HeroClass; buildingId: string; slot: number }

export interface StationHero {
  heroId: number;
  templateId: string;
  cls: HeroClass;
  isMainHero: false;
  buildingId: string;
  currentPosition: { x: number; y: number };
  walking: boolean;
  facingLeft: boolean;
  currentState: 'BUILDING_IDLE' | 'WALKING';
  home: { x: number; y: number };
  target: { x: number; y: number } | null;
  /** how long the walk to `target` takes (ms) */
  walkMs: number;
  wait: number;
}

export interface StationSpots {
  /** where the hero of a building's slot stands (null = no spot → the hero is not drawn) */
  spot(buildingId: string, slot: number): { x: number; y: number } | null;
  /** how far a hero wanders from its spot (world px) */
  wander: { x: number; y: number };
  speed: number;
}

/** Sky City: hand-picked spots on open ground by each building (sky-city-layout.json `work`, checked against the art) */
export const CITY_SPOTS: StationSpots = {
  spot: (id, slot) => {
    const p = SKY_PLOTS[id];
    return p?.work[slot] ?? (p ? SKY_NODES[p.front] ?? null : null);
  },
  wander: { x: 16, y: 5 }, speed: 34,
};

/** work spots around a classic-island front node, per slot (side by side, the middle one a little behind) */
const SLOT_OFFSET = [{ x: -40, y: 5 }, { x: 0, y: -4 }, { x: 40, y: 6 }];
export const CLASSIC_SPOTS: StationSpots = {
  spot: (id, slot) => {
    const b = BUILDING_BY_ID[id];
    const plot = b && PLOT_BY_ID[b.plotId];
    const a = plot ? NAV_BY_ID[plot.walkInteractionPosition]?.pos : null;
    const o = SLOT_OFFSET[slot % SLOT_OFFSET.length];
    return a ? { x: a.x + o.x, y: a.y + o.y } : null;
  },
  wander: { x: 26, y: 8 }, speed: 44,
};

export class StationSim {
  readonly heroes: StationHero[];

  constructor(input: StationHeroInput[], private readonly spots: StationSpots, private readonly rng: () => number = Math.random) {
    this.heroes = input.flatMap((h, i) => {
      const home = spots.spot(h.buildingId, h.slot);
      if (!home) return [];
      return [{
        heroId: h.uid, templateId: h.templateId, cls: h.cls, isMainHero: false as const, buildingId: h.buildingId,
        currentPosition: { ...home }, home: { ...home }, target: null, walkMs: 0, walking: false, facingLeft: this.rng() < 0.5,
        currentState: 'BUILDING_IDLE' as const, wait: 1 + i * 0.6 + this.rng() * 3,
      }];
    });
  }

  /** kept for the island page (buildings that open later do not move anybody) */
  setUnlocked(_ids: Iterable<string>): void {}

  step(dt: number): void {
    const { wander, speed } = this.spots;
    for (const h of this.heroes) {
      if (!h.target) {
        h.walking = false;
        h.currentState = 'BUILDING_IDLE';
        h.wait -= dt;
        if (h.wait > 0) continue;
        // away from the spot → back home; at home → a short stroll (or turn round and keep standing)
        const away = Math.hypot(h.currentPosition.x - h.home.x, h.currentPosition.y - h.home.y) > 2;
        if (away) h.target = { ...h.home };
        else if (this.rng() < 0.7) h.target = { x: h.home.x + (this.rng() * 2 - 1) * wander.x, y: h.home.y + (this.rng() * 2 - 1) * wander.y };
        else { h.facingLeft = !h.facingLeft; h.wait = 2 + this.rng() * 3; }
        if (h.target) h.walkMs = Math.hypot(h.target.x - h.currentPosition.x, h.target.y - h.currentPosition.y) / speed * 1000;
        continue;
      }
      const dx = h.target.x - h.currentPosition.x, dy = h.target.y - h.currentPosition.y;
      const len = Math.hypot(dx, dy);
      const stepLen = speed * dt;
      h.walking = true;
      h.currentState = 'WALKING';
      if (Math.abs(dx) > 0.5) h.facingLeft = dx < 0;
      if (len <= stepLen) {
        h.currentPosition = { ...h.target };
        h.target = null;
        h.walking = false;
        h.currentState = 'BUILDING_IDLE';
        h.wait = 3 + this.rng() * 5;
      } else {
        h.currentPosition = { x: h.currentPosition.x + (dx / len) * stepLen, y: h.currentPosition.y + (dy / len) * stepLen };
      }
    }
  }
}
