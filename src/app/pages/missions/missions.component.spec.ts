import { gameTime } from '../../../testing/game-time';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { recordMission } from '../../core/rules/missions';
import { MISSIONS } from '../../core/data/missions';
import { MissionService } from '../../core/services/mission.service';
import { SaveService } from '../../core/services/save.service';
import { MissionsComponent } from './missions.component';

const NOW = gameTime(2026, 11, 2, 14, 0);

describe('MissionsComponent', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({ imports: [MissionsComponent], providers: [provideRouter([])] }).compileComponents();
    TestBed.inject(SaveService).clock = () => NOW;
  });

  function make() {
    const f = TestBed.createComponent(MissionsComponent);
    f.detectChanges();
    return { f, c: f.componentInstance, el: f.nativeElement as HTMLElement, ms: TestBed.inject(MissionService), save: TestBed.inject(SaveService) };
  }
  afterEach(() => TestBed.resetTestingModule());

  it('shows three periods; the daily board lists its missions with login already done', () => {
    const { el } = make();
    expect(el.querySelectorAll('[role="tab"]').length).toBe(3);
    expect(el.querySelectorAll('.mission').length).toBe(MISSIONS.filter(m => m.period === 'daily').length);
    expect(el.querySelector('.mission.ready b')!.textContent).toContain('เข้าสู่เกม');
    expect(el.querySelectorAll('.chest').length).toBe(5);
    expect(el.querySelector('[role="tab"][data-period="daily"] .t-ready')!.textContent!.trim()).toBe('1');
  });

  it('รับ pays the mission, adds 20 points, opens nothing until the chest is tapped', () => {
    const { f, el, save, c } = make();
    const gold = save.state().gold;
    (el.querySelector('.mission.ready .claim') as HTMLButtonElement).click();
    f.detectChanges();
    expect(save.state().gold).toBe(gold + 2000);
    expect(el.querySelector('.g-pts .num')!.textContent).toBe('20');
    expect(el.querySelector('.float-pts')!.textContent).toContain('+20');
    const chest = el.querySelector('.chest.ready') as HTMLButtonElement;
    expect(chest).not.toBeNull();
    chest.click();
    f.detectChanges();
    expect(save.state().gold).toBe(gold + 2000 + 5000);
    expect(c.gain()!.rewards).toEqual([{ id: 'gold', count: 5000 }]);
    expect(el.querySelector('.chest.opened')).not.toBeNull();
    expect(el.querySelector('.gain h2')!.textContent).toContain('ได้รับของรางวัล');
  });

  it('รับทั้งหมด claims every finished mission and every chest reached', () => {
    const { f, el, save, c } = make();
    for (const [e, n] of [['SUMMON', 1], ['GEAR_ENHANCE', 1], ['STATION_COLLECT', 1], ['BATTLE_WIN', 3]] as const) save.update(s => recordMission(s, e, n, NOW));
    f.detectChanges();
    (el.querySelector('.claim-all') as HTMLButtonElement).click();
    f.detectChanges();
    expect(el.querySelector('.g-pts .num')!.textContent).toBe('100');
    expect(el.querySelectorAll('.chest.opened').length).toBe(5);
    expect(c.gain()!.rewards.some(r => r.id === 'gems')).toBeTrue();
    expect((el.querySelector('.claim-all') as HTMLButtonElement).disabled).toBeTrue();
  });

  it('switches to weekly and monthly; unfinished missions offer a shortcut', () => {
    const { f, el, c } = make();
    (el.querySelector('[role="tab"][data-period="weekly"]') as HTMLButtonElement).click();
    f.detectChanges();
    expect(c.period()).toBe('weekly');
    expect(el.querySelector('.missions')!.getAttribute('data-period')).toBe('weekly');
    expect(el.querySelector('a.go[href="/tower"]')).not.toBeNull();
    c.setPeriod('monthly'); f.detectChanges();
    expect(el.querySelectorAll('.mission').length).toBe(MISSIONS.filter(m => m.period === 'monthly').length);
    expect(el.querySelector('[role="tab"][data-period="monthly"] .t-txt em')!.textContent).toContain('วัน');
  });
});
