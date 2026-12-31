import { resetSettings, setSettings } from '../../core/settings';
import { playImpactFeel } from './impact-feel';

describe('playImpactFeel camera zoom', () => {
  it('ignores authored screen flash while retaining the hit-stop and camera feel', () => {
    const root = document.createElement('div');
    root.innerHTML = '<div class="board"><div class="cam"></div></div>';
    document.body.appendChild(root);
    try {
      expect(playImpactFeel(root, { flashMs: 180, hitStopMs: 40, shakePx: 4, zoomPct: 2 })).toBe(40);
      expect(root.querySelector('.board')!.children.length).toBe(1);
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
        expect(root.getAnimations().length).toBe(1);
        expect(root.querySelector('.cam')!.getAnimations().length).toBe(1);
      }
    } finally { root.remove(); }
  });
  it('scales the board camera layer around the focus cell and eases back', () => {
    const root = document.createElement('div');
    root.innerHTML = '<div class="board"><div class="cam"></div></div>';
    document.body.appendChild(root);
    const cam = root.querySelector<HTMLElement>('.cam')!;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    playImpactFeel(root, { zoomPct: 5, shakeMs: 100 }, { c: 3, r: 2 });
    if (!reduced) {
      const a = cam.getAnimations();
      expect(a.length).toBe(1);
      const k = (a[0].effect as KeyframeEffect).getKeyframes();
      expect(k.map(f => f['scale'])).toEqual(['1', '1.05', '1']);
      expect((a[0].effect as KeyframeEffect).getTiming().duration).toBe(200);
      expect(cam.style.transformOrigin).toContain('var(--cell)');
    }
    root.remove();
  });

  it('holds the blow but keeps the screen still when shaking is switched off', () => {
    const root = document.createElement('div');
    root.innerHTML = '<div class="board"><div class="cam"></div></div>';
    document.body.appendChild(root);
    setSettings({ shake: false });
    try {
      expect(playImpactFeel(root, { hitStopMs: 60, shakePx: 9, zoomPct: 5 })).toBe(60);
      expect(root.getAnimations({ subtree: true }).length).toBe(0);
    } finally { resetSettings(); root.remove(); }
  });

  it('buzzes on heavy blows only, and only when the player wants it', () => {
    const root = document.createElement('div'), felt = spyOn(navigator, 'vibrate').and.returnValue(true);
    document.body.appendChild(root);
    try {
      playImpactFeel(root, { shakePx: 12 });
      expect(felt).not.toHaveBeenCalled();
      setSettings({ haptics: true });
      playImpactFeel(root, { shakePx: 3 });
      expect(felt).not.toHaveBeenCalled();
      playImpactFeel(root, { shakePx: 12 });
      expect(felt).toHaveBeenCalledOnceWith(45 as never);
    } finally { resetSettings(); root.remove(); }
  });

  it('no zoomPct: the camera is left alone', () => {
    const root = document.createElement('div');
    root.innerHTML = '<div class="board"><div class="cam"></div></div>';
    document.body.appendChild(root);
    playImpactFeel(root, { shakePx: 4 });
    expect(root.querySelector<HTMLElement>('.cam')!.getAnimations().length).toBe(0);
    root.remove();
  });
});
