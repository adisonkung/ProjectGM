# Eight skill effects, round 8 · code drafts — Claude, 2026-12-23

Branch `wip/claude-vfx-drafts-round8`, on top of the unmerged `wip/claude-vfx-blender-round7`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

The 13 effects that had not been redrawn were compared in the sprite lab; these eight looked weakest next to the redrawn ones. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Clip | Draft |
| --- | --- | --- |
| Aren Ultimate | [aren-ult.mp4](aren-ult.mp4) | A greatsword of the sun, three times his height, falls out of the sky and stands behind him; its light goes out as five lines, one for each strike. Every strike leaves one long straight cut, each at its own angle, and with the fifth the same sword comes down on the target |
| Yue Zheng S1 | [yuezheng-s1.mp4](yuezheng-s1.mp4) | A war drum with a tiger's face rises behind him between two banners; two mallets of fire strike it as his shield goes out and the beat rolls over the ground. While he guards only the banners and a low ring of embers stay |
| Lin Xue S1 | [linxue-s1.mp4](linxue-s1.mp4) | A pond opens under the ally, two koi (red and gold) leap round them, climb and turn into a lotus of light; the allies beside them get a small pond of their own. A paper-thin lotus lamp lights on her staff first |
| Mirelle Ultimate | [mirelle-ult.mp4](mirelle-ult.mp4) | One snowflake as tall as a house stands over the field and turns slowly above a frozen floor with a crown of ice; when the six seconds are over it breaks as it stands and falls |
| Han Ultimate | [han-ult.mp4](han-ult.mp4) | A gold brush draws the outline of five peaks behind him; when the staff hits the ground they stand there in stone, with pines, a sea of cloud and the sun behind. While the ward lasts the outline breathes behind him over a ring of small peaks |
| Fei Ultimate | [fei-ult.mp4](fei-ult.mp4) | A phoenix of jade and gold opens its wings over her while she kneels; its five tail plumes are the five arrows. She lets go once and the bird goes out through the bow |
| Kael Ultimate | [kael-ult.mp4](kael-ult.mp4) | A pillar of fire stands on the raised sword, the first cut sweeps it down, the second sends an X of fire along the lane that leaves a molten furrow |
| Tang Xun Ultimate | [tangxun-ult.mp4](tangxun-ult.mp4) | Thirteen knives open as a halo behind him, tied with threads of light. They fly up over the target as the rim of a jade tempest, the net between them draws in with each cut, and the last hit pulls it shut |

Kept as the user asked before: Kael's charge, first cut, X that rushes forward; Fei's single release that splits into five; Tang Xun's tempest in front of the target with 13 knives; Han's taunt marks on the enemies.

Left as they are: Lin Xue Ultimate, Mordrienne Ultimate (castle and serpent), Bai Long Ultimate (white dragon), Vaelric Ultimate (six phantoms), Elira Ultimate (dome). They hold up next to the redrawn ones.

Effects follow the existing clip events. No combat values, areas or timings change.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites aren-ult,yuezheng-s1,linxue-s1,mirelle-ult,han-ult,fei-ult,kael-ult,tangxun-ult
```

```bash
git apply docs/reviews/vfx-round8-drafts/wiring.patch && npm run sprites:optimize
```

```bash
SET=round8 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4200 <out>
```

The baked strips are not committed; optimized they weigh about 33 MB, which the final version has to bring down (the last five rounds landed between 11 and 20 MB for eight skills). Mirelle's field (7.5 MB) and Tang Xun's Ultimate (6.8 MB) are the largest. Specs that name the old effects need the new names once a draft goes into the game.
