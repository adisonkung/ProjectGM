import type { GameState } from '../models/game-state';
import { claimAllMissions, claimChest, claimMission, MissionClaim, PERIODS } from '../rules/missions';
import { action, count, nothing, oneOf, shape, text, whole } from './action';

const claimed = (s: GameState, r: MissionClaim | null) => [r?.state ?? s, r && { rewards: r.rewards, points: r.points, chests: r.chests }] as const;
export type Claimed = Omit<MissionClaim, 'state'>;

/** counts once a day, however often it is sent */
export const signedIn = action('mission.login', nothing, (s, _, at) => [count(s, 'LOGIN', at), null]);
/** null = nothing to take */
export const takeMission = action('mission.claim', shape({ id: text() }), (s, a, at) => claimed(s, claimMission(s, a.id, at.now)));
export const takeMissions = action('mission.claimAll', shape({ period: oneOf(...PERIODS) }), (s, a, at) => claimed(s, claimAllMissions(s, a.period, at.now)));
export const takeChest = action('mission.chest', shape({ period: oneOf(...PERIODS), at: whole(1, 1000) }), (s, a, at) => claimed(s, claimChest(s, a.period, a.at, at.now)));
