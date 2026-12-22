import { appliedStatusFx, FX, fxFor } from '../../core/data/sprites';
import { groundFxCell } from '../../battle/render/fx-clip';
import { KINDS } from '../../core/data/artifacts';
import { skillReview, trialSlot } from './skill-review';

describe('Phantom Crossing actual-engine review', () => {
  it('exports movement, three arrival contacts without early damage, and facing only after recovery in either direction', () => {
    for (const direction of [1, -1]) {
      const start = direction === 1 ? 5 : 8;
      const review = skillReview('vaelric', 'skill', { r: 1, c: start }, [1, 2].map((n, i) =>
        ({ id: i + 2, pos: { r: 1, c: start + direction * n } })));
      const during = review.samples.find(s => Math.abs(s.t - .4) < 1e-7)!;
      expect(during.positions[1].c).toBeCloseTo(start + direction * 1, 7);
      expect(during.positions[1].flip).toBe(direction < 0);
      const contact = review.samples.filter(s => s.events.some(e => e.type === 'damage'));
      expect(contact.length).toBe(3);
      expect(contact.map(s => Number(s.t.toFixed(2)))).toEqual([.6, .65, .7]);
      expect(contact[0].t).toBeCloseTo(.6, 7);
      expect(contact[0].events.filter(e => e.type === 'damage').length).toBe(2);
      expect(contact.flatMap(s => s.events).filter(e => e.type === 'damage').length).toBe(6);
      expect(fxFor('hero-vaelric.png', 'skill', { on: 'impact', hit: 0 })).toEqual(['vn5-s1-mirror']);
      expect(fxFor('hero-vaelric.png', 'skill', { on: 'impact', hit: 1 })).toEqual([]);
      expect(fxFor('hero-vaelric.png', 'skill', { on: 'impact', hit: 2 })).toEqual([]);
      expect(contact[0].positions[1].c).toBe(start + direction * 3);
      expect(review.samples.find(s => Math.abs(s.t - 1) < 1e-7)!.positions[1].flip).toBe(direction < 0);
      expect(review.samples.find(s => Math.abs(s.t - 1.15) < 1e-7)!.positions[1].flip).toBe(direction > 0);
    }
  });
});

describe('Glassbind isolated skill review and generic presentation', () => {
  const targets = [
    { id: 2, pos: { r: 1, c: 9 } }, { id: 3, pos: { r: 1, c: 10 } },
    { id: 4, pos: { r: 2, c: 9 } }, { id: 5, pos: { r: 2, c: 10 } },
  ];

  it('no pre-existing Chill gives four hits and Chill applications, never a Root/Bind or periodic damage', () => {
    const review = skillReview('mirelle', 'skill2', { r: 1, c: 5 }, targets);
    const events = review.samples.flatMap(s => s.events);
    expect(events.filter(e => e.type === 'damage').length).toBe(4);
    expect(events.filter(e => e.type === 'buff' && e.buff === 'chill').length).toBe(4);
    expect(events.filter(e => e.type === 'buff' && e.buff === 'root')).toEqual([]);
    expect(events.filter(e => e.type === 'FIELD_STARTED')).toEqual([]);
    expect(events.filter(e => e.type === 'projectile')).toEqual([]);
  });

  it('only a successful Root on the pre-Chilled target selects Bind; source kit and original target data stay unchanged', () => {
    const snapshot = JSON.stringify(targets);
    const input = targets.map((t, i) => ({ ...t, statuses: i === 0 ? ['chill'] : [] }));
    const review = skillReview('mirelle', 'skill2', { r: 1, c: 5 }, input);
    const roots = review.samples.flatMap(s => s.events).filter(e => e.type === 'buff' && e.buff === 'root');
    expect(roots.length).toBe(1);
    if (roots[0].type === 'buff') expect(review.ids.get(roots[0].dst)).toBe(2);
    expect(appliedStatusFx('hero-mirelle.png', 'root')).toBe('mf5-s2-cuff');
    expect(appliedStatusFx('hero-mirelle.png', 'chill')).toBeUndefined();
    expect(appliedStatusFx('hero-kael.png', 'root')).toBeUndefined();
    expect(JSON.stringify(targets)).toBe(snapshot);
    expect(review.samples.at(-1)!.statuses[2].map(b => b.id)).not.toContain('root');
    expect(fxFor('hero-mirelle.png', 'skill2', { on: 'event', event: 'CAST_START' })).toEqual(['mf5-s2-seal']);
    expect(fxFor('hero-mirelle.png', 'skill2', { on: 'event', event: 'VFX_SPAWN' })).toEqual(['mf5-s2-cage-back', 'mf5-s2-cage-front']);
    expect(fxFor('hero-mirelle.png', 'skill2', { on: 'impact' })).toEqual([]);
  });

  it('ground placement matches the oriented 2×2 cells at either facing and the bottom lane, independent of PNG size', () => {
    const d = FX['mf5-s2-cage-front'];
    expect(groundFxCell(d, { r: 1, c: 5 }, { r: 1, c: 9 })).toEqual({ r: 1.5, c: 9.5 });
    expect(groundFxCell(d, { r: 1, c: 8 }, { r: 2, c: 4 })).toEqual({ r: 1.5, c: 3.5 });
    expect(groundFxCell({ ...d, w: 999, h: 999 }, { r: 1, c: 5 }, { r: 1, c: 9 })).toEqual({ r: 1.5, c: 9.5 });
    expect(groundFxCell(FX['mf5-s2-cuff'], { r: 1, c: 5 }, { r: 2, c: 9 })).toEqual({ r: 2, c: 9 });
  });

  it('Winterglass Field has exactly six light pulses on occupants, with no launch burst or damaging shatter', () => {
    const review = skillReview('mirelle', 'ult', { r: 1, c: 5 }, targets);
    const start = review.samples.find(s => s.events.some(e => e.type === 'FIELD_STARTED'))!;
    expect(start).toBeDefined();
    expect(review.samples.filter(s => s.t < start.t + 0.9).flatMap(s => s.events).some(e => e.type === 'damage')).toBeFalse();
    const hits = review.samples.filter(s => s.events.some(e => e.type === 'damage'));
    expect(hits.length).toBe(6);
    expect(hits.flatMap(s => s.events).filter(e => e.type === 'damage').length).toBe(24);
    const events = review.samples.flatMap(s => s.events);
    const ends = events.filter(e => e.type === 'FIELD_ENDED');
    expect(ends.length).toBe(1);
    if (ends[0].type === 'FIELD_ENDED') expect(ends[0].reason).toBe('EXPIRED');
    expect(events.filter(e => e.type === 'buff' && e.buff === 'root')).toEqual([]);
    expect(events.filter(e => e.type === 'buff' && e.buff === 'frost_fatigue').length).toBe(24);
  });

  it('final Sync actual events use the 50ms combat step: projectile arrival, one S2 hit and independent field expiry', () => {
    const s1 = skillReview('mirelle', 'skill', { r: 1, c: 5 }, targets.slice(0, 1));
    const launch = s1.samples.find(s => s.events.some(e => e.type === 'projectile'))!;
    const contact = s1.samples.find(s => s.events.some(e => e.type === 'damage'))!;
    expect(launch.t).toBeCloseTo(0.5, 8);
    expect(contact.t).toBeCloseTo(0.85, 8); // distance4:0.34s flight, arrival rounded by combat step
    expect(launch.events.some(e => e.type === 'damage' || e.type === 'buff')).toBeFalse();
    const s2 = skillReview('mirelle', 'skill2', { r: 1, c: 5 }, targets);
    const hits = s2.samples.filter(s => s.events.some(e => e.type === 'damage'));
    expect(hits.length).toBe(1);
    expect(hits[0].t).toBeCloseTo(1, 8);
    const ult = skillReview('mirelle', 'ult', { r: 1, c: 5 }, targets);
    expect(ult.samples.find(s => s.events.some(e => e.type === 'FIELD_STARTED'))!.t).toBeCloseTo(1.2, 8);
    expect(ult.samples.find(s => s.events.some(e => e.type === 'FIELD_ENDED'))!.t).toBeCloseTo(7.2, 8);
    expect(ult.samples.find(s => s.events.some(e => e.type === 'animEvent' && e.event === 'ANIMATION_END'))!.t).toBeCloseTo(1.8, 8);
    expect(ult.samples.filter(s => s.events.some(e => e.type === 'damage')).map(s => Number(s.t.toFixed(2))))
      .toEqual([2.2, 3.2, 4.2, 5.2, 6.2, 7.2]);
  });
});

describe('Verdant Snare actual-engine projectile review', () => {
  const targets = [
    { id: 2, pos: { r: 1, c: 9 } }, { id: 3, pos: { r: 1, c: 10 } },
    { id: 4, pos: { r: 2, c: 9 } }, { id: 5, pos: { r: 2, c: 10 } },
  ];
  it('has one arrow, then four damage/Root results at arrival; no periodic damage or field', () => {
    const r = skillReview('sylvara', 'skill2', { r: 1, c: 5 }, targets);
    const launch = r.samples.find(s => s.events.some(e => e.type === 'projectile'))!;
    const contact = r.samples.find(s => s.events.some(e => e.type === 'damage'))!;
    const events = r.samples.flatMap(s => s.events);
    expect(launch.t).toBeCloseTo(0.35, 8);
    expect(contact.t).toBeCloseTo(0.7, 8);
    expect(launch.events.some(e => e.type === 'damage' || e.type === 'buff')).toBeFalse();
    expect(events.filter(e => e.type === 'projectile').length).toBe(1);
    expect(events.filter(e => e.type === 'damage').length).toBe(4);
    expect(events.filter(e => e.type === 'buff' && e.buff === 'root').length).toBe(4);
    expect(events.filter(e => e.type === 'FIELD_STARTED').length).toBe(0);
    expect(Object.values(contact.statuses).flat().filter(b => b.id === 'root').every(b => b.sourceId === 1)).toBeTrue();
    expect(Object.values(r.samples.at(-1)!.statuses).flat().some(b => b.id === 'root')).toBeFalse();
  });

  it('does not invent a Root on the Unstoppable target; the remaining occupants still get Root', () => {
    const r = skillReview('sylvara', 'skill2', { r: 1, c: 5 }, targets.map((t, i) => ({ ...t, statuses: i === 0 ? ['gate_stance'] : [] })));
    const roots = r.samples.flatMap(s => s.events).filter(e => e.type === 'buff' && e.buff === 'root');
    expect(roots.length).toBe(3);
    expect(roots.every(e => e.type === 'buff' && r.ids.get(e.dst) !== 2)).toBeTrue();
  });
});


describe('Emerald Skyfall actual-engine continuous-rain review', () => {
  it('launches one visual arrow, activates after ascent, and resolves twelve quick occupant pulses with no launch/end damage', () => {
    const targets = [1, 2].flatMap(r => [9, 8, 10].map(c => ({ id: r * 10 + c, pos: { r, c } })));
    const review = skillReview('sylvara', 'ult', { r: 1, c: 5 }, targets);
    const events = review.samples.flatMap(s => s.events);
    const release = review.samples.find(s => s.events.some(e => e.type === 'animEvent' && e.event === 'PROJECTILE_SPAWN'))!;
    const start = review.samples.find(s => s.events.some(e => e.type === 'FIELD_STARTED'))!;
    expect(release.t).toBeCloseTo(0.7, 8);
    expect(start.t).toBeCloseTo(1.2, 8);
    expect(events.filter(e => e.type === 'animEvent' && e.event === 'PROJECTILE_SPAWN').length).toBe(1);
    expect(events.filter(e => e.type === 'projectile')).toEqual([]); // ascent is visual, never a damaging homing arrow
    expect(review.samples.filter(s => s.t < 1.44).flatMap(s => s.events).some(e => e.type === 'damage')).toBeFalse();
    const pulses = review.samples.filter(s => s.events.some(e => e.type === 'FIELD_PULSED'));
    expect(pulses.map(s => Number(s.t.toFixed(2)))).toEqual(Array.from({ length: 12 }, (_, k) => Number((1.45 + 0.25 * k).toFixed(2))));
    expect(pulses.flatMap(s => s.events).filter(e => e.type === 'damage').length).toBe(72);
    expect(events.filter(e => e.type === 'FIELD_PULSED').map(e => e.type === 'FIELD_PULSED' ? e.index : -1)).toEqual([...Array(12).keys()]);
    expect(events.filter(e => e.type === 'buff')).toEqual([]);
    expect(review.samples.find(s => s.events.some(e => e.type === 'FIELD_ENDED'))!.t).toBeCloseTo(4.2, 8);
  });
});

describe('targeted support skill review', () => {
  it('casts on a real injured ally once and shows no enemy damage/projectile', () => {
    const review = skillReview('elira', 'skill', { r: 1, c: 5 }, [{ id: 2, pos: { r: 1, c: 9 } }, { id: 3, pos: { r: 1, c: 10 } }]);
    const heal = review.samples.filter(s => s.events.some(e => e.type === 'heal'));
    expect(heal.length).toBe(1); expect(heal[0].t).toBeCloseTo(0.5, 6);
    const events = review.samples.flatMap(s => s.events);
    const effect = events.find(e => e.type === 'heal')!;
    if (effect.type === 'heal') { expect(review.ids.get(effect.dst)).toBe(2); expect(effect.amount).toBeGreaterThan(0); }
    expect(events.some(e => e.type === 'damage' || e.type === 'projectile')).toBeFalse();
    const impact = events.find(e => e.type === 'impact');
    if (impact?.type !== 'impact') throw new Error('Missing heal impact');
    expect(impact.hits!.map(id => review.ids.get(id))).toEqual([2]);
  });
});

describe('Sanctuary Veil support-only impact and shield lifetime', () => {
  it('grants one shield to the actual selected ally at F7 and reports its expiry independently of the flare', () => {
    const review = skillReview('elira', 'skill2', { r: 1, c: 5 }, [{ id: 2, pos: { r: 1, c: 8 } }, { id: 3, pos: { r: 1, c: 9 } }]);
    const events = review.samples.flatMap(s => s.events);
    const grants = review.samples.filter(s => s.events.some(e => e.type === 'shield'));
    expect(grants.length).toBe(1); expect(grants[0].t).toBeCloseTo(0.5, 6);
    const shield = events.find(e => e.type === 'shield')!;
    if (shield.type !== 'shield') throw new Error('Missing shield');
    expect(review.ids.get(shield.dst)).toBe(2);
    expect(shield.amount).toBeGreaterThan(0);
    const impacts = events.filter(e => e.type === 'impact');
    expect(impacts.length).toBe(1);
    if (impacts[0].type === 'impact') expect(impacts[0].hits!.map(id => review.ids.get(id))).toEqual([2]);
    expect(events.some(e => e.type === 'damage' || e.type === 'heal' || e.type === 'projectile')).toBeFalse();
    expect(review.samples.find(s => s.t >= 2)!.vitals[2].shieldPct).toBeGreaterThan(0);
    expect(review.samples.at(-1)!.vitals[2].shieldPct).toBe(0);
    expect(review.samples.at(-1)!.vitals[3].shieldPct).toBe(0);
  });
});

describe('Hearthlight Sanctuary isolated engine review', () => {
  it('creates one six-second protective field at F7, no opening/tick/end damage or healing, centred on the lowest-HP ally on either side', () => {
    for (const side of ['ally','enemy'] as const) {
      const r = skillReview('elira','ult',{r:1,c:side==='ally'?3:12},[{id:2,pos:{r:0,c:side==='ally'?1:14}},{id:3,pos:{r:2,c:side==='ally'?4:11}}],'forest_slime',side);
      const events=r.samples.flatMap(s=>s.events);
      const starts=r.samples.filter(s=>s.events.some(e=>e.type==='FIELD_STARTED'));
      expect(starts.length).toBe(1);expect(starts[0].t).toBeCloseTo(.5,6);
      const start=events.find(e=>e.type==='FIELD_STARTED');if(start?.type!=='FIELD_STARTED')throw new Error('Missing field');
      expect(start.at).toEqual({r:0,c:side==='ally'?1:14});
      const ends=r.samples.filter(s=>s.events.some(e=>e.type==='FIELD_ENDED'));
      expect(ends.length).toBe(1);expect(ends[0].t).toBeCloseTo(6.5,6);
      expect(events.some(e=>e.type==='damage'||e.type==='heal'||e.type==='shield'||e.type==='projectile')).toBeFalse();
    }
  });
});


describe('Hollow Requiem actual-engine sync', () => {
  it('has three exact contacts and third-only Curse, with one shared area effect over all of them', () => {
    const targets = [0,1,2].flatMap(r => [6,7].map(c => ({ id: 2 + r*2 + c-6, pos: { r,c } })));
    const review = skillReview('vaelric', 'skill2', { r:1,c:5 }, targets);
    const contacts = review.samples.filter(s => s.events.some(e => e.type === 'damage'));
    expect(contacts.map(s => Number(s.t.toFixed(2)))).toEqual([.4,.65,.9]);
    expect(contacts.map(s => s.events.filter(e => e.type === 'damage').length)).toEqual([6,6,6]);
    expect(contacts.slice(0,2).some(s => s.events.some(e => e.type === 'buff'))).toBeFalse();
    expect(contacts[2].events.filter(e => e.type === 'buff' && e.buff === 'curse_mark').length).toBe(6);
    expect(review.samples.every(s => s.positions[1].c === 5 && s.positions[1].r === 1)).toBeTrue();
    // one piece of glass for all three: the strip starts on the first hit and breaks 0.5 s in, on the third
    expect(fxFor('hero-vaelric.png','skill2',{on:'impact',hit:0})).toEqual(['vn7-s2-requiem-back','vn7-s2-requiem-front']);
    for (const hit of [1,2]) expect(fxFor('hero-vaelric.png','skill2',{on:'impact',hit})).toEqual([]);
    for (const name of ['vn7-s2-requiem-back','vn7-s2-requiem-front']) {
      expect(FX[name].frames*FX[name].frameMs).toBeGreaterThan(1100);
      expect(FX[name].at).toBe('self'); expect(FX[name].attach).toBeFalse();
      expect(FX[name].perHit).toBeUndefined();
      expect(FX[name].groundArea).toBe('FRONT_RECT_2X3');
    }
  });

  it('centres the shared layer on the locked forward rectangle, regardless of target/occupant movement', () => {
    const d = FX['vn7-s2-requiem-front'];
    expect(groundFxCell(d, {r:1,c:5}, {r:0,c:4}, false)).toEqual({r:1,c:6.5});
    expect(groundFxCell(d, {r:1,c:8}, {r:2,c:9}, true)).toEqual({r:1,c:6.5});
    // Edge rectangles clip at the board, never shift toward a recipient or back onto the caster.
    expect(groundFxCell(d, {r:0,c:14}, {r:2,c:15}, false)).toEqual({r:0,c:15.5});
    expect(groundFxCell({...d,w:900,h:1}, {r:2,c:1}, {r:0,c:0}, true)).toEqual({r:2,c:-.5});
  });
});


describe('Han status duration in actual-engine review', () => {
  for (const [slot, status] of [['skill2', 'iron_body'], ['ult', 'unshakable_mountain']] as const) {
    it(`${slot} includes the entire six-second buff and its expiry without inventing damage`, () => {
      const review = skillReview('han', slot, {r: 1, c: 5}, [{id: 2, pos: {r: 1, c: 8}}]);
      expect(review.samples.some(s => s.t > 5.9 && s.statuses[1].some(b => b.id === status))).toBeTrue();
      expect(review.samples.at(-1)!.statuses[1].some(b => b.id === status)).toBeFalse();
      expect(review.samples.flatMap(s => s.events).filter(e => e.type === 'damage')).toEqual([]);
    });
  }
});

describe('Draeven status-owned visuals', () => {
  it('keeps the preview running until Blood Debt and the Dominion aura expire', () => {
    for (const slot of ['skill', 'ult'] as const) {
      const { samples } = skillReview('draeven', slot, {r: 1, c: 5}, [{id: 2, pos: {r: 1, c: 6}}]);
      const active = samples.find(s => s.t > 5.5)!.statuses[1].map(b => b.id);
      expect(active).toContain('blood_debt');
      if (slot === 'ult') expect(active).toContain('sovereign_dominion');
      expect(samples.at(-1)!.statuses[1].filter(b => active.includes(b.id))).toEqual([]);
    }
  });
});

describe('Training fixtures', () => {
  const caster = { r: 1, c: 5 },
    targets = [{ id: 2, pos: { r: 1, c: 6 } }];
  for (const kind of KINDS)
    it('triggers ' + kind + ' through combat with a single dummy', () => {
      const slot = trialSlot('aren', kind)!;
      const run = skillReview(
        'aren',
        slot,
        caster,
        targets,
        undefined,
        undefined,
        { id: 1, kind, stars: 3, level: 0, stat: 'atk', rolls: 0, locked: false },
        true,
      );
      const effects = run.samples.flatMap((s) => s.events).filter((e) => e.type === 'artifact');
      expect(effects.map((e) => e.kind)).toEqual([kind]);
      expect(run.ids.has(effects[0].dst)).toBeTrue();
    });
  it('gives Lysa a fallen ally for her ultimate', () => {
    const run = skillReview('lysa', 'ult', caster, targets);
    expect(run.samples[0].vitals[2].hpPct).toBe(0);
    expect(run.samples.some((s) => s.events.some((e) => e.type === 'revive'))).toBeTrue();
    expect(run.samples.at(-1)!.vitals[2].hpPct).toBeGreaterThan(0);
  });
});
