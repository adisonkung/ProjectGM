import { SoundService } from '../../core/services/sound.service';

/** public/title/above-the-clouds: the user's song, with ROLL seconds of itself before and after (tools/audio/title_music.py) */
const FILE = 'title/above-the-clouds', ROLL = 0.25, LENGTH = 2704800 / 44100;
/** under the volume of the game */
const LEVEL = 0.8;
/** the player's choice on this page, on this device */
const KEY = 'eldervane-title-music';

/** the choice is made with the button of the title page or on the settings page */
export const titleMusicOn = (): boolean => {
  try { return localStorage.getItem(KEY) !== 'off'; } catch { return true; }
};
export function saveTitleMusic(on: boolean): void {
  try { localStorage.setItem(KEY, on ? 'on' : 'off'); } catch { /* private window */ }
}

/**
 * The song of the title page. It loops without a seam, goes through the volume of the game, and starts by itself where the
 * browser allows it; elsewhere the first tap on the page wakes the speaker (SoundService) and the song begins then.
 */
export class TitleMusic {
  /** the player wants it */
  wanted = titleMusicOn();
  private buffer?: Promise<AudioBuffer | null>;
  private ctx?: AudioContext;
  private playing?: { src: AudioBufferSourceNode; gain: GainNode; since: number };
  /** seconds into the song */
  private at = 0;
  private ended = false;

  constructor(private readonly sound: SoundService, private readonly changed: () => void) {}

  /** it can be heard right now */
  get heard(): boolean { return !!this.playing && this.ctx?.state === 'running'; }

  async play(): Promise<void> {
    const out = this.wanted && !this.playing && !this.ended ? this.sound.output('music') : null;
    if (!out) return;
    if (!this.ctx) (this.ctx = out.ctx).addEventListener('statechange', this.changed);
    const buffer = await (this.buffer ??= this.sound.decode(FILE));
    if (!buffer || !this.wanted || this.playing || this.ended) return;
    const src = out.ctx.createBufferSource(), gain = out.ctx.createGain(), now = out.ctx.currentTime;
    src.buffer = buffer;
    src.loop = true;
    src.loopStart = ROLL;
    src.loopEnd = ROLL + LENGTH;
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(LEVEL, now + 0.6);
    src.connect(gain).connect(out.master);
    src.start(now, ROLL + this.at);
    this.playing = { src, gain, since: now - this.at };
    // allowed at once on some devices; refused quietly until the first tap on the others
    if (out.ctx.state !== 'running') void out.ctx.resume().catch(() => undefined);
    this.changed();
  }

  /** silent for a moment (hidden tab, turned phone); `play` goes on from there */
  pause(seconds = 0.25): void {
    const p = this.playing;
    if (!p) return;
    this.playing = undefined;
    const now = p.gain.context.currentTime;
    this.at = Math.max(0, now - p.since) % LENGTH;
    p.gain.gain.cancelScheduledValues(now);
    p.gain.gain.setTargetAtTime(0, now, seconds / 4);
    p.src.stop(now + seconds);
    this.changed();
  }

  toggle(): void {
    this.wanted = !this.heard;
    saveTitleMusic(this.wanted);
    if (!this.wanted) return this.pause();
    // the button of this page also brings back a game that was switched off or turned down to nothing
    if (!this.sound.enabled()) this.sound.setEnabled(true);
    if (!this.sound.volume()) this.sound.setVolume(0.7);
    if (!this.sound.levels().music) this.sound.setLevel('music', 1);
    void this.ctx?.resume().catch(() => undefined);
    void this.play();
  }

  /** the page is left: fades out and forgets the song */
  end(seconds: number): void {
    this.pause(seconds);
    this.ended = true;
    this.buffer = undefined;
    this.ctx?.removeEventListener('statechange', this.changed);
  }
}
