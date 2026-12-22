# Eight skill effects, round 4 · code drafts — Claude, 2026-12-22

Branch `wip/claude-vfx-drafts-round4`, on top of the unmerged `wip/claude-vfx-blender-round3`. **Drafts: not wired into the game.** Drawn in code first, as the user asked; an approved draft gets its solid parts from Blender next.

Clips are old | draft, recorded in the real sprite lab with the wiring in `wiring.patch`.

| Skill | Draft |
| --- | --- |
| Fei S1 | Each of the three arrows turns into a jade swallow that dives on its own target; feathers and two crossing cuts stay in the air |
| Sylvara S1 | Thorn vines wind round the arrow; it goes through and a tree of light grows out of the target's back, then sheds its leaves |
| Sylas S1 | A small eclipse forms on the crossbow and flies on the bolt; it opens over the target and four blades close on it as a sight. The mark that stays is a coin-sized eclipse |
| Mordrienne S1 | A charred skull gathers on the wand, flies screaming in green fire and bites; its hex burns into the target and shrinks to the mark |
| Lysa S2 | A rose window of emerald glass and gold opens behind the ally and lights pane by pane, then stays as a small halo while the blessing lasts |
| Han S2 | A bronze temple bell drops over him, tolls and flakes away; the floating stones the user asked for on 2026-12-12 stay as they are |
| Aren S2 | Seven golden swords rise behind him and open like a crown, five smaller ones stay while the buff lasts. No ring under his feet (user 2026-12-05) |
| Bai Long S1 | A white dragon of river water leaves the spear, runs down the three cells and snaps its jaws on the last one |

FX timing follows the existing clip events. The wiring adds `PROJECTILE_SPAWN` to Fei's S1 clip so the flash at the bow also shows in fights (projectile skills send no `DAMAGE` clip event). No combat values or timings change.

## Rebuild a draft

```bash
python tools/sprites/hd/bake.py public/sprites fei-s1,sylvara-s1,sylas-s1,mordrienne-s1,lysa-s2,han-s2,aren-s2,bailong-s1
git apply docs/reviews/vfx-round4-drafts/wiring.patch
npm run sprites:optimize
SET=round4 node tools/dev/vfx-hd-clips.cjs stills http://127.0.0.1:4210 <out>
```

`sculpt.py` builds the skull and the dragon's head (`heads.npz`). The baked strips are not committed; optimized they weigh about 12 MB. The specs that name the old effects (`dusk-reaver`, `ashen-hex`, `iron-wanderer`, `bailong`, `swift-volley`, `roster-remodel`, `sprite-lab.component`) need the new names once a draft goes into the game.
