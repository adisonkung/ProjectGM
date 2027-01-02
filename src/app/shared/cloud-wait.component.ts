import { ChangeDetectionStrategy, Component, computed, DestroyRef, effect, ElementRef, inject, signal, viewChild } from '@angular/core';
import { CloudService } from '../core/services/cloud.service';
import { SaveService } from '../core/services/save.service';

/** an answer that takes longer is explained, and the player may go on without it */
const LATE = 6000;

/**
 * The player asked for something only the server can tell (a summon, a craft …). Until it answers nothing else can be tapped: mostly a
 * blink that nobody sees, after a moment a turning ring, later a word and a way out. A native dialog, to lie over the windows of the pages.
 */
@Component({
  selector: 'app-cloud-wait',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <dialog #box data-sfx="none" aria-label="รอคำตอบจากเซิร์ฟเวอร์" (cancel)="$event.preventDefault()">
      <i class="ring" aria-hidden="true"></i>
      <div aria-live="polite">
        @if (away()) { <p><b>ต่อเซิร์ฟเวอร์ไม่ได้</b> กำลังลองใหม่</p> } @else if (late()) { <p>เซิร์ฟเวอร์ตอบช้ากว่าปกติ</p> }
      </div>
      @if (away() || late()) { <button type="button" (click)="save.giveUp()">ไม่รอแล้ว</button> }
    </dialog>
  `,
  styleUrl: './cloud-wait.component.scss',
})
export class CloudWaitComponent {
  readonly save = inject(SaveService);
  private readonly cloud = inject(CloudService);
  private readonly box = viewChild.required<ElementRef<HTMLDialogElement>>('box');
  readonly late = signal(false);
  readonly away = computed(() => this.cloud.status() === 'away' || this.cloud.sync() === 'waiting');

  constructor() {
    let timer = 0;
    effect(() => {
      const on = this.save.waiting(), box = this.box().nativeElement;
      clearTimeout(timer);
      this.late.set(false);
      if (on) { if (!box.open) box.showModal(); timer = window.setTimeout(() => this.late.set(true), LATE); }
      else if (box.open) box.close();
    });
    // a sign-in is needed, or a newer game: no answer will come before that
    effect(() => { const s = this.cloud.status(); if (s === 'out' || s === 'stale') this.save.giveUp(); });
    inject(DestroyRef).onDestroy(() => clearTimeout(timer));
  }
}
