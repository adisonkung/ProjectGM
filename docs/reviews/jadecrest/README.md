# พยัคฆ์พิทักษ์หยก · Jadecrest Guardian

[Watch the battle at game speed](jadecrest.mp4)

The left images show the original game at `05fd4b1e`. The right images show the same frames with the new effects. The comparison follows the skill slots. The clip follows the encounter order of Stomp, Roar, then the automatic Pounce.

![Original and updated skills](comparison.jpg)

| Skill | Original | Updated | What to watch |
| --- | --- | --- | --- |
| S1 อุ้งเท้าสะเทือนปฐพี | [Before](stomp-before.jpg) | [After](stomp-after.jpg) | Two lights follow the raised paws. The flash is in front of the tiger while the crystals erupt behind the heroes. |
| S2 กระโดดตะปบหยก | [Before](pounce-before.jpg) | [After](pounce-after.jpg) | The mark moves from the chosen hero to the committed landing cell. A trail follows the leap and a layered jade lotus blooms around the feet. |
| S3 คำรามพิทักษ์หยก | [Before](roar-before.jpg) | [After](roar-after.jpg) | The pearl lifts with the muzzle and the roar sends out a tiger spirit and waves of light. |

## Capture

Desktop Chromium at 1440 × 900 with the Pixi renderer on `/battle?farm=ascension_1&boss=jadecrest_guardian&render=pixi`. The game clock advances by 40 ms per video frame. The arena crop is 1400 × 644. For the recording only, the test party uses manual skills, increased HP and controlled starting cooldowns. The game handles target selection, the follow-up leap, hits, stun and recovery.

## Rebuild

With `@napi-rs/canvas@0.1.100` available offline, run `node tools/sprites/jadecrest_vfx.cjs` then `npm run sprites:optimize`. The new bake supersedes the older Jadecrest skill strips. The supplied tiger sheet, death and Break strips remain untouched. The optimizer also drops an unrelated Forest Oblivion loop. This branch preserves its original entry by including `fx-fo-p2-loop.png` in a temporary copy of the sprite dump on the final optimizer pass.
