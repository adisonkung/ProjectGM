import { Box } from './sprite-pack';

/** One fixed part of a picture. Keep the object: a painter remembers what it made of it. */
export interface Cut { readonly image: HTMLImageElement | HTMLCanvasElement; readonly x: number; readonly y: number; readonly w: number; readonly h: number }
export const wholeCut = (image: HTMLImageElement | HTMLCanvasElement): Cut => ({ image, x: 0, y: 0, w: image.width, h: image.height });

/** Small white shapes that are tinted: a soft light, a round ember, a four-pointed star. */
export type Stamp = 'glow' | 'mote' | 'star';

/**
 * What a stage that paints itself (Regulus) may ask for: pictures, lights and a wash. No path is ever built during a fight.
 * Two painters: `PixiInk` puts everything on the graphics card in a few draws, `FlatInk` is the 2D canvas where there is none.
 */
export interface Ink {
  /** multiplies everything painted; part of `save` / `restore` */
  alpha: number;
  save(): void;
  restore(): void;
  translate(x: number, y: number): void;
  rotate(angle: number): void;
  scale(x: number, y?: number): void;
  /** nothing is painted below this height until `restore` (set it while nothing is turned) */
  floor(y: number): void;
  picture(cut: Cut, x: number, y: number, w: number, h: number): void;
  /** Frame `frame` of the FX strip `name`, its authored box laid into (x, y, w, h). */
  strip(name: string, frame: number, x: number, y: number, w: number, h: number): void;
  /** An upright slice of that frame, `from` … `to` in shares of its width (0–1), laid into (x, y, w, h). */
  slice(name: string, frame: number, from: number, to: number, x: number, y: number, w: number, h: number): void;
  /** A tinted stamp round (x, y); `solid` covers what is behind it instead of adding light to it. */
  stamp(shape: Stamp, x: number, y: number, rx: number, ry: number, color: string, alpha: number, turn?: number, solid?: boolean): void;
  /** One colour over everything painted so far. */
  wash(color: string, alpha: number): void;
}

/** A stage that paints itself on the canvas of the battle. */
export interface ScenePainter {
  /** a board column is this many design units wide */
  readonly unit: number;
  /** Once per displayed frame; `height` of the canvas in design units. False = nothing moved, the last picture stays. */
  paint(back: Ink & Sheet, front: Ink & Sheet, height: number): boolean;
}
export interface Sheet {
  /** starts an empty picture */
  clear(): void;
}

const STAMP = 128;
/** The stamp in one colour. */
export function stampCanvas(shape: Stamp, color: string): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = STAMP;
  const g = canvas.getContext('2d')!, m = STAMP / 2;
  if (shape === 'glow') {
    const radial = g.createRadialGradient(m, m, 0, m, m, m);
    radial.addColorStop(0, color);
    radial.addColorStop(.32, color + '77');
    radial.addColorStop(1, color + '00');
    g.fillStyle = radial;
    g.fillRect(0, 0, STAMP, STAMP);
    return canvas;
  }
  // embers and stars are a few pixels large on the screen: a soft rim keeps them from flickering when they shrink that far
  g.fillStyle = color;
  g.shadowColor = color;
  g.shadowBlur = 10;
  g.beginPath();
  if (shape === 'mote') g.arc(m, m, m * STAMP_FILL, 0, 7);
  else {
    const r = m * STAMP_FILL;
    g.moveTo(m - r, m);
    for (const [x, y] of [[0, -r], [r, 0], [0, r], [-r, 0]]) g.quadraticCurveTo(m, m, m + x, m + y);
  }
  g.fill();
  return canvas;
}
/** the part of a mote or star stamp the shape itself fills */
export const STAMP_FILL = .86;
/** half the side a stamp is drawn at for a shape with the radius `r` */
export const stampReach = (shape: Stamp, r: number): number => shape === 'glow' ? r : r / STAMP_FILL;

/** Where the visible part of `from` … `to` of a frame lands, as shares of the target box. Null = nothing to see. */
export function visibleSlice(box: Box, w: number, h: number, from: number, to: number): { sx: number; sw: number; x: number; y: number; w: number; h: number } | null {
  const a = Math.max(from, box.x), b = Math.min(to, box.x + box.w);
  if (b <= a || to <= from || box.h <= 0) return null;
  return { sx: a - box.x, sw: b - a, x: (a - from) / (to - from), y: box.y / h, w: (b - a) / (to - from), h: box.h / h };
}

/** The visible rectangles of a strip on 2D canvases, `size` = its authored frame. */
export interface FlatStrip { pages: HTMLCanvasElement[]; boxes: Box[]; at: ({ page: number; x: number; y: number } | null)[]; size: { w: number; h: number } }

/** Paints on a 2D canvas: the way out for devices without WebGL. */
export class FlatInk implements Ink, Sheet {
  private readonly stamps = new Map<string, HTMLCanvasElement>();
  private dirty = true;
  constructor(private readonly g: CanvasRenderingContext2D, private readonly strips: (name: string) => FlatStrip | undefined, private readonly area: () => { w: number; h: number }) {}
  get alpha(): number { return this.g.globalAlpha; }
  set alpha(a: number) { this.g.globalAlpha = Math.max(0, Math.min(1, a)); }
  clear(): void {
    if (!this.dirty) return;
    const { w, h } = this.area();
    this.g.clearRect(0, 0, w, h);
    this.dirty = false;
  }
  save(): void { this.g.save(); }
  restore(): void { this.g.restore(); }
  translate(x: number, y: number): void { this.g.translate(x, y); }
  rotate(angle: number): void { this.g.rotate(angle); }
  scale(x: number, y = x): void { this.g.scale(x, y); }
  floor(y: number): void {
    this.g.beginPath();
    this.g.rect(-1e4, y - 1e4, 2e4, 1e4);
    this.g.clip();
  }
  picture(c: Cut, x: number, y: number, w: number, h: number): void {
    this.dirty = true;
    this.g.drawImage(c.image, c.x, c.y, c.w, c.h, x, y, w, h);
  }
  strip(name: string, frame: number, x: number, y: number, w: number, h: number): void {
    this.slice(name, frame, 0, 1, x, y, w, h);
  }
  slice(name: string, frame: number, from: number, to: number, x: number, y: number, w: number, h: number): void {
    const s = this.strips(name), at = s?.at[frame], box = s?.boxes[frame];
    const part = at && box && visibleSlice(box, s.size.w, s.size.h, from * s.size.w, to * s.size.w);
    if (!part) return;
    this.dirty = true;
    this.g.drawImage(s.pages[at.page], at.x + part.sx, at.y, part.sw, box.h, x + part.x * w, y + part.y * h, part.w * w, part.h * h);
  }
  stamp(shape: Stamp, x: number, y: number, rx: number, ry: number, color: string, alpha: number, turn = 0, solid = false): void {
    if (alpha <= .004 || rx <= 0 || ry <= 0) return;
    this.dirty = true;
    const key = shape + color, g = this.g, a = stampReach(shape, rx), b = stampReach(shape, ry);
    let image = this.stamps.get(key);
    if (!image) this.stamps.set(key, image = stampCanvas(shape, color));
    g.save();
    if (!solid) g.globalCompositeOperation = 'lighter';
    g.globalAlpha *= Math.min(1, alpha);
    if (turn) {
      g.translate(x, y);
      g.rotate(turn);
      g.drawImage(image, -a, -b, 2 * a, 2 * b);
    } else g.drawImage(image, x - a, y - b, 2 * a, 2 * b);
    g.restore();
  }
  wash(color: string, alpha: number): void {
    if (alpha <= .004) return;
    this.dirty = true;
    const { w, h } = this.area(), was = this.g.globalAlpha;
    this.g.globalAlpha = was * Math.min(1, alpha);
    this.g.fillStyle = color;
    this.g.fillRect(0, 0, w, h);
    this.g.globalAlpha = was;
  }
}
