import { TestBed, discardPeriodicTasks, fakeAsync, tick } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { BattleEngine, BattleResult } from '../../battle/engine/battle-engine';
import { SoundName, SoundService } from '../../core/services/sound.service';
import { BattleComponent } from './battle.component';

describe('battle: the music of the victory screen', () => {
  function end(result: BattleResult, query: Record<string, string>, data = {}) {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap(query), data } } }],
    });
    const sound = TestBed.inject(SoundService), played: { name: SoundName; signal?: AbortSignal }[] = [];
    spyOn(sound, 'play').and.callFake((name, signal) => { played.push({ name, signal }); });
    const preload = spyOn(sound, 'preload'), f = TestBed.createComponent(BattleComponent), c = f.componentInstance;
    f.detectChanges();
    c.start();
    const host = c as unknown as { engine: BattleEngine; stopLoop(): void; finishSoon(): void };
    host.stopLoop();
    spyOnProperty(host.engine, 'result').and.returnValue(result);
    host.finishSoon();
    return { c, preload, music: () => played.filter(p => p.name === 'victory') };
  }

  it('begins when the screen opens, not when the last foe falls, and ends with it', fakeAsync(() => {
    const { c, preload, music } = end('win', { mode: 'tower', floor: '1' });
    expect(preload).toHaveBeenCalledWith(['victory']);
    tick(BattleComponent.OUTRO_MS - 50);
    expect(c.result()).toBeNull();
    expect(music().length).toBe(0);
    tick(60);
    expect(c.result()).toBe('win');
    expect(music().length).toBe(1);
    expect(music()[0].signal!.aborted).toBeFalse();
    c.prepare(); // again, or the next floor
    expect(music()[0].signal!.aborted).toBeTrue();
    c.ngOnDestroy();
    discardPeriodicTasks();
  }));

  it('ends when the page is left', fakeAsync(() => {
    const { c, music } = end('win', { mode: 'tower', floor: '1' });
    tick(BattleComponent.OUTRO_MS + 10);
    c.ngOnDestroy();
    expect(music()[0].signal!.aborted).toBeTrue();
    discardPeriodicTasks();
  }));

  it('stays silent after a defeat and in the test room', fakeAsync(() => {
    const lost = end('lose', { mode: 'tower', floor: '1' });
    tick(BattleComponent.OUTRO_MS + 10);
    expect(lost.c.result()).toBe('lose');
    expect(lost.music().length).toBe(0);
    lost.c.ngOnDestroy();
    discardPeriodicTasks();
    TestBed.resetTestingModule();
    const lab = end('win', { floor: '1' }, { lab: true });
    tick(BattleComponent.OUTRO_MS + 10);
    expect(lab.c.result()).toBe('win');
    expect(lab.music().length).toBe(0);
    lab.c.ngOnDestroy();
    discardPeriodicTasks();
  }));
});
