import { when } from './when';

describe('when', () => {
  it('leaves the day out only on that day', () => {
    const at = new Date(2027, 0, 2, 9, 5).getTime();
    expect(when(at, new Date(2027, 0, 2, 23, 59).getTime())).toBe('09:05');
    expect(when(at, new Date(2027, 0, 3, 0, 1).getTime())).toBe('2/1 09:05');
    expect(when(at, new Date(2028, 0, 2, 9, 5).getTime())).toBe('2/1 09:05');
  });
});
