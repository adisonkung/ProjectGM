import { GameState } from '../models/game-state';

/** Who an island belongs to (its name), and the shape in which a save travels to the server. Pure rules. */

// ------------------------------------------------------------------ island name

export const ISLAND_NAME_MIN = 2;
export const ISLAND_NAME_MAX = 16;

/** letters (any script, incl. Thai vowels / tone marks), digits, space and a few joiners */
const ALLOWED = /^[\p{L}\p{M}\p{N} '\-_.]+$/u;

/** trim, collapse inner whitespace, drop control / invisible characters */
export function normalizeIslandName(raw: string): string {
  return raw
    .normalize('NFC')
    .replace(/[\p{Cc}\p{Cf}]/gu, '')
    .replace(/\s+/g, ' ')
    .trim();
}

/** visible characters (Thai combining marks count with their base letter) */
export function nameLength(name: string): number {
  const Seg = (Intl as unknown as { Segmenter?: new (l?: string, o?: { granularity: string }) => { segment(s: string): Iterable<unknown> } }).Segmenter;
  if (Seg) return [...new Seg('th', { granularity: 'grapheme' }).segment(name)].length;
  return [...name.replace(/\p{M}/gu, '')].length;
}

/** null when the (normalized) name is valid, else a Thai message for the form */
export function islandNameError(name: string): string | null {
  const n = normalizeIslandName(name);
  if (!n) return 'ตั้งชื่อเกาะก่อนนะ';
  const len = nameLength(n);
  if (len < ISLAND_NAME_MIN) return `ชื่อสั้นไป (อย่างน้อย ${ISLAND_NAME_MIN} ตัวอักษร)`;
  if (len > ISLAND_NAME_MAX) return `ชื่อยาวไป (ไม่เกิน ${ISLAND_NAME_MAX} ตัวอักษร)`;
  if (!ALLOWED.test(n)) return 'ใช้ได้เฉพาะตัวอักษร ตัวเลข เว้นวรรค และ - _ . \'';
  if (!/[\p{L}\p{N}]/u.test(n)) return 'ต้องมีตัวอักษรหรือตัวเลขอย่างน้อย 1 ตัว';
  return null;
}

export const needsIslandName = (s: Pick<GameState, 'island'>) => !s.island?.name;

/** set / rename — null when the name is invalid */
export function setIslandName<S extends Pick<GameState, 'island'>>(s: S, raw: string): S | null {
  const name = normalizeIslandName(raw);
  if (islandNameError(name) || !s.island) return null;
  return { ...s, island: { ...s.island, name } };
}

const NAME_A = ['อรุณ', 'จันทรา', 'ดารา', 'มรกต', 'ไพลิน', 'หมอกเงิน', 'ลมทอง', 'สายรุ้ง', 'เมฆา', 'ประกาย', 'นิรันดร์', 'ราตรี'];
const NAME_B = ['ลอยฟ้า', 'สวรรค์', 'แห่งฝัน', 'พฤกษา', 'ดาวตก', 'รุ่งอรุณ', 'คีรี', 'นภา', 'วารี', 'อัคนี'];
/** a random suggestion for the naming screen (always valid) */
export function suggestIslandName(rng: () => number = Math.random): string {
  const a = NAME_A[Math.floor(rng() * NAME_A.length)];
  const b = NAME_B[Math.floor(rng() * NAME_B.length)];
  const n = `${a}${b}`;
  return nameLength(n) <= ISLAND_NAME_MAX ? n : a;
}

// ------------------------------------------------------------------ the save on its way to the server

/** Stable legacy save identifier; the Eldervane display name does not change save compatibility. */
export const SAVE_APP_ID = 'summon-tower';
export const SAVE_FORMAT = 1;

/** what the server stores */
export interface SaveEnvelope {
  app: typeof SAVE_APP_ID;
  format: number;
  exportedAt: string;
  islandName?: string;
  state: GameState;
}

export const makeEnvelope = (state: GameState, now = new Date()): SaveEnvelope => ({
  app: SAVE_APP_ID,
  format: SAVE_FORMAT,
  exportedAt: now.toISOString(),
  ...(state.island?.name ? { islandName: state.island.name } : {}),
  state,
});

/** 32-bit FNV-1a → 8 hex: tells whether two saves are the same, no protection against tampering */
export function checksum(text: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return (h >>> 0).toString(16).padStart(8, '0');
}
