import { Injectable, computed, effect, inject, signal, untracked } from '@angular/core';
import { NavigationEnd, Router } from '@angular/router';
import { PageLoader } from '../../loading/page-loader.service';
import { MUSIC_VERSION, SONGS, SONG_ROLL, Song } from '../data/music.generated';
import { GameViewport } from '../game-viewport';
import { settings } from '../settings';
import { SoundService } from './sound.service';

/** seconds one song needs to give way to another */
const CROSS = 1.2;
/** the songs hold nothing above 16 kHz: decoded at this rate they sound the same and take a third less memory (27 MB each) */
const RATE = 32000;
/** pages with their own song (title) or for listening to something else (test rooms) */
const QUIET = /^\/(lab|sprite-lab|echo-lab)?$/;

/**
 * The music under the game: one song at a time, looped without a seam, through the volume of the game. Every page has the song of
 * the lobby except the title page, the test rooms and a fight, which says itself what it wants (`play`). It rests while the page
 * is hidden, the phone is upright or sound is off, and goes on from there. Only the song that plays and the one announced as
 * `next` stay in memory.
 */
@Injectable({ providedIn: 'root' })
export class MusicService {
  private readonly sound = inject(SoundService);
  private readonly loader = inject(PageLoader);
  private readonly router = inject(Router);
  private readonly viewport = inject(GameViewport);
  private readonly hidden = signal(document.hidden);
  private readonly allowed = computed(() => this.sound.enabled() && this.sound.volume() > 0 && this.sound.levels().music > 0
    && (!this.hidden() || settings().musicAway) && !this.viewport.portrait());
  private readonly buffers = new Map<Song, Promise<AudioBuffer | null>>();
  /** seconds into each song when it last stopped */
  private readonly at: Partial<Record<Song, number>> = {};
  private started = false;
  private visit = 0;
  private asked: Song | null = null;
  private fade = CROSS;
  private playing?: { song: Song; src: AudioBufferSourceNode; gain: GainNode; since: number };

  constructor() {
    effect(() => { this.allowed(); untracked(() => this.sync()); });
  }

  /** from now on the pages have their music (the app calls it once) */
  start(): void {
    this.started = true;
    document.addEventListener('visibilitychange', () => this.hidden.set(document.hidden));
    this.router.events.subscribe(e => { if (e instanceof NavigationEnd) this.open(e.urlAfterRedirects); });
  }

  /** `fade` = seconds until the old song is gone and this one is there; `next` = the song after this one, loaded ahead */
  play(song: Song | null, { fade = CROSS, next }: { fade?: number; next?: Song | null } = {}): void {
    // a boss always comes in with his opening, the others go on where they were
    if (song === 'boss' && this.asked !== 'boss') delete this.at.boss;
    this.asked = song;
    this.fade = fade;
    for (const s of this.buffers.keys()) if (s !== song && s !== next) this.buffers.delete(s);
    this.sync();
    if (next && this.started && this.allowed()) void this.load(next);
  }

  private open(url: string): void {
    const page = url.split(/[?#]/)[0] || '/', visit = ++this.visit;
    if (page === '/battle') return;
    if (QUIET.test(page)) this.play(null, { fade: 0.6 });
    // the song of the title page, or of the fight, goes with the loading screen
    else void this.loader.opened().then(() => { if (visit === this.visit) this.play('lobby', { fade: 1.8 }); });
  }

  private due(): Song | null { return this.started && this.allowed() ? this.asked : null; }

  private sync(): void {
    const song = this.due();
    if (!song) return this.stop(this.asked ? 0.3 : this.fade); // only resting, or over
    if (this.playing?.song === song || !this.sound.output('music')) return;
    // the old song stays until the new one is here
    void this.load(song).then(buffer => {
      if (this.due() !== song || this.playing?.song === song) return;
      this.stop();
      if (buffer) this.begin(song, buffer);
    });
  }

  private load(song: Song): Promise<AudioBuffer | null> {
    let p = this.buffers.get(song);
    if (!p) {
      this.buffers.set(song, p = this.sound.decode(`music/${song}`, `?v=${MUSIC_VERSION}`, RATE));
      // not there this time: the next page asks again
      void p.then(b => { if (!b && this.buffers.get(song) === p) this.buffers.delete(song); });
    }
    return p;
  }

  private begin(song: Song, buffer: AudioBuffer): void {
    const out = this.sound.output('music');
    if (!out) return;
    const { ctx, master } = out, now = ctx.currentTime, { length, gain: level } = SONGS[song];
    const from = this.at[song] ?? 0;
    const src = ctx.createBufferSource(), gain = ctx.createGain();
    src.buffer = buffer;
    src.loop = true;
    src.loopStart = SONG_ROLL;
    src.loopEnd = SONG_ROLL + length;
    gain.gain.setValueAtTime(0, now);
    gain.gain.setTargetAtTime(level, now, this.fade / 4);
    src.connect(gain).connect(master);
    src.start(now, SONG_ROLL + from);
    this.playing = { song, src, gain, since: now - from };
    // allowed at once on some devices; refused quietly until the first tap on the others
    if (ctx.state !== 'running') void ctx.resume().catch(() => undefined);
  }

  private stop(fade = this.fade): void {
    const p = this.playing;
    if (!p) return;
    this.playing = undefined;
    const now = p.gain.context.currentTime;
    this.at[p.song] = Math.max(0, now - p.since) % SONGS[p.song].length;
    p.gain.gain.setTargetAtTime(0, now, fade / 5);
    p.src.stop(now + fade * 1.4);
  }
}
