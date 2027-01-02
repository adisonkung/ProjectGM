import { inject, Injectable, InjectionToken, signal } from '@angular/core';
import { googleAddress, googleReturn } from '../rules/google';

const NOTE = 'eldervane-google', INVITE = 'eldervane-invite';
export const GO_TO = new InjectionToken<(url: string) => void>('go to', { providedIn: 'root', factory: () => url => location.assign(url) });
/** Only this tab, only until somebody is signed in: the player may go and look for the code, and a phone throws pages away meanwhile. */
const read = (key: string): string | null => { try { return sessionStorage.getItem(key); } catch { return null; } };
const keep = (key: string, value: string | null): void => { try { if (value) sessionStorage.setItem(key, value); else sessionStorage.removeItem(key); } catch { /* private window */ } };

/** The way to Google and back. Created with the app, before the router reads the address: the note must not stay in it. */
@Injectable({ providedIn: 'root' })
export class GoogleService {
  private readonly goTo = inject(GO_TO);
  /** what Google gave to this browser */
  readonly note = signal<string | null>(null);
  /** this page was opened by the way back */
  readonly back = signal(false);

  constructor() {
    const r = googleReturn(location.hash);
    if (r) { history.replaceState(history.state, '', location.pathname + location.search); keep(NOTE, r.note); this.back.set(true); }
    this.note.set(r ? r.note : read(NOTE));
  }

  /** an invite code that came with the link waits here while the player is away */
  get invite(): string { return read(INVITE) ?? ''; }
  go(client: string, nonce: string, invite: string): void { keep(INVITE, invite); this.goTo(googleAddress(client, location.origin, nonce)); }
  drop(): void { keep(NOTE, null); this.note.set(null); }
  /** signed in: nothing of the way is left */
  done(): void { this.drop(); keep(INVITE, null); this.back.set(false); }
}
