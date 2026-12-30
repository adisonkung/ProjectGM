import { TestBed } from '@angular/core/testing';
import { HeroStarsComponent } from './hero-stars.component';

describe('HeroStarsComponent', () => {
  function row(count: number, rich = false) {
    const f = TestBed.createComponent(HeroStarsComponent);
    f.componentRef.setInput('count', count);
    f.componentRef.setInput('rich', rich);
    f.detectChanges();
    const el = f.nativeElement as HTMLElement, n = (s: string) => el.querySelectorAll(s).length;
    return { stars: n('.star-slot'), own: n('app-awakened-star'), moving: n('.gleam, .breath') };
  }

  it('six stars shimmer on four layers, not on five per star', () => {
    expect(row(5)).toEqual({ stars: 5, own: 0, moving: 0 });
    expect(row(6)).toEqual({ stars: 6, own: 0, moving: 4 });
  });

  it('a big row gives every star its own light, except on a phone', () => {
    const touch = spyOn(window, 'matchMedia').and.returnValue({ matches: false } as MediaQueryList);
    expect(row(6, true)).toEqual({ stars: 6, own: 6, moving: 0 });
    touch.and.returnValue({ matches: true } as MediaQueryList);
    expect(row(6, true)).toEqual({ stars: 6, own: 0, moving: 4 });
  });
});
