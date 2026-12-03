import '../../testing/legacy-roster';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { ISLAND_BUILDINGS } from '../core/data/island-layout';
import { SKY_EDGES, SKY_NODES, SKY_PLOTS, SKY_SPAWN, SKY_WORLD } from '../core/data/sky-city';
import { newGameState } from '../core/data/starter';
import { normalizeIsland } from '../core/rules/island';
import { slotsOf, STATION_DEFS, STATION_MAX_LEVEL } from '../core/rules/stations';
import { SaveService } from '../core/services/save.service';
import { IslandComponent } from '../pages/island/island.component';
import { cityPath, CitySim } from './city-sim';
import { auroraFlyby } from './sky-canvas';

describe('Sky City — data', () => {
  it('every island building has a plot (hit, plate, focus, front node); every landmark except the tower has art', () => {
    for (const b of ISLAND_BUILDINGS) {
      const p = SKY_PLOTS[b.id];
      expect(p).withContext(b.id).toBeDefined();
      expect(SKY_NODES[p.front]).withContext(`${b.id} front`).toBeDefined();
      expect(!!p.art).withContext(b.id).toBe(b.id !== 'tower');
    }
  });

  it('every hero-station building has one work spot per slot, near its own landmark', () => {
    for (const d of STATION_DEFS) {
      const p = SKY_PLOTS[d.buildingId];
      expect(p.work.length).withContext(d.buildingId).toBe(slotsOf(STATION_MAX_LEVEL));
      const f = SKY_NODES[p.front];
      for (const w of p.work) expect(Math.hypot(w.x - f.x, w.y - f.y)).withContext(d.buildingId).toBeLessThan(320);
    }
  });

  it('art, hit areas and nodes lie inside the world', () => {
    for (const p of Object.values(SKY_PLOTS)) {
      const boxes = [p.hit, ...(p.art ? [p.art] : [])];
      for (const r of boxes) {
        expect(r.x).withContext(p.id).toBeGreaterThanOrEqual(0);
        expect(r.y).withContext(p.id).toBeGreaterThanOrEqual(0);
        expect(r.x + r.w).withContext(p.id).toBeLessThanOrEqual(SKY_WORLD.w);
        expect(r.y + r.h).withContext(p.id).toBeLessThanOrEqual(SKY_WORLD.h);
      }
    }
    for (const [id, n] of Object.entries(SKY_NODES)) {
      expect(n.x > 0 && n.x < SKY_WORLD.w && n.y > 0 && n.y < SKY_WORLD.h).withContext(id).toBeTrue();
    }
  });

  it('the walking graph connects the alchemy terrace and the harbor', () => {
    for (const [a, b] of SKY_EDGES) expect(SKY_NODES[a] && SKY_NODES[b]).withContext(`${a}-${b}`).toBeTruthy();
    for (const id of Object.keys(SKY_NODES)) expect(cityPath(SKY_SPAWN, id)).withContext(id).not.toBeNull();
    expect(cityPath('temple_c', 'harbor_c')!.length).toBeGreaterThan(4);
  });
});

describe('Aurora City — ambient flybys', () => {
  it('separates both passes with clear sky and restarts the cycle', () => {
    expect(auroraFlyby(0)).toBeNull();
    expect(auroraFlyby(7.5)).toEqual({ kind: 'whale', progress: .5 });
    expect(auroraFlyby(14)).toBeNull();
    expect(auroraFlyby(17.99)).toBeNull();
    expect(auroraFlyby(22.5)).toEqual({ kind: 'fox', progress: .5 });
    expect(auroraFlyby(27)).toBeNull();
    expect(auroraFlyby(41.5)).toEqual({ kind: 'whale', progress: .5 });
  });
});

describe('Sky City — hero roaming', () => {
  it('heroes walk the road graph only, then rest on a node; visits go to unlocked landmark fronts', () => {
    let seed = 1;
    const rng = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const sim = new CitySim([{ uid: 1, templateId: 'aurel', cls: 'tank', isMain: true }, { uid: 2, templateId: 'jin', cls: 'fighter', isMain: false }],
      ['tower', 'hero_hall'], rng);
    expect(sim.heroes[0].currentPosition).toEqual(SKY_NODES[SKY_SPAWN]);
    const visited = new Set<string>();
    for (let t = 0; t < 600; t++) {
      sim.step(0.1);
      for (const h of sim.heroes) {
        if (!h.walking) {
          visited.add(h.at);
          expect(h.currentPosition).toEqual(SKY_NODES[h.at]);
        }
      }
    }
    expect(visited.size).toBeGreaterThan(3);
    expect([...visited].some(n => n === SKY_PLOTS['hero_hall'].front || n === SKY_PLOTS['tower'].front)).toBeTrue();
  });
});

describe('Sky City — map choice', () => {
  it('migrates a classic save and removes pending events for the retired challenge board', () => {
    const state = newGameState();
    const legacy = { ...state.island!, map: 'classic' as const, themeId: 'frozen_kingdom',
      pendingEvents: [{ type: 'BUILDING_UNLOCKED' as const, buildingId: 'challenge_board', stage: 1, floor: 9 }] };
    const result = normalizeIsland(legacy, state);
    expect(result.map).toBeUndefined();
    expect(result.buildingProgression['challenge_board']).toBeUndefined();
    expect(result.pendingEvents).toEqual([]);
  });

  it('the island page draws the Sky City: base art, unlocked landmarks, every plate; a reveal makes the landmark rise', async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({ imports: [IslandComponent], providers: [provideRouter([])] }).compileComponents();
    const save = TestBed.inject(SaveService);
    save.reset();
    save.update(s => ({ ...s, cleared: 6 }));
    const f = TestBed.createComponent(IslandComponent);
    f.detectChanges();
    const c = f.componentInstance;
    c.skipEvents();
    f.detectChanges();
    const el = f.nativeElement as HTMLElement;
    // The playable city must be visible immediately; the former panorama hid every plot.
    expect(el.querySelector('.citadel-vista')).toBeNull();
    expect(el.querySelector('app-sky-city')).not.toBeNull();
    expect(el.querySelector('app-island-scene')).toBeNull();
    expect(el.querySelector('img.base[src*="aurora_city/base"]')).not.toBeNull();
    const unlocked = ISLAND_BUILDINGS.filter(b => b.id !== 'tower' && c.display()[b.id].isUnlocked).length;
    expect(el.querySelectorAll('img.landmark').length).toBe(unlocked);
    expect(el.querySelectorAll('.plate').length).toBe(ISLAND_BUILDINGS.length);
    expect(el.querySelectorAll('.plate app-icon, .plate app-citadel-icon').length).toBe(0);
    expect(el.querySelectorAll('svg.circle').length).toBe(ISLAND_BUILDINGS.length - 1 - unlocked);
    // focus / reveal: the training yard rises
    save.update(s => ({ ...s, island: { ...s.island!, pendingEvents: [{ type: 'BUILDING_UNLOCKED', buildingId: 'training_ground', stage: 1, floor: 3 }] } }));
    f.detectChanges();
    expect(c.focus()).toEqual(SKY_PLOTS['training_ground'].focus);
    c.phase.set('reveal');
    f.detectChanges();
    expect(el.querySelector('img.landmark.rise[src*="training_ground"]')).not.toBeNull();
    f.destroy();
  });
});
