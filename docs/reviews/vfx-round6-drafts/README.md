# Eight skill effects, round 6 · code drafts — Claude, 2026-12-22

Branch `wip/claude-vfx-drafts-round6`, on top of the unmerged `wip/claude-vfx-blender-round5`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

All 29 effects that had not been redrawn were played in the sprite lab; these eight looked weakest next to the redrawn ones. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Clip | Draft |
| --- | --- | --- |
| Elira S1 | [elira-s1.mp4](elira-s1.mp4) | The gem of her staff catches like a wick; a gold lantern swings in over the ally, opens its doors and pours the light of home down, with a ring of small flames at the feet |
| Elira S2 | [elira-s2.mp4](elira-s2.mp4) | Great white wings open behind the ally and shut in front as a shield, sealed by a small sun; the feathers let go |
| Lucien S1 | [lucien-s1.mp4](lucien-s1.mp4) | A chalice of black iron tips over the ally and pours a light half blood, half gold; the price comes back to him as a crown of thorns. The cross on his staff stays |
| Draeven S2 | [draeven-s2.mp4](draeven-s2.mp4) | Blood gathers under him while he charges; a clawed hand of blood as tall as the column comes down on the three lanes |
| Draeven Ultimate | [draeven-ult.mp4](draeven-ult.mp4) | A small crown of blood turns over his head; the stroke drives it into the ground and a crown as wide as the area rises round the enemies. The coil on the blade and the Dominion loop stay |
| Mordrienne S2 | [mordrienne-s2.mp4](mordrienne-s2.mp4) | The ground opens a serpent's eye that looks from one enemy to the other, widens, and burns up through them on her second strike. Her wand flashes stay |
| Nyra S2 | [nyra-s2.mp4](nyra-s2.mp4) | Out of the approved rune a dark stone swells and splits: a geode banded like agate, with amethyst shooting up between the halves. Rune and hit star stay |
| Mo Ye Ultimate | [moye-ult.mp4](moye-ult.mp4) | Each cut leaves a line of black petals in the air; they gather into one lance behind her, which goes through the target and comes apart |

Effects follow the existing clip events. No combat values, areas or timings change.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites elira-s1,elira-s2,lucien-s1,draeven-s2,draeven-ult,mordrienne-s2,nyra-s2,moye-ult
```

```bash
git apply docs/reviews/vfx-round6-drafts/wiring.patch && npm run sprites:optimize
```

```bash
SET=round6 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4200 <out>
```

`sketch.py` draws the stand-ins for solid things. The baked strips are not committed; optimized they weigh about 10 MB. Specs that name the old effects need the new names once a draft goes into the game.
