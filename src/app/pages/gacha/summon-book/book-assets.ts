import { phone } from '../../../shared/touch-device';

/** Art of the summon book scene in public/ui/summon-book (extracted unchanged from the approved animatic). Kept apart
 * from book-scene.ts (three.js) so the summon page can preload the images without loading the 3D chunk. */
export const BOOK_ART_DIR = '/ui/summon-book/';
export const BOOK_ART: Record<string, string> = { card: 'card.jpg', card3: 'card3.jpg', glyphs: 'glyphs.webp', burst: 'burst.webp', pillarBlue: 'pillarBlue.webp', pillarGold: 'pillarGold.webp', orbCard: 'orbCard.webp', coverFrontHd: 'coverFrontHd.webp', lSky: 'lSky.webp', plateC: 'plateC.webp', fxRaysB: 'fxRaysB.webp', fxRaysG: 'fxRaysG.webp', fxBurstB: 'fxBurstB.webp', fxBurstG: 'fxBurstG.webp', fxUpgrade: 'fxUpgrade.webp', fxFlareG: 'fxFlareG.webp', bookBack: 'bookBack.webp', bookSpine: 'bookSpine.webp', plateA: 'plateA.webp', circleOuter: 'circleOuter.webp', circleInner: 'circleInner.webp', pageEdgeHd: 'pageEdgeHd.webp', bookCovers: 'bookCovers.webp', bookSpines: 'bookSpines.webp', fxOculusFlare: 'fxOculusFlare.webp' };

/** On a phone the room is drawn with about a megapixel: it gets pictures of that size (tools/ui/small_art.py, `ROOM`), less than half the weight. */
export const lightRoom = phone;
/** The light follows the painted gold lines of the cover pixel by pixel, a lighter copy loses them. */
const KEEP = ['blank.webp', 'coverFrontHd.webp'];
export const bookArt = (file: string): string => (lightRoom() && file.endsWith('.webp') && !KEEP.includes(file) ? '/small' : '') + BOOK_ART_DIR + file;
