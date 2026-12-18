import { Component, ElementRef, NgZone, OnDestroy, afterNextRender, inject, input, viewChild } from '@angular/core';

import type { BoardComponent, UnitView } from '../../battle/board/board.component';
import { visualGameClock } from '../../battle/render/visual-clock';
import {
  burst,
  clamp,
  Context,
  ease,
  glow,
  launch,
  mix,
  Point,
  portal,
  tau,
  Volley,
  warning,
  weapon,
} from './regulus-fx';

// Keep the original four gates in place as the outer four unlock.
const gates = [
  [1197, 0.224, 0],
  [1319, 0.142, 1],
  [1454, 0.104, 2],
  [1582, 0.156, 3],
  [1065, 0.299, 2],
  [1122, 0.409, 3],
  [1242, 0.349, 0],
  [1605, 0.3, 1],
];
function load(file: string) {
  const img = new Image();
  img.src = '/regulus/' + file;
  return img;
}

@Component({
  selector: 'app-regulus-scene',
  host: { '[style.z-index]': 'showCutin() ? 299 : null' },
  template: ` <span class="dais"></span>
    <canvas #art width="1672" height="941" aria-hidden="true"></canvas>
    <canvas #strikes width="1672" height="941" aria-hidden="true"></canvas>
    @if (cast(); as skill) {
      <section [class.rain]="!skill.interruptible" role="status">
        <b>{{ skill.name }}</b>
        <span
          >{{ skill.interruptible ? 'ขัดจังหวะ' : 'BREAK ' + (skill.breakPct ?? 0).toFixed(0) + '%' }} ·
          {{ skill.left.toFixed(1) }} วิ</span
        >
        <i [style.width.%]="skill.pct"></i>
      </section>
    }
    @let elapsed = time() - phaseAt();
    @if (showCutin()) {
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
        --floor: calc(var(--scenery-extra, 0px) + 4 * var(--cell));
        --ledge: calc(var(--floor) - 1.73 * var(--cell));
        background: url(/regulus/hall.webp) top / 100% calc(var(--floor) * 1.298) no-repeat;
      }
      /* The carpet ends at y=725 in the 941px painting. Align to the second lane.
         Blend the raised dais into the uninterrupted floor in the dark aisle. */
      .dais, :host::before, :host::after {
        content: '';
        position: absolute;
        inset: 0 0 auto;
        pointer-events: none;
        background-image: url(/regulus/hall.webp);
      }
      .dais, :host::before {
        mask-image: linear-gradient(90deg, transparent 56%, black 62%);
      }
      .dais {
        height: var(--ledge);
        background-size: 100% 214.84%;
      }
      :host::before {
        top: calc(var(--ledge) - 1px);
        height: calc(var(--floor) - var(--ledge) + 1px);
        background-size: 100% 327.87%;
        background-position: center 66.97%;
      }
      :host::after {
        top: calc(var(--floor) - 1px);
        bottom: 0;
        background-size: 100% 435.65%;
        background-position: bottom;
      }
      canvas {
        position: absolute;
        inset: 0;
        z-index: 1;
      }
      canvas + canvas {
        z-index: 105;
      }
      section {
        position: absolute;
        top: 24%;
        left: 3%;
        z-index: 112;
        display: grid;
        gap: 2px;
        min-width: 16%;
        padding: 0.55em 1.2em;
        background: linear-gradient(90deg, #251022f7, #150c20ce);
        border-left: 3px solid #ffd274;
        color: #ffe297;
        font: 700 clamp(14px, 1.15vw, 22px) var(--title);
      }
      section.rain {
        border-color: #f64368;
        color: #ffa8ae;
      }
      section span {
        font-size: 0.82em;
        color: white;
      }
      section i {
        position: absolute;
        bottom: 0;
        height: 3px;
        background: currentColor;
        box-shadow: 0 0 9px currentColor;
      }
      aside {
        z-index: 150;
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
  readonly board = input.required<BoardComponent>();
  showCutin() {
    return this.time() - this.phaseAt() < 1.5 && !this.defeated() && !this.board().ultimate();
  }
  cast() {
    return this.board()
      .units()
      .find((u) => u.boss && u.alive && u.cast)?.cast;
  }
  readonly time = input.required<number>();
  readonly volley = input<Volley | null>(null);
  readonly phaseAt = input(-100);
  readonly hurtAt = input(-100);
  readonly struckSeal = input<number | null>(null);
  private readonly shattered = new Map<number, number>();
  readonly defeated = input(false);
  readonly sky = input(0);
  private readonly art = viewChild.required<ElementRef<HTMLCanvasElement>>('art');
  private readonly strikes = viewChild.required<ElementRef<HTMLCanvasElement>>('strikes');
  private readonly gate = load('gate.webp');
  private readonly king = load('regulus.png');
  private readonly arms = load('arms.webp');

  private deathAt?: number;
  private contact?: { volley: Volley; points: Point[] };
  readonly fade = (elapsed: number) => clamp(Math.min(elapsed, 1.5 - elapsed) * 5);
  private frame = 0;
  constructor() {
    const zone = inject(NgZone);
    afterNextRender(() =>
      zone.runOutsideAngular(() => {
        const canvas = this.art().nativeElement;
        const g = canvas.getContext('2d')!;
        const fg = this.strikes().nativeElement.getContext('2d')!;
        let last = -1,
          oldWidth = 0,
          oldHeight = 0;
        const draw = (now: number) => {
          this.frame = requestAnimationFrame(draw);
          if (!this.king.naturalWidth || !this.arms.naturalWidth || !this.gate.naturalWidth) return;
          if (this.defeated()) this.deathAt ??= now;
          else this.deathAt = undefined;
          const w = canvas.clientWidth,
            h = canvas.clientHeight,
            b = this.board();
          if (!w || !h) return;
          const t =
            b.ultimate() && last >= 0
              ? last
              : visualGameClock(this.time(), b.alpha()?.() ?? 1, b.gameStep() * b.speed());
          if (
            last === t &&
            oldWidth === w &&
            oldHeight === h &&
            (this.deathAt === undefined || now - this.deathAt > 1200)
          )
            return;
          last = t;
          oldWidth = w;
          oldHeight = h;
          const height = (1672 * h) / w;
          for (const ctx of [g, fg]) {
            ctx.setTransform(1, 0, 0, 941 / height, 0, 0);
            ctx.clearRect(0, 0, 1672, height);
          }
          this.paint(g, fg, t, height, this.deathAt === undefined ? -1 : now - this.deathAt);
        };
        this.frame = requestAnimationFrame(draw);
      }),
    );
  }
  ngOnDestroy() {
    cancelAnimationFrame(this.frame);
  }

  private point(u: UnitView): Point {
    const p = this.board().actorCenter(u.id);
    return { x: (p?.x ?? u.c + 0.5) * 104.5, y: ((p?.y ?? u.r + 2.48) + this.sky()) * 104.5 };
  }
  private paint(g: Context, fg: Context, t: number, height: number, death: number) {
    const elapsed = t - this.phaseAt(),
      phase = this.phaseAt() >= 0 && elapsed >= 1.5 ? 1 : 0;
    if (phase) {
      g.fillStyle = '#b40d2922';
      g.fillRect(0, 0, 1672, height);
    }
    const base = (this.sky() + 2.27) * 104.5;
    // Leave clearance beneath the axe on shorter desktop layouts.
    const size = Math.min(342, base - height * .104 - 52);
    const kingX = 1437,
      kingY = base - size * 0.96;
    const waking = this.phaseAt() >= 0 && death < 0;
    const flash = waking ? Math.max(0, 1 - Math.abs(elapsed - 1.74) * 1.8) : 0;
    if (waking) {
      glow(g, kingX, base - size * 0.51, size * 0.72, '#ef0037', 0.48 + flash);
      this.aura(g, t, size, kingX, kingY, false);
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
    g.drawImage(this.king, frame * 256, row * 256, 256, 256, kingX - size / 2, kingY, size, size);
    if (death >= 0) {
      for (const stone of this.board().units()) {
        if (!stone.seal || this.shattered.has(stone.id)) continue;
        const p = this.point(stone);
        burst(fg, p.x, p.y - 31, death / 730, 168, '#ffd247');
      }
      return;
    }
    if (waking) {
      this.aura(g, t, size, kingX, kingY, true);
      const eye =
        row === 4
          ? [
              [115, 95],
              [114, 97],
              [115, 95],
              [117, 93],
            ][frame]
          : [117, 93];
      if (row === 1 || row === 4) {
        const x = kingX + ((eye[0] - 128) * size) / 256,
          y = kingY + (eye[1] * size) / 256;
        glow(g, x, y, 19 + 3 * Math.sin(t * 4), '#ff002d');
        glow(g, x, y, 5, '#fff4ae');
        g.save();
        g.translate(x, y);
        g.scale(1, 0.08);
        glow(g, 0, 0, 37, '#ff1425', 0.85);
        g.restore();
      }
      const release = (elapsed - 1.5) / 1.12;
      burst(g, kingX, base - size * 0.43, release, 540, '#ff4922');
      if (release >= 0 && release < 1) {
        burst(fg, kingX, base - size * 0.43, release, 330, '#ff9b2f');
        g.save();
        g.translate(kingX, base);
        g.scale(1, 0.24);
        g.strokeStyle = '#ffd879';
        g.shadowBlur = 25;
        g.shadowColor = '#ff3723';
        g.globalAlpha = (1 - release) ** 2;
        g.lineWidth = 13;
        g.beginPath();
        g.arc(0, 0, 1200 * release, 0, tau);
        g.stroke();
        g.restore();
      }
    }
    const units = this.board().units();
    if (this.phaseAt() < 0 && t < .1) this.shattered.clear();
    for (const stone of units) {
      if (!stone.seal) continue;
      const p = this.point(stone);
      const ring = stone.seal.energy ? '#ffbb26' : '#ff2947';
      if (!stone.seal.remaining || (stone.seal.energy && elapsed < 1.25)) {
        if (!this.shattered.has(stone.id)) this.shattered.set(stone.id, t);
        const progress = (t - this.shattered.get(stone.id)!) / .72;
        burst(fg, p.x, p.y - 31, progress, 155, ring);
        if (progress < 1) {
          fg.save();
          fg.globalAlpha = 1 - progress * progress;
          for (let i = 0; i < 22; i++) {
            const dx = Math.sin(i * 2.4) * (48 + 48 * (i % 3));
            const dy = (i % 7) * 32;
            fg.save();
            fg.translate(p.x + progress * dx, p.y - 28 - dy * progress + 250 * progress ** 2);
            fg.rotate(i + 8 * progress);
            fg.fillStyle = ['#431925', '#ffc951', ring][i % 3];
            fg.beginPath();
            fg.moveTo(0, -12);
            fg.lineTo(5, 4);
            fg.lineTo(-4, 8);
            fg.fill();
            fg.restore();
          }
          fg.restore();
        }
        continue;
      }
      this.shattered.delete(stone.id);
      if (stone.seal.energy) {
        burst(fg, p.x, p.y - 31, (elapsed - 1.5) / .72, 115, '#ffc333');
        for (let i = 0; i < 20; i++) {
          const q = (i * .618 + t * .43) % 1;
          const a = i * 2.4 + q * 5;
          glow(fg, p.x + Math.cos(a) * 43, p.y + 30 - 183 * q, 4 + 5 * Math.sin(q * Math.PI), '#ffba28', Math.sin(q * Math.PI));
        }
      }
      g.save();
      g.translate(p.x, p.y + 44);
      g.scale(1, 0.28);
      glow(g, 0, 0, 130, ring, 0.72 + 0.18 * Math.sin(t * 3));
      g.rotate(t * 0.45);
      g.strokeStyle = ring;
      g.lineWidth = 3;
      for (const r of [75, 86]) {
        g.beginPath();
        g.arc(0, 0, r, 0, tau);
        g.stroke();
      }
      g.fillStyle = '#ffda84';
      for (let j = 0; j < 24; j++) {
        g.rotate(tau / 24);
        g.fillRect(75, -1, j % 3 ? 5 : 16, 3);
      }
      g.restore();
      const age = t - this.hurtAt();
      if (stone.id === this.struckSeal() && age >= 0 && age < 0.32) burst(fg, p.x, p.y - 28, age / 0.32, 65, ring);
    }
    const v = this.volley(),
      delta = v ? t - v.start : 0;
    const active = v && delta >= 0 && delta < v.duration + 0.46 ? v : null;
    const rain = active?.kind === 'rain',
      lance = active?.kind === 'lance';
    // Resolve contacts once. A fallen target shouldn't redirect a projectile to the next living ally.
    let targets: Point[] = [];
    if (active) {
      if (this.contact?.volley === active) targets = this.contact.points;
      else {
        targets = units
          .filter(
            (u) =>
              u.side !== 'enemy' &&
              (active.hits ? active.hits.includes(u.id) : rain ? u.alive : u.id === active.target),
          )
          .map((u) => this.point(u));
        if (delta >= active.duration) this.contact = { volley: active, points: targets };
      }
    } else this.contact = undefined;
    const progress = active ? clamp(delta / active.duration) : 0;
    if (active && active.kind !== 'blade' && progress < 1) {
      for (const p of targets) warning(g, p, progress, rain);
    }
    const count = phase ? 8 : 4;
    const focus = lance ? 1 : Math.floor((active?.start ?? 0) * 3) % count;
    const origins: Point[] = [];
    for (let i = 0; i < count; i++) {
      const [x, level, k] = gates[i];
      const spawn = i < 4 ? 1 : ease((elapsed - 1.5 - (i - 4) * 0.09) / 0.45);
      const origin = { x, y: height * level + Math.sin(t * 1.7 + i) * 6 };
      origins.push(origin);
      if (!spawn) continue;
      const aim = targets.length && (rain || i === focus) ? targets[i % targets.length] : null;
      const charge = aim && active ? ease(delta / 0.31) * ease((active.duration + 0.35 - delta) / 0.55) : 0;
      const radius = (55 + Math.sin(t * 2 + i) * 2 + charge * 11) * spawn;
      portal(g, this.gate, x, origin.y, radius, t * (i % 2 ? -1 : 1) + i, charge, !!phase || rain);
      const dx = mix(-0.58, aim ? (aim.x - x) / (aim.y - origin.y || 1) : 0, charge);
      const a = Math.atan2(1, dx) + Math.sin(t * 1.45 + i) * 0.062;
      const length = (107 + charge * 15) * spawn;
      const d = length * (0.57 - 0.15 * charge);
      weapon(
        g,
        this.arms,
        k,
        { x: x + Math.cos(a) * d, y: origin.y + Math.sin(a) * d },
        Math.cos(a),
        Math.sin(a),
        length,
        charge,
      );
    }
    // The four/eight relics stay in their portals. They launch luminous copies, never teleport back.
    if (!active || !targets.length) return;
    if (rain) {
      for (let i = 0; i < Math.max(targets.length, count); i++) {
        const gate = i % count;
        launch(fg, this.arms, gates[gate][2], origins[gate], targets[i % targets.length], active, t, i * 0.044);
      }
    } else launch(fg, this.arms, gates[focus][2], origins[focus], targets[0], active, t, 0);
  }
  private aura(g: Context, t: number, size: number, x: number, y: number, front: boolean) {
    g.save();
    g.translate(x, y);
    g.scale(size / 256, size / 256);
    // Two tapered currents pass behind the throne on the far half of their orbits.
    for (let strand = 0; strand < 2; strand++) {
      g.save();
      g.globalCompositeOperation = 'lighter';
      g.lineCap = 'round';
      for (let step = 0; step < 36; step++) {
        const q = step / 36,
          angle = t * 2.45 + strand * Math.PI - q * 2.6;
        if (Math.sin(angle) > 0 !== front) continue;
        const path = (a: number) =>
          [Math.cos(a) * 105, 154 + Math.sin(a) * 26 + Math.cos(a) * 21 + strand * 19] as const;
        g.beginPath();
        g.moveTo(...path(angle));
        g.lineTo(...path(angle - 0.079));
        g.globalAlpha = (1 - q) * 0.62;
        g.lineWidth = 9 * (1 - q);
        g.strokeStyle = '#ad001a';
        g.stroke();
        g.lineWidth = 2.3 * (1 - q);
        g.strokeStyle = '#ff652e';
        g.stroke();
        if (!step) glow(g, ...path(angle), 19, '#ff3915');
      }
      g.restore();
    }
    for (let i = 0; i < 76; i++) {
      const rise = (t * 0.33 + i * 0.618) % 1;
      const a = t * 1.65 + i * 2.4 + rise * 4;
      if (Math.sin(a) > 0 !== front) continue;
      const px = Math.cos(a) * (98 - 26 * rise),
        py = 222 - rise * 201 + Math.sin(a) * 18;
      const strength = Math.sin(rise * Math.PI);
      glow(g, px, py, 11, i % 4 ? '#e80029' : '#ff651e', strength * 0.74);
      g.fillStyle = i % 4 ? '#ff3146' : '#ffea8e';
      g.globalAlpha = strength;
      g.beginPath();
      g.ellipse(px, py, 1.5, 3.4, 0.6 * Math.sin(a), 0, tau);
      g.fill();
      g.globalAlpha = 1;
    }
    g.restore();
  }
}
