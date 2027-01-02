import { unitGeometry } from './unit-geometry';
import { FxTrack } from '../../core/models/fx';
import type { Application, ColorMatrixFilter, Container, Graphics, RenderTexture, Sprite, Texture, TextureSource, WebGLRenderer } from 'pixi.js';
import { particleDef, ParticleShape } from '../../core/data/particles';
import { spriteUrl, stripGrid } from '../../core/data/sprite-files';
import { FX, fxWidthCells, SHEETS, SheetDef } from '../../core/data/sprites';
import type { AdvancedBloomFilter, GlowFilter } from 'pixi-filters';
import { fxLength, fxPivot, fxPlacement, fxPoseAt, projectilePlacement, projectilePoseAt } from './fx-clip';
import { Emitter, particleRng } from './particles';
import { ClipPose, ClipRequest, UnitClip } from './unit-clip';
import { frameChunk } from './tex-chunks';
import { CardPress } from './card-press';
import { Box, decodeTrim, packFrames, packScale, scaleBox } from './sprite-pack';
import { LOOK_COLORS, RING_BOX, UnitLook } from './unit-look';
import { sheetFxNames, trackedFxFiles } from './battle-assets';
import { BattleLoadToken } from './battle-entry-assets';
import { PlaybackClocks, UltimatePlayback } from './exclusive-playback';
import { ECHO_AURA } from './echo-aura';
import { Cut, ScenePainter } from './ink';
import { InkBook, PixiInk } from './pixi-ink';
import { qualityStep, settings } from '../../core/settings';
import { FramePace } from '../../shared/frame-pace';

let prepareRegistered = false;

/** one unit to draw this frame (board pixels, already interpolated by the board's motion loop) */
export interface PixiUnit {
  id: number;
  sheet: string;
  /** top-left of the unit's cell box (board px) */
  x: number;
  y: number;
  flip: boolean;
  z: number;
  /** the DOM unit's opacity (dead / blink-in / revive / untargetable fades) */
  alpha: number;
  req: ClipRequest;
  key: number;
  moving: boolean | undefined;
  pace?: number;
  /** state looks (glow / broken / grey / ground rings) — `unitLook()` */
  look?: UnitLook;
  /** hits taken so far (battle): a change = a white hit flash */
  hit?: number;
}

/** one skill FX on the board this frame (FxView, positions in board px) */
export interface PixiFx {
  motionY?: number;
  track?: FxTrack;
  additive?: boolean;
  delayMs?: number;
  scale?: number;
  stretch?: number;
  id: number;
  name: string;
  /** top-left of the cell it sits on (board px) — the unit's drawn cell for an attached FX */
  x: number;
  y: number;
  angle: number;
  flip: boolean;
  offset?: [number, number];
  under: boolean;
  managed?: boolean;
  loop?: boolean;
}

/** one projectile (ProjectileView): from / to in board cells (x = column, y = row incl. scenery), flight ms at x1 */
export interface PixiBolt {
  id: number;
  name: string;
  from: { x: number; y: number };
  to: { x: number; y: number };
  flight: number;
}

/** A still picture that stands among the units (the stones of Regulus): its box in board px, sorted like a unit. */
export interface PixiProp { id: number; cut: Cut; x: number; y: number; w: number; h: number; z: number; alpha: number }

type Pixi = typeof import('pixi.js');
type Filters = typeof import('pixi-filters');

interface UnitGfx {
  sprite: Sprite;
  clip: UnitClip;
  sheet: string;
  pose?: ClipPose;
  /** state glow (pixi-filters GlowFilter, colour / strength per frame) */
  glow?: GlowFilter;
  tone?: ColorMatrixFilter;
  /** white hit flash */
  flash?: ColorMatrixFilter;
  lastHit?: number;
  flashAt?: number;
  filterKey?: string;
  smoke?: Sprite[];
  /** six-star motes rising round the body */
  motes?: Sprite[];
  rings?: Graphics;
  ringKey?: string;
  /** the sparks over an Echo's ring */
  sparks?: Graphics[];
}

/** One sheet or strip on the graphics card: the visible part of every frame, packed tight (render/sprite-pack.ts). */
interface Pack {
  /** in grid order; `orig` / `trim` keep the authored frame box, so anchors and sizes read as if nothing was cut */
  frames: Texture[];
  /** pixels kept per authored pixel (a strip sharper than the screen can show shrinks first) */
  scale: number;
  /** authored pixels per board cell */
  density: number;
  sources: TextureSource[];
  /** what it takes on the card */
  bytes: number;
  /** the packed pictures behind `sources` (render/card-press.ts) */
  pressed: WebGLTexture[];
  /** a hero sheet as its Echo: dyed and outlined once, not by two filters per unit and frame */
  echo?: { frames: Texture[]; pages: RenderTexture[] };
}
/** clear pixels between the frames of a hero sheet: room for an Echo's outline on both sides */
const SHEET_GAP = 6;
const ECHO_EDGE = 3;
/** drawing pixels, step by step, when the device cannot keep up (1 = as sharp as the screen) */
const SHARPNESS = [1, .8, .64, .5];
/** … but a board cell never gets fewer than the hero sheets are drawn with */
const LEAST_CELL = 78;
/** … also when the player chose less himself (settings page) */
const LEAST = { auto: LEAST_CELL, high: LEAST_CELL, mid: 66, low: 52 };
export function sharpness(best: number, level: number, cell: number, least = LEAST_CELL): number {
  return Math.max(best * SHARPNESS[level], cell > 0 ? Math.min(best, least / cell) : 0);
}
/** Drawing pixels per layout pixel: never more than two, never more than the screen has (phones show the page scaled down). */
export function sharpest(host: HTMLElement): number {
  const shown = host.clientWidth ? host.getBoundingClientRect().width / host.clientWidth : 1;
  return Math.min(2, (window.devicePixelRatio || 1) * (shown > 0 ? shown : 1));
}
/** images decoded at the same time: a big strip is 60 MB until its frames are copied */
const DECODING = 3;

/** z bands on the one stage: a painted scene < ground FX < units (≈ 10–90) < FX over them */
const Z_UNDER = -100000;
const Z_OVER = 100000;
const Z_BOLT = 200000;
/** particles: above the FX, below the projectiles */
const Z_PARTICLES = 150000;
/** what a painted scene throws over everybody: above FX and particles, below the projectiles */
const Z_SCENE_OVER = 199999;
/** hit flash length (game s) */
const FLASH = 0.11;

/**
 * Battle units, skill FX and projectiles drawn by PixiJS (WebGL) — phases 1–4 of the renderer move (bars, cast bars,
 * focus marks and the damage numbers stay DOM: text and a few divs per unit, cheap and crisp). FX: `fxPoseAt(def, now − spawn)` on the same clock — a hit-stop freezes the burst on its frame,
 * and an FX the battle list drops early (its real-time timer) still plays out on the game clock.
 * The board's frame loop calls `draw()` once per display frame with ONE game clock; every unit's frame comes from
 * `UnitClip.pose(now)` (nothing animates by itself → pause / hit-stop / x2 / x4 are just the clock).
 * Pixi is imported lazily (its own chunk) only when the Pixi renderer is switched on.
 */
export class PixiUnitLayer {
  private readonly playback = new PlaybackClocks();
  private readonly emitterOwners = new WeakMap<Emitter, number>();
  private focus: UltimatePlayback | null = null;
  private readonly liveClocks = new Set<string>();
  private clock(key: string, now: number, frozen: boolean): number {
    this.liveClocks.add(key);
    return this.playback.sample(key, now, frozen);
  }
  private destroyed = false;
  private readonly sprites = new Map<number, UnitGfx>();
  private readonly reduced = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** by file, `|crisp` appended for the unsmoothed copy scripted layers use */
  private readonly packs = new Map<string, Pack>();
  private readonly loads = new Map<string, Promise<boolean>>();
  private readonly failed = new Set<string>();
  private readonly scripted = new Set(Object.values(SHEETS).flatMap(trackedFxFiles));
  private decoding = 0;
  private readonly waiting: (() => void)[] = [];
  private readonly fxs = new Map<number, { sprite: Sprite; name: string; t0: number; seq: number; last: PixiFx; sparked: boolean; reveal?: Texture }>();
  private readonly bolts = new Map<number, { sprite: Sprite; t0: number; last: PixiBolt }>();
  /** FX drawn over the units sit in one container with a bloom (bright pixels glow) */
  private readonly overFx: Container;
  private readonly crispFx: Container;
  private readonly fxPool: Sprite[] = [];
  private readonly bloom?: AdvancedBloomFilter;
  private readonly partLayer: Container;
  /** One canvas: world < dimmer < the active Ultimate (including its ground/over/particle layers). */
  private readonly ultimateShade: Graphics;
  private readonly ultimateLayer: Container;
  private readonly ultimateOver: Container;
  private readonly ultimateCrisp: Container;
  private readonly ultimateParticles: Container;
  private shadeBounds = '';
  private readonly partSprites: Sprite[] = [];
  /** a stage that paints itself (Regulus): behind the ground FX and over everybody, on this same canvas */
  private scene?: { book: InkBook; back: PixiInk; front: PixiInk };
  private readonly props = new Map<number, Sprite>();
  private echoAura?: Texture[][];
  private echoSmokeLoading = false;
  private echoSmokeDisposed = false;
  private readonly partTex = new Map<ParticleShape, Texture>();
  private readonly emitters: Emitter[] = [];
  private readonly rng = particleRng(0x5eed);
  private lastNow = 0;
  private fxSeq = 0;
  private cell = 0;
  /** GPU texture size limit (bigger sheets are cut into chunks — render/tex-chunks.ts) */
  private readonly maxTex: number;
  /** packs the strips to a quarter on the card; null = this card cannot */
  private readonly press: CardPress | null;

  private constructor(
    private readonly pixi: Pixi,
    private readonly app: Application,
    private readonly stage: Container,
    private readonly filters: Filters | null,
  ) {
    this.overFx = new pixi.Container();
    this.overFx.sortableChildren = true;
    this.overFx.zIndex = Z_OVER;
    if (filters) {
      this.bloom = new filters.AdvancedBloomFilter({ threshold: 0.55, bloomScale: 0.9, brightness: 1, blur: 6, quality: 4 });
      this.overFx.filters = [this.bloom];
    }
    stage.addChild(this.overFx);
    this.crispFx = new pixi.Container();
    this.crispFx.sortableChildren = true;
    this.crispFx.zIndex = Z_OVER - .5;
    stage.addChild(this.crispFx);
    this.partLayer = new pixi.Container();
    this.partLayer.zIndex = Z_PARTICLES;
    stage.addChild(this.partLayer);
    this.ultimateShade = new pixi.Graphics();
    this.ultimateShade.zIndex = Z_BOLT + 100000;
    this.ultimateShade.visible = false;
    stage.addChild(this.ultimateShade);
    this.ultimateLayer = new pixi.Container();
    this.ultimateLayer.sortableChildren = true;
    this.ultimateLayer.zIndex = Z_BOLT + 200000;
    stage.addChild(this.ultimateLayer);
    this.ultimateOver = new pixi.Container();
    this.ultimateOver.sortableChildren = true;
    this.ultimateOver.zIndex = Z_OVER;
    if (this.bloom) this.ultimateOver.filters = [this.bloom];
    this.ultimateCrisp = new pixi.Container();
    this.ultimateCrisp.sortableChildren = true;
    this.ultimateCrisp.zIndex = Z_OVER - .5;
    this.ultimateParticles = new pixi.Container();
    this.ultimateParticles.zIndex = Z_PARTICLES;
    this.ultimateLayer.addChild(this.ultimateOver, this.ultimateCrisp, this.ultimateParticles);
    const gl = (app.renderer as unknown as { gl?: WebGLRenderingContext }).gl;
    this.maxTex = Math.min(16384, (gl?.getParameter(gl.MAX_TEXTURE_SIZE) as number | undefined) ?? 4096);
    this.press = gl ? CardPress.create(gl) : null;
    this.settle();
  }

  /** After drawing past Pixi: it forgets what it had set, and every picture slot really holds what it then expects. */
  private settle(): void {
    const renderer = this.app.renderer as WebGLRenderer, { gl } = renderer;
    if (!gl) return;
    renderer.resetState();
    const { texture } = renderer.texture.getGlSource(this.pixi.Texture.EMPTY.source);
    for (let i = 0; i < 16; i++) {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, texture);
    }
  }

  /** null = WebGL unavailable (the board keeps drawing units with the DOM) */
  static async create(host: HTMLElement, width: number, height: number, onLost?: () => void): Promise<PixiUnitLayer | null> {
    try {
      const pixi = await import('pixi.js');
      if (!prepareRegistered) { pixi.extensions.add(pixi.PrepareSystem); prepareRegistered = true; }
      const app = new pixi.Application();
      await app.init({
        width: Math.max(1, width),
        height: Math.max(1, height),
        backgroundAlpha: 0,
        antialias: false,
        autoStart: false,
        sharedTicker: false,
        resolution: sharpest(host),
        autoDensity: true,
        preference: 'webgl',
      });
      app.ticker?.stop();
      // keep autoDensity's CSS width / height (a cssText here wiped them → on a 2× screen the canvas showed at its
      // pixel size: every sprite twice as big and shifted right / down)
      Object.assign(app.canvas.style, { position: 'absolute', left: '0', top: '0', display: 'block' });
      app.canvas.style.width = `${Math.max(1, width)}px`;
      app.canvas.style.height = `${Math.max(1, height)}px`;
      host.appendChild(app.canvas);
      // phones drop the context of a page in the background; nothing here can be sent again, so the board starts over
      app.canvas.addEventListener('webglcontextlost', () => onLost?.(), { once: true });
      const stage = new pixi.Container();
      stage.sortableChildren = true;
      app.stage.addChild(stage);
      // pixi-filters (bloom / glow): optional — without it the layer still draws, just plainer
      const filters = await import('pixi-filters').catch(() => null);
      return new PixiUnitLayer(pixi, app, stage, filters);
    } catch (err) {
      console.warn('[pixi] renderer unavailable — units stay DOM', err);
      return null;
    }
  }

  /**
   * Board px between the canvas's top-left and the camera layer's: `x` = side margin (full-screen fights),
   * `y` = expanded scenery. Every layer shifts with it.
   */
  setOrigin(x: number, y: number): void {
    if (this.stage.x !== x) this.stage.x = x;
    if (this.stage.y !== y) this.stage.y = y;
  }

  private readonly pace = new FramePace(0, SHARPNESS.length - 1);
  /** `ms` between two shown frames of a running fight: a device that falls behind gets fewer pixels, not fewer effects. */
  sample(ms: number): void {
    if (settings().quality === 'auto' && this.pace.sample(ms) !== null) this.resize(this.app.screen.width, this.app.screen.height);
  }

  resize(width: number, height: number): void {
    const { width: w, height: h } = this.app.screen, host = this.app.canvas.parentElement;
    const level = qualityStep(this.pace.level, SHARPNESS.length - 1);
    const resolution = sharpness(host ? sharpest(host) : this.app.renderer.resolution, level, this.cell, LEAST[settings().quality]);
    if (width > 0 && height > 0 && (Math.abs(width - w) > .5 || Math.abs(height - h) > .5 || Math.abs(resolution - this.app.renderer.resolution) > .01)) {
      this.app.renderer.resize(width, height, resolution);
      this.app.canvas.style.width = `${width}px`;
      this.app.canvas.style.height = `${height}px`;
    }
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    for (const fx of this.fxs.values()) fx.reveal?.destroy();
    for (const sprite of this.fxPool) sprite.destroy();
    this.fxPool.length = 0;
    for (const pack of this.packs.values()) this.dropPack(pack); // before the renderer goes: it frees them on the card
    this.packs.clear();
    this.loads.clear();
    this.scene?.book.destroy();
    this.press?.destroy();
    this.app.destroy(true, { children: true });
    this.echoSmokeDisposed = true; // Assets owns the two aura strips across battle sessions; only the frame views go.
    this.echoAura?.flat().forEach(t => t.destroy(false));
    for (const t of this.partTex.values()) t.destroy(true);
    this.partTex.clear();
    this.props.clear();
    this.emitters.length = 0;
    this.sprites.clear();
    this.fxs.clear();
    this.bolts.clear();
  }

  /** the frames of a file (loaded on first use; null until ready) */
  private pack(file: string, crisp = false): Pack | null {
    const key = crisp ? `${file}|crisp` : file;
    const pack = this.packs.get(key);
    if (pack) return pack;
    if (!this.failed.has(key)) void this.load(file, crisp);
    return null;
  }

  /** Board cell (CSS px) the next strips are sized for; the battle calls it before it loads. */
  fit(cell: number): void {
    this.cell = cell;
  }

  /** the copy a battle draws from: scripted layers use the unsmoothed one */
  loadForBattle(file: string): Promise<boolean> {
    return this.load(file, this.scripted.has(file));
  }

  /** everything this file draws is on the card: its DOM copy never needs to show */
  ready(file: string | undefined, crisp = false): boolean {
    return !!file && this.packs.has(crisp ? `${file}|crisp` : file);
  }

  /** Download, decode away from the main thread, keep only what is visible. False = missing (the DOM copy stays). */
  load(file: string, crisp = false): Promise<boolean> {
    const key = crisp ? `${file}|crisp` : file;
    let load = this.loads.get(key);
    if (!load) {
      this.failed.delete(key);
      load = this.build(file, crisp).then(pack => {
        if (this.destroyed) { this.dropPack(pack); return false; }
        this.packs.set(key, pack);
        return true;
      }).catch(() => {
        this.failed.add(key);
        this.loads.delete(key); // a retry may ask again
        return false;
      });
      this.loads.set(key, load);
    }
    return load;
  }

  private async build(file: string, crisp: boolean): Promise<Pack> {
    const [{ SPRITE_TRIM }, response] = await Promise.all([import('../../core/data/sprite-trim'), fetch(spriteUrl(file))]);
    if (!response.ok) throw new Error(`${file} ${response.status}`);
    const blob = await response.blob();
    if (this.decoding >= DECODING) await new Promise<void>(go => this.waiting.push(go));
    this.decoding++;
    let image: ImageBitmap | undefined;
    try {
      if (this.destroyed) throw new Error('closed');
      image = await createImageBitmap(blob);
      if (this.destroyed) throw new Error('closed');
      return await this.copyFrames(file, image, decodeTrim(SPRITE_TRIM[file] ?? ''), crisp);
    } finally {
      image?.close();
      this.decoding--;
      this.waiting.shift()?.();
    }
  }

  /** Draw the visible rectangle of every frame into tight pages on the card; the decoded image goes right after. */
  private async copyFrames(file: string, image: ImageBitmap, trims: Box[], crisp: boolean): Promise<Pack> {
    const { Container, Rectangle, RenderTexture, Sprite, Texture, ImageSource } = this.pixi;
    const sheet = SHEETS[file], defs = sheet ? [] : Object.values(FX).filter(d => d.file === file);
    const strip = defs[0]?.stripFrames ?? defs[0]?.frames ?? 1;
    const grid = sheet ? { cols: sheet.cols, rows: sheet.rows } : stripGrid(file, strip);
    const nearest = crisp || !!(sheet ?? defs[0])?.pixelated;
    const fw = image.width / grid.cols, fh = image.height / grid.rows;
    // drawn at different sizes by different effects: the largest decides
    const density = nearest || sheet || !defs.length ? 0 : Math.min(...defs.map(d => fw / fxWidthCells(d)));
    const scale = packScale(density, this.cellPx());
    const count = sheet ? grid.cols * grid.rows : strip;
    const small = defs.length ? fw / defs[0].w : 1; // a phone's copy has smaller frames than the effect table says
    const boxes: Box[] = Array.from({ length: count }, (_, i) => trims[i] ? scaleBox(trims[i], small, fw, fh) : { x: 0, y: 0, w: Math.floor(fw), h: Math.floor(fh) });
    // hero sheets and pixel art stay plain: small, and every pixel of them shows
    const press = sheet || nearest ? null : this.press;
    const packed = packFrames(boxes.map(b => ({ w: Math.ceil(b.w * scale), h: Math.ceil(b.h * scale) })), Math.min(4096, this.maxTex), sheet ? SHEET_GAP : 1, press ? 4 : 1);
    const pages = packed.pages.map(p => RenderTexture.create({ width: p.w, height: p.h, resolution: 1, antialias: false,
      scaleMode: nearest ? 'nearest' : 'linear',
      // drawn once from an image that is gone afterwards: the idle collector must never drop it
      autoGarbageCollect: false }));
    const fresh = new Set(pages);
    try {
      // an image over the card's size limit goes up in pieces of whole frames
      const pieces = new Map<string, { x: number; y: number; w: number; h: number; frames: { i: number; fx: number; fy: number }[] }>();
      for (let i = 0; i < count; i++) {
        if (!packed.at[i]) continue;
        const c = frameChunk(i % grid.cols, Math.floor(i / grid.cols), fw, fh, image.width, image.height, this.maxTex);
        const key = `${c.cx}|${c.cy}`;
        let piece = pieces.get(key);
        if (!piece) pieces.set(key, piece = { x: c.sx, y: c.sy, w: c.sw, h: c.sh, frames: [] });
        piece.frames.push({ i, fx: c.fx, fy: c.fy });
      }
      for (const piece of pieces.values()) {
        const whole = piece.w === image.width && piece.h === image.height;
        const part = whole ? image : await createImageBitmap(image, piece.x, piece.y, piece.w, piece.h);
        if (this.destroyed) { if (!whole) part.close(); throw new Error('closed'); }
        const source = new ImageSource({ resource: part, scaleMode: scale < 1 ? 'linear' : 'nearest', autoGarbageCollect: false });
        const cuts: Texture[] = [];
        try {
          for (let page = 0; page < pages.length; page++) {
            const sheetPage = new Container();
            for (const { i, fx, fy } of piece.frames) {
              const to = packed.at[i]!, box = boxes[i];
              if (to.page !== page) continue;
              const cut = new Texture({ source, frame: new Rectangle(fx + box.x, fy + box.y, box.w, box.h) });
              cuts.push(cut);
              const sprite = new Sprite(cut);
              sprite.position.set(to.x, to.y);
              sprite.scale.set(scale);
              sheetPage.addChild(sprite);
            }
            if (sheetPage.children.length) this.app.renderer.render({ container: sheetPage, target: pages[page], clear: fresh.delete(pages[page]) });
            sheetPage.destroy({ children: true });
          }
        } finally {
          cuts.forEach(t => t.destroy());
          source.destroy();
          if (!whole) part.close();
        }
      }
    } catch (error) {
      pages.forEach(p => p.destroy(true));
      throw error;
    }
    const kept = this.keep(pages, press), { sources } = kept;
    const frames = boxes.map((b, i) => {
      const at = packed.at[i];
      const orig = new Rectangle(0, 0, fw * scale, fh * scale);
      return at ? new Texture({ source: sources[at.page], frame: new Rectangle(at.x, at.y, b.w * scale, b.h * scale), orig,
        trim: new Rectangle(b.x * scale, b.y * scale, b.w * scale, b.h * scale) })
        : new Texture({ source: Texture.EMPTY.source, frame: new Rectangle(0, 0, 1, 1), orig, trim: new Rectangle(0, 0, 1, 1) });
    });
    return { frames, scale, density, ...kept };
  }

  /** The finished pages of a strip as they stay on the card: packed to a quarter where it can. */
  private keep(pages: RenderTexture[], press: CardPress | null): Pick<Pack, 'sources' | 'bytes' | 'pressed'> {
    const renderer = this.app.renderer as WebGLRenderer, plain = pages.reduce((n, p) => n + p.source.pixelWidth * p.source.pixelHeight * 4, 0);
    const pressed: WebGLTexture[] = [];
    try {
      if (press) for (const p of pages) pressed.push(press.press(renderer.texture.getGlSource(p.source).texture, p.source.pixelWidth, p.source.pixelHeight));
    } catch {
      for (const t of pressed.splice(0)) renderer.gl.deleteTexture(t); // out of memory, a lost card: the plain pages are there
    }
    if (press) this.settle();
    if (!pressed.length) return { sources: pages.map(p => p.source), bytes: plain, pressed };
    const sources = pages.map((p, i) => new this.pixi.ExternalSource({ resource: pressed[i], renderer, width: p.source.pixelWidth, height: p.source.pixelHeight }));
    pages.forEach(p => p.destroy(true));
    return { sources, bytes: plain / 4, pressed };
  }

  /** device pixels of one board cell */
  private cellPx(): number {
    return this.cell * this.app.renderer.resolution;
  }

  private dropPack(pack: Pack): void {
    pack.echo?.frames.forEach(t => t.destroy());
    pack.echo?.pages.forEach(p => p.destroy(true));
    for (const texture of pack.frames) texture.destroy();
    for (const source of pack.sources) source.destroy();
    for (const texture of pack.pressed) (this.app.renderer as WebGLRenderer).gl.deleteTexture(texture); // ours, not Pixi's
  }

  /** The frames of a sheet as an Echo, made the first time one shows (under the loading screen). `k` = sheet px → board px. */
  private echoFrames(pack: Pack, k: number): Texture[] {
    if (pack.echo) return pack.echo.frames;
    const { Rectangle, RenderTexture, Sprite, Texture } = this.pixi;
    const dye = this.echoDye(), edge = this.filters && new this.filters.OutlineFilter({ thickness: Math.min(ECHO_EDGE, 1.5 / k), color: 0xc0287a, alpha: .7, quality: .1 });
    const pages = pack.sources.map(source => {
      const page = RenderTexture.create({ width: source.pixelWidth, height: source.pixelHeight, resolution: 1, antialias: false, autoGarbageCollect: false });
      const all = new Texture({ source }), sprite = new Sprite(all);
      sprite.filters = edge ? [dye, edge] : [dye];
      this.app.renderer.render({ container: sprite, target: page });
      sprite.filters = null;
      sprite.destroy();
      all.destroy();
      return page;
    });
    dye.destroy();
    edge?.destroy();
    // each frame with the pixels its outline needs; the box it stands in stays the same
    const frames = pack.frames.map(t => {
      const page = pages[pack.sources.indexOf(t.source)];
      if (!page) return new Texture({ source: t.source, frame: t.frame.clone(), orig: t.orig.clone(), trim: t.trim?.clone() });
      const x = Math.max(0, t.frame.x - ECHO_EDGE), y = Math.max(0, t.frame.y - ECHO_EDGE);
      const w = Math.min(page.source.pixelWidth, t.frame.x + t.frame.width + ECHO_EDGE) - x, h = Math.min(page.source.pixelHeight, t.frame.y + t.frame.height + ECHO_EDGE) - y;
      const trim = t.trim ?? new Rectangle(0, 0, t.frame.width, t.frame.height);
      return new Texture({ source: page.source, frame: new Rectangle(x, y, w, h), orig: t.orig.clone(), trim: new Rectangle(trim.x + x - t.frame.x, trim.y + y - t.frame.y, w, h) });
    });
    pack.echo = { frames, pages };
    pack.bytes += pages.reduce((n, p) => n + p.source.pixelWidth * p.source.pixelHeight * 4, 0);
    return frames;
  }

  /** luminance → dark violet (white robe ≈ #6b47b3, mid tones near black); same read as the DOM .echo-actor filter */
  private echoDye(): ColorMatrixFilter {
    const dye = new this.pixi.ColorMatrixFilter();
    dye.matrix = [0.1316, 0.2583, 0.0502, 0, -0.02, 0.0867, 0.1702, 0.0331, 0, -0.02, 0.2153, 0.4226, 0.0821, 0, -0.01, 0, 0, 0, 1, 0];
    dye.alpha = .95;
    return dye;
  }

  /** Put these files on the card, drop what an earlier fight left, compile every draw path. No game events. */
  async prepareBattle(files: readonly string[], token: BattleLoadToken): Promise<void> {
    const want = new Set(files.map(f => this.scripted.has(f) ? `${f}|crisp` : f));
    for (const [key, pack] of this.packs) {
      // still needed, and as sharp as this window can show
      if (want.has(key) && packScale(pack.density, this.cellPx()) <= pack.scale * 1.1) continue;
      this.dropPack(pack);
      this.packs.delete(key);
      this.loads.delete(key);
    }
    const loaded = await Promise.all(files.map(f => this.loadForBattle(f)));
    if (token.cancelled || this.destroyed) return;
    if (loaded.includes(false)) throw new Error('A battle sheet did not reach the graphics card');
    const { Container, Graphics, RenderTexture, Sprite } = this.pixi;
    const warm = new Container();
    const target = RenderTexture.create({ width: 16, height: 16 });
    // first use of a shader stalls a frame: every filter a unit can get draws once here
    const looks = [new this.pixi.ColorMatrixFilter(), ...(this.filters ? [new this.filters.GlowFilter({ distance: 10, outerStrength: 2, quality: 0.2 })] : [])];
    try {
      for (const pack of this.packs.values()) {
        const sprite = new Sprite(pack.frames[0]);
        sprite.width = 2; sprite.height = 2;
        warm.addChild(sprite);
      }
      warm.addChild(new Graphics().rect(0, 0, 2, 2).fill(0xffffff));
      this.app.renderer.render({ container: warm, target });
      for (const child of warm.children) child.blendMode = 'add';
      if (this.bloom) warm.filters = [this.bloom];
      this.app.renderer.render({ container: warm, target });
      warm.filters = looks;
      this.app.renderer.render({ container: warm, target });
    } finally {
      warm.filters = null;
      warm.destroy({ children: true });
      looks.forEach(f => f.destroy());
      target.destroy(true);
    }
  }

  /** A one-off loading-screen barrier; never stall the GPU queue during normal combat. */
  finishPreparation(): void {
    if (this.destroyed) return;
    const gl = (this.app.renderer as unknown as { gl?: WebGLRenderingContext }).gl;
    if (gl?.isContextLost()) throw new Error('WebGL context lost during preparation');
    gl?.finish();
  }

  /** a unit's skill FX textures start loading when the unit first appears (its first cast is not drawn by the DOM) */
  private preloadFx(def: SheetDef): void {
    for (const n of sheetFxNames(def)) {
      const d = FX[n];
      if (!d) continue;
      this.pack(d.file, this.scripted.has(d.file));
      if (d.hitFx && FX[d.hitFx]) this.pack(FX[d.hitFx].file);
    }
  }

  private fxParent(f: PixiFx, front: boolean): Container {
    if (f.under) return front ? this.ultimateLayer : this.stage;
    if (f.track || FX[f.name].bakedBloom) return front ? this.ultimateCrisp : this.crispFx;
    return front ? this.ultimateOver : this.overFx;
  }

  /**
   * The FX for this frame (`now` = game clock). Returns the ids drawn (their DOM copy is hidden by the board).
   * Legacy one-shots finish after leaving the list; runtime-managed field views stop as soon as their owner removes them.
   */
  private drawFx(list: PixiFx[], cell: number, now: number): Set<number> {
    const drawn = new Set<number>();
    const seen = new Set<number>();
    for (const f of list) {
      seen.add(f.id);
      let s = this.fxs.get(f.id);
      if (!s) {
        if (!FX[f.name]) continue;
        const sprite = f.track ? this.fxPool.pop() ?? new this.pixi.Sprite() : new this.pixi.Sprite();
        sprite.visible = false;
        this.fxParent(f, !!this.focus && f.id > this.focus.afterId).addChild(sprite);
        s = { sprite, name: f.name, t0: now, seq: ++this.fxSeq, last: f, sparked: false };
        this.fxs.set(f.id, s);
      }
      s.last = f;
    }
    for (const [id, s] of this.fxs) {
      if (s.last.managed && !seen.has(id)) {
        s.reveal?.destroy(); this.retireFx(s.sprite, !!s.last.track); this.fxs.delete(id); continue;
      }
      const d = FX[s.name];
      const time = this.clock(`f${id}`, now, !!this.focus && id <= this.focus.afterId);
      const pose = fxPoseAt(d, time - s.t0 - (s.last.delayMs ?? 0) / 1000, !!s.last.loop, s.last.track);
      if (pose.done) {
        // Retain completed instances while the host still lists them; otherwise they restart as new one-shots.
        if (seen.has(id)) { s.sprite.visible = false; continue; }
        s.reveal?.destroy(); this.retireFx(s.sprite, !!s.last.track);
        this.fxs.delete(id);
        continue;
      }
      const pack = this.pack(d.file, !!s.last.track);
      const sp = s.sprite;
      if (!pack) {
        sp.visible = false;
        continue;
      }
      const f = s.last;
      const front = !!this.focus && id > this.focus.afterId;
      const parent = this.fxParent(f, front);
      if (sp.parent !== parent) parent.addChild(sp);
      const at = fxPlacement(d, cell, f.x, f.y, f.flip, f.angle, f.offset, (f.scale ?? 1) * (pose.scale ?? 1), f.stretch ?? 1);
      at.x += (pose.dx ?? 0) * (f.flip ? -1 : 1) / 100 * cell;
      at.y += (pose.dy ?? 0) * (f.motionY ?? 1) / 100 * cell;
      const tex = pack.frames[pose.frame] ?? pack.frames[0];
      // A per-instance cropped view reveals the original ribbon; cached/shared textures stay immutable.
      let shown = tex;
      if (f.track?.reveal && tex.trim) {
        const edge = Math.round(tex.orig.width * Math.max(.001, Math.min(1, pose.reveal ?? 1)));
        const crop = s.reveal ??= new this.pixi.Texture({ source: tex.source, frame: tex.frame.clone(), orig: tex.orig.clone(), trim: tex.trim.clone(), dynamic: true });
        crop.source = tex.source;
        crop.frame.copyFrom(tex.frame); crop.trim.copyFrom(tex.trim);
        crop.frame.width = crop.trim.width = Math.max(1, Math.min(tex.trim.width, edge - tex.trim.x));
        crop.update(); shown = crop;
      }
      sp.texture = shown;
      const piv = fxPivot(d, pose.frame);
      sp.anchor.set(piv[0], piv[1]);
      sp.position.set(at.x, at.y);
      sp.rotation = at.rotation;
      sp.scale.set(((at.flip ? -1 : 1) * at.width) / tex.orig.width, at.height / tex.orig.height);
      sp.alpha = pose.alpha;
      sp.blendMode = d.blend === 'add' || f.additive ? 'add' : 'normal';
      sp.zIndex = f.under ? Z_UNDER + s.seq : s.seq;
      sp.visible = pose.visible;
      // particles start with the FX (after its delay), at its pivot, mirrored with it
      if (!s.sparked && pose.visible) {
        s.sparked = true;
        for (const ref of d.particles ?? []) {
          const pd = particleDef(ref);
          if (pd) {
            const emitter = new Emitter(pd, at.x / cell, at.y / cell, at.flip, this.rng, f.loop ? Infinity : fxLength(d));
            this.emitterOwners.set(emitter, id);
            this.emitters.push(emitter);
          }
        }
      }
      if (seen.has(id)) drawn.add(id);
    }
    return drawn;
  }

  /** Recycle only bounded, action-owned choreography; legacy FX retain their play-out behavior. */
  private retireFx(sprite: Sprite, reusable: boolean): void {
    if (reusable && this.fxPool.length < 64) {
      sprite.visible = false;
      sprite.parent?.removeChild(sprite);
      this.fxPool.push(sprite);
    } else sprite.destroy();
  }

  /** projectiles: fly from → to on the game clock, impact frame on arrival; the same play-out rule as the FX */
  private drawBolts(list: PixiBolt[], cell: number, now: number): Set<number> {
    const drawn = new Set<number>();
    const seen = new Set<number>();
    for (const b of list) {
      seen.add(b.id);
      let s = this.bolts.get(b.id);
      if (!s) {
        if (!FX[b.name]) continue;
        const sprite = new this.pixi.Sprite();
        sprite.anchor.set(0.5, 0.5);
        sprite.visible = false;
        this.stage.addChild(sprite);
        s = { sprite, t0: now, last: b };
        this.bolts.set(b.id, s);
      }
      s.last = b;
    }
    for (const [id, s] of this.bolts) {
      const b = s.last;
      const d = FX[b.name];
      const time = this.clock(`b${id}`, now, !!this.focus && id <= this.focus.afterId);
      const pose = projectilePoseAt(d, b.flight / 1000, time - s.t0);
      if (pose.done) {
        s.sprite.destroy();
        this.bolts.delete(id);
        continue;
      }
      const pack = this.pack(d.file);
      if (!pack) {
        s.sprite.visible = false;
        continue;
      }
      const at = projectilePlacement(d, cell, b.from, b.to, pose.k);
      const sp = s.sprite;
      const parent = this.focus && id > this.focus.afterId ? this.ultimateLayer : this.stage;
      if (sp.parent !== parent) parent.addChild(sp);
      const tex = pack.frames[pose.frame] ?? pack.frames[0];
      sp.texture = tex;
      sp.position.set(at.x, at.y);
      sp.rotation = at.rotation;
      sp.scale.set(at.width / tex.orig.width, at.height / tex.orig.height);
      sp.blendMode = d.blend === 'add' ? 'add' : 'normal';
      sp.zIndex = Z_BOLT + id;
      sp.visible = true;
      if (seen.has(id)) drawn.add(id);
    }
    return drawn;
  }

  /**
   * Draw all units (and FX) for this display frame. `cell` = board cell size (px) · `now` = game clock (s) · `idleNow` =
   * real-time clock for the idle breath. Returns the ids actually drawn (their DOM sheet is hidden by the board).
   */
  draw(
    units: PixiUnit[],
    cell: number,
    now: number,
    idleNow: number,
    fx: PixiFx[] = [],
    bolts: PixiBolt[] = [],
    focus: UltimatePlayback | null = null,
    painter: ScenePainter | null = null,
    props: PixiProp[] = [],
  ): { units: Set<number>; fx: Set<number>; bolts: Set<number> } {
    this.cell = cell;
    this.focus = focus;
    this.ultimateShade.visible = !!focus;
    if (focus) {
      const { width, height } = this.app.screen;
      const bounds = `${width}|${height}|${this.stage.x}|${this.stage.y}`;
      if (this.shadeBounds !== bounds) {
        this.ultimateShade.clear().rect(-this.stage.x, -this.stage.y, width, height).fill({ color: 0x080505, alpha: .65 });
        this.shadeBounds = bounds;
      }
    }
    this.liveClocks.clear();
    const drawn = new Set<number>();
    const live = new Set<number>();
    for (const u of units) {
      const def = SHEETS[u.sheet];
      if (!def) continue;
      live.add(u.id);
      const pack = this.pack(u.sheet);
      let s = this.sprites.get(u.id);
      if (!s || s.sheet !== u.sheet) {
        if (s) this.dropUnit(s);
        const sprite = new this.pixi.Sprite();
        sprite.anchor.set(0.5, 1);
        this.stage.addChild(sprite);
        s = { sprite, clip: new UnitClip(def), sheet: u.sheet };
        this.sprites.set(u.id, s);
        this.preloadFx(def);
      }
      const held = !!focus && u.id !== focus.actor;
      const time = this.clock(`u${u.id}`, now, held), idle = this.clock(`i${u.id}`, idleNow, held);
      if (!held) s.clip.request(u.req, u.key, time, u.moving);
      const pose = held && s.pose ? s.pose : s.clip.pose(time, idle, u.moving, u.pace);
      s.pose = pose;
      if (!pack) {
        s.smoke?.forEach(p => p.visible = false);
        s.motes?.forEach(p => p.visible = false);
        s.sparks?.forEach(p => p.visible = false);
        s.sprite.visible = false;
        continue;
      }
      // same geometry as the DOM sheet: 165 % × cellW / 132 of a cell wide, feet 4 % above the cell bottom
      const geometry = unitGeometry(def, cell), k = geometry.k;
      const sx = u.flip ? -1 : 1;
      const sp = s.sprite;
      const parent = focus?.actor === u.id ? this.ultimateLayer : this.stage;
      if (sp.parent !== parent) parent.addChild(sp);
      const frames = u.look?.echo ? this.echoFrames(pack, k) : pack.frames;
      sp.texture = frames[pose.row * def.cols + pose.col] ?? frames[0];
      sp.scale.set(k * sx, k);
      sp.position.set(u.x + cell / 2 + pose.dx * k * sx, u.y + geometry.bottomY + pose.dy * k);
      sp.alpha = u.alpha * pose.opacity;
      sp.zIndex = u.z;
      sp.visible = sp.alpha > 0.001;
      this.applyLook(s, u, cell, idle);
      // Ground rings / smoke belong to the same side of the dimmer as their actor.
      for (const child of [s.rings, ...(s.smoke ?? []), ...(s.motes ?? [])]) if (child && child.parent !== parent) parent.addChild(child);
      drawn.add(u.id);
    }
    for (const [id, s] of this.sprites) {
      if (!live.has(id)) {
        this.dropUnit(s);
        this.sprites.delete(id);
      }
    }
    const fxDrawn = this.drawFx(fx, cell, now);
    const boltsDrawn = this.drawBolts(bolts, cell, now);
    this.drawParticles(cell, now);
    this.drawProps(props);
    this.drawScene(painter, cell);
    this.playback.retain(this.liveClocks);
    this.app.render();
    return { units: drawn, fx: fxDrawn, bolts: boltsDrawn };
  }

  private openScene(): NonNullable<PixiUnitLayer['scene']> {
    if (this.scene) return this.scene;
    const book = new InkBook(this.pixi, (name, frame) => {
      const file = FX[name]?.file, texture = file ? this.pack(file)?.frames[frame] : undefined;
      return texture && texture.source !== this.pixi.Texture.EMPTY.source ? texture : null;
    });
    const back = new PixiInk(book), front = new PixiInk(book);
    back.layer.zIndex = Z_UNDER - 1;
    front.layer.zIndex = Z_SCENE_OVER;
    this.stage.addChild(back.layer, front.layer);
    return this.scene = { book, back, front };
  }

  /** Sends the pictures a scene will use, so that none goes up in the middle of an attack. */
  warmScene(cuts: Iterable<Cut>): void {
    const { texture } = this.app.renderer as unknown as { texture: { initSource(source: TextureSource): void } };
    this.openScene().book.warm(cuts, source => texture.initSource(source));
  }

  private drawScene(painter: ScenePainter | null, cell: number): void {
    if (!painter) {
      if (this.scene) this.scene.back.layer.visible = this.scene.front.layer.visible = false;
      return;
    }
    const { back, front } = this.openScene(), k = cell / painter.unit, { width, height } = this.app.screen;
    for (const ink of [back, front]) ink.fit(k, -this.stage.x, -this.stage.y, width, height);
    if (painter.paint(back, front, height / k)) { back.finish(); front.finish(); }
  }

  private drawProps(list: PixiProp[]): void {
    if (!list.length && !this.props.size) return;
    const { book } = this.openScene(), seen = new Set<number>();
    for (const p of list) {
      seen.add(p.id);
      let sprite = this.props.get(p.id);
      if (!sprite) this.props.set(p.id, sprite = this.stage.addChild(new this.pixi.Sprite()));
      sprite.texture = book.cut(p.cut);
      sprite.position.set(p.x, p.y);
      sprite.scale.set(p.w / p.cut.w, p.h / p.cut.h);
      sprite.alpha = p.alpha;
      sprite.zIndex = p.z;
      sprite.visible = p.alpha > .001;
    }
    for (const [id, sprite] of this.props) if (!seen.has(id)) { sprite.destroy(); this.props.delete(id); }
  }

  private dropUnit(s: UnitGfx): void {
    s.sprite.destroy();
    s.rings?.destroy();
    s.smoke?.forEach(p => p.destroy());
    s.motes?.forEach(p => p.destroy());
    s.sparks?.forEach(p => p.destroy());
  }

  /** one white texture per particle shape (tinted per particle) */
  private shapeTex(shape: ParticleShape): Texture {
    let t = this.partTex.get(shape);
    if (t) return t;
    const g = new this.pixi.Graphics();
    if (shape === 'spark') {
      for (let i = 0; i < 4; i++) g.ellipse(32, 6, 32 - i * 6, 6 - i * 1.2).fill({ color: 0xffffff, alpha: 0.25 + i * 0.2 });
    } else if (shape === 'chunk') {
      g.poly([2, 0, 14, 3, 16, 12, 6, 16, 0, 9]).fill({ color: 0xffffff });
    } else if (shape === 'petal') {
      g.ellipse(10, 6, 10, 6).fill({ color: 0xffffff });
    } else {
      // soft round (dot / puff): stacked discs, brighter in the middle
      const r = shape === 'puff' ? 32 : 16;
      for (let i = 0; i < 6; i++) g.circle(r, r, r * (1 - i / 6)).fill({ color: 0xffffff, alpha: shape === 'puff' ? 0.12 : 0.2 });
    }
    t = this.app.renderer.generateTexture({ target: g, resolution: 1 });
    g.destroy();
    this.partTex.set(shape, t);
    return t;
  }

  /** step every emitter by the game clock (frozen → dt 0) and draw its particles from a sprite pool */
  private drawParticles(cell: number, now: number): void {
    const dt = Math.min(0.1, Math.max(0, now - this.lastNow));
    this.lastNow = now;
    let n = 0;
    for (let i = this.emitters.length - 1; i >= 0; i--) {
      const em = this.emitters[i];
      const owner = this.emitterOwners.get(em);
      if (em.duration === Infinity && (owner == null || !this.fxs.has(owner))) {
        this.emitters.splice(i, 1);
        continue;
      }
      em.step(this.focus && (this.emitterOwners.get(em) ?? 0) <= this.focus.afterId ? 0 : dt);
      if (em.done) {
        this.emitters.splice(i, 1);
        continue;
      }
      const tex = this.shapeTex(em.def.shape);
      for (const p of em.particles) {
        let sp = this.partSprites[n];
        if (!sp) {
          sp = new this.pixi.Sprite();
          sp.anchor.set(0.5);
          this.partLayer.addChild(sp);
          this.partSprites.push(sp);
        }
        n++;
        const parent = this.focus && (this.emitterOwners.get(em) ?? 0) > this.focus.afterId ? this.ultimateParticles : this.partLayer;
        if (sp.parent !== parent) parent.addChild(sp);
        sp.texture = tex;
        sp.tint = p.color;
        sp.blendMode = em.def.blend === 'normal' ? 'normal' : 'add';
        sp.alpha = Math.max(0, em.alphaOf(p));
        sp.position.set(p.x * cell, p.y * cell);
        const size = em.sizeOf(p) * cell;
        if (em.def.shape === 'spark') {
          // a streak along its flight, longer while fast
          const v = Math.hypot(p.vx, p.vy);
          sp.rotation = Math.atan2(p.vy, p.vx);
          sp.scale.set((size * (2 + Math.min(4, v * 0.35))) / tex.width, (size * 0.7) / tex.height);
        } else {
          sp.rotation = p.rot;
          sp.scale.set(size / tex.width, (size * (em.def.shape === 'petal' ? 0.6 : 1)) / tex.height);
        }
        sp.visible = true;
      }
    }
    for (let i = n; i < this.partSprites.length; i++) this.partSprites[i].visible = false;
  }

  /** Echo shadow aura: baked dark-flame loops (tools/vfx/echo_aura.py), back layer behind the body,
   *  front layer (wisps + embers) over it. Two owned sprites per Echo, frames sliced once from shared strips. */
  private drawEchoSmoke(s: UnitGfx, u: PixiUnit, cell: number, idleNow: number): void {
    const active = !!u.look?.echo && !!u.look.rings?.includes('echo');
    if (!active) { s.smoke?.forEach(p => p.visible = false); return; }
    if (!this.echoAura) {
      if (!this.echoSmokeLoading) {
        this.echoSmokeLoading = true;
        Promise.all(ECHO_AURA.files.map(f => this.pixi.Assets.load<Texture>(f))).then(strips => {
          if (this.echoSmokeDisposed) return;
          const { frames, w, h } = ECHO_AURA;
          this.echoAura = strips.map(t => Array.from({ length: frames }, (_, i) =>
            new this.pixi.Texture({ source: t.source, frame: new this.pixi.Rectangle(i * w, 0, w, h) })));
        }).catch(() => { /* Missing presentation art never blocks combat. */ });
      }
      return;
    }
    if (!s.smoke) s.smoke = this.echoAura.map(set => {
      const p = new this.pixi.Sprite(set[0]);
      p.anchor.set(.5, ECHO_AURA.feet);
      this.stage.addChild(p); return p;
    });
    const { frames, fps, cells } = ECHO_AURA;
    const frame = this.reduced ? 0 : Math.floor(idleNow * fps + u.id * 7) % frames;
    s.smoke.forEach((p, i) => {
      p.texture = this.echoAura![i][frame];
      p.position.set(u.x + cell / 2, u.y + cell * .96);
      p.width = cell * cells; p.height = p.width * ECHO_AURA.h / ECHO_AURA.w;
      p.alpha = (i ? .85 : 1) * u.alpha;
      p.zIndex = u.z + (i ? .03 : -.03); p.visible = p.alpha > .001;
    });
  }

  /** The rising motes of a six-star hero (`.unit.aura6::after`): eight tiny dots, white and rose. */
  private drawMotes(s: UnitGfx, u: PixiUnit, cell: number, idleNow: number): void {
    if (!u.look?.rings?.includes('aura6')) { s.motes?.forEach(p => p.visible = false); return; }
    s.motes ??= Array.from({ length: 8 }, (_, i) => {
      const p = new this.pixi.Sprite(this.shapeTex('dot'));
      p.anchor.set(.5);
      p.tint = i % 2 ? LOOK_COLORS.r6 : 0xffffff;
      this.stage.addChild(p);
      return p;
    });
    s.motes.forEach((p, i) => {
      const rise = ((this.reduced ? 0 : idleNow / 4.8) + i * .382 + u.id * .17) % 1;
      p.position.set(u.x + cell * (.2 + .6 * ((i * .618 + .13) % 1)), u.y + cell * (.9 - .7 * rise));
      p.width = p.height = cell * (i % 2 ? .05 : .042);
      p.alpha = .85 * (1 - rise) * Math.min(1, rise * 8) * u.alpha;
      p.zIndex = u.z + .02;
      p.visible = p.alpha > .001;
    });
  }

  /** the CSS state looks of the DOM `.unit`, drawn on the canvas (render/unit-look.ts) */
  private applyLook(s: UnitGfx, u: PixiUnit, cell: number, idleNow: number): void {
    this.drawEchoSmoke(s, u, cell, idleNow);
    this.drawMotes(s, u, cell, idleNow);
    const look = u.look;
    const sp = s.sprite;
    const px = cell / 56; // CSS px at the reference cell size (56 px)
    // broken: darkened sepia (brightness .6 sepia .6 hue −20°) + 2 px jitter every 0.2 s · untargetable: partly grey
    let tone: ColorMatrixFilter | undefined;
    if (!look?.echo && (look?.broken || look?.gray)) { // an Echo's sheet is dyed already
      tone = s.tone ??= new this.pixi.ColorMatrixFilter();
      const want = look.broken ? 'broken' : 'gray';
      if (s.filterKey?.split('|')[0] !== want) {
        tone.reset();
        if (look.broken) {
          tone.brightness(0.6, false);
          tone.sepia(true);
        } else {
          tone.desaturate();
        }
        tone.alpha = 0.6;
      }
      if (look.broken && !this.reduced) sp.position.x += (idleNow % 0.2 < 0.1 ? 0 : 2) * px;
    }
    // hit flash: the frame washes to white and back over FLASH game seconds
    if (u.hit != null && u.hit !== s.lastHit) {
      if (s.lastHit != null) s.flashAt = this.lastNow;
      s.lastHit = u.hit;
    }
    const fk = s.flashAt != null ? 1 - (this.lastNow - s.flashAt) / FLASH : 0;
    let flash: ColorMatrixFilter | undefined;
    if (fk > 0) {
      flash = s.flash ??= new this.pixi.ColorMatrixFilter();
      const w = (SHEETS[u.sheet]?.hitFlashStrength ?? .85) * fk;
      flash.matrix = [1 - w, 0, 0, 0, w, 0, 1 - w, 0, 0, w, 0, 0, 1 - w, 0, w, 0, 0, 0, 1, 0];
    }
    // state glow (buffed pulses)
    let glow: GlowFilter | undefined;
    if (look?.glow != null && this.filters) {
      glow = s.glow ??= new this.filters.GlowFilter({ distance: 10, outerStrength: 2, innerStrength: 0, color: look.glow, quality: 0.2 });
      glow.color = look.glow;
      const pulse = look.glowPulse && !this.reduced ? Math.abs(((idleNow / 0.9) % 2) - 1) : 1;
      glow.outerStrength = 1.4 + 1.6 * pulse;
    }
    const key = `${tone ? (look!.broken ? 'broken' : 'gray') : ''}|${flash ? 'f' : ''}|${glow ? 'g' : ''}`;
    if (key !== s.filterKey) {
      const list = [tone, flash, glow].filter((x): x is NonNullable<typeof x> => !!x);
      sp.filters = list.length ? list : null;
      s.filterKey = key;
    }
    // ground rings (under the sprite)
    const rkey = look?.rings?.length ? `${look.rings.join(',')}|${cell.toFixed(1)}` : '';
    if (rkey && !s.rings) {
      s.rings = new this.pixi.Graphics();
      this.stage.addChild(s.rings);
    }
    if (s.rings) {
      const g = s.rings;
      if (s.ringKey !== rkey) {
        g.clear();
        for (const r of look?.rings ?? []) {
          const b = RING_BOX[r];
          const rx = (b.w / 2) * cell;
          const ry = (b.h / 2) * cell;
          const cy = (b.cy - 1) * cell; // drawn around the cell bottom, the Graphics sits there
          if (r === 'aura5' || r === 'aura6') {
            const col = r === 'aura6' ? LOOK_COLORS.r6 : LOOK_COLORS.r5;
            g.ellipse(0, cy, rx * 1.15, ry * 1.25).fill({ color: col, alpha: 0.12 });
            g.ellipse(0, cy, rx, ry).fill({ color: col, alpha: 0.35 });
            g.ellipse(0, cy, rx, ry).stroke({ color: r === 'aura6' ? LOOK_COLORS.aura6Rim : LOOK_COLORS.aura5Rim, width: 2 * px, alpha: 1 });
          } else {
            const col = r === 'elite' ? LOOK_COLORS.r5 : r === 'rival' ? LOOK_COLORS.rival : LOOK_COLORS.gold;
            if (r === 'echo') {
              g.ellipse(0, cy, rx * 1.3, ry * 1.5).fill({ color: 0x07030c, alpha: .45 });
              g.ellipse(0, cy, rx, ry).stroke({ color: 0xc0287a, width: px, alpha: .45 });
            } else {
              g.ellipse(0, cy, rx + 3 * px, ry + 3 * px).stroke({ color: col, width: 4 * px, alpha: 0.25 });
              g.ellipse(0, cy, rx, ry).stroke({ color: col, width: 2 * px, alpha: 1 });
            }
          }
        }
        s.ringKey = rkey;
      }
      g.visible = !!rkey;
      g.position.set(u.x + cell / 2, u.y + cell);
      const aura = look?.rings?.some(r => r === 'aura5' || r === 'aura6');
      // star aura breathes (scale .94 → 1.04, opacity .75 → 1, 1.6 s alternate)
      const k = aura && !this.reduced ? Math.abs(((idleNow / 1.6) % 2) - 1) : 1;
      g.scale.set(aura ? 0.94 + 0.1 * k : 1);
      g.alpha = (aura ? 0.75 + 0.25 * k : 1) * u.alpha;
      g.zIndex = u.z - 0.02;
      this.drawEchoMotes(s, u, cell, px, idleNow);
    }
  }

  /** three violet sparks that climb from an Echo's ring */
  private drawEchoMotes(s: UnitGfx, u: PixiUnit, cell: number, px: number, idleNow: number): void {
    const on = !!u.look?.rings?.includes('echo');
    if (!on && !s.sparks) return;
    s.sparks ??= Array.from({ length: 3 }, () => this.stage.addChild(new this.pixi.Graphics().rect(0, 0, 1.5, 2).fill(0xa58ade)));
    const box = RING_BOX.echo;
    s.sparks.forEach((g, i) => {
      const rise = this.reduced ? .4 : (idleNow * .35 + i * .31 + u.id * .17) % 1;
      if (g.parent !== s.sprite.parent) s.sprite.parent?.addChild(g);
      g.visible = on;
      g.scale.set(px);
      g.position.set(u.x + cell / 2 + (i - 1) * box.w / 2 * cell * .6, u.y + cell + (box.cy - 1) * cell - rise * cell * .7);
      g.alpha = .4 * (1 - rise) * u.alpha;
      g.zIndex = u.z - 0.02;
    });
  }

  get cellSize(): number {
    return this.cell;
  }
}
