import { FX, SHEETS } from '../../core/data/sprites';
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
  start?: number;
  startEnd: number;
  nextAccent: number;
  accent?: { id: number; ends: number };
}

/** Visual ownership follows actual statuses. Refresh extends the loop; expiry/cleanse/death removes it. */
export class StatusFxPlayback {
  private active = new Map<string, StatusFxState>();
  constructor(private readonly host: Host) {}

  sync(instances: StatusFxInstance[], clock: number): void {
    const live = new Set<string>();
    for (const instance of instances) {
      const def = SHEETS[instance.sprite ?? '']?.statusFx?.[instance.status];
      if (!def || !FX[def.loop]) continue;
      const key = `${instance.target}:${instance.source}:${instance.status}`;
      live.add(key);
      let state = this.active.get(key);
      if (!state) {
        const start = def.start && FX[def.start] ? this.host.spawn(def.start, instance.target, instance.at, false, instance.sprite) : undefined;
        const loop = this.host.spawn(def.loop, instance.target, instance.at, true, instance.sprite);
        state = { ids: start == null ? [loop] : [start, loop], start,
          startEnd: clock + (def.start && FX[def.start] ? fxLength(FX[def.start]) : 0),
          nextAccent: clock + (def.accent?.interval ?? Infinity) };
        this.active.set(key, state);
      }
      if (state.start != null && clock >= state.startEnd - 1e-9) {
        this.host.remove([state.start]);
        state.ids = state.ids.filter(id => id !== state!.start);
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
    }
  }

  clear(): void {
    for (const state of this.active.values()) this.host.remove(state.ids);
    this.active.clear();
  }

  hold(seconds: number, afterId: number): void {
    for (const state of this.active.values()) {
      if (state.start != null && state.start <= afterId) state.startEnd += seconds;
      if (state.ids[0] <= afterId) state.nextAccent += seconds;
      if (state.accent && state.accent.id <= afterId) state.accent.ends += seconds;
    }
  }
}
