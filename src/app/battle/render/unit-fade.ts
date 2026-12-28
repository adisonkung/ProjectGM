/**
 * How visible a unit is while it falls, rises, blinks in or (an Echo) appears and dissolves: the same curves as the CSS
 * of board.component.scss, for the canvas. Asking the page for the number (getComputedStyle) settles every style in the
 * middle of a frame, and somebody falls all the time.
 */
export interface FadeState { alive: boolean; reviving: boolean; blink: boolean; echo: boolean; sprite: boolean; untargetable: boolean }

/** CSS `cubic-bezier(x1, y1, x2, y2)` at `t` (0–1) */
export function bezier(x1: number, y1: number, x2: number, y2: number, t: number): number {
  if (t <= 0 || t >= 1) return t <= 0 ? 0 : 1;
  const at = (a: number, b: number, s: number) => 3 * a * s * (1 - s) ** 2 + 3 * b * s * s * (1 - s) + s ** 3;
  let lo = 0, hi = 1, s = t;
  for (let i = 0; i < 18; i++) { if (at(x1, x2, s) < t) lo = s; else hi = s; s = (lo + hi) / 2; }
  return at(y1, y2, s);
}
const ease = (t: number): number => bezier(.25, .1, .25, 1, t);
const easeOut = (t: number): number => bezier(0, 0, .58, 1, t);

/** opacity `age` seconds after the unit got into this state; `from` = what it was before */
export function unitFade(u: FadeState, age: number, from = 1): number {
  if (u.reviving) return easeOut(age / .75);
  if (!u.alive) {
    if (u.echo) { const t = age / .6; return t < .35 ? .8 - .3 * easeOut(t / .35) : .5 * (1 - easeOut((t - .35) / .65)); }
    return from + ((u.sprite ? .55 : 0) - from) * ease((age - .2) / .6);
  }
  if (u.echo && age < .6) return easeOut(age / .6);
  if (u.blink) return easeOut(age / .3);
  return u.untargetable ? .4 : 1;
}
