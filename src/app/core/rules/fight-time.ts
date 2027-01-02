import { ENEMIES } from '../data/enemies';
import { MONSTERS } from '../data/monsters';
import type { StageDef } from '../models/stage';
import { wavesOf } from '../models/stage';

/**
 * A fight is fought on the device of the player, the server only hears how it ended. It cannot fight it again (that takes a
 * hundred times the work one request may do), but it knows what stood in the way and who was sent: nobody wins faster than this.
 */

/**
 * Foe HP that falls per second and point of the team's ATK. The best of 39 stages is 1.41 (near-maxed 6★ teams, AUTO with a full
 * gauge, Ascension I); artifacts, the blade trace and a good hand add to it. Far above on purpose: an honest win is never refused.
 */
export const MOST_DAMAGE = 4;
/** Seconds no fight is shorter than. In the Skill Trial it is all that is known: the foes are made from the team itself (4.4 s at best) */
const LEAST = 2;

/** what has to fall for a win: every wave with its reinforcements. Carriers may run away, summoned ones do not count */
export function foeHp(stage: StageDef): number {
  const tuning = Math.max(1, stage.monsterTuning?.hp ?? 1), scale = stage.difficultyScale?.hp ?? 1;
  const hp = (id: string): number => {
    const m = MONSTERS[id];
    return m ? (m.ai.movement === 'FLEE' ? 0 : m.stats.maxHp * tuning * scale) : (ENEMIES[id] ? 1 : 0);
  };
  return wavesOf(stage).reduce((all, w) => all + [w.spawns, ...(w.reinforcements ?? []).map(r => r.spawns)].flat().reduce((sum, e) => sum + hp(e.monsterId), 0), 0);
}

/** seconds of the fight's own clock a win takes at the very least */
export const quickestWin = (stage: StageDef, atk: number): number => (stage.mode === 'survive' ? stage.timeLimit - 1 : quickestFall(foeHp(stage), atk));
/** the same for foes that are no monsters */
export const quickestFall = (hp: number, atk: number): number => Math.max(LEAST, hp / (Math.max(1, atk) * MOST_DAMAGE));
