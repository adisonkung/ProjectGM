# Victory music — Claude, 2026-12-29

## Chosen: number 3 of the third round, in the game

[The real game with its own sound](in-game.mp4). User: "ใช้แบบ 3 ให้ดนตรีขึ้นตอน หน้าชัยชนะขึ้น ไม่ใช่ตอนมอนตัวสุดท้ายล้ม". The music therefore begins with the victory screen; in the films of the rounds below it still began with the fall of the last foe, so its big chord now comes 2.4 s after the screen has opened.

- Measured in real fights on floor 1: music and screen within .05 s, −23.6 LUFS against −24.7 of the fight before it, gone 1.2 s after a tap on the next floor, nothing after a defeat, no lost files, no page errors.
- `victory-music.spec.ts`: start, end, defeat, test room. `sound.service.spec.ts`: a dialog with its own sound.
- `public/sfx/victory.webm` 93 kB, `.mp3` 122 kB, loaded when a fight is won.
- Not heard on a real phone.

## Third round: a written tune, played by recorded instruments

[Film with all three](stage-clear-3.mp4). **Drafts.** User, about the second round: "มันยังไม่เหมือนอะยังให้อารม victory หรือ ผ่านด่านไม่พอ อะ". It had chords only. The reference also has a quick run upward, a tune, cymbal and timpani rolls; the "no drums" below was wrong. No ElevenLabs credits needed: every note is written in `tools/audio/stage_clear/pieces.py` and played with the recordings of VSCO 2 Community Edition (public domain, CC0, github.com/sgossner/vsco-2-ce, not in this repository).

| | Chords | Mood |
|---|---|---|
| 1 | A♭ E♭ F B♭ | brave, noble; the quiet bed under it is `clear-1` of the second round |
| 2 | Cm F Dm D G | begins dark, climbs without a stop into the light |
| 3 | A♭ B♭ G C | plain victory, the sunniest |

0 s the last foe falls: soft hit, harp and strings run up. Until 2.4 s the tune climbs, violas and cellos push in sixteenths, timpani and cymbal swell. 2.4 s the victory screen opens: the whole orchestra, crash. Then bells, gone after about 5 s. Rebuild: `VSCO=<clone> python3 tools/audio/stage_clear/pieces.py <out folder>`; masters `assets/audio/victory-drafts/win-1..3.mp3`. Balance of low and high and the tune checked against the reference by measuring; keys, chords and notes are our own.

## Second round: a short stage clear sound

[Film with all three](stage-clear.mp4). **Drafts: the game itself is unchanged.** User, about the first round: "ไม่ใช่แบบนี้ อะอันนี้ ref", with a clip of the stage clear of another game. Measured there: 4.6 s, strings and horns in one breath, no drums, starts in a dark minor chord, climbs, opens into a major chord after 3.2 s and rings away, no loop. Only that plan was taken over; keys, chords and notes are our own and the clip is not in the repository.

| | Chords | Takes |
|---|---|---|
| 1 | A♭ E♭ B♭ | `clear-1` |
| 2 | Cm, then Cm F Dm G | `clear-2a` (swell and last chord), `clear-2b` (the climb) |
| 3 | G D | `clear-3` |

The last chord falls on the moment the victory screen opens (2.4 s), a little glitter at the win and two soft bells when the rewards appear. Rebuild: `python3 tools/audio/stage_clear.py <out folder>`. The ElevenLabs credits of the month (40,000) are used up since this round.

## First round: three long pieces, not chosen

Branch `wip/claude-victory-music` from `origin/master` at `05a42977`. **Drafts to listen to: the game itself is unchanged.**

User: "ลองทำเสียงตอนชนะหรือตอน stage clear ทีผมขออารม epic7 เลย". Original music, no melody of another game. Earlier notes that still count: not funny, not Final Fantasy (no trumpet triplets, no marching snare), long enough, loops at the end, not shrill.

| | Take | Sound | Chords |
|---|---|---|---|
| [A](a-grand.mp4) | `grand` | orchestra, violins and horns, choir, deep drums, 100 BPM | D A Bm G |
| [B](b-rock.mp4) | `rock` | orchestra with electric guitars, drums and bass, 150 BPM | F♯m D A E |
| [C](c-elegant.mp4) | `elegant` | solo violin, piano, harp, modern drums, 100 BPM | C F C G, Am F C G |

What sounds when: the last chord of the piece and glitter the moment the last foe falls, a swell while "ชนะ!" stands there, the theme exactly when the victory screen opens (2.4 s), then eight bars that go round, a little quieter.

- Rebuild: `python3 tools/audio/victory.py <out folder>`. Takes in `assets/audio/victory-drafts`, how they were asked for in `tools/audio/victory.prompts.json` (`grand-spare` is a second take of A). The older drafts `kr`, `jp`, `neo`, `east` stay there too.
- Checked by measuring: key, chords per bar, loudness, the moment the theme starts, the change of the sound at the seam (inside what a normal beat does). Nobody has listened yet.
- After the choice: export for the game, play it from `BattleComponent.finishSoon`, stop it when the page or the result screen is left.
