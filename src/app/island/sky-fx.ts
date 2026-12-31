const KEY = 'projectgm-city-fx';
export type SkyFx = 'lite' | 'full';

/** clouds and light over the sky island, chosen on this device; null = the island decides by how fast it is drawn */
export function skyFx(): SkyFx | null {
  try {
    const v = localStorage.getItem(KEY);
    return v === 'lite' || v === 'full' ? v : null;
  } catch {
    return null;
  }
}
export function saveSkyFx(v: SkyFx | null): void {
  try {
    if (v) localStorage.setItem(KEY, v);
    else localStorage.removeItem(KEY);
  } catch {
    /* not remembered */
  }
}
