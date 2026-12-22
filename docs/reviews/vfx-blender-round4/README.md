# Eight more skill effects with Blender models

User 2026-12-22, after the code drafts: "ทำ Blender ครบทั้ง 8 สกิล · ซิลวารา s1 พอเป็นต้นไม้แนวนอนมันแปลกๆ ปรับให้หน่อย · อาเรน S2 ไม่ต้องให้ดาบ 5 เล่มลอยอยู่ตลอดบัฟ เอาแค่ออร่าทองๆพอ". Branch `wip/claude-vfx-blender-round4`, on top of the unmerged `wip/claude-vfx-blender-round3`. Pending visual review. [Captures from real fights](in-game.jpg).

Each clip shows the current game at the left and the new effect at the right, both recorded in the real sprite lab (Pixi).

| Clip | Skill | What is modelled |
| --- | --- | --- |
| [fei-s1.mp4](fei-s1.mp4) | Fei S1 | three jade swallows with layered feathers and gilt leading edges, one per arrow, each diving on its own target |
| [sylvara-s1.mp4](sylvara-s1.mp4) | Sylvara S1 | an arrow wound in thorns, then a flowering tree that rises upright behind the target. The horizontal tree of the draft is gone |
| [sylas-s1.mp4](sylas-s1.mp4) | Sylas S1 | a dark moon that forms on the crossbow and flies on the bolt, four steel blades that close on the target as a sight |
| [mordrienne-s1.mp4](mordrienne-s1.mp4) | Mordrienne S1 | a charred skull with a hinged jaw that flies in green fire and bites |
| [lysa-s2.mp4](lysa-s2.mp4) | Lysa S2 | a rose window of gold tracery and emerald and sapphire glass that lights pane by pane, a small one stays as the halo |
| [han-s2.mp4](han-s2.mp4) | Han S2 | a bronze temple bell with studs and inscriptions that drops over him, tolls and flakes away. The floating stones of 2026-12-12 stay |
| [aren-s2.mp4](aren-s2.mp4) | Aren S2 | seven golden swords that open behind him and burn away. During the buff there are only small golden motes round him, no swords and no ring under his feet (the clip shows the first, larger aura, see below) |
| [bailong-s1.mp4](bailong-s1.mp4) | Bai Long S1 | a river dragon with a sculpted head, overlapping scales, a mane and whiskers |

Damage, cooldowns, targets, cast times and the times of every hit are unchanged. The old effects stay defined but unbound. The replaced strips were 1.4 MB, the new ones are 12.2 MB.

## Smaller shots and a smaller aura for Aren

User 2026-12-22, after the clips: "ลดขนาด projectile ที่ปรับๆมาลงนิดนึง · ลดขนาด ออร่า อาเรน S2 ลงหน่อยให้เป็น ออร่าทองๆ ระอองรอบตัวเล็กๆ พอ". [Before / after, all 13 skills](smaller-shots.mp4) (the clips in the table above show the first size).

- Every shot of the reworked skills is drawn at 80 %: Sylas S1, S2, Ultimate · Mordrienne S1 · Sylvara S1 · Mirelle S1 · Nyra S1 · Fei S1, S2 · Tang Xun S1, S2 · Bai Long S1. Its dragon still reaches the same three cells at the same times.
- What forms at the hand or bow and then flies (Sylas' moon, Mordrienne's skull, Sylvara's arrow, Mirelle's spear, Tang Xun's fang) is smaller by the same amount, so nothing changes size when it leaves. Hits keep their size.
- Aren's fire aura is replaced by a thin glow and small gold dust that circles him as it climbs.

The sizes are in `SIZE` in `bake.py`. The changed strips download 4.0 MB instead of 4.9 MB.

## How it is made

Same pipeline as [round 3](../vfx-blender-round3/README.md): Cycles renders the solids, the hero modules draw the light, `blend.lay()` puts them together.

- New scenes in `tools/sprites/hd/`: `b_beasts.py` (swallow, feathers, skull, dragon), `b_relics.py` (bell, rose window, swords, moon and sight), `b_thorn.py` (thorned arrow, tree).
- `sculpt.py` holds the skull and the dragon's head as signed distances. `b_beasts.py` turns them into meshes with scikit-image.

All models are our own.

## Rebuild

```bash
pip install bpy numpy scipy opencv-python-headless numba pillow scikit-image
```

```bash
python tools/sprites/hd/blend.py
```

```bash
python tools/sprites/hd/bake.py public/sprites fei-s1,sylvara-s1,sylas-s1,mordrienne-s1,lysa-s2,han-s2,aren-s2,bailong-s1
```

```bash
python tools/sprites/hd/apply.py && npm run sprites:optimize
```

The scenes of this round take about 20 minutes on four cores. Name scenes to render fewer of them, for example `blend.py bailong-dragon`.

Checks: `SET=round4 node tools/dev/vfx-hd-clips.cjs` (stills and these clips), `SET=round4 node tools/dev/vfx-round3-battle.cjs` (real fights, Pixi and DOM).

## Known limit

In full-screen fights the drawing area is as wide as the board. When the window is wider, an effect on a unit in the outermost column is cut at the board's edge (seen with Lysa's rose window). This was already so for every wide effect and is not changed here.
