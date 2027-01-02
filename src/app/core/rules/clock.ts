/**
 * The day of the game begins at midnight in Thailand, for every player and wherever the code runs: the server lives in no
 * country, and a device with another time zone must not get a second day out of one.
 */
const ZONE = 7 * 3_600_000, DAY = 86_400_000;

/** the calendar of the game: read it with getUTC… */
export const gameDate = (now: Date | number): Date => new Date(+now + ZONE);
/** 2027-01-02 */
export const dayKey = (now: Date | number): string => gameDate(now).toISOString().slice(0, 10);
/** 0 = Sunday */
export const weekday = (now: Date | number): number => gameDate(now).getUTCDay();
const begin = (now: number): number => Math.floor((now + ZONE) / DAY) * DAY - ZONE;

/** first day of the week (Monday) / of the month, and the moment the next one begins */
const daysIn = (now: number): number => (weekday(now) + 6) % 7;
export const weekKey = (now: number): string => 'W' + dayKey(now - daysIn(now) * DAY);
export const yesterday = (now: number): string => dayKey(now - DAY);
export const nextDay = (now: number): number => begin(now) + DAY;
export const nextWeek = (now: number): number => begin(now) + (7 - daysIn(now)) * DAY;
export function nextMonth(now: number): number {
  const d = gameDate(now);
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1) - ZONE;
}
