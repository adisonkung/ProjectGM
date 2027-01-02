import { HeroStarsComponent } from '../../shared/hero-stars.component';
import { PAGE_PACKS, SUMMON_SEALS, SUMMON_SEAL_COST } from '../../core/data/summon-seals';
import { SummonButtonComponent } from './summon-button.component';
import { GuideSection, SummonGuideComponent } from './summon-guide.component';
import { SummonCampaign } from './summon-campaign.component';
import { CitadelFrameComponent } from '../../shared/citadel-frame.component';
import { TowerOrnamentComponent } from '../tower/tower-ornament.component';
import { Component, computed, ElementRef, inject, signal, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { HERO_BY_ID, HEROES } from '../../core/data/heroes';
import { CLASS_NAME } from '../../core/data/classes';
import { GACHA } from '../../core/data/stars';
import { GachaService } from '../../core/services/gacha.service';
import { InboxService } from '../../core/services/inbox.service';
import { SaveService } from '../../core/services/save.service';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { HeroPortraitComponent } from '../../shared/hero-portrait.component';
import { IconComponent } from '../../shared/icon.component';
import { SummonPull } from './summon-scene.component';
import { SummonBookComponent } from './summon-book/summon-book.component';
import { heroArt } from '../../core/data/hero-art';
import { cardFace, filmArt } from '../../core/data/small-art';
import { SoundService } from '../../core/services/sound.service';

/**
 * Featured art of the standard pool (illustration only: no rate-up). The epithet / Latin name are display copy for
 * the banner name plate; a missing or unknown hero falls back to the first roster hero that has banner art.
 */
const FEATURED = { id: 'lucien', epithet: 'THE BLACK SAINT', latin: 'Lucien Valthorne' };

/** Summon gate (layout B, user 2026-11-22): full-screen featured banner, pool tabs, pity + ×1/×10. Base rarity 1★–3★ · pity · duplicates → Hero Memory (develop any hero to 6★ on its detail page) */
@Component({
  selector: 'app-gacha',
  host: { class: 'summon-classic' },
  imports: [HeroStarsComponent, SummonButtonComponent, SummonGuideComponent, CitadelFrameComponent, TowerOrnamentComponent, HomeGlyphComponent, HeroPortraitComponent, IconComponent, RouterLink, SummonBookComponent, CollectionHeaderComponent],
  templateUrl: './gacha.component.html',
  styleUrls: ['./gacha.component.scss', './gacha-trade.scss'],
})
export class GachaComponent {
  private readonly save = inject(SaveService);
  private readonly gacha = inject(GachaService);
  private readonly inbox = inject(InboxService);
  private readonly sound = inject(SoundService);

  readonly G = GACHA;
  readonly seals = SUMMON_SEALS;
  readonly costs = SUMMON_SEAL_COST;
  readonly standardSeals = computed(() => this.save.state().inventory[SUMMON_SEALS.standard.id] ?? 0);
  get freeSummons(): boolean { return this.gacha.freeSummons; }
  canAfford(n: 1 | 10): boolean { return this.freeSummons || this.standardSeals() >= (n === 10 ? SUMMON_SEAL_COST.multi : SUMMON_SEAL_COST.single); }
  readonly info = signal<'banner' | GuideSection | null>(null);
  readonly guideSection = computed(() => {
    const section = this.info();
    return section === 'banner' ? null : section;
  });
  readonly showResults = signal(false);
  readonly pending = signal<1 | 10 | null>(null);
  readonly confirmDialog = viewChild.required<ElementRef<HTMLDialogElement>>('confirmDialog');
  readonly book = viewChild(SummonBookComponent);
  readonly bookReady = computed(() => {
    const book = this.book();
    return !book || book.fallback() || !book.loading();
  });
  readonly pendingCost = computed(() => this.pending() === 10 ? SUMMON_SEAL_COST.multi : SUMMON_SEAL_COST.single);
  readonly lastCount = signal<1 | 10>(1);
  readonly pity = computed(() => this.save.state().pity ?? 0);
  readonly pool = HEROES;
  readonly preview = HEROES.slice(0, 5).map(h => ({ ...h, portrait: cardFace(h.id) }));
  private readonly featuredId = HERO_BY_ID[FEATURED.id] && heroArt(FEATURED.id)?.banner ? FEATURED.id : HEROES.find(h => heroArt(h.id)?.banner)?.id;
  readonly featured = this.featuredId ? {
    name: HERO_BY_ID[this.featuredId].name,
    epithet: this.featuredId === FEATURED.id ? FEATURED.epithet : '',
    latin: this.featuredId === FEATURED.id ? FEATURED.latin : this.featuredId.charAt(0).toUpperCase() + this.featuredId.slice(1),
  } : null;
  readonly showcase = heroArt(this.featuredId)?.banner;
  private readonly reducedMotion = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** looping banner video while idle; paused out of the DOM during the summon cinematic, still under reduced motion */
  readonly featuredVideo = computed(() => (this.reducedMotion || this.playing() ? undefined : filmArt(heroArt(this.featuredId)?.bannerVideo)));
  readonly campaign: SummonCampaign = { id: 'standard', kind: 'standard', label: 'อัญเชิญปกติ', title: 'เสียงเรียกแห่งดวงดาว', subtitle: 'เหล่าวีรชนแห่งเอลเดอร์เวย์น', art: this.showcase };
  readonly infoDialog = viewChild.required<ElementRef<HTMLDialogElement>>('infoDialog');
  readonly resultsDialog = viewChild.required<ElementRef<HTMLDialogElement>>('resultsDialog');
  openInfo(kind: 'banner' | GuideSection): void {
    this.info.set(kind);
    if (!this.infoDialog().nativeElement.open) this.infoDialog().nativeElement.showModal();
    this.infoDialog().nativeElement.querySelector<HTMLElement>('.modal-body')?.scrollTo(0, 0);
  }
  closeInfo(): void { this.infoDialog().nativeElement.close(); }
  openResults(): void {
    if (!this.results().length || this.playing() || this.pending()) return;
    this.showResults.set(true);
    this.resultsDialog().nativeElement.showModal();
  }
  /** the summon book ends on its own card summary; "ผลครั้งล่าสุด" on the page still opens the results list */
  finishSummon(): void { this.playing.set(false); }
  summonAgain(): void { this.playing.set(false); this.summon(this.lastCount()); }
  readonly gems = computed(() => this.save.state().gems);
  /** pulls left until the guaranteed 3★ */
  readonly pityLeft = computed(() => GACHA.pity - (this.save.state().pity ?? 0));
  readonly rate3 = Math.round((GACHA.rates[3] ?? 0) * 100);
  readonly results = signal<SummonPull[]>([]);
  /** the summon cinematic is playing (results grid shows once it ends / is skipped) */
  readonly playing = signal(false);
  readonly error = signal<string | null>(null);

  /** the server is rolling: no second pull before its answer */
  private rolling = false;

  summon(n: 1 | 10): void {
    if (this.playing() || this.pending() || this.rolling) return;
    if (!this.canAfford(n)) {
      this.openTrade(n);
      return;
    }
    this.resultsDialog().nativeElement.close();
    this.showResults.set(false);
    this.error.set(null);
    this.pending.set(n);
    this.confirmDialog().nativeElement.showModal();
  }
  // ---------------------------------------------------------------- pages for gems
  readonly packs = PAGE_PACKS;
  readonly tradeDialog = viewChild.required<ElementRef<HTMLDialogElement>>('tradeDialog');
  /** pages the summon needs that the player asked for, when that is why the window opened */
  readonly short = signal<number | null>(null);
  readonly bought = signal(0);
  /** pages that lie in letters nobody opened yet: nobody should pay for what is waiting there */
  private readonly lettersWithPages = computed(() => this.inbox.mails().filter(m => m.claimable && m.rewards.some(r => r.id === SUMMON_SEALS.standard.id)));
  readonly inLetters = computed(() => this.lettersWithPages().flatMap(m => m.rewards).reduce((n, r) => (r.id === SUMMON_SEALS.standard.id ? n + r.count : n), 0));
  takeFromLetters(): void { const n = this.inLetters(); for (const m of this.lettersWithPages()) this.inbox.claim(m.id); this.bought.update(b => b + n - this.inLetters()); }
  openTrade(n?: 1 | 10): void {
    this.inbox.refresh();
    this.short.set(n ? (n === 10 ? SUMMON_SEAL_COST.multi : SUMMON_SEAL_COST.single) : null);
    this.bought.set(0);
    this.error.set(null);
    this.resultsDialog().nativeElement.close();
    this.tradeDialog().nativeElement.showModal();
  }
  buyPages(pages: 1 | 10): void { if (this.gacha.buyPages(pages)) this.bought.update(n => n + pages); }
  cancelSummon(): void {
    this.pending.set(null);
    this.confirmDialog().nativeElement.close();
  }
  async confirmSummon(): Promise<void> {
    const n = this.pending();
    if (!n || this.playing() || !this.bookReady()) return;
    // Consume the pending intent before spending; rapid clicks cannot repeat a transaction.
    this.cancelSummon();
    this.rolling = true;
    const r = await this.gacha.summon(n);
    this.rolling = false;
    if (!r) {
      this.error.set(this.canAfford(n) ? 'เซิร์ฟเวอร์ยังไม่ตอบ ถ้าอัญเชิญไปแล้ว ฮีโร่จะเข้ามาเองเมื่อต่อได้' : 'หน้าตำราดาราไม่พอ');
      return;
    }
    this.error.set(null);
    this.info.set(null);
    this.showResults.set(false);
    this.results.set(r.map(x => ({ ...x, name: HERO_BY_ID[x.templateId].name, cls: CLASS_NAME[HERO_BY_ID[x.templateId].cls] })));
    this.lastCount.set(n);
    this.sound.play('summon');
    this.playing.set(true);
  }
  readonly portrait = cardFace;
}
