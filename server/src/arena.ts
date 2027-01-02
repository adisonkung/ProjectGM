import { type Db, one, type Statement } from './db.ts';
import { Fail } from './fail.ts';
import { ARENA_ORDER } from './standing.ts';
import type { ArenaOrder } from './wire.ts';
import { amount, flag, nothing, type Read, shape, text } from '../../src/app/core/actions/action';
import { ARENA_FLOOR, ARENA_FOES, ARENA_GOLD, ARENA_STAGE, ARENA_START, ARENA_TICKETS, ARENA_TIERS } from '../../src/app/core/data/arena';
import type { ArenaBout, ArenaFight, ArenaFoe, ArenaHero, ArenaSpoils, ArenaView } from '../../src/app/core/models/arena';
import type { MailDef } from '../../src/app/core/models/mail';
import type { UnitSpec } from '../../src/app/core/models/unit';
import { guardId, lineUp, readGuard, stakes, teamPower } from '../../src/app/core/rules/arena';
import { dayKey, nextWeek } from '../../src/app/core/rules/clock';
import { quickestFall } from '../../src/app/core/rules/fight-time';

/**
 * The arena: a player attacks, the team of the other one defends itself. The fight runs on the page of the attacker. A fight counts as lost
 * from its beginning and is turned into a win at its end, so nobody gets out of a defeat by closing the page.
 */
const WEEK = 7 * 86_400_000, LOG = 20, LOG_KEPT = 30 * 86_400_000, REVENGE = 3 * 86_400_000, LEFT = 3 * 60_000;
/** the fastest speed button of a fight */
const SPEED = 4;
/** from how many neighbours on the list the opponents are drawn */
const NEAR = 12;

interface Row { points: number; best: number; fought: number; wins: number; losses: number; day: string; used: number; foes: string; team: string; power: number }
interface Chosen { id: string; beaten: boolean }
interface FightRow { id: string; attacker: string; defender: string | null; guard: string; at: number; least: number; state: 'open' | 'won' | 'lost'; gain: number; loss: number; foe_gain: number; foe_loss: number; mine: string; mine_power: number; theirs: string; theirs_power: number; revenged: number }

/** the team that stands there while the player is away: written when it changed (api.ts) */
export const present = (db: Db, player: string, team: readonly UnitSpec[]): Promise<number> =>
  db.run('INSERT INTO arena (player_id, points, best, team, power) VALUES (?, ?, ?, ?, ?) ON CONFLICT (player_id) DO UPDATE SET team = excluded.team, power = excluded.power', player, ARENA_START, ARENA_START, JSON.stringify(team), teamPower(team));

const mine = async (db: Db, player: string): Promise<Row> => {
  const r = await one<Row & { cleared: number }>(db, 'SELECT a.points, a.best, a.fought, a.wins, a.losses, a.day, a.used, a.foes, a.team, a.power, COALESCE(t.cleared, 0) AS cleared FROM arena a LEFT JOIN standings t ON t.player_id = a.player_id WHERE a.player_id = ?', player);
  if (!r || r.cleared < ARENA_FLOOR) throw new Fail(403, 'not-allowed');
  return r;
};
const ticketsLeft = (r: Row, now: number): number => ARENA_TICKETS - (r.day === dayKey(now) ? r.used : 0);

// ---------------------------------------------------------------- opponents
interface Other { id: string; name: string; look: string; guild: string; points: number; power: number; team: string }
const OTHERS = `SELECT a.player_id AS id, t.name, t.look, COALESCE(g.name, '') AS guild, a.points, a.power, a.team FROM arena a JOIN players p ON p.id = a.player_id JOIN standings t ON t.player_id = a.player_id
  LEFT JOIN guild_members m ON m.player_id = a.player_id LEFT JOIN guilds g ON g.id = m.guild_id WHERE p.disabled = 0 AND a.power > 0 AND t.name <> '' AND t.cleared >= ${ARENA_FLOOR}`;
const random = (n: number): number => crypto.getRandomValues(new Uint32Array(1))[0] % n;

/** Players near in points first, in another mix every time; keepers of the arena take the seats that stay free, some a little weaker and some stronger. */
async function draw(db: Db, player: string, points: number): Promise<Chosen[]> {
  const near = (await db.all<{ id: string }>(`SELECT id FROM (${OTHERS}) WHERE id <> ? ORDER BY ABS(points - ?), id LIMIT ?`, player, points, NEAR)).map(r => r.id), ids: string[] = [];
  while (near.length && ids.length < ARENA_FOES) ids.push(near.splice(random(near.length), 1)[0]);
  const seeds = new Set<number>();
  for (let i = ids.length; i < ARENA_FOES; i++) {
    let seed = random(900_000);
    while ([...seeds].some(s => s % 12 === seed % 12)) seed++;   // not the same name twice
    seeds.add(seed);
    ids.push(guardId(seed, Math.max(0, points + [-90, -40, 10, 60, 110][i] + random(21) - 10)));
  }
  const foes = ids.map(id => ({ id, beaten: false }));
  await db.run('UPDATE arena SET foes = ? WHERE player_id = ?', JSON.stringify(foes), player);
  return foes;
}

interface Opponent { foe: Omit<ArenaFoe, 'gain' | 'loss' | 'beaten'>; rivals: UnitSpec[] }
function keeper(id: string): Opponent | null {
  const g = readGuard(id);
  return g && { foe: { id, guard: true, name: g.name, look: g.look, guild: '', points: g.points, power: teamPower(g.team), team: lineUp(g.team) }, rivals: g.team };
}
const person = ({ team, ...o }: Other): Opponent => { const rivals = JSON.parse(team) as UnitSpec[]; return { foe: { ...o, guard: false, team: lineUp(rivals) }, rivals }; };

async function opponents(db: Db, ids: readonly string[]): Promise<Map<string, Opponent>> {
  const people = ids.filter(id => !id.startsWith('guard-')), out = new Map<string, Opponent>();
  if (people.length) for (const o of await db.all<Other>(`${OTHERS} AND a.player_id IN (${people.map(() => '?').join(', ')})`, ...people)) out.set(o.id, person(o));
  for (const id of ids) { const g = keeper(id); if (g) out.set(id, g); }
  return out;
}

// ---------------------------------------------------------------- what the page shows
export async function arena(db: Db, player: string, now: number): Promise<ArenaView> {
  const me = await mine(db, player);
  let list = JSON.parse(me.foes) as Chosen[], known = await opponents(db, list.map(f => f.id));
  if (!list.some(f => !f.beaten && known.has(f.id))) { list = await draw(db, player, me.points); known = await opponents(db, list.map(f => f.id)); }
  const [stand, log] = await Promise.all([
    me.fought ? one<{ place: number; players: number }>(db, `SELECT place, players FROM (SELECT a.player_id, ROW_NUMBER() OVER (ORDER BY ${ARENA_ORDER}, t.player_id) AS place, COUNT(*) OVER () AS players
      FROM arena a JOIN standings t ON t.player_id = a.player_id JOIN players p ON p.id = a.player_id WHERE p.disabled = 0 AND t.name <> '' AND a.fought > 0) WHERE player_id = ?`, player) : null,
    db.all<FightRow & { name: string | null; look: string | null }>(`SELECT f.*, t.name, t.look FROM arena_fights f LEFT JOIN standings t ON t.player_id = CASE WHEN f.attacker = ? THEN f.defender ELSE f.attacker END
      WHERE (f.attacker = ? AND (f.state <> 'open' OR f.at < ?)) OR (f.defender = ? AND f.state <> 'open') ORDER BY f.at DESC, f.id LIMIT ?`, player, player, now - LEFT, player, LOG),
    db.run('UPDATE arena SET seen_at = ? WHERE player_id = ?', now, player),
  ]);
  return {
    points: me.points, best: me.best, place: stand?.place ?? 0, players: stand?.players ?? 0, wins: me.wins, losses: me.losses, left: ticketsLeft(me, now),
    foes: list.flatMap(f => { const o = known.get(f.id); if (!o) return []; const s = stakes(me.points, o.foe.points); return [{ ...o.foe, gain: s.gain, loss: s.loss, beaten: f.beaten }]; }),
    log: log.map((f): ArenaFight => {
      const attacked = f.attacker === player, won = attacked === (f.state === 'won'), g = f.guard ? readGuard(f.guard) : null;
      return { id: f.id, attacked, won, left: f.state === 'open', guard: !!g, name: g?.name ?? f.name ?? '', look: g?.look ?? f.look ?? '', at: f.at,
        power: attacked ? f.theirs_power : f.mine_power, team: JSON.parse(attacked ? f.theirs : f.mine) as ArenaHero[],
        points: attacked ? (won ? f.gain : -f.loss) : won ? f.foe_gain : -f.foe_loss, revenge: !attacked && !won && !f.revenged && now - f.at < REVENGE };
    }),
  };
}
/** attacks on this player they have not looked at. For the sign on every page (`Me.arena`) */
export const ATTACKS = `(SELECT COUNT(*) FROM arena_fights f JOIN arena a ON a.player_id = f.defender WHERE f.defender = ? AND f.ended_at > a.seen_at)`;

// ---------------------------------------------------------------- what players do
const id = text(80), READ: { [K in ArenaOrder['do']]: Read<object> } = { draw: nothing, look: shape({ foe: id }), begin: shape({ foe: id }), end: shape({ fight: id, win: flag, time: amount }) };
export function readOrder(raw: unknown): ArenaOrder {
  const name = (raw as { do?: unknown }).do;
  if (typeof name !== 'string' || !Object.hasOwn(READ, name)) throw new Fail(400, 'bad-request');
  try { return { do: name, ...READ[name as ArenaOrder['do']](raw) } as ArenaOrder; } catch { throw new Fail(400, 'bad-request'); }
}

export async function redraw(db: Db, player: string, now: number): Promise<ArenaView> {
  await draw(db, player, (await mine(db, player)).points);
  return arena(db, player, now);
}

/** only who is on the list, or who won against this player lately (`revenge-<fight>`) */
async function chosen(db: Db, player: string, me: Row, foe: string, now: number): Promise<Opponent & { revenge: string | null }> {
  const revenge = /^revenge-(.+)$/.exec(foe)?.[1] ?? null;
  let who = foe;
  if (revenge) {
    const f = await one<{ attacker: string }>(db, "SELECT attacker FROM arena_fights WHERE id = ? AND defender = ? AND state = 'won' AND revenged = 0 AND at > ?", revenge, player, now - REVENGE);
    if (!f) throw new Fail(404, 'gone');
    who = f.attacker;
  } else if (!(JSON.parse(me.foes) as Chosen[]).some(f => f.id === foe && !f.beaten)) throw new Fail(404, 'gone');
  const o = (await opponents(db, [who])).get(who);
  if (!o) throw new Fail(404, 'gone');
  return { ...o, revenge };
}

const bout = (o: Opponent, points: number, fight = ''): ArenaBout => { const { name, look, guard, points: theirs, power } = o.foe, s = stakes(points, theirs); return { id: fight, foe: { name, look, guard, points: theirs, power }, rivals: o.rivals, gain: s.gain, loss: s.loss }; };

/** the other team before the fight: costs nothing */
export async function scout(db: Db, player: string, foe: string, now: number): Promise<ArenaBout> {
  const me = await mine(db, player);
  return bout(await chosen(db, player, me, foe, now), me.points);
}

/** `team` = who goes: the line-up of the attacker as it is now */
export async function begin(db: Db, player: string, foe: string, team: readonly UnitSpec[], now: number): Promise<ArenaBout> {
  const me = await mine(db, player), o = await chosen(db, player, me, foe, now), fight = crypto.randomUUID(), today = dayKey(now);
  if (!team.length) throw new Fail(409, 'not-allowed');
  const s = stakes(me.points, o.foe.points), loss = Math.min(s.loss, me.points), atk = team.reduce((sum, u) => sum + u.stats.atk, 0), hp = o.rivals.reduce((sum, u) => sum + u.stats.hp, 0) * ARENA_STAGE.special!.duel!.hp;
  const may = 'FROM arena WHERE player_id = ? AND (day <> ? OR used < ?)', still = [player, today, ARENA_TICKETS];
  await db.batch([
    { sql: `INSERT INTO arena_fights (id, attacker, defender, guard, at, least, state, gain, loss, foe_gain, foe_loss, mine, mine_power, theirs, theirs_power) SELECT ?, player_id, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?, ?, ?, ? ${may}`,
      args: [fight, o.foe.guard ? null : o.foe.id, o.foe.guard ? o.foe.id : '', now, quickestFall(hp, atk), s.gain, loss, s.foeGain, s.foeLoss, JSON.stringify(lineUp(team)), teamPower(team), JSON.stringify(o.foe.team), o.foe.power, ...still] },
    { sql: `UPDATE arena SET used = CASE WHEN day = ? THEN used + 1 ELSE 1 END, day = ?, fought = fought + 1, points = points - ?, losses = losses + 1 WHERE player_id = ? AND (day <> ? OR used < ?)`, args: [today, today, loss, ...still] },
    { sql: 'DELETE FROM arena_fights WHERE at < ?', args: [now - LOG_KEPT] },
  ]);
  if (!(await one(db, 'SELECT 1 AS yes FROM arena_fights WHERE id = ?', fight))) throw new Fail(409, 'too-many');
  if (o.revenge) await db.run('UPDATE arena_fights SET revenged = 1 WHERE id = ?', o.revenge);
  return bout(o, me.points, fight);
}

/** Once for every fight: who asks again hears the same. `pay` puts the gold into the save of the attacker */
export async function end(db: Db, player: string, o: ArenaOrder & { do: 'end' }, now: number, pay: (gold: number, won: boolean) => Promise<void>): Promise<ArenaSpoils> {
  const f = await one<FightRow>(db, 'SELECT * FROM arena_fights WHERE id = ? AND attacker = ?', o.fight, player);
  if (!f) throw new Fail(404, 'gone');
  if (f.state === 'open') {
    if (o.win && (o.time < f.least || o.time > ((now - f.at) / 1000) * SPEED + 1)) throw new Fail(409, 'not-allowed');
    if (await db.run("UPDATE arena_fights SET state = ?, ended_at = ? WHERE id = ? AND state = 'open'", o.win ? 'won' : 'lost', now, f.id)) {
      const foes = JSON.stringify((JSON.parse((await mine(db, player)).foes) as Chosen[]).map(x => (x.id === (f.defender ?? f.guard) ? { ...x, beaten: true } : x)));
      await db.batch(o.win ? [
        { sql: 'UPDATE arena SET points = points + ?, best = MAX(best, points + ?), wins = wins + 1, losses = MAX(0, losses - 1), foes = ? WHERE player_id = ?', args: [f.loss + f.gain, f.loss + f.gain, foes, player] },
        { sql: 'UPDATE arena SET points = MAX(0, points - ?), losses = losses + 1 WHERE player_id = ?', args: [f.foe_loss, f.defender] },
      ] : [{ sql: 'UPDATE arena SET points = points + ?, best = MAX(best, points + ?), wins = wins + 1 WHERE player_id = ?', args: [f.foe_gain, f.foe_gain, f.defender] }]);
      await pay(o.win ? ARENA_GOLD.won : ARENA_GOLD.lost, o.win);
      f.state = o.win ? 'won' : 'lost';
    } else f.state = (await one<FightRow>(db, 'SELECT state FROM arena_fights WHERE id = ?', f.id))!.state;
  }
  const won = f.state === 'won';
  return { won, points: won ? f.gain : -f.loss, after: (await mine(db, player)).points, gold: won ? ARENA_GOLD.won : ARENA_GOLD.lost };
}

// ---------------------------------------------------------------- the end of a week
/** the beginning of this week: the number that stands in `marks` once the week before is settled */
export const weekOf = (now: number): number => nextWeek(now) - WEEK;

/** Everybody who fought gets the reward of their rank as a letter, and all points go half way back. One transaction that does nothing the second time. */
export async function settle(db: Db, now: number): Promise<void> {
  const week = weekOf(now), due = "(SELECT n FROM marks WHERE key = 'arena') < ?";
  const letter = (t: (typeof ARENA_TIERS)[number]): string => JSON.stringify({ kind: 'event', from: 'ลานประลอง', title: `รางวัลประจำสัปดาห์ ระดับ${t.name}`, body: ['', 'แต้มของทุกคนเริ่มสัปดาห์ใหม่ใกล้จุดเริ่มต้นขึ้นครึ่งทาง แล้วพบกันที่ลานประลอง'], rewards: t.reward } satisfies Omit<MailDef, 'id' | 'sentAt'>);
  await db.batch([
    ...ARENA_TIERS.map((t, i): Statement => ({ sql: `INSERT OR IGNORE INTO post (id, kind, player_id, sent_at, ends_at, body) SELECT 'arena-' || ? || '-' || player_id, 'note', player_id, ?, ?, json_set(?, '$.body[0]', 'สัปดาห์นี้จบที่ ' || points || ' แต้ม อันดับ ' || place || ' ของลานประลอง')
      FROM (SELECT player_id, points, RANK() OVER (ORDER BY points DESC) AS place FROM arena WHERE fought > 0) WHERE points >= ? AND points < ? AND ${due}`, args: [week, now, now + 2 * WEEK, letter(t), t.from, ARENA_TIERS[i + 1]?.from ?? 1e9, week] })),
    { sql: `UPDATE marks SET n = n + 1 WHERE key = 'post' AND ${due}`, args: [week] },
    { sql: `UPDATE arena SET points = ${ARENA_START} + (points - ${ARENA_START}) / 2, fought = 0, wins = 0, losses = 0, foes = '[]' WHERE ${due}`, args: [week] },
    { sql: "UPDATE marks SET n = ? WHERE key = 'arena' AND n < ?", args: [week, week] },
  ]);
}
