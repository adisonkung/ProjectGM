import { computed, inject, Injectable } from '@angular/core';
import { CloudService } from './cloud.service';

/** Who may open the test rooms: players the admin made a GM, and everybody where nobody can sign in (development, previews of branches). */
@Injectable({ providedIn: 'root' })
export class GameAccessService {
  private readonly cloud = inject(CloudService);
  readonly isGm = computed(() => this.cloud.status() === 'off' || !!this.cloud.player()?.gm);
}
