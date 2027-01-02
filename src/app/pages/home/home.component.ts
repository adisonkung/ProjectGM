import { currentViewport } from '../../core/game-viewport';
import { STATION_DEFS, stationView } from '../../core/rules/stations';
import { merchantNew } from '../../core/rules/merchant';
import { IslandProfileComponent } from '../../shared/island-profile.component';
import { A11yModule } from '@angular/cdk/a11y';
import { Component, computed, effect, HostListener, inject, OnDestroy, OnInit, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ARENA_FLOOR } from '../../core/data/arena';
import { DAILY_BONUS } from '../../core/data/economy';
import { HERO_ART, heroArt } from '../../core/data/hero-art';
import { HEROES } from '../../core/data/heroes';
import { STAGES } from '../../core/data/stages';
import { dailyBonusLeft, ensureDaily } from '../../core/rules/rewards';
import { dotOn } from '../../core/settings';
import { AccountService } from '../../core/services/account.service';
import { IslandService } from '../../core/services/island.service';
import { RosterService } from '../../core/services/roster.service';
import { SaveService } from '../../core/services/save.service';
import { HOME_EVENTS, HomeEvent, MenuTile, WORLD_BOSS, menuTiles } from './home-mock';
import { MissionService } from '../../core/services/mission.service';
import { GuildService } from '../../core/services/guild.service';
import { ArenaService } from '../../core/services/arena.service';
import { ChatStripComponent } from '../chat/chat-strip.component';
import { ChatWindowComponent } from '../chat/chat-window.component';
import { MailWindowComponent } from '../inbox/mail-window.component';
import { NewsWindowComponent } from '../inbox/news-window.component';
import { HomeBagComponent } from './home-bag.component';
import { HomeCardArtComponent } from './home-card-art.component';
import { HomeIconComponent } from './home-icon.component';
import { HomeMenuComponent } from './home-menu.component';
import { HomeMotionDirective } from './home-motion.directive';
import { HomeGlyphComponent } from '../../shared/home-glyph.component';
import { HomeToolbarComponent } from './home-toolbar.component';
import { cardFace, face, filmArt, keyArt, smallArt } from '../../core/data/small-art';
import { NextArt } from '../../loading/next-art.service';
import { CLIMB_ART } from '../tower/tower-climb-art';

/** layout is authored on a 1600 × 900 board and scaled to the window (landscape only) */
const BOARD_W = 1600, BOARD_H = 900, MIN_SCALE = 0.55, MAX_SCALE = 1.2;

export const HOME_NAV = [
  { path: '/heroes', icon: 'hero', th: 'ฮีโร่', en: 'HEROES' },
  { path: '/team', icon: 'squad', th: 'จัดทัพ', en: 'SQUAD' },
  // user 2026-11-28: the main-menu slot opens the Anvil forge (the armory stays reachable from the forge rail)
  { path: '/forge', icon: 'forge', th: 'โรงตีเหล็ก', en: 'FORGE' },
  { path: '/gacha', icon: 'summon', th: 'อัญเชิญ', en: 'SUMMON' },
  // user 2026-12-03: guild before the Sky Isle
  { path: '/guild', icon: 'guild', th: 'กิลด์', en: 'GUILD' },
  { path: '/island', icon: 'isle', th: 'เกาะลอยฟ้า', en: 'SKY ISLE' },
] as const;

/**
 * K7 home (user 2026-11-19): banner-led lobby, black glass + amber selection.
 * The Sky Isle moved to its own page (`/island`). Events / world boss are mock (home-mock.ts); mail + news are real (pages/inbox).
 */
@Component({
  selector: 'app-home',
  imports: [A11yModule, RouterLink, IslandProfileComponent, HomeGlyphComponent, HomeCardArtComponent, HomeToolbarComponent, HomeIconComponent, HomeMotionDirective, HomeBagComponent, ChatStripComponent, ChatWindowComponent, MailWindowComponent, NewsWindowComponent, HomeMenuComponent],
  templateUrl: './home.component.html',
  styleUrl: './home.component.scss',
})
export class HomeComponent implements OnInit, OnDestroy {
  private readonly save = inject(SaveService);
  private readonly roster = inject(RosterService);
  private readonly isl = inject(IslandService);
  private readonly router = inject(Router);
  private readonly nextArt = inject(NextArt);
  private readonly route = inject(ActivatedRoute);
  readonly account = inject(AccountService);

  // ---------------------------------------------------------------- scale to window
  readonly scale = signal(1);
  readonly boardW = signal(BOARD_W);
  readonly boardH = signal(BOARD_H);
  @HostListener('window:resize')
  fit(): void {
    const { width: w, height: h } = currentViewport();
    const k = Math.max(MIN_SCALE, Math.min(MAX_SCALE, w / BOARD_W, h / BOARD_H));
    this.scale.set(k);
    this.boardW.set(w / k);
    this.boardH.set(h / k);
  }

  // ---------------------------------------------------------------- data
  readonly nav = HOME_NAV;
  /** guild badge: in a guild and today's check-in is still waiting */
  readonly guildBadge = inject(GuildService).badge;
  private readonly missions = inject(MissionService);
  private readonly arena = inject(ArenaService);
  /** somebody attacked while the player was away */
  readonly attacks = computed(() => (dotOn('arena') ? this.arena.attacks() : 0));
  readonly arenaLine = computed(() => (!this.arena.online() ? 'ต้องเข้าสู่ระบบ' : !this.arena.unlocked() ? `เปิดที่หอคอยชั้น ${ARENA_FLOOR}` : this.attacks() ? `มีคนบุกทีมคุณ ${this.attacks()} ครั้ง` : 'ท้าทีมของผู้เล่นอื่น'));
  /** menu tiles with the live mission badge */
  readonly tiles = computed<MenuTile[]>(() => menuTiles(this.missions.ready()));
  readonly events = HOME_EVENTS;
  readonly boss = WORLD_BOSS;
  readonly totalFloors = STAGES.length;
  readonly cleared = computed(() => this.save.state().cleared);
  readonly nextFloor = computed(() => Math.min(this.cleared() + 1, this.totalFloors));

  /** automatic background = the island's main hero banner (falls back to the first team hero with art) */
  private readonly autoBanner = computed(() => {
    const s = this.save.state();
    const ids = [s.heroes.find(h => h.uid === this.isl.mainHeroUid())?.templateId,
      ...s.team.map(t => s.heroes.find(h => h.uid === t.uid)?.templateId)];
    return ids.find(id => id && heroArt(id)?.banner) ?? 'kael';
  });
  /** hero whose banner fills the home screen: the banner picker's choice, else automatic */
  readonly bannerHero = computed(() => {
    const id = this.account.bannerId();
    return id !== 'auto' && this.ownedBanners().some(o => o.id === id) ? id : this.autoBanner();
  });
  readonly background = computed(() => keyArt(heroArt(this.bannerHero())?.banner ?? 'banners/kael.webp'));
  readonly bannerDrop = computed(() => heroArt(this.bannerHero())?.bannerDrop ?? 0);
  readonly reducedMotion = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** looping animated banner (muted) — none under reduced motion, the still is its poster */
  readonly backgroundVideo = computed(() => (this.reducedMotion ? undefined : filmArt(heroArt(this.bannerHero())?.bannerVideo)));

  // ---------------------------------------------------------------- banner picker
  /** owned heroes that have banner art, in roster order */
  readonly ownedBanners = computed(() => {
    const owned = new Set(this.save.state().heroes.map(h => h.templateId));
    return HEROES.filter(t => owned.has(t.id) && HERO_ART[t.id]?.banner)
      .map(t => ({ id: t.id, name: t.name, banner: HERO_ART[t.id].banner!, video: !!HERO_ART[t.id].bannerVideo }));
  });
  readonly small = smallArt;
  readonly bannerOpen = signal(false);
  openBanners(): void { this.menuOpen.set(false); this.bannerOpen.set(true); }
  readonly bagOpen = signal(false);
  openBag(): void { this.menuOpen.set(false); this.bannerOpen.set(false); this.bagOpen.set(true); }
  /** mailbox / announcements window (user 2026-11-30) */
  readonly panel = signal<'mail' | 'news' | 'chat' | null>(null);
  openPanel(p: 'mail' | 'news' | 'chat'): void { this.menuOpen.set(false); this.bannerOpen.set(false); this.panel.set(p); }
  pickBanner(id: string): void { this.account.setBanner(id); }

  readonly readyCount = computed(() => this.save.state().heroes.filter(h => {
    const p = this.roster.progress(h);
    return p.state === 'BREAKTHROUGH_READY' || this.roster.skills(h).some(v => v.next && !v.blocked);
  }).length);
  /** island badge (user 2026-11-30): new island events, a station with produce to collect, or a new airship stock */
  private readonly clock = signal(this.save.now());
  private readonly clockTick = effect(onCleanup => {
    const id = setInterval(() => this.clock.set(this.save.now()), 30_000);
    onCleanup(() => clearInterval(id));
  });
  readonly islandNews = computed(() => {
    const now = this.clock(), g = { ...this.save.state(), island: this.isl.island() };
    const ready = STATION_DEFS.filter(d => { const v = stationView(g, d.buildingId, now); return v.open && v.ready; }).length;
    return this.isl.island().pendingEvents.length + ready + (merchantNew(g, now) && g.cleared > 0 ? 1 : 0);
  });
  /** the red dot on a place of the main menu (each kind can be switched off on the settings page) */
  dot(path: string): boolean {
    return path === '/heroes' ? dotOn('heroes') && !!this.readyCount() : path === '/island' ? dotOn('island') && !!this.islandNews()
      : path === '/guild' && dotOn('guild') && this.guildBadge();
  }
  readonly dailyLeft = computed(() => {
    const daily = ensureDaily(this.save.state().daily, new Date(this.save.now()));
    return Object.keys(DAILY_BONUS).reduce((sum, pool) => sum + dailyBonusLeft(daily, pool), 0);
  });

  // ---------------------------------------------------------------- event banner carousel
  readonly slide = signal(0);
  private timer?: ReturnType<typeof setInterval>;
  private swipeX: number | null = null;
  show(i: number): void {
    const n = this.events.length;
    this.slide.set(((i % n) + n) % n);
    this.restartAuto();
  }
  private restartAuto(): void {
    clearInterval(this.timer);
    const reduced = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reduced) this.timer = setInterval(() => this.slide.update(i => (i + 1) % this.events.length), 5000);
  }
  swipeStart(e: PointerEvent): void { this.swipeX = e.clientX; }
  swipeEnd(e: PointerEvent, ev: HomeEvent): void {
    const start = this.swipeX;
    this.swipeX = null;
    if (start === null) return;
    const dx = e.clientX - start;
    if (Math.abs(dx) > 30) this.show(this.slide() + (dx < 0 ? 1 : -1));
    else this.open(ev.route);
  }

  // ---------------------------------------------------------------- menu + notices
  readonly menuOpen = signal(false);
  readonly notice = signal<string | null>(null);
  private noticeTimer?: ReturnType<typeof setTimeout>;
  toggleMenu(): void { this.menuOpen.update(v => !v); }
  @HostListener('document:keydown.escape')
  closeMenu(): void {
    if (this.panel()) return; // the mail / news window handles its own Esc
    this.menuOpen.set(false); this.bannerOpen.set(false); this.bagOpen.set(false);
  }
  /** real page if the entry has one, otherwise the feature is still mock → short notice */
  open(route?: string): void {
    if (route) { this.menuOpen.set(false); void this.router.navigateByUrl(route); return; }
    this.soon();
  }
  tile(t: MenuTile): void { if (t.action === 'banners') this.openBanners(); else this.open(t.route); }
  soon(): void {
    clearTimeout(this.noticeTimer);
    this.notice.set('เร็ว ๆ นี้ — ฟีเจอร์นี้ยังไม่เปิดให้เล่น');
    this.noticeTimer = setTimeout(() => this.notice.set(null), 1800);
  }

  readonly embers = Array.from({ length: 12 }, (_, k) => ({ left: (k * 53) % 420, dur: 3.2 + (k % 4) * 0.7, delay: (k * 0.61) % 3 }));

  useCardFallback(event: Event, fallback: string): void {
    const image = event.target as HTMLImageElement;
    if (image.getAttribute('src') === fallback) return;
    image.classList.add('fallback');
    image.src = fallback;
  }

  ngOnInit(): void {
    // the banner tile on other pages' menu lands here (/home?banners=1)
    if (this.route.snapshot.queryParamMap.get('banners') === '1') this.bannerOpen.set(true);
    this.fit();
    this.isl.sync();
    this.restartAuto();
    // what most of the next pages show: the owned heroes' faces, the shared icon sheets, the way up the tower
    const ids = this.save.state().heroes.map(h => h.templateId);
    this.nextArt.soon([...ids.map(face), '/small/ui/symbols/utility.webp', '/small/ui/symbols/emblems.webp', CLIMB_ART.base, CLIMB_ART.loop, ...ids.map(cardFace)]);
  }
  ngOnDestroy(): void {
    clearInterval(this.timer);
    clearTimeout(this.noticeTimer);
  }
}
