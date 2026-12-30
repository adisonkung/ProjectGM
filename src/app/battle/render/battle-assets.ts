import { relicFxName } from '../../core/data/artifacts';
import type { RelicKind } from '../../core/models/artifact';
import { enemyInfo } from '../../core/data/enemies';
import { heroArt } from '../../core/data/hero-art';
import { MONSTER_SKILLS, MONSTERS } from '../../core/data/monsters';
import { cardFace, cutinArt } from '../../core/data/small-art';
import { spriteUrl } from '../../core/data/sprite-files';
import { CLASS_PROJECTILE, FX, SHEETS, SheetDef } from '../../core/data/sprites';
import { ULTIMATE_CUTINS } from '../../core/data/ultimate-cutins';
import { StageDef, wavesOf } from '../../core/models/stage';
import type { UnitSpec } from '../../core/models/unit';

/**
 * Every FX name a sheet can put on the board (skills, basic attack, projectiles, status / field / motion / sequence
 * cues, death / contact sparks). Shared by the Pixi texture warm-up and the pre-battle loading screen.
 */
export function sheetFxNames(def: SheetDef): string[] {
  return [...(def.preloadFx ?? []), def.deathFx, def.shieldFx, def.blinkFx, ...Object.values(def.damageFx ?? {}),
    ...Object.values(def.monsterFx ?? {}).flatMap(f => [...(f.cast ?? []), ...(f.activate ?? [])]),
    ...Object.values(def.fx ?? {}).flat(), ...(def.attackFx ?? []), ...Object.values(def.projectile ?? {}).flat(),
    ...Object.values(def.motionFx ?? {}).flatMap(f => [f.start, f.loop]),
    ...[def.companion?.loop, def.companion?.vanish, def.companion?.reappear],
    ...Object.values(def.appliedStatusFx ?? {}), ...Object.values(def.retaliateFx ?? {}), ...(def.selfReviveFx ?? []),
    ...Object.values(def.statusFx ?? {}).flatMap(f => [f.start, f.loop, f.end, f.accent?.fx]),
    ...[def.fieldFx?.start, def.fieldFx?.loop, def.fieldFx?.end, def.fieldFx?.residual, def.fieldFx?.wave?.rain, def.fieldFx?.wave?.impact],
    ...Object.values(def.sequenceFx ?? {}).flatMap(cues => cues.flatMap(cue => [...cue.names, ...Object.values(cue.variants ?? {}).flat(), ...(cue.outward?.trails ?? [])]))]
    .filter((n): n is string => !!n);
}

/** Files of the scripted layers (Ultimate sequences with their own curves): sampled unsmoothed, `drawFx`. */
export function trackedFxFiles(def: SheetDef): string[] {
  return Object.values(def.sequenceFx ?? {}).flat().flatMap(cue => [
    ...(cue.track || cue.outward ? [...cue.names, ...Object.values(cue.variants ?? {}).flat()] : []),
    ...(cue.outward?.trails ?? []),
  ]).map(n => FX[n]?.file).filter((f): f is string => !!f);
}

/** Image files of the FX names (+ their impact FX), unknown names skipped. */
export function fxFiles(names: Iterable<string>): string[] {
  const out = new Set<string>();
  for (const n of names) {
    const d = FX[n];
    if (!d) continue;
    out.add(d.file);
    if (d.pair && FX[d.pair]) out.add(FX[d.pair].file);
    if (d.hitFx && FX[d.hitFx]) out.add(FX[d.hitFx].file);
  }
  return [...out];
}

/**
 * Every monster a stage can field: all waves, reinforcements, survival hordes, and whatever those monsters summon
 * (skills + boss phases), followed transitively.
 */
export function stageMonsters(stage: StageDef): string[] {
  const ids: string[] = [];
  for (const w of wavesOf(stage)) {
    ids.push(...w.spawns.map(s => s.monsterId));
    for (const r of w.reinforcements ?? []) ids.push(...r.spawns.map(s => s.monsterId));
  }
  for (const g of stage.special?.horde?.groups ?? []) ids.push(...g.map(s => s.monsterId));
  ids.push(...(stage.waves ?? []));
  const seen = new Set<string>();
  while (ids.length) {
    const id = ids.pop()!;
    if (seen.has(id)) continue;
    seen.add(id);
    const def = MONSTERS[id] ?? MONSTERS[id.split('@')[0]];
    if (!def) continue;
    for (const sk of def.skills) for (const e of MONSTER_SKILLS[sk]?.effects ?? []) if (e.type === 'SUMMON') ids.push(...e.monsters.map(m => m.id));
    for (const p of def.phases ?? []) ids.push(...(p.summon ?? []).map(s => s.id));
  }
  return [...seen];
}

/** their sprite sheets */
export const stageMonsterSprites = (stage: StageDef): string[] =>
  [...new Set(stageMonsters(stage).map(id => enemyInfo(id)?.sprite).filter((s): s is string => !!s))];

/** Everything the board draws for these units' sheets: the sheets themselves + all their FX / projectile strips. */
export function battleSpriteFiles(sprites: Iterable<string | undefined>, equipped: Iterable<RelicKind | undefined> = []): string[] {
  const out = new Set<string>();
  const names: string[] = Object.values(CLASS_PROJECTILE).filter((n): n is string => !!n);
  for (const kind of equipped) if (kind) names.push(relicFxName(kind));
  for (const s of sprites) {
    const def = s ? SHEETS[s] : undefined;
    if (!s || !def) continue;
    out.add(s);
    names.push(...sheetFxNames(def));
  }
  for (const f of fxFiles(names)) out.add(f);
  return [...out];
}

/** What a fight shows of the team besides its strips: the cut-ins of the Ultimates (the key art of a hero without one) and the faces. */
export const teamPictures = (heroIds: readonly string[]): string[] => heroIds.flatMap(id => {
  const art = heroArt(id), cutin = ULTIMATE_CUTINS[id];
  return [cutin ? undefined : art?.banner, cardFace(id), ...[cutin?.file, ...(cutin?.layers ?? [])].map(f => f && cutinArt(f))];
}).filter((f): f is string => !!f).map(f => '/' + f);

/**
 * The pictures of a fight the player is about to start, for `NextArt`: the team first (it fights whatever is chosen), then the
 * monsters. The browser keeps them, so the loading screen of the fight only has to unpack them.
 */
export function fightAhead(team: readonly UnitSpec[], stage?: StageDef): string[] {
  const own = battleSpriteFiles(team.map(u => u.sprite), team.map(u => u.mods?.artifact?.kind));
  return [...own.map(f => spriteUrl(f)), ...teamPictures(team.map(u => u.heroId ?? '')), ...(stage ? battleSpriteFiles(stageMonsterSprites(stage)) : []).map(f => spriteUrl(f))];
}
