# The nine skills of the ascension guardians · code drafts — Claude, 2026-12-25

Branch `wip/claude-vfx-boss-drafts-3`, on top of the unmerged `wip/claude-vfx-blender-boss-2`. Drafts only: **the game itself is unchanged**, the user picks which of them get Blender models.

User: "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนเดิม วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref". These nine are the last boss skills with their old effects. Clips are old | draft, recorded in the real sprite lab.

| Skill | Clip | Draft |
| --- | --- | --- |
| Aegis Sentinel, Guard | [aegis-guard.mp4](aegis-guard.mp4) | Nine tower shields fall out of the light one after another and lock into a rampart round him, a curtain of blue light behind them. They stand for exactly as long as the status and spark when he is hit |
| Aegis Sentinel, Gate Judgement | [aegis-judgement.mp4](aegis-judgement.mp4) | The marked 3 × 2 cells are a pair of doors in the floor. Light leaks through the seam, they fly open, a gothic gate of light stands up and they slam shut |
| Aegis Sentinel, Light Lance | [aegis-lance.mp4](aegis-lance.mp4) | A giant lance is put together round his spear in three pieces, so the time left to break him can be read. Then a white-hot shaft of light opens over all three lanes |
| Jadecrest Guardian, Stomp | [jade-stomp.mp4](jade-stomp.mp4) | A huge paw print is scratched into the marked 2 × 3 cells, pressed into the stone, and claws of jade come up out of its toes |
| Jadecrest Guardian, Pounce | [jade-pounce.mp4](jade-pounce.mp4) | Wind gathers under the crouch, a ring of bamboo shoots marks the landing. A grove of jade bamboo shoots up round the tiger and is mown down by its own wind |
| Jadecrest Guardian, Roar | [jade-roar.mp4](jade-roar.mp4) | Nine blades from the mane form a horn at the jaws. The roar runs out in rings of split air and the blades stick in the marked cells |
| Solar Oculus, Seals | [solar-seals.mp4](solar-seals.mp4) | A golden sundial under every marked hero. Its hand of light goes round once, then noon strikes as a shaft of light |
| Solar Oculus, Sweep | [solar-sweep.mp4](solar-sweep.mp4) | A rod of sunlight with rings and lenses at the eye. Every lane it strikes is cut open and burns |
| Solar Oculus, Eclipse | [solar-eclipse.mp4](solar-eclipse.mp4) | A blazing sun rises behind the eye and a moon slides over it; the crescent that is left is the time left to break. Diamond ring, totality with a pearl corona, three pulses |

Effects follow the existing cast times, areas, statuses and events. No combat values change. Optimized, the nine drafts weigh about 52 MB; the Blender versions will be packed as in the last rounds.

## Drawing

New modules in `tools/sprites/hd/`: `aegis`, `jadecrest`, `solaroculus`.

```bash
python tools/sprites/hd/bake.py public/sprites aegis-,jade-p,jade-roar,jade-struck,solar-
```

```bash
git apply docs/reviews/vfx-boss-drafts-3/wiring.patch && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

The wiring patch binds the drafts under `ae12-*`, `jc12-*`, `so12-*` and keeps the sounds of the Oculus on the new keys. It also holds two generic additions: a lane sweep may name a `groundFx` that lies in the struck lane, and the sprite lab puts a cast mark with `groundFromBodyFront` on the cells the strike hits, as the battle page does. The specs that name the old keys (the three guardians, the battle page) are not updated yet; that comes with the final version. Clips: `SET=boss3 LABEL='ร่าง' node tools/dev/vfx-hd-clips.cjs clips <old url> <draft url> <dir>`.
