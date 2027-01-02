import { AfterViewInit, ChangeDetectionStrategy, Component, computed, ElementRef, inject, input, signal, viewChild } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { Router } from '@angular/router';
import type { SaveHead } from '../../../server/src/wire';
import { CloudService } from '../core/services/cloud.service';
import { SaveService } from '../core/services/save.service';
import { when } from './when';

/** Both devices played on from the same save: the player says which one goes on. Nothing else can be done before that. */
@Component({
  selector: 'app-cloud-clash',
  imports: [DecimalPipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <dialog #box aria-labelledby="clash-title" aria-describedby="clash-say" (cancel)="$event.preventDefault()">
      <h1 id="clash-title">เล่นต่อจากเซฟไหน</h1>
      <p id="clash-say">เครื่องนี้กับเซิร์ฟเวอร์มีเซฟไม่ตรงกัน เลือกอันที่อยากเล่นต่อ อีกอันจะเก็บไว้ในเครื่องนี้ ย้อนกลับได้ที่ ตั้งค่า &gt; บัญชี</p>
      <div class="two">
        @for (c of cards(); track c.side) {
          <section>
            <h2>{{ c.title }}</h2>
            <p class="when">@if (c.at) { {{ when(c.at) }} {{ c.device }} } @else { ยังไม่ได้ส่งขึ้นเซิร์ฟเวอร์ }</p>
            <b>{{ c.island || 'ยังไม่ตั้งชื่อเกาะ' }}</b>
            <dl><div><dt>หอคอย</dt><dd>ชั้น {{ c.cleared }}</dd></div><div><dt>ฮีโร่</dt><dd>{{ c.heroes }}</dd></div><div><dt>เพชร</dt><dd>{{ c.gems | number }}</dd></div></dl>
            <button type="button" [disabled]="busy()" (click)="choose(c.side)">เล่นต่อจากเซฟนี้</button>
          </section>
        }
      </div>
      <p class="bad" role="alert">{{ problem() }}</p>
    </dialog>
  `,
  styleUrl: './cloud-clash.component.scss',
})
export class CloudClashComponent implements AfterViewInit {
  private readonly cloud = inject(CloudService);
  private readonly save = inject(SaveService);
  private readonly router = inject(Router);
  private readonly box = viewChild.required<ElementRef<HTMLDialogElement>>('box');
  readonly server = input.required<SaveHead>();
  readonly when = when;
  readonly busy = signal(false);
  readonly problem = signal('');
  readonly cards = computed(() => {
    const s = this.save.state(), up = this.server();
    return [
      { side: 'device' as const, title: 'เซฟในเครื่องนี้', at: 0, device: '', island: s.island?.name ?? '', cleared: s.cleared, heroes: s.heroes.length, gems: s.gems },
      { side: 'server' as const, title: 'เซฟบนเซิร์ฟเวอร์', at: up.at, device: up.device && 'จาก ' + up.device, island: up.island, cleared: up.cleared, heroes: up.heroes, gems: up.gems },
    ];
  });

  ngAfterViewInit(): void { this.box().nativeElement.showModal(); }

  async choose(side: 'device' | 'server'): Promise<void> {
    this.busy.set(true);
    this.problem.set('');
    const done = await this.cloud.choose(side);
    this.busy.set(false);
    if (!done) this.problem.set('ต่อเซิร์ฟเวอร์ไม่ได้ ลองเลือกอีกครั้ง');
    // the page below was drawn for the save that is gone; the title page goes on by itself
    else if (side === 'server' && !/^\/([?#]|$)/.test(this.router.url)) void this.router.navigateByUrl('/home');
  }
}
