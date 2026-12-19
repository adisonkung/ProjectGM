import { Component, computed, input } from '@angular/core';

export interface CastView {
  label: string;
  name: string;
  /** 0–100 */
  pct: number;
  left: number;
  interruptible: boolean;
  /** breakable cast: Break Gauge fill 0–100 */
  breakPct?: number;
}

export const percent = (n: number) => Math.min(100, Math.max(0, n));

/** Both boss indicators follow simulation time, including pause and speed changes. */
export function bossCast(cast: CastView | undefined) {
  if (!cast) return null;
  const breakPct = percent(cast.breakPct ?? 0);
  return {
    name: cast.name || cast.label,
    pct: percent(cast.pct),
    seconds: (Math.ceil(Math.max(0, cast.left) * 10 - 1e-8) / 10).toFixed(1),
    kind: cast.breakPct != null ? 'break' : cast.interruptible ? 'cut' : 'guard',
    breakPct,
    breakLabel: Math.floor(breakPct) + '%',
  };
}

/** แถบร่ายสกิลของศัตรูเหนือหัว: ⚠ ชื่อ + แถบ + วินาทีที่เหลือ (ตัดไม่ได้ = กรอบแดง UNINTERRUPTIBLE) */
@Component({
  selector: 'app-cast-bar',
  host: { '[class.edge-l]': "edge() === 'l'", '[class.edge-r]': "edge() === 'r'" },
  template: `
    @if (featured(); as s) {
      <div class="boss-cast" [attr.data-kind]="s.kind" aria-hidden="true">
        <b>{{ s.name }}</b><small>{{ s.seconds }} วิ</small>
        <span class="track"><i [style.width.%]="s.pct"></i></span>
        @if (s.kind === 'break') {
          <span class="track brk"><i [style.width.%]="s.breakPct"></i></span>
        }
      </div>
    } @else {
      <div class="cast" [class.hard]="!cast().interruptible" role="status">
        <b>⚠ {{ cast().label }}</b>
        <span class="track"><i [style.width.%]="cast().pct"></i></span>
        @if (cast().breakPct != null) {
          <span class="track brk" title="Break Gauge"><i [style.width.%]="cast().breakPct"></i></span>
          <small>{{ cast().left.toFixed(1) }}s · BREAK {{ cast().breakPct!.toFixed(0) }}%</small>
        } @else {
          <small>{{ cast().left.toFixed(1) }}s{{ cast().interruptible ? '' : ' · UNINTERRUPTIBLE' }}</small>
        }
      </div>
    }
  `,
  styles: `
    :host { position: absolute; left: 50%; bottom: 112%; transform: translateX(-50%); z-index: 5; pointer-events: none; }
    /* a caster at the very edge of the field: anchor the box inside the field instead of centring it (text was cut) */
    :host(.edge-l) { left: 0; transform: none; }
    :host(.edge-r) { left: auto; right: 0; transform: none; }
    .cast {
      display: grid; justify-items: center; gap: 2px; padding: 3px 6px 2px; border-radius: 6px;
      background: #0d1220e6; border: 1px solid var(--gold); box-shadow: 0 0 10px #f0b54a66;
      animation: blink 0.6s ease-in-out infinite alternate;
    }
    b { font: 700 10px var(--disp); color: var(--gold); letter-spacing: 0.06em; white-space: nowrap; }
    small { font: 600 9px var(--disp); color: var(--text); white-space: nowrap; }
    .track { display: block; width: 64px; height: 5px; border-radius: 3px; background: #0009; overflow: hidden; }
    i { display: block; height: 100%; background: linear-gradient(90deg, var(--gold), #fff3c4); }
    .brk { width: 64px; i { background: linear-gradient(90deg, #ff8a2a, #ffe08a) !important; } }
    .hard { border-color: var(--danger); box-shadow: 0 0 10px #e3625a88; b { color: var(--danger); } i { background: var(--danger); } }
    .boss-cast {
      --tint: #ffb365;
      &[data-kind='cut'] { --tint: #6df6ff; }
      &[data-kind='break'] { --tint: #e2b7ff; }
      display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 3px 8px;
      width: max-content; min-width: 110px; padding: 3px 10px 6px;
      border: 1px solid #d8ae68; border-radius: 4px 4px 9px 9px;
      background: linear-gradient(#251e28f7,#0d0c14f7); box-shadow: 0 2px 6px #08040bba;
      b, small { font: 700 12px var(--body, sans-serif); color: #fff6e9; letter-spacing: normal; }
      small { color: var(--tint); font-variant-numeric: tabular-nums; }
      .track { grid-column: 1 / -1; width: 100%; background: #050409; box-shadow: 0 0 0 1px #fff3c426; }
      .track i { background: linear-gradient(90deg, var(--tint), #fff); }
    }
    @keyframes blink { to { box-shadow: 0 0 16px #f0b54a; } }
    @media (prefers-reduced-motion: reduce) { .cast { animation: none; } }
  `,
})
export class CastBarComponent {
  readonly cast = input.required<CastView>();
  readonly boss = input(false);
  readonly featured = computed(() => this.boss() ? bossCast(this.cast()) : null);
  /** 'l' / 'r' when the unit stands in the first / last columns of the screen */
  readonly edge = input<'l' | 'r' | ''>('');
}
