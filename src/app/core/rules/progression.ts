import { BREAKTHROUGHS } from '../data/economy';
import { currentLevelCap } from './leveling';
import { BREAKTHROUGH_GATES, PATCH_1 } from '../data/progression';
import { skillProfileRanks } from './skill-ranks';
import { HERO_BY_ID } from '../data/heroes';
import { OwnedHero } from '../models/hero';
import { CombatModifiers, PowerProfile, SkillKind, SkillRanks } from '../models/progression';
import { CRIT_CHANCE_BASE, CRIT_MULTIPLIER_BASE } from '../data/classes';
import { heroGearTotals, profileGear } from './equipment';
import { constellationBonuses } from './constellation';
import { heroStar, starPerk } from './stars';

const SLOTS: SkillKind[] = ['skill', 'skill2', 'ult'];
const clampRank = (r: number | undefined) => Math.max(1, Math.min(PATCH_1.maxSkillRank, Math.round(r ?? 1)));

/** Patch 1 level cap (Lv10) */
export const levelCap = () => PATCH_1.levelCap;

/** a breakthrough gate sits at this level (level → level + 1 is locked until it is done) */
export const gateAt = (level: number) => BREAKTHROUGH_GATES.find(g => g.from === level) ?? null;

/** the hero stands at a gate it has not broken through yet */
export const needsBreakthrough = (h: OwnedHero) => h.level < levelCap() && h.level >= currentLevelCap(h);

/** a level can still be gained with EXP alone (no breakthrough / cap in the way) */
export const canLevelUp = (h: OwnedHero) => h.level < levelCap() && !needsBreakthrough(h);

export function skillRanksOf(h: OwnedHero): SkillRanks {
  return { skill: clampRank(h.skillRanks?.skill), skill2: clampRank(h.skillRanks?.skill2), ult: clampRank(h.skillRanks?.ult) };
}

/** equipment raw-stat bonuses (applied once, after level growth): % stats + flat ATK */
export function gearStatBonus(h: OwnedHero): { hp: number; atk: number; def: number; atkFlat: number; hpFlat: number; defFlat: number; attackSpeed: number; moveSpeed: number } {
  const t = heroGearTotals(h);
  return { hp: t.hpPct, atk: t.atkPct, def: t.defPct, atkFlat: t.atkFlat, hpFlat: t.hpFlat, defFlat: t.defFlat, attackSpeed: t.attackSpeed, moveSpeed: t.moveSpeed };
}

/** equipment utility → what the combat engine reads (gear already capped in gearTotals; skill ranks → rankedKit) */
export function combatModifiers(h: OwnedHero): CombatModifiers {
  const g = heroGearTotals(h);
  const perk = starPerk(heroStar(h));
  const stars = constellationBonuses(h);
  const per = <T>(f: (k: SkillKind) => T) => Object.fromEntries(SLOTS.map(k => [k, f(k)])) as Record<SkillKind, T>;
  return {
    ...(h.artifact ? { artifact: { kind: h.artifact.kind, stars: h.artifact.stars } } : {}),
    // Gear caps are applied first. The engine still caps combined CDR and single-skill BREAK.
    ...(stars.basic ? { basicPower: 1 + stars.basic } : {}),
    skillPower: per(() => (1 + g.skillDamage) * (1 + stars.skill)),
    cooldown: per(k => (1 - g.cooldownReduction) * perk.cooldown * (k === 'ult' ? 1 : 1 - stars.haste)),
    breakBonus: per(() => g.breakPower + stars.breakPower),
    healing: (1 + g.healingPower) * (1 + stars.support),
    shieldPower: (1 + g.shieldPower) * (1 + stars.support),
    healingReceived: (1 + g.healingReceived) * (1 + stars.received),
    critChance: CRIT_CHANCE_BASE + g.critChance + perk.crit + stars.crit,
    critMultiplier: CRIT_MULTIPLIER_BASE + g.critDamage,
    damageReduction: g.damageReduction + (1 - g.damageReduction) * stars.guard,
    bleedReduction: g.bleedReduction,
    diveReduction: g.diveReduction,
    execution: g.execution,
    mistHunter: g.mistHunter,
    statusResist: { poison: g.poisonReduction, root: g.rootReduction },
    ...(perk.startGauge ? { startGauge: perk.startGauge } : {}),
  };
}

/** a hero developed to a power profile (simulations / future "recommended power" previews) */
export function applyProfile(h: OwnedHero, p: PowerProfile, level = p.level): OwnedHero {
  const cls = HERO_BY_ID[h.templateId].cls;
  const lv = Math.min(levelCap(), level);
  const gear = p.gear ? profileGear(cls, p.gear) : {};
  for (const i of Object.values(gear)) if (i) i.equippedHeroId = h.uid;
  const tier = BREAKTHROUGHS.filter(b => lv >= b.toLevel).length;
  const ranks = p.skillProfile ? skillProfileRanks(HERO_BY_ID[h.templateId].id, cls, p.skillProfile) : { ...p.ranks };
  return { ...h, level: lv, exp: 0, breakthroughTier: tier, skillRanks: ranks, gear };
}
