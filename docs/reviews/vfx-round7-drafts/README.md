# Eight skill effects, round 7 · code drafts — Claude, 2026-12-22

Branch `wip/claude-vfx-drafts-round7`, on top of the unmerged `wip/claude-vfx-blender-round6`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

The 21 effects that had not been redrawn were compared in the sprite lab; these eight looked weakest next to the redrawn ones. Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Clip | Draft |
| --- | --- | --- |
| Mo Ye S2 | [moye-s2.mp4](moye-s2.mp4) | She comes apart into a swarm of black and crimson butterflies that streams to the target, is a pair of great wings for one breath behind it, and cuts twice; the wound lets the last of them out |
| Vaelric S2 | [vaelric-s2.mp4](vaelric-s2.mp4) | **Second draft.** He cuts the place they stand in: two cuts leave tears with a red night behind them and the air cracks like glass, the third breaks the whole pane; one looks through the hole for a breath, then it shuts on itself. No raven, no paired side strokes |
| Draeven S1 | [draeven-s1.mp4](draeven-s1.mp4) | Five spears of blood rise from a pool and walk slowly round him while the debt stands; on the fifth blow they drop and the ground answers with a ring of spikes |
| Garrick S1 | [garrick-s1.mp4](garrick-s1.mp4) | A lion shield as tall as a door falls behind him, two more slide out and lock; while he braces only its outline stays, in cold light |
| Garrick Ultimate | [garrick-ult.mp4](garrick-ult.mp4) | **Second draft.** The city he guards comes up behind him: a gatehouse under slate roofs, walls that run out to both sides, two stone knights before the gate. With the skill the portcullis falls, the knights open their eyes, lion banners drop and the ghosts of the garrison stand to on the walls with shields and spears. The Gate Stance and Gate Ward loops stay |
| Yue Zheng Ultimate | [yuezheng-ult.mp4](yuezheng-ult.mp4) | **Second draft.** A guardian general in red plate and gold, as tall as a tower, gets up out of the fire behind him, lifts a tiger shield as he lifts his own and plants it with him, then burns away. The two orbiting armor layers stay |
| Lucien S2 | [lucien-s2.mp4](lucien-s2.mp4) | A blood-red silk veil with a gold hem falls over the ally; a beaded thread runs to a beating heart in a cage of thorns over Lucien |
| Lucien Ultimate | [lucien-ult.mp4](lucien-ult.mp4) | Six black wings open pair by pair under a halo of iron thorns; when he lets go every feather turns to light and goes out as the healing wave, and one feather comes down on each healed ally. The cross on his staff stays |

The user on the first drafts (2026-12-22): Vaelric "ขอเป็นฟัน 3 ทีมิติฉีกขาดและแตกเป็นกระจก", Yue Zheng "ไม่เอาตราประทับ ขออารมณ์ผู้พิทักษ์กว่านี้", Garrick "ป้อมขออลังการให้ดูเป็นผู้พิทักษ์กำแพงเมือง". The pipe organ, the seal and the small gatehouse are gone; the other five drafts are unchanged.

Effects follow the existing clip events. No combat values, areas or timings change. The dummies in the lab never hit back, so the burst of Draeven S1 is started by hand at 2.3 s in both halves of its clip. In the clips of the two guardian Ultimates the lab's ally stands one cell behind the hero, so that it does not cover the figure.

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

`sketch.py` draws the stand-ins for solid things; `colossus.py` sculpts the general, the stone knight and the soldier as signed-distance figures and keeps their maps in the cache outside Git (about 18 s on first use). The baked strips are not committed; optimized they weigh about 18 MB, which the final version has to bring down. The patch also lets a retaliation burst use its paired depth layer (`FxDef.pair`) on the battle page. Specs that name the old effects need the new names once a draft goes into the game.
