import { fxPivot, fxPoseAt } from '../render/fx-clip';
import { FxTrack } from '../../core/models/fx';
import type { OutwardPose } from '../render/fx-anchor';
import { Component, DestroyRef, ElementRef, afterNextRender, computed, inject, input, viewChild } from '@angular/core';
import { gridPosition, spriteUrl, stripGrid } from '../../core/data/sprite-files';
import { FX, FX_SCALE, PX_TO_CELL } from '../../core/data/sprites';

/** เล่นเอฟเฟกต์สกิลหนึ่งรอบแล้วหายไป (ผู้เรียกลบออกจากรายการเองตาม fxDuration) */
@Component({
  selector: 'app-fx-sprite',
  template: `<div #el class="fx" [style.background-image]="'url(' + url() + ')'"
    [style.background-size]="grid().cols * 100 + '% ' + grid().rows * 100 + '%'" [style.width.%]="(def().fitCells ? def().fitCells! * 100 * scale() : def().w * pxToCell * (def().scale ?? 1) * fxScale * scale()) * stretch()"
    [style.height.%]="def().fitRows != null ? def().fitRows! * 100 : null"
    [style.aspect-ratio]="def().w * stretch() + ' / ' + def().h" [style.left]="'calc(50% + ' + (offset()?.[0] ?? def().dx ?? 0) * (flip() ? -1 : 1) + '%)'"
    [style.top]="'calc(50% + ' + (offset()?.[1] ?? def().dy ?? 0) + '%)'" [style.transform-origin]="origin()" [class.pixelated]="!!def().pixelated || !!track()" [class.add]="def().blend === 'add' || additive()"
    [style.transform]="'translate(' + -pivot()[0] * 100 + '%, ' + -pivot()[1] * 100 + '%) rotate(' + angle() + 'deg)' + (flip() !== !!def().mirror ? ' scaleX(-1)' : '')"></div>`,
  styles: `
    :host { position: absolute; inset: 0; pointer-events: none; }
    .fx { position: absolute; background-repeat: no-repeat; opacity: 0; }
    .pixelated { image-rendering: pixelated; }
    .add { mix-blend-mode: plus-lighter; }
  `,
})
export class FxSpriteComponent {
  readonly name = input.required<string>();
  readonly instanceId = input(0);
  readonly role = input('');
  /** ทิศทาง (องศา) สำหรับเอฟเฟกต์ที่พุ่ง; 0 = หันขวา */
  readonly angle = input(0);
  readonly speed = input(1);
  /** A combat field owns this instance's lifetime; repeat without a wall-clock end. */
  readonly loop = input(false);
  readonly delayMs = input(0);
  readonly scale = input(1);
  /** width-only multiplier (a stretched tether, FxDef.span) */
  readonly stretch = input(1);
  readonly track = input<FxTrack | undefined>();
  readonly additive = input(false);
  /** ผู้ใช้หันซ้าย: กลับภาพและค่า dx (ใช้กับเอฟเฟกต์ที่ตัวเอง) */
  readonly flip = input(false);
  /** resolved [dx, dy] (owner anchor + FX offset, `fxOffset()`); default = the FX's own dx / dy */
  readonly offset = input<[number, number] | undefined>(undefined);

  readonly el = viewChild.required<ElementRef<HTMLElement>>('el');
  readonly def = computed(() => FX[this.name()]);
  /** anchor point inside the frame (default centre): sits on dx/dy, flip / rotate turn around it */
  readonly pivot = computed(() => this.def().pivot ?? [0.5, 0.5]);
  /** frames in the file (a segment of a longer strip plays frames from → from + frames − 1) */
  readonly strip = computed(() => this.def().stripFrames ?? this.def().frames);
  /** frame layout in the served file (long strips are re-packed into grids — core/data/sprite-files.ts) */
  readonly grid = computed(() => stripGrid(this.def().file, this.strip()));
  readonly url = computed(() => spriteUrl(this.def().file));
  readonly origin = computed(() => `${this.pivot()[0] * 100}% ${this.pivot()[1] * 100}%`);
  readonly pxToCell = PX_TO_CELL;
  readonly fxScale = FX_SCALE;
  private readonly host = inject(ElementRef);
  private readonly destroyRef = inject(DestroyRef);
  private delay(): number {
    return ((this.def().delayMs ?? 0) + this.delayMs()) / this.speed();
  }

  private trackFrame = -1;

  /** Same pure sampler as Pixi. Board game time already includes pause, hit-stop and speed. */
  drawTrack(elapsedMs: number, outward?: OutwardPose): void {
    const track = this.track();
    if (!track && !this.def().syncFrames) return;
    const d = this.def(), el = this.el().nativeElement;
    const pose = fxPoseAt(d, (elapsedMs - this.delayMs()) / 1000, this.loop(), track);
    if (this.trackFrame !== pose.frame) {
      el.style.backgroundPosition = gridPosition(pose.frame, this.grid());
      this.trackFrame = pose.frame;
    }
    const alpha = String(Math.round(pose.alpha * 1e5) / 1e5);
    if (el.style.opacity !== alpha) el.style.opacity = alpha;
    if (!track) return; // Paired atlas layers only need frame and alpha. The template owns their pivot.
    const flip = outward && this.role() !== 'trail' ? outward.flip : this.flip();
    const left = `${Math.round((50 + ((this.offset()?.[0] ?? d.dx ?? 0) + (pose.dx ?? 0)) * (flip ? -1 : 1)) * 1e5) / 1e5}%`;
    const top = `${Math.round((50 + (this.offset()?.[1] ?? d.dy ?? 0) + (pose.dy ?? 0) * (outward?.dySign ?? 1)) * 1e5) / 1e5}%`;
    const scale = String(Math.round((pose.scale ?? 1) * 1e5) / 1e5);
    if (el.style.left !== left) el.style.left = left;
    if (el.style.top !== top) el.style.top = top;
    if (el.style.scale !== scale) el.style.scale = scale;
    if (track.reveal) el.style.clipPath = `inset(0 ${(1-(pose.reveal ?? 1))*100}% 0 0)`;
    if (outward || d.ground) {
      const pivot=fxPivot(d,pose.frame);
      el.style.transformOrigin = `${pivot[0]*100}% ${pivot[1]*100}%`;
      const angle = this.role() === 'trail' && outward ? outward.angle : this.angle();
      el.style.transform = `translate(${-pivot[0]*100}%, ${-pivot[1]*100}%) rotate(${angle}deg)${flip !== !!d.mirror ? ' scaleX(-1)' : ''}`;
    }
  }

  constructor() {
    afterNextRender(() => {
      if ((this.host.nativeElement as HTMLElement).closest('.px')) return; // the Pixi layer plays it
      const d = this.def();
      const g = this.grid();
      const from = d.from ?? 0;
      const opacity = d.opacity ?? 1;
      const frame = (i: number): Keyframe => {
        const pose: Keyframe = { backgroundPosition: gridPosition(i, g) };
        if (d.ground) {
          const [x, y] = fxPivot(d, i).map(p => p * 100);
          pose['transformOrigin'] = `${x}% ${y}%`;
          pose['transform'] = `translate(${-x}%, ${-y}%) rotate(${this.angle()}deg)${this.flip() !== !!d.mirror ? ' scaleX(-1)' : ''}`;
        }
        return pose;
      };
      // Scripted layers are sampled by the existing board clock, not independent wall-clock animations.
      if (this.track() || d.syncFrames) return;
      // one keyframe per frame held for frameMs (steps(1, end)) — a strip or a re-packed grid alike
      // delayMs: hidden (base opacity 0) until it starts
      // repeat > 1 = a looping field: the strip plays `repeat` times back to back (then the optional fade-out)
      const k: Keyframe[] = Array.from({ length: d.frames }, (_, i) => ({ offset: i / d.frames, easing: 'steps(1, end)', ...frame(from + i), opacity }));
      k.push({ offset: 1, ...frame(from + d.frames - 1), opacity });
      const animation = this.el().nativeElement.animate(k, {
        duration: (d.frames * d.frameMs) / this.speed(),
        iterations: this.loop() ? Infinity : Math.max(1, d.repeat ?? 1),
        delay: this.delay(),
        fill: 'none',
      });
      if (this.loop()) this.destroyRef.onDestroy(() => animation.cancel());
      // release-and-vanish FX: the last (peak) frame stays and fades out over fadeOutMs instead of collapsing
      if (d.fadeOutMs && !this.loop()) {
        const play = (d.frames * d.frameMs * (d.repeat ?? 1)) / this.speed();
        const total = fxDuration(this.name(), this.speed()) + this.delayMs() / this.speed();
        this.el().nativeElement.animate(
          [
            { ...frame(from + d.frames - 1), opacity, offset: 0 },
            { ...frame(from + d.frames - 1), opacity: 0, offset: 1 },
          ],
          { duration: total - this.delay() - play, delay: this.delay() + play, easing: 'ease-in', fill: 'none' },
        );
      }
    });
  }
}

export function fxDuration(name: string, speed = 1): number {
  const d = FX[name];
  return d ? ((d.delayMs ?? 0) + d.frames * d.frameMs * (d.repeat ?? 1) + (d.fadeOutMs ?? 0)) / speed : 0;
}
