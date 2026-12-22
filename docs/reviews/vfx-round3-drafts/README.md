# Eight more skill effects · code drafts — Claude, 2026-12-22

Branch `wip/claude-vfx-drafts-round3`, on top of the unmerged `wip/claude-vfx-six-skills` (443ae2f8). **Drafts: not wired into the game.** The user asked for the same kind of effect as the eleven redrawn ones, drawn in code first; if a draft is approved it is rendered again in Blender.

Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Draft |
| --- | --- |
| Sylas S2 | Bolts 1 and 2 stay stuck in the target, bolt 3 drives through and sets both off |
| Garrick S2 | An iron hammer the size of a gate falls with his own, the floor heaves up in three lanes |
| Mirelle S1 | A glass-ice spear grows in a snow crest, blooms into an ice flower in the target and shatters |
| Nyra S1 | The crystal flies as an amethyst comet, folds space around the target, the geode goes off |
| Raven S1 | Cut 1 sheds black feathers, cut 2 crosses it and raven wings burst out of the wound |
| Han S1 | His staff grows into a gold pillar, comes down, and a mountain breaks out of the floor |
| Fei S2 | A jade and gold bow taller than two men draws with him; the arrow breaks the air on the way |
| Lysa Ultimate | A rose window of light opens under the fallen ally, wings of light unfold as they rise |

FX timing follows the existing clip events; no combat values or timings change.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites sylas-s2,garrick-s2,mirelle-s1,nyra-s1,raven-s1,han-s1,fei-s2,lysa-ult
git apply docs/reviews/vfx-round3-drafts/wiring.patch
SET=round3 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4210 <out>
```

The baked strips are not committed (44 MB of PNG that the Blender pass replaces). Other candidates seen in the same survey, not drafted: Sylvara S1, Fei S1, Lysa S2, Aren S2.
