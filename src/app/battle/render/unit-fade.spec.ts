import { bezier, FadeState, unitFade } from './unit-fade';

const unit = (over: Partial<FadeState> = {}): FadeState => ({ alive: true, reviving: false, blink: false, echo: false, sprite: true, untargetable: false, ...over });

/** the same change as the browser plays it */
function css(target: number, timing: string, ms: number, delay: number, at: number, from: number): number {
  const el = document.body.appendChild(document.createElement('i'));
  const a = el.animate([{ opacity: from }, { opacity: target }], { duration: ms, delay, easing: timing, fill: 'both' });
  a.pause();
  a.currentTime = at;
  const value = Number(getComputedStyle(el).opacity);
  el.remove();
  return value;
}

describe('unit fades on the canvas', () => {
  it('follow the curves of the page', () => {
    for (const at of [0, 150, 260, 400, 620, 800, 1500]) {
      expect(unitFade(unit({ alive: false }), at / 1000)).withContext(`fallen ${at}`).toBeCloseTo(css(.55, 'ease', 600, 200, at, 1), 2);
      expect(unitFade(unit({ alive: false, sprite: false }), at / 1000)).toBeCloseTo(css(0, 'ease', 600, 200, at, 1), 2);
      expect(unitFade(unit({ reviving: true, alive: false }), at / 1000)).withContext(`rising ${at}`).toBeCloseTo(css(1, 'ease-out', 750, 0, at, 0), 2);
      expect(unitFade(unit({ blink: true }), at / 1000)).withContext(`blink ${at}`).toBeCloseTo(css(1, 'ease-out', 300, 0, at, 0), 2);
    }
    expect(bezier(.25, .1, .25, 1, .5)).toBeCloseTo(.802, 2);
  });

  it('stands clear when nothing happens, half gone when nobody can touch it, and an Echo leaves nothing', () => {
    expect(unitFade(unit(), 0)).toBe(1);
    expect(unitFade(unit({ untargetable: true }), 9)).toBe(.4);
    expect(unitFade(unit({ alive: false }), .1, .4)).toBe(.4);
    expect(unitFade(unit({ echo: true }), 0)).toBe(0);
    expect(unitFade(unit({ echo: true }), .7)).toBe(1);
    expect(unitFade(unit({ alive: false, echo: true }), 0)).toBeCloseTo(.8, 5);
    expect(unitFade(unit({ alive: false, echo: true }), 1)).toBeCloseTo(0, 5);
  });
});
