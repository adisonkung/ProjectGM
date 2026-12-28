import { SoundAction, SoundCue } from '../../core/models/sound';

/** attack | skill | skill2 | ult, or a moment of its own (`retaliate`) */
export type SoundSlot = 'attack' | 'skill' | 'skill2' | 'ult' | 'retaliate';

export interface VoiceStart {
  file: string;
  gain: number;
  rate: number;
  /** seconds into the file where it begins */
  offset: number;
  /** real seconds until it begins */
  delay: number;
  /** real seconds it may sound (fast fights cut long tails) */
  length?: number;
}
export interface Voice {
  /** moves the level to `share` of what it is now */
  fade(share: number, seconds: number, delay?: number): void;
  readonly done: boolean;
}
/** Web Audio in the game, a list in tests */
export interface SoundOut {
  play(v: VoiceStart): Voice | null;
  /** real seconds */
  now(): number;
}

interface Due { at: number; cue?: SoundCue; hush?: number }
interface Act {
  src: number;
  slot: SoundSlot;
  def: SoundAction;
  /** game seconds since it began */
  t: number;
  due: Due[];
  voices: { voice: Voice; layer: number }[];
  gain: number;
  rate: number;
  /** real time of its start (limits how many basic attacks sound at once) */
  born: number;
  /** already on its way to the target: lands even if the one who sent it falls */
  loose?: boolean;
}

/** basic attacks (seconds, real time): of those within `BASIC_GAP` the second is lower and a third is not heard, nor a fourth within `BASIC_SPAN` */
const BASIC_GAP = 0.07, BASIC_SPAN = 0.35, BASIC_MAX = 3;
/** voices at once: above the first number basic attacks stay silent, above the second everything new */
const BUSY = 26, FULL = 44;
/** a sound that comes too late skips its beginning, but never the last bit before its loudest point (seconds) */
const KEEP = 0.04;
/** how far other sounds step back under an Ultimate */
const DUCK = 0.35;
/** a hush takes this long (seconds) */
const HUSH = 0.05;
/** Echoes (the Skill Trial's shadow heroes) sound like their hero, lower and further away */
const ECHO = { gain: 0.7, rate: 0.86 };

/**
 * Plays the sounds of hero actions on the clock of the fight. The page tells it what happens (`begin`, `hit`, `fall` …),
 * advances it by the game time it advances everything else, and calls `flush` on every frame: whatever is due until the next
 * one is started then, for its exact moment. So the sounds hold still with the fight (pause, hit-stop, another
 * hero's Ultimate) and close up at ×2 / ×4 without changing their pitch.
 */
export class ActionSounds {
  private acts: Act[] = [];
  private readonly latest = new Map<number, Act>();

  constructor(
    private readonly out: SoundOut,
    private readonly defs: Record<string, SoundAction>,
    private readonly random: () => number = Math.random,
  ) {}

  /** a hero starts an action */
  begin(src: number, hero: string | undefined, slot: SoundSlot, speed = 1, echo = false): void {
    const def = this.defs[`${hero}-${slot}`];
    if (slot !== 'retaliate') this.latest.delete(src);
    if (!def) return;
    const now = this.out.now();
    let gain = 1, rate = 1;
    if (slot === 'attack') {
      const ages = this.acts.filter(a => a.slot === 'attack' && !a.loose).map(a => now - a.born);
      const near = ages.filter(t => t < BASIC_GAP).length;
      if (near > 1 || ages.filter(t => t < BASIC_SPAN).length >= BASIC_MAX || this.voices() > BUSY) return;
      // the same blow many times a minute: never twice exactly alike, and quieter when a fast fight packs them together
      gain = (0.7 + 0.2 * this.random()) * (near ? 0.7 : 1) * (speed >= 4 ? 0.65 : speed >= 2 ? 0.82 : 1);
      rate = 0.98 + 0.04 * this.random();
    }
    if (echo) { gain *= ECHO.gain; rate *= ECHO.rate; }
    if (slot === 'ult') for (const a of this.acts) for (const v of a.voices) v.voice.fade(DUCK, 0.12);
    const act: Act = { src, slot, def, t: 0, voices: [], gain, rate, born: now,
      due: [...def.cues.map(cue => ({ at: cue[1], cue })), ...(def.hush ?? []).map((h, i) => ({ at: h[0], hush: i }))] };
    this.acts.push(act);
    if (slot !== 'retaliate') this.latest.set(src, act);
  }

  /** hit `n` of the action `src` is in will land in `seconds` of game time (a shot left, a strike clip began) */
  hit(src: number, n: number, seconds: number): void {
    const act = this.latest.get(src), cues = act?.def.hits?.[n];
    if (!act || !cues?.length) return;
    this.acts.push({ ...act, t: 0, voices: [], loose: true, due: cues.map(cue => ({ at: cue[1] + seconds, cue })) });
  }

  /** game time passed; `only` = the unit whose Ultimate plays while everyone else holds still */
  advance(seconds: number, only?: number): void {
    for (const a of this.acts) if (only == null || a.src === only) a.t += seconds;
  }

  /**
   * Starts everything due within the next `ahead` real seconds. `speed` = game seconds per real second, `into` = game seconds
   * the picture is past the last `advance` (between two steps of the engine).
   */
  flush(speed: number, ahead: number, into = 0, only?: number): void {
    for (const a of this.acts) {
      if (only != null && a.src !== only) continue;
      const later: Due[] = [];
      for (const d of a.due) {
        const lead = d.cue ? (d.cue[2] / a.rate) * speed : HUSH * speed;
        const wait = (d.at - lead - a.t - into) / speed;
        if (wait >= ahead) later.push(d);
        else if (d.cue) this.start(a, d.cue, wait, speed);
        else for (const v of a.voices) if (v.layer <= d.hush!) v.voice.fade(a.def.hush![d.hush!][1], HUSH, Math.max(0, wait));
      }
      a.due = later;
      a.voices = a.voices.filter(v => !v.voice.done);
    }
    this.acts = this.acts.filter(a => a.due.length || a.voices.length || this.latest.get(a.src) === a);
  }

  private start(a: Act, [file, , lead, level, pitch = 1, skip = 0, layer = 0]: SoundCue, wait: number, speed: number): void {
    if (this.voices() > (a.slot === 'attack' ? BUSY : FULL)) return;
    const rate = pitch * a.rate;
    const voice = this.out.play({ file, rate, gain: level * a.gain, delay: Math.max(0, wait),
      // too late for its beginning (a fast fight, a short flight): join it where it would be now
      offset: skip + Math.min(Math.max(0, -wait) * rate, Math.max(0, lead - KEEP) * pitch),
      ...(speed > 1 ? { length: 3 / speed } : {}) });
    if (voice) a.voices.push({ voice, layer });
  }

  private voices(): number { return this.acts.reduce((n, a) => n + a.voices.length, 0); }

  /** `src` fell: what it was about to do is not heard any more (its shots in the air still land) */
  fall(src: number): void {
    this.latest.delete(src);
    for (const a of this.acts) if (a.src === src && !a.loose) { a.due = []; for (const v of a.voices) v.voice.fade(0, 0.25); }
  }

  /** the wave / stage is over: only what is about to sound still does */
  settle(keep = 0.4): void {
    this.latest.clear();
    for (const a of this.acts) a.due = a.due.filter(d => d.at - (d.cue?.[2] ?? 0) <= a.t + keep);
  }

  /** silence, at once */
  stop(): void {
    for (const a of this.acts) for (const v of a.voices) v.voice.fade(0, 0.08);
    this.acts = [];
    this.latest.clear();
  }

  get idle(): boolean { return !this.acts.some(a => a.due.length); }
}
