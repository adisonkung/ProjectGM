import { dressProfile, nameIsland, PROFILE_FRAMES } from '../actions/account';
import { HERO_ART } from '../data/hero-art';
import { computed, inject, Injectable } from '@angular/core';
import { islandNameError, needsIslandName } from '../rules/account';
import { SaveService } from './save.service';
import { smallArt } from '../data/small-art';

/** island name, portrait, frame and banner (rules in core/rules/account.ts) */
@Injectable({ providedIn: 'root' })
export class AccountService {
  private readonly save = inject(SaveService);

  readonly frames = PROFILE_FRAMES;
  readonly portrait = computed(() => {
    const id = this.save.state().profile?.portrait;
    return smallArt(id && HERO_ART[id] ? HERO_ART[id].portrait : 'ui/eldervane/citadel.webp');
  });
  readonly frame = computed(() => {
    const id = this.save.state().profile?.frame;
    return this.frames.some(f => f.id === id) ? id! : 'default';
  });
  readonly portraitId = computed(() => this.save.state().profile?.portrait ?? 'default');
  setPortrait(portrait: string): void { this.dress({ portrait }); }
  setFrame(frame: string): void { this.dress({ frame }); }
  private dress(look: { portrait?: string; frame?: string; banner?: string }): void { this.save.do(dressProfile, { portrait: look.portrait, frame: look.frame, banner: look.banner }); }

  /** home banner: hero id chosen in the home banner picker, or 'auto' (main island hero → team) */
  readonly bannerId = computed(() => {
    const id = this.save.state().profile?.banner;
    return id && HERO_ART[id]?.banner ? id : 'auto';
  });
  setBanner(banner: string): void { this.dress({ banner }); }

  readonly islandName = computed(() => this.save.state().island?.name ?? '');
  readonly needsName = computed(() => needsIslandName(this.save.state()));

  nameError = (raw: string) => islandNameError(raw);

  /** set / rename; false when invalid */
  setName(raw: string): boolean { return this.save.do(nameIsland, { name: raw }); }
}
