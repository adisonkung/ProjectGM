# Reference-inspired VFX for five skills

User 2026-12-22: "ลองทำหลายๆ สกิลให้ดูหน่อย", then "ใส่ทั้ง 5 สกิล" after seeing the clips. All five are now in the game. [Captures from real fights](in-game.jpg) (tower floor 10 and Hunt V; the third one uses the DOM renderer). Pending visual review.

Damage, cooldowns, durations, targets and cast times are unchanged.

**The drawing shown here was replaced on the same day: see [vfx-hdr](../vfx-hdr/README.md).** The behaviour notes below still apply.

The clips below are the approved samples: the previous effect on the left and the new one on the right, using the real map, sprite sheets, clip timing and FxDef boxes. The stage is composed by a script, not recorded in the game.

| Clip | Skill | Idea taken from the reference | Our version |
| --- | --- | --- | --- |
| [raven.mp4](raven.mp4) | Raven S2 | spinning red crescent, then a burst | tilted crimson ring behind and in front of him, long cut, twisting silk ribbons |
| [sylvara.mp4](sylvara.mp4) | Sylvara S2 | thorn vine that flowers | a whip strikes, vines knot around the rooted target, blossoms open, petals scatter when the 2 s root ends |
| [guardian.mp4](guardian.mp4) | Ancient Forge Guardian, Forge Core Detonation | magma block that cools, then explodes | a basalt core over each target glows, cools, drops and detonates at the 1.0 s cast end |
| [linxue.mp4](linxue.mp4) | Lin Xue S2 | paper cranes on a ribbon, pillar | cranes circle the ally and spiral in, a jade pillar lands on the heal, three cranes fly off. The current Qi Guard dome stays |
| [sylas.mp4](sylas.mp4) | Sylas Ultimate | three rings in a line, beam | rune rings open along the shot during the 1.2 s hold, the bolt shatters them. The current aura, target lock and impact stay |

The sixth effect (a glowing manta ray) has no sample: no hero has a matching theme yet.

The shapes, palettes and code are our own. No art or code from the reference is used.

## In the game

- Drawing and rebuild steps: [vfx-hdr](../vfx-hdr/README.md).
- `FxDef.pair`: the second depth layer of a status or monster ground effect. It spawns and is removed with the first.
- `SheetDef.statusFx[..].end`: a one-shot when the status ends for any reason (time, cleanse, death). Sylvara's petals use it.
- `FxDef.aim`: turns a self effect toward the cast target, so Sylas's rings follow a shot to another lane. A `span` with an `anchor` ends on the caster's weapon tip.
- Sylas's Ultimate clip now names `PROJECTILE_SPAWN` at the same frame as `DAMAGE`. Forge Core's `mainDuration` is 1.3 s for the longer blast (visual only).
- The previous effects stay defined but unbound: `rv-s2-slash`, `rv-s2-hit`, `sw-s2-impact`, `sw-s2-root-*`, `lx-s2-main`, `sy-ult-charge`, `sy-ult-bolt`, `forge-core-warning`, `forge-core-explosion`.

Checks: `tools/dev/vfx-ref-browser.cjs` (sprite lab at exact times, Pixi or DOM) and `tools/dev/vfx-ref-battle.cjs` (real fights: every layer appears, no page errors).
