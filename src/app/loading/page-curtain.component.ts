import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { PageLoader } from './page-loader.service';

/** The loading screen between pages: warm black, one gold ring with the four-point spark, the page's name, a thin bar. */
@Component({
  selector: 'app-page-curtain',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class]': 'loader.phase()', '[class.quiet]': 'loader.quiet()' },
  template: `
    @if (loader.phase() !== 'open' && !loader.quiet()) {
      <div class="stage" role="status" aria-live="polite">
        @if (loader.phase() === 'failed') {
          <i class="spark" aria-hidden="true"></i>
          <strong>เปิดหน้านี้ไม่สำเร็จ</strong>
          <p>เช็กอินเทอร์เน็ต แล้วลองอีกครั้ง</p>
          <button type="button" (click)="loader.retry()">โหลดใหม่</button>
        } @else {
          <div class="seal" aria-hidden="true"><i class="ring"></i><i class="ring inner"></i><i class="spark"></i></div>
          <strong>{{ loader.title() || 'Eldervane' }}</strong>
          <div class="bar" role="progressbar" aria-label="กำลังโหลด" aria-valuemin="0" aria-valuemax="100" [attr.aria-valuenow]="percent()">
            <i [style.scale]="loader.progress() + ' 1'"></i>
          </div>
          <span class="count" aria-hidden="true">{{ percent() }}%</span>
        }
      </div>
    }
  `,
  styleUrl: './page-curtain.component.scss',
})
export class PageCurtainComponent {
  readonly loader = inject(PageLoader);
  readonly percent = computed(() => Math.round(this.loader.progress() * 100));
}
