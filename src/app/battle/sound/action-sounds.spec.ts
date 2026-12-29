import { HERO_SOUNDS, MONSTER_SOUNDS, RELIC_SOUNDS } from '../../core/data/fight-sounds.generated';
import { MONSTERS, MONSTER_SKILLS, attackWindupOf } from '../../core/data/monsters';
import { FARM_DUNGEONS, ascensionDuel } from '../../core/data/economy';
import { baseMonsterId } from '../../core/data/monsters-dungeon';
import { STAGES } from '../../core/data/stages';
import { RAIDS, raidStage } from '../../core/data/regulus';
import { StageDef } from '../../core/models/stage';
import { castClipTiming } from '../../core/data/sprites';
import { SoundAction } from '../../core/models/sound';
import { SHIPPED_HERO_IDS } from '../../../testing/legacy-roster';
import { HERO_BY_ID } from '../../core/data/heroes';
import { monsterReview } from '../../pages/sprite-lab/monster-review';
import { ReviewSlot, skillReview } from '../../pages/sprite-lab/skill-review';
import { stageMonsters } from '../render/battle-assets';
import { ActionSounds, SoundOut, VoiceStart } from './action-sounds';
import { fightSoundFiles, monsterSoundNames } from './fight-sound';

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
  'pulse-cast': { cues: [['drone', 0, 0, 1], ['boom', 2, 0.1, 1]] },
  'imp-attack': { cues: [['claw', 0.1, 0, 1]], rank: 'foe' },
  'imp-death': { cues: [['drop', 0.5, 0, 1]], rank: 'foe' },
  'king-attack': { cues: [['hammer', 0.1, 0, 1]], rank: 'boss' },
  'king-death': { cues: [['crash', 0.8, 0.1, 1]], rank: 'boss' },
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

  it('follows the real cast: a slowed charge is released later, a stopped one breaks off', () => {
    s.begin(5, 'pulse', 'cast');
    let done = 0;
    for (let i = 0; i < 60; i++) {
      s.flush(1, TICK);
      out.clock += TICK;
      done += TICK * 0.8;
      s.advance(TICK, undefined, () => (done < 2 ? done : undefined));
    }
    expect(at('boom').at + 0.1).toBeCloseTo(2.5, 1);
    out.heard = [];
    s.begin(5, 'pulse', 'cast');
    run(1);
    s.cut(5);
    run(2);
    expect(out.heard.map(h => [h.file, h.level])).toEqual([['drone', 0]]);
    // a hero's action is not a cast: an interrupt that misses changes nothing
    s.begin(1, 'a', 'skill');
    s.cut(1);
    out.heard = [];
    run(1);
    expect(out.heard.length).toBe(2);
  });

  it('a cast that is over keeps its own time when the next one of the same unit begins', () => {
    s = new ActionSounds(out, { ...DEFS, 'gate-cast': { cues: [['open', 1, 0, 1], ['shut', 2, 0, 1]] } }, () => 0.5);
    s.begin(5, 'gate', 'cast');
    // one second of casting, half a second of rest, then the engine casts again: it moves before it tells
    for (let i = 1; i <= 60; i++) {
      s.flush(1, TICK);
      out.clock += TICK;
      const t = i * TICK;
      s.advance(TICK, undefined, () => (t <= 1 ? t : t < 1.5 ? undefined : t - 1.5));
      if (i === 30) s.begin(5, 'pulse', 'cast');
    }
    expect(at('shut').at).toBeCloseTo(2, 1);
  });

  it('holds a long charge while an Ultimate plays, and goes on where it was', () => {
    s.begin(5, 'pulse', 'cast');
    run(1);
    s.begin(1, 'a', 'ult');
    run(1, 1, 1);
    expect(at('drone').level).toBe(0);
    run(1.5);
    const again = out.heard.filter(h => h.file === 'drone')[1];
    expect(again.offset).toBeCloseTo(1, 5);
    expect(again.level).toBe(1);
    expect(at('boom').at + 0.1).toBeCloseTo(3, 5);
  });

  it('keeps monsters in the background: two blows at a time beside those of the heroes, a boss always', () => {
    for (let i = 0; i < 6; i++) s.begin(10 + i, 'imp', 'attack');
    s.begin(1, 'a', 'attack');
    s.begin(20, 'king', 'attack');
    for (let i = 0; i < 6; i++) { s.fall(10 + i); s.begin(10 + i, 'imp', 'death'); }
    run(1);
    const n = (file: string) => out.heard.filter(h => h.file === file).length;
    expect([n('claw'), n('bow'), n('hammer'), n('drop')]).toEqual([0, 1, 1, 2]);
    for (let i = 0; i < 6; i++) s.begin(10 + i, 'imp', 'attack');
    run(1);
    expect(n('claw')).toBe(2);
  });

  it('lets the last one fall when the stage is over', () => {
    s.begin(20, 'king', 'attack');
    s.fall(20);
    s.begin(20, 'king', 'death');
    s.settle();
    run(1);
    expect(out.heard.map(h => h.file)).toEqual(['crash']);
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
    const team = fightSoundFiles(['aren', 'fei']);
    expect(team).toContain('ar-ult');
    expect(team).toContain('pierce-1');
    expect(team).not.toContain('ny-split');
    expect(fightSoundFiles([])).toEqual([]);
    expect(new Set(team).size).toBe(team.length);
  });
});

const DUELS = [1, 2, 3].flatMap(tier => (['aegis_sentinel', 'jadecrest_guardian'] as const).map(boss => ascensionDuel(tier, boss)));
const PLACES: [string, StageDef[], number][] = [
  ['the tower', STAGES, 21],
  ['the weekly boss', RAIDS.map(raidStage), 3],
  ['the daily dungeons', [...FARM_DUNGEONS.filter(d => /^(training|hunt)_/.test(d.id)).map(d => d.stage), ...DUELS], 10],
];
for (const [place, stages, count] of PLACES) describe(`sounds of ${place}`, () => {
  const ids = [...new Set(stages.flatMap(stageMonsters).map(baseMonsterId))];

  it('every monster is heard when it strikes, on the blow, and when it falls', () => {
    expect(ids.length).toBeGreaterThanOrEqual(count);
    for (const id of ids) {
      const attack = MONSTER_SOUNDS[`${id}-attack`], m = MONSTERS[id];
      expect(attack?.cues.length).withContext(id).toBeGreaterThan(0);
      expect(MONSTER_SOUNDS[`${id}-death`]?.cues.length).withContext(id).toBeGreaterThan(0);
      expect(!!attack?.hits).withContext(`${id}: a shot lands`).toBe(m.attack.delivery === 'PROJECTILE');
      const loudest = [...(attack?.cues ?? [])].sort((a, b) => b[3] - a[3])[0];
      expect(Math.abs((loudest?.[1] ?? 9) - attackWindupOf(m))).withContext(`${id}: on the blow`).toBeLessThan(0.04);
    }
  });

  it('every skill has its charge and its release, every phase and broken cast a sound', () => {
    for (const id of ids) {
      const m = MONSTERS[id], phases = m.phases ?? [];
      for (const p of phases) expect(MONSTER_SOUNDS[`${p.id}-phase`]).withContext(p.id).toBeDefined();
      for (const skill of [...m.skills, ...phases.flatMap(p => Object.values(p.replaceSkills ?? {}))]) {
        const def = MONSTER_SOUNDS[`${skill}-cast`], cast = MONSTER_SKILLS[skill].castTime;
        expect(def?.cues.length).withContext(skill).toBeGreaterThan(1);
        expect(def?.cues.some(c => c[1] - c[2] < 0.5)).withContext(`${skill}: heard from the start`).toBeTrue();
        // a barrage comes down cell by cell: a sound for each weapon that lands
        if (MONSTER_SKILLS[skill].laneBarrage) expect(def?.hits?.map(h => h.length > 0)).withContext(skill).toEqual(Array(16).fill(true));
        else expect(def?.cues.some(c => c[1] >= cast - 0.02 && c[1] < cast + 0.7)).withContext(`${skill}: released`).toBeTrue();
        if (MONSTER_SKILLS[skill].breakRequired) expect(MONSTER_SOUNDS[`${skill}-broken`]).withContext(skill).toBeDefined();
      }
    }
  });

  it('a real cast plays every one of its sounds', () => {
    for (const id of ids) for (const skill of MONSTERS[id].skills) {
      const out = new Recorder(), s = new ActionSounds(out, MONSTER_SOUNDS, () => 0.5);
      const review = monsterReview(id, skill, { r: 1, c: 8 }, [2, 3, 4].map((n, i) => ({ id: n, pos: { r: i, c: 7 } })), true);
      expect(review.ok).withContext(skill).toBeTrue();
      const wanted = new Set<string>();
      for (const sample of review.samples) {
        s.advance(sample.t - out.clock);
        out.clock = sample.t;
        for (const e of sample.events) if (e.type === 'castStart') { wanted.add(e.id!); s.begin(1, e.id, 'cast'); }
        s.flush(1, TICK);
      }
      expect(wanted.has(skill)).withContext(skill).toBeTrue();
      expect(out.heard.length).withContext(skill).toBe([...wanted].reduce((n, k) => n + MONSTER_SOUNDS[`${k}-cast`].cues.length, 0));
    }
  });
});

describe('files of a fight', () => {
  it('loads what a floor can sound by, also of those who are called and of the second phase', () => {
    const king = fightSoundFiles(monsterSoundNames(stageMonsters(STAGES[6])));
    expect(king).toContain('gk-horn');
    expect(king).toContain('gk-fury');
    expect(king).not.toContain('fo-pulse');
    const last = fightSoundFiles(monsterSoundNames(stageMonsters(STAGES[19])));
    for (const f of ['fo-pulse', 'fo-break', 'fo-awake', 'fo-spire', 'boss-fall']) expect(last).toContain(f);
  });

  it('finds the sounds of the variants a dungeon is filled with', () => {
    const hunt = fightSoundFiles(monsterSoundNames(stageMonsters(FARM_DUNGEONS.find(d => d.id === 'hunt_5')!.stage)));
    for (const f of ['cg-bite', 'ob-ram', 'rs-shot', 'fg-bomb', 'fg-fall']) expect(hunt).toContain(f);
    const duel = fightSoundFiles(monsterSoundNames(stageMonsters(ascensionDuel(3, 'aegis_sentinel'))));
    for (const f of ['ag-shield', 'ag-beam', 'ag-break', 'ag-fall']) expect(duel).toContain(f);
    expect(duel).not.toContain('jc-roar');
  });

  it('leaves Solar Oculus to the sounds he has already and only adds his fall', () => {
    const own = monsterSoundNames(stageMonsters(ascensionDuel(1, 'solar_oculus')));
    expect(own).toContain('solar_eclipse');
    expect(Object.keys(MONSTER_SOUNDS).filter(k => own.includes(k.slice(0, k.lastIndexOf('-'))))).toEqual(['solar_oculus-death']);
  });
});
