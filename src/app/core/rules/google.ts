/**
 * Sign in with Google without any script of theirs in our page: the browser goes to Google and comes back with a signed note
 * ("ID token") behind the #, which no server log ever sees. The backend checks it (server/src/google.ts). Full pages on purpose:
 * Google does not support its small window on an iPhone.
 */
const STATE = 'eldervane';

/** The address must stand in the Google console under "Authorized redirect URIs", letter by letter: origin and one slash. */
export const googleAddress = (client: string, origin: string, nonce: string): string => 'https://accounts.google.com/o/oauth2/v2/auth?' + new URLSearchParams({
  client_id: client, redirect_uri: origin + '/', response_type: 'id_token', scope: 'openid email', nonce, state: STATE, prompt: 'select_account',
});

/** the way back: the note, or none when the player changed their mind. null = this page was opened by something else */
export function googleReturn(hash: string): { note: string | null } | null {
  const q = new URLSearchParams(hash.replace(/^#/, ''));
  return q.get('state') === STATE ? { note: q.get('id_token') } : null;
}

/** Google refuses to sign anybody in inside the browser of a chat app. LINE opens an address outside when it is asked to. */
export const inAppBrowser = (ua: string): 'line' | 'other' | null => /\bLine\//.test(ua) ? 'line' : /FBAN|FBAV|FB_IAB|Instagram|TikTok|musical_ly|Bytedance|MicroMessenger|; wv\)/.test(ua) ? 'other' : null;

/** an invite that leaves LINE by itself. The code stands behind the #, so it never reaches a server log either */
export const inviteLink = (origin: string, code = ''): string => `${origin}/?openExternalBrowser=1${code && '#invite=' + code}`;
