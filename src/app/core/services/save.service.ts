import { effect, Injectable, signal } from '@angular/core';
import { validLocal } from '../../battle/engine/grid';
import { addMissingStarters, newGameState } from '../data/starter';
import { emptyVault, reconcileRelics, validRelics } from '../rules/artifacts';
import { autoPlace, normalizePresets } from '../rules/team';
import { GameState } from '../models/game-state';
import { readConstellation } from '../rules/constellation';
import { migrateHeroProgress } from '../rules/leveling';
import { normalizeIsland } from '../rules/island';
import { normalizeGuild } from '../rules/guild-save';
import { makeEnvelope, SaveEnvelope } from '../rules/account';
import { HERO_BY_ID } from '../data/heroes';

const KEY = 'projectgm-save-v1';
/** everything a device kept before the save moved to the server: the save, its undo, and what the first version of the accounts noted */
const OLD = /^(projectgm-save|eldervane-cloud)/;

/**
 * Old saves: v1–3 start over (roster changes); v4 → v5 adds the Patch 1 economy (EXP, breakthrough tier, inventory,
 * daily bonus, Training Slots, farm records); v5 → v6 adds equipment (bag, item ids, Hunt target) and drops the
 * provisional tier-id `equipment` field; the old `injury` counter is dropped. Heroes / team / cleared floors are never touched.
 */
export function migrate(raw: unknown): GameState | null {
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
  out.island = normalizeIsland(s.island, out);
  if (s.guild !== undefined) { const g = normalizeGuild(s.guild); if (g) out.guild = g; else delete out.guild; }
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

/** migrate + the load-time repairs (for a save from the server or from this device) */
export function prepare(raw: unknown): GameState | null {
  let s: GameState | null;
  try {
    s = migrate(raw);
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
  // the whole team was removed (roster remodel) → field the heroes left
  if (!s.team.length && s.heroes.length) s.team = autoPlace(s.heroes);
  // starters were added after the island was normalised → give it a main hero again
  if (s.heroes.length !== hadHeroes && s.island) s.island = normalizeIsland(s.island, s);
  return reconcileRelics(s);
}

/**
 * The whole state of the game in one signal. It lives on the server (CloudService). This device keeps it only where nobody can
 * sign in: `ng serve`, a preview of a branch, a server without a first invite.
 */
@Injectable({ providedIn: 'root' })
export class SaveService {
  readonly state = signal<GameState>(this.load() ?? newGameState());
  /** true = no accounts here, so the save is written to this device */
  readonly here = signal(false);

  constructor() {
    effect(() => { const s = this.state(); if (this.here()) this.persist(s); });
  }

  update(fn: (s: GameState) => GameState): void {
    this.state.update(fn);
  }

  reset(): void {
    this.state.set(newGameState());
  }

  /** the whole save, ready for the server */
  exportEnvelope(): SaveEnvelope {
    return makeEnvelope(this.state());
  }

  /** Take over a save from the server. false when it cannot be read (too old, broken, or from a newer game). */
  adopt(raw: unknown): boolean {
    const s = prepare(raw);
    if (s) this.state.set(s);
    return !!s;
  }

  /** With accounts nothing of a save stays on a device, also not one from before them (user, 2 January 2027: old saves may go). */
  forget(): void {
    this.here.set(false);
    try { Object.keys(localStorage).filter(k => OLD.test(k)).forEach(k => localStorage.removeItem(k)); } catch { /* no storage, nothing to forget */ }
  }

  private load(): GameState | null {
    try {
      const raw = localStorage.getItem(KEY);
      return raw ? prepare(JSON.parse(raw)) : null;
    } catch {
      return null;
    }
  }

  private persist(s: GameState): void {
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window or full: this visit only */ }
  }
}
