import { Component, computed, effect, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { filter, map } from 'rxjs';
import { NavigationEnd, Router, RouterLink, RouterOutlet } from '@angular/router';
import { AccountService } from './core/services/account.service';
import { PreloadService } from './core/services/preload.service';
import { MissionService } from './core/services/mission.service';
import { SaveService } from './core/services/save.service';
import { SoundService } from './core/services/sound.service';
import { IconComponent } from './shared/icon.component';
import { CitadelFrameComponent } from './shared/citadel-frame.component';
import { CitadelIconComponent } from './shared/citadel-icon.component';
import { ArmoryLayout } from './pages/armory/armory-layout';
import { ForgeLayout } from './pages/forge/forge-layout';
import { TowerLayout } from './pages/tower/tower-layout';
import { TeamBuilderLayout } from './pages/team-builder/team-builder-layout';
import { formatCurrency } from './shared/format-currency';
import { CollectionHeaderComponent } from './pages/heroes/collection-header.component';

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
  imports: [RouterOutlet, RouterLink, IconComponent, CitadelFrameComponent, CitadelIconComponent, CollectionHeaderComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent {
  readonly save = inject(SaveService);
  readonly account = inject(AccountService);
  private readonly router = inject(Router);
  readonly nav = computed(() => this.fantasy() ? LOBBY_NAV : MAIN_NAV);

  private readonly url = toSignal(
    this.router.events.pipe(filter(e => e instanceof NavigationEnd), map(e => (e as NavigationEnd).urlAfterRedirects)),
    { initialValue: '' },
  );
  /** the first-launch naming screen shows no game chrome */
  readonly bare = computed(() => this.url().startsWith('/welcome'));
  readonly active = computed(() => {
    const u = this.url().split(/[?#]/)[0];
    return this.nav().find(n => n.match.some(m => u === m || u.startsWith(m + '/')))?.path ?? null;
  });
  /** in a fight the mobile dock steps aside (the battle screen needs the height) */
  readonly fight = computed(() => /^\/(battle|lab)(\/|\?|$)/.test(this.url()));
  readonly onAccount = computed(() => this.url().startsWith('/account'));
  /** The roster owns an internal scroll area; the other immersive scenes size themselves. */
  readonly rosterPage = computed(() => /^\/heroes([?#]|$)/.test(this.url()));
  /** One hero (user 2026-11-30): the same top bar as the other pages (back / wallet / bag / news / mail / menu), still under the 75 % zoom. */
  readonly heroDetailPage = computed(() => /^\/heroes\/[^/?#]+/.test(this.url()));
  private readonly desktopTeam = inject(TeamBuilderLayout).desktop;
  readonly teamArchivePage = computed(() => this.desktopTeam() && /^\/team([?#]|$)/.test(this.url()));
  private readonly desktopArmory = inject(ArmoryLayout).desktop;
  readonly armorySealPage = computed(() => this.desktopArmory() && /^\/armory([?#]|$)/.test(this.url()));
  private readonly desktopForge = inject(ForgeLayout).desktop;
  /** Desktop Anvil forge: own header like the armory, normal document scrolling. */
  readonly forgeAnvilPage = computed(() => this.desktopForge() && /^\/forge([?#]|$)/.test(this.url()));
  private readonly desktopTower = inject(TowerLayout).desktop;
  readonly desktopToolbar = this.desktopTower;
  /** Desktop Milestone Climb tower: own header like the armory, normal document scrolling. */
  readonly towerClimbPage = computed(() => this.desktopTower() && /^\/tower([?#]|$)/.test(this.url()));
  /** Desktop dungeons (daily and weekly): own header like the tower. */
  readonly dungeonCodexPage = computed(() => this.desktopTower() && /^\/(dungeons|regulus)(\/|[?#]|$)/.test(this.url()));
  /** Missions (user 2026-11-30): own header like the tower, full size, page scrolling. */
  readonly missionsPage = computed(() => /^\/missions([?#]|$)/.test(this.url()));
  /** Guild (user 2026-12-03): own header like the missions page. */
  readonly guildPage = computed(() => /^\/guild([?#]|$)/.test(this.url()));
  private readonly sealChrome = computed(() => this.armorySealPage() || this.forgeAnvilPage() || this.towerClimbPage() || this.dungeonCodexPage() || this.missionsPage() || this.guildPage());
  readonly immersive = computed(() => this.rosterPage() || this.heroDetailPage() || this.teamArchivePage() || this.sealChrome() || /^\/(home|island|gacha)([?#]|$)/.test(this.url()));
  /** These exact routes draw their own headers (the account page keeps the shared app bar). */
  readonly ownChrome = computed(() => this.rosterPage() || this.heroDetailPage() || this.teamArchivePage() || this.sealChrome() || /^\/(home|island|gacha)([?#]|$)/.test(this.url()));

  /** Collection, formation and adventure share the lobby chrome but keep normal document scrolling. */
  readonly forgePage = computed(() => /^\/forge([?#]|$)/.test(this.url()) && !this.forgeAnvilPage());
  readonly collection = computed(() => /^\/(heroes|team|armory|forge|account)(\/|[?#]|$)/.test(this.url()) || /^\/(tower|dungeons)(\/|[?#]|$)/.test(this.url()));
  readonly fantasy = computed(() => this.immersive() || this.collection() || this.fight() || this.url().startsWith('/sprite-lab'));
  readonly homeChrome = computed(() => !this.bare());

  readonly gemsFull = computed(() => this.save.state().gems.toLocaleString('en-US'));
  readonly goldFull = computed(() => this.save.state().gold.toLocaleString('en-US'));
  readonly gems = computed(() => formatCurrency(this.save.state().gems));
  readonly gold = computed(() => formatCurrency(this.save.state().gold));

  constructor() {
    // start decoding the island art right away (the home screen is the island)
    inject(PreloadService).warmCity();
    // daily mission "เข้าสู่เกม" (once per local day; the missions page records it again after midnight)
    inject(MissionService).login();
    // taps on buttons + dialogs opening/closing, app-wide (settings: /account)
    inject(SoundService).install();
    effect(() => document.documentElement.classList.toggle('lock-screen', this.immersive() && !this.teamArchivePage() && !this.sealChrome() && !this.heroDetailPage()));
    // UI scale (user 2026-11-18): menu pages render at 75 % on desktop (styles.scss `html.ui-zoom`).
    // Summon cutscene, battle and the K7 home size themselves from the window.
    // The sky island (C4) draws its own header and scales itself like the K7 home.
    effect(() => document.documentElement.classList.toggle('ui-zoom', this.collection() && !this.rosterPage() && !this.teamArchivePage() && !this.sealChrome()));
  }
}
