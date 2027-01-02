import { computed, inject, Injectable, signal } from '@angular/core';
import { enterGuild, guildDay, makeGuild, quitGuild } from '../actions/guild';
import { checkedInToday, checkInStreak, FoundGuildInput } from '../rules/guild';
import { SaveService } from './save.service';

/** The player's guild on the saved game (rules: core/rules/guild.ts). Other guilds are sample data until a server exists. */
@Injectable({ providedIn: 'root' })
export class GuildService {
  private readonly save = inject(SaveService);
  readonly now = signal(this.save.now());

  readonly guild = computed(() => this.save.state().guild);
  readonly checkedIn = computed(() => checkedInToday(this.guild(), this.now()));
  readonly streak = computed(() => checkInStreak(this.guild(), this.now()));
  /** badge on the home menu: in a guild and today's check-in is waiting */
  readonly badge = computed(() => !!this.guild() && !this.checkedIn());
  /** guild join requests sent this session (no server to answer them yet) */
  readonly requests = signal<ReadonlySet<string>>(new Set());

  refresh(): void { this.now.set(this.save.now()); }

  found(input: FoundGuildInput): boolean { return this.seen(this.save.do(makeGuild, input)); }
  join(id: string): boolean { return this.seen(this.save.do(enterGuild, { id })); }
  request(id: string): void { this.requests.update(r => new Set([...r, id])); }
  checkIn(): boolean { return this.seen(this.save.do(guildDay, {})); }
  leave(): void { this.save.do(quitGuild, {}); this.requests.set(new Set()); }
  private seen<T>(r: T): T { this.refresh(); return r; }
}
