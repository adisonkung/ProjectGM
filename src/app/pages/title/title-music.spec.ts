import { SoundService } from '../../core/services/sound.service';
import { TitleMusic } from './title-music';

const KEY = 'eldervane-title-music';

describe('TitleMusic', () => {
  let ctx: AudioContext, made: AudioBufferSourceNode[], sound: { [k: string]: unknown }, on: boolean;
  beforeEach(() => {
    localStorage.removeItem(KEY);
    ctx = new AudioContext();
    made = [];
    on = true;
    const create = ctx.createBufferSource.bind(ctx);
    spyOn(ctx, 'createBufferSource').and.callFake(() => { const s = create(); made.push(s); spyOn(s, 'start').and.callThrough(); return s; });
    sound = {
      output: () => (on ? { ctx, master: ctx.destination } : null), enabled: () => on, volume: () => 0.7, levels: () => ({ music: 1 }),
      setEnabled: (v: boolean) => (on = v), decode: jasmine.createSpy('decode').and.resolveTo(ctx.createBuffer(1, 62 * 8000, 8000)),
    };
  });
  afterEach(() => ctx.close());
  const music = () => new TitleMusic(sound as unknown as SoundService, () => undefined);

  it('starts by itself and loops exactly the song, inside the extra seconds of the file', async () => {
    const m = music();
    await m.play();
    await m.play();
    expect(made.length).toBe(1);
    expect(made[0].loop).toBeTrue();
    expect(made[0].loopStart).toBe(0.25);
    expect(made[0].loopEnd - made[0].loopStart).toBeCloseTo(61.3333, 3);
    expect(made[0].start).toHaveBeenCalledWith(jasmine.any(Number), 0.25);
    m.end(0.1);
  });

  it('stays silent when the sound of the game is off or the player muted the page, and remembers that', async () => {
    on = false;
    const m = music();
    await m.play();
    expect(made.length).toBe(0);
    localStorage.setItem(KEY, 'off');
    on = true;
    const muted = music();
    await muted.play();
    expect(made.length).toBe(0);
    // the button brings it back, also with the game switched off
    on = false;
    muted.toggle();
    await sound['decode'];
    await Promise.resolve();
    expect(on).toBeTrue();
    expect(localStorage.getItem(KEY)).toBe('on');
    muted.end(0.1);
  });

  it('never starts after the page was left, however late the file comes', async () => {
    const m = music(), playing = m.play();
    m.end(0.1);
    await playing;
    expect(made.length).toBe(0);
  });
});
