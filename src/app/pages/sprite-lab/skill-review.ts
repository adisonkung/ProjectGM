import { BattleEngine, BattleEvent, BattleUnit } from '../../battle/engine/battle-engine';
import { applyBuff } from '../../battle/engine/buffs';
import { ENEMIES } from '../../core/data/enemies';
import { HERO_BY_ID } from '../../core/data/heroes';
import { kitOf } from '../../core/data/hero-skills';
import { MONSTERS } from '../../core/data/monsters';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { animTiming, SHEETS, SkillKind } from '../../core/data/sprites';
import { SkillDefinition } from '../../core/models/combat';
import { Cell, Side } from '../../core/models/unit';
import { combatModifiers } from '../../core/rules/progression';
import { Relic, RelicKind } from '../../core/models/artifact';
import { heroStats } from '../../core/rules/stats';

export interface ReviewTarget {
  id: number;
  pos: Cell;
  statuses?: string[];
}
export interface ReviewSample {
  t: number;
  events: BattleEvent[];
  caster?: { mana: number; cd1: number; cd2: number };
  vitals: Record<number, { hpPct: number; shieldPct: number; manaPct?: number }>;
  statuses: Record<number, { id: string; left: number; sourceId: number }[]>;
  positions: Record<number, { r: number; c: number; flip?: boolean }>;
}

// Keep the actors on the board and the review engine on the same team for support skills.
export function usesTrainingAllies(skill: SkillDefinition): boolean {
  return (
    skill.target === 'LOWEST_HP_CLASS_ALLY' ||
    skill.effects.some((e) => e.type === 'REVIVE') ||
    skill.target === 'LOWEST_HP_ALLY' ||
    skill.target === 'LOWEST_HP_OTHER_ALLY' ||
    skill.effects.some(
      (e) =>
        (e.type === 'FIELD' && e.field.aura?.team === 'ALLY') ||
        (e.type === 'HEAL' && e.area === 'ALL_ALLIES' && skill.target === 'SELF'),
    )
  );
}

export type ReviewSlot = 'attack' | SkillKind;
export const TRAINING_ALLY = 199;
export function trialSlot(heroId: string, kind: RelicKind): ReviewSlot | undefined {
  const kit = kitOf(heroId, HERO_BY_ID[heroId].cls);
  switch (kind) {
    case 'dragon_pearl':
      return (['skill', 'skill2'] as const).find((k) => kit[k].effects.some((e) => e.type === 'DAMAGE'));
    case 'fate_hourglass':
      return 'ult';
    case 'star_core':
    case 'dawn_bell':
    case 'jade_lotus':
      return 'skill';
    default:
      return 'attack';
  }
}

/** Isolated training targets, one actual engine cast. Never reads/writes the player's save or changes kit data. */
export function skillReview(
  heroId: string,
  slot: ReviewSlot,
  casterCell: Cell,
  targets: ReviewTarget[],
  monsterId = 'forest_slime',
  sourceSide: Side = 'ally',
  artifact?: Relic,
  trial = false,
) {
  const hero = HERO_BY_ID[heroId];
  const skill = kitOf(heroId, hero.cls)[slot];
  const alliedTargets = usesTrainingAllies(skill);
  const trainingHero = HERO_BY_ID['bailong'];
  const enemy = MONSTERS[monsterId] ? monsterId : 'forest_slime';
  const owned = { uid: 1, templateId: heroId, level: 1, potential: 'B' as const, artifact };
  const scenario = trial ? artifact?.kind : undefined;
  // Mixed team skills (e.g. Garrick's taunt + group buff) need both teams on the field.
  const helper =
    !alliedTargets &&
    (artifact?.kind === 'dawn_bell' ||
      skill.effects.some(
        (e) => (e.type === 'SHIELD' && e.allyPct > 0) || (e.type === 'APPLY_STATUS' && e.area === 'ALL_ALLIES'),
      ));
  const engine = new BattleEngine({
    allies: [
      {
        heroId,
        name: hero.name,
        cls: hero.cls,
        sprite: hero.sprite,
        pos: { r: 0, c: 1 },
        stats: heroStats(hero, owned),
        mods: artifact ? combatModifiers(owned) : undefined,
      },
      ...(alliedTargets ? targets : helper ? targets.slice(0, 1) : []).map((_, i) => ({
        heroId: trainingHero.id,
        name: 'พันธมิตรฝึก',
        cls: trainingHero.cls,
        sprite: trainingHero.sprite,
        pos: { r: i % 3, c: 2 + Math.floor(i / 3) },
        stats: heroStats(trainingHero, { uid: i + 2, templateId: trainingHero.id, level: 1, potential: 'B' }),
      })),
    ],
    stage: {
      floor: 1,
      mode: 'eliminate',
      timeLimit: 999,
      enemies: (alliedTargets ? targets.slice(0, 1) : targets).map((_, i) => ({
        enemy,
        r: i % 3,
        c: Math.floor(i / 3),
      })),
    },
    enemyTemplates: ENEMIES,
    monsters: MONSTERS,
    seed: 7,
  });
  const freeze = () =>
    engine.units.forEach((u) => {
      u.castLock = 1e6;
    });
  freeze(); // suppress the opening automatic attack before the first combat step, too
  engine.step(0.05);
  const caster = engine.units.find((u) => u.heroId === heroId)!;
  const foes = engine.units.filter((u) => u.side === 'enemy' && u.alive);
  if (sourceSide === 'enemy')
    for (const u of engine.units) {
      u.side = u.side === 'ally' ? 'enemy' : 'ally';
      // Stage completion counts required enemies in the current wave; mirror fixture membership too.
      u.wave = u.side === 'enemy' ? engine.flow.waveIndex : -1;
      u.required = u.side === 'enemy';
    }
  const ids = new Map<number, number>([[caster.id, 1]]);
  const place = (u: BattleUnit, at: Cell) => {
    engine.grid.move(u.id, u.pos, at);
    u.pos = { ...at };
    u.x = at.c;
    u.y = at.r;
  };
  place(caster, casterCell);
  if (helper) {
    const ally = engine.units.find((u) => u.side === sourceSide && u !== caster)!;
    const cell = Array.from({ length: 48 }, (_, i) => ({ r: i % 3, c: Math.floor(i / 3) }))
      .filter((p) => ![casterCell, ...targets.map((t) => t.pos)].some((q) => q.r === p.r && q.c === p.c))
      .sort((a, b) => Math.abs(a.c - casterCell.c) - Math.abs(b.c - casterCell.c))[0];
    place(ally, cell);
    ids.set(ally.id, TRAINING_ALLY);
  }
  const training = alliedTargets ? engine.units.filter((u) => u.side === sourceSide && u !== caster) : foes;
  training.forEach((u, i) => {
    place(u, targets[i].pos);
    ids.set(u.id, targets[i].id);
    // Training HP keeps all four targets visible; source hero uses its real 3★ Lv1 stats.
    // Keep realistic recipient HP for shields so their bar is visible; damage fixtures remain durable.
    if (!alliedTargets || !skill.effects.some((e) => e.type === 'SHIELD')) u.maxHp = 100000;
    u.hp = alliedTargets ? u.maxHp * (i === 0 ? 0.4 : 0.7) : u.maxHp;
    for (const status of targets[i].statuses ?? []) {
      if (STATUS_EFFECTS[status]) applyBuff(u, STATUS_EFFECTS[status], caster.id);
    }
  });
  freeze();
  if (skill.effects.some((e) => e.type === 'REVIVE')) {
    Object.assign(training[0], { hp: 0, alive: false, life: 'DEAD_VISIBLE', targetable: false, deathOrder: 1 });
  }
  // Each run is isolated. Prepare prerequisites only, never synthesize a passive event.
  caster.cd1 = scenario === 'fate_hourglass' ? 9 : 0;
  caster.cd2 = scenario === 'fate_hourglass' ? 6 : 0;
  caster.mana = 0;
  if (scenario === 'thunder_eye') caster.relicHits = 4;
  if (scenario === 'jade_heart') caster.relicHits = 5;
  if (scenario === 'crimson_thorn') caster.relicHits = 3;
  if (scenario === 'night_fang') foes[0].hp = foes[0].maxHp * 0.2;
  if (scenario === 'moon_chalice') foes[0].hp = 1;
  if (scenario === 'moon_chalice' || scenario === 'jade_lotus' || scenario === 'eternal_aegis')
    caster.hp = Math.floor(caster.maxHp * 0.35);
  engine.drainEvents();
  const start = engine.time;
  const samples: ReviewSample[] = [];
  const snapshot = () =>
    samples.push({
      t: engine.time - start,
      events: engine.drainEvents(),
      caster: { mana: caster.mana, cd1: caster.cd1, cd2: caster.cd2 },
      positions: Object.fromEntries(
        engine.units
          .filter((u) => ids.has(u.id))
          .map((u) => {
            const target = engine.units.find((t) => t.id === u.targetId && t.alive);
            const flip =
              u.actionFacing?.left ??
              (target && target.pos.c !== u.pos.c ? target.pos.c < u.pos.c : u.side === 'enemy');
            return [ids.get(u.id)!, { r: u.y, c: u.x, flip }];
          }),
      ),
      vitals: Object.fromEntries(
        engine.units
          .filter((u) => ids.has(u.id))
          .map((u) => [
            ids.get(u.id)!,
            {
              hpPct: (u.hp / u.maxHp) * 100,
              shieldPct: (u.shield / u.maxHp) * 100,
              manaPct: u.maxMana ? (u.mana / u.maxMana) * 100 : 0,
            },
          ]),
      ),
      statuses: Object.fromEntries(
        engine.units
          .filter((u) => ids.has(u.id))
          .map((u) => [
            ids.get(u.id)!,
            u.buffs.map((b) => ({ id: b.def.id, left: b.remaining, sourceId: ids.get(b.sourceId) ?? b.sourceId })),
          ]),
      ),
    });
  snapshot();
  const target =
    skill.target === 'SELF' ? caster : alliedTargets ? engine.skills.pickTarget(caster, skill, foes[0]) : foes[0];
  if (!target) throw new Error('No valid review target');
  if (scenario && ['soul_lantern', 'eternal_aegis', 'jade_heart', 'crimson_thorn'].includes(scenario)) {
    const hit: SkillDefinition = {
      ...skill,
      delivery: 'PROJECTILE',
      effects:
        scenario === 'soul_lantern'
          ? [{ type: 'APPLY_STATUS', status: 'poison', to: 'PRIMARY' }]
          : [{ type: 'DAMAGE', area: 'SINGLE', primary: 0.2 }],
    };
    engine.skills.use(foes[0], 'attack', hit, caster);
  } else engine.skills.use(caster, slot, skill, target);
  snapshot();
  // Combat's fixed 50 ms step, including status expiry; automatic attacks/movement stay frozen for the demo.
  const fieldDuration = Math.max(0, ...skill.effects.filter((e) => e.type === 'FIELD').map((e) => e.field.duration));
  // Statuses that last until consumed (Infinity, e.g. Lucien's Sacred Burden) must not stretch the replay forever.
  const finite = (s: number) => (Number.isFinite(s) ? s : 0);
  const protectionDuration = Math.max(
    0,
    ...skill.effects.map((effect) => {
      if (effect.type === 'APPLY_STATUS')
        return finite(effect.duration ?? STATUS_EFFECTS[effect.status]?.duration ?? 0);
      if (effect.type === 'SHIELD') return effect.duration;
      return 0;
    }),
  );
  const statusDuration = Math.max(
    0,
    ...skill.effects
      .filter((e) => e.type === 'APPLY_STATUS')
      .map((e) => finite(e.duration ?? STATUS_EFFECTS[e.status]?.duration ?? 0)),
  );
  // Keep sampling self-buffs that own visible loops through their real expiry.
  const loops = SHEETS[hero.sprite ?? '']?.statusFx;
  const loopDuration = Math.max(
    0,
    ...skill.effects.map((e) =>
      e.type === 'APPLY_STATUS' && e.to === 'SELF' && loops?.[e.status]
        ? finite(e.duration ?? STATUS_EFFECTS[e.status]?.duration ?? 0)
        : 0,
    ),
  );
  const timing = animTiming(hero.sprite, slot);
  const seconds = Math.max(
    artifact ? 6 : 0,
    timing.total + 1,
    timing.hit +
      Math.max(4.2, fieldDuration + 1.2, protectionDuration + 0.35, statusDuration + 1.2, loopDuration + 0.2),
  );
  for (let i = 0; i < Math.ceil(seconds / 0.05); i++) {
    freeze();
    engine.step(0.05);
    snapshot();
  }
  return { ids, samples };
}
