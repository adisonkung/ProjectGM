# Background music — Claude, 2026-12-30

[Floor 7 with its music](floor-7.mp4): two waves with the tower song, a moment of quiet, the Goblin King with the boss song, the victory music. As loud as the game plays it at its default volume. Hero health is held up and the enemies are worn down evenly for the film. The sound is put together from what the game asked its speaker to play.

User, with three songs of their own: "เพลงหน้าหลัก ครอบคลุมพวกหน้ารอบบี้ และด่านหอคอยเวฟมอนธรรมดาและเวฟบอส เอาแค่ชั้น 1-10 ก่อนนะ เป็นเพลงคลอๆ ในด่าน", then "เปิดเป็น loop ไปนะ".

| Song | Where | Length | Alone, at the usual volume | File |
| --- | --- | --- | --- | --- |
| `lobby` | every page from `/welcome` on, except the title page and the test rooms; also while a team is placed | 1:46.7 | −30 LUFS | 1.3 MB |
| `tower` | tower floors 1–10, both difficulties, from the loading screen on | 1:46.7 | −34 LUFS | 1.25 MB |
| `boss` | the last wave of floors 7 and 10 | 1:48 | −32.6 LUFS | 1.1 MB |

A fight is about −28 LUFS, so the music lies 5 to 6 LU under it. It was −26 when the film was made: afterwards the user asked for the fight sounds to be a little quieter (30 December), a quarter lower than in the film. MP3 copies (1.7 MB) are only for browsers that cannot play Opus.

## Who decides what plays

- `MusicService` gives every page the lobby once its loading screen opens; the song of the title page or of the fight goes with that screen. From page to page it does not start again.
- `BattleComponent.score(wave)` asks for the song of a wave (`waveSong()`), and names the next different one so that it is loaded before it is needed. When the wave before a boss is cleared the tower song fades, his song begins with its opening when he walks in. The last blow ends the music, 2.4 s later the victory music starts with its screen. After a defeat it stays quiet until the page is left.
- Lobby and tower go on where they were when they come back, so the first minute is not the only one ever heard. The boss starts from the top.
- Sound off, volume 0, a hidden tab or an upright phone let it rest.

## Checks

- The loop: every file has a quarter of a second of the song before its start and after its end, the loop is cut inside. Played across the loop point in Chromium and compared with the user's files put end to start: the 20 ms around the seam differ no more than any other place in the songs, WebM and MP3.
- Title, naming, home, heroes, summon, team, tower, dungeons, test room, island and account in one visit: one lobby song without a new start, silent in the test room, off and on with the switch in `/account`.
- Real fights, recorded: floors 3 (×4, DOM), 7 (×1, Pixi, with the pause menu), 10 Normal and Nightmare (×4), 12 and Training I (no music). Songs change at the moments above, no page errors, no lost files.
- `music.service.spec.ts`, `battle-music.spec.ts`, `core/data/music.spec.ts`; 1,643 tests, both typechecks, production build 939.5 kB initial.
- Not heard on a real phone.
