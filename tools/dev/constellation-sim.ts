/** Compare identical teams, stages and seeds. No front-end full-ultimate debug override. */
import { BattleEngine } from '../../src/app/battle/engine/battle-engine';
import { ENEMIES } from '../../src/app/core/data/enemies';
import { HERO_BY_ID } from '../../src/app/core/data/heroes';
import { FLOOR_BANDS, POWER_PROFILES } from '../../src/app/core/data/progression';
import { STAGES } from '../../src/app/core/data/stages';
import { STARTER_TEAM } from '../../src/app/core/data/starter';
import { StarPath } from '../../src/app/core/models/constellation';
import { HeroClass } from '../../src/app/core/models/hero';
import { emptyBuild } from '../../src/app/core/rules/constellation';
import { applyProfile } from '../../src/app/core/rules/progression';
import { autoPlace, teamToUnits } from '../../src/app/core/rules/team';

declare const process: { argv: string[] };
const seeds = Number(process.argv[2] ?? 12);
const firstSeed = Number(process.argv[3] ?? 1);
const teams = [STARTER_TEAM, ['garrick', 'kael', 'mirelle', 'sylvara', 'elira']];
const order: Record<HeroClass, StarPath[]> = {
  tank: ['scutum', 'cygnus', 'draco', 'orion'],
  healer: ['cygnus', 'draco', 'scutum', 'orion'],
  mage: ['draco', 'cygnus', 'orion', 'scutum'],
  fighter: ['draco', 'orion', 'scutum', 'cygnus'],
  archer: ['orion', 'draco', 'cygnus', 'scutum'],
  assassin: ['orion', 'draco', 'scutum', 'cygnus'],
};

for (const allocation of [[0], [6], [5, 1], [4, 2], [3, 3], [2, 2, 2], [2, 2, 1, 1]]) {
  let runs = 0, wins = 0, seconds = 0, deaths = 0;
  const perFloor: number[] = [];
  for (const floor of [7, 10, 13, 17, 20]) {
    const band = FLOOR_BANDS[floor], profile = POWER_PROFILES[band.simProfile];
    const start = wins;
    for (const team of teams) {
      const heroes = team.map((templateId, i) => {
        const h = applyProfile({ uid: i + 1, templateId, potential: 'B', level: 1 }, profile, band.simLevel);
        const page = emptyBuild();
        allocation.forEach((n, j) => page[order[HERO_BY_ID[templateId].cls][j]] = n);
        if (allocation[0]) h.constellation = { active: 0, pages: [page, emptyBuild(), emptyBuild()] };
        return h;
      });
      const allies = teamToUnits(autoPlace(heroes), heroes);
      for (let seed = firstSeed; seed < firstSeed + seeds; seed++) {
        const e = new BattleEngine({ allies, stage: STAGES[floor - 1], enemyTemplates: ENEMIES, seed, autoUlt: true });
        while (!e.result && e.time < 300) { e.step(.05); e.drainEvents(); }
        if (e.result === 'win') { wins++; seconds += e.time; }
        deaths += e.metrics.deaths;
        runs++;
      }
    }
    perFloor.push(wins - start);
  }
  console.log(JSON.stringify({ allocation, wins, runs, perFloor,
    clearSeconds: wins ? +(seconds / wins).toFixed(2) : null, deaths: +(deaths / runs).toFixed(2) }));
}
