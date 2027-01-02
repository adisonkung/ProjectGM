import { googleAddress, googleReturn, inAppBrowser, inviteLink } from './google';

describe('the way to Google and back', () => {
  it('asks for a note and nothing else, and names the exact address to come back to', () => {
    const u = new URL(googleAddress('1-a.apps.googleusercontent.com', 'https://game.test', 'abc'));
    expect(u.origin + u.pathname).toBe('https://accounts.google.com/o/oauth2/v2/auth');
    expect(Object.fromEntries(u.searchParams)).toEqual({ client_id: '1-a.apps.googleusercontent.com', redirect_uri: 'https://game.test/', response_type: 'id_token', scope: 'openid email', nonce: 'abc', state: 'eldervane', prompt: 'select_account' });
  });

  it('knows the way back from any other address', () => {
    expect(googleReturn('#state=eldervane&id_token=x.y.z&authuser=0&prompt=none')).toEqual({ note: 'x.y.z' });
    expect(googleReturn('#error=access_denied&state=eldervane')).toEqual({ note: null });
    for (const other of ['', '#', '#invite=AB12-CD34-EF56', '#id_token=x.y.z', '#state=other&id_token=x.y.z']) expect(googleReturn(other)).withContext(other).toBeNull();
  });

  it('notices the browsers inside chat apps', () => {
    const android = 'Mozilla/5.0 (Linux; Android 14; Pixel 8', webkit = ') AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/158.0.0.0 Mobile Safari/537.36';
    expect(inAppBrowser(android + '; wv' + webkit + ' Line/15.1.0/IAB')).toBe('line');
    expect(inAppBrowser('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Safari Line/15.1.0')).toBe('line');
    expect(inAppBrowser('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/22A [FBAN/FBIOS;FBAV/490.0]')).toBe('other');
    expect(inAppBrowser(android + '; wv' + webkit)).toBe('other');
    expect(inAppBrowser(android + webkit.replace('Version/4.0 ', ''))).toBeNull();
    expect(inAppBrowser('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')).toBeNull();
  });

  it('keeps the code of an invite behind the #', () => {
    expect(inviteLink('https://game.test', 'AB12-CD34-EF56')).toBe('https://game.test/?openExternalBrowser=1#invite=AB12-CD34-EF56');
    expect(inviteLink('https://game.test')).toBe('https://game.test/?openExternalBrowser=1');
  });
});
