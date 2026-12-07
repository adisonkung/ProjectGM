import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { GUILD_CHECKIN_COINS } from '../../core/data/guild';
import { GuildService } from '../../core/services/guild.service';
import { SaveService } from '../../core/services/save.service';
import { GuildComponent } from './guild.component';

const NOW = new Date(2026, 11, 3, 14, 0).getTime();

describe('GuildComponent', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({ imports: [GuildComponent], providers: [provideRouter([])] }).compileComponents();
    TestBed.inject(GuildService).clock = () => NOW;
  });
  afterEach(() => TestBed.resetTestingModule());

  function make() {
    const f = TestBed.createComponent(GuildComponent);
    f.detectChanges();
    return { f, c: f.componentInstance, el: f.nativeElement as HTMLElement, save: TestBed.inject(SaveService) };
  }

  it('without a guild shows found + search side by side', () => {
    const { el } = make();
    expect(el.querySelector('.create')).toBeTruthy();
    expect(el.querySelectorAll('.search .list li').length).toBeGreaterThan(3);
    expect(el.querySelector('.hub')).toBeNull();
  });

  it('founding needs a valid name, then opens the hub', () => {
    const { f, c, el, save } = make();
    (el.querySelector('.create .big') as HTMLButtonElement).click();
    f.detectChanges();
    expect(save.state().guild).toBeUndefined();
    expect(el.querySelector('.err')!.textContent).toContain('ตั้งชื่อ');
    c.name.set('ดาราฟ้าใหม่');
    c.found();
    f.detectChanges();
    expect(save.state().guild!.role).toBe('LEADER');
    expect(el.querySelector('.hub .name')!.textContent).toContain('ดาราฟ้าใหม่');
  });

  it('joins an open guild, checks in once, and leaves', () => {
    const { f, c, el, save } = make();
    c.query.set('สวนมรกต');
    f.detectChanges();
    (el.querySelector('.search .list li button') as HTMLButtonElement).click();
    f.detectChanges();
    expect(save.state().guild!.id).toBe('g-jade');
    const btn = () => el.querySelector('.checkin .gold') as HTMLButtonElement;
    btn().click();
    f.detectChanges();
    expect(save.state().guild!.coins).toBe(GUILD_CHECKIN_COINS);
    expect(btn().disabled).toBeTrue();
    c.leave();
    f.detectChanges();
    expect(save.state().guild).toBeUndefined();
    expect(el.querySelector('.create')).toBeTruthy();
  });

  it('approval guilds only take a request', () => {
    const { f, c, save } = make();
    expect(c.results().find(r => r.id === 'g-moon')!.blocked).toContain('ชั้น 5');
    save.update(s => ({ ...s, cleared: 5 }));
    const moon = c.results().find(r => r.id === 'g-moon')!;
    c.act(moon);
    f.detectChanges();
    expect(save.state().guild).toBeUndefined();
    expect(c.results().find(r => r.id === 'g-moon')!.requested).toBeTrue();
  });
});
