import type { LaneBarrage } from '../../battle/engine/battle-engine';
import { land } from './regulus-attacks';
import { clamp, Context, ease, glow, mix, Point, portal, tau, weapon } from './regulus-fx';
import { CELL, ribbon, runway, strip, stripFrame } from './regulus-strips';

const FLIGHT = .58;
/** His gates close here and the great gate opens. */
const GATHER = .22, OPEN = .52;

/** The row the engine locked, exactly one lane high. It burns down behind the front of the weapons. */
function lane(g: Context, y: number, age: number, time: number, interval: number, opacity: number): void {
  const front = 16 - Math.max(0, time / interval + .5);
  for (let j = 0; j < 16; j++) {
    const lit = ease((age - (15 - j) * .022) / .30);
    const burnt = clamp((j + .5 - front) / 2.5);
    runway(g, j, y, age, opacity * lit * mix(1, .26, burnt));
  }
}

function impale(back: Context, front: Context, arms: HTMLImageElement, k: number, from: Point, p: Point, age: number): void {
  if (age < -FLIGHT) return;
  const dx = p.x - from.x, dy = p.y - from.y;
  // A quadratic arc leaves the shared gate. The final tangent always drives the tip down-left.
  const bend = dy * (.42 + .06 * k);
  const path = (f: number): Point => ({ x: from.x + dx * f * (2 - f) + 2 * bend * (1 - f) * f, y: from.y + dy * f * f });
  const slope = (f: number): Point => ({ x: dx * (1 - f) + bend * (1 - 2 * f), y: dy * f });
  const length = k === 1 ? 205 : 166;
  if (age >= 0) {
    const end = slope(1), steep = Math.hypot(end.x, end.y) || 1;
    land(back, front, arms, { name: 'stake', x: p.x, y: p.y, at: 0, flip: k % 2 === 1,
      arm: { k, dx: end.x / steep, dy: end.y / steep, length, hold: .55 } }, age);
    return;
  }
  const travel = clamp(1 + age / FLIGHT), q = travel ** 1.5, dir = slope(q);
  front.save();
  front.globalAlpha *= ease(travel * 6);
  ribbon(front, k % 2 ? 'rg14-trail-ruby' : 'rg14-trail-gold', path, Math.max(0, q - .40), q, 66, age + 10);
  weapon(front, arms, k, path(q), dir.x, dir.y, length * ease(travel * 2.4), 1);
  front.restore();
}

export function barrageLength({ interval, weapons }: LaneBarrage): number {
  return (weapons.length - 1) * interval + 1;
}

export function skyBarrage(
  g: Context, fg: Context, eclipse: HTMLImageElement, gate: HTMLImageElement, arms: HTMLImageElement,
  gates: number[][], pattern: LaneBarrage, age: number, duration: number, t: number, height: number, sky: number, phase: boolean,
): void {
  const { interval, weapons } = pattern;
  const time = age - duration;
  const last = (weapons.length - 1) * interval;
  const center = { x: 986, y: (sky + .53) * CELL };
  const floor = (sky + 2.91 + pattern.lane) * CELL;
  const closing = time - last - .16;
  const open = ease((age - OPEN) / .34) * (1 - ease(closing / .42));
  g.save();
  g.globalAlpha = ease(age / .6) * (1 - ease(closing / .7)) * .42;
  g.fillStyle = '#14041c';
  g.fillRect(0, 0, 1672, height);
  g.restore();
  lane(g, floor, age, time, interval, ease(age / .3) * (1 - ease((time - last) / .5)));

  // Every gate folds into a comet that is drawn to one point; afterwards they fly home.
  gates.forEach(([x, level, k], i) => {
    const home = { x, y: height * level }, late = i * .022;
    const out = age - .06 - late, back = closing - .10 - late;
    const near = (center.x - x) * .25, up = 90 + 26 * (i % 3);
    const path = (u: number): Point => ({ x: mix(home.x, center.x, u) + near * Math.sin(Math.PI * u), y: mix(home.y, center.y, u) - up * Math.sin(Math.PI * u) });
    const shut = 1 - ease(out / .16), again = ease((back - .34) / .22), size = Math.max(shut, again);
    if (size > .01) {
      portal(g, gate, x, home.y, 53 * size, t * (i % 2 ? -1 : 1) + i, 1 - size, phase);
      weapon(g, arms, k, { x: x - size * 30, y: home.y + size * 53 }, -.58, 1, 107 * size, 1 - size);
    }
    strip(g, 'rg14-muzzle', x, home.y, out - .08, { scale: .7 });
    strip(g, 'rg14-muzzle', x, home.y, back - .30, { scale: .6 });
    const flown = clamp((out - .12) / (GATHER + .12)), returned = clamp(back / .36);
    if (flown > 0 && flown < 1) {
      const u = flown ** 1.6;
      ribbon(g, 'rg14-trail-ruby', path, Math.max(0, u - .55), u, 62, age);
    }
    if (returned > 0 && returned < 1) {
      const u = 1 - (1 - returned) ** 1.6;
      ribbon(g, 'rg14-trail-ruby', q => path(1 - q), Math.max(0, u - .5), u, 50, age);
    }
  });

  if (open > 0) {
    const pulse = time >= -FLIGHT && time <= last ? (1 + Math.cos(tau * (time + FLIGHT) / interval)) / 2 : 0;
    const r = (187 + 6 * Math.sin(t * 5) + 4 * pulse) * open;
    // the mane of fire stands out from behind its rim
    strip(g, 'rg14-corona', center.x, center.y, age, { scale: r / 156, alpha: open, loop: true });
    // and between its points a second, golden one that turns the other way
    stripFrame(g, 'rg14-aureole', 0, center.x, center.y, { scale: r / 187 * 1.02, turn: -age * .30 });
    g.save();
    g.translate(center.x, center.y);
    g.rotate(age * .41);
    g.drawImage(eclipse, -r, -r, 2 * r, 2 * r);
    glow(g, 0, 0, r * (.34 + .42 * pulse), '#ff9234');
    g.restore();
  }
  strip(g, 'rg14-awaken-back', center.x, center.y, age - OPEN + .20, { scale: .74 });
  strip(fg, 'rg14-awaken-front', center.x, center.y, age - OPEN + .20, { scale: .74 });
  weapons.forEach((k, i) => impale(g, fg, arms, k, center, { x: (weapons.length - i - .5) * CELL, y: floor + 8 }, time - i * interval));
}
