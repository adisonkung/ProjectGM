import { provideRouter } from '@angular/router';
import { TestBed } from '@angular/core/testing';
import { SaveService } from '../../core/services/save.service';
import { newGameState } from '../../core/data/starter';
import { changeRelic } from '../../core/rules/artifacts';
import { signal } from '@angular/core';
import { ArtifactPanel } from './artifact-panel';

describe('Artifact panel', () => {
  function open() {
    const state = signal(changeRelic(newGameState(), 1, { op: 'seed' }, () => 0).state);
    TestBed.configureTestingModule({
      imports: [ArtifactPanel],
      providers: [provideRouter([]), { provide: SaveService, useValue: { state, update: state.update.bind(state) } }],
    });
    const fixture = TestBed.createComponent(ArtifactPanel);
    fixture.componentRef.setInput('uid', 1);
    fixture.detectChanges();
    return { panel: fixture.componentInstance, state };
  }

  it('previews the loss of the equipped bonus and the new total without spending', () => {
    const { panel, state } = open();
    panel.run({ op: 'equip', id: 1 });
    const item = panel.list()[1];
    state.update((s) => ({
      ...s,
      artifacts: {
        ...s.artifacts!,
        bag: s.artifacts!.bag.map((x) => (x.id === item.id ? { ...x, stat: 'critDamage' as const } : x)),
      },
    }));
    const before = state();
    panel.filter(3, 'critDamage');
    expect(panel.visible().length).toBe(1);
    expect(panel.comparison().map((x) => x.delta)[0]).toBe(-1);
    expect(panel.comparison()[1].from).toBe('150%');
    expect(panel.comparison()[1].to).toBe('151%');
    expect(state()).toBe(before);
    panel.filter(5, 'hp');
    expect(panel.selected()).toBeUndefined();
  });

  it('cancels salvage on filter change and keeps consumables visible in sockets', () => {
    const { panel, state } = open();
    const before = state();
    panel.run({ op: 'salvage', id: 1 });
    panel.filter(5);
    expect(panel.confirm()).toBeNull();
    panel.toggle(true);
    const [, shield, cup] = panel.visible();
    panel.select(cup);
    panel.select(shield);
    expect(panel.chance()).toBe(25);
    panel.run({ op: 'fuse', ids: panel.ids() });
    panel.filter(3);
    expect(panel.confirm()).toBeNull();
    expect(panel.materials()).toEqual([cup, shield]);
    panel.select(cup);
    expect(panel.tier()).toBeNull();
    expect(panel.blocked(panel.visible()[0])).toContain('+5');
    expect(state()).toBe(before);
  });

  it('names the conflicting teammate and prevents duplicate equips', () => {
    const { panel, state } = open();
    state.set(changeRelic(state(), 2, { op: 'equip', id: 13 }).state);
    expect(panel.conflict()).toBeTruthy();
    panel.run({ op: 'equip', id: 1 });
    expect(panel.worn()).toBeUndefined();
    expect(panel.msg()).toContain('ในทีม');
  });
});
