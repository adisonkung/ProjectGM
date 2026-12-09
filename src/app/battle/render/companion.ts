import { CompanionClip, CompanionState, FX, SHEETS, SkillKind } from '../../core/data/sprites';
import { fxLength } from './fx-clip';
import { SemanticEvent } from '../../core/models/monster';

/**
 * Floating companion (a weapon that is not in the character sheet — Nyra's Amethyst Crystal): generic, data-driven by
 * `SheetDef.companion`. Presentation only — combat never reads it.
 *
 * The controller is a small state machine per owner (Idle / Following / Charging / Aligning / Rushing / Impact /
 * Vanishing / Hidden / Manifesting / Descending / Returning / Disabled). The renderer side is just "is the idle loop on
 * the owner": while shown, one attached looping FX rides on the owner (its bob / rock / glow are baked into the strip, so
 * swapping it for a painted sprite strip later is a data change). Clip windows (`CompanionClip`) take it off the owner
 * (`hide` event → optional vanish FX) and bring it back (`show` event or the skill's impact, + `delay` → reappear FX).
 * Safety: `max` seconds after hiding it returns anyway, so an interrupted / cancelled clip never leaves it stuck. Death
 * disables it, a revive restores it, a wave transition (`clear`) drops every pending window.
 */
interface Host {
  /** attached FX on the owner (loop = runs until removed) */
  spawn(name: string, owner: number, loop: boolean, sprite: string): number;
  remove(ids: number[]): void;
}

export interface CompanionOwner {
  id: number;
  sprite?: string;
  alive: boolean;
  /** the owner is walking this frame (Following) */
  moving?: boolean;
}

interface Slot {
  sprite: string;
  state: CompanionState;
  loop?: number;
  /** the clip window that hid it */
  clip?: CompanionClip;
  kind?: SkillKind;
  /** clock at which it reappears (show event seen + delay), or the safety return */
  returnAt?: number;
  safetyAt?: number;
  /** one-shot FX ids owned by the controller (removed on clear) */
  shots: { id: number; ends: number }[];
  /** the Manifesting state ends when the reappear FX does */
  settleAt?: number;
}

const companionOf = (sprite?: string) => (sprite ? SHEETS[sprite]?.companion : undefined);

export class CompanionPlayback {
  private slots = new Map<number, Slot>();
  constructor(private readonly host: Host) {}

  /** controller state of the owner's companion (undefined = the owner has none) */
  state(owner: number): CompanionState | undefined { return this.slots.get(owner)?.state; }

  /** is the idle loop currently on the owner */
  shown(owner: number): boolean { return this.slots.get(owner)?.loop != null; }

  /** a clip trigger of the owner: 'cast' (clip start), a semantic clip event, or 'impact' (the skill's hit landed) */
  handle(owner: number, sprite: string | undefined, kind: SkillKind | undefined, event: SemanticEvent | 'cast' | 'impact',
    clock: number): void {
    const def = companionOf(sprite);
    const slot = this.slots.get(owner);
    if (!def || !slot || slot.state === 'Disabled' || !kind) return;
    const clip = def.clips?.[kind];
    if (!clip) return;
    const named = clip.states?.[event];
    if (event === clip.hide && !slot.clip) {
      slot.clip = clip;
      slot.kind = kind;
      slot.safetyAt = clock + clip.max;
      slot.returnAt = undefined;
      this.dropLoop(slot);
      if (clip.vanish !== false && def.vanish && FX[def.vanish]) this.shot(slot, owner, def.vanish, clock);
      slot.state = named ?? 'Vanishing';
      return;
    }
    if (slot.clip === clip && slot.kind === kind && event === clip.show && slot.returnAt == null) {
      slot.returnAt = clock + (clip.delay ?? 0);
      if (named) slot.state = named;
      return;
    }
    if (named && (slot.clip == null || slot.clip === clip)) slot.state = named;
  }

  /** the owner's clip was interrupted / cancelled: back on the owner now */
  cancel(owner: number, clock: number): void {
    const slot = this.slots.get(owner);
    if (slot?.clip) slot.returnAt = clock;
  }

  /** once per frame: owners present, shown / hidden / disabled transitions, timers */
  sync(owners: CompanionOwner[], clock: number): void {
    const live = new Set<number>();
    for (const o of owners) {
      const def = companionOf(o.sprite);
      if (!def || !FX[def.loop]) continue;
      live.add(o.id);
      let slot = this.slots.get(o.id);
      if (!slot) {
        slot = { sprite: o.sprite!, state: 'Idle', shots: [] };
        this.slots.set(o.id, slot);
      }
      slot.shots = slot.shots.filter(s => {
        if (clock < s.ends) return true;
        this.host.remove([s.id]);
        return false;
      });
      if (!o.alive) {                                   // death: gone, every window dropped
        this.dropLoop(slot);
        slot.clip = slot.kind = slot.returnAt = slot.safetyAt = slot.settleAt = undefined;
        slot.state = 'Disabled';
        continue;
      }
      if (slot.state === 'Disabled') slot.state = 'Idle'; // revive: back as it was
      if (slot.clip && (clock >= (slot.returnAt ?? Infinity) - 1e-9 || clock >= (slot.safetyAt ?? Infinity) - 1e-9)) {
        slot.clip = slot.kind = slot.returnAt = slot.safetyAt = undefined;
        const re = def.reappear && FX[def.reappear] ? def.reappear : undefined;
        if (re) this.shot(slot, o.id, re, clock);
        slot.state = 'Manifesting';
        slot.settleAt = clock + (re ? fxLength(FX[re]) : 0);
      }
      if (slot.clip) continue;                          // away (rushing / hidden / descending)
      const reforming = slot.settleAt != null && clock < slot.settleAt - 1e-9;
      if (reforming) continue;                          // the reappear FX draws the crystal reforming
      slot.settleAt = undefined;
      if (slot.loop == null) slot.loop = this.host.spawn(def.loop, o.id, true, slot.sprite);
      if (slot.state === 'Manifesting' || slot.state === 'Idle' || slot.state === 'Following' || slot.state === 'Impact'
        || slot.state === 'Returning') slot.state = o.moving ? 'Following' : 'Idle';
    }
    for (const [id, slot] of this.slots) if (!live.has(id)) {
      this.dropLoop(slot);
      this.host.remove(slot.shots.map(s => s.id));
      this.slots.delete(id);
    }
  }

  /** exclusive Ultimate hold: every owner but the actor keeps its timers frozen while the battlefield waits */
  hold(seconds: number, actor?: number): void {
    for (const [id, slot] of this.slots) {
      if (id === actor) continue;
      if (slot.returnAt != null) slot.returnAt += seconds;
      if (slot.safetyAt != null) slot.safetyAt += seconds;
      if (slot.settleAt != null) slot.settleAt += seconds;
      for (const s of slot.shots) s.ends += seconds;
    }
  }

  /** wave transition / reset: every FX removed, every window dropped (the next sync respawns the idle loops) */
  clear(): void {
    for (const slot of this.slots.values()) {
      this.dropLoop(slot);
      this.host.remove(slot.shots.map(s => s.id));
    }
    this.slots.clear();
  }

  private shot(slot: Slot, owner: number, name: string, clock: number): void {
    slot.shots.push({ id: this.host.spawn(name, owner, false, slot.sprite), ends: clock + fxLength(FX[name]) });
  }

  private dropLoop(slot: Slot): void {
    if (slot.loop == null) return;
    this.host.remove([slot.loop]);
    slot.loop = undefined;
  }
}
