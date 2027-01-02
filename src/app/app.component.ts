import { GameViewport } from './core/game-viewport';
import { LandscapeGuardComponent } from './landscape-guard.component';
import { Component, computed, DestroyRef, effect, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { filter, map } from 'rxjs';
import { NavigationEnd, Router, RouterLink, RouterOutlet } from '@angular/router';
import { AccountService } from './core/services/account.service';
import { CloudService } from './core/services/cloud.service';
import { DeviceService } from './core/services/device.service';
import { PageLoader } from './loading/page-loader.service';
import { PageCurtainComponent } from './loading/page-curtain.component';
import { MissionService } from './core/services/mission.service';
import { MusicService } from './core/services/music.service';
import { ProblemService } from './core/services/problem.service';
import { SaveService } from './core/services/save.service';
import { SoundService } from './core/services/sound.service';
import { CloudNoticeComponent } from './shared/cloud-notice.component';
import { CloudTakenComponent } from './shared/cloud-taken.component';
import { CloudWaitComponent } from './shared/cloud-wait.component';
import { IconComponent } from './shared/icon.component';
import { CitadelFrameComponent } from './shared/citadel-frame.component';
import { CitadelIconComponent } from './shared/citadel-icon.component';
import { CollectionHeaderComponent } from './pages/heroes/collection-header.component';
import { ReportWindowComponent } from './pages/report/report-window.component';

export interface NavItem {
  path: string;
  label: string;
  icon: string;
  caption?: string;
  /** url prefixes that light this tab up (island-hub pages count as the island) */
  match: string[];
}

/**
 * Main menu = the core loops only. Everything that lives on the island (tower, dungeons, forge, armory, lab …)
 * is reached by tapping its building — those pages light up the island tab.
 */
export const MAIN_NAV: NavItem[] = [
  { path: '/home', label: 'เกาะ', icon: 'home', match: ['/home', '/island', '/tower', '/dungeons', '/forge', '/armory', '/battle', '/lab'] },
  { path: '/heroes', label: 'ฮีโร่', icon: 'heroes', match: ['/heroes'] },
  { path: '/team', label: 'จัดทัพ', icon: 'team', match: ['/team'] },
  { path: '/gacha', label: 'อัญเชิญ', icon: 'summon', match: ['/gacha'] },
];

/** Existing game destinations share the reviewed lobby navigation. */
export const LOBBY_NAV: NavItem[] = [
  { path: '/home', label: 'หน้าหลัก', caption: 'HOME', icon: 'home', match: ['/home'] },
  { path: '/heroes', label: 'ฮีโร่', caption: 'HEROES', icon: 'heroes', match: ['/heroes'] },
  { path: '/team', label: 'จัดทัพ', caption: 'FORMATION', icon: 'armory', match: ['/team'] },
  { path: '/armory', label: 'อุปกรณ์', caption: 'GEAR', icon: 'shield', match: ['/armory', '/forge'] },
  { path: '/gacha', label: 'อัญเชิญ', caption: 'SUMMON', icon: 'summon', match: ['/gacha'] },
  { path: '/tower', label: 'ผจญภัย', caption: 'ADVENTURE', icon: 'tower', match: ['/tower', '/dungeons'] },
];

@Component({
  selector: 'app-root',
  imports: [ReportWindowComponent, CloudNoticeComponent, CloudTakenComponent, CloudWaitComponent, LandscapeGuardComponent, PageCurtainComponent, RouterOutlet, RouterLink, IconComponent, CitadelFrameComponent, CitadelIconComponent, CollectionHeaderComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent {
  readonly save = inject(SaveService);
  readonly account = inject(AccountService);
  readonly cloud = inject(CloudService);
  readonly problems = inject(ProblemService);
  private readonly router = inject(Router);
  readonly nav = computed(() => this.fantasy() ? LOBBY_NAV : MAIN_NAV);

  private readonly url = toSignal(
    this.router.events.pipe(filter(e => e instanceof NavigationEnd), map(e => (e as NavigationEnd).urlAfterRedirects)),
    { initialValue: '' },
  );
  readonly loader = inject(PageLoader);
  /** which header a page has is known with its first address: nothing to load for the wrong one before that */
  readonly placed = computed(() => this.url() !== '');
  readonly titleScreen = computed(() => /^\/([?#]|$)/.test(this.url()));
  readonly bare = computed(() => this.titleScreen() || /^\/(welcome|admin)([?#]|$)/.test(this.url()));
  readonly active = computed(() => {
    const u = this.url().split(/[?#]/)[0];
    return this.nav().find(n => n.match.some(m => u === m || u.startsWith(m + '/')))?.path ?? null;
  });
  /** Battle owns the field and HUD. */
  readonly fight = computed(() => /^\/(battle|lab)(\/|\?|$)/.test(this.url()));
  /** The roster owns an internal scroll area; the other immersive scenes size themselves. */
  readonly rosterPage = computed(() => /^\/heroes([?#]|$)/.test(this.url()));
  /** One hero (user 2026-11-30): the same top bar as the other pages (back / wallet / bag / news / mail / menu), still under the 75 % zoom. */
  readonly heroDetailPage = computed(() => /^\/heroes\/[^/?#]+/.test(this.url()));
  readonly teamArchivePage = computed(() => /^\/team([?#]|$)/.test(this.url()));
  readonly armorySealPage = computed(() => /^\/armory([?#]|$)/.test(this.url()));
  /** Desktop Anvil forge: own header like the armory, normal document scrolling. */
  readonly forgeAnvilPage = computed(() => /^\/forge([?#]|$)/.test(this.url()));
  /** Desktop Milestone Climb tower: own header like the armory, normal document scrolling. */
  readonly towerClimbPage = computed(() => /^\/tower([?#]|$)/.test(this.url()));
  /** Desktop dungeons (daily and weekly): own header like the tower. */
  readonly dungeonCodexPage = computed(() => /^\/(dungeons|regulus)(\/|[?#]|$)/.test(this.url()));
  /** Missions (user 2026-11-30): own header like the tower, full size, page scrolling. */
  readonly missionsPage = computed(() => /^\/missions([?#]|$)/.test(this.url()));
  /** Guild (user 2026-12-03): own header like the missions page. */
  readonly guildPage = computed(() => /^\/guild([?#]|$)/.test(this.url()));
  /** Ranking: own header like the guild. */
  readonly rankingPage = computed(() => /^\/ranking([?#]|$)/.test(this.url()));
  /** Arena: own header like the guild. */
  readonly arenaPage = computed(() => /^\/arena([?#]|$)/.test(this.url()));
  /** Settings (user 2026-12-31): one screen, its list scrolls inside. */
  readonly settingsPage = computed(() => /^\/(settings|account)([?#]|$)/.test(this.url()));
  private readonly sealChrome = computed(() => this.armorySealPage() || this.forgeAnvilPage() || this.towerClimbPage() || this.dungeonCodexPage() || this.missionsPage() || this.guildPage() || this.rankingPage() || this.arenaPage());
  readonly immersive = computed(() => this.titleScreen() || this.settingsPage() || this.rosterPage() || this.heroDetailPage() || this.teamArchivePage() || this.sealChrome() || /^\/(home|island|gacha)([?#]|$)/.test(this.url()));
  /** These exact routes draw their own headers. */
  readonly ownChrome = computed(() => this.settingsPage() || this.rosterPage() || this.heroDetailPage() || this.teamArchivePage() || this.sealChrome() || /^\/(home|island|gacha)([?#]|$)/.test(this.url()));

  /** Collection, formation and adventure share the lobby chrome but keep normal document scrolling. */
  readonly collection = computed(() => /^\/(heroes|team|armory|forge)(\/|[?#]|$)/.test(this.url()) || /^\/(tower|dungeons)(\/|[?#]|$)/.test(this.url()));
  readonly fantasy = computed(() => this.immersive() || this.collection() || this.fight() || /^\/(sprite-lab|echo-lab)([?#]|$)/.test(this.url()));
  readonly homeChrome = computed(() => !this.bare());

  private readonly viewport = inject(GameViewport);
  constructor() {
    effect(() => {
      const size = this.viewport.size();
      const root = document.documentElement;
      root.style.setProperty('--game-scale', String(size.portrait ? 1 : size.scale));
      root.classList.toggle('rotate-required', size.portrait);
    });
    inject(DestroyRef).onDestroy(() => {
      const root = document.documentElement;
      root.style.removeProperty('--game-scale');
      root.classList.remove('rotate-required', 'page-loading', 'lock-screen', 'ui-zoom');
    });
    // daily mission "เข้าสู่เกม" (once per local day; the missions page records it again after midnight)
    inject(MissionService).login();
    // who plays, and their save
    void this.cloud.ready();
    this.problems.listen();
    // taps on buttons + dialogs opening/closing, app-wide (settings page)
    inject(SoundService).install();
    inject(MusicService).start();
    inject(DeviceService);
    this.loader.start();
    // entrances wait behind the loading screen and play when it opens (styles.scss)
    effect(() => document.documentElement.classList.toggle('page-loading', this.loader.covered()));
    effect(() => document.documentElement.classList.toggle('lock-screen', this.immersive() && !this.teamArchivePage() && !this.sealChrome() && !this.heroDetailPage()));
    // UI scale (user 2026-11-18): menu pages render at 75 % on desktop (styles.scss `html.ui-zoom`).
    // Summon cutscene, battle and the K7 home size themselves from the window.
    // The sky island (C4) draws its own header and scales itself like the K7 home.
    effect(() => document.documentElement.classList.toggle('ui-zoom', this.collection() && !this.rosterPage() && !this.teamArchivePage() && !this.sealChrome()));
  }
}
