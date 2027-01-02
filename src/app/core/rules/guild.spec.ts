import { gameTime } from '../../../testing/game-time';
import { GUILD_CHECKIN_COINS, GUILD_DIRECTORY } from '../data/guild';
import { checkInStreak, foundGuild, guildCheckIn, guildCode, guildNameError, joinBlocker, joinGuild, leaveGuild, normalizeGuild, searchGuilds } from './guild';

describe('guild rules', () => {
  const day = (d: number, h = 12) => gameTime(2026, 11, d, h);
  const base = { cleared: 0 } as { cleared: number; guild?: ReturnType<typeof normalizeGuild> };

  it('validates names', () => {
    expect(guildNameError('')).toBeTruthy();
    expect(guildNameError('ก')).toBeTruthy();
    expect(guildNameError('ดาบรุ่งอรุณ')).toContain('มีกิลด์ใช้แล้ว');
    expect(guildNameError('<script>')).toBeTruthy();
    expect(guildNameError('  ดารา   ฟ้าใหม่ ')).toBeNull();
  });

  it('founds a guild as leader, once', () => {
    const s = foundGuild(base, { name: ' ดารา  ฟ้าใหม่ ', crest: 2, rule: 'APPROVAL', minFloor: 5 }, day(3))!;
    expect(s.guild).toEqual(jasmine.objectContaining({ name: 'ดารา ฟ้าใหม่', crest: 2, rule: 'APPROVAL', minFloor: 5, role: 'LEADER', coins: 0 }));
    expect(foundGuild(s, { name: 'อีกกิลด์', crest: 0, rule: 'OPEN', minFloor: 0 }, day(3))).toBeNull();
    expect(foundGuild(base, { name: 'x', crest: 0, rule: 'OPEN', minFloor: 0 }, day(3))).toBeNull();
  });

  it('joins only open guilds the player qualifies for', () => {
    expect(joinGuild(base, 'g-dawn', day(3))!.guild!.role).toBe('MEMBER');
    expect(joinGuild(base, 'g-moon', day(3))).toBeNull(); // approval
    expect(joinGuild(base, 'nope', day(3))).toBeNull();
    const star = GUILD_DIRECTORY.find(g => g.id === 'g-star')!;
    expect(joinBlocker(star, 0)).toContain('ชั้น 8');
    expect(joinBlocker({ ...star, rule: 'OPEN', members: star.capacity }, 10)).toContain('เต็ม');
  });

  it('checks in once a day with a streak', () => {
    let s = joinGuild(base, 'g-dawn', day(3))!;
    s = guildCheckIn(s, day(3, 9))!;
    expect(s.guild!.coins).toBe(GUILD_CHECKIN_COINS);
    expect(guildCheckIn(s, day(3, 23))).toBeNull();
    s = guildCheckIn(s, day(4, 1))!;
    expect(s.guild!.checkIn!.streak).toBe(2);
    expect(checkInStreak(s.guild, day(5))).toBe(2);
    expect(checkInStreak(s.guild, day(7))).toBe(0);
    s = guildCheckIn(s, day(7))!;
    expect(s.guild!.checkIn!.streak).toBe(1);
    expect(s.guild!.coins).toBe(GUILD_CHECKIN_COINS * 3);
  });

  it('leaves and repairs saves', () => {
    const s = joinGuild(base, 'g-dawn', day(3))!;
    expect('guild' in leaveGuild(s)).toBeFalse();
    expect(normalizeGuild({ id: 'x' })).toBeUndefined();
    expect(normalizeGuild({ id: 'x', name: 'y', crest: 99, coins: -5, role: 'KING' })).toEqual(jasmine.objectContaining({ crest: 0, coins: 0, role: 'MEMBER', rule: 'OPEN' }));
  });

  it('searches by name or code', () => {
    expect(searchGuilds('จันทร์').map(g => g.id)).toEqual(['g-moon']);
    expect(searchGuilds(guildCode('g-lion')).map(g => g.id)).toEqual(['g-lion']);
    expect(searchGuilds('', true).every(g => g.rule === 'OPEN')).toBeTrue();
  });
});
