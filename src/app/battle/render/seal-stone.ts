import { Cut, wholeCut } from './ink';

/**
 * The stones Regulus is sealed in, as pictures for the battle canvas. Same looks as `.royal-stone` in the board styles
 * (which draws them where there is no graphics card): lit rim, dull while broken, a stump once spent.
 */
export type StoneLook = 'lit' | 'broken' | 'spent';
/** width and height of the pictures, and how many of their pixels one CSS pixel covers on a usual board */
const W = 186, H = 352, PER_PX = 2.8, PAD = 40;
/** the box of `.royal-stone` in cells, the picture stands centred on its lower edge */
const TALL = 1.41, WIDE = TALL * W / H, TOP = -.43;

const files = ['/regulus/seal.webp', '/regulus/energy.webp'];
const images: (HTMLImageElement | undefined)[] = [];
const cuts = new Map<string, Cut>();

/** Null until its picture has arrived. */
export function sealStone(energy: boolean, look: StoneLook): Cut | null {
  const image = images[+energy] ??= Object.assign(new Image(), { src: files[+energy] }), key = look + energy;
  if (!image.complete || !image.naturalWidth) return null;
  let cut = cuts.get(key);
  if (!cut) cuts.set(key, cut = wholeCut(look === 'lit' ? lit(image, energy) : dull(image, look)));
  return cut;
}
export function allSealStones(): Cut[] {
  return [false, true].flatMap(energy => (['lit', 'broken', 'spent'] as const).map(look => sealStone(energy, look))).filter((c): c is Cut => !!c);
}
/** where the picture (with the room for its rim light) goes for a unit whose cell begins at (x, y) */
export function sealStoneBox(x: number, y: number, cell: number): { x: number; y: number; w: number; h: number } {
  const k = WIDE * cell / W;
  return { x: x + cell / 2 - (W / 2 + PAD) * k, y: y + TOP * cell - PAD * k, w: (W + 2 * PAD) * k, h: (H + 2 * PAD) * k };
}

function sheet(): CanvasRenderingContext2D {
  const canvas = document.createElement('canvas');
  canvas.width = W + 2 * PAD;
  canvas.height = H + 2 * PAD;
  return canvas.getContext('2d')!;
}
function lit(image: HTMLImageElement, energy: boolean): HTMLCanvasElement {
  // a canvas shadow of 2σ is a CSS drop shadow of σ
  const rim = sheet(), all = sheet();
  rim.shadowColor = energy ? '#ff9e13b0' : '#ff652266';
  rim.shadowBlur = 2 * (energy ? 8 : 5) * PER_PX;
  rim.drawImage(image, PAD, PAD, W, H);
  all.shadowColor = '#180512';
  all.shadowBlur = 2 * 3 * PER_PX;
  all.shadowOffsetY = 3 * PER_PX;
  all.drawImage(rim.canvas, 0, 0);
  return all.canvas;
}
function dull(image: HTMLImageElement, look: 'broken' | 'spent'): HTMLCanvasElement {
  const g = sheet(), [grey, light] = look === 'spent' ? [.8, .65] : [.7, .85], from = look === 'spent' ? .82 * H : 0;
  g.drawImage(image, 0, from, W, H - from, PAD, PAD + from, W, H - from);
  const pixels = g.getImageData(0, 0, W + 2 * PAD, H + 2 * PAD), d = pixels.data;
  for (let i = 0; i < d.length; i += 4) {
    const y = .2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2];
    for (let k = 0; k < 3; k++) d[i + k] = (d[i + k] * (1 - grey) + y * grey) * light;
  }
  g.putImageData(pixels, 0, 0);
  return g.canvas;
}
