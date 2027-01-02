# Accounts and saves on a server

2 January 2027, branch `wip/claude-login-cloud-save` from `origin/master` at `38d2bb26`.

User: "เริ่มทำล็อกอินและเซฟเลย เผื่อย้าย VPS ไว้ด้วย", after choosing invite codes, one per person, and Cloudflare's free plan for a test with 5 to 10 people.

| | |
|---|---|
| ![Title page asking for a code](login-computer.webp) | ![The same on a phone](login-phone.webp) |
| ![Settings on a phone](settings-phone.webp) | |

![Admin page](admin.webp)

## What a player sees

- **First visit:** the title page asks for the invite code. A link (`/#invite=…`) fills it in.
- **Another device:** same code, the save is there.
- **Settings > บัญชี:** name, time of the last save, save now, sign out (only when everything is up).

Nothing of this shows until there is a database and a first invite.

## The arena and the chat

2 January 2027, branch `wip/claude-arena-chat` from `origin/master` at `1e5c247b`. User: "เริ่มอารีนาและแชต", the last step of the plan.

| Whom to challenge | Before the fight |
|---|---|
| ![Five opponents, and where the player stands](arena-list.webp) | ![Both teams face to face](arena-scout.webp) |

| The fight | Their Ultimates come from the right |
|---|---|
| ![The arena](arena-fight.webp) | ![An Ultimate of the other team](arena-their-ultimate.webp) |

| On a phone | |
|---|---|
| ![The list](arena-list-phone.webp) | ![A fight](arena-fight-phone.webp) |

| The chat | |
|---|---|
| ![The last line on the home page, and one person who wrote alone](chat-home.webp) | ![Everybody](chat-world.webp) |
| ![Guilds look for players](chat-recruit.webp) | ![Two alone](chat-private.webp) |
| ![Whom one talks to](chat-people.webp) | ![On a phone](chat-phone.webp) |
| ![What the admin sees](chat-admin.webp) | ![The arena in the ranking](arena-ranking.webp) |

What a player notices in the arena:

- It opens with floor 3 of the tower. Five opponents to choose from, their teams can be looked at for free, ten fights a day.
- The other player does not have to be there: their team fights by itself, and the own team does the same while the player is away. It is the team of now or one of the three saved ones.
- A stronger opponent brings more points and costs fewer. Who was attacked wins or loses half as much, sees it in the list of fights and may answer a defeat within three days. The card on the home page counts attacks nobody has looked at.
- Everybody has three times their health there and starts with 30 % of the gauge, so that a fight is decided by more than the first blow: 40 s on average, seven to nine Ultimates. After 45 s the ground heats up and damage grows until somebody falls.
- Leaving a fight is a defeat, however it is done. Every fight pays gold, 300 for a win and 100 for a defeat.
- Six tiers. On Monday a letter brings the reward of the tier, and all points move half way back to 1,000.
- Keepers of the arena ("ผู้เฝ้า…", marked as such) are teams of the game. They fill the list while there are not enough players near one's own points.

The chat was a drawer over the full height of the right edge at first. The user asked for changes of "ตำแหน่งและขนาด, หน้าตา, เพิ่มห้องหรือแชตส่วนตัว" on the same day, the rest of this is the second version:

- **Where:** a small window at the lower left, 580 × 540 on a computer and the left half of a phone. The page beside it stays in sight; on the home page the buttons at the top and the hero stay free. On the home page a strip over the events shows what was said last and opens the chat, where the sign on it points to.
- **Look:** the double gold line and the dark lacquer of the mail window, the rooms as a list at the left, larger portraits and letters, own lines in burgundy.
- **Rooms:** everybody, the guild, "หากิลด์" and "ส่วนตัว". Who belongs to a guild and speaks in หากิลด์ shows its card below the line, with level, seats and the button to join or to ask.
- **Two alone:** from a tap on a line, from the members of the guild ("คุย") or by a search for the name of an island. The list shows the last line of each talk and what is not read yet.
- A tap on a line of somebody else: talk alone, tell the admin, block. Blocking counts on every device: nothing of that player is shown in any room, and neither can write to the other. It is taken back in ส่วนตัว.
- As before: 160 characters a line, new lines within 2.5 s while people talk and every 7 s when it is quiet, not open during fights.

What two players say alone is on `/admin` only when one of them reported the line. Whoever can open the database itself can read it.

Found on the way, and on the live site too: on the tower and the missions page the windows for letters and news opened behind the page. Windows that the header opens now lie above every page (`shared/on-top.ts`), checked on 13 pages.

The admin has a tab for it on `/admin`: reported lines first, each can be deleted, its player kept quiet for an hour, a day or a week.

Chosen without asking, easy to change: all numbers of the arena (`core/data/arena.ts`), asynchronous fights instead of live ones, polling instead of an open line (an open line would tie the game to Cloudflare).

Balance: `npm run arena-sim`. The same team on both sides: 45 of 96 fights won by the left one, half of them over after 40 s, nine of ten after 60, the longest took 123.

Checks: 1,796 Karma tests; 55 backend tests, 18 of them also on Cloudflare's own runtime; production build (942.6 kB initial). One request costs 0.4 to 1.5 ms of processor time, the free plan allows 10 (measured before the second version of the chat; its signs are looked up by index only). Real browser against a local Cloudflare at computer and phone size: fights won, lost and given up, with WebGL and without, the attacked player's card, log and place; four people in the chat, in two guilds and without one: all rooms, two alone, too fast, reported, deleted, kept quiet, blocked. No page errors. A database made by the version that is live opens without any difference in the saves; that rehearsal found that players from before had no place in the arena until they did something, which is fixed and has a test. Not tried on a real phone.

## Letters, notices, guilds and the ranking

2 January 2027, branch `wip/claude-online-community` from `origin/master` at `4a7e8c00`. User: "ได้แล้ว เริ่มขั้นต่อไป", step 3 of the plan. Until now other guilds, their members, the letters and the news were examples written into the game.

| Guild | Members, as the leader sees them |
|---|---|
| ![The hub](guild-hub.webp) | ![Members, requests and settings](guild-people.webp) |
| ![Finding one on a phone](guild-find-phone.webp) | ![Members on a phone](guild-people-phone.webp) |

| Ranking | |
|---|---|
| ![The tower](ranking-tower.webp) | ![The teams](ranking-power.webp) |
| ![The tower on a phone](ranking-phone.webp) | ![The guilds](ranking-guilds.webp) |

| The admin writes | The player gets |
|---|---|
| ![A letter with gifts](admin-letter.webp) | ![The letter in the game](mail-from-admin.webp) |
| ![A notice](admin-notice.webp) | ![The notice in the game](news-from-admin.webp) |

What a player notices:

- **Guild:** found one, find one by a part of its name or its number, join at once or ask. The leader and the officers answer requests, and the one who asked gets a letter. The leader names officers, hands the lead on, writes the board, decides who may come in. When the leader goes the officer who is there longest leads; the last one closes the door.
- **Check-in:** 20 guild coins for the player as before, and 100 EXP for the guild. Once a day, also for somebody who changes the guild.
- **Ranking**, in the menu: tower (Normal and Nightmare floors together), power of the team, guilds. The first three hang as banners with the portrait each player chose, the own place always stands at the end of the list.
- **Letters and news** come into an open game within a quarter of a minute.
- **Names:** others see the name of the island, never the one in the list of the admin.

What the admin can do on `/admin`: write a letter to everybody or to one player, with up to eight things in it and an end, see how many took them, and take it back (what was taken stays). Write a notice, pin it, change it, remove it. A letter to everybody also reaches players who come later, as long as it has not ended.

Left for later: donations, guild shop and guild boss (the numbers of the guild are placeholders, coins buy nothing yet). A guild that somebody tried while they were examples is gone, and so are its coins.

Checks: 1,754 Karma tests; 37 backend tests, 18 of them also on Cloudflare's own runtime; production build (941.6 kB initial). One request costs 0.3 to 1.5 ms of processor time, the free plan allows 10. Real browser against a local Cloudflare, nine players, computer and phone size: founded, found, asked from two devices, let in, checked in, promoted, sent away, the leader left; a letter and a notice written and received in an open game, gifts taken once. Backend tests also cover two players and one last seat, a sixth request, a letter that belongs to somebody else, one that ended, and orders nobody may give. Saves of the version that was live before open with the sample guild as the only difference. No page errors. Not tried on a real phone.

## The server decides

2 January 2027, branch `wip/claude-server-rules` from `origin/master` at `d311c21f`. User: "เริ่มขั้นต่อไป", the step announced since the first version: until now the server believed the save it was given, so anybody who could open the tools of a browser could write themselves heroes and gold.

Now a page tells the server what the player did ("summon ten", "enhance this sword"), never what came of it. The server does it on the save it keeps, by the rules of the game, with its own dice and its own clock, and sends the save back.

| Waiting for an answer that does not come | A win while the line is down |
|---|---|
| ![The sign on a computer](wait-computer.webp) | ![The result card on a computer](counting-computer.webp) |
| ![The sign on a phone](wait-phone.webp) | ![The result card on a phone](counting-phone.webp) |

What a player notices:

- **Mostly nothing.** Potions, equipment, team, mail, missions, island, shop show at once as before and go up together 1.5 seconds later.
- **Summons, crafting, sweeps, artifact fusion and the levels where a line of stats grows** wait for the server, because only it throws the dice. Usually a blink; after a third of a second a ring turns, without a line or after six seconds the sign says so and offers "ไม่รอแล้ว". What was not done yet is then never done; what was done shows up by itself. It can never count twice.
- **Fights** open at the server while the loading screen runs, and are paid by it. A win without a line waits on the result card and is paid when the line is back.
- **The day of the game turns at midnight in Thailand**, for everybody, whatever the clock of the phone says.
- **Two windows of one browser** simply go together. The window that asked which save to keep is gone.
- **Pages that are open during the update** have to be loaded again.

What the server does not know: **how a fight went.** Fighting it again takes about a hundred times the work one request may do on the free plan. It knows which fight began, when, and who was sent, pays each beginning once, and refuses a win that is faster than any team could be (foe HP against the attack of the team; the limit lies almost three times above the best of 39 measured stages), or that took longer than the time that really passed. Somebody who writes a program can therefore still report wins they did not fight, one believable fight at a time. On a VPS the fights could be checked as well.

The switches for testing count on the server too: free summons, the button that fills the bag, full gauges, GM for everybody (`core/data/dev-flags.ts`). They have to go off before strangers play.

Checks: 1,739 Karma tests; 28 backend tests, the 12 that need no clock also on Cloudflare's own runtime and on the single file for a VPS; production build (941.6 kB initial). One request costs 0.1 to 2 ms of processor time (150 kB save), the free plan allows 10. Real browser, computer and phone size, against a local Cloudflare: first visit, mail, bag, summon, craft, enhance, team, potion, two real fights and the next floor; no line, a lost answer, an answer after 7.5 seconds, a fight that cannot open, a win without a line; a tap and the page closed at once; a second device during a summon; a clock three days ahead; two windows; lies typed into the page (a whole save, a win without a fight, a closed floor, stars and weapons nobody paid for): nothing came of them. Saves written by the server that was live before open unchanged in this one and go on. The data moved from Cloudflare to a machine: 22 players, 20 saves. No page errors. Not tried on a real phone.

## The title page asks once

2 January 2027, branch `wip/claude-title-login-first`. User: "ตอนนี้มันเข้าสู่เกม login เข้าสู่เกม มันซับซ้อนไปหน่อย". Before, the page said "tap to start" to everybody and only then asked who plays.

| Not signed in: opens by itself | Signed in, or right after it |
|---|---|
| ![The sign-in on a computer](title-login-computer.webp) | ![Into the game on a computer](title-enter-computer.webp) |
| ![The sign-in on a phone](title-login-phone.webp) | ![Into the game on a phone](title-enter-phone.webp) |

- **Not signed in:** the sign-in comes when the name of the game stands, without a tap. Whoever closes it sees "แตะเพื่อเข้าสู่ระบบ".
- **Signed in on this browser before:** no sign-in at all, "แตะเพื่อเข้าสู่เกม" and the name of the player.
- **Back from Google or after the code:** the window closes, "แตะเพื่อเข้าสู่เกม" appears.
- **No line:** the window says so by itself and offers another try.
- **On a phone** the window stands under the name of the game. Only with a field to type in it stands at the top, above the keyboard.

**Signing out** stays in the account category of the settings (user: "ให้อยู่ในบัญชีเหมือนเดิม"). New: it asks once before it signs out.

![Sign out in the account category, computer and phone](settings-sign-out.webp)

Checks: 1,730 Karma tests, production build (940.8 kB initial). Signing out at both sizes: asked first, closed with Esc, no line (stays in, says why), then the sign-in opens. Real browser against a local Cloudflare with a stand-in for Google's page, computer and phone size (the phone with reduced motion): first visit, window closed and opened again, new account with the code, next visit, no line and back, a tap during the opening, Google alone, opened inside LINE. The words of the game never showed before the sign-in. No errors. Not tried on a real phone.

## Sign in with Google

2 January 2027, branch `wip/claude-google-login`, on top of `wip/claude-server-only-save`. User: "ทำเป็น login google และใส่รหัสเชิญได้ไหม แค่รอบแรกรอบหลังก็ login google ปกติสำหรับคนมีโค๊ด ไม่ต้องมา login ด้วย code ตลอด".

| | |
|---|---|
| ![The button, on a phone](google-phone.webp) | ![A Google account the game does not know yet](google-first-phone.webp) |
| ![With an invite link, on a computer](google-computer.webp) | ![Opened inside LINE](google-line.webp) |

- **First time:** the Google button, choose the account, type the invite code once. With an invite link nothing has to be typed.
- **Afterwards, on any device:** the Google button alone. The save is there.
- **The code alone** goes on working ("ใช้รหัสเชิญอย่างเดียว"), for somebody without a Google account.
- **One code, one Google account.** Another account with the same code is told so. A new code from the admin unties the old account; the admin page shows who is tied.
- **The whole page goes to Google and comes back**, no small window: Google does not support that on an iPhone. A page thrown away by the phone while the player looks for the code still knows the account.
- **Inside LINE, Facebook and the like** Google refuses everybody. The game offers to open outside. Invite links leave LINE by themselves.
- **In the middle of a game** (the admin made a new code) only the code is asked for, because leaving the page would lose what was just played.
- Google tells us the account number and the email address; kept is a fingerprint of the number, nothing else.

Shown because the client ID stands in `wrangler.jsonc`: [the steps](../../../server/README.md#sign-in-with-google).

### Checks of the Google sign-in

1,728 Karma tests, 22 backend tests (six with notes signed by a key of our own: forged, unsigned, changed, for another game, from another house, too old, from tomorrow, stolen from another browser), production build (940.8 kB initial). The code read Google's real list of keys and refused a wrong signature. Real browser against a local Cloudflare with a stand-in for Google's page, computer and phone size: invite link, sign out and in again, changed mind, new account, page reloaded while looking for the code, a code of somebody else, a phone taking the place of the computer and back, LINE, admin page, a new code in the middle of a game. No errors. Played through once more with the user's real client ID in place (still the stand-in page). The user signed in with Google itself on the live site on 2 January. Not tried on a real phone.

## The save on the server only

2 January 2027, branch `wip/claude-server-only-save`. User: "ถ้ามีระบบ login แล้ว เอาระบบเซฟลงเครื่องออกที" and "เคลียเซฟเก่าๆหมดได้เลย". The first version kept the save on the device and a copy on the server; now the server has the only one.

| | |
|---|---|
| ![No line, on a phone](notice-phone.webp) | ![No line, on a computer](notice-computer.webp) |

- **While playing:** the save goes up 1.5 seconds after a change, at the latest every 6 seconds, and when the page is hidden or closed.
- **On the device:** the sign-in (a cookie) and the settings of sound and picture. Saves from before the accounts are cleared at the first start and not taken over.
- **Gone:** transfer code, save file, import and its undo. Codes and files made earlier can no longer be read in.
- **No line at the start:** the title page says so and offers another try. **No line in the middle:** the player goes on, a notice says after 3 seconds that nothing is saved, the browser asks before the page closes, and everything goes up when the line is back.
- **A new code in the middle of a game:** the notice asks for the code; the same player loses nothing.
- **Two windows of one browser at the same time:** see [The server decides](#the-server-decides).

### One device at a time

User: "ถ้า login เล่นเครื่องแรก และอีกเครื่อง login ซ้อน ให้เครื่องแรกมีแจ้งเตือนมีการ login ซ้อนและกลับไปหน้า login ใหม่".

| | | |
|---|---|---|
| ![The notice on a computer, something was not saved](taken-computer.webp) | ![On a phone](taken-phone.webp) | ![Back at the sign-in](back-phone.webp) |

The device that signs in plays. The other one hears it within 15 seconds, or at its next save, leaves the game at once (also a fight) and asks for the code again; with the code the place moves back. What was not saved there yet is dropped, and the notice says so. A phone that was closed meanwhile goes straight to the sign-in. A new code from the admin, or being blocked, is not a double sign-in and says something else.

### Checks

1,713 Karma tests, 16 backend tests (the ones without a clock also on Cloudflare's runtime), production build (939.2 kB initial, 12 kB less). Real browser against a local Cloudflare: an old device save is cleared at the first invite; a change and the page closed at once, and a won fight closed on its result screen, were both there at the next start; no line, retry, two windows and the choice, a phone signing in during a fight on the computer and back again, the same with something unsaved, a start without a line, a new code, sign out; 14 pages signed in, no errors. Not tried on a real phone.

## How it is built

- Backend: [server/README.md](../../../server/README.md), with the steps for Cloudflare and for a VPS.
- Game: `core/services/cloud.service.ts` (who plays, carrying up what they do), `core/services/save.service.ts` (the state and what is still on its way), `core/actions` (everything that can change a save, for both sides), `shared/cloud-wait.component.ts`, `pages/title/login-panel.component.ts`, `pages/admin`.

## Checks of the first version

- Backend tests (15) in memory; the ones that do not need a clock also against Cloudflare's own runtime with a local D1, against the Node server, and against the Node server behind the Worker.
- D1 export → file → Node server: same code, same save.
- Real browser, computer and phone size: no invite, wrong key, wrong code, sign in, name the island, second device by link, both offline and changed, both choices, settings, new code ends both sessions. No page errors.
- Both typechecks of the game, the one of the backend, 1,700 Karma tests, production build (950.5 kB initial, 8 kB more), `wrangler deploy --dry-run` (16 kB Worker, 5,860 files).

Deployed on 2 January 2027; the admin page opens on the real site. Not tried on a real phone.
