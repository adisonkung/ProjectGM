import { HEROES } from '../../../core/data/heroes';
import { heroArt } from '../../../core/data/hero-art';
import { BOOK_ART, BOOK_ART_DIR } from './book-assets';
import { preloadBookCardType } from './book-card-type';
import { HERO_STAR_LIT } from '../../../shared/hero-star-art';

/** Keep decoded images, not just fire-and-forget HTTP requests. Three reuses these exact images. */
const images = new Map<string, Promise<HTMLImageElement>>();
export const BOOK_PORTRAITS: Record<string, string> = Object.fromEntries(HEROES.flatMap(h => {
  const portrait = heroArt(h.id)?.portrait;
  return portrait ? [[h.id, '/' + portrait]] : [];
}));
let warming: Promise<void> | undefined;

export function loadBookImage(url: string): Promise<HTMLImageElement> {
  const cached = images.get(url);
  if (cached) return cached;
  const pending = new Promise<HTMLImageElement>((resolve, reject) => {
    const image = new Image();
    image.decoding = 'async';
    image.onload = () => { image.decode().then(() => resolve(image), reject); };
    image.onerror = () => reject(new Error('Cannot load summon art: ' + url));
    image.src = url;
  }).catch(error => { images.delete(url); throw error; });
  images.set(url, pending);
  return pending;
}

/** Start on route entry. Bound concurrency so loading the room does not crowd out the visible page. */
export function preloadBookImages(): Promise<void> {
  if (warming) return warming;
  const urls = [...new Set([BOOK_ART_DIR + BOOK_ART['plateA'], ...Object.values(BOOK_ART).map(f => BOOK_ART_DIR + f), BOOK_ART_DIR + 'blank.webp', HERO_STAR_LIT])];
  // the key art of an intro loads with the pull that shows it (SummonBookComponent.present), not for the whole roster
  warming = Promise.all([preloadBookCardType(), loadAll(urls, 6)]).then(() => undefined).catch(error => { warming = undefined; throw error; });
  return warming;
}

async function loadAll(urls: readonly string[], atOnce: number): Promise<void> {
  let next = 0;
  await Promise.all(Array.from({ length: atOnce }, async () => { while (next < urls.length) await loadBookImage(urls[next++]); }));
}

/** The roster's card portraits, quietly after the page has opened: a pull then has its faces at hand (it loads the missing ones itself). */
export function warmBookPortraits(): Promise<void> {
  return loadAll(Object.values(BOOK_PORTRAITS), 2).catch(() => undefined);
}
