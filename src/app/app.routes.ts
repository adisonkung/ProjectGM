import { GameAccessService } from './core/services/game-access.service';
import { inject } from '@angular/core';
import { CanActivateFn, Router, Routes, UrlTree } from '@angular/router';
import { AccountService } from './core/services/account.service';
import { CloudService } from './core/services/cloud.service';
import { pageCurtain } from './loading/page-loader.service';

/** first launch (or an old save without a name): name the island before anything else */
export const islandNamedGuard: CanActivateFn = () => signedIn(needsName => needsName ? '/welcome' : null);
/** /welcome only while the island has no name */
export const welcomeGuard: CanActivateFn = () => signedIn(needsName => needsName ? null : '/home');

/** Who plays comes first, and the save of the server is in place before a page looks at it. Without a code: the title page, which asks for one. */
async function signedIn(where: (needsName: boolean) => string | null): Promise<boolean | UrlTree> {
  const cloud = inject(CloudService), account = inject(AccountService), router = inject(Router);
  await cloud.ready();
  const to = cloud.mayPlay() ? where(account.needsName()) : '/';
  return to ? router.createUrlTree([to]) : true;
}

/** the rooms for testing. The guard before it has waited for the server, which says who is a GM */
const gmGuard: CanActivateFn = () => inject(GameAccessService).isGm() || inject(Router).createUrlTree(['/home']);

/** every page is lazy-loaded: the initial bundle holds only the shell + shared services (keeps it under the size budget) */
const GAME_ROUTES: Routes = [
  { path: 'echo-lab', loadComponent: () => import('./pages/echo-lab/echo-lab.component').then(m => m.EchoLabComponent), title: 'Echo Preview · Eldervane', data: { rare: true }, canActivate: [gmGuard] },
  { path: 'settings', loadComponent: () => import('./pages/settings/settings.component').then(m => m.SettingsComponent), title: 'ตั้งค่า · Eldervane' },
  { path: 'account', loadComponent: () => import('./pages/settings/settings.component').then(m => m.SettingsComponent), data: { tab: 'account' }, title: 'บัญชี · Eldervane' },
  { path: 'home', loadComponent: () => import('./pages/home/home.component').then(m => m.HomeComponent), title: 'หน้าหลัก · Eldervane' },
  { path: 'island', loadComponent: () => import('./pages/island/island.component').then(m => m.IslandComponent), title: 'เกาะลอยฟ้า · Eldervane' },
  { path: 'heroes', loadComponent: () => import('./pages/heroes/heroes.component').then(m => m.HeroesComponent), title: 'หอวีรชน · Eldervane' },
  { path: 'heroes/:uid', loadComponent: () => import('./pages/hero-detail/hero-detail.component').then(m => m.HeroDetailComponent), title: 'ฮีโร่ · Eldervane' },
  { path: 'lobby', redirectTo: 'heroes' },
  { path: 'armory', loadComponent: () => import('./pages/armory/armory.component').then(m => m.ArmoryComponent), title: 'คลังอุปกรณ์ · Eldervane' },
  { path: 'forge', loadComponent: () => import('./pages/forge/forge.component').then(m => m.ForgeComponent), title: 'โรงตีเหล็ก · Eldervane' },
  { path: 'team', loadComponent: () => import('./pages/team-builder/team-builder.component').then(m => m.TeamBuilderComponent), title: 'จัดทีม · Eldervane' },
  { path: 'missions', loadComponent: () => import('./pages/missions/missions.component').then(m => m.MissionsComponent), title: 'ภารกิจ · Eldervane' },
  { path: 'guild', loadComponent: () => import('./pages/guild/guild.component').then(m => m.GuildComponent), title: 'กิลด์ · Eldervane' },
  { path: 'arena', loadComponent: () => import('./pages/arena/arena.component').then(m => m.ArenaComponent), title: 'ประลอง · Eldervane' },
  { path: 'ranking', loadComponent: () => import('./pages/ranking/ranking.component').then(m => m.RankingComponent), title: 'อันดับ · Eldervane' },
  { path: 'tower', loadComponent: () => import('./pages/tower/tower.component').then(m => m.TowerComponent), title: 'หอคอย · Eldervane' },
  { path: 'regulus', loadComponent: () => import('./pages/dungeons/regulus.component').then(m => m.RegulusComponent), title: 'คลังสมบัติเรกูลัส · Eldervane' },
  { path: 'dungeons', pathMatch: 'full', redirectTo: 'dungeons/training' },
  { path: 'dungeons/:type', loadComponent: () => import('./pages/dungeons/dungeons.component').then(m => m.DungeonsComponent), title: 'ดันเจี้ยน · Eldervane' },
  { path: 'gacha', loadComponent: () => import('./pages/gacha/gacha.component').then(m => m.GachaComponent), title: 'อัญเชิญ · Eldervane' },
  // real runs (tower floor / farm dungeon, rewards) — the lab is the sandbox with balance tools, same screen
  { path: 'battle', loadComponent: () => import('./pages/battle/battle.component').then(m => m.BattleComponent), title: 'สนามรบ · Eldervane', data: { ownLoader: true } },
  { path: 'lab', loadComponent: () => import('./pages/battle/battle.component').then(m => m.BattleComponent), title: 'ห้องทดลองต่อสู้ · Eldervane', data: { lab: true, rare: true }, canActivate: [gmGuard] },
  { path: 'sprite-lab', loadComponent: () => import('./pages/sprite-lab/sprite-lab.component').then(m => m.SpriteLabComponent), title: 'ห้องทดสอบท่า · Eldervane', data: { rare: true }, canActivate: [gmGuard] },
  { path: 'art-catalog', loadComponent: () => import('./pages/art-catalog/art-catalog.component').then(m => m.ArtCatalogComponent), title: 'คลังอาร์ต · Eldervane', data: { rare: true }, canActivate: [gmGuard] },
  { path: '**', redirectTo: 'home' },
];

export const routes: Routes = [
  { path: '', pathMatch: 'full', canActivate: [pageCurtain], loadComponent: () => import('./pages/title/title.component').then(m => m.TitleComponent), title: 'Eldervane · เอลเดอร์เวย์น', data: { titleScreen: true, rare: true } },
  { path: 'welcome', canActivate: [welcomeGuard, pageCurtain], loadComponent: () => import('./pages/welcome/welcome.component').then(m => m.WelcomeComponent), title: 'ยินดีต้อนรับ · Eldervane' },
  { path: 'admin', canActivate: [pageCurtain], loadComponent: () => import('./pages/admin/admin.component').then(m => m.AdminComponent), title: 'ผู้ดูแล · Eldervane', data: { rare: true } },
  { path: '', canActivateChild: [islandNamedGuard, pageCurtain], children: GAME_ROUTES },
];
