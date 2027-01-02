import { ChangeDetectionStrategy, Component, computed, inject, OnDestroy, signal } from '@angular/core';
import type { AdminChat, AdminLine } from '../../../../server/src/wire';
import { when } from '../../shared/when';
import { AdminDesk } from './admin-desk';

const MUTES = [{ hours: 1, label: '1 ชั่วโมง' }, { hours: 24, label: '1 วัน' }, { hours: 24 * 7, label: '7 วัน' }];
const AGAIN = 20_000;

/** What players said lately, the lines others told the admin of on top. A line can be taken away, its player kept quiet for a while. */
@Component({
  selector: 'app-admin-chat',
  changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrls: ['./admin-page.scss', './admin-chat.component.scss'],
  template: `
    @if (lines(); as list) {
      <p class="sum">{{ told() ? 'มี ' + told() + ' ข้อความที่ผู้เล่นแจ้งเข้ามา' : 'ไม่มีข้อความที่ถูกแจ้ง' }} <button type="button" [disabled]="desk.busy()" (click)="load()">โหลดใหม่</button></p>
      <ul>
        @for (l of list; track l.id) {
          <li [class.told]="l.flags && !l.gone" [class.gone]="l.gone">
            <p class="who"><b>{{ l.name }}</b><span>{{ l.island || 'ยังไม่ตั้งชื่อเกาะ' }}</span><span>{{ l.room ? 'กิลด์ ' + l.room : 'ห้องทุกคน' }}</span><time>{{ when(l.at) }}</time>@if (l.flags) { <em>ถูกแจ้ง {{ l.flags }} คน</em> }</p>
            <p class="text">{{ l.text }}</p>
            <div class="do">
              @if (l.gone) { <span>ลบแล้ว</span> } @else { <button type="button" [disabled]="desk.busy()" (click)="wipe(l)">{{ desk.sure() === 'line' + l.id ? 'กดยืนยันลบ' : 'ลบข้อความ' }}</button> }
              @if (l.mutedUntil) { <span>พักการพูดถึง {{ when(l.mutedUntil) }}</span><button type="button" [disabled]="desk.busy()" (click)="mute(l, 0)">ให้พูดได้</button> }
              @else if (picked() === l.id) { @for (m of mutes; track m.hours) { <button type="button" [disabled]="desk.busy()" (click)="mute(l, m.hours)">{{ m.label }}</button> } }
              @else { <button type="button" (click)="picked.set(l.id)">พักการพูด</button> }
            </div>
          </li>
        } @empty { <li class="none">ยังไม่มีใครพูดอะไร</li> }
      </ul>
    } @else { <p class="sum" role="status">กำลังโหลด</p> }`,
})
export class AdminChatComponent implements OnDestroy {
  readonly desk = inject(AdminDesk);
  readonly when = when;
  readonly mutes = MUTES;
  readonly lines = signal<AdminLine[] | null>(null);
  readonly told = computed(() => (this.lines() ?? []).filter(l => l.flags && !l.gone).length);
  /** the line whose player is about to be kept quiet */
  readonly picked = signal<number | null>(null);
  private readonly timer = setInterval(() => { if (!document.hidden && !this.desk.busy() && this.picked() === null && !this.desk.sure()) void this.load(); }, AGAIN);
  constructor() { void this.load(); }
  ngOnDestroy(): void { clearInterval(this.timer); }

  async load(): Promise<void> { const r = await this.desk.ask<AdminChat>('GET', 'chat'); if (r) this.lines.set(r.lines); }
  async wipe(l: AdminLine): Promise<void> { if (this.desk.confirmed('line' + l.id) && await this.desk.ask('DELETE', 'chat/' + l.id)) await this.load(); }
  async mute(l: AdminLine, hours: number): Promise<void> { this.picked.set(null); if (await this.desk.ask('POST', 'players/' + l.player, { mute: hours })) await this.load(); }
}
