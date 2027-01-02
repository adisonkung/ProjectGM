import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { Router } from '@angular/router';
import { CloudService } from '../core/services/cloud.service';

/** The save lives on the server alone, so the player hears about it when the last changes are not up there. */
@Component({
  selector: 'app-cloud-notice',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <p role="status">
      @switch (kind()) {
        @case ('out') { <span>ต้องใส่รหัสเชิญอีกครั้ง ก่อนบันทึกต่อได้</span><button type="button" (click)="enter()">ใส่รหัส</button> }
        @case ('stale') { <span>มีเกมเวอร์ชันใหม่ โหลดเกมใหม่ก่อนเล่นต่อ</span><button type="button" (click)="reload()">โหลดเกมใหม่</button> }
        @default { <span><b>ต่อเซิร์ฟเวอร์ไม่ได้</b> ที่เพิ่งเล่นยังไม่ถูกบันทึก อย่าเพิ่งปิดเกม</span><button type="button" [disabled]="busy()" (click)="retry()">{{ busy() ? 'กำลังลอง…' : 'ลองใหม่' }}</button> }
      }
    </p>
  `,
  styleUrl: './cloud-notice.component.scss',
})
export class CloudNoticeComponent {
  private readonly cloud = inject(CloudService);
  private readonly router = inject(Router);
  readonly kind = input.required<'unsaved' | 'out' | 'stale'>();
  readonly busy = signal(false);

  async retry(): Promise<void> { this.busy.set(true); await this.cloud.retry(); this.busy.set(false); }
  /** what was played stays in this page and goes up after the sign-in */
  enter(): void { void this.router.navigateByUrl('/'); }
  reload(): void { location.reload(); }
}
