import type { MailReward } from './mail';
import type { UnitSpec } from './unit';

/** a hero of a team as others see it: who, how many stars, which level */
export interface ArenaHero { id: string; star: number; level: number }
export interface ArenaTier { id: string; name: string; /** points it begins at */ from: number; color: string; /** sent at the end of the week */ reward: MailReward[] }

/** one of the five a player may challenge now. `gain` / `loss` = what the fight is worth. `guard` = a keeper of the arena, no player */
export interface ArenaFoe { id: string; guard: boolean; name: string; look: string; guild: string; points: number; power: number; team: ArenaHero[]; gain: number; loss: number; beaten: boolean }

/** a fight of the last days. `attacked` = this player was the one who came. `points` = what it changed for them */
export interface ArenaFight { id: string; attacked: boolean; won: boolean; left: boolean; name: string; look: string; guard: boolean; power: number; team: ArenaHero[]; points: number; at: number; /** may be answered with a fight of their own */ revenge: boolean }

export interface ArenaView {
  points: number; best: number; place: number; players: number; wins: number; losses: number;
  /** fights left today */
  left: number;
  foes: ArenaFoe[]; log: ArenaFight[];
}

/** a fight that has begun: the other team as it stands there */
export interface ArenaBout { id: string; foe: Pick<ArenaFoe, 'name' | 'look' | 'guard' | 'points' | 'power'>; rivals: UnitSpec[]; gain: number; loss: number }
/** what it brought. `points` = the change, `after` = the points now */
export interface ArenaSpoils { won: boolean; points: number; after: number; gold: number }
