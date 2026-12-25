import { Component, ElementRef, HostListener, effect, inject, viewChild } from '@angular/core';
import { GameViewport } from './core/game-viewport';

@Component({
  selector: 'app-landscape-guard',
  template: `
    <dialog #prompt aria-labelledby="rotate-title" aria-describedby="rotate-body" (cancel)="$event.preventDefault()" (keydown)="$event.stopPropagation()">
      <div class="rotate-card">
        <img src="/small/ui/branding/eldervane-wordmark-champagne.webp" alt="Eldervane">
        <svg viewBox="0 0 120 102" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true">
          <g class="phone"><rect x="39" y="13" width="42" height="76" rx="8"/><path d="M53 20h14M55 82h10"/></g>
          <path d="M12 49A48 48 0 0 1 47 5M33 3l14 2-7 13M108 53a48 48 0 0 1-35 44m14 2-14-2 7-13"/>
        </svg>
        <h1 id="rotate-title">หมุนจอเป็นแนวนอน</h1>
        <p id="rotate-body">หมุนอุปกรณ์เพื่อเล่นต่อ<br>หากจอไม่หมุน ให้ปิดล็อกการหมุนหน้าจอ</p>
        @if (viewport.fullscreenAvailable && !attempted) {
          <button type="button" (click)="enter()">เล่นเต็มจอ</button>
        }
      </div>
    </dialog>
  `,
  styleUrl: './landscape-guard.component.scss',
})
export class LandscapeGuardComponent {
  readonly viewport = inject(GameViewport);
  readonly prompt = viewChild<ElementRef<HTMLDialogElement>>('prompt');
  attempted = false;

  constructor() {
    // A native modal also covers a bag or confirmation dialog already in the top layer.
    effect(() => {
      const el = this.prompt()?.nativeElement;
      if (!el) return;
      if (this.viewport.portrait()) {
        if (!el.open) el.showModal();
      } else {
        if (el.open) el.close();
        this.attempted = false;
      }
    });
  }

  enter(): void {
    this.attempted = true;
    void this.viewport.landscape(true);
  }

  // Installed web apps may permit rotation locking without entering fullscreen.
  private triedLock = false;
  @HostListener('document:pointerdown', ['$event'])
  onTouch(event: PointerEvent): void {
    if (this.triedLock || event.pointerType !== 'touch' || this.viewport.portrait()) return;
    this.triedLock = true;
    void this.viewport.landscape();
  }

  @HostListener('document:fullscreenchange')
  onFullscreen(): void {
    if (document.fullscreenElement) void this.viewport.landscape();
  }
}
