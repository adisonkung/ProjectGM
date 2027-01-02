import { foundGuild, guildCheckIn, joinGuild, leaveGuild } from '../rules/guild';
import { action, done, nothing, oneOf, shape, text, whole } from './action';

export const makeGuild = action('guild.found', shape({ name: text(), crest: whole(0, 99), rule: oneOf('OPEN', 'APPROVAL', 'CLOSED'), minFloor: whole(0, 99) }), (s, a, at) => done(s, foundGuild(s, a, at.now)));
export const enterGuild = action('guild.join', shape({ id: text() }), (s, a, at) => done(s, joinGuild(s, a.id, at.now)));
export const guildDay = action('guild.checkIn', nothing, (s, _, at) => done(s, guildCheckIn(s, at.now)));
export const quitGuild = action('guild.leave', nothing, s => done(s, leaveGuild(s)));
