/** What a freshly rendered page still has to download before it looks finished. Browser only; nothing here knows a route. */

const URLS = /url\("?((?:[^"\\)]|\\.)+)"?\)/g;
const PAINTED = ['backgroundImage', 'maskImage', 'borderImageSource'] as const;
const PSEUDO = [null, '::before', '::after'] as const;

const shown = (el: Element): boolean => typeof el.checkVisibility !== 'function' || el.checkVisibility();

/** A lazy image below the fold loads when it scrolls near: the page does not wait for it. */
function due(img: HTMLImageElement): boolean {
  if (img.loading !== 'lazy') return true;
  const r = img.getBoundingClientRect();
  return r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth;
}

/**
 * Every picture the visible part of these trees paints: images, video posters, SVG images, CSS backgrounds and masks.
 * `looked` remembers whose styles were read: a page is looked at several times until nothing new appears, and reading three
 * styles of a thousand elements each time took a phone longer than the pictures.
 */
export function pageImages(roots: Iterable<ParentNode & Node>, looked = new WeakSet<Element>()): { url: string; img?: HTMLImageElement }[] {
  const found = new Map<string, HTMLImageElement | undefined>();
  for (const root of roots) {
    const all = root instanceof Element ? [root, ...Array.from(root.querySelectorAll('*'))] : Array.from(root.querySelectorAll('*'));
    for (const el of all) {
      if (looked.has(el) || !shown(el)) continue;
      if (el instanceof HTMLImageElement) {
        const url = el.currentSrc || el.src;
        if (url && due(el)) found.set(url, el);
        continue;
      }
      looked.add(el);
      // the lines of a drawing paint no pictures
      if (el instanceof SVGElement && !(el instanceof SVGImageElement) && el.ownerSVGElement) continue;
      if (el instanceof HTMLVideoElement && el.poster) found.set(el.poster, undefined);
      if (el instanceof SVGImageElement && el.href.baseVal) found.set(new URL(el.href.baseVal, document.baseURI).href, undefined);
      for (const pseudo of PSEUDO) {
        const style = getComputedStyle(el, pseudo);
        if (pseudo && (style.content === 'none' || style.content === 'normal')) continue;
        for (const property of PAINTED) {
          const value = style[property];
          if (!value || value === 'none') continue;
          for (const [, url] of value.matchAll(URLS)) if (!url.startsWith('data:') && !url.startsWith('#') && !found.has(url)) found.set(url, undefined);
        }
      }
    }
  }
  return Array.from(found, ([url, img]) => ({ url, img }));
}

/** Loaded AND decoded, so the first frame that shows it does not stall. A broken file counts as done. */
export function imageReady({ url, img }: { url: string; img?: HTMLImageElement }): Promise<void> {
  const image = img ?? new Image();
  if (!img) { image.decoding = 'async'; image.src = url; }
  return image.decode().then(() => undefined, () => undefined);
}
