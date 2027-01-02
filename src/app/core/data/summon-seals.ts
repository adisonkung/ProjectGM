import { GACHA } from './stars';

/** Ancient summoning pages: one per hero. Keep inventory IDs stable for existing saves. */
export const SUMMON_SEALS = {
  standard: { id: 'astral_summon_seal', name: 'หน้าตำราดารา', icon: '/small/ui/summon-pages/standard.webp' },
  special: { id: 'golden_summon_seal', name: 'หน้าตำราทอง', icon: '/small/ui/summon-pages/gold.webp' },
  aurora: { id: 'aurora_summon_seal', name: 'หน้าตำราออโรรา', icon: '/small/ui/summon-pages/aurora.webp' },
} as const;

export const SUMMON_SEAL_COST = { single: 1, multi: 10 } as const;

/** Pages of the standard summon for gems: how many at once, and the gems for them */
export const PAGE_PACKS = [{ pages: 1, gems: GACHA.single }, { pages: 10, gems: GACHA.multi }] as const;
