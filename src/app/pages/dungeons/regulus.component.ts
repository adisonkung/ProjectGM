import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { RegulusLobby } from './regulus-lobby';
import { raidWins } from '../../core/rules/regulus';
import { SaveService } from '../../core/services/save.service';

@Component({
  imports: [RegulusLobby],
  template: `<app-regulus-lobby [wins]="wins()" />`,
})
export class RegulusComponent {
  private readonly save = inject(SaveService);
  private readonly now = signal(this.save.now());
  readonly wins = computed(() => raidWins(this.save.state(), this.now()));
  constructor() {
    const timer = setInterval(() => this.now.set(this.save.now()), 10000);
    inject(DestroyRef).onDestroy(() => clearInterval(timer));
  }
}
