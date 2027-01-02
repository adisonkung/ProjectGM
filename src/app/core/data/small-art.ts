import { phone, touchDevice } from '../../shared/touch-device';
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

/** A hero's portrait on a card: on a phone the card is under 110 px wide, so the small copy fills it at three pixels per point. */
export function cardFace(heroId?: string): string | undefined {
  return touchDevice() ? face(heroId) : heroArt(heroId)?.portrait;
}

/** A hero's big picture behind a page: a phone gets a copy of a third of the weight (tools/ui/small_art.py, `KEY_ART`). */
export function keyArt(banner: string): string {
  return touchDevice() ? banner.replace('banners/', 'small/key-art/') : banner;
}

/** A painting a page stands on: a touch device gets the same pixels at half the weight (tools/ui/small_art.py, `SCENES`). */
export const sceneArt = (url: string): string => (touchDevice() ? smallArt(url) : url);

/** A hero's moving key art: a phone gets the film in its own size (`FILMS`). */
export const filmArt = (file: string | undefined): string | undefined => (file && phone() ? smallArt(file) : file);

/** The plate or light of an Ultimate's cut-in: on a phone it fills half the width for under a second. */
export const cutinArt = (file: string): string => (phone() ? smallArt(file) : file);

/** One idle frame of a monster, cut out of its battle sheet. */
export function monsterStill(sheet: string): string {
  return 'small/sprites/' + sheet.replace(/\.png$/, '.webp');
}
