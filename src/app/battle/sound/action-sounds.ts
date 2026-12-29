import { SoundAction, SoundCue } from '../../core/models/sound';

/** what a hero does, `cast` = the skill of a monster (named by the skill), or a moment of its own */
export type SoundSlot = 'attack' | 'skill' | 'skill2' | 'ult' | 'cast' | Moment;
/** neither replaces what the unit is doing nor ends with it */
type Moment = 'retaliate' | 'phase' | 'broken' | 'stone' | 'core' | 'strike' | 'relic' | 'death';
const MOMENTS: readonly SoundSlot[] = ['retaliate', 'phase', 'broken', 'stone', 'core', 'strike', 'relic', 'death'];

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

interface Due {
  at: number;
  cue?: SoundCue;
  hush?: number;
  /** held in the middle: goes on where it would be now, at this share of its level */
  again?: number;
}
interface Ringing { voice: Voice; layer: number; due: Due; share: number }
/** how many of a kind sound at once: within `gap` the second is lower and a third is not heard, nor more than `max` within `span` (real seconds) */
interface Crowd { gap: number; span: number; max: number }
interface Act {
  src: number;
  slot: SoundSlot;
  def: SoundAction;
  /** game seconds since it began */
  t: number;
  due: Due[];
  voices: Ringing[];
  gain: number;
  rate: number;
  /** real time of its start, and who it is counted with */
  born: number;
  crowd?: Crowd;
  /** already on its way to the target: lands even if the one who sent it falls */
  loose?: boolean;
}

const HEROES: Crowd = { gap: 0.07, span: 0.35, max: 3 }, FOES: Crowd = { gap: 0.1, span: 0.45, max: 2 }, FALLS: Crowd = { gap: 0.12, span: 0.5, max: 2 };
/** artifacts sound on top of the skill that set them off */
const RELICS: Crowd = { gap: 0.1, span: 0.4, max: 2 };
/** voices at once: above the first number basic attacks stay silent, above the second everything new */
const BUSY = 26, FULL = 44;
/** a sound that comes too late skips its beginning, but never the last bit before its loudest point (seconds) */
const KEEP = 0.04;
/** how far other sounds step back under an Ultimate */
const DUCK = 0.35;
/** a hush takes this long (seconds) · a cast that is stopped · a cast that has to wait */
const HUSH = 0.05, CUT = 0.12, HOLD = 0.2;
/** Echoes (the Skill Trial's shadow heroes) sound like their hero, lower and further away */
const ECHO = { gain: 0.7, rate: 0.86 };

/**
 * Plays the sounds of actions on the clock of the fight. The page tells it what happens (`begin`, `hit`, `fall` …),
 * advances it by the game time it advances everything else, and calls `flush` on every frame: whatever is due until the next
 * one is started then, for its exact moment. So the sounds hold still with the fight (pause, hit-stop, another
 * hero's Ultimate) and close up at ×2 / ×4 without changing their pitch.
 */
export class ActionSounds {
  private acts: Act[] = [];
  private readonly latest = new Map<number, Act>();
  /** real time of the last part of a skill that came down */
  private struck = -Infinity;

  constructor(
    private readonly out: SoundOut,
    private readonly defs: Record<string, SoundAction>,
    private readonly random: () => number = Math.random,
  ) {}

  /** a unit starts an action; `name` = the hero, the monster, its skill, its phase or the artifact it wears */
  begin(src: number, name: string | undefined, slot: SoundSlot, speed = 1, echo = false): void {
    const def = this.defs[`${name}-${slot}`], moment = MOMENTS.includes(slot);
    if (!moment) this.latest.delete(src);
    if (!def) return;
    const now = this.out.now();
    // an artifact that strikes several foes at once is heard once
    if (slot === 'relic' && this.acts.some(a => a.src === src && a.def === def && now - a.born < 0.05)) return;
    let gain = 1, rate = 1;
    const crowd = def.rank === 'boss' ? undefined : slot === 'death' ? FALLS : slot === 'relic' ? RELICS : slot !== 'attack' ? undefined : def.rank ? FOES : HEROES;
    if (slot === 'attack' || crowd) {
      const ages = crowd ? this.acts.filter(a => a.crowd === crowd).map(a => now - a.born) : [];
      const near = ages.filter(t => t < crowd!.gap).length;
      if (near > 1 || (crowd && ages.filter(t => t < crowd.span).length >= crowd.max) || this.voices() > (slot === 'relic' ? FULL : BUSY)) return;
      // the same blow many times a minute: never twice exactly alike, and quieter when a fast fight packs them together
      gain = (0.7 + 0.2 * this.random()) * (near ? 0.7 : 1) * (speed >= 4 ? 0.65 : speed >= 2 ? 0.82 : 1);
      rate = 0.98 + 0.04 * this.random();
    }
    if (echo) { gain *= ECHO.gain; rate *= ECHO.rate; }
    if (slot === 'ult') for (const a of this.acts) for (const v of a.voices) v.voice.fade(DUCK, 0.12);
    const act: Act = { src, slot, def, t: 0, voices: [], gain, rate, born: now, crowd, loose: moment && slot !== 'retaliate',
      due: [...def.cues.map(cue => ({ at: cue[1], cue })), ...(def.hush ?? []).map((h, i) => ({ at: h[0], hush: i }))] };
    this.acts.push(act);
    if (!moment) this.latest.set(src, act);
  }

  /** hit `n` of the action `src` is in will land in `seconds` of game time (a shot left, a strike clip began) */
  hit(src: number, n: number, seconds: number): void {
    const act = this.latest.get(src), cues = act?.def.hits?.[n];
    if (!act || !cues?.length) return;
    this.acts.push({ ...act, t: 0, voices: [], loose: true, crowd: undefined, due: cues.map(cue => ({ at: cue[1] + seconds, cue })) });
  }

  /** part `n` of a skill that comes down piece by piece hit the ground: what never lands is never heard */
  strike(src: number, name: string, n: number): void {
    const def = this.defs[`${name}-cast`], cues = def?.hits?.[n], born = this.out.now();
    // at x4 they come faster than an ear can tell apart: some are left out, never the last
    if (!cues?.length || (n < def.hits!.length - 1 && born - this.struck < 0.045)) return;
    this.struck = born;
    this.acts.push({ src, slot: 'strike', def, t: 0, voices: [], gain: 1, rate: 1, born, loose: true, due: cues.map(cue => ({ at: cue[1], cue })) });
  }

  /**
   * Game time passed; `only` = the unit whose Ultimate plays while everyone else holds still. `castAt` = how many of its own
   * seconds the cast of a unit has behind it: a slowed caster charges longer, and its release still sounds on time.
   */
  advance(seconds: number, only?: number, castAt?: (src: number) => number | undefined): void {
    for (const a of this.acts) {
      if (only != null && a.src !== only) continue;
      const cast = a.slot === 'cast' && this.latest.get(a.src) === a ? castAt?.(a.src) : undefined;
      // less than it had already: the unit casts something new that is announced only after this step
      a.t = cast != null && cast >= a.t ? cast : a.t + seconds;
    }
  }

  /** the fight waits (an Ultimate of `except`, a menu): long charges stop where they are and go on from there */
  freeze(except?: number): void {
    for (const a of this.acts) {
      if (a.slot !== 'cast' || a.src === except) continue;
      for (const v of a.voices) if (!v.voice.done) {
        v.voice.fade(0, HOLD);
        a.due.push({ ...v.due, again: v.share });
      }
      a.voices = [];
    }
  }

  /** the cast of `src` was stopped: its charge breaks off, and nothing of what it was for is heard */
  cut(src: number): void {
    const act = this.latest.get(src);
    if (act?.slot !== 'cast') return;
    this.latest.delete(src);
    this.silence(act, CUT);
  }

  /**
   * Starts everything due within the next `ahead` real seconds. `speed` = game seconds per real second, `into` = game seconds
   * the picture is past the last `advance` (between two steps of the engine).
   */
  flush(speed: number, ahead: number, into = 0, only?: number): void {
    if (only != null) this.freeze(only);
    for (const a of this.acts) {
      if (only != null && a.src !== only) continue;
      const later: Due[] = [];
      for (const d of a.due) {
        const lead = d.cue ? (d.cue[2] / a.rate) * speed : HUSH * speed;
        const wait = (d.at - lead - a.t - into) / speed;
        if (wait >= ahead) later.push(d);
        else if (d.cue) this.start(a, d, d.cue, wait, speed);
        else for (const v of a.voices) if (v.layer <= d.hush!) {
          const keep = a.def.hush![d.hush!][1];
          v.voice.fade(keep, HUSH, Math.max(0, wait));
          v.share *= keep;
        }
      }
      a.due = later;
      a.voices = a.voices.filter(v => !v.voice.done);
    }
    this.acts = this.acts.filter(a => a.due.length || a.voices.length || this.latest.get(a.src) === a);
  }

  private start(a: Act, due: Due, [file, , lead, level, pitch = 1, skip = 0, layer = 0]: SoundCue, wait: number, speed: number): void {
    if (this.voices() > (a.slot === 'attack' ? BUSY : FULL)) return;
    const rate = pitch * a.rate, share = due.again ?? 1, late = Math.max(0, -wait) * rate;
    const voice = this.out.play({ file, rate, gain: level * a.gain * share, delay: Math.max(0, wait),
      // too late for its beginning (a fast fight, a short flight): join it where it would be now
      offset: skip + (due.again != null ? late : Math.min(late, Math.max(0, lead - KEEP) * pitch)),
      ...(speed > 1 ? { length: 3 / speed } : {}) });
    if (voice) a.voices.push({ voice, layer, due, share });
  }

  private silence(a: Act, seconds: number): void {
    a.due = [];
    for (const v of a.voices) v.voice.fade(0, seconds);
  }

  private voices(): number { return this.acts.reduce((n, a) => n + a.voices.length, 0); }

  /** `src` fell: what it was about to do is not heard any more (its shots in the air still land) */
  fall(src: number): void {
    this.latest.delete(src);
    for (const a of this.acts) if (a.src === src && !a.loose) this.silence(a, 0.25);
  }

  /** the wave / stage is over: only what is about to sound still does, and the fall of the last one */
  settle(keep = 0.4): void {
    this.latest.clear();
    for (const a of this.acts) if (a.slot !== 'death') a.due = a.due.filter(d => d.at - (d.cue?.[2] ?? 0) <= a.t + keep);
  }

  /** silence, at once */
  stop(): void {
    for (const a of this.acts) for (const v of a.voices) v.voice.fade(0, 0.08);
    this.acts = [];
    this.latest.clear();
  }

  get idle(): boolean { return !this.acts.some(a => a.due.length); }
}
