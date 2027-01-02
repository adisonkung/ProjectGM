/** Invite codes, session tokens and their fingerprints. The database only ever holds fingerprints. */

/** no I, L, O, U: nothing that looks like a digit, and no accidental words */
const LETTERS = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
const CODE_LENGTH = 12;

/** 60 random bits, shown as XXXX-XXXX-XXXX */
export function newCode(): string {
  const r = crypto.getRandomValues(new Uint8Array(CODE_LENGTH));
  return [...r].map(b => LETTERS[b & 31]).join('').replace(/(.{4})(?=.)/g, '$1-');
}
/** what a person typed: any case, spaces or dashes, O for 0, I or L for 1. null = cannot be a code */
export function readCode(raw: unknown): string | null {
  if (typeof raw !== 'string' || raw.length > 64) return null;
  const code = raw.toUpperCase().replace(/[\s-]/g, '').replace(/O/g, '0').replace(/[IL]/g, '1');
  return code.length === CODE_LENGTH && [...code].every(c => LETTERS.includes(c)) ? code : null;
}

export const newToken = (): string => btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(32)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
export async function fingerprint(text: string): Promise<string> {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)));
  return [...d].map(b => b.toString(16).padStart(2, '0')).join('');
}
/** fingerprints of both sides: the time it takes says nothing about the key */
export async function sameSecret(a: string, b: string): Promise<boolean> {
  const [x, y] = await Promise.all([fingerprint(a), fingerprint(b)]);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x.charCodeAt(i) ^ y.charCodeAt(i);
  return diff === 0;
}
