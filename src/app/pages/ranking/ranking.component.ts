import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import type { Ranking } from '../../../../server/src/wire';
import { GUILD_CRESTS } from '../../core/data/guild';
import { heroArt } from '../../core/data/hero-art';
import { tierOf } from '../../core/rules/arena';
import { guildLevel } from '../../core/rules/guild';
import { CloudService } from '../../core/services/cloud.service';
import { PageLoader } from '../../loading/page-loader.service';
import { FaceComponent } from '../../shared/face.component';
import { GuildShieldComponent } from '../guild/guild-shield.component';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';

export type Board = 'tower' | 'power' | 'arena' | 'guilds';
/** one line of any board */
interface Line { place: number; me: boolean; name: string; under: string; value: string; more: string; look: string; crest: number | null }
const NUMERAL = ['I', 'II', 'III'];
const num = (n: number): string => n.toLocaleString('en-US');

/** Who stands where (2 January 2027): the tower, the power of the team, the guilds. Names are those of the islands. */
@Component({
  selector: 'app-ranking',
  imports: [CollectionHeaderComponent, FaceComponent, GuildShieldComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './ranking.component.html',
  styleUrl: './ranking.component.scss',
})
export class RankingComponent {
  private readonly cloud = inject(CloudService);
  readonly boards: { id: Board; label: string; rule: string }[] = [
    { id: 'tower', label: 'หอคอย', rule: 'นับชั้นที่ผ่านรวมทั้งปกติและฝันร้าย ถ้าเท่ากัน คนที่ถึงก่อนอยู่สูงกว่า' },
    { id: 'power', label: 'พลังทีม', rule: 'พลังรวมของฮีโร่ในทีมที่จัดไว้ตอนนี้' },
    { id: 'arena', label: 'ประลอง', rule: 'แต้มประลองของสัปดาห์นี้ นับเฉพาะคนที่เคยลงสนาม' },
    { id: 'guilds', label: 'กิลด์', rule: 'นับ EXP กิลด์ที่สมาชิกช่วยกันเช็กอิน' },
  ];
  /** `?board=arena` opens that one */
  readonly board = signal<Board>(this.boards.find(b => b.id === inject(ActivatedRoute).snapshot.queryParamMap.get('board'))?.id ?? 'tower');
  readonly data = signal<Ranking | null>(null);
  readonly failed = signal(false);
  /** other players are only known with an account */
  readonly open = computed(() => !!this.cloud.player());
  readonly rule = computed(() => this.boards.find(b => b.id === this.board())!.rule);

  readonly lines = computed<Line[]>(() => {
    const d = this.data(), b = this.board();
    if (!d) return [];
    if (b === 'guilds') return d.guilds.map(g => ({ place: g.place, me: g.me, name: g.name, under: `หัวกิลด์ ${g.leader || 'ยังไม่มีชื่อ'}, สมาชิก ${g.members} คน`, value: `เลเวล ${guildLevel(g.exp).level}`, more: `EXP ${num(g.exp)}`, look: '', crest: g.crest }));
    return d[b].map(p => ({ place: p.place, me: p.me, name: p.name, under: p.guild ? `กิลด์ ${p.guild}` : 'ไม่มีกิลด์', look: p.look, crest: null,
      ...(b === 'tower' ? { value: `${p.cleared + p.nightmare} ชั้น`, more: p.nightmare ? `ปกติ ${p.cleared}, ฝันร้าย ${p.nightmare}` : '' } : b === 'arena' ? { value: `${num(p.points)} แต้ม`, more: `ชั้น${tierOf(p.points).name}` } : { value: num(p.power), more: `ผ่านหอคอยชั้น ${p.cleared}` }) }));
  });
  /** second, first, third: the way they stand */
  readonly podium = computed(() => [1, 0, 2].map(i => this.lines()[i]).filter((l): l is Line => !!l && l.place <= 3).map(l => ({ ...l, numeral: NUMERAL[l.place - 1],
    picture: l.crest === null ? heroArt(l.look.split('/')[0])?.portrait ?? 'ui/eldervane/citadel.webp' : null, cloth: l.crest === null ? null : (GUILD_CRESTS[l.crest] ?? GUILD_CRESTS[0]).fill })));
  readonly rest = computed(() => this.lines().filter(l => l.place > 3));
  readonly mine = computed(() => this.lines().find(l => l.me) ?? null);
  /** what would bring the player onto this board */
  readonly way = computed(() => ({ tower: { text: 'ผ่านหอคอยชั้นแรกเพื่อขึ้นอันดับ', go: 'ไปหอคอย', to: '/tower' }, power: { text: 'จัดทีมเพื่อขึ้นอันดับ', go: 'จัดทีม', to: '/team' }, arena: { text: 'ประลองสักครั้งเพื่อขึ้นอันดับ', go: 'ไปลานประลอง', to: '/arena' }, guilds: { text: 'คุณยังไม่มีกิลด์', go: 'ไปหน้ากิลด์', to: '/guild' } })[this.board()]);

  constructor() { inject(PageLoader).hold(this.load()); }

  async load(): Promise<void> {
    if (!this.open()) return;
    this.failed.set(false);
    const r = await this.cloud.talk<Ranking>('GET', 'ranking');
    if (r.status === 200 && r.body) this.data.set(r.body); else this.failed.set(true);
  }

  key(event: KeyboardEvent): void {
    const d = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!d) return;
    event.preventDefault();
    const n = (this.boards.findIndex(b => b.id === this.board()) + d + this.boards.length) % this.boards.length;
    this.board.set(this.boards[n].id);
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('[role="tab"]')[n]?.focus();
  }
}
