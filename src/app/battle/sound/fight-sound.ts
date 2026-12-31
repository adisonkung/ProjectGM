import { Injectable, NgZone, OnDestroy, inject } from '@angular/core';
import { FIGHT_SFX_VERSION, HERO_SOUNDS, MONSTER_SOUNDS, RELIC_SOUNDS } from '../../core/data/fight-sounds.generated';
import { MONSTERS } from '../../core/data/monsters';
import { baseMonsterId } from '../../core/data/monsters-dungeon';
import { castClipTiming } from '../../core/data/sprites';
import { SoundService } from '../../core/services/sound.service';
import type { BattleEvent } from '../engine/battle-engine';
import { ActionSounds, SoundOut, Voice, VoiceStart } from './action-sounds';

/**
 * How loud a fight is (user 2026-12-28: only just well heard, never too loud when many heroes sound together). `LEVEL` sets how
 * hard the sounds press on the limiter: one skill already reaches it, so five at once are barely louder than one. `AFTER` is
 * the loudness of the whole (user 2026-12-30: a little quieter, .4 before). SOLAR_MIX in sound.service.ts goes with it.
 */
const LEVEL = 0.6, AFTER = 0.3;
/** real seconds */
const PAUSE_FADE = 0.06, CUT_FADE = 0.25;

/** who an event is about */
export interface Speaker { id: number; heroId?: string; sprite?: string; echo?: unknown; monster?: { definitionId: string } }

const SOUNDS = { ...HERO_SOUNDS, ...MONSTER_SOUNDS, ...RELIC_SOUNDS };
const nameOf = (u: Speaker | undefined): string | undefined => u?.heroId ?? (u?.monster && baseMonsterId(u.monster.definitionId));

/** everything these monsters can sound by: themselves, their skills and their phases */
export function monsterSoundNames(ids: Iterable<string>): string[] {
  return [...ids].flatMap(id => {
    const def = MONSTERS[id] ?? MONSTERS[baseMonsterId(id)], phases = def?.phases ?? [];
    return [baseMonsterId(id), ...(def?.skills ?? []),
      ...phases.flatMap(p => [p.id, ...Object.values(p.replaceSkills ?? {}), ...(p.enableSkills ?? []).map(e => e.id)])];
  });
}

/** every sound file the actions of these heroes, artifacts, monsters, skills and phases use */
export function fightSoundFiles(names: Iterable<string>): string[] {
  const of = new Set(names), files = new Set<string>();
  for (const [key, a] of Object.entries(SOUNDS))
    if (of.has(key.slice(0, key.lastIndexOf('-')))) for (const c of [...a.cues, ...(a.hits ?? []).flat()]) files.add(c[0]);
  return [...files];
}

/**
 * The sounds of heroes, their artifacts and monsters in a fight (battle page and sprite lab). Presentation only: it listens to the events of the
 * engine, a missing file or a browser without sound changes nothing. Files are decoded for who is in the fight and let go after it.
 */
@Injectable()
export class FightSound implements SoundOut, OnDestroy {
  private readonly sound = inject(SoundService);
  private readonly zone = inject(NgZone);
  private readonly actions = new ActionSounds(this, SOUNDS);
  private readonly buffers = new Map<string, AudioBuffer | null>();
  private bus: GainNode | null = null;
  private wanted = '';
  /** strikes of the teleport chain a unit is in */
  private readonly strikes = new Map<number, number>();

  /** loads the sounds of these heroes (and the artifacts they wear) and monsters (none while sound is off) and forgets everyone else's */
  prepare(heroes: Iterable<string>, monsters: Iterable<string> = []): Promise<void> {
    const out = this.sound.output('fight');
    if (!out) return Promise.resolve();
    const files = fightSoundFiles([...heroes, ...monsterSoundNames(monsters)]), wanted = (this.wanted = files.join());
    for (const f of this.buffers.keys()) if (!files.includes(f)) this.buffers.delete(f);
    return this.zone.runOutsideAngular(() => Promise.all(files.filter(f => !this.buffers.get(f)).map(async f => {
      const buffer = await this.sound.decode(`fight-sfx/${f}`, `?v=${FIGHT_SFX_VERSION}`);
      if (this.wanted === wanted) this.buffers.set(f, buffer);
    })).then(() => undefined));
  }

  /** something happened in the fight; `who` = the unit it is about */
  hear(e: BattleEvent, who: (id: number) => Speaker | undefined, speed: number): void {
    switch (e.type) {
      case 'attack':
      case 'cast': {
        const u = who(e.src);
        this.strikes.delete(e.src);
        // monsters send `cast` too, when one is done: theirs began with `castStart`
        if (u?.heroId || e.type === 'attack') this.actions.begin(e.src, nameOf(u), e.type === 'attack' ? 'attack' : e.kind, speed, !!u?.echo);
        break;
      }
      case 'castStart': this.actions.begin(e.src, e.id, 'cast', speed); break;
      case 'interrupt': this.actions.cut(e.dst); break;
      case 'castCancel': this.actions.cut(e.src); break;
      case 'broken':
        this.actions.cut(e.dst);
        this.actions.begin(e.dst, e.skill, 'broken', speed);
        break;
      case 'barrageImpact': this.actions.strike(e.src, e.skill, e.index); break;
      case 'stoneBroken': this.actions.begin(e.src, nameOf(who(e.src)), e.core ? 'core' : 'stone', speed); break;
      case 'artifact': this.actions.begin(e.src, e.kind, 'relic', speed); break;
      case 'bossPhase': this.actions.begin(e.src, e.phase, 'phase', speed); break;
      case 'retaliateStart': {
        const u = who(e.src);
        this.actions.begin(e.src, u?.heroId, 'retaliate', speed, !!u?.echo);
        break;
      }
      case 'projectile': this.actions.hit(e.src, e.index ?? 0, e.flight); break;
      case 'clip': {
        const n = this.strikes.get(e.src) ?? 0;
        this.strikes.set(e.src, n + 1);
        this.actions.hit(e.src, n, castClipTiming(who(e.src)?.sprite, e.clip).hit);
        break;
      }
      case 'death':
        if (e.part) break; // the stone was heard when it broke, and what he has thrown still comes down
        this.actions.fall(e.dst);
        this.actions.begin(e.dst, nameOf(who(e.dst)), 'death', speed);
        break;
      case 'WAVE_CLEARED':
      case 'ADVANCE_STARTED':
      case 'STAGE_CLEARED':
      case 'STAGE_FAILED': this.actions.settle(); break;
    }
  }

  /** game time passed (see ActionSounds) */
  advance(seconds: number, only?: number, castAt?: (src: number) => number | undefined): void { this.actions.advance(seconds, only, castAt); }
  flush(speed: number, ahead: number, into = 0, only?: number): void { this.actions.flush(speed, ahead, into, only); }
  get idle(): boolean { return this.actions.idle; }

  /** the fight stands still behind a menu: fade out, come back where the tails are by then */
  hold(on: boolean): void {
    if (on) this.actions.freeze();
    const ctx = this.bus?.context;
    if (ctx) this.bus!.gain.setTargetAtTime(on ? 0 : LEVEL, ctx.currentTime, PAUSE_FADE);
  }

  stop(): void { this.actions.stop(); this.strikes.clear(); }

  /** leaving the fight: silence and free memory */
  ngOnDestroy(): void {
    this.stop();
    this.wanted = '';
    this.buffers.clear();
    const bus = this.bus;
    this.bus = null;
    if (bus) setTimeout(() => bus.disconnect(), 400);
  }

  // ---------------------------------------------------------------- SoundOut
  now(): number { return performance.now() / 1000; }

  play(v: VoiceStart): Voice | null {
    const buffer = this.buffers.get(v.file), out = buffer && this.sound.output('fight');
    // before the first tap on the page the clock of the speaker stands still: a sound started now would come much later
    if (!buffer || !out || out.ctx.state !== 'running') return null;
    const { ctx } = out, left = buffer.duration - v.offset;
    if (left <= 0.03) return null;
    this.bus ??= this.makeBus(ctx, out.master);
    const src = ctx.createBufferSource(), gain = ctx.createGain(), at = ctx.currentTime + v.delay;
    src.buffer = buffer;
    src.playbackRate.value = v.rate;
    // joined in the middle: a short ramp instead of a click
    if (v.offset > 0) { gain.gain.setValueAtTime(0, at); gain.gain.linearRampToValueAtTime(v.gain, at + 0.008); }
    else gain.gain.value = v.gain;
    src.connect(gain).connect(this.bus);
    src.start(at, v.offset);
    let ends = at + left / v.rate, level = v.gain;
    const fade = (share: number, seconds: number, delay = 0): void => {
      const from = ctx.currentTime + delay;
      gain.gain.setTargetAtTime((level *= share), from, seconds / 3);
      if (!share && from + seconds < ends) src.stop((ends = from + seconds));
    };
    if (v.length && at + v.length + CUT_FADE < ends) fade(0, CUT_FADE, v.delay + v.length);
    return { fade, get done() { return ctx.currentTime >= ends; } };
  }

  /** fight level, then a limiter: five heroes at once never crackle */
  private makeBus(ctx: AudioContext, master: AudioNode): GainNode {
    const bus = ctx.createGain(), limit = ctx.createDynamicsCompressor(), after = ctx.createGain();
    bus.gain.value = LEVEL;
    after.gain.value = AFTER;
    limit.threshold.value = -12;
    limit.knee.value = 8;
    limit.ratio.value = 6;
    limit.attack.value = 0.003;
    limit.release.value = 0.16;
    bus.connect(limit).connect(after).connect(master);
    return bus;
  }
}
