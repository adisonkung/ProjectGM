/**
 * Sign in with Google: is this note (an "ID token") from Google, made for this game, and the answer to our own question?
 * The browser brings it (src/app/core/rules/google.ts sends it there). No secret is needed: Google signs with a key everybody can check.
 */
const KEYS = 'https://www.googleapis.com/oauth2/v3/certs';
const ISSUERS = ['https://accounts.google.com', 'accounts.google.com'];
/** seconds two clocks may differ */
const SKEW = 300;
export const GOOGLE_CLIENT = /^[\w-]+\.apps\.googleusercontent\.com$/;
export type Get = (url: string) => Promise<Response>;

interface Key { kid?: string; n?: string; e?: string }
let known: { keys: Key[]; until: number } = { keys: [], until: 0 };
/** Google changes its keys every few weeks and says how long a list holds. A name we do not know is a reason to ask again. */
async function keyOf(kid: string, now: number, get: Get): Promise<Key | undefined> {
  const find = (): Key | undefined => known.keys.find(k => k.kid === kid), old = known.until > now ? find() : undefined;
  if (old) return old;
  const r = await get(KEYS);
  if (!r.ok) throw new Error('the keys of Google: ' + r.status);
  const { keys } = await r.json() as { keys: Key[] };
  known = { keys, until: now + 1000 * +(/max-age=(\d+)/.exec(r.headers.get('cache-control') ?? '')?.[1] ?? 300) };
  return find();
}

const bytes = (part: string): Uint8Array<ArrayBuffer> => Uint8Array.from(atob(part.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const json = (part: string): Record<string, unknown> => JSON.parse(new TextDecoder().decode(bytes(part))) as Record<string, unknown>;

/** the number of the Google account, or null. `nonce` = what we asked Google to write into the note */
export async function readGoogle(token: unknown, client: string, nonce: string, now: number, get: Get): Promise<string | null> {
  if (typeof token !== 'string' || token.length > 8192) return null;
  const parts = token.split('.'), sec = now / 1000;
  let head: Record<string, unknown>, body: Record<string, unknown>, sign: Uint8Array<ArrayBuffer>;
  try { head = json(parts[0]); body = json(parts[1]); sign = bytes(parts[2]); } catch { return null; }
  if (parts.length !== 3 || !head || !body || head['alg'] !== 'RS256' || typeof head['kid'] !== 'string') return null;
  const { iss, aud, sub, exp, iat } = body;
  if (!ISSUERS.includes(iss as string) || aud !== client || body['nonce'] !== nonce || typeof sub !== 'string' || !sub) return null;
  if (typeof exp !== 'number' || typeof iat !== 'number' || sec > exp + SKEW || sec < iat - SKEW) return null;
  const key = await keyOf(head['kid'], now, get);
  if (!key?.n || !key.e) return null;
  const rsa = { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' };
  const pub = await crypto.subtle.importKey('jwk', { kty: 'RSA', n: key.n, e: key.e }, rsa, false, ['verify']);
  return await crypto.subtle.verify(rsa.name, pub, sign, new TextEncoder().encode(parts[0] + '.' + parts[1])) ? sub : null;
}
