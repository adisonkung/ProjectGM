# New VFX for six more skills

User 2026-12-22: after a survey of all 63 hero skills in the sprite lab, "ทำทั้ง 6 สกิล". [Captures from real fights](in-game.jpg) (tower floor 10 in Pixi, floor 9 in the DOM renderer). Pending visual review.

Damage, cooldowns, durations, targets and cast times are unchanged.

**The drawing shown here was replaced on the same day: see [vfx-hdr](../vfx-hdr/README.md).** The behaviour notes below still apply.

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

- Drawing and rebuild steps: [vfx-hdr](../vfx-hdr/README.md).
- Tang Xun's hand flashes (`tx-s2-release0/1/2`, and the old S1 one) had never appeared, because a projectile skill never sends a `DAMAGE` clip event. They now hang on `PROJECTILE_SPAWN`. His S1 clip names it on the frame of `DAMAGE`; for the three throws of S2 the engine sends it.
- The sprite lab chose the recipients of an impact effect differently from the battle page. Lysa's resurrection light and guard crest were missing there; both now show. The battle page always drew them.
- The previous effects stay defined but unbound: `tx-s1-fang`, `tx-s1-charge`, `tx-s1-release`, `tx-s1-impact1/2/3`, `tx-s2-blade`, `tx-s2-impact1/2/3`, `rv-ult-slam`, `rv-ult-impact`, `yz-s2-main`, `yz-s2-impact`, `kl-s1-impact`, `kl-s2-impact1/2`.

Checks: `tools/dev/vfx-six-battle.cjs` (real fights: which layers appear, page errors). Clips: `tools/dev/vfx-hd-clips.cjs`.
