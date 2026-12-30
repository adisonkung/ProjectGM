import { stripGrid, spriteUrl } from '../../core/data/sprite-files';
import { FX, FxDef, fxWidthCells } from '../../core/data/sprites';
import { fxPoseAt } from '../../battle/render/fx-clip';
import type { FlatStrip, Ink } from '../../battle/render/ink';
import { decodeTrim, packFrames, scaleBox } from '../../battle/render/sprite-pack';
import { clamp, Point } from './regulus-fx';

/** One cell of the board in the design space of his canvases. */
export const CELL = 104.5;

/** The painted strips of the Regulus fight (`rg14-*` in the effect table). His scene draws them, not the FX layer. */
export const REGULUS_STRIPS = Object.keys(FX).filter(name => name.startsWith('rg14-'));

// On the graphics card they are packed like every other strip (`PixiUnitLayer`). What follows, up to `keepStrips`,
// opens them for the 2D canvases of a device without WebGL.
const sheets = new Map<string, FlatStrip>();
export const flatStrip = (name: string): FlatStrip | undefined => sheets.get(name);
const loading = new Map<string, Promise<void>>();
let keepers = 0;

async function open(name: string): Promise<void> {
  const d = FX[name];
  const image = new Image();
  image.src = '/' + spriteUrl(d.file);
  await image.decode();
  const { SPRITE_TRIM } = await import('../../core/data/sprite-trim');
  if (!keepers) return;
  const grid = stripGrid(d.file, d.frames);
  const text = SPRITE_TRIM[d.file];
  const w = image.naturalWidth / grid.cols, h = image.naturalHeight / grid.rows; // a phone's copy has smaller frames
  const boxes = text ? decodeTrim(text).map(b => scaleBox(b, w / d.w, w, h)) : Array.from({ length: d.frames }, () => ({ x: 0, y: 0, w, h }));
  const packed = packFrames(boxes, 4096);
  // Only what can be seen stays in memory; the decoded strip is let go.
  const pages = packed.pages.map(p => Object.assign(document.createElement('canvas'), { width: p.w, height: p.h }));
  const inks = pages.map(p => p.getContext('2d')!);
  packed.at.forEach((q, i) => {
    if (!q) return;
    const b = boxes[i];
    inks[q.page].drawImage(image, (i % grid.cols) * w + b.x, Math.floor(i / grid.cols) * h + b.y, b.w, b.h, q.x, q.y, b.w, b.h);
  });
  sheets.set(name, { pages, boxes, at: packed.at, size: { w, h } });
}

/** Opens every strip; a strip that fails is simply not drawn. */
export function loadStrips(): Promise<unknown> {
  return Promise.all(REGULUS_STRIPS.map(name => {
    if (sheets.has(name)) return undefined;
    let job = loading.get(name);
    if (!job) loading.set(name, job = open(name).catch(() => undefined).finally(() => loading.delete(name)));
    return job;
  }));
}
/** A scene holds the strips while it lives. */
export function keepStrips(): () => void {
  keepers++;
  return () => { if (!--keepers) sheets.clear(); };
}

export const stripLength = (name: string): number => FX[name].frames * FX[name].frameMs / 1000;
/** drawn units per pixel of the strip */
const unit = (d: FxDef): number => fxWidthCells(d) * CELL / d.w;

export interface StripLook { scale?: number; alpha?: number; turn?: number; flip?: boolean; loop?: boolean }

/** One frame of a strip with its pivot at (x, y). */
export function stripFrame(g: Ink, name: string, frame: number, x: number, y: number, look: StripLook = {}): void {
  const alpha = clamp(look.alpha ?? 1);
  if (alpha <= .004) return;
  const d = FX[name], k = unit(d) * (look.scale ?? 1), [px, py] = d.pivot ?? [.5, .5];
  g.save();
  g.alpha *= alpha;
  g.translate(x, y);
  if (look.turn) g.rotate(look.turn);
  g.scale(look.flip ? -k : k, k);
  g.strip(name, frame, -px * d.w, -py * d.h, d.w, d.h);
  g.restore();
}

/** The strip `age` seconds after it began. */
export function strip(g: Ink, name: string, x: number, y: number, age: number, look: StripLook = {}): void {
  if (age < 0) return;
  const pose = fxPoseAt(FX[name], age, look.loop);
  if (pose.visible) stripFrame(g, name, pose.frame, x, y, look);
}

/** A strip that follows a gauge: 0 = first picture, 1 = last. Neighbours melt into each other, casts are longer than the strip. */
export function stripAt(g: Ink, name: string, x: number, y: number, progress: number, look: StripLook = {}): void {
  const last = FX[name].frames - 1, f = clamp(progress) * last, i = Math.floor(f);
  stripFrame(g, name, i, x, y, look);
  if (i < last) stripFrame(g, name, i + 1, x, y, { ...look, alpha: (look.alpha ?? 1) * (f - i) });
}

/** Lays the strip `name` (its point at the pivot, the tail to the left) along a path, from u0 (tail) to u1 (point). */
export function ribbon(g: Ink, name: string, path: (u: number) => Point, u0: number, u1: number, height: number, age: number, alpha = 1): void {
  if (u1 - u0 < 1e-3 || alpha <= .004) return;
  const d = FX[name], frame = fxPoseAt(d, age, true).frame;
  const tip = (d.pivot?.[0] ?? 1) * d.w, mid = d.pivot?.[1] ?? .5, slices = 14, wide = tip / slices;
  g.save();
  g.alpha *= clamp(alpha);
  let p = path(u0);
  for (let i = 0; i < slices; i++) {
    const q = path(u0 + (u1 - u0) * (i + 1) / slices);
    const length = Math.hypot(q.x - p.x, q.y - p.y);
    if (length >= .2) {
      // the last slice also carries the glow before the point
      const from = wide * i, to = i === slices - 1 ? d.w : wide * (i + 1);
      g.save();
      g.translate(p.x, p.y);
      g.rotate(Math.atan2(q.y - p.y, q.x - p.x));
      g.slice(name, frame, from / d.w, to / d.w, 0, -mid * height, (to - from) * length / wide + (i < slices - 1 ? .6 : 0), height);
      g.restore();
    }
    p = q;
  }
  g.restore();
}

/** Two cells of the condemned lane from one tile: the part that starts `from` cells into it, one cell wide. */
export function runway(g: Ink, column: number, y: number, age: number, alpha: number): void {
  if (alpha <= .004) return;
  const name = 'rg14-runway', d = FX[name], from = (column % 2) / 2, height = d.h * CELL * 2 / d.w;
  g.save();
  g.alpha *= clamp(alpha);
  g.slice(name, fxPoseAt(d, age, true).frame, from, from + .5, column * CELL, y - (d.pivot?.[1] ?? .5) * height, CELL + .4, height);
  g.restore();
}
