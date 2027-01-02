import { FARM_DUNGEONS } from '../data/economy';
import { RAIDS, raidStage } from '../data/regulus';
import { STAGES } from '../data/stages';
import { foeHp, MOST_DAMAGE, quickestWin } from './fight-time';
import { nightmareStage } from './tower-modes';

describe('fight time', () => {
  it('knows what has to fall in every stage of the game', () => {
    const trials = new Set(FARM_DUNGEONS.filter(d => d.type === 'SKILL').map(d => d.stage));
    for (const s of [...STAGES, ...RAIDS.map(raidStage), ...FARM_DUNGEONS.map(d => d.stage)]) {
      if (s.mode === 'survive') expect(quickestWin(s, 300)).withContext(s.name ?? '').toBe(s.timeLimit - 1);
      else if (trials.has(s)) expect([foeHp(s), quickestWin(s, 300)]).withContext('echoes of the team').toEqual([0, 2]);
      else expect(foeHp(s)).withContext(s.name ?? '').toBeGreaterThan(100);
    }
    expect(foeHp(nightmareStage(1))).toBeGreaterThan(foeHp(STAGES[0]) * 2);
  });

  it('asks for less time the stronger the team, and for none that an honest team would miss', () => {
    expect(quickestWin(STAGES[9], 170)).toBeCloseTo(foeHp(STAGES[9]) / (170 * MOST_DAMAGE), 5);
    expect(quickestWin(STAGES[9], 340)).toBeCloseTo(quickestWin(STAGES[9], 170) / 2, 5);
    // the fastest win measured on every kind of stage (near-maxed 6★ teams, AUTO, full gauge): seconds at 340 ATK
    const best: [number, number][] = [[quickestWin(STAGES[0], 340), 6.2], [quickestWin(STAGES[4], 340), 13.6], [quickestWin(STAGES[9], 340), 58.7], [quickestWin(STAGES[19], 340), 75.2], [quickestWin(raidStage(RAIDS[0]), 340), 31.1], [quickestWin(FARM_DUNGEONS.find(d => d.id === 'ascension_1')!.stage, 340), 31.4]];
    for (const [least, real] of best) expect(least).toBeLessThan(real / 2);
    expect(quickestWin(STAGES[9], 0)).withContext('a team without ATK is no reason to divide by zero').toBeLessThan(Infinity);
  });
});
