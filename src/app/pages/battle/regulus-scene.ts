import { Component, ElementRef, NgZone, OnDestroy, afterNextRender, inject, input, viewChild } from '@angular/core';
import type { UnitView } from '../../battle/board/board.component';

export interface Volley {
  start: number;
  duration: number;
  target?: number;
  all?: boolean;
}
const gates = [
  [
    [877, 205, 0],
    [1043, 185, 1],
    [1198, 215, 2],
    [977, 336, 3],
  ],
  [
    [605, 244, 0],
    [732, 180, 1],
    [883, 180, 2],
    [1036, 181, 3],
    [1196, 217, 0],
    [1126, 333, 1],
    [963, 307, 2],
    [792, 327, 3],
  ],
];
const tau = 2 * Math.PI;
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const ease = (x: number) => x * x * (3 - 2 * x);
function load(file: string) {
  const img = new Image();
  img.src = '/regulus/' + file;
  return img;
}

@Component({
  selector: 'app-regulus-scene',
  host: { '[style.z-index]': 'time()-phaseAt()<1.5 && !defeated() ? 299 : null' },
  template: `<canvas #art width="1672" height="941" aria-hidden="true"></canvas>
    @let elapsed = time() - phaseAt();
    @if (elapsed < 1.5 && !defeated()) {
      <aside [style.opacity]="fade(elapsed)">
        <div><small>REGULUS　/　II</small>ถึงกับทำให้ข้าต้องเอาจริง…</div>
      </aside>
    }`,
  styles: [
    `
      :host {
        display: block;
        position: absolute;
        inset: calc(-1 * var(--scenery-extra, 0px)) 0 0;
        pointer-events: none;
        background: url(/regulus/hall.webp) center/100% 100% no-repeat;
      }
      canvas {
        width: 100%;
        height: 100%;
        display: block;
      }
      aside {
        position: absolute;
        inset: 0;
        display: grid;
        align-items: center;
        background: #0a0418;
      }
      div {
        background: url(/regulus/cutin.webp) right center/cover;
        padding: 10% 7%;
        color: white;
        font: 700 2.25vw var(--title);
        border-block: 2px solid #ffcb71;
        text-shadow: 0 2px 8px black;
      }
      small {
        display: block;
        color: #ffda87;
        letter-spacing: 0.15em;
        font-size: 1.35vw;
      }
    `,
  ],
})
export class RegulusScene implements OnDestroy {
  readonly units = input.required<UnitView[]>();
  readonly time = input.required<number>();
  readonly volley = input<Volley | null>(null);
  readonly phaseAt = input(-100);
  readonly hurtAt = input(-100);
  readonly defeated = input(false);
  readonly sky = input(0);
  private readonly art = viewChild.required<ElementRef<HTMLCanvasElement>>('art');
  private readonly king = load('regulus.png');
  private readonly arms = load('arms.webp');

  private deathAt?: number;
  readonly fade = (elapsed: number) => clamp(Math.min(elapsed, 1.5 - elapsed) * 5);
  private frame = 0;
  constructor() {
    const zone = inject(NgZone);
    afterNextRender(() =>
      zone.runOutsideAngular(() => {
        const canvas = this.art().nativeElement;
        const g = canvas.getContext('2d')!;
        let last = -1;
        const draw = (now: number) => {
          this.frame = requestAnimationFrame(draw);
          if (!this.king.naturalWidth || !this.arms.naturalWidth) return;
          if (this.defeated()) this.deathAt ??= now;
          else this.deathAt = undefined;
          const t = this.time();
          if (last === t && (this.deathAt === undefined || now - this.deathAt > 1200)) return;
          last = t;
          this.paint(
            g,
            t,
            canvas.clientWidth,
            canvas.clientHeight,
            this.deathAt === undefined ? -1 : now - this.deathAt,
          );
        };
        this.frame = requestAnimationFrame(draw);
      }),
    );
  }
  ngOnDestroy() {
    cancelAnimationFrame(this.frame);
  }

  private paint(g: CanvasRenderingContext2D, t: number, w: number, h: number, death: number) {
    if (!h || !w) return;
    const phase = this.phaseAt() >= 0 ? 1 : 0,
      elapsed = t - this.phaseAt();
    const scale = w / 16,
      ratio = (941 * scale) / h;
    const x = (u: UnitView) => (u.c + 0.5) * 104.5;
    const y = (u: UnitView) => (u.r + 2.48 + this.sky()) * ratio;
    const warm = phase ? '#ff443c' : '#ffb335';
    g.clearRect(0, 0, 1672, 941);
    if (phase) {
      g.fillStyle = '#97042245';
      g.fillRect(0, 0, 1672, 941);
    }
    let row = phase,
      frame = Math.floor(t / (phase ? 0.145 : 0.16)) % 8;
    if (death >= 0) {
      row = 5;
      frame = Math.min(5, Math.floor(death / 175));
    } else if (elapsed < 1.5) {
      row = 0;
      frame = 0;
    } else if (elapsed < 2.25) {
      row = 2;
      frame = Math.min(5, Math.floor((elapsed - 1.5) / 0.125));
    } else if (t >= this.hurtAt() && t - this.hurtAt() < 0.34) {
      row = 3 + phase;
      frame = Math.floor((t - this.hurtAt()) / 0.085);
    }
    g.imageSmoothingEnabled = false;
    const size = Math.min(415, (365 * 104.5) / ratio);
    g.drawImage(
      this.king,
      frame * 256,
      row * 256,
      256,
      256,
      1409 - size / 2,
      361 - (size * ratio) / 104.5,
      size,
      (size * ratio) / 104.5,
    );
    if (death >= 0) return;
    const party = this.units().filter((u) => u.side !== 'enemy' && u.alive);
    const v = this.volley();
    const delta = v ? t - v.start : -1;
    const firing = v && delta >= 0 && delta < v.duration + 0.25;
    const targets = v?.all ? party : party.filter((u) => u.id === v?.target);
    const origins =
      firing && v.all && targets.length > gates[phase].length ? [...gates[phase], [730, 265, 1]] : gates[phase];
    origins.forEach(([cx, cy, k], i) => {
      const target =
        firing && targets.length && (v.all || i === Math.floor(v.start) % origins.length)
          ? targets[i % targets.length]
          : undefined;
      const charge = target ? clamp(delta / v!.duration) : 0;
      const p = target ? ease(clamp(1 + (delta - v!.duration) / 0.52)) : 0;
      g.save();
      g.translate(cx, cy);
      g.scale(1, ratio / 104.5);
      g.scale(1 + charge * 0.25, 1 + charge * 0.25);
      g.rotate(t * (i % 2 ? -0.23 : 0.23));
      g.fillStyle = '#1d0d20cd';
      g.strokeStyle = warm;
      g.beginPath();
      g.arc(0, 0, 56, 0, tau);
      g.fill();
      g.shadowBlur = 10;
      g.shadowColor = warm;
      for (const r of [60, 55, 43]) {
        g.beginPath();
        g.arc(0, 0, r, 0, tau);
        g.lineWidth = r === 55 ? 3 : 1.5;
        g.stroke();
      }
      g.fillStyle = '#ffe499';
      for (let j = 0; j < 8; j++) {
        g.rotate(tau / 8);
        g.fillRect(-2, 53, 4, 15);
        if (j % 2) g.strokeRect(-30, -30, 60, 60);
      }
      g.restore();
      if (target && charge > 0.2 && p < 1) {
        g.save();
        g.translate(x(target), y(target));
        g.scale(1, (0.32 * ratio) / 104.5);
        g.strokeStyle = warm;
        g.lineWidth = 4;
        g.shadowBlur = 8;
        g.shadowColor = warm;
        g.beginPath();
        g.arc(0, 0, 46, 0, tau * charge);
        g.stroke();
        g.restore();
      }
      const tx = target ? x(target) : 450,
        ty = target ? y(target) : 690;
      const a = Math.atan2(((cy - ty) * 104.5) / ratio, cx - tx) - Math.PI / 2;
      g.save();
      g.translate(cx + (tx - cx) * p, cy + (ty - cy) * p + Math.sin(t * 2 + i) * 6);
      g.scale(1, ratio / 104.5);
      g.rotate(a);
      if (p > 0 && p < 1) {
        const trail = g.createLinearGradient(0, 0, 0, 175);
        trail.addColorStop(0, warm);
        trail.addColorStop(1, warm + '00');
        g.fillStyle = trail;
        g.beginPath();
        g.moveTo(-9, 0);
        g.lineTo(9, 0);
        g.lineTo(0, 175);
        g.fill();
      }
      g.shadowColor = warm;
      g.shadowBlur = 8 + charge * 18;
      if (p === 1) g.globalAlpha = clamp(1 - (delta - v!.duration) * 4);
      const edge = [0, 222, 442, 666.5, 887];
      g.drawImage(this.arms, edge[k], 0, edge[k + 1] - edge[k], 444, -38, -76, 76, 152);
      g.restore();
    });
  }
}
