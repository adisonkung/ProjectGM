# Sounds of Regulus and of the artifacts — Claude, 2026-12-29

Branch `wip/claude-regulus-artifact-sounds`, on top of the unmerged `wip/claude-dungeon-monster-sounds`. **In the game on this branch**, not merged. With these everything in a fight has a sound.

User: "เรกูลัส กับ อาร์ติแฟก ต่อ", after the daily dungeons.

[A real fight against Regulus](regulus.mp4) by a team that wears five artifacts, as loud as the game plays it at its default volume. Hero health is held up and the four stones are worn down evenly for the film, everything else is the game.

Every action one after the other, also at the loudness of the game: [Regulus](regulus-actions.mp4), [the twelve artifacts](artifacts-actions.mp4).

| Regulus | |
|---|---|
| Basic attack | a gate glows, a great blade flies, one heavy cut of steel |
| Royal Lance | a golden hum that swells, six of the twelve swords drawn in their seal, each lower than the last, then the lance through the marble |
| Treasury Rain | a dark drone that climbs, a wave of whooshes, twenty weapons into the floor; if the heroes break it, the power caves in and swords drop |
| Imperial Barrage | the gates are sucked together, the great gate opens with a boom, then a stab or a chop **for each of the sixteen weapons when it really lands**, the last one the heaviest, and the gates close |
| Awakening | the second ruby bursts, two slow heartbeats under his words, then the vault blows open with the roar of a real lion, coins and four more gates |
| The stones | ruby breaks in heavy pieces, the golden cores go off in a deep burst; with the last one his gates close, the power runs out of him and he slumps on the throne |

| Artifact | |
|---|---|
| Dragon Pearl, Thunder Eye, Night Fang, Crimson Thorn | a small meteor; one short thunderclap and its echo; a bite; briars that draw tight |
| Eternal Aegis, Jade Heart, Dawn Bell | a shield set down, with a low hum; two beats of a stone heart; two soft strokes of a round bell |
| Jade Lotus, Moon Chalice, Soul Lantern | warm breath that rises and settles; a dark swirl that runs over; smoke drawn in, a flame |
| Fate Hourglass, Star Core | clockwork that runs back and clunks; a rush that ends in a soft pulse |

Artifacts are heard many times on top of the skill that sets them off, so they are short, round and a little below a basic attack.

## In the game

- `tools/audio/monsters/regulus.py` (one set for his three difficulties) and `tools/audio/relics.py` say which sound plays when, `tools/audio/export.py` knows both. 33 new ElevenLabs sounds (`assets/audio/monsters/rg-*`, `assets/audio/relics`, how each was asked for: `prompts.json`, `relics.prompts.json`), about 1,400 credits.
- The engine says a little more, nothing it does has changed: `artifact` carries who wears it (`src`), `barrageImpact` its skill and which weapon it was, `stoneBroken` is new, and `death` of the first golden stone is marked `part` (he fights on).
- **The barrage follows the engine, not the clock.** When one stone breaks he goes on throwing; when he wakes, what is still in the air is gone, and so is its sound. At ×4 some of them are left out, never the last.
- An artifact belongs to the one who wears it: the hourglass sounds inside the Ultimate that sets it off, while the rest of the field waits. Crimson Thorn strikes three foes and is heard once.
- A fight loads only the artifacts that are worn. The sprite lab plays them too.

| Check | Result |
|---|---|
| Real fights to the end: Regulus Normal (Pixi, ×1), Hard (×2), Nightmare (DOM, ×4, two teams); floors 14 and 15 with artifacts worn (Pixi and DOM) | every attack, cast, stone and awakening heard, all twelve artifacts heard, no lost file, no page error |
| Loudness of whole fights | −25.7 to −26.3 LUFS at ×1 like the tower and the dungeons, −24.8 at ×2, −24.3 at ×4 |
| His cuts within .04 s of the blow, every weapon of the barrage, stones, awakening and defeat, artifacts | in the specs (`action-sounds.spec.ts`, `fight-sound.spec.ts`) |
| Typechecks, 1,628 Karma tests, production build | pass, 936.7 kB initial |

Not seen in a real fight: the broken Treasury Rain (no team stopped it).

Not from this work: `HomeBagComponent centers the bag in the viewport` failed once in five full runs. Another test had left the page with a scrollbar (15 px), the order is random; alone and in the next run it passes.

Twelve of the first sounds were asked for again: whooshes that hissed, a bell that was all overtones, steel that rang.

Claude cannot hear: takes were chosen by measurement and spectrogram, the ear of the user decides. Not heard on a real phone.

Repeat the fights with `RAID=normal RELICS=1 SECS=60 node tools/dev/fight-sounds-battle.cjs <dir>` (his stones break one after the other within that time) and `RELICS=1 FLOOR=15 …`.
