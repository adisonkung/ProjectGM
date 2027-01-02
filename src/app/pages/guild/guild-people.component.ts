import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, inject, input, linkedSignal, output, signal } from '@angular/core';
import type { GuildOrder } from '../../../../server/src/wire';
import { GUILD_NOTICE_MAX, GUILD_ROLES } from '../../core/data/guild';
import { GuildMember, GuildRules, GuildView } from '../../core/models/guild';
import { guildSeats, mayRemove } from '../../core/rules/guild';
import { ChatService } from '../../core/services/chat.service';
import { GuildService } from '../../core/services/guild.service';
import { FaceComponent } from '../../shared/face.component';
import { ago, online } from '../../shared/when';
import { GuildFormComponent } from './guild-form.component';

/** The members of the guild, who wants to be one, and for the leader what the guild says and whom it takes. */
@Component({
  selector: 'app-guild-people',
  imports: [A11yModule, FaceComponent, GuildFormComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './guild-people.component.html',
  styleUrls: ['./guild-material.scss', './guild-people.component.scss'],
})
export class GuildPeopleComponent {
  readonly gs = inject(GuildService);
  private readonly chat = inject(ChatService);
  readonly guild = input.required<GuildView>();
  readonly say = output<string>();

  readonly most = GUILD_NOTICE_MAX;
  readonly seats = computed(() => guildSeats(this.guild().exp));
  readonly role = computed(() => this.guild().people.find(m => m.id === this.guild().me)?.role ?? 'MEMBER');
  readonly people = computed(() => {
    const g = this.guild(), now = this.gs.now(), mine = this.role();
    return g.people.map(m => { const me = m.id === g.me; return { ...m, me, label: GUILD_ROLES[m.role], deeds: `ผ่านหอคอยชั้น ${m.cleared}` + (m.power ? `, พลังทีม ${m.power.toLocaleString('en-US')}` : ''), on: me || online(m.seen, now), last: ago(m.seen, now), leads: mine === 'LEADER' && !me, may: !me && mayRemove(mine, m.role) }; });
  });
  readonly asks = computed(() => this.guild().asks.map(a => ({ ...a, time: ago(a.at, this.gs.now()) })));

  /** whose row is open */
  readonly picked = signal('');
  /** what cannot be taken back is asked first */
  readonly sure = signal<{ what: 'lead' | 'remove'; who: GuildMember } | null>(null);

  /** The form of the leader begins with what stands now, and keeps what is typed while the page looks again: only another notice or another rule starts it anew */
  private readonly stands = { notice: computed(() => this.guild().notice), rules: computed<GuildRules>(() => { const { crest, rule, minFloor } = this.guild(); return { crest, rule, minFloor }; }, { equal: (a, b) => a.crest === b.crest && a.rule === b.rule && a.minFloor === b.minFloor }) };
  readonly notice = linkedSignal(() => this.stands.notice());
  readonly rules = linkedSignal(() => this.stands.rules());
  readonly changed = computed(() => this.notice().trim() !== this.stands.notice() || this.rules() !== this.stands.rules());

  async tell(o: GuildOrder, done: string): Promise<void> {
    const no = await this.gs.tell(o);
    if (!no) { this.picked.set(''); }
    this.say.emit(no ?? done);
  }
  confirm(): void {
    const s = this.sure()!;
    this.sure.set(null);
    void this.tell({ do: s.what, id: s.who.id }, s.what === 'lead' ? `${s.who.name} เป็นหัวกิลด์แล้ว` : `นำ ${s.who.name} ออกจากกิลด์แล้ว`);
  }
  talk(m: GuildMember): void { this.chat.talkTo({ who: m.id, name: m.name, look: m.look, guild: this.guild().name }); }
  keep(): void { void this.tell({ do: 'edit', notice: this.notice().trim(), ...this.rules() }, 'บันทึกแล้ว'); }
}
