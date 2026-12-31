import { TestBed } from '@angular/core/testing';
import { DEFAULT_SOUND, readSoundSettings, SoundService } from './sound.service';

describe('SoundService', () => {
  const KEY = 'eldervane-sound';
  beforeEach(() => localStorage.removeItem(KEY));
  afterEach(() => localStorage.removeItem(KEY));

  it('reads settings safely (defaults, clamps, bad JSON)', () => {
    expect(readSoundSettings(null)).toEqual(DEFAULT_SOUND);
    expect(readSoundSettings('{oops')).toEqual(DEFAULT_SOUND);
    expect(readSoundSettings('{"enabled":false,"volume":3}')).toEqual({ ...DEFAULT_SOUND, enabled: false, volume: 1 });
    expect(readSoundSettings('{"enabled":"x","volume":-1}')).toEqual({ ...DEFAULT_SOUND, volume: 0 });
    // what was stored before music, fights and buttons had levels of their own sounds as it did
    expect(readSoundSettings('{"enabled":true,"volume":0.4,"music":0.2,"fight":7,"ui":null}')).toEqual({ enabled: true, volume: 0.4, music: 0.2, fight: 1, ui: 1 });
  });

  it('remembers on/off and volume on this device', () => {
    const s = TestBed.inject(SoundService);
    s.setVolume(0.35);
    s.setEnabled(false);
    expect(s.enabled()).toBeFalse();
    expect(JSON.parse(localStorage.getItem(KEY)!)).toEqual({ ...DEFAULT_SOUND, enabled: false, volume: 0.35 });
  });

  it('makes no audio context while sound is off', () => {
    localStorage.setItem(KEY, JSON.stringify({ enabled: false, volume: 1 }));
    const spy = spyOn(window, 'AudioContext' as never).and.callThrough();
    const s = TestBed.inject(SoundService);
    s.preload(['solar-beam']);
    s.play('solar-beam');
    s.play('tap');
    s.play('summon');
    expect(spy).not.toHaveBeenCalled();
  });

  it('hands its output to the fight mixer only while sound is on', () => {
    const s = TestBed.inject(SoundService);
    expect(s.output('fight')?.ctx).toBeInstanceOf(AudioContext);
    s.setVolume(0);
    expect(s.output('fight')).toBeNull();
    s.setVolume(0.5);
    s.setEnabled(false);
    expect(s.output('fight')).toBeNull();
  });

  it('gives music, fights and buttons a level of their own, and puts everything back', () => {
    const s = TestBed.inject(SoundService);
    const gain = (k: 'music' | 'fight' | 'ui') => (s.output(k)!.master as GainNode).gain.value;
    expect([gain('music'), gain('fight'), gain('ui')]).toEqual([1, 1, 1]);
    s.setLevel('music', 0.25);
    s.setLevel('ui', 9);
    expect([gain('music'), gain('fight'), gain('ui')]).toEqual([0.25, 1, 1]);
    expect(JSON.parse(localStorage.getItem(KEY)!).music).toBe(0.25);
    s.reset();
    expect(gain('music')).toBe(1);
    expect(s.levels()).toEqual(DEFAULT_SOUND);
  });

  it('falls back to MP3 when the first format is missing, and to silence when nothing can be read', async () => {
    const asked: string[] = [];
    spyOn(window, 'fetch').and.callFake(async url => { asked.push(String(url)); return new Response(null, { status: 404 }); });
    expect(await TestBed.inject(SoundService).decode('fight-sfx/x', '?v=1')).toBeNull();
    expect(asked[asked.length - 1]).toBe('fight-sfx/x.mp3?v=1');
    expect(new Set(asked).size).toBe(asked.length);
  });

  it('leaves the opening of a dialog to its own sound, its buttons still tap', async () => {
    const s = TestBed.inject(SoundService), play = spyOn(s, 'play'), box = document.createElement('div');
    s.install();
    const show = async (sfx: string) => {
      box.innerHTML = `<div role="dialog" data-sfx="${sfx}"><button type="button">x</button></div>`;
      document.body.append(box);
      await new Promise(r => setTimeout(r));
    };
    try {
      await show('own');
      expect(play).not.toHaveBeenCalled();
      box.querySelector('button')!.click();
      expect(play).toHaveBeenCalledOnceWith('tap');
      await show('');
      expect(play).toHaveBeenCalledWith('open');
    } finally {
      box.remove();
      s.ngOnDestroy();
    }
  });
});
