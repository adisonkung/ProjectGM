import { sceneArt } from '../../core/data/small-art';
import { AfterViewInit, ChangeDetectionStrategy, Component, ElementRef, HostListener, NgZone, OnDestroy, computed, effect, inject, signal, untracked, viewChild } from '@angular/core';
import { Router } from '@angular/router';
import { GameViewport } from '../../core/game-viewport';
import { AccountService } from '../../core/services/account.service';
import { CloudService } from '../../core/services/cloud.service';
import { GoogleService } from '../../core/services/google.service';
import { SoundService } from '../../core/services/sound.service';
import { PageLoader } from '../../loading/page-loader.service';
import { qualityStep, settings } from '../../core/settings';
import { frameDue } from '../../shared/frame-due';
import { FramePace } from '../../shared/frame-pace';
import { LoginPanelComponent } from './login-panel.component';
import { TitleMusic } from './title-music';
import { createTitleScene, LANDED, Prompt, PROMPTS } from './title-scene';

/** resolution of the painting by step of the frame pace */
const SHARP = [1, .8, .64];

async function artwork(url: string): Promise<HTMLImageElement> {
  const image = new Image();
  image.src = url;
  await image.decode();
  return image;
}

@Component({
  selector: 'app-title',
  imports: [LoginPanelComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './title.component.html',
  styleUrl: './title.component.scss',
})
export class TitleComponent implements AfterViewInit, OnDestroy {
  readonly viewport = inject(GameViewport);
  private readonly loader = inject(PageLoader);
  private readonly router = inject(Router);
  private readonly account = inject(AccountService);
  readonly cloud = inject(CloudService);
  private readonly google = inject(GoogleService);
  private readonly zone = inject(NgZone);
  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private readonly reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  readonly fadeMs = this.reduced ? 280 : 1120;
  readonly fullscreen = signal(!!document.fullscreenElement);
  readonly ready = signal(false);
  readonly leaving = signal(false);
  readonly fallback = signal(false);
  readonly playing = signal(false);
  /** the name of the game stands */
  readonly landed = signal(false);
  /** the sign-in is open */
  readonly asking = signal(false);
  /** the server has answered, and nobody may play here yet. The notice about another device comes first. */
  private readonly needs = computed(() => this.cloud.status() !== 'checking' && !this.cloud.mayPlay() && !this.cloud.thrown());
  /** Into the game for whoever is signed in. The way back to the sign-in only after it was closed. Nothing before the server has answered. */
  readonly prompt = computed<Prompt | null>(() => this.cloud.status() === 'checking' || this.cloud.clash() ? null : this.cloud.mayPlay() ? 'play' : this.landed() && !this.asking() ? 'login' : null);
  readonly words = computed(() => { const p = this.prompt(); return p ? PROMPTS[p][0] : ''; });

  private scene?: ReturnType<typeof createTitleScene>;
  private readonly music = new TitleMusic(inject(SoundService), () => this.zone.run(() => this.playing.set(this.music.heard)));
  private destroyed = false;
  private active = false;
  private frame = 0;
  private elapsed = this.reduced ? 6 : 0;
  private last = 0;
  private pose = 0;
  private readonly pace = new FramePace(0, SHARP.length - 1);
  private readonly pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  private departure?: ReturnType<typeof setTimeout>;

  constructor() {
    // the sign-in comes by itself, and goes when somebody is signed in: the game still waits for a tap
    effect(() => { const ask = this.landed() && this.needs(); untracked(() => this.asking.set(ask)); });
    effect(() => { const words = this.prompt(); untracked(() => this.speak(words)); });
  }

  ngAfterViewInit(): void {
    this.zone.runOutsideAngular(() => {
      this.loader.hold(this.prepare());
      void this.loader.opened().then(() => {
        if (this.destroyed) return;
        this.active = true;
        if (this.cloud.taken() || this.google.back()) this.zone.run(() => this.skip());   // sent back here: no opening
        if (!this.scene) this.showStill();
        this.sync();
      });
    });
  }

  private async prepare(): Promise<void> {
    try {
      const [sky, veil, aren, title] = await Promise.all([
        artwork(sceneArt('/title/sky.webp')), artwork('/title/veil.webp'), artwork(sceneArt('/title/aren.webp')),
        artwork('/ui/branding/eldervane-wordmark-champagne.webp'),
        document.fonts.load('600 40px "Eldervane Summon Serif"', PROMPTS.play[0]),
      ]);
      if (this.destroyed || this.fallback()) return;
      this.scene = createTitleScene(this.canvas().nativeElement, { sky, veil, aren, title }, this.reduced);
      this.scene.say(this.prompt());
    } catch {
      // A missing layer, font or GPU resource must never lock the player out.
      if (!this.destroyed) this.showStill();
    }
  }

  private showStill(): void {
    this.fallback.set(true);
    this.ready.set(true);
    this.landed.set(true);
  }

  /** to the end of the opening */
  private skip(): void {
    this.elapsed = Math.max(this.elapsed, 4.6);
    this.ready.set(true);
    this.landed.set(true);
  }

  private speak(words: Prompt | null): void {
    this.scene?.say(words);
    if (this.reduced && this.active) this.scene?.draw(this.elapsed, this.pose, 0, 0);   // nothing else draws again
  }

  @HostListener('window:resize')
  @HostListener('document:visibilitychange')
  sync(): void {
    cancelAnimationFrame(this.frame);
    if (!this.active || this.destroyed) return;
    const { width, height } = this.canvas().nativeElement.getBoundingClientRect();
    if (document.hidden || !height || width < height) {
      this.music.pause();
      return;
    }
    void this.music.play();
    if (!this.scene) return;
    this.scene.resize(width, height, SHARP[qualityStep(this.pace.level, SHARP.length - 1)]);
    this.last = 0;
    this.zone.runOutsideAngular(() => this.frame = requestAnimationFrame(this.render));
  }

  private readonly render = (now: number): void => {
    if (!this.scene || this.destroyed) return;
    if (this.last && !frameDue(now)) { this.frame = requestAnimationFrame(this.render); return; }
    const delta = this.last ? Math.min(100, now - this.last) : 0;
    this.last = now;
    if (delta && settings().quality === 'auto' && this.pace.sample(delta) !== null) this.sharpen();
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
    if (!this.landed() && this.elapsed >= LANDED) this.landed.set(true);
    if (!this.reduced) this.frame = requestAnimationFrame(this.render);
  };

  /** fewer pixels, same picture */
  private sharpen(): void {
    const { width, height } = this.canvas().nativeElement.getBoundingClientRect();
    this.scene?.resize(width, height, SHARP[qualityStep(this.pace.level, SHARP.length - 1)]);
  }

  point(event: PointerEvent): void {
    if (this.reduced || event.pointerType === 'touch' || this.leaving()) return;
    this.pointer.tx = event.clientX / innerWidth * 2 - 1;
    this.pointer.ty = event.clientY / innerHeight * 2 - 1;
  }

  start(): void {
    if (!this.active || this.leaving() || this.viewport.portrait()) return;
    if (!this.ready()) { this.skip(); return; }   // a first tap during the opening
    if (this.cloud.status() === 'checking') { void this.cloud.ready().then(() => { if (!this.destroyed && this.cloud.mayPlay()) this.start(); }); return; }
    if (this.cloud.clash()) return;
    if (!this.cloud.mayPlay()) { this.asking.set(true); return; }
    this.leaving.set(true);
    this.departure = setTimeout(() => {
      cancelAnimationFrame(this.frame);
      const path = this.account.needsName() ? '/welcome' : '/home';
      // Let the shared guard cover both routes and wait for the actual page assets.
      void this.router.navigateByUrl(path, { replaceUrl: true }).catch(() => false).then(entered => {
        if (entered || this.destroyed || this.loader.phase() === 'failed') return;
        this.leaving.set(false);
        this.sync();
      });
    }, this.fadeMs);
  }

  toggleMusic(): void {
    this.music.toggle();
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
    cancelAnimationFrame(this.frame);
    // into the game the song stays with the loading screen and fades when the first page opens
    if (this.leaving()) void this.loader.opened().then(() => this.music.end(1.8));
    else this.music.end(.4);
    this.scene?.dispose();
  }
}
