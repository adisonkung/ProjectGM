import { TestBed } from '@angular/core/testing';
import { RosterService } from '../../core/services/roster.service';
import { SaveService } from '../../core/services/save.service';
import { newGameState } from '../../core/data/starter';
import { ConstellationComponent } from './constellation.component';

describe('Constellation editor', () => {
  it('changes page, fills a path, refunds and restores without touching another hero or currency', () => {
    TestBed.configureTestingModule({ imports: [ConstellationComponent] });
    const save = TestBed.inject(SaveService), roster = TestBed.inject(RosterService);
    const start = newGameState();
    save.state.set(start);
    const f = TestBed.createComponent(ConstellationComponent);
    const el: HTMLElement = f.nativeElement;
    const sync = () => {
      f.componentRef.setInput('hero', roster.heroes()[0]);
      f.detectChanges();
    };
    const click = (selector: string) => {
      el.querySelector<HTMLButtonElement>(selector)!.click();
      sync();
    };
    sync();
    expect(el.querySelectorAll('.node').length).toBe(24);
    for (const section of el.querySelectorAll<HTMLElement>('[data-path]')) {
      expect(section.querySelector('.path-icon')!.getAttribute('src')).toBe('/ui/insignia/' + section.dataset['path'] + '.webp');
    }
    expect(el.querySelector('.node img')!.getAttribute('src')).toContain('dormant.webp');
    expect(el.querySelectorAll('.minus:disabled').length).toBe(4);
    click('[data-path="orion"] .plus');
    expect(el.querySelector('.node.lit img')!.getAttribute('src')).toContain('lit.webp');
    click('.pages button:nth-child(2)');
    click('.node.last');
    expect(el.querySelector('.node.last.lit img')!.getAttribute('src')).toContain('capstone.webp');
    expect(f.componentInstance.left()).toBe(0);
    expect(el.querySelectorAll('.plus:disabled').length).toBe(4);
    click('.refund');
    expect(f.componentInstance.left()).toBe(6);
    click('.undo');
    expect(f.componentInstance.left()).toBe(0);
    click('.pages button:first-child');
    expect(f.componentInstance.left()).toBe(5);
    click('[data-path="orion"] .minus');
    expect(f.componentInstance.left()).toBe(6);
    expect(roster.heroes()[1]).toBe(start.heroes[1]);
    expect(save.state().gold).toBe(start.gold);
    expect(save.state().inventory).toBe(start.inventory);
    expect(save.state().gems).toBe(start.gems);
    expect(roster.editStars(-123, { reset: true })).toBeFalse();
  });
});
