import type { LaneBarrage } from '../../battle/engine/battle-engine';
import { Cut, Ink, wholeCut } from '../../battle/render/ink';

// Atlas columns 0 and 3 are swords pointing down. The lance and axe point up.
export const tipDirection = [1, -1, -1, 1] as const;
const edges = [0, 222, 442, 666.5, 887];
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
/** soft additive light */
export function glow(g: Ink, x: number, y: number, r: number, color: string, alpha = 1) {
  if (r > 0 && alpha > 0) g.stamp('glow', x, y, r, r, color, alpha);
}

/** The painted gate, and the same gate drowned in ruby once he is awake. */
const gateCuts = new WeakMap<HTMLImageElement, [Cut, Cut]>();
export function gateCut(image: HTMLImageElement, hot: boolean): Cut {
  let cuts = gateCuts.get(image);
  if (!cuts) {
    const canvas = document.createElement('canvas'), w = canvas.width = image.width, r = w / 2;
    canvas.height = image.height;
    const g = canvas.getContext('2d')!;
    g.drawImage(image, 0, 0);
    g.globalCompositeOperation = 'source-atop';
    const tint = g.createRadialGradient(r, r, 0, r, r, r);
    tint.addColorStop(0, '#ed002500');
    tint.addColorStop(0.66, '#fa003688');
    tint.addColorStop(1, '#f5001600');
    g.fillStyle = tint;
    g.fillRect(0, 0, w, canvas.height);
    gateCuts.set(image, cuts = [wholeCut(image), wholeCut(canvas)]);
  }
  return cuts[+hot];
}

export function portal(g: Ink, image: HTMLImageElement, x: number, y: number, r: number, t: number, charge: number, hot: boolean) {
  const color = hot ? '#ff233f' : '#ffae28';
  g.save();
  g.translate(x, y);
  glow(g, 0, 0, r * 1.4, color, 0.5 + charge);
  g.rotate(t * 0.24);
  g.picture(gateCut(image, hot), -r, -r, r * 2, r * 2);
  glow(g, 0, 0, r * 0.9, color, 0.25 + charge);
  for (let j = 0; j < 15; j++) {
    const a = j * 2.4 + t * (0.5 + (j % 3) * 0.16),
      v = (t * 0.6 + j * 0.618) % 1,
      d = r * (0.5 + v * 0.72);
    g.stamp('star', Math.cos(a) * d, Math.sin(a) * d, 2, 3 + charge * 6, '#fff1ac', Math.sin(v * Math.PI));
  }
  g.restore();
}

// Anchor at the business end so that contact, rather than the handle or pivot, lands on the actor.
// Bake the expensive silhouette blur for the four atlas columns at rest and when charged.
// Padding is outside the original bounds so the tip still lands exactly on its contact point.
const armStamps = new WeakMap<HTMLImageElement, Cut[]>();
const ARM_HEIGHT = 360, PAD = 60;
export function armStamp(image: HTMLImageElement, k: number, charged: boolean): Cut {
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
  return stamps[key] = wholeCut(canvas);
}

export function weapon(
  g: Ink,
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
  const w = stamp.w * scale;
  const y = tipDirection[k] > 0 ? -length : 0;
  g.picture(stamp, -w / 2, y - PAD * scale, w, stamp.h * scale);
  glow(g, 0, 0, 32, '#ffda79', shine);
  g.restore();
}
