import { TestBed } from '@angular/core/testing';
import { HEROES } from '../core/data/heroes';
import { ISLE_SPRITES } from '../core/data/isle-sprites.generated';
import { FRAME_MS, IDLE_FRAME_MS, SHEETS } from '../core/data/sprites';
import { IslandHeroComponent, IslandHeroView } from './island-hero.component';

describe('IslandHeroComponent', () => {
  const view = (templateId: string, walking = false, facingLeft = false): IslandHeroView => ({
    uid: 1, templateId, name: templateId, cls: 'fighter', x: 0, y: 0, walking, facingLeft, isMain: false, phase: 0, interacting: false,
  });

  it('every hero has his small film, as long as his battle sheet says (npm run sprites:isle)', async () => {
    for (const h of HEROES.filter(h => h.sprite)) {
      const s = ISLE_SPRITES[h.sprite!], sheet = SHEETS[h.sprite!], { idle, walk } = sheet.anims;
      expect(s).withContext(h.id).toBeDefined();
      expect(s.idle).withContext(h.id).toEqual([idle!.seq?.length ?? idle!.frames, idle!.ms ?? IDLE_FRAME_MS]);
      expect(s.walk).withContext(h.id).toEqual([walk!.frames, walk!.ms ?? FRAME_MS]);
      expect([s.cellW, s.cellH]).withContext(h.id).toEqual([sheet.cellW ?? 132, sheet.cellH ?? 100]);
      expect((await fetch('/small/isle/' + h.sprite!.replace('.png', '.webp'), { method: 'HEAD' })).ok).withContext(h.id).toBeTrue();
    }
  });

  it('stands and walks without the battle sheet', () => {
    const fixture = TestBed.createComponent(IslandHeroComponent), el = fixture.nativeElement as HTMLElement;
    fixture.componentRef.setInput('hero', view('kael'));
    fixture.detectChanges();
    const film = el.querySelector<HTMLElement>('.film i')!, s = ISLE_SPRITES['hero-kael.png'];
    expect(film.style.backgroundImage).toContain('/small/isle/hero-kael.webp');
    expect(film.style.animationDuration).toBe(s.idle[0] * s.idle[1] + 'ms');
    expect(el.querySelector('app-unit-sprite')).toBeNull();
    fixture.componentRef.setInput('hero', view('kael', true, true));
    fixture.detectChanges();
    expect(film.style.animationDuration).toBe(s.walk[0] * s.walk[1] + 'ms');
    expect(el.querySelector('.film')!.classList).toContain('left');
    fixture.componentRef.setInput('hero', view('nobody'));
    fixture.detectChanges();
    expect(el.querySelector('app-unit-sprite')).not.toBeNull();
  });
});
