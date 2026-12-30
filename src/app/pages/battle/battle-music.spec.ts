import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { BattleEvent } from '../../battle/engine/battle-engine';
import { MusicService } from '../../core/services/music.service';
import { SaveService } from '../../core/services/save.service';
import { BattleComponent } from './battle.component';

describe('battle: the music of a fight', () => {
  function open(query: Record<string, string>, data = {}) {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap(query), data } } }],
    });
    TestBed.inject(SaveService).state.update(s => ({ ...s, cleared: 19 }));
    const play = spyOn(TestBed.inject(MusicService), 'play'), f = TestBed.createComponent(BattleComponent), c = f.componentInstance;
    f.detectChanges();
    const host = c as unknown as { handleEvents(e: BattleEvent[]): void; stopLoop(): void; finishSoon(): void; endTimers: ReturnType<typeof setTimeout>[] };
    const wave = (n: number) => ({ type: 'WAVE_STARTED', wave: n, totalWaves: 3 }) as unknown as BattleEvent, cleared = (n: number) => ({ type: 'WAVE_CLEARED', wave: n, totalWaves: 3, final: n === 2 }) as unknown as BattleEvent;
    const last = () => play.calls.mostRecent().args;
    return { c, f, host, play, last, wave, cleared };
  }

  it('lobby while the team is placed, tower from the loading screen on, quiet on the way to the boss, his song when he comes, nothing at the end', () => {
    const { c, host, last, play, wave, cleared } = open({ mode: 'tower', floor: '7' });
    expect(last()).toEqual(['lobby']);
    c.enter();
    expect(last()[0]).toBe('tower');
    (c as unknown as { cancelLoading(): void }).cancelLoading();
    c.start();
    host.stopLoop();
    host.handleEvents([wave(0)]);
    expect(last()).toEqual(['tower', jasmine.objectContaining({ next: 'boss' })]);
    const before = play.calls.count();
    host.handleEvents([cleared(0)]);
    expect(play.calls.count()).toBe(before);
    host.handleEvents([wave(1), cleared(1)]);
    expect(last()).toEqual([null, jasmine.objectContaining({ next: 'boss' })]);
    host.handleEvents([wave(2)]);
    expect(last()[0]).toBe('boss');
    host.finishSoon();
    expect(last()[0]).toBeNull();
    c.ngOnDestroy();
    host.endTimers.forEach(clearTimeout);
  });

  it('has none yet above floor 10 and in the dungeons, and the test room asks for nothing', () => {
    for (const query of [{ mode: 'tower', floor: '11' }, { farm: 'training_1' }] as Record<string, string>[]) {
      const { c, last } = open(query);
      c.enter();
      expect(last()[0]).withContext(JSON.stringify(query)).toBeNull();
      c.ngOnDestroy();
      TestBed.resetTestingModule();
    }
    const { c, host, play, wave } = open({ floor: '1' }, { lab: true });
    c.start();
    host.stopLoop();
    host.handleEvents([wave(0)]);
    expect(play).not.toHaveBeenCalled();
    c.ngOnDestroy();
  });
});
