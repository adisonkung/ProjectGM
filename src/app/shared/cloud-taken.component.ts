import { AfterViewInit, ChangeDetectionStrategy, Component, ElementRef, inject, viewChild } from '@angular/core';
import { Router } from '@angular/router';
import { CloudService } from '../core/services/cloud.service';
import { when } from './when';

/** The same player signed in on another device: this one leaves the game at once, and says why over the title page. */
@Component({
  selector: 'app-cloud-taken',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <dialog #box class="small" role="alertdialog" aria-labelledby="taken-title" aria-describedby="taken-say" (cancel)="$event.preventDefault()">
      <h1 id="taken-title">มีการล็อกอินซ้อน</h1>
      <div id="taken-say">
        <p>บัญชีนี้เข้าเล่นที่เครื่องอื่น{{ why.device && ' (' + why.device + ')' }} เมื่อ {{ when(why.at) }} เครื่องนี้จึงออกจากระบบ</p>
        @if (why.unsaved) { <p>สิ่งที่เพิ่งเล่นในเครื่องนี้และยังไม่ถูกบันทึก จะไม่ถูกเก็บ</p> }
        <p class="when">ถ้าไม่ใช่คุณ ขอรหัสเชิญใหม่จากผู้ดูแล รหัสเดิมจะใช้ไม่ได้ทันที</p>
      </div>
      <button type="button" (click)="cloud.thrown.set(null)">กลับไปหน้าล็อกอิน</button>
    </dialog>
  `,
  styleUrl: './cloud-clash.component.scss',
})
export class CloudTakenComponent implements AfterViewInit {
  readonly cloud = inject(CloudService);
  private readonly router = inject(Router);
  private readonly box = viewChild.required<ElementRef<HTMLDialogElement>>('box');
  readonly why = this.cloud.thrown()!;
  readonly when = when;

  ngAfterViewInit(): void {
    this.box().nativeElement.showModal();
    // the game behind it stops now; its state goes once no page shows it any more
    void this.router.navigateByUrl('/').finally(() => this.cloud.leave());
  }
}
