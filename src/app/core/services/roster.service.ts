import { computed, inject, Injectable } from '@angular/core';
import { HERO_BY_ID } from '../data/heroes';
import { OwnedHero } from '../models/hero';
import { ConstellationEdit, editConstellation } from '../rules/constellation';
import { heroStats, power } from '../rules/stats';
import { breakthrough, BreakthroughFail, heroProgressView, useAllPotionsToCap, useExpPotion } from '../rules/leveling';
import { TRAINING_SLOTS } from '../data/economy';
import { SaveService } from './save.service';
import { MissionService } from './mission.service';
import { SoundService } from './sound.service';
import { SkillKind } from '../models/progression';
import { SkillRankView, SkillUpgradeError } from '../models/skill-rank';
import { convertTomes, skillRankView, upgradeSkill } from '../rules/skill-ranks';
import { SKILL_SLOTS } from '../data/skill-ranks';
import { heroStar, starUp, starUpView } from '../rules/stars';

@Injectable({ providedIn: 'root' })
export class RosterService {
  private readonly save = inject(SaveService);
  private readonly missions = inject(MissionService);
  private readonly sound = inject(SoundService);

  readonly heroes = computed(() => this.save.state().heroes);

  template(h: OwnedHero) {
    return HERO_BY_ID[h.templateId];
  }

  stats(h: OwnedHero) {
    return heroStats(this.template(h), h);
  }

  power(h: OwnedHero) {
    return power(this.stats(h));
  }

  /** Free edits don't advance growth missions or touch inventory, gear or team slots. */
  editStars(uid: number, edit: ConstellationEdit): boolean {
    const hero = this.heroes().find(h => h.uid === uid);
    if (!hero) return false;
    const next = editConstellation(hero, edit);
    if (next === hero) return false;
    this.save.update(s => ({ ...s, heroes: s.heroes.map(h => h.uid === uid ? next : h) }));
    return true;
  }

  /** current star (developed, else base rarity) */
  star(h: OwnedHero): number {
    return heroStar(h);
  }

  /** star-up preview: cost, Hero Memory / Universal Memory it would spend, what's missing */
  starView(h: OwnedHero) {
    return starUpView(this.save.state(), h);
  }

  /** +1 star (Hero Memory first, then Universal Memory) — false when not enough Memory / already 6★ */
  starUp(uid: number): boolean {
    const next = starUp(this.save.state(), uid);
    if (!next) return false;
    this.save.update(() => next);
    this.missions.record('HERO_GROWTH');
    return true;
  }

  /** EXP potion use (never automatic): Use 1 / Use 10 / 'max' = just enough to reach the current cap */
  usePotion(uid: number, itemId: string, count: number | 'max'): number {
    const s = this.save.state();
    const h = s.heroes.find(x => x.uid === uid);
    if (!h) return 0;
    const r = useExpPotion(h, s.inventory, itemId, count);
    if (r.used) {
      this.save.update(st => ({ ...st, inventory: r.inventory, heroes: st.heroes.map(x => (x.uid === uid ? r.hero : x)) }));
      this.missions.record('POTION', r.used);
    }
    this.levelSound(h, r.hero);
    return r.used;
  }

  /** Use Max with every potion size (largest first), stopping at the current cap */
  usePotionsToCap(uid: number): void {
    const s = this.save.state();
    const h = s.heroes.find(x => x.uid === uid);
    if (!h) return;
    const r = useAllPotionsToCap(h, s.inventory);
    this.save.update(st => ({ ...st, inventory: r.inventory, heroes: st.heroes.map(x => (x.uid === uid ? r.hero : x)) }));
    const used = Object.entries(s.inventory).reduce((a, [id, n]) => a + Math.max(0, n - (r.inventory[id] ?? 0)), 0);
    if (used) this.missions.record('POTION', used);
    this.levelSound(h, r.hero);
  }

  /** consume the breakthrough stones, raise the level and process the stored EXP */
  breakthrough(uid: number): BreakthroughFail | null {
    const s = this.save.state();
    const h = s.heroes.find(x => x.uid === uid);
    if (!h) return 'MAX';
    const r = breakthrough(h, s.inventory);
    if ('error' in r) return r.error;
    this.save.update(st => ({ ...st, inventory: r.inventory, heroes: st.heroes.map(x => (x.uid === uid ? r.hero : x)) }));
    this.missions.record('HERO_GROWTH');
    this.levelSound(h, r.hero);
    return null;
  }

  /** the level-up sound when a potion or breakthrough raised the level */
  private levelSound(before: OwnedHero, after: OwnedHero): void {
    if (after.level > before.level) this.sound.play('levelup');
  }

  progress(h: OwnedHero) {
    return heroProgressView(h, this.save.state().inventory);
  }

  /** reserve heroes in Training Slots get 35 % of Training battle EXP */
  toggleTrainingSlot(uid: number): boolean {
    const s = this.save.state();
    const on = s.trainingSlots.includes(uid);
    if (!on && s.trainingSlots.length >= TRAINING_SLOTS.count) return false;
    this.save.update(st => ({ ...st, trainingSlots: on ? st.trainingSlots.filter(x => x !== uid) : [...st.trainingSlots, uid] }));
    return true;
  }

  /** the three skill slots with current / next rank numbers, cost and blocker */
  skills(h: OwnedHero): SkillRankView[] {
    const s = this.save.state();
    return SKILL_SLOTS.map(k => skillRankView(h, k, s.inventory, s.gold));
  }

  /** spend Skill Tomes + gold → rank + 1 */
  upgradeSkill(uid: number, slot: SkillKind): SkillUpgradeError | null {
    const r = upgradeSkill(this.save.state(), uid, slot);
    if ('error' in r) return r.error;
    this.save.update(() => r.state);
    this.missions.record('SKILL_UP');
    return null;
  }

  /** 5 lower tomes → 1 higher (inefficient) */
  convertTomes(from: string): boolean {
    const r = convertTomes(this.save.state(), from);
    if ('error' in r) return false;
    this.save.update(() => r.state);
    return true;
  }
}
