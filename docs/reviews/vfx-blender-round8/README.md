# Eight more skill effects with Blender models, round 8

User 2026-12-23, after the code drafts: "ทำ Blender ทั้ง 8 สกิลเลย". Branch `wip/claude-vfx-blender-round8`, on top of the unmerged `wip/claude-vfx-drafts-round8`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [aren-ult.mp4](aren-ult.mp4) | Aren Ultimate | the greatsword of the sun: polished steel with engraved runes, a winged guard, a sun in the hilt. It falls before the strikes and once more with the last one, then burns away. The five cuts stay light |
| [yuezheng-s1.mp4](yuezheng-s1.mp4) | Yue Zheng S1 | a war drum in a frame of red lacquer and gold with a painted tiger's face, two tiger heads and two mallets that strike it; two silk banners that stay planted while he guards |
| [linxue-s1.mp4](linxue-s1.mp4) | Lin Xue S1 | a pond with ripples and lily pads, two koi with see-through fins that swim up round the ally, lotus flowers that open petal by petal |
| [mirelle-ult.mp4](mirelle-ult.mp4) | Mirelle Ultimate | one snowflake of winterglass with branches and veins, over a frozen mirror with a crown of ice. It breaks into plates of ice at the end |
| [han-ult.mp4](han-ult.mp4) | Han Ultimate | five pillars of granite with old pines on them, gold in their joints, in a sea of clouds before the sun. While the buff lasts a ring of small rocks stays round his feet. The taunt marks on the enemies stay |
| [fei-ult.mp4](fei-ult.mp4) | Fei Ultimate | a phoenix, feather by feather, in jade and gold; its five eyed plumes become the five arrows |
| [kael-ult.mp4](kael-ult.mp4) | Kael Ultimate | his sword as a giant blade of black glass and fire over his head, the floor that stands up in slabs round his feet, the furrow the wave tears open with melt at its bottom, and the two crossed cuts of the same burning glass |
| [tangxun-ult.mp4](tangxun-ult.mp4) | Tang Xun Ultimate | thirteen jade knives with gold rings: a halo behind him, the crown of the tempest, and at last stuck in the ground round the target |

The eight skills now download 24.6 MB instead of 14.5 MB.

Follow-up the same day, "ฮั่น อัลติ หลังจากเสาหินขึ้น และหายไปเอาเส้นร่างออกด้วยได้ไหม": the golden outline of the mountain no longer stays behind Han after the pillars are gone (`ward()` in `hanult.py`). Then "เส้นทองตอนฮั่นยกพลองก่อนเสาหินขึ้นยังอยู่. เอาออกด้วย": the outline and the glowing cracks are gone from the charge as well (`gather()`). Dust is drawn in to him, the ground warms and stones rise instead.

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound. No changes outside the art and its bindings.

## How it is made

Same pipeline as [round 3](../vfx-blender-round3/README.md): Cycles renders the solids, the hero modules draw the light, `blend.lay()` puts them together.

- New scenes in `tools/sprites/hd/`: `b_greatsword.py`, `b_drum.py`, `b_koi.py`, `b_frost.py`, `b_peaks.py`, `b_phoenix.py`, `b_rift.py`, `b_kunai.py`.
- What stands round a hero is rendered twice, the far half and the near half, so the hero stands inside it.
- `blend.burnt()` lets a render burn away along a glowing edge (the greatsword, the drum).
- The poses of the koi, the phoenix, the knives and the wave are functions of the hero modules, shared by the model and by the light drawn over it.

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow scikit-image
```

```bash
python tools/sprites/hd/blend.py aren-fall,aren-judge,yuezheng-drum,yuezheng-flags,linxue-koi,linxue-leap,linxue-lotus,linxue-petal,linxue-pads,linxue-water,mirelle-rise,mirelle-hold,mirelle-shatter,mirelle-small,han-peaks,han-teeth,fei-phoenix,fei-dart,fei-down,kael-ring,kael-furrow,kael-cuts,kael-brand,tangxun-halo,tangxun-storm,tangxun-stuck
```

```bash
python tools/sprites/hd/bake.py public/sprites aren-ult,yuezheng-s1,linxue-s1,mirelle-ult,han-ult,fei-ult,kael-ult,tangxun-ult
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

Checks: `SET=round8 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `SET=round8 node tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).
