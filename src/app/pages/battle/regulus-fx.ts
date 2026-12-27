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
const ARM_HEIGHT = 360, PAD = 60;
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
  g.shadowBlur = charged ? 38 : 22;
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
  g.restore();
}
