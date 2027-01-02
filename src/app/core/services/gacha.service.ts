import { inject, Injectable } from '@angular/core';
import { buyPages, summon } from '../actions/summon';
import { DEV_FLAGS } from '../data/dev-flags';
import { PullResult } from '../rules/stars';
import { SaveService } from './save.service';

/** summoning (base rarity 1★–3★): new heroes join the roster, duplicates become Hero Memory */
@Injectable({ providedIn: 'root' })
export class GachaService {
  private readonly save = inject(SaveService);

  get freeSummons(): boolean { return DEV_FLAGS.freeSummons; }

  /** null = not enough standard summon seals when the temporary free-summon switch is disabled, or no answer */
  summon(n: 1 | 10): Promise<PullResult[] | null> { return this.save.ask(summon, { n }); }

  /** gems for pages. false = not enough gems */
  buyPages(pages: 1 | 10): boolean { return this.save.do(buyPages, { pages }); }
}
