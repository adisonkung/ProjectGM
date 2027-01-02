# Current Development State
## The arena and the chat — Claude, 2027-01-02

Branch `wip/claude-arena-chat` from `origin/master` at `1e5c247b`. [Pictures, what a player and the admin see, checks](reviews/online-accounts/README.md#the-arena-and-the-chat), [backend](../server/README.md). The user saw the pictures and asked for the merge to `master` and the deployment on 2 January. Pending a check on a real phone.

User: "เริ่มอารีนาและแชต" (step 4, the last one of the plan made with the accounts). After seeing it: "แก้แชต", "ตำแหน่งและขนาด, หน้าตา, เพิ่มห้องหรือแชตส่วนตัว" (done on the same branch).

- **Arena = the saved team of another player, which defends itself.** No fight of two players at the same moment. `/arena` (`pages/arena`, `ArenaService`), the fight is `/battle?arena=1` against `ArenaService.bout`. Server: `server/src/arena.ts`, tables `arena` and `arena_fights` (step 6 in `db.ts`).
- **A fight counts as lost from its beginning** and is turned into a win by its end. Whoever closes the page, goes back or gives up has lost. The server refuses wins nobody could have (`quickestFall`), it does not see how the fight went.
- **Hero teams on the other side:** `BattleConfig.rivals`, `BattleUnit.rival`. Ask `playsHero(u)` for "behaves like a hero" and `isPlayerUnit(u)` for "belongs to the player" (`stage/party.ts`), never the side alone. Rivals have red rings (`unitLook`), their Ultimates come in from the right (`.ult-cutin.rival`).
- **Rules of a duel are data** (`StageModeRules.duel`, `core/data/arena.ts`): health × 3, 30 % gauge at the start, from 45 s on `arena_fever` every 8 s, at most 150 s. Without them a fight lasted 16 s and nobody reached an Ultimate. `npm run arena-sim` measures it. No Blade Trace there, and `fullUltAtStart` does not count.
- **Keepers** (`guard-<seed>-<points>`, `guardOf` in `core/rules/arena.ts`) fill the list while there are few players. Their ID says everything about them, nothing is stored.
- **Who defends:** `GameState.arenaTeam` (action `team.arena`), or else the team of now. `api.ts` writes it into `arena.team` after every action that changed it.
- **Placeholder numbers** in `core/data/arena.ts`: opens at floor 3, 10 fights a day, tiers and their weekly letters, gold. On Monday 00:00 (Thailand) the letters go out and all points move half way back to 1,000, at the first request of the week.
- **Chat** (`server/src/chat.ts`, `ChatService`, `pages/chat`): a small window at the lower left of every page, not in fights, and a strip with the last line on the home page (`chat-strip`). Rooms `world`, `guild`, `recruit` (the card of the speaker's guild below the line) and `@<player>` = two alone, kept as `p:<id>|<id>`; `chat_talks` knows the last line of each talk and up to where it was read, so the signs in `/api/me` are lookups and never a walk through the lines. `chatService.talkTo(player)` opens the chat with somebody from any page that has the shared header. Open pages ask every 2.5 to 7 s, closed ones hear of new lines through `/api/me` (`chat`). That runs on any machine; only `ChatService.look` and `chat.ts` would change for something faster. Blocking (`chat_blocks`) counts on every device and both ways. Players report a line, the admin deletes lines and keeps players quiet (`/admin`, tab แชต), and sees a private line only when it was reported.
- **A window that the header opens calls `onTop()`** (`shared/on-top.ts`) in its constructor: it moves to the end of `<body>`. Before, letters and news opened behind the tower and the missions page.
- `cloud.talk(…, true)` = has nothing to do with the save: nothing is sent up before and nothing fetched after.
- **New art from code:** battle map `backgrounds/arena.webp` (`tools/backgrounds/arena.py`) and page background (`tools/ui/arena_ground.py`), both from the painting of the arena card; chat sign (`tools/ui/chat_glyph.py`, Blender).
- No combat values, timings, sounds or approved pictures of other fights changed. Typechecks, 1,796 Karma tests, 55 backend tests (18 of them also on Cloudflare's runtime) and the production build (942.6 kB initial) pass; played through with several players at two sizes against a local Cloudflare.

## Letters, notices, guilds and the ranking are real — Claude, 2027-01-02

Branch `wip/claude-online-community` from `origin/master` at `4a7e8c00`. [Pictures, what a player and the admin see, checks](reviews/online-accounts/README.md#letters-notices-guilds-and-the-ranking), [backend](../server/README.md). The user saw the pictures and asked for the merge to `master` and the deployment on 2 January. Pending a check on a real phone.

User: "ได้แล้ว เริ่มขั้นต่อไป" (step 3 of the plan: mail, announcements, guild and ranking with real data; arena and chat come after it).

- **Letters and notices:** some come with the game (`core/data/mail.ts`, `announcements.ts`), all others are written on `/admin` and kept by the server (`server/src/post.ts`, table `post`). Both lists together: `allLetters(box)` / `allNotices(box)` (`core/data/post.ts`). The mail actions get the box as `Moment.post`, on the page from `SaveService.post`. The save still keeps only ids. The invented examples (emergency stop, compensations) are gone from the game and live on in `src/testing/sample-post.ts`.
- **What others do reaches an open page within 15 s:** `/api/me` carries `post` (a number that grows with every letter and notice) and `asks` (requests this player may answer). A table of others that an open page must notice needs a sign there, or a new `rev` on the save (`fetchAgain` in `guild.ts`).
- **Guilds** (`server/src/guild.ts`, rules for both sides in `core/rules/guild.ts`): who belongs where stands in tables only. `GameState.guild` is put there by the server whenever a save is read (`follow` in `api.ts`), never write it in an action. Everything of a guild goes through `GuildService.tell()` → `POST /api/guild`; only the daily check-in is an action, and what it gives the guild the server adds when it arrives. `GameState.guildDay` holds the last check-in outside the guild: one a day, whichever guild.
- **Ranking** (`/ranking`, `pages/ranking`): table `standings` beside the saves (name, look, floors, power), written in `act` when one of them changed. Lists of players read this table, never the saves. Tower = floors of Normal and Nightmare together, a tie goes to whoever was there first.
- **Others see the name of the island**, never the one the admin wrote down.
- `CloudService.talk()` is the way for everything between players: it sends up first what is waiting, and looks at the save afterwards. `FaceComponent` (`shared/face.component.ts`) shows another player's portrait.
- Placeholder numbers in `core/data/guild.ts`: a check-in = 20 coins and 100 guild EXP, level n takes n × 2,000, 20 seats and 2 more per level up to 30. Donation, shop and boss stay "เร็ว ๆ นี้", coins buy nothing yet. Without accounts there is no guild and no ranking.
- The ranking took the menu tile of the achievements, which never existed.
- Sample guilds that were tried before disappear from a save with its first look at the new server.
- No combat values, timings, sounds or approved pictures changed. Typechecks, 1,754 Karma tests, 37 backend tests (18 of them also on Cloudflare's runtime) and the production build (941.6 kB initial) pass; played through with several players at two sizes against a local Cloudflare. Not tried on a real phone.

## The server decides: luck, rewards, prices, the clock — Claude, 2027-01-02

Branch `wip/claude-server-rules` from `origin/master` at `d311c21f`. [What a player notices, pictures, checks](reviews/online-accounts/README.md#the-server-decides), [backend](../server/README.md). The user asked for the merge to `master` and the deployment on 2 January. The user confirmed it on the live site, https://eldervane.skyisle.workers.dev, on 2 January. Pending a check on a real phone.

User: "เริ่มขั้นต่อไป" (the step announced with the accounts: nobody can write themselves heroes or gold any more).

- **Every change of a save is an action** (`core/actions`): a name, a reader for its arguments and one pure function `run(state, args, {now, luck})`. The page runs it to show the result at once, the server runs the same one on the save it keeps, and its answer counts. **A new feature that changes the save needs an action**; `save.update` is for specs only. Never `Date.now()` or `Math.random()` in rules and actions, never a price or an amount from the arguments. Mission counts belong inside the action (`count`).
- **Two ways on a page:** `save.do(action, args)` at once, for everything without luck; `await save.ask(action, args)` for luck and fights. `null` = no answer, so an asked action never answers null for "done". While somebody waits `CloudWaitComponent` lies over everything; `{quiet}` = the game goes on, `{patience}` = taken back after that time.
- **`save.now()` is the time of the game** (the server's clock), and its day turns at midnight in Thailand (`core/rules/clock.ts`). Specs pin `save.clock`, dates in specs: `gameTime()` (`src/testing`).
- **Way:** `POST /api/act {tag, list}` → outcomes and the whole save. The same `tag` is answered again, not done again (table step 4, `saves.answers`). What is still on its way lies on top of every answer (`SaveService.queue`, `adopt`); `share()` keeps unchanged parts, so only real changes are drawn. `PUT /api/save` and the window for two saves are gone, two windows of one browser go together.
- **Fights:** `progression.begin(id)` while the loading screen runs, `progression.end(id, …)` with the last blow (`towerFight`, `farmFight`, `raidFight`). The server pays every beginning once, to the team that began, and refuses a win faster than `quickestWin()` (`core/rules/fight-time.ts`) or longer than the time that passed. It cannot see how a fight went: fighting it again is too much work for the free plan. **If damage ever grows a lot, measure `MOST_DAMAGE` again.**
- **The switches in `dev-flags.ts` count on the server too** (free summons, bag filler, full gauges, GM). Off before strangers play.
- `npm run server:build` makes one file for a VPS, `server:test` and `server` bundle first (`esbuild`, now named in `package.json`).
- No combat values, timings, sounds or approved pictures changed. Typechecks, 1,739 Karma tests, 28 backend tests (also on Cloudflare's runtime) and the production build (941.6 kB initial) pass; played through at two sizes with broken and slow lines, real fights, a second device, a wrong clock and typed lies. Not tried on a real phone.

## Title page: sign in first, then into the game — Claude, 2027-01-02

Branch `wip/claude-title-login-first` from `origin/master` at `4dbbbacf`. [Pictures and checks](reviews/online-accounts/README.md#the-title-page-asks-once). The user saw the pictures and asked for the merge to `master` and the deployment on 2 January. Pending a check on a real phone.

User: "อยากให้ตอนเข้าเกมมาตอนแลก ถ้ายังไม่ได้ log in ให้ขึ้น pop up หรือข้อความเข้าสู่ระบบ แต่ถ้าเคย login ไวแล้ว หรือ หลังจาก login ค่อยขึ้นเข้าสู่เกม".

- **Nobody signed in:** the sign-in opens by itself when the name of the game stands, no words behind it. Closed, the page says "แตะเพื่อเข้าสู่ระบบ".
- **Signed in, also just now:** "แตะเพื่อเข้าสู่เกม", and the game waits for that tap. Nothing starts by itself after a sign-in any more.
- `TitleComponent.prompt()` decides the words (`PROMPTS` in `title-scene.ts`, painted by `say()`); null while the server has not answered or a window asks. A new step before the game belongs there.
- Phones: the sign-in stands under the name of the game, only steps with a field stand at the top (`.typing`, the keyboard).
- **Signing out** stays in the account category of the settings (user: "ให้อยู่ในบัญชีเหมือนเดิม", after seeing it at the top of every category). New: it asks first (`dialog 'leave'`).
- No combat values, timings, sounds or approved pictures changed. Typechecks, 1,730 Karma tests and the production build (940.8 kB initial) pass; played through at two sizes against a local Cloudflare with a stand-in for Google's page. Not tried on a real phone.

## Sign in with Google, the invite code once — Claude, 2027-01-02

Branch `wip/claude-google-login`, on top of `wip/claude-server-only-save`. [What a player sees, pictures, checks](reviews/online-accounts/README.md#sign-in-with-google), [steps at Google](../server/README.md#sign-in-with-google). The user asked for the merge to `master` and the deployment on 2 January; their client ID stands in `wrangler.jsonc`. The user signed in with Google itself on the live site on 2 January. Pending a check on a real phone.

User: "ทำเป็น login google และใส่รหัสเชิญได้ไหม แค่รอบแรกรอบหลังก็ login google ปกติสำหรับคนมีโค๊ด ไม่ต้องมา login ด้วย code ตลอด".

- **`GOOGLE_CLIENT_ID` in `wrangler.jsonc` switches it on** (no secret, no second key; empty = only codes). With it `/api/me` names it (`google`) and the login panel shows the button first; the code alone stays as the second way in.
- **Way there and back:** the whole page goes to Google and returns with a signed note behind the `#` (`core/rules/google.ts`, `GoogleService`). No script of Google in our page, no small window (not supported on an iPhone). The note waits in `sessionStorage` until somebody is signed in, so a reload while looking for the code loses nothing.
- **Server:** `server/src/google.ts` checks signature, sender, game, time and a nonce tied to a cookie of this browser. `POST /api/google` gives the nonce, `POST /api/login` takes `{code}`, `{google}` or both. Table step 3: `players.google_hash`, a fingerprint. A new code from the admin unties the account.
- **Chat apps:** Google refuses their browsers; `inAppBrowser()` offers a way out, and invite links carry `openExternalBrowser=1` for LINE.
- **In the middle of a game** (`cloud.trouble() === 'out'`) the panel only offers the code: the page holds what is not saved yet and must not leave.
- No combat values, timings, sounds or pictures changed. Typechecks, 1,728 Karma tests, 22 backend tests and the production build (940.8 kB initial) pass; played through at two sizes against a local Cloudflare with a stand-in for Google's page, and the code read Google's real key list. Not tried on a real phone.

## The save lives on the server only, one device at a time — Claude, 2027-01-02

Branch `wip/claude-server-only-save` from `origin/master` at `4e5092df`. [What a player sees, pictures, checks](reviews/online-accounts/README.md#the-save-on-the-server-only). The user asked for the merge to `master` and the deployment on 2 January, together with the Google sign-in above. Pending a check on a real phone.

User: "ถ้ามีระบบ login แล้ว เอาระบบเซฟลงเครื่องออกที", then "เคลียเซฟเก่าๆหมดได้เลยเพราะตอนนี้เราจะเปลี่ยนมาใช้ ระบบ login แทนแล้ว", then "ถ้า login เล่นเครื่องแรก และอีกเครื่อง login ซ้อน ให้เครื่องแรกมีแจ้งเตือนมีการ login ซ้อนและกลับไปหน้า login ใหม่".

- **Nothing of a save on a device:** `SaveService` holds the state in memory. `CloudService` fetches it before the first page opens (a start needs the server) and sends it up 1.5 s after a change, at the latest every 6 s, and when the page is hidden or closed.
- **A server with accounts clears old device saves** at the first start, they are not taken over. From then on this browser never plays without an account, also when a wrong answer says so (`eldervane-online`).
- **The device is used only where nobody can sign in** (`ng serve`, previews of branches, no first invite): `SaveService.here`. The scripts in `tools/dev` that seed `projectgm-save-v1` work there as before.
- **Gone:** transfer code, save file, import, undo of an import (`ST1Z.`, `SaveImportComponent`, `importState`, `restoreBackup`), in the settings and on the naming page. The envelope the server stores is unchanged (`format 1`).
- **No line in the middle of a game:** the player goes on, `CloudNoticeComponent` says after 3 s that nothing is saved, the browser asks before the page closes.
- **One device at a time:** a sign-in marks the other sessions of the player (`sessions.taken_by`, `taken_at`, step 2 in `server/src/db.ts`, runs by itself). The other device asks every 15 s (`LOOK`) and hears it at its next save; `cloud.thrown` opens `CloudTakenComponent`, the game goes to the title page at once and the code is asked for. What was not saved there is dropped. A new code from the admin is something else: that player goes on after typing it.
- **Two windows of one browser** share the sign-in and go together (see the section on top).
- No combat values, timings, sounds or pictures changed. Both typechecks, 1,713 Karma tests, 16 backend tests (also on Cloudflare's runtime) and the production build (939.2 kB initial) pass; played through on two devices against a local Cloudflare, with a real win and the page closed right after it, and a phone signing in while the computer was in a fight. Not tried on a real phone.

## Accounts and saves on a server — Claude, 2027-01-02

Branch `wip/claude-login-cloud-save` from `origin/master` at `38d2bb26`. [What a player sees, pictures, checks](reviews/online-accounts/README.md), [backend, Cloudflare and VPS steps](../server/README.md). Merged to `master` and deployed on 2 January, together with the lighter pages below. Pending a check on a real phone. The user made the database at Cloudflare on 2 January, its id stands in `wrangler.jsonc`; `ADMIN_KEY` is set and `/admin` opens on the real site. Previews of branches have no database on purpose.

User: "เริ่มทำล็อกอินและเซฟเลย เผื่อย้าย VPS ไว้ด้วย" (invite codes, one per person; free plan, 5 to 10 testers).

- **Nothing changes before the switch:** without a database or without a first invite `/api/me` says `online: false` and the game plays from the device, as before. The same with `ng serve`.
- **Backend** in `server/`: `api.ts` knows neither Cloudflare nor Node, `worker.ts` and `node.ts` are its two doors. Plain SQLite; a change of the tables is a new step in `db.ts`. `npm run server:test`.
- **Game:** `CloudService` (`core/services/cloud.service.ts`). Everything reads and writes `SaveService`; this service carries up what the player does after a quiet moment. Where the save is kept: section above.
- **A new page** is behind the sign-in by its place in `GAME_ROUTES`. `/admin` (invites) is outside, its key is the Worker secret `ADMIN_KEY`.
- **The server checks what was earned** since `wip/claude-server-rules` (section on top).
- No combat values, timings, sounds or pictures changed. Typechecks, 1,700 Karma tests, 15 backend tests (also on Cloudflare's runtime) and the production build (950.5 kB initial) pass; two devices played through in a real browser. Not tried on the real Cloudflare account or a real phone. Merged with the lighter pages: 1,709 Karma tests, 15 backend tests, 951.1 kB initial, every page at two sizes and two signed-in devices without an error.

## Pages and windows lighter — Claude, 2027-01-01

Branch `perf/pages-lighter` from `origin/master` at `38d2bb26`. [Causes, numbers, old and new pictures](reviews/pages-lighter/README.md). The user asked for the merge to `master` and the deployment on 2 January. Pending a check on a real phone.

User: "ฝาก Optimize ทั้งเกมทีพวกหน้าต่างๆ เมนูต่างๆ ให้ลื่นๆ สมูทๆ ไม่หนักเกินไปอันไหนลดได้ฝากลดที".

- **Styles of pages and windows stay in the document** once they were needed (`REMOVE_STYLES_ON_COMPONENT_DESTROY: false` in `app.config.ts`). So a style sheet with `ViewEncapsulation.None`, `::ng-deep` or `:host-context` must start at a selector of its own page, or it reaches the others for good.
- **`@font-face` only in `shared/_adventure-fonts.scss`.** In the style of a page or window it makes the browser lay the whole page out again when that one opens. Names: 'Eldervane Summon Serif', 'Eldervane Summon Sans', 'Trirong', 'Barlow Condensed Combat'.
- **The 3D summon room is built once** and kept for two minutes (`SummonRoom`, `pages/gacha/summon-book/summon-room.ts`): back on the summon page in about half a second instead of 5 to 8.
- **New paintings and films:** add them to `SCENES` / `FILMS` in `tools/ui/small_art.py` and ask `sceneArt()` / `filmArt()` (`small-art.ts`) for the address, in a style sheet `@media (pointer: coarse)`. `coverFrontHd.webp` of the summon book has no light copy on purpose.
- **Heroes on the island** play small films (`public/small/isle`, `isle-sprites.generated.ts`) instead of their battle sheets (29 to 104 MB unpacked each). `npm run sprites:isle` after a hero's sheet or his idle / walk row changed; `sprites:optimize` runs it too. They walk by CSS transition: `IslandComponent` tells the page only when one starts, stops, turns or speaks.
- No combat values, timings, sounds or approved pictures changed. Both typechecks, 1,682 Karma tests and the production build (943.06 kB initial) pass; every page and window compared with the old version at two sizes, real summons and a fight to the end. Measured without a graphics card, not tried on a real phone.

## Settings page, simple and complete — Claude, 2026-12-31

Branch `feature/claude-settings-page` from `origin/master` at `91888647`. [Pictures, what every setting does, checks](reviews/settings-page/README.md). The user saw the pictures and asked for the merge to `master` and the deployment on 31 December. Pending a check on a real phone.

User, after four drafts, with a picture of a plain settings screen: "ขอแบบนี้ง่ายๆ แต่สวยและครบถ้วน". Icon rail, sections with the four-pointed star, one thin row per setting, equal buttons on the right.

- **Page:** `pages/settings` (was `pages/account`). `/settings` opens on sound, `/account` on the account. Its rows are data in `sections()`: a new setting is one more entry there. It draws its own header; sizes hang on `--k`, larger on phones.
- **Choices of this device:** `core/settings.ts` (`settings()`, `setSettings()`, `qualityStep()`, `dotOn()`, `buzz()`), not in the save. Defaults = the game as it was. Sound keeps its own store, now with levels for `music`, `fight` and `ui`: `SoundService.output(part)`.
- **A new animation loop must ask `frameDue(now)`** (`shared/frame-due.ts`) with the time its frame got, or the limit of pictures per second does not reach it. `FramePace` knows the limit.
- **A new red dot must ask `dotOn(kind)`**, a new drifting spark in a menu belongs in the `html.no-embers` rule in `styles.scss`.
- Cut-in, numbers, shake, start speed, automatic Ultimates and the short summon are read by the battle page, `impact-feel.ts` and `summon-book.component.ts`. No combat values, timings or sounds changed.
- Both typechecks, 1,673 Karma tests and the production build (942.5 kB initial) pass; every switch tried in the running game. Vibration and the screen lock not tried on a real phone.

## Smoother and faster on phones — Claude, 2026-12-30

Branch `fix/mobile-smoothness` from `origin/master` at `0efd5a3d`. [Causes, numbers, old and new pictures](reviews/mobile-smoothness/README.md). The user asked for the merge to `master` on 31 December. Pending a check on a real phone.

User: "ฝากไล่ optimize เพิ่มหน่อย อันไหนปรับได้ฝากหน่อย ตอนนี mobile ยังมีกระตุกนิดๆ ภาพโหลดไม่ทันบ้าง".

- **Error fixed that is in `master`:** the first fight of a player on a mobile line (60 to 68 MB) ended with "เตรียมสนามยังไม่สำเร็จ", because each file had fifteen seconds. `preloadBattle` now gives a file up only when nothing arrived for that long, and asks again for what was missed.
- **Phone copies:** `phone()` / `touchDevice()` in `shared/touch-device.ts`. `spriteUrl()` gives a phone the strip from `sprites/opt/phone` (same grid, 62.5 %, written by `npm run sprites:optimize`), `cardFace` / `keyArt` / `cutinArt` in `small-art.ts` the small pictures (`tools/ui/small_art.py`). Whoever cuts frames out of a strip takes the frame size from the picture, not from `FX` (`scaleBox`). First fight 67.6 → 32.4 MB.
- **Pictures before they are needed:** `NextArt.soon(urls)` (`loading/next-art.service.ts`) fetches quietly after the page has opened and stops when another page is opened. Used for the strip of the hero page, dungeon tabs, tower floors, and `fightAhead(team, stage)` on the tower, dungeon and Regulus pages. A page that swaps a big picture in place should use it.
- **Never animate `filter`, `box-shadow`, `background-position`, `stroke-dashoffset` or a transform on an `<svg>`** (put the svg into a box and turn the box): the whole page is drawn again in every frame. `shared/_breathe.scss`: `light()` for a breathing glow, `chip()` for a running sheen.
- Six stars: a row of `HeroStars` shimmers as one; `[rich]` (hero detail on computers) keeps the light per star. No `backdrop-filter` on touch devices (`styles.scss`).
- Island and title page lower their resolution when frames stay slow (`FramePace`). `BattleComponent.snapshot()` writes its fields out: no `...` there, it runs twenty times a second for every unit.
- No combat values, timings or sounds changed. Both typechecks, 1,655 Karma tests and the production build (940.3 kB initial) pass; real fights in Pixi and without WebGL, Regulus, a summon and all pages compared with the old version. Measured without a graphics card, not tried on a real phone.

## Background music: lobby, tower, boss — Claude, 2026-12-30

Branch `wip/claude-background-music`, on top of `wip/claude-victory-music`; the user asked for both to be merged to `master` and deployed on 30 December. [Film, how it works, checks](reviews/background-music/README.md). Pending the user's ear on a real device.

User, with three songs of their own: "เพลงหน้าหลัก ครอบคลุมพวกหน้ารอบบี้ และด่านหอคอยเวฟมอนธรรมดาและเวฟบอส เอาแค่ชั้น 1-10 ก่อนนะ เป็นเพลงคลอๆ ในด่าน", then "เปิดเป็น loop ไปนะ".

- **`MusicService`** (`core/services/music.service.ts`): one song at a time, looped without a seam. Every page has `lobby` from the moment it opens and goes on through page changes; a new page needs nothing. Exceptions: the title page (its own song), `/lab`, `/sprite-lab`, `/echo-lab` (silent) and `/battle`, which says itself what it wants (`BattleComponent.score`). It rests while the tab is hidden, the phone is upright or sound is off, and goes on from there.
- **Fights:** `waveSong()` in `core/data/music.ts`: `tower` from the loading screen on, `boss` in waves with a BOSS or FINAL_BOSS (floor 7 Goblin King, floor 10 Elder Treant; the Alpha Wolf of floor 3 is an ELITE and keeps `tower`), both difficulties. The tower song fades when the wave before the boss is cleared, the boss song starts with its opening when he walks in. Everything fades with the last blow, so the victory music stands alone; the lobby returns with the next page. More floors: `TOWER_SONG_FLOORS`. Floors 11–20, dungeons and Regulus have no music yet.
- **Source of truth:** `assets/audio/music` (the user's files, two WAV stored as FLAC), `python3 tools/audio/music.py` writes `public/music` and `music.generated.ts`. `LOUD` there is the loudness of each song; at the usual volume lobby −30, tower −34, boss −32.6 LUFS, a fight about −28.
- **Fights a little quieter** (user: "เบาเสียงต่อสู้ตั้งตนลงอีกนิด"): `AFTER` in `fight-sound.ts` .4 → .3 and `SOLAR_MIX` in `sound.service.ts` by the same quarter; change both together. Recorded fights went from −26.4 to −28.4 LUFS, a boss wave from −24.6 to −26.6. Music, victory music and menu sounds are unchanged.
- **Memory:** decoded at 32 kHz (`SoundService.decode(…, rate)`, nothing in the songs is above 16 kHz): 27 MB per song instead of 41, only the playing and the announced one are kept.
- No combat values, timings or pictures changed. Both typechecks, 1,643 Karma tests and the production build (939.5 kB initial) pass; walked through the pages and real fights on floors 3, 7, 10 (both difficulties), 12 and in Training I. Not heard on a real phone.

## Music of the victory screen — Claude, 2026-12-29

Branch `wip/claude-victory-music` from `origin/master` at `05a42977` (which contains all fight sounds and the title song, deployed). [Three rounds of drafts, film of the real game, checks](reviews/victory-music/README.md). Merged with the background music above. Pending the user's ear on a real device.

User: "ลองทำเสียงตอนชนะหรือตอน stage clear ทีผมขออารม epic7 เลย", a clip as reference, then "ใช้แบบ 3 ให้ดนตรีขึ้นตอน หน้าชัยชนะขึ้น ไม่ใช่ตอนมอนตัวสุดท้ายล้ม".

- **When:** `BattleComponent.finish()`, together with the victory screen of tower, dungeons and Regulus; loaded 2.4 s earlier in `finishSoon()`. Next floor, again or leaving fades it (`cheer`). Silent after a defeat and in `/lab`.
- **What:** `victory` in `sound.service.ts` (`MIX` .6 = about 3 LU over a boss wave). Five seconds, no loop. Master `assets/audio/victory/stage-clear.flac`, export `python3 tools/audio/stage_clear/export.py`.
- **Written, not generated:** the notes are in `tools/audio/stage_clear/pieces.py` (piece 3), played with the public domain recordings of VSCO 2 CE (clone `sgossner/vsco-2-ce`, not in the repository). A new short tune for the game can be made the same way without ElevenLabs, whose credits of the month are used up.
- `data-sfx="own"` on a dialog = it opens with its own sound, so the usual opening sound stays away and its buttons still tap.
- **Lin Xue's basic attack** (user: "มันเป็นเสียงน้ำและแปลกๆ ขอเป็นอารม วิ้งเบาๆ หรือ ฟริ้งเบาๆ", then about small glass bells: "แหลมไปขอให้ดูเบา และนุ่มนวลกว่านี้หน่อยมันกระดิ่ง"): a soft glow in G that swells and fades, nothing in it is struck. `lx-glow` when the lotus leaves, `lx-bloom` where it lands, drawn by code in `tools/audio/heroes/lotus_glow.py`; `lx-breath` (more air, quieter) is the unused alternative. No bells and no water for this attack. [Bells, new, alternative](reviews/hero-sounds/linxue-basic.mp4).
- No combat values, timings or pictures changed. Both typechecks, 1,632 Karma tests and the production build (936.8 kB initial) pass; real wins and a defeat recorded. Not heard on a real phone.

## Sounds of Regulus and the artifacts — Claude, 2026-12-29

Branch `wip/claude-regulus-artifact-sounds`, on top of the unmerged `wip/claude-dungeon-monster-sounds`. [Films, how it works, checks](reviews/regulus-artifact-sounds/README.md). In the game on this branch, pending the user's ear on a real device; not merged. With these everything in a fight has a sound.

User: "เรกูลัส กับ อาร์ติแฟก ต่อ". Regulus: basic attack, Royal Lance, Treasury Rain (and its break), Imperial Barrage, awakening, ruby and golden stones, his defeat. All twelve artifacts when they set off.

- **Source of truth:** `tools/audio/monsters/regulus.py` and `tools/audio/relics.py`; after a change run `python3 tools/audio/export.py`. Artifacts are `RELIC_SOUNDS` in `fight-sounds.generated.ts`, key `<kind>-relic`; masters in `assets/audio/relics`.
- **New in the events of the engine, no rule changed:** `artifact.src` (who wears it), `barrageImpact.skill` / `.index`, `stoneBroken` (`core` = a golden one), `death.part` (one of a pair, he fights on: no fall is heard and nothing is cut).
- **Things that come down piece by piece hang on the event, not on the clock:** `ActionSounds.strike` plays `hits[n]` of the cast when weapon n lands, so a barrage that is cut short falls silent. At ×4 some are left out, never the last.
- If the drawing of an artifact (`tools/sprites/hd/relics.py`) or a cast time of Regulus changes, its cues must move too.
- No combat values, timings or pictures changed. Both typechecks, 1,628 Karma tests and the production build (936.7 kB initial) pass; real fights against all three difficulties and on floors 14 and 15, Pixi and DOM, all twelve artifacts heard (`RAID=… RELICS=1 tools/dev/fight-sounds-battle.cjs`), about −26 LUFS like the others. Not heard on a real phone.

## Sounds of the daily dungeons — Claude, 2026-12-29

Branch `wip/claude-dungeon-monster-sounds`, on top of the unmerged `wip/claude-tower-monster-sounds`. [Films, how it works, checks](reviews/dungeon-monster-sounds/README.md). In the game on this branch, pending the user's ear on a real device; not merged.

User: "เสียงมอนดันเจี้ยนรายวันต่อ". Training Ground, Equipment Hunt, Aegis Sentinel and Jadecrest Guardian: attacks, skills, falls, the broken lance. Solar Oculus keeps his own sounds of 13 December and gets a fall. The Skill Trial is fought against the team's Echoes and needs nothing.

- **Source of truth:** `tools/audio/monsters/dungeons.py`, written like `tower.py`; after a change run `python3 tools/audio/export.py`. A new place gets its own file with the same names (`MON`, `GAME`, `HITS`, `cues_of`, `rank`, `level`) and a place in `MONSTERS` in `export.py`, and in `PLACES` of `action-sounds.spec.ts`.
- **`sound.service.ts` plays past the limiter of the fight.** Solar Oculus was therefore more than twice as loud as every other boss (peak .43 against .17); `SOLAR_MIX` is now about a third. New fight sounds belong in `MONSTER_SOUNDS`, not there.
- **Bug of the tower sounds fixed:** the tail of a cast came up to three seconds late when the same unit cast again at once (`ActionSounds.advance`: the engine moves the new cast before it announces it, so a smaller `castAt` belongs to the next one).
- No combat values, timings or pictures changed. Both typechecks, 1,620 Karma tests and the production build (936.7 kB initial) pass; real fights in Training III to V, Hunt IV and V and against all three guardians, Pixi and DOM (`FARM=… GUARDIAN=… tools/dev/fight-sounds-battle.cjs`), about −26 LUFS like the tower. Not heard on a real phone.

## Tower monster and boss sounds, title song, everything quieter — Claude, 2026-12-28

Branch `wip/claude-tower-monster-sounds`, on top of the unmerged `wip/claude-hero-sounds`. [How it works, films of real fights, checks](reviews/tower-monster-sounds/README.md). In the game on this branch, pending the user's ear on a real device; not merged.

User: "มอนส์เตอกับบอสต้องเพิ่มเสียงป่ะ", "เอาทีละดัน เริ่มจากหอคอยก่อน", then "ปรับเสียงตั้งต้นให้เบากว่านี้อีกนิดทั้งหมดเลยนะ และเอาทั้งหมดเข้าเกมเลย" and "ฝากเอาเพลงนี้ไปใส่หน้าแรก หน้ารอเข้าเกมให้ด้วย".

- **One export for all fight sounds:** `python3 tools/audio/export.py` after any change of `tools/audio/heroes/cues.py` or `tools/audio/monsters/tower.py`. It writes `public/fight-sfx` and `core/data/fight-sounds.generated.ts` (`HERO_SOUNDS`, `MONSTER_SOUNDS`), never edit those by hand. The next dungeon gets a file like `tower.py` and a place in `MONSTERS` there.
- **Keys of `MONSTER_SOUNDS`:** `<monster>-attack|death`, `<skill>-cast|broken`, `<phase>-phase`. The engine's `castStart` event now carries the skill `id`.
- **A cast's sounds run on the seconds of the cast** (`advance(…, castAt)`), so they follow a slowed caster; `interrupt`, `castCancel`, `broken` and death cut them. Menus and a hero's Ultimate freeze long charges, which go on afterwards. Common monsters: two attacks and two falls at once at most, bosses are always heard.
- **Loudness of the whole game:** `TRIM` (.75) in `sound.service.ts`, behind the player's volume. `AFTER` in `fight-sound.ts` is only the fight.
- **Title page:** `pages/title/title-music.ts` plays the user's song (`assets/audio/title`, export `tools/audio/title_music.py`; `ROLL` and `LENGTH` belong together in both files). First tap where the browser asks for one, on through the loading screen, fades when the first page opens; the choice of the speaker button is kept in `eldervane-title-music`. The preview overture is removed.
- **If a monster clip or a cast time changes, its cues must move too:** `action-sounds.spec.ts` expects every tower monster, skill and phase, and the blow within .04 s.
- No combat values, timings or pictures changed. Both typechecks, 1,614 Karma tests and the production build (936.7 kB initial) pass; real fights on floors 3, 7, 10, 17 and 20 in Pixi and DOM (`tools/dev/fight-sounds-battle.cjs`, `BOSS=1` goes to the boss). Not heard on a real phone.

## Hero sounds in the game — Claude, 2026-12-28

Branch `wip/claude-hero-sounds` from `origin/master` at `5b788e41`. [How it works, checks, all rounds of notes](reviews/hero-sounds/README.md). In the game on this branch, pending the user's ear on a real device; not merged.

User: "สร้างเสียงโจมตีและสกิล ฮีโร่ก่อน", four rounds of notes, then "ใส่เสียงในเกมเลย". The 84 actions of the 21 heroes sound in tower, dungeons, Regulus, the Skill Trial (Echoes lower and quieter) and in the sprite lab. Volume and on/off are the existing ones in `/account`.

- **Source of truth:** `tools/audio/heroes/cues.py` (which sound, when, how loud, tone). After any change run `python3 tools/audio/export.py`; it writes `public/fight-sfx` and `core/data/fight-sounds.generated.ts`. Never edit those by hand. A cue that belongs to a shot or a teleport strike is listed in `HITS` there.
- **In the game:** `battle/sound/action-sounds.ts` (pure, tested) schedules on the clock of the fight, so sounds wait with it (pause, hit-stop, another hero's Ultimate) and close up at ×2 / ×4 without changing pitch. `fight-sound.ts` plays them through its own level and limiter. A page only calls `hear(event)`, `advance`, `flush`.
- **If the timing of a clip changes, its cues must move too.** `action-sounds.spec.ts` casts every action and expects every sound and every hit.
- A team loads 0.3 to 0.7 MB while the fight loads, decodes it once and frees it when the page closes. A fight never waits for its sounds. Browsers keep a page silent until the first tap.
- **Not loud** (user: "เอาแค่พอได้ยินพอ"): one skill already reaches the limiter, so five heroes at once are barely louder than one. `AFTER` in `fight-sound.ts` is the loudness of the whole fight. Basic attacks are quieter, never more than three at once, and lower at ×2 / ×4. Four victory drafts are put aside in `assets/audio/victory-drafts`.
- ElevenLabs: the key is a network secret of the environment `ProjectGM` (host `api.elevenlabs.io`), never in the repository. Never ask for "bright" sounds, that made everything thin and sharp; ask for "mostly middle frequencies, smooth dark top end". Commercial use needs a paid plan.
- No combat values, timings or pictures changed. Both typechecks, 1,603 Karma tests and the production build (936.7 kB initial) pass; real fights in Pixi and DOM, two to the end, also with a menu open and with sound off (`tools/dev/fight-sounds-battle.cjs`). Not heard on a real phone.

Both performance branches of 28 December (`fix/regulus-performance`, `fix/battle-performance`) are in `master` at `5b788e41` and deployed; the two sections below were written before that.

## Tower and daily dungeons lighter — Claude, 2026-12-28

Branch `fix/battle-performance`, on top of the unmerged `fix/regulus-performance`. [Causes, numbers, pictures](reviews/battle-performance/README.md). Pending review on a real device; not merged.

User: "Optimize ด่านอื่นๆด้วยนะ ทั้งหอคอยและดันเจี้ยนรายวัน".

- **Memory:** the effect strips of a fight were 750–1,240 MB on the graphics card, now 200–340. `CardPress` (`battle/render/card-press.ts`, no Pixi inside) packs them on the card while the fight loads: BC7, else ASTC 4×4, tested with a small picture first; plain pixels remain where that fails and on emulated cards (SwiftShader). After any own WebGL call `PixiUnitLayer.settle()` must run, or Pixi believes in textures that are no longer bound. `Pack.bytes` = what a file really takes.
- **Pixi is created outside Angular's zone.** Its scheduler has a `requestAnimationFrame` of its own; inside the zone it checked the whole page on every frame.
- **Global CSS:** never `+ *` or `~ *` (one such rule restyled the whole battlefield for every damage number that left), and never `:has()` on `.app` or `app-battle` while a fight runs: use a class, or put `:where(:not(.fight))` before it. New classes: `.app.with-bar`, `app-battle.lab-page`, `.lab.map-fills`, `.unit.spent`.
- `render/unit-fade.ts` computes the fades the canvas needs, the DOM keeps its CSS: change both. An Echo's sheet is dyed and outlined once (`echoFrames`).
- **Bug fixed that is in `master` since 24 December (`6ac1d176`):** in the Skill Trial the Echoes were invisible when loading took longer than about a second.
- Page work per frame about a quarter less. Same pictures, timings and damage. Both typechecks, 1,591 Karma tests and the production build (936 kB initial) pass; fought to the end in both formats and without WebGL. Measured without a graphics card, not tried on a real phone.

## The Regulus fight without the lag — Claude, 2026-12-28

Branch `fix/regulus-performance` from `origin/master` at `7971be3a` (which contains the four effect sets of 27 December: monsters, Regulus, basic attacks, artifacts). [Causes, numbers, old and new picture](reviews/regulus-performance/README.md). Pending review on a real device; not merged.

User: "Optimize บอสเรกูลัส ที แลคมาก".

- **Cause:** the raid page forced the DOM renderer (`renderer.set('dom')`, since 15 December) while every other fight draws in Pixi, and his scene painted 500 to 600 shapes per frame on two 2D canvases, about 250 of them fresh curves. The notes below that say he was checked in Pixi are wrong, the page always switched to DOM.
- **Now:** the raid uses the saved renderer. A stage that paints itself implements `ScenePainter` (`battle/render/ink.ts`) and registers with `BoardComponent.setPainter`; it gets two `Ink`s, behind and over the units. `PixiInk` (`pixi-ink.ts`) puts pictures, strip frames, slices and tinted stamps into sprite pools on the battle canvas, `FlatInk` is the 2D canvas for devices without WebGL. **Never build paths or gradients per frame in such a scene: use `stamp()` or bake a `Cut`.** The stones are props among the units (`seal-stone.ts`). The `rg14-*` strips go through `battleSpriteFiles`' list like any other; `regulus-strips.ts` opens them only for the 2D canvases.
- **Every fight:** `sharpest()` never draws more pixels than the screen has (phones show the page scaled down), and `FramePace` (moved to `shared/frame-pace.ts`, also used by the summon book) lowers the resolution when frames stay above 22 ms, not below 78 px per cell (`sharpness()`). Each step is judged by the frames right before and after it.
- Attacks, timings, damage and pictures unchanged. Health bars lie above his effects as in other fights; his effects reach into the side margins.
- Script per frame at phone size with a 4× slower processor: 102–127 → 20–37 ms in the second half, the tower takes 34–39. Pictures in memory about 1,560 → 890 MB. Measured without a graphics card (`tools/dev/battle-perf.cjs`), not a device frame rate. Both typechecks, 1,581 Karma tests and the production build (936 kB initial) pass; fought to the end at two sizes, also with an ultimate, a lost WebGL context and without WebGL. Not tried on a real phone.

## The twelve artifact effects redrawn — Claude, 2026-12-27

Branch `wip/claude-vfx-artifacts`, on top of the unmerged `wip/claude-vfx-basic-attacks`. [Before / after clips, fight pictures, weight and rebuild steps](reviews/vfx-artifacts/README.md). In the game on this branch, pending visual review; not merged.

User: "ต่อเลย", after the basic attacks. What plays when a worn artifact sets off its passive: Dragon Pearl (molten pearl with a mane of fire), Thunder Eye (gold-set eye, three strikes), Night Fang (one sweeping fang), Crimson Thorn (briars, a dark rose), Eternal Aegis (winged shield), Jade Heart (jade peaks, two heartbeats), Jade Lotus (dew that rises and falls back), Dawn Bell (rings twice), Soul Lantern (draws the smoke out of him), Fate Hourglass (clock that runs backwards), Star Core (splinters become a star), Moon Chalice (threads of blood under a red crescent).

New module `relics` and Blender scenes `b_charms` in `tools/sprites/hd/`. `relicFxName(kind)` now gives `rl16-<kind>`; seven of them have a paired layer behind the body, so use `fxLayers(relicFxName(kind))` as the battle page and the sprite lab do. The old `relic-*` strips stay defined but unbound. Triggers, values, cooldowns and the moment of every hit are unchanged. The strips weigh 6.2 MB (old 3.6), a fight loads only the worn ones. Both typechecks, 1,569 Karma tests and the production build (936 kB initial) pass; every layer appears in real fights in Pixi and DOM (`tools/dev/vfx-relics-battle.cjs`; a save that wears an artifact needs `nextItemId` above its id, or it is refused). Not tried on a real phone.

With these every hero, boss, monster and artifact effect of that list has been redrawn.

## Basic attacks of eighteen heroes redrawn — Claude, 2026-12-27

Branch `wip/claude-vfx-basic-attacks`, on top of the unmerged `wip/claude-vfx-regulus-blender`. [Before / after clips, fight pictures, weight and rebuild steps](reviews/vfx-basic-attacks/README.md). In the game on this branch, pending visual review; not merged.

User: "ต่อเลย", after Regulus. Small, over in under half a second, in the colours of each hero's skills. Melee, one stroke on the way of the weapon (`attackFx`): Bai Long (water round the spear), Yue Zheng (flower of flame), Mo Ye (crimson silk, crossed by the short blade, petals), Garrick (rings of a struck bell), Kael (arc that catches fire), Vaelric (black ink, one hair-thin line), Draeven (drops of blood off the sword), Aren (gold and gold dust), Raven (axe into the ground, glowing cracks). Ranged, a flash, a shot and a hit each (`attackFx`, `projectile.attack`, its `hitFx`): Sylas, Mordrienne, Lucien (bead of the rosary, cross of light), Elira (star, sunflower of light), Tang Xun, Lin Xue (lotus bud that opens), Lysa (laurel wreath), Fei, Nyra.

New modules `basicmelee`, `basicshot` in `tools/sprites/hd/`, drawn by code; the small solids are renders of earlier rounds. New FX keys `bl15-*` … `ny15-*`; the old ones stay defined but unbound. The shots of Elira and Mordrienne now leave the staff and the wand (`muzzle`), before they came out of the body. `core/data/basic-attacks.spec.ts` checks every hero: the flash plays across the hit, the shot leaves where the flash is. All 36 strips weigh 2.2 MB. No combat values or timings changed. Both typechecks, 1,569 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM (`tools/dev/vfx-basics-battle.cjs`). Not tried on a real phone.

With these every attack of the 21 heroes has been redrawn. Still open from the same list: the 12 artifact effects.

## Regulus with Blender models — Claude, 2026-12-27

Branch `wip/claude-vfx-regulus-blender`, on top of the unmerged `wip/claude-vfx-regulus-drafts`. [Draft / Blender clips, fight pictures, weight and rebuild steps](reviews/vfx-regulus-blender/README.md). In the game on this branch, pending visual review; not merged.

User: "สร้าง Blender เฉพาะของ regulus". What is solid in the drafts is modelled, fire and light stay drawn by code, the painted hall, throne, gates and weapons stay. Royal Lance (seal of black marble and gold, twelve swords that wake one after the other, rise and point at the condemned; slabs of veined marble, the swords are thrown aside), Treasury Rain (blades and crystals of ruby), Imperial Barrage (framed marble plates with a golden sword per cell, rope of gold along the edges, a second golden mane behind the great gate), awakening (coins with a sun, cut stones), the two stones (gilded rings, broken facets) and a lion's mane of gilded locks behind the throne instead of the drawn ring.

New Blender scenes `b_regalia`, `b_vault` in `tools/sprites/hd/`; `night()` in `regulus.py` grades their renders for the dark hall. New FX key `rg14-aureole` (one picture, `regulus-scene.ts` and `regulus-barrage.ts` turn it with `stripFrame`), the other `rg14-*` keep their names. Rebuild: `blend.py regulus` (needs bpy), `bake.py`, `apply.py`, optimizer. The strips weigh 8.8 MB (drafts 9.0), 119 MB in memory (113). Cast times, targets, damage and the moment of every hit are unchanged. Both typechecks, 1,537 Karma tests and the production build pass; fought to the end in Pixi, DOM and at phone size. Not tried on a real phone.

## Regulus redrawn — Claude, 2026-12-27

Branch `wip/claude-vfx-regulus-drafts`, on top of the unmerged `wip/claude-vfx-monster-drafts`. [Old / new clips, fight pictures, weight and rebuild steps](reviews/vfx-regulus-drafts/README.md). Superseded by the section above: the solids are Blender models now.

User: "ต่อไป", after the monsters. The painted hall, throne, gates, weapons and great gate stay; everything that shines is new. Royal Lance (golden seal of twelve swords under the condemned, they fill with molten metal and count the cast; a longer lance that stays in the floor), Treasury Rain (the seal in ruby under every hero, twenty weapons instead of eight, thorns of ruby), Imperial Barrage (the gates turn into comets that meet in the great gate, a lane of runes with a sword in every cell, a jet of fire per weapon), basic attack, the awakening (the treasury bursts open, a lion's mane of fire for the rest of the fight) and the two stones (rings of runes, cut gems when they break).

His scene paints on its own canvases, not on the effect layer: strips `rg14-*` in `sprites.ts`, opened and drawn by `pages/battle/regulus-strips.ts` (keeps only the visible rectangle of every frame, loaded before the fight starts); `regulus-attacks.ts` = seals, flights, impacts, planted weapons; `regulus-barrage.ts` = the barrage. New modules `regulus`, `regulushit` in `tools/sprites/hd/`; `bake.py` knows tiles that repeat to the side. Cast times, targets, damage and the moment of every hit are unchanged. The fight downloads 9.0 MB more, 113 MB of pictures in memory. Both typechecks, 1,537 Karma tests and the production build pass; fought to the end in Pixi and DOM (`tools/dev/vfx-regulus-battle.cjs`; `vfx-regulus.cjs` records one attack frame by frame). Not tried on a real phone.

Still with old effects: 18 hero basic attacks and the 12 artifact effects. `ng serve` and `ng test` fill `.angular/cache` (29 GB once): delete it when the disk runs full.

## Two boss rages and seven monsters redrawn — Claude, 2026-12-27

Branch `wip/claude-vfx-monster-drafts` from `origin/master` at `9ee00f2b`. [Old / new clips, fight pictures, weight and rebuild steps](reviews/vfx-monster-drafts/README.md). In the game on this branch, pending visual review; not merged.

User: "ร่างบอสกับมอนสเตอร์", then "ใช้แบบร่างเลยไม่ต้องทำ blender": these are drawn by code only, no Blender. Goblin King Thorn Fury (briars whip together over him and lie down as a wreath, burning crown) and Hollow Maw Scarlet Fever (vessels in the floor beat like a heart), Briar Guard Briar Stance (woven thorn ring), Spore Seer Spore Burst and basic shot (glowing mushroom cap that counts the cast), Blister Beetle Blister Bite (two chitin jaws), Mist Wraith Mist Shift (comes apart into mist, gathers again at the landing) and Spectral Slash (scythe of moonlight), Dark Shaman Weakening Hex (three bone nails count the cast and nail the hero's shadow to the floor) and Dark Chant (five violet fires, burning horns on the allies), Mist Witch Black Fog (marsh with reeds and lanterns) and Veil Curse (spider web spun ring by ring), Spirit Examiner Training Chant (scroll that writes itself). New modules in `tools/sprites/hd/`: `kingfury`, `mawfever`, `briarguard`, `sporeseer`, `blisterbeetle`, `mistwraith`, `darkshaman`, `mistwitch`, `examiner`, `vapor`, `standin`. Rebuild: `bake.py`, `apply.py`, optimizer.

New FX keys `gk13-*`, `hm13-*`, `bg13-*`, `ss13-*`, `bb13-*`, `mw13-*`, `ds13-*`, `wt13-*`, `se13-*`; the old ones stay defined but unbound. Generic additions: `SheetDef.blinkFx` (an effect where a unit appears after a blink) and depth layers for the engine's `fx` event. The strips weigh 13 MB; floors 14 to 20 load 3 to 6 MB more than before. Both typechecks, 1,533 Karma tests and the production build (936 kB initial) pass; every layer appears in real fights in Pixi and DOM. No combat values or timings changed.

Still with old effects: the weekly Regulus fight, 18 hero basic attacks and the 12 artifact effects. `tools/dev/vfx-hd-clips.cjs` and `vfx-boss-battle.cjs` now start at `/welcome`, because the root is the title screen.

## Mobile summon integration · Codex · 2026-12-27

The shared master at `e26539bac045d00b369bad77629e8c4862b88c46` includes the Aren opening. This merge adds `fix/summon-book-mobile` at `68f306f9fe354ee66765389b5ce116fc628e037b` alongside it. The summon changes live under `pages/gacha/summon-book` and the opening still uses the existing page loader.

Both TypeScript checks, the production build in the sparse checkout and all 1,531 Karma tests passed. The standalone summon checks enter at `/welcome` because `/` now opens the title. The preload check uses the current return button and checks the cost in summon seals.

## Aren title · Codex · 2026-12-27

Last confirmed shared base before integration was `d49fcc61aa23fdb6993051e1940efe3ee75ec79f`. The title on `/` uses the selected Aren scene for desktop, phones and tablets. Keep the landscape guard and direct game links. The title hands off to the existing page loader and uses the real save's island name state. The alternate Claude design prototype is excluded by user request. No save format changes.

Both TypeScript checks passed. The production build in the sparse checkout passed with a 935.12 kB initial bundle. All 1,522 Karma cases passed with extra time for the headless browser and Jasmine on the Cloud runner. Verified the real routes in Chromium from 480×270 through 1440×900, including rotation, slow art, missing art, desktop keyboard input and return visits. The short landscape naming page leaves room for save transfer.

## Summon opening on phones — Claude, 2026-12-25

Branch `fix/summon-book-mobile` from `origin/master` at `d49fcc61aa23fdb6993051e1940efe3ee75ec79f`. [Numbers, before / after and checks](reviews/summon-phone/README.md).

User: "ฝาก optimize หน้าเปิดกาชาให้ที ตอนนี้ในมือถือ text ไม่ตรงสมุดและกระตุกมาก".

- **Text off the book:** the tap prompt was placed with `getBoundingClientRect()` (screen pixels) inside a page that phones show at about 60 % (`html { zoom }`). It is now placed in percent of the screen. Do not mix screen pixels into `style.left/top` in scaled pages.
- **Stutter:** `book-quality.ts` (pure, tested) decides how much is drawn: only the visible part of the 16:9 frame (`camera.setViewOffset`), about one megapixel on phones (was 4.3), no depth of field pass there (the two paintings blur themselves, `softness`), and `FramePace` steps down further when frames stay above 22 ms. The hall is only built for its reflection and then leaves the scene; the open-book parts that never show are gone; the floating books are 5 draws each instead of 19. Shaders compile in the background and every picture is uploaded while the page loads; card faces are painted before the book shows.
- **After a pull** the same room is kept (`BookSceneHandle.rest()`), it was built again each time. A lost graphics context builds it again, or shows the running pull in the 2D scene.
- **Also on phones:** the whole book stays in view in the close shot, the bottom lines have a soft shade, the key art of a 3★ hero no longer loses the face.
- CPU slowed 4×, 844 × 390: script per frame 28 → 7 ms, full-screen work 18.5 → 3.5 megapixels, worst frame 479 → 26 ms, next pull ready 4.8 → 0.3 s. Computers keep their picture and get the same savings. Measured in an emulated phone without a real GPU; a check on a real phone is still open. Rates, costs, pity, timeline and art unchanged.

Both typechecks, 1,526 Karma tests and the production build (931.9 kB initial) pass.

## Cloudflare asset limit · Codex · 2026-12-25

Last confirmed master before integration was `7dbd6469e82769f6c5919636e49e97807628faa8`. This release includes smooth loading and boss effects through `ff09ae37`. Angular skips copying `public/sprites/fx-solar-eclipse-total-back.png` to the build because its 26,247,458 bytes exceed the Workers per-file limit. Keep the source for the sprite pipeline. The game loads the optimized WebP through `SPRITE_ATLAS` with 4 columns and 11 rows. Recheck this mapping after regenerating the sheet.

## The nine skills of the ascension guardians with Blender models — Claude, 2026-12-25

Branch `wip/claude-vfx-blender-boss-3`, on top of the unmerged `wip/claude-vfx-boss-drafts-3`. [Before / after clips, captures and rebuild steps](reviews/vfx-blender-boss-3/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 9". Aegis Sentinel Guard (nine tower shields that fall red-hot and cool into a rampart), Gate Judgement (two gothic doors in the floor, a golden portal with a rose window) and Light Lance (a lance in three turned pieces that counts the cast; the beam stays dead straight and big), Jadecrest Guardian Stomp (paw print in broken stone, claws of jade), Pounce (grove of jade bamboo, mown by his wind) and Roar (jade disc with nine gold studs over karst peaks and a dark bamboo grove; the buff and debuff skill of the draft branch, no damage), Solar Oculus Seals (sundials of gold and enamel), Sweep (thorned gold hoops along the rod, a molten furrow) and Eclipse (a moon with craters crosses the sun). New Blender scenes `b_aegis`, `b_jade`, `b_sun` in `tools/sprites/hd/`; `blend.TONE` grades the colours of a render, `blend.shine_at` adds a light-only render at another place. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `ae12-*`, `jc12-*`, `so12-*`; the old ones stay defined but unbound. Generic additions: a lane sweep may name a `groundFx` in the struck lane, and the sprite lab places a cast mark with `groundFromBodyFront` on the cells the strike hits. Fixed from the round before: the loops of Moon Snare, Bark Guard and the wolves' mane were visible while they were still growing; a status loop with an opening needs `delayMs` = the length of the opening (`guardian-motion.spec.ts` checks it). The skills download 30.7 MB instead of 34.0 MB (Aegis 10.8, Jadecrest 12.6, Solar 7.3). Both typechecks, 1,517 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM (`tools/dev/vfx-boss-battle.cjs`, keys `aegis`, `jade`, `solar`). Cast times, areas and cooldowns are unchanged. With these every boss skill outside the weekly Regulus fight has been redrawn; 18 hero basic attacks still have their old small effects.

## Code drafts for the nine skills of the ascension guardians — Claude, 2026-12-25

Branch `wip/claude-vfx-boss-drafts-3`, on top of the unmerged `wip/claude-vfx-blender-boss-2`. [Old / draft clips and wiring patch](reviews/vfx-boss-drafts-3/README.md). Superseded by the section above: all nine are in the game with Blender models.

User: "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนเดิม วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref". Aegis Sentinel Guard (nine tower shields form a rampart), Gate Judgement (doors in the floor, a gothic gate of light) and Light Lance (a giant lance built in three pieces counts the cast, then one straight beam over three lanes), Jadecrest Guardian Stomp (paw print pressed into the stone, claws of jade), Pounce (grove of jade bamboo) and Roar (jade disc over a bamboo grove), Solar Oculus Seals (sundials, noon strikes), Sweep (rod of sunlight, the struck lane burns) and Eclipse (sun and moon behind the eye, totality with three pulses). New modules in `tools/sprites/hd/`: `aegis`, `jadecrest`, `solaroculus`. The drafts weigh 65 MB. With these every boss skill outside the Regulus raid has a new design.

Second pass the same day: "ขอยิงเลเซอแบบตรงเหมือนเดิมได้ไหมแต่จอใหญ่หน่อย" and "ชาจคำรามขออลังการเหมือนจ่าฝูงหมาป่าหน่อย และปรับสกิลจาก ทำดาเมจโจมตีเป็น เพิ่ม buff ให้ตัวเองและ debuff ฮีโร่แทน". Light Lance is a level beam again, at the height of the spear and a third bigger. The Roar draws a jade disc, karst peaks and a bamboo grove behind the tiger, and leaves jade fire on his mane and a ring of jade round every hero's ankles. **Its rule changed in the game code of this branch**: no damage, no stun; `jade_fury` (himself, ATK ×1.15, 6 s) and `jade_dread` (every hero, ATK ×.95, DEF ×.9, 5 s, cleansable), provisional. 240 simulated fights before and after: 100 % wins at the recommended level in all three tiers, tier II now costs 1 to 2 deaths instead of none ([table](reviews/vfx-boss-drafts-3/README.md)). Both typechecks, 1,516 Karma tests and the production build pass; both skills also checked in real fights with the wiring applied.

## The last eleven boss skills with Blender models — Claude, 2026-12-25

Branch `wip/claude-vfx-blender-boss-2`, on top of the unmerged `wip/claude-vfx-boss-drafts-2`. [Before / after clips, captures and rebuild steps](reviews/vfx-blender-boss-2/README.md). Pending visual review; not merged.

User: "จ่าฝูงหมาป่า ไม่ต้องมีหมาป่าตรงพระจันทร์ / ทำ Blender ทั้ง 11 สกิล". Alpha Wolf Alpha Howl (full moon behind a row of black firs that bow from the sound, mane of moonlight for the buff; **no wolf at the moon**) and Charge-Claw (three hooks of horn), Elder Treant Call of the Forest (nine carved standing stones that count the cast, buds of thick leaves) and Bark Guard (wreath of golden oak, plaited roots, shield of heartwood), Sicklehorn Moon Snare (sickle of moonstone, six horns close round a bound hero) and Crescent Gore (twelve antler tines), Forest Oblivion Root Crush (a mouth of stone and root fangs) and Dark Mist Collapse (black mere with drowned birches), Grand Training Sentinel Training Slam (twelve carved flagstones) and Trial Pulse (gate of eight stones, glass breaker), Ancient Forge Guardian Furnace Breath (slag in the fire, a pool whose crust closes). New Blender scenes `b_moon`, `b_grove`, `b_sickle`, `b_maw`, `b_drill`, `b_slag` in `tools/sprites/hd/` (`boss-rubble` = the flying stones of all of them, laid by `titan.rubble`); the code stand-ins (`standin.py`) are gone. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `aw11-*`, `et11-*`, `sh11-*`, `fo11-*`, `ts11-*`, `af11-*`; the old ones stay defined but unbound. Generic additions: `SUMMON.arrival.play` (the arrival effect plays on after the unit has appeared at `delay`), a ground wave may have a paired depth layer, and the sprite lab places a cast effect with a `groundArea` like the battle page. The skills download 21.1 MB instead of 5.7 MB, 1.7 to 4.7 MB per boss. Both typechecks, 1,515 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM (`tools/dev/vfx-boss-battle.cjs`, tower floors and dungeons). No combat values or timings changed. With these every boss skill except those of the three ascension guardians has been redrawn.

## Code drafts for the eleven boss skills that were left — Claude, 2026-12-24

Branch `wip/claude-vfx-boss-drafts-2`, on top of the unmerged `wip/claude-vfx-blender-boss`. [Old / draft clips and wiring patch](reviews/vfx-boss-drafts-2/README.md). Superseded by the section above: all eleven are in the game with Blender models.

User (the same request once more, then "ต่อเลย"): "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนสกิล ฮีโร่ วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref". Alpha Wolf Alpha Howl (full moon, giant wolf of moonlight, mantle for the buff) and Charge-Claw, Elder Treant Call of the Forest (ring of standing stones that counts the cast, buds that open round the beasts) and Bark Guard (golden wreath, heartwood shield), Sicklehorn Moon Snare (horns of bone close over the rooted hero) and Crescent Gore (antler tines through three lanes), Forest Oblivion Root Crush (the marked ground is a mouth that bites shut) and Dark Mist Collapse (black mere with drowned birches), Grand Training Sentinel Training Slam (twelve carved slabs leap up on both sides) and Trial Pulse (gate of eight stones, breaker of turquoise light), Ancient Forge Guardian Furnace Breath (flood of fire over three lanes, slag pool). New modules in `tools/sprites/hd/`: `alphawolf`, `treantwild`, `sicklehorn`, `oblivion2`, `sentinel`, `furnace`, `standin`. The drafts weigh 29 MB. With these every skill of the tower and dungeon bosses except the three ascension guardians has a new design.

## Eight skills of the four tower bosses with Blender models — Claude, 2026-12-24

Branch `wip/claude-vfx-blender-boss`, on top of the unmerged `wip/claude-vfx-boss-drafts` and `wip/claude-smooth-loading`. [Before / after clips, captures and rebuild steps](reviews/vfx-blender-boss/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 8". Goblin King Crown Quake (a crown of rock with molten gold) and Crimson Rally (briar throne with gilded points and red standards, gates for his guards), Elder Treant Heavy Root Slam (roots like serpents through three lanes) and Entangling Roots (a wooden hand round every rooted hero for as long as the root lasts), Hollow Maw Blight Bellow (forest of blood toadstools) and Blood Rend (bone talons, five wounds in the air), Forest Oblivion Oblivion Pulse (three rings of black stone lock round a black sun, then night over three lanes) and Corrupted Root Eruption (a lance of dead roots with core crystals). New Blender scenes `b_crown`, `b_roots`, `b_spore`, `b_void` in `tools/sprites/hd/`; the code stand-ins of `titan.py` are gone. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `gk10-*`, `et10-*`, `hm10-*`, `fo10-*`; the old ones stay defined but unbound. Generic additions: a monster `hitFx` may have a paired depth layer, and `mockFx.flash: false` stops the placeholder rectangle from flashing over a release effect of its own (the area mark during the cast stays). The skills download 19.4 MB instead of 2.7 MB, 3.9 to 6.4 MB per boss fight. Both typechecks, 1,514 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM (`tools/dev/vfx-boss-battle.cjs`). No combat values or timings changed. Not redrawn yet: Elder Treant Call of the Forest and Bark Guard, Oblivion Root Crush and Dark Mist, Sicklehorn, Alpha Wolf, Grand Training Sentinel, Furnace Breath.

## Code drafts for the skills of the four tower bosses — Claude, 2026-12-24

Branch `wip/claude-vfx-boss-drafts`, on top of the unmerged `wip/claude-smooth-loading`. [Old / draft clips](reviews/vfx-boss-drafts/README.md). Superseded by the section above: all eight are in the game with Blender models.

User: "สกิลบอสมีสกิลไหนที่ปรับได้ไหม ทำเหมือนสกิล ฮีโร่ วาดด้วย code ให้เห็นภาพก่อน ค่อยสร้างด้วย blender ให้พรีเมี่ยมเหมือน วีดีโอ ref". Goblin King Crown Quake (a crown of rock spires with molten gold) and Crimson Rally (throne of thorns, briar gates for his guards), Elder Treant Heavy Root Slam (roots like serpents through three lanes) and Entangling Roots (a wooden hand round every rooted hero), Hollow Maw Blight Bellow (forest of blood toadstools) and Blood Rend (five claws, wounds that stay in the air), Forest Oblivion Oblivion Pulse (black sun, three closing rings count the break window, night over three lanes) and Corrupted Root Eruption (black mirror, root lance with core crystals). New modules in `tools/sprites/hd/`: `goblinking`, `eldertreant`, `hollowmaw`, `oblivion`, `titan`. The drafts weighed 42 MB.

## Lighter game + loading screen between pages — Claude, 2026-12-24

Branch `wip/claude-smooth-loading` from `origin/master` at `7dbd6469e82769f6c5919636e49e97807628faa8`. [Numbers, clip and checks](reviews/smooth-loading/README.md). Pending review; not merged.

User: "Optimize เกมให้ลื่นๆ เบาๆ ที และเพิ่ม loading เวลาเปลีย่นเมนูหรือกดเปลี่ยนหน้าที ให้โหลดให้เสร็จก่อนค่อยเปิดหน้า".

- **Loading screen** (`src/app/loading/`): `pageCurtain` (child guard in `app.routes.ts`) covers the old page, then the router loads the new page behind it. `PageLoader` reads from the rendered page what it still needs (`page-assets.ts`: visible images, video posters, CSS backgrounds and masks), waits until everything is decoded and the fonts are in, then opens. A page adds other work with `hold()` (island art, summon room) and starts code-driven entrances after `opened()` (tower climb, island events, home motion); CSS animations are paused by `html.page-loading`. Limits: 12 s per file, 25 s per page. A page whose code does not arrive shows a retry button. Same page with other parameters: no cover. `data.ownLoader` (a fight with `go=1`) only gets a dark cut to its own loading screen. `index.html` shows the same screen before any code runs. A new route needs nothing but its place under the guard.
- **Do not use the router's preloading** (`withPreloading`): it marks a route as loaded, and a navigation whose guards run at that moment opens an empty page. `PageLoader.warm()` calls the `loadComponent` functions itself 4 s after the first page opened (`data.rare` = skip).
- **Fights**: `PixiUnitLayer` fetches a sheet, copies only the visible rectangle of every frame into packed pages on the card (`sprite-pack.ts`, `core/data/sprite-trim.ts` from the optimizer), and lets the decoded image go. Strips much sharper than the screen shrink first. Pixi `Assets` no longer holds battle sheets. A lost WebGL context builds the layer again. The hidden DOM copies of units, FX and projectiles are `display: none` without running animations; bars use `scale`; the board reads computed styles only around a fade.
- **Menus**: `smallArt()` / `face()` / `iconArt()` / `monsterStill()` (`core/data/small-art.ts`) point small slots at `public/small/**`. After adding or changing an icon, portrait, banner, stage scene or item picture run `python3 tools/ui/small_art.py`; `small-art.spec.ts` fails when one is missing. Monster stills come from `npm run sprites:optimize`. The shared body picture (never visible) is gone, island art loads only on the island, cut-ins and tower scenes are lossy q90+ (`tools/ui/light_webp.py`).
- **Addresses and cache**: `spriteUrl()` carries `?v=<content>`; `public/_headers` lets browsers keep code and sprites for a week and other art for ten minutes.
- No combat values, timings, saves or approved pictures changed. `enemy-solar-oculus` stays 13.6 MB: lossy saves only a fifth. The 860 MB of PNG masters in `public/sprites` are still deployed although the game never asks for them; not touched here.

Both typechecks, 1,513 Karma tests and the production build (930.6 kB initial) pass; real fights checked in Pixi and DOM.

## Shared landscape UI · Codex · 2026-12-24

Confirmed sync base `dd4b1130800251f0d954f4ef6347777d24e699a0`. The user explicitly requested the mobile pass. Phones, tablets and desktop now share the web components, including formation, gear, forge, tower, dungeons and the Regulus lobby. The old narrow templates and their layout services have been removed.

- `GameViewport` maps the physical viewport to a minimum 1100 × 640 logical layout with uniform scaling. Use `--game-w` and `--game-h` inside scaled pages. Convert DOM coordinates to logical pixels for drawing, and keep real pointer coordinates for hit testing.
- Portrait opens a blocking rotation prompt above existing dialogs. Fullscreen and orientation lock depend on browser support. Battle suspension follows orientation independently of manual pause.
- To verify, rotate with the inventory open, drag a team member, open a tower stage and rotate during a paused battle. Check both a small landscape phone and a 4:3 tablet. Device emulation does not guarantee native orientation lock on iOS.

## Projectile VFX integration · Codex · 2026-12-24

Last confirmed shared master before this merge was `c8594f542b5bf79da7b3382090ec3631363c5caf`. The release integrates the smaller S1 and S2 shots and Fei's second bow pass from `wip/claude-vfx-blender-round9`. The earlier projectile release fixes and Bai Long's four synchronized Ultimate phases remain in place.

## Fei S2 smaller once more — Claude, 2026-12-24

Same branch, `wip/claude-vfx-blender-round9`. [Before / after](reviews/vfx-blender-round9/fei-s2.mp4).

User: "เฟย skill2 ลดลงอีกมันใหญ่เว่อไป". The whole skill, not only the shot: the great bow is 44 % smaller (it was 2.5 times as tall as he is, now 1.4) and lies over the bow in his hands (`dx` 36 → 14 of `fe4-s2-draw`), the arrow 33 %, the trail 44 % narrower (`SLIM` in `fei2.py`), the burst on the target 35 % (`SIZE` in `bake.py`). Damage, timings and FX keys unchanged. Its four strips download 0.94 MB instead of 1.56 MB. Typechecks, 1,467 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM.

## Smaller shots for every S1 and S2 — Claude, 2026-12-24

Same branch, `wip/claude-vfx-blender-round9`. [Before / after, all 12 skills](reviews/vfx-blender-round9/smaller-shots.mp4).

User: "ปรับสกิลที่เป็น projectile skill1 และ skill2 ของทุกตัวละครให้เล็กลงหน่อย". Every S1 / S2 that flies is a quarter smaller than before (`SIZE` in `tools/sprites/hd/bake.py`, .8 → .6): Sylas S1 and the last bolt of S2, Mordrienne S1, Sylvara S1, Mirelle S1, Nyra S1, Fei S1 / S2, Tang Xun S1 / S2. The two shots that were small already lose 15 % (Sylas S2 bolts 1–2, Sylvara S2). Bai Long's S1 dragon is 20 % smaller and still reaches the same cells at the same times (`REACH` 320, rendered again). What a shot leaves from shrinks with it (moon, skull, nocked arrow, snowflake, fang; muzzle flashes, Nyra's rings and Fei's great bow by 20 %), and so do the trails of Fei S2 and Tang Xun S1 (`SLIM`). Hits, Ultimates and basic attacks keep their size. No combat values, timings or FX keys changed. The changed strips download 3.3 MB instead of 4.7 MB. Typechecks, 1,467 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM.

## Release integration · Codex · 2026-12-24

The last confirmed shared master before integration was `3812871077ceb462b58e75b4ac9dcccd561585ea`. The requested release joins the summon archive, inventory positioning, battle anchors and Regulus changes with the round 9 art, side margins, volley and Sylas release fixes. The individual branch notes below describe their original state.

Both layers of each of Bai Long's four `bl9-ult` phases follow his drawn feet on the same battle clock. The anchor tests use the active Mo Ye, Fei, Kael and Mordrienne effects. TypeScript checks and the production build passed locally.

## Last five Ultimates and three basic attacks with Blender models, round 9 — Claude, 2026-12-23

Branch `wip/claude-vfx-blender-round9`, on top of the unmerged `wip/claude-vfx-blender-round8` (it contains the code drafts of `wip/claude-vfx-drafts-round9`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round9/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 8", and during the work "หัวมังกรน่าเกลียดไม่ค่อยเท่เลยครับ". Lin Xue Ultimate (pond, lotus as high as a house that opens in three rings with heal / cleanse / revival), Mordrienne Ultimate (black manor with an iron fence, a scaled serpent that comes out of the ground; the waves over her wand stay light), Bai Long Ultimate (white dragon, see below; rock splinters at the slam), Vaelric Ultimate (see below), Elira Ultimate (chapel of gold ribs and stained glass under a turning star; clear where people stand), and the basic attacks of Han, Mirelle and Sylvara. New Blender scenes `b_wyrm`, `b_manor`, `b_lotus`, `b_eclipse`, `b_chapel`, `b_basics` in `tools/sprites/hd/`; `sculpt.py` gained `LOONG`, `VIPER` and `thorn()`; `b_wyrm.cut()` splits every material at a depth. `busts.py` of the drafts is gone. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

Second pass the same day: "หัวมังกรมันเหลี่ยมๆ แปลกๆ", "ขอแบบ ref ได้ไหม" (a picture of a white dragon) and "เวลริค ... มันเหมือนสกิล 2 ไปปรับให้ต่างและอลังกาล กว่านี้หน่อย". The dragon was sculpted again after that picture, for the Ultimate and for S1: matt white, long muzzle, brow and cheeks of thorns, thick horns swept back, narrow red eyes, spikes along the body. No golden antlers, no hair (waiting for the user's look). Vaelric's Ultimate has no glass any more: his six cuts are drawn up into a black sun (light bent for real, `eclipse.py`) with a wheel of katana, one stroke parts it at 3.93 s and 46 katana stand as gravestones round a giant one. FX keys `vn9-ult-eclipse-*` and `vn9-ult-burial-*` (1.4 s).

Third pass: "หัวใหญ่แต่ตัวสั้นมันแปลกๆ" (S1 and Ultimate) and "ขอเป็นดวงอาทิตย์ดวงใหญ่ค้างไว้ ... รอยฟันเท่ๆ 6 รอย และระเบิดเหมือนเดิม แทนรอยฟันที่โดนดูด และเอาดาบรอบๆดวงอาทิตย์ออก". Then, about the coil: "ตัวมันเบี้ยวๆ หรือป่าวตอนม้วน". The dragon now has a small head on a long thin body, and its way in the Ultimate is a true circle without a sharp bend (`HEAD`, `NECK`, `LEN` in `bailongult.py`, `HEAD`, `WAVE`, `SWING` in `bailong1.py`). Vaelric's black sun stands at its full size from the first cut and stays; the six cuts stay as burning gashes before it (`gash()`) and go off with the same explosion. No katana round the sun; only the gravestones after the hit.

New FX keys `lx9-*`, `mo9-*`, `bl9-*`, `vn9-*`, `el9-*`, `hn9-*`, `mf9-*`, `sw9-*`; the old ones stay defined but unbound. The sprite lab now shows the `hitFx` of a projectile, as the battle page does. The eight attacks now download 31.5 MB instead of 27.4 MB; glass and the black sun are packed harder (`GLASS` in `optimize.py`). Typechecks, 1,467 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM (`vfx-round3-battle.cjs` now checks in DOM what is really visible). Known limit, not new: a wide effect on a unit in an outer column is cut at the board edge. No combat values or timings changed. With these every S1, S2 and Ultimate of the roster has been redrawn; 18 basic attacks still have their old small effects.

## Code drafts for the last five Ultimates and three basic attacks, round 9 — Claude, 2026-12-23

Branch `wip/claude-vfx-drafts-round9`, on top of the unmerged `wip/claude-vfx-blender-round8`. [Old / draft clips and wiring patch](reviews/vfx-round9-drafts/README.md). Drafts only: the game itself is unchanged; the user picks which get Blender models.

User: "มีตัวไหนปรับได้อีกไหม ... วาดด้วยโค๊ดก่อน ถ้า ok ค่อยใช้ blender". Lin Xue Ultimate (lotus as high as a house that opens in three rings: heal, cleanse, revival), Mordrienne Ultimate (green-black waves and a whirl over her wand, then a black burning manor with a serpent), Bai Long Ultimate (the same white dragon with scales, antlers and mane, a two-stage explosion at the slam), Vaelric Ultimate (energy waves, a warp through a slit, six dimension cuts that stay open, then the whole space shatters), Elira Ultimate (a chapel of stained glass under a star). Samples for the 21 basic attacks: Han (his old arc sits above his head), Mirelle, Sylvara. New modules in `tools/sprites/hd/`: `linxueult`, `mordult`, `bailongult`, `vaelricult`, `elirault`, `basics`, and `busts` (snake and dragon heads as signed distance sculptures, scaled bodies). With these five every S1, S2 and Ultimate of the roster has been redrawn. Second pass after the user's notes on the first drafts: no water dragons at Bai Long's slam, no tiny house over Mordrienne's wand, no mirrors or coffin for Vaelric.

## Eight more skill effects with Blender models, round 8 — Claude, 2026-12-23

Branch `wip/claude-vfx-blender-round8`, on top of the unmerged `wip/claude-vfx-blender-round7` (it contains the code drafts of `wip/claude-vfx-drafts-round8`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round8/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 8 สกิลเลย". Aren Ultimate (greatsword of the sun, falls before the strikes and with the last one), Yue Zheng S1 (war drum with a painted tiger, two banners that stay while he guards), Lin Xue S1 (pond, two koi, lotus flowers), Mirelle Ultimate (one snowflake of winterglass over a frozen mirror), Han Ultimate (five granite pillars with pines; his taunt marks stay; no golden outline or cracks while he lifts the staff, only dust and rising stones; once the pillars are gone only the ring of small rocks stays for the buff), Fei Ultimate (phoenix whose five plumes are the arrows), Kael Ultimate (giant burning blade over his head, slabs round his feet, molten furrow, X of burning glass), Tang Xun Ultimate (13 jade knives: halo, crown of the tempest, stuck round the target). New Blender scenes `b_greatsword`, `b_drum`, `b_koi`, `b_frost`, `b_peaks`, `b_phoenix`, `b_rift`, `b_kunai` in `tools/sprites/hd/`; `blend.burnt()` burns a render away along a glowing edge. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `ar8-*`, `yz8-*`, `lx8-*`, `mf8-*`, `hn8-*`, `fe8-*`, `kl8-*`, `tx8-*`; the old ones stay defined but unbound. The eight skills now download 24.6 MB instead of 14.5 MB. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. The optimizer packs the largest strips of this round a little harder (`LARGE` in `optimize.py`), and slow solids are drawn at 24 frames per second (`STEP` in `bake.py`). No combat values or timings changed. Not redrawn yet, because they hold up next to the others: Lin Xue Ult, Mordrienne Ult, Bai Long Ult, Vaelric Ult, Elira Ult.

## Eight more skill effects with Blender models, round 7 — Claude, 2026-12-22

Branch `wip/claude-vfx-blender-round7`, on top of the unmerged `wip/claude-vfx-blender-round6` (it contains the code drafts of `wip/claude-vfx-drafts-round7`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round7/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 8 สกิลเลย". Mo Ye S2 (glass-winged butterflies, great wings), Vaelric S2 (three cuts, the pane breaks into 67 plates of glass; no raven, no paired side strokes), Draeven S1 (five blood spears, ring of spikes), Garrick S1 (lion shields; their outline as light while he braces) and Ultimate (city wall with gatehouse, stone knights and a ghost garrison), Yue Zheng Ultimate (a guardian general in red scale and gold; no seal, his orbiting armor stays), Lucien S2 (silk veil, rosary, heart in thorns) and Ultimate (six black wings under a thorn halo; the cross on his staff stays). New Blender scenes `b_guard`, `b_city`, `b_swarm`, `b_silk` in `tools/sprites/hd/`; `b_guard.cast()` meshes the sculptures of `colossus.py`. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `my7-*`, `vn7-*`, `dr7-*`, `gr7-*`, `yz7-*`, `lu7-*`; the old ones stay defined but unbound. Generic addition: a retaliation burst draws its paired depth layer too (`battle.component.ts`). The eight skills now download 20.3 MB instead of 19.1 MB. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. No combat values or timings changed. Not redrawn yet: Tang Xun Ult, Kael Ult, Yue Zheng S1, Lin Xue S1 and Ult, Mirelle Ult, Han Ult, Fei Ult, Mordrienne Ult, Aren Ult, Bai Long Ult, Vaelric Ult, Elira Ult.

## Eight more skill effects with Blender models, round 6 — Claude, 2026-12-22

Branch `wip/claude-vfx-blender-round6`, on top of the unmerged `wip/claude-vfx-blender-round5` (it contains the code drafts of `wip/claude-vfx-drafts-round6`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round6/README.md). Pending visual review; not merged.

User: "เดรเวน S2 อยากให้เล็กลง และ ทำ Blender ทั้ง 8 สกิลได้เลย". Elira S1 (gold lantern) and S2 (white wings that close as a shield), Lucien S1 (chalice of black iron, crown of thorns; the cross on his staff stays), Draeven S2 (clawed hand of blood at 64 % of the draft, ending at the wrist, with shorter claw marks) and Ultimate (crown of blooded iron), Mordrienne S2 (serpent's eye in the ground), Nyra S2 (crown of amethyst, no round stone halves; her approved rune stays), Mo Ye Ultimate (black petals that gather into a lance; her wings stay). New Blender scenes `b_hearth`, `b_gore`, `b_curse` in `tools/sprites/hd/`. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `el6-*`, `lu6-*`, `dr6-*`, `mo6-*`, `ny7-*`, `my6-*`; the old ones stay defined but unbound. The eight skills now download 11.1 MB instead of 9.2 MB. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. No combat values or timings changed.

## Eight more skill effects with Blender models, round 5 — Claude, 2026-12-22

Branch `wip/claude-vfx-blender-round5`, on top of the unmerged `wip/claude-vfx-blender-round4` (it contains the code drafts of `wip/claude-vfx-drafts-round5`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round5/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 8 สกิล". Bai Long S2 (crescent of moon rock), Mo Ye S1 (black orchid cut in two), Vaelric S1 (black glass that shatters; no raven, no paired side strokes), Lysa S1 (gold laurel crown), Mirelle S2 (cage of ice, cuff on a rooted enemy), Aren S1 (sun of wrought gold), Nyra Ultimate (sky seal and amethyst mountain; her circle and aura stay), Sylvara Ultimate (crown of leaves, still one continuous shower; crown and ground ring now open and close). New Blender scenes `b_ice`, `b_flora`, `b_glass` in `tools/sprites/hd/`; `blend.put()` lays small renders many times. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `bl6-*`, `my5-*`, `vn5-*`, `ly6-*`, `mf5-*`, `ar6-*`, `ny6-*`, `sw6-*`; the old ones stay defined but unbound. Generic addition: `FxDef.pair` also works for field effects (`field-fx.ts`). The eight skills now download 11.4 MB instead of 4.1 MB. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. No combat values or timings changed.

## Eight more skill effects with Blender models — Claude, 2026-12-22

Branch `wip/claude-vfx-blender-round4`, on top of the unmerged `wip/claude-vfx-blender-round3` (it contains the code drafts of `wip/claude-vfx-drafts-round4`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round4/README.md). Pending visual review; not merged.

User: "ทำ Blender ครบทั้ง 8 สกิล · ซิลวารา s1 พอเป็นต้นไม้แนวนอนมันแปลกๆ ปรับให้หน่อย · อาเรน S2 ไม่ต้องให้ดาบ 5 เล่มลอยอยู่ตลอดบัฟ เอาแค่ออร่าทองๆพอ". Fei S1 (jade swallows), Sylvara S1 (thorned arrow, a tree that rises upright behind the target), Sylas S1 (dark moon and sight), Mordrienne S1 (burning skull), Lysa S2 (rose window), Han S2 (temple bell; the floating stones stay), Aren S2 (seven swords open and burn away, then only small golden motes for the buff), Bai Long S1 (river dragon). New Blender scenes: `b_beasts`, `b_relics`, `b_thorn` in `tools/sprites/hd/`; `sculpt.py` = signed-distance skull and dragon head, meshed with scikit-image. Rebuild: `blend.py` (needs bpy and scikit-image), `bake.py`, `apply.py`, optimizer.

New FX keys `fe5-*`, `sw5-*`, `sy5-*`, `mo5-*`, `ly5-*`, `hn5-*`, `ar5-*`, `bl5-*`; the old ones stay defined but unbound. The flash at Fei's bow (S1) hangs on `PROJECTILE_SPAWN`, so it shows in fights. The eight skills now download 12.2 MB instead of 1.4 MB. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. Known limit: in full-screen fights the canvas is as wide as the board, so a wide effect on a unit in the outermost column is cut at the board edge (not new, not changed here). No combat values or timings changed.

Follow-up the same day: "ลดขนาด projectile ที่ปรับๆมาลงนิดนึง · ลดขนาด ออร่า อาเรน S2 ลงหน่อยให้เป็น ออร่าทองๆ ระอองรอบตัวเล็กๆ พอ". The shots of all reworked skills (Sylas S1 / S2 / Ult, Mordrienne S1, Sylvara S1, Mirelle S1, Nyra S1, Fei S1 / S2, Tang Xun S1 / S2, Bai Long S1) and the shapes they leave from are drawn at 80 % (`SIZE` in `tools/sprites/hd/bake.py`); hits keep their size and Bai Long's dragon its reach. Aren's fire aura became a thin glow with small gold dust. [Before / after](reviews/vfx-blender-round4/smaller-shots.mp4).

Fix 2026-12-23: the release flashes of Sylas S2, Tang Xun S2 and Fei S1 played twice in fights. Their clips fire three shots, and for such a volley (one `DAMAGE` marker per shot) the engine sends `PROJECTILE_SPAWN` itself, once per shot. The clips no longer author it. Single-shot clips still must. A flash also no longer plays for a shot that is cancelled because the target died. `battle/engine/release-fx.spec.ts` casts every hero skill with a release effect and expects each one exactly once. 120 seeded fights give the same result as before. Typechecks and 1,469 Karma tests pass. Open: Fei's flash (`fe5-s1-loose`) has no `eventIndex`, so it shows on the first of her three arrows only.

## Eight skill effects with Blender models — Claude, 2026-12-22

Branch `wip/claude-vfx-blender-round3`, on top of the unmerged `wip/claude-vfx-six-skills` (it contains the code drafts of `wip/claude-vfx-drafts-round3`). [Before / after clips, captures and rebuild steps](reviews/vfx-blender-round3/README.md). Pending visual review; not merged.

User: "ทำ Blender ทั้ง 8 สกิล และ เรเวน s1 ไม่ต้องมีปีกอีกาดำ". Sylas S2, Garrick S2, Mirelle S1, Nyra S1, Raven S1 (crossing cuts and a star of blood crystal, no wings or feathers), Han S1, Fei S2, Lysa Ultimate. `tools/sprites/hd/blend.py` ray-traces the solids (scenes `b_gems`, `b_ground`, `b_arms`, `b_wings`; materials and models in `studio.py`) into a cache outside Git; the hero modules lay them between their light layers with `blend.lay()`. Rebuild: `blend.py` (needs bpy, ~25 min on four cores), `bake.py`, `apply.py`, optimizer.

New FX keys `sy4-*`, `gr4-*`, `mf4-*`, `ny4-*`, `rv4-*`, `hn4-*`, `fe4-*`, `ly4-*`; the old ones stay defined but unbound. The eight skills now download 15.5 MB instead of 1.0 MB. Sylas' muzzle flashes now show in fights: they hang on `PROJECTILE_SPAWN`, because projectile skills send no `DAMAGE` clip event. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. No combat values or timings changed.

## Skill effects redrawn with real light — Claude, 2026-12-22

Branch `wip/claude-vfx-six-skills`, on top of the unmerged `wip/claude-vfx-ref-samples`. [Before / after clips and captures](reviews/vfx-hdr/README.md). Pending visual review; neither branch is merged.

User: "รูปแบบดีแล้ว แต่ vfx วาดไม่สวยไม่อลังการเหมือนงาน ref". The concept, FX keys, layers and hit times of all eleven skills stay (Raven S2 + Ultimate, Tang Xun S1 + S2, Kael S1 + S2, Yue Zheng S2, Sylas Ultimate, Lin Xue S2, Sylvara S2, Forge Core Detonation). Every frame is redrawn by `tools/sprites/hd/`: linear HDR light with bloom, fluid fire and smoke, lit stones, metal, glass, a sculpted tiger head. This replaces `vfx_kit.py`, `vfx_ref_samples.py`, `vfx_ref_bake.py` and `vfx_six.py`.

Rebuild: `python tools/sprites/hd/bake.py public/sprites [name]` (numpy, scipy, opencv, numba, pillow), `python tools/sprites/hd/apply.py` (writes sizes, pivots and scales into `sprites.ts` and `daily-dungeon-presentation.ts`), then the optimizer, which stores these strips as WebP q84 / alpha 75. The eleven skills now download 23.8 MB instead of 11.7 MB. `rv3-ult-axe` holds its last frame for 90 ms so the axe does not vanish before the impact. Typechecks, 1,468 Karma tests and the production build pass; every layer appears in real fights in Pixi and DOM. No combat values or timings changed.

## VFX for six more skills — Claude, 2026-12-22

Branch `wip/claude-vfx-six-skills`, on top of the unmerged `wip/claude-vfx-ref-samples`. [Before / after clips and captures](reviews/vfx-six-skills/README.md). Pending visual review; neither branch is merged.

User asked which effects could still improve, then "ทำทั้ง 6 สกิล": Tang Xun S1 (jade fang drill) and S2 (a real chain, cut by blade 3), Raven Ultimate (giant shadow axe, split floor), Yue Zheng S2 (flame tiger instead of the white flash), Kael S1 (armour plate split in two) and S2 (burning cross). The drawing is replaced by the entry above. New FX keys `tx3-*`, `rv3-*`, `yz3-*`, `kl3-*`; the old ones stay defined but unbound.

Two fixes found on the way: projectile skills send no `DAMAGE` clip event, so Tang Xun's hand flashes never showed (they now hang on `PROJECTILE_SPAWN`), and the sprite lab picks impact recipients like the battle page (Lysa's resurrection light and guard crest). No combat values or timings changed. Typechecks, 1,468 Karma tests and the production build pass; checked in Pixi and DOM in real fights.

## Reference-inspired VFX on five skills — Claude, 2026-12-22

Branch `wip/claude-vfx-ref-samples` from `origin/master` 38128710. [Clips, in-game captures and rebuild steps](reviews/vfx-ref-samples/README.md). Pending visual review.

User shared a reel, saw five samples and asked for all of them in the game: Raven S2 (crimson ring + silk burst), Sylvara S2 (thorn knot that flowers while the root lasts), Forge Core Detonation (basalt core that drops), Lin Xue S2 (paper cranes + jade pillar, Qi Guard dome kept) and Sylas Ultimate (three rune rings, light lance). The drawing is replaced by the entry above.

Generic additions: `FxDef.pair` (second depth layer for status / monster ground effects), `statusFx.end` (one-shot when a status ends), `FxDef.aim` and anchored `span`. No combat values or timings changed. The old effects stay defined but unbound. Typechecks, all specs and the production build pass; checked in Pixi and DOM, in the sprite lab and in real fights.

## Sylas Ultimate release shake · Claude · 2026-12-23

Branch `claude/charming-dijkstra-n2ow2c` from `origin/master` 38128710. Sylas's Ultimate now shakes the screen when the bolt leaves the crossbow. Its feel was bound to `DAMAGE`, which a projectile skill never sends as a clip event. The clip now authors `PROJECTILE_SPAWN` on the same step and the feel hangs on it. The sprite lab plays clip feel only for events that carry the skill `kind`, as the battle page does, so the shake is not played twice there. No timing, damage or art changes. In 120 seeded fights the event log and unit state match the base apart from the new presentation event.

`battle/engine/event-feel.spec.ts` casts every shipped S1, S2 and Ultimate that has an `eventFeel` and fails when a bound event does not fire. Sylas's Ultimate was the only dead one.

Not changed here:
- On master the release FX of Tang Xun S1 / S2 (`tx-s1-release`, `tx-s2-release0..2`) and Sylas S2 (`sy-s2-muzzle1..3`) are also bound to `DAMAGE` and never show in fights. `wip/claude-vfx-blender-round4` rebinds them to `PROJECTILE_SPAWN`.
- Fixed on that branch in 0f6f97fe: its three-shot clips (Sylas S2, Tang Xun S2, Fei S1) also authored `PROJECTILE_SPAWN`. The engine already sends one per shot with `kind` when the clip has a `DAMAGE` marker per shot, so each release FX played twice in fights. Single-shot clips still need the authored event.

## Battle side margins · Claude · 2026-12-23

Branch `claude/loving-cori-j60g9b` from `origin/master` at `3812871077ceb462b58e75b4ac9dcccd561585ea`. [Before and after at three sizes](reviews/battle-side-margins/README.md). Pending visual review.

In full-screen fights the board is often narrower than the window (90 px per side at 1440 × 860, 150 at 1920 × 1080, 40 at 844 × 390), and wide effects on the outer columns were cut there. Three things cut them: the canvas had the board's size, `.board` hides overflow, and the older framed style adds a corner `clip-path`. `fieldLayout().sideBleed` (whole px, from `battle-viewport.ts`) now goes to `BoardComponent.sideBleed`. It widens the Pixi host and the DOM backdrop, moves the outside shade out by the same amount, and adds `.board.bleeds` (sides open, top still clipped, isolated so units stay under the HUD). `PixiUnitLayer.setOrigin(x, y)` replaces `setOriginY`. The canvas follows its own host, because a wider window can change the margin while the board keeps its size. The margin is 0 in placement, the lab and the sprite lab. Columns, positions, camera and tap areas are unchanged; `pickable()` ignores a foe still walking in over the margin.

The Regulus scene paints on its own board-sized canvases, so its portals still end at the board edge when there is a margin (phones, ultrawide). No combat, timing or save changes. Both TypeScript checks, 1,466 Karma tests and the production build passed with the existing warnings. Checked Pixi and DOM at 1440 × 860, 1920 × 1080 and 844 × 390.

## Battle positions, Bai Long and Regulus · Codex · 2026-12-21

Branch `fix/battle-layout-ultimate-regulus` started from verified `origin/master` at `3812871077ceb462b58e75b4ac9dcccd561585ea`. [Nine desktop comparisons](reviews/battle-anchors/index.html) cover Regulus Normal, tower 10 and Training III at 1440 × 810. Pending visual approval.

Inspect `BoardComponent.spread`, `drawnCell`, `BattleComponent.handleEvents`, `FxSpriteComponent`, `sprites.ts` and the two Regulus canvas files. Formation offsets, HP bars and depth are visual only. Both renderers sample body strikes at contact, keep floor footprints on grid and share the same anchor and battle clock for all five Bai Long phases. Projectiles use the rendered actors. Cached halo, lights and weapon shadows reduce repeated draws. Combat timing, targeting, hitboxes and damage are unchanged.

Both TypeScript checks, 1,463 Karma tests and the production build passed. Existing Angular, Sass, CommonJS and size warnings remain, including board styles at 13.06 kB against an 8 kB warning budget. Checked Mo Ye’s four contacts, Fei’s five arrow endpoints, Pixi dragon layering and the second Regulus phase including resize to 1280 × 720. Single 8 s opening samples on headless Chromium with GPU disabled at 1440 × 810 measured 33.6 → 43.0 FPS and 51.3 → 47.1 ms p95. Occasional slow frames and overlapping damage numbers remain possible.

## Inventory positioning · Codex · 2026-12-22

Local branch `fix/bag-viewport` includes the local summon archive changes. The last confirmed shared base on `origin/master` is `3812871077ceb462b58e75b4ac9dcccd561585ea`. [Desktop comparison with offsets for 14 routes](reviews/bag-viewport.html). Visual review pending. No merge or deployment.

`HomeBagComponent` opens a native modal so the viewport positions the panel independently of the invoking toolbar. The inventory panel has its own class to avoid Armory's height limit. Home, Island and Account retain their scene zoom. Inventory, equipment rules and saves are unchanged.

## Summon pages and guide · Codex · 2026-12-22

Branch `feature/summon-archive` starts from confirmed `origin/master` at `3812871077ceb462b58e75b4ac9dcccd561585ea`. [Desktop comparison and icon originals](reviews/summon-archive/index.html) includes the first book layout and its reframed replacement. Visual approval is pending. No merge or deployment.

The standard gate, wallet, confirmation and repeat action share the new page artwork. The guide links live rates to a searchable roster, keeps filters visible while the cards scroll and previews duplicate Memory and upgrade costs by starting rarity. The first book nearly touched the sides. Its replacement has an open cover spanning about 70% of the art panel. Run `bash assets/ui/summon-archive/export.sh` with ImageMagick 7 to rebuild the WebPs. Inventory IDs, costs, save data, draw rules, pity and the summon scene are unchanged.

Both TypeScript checks, 1,462 Karma tests and the production build passed. Angular, Sass, CommonJS and component size warnings remain. The guide passed desktop checks at 1024×640, 1280×720, 1440×900 and 1920×1080, including tier links, class filter persistence, Thai search, clearing empty results, scrolling to the last card, all Memory paths and dismissal. The guide does not change hero, wallet or pity state. For paid-mode checks run `node tools/dev/summon-pages-browser.cjs` against a development server with Playwright and Chromium. Set `SUMMON_URL` and optionally `SUMMON_REPORT_DIR` for a new capture directory.

## Constellation and boss icons · Codex · 2026-12-21

Branch `feature/boss-constellation-icons` continues the confirmed `wip/codex-constellation` base at `f27f3a28bdccb34a042f4ac4facd0bf6c705ec65`. [Desktop review with 15 before and after pairs](reviews/boss-constellation-icons/index.html) and [19 new icons](reviews/boss-constellation-icons/icons.png). Pending visual approval.

Two ImageGen boards in `assets/ui/insignia/` supply the four constellation paths, tab, node states, boss ranks, cast types and Regulus lobby icons. Run `assets/ui/insignia/export.sh` with ImageMagick 7 to rebuild the transparent WebPs in `public/ui/insignia/`. The boss guide and combat HUD share cast icons. The artifact panel reuses existing action and currency art. Star connections, HP, cast progress and gameplay rules are unchanged.

Both TypeScript checks, 1,458 Karma tests and the production build passed. Existing Angular, Sass, CommonJS and bundle size warnings remain. Verified star allocation, refund, undo, all three difficulty buttons, the boss guide, artifact lock and all cast states in Regulus and tower floor 20 on desktop.

## Hero constellations · Codex · 2026-12-20

Branch `wip/codex-constellation` continues confirmed `wip/codex-boss-hud` at `3a67e0663a045e168057d078aa0704e3c4674539`. [Desktop screenshots, rules and balance results](reviews/constellation/README.md). Pending visual review.

Hero detail → กลุ่มดาว gives every owned hero six freely refundable points on each of three independent pages. Only the selected page affects combat. The first two ranks of each path give more per point. Orion improves basic attacks and crit, Draco improves skills and BREAK, Scutum mitigates damage and boosts healing received, and Cygnus supports healing, shields and skill cooldowns. Existing gear limits, final BREAK and cooldown caps, base stats, star ascension, battle rating and gauge rules stay intact. Old v6 saves begin unallocated. Malformed pages reset individually during load.

Both TypeScript checks, 1,457 Karma tests, the production build and the starter-team AUTO and TACTICAL smoke simulation on floors 1–20 passed. Existing legacy portrait requests, Angular, Sass, CommonJS and size warnings remain. Verified editing, free reset, undo, page switching, reload and hero switching on desktop. In the separate 2,800-fight comparison, win rates among fully allocated builds spanned 3.75 percentage points across the chosen two teams and five floors.

## Desktop boss HUD · Codex · 2026-12-20

Branch `wip/codex-boss-hud` continues confirmed `wip/codex-artifact-vfx` at `01239af1bdc4edb40d4834ac442e11aed4498ea7`. [Before and after screenshots](reviews/boss-hud/README.md). Pending visual review.

The desktop Ring HUD shows a segmented HP meter with current and maximum HP, percentage, phase and status. BossPlateComponent and the marker over the caster share the cast name, countdown and color. Interruptible casts are cyan, unstoppable casts orange and breakable casts violet with separate gold BREAK progress. Only the featured spell leaves the general alert list. Regulus combines both seals, follows the active caster and displays the barrage lane. Combat, progression, compact HUD layout and live banners are unchanged. A separate Mirelle idle study was provided for review outside the game.

Both TypeScript checks, the 1,446-spec Karma run and the production build passed. Karma requested missing legacy test portraits. Existing Angular, Sass, CommonJS and size warnings remain. Checked desktop tower floor 20 and Normal Regulus in Chromium.

## Artifact effects · Codex · 2026-12-20

Branch `wip/codex-artifact-vfx` continues confirmed `wip/codex-corrupted-tower` at `20129fb1e98d2ed9c39ffdb3d83771fda5bb6ee3`, including both chapters and the latest verified `origin/master` at `6aedd2750c7bffe3b7a963750ea1330be323dfc6`. [Comparison, video and regeneration instructions](reviews/artifact-vfx/README.md). Pending visual review.

Rebuilt the twelve equipped Artifact effects using original Canvas drawings in `tools/sprites/relics.cjs`. PixelFX supplied timing references only. Combat values, trigger logic, icons and saves are unchanged. The lab and battle use the same `relicFxName`, placement and attachment metadata. The meteor stays at its impact point. The battle loader requests equipped effects alongside hero strips. Run the generator with Node and @napi-rs/canvas, then `npm run sprites:optimize`.

Both typechecks and all 1,442 tests passed. A Karma run logged a Pixi chunk fallback. Desktop checks verified all twelve trials in the DOM lab, five selected strips on a production tower load, and active effects in a separate Pixi fight on F13. All 288 WebP frames have clear edges. Production build passed with existing budget, Sass, Angular and CommonJS warnings.

## Corrupted · Tower 11–20 · Codex · 2026-12-19

Branch `wip/codex-corrupted-tower` combines confirmed `origin/master` at `6aedd2750c7bffe3b7a963750ea1330be323dfc6` and the first chapter from `wip/codex-goblin-tower` at `d43b075efed48594c70e89c93db46d8ce18230d3`. [Desktop comparison, layered map video, simulations and regeneration steps](reviews/corrupted/README.md). Pending visual review.

Both difficulties now cover 20 floors. F10 Normal still unlocks Nightmare. Existing F10 saves can enter F11 without migration. The level cap stays at 10. F11–20 Normal first clears grant skill tomes and breakthrough stones alongside EXP. Repeat clears give EXP. The existing Universal Memory total is unchanged. Difficulty remains provisional. In eight Nightmare trials the starter team struggled with F11 in tactical mode and F20 in both modes.

Two four-plane maps use the existing tower camera. The six reserved enemies return alongside Blister Beetle, Sicklehorn (elite, F13) and Hollow Maw (boss, F17). Forest Oblivion closes F20. ImageGen pose grids are packed by `corrupted.py` and `grid_sheet.py`. Run `corrupted_fx.py` for eight effects. The desktop HUD wraps simultaneous warnings below the goal. Fullscreen clipping prevents corner-control focus from scrolling into the blurred backdrop. Both typechecks, 1,441 tests and the production build passed with existing build warnings.

## Thorncrown · Tower 7–10 · Codex · 2026-12-19

Branch `wip/codex-goblin-tower` continues verified `origin/master` at `2c9e373b987b71521b3a89b8be9b63f0ea07ab77`. [Desktop captures, source art, simulation results and reserved roster](reviews/thorncrown/README.md). Pending visual review.

F7 now ends with Goblin King. Briar Guard and Spore Seer protect the path to Elder Treant on F10. ImageGen poses and a PixelLab hammer swing are packed by `tools/sprites/forest_arc/goblin_court.py`. Run `goblin_fx.py` and the sprite optimizer after art edits. Six former late enemies stay registered including Forest Oblivion. No new floors, reward or save changes. The optimizer pruned the unused optimized fo-p2-loop copy. The source and existing activation-strip loop remain. Both typechecks, 1,436 tests and production build passed. Review Nightmare scaling later. The starter party at level 10 with profile E lost every F8–10 Nightmare sample.

## Premium hero detail and artifact reliquary · Claude · 2026-12-18

Branch `wip/claude-premium-hero-artifact` starts from confirmed `origin/master` at `2c9e373b987b71521b3a89b8be9b63f0ea07ab77`. [Before and after at 1440×900 and 1280×720](reviews/premium-hero-artifact/README.md). Pending visual review.

Desktop restyle only, in Gilded Ember tokens. The hero detail folio and the artifact dialog share an engraved gold double edge with filigree corners (`g.filigree`, `g.engraved` in `shared/_gilded.scss`). The hero page adds a centred name plate over the gilded divider with one foil sheen on load, gold stat roundels with Cinzel numerals, and a tab spine (`hero-detail-premium.scss`, second style URL). The reliquary adds a ring medallion header, currency plates, capsule controls with a burgundy primary action, an engraved ring around the selected relic, the shared star art and gold pity bars. Fixes overlapping inventory cards with `grid-auto-rows: max-content`. Relic hues and tier rims, data, saves and gameplay are unchanged. App and spec typechecks, the 13 affected specs and the production build passed (initial bundle 984.49 kB). Follow-up 2026-12-19: artifact actions are grouped into a full-width equip button, a พัฒนา group (enhance, reroll) and a จัดการ group (lock, salvage), each card with a cost chip and the reason it is disabled; header wallet and star filter are grouped too.

## Regulus · Front-facing portrait · Codex · 2026-12-19

Branch `feature/regulus-emperor-portrait` continues confirmed `origin/feature/regulus-lobby` at `eb54a640f43909dea035735e7ba7eb1dac19f6a4`. [Character reference and desktop comparison](reviews/regulus-portrait/README.md). Pending visual review.

The desktop lobby now loads a separate square portrait with a soft glow on the crown and eyes. All effects respect reduced motion. Combat still uses the original cut-in. Production build, both typechecks, 1,432 tests and desktop spot checks passed, including switching to Nightmare and opening and dismissing the boss guide.

## Artifact dungeon lobby · Codex · 2026-12-19

Branch `feature/regulus-lobby` continues confirmed `origin/wip/codex-regulus-skyvault` at `e483e2f712e4f8ad06d12e9084b077638d308420`. [Desktop comparison and states](reviews/regulus-lobby/index.html). Pending visual review.

At 1024 px and above, `/regulus` uses the shared collection header and the emperor illustration, a difficulty and loot panel, the current team and separate guide and drop dialogs. From this lobby, `/team?from=regulus` returns here via the formation header. Difficulty persists in memory until a full reload. Weekly milestones and bonus weights now come from the same tables in the reward rule and UI. No odds, save schema or combat changes. The compact layout is retained. App and spec typechecks, 1,432 tests and the production build passed. Desktop checks include empty and full teams, weekly limits, the armory and starting Nightmare.

## Regulus vault · Codex · 2026-12-18

Branch `wip/codex-regulus-skyvault` builds on confirmed `origin/wip/codex-regulus-twin-seals` at `4a5ad40dcb4052aa4b5ab62b13a96a47f2e75d11`. Pending review. [Desktop captures and 120 AUTO runs](reviews/regulus-vault/README.md).

The closed treasure vault has a floating throne and two ground seals at depths 2 and 4. Basic attacks launch a weapon out of its gate and recall it. Imperial Barrage combines the gates and locks the busiest lane, breaking ties with battle RNG. The engine checks current occupants as each weapon lands, at most one hit per hero. A released barrage survives the loss of one seal and ends on phase change or death. Weapon variants use visual RNG. Total HP and loot are unchanged. App and spec typechecks, 1,429 tests and production build passed. Desktop Normal reached victory and awarded one weekly clear.

## Regulus twin seals · Codex · 2026-12-18

Branch `wip/codex-regulus-twin-seals` builds on confirmed `origin/fix/regulus-arena` at `a5e64772e4399b615ddd2dfce7eae5c353997c8a`. Pending review. [Desktop captures and AUTO results](reviews/regulus-twin-seals/README.md).

The left-facing staircase has two stationary targets at depths 0 and 2. Only one runs the emperor's AI. Breaking its seal cancels the current action and transfers cooldowns to the other target. A spent ruby cannot be targeted until both seals reach half HP. The shared transition restores both targets as energy seals. Both must die for victory. Total HP and loot are unchanged. Both kill orders are covered in all tiers. App and spec typechecks, 1,426 tests and the production build passed. Desktop Normal verified through one weekly clear. The AUTO sample changed substantially for B on Hard and F on Nightmare.

## Regulus arena · Codex · 2026-12-18

Branch `fix/regulus-arena` builds on confirmed `origin/wip/codex-artifacts-phase4` at `0939446e1ff05bce6f7251dc40b50fe9cf3b7287`. Pending review. [Desktop comparison and 120 simulation runs](reviews/regulus-arena/README.md).

The boss HP track fills the title row. The hall meets the top lane at floor level. The ruby seal remains the combat target. Persistent portals launch copies of weapons toward drawn hero positions, with separate cast cues for Royal Lance and Treasury Rain. At half HP, Regulus alone uses `holdDuringTransition` to defer new actions during the 2.25 s phase shift. Damage coefficients and loot are unchanged. App and spec typechecks, 1,423 tests and production build passed.

## Artifact Phase 4 · Regulus · Codex · 2026-12-15

Branch `wip/codex-artifacts-phase4` builds on confirmed `origin/fix/initial-bundle-labs` at `20b014fa5e73201fdf97674df68f434ac8b55040`, which contains the pending Artifact phases and includes master. Pending review. [Rules](ARTIFACT_SYSTEM.md) and [desktop comparison](reviews/artifact-phase4/README.md).

The weekly menu at `/regulus` launches `/battle?raid=normal&go=1` (also hard and nightmare). Keep this separate from daily farm and sweep tables. The local save tracks three Monday-based wins across tiers. Regulus uses the DOM board with a ground seal and a projected canvas at the throne. The six 256 px rows under public/regulus are idle I/II, transition, hurt I/II and defeat. Gameplay uses engine events. The new encounter stats are provisional. No existing hero or dungeon tuning changes.

## Initial bundle fix · Codex · 2026-12-14

Branch `fix/initial-bundle-labs` includes the confirmed `origin/wip/codex-skill-lab` base `7d389893324c3cdaaf398d122bdb507787ba09f9`. Pending review. The Angular production build exceeded the unchanged 1 MB initial limit by 17.58 kB. The two lazy lab pages now load the shared lab styles through their common header. Keep the header on both pages and the stylesheets in cascade order. Forge reuses the selected row from the same computed list for all four bindings.

Production build passed at 984.26 kB initial (203.83 kB estimated transfer) with Node 24.22.1, npm 11.9.0 and an output path on temporary storage. Chromium checked the production files at 1440×900 on both lab routes and Forge enhancement, including Aren's five contacts. App and spec typechecks and 1,417 Karma tests passed. No budget, dependency, deployment or combat changes.

## Skill room · Codex · 2026-12-14

Branch `wip/codex-skill-lab` builds on the confirmed `origin/wip/codex-artifact-edges` base `2a87ab3e8eb55adbb0db70432d5454de304dcb33`. [Desktop comparison and test instructions](reviews/skill-lab/README.md). Pending user review.

`/sprite-lab` runs all four hero actions through isolated BattleEngine samples, including Aren’s five strike clips and basic projectiles. Separate Artifact trials prepare counters, HP, allies or an incoming hit. The passive still comes from combat events. GM diagnostics and placement are collapsed. No save changes or gameplay balance edits. App and spec typechecks and all 1,417 Karma tests passed. Chromium checks covered Aren on DOM and Pixi, one target, Mirelle’s projectile, Thunder Eye, Dawn Bell and an Elder Treant skill.

## Artifact icon edges · Codex · 2026-12-14

Branch `wip/codex-artifact-edges` includes the lustre work verified at `origin/wip/codex-artifact-lustre` e33828f284ea56106bf5977f6accdfa820ea5a8f. [Desktop review](reviews/artifact-edges/README.md).

Replaced the 4★ and 5★ eye, bell and star WebPs with isolated art and clear gutters. Kept 3★ and gameplay unchanged. App and spec types and 1,402 Karma tests passed before the final bell handle artwork revision. Rechecked all nine variants in Chromium at 1440×900 after straightening the 5★ shaft.

## Artifact backgrounds · Codex · 2026-12-14

Branch `wip/codex-artifact-lustre` includes Phase 3 verified against `origin/wip/codex-artifacts-phase3` at `ecda590c3f4337ec7ea7eb20a04a9177685536ae`. [Desktop comparisons](reviews/artifact-lustre/README.md).

The armory dialog uses a palette per relic kind for inventory cards, displayed items, fusion targets and materials. Tier rims remain distinct. Motion respects reduced-motion preferences. No gameplay changes. Verified both TypeScript projects, 1,402 Karma tests, and Chromium selection for all 12 families, equip, reload, reforge and reduced motion. Pending visual review.

## Artifact Phase 3 · Codex · 2026-12-14

Branch `wip/codex-artifacts-phase3` includes Phase 2 verified against `origin/wip/codex-artifacts-phase2` at `0c12773fc264c66ce785ea4f9125e47e7c128e14` over master 9686e7bd. [Desktop comparison and collection](reviews/artifact-phase3/README.md) · [Mechanics](ARTIFACT_SYSTEM.md).

Twelve families, 36 inventory illustrations, 9 new passives and 9 new 24-frame strips in tools/sprites/relics.cjs. The development armory grant adds 36 items. The 6×2 target picker uses 30% / 25% for 4★ / 5★ with the original 5 / 8 guarantees. No boss drops yet. Trigger choices and values remain provisional. Consider the infrequent hourglass and lantern triggers in balance testing.

App and spec types, 1,402 Karma tests, npm run sim -- 5, and 120 equipped battles passed. Chromium checked 1440×900 and 1024×768, including reload, reforge and Pixi presentation. Ran sprites:optimize and preserved the unrelated fo-p2-loop asset using the Phase 1 temporary dump override. No deployment.

## Artifact Phase 2 · Codex · 2026-12-14

Branch `wip/codex-artifacts-phase2` includes Phase 1, verified against `origin/wip/codex-artifacts-phase1` at `f79a8c36dae15284858c277a1dfd6cdd3b7a11dd` on top of master 9686e7bd. [Desktop comparison](reviews/artifact-phase2/README.md) · [Rules](ARTIFACT_SYSTEM.md).

The armory panel now filters by star and main stat, shows actual hero totals for swaps, upgrades and rerolls, and identifies team conflicts. Fusion displays removable material slots, blockers, pity and odds before confirmation. The save format, combat rules, dev grant and rates are unchanged. Desktop inventory, reroll, reload, reforge and salvage were checked in Chromium. App and spec typechecks and all 1,392 Karma tests passed. Pending visual review. Additional families and weekly drops remain future work.

## Artifact Phase 1 · Codex · 2026-12-14

Branch `wip/codex-artifacts-phase1` started from confirmed `origin/master` at `9686e7bd27b17152d80270d0eb02c34cc0a86cd7`. [Rules and scope](ARTIFACT_SYSTEM.md) · [Desktop comparison](reviews/artifact-phase1/README.md).

Open the armory Artifact slot or `/armory?tab=artifacts`. Development builds with bagTestSeed can grant nine test items and materials. No production drops or gold costs yet. Three families support equip, party uniqueness, enhancement, reroll, salvage, fusion, pity, saves and combat effects. Tuning is provisional. The three-family wish chance is 50%. Two different 5★ materials force the third family. When loading a formation the first copy wins and extra copies move to the bag.

App and spec typechecks, 1,389 Karma tests, desktop inventory flow, `npm run sim -- 5` and 50 equipped battles passed. The latter emitted 95 pearl, 16 shield and 71 chalice events. Use `tools/sprites/relics.cjs` for the three strips. Ran sprites:optimize and preserved the unrelated legacy fo-p2-loop outputs using a temporary dump override. Next steps include UI polish, additional families and the weekly boss.

## Yue Zheng · Crimson Bastion — Codex, 2026-12-14

Branch `wip/codex-yue-crimson` starts from confirmed `origin/master` at `8daaf0c95f0bbdd5520407fd2aab6f4a3395ffec`. [Desktop capture comparison](reviews/bastion-vfx/crimson/compare.jpg).

- The approved ImageGen burst and procedural particles are baked into five strips. The 48-frame armor cycle plays twice after a 320 ms delay and fades over 380 ms. The two layers and the separate S1 aura are each 1.5 cells wide.
- [Height adjustment](reviews/bastion-vfx/crimson/height.jpg) keeps the same footprint and angular speed. Only the ultimate armor gains height and larger plates. S1 and the impact are unchanged.
- Both casts grant taunt_guard. The board suppresses its S1 cloud only on the unit with active ultimate armor. The status still appears in the playback log. Combat and ally shield effects are unchanged.
- The optimizer normally prunes the unrelated legacy fx-fo-p2-loop entry. Retained that entry in this branch using a separate optimizer dump.
- App and spec typechecks passed. Chromium passed 1,378 specs. Pixi measured each aura at 129.375 px with an 86.25 px cell.

## Garrick · Hold the Gate — Codex, 2026-12-14

Branch `wip/codex-garrick-wings` starts from confirmed `origin/master` at `8daaf0c95f0bbdd5520407fd2aab6f4a3395ffec`. [Desktop comparison](reviews/bastion-vfx/garrick-iron/compare.jpg).

- Garrick now summons an iron fortress behind him. Four silver and blue shields rise above it at activation. Gate Stance renders the rear and side shields with flame motes, while Gate Ward covers the front on Garrick and protected allies. Buff widths remain 1.5 and 1.1 cells. Only the Ultimate visuals changed.
- App and spec typechecks and 1,376 Karma specs passed. Checked the charge, activation, both status loops and expiration in desktop Pixi.
- The optimizer normally prunes the unrelated legacy fx-fo-p2-loop entry. Preserved it using an augmented optimizer dump. Yue Zheng’s separate branch also edits the same atlas and developer notes.

## Tower battle parallax — Codex, 2026-12-13

Branch `wip/codex-tower-parallax` started from confirmed `origin/master` base `05fd4b1ed8f22bd27d93b3e7d239b5a5de10b0b9`. Review this branch separately before merging.

- All three tower themes use four cropped layers driven by the existing board camera. No changes to the engine, lane sizing, floor selection or balance.
- Rebuild with `node tools/backgrounds/tower-layers.mjs` and ImageMagick. Original indexed maps remain unchanged. [Desktop screenshots, camera sweep and wave check](reviews/tower-parallax/README.md).
- Regression coverage in `battle-fullscreen.spec.ts` checks depth order, fractional movement, repeat distance and preload scope.

## Desktop tower portal — Codex, 2026-12-13

- `fix/tower-smooth-portal` starts from confirmed `origin/master` at `8daaf0c95f0bbdd5520407fd2aab6f4a3395ffec`. [Desktop comparison and video](reviews/tower-portal/README.md).
- Desktop challenge and replay use a 2.85 s camera move. The approach overlaps the dive and the renderer blends adjacent frames at 384 px before scaling. Reduced motion skips the transition.
- The selected portal and its seal carry the color. Boss floors use violet-black and Nightmare takes precedence with crimson. The painted tower keeps its original colors in the warp. Rebuild each atlas with `tools/vfx/tower_portal.cpp` using normal, boss or nightmare.
- The climb menu pauses during the warp and becomes hidden at 900 ms, after the canvas background is opaque. Cancelling navigation restores the menu. The tower edges are feathered once at image load.
- The selected atlas is decoded with createImageBitmap before drawing, with a fallback for browsers without bitmap support. The renderer discards stale bitmaps when switching floors. Devices reporting up to four CPU cores use a maximum backing canvas of 1152 × 720.
- Both typechecks and all 1,377 Karma specs passed in Chromium with extended connection timeouts. Checked normal F1, boss F7, Nightmare F10 and reduced motion F2 against the original BattleEntry route. The silent 48 fps clip samples the camera timeline at fixed intervals. In two real F7 clicks, headless Chromium drew 84 and 87 canvas frames over 2.85 s. There was still a 314–496 ms gap between the first two draws on the two-core test host.
- The original Pixi worker queue could starve two early sprites during cold entry on a 3-core browser. The shared preload now caps parallel Pixi work at its pool size, up to the existing limit of 6. Same per-file timeout, completion checks and retry UI.

## Aegis Sentinel skill presentation — Codex, 2026-12-13

Branch `wip/codex-aegis-sentinel-vfx` is based on confirmed `origin/master` base `05fd4b1ed8f22bd27d93b3e7d239b5a5de10b0b9`. Review separately before merge.

- New Guard, Judgement and Lance VFX and an eased stance return for Aegis only. The actor sheet, skill definitions, Break rules, gameplay timings, hit areas and other guardians are unchanged.
- S2 follow-up to confirmed branch tip `0d42bb93` starts the contact pose on activation, emits three taller pillars 30 ms apart and adds a ring of debris. The floor pivot stays at the warning location. See the [side-by-side replay](reviews/aegis-sentinel/judgement.mp4).
- See [desktop comparisons, video and bake instructions](reviews/aegis-sentinel/README.md). The offline VFX build uses `@napi-rs/canvas@0.1.100`. The optimizer's unrelated removal of the Forest Oblivion loop was excluded.
- App and spec typechecks and 1,341 Karma tests passed. Coverage includes interrupted Guard, broken Lance, cast timing, contact placement and return motion.

## Jadecrest Guardian skill presentation — Codex, 2026-12-13

Branch `wip/codex-jadecrest-vfx` starts at confirmed `origin/master` base `05fd4b1ed8f22bd27d93b3e7d239b5a5de10b0b9`. The previous Aegis presentation branch is separate.

- All three Jadecrest tiers share the new effects. Stomp charges both paws, Pounce restores the original crystal burst with wider ground waves and Roar sends five open rings from the muzzle. The supplied actor and combat rules are unchanged.
- [Desktop comparison, clip and rebuild notes](reviews/jadecrest/README.md). The offline bake produces 13 strips with 414 frames. Runtime assets grow by 6,428,635 bytes over the master base. The unrelated Forest Oblivion loop is preserved.
- Regression coverage checks the mirrored Stomp footprint, ground and paw layers, warning loop, flight timing, landing alignment and mouth charge. App and spec typechecks and all 1,340 Karma tests passed.

## Solar Oculus VFX and SFX — Codex, 2026-12-13

- Branch `wip/codex-solar-oculus-vfx-sfx` starts at confirmed `origin/master` base `05fd4b1ed8f22bd27d93b3e7d239b5a5de10b0b9`. Awaiting review.
- Preserves the original eye anchor, floor warnings and combat timings. The release effects use the original four strips with new animation and a charge halo behind the boss.
- Rebuild with `node tools/sprites/solar_vfx.cjs`, `npm run sprites:optimize` (retain `fx-fo-p2-loop`) and `python3 tools/audio/solar_sfx.py`.
- BattleComponent triggers the nine Web Audio cues on actual events. Break fades any pending Solar sources and removes the cast effects.
- [Desktop comparison and gameplay with audio](reviews/solar-oculus/README.md). App and spec typechecks passed. Karma passed all 1,340 tests with extended browser heartbeat timeouts.

## Bai Long and Kael · Ultimate VFX — Codex, 2026-12-13

Branch `wip/codex-bailong-kael-ult` starts at the verified `origin/master` base `05fd4b1e`. It contains the approved White Dragon animation and the redesigned Ashen Rupture X wave. Kael’s earlier charge work remains on `wip/codex-kael-ult-charge`. The hero sheets, kits and combat events are unchanged.

- [Bai Long in Sprite Lab](reviews/bailong-kael-ult/bailong-comparison.mp4) · Run `python3 tools/sprites/bailong_ult_vfx_bake.py`, then sync the ten phase definitions to the JSON. The front layers already contain bloom and use the unfiltered Pixi containers.
- [Kael in Sprite Lab](reviews/bailong-kael-ult/kael-comparison.mp4) · Run `python3 tools/sprites/kael_ult_xwave.py`. The 32 frames preserve 12 cells per second.
- Run `npm run sprites:optimize` after either bake. Keep the unrelated `fx-fo-p2-loop` assets. The timing and mirrored travel checks are in `fx-clip.spec.ts`.

## Kael · Ultimate charge — Codex, 2026-12-13

Branch `wip/codex-kael-ult-charge` starts from the verified `origin/master` base `05fd4b1e`. Only the charge art and its playback changed. The first slash trail still begins at 860 ms and the X wave launches at 1400 ms.

- Rebuild the two strips with `python3 tools/sprites/kael_ult_charge.py` after any legacy Kael Ult bake, then run `npm run sprites:optimize`.
- `kl-ult-charge` runs behind Kael from 260 ms. The foreground `kl-ult-orbit` starts 90 ms later and repeats twice before fading. The binding and timing checks live in `ashen-vanguard.spec.ts` and `fx-clip.spec.ts`.
- [Review the desktop Pixi capture](reviews/kael-charge/kael-charge.mp4) at full speed followed by a quarter-speed replay of the charge.

## Elira and Lucien skill VFX — Codex, 2026-12-12

Branch `wip/codex-elira-lucien-vfx` starts at fetched `origin/master` `05fd4b1e`. Other VFX branches are separate. The sync metadata below remains unchanged.

- Use `tools/sprites/hearth_miracle.py` for the 18 current skill strips. Run the optimizer and retain the existing unrelated `fx-fo-p2-loop` output.
- The six skills keep the combat kit and character animation timings. The lab now previews the actual protected ally, link and staggered wave arrivals.
- Desktop comparisons and recording instructions live in `docs/reviews/hearth-miracle/`.
- App and spec typechecks passed along with all 1,341 Karma tests. Checked all six Pixi effects at desktop DPR 2 and the two 40 fps comparisons.


## Fei — charged five-arrow split, Codex, 2026-12-12

User replaced five rapid releases with kneel/charge → ONE release at 1.60 s. `repeat.count=5`, `gap=0`, `retarget=RANDOM` and one DAMAGE marker use the existing engine to spawn five arrows together, including all five on a lone survivor. Per-arrow damage remains 0.65 and total clip length remains 2.15 s; this explicitly changes the release timing. Runtime pose `seq` removes the four redraws and reuses the original atlas. New charge VFX include an ImageGen eight-frame body aura split into rise/back/front layers, bow-tip charge and split flash; `tools/sprites/fei_ult_charge.py` builds the assets, then optimize. `FxDef.flightArc` drives shared Pixi/DOM fan paths; `muzzleFacing="caster"` keeps targets behind the shooter on the same bow tip. Random volleys now use actual engine playback in the sprite lab. Validation: app/spec types, 1,344 Karma tests, real Pixi/DOM browser checks and 12 team smoke battles pass. Review: `docs/reviews/fei-ult-charge/`. Branch `wip/codex-fei-ult-charge` from `origin/master` 05fd4b1e. Mirelle's earlier task remains on its separate pushed branch. No new confirmed canonical-local sync point is claimed.

## Garrick and Yue Zheng bastion VFX — Codex, 2026-12-12

Branch `wip/codex-garrick-yuezheng-vfx` continues the 3★ VFX review based on `05fd4b1e`. Mirelle, Fei, Han and Nyra remain on separate branches. The latest request replaces the similar gold palettes, line effects and Han-like mountain.

- Garrick uses a winged silver lion, sapphire flames and feathers. Yue Zheng uses a coiling vermilion dragon, jade pearl, drifting clouds and maple leaves. Both S1 crests render behind the heroes. Only the leaves project beyond Yue Zheng's shield. Status ownership, skill timings, S2 and balance are unchanged.
- The 15 strips come from `tools/sprites/bastion_vfx.py` and two ImageGen plates in `assets/generated/bastion-vfx/`. The atlas retains the unrelated `fx-fo-p2-loop` output.
- Current clip, screenshots, reproduction steps and earlier comparison links are in `docs/reviews/bastion-vfx/guardians/`. Canonical-local sync metadata farther down still applies.


## Han — floating stone Iron Body / spirit-mountain Ultimate, Codex, 2026-12-12

S2 now loops physical faceted rocks around Han with rising earth dust while `iron_body` is active. Ultimate main is a newly generated painted rock massif with gold-lit fissures, code-animated ground rise, debris and shock rings; it settles into a matching status-owned ward, replacing the old mountain outline. New source: `assets/generated/han-stone/spirit-mountain.png`; bake `python3 tools/sprites/han_stone_vfx.py`, then optimize. Three new strips replace S2 aura / Ult main / Ult ward. The original character, kit values, durations and event timings are unchanged. The sprite lab now uses actual-engine playback for self status skills and includes their complete durations / expiry, rather than previewing fake hits or leaving a six-second buff stuck at the old short replay endpoint. Review: `docs/reviews/han-stone-vfx/`, browser runner `tools/dev/han-stone-browser.cjs`. Branch `wip/codex-han-stone-vfx` starts at origin/master 05fd4b1e; prior Mirelle / Fei work remains on separate pushed task branches. No new canonical-local sync point is claimed.


## Mirelle ice VFX — Codex, 2026-12-12

User requested S2 ground ice eruption / shatter and an elaborate held ice domain inspired by this game's Mordrienne. New original transparent source plates: `assets/generated/mirelle-ice/`. Bake `python3 tools/sprites/mirelle_ice_vfx.py`, then `npm run sprites:optimize`. Five new independent strips (512×400, ground pivot 256,288): S2 eruption, Ultimate rise, domain loop, collapse, frost fade. New animated snow / low mist presets run in Pixi on the game clock. Continuous loop emitters now last with their owning FX and are removed with it. Domain rises for 800 ms, then holds until the existing authoritative six-second field expiry; death / stage cancellation removes it without an expiry explosion. Kit values, areas, status rules, character clips and cast timings are unchanged. DOM keeps the baked animations; code particles remain Pixi-only per the existing renderer contract. Review assets and browser runner: `docs/reviews/mirelle-ice-vfx/`, `tools/dev/mirelle-ice-browser.cjs`. Validation: app/spec typechecks, 1,339 Karma tests, five strip geometry/alpha checks, and real Desktop browser lifecycle checks pass. Branch `wip/codex-mirelle-ice-vfx`, based on origin/master `05fd4b1e`; this is not a new confirmed canonical-local sync point.

## Mo Ye and Lin Xue skill VFX — Codex, 2026-12-12

Branch `wip/codex-moye-linxue-vfx` starts at fetched `origin/master` `05fd4b1e`. Other hero VFX branches remain independent. No change to character sheets, combat events, targeting or balance. Canonical-local sync metadata below still applies.

- Six skills use 20 tracks. After feedback on `d79734e0`, 12 Mo Ye tracks now use moving blade tips, tapered ink trails and scattered petals. The Ultimate charge wings and all of Lin Xue's tracks are unchanged. Compare the two Mo Ye versions in `docs/reviews/orchid-lotus/moye-comparison.mp4` at half speed.
- Sources are in `assets/generated/orchid-lotus/`. Use `tools/sprites/orchid_lotus.py` for all six skills and regenerate the atlas while retaining `fx-fo-p2-loop`.
- See `docs/reviews/orchid-lotus/index.html` for the side-by-side Pixi recording and timed comparisons, and the adjacent README for how to repeat them. App and spec typechecks, the Desktop capture checks, and all 1,339 Karma specs passed.

## Nyra arcane VFX revision — Codex, 2026-12-12

Branch `wip/codex-nyra-arcane-vfx`, based on fetched `origin/master` `05fd4b1e`; no merge/deploy. This is a separate task branch from the earlier Mirelle/Fei/Han work.
- S2: approved rune untouched; new ImageGen rune-stone trio arranged as seven differently sized emerging stones.
- Ult: rotating purple feet circle, layered purple-black rising smoke/motes through recovery, soft fade; larger crowned sky monolith hovering higher, with matching stone shatter. Existing hit timings, kit and crystal companion lifecycle preserved.
- Source plates + manifest: `assets/generated/nyra-arcane/`. Generator: `tools/sprites/nyra_arcane_vfx.py`. Optimized atlas generated, unrelated `fx-fo-p2-loop` retained.
- Desktop evidence: `docs/reviews/nyra-arcane-vfx/index.html`; reproducible actual-engine captures: `tools/dev/nyra-arcane-browser.cjs`.
- Validation: app/spec typechecks, full Karma **1339/1339**, sprite optimizer and Desktop browser assertions passed.
- Last confirmed canonical-local synchronization metadata elsewhere in this note is unchanged; this branch base is not a new confirmed canonical-local sync point.

## Vaelric and Draeven skill VFX — Codex, 2026-12-12

Independent review branch `wip/codex-vaelric-draeven-vfx` from `origin/master` at `05fd4b1e`. No hero art, balance or combat logic changed. Sprite Lab now samples visible self-buffs until expiry.

- Vaelric’s crimson charge uses matching front and back particles instead of a static bird. The approved A2 straight cuts now build up on the target from 1.92 s, hold through the V5 impact at 3.93 s and fade together by 4.05 s. See `docs/reviews/phantom-dominion/vaelric-a2.mp4` for the 60 fps Pixi capture. The side-by-side gallery covers earlier passes.
- Draeven keeps the revised Blood Debt mist and retaliation. For S2 and Ultimate, the six original painted strips, placements and timings are restored from `05fd4b1e`. The shared generator now only writes S1 for Draeven. See `draeven-blood.mp4` and `counter.webp` in the gallery directory.
- Generation and review instructions are in `docs/reviews/phantom-dominion/README.md`. Vaelric uses the source art in `assets/generated/phantom-dominion/`. Draeven S2 and Ultimate use source art from `assets/heroes/Draeven/vfx/`.
- Check the two MP4 comparisons and the separate Blood Debt counter sprite. Stationary targets in Sprite Lab cannot trigger the retaliatory hit.
- Regression coverage is in `sequence-fx.spec.ts`, `fx-clip.spec.ts` and `skill-review.spec.ts`. Review before merging.

## Softer UI cues — Codex, 2026-12-13

- Branch `fix/audio-soft-ui` starts from confirmed `origin/master` at `05fd4b1ed8f22bd27d93b3e7d239b5a5de10b0b9`.
- Tap, dialog open and dialog close now use original fantasy plucks and quiet chimes in WebM and MP3. Rebuild with `RUNTIME_DIR=public/sfx bash tools/audio/build_ui_sfx.sh --soft-only`.
- Chromium decoded all six shipped files. The masters run 105, 300 and 245 ms. Both TypeScript checks and all 1,338 Karma tests passed.

## Yue Zheng painted rework — Claude, 2026-12-09

The user sent new Yue Zheng sheets in iloveimg-compressed_34.zip. They are stored in `assets/heroes/YueZheng/`; do not edit them.
- `python3 -I tools/sprites/yuezheng_v2.py` bakes the new atlas: 28 × 8 cells of 260 × 170, not pixelated.
- The old VFX are re-timed, and the S1 / S2 offsets are moved to the new shield.
- Timing: S1 0.92 s, S2 0.64 s, Ult 2.09 s (contact at 1.45 s).
- The kit is unchanged. There was no new UI art in this set.
- Run `npm run sprites:optimize`, then restore `fx-fo-p2-loop`.

## Tang Xun painted rework — Claude, 2026-12-09

The user sent new Tang Xun sheets in iloveimg-compressed_33.zip: idle, run, hurt, death, basic attack, S1, S2, portrait, banner and cut-in. They are stored in `assets/heroes/TangXun/`; do not edit them.
- `python3 -I tools/sprites/tangxun_v2.py` bakes the new atlas: 63 × 8 cells of 260 × 170, idle body 78 px, not pixelated. It also writes the portrait and banner.
- The Ult row uses the approved v7 timeline (`docs/timelines/tangxun/ult-v2-sync.md`). The storm `tx-ult-main` has `delayMs` 200.
- Basic attack: 0.63 s, knife released at 0.22 s.
- S1: the last frame is held for 0.28 s, then the knife is released at 0.70 s (user request).
- S2: three fast throws at 0.23, 0.46 and 0.73 s.
- The old VFX are kept, and the kit is unchanged.
- The cut-in now uses the baked plate `ui/cutins/tangxun-cutin.webp`.
- Run `npm run sprites:optimize`, then restore `fx-fo-p2-loop`.
- Branch `claude/practical-archimedes-ulifau`, not merged.

## Tang Xun Ult v2 timeline recorded — Claude, 2026-12-09

The user approved preview v7 and asked for the timeline sync to be saved. It is recorded in `docs/timelines/tangxun/ult-v2-sync.md`. The sources, the bake script, and the review clips are committed. The game itself is unchanged, and the full rework has not started. The open problems are listed in that document.

## Mo Ye rework — Claude, 2026-12-09

New painted Mo Ye motions (`assets/heroes/MoYe/`, `tools/sprites/moye_v2.py`, atlas 33 × 8 of 260 × 200). Old `my-*` VFX kept and re-timed; ult has no leap now (aura at body height). Kit unchanged. Karma 1324/1324. Branch `claude/practical-archimedes-ulifau`, not merged.

## Nyra — Ashen Apprentice + Raven cut-in — Claude, 2026-12-09

New hero `nyra` (2★, existing Mage class, on the starter bench). The user's sheets are in `assets/heroes/Nyra` (do not edit). `basic_attack.png` and `skill1.png` are the same file.
- `python3 tools/sprites/nyra.py` bakes the atlas and UI art.
- `python3 tools/sprites/nyra_vfx.py` draws her weapon, the floating Amethyst Crystal, in code, plus 13 VFX strips.
- Run `npm run sprites:optimize` afterwards, then restore `fx-fo-p2-loop`.
- The crystal is played by the new generic companion controller (`battle/render/companion.ts`, `SheetDef.companion`). Data-driven clip windows take it off the owner and bring it back. A safety timer covers interrupts, death disables it, a revive restores it, and a wave change clears it. `FxDef.followLag` adds a Pixi-only trailing follow.
- S1: the crystal is the projectile, one hit, 200 %.
- S2: 2 × 2 eruption, one hit per enemy, 160 %.
- Ult: a giant crystal descends; one impact, 300 / 200 % ADJACENT_8.
- Values are provisional. Spec: `ashen-apprentice.spec.ts`.
- Raven's cut-in is added. His Ult's Thai name now matches the art: ขวานพิฆาตทมิฬ.

## Raven — Forsaken Mercenary — Claude, 2026-12-09

New hero `raven` (1★, existing Fighter class, on the starter bench). The user's sheets are in `assets/heroes/Raven` (do not edit). `python3 tools/sprites/raven.py` bakes the atlas and UI art. `python3 tools/sprites/raven_vfx.py` draws 9 crimson VFX strips. Run `npm run sprites:optimize` afterwards, then restore `fx-fo-p2-loop` (see CLAUDE.md).
- S1: two chops, 45 / 55 % of 180 %.
- S2: one sweep, 220 %.
- Ult: one impact, 300 / 100 % ADJACENT_8. The jump is runtime root motion only.
- No cut-in art. Values are provisional. Spec: `forsaken-mercenary.spec.ts`.

## Aren — Swordsman, Golden Omnislash — Claude, 2026-12-05

New hero `aren` (1★, existing Fighter class). The user's sheets are in `assets/heroes/Aren` (do not edit). `python3 tools/sprites/aren.py` bakes the 13-row atlas, portrait, banner and skill icons; run `npm run sprites:optimize` afterwards. The Ultimate uses the generic `SkillDefinition.teleportStrikes` action and a new `clip` battle event: five fast teleport strikes on random enemies and sides (user 2026-12-05: faster timing; tried 7, back to 5). The straight thrust is out of the pool; the 5th strike always closes with the S1 Rising Slash row (`omniFinal`, generic `teleportStrikes.finisher`). Keep that row when S1 is redrawn, each picking one of five strike clips at random, then a return home. Kit values are provisional. The golden VFX exists only as a concept preview (`tools/sprites/aren_ult_vfx_preview.py` → `docs/reviews/aren-omnislash-vfx/`) and is not in the game yet; the preview also shows the golden powered-up form with a flame aura during the strikes. Specs: `golden-omnislash.spec.ts`.

## Bai Long v4 rework — Claude, 2026-12-04

The user's painted Bai Long set replaces the old pixel-art character. Sources are in `assets/heroes/BaiLong/v4` (do not edit). `python3 tools/sprites/bailong_v4.py` bakes the atlas, portrait and banner; run `npm run sprites:optimize` afterwards. The pass covers motions only, so no skill VFX are bound. The trails, crescent and dust painted into the motion sheets remain. The Ultimate is one combo built from both ult sheets: a short charge crouch, a twirl (hit 1), a thrust (hit 2), then a leap and ground slam (hit 3). Kit values and damage weights are unchanged. Based on `origin/master` `ec1b4e8`; not merged.
## Shorter Equipment Hunt — Claude, 2026-12-03

User: daily dungeons with 4 waves took too long; 2–3 waves is enough, and the boss should show up. Only Equipment Hunt had 3–4 waves (Training = timed survival, Ascension = boss duel, Trial = one Echo fight).
- Hunt I–II = 2 waves, III–V = 3 waves with 2–3 reinforcement groups each (was 3/3/4/4/4 with 4–6). The last wave always opens with the Ancient Forge Guardian (`HUNT_BOSS`, `ancient_forge_guardian@alpha_wolf`). Before this the boss walked in as the last reinforcement.
- The three treasure carriers spread over the waves (`toTreasure`: carrier k → wave k % waves). The 3-carrier count, drops and rewards are unchanged. `HUNT_TARGET_TIME` is now 60/75/95/105/135.
- `balance 30 rec --farm=hunt_*` before → after (AUTO): I 82→45 s · II 100→55 · III 135→75 · IV 124→82 · V 186→110. Win rates: I–II 100 %, III 100→97, IV 100→87 (TACTICAL 90), V 23→53 (TACTICAL 17→37). Deaths per run rose (about 1–2). Provisional, not a balance pass.
- Spec in `dungeon-monsters.spec.ts`. That file fails one existing role-variant case when run alone, even before this change; the full suite passes (1244).
## Guild (design B "Guild Keep") — Claude, 2026-12-03

New `/guild` page and a Home main-menu slot "กิลด์" before the Sky Isle. With no guild the page shows found and search side by side. In a guild it shows the hub: guild card, leader notice, weekly goal, recent activity and today's list. Check-in claims on the hub. Donations, the guild shop, the member list and the guild boss show "เร็ว ๆ นี้". No server exists, so other guilds, their members and activity are sample data. Only the player's membership, check-in and guild coins are saved in the optional `GameState.guild`. Founding is free for now. Guild coins are not spendable yet, so the economy is unchanged. Design canvas (claude.ai): Eldervane Guild Screens, artboards B.

## Aurora City on Sky Island — Codex, 2026-12-03

The Aurora City follow-up raises and enlarges both airships on the map. The player ship is about 25% larger and the merchant ship about 22% larger. [Desktop comparison](reviews/aurora-airship-scale/comparison.jpg)

The desktop island route uses the approved Aurora City artwork and the existing eight building IDs. Playwright captures show floor 0 and floor 10, including the separate creature windows. The task branch carries the earlier airship and floating-plaque work that was based on the same master. The confirmed shared master base is `752bdb6e43bd1cfe584add4344da5cfdec6a9c66` with tree `3fd3a1a18ad7fbd05e6ad25149dc888660c6f035`. [Desktop review](reviews/aurora-city/README.md)

## Sky City champagne location plaques — Codex

Sky City uses the selected A midnight enamel plaque with thin champagne filigree. The frame uses nine-slice rendering and the centered names remain live text. The alchemy and dock label anchors allow room for the merchant and neighboring buildings. [Desktop comparison](reviews/sky-city-champagne-labels/comparison.jpg). The merchant moved 48 world pixels east. Plaques float up to 4 screen pixels on staggered phases and respect reduced motion. [Desktop comparison](reviews/sky-city-floating-plaques/comparison.jpg).

## Sky City cleanup — Codex, 2026-12-03

The playable island is Sky City. Legacy classic saves migrate on load and the build excludes the six classic asset packs. The challenge board is retired and the practice link is available from the training grounds. The compact floating labels share the building hit targets. [Desktop comparison](reviews/sky-city-cleanup/comparison.jpg).

## Airship station refresh — Codex, 2026-12-03

The Sky Island dock has 19 ship presets, including three new integrated fantasy aircraft. Moon Court migrates to the redesigned classic, an existing flag carries forward, and each adjustable ship draws its rigging behind its painted parts. The enlarged player ship floats higher, the merchant has a new gilded hull, and both station destinations have matching illustrated covers. [Desktop comparison](reviews/airship-station-refresh/index.html).

## Battle numbers · คมทอง — Codex, 2026-12-03

The battle board and Sprite Lab share compact condensed-italic damage numbers and borderless status labels. Critical hits use an orange-red fill and a local glint. Damage events carry DoT names and reflection or transfer provenance for display. The board gives simultaneous hits stable offsets, preserves the 900 ms visual lifetime, and respects reduced motion. [Desktop reference and game captures](reviews/battle-combat-text/comparison.jpg).

## Shared Home toolbar — Codex, 2026-12-01

The K7 Home wallet, bag, news, mail and menu button now render from one component across Home, all collection headers and the desktop app shell. Island tools and the summon seal balance remain available. [Desktop toolbar comparison](reviews/shared-home-toolbar/comparison.jpg).

## Ascension guardian art — Codex, 2026-12-01

The Desktop Ascension Codex uses one illustrated temple tile and swaps between three guardian banners with the existing guardian selection. Aegis uses the approved upright blue-barrier concept. The three existing arena backgrounds still come from the battle stage data. [Desktop guardian comparison](reviews/ascension-guardian-art/guardian-comparison.jpg).

## Skill Trial art — Codex, 2026-12-01

The Desktop Codex depicts five purple-black shadows in a cursed castle library. The rail tile and the shared Skill Trial I–IV arena use matching library art. The stage still mirrors deployed heroes through the existing Echo rules and rendering. [Desktop lobby comparison](reviews/skill-trial-art/lobby-comparison.jpg). [Desktop Trial III battle comparison](reviews/skill-trial-art/battle-comparison.jpg).

## Equipment Hunt art — Codex, 2026-12-01

Equipment Hunt uses a natural volcanic cavern for the banner, rail tile and Hunt I–V arena. Cyan, violet, emerald, amber and ruby deposits sit in the rock walls. The Codex retains target selection and enemy skill details, and the live arena keeps the floor clear for all three lanes. [Desktop lobby comparison](reviews/equipment-hunt-art/lobby-comparison.jpg). [Desktop Hunt III cavern comparison](reviews/equipment-hunt-art/battle-comparison.jpg).

## Training Ground art — Codex, 2026-12-01

The Desktop Daily Dungeon Codex uses the approved woodland banner and left tile for Training. The banner presents the environment without monster previews. Training I–V share the approved battle map via the regular authored-arena renderer and battle preloader. [Desktop lobby comparison](reviews/training-ground-art/lobby-comparison.jpg). [Desktop Training III battle comparison](reviews/training-ground-art/battle-comparison.jpg).
## Illustrated Home icons — Codex, 2026-12-01

Replaces the remaining functional Home glyphs with a 16-piece generated icon set matched to the existing K7 materials and palette. The asset-backed menu, profile ornaments, wallet, activity badges, bag, news and mailbox share the Home glyph component. Its one-shot sheen plays on pointer or keyboard interaction and respects reduced motion. The original generated atlas is under `assets/ui/home-k7/glyphs/` and individual WebPs can be restored with `python tools/ui/export_home_glyphs.py`. Existing Home button and dialog behavior is preserved. [Desktop before and after](reviews/home-glyphs/index.html).
## Missions emblem and chest art — Codex, 2026-12-01

The desktop Missions page uses new illustrations for the three period emblems and the locked, ready and opened chest states. The ready halo uses the period color, and collecting the chest plays a pulse and particle burst. Summon-page rewards use the canonical page artwork through the shared reward renderer. [Desktop review](reviews/mission-icon-art/comparison.jpg). The original art sheet is in `assets/ui/missions/master.png`.
## Adventure icons — Codex, 2026-12-01

The desktop tower uses illustrated floor seals for Normal and Nightmare, plus locked and reached milestone chests. The dungeon reward renderer uses illustrated Breakthrough Stones I–III, Refined Iron Fragment and sweep gold. [Desktop tower comparison](reviews/adventure-icon-art/tower-comparison.jpg). [Desktop dungeon comparison](reviews/adventure-icon-art/ascension-comparison.jpg). The art source is `assets/ui/adventure/master.png`.

## Battle HUD "C · Cinematic Ring" + Nightmare battle theme — Claude, 2026-11-30

The user had picked layout C on the battle canvas (`BattleCinema.dc.html`) earlier, but it had never been built. It is built now. The user also asked for the Nightmare battle look proposed earlier.

**HUD** (`src/app/battle/ring-hud/`, `app-ring-hud`)
- Used for desktop tower and dungeon fights: `BattleComponent.ringHud()` is `fullscreen()` with a window of at least 1024 × 600. Phones and the lab keep the old card dock (`app-party-bar`, `.hud-top`, `.hud-right`), so the old specs still hold.
- Layout:
  - Top centre: floor plate (`floorTag`, e.g. "NIGHTMARE · FLOOR 3"), a wave track with a diamond marker, wave + mm:ss (red pulse at ≤ 10 s).
  - Under it: a boss plate (name, phase, HP, half mark), else the mode goal, else "กำจัดศัตรู · เหลือ N".
  - Pause: round button top-right (opens the existing Phantom Slash pause menu).
  - Bottom centre: round portraits. Each has a ULT conic gauge, rays and halo plus "ULT พร้อม" when full, S1 / S2 skill buttons on both sides with a cooldown sweep and seconds, a number diamond, a crimson name ribbon and HP.
  - The Blade Trace ring (charge %) sits right of the heroes. AUTO + speed are bottom-right.
- `--ring` = `clamp(64, foot − 52, 96)` px from `fieldLayout().foot`, so the dock stays under the lanes.
- AI modes: the per-slot AUTO / เก็บไว้ / กดเอง chips are gone from the dock. Right-click or Shift-click a skill or portrait cycles the mode, and a small R / M / C tag shows on any non-AUTO slot.
- Classes that clash with global battle styles are prefixed `rh-`.

**Nightmare battle** (only when `nightmare()`; Normal is untouched)
- Field: `.nm-tint` (multiply dark-red gradient), `.nm-veil` (heartbeat red vignette like the tower page) and `.nm-embers` (22 rising embers). All three sit at z 200, under the HUD. Styles in `battle-nightmare.scss`.
- Ring HUD trims turn red (`:host(.nightmare)`).
- Loading screen + BATTLE START opening: `app-battle-entry [nightmare]` → `battle-entry-nightmare.scss`, covering the red-black shade, loader, panels, title text, seam, sparks and chapter. The header reads "ELDERVANE · NIGHTMARE".
- Pause / victory / defeat: `.slash-overlay.nm` gives a darker band, red foil and text, a red tag and a heartbeat vignette.

**Specs**: `ring-hud.component.spec.ts`, plus one case in `battle-nightmare.spec.ts`.

## Missions: daily / weekly / monthly — Claude, 2026-11-30

User asked for a missions page with daily, weekly and monthly missions and rewards, modelled on other games (Seven Knights Re:BIRTH, Epic Seven …).

**Design (7K Re:BIRTH pattern)**
- Every mission is worth 20 activity points. A period's gauge has chests at 20 / 40 / 60 / 80 / 100, and any 5 missions fill it.
- Each mission also pays a small reward of its own. Unfinished missions have a "ไป" shortcut.
- Weekly "log in on 5 days" follows Epic Seven.
- Periods roll over on local time: daily at midnight, weekly on Monday 00:00, monthly on the 1st. Unclaimed rewards are lost on reset.
- Points count on claim, so the gauge fills as you press รับ.

**Data / rules**
- Data: `core/data/missions.ts`. ⚠ Reward amounts are a first pass scaled to this economy; tune them there.
  - Daily 100 pts → 50 gems + 1 astral seal.
  - Weekly 100 → 300 gems + 3 seals.
  - Monthly 100 → 1,000 gems + 1 golden seal + 2 BT stone II.
- Rules: `core/rules/missions.ts` (pure, time injected): `periodKey`, `msToReset`, `recordMission`, `missionBoard`, `claimMission`, `claimChest`, `claimAllMissions`, `missionsReady`.
- Save: `GameState.missions { daily | weekly | monthly: { key, counts, claimed, chests } }` (optional).
- LOGIN counts once a day, so weekly / monthly LOGIN = login days.

**Event hooks**
- `MissionService.record(event, n)` is called by the services after a real action:
  - ProgressionService: BATTLE_WIN, TOWER_WIN, NIGHTMARE_WIN (also counts as TOWER_WIN), DUNGEON_RUN (sweeps count per run).
  - GachaService: SUMMON (heroes pulled).
  - RosterService: POTION (bottles used), SKILL_UP, HERO_GROWTH (breakthrough / star-up).
  - EquipmentService: GEAR_ENHANCE (each successful enhance call), GEAR_CRAFT (items made).
  - IslandService: STATION_COLLECT, MERCHANT_BUY, ALCHEMY (times).
- AppComponent records LOGIN on start. The page records it again after midnight.

**UI** (`/missions`, `pages/missions/`)
- Own header (collection header) at full size, page scrolling (`AppComponent.missionsPage` is in the seal-chrome group).
- Left: period tabs with an emblem, reset countdown, mini gauge and ready badge.
- Right:
  - Gauge card: points, hint, รับทั้งหมด, chest track with reward previews.
  - Mission rows: icon, progress bar, +points, reward, then ไป / รับ / สำเร็จ. Ready rows sort first and claimed rows last.
- Accent per period: daily gold, weekly crimson, monthly violet.
- Entry points:
  - The home menu tile "ภารกิจ" now routes to `/missions`, and its badge is the live ready count (`withMissionBadge`; the menu-button badge counts it).
  - The collection-header menu gained "ภารกิจ" with a count pill.

**VFX** (`missions-fx.scss`)
- Ambient motes, tabs and rows rising in, emblem glow, a sheen running along the gauge fill.
- Chests: ready ones bob and glow with a twinkle; the lid opens with light.
- Ready rows pulse their border. A claim plays a row flash and a floating "+20".
- Chest / claim-all: a burst plus a reward popup.
- Reduced motion turns it all off.

**Specs**: `core/rules/missions.spec.ts`, `pages/missions/missions.component.spec.ts`, home tile, app chrome.

**Row alignment fix** (user: "align ให้พอดีๆ ไม่ยึกยือ"): rows use fixed columns, so every bar, count, points chip, reward and button lines up across rows and tabs:
`56px icon | 1fr title + bar | 64px count | 132px points + reward | 110px action`.
The gauge's points block is a fixed 170 px wide, so the hint starts at the same place on every tab.

## Hero detail: shared top bar — Claude, 2026-11-30

The user asked that the hero page's top menu match the other pages.
- `/heroes/:uid` now draws `app-collection-header` (back, wallet, bag, news, mail, menu) instead of the old app bar.
- `AppComponent.heroDetailPage` is in `ownChrome` and `immersive`, kept out of `lock-screen` (the page still scrolls) and kept under the 75 % `ui-zoom`.
- The header counter-zooms (`zoom: calc(1 / var(--ui-zoom))`) so it is the same size as on the other pages.
- The header spans the full top row (`'head head head'`). The key art now starts at the top of the screen, with a darker top scrim so the header stays readable.
- `.detail` height is `100dvh / zoom` (there is no app bar any more).
- `app-collection-header` gained `backLink` / `backLabel` inputs (default `/home`). Hero detail sends the back arrow to `/heroes`.
- Heading outline: the page title "ฮีโร่" is the `h1`; the hero name became `h2.hero-name` (the not-found message is an `h2` as well).
- Specs: `app.component.spec.ts` (account keeps the app bar; hero detail owns its chrome) and `phase4-pages.spec.ts`.
- `hero-detail.component.scss` is 23.1 kB, close to the 24 kB error budget: split it before adding more.

## Tower Nightmare + dark red-black tower — Claude, 2026-11-30

User spec `docs/TOWER_DIFFICULTY_SPEC.md` (copied as given, status Draft). Also asked for a switch on the tower page and a dark red-black tower theme.

**Modes**
- Normal = unchanged: `STAGES`, `TOWER_REWARDS`, `cleared`.
- Nightmare = the same F1–F10 scenes and waves with a per-floor enemy scale.
  - Opens after Normal F10 (`NIGHTMARE_UNLOCK_FLOOR`); its floors then open one by one.
  - Own progress: `GameState.nightmareCleared` (optional; v6 saves load).
  - Recommended level is 10 on every floor.
- Rules: `core/rules/tower-modes.ts` (`topFloor`, `nightmareStage`, `completeNightmareRun`, `nightmareRewardBreakdown`).
- Data: `core/data/tower-nightmare.ts`.

**Enemy scale**
- New `StageDef.difficultyScale` multiplies every enemy (data-driven monsters and legacy templates) on top of `monsterTuning`.
- It is a mode layer, so `MONSTER_TUNING_LIMITS` do not cap it. Note for review: PROJECT_RULES §337 caps stage tuning, and this is deliberately a separate field, so canonical docs were not edited.

**⚠ Provisional values**
- The spec locks neither scale nor gold. Placeholders were picked with `npm run hero-sim -- 20 --nightmare` (new flag: Nightmare floors, F10 development on every floor). Default team, AUTO / TACTICAL win rates:
  - F1–F6: 100 / 100 %
  - F7: 65 / 85 %
  - F8: 0 / 85 %
  - F9: 30 / 90 %
  - F10: 0 / 0 % (Normal F10 is already a wall at this development)
- Scale is highest on F1 (×3.6 HP), because Normal F1 monsters are built for Lv 1.
- Gold-only rewards for now: first 3,000 → 13,000, repeat 300 → 800. No EXP and no gear.
- Composition / AI / boss mechanics are not changed yet.
- The spec §4 TODO list stays open for the First Major Balance Pass.
- Normal tower rewards are unchanged (still no gold).

**Battle**
- `?difficulty=nightmare` → `towerMode` / `nightmare()`. It uses `nightmareStage(floor)`, caps the floor at the next Nightmare floor, and falls back to Normal when Nightmare is locked.
- Labels "ฝันร้าย · ชั้นที่ N" and the slash tag "NIGHTMARE FLOOR N".
- Next floor, back and the result card keep the difficulty. `ProgressionService.completeTower(floor, run, mode)`.

**Tower page**
- Switch ปกติ / ฝันร้าย next to the progress bar. Locked Nightmare only shows how to open it. The choice is kept in `?difficulty=`.
- On switch: a shockwave, then the scroll moves to the mode's next floor.
- In Nightmare: progress, rewards (gold) and the CTA link follow the mode, plus an enemy-scale line under the facts.
- Narrow layout: a compact switch.

**Theme update (user 2026-11-30, later):** the dark red-black palette is now Nightmare-only. Every recolouring rule sits under `.climb.nightmare`, so Normal looks exactly as before (gold / purple); the switch itself is gold in Normal. The art filter eases over .8 s on a switch.

**Theme** (`tower-crimson.scss`, loaded last) — original note
- Dark red-black over the desktop climb: crimson trims, blood-dark climb art (CSS filter on the existing webp), red embers, red warp.
- `.climb.nightmare` deepens it: pulsing red vignette, more saturated art, hotter glows, a darker banner scene.
- Reduced motion turns the animations off.
- The narrow (<1024 px) layout keeps its old look apart from the switch.

**Specs**: `core/rules/tower-modes.spec.ts` (including the engine scaling), `pages/battle/battle-nightmare.spec.ts`, and two cases in `tower.component.spec.ts`.

## Mailbox + announcements — Claude, 2026-11-30

User asked for a mail screen with sample letters and a badge that disappears once everything is read; รับของ / รับของทั้งหมด / ลบทั้งหมด / ลบเฉพาะที่อ่าน; an announcements screen (patch / bug fix / emergency) with titles left and details right; VFX on both.

**Data + rules**
- Letters `core/data/mail.ts` (`MAILS`, 7 samples) and notices `core/data/announcements.ts` (`ANNOUNCEMENTS`, 6 samples) stand in for server data. Reward amounts in the sample letters are placeholders: edit them there.
- Save keeps only ids: `GameState.mail { read, claimed, deleted }` and `GameState.news { read }` (both optional; v6 saves load unchanged).
- Pure rules in `core/rules/mail.ts` (time injected):
  - `mailbox`: sent, not expired, not deleted, newest first.
  - Claim marks the letter read; gems / gold go to the wallet, items through `grantItems`.
  - **Delete all keeps letters that still hold rewards.** Delete read removes read letters with nothing left to claim.
  - Notices: pinned first, then newest.
- `InboxService` wraps it. Its `clock` can be pinned in specs.

**UI** (`pages/inbox/`)
- `app-mail-window` and `app-news-window` are fixed overlays opened from the home buttons and from `app-collection-header`, so they work on every page. `MOCK_MAIL` is gone: the badges show real unread counts, and the news button gets a dot while a notice is unread.
- The layer undoes `html.ui-zoom` (`zoom: calc(1 / var(--ui-zoom))`), so the window is 1180 × 728 on collection pages. Home scales it with its own board.
- Esc steps back: popup → delete confirm → window. Hosts skip their own Esc while a window is open.
- A notice with `mailId` has a "ไปรับของชดเชยที่จดหมาย" button that switches to the mailbox.
- Styles are split to stay under the budgets: `inbox-window.scss` (shared frame), `mail-window.component.scss`, `mail-fx.scss`, `news-window.component.scss`, `news-fx.scss`, and `_inbox-theme.scss` (palette).

**VFX**
- Shared: gold motes drifting up.
- Mailbox:
  - Unread letters: the wax seal breathes and the "ใหม่" chip shimmers; letters with gifts wiggle.
  - Opening a letter: the paper unfolds with a light sweep and its lines fade in.
  - Claiming: flash, rings and 14 sparks, the tiles pop, and a "รับแล้ว" stamp slams down.
  - Claim all: a reward popup with glow, rings and rising tiles.
  - Deleted rows fade into dust for 380 ms before the delete lands.
- Notices:
  - Emergencies pulse red in the list.
  - Patch banner: rising sparks and a shimmering version number.
  - Fix banner: a blueprint grid with a scan line.
  - Emergency banner: crawling hazard tape, a red siren sweep and a pulse.
- Reduced motion turns it all off (and deletes land at once).

**Specs**: `core/rules/mail.spec.ts`, `pages/inbox/*.spec.ts`, and two cases in `home.component.spec.ts`.

## Tower prep panel + team page VFX — Claude, 2026-11-30

User asked for VFX on the team page and several tower changes.

**Team page VFX** (in `formation-archive-premium.scss`)
- Rising embers (`motes`, 22, fixed pattern) and three breathing light shafts over the floor.
- Twinkling lane diamonds and a sheen across the active preset.
- A shine sweep on hovered or selected cards, and a pulsing glow on the selected roster card.
- A 12-spark burst when a hero lands.
- Reduced motion turns all of it off. No rotating rays.

**Tower (desktop climb)**
- The wave/monster list is gone. The "ช่วง" fact is gone, leaving 3 facts.
- First-clear / repeat rewards moved into the floor-detail panel. The tiles lost their square frame, which hid the count: the icon sits on a soft glow with the count underneath.
- The detail column is narrower (`1.1fr` vs `minmax(360px, 1fr)`), and panels keep their content height.
- "ทีมของคุณ" is now `app-formation-mini` (`shared/formation-mini.component.ts`): a read-only 3 × 6 board with the same lanes, zones and cell order as /team. It has `pointer-events: none` and no focusable parts, and the existing "เปลี่ยนทีม" link goes to /team.
- Specs updated (`tower.component.spec.ts`).

**Production build**
- `formation-archive.component.scss` went over the 24 kB error budget (25.8 kB). The premium pass and VFX now live in `formation-archive-premium.scss`, loaded second via `styleUrls`. `npx ng build` (prod) passes with warnings only. Check the prod build, not only the dev build, after style changes.

## Team page premium pass — Claude, 2026-11-30

User: "หน้าจัดทีมปรับให้พรีเมี่ยมกว่านี้". Branch `wip/claude-team-premium` on top of `wip/claude-island-stations-v2`. Style only, in the gilded language of the sky island C4 and the Phantom Slash screens. Layout, drag/drop and behaviour are unchanged.
- **Stage:** warmer hall with a vignette and a light pool on the formation floor, plus a gold rule and gem under the header.
- **Presets:** gold-framed plaques; the active one has a foil border and a crimson fill. The team readout is now an "ACTIVE TEAM" plaque with diamond pips.
- **Field:** lane names are ribbons with diamonds; tiles are gilded.
- **Cards:** standee cards have foil frames, round gold class badges and crimson "ถอด" pills.
- **Roster:** sits in the C4 dock frame (corner ornaments, top gem, title pill, round filter buttons). Hero cards have foil borders on hover/selection and an "ในทีม" tag.
- **Footer:** gold ghost "จัดทีมอัตโนมัติ" and a crimson foil "บันทึกทีม" with a sheen.
- **Height:** the field is 26 px shorter (`calc(100dvh - 470px)`), so the footer still fits at 900 px tall.
- **Code:** all in the "premium pass" block at the end of `formation-archive.component.scss`, plus small markup hooks (header gem, field light, ornaments, save button inner span).
## Bai Long Nine Dragon Sequence ImageGen VFX — Codex, 2026-11-30

The seven preview phases are integrated on Bai Long’s existing Ultimate cues: charge (12 frames), thrust (9), sweep (10), ascent (12), air coil (16, split around the hero), dive (12), and water impact (16). The dive runs from the second VFX cue to final damage at 2.84 s. The dive and water burst share the ground pivot one cell ahead of Bai Long. The hero sheet, hit weights, and combat areas use the existing data.

Rebuild the strips from `assets/generated/bailong-ult/` with `python3 tools/sprites/bailong_ult.py` (Pillow and NumPy), then run `npm run sprites:optimize`. This integration brings together the Bai Long, Mirelle, Mordrienne, and Tang Xun VFX. Both TypeScript checks and all 1,177 Karma tests passed. The Bai Long simulator completed. Desktop Sprite Lab at 1440×900, DPR 2 captured all seven phases, including both coil layers and the shared dive and impact pivot. [Sprite reference and game captures](reviews/bailong-ultimate/desktop-reference-comparison.webp).

## Tang Xun layered Blade Array — Codex, 2026-11-30

The Ultimate draws wind ribbons in front of the target, with 13 independently animated jade-steel knives passing behind and in front of it. The two 90-frame knife strips start high and wide, then descend and tighten toward the shared ground pivot. On the same release marker, the wind starts a 15-frame loop interpolated from six painted poses. The latest ImageGen prompt asked for a more aggressive dark-emerald funnel with bright, tapered jade edges and a transparent eye. After comparing both layer orders on a Forest Goblin, the user chose the foreground wind and reduced its render box from 3.55 to 3.3 cells. The size holds throughout all three rotations. The knife paths and 12-frame finisher blast retain their previous setup. Hit markers and combat rules retain their prior timing. [Selected wind atlas](../assets/generated/tangxun-ult/wind-tempest.png).

Bake with `python3 tools/sprites/tangxun_ult_storm.py` (Pillow and NumPy), then `npm run sprites:optimize`. The full Ultimate baker uses the same three tracks. [Earlier layered sprite preview](reviews/tangxun-blade-storm/storm-layers.gif).

Desktop Sprite Lab at 1440×900, DPR 2 compares the 3.55-cell reference with the 3.3-cell game render on one Forest Goblin at the same point in the orbit. Both TypeScript checks and all 1,176 Karma tests passed. [Foreground size comparison](reviews/tangxun-blade-storm/desktop-reference-comparison.webp).

## Mordrienne House of Ashes VFX and cast orientation — Codex, 2026-11-30

The House of Ashes now raises an upright obsidian castle lit by emerald windows. The field holds the castle at a fixed ground pivot while a textured serpent passes behind and in front of the towers in a 24-frame loop. The original six-second field and spell markers still drive the opening, sustained field, and expiry fade. Cinderbind's ground spawn, loop and burst, and House of Ashes' opening use flip orientation so diagonal casts keep their original art angle.

ImageGen sources in `assets/generated/mordrienne-ult/` depict a cursed Gothic keep and separate serpent head, torso scales and emerald glint. Rebuild the field using `python3 tools/sprites/mordrienne_ult_castle.py` (Pillow and NumPy), then `npm run sprites:optimize`. The full ultimate baker delegates field output to this script. Desktop Sprite Lab Pixi captures at 1440×900, DPR 2 and the [sprite-loop preview](reviews/mordrienne-castle/serpent-loop.gif) accompany the [reference comparison](reviews/mordrienne-castle/desktop-reference-comparison.webp). App and spec typechecks passed. Karma passed all 1,177 tests, including the off-lane cast regression.

## Mirelle Glassbind and Winterglass VFX — Codex, 2026-11-30

Integrated the selected ImageGen Glassbind and persistent-crystal Winterglass Field previews on `wip/codex-mirelle-vfx`. Glassbind uses the existing 2×2 activation and confirmed-Root overlay. Winterglass retains the formation's final crystal silhouette during the managed field loop, cycles moving glints and snow every 800 ms, and shatters on natural expiry. Cast markers, field duration, and combat rules still follow Final Sync. Source sheets are under `assets/generated/mirelle-vfx/`. Rebuild with `python3 tools/sprites/mirelle_vfx.py` (Pillow and NumPy) and `npm run sprites:optimize`.

App and spec TypeScript checks and 1,176 Karma tests passed. Desktop Sprite Lab at 1440×900, DPR 2 confirmed the Pixi renderer, the pre-Chilled target's Bind, the sustained field, the shatter on expiry, and cleanup. [Reference and game captures](reviews/mirelle-vfx/desktop-reference-comparison.webp).

## Production build recovery — Codex, 2026-11-30

Reproduced a production build failure on fetched `master` `dc7b9ee`. Angular's Google Fonts inliner receives HTTP 403 in the workspace. When inlining is disabled, the island stylesheet is 29.50 kB against the 24 kB hard limit. The build fix disables build-time font inlining while retaining the browser stylesheet link. It separates station and airship rules into a second component stylesheet in the original cascade order. Sass output before and after the split is byte-for-byte equivalent when concatenated. The standard production build, both TypeScript checks and all 1,176 Karma tests passed. A production browser smoke test opened the airship merchant with both stylesheets applied. Cloudflare deployment logs were unavailable during diagnosis.

## Sky island C4 + hero stations — Claude, 2026-11-30

- Branch `wip/claude-island-stations-v2` rebased on master bcb4a22; battle patches 0001–0004 + island 0005–0008. Not on master.
- `/island` = canvas layout C4: own header (back + shared `app-island-profile` + wallet), island locked in the middle (`app-sky-city [locked]`), grouped building dock + collect box + tower CTA. Scales with `--k` from 1440×900.
- Hero stations (user numbers): full station = 1 repeat run of the best unlocked matching dungeon per 8 h, ⅓ per hero, suited class +20 %, store 12 h; โรงเตี๊ยม makes gold (the ascension shrine is now the alchemy altar, no station). Rules `core/rules/stations.ts`, save `PlayerIsland.stations` (optional, normalized). Drawer / board / picker in `pages/island`.
- Island heroes = stationed heroes only, standing by their building (`island/station-sim.ts`, spots in `sky-city-layout.json` `work`).
- Open: phone layout for the island page; `IslandSim` / `CitySim` now unused by the page.
- **Round 2 (user 2026-11-30):** station upgrades (5 levels, +10 % output each, store 12/14/16/20/24 h, 4th slot from level 3; doubled price list 4k/10k/20k/40k gold + 40/100/200/400 ore — `STATION_UPGRADES`, `upgradeStation`, drawer "อัปเกรดเป็นขั้น"). The ascension shrine is no longer a station: renamed **แท่นแปรธาตุ** (alchemy altar, `core/rules/alchemy.ts`: lossy 4→1 up / 1→2 down conversions of potions, tomes, gear fragments, ore↔fragments, breakthrough stones up, gold fee per craft, opens with the output tier's floor; Ascension Trial button kept). **Airship merchant** (`core/rules/merchant.ts`): 4 gold + 2 gem offers per 8 h window, one gold offer 20 % off, each bought once, seeded from island name + window (`island.merchant {window, bought, seen}`); the ship floats in the sky-city world beside the spire (projected `[skyWorld]` slot), placeholder art `public/island/sky_city/merchant_airship.svg`. Stationed heroes talk (speech bubbles, one per building, "คลังเต็มแล้ว!" when full). Home island badge = new events + stations ready + unseen merchant stock. 4th work spots added to `sky-city-layout.json`.
- **Round 3 (user 2026-11-30): สถานีเรือเหาะ** — `expedition_dock` is a real building now (no longer `future`; name สถานีเรือเหาะ, opens at F10, plate icon compass). Tapping it opens the station: two big choices — **ไปเกาะกิจกรรม** (placeholder "ยังไม่มีเกาะกิจกรรม · เร็ว ๆ นี้", for future shared event islands) and **ตกแต่งเรือเหาะ** (live preview + tabs บอลลูน / ตัวเรือ / ปีก-ใบเรือ / ของประดับ / สี, 8 choices per part, 15 colours for 3 colour slots, สุ่ม / คืนค่า / บันทึก). Art is procedural SVG (`island/airship-art.ts`, `airshipSvg(look)` → data URL; spec `airship-art.spec.ts`); the look is saved as 7 short ids in optional `PlayerIsland.airship` (normalized). The player's airship floats beside the station on the island (projected `[skyWorld]`).
- **Fantasy airship art (2026-12-02):** The station opens the ชุดเรือ tab with Skyfarer, Moon Court, and Jade Dragon. Each adds four painted WebP parts under `public/island/airships/` that can mix with other presets and original vector parts. `airshipLayers()` composes both against a shared frame for the editor, island, and event views. Presets apply their original colors; the existing color tab can recolor either type of part. The existing seven-ID save format still applies. Desktop review images are in `docs/reviews/fantasy-airship-parts/`.
- **Fantasy fleet expansion (2026-12-02):** Six more presets bring the ship gallery to nine painted sets. Copperwind, Cloud Citadel, Ember Phoenix, Abyssal Whale, Blossom Caravan, and Astral Surveyor each supply one new part per slot. Their sheets use the same 480 × 370 view and their rigging follows the painted lift-module anchors. Preset thumbnails load lazily. Desktop review is in `docs/reviews/fantasy-airship-fleet/`.
- **Airship mounting styles (2026-12-02):** The editor lets players choose rigged suspension or a flush mount before selecting parts or presets. Flush mounting aligns the center lift attachment with the hull deck and omits suspension ropes. The choice applies to painted and original parts and persists in the optional `airship.mount` save field. Legacy saves use rigged suspension. The Aether Cathedra, Garnet Regent, and Emerald Rapier sets add 12 painted parts. Desktop review is in `docs/reviews/modern-airship-mounts/`.
- **Airship spacing and access (2026-12-02):** Both mounting styles have near, medium, and far settings stored in `airship.gap`. Suspension and flag ropes sit behind the hull. The airship station starts active at floor zero, and older locked snapshots and obsolete dock unlock events are repaired during save normalization. Desktop review is in `docs/reviews/airship-spacing/`.
- **Cloudflare branch preview (2026-12-02):** Cloudflare compiled the airship branch but Wrangler 4.170.0 refused `wrangler preview` without a `previews` block. The branch adds `wrangler.jsonc` for `eldervane`, with the Angular browser output as SPA assets and an empty `previews` block. Wrangler dry-run and local navigation to `/island` and a WebP asset passed.
- **Airship preset colors (2026-12-02):** The dock editor now offers whole ship sets and colors. Randomize selects a full preset without changing mounting style or gap, and recoloring keeps the preset selected. The 24 swatches map painted layers to the selected color with luminance-based shading, with Original available per zone. Legacy part combinations remain readable, and legacy colors that matched the original artwork migrate to Original when the layer sources agree. Desktop review is in `docs/reviews/airship-preset-colors/`.
- **Airship balloon paint (2026-12-03 Bangkok):** The color panel adds a separate balloon detail swatch. Each painted envelope has an authored WebP detail mask regenerated by `tools/island/gen_airship_detail_masks.py`. Classic vector trim uses its own gradient. Older saves inherit the paint their balloon details used before the split, retaining their old appearance. Desktop review is in `docs/reviews/airship-balloon-detail/`.
- **Airship fleet and island insignia (2026-12-03 Bangkok):** The dock removes custom paint and displays authored artwork. The new cloth-balloon classic is the starter, the merchant uses a separate cargo ship, and the catalog adds Aureate Wing and three dark ships. Aureate Wing is a one-piece aircraft with no mount or spacing controls. Hull-specific anchors position the crest and stern pennant, with both available together. Older saved presets keep their layout and regain their base colors, and the previous starter migrates to the new classic. Moon Court uses trimmed alpha edges. Desktop review is under `docs/reviews/airship-fleet-insignia/`.

## Battle pause / victory / defeat: Phantom Slash (crimson) — Claude, 2026-11-30

Tower and daily-dungeon fights use canvas design "Phantom Slash" (user picked crimson; no stars or shards) for the pause menu and the result screen; the lab keeps its old cards. `battle-slash.scss`, markup in `battle.component.html` (`.slash-overlay` > `.slash-stage`, a 1440×900 composition scaled to the window by `slashScale`). Pause: title plate, stage · wave · time left, เล่นต่อ / เริ่มใหม่ / ออกจากด่าน, speed x1/x2/x4 (`setSpeed`), auto-ult switch, team cards (HP, ULT). Victory: ชัยชนะ! plate, FLOOR n / DUNGEON CLEARED, time · deaths · mode score · farm stars, hero EXP cards from `expStrip` (party HP cards when no EXP was given), reward tiles (EXP, items with fractions, gold, equipment), next floor or play again, back. Defeat / timeout: grey band and silver title, reason · wave reached · time, fallen heroes grey with a ล้ม stamp, no-reward note, tips with links to /team, /heroes, /forge, retry and back. Classes `.menu` / `.result-card` kept for the specs. Phones get the same composition scaled down (small text) — a phone layout is still to do.

## Tower / daily dungeon → battle skips the placement screen — Claude, 2026-11-30

Tower links (desktop climb CTA, mobile list, island "ท้าชิงชั้นถัดไป") add `go=1`. `BattleComponent.directEntry` hides the placement screen and calls `enter()` once the board is mounted, using the saved team and positions; with no usable team it goes to the team page (`/team`) instead of the placement screen. After a direct entry (`skippedPlacement`) the pause menu's "ออกจากด่าน" returns to the tower, and "ชั้นถัดไป" on the result card starts the next floor straight away. Defeat's "จัดทัพ" still opens the placement screen. Daily-dungeon start buttons (desktop Codex and mobile list) add `go=1` too; leaving goes back to that dungeon page.
## Daily dungeon skill presentation (2026-11-30)

Training Slam hits the two 2×3 areas in front of and behind Grand Training Sentinel, with two foot-level rock bursts. Trial Pulse charges on the boss and sends a piercing wave in each direction. Spirit Examiner lights the staff tip during Training Chant and the recipients on activation. Ancient Forge Guardian charges Furnace Breath at the mouth and draws the flame to the board edge. The remaining fire loops for 1.8 s at a hero's cell selected at activation. Forge Core Detonation adds body and vent glows before the enlarged explosions on the warned cells.

## Tower skill presentation pass (Codex, 2026-11-29)

The desktop tower review request updates four monsters on top of the approved-size branch. Alpha Howl, Charge-Claw, and Spectral Slash use wider VFX. Mist Shift blinks to its preferred target and waits 0.4 s after landing before the follow-up can begin on that same target. Black Fog draws one foot-level effect centred on the existing 2×2. Elder Treant reserves each summon cell while a 0.64 s arrival effect plays, then spawns the adds. Bark Guard holds VFX frame 5 for the status lifetime. Entangling Roots hits and roots up to two targets in backline priority, and Heavy Root Slam draws a 3.65-cell effect in the centre of the existing 3×3. See the four desktop preview clips in the review ZIP.

Follow-up review: Black Fog opens and loops at the fixed ground position for 3 s, keeping the one-time 2×2 debuff. Call of the Forest prefers open cells in front of the caster and plants the summoned units at their arrival effect for 0.55 s before they engage. Bark Guard loops its full-armor frames for the buff lifetime, Entangling Roots lasts 4.5 s, and Heavy Root Slam is 4.8 cells wide visually over the existing 3×3 hit footprint.

Bark Guard now returns to the full-armor fifth frame at 82% layer opacity, with a brief attached forest glint every 1.05 s while the status is active. The held layer and the glint both follow the actual buff lifetime.

Elder Treant’s Enraged Forest phase uses the authored leaf-and-root burst on entry, followed by a persistent gold-green aura behind the boss. Both layers follow the actual phase status.

Battle cast bars use each casting row’s visible sprite height and the rendered scale, with a token fallback. Forest Oblivion’s Pulse art spans the visible arena in front, Eruption impacts are larger, Mist formation and loop share the centre of the fixed footprint, Root Crush art extends past its 2×3 hit area, and Awakening has a larger attached aura. Combat hit areas and phase rules retain their authored definitions.

Dark Mist Collapse aligns the painted ground edge across both formation and loop strips. The source sheet has a roughly 50 px vertical step between rows of the loop. Per-frame pivots register that edge in both Pixi and the DOM fallback.

## Approved monster sizes (2026-11-29)

Task branch `fix/battle-approved-monster-sizes` builds on the reviewed daily-dungeon sprite baseline at `558e352`. The 11 approved Idle heights are in `src/app/core/data/monster-display-sizes.ts`. The renderer keeps its authored foot pivot. Forge breath and Ascension/Forest Oblivion body effects follow the new scale. Battle cells, hit ranges and damage are independent of this presentation change.

## Daily dungeon Patch 1 (Codex, 2026-11-29)

Task branch `wip/codex-daily-dungeon-patch-1` starts at fetched origin/master `7a9106c`. Approved cleaned 256px frames for all eight monsters and seven VFX source sheets are preserved under `assets/monsters/daily-patch-1`; reproducible cutter `tools/sprites/daily_dungeon_patch.py` preserves alpha and pixels, mirrors only for canonical facing, and pads the real 1774×887 VFX cells (no resizing). Runtime/data integration is implemented; app/spec typechecks and full Karma passed 1141 specs after final preload/follow fixes. Optimized production build passed with font inlining disabled temporarily (normal Google Fonts request returned 403; angular.json restored). The final presentation adjustments passed 51 focused specs. Desktop review includes all eight monsters and both bosses’ effects. See `docs/DAILY_DUNGEON_PATCH_1.md`. Check actual Git state; no newly confirmed canonical-local sync point.

## Weapon medallion edge — Codex, 2026-11-29

The supplied weapon assets are restored for all five playable tiers, byte for byte with the original WebP exports. A circular mask feathers the existing lower-left crop into the medallion rim. A deep base and a stronger colored edge separate tiers while keeping the broader Forge scene and gear rules stable. [Desktop before and after](reviews/weapon-tier-rim/index.html).

## Weapon tier finish — Codex, 2026-11-29

The weapon-only Tier palette uses darker backgrounds and a quieter aura. The supplied T1–T5 files originally reached the lower-left canvas border with a flat blade end. T1 and T2 use a tip-shaped display mask on their existing art. T3–T5 use retouched sprites with visible tips and transparent clearance, matched to the previous preview scale. Weapon stats and the Forge background use the current Patch 1 implementation. [Desktop before and after](reviews/weapon-tier-polish/index.html).

## Anvil integration for Equipment Patch 1 — Codex, 2026-11-29

Branch `feature/equipment-patch-one-anvil` starts from fetched master `7a9106c` and integrates Patch 1 with the latest Anvil and Dungeon Codex. Crafting uses tier, real slot and set with atomic ×1/×10 costs. The Anvil and armory share the named tier weapon and helmet art. Weapon Tier 1–5 cards use charcoal backgrounds and muted aura colors. Sweep results display tiered equipment. [Desktop comparison and weapon previews](reviews/equipment-patch-one-anvil/index.html).

## Desktop Dungeon Codex + sweep — Claude, 2026-11-29

`/dungeons/:type` from 1024 px uses canvas design B (Dungeon Codex): Characters header (ดันเจี้ยนรายวัน / DAILY DUNGEONS), a left rail of the four dungeons (emblem from `dungeon-emblems.webp`, today's run pips, a "กวาดได้ถึง [tier]" badge on the highest 3★ open tier while runs are left), a middle panel (scene banner with the tier's three strongest monsters at equal size via `TowerMonsterComponent` — Echo Trial shows the team's portraits — rule chips, guardian / Hunt target pickers, enemy skill cards read from `MONSTER_SKILLS`: cast / cooldown and ขัดได้ / ขัดไม่ได้ / ต้องเบรก) and a right panel (tier list, "รอบวันนี้" box with the sweep stepper and preview, sweep + start buttons). Entering a dungeon selects the highest sweepable tier, else the highest open one. Below 1024 px the old layout stays and gets a "กวาด" button on sweepable tiers. Styles in `dungeon-codex.scss`; the app shell treats it like the tower (`dungeonCodexPage`, own header).
**Sweep (user decision):** only today's daily-bonus runs can be swept (repeat runs never), and only on a tier cleared with **3★** (`canAutoRepeat`). `sweepFarm` in `core/rules/rewards.ts` runs `completeFarmRun` once per run with a perfect score (deaths 0, all kills, 3 Hunt carriers, current team as participants), so every run has its own drop rolls and fraction carry — results equal playing it; no balance change. `SweepRun.gained` = whole items that reached the bag, `lucky` = bonus-drop ids. The result popup (all widths) lists each run (RUN 1, RUN 2 …: items, lucky tag, equipment with rarity glow), the bag total, the leftover carry and runs left. No unlock notification (user). Spec `core/rules/sweep.spec.ts`.

## Desktop Milestone Climb tower — Claude, 2026-11-29

- Base: stacked on `wip/claude-forge-anvil` (patches 0001–0003 not merged yet); this is patch 0004.
- `/tower` ≥ 1024 px = canvas design G; < 1024 px unchanged (`.floor-preview` legacy markup and its specs kept, now with `TowerLayout` stubbed to mobile).
- Climb column: `climb-base.webp` at the bottom, `climb-loop.webp` repeated upward (bottom-aligned, pre-rotated by the export script so no runtime offset). Floor rails: base 1082 / 714 / 327, loop tile 725 / 327 (source px); `climbRail(n)` turns them into heights, plates are positioned in % so any column width works.
- Rewards: `TOWER_REWARDS[n].firstClear` while `n > cleared`, else `.clear` (repeat). No balance values changed.
- Team panel reads `save.team` → owned heroes (name, class, star, level, portrait); "พร้อม / ใกล้เคียง / อ่อนกว่าแนะนำ" compares the average level with `FLOOR_BANDS[n].levels`.
- Open: progress-milestone rewards (chests at floors 5 and 10) have no data — markers only, tooltip "เร็วๆ นี้".
- Effects (patch 0005, user "เพิ่มเอฟเฟคต่างๆ ตอนเข้าหอ หรือหน้าจอต่างๆ"): entrance ascent warp → selected floor, panel rise-in, motes, progress fill, pick replay (`fxTick`), CTA shine, warp-out overlay then `router.navigate` after 820 ms (`enterBattle`; modified clicks / reduced motion navigate normally). All CSS / Gilded sheets, no new art.
- Validation: app + spec typecheck, Karma 1122/1122, production build (font inlining off locally, config restored), browser at 1440 / 1280 / 1024 and 900 (legacy).

## Desktop Anvil forge, helmet art and forge VFX — Claude, 2026-11-28

Branch `wip/claude-forge-anvil` from origin/master `7d2f718`. The user approved canvas design "B Anvil" and asked to replace the old forge, install the supplied helmet art (New_folder_5.zip, T1–T5) and add VFX for crafting, enhancing and salvaging. From 1024 px `/forge` draws its own Characters header like the armory: a left menu rail (craft / enhance / salvage, two locked "เร็วๆ นี้" slots for future forge menus, back to the armory), a workbench with the Celestial Seal altar and detail column, and a right panel. Below 1024 px the existing layout remains (Desktop-first policy).
- Home main menu (follow-up request): `HOME_NAV` slot 3 changed from อุปกรณ์ `/armory` (gear icon) to โรงตีเหล็ก `/forge` (existing forge icon/animation). The armory is still reachable from the forge rail's back link and the shell nav; the separate ตีเหล็ก tile in the home menu grid was left as is.
- Summon page header (follow-up request): `/gacha` replaced its own top bar (back, title, seal and gem pills, home button) with the shared `app-collection-header` used by heroes / armory / forge (back to home, title, gems, gold, bag, news, mail, menu). New optional `extra: HeaderResource` input on the header shows the standard summon-seal count first. Removed the now-unused `back()` / `gemsShort` and the desktop square-corner `.top-bar` overrides in `_summon-classic-controls.scss`.
- Craft: six types in armory order (helmet and artifact locked as illustrative positions; necklace and ring both craft the shared ACCESSORY slot, appearance stays random), tier cards T1–T5 showing only the tier and name. T1 Common is shown locked because `CRAFT_RECIPES` has no COMMON recipe; no recipe or balance value was added. ×1 / ×10: `maxCraft` counts how many crafts the fragments and gold pay for, ×10 runs only when all ten are affordable and then calls the existing `craftRandom` ten times. The batch appears in the right panel; tapping a result opens it in Enhance.
- Enhance: armory-style filters (six positions + EP/EL/R/UC/C), table current → after +1 from `itemLines`, upgrade pips, real ore/gold cost, existing `upgrade`. Salvage: same filters, tap to select, quick select by rarity, existing confirm dialog and `dismantleMany`.
- VFX: altar layer re-created per action tick — craft uses `vfx_starup_burst`, enhance `vfx_starup_pillar` + `vfx_levelup_ring` + "+N", salvage `vfx_breakthrough` + inward embers; CSS flash/ring/sparks tinted by rarity. Decorative, pointer-events none; reduced motion skips sheets and sparks.
- Helmet art: sources `assets/ui/equipment-helmet/T1–T5.png` (+ sha256 manifest), `python3 tools/ui/export_helmet_art.py` → `public/ui/equipment/tiered/helmet/<tier>.webp` (512 px). The armory helmet socket/filter sketch now uses the T1 helmet; helmet remains an illustrative position (no slot or save change).
- `AppComponent` treats the Desktop forge like the armory (own chrome, no lock-screen or 75 % zoom; `forgePage` legacy padding off).

Validation: app/spec typechecks, full Karma 1118/1118 (4 new Anvil specs), optimized production build (temporary external-font inlining override, `angular.json` restored unchanged). Production-browser checks at 1440 × 900, 1024 × 768, 1280 × 720 and 1920 × 1080: ×10 spends exactly 400 fragments and 8,000 gold for ten Rare items, enhancement and salvage save changes, vertical arrow keys on the rail, no horizontal overflow, no local asset errors. Review: `docs/reviews/forge-anvil/index.html`. Not pushed from Cloud (read-only); delivered as a patch for the same branch. Confirmed canonical-local synchronization base unchanged.
## Equipment Patch 1 — Codex, 2026-11-28

Task branch `wip/codex-equipment-patch-one` starts from fetched `origin/master` at `7d2f718`. The Hunt and Forge progress through T1–T5 with the corrected, named weapon art. The T6 source is archived outside public assets. Five ordinary slots, five sets and +10 enhancement are live for newly generated gear. Artifact remains reserved. Legacy gear and the save schema are preserved. App/spec/sim typechecks, 1,119 Karma tests, an optimized build and Desktop production-browser checks passed. [Implementation, migration and draft balance checks](EQUIPMENT_PATCH_ONE.md) · [Desktop references and captures](reviews/equipment-patch-one/index.html).

## Desktop Celestial Seal armory — Codex, 2026-11-26

Branch `feature/armory-celestial-seal` starts from fetched `origin/master` at `c1a6cfb`. The runtime Desktop armory uses the approved generated seal, six ordered positions and 60–92 px medallions. The center shows live equipped totals until the player selects an inventory item. Compatible items can be equipped or moved from another hero after confirmation. Removal returns the item to the bag and shows its outline. The existing three real slots and save model back the page. Ring and necklace are appearances of the accessory slot. Helmet and artifact are illustrative positions. [Reference and in-game Desktop evidence](reviews/armory-celestial-seal/index.html).

Both TypeScript checks, all 1,114 Karma tests and the optimized build passed. The build uses the existing external-font inlining override and reports a stylesheet size warning for the new Desktop layout. Production-browser checks at 1024 × 824, 1280 × 720, 1440 × 900 and 1920 × 1080 verified the socket geometry, filter and comparison flow, transfer confirmation, upgrade cost and removal. The last confirmed canonical-local synchronization base remains recorded below.

## Desktop team archive — Codex, 2026-11-26

The user approved the latest team mockup for implementation. Task branch `feature/team-formation-archive` starts from fetched origin/master `85ba941`. The new desktop `/team` view shares Characters chrome, the archive artwork and B class icons. Large cards stand on projected points for the 18 live ally cells. The owned roster is a single paginated row with all six class shortcuts and a synced select. Existing team-position autosave, the five-hero limit, auto placement and named preset persistence use `TeamService`. The existing narrow layout and battle preparation still use `PlacementComponent`.

[Selected reference and native comparison](reviews/team-formation-archive/index.html). Production browser QA at 1024×824, 1280×720, 1440×860 and 1920×1080 verifies level text from 10 through 99, placement through an overlapping portrait, removal, filters, preset reload and the shared navigation. The live header uses the Characters page's larger sizing. Both TypeScript checks and all 1,112 Karma tests passed. The optimized build used the existing external-font inlining override and reports the archive stylesheet above the warning budget. The confirmed canonical-local synchronization base remains recorded below.

The standee polish continues on the same task branch. A shallow side angle and a level bottom edge keep portraits seated on the bases. Hover and selection share the resting geometry. The updated comparison includes screenshots and projected-corner measurements at four desktop sizes. Dragging, filters and preset reload passed in the production browser, along with both TypeScript checks, all 1,112 Karma tests and the optimized build.

The aura follow-up adds class-colored bases, selection sparks and a ring on successful placement. Production browser checks at four desktop sizes cover class glow, reduced motion, valid and rejected drops, dragging and preset reload. App/spec typechecks, all 1,112 Karma tests and the optimized build passed. The comparison includes the prior reference, the new native screenshots and a native clip.

## Shared hero star art and size — Codex, 2026-11-26

Branch `fix/shared-hero-stars` from `origin/master` at `5db296c`. The user requested matching the size of ordinary and six-star marks and using the gold hero-detail artwork throughout the game, then asked for a modest size increase. `HeroStars` gives each image the same square slot and adds the existing aura, sheen and glint at six stars. The collection uses 25px slots on Desktop (23px on narrower Desktop) and the detail overview uses 37px. The ascension panel gives lit and awakened art the same width. Compact island cards size their stars against the space needed for six. Stage ratings use the same gold art and an empty slot for each unearned star. Summon UI and the book's canvas cards use the shared asset, which is preloaded with the room. See `docs/reviews/shared-hero-stars/index.html`. Both TypeScript checks, all 1,109 unit tests and the optimized build passed. The build check skipped external font inlining because the environment returned HTTP 403 for Google Fonts. Desktop browser checks covered the four collection viewports, detail and ascension, formation, armory, island, battle preparation and results, dungeon ratings, summon panels and both the DOM and WebGL summon presentations.

## Jadecrest pounce facing — Codex, 2026-11-26

Branch `fix/jadecrest-pounce-facing` from `origin/master` at `5db296c`. In Ascension, Jadecrest faces the committed jump destination during travel and turns toward the marked hero at landing. The turn uses the centre of the 4×2 footprint. The sprite keeps its offset from the rightmost anchor, and the landing pose and impact start on the same tick. The attached trail follows the jump direction. Stomp uses the right-facing source with the same flip as the actor. Roar and forward damage follow the facing committed at cast start. Sprite Lab samples the same engine facing. Existing target choice, full-body reservations, cast timings and skill values are preserved.

Desktop 1440×900 verification covers the Ascension I jump, landing and follow-up stomp in Pixi and DOM. The browser fixture uses one durable hero in an isolated test save. See `docs/reviews/jadecrest-pounce-facing/index.html`. App and spec typechecks, all 1,111 Karma tests and the optimized build with the existing external `fonts:false` override passed. A seeded simulation completed 90 Ascension fights across the three guardians and three tiers.

## Authorized roster/icon merge to master — Codex, 2026-11-26

The user explicitly requested push and merge to master. Remote reconciliation confirms clean task branch `feature/hero-roster-six-columns` at7ac153c, seven commits ahead of origin/master e753ad0 with no divergence. This integrates the80% collection body/six-column layout, larger toolbar, generated archive background, shared6★ shimmer, approved B class icons across consumers, colored glass card badges, Fighter optical sizing and removal of the card-corner check. Fast-forward integration requires no source conflict resolution.

The exact source at7ac153c passed app/spec typechecks, full1109/1109Karma, optimized production build (existing external fonts:false override), and native four-size collection/interaction/save checks, including enlarged Fighter glyph and zero corner marks. All class consumer routes were separately verified in the B installation. This merge record changes documentation only; source validation remains applicable. Historical pending/no-merge notes below are superseded by this explicit authorization. No deployment requested/performed. Canonical-local synchronization metadata remains the last previously confirmed base.

## Fighter badge optical sizing — Codex, 2026-11-26

User approved enlarging only the Fighter glyph by about14% after alpha coverage showed it visually lighter than the other classes. Continued `feature/hero-roster-six-columns` after9e8308d. Collection card glyph size is41logical pixels for fighter (was36; +13.9%), all other classes36; glass slot stays48. Both Fighter heroes use the same class condition. The user also requested removing Bai Long's top-right square/check: the collection marker/template/CSS and unused featuredUid are removed; main-island-hero save state is preserved. Approved B assets, sidebar icons, other screens, card/grid/header bounds and save data remain unchanged. Native four-size15-card checks pass for Fighter-only sizing, unchanged glass/card/header bounds, zero corner marks, existing flows and save preservation. App/spec typechecks, full1109/1109Karma and optimized production build pass (existing external fonts:false override; tracked config unchanged). Native before/after/close-up: `docs/reviews/fighter-icon-size/index.html`. Desktop only; no master merge/deploy. Canonical-local sync metadata unchanged.

## Larger colored glass class badges — Codex, 2026-11-26

User requested larger icon slots on the character cards, translucent black glass and colored class icons. Continued `feature/hero-roster-six-columns` aftere769fec. Collection-only badge slots grow37→48logical pixels (38.4rendered under80% body zoom), glyph27→36logical pixels, top/left inset5→6px. CurrentColor now follows the card's class palette rather than ivory. Layered translucent black/highlight,8px backdrop blur, subtle border/inset shine and shadow create the glass treatment. The approved B alpha files and shared icon consumers remain unchanged; grid/header/card dimensions and progression are retained. Native15-card/four-size checks pass for enlarged glass slots, class colors, icon padding, original layout/flows and save preservation. App/spec typechecks, full1109/1109Karma and optimized production build pass (existing external fonts:false override; tracked build config unchanged). Native before/after: `docs/reviews/class-icon-glass/index.html`. Desktop only, no master merge/deploy; confirmed canonical-local sync metadata unchanged.

## Approved B class icons installed throughout UI — Codex, 2026-11-26

User selected the lower B row after the straight-arrow correction and explicitly requested installing it on every screen using class icons. Continuation of `feature/hero-roster-six-columns` after042a6d1. Immutable selected board/hash/crops are retained in `assets/ui/class-icons-b`. `node tools/ui/export_class_icons_b.cjs` mechanically extracts the colored B silhouettes using chroma, applies the established class palette and exports normalized alpha256px WebP (glyph max216px). No redraw or re-generation of the selected shapes. The six existing `/ui/generated/class/*.webp` paths now contain B, so generated registry URLs/IDs and direct-image consumers stay stable.

Collection class marks now use those SAME image alphas as currentColor masks (colored sidebar, charcoal selection, ivory card badges); old local hand-drawn class paths are removed. Shared Icon/CitadelIcon retain native image size for class-* rather than legacy1.3scale; other icons retain existing behavior. Hero-detail, formation/bench filters, battle/lab preparation, island party and summon pool use the same files. The island hero sheet now shows the actual hero class rather than a hard-coded shield. Non-class navigation/status/item artwork and gameplay/save rules unchanged. Native collection four-size checks and every class-icon consumer route pass, with all six detail mappings and unchanged save data. App/spec typechecks, full1109/1109Karma and optimized production build pass (existing external fonts:false override; tracked build config unchanged). Actual reference/native evidence: `docs/reviews/class-icons-b/index.html`. Desktop only; no master merge/deploy. Confirmed canonical-local sync metadata unchanged.

## Generated archive background, shared six-star shimmer and icon concepts — Codex, 2026-11-26

Follow-up on `feature/hero-roster-six-columns` after688eed4. The user requested actual generated icon/background artwork and the detail page's six-star shimmer on the roster. The generated icon proposals were rejected, then the user requested2–3samples based ONLY on the first two attached references, with beauty taking precedence over literal class meaning. Latest abstract A/B/C board: `docs/design/eldervane-ui/class-icons-abstract-options-20261126.png`. These are concept options only; the live collection retains its prior vector class seals pending selection. Rejected generated icons were not installed.

The roster now uses the existing default animated HeroStars/AwakenedStar for6★ (same aura, sheen and glint as detail); lower star counts retain existing presentation and reduced-motion disables the active shimmer. Background now uses the generated charcoal celestial archive WebP, with original source/hash manifest retained in assets/ui/collection/generated; mechanical export via `node tools/ui/export_collection_art.cjs`. Header bounds, enlarged toolbar, six columns and80% body scale remain unchanged. Native four-size layout/flows/save checks pass; collection/detail share the same5.4s glint animation and reduced-motion display:none is verified. App/spec typechecks, full1109/1109Karma and optimized production build pass (existing external fonts:false override; tracked build configuration unchanged). Actual before-after, clip and reports: `docs/reviews/hero-generated-art/index.html`. Desktop only, no master merge/deploy; canonical-local sync metadata unchanged.

## Collection line seals and archive lighting — Codex, 2026-11-26

Follow-up on `feature/hero-roster-six-columns` after bbd24a8. User requested slightly larger search/filter/sort, six original line-art class icons inspired by the attached angular glyph examples, and subtle HSR-like background light patterns. Desktop toolbar controls now41 logical pixels tall (32.8 rendered, previously28), with380px search maximum,74px filter and244px sort minimum; typography14→16logical pixels. Native header and six-column/body80% layout are retained. Six original64-unit SVG seals share2.6-unit strokes and small filled facets, replacing only the collection class glyphs in sidebar/cards. Charcoal background is brighter with static diagonal light, orbit lines and sparse stars in `public/ui/collection/archive-light.svg`; no particle loop/animation. Original art/data/services unchanged.

Native four-size Desktop checks pass for six columns, equal cards, toolbar size, original header bounds, all six glyphs, loaded background and existing flows/save preservation. App/spec typechecks, full1109/1109Karma and optimized production build pass (existing external fonts:false override; tracked build settings unchanged). Review/native before-after and icon sheet: `docs/reviews/hero-class-seals/index.html`. Desktop only; task branch pending visual review, no master merge/deploy. Confirmed canonical-local sync metadata unchanged.

## Six-column roster at 80% — Codex, 2026-11-26

User requested an 80% character-page body with six cards per row, filling the Desktop width while keeping the top menu unchanged. `feature/hero-roster-six-columns` starts from origin/master e753ad0. Sidebar/body use zoom .8; six fluid equal-width columns fill the available area with existing edge padding. The old body width cap is removed; the header retains its original size and bounds with a1536px content cap. Whole-pixel physical card widths remain uniform; class lines/glow scale with the body (3 logical /2.4 physical pixels). Original portraits, data and interaction behavior remain intact.

Native QA passes at1280×720,1440×860,1670×942 and1920×1080, including unchanged wallet/title bounds, six columns, equal slots, two complete rows, original flows and save preservation. App/spec typechecks, full1109/1109Karma and optimized production build pass (existing external fonts:false override; tracked build settings unchanged). Actual before/after: `docs/reviews/hero-roster-six-columns/index.html`. Desktop only; task branch for visual review, no master merge/deploy. Confirmed canonical-local sync metadata remains unchanged.

## Authorized merge of all completed work — Codex, 2026-11-25

The user explicitly requested merging all remaining work into master and continuing. Full remote-branch reconciliation found two independent heads: `feature/hero-collection-charcoal`82191e9 and `fix/battle-no-screen-flash`6c66db5. The latter contains `wip/codex-battle-start`, `wip/codex-ultimate-solo` and `fix/ultimate-backdrop`, so those changes are included exactly once. Integration branch `merge/all-reviewed-20261125` starts from origin/master6d30987. The only conflict was independent sections in AI_HANDOFF; both sets of notes are retained. All121non-document branch-file blobs match their source branches exactly. Older unmerged/no-merge statements below are historical and superseded by this authorization/integration record.

App/spec typechecks, full1109/1109Karma and optimized production build (existing external fonts:false override) pass. Fresh-server native smoke passes: collection at four Desktop sizes with exact card bounds/3px glow, Battle Start93/93loaded with engine time0 until intro completion, and exclusive Ultimate/backdrop/restoration in both Pixi and DOM with zero full-screen white washes. The user authorized fast-forwarding/pushing this validated integration to master. No separate deployment is authorized or performed. Confirmed canonical-local synchronization metadata remains unchanged.


## Larger, brighter class strips — Codex, 2026-11-25

Same task continuation on `feature/hero-collection-charcoal` after826421c. User requested all colors slightly larger and substantially more glow. Class strips now3px (was2px), same bottom anchor; three shared glow layers4/12/24px with1/3/4px spread and70%/35% broad opacity. Bloom remains inside card; size/spacing/selection-frame removal and gameplay data unchanged. App/spec typechecks and native15-card/four-size dimensions,3px/glow/interaction/save checks pass. Before/after/report: `docs/reviews/hero-class-glow/index.html`; details HERO_COLLECTION_CHARCOAL_REVIEW.md. App/spec typechecks, full1048/1048Karma and optimized production build (existing external fonts:false override) pass; no Mobile/master merge/deploy. Canonical-local sync metadata remains unchanged.

## Uniform card dimensions / no selection frame — Codex, 2026-11-25

User requested removing the selected hero's line/frame and equal card width/height. Continuation of the same unmerged `feature/hero-collection-charcoal` task at7027c4d. Removed only the special featured inset/pseudo-border/binding; corner check and keyboard focus stay. Five equal whole-pixel tracks use CSS round where supported, equal-fr fallback elsewhere, with explicit border-box slots. Native15-card checks at Desktop1280/1440/1670/1920 show exactly equal dimensions at each size (189×270;209×298.5625;241×344.28125;241×344.28125px), identical shadows and no selection frame. Existing flows/save preservation pass. No zoom/spacing, hero art, gameplay data or Mobile change. Reference/native before-after/report: `docs/reviews/hero-card-uniform/index.html`; details HERO_COLLECTION_CHARCOAL_REVIEW.md. App/spec typechecks, full1048/1048Karma and optimized production build (existing external fonts:false override) pass; no master merge/deploy or confirmed canonical-local sync metadata change.

## Charcoal hero collection installed — Codex, 2026-11-25

User approved the final charcoal tall-card concept (selected sidebar icon/text both charcoal) and requested implementation with comfortable spacing. Task branch `feature/hero-collection-charcoal` starts from freshly fetched origin/master6d30987. The completed implementation and native review evidence are pushed to the same-named origin branch for review. Earlier Battle Start/Ultimate/flash work remains on its own unmerged branches and is not part of this UI branch. `/heroes` now owns a width-capped full-screen header, class sidebar and five-column tall portrait grid with internal scroll; it opts out of legacy75% zoom only on the exact collection route. Hero-detail and other routes retain prior chrome/zoom. Original art, actual stars/levels, class mapping and save rules are retained. Six-star roster glyphs use a new static opt-out; animated default elsewhere is unchanged. Home bag is reused, news/mail/top-up keep Home placeholder behavior, existing destinations are available from the menu. Search/full names/class/sorts/detail links work.

Validation: app/spec typechecks; full Karma1048/1048 (external no-sandbox config, source maps disabled); optimized production build with the existing external fonts:false workaround; native Desktop1280×720,1440×860,1670×942,1920×1080 verifies card caps, two complete rows, all text/stars/Lv containment,2px neon class lines, selected charcoal icon/text, filters/search/sorts/empty recovery, scrolling/detail/bag/menu/back and unchanged save contents. Original game portraits and native fonts/icons differ from generated draft; card scale is slightly smaller by user request. Reference/native paired review: `docs/reviews/hero-collection-charcoal/index.html`; details `docs/HERO_COLLECTION_CHARCOAL_REVIEW.md`; reproduce `tools/dev/hero-collection-browser.cjs`. Desktop only. Awaiting user visual review; no master merge/deploy. Last confirmed canonical-local synchronization metadata below remains unchanged.
## White screen flash removed — Codex 2026-11-25

User asked to remove the whole-screen white flicker. fix/battle-no-screen-flash starts from fetched master6d30987 and fast-forwards the immediately preceding backdrop/Ultimate/Battle Start stack at b775c1e. The shared playImpactFeel helper no longer creates white overlay nodes, including legacy flashMs metadata; hit-stop/shake/zoom, painted VFX and localized unit feedback remain. No engine/skill/art/save/Mobile changes. App/spec checks and full1107/1107specs pass; native1440×860 real Ultimate impacts produce zero white screen-wash nodes. New native clip, reference pair and report: docs/reviews/no-screen-flash/index.html. Optimized production build passes with the existing external fonts:false override for Google Fonts403; existing warnings remain. No master merge/deploy; canonical-local sync metadata unchanged.

## Ultimate backdrop installed — Codex 2026-11-25

User requested persistent cut-in darkness through the whole Ultimate, with only the caster and its new VFX in front. Task branch fix/ultimate-backdrop starts from freshly fetched master6d30987 and fast-forwards the immediately preceding Ultimate/Battle Start stack at b915856. One-canvas Pixi composition uses world < dimmer < Ultimate foreground, including ground/over/track/particle/projectile layers. DOM fallback mirrors the layer order; HUD/DOM annotations dim and an outside-only shade covers board margins. The transient cut-in no longer adds a second dimmer during a real action. App/spec checks,24targeted specs, full1106/1106specs and optimized production build with the existing external fonts:false override pass. Final native1440×860 Pixi/DOM checks verify the dimmer persists after the plate, caster/new FX are above it, other actors below, next requests blocked, and normal layers restored after completion. Native2560×900 margin pixels match one65% shade within1RGB step. Final corner styling is verified by the native runs and production build. Video/reference pair/reports: docs/reviews/ultimate-backdrop/index.html; details: docs/ULTIMATE_BACKDROP_REVIEW.md. No combat/art/save/Mobile changes, master merge or deploy. Last confirmed canonical-local sync metadata remains unchanged.

## Exclusive Ultimate installed — Codex 2026-11-25

User requested that the battlefield remain held until the active hero finishes Ultimate, with the next Ultimate locked until completion. `wip/codex-ultimate-solo` starts from freshly fetched master6d30987 and includes the immediately preceding Battle Start task via fast-forward from f2e3d85. The battle page opts into `exclusiveUltimates`; standalone engine/sim callers retain their existing default. The engine advances only the committed action's tagged callbacks and caster motion; other pending work, timers, projectiles, fields and stage clock wait. AUTO/manual requests serialize; the authored action lock and delayed hits finish before releasing the gate. Board/Pixi/DOM retain frozen poses and pre-existing effect/anchor clocks; new Ultimate effects play. Visual cleanup follows the same action clock. No authored clip data, damage numbers, resource/save data or Mobile design changed. Native1440×860 Pixi/DOM flows verify a3.3s Bai Long action, held actors/timers and rejected next requests, then Yue Zheng after release; ×4/menu pause/AUTO/cancel/re-entry pass. App/spec typechecks, full1105/1105specs,20standalone hero-sim smoke battles and optimized production build with the documented external fonts:false override pass. Existing style/template/CommonJS warnings remain. Native video, preserved reference pair and reports: docs/reviews/ultimate-solo/index.html; details: docs/ULTIMATE_SOLO_REVIEW.md. Last confirmed canonical-local synchronization metadata below is unchanged. No master merge/deploy.

## Pearl Battle Start installed — Codex, 2026-11-25

Task branch `wip/codex-battle-start` starts from fetched origin/master6d30987 (the sound/bag merges are included). User selected the pearl half-screen opposing cut-ins, long outer tails, scraping sparks; requested removing both English taglines, larger actual map/floor labels and installation in the game. Runtime BattleEntryComponent and generated/runner assets are installed. Required-image failures block and retry; mounted Pixi frame/chunk caches, texture upload, representative offscreen draw paths and a one-off GPU completion barrier prepare before the intro; combat starts only after both actual panel animations and backdrop fade finish. Restart uses the same gate; request IDs/tokens suppress stale work. DOM fallback remains supported. No authored combat/clip/save/stat data changed.

Completed validation: app/spec typechecks, full Karma1054/1054, source/export check; native Desktop Pixi at1440×860 loaded93/93, warmed65textures/1561frames, engine time stayed0 until entry completion. Browser HTTP503 failures block below100%; retry restores the failed Pixi strip and a fresh DOM aura image. Restart cancellation and reduced-motion DOM pass. Native visual proof pauses the actual animation at600ms; the separate unmodified native flow report covers completion/engine gating. Reference/comparison/reports: docs/reviews/battle-start/index.html; full details: docs/BATTLE_START_REVIEW.md. Optimized production build succeeds with the existing external `fonts:false` override; normal build is blocked by Google Fonts403. New entry CSS is9.52KB (soft8KB warning, below24KB hard limit); other style warnings are existing. Implementation is complete on the task branch; no master merge/deploy. Confirmed canonical-local sync base unchanged.

## Sound + bag merged into master — Claude, 2026-11-24

User explicitly requested merging everything into master. Only `feature/claude-sound-service` and `feature/claude-home-bag` were ahead of origin/master 722f3b9; both merged with --no-ff (handoff conflict kept both notes). Earlier "not merged" wording in the two notes below is historical. Merged tree re-checked with app/spec typechecks and Karma before push. No deployment action beyond the push; confirmed sync base unchanged.

## Basic sound effects + SoundService — Claude, 2026-11-24

Branch `feature/claude-sound-service` from origin/master 722f3b9 (not merged; waiting for the user to listen and pick A/B). New `SoundService` (Web Audio, settings per device in localStorage), app-wide tap and dialog open/close hooks, summon and level-up sounds, and a sound card on `/account` (on/off, volume, test buttons). Runtime sounds `public/sfx/{tap,open,close,summon,levelup}.{webm,mp3}` come from `tools/audio/build_ui_sfx.sh` (earshot 1.0 + ffmpeg). Validation: app/spec typechecks, Karma 1032/1032, production build completes (existing budget warnings only), browser check on /account: card renders, files fetch and all ten decode. Details in CLAUDE.md.

## Home bag — Claude, 2026-11-24

`feature/claude-home-bag` from origin/master 722f3b9 (sound branch not included). Home bag dialog with gear/materials/summon tabs, 999 per slot, Use (deep link) and Sell (gear only). Banner and settings moved into the menu panel; menu/summon/settings icons spin in place. `DEV_FLAGS.bagTestSeed` is on for testing. App/spec typechecks and Karma 1042/1042 pass; Desktop browser check passes. No Mobile work, no master merge or deployment; confirmed sync base unchanged.

## Summon integration merge/push authorized — Codex, 2026-11-24

User explicitly requested merging all completed changes into master and pushing it. Fresh full remote-branch fetch confirms five unmerged summon branches are contained in the reviewed `fix/summon-price-sizing` head374347a; the eight-commit stack starts from origin/masterfc20880. It includes stationary/aligned hero cards, shared summon controls/currency payment, the final ancient-page art, gray/orange gate actions and compact lavender Repeat. Working tree was clean, local/remote master matched, and the stack can fast-forward without conflict. Existing app/spec checks, Karma1028/1028, native Desktop single/ten flows and optimized build with the documented external no-font-inline workaround cover this unchanged implementation. Only authorization/handoff notes are added for integration. Actual branch/push state must be queried from Git; no separate deployment action or confirmed canonical-local synchronization update is implied.

## Smaller result Repeat action — Codex, 2026-11-23

User requested a slightly smaller Repeat button and black price field. On `fix/summon-price-sizing` after6b44405, only the result action shrinks410×76→370×68px; its price field goes38%×44px→34%×40px with4px vertical padding. Original bottom-centre22px inset, lavender skin,30×32px page art,18px amount,21px label,12px side padding and opposite-end alignment remain. Gate sizes/colors and payment/save behavior are retained.

Validation: app/spec checks, Karma1028/1028 and optimized build/budgets pass using the same external no-font-inline workaround for Google Fonts403. Native Desktop×1/×10 flows verify370×68px Repeat,40px/34% field, containment/12px insets, centred position, transaction/cancel safety and unchanged gate geometry. Reference/native pairs: `docs/reviews/summon-price-sizing/index.html`; reproduce `tools/dev/summon-pages-browser.cjs`. No Mobile/master merge/deployment or canonical-local synchronization update.

## Compact summon prices / gray single action — Codex, 2026-11-23

User refined the page integration: reduce the page icon37×39→30×32px, amount20→18px and black price box45→38% /48→44px. Page and amount align to opposite ends with12px horizontal padding and at least7px gap. Left×1 returns to the original unfiltered gray/silver skin and dark label; right×10 stays orange. Shared smaller prices also apply to the existing lavender Repeat. Outer button size/action typography, divider, page assets and payment/save rules are retained. Task `fix/summon-price-sizing` continuesef254d9; fetched master remainsfc20880.

Validation: app/spec typechecks, Karma1028/1028 and optimized build/budgets pass (same external no-font-inline Architect override for known Google Fonts403; tracked build config unchanged). Native Desktop×1/×10 gate and result flows verify exact icon/font/price sizes and12px edge insets, gray/orange skins, containment/divider, repeat positioning and atomic payment/cancel. Reference and native before/after: `docs/reviews/summon-price-sizing/index.html`; reproduce `tools/dev/summon-pages-browser.cjs`. No Mobile/master merge/deployment or confirmed canonical-local synchronization update.

## Ancient summoning pages and orange gate — Codex, 2026-11-23

User approved the flat loose-page art with no rolled spine and stronger silver/gold/aurora corners, then requested installation and the original orange gate buttons. Task `fix/summon-ancient-pages` continues the prior seal-controls head8fedc67 (fresh fetched master remainsfc20880). New source/export manifest: `assets/ui/summon-pages`; generator: `tools/ui/export_summon_pages.py`; runtime: `/ui/summon-pages/{standard,gold,aurora}.webp`. The existing currency registry now displays page names/art, all cost/error/confirmation copy uses pages, and both gate counts use the unfiltered orange-gold atlas skin. Result repeat retains its lavender tone. Inventory IDs/balances,1/10 costs, free-test flag, payment rules and available pools are retained, so no migration/grants/conversions were needed. Old stone sources remain as superseded provenance.

Validation: app/spec typechecks, Karma1028/1028, optimized build/budgets via an external local Architect override with font inlining disabled (plain npm build still encounters Google Fonts403; tracked build config unchanged). Native Desktop single/ten flows verify both orange skins, correct page art/accessibility labels, price containment/divider, rates/confirmation copy, exact one-time debit and repeat→confirmation→cancel preserving all other wallets. Full gate1280×720/1600×900 and result captures plus reference comparisons: `docs/reviews/summon-ancient-pages/index.html`; browser report/reproduction script accompany it. No Mobile work, master merge, deployment or confirmed canonical-local sync-base change.

## Three summon seals and shared gate/repeat controls — Codex, 2026-11-23

User selected focus-layout3, bottom-centred repeat, upper-left Back and the supplied framed skin in different colours. Price icon×quantity now sits wholly inside the enlarged black box with a vertical separator. User chose rune stones instead of tickets and three colours: blue/silver, gold and purple/pink rainbow, and explicitly chose1/10 units. Task wip/codex-summon-seal-controls continues the reviewed card fixes at3edd668. Original art/exports: assets/ui/summon-seals; shared UI: SummonButtonComponent. Standard page uses blue/silver stones, silver/cyan action skins and a lavender repeat. Gold/aurora assets and item IDs are ready without enabling new pools.

The standard service now passes an explicit itemCost to the pure pull rule; missing seals are zero and payment is atomic. Gems/other seals/rates/pity/rewards and the legacy gem-helper default remain. No save-version change, currency grants or conversions. Existing free-test flag remains enabled and waives payment; normal affordability/debit uses1/10 standard seals when it is disabled. Current rates/confirmation copy and repeat affordability are consistent.

Validation: app/spec checks, Karma1028/1028, optimized build/budgets with the existing untracked no-inline-font override for external Google Fonts403; actual Desktop paid-mode single/ten cases cover geometry, price containment/divider, centered repeat/top-left Back, exact debit, preserved other wallets and repeat→confirm→cancel. Review docs/reviews/summon-seal-controls/README.md; reproduce tools/dev/summon-seal-controls-browser.cjs. Images are native paused-frame captures, not FPS claims. No Mobile/master merge/deployment or confirmed canonical-local sync-base update.

## Equal projected card-frame margins — Codex, 2026-11-23

User reported that the thinned borders still lean toward alternate sides by column. Task fix/summon-card-frame-centering continues aec3813. Root cause reproduced in actual projected bounds: aura depth offset .04 shifts its centre4.14px from the outer-slot face; the separately offset face/body leaves approximately−.04/1.19px side rims at1280×720, reversed on the opposite side. Aura now shares the card position. Opened/settled hero faces sit on their slot plane with only their painted frame visible; waiting/turning cards retain the thin3D body. Names, stationary opened poses, animated aura and transaction/reveal timing are retained.

Real Desktop single/two ten-pulls cover all15 heroes, projected slot/face/aura centres and equal left/right padding within.001px,5seconds of stable opened transforms, names and unchanged post-pull saves. App/spec checks, Karma1026/1026 and optimized compilation/budgets pass (existing untracked no-inline-font override for Google Fonts403). Reference/native frames and measured before/after bounds: docs/reviews/summon-card-frame-centering/index.html; reproduction: tools/dev/summon-card-frame-browser.cjs. Finite CSS entry animation finishes before captures; scene-time/paused frames, not FPS claims. No Mobile/master merge/deployment or confirmed synchronization-base update.

## Summon card layout and stationary revealed heroes — Codex, 2026-11-23

User requested thinner, flatter card edges and aligned Thai/English names, then explicitly requested no sway after a hero is open. Task fix/summon-card-layout starts at fetched origin/master fc20880. Book cards now have a narrow unbevelled .014-depth body, a full-face rounded mask and a finer painted outline. New book-card-type.ts preloads the existing local Noto Serif Thai600 before texture baking and optically centres/fits both upright name lines. Opened cards hold a fixed position/scale/quaternion after settling; the sideways shot2 camera sway and moving card light are removed. Aura/particles and the original reveal/pull transaction remain.

Validation: app/spec checks, Karma1026/1026 and optimized build/budgets (existing untracked no-inline-font override for Google Fonts403). Four real Desktop cases cover native ×1 intro/open, ×10 skip and all15 heroes via the service's existing deterministic RNG parameter. Names fit and share a visible centre, opened card matrices stay identical for5seconds while aura time advances, no extra save writes or local errors. Native before/after and full-roster screenshots: docs/reviews/summon-card-layout/index.html; reproduction: tools/dev/summon-card-layout-browser.cjs. Paused frame/scene-time checks, not FPS claims. No Mobile work or new master merge/deployment. The preceding fc20880 master push succeeded, but its Cloudflare build bcb7f614-d372-4c81-a85d-c6238700c410 failed with no error detail exposed by GitHub; Cloudflare log access is still needed. Confirmed canonical-local synchronization metadata is unchanged.

## Classic summon controls and authorized integration — Codex, 2026-11-23

User explicitly requested merging all completed changes into master, pushing and deploying. The unmerged preload → gold-card aura → banner layout → fullscreen banner stack is linear through c837492; no unrelated unmerged remote work was found. New task fix/summon-classic-controls integrates the final approved silver/gold skins, blue-crystal medallions, black angled price strip, smaller Noto Serif Thai typography, generated navigation/information icons and rectangular chrome. The idle free-test footer is removed; existing free-mode logic, prices/rewards/pity, confirmation disclosures and cinematic timing are retained. No Mobile work.

Reference / actual Desktop pairs and interaction report: docs/reviews/summon-classic-controls/index.html. App/spec checks, Karma1026/1026 and optimized compilation/budgets are required for publication; Google Fonts403 requires the existing untracked no-inline-font Architect override in this environment. Tracked build configuration remains unchanged. The connected Cloudflare Worker is eldervane; its preceding master check already failed, so verify the exact published commit check rather than assuming push means live. Current Git/publication/deployment status is authoritative; last confirmed canonical-local synchronization metadata is unchanged.

Git/current registries are authoritative. Query `git rev-parse HEAD` / `HEAD^{tree}`; this note never stores its containing commit or tree hash.

## Current UI phase — Desktop first (user instruction, 2026-11-22)

The user explicitly requested deferring Mobile while pages are still being revised. Implement and visually verify Desktop only for current page/UI/flow work; collect responsive/Mobile layout and dedicated phone QA for one later pass after the main Desktop pages/flows are complete and stable, or when specifically requested. Mobile is not a completion blocker for Desktop tasks. Existing typechecks/automated regression suites still run normally. This current-phase policy is canonical in AGENTS.md, PROJECT_RULES §22 and UI_REFERENCE_RULES.md, and supersedes earlier per-task Mobile verification requirements. Mobile evidence already captured before this instruction may remain as historical evidence; do not continue dedicated Mobile work by default.

## Full-screen summon art and floating pool tiles — Codex, 2026-11-23

Branch `fix/summon-banner-fullscreen` continues the user's requested summon stack at2d249dd (origin/master0af5781). Latest request supersedes the old164×127 rail: selected tiles243.2/288×104px at1280/1600, inactive16px narrower, full-bleed real pool art and bottom-right caption. Main art now covers the full viewport; no reserved left gutter. Tiles float over the softened background. The event placeholder stays disabled without invented event content/art. Standard label now uses `.tab-text`; `.active` drives selected width. All implementation is Desktop-only CSS plus that label wrapper.

Two-column/three-row grid places smaller STANDARD SUMMON/title/facts/name text immediately16px above the left information pills; right pity/actions retain bottom alignment. Fixed main framing/video retained; no Mobile/short-landscape, gameplay, preload, aura or save changes. Actual reference/game pairs and reports: `docs/reviews/summon-banner-fullscreen/index.html`; run `BANNER_LAYOUT=fullscreen node tools/dev/summon-banner-browser.cjs`. Both Desktop sizes pass bounds/state/image/caption/gap/no-overlap/no-overflow/dialog/cancel checks, no extra transaction or page/local-resource errors; external font failures recorded separately.

Validation: app/spec typechecks, full Karma1026/1026; optimized production compilation/budgets pass with external font inlining disabled via Architect runtime override (Google Fonts unavailable, tracked config untouched). Gacha styles23.30kB below24kB maximum; existing style/CommonJS warnings remain. No master merge/deploy or confirmed synchronization metadata update.

## Summon gate banner size and steady framing — Codex, 2026-11-23

Branch `fix/summon-banner-layout` continues the user's current summon stack atc6a9f0e (origin/master0af5781). User requested bigger left banners, details lower and fixing the swaying background. Only Desktop CSS changes: rail132→164px, thumbnail2:1→7:4 (standard button132×100.6→164×127px); details statically43.2/54px lower at1280×720/1600×900; the full-image16s `key-breathe` zoom/pan disabled. Existing character video/internal motion remains. No Mobile/short-landscape layout changes; preload, aura, gameplay and saves unchanged.

Actual paired game images, geometry and dialog/cancel evidence: `docs/reviews/summon-banner-layout/index.html`; browser script `tools/dev/summon-banner-browser.cjs`. Paired screenshots pause the video at1s; CSS motion sampled at0/16s separately. New banner bounds remain identical across that old cycle; no viewport overflow, extra transaction or page/local-resource errors. External Google Fonts requests are unavailable in this environment and recorded separately. No master merge/deploy or confirmed synchronization metadata update.

Validation complete: app/spec typechecks, full Karma1026/1026 and both Desktop browser scenarios pass.

## Tighter gold-card aura — Codex, 2026-11-22

Branch `fix/summon-gold-aura` continues the user's summon-preload/Desktop-first stack at89e7c7e; origin/master remains0af5781. Only summon presentation changes: aura quad1.75×2.4→1.5×2.1, shorter smoke falloff, clearer inner gold, actual card scale/quaternion followed through landing/flip. BokehPass's override depth material ignored shader alpha and exposed a full sharp rectangle of background. Aura meshes now live in a separate transparent pass after DOF/before bloom+grading; hollow centre follows the card and no quad enters the depth image. `depthWrite:false`, DoubleSide, normal scene disposal includes the new scene. No preload, card layout/art, timing, transaction or save changes.

Reference/actual Desktop×1/×10 movement/waiting/summary and actual gold tap→intro→close captures: `docs/reviews/summon-gold-aura/index.html`. QA script only instruments development render scheduling, advances all scene updates100ms at a time and draws the final real WebGL frame; paused captures, not native-speed/FPS claims. Isolated saves verify no extra transaction. External Google Fonts are unavailable in this cloud and reported separately. No Mobile work/master merge/deployment or confirmed sync-base update.

Validation completed: app/spec typechecks, full Karma1026/1026; Desktop×1 actual gold opening and×10 Skip. Runtime1/10 auras remain visible/aligned, no depth quads, no extra save transaction or page/local-resource/shader errors. Review paired screenshots before claiming a visual change beyond this scoped aura fix.

## Route-entry summon preparation — completed (Codex, 2026-11-22)

User requested loading library resources upon entering /gacha, before spending gems. Branch `wip/codex-summon-preload` from origin/master0af5781. The page retains an inactive SummonBookComponent: it immediately loads the lazy scene chunk and bounded decoded image cache, constructs/renders the wide-room WebGL scene behind a closed dialog, then pauses its render loop/timeline. Only confirmed real pulls present that canvas. The old1200ms fire-and-forget preload and second TextureLoader download/decode path are removed. Canonical portraits are prepared; intro banners warm after critical room art without delaying room readiness. Failed images/batches can retry.

Confirmation UI and handler wait for room readiness if the user clicks early, so no gems/pity/rewards are committed while preparation is incomplete. Back/repeat disposes that scene and prepares another; route exit releases GPU resources and generation guards prevent late async creation. Reduced Motion skips room preparation and shows the existing2D fallback only after confirmation. Existing artwork, camera/trace timing, rates/costs and repeat guards are unchanged.

Validated: app/spec typechecks; Karma1026/1026; actual prepared-room reuse, no additional room-art requests at confirmation, paused hidden renderer, no early spend, room→book→summary, reprepare and exit cleanup. Native Desktop/phone/Reduced Motion evidence was captured before the user's Mobile deferral; no dedicated Mobile work continued afterward. New Desktop cold-loading check verifies blocked confirmation/handler, cancel and no late WebGL after exiting while resources are delayed. Tools now default to Desktop. Standard production build hits the existing Google Fonts403; production compilation/budgets pass with font inlining temporarily disabled, and angular.json restored unchanged.

Review/reference-game pairs, native reports and scope notes: `docs/reviews/summon-preload/index.html`. Timings are from software WebGL, not real-device/FPS benchmarks. User's current Desktop-first policy is canonical in AGENTS.md, PROJECT_RULES §22 and UI_REFERENCE_RULES.md. No master merge/deployment or confirmed sync-base update.

## Summon book cinematic in game — Claude, 2026-11-22

Branch `wip/claude-summon-book` from origin/master 6562d13, not merged and awaiting the user's review. The summon cinematic is now the approved 2.5D book scene (three.js, lazy chunk), driven by real pull results; the isometric altar scene remains the reduced-motion / no-WebGL fallback. Details are in CLAUDE.md. Confirmed local/cloud synchronization metadata is unchanged.

## Summon page layout B — Claude, 2026-11-22

Branch `feature/claude-summon-banner-page` from origin/master 0682c86, merged into master on 2026-11-22 at the user's request. The idle `/gacha` page now shows the user-chosen layout B: a full-screen featured banner (Lucien, illustration only, no rate-up), a pool-tab rail with an event placeholder, pills for rates/pool/memory, and a pity box with ×1/×10 buttons. Summon logic, dialogs and the cinematic are unchanged. Details are in CLAUDE.md. Codex's unmerged `wip/codex-isometric-summon` touches the first line of `gacha.component.html`. Confirmed local/cloud synchronization metadata is unchanged.

## Isometric summon opening — Codex, 2026-11-20

Work branch `wip/codex-isometric-summon` begins at the shared K7 base. The user asked for a premium, fluid summon opening. Built an elevated night-time altar with a camera push, local projected light and the existing articulated cards lifting from the engraved center. Both the lighting and card flight use the same responsive coordinates. Existing committed-pull outcomes, rate disclosure, hero art, skip, reduced motion and reveal controls remain in place. Production source and the browser review are linked from [the review](reviews/summon-isometric/README.md). Confirmed local/cloud synchronization metadata is unchanged.

## K7 home art and animation — Codex, 2026-11-19

Work branch `wip/codex-home-k7-art` starts from the merged K7 home at `origin/master`. The user asked to carry out [the art spec](art/HOME_K7_ART_SPEC.md). ImageGen produced all 40 production PNGs for the right-hand cards, bottom dock and menu utilities, including four VFX sheets. Runtime files are in `public/ui/home-k7/`. Regenerate them from the tracked source pack with `python3 tools/ui/import_home_k7.py` (Pillow and NumPy).

Hover, visible keyboard focus and touch play the decorative component layers. Arena impacts are scheduled at 180/500 ms, Adventure settles at 45°, and Daily lifts the portcullis by 60%. Touch mode starts the card plays 300 ms apart and activates small icons on pointerdown. Route clicks remain immediate. Reduced motion presents still poses. Missing art uses the existing line glyphs or background fallback. Changes are limited to Home presentation and art import.

The [review](reviews/home-k7-art/README.md) contains actual game captures, videos and the checked-in K7 screenshots used as layout references. The earlier external K7 canvas was unavailable in this checkout. Confirmed local/cloud synchronization metadata is unchanged.

Follow-up on the same K7 branch: the outer compass ring carried gray matte to the edge of its square texture. Its CSS mask now follows the metal ring and four tips while the burst renders above it. The [desktop](reviews/home-k7-art/compass/desktop-comparison.jpg) and [phone](reviews/home-k7-art/compass/phone-comparison.jpg) comparisons show the same three animation positions before and after.

The user approved integrating the completed K7 branch into `master` on 2026-11-19. The fast-forward includes both the art and motion work and the compass fix at the reviewed implementation tip `a175d55`.

## K7 home screen — Claude, 2026-11-19

Branch `wip/claude-home-k7` from origin/master 40ab4bb. User picked mockup K7 (claude.ai canvas, Home K-series): banner-led home, black glass, champagne-gold hairlines, amber `#FFA830` for selection/emphasis. `/home` is now `pages/home/HomeComponent`; the Sky City/classic island moved unchanged to `/island` (IslandComponent, title เกาะลอยฟ้า). The app bar is hidden on `/home` only (`AppComponent.ownChrome`); `/island` keeps the immersive lobby chrome and 75 % `ui-zoom` (moved from /home). Home lays out on a 1600×900 board scaled to the window (`zoom` 0.55–1.2), so phone landscape 844×390 fits.
- Top-left: square profile (account portrait, gold double frame + corner studs) + island name → /account. Top-right: glass wallet (real gems/gold), news, mail, settings (/account), round amber menu button (4-square icon) → panel: world-boss strip + 6 tiles (forge /forge, account /account real; events/missions/achievements/login mock).
- Bottom-left: event banner carousel (auto 5 s, swipe, indicator). Bottom: 5-item menu (icon 42 px = Thai+English text height): heroes, team, armory, summon, Sky Isle. Bottom-right: Adventure card → /tower (real cleared/10), Arena (mock, coming soon), Daily dungeon → /dungeons/training (real remaining daily bonuses).
- Background = main island hero banner, else first team hero with a banner. All mock content lives in `pages/home/home-mock.ts`; mock taps show a "เร็ว ๆ นี้" notice. No save/combat/economy changes. Rajdhani added to the Google Fonts link (English labels).
- Art spec + hover choreography (user 2026-11-19, e.g. Arena swords clash twice then cross): `docs/art/HOME_K7_ART_SPEC.md` — layered static parts animated in code + black-background VFX sheets; sources go to `assets/ui/home-k7/` → `public/ui/home-k7/`. Waiting for the user's generated images.

## Authorized master integration — Codex, 2026-11-19

The user explicitly requested merging the completed `wip/codex-themed-ultimate-cutins` branch into master and pushing it. This authorization covers the branch's completed full-screen map/dock work and the fifteen-hero locked cut-in/VFX set; earlier checkpoint statements about waiting for review/no master merge are historical and superseded by this request. Remote master was verified as an ancestor of completed implementation tip846a821, with a clean working tree and no competing master commits, so integration can fast-forward while preserving every commit.

No implementation changes were needed for integration. The completed code already passed app/spec typechecks and Karma1005/1005, with desktop/phone/reduced-motion source/game comparisons and native manual-cast clips in the three locked-cut-in review folders. Those results remain applicable to the unchanged implementation tree; this integration only updates the handoff notebooks. Deployment was not requested. Confirmed local/cloud synchronization-base metadata remains unchanged; query Git for current branch/tree and verify remote publication after push.

## Final five roster cut-ins — completed (Codex, 2026-11-19)

User requested the next five after the completed ten. Current HEROES registry identifies Vaelric, Draeven, Mordrienne, Sylas and Lucien; these complete the shipped15. Imported isolated1899×828 plates using the locked Bai Long layout/font reference and canonical portraits, plus separate generated alpha aura/particle sheets. Themes: silver/crimson phantom wisps, blood dominion, emerald/charcoal curse ashes, teal dusk wind, and gold/crimson black-miracle light. Short name badges and actual kit ultimate names are baked into the plates; canonical names/skills and generated source IDs are recorded in `assets/ui/cutins/locked-final-five/manifest.json`. Runtime exports use `public/ui/cutins/locked-final-five/` and the existing exporter with --manifest. Correct titles: พิธีศพพันคมดาบ / อาณาจักรโลหิต / เรือนแห่งเถ้าธุลี / ประหารรัตติกาล / ปาฏิหาริย์ทมิฬ.

All ten prior evaluated configuration objects are equal to the completed checkpoint; their source/runtime assets and the shared renderer have no diff. Same76vw × .9 top-left stage, dimming,1250/700ms overlay,650/300ms engine freeze and existing generic preloading. No combat/stat/save changes. All15 current roster IDs now map to cut-ins with two existing runtime layer files. Sequential component coverage checks all15 casts plus a fixture-only unregistered-art fallback.

Validation: app/spec typechecks; Karma1005/1005; five-plate/ten-layer source/hash/crop/lossless RGBA check;18 real desktop1440×860, phone844×390 and Reduced Motion browser cases (new five plus Bai Long), with no page errors or source/bounds/duplicate-text failures. Every actual new-hero cast title/full-name string equals the manifest canonical data in all cases. Ten native recordings show real manual casts with timed cleanup and no page errors. Native frame checks verify a clear plate held across samples plus entry/exit in all ten clips, and extract untouched video-frame posters. Screenshots pause CSS at400ms solely for inspection; videos play normally without freezing/compositing/retouching. The dev server initially retained an incomplete list of newly added public files; after restarting it all15 new runtime URLs returnedHTTP200 and the full browser run passed.

Review/source-game pairs, overview, individual desktop/phone clips and native compilation: `docs/reviews/locked-final-five/index.html` (`five-heroes-1440.mp4`). No new production build for this asset/data extension; the preceding checkpoint documents Google Fonts403 and successful temporary-bypass compilation. Visual approval remains with the user. No master merge/deployment or confirmed synchronization-base update.

## Next five locked cut-ins — completed (Codex, 2026-11-19)

User requested Garrick, Kael, Mirelle, Sylvara and Elira following the locked first five. Imported five isolated 1899×828 plates generated from the approved Bai Long layout/font reference and each canonical portrait, with separate two-row aura/particle sheets. Themes: fortress gold, ash/embers, winterglass frost, emerald forest wind, and warm sanctuary light. Sources/runtime exports and exact crop/hash manifest: `assets/ui/cutins/locked-next-five/` and `public/ui/cutins/locked-next-five/`. `lockedPlate` accepts an asset group path; all ten selected heroes now share the approved stage/animation and baked lightly italic Thai lettering. Badges use the established short display names; accessible text and game data retain the registry full names. Skill titles verified against hero-skills.ts: ยืนหยัดเฝ้าประตู / เถ้าธุลีแยกแผ่นดิน / อาณาเขตแก้วเหมันต์ / ฝนศรมรกต / เขตพิทักษ์แสงอุ่น.

The first-five configuration objects are exactly equal to the locked checkpoint when evaluated, and their source/runtime assets plus shared renderer have no diff. Top-left base76vw × .9, dimming, overlay1250/700ms, engine freeze650/300ms, and generic preloading are unchanged. No combat/stat/save changes. The exporter now accepts `--manifest assets/ui/cutins/locked-next-five/manifest.json`; `--check` verifies immutable sources, sheet crops, hashes and lossless RGBA runtime pixels for both sets.

Validation: app/spec typechecks; Karma 1005/1005 on the serial run; 18 real browser cases covering the new five plus Bai Long at 1440×860, 844×390 and Reduced Motion, with no page errors or bounds/duplicate-text failures. Ten native desktop/phone recordings verify real manual casts and timed cleanup; selected desktop clips were recaptured without the overloaded concurrent test run. `check-locked-cutin-videos.py` verifies a clear plate and entry/exit in all ten native clips and extracts unretouched video-frame posters. Screenshots pause CSS at400ms for inspection; videos play normally with no frozen/composed frames. Browser still capture holds the actual overlay immediately after DOM insertion to prevent its1250ms lifetime expiring between automation calls on a busy host; this fixture never changes the native recorder or product timing.

Review/source-game pairs, overview and individual clips: `docs/reviews/locked-next-five/index.html`; native compilation: `five-heroes-1440.mp4`. No new production build for this asset/data extension; the prior checkpoint documents Google Fonts403 and successful temporary-bypass compilation. Visual approval remains with the user. No master merge/deployment or confirmed synchronization-base update.

## Locked starter cut-ins + themed alpha VFX — Codex, 2026-11-19

User locked the current Bai Long design and requested matching versions of Yue Zheng, Mo Ye, Tang Xun and Lin Xue. User explicitly accepts slight name-diacritic contact with the badge border and stopped further text regeneration. Imported the original four isolated generated plates with their baked skill/name lettering; no blank-badge or failed lettering-edit variants are used. All four match the 1899×828 source ratio and use the existing Bai Long 76vw base, .9 top-left scale, dimmed battlefield and two-layer drift/fade renderer. Themes: gold lion/mountain seal, crimson shadow/petals, jade wind, and lotus healing light. `vfx: 'water'` is the existing shared presentation renderer; the textures provide the four themes. No changes to Bai Long's approved art, fonts, VFX or the shared renderer. Overlay 1250/700ms and engine freeze 650/300ms remain unchanged; no combat/stat/save changes.

Source plates and generated two-row VFX sheets: `assets/ui/cutins/locked-five/`; manifest records immutable hashes, exact crop boxes and runtime hashes. `python tools/ui/export_locked_cutins.py --check` verifies four plates/eight layers against their source pixels. Omit --check to reproduce the lossless WebP exports and any missing extracted layer PNGs; no artistic retouching or live text overlays. Team art/layers already preload through the prior generic path.

Validation: app/spec typechecks and Karma 1005/1005 pass. Fifteen real manual-cast browser cases cover all first five at 1440×860, 844×390 and reduced motion, with correct source/bounds, one baked label/frame, two texture layers, no horizontal overflow or page errors. Eight native recordings cover the four new heroes on desktop/phone and confirm timed overlay cleanup. Shared renderer/Bai Long source diff is empty. Screenshots pause CSS at 400ms solely for inspection; videos run normally with no composed or frozen game frames. Review/reference pairs and individual clips: `docs/reviews/locked-first-five/index.html`; desktop compilation: `four-heroes-1440.mp4`. Native videos are trimmed/concatenated only. User visual review remains pending; small accepted name-border overlap is retained. No new production build was run for this asset/data-only extension; the preceding Bai Long checkpoint already recorded the environment's Google Fonts 403 and successful temporary-bypass compilation. No master merge/deployment or confirmed synchronization-base update.

## Bai Long natural generated VFX — Codex, 2026-11-19

User rejected the rigid geometric water rings/lines and requested separately generated VFX. Replaced only Bai Long's runtime effect with two isolated alpha textures (wake/mist and foam/spray) under the unchanged portrait/frame/readable italic lettering. Layers drift by small different translations and fade; removed the old CSS rings, SVG currents/glint, droplets and generic sweep/rays for Bai Long. Reduced motion hides the generated layers. Both textures now preload with team art before combat. Other heroes and all gameplay timing/damage remain unchanged.

Source/hashes: `assets/ui/cutins/bailong-water-layers.json`; lossless exports under public/ui/cutins. Re-export with `tools/ui/export_bailong_cutin.py`. Review: `docs/reviews/bailong-natural-vfx/index.html`, with separate generated source images, previous/new real game frames and native recordings. App/spec typechecks and Karma 1005/1005 pass; five actual browser cases and two native manual-cast recordings pass, with no page errors or overlay cleanup failures. No master merge/deployment or synchronization-base update.

## Bai Long readable italic cut-in + live water VFX — Codex, 2026-11-19

User explicitly requested importing the selected aura cut-in into the actual game, gently italicizing the readable premium Thai font, and seeing real animated VFX. Only Bai Long now uses the new isolated, generated source `assets/ui/cutins/bailong-aura-italic.png` and lossless runtime WebP; the other nine themed heroes retain the last committed art/layout. The rejected screenshot-extraction attempt was archived outside the repository at `/workspace/abandoned-reference-cutout-2026-11-19`, not imported or committed. No screenshot HUD holes or battlefield pixels are used in the new art.

Bai Long uses baked readable lightly italic Thai lettering, accessible image text, no duplicate live title/name frame, native artwork aspect ratio, a 76vw base at the existing .9 top-left scale. Presentation-only animated water ripples, traveling current strokes, gold edge glints and twelve droplets run inside ThemedCutinComponent. General sweep/rays are masked away from the lettering. Reduced motion hides all water motion and retains the existing static/fade path. Skill events, damage, stats, targeting and the existing 650/300ms engine freeze and 1250/700ms overlay lifetimes are unchanged. The separate battlefield water-wave drawn in the earlier generated mockup is conceptual; actual combat keeps the existing skill FX.

Validation: app/spec typechecks; Karma 1005/1005; five desktop/mobile/reduced-motion/legacy browser cases; two native manual-cast recordings with successful overlay cleanup and no page errors. Production compilation passes with the temporary font-inlining bypass for the environment's existing Google Fonts HTTP 403, with angular.json restored unchanged.

Review and real manual-cast screenshots/clips: `docs/reviews/bailong-aura-live/index.html`. Browser screenshots are actual game frames paused at 400ms for inspection; video is native Chromium recording at normal animation speed with no frozen/composited frames. Re-export the asset using `python3 tools/ui/export_bailong_cutin.py`. Other portraits/banners and map assets are unchanged. No master merge or deployment; confirmed synchronization metadata is unchanged.

## Themed ultimate cut-ins — Codex, 2026-11-18

### Name-frame and typography correction — Codex, 2026-11-18

User requested reviewing one hero at a time after identifying inconsistent/missing name frames and misplaced text. Reviewed all ten source plates and references, then calibrated each hero sequentially. Skill/title and hero-name slots now have separate per-art positions, sizes and widths. Bai Long, Mo Ye and Lin Xue use their existing baked small gold badges; the other seven receive a live double-line gold/burgundy SVG badge. Tang Xun and Kael receive the missing title stars. Thai text uses the existing self-hosted Trirong font in gold/ivory italic styling; long skills/names have individual sizes and stay on one line. The top-left anchor, 10% shrink, aura/impact animations and gameplay timing are unchanged.

Validation: app/spec typechecks and Karma 1005/1005, including all ten consecutive casts switching between embedded/live badges without duplicate frames. All 23 latest browser cases pass with a framed name, fitted text and no page errors/overflow. Production compilation passes with the temporary font-inlining bypass for Google Fonts HTTP 403; angular.json restored unchanged. Updated actual desktop/mobile and reduced-motion screenshots, comparison pages and normal-playback clips are under docs/reviews/themed-cutins. Actual images are browser captures after a real manual cast, with CSS animations paused at 400 ms for inspection. Remaining visual differences are explicit: source art composition and some large plaque outlines still differ from the concepts, and live text is not the concepts' painted lettering. User aesthetic approval is pending; no claim of exact reference equivalence. No master merge/deployment; confirmed sync metadata unchanged.

User approved style 3 for ten heroes (Bai Long, Yue Zheng, Mo Ye, Tang Xun, Lin Xue, Garrick, Kael, Mirelle, Sylvara, Elira), with extra dynamic VFX/aura and a 10% size reduction. Branch `wip/codex-themed-ultimate-cutins` continues the reviewed map/card/prototype stack at be368b2. Ten isolated alpha art plates and approved references are retained under assets/ui/cutins and docs/reviews/themed-cutins; runtime exports use public/ui/cutins. Generic ThemedCutinComponent draws the plate, live localized text, per-hero aura, rays, energy sweep and motes. The stage enters with impact overshoot and settles at scale(.9), origin top left, base 70vw. Full-screen shade is 65%. Timed presentation lasts 1250 ms / 700 ms reduced motion; combat freeze remains unchanged at 650 / 300 ms. Team cut-in images preload before battle. Five unselected heroes keep the previous cut-in. No engine/stat/save changes or master merge/deployment.

Completed: app/spec checks, Karma 1005/1005, 23 actual manual-cast browser cases (all ten desktop/mobile plus three reduced-motion cases), no page errors or bounds failures. Production compilation/budgets pass with font inlining temporarily disabled for the environment's existing Google Fonts HTTP 403; angular.json restored unchanged. Approved-reference / actual-game pairs, native frames and real playback clips: docs/reviews/themed-cutins/index.html. Re-export assets with tools/ui/import_cutins.py; reproduce browser checks with tools/dev/cutin-browser.cjs. Original portraits/banners unchanged. No master merge/deployment. Confirmed local/cloud synchronization metadata remains unchanged.

### Ultimate cut-in prototype — user follow-up (Codex, 2026-11-18)

User asked to try the suggested Persona 5 / Brown Dust 2 inspired direction. Same review branch `fix/fullscreen-map-art`. Original Eldervane hero banner art sweeps across a broad diagonal gold/burgundy band over a dimmed battlefield; larger skill/name typography. No external game artwork copied. Display lifetime 950 ms (650 ms reduced motion); existing engine/Pixi/DOM freeze remains 650/300 ms, with damage and cast timing unchanged. Reduced motion uses a stationary reveal/fade. Real manual Bai Long ult clicks checked on desktop 1440×860, phone 844×390 and reduced motion, no page errors. PNGs are unchanged frames extracted from the recorded browser videos; 5-second MP4 clips show the actual sequence. App/spec typechecks and Karma 1004/1004 pass. Review: `docs/reviews/ultimate-cutin-prototype/comparison.html`. Other hero banners may need focal-point review; this is a concept prototype awaiting user visual feedback. No master merge/deployment or synchronization-base change.

### Bottom hero cards enlarged — user follow-up (Codex, 2026-11-18)

The user requested larger bottom hero card frames using the free space below the grid. Same `fix/fullscreen-map-art` review branch. Full-screen `.party-in` now spans the safe viewport width; combat `.bar.compact` overrides the generic menu 75% zoom and uses the existing dock height. Desktop cards grow from ~164×87 to ~243×126 px. Landscape phones use a portrait-left / skills-right arrangement (~148×54 px at 844×390). Combat cells/lanes/terrain geometry and control handlers are unchanged. App/spec checks and Karma 1004/1004 pass; real desktop 1440×860 and phone 844×390 screenshots/bounds checks pass with no page errors or card/viewport/lane overlap. Previous-reference / updated-game pairs: `docs/reviews/battle-dock-size/comparison.html`. No master merge/deployment; confirmed synchronization metadata unchanged.

## Full-screen forest map import — Codex, 2026-11-18

User supplied `iloveimg-compressed (16).zip` and requested trying all three maps in game. Branch `fix/fullscreen-map-art` from origin/master 9544059. Untouched PNG sources/hashes in `assets/backgrounds/fullscreen-2026-11-18`; lossless WebP replaces forest-1/twilight-1/misty-1. Current stage assignments retained. New `battlefieldCut` metadata and `artworkViewport()` fit a centered square-cell 16×3 board on the clearing above the dock; full-screen background is one cover image, bottom aligned, with no duplicate lower strip. Preparation and sprite lab use the existing arena path; Ascension maps retain their existing sizing. Source pixels are unchanged. Mobile cover crops top sky; the board stays narrower than the full artwork when needed to preserve square cells and dock clearance.

Validation: app/spec typechecks, 1004/1004 Karma, production compilation with temporary font-inlining bypass (Google Fonts HTTP 403; config restored), six real browser map/viewport checks plus four live loading/combat smoke runs (Pixi floors 1/4/10 and DOM floor 8), no page errors. Paired source/game review: `docs/reviews/fullscreen-maps/comparison.html`. No gameplay/save changes. This task is a preview on the task branch; no new master merge or deployment. Existing confirmed synchronization metadata remains unchanged.

## Branch integration — user-requested master merge (2026-11-18, Codex)

The user explicitly requested merging every branch still outside master. Integrated `feature/eldervane-ui-design-references`, `wip/codex-echo-trial`, `feature/claude-gilded-hero-detail`, `fix/star-ascension-aura`, and `feature/claude-battle-fullscreen` from remote master `3245cfa`, preserving their history and branch tips. Earlier pending-review/no-merge statements for these branches are historical and superseded by this request. Documentation conflicts retain both work streams; BattleComponent teardown retains engine disposal plus loader/cut-in cleanup. No gameplay values were retuned. Canonical local/cloud synchronization metadata is unchanged.

Validation: app/spec typechecks; 1003/1003 Karma specs; 40 shipped-roster AUTO/TACTICAL simulation battles. Standard production build is blocked by Google Fonts HTTP 403 in this environment; production compilation/budgets pass with font inlining temporarily disabled, with angular.json restored afterwards. Real Chromium checks at 1440×860 and 844×390 pass for hero detail, Echo loading/fullscreen combat, ultimate cut-in, and disposed session on exit, with no page errors. Remote publication is verified separately after the merge commits are pushed.

## Latest task — Star Ascension aura and hero detail frame (Codex, 2026-11-18)

Branch `fix/star-ascension-aura` continues the Star Ascension work from `feature/claude-gilded-hero-detail`. Last confirmed shared base is `a49da3b`.

- The next star and full 6★ row use a soft CSS aura. Full stars have a masked shimmer, and an upgrade plays a short glow on the newly lit star. Reduce Motion disables the looping animation.
- The 6★ refinement adds an individual champagne halo and stronger sheen to each star. The pass starts 360 ms later on each successive star. A real 5★ → 6★ upgrade verified that the effect starts at 6★ and that Reduce Motion keeps a static halo.
- The next revision uses the transparent `star_fire` texture and smooth CSS flame wisps with a staggered sheen. `HeroStarsComponent` and `AwakenedStarComponent` share the effect across ascension, the hero overview, collection grid/list, island party and hero sheet, armory, formation and battle preparation. Below 6★ the original glyphs or painted stars remain. The active portrait caption is visible on the ascension tab, including on landscape phones.
- The current 6★ effect combines the approved gold mist and gemstone glint previews. Base opacity and the first animation keyframe keep the sweep and glint hidden during their staggered delay, fixing the white flash on mount. Unlock glow stays behind the 6★ icon. Browser checks cover the first and active phases, the 5★ → 6★ upgrade, and Reduce Motion.
- The follow-up increases the dust and four-point glint size and visibility and starts their fades sooner. Chrome measured visible dust at about 1.0 s and visible glint at about 1.7 s after a 5★ → 6★ upgrade. The sweep and glint are still transparent on entry.
- Hero-detail tabs share the panel frame. The star tab uses matching section dividers and headings and removes duplicate hero labels and the upgrade-success message. The star cost, perks, and save use the existing roster rules.
- Checked Kael on real Chrome at 1440 × 860 and 844 × 390. Verified the 3★ → 4★ upgrade, the 6★ aura, Reduce Motion, insufficient Memory, and right-panel width across all tabs. The portrait fallback was checked for horizontal overflow at 390 × 844.
- App and spec typechecks passed. Karma passed 978 tests and the production build succeeded. Hero-detail component CSS is 23.95 kB against a 24 kB error threshold.

## Previous task — Gilded Ember UI + hero detail page (Claude, 2026-11-17)

Branch `feature/claude-gilded-hero-detail` from origin/master 3245cfa. User approved a design direction in a claude.ai canvas mockup (HSR base + Genshin-style gold accent, 4 iterations): warm ink + champagne gold + burgundy, no purple/blue, one ornament motif (four-point sparkle + gold metal ring), no scroll/corner filigree. Locked rules I–V incl. **V: phones are landscape-only** (design every page for short landscape screens; portrait gets a rotate prompt — the app-wide prompt is NOT implemented yet).

- New shared tokens/mixins `src/app/shared/_gilded.scss` (colours, fonts, `foil`, `spark`, `glass`, `btn-gold`, `btn-glass`, `ring`). Future page reskins use these; add colours there, never per page.
- `/heroes/:uid` rebuilt: fixed full-screen banner (under the 76 px app bar) + slow gold ring + embers; vertical tabs I–V (glass highlight, arrow keys up/down/left/right); right column = Latin name (Cinzel Decorative foil, `LATIN_NAME` map for two-syllable names) + Thai name, class medal from `GENERATED_ICONS['class-<cls>']`, stars, chips, level/EXP/power; scrollable panel (stats / one selected skill card + picks / gear / growth = stars + potions + BT + training slot); actions (gold "อัปเลเวล" = existing `useMax`, or Breakthrough when ready; glass "พัฒนา" → growth tab); roster strip (7 heroes around current, selected large + glowing). All previous functions kept; desktop fits one viewport, short-landscape layout at max-height 500px.
- Removed old hero-detail-only styles: `poster-banner/reference-overview/stats-reference.scss`, `shared/_hero-detail-panels.scss`, hero rules in `styles.scss` + `_citadel-pages.scss`. Added Cinzel Decorative to `index.html`. Spec updated (`phase4-pages.spec.ts`).
- Validation: app/spec typecheck, Karma 978/978, production build (hero-detail style 22 kB: over the 8 kB warning, under the 24 kB error). Browser checked 1440×860 (Kael, Lin Xue, all tabs) and 844×390. Revision: desktop content compacted so every tab fits one 1440×860 screen without scrolling (overview stats as 2-col grid, growth 2 columns, skill picks + basic attack in one row); edge scrim lightened, soft dark halo only behind the info column. Revision 2 (user 2026-11-18): desktop page at 75 % (`zoom: .75` on `.detail`, height compensated) · roster strip starts with the current hero (leftmost) then the next ones · growth tab premium (star medals with breathing next star, n★ → n+1★ leap card, Memory bar, perk timeline, item cards for potions / BT stones, slot toggle, link pills; styles in global `shared/_hero-detail-growth.scss` scoped to app-hero-detail to stay under the 24 kB component budget) · new optional `HeroArt.bannerMirror` → banner mirrored when the hero stands right of centre: bailong, moye, mordrienne (checked all 15 at 1440×860). Revision 3 (user 2026-11-18): **global UI scale** — AppComponent toggles `html.ui-zoom` for menu pages (heroes/team/armory/forge/account/tower/dungeons) + Home; styles.scss `zoom: .75` on desktop (min-width 901, min-height 501) with `--ui-zoom` for screen-height pages (`calc(100dvh / var(--ui-zoom) - …)`). Summon cutscene/gacha and battle measure the window (dvh / innerWidth) so only their top bar is zoomed. Checked every page + an island building tap at 1440×860. Hero page text ~+12 %. Growth tab = user-chosen design A "Constellation of Ascent" (canvas option A): six star nodes on an arc (lit / breathing next / dim, `constellation()` + `constellationLinks()`), n★ → n+1★ leap, three fact cards (stat gain, unlocked perk `nextPerk()`, Memory cost), Memory bar, full-width gold star-up button, level header with training-slot toggle, potion / BT item cards + link card. Styles in `shared/_hero-detail-growth.scss`. Stars now use the painted gold star from `public/ui/symbols/emblems.webp` (`app-ui-symbol name="star"`: constellation nodes lit/next/dim via filters, the stars beside the name, the n → n+1 leap). Art spec for a dedicated icon + star-up VFX set: `docs/art/UI_ICON_VFX_SPEC.md` — **delivered** (user Eldervane_Gilded_Ember_UI_VFX.zip, 2026-11-18): sources tracked unchanged in `assets/ui/gilded/` → `tools/ui/import_gilded.py` (Pillow + numpy; icons 256 px WebP, VFX 4 × 3 sheets un-mixed from black to real alpha, 1024 × 768) → `public/ui/gilded/`. Hero page: painted star_lit / star_empty / star_awakened (6★) in the constellation, beside the name and in the leap; section icons star_up / level_up; hero_memory on the Memory card + row; ring_frame around potion / BT icons; training_slot, breakthrough icons. New generic `shared/sheet-fx.component.ts` (one-shot WAAPI sprite-sheet player, reduced motion = skipped): star-up = pillar + burst on the node that lit; potion use = level ring; Breakthrough = seal shatter, both on the level bar. Black-background sheets needed real alpha because the page's stacking contexts stop `screen` blending from reaching the art (it showed black squares). Not yet used: sparkle, divider. No per-hero Hero Memory art exists (per-hero art = Breakthrough stones only, unwired). Revision (user 2026-11-18): identity block below the name (class / chips / level / power) shows on the overview tab only · desktop layout breaks out of the app column (`--full: 100vw / var(--ui-zoom) - 96px`) so tabs hug the left edge and info the right · constellation rebuilt: slow-rotating astrolabe rings, smooth glowing arc (`M6 78 Q50 -42 94 78`, lit share `arcLit()`), twinkling sparkles, next star inside a rotating ring_frame, centrepiece medallion = next star art with its number, facts as a divided strip · level/breakthrough VFX moved to the growth tab's level header. Then: fixed sideways page scroll (info halo overflowed the right edge; `html.ui-zoom body { overflow-x: clip }` as a guard) · skill picks 84 px + larger skill card text · gear slots with ring_frame, gear tab = large cards. **Memory Mosaic** (user concept image 2026-11-18): growth tab split into tab V "เลเวล" (level header + VFX, training slot, potion / BT cards) and tab VI "อัปดาว". Star tab: the hero banner cut into six clip-path shards around a hub (`shards()` in the component: irregular perimeter, gutters, pushed outward 7 % from the hub; lit = colour, next = pulsing + glowing gold outline, locked = grey + lock), CURRENT → NEXT + 6-star row caption; right panel = ordinal title (FIRST…SIXTH STAR), NEXT UPGRADE ribbon, real HP/ATK/DEF now → next star (`starDeltas()` via heroStats with star+1), STAR BONUS = next perk, materials Hero Memory have/need + Universal, unlock button. No gold cost / star names are invented (game has none). Background art dims on this tab. Styles: global `shared/_hero-star-mosaic.scss`; the old constellation code/styles were removed. Per-star dedicated memory art can later replace the banner shards. Revision (user 2026-11-18): shards now meet at the hub (no centre hole / medallion), gold glowing frames (lit) + a light streak running around the next shard (`.runner`, pathLength 100) + twinkling sparkle glints on frame corners, next star = looping golden ignition (`app-sheet-fx [loop]="[3, 7]"` on the burst sheet, new generic `loop` input), narrower info column on this tab. Bottom action buttons (อัปเลเวล / อัปดาว) removed from every tab. Overview shows skill icons (tap → name, cooldown, rank N / max + pips, current values, link to skills tab). Art spec for per-star memory images, frame pieces and VFX: `docs/art/MEMORY_MOSAIC_SPEC.md`. **Memory Mosaic cancelled (user 2026-11-18)**: star tab shows the normal banner again; right panel rebuilt as the user's "Star Ascension" reference (title, CURRENT → NEXT, 6-star row with the next star in a pulsing ring, STAT / BEFORE / AFTER table, burgundy STAR BONUS ribbon, MATERIALS row, pointed gold confirm button) and fits 1440×860 with no scroll. Stars 1–5 = plain gold; **6★ full = blazing row** (fire aura, looping burst flames behind every star, masked shimmer sweep, rising embers; overview stars flicker). `star_awakened` (pink/rainbow) reserved for a future 7★+. Level tab has a large EXP bar (`.lv-exp`). Styles `shared/_hero-star-ascend.scss` replace `_hero-star-mosaic.scss`; shard code removed. Karma 978/978, build OK.
- Open: other pages still use the old Citadel look · app-wide portrait rotate prompt (rule V) not done · light banners reduce left-tab contrast slightly. Not merged; awaiting review.

## Latest task — full-screen fight, pre-battle loading screen, ultimate cut-in (Claude, 2026-11-18)

Branch `feature/claude-battle-fullscreen` from origin/master 3245cfa (worked in a separate worktree; not merged — awaiting review). User asked for three things on every fight (tower floors + daily dungeons; `/lab` shares the component), with two screenshots of another landscape gacha game as the layout reference (concept only, no art copied):

- **Loading screen** (`BattleComponent.enter()` = the start / retry buttons; `start()` itself is unchanged and still synchronous): random banner of a team hero (`heroArt`) full-screen + stage title + gold progress bar. Meanwhile `battle/render/battle-preload.ts` fetches + decodes every image the fight can draw — the list comes from `battle/render/battle-assets.ts`: `sheetFxNames(def)` (the old Pixi `preloadFx` list, now shared + `retaliateFx`), `stageMonsterSprites(stage)` (every wave, reinforcement, survival horde and everything those monsters summon, transitively), `battleSpriteFiles(sprites)` (sheets + FX strips + their hitFx + class projectiles). With the Pixi renderer each strip goes through `Assets.load(spriteUrl(file))` — the same URL the layer uses, so it lands in Pixi's cache — and the Pixi chunk is imported; other images (stage background, team banners/portraits for the cut-in) via `HTMLImageElement.decode()`. 6 at a time, 6 s per file, 10 s overall budget, failures skipped. Holds at least 1 s (0.6 s reduced-motion), then the engine starts and the cover fades (0.42 s). The board mounts underneath while loading. Leaving / `prepare()` cancels it.
- **Full-screen field** (`fullscreen()` = not placing, not lab): `html.battle-full` (no page scroll; the app menu bar hidden, `app-battle` raised above the chrome); `.lab.fighting.battle-full` fixed to the window. `fullscreenViewport()` (battle-viewport.ts): square cells, 16 columns across the window when the height allows, the board reaches the bottom (ground strip = `foot`), extra sky only as far as the art reaches (`zoom` / arena), party dock (`--battle-dock`, cards drawn at `--party-cell` capped 84/60 px) floats bottom-centre and may cover only decorative floor, never a lane. Wider-than-tall windows centre a height-fitted board over a blurred copy of the stage art. HUD floats at the window corners (wave/clock top-centre, speed/menu top-right, focus card top-left). Styles: new global partial `shared/_battle-fullscreen.scss` (Gilded Ember token values mirrored — `_gilded.scss` is only on the unmerged hero-detail branch; switch to it once that lands).
- **Ultimate cut-in**: a player hero's `cast` event of kind `ult` (tap or AUTO) → `ultCutIn()`: slanted burgundy/gold band at the top-left with the hero banner, ULTIMATE + skill name + hero name, sparkles; the field holds still 0.65 s (0.3 s reduced-motion) through the existing hit-stop path (`hitStopUntil` → engine steps and the Pixi game clock wait; `playImpactFeel({hitStopMs})` pauses DOM animations). Game time does not move, so cast timing / damage are unchanged; bots / sims / balance never run the page. Enemy ultimates and ordinary skills do not cut in.
- Tests: `pages/battle/battle-fullscreen.spec.ts` (viewport fit, preload lists incl. summons + Stage 10 boss FX, html class on/off, cut-in + frozen tick, no cut-in for enemies / skills, loading → auto start, cancel). App/spec typecheck, Karma 989/989, `ng build` OK (existing budget warnings only). Browser: 1440×860, 844×390, 1920×1080 tower/dungeon/lab; screenshots in `docs/battle-fullscreen-review/`.
- Open: reduced-motion styles not checked in a browser (CSS only) · in a hidden/background tab image decode stalls, so the loader waits for its 10 s budget there · the cut-in band covers the top lane's heads for ~1.5 s on short phones · the lab keeps its old (non-full-screen) layout on purpose.

## Previous task — combat motion: steady walk, no sliding attacks / skills (Claude, 2026-11-16)

Branch `fix/claude-combat-motion-smooth` from origin/master 41a3bc3. User: "เดินกระตุก ๆ ไม่ลื่นไหล และยังเดินไปตีไป … เดินถึงเป้าค่อยตี หรือเดินให้ถึงระยะตีก่อนค่อยตีหรือสกิล … ขอสมูท ๆ".

- Root causes (measured with the new `npm run motion-audit -- [floors] [seeds] [--verbose]`, real battles of the starter team): (1) the step timer is counted in whole ticks (1.5 cells/s → a step every 14 ticks) while the body glided at the nominal speed → it arrived early and dipped to ~0.2 cells/s at every cell border; (2) ranged basics / heal bolts started while the body was still travelling (slid ~0.8–1 cell during the shot); (3) the body kept gliding (cell remainder, melee stance) while attack / skill / cast clips played; (4) after the hit frame a unit walked on with the attack clip still playing.
- Fix (generic, no hero ids): `walkCadence()` (buffs.ts) = real ground speed of the step cadence → `glide()` cruises at it with a 0.1 s ramp (`GLIDE_RAMP`, `GLIDE_SLACK`) · `BattleUnit.plant` + `plantFor()` / `planted()` — the body stands for the whole attack / skill / monster swing / any cast bar (forced or skill movement = logical cell changes = shown at once) · `walkStep()` = every voluntary step (frees a plant past its hit) · heroes: a ready ranged basic waits for the arrival (`SkillSystem.basicReady`) · view: `attackRecoveryAt()` (sprites.ts) — a unit that walks on after the hit drops the recovery frames for the walk cycle (`UnitClip.pose` + DOM `app-unit-sprite`), battle `planted()` honours the engine plant.
- Deliberately NOT changed (each was tried and measured): carrying the tick remainder into the step timer (units 5 % faster → legacy F9 9/12 → 0/12) · holding the next step until the attack clip ends (shipped F7 AUTO 98 → 55 %) · monsters waiting for the arrival before a shot / cast (legacy F10 TACTICAL 31 → 15 %). Monsters act on the same ticks as before and simply stop where they are.
- Result: clips that slid 24 % → 0 % (heroes), 7 % → 0 % (monsters) · walking speed jumps 5 % → 0.4 % of ticks · on-screen (lab F5, 120 ms windows) walking speed within ~±10 % of its median.
- Balance (not tuned, measured before / after): `hero-sim 40` shipped starter team — win rates identical on F1–F10, clear time +0–2 s · `balance 150 rec 10` legacy — AUTO 11 → 13 %, TACTICAL 26 → 28 % · F1–F9 legacy 100 % both.
- Tests: new `battle/engine/combat-motion.spec.ts` (steady walk heroes + monsters, ranged arrive-then-shoot, melee stands for the swing, wind-up holds the body, real fights F1/F3/F6 without a travelling clip) + `render/unit-clip.spec.ts` (recovery cut). App/spec typecheck, Karma 978/978. Checked in the real game (`/lab?floor=3`, `?floor=5`, Pixi, no console errors).
- Open: a melee unit whose target leans half a lane away toward another opponent can stand without contact until the target turns back (existing melee-contact rule, not changed) · monsters that stop mid-cell to shoot finish their walk after the clip · DOM renderer recovery cut is untested in a browser (Pixi is the default). Merged into master 2026-11-17 on the user's instruction.

## Echo Trial rework — Codex, 15 November 2026

Branch `wip/codex-echo-trial`, based on freshly fetched `origin/master` 41a3bc3. Only Skill Trial changes: single dynamic mirrored hero encounter; normalized tier/class stats; Basic/S1/S2 AI; no ultimate/gauge/revive; Echo healing .60, shields .70, CC cap 3s; short spectral spawn/death presentation on DOM/Pixi. User follow-up changed the cyan/green treatment to Shadow Violet (dark purple/indigo, faint shadow mist); eye pixels receive the shared tint, with no inaccurate per-face mask. Existing reward pipeline and other daily dungeons retained. Profile: `core/data/echo-trial.ts`; runtime copies: `core/rules/echo-trial.ts`. `/echo-lab` previews all 15 shipped heroes side by side. Spec and visual evidence: `docs/ECHO_TRIAL_SPEC.md`, `docs/reviews/echo-trial/README.md`. Player definitions/art are unchanged; no generic hero-summon effect exists, and eye masking is skipped per spec. Balance values are provisional, not a roster rebalance. Validation: app/spec typecheck, 981/981 Karma, production build, 20 shipped-roster simulation battles; browser 5v5 victory/reward flow plus mobile DOM (no overflow/errors) passed. Local untracked `karma.ci.cjs` was preserved and is excluded from commits. No merge/deploy. Last confirmed local/cloud sync metadata below is unchanged.

## Previous task — Forest Oblivion, Stage 10 boss (Claude, 2026-11-08)

Branch `wip/claude-forest-oblivion` from origin/master 09da627. User supplied `forest_oblivion.zip` (body sheets + 14 VFX) and the full gameplay/VFX spec: stationary, attacks right→left, 4 skills, Break → Core Exposed, Phase 2 at ~50 %, death in place, persistent VFX must not hide telegraphs.

- Sources tracked unchanged in `assets/monsters/forest-arc/oblivion/`. `tools/sprites/forest_arc/art.py` adds the boss (target 170 px, castDriven crush/eruption/mist/pulse, SEQ) + `unmix_white` for white-page VFX, auto 4×2/3×2 grids, `bakeAlpha` for long loops → `enemy-fa-forest-oblivion.png` + 14 `fx-fo-*.png`. `npm run sprites:optimize` run.
- Skills (provisional numbers): Oblivion Root Crush (FRONT_RECT_2X3 190 % + knockback 1) · Corrupted Root Eruption (`groundTargets` 2 warned cells, 120 % + slow + root 1 s; interruptible MEDIUM) · Dark Mist Collapse (monster FIELD RECT_3X2 7 s: move ×0.6, AS ×0.8, healing ×0.7 by occupancy) · Oblivion Pulse (4 s charge with no damage, Break 150 → `exposed_core` ×1.5 5 s; wave = 150 % to all heroes + `oblivion_corrosion` DEF ×0.85). Old Oblivion skills removed.
- Phase 2 `oblivion_awakening` at 50 %: AS ×1.15, cooldown ×0.8, eruption 3 cells, mist 10 s (new generic `BossPhase.replaceSkills`). Death FX in place; mist ends SOURCE_DIED.
- Generic engine additions: `MonsterSkillEffect { type: 'FIELD' }` (FieldSystem with the monster side) · `BossPhase.replaceSkills`. Sprite lab draws monster fields.
- Visual wiring in `sprites.ts`: anchor `core`, statusFx (exposed_core, oblivion_awakening — under layer so Core Exposed stays visible), damageFx, deathFx, monsterFx, fieldFx, preloadFx. Checked in the sprite lab (Pixi) via Playwright.
- Validation: app/spec typecheck, Karma 971/971. Balance (not tuned) `npm run balance -- 30 rec 10`: AUTO 7 % · TACTICAL 43 %.
- Open: Root Hold Loop not supplied · mist loop reads very dark · Phase 2 `interruptSelf` cancels a Pulse in progress · values provisional. Not merged; awaiting review.

## Previous task — Forest Arc monster roster, tower Stages 1–10 (Claude, 2026-11-05)

Branch `wip/claude-forest-arc-monsters` from origin/master 9f76c2e. User: "pull ล่าสุด, อิงเอกสารเป็นหลัก, เอามอนเดิมออกจากเกม เหลือ slime, สร้างมอนตามเอกสารเป็น object กลม ๆ". Spec = project doc `claude/eldervane-monster-spec-s1-10.md` (16 monsters, LOCKED: existing Slime smaller · Alpha Wolf first on S3 · Forest Oblivion S10 never moves · Elder Treant S7 boss). User answers 2026-11-05: dungeons keep the legacy stats; new stats borrowed from the closest legacy monster; principal skills implemented now with provisional values.

- New `core/data/monsters-forest-arc.ts`: 15 monsters + 16 skills (forest_goblin, goblin_archer, forest_wolf, alpha_wolf, mushroom_creature, thorn_slime, mist_bat, young_treant, mist_wraith, corrupted_wolf, corrupted_treant, dark_shaman, mist_witch, elder_treant, forest_oblivion) + Forest Slime kept in monsters.ts (`animation.displayScale` 0.8 provisional). All mocks = circles (`visuals.ts mock_fa_*`). Every stat borrow is commented per monster. Tag `forest_arc` on all.
- Skills only on the six principal enemies: Alpha Howl (2 s, interruptible HIGH, `alpha_pack_command` ATK ×1.25 AS ×1.2) + Charge-Claw · Mist Shift (untargetable, LEAP_BEHIND backline, follow-up) + Spectral Slash · Weakening Hex (`weakened`) + Dark Chant (`dark_chant_buff`) · Black Fog (`black_fog`, 2 × 2 at cast time) + Veil Curse (`veil_curse`) · Elder Treant: Heavy Root Slam / Entangling Roots / Call of the Forest (wolf + mushroom, max 2) / Bark Guard (×0.75 taken) / phase Enraged Forest 50 % · Forest Oblivion: slam / branch sweep / root eruption / dark mist pressure / Core Surge (Break 150 → `exposed_core` 5 s ×1.5 taken). Oblivion is stationary via `holdArena {leash 0}` + immune KNOCKBACK/TAUNT/ROOT/STUN, no movement skills.
- Generic additions: `APPLY_STATUS.to: 'AREA'` (+ `area`, `center`) — zone debuff without damage · `AnimationConfig.displayScale` → `SheetDef.displayScale` · `dungeonVariants(all, sources)`.
- Legacy: old tower monsters/skills → `core/data/legacy-tower-monsters.ts` (`LEGACY_TOWER_MONSTERS/SKILLS`, not in MONSTERS); old floors → `legacy-tower-stages.ts`. Dungeon role variants read their power from there (variant ids unchanged, e.g. `straw_recruit@goblin_fighter`). Farm `ancient_colossus` seal summon forest_spirit → mist_bat (farm content unused in game).
- Tests: fixture `src/testing/legacy-monsters.ts` registers the legacy roster (`legacy_` prefix only where the Forest Arc reuses the id) + `LEGACY_TOWER` floors; legacy specs switched to it. New `battle/engine/forest-arc.spec.ts` (roster/stages/LOCKED rules, slime scale, dungeon power, Oblivion never moves, Core Surge break, hex only on completion, Black Fog area, Howl). Karma 961/961, app/spec typecheck. `ng build` blocked here by the fonts proxy (403), unrelated.
- Balance (`npm run balance -- 30 rec - --all-floors`, provisional, NOT tuned): F1–F9 100 % both bots (smaller spec waves), F7 boss ~50 s, F10 AUTO 0 % / TACTICAL 10 %. Needs a tuning pass after the user confirms waves.
- Open (spec TBD): exact stats, slime multiplier, Black Fog persistent zone, Charge-Claw interruptibility, summon pool rotation, Oblivion phases.
- Art pass (user monster1–4.zip, same day, commit 2): sources tracked in `assets/monsters/forest-arc/monster{1..4}/`; `python3 tools/sprites/forest_arc/art.py` bakes 14 monster sheets `enemy-fa-<id>.png` (all but Forest Oblivion) + 15 VFX strips `fx-fa-*.png` + `forest-arc-art.generated.ts`; skills wired (clip / fx / hitFx), Elder Enraged Forest burst via `appliedStatusFx`. Smoothness: automatic loop rules + reviewed `SEQ` per clip (see report.json). Attack frame rates keep the DAMAGE event near the stat windup (goblin / archer / wolf +0.1–0.15 s, treants −0.06 s). In-game check via `ng serve` + Playwright `/lab?floor=1..10`: sprites render facing left at the intended sizes. `npm run sprites:optimize` run (legacy goblin/wolf opt files dropped). Karma 962/962. Missing: Forest Oblivion animations + VFX.
- Sprite lab fix (user 2026-11-05 "ห้องทดลองบัค กดสกิลมอน + ขยายแมพให้สูง สกิลบอสไม่โดนตัด", commit 3): every monster skill gets a button (`m<i>` actions — Elder Treant 4, bosses 5; was capped at 3) · out-of-range casts (Charge-Claw, Spectral Slash, Root Slam) move the dummies to the nearest cells in front and retry instead of failing · engine cast FX (`fx` event: Howl, Mist Shift, Call charge) now drawn · summoned units tracked by `monsterReview` (lab ids 200+, `extras`) and drawn, excluded from the placement grid · arena 3 extra sky rows (`LAB_SCENERY_EXTRA_ROWS`, was 1.5) with the upper background enlarged to fill them · **Pixi clipping root cause**: the canvas lived in `.cam` which `expanded-scenery` pushes down → anything above the lanes' top edge was cut; the Pixi host now reaches the board top (`top: -var(--scenery-extra)`) and `PixiUnitLayer.setOriginY` shifts the stage (battle unaffected: extra = 0). Verified in Chromium (Pixi + DOM, every Forest Arc skill on the top lane, Bai Long ult alignment). Karma 965/965.

## Previous task — Lucien Valthorne, The Black Saint · Phase A (Claude, 2026-10-28)

Branch `wip/claude-hero-lucien` from origin/master ecf539b (after the S1 hold commit). User supplied `lucien.zip` (base idle/run/hurt/death, normal attack, S2, Ult, 9 VFX sheets), `Lucien_Valthorne_Timeline_Sync.xlsx`, the master reference and the kit concept; confirmed the V1 prototype numbers (keep configurable) and the VFX plan (Ult_Charge under him while charging + a small TeamHealingWave as the S1 heal burst).

- Hero #15 `lucien` / ลูเซียน วัลธอร์น · existing class **healer** · 3★ provisional · not in starter/bench. Sylas (#14) is on its own unmerged branch — the roster lists (`roster-remodel.spec.ts`, `bailong.spec.ts`, `HEROES`) will conflict on merge; keep both entries.
- Kit (class skill ids, values in data): **Sacred Burden** `sacred_burden` (max 5, −4 % damage taken per stack additive, no expiry until the Ult) · attack **Black Sacred Bolt** 100 % MAGIC (no Heal Bolt) · S1 **Black Benediction** (lowest HP % ally: heal 180 % ATK + 6 % max HP, +1 Burden) · S2 **Martyr's Veil** (lowest HP % *other* ally, 5 s `martyr_veil`: 30 % of its damage redirected, Lucien takes it × 0.85 × his own damage-taken modifiers; +2 Burden) · Ult **Black Miracle** (heal all 120 % ATK + 8 % max HP × (1 + 0.15 × stacks), `miracle_ward` ×0.85 5 s, `miracle_recovery` HoT 4 s × (1 + 0.25 × stacks), then consume all Burden).
- Generic engine additions: `StatusEffectDefinition.additiveStacks`, `damageTransferTaken {mul, protectorModifiers}` (opt-in; Garrick gate_ward / soul_link unchanged), `StackBonus` on HEAL / APPLY_STATUS, `APPLY_STATUS.stacks`, effect `CONSUME_STATUS`, TargetRule `LOWEST_HP_OTHER_ALLY`, `statusStacks()`, `SkillHost.removeStatus`. Visual generics: `FxDef.span` (tether stretched target → caster, width-only stretch in DOM + Pixi, skipped when the target is the caster), `SheetDef.attackFx` (FX on the caster when a basic attack starts; preloaded in Pixi).
- Art: `tools/sprites/lucien.py` → `hero-lucien.png` 28 × 8 (260 × 170, body 78 px) + staff-head track `lucien_report.json` + temporary portrait from the reference. `tools/sprites/lucien_vfx.py` → 13 `fx-lucien-*` strips (S1 cross + Ult StaffCharge staff-tracked on a feet-anchored canvas; others grid-cut, ground pivots) + procedural bolt. Preview `python3 tools/sprites/lucien_sync.py <out> [clip]` (60 FPS mp4 + contact sheet, mirrors sprites.ts timing — provisional, not a final Timeline Sync).
- Clip timings (provisional): attack 19 × 40 ms, bolt at 0.32 s · S1 27 × 45 ms, heal 0.27 s · S2 28 × 64 ms, link CHARGE_START 0.19 s, veil 0.58 s · Ult 3.60 s (CHARGE_START 0.40, PEAK 1.00, release/DAMAGE 2.30).
- Validation: app/spec typecheck, Karma 853/853, `npm run sprites:optimize` run. No balance run.
- Ult VFX revision (user 2026-10-28): Ult_Charge removed (source kept); SacredAshAuraLoop under Lucien from CHARGE_START; BurdenRelease on Lucien at the release; ONE TeamHealingWave expanding from his feet over the allied side (`lu-ult-wave`, ring 0.54 → 3 cells in 0.42 s, under, not attached; baked by `team_wave` in lucien_vfx.py with a ground-perspective warp) + a small pulse once on each healed ally when the wave reaches it (`lu-ult-halo`, new generic `FxDef.arrival {from, speed}` → per-copy `delayMs` in battle addFx). Karma 854/854.
- Ult VFX revision #2 (user 2026-10-28): the wave starts at BurdenRelease's peak (frame 6, `delayMs` 300); each healed ally now gets BurdenRelease (same art/size as Lucien's, `lu-ult-ally-release`, on the wave's arrival) instead of the small heal pulse; ground pivots of the grid-cut VFX fixed (per-frame widest lower row, median) — AshAura / BurdenAbsorb / LinkSource no longer sit below the feet. Karma 854/854.
- UI art (user 2026-10-28): `assets/heroes/Lucien/art/{portrait,skills,banner}.png` (skills = one strip of three framed panels, S1 / S2 / Ult) → `tools/sprites/lucien_art.py` → portrait 288 / icons 160 / banner 1400; `HERO_ART.lucien` now has all five. Karma 854/854.
- Missing assets: Sacred Burden stack / ward / recovery status visuals, a final Timeline Sync. Not merged; awaiting review.

## Previous task — Lucien Valthorne Skill 1 sources held (Claude, 2026-10-27)

Branch `wip/claude-hero-lucien` from origin/master ecf539b. The user supplied a 56-frame staff-raise cast (two copies of the same animation on junk backgrounds) plus a holy-cross VFX sheet and said: remember this pose + VFX as **Skill 1 of Lucien Valthorne** for now. Not in the game yet (no hero registration, kit, atlas or FxDef).

- Sources tracked unchanged: `assets/heroes/Lucien/skill/lucien_s1_sheet_{a,b}.png` (8 × 7 cells of 512 px), `assets/heroes/Lucien/vfx/Lucien_S1_StaffCross_VFX.png` (5 × 2, magenta key).
- `python3 tools/sprites/lucien_s1_prep.py <out>` → clean transparent sheet (background cut; sheet b + frames 4/43 from sheet a), staff-head track, VFX mapping (grow with the raise → pulse at the top → stays until the staff is planted → fades at frames 51–53) and a 20 FPS preview. Timing provisional.
- Still unknown: class, kit, the base sheets (idle / run / hurt / death), S2 / Ult.

## Previous task — Sylas Veyrn, The Dusk Reaver (Claude, 2026-10-27)

Branch `wip/claude-hero-sylas` from origin/master ecf539b (after the Mordrienne + settings merges). User supplied hero_sylas.zip (idle / run / hurt / death / S1 / S2 / Ult Autosprite sheets, 13 VFX sheets, master reference) + the kit concept; basic attack = the S1 sheet; "sync the skills with the VFX first, a Timeline Sync Sheet may follow".

- Hero #14 `sylas`, existing Archer class, provisional 3★, no starter/bench. Sources tracked in `assets/heroes/Sylas/`.
- `tools/sprites/sylas.py` → `hero-sylas.png` (23 × 8, 260 × 170) + temporary portrait; baked muzzle flashes erased from the skill sheets. `tools/sprites/sylas_vfx.py` → 15 `fx-sylas-*.png`. `npm run sprites:optimize` run.
- Kit: `dusk_mark` marker (every Sylas shot ×1.15 on it), S1 Dusk Mark, S2 Reaver Volley (2 rapid bolts + final piercing LINE_3 + Marked Burst on a marked target), Ult Nightfall Execution (FOCUS → MARKED lock, one bolt, ×1.4 on a marked target). Provisional numbers.
- Generic engine / view additions: projectile event `index` + per-shot projectile arrays (`projectileOf`), impact event `bonus` + `FxDef.bonusOnly`.
- VFX sync (provisional): S1 release 0.51 s, S2 shots 0.27 / 0.495 / 0.735 s, Ult charge hold 0.56–1.76 s. Preview: `python3 tools/sprites/sylas_sync.py <out> [marked]`.
- Validation: app/spec typecheck, Karma 856/856.
- Revision (user 2026-10-27): S1/Ult charge orbs ahead of the crossbow tip. Then: S2 muzzle flashes ahead of the tip (dx), small target sparks on shots 1–2 (`sy-s2-hit1/2`), 3rd shot 0.1 s later (0.835 s, clip 1.28 s); Ult: new user ChargeAuraLoop sheet (replaces the tracked source; 16 × 75 ms = the 1.2 s hold, once), bigger Execution Bolt flying 1.8 × faster (new generic `SkillDefinition.projectileSpeed` → `SkillHost.shoot(..., index, speed)` divides the flight), screen shake on the release (`eventFeel.PROJECTILE_SPAWN`; bound to `DAMAGE` and silent in fights until 2026-12-23), visual recoil 0.7 cell back (`AnimDef.root`, eased home while standing), bigger/longer impact vortex (burst open → spin via rotated frames in the bake → slow collapse, 1.32 s) + additive flash + more particles, stronger impact feel. Karma 858/858.
- Revision #2 (user 2026-10-27): S2 shot 3 = light spark on an unmarked target (new generic `FxDef.noBonusOnly`) / heavy blast + Marked Burst on a marked one; Ult charge aura drawn in front of him; impact vortex shown a bit smaller (150 atlas px); Marked Execution rebaked bigger (130 px), delayed 200 ms so it bursts over the open vortex, normal blend. Karma 859/859.
- UI art (user 2026-10-27): `assets/heroes/Sylas/art/{portrait,s1,s2,ult,banner}.png` → `tools/sprites/sylas_art.py` → portrait 288 / icons 160 / banner 1400 × 700 (source is 2:1, not cropped); `HERO_ART.sylas` now has all 5. Karma 859/859.
- Not merged; awaiting review (and the user's Timeline Sync Sheet if the timing needs changes). Note: `wip/claude-bailong-ult-charge` (Bai Long charge aura) is a separate pending branch.

## Previous task — Bai Long Ult charge stance + charge aura (Claude, 2026-10-27)

Branch `wip/claude-bailong-ult-charge` from origin/master ecf539b (after the Mordrienne + settings test-room merges). User supplied a 10-frame charge-aura sheet (white dragon rising from a ground ring, black background, F1…F10 captions): on ult press Bai Long should hold a charge stance and only start the dance once the aura is complete.

- Source tracked unchanged: `assets/heroes/BaiLong/vfx/Bailong_ULT_ChargeAura_VFX.png` → new `tools/sprites/bailong_ult_charge.py` → `fx-bailong-ult-charge.png` (12 frames 292 × 233: F1–F10 + F10 held twice; alpha from brightness, captions dropped, frames aligned on the ground ring's lower edge). `npm run sprites:optimize` run.
- `sprites.ts`: ult step 1 (art F2, spear upright) 90 → 950 ms = the charge stance; new `CHARGE_PEAK` 1.76 (0.81 s = aura F10) with a 2 % push-in; FX `bl-ult-charge` (CHARGE_START, feet, under, 80 ms + 300 ms fade, scale 0.345 → ring ≈ 1.7 cells, painted). Clip 2.47 → 3.33 s; hits at 1.26 / 1.54 / 3.03 s. Damage, areas and weights unchanged; the cast lock is 0.86 s longer (as requested).
- Tests: `bailong.spec.ts` ult duration range 3.0–3.5 s + charge-stance test. app/spec typecheck + Karma 848/848.
- Not merged; awaiting review.

## Previous task — Mordrienne Vale Phase A (Claude, 2026-10-26, merged into master by the user 2026-10-27)

Branch `wip/claude-hero-mordrienne` from origin/master 43b1099. User supplied idle (×2 variants) / run / death / S1 / S2 / Ult sheets + master reference and the kit concept (Mage — Control / Debuff); answered: sheet mapping as proposed, provisional attack + hurt, Phase A + all three skill clips, full name Mordrienne Vale.

- Sources tracked unchanged in `assets/heroes/Mordrienne/` → `tools/sprites/mordrienne.py` → `hero-mordrienne.png` (31 × 8, 260 × 170), `portraits/mordrienne.webp`, `fx-mordrienne-hex-bolt.png` (procedural provisional bolt). `npm run sprites:optimize` run.
- Kit + statuses (`hex_mark`, `cinder_hex`, `ash_curse`) + generic engine additions: `DAMAGE.bonusVsStatus`, `DAMAGE.requireStatus`, `StatusModifiers.castSpeedMultiplier`.
- Validation: app/spec typecheck, Karma 842/842. hero-sim 10 runs with her in the starter team runs clean (no balance pass).
- S1 Ashen Mark Timeline Sync (same branch): user VFX `assets/heroes/Mordrienne/vfx/Mordrienne_S1_*_VFX.png` → `tools/sprites/mordrienne_s1_vfx.py` (charge baked along the wand tip, Hex Bolt projectile with the new generic `FxDef.muzzle` / `projectileOrigin()`, Hex Mark as `statusFx`); S1 clip retimed: CAST_START 0.05 s, release 0.30 s, recovery 0.71 s, end 1.11 s. Sync sheet + preview script `tools/sprites/mordrienne_s1_sync.py` → `docs/timelines/mordrienne/`. Assumption: first supplied sigil sheet = CastCharge, second = HexMark. Karma 843/843.
- S2 Cinderbind Hex Timeline Sync (same branch): user VFX `Mordrienne_S2_{GroundHexSpawn,GroundHexLoop,HexActivationBurst}_VFX.png` (mapping by content: growing ring 9 f = Spawn, steady breathing hex 8 f = Loop, spiky eruption 8 f = Burst) → `tools/sprites/mordrienne_s2_vfx.py` (artist pixels unresampled, one ground pivot = hex-ring centre, FxDef scale maps every ring to 150 atlas px). S2 clip retimed: CAST_START 0.05 · strike 1 0.40 (VFX_SPAWN #0 → `mo-s2-spawn`) · spin 0.65 (CHARGE_START → `mo-s2-loop`, one 620 ms cycle, no damage) · strike 2 1.27 (VFX_SPAWN #1 → `mo-s2-burst`, loop ends) · DAMAGE 1.37 = burst peak · RECOVERY 1.46 · end 1.89. All three `at: target`, `groundArea: SQUARE_2`, layer under, not attached. Battle view: new per-cast `groundLock` — every ground-area FX of one cast reuses the first one's cell (visual only; damage area unchanged). Sync sheet + preview `tools/sprites/mordrienne_s2_sync.py` → `docs/timelines/mordrienne/`. Karma 844/844.
- S2 wand-tip flash (user 2026-10-27): `mo-s2-tip1/2` on VFX_SPAWN #0/#1 (both strikes) at the strike pose's wand tip, self + attached + additive, baked from the S1 CastCharge sigil (`build_tip` in mordrienne_s2_vfx.py). Karma 844/844.
- Ult House of Ashes Timeline Sync (user 2026-10-27): user VFX `Mordrienne_ULT_{MagicCircleDraw,ChargeHold,FieldActivationBurst,HouseOfAshesField_Loop}_VFX.png` → `tools/sprites/mordrienne_ult_vfx.py`; Ult clip retimed (circle 0.05 → raise/charge 1.03 → hold → peak 1.66 → wand down 1.84 → ground 2.02 = burst → DAMAGE 2.27 at the burst peak = field opens → idle 2.43). New generic `FieldDefinition.pulseOnStart` (pulse 0 at the opening, same pulse count) so the initial damage + Ash Curse land at the activation peak; field loop/end via `fieldFx`. Sync sheet `tools/sprites/mordrienne_ult_sync.py` → `docs/timelines/mordrienne/`. Karma 846/846.
- New idle + hurt sheets (user 2026-10-27): `base/mordrienne_idle_v2.png` (36 f, wand forward → idle row 18 f × 120 ms) and `base/mordrienne_hurt.png` (56 f → hurt row 8 f: hit → recoil → recover, 0.45 s); both scaled 1.71 into the idle space (body 79 px). Only atlas rows 0 and 2 changed. Karma 846/846.
- Ult revision #2 (user 2026-10-27): circle 5 px forward; charge hold 0.45 → 0.75 s (clip 2.73 s: PEAK 1.96 · STRIKE 2.14 · VFX_SPAWN 2.32 · DAMAGE 2.57); charge spins and loops f5→f6→f5→f4 over the hold; new cast aura `mo-ult-aura` from `Mordrienne_ULT_CastAura_VFX.png` (behind her from CAST_START, 49 × 50 ms, loops, fades at VFX_SPAWN); burst/field frames split along a least-alpha seam (fixes the shaved eruption sides); field ring = 3 cells (240 atlas px), burst erupts at ring 180 and widens to 240. Karma 846/846.
- Ult aura deeper colour (user 2026-10-27 #3) + board simulation tool `tools/sprites/mordrienne_ult_lane_sim.py <out> top|mid|bottom` (top lane: only the top ash smoke, ~40–50 px, is cut by the board edge). Karma 846/846.
- UI art (user 2026-10-27): `assets/heroes/Mordrienne/art/{portrait,s1,s2,ult,banner}.png` → `tools/sprites/mordrienne_art.py` (portrait 288 face crop, icons 160, banner 1400); `HERO_ART.mordrienne` now has all five; mordrienne.py uses it instead of the reference crop. Karma 846/846.
- Pending: real basic-attack sheet, UI art (icons, banner, portrait). Not merged; awaiting review.

## Previous task — lane-first combat advance (Claude, 2026-10-26)

Branch `fix/combat-lane-advance` from origin/master 4088691 (separate from the unmerged Draeven branch). User: at battle start units converged into one row and collided; they should run down their placed lane, then close in.

- Generic `laneStep()` in `battle/engine/pathfinding.ts`: while the target is more than `LANE_ADVANCE_GAP` (2) columns away, step straight forward in the current lane if the cell can be entered and is not body-blocked; otherwise the existing BFS / greedy step runs. Used by melee hero movement (not while chasing an interrupt) and monster `stepToward` (also flee). Ranged heroes still use `rangedMove`.
- Test `battle/engine/lane-advance.spec.ts`. app/spec typecheck + Karma 826/826 pass.
- hero-sim 10 runs (starter team) master → branch: F4 100/90 → 90/100 %, F5 20/20 → 90/90 %, F6 100/90 → 60/100 %, F9 TACTICAL 0 → 20 %, F10 TACTICAL 0 → 10 % (AUTO/TACTICAL). No tuning done (balance waits for the roster).
- Not merged; awaiting user review.

## Previous task — Draeven S1 Blood Debt VFX (Claude, 2026-10-26)

Branch `wip/claude-draeven-s1-vfx` from `origin/master` 4088691 (clean). User supplied three magenta-key VFX sheets (tracked unchanged: `assets/heroes/Draeven/vfx/Draeven_S1_{TauntActivation,TauntLoop,CrimsonSpikeEruption}_VFX.png`) plus a timeline; preview requested before any merge.

- `tools/sprites/draeven_s1_vfx.py` → `fx-draeven-s1-{activation,loop,eruption}.png` (unmix magenta, each frame aligned on its ground-ring centre = Draeven's ground pivot, 2 × atlas px, scale 1/3).
- Review 1 (user): no Taunt Activation (too fast) — the loop starts with the status; the activation source stays tracked but unused.
- Loop (review 2: from the skill start): `dr-s1-loop-lead` cast FX = one 8 × 85.5 ms cycle = CAST_START → taunt F12 (0.684 s), then `statusFx.blood_debt` (lives exactly as long as the status) continues at frame 0; behind him.
- Eruption: new generic `SheetDef.retaliateFx` + engine event `retaliateStart` (status ends, burst starts) and `retaliation.delay` (blood_debt 0.16 s): damage + heal land when the peak starts; a holder who falls in between never erupts. Frames cut by connected pieces (no clipped spikes); review 2: source speed 40 ms with the peak f5 held 160 ms (11 frames, 0.44 s + 150 ms fade), ~2.25 cells, burst core on his body centre (dx −4 / dy −37 atlas px), in front.
- S2 Sovereign's Reprisal (user 2026-10-26, no impact VFX): `assets/heroes/Draeven/vfx/Draeven_S2_{Charge,CrimsonWave}_VFX.png` → `tools/sprites/draeven_s2_vfx.py` → `fx-draeven-s2-{charge,wave}.png`. Review: the ORIGINAL S2 clip (row 6, baked slash / burst kept) with the charge HELD on source frame 12 (step 5, 450 ms) → release; DAMAGE + VFX_SPAWN at step 11 (0.98 s), clip 1.83 s. `dr-s2-charge` = cast FX 0.05 → 0.70 s (end of the hold) + 220 ms fade, over him. `dr-s2-wave` = VFX_SPAWN, F1 at max size, then shrinks IN PLACE (no travel), centred on the middle of the front cell, F1 2.4 cells tall and held 3 frames, 10 × 37.5 ms + 200 ms fade. Gameplay (user: "1 × 3 = up / middle / down, one cell ahead"): kit S2 area `FRONT_RECT_2X3` → existing `FRONT_T3` (front cell 160 % main, above / below 100 % splash, Blood Brand unchanged).
- Ult Blood Dominion (user 2026-10-26): `assets/heroes/Draeven/vfx/Draeven_ULT_{ChargeAura,SwordCharge,FinalImpactBurst,BloodDominion_Loop}_VFX.png` → rewritten `tools/sprites/draeven_ult_vfx.py` → `fx-draeven-ult-{body,sword,impact,dominion}.png` (old `fx-draeven-ult-charge.png` / `dr-ult-charge` removed; its source stays tracked). Clip retimed to the spec: momentum swing (no hit) to 0.60 s, CHARGE hold on F15 0.35 s (was 1.5 s), STRIKE 0.95 s, FINAL DAMAGE F18 1.10 s, end 1.80 s. `dr-ult-body` (review: cast FX from the ult start, f1–f8 then breathes 8 7 6 5 6 7 8 (100 ms per key with cross-faded in-betweens) baked to the Final Impact, 22 × 50 ms = 1.10 s, under) · `dr-ult-sword` (+50 ms, along the blade of the hold pose) · `dr-ult-impact` (impact, F1 max, 14 × 50 ms, centred 1.5 cells ahead on the ground) · `dr-ult-dominion` (`statusFx.sovereign_dominion`, delay 0.6 s → 1.70 s, loops while the buff lasts). Gameplay: ult area `FRONT_T3` → `FRONT_RECT_2X3` (280 / 120 % unchanged); sovereign_dominion renamed อำนาจโลหิต, adds generic `StatusModifiers.retaliationDamageMultiplier` 1.3 / `retaliationHealMultiplier` 1.2 (Blood Reprisal damage and capped self-heal), 6 s, −20 % damage taken unchanged; taunt + Blood Debt re-arm kept. Provisional numbers.
- UI art (user 2026-10-26): `assets/heroes/Draeven/art/{portrait,s1,s2,ult,banner}.png` (tracked) → `tools/sprites/draeven_art.py` → `public/portraits/draeven.webp` 288 · `public/skills/draeven-{s1,s2,ult}.webp` 160 (s1 Blood Debt sigil · s2 crimson slash · ult sword impact) · `public/banners/draeven.webp` 1400 × 788; `HERO_ART.draeven` has all five; `draeven.py` calls it instead of the reference crop when the art exists.
- Validation: typechecks, Karma 826/826, `sprites:optimize`. Preview `draeven-s1-vfx-preview.mp4` / `-keys.png` (offline composite at game scale). Sprite lab single-cast review does not show the eruption (needs 5 foe hits). Last confirmed canonical-local sync metadata unchanged.

## Previous task — Home visual reference review (Codex, 2026-10-24 Bangkok)

User asked for a close match to reference colors/gloss/corners/icons and actual screenshots before review, explicitly **no deployment**. Local task branch `wip/codex-home-reference-match` starts from fetched origin/master e94d853 and carries the18-board reference archive first. No local master exists and no new other-agent source commits were observed.

- Open `docs/design/eldervane-ui/README.md` and actual images01/14/16, then `docs/HOME_REFERENCE_REVIEW.md`.
- Home-only implementation uses continuous SVG metal contours, solid icons, a generated blank crimson CTA skin, live game data and the original playable City/classic map. Removed the failed static panorama/toggle. Daylight sky grading leaves creatures/islands ungraded; sealed tower state keeps its FX rules. Mobile scene fit accommodates the panels.
- New global-looking chrome is scoped to Home; other pages await separate review. Do not copy mocked stats, illustrations or formation geometry from reference pictures.
- Review artifacts/scripts/logs are ignored under `work/home-reference/`. Actual runtime screenshots, not another generated design board, must be shown to the user. Reference art and actual island/portrait assets differ; no pixel-identical art claim.
- Validation: app/spec typechecks, Karma807/807 and production build pass; native production Chromium passes10 viewport cases plus actual building/hero/theme actions, saved gameplay invariance, scoped header and tower entry in both motion modes. No page errors/missing local assets. Style warning budgets are unchanged.
- User review follow-up: reuse the original luminous logo on Home, add a lacquer/engraved/glossy selected tab, and replace the hard underline/diamond with a blended red shadow. See the follow-up in HOME_REFERENCE_REVIEW and header-refinement artifacts; other routes keep their current wordmark.
- Latest party follow-up: desktop party docks16px from the bottom; formation action is a small44px target inside the top-right of the frame, also available on phones. No detached wide button. Five browser sizes and real formation navigation pass, with power/action spacing checked. Logo contrast A/ivory and B/silver previews are not runtime changes; user choice is pending.
- This task stays local under the explicit no-deploy instruction: no remote publication or merge/Cloudflare request. Older completed-task publication approvals do not authorize this deployment. Last confirmed canonical-local sync metadata below is unchanged.

## Tower and dungeon adventure UI — Codex, 2026-10-20

Fetched `origin/master` is still `537420c`. Started `wip/codex-adventure-ui` there, then carried the explicitly continued formation redesign and nameplate correction as `5d00c3b` and `86a909c`; original branch remains intact. No local `master` exists in this managed clone, so no ahead-of-origin local master was observed. User requested matching tower/dungeon menus with moving background effects.

- `/tower`: scenic left vista/progress and read-only floor detail selection; original ten floors descend on the right. The default is the next floor (last floor when complete); locked previews have no battle link, completed floors replay. Original recommended levels, roles, clear/first-clear EXP and entry queries are retained.
- `/dungeons/{training,ascension,hunt,trial}`: four themed tabs, scene/mission/rules, actual daily bonuses and real tier rewards, unlocks, records/stars. Hunt drop target persists through EquipmentService; daily guardian rotation and entry restrictions remain unchanged. Both page families share the six-item scrolling lobby chrome, highlighting Adventure.
- Shared `AdventureSceneComponent` uses decorative, noninteractive fog, rays, breathing light and 16 rising motes (8 on phones), driven by CSS transform/opacity only. Hidden tabs pause motion; reduced-motion disables it. No canvas, timers or animation loop was introduced. Fixed backgrounds retain normal document scrolling.
- Generated clean environment images: `public/ui/adventure-tower.png` from `/workspace/generated_images/exec-80bd2c6c-e6c1-424c-9473-519a7458c433.png`; `adventure-vault.png` from `exec-ed948616-a315-492d-81db-06a08eea5929.png`. Training/ascension/trial reuse existing courtyard/hall/summon art. No source sprites/content/economy/save schema changes.
- Validation: app/spec TypeScript checks, 742/742 Karma and production build pass. Existing bundle/style/CommonJS warnings remain; no new tower/dungeon style warning or budget changes. Production browser checks cover all five menus at 1440×1000,1280×720,768×1024,390×844,320×640,844×390, keyboard locked-floor selection, original tower/farm battle entry, completed-floor replay, read-only browsing, Hunt persistence, today's guardian, locked tier requirements, reduced-motion and hidden-tab pause. No page errors, missing assets or horizontal overflow. Disposable browser save only; scripts/screenshots/verification are `/workspace/work/adventure-*`. Temporary production preview: port4201 `/tower` and `/dungeons/training`.

This task remains on its review branch; no new master merge or canonical-local synchronization is claimed. Earlier merge authorization records the already completed four-page task.

## Formation courtyard redesign — Codex, 2026-10-20

Previous four-page UI work was merged through PR #4; fetched `origin/master` is `537420c`. This new task starts clean there on `wip/codex-formation-courtyard`. The user approved the generated formation concept and requested class filters left-aligned in the same row as automatic arrangement.

- `/team` now has one open scene, 18 elliptical placement rings with `+` vacancies, actual owned sprites/nameplates, compact preset controls and real team count/power. Saved coordinates, five-hero limit, move/swap, save/load and TeamService remain unchanged. Battle preparation retains the default battlefield/enemy preview.
- Reserve-only class pills include counts and an empty-class message. Phones use a native select in the same row as Auto. Filtering does not mutate saves; a hidden selected reserve is cleared, while deployed selection and full-roster auto placement remain available.
- `public/ui/formation-open-court.png` is generated background artwork derived from the user-approved concept, without characters/UI/placement rings. The original supplied courtyard remains untouched. Production uses existing hero sprites and real values.
- Validation: app/spec typechecks, 739/739 Karma tests and production build pass. Native production browser checks cover class filters, mouse drag, keyboard/touch placement, movement, full-roster auto, preset save/load/reload, battle preparation and six viewport sizes from 320px phone to desktop; no page overflow, missing assets or browser errors. Placement styles emit a 12.85kB warning against the existing 8kB warning budget; error budgets remain unchanged. Review artifacts are under `/workspace/work/formation-courtyard-*`; temporary preview serves port 4201 `/team`.

This new redesign is committed locally for review; no new master merge or canonical-local synchronization is claimed. Earlier publication/merge authorization below records the already completed four-page task.

## Publication and master merge authorized — 2026-10-20

After reviewing the four UI pages and the explicit public-repository publication question, the user instructed “Push และ merge เข้า master เลย”. This authorizes publishing the complete pending heroes/formation/armory/forge implementation, supplied backgrounds and task documentation to public `adisonkung/ProjectGM`, and merging the task branch into master. It supersedes the earlier publication blockers/no-merge statements for this completed work. Product validation at local `928c8b1`: app/spec typechecks,737/737 Karma,production build and native production browser transactions/responsive checks all pass; only handoff documentation changes afterwards. Use the connected owner account because the runtime CLI credential lacks write permission. Verify the published branch and merged master trees equal the finished local tree; retain existing task branches. No new canonical-local synchronization claim.

## Armory and blacksmith UI — Codex, 2026-10-20

User requested the supplied armory/forge layouts and explicitly allowed mock equipment pictures. Fresh `git fetch origin` still reports master `8e4c564`; clean `wip/codex-equipment-ui` starts there and fast-forwards to the explicitly continued hero/formation UI (`8cf4ce4`). Previous branch is preserved. Existing public-publication approval rejection remains unresolved: keep this new work local and do not retry remote publication without explicit authorization. No master merge.

- Exact supplied background JPEG bytes: `1000004549.jpg` → `public/ui/armory-hall.jpg` (SHA256 `88e5e9e92f257f0d67b494871172c8420e0800964b4956a1067aac04debb326b`); `1000004548.jpg` → `public/ui/forge-hall.jpg` (`466f45738cdcb0ff918af9ea5358d1791f09fd08e38f549ce68aaff5e9e397bd`). The two full UI mockups are reference only and are not shipped.
- Shared `EquipmentArtComponent` supplies temporary inline vector art for the six existing equipment bases. Unique gradient IDs avoid collisions; actual rarity/upgrade level drive presentation. No generated gear, sample ownership, artificial stars, bag capacity, currency or stats are added to production saves. `shared/_equipment-ui.scss` provides page-local dark/gold chrome.
- `/armory`: real hero selector/portrait/stars/level/class/stats and three actual slots on the left; selectable bag tiles, slot filters, recent/rarity/upgrade sorting and item comparison on the right. Equip/unequip/lock/sell continue through EquipmentService. Selected item follows the same instance between bag and current hero, falls back after deletion/filter changes, and wrong-class equip or locked/equipped sales are disabled. Empty slots link to the corresponding bag filter; changing hero focuses the existing hero strip.
- `/forge`: supplied furnace background, real material strip and keyboard-accessible craft/enhance/salvage tabs. Craft preview uses the existing `mainBaseValue()` (including the smaller accessory table) and real recipes. Mock art reflects selected base; only the existing craft action spends resources/rolls secondaries or affix. Enhancement still includes equipped items; salvage remains bag-only with locked items protected. Existing query-tab links, outcomes, costs, caps and refunds are preserved.
- Armory/forge share the six-item lobby chrome with normal document scrolling; forge highlights Gear. Other gameplay/services/save schema/registries are unchanged.

Validation: app/spec typechecks, full 737/737 Karma and production build pass. Existing bundle/style/CommonJS warnings remain, plus armory style 8.37kB against an8kB warning budget; no budget changes. Native production-build DPR2 checks pass at1440×1000,1280×720,768×1024,390×844,320×640 and844×390 for armory and every forge tab, with no page overflow/errors/missing assets. Actual UI transactions cover empty bag, wrong-class blocking, lock/sale, equip/unequip identity, sorting without save mutation, accessory preview, exact craft fragment/gold debit, enhancement ore/gold debit, locked salvage, salvage refunds, keyboard/deep-link tabs and insufficient-material disabling. Funded equipment fixtures exist only in disposable browser storage. Scripts/screenshots/verification: `/workspace/work/equipment-*` plus `armory-*`/`forge-*`; production preview is served at port4201 while that process is running. Last confirmed canonical-local synchronization metadata remains unchanged.

## Hero collection and standalone formation — Codex, 2026-10-20

Started clean from freshly fetched `origin/master` `8e4c564` on `wip/codex-heroes-formation-ui`. User supplied four PNGs in `iloveimg-compressed.zip`: two UI references and two matching clean backgrounds. Original background bytes are copied to `public/ui/heroes-hall.png` (11_09_34 AM-1) and `public/ui/formation-court.png` (11_09_36 AM-2); reference mockups are not shipped. Existing owned hero portraits, stats, stars, classes, growth readiness and routes remain authoritative (the sample's ten heroes are not fabricated into a seven-hero starter save).

- `/heroes`: large framed portraits over the supplied hall, class filters/counts, existing sort options, working grid/list toggle, real team/main/training and growth badges. Six columns on desktop and two on phones.
- `/team`: supplied courtyard and only the 6-depth × 3-lane ally grid. All 18 cells map to their original saved coordinates; empty cells have dashed frames, luminous ground rings and explicit `+ / วางฮีโร่`. Back/front labels match actual formation direction. No enemy preview, neutral cells or floor selector here; go to tower to choose a stage. Presets remain above the board on desktop and follow it on phones.
- `PlacementComponent.allyOnly` defaults false: stage battle preparation keeps the existing full board/enemies. Standalone permits hero-then-cell and vacancy-then-bench-hero selection, mouse drag, keyboard Enter/Space, moves/swaps, five-hero enforcement, removal, auto-place and saved presets through existing TeamService. Selection and destination highlight are visible; message timeout is cleaned up on destruction. No combat, save schema, balance, currency or summon changes.
- Collection pages share lobby navigation/resource chrome but retain document scrolling; Home/gacha screen locking and other routes are unchanged. Sprite overflow is clipped within standalone cells to keep touch targets and page width stable.

Validation: app/spec TypeScript checks, full 732/732 Karma tests and production build pass. Build retains size/CommonJS warnings (including initial bundle ~600.9 kB); budgets unchanged. Native DPR2 browser checks pass at 1672×941,1280×720,768×1024,390×844,320×640 and844×390: real tap/mouse-drag/keyboard placement, five-hero rejection, exact preset save-clear-load, reload persistence, filtering/list/grid and stage enemy preview. No horizontal page overflow, page errors or failed assets. Disposable browser saves only. Review scripts/screenshots/verification are in `/workspace/work/`.

Publication blocked: CLI origin push was rejected because runtime Git uses `webuilddeveloper` without repository write permission. The connected owner GitHub account created the same task branch at verified base `8e4c564` and accepted the three binary/large-file blobs. Automatic approval review then rejected creating the implementation tree in the public repository: the current trusted user request authorizes UI edits but does not explicitly authorize public disclosure/publication of the implementation and documentation. Do not work around that rejection; ask for explicit authorization to publish these UI source files, supplied backgrounds and task documentation to public `adisonkung/ProjectGM` on `wip/codex-heroes-formation-ui`. The remote branch still points at the base, while the finished product is committed locally. No master merge authorization; last confirmed canonical-local sync metadata below is unchanged.

## Latest follow-up — temporary free summons (Codex, 2026-10-20)

User replaced the request to top up their private browser save with “ปรับเปิดกาชาฟรีไปก่อนงั้น แต่ขึ้นจำนวนที่ใช้ค้างไว้”: allow free test pulls while retaining nominal prices. Continue the current summon-review branch, clean at local `1c7fdfd` / content-identical remote `02885552`; fresh master remains `cdacdcd`. No new other-agent changes. Publish only the current task branch for review; no new merge or canonical-local sync claim.

- `DEV_FLAGS.freeSummons = true` is the single temporary runtime switch. GachaService passes an explicit free option to the pure pull rule; the ordinary rule defaults to paid. Free mode never checks/debits gems, so zero-gem accounts can pull x1/x10 and repeat from results. Normal RNG, pity, new heroes and duplicate Memory persist as usual; no gems are minted and no save migration is needed.
- Keep configured100/900 prices everywhere, including buttons, confirmation wallet/action and repeat action. Show “free test / no gem deduction” on actions/notice, show “ราคาเดิม” in confirmation and explain free mode in rates. Confirmation/cancel/idempotence/cinematic/3-star backs remain intact. Toggle freeSummons to false to restore paid affordability/debit and paid copy; do not change GACHA prices. This temporary cost waiver is explicitly user-authorized, superseding the earlier no-cost-change notes for this follow-up only.
- Inspect `core/data/dev-flags.ts`, `core/rules/stars.ts`, `core/services/gacha.service.*`, `pages/gacha/gacha.component.*`. App/spec typechecks,729/729 Karma and production build pass. Native production-build desktop and390px phone checks pass with0 and1375 gems: nominal100/900 prices retained, cancel leaves the save unchanged, rapid double-confirm causes one pull, x10/repeat/x1 all preserve gems and persist rewards, no page errors or missing assets. Disposable saves only. Screenshots and verification.json: `/workspace/scratch/free-summons-review/`. Existing size/CommonJS build warnings remain; budgets unchanged. Last confirmed canonical-local sync metadata remains unchanged.

## Latest follow-up — supplied 3-star card back — 2026-10-19

User supplied `1000004534.jpg` and requested it for 3★. Continue the existing clean summon-review task branch; fresh master remains `cdacdcd`, remote feature head `cff713b6` has identical content to local checkpoint `f292702`. Copy the 853×1280 original JPEG byte-for-byte to `public/ui/summon-card-3star.jpg` (SHA256 `51612dcc6fb3cfcb9602d72e11bc29116399c607bcd6dbc4f1c0c180b82e4d4e`). No image regeneration/editing. A runtime-only polygon preserves the wider frame, corner gems and pointed tips. Sealed cards choose the supplied back from each actual result's star; decorative flying cards repeat the same actual result sequence. Lower stars retain the previous back. Neutral idle-scene cards retain their existing art. No pull/save/config changes. Publish only the current review branch; no master merge or canonical-local sync claim.

## Latest task — confirmed summon and card reveal (Codex, 2026-10-19)

Fresh origin/master `cdacdcd` already contains PR #2 and all earlier hero/UI work. Clean reconciliation; create local and remote `wip/codex-summon-reveal` before editing. User now requests supplied confirmation / skippable cinematic / sealed-card / reward references. Prior push/merge instruction applied to that completed work; publish this new task branch for review. Do not merge it without the user's review/instruction. Last confirmed canonical-local sync metadata below stays unchanged.

- Native confirmation before one actual pull, cancel/dismiss spends nothing; consume intent before service, recheck funds, block repeated clicks. Full-screen native scene: large gold/purple central beam when actual received result has 3★, smaller flash otherwise, decorative cards fly toward camera in both variants. Current roster all3★, so ordinary production pulls always show grand beam.
- Sealed cards: individual reveal with existing hero banner/name/class/stars/new/Memory, continue to unopened cards; reveal-all/skip/Escape opens full-screen actual results. Result summary can request another confirmed pull. Reduced-motion skips intro/flight; timers/listeners/dialogs cleaned up. No global key listener, no gacha/config/save/starter/combat changes.
- Inspect `pages/gacha/gacha.component.*`, `summon-scene.component.*`, `docs/SUMMON_SANCTUM_UI.md`. Lower-star scene is isolated fixture-only verification. Browser saves disposable. App/spec typechecks and full 723/723 Karma pass. Production build passes with existing component-size/CommonJS warnings plus the new scene style warning (9.88kB); budgets remain unchanged. Native checks and actual-browser recording: `/workspace/scratch/summon-reveal-review/`.

## Previous follow-up — public push and master merge authorized (Codex, 2026-10-19)

User explicitly requested “Push และ merge เข้ามาสเตอเลย” after reviewing the latest small-card/flowing-energy preview. This authorizes publishing the completed feature files to the existing public `adisonkung/ProjectGM` origin and merging the current branch, resolving the previous automatic-review disclosure blocker. No additional approval is pending for this push/merge. Earlier pending/no-merge notes below describe historical checkpoints and are superseded by this instruction.

Reconciled clean `feature/codex-summon-sanctum` at local `c8c0fae`; fresh master remains `455de5b`, remote task branch remains published UI dependency `b0ff2af`. The branch includes the user-requested Home/hero-detail UI dependencies plus the completed summon scene/refinement. App/spec checks,717/717 Karma, build and native visual/motion checks already pass; only documentation changes after that tested product tree. Publication/merge confirmation is determined from Git/GitHub, not a self-referential hash here. Last confirmed canonical-local sync metadata below remains unchanged; this workspace does not verify the user's canonical clone.

- Publish only the completed task branch; merge through a PR with the checked head SHA, and attach the PR to this chat. No branch deletion or master overwrite is authorized/needed.
- Verify the published task tree equals the local tree, and the merged master tree contains the same product/docs. Preserve previous local checkpoints. No gameplay/balance/sprite changes; no new simulations or repeated product tests needed for this documentation-only handoff.

## Previous follow-up — summon energy visual refinement (Codex, 2026-10-19)

User requested smaller gold-aura cards, a prettier central light and flowing energy paths instead of coils. Continue the same feature branch from local `50c2001`; fresh master still `455de5b`, clean tree. No new agent work found. Prior branch/ref metadata and last confirmed canonical-local sync remain unchanged.

- Cards shrink about38% with a thin gold edge/glow and gentler bob/tilt. Gold light now has a tapered central shaft/soft altar bloom and five open cubic trails with travelling highlights arriving from sides/top. No looping/circular trail geometry. Only the two sanctum scene files alter presentation; current supplied images, menu/transactions and reduced-motion/cleanup behavior remain.
- App/spec checks,717/717 Karma/build and native four-size/motion/reduced-motion checks pass; original size/CommonJS warnings retained. Review `docs/SUMMON_SANCTUM_UI.md`, `summon-sanctum.component.{ts,scss}` and native artifacts `/workspace/scratch/summon-energy-review/`. Final checks are recorded in the scope doc.
- **Publication pending:** prior feature-tree upload was rejected by automatic approval review for missing explicit disclosure permission to the public `adisonkung/ProjectGM` repo, even after verifying owner/admin and existing remote doc SHAs. The user has not answered that permission question; this visual request does not authorize public disclosure. Keep both local feature commits in the workspace. Do not bypass with another tool/route. Remote task branch is at its earlier published UI dependency, not the completed gacha implementation.

## Previous follow-up — summon sanctum UI (Codex, 2026-10-19)

User supplied static hall/card art and requested the gacha reference with floating cards/moving gold light. Reconciled clean hero-detail branch; explicit fresh master `455de5b`. Created `feature/codex-summon-sanctum` from master and fast-forwarded to explicitly continued published UI dependency `b0ff2af`. Prior branches preserved. Publish only this task branch; no merge authorization or new canonical-local sync claim. Last confirmed sync metadata below remains unchanged.

- `/gacha` shares the Home six-item immersive chrome. Original hall/card JPEGs copied unchanged; CSS exterior clip on cards, static fixed hall plus independent card bob/tilt and one capped-DPR/30fps gold-light canvas. Reduced-motion/live preference/hidden/destroy handling. Mobile centres the landscape crop and scrolls UI above the dock.
- Actual standard pool, ten-hero roster/Memory/rate dialogs, live pity, 100/900 gem buttons and native results modal. Reuse existing pull service/config/save/cinematic, guard repeats during playback. Rates explain the current all-3★ roster fallback; no invented rate-up, countdown, currency or persistent history.
- App/spec checks,717/717 Karma and build pass (size warnings retained); native eight-size/motion/dialog/x1/x10/pity/reduced-motion checks pass with no missing assets or page errors. Scope/provenance/final checks: `docs/SUMMON_SANCTUM_UI.md`. Native artifacts: `/workspace/scratch/summon-review/`. Review this branch/screenshots before merge. Skill Timeline Sync and balance status unchanged.

## Previous follow-up — character detail UI (Codex, 2026-10-19)

User supplied a dark/gold Elira detail reference and requested implementing it. Reconciled clean `feature/codex-lobby-polish`, explicit fresh master fetch still `455de5b`; no local master branch. Created `feature/codex-hero-detail-ui` from master then fast-forwarded to explicitly continued published lobby `7d20460`. Previous branches preserved; only this task branch should be published. No master merge authorization; last confirmed canonical-local sync metadata below remains unchanged.

- Full original key art; dark blue/gold identity plate with real stars/level/EXP/power, actual team/training/main status and four attack/skill shortcuts. Four accessible tabs (overview/stats/skills/equipment), arrow/Home/End keys, accurate panel relationships. Overview pairs stars/stats and equipment/growth; narrow screens stack. All real services/actions remain available.
- Reference is visual direction only: keep the actual 6★ cap, three equipment slots and registered stat/skill names. No invented biography, normal-attack art, crit rows, English name records or balance changes. Existing hero art/registries, save schema, combat and other screens are unchanged.
- App/spec checks,715/715 Karma and production build pass (size warnings retained); native six-size/all-ten-hero/action/max-state checks pass without page errors or missing assets. Scope and final verification: `docs/HERO_DETAIL_UI.md`. Native screenshots and disposable-browser verification: `/workspace/scratch/hero-detail-review/`. Review before merging. Skill Timeline Sync/balance status remains as previously recorded.

## Previous follow-up — six-point lobby refinement (Codex, 2026-10-19)

User requested keeping the layout while refining six details, using Dark Fantasy Premium chrome without darkening Dawnmere/other themed areas. Fresh master `455de5b`; clean tree. `feature/codex-lobby-polish` starts there and fast-forwards to explicitly continued published lobby `328b004` (tree identical to prior local `c2d4857`). Previous branch preserved; publish only the refinement branch. No new merge authorization or canonical-local sync claim.

- Shorter translucent kingdom panel (progress/next unlock only), actual class/stars/levels/readiness and soft party hover/focus glow. Important Thai labels/balances/nav/party values 13px+. City name chips counter-scale to screen size, 14px active; backplates, registered action icons and ground halos replace thick text outlines. Touch retains status. Original hit geometry/unlocks/art stay unchanged.
- Existing rAF/canvases provide bounded background-only mouse parallax; world/front/hit transforms remain aligned. Five subtle tower motes omitted for lite/reduced motion. CTA edge trace and captured-floor gate acknowledgement: one 480ms activation, cancelled on Home destruction; reduced-motion/classic instant, retry on cancelled navigation. No combat/save/economy changes.
- App/spec checks,715/715 Karma/build pass. Native production-build responsive/navigation/hover/touch/six-star-party checks plus full/reduced-motion verification and actual tower-response recording: `/workspace/scratch/lobby-polish-review/`. Build size warnings remain without budget changes. Details: `docs/FANTASY_LOBBY_UI.md` six-point section.
- Next: review this branch/screenshots before merging; inspect `sky-city.component.*`, `island.component.*`, `lobby.scss`, `tower-entry.spec.ts`. Skill final Sync/balance status remains unchanged. All older handoff entries below describe their historical checkpoints.

## Previous follow-up — reference-inspired fantasy Home lobby (Codex, 2026-10-19)

User requested the surrounding menus from the supplied Dawnmere lobby reference, keeping the existing floating island. Fresh master `455de5b` contains the explicitly authorized Elira merge (PR #1). Clean checkout; `feature/codex-fantasy-lobby` starts from that master. Publish this new task branch for visual review, with no new master-merge authorization or canonical-local synchronization claim. Prior confirmed sync metadata below is unchanged.

- Gilded Home-only six-tile `LOBBY_NAV`, individual real gem/gold counters, kingdom/progression panel, live five-slot saved party/power, actual next-stage preview and large existing tower CTA. Other pages retain compact `MAIN_NAV`. Added shortcuts are existing F0 routes. No fabricated event, quest, mailbox, currency or rewards; existing building unlock/actions and save values preserved.
- Desktop/tablet/phone/short-landscape layouts; mobile progress disclosure and bottom dock. Original City/classic art/renderer/pan/roam remain; quality toggle moves to the right. New original decorative vector: `public/ui/lobby-frame.svg`; styling: `pages/island/lobby.scss`. Hero/building taps close the theme sheet so new party controls cannot leave stacked sheets.
- App/spec checks,712/712 Karma and production build pass. Native DPR2 responsive and interactive checks/artifacts described in `docs/FANTASY_LOBBY_UI.md`; `/workspace/scratch/fantasy-lobby-review/`. CSS size warnings remain; budgets unchanged. No combat, sprite, save-schema, final Sync or balance changes.
- Next: review screenshots and new task branch before merging; inspect `app.component.*`, `pages/island/island.component.*`, `pages/island/lobby.scss`. The older note's "Elira unmerged" statements describe its earlier task state; PR #1 is now merged.

## Previous follow-up — Elira supplied UI art (Codex, 2026-10-19)

User supplied `Elira_icn.zip` and requested portrait, skill icons and banner. Fresh master `72a3f34`, clean tree; `feature/codex-elira-ui-art` was created from master then fast-forwarded to published targeted-Ultimate dependency `b3c6c04`. Elira remains unmerged. Publish this task branch only; preserve prior local branches. No master merge or new canonical-local synchronization claim; last confirmed metadata below remains unchanged.

- Five supplied opaque PNGs, no embedded documents/instructions. Dedicated portrait 288², S1/S2/Ult icons 160², banner 1400×788 via Lanczos/WebP92, no crop/repaint. `HERO_ART.elira` and production inventory updated. `elira_art.py` handles standalone UI; combined `elira.py` requires the dedicated sources before writing and no longer restores the reference portrait. Inputs/hashes/rebuild: `docs/ELIRA_UI_ART.md`.
- App/spec checks, 711/711 Karma and production build pass. Combined bake reproduces five UI outputs plus character/basic projectile byte-for-byte, zero clipping. DPR2 roster/team/detail/three skill icons on desktop/mobile: zero errors, missing images or detail overflow. Review captures: `/workspace/scratch/elira-ui-preview/`. Source bytes preserved. No gameplay, scale, final Sync, optimizer or balance changes.
- Next: review supplied art and existing provisional animations; current Ult behavior remains in `ELIRA_ULT_TARGETING.md`. Older pending-UI statements below are historical and superseded by this entry. The cancelled overall UI redesign was not applied.

## Previous follow-up — Elira targeted Ultimate (Codex,2026-10-18)

User requested lowest-HP ally targeting and recipient-centred Ultimate,then explicitly chose a fixed field at the recipient position when activation occurs. Fresh origin/master72a3f34; published scale fix27edd69 has identical content to localaa76744. Clean tree; fix/elira-ultimate-target starts from published scale fix,including unmerged Elira and latest master. Publish only this task branch; no master merge or new canonical-local synchronization claim.

- Ultimate LOWEST_HP_ALLY/Infinity,self included; HP% and normal distance/ID ties. AUTO health thresholds unchanged. Select recipient at cast start,snapshot current recipient cell at F7=.5s; later HP changes do not redirect. If recipient dies during anticipation,no field; after creation recipient movement/death leaves the fixed field intact. Source death/expiry/clear policies unchanged.
- New generic RECT_6X3_CENTERED uses exact target point; full6×3 interior,clips at edges with half-open horizontal bounds. Aura,AI occupancy and visual centre agree; legacy home-zone geometry unchanged. Same6s/20%reduction,cast lock,FX phase timings and art. Dome dy35→27.25 aligns shared root to recipient feet. UI describes target; formation=field lab separates recipient from caster.
- Validation:app/spec checks,711/711 Karma,production build and10-run/floor/bot Elira-team smoke pass. Native Pixi/DOM both facings centre exactly on40%-HP target(7/8),away from caster(3/12),one lifecycle.5→6.5s,zero errors/missing/stale FX. No art changes/optimizer needed. Details:docs/ELIRA_ULT_TARGETING.md. Scale corrections from previous checkpoint remain. Historical home-zone references below describe the superseded behavior. Confirmed canonical-local sync metadata remains unchanged.

## Previous follow-up — character scale/registration review (Codex,2026-10-18)

User authorized fixing the cross-roster audit findings. Fresh origin/master72a3f34, published Eliraba8eac4 (tree identical to localb1f9152), clean tree; fix/hero-scale-registration starts from published Elira and includes latest master. Only this task branch publication; Elira is an unmerged dependency. No new canonical-local sync claim.

- All10 heroes reviewed with full-frame galleries, same-size before/after trials, body and head feature registration. Initial audit ratios were candidate estimates; trials on other heroes overshot comparable standing height because pose/costume proportions affect matching. Preserve their approved clips; docs/HERO_SCALE_REVIEW.md records every decision and remaining source-proportion limits.
- Confirmed Elira: IdleF3/F4 shift up8/7atlas px. S1/Ultimate measure largest connected opened character body,median first/last standing extent vs Idle; one source scale per clip. Both now.2621803776 (was.2307692308/.2108108108); feature size ratios improve.866→.980 and.794→.985. S2 control.990 unchanged. Shared cutters/renderer/timelines/gameplay untouched.
- Validation:app/spec typechecks,optimizer,707/707 Karma with software WebGL and production build pass; detached-ornament invariance,source rebake byte equality and optimized visible RGBA lossless checks pass.
- Pixel guard: only IdleF3/F4 and rows5/7 change. Source art, all other heroes, remaining Elira clips, UI, projectile/VFX unchanged. Zero source clipping; repeated source bake/optimized lossless checks and native before/after validation recorded in HERO_SCALE_REVIEW.md/session artifacts. Final Sync/balance status unchanged.

## Previous follow-up — Elira Ultimate visual review (Codex,2026-10-18)

Fresh origin/master72a3f34 remains authoritative; task baseline91101f6,clean tree. Preserved local S2cc0ed98 on wip/codex-hero-elira-s2-local and rebased identical-content published S2. Only fast-forward task publication; no canonical-local synchronization claim or master merge.

- Supplied elira_ult.zip:10 character poses,Charge10,Formation8,Loop8,Dissolve8 and provisional Excel. Row7 completes combat atlas; prior base/S1/S2 pixels retained. Real alpha preserved; only opaque magenta tracks use chroma recovery. Derived dome uses common520×440/root260,335 and wide board projection; originals untouched. Rebuild/source hashes:docs/ELIRA_ULT_REVIEW.md.
- Trial12FPS:chargeF2,fieldF7=.5s,recoveryF9/end.8333s. Existing RECT_6X3/HOME_ZONE/20%reduction/6s retained; no heal/revive/damage/shield/new balance values. Generic field playback defers Loop until Formation ends,keeps it after cast,then Dissolve on natural expiry. Source death/clear/reset cancel immediately. Even-width field centre corrected to2.5/12.5; mirrored real-engine lab supports home-zone field and four allies.
- App/spec/sim typechecks,optimizer,707/707 Karma and production build pass. Elira-team10 runs/floor/bot:F1–3 both100%,F4 AUTO40%/TACTICAL0%,F5–10 both0%,no tuning. Native DPR2 Pixi/DOM both facings verify one field .5→6.5s,expiry,Charge/Formation/Loop reset,zero errors/missing assets. Recordings30FPS actual canvas and half-speed:ignored tmp/elira-ult-preview.
- Final Sync/balance approval remain pending. See Ultimate review for validation and native preview artifacts. Prior S1/S2 notes below are historical,including references to an unavailable Ultimate.

## Previous follow-up — Elira S2 visual review (Codex,2026-10-18)

User supplied elira_s2.zip and requested Skill2 next. Fresh master72a3f34/task1104816;clean tree. Preserve S1 local a905265 on wip/codex-hero-elira-s1-local;rebase onto identical-content published1104816 skipped duplicate. Continue fast-forward task-branch publication only;no master merge/deletion or new canonical-local sync claim.

- Supplied S2 character10 poses,Main16 stages,Impact8 stages,provisional workbook. Row6/scale.26440678/body78px/260×170/root130,155;base+S1 pixels identical,Ult blank,other heroes/portrait/basic/S1FX unchanged. Combined bake now requires S1+S2 sources. Guide dividers removed only from derived strips;pastel matte recovery retains ivory/peach/lavender and gold instead of whitening the whole effect. Source PNG/XLSX hashes unchanged;docs/ELIRA_S2_REVIEW.md.
- Trial12FPS:F7shield.50s,recovery.6667/end.8333(.85s engine). Prior fallback.34s nominal/.35s engine/end.595s;activation+.15s engine/cast-lock+.2383s. Kit15%casterMaxHP/4s/CD15,class cooldown/ranks/gear and all S1/Ult/basic timings/values unchanged.
- Main16×118×148/pivot.5,.905405/fit1.25cells,recipient feet,under character/follow;Impact8×80×103/fit.85/body−22/follow. Both spawn only from actual positive shield recipients at activation. Main1.333s/Impact.6s are one-shot ceremonies,not stable loops or shield lifetime;no Charge/DR/field/extra grant invented.
- Generic support-only impact metadata includes positive shield recipients,self included,alongside existing heal/revive recipients. Shield host/amount/grant count unchanged. Lab snapshots real HP/shieldPct,uses realistic recipient HP for shield fixtures,shows actual positive shield floats and one PROTECTION_APPLY. Reset clears vitals/views/timers. No player save change.
- App/spec/sim checks,optimizer,703/703Karma and production build pass. New tests cover one F7 grant/self impact/dead target/dead caster,actual recipient/expiry beyond Main,no damage/heal/projectile;existing S1/healer/field/absorption regressions pass. Source/base+S1/lossless optimized character/blank Ult/FX guard checks pass;older optimized files unchanged.
- Elira-team10-run/floor/bot smoke completed;results in ELIRA_S2_REVIEW.md/current session logs. No balance tuning. Native DPR2 Pixi/DOM left/right and reset-during-anticipation capture verifies one PROTECTION_APPLY,target shield still active after flare,zero after expiry,zero errors/missing assets/stale reset views. Normal/half-speed actual-canvas videos and verification.json:ignored tmp/elira-s2-preview. These are provisional visual recordings,not final Sync Sheets.

Next:review S2 visuals before final S1/S2 Sync;Ultimate/dedicated UI sources remain pending. Inspect elira-production.ts,ELIRA_S2_REVIEW.md,skill-system.ts,skill-review.ts and sprites.ts;do not restore historical base fallbacks.

## Previous follow-up — Elira S1 visual review (Codex, 2026-10-18)

User supplied elira_s1.zip and requested Skill1. Fresh master remains72a3f34; task branch was clean at published d44110d. Preserved original local PhaseA7b7d440 on wip/codex-hero-elira-phase-a-local and rebased onto identical-content published d44110d (duplicate patch skipped). Continue wip/codex-hero-elira; only its fast-forward publication is authorized. Canonical-local confirmed synchronization metadata below stays unchanged.

- S1 supplied10 poses plus Main/Impact8-stage strips and provisional workbook. Character atlas10×8,base five rows pixel-identical,S2/Ult rows still blank,portrait/basic/other heroes unchanged. Bake now requires S1 source. Source hashes/rebuild/placement rationale:docs/ELIRA_S1_REVIEW.md.
- Trial12FPS:MainF3 nominal.1667s/engine.20s,single HealF7.50s,recoveryF9.6667s,end.8333s. Previous heal.34/.35s,end.595s; activation+.16s nominal/+.15s engine,cast-lock+.2383s. Kit heal220%ATK+10%targetMaxHP/CD8/ranks/targeting unchanged; S2/Ult/basic timing unchanged. Provisional review,not final Sync.
- Main8×114×180/pivot.5,.872222/fit1.1cells,under-character caster ritual with ground ring; optional workbook staff-head would float that ring. Impact8×76×83/fit.85/bodyoffset−22,one real healed target,lasting.6s independently of character end. No separate Charge,damage,projectile,lotus or invented art.
- Generic real-engine skillReview supports LOWEST_HP_ALLY using actual injured allied training heroes and frozen hostile sentinel. Lab automatically uses it,shows allied sprites/positive heal float and one HEAL_APPLY; actual impact recipients drive the burst. Production battle already supports heal-only impact lists. No production engine or player-save change.
- App/spec/sim typechecks,optimizer,700Karma/build pass. Elira-team10-run/floor/bot smoke:F1–3 both100%,F4 AUTO40%/TACTICAL0%,F5–10 both0%;Elira100%healing/10%AUTOdamage. No tuning. Source hashes,zero clipping,base equality and lossless optimized visible character pixels checked.
- Native DPR2 Pixi/DOM left/right checks and reset-during-gather verify one heal/Impact,zero errors/missing assets and no stale views; captures,verification.json and actual2×canvas normal/half-speed MP4s in ignored tmp/elira-s1-preview. These are provisional review recordings,not Final Timeline Sync Sheets.

Next:review S1 visuals before final Sync; S2/Ult and dedicated UI sources remain pending. Current production metadata in elira-production.ts supersedes historical base-only S1 statements below.

## Previous checkpoint — Elira Phase A (Codex, 2026-10-17)

User authorized the reported foundation plan. Branch `wip/codex-hero-elira` starts from freshly fetched `origin/master`72a3f34 (Sylvara supplied UI art). Initial cloud branch work/e29bc20 was clean,19 commits behind; no local master exists here. Read current rules,15 remote commits, other-agent changes/registries before editing. Created the local and remote task branch before edits. Shell push as webuilddeveloper returns403; use connected owner adisonkung to publish this branch. Connector-created commits may differ in metadata/SHA: verify identical local/published trees and preserve the original local commit. No master merge or branch deletion is authorized.

Last confirmed canonical-local commit (prior verified base, unchanged):
`3a61ffba88f1004661f73e06d271adb6569d2396`

Last confirmed common tree (canonical local/cloud copies):
`fc3456568a99d3b449a21fce552f4b3b0800b83c`

The user's canonical local clone has not been re-verified in this session. The Elira cloud base is not a new confirmed cross-copy sync point.

## Done

- Roster10:bailong,yuezheng,moye,tangxun,linxue,garrick,kael,mirelle,sylvara,elira. Existing healer/ID elira, Thai name เอลิรา ดอว์นเมียร์, provisional3★. Star/class/equipment/rank tables and starter team/bench unchanged. No inherited Heal Bolt conversion or revive.
- S1 one lowest-ally-HP% heal220% caster ATK+10% recipient Max HP/CD8s. S2 one lowest-ally-HP% shield15% caster Max HP/4s/CD15s, existing additive shield semantics. Self allowed; unlimited target range. Ult fixed source-side home6×3,6s,20% incoming damage reduction through the existing DamageResolver for current allied occupants. Values/names/rarity remain provisional. Class progression IDs reused; class HEAL/REVIVE rank modifiers do not invent missing effects or scale shield/aura, S2 cooldown rank upgrades remain.
- Generic RECT_6X3 geometry, HOME_ZONE field anchor and live FieldDefinition.aura. Buffable.auraModifiers queries current occupancy/living source on each modifier calculation, avoiding lingering statuses and pulse latency. Normal multiplicative modifier composition, immediate entry/exit/death, natural expiry/wave-stage clear, mirrored teams. AUTO defensive-field need checks only occupants; manual cast stays available. Existing damage fields unchanged.
- Approved base5/7/4/7/6 poses,7×8 atlas/260×170/root130,155/78px body, shared keying/body/root/torso pipeline, separate16×16 source-star basic bolt and temporary reference portrait. Zero clipping; optimized visible RGB/alpha lossless; older sprite/optimizer outputs unchanged. Source hashes unchanged.
- Support clips explicitly use base row3 poses with activation.34s nominal/.35s engine, end.595s. Skill rows5–7 blank, no fieldFx/skill FX registered. Missing sources are not claimed complete. Metadata:elira-production.ts. Details/source inventory/rebuild/progression caveats:docs/ELIRA_PHASE_A.md.

## Validation

- App and spec TypeScript checks passed; optimizer includes sim typecheck.
- Full Karma/Chromium **698/698 passed** (14 new tests). Covers heal target/activation/reduction/death, shield/expiry/absorption,18-cell geometry, actual damage/status composition, entry/exit/source movement/death/expiry/clear/mirror, AUTO/manual occupancy and rank-copy isolation; existing Mirelle/Sylvara tests pass.
- Production build passed (existing style/CommonJS warnings).
- Default-team10-run/floor/bot simulation completed:F1–4/F6=100% both,F5/F7/F9/F10=0%,F8 AUTO0%/TACTICAL50%; matches prior default smoke. Elira team(yuezheng,kael,sylvara,mirelle,elira):F1–3=100% both,F4 AUTO50%/TACTICAL0%,F5–10=0%. Elira100% of team healing/11% AUTO damage aggregate. Smoke only, no tuning or final balance claim.
- Native DPR2 Pixi(canvas present)/DOM base idle/move/basic/hurt/death, facing right/left, with Mirelle/Kael comparisons:zero page errors or missing assets. Captures/verification.json in ignored tmp/elira-preview. Temporary disposable browser saves only. Skill mechanics verified in engine specs; dome visual review is pending.
- Temporary tools outside repo:/tmp/elira-pydeps,/tmp/karma-elira.cjs. Source ZIP/copies remain read-only inputs; paths/hashes in ELIRA_PHASE_A.md.

## Pending / next agent must inspect

1. Fresh fetch/status/history and real registries. Inspect ELIRA_PHASE_A.md,elira-production.ts,hearthlight-keeper.spec.ts,fields.ts,buffs.ts,skill-system.ts and sprites.ts before edits.
2. ZIP contains only master reference/base; obtain S1 character/Healing Burst and optional Charge, S2 character/Veil, and Ult Charge/Formation/Loop/Dissolve actual source files. User says created, but they were not attached. Preserve ivory/white-gold stars/no lotus; S2 pastel pink/lavender/gold. Dedicated UI portrait/icons/banner and final Timeline Sync also pending.
3. Review/produce S1 then S2 then Ult individually. Dome6×3/6s lifecycle is independent of character recovery; no instant burst.1024×704 export target must be checked against current renderer projection. No replacement approved art or fabricated final timing.
4. Mirelle remains merged/FINAL_SYNC; see MIRELLE_FINAL_SYNC.md. Sylvara UI art complete; S1/S2/Ult final Timeline Sync remains pending. Preserve those implementations and original source bytes.
5. No balancing until roster complete. DEV_FLAGS.fullUltAtStart remains unchanged. Prior combat-timeline coupling/Tang Xun close-target surround issues remain deferred.

Native DPR2 checks pass at 1280×720,1440×1000,1024×768,768×1024,390×844,320×640 and844×390: cancel/no spend, rapid double-confirm/one charge, reveal/no spend, skip, latest results, repeat-confirmation, reachable scrolling actions and no horizontal scene overflow. Single pull, lower-star fixture, reduced motion and route cleanup pass; zero page errors or missing assets. `verification.json`, screenshots and actual-browser `summon-reveal.mp4` are in the review directory.

3★ follow-up validation: app/spec typechecks, full723/723 Karma and production build pass (size/CommonJS warnings retained). Native desktop/mobile captures verify ten3★ cards use the supplied asset; isolated mixed1★/2★/3★ fixture verifies both sealed backs and all12 flying backs, with zero missing assets/page errors. Review artifacts: `/workspace/scratch/summon-3star-review/`. Source-copy SHA256 matches exactly.

Publication authorization (2026-10-20): after explicit disclosure of the public GitHub destination and the new free-summon code/documentation payload, the user instructed “Push งานที่ค้างทั้งหมดขึ้นเลย”. This resolves the earlier automatic-review publication blocker and authorizes pushing all completed pending work to public `adisonkung/ProjectGM` on the existing task branch. Fresh audit found only `wip/codex-summon-reveal` has unpublished file content; all other local branch tips match content already on origin. Publish the full free-summon implementation plus handoff notes, verify remote/local tree equality, and retain branches/checkpoints. Master is unchanged; no new merge or canonical-local synchronization claim. Product validation remains the completed app/spec checks,729/729 Karma,production build and native zero/funded-wallet checks; only documentation changed afterwards.

### Formation nameplate spacing correction — 2026-10-20

User reported names overlapping the next lane's heroes. Increased standalone board height and added explicit vertical lane gaps, including phone, short landscape and portrait-tablet sizes. Shared battle placement styles and saved positions are unchanged. App/spec typechecks, 739/739 tests and production build pass. Native browser geometry checks verify nameplates do not intersect the following lane's sprite-sheet bounds at 1440×1000, 1280×720, 768×1024, 390×844, 320×640 and 844×390. Existing build warnings remain. Local review branch only.

### Premium adventure visual refinement — Codex, 2026-10-20

User requested a more premium treatment for the same tower/dungeon work. Continued clean on `wip/codex-adventure-ui` after fetching unchanged `origin/master` `537420c`. Refined shared brass/ivory/navy palette, ornate noninteractive frame corners using existing `lobby-frame.svg`, beveled gold CTA highlights, heading crests and quieter typography. Tower adds connected diamond floor medallions, decorative progress pips and a selected-floor watermark. Dungeons add static SVG mission sigils, a unified tab rail, tier plaques and grouped reward chips. Background art is unchanged; reduced saturation and a softer layered vignette retain the existing moving atmosphere. Gameplay/services/entry restrictions are unchanged. App/spec typechecks,742/742 Karma and production build pass; production browser covers all five menus and six viewports plus entry, Hunt, locks, reduced-motion and hidden-tab pause. No browser errors/missing assets/page overflow. Tower8.33kB and dungeon10.69kB styles now warn against the existing8kB threshold (error budget24kB); budgets are unchanged. Review uses `/workspace/work/adventure-premium-*` and refreshed `adventure-*-desktop/mobile.png`. This refinement is local, with no new merge or canonical-local synchronization claim.

### Publication and merge authorized — 2026-10-20

The user explicitly instructed “Push merge เลย” after reviewing the premium adventure changes. This authorizes publishing the complete pending formation/tower/dungeon source, generated backgrounds and task documentation to public `adisonkung/ProjectGM`, and merging `wip/codex-adventure-ui` into master. Supersedes local-only/no-new-merge statements above for this completed task. Final product at `3e20daa` passed app/spec typechecks,742/742 Karma,production build and native browser checks; only this authorization note changes afterwards. CLI push was rejected for runtime identity `webuilddeveloper`; use the connected owner account. Verify the remote task and merged master trees against finished local HEAD. Retain existing task branches; no new canonical-local synchronization claim.

## Draeven Morcant Phase A — Claude, 2026-10-22

Branch `wip/claude-hero-draeven` from fresh `origin/master` 41e828f (clean reconciliation; Vaelric merged = hero #11). New hero #12 `draeven` (Tank / Fighter label → existing `tank` class), base combat + S1 character clip + provisional S2 / Ult clips, kit + generic `retaliation` / `drainToSource` status mechanics. All gameplay numbers and skill timings provisional; no VFX, icons or banner supplied yet; no balance changes. Details: `docs/DRAEVEN_PHASE_A.md`, CLAUDE.md section. Sources tracked in `assets/heroes/Draeven/` (read-only inputs). Validation: app/spec typechecks, full Karma 803/803; production build could not run in the cloud (Google Fonts inlining 403 from the sandbox proxy) — run `npx ng build` locally before merge. Cloud push is blocked (403); delivery is a patch series applied to the same-named local branch. Next: Draeven VFX (S1 activation / loop / spike eruption, S2 charge / wave / impact, Ult charge / final hit), hurt clip, UI art, Timeline Sync. Last confirmed canonical-local sync metadata unchanged.

## Run cadence + settle-before-cast — Claude, 2026-10-22

Branch `feature/claude-run-cadence-skill-stop`, stacked on unmerged `wip/claude-hero-draeven` (local 771ae52 / cloud equivalent, tree 38e392d). User: every hero should run with Draeven's rhythm, and units must stop before using a skill instead of sliding. `runPace(frames, ms)` / `RUN_STRIDE` (sprites.ts) now derive every hero walk `pace`; `BattleEngine.gliding` holds ready skills / ultimates until the unit has arrived in its cell (interrupts exempt). Full Karma 805/805, typechecks pass; production build not runnable in the cloud (Google Fonts 403). Hero-sim smoke shows only small shifts. Last confirmed canonical-local sync metadata unchanged.

Follow-ups on the same branch: (1) Vaelric's run row holds four stride cycles → `AnimDef.cycles` + ms 92 (was 35, feet shuffled far too fast). (2) User: every other hero's walk jerks and sways. Walk rows of the older sheets jump sideways between frames (Kael ±18 px, Garrick ±14, Sylvara ±16, Elira/Tang Xun 10, Mo Ye 7). New `tools/sprites/walk_stabilize.py <id> --write` template-matches head + chest to frame 0, shifts each frame, re-plants the feet; applied to kael, garrick, sylvara, elira, tangxun, moye, yuezheng, bailong, linxue, mirelle (Draeven/Vaelric untouched) + `sprites:optimize`. Re-run it after any `<id>.py` rebake. Typechecks + Karma 805/805 pass.

## Draeven S2 + Ult character clips — Claude, 2026-10-22

Branch `wip/claude-hero-draeven-skills`, stacked on `feature/claude-run-cadence-skill-stop` (itself on unmerged `wip/claude-hero-draeven`). User supplied the S2 and Ult character sheets (white-background JPEG, 8 × 7 @ 1000 px), tracked unchanged as `assets/heroes/Draeven/skill/draeven_s2_release_v2.jpg` / `draeven_ult.jpg`; VFX + Timeline Sync follow later. `draeven.py` keys them from white, strips the baked S2 wave/burst/disc (body only), bakes S2 row 6 (27 f, damage F11) and new Ult row 7 (28 f, hold F13 600 ms, single slam F17); atlas 28 × 8, rows 0–5 byte-identical. Kit/gameplay unchanged. Typechecks + Karma 805/805 pass. Last confirmed canonical-local sync metadata unchanged.

Follow-up (same branch): user found S2 "chipped" → baked wave / burst / disc kept, white cores re-filled; cell widened to 290 (root 145). Ult hold moved to the horizontal wind-up F15 and lengthened to 1.5 s with the supplied blade charge aura (`vfx/draeven_ult_charge_aura.png` → `draeven_ult_vfx.py` → FX `dr-ult-charge`, f1–f8 then f6–f8 loop, ends at STRIKE_START). Typechecks + Karma 805/805 pass.

## Jade Court UI — Codex, 2026-10-23

`wip/codex-jade-court-ui` starts at fetched `origin/master`1eeba94. User asked for readable, modern luxury fantasy UX/UI without violet-black and with smooth buttons/windows. Ivory/jade/brass shell and Home/hero folios; menu controls harmonized; hero search + counts + empty reset; consistent detail/account navigation; short CSS motion and native dialog transitions with reduced-motion handling. Original game art and gameplay/services are unchanged. App/spec checks,baseline Karma805/805,updated UI10/10,production build and40 menu route-size checks plus battle prep/start at3 sizes pass. Review details/limitations: `docs/JADE_COURT_UI.md`; local review assets under `work/ui-review/`. CLI task-branch push returned 403 for runtime identity `webuilddeveloper`. The connected owner has push permission, but automatic approval review rejected GitHub tree publication because this is a public repository and this request does not explicitly authorize disclosure of the source/documentation payload. Local work is complete; ask the user for explicit publication approval before retrying. No remote task branch was published. No master merge; previous confirmed canonical-local sync metadata remains unchanged.

## Official game name — Codex, 2026-10-23

User chose **Eldervane / เอลเดอร์เวย์น** and explicitly asked to record it in the documentation. Canonical PROJECT_RULES §1, README, architecture and current feature notes record the name; shell/welcome/browser/route labels and save download/error copy match. Existing save IDs, storage keys and transfer format are unchanged. Branch `feature/eldervane-game-name` continues local Jade Court UI3056e38. Public GitHub publication is still pending explicit user approval; do not retry the rejected publication solely because the game was renamed. No new canonical-local synchronization claim.

Naming validation: app/spec TypeScript checks pass; full Karma807/807; native390px browser confirms English/Thai welcome, shell branding and route title without overflow. No new tests were added for literal copy replacements.

## Eldervane logo — Codex, 2026-10-23

`feature/eldervane-logo` continues local game-name/UI commits. User approved refining the supplied steel/gold/blue floating-tower logo and installing it in the game. Generated full + compact transparent masters and WebP files: `public/ui/branding/`. Welcome, shared header and summon heading now use the appropriate variant; see `docs/BRANDING.md`. Existing gameplay/save/animation timing and previous sync metadata remain unchanged. The user confirms Cloudflare is connected to `adisonkung/ProjectGM` production branch `master`. Earlier public publication approval is still pending; finish local validation and request concrete publication/deployment approval before retrying the rejected operation.

Logo validation: app/spec checks,Karma807/807,production build and10 responsive production-browser logo cases pass, including Home-link/summon-logo checks; no page errors/overflow/overlap. Work is complete locally and ready for review. Request explicit permission to publish source/assets/docs and merge the local UI,name,logo stack into public `adisonkung/ProjectGM` master to trigger the user's connected Cloudflare deployment. No live deployment has occurred in this task.

## UI, name and logo publication authorized — 2026-10-23

The user answered “อนุญาต” to the explicit request to publish the UI, game-name and logo source/images/documentation to public `adisonkung/ProjectGM` and merge into `master` for the connected Cloudflare Worker. This authorizes the complete reviewed local stack3056e38,e19e6ad,6001d53 and supersedes earlier pending-approval statements for those changes. Source is complete: app/spec checks,Karma807/807,production build and native responsive/UI/logo checks pass. Runtime CLI identity cannot push; use the connected repository owner. Verify published and local trees before merge; retain task branches. Merge/deployment status must be queried from GitHub/Cloudflare and must not be inferred from this authorization note. No new canonical-local synchronization claim.

## Refined Citadel UI — 2026-10-23

User approved implementing the reviewed Japanese/Korean fantasy drafts across every page. Fresh fetched base f65ed90; current task `wip/codex-eldervane-fantasy-ui`, remote review branch created before implementation. See `docs/ELDERVANE_CITADEL_UI.md`. All pages now use charcoal/crimson/thin gold styling and angular controls; new environment-only WebP assets live in `public/ui/eldervane/`. Original hero art/data, gameplay/services and save format remain. Home map toggle preserves the original interactive city/classic scenes; paused roaming in panorama avoids hidden simulation publications. Formation adds a desktop real-roster sidebar, without changing legal cells or placement rules. Validation complete: app/spec checks,Karma807/807,production build;90 menu route/viewport checks plus4 welcome sizes and functional map/building/search/list/formation keyboard-persistence/tabs/summon-cancel-reward/reduced-motion checks; battle prep/start at390,844landscape,1440. No overflow/page errors/missing local assets. Evidence: ignored work/fantasy-ui/. Style/Pixi warnings remain without budget changes. Automatic approval review rejected publishing this new source/docs/art tree to public GitHub, stating implementation approval did not authorize disclosure of this specific payload. Remote task branch remains at base; only2generated-background blobs were accepted, with no source tree/commit/PR or master merge/deployment. Ask explicit permission to publish the complete new source/docs/art and merge master for the connected Cloudflare deployment; do not bypass the rejection. Last confirmed canonical-local synchronization metadata remains unchanged.

## Refined Citadel publication authorized — 2026-10-23

User explicitly answered “อนุญาต” to public publication of the new UI source/docs/art and master merge for Cloudflare. Supersedes the previous automatic-approval blocker for this complete task. Product validation at425a05f is green; only authorization documentation changes afterwards. Use connected repository owner, preserve local history/task branches, verify source trees and the exact merge commit's Cloudflare check. No new canonical-local sync claim; authorization alone is not a deployment-success claim.

Party refinement: smaller desktop count/power,22px power glyph, raised gold-framed44px upper-right formation action with hover/press/focus and reduced-motion support. Champagne/ivory logo recolors remain previews only. See HOME_REFERENCE_REVIEW latest follow-up. No deployment.

Header follow-up: user approved champagne/ivory logos in runtime (compact shared navigation/summon heading, full welcome). Team corner action inset increases7px desktop/5px mobile. Home lower gold rail is brighter with layered metal and resource gloss. Wallet formats exact values below100k and truncated k/m/b above, with full accessible/title values; saved balances unchanged. Fixed wallet widths reserve six characters across breakpoints. No deployment; current screenshots/checks live under ignored work/home-reference/*wallet*.

Header seam refinement: replace the heavy multi-line gold rail with a single1px warm metal edge, restrained inset highlight, irregular specular glints and a6px translucent reflection fading into the sky. Removes the detached opaque brown/gold lower stripe. Pointer-transparent decoration, no changes to dimensions/navigation/currency behavior. No deployment.

Home deployment authorization (2026-10-24 Bangkok): user approved the reviewed Home and explicitly requested deployment, then the next page. This supersedes no-deploy statements above for the completed Home changes only. Publish the reviewed Home snapshot through a task branch/PR, verify the remote tree before merge, inspect Cloudflare status for the actual merged commit. Next page: hero collection, use reference02/14/18 and real hero data; show screenshots before deploying that next page.

## 2026-10-29 — Home/profile UI task
Branch `fix/lobby-profile-customization` based on freshly fetched origin/master f85731d. Compact Home, square contained profile portrait, zoom-out with viewport-filling sky, adventure text contrast, Account > ตกแต่ง with roster portraits/four frame themes. Optional profile cosmetic fields preserve v6 compatibility and transfer with save. Existing untracked karma.ci.cjs preserved and excluded from commit. No deploy/master merge. See PROFILE_CUSTOMIZATION_REVIEW.md for checks/screenshots. Last confirmed canonical-local sync base above is unchanged.

### Profile frame visual follow-up — 2026-10-29
User requested ornate frames with flowing/sparkling effects. Implemented four theme-specific SVG ornaments and CSS animation in shared/profile-portrait.component.{ts,html,scss}; no save logic change. App/spec checks,890 Karma,production build and real desktop/mobile/motion checks pass. Review pairs and actual-game motion: profile-frame-review/README.md. Same task branch. No deploy/master merge; confirmed canonical sync base unchanged.

### Full hero banner follow-up — 2026-10-29
Hero detail now displays full native-ratio banner and puts identity/status below artwork. Review: banner-fit-review/README.md. App/spec,890 Karma,production build pass; desktop/mobile browser ratio checks. Same local task branch; no new push attempted because approval for previous rejected push is pending. No deploy/master merge; confirmed canonical sync base unchanged.

## 2026-10-29 — Cross-lane melee contact
User requested quarter/half-cell approach before melee. Branch fix/combat-melee-lane-contact from freshly fetched f85731d, independent of UI branch fix/lobby-profile-customization (UI commits preserved). Shared continuous contact check and fractional stance movement; hero/monster basic hits require real contact and recheck at impact. No stat/ranged/skill-area retuning. App/spec,900 Karma,production build,60 hero-sim battles and actual lab position validation pass. Review: MELEE_CONTACT_REVIEW.md. No push attempt because prior source-export approval is still pending; no merge/deploy. Existing confirmed canonical-local sync base remains unchanged.

## 2026-10-29 — Publication explicitly authorized
User requested push and merge to master for completed UI/frame/banner/melee changes. Previous export approval blocker is resolved by that explicit request. Combined tree retains both work streams; only documentation append conflicts needed resolution. User-requested 10-hero portrait/banner archive: docs/exports/hero-portraits-and-banners-without-dark-fantasy.zip (20 original WebP images; excludes Vaelric,Draeven,Mordrienne,Sylas,Lucien). ZIP and source hashes verified. Combined validation precedes checked-head PR merge. No separate Sites deployment requested; prior pending/no-merge statements are historical. Last confirmed canonical-local sync base remains unchanged.

Combined publication candidate validation: app/spec typechecks,902/902 Karma specs,production build and60 shipped-roster AUTO/TACTICAL battles pass. The 4,083,890-byte ZIP contains20 original images plus README/manifest; hash verification passes. Only docs and archive were added after the tested combined code tree. Publish the task branches and merge via a PR with the reviewed head SHA; verify resulting master tree matches this candidate. This is not a claim that the user's canonical local clone has synced.

## 2026-10-30 — Art refresh / landscape Home
Branch fix/hero-art-landscape-home from freshly fetched84f5a22. Imported supplied21-image ZIP:11 portraits including Draeven,10 banners. Source retained assets/ui/hero-refresh-2026-10-30.zip; reimport via tools/dev/import_hero_ui_art.py; source/output hashes/dimensions in docs/hero-art-refresh-2026-10-30.json. Landscape Home enlarges profile/team and fits main city into a clear region to their right/above footer; icon labels at distant scale. Full original aspect ratios retained for banners. App/spec,902 Karma,production build,six real landscape sizes,22 banner ratio checks and hit-target/profile interactions pass. Review: hero-art-home-review/README.md. No gameplay changes or master merge/deploy. Previous confirmed canonical-local sync base remains unchanged.

## 2026-10-30 — Hero breakthrough artwork checkpoint
User confirmed portraits are ready and requested the deferred character stones. Branch wip/codex-hero-breakthrough-art continues1e9f103 (required latest portrait base). Scope90 art variants for current15-hero roster:3 stones+3 fragments each. Production manifest docs/art/hero-breakthrough/manifest.json records portrait hashes and per-hero state; original generated sheets retained assets/generated/hero-breakthrough. All15 source sheets generated and90 transparent512px variants packaged, including a PNG ZIP. GM catalog groups six variants per hero; older Bai Long examples superseded. App/spec typechecks,902 Karma,production build and desktop1600x900/landscape844x390 real-browser validation passed;90 images decoded, no errors/overflow and semantic save JSON unchanged. Review and paired source/game evidence: docs/art/hero-breakthrough/README.md. Task branch pushed only. This is artwork/GM review scope, not an implicit economy/save migration or conversion implementation. No deploy/merge. Confirmed canonical-local sync base unchanged.

Shadow Violet aura follow-up (15 November 2026): the user approved the palette and requested stronger smoke/clone presence. Added looping violet wisps behind every living Echo. Pixi uses one shared 64×96 procedural alpha texture and three owned sprites per clone, released on removal/destroy; DOM battle and all-15 gallery share CSS wisps. No gameplay/stat/skill changes. Static reduced-motion treatment, no extra sprite blur or per-frame texture generation. Updated before/after gallery, live combat, mobile and motion evidence in `docs/reviews/echo-trial/`. App/spec typecheck, 981 Karma tests and browser 5v5 victory/rewards passed; no browser errors or mobile overflow.

Smoke revision after user feedback (15 November 2026): replaced the rejected diffuse cloud billboards with a shared authored tapered SVG wisp (`public/vfx/echo-shadow-wisp.svg`), used by both CSS and Pixi. Short asymmetric strands sit beside the lower body, with separate phase offsets and existing small fragments. No new blur filter or character texture modifications. Pixi loads the one cached asset once and keeps ownership with Assets across sessions; unit-owned wisp sprites still retire with the unit. Current media replaces the earlier cloud preview, preserved as `roster-rejected-clouds.png` for comparison. Visual approval is still the user's.

Echo Trial acceptance audit (Codex, 15 November 2026): continued on `wip/codex-echo-trial` after the user provided the functional acceptance checklist and confirmed keeping Shadow Violet. Added explicit idempotent BattleEngine/SkillSystem disposal on retry/rebuild and route destruction; scheduled effects, fields, cached recipients, source maps, units and listeners are released. Added optional per-tier `echo` profile overrides and renamed the ATK setting `attackMultiplier` (no stat retuning). Fixed fractional reward labels via DecimalPipe without changing grants. Corrected the QA capture timing to wait for existing item images to decode; no replacement item-icon component is introduced. Extended faction-effect/lifecycle/tier tests and added `tools/dev/echo-trial-browser.cjs`. Actual-browser report (`docs/reviews/echo-trial/end-to-end/report.json`) passes 9 scenarios: full/three-member teams, real Echo heals and offensive targeting, S1/S2, no Echo ultimate, victory/rewards, defeat/no reward, retry and SPA disposal/re-entry, level-independent tier stats, other dungeon/tower smoke runs and a player Ultimate. App/spec checks, 985 Karma assertions, production build and 20 shipped-roster simulation battles pass. Full file/system/limits report: `docs/ECHO_TRIAL_IMPLEMENTATION_AUDIT.md`. Current hero model has no summon/pet/transformation effects; no existing hero was skipped. No merge/deploy, original hero definitions/art unchanged, `karma.ci.cjs` remains untracked. Confirmed sync-base metadata is unchanged.
