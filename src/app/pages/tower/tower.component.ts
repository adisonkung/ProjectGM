import { afterNextRender, Component, computed, DestroyRef, effect, ElementRef, inject, signal, viewChild } from '@angular/core';
import { PageLoader } from '../../loading/page-loader.service';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { SheetFxComponent } from '../../shared/sheet-fx.component';
import { FormationMiniComponent } from '../../shared/formation-mini.component';
import { IconComponent } from '../../shared/icon.component';
import { ITEMS, TOWER_REWARDS } from '../../core/data/economy';
import { FLOOR_BANDS } from '../../core/data/progression';
import { STAGES } from '../../core/data/stages';
import { BACKGROUNDS } from '../../core/data/backgrounds';
import { SaveService } from '../../core/services/save.service';
import { TeamService } from '../../core/services/team.service';
import { fightAhead } from '../../battle/render/battle-assets';
import { MONSTERS } from '../../core/data/monsters';
import { wavesOf } from '../../core/models/stage';
import { MonsterRank } from '../../core/models/monster';
import { HERO_BY_ID } from '../../core/data/heroes';
import { CLASS_NAME } from '../../core/data/classes';
import { heroArt } from '../../core/data/hero-art';
import { RewardBundle } from '../../core/models/economy';
import { NIGHTMARE_FLOORS, NIGHTMARE_LEVEL, NIGHTMARE_UNLOCK_FLOOR } from '../../core/data/tower-nightmare';
import { isTowerMode, modeCleared, nightmareUnlocked, TowerMode } from '../../core/rules/tower-modes';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { CLIMB_ART, climbHeight, climbRail } from './tower-climb-art';
import { SoundService } from '../../core/services/sound.service';
import { TowerWarp, TowerWarpComponent, WARP_MS, featherTower, warpOrigin, warpPalette } from './tower-warp.component';
import { TowerMonsterComponent } from './tower-monster.component';
import { smallArt } from '../../core/data/small-art';
import { NextArt } from '../../loading/next-art.service';
import { touchDevice } from '../../shared/touch-device';

const RANK_ORDER: Record<MonsterRank, number> = { COMMON: 1, SPECIAL: 2, ELITE: 3, BOSS: 4, FINAL_BOSS: 5 };
const RANK_LABEL: Record<MonsterRank, string> = { COMMON: 'ทั่วไป', SPECIAL: 'พิเศษ', ELITE: 'อีลีท', BOSS: 'บอส', FINAL_BOSS: 'บอส' };
/** progress markers on the desktop bar — no reward data exists for them yet (open design decision) */
const MILESTONES = [5, 10, 15, 20];

export interface TowerRewardTile { icon: string; label: string; count: string }

/** Tower floors (locked until the previous floor is cleared) — farm dungeons have their own menu (/dungeons) */
@Component({
  selector: 'app-tower',
  imports: [RouterLink, IconComponent, CollectionHeaderComponent, TowerMonsterComponent, SheetFxComponent, FormationMiniComponent, TowerWarpComponent],
  templateUrl: './tower.component.html',
  styleUrls: ['./tower-climb.scss', './tower-crimson.scss'],
})
export class TowerComponent {
  private readonly save = inject(SaveService);
  // ------------------------------------------------------------------ difficulty (spec ELDERVANE_TOWER_DIFFICULTY_SPEC)
  /** Normal / Nightmare (`?difficulty=nightmare`); Nightmare opens after Normal F10 */
  readonly towerMode = signal<TowerMode>('normal');
  readonly nightmare = computed(() => this.towerMode() === 'nightmare');
  readonly nightmareOpen = computed(() => nightmareUnlocked(this.save.state()));
  readonly unlockFloor = NIGHTMARE_UNLOCK_FLOOR;
  /** "locked" hint under the switch after a tap on the locked mode */
  readonly modeHint = signal('');
  /** bumps on every mode switch (switch shockwave replays) */
  readonly modeTick = signal(0);
  /** highest cleared floor of the shown mode */
  readonly cleared = computed(() => modeCleared(this.save.state(), this.towerMode()));
  readonly floors = computed(() => {
    const nm = this.nightmare();
    return STAGES.map(s => ({
      floor: s.floor, name: s.name ?? `Floor ${s.floor}`,
      band: nm ? { ...FLOOR_BANDS[s.floor], levels: [NIGHTMARE_LEVEL, NIGHTMARE_LEVEL] as const } : FLOOR_BANDS[s.floor],
      reward: nm ? { clear: { gold: NIGHTMARE_FLOORS[s.floor].repeatGold }, firstClear: { gold: NIGHTMARE_FLOORS[s.floor].firstGold } } as typeof TOWER_REWARDS[number] : TOWER_REWARDS[s.floor],
      mode: s.mode, timeLimit: s.timeLimit,
      thumbnail: smallArt('/' + (BACKGROUNDS[s.background ?? 'forest-1'] ?? BACKGROUNDS['forest-1']).file),
    }));
  });
  readonly focusedFloor = signal<number | null>(null);
  readonly selected = computed(() => {
    const list = this.floors();
    return list.find(f => f.floor === (this.focusedFloor() ?? Math.min(this.cleared() + 1, list.length))) ?? list[0];
  });
  readonly itemName = (id: string) => ITEMS[id]?.name ?? id;
  readonly roleLabel: Record<string, string> = { ONBOARDING: 'เริ่มต้น', EARLY: 'ช่วงต้น', TRANSITION: 'เปลี่ยนผ่าน', WALL: 'บททดสอบ', ENDGAME: 'ช่วงท้าย' };

  // ------------------------------------------------------------------ Desktop: Milestone Climb
  readonly pad = (n: number) => (n < 10 ? '0' + n : '' + n);
  readonly bandLabel = ([lo, hi]: readonly number[]) => (lo === hi ? `Lv ${lo}` : `Lv ${lo}–${hi}`);
  /** floors that end in a boss wave (any BOSS-rank monster) */
  private readonly bossFloors = new Set(STAGES.filter(s => wavesOf(s).some(w => w.spawns.some(sp => RANK_ORDER[MONSTERS[sp.monsterId]?.rank ?? 'COMMON'] >= RANK_ORDER.BOSS))).map(s => s.floor));
  readonly isBoss = (floor: number) => this.bossFloors.has(floor);
  readonly climbBaseArt = CLIMB_ART.base;
  readonly climb = {
    base: `url(${CLIMB_ART.base})`, loop: `url(${CLIMB_ART.loop})`,
    ratio: `${CLIMB_ART.width} / ${climbHeight(STAGES.length)}`,
    basePct: (CLIMB_ART.baseHeight / climbHeight(STAGES.length)) * 100,
  };
  /** floor plates bottom → top, each on its balcony rail */
  readonly climbFloors = computed(() => {
    const total = climbHeight(STAGES.length), cleared = this.cleared(), sel = this.selected().floor;
    return this.floors().map(f => ({
      ...f, num: this.pad(f.floor), boss: this.isBoss(f.floor),
      done: f.floor <= cleared, next: f.floor === cleared + 1, locked: f.floor > cleared + 1, selected: f.floor === sel,
      bottom: (climbRail(f.floor) / total) * 100,
      bossId: this.keyEnemy(f.floor),
    }));
  });
  readonly milestones = computed(() => MILESTONES.filter(m => m <= STAGES.length).map(m => ({ floor: m, reached: this.cleared() >= m, left: ((m - 0.5) / STAGES.length) * 100 })));
  readonly progressTicks = computed(() => this.floors().map(f => ({ floor: f.floor, done: f.floor <= this.cleared(), next: f.floor === this.cleared() + 1, left: ((f.floor - 0.5) / STAGES.length) * 100 })));
  readonly progressPct = computed(() => (Math.max(0, Math.min(this.cleared(), STAGES.length) - 0.5) / STAGES.length) * 100);

  /** the strongest monster of a floor (boss / elite first) */
  keyEnemy(floor: number): string {
    const stage = STAGES.find(s => s.floor === floor);
    let best = '';
    for (const w of stage ? wavesOf(stage) : []) for (const sp of w.spawns) {
      if (!best || RANK_ORDER[MONSTERS[sp.monsterId]?.rank ?? 'COMMON'] > RANK_ORDER[MONSTERS[best]?.rank ?? 'COMMON']) best = sp.monsterId;
    }
    return best;
  }

  /** waves of the selected floor: monster, rank colour class, count */
  readonly detail = computed(() => {
    const f = this.selected(), stage = STAGES.find(s => s.floor === f.floor)!;
    const seen: string[] = [];
    const waves = wavesOf(stage).map((w, i) => {
      const counts = new Map<string, number>();
      for (const sp of [...w.spawns, ...(w.reinforcements ?? []).flatMap(r => r.spawns)]) counts.set(sp.monsterId, (counts.get(sp.monsterId) ?? 0) + 1);
      const mons = [...counts].map(([id, count]) => {
        if (!seen.includes(id)) seen.push(id);
        const rank = MONSTERS[id]?.rank ?? 'COMMON';
        return { id, name: MONSTERS[id]?.name ?? id, count, rank: rank.toLowerCase(), rankLabel: RANK_LABEL[rank] };
      });
      const boss = mons.some(m => m.rank === 'boss' || m.rank === 'final_boss');
      return { label: boss ? 'บอส' : 'เวฟ ' + (i + 1), boss, mons };
    });
    const lineup = [...seen].sort((a, b) => RANK_ORDER[MONSTERS[a]?.rank ?? 'COMMON'] - RANK_ORDER[MONSTERS[b]?.rank ?? 'COMMON']).slice(-4);
    return {
      waves, lineup, num: this.pad(f.floor), boss: this.isBoss(f.floor),
      goal: f.mode === 'survive' ? 'เอาตัวรอด' : 'กำจัดทุกเวฟ',
      status: f.floor <= this.cleared() ? 'พิชิตแล้ว' : f.floor === this.cleared() + 1 ? 'พร้อมท้าชิง' : 'ยังไม่ปลดล็อก',
    };
  });

  /** first-clear rewards until the floor is cleared, then the repeat-clear rewards */
  readonly rewards = computed(() => {
    const f = this.selected(), first = f.floor > this.cleared();
    const bundle: RewardBundle = first ? f.reward.firstClear : f.reward.clear;
    const tiles: TowerRewardTile[] = [];
    if (bundle.heroExp) tiles.push({ icon: 'exp', label: 'EXP ฮีโร่', count: '+' + bundle.heroExp });
    if (bundle.gold) tiles.push({ icon: 'coin', label: 'ทอง', count: '+' + bundle.gold });
    for (const it of bundle.items ?? []) tiles.push({ icon: it.itemId.startsWith('bt_') ? 'crystal' : it.itemId, label: this.itemName(it.itemId), count: '×' + it.count });
    return {
      first, tiles,
      title: first ? 'รางวัลผ่านครั้งแรก' : 'รางวัลลงซ้ำ',
      note: (first ? 'ได้รับครั้งเดียวเมื่อผ่านชั้นนี้' : 'รับรางวัลครั้งแรกแล้ว · ลงซ้ำได้ไม่จำกัด') + (this.nightmare() ? ' · ทองเป็นรางวัลชั่วคราว' : ''),
    };
  });

  /** Nightmare: the enemy multipliers of the selected floor (shown under the facts) */
  readonly scale = computed(() => (this.nightmare() ? NIGHTMARE_FLOORS[this.selected().floor]?.scale ?? null : null));

  /** the saved battle team with levels against the floor's recommended band */
  readonly team = computed(() => {
    const s = this.save.state(), f = this.selected();
    const heroes = s.team.map(t => s.heroes.find(h => h.uid === t.uid)).filter((h): h is NonNullable<typeof h> => !!h);
    const rows = heroes.map(h => {
      const tpl = HERO_BY_ID[h.templateId];
      return { uid: h.uid, name: tpl?.name ?? h.templateId, cls: tpl ? CLASS_NAME[tpl.cls] : '', level: h.level, star: h.star ?? tpl?.star ?? 1, portrait: '/' + (heroArt(h.templateId)?.portrait ?? 'portraits/' + h.templateId + '.webp') };
    });
    const avg = rows.length ? rows.reduce((a, r) => a + r.level, 0) / rows.length : 0;
    const [lo, hi] = f.band.levels;
    const fit = !rows.length ? 'empty' : avg >= hi ? 'ready' : avg >= lo ? 'close' : 'weak';
    const fitLabel = { empty: 'ยังไม่มีทีม', ready: 'พร้อม', close: 'ใกล้เคียง', weak: 'อ่อนกว่าแนะนำ' }[fit];
    return { rows, avg: avg.toFixed(1), fit, fitLabel, band: this.bandLabel(f.band.levels) };
  });
  readonly stars = (n: number) => '★'.repeat(Math.max(0, Math.min(6, n)));

  // ------------------------------------------------------------------ Desktop effects (decorative; reduced motion = off)
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);
  readonly reduceMotion = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** bumps on every floor pick so the detail / reward / plate effects replay */
  readonly fxTick = signal(0);
  /** true while the entrance ascent runs (warp glow at the entrance) */
  readonly entering = signal(!this.reduceMotion);
  private readonly sound = inject(SoundService);
  private readonly base = viewChild<ElementRef<HTMLImageElement>>('climbBase');
  private readonly vortex = viewChild<ElementRef<HTMLImageElement>>('vortex');
  private towerArt?: HTMLCanvasElement;
  private fallbackUrl = '';
  private prepared?: { url: string; bitmap: ImageBitmap };
  readonly warping = signal<TowerWarp | null>(null);
  readonly vortexUrl = computed(() => {
    const palette = warpPalette(this.nightmare(), this.isBoss(this.selected().floor));
    const url = palette === 'normal' ? '/ui/tower/portal.webp' : `/ui/tower/portal-${palette}.webp`;
    return touchDevice() ? smallArt(url) : url; // 38 MB unpacked, a quarter of that for a phone
  });
  /** drifting light motes over the climb column */
  readonly motes = Array.from({ length: 18 }, (_, i) => ({ left: (i * 37 + 11) % 100, delay: (i * 0.73) % 9, dur: 7 + (i * 1.9) % 6, size: 2 + (i * 5) % 4 }));
  /** where the warp portal sits in the climb column (source px of the base art: centre y 1330) */
  readonly portalPct = ((CLIMB_ART.baseHeight - 1330) / climbHeight(STAGES.length)) * 100;
  /** battle query: floor + mode (+ difficulty on Nightmare) */
  readonly battleQuery = (floor: number) => ({ floor, mode: 'tower', ...(this.nightmare() ? { difficulty: 'nightmare' } : {}), go: 1 });
  readonly battleHref = (floor: number) => this.router.serializeUrl(this.router.createUrlTree(['/battle'], { queryParams: this.battleQuery(floor) }));
  private timers: ReturnType<typeof setTimeout>[] = [];
  private raf = 0;

  /** Normal ⇄ Nightmare (locked Nightmare only shows how to open it) */
  setMode(mode: TowerMode): void {
    if (this.warping()) return;
    if (mode === 'nightmare' && !this.nightmareOpen()) {
      this.modeHint.set(`ผ่านชั้น ${NIGHTMARE_UNLOCK_FLOOR} โหมดปกติเพื่อปลดล็อกโหมดฝันร้าย`);
      return;
    }
    this.modeHint.set('');
    if (mode === this.towerMode()) return;
    this.towerMode.set(mode);
    this.focusedFloor.set(null);
    this.modeTick.update(t => t + 1);
    this.fxTick.update(t => t + 1);
    void this.router.navigate([], { queryParams: { difficulty: mode === 'nightmare' ? 'nightmare' : null }, replaceUrl: true });
    this.timers.push(setTimeout(() => this.scrollToFloor(this.selected().floor, this.reduceMotion ? 'instant' : 'smooth'), 0));
  }

  pickFloor(floor: number): void {
    if (this.warping()) return;
    this.focusedFloor.set(floor);
    this.fxTick.update(t => t + 1);
  }

  prepareTower(image: HTMLImageElement): void {
    if (!this.reduceMotion) this.towerArt ??= featherTower(image);
  }

  // decode() alone can defer the entire WebP upload until the first zoom frame. From the file, not from the <img>: that would unpack
  // nine million pixels on the page's own thread and freeze it while the tower opens.
  async prepareVortex(image: HTMLImageElement): Promise<void> {
    const url = image.src;
    if (typeof createImageBitmap !== 'function') return;
    try {
      const bitmap = await createImageBitmap(await (await fetch(url)).blob());
      if (!image.isConnected || image.src !== url) {
        bitmap.close();
        return;
      }
      this.prepared?.bitmap.close();
      this.prepared = { url, bitmap };
    } catch {
      // A browser without bitmap support can still use the image element.
      if (image.src === url) this.fallbackUrl = url;
    }
  }

  /** Keep the original direct-entry route and snapshot the chosen floor before the camera moves. */
  enterBattle(event: MouseEvent, floor: number): void {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (this.warping()) return;
    const queryParams = this.battleQuery(floor);
    const go = () => {
      void this.router.navigate(['/battle'], { queryParams }).finally(() => this.warping.set(null));
    };
    const base = this.base()?.nativeElement, vortex = this.vortex()?.nativeElement;
    const box = this.scroller()?.nativeElement;
    if (this.reduceMotion || !box || !base || !vortex) { go(); return; }

    cancelAnimationFrame(this.raf);
    const panel = box.getBoundingClientRect();
    const plate = box.querySelector('.plate.selected')?.getBoundingClientRect();
    const button = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const url = vortex.src;
    this.warping.set({
      floor, base: this.towerArt ?? base, panel, button, started: performance.now(),
      vortex: () => {
        if (this.prepared?.url === url) return this.prepared.bitmap;
        if (typeof createImageBitmap === 'function' && this.fallbackUrl !== url) return null;
        return vortex.complete && vortex.naturalWidth && vortex.src === url ? vortex : null;
      },
      origin: warpOrigin(base.getBoundingClientRect(), panel, plate, window.innerHeight),
      palette: warpPalette(this.nightmare(), this.isBoss(floor)),
    });
    this.sound.play('tower-warp');
    this.timers.push(setTimeout(go, WARP_MS));
  }

  private readonly scroller = viewChild<ElementRef<HTMLElement>>('climbScroll');
  private readonly loader = inject(PageLoader);
  private gone = false;
  constructor() {
    const want = inject(ActivatedRoute).snapshot.queryParamMap.get('difficulty');
    if (isTowerMode(want) && (want === 'normal' || this.nightmareOpen())) this.towerMode.set(want);
    // the other floors, and what a fight on the chosen one will ask for
    const next = inject(NextArt), team = inject(TeamService);
    effect(() => next.soon([...this.floors().map(f => f.thumbnail), ...fightAhead(team.units(), STAGES.find(s => s.floor === this.selected().floor))]));
    // entrance: start at the warp gate and climb to the selected floor (instant with reduced motion)
    afterNextRender(() => {
      if (!this.reduceMotion) this.sound.preload(['tower-warp']);
      if (this.reduceMotion) { this.scrollToFloor(this.selected().floor, 'instant'); return; }
      const box = this.scroller()?.nativeElement;
      if (box) box.scrollTop = box.scrollHeight;
      void this.loader.opened().then(() => {
        if (!this.gone) this.timers.push(setTimeout(() => this.ascend(this.selected().floor), 380));
      });
    });
    this.destroyRef.onDestroy(() => {
      this.gone = true;
      this.timers.forEach(clearTimeout);
      cancelAnimationFrame(this.raf);
      this.prepared?.bitmap.close();
    });
  }
  /** eased climb from the current scroll position up to a floor */
  private ascend(floor: number): void {
    if (this.warping()) return;
    const box = this.scroller()?.nativeElement;
    const plate = box?.querySelector<HTMLElement>(`[data-floor="${floor}"]`);
    if (!box || !plate || typeof requestAnimationFrame !== 'function') { this.entering.set(false); return; }
    const from = box.scrollTop, to = Math.max(0, plate.offsetTop - box.clientHeight / 2 + plate.offsetHeight / 2);
    const ms = Math.min(2200, 900 + Math.abs(from - to) * 0.9), t0 = performance.now();
    const ease = (t: number) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    const step = (now: number) => {
      const t = Math.min(1, (now - t0) / ms);
      box.scrollTop = from + (to - from) * ease(t);
      if (t < 1) this.raf = requestAnimationFrame(step);
      else { this.entering.set(false); this.fxTick.update(x => x + 1); }
    };
    this.raf = requestAnimationFrame(step);
  }
  scrollToFloor(floor: number, behavior: ScrollBehavior = 'smooth'): void {
    const box = this.scroller()?.nativeElement;
    const plate = box?.querySelector<HTMLElement>(`[data-floor="${floor}"]`);
    if (!box || !plate) return;
    const top = plate.offsetTop - box.clientHeight / 2 + plate.offsetHeight / 2;
    box.scrollTo({ top: Math.max(0, top), behavior });
  }
}
