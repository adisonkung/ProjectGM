import { TowerOrnamentComponent } from '../tower/tower-ornament.component';
import { CitadelIconComponent } from '../../shared/citadel-icon.component';
import { CitadelFrameComponent } from '../../shared/citadel-frame.component';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ISLAND_NAME_MAX, nameLength, normalizeIslandName, suggestIslandName } from '../../core/rules/account';
import { AccountService } from '../../core/services/account.service';

/** first launch: name your island */
@Component({
  selector: 'app-welcome',
  imports: [TowerOrnamentComponent, CitadelIconComponent, CitadelFrameComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './welcome.component.html',
  styleUrl: './welcome.component.scss',
})
export class WelcomeComponent {
  private readonly account = inject(AccountService);
  private readonly router = inject(Router);

  readonly max = ISLAND_NAME_MAX;
  readonly name = signal('');
  readonly touched = signal(false);

  readonly clean = computed(() => normalizeIslandName(this.name()));
  readonly length = computed(() => nameLength(this.clean()));
  readonly error = computed(() => this.account.nameError(this.name()));

  input(v: string): void {
    this.name.set(v);
    this.touched.set(true);
  }

  suggest(): void {
    this.name.set(suggestIslandName());
    this.touched.set(true);
  }

  start(): void {
    this.touched.set(true);
    if (this.account.setName(this.name())) this.router.navigateByUrl('/home');
  }
}
