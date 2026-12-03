import { computed, inject, Injectable, signal } from '@angular/core';
import { checkedInToday, checkInStreak, foundGuild, FoundGuildInput, guildCheckIn, joinGuild, leaveGuild } from '../rules/guild';
import { SaveService } from './save.service';

/** The player's guild on the saved game (rules: core/rules/guild.ts). Other guilds are sample data until a server exists. */
@Injectable({ providedIn: 'root' })
export class GuildService {
  private readonly save = inject(SaveService);
  /** time source (specs pin it) */
  clock: () => number = () => Date.now();
  readonly now = signal(this.clock());

  readonly guild = computed(() => this.save.state().guild);
  readonly checkedIn = computed(() => checkedInToday(this.guild(), this.now()));
  readonly streak = computed(() => checkInStreak(this.guild(), this.now()));
  /** badge on the home menu: in a guild and today's check-in is waiting */
  readonly badge = computed(() => !!this.guild() && !this.checkedIn());
  /** guild join requests sent this session (no server to answer them yet) */
  readonly requests = signal<ReadonlySet<string>>(new Set());

  refresh(): void { this.now.set(this.clock()); }

  found(input: FoundGuildInput): boolean { return this.apply(foundGuild(this.save.state(), input, this.clock())); }
  join(id: string): boolean { return this.apply(joinGuild(this.save.state(), id, this.clock())); }
  request(id: string): void { this.requests.update(r => new Set([...r, id])); }
  checkIn(): boolean { return this.apply(guildCheckIn(this.save.state(), this.clock())); }
  leave(): void { this.save.update(s => leaveGuild(s)); this.requests.set(new Set()); }

  private apply<T>(next: T | null): boolean {
    this.refresh();
    if (!next) return false;
    this.save.update(() => next as never);
    return true;
  }
}
