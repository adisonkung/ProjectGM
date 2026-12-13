/**
 * Particle presets (Pixi renderer only — the DOM board ignores them). An FX names the presets it carries
 * (`FxDef.particles`); they spawn at the FX's pivot on the board when the FX starts and run on the board's game clock
 * (frozen by pause / hit-stop, × battle speed). Units: board cells and seconds; angles in degrees (0 = right,
 * −90 = up), mirrored for a left-facing FX. Logic: `battle/render/particles.ts`.
 */
export type ParticleShape = 'spark' | 'dot' | 'chunk' | 'puff' | 'petal';

export interface ParticleDef {
  /** burst size at spawn */
  count: number;
  /** continuous emission (particles / s) for `duration` s (default: the FX's own length) */
  rate?: number;
  duration?: number;
  /** life (s) [min, max] */
  life: [number, number];
  /** start speed (cells / s) [min, max] */
  speed: [number, number];
  /** launch direction range (deg) */
  angle: [number, number];
  /** cells / s² (+ = down) */
  gravity: number;
  /** velocity kept per second (0.2 = loses 80 % a second) */
  drag?: number;
  /** start size (cells) [min, max] · size at the end of life × sizeEnd */
  size: [number, number];
  sizeEnd?: number;
  colors: number[];
  /** alpha at the end of life (fades linearly from 1) */
  alphaEnd?: number;
  blend?: 'add' | 'normal';
  shape: ParticleShape;
  /** spawn box around the point (cells) [width, height] */
  area?: [number, number];
  /** rotation speed (deg / s) [min, max] (chunks / petals) */
  spin?: [number, number];
}

/** a preset reference on an FX: name + optional tint / amount */
export type ParticleRef = string | { name: string; colors?: number[]; count?: number; scale?: number; duration?: number };

export const PARTICLES: Record<string, ParticleDef> = {
  /** Short-lived living qi motes; emission ends with the held charge, then drains inside its fade. */
  'jade-qi': {
    count: 8, rate: 24, life: [0.24, 0.4], speed: [1.2, 3.2], angle: [-120, -60], gravity: -0.6, drag: 0.5,
    size: [0.025, 0.06], sizeEnd: 0.2, colors: [0xeaffd7, 0x82eeb2, 0xffdc8a],
    blend: 'add', shape: 'dot', area: [1.5, 0.2],
  },
  /** Ice-field snow and low mist: game-clock emission owned by the persistent FX. */
  'frost-drift': {
    count: 14, rate: 24, life: [0.8, 1.8], speed: [0.2, 0.7], angle: [-155, -25], gravity: -0.12, drag: 0.7,
    size: [0.025, 0.065], sizeEnd: 0.2, colors: [0xeaffff, 0x9ee8ff, 0xc4dfff],
    blend: 'add', shape: 'chunk', area: [3.2, 1.1], spin: [-100, 100],
  },
  'frost-mist': {
    count: 3, rate: 5, life: [0.8, 1.5], speed: [0.15, 0.35], angle: [-170, -10], gravity: -0.08, drag: 0.5,
    size: [0.22, 0.4], sizeEnd: 1.7, colors: [0x78bbdf, 0x9ddcec],
    blend: 'normal', shape: 'puff', area: [3.1, 0.65],
  },
  'frost-eruption': {
    count: 24, life: [0.35, 0.8], speed: [0.8, 2.8], angle: [-140, -40], gravity: 2.8, drag: 0.4,
    size: [0.035, 0.1], sizeEnd: 0.3, colors: [0xf0ffff, 0x6ddaff, 0xb0f4ff],
    blend: 'add', shape: 'chunk', area: [1.8, 0.3], spin: [-240, 240],
  },
  'frost-shatter': {
    count: 60, life: [0.35, 0.85], speed: [1.4, 4.5], angle: [-175, -5], gravity: 5, drag: 0.25,
    size: [0.04, 0.14], sizeEnd: 0.1, colors: [0xffffff, 0x7de1ff, 0xafd2ff],
    blend: 'add', shape: 'chunk', area: [3, 0.9], spin: [-360, 360],
  },
  /** hit sparks: thin streaks flying out of the contact point */
  sparks: {
    count: 12, life: [0.18, 0.38], speed: [5, 11], angle: [-180, 180], gravity: 10, drag: 0.05,
    size: [0.1, 0.16], sizeEnd: 0.4, colors: [0xfff1b8, 0xffc35a, 0xff8a3a], blend: 'add', shape: 'spark',
  },
  /** embers bursting out of a heavy blow */
  embers: {
    count: 22, life: [0.5, 1.1], speed: [2.5, 7], angle: [-160, -20], gravity: 3, drag: 0.25,
    size: [0.06, 0.12], sizeEnd: 0.3, colors: [0xffe08a, 0xff9a3c, 0xff5a2a], blend: 'add', shape: 'dot', area: [0.8, 0.2],
  },
  /** rock chunks thrown up by a slam */
  debris: {
    count: 12, life: [0.5, 0.9], speed: [3, 7], angle: [-150, -30], gravity: 22, drag: 0.6,
    size: [0.08, 0.16], sizeEnd: 0.8, colors: [0x6b5a48, 0x8a7258, 0x4a3e33], alphaEnd: 0.6, blend: 'normal', shape: 'chunk',
    area: [0.6, 0.1], spin: [-540, 540],
  },
  /** ground dust ring of a slam / landing */
  dust: {
    count: 10, life: [0.45, 0.8], speed: [1.2, 3], angle: [-175, -5], gravity: -0.6, drag: 0.08,
    size: [0.35, 0.55], sizeEnd: 1.9, colors: [0xcbb89a, 0xb19c7e], alphaEnd: 0, blend: 'normal', shape: 'puff', area: [0.6, 0.05],
  },
  /** embers rising around a charging hero (continuous) */
  'ember-rise': {
    count: 0, rate: 26, life: [0.6, 1.2], speed: [0.6, 1.6], angle: [-110, -70], gravity: -1.2, drag: 0.4,
    size: [0.05, 0.1], sizeEnd: 0.2, colors: [0xffd27a, 0xff8a3a, 0xff4a2a], blend: 'add', shape: 'dot', area: [1.1, 0.3],
  },
  /** spirit motes rising around a dragon (Bai Long ult, continuous) */
  'spirit-rise': {
    count: 6, rate: 34, life: [0.5, 1.0], speed: [0.8, 2.2], angle: [-120, -60], gravity: -1.6, drag: 0.35,
    size: [0.05, 0.11], sizeEnd: 0.2, colors: [0xe8fdff, 0x8fe8ff, 0x3ab8e0], blend: 'add', shape: 'dot', area: [1.2, 0.9],
  },
  /** lotus petals drifting from a heal bloom */
  petals: {
    count: 14, life: [0.9, 1.5], speed: [0.8, 2.2], angle: [-170, -10], gravity: 1.2, drag: 0.35,
    size: [0.1, 0.16], sizeEnd: 0.7, colors: [0xffc2de, 0xff9ac6, 0xfff0f6], blend: 'normal', shape: 'petal', area: [0.8, 0.4],
    spin: [-240, 240],
  },
  /** shadow wisps (Mo Ye reappear) */
  mist: {
    count: 10, life: [0.5, 0.9], speed: [0.6, 1.8], angle: [-180, 180], gravity: -0.8, drag: 0.2,
    size: [0.3, 0.45], sizeEnd: 1.6, colors: [0x3a2650, 0x5a3a7a], alphaEnd: 0, blend: 'normal', shape: 'puff', area: [0.5, 0.4],
  },
};

/** the preset with an FX's overrides applied */
export function particleDef(ref: ParticleRef): ParticleDef | undefined {
  const name = typeof ref === 'string' ? ref : ref.name;
  const base = PARTICLES[name];
  if (!base || typeof ref === 'string') return base;
  const k = ref.scale ?? 1;
  return {
    ...base,
    colors: ref.colors ?? base.colors,
    count: ref.count ?? base.count,
    duration: ref.duration ?? base.duration,
    size: [base.size[0] * k, base.size[1] * k],
    speed: [base.speed[0] * k, base.speed[1] * k],
  };
}
