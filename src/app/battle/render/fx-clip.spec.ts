import { FX, FX_SCALE, FxDef, PX_TO_CELL, fxAttached, fxGround } from '../../core/data/sprites';
import { fxDuration } from '../fx-sprite/fx-sprite.component';
import { projectileLife } from '../projectile/projectile.component';
import { easeIn, fxLength, fxPivot, fxPlacement, fxPoseAt, PROJECTILE_HOLD, projectilePlacement, projectilePoseAt } from './fx-clip';

/** the Pixi renderer's FX: one clock in, frame / alpha / place out — the same rules as the DOM FX sprite */
describe('Dark Mist footing', () => {
  it('grounds both strips on the same line through formation, looping and wraparound', () => {
    const groundLines: number[] = [];
    for (const name of ['fo-mist-form', 'fo-mist-loop']) {
      const def = FX[name];
      const box = fxPlacement(def, 78, 156, 117, false, 0);
      expect(def.ground?.length).toBe(def.frames);
      for (let i = 0; i < def.frames; i++) {
        const pivot = fxPivot(def, i);
        groundLines.push(box.y + box.height * (def.ground![i] / def.h - pivot[1]));
      }
      expect(fxPivot(def, 2)[1]).toBeGreaterThan(fxPivot(def, 4)[1]);
    }
    expect(Math.max(...groundLines) - Math.min(...groundLines)).toBeCloseTo(0, 6);
  });
});

describe('fxPoseAt / fxPlacement (one-clock skill FX)', () => {
  const base: FxDef = { file: 'x.png', frames: 6, w: 100, h: 50, frameMs: 50, at: 'self' };

  it('keeps Vaelric’s authored floor anchors stable through the reverse retreat, charge and impact',()=>{
    const anchors = { 'vn-ult-retreat': 181, 'vn-ult-charge': 174, 'vn-ult-orbit': 174,
      'vn-ult-vanish': 174, 'vn-ult-return-full': 174, 'vn-ult-impact': 208 };
    for (const [name, floor] of Object.entries(anchors)) {
      const d=FX[name];
      for(let frame=0;frame<d.frames;frame++) for(const scale of [.8,1,1.3]) {
        const p=fxPivot(d,frame),at=fxPlacement(d,80,160,240,false,0,undefined,scale);
        const top=at.y-p[1]*at.height;
        expect(top+floor/d.h*at.height).toBeCloseTo(240+80*(.5+d.dy!/100),7);
      }
    }
  });

  it('hands Draeven’s mist to Blood Debt seamlessly and keeps the Dominion aura on the same foot pivot', () => {
    const lead = FX['dr-s1-loop-lead'], debt = FX['dr-s1-loop'], orbit = FX['dr-ult-dominion'];
    expect(lead.file).toBe(debt.file);
    expect(fxLength(lead)).toBeCloseTo(.684, 6);
    expect(fxPoseAt(lead, .683).frame).toBe(debt.frames-1);
    expect(fxPoseAt(debt, .684001, true).frame).toBe(0);
    expect(fxPoseAt(orbit, .599, true).visible).toBeFalse();
    expect(fxPoseAt(orbit, .601, true).frame).toBe(0);
    expect(fxPoseAt(orbit, 1.399, true).frame).toBe(orbit.frames-1);
    expect(fxPoseAt(orbit, 1.401, true).frame).toBe(0);
    for (const [def, floor] of [[lead, 168], [debt, 168], [orbit, 223]] as const) {
      expect(def.layer).toBe('under');
      expect(fxPivot(def)[1]*def.h).toBeCloseTo(floor, 1);
      expect(def.dy).toBe(lead.dy);
    }
  });

  it('keeps Draeven’s counter peak, painted wave and ground burst on their original cues', () => {
    const counter = FX['dr-s1-eruption'], wave = FX['dr-s2-wave'], slam = FX['dr-ult-impact'];
    expect(fxPoseAt(counter, .161).frame).toBe(6);
    expect(fxLength(counter)).toBeCloseTo(.64, 6);
    expect(wave.event).toBe('VFX_SPAWN');
    expect(fxLength(wave)).toBeCloseTo(.575, 6);
    expect(fxPoseAt(wave, .374).frame).toBe(wave.frames-1);
    expect(fxPoseAt(wave, .475).alpha).toBeLessThan(1);
    expect(fxPoseAt(wave, .475).visible).toBeTrue();
    expect(fxPoseAt(slam, .699).frame).toBe(slam.frames-1);
    expect(fxPoseAt(slam, .750).alpha).toBeLessThan(1);
    expect(fxPoseAt(slam, .750).visible).toBeTrue();
    expect(fxLength(slam)).toBeCloseTo(.8, 6);
    expect(slam.dx).toBe(150);
    for (const def of [wave, slam]) {
      expect(def.onLane).toBeTrue();
      expect(def.attach).toBeFalse();
      expect(def.orient).toBe('flip');
    }
  });

  it('supports frame-specific floor registration for uneven source rows', () => {
    const d = FX['fo-mist-form'];
    expect(fxPivot(d, 2)[1]).toBe(291/d.h);
    expect(fxPivot(d, 4)[1]).toBe(248/d.h);
  });

  it('plays the strip at frameMs per frame, then is done', () => {
    expect(fxPoseAt(base, 0)).toEqual({ frame: 0, alpha: 1, visible: true, done: false });
    expect(fxPoseAt(base, 0.051).frame).toBe(1);
    expect(fxPoseAt(base, 0.299).frame).toBe(5);
    expect(fxPoseAt(base, 0.301).done).toBeTrue();
    expect(fxLength(base) * 1000).toBeCloseTo(300, 6);
  });

  it('delayMs hides it until it starts · `from` plays a segment of a longer strip', () => {
    const d = { ...base, delayMs: 100, from: 4, stripFrames: 12 };
    expect(fxPoseAt(d, 0.05).visible).toBeFalse();
    expect(fxPoseAt(d, 0.1).frame).toBe(4);
    expect(fxPoseAt(d, 0.1 + 0.29).frame).toBe(9);
  });

  it('repeat loops the strip; fadeOutMs holds the last frame and fades (ease-in)', () => {
    const d = { ...base, repeat: 2, fadeOutMs: 200 };
    expect(fxPoseAt(d, 0.31).frame).toBe(0);                                      // second loop
    const mid = fxPoseAt(d, 0.6 + 0.1);
    expect(mid.frame).toBe(5);
    expect(mid.alpha).toBeCloseTo(1 - easeIn(0.5), 6);
    expect(mid.alpha).toBeGreaterThan(0.5);                                       // ease-in: slow start
    expect(fxPoseAt(d, 0.81).done).toBeTrue();
    expect(fxLength(d) * 1000).toBeCloseTo(800, 6);
  });

  it('every FX in the game has the same length on both renderers', () => {
    for (const [name, d] of Object.entries(FX)) expect(fxLength(d) * 1000).withContext(name).toBeCloseTo(fxDuration(name), 6);
  });

  it('a runtime field loop keeps cycling after its nominal strip, with the same delay and frames', () => {
    const d = { ...base, delayMs: 100 };
    expect(fxPoseAt(d, 0.05, true).visible).toBeFalse();
    expect(fxPoseAt(d, 1.651, true).done).toBeFalse();
    expect(fxPoseAt(d, 1.651, true).frame).toBe(1);
    expect(fxPoseAt(d, 1.651).done).toBeTrue();
  });

  it('DOM field loop repeats indefinitely and cancels its animation when the field view is destroyed', async () => {
    const { TestBed } = await import('@angular/core/testing');
    const { FxSpriteComponent } = await import('../fx-sprite/fx-sprite.component');
    const fixture = TestBed.createComponent(FxSpriteComponent);
    fixture.componentRef.setInput('name', 'mf-ult-field');
    fixture.componentRef.setInput('loop', true);
    fixture.detectChanges();
    await fixture.whenStable();
    const el = (fixture.nativeElement as HTMLElement).querySelector('.fx')!;
    const animation = el.getAnimations()[0];
    expect(animation.effect!.getTiming().iterations).toBe(Infinity);
    fixture.destroy();
    expect(animation.playState).toBe('idle');
  });

  it('places the pivot on (50 % + dx·flip, 50 % + dy) of the cell, sized like the DOM box', () => {
    const d = { ...base, dx: 50, dy: -20, scale: 2, pivot: [0.1, 0.9] as [number, number] };
    const p = fxPlacement(d, 40, 100, 200, false, 0);
    expect(p.x).toBeCloseTo(100 + 20 + 20, 6);
    expect(p.y).toBeCloseTo(200 + 20 - 8, 6);
    expect(p.width).toBeCloseTo((100 * PX_TO_CELL * 2 * FX_SCALE) / 100 * 40, 6);
    expect(p.height).toBeCloseTo(p.width / 2, 6);
    const f = fxPlacement(d, 40, 100, 200, true, 90);
    expect(f.x).toBeCloseTo(100 + 20 - 20, 6);
    expect(f.rotation).toBeCloseTo(Math.PI / 2, 6);
    expect(fxPlacement({ ...d, fitCells: 3 }, 40, 0, 0, false, 0).width).toBe(120);
    expect(fxPlacement(d, 40, 0, 0, false, 0, [0, 0]).x).toBe(20);              // resolved anchor offset wins
  });

  it('keeps both Bai Long dragon layers continuous across the five phases of the cast', () => {
    let start = 0;
    for (const phase of ['charge', 'twirl', 'breath', 'dive', 'slam']) {
      for (const side of ['back', 'front']) {
        const name = `bl-ult4-${phase}-${side}`;
        expect(fxAttached(name)).withContext(name).toBeTrue();
        expect(fxGround(name)).withContext(name).toBeFalse();
        expect(FX[name].syncFrames).withContext(name).toBeTrue();
      }
      const back = FX[`bl-ult4-${phase}-back`], front = FX[`bl-ult4-${phase}-front`];
      expect(back.layer).toBe('under');
      expect(front.layer).not.toBe('under');
      expect(front.bakedBloom).toBeTrue();
      for (const d of [back, front]) {
        expect(d.anchor).toBe('feet');
        expect(d.on).toBe('cast');
        expect(d.orient).toBe('flip');
        expect(d.frameMs).toBeCloseTo(1000 / 60, 6);
        expect(d.frames).toBe(back.frames);
        expect(d.delayMs! / 1000).toBeCloseTo(start, 6);
        expect(fxPlacement(d, 80, 0, 0, false, 0).width).toBeCloseTo(d.w, 6);
        expect(fxPoseAt(d, start + .001).frame).toBe(0);
        expect(fxPoseAt(d, fxLength(d) - .001).frame).toBe(d.frames - 1);
      }
      start = fxLength(front);
    }
    expect(start).toBeCloseTo(3.55, 6);
  });

  it('keeps the crossing of the Kael X wave on the travelling hit in either direction', () => {
    const d = FX['kl-ult-xwave'];
    expect(d.onLane).toBeTrue();
    expect(d.orient).toBe('flip');
    expect(d.attach).toBeFalse();
    expect(fxLength(d)).toBeCloseTo(32 / 60, 6);
    for (const flip of [false, true]) {
      const box = fxPlacement(d, 80, 0, 0, flip, 0);
      for (let k = 1; k <= 5; k++) {
        const t = (k - .5) / 12;
        const pose = fxPoseAt(d, t);
        expect(pose.visible).toBeTrue();
        // Atlas x = foot + 40 px at launch, then 16 px per frame.
        const px = 160 + 16 * pose.frame - fxPivot(d)[0] * d.w;
        const offset = px * box.width / d.w * (box.flip ? -1 : 1);
        expect(Math.abs(offset - (flip ? -1 : 1) * k * 80)).toBeLessThanOrEqual(8.001);
      }
    }
  });

  it('loops the Kael sword glow twice over the hold, then clears both passes at the first slash trail', () => {
    const back = FX['kl-ult-charge'], front = FX['kl-ult-orbit'];
    expect(back.layer).toBe('under');
    expect(front.layer).not.toBe('under');
    for (const d of [back, front]) {
      expect(d.blend).toBe('add');
      expect(d.attach).toBeTrue();
      expect(d.orient).toBe('flip');
      expect(fxLength(d)).toBeCloseTo(.8 - .26 + FX['kl-ult-slash1'].delayMs! / 1000, 6);
      expect(fxPoseAt(d, .601).done).toBeTrue();
    }
    expect(fxPoseAt(front, .089).visible).toBeFalse();
    for (const t of [.091, .316]) expect(fxPoseAt(front, t).frame).toBe(0);
    for (const t of [.314, .539]) expect(fxPoseAt(front, t).frame).toBe(front.frames - 1);
    expect(fxPoseAt(front, .57).alpha).toBeGreaterThan(0);
    expect(fxPoseAt(front, .57).alpha).toBeLessThan(1);
    expect(fxPoseAt(back, .315).frame).toBeGreaterThan(fxPoseAt(back, .09).frame);
  });

  it('registers every Vaelric S2 visible floor at the actor feet, independent of facing and cell size', () => {
    for (const name of ['vn-s2-impact-1', 'vn-s2-impact-2', 'vn-s2-impact-3']) {
      const d = FX[name];
      for (const cell of [40, 72]) for (const left of [false, true]) {
        const p = fxPlacement(d, cell, 200, 100, left, 0);
        // Generated sweep registration uses row120. Actor feet: cell96% minus15 atlas px.
        const floor = p.y - d.pivot![1] * p.height + 120 * p.width / d.w;
        const feet = 100 + cell * .96 - 15 * cell * 1.65 / 132;
        expect(floor).toBeCloseTo(feet, 8);
      }
    }
  });
});

describe('fxPlacement matches the DOM FX box', () => {
  for (const [name, flip] of [['kl-ult-wave', false], ['kl-ult-wave', true], ['kl-ult-impact', true], ['kl-ult-charge', false], ['vn-s2-impact-1',false], ['vn-s2-impact-3',true]] as const) {
    it(`${name}${flip ? ' (flipped)' : ''}`, async () => {
      const { TestBed } = await import('@angular/core/testing');
      const { FxSpriteComponent } = await import('../fx-sprite/fx-sprite.component');
      const cell = 50;
      const wrap = document.createElement('div');
      wrap.style.cssText = `position:fixed;left:200px;top:100px;width:${cell}px;height:${cell}px;`;
      document.body.appendChild(wrap);
      const fixture = TestBed.createComponent(FxSpriteComponent);
      fixture.componentRef.setInput('name', name);
      fixture.componentRef.setInput('flip', flip);
      wrap.appendChild(fixture.nativeElement);
      fixture.detectChanges();
      const r = (fixture.nativeElement as HTMLElement).querySelector('.fx')!.getBoundingClientRect();
      const d = FX[name];
      const p = fxPlacement(d, cell, 200, 100, flip, 0);
      const piv = d.pivot ?? [0.5, 0.5];
      const left = flip ? p.x - (1 - piv[0]) * p.width : p.x - piv[0] * p.width;
      expect(r.left).toBeCloseTo(left, 0);
      expect(r.top).toBeCloseTo(p.y - piv[1] * p.height, 0);
      expect(r.width).toBeCloseTo(p.width, 0);
      expect(r.height).toBeCloseTo(p.height, 0);
      fixture.destroy();
      wrap.remove();
    });
  }
});

describe('projectilePoseAt / projectilePlacement (one-clock projectiles)', () => {
  const bolt: FxDef = { file: 'b.png', frames: 5, w: 40, h: 20, frameMs: 50, at: 'target', angle0: 0 };

  it('flight frames 0 … n−2 once over the flight, the impact frame on arrival, gone after the hold', () => {
    expect(projectilePoseAt(bolt, 0.4, 0)).toEqual({ k: 0, frame: 0, done: false });
    expect(projectilePoseAt(bolt, 0.4, 0.39).frame).toBe(3);
    expect(projectilePoseAt(bolt, 0.4, 0.2).k).toBeCloseTo(0.5, 6);
    expect(projectilePoseAt(bolt, 0.4, 0.41)).toEqual({ k: 1, frame: 4, done: false });
    expect(projectilePoseAt(bolt, 0.4, 0.4 + PROJECTILE_HOLD + 0.001).done).toBeTrue();
    expect((0.4 + PROJECTILE_HOLD) * 1000).toBeCloseTo(projectileLife(400), 6);
    expect(projectilePoseAt({ ...bolt, frames: 1 }, 0.4, 0.2).frame).toBe(0);
  });

  it('flies the line, centred at 50 % / 42 % of the cell, rotated to the flight (noRotate stays upright)', () => {
    const a = { x: 2, y: 3 }, b = { x: 2, y: 5 };
    const p = projectilePlacement(bolt, 40, a, b, 0.5);
    expect([p.x, p.y]).toEqual([2 * 40 + 20, 4 * 40 + 40 * 0.42]);
    expect(p.rotation).toBeCloseTo(Math.PI / 2, 6);
    expect(projectilePlacement({ ...bolt, noRotate: true }, 40, a, b, 0.5).rotation).toBe(0);
    expect(projectilePlacement({ ...bolt, angle0: 90 }, 40, a, b, 0.5).rotation).toBeCloseTo(0, 6);
  });

  it('is the same box as the DOM projectile', async () => {
    const { TestBed } = await import('@angular/core/testing');
    const { ProjectileComponent } = await import('../projectile/projectile.component');
    const name = Object.keys(FX).find(n => FX[n].angle0 != null)!;
    const cell = 50;
    const wrap = document.createElement('div');
    wrap.style.cssText = `position:fixed;left:0;top:0;width:${cell * 16}px;height:${cell * 8}px;--cell:${cell}px;`;
    document.body.appendChild(wrap);
    const fixture = TestBed.createComponent(ProjectileComponent);
    fixture.componentRef.setInput('name', name);
    fixture.componentRef.setInput('from', { x: 3, y: 2 });
    fixture.componentRef.setInput('to', { x: 3, y: 2 });
    fixture.componentRef.setInput('flight', 1000);
    wrap.appendChild(fixture.nativeElement);
    fixture.detectChanges();
    await fixture.whenStable();
    const r = (fixture.nativeElement as HTMLElement).querySelector('.p')!.getBoundingClientRect();
    const p = projectilePlacement(FX[name], cell, { x: 3, y: 2 }, { x: 3, y: 2 }, 1);
    // from = to → atan2(0, 0) = 0: rotation −angle0 on both sides; compare the centre
    expect(r.left + r.width / 2).toBeCloseTo(p.x, 0);
    expect(r.top + r.height / 2).toBeCloseTo(p.y, 0);
    fixture.destroy();
    wrap.remove();
  });
});

describe('FxDef.mirror (art drawn facing left)', () => {
  it('the Bai Long ult water crest follows the caster facing around a fixed impact point', async () => {
    const d = FX['bl3-impact'];
    expect(d.mirror).toBeTrue();
    for (const flip of [false, true]) {
      const p = fxPlacement(d, 50, 0, 0, flip, 0);
      expect(p.flip).toBe(!flip);                                                // facing right → drawn mirrored
      expect(p.x).toBeCloseTo(fxPlacement({ ...d, mirror: false }, 50, 0, 0, flip, 0).x, 6); // same spot (dx follows the caster)
    }
    const { TestBed } = await import('@angular/core/testing');
    const { FxSpriteComponent } = await import('../fx-sprite/fx-sprite.component');
    const fixture = TestBed.createComponent(FxSpriteComponent);
    fixture.componentRef.setInput('name', 'bl3-impact');
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.fx')!.style.transform).toContain('scaleX(-1)');
    fixture.componentRef.setInput('flip', true);
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.fx')!.style.transform).not.toContain('scaleX(-1)');
  });
});

describe('DOM/Pixi authored FX track parity', () => {
  it('samples identical opacity at both speeds on the board clock and allocates no independent animations', async () => {
    const { TestBed }=await import('@angular/core/testing');
    const { sequenceFx }=await import('./sequence-fx');
    const { FxSpriteComponent }=await import('../fx-sprite/fx-sprite.component');
    const plan=sequenceFx('hero-vaelric.png','ult',1,2,7,()=>({r:1,c:6}));
    for (const speed of [1,2]) {
      const body=plan.find(f=>f.role==='phantom')!;
      const fixture=TestBed.createComponent(FxSpriteComponent);
      for (const [key,value] of Object.entries({name:body.name,track:body.track,delayMs:body.delayMs,speed,offset:body.offset,flip:body.flip})) fixture.componentRef.setInput(key,value);
      fixture.detectChanges();await fixture.whenStable();
      const el=(fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.fx')!;
      expect(el.getAnimations().length).toBe(0);
      for (const t of [1.8,1.95,3.32,3.6,3.93,4.15,4.34]) {
        fixture.componentInstance.drawTrack(t*1000);
        const pixi=fxPoseAt(FX[body.name],t-body.delayMs!/1000,false,body.track);
        expect(Number(getComputedStyle(el).opacity)).withContext(`${speed}x at${t}`).toBeCloseTo(pixi.alpha,4);
      }
      expect(el.classList.contains('pixelated')).toBeTrue();
      const held=getComputedStyle(el).opacity;
      fixture.componentInstance.drawTrack(3200);const paused=getComputedStyle(el).opacity;
      expect(paused).toBe('0.68');expect(held).toBe('0');
      fixture.destroy();
    }
  });
});
