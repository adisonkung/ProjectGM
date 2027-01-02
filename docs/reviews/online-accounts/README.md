# Accounts and saves on a server

2 January 2027, branch `wip/claude-login-cloud-save` from `origin/master` at `38d2bb26`.

User: "เริ่มทำล็อกอินและเซฟเลย เผื่อย้าย VPS ไว้ด้วย", after choosing invite codes, one per person, and Cloudflare's free plan for a test with 5 to 10 people.

| | |
|---|---|
| ![Title page asking for a code](login-computer.webp) | ![The same on a phone](login-phone.webp) |
| ![Two saves that both went on](two-saves.webp) | ![Settings on a phone](settings-phone.webp) |

![Admin page](admin.webp)

## What a player sees

- **First visit:** the title page asks for the invite code. A link (`/#invite=…`) fills it in. The save that is already on the device goes up.
- **Another device:** same code, the save is there.
- **While playing:** the save goes up 4 seconds after a change, at the latest every 20 seconds. Standing still sends nothing.
- **No line:** whoever signed in here before plays on. The save stays on the device and goes up by itself.
- **Two devices went on from the same save:** a window shows both, the player picks one, the other stays as "เซฟก่อนหน้า" in the settings.
- **Settings > บัญชี:** name, time of the last save, save now, sign out (only when everything is up).

Nothing of this shows until there is a database and a first invite. Merging and deploying alone changes nothing for players.

## How it is built

- Backend: [server/README.md](../../../server/README.md), with the steps for Cloudflare and for a VPS.
- Game: `core/services/cloud.service.ts` (who plays, when the save goes up, what happens when two saves meet), `pages/title/login-panel.component.ts`, `shared/cloud-clash.component.ts`, `pages/admin`.

## Checks

- Backend tests (15) in memory; the ones that do not need a clock also against Cloudflare's own runtime with a local D1, against the Node server, and against the Node server behind the Worker.
- D1 export → file → Node server: same code, same save.
- Real browser, computer and phone size: no invite, wrong key, wrong code, sign in, name the island, second device by link, both offline and changed, both choices, settings, new code ends both sessions. No page errors.
- Both typechecks of the game, the one of the backend, 1,700 Karma tests, production build (950.5 kB initial, 8 kB more), `wrangler deploy --dry-run` (16 kB Worker, 5,860 files).

Not done: run on the real Cloudflare account (the database does not exist yet), tried on a real phone. The server does not check yet whether a save was earned.
