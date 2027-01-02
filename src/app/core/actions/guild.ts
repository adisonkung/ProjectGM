import { guildCheckIn } from '../rules/guild';
import { action, done, nothing } from './action';

/** The guild itself is no part of a save: founding, joining and all that belongs to members goes through GuildService to the server.
 *  What the check-in does for the guild (EXP, points) the server adds when this action arrives. */
export const guildDay = action('guild.checkIn', nothing, (s, _, at) => done(s, guildCheckIn(s, at.now)));
