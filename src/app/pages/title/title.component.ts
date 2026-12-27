import { AfterViewInit, ChangeDetectionStrategy, Component, ElementRef, HostListener, NgZone, OnDestroy, inject, signal, viewChild } from '@angular/core';
import { Router } from '@angular/router';
import { GameViewport } from '../../core/game-viewport';
import { AccountService } from '../../core/services/account.service';
import { PageLoader } from '../../loading/page-loader.service';
import { createTitleScene } from './title-scene';

async function artwork(url: string): Promise<HTMLImageElement> {
  const image = new Image();
  image.src = url;
  await image.decode();
  return image;
}

@Component({
  selector: 'app-title',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './title.component.html',
  styleUrl: './title.component.scss',
})
export class TitleComponent implements AfterViewInit, OnDestroy {
  readonly viewport = inject(GameViewport);
  private readonly loader = inject(PageLoader);
  private readonly router = inject(Router);
  private readonly account = inject(AccountService);
  private readonly zone = inject(NgZone);
  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private readonly reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  readonly fadeMs = this.reduced ? 280 : 1120;
  readonly fullscreen = signal(!!document.fullscreenElement);
  readonly ready = signal(false);
  readonly leaving = signal(false);
  readonly fallback = signal(false);
  readonly playing = signal(false);

  private scene?: ReturnType<typeof createTitleScene>;
  private music?: HTMLAudioElement;
  private destroyed = false;
  private active = false;
  private frame = 0;
  private elapsed = this.reduced ? 6 : 0;
  private last = 0;
  private pose = 0;
  private readonly pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  private departure?: ReturnType<typeof setTimeout>;
  private fadeFrame = 0;

  ngAfterViewInit(): void {
    this.zone.runOutsideAngular(() => {
      this.loader.hold(this.prepare());
      void this.loader.opened().then(() => {
        if (this.destroyed) return;
        this.active = true;
        if (!this.scene) this.showStill();
        this.sync();
      });
    });
  }

  private async prepare(): Promise<void> {
    try {
      const [sky, veil, aren, title] = await Promise.all([
        artwork('/title/sky.webp'), artwork('/title/veil.webp'), artwork('/title/aren.webp'),
        artwork('/ui/branding/eldervane-wordmark-champagne.webp'),
        document.fonts.load('600 40px "Eldervane Summon Serif"', 'แตะเพื่อเริ่มเกม'),
      ]);
      if (this.destroyed || this.fallback()) return;
      this.scene = createTitleScene(this.canvas().nativeElement, { sky, veil, aren, title }, this.reduced);
    } catch {
      // A missing layer, font or GPU resource must never lock the player out.
      if (!this.destroyed) this.showStill();
    }
  }

  private showStill(): void {
    this.fallback.set(true);
    this.ready.set(true);
  }

  @HostListener('window:resize')
  @HostListener('document:visibilitychange')
  sync(): void {
    cancelAnimationFrame(this.frame);
    if (!this.active || this.destroyed) return;
    const { width, height } = this.canvas().nativeElement.getBoundingClientRect();
    if (document.hidden || !height || width < height) {
      this.music?.pause();
      return;
    }
    if (this.playing() && !this.leaving() && this.music?.paused) this.resumeMusic();
    if (!this.scene) return;
    this.scene.resize(width, height);
    this.last = 0;
    this.zone.runOutsideAngular(() => this.frame = requestAnimationFrame(this.render));
  }

  private readonly render = (now: number): void => {
    if (!this.scene || this.destroyed) return;
    const delta = this.last ? Math.min(100, now - this.last) : 0;
    this.last = now;
    if (!this.reduced) this.elapsed += delta / 1000;
    const p = this.pointer;
    if (!this.leaving()) {
      this.pose = this.elapsed;
      const ease = 1 - Math.exp(-delta * .004);
      p.x += ease * (p.tx - p.x);
      p.y += ease * (p.ty - p.y);
    }
    this.scene.draw(this.elapsed, this.pose, p.x, p.y);
    if (!this.ready() && this.elapsed >= 2.84) this.ready.set(true);
    if (!this.reduced) this.frame = requestAnimationFrame(this.render);
  };

  point(event: PointerEvent): void {
    if (this.reduced || event.pointerType === 'touch' || this.leaving()) return;
    this.pointer.tx = event.clientX / innerWidth * 2 - 1;
    this.pointer.ty = event.clientY / innerHeight * 2 - 1;
  }

  start(): void {
    if (!this.active || this.leaving() || this.viewport.portrait()) return;
    if (!this.ready()) {
      this.elapsed = 4.6; // A first tap during the opening skips to the logo.
      this.ready.set(true);
      return;
    }
    this.leaving.set(true);
    this.fadeMusic();
    this.departure = setTimeout(() => {
      cancelAnimationFrame(this.frame);
      this.music?.pause();
      const path = this.account.needsName() ? '/welcome' : '/home';
      // Let the shared guard cover both routes and wait for the actual page assets.
      void this.router.navigateByUrl(path, { replaceUrl: true }).catch(() => false).then(entered => {
        if (entered || this.destroyed || this.loader.phase() === 'failed') return;
        this.leaving.set(false);
        this.sync();
      });
    }, this.fadeMs);
  }

  private fadeMusic(): void {
    const music = this.music;
    if (!music || music.paused) return;
    const began = performance.now();
    const fade = (now: number) => {
      const f = Math.max(0, Math.min(1, (now - began) / this.fadeMs));
      music.volume = .64 * (1 - f * f * (3 - 2 * f));
      if (f < 1) this.fadeFrame = requestAnimationFrame(fade);
    };
    this.zone.runOutsideAngular(() => this.fadeFrame = requestAnimationFrame(fade));
  }

  toggleMusic(): void {
    if (this.playing()) {
      this.music?.pause();
      this.playing.set(false);
    } else {
      this.music ??= new Audio('/title/overture.mp3');
      this.music.loop = true;
      this.music.volume = .64;
      this.resumeMusic();
    }
  }

  private resumeMusic(): void {
    this.playing.set(true);
    void this.music?.play().catch(() => this.playing.set(false));
  }

  @HostListener('document:fullscreenchange')
  onFullscreen(): void {
    this.fullscreen.set(!!document.fullscreenElement);
  }

  toggleFullscreen(): void {
    if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
    else void this.viewport.landscape(true);
  }

  ngOnDestroy(): void {
    this.destroyed = true;
    clearTimeout(this.departure);
    cancelAnimationFrame(this.fadeFrame);
    cancelAnimationFrame(this.frame);
    this.music?.pause();
    this.scene?.dispose();
  }
}
