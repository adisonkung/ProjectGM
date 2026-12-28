import type { Container, Mesh, Sprite, Texture, TextureSource } from 'pixi.js';
import { Cut, Ink, Sheet, Stamp, stampCanvas, stampReach, visibleSlice } from './ink';

type Pixi = typeof import('pixi.js');
interface Slice { texture: Texture; x: number; y: number; w: number; h: number }

const STAMPS: Stamp[] = ['glow', 'mote', 'star'];
const tints = new Map<string, number>();
function tintOf(color: string): number {
  let tint = tints.get(color);
  if (tint === undefined) tints.set(color, tint = parseInt(color.slice(1, 7), 16));
  return tint;
}

/** What the painters of one stage share: the pictures on the card. */
export class InkBook {
  private readonly cuts = new Map<Cut, Texture>();
  private readonly sources = new Map<Cut['image'], TextureSource>();
  private readonly slices = new WeakMap<Texture, Map<number, Slice | null>>();
  private readonly stamps = new Map<Stamp, Texture>();
  constructor(readonly pixi: Pixi, /** a frame of an FX strip, null until it is on the card */ readonly frame: (name: string, frame: number) => Texture | null) {}

  cut(c: Cut): Texture {
    let texture = this.cuts.get(c);
    if (!texture) this.cuts.set(c, texture = new this.pixi.Texture({ source: this.source(c.image), frame: new this.pixi.Rectangle(c.x, c.y, c.w, c.h) }));
    return texture;
  }
  stamp(shape: Stamp): Texture {
    if (!this.stamps.size) {
      const sheet = document.createElement('canvas'), images = STAMPS.map(s => stampCanvas(s, '#ffffff'));
      // side by side with a clear gap: hundreds of lights, embers and stars go out in one draw
      const step = images[0].width + 8;
      sheet.width = step * images.length;
      sheet.height = images[0].height;
      const g = sheet.getContext('2d')!;
      images.forEach((image, i) => g.drawImage(image, i * step, 0));
      const source = this.source(sheet);
      STAMPS.forEach((s, i) => this.stamps.set(s, new this.pixi.Texture({ source, frame: new this.pixi.Rectangle(i * step, 0, images[i].width, images[i].height) })));
    }
    return this.stamps.get(shape)!;
  }
  /** `from` / `to` in shares of the authored frame */
  slice(texture: Texture, from: number, to: number): Slice | null {
    let known = this.slices.get(texture);
    if (!known) this.slices.set(texture, known = new Map());
    const key = Math.round(from * 4096) * 8192 + Math.round(to * 4096);
    let slice = known.get(key);
    if (slice === undefined) {
      const { frame, orig } = texture, trim = texture.trim ?? { x: 0, y: 0, width: orig.width, height: orig.height };
      const part = texture.source === this.pixi.Texture.EMPTY.source ? null
        : visibleSlice({ x: trim.x, y: trim.y, w: trim.width, h: trim.height }, orig.width, orig.height, from * orig.width, to * orig.width);
      known.set(key, slice = part && { x: part.x, y: part.y, w: part.w, h: part.h,
        texture: new this.pixi.Texture({ source: texture.source, frame: new this.pixi.Rectangle(frame.x + part.sx, frame.y, part.sw, frame.height) }) });
    }
    return slice;
  }
  /** every picture that is not a strip, sent before the fight instead of at the moment it first shows */
  warm(cuts: Iterable<Cut>, send: (source: TextureSource) => void): void {
    this.stamp('glow');
    for (const c of cuts) this.cut(c);
    this.sources.forEach(send);
  }
  destroy(): void {
    for (const t of [...this.cuts.values(), ...this.stamps.values()]) t.destroy();
    for (const s of this.sources.values()) s.destroy();
    this.cuts.clear();
    this.stamps.clear();
    this.sources.clear();
  }
  private source(image: Cut['image']): TextureSource {
    let source = this.sources.get(image);
    if (!source) {
      const { CanvasSource, ImageSource } = this.pixi;
      this.sources.set(image, source = image instanceof HTMLCanvasElement ? new CanvasSource({ resource: image, autoGarbageCollect: false }) : new ImageSource({ resource: image, autoGarbageCollect: false }));
    }
    return source;
  }
}

/** Paints into a container of the battle canvas: every picture takes the next sprite of a pool, the card draws them in batches. */
export class PixiInk implements Ink, Sheet {
  readonly layer: Container;
  alpha = 1;
  private a = 1; private b = 0; private c = 0; private d = 1; private tx = 0; private ty = 0;
  private bottom = Infinity;
  private readonly stack: number[] = [];
  private readonly sprites: Sprite[] = [];
  private used = 0;
  private shown = 0;
  /** pictures cut off by a floor, by the place in the pool they take: they lie right after the sprite of that place */
  private readonly patches: (Mesh | undefined)[] = [];
  /** what the canvas shows, in design units */
  private readonly view = { x: 0, y: 0, w: 0, h: 0 };

  constructor(private readonly book: InkBook) {
    this.layer = new book.pixi.Container();
  }
  /** `k` screen px per design unit, the canvas begins at (x, y) of its parent and is w × h px large */
  fit(k: number, x: number, y: number, w: number, h: number): void {
    this.layer.scale.set(k);
    this.layer.position.set(0, y);
    Object.assign(this.view, { x: x / k, y: 0, w: w / k, h: h / k });
  }
  clear(): void {
    this.used = 0;
    this.stack.length = 0;
    this.a = this.d = this.alpha = 1;
    this.b = this.c = this.tx = this.ty = 0;
    this.bottom = Infinity;
  }
  /** after painting: what is left of the frame before goes */
  finish(): void {
    for (let i = this.used; i < this.shown; i++) {
      this.sprites[i].visible = false;
      const patch = this.patches[i];
      if (patch) patch.visible = false;
    }
    this.shown = this.used;
    this.layer.visible = this.used > 0;
  }
  save(): void { this.stack.push(this.a, this.b, this.c, this.d, this.tx, this.ty, this.alpha, this.bottom); }
  restore(): void {
    const s = this.stack;
    if (!s.length) return;
    this.bottom = s.pop()!; this.alpha = s.pop()!;
    this.ty = s.pop()!; this.tx = s.pop()!; this.d = s.pop()!; this.c = s.pop()!; this.b = s.pop()!; this.a = s.pop()!;
  }
  translate(x: number, y: number): void {
    this.tx += this.a * x + this.c * y;
    this.ty += this.b * x + this.d * y;
  }
  rotate(angle: number): void {
    const cos = Math.cos(angle), sin = Math.sin(angle), { a, b, c, d } = this;
    this.a = a * cos + c * sin; this.b = b * cos + d * sin;
    this.c = c * cos - a * sin; this.d = d * cos - b * sin;
  }
  scale(x: number, y = x): void {
    this.a *= x; this.b *= x; this.c *= y; this.d *= y;
  }
  floor(y: number): void { this.bottom = Math.min(this.bottom, this.d * y + this.ty); }

  picture(cut: Cut, x: number, y: number, w: number, h: number): void {
    if (this.alpha <= .004) return;
    const texture = this.book.cut(cut);
    if (this.bottom < Infinity) this.patch(texture, x, y, w, h);
    else this.put(texture, x, y, w / cut.w, h / cut.h);
  }
  strip(name: string, frame: number, x: number, y: number, w: number, h: number): void {
    const t = this.alpha > .004 ? this.book.frame(name, frame) : null;
    if (t) this.put(t, x, y, w / t.orig.width, h / t.orig.height);
  }
  slice(name: string, frame: number, from: number, to: number, x: number, y: number, w: number, h: number): void {
    const t = this.alpha > .004 ? this.book.frame(name, frame) : null;
    const s = t && this.book.slice(t, from, to);
    if (s) this.put(s.texture, x + s.x * w, y + s.y * h, s.w * w / s.texture.frame.width, s.h * h / s.texture.frame.height);
  }
  stamp(shape: Stamp, x: number, y: number, rx: number, ry: number, color: string, alpha: number, turn = 0, solid = false): void {
    const strength = this.alpha * Math.min(1, alpha);
    if (strength <= .004 || rx <= 0 || ry <= 0) return;
    const texture = this.book.stamp(shape), side = texture.frame.width, a = stampReach(shape, rx), b = stampReach(shape, ry);
    const was = this.alpha;
    this.alpha = strength;
    if (turn) {
      this.save();
      this.translate(x, y);
      this.rotate(turn);
      this.put(texture, -a, -b, 2 * a / side, 2 * b / side, tintOf(color), !solid);
      this.restore();
    } else this.put(texture, x - a, y - b, 2 * a / side, 2 * b / side, tintOf(color), !solid);
    this.alpha = was;
  }
  wash(color: string, alpha: number): void {
    const { x, y, w, h } = this.view, t = this.book.pixi.Texture.WHITE, was = this.alpha;
    this.alpha *= Math.min(1, alpha);
    if (this.alpha > .004) this.put(t, x, y, w / t.width, h / t.height, tintOf(color));
    this.alpha = was;
  }

  private put(texture: Texture, x: number, y: number, sx: number, sy: number, tint = 0xffffff, add = false): void {
    const sprite = this.next(), patch = this.patches[this.used++];
    if (patch) patch.visible = false;
    const { a, b, c, d } = this, size = Math.hypot(a, b) || 1e-6;
    sprite.texture = texture;
    sprite.position.set(a * x + c * y + this.tx, b * x + d * y + this.ty);
    sprite.rotation = Math.atan2(b, a);
    sprite.scale.set(size * sx, (a * d - b * c) / size * sy);
    sprite.alpha = this.alpha;
    sprite.tint = tint;
    sprite.blendMode = add ? 'add' : 'normal';
    sprite.visible = true;
  }

  private next(): Sprite {
    let sprite = this.sprites[this.used];
    if (!sprite) this.sprites.push(sprite = this.layer.addChild(new this.book.pixi.Sprite()));
    return sprite;
  }

  /** The part of a turned picture above the floor: a polygon of up to five corners. */
  private patch(texture: Texture, x: number, y: number, w: number, h: number): void {
    const points: number[][] = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([u, v]) => {
      const px = x + u * w, py = y + v * h;
      return [this.a * px + this.c * py + this.tx, this.b * px + this.d * py + this.ty, u, v];
    });
    const above = clipBelow(points, this.bottom);
    if (above.length < 3) return;
    const { Mesh, MeshGeometry } = this.book.pixi;
    const sprite = this.next();
    sprite.visible = false;
    let mesh = this.patches[this.used];
    if (!mesh) {
      this.patches[this.used] = mesh = new Mesh({ texture, geometry: new MeshGeometry({ positions: new Float32Array(10), uvs: new Float32Array(10), indices: new Uint32Array([0, 1, 2, 0, 2, 3, 0, 3, 4]) }) });
      this.layer.addChildAt(mesh, this.layer.getChildIndex(sprite) + 1);
    }
    this.used++;
    const position = mesh.geometry.getBuffer('aPosition'), uv = mesh.geometry.getBuffer('aUV');
    for (let i = 0; i < 5; i++) {
      const p = above[Math.min(i, above.length - 1)];
      position.data[2 * i] = p[0]; position.data[2 * i + 1] = p[1];
      uv.data[2 * i] = p[2]; uv.data[2 * i + 1] = p[3];
    }
    position.update();
    uv.update();
    mesh.texture = texture;
    mesh.alpha = this.alpha;
    mesh.visible = true;
    // the corners moved: tell the batch, nothing else of the mesh may have changed
    (mesh as unknown as { onViewUpdate(): void }).onViewUpdate();
  }
}

/** Cuts a convex shape at a height; every corner is [x, y, …], the rest is mixed along the cut edges. */
export function clipBelow(points: number[][], bottom: number): number[][] {
  const out: number[][] = [];
  points.forEach((p, i) => {
    const q = points[(i + 1) % points.length], inside = p[1] <= bottom, next = q[1] <= bottom;
    if (inside) out.push(p);
    if (inside !== next) {
      const f = (bottom - p[1]) / (q[1] - p[1]);
      out.push(p.map((v, k) => v + (q[k] - v) * f));
    }
  });
  return out;
}
