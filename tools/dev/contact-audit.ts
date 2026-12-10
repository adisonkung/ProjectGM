/**
 * Contact audit — how far apart are melee attackers and their targets when the swing starts, and how often do bodies
 * pile onto each other? Real battles of the shipped starter team (same set-up as motion-audit).
 *   GAP X / Y   centre-to-centre distance (cells) between a melee attacker and its target at the attack / skill start
 *   OVERLAP     share of combat unit-ticks a living body stands closer than 0.45 cell to another one
 *   STACK       most bodies within 0.45 cell of each other at once
 *   --pairs     which heroes share a cell most
 *   --wait      seconds a melee unit stood ready with its target in (logical) reach but did not act
 *   --results   result and time of every battle (a quick balance check of one floor)
 * npm run contact-audit -- [floors=1,3,5,8] [seeds=5] [--pairs] [--wait] [--results]
 */
import { BattleEngine, BattleUnit } from '../../src/app/battle/engine/battle-engine';
import { isMeleeRange } from '../../src/app/battle/engine/melee-contact';
import { ENEMIES } from '../../src/app/core/data/enemies';
import { FLOOR_BANDS, POWER_PROFILES } from '../../src/app/core/data/progression';
import { STAGES } from '../../src/app/core/data/stages';
import { newGameState } from '../../src/app/core/data/starter';
import { applyProfile } from '../../src/app/core/rules/progression';
import { autoPlace, teamToUnits } from '../../src/app/core/rules/team';

declare const process: { argv: string[] };
const args = process.argv.slice(2).filter(a => !a.startsWith('--'));
const flag = (f: string) => process.argv.includes(`--${f}`);
const floors = (args[0] ?? '1,3,5,8').split(',').map(Number);
const seeds = Number(args[1] ?? 5);
const DT = 0.05;
const CLOSE = 0.45;

const gaps: Record<string, number[]> = { 'hero attack': [], 'hero skill': [], 'monster attack': [], 'monster skill': [] };
const dys: number[] = [];
const pairs: Record<string, number> = {};
const idle: Record<string, number> = {};
const results: string[] = [];
let ticks = 0, closeTicks = 0, maxStack = 0, sameSideClose = 0, foeClose = 0, sameCell = 0, heroTicks = 0, heroCell = 0;
const cellOf = (u: BattleUnit) => `${u.pos.c},${u.pos.r}`;

const state = newGameState();
for (const floor of floors) {
  const stage = STAGES[floor - 1];
  const band = FLOOR_BANDS[floor];
  const profile = POWER_PROFILES[band?.simProfile ?? 'A'];
  const heroes = state.team.map(s => state.heroes.find(h => h.uid === s.uid)!).map(h => applyProfile(h, profile, band?.simLevel ?? profile.level));
  const allies = teamToUnits(autoPlace(heroes), heroes);
  for (let seed = 1; seed <= seeds; seed++) {
    const e = new BattleEngine({ allies, stage, enemyTemplates: ENEMIES, seed, autoUlt: true });
    while (!e.result && e.time < 300) {
      e.step(DT);
      const evs = e.drainEvents();
      const units = e.units as BattleUnit[];
      const byId = new Map(units.map(u => [u.id, u]));
      const acted = new Set<number>();
      for (const ev of evs) {
        if (ev.type !== 'attack' && ev.type !== 'cast') continue;
        acted.add(ev.src);
        const dst = (ev as { dst?: number }).dst;
        const a = byId.get(ev.src), t = dst != null ? byId.get(dst) : undefined;
        if (!a || !t || a === t || a.side === t.side || !isMeleeRange(a.range)) continue;
        if (a.footprint || t.footprint) continue;
        const gx = Math.abs(a.x - t.x), gy = Math.abs(a.y - t.y);
        if (gx > 1.6) continue; // a dash / blink skill starts from afar
        const side = a.monster || a.side !== 'ally' ? 'monster' : 'hero';
        gaps[`${side} ${ev.type === 'attack' ? 'attack' : 'skill'}`].push(gx);
        if (ev.type === 'attack') dys.push(gy);
      }
      if (e.phase !== 'COMBAT') continue;
      const live = units.filter(u => u.alive && u.visible && !u.footprint);
      for (const u of live) {
        ticks++;
        const near = live.filter(o => o !== u && Math.hypot(o.x - u.x, o.y - u.y) < CLOSE);
        if (near.length) closeTicks++;
        if (near.some(o => o.side === u.side)) sameSideClose++;
        if (near.some(o => o.side !== u.side)) foeClose++;
        if (near.some(o => cellOf(o) === cellOf(u))) sameCell++;
        maxStack = Math.max(maxStack, near.length + 1);
        if (u.side === 'ally') {
          heroTicks++;
          const mate = live.find(o => o !== u && o.side === u.side && cellOf(o) === cellOf(u));
          if (mate) {
            heroCell++;
            const k = [u.heroId, mate.heroId].sort().join('+');
            pairs[k] = (pairs[k] ?? 0) + 1;
          }
        }
        // ready, target in logical reach, no action this tick
        if (!flag('wait') || !isMeleeRange(u.range)) continue;
        const t = byId.get(u.targetId ?? -1);
        if (!t?.alive || Math.max(Math.abs(t.pos.c - u.pos.c), Math.abs(t.pos.r - u.pos.r)) > u.range) continue;
        const ready = u.heroId ? u.atkCd <= 0 && u.castLock <= 0 && !u.casting
          : u.monster?.state !== 'ATTACKING' && (u.monster?.attackCooldownRemaining ?? 1) <= 0;
        const side = u.heroId ? 'hero' : 'monster';
        if (ready && !acted.has(u.id)) idle[side] = (idle[side] ?? 0) + DT;
      }
    }
    results.push(`F${floor}:${e.result ?? 'timeout'}@${e.time.toFixed(0)}`);
  }
}
const q = (v: number[], p: number) => (v.length ? [...v].sort((a, b) => a - b)[Math.min(v.length - 1, Math.floor(p * v.length))] : NaN);
const pct = (n: number, d: number) => `${(100 * n / Math.max(1, d)).toFixed(1)} %`;
for (const [k, v] of Object.entries(gaps)) {
  if (!v.length) continue;
  const hist = [0.5, 0.7, 0.85, 1.0, 1.2, 9].map((hi, i, a) => `${i ? a[i - 1] : 0}–${hi === 9 ? '∞' : hi}:${v.filter(x => x >= (i ? a[i - 1] : 0) && x < hi).length}`);
  console.log(`${k.padEnd(15)} n ${String(v.length).padStart(4)} | gap x median ${q(v, 0.5).toFixed(2)} p10 ${q(v, 0.1).toFixed(2)} p90 ${q(v, 0.9).toFixed(2)} | ${hist.join(' ')}`);
}
console.log(`melee attack gap y median ${q(dys, 0.5).toFixed(2)} p90 ${q(dys, 0.9).toFixed(2)}`);
console.log(`overlap (< ${CLOSE} cell): ${pct(closeTicks, ticks)} of unit-ticks · same side ${pct(sameSideClose, ticks)} · foes ${pct(foeClose, ticks)} · on one cell ${pct(sameCell, ticks)} · max pile ${maxStack}`);
console.log(`heroes sharing a cell with another hero: ${pct(heroCell, heroTicks)} of hero-ticks`);
if (flag('pairs')) console.log(Object.entries(pairs).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, v]) => `${k} ${v}`).join(' · '));
if (flag('wait')) console.log(`ready with the target in reach but idle (s): ${Object.entries(idle).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(' · ')}`);
if (flag('results')) console.log(results.join(' '));
