/** a moment as a clock in Thailand shows it (month 0 = January): the day of the game turns there, not where the tests run */
export const gameTime = (year: number, month: number, day: number, hour = 12, minute = 0): number => Date.UTC(year, month, day, hour - 7, minute);
