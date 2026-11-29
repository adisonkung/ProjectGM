import { SPRITE_HEADS } from '../../core/data/sprite-heads.generated';
import type { SheetDef } from '../../core/data/sprites';

/** Enlarge presentation around the authored feet (14px above the cell bottom), never the combat cell. */
export function unitGeometry(def: Pick<SheetDef, 'cellW' | 'cellH' | 'displayScale'>, cell = 100) {
  const base = cell * 1.65 / 132;
  const k = base * (def.displayScale ?? 1);
  return { k, width: (def.cellW ?? 132) * k, height: (def.cellH ?? 100) * k,
    bottomY: cell * .96 + 14 * (k - base) };
}

/** Percent up from the cell bottom. A stable clearance above the highest pose in the active cast. */
export function castBarBottom(sprite: string | undefined, def: SheetDef | undefined, clip?: string, tokenTop = 14): number {
  if (!sprite || !def) return 107 - tokenTop;
  const row = (clip ? def.casts?.[clip] : undefined)?.row ?? def.anims.cast?.row ?? def.anims.idle?.row ?? 0;
  const head = SPRITE_HEADS[sprite]?.[row] ?? SPRITE_HEADS[sprite]?.[def.anims.idle?.row ?? 0] ?? 0;
  const geometry = unitGeometry(def);
  return 107 - (geometry.bottomY - geometry.height + head * geometry.k);
}
