# Attack and skill sounds of the 21 heroes: drafts — Claude, 2026-12-28

Branch `wip/claude-hero-sounds`. **Not in the game yet**, the user listens first. User: "สร้างเสียงโจมตีและสกิล ฮีโร่ก่อน".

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
