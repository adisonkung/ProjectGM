import { heroArt } from './hero-art';

/**
 * Address of the small copy of a picture, for slots far smaller than the original: icons up to ~70 px, faces up to ~160 px,
 * banners and scenes up to ~560 px (sizes and list: tools/ui/small_art.py; monster stills: tools/sprites/optimize.py).
 */
export function smallArt(url: string): string {
  return url.startsWith('/') ? '/small' + url : 'small/' + url;
}

/** Generated icons are drawn at 160 px for glyph sizes; the class signs are small files already. */
export const iconArt = (url: string): string => (url.includes('/class/') ? url : smallArt(url));

/** A hero's portrait for cards and round faces up to ~160 px. */
export function face(heroId?: string): string | undefined {
  const portrait = heroArt(heroId)?.portrait;
  return portrait && smallArt(portrait);
}

/** One idle frame of a monster, cut out of its battle sheet. */
export function monsterStill(sheet: string): string {
  return 'small/sprites/' + sheet.replace(/\.png$/, '.webp');
}
