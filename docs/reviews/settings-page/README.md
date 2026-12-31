# Settings page, simple and complete

31 December 2026, Claude. Branch `feature/claude-settings-page` from `origin/master` at `91888647`.

The user first asked for several designs of a new settings page ("ขอครบๆ กราฟฟิค เสียง อะไรต่างๆ"), saw four drafts, and answered with a picture of a plain settings screen: "ขอแบบนี้ง่ายๆ แต่สวยและครบถ้วน". So: icons down the left side, sections marked with a four-pointed star, one thin row per setting with the choices as equal buttons on the right, the chosen one light. Colours, star and ring are those of the game (`shared/_gilded.scss`).

| | |
|---|---|
| Computer, all six categories | ![computer](computer.webp) |
| Phone, 844 × 390 | ![phone](phone.webp) |
| Windows: profile, moving a save | ![windows](windows.webp) |
| The page before | ![before](before.webp) |

## What can be set, and what it does

| Category | Setting | In the game |
|---|---|---|
| Sound | on / off, overall volume | as before |
| | music, fights, buttons and windows | a level each under the volume; 100 = as loud as before |
| | song of the title page | the same choice as the speaker button there |
| | music goes on behind another app | off as before |
| | listen | button, window, level up, summon, victory |
| Picture | quality: automatic, saving, balanced, best | sharpness of fights, summon book, sky island and title page. Automatic is what the game did so far |
| | pictures per second: 30, 60, as many as the screen shows | the same scenes |
| | whole screen | hidden where the browser cannot do it (iPhone) |
| | clouds and light over the island | the same choice as the button on the island |
| | sparks in the menus | all drifting sparks of the menus |
| Device | screen stays on | asks the browser for it, again after every return to the game |
| | vibration | Android phones only: Ultimates and heavy blows |
| | red dots | all together, and mail, news, missions, island, heroes, guild |
| Fight | speed and automatic Ultimates at the start of a stage | the buttons in the fight still work, and only for that fight |
| | hero picture before an Ultimate | every time, once per hero and fight, never (then the fight does not stop for it) |
| | damage numbers | all, critical hits only, none; words like "immune" always show |
| | shake and zoom | heavy blows still stop for a moment |
| | summon scene | whole, or straight to the cards |
| | keys | list, on computers |
| Account | island name, portrait and frame, code or file of the save, import, undo | as before, in windows |
| System | drawing of fights: graphics card or reserve | for devices where the fight does not show |
| | reset | asks once more; the save is not touched |
| | test rooms, art catalogue (GM) | links |

Nothing changes for a player who does not touch the page: every default is the game as it was.

## How it works

- `core/settings.ts` holds the choices of this device (`eldervane-settings` in the browser, not in the save): `settings()`, `setSettings()`, `resetSettings()`. Whatever is stored, `readSettings` returns a complete valid set.
- `shared/frame-due.ts`: the loops of fights, board, island, title page and summon book ask `frameDue(now)` with the time of its animation frame. All loops of one frame get the same answer, so a fight and its board are never drawn apart. `FramePace` knows the limit and does not take it for a slow device.
- `qualityStep(auto, last)` turns the chosen quality into the step of a scene.
- `SoundService.output(part)` with `music`, `fight` or `ui`. A new sound belongs to one of them.
- `core/services/device.service.ts`: screen awake, whole screen, sparks.
- `pages/settings`: `sections()` lists all rows as data; a new setting is one more entry. `/settings` opens on sound, `/account` (the profile) on the account.
- Background: `python3 tools/ui/settings_dusk.py` (36 kB, blurred once, no filter on the page).

## Checked

Both typechecks, 1,673 Karma tests, production build (942.5 kB initial). In the running game: every switch by hand or script.

- Fights on floor 3 with automatic Ultimates: default 3 hero pictures, all numbers, shakes; with pictures, numbers and shaking off 0, 0 and 0, and a smaller drawing (930 instead of 1002 pixels wide); ×4 with "critical only" showed no ordinary number.
- Home: 3 red dots and 12 sparks, none of either when switched off; the screen lock is asked for.
- Whole screen on and off, code copied, wrong code refused, save imported and undone, back to the page the player came from; computer and phone size. The welcome page, which shares the import, looks as before.
- The clock of a fight runs the same with a limit of 30.

Not tried on a real phone: vibration, screen staying on, and how much battery 30 pictures per second save. Measured without a graphics card.
