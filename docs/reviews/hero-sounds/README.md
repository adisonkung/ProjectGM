# Attack and skill sounds of the 21 heroes: drafts — Claude, 2026-12-28

Branch `wip/claude-hero-sounds`. **Not in the game yet**, the user listens first. User: "สร้างเสียงโจมตีและสกิล ฮีโร่ก่อน".

- 84 actions (basic attack, S1, S2, Ultimate of every hero), built from 114 sounds made with ElevenLabs. Every hit, shot and heal has a sound on it; the times were read from the running game (sprite lab, frozen clock).
- `assets/audio/heroes/*.mp3`: the chosen take of each sound. `tools/audio/heroes/prompts.json`: how each was asked for. `make.py <name>` asks for a new take, `cues.py` says which sound plays when, how loud and how high, `play.py <action> <out.wav>` mixes one action.
- Approved by the user before this round: sword (Aren S1), burning sword (Kael S1), ice (Mirelle S2), heal (Lin Xue S1), bow version B (Fei S1).
- `assets/audio/victory-drafts/`: four moods for the victory music (Korean fantasy, Japanese anime, electronic, East Asian) and the sparkling opening hit. Put aside by the user, none chosen, no loop cut yet.

Claude cannot hear. The takes were chosen by measurement (loud at once, no single ringing note, audible on a phone speaker), so the ear of the user decides.

Licence: ElevenLabs allows commercial use only for sounds made while a paid plan is active. Check the plan of the account before the game earns money.
