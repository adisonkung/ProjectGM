import { clamp, Context, ease, glow, mix, Point, Volley, weapon } from './regulus-fx';
import { ribbon, strip, stripAt, stripLength } from './regulus-strips';

/** From the middle of a hero down to the floor he stands on. */
export const FEET = 40;

/** Something of his that came down: the impact, and the weapon that stays in it for a moment. */
export interface Landing {
  name: 'lance-fall' | 'doom-fall' | 'cut' | 'stake';
  x: number;
  /** the floor */
  y: number;
  at: number;
  scale?: number;
  flip?: boolean;
  arm?: { k: number; dx: number; dy: number; length: number; hold: number };
}

/** One weapon on its way: `offset` seconds after the hit of the volley, beside its target by (dx, dy). */
export interface Shot { gate: number; to: Point; offset: number }

const noise = (i: number, seed: number): number => {
  const v = Math.sin(i * 127.1 + seed * 311.7) * 43758.5453;
  return v - Math.floor(v);
};

/** The Treasury Rain empties the vault: one weapon for each of them, the others into the floor round their feet. */
export function rainShots(targets: Point[], gates: number, seed: number): Shot[] {
  if (!targets.length) return [];
  const count = Math.max(targets.length * 4, 18);
  return Array.from({ length: count }, (_, i) => {
    const p = targets[i % targets.length], own = i < targets.length;
    const side = noise(i, seed) < .5 ? -1 : 1;
    return {
      gate: i % gates,
      to: own ? { x: p.x, y: p.y + FEET }
        : { x: p.x + side * mix(38, 104, noise(i + .3, seed)), y: p.y + FEET + mix(-24, 26, noise(i + .7, seed)) },
      offset: own ? 0 : mix(.02, .30, noise(i + .5, seed)),
    };
  });
}

/** The seal of a sentence under the feet of the condemned: its swords fill one after the other with the cast. */
export function sentence(back: Context, front: Context, p: Point, progress: number, rain: boolean, alpha: number): void {
  const name = rain ? 'rg14-doom' : 'rg14-verdict';
  stripAt(back, name + '-back', p.x, p.y + FEET, progress, { alpha });
  stripAt(front, name + '-front', p.x, p.y + FEET, progress, { alpha });
}

const FLIGHT = { blade: .52, lance: .62, rain: .83, barrage: .58 } as const;
const TRAIL = { blade: 58, lance: 148, rain: 60, barrage: 64 } as const;

/** Curved way of a weapon out of its gate. */
export function flightPath(kind: Volley['kind'], from: Point, to: Point): { path: (u: number) => Point; slope: (u: number) => Point } {
  const dx = to.x - from.x, dy = to.y - from.y;
  // the salvo arcs high before it comes down
  const bend = Math.min(Math.max(0, dy) * .22, kind === 'rain' ? Math.abs(dx) * .3 + 80 : kind === 'lance' ? 22 : 50);
  return {
    path: u => ({ x: from.x + dx * u, y: from.y + dy * u - 4 * bend * u * (1 - u) }),
    slope: u => ({ x: dx, y: dy + 4 * bend * (2 * u - 1) }),
  };
}

/** A weapon in the air, fire streaming off it; true once it has landed. */
export function launch(g: Context, arms: HTMLImageElement, k: number, from: Point, shot: Shot, v: Volley, t: number): boolean {
  const remaining = v.start + v.duration + shot.offset - t;
  const flight = FLIGHT[v.kind] - (v.kind === 'rain' ? (shot.gate % 8) * .03 : 0);
  if (remaining > flight) return false;
  if (remaining <= 0) return true;
  const f = clamp(1 - remaining / flight), blade = v.kind === 'blade', lance = v.kind === 'lance';
  const { path, slope } = flightPath(v.kind, from, shot.to);
  // the point starts where it rests in the gate, not in the middle of it
  const start = blade ? Math.min(.75, 51 / Math.max(1, Math.hypot(shot.to.x - from.x, shot.to.y - from.y))) : 0;
  const u = mix(start, 1, f * f);
  const tip = path(u), dir = slope(u);
  const away = Math.hypot(tip.x - from.x, tip.y - from.y) + 12;
  const length = blade ? mix(122, 157, ease(f)) : Math.min(armLength(v.kind), away);
  g.save();
  g.globalAlpha *= blade ? 1 : ease(f * 6);
  ribbon(g, v.kind === 'rain' ? 'rg14-trail-ruby' : 'rg14-trail-gold', path, Math.max(0, u - (lance ? .62 : .46)), u, TRAIL[v.kind] * (.5 + .5 * f), t, ease(f * 5));
  weapon(g, arms, k, tip, dir.x, dir.y, length, 1);
  g.restore();
  return false;
}
export const armLength = (kind: Volley['kind']): number => kind === 'lance' ? 372 : 163;

/** The impact, with the weapon standing in the broken marble until it falls to gold dust. */
export function land(back: Context, front: Context, arms: HTMLImageElement, l: Landing, t: number): boolean {
  const age = t - l.at;
  if (age < 0) return true;
  const look = { scale: l.scale, flip: l.flip };
  strip(back, `rg14-${l.name}-back`, l.x, l.y, age, look);
  if (l.arm) plant(front, arms, l.arm, l.x, l.y, age);
  strip(front, `rg14-${l.name}-front`, l.x, l.y, age, look);
  return age < Math.max(stripLength(`rg14-${l.name}-back`), l.arm ? l.arm.hold + DUST : 0);
}

const DUST = .5;
export function plant(g: Context, arms: HTMLImageElement, arm: NonNullable<Landing['arm']>, x: number, y: number, age: number): void {
  const going = clamp((age - arm.hold) / DUST);
  if (going >= 1) return;
  const len = Math.hypot(arm.dx, arm.dy) || 1, ux = arm.dx / len, uy = arm.dy / len;
  const shiver = Math.sin(age * 58) * Math.exp(-age * 13) * .045;
  const deep = arm.length * .13 * ease(age / .05);
  g.save();
  g.beginPath();
  g.rect(-200, -900, 2100, y + 903);
  g.clip();                                       // the point is in the floor
  g.save();
  g.globalAlpha *= 1 - ease(going * 1.5);
  g.translate(x, y);
  g.rotate(shiver);
  weapon(g, arms, arm.k, { x: ux * deep, y: uy * deep }, ux, uy, arm.length, Math.max(0, 1 - age / .22));
  g.restore();
  if (going > 0) {
    for (let i = 0; i < 16; i++) {
      const s = noise(i, arm.length), q = clamp(going * 1.5 - s * .5), along = (.12 + .8 * noise(i, 3)) * arm.length;
      if (q <= 0 || q >= 1) continue;
      glow(g, x - ux * along + Math.sin(i * 2.4) * 9 - 14 * q, y - uy * along - (18 + 46 * s) * q, 3.5 + 5 * s, i % 3 ? '#ffb43c' : '#fff0b8', Math.sin(Math.PI * q));
    }
  }
  g.restore();
}

/** His blade closes to a slit of light and opens again in the gate it came from. */
export function recall(g: Context, fg: Context, arms: HTMLImageElement, k: number, home: Point, hit: Point, age: number): void {
  const opening = ease((age - .08) / .33);
  strip(g, 'rg14-muzzle', home.x, home.y, age - .16, { scale: .62 });
  if (opening < .9) {
    fg.save();
    fg.globalAlpha *= 1 - opening;
    weapon(fg, arms, k, hit, -.72, .7, 157 * (1 - .55 * opening), 1 - opening);
    fg.restore();
  }
  if (opening <= 0) return;
  g.save();
  g.globalAlpha *= opening;
  weapon(g, arms, k, { x: home.x - 30 * opening, y: home.y + 53 * opening }, -.58, 1, 107 * opening, Math.sin(Math.PI * opening));
  g.restore();
}
