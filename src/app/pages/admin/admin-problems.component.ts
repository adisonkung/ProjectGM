import { ChangeDetectionStrategy, Component, computed, inject, OnDestroy, output, signal } from '@angular/core';
import type { AdminFault, AdminProblems, AdminReport, Place, Topic } from '../../../../server/src/wire';
import { when } from '../../shared/when';
import { AdminDesk } from './admin-desk';

const TOPIC: Record<Topic, string> = { bug: 'เกมทำงานผิด', stuck: 'ค้าง เด้ง หรือช้า', look: 'ภาพหรือเสียง', idea: 'ข้อเสนอแนะ' };
const AGAIN = 30_000;
/** the order matters: most of them also say Chrome or Version */
const BROWSERS = [['Line', 'LINE'], ['Edg', 'Edge'], ['SamsungBrowser', 'Samsung Internet'], ['CriOS', 'Chrome'], ['FxiOS', 'Firefox'], ['Firefox', 'Firefox'], ['Chrome', 'Chrome'], ['Version', 'Safari']];
/** the part of a browser's own long name that helps: the device and the browser */
export function deviceName(ua: string): string {
  const on = /iPhone|iPad|Android [\d.]+(?:; [^;)]+)?|Windows NT [\d.]+|Mac OS X [\d_]+|CrOS/.exec(ua)?.[0].replace(/_/g, '.') ?? (ua.includes('Linux') ? 'Linux' : ''), os = /OS ([\d_]+) like Mac/.exec(ua)?.[1].replace(/_/g, '.');
  const by = BROWSERS.map(([sign, name]) => ({ name, v: new RegExp(sign + '\\/(\\d+)').exec(ua)?.[1] })).find(b => b.v);
  return [on + (os ? ' ' + os : ''), by && `${by.name} ${by.v}`].filter(Boolean).join(', ') || ua.slice(0, 60);
}

/** What players wrote about something that went wrong, and the errors their games noticed by themselves. */
@Component({
  selector: 'app-admin-problems',
  changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrls: ['./admin-page.scss', './admin-problems.component.scss'],
  template: `
    @if (all(); as a) {
      <section>
        <h2>ผู้เล่นแจ้งมา</h2>
        <p class="sum">{{ open() ? 'รอดู ' + open() + ' เรื่อง' : 'ไม่มีเรื่องค้าง' }} <button type="button" [disabled]="desk.busy()" (click)="load()">โหลดใหม่</button></p>
        <ul>
          @for (r of a.reports; track r.id) {
            <li [class.told]="!r.done" [class.gone]="r.done">
              <p class="who"><b>{{ r.name }}</b><span>{{ r.island || 'ยังไม่ตั้งชื่อเกาะ' }}, หอคอยชั้น {{ r.cleared }}</span><em>{{ topic[r.topic] }}</em><time>{{ when(r.at) }}</time></p>
              <p class="text">{{ r.text }}</p>
              <p class="place">{{ where(r.place) }}</p>
              @for (f of r.faults; track $index) { <p class="place">error ก่อนหน้านั้น: {{ f }}</p> }
              <div class="do">
                <button type="button" (click)="answer.emit(r.player)">ตอบทางจดหมาย</button>
                <button type="button" [disabled]="desk.busy()" (click)="close(r)">{{ r.done ? 'เปิดอีกครั้ง' : 'ดูแล้ว' }}</button>
              </div>
            </li>
          } @empty { <li class="none">ยังไม่มีใครแจ้งอะไร</li> }
        </ul>
      </section>
      <section>
        <h2>error ที่เกมเก็บเอง</h2>
        <p class="sum">{{ a.faults.length ? a.faults.length + ' แบบ ล่าสุดอยู่บนสุด' : 'ไม่มี' }} @if (a.faults.length) { <button type="button" (click)="copy()">{{ copied() ? 'คัดลอกแล้ว' : 'คัดลอกทั้งหมด' }}</button> }</p>
        <ul>
          @for (f of a.faults; track f.id) {
            <li>
              <p class="who"><b>{{ f.times }} ครั้ง</b><span>{{ f.players ? f.names.join(', ') + (f.players > f.names.length ? ' และอีก ' + (f.players - f.names.length) + ' คน' : '') : 'ยังไม่ได้เข้าสู่ระบบ' }}</span><time>ล่าสุด {{ when(f.lastAt) }}</time></p>
              <p class="text">{{ f.message }}</p>
              <p class="place">{{ where(f.place) }}</p>
              @if (f.stack) { <details><summary>รายละเอียด</summary><pre>{{ f.stack }}</pre></details> }
              <div class="do"><button type="button" [disabled]="desk.busy()" (click)="drop(f)">{{ desk.sure() === 'fault' + f.id ? 'กดยืนยันลบ' : 'แก้แล้ว ลบออก' }}</button></div>
            </li>
          } @empty { <li class="none">ยังไม่มี error จากเครื่องผู้เล่น</li> }
        </ul>
      </section>
    } @else { <p class="sum" role="status">กำลังโหลด</p> }`,
})
export class AdminProblemsComponent implements OnDestroy {
  readonly desk = inject(AdminDesk);
  /** how many are open now */
  readonly count = output<number>();
  /** write a letter to this player */
  readonly answer = output<string>();
  readonly when = when;
  readonly topic = TOPIC;
  readonly all = signal<AdminProblems | null>(null);
  readonly open = computed(() => this.all()?.reports.filter(r => !r.done).length ?? 0);
  readonly copied = signal(false);
  private readonly timer = setInterval(() => { if (!document.hidden && !this.desk.busy() && !this.desk.sure()) void this.load(); }, AGAIN);
  constructor() { void this.load(); }
  ngOnDestroy(): void { clearInterval(this.timer); }

  where(p: Place): string { return [p.page, deviceName(p.device), p.screen, 'เวอร์ชัน ' + p.version].filter(Boolean).join(' · '); }
  async load(): Promise<void> { this.took(await this.desk.ask<AdminProblems>('GET', 'problems')); }
  async close(r: AdminReport): Promise<void> { this.took(await this.desk.ask<AdminProblems>('POST', 'problems/' + r.id, { done: !r.done })); }
  async drop(f: AdminFault): Promise<void> { if (this.desk.confirmed('fault' + f.id)) this.took(await this.desk.ask<AdminProblems>('DELETE', 'problems/' + f.id)); }
  /** as text, for whoever repairs it */
  async copy(): Promise<void> {
    const text = this.all()!.faults.map(f => `${f.message}\n${f.times} ครั้ง, ผู้เล่น ${f.players} คน, ล่าสุด ${new Date(f.lastAt).toISOString()}\n${f.place.page} | ${f.place.version} | ${f.place.screen} | ${f.place.device}\n${f.stack}`).join('\n\n');
    try { await navigator.clipboard.writeText(text); this.copied.set(true); setTimeout(() => this.copied.set(false), 2500); }
    catch { this.desk.problem.set('คัดลอกอัตโนมัติไม่ได้ เปิดรายละเอียดแล้วคัดลอกเอง'); }
  }
  private took(r: AdminProblems | null): void { if (r) { this.all.set(r); this.count.emit(this.open() + r.faults.length); } }
}
