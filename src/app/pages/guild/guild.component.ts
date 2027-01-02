import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, DestroyRef, effect, inject, NgZone, signal, untracked } from '@angular/core';
import { GUILD_CHECKIN_COINS, GUILD_CHECKIN_EXP, GUILD_CRESTS, GUILD_RULES } from '../../core/data/guild';
import { GuildFeedItem, GuildListing, GuildRole, GuildRules } from '../../core/models/guild';
import { guildLevel, guildNameError, guildSeats, joinBlocker } from '../../core/rules/guild';
import { GuildService } from '../../core/services/guild.service';
import { SaveService } from '../../core/services/save.service';
import { PageLoader } from '../../loading/page-loader.service';
import { ago, online } from '../../shared/when';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { GuildFormComponent } from './guild-form.component';
import { GuildPeopleComponent } from './guild-people.component';
import { GuildShieldComponent } from './guild-shield.component';

export const ROLE_LABEL: Record<GuildRole, string> = { LEADER: 'หัวกิลด์', OFFICER: 'รองหัวกิลด์', MEMBER: 'สมาชิก' };
const FEED_MARK: Record<GuildFeedItem['kind'], string> = { found: '✦', join: '+', leave: '–', role: '★', up: '▲' };
/** how often an open page looks at what the others do, and how long it waits for the next letter of a search */
const LOOK = 30_000, TYPING = 350;

/**
 * Guild (user 2026-12-03, canvas design B "Guild Keep", premium pass; real guilds since 2 January 2027). Not in a guild → found /
 * search side by side. In a guild → hub: guild card, leader notice, next level, activity, and today's to-dos; the second tab is
 * the members (guild-people.component). Donations, shop and boss are not built yet.
 */
@Component({
  selector: 'app-guild',
  imports: [A11yModule, CollectionHeaderComponent, GuildFormComponent, GuildPeopleComponent, GuildShieldComponent],
  templateUrl: './guild.component.html',
  styleUrls: ['./guild-material.scss', './guild.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GuildComponent {
  private readonly save = inject(SaveService);
  readonly gs = inject(GuildService);

  readonly checkInCoins = GUILD_CHECKIN_COINS;
  readonly checkInExp = GUILD_CHECKIN_EXP;
  readonly coinIcon = 'ui/guild/coin.svg';
  readonly cleared = computed(() => this.save.state().cleared);
  readonly view = computed(() => (this.gs.open() && this.gs.seen()?.guild) || null);
  /** the first look found nobody there */
  readonly failed = signal(false);

  constructor() {
    const loader = inject(PageLoader);
    // somebody asked, somebody sent us away or gave us another place: what stands here is old
    effect(() => { const g = this.gs.guild(); g?.id; g?.role; this.gs.asks(); if (this.gs.open()) untracked(() => loader.hold(this.load())); });
    const look = inject(NgZone).runOutsideAngular(() => setInterval(() => { if (!document.hidden && this.gs.open() && !this.query()) void this.load(); }, LOOK));
    inject(DestroyRef).onDestroy(() => { clearInterval(look); clearTimeout(this.timer); clearTimeout(this.typing); });
  }
  async load(): Promise<void> { const ok = await this.gs.load(this.view() ? '' : this.query()); this.failed.set(!ok && !this.gs.seen()); }

  // ---------------------------------------------------------------- found
  readonly name = signal('');
  readonly rules = signal<GuildRules>({ crest: 0, rule: 'OPEN', minFloor: 0 });
  readonly touched = signal(false);
  readonly nameError = computed(() => guildNameError(this.name()));
  async found(): Promise<void> {
    this.touched.set(true);
    if (this.nameError()) return;
    const no = await this.gs.tell({ do: 'found', name: this.name(), ...this.rules() });
    this.tab.set('home');
    this.toast(no ?? 'ก่อตั้งกิลด์สำเร็จ');
  }

  // ---------------------------------------------------------------- search
  readonly query = signal('');
  readonly openOnly = signal(false);
  private typing?: ReturnType<typeof setTimeout>;
  readonly results = computed(() => (this.gs.seen()?.list ?? []).filter(g => !this.openOnly() || g.rule === 'OPEN').map(g => this.row(g)));
  find(text: string): void {
    this.query.set(text);
    clearTimeout(this.typing);
    this.typing = setTimeout(() => void this.load(), TYPING);
  }
  private row(g: GuildListing) {
    const asked = this.gs.seen()!.asked.includes(g.id), blocked = asked ? null : joinBlocker(g, this.cleared()), seats = guildSeats(g.exp);
    return { ...g, level: guildLevel(g.exp).level, seats, pct: Math.round(g.members / seats * 100), asked, blocked,
      ruleLabel: asked ? 'รออนุมัติ' : GUILD_RULES.find(r => r.id === g.rule)!.label,
      action: asked ? 'ยกเลิกคำขอ' : blocked ? 'เข้าไม่ได้' : g.rule === 'OPEN' ? 'เข้าร่วม' : 'ส่งคำขอ' };
  }
  async act(r: ReturnType<GuildComponent['row']>): Promise<void> {
    if (r.blocked) return;
    const no = await this.gs.tell({ do: r.asked ? 'unask' : 'join', id: r.id });
    if (this.query() && !this.view()) void this.load();   // the answer shows every guild, the player was looking at some
    this.tab.set('home');
    this.toast(no ?? (r.asked ? `ยกเลิกคำขอเข้ากิลด์ ${r.name} แล้ว` : r.rule === 'OPEN' ? `เข้าร่วมกิลด์ ${r.name} แล้ว` : `ส่งคำขอเข้ากิลด์ ${r.name} แล้ว รอหัวกิลด์อนุมัติ`));
  }

  // ---------------------------------------------------------------- hub
  readonly tab = signal<'home' | 'people'>('home');
  readonly tabs = [
    { id: 'home', label: 'หน้าหลัก' }, { id: 'people', label: 'สมาชิก' }, { id: 'donate', label: 'บริจาค' }, { id: 'shop', label: 'ร้านค้า' }, { id: 'boss', label: 'บอสกิลด์' },
  ] as const;
  go(t: GuildComponent['tabs'][number]): void { if (t.id === 'home' || t.id === 'people') this.tab.set(t.id); else this.soon(t.label); }
  /** the guild with everything that is worked out from it */
  readonly hub = computed(() => {
    const g = this.view();
    if (!g) return null;
    const now = this.gs.now(), exp = guildLevel(g.exp), me = g.people.find(m => m.id === g.me);
    return { ...g, exp, pct: exp.max ? Math.round(exp.now / exp.max * 100) : 100, seats: guildSeats(g.exp), nextSeats: guildSeats(g.exp + exp.max - exp.now), fill: GUILD_CRESTS[g.crest].fill,
      ruleLabel: GUILD_RULES.find(r => r.id === g.rule)!.label, role: ROLE_LABEL[me?.role ?? 'MEMBER'], leads: me?.role === 'LEADER', online: g.people.filter(m => m.id === g.me || online(m.seen, now)).length,
      today: g.people.filter(m => m.today).length, feed: g.feed.slice(0, 8).map(f => ({ ...f, mark: FEED_MARK[f.kind], time: ago(f.at, now) })) };
  });
  readonly todo = computed(() => [
    { id: 'people', title: 'สมาชิก', sub: `ออนไลน์ ${this.hub()?.online ?? 0} คน`, badge: this.gs.asks() },
    { id: 'donate', title: 'บริจาค', sub: 'เพิ่ม EXP กิลด์ · เร็ว ๆ นี้', badge: 0 },
    { id: 'shop', title: 'ร้านค้ากิลด์', sub: `เหรียญกิลด์ ${this.gs.guild()?.coins ?? 0} · เร็ว ๆ นี้`, badge: 0 },
    { id: 'boss', title: 'บอสกิลด์', sub: 'เร็ว ๆ นี้', badge: 0 },
  ]);

  checkIn(): void { if (this.gs.checkIn()) this.toast(`เช็กอินแล้ว ได้เหรียญกิลด์ ${GUILD_CHECKIN_COINS} และกิลด์ได้ EXP ${GUILD_CHECKIN_EXP}`); }
  soon(title: string): void { this.toast(`${title} จะเปิดให้ใช้งานเร็ว ๆ นี้`); }

  readonly leaving = signal(false);
  /** who leads when the leader goes: the same order the server goes by */
  readonly heir = computed(() => this.hub()?.leads ? this.view()!.people.filter(m => m.id !== this.view()!.me).sort((a, b) => +(b.role === 'OFFICER') - +(a.role === 'OFFICER') || 0)[0]?.name ?? '' : null);
  async leave(): Promise<void> {
    this.leaving.set(false);
    this.toast(await this.gs.tell({ do: 'leave' }) ?? 'ออกจากกิลด์แล้ว');
  }

  // ---------------------------------------------------------------- toast
  readonly message = signal('');
  private timer?: ReturnType<typeof setTimeout>;
  toast(text: string): void {
    this.message.set(text);
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.message.set(''), 2600);
  }
}
