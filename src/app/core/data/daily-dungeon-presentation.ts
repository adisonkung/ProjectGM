import { approvedMonsterScale } from './monster-display-sizes';
import { bossPoint } from './boss-presentation-scale';
import type { FxDef } from './sprites';
/** Actual user source cells: 444×444 (4×2 at 1774×887), residue 512×512 (3×2).
 * Fixed full-canvas pivots preserve warning/explosion alignment; art is never independently re-centered.
 */
const strip = (key: string, extra: Partial<FxDef> = {}): FxDef => ({ file: `fx-${key}.png`, frames: 8,
  w: 444, h: 444, frameMs: 100, at: 'self', pixelated: true, pivot: [.5,.95], fitCells: 2, dy: 40, ...extra });
const forgeRatio = approvedMonsterScale('enemy-ancient-forge-guardian.png') / .48;
const [breathX, breathY] = bossPoint([55, -15], forgeRatio);
// Register the floor and the flame nozzle across both rows of each original sheet.
const waveGround = [423, 422, 422, 423, 372, 373, 372, 372];
const slamSide = strip('trial-pulse-wave', {
  fitCells: 4.3, fitRows: 2.2, ground: waveGround, dy: 29, frameMs: 85, layer: 'under',
});
const ventGlow = (dx: number, dy: number, delayMs: number): FxDef => strip('furnace-charge', {
  fitCells: .88, fitRows: .82, pivot: [.5, .5], dx, dy, delayMs, attach: true, blend: 'add', opacity: .85,
});
/** code-drawn strips: 1.5 px per 1/80 cell, pivot on the feet line */
const reference = (file: string, frames: number, w: number, h: number, pivot: [number, number], extra: Partial<FxDef>): FxDef => ({
  file: `fx-${file}.png`, frames, w, h, frameMs: 1000 / 30, at: 'self', pivot, fitCells: w / 120, dy: 27.25, ...extra });
export const DAILY_PATCH_FX: Record<string, FxDef> = {
  'relic-bolt': { file: 'fx-relic-bolt.png', frames: 1, w: 16, h: 6, frameMs: 60, at: 'target', angle0: 0, scale: 1, pixelated: true },
  'training-slam-front': { ...slamSide, dx: 142 },
  'training-slam-back': { ...slamSide, dx: -142, mirror: true },
  'trial-pulse-charge': strip('trial-pulse-charge', { frameMs: 125, fitCells: 3.35, fitRows: 2.15, dy: 29, layer: 'under' }),
  'trial-pulse-wave': strip('trial-pulse-wave', {
    fitCells: 4.15, fitRows: 2.05, ground: waveGround, dy: 29, repeat: 4, layer: 'under',
  }),
  'training-chant-staff': strip('trial-pulse-charge', {
    fitCells: 1.28, fitRows: 1.08, frameMs: 80, repeat: 3, pivot: [.5, .53], dx: 32, dy: -108, attach: true, blend: 'add',
  }),
  'training-chant-buff': strip('trial-pulse-charge', {
    at: 'target', fitCells: 1.85, fitRows: 1.5, frameMs: 85, repeat: 2, dy: 27, attach: true, layer: 'under',
  }),
  'furnace-charge': strip('furnace-charge', { fitCells: 1.65, fitRows: 1.4, pivot: [.5, .5], dx: breathX, dy: breathY, attach: true }),
  'furnace-main': strip('furnace-main', {
    fitCells: 1, fitRows: 2.35, pivot: [0, .55], dx: breathX, dy: breathY, toBoardEdge: true,
    ground: [282, 275, 276, 278, 241, 238, 238, 233],
  }),
  'furnace-residual': strip('furnace-residual', {
    frames: 6, w: 512, h: 512, fitCells: 2.5, fitRows: .95, pivot: [.5, .95], dy: 26,
    ground: [474, 474, 474, 393, 393, 393], layer: 'under',
  }),
  'forge-core-body-charge': strip('furnace-charge', {
    fitCells: 5.2, fitRows: 3.9, pivot: [.5, .5], dy: -78, attach: true, layer: 'under',
  }),
  'forge-core-vent-rear': ventGlow(-90, -106, 45),
  'forge-core-vent-mid': ventGlow(-52, -133, 105),
  'forge-core-vent-front': ventGlow(-15, -148, 165),
  'forge-core-warning': strip('forge-core-warning', { fitCells: 1.6, layer: 'under' }),
  // Basalt core (user 2026-12-22, tools/sprites/hd/forge.py): it hovers over the marked cell, cools, drops and detonates on
  // the damage, 0.2 s into the blast. The named strip is the floor mark; its pair is drawn over the units.
  'forge-core-call': reference('forge-core-call-ground', 12, 440, 142, [0.5, 0.5], { frameMs: 1000 / 15, pair: 'forge-core-call-rock', layer: 'under' }),
  'forge-core-call-rock': reference('forge-core-call', 24, 356, 346, [0.43539, 1.07514], { bakedBloom: true }),
  'forge-core-blast': reference('forge-core-blast-ground', 19, 586, 202, [0.5, 0.5], { frameMs: 1300 / 19, pair: 'forge-core-blast-fire', layer: 'under' }),
  'forge-core-blast-fire': reference('forge-core-blast', 31, 630, 578, [0.5, 0.77163], { frameMs: 1300 / 31, bakedBloom: true }),
  'forge-core-explosion': strip('forge-core-explosion', { fitCells: 2.65, fitRows: 2.45, layer: 'under' }),
};
