import LAYOUT_JSON from './island/sky-city-layout.json';
import { sceneArt } from './small-art';

type XY = [number, number];
type Box = [number, number, number, number];
interface Asset {
  file: string;
  box: Box;
}
interface PlotLayout {
  hit: Box;
  plate: XY;
  focus: XY;
  front: string;
  work?: XY[];
  art?: Asset & { depth: number };
}
interface Layout {
  world: { w: number; h: number };
  spawn: string;
  plots: Record<string, PlotLayout>;
  nodes: Record<string, XY>;
  edges: [string, string][];
  spire: Asset;
  masks: Record<'alchemy' | 'crystals', Asset>;
  fx: {
    towerGate: XY; spireTip: XY; spireRing: Box; spireAura: XY;
    fountains: XY[]; forgeSmoke: XY[]; forgeFire: XY; templeHalo: XY;
  };
  airships: Record<'merchant' | 'berth', Box>;
}

const layout = LAYOUT_JSON as unknown as Layout;
const artDir = 'island/aurora_city';
/** paintings have a lighter copy for touch devices, the masks are small files already */
const path = (file: string) => (file.endsWith('.webp') ? sceneArt(artDir + '/' + file) : artDir + '/' + file);
export const SKY_PAD = { top: 110, bottom: 150 };
export const SKY_WORLD = { w: layout.world.w, h: layout.world.h + SKY_PAD.top + SKY_PAD.bottom };

export interface SkyArtLayer { src: string; x: number; y: number; w: number; h: number }
export interface SkyCityPlot {
  id: string;
  hit: Omit<SkyArtLayer, 'src'>;
  plate: { x: number; y: number };
  focus: { x: number; y: number };
  front: string;
  work: { x: number; y: number }[];
  art: (SkyArtLayer & { z: number }) | null;
}

const y = (v: number) => v + SKY_PAD.top;
const pt = ([x, py]: XY) => ({ x, y: y(py) });
const box = ([x, py, w, h]: Box) => ({ x, y: y(py), w, h });
const layer = (asset: Asset): SkyArtLayer => ({ src: path(asset.file), ...box(asset.box) });

export const SKY_PLOTS: Record<string, SkyCityPlot> = Object.fromEntries(
  Object.entries(layout.plots).map(([id, p]) => [id, {
    id, hit: box(p.hit), plate: pt(p.plate), focus: pt(p.focus), front: p.front,
    work: (p.work ?? []).map(pt),
    art: p.art ? { ...layer(p.art), z: y(p.art.depth) } : null,
  }]),
);

export const SKY_BASE: SkyArtLayer = { src: path('base.webp'), x: 0, y: y(0), ...layout.world };
export const SKY_SPIRE = layer(layout.spire);
export const SKY_NODES = Object.fromEntries(Object.entries(layout.nodes).map(([id, p]) => [id, pt(p)]));
export const SKY_EDGES = layout.edges;
export const SKY_SPAWN = layout.spawn;

const [ringX, ringY, rx, ry] = layout.fx.spireRing;
export const SKY_FX = {
  towerGate: pt(layout.fx.towerGate),
  spireTip: pt(layout.fx.spireTip),
  spireRing: { x: ringX, y: y(ringY), rx, ry },
  spireAura: pt(layout.fx.spireAura),
  fountains: layout.fx.fountains.map(pt),
  forgeSmoke: layout.fx.forgeSmoke.map(pt),
  forgeFire: pt(layout.fx.forgeFire),
  templeHalo: pt(layout.fx.templeHalo),
};
export const SKY_AIRSHIPS = { merchant: box(layout.airships.merchant), berth: box(layout.airships.berth) };
export const SKY_MASKS = { alchemy: layer(layout.masks.alchemy), crystals: layer(layout.masks.crystals) };

export const SKY_LAYERS = {
  sky: path('night-sky.webp'),
  aurora: path('aurora-curtain.webp'),
  veil: path('aurora.webp'),
  bank: path('cloud-bank.webp'),
  fog: path('foreground-fog.webp'),
  whaleBody: path('rig/whale-body-outline.webp'),
  whaleTail: path('rig/whale-tail.webp'),
  whaleFinFront: path('rig/whale-fore.webp'),
  whaleFinBack: path('rig/whale-rear.webp'),
  foxBody: path('rig/fox-body.webp'),
  foxTail: path('rig/fox-tails.webp'),
  foxWing: path('rig/fox-wing.webp'),
  foxWingBack: path('rig/fox-wing-far.webp'),
};

export const SKY_HERO_SCALE = 0.54;
export const SKY_ZOOM = { min: 0.65, start: 0.82, max: 1.5 };

export const SKY_CITY_ASSETS: readonly string[] = [
  SKY_BASE.src, SKY_SPIRE.src,
  ...Object.values(SKY_PLOTS).flatMap(p => p.art ? [p.art.src] : []),
  ...Object.values(SKY_MASKS).map(m => m.src),
  ...Object.values(SKY_LAYERS),
];
