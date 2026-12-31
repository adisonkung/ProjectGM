import { resetSettings, setSettings } from '../core/settings';
import { FramePace } from './frame-pace';

describe('FramePace', () => {
  const run = (pace: FramePace, frames: number, ms: (level: number, i: number) => number) => { for (let i = 0; i < frames; i++) pace.sample(ms(pace.level, i)); };

  it('keeps what helped although the fight got heavier in the meantime', () => {
    const pace = new FramePace(0, 3);
    // every step makes a frame a fifth cheaper, and the scene becomes three times as heavy half way down
    run(pace, 1000, (level, i) => (i < 60 ? 30 : 90) * .8 ** level);
    expect(pace.level).toBe(3);
  });
  it('gives the sharp picture back when no step helped', () => {
    const pace = new FramePace(0, 3);
    run(pace, 1000, () => 33.3);
    expect(pace.level).toBe(0);
  });
  it('does not mistake the limit the player set for a slow device', () => {
    setSettings({ fps: 30 });
    try {
      const pace = new FramePace(0, 3);
      run(pace, 1000, () => 33.4);
      expect(pace.level).toBe(0);
      run(pace, 40, () => 60);
      expect(pace.level).toBe(1);
    } finally { resetSettings(); }
  });
  it('leaves a fast device alone', () => {
    const pace = new FramePace(0, 3);
    run(pace, 1000, () => 8.3);
    expect(pace.level).toBe(0);
  });
});
