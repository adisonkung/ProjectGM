import { TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { gameViewport, GameViewport } from './game-viewport';
import { LandscapeGuardComponent } from '../landscape-guard.component';

describe('landscape game viewport', () => {
  it('keeps the web panels within the available area without stretching either axis', () => {
    for (const [w, h] of [[480, 270], [568, 320], [844, 390], [1024, 768], [1180, 820], [1440, 900]]) {
      const v = gameViewport(w, h);
      expect(v.width).toBeGreaterThanOrEqual(1099.99);
      expect(v.height).toBeGreaterThanOrEqual(639.99);
      expect(v.width * v.scale).toBeCloseTo(w, 6);
      expect(v.height * v.scale).toBeCloseTo(h, 6);
      expect(v.portrait).toBeFalse();
    }
    expect(gameViewport(1280, 720).scale).toBe(1);
    expect(gameViewport(1024, 1366).portrait).toBeTrue();
  });

  it('blocks portrait play above an open bag and restores the bag on rotation', () => {
    const portrait = signal(false);
    TestBed.configureTestingModule({ providers: [{ provide: GameViewport, useValue: { portrait } }] });
    const fixture = TestBed.createComponent(LandscapeGuardComponent);
    fixture.detectChanges();
    const dialog: HTMLDialogElement = fixture.nativeElement.querySelector('dialog');
    const bag = document.body.appendChild(document.createElement('dialog'));
    try {
      bag.showModal();
      portrait.set(true);
      fixture.detectChanges();
      expect(dialog.matches(':modal')).toBeTrue();
      expect(dialog.dispatchEvent(new Event('cancel', { cancelable: true }))).toBeFalse();
      portrait.set(false);
      fixture.detectChanges();
      expect(dialog.open).toBeFalse();
      expect(bag.open).toBeTrue();
    } finally {
      bag.remove();
      fixture.destroy();
    }
  });
});
