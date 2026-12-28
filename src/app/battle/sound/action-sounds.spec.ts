import { HERO_SOUNDS } from '../../core/data/hero-sounds.generated';
import { castClipTiming } from '../../core/data/sprites';
import { SoundAction } from '../../core/models/sound';
import { SHIPPED_HERO_IDS } from '../../../testing/legacy-roster';
import { HERO_BY_ID } from '../../core/data/heroes';
import { ReviewSlot, skillReview } from '../../pages/sprite-lab/skill-review';
import { ActionSounds, SoundOut, VoiceStart } from './action-sounds';
import { heroSoundFiles } from './fight-sound';

interface Heard extends VoiceStart { at: number; level: number }
class Recorder implements SoundOut {
  clock = 0;
  heard: Heard[] = [];
  now() { return this.clock; }
  play(v: VoiceStart) {
    const h: Heard = { ...v, at: this.clock + v.delay, level: v.gain };
    this.heard.push(h);
    return { fade: (share: number) => void (h.level *= share), done: false };
  }
}
const TICK = 0.05;
const DEFS: Record<string, SoundAction> = {
  'a-skill': { cues: [['swing', 0.2, 0, 1], ['bang', 0.5, 0.12, 1, 1.5]] },
  'a-ult': { cues: [['rise', 0.1, 0, 1], ['blast', 0.6, 0.3, 1, 1, 0, 1]], hush: [[0.5, 0.2]] },
  'a-attack': { cues: [['bow', 0.1, 0, 1]], hits: [[['thud', 0.02, 0.05, 1]]] },
};

describe('ActionSounds', () => {
  let out: Recorder, s: ActionSounds;
  beforeEach(() => { out = new Recorder(); s = new ActionSounds(out, DEFS, () => 0.5); });
  /** `real` seconds of a fight at this speed */
  const run = (real: number, speed = 1, only?: number) => {
    for (let i = 0; i < Math.round(real / TICK); i++) {
      s.flush(speed, TICK, 0, only);
      out.clock += TICK;
      for (let k = 0; k < speed; k++) s.advance(TICK, only);
    }
  };
  const at = (file: string) => out.heard.find(h => h.file === file)!;

  it('starts every sound so that its loudest point lands on its moment', () => {
    s.begin(1, 'a', 'skill');
    run(1);
    expect(at('swing').at).toBeCloseTo(0.2, 5);
    expect(at('bang').at + 0.12).toBeCloseTo(0.5, 5);
    expect(at('bang').rate).toBe(1.5);
    expect(out.heard.length).toBe(2);
  });

  it('closes up at ×2 / ×4 without changing the pitch, joining a sound late if it must', () => {
    s.begin(1, 'a', 'skill', 4);
    run(0.5, 4);
    expect(at('swing').at).toBeCloseTo(0.05, 5);
    // .5 s of the fight = .125 s real, the loudest point still lands there
    expect(at('bang').at + 0.12).toBeCloseTo(0.125, 5);
    expect(at('bang').rate).toBe(1.5);
    out.heard = [];
    s.begin(1, 'a', 'ult', 4);
    run(0.5, 4);
    // .3 s of rise do not fit into .15 s: it begins at once, half way in
    expect(at('blast').offset).toBeCloseTo(0.15, 5);
    expect(at('blast').delay).toBe(0);
  });

  it('plays on the moment whatever the frames look like (several steps in one frame, a frame between two steps)', () => {
    s.begin(1, 'a', 'skill');
    for (const [clock, steps, into] of [[0, 0, 0.01], [0.17, 3, 0.01], [0.33, 3, 0.02], [0.36, 1, 0]]) {
      out.clock = clock + 0.01;
      s.advance(steps * TICK);
      s.flush(1, 0.12, into);
    }
    expect(at('swing').at).toBeCloseTo(0.2, 1);
    expect(at('bang').at + 0.12).toBeCloseTo(0.5, 1);
    // the loudest point is never cut off, however late it is
    s.begin(2, 'a', 'ult');
    s.advance(2);
    s.flush(1, TICK);
    expect(at('blast').offset).toBeCloseTo(0.26, 5);
  });

  it('lets the hit of a shot follow the real flight', () => {
    for (const flight of [0.2, 0.7]) {
      out.heard = [];
      const t0 = out.clock;
      s.begin(1, 'a', 'attack');
      run(0.3);
      s.hit(1, 0, flight);
      run(1);
      expect(at('thud').at + 0.05 - t0).toBeCloseTo(0.3 + flight + 0.02, 5);
    }
  });

  it('steps back before the big hit: only what came before it', () => {
    s.begin(1, 'a', 'ult');
    run(1);
    expect(at('rise').level).toBeCloseTo(0.2, 5);
    expect(at('blast').level).toBe(1);
  });

  it('holds everyone else still during an Ultimate, and lowers what still sounds', () => {
    s.begin(2, 'a', 'skill');
    run(0.25);
    s.begin(1, 'a', 'ult');
    run(1, 1, 1);
    expect(at('swing').level).toBeCloseTo(0.35, 5);
    expect(at('bang')).toBeUndefined();
    const t = out.clock;
    run(1);
    expect(at('bang').at + 0.12 - t).toBeCloseTo(0.25, 5);
  });

  it('forgets what a fallen hero was about to do, but a shot in the air still lands', () => {
    s.begin(1, 'a', 'attack');
    run(0.2);
    s.hit(1, 0, 0.5);
    s.begin(2, 'a', 'skill');
    run(0.1);
    s.fall(1);
    s.fall(2);
    run(1);
    expect(out.heard.map(h => h.file)).toEqual(['bow', 'thud']);
    s.begin(3, 'a', 'skill');
    s.settle(0.3);
    run(1);
    expect(out.heard.map(h => h.file)).toEqual(['bow', 'thud', 'swing']);
    expect(s.idle).toBeTrue();
  });

  it('never packs basic attacks on top of each other; skills always sound', () => {
    for (let i = 0; i < 8; i++) s.begin(i, 'a', 'attack');
    s.begin(9, 'a', 'skill');
    run(1);
    expect(out.heard.filter(h => h.file === 'bow').map(h => +h.gain.toFixed(2))).toEqual([0.8, 0.56]);
    expect(out.heard.filter(h => h.file === 'swing').length).toBe(1);
  });
});

describe('hero sounds', () => {
  const SLOTS: ReviewSlot[] = ['attack', 'skill', 'skill2', 'ult'];

  it('every hero has a sound for every action, and every hit of a real cast is heard', () => {
    for (const hero of SHIPPED_HERO_IDS.map(id => HERO_BY_ID[id])) for (const slot of SLOTS) {
      const key = `${hero.id}-${slot}`, def = HERO_SOUNDS[key];
      expect(def?.cues.length).withContext(key).toBeGreaterThan(0);
      if (!def) continue;
      const out = new Recorder(), s = new ActionSounds(out, HERO_SOUNDS, () => 0.5);
      const review = skillReview(hero.id, slot, { r: 1, c: 2 }, [2, 3, 4].map((id, i) => ({ id, pos: { r: i, c: 3 } })));
      const caster = [...review.ids].find(([, id]) => id === 1)![0];
      const landed = new Set<number>();
      let strikes = 0;
      for (const sample of review.samples) {
        s.advance(sample.t - out.clock);
        out.clock = sample.t;
        for (const e of sample.events) {
          if (!('src' in e) || e.src !== caster) continue;
          if (e.type === 'attack') s.begin(1, hero.id, 'attack');
          if (e.type === 'cast') s.begin(1, hero.id, e.kind);
          if (e.type === 'projectile') { landed.add(e.index ?? 0); s.hit(1, e.index ?? 0, e.flight); }
          if (e.type === 'clip') { landed.add(strikes); s.hit(1, strikes++, castClipTiming(hero.sprite, e.clip).hit); }
        }
        s.flush(1, TICK);
      }
      // what hangs on a hit is there exactly for the actions that send shots or strikes
      expect(!!def.hits).withContext(`${key}: hits`).toBe(landed.size > 0);
      expect((def.hits ?? []).every((_, n) => landed.has(n))).withContext(`${key}: every hit comes`).toBeTrue();
      expect(out.heard.length).withContext(`${key}: sounds`).toBe(def.cues.length + (def.hits ?? []).flat().length);
    }
  });

  it('loads only the sounds of the heroes on the field', () => {
    const team = heroSoundFiles(['aren', 'fei']);
    expect(team).toContain('ar-ult');
    expect(team).toContain('pierce-1');
    expect(team).not.toContain('ny-split');
    expect(heroSoundFiles([])).toEqual([]);
    expect(new Set(team).size).toBe(team.length);
  });
});
