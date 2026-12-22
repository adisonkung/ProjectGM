# Eight skill effects, round 7 · code drafts — Claude, 2026-12-22

Branch `wip/claude-vfx-drafts-round7`, on top of the unmerged `wip/claude-vfx-blender-round6`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

The 21 effects that had not been redrawn were compared in the sprite lab; these eight looked weakest next to the redrawn ones. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Clip | Draft |
| --- | --- | --- |
| Mo Ye S2 | [moye-s2.mp4](moye-s2.mp4) | She comes apart into a swarm of black and crimson butterflies that streams to the target, is a pair of great wings for one breath behind it, and cuts twice; the wound lets the last of them out |
| Vaelric S2 | [vaelric-s2.mp4](vaelric-s2.mp4) | A black pipe organ rises behind the enemies, one rank of pipes for every cut; on the third they all sound at once in red light. Smooth red cuts, no raven, no paired side strokes |
| Draeven S1 | [draeven-s1.mp4](draeven-s1.mp4) | Five spears of blood rise from a pool and walk slowly round him while the debt stands; on the fifth blow they drop and the ground answers with a ring of spikes |
| Garrick S1 | [garrick-s1.mp4](garrick-s1.mp4) | A lion shield as tall as a door falls behind him, two more slide out and lock; while he braces only its outline stays, in cold light |
| Garrick Ultimate | [garrick-ult.mp4](garrick-ult.mp4) | A stone gatehouse with two towers comes up behind him; with the skill its iron portcullis falls. The Gate Stance and Gate Ward loops stay |
| Yue Zheng Ultimate | [yuezheng-ult.mp4](yuezheng-ult.mp4) | A square print in folded script burns itself into the ground; a seal of red lacquer and gold with two tigers on its back takes shape overhead and is pressed into the earth behind him in a ring of real flame. The two orbiting armor layers stay |
| Lucien S2 | [lucien-s2.mp4](lucien-s2.mp4) | A blood-red silk veil with a gold hem falls over the ally; a beaded thread runs to a beating heart in a cage of thorns over Lucien |
| Lucien Ultimate | [lucien-ult.mp4](lucien-ult.mp4) | Six black wings open pair by pair under a halo of iron thorns; when he lets go every feather turns to light and goes out as the healing wave, and one feather comes down on each healed ally. The cross on his staff stays |

Effects follow the existing clip events. No combat values, areas or timings change. The dummies in the lab never hit back, so the burst of Draeven S1 is started by hand at 2.3 s in both halves of its clip.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites moye-s2,vaelric-s2-requiem,draeven-s1,garrick-s1,garrick-ult-gate,yuezheng-ult-gather,yuezheng-ult-bastion,lucien-s2,lucien-ult-wings,lucien-ult-dawn,lucien-ult-tide,lucien-ult-feather
```

```bash
git apply docs/reviews/vfx-round7-drafts/wiring.patch && npm run sprites:optimize
```

```bash
SET=round7 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4200 <out>
```

`sketch.py` draws the stand-ins for solid things. The baked strips are not committed; optimized they weigh about 18 MB, which the final version has to bring down. The patch also lets a retaliation burst use its paired depth layer (`FxDef.pair`) on the battle page. Specs that name the old effects need the new names once a draft goes into the game.
