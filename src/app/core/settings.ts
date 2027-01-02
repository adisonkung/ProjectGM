import { signal } from '@angular/core';

/** small red dots in the menus */
export type DotKind = 'mail' | 'news' | 'missions' | 'island' | 'heroes' | 'guild' | 'arena' | 'chat';

/**
 * What the player chooses on the settings page, kept on this device (not in the save: a phone and a computer want different
 * things). Sound has its own store (SoundService), as before. The defaults are the game as it was without this page.
 */
export interface GameSettings {
  /** how sharp the big scenes are drawn; auto = less when the device falls behind */
  quality: 'auto' | 'low' | 'mid' | 'high';
  /** pictures per second of the big scenes; 0 = as many as the screen shows */
  fps: 0 | 30 | 60;
  /** sparks drifting over the menus */
  embers: boolean;
  /** the screen does not go dark by itself while the game is open */
  awake: boolean;
  /** phones: a short buzz on heavy blows and Ultimates */
  haptics: boolean;
  /** all red dots, and each kind */
  dots: { all: boolean } & Record<DotKind, boolean>;
  /** speed a fight starts with */
  speed: 1 | 2 | 4;
  /** a fight starts with automatic Ultimates */
  autoUlt: boolean;
  /** the picture across the screen before an Ultimate: every time, once per hero and fight, never */
  cutIn: 'all' | 'first' | 'off';
  /** numbers over the fighters */
  numbers: 'all' | 'crit' | 'off';
  /** heavy blows shake the screen */
  shake: boolean;
  /** summoning: the whole book scene, or straight to the cards */
  summon: 'full' | 'short';
  /** the music goes on while another tab or app is in front */
  musicAway: boolean;
}

export const DEFAULT_SETTINGS: GameSettings = {
  quality: 'auto', fps: 0, embers: true, awake: false, haptics: false,
  dots: { all: true, mail: true, news: true, missions: true, island: true, heroes: true, guild: true, arena: true, chat: true },
  speed: 1, autoUlt: false, cutIn: 'all', numbers: 'all', shake: true, summon: 'full', musicAway: false,
};
/** what a choice may be; everything else is on / off */
const ALLOWED: { [K in keyof GameSettings]?: readonly GameSettings[K][] } = {
  quality: ['auto', 'low', 'mid', 'high'], fps: [0, 30, 60], speed: [1, 2, 4],
  cutIn: ['all', 'first', 'off'], numbers: ['all', 'crit', 'off'], summon: ['full', 'short'],
};
const KEY = 'eldervane-settings';

/** whatever is stored, a complete and valid set of settings comes out */
export function readSettings(raw: string | null): GameSettings {
  let v: Record<string, unknown> = {};
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : null;
    if (parsed && typeof parsed === 'object') v = parsed as Record<string, unknown>;
  } catch { /* damaged: the defaults */ }
  const pick = <T extends object>(from: Record<string, unknown>, base: T, allowed: Partial<Record<string, readonly unknown[]>> = {}): T =>
    Object.fromEntries(Object.entries(base).map(([k, d]) => {
      const x = from[k];
      return [k, allowed[k] ? (allowed[k].includes(x) ? x : d) : typeof x === typeof d && x !== null ? x : d];
    })) as T;
  const dots = v['dots'];
  return { ...pick(v, DEFAULT_SETTINGS, ALLOWED), dots: pick((dots && typeof dots === 'object' ? dots : {}) as Record<string, unknown>, DEFAULT_SETTINGS.dots) };
}

function load(): GameSettings {
  try { return readSettings(localStorage.getItem(KEY)); } catch { return readSettings(null); }
}
const state = signal(load());

/** the settings now (a signal: templates and effects follow it) */
export const settings = state.asReadonly();

export function setSettings(change: Partial<GameSettings>): void {
  state.update(s => ({ ...s, ...change }));
  try { localStorage.setItem(KEY, JSON.stringify(state())); } catch { /* private window: this visit only */ }
}
export function resetSettings(): void { setSettings(readSettings(null)); }

/** the step of a scene that can be drawn in several (0 = finest, `last` = cheapest): its own pace, or what the player chose */
export function qualityStep(auto: number, last: number): number {
  const { quality } = settings();
  return quality === 'auto' ? auto : quality === 'high' ? 0 : quality === 'mid' ? Math.min(1, last) : last;
}

/** may this red dot show? */
export const dotOn = (kind: DotKind): boolean => { const d = settings().dots; return d.all && d[kind]; };

/** phones that can buzz (Android browsers; an iPhone has nothing for web pages) */
export const canBuzz = (): boolean => typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function';
export function buzz(ms: number): void {
  if (settings().haptics && canBuzz()) navigator.vibrate(ms);
}
