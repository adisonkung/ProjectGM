import { ComponentFixture, TestBed } from '@angular/core/testing';

import { fxAttached } from '../../core/data/sprites';
import { BoardComponent, damageFloat, UnitView } from './board.component';

describe('BoardComponent', () => {
  let component: BoardComponent;
  let fixture: ComponentFixture<BoardComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BoardComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(BoardComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('replaces only the casting unit’s guard aura until its ultimate field ends', () => {
    const aura = { id: 1, r: 2, c: 3, angle: 0, name: 'yz-s1-aura', follow: 1, loop: true };
    const other = { ...aura, id: 2, follow: 2 };
    const field = { ...aura, id: 3, name: 'yz-ult-field-back', loop: false };
    fixture.componentRef.setInput('fx', [aura, other, field]);
    fixture.detectChanges();
    expect(component.visibleFx()).toEqual([other, field]);
    expect(fixture.nativeElement.querySelector('[data-fx="1"]')).toBeNull();
    fixture.componentRef.setInput('fx', [aura, other]);
    fixture.detectChanges();
    expect(component.visibleFx()).toEqual([aura, other]);
    expect(fixture.nativeElement.querySelector('[data-fx="1"]')).not.toBeNull();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('keeps the newest number in place when an older one expires', () => {
    const anchor = { id: 1, r: 1, c: 7 };
    const hit = { type: 'damage', dst: 9, amount: 4826, blocked: 0, crit: true } as const;
    const crit = damageFloat(anchor, hit);
    const dot = damageFloat({ ...anchor, id: 2 }, { ...hit, amount: 286, crit: false, poison: true,
      origin: { kind: 'dot', name: 'เลือดไหล' } });
    fixture.componentRef.setInput('floats', [crit, dot]);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const first = el.querySelector<HTMLElement>('[data-visual="1"]')!;
    const second = el.querySelector<HTMLElement>('[data-visual="2"]')!;
    expect(first.querySelector('.crit .float-value')?.textContent).toBe('4,826');
    expect(second.querySelector('.dot .float-label')?.textContent).toBe('เลือดไหล');
    const slot = second.style.transform;
    expect(slot).not.toBe(first.style.transform);
    fixture.componentRef.setInput('floats', [dot]);
    fixture.detectChanges();
    expect(second.style.transform).toBe(slot);
  });

  it('stacks a cell\'s numbers in one column: newest at the head, older pushed up and faded', () => {
    const hit = { type: 'damage', dst: 9, amount: 120, blocked: 0, crit: false } as const;
    const floats = [1, 2, 3, 4, 5].map(id => damageFloat({ id, r: 1, c: 7, unit: 9 }, { ...hit, crit: id === 4 }));
    fixture.componentRef.setInput('floats', floats);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const lift = (id: number) => el.querySelector<HTMLElement>(`[data-visual="${id}"] .float-lift`)!;
    const up = (id: number) => -parseFloat(lift(id).style.translate.split(' ')[1] || '0');
    expect(up(5)).toBe(0);                       // newest at the head
    expect(up(4)).toBeGreaterThan(up(5));        // each older one above the newer ones
    expect(up(3) - up(4)).toBeGreaterThan(up(4) - up(5));   // a crit takes more room
    expect(up(1)).toBeGreaterThan(up(2));
    expect(Number(lift(5).style.opacity)).toBe(1);
    expect(Number(lift(2).style.opacity)).toBeLessThan(1);
    expect(Number(lift(1).style.opacity)).toBe(0);  // fifth number is hidden
    // another unit's number in the same cell joins the same column (side-by-side columns would overlap)
    fixture.componentRef.setInput('floats', [...floats, damageFloat({ id: 6, r: 1, c: 7, unit: 10 }, hit)]);
    fixture.detectChanges();
    expect(up(6)).toBe(0);
    expect(up(5)).toBeGreaterThan(0);
    // a number in the next cell has its own column
    fixture.componentRef.setInput('floats', [...floats, damageFloat({ id: 7, r: 1, c: 8, unit: 11 }, hit)]);
    fixture.detectChanges();
    expect(up(7)).toBe(0);
    expect(up(5)).toBe(0);
  });

  it('keeps only the Ultimate caster and its new effects above the persistent DOM backdrop', () => {
    const units = [7, 8].map(id => ({ id, side: 'ally', name: 'hero', r: 1, c: id - 5, alive: true, cls: 'fighter', hpPct: 100, manaPct: 100, shieldPct: 0 } as UnitView));
    fixture.componentRef.setInput('units', units);
    fixture.componentRef.setInput('fx', [{ id: 2, r: 1, c: 2, name: 'gr-s1-aura', angle: 0 }, { id: 12, r: 1, c: 2, name: 'gr-s1-aura', angle: 0, under: true }]);
    const normalZ = component.unitZ(units[0]);
    fixture.componentRef.setInput('ultimate', { actor: 7, afterId: 10 }); fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const shade = el.querySelector<HTMLElement>('.ultimate-backdrop')!;
    expect(shade).not.toBeNull();
    expect(el.querySelector('.ultimate-outside-shade')).not.toBeNull();
    const shadeZ = Number(getComputedStyle(shade).zIndex);
    expect(component.unitZ(units[0])).toBeGreaterThan(shadeZ);
    expect(component.unitZ(units[1])).toBeLessThan(shadeZ);
    expect(Number(el.querySelector<HTMLElement>('[data-fx="12"]')!.style.zIndex)).toBeGreaterThan(shadeZ);
    expect(Number(el.querySelector<HTMLElement>('[data-fx="12"]')!.style.zIndex)).toBeLessThan(component.unitZ(units[0]));
    expect(el.querySelector<HTMLElement>('[data-fx="2"]')!.classList.contains('ultimate-visual')).toBeFalse();
    fixture.componentRef.setInput('ultimate', null); fixture.detectChanges();
    expect(el.querySelector('.ultimate-backdrop')).toBeNull();
    expect(component.unitZ(units[0])).toBe(normalZ);
  });

  it('extends the render floor without shifting unit or logical grid coordinates', () => {
    const host=fixture.nativeElement as HTMLElement;
    host.style.setProperty('--cell','40px');
    const board=host.querySelector<HTMLElement>('.board')!;
    const initialHeight=board.getBoundingClientRect().height;
    const before=component.pos(2,11);
    fixture.componentRef.setInput('groundExtraRows',.8);fixture.detectChanges();
    expect(board.getBoundingClientRect().height-initialHeight).toBeCloseTo(32,1);
    expect(component.pos(2,11)).toBe(before);
    expect(component.rows).toBe(5);
    expect(component.cols).toBe(16);
  });
  it('lingering auras / guards / fields are attached to their unit; slashes, waves and bursts stay where they happened', () => {
    for (const n of ['gr-s1-aura', 'gr-ult-aura', 'lx-s2-guard', 'yz-ult-field-back', 'yz-ult-field-front']) expect(fxAttached(n)).withContext(n).toBeTrue();
    for (const n of ['kl-ult-wave', 'kl-ult-slam', 'gr-s2-main', 'lx-ult-main', 'kl-s1-impact', 'nope']) expect(fxAttached(n)).withContext(n).toBeFalse();
  });

  it('an attached FX rides on its unit: the frame loop copies the unit\'s drawn transform onto it', async () => {
    const unit = { id: 7, side: 'ally', name: 'k', r: 0, c: 1, hp: 1, maxHp: 1, alive: true } as unknown as UnitView;
    fixture.componentRef.setInput('units', [unit]);
    fixture.componentRef.setInput('fx', [{ id: 1, r: 0, c: 1, name: 'gr-s1-aura', angle: 0, follow: 7 }, { id: 2, r: 0, c: 1, name: 'kl-ult-wave', angle: 0 }]);
    fixture.detectChanges();
    fixture.componentRef.setInput('units', [{ ...unit, c: 4 }]);                 // the unit walks 3 cells
    fixture.detectChanges();
    await new Promise(r => setTimeout(r, 400));
    const el = fixture.nativeElement as HTMLElement;
    const u = el.querySelector<HTMLElement>('.unit[data-uid="7"]')!;
    const [aura, wave] = Array.from(el.querySelectorAll<HTMLElement>('.fx-wrap'));
    expect(u.style.transform).toContain('translate(4');
    expect(aura.style.transform).toBe(u.style.transform);
    expect(wave.style.transform).toBe(component.pos(0, 1));
  });
  it('freezes a lingering strike independently of a target that moves while attached marks follow it', async () => {
    fixture.componentRef.setInput('frozen',()=>true);
    const clock=component as unknown as {vclock:number;fxAnchors:{at(id:number):unknown}};
    const unit={id:7,side:'ally',name:'k',r:0,c:1,hp:1,maxHp:1,alive:true} as unknown as UnitView;
    fixture.componentRef.setInput('units',[unit]);
    fixture.componentRef.setInput('fx',[
      {id:1,r:0,c:1,name:'vn-ult-phantom-1',angle:0,follow:7,lockAfterMs:65},
      {id:2,r:0,c:1,name:'vn-ult-cut',angle:0,follow:7},
    ]);
    fixture.detectChanges();
    for(let i=0;i<30&&!clock.fxAnchors.at(1);i++) await new Promise<void>(r=>requestAnimationFrame(()=>r()));
    expect(clock.fxAnchors.at(1)).toBeDefined();
    clock.vclock+=.1;
    await new Promise<void>(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())));
    const el=fixture.nativeElement as HTMLElement;
    const ghost=el.querySelector<HTMLElement>('.fx-wrap[data-fx="1"]')!;
    const mark=el.querySelector<HTMLElement>('.fx-wrap[data-fx="2"]')!;
    const frozen=ghost.style.transform;
    fixture.componentRef.setInput('units',[{...unit,c:4}]);fixture.detectChanges();
    await new Promise(r=>setTimeout(r,400));
    expect(ghost.style.transform).toBe(frozen);
    expect(mark.style.transform).toBe(el.querySelector<HTMLElement>('.unit[data-uid="7"]')!.style.transform);
    expect(mark.style.transform).not.toBe(frozen);
    fixture.componentRef.setInput('fx',[]);fixture.detectChanges();
    expect(el.querySelectorAll('.fx-wrap').length).toBe(0);
  });

  it('plants an arriving melee unit on its contact snapshot before drawing its windup',()=>{
    const unit:UnitView={id:9,name:'Melee',cls:'fighter',side:'ally',r:1,c:5.7,hpPct:100,manaPct:0,shieldPct:0,alive:true,taunt:false};
    fixture.componentRef.setInput('units',[unit]);fixture.detectChanges();
    fixture.componentRef.setInput('units',[{...unit,c:6,planted:true}]);fixture.detectChanges();
    const board=component as unknown as{st:Map<number,{draw:[number,number];prev:[number,number];cur:[number,number]}>};
    const state=board.st.get(9)!;expect(state.draw[0]).toBe(600);expect(state.prev).toEqual(state.cur);
  });

  it('does not shove a unit walking through a shared cell aside: stacking applies once it stands still', () => {
    const a: UnitView = { id: 1, name: 'A', cls: 'fighter', side: 'ally', r: 1, c: 3, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    const b: UnitView = { ...a, id: 2, name: 'B', c: 3.2 };
    fixture.componentRef.setInput('units', [a, b]);
    expect(component.spread().get(1)![0]).not.toBe(0);     // both standing on cell 3: spread apart
    fixture.componentRef.setInput('units', [a, { ...b, moving: true }]);
    expect(component.spread().get(1)).toEqual([0, 0, 0, 0]);  // B runs through: nobody is shoved
    expect(component.spread().get(2)).toEqual([0, 0, 0, 0]);
  });

  it('staggers bodies on one cell front to back, the front line toward the foe', () => {
    const fighter: UnitView = { id: 1, name: 'F', cls: 'fighter', side: 'ally', r: 1, c: 3, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    const tank: UnitView = { ...fighter, id: 2, name: 'T', cls: 'tank' };
    fixture.componentRef.setInput('units', [fighter, tank]);
    const [tx, ty, , ti] = component.spread().get(2)!, [fx, fy, , fi] = component.spread().get(1)!;
    expect(tx).toBeGreaterThan(0); expect(ty).toBeGreaterThan(0); expect(ti).toBe(0);  // tank: front (right, lower)
    expect(fx).toBeLessThan(0); expect(fy).toBeLessThan(0); expect(fi).toBe(1);        // behind it
    fixture.componentRef.setInput('units', [{ ...fighter, side: 'enemy' }, { ...tank, side: 'enemy' }]);
    expect(component.spread().get(2)![0]).toBeLessThan(0);                            // foes face left: mirrored
  });

  it('separates a full party, keeps seals fixed and sorts fractional lanes by drawn depth', () => {
    const unit: UnitView = { id: 1, name: 'A', cls: 'fighter', side: 'ally', r: .27, c: 3, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    const seal: UnitView = { ...unit, id: 6, side: 'enemy', seal: { energy: false, remaining: 100 } };
    for (const count of [2, 3, 4, 5]) {
      const team = Array.from({ length: count }, (_, i) => ({ ...unit, id: i + 1 }));
      fixture.componentRef.setInput('units', [...team, seal]);
      const offsets = component.spread();
      expect(offsets.get(seal.id)).toEqual([0, 0, 0, 0]);
      for (const u of team) {
        const [x, y] = offsets.get(u.id)!;
        expect(Number.isInteger(component.unitZ(u))).toBeTrue();
        for (const v of team.filter(v => v.id !== u.id)) {
          const [vx, vy] = offsets.get(v.id)!;
          expect(Math.hypot(x - vx, y - vy)).toBeGreaterThan(48);
          if (y > vy) expect(component.unitZ(u)).toBeGreaterThan(component.unitZ(v));
        }
      }
    }
  });

  it('draws both halves of a split ultimate and a contact on the same staggered body', async () => {
    const u: UnitView = { id: 1, name: 'B', cls: 'fighter', side: 'ally', r: .5, c: 3, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    fixture.componentRef.setInput('units', [u, { ...u, id: 2 }]);
    fixture.componentRef.setInput('fx', [
      { id: 11, r: .5, c: 3, name: 'bl-ult4-charge-back', angle: 0, follow: 1 },
      { id: 12, r: .5, c: 3, name: 'bl-ult4-charge-front', angle: 0, follow: 1 },
      { id: 13, r: .5, c: 3, name: 'my-ult-arc1', angle: 0, follow: 1, lockAfterMs: 0 },
    ]);
    fixture.detectChanges();
    await new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));
    const el = fixture.nativeElement as HTMLElement;
    const body = el.querySelector<HTMLElement>('.unit[data-uid="1"]')!.style.transform;
    expect(body).not.toBe(component.pos(.5, 3));
    const wraps = Array.from(el.querySelectorAll<HTMLElement>('.fx-wrap'));
    expect(wraps.map(w => w.style.transform)).toEqual([body, body, body]);
    const halves = wraps.slice(0, 2).map(w => w.querySelector<HTMLElement>('.fx')!.style);
    expect(halves[0].opacity).toBe('1');
    expect(halves[0].opacity).toBe(halves[1].opacity);
  });

  it('leaves room at melee contact on either flank without changing combat positions', () => {
    const u: UnitView = { id: 1, name: 'B', cls: 'fighter', side: 'ally', r: .5, c: 3, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    for (const sign of [-1, 1]) {
      const enemy: UnitView = { ...u, id: 2, side: 'enemy', c: 3 + sign * .5 };
      fixture.componentRef.setInput('units', [u, enemy]);
      const spread = component.spread();
      const gap = enemy.c + spread.get(2)![0] / 100 - u.c - spread.get(1)![0] / 100;
      expect(gap * sign).toBeCloseTo(.78);
      expect(u.c).toBe(3);
      expect(enemy.c).toBe(3 + sign * .5);
    }
  });

  it('eases teammates on neighbouring cells apart sideways when they are drawn almost on top of each other', () => {
    const a: UnitView = { id: 1, name: 'A', cls: 'tank', side: 'ally', r: 1, c: 3.4, hpPct: 100, manaPct: 0, shieldPct: 0, alive: true, taunt: false };
    const b: UnitView = { ...a, id: 2, name: 'B', cls: 'fighter', r: 1.45, c: 3.55 };
    fixture.componentRef.setInput('units', [a, b]);
    const sa = component.spread().get(1)!, sb = component.spread().get(2)!;
    expect(b.c + sb[0] / 100 - (a.c + sa[0] / 100)).toBeCloseTo(0.35, 6);  // B stays ahead, now 0.35 apart
    fixture.componentRef.setInput('units', [a, { ...b, side: 'enemy' }]);
    expect(component.spread().get(1)).toEqual([0, 0, 0, 0]);               // a foe in contact is left alone
  });

});
