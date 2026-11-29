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
const [, chargeY] = bossPoint([0, -30], forgeRatio);
export const DAILY_PATCH_FX: Record<string, FxDef> = {
  'relic-bolt': { file: 'fx-relic-bolt.png', frames: 1, w: 16, h: 6, frameMs: 60, at: 'target', angle0: 0, scale: 1, pixelated: true },
  'trial-pulse-charge': strip('trial-pulse-charge', { frameMs: 125, fitCells: 1.8 }),
  'trial-pulse-wave': strip('trial-pulse-wave', { fitCells: 2.4, repeat: 4, layer: 'under' }),
  'furnace-charge': strip('furnace-charge', { fitCells: 1.3, pivot: [.5,.5], dy: chargeY }),
  'furnace-main': strip('furnace-main', { fitCells: 3.2, pivot: [.06,.55], dx: breathX, dy: breathY }),
  'furnace-residual': strip('furnace-residual', { frames: 6, w: 512, h: 512, fitCells: 3.2, pivot: [.06,.95], dx: 55, dy: 40, repeat: 3, layer: 'under' }),
  'forge-core-warning': strip('forge-core-warning', { fitCells: 1.6, layer: 'under' }),
  'forge-core-explosion': strip('forge-core-explosion', { fitCells: 1.6, layer: 'under' }),
};
