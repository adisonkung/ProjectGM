# Hero constellations

Open **ฮีโร่ → กลุ่มดาว** or `/heroes/1?tab=constellation`. Each owned hero starts with six unspent points for each of three alternative builds. Selecting A, B or C immediately activates that page. Choosing a star sets the path to that rank. Selecting the last lit star again removes a point. The + and − controls work one point at a time. Changes are saved automatically. A free reset clears the active page, with one undo until switching pages or leaving the editor.

[Existing hero folio used as reference](reference.webp) · [Single path](single.webp) · [Mixed build](mixed.webp) · [Compact desktop](compact.webp)

## Combat rules

The first two ranks each add 1.4 units of strength. The next four each add 0.8. A full path always reaches 6 units. No milestone multiplies the entire build. There are 84 ways to distribute all six points across four paths.

| Path | Six-point effect |
| --- | --- |
| นายพราน · Orion | +9% basic attack or healing bolt power, +3 percentage points of crit chance |
| มังกร · Draco | +6% skill and ultimate power including skill heals and shields. Each **pair of points** adds 1 BREAK to existing BREAK effects, up to +3 |
| โล่พิทักษ์ · Scutum | 4.5% less damage after gear reduction, +6% healing received |
| หงส์ · Cygnus | +7.5% outgoing healing and shield strength, 3% shorter remaining S1/S2 cooldown after gear and ascension |

All four paths work through the active hero's combat modifiers. Gear and Artifact caps are applied first. The engine still enforces its 22% combined cooldown reduction ceiling and 95 single-skill BREAK ceiling. No attack speed, gauge, base stat or team-wide bonus is added. Raw combat rating is unchanged. Check the stats and overview tabs for the active effects.

## Simulation

```sh
npx tsc -p tsconfig.sim.json
node dist/sim/tools/dev/constellation-sim.js 40 33
```

Two teams fight floors 7, 10, 13, 17 and 20 using the recommended equipment and skill profiles. The starter team and Garrick, Kael, Mirelle, Sylvara and Elira use auto placement, AUTO ultimates and the normal engine starting gauge. The simulator uses no Artifact or front-end full-gauge override. Class priorities in the script stay fixed between distributions. Each row runs the same 400 encounters with seeds 33–72, separate from the initial tuning sample.

| Points per hero | Wins | Win rate | Wins by floor in ascending order | Mean seconds on wins |
| --- | ---: | ---: | --- | ---: |
| Unspent | 146 | 36.50% | 29 / 35 / 35 / 27 / 20 | 93.31 |
| 6 | 175 | 43.75% | 35 / 39 / 38 / 34 / 29 | 91.25 |
| 5 + 1 | 168 | 42.00% | 33 / 39 / 38 / 34 / 24 | 88.57 |
| 4 + 2 | 176 | 44.00% | 31 / 40 / 35 / 36 / 34 | 91.09 |
| 3 + 3 | 167 | 41.75% | 27 / 40 / 35 / 32 / 33 | 94.05 |
| 2 + 2 + 2 | 182 | 45.50% | 33 / 38 / 36 / 40 / 35 | 93.60 |
| 2 + 2 + 1 + 1 | 169 | 42.25% | 32 / 38 / 36 / 36 / 27 | 88.88 |

Across these six fully spent distributions, the observed win rates span 3.75 percentage points. Encounter-specific differences are larger. For example, the pure build wins 35/80 on floor 7 and 29/80 on floor 20. The 2 + 2 + 2 split wins 33/80 and 35/80 respectively. These results cover selected class builds and teams. The unit suite separately verifies the legality and point limit of every full allocation.
