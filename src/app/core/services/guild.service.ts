import { computed, inject, Injectable, linkedSignal, signal } from '@angular/core';
import type { ErrorCode, GuildOrder, GuildSeen } from '../../../../server/src/wire';
import { guildDay } from '../actions/guild';
import { checkedInToday, checkInStreak } from '../rules/guild';
import { share } from '../rules/save';
import { CloudService } from './cloud.service';
import { SaveService } from './save.service';

const SAY: Partial<Record<ErrorCode, string>> = {
  'name-taken': 'ชื่อนี้มีกิลด์ใช้แล้ว ลองชื่ออื่น',
  'full': 'กิลด์เต็มแล้ว',
  'gone': 'ไม่พบแล้ว อาจออกไปหรือยกเลิกคำขอก่อนหน้านี้',
  'not-allowed': 'ทำไม่ได้ ตำแหน่งหรือเงื่อนไขของกิลด์เปลี่ยนไปแล้ว',
  'too-many': 'ส่งคำขอค้างไว้ได้ 5 กิลด์ ยกเลิกคำขอเก่าก่อน',
  'signed-out': 'ต้องเข้าสู่ระบบก่อน',
};

/** The guilds of the server as this player sees them, and what they do there. Only the daily check-in is a thing of the save. */
@Injectable({ providedIn: 'root' })
export class GuildService {
  private readonly save = inject(SaveService);
  private readonly cloud = inject(CloudService);
  readonly now = signal(this.save.now());

  /** a guild needs other people: without accounts there is none */
  readonly open = computed(() => !!this.cloud.player());
  readonly guild = computed(() => (this.open() ? this.save.state().guild : undefined));
  readonly checkedIn = computed(() => checkedInToday(this.save.state().guildDay, this.now()));
  readonly streak = computed(() => checkInStreak(this.save.state().guildDay, this.now()));
  readonly asks = this.cloud.asks;
  /** badge on the home menu: today's check-in is waiting, or somebody who wants to join */
  readonly badge = computed(() => !!this.guild() && (!this.checkedIn() || this.asks() > 0));
  private readonly who = computed(() => this.cloud.player()?.id);
  /** what the server showed this player last. null = nothing yet */
  readonly seen = linkedSignal<string | undefined, GuildSeen | null>({ source: this.who, computation: () => null });
  readonly busy = signal(false);

  refresh(): void { this.now.set(this.save.now()); }

  /** false = no answer: what was seen before stays */
  async load(find = ''): Promise<boolean> {
    const r = await this.cloud.talk<GuildSeen>('GET', 'guild' + (find.trim() ? '?q=' + encodeURIComponent(find.trim().slice(0, 40)) : ''));
    return this.take(r.status, r.body);
  }

  /** null = done, else why not */
  async tell(order: GuildOrder): Promise<string | null> {
    if (this.busy()) return 'กำลังทำรายการก่อนหน้าอยู่';
    this.busy.set(true);
    try {
      const r = await this.cloud.talk<GuildSeen>('POST', 'guild', order);
      if (this.take(r.status, r.body)) return null;
      return SAY[r.body?.error ?? 'server'] ?? 'ต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง';
    } finally { this.busy.set(false); }
  }

  /** the coins are there at once, what the guild gets from it a moment later */
  checkIn(): boolean {
    const ok = this.save.do(guildDay, {});
    this.refresh();
    if (ok) void this.load();
    return ok;
  }

  private take(status: number, body: GuildSeen | null): boolean {
    this.refresh();
    if (status !== 200 || !body) return false;
    this.seen.set(share(this.seen(), body));
    return true;
  }
}
