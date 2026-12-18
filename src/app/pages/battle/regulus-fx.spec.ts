import { tipAngle } from './regulus-fx';

describe('Regulus weapon atlas', () => {
  it('points both swords, the lance and axe along the flight tangent', () => {
    // The handles on the outer two columns are at the top of the atlas.
    for (const [column, tip] of [1, -1, -1, 1].entries()) {
      for (const [x, y] of [[-3, 4], [3, 4], [0, 5], [4, -3]]) {
        const rotation = tipAngle(column, x, y);
        expect(-tip * Math.sin(rotation)).toBeCloseTo(x / 5, 6);
        expect(tip * Math.cos(rotation)).toBeCloseTo(y / 5, 6);
      }
    }
  });
});
