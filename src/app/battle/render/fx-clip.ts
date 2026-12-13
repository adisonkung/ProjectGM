import { FxTrack } from '../../core/models/fx';
import { trackPoseAt } from './fx-track';
import { FX_SCALE, FxDef, PROJECTILE_SCALE, PX_TO_CELL, fxWidthCells } from '../../core/data/sprites';
import { Cell } from '../../core/models/unit';
import { square2Center } from '../engine/area';
import { BOARD_COLS } from '../engine/grid';

/** Length only; the separate emitter and the shaft's vertical thickness retain their authored size. */
export function edgeBeamStretch(d: FxDef, column: number, left: boolean, offset: [number, number], columns = BOARD_COLS): number {
  const origin = column + .5 + offset[0] / 100 * (left ? -1 : 1);
  return Math.max(0, left ? origin : columns - origin) / fxWidthCells(d);
}

/** Ground footprint placement uses logical cells, never the art bounds or number of occupants. */
export function groundFxCell(d: FxDef, caster: Cell, target: Cell, left?: boolean): Cell {
  if (d.groundArea === 'FRONT_3X3') {
    return { r: caster.r, c: caster.c + ((left ?? target.c < caster.c) ? -1 : 1) };
  }
  if (d.groundArea === 'FRONT_RECT_3X2') {
    const direction = (left ?? target.c < caster.c) ? -1 : 1;
    // Lower middle anchor: a three-cell image spans the left/right half-cells of all three columns.
    return { r: caster.r, c: caster.c + direction * 2 };
  }
  if (d.groundArea === 'FRONT_RECT_2X3') {
    // Nominal footprint: board clipping trims cells outside the battlefield, without shifting it.
    const direction = (left ?? target.c < caster.c) ? -1 : 1;
    return { r: caster.r, c: caster.c + direction * 1.5 };
  }
  return d.groundArea === 'SQUARE_2' ? square2Center(caster, target) : target;
}

/**
 * A skill FX as a pure function of ONE clock — the same rules `app-fx-sprite` applies with Web Animations
 * (delayMs hidden, the strip at frameMs per frame, `repeat` loops, `from` segment of a longer strip, the
 * fadeOutMs hold-and-fade on the last frame), but sampled: "which frame / alpha at t game seconds after spawn?".
 * Pause, hit-stop and x2 / x4 are only how the board clock advances (renderer: `render/pixi-units.ts`).
 */
export interface FxPose {
  reveal?: number;
  dx?: number;
  dy?: number;
  scale?: number;
  /** frame index in the file (from + i) */
  frame: number;
  alpha: number;
  visible: boolean;
  /** past the delay + strip + fade: the renderer drops it */
  done: boolean;
}

/** CSS `ease-in` = cubic-bezier(0.42, 0, 1, 1) — the fade curve of the DOM FX */
export function easeIn(x: number): number {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  const x1 = 0.42;
  const x2 = 1;
  const bx = (s: number) => 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 30; i++) {
    const m = (lo + hi) / 2;
    if (bx(m) < x) lo = m;
    else hi = m;
  }
  const s = (lo + hi) / 2;
  return 3 * s * s * (1 - s) + s * s * s; // y control points 0, 1
}

/** total length in game seconds (delay + strip × repeat + fade) — `fxDuration()` / 1000 at speed 1 */
export function fxLength(d: FxDef): number {
  return ((d.delayMs ?? 0) + d.frames * d.frameMs * (d.repeat ?? 1) + (d.fadeOutMs ?? 0)) / 1000;
}

export function fxPoseAt(d: FxDef, t: number, loop = false, track?: FxTrack): FxPose {
  const opacity = d.opacity ?? 1;
  if (track) {
    const ms = (t - (d.delayMs ?? 0) / 1000) * 1000;
    const p = trackPoseAt(track, ms);
    const stripEnd = ((d.delayMs ?? 0) + d.frames * d.frameMs * (d.repeat ?? 1)) / 1000;
    let frame = fxPoseAt(d, loop ? t : Math.min(t, stripEnd - 1e-7), loop).frame;
    for (const [at, index] of track.frames ?? []) if (ms >= at) frame = index;
    const alpha = p.alpha * opacity;
    return { ...p, frame, alpha, visible: alpha > .001 };
  }
  const from = d.from ?? 0;
  const delay = (d.delayMs ?? 0) / 1000;
  const per = d.frameMs / 1000;
  const play = loop ? Infinity : d.frames * per * (d.repeat ?? 1);
  const fade = (d.fadeOutMs ?? 0) / 1000;
  if (t < delay) return { frame: from, alpha: 0, visible: false, done: false };
  const u = t - delay;
  if (u < play) {
    const i = Math.min(d.frames - 1, Math.floor(u / per) % d.frames);
    return { frame: from + i, alpha: opacity, visible: opacity > .001, done: false };
  }
  const last = from + d.frames - 1;
  if (fade > 0 && u < play + fade) {
    const a = opacity * (1 - easeIn((u - play) / fade));
    return { frame: last, alpha: a, visible: a > 0.001, done: false };
  }
  return { frame: last, alpha: 0, visible: false, done: true };
}

/** The art's actual visible lower edge anchors to the floor, including reverse/segmented frames. */
export function fxPivot(d: FxDef, frame = d.from ?? 0): [number,number] {
  const p = d.pivot ?? [.5,.5];
  return d.ground?.[frame] != null ? [p[0],d.ground[frame]/d.h] : p;
}

/** where the FX frame sits (board px): the DOM `.fx-wrap` is one cell at (x, y), the `.fx` box inside it */
export interface FxPlacement {
  /** the pivot point on the board */
  x: number;
  y: number;
  /** drawn size (px) */
  width: number;
  height: number;
  /** radians */
  rotation: number;
  flip: boolean;
}

/**
 * Same box as FxSpriteComponent: width = fitCells cells or w × PX_TO_CELL × scale × FX_SCALE % of a cell, the
 * frame's pivot on (50 % + dx · flip, 50 % + dy) of the cell, rotate(angle) then scaleX(−1) around the pivot.
 */
export function fxPlacement(
  d: FxDef,
  cell: number,
  x: number,
  y: number,
  flip: boolean,
  angle: number,
  offset?: [number, number],
  scale = 1,
  /** width-only multiplier (a stretched tether, FxDef.span) */
  stretch = 1,
): FxPlacement {
  const base = (d.fitCells ? d.fitCells * cell : ((d.w * PX_TO_CELL * (d.scale ?? 1) * FX_SCALE) / 100) * cell) * scale;
  const width = base * stretch;
  const height = d.fitRows != null ? d.fitRows * cell : (base * d.h) / d.w;
  const [dx, dy] = offset ?? [d.dx ?? 0, d.dy ?? 0];
  return {
    x: x + cell / 2 + ((dx * (flip ? -1 : 1)) / 100) * cell,
    y: y + cell / 2 + (dy / 100) * cell,
    width,
    height,
    rotation: (angle * Math.PI) / 180,
    // the image mirrors with the caster's facing (dx above), and once more for art drawn facing left
    flip: flip !== !!d.mirror,
  };
}

/** a projectile in flight at t game seconds after it was fired — the `app-projectile` rules sampled by time */
export interface ProjectilePose {
  /** 0 → 1 along from → to */
  k: number;
  frame: number;
  done: boolean;
}

/** the impact frame stays this long after arrival (`projectileLife`) */
export const PROJECTILE_HOLD = 0.14;

/** flight frames 0 … n−2 spread once over the flight, the last (impact) frame on arrival */
export function projectilePoseAt(d: FxDef, flightSec: number, t: number): ProjectilePose {
  const fly = Math.max(1, d.frames - 1);
  if (t >= flightSec) return { k: 1, frame: d.frames - 1, done: t >= flightSec + PROJECTILE_HOLD };
  const k = flightSec > 0 ? Math.max(0, t / flightSec) : 1;
  return { k, frame: Math.min(fly - 1, Math.floor(k * fly)), done: false };
}

/** Shared fan trajectory: every bolt starts at the charged bow tip and converges exactly on its target. */
export function projectilePath(d: FxDef, from: { x: number; y: number }, to: { x: number; y: number }, k: number) {
  const dx = to.x - from.x, dy = to.y - from.y;
  const len = Math.hypot(dx, dy) || 1, arc = d.flightArc ?? 0;
  const nx = -dy / len, ny = dx / len, bow = 4 * k * (1 - k) * arc;
  const slope = 4 * (1 - 2 * k) * arc;
  return { x: from.x + dx * k + nx * bow, y: from.y + dy * k + ny * bow,
    angle: d.noRotate ? 0 : Math.atan2(dy + ny * slope, dx + nx * slope) * 180 / Math.PI - (d.angle0 ?? 0) };
}

/** the bolt's centre (board px) and size: the DOM `.p` box (left 50 %, top 42 % of the cell, centred) */
export function projectilePlacement(
  d: FxDef,
  cell: number,
  from: { x: number; y: number },
  to: { x: number; y: number },
  k: number,
): FxPlacement {
  const width = ((d.w * PX_TO_CELL * (d.scale ?? 1) * PROJECTILE_SCALE) / 100) * cell;
  const p = projectilePath(d, from, to, k);
  return { x: p.x * cell + cell / 2, y: p.y * cell + cell * 0.42, width, height: (width * d.h) / d.w, rotation: (p.angle * Math.PI) / 180, flip: false };
}
