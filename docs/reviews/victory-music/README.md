# Victory music, three drafts — Claude, 2026-12-29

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
