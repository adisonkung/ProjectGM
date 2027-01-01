import { BACKGROUNDS } from './backgrounds';
import { GENERATED_ICONS } from './generated-art';
import { HEROES } from './heroes';
import { heroArt } from './hero-art';
import { MONSTERS } from './monsters';
import { face, iconArt, monsterStill, smallArt } from './small-art';
import { SPRITE_ATLAS } from './sprite-atlas';
import { STAGES } from './stages';
import { SKY_CITY_ASSETS } from './sky-city';
import { SUMMON_SEALS } from './summon-seals';
import { UI_SYMBOL_ART } from './ui-symbol-art';
import { ULTIMATE_CUTINS } from './ultimate-cutins';
import { BOOK_ART } from '../../pages/gacha/summon-book/book-assets';

/** tools/ui/small_art.py and the sprite optimizer make these files: run them after adding a picture */
describe('small copies of big pictures', () => {
  const missing = async (urls: Iterable<string>): Promise<string[]> => {
    const out: string[] = [], list = [...new Set(urls)];
    await Promise.all(Array.from({ length: 12 }, async () => {
      for (let url = list.pop(); url; url = list.pop()) {
        const path = '/' + url.replace(/^\//, '');
        if (!(await fetch(path, { method: 'HEAD' })).ok) out.push(path);
      }
    }));
    return out;
  };

  it('keeps the shape of the address', () => {
    expect(smallArt('/ui/generated/ui/home.webp')).toBe('/small/ui/generated/ui/home.webp');
    expect(smallArt('portraits/kael.webp')).toBe('small/portraits/kael.webp');
    expect(face('kael')).toBe('small/portraits/kael.webp');
    expect(face('nobody')).toBeUndefined();
    expect(monsterStill('enemy-wolf.png')).toBe('small/sprites/enemy-wolf.webp');
  });

  it('every icon, hero and stage scene has one', async () => {
    const arts = HEROES.map(h => heroArt(h.id)).filter(a => !!a);
    expect(await missing([
      ...Object.values(GENERATED_ICONS).map(iconArt),
      ...arts.map(a => smallArt(a!.portrait)),
      ...arts.flatMap(a => (a!.banner ? [smallArt(a!.banner), a!.banner.replace('banners/', 'small/key-art/')] : [])), // keyArt() on a phone
      ...['', '-boss', '-nightmare'].map(p => smallArt(`ui/tower/portal${p}.webp`)),
      ...STAGES.map(s => smallArt((BACKGROUNDS[s.background ?? 'forest-1'] ?? BACKGROUNDS['forest-1']).file)),
      ...Object.values(ULTIMATE_CUTINS).flatMap(c => [c.file, ...(c.layers ?? [])]).map(smallArt), // cutinArt() on a phone
      smallArt('ui/eldervane/citadel.webp'), smallArt('ui/branding/eldervane-wordmark-champagne.webp'),
    ])).toEqual([]);
  });

  it('a phone finds its lighter paintings, films and summon room', async () => {
    const room = Object.values(BOOK_ART).filter(f => f.endsWith('.webp') && f !== 'coverFrontHd.webp').map(f => '/ui/summon-book/' + f);
    const paintings = ['/ui/forge/celestial-forge.webp', '/ui/eldervane/sanctum.webp', '/ui/tower/climb-base.webp', '/ui/tower/climb-loop.webp', '/regulus/hall.webp', '/regulus/emperor.webp',
      '/title/sky.webp', '/title/aren.webp', ...['training', 'hunt', 'skill-trial', 'ascension-aegis', 'ascension-jadecrest', 'ascension-solar'].map(b => `/ui/eldervane/${b}-banner.webp`)];
    expect(await missing([
      ...[...room, ...paintings, ...SKY_CITY_ASSETS.filter(f => f.endsWith('.webp') && !f.startsWith('small/'))].map(smallArt),
      ...HEROES.map(h => heroArt(h.id)?.bannerVideo).filter(v => !!v).map(v => smallArt(v!)),
      // and everybody these
      ...Object.values(SUMMON_SEALS).map(s => s.icon), ...Object.values(UI_SYMBOL_ART).map(a => smallArt(a.sheet)),
      '/small/ui/eldervane/dungeon-emblems.webp', '/small/island/airships/merchant.webp',
    ])).toEqual([]);
  });

  it('every monster has a still', async () => {
    expect(await missing(Object.values(MONSTERS).map(m => m.animation.sheet ?? '').filter(sheet => SPRITE_ATLAS[sheet]).map(monsterStill))).toEqual([]);
  });
});
