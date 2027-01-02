import { validLocal } from '../../battle/engine/grid';
import { HERO_BY_ID } from '../data/heroes';
import { addMissingStarters } from '../data/starter';
import type { GameState } from '../models/game-state';
import { emptyVault, reconcileRelics, validRelics } from './artifacts';
import { readConstellation } from './constellation';
import { normalizeGuild, normalizeGuildDay } from './guild-save';
import { normalizeIsland } from './island';
import { migrateHeroProgress } from './leveling';
import { autoPlace, normalizePresets, presetToTeam } from './team';

/**
 * Old saves: v1–3 start over (roster changes); v4 → v5 adds the Patch 1 economy (EXP, breakthrough tier, inventory,
 * daily bonus, Training Slots, farm records); v5 → v6 adds equipment (bag, item ids, Hunt target) and drops the
 * provisional tier-id `equipment` field; the old `injury` counter is dropped. Heroes / team / cleared floors are never touched.
 */
export function migrate(raw: unknown, now = Date.now()): GameState | null {
  const s = raw as Omit<Partial<GameState>, 'version'> & { version?: number };
  if (!s || (s.version !== 4 && s.version !== 5 && s.version !== 6)) return null;
  const out = {
    ...s,
    version: 6,
    equipment: s.equipment ?? [],
    nextItemId: s.nextItemId ?? 1,
    huntTarget: s.huntTarget ?? 'ANY',
    inventory: s.inventory ?? {},
    daily: s.daily ?? { day: '', used: {} },
    trainingSlots: s.trainingSlots ?? [],
    farm: s.farm ?? {},
    rewardCarry: s.rewardCarry ?? {},
    teamPresets: normalizePresets(s.teamPresets),
  } as GameState;
  out.heroes = out.heroes ?? [];
  dropRemovedHeroes(out);
  out.heroes = out.heroes.map(h => {
    // `equipment` = provisional v5 field · `injury` = removed injury system (heroes are never locked out now)
    const { equipment: _legacy, injury: _injury, ...rest } = h as typeof h & { equipment?: unknown; injury?: unknown };
    if (rest.constellation !== undefined) rest.constellation = readConstellation(rest.constellation);
    return migrateHeroProgress(rest);
  });
  out.island = normalizeIsland(s.island, out, now);
  if (s.guild !== undefined) { const g = normalizeGuild(s.guild); if (g) out.guild = g; else delete out.guild; }
  if (s.guildDay !== undefined) { const d = normalizeGuildDay(s.guildDay); if (d) out.guildDay = d; else delete out.guildDay; }
  if (s.arenaTeam !== undefined) { const t = presetToTeam({ name: '', team: Array.isArray(s.arenaTeam) ? s.arenaTeam : [] }, out.heroes); if (t.length) out.arenaTeam = t; else delete out.arenaTeam; }
  return out;
}

/**
 * Heroes whose template no longer exists (2026-10 roster remodel: everyone but Bai Long was removed) leave the save:
 * their equipped items go back to the bag, and the team / Training Slots / Hero Memory forget them. Team presets and
 * the island main hero already drop unknown uids on their own. An emptied team is re-placed with the heroes left.
 */
export function dropRemovedHeroes(s: GameState): void {
  const all = s.heroes ?? [];
  const keep = all.filter(h => !!HERO_BY_ID[h.templateId]);
  if (keep.length === all.length) return;
  const gone = all.filter(h => !HERO_BY_ID[h.templateId]);
  const back = gone.flatMap(h => Object.values(h.gear ?? {})).filter(Boolean).map(i => ({ ...i!, equippedHeroId: null }));
  const uids = new Set(keep.map(h => h.uid));
  for (const h of gone) if (h.artifact) (s.artifacts ??= emptyVault()).bag.push(h.artifact);
  s.heroes = keep;
  s.equipment = [...(s.equipment ?? []), ...back];
  s.team = (s.team ?? []).filter(t => uids.has(t.uid));
  s.trainingSlots = (s.trainingSlots ?? []).filter(u => uids.has(u));
  if (s.heroMemory) s.heroMemory = Object.fromEntries(Object.entries(s.heroMemory).filter(([id]) => !!HERO_BY_ID[id]));
}

/**
 * A stored save → one the game can play, or null. The server does this before every batch of actions and the page to what it
 * receives, so the same input must give the same save on both sides, and a save that went through once must come out unchanged.
 */
export function prepare(raw: unknown, now = Date.now()): GameState | null {
  let s: GameState | null;
  try {
    s = migrate(raw, now);
  } catch {
    return null;
  }
  if (!s) return null;
  if (!Array.isArray(s.heroes) || !Array.isArray(s.team)) return null;
  if (!validRelics(s)) return null;
  const hadHeroes = s.heroes.length;
  s = addMissingStarters(s);
  // กระดานเปลี่ยนขนาด (3 เลน x ลึก 6): ตำแหน่งเก่าที่หลุดขอบ ให้จัดทีมใหม่อัตโนมัติ
  if (s.team.some(t => !validLocal(t))) {
    const inTeam = new Set(s.team.map(t => t.uid));
    s.team = autoPlace(s.heroes.filter(h => inTeam.has(h.uid)));
  }
  // the whole team was removed (roster remodel) → field the heroes left. A team the player emptied stays empty
  if (!s.team.length && (raw as GameState).team?.length) s.team = autoPlace(s.heroes);
  // starters were added after the island was normalised → give it a main hero again
  if (s.heroes.length !== hadHeroes && s.island) s.island = normalizeIsland(s.island, s, now);
  return reconcileRelics(s);
}

/** `next` with every part that did not change taken from `was`, so that only what really changed is drawn again. Plain data only. */
export function share<T>(was: T, next: T): T {
  if (was === next || typeof was !== 'object' || typeof next !== 'object' || !was || !next || Array.isArray(was) !== Array.isArray(next)) return next;
  const a = was as Record<string, unknown>, b = next as Record<string, unknown>, keys = Object.keys(b);
  let same = keys.length === Object.keys(a).length;
  const out = (Array.isArray(next) ? [] : {}) as Record<string, unknown>;
  for (const k of keys) { out[k] = share(a[k], b[k]); same &&= k in a && out[k] === a[k]; }
  return same ? was : out as T;
}
