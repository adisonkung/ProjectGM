import { gameTime } from '../../../testing/game-time';
import { GUILD_CHECKIN_COINS, GUILD_LEVEL_EXP, GUILD_MAX_LEVEL, GUILD_SEATS } from '../data/guild';
import { GameState } from '../models/game-state';
import { GuildListing } from '../models/guild';
import { checkInStreak, guildCheckIn, guildLevel, guildNameError, guildNameKey, guildSeats, joinBlocker, mayRemove, normalizeGuild } from './guild';

describe('guild rules', () => {
  const day = (d: number, h = 12) => gameTime(2026, 11, d, h);

  it('validates names', () => {
    expect(guildNameError('')).toBeTruthy();
    expect(guildNameError('ก')).toBeTruthy();
    expect(guildNameError('<script>')).toBeTruthy();
    expect(guildNameError('  ดารา   ฟ้าใหม่ ')).toBeNull();
    expect(guildNameKey('  Dawn  Blade ')).toBe(guildNameKey('dawn blade'));
  });

  it('a level takes more each time, and brings seats until the house is full', () => {
    expect(guildLevel(0)).toEqual({ level: 1, now: 0, max: GUILD_LEVEL_EXP });
    expect(guildLevel(GUILD_LEVEL_EXP - 1).level).toBe(1);
    expect(guildLevel(GUILD_LEVEL_EXP + 50)).toEqual({ level: 2, now: 50, max: 2 * GUILD_LEVEL_EXP });
    expect(guildLevel(1e9)).toEqual(jasmine.objectContaining({ level: GUILD_MAX_LEVEL, max: 0 }));
    expect([guildSeats(0), guildSeats(GUILD_LEVEL_EXP), guildSeats(1e9)]).toEqual([GUILD_SEATS.first, GUILD_SEATS.first + GUILD_SEATS.perLevel, GUILD_SEATS.most]);
  });

  it('says why somebody cannot join', () => {
    const g: GuildListing = { id: '12345', name: 'x', crest: 0, rule: 'APPROVAL', minFloor: 8, exp: 0, members: 3, leader: '' };
    expect(joinBlocker(g, 0)).toContain('ชั้น 8');
    expect(joinBlocker(g, 8)).toBeNull();
    expect(joinBlocker({ ...g, members: GUILD_SEATS.first }, 10)).toContain('เต็ม');
    expect(joinBlocker({ ...g, rule: 'CLOSED' }, 10)).toContain('ปิดรับ');
  });

  it('only who stands higher sends somebody away', () => {
    expect([mayRemove('LEADER', 'OFFICER'), mayRemove('OFFICER', 'MEMBER'), mayRemove('OFFICER', 'OFFICER'), mayRemove('OFFICER', 'LEADER'), mayRemove('MEMBER', 'MEMBER')]).toEqual([true, true, false, false, false]);
  });

  it('checks in once a day with a streak, whichever guild it is', () => {
    const guild = normalizeGuild({ id: '1', name: 'หนึ่ง' })!;
    expect(guildCheckIn({}, day(3))).withContext('no guild').toBeNull();
    let s = guildCheckIn<Pick<GameState, 'guild' | 'guildDay'>>({ guild }, day(3, 9))!;
    expect(s.guild!.coins).toBe(GUILD_CHECKIN_COINS);
    expect(guildCheckIn({ ...s, guild: { ...guild, id: '2' } }, day(3, 23))).withContext('another guild, the same day').toBeNull();
    s = guildCheckIn(s, day(4, 1))!;
    expect(s.guildDay!.streak).toBe(2);
    expect(checkInStreak(s.guildDay, day(5))).toBe(2);
    expect(checkInStreak(s.guildDay, day(7))).toBe(0);
    s = guildCheckIn(s, day(7))!;
    expect(s.guildDay!.streak).toBe(1);
    expect(s.guild!.coins).toBe(GUILD_CHECKIN_COINS * 3);
  });

  it('repairs saves', () => {
    expect(normalizeGuild({ id: 'x' })).toBeUndefined();
    expect(normalizeGuild({ id: 'x', name: 'y', crest: 99, coins: -5, role: 'KING' })).toEqual(jasmine.objectContaining({ crest: 0, coins: 0, role: 'MEMBER' }));
  });
});
