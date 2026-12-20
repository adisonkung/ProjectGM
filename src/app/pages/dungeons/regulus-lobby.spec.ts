import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { newGameState } from '../../core/data/starter';
import { SaveService } from '../../core/services/save.service';
import { TeamService } from '../../core/services/team.service';
import { RegulusLobby } from './regulus-lobby';

describe('Regulus lobby', () => {
  let fixture: ComponentFixture<RegulusLobby>;
  const find = (selector: string) => fixture.nativeElement.querySelector(selector) as HTMLElement | null;
  function show(wins: number) {
    fixture.componentRef.setInput('wins', wins);
    fixture.detectChanges();
  }

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({ imports: [RegulusLobby], providers: [provideRouter([])] });
    TestBed.inject(SaveService).state.set(newGameState());
    fixture = TestBed.createComponent(RegulusLobby);
    show(0);
  });
  afterEach(() => localStorage.clear());

  it('previews the selected raid, keeps the selection on return and opens the correct battle', () => {
    expect(find('a.fight')?.getAttribute('href')).toBe('/battle?raid=normal&go=1');
    expect(find('.choices [aria-pressed=true] img')?.getAttribute('src')).toBe('/ui/insignia/normal.webp');
    find('.choices button:last-child')!.click();
    show(1);
    expect(find('.choices [aria-pressed=true] img')?.getAttribute('src')).toBe('/ui/insignia/nightmare.webp');
    expect(find('.stats')?.textContent).toContain('30,500');
    expect(find('.rates span:last-child')?.textContent).toContain('1%');
    expect(find('.prizes')?.textContent).toContain('×4');
    expect(find('.weekly .balance')?.textContent).toContain('2 / 3');
    expect(find('a.formation')?.getAttribute('href')).toBe('/team?from=regulus');
    fixture.destroy();
    fixture = TestBed.createComponent(RegulusLobby);
    show(1);
    expect(find('a.fight')?.getAttribute('href')).toBe('/battle?raid=nightmare&go=1');
  });

  it('allows team editing but blocks entry without heroes or after three wins', () => {
    show(3);
    expect(find('a.fight')).toBeNull();
    expect(find('.unavailable')?.textContent).toContain('ครบสิทธิ์');
    expect(fixture.nativeElement.querySelectorAll('.claimed').length).toBe(3);
    show(0);
    expect(find('a.fight')).not.toBeNull();
    TestBed.inject(TeamService).clear();
    show(0);
    expect(find('a.fight')).toBeNull();
    expect(find('.unavailable')?.textContent).toContain('จัดทีมก่อน');
    expect(find('a.formation')).not.toBeNull();
  });
});
