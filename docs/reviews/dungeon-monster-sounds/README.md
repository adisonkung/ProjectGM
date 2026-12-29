# Sounds of the daily dungeons — Claude, 2026-12-29

Branch `wip/claude-dungeon-monster-sounds`, on top of the unmerged `wip/claude-tower-monster-sounds`. **In the game on this branch**, not merged.

User: "เสียงมอนดันเจี้ยนรายวันต่อ", after the tower.

Real fights with their sound, as loud as the game plays them at its default volume: [Training Ground](training.mp4), [Equipment Hunt](hunt.mp4), [Aegis Sentinel](aegis.mp4), [Jadecrest Guardian](jadecrest.mp4). Hero health is held up and the boss is worn down evenly for the film, everything else is the game.

Every action one after the other, also at the loudness of the game: [Training Ground](training-actions.mp4), [Equipment Hunt](hunt-actions.mp4), [the two guardians](guardians-actions.mp4).

| | |
|---|---|
| Grand Training Sentinel | stone plates that grind, stones that lock one after the other, slabs that burst out of the floor, a breaker that rolls away along the ground |
| Spirit Examiner | a low hum without words, a temple gong when the chant is done |
| Wooden Disciple, Training Wisp | hardwood; a soft spark, blown out like a flame |
| Ancient Forge Guardian | bellows that draw breath, a torrent of fire, a core that throbs and then goes off, a long groan of iron when he falls |
| Cave Gnawer, Ore Beetle, Relic Scavenger | jaws; rock and ore; an old crossbow and a sack of iron |
| Aegis Sentinel | nine tower shields that ram into the floor one by one, doors that fly open, a lance that is put together in three heavy clunks while the charge climbs, the beam, and the lance breaking when the heroes stop him |
| Jadecrest Guardian | a real tiger: growl, leap, a landing that throws the bamboo aside, the roar over one stroke of a stone gong |
| Solar Oculus | keeps the sounds he had since 13 December, gets a fall |

The Skill Trial needs nothing new: it is fought against the team's own Echoes, who sound like their heroes, lower and quieter.

## In the game

- `tools/audio/monsters/dungeons.py` says which sound plays when, written like `tower.py`; `tools/audio/export.py` knows both. 33 actions from 43 new ElevenLabs sounds (`assets/audio/monsters`, how each was asked for: `prompts.json`) and some of the tower's and the heroes'. About 1,800 credits.
- The variants a dungeon is filled with (`ore_beetle@…`, `aegis_sentinel@3`) sound like the monster they are made of.
- Times were read from the running game and from the effect code: shields every quarter of a second, lance parts home at .85, 1.65 and 2.45 s, stones from .24 s, the core that lands at 1.0 s.
- **Solar Oculus was much louder than everyone else.** His sounds go straight to the speaker, not through the limiter of the fight. In a real fight he reached a peak of .43 and −22 LUFS, all others .17 and −26. His levels in `sound.service.ts` are now about a third: peak .22, −25.4 LUFS.

- **Bug fixed that came with the tower sounds:** when a boss cast one skill right after another, the last sounds of the first skill came up to three seconds late (the doors of Aegis fell shut long after they were gone). `ActionSounds.advance` took the clock of the new cast for the old one. A spec holds it.

| Check | Result |
|---|---|
| Real fights: Training III, IV, V, Hunt IV, V and all three guardians, in Pixi, Training V in DOM at ×4 | every monster cast and boss attack that came up was heard, no lost file, no page error |
| Every dungeon monster and skill, cast in the spec | every sound is played, basic attacks within .04 s of the blow |
| Loudness of whole fights | −25.4 to −26.8 LUFS at ×1 like the tower, −24.1 at ×4 |
| Typechecks, 1,620 Karma tests, production build | pass, 936.7 kB initial |

Not seen in a real fight: Training Chant (the examiners fell first) and the breaking lance. Both are in the spec.

Eight of the first sounds were asked for again: gravel that hissed, a charge that wobbled, a hum too low for a phone speaker.

Claude cannot hear: takes were chosen by measurement and spectrogram, the ear of the user decides. Not heard on a real phone. Without sounds still: Regulus and artifacts.

Repeat the fights with `FARM=hunt_4 node tools/dev/fight-sounds-battle.cjs <dir>` (`GUARDIAN=aegis_sentinel` picks the guardian, `BOSS=2` wears him down twice as fast).
