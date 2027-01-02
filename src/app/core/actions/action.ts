import type { GameState } from '../models/game-state';
import type { PostBox } from '../models/mail';
import type { MissionEvent } from '../models/mission';
import { recordMission } from '../rules/missions';

/**
 * Everything that changes a save is an action: a name, its arguments, and one pure function. The page runs it to show the result
 * at once, the server runs the same function on the save it keeps, with its own clock and its own luck, and that result counts.
 * So an action never reads `Date.now()` or `Math.random()`, never trusts an argument it did not read, and takes what the player
 * owns, costs and may do from the state, never from the arguments.
 */
export interface Moment {
  now: number;
  /** 0 ≤ x < 1. Only an action that is asked (SaveService.ask) may use it: nobody but the server throws the dice */
  luck: () => number;
  /** letters and notices written on the admin page, as far as this player may see them */
  post?: PostBox;
}
export interface Action<A = never, R = unknown> {
  name: string;
  /** arguments from a stranger → the ones this action knows; throws `Unreadable` */
  read: Read<A>;
  /** The same state back = refused, nothing happened. One that is asked never answers null for "done": null is also what comes when nobody answered */
  run(s: GameState, args: A, at: Moment): readonly [GameState, R];
}
export const action = <A, R>(name: string, read: Read<A>, run: (s: GameState, args: A, at: Moment) => readonly [GameState, R]): Action<A, R> => ({ name, read, run });

/** for a rule that answers with a new state or null */
export const done = (s: GameState, next: GameState | null): readonly [GameState, boolean] => [next ?? s, !!next && next !== s];
/** counts for the missions */
export const count = (s: GameState, event: MissionEvent, at: Moment, n = 1): GameState => recordMission(s, event, n, at.now);

// ---------------------------------------------------------------- reading arguments
export class Unreadable extends Error {}
export type Read<T> = (raw: unknown) => T;
type Of<S> = { [K in keyof S]: S[K] extends Read<infer T> ? T : never };

const no = (): never => { throw new Unreadable(); };
export const nothing: Read<Record<never, never>> = () => ({});
export const whole = (min = 0, max = Number.MAX_SAFE_INTEGER): Read<number> => v => (Number.isSafeInteger(v) && (v as number) >= min && (v as number) <= max ? v as number : no());
export const amount: Read<number> = v => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : no());
export const flag: Read<boolean> = v => (typeof v === 'boolean' ? v : no());
/** a word that is looked up somewhere: never one every object answers to */
export const text = (max = 60): Read<string> => v => (typeof v === 'string' && v.length <= max && !(v in Object.prototype) ? v : no());
export const oneOf = <const T extends string | number>(...list: readonly T[]): Read<T> => v => (list.includes(v as T) ? v as T : no());
export const maybe = <T>(read: Read<T>): Read<T | undefined> => v => (v === undefined || v === null ? undefined : read(v));
export const list = <T>(read: Read<T>, max: number): Read<T[]> => v => (Array.isArray(v) && v.length <= max ? v.map(read) : no());
export const shape = <S extends Record<string, Read<unknown>>>(s: S): Read<Of<S>> => v =>
  (v && typeof v === 'object' ? Object.fromEntries(Object.keys(s).map(k => [k, s[k]((v as Record<string, unknown>)[k])])) as Of<S> : no());

export const uid = whole(1);
