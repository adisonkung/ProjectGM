# The basic attacks of eighteen heroes — Claude, 2026-12-27

Branch `wip/claude-vfx-basic-attacks`, on top of the unmerged `wip/claude-vfx-regulus-blender`. In the game on this branch, pending visual review; not merged.

User: "ต่อเลย", after Regulus. Han, Mirelle and Sylvara got theirs in [round 9](../vfx-blender-round9/README.md); these are the other eighteen. Before this, eight of them had no light at all on a basic attack and the shots were a few pixels wide. A basic attack comes every second, so each effect is small and over in under half a second, and it uses the colours and the small things of the hero's own skills.

Drawn by code. The few solids (petals, drops, crystals, an arrow, a lotus) are Blender renders that their skills already use.

Clips: before | after, once at normal speed and once at half speed, recorded in the real sprite lab.

## Hand to hand: [melee.mp4](melee.mp4)

| Hero | Basic attack |
| --- | --- |
| Bai Long | Two ribbons of moonlit water wind round the spear and break on the enemy as a crescent |
| Yue Zheng | The blade breathes fire, which opens into a flower of flame |
| Mo Ye | A cut of crimson silk over her head, the short blade crosses it, dark petals fall |
| Garrick | The hammer rings like a bell: three rings of sound stand in the air, sparks and chips fly |
| Kael | The sword leaves an arc that catches fire |
| Vaelric | A stroke of black ink with a thin red edge, one hair-thin line where it went through, drops of ink |
| Draeven | A heavy red arc; the sword throws drops of blood as it goes by |
| Aren | A clean cut of gold, gold dust hangs where the edge went |
| Raven | The axe goes into the ground: glowing cracks, dust, stones and splinters of ruby |

## At range: [ranged.mp4](ranged.mp4)

| Hero | From the hand | The shot | At the target |
| --- | --- | --- | --- |
| Sylas | A thin moon breaks open on the string | His dark bolt with a teal wake | Shards of night glass |
| Mordrienne | A small hex at the wand | A green ember that sheds ash | The hex opens and burns away |
| Lucien | A crown of thorns round the staff | A bead of the rosary on black and gold threads | A cross of light in a ring of thorns |
| Elira | The gem takes light | A small star that sheds glowing motes | A sunflower of light |
| Tang Xun | The wind of his sleeve | A jade throwing knife | The wind closes behind it in two cuts |
| Lin Xue | Water winds round the flower of her staff | A lotus bud on two threads of water | The lotus opens, petals and water fly |
| Lysa | A small wreath flies open | A spark with two golden leaves for wings | A laurel wreath closes, then blows apart |
| Fei | Rings of wind and feathers off the bow | Her arrow with two lines of wind round it | It goes through, feathers stay in the air |
| Nyra | Splinters gather at the crystal | A splinter of amethyst | A small geode bursts open |

Damage, range, cast times and the moment of every hit are unchanged. Two shots left the wrong place before and now leave the weapon: Elira's (it came out of her waist) and Mordrienne's (out of the middle of her body).

## In real fights

Four teams on tower floor 6 with basic attacks only, in Pixi and in DOM at 1440 × 860 and in Pixi at 844 × 390: every flash, shot and hit appears, no page errors, no failed requests (`tools/dev/vfx-basics-battle.cjs`).

![Four teams in real fights](fights.jpg)

## Weight

All 36 strips together weigh 2.2 MB, 81 to 157 kB per hero (the old ones: 0.1 MB together). A team of five loads about 0.6 MB more and holds about 14 MB more pictures in memory.

Known limit, not new: the slashes painted into the sheets of Mo Ye, Vaelric, Kael, Draeven and Aren stay under the new light.

## Rebuild

New modules in `tools/sprites/hd/`: `basicmelee` (one function per hero, `stroke()` = the way of a blade, `touch()` = where it meets the enemy) and `basicshot` (three functions per hero). They read renders of earlier rounds from the cache of `blend.py`.

```bash
python tools/sprites/hd/bake.py public/sprites -atk- && python tools/sprites/hd/apply.py && npm run sprites:optimize
SET=basics node tools/dev/vfx-hd-clips.cjs clips <url before> <url after> <out dir>
```
