import { Component, ElementRef, Injector, NgZone, OnDestroy, OnInit, afterNextRender, computed, effect, inject, input, untracked, viewChild } from '@angular/core';

import type { BoardComponent, UnitView } from '../../battle/board/board.component';
import { FEET, Landing, armLength, flightPath, land, launch, rainShots, recall, sentence, Shot } from './regulus-attacks';
import { barrageLength, skyBarrage } from './regulus-barrage';
import { CELL, flatStrip, keepStrips, loadStrips, strip, stripFrame } from './regulus-strips';
import { Cut, FlatInk, Ink, ScenePainter, Sheet, wholeCut } from '../../battle/render/ink';
import { visualGameClock } from '../../battle/render/visual-clock';
import { armStamp, clamp, ease, gateCut, glow, mix, Point, portal, Volley, weapon } from './regulus-fx';

// Keep the original four gates in place as the outer four unlock.
const gates = [
  [1194, 0.224, 0],
  [1306, 0.125, 1],
  [1460, 0.088, 2],
  [1590, 0.145, 3],
  [1038, 0.25, 2],
  [1103, 0.376, 3],
  [1212, 0.358, 0],
  [1610, 0.289, 1],
];
function load(file: string) {
  const img = new Image();
  img.src = '/regulus/' + file;
  return img;
}

@Component({
  selector: 'app-regulus-scene',
  host: { '[style.z-index]': 'showCutin() ? 299 : null', '[class.awake]': 'awake()' },
  template: `
    @if (flat()) {
      <canvas #art width="1672" height="941" aria-hidden="true"></canvas>
      <canvas #strikes width="1672" height="941" aria-hidden="true"></canvas>
    }
    @if (showCast() && cast(); as skill) {
      <section [class.rain]="!skill.interruptible" role="status">
        <b>{{ skill.name }}</b>
        <span>
          @if (volley()?.barrage; as barrage) {
            เลน{{ lanes[barrage.lane] }} · ศาสตราไล่ปักทั้งเลน
          } @else {
            {{ skill.interruptible ? 'ขัดจังหวะ' : 'BREAK ' + (skill.breakPct ?? 0).toFixed(0) + '%' }}
          }
          · {{ skill.left.toFixed(1) }} วิ
        </span>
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
        --floor: calc(var(--scenery-extra, 0px) + 2.32 * var(--cell));
      }
      /* The back edge of the marble is at pixel 498 of 941. Keep all three lanes on
         the same uninterrupted plane even when the desktop viewport adds more sky. */
      :host::before, :host::after {
        content: '';
        position: absolute;
        inset: 0 0 auto;
        height: var(--floor);
        background: url(/regulus/hall.webp) center top / 100% 188.96% no-repeat;
      }
      :host::after {
        top: calc(var(--floor) - 1px);
        height: auto;
        bottom: 0;
        background-size: 100% 212.42%;
        background-position: bottom;
      }
      /* once he is awake the hall glows red: part of the picture, so it costs nothing per frame */
      :host(.awake)::before, :host(.awake)::after {
        background-image: linear-gradient(#b40d2922, #b40d2922), url(/regulus/hall.webp);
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
        font: 700 clamp(14px, calc(1.15vw / var(--game-scale, 1)), 22px) var(--title);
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
        font: 700 calc(2.25vw / var(--game-scale, 1)) var(--title);
        border-block: 2px solid #ffcb71;
        text-shadow: 0 2px 8px black;
      }
      small {
        display: block;
        color: #ffda87;
        letter-spacing: 0.15em;
        font-size: calc(1.35vw / var(--game-scale, 1));
      }
    `,
  ],
})
export class RegulusScene implements OnInit, OnDestroy, ScenePainter {
  readonly board = input.required<BoardComponent>();
  readonly showCast = input(true);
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
  readonly awake = computed(() => this.phaseAt() >= 0 && this.time() - this.phaseAt() >= 1.5);
  /** No graphics card: two canvases of his own, behind and in front of the fighters. Else he paints on the battle canvas. */
  readonly flat = computed(() => !this.board().paintsOnCard());
  private readonly art = viewChild<ElementRef<HTMLCanvasElement>>('art');
  private readonly strikes = viewChild<ElementRef<HTMLCanvasElement>>('strikes');
  readonly lanes = ['บน', 'กลาง', 'ล่าง'];
  private readonly gate = load('gate.webp');
  private readonly dais = load('dais.webp');
  private readonly eclipse = load('eclipse.webp');
  private readonly king = load('regulus.png');
  private readonly arms = load('arms.webp');

  private deathAt?: number;
  /** what each volley flies at: fixed for good the moment it lands */
  private contact?: { volley: Volley; points: Point[]; shots: Shot[] };
  private landings: Landing[] = [];
  /** the seals last seen, so that they fade instead of vanishing */
  private sealed?: { points: Point[]; progress: number; rain: boolean; at: number };
  private readonly dropStrips = keepStrips();
  readonly fade = (elapsed: number) => clamp(Math.min(elapsed, 1.5 - elapsed) * 5);
  readonly unit = CELL;
  private last = -1;
  private lastHeight = 0;
  private stale = true;
  private stopFlat?: () => void;
  private pictures?: { king: Cut[]; dais: Cut; eclipse: Cut };

  constructor() {
    const zone = inject(NgZone), injector = inject(Injector);
    effect(() => {
      const flat = this.flat();
      untracked(() => {
        this.stopFlat?.();
        this.stopFlat = undefined;
        this.stale = true;
        if (flat) afterNextRender(() => zone.runOutsideAngular(() => this.startFlat()), { injector });
      });
    });
  }
  ngOnInit() {
    this.board().setPainter(this, () => this.cuts());
  }
  ngOnDestroy() {
    this.board().setPainter(null);
    this.stopFlat?.();
    this.dropStrips();
  }

  /** The two canvases of a device without WebGL. */
  private startFlat(): void {
    const art = this.art()?.nativeElement, strikes = this.strikes()?.nativeElement;
    if (!art || !strikes || this.stopFlat) return;
    void loadStrips();
    const inks = [art, strikes].map(c => c.getContext('2d')!);
    // Both layers share the same design space and never rasterize more than the original authored resolution,
    // nor more than one pixel and a half per pixel of the page.
    let height = 0, frame = 0;
    const resize = new ResizeObserver(([entry]) => {
      const { width: w, height: h } = entry.contentRect;
      if (!w || !h) return;
      height = 1672 * h / w;
      const dpr = Math.min(1.5, window.devicePixelRatio || 1);
      for (const g of inks) {
        g.canvas.width = Math.min(1672, Math.ceil(w * dpr));
        g.canvas.height = Math.ceil(g.canvas.width * h / w);
        g.setTransform(g.canvas.width / 1672, 0, 0, g.canvas.height / height, 0, 0);
      }
      this.stale = true;
    });
    resize.observe(art);
    const [back, front] = inks.map(g => new FlatInk(g, flatStrip, () => ({ w: 1672, h: height })));
    const draw = () => {
      frame = requestAnimationFrame(draw);
      if (height) this.paint(back, front, height);
    };
    frame = requestAnimationFrame(draw);
    this.stopFlat = () => { cancelAnimationFrame(frame); resize.disconnect(); };
  }

  /** His pictures cut up, once they have all arrived. */
  private open(): typeof this.pictures {
    if (!this.pictures && [this.king, this.arms, this.gate, this.dais, this.eclipse].every(i => i.naturalWidth)) {
      this.pictures = { dais: wholeCut(this.dais), eclipse: wholeCut(this.eclipse),
        king: Array.from({ length: 48 }, (_, i) => ({ image: this.king, x: i % 8 * 256, y: Math.floor(i / 8) * 256, w: 256, h: 256 })) };
    }
    return this.pictures;
  }
  private cuts(): Cut[] {
    const p = this.open();
    return p ? [p.dais, p.eclipse, ...p.king, gateCut(this.gate, false), gateCut(this.gate, true),
      ...[0, 1, 2, 3].flatMap(k => [armStamp(this.arms, k, false), armStamp(this.arms, k, true)])] : [];
  }

  paint(back: Ink & Sheet, front: Ink & Sheet, height: number): boolean {
    const pictures = this.open();
    if (!pictures) return false;
    const now = performance.now(), b = this.board();
    if (this.defeated()) this.deathAt ??= now;
    else this.deathAt = undefined;
    const t = b.ultimate() && this.last >= 0 ? this.last : visualGameClock(this.time(), b.alpha()?.() ?? 1, b.gameStep() * b.speed());
    if (this.lastHeight !== height) this.stale = true;
    this.lastHeight = height;
    if (this.last === t && !this.stale && (this.deathAt === undefined || now - this.deathAt > 1200)) return false;
    this.last = t;
    this.stale = false;
    back.clear();
    front.clear();
    this.draw(back, front, pictures, t, height, this.deathAt === undefined ? -1 : now - this.deathAt);
    return true;
  }

  private point(u: UnitView): Point {
    const p = this.board().actorCenter(u.id);
    return { x: (p?.x ?? u.c + 0.5) * 104.5, y: ((p?.y ?? u.r + 2.48) + this.sky()) * 104.5 };
  }
  private draw(g: Ink, fg: Ink, { king, dais, eclipse }: NonNullable<typeof this.pictures>, t: number, height: number, death: number) {
    const elapsed = t - this.phaseAt(),
      phase = this.phaseAt() >= 0 && elapsed >= 1.5 ? 1 : 0;
    // Only the two ground anchors participate in combat. The king and his whole
    // support float as one prop, with a clear gap above both target silhouettes.
    const base = (this.sky() + 1.51) * 104.5 + Math.sin(t * 1.8) * 5;
    const size = Math.min(323, base - height * .088 - 29);
    const kingX = 1410,
      kingY = base - size * 0.96;
    const waking = this.phaseAt() >= 0 && death < 0;
    const heart = base - size * 0.43;
    this.vault(g, t, height, !!phase);
    // the burst goes off behind his platform
    if (waking) strip(g, 'rg14-awaken-back', kingX, heart, elapsed - 1.5);
    this.court(g, dais, t, base, kingX, !!phase, waking ? ease((elapsed - 1.78) / .55) : 0);
    if (waking) {
      glow(g, kingX, base - size * 0.51, size * 0.72, '#ef0037', 0.26 * ease((elapsed - 1.5) / .4));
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
    g.picture(king[row * 8 + frame], kingX - size / 2, kingY, size, size);
    if (death >= 0) {
      for (const stone of this.board().units()) {
        if (!stone.seal || this.shattered.has(stone.id)) continue;
        const p = this.point(stone);
        strip(fg, 'rg14-break-gold', p.x, p.y + 44, death / 1000);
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
      strip(fg, 'rg14-awaken-front', kingX, heart, elapsed - 1.5);
    }
    const units = this.board().units();
    if (this.phaseAt() < 0 && t < .1) {
      this.shattered.clear();
      this.landings = [];
      this.sealed = undefined;
    }
    for (const stone of units) {
      if (!stone.seal) continue;
      const p = this.point(stone);
      const metal = stone.seal.energy ? 'gold' : 'ruby';
      if (!stone.seal.remaining || (stone.seal.energy && elapsed < 1.25)) {
        if (!this.shattered.has(stone.id)) this.shattered.set(stone.id, t);
        const age = t - this.shattered.get(stone.id)!;
        if (age < 1.05) {
          strip(fg, `rg14-break-${metal}`, p.x, p.y + 44, age);
        }
        continue;
      }
      this.shattered.delete(stone.id);
      if (stone.seal.energy) {
        strip(fg, 'rg14-muzzle', p.x, p.y - 31, elapsed - 1.62, { scale: 1.5 });
        for (let i = 0; i < 20; i++) {
          const q = (i * .618 + t * .43) % 1;
          const a = i * 2.4 + q * 5;
          glow(fg, p.x + Math.cos(a) * 43, p.y + 30 - 183 * q, 4 + 5 * Math.sin(q * Math.PI), '#ffba28', Math.sin(q * Math.PI));
        }
      }
      strip(g, `rg14-base-${metal}`, p.x, p.y + 44, t, { loop: true, scale: .80 });
      const age = t - this.hurtAt();
      if (stone.id === this.struckSeal() && age >= 0 && age < 0.32) {
        strip(fg, 'rg14-muzzle', p.x, p.y - 28, age, { scale: .62, alpha: .85 });
      }
    }
    const v = this.volley();
    // Cast speed can change during the warning. Use the live cast gauge until
    // skillActivated sets the actual impact time, including slowed casts.
    const cast = this.cast();
    const delta = v ? (!v.hits && cast && v.kind !== 'blade' ? v.duration * cast.pct / 100 : t - v.start) : 0;
    if (v?.barrage) {
      if (delta - v.duration < barrageLength(v.barrage)) {
        skyBarrage(g, fg, eclipse, this.gate, this.arms, gates.slice(0, phase ? 8 : 4),
          v.barrage, delta, v.duration, t, height, this.sky(), !!phase);
        this.drawLandings(g, fg, t);
        return;
      }
    }
    const active = v && !v.barrage && delta >= 0 && delta < v.duration + 0.46 ? v : null;
    const rain = active?.kind === 'rain',
      lance = active?.kind === 'lance';
    const count = phase ? 8 : 4;
    const focus = lance ? 1 : Math.floor((active?.start ?? 0) * 3) % count;
    const homes = gates.slice(0, count).map(([x, level], i): Point => ({ x, y: height * level + Math.sin(t * 1.7 + i) * 6 }));
    // Resolve contacts once. A fallen target shouldn't redirect a projectile to the next living ally.
    let targets: Point[] = [], shots: Shot[] = [];
    if (active) {
      if (this.contact?.volley === active) ({ points: targets, shots } = this.contact);
      else {
        targets = units
          .filter(
            (u) =>
              u.side !== 'enemy' &&
              (active.hits ? active.hits.includes(u.id) : rain ? u.alive : u.id === active.target),
          )
          .map((u) => this.point(u));
        shots = rain ? rainShots(targets, count, active.start)
          : targets.slice(0, 1).map(p => ({ gate: focus, to: lance ? { x: p.x, y: p.y + FEET } : p, offset: 0 }));
        if (delta >= active.duration) {
          this.contact = { volley: active, points: targets, shots };
          this.arrive(active, targets, shots, homes, active.start + delta);
        }
      }
    } else this.contact = undefined;
    const progress = active ? clamp(delta / active.duration) : 0;
    if (active && active.kind !== 'blade' && progress < 1) this.sealed = { points: targets, progress, rain, at: t };
    const fading = this.sealed ? clamp((t - this.sealed.at) / .26) : 1;
    if (this.sealed && fading < 1 && t >= this.sealed.at) {
      const { points, progress, rain } = this.sealed;
      for (const p of points) sentence(g, fg, p, progress, rain, ease(progress * 12) * (1 - fading));
    }
    const clock = active ? active.start + delta : t;
    homes.forEach((origin, i) => {
      const [x, , k] = gates[i];
      const spawn = i < 4 ? 1 : ease((elapsed - 1.72 - (i - 4) * 0.09) / 0.34);
      if (i > 3 && waking) strip(g, 'rg14-muzzle', x, origin.y, elapsed - 1.68 - (i - 4) * .09, { scale: .8 });
      if (!spawn) return;
      const aim = targets.length && (rain || i === focus) ? targets[i % targets.length] : null;
      const charge = aim && active ? ease(delta / 0.31) * ease((active.duration + 0.35 - delta) / 0.55) : 0;
      const fired = active && targets.length > 0 && active.kind === 'blade' && i === focus;
      const afterHit = active ? delta - active.duration : 0;
      // The actual weapon exits; its empty gate collapses and reopens before the recall.
      const gateScale = fired ? 1 - .85 * ease((afterHit + .43) / .36) + .85 * ease(afterHit / .23) : 1;
      // The gate of the lance keeps growing while he passes sentence.
      const swell = lance && i === focus ? 34 * charge * (.35 + .65 * progress) : 9 * charge;
      const radius = (53 + Math.sin(t * 2 + i) * 2 + swell) * spawn * gateScale;
      if (lance && i === focus) strip(g, 'rg14-corona', x, origin.y, t, { scale: (radius - 6) / 131, alpha: charge * (.35 + .65 * progress), loop: true });
      portal(g, this.gate, x, origin.y, radius, t * (i % 2 ? -1 : 1) + i, charge, !!phase || rain);
      if (active) strip(g, 'rg14-muzzle', x, origin.y, aim ? afterHit + (rain ? .80 - (i % 8) * .03 : lance ? .60 : .50) : -1, { scale: lance ? 1.45 : rain ? .85 : .72 });
      if (fired && afterHit >= -.52) {
        if (afterHit >= 0) recall(g, fg, this.arms, k, origin, targets[0], afterHit);
        return;
      }
      if (lance && i === focus && afterHit >= -.62 && afterHit < .3) return;
      const dx = mix(-.58, aim ? (aim.x - x) / Math.max(1, aim.y - origin.y) : 0, charge);
      const a = Math.atan2(1, dx) + Math.sin(t * 1.45 + i) * .062;
      const length = (107 + charge * (lance ? 62 * progress + 15 : 15)) * spawn;
      const d = length * (.57 - .15 * charge);
      weapon(g, this.arms, k, { x: x + Math.cos(a) * d, y: origin.y + Math.sin(a) * d },
        Math.cos(a), Math.sin(a), length, charge);
    });
    if (active) for (const shot of shots) launch(fg, this.arms, gates[shot.gate][2], homes[shot.gate], shot, active, clock);
    this.drawLandings(g, fg, t);
  }

  /** The volley has hit: from here on its impacts live by themselves, whatever he does next. */
  private arrive(v: Volley, targets: Point[], shots: Shot[], homes: Point[], now: number): void {
    const at = v.start + v.duration;
    if (now - at > .5) return;
    if (v.kind === 'blade') {
      for (const p of targets.slice(0, 1)) this.landings.push({ name: 'cut', x: p.x, y: p.y + FEET, at });
      return;
    }
    shots.forEach((shot, i) => {
      const own = i < targets.length, end = flightPath(v.kind, homes[shot.gate], shot.to).slope(1);
      const size = Math.hypot(end.x, end.y) || 1;
      this.landings.push({
        name: v.kind === 'lance' ? 'lance-fall' : own ? 'doom-fall' : 'cut', x: shot.to.x, y: shot.to.y, at: at + shot.offset,
        scale: own ? 1 : .72,
        arm: { k: gates[shot.gate][2], dx: end.x / size, dy: end.y / size, length: armLength(v.kind) * (own ? 1 : .84), hold: v.kind === 'lance' ? .62 : .26 + shot.offset },
      });
    });
  }
  private drawLandings(g: Ink, fg: Ink, t: number): void {
    if (!this.landings.length) return;
    this.landings = this.landings.filter(l => land(g, fg, this.arms, l, t));
  }

  private vault(g: Ink, t: number, height: number, phase: boolean) {
    const floor = (this.sky() + 2.32) * 104.5;
    const yScale = floor / 498;
    // Furnace light, the ruby lock and their reflections follow the two painted planes.
    const pulse = .45 + .22 * Math.sin(t * (phase ? 4 : 1.8));
    glow(g, 454, 327 * yScale, 85, '#f90032', pulse);
    for (const [x, y, r] of [[953, 331, 74], [1656, 343, 53], [98, 315, 40], [794, 366, 34]]) {
      const f = .44 + .08 * Math.sin(t * 9 + x) + .05 * Math.sin(t * 21 + y);
      glow(g, x, y * yScale, r, '#ff751d', f);
      g.save();
      g.translate(x, floor + .12 * (height - floor));
      g.scale(.6, 2.1);
      glow(g, 0, 0, r, '#ff6f23', f * .32);
      g.restore();
    }
    for (let i = 0; i < 65; i++) {
      const q = (t * (.08 + .02 * (i % 4)) + .618 * i) % 1;
      const spark = i < 22;
      const x = spark ? 953 + Math.sin(7 * i + q * 4) * (12 + q * 21)
        : 1096 - q * 223 + Math.sin(5 * i + q) * 73;
      const y = spark ? 335 - 128 * q : 22 + 394 * q;
      g.stamp('mote', x, y * yScale, .75 + .42 * (i % 3), spark ? 2.7 : 1.4, spark ? '#ffba45' : '#abcfff', Math.sin(Math.PI * q) * (spark ? .92 : .57), .48);
    }
  }

  private court(g: Ink, dais: Cut, t: number, base: number, x: number, phase: boolean, mane: number) {
    const hue = phase ? '#ff204d' : '#ffc65d';
    const haloY = base - 145;
    glow(g, x, haloY, 290, hue, phase ? .24 : .5);
    // awake, he wears the fire of the vault like a lion's mane
    if (mane > 0) strip(g, 'rg14-corona', x, haloY, t, { scale: 1.06 * (.55 + .45 * mane), alpha: .92 * mane, loop: true });
    // the golden mane, a little larger once he stands up
    stripFrame(g, 'rg14-aureole', 0, x, haloY, { scale: 1 + .10 * mane, turn: t * .075 });
    g.picture(dais, x - 239, base - 51, 478, 207);
    glow(g, x, base + 58, 33 + 5 * Math.sin(t * 3), '#ff1439', .82);
    // Gold motes feed the winged platform from its ground anchors.
    for (const stone of this.board().units()) {
      if (!stone.seal?.remaining) continue;
      const p = this.point(stone);
      for (let j = 0; j < 26; j++) {
        const q = (j * .618 + t * .45) % 1;
        const a = j * 2.4 + q * 4;
        const px = mix(p.x, x, q ** 2) + Math.cos(a) * 24;
        const py = mix(p.y - 100, base + 55, q) + 12 * Math.sin(a);
        glow(g, px, py, j % 3 ? 4 : 8, hue, Math.sin(Math.PI * q));
      }
    }
  }
  private aura(g: Ink, t: number, size: number, x: number, y: number, front: boolean) {
    g.save();
    g.translate(x, y);
    g.scale(size / 256, size / 256);
    // first all the light, then the embers in it: two draws instead of one for every ember
    for (const core of [false, true]) for (let i = 0; i < 76; i++) {
      // not the golden ratio again: together with the golden angle below every ember would sit on one line
      const rise = (t * (0.26 + 0.035 * (i % 5)) + i * 0.7548) % 1;
      const a = t * 1.65 + i * 2.4 + rise * 4, side = Math.sin(a);
      if (side > 0 !== front) continue;
      const px = Math.cos(a) * (98 - 26 * rise),
        py = 222 - rise * 201 + side * 18;
      const strength = Math.sin(rise * Math.PI);
      if (core) g.stamp('mote', px, py, 1.5, 3.4, i % 4 ? '#ff3146' : '#ffea8e', strength, 0.6 * side, true);
      else glow(g, px, py, 11, i % 4 ? '#e80029' : '#ff651e', strength * 0.74);
    }
    g.restore();
  }
}
