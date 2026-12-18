import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DecimalPipe } from '@angular/common';
import { TowerLayout } from '../tower/tower-layout';
import { RegulusLobby } from './regulus-lobby';
import { RAIDS, RAID_LIMIT, RAID_MILESTONES, Raid } from '../../core/data/regulus';
import { raidWins } from '../../core/rules/regulus';
import { SaveService } from '../../core/services/save.service';

@Component({
  imports: [RouterLink, DecimalPipe, RegulusLobby],
  template: `@if (desktop()) {
    <app-regulus-lobby [wins]="wins()" />
  } @else { <main>
    <header>
      <a routerLink="/dungeons">‹ ดันเจี้ยน</a
      ><a routerLink="/armory" [queryParams]="{ tab: 'artifacts' }">คลังอาร์ติแฟกต์ ›</a>
    </header>
    <article>
      <small>WEEKLY BOSS　 /　 REGULUS</small>
      <h1>จักรพรรดิแห่งคลังสมบัติ</h1>
      <p>ทำลายศิลาทับทิมใต้บัลลังก์ลอยฟ้าทั้งคู่ แล้วทำลายศิลาพลังงานในเฟส 2 ระวังทัณฑ์ศาสตราถล่มหล้าที่เล็งเลนซึ่งมีฮีโร่มากที่สุด ตัดจังหวะหอกสั่งตาย และใช้ Break หยุดพิพากษาพันศาสตรา</p>
      <nav aria-label="ความยาก">
        @for (t of tiers; track t.id) {
          <button [attr.aria-pressed]="tier() === t" (click)="tier.set(t)">{{ t.name }}</button>
        }
      </nav>
      @let d = tier();
      <section>
        <b>อาร์ติแฟกต์ ×{{ d.count }}　 ผงดารา {{ d.dust }}　 ทอง {{ d.gold | number }}</b>
        <p>โอกาสต่อชิ้น　 3★ {{ d.rates[0] }}%　 4★ {{ d.rates[1] }}%　 5★ {{ d.rates[2] }}%</p>
        <p>สุ่มเพิ่ม 1 อย่างจากผงดารา อาร์ติแฟกต์ หรือแก่นวัตถุโบราณ</p>
      </section>
      <b>ชนะสัปดาห์นี้ {{ wins() }} / {{ limit }}　·　ใช้สิทธิ์ร่วมกันทุกระดับ</b>
      <nav>
        @for (g of gifts; track g) {
          <span [class.claimed]="$index < wins()">{{ $index < wins() ? '✓' : $index + 1 + ' ·' }} {{ g }}</span>
        }
      </nav>
      <p>แพ้ไม่เสียสิทธิ์ · รีเซ็ตวันจันทร์ 00.00 น. · คลั่งที่ 120 วินาที</p>
      <footer>
        <a routerLink="/team">จัดทีม</a>
        @if (wins() < limit && hasTeam()) {
          <a class="fight" routerLink="/battle" [queryParams]="{ raid: d.id, go: 1 }">เข้าท้าทาย　›</a>
        } @else {
          <b>{{ wins() >= limit ? 'รับรางวัลครบสัปดาห์แล้ว' : 'จัดทีมก่อนเข้าท้าทาย' }}</b>
        }
      </footer>
    </article>
  </main> }`,
  styles: [
    `
      :host {
        display: block;
        height: 100%;
        overflow: auto;
        color: #f9e8c9;
        background: #0e0c19;
      }
      main {
        min-height: 100%;
        padding: 3vh 5vw;
        background:
          linear-gradient(90deg, #090917fa 12%, #130e1adc 39%, transparent 79%),
          url(/regulus/cutin.webp) right center/cover;
      }
      header,
      nav,
      footer {
        display: flex;
        align-items: center;
        gap: 14px;
      }
      header {
        justify-content: space-between;
      }
      article {
        width: min(555px, 52vw);
        margin: 6vh 0 3vh;
        font: 500 clamp(14px, 1.13vw, 18px)/1.65 var(--title);
      }
      h1 {
        font: 700 clamp(28px, 3vw, 50px)/1.35 var(--title);
        margin: 6px 0;
        color: #ffe5a0;
      }
      small {
        color: #edbd76;
        letter-spacing: 0.27em;
      }
      p {
        color: #e1d4c8;
        font-size: 0.9em;
        margin: 8px 0 14px;
      }
      button,
      span,
      a {
        color: inherit;
        background: #141220dd;
        border: 1px solid #ac8861;
        padding: 9px 20px;
        font: 700 16px var(--title);
        text-decoration: none;
      }
      button,
      span {
        flex: 1;
        text-align: center;
        cursor: pointer;
      }
      span {
        font-size: 0.85em;
        padding: 6px;
        cursor: default;
      }
      button[aria-pressed='true'],
      .fight {
        background: linear-gradient(#a63835, #591421);
        border-color: #ffdc86;
        box-shadow: inset 0 0 0 3px #411923;
      }
      button:hover,
      a:hover {
        filter: brightness(1.4);
      }
      section {
        padding: 16px 0 4px;
        border-block: 1px solid #ffd98161;
        margin: 16px 0;
      }
      b,
      .claimed {
        color: #ffdc8c;
      }
      nav,
      footer {
        margin-top: 14px;
      }
      .fight {
        flex: 1;
        text-align: center;
        font-size: 19px;
      }
    `,
  ],
})
export class RegulusComponent {
  readonly desktop = inject(TowerLayout).desktop;
  readonly tiers = RAIDS;
  readonly limit = RAID_LIMIT;
  readonly gifts = RAID_MILESTONES.map(g => (g.kind === 'dust' ? 'ผงดารา ' : 'แก่น ') + g.amount);
  readonly tier = signal<Raid>(RAIDS[0]);
  private readonly save = inject(SaveService);
  private readonly now = signal(Date.now());
  readonly wins = computed(() => raidWins(this.save.state(), this.now()));
  readonly hasTeam = computed(() => this.save.state().team.length > 0);
  constructor() {
    const timer = setInterval(() => this.now.set(Date.now()), 10000);
    inject(DestroyRef).onDestroy(() => clearInterval(timer));
  }
}
