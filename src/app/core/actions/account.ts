import { HERO_ART } from '../data/hero-art';
import { setIslandName } from '../rules/account';
import { action, done, maybe, shape, text } from './action';

export const PROFILE_FRAMES = [
  { id: 'default', name: 'เกาะลอยฟ้า', motif: '◇' },
  { id: 'wuxia', name: 'Wuxia · หยกเมฆา', motif: '☯︎' },
  { id: 'fantasy', name: 'Fantasy · มงกุฎดารา', motif: '✧' },
  { id: 'dark', name: 'Dark Fantasy · บัลลังก์รัตติกาล', motif: '✦' },
];

export const nameIsland = action('island.name', shape({ name: text(200) }), (s, a) => done(s, setIslandName(s, a.name)));

/** portrait, frame and the banner of the home page ('auto' = the game chooses) */
export const dressProfile = action('profile', shape({ portrait: maybe(text()), frame: maybe(text()), banner: maybe(text()) }), (s, a) => {
  const was = s.profile ?? { portrait: 'default', frame: 'default' };
  if ((a.frame && !PROFILE_FRAMES.some(f => f.id === a.frame)) || (a.portrait && a.portrait !== 'default' && !HERO_ART[a.portrait]) || (a.banner && a.banner !== 'auto' && !HERO_ART[a.banner]?.banner)) return [s, false];
  const banner = a.banner === 'auto' ? undefined : a.banner ?? was.banner;
  return [{ ...s, profile: { portrait: a.portrait ?? was.portrait, frame: a.frame ?? was.frame, ...(banner ? { banner } : {}) } }, true];
});
