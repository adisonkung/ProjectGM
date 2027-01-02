import { computed, effect, Injectable, signal } from '@angular/core';
import type { Action } from '../actions/action';
import type { Order, Outcome } from '../actions/perform';
import { newGameState } from '../data/starter';
import { GameState } from '../models/game-state';
import type { PostBox } from '../models/mail';
import { prepare, share } from '../rules/save';

const KEY = 'projectgm-save-v1';
/** everything a device kept before the save moved to the server: the save, its undo, and what the first version of the accounts noted */
const OLD = /^(projectgm-save|eldervane-cloud)/;

/** something the player did that the server has not answered yet */
export interface Waiting {
  order: Order;
  /** shown at once: the same again on top of the save of the server. Missing = only the server can tell what comes of it */
  again?: (s: GameState) => GameState;
  /** somebody waits for the result */
  answer?: (out: unknown) => void;
  /** nobody has to stand still for it */
  quiet?: boolean;
}

/**
 * The whole state of the game in one signal, and the only way to change it: actions (core/actions). With accounts the save lives on
 * the server, which does every action itself (CloudService carries them there); what the page shows meanwhile is that save with the
 * actions on top that are still on their way. Where nobody can sign in (`ng serve`, a preview of a branch, a server without a first
 * invite) the page does everything itself and this device keeps the save.
 */
@Injectable({ providedIn: 'root' })
export class SaveService {
  readonly state = signal<GameState>(this.load() ?? newGameState());
  /** true = no accounts here, so the save is written to this device */
  readonly here = signal(false);
  /** true = signed in: the server decides */
  online = false;
  readonly queue = signal<readonly Waiting[]>([]);
  /** the player stands still until the server has answered */
  readonly waiting = computed(() => this.queue().some(w => w.answer && !w.quiet));

  /** letters and notices written on the admin page (CloudService brings them) */
  readonly post = signal<PostBox>({ letters: [], notices: [] });

  /** the clock of this device (specs pin it), and how far the one of the server is ahead of it */
  clock: () => number = () => Date.now();
  private ahead = 0;
  /** the time of the game: whoever sets their phone to tomorrow sees no reward of tomorrow */
  now(): number { return this.clock() + this.ahead; }

  constructor() {
    effect(() => { const s = this.state(); if (this.here()) this.persist(s); });
  }

  /** Do it and show it at once. For everything without luck; the server does the same again and has the last word. */
  do<A, R>(action: Action<A, R>, args: A): R {
    const [next, out] = this.run(action, args, this.state());
    if (next === this.state()) return out;
    this.state.set(next);
    if (this.online) this.push({ order: { do: action.name, args }, again: s => this.run(action, args, s)[0] });
    return out;
  }

  /**
   * Ask for it and wait: for luck and for fights. null = the server did not do it, or nobody wanted to wait any longer.
   * `quiet` = the game goes on meanwhile. `patience` = milliseconds after which it is taken back.
   */
  ask<A, R>(action: Action<A, R>, args: A, { quiet, patience }: { quiet?: boolean; patience?: number } = {}): Promise<R | null> {
    if (this.online) return new Promise(resolve => {
      const w: Waiting = { order: { do: action.name, args }, quiet, answer: out => resolve(out as R | null) };
      this.push(w);
      if (patience) setTimeout(() => this.giveUp([w]), patience);
    });
    const [next, out] = action.run(this.state(), args, { now: this.now(), luck: Math.random, post: this.post() });
    this.state.set(next);
    return Promise.resolve(out);
  }

  /** The player does not want to wait for an answer that does not come. What is not done yet will not be done any more. */
  giveUp(whom = this.queue().filter(w => w.answer && !w.quiet)): void {
    const late = whom.filter(w => this.queue().includes(w));
    if (!late.length) return;
    this.queue.update(q => q.map(w => (late.includes(w) ? { order: null } : w)));
    late.forEach(w => w.answer!(null));
  }

  /**
   * The save as the server has it, after the first `outcomes.length` of the waiting actions. false when it cannot be read (broken,
   * or from a newer game than this page).
   */
  adopt(raw: unknown, now: number, outcomes: readonly Outcome[] = []): boolean {
    this.ahead = now - this.clock();
    const s = prepare(raw, now);
    if (!s) return false;
    const done = this.queue().slice(0, outcomes.length), left = this.queue().slice(outcomes.length);
    this.queue.set(left);
    this.state.set(share(this.state(), left.reduce((x, w) => w.again?.(x) ?? x, s)));
    done.forEach((w, i) => w.answer?.(outcomes[i].done ? outcomes[i].out ?? null : null));
    return true;
  }

  /** the first `n` waiting actions will not be done by anybody */
  drop(n: number): void {
    const gone = this.queue().slice(0, n);
    this.queue.update(q => q.slice(n));
    gone.forEach(w => w.answer?.(null));
  }

  /** a new game, and nothing of the one before */
  reset(): void {
    const open = this.queue();
    this.queue.set([]);
    this.post.set({ letters: [], notices: [] });
    this.state.set(newGameState());
    open.forEach(w => w.answer?.(null));
  }

  /** Put a state in place by hand, for specs. With accounts the next answer of the server takes it away again. */
  update(fn: (s: GameState) => GameState): void { this.state.update(fn); }

  /** With accounts nothing of a save stays on a device, also not one from before them (user, 2 January 2027: old saves may go). */
  forget(): void {
    this.here.set(false);
    try { Object.keys(localStorage).filter(k => OLD.test(k)).forEach(k => localStorage.removeItem(k)); } catch { /* no storage, nothing to forget */ }
  }

  private run<A, R>(action: Action<A, R>, args: A, s: GameState): readonly [GameState, R] {
    return action.run(s, args, { now: this.now(), post: this.post(), luck: () => { throw new Error(action.name + ' needs luck: ask the server'); } });
  }
  private push(w: Waiting): void { this.queue.update(q => [...q, w]); }

  private load(): GameState | null {
    try {
      const raw = localStorage.getItem(KEY);
      return raw ? prepare(JSON.parse(raw)) : null;
    } catch {
      return null;
    }
  }

  private persist(s: GameState): void {
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window or full: this visit only */ }
  }
}
