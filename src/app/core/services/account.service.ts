import { HERO_ART } from '../data/hero-art';
import { computed, inject, Injectable } from '@angular/core';
import { islandNameError, needsIslandName, setIslandName } from '../rules/account';
import { SaveService } from './save.service';
import { smallArt } from '../data/small-art';

/** island name, portrait, frame and banner (rules in core/rules/account.ts) */
@Injectable({ providedIn: 'root' })
export class AccountService {
  private readonly save = inject(SaveService);

  readonly frames = [
    { id: 'default', name: 'เกาะลอยฟ้า', motif: '◇' },
    { id: 'wuxia', name: 'Wuxia · หยกเมฆา', motif: '☯︎' },
    { id: 'fantasy', name: 'Fantasy · มงกุฎดารา', motif: '✧' },
    { id: 'dark', name: 'Dark Fantasy · บัลลังก์รัตติกาล', motif: '✦' },
  ];
  readonly portrait = computed(() => {
    const id = this.save.state().profile?.portrait;
    return smallArt(id && HERO_ART[id] ? HERO_ART[id].portrait : 'ui/eldervane/citadel.webp');
  });
  readonly frame = computed(() => {
    const id = this.save.state().profile?.frame;
    return this.frames.some(f => f.id === id) ? id! : 'default';
  });
  readonly portraitId = computed(() => this.save.state().profile?.portrait ?? 'default');
  setPortrait(id: string): void {
    if (id !== 'default' && !HERO_ART[id]) return;
    this.save.update(s => ({ ...s, profile: { ...s.profile, portrait: id, frame: this.frame() } }));
  }
  setFrame(id: string): void {
    if (!this.frames.some(f => f.id === id)) return;
    this.save.update(s => ({ ...s, profile: { ...s.profile, portrait: this.portraitId(), frame: id } }));
  }

  /** home banner: hero id chosen in the home banner picker, or 'auto' (main island hero → team) */
  readonly bannerId = computed(() => {
    const id = this.save.state().profile?.banner;
    return id && HERO_ART[id]?.banner ? id : 'auto';
  });
  setBanner(id: string): void {
    if (id !== 'auto' && !HERO_ART[id]?.banner) return;
    this.save.update(s => ({ ...s, profile: { portrait: this.portraitId(), frame: this.frame(), ...(id === 'auto' ? {} : { banner: id }) } }));
  }

  readonly islandName = computed(() => this.save.state().island?.name ?? '');
  readonly needsName = computed(() => needsIslandName(this.save.state()));

  nameError = (raw: string) => islandNameError(raw);

  /** set / rename; false when invalid */
  setName(raw: string): boolean {
    const next = setIslandName(this.save.state(), raw);
    if (next) this.save.update(() => next);
    return !!next;
  }
}
