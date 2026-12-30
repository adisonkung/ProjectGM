/**
 * Fewer pixels on the graphics card: half of an average FX strip and nine tenths of a character sheet are clear.
 * The visible rectangle of every frame (core/data/sprite-trim.ts, written by the sprite optimizer) is packed tight and
 * the rest never stays in memory. Pure layout, no Pixi here — `PixiUnitLayer` copies the rectangles.
 */
export interface Box { x: number; y: number; w: number; h: number }

const DIGITS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_';
const VALUE = new Map(Array.from(DIGITS, (d, i) => [d, i]));

/** x, y, w, h inside the frame, two digits each; a clear frame has w = h = 0 */
export function decodeTrim(text: string): Box[] {
  const n = (i: number): number => (VALUE.get(text[i]) ?? 0) * 64 + (VALUE.get(text[i + 1]) ?? 0);
  const out: Box[] = [];
  for (let i = 0; i + 7 < text.length; i += 8) out.push({ x: n(i), y: n(i + 2), w: n(i + 4), h: n(i + 6) });
  return out;
}

/**
 * The same rectangle in a copy whose frames are `k` times as large (a phone's strips): one pixel more on every side,
 * because shrinking spreads an edge, but never past the frame.
 */
export function scaleBox(b: Box, k: number, frameW: number, frameH: number): Box {
  if (k === 1 || !b.w) return b;
  const x = Math.max(0, Math.floor(b.x * k) - 1), y = Math.max(0, Math.floor(b.y * k) - 1);
  return { x, y, w: Math.min(frameW, Math.ceil((b.x + b.w) * k) + 1) - x, h: Math.min(frameH, Math.ceil((b.y + b.h) * k) + 1) - y };
}

export interface PackedSheet {
  pages: { w: number; h: number }[];
  /** where each frame went (same order as the input), null = clear frame */
  at: ({ page: number; x: number; y: number } | null)[];
}

/**
 * Shelves of equal height, tallest first, on pages no larger than `max` × `max`; `gap` clear pixels between frames.
 * `grid` 4 = no block of 4 × 4 pixels holds two frames, and a page is whole blocks (render/card-press.ts).
 */
export function packFrames(sizes: { w: number; h: number }[], max: number, gap = 1, grid = 1): PackedSheet {
  // on a grid the clear pixels are part of the frame's own blocks
  const whole = (n: number): number => grid > 1 && n > 0 ? Math.ceil((n + gap) / grid) * grid : n;
  const frames = sizes.map(f => ({ w: whole(f.w), h: whole(f.h) }));
  if (grid > 1) gap = 0;
  const at: PackedSheet['at'] = frames.map(() => null);
  const order = frames.map((_, i) => i).filter(i => frames[i].w > 0 && frames[i].h > 0)
    .sort((a, b) => frames[b].h - frames[a].h || frames[b].w - frames[a].w || a - b);
  if (!order.length) return { pages: [], at };
  const area = order.reduce((sum, i) => sum + (frames[i].w + gap) * (frames[i].h + gap), 0);
  const widest = Math.max(...order.map(i => frames[i].w));
  const width = Math.min(max, Math.max(widest, Math.ceil(Math.sqrt(area) * 1.04 / grid) * grid));
  const pages: PackedSheet['pages'] = [{ w: 0, h: 0 }];
  let x = 0, y = 0, shelf = 0;
  for (const i of order) {
    const { w, h } = frames[i];
    if (x > 0 && x + w > width) { x = 0; y += shelf + gap; shelf = 0; }
    if (y > 0 && y + h > max) { pages.push({ w: 0, h: 0 }); x = 0; y = 0; shelf = 0; }
    const page = pages[pages.length - 1];
    at[i] = { page: pages.length - 1, x, y };
    page.w = Math.max(page.w, x + w);
    page.h = Math.max(page.h, y + h);
    shelf = Math.max(shelf, h);
    x += w + gap;
  }
  return { pages, at };
}

/**
 * How much a strip may shrink before it reaches the card: `density` = its pixels per board cell, `cellPx` = device
 * pixels a cell really has on this screen. A little spare sharpness is kept; under 8 % saving it stays untouched.
 */
export function packScale(density: number, cellPx: number): number {
  if (!(density > 0) || !(cellPx > 0)) return 1;
  const s = (cellPx * 1.1) / density;
  return s >= 0.92 ? 1 : Math.max(0.5, s);
}
