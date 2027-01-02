import { ARENA_FLOOR } from '../../core/data/arena';
import { RAID_LIMIT } from '../../core/data/regulus';
import { STAGES } from '../../core/data/stages';
import { SUMMON_SEALS } from '../../core/data/summon-seals';
import type { GameState } from '../../core/models/game-state';
import { nextWeek } from '../../core/rules/clock';
import { raidWins } from '../../core/rules/regulus';
import { dotOn } from '../../core/settings';
import { timeLeft } from '../../shared/when';

/** What the home page and the quick menu offer. Everything here opens a page, and every number comes from the game. */
export interface HomeBanner { tag: string; title: string; sub: string; /** what is open, or how long */ time: string; art: string; pos: string; route: string }

/** The weekly boss: wins left, and when they come back */
export const weeklyBoss = (s: GameState, now: number): { left: number; line: string } => {
  const left = RAID_LIMIT - raidWins(s, now);
  return { left, line: `${left ? `เหลือ ${left} ครั้ง` : 'ครบแล้ว'} · เริ่มใหม่ใน ${timeLeft(nextWeek(now) - now)}` };
};

export function homeBanners(s: GameState, now: number): HomeBanner[] {
  const pages = s.inventory[SUMMON_SEALS.standard.id] ?? 0;
  return [
    { tag: 'SUMMON', title: 'เสียงเรียกแห่งดวงดาว', sub: 'อัญเชิญฮีโร่ใหม่เข้าทีม', time: pages ? `มีหน้าตำรา ${pages.toLocaleString('en-US')} แผ่น` : 'เปิดตลอด', art: 'small/banners/draeven.webp', pos: '50% 22%', route: '/gacha' },
    { tag: 'WEEKLY BOSS', title: 'คลังสมบัติเรกูลัส', sub: 'ล้มจักรพรรดิ รับอาร์ติแฟกต์', time: weeklyBoss(s, now).line, art: 'small/regulus/emperor.webp', pos: '50% 18%', route: '/regulus' },
    { tag: 'ARENA', title: 'ลานประลอง', sub: 'ท้าทีมของผู้เล่นอื่น ชิงอันดับ', time: s.cleared < ARENA_FLOOR ? `เปิดที่หอคอยชั้น ${ARENA_FLOOR}` : `สรุปอันดับใน ${timeLeft(nextWeek(now) - now)}`, art: 'small/banners/yuezheng.webp', pos: '50% 22%', route: '/arena' },
    { tag: 'TOWER', title: 'หอคอยแห่งบททดสอบ', sub: 'พิชิตชั้นใหม่รับรางวัลครั้งแรก', time: `พิชิตแล้ว ${s.cleared} จาก ${STAGES.length} ชั้น`, art: 'small/banners/kael.webp', pos: '40% 20%', route: '/tower' },
  ];
}

export interface MenuTile { icon: string; th: string; en: string; badge?: string; route?: string; action?: 'banners' | 'report' }

const MENU_TILES: MenuTile[] = [
  // real page (user 2026-11-30): the badge is the number of missions / chests ready to claim (set by the menus)
  { icon: 'mission', th: 'ภารกิจ', en: 'MISSIONS', route: '/missions' },
  { icon: 'arena', th: 'ประลอง', en: 'ARENA', route: '/arena' },
  // the place of the achievements, which do not exist yet (2 January 2027)
  { icon: 'achieve', th: 'อันดับ', en: 'RANKING', route: '/ranking' },
  { icon: 'forge', th: 'ตีเหล็ก', en: 'FORGE', route: '/forge' },
  { icon: 'account', th: 'บัญชี', en: 'ACCOUNT', route: '/account' },
  // moved here from the top-right row (user 2026-11-24): same behaviour as the old round buttons
  { icon: 'banner', th: 'แบนเนอร์', en: 'BANNER', action: 'banners' },
  { icon: 'settings', th: 'ตั้งค่า', en: 'SETTINGS', route: '/settings' },
  { icon: 'report', th: 'แจ้งปัญหา', en: 'REPORT', action: 'report' },
];

/** the tiles as they show now: the missions tile counts what is ready to claim (nothing = no badge, and the settings page can switch it off).
 *  `signed` = there is somebody a report can come from */
export const menuTiles = (ready: number, signed: boolean): MenuTile[] =>
  MENU_TILES.filter(t => t.action !== 'report' || signed).map(t => (t.route === '/missions' && ready && dotOn('missions') ? { ...t, badge: String(ready) } : t));
