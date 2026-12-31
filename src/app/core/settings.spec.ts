import { frameDue } from '../shared/frame-due';
import { FloatText, floatShown } from '../battle/board/board.component';
import { chosenLevel } from '../pages/gacha/summon-book/book-quality';
import { DEFAULT_SETTINGS, dotOn, qualityStep, readSettings, resetSettings, setSettings, settings } from './settings';

describe('settings of this device', () => {
  beforeEach(resetSettings);
  afterEach(() => { resetSettings(); localStorage.removeItem('eldervane-settings'); });

  it('always reads a complete, valid set', () => {
    for (const raw of [null, '', '{oops', '[]', '7', 'null']) expect(readSettings(raw)).toEqual(DEFAULT_SETTINGS);
    const s = readSettings(JSON.stringify({ quality: 'ultra', fps: 30, embers: 'no', speed: 3, cutIn: 'off', awake: true, junk: 1, dots: { mail: false, news: 4 } }));
    expect(s).toEqual({ ...DEFAULT_SETTINGS, fps: 30, cutIn: 'off', awake: true, dots: { ...DEFAULT_SETTINGS.dots, mail: false } });
  });

  it('remembers a choice and goes back to the first day', () => {
    setSettings({ speed: 4, numbers: 'crit' });
    expect(settings().speed).toBe(4);
    expect(readSettings(localStorage.getItem('eldervane-settings')).numbers).toBe('crit');
    resetSettings();
    expect(settings()).toEqual(DEFAULT_SETTINGS);
  });

  it('one switch hides every red dot, each kind has its own', () => {
    expect(dotOn('mail')).toBeTrue();
    setSettings({ dots: { ...settings().dots, mail: false } });
    expect([dotOn('mail'), dotOn('news')]).toEqual([false, true]);
    setSettings({ dots: { ...settings().dots, all: false } });
    expect(dotOn('news')).toBeFalse();
  });

  it('draws the scenes at the pace of the device, or as sharp as the player chose', () => {
    expect(qualityStep(2, 3)).toBe(2);
    setSettings({ quality: 'high' }); expect(qualityStep(2, 3)).toBe(0);
    setSettings({ quality: 'mid' }); expect(qualityStep(2, 3)).toBe(1);
    setSettings({ quality: 'low' }); expect(qualityStep(0, 3)).toBe(3);
    // the summon book: a computer starts at 0, a phone at 2
    expect((['auto', 'high', 'mid', 'low'] as const).map(q => chosenLevel(0, q))).toEqual([0, 0, 1, 3]);
    expect((['auto', 'high', 'mid', 'low'] as const).map(q => chosenLevel(2, q))).toEqual([2, 1, 2, 3]);
  });

  it('shows the numbers the player wants, and always the words', () => {
    const f = (kind: string, rest: object): FloatText => ({ id: 1, r: 0, c: 0, kind, ...rest }) as unknown as FloatText;
    const all = [f('dmg', { amount: 5 }), f('crit', { amount: 9 }), f('heal', { amount: 3 }), f('immune', { text: 'x' })];
    expect(all.map(x => floatShown(x, 'all'))).toEqual([true, true, true, true]);
    expect(all.map(x => floatShown(x, 'crit'))).toEqual([false, true, false, true]);
    expect(all.map(x => floatShown(x, 'off'))).toEqual([false, false, false, true]);
  });

  describe('pictures per second', () => {
    let clock = 1e7;
    /** pictures shown in ten seconds on a screen of `hz` */
    const shown = (hz: number, wobble = 0): number => {
      clock += 1e5;
      let n = 0;
      for (let i = 0; i < hz * 10; i++) n += +frameDue(clock + (i * 1000) / hz + (i % 2) * wobble);
      return n / 10;
    };
    it('keeps to the limit on every screen', () => {
      expect(shown(144)).toBe(144);
      setSettings({ fps: 60 });
      expect(shown(60, 1)).toBeGreaterThan(59.5);
      expect(shown(60.1)).toBeGreaterThan(59.5);
      expect(shown(120)).toBeCloseTo(60, 0);
      for (const hz of [75, 90, 144, 165]) expect(Math.abs(shown(hz) - 60)).withContext(hz + ' Hz').toBeLessThan(6);
      setSettings({ fps: 30 });
      expect(shown(60, 1)).toBeCloseTo(30, 0);
      expect(shown(24)).toBe(24);
    });
    it('answers every loop of one frame the same', () => {
      setSettings({ fps: 30 });
      clock += 1e5;
      for (let i = 0; i < 40; i++) {
        const t = clock + i * 16.7, first = frameDue(t);
        expect(frameDue(t)).toBe(first);
      }
    });
  });
});
