import { FX } from '../../core/data/sprites';
import { PixiFx, PixiUnitLayer } from './pixi-units';
import { PlaybackClocks } from './exclusive-playback';

/** the Pixi canvas must keep its CSS size on high-DPI screens (bug: 2× sprites shifted on Retina) */
describe('PixiUnitLayer canvas', () => {
  it('gives the packed sheets back to the graphics card once', () => {
    const layer = Object.create(PixiUnitLayer.prototype) as PixiUnitLayer;
    const frame = { destroy: jasmine.createSpy('frame.destroy') }, source = { destroy: jasmine.createSpy('source.destroy') };
    Object.assign(layer, {
      destroyed: false, fxs: new Map(), fxPool: [], app: { destroy: jasmine.createSpy('app.destroy') },
      packs: new Map([['sheet', { frames: [frame], sources: [source], scale: 1, density: 0 }]]), loads: new Map(),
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
