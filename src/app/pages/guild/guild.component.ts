import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, inject, OnDestroy, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { GUILD_CHECKIN_COINS, GUILD_CRESTS, GUILD_DIRECTORY, GUILD_MIN_FLOORS, GUILD_OWN_NOTICE, GUILD_RULES, GUILD_SAMPLE_FEED, GUILD_SAMPLE_MEMBERS, GUILD_SAMPLE_NOTICE, GUILD_START_CAPACITY } from '../../core/data/guild';
import { GuildFeedItem, GuildJoinRule, GuildListing, GuildRole } from '../../core/models/guild';
import { guildCode, guildNameError, joinBlocker, searchGuilds } from '../../core/rules/guild';
import { AccountService } from '../../core/services/account.service';
import { GuildService } from '../../core/services/guild.service';
import { SaveService } from '../../core/services/save.service';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';

const ROLE_LABEL: Record<GuildRole, string> = { LEADER: 'หัวกิลด์', OFFICER: 'รองหัวกิลด์', MEMBER: '' };
const FEED_MARK: Record<GuildFeedItem['kind'], string> = { gift: '♦', join: '+', up: '▲', role: '★', shop: '◆', found: '✦' };

/**
 * Guild (user 2026-12-03, canvas design B "Guild Keep", premium pass). Not in a guild → found / search side by side.
 * In a guild → hub: guild card, leader notice, weekly goal, activity, and today's to-dos (check-in claims here; the
 * other sub-pages are not built yet). No server: other guilds / members / activity are sample data.
 */
@Component({
  selector: 'app-guild',
  imports: [A11yModule, NgTemplateOutlet, FormsModule, CollectionHeaderComponent],
  templateUrl: './guild.component.html',
  styleUrl: './guild.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GuildComponent implements OnDestroy {
  private readonly save = inject(SaveService);
  private readonly account = inject(AccountService);
  readonly gs = inject(GuildService);

  readonly crests = GUILD_CRESTS;
  readonly rules = GUILD_RULES;
  readonly floors = GUILD_MIN_FLOORS;
  readonly checkInCoins = GUILD_CHECKIN_COINS;
  readonly coinIcon = 'ui/guild/coin.svg';

  readonly guild = this.gs.guild;
  readonly cleared = computed(() => this.save.state().cleared);

  // ---------------------------------------------------------------- found
  readonly name = signal('');
  readonly crest = signal(0);
  readonly rule = signal<GuildJoinRule>('OPEN');
  readonly minFloor = signal(0);
  readonly touched = signal(false);
  readonly nameError = computed(() => guildNameError(this.name()));
  found(): void {
    this.touched.set(true);
    if (this.nameError()) return;
    if (this.gs.found({ name: this.name(), crest: this.crest(), rule: this.rule(), minFloor: this.minFloor() })) this.toast('ก่อตั้งกิลด์สำเร็จ');
  }

  // ---------------------------------------------------------------- search
  readonly query = signal('');
  readonly openOnly = signal(false);
  readonly results = computed(() => searchGuilds(this.query(), this.openOnly()).map(g => this.row(g)));
  private row(g: GuildListing) {
    const blocked = joinBlocker(g, this.cleared());
    const requested = this.gs.requests().has(g.id);
    return { ...g, code: guildCode(g.id), fill: GUILD_CRESTS[g.crest].fill, pct: Math.round(g.members / g.capacity * 100),
      ruleLabel: GUILD_RULES.find(r => r.id === g.rule)!.label, blocked, requested,
      action: blocked ? 'เข้าไม่ได้' : requested ? 'ส่งคำขอแล้ว' : g.rule === 'OPEN' ? 'เข้าร่วม' : 'ส่งคำขอ' };
  }
  act(r: ReturnType<GuildComponent['row']>): void {
    if (r.blocked || r.requested) return;
    if (r.rule === 'OPEN') { if (this.gs.join(r.id)) this.toast(`เข้าร่วมกิลด์ ${r.name} แล้ว`); }
    else { this.gs.request(r.id); this.toast(`ส่งคำขอเข้ากิลด์ ${r.name} แล้ว · รอหัวกิลด์อนุมัติ`); }
  }

  // ---------------------------------------------------------------- hub
  /** guild menu (design B): only the hub exists so far, the others say "coming soon" */
  readonly tabs = [
    { id: 'home', label: 'หน้าหลัก' }, { id: 'members', label: 'สมาชิก' }, { id: 'checkin', label: 'เช็กอิน / บริจาค' },
    { id: 'shop', label: 'ร้านค้า' }, { id: 'boss', label: 'บอสกิลด์' },
  ] as const;
  private readonly listing = computed(() => GUILD_DIRECTORY.find(g => g.id === this.guild()?.id));
  readonly own = computed(() => !this.listing());
  readonly code = computed(() => guildCode(this.guild()?.id ?? ''));
  readonly crestFill = computed(() => GUILD_CRESTS[this.guild()?.crest ?? 0].fill);
  readonly ruleLabel = computed(() => GUILD_RULES.find(r => r.id === this.guild()?.rule)?.label ?? '');
  private readonly me = computed(() => ({ name: this.account.islandName() || 'คุณ', role: this.guild()?.role ?? 'MEMBER' }));
  readonly members = computed(() => (this.own() ? [] : GUILD_SAMPLE_MEMBERS).concat({ ...this.me(), power: 0, online: true, points: 0 }));
  readonly level = computed(() => this.listing()?.level ?? 1);
  readonly capacity = computed(() => this.listing()?.capacity ?? GUILD_START_CAPACITY);
  readonly memberCount = computed(() => (this.listing()?.members ?? 0) + 1);
  readonly leader = computed(() => this.members().find(m => m.role === 'LEADER')?.name ?? this.me().name);
  readonly online = computed(() => this.members().filter(m => m.online).length);
  /** sample guild EXP (no server): 62 % of a level-scaled bar; a new guild starts empty */
  readonly exp = computed(() => { const max = this.level() * 2000; return { now: this.own() ? 0 : Math.round(max * .62), max }; });
  readonly expPct = computed(() => Math.round(this.exp().now / this.exp().max * 100));
  readonly notice = computed(() => (this.own() ? GUILD_OWN_NOTICE : GUILD_SAMPLE_NOTICE));
  readonly feed = computed(() => (this.own() ? [{ kind: 'found' as const, text: `${this.me().name} ก่อตั้งกิลด์ ${this.guild()?.name}`, time: 'เพิ่งก่อตั้ง' }] : GUILD_SAMPLE_FEED)
    .map(f => ({ ...f, mark: FEED_MARK[f.kind] })));
  readonly checkedToday = computed(() => (this.own() ? 0 : Math.floor((this.memberCount() - 1) * .7)) + (this.gs.checkedIn() ? 1 : 0));
  readonly roleLabel = (r: GuildRole) => ROLE_LABEL[r];
  readonly manager = computed(() => this.guild()?.role !== 'MEMBER');
  readonly todo = computed(() => [
    { id: 'donate', title: 'บริจาค', sub: 'เพิ่ม EXP กิลด์ · เร็ว ๆ นี้', badge: '' },
    { id: 'shop', title: 'ร้านค้ากิลด์', sub: `เหรียญกิลด์ ${this.guild()?.coins ?? 0} · เร็ว ๆ นี้`, badge: '' },
    { id: 'members', title: 'สมาชิก', sub: `ออนไลน์ ${this.online()} คน` + (this.manager() ? ' · คำขอเข้ากิลด์ 0' : ''), badge: '' },
    { id: 'boss', title: 'บอสกิลด์', sub: 'เร็ว ๆ นี้', badge: '', dim: true },
  ]);

  checkIn(): void { if (this.gs.checkIn()) this.toast(`เช็กอินแล้ว · ได้รับเหรียญกิลด์ ${GUILD_CHECKIN_COINS}`); }
  soon(title: string): void { this.toast(`${title} จะเปิดให้ใช้งานเร็ว ๆ นี้`); }

  readonly leaving = signal(false);
  leave(): void { this.gs.leave(); this.leaving.set(false); this.toast('ออกจากกิลด์แล้ว'); }

  // ---------------------------------------------------------------- toast
  readonly message = signal('');
  private timer?: ReturnType<typeof setTimeout>;
  private toast(text: string): void {
    this.message.set(text);
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.message.set(''), 2600);
  }
  ngOnDestroy(): void { clearTimeout(this.timer); }
}
