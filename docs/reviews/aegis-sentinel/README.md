# ผู้พิทักษ์ตราปฐม · Ascension Trial

[Watch all three skills at game speed](aegis.mp4)

[Compare the S2 impact at normal and half speed](judgement.mp4) · [Same-frame detail](judgement.jpg)

The S2 comparison pairs the first revision (`0d42bb93`, left) with the current strike (right). Both run on the same game clock. The spear now lands on activation. The three pillars start 30 ms apart and the taller central column peaks above the falling debris.

The left column in the overview below shows the previous game at `05fd4b1e`. The right column shows the new VFX at the same simulation times. The full screenshots below include the boss bar and party controls.

![Before and after in the Ascension arena](comparison.jpg)

| Skill | Reference | Updated | What to watch |
| --- | --- | --- | --- |
| S1 ตั้งโล่พิทักษ์ | [Before](guard-before.jpg) | [After](guard-after.jpg) | A ring of suspended gems gives way to a blue and gold dome. Light travels across the shell while Guard is active. |
| S2 คำพิพากษาแห่งประตู | [Before](judgement-before.jpg) | [After](judgement-after.jpg) | A golden charge follows the raised spear. The contact flash stays at its tip while columns of light spread over the existing three-column warning. |
| S3 ทวนแสงทะลวงแนว | [Before](lance-before.jpg) | [After](lance-after.jpg) | A rotating seal opens behind the guardian. The wings and beam share an origin during recoil. The return eases into the idle stance. |

## Capture conditions

Desktop Chromium, 1440 × 900, Pixi, `/battle?farm=ascension_1&boss=aegis_sentinel&render=pixi`. The video uses a 1400 × 644 crop of the arena, sampled every 40 ms on the game clock. This is a controlled battle for visual review. The browser fixture raises HP, sets player skills to manual and schedules the initial cooldowns so all three casts occur in one clip. The running game handles casting, activation, damage, recoil, status lifetime and cleanup. These fixture settings are absent from the game code.

## Rebuilding

Run `node tools/sprites/aegis_vfx.cjs` from the project root with `@napi-rs/canvas@0.1.100` available to Node, then `npm run sprites:optimize`. The canvas dependency is only used for asset generation. If rebaking the supplied actor with the older `aegis.py`, run the VFX generator afterwards since some strip filenames are shared. The historical asset prefixes `ae-s2` and `ae-s3` still refer to Lance and Judgement respectively.

The existing optimizer drops the unregistered Forest Oblivion loop. The review branch preserves its baseline files and atlas entry by including `fx-fo-p2-loop.png` in a temporary copy of the sprite dump when regenerating the atlas.
