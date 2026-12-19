import { BattleEngine } from '../../battle/engine/battle-engine';
import { ENEMIES } from '../data/enemies';
import { FLOOR_BANDS, PATCH_1 } from '../data/progression';
import { STAGES } from '../data/stages';
import { newGameState } from '../data/starter';
import { NIGHTMARE_FLOORS, NIGHTMARE_UNLOCK_FLOOR } from '../data/tower-nightmare';
import { completeTowerRun } from './rewards';
import { teamToUnits } from './team';
import { completeNightmareRun, modeCleared, nightmareRewardBreakdown, nightmareStage, nightmareUnlocked, topFloor, towerStage } from './tower-modes';

const win = { win: true, deaths: 0, time: 30, participants: [] as number[] };

describe('tower difficulty modes', () => {
  it('every Normal floor has a Nightmare entry with a scale above 1 and first gold above repeat gold', () => {
    for (const s of STAGES) {
      const n = NIGHTMARE_FLOORS[s.floor];
      expect(n).withContext(`F${s.floor}`).toBeDefined();
      for (const k of ['hp', 'atk', 'def'] as const) expect(n.scale[k]).withContext(`F${s.floor} ${k}`).toBeGreaterThan(1);
      expect(n.firstGold).toBeGreaterThan(n.repeatGold);
    }
  });

  it('Nightmare opens after Normal F10 and floors open one by one', () => {
    const s = { ...newGameState(), cleared: NIGHTMARE_UNLOCK_FLOOR - 1 };
    expect(nightmareUnlocked(s)).toBeFalse();
    expect(topFloor(s, 'nightmare')).toBe(0);
    expect(topFloor(s, 'normal')).toBe(NIGHTMARE_UNLOCK_FLOOR);
    const open = { ...s, cleared: NIGHTMARE_UNLOCK_FLOOR };
    expect(topFloor(open, 'nightmare')).toBe(1);
    expect(topFloor({ ...open, nightmareCleared: 4 }, 'nightmare')).toBe(5);
    expect(topFloor({ ...open, nightmareCleared: 10 }, 'nightmare')).toBe(11);
    expect(topFloor({ ...open, nightmareCleared: 20 }, 'nightmare')).toBe(STAGES.length);
    expect(topFloor({ cleared: 20 }, 'normal')).toBe(20);
    expect(modeCleared({ ...open, nightmareCleared: 4 }, 'normal')).toBe(NIGHTMARE_UNLOCK_FLOOR);
  });

  it('a Nightmare stage is the Normal floor with its own id and the enemy scale', () => {
    const st = nightmareStage(3);
    expect(st.id).toBe('nightmare-3');
    expect(st.background).toBe(STAGES[2].background);
    expect(st.difficultyScale).toEqual(NIGHTMARE_FLOORS[3].scale);
    expect(towerStage(3, 'normal')).toBe(STAGES[2]);
    expect(STAGES[2].difficultyScale).toBeUndefined();
  });

  it('advances a chapter-one save to the last floor and only pays each new item bundle once', () => {
    let state = { ...newGameState(), cleared: 10 };
    expect(PATCH_1.floors).toBe(STAGES.length);
    expect(PATCH_1.endgameFloor).toBe(STAGES.at(-1)!.floor);
    for (let floor = 11; floor <= 20; floor++) {
      expect(topFloor(state, 'normal')).toBe(floor);
      expect(FLOOR_BANDS[floor].levels).toEqual([10, 10]);
      const first = completeTowerRun(state, floor, win);
      expect(first.breakdown!.final.items.map(i => i.itemId)).toEqual(['skill_tome_3', 'bt_stone_3']);
      expect(first.state.cleared).toBe(floor);
      const repeat = completeTowerRun(first.state, floor, win);
      expect(repeat.breakdown!.final.items).toEqual([]);
      expect(repeat.state.inventory).toEqual(first.state.inventory);
      state = repeat.state;
    }
    expect(topFloor(state, 'normal')).toBe(20);
  });

  it('the engine scales every enemy by the difficulty scale (on top of stage tuning)', () => {
    const s = newGameState();
    const allies = teamToUnits(s.team, s.heroes);
    const enemies = (floor: number, nightmare: boolean) => {
      const e = new BattleEngine({ allies, stage: nightmare ? nightmareStage(floor) : STAGES[floor - 1], enemyTemplates: ENEMIES, seed: 3 });
      return e.units.filter(u => u.side === 'enemy');
    };
    for (const floor of [1, 7]) {
      const normal = enemies(floor, false), hard = enemies(floor, true);
      const k = NIGHTMARE_FLOORS[floor].scale;
      expect(hard.length).toBe(normal.length);
      expect(normal.length).toBeGreaterThan(0);
      hard.forEach((u, i) => {
        expect(u.maxHp).withContext(`F${floor} ${u.name} hp`).toBeCloseTo(normal[i].maxHp * k.hp, -1);
        expect(u.atk).withContext(`F${floor} ${u.name} atk`).toBeCloseTo(normal[i].atk * k.atk, -1);
      });
    }
  });

  it('Nightmare clears pay gold only: first clear once, then repeat gold', () => {
    const s = { ...newGameState(), cleared: 10, gold: 0 };
    const exp = s.heroes.map(h => h.exp);
    const first = completeNightmareRun(s, 1, win);
    expect(first.breakdown!.kind).toBe('NIGHTMARE_FIRST');
    expect(first.state.gold).toBe(NIGHTMARE_FLOORS[1].firstGold);
    expect(first.state.nightmareCleared).toBe(1);
    expect(first.state.heroes.map(h => h.exp)).toEqual(exp);
    expect(first.state.cleared).toBe(10);
    const again = completeNightmareRun(first.state, 1, win);
    expect(again.breakdown!.kind).toBe('NIGHTMARE_REPEAT');
    expect(again.state.gold).toBe(NIGHTMARE_FLOORS[1].firstGold + NIGHTMARE_FLOORS[1].repeatGold);
    expect(nightmareRewardBreakdown(2, true).final).toEqual({ heroExp: 0, gold: NIGHTMARE_FLOORS[2].firstGold, items: [] });
  });

  it('a loss or a locked Nightmare grants nothing', () => {
    const s = { ...newGameState(), cleared: 10, gold: 0 };
    expect(completeNightmareRun(s, 1, { ...win, win: false }).state).toBe(s);
    const locked = { ...s, cleared: 9 };
    expect(completeNightmareRun(locked, 1, win).state).toBe(locked);
  });
});
