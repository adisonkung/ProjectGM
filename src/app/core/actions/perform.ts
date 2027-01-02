import type { GameState } from '../models/game-state';
import { type Action, type Moment, Unreadable } from './action';

/** what a page sends: the name of an action and its arguments. null = an order the player took back before anybody had answered */
export type Order = { do: string; args?: unknown } | null;
/** `done` false = the order means nothing here, or it broke: nothing happened */
export interface Outcome { done: boolean; out?: unknown }

/** One order after the other on the save. One that cannot be done changes nothing and does not hold up the rest. */
export function perform(s: GameState, orders: readonly Order[], find: (name: string) => Action | undefined, at: Moment): { state: GameState; outcomes: Outcome[] } {
  let state = s;
  const outcomes = orders.map((o): Outcome => {
    const a = o && find(o.do);
    if (!o || !a) return { done: false };
    try {
      const [next, out] = a.run(state, a.read(o.args) as never, at);
      state = next;
      return { done: true, out };
    } catch (e) {
      if (!(e instanceof Unreadable)) console.error(o.do, e);
      return { done: false };
    }
  });
  return { state, outcomes };
}
