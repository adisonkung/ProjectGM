import { DOCUMENT } from '@angular/common';
import { Injectable, NgZone, OnDestroy, computed, inject, signal } from '@angular/core';

/**
 * Encounter stems built by tools/audio/solar_sfx.py. Only UI sounds are data-sfx overrides. They do not pass the limiter of the
 * fight (battle/sound/fight-sound.ts): these levels make them as loud as the other bosses there.
 */
const SOLAR_MIX = {
  'solar-bolt': .112, 'solar-charge': .109, 'solar-mark': .131, 'solar-seal': .247,
  'solar-focus': .112, 'solar-beam': .199, 'solar-eclipse': .124, 'solar-judgement': .262, 'solar-break': .217,
};
export type SolarSound = keyof typeof SOLAR_MIX;
export const SOLAR_SOUNDS = Object.keys(SOLAR_MIX) as SolarSound[];
/** the basic sounds in public/sfx (built by tools/audio/build_ui_sfx.sh; victory: tools/audio/stage_clear) */
export type SoundName = SolarSound | 'victory' | 'tap' | 'open' | 'close' | 'levelup' | 'summon' | 'tower-warp';
export const SOUND_NAMES: readonly SoundName[] = ['tap', 'open', 'close', 'levelup', 'summon'];

/** what a sound belongs to: each has a level of its own under the volume */
export type SoundPart = 'music' | 'fight' | 'ui';

export interface SoundSettings extends Record<SoundPart, number> {
  /** sound on/off */
  enabled: boolean;
  /** master volume 0–1 */
  volume: number;
}

/** the whole game under the volume the player sets (user 2026-12-28: a little quieter, everything) */
export const TRIM = 0.75;
export const DEFAULT_SOUND: SoundSettings = { enabled: true, volume: 0.7, music: 1, fight: 1, ui: 1 };
const KEY = 'eldervane-sound';

/** level of each sound under the master volume (taps are heard many times a minute) */
const MIX: Record<SoundName, number> = { ...SOLAR_MIX, tap: 0.55, open: 0.7, close: 0.65, levelup: 0.9, summon: 1, 'tower-warp': 1, victory: 0.6 };
const partOf = (name: SoundName): SoundPart => (name === 'victory' ? 'music' : name in SOLAR_MIX ? 'fight' : 'ui');
/** the same sound again sooner than this is dropped (a double click, two dialogs at once) */
const MIN_GAP_MS: Partial<Record<SoundName, number>> = { tap: 45, open: 120, close: 120, levelup: 300, summon: 800, 'tower-warp': 800 };

/** clicks on these play a tap, unless the element (or a parent) sets data-sfx="none" or another sound name */
const TAPPABLE = 'button, a[href], [role="button"], [role="tab"], input[type="checkbox"], input[type="radio"], select, summary';
/** a dialog appearing or leaving plays open / close, unless data-sfx is "none" (silent inside, too) or "own" (it brings its own sound) */
const DIALOG = '[role="dialog"], [role="alertdialog"], dialog[open]';

const clamp = (v: number): number => Math.min(1, Math.max(0, v));
export function readSoundSettings(raw: string | null): SoundSettings {
  try {
    const v = raw ? JSON.parse(raw) : null;
    if (!v || typeof v !== 'object') return { ...DEFAULT_SOUND };
    const level = (k: SoundPart | 'volume'): number => (typeof v[k] === 'number' && Number.isFinite(v[k]) ? clamp(v[k]) : DEFAULT_SOUND[k]);
    return {
      enabled: typeof v.enabled === 'boolean' ? v.enabled : DEFAULT_SOUND.enabled,
      volume: level('volume'), music: level('music'), fight: level('fight'), ui: level('ui'),
    };
  } catch {
    return { ...DEFAULT_SOUND };
  }
}

/**
 * Game sound effects through Web Audio: one context, one master gain, buffers decoded on first use.
 * Settings are per device (localStorage), not part of the save. Nothing plays before the first user
 * gesture (browser autoplay rules); `install()` hooks taps on buttons and dialogs opening/closing for
 * the whole app, other sounds are played by the code that knows the moment (summon, level up).
 */
@Injectable({ providedIn: 'root' })
export class SoundService implements OnDestroy {
  private readonly doc = inject(DOCUMENT);
  private readonly zone = inject(NgZone);

  private readonly state = signal<SoundSettings>(this.load());
  readonly enabled = computed(() => this.state().enabled);
  readonly volume = computed(() => this.state().volume);
  /** all levels (settings page) */
  readonly levels = this.state.asReadonly();

  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private parts: Record<SoundPart, GainNode> | null = null;
  private readonly buffers = new Map<SoundName, Promise<AudioBuffer | null>>();
  private readonly last = new Map<SoundName, number>();
  private installed = false;
  private observer: MutationObserver | null = null;
  private dialogs = 0;

  setEnabled(on: boolean): void {
    this.store({ ...this.state(), enabled: on });
    if (on) this.play('tap');
  }

  setVolume(v: number): void {
    this.store({ ...this.state(), volume: clamp(v) });
  }

  /** how loud music, fights or buttons are under the volume */
  setLevel(part: SoundPart, v: number): void {
    this.store({ ...this.state(), [part]: clamp(v) });
  }

  /** everything as on the first day */
  reset(): void { this.store({ ...DEFAULT_SOUND }); }

  /** Pre-decode short cues (a transition or the current encounter) without blocking the UI. */
  preload(names: readonly SoundName[]): void {
    if (!this.enabled() || !this.volume() || !this.context()) return;
    for (const name of names) void this.buffer(name);
  }

  /** play a sound now (silently skipped when off, at zero volume, or when audio is unavailable); `signal` ends it, `fade` = how gently (s) */
  play(name: SoundName, signal?: AbortSignal, fade = .014): void {
    const s = this.state();
    if (!s.enabled || s.volume <= 0) return;
    const now = performance.now();
    if (now - (this.last.get(name) ?? -Infinity) < (MIN_GAP_MS[name] ?? 40)) return;
    this.last.set(name, now);
    const ctx = this.context();
    if (!ctx || !this.parts) return;
    if (ctx.state === 'suspended') void ctx.resume().catch(() => undefined);
    const out = this.parts[partOf(name)];
    void this.buffer(name).then(buf => {
      if (!buf || signal?.aborted || !this.enabled()) return;
      // Do not start the swoosh on the loading screen after a slow first download.
      if (name === 'tower-warp' && performance.now() - now > 250) return;
      const src = ctx.createBufferSource();
      const gain = ctx.createGain();
      gain.gain.value = MIX[name];
      src.buffer = buf;
      src.connect(gain).connect(out);
      src.start();
      if (signal) {
        const end = () => {
          gain.gain.setTargetAtTime(0, ctx.currentTime, fade);
          src.stop(ctx.currentTime + fade * 6);
        };
        signal.addEventListener('abort', end, { once: true });
        src.onended = () => signal.removeEventListener('abort', end);
      }
    });
  }

  /** global hooks: a tap on every button / link, open and close when a dialog appears or leaves */
  install(): void {
    if (this.installed || typeof MutationObserver === 'undefined') return;
    this.installed = true;
    this.zone.runOutsideAngular(() => {
      this.doc.addEventListener('click', e => this.onClick(e), { capture: true, passive: true });
      this.dialogs = this.countDialogs();
      this.observer = new MutationObserver(() => this.onDomChange());
      this.observer.observe(this.doc.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['open'] });
    });
  }

  private onClick(e: Event): void {
    // the speaker sleeps until the page is touched, and again after a phone call: any tap wakes it
    if (this.ctx && this.ctx.state !== 'running' && this.enabled()) void this.ctx.resume().catch(() => undefined);
    const t = e.target instanceof Element ? e.target : null;
    const el = t?.closest(TAPPABLE);
    if (!el || (el as HTMLButtonElement).disabled || el.getAttribute('aria-disabled') === 'true') return;
    const override = el.closest('[data-sfx]')?.getAttribute('data-sfx');
    if (override === 'none') return;
    this.play(override && (SOUND_NAMES as readonly string[]).includes(override) ? (override as SoundName) : 'tap');
  }

  private onDomChange(): void {
    const n = this.countDialogs();
    if (n > this.dialogs) this.play('open');
    else if (n < this.dialogs) this.play('close');
    this.dialogs = n;
  }

  private countDialogs(): number {
    let n = 0;
    this.doc.querySelectorAll(DIALOG).forEach(el => {
      if (!el.closest('[data-sfx="none"], [data-sfx="own"]')) n++;
    });
    return n;
  }

  private context(): AudioContext | null {
    if (this.ctx) return this.ctx;
    const Ctor = (globalThis as { AudioContext?: typeof AudioContext; webkitAudioContext?: typeof AudioContext }).AudioContext
      ?? (globalThis as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctor) return null;
    try {
      this.ctx = new Ctor();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.volume() * TRIM;
      this.master.connect(this.ctx.destination);
      const part = (k: SoundPart): GainNode => {
        const g = this.ctx!.createGain();
        g.gain.value = this.state()[k];
        g.connect(this.master!);
        return g;
      };
      this.parts = { music: part('music'), fight: part('fight'), ui: part('ui') };
    } catch {
      this.ctx = null;
    }
    return this.ctx;
  }

  private buffer(name: SoundName): Promise<AudioBuffer | null> {
    let p = this.buffers.get(name);
    if (!p) this.buffers.set(name, (p = this.decode(`sfx/${name}`)));
    return p;
  }

  /** for a mixer of its own (the fight, the music): the running context and the node its sounds go through; null while sound is off */
  output(part: SoundPart): { ctx: AudioContext; master: AudioNode } | null {
    if (!this.enabled() || !this.volume()) return null;
    const ctx = this.context();
    return ctx && this.parts ? { ctx, master: this.parts[part] } : null;
  }

  /** a sound file (path without its ending), decoded (long ones at a lower `rate`: less memory); null when it is missing or cannot be read */
  async decode(path: string, query = '', rate?: number): Promise<AudioBuffer | null> {
    let ctx: BaseAudioContext | null = this.context();
    if (!ctx) return null;
    if (rate) try { ctx = new OfflineAudioContext(2, 1, rate); } catch { /* a browser that has only its own rate */ }
    // some browsers say they play WebM and then cannot decode it here
    for (const type of new Set([this.format(), 'mp3'])) {
      try {
        const r = await fetch(`${path}.${type}${query}`);
        if (r.ok) return await ctx.decodeAudioData(await r.arrayBuffer());
      } catch {
        /* try the next format */
      }
    }
    return null;
  }

  ngOnDestroy(): void {
    this.observer?.disconnect();
    void this.ctx?.close().catch(() => undefined);
  }

  /** Opus in WebM where the browser plays it (Chrome, Firefox, newer Safari), MP3 elsewhere */
  private format(): 'webm' | 'mp3' {
    try {
      const a = this.doc.createElement('audio');
      return a.canPlayType('audio/webm; codecs="opus"') ? 'webm' : 'mp3';
    } catch {
      return 'mp3';
    }
  }

  private store(s: SoundSettings): void {
    this.state.set(s);
    if (this.master) this.master.gain.value = s.enabled ? s.volume * TRIM : 0;
    if (this.parts) for (const k of ['music', 'fight', 'ui'] as const) this.parts[k].gain.value = s[k];
    try {
      localStorage.setItem(KEY, JSON.stringify(s));
    } catch {
      /* private window: this session only */
    }
  }

  private load(): SoundSettings {
    try {
      return readSoundSettings(localStorage.getItem(KEY));
    } catch {
      return { ...DEFAULT_SOUND };
    }
  }
}
