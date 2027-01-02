import { ChangeDetectionStrategy, Component, computed, inject, input, output } from '@angular/core';
import type { ChatCard } from '../../../../server/src/wire';
import { GUILD_RULES } from '../../core/data/guild';
import { guildLevel, guildSeats, joinBlocker } from '../../core/rules/guild';
import { GuildService } from '../../core/services/guild.service';
import { SaveService } from '../../core/services/save.service';
import { GuildShieldComponent } from '../guild/guild-shield.component';

/** The guild of whoever looks for players, with the button to join it */
@Component({
  selector: 'app-chat-guild',
  imports: [GuildShieldComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-guild-shield [crest]="guild().crest" [size]="42" />
    <span class="who"><b>{{ guild().name }}</b><small>{{ about() }}</small></span>
    @if (!mine() && !gs.guild()) {
      @if (why(); as w) { <span class="why">{{ w }}</span> }
      @else { <button type="button" [disabled]="gs.busy()" (click)="join()">{{ guild().rule === 'OPEN' ? 'เข้ากิลด์' : 'ขอเข้า' }}</button> }
    }
  `,
  styleUrl: './chat-guild.component.scss',
})
export class ChatGuildComponent {
  readonly gs = inject(GuildService);
  private readonly save = inject(SaveService);
  readonly guild = input.required<ChatCard>();
  readonly mine = input(false);
  readonly said = output<string>();
  readonly about = computed(() => { const g = this.guild(); return `เลเวล ${guildLevel(g.exp).level} สมาชิก ${g.members}/${guildSeats(g.exp)} ${GUILD_RULES.find(r => r.id === g.rule)!.label}`; });
  readonly why = computed(() => (this.gs.seen()?.asked.includes(this.guild().id) ? 'ส่งคำขอแล้ว' : joinBlocker(this.guild(), this.save.state().cleared)));
  async join(): Promise<void> {
    const g = this.guild(), why = await this.gs.tell({ do: 'join', id: g.id });
    this.said.emit(why ?? (g.rule === 'OPEN' ? `เข้ากิลด์ ${g.name} แล้ว` : `ส่งคำขอถึงกิลด์ ${g.name} แล้ว`));
  }
}
