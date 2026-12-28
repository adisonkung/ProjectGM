import { Cut, FlatInk, FlatStrip, Ink, ScenePainter, Sheet, visibleSlice, wholeCut } from './ink';
import { clipBelow } from './pixi-ink';
import { PixiUnitLayer, sharpest, sharpness } from './pixi-units';
import { sealStoneBox } from './seal-stone';

const square = (color: string, size = 10): Cut => {
  const canvas = Object.assign(document.createElement('canvas'), { width: size, height: size });
  const g = canvas.getContext('2d')!;
  g.fillStyle = color;
  g.fillRect(0, 0, size, size);
  return wholeCut(canvas);
};

describe('scene painters', () => {
  it('a slice only covers what is visible of the frame', () => {
    const box = { x: 20, y: 10, w: 60, h: 30 };
    expect(visibleSlice(box, 100, 50, 0, 50)).toEqual({ sx: 0, sw: 30, x: .4, y: .2, w: .6, h: .6 });
    expect(visibleSlice(box, 100, 50, 80, 100)).toBeNull();
    expect(visibleSlice({ x: 0, y: 0, w: 0, h: 0 }, 100, 50, 0, 100)).toBeNull();
  });
  it('a floor cuts a turned picture straight', () => {
    const cut = clipBelow([[0, 0, 0], [10, 0, 1], [10, 10, 1], [0, 10, 0]], 4);
    expect(cut.map(p => p[1]).sort((a, b) => a - b)).toEqual([0, 0, 4, 4]);
    expect(clipBelow([[5, 0], [10, 5], [5, 10], [0, 5]], 7).length).toBe(5);
    expect(clipBelow([[0, 5], [1, 5], [1, 6]], 4)).toEqual([]);
  });

  /** the same little scene on both painters */
  const scene = (back: Ink, front: Ink, red: Cut, blue: Cut) => {
    back.picture(red, 0, 0, 40, 40);
    front.save();
    front.floor(20);
    front.picture(blue, 0, 10, 20, 20);     // y 10 … 30, cut off at 20
    front.restore();
    front.save();
    front.translate(30, 10);
    front.rotate(Math.PI / 2);
    front.scale(2);
    front.picture(blue, 0, 0, 5, 1);        // x 28 … 30, y 10 … 20
    front.restore();
    front.stamp('mote', 10, 30, 6, 6, '#00ff00', 1);
  };
  const expectScene = (at: (x: number, y: number) => number[]) => {
    const near = (x: number, y: number, want: number[]) => at(x, y).forEach((v, i) => expect(Math.abs(v - want[i])).withContext(`${x}, ${y} channel ${i}: ${v}`).toBeLessThan(12));
    near(5, 5, [255, 0, 0]);
    near(5, 15, [0, 0, 255]);
    near(5, 24, [255, 0, 0]);
    near(29, 15, [0, 0, 255]);
    near(33, 15, [255, 0, 0]);
    near(10, 30, [255, 255, 0]);            // light is added to what is there
  };
  it('the 2D canvas paints it', () => {
    const g = Object.assign(document.createElement('canvas'), { width: 40, height: 40 }).getContext('2d')!;
    const ink = new FlatInk(g, () => undefined, () => ({ w: 40, h: 40 }));
    scene(ink, ink, square('#ff0000'), square('#0000ff'));
    expectScene((x, y) => [...g.getImageData(x, y, 1, 1).data].slice(0, 3));
    ink.clear();
    expect(g.getImageData(5, 5, 1, 1).data[3]).toBe(0);
  });
  it('the 2D canvas lays a strip by its authored frame', () => {
    const g = Object.assign(document.createElement('canvas'), { width: 40, height: 40 }).getContext('2d')!;
    const strip: FlatStrip = { pages: [square('#ff0000', 5).image as HTMLCanvasElement], boxes: [{ x: 5, y: 5, w: 5, h: 5 }], at: [{ page: 0, x: 0, y: 0 }], size: { w: 10, h: 10 } };
    new FlatInk(g, name => name === 'a' ? strip : undefined, () => ({ w: 40, h: 40 })).strip('a', 0, 0, 0, 40, 40);
    expect(g.getImageData(10, 10, 1, 1).data[3]).toBe(0);
    expect(g.getImageData(30, 30, 1, 1).data[0]).toBe(255);
  });
  it('the graphics card paints the same, and forgets the frame before', async () => {
    const host = document.createElement('div');
    host.style.cssText = 'position:fixed;left:0;top:0;width:40px;height:40px';
    document.body.appendChild(host);
    try {
      const layer = await PixiUnitLayer.create(host, 40, 40);
      if (!layer) return pending('no WebGL in this browser');
      const { gl, resolution } = (layer as unknown as { app: { renderer: { gl: WebGL2RenderingContext; resolution: number } } }).app.renderer;
      const red = square('#ff0000'), blue = square('#0000ff');
      let full = true;
      const painter: ScenePainter = { unit: 1, paint: (back: Ink & Sheet, front: Ink & Sheet) => {
        back.clear(); front.clear();
        if (full) scene(back, front, red, blue); else back.picture(blue, 0, 0, 4, 4);
        return true;
      } };
      const at = (x: number, y: number) => {
        const p = new Uint8Array(4);
        gl.readPixels(Math.floor((x + .5) * resolution), Math.floor((40 - y - .5) * resolution), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p);
        return [...p];
      };
      layer.warmScene([red, blue]);
      layer.draw([], 1, 0, 0, [], [], null, painter);
      expectScene((x, y) => at(x, y).slice(0, 3));
      full = false;
      layer.draw([], 1, .05, .05, [], [], null, painter);
      expect(at(2, 2).slice(0, 3)).toEqual([0, 0, 255]);
      expect(at(20, 20)[3]).toBe(0);
      expect(at(5, 15)[3]).toBe(0);
      layer.draw([], 1, .1, .1);              // the stage is gone
      expect(at(2, 2)[3]).toBe(0);
      layer.destroy();
    } finally {
      host.remove();
    }
  });
  it('a stone stands centred in its cell with the foot inside it', () => {
    const { x, y, w, h } = sealStoneBox(100, 200, 100);
    expect(x + w / 2).toBeCloseTo(150, 6);
    expect(y + h).toBeGreaterThan(290);
    expect(y).toBeLessThan(160);
  });
  it('a slow device gets fewer pixels, never fewer than the hero sheets have', () => {
    expect(sharpness(2, 0, 90)).toBe(2);
    expect(sharpness(2, 2, 90)).toBeCloseTo(1.28, 6);
    expect(90 * sharpness(1, 3, 90)).toBeCloseTo(78, 6);
    expect(sharpness(1, 3, 50)).toBe(1);
    expect(sharpness(1.5, 3, 0)).toBe(.75);
  });
  it('never draws more pixels than the screen has', () => {
    const dpr = Object.getOwnPropertyDescriptor(window, 'devicePixelRatio');
    const host = { clientWidth: 1388, getBoundingClientRect: () => ({ width: 844 }) } as unknown as HTMLElement;
    try {
      Object.defineProperty(window, 'devicePixelRatio', { configurable: true, get: () => 3 });
      expect(1388 * sharpest(host)).toBeCloseTo(844 * 3, 6);
      expect(sharpest({ clientWidth: 1440, getBoundingClientRect: () => ({ width: 1440 }) } as unknown as HTMLElement)).toBe(2);
      Object.defineProperty(window, 'devicePixelRatio', { configurable: true, get: () => 1 });
      expect(sharpest({ clientWidth: 0, getBoundingClientRect: () => ({ width: 0 }) } as unknown as HTMLElement)).toBe(1);
    } finally {
      if (dpr) Object.defineProperty(window, 'devicePixelRatio', dpr);
      else delete (window as { devicePixelRatio?: number }).devicePixelRatio;
    }
  });
});
