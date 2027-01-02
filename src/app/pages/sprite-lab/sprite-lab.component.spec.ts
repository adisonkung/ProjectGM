import { GameAccessService } from '../../core/services/game-access.service';
import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { SpriteLabComponent } from './sprite-lab.component';
import { animTiming, SHEETS } from '../../core/data/sprites';

describe('Sprite lab single-target projectile review', () => {
  let fixture: ComponentFixture<SpriteLabComponent>;
  let lab: SpriteLabComponent;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({ hero: 'mirelle', render: 'dom', distance:'1' }) } } },
    ] });
    fixture = TestBed.createComponent(SpriteLabComponent);
    lab = fixture.componentInstance;
    // No board render: test the preview scheduling independently of WebGL / wall-clock animation.
  });
  afterEach(() => fixture.destroy());

  it('shows a projectile at release, hurts only the primary at arrival, and clears stale effects on reset', fakeAsync(() => {
    lab.play('skill');
    const releaseMs = Math.ceil(animTiming('hero-mirelle.png', 'skill').hit / .05) * 50;
    tick(releaseMs + 1);
    expect(lab.projectiles().length).toBe(1);
    expect(lab.floats().length).toBe(0);
    tick(200);
    expect(lab.floats().filter(f=>f.kind==='dmg').length).toBe(1);
    expect(lab.floats().some(f=>f.kind==='buff')).toBeTrue();
    expect(lab.anims()[2]!.anim).toBe('hurt');
    expect(lab.anims()[3]?.anim).not.toBe('hurt');
    expect(lab.fx().map(f => f.name)).toEqual(['mf4-s1-bloom']);
    lab.reset();
    tick(2000);
    expect(lab.projectiles()).toEqual([]);
    expect(lab.fx()).toEqual([]);
    expect(lab.floats()).toEqual([]);
  }));

  it('cancels pending arrival when switching actions and excludes base fallbacks from produced-skill buttons', fakeAsync(() => {
    expect(lab.actions().map(a => a.id)).toContain('skill');
    expect(lab.actions().map(a => a.id)).toContain('skill2');
    expect(lab.actions().map(a => a.id)).toContain('ult');
    lab.speed.set(0.5);
    lab.faceLeft.set(true);
    lab.play('skill');
    tick(Math.ceil(animTiming('hero-mirelle.png', 'skill').hit / .05) * 100 + 1);
    expect(lab.projectiles()[0].from.x).toBeGreaterThan(lab.projectiles()[0].to.x);
    lab.play('idle');
    tick(3000);
    expect(lab.fx()).toEqual([]);
    expect(lab.floats()).toEqual([]);
  }));
});

describe('Sprite lab release feel of a projectile Ultimate', () => {
  it('plays each clip feel of Nightfall Execution once: charge zoom, release shake, impact', fakeAsync(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({ hero: 'sylas', render: 'dom', distance: '4' }) } } },
    ] });
    const fixture = TestBed.createComponent(SpriteLabComponent);
    const lab = fixture.componentInstance;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const feel = spyOn<any>(lab, 'feel').and.callThrough();
    lab.play('ult');
    tick(4000);
    const ult = SHEETS['hero-sylas.png'].anims.ult!;
    expect(feel.calls.allArgs().map(a => a[0]).filter(f => !!f)).toEqual([ult.eventFeel!.CHARGE_PEAK, ult.eventFeel!.PROJECTILE_SPAWN, ult.impact]);
    lab.reset();
    fixture.destroy();
  }));
});

describe('Sprite lab projectile area and status-owned Root review', () => {
  let fixture: ComponentFixture<SpriteLabComponent>;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({
        hero: 'sylvara', render: 'dom', combat: '1', formation: 'square', distance: '4', enemy: 'forest_slime',
      }) } } },
    ] });
    fixture = TestBed.createComponent(SpriteLabComponent);
  });
  afterEach(() => fixture.destroy());

  it('shows one actual arrow, one area impact, four Root growth/loops, then no visuals after expiry', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('skill2');
    tick(351);
    expect(lab.projectiles().length).toBe(1);
    expect(lab.log().filter(l => l.text === 'PROJECTILE_SPAWN').length).toBe(1);
    // only the caster's own S2 aura / release burst so far (no impact before the arrow lands)
    expect(lab.fx().map(f => f.name)).toEqual(['sy2-s2-aura', 'sy2-s2-release']);
    expect(lab.floats()).toEqual([]);
    tick(360);
    expect(lab.fx().filter(f => f.name === 'sy3-s2-whip').length).toBe(1);
    expect(lab.fx().filter(f => f.name === 'sy3-s2-vine-in').length).toBe(4);
    expect(lab.fx().filter(f => f.name === 'sy3-s2-vine-loop' && f.managed && f.loop).length).toBe(4);
    tick(1350);
    // both depth layers of every knot stay for the rest of the root
    expect(lab.fx().map(f => f.name)).toEqual(Array(4).fill(['sy3-s2-vine-loop-back', 'sy3-s2-vine-loop']).flat());
    tick(700);
    expect(new Set(lab.fx().map(f => f.name))).toEqual(new Set(['sy3-s2-vine-out-back', 'sy3-s2-vine-out']));
    tick(1100);
    expect(lab.fx()).toEqual([]);
    lab.reset();
    tick(5000);
    expect(lab.fx()).toEqual([]);
    expect(lab.projectiles()).toEqual([]);
  }));

  it('Ult shows one ascent, one continuous rain shower and rotating cell impacts, then cleans the field and residue', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('ult');
    tick(701);
    expect(lab.fx().filter(f => f.name === 'sw6-ult-loose').length).toBe(1);
    expect(lab.log().filter(l => l.text === 'PROJECTILE_SPAWN').length).toBe(1);
    expect(lab.projectiles()).toEqual([]);
    tick(500);
    expect(lab.fx().some(f => f.name === 'sw6-ult-meadow' && f.managed && f.loop)).toBeTrue();
    expect(lab.fx().filter(f => f.name === 'sw6-ult-skyfall' && f.loop).length).toBe(1);
    expect(lab.floats()).toEqual([]);
    for (let i = 0; i < 5; i++) {
      tick(500);
      expect(lab.fx().filter(f => f.name === 'sw6-ult-skyfall').length).toBe(1);
    }
    tick(600);
    expect(lab.log().filter(l => l.text.startsWith('FIELD_PULSED')).length).toBe(12);
    expect(lab.fx().some(f => f.name === 'sw6-ult-skyfall')).toBeFalse();
    expect(lab.fx().some(f => f.name === 'sw6-ult-meadow')).toBeFalse();
    tick(1000);
    expect(lab.fx()).toEqual([]);
    lab.reset(); tick(8000);
    expect(lab.fx()).toEqual([]);
  }));

  it('switching to Idle during ascent or falling rain cancels the entire replay without late waves', fakeAsync(() => {
    const lab = fixture.componentInstance;
    for (const t of [800, 1900]) {
      lab.play('ult'); tick(t);
      expect(lab.fx().length).toBeGreaterThan(0);
      lab.play('idle'); tick(8000);
      expect(lab.fx()).toEqual([]);
      expect(lab.projectiles()).toEqual([]);
      expect(lab.floats()).toEqual([]);
    }
  }));

  it('clears an in-flight area projectile and all pending status samples when switching to Idle', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('skill2'); tick(400);
    expect(lab.projectiles().length).toBe(1);
    lab.play('idle'); tick(5000);
    expect(lab.fx()).toEqual([]);
    expect(lab.projectiles()).toEqual([]);
    expect(lab.floats()).toEqual([]);
  }));
});

describe('Sprite lab engine-backed area/status review', () => {
  let fixture: ComponentFixture<SpriteLabComponent>;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({
        hero: 'mirelle', render: 'dom', combat: '1', formation: 'square', status: 'chill', distance: '4', enemy: 'forest_slime',
      }) } } },
    ] });
    fixture = TestBed.createComponent(SpriteLabComponent);
  });
  afterEach(() => fixture.destroy());

  it('uses one area FX, four actual damage results and only the pre-Chilled target gets Bind; reset removes pending replay', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('skill2');
    tick(animTiming('hero-mirelle.png', 'skill2').hit * 1000 + 60);
    const area = lab.fx().filter(f => f.name.startsWith('mf5-s2-cage'));
    expect(area.map(f => f.name)).toEqual(['mf5-s2-cage-back', 'mf5-s2-cage-front']);
    for (const f of area) expect([f.r, f.c]).toEqual([1.5, 9.5]);
    expect(lab.floats().filter(f => f.kind === 'dmg').length).toBe(4);
    const binds = lab.fx().filter(f => f.name === 'mf5-s2-cuff');
    expect(binds.length).toBe(1);
    expect(binds[0].follow).toBe(2);
    expect(lab.units().find(u => u.id === 2)!.statuses!.map(b => b.id)).toContain('root');
    expect(lab.units().find(u => u.id === 3)!.statuses!.map(b => b.id)).not.toContain('root');
    lab.reset();
    tick(6000);
    expect(lab.fx()).toEqual([]);
    expect(lab.floats()).toEqual([]);
  }));

  it('Ultimate field outlives the cast, then stops its loop and shows only a visual shatter at expiry', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('ult');
    tick(2100);
    expect(lab.fx().some(f => f.name === 'mf8-ult-hold-front' && f.loop && f.managed)).toBeTrue();
    expect(lab.floats().some(f => f.kind === 'dmg')).toBeFalse(); // first pulse is later than cast activation
    tick(2400);
    expect(lab.fx().some(f => f.name === 'mf8-ult-hold-front')).toBeTrue();
    tick(3000);
    expect(lab.fx().some(f => f.name === 'mf8-ult-hold-front')).toBeFalse();
    expect(lab.fx().some(f => f.name === 'mf8-ult-shatter-front')).toBeTrue();
    tick(2000);
    expect(lab.fx()).toEqual([]);
    lab.reset();
  }));
});

describe('Sprite lab committed phantom Ultimate review', () => {
  let fixture: ComponentFixture<SpriteLabComponent>;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({ hero: 'vaelric', render: 'dom' }) } } },
    ] });
    fixture = TestBed.createComponent(SpriteLabComponent);
  });
  afterEach(() => fixture.destroy());
  it('prepares exact delayed visual cues, damages once, finishes recovery and clears every layer', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('ult');
    expect(lab.fx().length).toBe(27);
    tick(3901); expect(lab.floats()).toEqual([]);
    expect(lab.log().some(l => l.text.includes('no VFX'))).toBeFalse();
    tick(50); expect(lab.log().filter(l => l.text === 'DAMAGE').length).toBe(1);
    tick(450); expect(lab.fx().every(f=>!!f.track)).toBeTrue();
    // Character end must not truncate a renderer whose visual clock is still completing the fade.
    lab.onFxFinished(lab.fx().map(f=>f.id)); expect(lab.fx()).toEqual([]);
    expect(lab.log().filter(l => l.text === 'ANIMATION_END').length).toBe(1);
    lab.reset(); tick(10000); expect(lab.fx()).toEqual([]);
  }));
  it('switching actions cancels pending phantoms, impact and damage without leaving a hidden actor', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('ult'); tick(1800); lab.play('idle'); tick(10000);
    expect(lab.fx()).toEqual([]); expect(lab.floats()).toEqual([]);
    expect(lab.anims()[1]!.anim).toBe('idle');
  }));
});


describe('Sprite lab hero guard status badges', () => {
  let fixture: ComponentFixture<SpriteLabComponent>;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({ hero: 'garrick', render: 'dom', combat: '1' }) } } },
    ] });
    fixture = TestBed.createComponent(SpriteLabComponent);
  });
  afterEach(() => fixture.destroy());

  it('includes self-applied S1 and Ultimate guards in the visible caster snapshot', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('skill');
    tick(animTiming('hero-garrick.png', 'skill').hit * 1000 + 100);
    const first = lab.units().find(u => u.id === 1)!.statuses!.map(s => s.id);
    expect(first).toContain('taunt_guard');
    expect(first).toContain('brace_counter');
    lab.play('ult');
    tick(animTiming('hero-garrick.png', 'ult').hit * 1000 + 100);
    const ultimate = lab.units().find(u => u.id === 1)!.statuses!.map(s => s.id);
    expect(ultimate).toContain('gate_ward');
    expect(ultimate).toContain('gate_stance');
    lab.play('idle');
  }));
});

describe('Sprite lab Black Saint support effects', () => {
  let fixture: ComponentFixture<SpriteLabComponent>;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({
        hero: 'lucien', render: 'dom', distance: '3',
      }) } } },
    ] });
    fixture = TestBed.createComponent(SpriteLabComponent);
  });
  afterEach(() => fixture.destroy());

  it('stretches the link from the protected ally back to Lucien on either side', fakeAsync(() => {
    const lab = fixture.componentInstance;
    for (const left of [false, true]) {
      lab.faceLeft.set(left);
      lab.play('skill2');
      tick(430);
      const link = lab.fx().find(f => f.name === 'lu7-s2-thread')!;
      expect(lab.units()[1].side).toBe('ally');
      expect(link.c).toBe(lab.units()[1].c);
      expect(link.flip).toBeFalse();
      expect(link.stretch).toBeCloseTo(3 / 4);                 // drawn for a four-cell span
      expect(Math.abs(link.angle)).toBe(left ? 0 : 180);
      lab.reset();
    }
    tick(6000);
    expect(lab.fx()).toEqual([]);
  }));

  it('delays each ally release by distance and keeps the far copy alive through arrival', fakeAsync(() => {
    const lab = fixture.componentInstance;
    lab.play('ult');
    tick(2450);
    const releases = () => lab.fx().filter(f => f.name === 'lu7-ult-feather');
    expect(releases().map(f => f.follow)).toEqual([2, 3]);
    expect(releases()[0].delayMs).toBeCloseTo((3 - .54) * 1000 / 5.86);
    expect(releases()[1].delayMs).toBeCloseTo((4 - .54) * 1000 / 5.86);
    tick(1600);
    expect(releases().map(f => f.follow)).toEqual([3]);
    tick(200);
    expect(lab.fx()).toEqual([]);
    lab.reset();
    tick(7000);
  }));
});

describe('Fei split-release lab review', () => {
  it('uses the actual engine to preview five simultaneous arrows from one charged bow tip', fakeAsync(() => {
    TestBed.configureTestingModule({ imports: [SpriteLabComponent], providers: [{ provide: GameAccessService, useValue: { isGm: () => true } },
      { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({ hero: 'fei', render: 'dom', distance: '5' }) } } },
    ] });
    const fixture = TestBed.createComponent(SpriteLabComponent), lab = fixture.componentInstance;
    lab.play('ult'); tick(1500);
    expect(lab.projectiles().length).toBe(0);
    tick(200);
    const bolts = lab.projectiles();
    expect(bolts.length).toBe(5);
    expect(new Set(bolts.map(p => JSON.stringify(p.from))).size).toBe(1);
    lab.reset(); tick(8000); expect(lab.projectiles()).toEqual([]);
    fixture.destroy();
  }));
});

describe('Han default self-buff preview', () => {
  it('shows the actual Iron Body orbit until expiry, with no fake damage on training targets', fakeAsync(() => {
    TestBed.configureTestingModule({imports: [SpriteLabComponent], providers: [
      {provide: ActivatedRoute, useValue: {snapshot: {queryParamMap: convertToParamMap({hero: 'han', render: 'dom'})}}},
    ]});
    const fixture = TestBed.createComponent(SpriteLabComponent), lab = fixture.componentInstance;
    lab.play('skill2'); tick(1000);
    expect(lab.fx().some(f => f.name === 'hn-s2-aura' && f.loop)).toBeTrue();
    expect(lab.floats().some(f => f.kind === 'dmg')).toBeFalse();
    tick(6000);
    expect(lab.fx().some(f => f.name === 'hn-s2-aura')).toBeFalse();
    lab.reset(); tick(8000); fixture.destroy();
  }));
});

describe('Player training controls', () => {
  function open(hero: string) {
    TestBed.configureTestingModule({
      imports: [SpriteLabComponent],
      providers: [
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { queryParamMap: convertToParamMap({ hero, render: 'dom' }) } },
        },
      ],
    });
    return TestBed.createComponent(SpriteLabComponent);
  }
  it('plays all five Aren strikes, then cancels a queued loop when unchecked', fakeAsync(() => {
    const f = open('aren'),
      lab = f.componentInstance;
    lab.loop.set(true);
    lab.play('ult');
    tick(4000);
    lab.loop.set(false);
    expect(lab.log().filter((e) => e.text.startsWith('CLIP ')).length).toBe(5);
    expect(lab.result().hits).toBe(5);
    const animations = lab.anims();
    tick(3000);
    expect(lab.anims()).toBe(animations);
    f.destroy();
  }));
  it('shows the normal ranged projectile before damage, and isolates preloaded hits to the trial', fakeAsync(() => {
    const f = open('mirelle'),
      lab = f.componentInstance;
    lab.kind.set('thunder_eye');
    lab.play('attack');
    for (let i = 0; i < 30 && !lab.projectiles().length; i++) tick(50);
    expect(lab.projectiles().length).toBe(1);
    expect(lab.result().hits).toBe(0);
    tick(600);
    expect(lab.result().hits).toBe(1);
    expect(lab.activated()).toBeFalse();
    lab.testArtifact();
    tick(1400);
    expect(lab.activated()).toBeTrue();
    expect(lab.result().hits).toBe(2);
    lab.reset();
    tick(6000);
    expect(lab.activated()).toBeFalse();
    expect(lab.result().hits).toBe(0);
    f.destroy();
  }));

  it('Lysa: the light falls on the fallen ally, the guard crest on its receiver (like the battle page)', fakeAsync(() => {
    const f = open('lysa'),
      lab = f.componentInstance;
    const seen = (kind: 'skill2' | 'ult', name: string) => {
      lab.play(kind);
      let at: number | undefined;
      for (let i = 0; i < 60 && at == null; i++) {
        tick(50);
        at = lab.fx().find((x) => x.name === name)?.c;
      }
      lab.reset();
      tick(6000);
      return at;
    };
    const me = lab.units()[0].c;
    for (const [kind, name] of [['ult', 'ly4-ult-revive-front'], ['skill2', 'ly5-s2-rose-front']] as const) {
      expect(seen(kind, name)).withContext(name).toBeDefined();
    }
    expect(seen('ult', 'ly4-ult-revive-back')).not.toBe(me);
    f.destroy();
  }));
});
