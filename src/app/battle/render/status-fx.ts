import { FX, fxLayers, SHEETS } from '../../core/data/sprites';
import { Cell } from '../../core/models/unit';
import { fxLength } from './fx-clip';

export interface StatusFxInstance {
  target: number;
  source: number;
  status: string;
  sprite?: string;
  at: Cell;
}
interface Host {
  spawn(name: string, target: number, at: Cell, loop: boolean, sprite?: string): number;
  remove(ids: number[]): void;
}

interface StatusFxState {
  ids: number[];
  start?: number[];
  startEnd: number;
  nextAccent: number;
  accent?: { id: number; ends: number };
  last: StatusFxInstance;
}

/** Visual ownership follows actual statuses. Refresh extends the loop; expiry/cleanse/death removes it. */
export class StatusFxPlayback {
  private active = new Map<string, StatusFxState>();
  /** one-shot endings still playing after their status is gone */
  private endings: { ids: number[]; ends: number }[] = [];
  constructor(private readonly host: Host) {}

  /** an effect and its paired depth layer */
  private spawn(name: string, i: StatusFxInstance, loop: boolean): number[] {
    return fxLayers(name).map(layer => this.host.spawn(layer, i.target, i.at, loop, i.sprite));
  }

  sync(instances: StatusFxInstance[], clock: number): void {
    this.endings = this.endings.filter(e => {
      if (clock < e.ends - 1e-9) return true;
      this.host.remove(e.ids);
      return false;
    });
    const live = new Set<string>();
    for (const instance of instances) {
      const def = SHEETS[instance.sprite ?? '']?.statusFx?.[instance.status];
      if (!def || !FX[def.loop]) continue;
      const key = `${instance.target}:${instance.source}:${instance.status}`;
      live.add(key);
      let state = this.active.get(key);
      if (!state) {
        const start = def.start && FX[def.start] ? this.spawn(def.start, instance, false) : undefined;
        const loop = this.spawn(def.loop, instance, true);
        state = { ids: [...(start ?? []), ...loop], start, last: instance,
          startEnd: clock + (def.start && FX[def.start] ? fxLength(FX[def.start]) : 0),
          nextAccent: clock + (def.accent?.interval ?? Infinity) };
        this.active.set(key, state);
      }
      state.last = instance;
      if (state.start != null && clock >= state.startEnd - 1e-9) {
        const done = state.start;
        this.host.remove(done);
        state.ids = state.ids.filter(id => !done.includes(id));
        state.start = undefined;
      }
      const accent = state.accent;
      if (accent && clock >= accent.ends - 1e-9) {
        this.host.remove([accent.id]);
        state.ids = state.ids.filter(id => id !== accent.id);
        state.accent = undefined;
      }
      const cue = def.accent;
      if (!state.accent && cue && FX[cue.fx] && clock >= state.nextAccent - 1e-9) {
        const id = this.host.spawn(cue.fx, instance.target, instance.at, false, instance.sprite);
        state.ids.push(id);
        state.accent = { id, ends: clock + fxLength(FX[cue.fx]) };
        state.nextAccent = clock + cue.interval;
      }
    }
    for (const [key, state] of this.active) if (!live.has(key)) {
      this.host.remove(state.ids);
      this.active.delete(key);
      const end = SHEETS[state.last.sprite ?? '']?.statusFx?.[state.last.status]?.end;
      if (end && FX[end]) this.endings.push({ ids: this.spawn(end, state.last, false),
        ends: clock + Math.max(...fxLayers(end).map(n => fxLength(FX[n]))) });
    }
  }

  clear(): void {
    for (const state of this.active.values()) this.host.remove(state.ids);
    this.active.clear();
    for (const e of this.endings) this.host.remove(e.ids);
    this.endings = [];
  }

  hold(seconds: number, afterId: number): void {
    for (const e of this.endings) if (e.ids[0] <= afterId) e.ends += seconds;
    for (const state of this.active.values()) {
      if (state.start != null && state.start[0] <= afterId) state.startEnd += seconds;
      if (state.ids[0] <= afterId) state.nextAccent += seconds;
      if (state.accent && state.accent.id <= afterId) state.accent.ends += seconds;
    }
  }
}
