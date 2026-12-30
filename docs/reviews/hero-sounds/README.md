# Attack and skill sounds of the 21 heroes — Claude, 2026-12-28

Branch `wip/claude-hero-sounds`. User: "สร้างเสียงโจมตีและสกิล ฮีโร่ก่อน", then after four rounds of drafts "ใส่เสียงในเกมเลย". **In the game on this branch**, not merged. [A real fight with its sound](tower-9.mp4). Its sound was mixed by a script and is about 1.5 dB louder than the game was then, 4 dB louder than the game is now; the films of the [tower monsters](../tower-monster-sounds/README.md) are as loud as the game.

## In the game

- `python3 tools/audio/export.py` turns `cues.py` into `public/fight-sfx/*.webm|mp3` (tone, overtones and hall baked in, silence cut off) and `core/data/fight-sounds.generated.ts` (what each action plays and when).
- `battle/sound/action-sounds.ts` schedules, `battle/sound/fight-sound.ts` plays. The battle page and the sprite lab pass on every engine event.
- **The hit of a shot follows the real flight.** The drafts were timed at one distance in the lab. Cues that belong to a hit start from the moment the engine says it lands, with their loudest point on it. The same for the strikes of Aren's Ultimate, whose clips are drawn at random, and for Draeven's blood burst, which waits for the fifth hit he takes.
- **Same clock as the picture.** Pause, hit-stop and the cut-in hold the sounds, and while one hero's Ultimate plays the sounds of the others wait and what still rings steps back. At ×2 and ×4 the sounds move closer together, keep their pitch and lose long tails.
- **Loudness.** User, 28 December: "ปรับเสียงตั้งต้นให้ไม่ต้องดังมากนะ เอาแค่พอได้ยินพอ ไม่งั้นพอเสียงตีกันหลายๆตัว น่าจะดังเกิน". One skill already reaches the limiter, so many heroes together are barely louder than one. At the default volume (70 %), loudest parts: basic attack .024, one skill .058, five skills at once .071, an Ultimate .076, an Ultimate with five skills .077; for comparison a menu tap .011, level up .10. `LEVEL` and `AFTER` in `fight-sound.ts`: `AFTER` makes the whole fight louder or quieter. Since the [tower monsters](../tower-monster-sounds/README.md) everything in the game is a quarter lower than these numbers. Since 30 December the fight alone is another quarter lower (`AFTER` .3).
- **Limits.** Of basic attacks in the same moment the second is lower and the third is not heard; at most three within a third of a second. No basic attack above 26 voices, nothing new above 44 (the busiest fight at ×4 had 29).
- When a hero falls, what he was about to do is not heard any more, his arrows in the air still land.

| Check | Result |
|---|---|
| Sound of the game against the approved mix, eight actions recorded from the running game | rise and fall of the loudness .92 to .995 alike, .84 for Vaelric's Ultimate, whose loudest hits the limiter holds back |
| Five teams in real tower fights (Pixi at ×1, DOM and Pixi at ×4), two of them to the end | every skill and Ultimate cast was heard, no lost file, no page error, peak .24 at the default volume |
| Every one of the 84 actions, cast in the spec | every sound and every hit is played |
| Menu open, back in the fight, fight left | silence, sound, silence and memory freed |
| Sound switched off | no file loaded, no audio started |
| Weight of a team | .3 to .7 MB (WebM; MP3 where a browser cannot decode it) |

Repeat with `tools/dev/fight-sounds-battle.cjs`. Not listened to on a real phone.

## The sounds

- 84 actions (basic attack, S1, S2, Ultimate of every hero), built from 161 sounds made with ElevenLabs. Every hit, shot and heal has a sound on it; the times were read from the running game (sprite lab, frozen clock).
- `assets/audio/heroes/*.mp3`: the chosen take of each sound. `tools/audio/heroes/prompts.json`: how each was asked for. `make.py <name>` asks for a new take, `cues.py` says which sound plays when, how loud and how high, `play.py <action> <out.wav>` mixes one action.
- Approved by the user before this round: sword (Aren S1), burning sword (Kael S1), ice (Mirelle S2), heal (Lin Xue S1), bow version B (Fei S1).
- `cues.py` also has `TONE`: what is done to a sound before it is mixed (filters, overtones so that deep sounds are heard on a phone speaker, a stone hall behind it), and `hush`, a short step back just before a big hit.
- `assets/audio/victory-drafts/`: four moods for the victory music (Korean fantasy, Japanese anime, electronic, East Asian) and the sparkling opening hit. Put aside by the user, none chosen, no loop cut yet.

## Second round, the user's notes of 28 December

| Hero | Note | Now |
|---|---|---|
| Lin Xue S2 | paper, then a "ching" or a heal behind it | paper cranes, a small jade bell where the heal lands, the approved healing glow |
| Kael Ultimate | grander | two swings of fire, a breath of silence, explosion with a deep hit and a wall of fire |
| Sylvara, all four | no whistle, explosive shots | "whoomp" from the bow, boom on the hit; in the Ultimate one explosion per falling volley |
| Elira, all four | the buffs and heals of a priest | soft bells and a holy glow, all in one key (F major) |
| Vaelric Ultimate | the teleport is not cool | space tears open, a deep hit at every shadow step, silence, then the explosion |
| Mordrienne, all four | a wizard's duel, was funny | swish of the wand, crack of the spell, dark explosion in a stone hall |
| Lucien, Lysa, Nyra, all four | too shrill | fuller sounds, the old ones only quietly behind them |
| Aren S2 | darker | deep surge of fire |
| Fei Ultimate | the bird sounds like a swan | a huge raptor, rough and a third lower, over burning wings |
| Han S2 | a struck Shaolin temple bell | deep bronze bell that swings and fades for three seconds |

Share of the sound above 2.5 kHz, before → after: Lysa S1 1.00 → .01, Lucien S1 1.00 → .15, Lucien Ultimate .80 → .05, Nyra S2 .93 → .25, Aren S2 .91 → .09. The first prompts all asked for "clear bright mids"; two takes had a real defect that can be seen in the spectrogram (Sylvara S1 a falling whistle, Mordrienne basic a meowing sweep). The other 54 actions are unchanged. The replaced sounds are in the history of this branch (`86e0589b`).

## Third round, the same day

User: "มอร์เดรียนน์ มันมีเสียงคล้ายๆเสือคำราม เปลี่ยนเป็นเสียงงูได้ปะ", "ไนรา เสียงมันออกกระดาษๆไปหน่อย ไม่เหมือนคริสตัล".

- **Mordrienne S1, S2, Ultimate:** the explosions with a wavering deep band (the growl) are gone. Now one clean dark boom, a rattlesnake while she charges and a big snake that hisses when it lands and dies away; quiet hisses and rattles while the manor of her Ultimate stands.
- **Nyra, all four:** the "crystal" takes were pure crackle without one ringing line in the spectrogram, the same as paper. Now five real struck crystals, scattered by `shards()` in `cues.py` on the notes of one scale: a few that climb while she charges, up to 24 that fall after the Ultimate. The ringing lines stay between .7 and 2.4 kHz, so it is not shrill again.

## Fourth round

User: "ไนรา เสียงมันเป็นระฆัง crystal ไปไม่เหมือนศิลา", "มอร์เดรียนน์ เสียงปรับมาใหม่แหลมไปหน่อย".

- **Nyra, all four:** solid stone. Rocks that clack, a boulder that splits, spikes that break through the ground, a monolith that crashes, rune stones that grind while she charges. The struck crystals of the round before are only left as short clacks (`gems()`, cut off after a tenth of a second), so nothing rings.
- **Mordrienne S1, S2, Ultimate:** the snake is now mostly a deep hollow breath, the hiss lies an octave lower behind it. Share of the sound above 2.5 kHz: S2 .64 → .29, Ultimate .71 → .23.

For next time: a spectral flatness at .5–9 kHz above about .3 sounds like paper, glass is below .1.

Claude cannot hear. The takes were chosen by measurement (loud at once, no single ringing note, audible on a phone speaker), so the ear of the user decides.

Licence: ElevenLabs allows commercial use only for sounds made while a paid plan is active. Check the plan of the account before the game earns money.

## Lin Xue's basic attack, 2026-12-29

[Bells of the first round, new, alternative](linxue-basic.mp4), on branch `wip/claude-victory-music`.

1. "ฝากเปลี่ยนเสียงโจมตีธรรมดา หลินเสวี่ยหน่อย มันเป็นเสียงน้ำและแปลกๆ ขอเป็นอารม วิ้งเบาๆ หรือ ฟริ้งเบาๆ อะ": the water drop `lx-basic` is gone. Small glass bells took its place.
2. "แหลมไปขอให้ดูเบา และนุ่มนวลกว่านี้หน่อยมันกระดิ่ง": the bells are gone too. Now `lx-glow` as the lotus leaves the staff and `lx-bloom` where it lands: round tones that swell in instead of being struck, with a little breath.

| | water | bells | glow (in the game) | breath (alternative) |
|---|---|---|---|---|
| middle of its spectrum | 4,100 Hz | 2,000 Hz | 570 Hz | 840 Hz |
| part that is sharp | 59 % | 24 % | 0 % | 0 % |
| loudest moment of the attack | -23 dB | -26 dB | -28 dB | -30 dB |

Rebuild: `python3 tools/audio/heroes/lotus_glow.py`, then `python3 tools/audio/export.py`. Both sounds play in real fights on floor 6 with two teams. Not heard on a real phone.
