# New VFX for six more skills

User 2026-12-22: after a survey of all 63 hero skills in the sprite lab, "ทำทั้ง 6 สกิล". [Captures from real fights](in-game.jpg) (tower floor 10 in Pixi, floor 9 in the DOM renderer). Pending visual review.

Damage, cooldowns, durations, targets and cast times are unchanged.

The clips play the previous effect on the left and the new one on the right. Both sides are recorded in the real sprite lab.

| Clip | Skill | Before | Now |
| --- | --- | --- | --- |
| [tangxun-s1.mp4](tangxun-s1.mp4) | Tang Xun S1 | a small glint and a thin knife | jade wind winds into a fang at his hand, drills through the line and bites every pierced unit |
| [tangxun-s2.mp4](tangxun-s2.mp4) | Tang Xun S2 Severing Chain | three small knives, no chain | blades 1 and 2 nail a chain to the target and tie it, blade 3 cuts everything apart |
| [raven-ult.mp4](raven-ult.mp4) | Raven Ultimate | a thin red streak | a giant shadow axe gathers at the apex and follows his chop, the floor splits in blood light |
| [yuezheng-s2.mp4](yuezheng-s2.mp4) | Yue Zheng S2 | a white-cyan flash over both units | a crimson-gold flame tiger leaps out of the shield and bites, then the shock front runs on |
| [kael-s1.mp4](kael-s1.mp4) | Kael S1 | sparks | an armour plate is split along the cut, its halves fall away |
| [kael-s2.mp4](kael-s2.mp4) | Kael S2 | the same sparks twice | the first cut keeps burning, the second closes the cross, then it bursts |

## In the game

- Drawing: `tools/sprites/vfx_six.py` on the kit `vfx_kit.py`. Bake with `python3 tools/sprites/vfx_ref_bake.py [out] [name]`, copy the sizes and pivots from `tools/sprites/vfx_ref_report.json` into `sprites.ts`, then run `npm run sprites:optimize`.
- Tang Xun's clips now name `PROJECTILE_SPAWN` on the frames of `DAMAGE`. A projectile skill never sends a `DAMAGE` clip event, so his hand flashes (`tx-s2-release0/1/2`, and the old S1 one) had never appeared.
- The sprite lab chose the recipients of an impact effect differently from the battle page. Lysa's resurrection light and guard crest were missing there; both now show. The battle page always drew them.
- The previous effects stay defined but unbound: `tx-s1-fang`, `tx-s1-charge`, `tx-s1-release`, `tx-s1-impact1/2/3`, `tx-s2-blade`, `tx-s2-impact1/2/3`, `rv-ult-slam`, `rv-ult-impact`, `yz-s2-main`, `yz-s2-impact`, `kl-s1-impact`, `kl-s2-impact1/2`.

Checks: `tools/dev/vfx-six-battle.cjs` (real fights: which layers appear, page errors). Clips: `tools/dev/vfx-six-clips.cjs <before url> <after url> <out>` with two dev servers.
