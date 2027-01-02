# Backend of Eldervane

Who is playing, their save, and everything that happens to it. One program, two front doors: Cloudflare (`src/worker.ts`) and a machine of our own (`src/node.ts`). No packages; the rules come from the game itself (`src/app/core/actions`), so they exist once. Wrangler bundles them by itself, `npm run server:build` does it for a machine.

| File | What it does |
|---|---|
| `src/api.ts` | everything under `/api`: a Request comes in, a Response goes out. Knows nothing about where it runs |
| `src/wire.ts` | what travels between the game and the backend (types, imported by both) |
| `src/post.ts` | letters and notices: what the admin writes, and who may read it |
| `src/guild.ts` | guilds: members, requests, roles, the board |
| `src/standing.ts` | what others see of a player, and the ranking made of it |
| `src/arena.ts` | the arena: opponents, fights, points, the end of the week |
| `src/chat.ts` | the chat: rooms for everybody, for the guild and for finding one, two players alone, blocking, and what the admin does there |
| `src/db.ts` | the database as plain SQLite statements, and its shape step by step |
| `src/db-d1.ts`, `src/db-file.ts` | Cloudflare D1, a SQLite file |
| `src/codes.ts` | invite codes, sessions, fingerprints |
| `src/google.ts` | is a note of Google real, for this game and for this browser |
| `src/import.ts` | makes a database file out of a D1 export |

## Rules

- Nothing in `api.ts` may use Cloudflare or Node directly. What a place gives (database, admin key, Google client ID, address of the asker) comes in through `Env`.
- Plain SQLite only. A change of the tables is a **new step** at the end of `STEPS` in `db.ts`, never an edit of an old one. The backend brings the database up to date by itself at its first request.
- Codes and session tokens are stored as fingerprints only. Secrets never go into the repository, `wrangler.jsonc` or a chat.
- Google: the browser goes to Google and brings back a signed note. The first time it needs the invite code, which ties the account to the player (`players.google_hash`, a fingerprint of the account number; no name, no address, no picture is kept). Afterwards the note alone opens the game, and the code alone still does. A new code from the admin unties the account.
- One device at a time: a sign-in ends the other sessions of that player. They stay for 30 days marked with who took the place, so that `/api/me` can tell the other device why (`taken`).
- **Nobody hands in a save.** A page sends what the player did (`POST /api/act {tag, list: [{do, args}]}`), the answer holds what came of it and the save. The clock and the dice are the ones of this side; an argument is read by its action and refused when it is not what it should be.
- Every sending has a name (`tag`). The same one again is answered from `saves.answers`, never done twice, so a page may repeat it until it hears something. Two windows at the same moment: the second starts again on the save of the first (`rev`).
- An order that cannot be done changes nothing and does not hold up the others. `done: false` = unknown or unreadable.
- **How a fight went is not known here**, only which one began, when, and who was sent. `core/rules/fight-time.ts` refuses wins nobody could have; a patient cheater can still report believable ones. Fighting them again would need a machine of our own.
- The switches for testing (`core/data/dev-flags.ts`) count here too.
- **Who is in which guild stands in `guild_members` only.** The guild in a save is laid over it whenever the save is read, its coins belong to one membership. Whoever is changed by somebody else gets a new `rev`, so their open page fetches the save again.
- **Lists of players read `standings`**, never the saves: a save can be 150 kB. Every player has one short row there, written when something in it changed.
- A letter or a notice, and everything that takes one back, ends with `TOLD` (`post.ts`): the number in `/api/me` by which open pages know that there is something new to read.
- **The team of a player in the arena** (`arena.team`) is written after an action that changed it, so an opponent is one short row, not a save. A fight is a loss from `begin` on, `end` turns it into a win once. Gold goes through `give()` in `api.ts`, the only way this side changes a save by itself.
- The week of the arena ends at the first request after Monday 00:00 in Thailand (`marks`, key `arena`), nothing has to run at night.
- The chat keeps the last 500 lines of a room. A deleted line stays in the table (`gone`) until then, so that open pages hear of it. What two players say alone is in the same table; `/admin` shows such a line only when one of them reported it, but whoever can open the database can read all of it.
- Texts of players (island, guild, board, chat) are shown as text only. What the admin calls a player never leaves `/api/admin`.

## Run and test

```bash
npm run server:test
```

```bash
ADMIN_KEY=at-least-12-characters npm run server
```

Then build the game and let any web server hand `/api` to port 8787, or use Cloudflare's own runtime with a local database once `wrangler.jsonc` names one:

```bash
npx wrangler dev
```

`API=http://127.0.0.1:8787 ADMIN_KEY=… npm run server:test` asks a running backend the same questions (an empty one: the tests leave players behind).

## Switch it on at Cloudflare

Until step 1 and 3 are done the game plays from the device alone: `/api/me` answers `online: false` without a database and without a first invite.

1. Dashboard > Storage & databases > D1 > Create database, name `eldervane`. Its id (no secret) stands in `wrangler.jsonc` under `d1_databases`. **Done on 2 January 2027**, the game uses it from the next deployment of `master` on. Previews of other branches have no database (`previews` is empty) and can never touch the real saves.
2. After the first deployment that contains this backend: Dashboard > Workers & Pages > eldervane > Settings > **Runtime variables and secrets**, Production: a **Secret** (not "Text", a deployment would remove that) named `ADMIN_KEY`, at least 12 characters, then Deploy. The section of the same name under **Build** has only a Save button and never reaches the Worker. Before that deployment the Worker holds files only and the dashboard may refuse secrets. **Done on 2 January 2027.**
3. Open `/admin` of the game, type the key, make one invite per person and send the link. From the first invite on the title page asks for a code.

### Sign in with Google

`GOOGLE_CLIENT_ID` in `wrangler.jsonc` switches it on; empty, the game only asks for the invite code. The ID is no secret, there is no second key to keep.

1. <https://console.cloud.google.com>, any Google account. At the top: choose a project > **New project**, name `Eldervane`.
2. Menu or search field: **Google Auth Platform** > **Get started**. App name `Eldervane`, support email, Audience **External**, contact email, agree, Create.
3. **Clients** > **Create client** > Application type **Web application**. Under **Authorized redirect URIs** (not "JavaScript origins") > Add URI: the address of the game with one slash at the end, `https://…/`, exactly as the browser shows it on the title page. One line for every address the game is opened at. Create, copy the **Client ID** (`….apps.googleusercontent.com`). The client secret is not used.
4. **Audience** > **Publish app**. Otherwise only the accounts listed there as test users get in. The game asks for the basic email scope only, nothing Google calls sensitive. The name of the game shows on their page after their brand verification; until then it is the address.
5. Put the ID into `wrangler.jsonc` and deploy.

"Error 400: redirect_uri_mismatch" at Google = the address in step 3 is not the one the game is opened at, letter by letter. In the browser inside LINE or Facebook Google refuses everybody: the game offers to open outside, and invite links leave LINE by themselves (`openExternalBrowser=1`).

Free plan: 100,000 requests and 100,000 written rows a day, 500 MB. A player who plays sends something 1.5 seconds after a change, at the latest every 6 seconds during a long one, and at once for what they wait for: usually a few a minute. Standing still only asks every 15 seconds whether the place is still theirs. One request needs 0.1 to 2 ms of the 10 ms of processor time the free plan allows.

## Move to a VPS

Rehearsed on 2 January 2027 with a D1 export: same codes, same saves, devices stay signed in.

1. Node 22.18 or newer on the machine, and the two files of `npm run server:build` (`dist/server/node.mjs`, `dist/server/import.mjs`). Nothing else is needed there.
2. Take the data along, at a quiet hour (what is played between the export and step 4 stays behind):

```bash
npx wrangler d1 export eldervane --remote --output eldervane.sql
```

```bash
node import.mjs eldervane.sql /var/lib/eldervane/eldervane.db
```

3. Start it, behind a web server with https:

```bash
DB_FILE=/var/lib/eldervane/eldervane.db ADMIN_KEY=… GOOGLE_CLIENT_ID=… TRUST_PROXY=1 node node.mjs
```

4. Give the Worker the variable `BACKEND_URL=https://api.example.com`. The game files stay at Cloudflare, `/api` goes to the VPS, and no player has to do anything. (`TRUST_PROXY` believes the `x-real-ip` it is given: let only Cloudflare reach the machine.)

On our own machine we also make the backups: `sqlite3 eldervane.db "VACUUM INTO 'backup.db'"` once a day, copied somewhere else.
