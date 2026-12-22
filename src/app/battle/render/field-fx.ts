import { FX, SHEETS } from '../../core/data/sprites';
import { Cell } from '../../core/models/unit';
import { rect3x2Center, rect6x3Center } from '../engine/area';
import { FieldLifecycleEvent } from '../engine/fields';
import { fxLength } from './fx-clip';

interface Host {
  spawn(name: string, world: Cell, loop: boolean): number;
  remove(ids: number[]): void;
}
interface OwnedFx { world: Cell; expires: number; fieldId?: number }
interface FieldView {
  sprite: string; world: Cell; ids: number[]; started: number; interval: number; duration: number;
  loopAt?: number;
  nextRain: number; pulses: Set<number>; area: FieldLifecycleEvent['area'];
}

/** Generic field presentation. Combat events own impacts/lifetimes; the same clock leads each rain visual. */
export class FieldFxPlayback {
  private fields = new Map<number, FieldView>();
  private owned = new Map<number, OwnedFx>();

  constructor(private readonly host: Host) {}

  /** Ids of everything this name stands for: the effect and its other depth layer (`FxDef.pair`). */
  private spawn(name: string | undefined, world: Cell, loop: boolean, clock: number, fieldId?: number): number[] {
    if (!name || !FX[name]) return [];
    const id = this.host.spawn(name, world, loop);
    this.owned.set(id, { world: { ...world }, expires: loop ? Infinity : clock + fxLength(FX[name]), fieldId });
    return [id, ...this.spawn(FX[name].pair, world, loop, clock, fieldId)];
  }

  handle(e: FieldLifecycleEvent, sprite: string | undefined, origin: number, clock: number): void {
    if (e.type === 'FIELD_STARTED') {
      if (this.fields.has(e.fieldId) || !sprite) return;
      const def = SHEETS[sprite]?.fieldFx;
      if (!def) return;
      // Target-centred rectangles already carry the exact centre; legacy grid footprints need their midpoint.
      const center = e.area === 'RECT_3X2' ? rect3x2Center(e.at) : e.area === 'RECT_6X3' ? rect6x3Center(e.at) : e.at;
      const world = { r: center.r, c: origin + center.c };
      const loopAt = def.loopAfterStart && def.start && FX[def.start] ? clock + fxLength(FX[def.start]) : undefined;
      // A looping rain (`wave.loop`) is one continuous shower for the field's whole life.
      const ids = [...this.spawn(def.start, world, false, clock, e.fieldId),
        ...(loopAt == null ? this.spawn(def.loop, world, true, clock, e.fieldId) : []),
        ...(def.wave?.loop ? this.spawn(def.wave.rain, world, true, clock, e.fieldId) : [])];
      this.fields.set(e.fieldId, { sprite, world, ids, started: clock, interval: e.interval ?? 0,
        duration: e.duration, loopAt, nextRain: 1, pulses: new Set(), area: e.area });
    } else {
      const field = this.fields.get(e.fieldId);
      if (!field) return;
      const def = SHEETS[field.sprite]?.fieldFx;
      if (e.type === 'FIELD_PULSED') {
        if (field.pulses.has(e.index)) return;
        field.pulses.add(e.index);
        let cells = def?.wave?.impactCells && field.area === 'RECT_3X2'
          ? [-0.5, 0.5].flatMap(dr => [-1, 0, 1].map(dc => ({ r: field.world.r + dr, c: field.world.c + dc })))
          : [field.world];
        // Fast pulses: a few cells per pulse, rotating, so every cell keeps flashing without stacking dozens of bursts.
        const per = def?.wave?.impactPerPulse;
        if (per && per < cells.length) cells = Array.from({ length: per }, (_, j) => cells[(e.index * 5 + j * 3) % cells.length]);
        for (const cell of cells) this.spawn(def?.wave?.impact, cell, false, clock, e.fieldId);
        return;
      }
      this.fields.delete(e.fieldId);
      this.remove(e.reason === 'EXPIRED' ? field.ids
        : [...this.owned].filter(([, f]) => f.fieldId === e.fieldId).map(([id]) => id));
      if (e.reason === 'EXPIRED') {
        this.spawn(def?.end, field.world, false, clock);
        this.spawn(def?.residual, field.world, false, clock);
      }
    }
  }

  advance(clock: number): void {
    this.remove([...this.owned].filter(([, f]) => f.expires <= clock + 1e-9).map(([id]) => id));
    for (const [fieldId, f] of this.fields) {
      if (f.loopAt != null && clock >= f.loopAt - 1e-9) {
        f.ids.push(...this.spawn(SHEETS[f.sprite]?.fieldFx?.loop, f.world, true, clock, fieldId));
        f.loopAt = undefined;
      }
      const wave = SHEETS[f.sprite]?.fieldFx?.wave;
      if (!wave || wave.loop || f.interval <= 0) continue;
      while (f.nextRain * f.interval <= f.duration + 1e-9 &&
        f.started + f.nextRain * f.interval - wave.leadMs / 1000 <= clock + 1e-9) {
        this.spawn(wave.rain, f.world, false, clock, fieldId);
        f.nextRain++;
      }
    }
  }

  /** An exclusive action pauses field pulses; its newly spawned start burst may still finish. */
  hold(seconds: number, afterId: number): void {
    for (const [id, fx] of this.owned) if (id <= afterId) fx.expires += seconds;
    for (const field of this.fields.values()) {
      field.started += seconds;
      if (field.loopAt != null) field.loopAt += seconds;
    }
  }

  /** Reproject fixed world cells as the camera moves, including the last wave/residual after expiry. */
  positions(camera: number): Map<number, Cell> {
    return new Map([...this.owned].map(([id, f]) => [id, { r: f.world.r, c: f.world.c - camera }]));
  }

  clear(): void {
    this.fields.clear();
    this.remove([...this.owned.keys()]);
  }

  private remove(ids: number[]): void {
    const present = ids.filter(id => this.owned.has(id));
    for (const id of present) this.owned.delete(id);
    if (present.length) this.host.remove(present);
  }
}
