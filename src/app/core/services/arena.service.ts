import { computed, inject, Injectable, linkedSignal, signal } from '@angular/core';
import type { ArenaOrder, ErrorCode } from '../../../../server/src/wire';
import { arenaTeam } from '../actions/team';
import { ARENA_FLOOR } from '../data/arena';
import type { ArenaBout, ArenaSpoils, ArenaView } from '../models/arena';
import type { TeamSlot } from '../models/game-state';
import { defenceOf } from '../rules/arena';
import { share } from '../rules/save';
import { CloudService } from './cloud.service';
import { SaveService } from './save.service';

const SAY: Partial<Record<ErrorCode, string>> = {
  'too-many': 'วันนี้ประลองครบแล้ว พรุ่งนี้มาใหม่ได้',
  'gone': 'คู่ต่อสู้คนนี้ไม่อยู่ในรายชื่อแล้ว',
  'not-allowed': 'ลานประลองยังไม่เปิดสำหรับทีมนี้',
  'signed-out': 'ต้องเข้าสู่ระบบก่อน',
};
/** between two tries to hand in how a fight ended */
const AGAIN = 3000;

/** The arena as the server shows it to this player, and the fight that is on between its page and the battle page */
@Injectable({ providedIn: 'root' })
export class ArenaService {
  private readonly save = inject(SaveService);
  private readonly cloud = inject(CloudService);

  /** the arena needs other people: without accounts there is none */
  readonly online = computed(() => !!this.cloud.player());
  readonly unlocked = computed(() => this.save.state().cleared >= ARENA_FLOOR);
  private readonly who = computed(() => this.cloud.player()?.id);
  readonly view = linkedSignal<string | undefined, ArenaView | null>({ source: this.who, computation: () => null });
  /** attacks on the team of this player they have not looked at */
  readonly attacks = this.cloud.attacks;
  readonly busy = signal(false);
  /** the team that stands there while the player is away, and whether it was chosen for it */
  readonly defence = computed(() => defenceOf(this.save.state()));
  readonly chosen = computed(() => this.save.state().arenaTeam ?? null);

  /** who is being fought, with the ID of the list. `bout.id` = '' until the fight has begun */
  readonly bout = signal<{ foe: string; bout: ArenaBout } | null>(null);

  async load(): Promise<boolean> {
    const r = await this.cloud.talk<ArenaView>('GET', 'arena');
    if (r.status !== 200 || !r.body) return false;
    this.view.set(share(this.view(), r.body));
    this.attacks.set(0);
    return true;
  }
  /** five others. null = done, else why not */
  async draw(): Promise<string | null> {
    const r = await this.tell<ArenaView>({ do: 'draw' });
    if (typeof r === 'string') return r;
    this.view.set(share(this.view(), r));
    return null;
  }
  /** who stands there? Free of charge */
  async look(foe: string): Promise<string | null> {
    const r = await this.tell<ArenaBout>({ do: 'look', foe });
    if (typeof r === 'string') return r;
    this.bout.set({ foe, bout: r });
    return null;
  }
  /** The gates open: one fight of the day is used, and it counts as lost until it is won. false = it did not begin */
  async begin(): Promise<boolean> {
    const on = this.bout();
    if (!on || on.bout.id) return !!on;
    const r = await this.tell<ArenaBout>({ do: 'begin', foe: on.foe });
    if (typeof r === 'string') return false;
    // the one on the field was seen a moment ago; only the name of the fight is new
    this.bout.set({ foe: on.foe, bout: { ...on.bout, id: r.id, gain: r.gain, loss: r.loss } });
    return true;
  }
  /** Hands in how it ended and does not give up before there is an answer. null = the server does not take it */
  async end(win: boolean, time: number): Promise<ArenaSpoils | null> {
    const fight = this.bout()?.bout.id;
    this.bout.set(null);
    while (fight && this.online()) {
      const r = await this.cloud.talk<ArenaSpoils>('POST', 'arena', { do: 'end', fight, win, time } satisfies ArenaOrder);
      if (r.status === 200 && r.body) return r.body;
      if (r.status >= 400 && r.status < 500 && r.status !== 429) return null;
      await new Promise(done => setTimeout(done, AGAIN));
    }
    return null;
  }
  /** nobody = always the team of now */
  defend(team: TeamSlot[]): void { this.save.do(arenaTeam, { team }); }

  private async tell<T>(order: ArenaOrder): Promise<T | string> {
    if (this.busy()) return 'กำลังทำรายการก่อนหน้าอยู่';
    this.busy.set(true);
    try {
      const r = await this.cloud.talk<T>('POST', 'arena', order);
      return r.status === 200 && r.body ? r.body : SAY[r.body?.error ?? 'server'] ?? 'ต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง';
    } finally { this.busy.set(false); }
  }
}
