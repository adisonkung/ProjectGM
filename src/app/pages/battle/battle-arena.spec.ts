import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import type { BattleEngine } from '../../battle/engine/battle-engine';
import { ARENA_STAGE } from '../../core/data/arena';
import type { ArenaBout } from '../../core/models/arena';
import { guardOf } from '../../core/rules/arena';
import { ArenaService } from '../../core/services/arena.service';
import { CloudService } from '../../core/services/cloud.service';
import { TeamService } from '../../core/services/team.service';
import { BattleComponent } from './battle.component';

const rivals = guardOf(3, 1000).team;
const bout: ArenaBout = { id: '', foe: { name: 'เกาะคู่แข่ง', look: '', guard: false, points: 1000, power: 800 }, rivals, gain: 18, loss: 12 };

describe('battle: the arena', () => {
  let f: ComponentFixture<BattleComponent>, c: BattleComponent, sent: { do: string; win?: boolean; time?: number; fight?: string }[], answer: (o: { do: string }) => { status: number; body: unknown }, go: jasmine.Spy;
  const settle = async (ms = 0): Promise<void> => { await new Promise(done => setTimeout(done, ms)); f.detectChanges(); };
  const engine = (): BattleEngine => (c as unknown as { engine: BattleEngine }).engine;
  function make(): void { f = TestBed.createComponent(BattleComponent); c = f.componentInstance; f.detectChanges(); }
  beforeEach(() => {
    localStorage.clear(); sent = [];
    answer = o => (o.do === 'begin' ? { status: 200, body: { ...bout, id: 'fight-1' } } : { status: 200, body: { won: true, points: 18, after: 1018, gold: 300 } });
    TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot: { queryParamMap: convertToParamMap({ arena: '1' }), data: {} } } }],
    });
    const cloud = TestBed.inject(CloudService);
    Object.defineProperty(cloud, 'player', { value: signal({ id: 'me', name: 'x' }) });
    spyOn(cloud, 'talk').and.callFake(((_m: string, _p: string, body: { do: string }) => { sent.push(body); return Promise.resolve(answer(body)); }) as never);
    go = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
    TestBed.inject(TeamService).auto();
    TestBed.inject(ArenaService).bout.set({ foe: 'a', bout });
  });
  afterEach(() => { f.destroy(); localStorage.clear(); });

  it('puts the team of the other player on the other side, on the ground of the arena', () => {
    make();
    expect(c.mode()).toBe('arena'); expect(c.stage()).toBe(ARENA_STAGE);
    const enemies = engine().units.filter(u => u.side === 'enemy');
    expect(enemies.map(u => u.heroId).sort()).toEqual(rivals.map(u => u.heroId).sort());
    expect(engine().units.every(u => u.mana === ARENA_STAGE.special!.duel!.gauge)).withContext('the switch for full gauges does not count here').toBeTrue();
    expect(c.runTitle()).toContain('เกาะคู่แข่ง'); expect(c.backLink()).toEqual(['/arena']); expect(c.backLabel()).toBe('กลับลานประลอง');
  });

  it('a page that was loaded again knows nobody to fight, and goes back', () => {
    TestBed.inject(ArenaService).bout.set(null);
    make();
    expect(go).toHaveBeenCalledWith(['/arena']);
  });

  it('shows the other team as one bar, and marks its heroes', () => {
    make(); engine().step(.05); (c as unknown as { snapshot(): void }).snapshot();
    const boss = c.bossBar();
    expect(boss?.team).toBeTrue(); expect(boss?.name).toBe('เกาะคู่แข่ง'); expect(boss?.phase).toContain('เหลือ 5 คน');
    expect(c.views().filter(v => v.rival).length).toBe(5);
    expect(c.views().every(v => !!v.rival === (v.side === 'enemy'))).toBeTrue();
  });

  it('whoever leaves in the middle has lost, whichever way they go', async () => {
    make();
    await TestBed.inject(ArenaService).begin();
    c.exitStage(); await settle();
    expect(sent.at(-1)).toEqual(jasmine.objectContaining({ do: 'end', fight: 'fight-1', win: false }));
    expect(go).toHaveBeenCalledWith(['/arena'], jasmine.anything());
    // the page is closed in another way: back button, another page
    f.destroy(); TestBed.inject(ArenaService).bout.set({ foe: 'a', bout }); const n = sent.length; make(); await TestBed.inject(ArenaService).begin(); f.destroy(); await new Promise(done => setTimeout(done));
    expect(sent.slice(n).map(s => s.do)).toEqual(['begin', 'end']);
  });

  it('there is no second try, and no Blade Trace', () => {
    make();
    c.running.set(true); spyOn(engine(), 'canUseSpecial').and.returnValue(true);
    (c as unknown as { snapshot(): void }).snapshot();
    expect(c.specialReady()).toBeFalse();
    c.useSpecial();
    expect(c.tracing()).toBeFalse();
  });
});
