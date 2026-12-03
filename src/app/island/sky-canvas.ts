import { SKY_LAYERS, SKY_MASKS, SkyArtLayer } from '../core/data/sky-city';

type ImgLookup = (url: string) => HTMLImageElement | null;

/** The scene uses viewport-sized backing canvases and world-space masks. */
export interface SkyCamera {
  s: number;
  tx: number;
  ty: number;
  panX: number;
  k: number;
  vw: number;
  vh: number;
  dpr: number;
}

type SkyImage = keyof typeof SKY_LAYERS;
type Joint = readonly [SkyImage, number, number, number, number];
const TAU = Math.PI * 2;
const DESIGN_W = 1600;
const DESIGN_H = 900;
const WHALE = {
  tail: ['whaleTail', 549, 0, 582, 156],
  rear: ['whaleFinBack', 119, 200, 153, 226],
  fore: ['whaleFinFront', 204, 180, 240, 201],
  body: ['whaleBody', 0, 0, 0, 0],
} as const satisfies Record<string, Joint>;
const FOX = {
  far: ['foxWingBack', 142, 0, 551, 240],
  wing: ['foxWing', 142, 0, 551, 240],
  tail: ['foxTail', 0, 159, 409, 288],
  body: ['foxBody', 300, 52, 0, 0],
} as const satisfies Record<string, Joint>;
const rand = (value: number) => {
  const v = Math.sin(value * 12.9898) * 43758.5453;
  return v - Math.floor(v);
};
const STARS = Array.from({ length: 88 }, (_, i) => ({
  x: 26 + rand(i * 3 + 2) * 1548, y: 31 + rand(i * 3 + 3) * 405,
  size: i < 9 ? 1.25 + rand(i * 3 + 4) * .68 : .36 + rand(i * 3 + 4) * .65,
  phase: rand(i + 90) * TAU, speed: .36 + rand(i + 220) * .65,
  bright: i < 9, color: i % 5 === 0 ? '#f0d4eb' : '#cceaff',
}));

/** One animal at a time, with quiet sky between passes. Progress is null outside its flight window. */
export function auroraFlyby(time: number): { kind: 'whale' | 'fox'; progress: number } | null {
  const phase = time % 34;
  if (phase >= 1 && phase < 14) return { kind: 'whale', progress: (phase - 1) / 13 };
  if (phase >= 18 && phase < 27) return { kind: 'fox', progress: (phase - 18) / 9 };
  return null;
}

export class SkyCanvasRenderer {
  private fogLight?: HTMLCanvasElement;
  private alchemy?: FxLayer;
  private crystalGlow?: HTMLCanvasElement;

  constructor(private readonly img: ImgLookup) {}

  drawBack(ctx: CanvasRenderingContext2D, cam: SkyCamera, time: number, lite: boolean): void {
    this.clear(ctx);
    this.sky(ctx, cam);
    const shift = cam.panX * .013;
    this.screenSpace(ctx, cam);
    this.stars(ctx, time, shift, lite);
    ctx.globalCompositeOperation = 'screen';
    this.curtain(ctx, 'veil', -170 + shift, -110, 1750, 435, time * .78, .35, false, lite);
    this.curtain(ctx, 'aurora', -72 + shift + 17 * Math.sin(time * .21), -79, 1690, 388, time, .94, false, lite);
    if (!lite) this.curtain(ctx, 'aurora', 606 + shift, -100, 1240, 280, time + 8, .43, true, false);
    ctx.globalCompositeOperation = 'source-over';
    this.paint(ctx, 'bank', -158 + shift * 2 + Math.sin(time * .37) * 55, 466, 1320, .68);
    this.paint(ctx, 'bank', 640 + shift * 2 + Math.sin(time * .28 + .8) * 43, 420, 1150, .62);
    const visit = auroraFlyby(time);
    if (visit) this.creature(ctx, visit, time, shift);
  }

  drawFront(ctx: CanvasRenderingContext2D, cam: SkyCamera, time: number, bob: number, lite: boolean, alchemyOpen: boolean): void {
    this.clear(ctx);
    const mc = this.img(SKY_MASKS.crystals.src);
    if (mc) {
      this.crystalGlow ??= crystalLayer(SKY_MASKS.crystals, mc);
      this.blit(ctx, cam, this.crystalGlow, SKY_MASKS.crystals, bob, lite ? .55 : .45 + .27 * Math.sin(time * 1.5));
    }
    const ma = alchemyOpen ? this.img(SKY_MASKS.alchemy.src) : null;
    if (ma) {
      this.alchemy ??= new FxLayer(SKY_MASKS.alchemy, ma, waterTile());
      this.alchemy.render((time % 3.2) / 3.2 * 180, 0);
      this.blit(ctx, cam, this.alchemy.canvas, SKY_MASKS.alchemy, bob, .48);
    }
    this.screenSpace(ctx, cam);
    const fog = this.img(SKY_LAYERS.fog);
    if (!fog) return;
    if (!this.fogLight) this.fogLight = fogUnderlay();
    const islandEdge = Math.min(795, (cam.ty + (SKY_MASKS.crystals.y + SKY_MASKS.crystals.h + bob) * cam.s) * DESIGN_H / cam.vh);
    ctx.drawImage(this.fogLight, 0, islandEdge - 40, DESIGN_W, Math.max(165, DESIGN_H - islandEdge + 60));
    this.paint(ctx, 'fog', -195 + Math.sin(time * .29) * 76, islandEdge - 105, 1500, .62);
    if (!lite) this.paint(ctx, 'fog', 595 + Math.sin(time * .25 + 1.7) * 70, islandEdge - 63, 1120, .47);
  }

  private clear(ctx: CanvasRenderingContext2D): void {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  }

  private screenSpace(ctx: CanvasRenderingContext2D, cam: SkyCamera): void {
    ctx.setTransform(cam.vw * cam.dpr / DESIGN_W, 0, 0, cam.vh * cam.dpr / DESIGN_H, 0, 0);
  }

  private sky(ctx: CanvasRenderingContext2D, cam: SkyCamera): void {
    const im = this.img(SKY_LAYERS.sky);
    if (!im) return;
    const { width, height } = ctx.canvas;
    const scale = Math.max((width + 16) / im.naturalWidth, height / im.naturalHeight);
    const w = im.naturalWidth * scale, h = im.naturalHeight * scale;
    ctx.drawImage(im, (width - w) / 2 + Math.max(-8, Math.min(8, cam.panX * .009)), height - h, w, h);
  }

  private paint(ctx: CanvasRenderingContext2D, key: SkyImage, x: number, y: number, w: number, alpha: number): void {
    const im = this.img(SKY_LAYERS[key]);
    if (!im) return;
    ctx.globalAlpha = alpha;
    ctx.drawImage(im, x, y, w, w * im.naturalHeight / im.naturalWidth);
    ctx.globalAlpha = 1;
  }

  private stars(ctx: CanvasRenderingContext2D, time: number, shift: number, lite: boolean): void {
    ctx.lineWidth = .7;
    for (const star of STARS) {
      const breath = .5 + .5 * Math.sin(time * star.speed + star.phase);
      const x = star.x + shift * .5, y = star.y;
      ctx.globalAlpha = .2 + .5 * breath;
      ctx.fillStyle = star.color;
      ctx.beginPath();
      ctx.arc(x, y, star.size, 0, TAU);
      ctx.fill();
      if (star.bright && !lite) {
        ctx.globalAlpha = .12 + .28 * breath;
        ctx.strokeStyle = star.color;
        ctx.beginPath();
        ctx.moveTo(x - 3, y);
        ctx.lineTo(x + 3, y);
        ctx.moveTo(x, y - 4.3);
        ctx.lineTo(x, y + 4.3);
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }

  private curtain(ctx: CanvasRenderingContext2D, key: 'veil' | 'aurora', x: number, y: number, w: number, h: number,
                  time: number, opacity: number, mirror: boolean, lite: boolean): void {
    const im = this.img(SKY_LAYERS[key]);
    if (!im) return;
    const count = lite ? 1 : 24;
    const step = w / count, sw = im.naturalWidth / count;
    const ripple = (u: number) => lite ? 0 : 14 * Math.sin(u * 8.6 - time * .62) + 8 * Math.sin(u * 20.4 - time * .94 + .4);
    ctx.save();
    ctx.translate(x + (mirror ? w : 0), y);
    if (mirror) ctx.scale(-1, 1);
    ctx.globalAlpha = opacity * (.91 + .07 * Math.sin(time * .55));
    for (let i = 0; i < count; i++) {
      const left = Math.round(i * step), span = Math.round((i + 1) * step) - left;
      const offset = ripple(i / count);
      ctx.save();
      ctx.translate(left, offset);
      ctx.transform(1, (ripple((i + 1) / count) - offset) / span, 0, 1, 0, 0);
      ctx.drawImage(im, i * sw, 0, sw, im.naturalHeight, 0, 0, span, h);
      ctx.restore();
    }
    ctx.restore();
  }

  private creature(ctx: CanvasRenderingContext2D, visit: NonNullable<ReturnType<typeof auroraFlyby>>, t: number, shift: number): void {
    const p = visit.progress, arc = Math.sin(p * Math.PI);
    ctx.save();
    if (visit.kind === 'whale') {
      const cycle = t * 1.63;
      ctx.translate(1780 - 1960 * p + shift, 217 - 82 * arc + 14 * Math.sin(p * TAU));
      ctx.rotate(-.042 + .055 * Math.sin(cycle - .7));
      ctx.scale(.35, .35);
      ctx.translate(-400, -191.5);
      this.part(ctx, WHALE.rear, .145 * Math.sin(cycle + .8), .96);
      this.part(ctx, WHALE.tail, .16 * Math.sin(cycle), 1 + .07 * Math.sin(cycle + 1));
      this.part(ctx, WHALE.body);
      this.part(ctx, WHALE.fore, -.13 * Math.sin(cycle + .35), 1 + .04 * Math.sin(cycle));
    } else {
      const effort = .26 + .74 * (Math.sin(t * 1.35) * .5 + .5) ** 2;
      const flap = Math.sin(t * 11.3 + .21 * Math.sin(t * 2)) * effort;
      ctx.translate(-140 + 1880 * p + shift, 253 - 123 * arc - 1.9 * flap);
      ctx.rotate(-.045 + .043 * Math.sin(t * 2.1));
      ctx.scale(.151, .151);
      ctx.translate(-400, -278.5);
      this.part(ctx, FOX.far, .21 + .32 * flap, .71 - .18 * flap);
      this.part(ctx, FOX.tail, .12 * Math.sin(t * 3.2 - .65), .99);
      this.part(ctx, FOX.body);
      this.part(ctx, FOX.wing, -.06 - .34 * flap, .91 + .14 * flap);
    }
    ctx.restore();
  }

  private part(ctx: CanvasRenderingContext2D, [key, x, y, pivotX, pivotY]: Joint, angle = 0, squash = 1): void {
    const im = this.img(SKY_LAYERS[key]);
    if (!im) return;
    ctx.save();
    ctx.translate(pivotX, pivotY);
    ctx.rotate(angle);
    ctx.scale(1, squash);
    ctx.drawImage(im, x - pivotX, y - pivotY);
    ctx.restore();
  }

  private blit(ctx: CanvasRenderingContext2D, cam: SkyCamera, c: HTMLCanvasElement, m: SkyArtLayer, bob: number, alpha: number): void {
    ctx.save();
    const scale = cam.s * cam.dpr;
    ctx.setTransform(scale, 0, 0, scale, cam.tx * cam.dpr, (cam.ty + bob * cam.s) * cam.dpr);
    ctx.globalAlpha = alpha;
    ctx.drawImage(c, m.x, m.y, m.w, m.h);
    ctx.restore();
  }
}

function fogUnderlay(): HTMLCanvasElement {
  const image = canvas(1, 128), ctx = image.getContext('2d')!;
  const wash = ctx.createLinearGradient(0, 0, 0, image.height);
  wash.addColorStop(0, '#33477c00');
  wash.addColorStop(.55, '#33477c72');
  wash.addColorStop(1, '#33477ca6');
  ctx.fillStyle = wash;
  ctx.fillRect(0, 0, image.width, image.height);
  return image;
}

const FX_RES = .25;
const canvas = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return c;
};

/** a pattern masked by the art's FX mask, re-rendered each frame at FX_RES with a scrolling offset (world px) */
class FxLayer {
  readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private readonly pattern: CanvasPattern | null;
  constructor(private readonly m: SkyArtLayer, private readonly mask: HTMLImageElement, private readonly tile: { c: HTMLCanvasElement; w: number; h: number }) {
    this.canvas = canvas(m.w * FX_RES, m.h * FX_RES);
    this.ctx = this.canvas.getContext('2d')!;
    this.pattern = this.ctx.createPattern(tile.c, 'repeat');
  }
  render(dx: number, dy: number): void {
    const c = this.ctx, w = this.canvas.width, h = this.canvas.height;
    if (!this.pattern) return;
    c.globalCompositeOperation = 'source-over';
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.clearRect(0, 0, w, h);
    // pattern space: world px × FX_RES; tile.w/h are the world period
    const px = ((dx % this.tile.w) - this.tile.w) * FX_RES, py = ((dy % this.tile.h) - this.tile.h) * FX_RES;
    c.translate(px, py);
    c.fillStyle = this.pattern;
    c.fillRect(-px, -py, w, h);
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.globalCompositeOperation = 'destination-in';
    c.drawImage(this.mask, 0, 0, w, h);
    c.globalCompositeOperation = 'source-over';
  }
}

/** canal glints: CSS repeating-linear-gradient(115deg … period 90) on a 180 × 180 world tile */
function waterTile() {
  const S = 180, n = Math.round(S * FX_RES), c = canvas(n, n), x = c.getContext('2d')!;
  const img = x.createImageData(n, n);
  const dx = Math.sin(115 * Math.PI / 180), dy = -Math.cos(115 * Math.PI / 180);
  const len = Math.abs(S * dx) + Math.abs(S * dy);
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const X = (i + 0.5) / FX_RES, Y = (j + 0.5) / FX_RES;
      const d = (X - S / 2) * dx + (Y - S / 2) * dy + len / 2;
      const u = ((d % 90) + 90) % 90;
      const a = u < 26 ? 0 : u < 34 ? ((u - 26) / 8) * 0.6 : u < 46 ? (1 - (u - 34) / 12) * 0.6 : 0;
      const o = (j * n + i) * 4;
      img.data[o] = img.data[o + 1] = img.data[o + 2] = 255;
      img.data[o + 3] = Math.round(a * 255);
    }
  }
  x.putImageData(img, 0, 0);
  return { c, w: S, h: S };
}

/** crystal glow: the old radial gradient through the crystal mask (static — only its opacity pulses) */
function crystalLayer(m: SkyArtLayer, mask: HTMLImageElement): HTMLCanvasElement {
  const c = canvas(m.w * FX_RES, m.h * FX_RES), x = c.getContext('2d')!;
  const r = Math.hypot(c.width, c.height) / 2;
  const g = x.createRadialGradient(c.width / 2, c.height / 2, 0, c.width / 2, c.height / 2, r);
  g.addColorStop(0, '#e2cdff'); g.addColorStop(0.6, '#9b6bff'); g.addColorStop(1, '#5ec8e0');
  x.fillStyle = g;
  x.fillRect(0, 0, c.width, c.height);
  x.globalCompositeOperation = 'destination-in';
  x.drawImage(mask, 0, 0, c.width, c.height);
  return c;
}
