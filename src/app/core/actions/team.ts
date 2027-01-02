import { reconcileRelics } from '../rules/artifacts';
import { normalizePresets, presetToTeam, TEAM_PRESET_COUNT, TEAM_SIZE } from '../rules/team';
import { action, list, maybe, shape, text, uid, whole } from './action';

const slots = list(shape({ uid, r: whole(0, 99), c: whole(0, 99) }), TEAM_SIZE);

/** the whole line-up. Heroes nobody owns, doubles and cells outside the field stay out */
export const fieldTeam = action('team.set', shape({ team: slots }), (s, a) => [reconcileRelics({ ...s, team: presetToTeam({ name: '', team: a.team }, s.heroes) }), null]);

/** the team that defends the player in the arena. Nobody named = always the team of now */
export const arenaTeam = action('team.arena', shape({ team: slots }), (s, a) => { const { arenaTeam: _, ...rest } = s, team = presetToTeam({ name: '', team: a.team }, s.heroes); return [team.length ? { ...rest, arenaTeam: team } : rest, null]; });

export const PRESET_NAME_MAX = 16;
/** a saved line-up: a new name, a new team, or both */
export const keepPreset = action('team.preset', shape({ i: whole(0, TEAM_PRESET_COUNT - 1), name: maybe(text(PRESET_NAME_MAX)), team: maybe(slots) }), (s, a) =>
  [{ ...s, teamPresets: normalizePresets(s.teamPresets).map((p, i) => (i === a.i ? { name: a.name?.trim() || p.name, team: a.team ?? p.team } : p)) }, null]);
