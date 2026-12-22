# Eight more skill effects with Blender models, round 6

User 2026-12-22, after the code drafts: "เดรเวน S2 อยากให้เล็กลง และ ทำ Blender ทั้ง 8 สกิลได้เลย". Branch `wip/claude-vfx-blender-round6`, on top of the unmerged `wip/claude-vfx-blender-round5`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [elira-s1.mp4](elira-s1.mp4) | Elira S1 | a lantern of gold with pierced doors that swings in over the ally, opens and lets the light of home down |
| [elira-s2.mp4](elira-s2.mp4) | Elira S2 | two white wings, feather by feather, that open behind the ally and close in front, sealed by a small sun; then the feathers let go |
| [lucien-s1.mp4](lucien-s1.mp4) | Lucien S1 | a chalice of black iron and gold with garnets, tipped over the ally; a crown of thorns for himself. The cross on his staff stays |
| [draeven-s2.mp4](draeven-s2.mp4) | Draeven S2 | blood that winds up out of a pool to his blade, and a clawed hand of blood. The hand is drawn at 64 % of the draft and ends at the wrist, and its five claw marks are shorter and thinner, as asked. The area that is hit is the same |
| [draeven-ult.mp4](draeven-ult.mp4) | Draeven Ultimate | a small crown over his head that drips, then a crown of blooded iron as wide as the area. The coil on the blade and the Dominion loop stay |
| [mordrienne-s2.mp4](mordrienne-s2.mp4) | Mordrienne S2 | a serpent's eye with scaled stone lids in the ground, and the splinters her gaze throws up. Her wand flashes stay |
| [nyra-s2.mp4](nyra-s2.mp4) | Nyra S2 | a crown of amethyst, tall in the middle and leaning out at the sides, that goes to light and flies apart. No round stone halves beside it (user 2026-12-22). Her approved rune and the hit star stay |
| [moye-ult.mp4](moye-ult.mp4) | Mo Ye Ultimate | black petals that hang where each cut went, gather into one lance and go through the target. Her wings stay behind her |

The eight skills now download 11.1 MB instead of 9.2 MB.

Follow-up the same day: "ไนรา S2 เอากลมๆ 2 ข้างออก · เอลิรา S2 ... ปีกมันจะโดนตัดขอบออกเลยดูแหว่งๆ". The geode halves of Nyra S2 are gone, and Elira's wings have a wider canvas: at full sweep their tips had been cut in four frames. The lance and splinters of Mo Ye and Mordrienne had small cuts of the same kind and got more room too.

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound.

## How it is made

Same pipeline as [round 3](../vfx-blender-round3/README.md): Cycles renders the solids, the hero modules draw the light, `blend.lay()` puts them together.

- New scenes in `tools/sprites/hd/`: `b_hearth.py` (Elira, Lucien), `b_gore.py` (Draeven), `b_curse.py` (Mordrienne, Nyra, Mo Ye).
- The hand of blood is a distance field, meshed again for every frame, so it can swell out of the fall and run apart without seams.
- The petals of Mo Ye's Ultimate are the same 74 petals from the last cut to the lance and through the target.
- `HD_QUICK_PX` sets the size of a quick render (`blend.py --quick`).

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow scikit-image
```

```bash
python tools/sprites/hd/blend.py elira-,lucien-,draeven-,mordrienne-eye,mordrienne-shards,nyra-crystals,moye-cut,moye-lance,moye-pierce
```

```bash
python tools/sprites/hd/bake.py public/sprites elira-s1,elira-s2,lucien-s1,draeven-s2,draeven-ult,mordrienne-s2,nyra-s2,moye-ult
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

Checks: `SET=round6 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `SET=round6 node tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).
