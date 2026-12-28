import { FX } from '../../core/data/sprites';
import { PixiFx, PixiUnit, PixiUnitLayer } from './pixi-units';
import { PlaybackClocks } from './exclusive-playback';

/** the Pixi canvas must keep its CSS size on high-DPI screens (bug: 2× sprites shifted on Retina) */
describe('PixiUnitLayer canvas', () => {
  it('gives the packed sheets back to the graphics card once', () => {
    const layer = Object.create(PixiUnitLayer.prototype) as PixiUnitLayer;
    const frame = { destroy: jasmine.createSpy('frame.destroy') }, source = { destroy: jasmine.createSpy('source.destroy') };
    Object.assign(layer, {
      destroyed: false, fxs: new Map(), fxPool: [], app: { destroy: jasmine.createSpy('app.destroy') },
      packs: new Map([['sheet', { frames: [frame], sources: [source], scale: 1, density: 0, bytes: 4, pressed: [] }]]), loads: new Map(),
      partTex: new Map(), emitters: [], sprites: new Map(), bolts: new Map(), props: new Map(),
    });
    layer.destroy(); layer.destroy();
    expect(frame.destroy).toHaveBeenCalledTimes(1);
    expect(source.destroy).toHaveBeenCalledTimes(1);
  });
  it('keeps the authored frame box while only the visible part of a strip stays on the card', async () => {
    const host = document.createElement('div');
    document.body.appendChild(host);
    try {
      const layer = await PixiUnitLayer.create(host, 320, 180);
      if (!layer) return pending('no WebGL in this browser');
      const file = 'fx-fei-s1-plume.png', def = Object.values(FX).find(d => d.file === file)!;
      layer.fit(400); // a huge cell: nothing shrinks
      expect(layer.ready(file)).toBeFalse();
      expect(await layer.load(file)).toBeTrue();
      expect(layer.ready(file)).toBeTrue();
      const pack = (layer as unknown as { packs: Map<string, { frames: { orig: { width: number; height: number } }[]; sources: { width: number; height: number }[] }> }).packs.get(file)!;
      expect(pack.frames.length).toBe(def.stripFrames ?? def.frames);
      for (const frame of pack.frames) expect([frame.orig.width, frame.orig.height]).toEqual([def.w, def.h]);
      const kept = pack.sources.reduce((n, s) => n + s.width * s.height, 0);
      expect(kept).toBeLessThan(pack.frames.length * def.w * def.h * .8);
      layer.destroy();
    } finally {
      host.remove();
    }
  });
  it('packs a strip to a quarter on a real card and goes on drawing without a complaint', async () => {
    const host = document.createElement('div');
    document.body.appendChild(host);
    const P = WebGL2RenderingContext.prototype, real = P.getParameter;
    // this test machine has no graphics card: it says so, and packing would be left out
    spyOn(P, 'getParameter').and.callFake(function (this: WebGL2RenderingContext, k: number) { return k === 0x9246 ? 'Some Card' : real.call(this, k); });
    try {
      const layer = await PixiUnitLayer.create(host, 320, 180);
      if (!layer) return pending('no WebGL in this browser');
      const inside = layer as unknown as { press: object | null; app: { renderer: { gl: WebGL2RenderingContext } }; packs: Map<string, { bytes: number; sources: { pixelWidth: number; pixelHeight: number }[] }> };
      if (!inside.press) return pending('no packed pictures in this browser');
      layer.fit(400);
      const file = 'fx-fei-s1-plume.png', name = Object.keys(FX).find(n => FX[n].file === file)!;
      expect(await layer.load(file)).toBeTrue();
      const pack = inside.packs.get(file)!;
      expect(pack.bytes).toBe(pack.sources.reduce((n, s) => n + s.pixelWidth * s.pixelHeight, 0));
      const fx: PixiFx = { id: 1, name, x: 100, y: 60, angle: 0, flip: false, under: false };
      layer.draw([], 56, 0, 0, [fx]);
      expect([...layer.draw([], 56, .1, 0, [fx]).fx]).toEqual([1]);
      expect(inside.app.renderer.gl.getError()).toBe(0);
      layer.destroy();
    } finally {
      host.remove();
    }
  });
  it('dyes the sheet of an Echo once instead of filtering every Echo on every frame', async () => {
    const host = document.createElement('div');
    document.body.appendChild(host);
    try {
      const layer = await PixiUnitLayer.create(host, 320, 180);
      if (!layer) return pending('no WebGL in this browser');
      expect(await layer.load('hero-kael.png')).toBeTrue();
      const unit: PixiUnit = { id: 3, sheet: 'hero-kael.png', x: 100, y: 60, flip: true, z: 20, alpha: 1, req: { anim: 'idle' } as PixiUnit['req'], key: 0, moving: false, look: { echo: true, rings: ['echo'] } };
      expect([...layer.draw([unit], 56, 0, 0).units]).toEqual([3]);
      layer.draw([unit], 56, .1, .1);
      type Frame = { frame: { width: number }; orig: { width: number; height: number }; source: object };
      const inside = layer as unknown as { sprites: Map<number, { sprite: { filters: unknown; texture: Frame } }>; packs: Map<string, { frames: Frame[]; echo?: { frames: Frame[] } }> };
      const { sprite } = inside.sprites.get(3)!, pack = inside.packs.get('hero-kael.png')!;
      expect(sprite.filters ?? []).toEqual([]);
      expect(pack.echo!.frames).toContain(sprite.texture);
      const i = pack.echo!.frames.indexOf(sprite.texture);
      expect(sprite.texture.source).not.toBe(pack.frames[i].source);
      expect([sprite.texture.orig.width, sprite.texture.orig.height]).toEqual([pack.frames[i].orig.width, pack.frames[i].orig.height]);
      expect(sprite.texture.frame.width).toBeGreaterThan(pack.frames[i].frame.width); // room for the outline
      layer.destroy();
    } finally {
      host.remove();
    }
  });
  it('a sheet that did not arrive leaves the DOM copy in charge and may be asked for again', async () => {
    const host = document.createElement('div');
    document.body.appendChild(host);
    try {
      const layer = await PixiUnitLayer.create(host, 320, 180);
      if (!layer) return pending('no WebGL in this browser');
      const get = spyOn(window, 'fetch').and.returnValue(Promise.resolve(new Response('', { status: 404 })));
      expect(await layer.load('fx-aren-s1-cut.png')).toBeFalse();
      expect(layer.ready('fx-aren-s1-cut.png')).toBeFalse();
      expect(await layer.load('fx-aren-s1-cut.png')).toBeFalse();
      expect(get).toHaveBeenCalledTimes(2);
      layer.destroy();
    } finally {
      host.remove();
    }
  });
  it('dims the whole canvas during an Ultimate when it starts left of and above the board', async () => {
    const host = document.createElement('div');
    document.body.appendChild(host);
    try {
      const layer = await PixiUnitLayer.create(host, 320, 180);
      if (!layer) return pending('no WebGL in this browser');
      const { ultimateShade } = layer as unknown as { ultimateShade: { getBounds(): { minX: number; minY: number; maxX: number; maxY: number } } };
      for (const x of [40, 24]) {   // the margin can change on its own
        layer.setOrigin(x, 10);
        layer.draw([], 56, 0, 0, [], [], { actor: 7, afterId: 10 });
        const { minX, minY, maxX, maxY } = ultimateShade.getBounds();
        expect([minX, minY, maxX, maxY]).toEqual([0, 0, 320, 180]);
        expect((layer as unknown as { stage: { x: number } }).stage.x).toBe(x);
      }
      layer.destroy();
    } finally {
      host.remove();
    }
  });
  it('on a 2× screen the canvas renders at 2× pixels but stays the board size in CSS', async () => {
    const dpr = Object.getOwnPropertyDescriptor(window, 'devicePixelRatio');
    Object.defineProperty(window, 'devicePixelRatio', { configurable: true, get: () => 2 });
    const host = document.createElement('div');
    document.body.appendChild(host);
    try {
      const layer = await PixiUnitLayer.create(host, 320, 180);
      if (!layer) return pending('no WebGL in this browser');
      const canvas = host.querySelector('canvas')!;
      expect(canvas.width).toBe(640);
      expect(canvas.style.width).toBe('320px');
      expect(canvas.style.height).toBe('180px');
      layer.resize(400, 200);
      expect(canvas.width).toBe(800);
      expect(canvas.style.width).toBe('400px');
      expect(canvas.getBoundingClientRect().width).toBeCloseTo(400, 0);
      layer.draw([], 56, 0, 0, [], [], { actor: 7, afterId: 10 });
      const scene = layer as unknown as { ultimateShade: { visible: boolean; zIndex: number }; ultimateLayer: { zIndex: number } };
      expect(scene.ultimateShade.visible).toBeTrue();
      expect(scene.ultimateLayer.zIndex).toBeGreaterThan(scene.ultimateShade.zIndex);
      expect(host.querySelectorAll('canvas').length).toBe(1);
      layer.draw([], 56, .05, .05);
      expect(scene.ultimateShade.visible).toBeFalse();
      layer.destroy();
    } finally {
      if (dpr) Object.defineProperty(window, 'devicePixelRatio', dpr);
      else delete (window as { devicePixelRatio?: number }).devicePixelRatio;
      host.remove();
    }
  });
});


describe('Pixi one-shot ownership', () => {
  it('never restarts a completed ascending arrow while the host retains its ID for cleanup', () => {
    const layer = Object.create(PixiUnitLayer.prototype) as {
      fxs: Map<number, unknown>; drawFx(list: PixiFx[], cell: number, now: number): Set<number>;
    };
    const view: PixiFx = { id: 1, name: 'sw-ult-ascent', x: 0, y: 0, flip: false, angle: 0, under: false };
    Object.assign(layer, { playback: new PlaybackClocks(), liveClocks: new Set(), focus: null });
    const sprite = { visible: true, destroy: jasmine.createSpy('destroy') };
    layer.fxs = new Map([[1, { sprite, name: view.name, t0: 0, seq: 1, last: view, sparked: true }]]);
    layer.drawFx([view], 56, 0.51);
    expect(sprite.visible).toBeFalse();
    expect(layer.fxs.size).toBe(1);
    layer.drawFx([view], 56, 0.55);
    expect(sprite.destroy).not.toHaveBeenCalled();
    layer.drawFx([], 56, 0.6);
    expect(layer.fxs.size).toBe(0);
    expect(sprite.destroy).toHaveBeenCalledTimes(1);
  });
});

describe('scripted FX sprite reuse', () => {
  it('recycles bounded owned sprites, detaches them immediately, and keeps legacy disposal unchanged', () => {
    const layer=Object.create(PixiUnitLayer.prototype) as {fxPool:unknown[];retireFx(sprite:unknown,reusable:boolean):void};
    layer.fxPool=[];
    const sprites=Array.from({length:65},()=>({visible:true,parent:{removeChild:jasmine.createSpy()},destroy:jasmine.createSpy()}));
    sprites.forEach(s=>layer.retireFx(s,true));
    expect(layer.fxPool.length).toBe(64);
    expect(sprites[0].visible).toBeFalse();expect(sprites[0].parent.removeChild).toHaveBeenCalledWith(sprites[0]);
    expect(sprites[64].destroy).toHaveBeenCalledTimes(1);
    const legacy={destroy:jasmine.createSpy()};layer.retireFx(legacy,false);expect(legacy.destroy).toHaveBeenCalledTimes(1);
  });
});
