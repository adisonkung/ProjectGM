import { isBossRank } from '../models/monster';
import { StageDef, wavesOf } from '../models/stage';
import { MONSTERS } from './monsters';
import { Song } from './music.generated';

/** the floors that have music so far, in both difficulties (user 2026-12-30: 1–10 first) */
export const TOWER_SONG_FLOORS = 10;

/** the song under one wave of a tower floor: a wave with a boss in it has its own */
export function waveSong(stage: StageDef, wave: number): Song | null {
  const w = stage.floor <= TOWER_SONG_FLOORS ? wavesOf(stage)[wave] : undefined;
  if (!w) return null;
  const spawns = [...w.spawns, ...(w.reinforcements ?? []).flatMap(r => r.spawns)];
  return spawns.some(s => isBossRank(MONSTERS[s.monsterId]?.rank ?? 'COMMON')) ? 'boss' : 'tower';
}
