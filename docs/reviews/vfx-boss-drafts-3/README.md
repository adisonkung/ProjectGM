# The nine skills of the ascension guardians · code drafts — Claude, 2026-12-25

Branch `wip/claude-vfx-boss-drafts-3`, on top of the unmerged `wip/claude-vfx-blender-boss-2`. The pictures are drafts and not in the game yet; the user picks which of them get Blender models. One rule did change on this branch: Jade Guardian Roar no longer deals damage (see below).

User: "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนเดิม วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref". These nine are the last boss skills with their old effects. Clips are old | draft, recorded in the real sprite lab.

| Skill | Clip | Draft |
| --- | --- | --- |
| Aegis Sentinel, Guard | [aegis-guard.mp4](aegis-guard.mp4) | Nine tower shields fall out of the light one after another and lock into a rampart round him, a curtain of blue light behind them. They stand for exactly as long as the status and spark when he is hit |
| Aegis Sentinel, Gate Judgement | [aegis-judgement.mp4](aegis-judgement.mp4) | The marked 3 × 2 cells are a pair of doors in the floor. Light leaks through the seam, they fly open, a gothic gate of light stands up and they slam shut |
| Aegis Sentinel, Light Lance | [aegis-lance.mp4](aegis-lance.mp4) | A giant lance is put together round his spear in three pieces, so the time left to break him can be read. Then one dead straight beam at the height of the spear, a third bigger than the old one: white core, blue sheath, two long bands of gold, a crown of light at its mouth |
| Jadecrest Guardian, Stomp | [jade-stomp.mp4](jade-stomp.mp4) | A huge paw print is scratched into the marked 2 × 3 cells, pressed into the stone, and claws of jade come up out of its toes |
| Jadecrest Guardian, Pounce | [jade-pounce.mp4](jade-pounce.mp4) | Wind gathers under the crouch, a ring of bamboo shoots marks the landing. A grove of jade bamboo shoots up round the tiger and is mown down by its own wind |
| Jadecrest Guardian, Roar | [jade-roar.mp4](jade-roar.mp4) | A disc of jade as high as a house climbs behind him over karst peaks and a black bamboo grove; nine gold studs on it light up and count the cast. At the roar it blazes, the grove is thrown away from him and the sound runs over the whole floor. His mane burns with jade fire while the buff lasts, every hero carries a heavy jade ring round the ankles while the debuff lasts |
| Solar Oculus, Seals | [solar-seals.mp4](solar-seals.mp4) | A golden sundial under every marked hero. Its hand of light goes round once, then noon strikes as a shaft of light |
| Solar Oculus, Sweep | [solar-sweep.mp4](solar-sweep.mp4) | A rod of sunlight with rings and lenses at the eye. Every lane it strikes is cut open and burns |
| Solar Oculus, Eclipse | [solar-eclipse.mp4](solar-eclipse.mp4) | A blazing sun rises behind the eye and a moon slides over it; the crescent that is left is the time left to break. Diamond ring, totality with a pearl corona, three pulses |

Effects follow the existing cast times, areas, statuses and events. Optimized, the nine drafts weigh about 65 MB; the Blender versions will be packed as in the last rounds.

## Second pass, 2026-12-25

User: "ผู้พิทักษ์ตราปฐม ทวนแสงทะลวงแนว ขอยิงเลเซอแบบตรงเหมือนเดิมได้ไหมแต่จอใหญ่หน่อย" and "คำรามพิทักษ์หยก ชาจคำรามขออลังการเหมือนจ่าฝูงหมาป่าหน่อย และปรับสกิลจาก ทำดาเมจโจมตีเป็น เพิ่ม buff ให้ตัวเองและ debuff ฮีโร่แทน".

**Jade Guardian Roar is a buff skill now** (in the game code of this branch, `jadecrest-guardian.ts`, `status-effects.ts`). It hurts and stuns nobody. Cast time, cooldown and the Pounce that follows stay.

| | Before | Now |
| --- | --- | --- |
| Himself | – | `jade_fury` พยัคฆ์พิโรธ: ATK +15 %, 6 s |
| Heroes | ×1 damage and 0.8 s stun in the 2 × 3 cells ahead | `jade_dread` ข่มขวัญ on every hero: ATK −5 %, DEF −10 %, 5 s, can be cleansed |

The values are provisional and small on purpose. 40 fights per bot and tier at the recommended level (`npm run balance -- 40 rec - --farm=ascension_N --asc=jadecrest_guardian --metrics`):

| Tier | Before, AUTO / TACTICAL | Now, AUTO / TACTICAL |
| --- | --- | --- |
| I | 100 / 100 %, 66 s, no deaths | 100 / 100 %, 67 s, no deaths |
| II | 100 / 100 %, 86 s, no deaths | 100 / 100 %, 94 / 91 s, 1.5 / 1.25 deaths |
| III | 100 / 100 %, 97 s, 0.75 deaths | 100 / 100 %, 97 / 99 s, 0.25 / 0 deaths |

Stronger values were tried first (ATK +25 %, attack speed +15 %, 8 s; ATK and DEF −15 %, 6 s): tier III fell to 75 % wins on AUTO.

With the wiring patch applied both skills were also played in real fights of Ascension I: the Roar in Pixi and DOM, the Lance in Pixi. Every layer appeared (charge, release, buff, debuff and their ends) and the page threw no errors.

## Drawing

New modules in `tools/sprites/hd/`: `aegis`, `jadecrest`, `solaroculus`.

```bash
python tools/sprites/hd/bake.py public/sprites aegis-,jade-,solar-
```

```bash
git apply docs/reviews/vfx-boss-drafts-3/wiring.patch && python tools/sprites/hd/apply.py && npm run sprites:optimize
```

The wiring patch binds the drafts under `ae12-*`, `jc12-*`, `so12-*` and keeps the sounds of the Oculus on the new keys. It also holds two generic additions: a lane sweep may name a `groundFx` that lies in the struck lane, and the sprite lab puts a cast mark with `groundFromBodyFront` on the cells the strike hits, as the battle page does. The specs that name the old keys (the three guardians, the battle page) are not updated yet; that comes with the final version. Clips: `SET=boss3 LABEL='ร่าง' node tools/dev/vfx-hd-clips.cjs clips <old url> <draft url> <dir>`.
