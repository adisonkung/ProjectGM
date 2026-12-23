import type { LaneBarrage } from '../../battle/engine/battle-engine';

// Atlas columns 0 and 3 are swords pointing down. The lance and axe point up.
export const tipDirection = [1, -1, -1, 1] as const;
const edges = [0, 222, 442, 666.5, 887];
export type Context = CanvasRenderingContext2D;
export type Point = { x: number; y: number };
export type Volley = {
  kind: 'blade' | 'lance' | 'rain' | 'barrage';
  barrage?: LaneBarrage;
  start: number;
  duration: number;
  target?: number;
  hits?: number[];
};
export const tau = 2 * Math.PI;
export const clamp = (x: number) => Math.max(0, Math.min(1, x));
export function ease(v: number) {
  const x = clamp(v);
  return x * x * (3 - 2 * x);
}
export function tipAngle(k: number, dx: number, dy: number) {
  return Math.atan2(dy, dx) - (tipDirection[k] * Math.PI) / 2;
}
export function mix(a: number, b: number, f: number) {
  return a + (b - a) * f;
}
// One soft stamp per palette colour. The scene can have hundreds of motes in phase II.
const lights = new Map<string, HTMLCanvasElement>();
function lightStamp(color: string): HTMLCanvasElement {
  const cached = lights.get(color);
  if (cached) return cached;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 128;
  const g = canvas.getContext('2d')!;
  const radial = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  radial.addColorStop(0, color);
  radial.addColorStop(0.32, color + '77');
  radial.addColorStop(1, color + '00');
  g.fillStyle = radial;
  g.fillRect(0, 0, 128, 128);
  lights.set(color, canvas);
  return canvas;
}

export function glow(g: Context, x: number, y: number, r: number, color: string, alpha = 1) {
  if (r <= 0 || alpha <= 0) return;
  g.save();
  g.globalCompositeOperation = 'lighter';
  g.globalAlpha *= clamp(alpha);
  g.drawImage(lightStamp(color), x - r, y - r, 2 * r, 2 * r);
  g.restore();
}
export function star(g: Context, x: number, y: number, w: number, h: number) {
  g.beginPath();
  g.moveTo(x - w, y);
  g.quadraticCurveTo(x, y, x, y - h);
  g.quadraticCurveTo(x, y, x + w, y);
  g.quadraticCurveTo(x, y, x, y + h);
  g.quadraticCurveTo(x, y, x - w, y);
  g.fill();
}
export function burst(g: Context, x: number, y: number, life: number, r: number, color: string) {
  if (life < 0 || life >= 1) return;
  const u = 1 - (1 - life) ** 3;
  g.save();
  g.translate(x, y);
  g.globalCompositeOperation = 'lighter';
  g.globalAlpha = 1 - life;
  glow(g, 0, 0, r * 0.85, color);
  glow(g, 0, 0, r * 0.32, '#fff9c9', 1 - life);
  g.fillStyle = '#fff7b9';
  star(g, 0, 0, r * (1 - u), r * 0.68 * (1 - u));
  g.strokeStyle = color;
  g.lineWidth = 5 * (1 - life);
  g.beginPath();
  g.ellipse(0, 0, r * u, r * u * 0.48, 0, 0, tau);
  g.stroke();
  for (let j = 0; j < 24; j++) {
    const a = j * 2.4,
      dist = r * u * (0.6 + 0.48 * Math.sin(j * 7.8));
    g.save();
    g.rotate(a);
    g.fillStyle = j % 2 ? color : '#fff6d9';
    star(g, dist, 0, r * 0.16 * (1 - life) + 2, r * 0.019);
    g.restore();
  }
  g.restore();
}
export function portal(
  g: Context,
  image: HTMLImageElement,
  x: number,
  y: number,
  r: number,
  t: number,
  charge: number,
  hot: boolean,
) {
  const color = hot ? '#ff233f' : '#ffae28';
  g.save();
  g.translate(x, y);
  glow(g, 0, 0, r * 1.4, color, 0.5 + charge);
  g.rotate(t * 0.24);
  g.drawImage(image, -r, -r, r * 2, r * 2);
  if (hot) {
    g.globalCompositeOperation = 'source-atop';
    const tint = g.createRadialGradient(0, 0, 0, 0, 0, r);
    tint.addColorStop(0, '#ed002500');
    tint.addColorStop(0.66, '#fa003688');
    tint.addColorStop(1, '#f5001600');
    g.fillStyle = tint;
    g.fillRect(-r, -r, r * 2, r * 2);
  }
  g.globalCompositeOperation = 'lighter';
  glow(g, 0, 0, r * 0.9, color, 0.25 + charge);
  g.fillStyle = '#fff1ac';
  for (let j = 0; j < 15; j++) {
    const a = j * 2.4 + t * (0.5 + (j % 3) * 0.16),
      v = (t * 0.6 + j * 0.618) % 1,
      d = r * (0.5 + v * 0.72);
    g.globalAlpha = Math.sin(v * Math.PI);
    star(g, Math.cos(a) * d, Math.sin(a) * d, 2, 3 + charge * 6);
  }
  g.restore();
}

// Anchor at the business end so that contact, rather than the handle or pivot, lands on the actor.
// Bake the expensive silhouette blur for the four atlas columns at rest and when charged.
// Padding is outside the original bounds so the tip still lands exactly on its contact point.
const armStamps = new WeakMap<HTMLImageElement, HTMLCanvasElement[]>();
const ARM_HEIGHT = 224, PAD = 40;
function armStamp(image: HTMLImageElement, k: number, charged: boolean): HTMLCanvasElement {
  let stamps = armStamps.get(image);
  if (!stamps) armStamps.set(image, stamps = []);
  const key = k * 2 + Number(charged);
  if (stamps[key]) return stamps[key];
  const sw = edges[k + 1] - edges[k];
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(ARM_HEIGHT * sw / image.height) + PAD * 2;
  canvas.height = ARM_HEIGHT + PAD * 2;
  const g = canvas.getContext('2d')!;
  g.shadowBlur = charged ? 24 : 14;
  g.shadowColor = charged ? '#fff099' : '#fff8b9';
  g.drawImage(image, edges[k], 0, sw, image.height, PAD, PAD, canvas.width - PAD * 2, ARM_HEIGHT);
  stamps[key] = canvas;
  return canvas;
}

export function weapon(
  g: Context,
  image: HTMLImageElement,
  k: number,
  tip: Point,
  dx: number,
  dy: number,
  length: number,
  shine: number,
) {
  g.save();
  g.translate(tip.x, tip.y);
  g.rotate(tipAngle(k, dx, dy));
  const stamp = armStamp(image, k, shine > .4);
  const scale = length / ARM_HEIGHT;
  const w = stamp.width * scale;
  const y = tipDirection[k] > 0 ? -length : 0;
  g.drawImage(stamp, -w / 2, y - PAD * scale, w, stamp.height * scale);
  glow(g, 0, 0, 32, '#ffda79', shine);
  g.fillStyle = '#fffde1';
  star(g, 0, 0, 17 * shine, 5 * shine);
  g.restore();
}

export function warning(g: Context, p: Point, charge: number, all: boolean) {
  g.save();
  g.translate(p.x, p.y + 38);
  g.scale(1, 0.36);
  g.globalAlpha = ease(charge * 6);
  const color = all ? '#ff355e' : '#ffa124';
  glow(g, 0, 0, 78, color, 0.5 + charge * 0.5);
  g.strokeStyle = color;
  g.lineWidth = 4;
  g.beginPath();
  g.arc(0, 0, 53, 0, tau);
  g.stroke();
  g.strokeStyle = '#fff3ae';
  g.beginPath();
  g.arc(0, 0, 46, -Math.PI / 2, tau * charge - Math.PI / 2);
  g.stroke();
  g.rotate(charge * Math.PI);
  g.fillStyle = '#ffdd8c';
  for (let i = 0; i < 4; i++) {
    g.rotate(tau / 4);
    star(g, 56, 0, 16, 8);
  }
  g.restore();
}
export function launch(
  g: Context,
  image: HTMLImageElement,
  k: number,
  from: Point,
  to: Point,
  v: Volley,
  t: number,
  delay: number,
) {
  const lance = v.kind === 'lance',
    rain = v.kind === 'rain';
  const color = rain ? '#ff235c' : lance ? '#ff8c13' : '#ffc551';
  const remaining = v.start + v.duration - t,
    flight = (lance ? 0.62 : rain ? 0.83 : 0.52) - delay;
  if (remaining > flight || remaining < -0.46) return;
  const f = clamp(1 - remaining / flight);
  const dx = to.x - from.x,
    dy = to.y - from.y;
  // The salvo arcs high before descending. Orientation follows its instantaneous tangent.
  const bend = Math.min(Math.max(0, dy) * 0.22, rain ? Math.abs(dx) * 0.3 + 80 : lance ? 22 : 50);
  const path = (u: number) => ({ x: from.x + dx * u, y: from.y + dy * u - 4 * bend * u * (1 - u) });
  const blade = v.kind === 'blade';
  const u = f * f;
  // The tip starts at the resting weapon's forward edge, not at the centre of the portal.
  const offset = blade ? Math.min(.75, 51 / Math.max(1, Math.hypot(dx, dy))) : 0;
  const tip = path(mix(offset, 1, u));
  const length = blade ? mix(122, 157, ease(f))
    : Math.min(lance ? 278 : 163, Math.hypot(tip.x - from.x, tip.y - from.y) + 12);
  g.save();
  g.globalAlpha = (blade ? 1 : ease(f * 6)) * ease(1 + remaining / (blade ? .14 : .2));
  const tail = path(Math.max(0, u - 0.52));
  const grad = g.createLinearGradient(tail.x, tail.y, tip.x, tip.y);
  grad.addColorStop(0, color + '00');
  grad.addColorStop(0.65, color + 'aa');
  grad.addColorStop(1, '#fffbd6');
  g.save();
  g.globalCompositeOperation = 'lighter';
  g.lineCap = 'round';
  g.strokeStyle = grad;
  for (let j = 0; j < 3; j++) {
    g.lineWidth = (lance ? 38 : 23) / (1 + j * 2);
    g.globalAlpha *= j === 0 ? 0.5 : 1;
    g.beginPath();
    for (let i = 0; i <= 14; i++) {
      const p = path(Math.max(0, u - (1 - i / 14) * 0.52));
      g.lineTo(p.x, p.y);
    }
    g.stroke();
  }
  g.restore();
  const angle = mix(offset, 1, u);
  weapon(g, image, k, tip, dx, dy + 4 * bend * (2 * angle - 1), length, 1);
  g.restore();
  burst(g, to.x, to.y, -remaining / 0.46, lance ? 168 : rain ? 122 : 87, color);
}

// Compress the hit into a little rift and reconstitute the weapon inside its home portal.
export function recall(g: Context, fg: Context, arms: HTMLImageElement, k: number, home: Point, hit: Point, age: number) {
  const opening = ease((age - .08) / .33);
  const pulse = Math.sin(Math.PI * opening);
  for (const [ctx, p, scale] of [[fg, hit, 1 - opening], [g, home, opening]] as const) {
    ctx.save();
    ctx.translate(p.x, p.y);
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = pulse;
    glow(ctx, 0, 0, 92, '#ffa045');
    ctx.scale(1, .42);
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#fff3bb';
    ctx.beginPath();
    ctx.arc(0, 0, scale * 72, 0, tau);
    ctx.stroke();
    ctx.fillStyle = '#fff5db';
    star(ctx, 0, 0, 108, 45);
    ctx.restore();
  }
  if (opening <= 0) return;
  g.save();
  g.globalAlpha = opening;
  weapon(g, arms, k, { x: home.x - 30 * opening, y: home.y + 53 * opening }, -.58, 1, 107 * opening, pulse);
  g.restore();
}

// Lance contracts to a white-hot point. Rain leaves a crimson crown above each marked hero.
export function surge(g: Context, targets: Point[], pct: number, t: number, rain: boolean, age: number) {
  const color = rain ? '#fe1756' : '#ffb92e';
  const fade = ease(pct * 5) * (1 - ease(age / .45));
  for (const p of targets) {
    g.save();
    g.translate(p.x, p.y + 36);
    g.globalAlpha = fade;
    g.globalCompositeOperation = 'lighter';
    const radius = 88 - pct * 40;
    const height = age < 0 ? 120 * pct : 160 + 150 * ease(age / .35);
    const grad = g.createLinearGradient(0, -height, 0, 0);
    grad.addColorStop(0, color + '00');
    grad.addColorStop(1, color + (age >= 0 ? 'cf' : '55'));
    g.fillStyle = grad;
    g.beginPath();
    g.moveTo(-radius, 0);
    g.lineTo(-radius * .58, -height);
    g.lineTo(radius * .58, -height);
    g.lineTo(radius, 0);
    g.fill();
    g.fillStyle = rain ? '#ff709a' : '#ffe39c';
    for (let j = 0; j < 14; j++) {
      const a = j * 2.4 + t * 2;
      const q = (j * .618 + t * .9) % 1;
      const y = age < 0 ? -q * 156 : -height * q;
      star(g, Math.cos(a) * radius, y, age < 0 ? 2 : 5, age < 0 ? 6 : 42);
    }
    if (age < 0) {
      g.translate(0, -158);
      glow(g, 0, 0, 52, color, .8);
      for (let i = -1; i <= 1; i++) {
        g.save();
        g.translate(i * 17, -Math.abs(i) * 10);
        g.rotate(i * .38);
        star(g, 0, 0, i === 0 ? 12 : 6, (rain ? 23 : 30) + 4 * Math.cos(t * 8));
        g.restore();
      }
    }
    g.restore();
  }
}
