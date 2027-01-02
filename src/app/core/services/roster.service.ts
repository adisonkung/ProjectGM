import { computed, inject, Injectable } from '@angular/core';
import { breakLimit, drink, drinkToCap, editStars, joinTomes, raiseSkill, raiseStar, trainingSlot } from '../actions/heroes';
import { HERO_BY_ID } from '../data/heroes';
import { OwnedHero } from '../models/hero';
import { ConstellationEdit } from '../rules/constellation';
import { heroStats, power } from '../rules/stats';
import { BreakthroughFail, heroProgressView } from '../rules/leveling';
import { SaveService } from './save.service';
import { SoundService } from './sound.service';
import { SkillKind } from '../models/progression';
import { SkillRankView, SkillUpgradeError } from '../models/skill-rank';
import { skillRankView } from '../rules/skill-ranks';
import { SKILL_SLOTS } from '../data/skill-ranks';
import { heroStar, starUpView } from '../rules/stars';

@Injectable({ providedIn: 'root' })
export class RosterService {
  private readonly save = inject(SaveService);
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
  editStars(uid: number, edit: ConstellationEdit): boolean { return this.save.do(editStars, { uid, edit }); }

  /** current star (developed, else base rarity) */
  star(h: OwnedHero): number {
    return heroStar(h);
  }

  /** star-up preview: cost, Hero Memory / Universal Memory it would spend, what's missing */
  starView(h: OwnedHero) {
    return starUpView(this.save.state(), h);
  }

  /** +1 star (Hero Memory first, then Universal Memory) — false when not enough Memory / already 6★ */
  starUp(uid: number): boolean { return this.save.do(raiseStar, { uid }); }

  /** EXP potion use (never automatic): Use 1 / Use 10 / 'max' = just enough to reach the current cap */
  usePotion(uid: number, itemId: string, count: number | 'max'): number { return this.heard(uid, () => this.save.do(drink, { uid, item: itemId, count: count === 'max' ? 0 : count })); }

  /** Use Max with every potion size (largest first), stopping at the current cap */
  usePotionsToCap(uid: number): void { this.heard(uid, () => this.save.do(drinkToCap, { uid })); }

  /** consume the breakthrough stones, raise the level and process the stored EXP */
  breakthrough(uid: number): BreakthroughFail | null { return this.heard(uid, () => this.save.do(breakLimit, { uid })); }

  /** the level-up sound when a potion or breakthrough raised the level */
  private heard<R>(uid: number, act: () => R): R {
    const level = () => this.heroes().find(h => h.uid === uid)?.level ?? 0, before = level(), out = act();
    if (level() > before) this.sound.play('levelup');
    return out;
  }

  progress(h: OwnedHero) {
    return heroProgressView(h, this.save.state().inventory);
  }

  /** reserve heroes in Training Slots get 35 % of Training battle EXP */
  toggleTrainingSlot(uid: number): boolean { return this.save.do(trainingSlot, { uid }); }

  /** the three skill slots with current / next rank numbers, cost and blocker */
  skills(h: OwnedHero): SkillRankView[] {
    const s = this.save.state();
    return SKILL_SLOTS.map(k => skillRankView(h, k, s.inventory, s.gold));
  }

  /** spend Skill Tomes + gold → rank + 1 */
  upgradeSkill(uid: number, slot: SkillKind): SkillUpgradeError | null { return this.save.do(raiseSkill, { uid, slot }); }

  /** 5 lower tomes → 1 higher (inefficient) */
  convertTomes(from: string): boolean { return this.save.do(joinTomes, { from }); }
}
