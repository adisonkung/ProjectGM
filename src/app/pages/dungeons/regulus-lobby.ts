import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, Injectable, computed, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { KINDS, RELICS, relicArt } from '../../core/data/artifacts';
import { heroArt } from '../../core/data/hero-art';
import { RAID_BONUSES, RAID_LIMIT, RAID_MILESTONES, RAIDS, REGULUS_SKILLS, Raid, raidStage } from '../../core/data/regulus';
import { spriteUrl } from '../../core/data/sprite-files';
import { FX } from '../../core/data/sprites';
import { TeamService } from '../../core/services/team.service';
import { fightAhead } from '../../battle/render/battle-assets';
import { NextArt } from '../../loading/next-art.service';
import { REGULUS_STRIPS } from '../battle/regulus-strips';
import { CollectionHeaderComponent } from '../heroes/collection-header.component';
import { smallArt } from '../../core/data/small-art';

// Keep the selected difficulty during a visit to formation, battle or inventory, without touching the save.
@Injectable({ providedIn: 'root' })
class RaidSelection {
  readonly tier = signal<Raid>(RAIDS[0]);
}

@Component({
  selector: 'app-regulus-lobby',
  imports: [CollectionHeaderComponent, DecimalPipe, RouterLink],
  templateUrl: './regulus-lobby.html',
  styleUrls: ['./regulus-lobby.scss', './regulus-rewards.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RegulusLobby {
  readonly wins = input.required<number>();
  readonly tiers = RAIDS;
  readonly tier = inject(RaidSelection).tier;
  readonly limit = RAID_LIMIT;
  readonly stage = computed(() => raidStage(this.tier()));
  readonly gifts = RAID_MILESTONES;
  readonly bonuses = RAID_BONUSES;
  readonly skills = REGULUS_SKILLS;
  readonly materials = { dust: 'ผงดารา', essence: 'แก่นวัตถุโบราณ' };
  readonly panel = signal<'guide' | 'drops'>('guide');
  readonly relics = KINDS.map(kind => ({ name: RELICS[kind].name, icon: relicArt({ kind, stars: 4 }) }));
  readonly embers = Array.from({ length: 24 }, (_, i) => ({ x: i * 37 % 56, y: i * 23 % 55, delay: -(i * 2.17) }));
  private readonly team = inject(TeamService);
  readonly squad = computed(() => this.team.units().map(h => ({
    uid: h.heroUid,
    name: h.name,
    level: h.level,
    portrait: smallArt('/' + (heroArt(h.heroId!)?.portrait ?? 'portraits/' + h.heroId + '.webp')),
  })));

  constructor() {
    const next = inject(NextArt); // what the fight will ask for
    effect(() => next.soon([...fightAhead(this.team.units(), this.stage()), ...REGULUS_STRIPS.map(n => spriteUrl(FX[n].file))]));
  }

  open(kind: 'guide' | 'drops', dialog: HTMLDialogElement) {
    this.panel.set(kind);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
}
