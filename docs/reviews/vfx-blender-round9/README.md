# Eight more effects with Blender models, round 9

User 2026-12-23, after the code drafts: "ทำ Blender ทั้ง 8". Branch `wip/claude-vfx-blender-round9`, on top of the unmerged `wip/claude-vfx-drafts-round9`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi). In the two clips of Bai Long and the one of Vaelric the left side is the first pass of this round.

| Clip | Attack | What is modelled |
| --- | --- | --- |
| [linxue-ult.mp4](linxue-ult.mp4) | Lin Xue Ultimate | a pond with lily pads and a lotus as high as a house, petal by petal: the outer ring opens with the heal, the second with the cleanse, the heart with the revival. At the end the wind takes the petals. Two folded paper cranes fly off, and the fallen stands up in a small lotus of their own |
| [mordrienne-ult.mp4](mordrienne-ult.mp4) | Mordrienne Ultimate | a gothic manor of black stone with towers, slate roofs, lit windows and an iron fence, a crown of thorns, and a scaled serpent that comes out of the ground and winds round the house while the field lasts. It all burns away. The green and black waves over her wand stay light |
| [bailong-ult.mp4](bailong-ult.mp4) | Bai Long Ultimate | the white dragon after the picture the user sent: a long muzzle, a brow that breaks into rows of thorns, narrow red eyes, thick horns swept back, a fan of thorns behind the cheeks, matt white scales in dark grooves, spikes along the back and both sides, long fins. Where it goes into the ground, splinters of rock stand up out of the crater. Its path and the five hit times are the same |
| [bailong-s1.mp4](bailong-s1.mp4) | Bai Long S1 | the same dragon, so that both skills match |
| [vaelric-ult.mp4](vaelric-ult.mp4) | Vaelric Ultimate | each of the six cuts of his shadows is drawn up into a black sun that grows over the enemy, bends the light round it and turns a wheel of fourteen katana and a swarm of small ones; rocks rise from the ground. With the one hit a stroke from the sky to the ground parts the sun, and 46 katana fall and stand as gravestones round one giant blade before they burn away. No glass: that belongs to his S2 |
| [elira-ult.mp4](elira-ult.mp4) | Elira Ultimate | a chapel: ten ribs of moulded gold on pedestals, an arcade along the far wall, a dome of stained glass with a rose window in every bay, a lantern on top and a star of cut gold that turns over it. The glass is clear where people stand |
| [basic-han.mp4](basic-han.mp4) | Han basic attack | the chips of stone his staff throws up |
| [basic-mirelle.mp4](basic-mirelle.mp4) | Mirelle basic attack | a splinter of ice with two small ones beside it, and the blades of frost it breaks into; the snowflake of her Ultimate, small, at her fingertip |
| [basic-sylvara.mp4](basic-sylvara.mp4) | Sylvara basic attack | an arrow of pale wood with a head of green glass in a gold socket, and the leaves of her crown |

The eight attacks now download 30.4 MB instead of 27.4 MB (the code drafts were about 39 MB).

## Second pass, the same day

User: "ไป๋หลง หัวมังกรมันเหลี่ยมๆ แปลกๆ หา ref จากมังกรจีนที", then a picture of a white dragon: "มังกรยังไม่สวย ขอแบบ ref ได้ไหม", and "เวลริค มิติร้าวเหมือนแผ่นกระจก แล้วแตกกระจาย. มันเหมือนสกิล 2 ไปปรับให้ต่างและอลังกาล กว่านี้หน่อย".

- [The new dragon](dragon.jpg). It is our own sculpture (`LOONG` and `thorn()` in `sculpt.py`, `Face`, `Loong`, `ivory()` and `veil()` in `b_wyrm.py`); the picture was only looked at. Skull, horns and thorns are one skin, meshed from signed distances.
- The black sun is ray-traced: `eclipse.py` follows the light round a black hole with a glowing disc. The katana are in `b_eclipse.py`, which replaces `b_dimension.py`.
- The strips `vaelric-ult-rifts` and `vaelric-ult-burst` are gone; `vaelric-ult-eclipse` (1.92 s to the hit) and `vaelric-ult-burial` (1.4 s from the hit) take their place. The gravestones stay 0.4 s longer than the glass did. All of its glow ends in an oval, so that the edge of the picture never shows on the darkened board of an Ultimate. His retreat, the six phantoms and the single hit at 3.93 s are untouched.

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound. The sprite lab now shows the `hitFx` of a projectile, as the battle page does. No other changes outside the art and its bindings.

## How it is made

Same pipeline as [round 3](../vfx-blender-round3/README.md): Cycles renders the solids, the hero modules draw the light, `blend.lay()` puts them together.

- New scenes in `tools/sprites/hd/`: `b_wyrm.py`, `b_manor.py`, `b_lotus.py`, `b_eclipse.py`, `b_chapel.py`, `b_basics.py`.
- What stands round a hero is rendered twice, the far half and the near half (`b_wyrm.cut()` splits every material at a depth).
- The poses of the dragon, the serpent and the katana are functions of the hero modules, shared by the model and by the light drawn over it.
- The chapel stands still, so each part is one picture; a render of its heights (`elira-goldmap-*`, `elira-glassmap-*`) lets it grow, fill with light and go from the crown down.

Known limit, not new: in full-screen fights the canvas is as wide as the board, so the chapel on a hero in the back row is cut in a straight line at the edge of the board. The old dome was cut there too.

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow scikit-image
```

```bash
python tools/sprites/hd/blend.py bailong-wyrm,bailong-ground,mordrienne-manor,mordrienne-fence,mordrienne-crown,mordrienne-viper,linxue-bloom,linxue-scatter,linxue-cradle,linxue-basin,linxue-crane,bailong-dragon,vaelric-wheel,vaelric-swarm,vaelric-lifted,vaelric-graves,vaelric-drift,elira-glass,elira-gold,elira-star,han-gravel,mirelle-needle,mirelle-frost,sylvara-plain
```

(The small lotus, petals, pads and water of `linxue-*`, `mirelle-small` and `sylvara-leaf` come from earlier rounds; without a cache render them too.)

```bash
python tools/sprites/hd/bake.py public/sprites linxue-ult-,mordrienne-ult-,bailong-ult-,bailong-s1-dragon,vaelric-ult-,elira-ult-,-atk-
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

Checks: `SET=round9 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `SET=round9 node tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).
