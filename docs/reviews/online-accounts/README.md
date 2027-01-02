# Accounts and saves on a server

2 January 2027, branch `wip/claude-login-cloud-save` from `origin/master` at `38d2bb26`.

User: "เริ่มทำล็อกอินและเซฟเลย เผื่อย้าย VPS ไว้ด้วย", after choosing invite codes, one per person, and Cloudflare's free plan for a test with 5 to 10 people.

| | |
|---|---|
| ![Title page asking for a code](login-computer.webp) | ![The same on a phone](login-phone.webp) |
| ![Two windows at the same time](two-saves.webp) | ![Settings on a phone](settings-phone.webp) |

![Admin page](admin.webp)

## What a player sees

- **First visit:** the title page asks for the invite code. A link (`/#invite=…`) fills it in.
- **Another device:** same code, the save is there.
- **Settings > บัญชี:** name, time of the last save, save now, sign out (only when everything is up).

Nothing of this shows until there is a database and a first invite.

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

**Signing out.** User: "เพิ่มออกจากระบบในตั้งค่าในเกมด้วย". The button was only in the account category. Now it also stands at the top right of the settings page, whatever category is open, and asks once before it signs out.

![Sign out on the settings page, computer and phone](settings-sign-out.webp)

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
- **Two windows of one browser at the same time:** a window shows both saves. The other one is gone after the choice, so the button asks twice.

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
- Game: `core/services/cloud.service.ts` (who plays, when the save goes up, what happens when two saves meet), `pages/title/login-panel.component.ts`, `shared/cloud-clash.component.ts`, `pages/admin`.

## Checks of the first version

- Backend tests (15) in memory; the ones that do not need a clock also against Cloudflare's own runtime with a local D1, against the Node server, and against the Node server behind the Worker.
- D1 export → file → Node server: same code, same save.
- Real browser, computer and phone size: no invite, wrong key, wrong code, sign in, name the island, second device by link, both offline and changed, both choices, settings, new code ends both sessions. No page errors.
- Both typechecks of the game, the one of the backend, 1,700 Karma tests, production build (950.5 kB initial, 8 kB more), `wrangler deploy --dry-run` (16 kB Worker, 5,860 files).

Deployed on 2 January 2027; the admin page opens on the real site. Not tried on a real phone. The server does not check yet whether a save was earned.
