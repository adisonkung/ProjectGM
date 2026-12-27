import { stripGrid, spriteUrl } from '../../core/data/sprite-files';
import { FX, FxDef, fxWidthCells } from '../../core/data/sprites';
import { fxPoseAt } from '../../battle/render/fx-clip';
import { Box, decodeTrim, packFrames } from '../../battle/render/sprite-pack';
import { clamp, Context, Point } from './regulus-fx';

/** One cell of the board in the design space of his canvases. */
export const CELL = 104.5;

/** The painted strips of the Regulus fight (`rg14-*` in the effect table). His scene draws them, not the FX layer. */
export const REGULUS_STRIPS = Object.keys(FX).filter(name => name.startsWith('rg14-'));

interface Sheet { pages: HTMLCanvasElement[]; boxes: Box[]; at: ({ page: number; x: number; y: number } | null)[] }
const sheets = new Map<string, Sheet>();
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
  const boxes = text ? decodeTrim(text) : Array.from({ length: d.frames }, () => ({ x: 0, y: 0, w: d.w, h: d.h }));
  const packed = packFrames(boxes, 4096);
  // Only what can be seen stays in memory; the decoded strip is let go.
  const pages = packed.pages.map(p => Object.assign(document.createElement('canvas'), { width: p.w, height: p.h }));
  const inks = pages.map(p => p.getContext('2d')!);
  packed.at.forEach((q, i) => {
    if (!q) return;
    const b = boxes[i];
    inks[q.page].drawImage(image, (i % grid.cols) * d.w + b.x, Math.floor(i / grid.cols) * d.h + b.y, b.w, b.h, q.x, q.y, b.w, b.h);
  });
  sheets.set(name, { pages, boxes, at: packed.at });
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
export function stripFrame(g: Context, name: string, frame: number, x: number, y: number, look: StripLook = {}): void {
  const sheet = sheets.get(name), alpha = clamp(look.alpha ?? 1);
  const at = sheet?.at[frame];
  if (!sheet || !at || alpha <= .004) return;
  const d = FX[name], b = sheet.boxes[frame], k = unit(d) * (look.scale ?? 1), [px, py] = d.pivot ?? [.5, .5];
  g.save();
  g.globalAlpha *= alpha;
  g.translate(x, y);
  if (look.turn) g.rotate(look.turn);
  g.scale(look.flip ? -k : k, k);
  g.drawImage(sheet.pages[at.page], at.x, at.y, b.w, b.h, b.x - px * d.w, b.y - py * d.h, b.w, b.h);
  g.restore();
}

/** The strip `age` seconds after it began. */
export function strip(g: Context, name: string, x: number, y: number, age: number, look: StripLook = {}): void {
  if (age < 0) return;
  const pose = fxPoseAt(FX[name], age, look.loop);
  if (pose.visible) stripFrame(g, name, pose.frame, x, y, look);
}

/** A strip that follows a gauge: 0 = first picture, 1 = last. Neighbours melt into each other, casts are longer than the strip. */
export function stripAt(g: Context, name: string, x: number, y: number, progress: number, look: StripLook = {}): void {
  const last = FX[name].frames - 1, f = clamp(progress) * last, i = Math.floor(f);
  stripFrame(g, name, i, x, y, look);
  if (i < last) stripFrame(g, name, i + 1, x, y, { ...look, alpha: (look.alpha ?? 1) * (f - i) });
}

/** Lays the strip `name` (its point at the pivot, the tail to the left) along a path, from u0 (tail) to u1 (point). */
export function ribbon(g: Context, name: string, path: (u: number) => Point, u0: number, u1: number, height: number, age: number, alpha = 1): void {
  const sheet = sheets.get(name);
  if (!sheet || u1 - u0 < 1e-3 || alpha <= .004) return;
  const d = FX[name], frame = fxPoseAt(d, age, true).frame, at = sheet.at[frame], b = sheet.boxes[frame];
  if (!at) return;
  const tip = (d.pivot?.[0] ?? 1) * d.w, mid = (d.pivot?.[1] ?? .5) * d.h, k = height / d.h, slices = 14;
  g.save();
  g.globalAlpha *= clamp(alpha);
  for (let i = 0; i < slices; i++) {
    const p = path(u0 + (u1 - u0) * i / slices), q = path(u0 + (u1 - u0) * (i + 1) / slices);
    const length = Math.hypot(q.x - p.x, q.y - p.y);
    if (length < .2) continue;
    // this slice of the frame, cut down to what was kept of it; the last one also carries the glow before the point
    const from = Math.max(b.x, tip * i / slices), to = Math.min(b.x + b.w, i === slices - 1 ? d.w : tip * (i + 1) / slices);
    if (to <= from) continue;
    const s = length / (tip / slices);
    g.save();
    g.translate(p.x, p.y);
    g.rotate(Math.atan2(q.y - p.y, q.x - p.x));
    g.drawImage(sheet.pages[at.page], at.x + from - b.x, at.y, to - from, b.h,
      (from - tip * i / slices) * s, (b.y - mid) * k, (to - from) * s + (i < slices - 1 ? .6 : 0), b.h * k);
    g.restore();
  }
  g.restore();
}

/** Two cells of the condemned lane from one tile: the part that starts `from` cells into it, one cell wide. */
export function runway(g: Context, column: number, y: number, age: number, alpha: number): void {
  const name = 'rg14-runway', sheet = sheets.get(name);
  if (!sheet || alpha <= .004) return;
  const d = FX[name], frame = fxPoseAt(d, age, true).frame, at = sheet.at[frame], b = sheet.boxes[frame];
  if (!at) return;
  const half = d.w / 2, sx = (column % 2) * half, k = CELL / half;
  const from = Math.max(sx, b.x), to = Math.min(sx + half, b.x + b.w);
  if (to <= from) return;
  g.save();
  g.globalAlpha *= clamp(alpha);
  g.drawImage(sheet.pages[at.page], at.x + from - b.x, at.y, to - from, b.h,
    column * CELL + (from - sx) * k, y + (b.y - (d.pivot?.[1] ?? .5) * d.h) * k, (to - from) * k + .4, b.h * k);
  g.restore();
}
