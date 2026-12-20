import { ComponentRef } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { UnitView } from '../board/board.component';
import { RingHudComponent } from './ring-hud.component';

const unit = (id: number, over: Partial<UnitView> = {}): UnitView => ({
  id, side: 'player', name: 'ฮีโร่ ' + id, cls: 'fighter', r: 0, c: 0, hpPct: 80, manaPct: 40, alive: true, heroId: 'bailong', cd1: 0, cd1Max: 5, cd2: 3, cd2Max: 6,
  ...over,
} as UnitView);

describe('RingHudComponent (battle HUD C · Cinematic Ring)', () => {
  let f: ComponentFixture<RingHudComponent>;
  let ref: ComponentRef<RingHudComponent>;
  let el: HTMLElement;
  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [RingHudComponent] });
    f = TestBed.createComponent(RingHudComponent);
    ref = f.componentRef;
    el = f.nativeElement;
    ref.setInput('units', [unit(1, { manaPct: 100 }), unit(2), unit(3, { alive: false, hpPct: 0 })]);
    ref.setInput('floorTag', 'FLOOR 7');
    ref.setInput('stageName', 'Ancient Grove');
    ref.setInput('wave', 1);
    ref.setInput('totalWaves', 3);
    ref.setInput('timeLeft', 128);
    ref.setInput('timeLimit', 180);
    ref.setInput('specialName', 'ดาบพันรอย');
    ref.setInput('specialCharge', .62);
    f.detectChanges();
  });

  it('top: floor plate, wave track marker at the current wave, wave + mm:ss', () => {
    expect(el.querySelector('.floor')!.textContent).toContain('Ancient Grove');
    expect((el.querySelector('.marker') as HTMLElement).style.left).toBe('50%');
    expect(el.querySelector('.wave .w')!.textContent).toContain('เวฟ 2');
    expect(el.querySelector('.wave .time')!.textContent).toBe('2:08');
  });

  it('boss plate shows name and HP; without a boss the enemies left', () => {
    ref.setInput('enemiesLeft', 3); f.detectChanges();
    expect(el.querySelector('.goal')!.textContent).toContain('เหลือ 3');
    ref.setInput('boss', { name: 'ทรีแอนต์วิปลาส', hpPct: 64, phase: null, final: false, sealed: false, broken: false, enraged: false }); f.detectChanges();
    expect(el.querySelector('.goal.boss b')!.textContent).toContain('ทรีแอนต์วิปลาส');
    const track = el.querySelector('.goal.boss .rh-hp')!;
    expect(track.getBoundingClientRect().width).toBeCloseTo(el.querySelector('.goal.boss .goal-head')!.getBoundingClientRect().width, 0);
    expect((el.querySelector('.goal.boss .rh-hp i') as HTMLElement).style.width).toBe('64%');
  });

  const boss = {
    name: 'เรกูลัส', hpPct: .08, hp: 8, maxHp: 10000, phase: 'II · ศิลาพลังงาน 1/2',
    final: false, sealed: false, broken: false, enraged: false,
  };
  const cast = { label: 'SPEAR', name: 'หอกสั่งตาย', left: 1.23, pct: 37, interruptible: true };

  it('changes the crest when a final boss takes the plate', () => {
    ref.setInput('boss', boss);
    f.detectChanges();
    expect(el.querySelector('.crest')!.getAttribute('src')).toBe('/ui/insignia/boss.webp');
    ref.setInput('boss', { ...boss, final: true });
    f.detectChanges();
    expect(el.querySelector('.crest')!.getAttribute('src')).toBe('/ui/insignia/final-boss.webp');
  });

  it('keeps real HP visible below one percent and removes the countdown on interrupt', () => {
    ref.setInput('boss', { ...boss, cast, barrageLane: 0 });
    f.detectChanges();
    expect(el.querySelector('.numbers')!.textContent).toContain('8 / 10,000');
    expect(el.querySelector('.numbers em')!.textContent).toBe('<1%');
    expect(el.querySelector('.cast-head img')!.getAttribute('src')).toBe('/ui/insignia/cut.webp');
    expect(el.querySelector('.casting[data-kind="cut"]')!.textContent).toContain('ตัดการร่ายได้');
    expect(el.querySelector('.cast-head')!.textContent).toContain('เลนบน');
    expect(el.querySelector('.cast-head time')!.textContent).toBe('1.3 วิ');
    expect(el.querySelector<HTMLElement>('.cast-track i')!.style.width).toBe('37%');
    expect(el.querySelector('.break-track')).toBeNull();
    const track = el.querySelector('.rh-hp');
    ref.setInput('boss', boss);
    f.detectChanges();
    expect(el.querySelector('.casting')).toBeNull();
    expect(el.querySelector('.rh-hp')).toBe(track);
  });

  it('distinguishes an unstoppable cast from a breakable one, including zero BREAK', () => {
    const hard = { ...cast, interruptible: false };
    ref.setInput('boss', { ...boss, cast: hard });
    f.detectChanges();
    expect(el.querySelector('.cast-head img')!.getAttribute('src')).toBe('/ui/insignia/guard.webp');
    expect(el.querySelector('.casting[data-kind="guard"]')!.textContent).toContain('ตั้งรับ');
    expect(el.querySelector('.break-track')).toBeNull();
    for (const breakPct of [0, 59, 99.7, 110]) {
      ref.setInput('boss', { ...boss, cast: { ...hard, breakPct } });
      f.detectChanges();
      const pct = Math.min(100, breakPct) + '%';
      expect(el.querySelector('.cast-head img')!.getAttribute('src')).toBe('/ui/insignia/break.webp');
      expect(el.querySelector('.casting[data-kind="break"]')!.textContent).toContain('BREAK ' + Math.floor(Math.min(100, breakPct)) + '%');
      expect(el.querySelector<HTMLElement>('.break-track i')!.style.width).toBe(pct);
      expect(el.querySelector<HTMLElement>('.cast-track i')!.style.width).toBe('37%');
    }
  });

  it('heroes: round portraits with the ULT ring; a ready one shows ULT พร้อม and fires ult on tap', () => {
    const emitted: number[] = [];
    f.componentInstance.ult.subscribe(id => emitted.push(id));
    const heroes = el.querySelectorAll('.dock .hero:not(.blade)');
    expect(heroes.length).toBe(3);
    expect(heroes[0].classList).toContain('ready');
    expect(heroes[0].querySelector('.ult-ready')!.textContent).toContain('ULT พร้อม');
    expect(heroes[2].classList).toContain('dead');
    (heroes[1].querySelector('.rh-portrait') as HTMLButtonElement).click();
    (heroes[0].querySelector('.rh-portrait') as HTMLButtonElement).click();
    expect(emitted).toEqual([1]);
  });

  it('skills: ready one fires, cooling one shows seconds; right-click cycles the mode', () => {
    const skills: unknown[] = [], modes: unknown[] = [];
    f.componentInstance.skill.subscribe(s => skills.push(s));
    f.componentInstance.modeChange.subscribe(m => modes.push(m));
    const [s1, s2] = Array.from(el.querySelectorAll('.dock .hero')[1].querySelectorAll<HTMLButtonElement>('.rh-sk'));
    s1.click();
    expect(skills).toEqual([{ id: 2, slot: 'skill' }]);
    expect(s2.disabled).toBeTrue();
    expect(s2.querySelector('.rh-cd')!.textContent).toBe('3');
    s1.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }));
    expect(modes).toEqual([{ id: 2, slot: 'skill' }]);
  });

  it('Blade Trace sits right of the heroes; AUTO + speed bottom-right; pause top-right', () => {
    const blade = el.querySelector('.dock .hero.blade')!;
    expect(blade).toBe(el.querySelector('.dock')!.lastElementChild!);
    expect(blade.textContent).toContain('62%');
    expect((blade.querySelector('button') as HTMLButtonElement).disabled).toBeTrue();
    let auto = 0, spd = 0, menu = 0;
    f.componentInstance.auto.subscribe(() => auto++);
    f.componentInstance.speedCycle.subscribe(() => spd++);
    f.componentInstance.menu.subscribe(() => menu++);
    (el.querySelector('.rh-controls .rh-auto') as HTMLButtonElement).click();
    (el.querySelector('.rh-controls .speed') as HTMLButtonElement).click();
    (el.querySelector('.pause') as HTMLButtonElement).click();
    expect([auto, spd, menu]).toEqual([1, 1, 1]);
  });

  it('Nightmare switches the trims (host class)', () => {
    ref.setInput('nightmare', true); f.detectChanges();
    expect(el.classList).toContain('nightmare');
  });
});
