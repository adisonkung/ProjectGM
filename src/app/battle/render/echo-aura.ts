/** Echo Trial shadow aura strips (baked by tools/vfx/echo_aura.py): back flames + front wisps/embers. */
export const ECHO_AURA = {
  files: ['/vfx/echo-aura-back.webp', '/vfx/echo-aura-front.webp'],
  frames: 24,
  fps: 12,
  w: 208,
  h: 280,
  /** feet line as a fraction of the frame height */
  feet: 262 / 280,
  /** drawn width in cells */
  cells: 1.3,
} as const;
